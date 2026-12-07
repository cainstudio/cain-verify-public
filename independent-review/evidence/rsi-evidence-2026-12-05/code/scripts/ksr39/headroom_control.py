#!/usr/bin/env python3
"""KSR-39 decisive headroom control.

The KSR-37 weak-seed chain rose to depth3 0.8828 / transfer 0.6641. The open
question is whether it *exceeded* the best fixed operator or merely climbed to a
ceiling that a fixed policy already reaches. This scores the strong fixed
policies on the SAME eval salt and worlds as the chain, at the same horizon, and
pairs them per world.

Descriptive at n=4 worlds; it is a ceiling test, not a confirmatory effect size.
"""
from __future__ import annotations

import json
from pathlib import Path

from cain.ksr24 import substrate as S
from cain.ksr35.policy import Policy, apply_policy
from cain.ksr34.core import holdout_split

ROOT = Path(__file__).resolve().parents[2]
COMP = ROOT / "artifacts" / "ksr37" / "compound" / "KSR37_COMPOUND.json"
OUT = ROOT / "artifacts" / "ksr39" / "KSR39_HEADROOM_CONTROL.json"

FIXED = {
    "strong_dev_verified_pairs": Policy(16, 192, 2, 2, "dev_verified", "pairs"),
    "strong_all_pairs": Policy(16, 128, 1, 2, "all", "pairs"),
}


def curve(world, policy, gens, tag):
    lib = []
    for g in range(1, gens + 1):
        lib, _, _ = apply_policy(world, lib, g, policy, f"{tag}|g{g}", budget=160)
    return lib


def main() -> int:
    d = json.loads(COMP.read_text())
    salt = d["salts"]["eval_salt"]
    hist = d["history"]
    gens = 4
    rows = []
    for wid in range(len(hist[0]["depth3_per_world"])):
        w = S.MultiDomainWorld(salt, wid, "perm_deep")
        chain = {
            "depth3": hist[-1]["depth3_per_world"][wid],
            "transfer": hist[-1]["transfer_per_world"][wid],
        }
        for name, pol in FIXED.items():
            lib = curve(w, pol, gens, f"ksr39hc|{name}|{wid}")
            chain[name] = {
                "depth3": round(float(S.capability(w.prims + lib, w.sealed_depth3)), 6),
                "transfer": round(float(S.capability(w.prims + lib, w.sealed_transfer)), 6),
            }
        rows.append({"world": wid, **chain})

    summary = {}
    for key in ["depth3", "transfer"]:
        ch = [r[key] for r in rows]
        summary[key] = {"chain_mean": round(sum(ch) / len(ch), 6)}
        for name in FIXED:
            fx = [r[name][key] for r in rows]
            diff = [c - f for c, f in zip(ch, fx)]
            summary[key][name] = {
                "fixed_mean": round(sum(fx) / len(fx), 6),
                "chain_minus_fixed": [round(x, 6) for x in diff],
                "chain_minus_fixed_mean": round(sum(diff) / len(diff), 6),
                "wins": sum(1 for x in diff if x > 1e-9),
                "n": len(diff),
            }

    doc = {
        "schema": "cain42.ksr39.headroom_control.v1",
        "status_line": "AGI: NOT ESTABLISHED \u00b7 RSI: EXPERIMENTAL \u00b7 LEVEL E: NOT ESTABLISHED",
        "question": "did the weak-seed chain exceed the best fixed operator on depth3/transfer?",
        "eval_salt": salt, "gens": gens, "worlds": len(rows), "rows": rows,
        "summary": summary,
        "reading": ("If chain_minus_fixed_mean <= 0, the chain climbed to a ceiling "
                    "that a fixed policy already reaches; that is level recovery, not "
                    "compounding above the best fixed strategy."),
        "limitations": ["n=4 worlds", "descriptive ceiling test", "same substrate family",
                        "no external reproduction"],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=2) + "\n")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
