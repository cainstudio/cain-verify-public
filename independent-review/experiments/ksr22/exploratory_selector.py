#!/usr/bin/env python3
"""KSR-22 exploratory selector attempt (clearly post-confirmatory).

The confirmatory run found that evolving the meta-selector did not beat a frozen
meta-selector.  This exploratory run tests two alternative selection signals:

  CROSS_FAMILY   select a policy by its worst-case score on the development
                 family and a different family (robustness to family shift)
  UNCERTAINTY    select by development score minus half the dev/cross gap

These arms were NOT in the frozen 13-arm design.  They are exploratory and are
reported as such; they cannot promote the confirmatory verdict.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ksr22 as K  # noqa: E402


def select(theta, phi, state, dev, cross, rng, mode):
    cands = [theta] + [K.mutate(theta, phi, rng) for _ in range(K.POLICY_CANDIDATES - 1)]
    best = None
    for c in cands:
        dsc, _, _ = K.eval_policy(c, K.clone(state), dev)
        csc, _, _ = K.eval_policy(c, K.clone(state), cross)
        if mode == "cross":
            sc = min(dsc, csc)
        else:
            sc = dsc - 0.5 * abs(dsc - csc)
        if best is None or sc > best[0]:
            best = (sc, c)
    return best[1]


def run(mode, seed):
    rng = random.Random(seed * 7919 + sum(ord(c) for c in mode))
    theta, phi, state = K.initial_theta(), K.initial_phi(), K.empty_state()
    pool = K.TOTAL_BUDGET
    curve = []
    for g in range(K.GENS):
        fam = K.GEN_FAMILY[g]
        other = (fam + 2) % 4
        dev = [K.make_task(rng, fam, f"d{g}-{i}") for i in range(K.TASKS)]
        cross = [K.make_task(rng, other, f"c{g}-{i}") for i in range(6)]
        if mode in ("cross", "uncertainty"):
            theta = select(theta, phi, state, dev, cross, rng, mode)
        else:
            theta = select(theta, phi, state, dev, dev, rng, "dev")
        _, used, state = K.eval_policy(theta, K.clone(state), dev)
        pool -= used
        probe = [K.make_task(rng, fam, f"p{g}-{i}") for i in range(6)]
        ps, used, _ = K.eval_policy(theta, K.clone(state), probe)
        pool -= used
        curve.append(ps)
    test = [K.make_task(rng, K.TEST_FAMILY, f"t-{i}") for i in range(20)]
    ts, used, _ = K.eval_policy(theta, K.clone(state), test)
    return {"mode": mode, "seed": seed, "heldout": ts, "curve": curve, "budget_used": K.TOTAL_BUDGET - pool}


def main():
    modes = ["dev", "cross", "uncertainty"]
    runs = {m: [run(m, s) for s in K.SEEDS] for m in modes}
    base = [r["heldout"] for r in runs["dev"]]
    out = {"schema": "cain42.ksr22.exploratory_selector.v1",
           "status": "EXPLORATORY — not part of the frozen confirmatory design",
           "n_seeds": len(K.SEEDS),
           "modes": {}}
    for m in modes:
        vals = [r["heldout"] for r in runs[m]]
        t = K.paired(vals, base) if m != "dev" else None
        out["modes"][m] = {
            "heldout_mean": K.stats.mean(vals),
            "heldout_sd": K.stats.sd(vals),
            "vs_dev_mean_diff": (t["mean_diff"] if t else 0.0),
            "vs_dev_p": (t["p_two_sided"] if t else None),
            "slope": K.stats.mean([
                (lambda c: sum((i - (len(c) - 1) / 2) * (y - K.stats.mean(c)) for i, y in enumerate(c)) /
                 sum((i - (len(c) - 1) / 2) ** 2 for i in range(len(c))))(r["curve"])
                for r in runs[m]]),
        }
    (HERE / "EXPLORATORY_SELECTOR.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
