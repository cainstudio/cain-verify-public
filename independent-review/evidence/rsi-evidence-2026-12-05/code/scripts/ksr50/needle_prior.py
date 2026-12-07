#!/usr/bin/env python3
"""KSR-50: a needle-in-a-haystack DSL — uniform search vs a learned feature prior.

Target: a conjunction of k literals over n Boolean features. A depth-4 decision
tree can represent it, but the relevant features are a tiny fraction of n, so
uniform random trees almost never split on them.

Arms (equal number of tree evaluations and equal max depth):
  UNIFORM   random trees over all features
  MI_PRIOR  trees restricted to the top-k features by mutual information on dev
  ORACLE    the target conjunction

This tests condition #1: does a learned prior find a target that uniform search
cannot? It does not by itself show compounding beyond a fixed prior; MI_PRIOR is
a fixed prior given the dev data, and is reported as such.

    python3 scripts/ksr50/needle_prior.py --seeds 8 --n 40 --k 4 --evals 3000
"""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts" / "ksr50"
MAX_DEPTH = 4
DEV_N = 200
TEST_N = 500


def make_task(seed, n, k):
    r = random.Random(f"task|{seed}")
    feats = r.sample(range(n), k)
    signs = [r.randrange(2) for _ in range(k)]
    return feats, signs


def label(x, feats, signs):
    return 1 if all((x[f] if s else 1 - x[f]) == 1 for f, s in zip(feats, signs)) else 0


def data(seed, n, feats, signs, count, tag):
    r = random.Random(f"data|{seed}|{tag}")
    rows = []
    for _ in range(count):
        x = [r.randrange(2) for _ in range(n)]
        rows.append((x, label(x, feats, signs)))
    return rows


def random_tree(rng, allowed, depth):
    if depth <= 0 or rng.random() < 0.25:
        return ("leaf", rng.randrange(2))
    f = rng.choice(allowed)
    return ("split", f, random_tree(rng, allowed, depth - 1),
            random_tree(rng, allowed, depth - 1))


def eval_tree(t, x):
    while t[0] == "split":
        _, f, l, r = t
        t = l if x[f] == 0 else r
    return t[1]


def metrics(t, rows):
    tp = tn = fp = fn = 0
    for x, y in rows:
        p = eval_tree(t, x)
        if p == 1 and y == 1: tp += 1
        elif p == 0 and y == 0: tn += 1
        elif p == 1 and y == 0: fp += 1
        else: fn += 1
    acc = (tp + tn) / len(rows)
    sens = tp / (tp + fn) if tp + fn else 0.0
    spec = tn / (tn + fp) if tn + fp else 0.0
    return acc, (sens + spec) / 2.0


def accuracy(t, rows):
    return metrics(t, rows)[1]  # balanced accuracy is the selection/test metric


def mi(feature_vals, labels):
    n = len(labels)
    joint = {}
    for v, y in zip(feature_vals, labels):
        joint[(v, y)] = joint.get((v, y), 0) + 1
    pv = {}
    py = {}
    for (v, y), c in joint.items():
        pv[v] = pv.get(v, 0) + c
        py[y] = py.get(y, 0) + c
    score = 0.0
    for (v, y), c in joint.items():
        p = c / n
        score += p * math.log((c * n) / (pv[v] * py[y]) + 1e-12)
    return score


def search(allowed, dev, evals, rng):
    best, best_acc = None, -1.0
    for _ in range(evals):
        t = random_tree(rng, allowed, MAX_DEPTH)
        a = accuracy(t, dev)
        if a > best_acc:
            best, best_acc = t, a
    return best, best_acc


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=8)
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--evals", type=int, default=3000)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    rows = []
    for s in range(a.seeds):
        feats, signs = make_task(s, a.n, a.k)
        dev = data(s, a.n, feats, signs, DEV_N, "dev")
        test = data(s, a.n, feats, signs, TEST_N, "test")
        rng = random.Random(f"search|{s}")
        uni, uni_dev = search(list(range(a.n)), dev, a.evals, rng)
        mis = [mi([x[f] for x, _ in dev], [y for _, y in dev]) for f in range(a.n)]
        top = sorted(range(a.n), key=lambda f: -mis[f])[: max(a.k, 4)]
        mip, mip_dev = search(top, dev, a.evals, random.Random(f"search|{s}|mi"))
        rows.append({
            "seed": s,
            "UNIFORM_dev": round(uni_dev, 6), "UNIFORM_test": round(accuracy(uni, test), 6),
            "MI_PRIOR_dev": round(mip_dev, 6), "MI_PRIOR_test": round(accuracy(mip, test), 6),
            "positive_rate": round(statistics.mean(1.0 if y == 1 else 0.0 for _, y in test), 6),
            "top_features": top, "true_features": feats,
            "top_hits": len(set(top) & set(feats)),
        })

    def mean(key):
        return round(statistics.mean(r[key] for r in rows), 6)

    d = [r["MI_PRIOR_test"] - r["UNIFORM_test"] for r in rows]
    m = statistics.mean(d)
    se = statistics.stdev(d) / len(d) ** 0.5 if len(d) > 1 else 0.0
    contrast = {"n": len(d), "mean_diff": round(m, 6),
                "ci95": [round(m - 1.96 * se, 6), round(m + 1.96 * se, 6)],
                "mde80": round(2.8 * se, 6),
                "status": ("UNDERPOWERED" if 2.8 * se > 0.05 else
                           "CONFIRMED" if m >= 0.05 else
                           "INFORMATIVE_NULL" if abs(m) < 0.05 else "INCONCLUSIVE")}
    doc = {
        "schema": "cain42.ksr50.needle_prior.v1",
        "status_line": "AGI: NOT ESTABLISHED \u00b7 RSI: EXPERIMENTAL \u00b7 LEVEL E: NOT ESTABLISHED",
        "design": {"features": a.n, "target_literals": a.k, "max_depth": MAX_DEPTH,
                   "dev_examples": DEV_N, "test_examples": TEST_N,
                   "tree_evaluations_per_arm": a.evals, "seeds": a.seeds},
        "means": {"UNIFORM_test": mean("UNIFORM_test"), "MI_PRIOR_test": mean("MI_PRIOR_test"),
                  "UNIFORM_dev": mean("UNIFORM_dev"), "MI_PRIOR_dev": mean("MI_PRIOR_dev"),
                  "mean_top_feature_hits": mean("top_hits")},
        "mi_vs_uniform": contrast,
        "rows": rows,
        "reading": ("Condition #1: a learned prior should find what uniform search cannot. "
                    "MI_PRIOR is a fixed prior given the dev data; beating UNIFORM is a "
                    "prior-learning gain, not yet compounding beyond the strongest fixed prior."),
        "limitations": ["synthetic Boolean needle", "depth-4 trees", "no external reproduction"],
        "model_calls": 0,
    }
    dest = Path(a.out) if a.out else OUT / "KSR50_NEEDLE_PRIOR.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(doc, indent=2) + "\n")
    print(json.dumps({"means": doc["means"], "contrast": contrast,
                      "hits": [r["top_hits"] for r in rows]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
