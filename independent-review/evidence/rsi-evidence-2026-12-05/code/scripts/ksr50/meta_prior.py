#!/usr/bin/env python3
"""KSR-50b: meta-learn the feature-prior width across fresh needle tasks.

Each task is a conjunction of k_t hidden literals, with k_t in {2..6}. The
development set is small (50 examples), so per-task width selection is noisy.
Arms:

  FIXED_K       the best single k chosen on training tasks, applied to all tasks
  CONTEXTUAL    k = number of high-MI features in this task (a fixed rule)
  META          a context->k table learned from training tasks, inherited
  ORACLE        the true k_t

The gate is META - FIXED_K >= 0.05 on fresh tasks with MDE <= 0.05. META vs
CONTEXTUAL is the decisive control: if a fixed contextual rule ties, the meta
table is not adding anything beyond a fixed prior.

    python3 scripts/ksr50/meta_prior.py --salts 10 --evals 120
"""
from __future__ import annotations

import argparse
import json
import hashlib
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "ksr50"))
import needle_prior as N  # noqa: E402

OUT = ROOT / "artifacts" / "ksr50"
K_GRID = tuple(range(1, 9))
DEV_N = 50
TEST_N = 400
MI_TH = 0.02


def mi_rank(dev, n):
    mis = [N.mi([x[f] for x, _ in dev], [y for _, y in dev]) for f in range(n)]
    return mis, sorted(range(n), key=lambda f: -mis[f])


def context_bin(mis):
    return max(1, min(8, sum(1 for m in mis if m > MI_TH)))


def fit(k, dev, n, evals, seed):
    _, top = mi_rank(dev, n)
    allowed = top[:k]
    rng = random.Random(seed)
    best, best_acc = None, -1.0
    for _ in range(evals):
        t = N.random_tree(rng, allowed, N.MAX_DEPTH)
        a = N.accuracy(t, dev)
        if a > best_acc:
            best, best_acc = t, a
    return best, best_acc


def task(seed, n):
    si = int(hashlib.sha256(str(seed).encode()).hexdigest()[:8], 16)
    k_true = 2 + (si % 5)
    feats, signs = N.make_task(seed, n, k_true)
    dev = N.data(seed, n, feats, signs, DEV_N, "dev")
    test = N.data(seed, n, feats, signs, TEST_N, "test")
    return k_true, dev, test


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--salts", type=int, default=10)
    ap.add_argument("--evals", type=int, default=120)
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    # training: build the context->k table and choose the best fixed k
    table = {}
    fixed_scores = {k: [] for k in K_GRID}
    for s in range(6):
        k_true, dev, _ = task(f"train-{s}", a.n)
        mis, _ = mi_rank(dev, a.n)
        b = context_bin(mis)
        for k in K_GRID:
            _, acc = fit(k, dev, a.n, a.evals, f"tr|{s}|{k}")
            table.setdefault((b, k), []).append(acc)
            fixed_scores[k].append(acc)
    fixed_k = max(K_GRID, key=lambda k: statistics.mean(fixed_scores[k]))
    table_mean = {key: statistics.mean(v) for key, v in table.items()}

    rows = []
    for s in range(a.salts):
        seed = f"test-{s}"
        k_true, dev, test = task(seed, a.n)
        mis, _ = mi_rank(dev, a.n)
        b = context_bin(mis)
        k_meta = max(K_GRID, key=lambda k: table_mean.get((b, k), 0.0))
        arms = {"FIXED_K": fixed_k, "CONTEXTUAL": b, "META": k_meta, "ORACLE": k_true}
        out = {"seed": seed, "k_true": k_true, "context": b, "k_meta": k_meta}
        for arm, k in arms.items():
            t, _ = fit(k, dev, a.n, a.evals, f"te|{s}|{arm}")
            out[arm] = round(N.accuracy(t, test), 6)
            out[arm + "_k"] = k
        rows.append(out)

    def mean(arm):
        return round(statistics.mean(r[arm] for r in rows), 6)

    def pair(x, y):
        d = [r[x] - r[y] for r in rows]
        m = statistics.mean(d)
        se = statistics.stdev(d) / len(d) ** 0.5 if len(d) > 1 else 0.0
        return {"n": len(d), "mean_diff": round(m, 6),
                "ci95": [round(m - 1.96 * se, 6), round(m + 1.96 * se, 6)],
                "mde80": round(2.8 * se, 6),
                "status": ("UNDERPOWERED" if 2.8 * se > 0.05 else
                           "CONFIRMED" if m >= 0.05 else
                           "INFORMATIVE_NULL" if abs(m) < 0.05 else "INCONCLUSIVE")}

    doc = {
        "schema": "cain42.ksr50.meta_prior.v1",
        "status_line": "AGI: NOT ESTABLISHED \u00b7 RSI: EXPERIMENTAL \u00b7 LEVEL E: NOT ESTABLISHED",
        "design": {"n_features": a.n, "k_range": [2, 6], "dev": DEV_N, "test": TEST_N,
                   "evals_per_fit": a.evals, "fixed_k": fixed_k, "mi_threshold": MI_TH},
        "means": {arm: mean(arm) for arm in ("FIXED_K", "CONTEXTUAL", "META", "ORACLE")},
        "contrasts": {"META_vs_FIXED_K": pair("META", "FIXED_K"),
                      "META_vs_CONTEXTUAL": pair("META", "CONTEXTUAL")},
        "rows": rows,
        "reading": ("META beats FIXED_K if per-task width matters. META vs CONTEXTUAL "
                    "is the decisive control: a fixed contextual rule ties if the "
                    "learned table adds nothing."),
        "limitations": ["synthetic Boolean needle", "small dev sets", "no external reproduction"],
        "model_calls": 0,
    }
    dest = Path(a.out) if a.out else OUT / "KSR50_META_PRIOR.json"
    dest.write_text(json.dumps(doc, indent=2) + "\n")
    print(json.dumps({"means": doc["means"], "fixed_k": fixed_k,
                      "contrasts": doc["contrasts"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
