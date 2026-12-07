#!/usr/bin/env python3
"""KSR-39 decisive control: does the weak-seed chain beat the STRONGEST fixed policy?

The KSR-37 weak-seed chain reached depth3 0.8828 / transfer 0.6641, beating the
weak seed. That is a level gain against a weak control. The missing control is the
strongest fixed policy in the grammar. If a fixed policy reaches the same endpoint
on fresh salts, the chain climbed to the grammar ceiling and did not exceed the
best non-recursive strategy.

Fresh salts, same horizon, per-world paired contrast. Descriptive at n=16 worlds;
MDE reported elsewhere. No model calls.
"""
from __future__ import annotations

import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

from cain.decidability.stats import paired
from cain.ksr24 import substrate as S
from cain.ksr34.core import holdout_split
from cain.ksr35.policy import Policy, apply_policy

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts" / "ksr39" / "KSR39_STRONGEST_FIXED_CONTROL.json"
SALTS = ["ksr39-sfc-alpha-2026-12-05", "ksr39-sfc-beta-2026-12-05"]
WORLDS = 8
GENS = 4
SESOI = 0.05

POLICIES = {
    "weak_seed": Policy(8, 64, 1, 1, "all", "none"),
    "chain_selected": Policy(16, 192, 2, 2, "all", "none"),
    "strong_dev_verified_pairs": Policy(16, 192, 2, 2, "dev_verified", "pairs"),
    "strong_all_pairs": Policy(16, 128, 1, 2, "all", "pairs"),
    "random_control_policy": Policy(16, 128, 2, 1, "all", "none"),
}


def evaluate(args):
    salt, wid, name = args
    pol = POLICIES[name]
    w = S.MultiDomainWorld(salt, wid, "perm_deep")
    lib = []
    for g in range(1, GENS + 1):
        lib, _, _ = apply_policy(w, lib, g, pol, f"ksr39sfc|{salt}|{wid}|{name}|g{g}",
                                 budget=160)
    _, hold = holdout_split(w.dev(GENS))
    return {
        "salt": salt, "world_id": wid, "policy": name,
        "depth3": round(float(S.capability(w.prims + lib, w.sealed_depth3)), 6),
        "transfer": round(float(S.capability(w.prims + lib, w.sealed_transfer)), 6),
        "primary": round(float(S.capability(w.prims + lib, hold)), 6),
        "sealed_primary": round(float(S.capability(w.prims + lib, w.sealed_primary)), 6),
        "library": len(lib),
    }


def main() -> int:
    jobs = [(s, w, n) for s in SALTS for w in range(WORLDS) for n in POLICIES]
    rows = []
    with ProcessPoolExecutor(max_workers=2) as ex:
        for r in ex.map(evaluate, jobs, chunksize=1):
            rows.append(r)

    names = list(POLICIES)
    per_policy = {}
    for n in names:
        rs = [r for r in rows if r["policy"] == n]
        per_policy[n] = {k: round(sum(r[k] for r in rs) / len(rs), 6)
                         for k in ("depth3", "transfer", "primary", "sealed_primary", "library")}
        per_policy[n]["depth3_max"] = round(max(r["depth3"] for r in rs), 6)

    contrasts = {}
    base = "chain_selected"
    for n in names:
        if n == base:
            continue
        c = {(r["salt"], r["world_id"]): r for r in rows if r["policy"] == base}
        f = {(r["salt"], r["world_id"]): r for r in rows if r["policy"] == n}
        ks = sorted(set(c) & set(f))
        for end in ("depth3", "transfer"):
            a = [c[k][end] for k in ks]
            b = [f[k][end] for k in ks]
            st = paired(a, b)
            st.update({"treatment": base, "control": n, "endpoint": end, "sesoi": SESOI})
            st["status"] = ("CONFIRMED" if st["mean_diff"] >= SESOI and st["p"] / 2 < 0.05
                            else "NEGATIVE" if st["mean_diff"] <= -SESOI and st["p"] / 2 < 0.05
                            else "INFORMATIVE_NULL"
                            if st["ci95"][0] >= -SESOI and st["ci95"][1] <= SESOI
                            else "UNDERPOWERED" if st["mde80"] > SESOI else "INCONCLUSIVE")
            contrasts[f"{base}_vs_{n}_{end}"] = st

    strong = per_policy["strong_dev_verified_pairs"]
    doc = {
        "schema": "cain42.ksr39.strongest_fixed_control.v1",
        "status_line": "AGI: NOT ESTABLISHED \u00b7 RSI: EXPERIMENTAL \u00b7 LEVEL E: NOT ESTABLISHED",
        "question": "does the weak-seed chain's endpoint exceed the strongest fixed policy?",
        "salts": SALTS, "worlds_per_salt": WORLDS, "gens": GENS,
        "policies": {n: POLICIES[n].to_list() for n in names},
        "per_policy": per_policy,
        "contrasts": contrasts,
        "ceiling": {
            "chain_depth3": per_policy["chain_selected"]["depth3"],
            "strong_fixed_depth3": strong["depth3"],
            "strong_fixed_depth3_max": strong["depth3_max"],
            "chain_at_or_below_strong": per_policy["chain_selected"]["depth3"] <= strong["depth3_max"] + 1e-9,
            "chain_transfer": per_policy["chain_selected"]["transfer"],
            "strong_fixed_transfer": strong["transfer"],
        },
        "reading": ("If the chain does not exceed the strongest fixed policy, the "
                    "weak-seed rise is level recovery to the grammar ceiling, not "
                    "compounding beyond the best non-recursive strategy."),
        "limitations": ["constructed perm_deep substrate", "no external reproduction",
                        "n=16 worlds", "fixed horizon 4"],
        "model_calls": 0,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=2) + "\n")
    print(json.dumps({"out": str(OUT), "per_policy": per_policy, "ceiling": doc["ceiling"]}, indent=1))
    for k, c in contrasts.items():
        if c["endpoint"] == "depth3":
            print(k, f"{c['mean_diff']:+.4f}", c["ci95"], f"mde={c['mde80']:.3f}",
                  f"p={c['p']:.4f}", c["status"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
