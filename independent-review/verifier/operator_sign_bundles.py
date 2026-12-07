#!/usr/bin/env python3
"""Operator-only: create review-time attested copies of the KSR bundles.

This does NOT modify the historical bundle.  It copies the published manifest
files into ``evidence/<id>-attested/`` and adds two envelope files:

  INDEX.json       canonical file list + record hashes + merkle root
  SIGNATURES.json  Ed25519 signature over the canonical payload

The signature key is operator-held.  A signature proves that the operator
attested this bundle at review time; it does NOT prove independence, scientific
truth, or that the experiment was run correctly.  The historical bundle and its
OMEGA seal remain unchanged.

Usage:
  python3 verifier/operator_sign_bundles.py \
      --key ../../private/signing-keys/active/evidence_ed25519.key \
      --key-id cain42/evidence/2026-12 \
      --bundle evidence/ksr83 --out evidence/ksr83-attested
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives import serialization

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DOMAIN = "cain42.evidence.bundle.v1"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def canonical_json(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True).encode()


def merkle(hashes: list[str]) -> str:
    level = list(hashes)
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [hashlib.sha256((level[i] + level[i + 1]).encode()).hexdigest()
                 for i in range(0, len(level), 2)]
    return level[0]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", type=Path, required=True)
    ap.add_argument("--key-id", required=True)
    ap.add_argument("--bundle", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    entries = []
    for line in (args.bundle / "MANIFEST.sha256").read_text().splitlines():
        if not line.strip():
            continue
        digest, name = line.split("  ", 1)
        entries.append((digest, name))

    if args.out.exists():
        shutil.rmtree(args.out)
    args.out.mkdir(parents=True)

    # Copy only the manifest-listed record files plus the control/seal files.
    # Presentation and verifier-protocol files are not part of the record.
    keep = {n for _, n in entries} | {"MANIFEST.sha256", "MERKLE_ROOT.txt"}
    keep |= {str(p.relative_to(args.bundle)) for p in args.bundle.glob("*OMEGA_SEAL.json")}
    for rel in sorted(keep):
        src = args.bundle / rel
        dst = args.out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    root = merkle([h for h, _ in entries])
    claimed = (args.out / "MERKLE_ROOT.txt").read_text().strip()
    if root != claimed:
        raise SystemExit(f"merkle mismatch: computed {root} claimed {claimed}")

    index = {
        "schema": "cain42.evidence.index.v1",
        "experiment_id": "KSR83" if "ksr83" in args.bundle.name else "KSR92",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "merkle_root": root,
        "manifest_sha256": sha256_file(args.out / "MANIFEST.sha256"),
        "files": [n for _, n in entries],
        "record_hashes": {n: h for h, n in entries},
        "attestation_scope": "review-time operator re-attestation; not independent review",
        "note": ("The historical bundle and its OMEGA seal are unchanged. This envelope "
                 "adds a detached operator signature a reviewer can check against the "
                 "pinned key. It does not make the operator independent."),
    }
    index_bytes = (json.dumps(index, indent=1) + "\n").encode()
    (args.out / "INDEX.json").write_bytes(index_bytes)

    private = serialization.load_pem_private_key(args.key.read_bytes(), password=None)
    payload = {
        "domain": DOMAIN,
        "experiment_id": index["experiment_id"],
        "merkle_root": root,
        "index_sha256": sha256_bytes(index_bytes),
    }
    signature = private.sign(canonical_json(payload))
    signatures = {
        "schema": "cain42.evidence.signatures.v1",
        "key_id": args.key_id,
        "algorithm": "Ed25519",
        "signed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "signature_b64": base64.b64encode(signature).decode(),
        "payload": payload,
        "attestation_scope": "review-time operator re-attestation; not independent review",
        "warning": ("Operator-held key. A valid signature proves publication integrity, "
                    "not scientific truth or independence."),
    }
    (args.out / "SIGNATURES.json").write_text(json.dumps(signatures, indent=1) + "\n")
    print(json.dumps({"out": str(args.out), "merkle_root": root,
                      "key_id": args.key_id,
                      "index_sha256": sha256_bytes(index_bytes)}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
