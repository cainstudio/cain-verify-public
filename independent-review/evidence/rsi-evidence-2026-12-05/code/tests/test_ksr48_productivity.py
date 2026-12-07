"""KSR-48 improver-productivity tests. Pure arithmetic, no execution."""
from __future__ import annotations

from cain.ksr48.productivity import (bootstrap_ratio, chain_productivity,
                                     cost_per_validated, per_unit,
                                     world_productivity)


def test_per_unit_never_divides_by_zero():
    assert per_unit(3, 0) == 0.0
    assert per_unit(3, 500) == 6.0


def test_validated_only_zeroes_a_failed_rung():
    rows = [{"adopted": True, "meta_units": 100.0}]
    assert world_productivity(rows, validated_only=False) == [10.0]
    assert world_productivity(rows, validated_only=True, rung_validated=False) == [0.0]
    assert world_productivity(rows, validated_only=True, rung_validated=True) == [10.0]


def test_ratio_is_exactly_two_on_constant_arms():
    b = bootstrap_ratio([2.0] * 12, [1.0] * 12, n_boot=500)
    assert abs(b["ratio"] - 2.0) < 1e-9
    assert b["ci95"] == [2.0, 2.0]
    assert b["p_ge_2"] == 1.0
    assert b["p_ge_3"] == 0.0


def test_zero_predecessor_is_not_estimable_not_infinite():
    b = bootstrap_ratio([2.0] * 8, [0.0] * 8, n_boot=200)
    assert b["ratio"] is None
    assert b["ci95"] is None


def test_cost_per_validated_refuses_zero():
    assert cost_per_validated(0, 100.0) is None
    assert cost_per_validated(2, 100.0) == 50.0


def _rung(n, ok, adopted, units=100.0, worlds=4):
    return {"rung": n, "verdict": "VALIDATED" if ok else "NO_IMPROVEMENT",
            "rows": [{"adopted": adopted, "meta_units": units} for _ in range(worlds)]}


def test_failed_rung_contributes_zero_validated_improvements():
    out = chain_productivity([_rung(1, False, True)])
    assert out["series"][0]["validated_improvements"] == 0
    assert out["series"][0]["validated_productivity"] == 0.0
    assert out["series"][0]["proposal_productivity"] > 0


def test_doubling_rejected_when_predecessor_is_better():
    a = _rung(1, True, True)
    b = _rung(2, True, False)
    out = chain_productivity([a, b])
    assert out["tests"][0]["doubling"]["verdict"] == "REJECTED"
    assert out["doubling_supported"] == 0
