#!/usr/bin/env python3
"""KSR-47: drifting-transition HMM, with the strongest fixed stateful controls.

The hidden regime follows a Markov chain whose persistence p_e is drawn anew each
epoch. p_e is not in a fixed library, so a fixed transition matrix is
misspecified and a fixed mixture is only an approximation. The chain estimates p
online with a forgetting Beta and inherits it across epochs.

Mechanisms
  ORACLE        knows the regime
  CHAIN         Beta(p) estimated online with forgetting, inherited across epochs
  RESET         same estimator, reset at every epoch
  FIXED_SINGLE  p = 0.80 everywhere
  FIXED_MIX     fixed Bayesian mixture over {0.5,0.7,0.85,0.95}, online weights

Metric: regime-prediction accuracy (operator = predicted regime) per mission and
per epoch, plus post-drift adaptation cost (first W missions of each epoch).

    python3 scripts/ksr47/drifting_hmm.py --salts 12 --epochs 16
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
OUT = Path(__file__).resolve().parents[2] / "artifacts" / "ksr47"
K = 4
M = 40
W = 5
SIG = 0.35
GAMMA = 0.97
P_GRID = (0.50, 0.70, 0.85, 0.95)


def sd(*p):
    return int(hashlib.sha256("|".join(map(str, p)).encode()).hexdigest()[:16], 16)


def epoch_world(salt, e):
    r = random.Random(sd("epoch", salt, e))
    p = r.uniform(0.50, 0.99)
    reg = r.randrange(K)
    regs, obs = [], []
    for _ in range(M):
        if r.random() >= p:
            reg = r.choice([k for k in range(K) if k != reg])
        regs.append(reg)
        obs.append([1.0 if i == reg else 0.0 for i in range(K)])
    noise = random.Random(sd("noise", salt, e))
    obs = [[v + noise.gauss(0, SIG) for v in vec] for vec in obs]
    return p, regs, obs


def like(vec, k):
    d = sum((v - (1.0 if i == k else 0.0)) ** 2 for i, v in enumerate(vec))
    return math.exp(-0.5 * d / (SIG * SIG))


def prior_from(p, prev):
    if prev is None:
        return [1.0 / K] * K
    return [p if k == prev else (1 - p) / (K - 1) for k in range(K)]


def decide(prior, vec):
    post = [prior[k] * like(vec, k) for k in range(K)]
    s = sum(post) or 1.0
    post = [x / s for x in post]
    return max(range(K), key=lambda k: post[k]), post


def run_epoch(obs, regs, arm, state):
    stick, switch = state.get("stick", 0.0), state.get("switch", 0.0)
    logw = state.get("logw", [0.0] * len(P_GRID))
    prev, hits = None, []
    for vec, truth in zip(obs, regs):
        if arm == "ORACLE":
            pred = truth
        elif arm == "FIXED_SINGLE":
            pred, _ = decide(prior_from(0.80, prev), vec)
        elif arm == "FIXED_MIX":
            posts, preds = [], []
            for i, p in enumerate(P_GRID):
                pr = prior_from(p, prev)
                pk, post = decide(pr, vec)
                # predictive likelihood of the observation under this p
                pl = sum(pr[k] * like(vec, k) for k in range(K))
                logw[i] += math.log(pl + 1e-12)
                posts.append(post)
                preds.append(pk)
            m = max(logw)
            w = [math.exp(x - m) for x in logw]
            s = sum(w)
            w = [x / s for x in w]
            mix = [sum(w[i] * posts[i][k] for i in range(len(P_GRID))) for k in range(K)]
            pred = max(range(K), key=lambda k: mix[k])
        else:  # CHAIN / RESET
            if arm == "RESET" and prev is None:
                stick = switch = 0.0
                logw = [0.0] * len(P_GRID)
            p_hat = (stick + 1.0) / (stick + switch + 2.0)
            pred, _ = decide(prior_from(p_hat, prev), vec)
            if prev is not None:
                if pred == prev:
                    stick += 1.0
                else:
                    switch += 1.0
                stick *= GAMMA
                switch *= GAMMA
        hits.append(1.0 if pred == truth else 0.0)
        prev = pred if arm != "ORACLE" else prev
    return hits, {"stick": stick, "switch": switch, "logw": logw}


def main() -> int:
    global SIG
    ap = argparse.ArgumentParser()
    ap.add_argument("--salts", type=int, default=12)
    ap.add_argument("--epochs", type=int, default=16)
    ap.add_argument("--out", default=None)
    ap.add_argument("--sigma", type=float, default=SIG)
    a = ap.parse_args()
    SIG = a.sigma

    arms = ("ORACLE", "CHAIN", "RESET", "FIXED_SINGLE", "FIXED_MIX")
    rows = []
    for s in range(a.salts):
        salt = f"ksr47-{s}"
        state = {arm: {} for arm in arms}
        for e in range(a.epochs):
            p, regs, obs = epoch_world(salt, e)
            for arm in arms:
                hits, state[arm] = run_epoch(obs, regs, arm, state[arm])
                rows.append({"salt": salt, "epoch": e, "p": round(p, 6), "arm": arm,
                             "acc": round(statistics.mean(hits), 6),
                             "first": round(statistics.mean(hits[:W]), 6),
                             "hits": [round(x, 6) for x in hits]})
    by = {}
    for r in rows:
        by.setdefault(r["arm"], []).append(r)
    means = {arm: round(statistics.mean(r["acc"] for r in rs), 6) for arm, rs in by.items()}
    firsts = {arm: round(statistics.mean(r["first"] for r in rs), 6) for arm, rs in by.items()}

    def pair(a_arm, b_arm):
        a = [r["acc"] for r in by[a_arm]]
        b = [r["acc"] for r in by[b_arm]]
        d = [x - y for x, y in zip(a, b)]
        m = statistics.mean(d)
        se = statistics.stdev(d) / math.sqrt(len(d)) if len(d) > 1 else 0.0
        return {"n": len(d), "mean_diff": round(m, 6),
                "ci95": [round(m - 1.96 * se, 6), round(m + 1.96 * se, 6)],
                "mde80": round(2.8 * se, 6),
                "status": ("UNDERPOWERED" if 2.8 * se > 0.05 else
                           "CONFIRMED" if m >= 0.05 and m / se > 1.645 else
                           "NEGATIVE" if m <= -0.05 and m / se < -1.645 else
                           "INFORMATIVE_NULL" if abs(m) < 0.05 else "INCONCLUSIVE")}

    contrasts = {
        "CHAIN_vs_RESET": pair("CHAIN", "RESET"),
        "CHAIN_vs_FIXED_MIX": pair("CHAIN", "FIXED_MIX"),
        "CHAIN_vs_FIXED_SINGLE": pair("CHAIN", "FIXED_SINGLE"),
        "FIXED_MIX_vs_FIXED_SINGLE": pair("FIXED_MIX", "FIXED_SINGLE"),
    }
    # adaptation cost across epochs (first-W accuracy by epoch)
    adapt = {arm: [round(statistics.mean(r["first"] for r in by[arm] if r["epoch"] == e), 6)
                   for e in range(a.epochs)] for arm in arms}

    doc = {
        "schema": "cain42.ksr47.drifting_hmm.v1",
        "status_line": "AGI: NOT ESTABLISHED \u00b7 RSI: EXPERIMENTAL \u00b7 LEVEL E: NOT ESTABLISHED",
        "design": {"K": K, "missions_per_epoch": M, "epochs": a.epochs, "salts": a.salts,
                   "p_draw": "Uniform(0.50, 0.99) per epoch", "sigma": SIG,
                   "gamma": GAMMA, "p_grid": list(P_GRID), "adapt_window": W},
        "means": means, "first_window": firsts, "adaptation_by_epoch": adapt,
        "contrasts": contrasts,
        "reading": ("The strongest fixed stateful control is FIXED_MIX. CHAIN must "
                    "beat FIXED_MIX on fresh epochs; a tie means the fixed mixture "
                    "already covers the drift. CHAIN vs RESET isolates inheritance."),
        "limitations": ["constructed Gaussian-signal HMM", "one persistence parameter",
                        "no external reproduction"],
        "rows": rows, "model_calls": 0,
    }
    dest = Path(a.out) if a.out else OUT / "KSR47_DRIFTING_HMM.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(doc, indent=2) + "\n")
    print(json.dumps({"means": means, "first_window": firsts,
                      "contrasts": contrasts,
                      "adaptation_chain": adapt["CHAIN"],
                      "adaptation_fixed_mix": adapt["FIXED_MIX"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
