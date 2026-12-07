#!/usr/bin/env python3
"""KSR-41: does a cost-sensitive router mechanism improve across generations?

The mission kind is response-identifiable, not feature-identifiable. A router
chooses which operators to probe (cost PROBE each), then deploys the remaining
budget on the operator with the best probe response.

Mechanism space: probe subset (size 0..3). The generation-0 ancestor probes all
three. Each generation may adopt a different probe subset if it wins on fresh
validation missions. The adopted mechanism is then scored on fresh held-out test
missions. DESCENDANT vs ANCESTOR is the recursive-improvement test.

Controls
  ANCESTOR              generation-0 router, frozen
  BEST_FIXED_PORTFOLIO  best single global operator, no routing, full budget
  RANDOM                uniform operator, full budget
  ORACLE                per-mission best operator at full budget (upper bound)
  CHAIN                 inherited router, improved each generation

    python3 scripts/ksr41/router_chain.py --gens 5 --val 5 --test 7 --workers 3
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from cain.decidability.stats import paired
from cain.ksr41.world import BUDGET, OPS, PROBE, BUDGETS, MissionBank

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts" / "ksr41"
SALT = "ksr41-router-2026-12-05"
SESOI = 0.05
MARGIN = 0.01
PROBE_SETS = [(0, 1, 2), (0, 1), (0, 2), (1, 2), (0,), (1,), (2,), ()]


def job(a):
    gen, split, wid = a
    return gen, split, MissionBank(f"{SALT}-g{gen}-{split}", wid).to_dict()


def evaluate(probe_set, bank, global_op):
    """Router: probe the subset, deploy remaining budget on best probe response."""
    ps = tuple(probe_set)
    cost = len(ps) * PROBE
    budget = BUDGET - cost
    such = [b for b in BUDGETS if b <= budget]
    if not such:
        budget = BUDGETS[-1]
    else:
        budget = max(such)
    if ps:
        # if the exact remaining budget is not tabulated, use the nearest lower
        op = max(ps, key=lambda k: bank["probes"][k])
    else:
        op = global_op
    return float(bank["deploy"][str(op)][str(budget)])


def score_router(probe_set, banks, global_op):
    return statistics.fmean(evaluate(probe_set, b, global_op) for b in banks)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gens", type=int, default=5)
    ap.add_argument("--val", type=int, default=5)
    ap.add_argument("--test", type=int, default=7)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    jobs = [(g, s, w) for g in range(a.gens) for s in ("val", "test")
            for w in range(a.val if s == "val" else a.test)]
    t0 = time.time()
    banks = {"val": {}, "test": {}}
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for g, s, d in ex.map(job, jobs, chunksize=1):
            banks[s].setdefault(g, []).append(d)
            print(f"{sum(len(v) for v in banks['val'].values()) + sum(len(v) for v in banks['test'].values())}"
                  f"/{len(jobs)} g{g} {s} w{d['world_id']} kind={d['kind']} {time.time()-t0:.0f}s",
                  flush=True)

    curves = {"CHAIN": [], "ANCESTOR": [], "BEST_FIXED": [], "RANDOM": [], "ORACLE": []}
    chosen = []
    incumbent = (0, 1, 2)              # generation-0 ancestor probes all three
    rng = random.Random(20261205)

    for g in range(a.gens):
        val = banks["val"][g]
        test = banks["test"][g]
        global_op = max(range(len(OPS)),
                        key=lambda k: statistics.fmean(b["deploy"][str(k)][str(BUDGET)]
                                                       for b in val))
        cand = sorted({tuple(sorted(p)) for p in PROBE_SETS})
        ordered = [tuple(sorted(incumbent))] + [p for p in cand if p != tuple(sorted(incumbent))]
        vals = {p: score_router(p, val, global_op) for p in ordered}
        best = max(ordered, key=lambda p: (vals[p], -len(p)))
        if vals[best] > vals[tuple(sorted(incumbent))] + MARGIN:
            incumbent = best
        chosen.append({"gen": g, "probe_set": list(incumbent),
                       "val_score": round(vals[incumbent], 6),
                       "vals": {str(k): round(v, 6) for k, v in vals.items()}})

        curves["CHAIN"].append(round(score_router(incumbent, test, global_op), 6))
        curves["ANCESTOR"].append(round(score_router((0, 1, 2), test, global_op), 6))
        curves["BEST_FIXED"].append(round(statistics.fmean(
            b["deploy"][str(global_op)][str(BUDGET)] for b in test), 6))
        curves["RANDOM"].append(round(statistics.fmean(
            b["deploy"][str(rng.randrange(len(OPS)))][str(BUDGET)] for b in test), 6))
        curves["ORACLE"].append(round(statistics.fmean(
            max(b["deploy"][str(k)][str(BUDGET)] for k in range(len(OPS))) for b in test), 6))

    # final-generation paired contrasts on the test set
    final = banks["test"][a.gens - 1]
    global_op = max(range(len(OPS)),
                    key=lambda k: statistics.fmean(b["deploy"][str(k)][str(BUDGET)]
                                                   for b in banks["val"][a.gens - 1]))
    chain_scores = [evaluate(incumbent, b, global_op) for b in final]
    contrasts = {}
    for name, arm in (
        ("CHAIN_vs_ANCESTOR", [evaluate((0, 1, 2), b, global_op) for b in final]),
        ("CHAIN_vs_BEST_FIXED", [b["deploy"][str(global_op)][str(BUDGET)] for b in final]),
        ("CHAIN_vs_ORACLE", [max(b["deploy"][str(k)][str(BUDGET)] for k in range(len(OPS)))
                             for b in final]),
    ):
        st = paired(chain_scores, arm)
        st.update({"sesoi": SESOI})
        st["status"] = ("UNDERPOWERED" if st["mde80"] > SESOI else
                        "CONFIRMED" if st["mean_diff"] >= SESOI and st["p"] / 2 < 0.05 else
                        "NEGATIVE" if st["mean_diff"] <= -SESOI and st["p"] / 2 < 0.05 else
                        "INFORMATIVE_NULL" if st["ci95"][0] >= -SESOI and st["ci95"][1] <= SESOI
                        else "INCONCLUSIVE")
        contrasts[name] = st

    doc = {
        "schema": "cain42.ksr41.router_chain.v1",
        "status_line": "AGI: NOT ESTABLISHED \u00b7 RSI: EXPERIMENTAL \u00b7 LEVEL E: NOT ESTABLISHED",
        "salt": SALT, "gens": a.gens, "val_missions": a.val, "test_missions": a.test,
        "budget": BUDGET, "probe_cost": PROBE, "budgets": list(BUDGETS),
        "kinds_by_gen": {g: [b["kind"] for b in banks["test"][g]] for g in range(a.gens)},
        "curves": curves, "chosen": chosen,
        "final_probe_set": list(incumbent),
        "contrasts": contrasts,
        "reading": ("Response-identifiable routing can beat a fixed global operator. "
                    "Recursive improvement requires CHAIN to beat ANCESTOR on fresh "
                    "test missions with MDE <= SESOI; a tie is not compounding."),
        "limitations": ["constructed response-identifiable substrate",
                        "router mechanism search only (probe subset)",
                        "no external reproduction"],
        "wall_clock_s": round(time.time() - t0, 2), "model_calls": 0,
    }
    dest = Path(a.out) if a.out else OUT / "KSR41_ROUTER_CHAIN.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(doc, indent=2) + "\n")
    print(json.dumps({"curves": curves, "final_probe_set": list(incumbent),
                      "contrasts": {k: {kk: v[kk] for kk in
                                        ("mean_diff", "ci95", "mde80", "p", "status")}
                                    for k, v in contrasts.items()}}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
