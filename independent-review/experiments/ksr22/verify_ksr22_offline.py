#!/usr/bin/env python3
"""Offline verifier for the KSR-22 evidence bundle.

No CAIN engine import. No network. Recomputes every paired contrast and the
published mean differences from the raw per-seed runs, and checks the manifest,
Merkle root and preregistration hash.

Exit 0 only if every check passes.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

HYP = {
    "H1_full_vs_frozen": ("FULL_RECURSIVE_META_IMPROVER", "FROZEN_KSR21", "heldout"),
    "H2_full_vs_frozen_meta": ("FULL_RECURSIVE_META_IMPROVER", "FROZEN_META_SELECTOR", "heldout"),
    "H3_full_vs_compute": ("FULL_RECURSIVE_META_IMPROVER", "COMPUTE_MATCHED_NONRECURSIVE", "heldout"),
    "H4_noinherit_vs_reset": ("NO_INHERITANCE", "RESET_EVERY_GENERATION", "heldout"),
    "H5_full_vs_no_memory": ("FULL_RECURSIVE_META_IMPROVER", "NO_FAILURE_MEMORY", "heldout"),
    "H6_late_vs_early": ("FULL_RECURSIVE_META_IMPROVER", None, "lateearly"),
    "H7_full_vs_random": ("FULL_RECURSIVE_META_IMPROVER", "RANDOM_IMPROVER", "heldout"),
}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def merkle(hashes):
    level = list(hashes)
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [sha((level[i] + level[i + 1]).encode()) for i in range(0, len(level), 2)]
    return level[0]


def mean(xs):
    return sum(xs) / len(xs)


def sd(xs):
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def t_cdf(t, df):
    """Student t CDF by Simpson integration of the density (independent code)."""
    if t == 0:
        return 0.5
    if t < 0:
        return 1.0 - t_cdf(-t, df)
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
    n = 2000
    a, b = 0.0, t
    h = (b - a) / n
    s = 0.0
    for i in range(n + 1):
        x = a + i * h
        w = 1 if i in (0, n) else (4 if i % 2 else 2)
        s += w * (1 + x * x / df) ** (-(df + 1) / 2)
    return 0.5 + c * s * h / 3


def p_two(t, df):
    return 2 * (1 - t_cdf(abs(t), df))


def tcrit(df, level=0.975):
    lo, hi = 0.0, 10.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if t_cdf(mid, df) < level:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def paired(a, b):
    d = [x - y for x, y in zip(a, b)]
    m, s = mean(d), sd(d)
    se = s / math.sqrt(len(d))
    t = m / se if se else 0.0
    tc = tcrit(len(d) - 1)
    return {"mean": m, "t": t, "p": p_two(t, len(d) - 1),
            "ci": [m - tc * se, m + tc * se]}


def arm_values(raw, arm, mode):
    rows = raw[arm]
    if mode == "heldout":
        return [r["heldout"] for r in rows]
    return [mean(r["curve"][-2:]) - mean(r["curve"][:2]) for r in rows]


def main() -> int:
    d = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    checks = []

    def add(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    mf = d / "MANIFEST.sha256"
    rootf = d / "MERKLE_ROOT.txt"
    if not mf.exists() or not rootf.exists():
        print("FAIL: missing MANIFEST.sha256 or MERKLE_ROOT.txt")
        return 1
    entries = []
    for line in mf.read_text().splitlines():
        if line.strip():
            h, n = line.split("  ", 1)
            entries.append((h, n))
    missing = [n for _, n in entries if not (d / n).exists()]
    bad = [(n, sha((d / n).read_bytes()), h) for h, n in entries
           if (d / n).exists() and sha((d / n).read_bytes()) != h]
    add("manifest_files_present", not missing, str(missing))
    add("manifest_hashes_match", not bad, str([b[0] for b in bad]))
    add("merkle_root_matches", merkle([h for h, _ in entries]) == rootf.read_text().strip(),
        merkle([h for h, _ in entries]))

    res = json.loads((d / "RESULTS.json").read_text())
    add("status_line", res["status_line"] ==
        "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED")
    prereg = d / "PREREGISTRATION.json"
    add("preregistration_hash",
        sha(prereg.read_bytes()) == res["provenance"]["preregistration_sha256"])
    add("no_external_review_claimed", "NOT OBTAINED" in res["provenance"]["external_review"])
    add("no_external_replication_claimed", res["provenance"]["external_replication"] == "NONE")

    raw = res["raw_runs"]
    for name, (a, b, mode) in HYP.items():
        if b is None:
            # one-sample: late-minus-early vs zero
            vals = arm_values(raw, a, mode)
            m, s = mean(vals), sd(vals)
            se = s / math.sqrt(len(vals))
            t = m / se if se else 0.0
            tc = tcrit(len(vals) - 1)
            got = {"mean": m, "t": t, "p": p_two(t, len(vals) - 1),
                   "ci": [m - tc * se, m + tc * se]}
        else:
            got = paired(arm_values(raw, a, mode), arm_values(raw, b, mode))
        pub = res["tests"][name]
        add(f"{name}:mean_diff", abs(got["mean"] - pub["mean_diff"]) < 1e-9,
            f"recomputed {got['mean']:.12f} published {pub['mean_diff']:.12f}")
        add(f"{name}:p", abs(got["p"] - pub["p_two_sided"]) < 1e-6,
            f"recomputed {got['p']:.3e} published {pub['p_two_sided']:.3e}")
        add(f"{name}:ci", all(abs(x - y) < 1e-6 for x, y in zip(got["ci"], pub["ci95_t"])),
            f"recomputed {got['ci']} published {pub['ci95_t']}")

    ok = all(c["ok"] for c in checks)
    print(json.dumps({"status": "PASS" if ok else "FAIL", "checks": checks}, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
