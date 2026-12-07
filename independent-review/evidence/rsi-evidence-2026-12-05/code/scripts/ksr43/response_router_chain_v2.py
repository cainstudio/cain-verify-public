#!/usr/bin/env python3
"""KSR-43 v2 — fourth mission kind requiring a new operator (ensemble).

This extends the KSR-43 simulation with kind E, whose best response is the
`ensemble` operator (run two operators, keep the better result). The chain's G4
adds the ensemble component.

Two controls are mandatory after the KSR-43 audit:

  FIXED_L3   the strongest fixed composition in the *old* space
  FIXED_L4   the strongest fixed composition in the *expanded* space, deployed at G0

A gain over FIXED_L3 is capability expansion. A gain over FIXED_L4 is what would
be required to claim recursive improvement beyond a fixed composition.

    python3 scripts/ksr43/response_router_chain_v2.py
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
KINDS = ("A", "B", "C", "D", "E")
OPS = ("breadth", "depth", "two_stage", "restart", "ensemble")

OP = {
    "A": {"breadth": 0.75, "depth": 0.05, "two_stage": 0.30, "restart": 0.20, "ensemble": 0.55},
    "B": {"breadth": 0.05, "depth": 0.85, "two_stage": 0.30, "restart": 0.20, "ensemble": 0.60},
    "C": {"breadth": 0.30, "depth": 0.30, "two_stage": 0.65, "restart": 0.20, "ensemble": 0.50},
    "D": {"breadth": 0.15, "depth": 0.15, "two_stage": 0.20, "restart": 0.80, "ensemble": 0.35},
    "E": {"breadth": 0.25, "depth": 0.25, "two_stage": 0.35, "restart": 0.20, "ensemble": 0.90},
}
PROBE = {"A": (0.18, 0.01), "B": (0.01, 0.18), "C": (0.08, 0.08),
         "D": (0.01, 0.01), "E": (0.15, 0.15)}
NOISE = 0.02
PROBE_COST = 0.03
TH = 0.05
TH_HIGH = 0.11


def mission(salt, mid, kind=None):
    r = random.Random(f"{salt}|{mid}|m")
    return {"salt": salt, "mid": mid, "kind": kind or KINDS[mid % len(KINDS)],
            "static": [1.0, 24.0, 20.0, 18.0, 4.0], "r": r}


def probe(m):
    gb, gd = PROBE[m["kind"]]
    r = m["r"]
    return gb + r.gauss(0, NOISE), gd + r.gauss(0, NOISE)


def op_score(m, op):
    return OP[m["kind"]][op] + m["r"].gauss(0, NOISE)


def run_level(level, m):
    if level == 0:
        return op_score(m, "breadth")
    gb, gd = probe(m)
    if level == 1:
        op = "breadth" if gb >= gd else "depth"
    elif level == 2:
        op = "two_stage" if (gb > TH and gd > TH) else ("breadth" if gb >= gd else "depth")
    elif level == 3:
        if gb <= TH and gd <= TH:
            op = "restart"
        elif gb > TH and gd > TH:
            op = "two_stage"
        else:
            op = "breadth" if gb >= gd else "depth"
    else:
        if gb > TH_HIGH and gd > TH_HIGH:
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


def run_salt(salt, gens=5):
    final = [mission(salt, 90000 + i) for i in range(48)]
    rows, level = [], 0
    for g in range(gens):
        dev = [mission(salt, 10000 + g * 100 + i) for i in range(40)]
        conf = [mission(salt, 30000 + g * 100 + i) for i in range(20)]
        cand = min(level + 1, 4)
        dev_c = statistics.mean(run_level(cand, m) for m in dev)
        dev_p = statistics.mean(run_level(level, m) for m in dev)
        conf_c = statistics.mean(run_level(cand, m) for m in conf)
        conf_p = statistics.mean(run_level(level, m) for m in conf)
        admitted = (dev_c > dev_p) and (conf_c > conf_p) and cand != level
        if admitted:
            level = cand
        chain = [run_level(level, m) for m in final]
        parent = [run_level(level - (1 if admitted else 0), m) for m in final]
        rows.append({"salt": salt, "gen": g, "admitted": admitted, "level": level,
                     "chain": round(statistics.mean(chain), 6),
                     "parent": round(statistics.mean(parent), 6),
                     "fixed_l3": round(statistics.mean(run_level(3, m) for m in final), 6),
                     "fixed_l4": round(statistics.mean(run_level(4, m) for m in final), 6),
                     "fixed_l0": round(statistics.mean(run_level(0, m) for m in final), 6),
                     "oracle": round(statistics.mean(oracle(m) for m in final), 6),
                     "chain_scores": [round(x, 6) for x in chain],
                     "parent_scores": [round(x, 6) for x in parent]})
    return rows, final


def mk_status(st):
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
    salts = [f"ksr43v2-{c}" for c in "abcdefgh"]
    rows, finals = [], {}
    for s in salts:
        r, f = run_salt(s, gens=5)
        rows += r
        finals[s] = f
    gens = 5
    curves = {a: [round(statistics.mean(r[a] for r in rows if r["gen"] == g), 6)
                  for g in range(gens)]
              for a in ("chain", "parent", "fixed_l0", "fixed_l3", "fixed_l4", "oracle")}

    desc = {}
    for g in range(1, gens):
        a, c = [], []
        for r in rows:
            if r["gen"] != g:
                continue
            a += r["chain_scores"]
            c += r["parent_scores"]
        st = paired(a, c)
        st.update({"n": len(a), "sesoi": 0.05})
        st["status"] = mk_status(st)
        desc[f"G{g}_vs_G{g-1}"] = st

    def contrast(level):
        a, c = [], []
        for r in rows:
            if r["gen"] != gens - 1:
                continue
            s = r["salt"]
            a += r["chain_scores"]
            c += [run_level(level, m) for m in finals[s]]
        st = paired(a, c)
        st.update({"n": len(a), "sesoi": 0.05})
        st["status"] = mk_status(st)
        return st

    contrasts = {
        "CHAIN_vs_FIXED_L0": contrast(0),
        "CHAIN_vs_FIXED_L3": contrast(3),
        "CHAIN_vs_FIXED_L4": contrast(4),
    }
    # does the new operator itself add value as a fixed composition?
    l3, l4 = [], []
    for s in salts:
        for m in finals[s]:
            l3.append(run_level(3, m))
            l4.append(run_level(4, m))
    st = paired(l4, l3)
    st.update({"n": len(l4), "sesoi": 0.05})
    st["status"] = mk_status(st)
    contrasts["FIXED_L4_vs_FIXED_L3"] = st

    doc = {
        "schema": "cain42.ksr43.v2.fourth_kind.v1",
        "status_line": "AGI: NOT ESTABLISHED \u00b7 RSI: EXPERIMENTAL \u00b7 LEVEL E: NOT ESTABLISHED",
        "salts": salts, "gens": gens, "kinds": list(KINDS), "operators": list(OPS),
        "curves": curves, "descendant_vs_ancestor": desc, "contrasts": contrasts,
        "final_levels": [r["level"] for r in rows if r["gen"] == gens - 1],
        "reading": ("FIXED_L4 vs FIXED_L3 shows whether the new operator adds value "
                    "as a fixed composition. CHAIN vs FIXED_L4 is the compounding "
                    "test: if it is null, the gain is capability expansion, not "
                    "recursive improvement beyond a fixed composition."),
        "limitations": ["constructed payoff-table world", "declared operator ladder",
                        "no external reproduction"],
        "wall_clock_s": round(time.time() - t0, 2), "model_calls": 0,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "KSR43_V2_FOURTH_KIND.json").write_text(json.dumps(doc, indent=2) + "\n")
    print(json.dumps({"curves": curves,
                      "descendant": {k: {kk: v[kk] for kk in ("mean_diff", "ci95", "mde80", "status")}
                                     for k, v in desc.items()},
                      "contrasts": {k: {kk: v[kk] for kk in ("mean_diff", "ci95", "mde80", "status")}
                                    for k, v in contrasts.items()},
                      "final_levels": doc["final_levels"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
