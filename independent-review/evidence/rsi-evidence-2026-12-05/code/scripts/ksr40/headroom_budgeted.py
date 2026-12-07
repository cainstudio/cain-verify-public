#!/usr/bin/env python3
"""KSR-40 headroom sweep: does a shared binding budget create policy complementarity?

Measures best-fixed vs per-mission oracle on typed missions for several total
mission budgets. The gate is 0.15. If any budget crosses it on fresh salts, the
substrate can host a compounding test; if none does, the substrate bound stands.

    python3 scripts/ksr40/headroom_budgeted.py --missions 6 --budgets 640,320,240
"""
from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from cain.ksr24 import substrate as S
from cain.ksr39.engine import PORTFOLIO
from cain.ksr40.budgeted import headroom, run_typed_budgeted

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts" / "ksr40"
SALT = "ksr40-budget-sweep-2026-12-05"
GATE = 0.15


def job(a):
    wid, k, total = a
    w = S.MultiDomainWorld(SALT, wid, "perm_deep")
    return {"mission": wid, "policy": k, "total": total,
            **run_typed_budgeted(w, PORTFOLIO[k], f"ksr40|{wid}|{k}|{total}", total)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--missions", type=int, default=6)
    ap.add_argument("--budgets", default="640,320,240")
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    budgets = [int(x) for x in a.budgets.split(",")]
    jobs = [(w, k, b) for b in budgets for w in range(a.missions) for k in range(len(PORTFOLIO))]

    t0 = time.time()
    rows = []
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for r in ex.map(job, jobs, chunksize=1):
            rows.append(r)
            print(f"{len(rows)}/{len(jobs)} w{r['mission']} p{r['policy']} b{r['total']} "
                  f"{r['score']:.3f} {time.time()-t0:.0f}s", flush=True)

    results = {}
    for b in budgets:
        br = [r for r in rows if r["total"] == b]
        by_m = {}
        for r in br:
            by_m.setdefault(r["mission"], {"mission": r["mission"], "type": r["type"],
                                           "by_policy": {}})
            by_m[r["mission"]]["by_policy"][r["policy"]] = r
        mm = [by_m[i] for i in sorted(by_m)]
        h = headroom(mm)
        h["gate"] = GATE
        h["verdict"] = "HEADROOM_OK" if h["headroom"] >= GATE else "BLOCKED_SUBSTRATE"
        results[str(b)] = h

    doc = {
        "schema": "cain42.ksr40.headroom_budgeted.v1",
        "status_line": "AGI: NOT ESTABLISHED \u00b7 RSI: EXPERIMENTAL \u00b7 LEVEL E: NOT ESTABLISHED",
        "salt": SALT, "missions": a.missions, "budgets": budgets,
        "portfolio": [p.to_list() for p in PORTFOLIO],
        "results": results,
        "gate": GATE,
        "best_headroom": max(h["headroom"] for h in results.values()),
        "verdict": ("HEADROOM_OK" if max(h["headroom"] for h in results.values()) >= GATE
                    else "BLOCKED_SUBSTRATE"),
        "reading": ("The gate is on complementarity (oracle - best fixed). It says "
                    "whether a context-dependent choice exists, not whether the "
                    "engine can find it."),
        "limitations": ["constructed perm_deep substrate", "6 missions per budget",
                        "n is a screening panel, not a confirmatory study",
                        "no external reproduction"],
        "wall_clock_s": round(time.time() - t0, 2), "model_calls": 0,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "KSR40_HEADROOM_BUDGETED.json").write_text(json.dumps(doc, indent=2) + "\n")
    print(json.dumps({"verdict": doc["verdict"], "best_headroom": doc["best_headroom"],
                      "results": {k: {"best_fixed": v["best_fixed_mean"],
                                      "oracle": v["oracle"],
                                      "headroom": v["headroom"],
                                      "verdict": v["verdict"]}
                                  for k, v in results.items()}}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
