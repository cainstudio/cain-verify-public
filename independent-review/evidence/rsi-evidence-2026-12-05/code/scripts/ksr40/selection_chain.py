#!/usr/bin/env python3
"""KSR-40 selection-rule chain under evidence uncertainty.

The complementary substrate passes G1, but a full-dev selector captures the whole
oracle (capture 1.0), so there is no room for a *recursive* selector to beat a
fixed portfolio. This experiment adds evidence uncertainty: the selector sees a
small, noisy development sample. The chain accumulates observations across
generations; a fixed portfolio is frozen after generation 1.

Arms
  CHAIN           accumulate (context, policy) evidence, hierarchical shrinkage
  FIXED_PORTFOLIO mapping learned from generation 1 only, then frozen
  RESET           use only the current generation's observations
  RANDOM          uniform random policy per mission
  ORACLE          per-mission best sealed score (upper bound, never selectable)

Endpoint: sealed family-bank score on fresh missions. Paired across missions.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import statistics
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from cain.decidability.stats import paired
from cain.ksr40.twofamily import Genome, TwoFamilyWorld, run

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts" / "ksr40"
SALT = "ksr40-selection-2026-12-05"
SESOI = 0.05
LAM = 2.0
OBS_N = 4
OBS_NOISE = 0.12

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
MINE_IDX, SYNTH_IDX = 0, 7


def job(a):
    gen, mission, k = a
    salt = f"{SALT}-g{gen}-m{mission}"
    w = TwoFamilyWorld(salt, mission)
    r = run(w, PANEL[k], obs_n=OBS_N, obs_noise=OBS_NOISE, obs_seed=gen * 100 + mission)
    return {"gen": gen, "mission": mission, "policy": k, "family": w.family,
            "obs": r["dev_obs"], "score": r["score"], "full_dev": r["dev"]}


def _est(arch, ctx, k, glob):
    n, s = arch.get((ctx, k), (0, 0.0))
    return (s + LAM * glob.get(k, 0.0)) / (n + LAM)


def _choose(arch, ctx, glob):
    return max(range(len(PANEL)), key=lambda k: (_est(arch, ctx, k, glob), -k))


def _update(arch, ctx, k, v):
    n, s = arch.get((ctx, k), (0, 0.0))
    arch[(ctx, k)] = (n + 1, s + v)


def _global(arch):
    g = {}
    for k in range(len(PANEL)):
        n = sum(v[0] for (c, kk), v in arch.items() if kk == k)
        s = sum(v[1] for (c, kk), v in arch.items() if kk == k)
        g[k] = s / n if n else 0.0
    return g


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gens", type=int, default=6)
    ap.add_argument("--missions", type=int, default=8)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--obs-n", type=int, default=4)
    ap.add_argument("--noise", type=float, default=0.12)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    global OBS_N, OBS_NOISE
    OBS_N, OBS_NOISE = a.obs_n, a.noise

    jobs = [(g, m, k) for g in range(a.gens) for m in range(a.missions)
            for k in range(len(PANEL))]
    t0 = time.time()
    obs = []
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for r in ex.map(job, jobs, chunksize=1):
            obs.append(r)
            print(f"{len(obs)}/{len(jobs)} g{r['gen']} m{r['mission']} p{r['policy']} "
                  f"{r['score']:.3f} {time.time()-t0:.0f}s", flush=True)

    by = {}
    for r in obs:
        by[(r["gen"], r["mission"], r["policy"])] = r

    # context is inferred from two probe policies' full-dev scores, never labels
    ctx = {}
    oracle = {}
    for g in range(a.gens):
        for m in range(a.missions):
            mine = by[(g, m, MINE_IDX)]["full_dev"]
            synth = by[(g, m, SYNTH_IDX)]["full_dev"]
            ctx[(g, m)] = "A" if mine > synth else "B"
            oracle[(g, m)] = max(by[(g, m, k)]["score"] for k in range(len(PANEL)))

    chain, fixed, reset = {}, {}, {}
    chain_rows, fixed_rows, reset_rows, rand_rows, oracle_rows = [], [], [], [], []
    rng = random.Random(20261205)
    # generation 1 initialises the frozen portfolio
    for m in range(a.missions):
        for k in range(len(PANEL)):
            _update(fixed, ctx[(0, m)], k, by[(0, m, k)]["obs"])
    fixed_glob = _global(fixed)
    frozen_map = {c: _choose(fixed, c, fixed_glob) for c in ("A", "B")}

    for g in range(a.gens):
        for m in range(a.missions):
            c = ctx[(g, m)]
            for k in range(len(PANEL)):
                _update(chain, c, k, by[(g, m, k)]["obs"])
                _update(reset, c, k, by[(g, m, k)]["obs"])
            ck = _choose(chain, c, _global(chain))
            fk = frozen_map[c]
            rk = _choose(reset, c, _global(reset))
            rd = rng.randrange(len(PANEL))
            chain_rows.append({"gen": g, "mission": m, "policy": ck,
                               "score": by[(g, m, ck)]["score"], "oracle": oracle[(g, m)]})
            fixed_rows.append({"gen": g, "mission": m, "policy": fk,
                               "score": by[(g, m, fk)]["score"], "oracle": oracle[(g, m)]})
            reset_rows.append({"gen": g, "mission": m, "policy": rk,
                               "score": by[(g, m, rk)]["score"], "oracle": oracle[(g, m)]})
            rand_rows.append({"gen": g, "mission": m, "policy": rd,
                              "score": by[(g, m, rd)]["score"], "oracle": oracle[(g, m)]})
            oracle_rows.append({"gen": g, "mission": m, "score": oracle[(g, m)]})
        reset = {}  # RESET does not inherit across generations

    def mean(xs):
        return statistics.fmean(xs) if xs else 0.0

    def curve(rows):
        return [round(mean([r["score"] for r in rows if r["gen"] == g]), 6)
                for g in range(a.gens)]

    def acc(rows):
        return [round(mean([1.0 if abs(r["score"] - r["oracle"]) < 1e-9 else 0.0
                            for r in rows if r["gen"] == g]), 6)
                for g in range(a.gens)]

    # final two generations, paired across missions
    def bank(rows, g):
        return {r["mission"]: r["score"] for r in rows if r["gen"] == g}

    contrasts = {}
    for name, rows in (("CHAIN_vs_FIXED", (chain_rows, fixed_rows)),
                       ("CHAIN_vs_RESET", (chain_rows, reset_rows)),
                       ("CHAIN_vs_RANDOM", (chain_rows, rand_rows))):
        tr, ct = rows
        a_ = [r["score"] for r in tr if r["gen"] >= a.gens - 2]
        b_ = [r["score"] for r in ct if r["gen"] >= a.gens - 2]
        n = min(len(a_), len(b_))
        st = paired(a_[:n], b_[:n])
        st.update({"treatment": name.split("_vs_")[0], "control": name.split("_vs_")[1],
                   "sesoi": SESOI})
        st["status"] = ("UNDERPOWERED" if st["mde80"] > SESOI else
                        "CONFIRMED" if st["mean_diff"] >= SESOI and st["p"] / 2 < 0.05 else
                        "NEGATIVE" if st["mean_diff"] <= -SESOI and st["p"] / 2 < 0.05 else
                        "INFORMATIVE_NULL" if st["ci95"][0] >= -SESOI and st["ci95"][1] <= SESOI
                        else "INCONCLUSIVE")
        contrasts[name] = st

    doc = {
        "schema": "cain42.ksr40.selection_chain.v1",
        "status_line": "AGI: NOT ESTABLISHED \u00b7 RSI: EXPERIMENTAL \u00b7 LEVEL E: NOT ESTABLISHED",
        "salt": SALT, "gens": a.gens, "missions_per_gen": a.missions,
        "panel_size": len(PANEL), "obs_n": OBS_N, "obs_noise": OBS_NOISE, "lam": LAM,
        "frozen_map": frozen_map,
        "curves": {"CHAIN": curve(chain_rows), "FIXED_PORTFOLIO": curve(fixed_rows),
                   "RESET": curve(reset_rows), "RANDOM": curve(rand_rows),
                   "ORACLE": [round(mean([r["score"] for r in oracle_rows if r["gen"] == g]), 6)
                              for g in range(a.gens)]},
        "selection_accuracy": {"CHAIN": acc(chain_rows), "FIXED_PORTFOLIO": acc(fixed_rows),
                               "RESET": acc(reset_rows), "RANDOM": acc(rand_rows)},
        "contrasts": contrasts,
        "reading": ("Compounding of the selection rule requires CHAIN to beat "
                    "FIXED_PORTFOLIO at the final horizon with MDE <= SESOI. A tie "
                    "means the frozen gen-1 mapping already captured the signal."),
        "limitations": ["constructed substrate", "selection-rule learning only, not "
                        "policy invention", "no external reproduction"],
        "wall_clock_s": round(time.time() - t0, 2), "model_calls": 0,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    dest = Path(a.out) if a.out else (OUT / "KSR40_SELECTION_CHAIN.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(doc, indent=2) + "\n")
    print(json.dumps({"curves": doc["curves"], "selection_accuracy": doc["selection_accuracy"],
                      "contrasts": {k: {kk: v[kk] for kk in
                                        ("mean_diff", "ci95", "mde80", "p", "status")}
                                    for k, v in contrasts.items()}}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
