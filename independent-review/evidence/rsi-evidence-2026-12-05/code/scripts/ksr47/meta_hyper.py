#!/usr/bin/env python3
"""KSR-47b: meta-learn the transition estimator's forgetting rate across epochs.

The world is the KSR-47 drifting HMM (partial observability, sigma=0.9). The
estimator is a forgetting Beta with rate gamma. Mechanisms:

  FIXED       the best single gamma, chosen on separate training salts
  RESET       same gamma, counts reset each epoch
  ENSEMBLE    fixed meta-rule: pick the gamma with the best cumulative accuracy
  CHAIN       meta-rule with recency weighting (learns which gamma fits the
              current drift), inherited across epochs
  ORACLE      knows the regime

The compounding test is CHAIN vs FIXED and CHAIN vs ENSEMBLE on fresh epochs.
If neither is beaten, path 2 is closed: the fixed meta-rule already covers the
drift.

    python3 scripts/ksr47/meta_hyper.py --salts 12 --epochs 16
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "ksr47"))
import drifting_hmm as H  # noqa: E402

OUT = ROOT / "artifacts" / "ksr47"
GAMMAS = (0.90, 0.95, 0.97, 0.99, 0.999)
RECENCY = 0.80


def run_gamma(obs, regs, gamma, state):
    stick, switch = state.get("stick", 0.0), state.get("switch", 0.0)
    prev, hits = None, []
    for vec, truth in zip(obs, regs):
        p = (stick + 1.0) / (stick + switch + 2.0)
        pred, _ = H.decide(H.prior_from(p, prev), vec)
        hits.append(1.0 if pred == truth else 0.0)
        if prev is not None:
            if pred == prev:
                stick += 1.0
            else:
                switch += 1.0
            stick *= gamma
            switch *= gamma
        prev = pred
    return statistics.mean(hits), {"stick": stick, "switch": switch}


def train_gamma(salts, epochs=8):
    tot = {g: [] for g in GAMMAS}
    for s in salts:
        state = {g: {} for g in GAMMAS}
        for e in range(epochs):
            _, regs, obs = H.epoch_world(s, e)
            for g in GAMMAS:
                acc, state[g] = run_gamma(obs, regs, g, state[g])
                tot[g].append(acc)
    means = {g: statistics.mean(v) for g, v in tot.items()}
    best = max(GAMMAS, key=lambda g: (means[g], -g))
    return best, {str(g): round(means[g], 6) for g in GAMMAS}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--salts", type=int, default=12)
    ap.add_argument("--epochs", type=int, default=16)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    best, train_scores = train_gamma([f"meta-train-{i}" for i in range(4)])

    arms = ("ORACLE", "FIXED", "RESET", "ENSEMBLE", "CHAIN")
    rows = []
    for s in range(a.salts):
        salt = f"ksr47m-{s}"
        states = {g: {} for g in GAMMAS}
        hist = {g: [] for g in GAMMAS}
        for e in range(a.epochs):
            _, regs, obs = H.epoch_world(salt, e)
            accs = {}
            for g in GAMMAS:
                acc, states[g] = run_gamma(obs, regs, g, states[g])
                accs[g] = acc
                hist[g].append(acc)
            # selectors are decided from history BEFORE the epoch; for scoring we
            # use the selected gamma's realised accuracy on this epoch.
            if e == 0:
                pick_fixed = pick_reset = pick_ens = pick_chain = best
            else:
                cum = {g: statistics.mean(hist[g][:-1]) for g in GAMMAS}
                pick_ens = max(GAMMAS, key=lambda g: (cum[g], -g))
                rec = {}
                for g in GAMMAS:
                    w, tot, ssum = 1.0, 0.0, 0.0
                    for x in reversed(hist[g][:-1]):
                        ssum += w * x
                        tot += w
                        w *= RECENCY
                    rec[g] = ssum / tot if tot else 0.0
                pick_chain = max(GAMMAS, key=lambda g: (rec[g], -g))
                pick_fixed = pick_reset = best
            acc_reset, _ = run_gamma(obs, regs, best, {})  # honest RESET: no inherited counts
            rows.append({"salt": salt, "epoch": e, "p": round(H.epoch_world(salt, e)[0], 6),
                         "ORACLE": 1.0,
                         "FIXED": accs[pick_fixed],
                         "RESET": acc_reset,
                         "ENSEMBLE": accs[pick_ens],
                         "CHAIN": accs[pick_chain],
                         "picked": {"FIXED": pick_fixed, "ENSEMBLE": pick_ens,
                                    "CHAIN": pick_chain}})
    by = {arm: [r[arm] for r in rows] for arm in arms}
    means = {arm: round(statistics.mean(by[arm]), 6) for arm in arms}

    def pair(x, y):
        d = [a_ - b_ for a_, b_ in zip(by[x], by[y])]
        m = statistics.mean(d)
        se = statistics.stdev(d) / math.sqrt(len(d)) if len(d) > 1 else 0.0
        return {"n": len(d), "mean_diff": round(m, 6),
                "ci95": [round(m - 1.96 * se, 6), round(m + 1.96 * se, 6)],
                "mde80": round(2.8 * se, 6),
                "status": ("UNDERPOWERED" if 2.8 * se > 0.05 else
                           "CONFIRMED" if m >= 0.05 and m / se > 1.645 else
                           "NEGATIVE" if m <= -0.05 and m / se < -1.645 else
                           "INFORMATIVE_NULL" if abs(m) < 0.05 else "INCONCLUSIVE")}

    contrasts = {"CHAIN_vs_FIXED": pair("CHAIN", "FIXED"),
                 "CHAIN_vs_ENSEMBLE": pair("CHAIN", "ENSEMBLE"),
                 "ENSEMBLE_vs_FIXED": pair("ENSEMBLE", "FIXED")}
    doc = {
        "schema": "cain42.ksr47.meta_hyper.v1",
        "status_line": H.__dict__.get("STATUS_LINE", "AGI: NOT ESTABLISHED \u00b7 RSI: EXPERIMENTAL \u00b7 LEVEL E: NOT ESTABLISHED"),
        "design": {"gammas": list(GAMMAS), "best_fixed_gamma": best,
                   "train_scores": train_scores, "recency": RECENCY,
                   "salts": a.salts, "epochs": a.epochs, "sigma": H.SIG},
        "means": means, "contrasts": contrasts, "rows": rows,
        "reading": ("CHAIN must beat both the best fixed gamma and the fixed "
                    "cumulative ensemble on fresh epochs. A tie closes path 2."),
        "limitations": ["constructed Gaussian-signal HMM", "one persistence parameter",
                        "no external reproduction"],
        "model_calls": 0,
    }
    dest = Path(a.out) if a.out else OUT / "KSR47_META_HYPER.json"
    dest.write_text(json.dumps(doc, indent=2) + "\n")
    print(json.dumps({"means": means, "best_gamma": best,
                      "contrasts": contrasts}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
