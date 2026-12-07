#!/usr/bin/env python3
"""KSR-49: program synthesis, learned prior vs compute-matched uniform search.

Programs are typed step sequences in the KSR-48 DSL (mine / mine_again / pairs /
IR / trim). Both arms spend the same number of program evaluations per
generation and are scored the same way on fresh worlds.

  UNIFORM   sample programs uniformly, keep the best
  CEM       maintain a per-slot categorical prior, sample, move the prior toward
            the top-k, inherit it across generations (the chain)

Primary endpoint: the best program's score on a fixed fresh test suite, at
matched cumulative evaluations. A CEM win is a search-efficiency gain; a tie
means a learned prior adds nothing over uniform search at this budget.

    python3 scripts/ksr49/program_search.py --gens 5 --n 16 --workers 3
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts" / "ksr49"
SLOTS = 4
EVAL_GENS = 2

from cain.ksr24 import substrate as S  # noqa: E402
from cain.ksr48.dsl import Program, Step, score_deploy, validate  # noqa: E402

PROTOS = [
    Step("mine", (4,)), Step("mine", (8,)), Step("mine", (12,)), Step("mine", (16,)),
    Step("mine_again", (4,)), Step("mine_again", (6,)),
    Step("pairs", (8,)), Step("pairs", (12,)),
    Step("ir", (60,)), Step("ir", (100,)),
    Step("trim", (64,)), Step("trim", (128,)),
]
TEST_SALT = "ksr49-test-2026-12-05"
TEST_WORLDS = 4


def sample(probs, rng):
    while True:
        steps = tuple(rng.choices(PROTOS, weights=probs[i], k=1)[0] for i in range(SLOTS))
        try:
            return validate(Program(steps))
        except Exception:
            continue


def job(a):
    pd, salt, wid, tag = a
    p = Program.from_dict(pd)
    w = S.MultiDomainWorld(salt, wid, "perm_deep")
    return score_deploy(p, w, EVAL_GENS, tag)


def evaluate(progs, salt, pool, tag, worlds=2):
    jobs = [(p.to_dict(), salt, wid, f"{tag}|{i}|{wid}")
            for i, p in enumerate(progs) for wid in range(worlds)]
    vals = list(pool.map(job, jobs, chunksize=1))
    return [statistics.mean(vals[i * worlds:(i + 1) * worlds]) for i in range(len(progs))]


def test_score(p, pool):
    jobs = [(p.to_dict(), TEST_SALT, wid, f"test|{wid}") for wid in range(TEST_WORLDS)]
    return statistics.mean(pool.map(job, jobs, chunksize=1))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gens", type=int, default=5)
    ap.add_argument("--n", type=int, default=16)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    rng = random.Random(20261205)
    uniform_probs = [[1.0] * len(PROTOS) for _ in range(SLOTS)]
    cem_probs = [[1.0] * len(PROTOS) for _ in range(SLOTS)]

    curves = {"UNIFORM": [], "CEM": []}
    best = {"UNIFORM": (None, -1.0), "CEM": (None, -1.0)}
    per_gen = []
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for g in range(a.gens):
            salt = f"ksr49-train-g{g}-2026-12-05"
            u_progs = [sample(uniform_probs, rng) for _ in range(a.n)]
            c_progs = [sample(cem_probs, rng) for _ in range(a.n)]
            u_scores = evaluate(u_progs, salt, pool, f"u{g}")
            c_scores = evaluate(c_progs, salt, pool, f"c{g}")
            for arm, progs, scores in (("UNIFORM", u_progs, u_scores), ("CEM", c_progs, c_scores)):
                i = max(range(len(progs)), key=lambda j: scores[j])
                if scores[i] > best[arm][1]:
                    best[arm] = (progs[i], scores[i])
            # CEM prior update toward the top quartile
            order = sorted(range(a.n), key=lambda j: -c_scores[j])
            top = order[:max(2, a.n // 4)]
            alpha = 0.35
            for slot in range(SLOTS):
                counts = [1.0] * len(PROTOS)
                for j in top:
                    step = c_progs[j].steps[slot]
                    for k, proto in enumerate(PROTOS):
                        if proto == step:
                            counts[k] += 1.0
                s = sum(counts)
                cem_probs[slot] = [(1 - alpha) * cem_probs[slot][k] + alpha * counts[k] / s
                                   for k in range(len(PROTOS))]
            curves["UNIFORM"].append(round(test_score(best["UNIFORM"][0], pool), 6))
            curves["CEM"].append(round(test_score(best["CEM"][0], pool), 6))
            per_gen.append({"gen": g, "n_per_arm": a.n, "cum": (g + 1) * a.n,
                            "uniform_train": round(max(u_scores), 6),
                            "cem_train": round(max(c_scores), 6),
                            "uniform_test": curves["UNIFORM"][-1],
                            "cem_test": curves["CEM"][-1]})
            print(f"gen {g} cum={per_gen[-1]['cum']} uniform={curves['UNIFORM'][-1]} "
                  f"cem={curves['CEM'][-1]} {time.time()-t0:.0f}s", flush=True)

    # paired test contrast on the final programs
    jobs = []
    for arm in ("UNIFORM", "CEM"):
        p = best[arm][0]
        for wid in range(TEST_WORLDS):
            jobs.append((p.to_dict(), TEST_SALT, wid, f"final|{arm}|{wid}"))
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        vals = list(pool.map(job, jobs, chunksize=1))
    u = vals[:TEST_WORLDS]
    c = vals[TEST_WORLDS:]
    d = [x - y for x, y in zip(c, u)]
    m = statistics.mean(d)
    se = statistics.stdev(d) / len(d) ** 0.5 if len(d) > 1 else 0.0
    contrast = {"n": len(d), "mean_diff": round(m, 6),
                "ci95": [round(m - 1.96 * se, 6), round(m + 1.96 * se, 6)],
                "mde80": round(2.8 * se, 6),
                "status": ("UNDERPOWERED" if 2.8 * se > 0.05 else
                           "CONFIRMED" if m >= 0.05 else
                           "INFORMATIVE_NULL" if abs(m) < 0.05 else "INCONCLUSIVE")}
    doc = {
        "schema": "cain42.ksr49.program_search.v1",
        "status_line": "AGI: NOT ESTABLISHED \u00b7 RSI: EXPERIMENTAL \u00b7 LEVEL E: NOT ESTABLISHED",
        "design": {"slots": SLOTS, "prototypes": len(PROTOS), "gens": a.gens,
                   "n_per_arm_per_gen": a.n, "eval_gens": EVAL_GENS,
                   "test_worlds": TEST_WORLDS, "test_salt": TEST_SALT},
        "curves": curves, "per_gen": per_gen,
        "final_programs": {k: v[0].describe() for k, v in best.items()},
        "final_train": {k: round(v[1], 6) for k, v in best.items()},
        "final_test_contrast": contrast,
        "reading": ("CEM vs uniform at matched cumulative evaluations. A win is a "
                    "search-efficiency gain from the learned program prior; a tie "
                    "means the prior adds nothing at this budget."),
        "limitations": ["constructed permutation substrate", "declared program grammar",
                        "small evaluation budget", "no external reproduction"],
        "wall_clock_s": round(time.time() - t0, 2), "model_calls": 0,
    }
    dest = Path(a.out) if a.out else OUT / "KSR49_PROGRAM_SEARCH.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(doc, indent=2) + "\n")
    print(json.dumps({"curves": curves, "final_programs": doc["final_programs"],
                      "final_train": doc["final_train"],
                      "final_test_contrast": contrast}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
