"""Horizon curves: does a fixed operator keep learning past 4 generations?

The user's hypothesis is that a short evaluation horizon truncates learning, so a
4-generation endpoint understates headroom. This module measures the curve
directly: run one policy or program from an empty library for H generations and
record held-out capability after *each* generation. The same run yields the curve
at horizons 4, 8, 12 and 16, so comparisons are free of horizon-selection bias.

It measures a fixed operator's learning curve. It does not by itself show that
*selection* compounds; that requires the chain arms, which the runner records
separately.
"""
from __future__ import annotations

from cain.ksr24 import substrate as S
from cain.ksr34.core import holdout_split
from cain.ksr35.policy import apply_policy
from cain.ksr48.dsl import execute


def policy_curve(world, policy, horizon: int, tag: str, budget: int = 160) -> list:
    lib = []
    out = []
    for g in range(1, horizon + 1):
        lib, _, _ = apply_policy(world, lib, g, policy, f"{tag}|g{g}", budget=budget)
        _, hold = holdout_split(world.dev(g))
        out.append(round(float(S.capability(world.prims + lib, hold)), 6))
    return out


def program_curve(world, program, horizon: int, tag: str, budget: int = 160) -> list:
    lib = []
    out = []
    for g in range(1, horizon + 1):
        lib, _, _ = execute(program, world, lib, world.dev(g), f"{tag}|g{g}", budget)
        _, hold = holdout_split(world.dev(g))
        out.append(round(float(S.capability(world.prims + lib, hold)), 6))
    return out


def at_horizons(curve: list, horizons=(4, 8, 12, 16)) -> dict:
    return {h: curve[h - 1] for h in horizons if len(curve) >= h}
