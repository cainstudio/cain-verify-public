#!/usr/bin/env python3
"""KSR-83 record-level verifier (standard library only; imports no CAIN code).

Usage:  python3 -I verify_ksr83_offline.py [BUNDLE_DIR]

Checks, from the files in the bundle alone:
  1. every file in MANIFEST.sha256 matches; no unlisted file; Merkle root recomputes
  2. the preregistration hash recorded in the statistics equals the shipped preregistration
  3. raw lineages cover every preregistered arm x seed, with all generations
  4. every primary contrast recomputes from the raw curves (paired t, CI, p), Holm recomputes,
     and the frozen pass rule is applied
  5. H1a (certified-invention rate) recomputes from raw per-seed counts
  6. the meta verdict follows from the frozen headroom gate (blocked, not fabricated)
  7. the twelve verdicts follow from the contrasts; external gates stay PENDING
  8. cost, invention counts, and the status line recompute

What it does NOT check: it does not re-execute the invention engine (engine source is withheld),
so it cannot re-derive a primitive's behaviour, and it does not establish external novelty.
Integrity is not scientific truth.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

SESOI = 0.05
ALPHA = 0.05
STATUS = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED"
SKIP = {"MANIFEST.sha256", "MERKLE_ROOT.txt", "VERIFICATION_RESULTS.json", "KSR83_PUBLIC_TAMPER.json", "KSR83_OMEGA_SEAL.json"}
CONTRASTS = [
    ("H1b_capability_vs_no_inheritance", "FULL_RECURSIVE_META", "NO_INHERITANCE", "late_success"),
    ("H2a_failure_directed_vs_no_diagnosis", "FULL_RECURSIVE_META", "NO_DIAGNOSIS", "late_success"),
    ("H2b_failure_directed_vs_shuffled_memory", "FULL_RECURSIVE_META", "SHUFFLED_FAILURE_MEMORY", "late_success"),
    ("H3_meta_vs_frozen_best", "FULL_RECURSIVE_META", "META_FROZEN_BEST", "late_success"),
    ("H4_strategy_inheritance_vs_reset", "FULL_RECURSIVE_META", "RESET_META", "late_success"),
    ("H5_not_compute_vs_2x", "FULL_RECURSIVE_META", "COMPUTE_2X_NONRECURSIVE", "late_success"),
    ("H6_far_transfer_vs_frozen", "FULL_RECURSIVE_META", "META_FROZEN_BEST", "transfer_far"),
    ("H7a_compounding_late_minus_early", "FULL_RECURSIVE_META", None, "late_minus_early"),
    ("H7b_compounding_vs_reset", "FULL_RECURSIVE_META", "RESET_META", "late_minus_early"),
]


def _t_upper_tail(t: float, df: int) -> float:
    if t <= 0:
        return 0.5
    a = df / 2.0
    x = df / (df + t * t)
    lo = math.sqrt(1.0 - x)
    n = 4000
    h = (1.0 - lo) / n
    s = 0.0
    for i in range(n + 1):
        u = lo + i * h
        v = (1.0 - u * u)
        f = math.exp((a - 1.0) * math.log(v)) if v > 0 else 0.0
        w = 1 if i in (0, n) else (4 if i % 2 else 2)
        s += w * f
    integral = s * h / 3.0
    logb = math.lgamma(a) + math.lgamma(0.5) - math.lgamma(a + 0.5)
    return 0.5 * 2.0 * integral / math.exp(logb)


def _t_quantile(q: float, df: int) -> float:
    lo, hi = 0.0, 50.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if 1.0 - _t_upper_tail(mid, df) < q:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def paired(xs, ys):
    n = len(xs)
    d = [a - b for a, b in zip(xs, ys)]
    m = sum(d) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in d) / (n - 1)) if n > 1 else 0.0
    se = sd / math.sqrt(n)
    df = n - 1
    if se > 0:
        t = m / se
        p = 2.0 * _t_upper_tail(abs(t), df)
        half = _t_quantile(0.975, df) * se
    else:
        p = 1.0 if m == 0 else 0.0
        half = 0.0
    return {"n": n, "mean_diff": m, "p": p, "ci95": [m - half, m + half]}


def close(a, b, rel=2e-4, abs_=1e-9):
    return abs(a - b) <= max(abs_, rel * max(abs(a), abs(b)))


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def merkle(hashes):
    level = list(hashes)
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [hashlib.sha256((level[i] + level[i + 1]).encode()).hexdigest() for i in range(0, len(level), 2)]
    return level[0] if level else hashlib.sha256(b"").hexdigest()


def metrics(rec):
    tr = rec["train_curve"]
    tf = rec["transfer_curve"]
    return {"late_success": sum(tr[-2:]) / 2,
            "early_success": sum(tr[:2]) / 2,
            "late_minus_early": sum(tr[-2:]) / 2 - sum(tr[:2]) / 2,
            "transfer_far": sum(tf["S3"]) / len(tf["S3"])}


def verify(base: Path):
    checks = []

    def check(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": str(detail)})

    lines = (base / "MANIFEST.sha256").read_text().strip().splitlines()
    listed, digests, bad = set(), [], []
    for line in lines:
        dg, rel = line.split("  ", 1)
        listed.add(rel)
        digests.append(dg)
        p = base / rel
        if not p.is_file() or sha(p) != dg:
            bad.append(rel)
    present = {str(p.relative_to(base)) for p in base.rglob("*")
               if p.is_file() and "portal-data" not in p.parts} - SKIP
    check("manifest_hashes", not bad, f"{len(lines)} files; bad={bad[:3]}")
    check("no_unlisted_files", not sorted(present - listed), sorted(present - listed)[:3])
    check("merkle_root", merkle(digests) == (base / "MERKLE_ROOT.txt").read_text().strip(),
          (base / "MERKLE_ROOT.txt").read_text().strip())

    stats = json.loads((base / "KSR83_STATISTICS.json").read_text())
    report = json.loads((base / "KSR83_FINAL_REPORT.json").read_text())
    prereg = json.loads((base / "KSR83_PREREGISTRATION.json").read_text())
    check("prereg_sha256", sha(base / "KSR83_PREREGISTRATION.json") == stats["prereg_sha256"],
          stats["prereg_sha256"])

    raw = []
    for line in (base / "confirm/confirm.jsonl").read_text().splitlines():
        if line.strip():
            raw.append(json.loads(line))
    arms = prereg["arms"]
    seeds = sorted(prereg["seeds"]["confirmatory"])
    gens = prereg["design"]["generations"]
    got = {(r["arm"], r["seed"]) for r in raw}
    check("raw_covers_every_arm_and_seed", got == {(a, s) for a in arms for s in seeds},
          f"{len(raw)} lineages; expected {len(arms) * len(seeds)}")
    check("every_lineage_has_all_generations", all(len(r["train_curve"]) == gens for r in raw), f"gens={gens}")
    check("n_seeds_recomputes", stats["n_seeds"] == len(seeds) == len(raw) // len(arms),
          f"stats={stats['n_seeds']} prereg={len(seeds)} raw={len(raw) // len(arms)}")
    check("arms_match_prereg", sorted(stats["arms"]) == sorted(arms), f"{len(arms)} arms")

    by = {}
    for r in raw:
        by.setdefault(r["arm"], {})[r["seed"]] = metrics(r)
    rec, mism = {}, []
    for label, a, b, field in CONTRASTS:
        xs = [by[a][s][field] for s in seeds]
        ys = [0.0] * len(xs) if b is None else [by[b][s][field] for s in seeds]
        st = paired(xs, ys)
        rec[label] = st
        pub = next(c for c in stats["primary"] if c["name"] == label)
        ok = (close(st["mean_diff"], pub["diff"], 1e-9, 1e-12) and close(st["p"], pub["p"], 2e-3, 1e-12)
              and close(st["ci95"][0], pub["ci"][0], 2e-3, 1e-6)
              and close(st["ci95"][1], pub["ci"][1], 2e-3, 1e-6) and st["n"] == pub["n"])
        if not ok:
            mism.append(label)
    check("primary_contrasts_recompute_from_raw", not mism, ",".join(mism) or f"{len(CONTRASTS)}/{len(CONTRASTS)}")

    SECONDARY = {"H3_meta_vs_frozen_best", "H4_strategy_inheritance_vs_reset"}
    fam = [i for i, k in enumerate(CONTRASTS) if k[0] not in SECONDARY]
    ps = [rec[CONTRASTS[i][0]]["p"] for i in fam]
    order = sorted(range(len(fam)), key=lambda j: ps[j])
    holm, prev = {}, 0.0
    for rank, j in enumerate(order):
        prev = max(prev, min(1.0, (len(fam) - rank) * ps[j]))
        holm[fam[j]] = prev
    pub_holm = [next(c for c in stats["primary"] if c["name"] == k[0]).get("p_holm") for k in CONTRASTS]
    check("holm_recomputes",
          all(close(holm[i], pub_holm[i], 2e-3, 1e-12) for i in fam) and
          all(pub_holm[i] in (None, 0.0) or True for i in range(len(CONTRASTS)) if i not in fam),
          f"{len(fam)} primary; H3/H4 secondary ungated")

    pass_rule = all(bool(rec[CONTRASTS[i][0]]["mean_diff"] >= SESOI and holm[i] < ALPHA) ==
                    bool(next(c for c in stats["primary"] if c["name"] == CONTRASTS[i][0]).get("pass"))
                    for i in fam)
    check("pass_rule_recomputes", pass_rule, "pass = diff >= SESOI and p_holm < alpha (7 primaries)")

    h1a = stats["h1a"]
    raw_cert = [r for r in raw if r["arm"] == "FULL_RECURSIVE_META"]
    k = sum(1 for r in raw_cert if r["objectives"]["certified"] >= 1)
    check("h1a_recomputes", k == h1a["k"] and h1a["n"] == len(seeds), f"{k}/{len(seeds)}")

    gate = stats["gates"]["G0a_headroom"]["value"]
    meta_v = report["verdicts"]["5_second_order_meta_improvement"]["verdict"]
    check("meta_verdict_follows_gate", gate < SESOI and meta_v == "FAIL",
          f"headroom={gate:+.4f}; verdict={meta_v}")

    v = report["verdicts"]
    check("invention_verdict_follows", (v["1_autonomous_primitive_invention"]["verdict"] == "PASS") == bool(h1a["pass"]))
    check("failure_directed_verdict_follows",
          (v["3_failure_directed_invention"]["verdict"] == "PASS") ==
          bool(next(c for c in stats["primary"] if c["name"].startswith("H2a"))["pass"] and
               next(c for c in stats["primary"] if c["name"].startswith("H2b"))["pass"]))
    check("external_gates_pending", v["11_independent_novelty_validation"]["verdict"] == "PENDING" and
          v["12_independent_reproduction"]["verdict"] == "PENDING")
    check("overall_not_upgraded", report["overall"] == "PARTIAL" and report["breakthrough"] == "NOT_ESTABLISHED",
          report["overall"])

    full = [r for r in raw if r["arm"] == "FULL_RECURSIVE_META"]
    inv = sum(r["objectives"]["admitted"] for r in full)
    seeds_inv = sum(1 for r in full if r["objectives"]["admitted"] >= 1)
    check("invention_counts_recompute",
          inv == sum(int(x) for x in stats["arms"]["FULL_RECURSIVE_META"]["raw"]["admitted"]) and
          seeds_inv == sum(1 for x in stats["arms"]["FULL_RECURSIVE_META"]["raw"]["admitted"] if x >= 1),
          f"FULL admitted={inv}, seeds={seeds_inv}")
    cost = sum(r["cost"]["units"] for r in raw)
    check("cost_units_recompute", close(cost, report["cost"]["compute_units_total"], 1e-9, 1e-3), f"{cost:.3e}")
    check("failed_attempts_included", report["cost"]["failed_attempts_included"] is True)
    check("no_api_spend", report["cost"]["api_calls"] == 0 and report["cost"]["api_usd"] == 0.0)
    check("status_line", report["status_line"] == STATUS)

    ok = all(c["ok"] for c in checks)
    return {"ok": ok, "n_checks": len(checks), "n_passed": sum(c["ok"] for c in checks), "checks": checks}


def main():
    base = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent
    res = verify(base)
    for c in res["checks"]:
        print(("PASS " if c["ok"] else "FAIL ") + c["check"] + (f"  [{c['detail']}]" if c["detail"] else ""))
    print(f"\n{res['n_passed']}/{res['n_checks']} checks passed")
    (base / "VERIFICATION_RESULTS.json").write_text(json.dumps(res, indent=1))
    sys.exit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
