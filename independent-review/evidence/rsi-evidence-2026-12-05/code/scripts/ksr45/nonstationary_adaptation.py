#!/usr/bin/env python3
"""KSR-45: non-stationary adaptation with an inherited cross-block memory.

Path 2 from the KSR-44 audit. The hidden regime persists within a block with
probability p_b, and p_b changes between blocks. The mechanisms are:

  STATELESS        act on the sign of the current observation
  FIXED(p)         Bayesian regime posterior with one fixed persistence p
  ADAPT            Bayesian model average over p in {0.0, 0.5, 0.95}; model
                   log-evidence is inherited across blocks, posteriors reset
  ORACLE           knows the regime
  SWITCH_ORACLE    knows p_b (upper bound for a persistence-aware learner)

The strongest fixed control is FIXED(p_best), where p_best is chosen on separate
training salts. ADAPT beats it only if tracking the changing persistence adds
value. Compounding is tested separately: does ADAPT's adaptation cost (reward in
the first few missions after a block boundary) fall across repeated shifts?

    python3 scripts/ksr45/nonstationary_adaptation.py --salts 12 --blocks 18
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts" / "ksr45"
MU, SIGMA = 0.30, 1.0
P_VALUES = (0.0, 0.5, 0.95)
MISSIONS = 40
ADAPT_WINDOW = 5
EPS = 1e-12


def sd(*parts) -> int:
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:16], 16)


def block_world(salt: str, b: int):
    r = random.Random(sd("block", salt, b))
    p = r.choice(P_VALUES)
    reg = "A" if r.random() < 0.5 else "B"
    obs, regs = [], []
    for _ in range(MISSIONS):
        if r.random() >= p:
            reg = "B" if reg == "A" else "A"
        regs.append(reg)
        mu = MU if reg == "A" else -MU
        obs.append(r.gauss(mu, SIGMA))
    return p, regs, obs


def like(x: float, mu: float) -> float:
    return math.exp(-0.5 * ((x - mu) / SIGMA) ** 2)


def softmax(logw):
    m = max(logw)
    e = [math.exp(w - m) for w in logw]
    s = sum(e)
    return [x / s for x in e]


def run_block(obs, regs, p_fixed, adapt_w):
    """Returns per-mechanism rewards and the updated adapt weights."""
    post_fixed = 0.5
    posts = [0.5] * len(P_VALUES)
    rewards = {"STATELESS": [], "FIXED": [], "ADAPT": [], "GATED": [], "ORACLE": [], "SWITCH": []}
    for x, reg in zip(obs, regs):
        la, lb = like(x, MU), like(x, -MU)
        # fixed-persistence model
        prior = p_fixed * post_fixed + (1 - p_fixed) * 0.5
        pred = prior * la + (1 - prior) * lb
        post_fixed = prior * la / (pred + EPS)
        # model average
        w = softmax(adapt_w)
        mix = 0.0
        for i, p in enumerate(P_VALUES):
            pr = p * posts[i] + (1 - p) * 0.5
            pd = pr * la + (1 - pr) * lb
            adapt_w[i] += math.log(pd + EPS)
            posts[i] = pr * la / (pd + EPS)
            mix += w[i] * posts[i]
        act = lambda q: "A" if q >= 0.5 else "B"
        w2 = softmax(adapt_w)
        high_evidence = w2[2] + 0.5 * w2[1]
        truth = reg
        rewards["STATELESS"].append(1.0 if ((x > 0) == (truth == "A")) else 0.0)
        rewards["FIXED"].append(1.0 if act(post_fixed) == truth else 0.0)
        rewards["ADAPT"].append(1.0 if act(mix) == truth else 0.0)
        rewards["GATED"].append(1.0 if (act(mix) if high_evidence > 0.5 else act(1.0 if x > 0 else 0.0)) == truth else 0.0)
        rewards["ORACLE"].append(1.0)
        rewards["SWITCH"].append(1.0 if act(prior) == truth else 0.0)
    return {k: statistics.mean(v) for k, v in rewards.items()}, adapt_w


def train_best_p(salts):
    scores = {p: [] for p in P_VALUES}
    for s in salts:
        w = [0.0] * len(P_VALUES)
        for b in range(6):
            _, regs, obs = block_world(s, b)
            for p in P_VALUES:
                # independent fixed model per p on the same block
                post, hits = 0.5, []
                for x, reg in zip(obs, regs):
                    la, lb = like(x, MU), like(x, -MU)
                    prior = p * post + (1 - p) * 0.5
                    pred = prior * la + (1 - prior) * lb
                    post = prior * la / (pred + EPS)
                    hits.append(1.0 if ("A" if post >= 0.5 else "B") == reg else 0.0)
                scores[p].append(statistics.mean(hits))
    best = max(P_VALUES, key=lambda p: (statistics.mean(scores[p]), -p))
    return best, {str(p): round(statistics.mean(v), 4) for p, v in scores.items()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--salts", type=int, default=12)
    ap.add_argument("--blocks", type=int, default=18)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    train = [f"train-{i}" for i in range(4)]
    p_best, train_scores = train_best_p(train)
    test = [f"test-{i}" for i in range(a.salts)]

    rows = []
    for s in test:
        w = [0.0] * len(P_VALUES)
        for b in range(a.blocks):
            p_b, regs, obs = block_world(s, b)
            sc, w = run_block(obs, regs, p_best, w)
            # adaptation cost: first-window reward for ADAPT and FIXED
            post_fixed, posts = 0.5, [0.5] * len(P_VALUES)
            fh, ah = [], []
            for t, (x, reg) in enumerate(zip(obs, regs)):
                if t >= ADAPT_WINDOW:
                    break
                la, lb = like(x, MU), like(x, -MU)
                prior = p_best * post_fixed + (1 - p_best) * 0.5
                pred = prior * la + (1 - prior) * lb
                post_fixed = prior * la / (pred + EPS)
                ww = softmax(w)
                mix = 0.0
                for i, p in enumerate(P_VALUES):
                    pr = p * posts[i] + (1 - p) * 0.5
                    pd = pr * la + (1 - pr) * lb
                    posts[i] = pr * la / (pd + EPS)
                    mix += ww[i] * posts[i]
                fh.append(1.0 if ("A" if post_fixed >= 0.5 else "B") == reg else 0.0)
                ah.append(1.0 if ("A" if mix >= 0.5 else "B") == reg else 0.0)
            rows.append({"salt": s, "block": b, "p_b": p_b,
                         **{k: round(v, 6) for k, v in sc.items()},
                         "adapt_first": round(statistics.mean(ah), 6),
                         "fixed_first": round(statistics.mean(fh), 6)})

    def mean(key):
        return statistics.mean(r[key] for r in rows)

    # paired block-level contrast ADAPT vs FIXED
    d = [r["ADAPT"] - r["FIXED"] for r in rows]
    m = statistics.mean(d)
    se = statistics.stdev(d) / math.sqrt(len(d)) if len(d) > 1 else 0.0
    contrast = {"n": len(d), "mean_diff": round(m, 6),
                "ci95": [round(m - 1.96 * se, 6), round(m + 1.96 * se, 6)],
                "mde80": round(2.8 * se, 6),
                "status": ("UNDERPOWERED" if 2.8 * se > 0.05 else
                           "CONFIRMED" if m >= 0.05 and m / se > 1.645 else
                           "NEGATIVE" if m <= -0.05 and m / se < -1.645 else
                           "INFORMATIVE_NULL" if abs(m) < 0.05 else "INCONCLUSIVE")}

    # adaptation-cost trend for ADAPT over repeated shifts
    firsts = [r["adapt_first"] for r in rows]
    n = len(firsts)
    xs = list(range(n))
    mx, my = statistics.mean(xs), statistics.mean(firsts)
    den = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, firsts)) / den if den else 0.0

    doc = {
        "schema": "cain42.ksr45.nonstationary.v1",
        "status_line": "AGI: NOT ESTABLISHED \u00b7 RSI: EXPERIMENTAL \u00b7 LEVEL E: NOT ESTABLISHED",
        "design": {"p_values": list(P_VALUES), "missions_per_block": MISSIONS,
                   "adapt_window": ADAPT_WINDOW, "blocks": a.blocks, "salts": a.salts,
                   "p_best_fixed": p_best, "train_scores": train_scores},
        "means": {k: round(mean(k), 6) for k in
                  ("STATELESS", "FIXED", "ADAPT", "GATED", "SWITCH", "ORACLE")},
        "adapt_vs_fixed": contrast,
        "adaptation_cost_mean": round(statistics.mean(firsts), 6),
        "adaptation_cost_slope": round(slope, 6),
        "rows": rows,
        "reading": ("ADAPT beats FIXED only if tracking the changing persistence helps. "
                    "A negative adaptation-cost slope would show learning-to-adapt; a "
                    "flat slope is a stationarity result, not compounding."),
        "limitations": ["Gaussian latent-regime simulation", "two regimes",
                        "no external reproduction"],
        "model_calls": 0,
    }
    dest = Path(a.out) if a.out else OUT / "KSR45_NONSTATIONARY.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(doc, indent=2) + "\n")
    print(json.dumps({"p_best": p_best, "means": doc["means"],
                      "adapt_vs_fixed": contrast,
                      "adaptation_cost_mean": doc["adaptation_cost_mean"],
                      "adaptation_cost_slope": doc["adaptation_cost_slope"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
