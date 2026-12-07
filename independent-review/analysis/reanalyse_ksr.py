#!/usr/bin/env python3
"""Independent statistical re-analysis of the two strongest recent RSI records.

This script reads the published raw records only.  It does not import CAIN
engine code and it does not use the CAIN-written verifier.  It recomputes:

  * every KSR-83 contrast from the per-seed arrays,
  * every KSR-92 contrast from the 260 published lineages,
  * generation slopes for both records,
  * the Holm family and the frozen decision rule,
  * a comparison against the numbers published by the CAIN team.

Output: analysis/REANALYSIS_RESULTS.json
Exit code 0 only if every recomputation is inside the published tolerance and
every decision class matches.  This is a record-level analysis: it cannot
re-derive a primitive table or re-execute the withheld engine.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import stats  # noqa: E402

EVID = ROOT / "evidence"
K83 = EVID / "ksr83"
K92 = EVID / "ksr92"
OUT = ROOT / "analysis"
TOL = 2e-6          # published KSR-92 numbers are rounded to 6 dp
P_TOL = 5e-6


def load(path: Path) -> dict:
    return json.loads(path.read_text())


# --------------------------------------------------------------------------
# KSR-83
# --------------------------------------------------------------------------

def reanalyse_ksr83() -> dict:
    st = load(K83 / "KSR83_STATISTICS.json")
    gen = load(K83 / "KSR83_GENERATIONAL_RESULTS.json")
    arms = st["arms"]

    def series(arm: str, metric: str) -> list[float]:
        return list(arms[arm]["raw"][metric])

    contrasts = []
    for t in st["primary"]:
        if t["metric"] == "late_minus_early":
            a = [x - y for x, y in zip(series(t["a"], "late_success"),
                                       series(t["a"], "early_success"))]
            if t["b"] is None:
                # one-sample test of the paired late-early difference against zero
                n = len(a)
                m = stats.mean(a)
                s = stats.sd(a)
                se = s / math.sqrt(n)
                tt = 0.0 if se == 0 else m / se
                p = 1.0 if se == 0 else stats.t_two_sided_p(tt, n - 1)
                crit = stats.t_quantile(0.975, n - 1)
                ci = [m - crit * se, m + crit * se]
                rec = {
                    "n": n, "mean_diff": m, "sd_diff": s, "t": tt,
                    "df": n - 1, "p_two_sided": p, "ci95_t": ci,
                    "dz": 0.0 if s == 0 else m / s,
                }
            else:
                b = [x - y for x, y in zip(series(t["b"], "late_success"),
                                           series(t["b"], "early_success"))]
                rec = stats.paired_t_test(a, b)
                rec["ci95_t"] = stats.t_ci(a, b)
                rec["ci95_bootstrap"] = stats.bootstrap_mean_ci(
                    stats.paired_diff(a, b)
                )
                rec["sign_flip"] = stats.sign_flip_p(a, b)
        else:
            a = series(t["a"], t["metric"])
            b = series(t["b"], t["metric"])
            rec = stats.paired_t_test(a, b)
            rec["ci95_t"] = stats.t_ci(a, b)
            rec["ci95_bootstrap"] = stats.bootstrap_mean_ci(
                stats.paired_diff(a, b)
            )
            rec["sign_flip"] = stats.sign_flip_p(a, b)
        contrasts.append({
            "id": t["name"],
            "role": t.get("role"),
            "metric": t["metric"],
            "a": t["a"],
            "b": t["b"],
            "recomputed": rec,
            "published": {
                "n": t["n"], "mean_diff": t["diff"], "sd_diff": t["sd"],
                "t": t["t"], "df": t["df"], "p_two_sided": t["p"],
                "ci95": t["ci"], "p_holm": t.get("p_holm"),
                "pass": t.get("pass"),
            },
            "delta_mean": rec["mean_diff"] - t["diff"],
            "delta_p": rec["p_two_sided"] - t["p"],
        })

    # Holm over the seven preregistered primaries only
    prim = [c for c in contrasts if c["role"] == "preregistered_primary"]
    adj = stats.holm([c["recomputed"]["p_two_sided"] for c in prim])
    for c, p in zip(prim, adj):
        c["recomputed"]["p_holm"] = p
        c["published"]["p_holm_recomputed"] = p
    # H1a binomial-style rule
    full = arms["FULL_RECURSIVE_META"]["raw"]
    h1a = sum(1 for v in full["admitted"] if v >= 1)
    h1a_rate = h1a / len(full["admitted"])

    # generation slope (ordinary least squares on per-seed curves)
    def curves(arm: str) -> list[list[float]]:
        by_seed = gen["arms"][arm]["train_curve_by_seed"]
        return [list(v) for _, v in sorted(by_seed.items(), key=lambda kv: int(kv[0]))]

    def slope(values: list[float]) -> float:
        n = len(values)
        xs = list(range(n))
        mx, my = stats.mean(xs), stats.mean(values)
        den = sum((x - mx) ** 2 for x in xs)
        return sum((x - mx) * (y - my) for x, y in zip(xs, values)) / den

    slopes = {}
    for arm in gen["arms"]:
        cs = curves(arm)
        slopes[arm] = {
            "per_seed_slope_mean": stats.mean([slope(c) for c in cs]),
            "curve_mean": gen["arms"][arm]["train_curve_mean"],
            "delta_late_minus_early": gen["arms"][arm]["delta"],
        }
    # paired slope difference FULL vs the controls named in the RSI question
    slope_tests = {}
    full_slopes = [slope(c) for c in curves("FULL_RECURSIVE_META")]
    for control in ("RESET_META", "META_FROZEN_BEST", "RANDOM_META_CHANGE",
                    "NO_INHERITANCE", "COMPUTE_2X_NONRECURSIVE"):
        if control not in gen["arms"]:
            continue
        cs = [slope(c) for c in curves(control)]
        rec = stats.paired_t_test(full_slopes, cs)
        rec["ci95_t"] = stats.t_ci(full_slopes, cs)
        slope_tests[control] = rec

    checks = []
    for c in contrasts:
        checks.append({
            "id": c["id"],
            "mean_matches": abs(c["delta_mean"]) <= TOL,
            "p_matches": abs(c["delta_p"]) <= P_TOL,
        })

    return {
        "record": "KSR-83",
        "source": "artifacts/ksr83 (vendored under evidence/ksr83)",
        "n_seeds": st["n_seeds"],
        "prereg_sha256": st["prereg_sha256"],
        "contrasts": contrasts,
        "h1a": {"admitted_seeds": h1a, "n": len(full["admitted"]), "rate": h1a_rate,
                "threshold": 0.90, "pass": h1a_rate >= 0.90},
        "generation_slopes": slopes,
        "slope_contrasts": slope_tests,
        "checks": checks,
        "all_mean_checks_pass": all(c["mean_matches"] for c in checks),
        "all_p_checks_pass": all(c["p_matches"] for c in checks),
    }


# --------------------------------------------------------------------------
# KSR-92
# --------------------------------------------------------------------------

K92_COMPARISONS = [
    ("H1_reuse_vs_no_sharing", "NO_SHARING", None),
    ("H2_reuse_vs_task_specific", "TASK_SPECIFIC_FIT", None),
    ("H3_vs_human_shared_model", "HUMAN_SHARED_MODEL", None),
    ("H4_invariance", "NO_INVARIANCE_LEARNING", None),
    ("H5_latent_mapping", "NO_LATENT_MAPPING", None),
    ("H6_symmetry", "NO_SYMMETRY_SEARCH", None),
    ("H7a_shuffled_tasks", "SHUFFLED_TASKS", None),
    ("H7b_shuffled_arguments", "SHUFFLED_ARGUMENTS", None),
    ("H7c_random_shared", "RANDOM_SHARED_MODEL", None),
    ("H8_second_order_vs_frozen", "FROZEN_DISCOVERY", None),
    ("H9_vs_reset", "RESET_DISCOVERY", None),
    ("H10_compounding_vs_compute_matched", "COMPUTE_MATCHED_NONRECURSIVE", None),
    ("H12_cross_domain_vs_task_specific", "TASK_SPECIFIC_FIT", ["BOOL2", "LAT5"]),
]
FULL92 = "FULL_RECURSIVE_DISCOVERY"
LAST = (7, 8, 9)


def _penalised(rows: list[dict]) -> float:
    return sum(r["norm_cost"] + (1.0 if r["false_id"] else 0.0) for r in rows) / len(rows)


def _seed_metric(lineage: dict, generations: tuple[int, ...] | list[int],
                 families: list[str] | None = None) -> float:
    rows = []
    for g in lineage["gens"]:
        if g["gen"] in generations:
            rows.extend(r for r in g["heldout"] if families is None or r["family"] in families)
    return _penalised(rows)


def reanalyse_ksr92() -> dict:
    raw = load(K92 / "KSR92_RAW_RESULTS.json")
    st = load(K92 / "KSR92_STATISTICS.json")
    lineages = raw["lineages"]
    by_arm: dict[str, dict[int, dict]] = {}
    for lin in lineages:
        by_arm.setdefault(lin["arm"], {})[lin["seed"]] = lin
    seeds = sorted(by_arm[FULL92])
    assert seeds == list(range(20)), seeds

    def vec(arm: str, gens=LAST, fams=None) -> list[float]:
        return [_seed_metric(by_arm[arm][s], gens, fams) for s in seeds]

    full = vec(FULL92)
    contrasts = []
    for cid, control, fams in K92_COMPARISONS:
        c = vec(control, LAST, fams)
        f = vec(FULL92, LAST, fams)
        # positive mean = FULL better (lower cost), so effect = control - full
        rec = stats.paired_t_test(c, f)
        rec["ci95_t"] = stats.t_ci(c, f)
        rec["ci95_bootstrap"] = stats.bootstrap_mean_ci(stats.paired_diff(c, f))
        contrasts.append({
            "id": cid, "control": control, "families": fams,
            "full_mean": stats.mean(f), "control_mean": stats.mean(c),
            "recomputed": rec,
        })

    # H11 within lineage: early (0-2) minus late (7-9), positive = later better
    early = vec(FULL92, (0, 1, 2))
    late = vec(FULL92, LAST)
    h11 = stats.paired_t_test(early, late)
    h11["ci95_t"] = stats.t_ci(early, late)
    contrasts.append({
        "id": "H11_within_lineage_improvement", "control": "FULL gens 0-2",
        "families": None,
        "full_mean": stats.mean(late), "control_mean": stats.mean(early),
        "recomputed": h11,
    })

    adj = stats.holm([c["recomputed"]["p_two_sided"] for c in contrasts])
    published = {t["id"]: t for t in st["tests"]}
    for c, p in zip(contrasts, adj):
        c["recomputed"]["p_holm"] = p
        pub = published[c["id"]]
        c["published"] = {
            "n": pub["n"], "mean_diff": pub["mean"], "sd_diff": pub["sd"],
            "p_two_sided": pub["p"], "p_holm": pub["p_holm"],
            "ci95": pub["ci95"], "decision": pub["decision"],
            "full_mean": pub.get("full_mean"), "control_mean": pub.get("control_mean"),
        }
        c["delta_mean"] = c["recomputed"]["mean_diff"] - pub["mean"]
        c["delta_p"] = c["recomputed"]["p_two_sided"] - pub["p"]
        c["delta_p_holm"] = c["recomputed"]["p_holm"] - pub["p_holm"]
        c["decision_matches"] = (
            stats.decide(c["recomputed"]["mean_diff"], c["recomputed"]["p_holm"],
                         st["sesoi"], 20, c["recomputed"]["sd_diff"])
            == pub["decision"]
        )

    # generation curves and slopes
    def curve(arm: str, fams=None) -> list[float]:
        out = []
        for g in range(10):
            vals = vec(arm, (g,), fams)
            out.append(stats.mean(vals))
        return out

    curves = {a: curve(a) for a in sorted(by_arm)}
    slopes = {}
    for a, c in curves.items():
        slopes[a] = {
            "curve": c,
            "slope_g0_to_g9": (c[-1] - c[0]) / 9.0,
            "late_minus_early": stats.mean(c[7:10]) - stats.mean(c[0:3]),
        }
    slope_tests = {}
    for control in ("FROZEN_DISCOVERY", "RESET_DISCOVERY",
                    "COMPUTE_MATCHED_NONRECURSIVE", "TASK_SPECIFIC_FIT"):
        full_early = vec(FULL92, (0, 1, 2))
        full_late = vec(FULL92, LAST)
        c_early = vec(control, (0, 1, 2))
        c_late = vec(control, LAST)
        fd = [e - l for e, l in zip(full_early, full_late)]
        cd = [e - l for e, l in zip(c_early, c_late)]
        rec = stats.paired_t_test(fd, cd)
        rec["ci95_t"] = stats.t_ci(fd, cd)
        slope_tests[control] = rec

    checks = [{
        "id": c["id"],
        "mean_matches": abs(c["delta_mean"]) <= TOL,
        "p_matches": abs(c["delta_p"]) <= P_TOL,
        "decision_matches": c["decision_matches"],
    } for c in contrasts]

    reliability = st["reliability"]
    # recompute reliability from raw
    def fid(arm: str) -> tuple[float, int]:
        rows = [r for s in seeds for g in by_arm[arm][s]["gens"] for r in g["heldout"]]
        return sum(r["false_id"] for r in rows) / len(rows), len(rows)
    fr, nfr = fid(FULL92)
    tr, ntr = fid("TASK_SPECIFIC_FIT")

    return {
        "record": "KSR-92",
        "source": "artifacts/ksr92 (vendored under evidence/ksr92)",
        "n_seeds": len(seeds),
        "prereg_sha256": load(K92 / "KSR92_FINAL_REPORT.json")["prereg_sha256"],
        "sesoi": st["sesoi"],
        "contrasts": contrasts,
        "generation_curves": curves,
        "generation_slopes": slopes,
        "slope_contrasts": slope_tests,
        "reliability": {
            "published": reliability,
            "recomputed_full_false_id_rate": fr,
            "recomputed_task_specific_false_id_rate": tr,
            "n_full_rows": nfr,
            "n_task_specific_rows": ntr,
            "recomputed_pass": fr <= 0.01 and fr <= tr,
        },
        "checks": checks,
        "all_mean_checks_pass": all(c["mean_matches"] for c in checks),
        "all_p_checks_pass": all(c["p_matches"] for c in checks),
        "all_decision_checks_pass": all(c["decision_matches"] for c in checks),
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    k83 = reanalyse_ksr83()
    k92 = reanalyse_ksr92()
    report = {
        "schema": "cain42.independent_review.reanalysis.v1",
        "status_line": "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED",
        "generated_utc": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "implementation": "tools/stats.py (stdlib only; no CAIN imports)",
        "method_note": (
            "Paired t tests with t-based 95% CIs, a deterministic bootstrap CI, an exact "
            "sign-flip p-value where n<=16, and Holm correction over the preregistered family. "
            "This is an independent re-analysis of published raw records, not a re-execution "
            "of the withheld engine."
        ),
        "ksr83": k83,
        "ksr92": k92,
        "result": {
            "ksr83_mean_ok": k83["all_mean_checks_pass"],
            "ksr83_p_ok": k83["all_p_checks_pass"],
            "ksr92_mean_ok": k92["all_mean_checks_pass"],
            "ksr92_p_ok": k92["all_p_checks_pass"],
            "ksr92_decisions_ok": k92["all_decision_checks_pass"],
        },
    }
    (OUT / "REANALYSIS_RESULTS.json").write_text(json.dumps(report, indent=1) + "\n")
    ok = all(report["result"].values())
    print(json.dumps(report["result"], indent=1))
    print("KSR-83 H1b:", next(c for c in k83["contrasts"] if c["id"] == "H1b_capability_vs_no_inheritance")["recomputed"]["mean_diff"])
    print("KSR-92 H8 second-order:", next(c for c in k92["contrasts"] if c["id"] == "H8_second_order_vs_frozen")["recomputed"])
    print("WROTE", OUT / "REANALYSIS_RESULTS.json")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
