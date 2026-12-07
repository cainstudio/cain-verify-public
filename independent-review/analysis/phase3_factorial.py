#!/usr/bin/env python3
"""Phase 3: does RSI actually occur?  Factorial coverage and measured contrasts.

This does not run a new experiment.  It maps the arms that already exist in the
published KSR-83 and KSR-92 records onto the ten-arm factorial required by the
review mission, computes the generation contrasts from the published raw data,
and states plainly which cells are PRESENT, APPROXIMATE or MISSING.

Output: analysis/PHASE3_FACTORIAL_GAP.json

Interpretation rule used here (and in the claim register):
  * ordinary task learning / within-generation optimisation are NOT RSI;
  * inheritance is NOT compounding;
  * a positive late-minus-early slope is necessary but not sufficient;
  * second-order RSI requires a demonstrated gain in the improvement mechanism
    itself at matched budget on held-out tasks, not a better fixed policy.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import stats  # noqa: E402

EVID = ROOT / "evidence"
OUT = ROOT / "analysis"

FACTORIAL = [
    ("RESET", "Re-initialise the improvement mechanism every generation.",
     {"ksr83": "RESET_META", "ksr92": "RESET_DISCOVERY"}),
    ("RANDOM", "Random change at the same budget.",
     {"ksr83": "RANDOM_META_CHANGE", "ksr92": "RANDOM_SHARED_MODEL"}),
    ("FROZEN", "Frozen predecessor procedure; no adaptation.",
     {"ksr83": "META_FROZEN_BEST", "ksr92": "FROZEN_DISCOVERY"}),
    ("ADAPTIVE", "Adapt within a generation (selection / local search).",
     {"ksr83": "FULL_RECURSIVE_META (within-gen component only; not isolated)",
      "ksr92": "TASK_SPECIFIC_FIT (approximation)"}),
    ("INHERITANCE", "Carry the learned mechanism to the next generation.",
     {"ksr83": "FULL_RECURSIVE_META vs NO_INHERITANCE",
      "ksr92": "FULL_RECURSIVE_DISCOVERY vs NO_SHARING"}),
    ("NO-META", "Object-level learning with the meta-policy disabled.",
     {"ksr83": "NO_DIAGNOSIS / SHUFFLED_FAILURE_MEMORY (partial)",
      "ksr92": "NO_LATENT_MAPPING (partial)"}),
    ("NO-TRANSFER", "Learn but forbid cross-task / cross-domain transfer.",
     {"ksr83": "not implemented as a separate arm",
      "ksr92": "TASK_SPECIFIC_FIT (approximation; not a transfer block)"}),
    ("SINGLE-GENERATION", "One generation only, same total compute.",
     {"ksr83": "not run", "ksr92": "not run"}),
    ("MULTIGENERATIONAL", "Several generations with an inherited mechanism.",
     {"ksr83": "FULL 0-5", "ksr92": "FULL 0-9"}),
    ("RECURSIVE-META-IMPROVEMENT", "The improvement mechanism itself improves.",
     {"ksr83": "BLOCKED (G0a headroom 0.0069 < 0.10)",
      "ksr92": "H8 FULL vs FROZEN_DISCOVERY"}),
]


def load(p: Path) -> dict:
    return json.loads(p.read_text())


def k83_deltas() -> dict:
    d = load(EVID / "ksr83" / "KSR83_GENERATIONAL_RESULTS.json")
    out = {}
    for arm, v in d["arms"].items():
        by_seed = [list(x) for _, x in sorted(v["train_curve_by_seed"].items(),
                                              key=lambda kv: int(kv[0]))]
        late = [stats.mean(x[3:]) for x in by_seed]
        early = [stats.mean(x[:3]) for x in by_seed]
        diff = [a - b for a, b in zip(late, early)]
        rec = {"mean_late_minus_early": stats.mean(diff),
               "sd": stats.sd(diff),
               "ci95_t": stats.t_ci(late, early),
               "p_two_sided_vs_zero": stats.two_sided_one_sample(diff),
               "curve_mean": v["train_curve_mean"]}
        out[arm] = rec
    # direct paired tests against FULL
    full = [list(x) for _, x in sorted(d["arms"]["FULL_RECURSIVE_META"]["train_curve_by_seed"].items(),
                                       key=lambda kv: int(kv[0]))]
    fd = [stats.mean(x[3:]) - stats.mean(x[:3]) for x in full]
    for control in ("RESET_META", "META_FROZEN_BEST", "RANDOM_META_CHANGE",
                    "NO_INHERITANCE", "COMPUTE_2X_NONRECURSIVE"):
        c = [list(x) for _, x in sorted(d["arms"][control]["train_curve_by_seed"].items(),
                                        key=lambda kv: int(kv[0]))]
        cd = [stats.mean(x[3:]) - stats.mean(x[:3]) for x in c]
        out[control]["vs_full_delta_test"] = stats.paired_t_test(fd, cd)
    return out


def k92_deltas() -> dict:
    raw = load(EVID / "ksr92" / "KSR92_RAW_RESULTS.json")
    by_arm = {}
    for lin in raw["lineages"]:
        by_arm.setdefault(lin["arm"], {})[lin["seed"]] = lin

    def metric(lin, gens):
        rows = [r for g in lin["gens"] if g["gen"] in gens for r in g["heldout"]]
        return sum(r["norm_cost"] + (1 if r["false_id"] else 0) for r in rows) / len(rows)

    seeds = sorted(by_arm["FULL_RECURSIVE_DISCOVERY"])
    full_early = [metric(by_arm["FULL_RECURSIVE_DISCOVERY"][s], (0, 1, 2)) for s in seeds]
    full_late = [metric(by_arm["FULL_RECURSIVE_DISCOVERY"][s], (7, 8, 9)) for s in seeds]
    out = {}
    for arm in sorted(by_arm):
        early = [metric(by_arm[arm][s], (0, 1, 2)) for s in seeds]
        late = [metric(by_arm[arm][s], (7, 8, 9)) for s in seeds]
        out[arm] = {
            "mean_early_penalised_cost": stats.mean(early),
            "mean_late_penalised_cost": stats.mean(late),
            "improvement_early_minus_late": stats.mean([e - l for e, l in zip(early, late)]),
            "ci95_t": stats.t_ci(early, late),
        }
    return out


def main() -> int:
    k83 = k83_deltas()
    k92 = k92_deltas()
    rows = []
    for name, definition, arms in FACTORIAL:
        rows.append({
            "cell": name,
            "definition": definition,
            "available_arms": arms,
            "status": (
                "APPROXIMATE" if "approximation" in json.dumps(arms).lower()
                or "partial" in json.dumps(arms).lower()
                else "MISSING" if "not " in json.dumps(arms).lower()
                else "PRESENT"
            ),
        })

    # measured answers to the seven-level ladder in the mission
    ladder = [
        {"level": 1, "name": "ordinary task learning",
         "answer": "OBSERVED", "basis": "all arms improve held-out success above chance."},
        {"level": 2, "name": "within-generation optimisation",
         "answer": "OBSERVED", "basis": "KSR-83/KSR-92 selection and local search components."},
        {"level": 3, "name": "knowledge inheritance",
         "answer": "SUPPORTED BUT PRELIMINARY",
         "basis": "KSR-83 FULL vs NO_INHERITANCE +0.398 (p=3.2e-8); KSR-92 H1 CONFIRMED."},
        {"level": 4, "name": "cross-generation transfer",
         "answer": "PARTIALLY SUPPORTED",
         "basis": "KSR-92 H1 confirmed vs memorisation; H2 vs strong per-task search NULL; KSR-83 H6 far transfer NULL."},
        {"level": 5, "name": "recursive improvement",
         "answer": "NOT ESTABLISHED",
         "basis": "KSR-83 H3/H4 blocked; KSR-92 H8 INFORMATIVE_NULL (p=0.071, Holm=0.71)."},
        {"level": 6, "name": "second-order meta-improvement",
         "answer": "NOT ESTABLISHED",
         "basis": "both records measured the meta headroom gate and failed it."},
        {"level": 7, "name": "genuine compounding improvement",
         "answer": "CONTRADICTED / NOT ESTABLISHED",
         "basis": "KSR-83 late-early -0.225; H7b vs RESET +0.020 (n.s.); KSR-92 H10 null, H11 underpowered."},
    ]

    report = {
        "schema": "cain42.independent_review.phase3_factorial.v1",
        "status_line": "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED",
        "design_note": (
            "Reuse-only analysis. No new CAIN experiment was run. Cells marked MISSING are "
            "requirements for a preregistered external replication, not results to be invented."
        ),
        "factorial": rows,
        "ksr83_generation_contrasts": k83,
        "ksr92_generation_contrasts": k92,
        "rsi_ladder": ladder,
        "headline": {
            "first_order_inheritance": "supported but preliminary on constructed substrates",
            "second_order_meta_improvement": "NOT ESTABLISHED in either record",
            "generational_compounding": "NOT ESTABLISHED; KSR-83 slope is negative",
            "cross_domain_transfer": "NOT ESTABLISHED; null or negative",
        },
        "required_next_experiment": {
            "preregistered_arms": [r["cell"] for r in rows],
            "must_be_independent": [
                "task generator written and held by the reviewer",
                "hidden held-out tasks never exposed to the system",
                "independent scoring implementation",
                "matched compute across arms",
                "preregistered SESOI, alpha and stopping rule",
                "negative controls and counterfactual arms",
                "external timestamp of the preregistration before execution",
            ],
            "reports": ["task success", "generalisation", "sample efficiency",
                        "compute efficiency", "test efficiency", "retention",
                        "transfer", "regression", "variance", "generational slope",
                        "change in the improvement mechanism itself"],
        },
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "PHASE3_FACTORIAL_GAP.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report["headline"], indent=1))
    print("MISSING cells:", [r["cell"] for r in rows if r["status"] == "MISSING"])
    print("WROTE", OUT / "PHASE3_FACTORIAL_GAP.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
