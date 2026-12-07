#!/usr/bin/env python3
"""Build SCIENTIFIC_EVIDENCE_INDEX.json for the independent review package.

The index is the machine-readable chain of evidence.  It records, for every
published experiment:

  experiment id, upstream repository commit, preregistration hash,
  dataset / configuration / raw-record / result fingerprints, verifier path,
  OMEGA seal reference (operator-issued), external review status,
  and the claim ids that depend on it.

Hashes are computed from the files in this package.  They are not copied from
the vendor manifest, so a mismatch is detectable.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUS = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def merkle(hashes: list[str]) -> str:
    level = list(hashes)
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [hashlib.sha256((level[i] + level[i + 1]).encode()).hexdigest()
                 for i in range(0, len(level), 2)]
    return level[0]


def manifest_info(bundle: Path) -> dict:
    mf = bundle / "MANIFEST.sha256"
    lines = [ln for ln in mf.read_text().splitlines() if ln.strip()]
    entries = []
    for ln in lines:
        h, name = ln.split("  ", 1)
        entries.append({"path": name, "sha256": h, "bytes": (bundle / name).stat().st_size})
    listed = {e["path"] for e in entries}
    extra = sorted(str(p.relative_to(bundle)) for p in bundle.rglob("*")
                   if p.is_file() and str(p.relative_to(bundle)) not in listed
                   and "__pycache__" not in p.parts and p.suffix != ".pyc")
    root = merkle([e["sha256"] for e in entries])
    claimed = (bundle / "MERKLE_ROOT.txt").read_text().strip()
    return {
        "manifest_sha256": sha(mf),
        "n_files": len(entries),
        "merkle_root_recomputed": root,
        "merkle_root_claimed": claimed,
        "merkle_root_matches": root == claimed,
        "unlisted_files": extra,
        "all_hashes_match": all(sha(bundle / e["path"]) == e["sha256"] for e in entries),
    }


def seal_info(bundle: Path, name: str) -> dict:
    p = bundle / name
    if not p.exists():
        return {"present": False}
    d = json.loads(p.read_text())
    return {
        "present": True,
        "path": str(p.relative_to(ROOT)),
        "sha256": sha(p),
        "seal_label": d.get("seal_label"),
        "seal_number": d.get("seal_number"),
        "verdict": d.get("verdict"),
        "authorizes": d.get("authorizes") if "authorizes" in d
        else (d.get("verdict") == "ALLOWED"),
        "authorizes_basis": "record" if "authorizes" in d else "inferred_from_verdict",
        "blocked": d.get("blocked"),
        "stages": d.get("stages"),
        "bundle_merkle_root": d.get("bundle_merkle_root"),
        "issuer": "operator-controlled OMEGA seal service",
        "means": d.get("means") or "Integrity of the record at sealing time. Not external review, not scientific truth.",
        "limitation": "A seal proves that an operator-signed record existed at a point in time; it is not an independent scientific endorsement. A DENIED verdict is a signed denial, not an approval.",
    }


def git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                       text=True).strip()
    except Exception:
        return "UNAVAILABLE"


def main() -> int:
    upstream = ROOT.parent
    try:
        upstream_commit = subprocess.check_output(["git", "rev-parse", "HEAD"],
                                                  cwd=upstream, text=True).strip()
    except Exception:
        upstream_commit = "UNAVAILABLE"

    experiments = []

    # ---- KSR-83 ---------------------------------------------------------
    b = ROOT / "evidence" / "ksr83"
    experiments.append({
        "experiment_id": "KSR-83",
        "title": "Certified invention and the measured limits of recursive meta-improvement",
        "path": "evidence/ksr83",
        "upstream_path": "artifacts/ksr83",
        "upstream_git_commit": upstream_commit,
        "preregistration": {
            "path": "evidence/ksr83/KSR83_PREREGISTRATION.json",
            "sha256": sha(b / "KSR83_PREREGISTRATION.json"),
            "committed_in_prereg_sha256_txt": (b / "prereg_sha256.txt").read_text().strip(),
        },
        "dataset": {
            "path": "evidence/ksr83/KSR83_GENERATIONAL_RESULTS.json",
            "sha256": sha(b / "KSR83_GENERATIONAL_RESULTS.json"),
            "provenance": "seeded synthetic algebra; 16 seeds x 10 arms x 6 generations",
        },
        "configuration_fingerprint": sha(b / "KSR83_HYPOTHESES.json"),
        "raw_record": {
            "path": "evidence/ksr83/KSR83_STATISTICS.json",
            "sha256": sha(b / "KSR83_STATISTICS.json"),
        },
        "result_fingerprint": sha(b / "KSR83_FINAL_REPORT.json"),
        "verifier": {
            "path": "evidence/ksr83/verify_ksr83_offline.py",
            "sha256": sha(b / "verify_ksr83_offline.py"),
            "authored_by": "CAIN-42 team (record-level; no engine import)",
        },
        "manifest": manifest_info(b),
        "seal": seal_info(b, "KSR83_OMEGA_SEAL.json"),
        "engine_source": "WITHHELD (hashes listed in the preregistration)",
        "external_review": "NOT_OBTAINED",
        "independent_reproduction": "NOT_OBTAINED",
        "claims": ["C-02", "C-03", "C-04", "C-05", "C-06", "C-07"],
    })

    # ---- KSR-92 ---------------------------------------------------------
    b = ROOT / "evidence" / "ksr92"
    experiments.append({
        "experiment_id": "KSR-92",
        "title": "Shared mechanism discovery: reuse, transfer and second-order nulls",
        "path": "evidence/ksr92",
        "upstream_path": "artifacts/ksr92",
        "upstream_git_commit": upstream_commit,
        "preregistration": {
            "path": "evidence/ksr92/KSR92_PREREGISTRATION.json",
            "sha256": sha(b / "KSR92_PREREGISTRATION.json"),
            "committed_in_prereg_sha256_txt": (b / "prereg_sha256.txt").read_text().strip(),
        },
        "dataset": {
            "path": "evidence/ksr92/KSR92_RAW_RESULTS.json",
            "sha256": sha(b / "KSR92_RAW_RESULTS.json"),
            "provenance": "seeded finite-field task families; 20 seeds x 10 generations x 13 arms",
        },
        "configuration_fingerprint": sha(b / "KSR92_STATISTICS.json"),
        "raw_record": {
            "path": "evidence/ksr92/KSR92_RAW_RESULTS.json",
            "sha256": sha(b / "KSR92_RAW_RESULTS.json"),
        },
        "result_fingerprint": sha(b / "KSR92_FINAL_REPORT.json"),
        "verifier": {
            "path": "evidence/ksr92/verify_ksr92_offline.py",
            "sha256": sha(b / "verify_ksr92_offline.py"),
            "authored_by": "CAIN-42 team (record-level; no engine import)",
        },
        "manifest": manifest_info(b),
        "seal": seal_info(b, "KSR92_OMEGA_SEAL.json"),
        "engine_source": "WITHHELD (hashes listed in the preregistration)",
        "external_review": "NOT_OBTAINED",
        "independent_reproduction": "NOT_OBTAINED",
        "claims": ["C-08", "C-09", "C-10"],
    })

    # ---- rsi-evidence 2026-12-05 ---------------------------------------
    b = ROOT / "evidence" / "rsi-evidence-2026-12-05"
    manifest = json.loads((b / "MANIFEST.json").read_text())
    experiments.append({
        "experiment_id": "RSI-EVIDENCE-2026-12-05",
        "title": "Curated KSR-39..KSR-50 evidence package (positive and null results)",
        "path": "evidence/rsi-evidence-2026-12-05",
        "upstream_path": "rsi-evidence/2026-12-05",
        "upstream_git_commit": upstream_commit,
        "preregistration": {"note": "per-experiment preregistrations inside the package"},
        "dataset": {"path": "evidence/rsi-evidence-2026-12-05/MANIFEST.json",
                    "sha256": sha(b / "MANIFEST.json"),
                    "n_files": manifest.get("file_count")},
        "configuration_fingerprint": sha(b / "MANIFEST.json"),
        "raw_record": {"note": "artifacts/ and code/ subdirectories"},
        "result_fingerprint": sha(b / "README.md"),
        "verifier": {"path": None, "note": "no single record-level verifier; per-experiment artifacts"},
        "manifest": {"manifest_sha256": sha(b / "MANIFEST.json"),
                     "all_hashes_match": all(
                         sha(b / f["path"]) == f["sha256"] for f in manifest["files"]
                     )},
        "seal": {"present": False},
        "engine_source": "copied code at package generation time",
        "external_review": "NOT_OBTAINED",
        "independent_reproduction": "NOT_OBTAINED",
        "claims": ["C-11"],
    })

    # ---- KSR-22 ---------------------------------------------------------
    b = ROOT / "experiments" / "ksr22"
    if (b / "MANIFEST.sha256").exists():
        experiments.append({
            "experiment_id": "KSR-22",
            "title": "Does the improvement procedure itself improve? Independent multigenerational test",
            "path": "experiments/ksr22",
            "upstream_path": "experiments/ksr22",
            "upstream_git_commit": upstream_commit,
            "preregistration": {
                "path": "experiments/ksr22/PREREGISTRATION.json",
                "sha256": sha(b / "PREREGISTRATION.json"),
            },
            "dataset": {
                "path": "experiments/ksr22/RESULTS.json",
                "sha256": sha(b / "RESULTS.json"),
                "provenance": "30 seeds x 10 generations x 13 arms; constructed Z/64 permutation closure",
            },
            "configuration_fingerprint": sha(b / "ksr22.py"),
            "raw_record": {"path": "experiments/ksr22/RESULTS.json",
                           "sha256": sha(b / "RESULTS.json")},
            "result_fingerprint": sha(b / "KSR22_REPORT.md"),
            "verifier": {"path": "experiments/ksr22/verify_ksr22_offline.py",
                         "sha256": sha(b / "verify_ksr22_offline.py"),
                         "authored_by": "CAIN-42 team (offline; no engine import)"},
            "manifest": manifest_info(b),
            "seal": {"present": False, "note": "unsealed; no OMEGA seal is claimed"},
            "engine_source": "independent reimplementation; the KSR-21 engine is withheld",
            "external_review": "NOT_OBTAINED",
            "independent_reproduction": "NOT_OBTAINED",
            "result": "NEGATIVE on second-order improvement, failure memory and compounding; inheritance confirmed",
            "claims": ["C-22-1", "C-22-2"],
        })

    # ---- related evidence, not vendored --------------------------------
    related = [
        {"experiment_id": "E354", "path": "upstream: E354/",
         "note": "research package; engine source present upstream and intentionally not vendored here",
         "verifier": "E354/OFFLINE_VERIFIER.py (18/18 upstream)",
         "external_review": "NOT_OBTAINED", "independent_reproduction": "BLOCKED"},
        {"experiment_id": "KSR-90", "path": "upstream: artifacts/ksr90/",
         "note": "joint-factorisation failure; a negative result preserved",
         "external_review": "NOT_OBTAINED", "independent_reproduction": "NOT_OBTAINED"},
        {"experiment_id": "KSR-74", "path": "upstream: publications/KSR74-PROACTIVE-VALIDITY/",
         "note": "publication package with offline verifier and Merkle root; not vendored (size)",
         "external_review": "NOT_OBTAINED", "independent_reproduction": "NOT_OBTAINED"},
    ]

    index = {
        "schema": "cain42.independent_review.scientific_evidence_index.v1",
        "generated_utc": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status_line": STATUS,
        "package_commit": git_commit(),
        "upstream_git_commit": upstream_commit,
        "review_milestones": {
            "ready_for_independent_review": True,
            "independently_reviewed": False,
            "independently_replicated": False,
            "external_reviewers": [],
            "note": "Ready for review is an infrastructure state. It is not review, approval or replication.",
        },
        "experiments": experiments,
        "related_evidence_not_vendored": related,
        "chain_of_evidence": {
            "definition": "preregistration -> raw record -> analysis -> conclusion -> seal",
            "what_the_seal_proves": "operator-signed integrity at a point in time",
            "what_the_seal_does_not_prove": [
                "scientific truth", "independent review", "independent replication",
                "that the task was not generated by the same system",
            ],
        },
    }

    (ROOT / "SCIENTIFIC_EVIDENCE_INDEX.json").write_text(json.dumps(index, indent=1) + "\n")
    print("WROTE SCIENTIFIC_EVIDENCE_INDEX.json")
    for e in experiments:
        print(e["experiment_id"], e["manifest"].get("all_hashes_match"),
              e["manifest"].get("merkle_root_matches"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
