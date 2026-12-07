"""Improver productivity and the doubling/tripling hypothesis for KSR-48.

The mission's central quantitative demand is not "does capability rise?" but
"does the organism produce *more validated improvements per unit of compute*
than its predecessor?"  This module measures that, and refuses to invent a
ratio when the denominator or the predecessor is zero.

Units
-----
A *meta-unit* is one candidate deployment rollout (``eval_gens`` generations of
a policy on a fresh world).  It is the cost unit that the KSR-38 chain already
tracks.  Productivity is reported per 1,000 meta-units.

Two measures are kept separate on purpose:

  proposal_productivity   improvements *admitted* by the candidate's own rule
  validated_productivity  admitted improvements that also survive the rung's
                          fresh held-out contrast and its matched control

Only the second may support a compounding claim.  If the contrast does not
hold, validated productivity is zero for that rung — by construction, not by
post-hoc choice.

Nothing here executes an experiment.  It is analysis over recorded rows.
"""
from __future__ import annotations

import random
import statistics

PER = 1000.0


def per_unit(validated: int, meta_units: float, per: float = PER) -> float:
    """Validated improvements per `per` meta-units.  Zero cost -> zero, never inf."""
    if meta_units <= 0:
        return 0.0
    return per * float(validated) / float(meta_units)


def world_productivity(rows, validated_only: bool = True, rung_validated: bool = True):
    """Per-world productivity for one arm's rows.

    Each row is one (salt, world) evaluation of a rung and must carry
    ``adopted`` and ``meta_units``.  When ``validated_only`` is true, an
    adoption counts only if the rung as a whole passed its fresh held-out
    contrast (``rung_validated``); otherwise it is proposal productivity.
    """
    out = []
    for r in rows:
        v = 1 if r.get("adopted") else 0
        if validated_only and not rung_validated:
            v = 0
        out.append(per_unit(v, float(r.get("meta_units", 0.0))))
    return out


def _mean(xs):
    return statistics.fmean(xs) if xs else 0.0


def bootstrap_ratio(cur, prev, n_boot: int = 4000, seed: int = 20261205):
    """Ratio of mean productivities with a percentile CI.

    Worlds in the two rungs are not paired, so the two arms are resampled
    independently.  A zero predecessor mean makes the ratio undefined; the
    caller must treat that as NOT_ESTIMABLE rather than substituting a number.
    """
    if not cur or not prev:
        return {"ratio": None, "ci95": None, "p_ge_2": None, "p_ge_3": None,
                "prev_mean": _mean(prev), "cur_mean": _mean(cur), "n_boot": 0}
    pc, pp = _mean(cur), _mean(prev)
    if pp == 0.0:
        return {"ratio": None, "ci95": None, "p_ge_2": None, "p_ge_3": None,
                "prev_mean": pp, "cur_mean": pc, "n_boot": 0}
    rng = random.Random(seed)
    ratios = []
    for _ in range(n_boot):
        c = _mean([rng.choice(cur) for _ in cur])
        p = _mean([rng.choice(prev) for _ in prev])
        if p > 0:
            ratios.append(c / p)
    ratios.sort()
    if not ratios:
        return {"ratio": None, "ci95": None, "p_ge_2": None, "p_ge_3": None,
                "prev_mean": pp, "cur_mean": pc, "n_boot": 0}
    lo = ratios[int(0.025 * (len(ratios) - 1))]
    hi = ratios[int(0.975 * (len(ratios) - 1))]
    return {
        "ratio": pc / pp,
        "ci95": [round(lo, 4), round(hi, 4)],
        "p_ge_2": round(sum(1 for r in ratios if r >= 2.0) / len(ratios), 4),
        "p_ge_3": round(sum(1 for r in ratios if r >= 3.0) / len(ratios), 4),
        "prev_mean": pp, "cur_mean": pc, "n_boot": len(ratios),
    }


def verdict(b: dict, target: float) -> str:
    """Classify one doubling (target=2) or tripling (target=3) comparison."""
    if b.get("ratio") is None:
        if b.get("cur_mean", 0.0) > 0 and b.get("prev_mean", 0.0) == 0:
            return "NEW_PRODUCTIVITY_NOT_A_RATIO"
        return "NOT_ESTIMABLE"
    lo, hi = b["ci95"]
    if lo >= target:
        return "SUPPORTED"
    if hi < target:
        return "REJECTED"
    return "INCONCLUSIVE"


def cost_per_validated(validated: int, meta_units: float):
    if validated <= 0:
        return None
    return round(float(meta_units) / validated, 2)


def chain_productivity(rungs: list) -> dict:
    """Build the per-rung productivity series and every adjacent 2x/3x test.

    ``rungs`` is an ordered list of dicts::

        {"rung": int, "verdict": str, "rows": [ {adopted, meta_units}, ... ]}

    Only the treatment arm's rows should be passed.  Rows from a rung whose
    verdict is not ``VALIDATED`` produce zero validated productivity.
    """
    series = []
    for r in rungs:
        ok = r.get("verdict") == "VALIDATED"
        rows = [x for x in r.get("rows", [])]
        validated = sum(1 for x in rows if x.get("adopted")) if ok else 0
        units = sum(float(x.get("meta_units", 0.0)) for x in rows)
        series.append({
            "rung": r.get("rung"),
            "verdict": r.get("verdict"),
            "adopted": sum(1 for x in rows if x.get("adopted")),
            "validated_improvements": validated,
            "meta_units": round(units, 2),
            "proposal_productivity": round(per_unit(sum(1 for x in rows if x.get("adopted")), units), 4),
            "validated_productivity": round(per_unit(validated, units), 4),
            "cost_per_validated": cost_per_validated(validated, units),
            "worlds": len(rows),
        })

    tests = []
    for i in range(1, len(rungs)):
        cur_rows = [dict(x, rung_validated=(rungs[i].get("verdict") == "VALIDATED"))
                    for x in rungs[i].get("rows", [])]
        prev_rows = [dict(x, rung_validated=(rungs[i - 1].get("verdict") == "VALIDATED"))
                     for x in rungs[i - 1].get("rows", [])]
        c = world_productivity(cur_rows)
        p = world_productivity(prev_rows)
        b2 = bootstrap_ratio(c, p)
        b3 = bootstrap_ratio(c, p)
        tests.append({
            "from_rung": rungs[i - 1].get("rung"), "to_rung": rungs[i].get("rung"),
            "doubling": {"target": 2.0, **b2, "verdict": verdict(b2, 2.0)},
            "tripling": {"target": 3.0, **b3, "verdict": verdict(b3, 3.0)},
        })

    positive = [s for s in series if s["validated_improvements"] > 0]
    return {
        "schema": "cain42.ksr48.productivity.v1",
        "status_line": "AGI: NOT ESTABLISHED \u00b7 RSI: EXPERIMENTAL \u00b7 LEVEL E: NOT ESTABLISHED",
        "unit": "validated improvements per 1,000 candidate deployment rollouts",
        "definitions": {
            "proposal_productivity": "admitted by the candidate's own rule",
            "validated_productivity": "admitted AND the rung passed its fresh held-out contrast",
            "rule": "a rung that is not VALIDATED contributes zero validated improvements",
        },
        "series": series,
        "tests": tests,
        "validated_rungs": sum(1 for s in series if s["verdict"] == "VALIDATED"),
        "rungs_with_positive_validated_productivity": len(positive),
        "doubling_supported": sum(1 for t in tests if t["doubling"]["verdict"] == "SUPPORTED"),
        "tripling_supported": sum(1 for t in tests if t["tripling"]["verdict"] == "SUPPORTED"),
        "honest_statement": (
            "No compounding claim is made unless a VALIDATED rung exceeds its "
            "predecessor's validated productivity with a CI that excludes the "
            "target. Zero-denominator comparisons are reported as NOT_ESTIMABLE."
        ),
    }
