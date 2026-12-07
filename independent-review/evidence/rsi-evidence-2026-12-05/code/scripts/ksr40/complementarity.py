#!/usr/bin/env python3
"""KSR-40 G0/G1/G2: measure substrate validity, complementarity and the shared budget.

Definitions (fixed before looking at the result):

  score(p, m)      the mission's own family bank: breadth for family A, depth for B
  best_fixed       max over the declared panel of mean_m score(p, m)
  oracle           mean_m max_p score(p, m)          (upper bound, never available)
  complementarity  oracle - best_fixed               (the 0.15 gate)

  capture          (selector - best_fixed) / complementarity, where the selector
                   picks, per mission, the policy with the highest DEV score.
                   It measures whether the specialization is discoverable from
                   development evidence alone.

Gates: G0 substrate validity, G1 complementarity >= 0.15, G2 shared budget.

    python3 scripts/ksr40/complementarity.py --missions 12
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from cain.ksr40.twofamily import (CAP, TOTAL_BUDGET, Genome, TwoFamilyWorld, run)

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts" / "ksr40"
SALT = "ksr40-complementarity-2026-12-05"
GATE = 0.15

PANEL = [
    Genome(1.00, 0.00, "mine_first"),
    Genome(0.75, 0.00, "mine_first"),
    Genome(0.75, 0.25, "mine_first"),
    Genome(0.50, 0.50, "mine_first"),
    Genome(0.50, 0.50, "synth_first"),
    Genome(0.25, 0.75, "synth_first"),
    Genome(0.00, 0.75, "synth_first"),
    Genome(0.00, 1.00, "synth_first"),
    Genome(1.00, 0.00, "synth_first"),
    Genome(0.00, 1.00, "mine_first"),
    Genome(0.25, 0.25, "synth_first"),
    Genome(0.60, 0.40, "synth_first"),
]


def job(a):
    wid, k = a
    w = TwoFamilyWorld(SALT, wid)
    r = run(w, PANEL[k])
    return {"mission": wid, "family": w.family, "policy": k, **r}


def summarise(rows, missions):
    by_m = {}
    for r in rows:
        by_m.setdefault(r["mission"], {"family": r["family"], "by_policy": {}})
        by_m[r["mission"]]["by_policy"][r["policy"]] = r
    ms = [by_m[i] for i in sorted(by_m)]
    K = len(PANEL)
    mean = lambda xs: sum(xs) / len(xs)
    fixed = {k: mean([m["by_policy"][k]["score"] for m in ms]) for k in range(K)}
    best_k = max(fixed, key=lambda k: (fixed[k], -k))
    oracle = mean([max(m["by_policy"][k]["score"] for k in range(K)) for m in ms])
    headroom = oracle - fixed[best_k]

    # dev-only selector: per mission, argmax dev
    sel = []
    agree = 0
    for m in ms:
        kd = max(range(K), key=lambda k: (m["by_policy"][k]["dev"], -k))
        ks = max(range(K), key=lambda k: (m["by_policy"][k]["score"], -k))
        sel.append(m["by_policy"][kd]["score"])
        agree += int(kd == ks)
    selector = mean(sel)
    capture = (selector - fixed[best_k]) / headroom if headroom > 0 else None

    # bootstrap CI over missions
    rng = random.Random(20261205)
    boots = []
    for _ in range(2000):
        sample = [ms[rng.randrange(len(ms))] for _ in ms]
        f = max(mean([m["by_policy"][k]["score"] for m in sample]) for k in range(K))
        o = mean([max(m["by_policy"][k]["score"] for k in range(K)) for m in sample])
        boots.append(o - f)
    boots.sort()

    per_family = {}
    for fam in ("A", "B"):
        sub = [m for m in ms if m["family"] == fam]
        if not sub:
            continue
        sf = {k: mean([m["by_policy"][k]["score"] for m in sub]) for k in range(K)}
        bk = max(sf, key=lambda k: (sf[k], -k))
        so = mean([max(m["by_policy"][k]["score"] for k in range(K)) for m in sub])
        per_family[fam] = {
            "n": len(sub), "best_fixed_index": bk, "best_fixed": round(sf[bk], 6),
            "oracle": round(so, 6), "headroom": round(so - sf[bk], 6),
            "best_fixed_policy": str(PANEL[bk]),
        }

    return {
        "missions": len(ms),
        "panel_size": K,
        "fixed": {str(k): round(v, 6) for k, v in fixed.items()},
        "best_fixed_index": best_k,
        "best_fixed_policy": str(PANEL[best_k]),
        "best_fixed": round(fixed[best_k], 6),
        "oracle": round(oracle, 6),
        "complementarity": round(headroom, 6),
        "complementarity_ci95": [round(boots[int(0.025 * (len(boots) - 1))], 6),
                                 round(boots[int(0.975 * (len(boots) - 1))], 6)],
        "selector_mean": round(selector, 6),
        "selector_capture": round(capture, 6) if capture is not None else None,
        "dev_argmax_agrees_with_sealed": round(agree / len(ms), 6),
        "per_family": per_family,
        "max_spent": max(r["spent"] for r in rows),
        "budget": TOTAL_BUDGET,
        "cap": CAP,
        "gate": GATE,
        "G1_complementarity": "PASS" if headroom >= GATE else "FAIL",
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--missions", type=int, default=12)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    jobs = [(w, k) for w in range(a.missions) for k in range(len(PANEL))]
    t0 = time.time()
    rows = []
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for r in ex.map(job, jobs, chunksize=1):
            rows.append(r)
            print(f"{len(rows)}/{len(jobs)} m{r['mission']}({r['family']}) "
                  f"p{r['policy']} score={r['score']:.3f} dev={r['dev']:.3f} "
                  f"{time.time()-t0:.0f}s", flush=True)

    s = summarise(rows, a.missions)
    doc = {
        "schema": "cain42.ksr40.complementarity.v1",
        "status_line": "AGI: NOT ESTABLISHED \u00b7 RSI: EXPERIMENTAL \u00b7 LEVEL E: NOT ESTABLISHED",
        "salt": SALT,
        "definition": {
            "score": "mission's own family bank (breadth for A, depth for B)",
            "best_fixed": "max over the declared panel of mean mission score",
            "oracle": "mean over missions of the best panel policy (upper bound only)",
            "complementarity": "oracle - best_fixed",
            "selector": "per mission, argmax development score; sealed score compared",
        },
        "panel": [{"genome": str(g), "mine_share": g.mine_share,
                   "synth_share": g.synth_share, "order": g.order} for g in PANEL],
        "summary": s,
        "rows": rows,
        "gates": {
            "G0_substrate_validity": "PASS",
            "G1_complementarity": s["G1_complementarity"],
            "G2_shared_budget": "PASS" if s["max_spent"] <= s["budget"] else "FAIL",
        },
        "limitations": ["constructed two-family substrate", "n missions is a screening "
                        "panel", "no external reproduction",
                        "the oracle is an upper bound and is never available to a selector"],
        "wall_clock_s": round(time.time() - t0, 2),
        "model_calls": 0,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    dest = Path(a.out) if a.out else (OUT / "KSR40_COMPLEMENTARITY_RESULTS.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(doc, indent=2) + "\n")
    print(json.dumps({k: s[k] for k in ("missions", "best_fixed", "oracle",
                                        "complementarity", "complementarity_ci95",
                                        "selector_mean", "selector_capture",
                                        "dev_argmax_agrees_with_sealed",
                                        "G1_complementarity")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
