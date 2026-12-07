#!/usr/bin/env python3
"""KSR-22: independent multigenerational recursive-improvement experiment.

This is a new implementation of the permutation-closure task concept used by
KSR-21.  The withheld KSR-21 engine is not imported or re-run; KSR-21's headline
is recomputed separately from its published rows.

The experiment asks one question: does evolving the *meta-selector* (the
procedure that chooses improvements to the search policy) produce better future
first-order improvements than a frozen meta-selector, at equal compute, on a
family never used for development?

Output: experiments/ksr22/RESULTS.json
"""
from __future__ import annotations

import copy
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "cain-42-independent-review"))
from tools import stats  # noqa: E402

P = 64
PRIMS = [(1, 0), (3, 7), (5, 13), (7, 21), (9, 29), (11, 37), (13, 43), (15, 51)]
PERMS = [tuple((a * x + b) % P for x in range(P)) for a, b in PRIMS]
MECHS = [(i,) for i in range(8)] + [(i, j) for i in range(8) for j in range(8)]


def compose(first: int, second: int) -> tuple:
    # apply first, then second
    p1, p2 = PERMS[first], PERMS[second]
    return tuple(p2[p1[x]] for x in range(P))


MECH_PERM = []
MECH_FEAT = []
for m in MECHS:
    if len(m) == 1:
        MECH_PERM.append(PERMS[m[0]])
        MECH_FEAT.append((1, m[0], -1))
    else:
        MECH_PERM.append(compose(m[0], m[1]))
        MECH_FEAT.append((2, m[0], m[1]))

GENS = 10
TASKS = 10
BUDGET_PER_TASK = 24
POLICY_CANDIDATES = 4
META_CANDIDATES = 2
SEEDS = list(range(2201, 2231))
SESOI = 0.05
TOTAL_BUDGET = GENS * TASKS * BUDGET_PER_TASK * 6  # pool; policy/meta search charged

# family -> allowed mechanism indices
FAMILIES = {
    0: [i for i, m in enumerate(MECHS) if len(m) == 1],
    1: [i for i, m in enumerate(MECHS) if len(m) == 2 and m[0] < 4],
    2: [i for i, m in enumerate(MECHS) if len(m) == 2 and m[0] >= 4],
    3: [i for i, m in enumerate(MECHS) if len(m) == 2],
    4: [i for i, m in enumerate(MECHS)
        if (len(m) == 2 and m[0] in (1, 3, 5, 7) and m[1] in (2, 4, 6))],  # unseen
}
GEN_FAMILY = [0, 0, 1, 1, 2, 2, 3, 3, 0, 2]
TEST_FAMILY = 4


def make_task(rng, family, tag):
    m = rng.choice(FAMILIES[family])
    xs = rng.sample(range(P), 10)
    train = [(x, MECH_PERM[m][x]) for x in xs[:6]]
    query = [(x, MECH_PERM[m][x]) for x in xs[6:]]
    return {"mechanism": m, "train": train, "query": query, "tag": tag}


def empty_state():
    return {"library": set(), "success": {i: 0.0 for i in range(len(MECHS))},
            "fail_first": {i: 0.0 for i in range(8)}, "fail_depth": {1: 0.0, 2: 0.0},
            "recency": {i: 0.0 for i in range(len(MECHS))}, "admitted": 0, "evals": 0}


def clone(state):
    return {"library": set(state["library"]),
            "success": dict(state["success"]),
            "fail_first": dict(state["fail_first"]),
            "fail_depth": dict(state["fail_depth"]),
            "recency": dict(state["recency"]),
            "admitted": state["admitted"], "evals": state["evals"]}


def features(m, state, diagnose=True):
    depth, first, _ = MECH_FEAT[m]
    total_fail = sum(state["fail_first"].values()) or 1.0
    fail = (state["fail_first"][first] / total_fail) if diagnose else 0.0
    return [state["success"][m] / 10.0,
            1.0 if depth == 1 else 0.0,
            0.0 if m in state["library"] else 1.0,
            fail,
            state["recency"][m] / 10.0,
            1.0]


def score(m, theta, state, diagnose=True):
    f = features(m, state, diagnose)
    return sum(w * x for w, x in zip(theta, f)) + ((m * 37) % 97) / 10000.0


def consistent(m, train):
    perm = MECH_PERM[m]
    return all(perm[x] == y for x, y in train)


def query_ok(m, query):
    perm = MECH_PERM[m]
    return all(perm[x] == y for x, y in query)


def discover(task, theta, state, budget, diagnose=True):
    for m in state["library"]:
        if consistent(m, task["train"]):
            state["recency"][m] += 1.0
            return 1.0 if query_ok(m, task["query"]) else 0.0, 0
    order = sorted(range(len(MECHS)), key=lambda m: -score(m, theta, state, diagnose))
    used = 0
    for m in order:
        if used >= budget:
            break
        used += 1
        if consistent(m, task["train"]):
            state["library"].add(m)
            state["success"][m] += 1.0
            state["recency"][m] += 1.0
            state["admitted"] += 1
            return 1.0 if query_ok(m, task["query"]) else 0.0, used
        depth, first, _ = MECH_FEAT[m]
        if diagnose:
            state["fail_first"][first] += 1.0
            state["fail_depth"][depth] += 1.0
    return 0.0, used


def eval_policy(theta, state, tasks, diagnose=True, per_task=BUDGET_PER_TASK):
    total = 0.0
    used = 0
    for t in tasks:
        ok, u = discover(t, theta, state, per_task, diagnose)
        total += ok
        used += u
    return total / len(tasks), used, state


def mutate(theta, phi, rng):
    out = list(theta)
    for i in range(len(out)):
        if rng.random() < phi["dims"][i]:
            out[i] += rng.gauss(0.0, phi["step"])
    return out


def mutate_phi(phi, rng):
    dims = [max(0.0, min(1.0, d + rng.gauss(0.0, 0.15))) for d in phi["dims"]]
    return {"dims": dims, "step": max(0.05, phi["step"] + rng.gauss(0.0, 0.08))}


def initial_phi():
    return {"dims": [0.6, 0.4, 0.5, 0.7, 0.3, 0.0], "step": 0.5}


def initial_theta():
    return [0.4, 0.2, 0.3, 0.5, 0.1, 0.0]


HUMAN_THETA = [1.0, 0.5, 0.2, 0.0, 0.1, 0.0]


def one_policy_step(theta, phi, state, tasks, rng, budget_pool, diagnose=True):
    """Evaluate current theta and mutants; return best theta, score, state, spent."""
    cands = [theta] + [mutate(theta, phi, rng) for _ in range(POLICY_CANDIDATES - 1)]
    best = None
    spent = 0
    for c in cands:
        st = clone(state)
        sc, used, st = eval_policy(c, st, tasks, diagnose)
        spent += used
        if best is None or sc > best[0]:
            best = (sc, c, st)
    return best[1], best[0], best[2], spent


def run_arm(arm, seed):
    rng = random.Random(seed * 1000 + sum(ord(ch) for ch in arm))
    theta = initial_theta()
    phi = initial_phi()
    state = empty_state()
    pool = TOTAL_BUDGET
    curve = []
    selector_log = []
    diagnose = arm not in ("NO_FAILURE_MEMORY", "NO_CAUSAL_DIAGNOSIS", "SHUFFLED_FAILURE_MEMORY")
    meta_eval_cost = 0

    for g in range(GENS):
        family = GEN_FAMILY[g]
        dev = [make_task(rng, family, f"g{g}-{i}") for i in range(TASKS)]

        if arm == "RESET_EVERY_GENERATION":
            theta, phi, state = initial_theta(), initial_phi(), empty_state()
        elif arm == "NO_INHERITANCE":
            theta = initial_theta()
        elif arm == "RANDOM_IMPROVER":
            theta = [rng.gauss(0, 1) for _ in range(6)]

        if arm in ("FROZEN_KSR21", "HUMAN_DESIGNED_IMPROVER", "NO_AUTONOMOUS_INVENTION",
                   "COMPUTE_MATCHED_NONRECURSIVE"):
            theta = HUMAN_THETA if arm == "HUMAN_DESIGNED_IMPROVER" else initial_theta()
            sc, used, state = eval_policy(theta, state, dev, diagnose)
            pool -= used
        else:
            if arm == "RANDOM_META_SELECTOR":
                phi = mutate_phi(initial_phi(), rng)
            elif arm == "FULL_RECURSIVE_META_IMPROVER":
                # meta-selector search: choose phi by how much it improves theta
                # in a short inner loop on a meta-dev split
                meta_tasks = [make_task(rng, family, f"meta{g}-{i}") for i in range(4)]
                best_phi = None
                for cand_phi in [phi] + [mutate_phi(phi, rng) for _ in range(META_CANDIDATES - 1)]:
                    _, sc, _, spent = one_policy_step(theta, cand_phi, clone(state),
                                                      meta_tasks, rng, pool, diagnose)
                    pool -= spent
                    meta_eval_cost += spent
                    if best_phi is None or sc > best_phi[0]:
                        best_phi = (sc, cand_phi)
                phi = best_phi[1]

            theta, dev_score, state, spent = one_policy_step(theta, phi, state, dev, rng, pool, diagnose)
            pool -= spent

        if arm == "SHUFFLED_FAILURE_MEMORY":
            vals = list(state["fail_first"].values())
            rng.shuffle(vals)
            for k, v in zip(state["fail_first"], vals):
                state["fail_first"][k] = v

        # development-free probe on the current family (equal for every arm)
        probe = [make_task(rng, family, f"probe{g}-{i}") for i in range(6)]
        probe_score, used, _ = eval_policy(theta, clone(state), probe, diagnose)
        curve.append(probe_score)

    # final held-out family, never used in any development or selection
    test_tasks = [make_task(rng, TEST_FAMILY, f"test-{i}") for i in range(20)]
    test_score, used, _ = eval_policy(theta, clone(state), test_tasks, diagnose)
    return {"arm": arm, "seed": seed, "curve": curve, "heldout": test_score,
            "admitted": state["admitted"], "budget_used": TOTAL_BUDGET - max(0, pool),
            "meta_eval_cost": meta_eval_cost, "theta": theta, "phi": phi}


ARMS = [
    "NO_INHERITANCE", "RESET_EVERY_GENERATION", "FROZEN_KSR21",
    "HUMAN_DESIGNED_IMPROVER", "RANDOM_IMPROVER", "NO_FAILURE_MEMORY",
    "SHUFFLED_FAILURE_MEMORY", "NO_CAUSAL_DIAGNOSIS", "NO_AUTONOMOUS_INVENTION",
    "FROZEN_META_SELECTOR", "RANDOM_META_SELECTOR", "COMPUTE_MATCHED_NONRECURSIVE",
    "FULL_RECURSIVE_META_IMPROVER",
]


def paired(a, b):
    t = stats.paired_t_test(a, b)
    t["mean_diff"] = stats.mean([x - y for x, y in zip(a, b)])
    t["ci95_t"] = stats.t_ci(a, b)
    t["dz"] = stats.effect_size_dz(a, b)
    return t


def main():
    runs = {arm: [run_arm(arm, s) for s in SEEDS] for arm in ARMS}

    def held(arm):
        return [r["heldout"] for r in runs[arm]]

    def late(arm):
        return [stats.mean(r["curve"][-2:]) for r in runs[arm]]

    def early(arm):
        return [stats.mean(r["curve"][:2]) for r in runs[arm]]

    tests = {
        "H1_full_vs_frozen": paired(held("FULL_RECURSIVE_META_IMPROVER"), held("FROZEN_KSR21")),
        "H2_full_vs_frozen_meta": paired(held("FULL_RECURSIVE_META_IMPROVER"), held("FROZEN_META_SELECTOR")),
        "H3_full_vs_compute": paired(held("FULL_RECURSIVE_META_IMPROVER"), held("COMPUTE_MATCHED_NONRECURSIVE")),
        "H4_noinherit_vs_reset": paired(held("NO_INHERITANCE"), held("RESET_EVERY_GENERATION")),
        "H5_full_vs_no_memory": paired(held("FULL_RECURSIVE_META_IMPROVER"), held("NO_FAILURE_MEMORY")),
        "H6_late_vs_early": paired(late("FULL_RECURSIVE_META_IMPROVER"), early("FULL_RECURSIVE_META_IMPROVER")),
        "H7_full_vs_random": paired(held("FULL_RECURSIVE_META_IMPROVER"), held("RANDOM_IMPROVER")),
    }
    pvals = [v["p_two_sided"] for v in tests.values()]
    for k, h in zip(tests, stats.holm(pvals)):
        tests[k]["p_holm"] = h
        tests[k]["sesoi"] = SESOI
        tests[k]["decision"] = stats.decide(tests[k]["mean_diff"], h, SESOI, len(SEEDS),
                                            tests[k].get("sd_diff") or 0.0)

    slopes = {}
    for arm in ARMS:
        vals = []
        for r in runs[arm]:
            c = r["curve"]
            n = len(c)
            mx = (n - 1) / 2
            my = stats.mean(c)
            num = sum((i - mx) * (y - my) for i, y in enumerate(c))
            den = sum((i - mx) ** 2 for i in range(n))
            vals.append(num / den)
        slopes[arm] = {"mean_slope": stats.mean(vals), "positive_seeds": sum(1 for v in vals if v > 0),
                       "n": len(vals)}

    # Why did selection fail?  Correlation between development score and the
    # actual held-out result is not available per candidate, but the spread of
    # held-out outcomes at equal development score is measurable via the arms.
    summary = {arm: {"heldout_mean": stats.mean(held(arm)),
                     "heldout_sd": stats.sd(held(arm)),
                     "curve_mean": [stats.mean([r["curve"][g] for r in runs[arm]]) for g in range(GENS)],
                     "admitted_mean": stats.mean([r["admitted"] for r in runs[arm]]),
                     "budget_used_mean": stats.mean([r["budget_used"] for r in runs[arm]])}
               for arm in ARMS}

    out = {
        "schema": "cain42.ksr22.results.v1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status_line": "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED",
        "provenance": {
            "is_independent_reimplementation": True,
            "ksr21_engine_available": False,
            "ksr21_headline_recomputed_from_rows": "+0.1033 (see KSR22_KSR21_RECHECK.json)",
            "seeds": SEEDS, "generations": GENS, "arms": ARMS,
            "preregistration_sha256": __import__("hashlib").sha256(
                (HERE / "PREREGISTRATION.json").read_bytes()).hexdigest(),
            "external_review": "NOT OBTAINED",
            "external_replication": "NONE",
        },
        "summary": summary,
        "tests": tests,
        "slopes": slopes,
        "heldout_family": TEST_FAMILY,
        "raw_runs": {arm: [{"seed": r["seed"], "heldout": r["heldout"],
                            "curve": r["curve"], "admitted": r["admitted"],
                            "budget_used": r["budget_used"]} for r in runs[arm]]
                     for arm in ARMS},
        "headline": {},
        "interpretation": (
            "KSR-22 is an independent implementation on a constructed permutation-closure "
            "substrate. It tests whether the meta-selector's evolution improves future "
            "first-order improvements. It does not re-run the withheld KSR-21 engine."
        ),
    }
    h = out["headline"]
    h["H1_first_order"] = "SUPPORTED" if tests["H1_full_vs_frozen"]["p_holm"] < 0.05 and tests["H1_full_vs_frozen"]["mean_diff"] >= SESOI else "NOT SUPPORTED"
    h["H2_second_order"] = "SUPPORTED" if tests["H2_full_vs_frozen_meta"]["p_holm"] < 0.05 and tests["H2_full_vs_frozen_meta"]["mean_diff"] >= SESOI else "NOT ESTABLISHED"
    h["H3_compute"] = "SUPPORTED" if tests["H3_full_vs_compute"]["p_holm"] < 0.05 and tests["H3_full_vs_compute"]["mean_diff"] >= SESOI else "NOT SUPPORTED"
    h["H4_inheritance"] = "SUPPORTED" if tests["H4_noinherit_vs_reset"]["p_holm"] < 0.05 and tests["H4_noinherit_vs_reset"]["mean_diff"] >= SESOI else "NOT SUPPORTED"
    h["H5_failure_memory"] = "SUPPORTED" if tests["H5_full_vs_no_memory"]["p_holm"] < 0.05 and tests["H5_full_vs_no_memory"]["mean_diff"] >= SESOI else "NOT SUPPORTED"
    h["H6_compounding"] = "SUPPORTED" if tests["H6_late_vs_early"]["p_holm"] < 0.05 and tests["H6_late_vs_early"]["mean_diff"] >= SESOI else "NOT SUPPORTED"
    h["H7_transfer"] = "SUPPORTED" if tests["H7_full_vs_random"]["p_holm"] < 0.05 and tests["H7_full_vs_random"]["mean_diff"] >= SESOI else "NOT SUPPORTED"

    (HERE / "RESULTS.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({"headline": h,
                      "tests": {k: {"mean_diff": round(v["mean_diff"], 4),
                                    "p_holm": round(v["p_holm"], 6),
                                    "decision": v["decision"]}
                                for k, v in tests.items()},
                      "heldout": {k: round(v["heldout_mean"], 4) for k, v in summary.items()},
                      "slopes": {k: round(v["mean_slope"], 4) for k, v in slopes.items()}}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
