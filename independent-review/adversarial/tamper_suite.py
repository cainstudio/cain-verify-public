#!/usr/bin/env python3
"""Adversarial tests against the published records and against this package.

The suite answers a narrow question: what does the record-level verification
actually protect against, and what does it not protect against?

Tests (all on temporary copies; the vendored evidence is never modified):
  T1 baseline verifier passes
  T2 one byte changed in a listed file (manifest catches it)
  T3 a listed file deleted (manifest catches it)
  T4 a manifest hash rewritten (Merkle root catches it)
  T5 the Merkle root rewritten (self-consistency check catches it)
  T6 a fully self-consistent forgery (raw + published stats + manifest + root)
     -> if the verifier accepts this, it is a documented limitation, not a bug:
        a record-level verifier cannot establish that a self-consistent record
        is true.  Independent execution, external timestamps and independent
        task generation are required.
  T7 claim-inflation gate: the package must not claim external review.

Output: adversarial/TAMPER_TEST_RESULTS.json
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "evidence" / "ksr83"
OUT = ROOT / "adversarial" / "TAMPER_TEST_RESULTS.json"
sys.path.insert(0, str(ROOT))
from tools import stats  # noqa: E402


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def merkle(hashes: list[str]) -> str:
    level = list(hashes)
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [hashlib.sha256((level[i] + level[i + 1]).encode()).hexdigest()
                 for i in range(0, len(level), 2)]
    return level[0]


def rebuild_manifest(bundle: Path) -> None:
    names = sorted(str(p.relative_to(bundle)) for p in bundle.rglob("*")
                   if p.is_file() and p.name not in {"MANIFEST.sha256", "MERKLE_ROOT.txt"})
    lines = [f"{sha(bundle / n)}  {n}" for n in names]
    (bundle / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")
    (bundle / "MERKLE_ROOT.txt").write_text(merkle([ln.split("  ")[0] for ln in lines]) + "\n")


def run(bundle: Path) -> tuple[int, str]:
    cp = subprocess.run([sys.executable, "-I", "verify_ksr83_offline.py", "."],
                        cwd=bundle, capture_output=True, text=True, timeout=300)
    return cp.returncode, (cp.stdout + cp.stderr)


def fresh() -> tuple[Path, Path]:
    tmp = Path(tempfile.mkdtemp(prefix="cain-tamper-"))
    dst = tmp / "ksr83"
    shutil.copytree(SRC, dst)
    return tmp, dst


def main() -> int:
    results = []

    def record(tid, name, expected, observed, detail=""):
        results.append({"id": tid, "name": name, "expected": expected,
                        "observed": observed, "pass": expected == observed,
                        "detail": detail})

    # T1
    tmp, b = fresh()
    try:
        rc, out = run(b)
        record("T1", "clean bundle", "ACCEPT", "ACCEPT" if rc == 0 else "REJECT", out.strip().splitlines()[-1])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # T2 byte flip
    tmp, b = fresh()
    try:
        p = b / "KSR83_STATISTICS.json"
        p.write_bytes(p.read_bytes() + b" ")
        rc, out = run(b)
        record("T2", "one byte appended to a listed file", "REJECT",
               "ACCEPT" if rc == 0 else "REJECT", out.strip().splitlines()[-1])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # T3 delete
    tmp, b = fresh()
    try:
        (b / "KSR83_FAILURES_AND_NULLS.md").unlink()
        rc, out = run(b)
        record("T3", "delete a listed failure-record file", "REJECT",
               "ACCEPT" if rc == 0 else "REJECT", out.strip().splitlines()[-1])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # T4 manifest hash rewrite
    tmp, b = fresh()
    try:
        mf = b / "MANIFEST.sha256"
        lines = mf.read_text().splitlines()
        lines = [("0" * 64 + "  KSR83_STATISTICS.json") if ln.endswith("KSR83_STATISTICS.json") else ln
                 for ln in lines]
        mf.write_text("\n".join(lines) + "\n")
        rc, out = run(b)
        record("T4", "rewrite one manifest hash", "REJECT",
               "ACCEPT" if rc == 0 else "REJECT", out.strip().splitlines()[-1])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # T5 merkle rewrite
    tmp, b = fresh()
    try:
        (b / "MERKLE_ROOT.txt").write_text("0" * 64 + "\n")
        rc, out = run(b)
        record("T5", "rewrite the Merkle root", "REJECT",
               "ACCEPT" if rc == 0 else "REJECT", out.strip().splitlines()[-1])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # T6 fully self-consistent forgery.  Inflate H1b: FULL late_success = 0.90,
    # NO_INHERITANCE late_success = 0.10, then make every published field and
    # every hash consistent with the forged raw values.  This edits the actual
    # confirm.jsonl that the verifier recomputes from, not just the summary.
    tmp, b = fresh()
    try:
        raw_path = b / "confirm/confirm.jsonl"
        rows = [json.loads(ln) for ln in raw_path.read_text().splitlines() if ln.strip()]
        for i, r in enumerate(rows):
            if r["arm"] == "FULL_RECURSIVE_META":
                r["train_curve"] = [0.10] * 4 + [0.90 + 0.001 * i, 0.90 + 0.001 * i]
            elif r["arm"] == "NO_INHERITANCE":
                r["train_curve"] = [0.10 + 0.0005 * i] * 6
        raw_path.write_text("\n".join(json.dumps(r) for r in rows) + "\n")

        sp = b / "KSR83_STATISTICS.json"
        d = json.loads(sp.read_text())
        by = {}
        for r in rows:
            tr = r["train_curve"]
            tf = r["transfer_curve"]
            by.setdefault(r["arm"], {})[r["seed"]] = {
                "late_success": sum(tr[-2:]) / 2,
                "early_success": sum(tr[:2]) / 2,
                "late_minus_early": sum(tr[-2:]) / 2 - sum(tr[:2]) / 2,
                "transfer_far": sum(tf["S3"]) / len(tf["S3"]),
            }
        seeds = sorted(prereg_seeds := [r["seed"] for r in rows if r["arm"] == "FULL_RECURSIVE_META"])
        for arm, recs in by.items():
            late = [recs[s]["late_success"] for s in seeds]
            early = [recs[s]["early_success"] for s in seeds]
            far = [recs[s]["transfer_far"] for s in seeds]
            d["arms"][arm]["raw"]["late_success"] = late
            d["arms"][arm]["raw"]["early_success"] = early
            d["arms"][arm]["raw"]["transfer_far"] = far
            d["arms"][arm]["means"]["late_success"] = stats.mean(late)
            d["arms"][arm]["means"]["early_success"] = stats.mean(early)
            d["arms"][arm]["means"]["transfer_far"] = stats.mean(far)

        prim = []
        for t in d["primary"]:
            if t["metric"] == "late_minus_early":
                a = [by[t["a"]][s]["late_success"] - by[t["a"]][s]["early_success"] for s in seeds]
                if t["b"] is None:
                    rec = stats.one_sample_t_test(a)
                else:
                    bb = [by[t["b"]][s]["late_success"] - by[t["b"]][s]["early_success"] for s in seeds]
                    rec = stats.paired_t_test(a, bb)
                    rec["ci95_t"] = stats.t_ci(a, bb)
            else:
                a = [by[t["a"]][s][t["metric"]] for s in seeds]
                bb = [by[t["b"]][s][t["metric"]] for s in seeds]
                rec = stats.paired_t_test(a, bb)
                rec["ci95_t"] = stats.t_ci(a, bb)
            t.update({"diff": rec["mean_diff"], "sd": rec["sd_diff"], "t": rec["t"],
                      "p": rec["p_two_sided"], "ci": rec["ci95_t"]})
            if t.get("role") == "preregistered_primary":
                prim.append(t)
        holm = stats.holm([t["p"] for t in prim])
        for t, p in zip(prim, holm):
            t["p_holm"] = p
            t["pass"] = bool(t["diff"] >= d["sesoi"] and p < d["alpha"])
        # keep the report's derived verdict consistent with the forged tests
        rp = b / "KSR83_FINAL_REPORT.json"
        rep = json.loads(rp.read_text())
        h2a = next(c for c in d["primary"] if c["name"].startswith("H2a"))
        h2b = next(c for c in d["primary"] if c["name"].startswith("H2b"))
        rep["verdicts"]["3_failure_directed_invention"]["verdict"] = (
            "PASS" if (h2a.get("pass") and h2b.get("pass")) else "PARTIAL")
        rp.write_text(json.dumps(rep, indent=1) + "\n")
        sp.write_text(json.dumps(d, indent=1) + "\n")
        rebuild_manifest(b)
        rc, out = run(b)
        observed = "ACCEPT" if rc == 0 else "REJECT"
        fails = " | ".join(ln for ln in out.splitlines() if ln.startswith("FAIL"))
        record("T6", "fully self-consistent forgery (raw+stats+manifest+root)", "REJECT",
               observed, fails or out.strip().splitlines()[-1])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # T7 claim gate
    idx = json.loads((ROOT / "SCIENTIFIC_EVIDENCE_INDEX.json").read_text())
    no_fake = (idx["review_milestones"]["independently_reviewed"] is False
               and idx["review_milestones"]["independently_replicated"] is False
               and idx["review_milestones"]["external_reviewers"] == [])
    record("T7", "no external review / replication is claimed", "ACCEPT",
           "ACCEPT" if no_fake else "REJECT",
           json.dumps(idx["review_milestones"]))

    summary = {
        "tests": len(results),
        "passed": sum(1 for r in results if r["pass"]),
        "tamper_detected": sum(1 for r in results if r["id"] in {"T2", "T3", "T4", "T5"}
                               and r["observed"] == "REJECT"),
        "self_consistent_forgery_accepted": next(r for r in results if r["id"] == "T6")["observed"] == "ACCEPT",
        "claim_gate_passes": next(r for r in results if r["id"] == "T7")["pass"],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "schema": "cain42.independent_review.tamper_tests.v1",
        "status_line": "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED",
        "scope": "KSR-83 record-level verifier (same structure as KSR-92)",
        "results": results,
        "summary": summary,
        "interpretation": (
            "T2-T5 show the manifest/root chain catches accidental or partial tampering. "
            "T6 shows the fundamental limit: a party that controls the entire record can "
            "forge a self-consistent bundle that the record-level verifier accepts. "
            "Record integrity is not scientific truth and is not independent replication."
        ),
    }, indent=1) + "\n")
    print(json.dumps(summary, indent=1))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
