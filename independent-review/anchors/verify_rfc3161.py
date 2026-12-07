#!/usr/bin/env python3
"""Offline verifier for dual-TSA review-time RFC 3161 trusted timestamp anchors.

No CAIN engine import. No network access required at verification time.
Uses Python stdlib + OpenSSL (`openssl ts -verify`) against the host OS trusted
root CA store (no operator-supplied CA certificates required).

What this proves:
  1. Every file listed in anchors/rfc3161/ANCHOR_MANIFEST.json matches its
     committed SHA-256 digest on disk.
  2. Both independent RFC 3161 TimeStampResp tokens (DigiCert and Sectigo)
     verify cryptographically against the system root CA store over the exact
     SHA-256 digest of ANCHOR_MANIFEST.json.

What this does NOT prove:
  - These are REVIEW-TIME external anchors (2026-12-07), NOT retroactive
    pre-run timestamps of historical KSR-83/KSR-92 preregistrations.
  - A timestamp proves existence at the TSA-attested UTC time, not scientific
    truth, independent human review, or external replication.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TSA_DIR = HERE / "rfc3161"
MANIFEST = TSA_DIR / "ANCHOR_MANIFEST.json"
TOKENS = [
    ("digicert", TSA_DIR / "digicert.tsr"),
    ("sectigo", TSA_DIR / "sectigo.tsr"),
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def find_ca_bundle() -> str | None:
    defaults = ssl.get_default_verify_paths()
    candidates = [
        os.environ.get("SSL_CERT_FILE"),
        defaults.cafile,
        "/etc/ssl/certs/ca-certificates.crt",
        "/etc/pki/tls/certs/ca-bundle.crt",
        "/etc/ssl/cert.pem",
    ]
    for c in candidates:
        if c and Path(c).is_file():
            return c
    return None


def main() -> int:
    checks = []

    def add(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    add("manifest_exists", MANIFEST.is_file(), str(MANIFEST.relative_to(ROOT)))
    for label, tok in TOKENS:
        add(f"{label}_tsr_exists", tok.is_file(), str(tok.relative_to(ROOT)))

    if not all(c["ok"] for c in checks):
        print(json.dumps({"schema": "cain42.rfc3161.verify.v1", "ok": False, "checks": checks}, indent=1))
        return 1

    doc = json.loads(MANIFEST.read_text())
    files = doc.get("anchored_files", {})
    mismatched = []
    missing = []
    for rel, expected in files.items():
        fp = ROOT / rel
        if not fp.is_file():
            missing.append(rel)
            continue
        actual = sha256_file(fp)
        if actual != expected:
            mismatched.append({"path": rel, "expected": expected, "actual": actual})

    add("anchored_files_present", not missing, f"missing={missing}")
    add("anchored_files_hashes_match", not mismatched,
        f"verified={len(files) - len(missing) - len(mismatched)}/{len(files)}, mismatched={mismatched}")

    openssl = shutil.which("openssl")
    cafile = find_ca_bundle()
    add("openssl_available", bool(openssl), str(openssl))
    add("system_ca_bundle_found", bool(cafile), str(cafile))
    if not openssl or not cafile:
        print(json.dumps({"schema": "cain42.rfc3161.verify.v1", "ok": False, "checks": checks}, indent=1))
        return 2

    tsa_results = {}
    for label, tok in TOKENS:
        ver = subprocess.run(
            [openssl, "ts", "-verify",
             "-data", str(MANIFEST),
             "-in", str(tok),
             "-CAfile", cafile],
            capture_output=True, text=True, timeout=30,
        )
        ts_ok = ver.returncode == 0 and "Verification: OK" in (ver.stdout + ver.stderr)
        add(f"{label}_rfc3161_verify", ts_ok, "Verification: OK" if ts_ok else (ver.stdout + ver.stderr).strip())

        reply = subprocess.run(
            [openssl, "ts", "-reply", "-in", str(tok), "-text"],
            capture_output=True, text=True, timeout=30,
        )
        ts_time = None
        m = re.search(r"Time stamp:\s*(.+)", reply.stdout)
        if m:
            ts_time = m.group(1).strip()
        add(f"{label}_timestamp_extracted", bool(ts_time), f"tsa_time={ts_time}")
        tsa_results[label] = {
            "verified": ts_ok,
            "tsa_time_utc": ts_time,
            "tsr_sha256": sha256_file(tok),
        }

    ok = all(c["ok"] for c in checks)
    out = {
        "schema": "cain42.rfc3161.verify.v1",
        "ok": ok,
        "tsas": doc.get("tsas"),
        "scope": doc.get("scope"),
        "ca_bundle_used": cafile,
        "manifest_sha256": sha256_file(MANIFEST),
        "anchored_file_count": len(files),
        "tsa_results": tsa_results,
        "checks": checks,
        "notice": ("Review-time dual-TSA external RFC 3161 timestamp anchor verified against "
                   "the OS root CA store. Proves existence at the TSA-attested UTC time, "
                   "not pre-run timing, scientific truth, or independent human review."),
    }
    print(json.dumps(out, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
