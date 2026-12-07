#!/usr/bin/env python3
"""Reviewer-owned cross-generation experiment harness.

This is an INDEPENDENT INSTRUMENT, not a CAIN experiment.  It implements the
preregistered design in PREREGISTRATION.json from first principles so that a
reviewer can (a) reproduce this exact run and (b) replace any component.

Substrate: modular affine rule induction, y = (a*x + b) mod 17.  A task hides
(a, b).  The system sees 6 (x, y) pairs and must predict 5 held-out x values.
Candidates are evaluated in an order determined by a learned prior; the prior is
the thing that can be inherited across generations.

What the instrument can distinguish:
  * ordinary task learning        (success within a generation)
  * within-generation adaptation  (ADAPTIVE vs RANDOM)
  * knowledge inheritance        (INHERITANCE vs RESET)
  * cross-generation transfer    (late vs early after a family shift)
  * second-order meta-improvement(RECURSIVE_META vs INHERITANCE)
  * compounding                  (sign and size of the generational slope)

Output: benchmarks/crossgen/RESULTS.json
"""
from __future__ import annotations

import hashlib
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from tools import stats  # noqa: E402

P = 17
TRAIN_X = [0, 1, 3, 4, 6, 7]
TEST_X = [2, 5, 9, 13, 16]
CANDIDATES = [(a, b) for a in range(1, P) for b in range(0, P)]
SUPPORTS = [set(range(1, 6)), set(range(6, 11)), set(range(11, 16))]
GEN_SUPPORT = [0, 0, 1, 1, 2, 2, 0, 0]
GENS = 8
TASKS = 12
PER_TASK_BUDGET = 64
TOTAL_BUDGET = GENS * TASKS * PER_TASK_BUDGET
SEEDS = list(range(101, 117))
SESOI = 0.05
META_LRS = [0.25, 0.5, 1.0, 2.0]
META_DECAYS = [0.80, 0.90, 0.99]


def rule(a, b, x):
    return (a * x + b) % P


def make_task(rng, support):
    a = rng.choice(sorted(support))
    b = rng.randrange(P)
    train = [(x, rule(a, b, x)) for x in TRAIN_X]
    test = [(x, rule(a, b, x)) for x in TEST_X]
    return {"a": a, "b": b, "train": train, "test": test}


def order_candidates(prior, rng=None):
    if rng is not None:
        cand = list(CANDIDATES)
        rng.shuffle(cand)
        return cand
    return sorted(CANDIDATES,
                  key=lambda ab: (-(prior["a"][ab[0]] + prior["b"][ab[1]]),
                                  (ab[0] * 31 + ab[1] * 7) % (P * P)))


def solve(task, prior, budget, rng=None):
    """Search candidates in prior order; return success and evals used."""
    evals = 0
    for a, b in order_candidates(prior, rng):
        if evals >= budget:
            return False, evals
        evals += 1
        if all(rule(a, b, x) == y for x, y in task["train"]):
            ok = all(rule(a, b, x) == y for x, y in task["test"])
            return ok, evals
    return False, evals


def uniform_prior():
    return {"a": {a: 1.0 for a in range(1, P)}, "b": {b: 1.0 for b in range(P)}}


def update_prior(prior, task, lr, decay, found=None):
    a = task["a"]
    b = task["b"]
    prior["a"][a] += lr
    prior["b"][b] += lr
    for k in prior["a"]:
        prior["a"][k] = 1.0 + (prior["a"][k] - 1.0) * decay
    for k in prior["b"]:
        prior["b"][k] = 1.0 + (prior["b"][k] - 1.0) * decay


def run_arm(arm: str, seed: int) -> dict:
    arm_tag = int(hashlib.sha256(arm.encode()).hexdigest()[:8], 16) % 997
    rng = random.Random(seed * 1000 + arm_tag)
    prior = uniform_prior()
    lr, decay = 1.0, 0.90
    budget = TOTAL_BUDGET
    gen_success = []
    meta_trace = []

    if arm == "SINGLE_GENERATION":
        # One generation, same total compute, 8x tasks.
        succ = []
        prior = uniform_prior()
        for _ in range(GENS * TASKS):
            task = make_task(rng, SUPPORTS[0])
            b_here = min(PER_TASK_BUDGET, budget)
            ok, used = solve(task, prior, b_here, rng if arm == "RANDOM" else None)
            budget -= used
            succ.append(1.0 if ok else 0.0)
            update_prior(prior, task, lr, decay)
        return {"arm": arm, "seed": seed, "gen_success": [sum(succ) / len(succ)],
                "budget_used": TOTAL_BUDGET - budget, "meta": []}

    for g in range(GENS):
        support = SUPPORTS[GEN_SUPPORT[g]]
        if arm == "RESET":
            prior = uniform_prior()
        elif arm == "ADAPTIVE":
            prior = uniform_prior()
        elif arm == "NO_TRANSFER" and GEN_SUPPORT[g] != GEN_SUPPORT[max(0, g - 1)]:
            prior = uniform_prior()
        elif arm in ("INHERITANCE", "MULTIGENERATIONAL") and g == 0:
            prior = uniform_prior()
        elif arm in ("FROZEN", "NO_META") and g == 0:
            prior = uniform_prior()

        succ = []
        for _ in range(TASKS):
            task = make_task(rng, support)
            b_here = min(PER_TASK_BUDGET, budget)
            use_random = arm == "RANDOM"
            ok, used = solve(task, prior, b_here, rng if use_random else None)
            budget -= used
            succ.append(1.0 if ok else 0.0)
            if arm in ("INHERITANCE", "MULTIGENERATIONAL", "ADAPTIVE", "RECURSIVE_META", "NO_TRANSFER", "SINGLE_GENERATION"):
                update_prior(prior, task, lr, decay)
            elif arm == "FROZEN" and g == 0:
                update_prior(prior, task, lr, decay)
            elif arm == "NO_META" and g == 0:
                update_prior(prior, task, lr, decay)
            # RESET: no update; RANDOM: no prior
        gen_success.append(sum(succ) / TASKS)

        if arm == "RECURSIVE_META":
            # Meta-level search: choose (lr, decay) by a short adaptation run on
            # meta-train tasks and a meta-validation set.  Cost is charged.
            best = (lr, decay, -1.0)
            meta_train = [make_task(rng, support) for _ in range(4)]
            meta_val = [make_task(rng, support) for _ in range(6)]
            for cand_lr in META_LRS:
                for cand_decay in META_DECAYS:
                    trial = {k: dict(v) for k, v in prior.items()}
                    for t in meta_train:
                        bh = min(PER_TASK_BUDGET, budget)
                        _, used = solve(t, trial, bh)
                        budget -= used
                        update_prior(trial, t, cand_lr, cand_decay)
                    score = 0.0
                    for t in meta_val:
                        bh = min(PER_TASK_BUDGET, budget)
                        ok, used = solve(t, trial, bh)
                        budget -= used
                        score += 1.0 if ok else 0.0
                    score /= len(meta_val)
                    if score > best[2]:
                        best = (cand_lr, cand_decay, score)
            lr, decay = best[0], best[1]
            meta_trace.append({"generation": g, "lr": lr, "decay": decay,
                               "meta_val": best[2]})

    return {"arm": arm, "seed": seed, "gen_success": gen_success,
            "budget_used": TOTAL_BUDGET - budget, "meta": meta_trace}


def paired(a_vals, b_vals):
    d = [x - y for x, y in zip(a_vals, b_vals)]
    t = stats.paired_t_test(a_vals, b_vals)
    t["mean_diff"] = stats.mean(d)
    t["ci95_t"] = stats.t_ci(a_vals, b_vals)
    t["dz"] = stats.effect_size_dz(a_vals, b_vals)
    return t


def main() -> int:
    prereg = json.loads((HERE / "PREREGISTRATION.json").read_text())
    arms = prereg["arms"]
    runs = {arm: [run_arm(arm, s) for s in SEEDS] for arm in arms}

    def per_seed(arm, gen_lo, gen_hi=None):
        out = []
        for r in runs[arm]:
            gs = r["gen_success"]
            window = gs[gen_lo:gen_hi] if gen_hi is not None else gs
            if not window:
                # SINGLE_GENERATION has one pooled point; use it for any window.
                window = gs
            out.append(stats.mean(window))
        return out

    overall_means = {arm: stats.mean([sum(r["gen_success"]) / len(r["gen_success"])
                                      for r in runs[arm]]) for arm in arms}
    late = {arm: stats.mean(per_seed(arm, 6, 8)) for arm in arms}
    early = {arm: stats.mean(per_seed(arm, 0, 2)) for arm in arms}

    tests = {}
    tests["H1_INHERITANCE_vs_RESET"] = paired(per_seed("INHERITANCE", 0), per_seed("RESET", 0))
    tests["H2_ADAPTIVE_vs_RANDOM"] = paired(per_seed("ADAPTIVE", 0), per_seed("RANDOM", 0))
    tests["H3_LATE_vs_EARLY_INHERITANCE"] = paired(per_seed("INHERITANCE", 6, 8),
                                                   per_seed("INHERITANCE", 0, 2))
    tests["H4_RECURSIVE_META_vs_INHERITANCE"] = paired(per_seed("RECURSIVE_META", 6, 8),
                                                       per_seed("INHERITANCE", 6, 8))
    pvals = [tests[k]["p_two_sided"] for k in tests]
    holm = stats.holm(pvals)
    for k, h in zip(tests, holm):
        tests[k]["p_holm"] = h
        tests[k]["sesoi"] = SESOI
        tests[k]["decision"] = stats.decide(tests[k]["mean_diff"], h, SESOI, len(SEEDS),
                                            tests[k].get("sd_diff") or 0.0)

    slopes = {}
    for arm in arms:
        vals = []
        for r in runs[arm]:
            gs = r["gen_success"]
            if len(gs) < 2:
                vals.append(0.0)
                continue
            n = len(gs)
            mx = (n - 1) / 2
            my = stats.mean(gs)
            num = sum((i - mx) * (y - my) for i, y in enumerate(gs))
            den = sum((i - mx) ** 2 for i in range(n))
            vals.append(num / den)
        slopes[arm] = {"mean_slope": stats.mean(vals), "sd": stats.sd(vals),
                       "positive_seeds": sum(1 for v in vals if v > 0), "n": len(vals)}

    meta_change = []
    for r in runs["RECURSIVE_META"]:
        m = r["meta"]
        if m:
            meta_change.append({"lr_first": m[0]["lr"], "lr_last": m[-1]["lr"],
                                "decay_first": m[0]["decay"], "decay_last": m[-1]["decay"]})
    lr_changed = sum(1 for m in meta_change if m["lr_first"] != m["lr_last"])
    decay_changed = sum(1 for m in meta_change if m["decay_first"] != m["decay_last"])

    out = {
        "schema": "cain42.crossgen.results.v1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status_line": "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED",
        "provenance": {
            "kind": "reviewer-owned synthetic instrument",
            "is_cain_experiment": False,
            "preregistration_sha256": __import__("hashlib").sha256(
                (HERE / "PREREGISTRATION.json").read_bytes()).hexdigest(),
            "seeds": SEEDS, "substrate": "modular affine rule induction mod 17",
            "budget_per_arm": TOTAL_BUDGET,
        },
        "arm_overall_success": overall_means,
        "arm_early_success": early,
        "arm_late_success": late,
        "generational_slopes": slopes,
        "hypothesis_tests": tests,
        "meta_parameter_change": {
            "n_seeds": len(meta_change),
            "lr_changed_seeds": lr_changed,
            "decay_changed_seeds": decay_changed,
            "examples": meta_change[:4],
        },
        "budget_used": {arm: stats.mean([r["budget_used"] for r in runs[arm]]) for arm in arms},
        "headline": {},
        "interpretation": (
            "Instrument result only. It shows whether this reviewer-owned harness can "
            "separate first-order inheritance from second-order meta-improvement on a "
            "substrate where the right answer is knowable. It says nothing about the "
            "CAIN engine, whose source is withheld."
        ),
    }
    h = out["headline"]
    h["first_order_inheritance"] = (
        "SUPPORTED BY INSTRUMENT" if tests["H1_INHERITANCE_vs_RESET"]["p_holm"] < 0.05
        and tests["H1_INHERITANCE_vs_RESET"]["mean_diff"] >= SESOI else "NOT SUPPORTED")
    h["cross_generation_transfer"] = (
        "SUPPORTED BY INSTRUMENT" if tests["H3_LATE_vs_EARLY_INHERITANCE"]["p_holm"] < 0.05
        and tests["H3_LATE_vs_EARLY_INHERITANCE"]["mean_diff"] >= SESOI else "NOT SUPPORTED")
    h["second_order_meta_improvement"] = (
        "SUPPORTED BY INSTRUMENT" if tests["H4_RECURSIVE_META_vs_INHERITANCE"]["p_holm"] < 0.05
        and tests["H4_RECURSIVE_META_vs_INHERITANCE"]["mean_diff"] >= SESOI else "NOT ESTABLISHED")
    h["generational_compounding"] = (
        "POSITIVE" if slopes["INHERITANCE"]["mean_slope"] > 0
        and slopes["INHERITANCE"]["positive_seeds"] > len(SEEDS) / 2 else "FLAT OR NEGATIVE")
    h["negative_control_random_slope"] = slopes["RANDOM"]["mean_slope"]

    (HERE / "RESULTS.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({"headline": h,
                      "tests": {k: {"mean_diff": v["mean_diff"], "p": v["p_two_sided"],
                                    "p_holm": v["p_holm"], "decision": v["decision"]}
                                for k, v in tests.items()},
                      "slopes": {k: v["mean_slope"] for k, v in slopes.items()}}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
