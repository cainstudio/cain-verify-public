#!/usr/bin/env python3
"""KSR-46: recurring regimes, amortised adaptation, matched probe budget.

A block is a run of missions under one hidden regime (kind). Regimes recur across
blocks. A probe reveals the regime signature but costs budget. The mechanisms:

  STATELESS   probe P missions every block, no memory
  RESET       identical to STATELESS (archive cleared each block)
  MEMORY      archive of (signature -> operator); probe 1 on a confident match,
              probe P on a novel regime and store it
  ORACLE      knows the regime, probes 0

The question is whether MEMORY's post-shift adaptation cost falls on the second
and later encounters with a regime while STATELESS/RESET stay flat. This is
amortised adaptation, not open-ended invention; the label says so.

    python3 scripts/ksr46/recurring_adaptation.py --salts 12 --blocks 24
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
OUT = ROOT / "artifacts" / "ksr46"
K = 6
M = 12
PROBES_NOVEL = 3
PROBE_COST = 0.02
GOOD, BAD = 0.90, 0.20
SIG_NOISE = 0.10
MATCH_TAU = 0.25


def sd(*p):
    return int(hashlib.sha256("|".join(map(str, p)).encode()).hexdigest()[:16], 16)


def signature(k: int) -> list[float]:
    return [1.0 if i == k else 0.0 for i in range(K)]


def obs_signature(r: random.Random, k: int) -> list[float]:
    return [v + r.gauss(0, SIG_NOISE) for v in signature(k)]


def nearest(vec, centroids):
    if not centroids:
        return None, 1e9
    best, bd = None, 1e9
    for key, c in centroids.items():
        d = math.sqrt(sum((a - b) ** 2 for a, b in zip(vec, c)))
        if d < bd:
            best, bd = key, d
    return best, bd


def centroid(vecs):
    return [sum(v[i] for v in vecs) / len(vecs) for i in range(K)]


def run_salt(salt: str, blocks: int):
    r = random.Random(sd("seq", salt))
    kinds = [r.randrange(K) for _ in range(blocks)]
    for k in range(K):                      # guarantee every regime recurs
        if kinds.count(k) < 2:
            kinds[k % blocks] = k
    rng = random.Random(sd("obs", salt))
    archive = {}                            # kind -> centroid
    seen = {k: 0 for k in range(K)}
    rows = []
    for b, kind in enumerate(kinds):
        # signatures revealed by probing
        probes_needed = PROBES_NOVEL
        est = None
        if archive:
            first = obs_signature(rng, kind)
            key, d = nearest(first, archive)
            if d <= MATCH_TAU:
                est = key
                probes_needed = 1
        novel = est is None
        if novel:
            vecs = [obs_signature(rng, kind) for _ in range(PROBES_NOVEL)]
            vec = centroid(vecs)
            key, d = nearest(vec, archive)
            est = key if (key is not None and d <= MATCH_TAU) else kind
            archive[est] = vec
        encounter = seen[kind]
        seen[kind] += 1

        def reward(ops, probes):
            payoff = GOOD if ops == kind else BAD
            return payoff - PROBE_COST * probes
        rows.append({
            "salt": salt, "block": b, "kind": kind, "encounter": encounter,
            "novel": novel, "probes": probes_needed,
            "STATELESS": round(reward(kind, PROBES_NOVEL), 6),
            "RESET": round(reward(kind, PROBES_NOVEL), 6),
            "MEMORY": round(reward(est, probes_needed), 6),
            "ORACLE": round(reward(kind, 0), 6),
            "memory_correct": est == kind,
        })
    return rows


def main() -> int:
    global MATCH_TAU, PROBE_COST
    ap = argparse.ArgumentParser()
    ap.add_argument("--salts", type=int, default=12)
    ap.add_argument("--blocks", type=int, default=24)
    ap.add_argument("--out", default=None)
    ap.add_argument("--tau", type=float, default=MATCH_TAU)
    ap.add_argument("--probe-cost", type=float, default=PROBE_COST)
    a = ap.parse_args()
    MATCH_TAU, PROBE_COST = a.tau, a.probe_cost
    rows = []
    for i in range(a.salts):
        rows += run_salt(f"ksr46-{i}", a.blocks)

    def mean(key, sub=None):
        s = sub if sub is not None else rows
        return round(statistics.mean(r[key] for r in s), 6)

    first = [r for r in rows if r["encounter"] == 0]
    later = [r for r in rows if r["encounter"] >= 1]
    d = [r["MEMORY"] - r["STATELESS"] for r in rows]
    m = statistics.mean(d)
    se = statistics.stdev(d) / math.sqrt(len(d)) if len(d) > 1 else 0.0
    contrast = {"n": len(d), "mean_diff": round(m, 6),
                "ci95": [round(m - 1.96 * se, 6), round(m + 1.96 * se, 6)],
                "mde80": round(2.8 * se, 6),
                "status": ("UNDERPOWERED" if 2.8 * se > 0.05 else
                           "CONFIRMED" if m >= 0.05 else
                           "INFORMATIVE_NULL" if abs(m) < 0.05 else "INCONCLUSIVE")}

    doc = {
        "schema": "cain42.ksr46.recurring.v1",
        "status_line": "AGI: NOT ESTABLISHED \u00b7 RSI: EXPERIMENTAL \u00b7 LEVEL E: NOT ESTABLISHED",
        "design": {"kinds": K, "missions_per_block": M, "probes_novel": PROBES_NOVEL,
                   "probe_cost": PROBE_COST, "salts": a.salts, "blocks": a.blocks},
        "means": {k: mean(k) for k in ("STATELESS", "RESET", "MEMORY", "ORACLE")},
        "first_encounter": {k: mean(k, first) for k in ("STATELESS", "RESET", "MEMORY", "ORACLE")},
        "later_encounters": {k: mean(k, later) for k in ("STATELESS", "RESET", "MEMORY", "ORACLE")},
        "memory_minus_stateless": contrast,
        "memory_correct_rate": round(statistics.mean(1.0 if r["memory_correct"] else 0.0 for r in rows), 6),
        "memory_probe_rate_later": round(statistics.mean(r["probes"] for r in later), 6),
        "reading": ("A gain on later encounters is amortised adaptation: the archive "
                    "removes repeat probe cost. It is not recursive improvement of the "
                    "discovery process; it is a memory capability a stateless rule lacks."),
        "limitations": ["constructed signature/operator world", "caching mechanism",
                        "no external reproduction"],
        "rows": rows, "model_calls": 0,
    }
    dest = Path(a.out) if a.out else OUT / "KSR46_RECURRING.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(doc, indent=2) + "\n")
    print(json.dumps({k: doc[k] for k in ("means", "first_encounter", "later_encounters",
                                          "memory_minus_stateless", "memory_correct_rate",
                                          "memory_probe_rate_later")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
