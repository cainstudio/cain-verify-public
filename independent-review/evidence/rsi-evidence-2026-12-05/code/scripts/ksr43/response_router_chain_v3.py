#!/usr/bin/env python3
"""KSR-43 v3 — six kinds, six rungs, and the correct fixed-composition control.

Kinds A..F need operators breadth, depth, two_stage, restart, ensemble,
allocation. The chain acquires one rung per generation. The mandatory control is
FIXED_L5 deployed at generation 0: if the chain only ties it, the six-kind ladder
is capability expansion, not compounding beyond a fixed composition.
"""
from __future__ import annotations

import json
import random
import statistics
import time
from pathlib import Path

from cain.decidability.stats import paired

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts" / "ksr43"
KINDS = ("A", "B", "C", "D", "E", "F")
OPS = ("breadth", "depth", "two_stage", "restart", "ensemble", "allocation")
OP = {
    "A": {"breadth": .88, "depth": .05, "two_stage": .25, "restart": .15, "ensemble": .45, "allocation": .30},
    "B": {"breadth": .05, "depth": .88, "two_stage": .25, "restart": .15, "ensemble": .45, "allocation": .30},
    "C": {"breadth": .25, "depth": .25, "two_stage": .85, "restart": .15, "ensemble": .40, "allocation": .35},
    "D": {"breadth": .15, "depth": .15, "two_stage": .20, "restart": .85, "ensemble": .30, "allocation": .25},
    "E": {"breadth": .35, "depth": .35, "two_stage": .30, "restart": .20, "ensemble": .88, "allocation": .40},
    "F": {"breadth": .30, "depth": .30, "two_stage": .35, "restart": .25, "ensemble": .40, "allocation": .88},
}
PROBE = {"A": (.18, .01, .02), "B": (.01, .18, .02), "C": (.08, .08, .02),
         "D": (.01, .01, .02), "E": (.14, .14, .02), "F": (.10, .10, .15)}
NOISE, PROBE_COST = 0.02, 0.03
TH, TH_HIGH, TH_COST = 0.05, 0.12, 0.10


def mission(salt, mid, kind=None):
    r = random.Random(f"{salt}|{mid}|m")
    return {"salt": salt, "mid": mid, "kind": kind or KINDS[mid % len(KINDS)],
            "static": [1.0, 24.0, 20.0, 18.0, 4.0], "r": r}


def probe(m):
    gb, gd, gc = PROBE[m["kind"]]
    r = m["r"]
    return gb + r.gauss(0, NOISE), gd + r.gauss(0, NOISE), gc + r.gauss(0, NOISE)


def op_score(m, op):
    return OP[m["kind"]][op] + m["r"].gauss(0, NOISE)


def run_level(level, m):
    if level == 0:
        return op_score(m, "breadth")
    gb, gd, gc = probe(m)
    if level == 5 and gc > TH_COST:
        op = "allocation"
    elif level >= 4 and gb > TH_HIGH and gd > TH_HIGH:
        op = "ensemble"
    elif gb <= TH and gd <= TH:
        op = "restart"
    elif gb > TH and gd > TH:
        op = "two_stage"
    else:
        op = "breadth" if gb >= gd else "depth"
    return op_score(m, op) - PROBE_COST


def oracle(m):
    return max(op_score(m, op) for op in OPS)


def run_salt(salt, gens=6):
    final = [mission(salt, 90000 + i) for i in range(48)]
    rows, level = [], 0
    for g in range(gens):
        dev = [mission(salt, 10000 + g * 100 + i) for i in range(40)]
        conf = [mission(salt, 30000 + g * 100 + i) for i in range(20)]
        cand = min(level + 1, 5)
        admitted = (statistics.mean(run_level(cand, m) for m in dev) >
                    statistics.mean(run_level(level, m) for m in dev) and
                    statistics.mean(run_level(cand, m) for m in conf) >
                    statistics.mean(run_level(level, m) for m in conf) and cand != level)
        if admitted:
            level = cand
        chain = [run_level(level, m) for m in final]
        parent = [run_level(level - (1 if admitted else 0), m) for m in final]
        rows.append({"salt": salt, "gen": g, "admitted": admitted, "level": level,
                     "chain": round(statistics.mean(chain), 6),
                     "parent": round(statistics.mean(parent), 6),
                     "fixed": {f"L{k}": round(statistics.mean(run_level(k, m) for m in final), 6)
                               for k in range(6)},
                     "oracle": round(statistics.mean(oracle(m) for m in final), 6),
                     "chain_scores": [round(x, 6) for x in chain],
                     "parent_scores": [round(x, 6) for x in parent]})
    return rows


def status(st):
    if st["mde80"] > 0.05:
        return "UNDERPOWERED"
    if st["mean_diff"] >= 0.05 and st["p"] / 2 < 0.05:
        return "CONFIRMED"
    if st["mean_diff"] <= -0.05 and st["p"] / 2 < 0.05:
        return "NEGATIVE"
    if st["ci95"][0] >= -0.05 and st["ci95"][1] <= 0.05:
        return "INFORMATIVE_NULL"
    return "INCONCLUSIVE"


def main() -> int:
    t0 = time.time()
    salts = [f"ksr43v3-{c}" for c in "abcdefgh"]
    rows = []
    for s in salts:
        rows += run_salt(s, gens=6)
    gens = 6
    curves = {a: [round(statistics.mean(r[a] for r in rows if r["gen"] == g), 6)
                  for g in range(gens)] for a in ("chain", "parent", "oracle")}
    for k in range(6):
        curves[f"fixed_L{k}"] = [round(statistics.mean(r["fixed"][f"L{k}"] for r in rows
                                                      if r["gen"] == g), 6) for g in range(gens)]

    # fixed rung steps on the final suite (independent fresh draws per level)
    lv = {k: [] for k in range(6)}
    for s in salts:
        for i in range(48):
            for k in range(6):
                lv[k].append(run_level(k, mission(s, 90000 + i)))
    steps = {}
    for lo in range(5):
        st = paired(lv[lo + 1], lv[lo])
        st.update({"n": len(lv[lo + 1]), "sesoi": 0.05})
        st["status"] = status(st)
        steps[f"L{lo+1}_vs_L{lo}"] = st

    desc = {}
    for g in range(1, gens):
        a = [x for r in rows if r["gen"] == g for x in r["chain_scores"]]
        c = [x for r in rows if r["gen"] == g for x in r["parent_scores"]]
        st = paired(a, c)
        st.update({"n": len(a), "sesoi": 0.05})
        st["status"] = status(st)
        desc[f"gen{g}_vs_gen{g-1}"] = st

    chain = [x for r in rows if r["gen"] == gens - 1 for x in r["chain_scores"]]
    contrasts = {}
    for k in (4, 5):
        st = paired(chain, lv[k])
        st.update({"n": len(chain), "sesoi": 0.05})
        st["status"] = status(st)
        contrasts[f"CHAIN_vs_FIXED_L{k}"] = st

    doc = {
        "schema": "cain42.ksr43.v3.six_kind.v1",
        "status_line": "AGI: NOT ESTABLISHED \u00b7 RSI: EXPERIMENTAL \u00b7 LEVEL E: NOT ESTABLISHED",
        "salts": salts, "gens": gens, "kinds": list(KINDS), "operators": list(OPS),
        "curves": curves, "fixed_rung_steps": steps, "descendant_vs_ancestor": desc,
        "contrasts": contrasts,
        "final_levels": [r["level"] for r in rows if r["gen"] == gens - 1],
        "fixed_means": {f"L{k}": round(statistics.mean(lv[k]), 6) for k in range(6)},
        "reading": ("Each fixed rung can be real. The compounding test is CHAIN vs "
                    "FIXED_L5: if null, the six-kind ladder is capability expansion, "
                    "not compounding beyond a fixed composition."),
        "limitations": ["constructed payoff-table world", "declared operator ladder",
                        "no external reproduction"],
        "wall_clock_s": round(time.time() - t0, 2), "model_calls": 0,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "KSR43_V3_SIX_KIND.json").write_text(json.dumps(doc, indent=2) + "\n")
    print(json.dumps({"fixed_means": doc["fixed_means"],
                      "fixed_rung_steps": {k: {kk: v[kk] for kk in ("mean_diff", "ci95", "mde80", "status")}
                                           for k, v in steps.items()},
                      "descendant": {k: {kk: v[kk] for kk in ("mean_diff", "ci95", "mde80", "status")}
                                     for k, v in desc.items()},
                      "contrasts": {k: {kk: v[kk] for kk in ("mean_diff", "ci95", "mde80", "status")}
                                    for k, v in contrasts.items()},
                      "final_levels": doc["final_levels"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
