"""KSR-40: a shared-budget variant of the typed-mission compound substrate.

The KSR-39 engine evolution identifies the binding constraint: its policies are
correlated because the per-generation budget never binds, so one fixed policy is
the per-mission oracle (headroom 0.068 < 0.15 gate). This module makes the budget
*binding and shared across the mission*: mining and synthesis both draw on one
pool, so a breadth policy that spends early starves later synthesis and a
synthesis policy that preserves budget cannot also cover breadth.

It measures the precondition the engine needs: best fixed policy vs per-mission
oracle on fresh salts. It does not claim compounding.
"""
from __future__ import annotations

import dataclasses

from cain.ksr24 import substrate as S
from cain.ksr35.policy import Policy, apply_policy

GENS = 4
TYPES = ("D2", "D3")


def mission_type(world_id: int) -> str:
    return TYPES[world_id % 2]


def _effective(policy: Policy, remaining: int, gens_left: int) -> Policy:
    """Mining competes with synthesis for the shared pool."""
    share = max(1, remaining // max(1, gens_left))
    top_k = min(policy.top_k, max(0, share // 6))
    return dataclasses.replace(policy, top_k=top_k)


def run_typed_budgeted(world, policy: Policy, tag: str, total: int = 240,
                       gens: int = GENS) -> dict:
    lib: list = []
    spent = 0
    for g in range(1, gens + 1):
        remaining = total - spent
        if remaining <= 8:
            break
        alloc = max(8, remaining // (gens - g + 1))
        eff = _effective(policy, remaining, gens - g + 1)
        lib, cost, _ = apply_policy(world, lib, g, eff, f"{tag}|g{g}", budget=alloc)
        spent += int(cost) if cost else alloc // 4
    kind = mission_type(world.world_id)
    bank = world.sealed_depth2 if kind == "D2" else world.sealed_depth3
    other = world.sealed_depth3 if kind == "D2" else world.sealed_depth2
    return {"type": kind,
            "score": round(float(S.capability(world.prims + lib, bank)), 6),
            "other": round(float(S.capability(world.prims + lib, other)), 6),
            "primary": round(float(S.capability(world.prims + lib, world.sealed_primary)), 6),
            "items": len(lib), "spent": spent}


def headroom(rows: list) -> dict:
    """rows: [{'mission':i,'type':..., 'by_policy':{k: {...}}}]"""
    k = len(rows[0]["by_policy"]) if rows else 0
    fixed = {str(j): round(sum(r["by_policy"][j]["score"] for r in rows) / len(rows), 6)
             for j in range(k)}
    best_j = max(fixed, key=lambda z: (fixed[z], z))
    best_fixed = fixed[best_j]
    oracle = sum(max(r["by_policy"][j]["score"] for j in range(k)) for r in rows) / len(rows)
    by_type = {}
    for t in TYPES:
        sub = [r for r in rows if r["type"] == t]
        if sub:
            by_type[t] = {str(j): round(sum(r["by_policy"][j]["score"] for r in sub) / len(sub), 6)
                          for j in range(k)}
    argmax = [max(range(k), key=lambda j: r["by_policy"][j]["score"]) for r in rows]
    return {"fixed": fixed, "best_fixed_index": int(best_j), "best_fixed_mean": best_fixed,
            "oracle": round(oracle, 6), "headroom": round(oracle - best_fixed, 6),
            "by_type": by_type, "argmax": argmax}
