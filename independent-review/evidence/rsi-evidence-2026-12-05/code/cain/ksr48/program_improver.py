"""Program-writing improver: search over compositional control programs.

This is the answer to bottleneck B2. Instead of choosing one of 240 declared
policies, the improver searches a typed program space (see ``dsl.py``) with
mutation, crossover, an inherited hash-chained archive, and a matched-compute
random control.

Honest scope: the program still composes *declared* mechanisms (mine, pairs, IR,
trim) with loops and conditional verification. It is more expressive than the
flat grammar; it is not yet invention of a new primitive. Every record says so.

Kill criterion (preregistered): if PROGRAM does not beat the best fixed operator
(FIXED_G0) on fresh held-out worlds at matched evaluation count by at least the
SESOI, the expressiveness hypothesis is false and is reported as rejected.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import random

from cain.decidability.stats import paired
from cain.ksr24 import substrate as S
from cain.ksr34.core import holm
from cain.ksr48.dsl import (Program, Step, execute, score_deploy, score_select,
                            validate)

SESOI = 0.05
ALPHA = 0.05
ADOPT_MARGIN = 0.02
DEFAULT_GENS = 2
DEFAULT_EVAL_GENS = 2
DEFAULT_CANDIDATES = 3

# G0 from the starting-lineage manifest: [16,128,1,2,"all","pairs"].
SEED_G0 = Program((
    Step("mine", (16,)),
    Step("mine_again", (6,)),
    Step("pairs", (8,)),
    Step("ir", (160,)),
    Step("trim", (128,)),
))
validate(SEED_G0)

FAILURE_LESSONS = (
    "A candidate that wins one validation world can be worse on the next "
    "(last-adopted drift, measured in KSR-38).",
    "A tie is not an improvement; admission is strict.",
    "A rung that fails its fresh held-out contrast contributes zero validated "
    "improvement to productivity.",
)


def _rng(*parts):
    seed = hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()
    return random.Random(int(seed[:16], 16))


def _step(rng, op=None):
    op = op or rng.choice(("mine", "mine_again", "pairs", "ir", "trim", "repeat_mine"))
    if op == "mine":
        return Step("mine", (rng.choice((4, 8, 12, 16, 20)),),
                    (("verify", rng.random() < 0.3),))
    if op == "mine_again":
        return Step("mine_again", (rng.choice((4, 6, 8)),),
                    (("verify", rng.random() < 0.3),))
    if op == "pairs":
        return Step("pairs", (rng.choice((4, 8, 12, 16)),))
    if op == "ir":
        return Step("ir", (rng.choice((60, 80, 100, 120, 160)),))
    if op == "trim":
        return Step("trim", (rng.choice((64, 96, 128, 192, 256)),))
    return Step("repeat_mine",
                (rng.choice((2, 4, 6, 8)), rng.choice((1, 2, 3)),
                 rng.choice((0.0, 0.01, 0.02, 0.05))),
                (("verify", rng.random() < 0.7),))


def random_program(rng) -> Program:
    for _ in range(24):
        n = rng.randint(2, 5)
        steps = [_step(rng) for _ in range(n)]
        # at most one ir step; the interpreter also caps total budget
        if sum(1 for s in steps if s.op == "ir") > 1:
            steps = [s for s in steps if s.op != "ir"][:1] + \
                    [s for s in steps if s.op == "ir"][:1]
        if not any(s.op == "trim" for s in steps):
            steps.append(Step("trim", (rng.choice((64, 128, 192)),)))
        try:
            return validate(Program(tuple(steps[:6])))
        except Exception:
            continue
    return SEED_G0


def mutate(p: Program, rng) -> Program:
    steps = list(p.steps)
    for _ in range(12):
        r = rng.random()
        trial = list(steps)
        if r < 0.45 or len(trial) < 2:
            trial[rng.randrange(len(trial))] = _step(rng)
        elif r < 0.65 and len(trial) < 6:
            trial.insert(rng.randrange(len(trial) + 1), _step(rng))
        elif r < 0.82 and len(trial) > 2:
            trial.pop(rng.randrange(len(trial)))
        else:
            i = rng.randrange(len(trial))
            trial[i] = _step(rng, trial[i].op)
        try:
            return validate(Program(tuple(trial)))
        except Exception:
            continue
    return p


def crossover(a: Program, b: Program, rng) -> Program:
    for _ in range(8):
        cut_a = rng.randrange(0, len(a.steps) + 1)
        cut_b = rng.randrange(0, len(b.steps) + 1)
        trial = list(a.steps[:cut_a]) + list(b.steps[cut_b:])
        if not trial:
            continue
        try:
            return validate(Program(tuple(trial[:6])))
        except Exception:
            continue
    return a


def propose(archive, rng, n: int) -> list:
    inc = archive.incumbent()
    out, seen = [], set()

    def add(p):
        k = p.root()
        if k in seen or p == inc:
            return
        seen.add(k)
        out.append(p)

    add(mutate(inc, rng))
    add(mutate(inc, rng))
    add(crossover(inc, random_program(rng), rng))
    for p in archive.top(2):
        add(mutate(p, rng))
    while len(out) < n:
        add(random_program(rng))
    return out[:n]


@dataclasses.dataclass
class Rec:
    program: Program
    score: float
    generation: int
    parent: str
    kind: str

    def canonical(self):
        return json.dumps({"program": self.program.to_dict(), "score": self.score,
                           "generation": self.generation, "parent": self.parent,
                           "kind": self.kind}, sort_keys=True,
                          separators=(",", ":")).encode()


class ProgramArchive:
    """Append-only, hash-chained archive. Records; never authorizes an action."""

    def __init__(self, seed: Program = SEED_G0):
        self.records: list[Rec] = []
        self.root = hashlib.sha256(b"ksr48p-genesis").hexdigest()
        self._admit(Rec(seed, 0.0, 0, "G0", "seed"))

    def _admit(self, rec: Rec):
        self.root = hashlib.sha256(bytes.fromhex(self.root) + rec.canonical()).hexdigest()
        self.records.append(rec)

    def admit(self, program, score, generation, parent, kind):
        self._admit(Rec(program, float(score), generation, parent, kind))

    def incumbent(self) -> Program:
        return self.records[-1].program

    def top(self, k):
        return [r.program for r in sorted(self.records, key=lambda r: -r.score)[:k]]


def run_chain(arm: str, salt: str, wid: int, generations: int = DEFAULT_GENS,
              eval_gens: int = DEFAULT_EVAL_GENS, candidates: int = DEFAULT_CANDIDATES,
              budget: int = 160) -> dict:
    archive = ProgramArchive(SEED_G0)
    curve = {"fresh": [], "fixed": [], "val_best": [], "val_incumbent": []}
    history = []
    admitted = 0
    evals = 0

    for g in range(1, generations + 1):
        rng = _rng(arm, salt, wid, g)
        val = S.MultiDomainWorld(f"ksr48p-val-{salt}", 500 + wid * 100 + g, "perm_deep")
        inc = archive.incumbent()
        cands = propose(archive, rng, candidates)
        committed = rng.choice(cands) if cands else inc

        scored = []
        for j, p in enumerate(cands):
            sc = score_select(p, val, eval_gens, f"ksr48p|{salt}|{wid}|{arm}|g{g}|c{j}", budget)
            scored.append((sc, p))
            evals += 1
        inc_score = score_select(inc, val, eval_gens, f"ksr48p|{salt}|{wid}|{arm}|g{g}|inc", budget)
        evals += 1

        if arm == "RANDOM_COMMITTED":
            use_score, use = next((s for s in scored if s[1] == committed), (inc_score, committed))
            adopt = False
        elif arm == "FIXED_G0":
            use_score, use = inc_score, inc
            adopt = False
        else:
            best_score, best = max(scored, key=lambda t: (t[0], t[1].root())) if scored else (inc_score, inc)
            adopt = (best_score > inc_score + ADOPT_MARGIN) and (best != inc)
            use_score, use = (best_score, best) if adopt else (inc_score, inc)

        if adopt:
            archive.admit(use, use_score, g, inc.root()[:16], "improvement")
            admitted += 1
        kept = use
        curve["val_best"].append(round(max(scored, key=lambda t: t[0])[0] if scored else inc_score, 6))
        curve["val_incumbent"].append(round(inc_score, 6))

        fresh = S.MultiDomainWorld(f"ksr48p-heldout-g{g}-{salt}", 20000 + wid, "perm_deep")
        fixed = S.MultiDomainWorld("ksr48p-fixed-heldout-2026-12-05", 30000 + wid, "perm_deep")
        curve["fresh"].append(round(score_deploy(kept, fresh, eval_gens,
                                                 f"ksr48p|{salt}|{wid}|{arm}|fresh{g}", budget), 6))
        curve["fixed"].append(round(score_deploy(kept, fixed, eval_gens,
                                                 f"ksr48p|{salt}|{wid}|{arm}|fixed{g}", budget), 6))
        evals += 2

        history.append({
            "gen": g, "incumbent": inc.describe(), "kept": kept.describe(),
            "incumbent_score": round(inc_score, 6), "adopted": bool(adopt),
            "adopted_root": kept.root() if adopt else None,
            "yield": round(max(0.0, use_score - inc_score), 6),
            "fresh": curve["fresh"][-1], "fixed": curve["fixed"][-1],
        })

    return {
        "arm": arm, "salt": salt, "world_id": wid,
        "generations": generations, "eval_gens": eval_gens,
        "curve_fresh": curve["fresh"], "curve_fixed": curve["fixed"],
        "final_program": archive.incumbent().describe(),
        "final_program_root": archive.incumbent().root(),
        "final_fresh": curve["fresh"][-1] if curve["fresh"] else None,
        "final_fixed": curve["fixed"][-1] if curve["fixed"] else None,
        "gen_gain_fresh": round(curve["fresh"][-1] - curve["fresh"][0], 6) if len(curve["fresh"]) > 1 else 0.0,
        "gen_gain_fixed": round(curve["fixed"][-1] - curve["fixed"][0], 6) if len(curve["fixed"]) > 1 else 0.0,
        "admitted": admitted, "program_evals": evals,
        "meta_units": evals * eval_gens,
        "archive_root": archive.root,
        "archive": [{"root": r.program.root()[:16], "score": round(r.score, 6),
                     "generation": r.generation, "kind": r.kind,
                     "program": r.program.describe()} for r in archive.records],
        "history": history,
    }


def analyse(rows: list) -> dict:
    arms = sorted({r["arm"] for r in rows})
    per_arm = {}
    for arm in arms:
        rs = [r for r in rows if r["arm"] == arm]
        per_arm[arm] = {
            "n": len(rs),
            "fresh_mean_final": round(sum(r["final_fresh"] for r in rs) / len(rs), 6),
            "fixed_mean_final": round(sum(r["final_fixed"] for r in rs) / len(rs), 6),
            "admitted_mean": round(sum(r["admitted"] for r in rs) / len(rs), 2),
            "meta_units_mean": round(sum(r["meta_units"] for r in rs) / len(rs), 1),
        }

    def bank(arm, field):
        return {(r["salt"], r["world_id"]): r[field] for r in rows if r["arm"] == arm}

    contrasts = [
        ("H1_PROGRAM_VS_FIXED_FRESH", "PROGRAM", "FIXED_G0", "final_fresh"),
        ("H2_PROGRAM_VS_RANDOM_FRESH", "PROGRAM", "RANDOM_COMMITTED", "final_fresh"),
        ("H3_PROGRAM_VS_FIXED_GAIN", "PROGRAM", "FIXED_G0", "gen_gain_fixed"),
    ]
    hyps = []
    for hid, tr, ct, metric in contrasts:
        a, c = bank(tr, metric), bank(ct, metric)
        ks = sorted(set(a) & set(c))
        if not ks:
            continue
        st = paired([a[k] for k in ks], [c[k] for k in ks])
        st.update({"id": hid, "treatment": tr, "control": ct, "metric": metric,
                   "sesoi": SESOI, "direction": ">"})
        hyps.append(st)
    if hyps:
        adj = holm([h["p"] / 2.0 if h["mean_diff"] > 0 else 1.0 - h["p"] / 2.0 for h in hyps])
        for h, p in zip(hyps, adj):
            h["holm_p"] = round(p, 8)
            d = h["mean_diff"]
            p_dir = h["p"] / 2.0 if d > 0 else 1.0 - h["p"] / 2.0
            p_neg = h["p"] / 2.0 if d < 0 else 1.0 - h["p"] / 2.0
            if h["n"] < 2:
                h["status"] = "UNDERPOWERED"
            elif d >= SESOI and p_dir < ALPHA:
                h["status"] = "CONFIRMED"
            elif d <= -SESOI and p_neg < ALPHA:
                h["status"] = "NEGATIVE"
            elif h["ci95"][0] >= -SESOI and h["ci95"][1] <= SESOI:
                h["status"] = "INFORMATIVE_NULL"
            elif h["mde80"] > SESOI:
                h["status"] = "UNDERPOWERED"
            else:
                h["status"] = "INCONCLUSIVE"

    h1 = next((h for h in hyps if h["id"] == "H1_PROGRAM_VS_FIXED_FRESH"), None)
    return {
        "per_arm": per_arm, "hypotheses": hyps,
        "h1": h1,
        "kill_criterion": {
            "question": "does the program space beat the best fixed operator?",
            "supported": bool(h1 and h1["status"] == "CONFIRMED"),
            "verdict": (h1["status"] if h1 else "NO_CONTRAST"),
        },
    }
