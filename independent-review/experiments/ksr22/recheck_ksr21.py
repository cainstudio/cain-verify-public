#!/usr/bin/env python3
"""Recompute KSR-21's headline from its published rows.

This does not re-run the withheld engine. It reads KSR21_ROWS_C1/C2.json and
recomputes the paired contrast G_full - A_frozen, plus the selector evidence.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "cain-42-independent-review"))
from tools import stats  # noqa: E402

ART = ROOT / "artifacts" / "ksr21"


def rows():
    out = []
    for name in ("KSR21_ROWS_C1.json", "KSR21_ROWS_C2.json"):
        d = json.loads((ART / name).read_text())
        out.extend(d["rows"])
    return out


def main() -> int:
    rs = rows()
    full = [r["arms"]["G_full"]["train"] for r in rs]
    frozen = [r["arms"]["A_frozen"]["train"] for r in rs]
    sel = [r["arms"]["G_no_selection"]["train"] for r in rs]
    t = stats.paired_t_test(full, frozen)
    d = [a - b for a, b in zip(full, frozen)]
    t_sel = stats.paired_t_test(full, sel)
    d_sel = [a - b for a, b in zip(full, sel)]
    out = {
        "schema": "cain42.ksr22.ksr21_recheck.v1",
        "source_rows": ["artifacts/ksr21/KSR21_ROWS_C1.json", "artifacts/ksr21/KSR21_ROWS_C2.json"],
        "n_worlds": len(rs),
        "H01_full_minus_frozen_train": {
            "published": 0.103299,
            "recomputed": stats.mean(d),
            "sd": stats.sd(d),
            "ci95_t": stats.t_ci(full, frozen),
            "p_two_sided": t["p_two_sided"],
            "matches_published": abs(stats.mean(d) - 0.103299) < 1e-5,
        },
        "H10_selector_harm": {
            "published": -0.0113,
            "recomputed_full_minus_no_selection": stats.mean(d_sel),
            "p_two_sided": t_sel["p_two_sided"],
            "matches_published": abs(stats.mean(d_sel) + 0.0113) < 5e-4,
        },
        "useful_rate": {
            "full": stats.mean([r["arms"]["G_full"]["useful"] for r in rs]),
            "strong_fixed": stats.mean([r["arms"]["F_strong"]["useful"] for r in rs]),
        },
        "engine_source_available": False,
        "limit": "Rows reproduce the headline arithmetic. The withheld engine cannot be re-run from this package.",
    }
    (HERE / "KSR22_KSR21_RECHECK.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
