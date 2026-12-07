#!/usr/bin/env python3
"""One-command independent audit runner.

Executes only code in this review package plus the vendored, zero-import record
verifiers.  It never imports the CAIN engine.

Profiles
--------
fast : verifier on vendored bundles + tamper suite + chain check.
full : fast + independent re-analysis + Phase 3 factorial + calibration.

Outputs: verifier/AUDIT_RESULTS.json and preserves child-process logs.
Exit code: 0 if no FAIL/BLOCKED; 3 if any PARTIAL; 1 if any FAIL; 2 if BLOCKED.
"""
from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "AUDIT_RESULTS.json"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(name: str, cmd: list[str], timeout: int = 600) -> dict:
    started = time.time()
    cp = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    return {
        "name": name,
        "command": " ".join(str(c) for c in cmd),
        "returncode": cp.returncode,
        "elapsed_ms": round((time.time() - started) * 1000),
        "stdout_tail": cp.stdout.strip().splitlines()[-12:],
        "stderr_tail": cp.stderr.strip().splitlines()[-8:],
    }


def verify_bundle(path: Path) -> dict:
    cp = subprocess.run([sys.executable, "-I", str(HERE / "cain_verify.py"), str(path),
                         "--keys", str(HERE / "pinned_keys.json"),
                         "--require-signature", "--require-seal", "--json"],
                        capture_output=True, text=True, timeout=300)
    try:
        doc = json.loads(cp.stdout)
    except Exception:
        return {"bundle": str(path.relative_to(ROOT)), "status": "BLOCKED",
                "returncode": cp.returncode, "error": (cp.stdout + cp.stderr)[-500:]}
    return {"bundle": str(path.relative_to(ROOT)), "status": doc.get("status"),
            "returncode": cp.returncode,
            "failed_checks": [c["check"] for c in doc.get("checks", []) if c.get("ok") is False],
            "merkle_scheme": (doc.get("info") or {}).get("merkle_scheme"),
            "omega_seal": (doc.get("info") or {}).get("omega_seal"),
            "omega_verdict": (doc.get("info") or {}).get("omega_verdict")}


def git_commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                              capture_output=True, text=True, timeout=20).stdout.strip() or None
    except Exception:
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", choices=("fast", "full"), default="fast")
    ap.add_argument("--seed", default="audit-fast")
    args = ap.parse_args()

    # Prefer the review-time attested copies (same manifest + INDEX/SIGNATURES).
    # Fall back to the pristine copies so the kit still runs on a bare clone.
    bundles = []
    for name in ("ksr83", "ksr92"):
        attested = ROOT / "evidence" / f"{name}-attested"
        bundles.append(attested if attested.exists() else ROOT / "evidence" / name)
    bundle_results = [verify_bundle(b) for b in bundles if b.exists()]

    runs = [
        run("tamper_suite", [sys.executable, str(HERE / "tamper_suite.py")]),
        run("chain_verification", [sys.executable, str(ROOT / "verification" / "verify_chain.py")]),
    ]
    if args.profile == "full":
        runs += [
            run("independent_reanalysis", [sys.executable, str(ROOT / "analysis" / "reanalyse_ksr.py")]),
            run("phase3_factorial", [sys.executable, str(ROOT / "analysis" / "phase3_factorial.py")]),
            run("evaluator_calibration", [sys.executable, str(ROOT / "benchmarks" / "evaluator_calibration" / "simulate.py")]),
        ]

    statuses = [b["status"] for b in bundle_results]
    if any(r["returncode"] != 0 for r in runs):
        statuses.append("FAIL")
    if "FAIL" in statuses:
        overall = "FAIL"
    elif "BLOCKED" in statuses:
        overall = "BLOCKED"
    elif "PARTIAL" in statuses:
        overall = "PARTIAL"
    else:
        overall = "PASS"

    try:
        import cryptography
        crypto_version = cryptography.__version__
    except Exception:
        crypto_version = None

    report = {
        "schema": "cain42.independent_review.audit_results.v1",
        "generated_at": now(),
        "seed": args.seed,
        "profile": args.profile,
        "overall": overall,
        "status_line": "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED",
        "review_milestones": {
            "ready_for_independent_review": True,
            "independently_reviewed": False,
            "independently_replicated": False,
            "external_reviewers": 0,
        },
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "cryptography": crypto_version,
        },
        "repository": {"git_commit": git_commit()},
        "bundles": bundle_results,
        "runs": runs,
        "interpretation": (
            "PASS here means the review package's own integrity, signature and seal checks "
            "executed. A DENIED seal is reported PARTIAL: integrity is present, but the "
            "record is not authorising. This is a disclosure, not a hidden pass. No external "
            "reviewer or replication is claimed; the signature key is operator-held."
        ),
    }
    OUT.write_text(json.dumps(report, indent=1))
    print(json.dumps({"overall": overall, "bundles": bundle_results,
                      "run_returncodes": {r["name"]: r["returncode"] for r in runs}}, indent=1))
    return {"PASS": 0, "PARTIAL": 3, "FAIL": 1, "BLOCKED": 2}.get(overall, 1)


if __name__ == "__main__":
    sys.exit(main())
