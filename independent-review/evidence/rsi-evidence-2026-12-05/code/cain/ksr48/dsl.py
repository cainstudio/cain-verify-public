"""A small, typed program language for library-building mechanisms.

The KSR-35 grammar is a flat product of six integer knobs (240 policies). This
module is a *compositional* language over the same four mechanisms, with
conditionals, per-step verification, budget-adaptive repetition and trimming.
It is strictly more expressive than the 240-point grammar while every step
remains bounded and deterministic.

It is Level 2.5, not Level 3: the organism composes declared operators into a
new control program; it does not yet invent a new primitive. That distinction is
reported in every artefact.

Execution is an interpreter over a typed AST. No Python source is evaluated.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json

from cain.ksr24 import substrate as S
from cain.ksr34.core import dedupe, holdout_split, ir_items, mine_items, pair_items

MAX_STEPS = 6
MAX_IR_TOTAL = 160
IR_STEP_RANGE = (0, 160)
MINE_K_RANGE = (0, 24)
MINE_AGAIN_K_RANGE = (0, 8)
PAIRS_N_RANGE = (0, 16)
TRIM_CAP_RANGE = (32, 384)
REPEAT_K_RANGE = (1, 8)
REPEAT_ROUNDS_RANGE = (1, 4)
REPEAT_EPS_RANGE = (0.0, 0.2)

OPS = ("mine", "mine_again", "pairs", "ir", "trim", "repeat_mine")


@dataclasses.dataclass(frozen=True)
class Step:
    op: str
    args: tuple = ()
    flags: tuple = ()          # sorted (name, bool) pairs, e.g. (("verify", True),)

    def to_dict(self) -> dict:
        d = {"op": self.op, "args": list(self.args)}
        if self.flags:
            d["flags"] = dict(self.flags)
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Step":
        return cls(str(d["op"]), tuple(d.get("args", [])),
                   tuple(sorted((d.get("flags") or {}).items())))


@dataclasses.dataclass(frozen=True)
class Program:
    steps: tuple

    def to_dict(self) -> dict:
        return {"steps": [s.to_dict() for s in self.steps]}

    @classmethod
    def from_dict(cls, d: dict) -> "Program":
        return cls(tuple(Step.from_dict(x) for x in d["steps"]))

    def canonical(self) -> bytes:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":")).encode()

    def root(self) -> str:
        return hashlib.sha256(self.canonical()).hexdigest()

    def describe(self) -> str:
        parts = []
        for s in self.steps:
            a = ",".join(str(x) for x in s.args)
            fl = ",".join(f"{k}={v}" for k, v in s.flags)
            parts.append(f"{s.op}({a}{';' + fl if fl else ''})")
        return "program(" + ", ".join(parts) + ")"


class ProgramError(ValueError):
    pass


def validate(p: Program) -> Program:
    """Raise ProgramError unless every step is declared and in range."""
    if not isinstance(p, Program) or not p.steps:
        raise ProgramError("empty program")
    if len(p.steps) > MAX_STEPS:
        raise ProgramError(f"{len(p.steps)} steps > {MAX_STEPS}")
    ir_total = 0
    for i, s in enumerate(p.steps):
        if s.op not in OPS:
            raise ProgramError(f"step {i}: unknown op {s.op!r}")
        for name, val in s.flags:
            if name != "verify" or not isinstance(val, bool):
                raise ProgramError(f"step {i}: bad flag {name!r}")
        if s.op == "mine":
            _one_int(s, i, 1)
            _range(s.args[0], MINE_K_RANGE, i, "k")
        elif s.op == "mine_again":
            _one_int(s, i, 1)
            _range(s.args[0], MINE_AGAIN_K_RANGE, i, "k")
        elif s.op == "pairs":
            _one_int(s, i, 1)
            _range(s.args[0], PAIRS_N_RANGE, i, "n")
        elif s.op == "ir":
            _one_int(s, i, 1)
            _range(s.args[0], IR_STEP_RANGE, i, "budget")
            ir_total += int(s.args[0])
        elif s.op == "trim":
            _one_int(s, i, 1)
            _range(s.args[0], TRIM_CAP_RANGE, i, "cap")
        elif s.op == "repeat_mine":
            if len(s.args) != 3:
                raise ProgramError(f"step {i}: repeat_mine needs (k, rounds, epsilon)")
            for v in s.args:
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    raise ProgramError(f"step {i}: numeric args only")
            _range(s.args[0], REPEAT_K_RANGE, i, "k")
            _range(s.args[1], REPEAT_ROUNDS_RANGE, i, "rounds")
            _range(float(s.args[2]), REPEAT_EPS_RANGE, i, "epsilon")
    if ir_total > MAX_IR_TOTAL:
        raise ProgramError(f"total ir budget {ir_total} > {MAX_IR_TOTAL}")
    return p


def _one_int(s: Step, i: int, n: int):
    if len(s.args) != n:
        raise ProgramError(f"step {i} ({s.op}) needs {n} arg(s)")
    for v in s.args:
        if isinstance(v, bool) or not isinstance(v, int):
            raise ProgramError(f"step {i} ({s.op}) needs int args")


def _range(v, rng, i, what):
    if not (rng[0] <= v <= rng[1]):
        raise ProgramError(f"step {i}: {what}={v} outside {rng}")


def _cap(world, lib, dev) -> float:
    return S.capability(world.prims + lib, dev)


def _verified(world, lib, dev, items):
    keep, base = [], _cap(world, lib, dev)
    have = {x.tobytes() for x in lib + keep}
    for it in items:
        if it.tobytes() in have:
            continue
        sc = _cap(world, lib + keep + [it], dev)
        if sc > base:
            keep.append(it)
            base = sc
    return keep


def execute(program: Program, world, lib, dev, tag: str = "prog", budget: int = 160):
    """Interpret one generation of `program`. Returns (lib, cost, trace).

    Mining and verification see only the `dev` passed in. The caller decides
    whether that is a deployment split or a selection split.
    """
    validate(program)
    lib = list(lib)
    cost = 0
    trace = []
    for i, s in enumerate(program.steps):
        before = _cap(world, lib, dev)
        used = 0
        if s.op in ("mine", "mine_again"):
            k = int(s.args[0])
            verify = dict(s.flags).get("verify", False)
            items = mine_items(world, lib, dev, k)
            if verify:
                items = _verified(world, lib, dev, items)
            used = len(items)
            lib = dedupe(lib + items)
        elif s.op == "pairs":
            items = pair_items(world, lib, int(s.args[0]))
            used = len(items)
            lib = dedupe(lib + items)
        elif s.op == "ir":
            remaining = max(0, budget - cost)
            b = min(int(s.args[0]), remaining)
            items, u = ir_items(world, lib, dev, b, f"{tag}|s{i}")
            used = u
            lib = dedupe(lib + items)
        elif s.op == "trim":
            cap = int(s.args[0])
            lib = lib[-cap:] if cap and len(lib) > cap else lib
        elif s.op == "repeat_mine":
            k, rounds, eps = int(s.args[0]), int(s.args[1]), float(s.args[2])
            verify = dict(s.flags).get("verify", True)
            for _ in range(rounds):
                b = _cap(world, lib, dev)
                items = mine_items(world, lib, dev, k)
                if verify:
                    items = _verified(world, lib, dev, items)
                used += len(items)
                lib = dedupe(lib + items)
                if _cap(world, lib, dev) - b < eps:
                    break
        cost += used
        trace.append({"step": i, "op": s.op, "used": used,
                      "cap_before": round(before, 6),
                      "cap_after": round(_cap(world, lib, dev), 6)})
    return lib, int(cost), trace


def score_select(program: Program, world, gens: int, tag: str, budget: int = 160) -> float:
    """Build on dev_a, score on dev_b. Selection never sees the scoring half."""
    lib = []
    for g in range(1, gens + 1):
        dev_a, _ = holdout_split(world.dev(g))
        lib, _, _ = execute(program, world, lib, dev_a, f"{tag}|g{g}", budget)
    _, dev_b = holdout_split(world.dev(gens))
    return float(S.capability(world.prims + lib, dev_b))


def score_deploy(program: Program, world, gens: int, tag: str, budget: int = 160) -> float:
    """Deployment-aligned: build on the full dev split, measure on its hold half."""
    lib = []
    for g in range(1, gens + 1):
        lib, _, _ = execute(program, world, lib, world.dev(g), f"{tag}|g{g}", budget)
    _, hold = holdout_split(world.dev(gens))
    return float(S.capability(world.prims + lib, hold))
