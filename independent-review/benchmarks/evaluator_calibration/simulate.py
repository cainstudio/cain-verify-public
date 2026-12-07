#!/usr/bin/env python3
"""Calibration and negative controls for the review package's statistics.

The point is to show that the analysis pipeline behaves correctly when the
answer is known, and to demonstrate two ways a benchmark can be made to look
positive without any real improvement:

  1. optional stopping (peeking and stopping when p < .05);
  2. uncorrected multiple comparisons across a family of arms.

These are simulations with a known ground truth.  They are NOT CAIN results and
they are NOT evidence for or against CAIN.  They are a calibration fixture for
reviewers who want to test the analysis code itself.

Output: benchmarks/evaluator_calibration/RESULTS.json
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools import stats  # noqa: E402

OUT = Path(__file__).resolve().parent / "RESULTS.json"
RNG_SEED = 20261207


def null_fpr(trials=4000, n=20, alpha=0.05) -> float:
    rng = random.Random(RNG_SEED)
    hits = 0
    for _ in range(trials):
        d = [rng.gauss(0.0, 1.0) for _ in range(n)]
        # one-sample t test of mean(d) == 0
        if stats.one_sample_t_test(d)["p_two_sided"] < alpha:
            hits += 1
    return hits / trials


def power(delta=0.5, trials=2000, n=20, alpha=0.05) -> float:
    rng = random.Random(RNG_SEED + 1)
    hits = 0
    for _ in range(trials):
        d = [rng.gauss(delta, 1.0) for _ in range(n)]
        if stats.one_sample_t_test(d)["p_two_sided"] < alpha:
            hits += 1
    return hits / trials


def fwer_uncorrected(trials=2000, n=20, m=7, alpha=0.05) -> dict:
    rng = random.Random(RNG_SEED + 2)
    any_hit = 0
    holm_hit = 0
    for _ in range(trials):
        ps = []
        for _ in range(m):
            d = [rng.gauss(0.0, 1.0) for _ in range(n)]
            ps.append(stats.one_sample_t_test(d)["p_two_sided"])
        if min(ps) < alpha:
            any_hit += 1
        if min(stats.holm(ps)) < alpha:
            holm_hit += 1
    return {"uncorrected_family_wise_error": any_hit / trials,
            "holm_family_wise_error": holm_hit / trials,
            "m": m, "n": n, "trials": trials}


def optional_stopping(trials=2000, max_n=100, step=5, alpha=0.05) -> float:
    """Peek every `step` samples and stop at the first p < alpha (true null)."""
    rng = random.Random(RNG_SEED + 3)
    hits = 0
    for _ in range(trials):
        data = []
        stopped = False
        while len(data) < max_n:
            data.extend(rng.gauss(0.0, 1.0) for _ in range(step))
            if stats.one_sample_t_test(data)["p_two_sided"] < alpha:
                stopped = True
                break
        if stopped:
            hits += 1
    return hits / trials


def t_quantile_sanity() -> dict:
    # known values: t_.975,20 = 2.0860; t_.975,15 = 2.1314; t_.975,19 = 2.0930
    return {
        "t_0.975_df20": stats.t_quantile(0.975, 20),
        "t_0.975_df15": stats.t_quantile(0.975, 15),
        "t_0.975_df19": stats.t_quantile(0.975, 19),
        "p_two_sided_t2.086_df20": stats.t_two_sided_p(2.0860, 20),
    }


def main() -> int:
    res = {
        "schema": "cain42.independent_review.evaluator_calibration.v1",
        "status_line": "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED",
        "purpose": "Known-ground-truth calibration fixture, not a CAIN experiment.",
        "seed": RNG_SEED,
        "t_distribution_sanity": t_quantile_sanity(),
        "type_i_error": {
            "nominal_alpha": 0.05,
            "single_test_fpr": null_fpr(),
            "family": fwer_uncorrected(),
            "optional_stopping_fpr": optional_stopping(),
            "interpretation": (
                "A single preregistered test holds its nominal rate. An uncorrected family "
                "of seven and optional stopping both inflate the false-positive rate. "
                "Any CAIN claim that was selected after peeking or without a family-wide "
                "correction is downgraded in the claim register."
            ),
        },
        "power": {
            "delta_0.5_sd_1_n_20": power(),
            "note": "approximate; paired design with unit SD of differences",
        },
    }
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
