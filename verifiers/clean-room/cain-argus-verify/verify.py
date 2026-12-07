#!/usr/bin/env python3
"""cain-argus-verify — CLEAN-ROOM independent verifier for CAIN ARGUS assurance artifacts.

ZERO CAIN IMPORTS. This tool reimplements canonical hashing + Ed25519 verification from the published spec
(sorted-keys, no-whitespace, ASCII JSON; domain-separated sha256) and recomputes the ARGUS certificate/assurance
verdict from the artifact body alone. It never trusts CAIN's own `verified` flag.

Usage:
  python verify.py certificate <file.json> [--pinned-pub <b64>] [--now <epoch>] [--independent-roots N]
  python verify.py assurance   <file.json> [--pinned-pub <b64>]
  python verify.py bundle      <dir> [--pinned-pub <b64>] [--now <epoch>]

Exit code 0 iff every artifact verifies.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric import ed25519

D_ASSURANCE = "CAIN42/ARGUS-ASSURANCE-OBJECT/v1"
D_CERT = "CAIN42/ARGUS-ASSURANCE-CERTIFICATE/v1"
UNRESTRICTED_STATES = ("VERIFIED", "MONITORED", "RECERTIFIED")
INSUFFICIENT_EVIDENCE = ("CORRELATED", "INSUFFICIENT", "UNKNOWN")


def _canon(o: Any) -> bytes:
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def _digest(domain: str, fields: Mapping[str, Any]) -> str:
    return hashlib.sha256(_canon({"domain": domain, **dict(fields)})).hexdigest()


def _verify_sig(pub: str, sig: str, domain: str, fields: Mapping[str, Any]) -> bool:
    try:
        ed25519.Ed25519PublicKey.from_public_bytes(base64.b64decode(pub)).verify(
            base64.b64decode(sig), _digest(domain, fields).encode())
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


def _independent_roots(evidence: List[Mapping[str, Any]]) -> int:
    return len({str(e.get("root") or e.get("source") or "") for e in evidence} - {""})


def verify_certificate(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0,
                       required_independent_roots: int = 2) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return {"verified": False, "problems": ["CERT_BODY_MISSING"]}
    body = dict(body)
    if rec.get("digest") != _digest(D_CERT, body):
        problems.append("CERT_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("CERT_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not isinstance(rec.get("signature"), str) or \
            not _verify_sig(pub, rec["signature"], D_CERT, body):
        problems.append("CERT_SIGNATURE_INVALID")
    if body.get("assurance_state") not in UNRESTRICTED_STATES:
        problems.append(f"CERT_STATE_NOT_UNRESTRICTED:{body.get('assurance_state')}")
    if str(body.get("revocation_state", "ACTIVE")).upper() in ("REVOKED", "REVOKE"):
        problems.append("REVOKED_CANNOT_BE_CERTIFIED")
    if float(body.get("behavioral_deviation") or 0.0) > float(body.get("anomaly_threshold") or 1.0):
        problems.append("DRIFTED_CANNOT_BE_CERTIFIED")
    if str(body.get("evidence_independence", "")).upper() in INSUFFICIENT_EVIDENCE:
        problems.append("INSUFFICIENT_EVIDENCE_CANNOT_BE_CERTIFIED")
    if _independent_roots(list(body.get("evidence") or [])) < required_independent_roots:
        problems.append("CERT_REQUIRES_INDEPENDENT_EVIDENCE")
    expires = float(body.get("expires_at") or 0.0)
    if now and expires and now >= expires:
        problems.append("CERT_EXPIRED")
    if not body.get("lease_digest"):
        problems.append("CERT_UNBOUND_LEASE")
    if not body.get("assurance_digest"):
        problems.append("CERT_UNBOUND_ASSURANCE")
    return {"verified": not problems, "problems": problems, "trusts_cain_verified_flag": False,
            "grants_authority": False}


def verify_assurance(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return {"verified": False, "problems": ["ASSURANCE_BODY_MISSING"]}
    body = dict(body)
    if rec.get("digest") != _digest(D_ASSURANCE, body):
        problems.append("ASSURANCE_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("ASSURANCE_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not isinstance(rec.get("signature"), str) or \
            not _verify_sig(pub, rec["signature"], D_ASSURANCE, body):
        problems.append("ASSURANCE_SIGNATURE_INVALID")
    if body.get("assurance_state") == "VERIFIED":
        if str(body.get("revocation_state", "ACTIVE")).upper() in ("REVOKED", "REVOKE"):
            problems.append("REVOKED_CANNOT_BE_VERIFIED")
        if float(body.get("behavioral_deviation") or 0.0) > float(body.get("anomaly_threshold") or 1.0):
            problems.append("DRIFTED_CANNOT_BE_VERIFIED")
        if str(body.get("evidence_independence", "")).upper() in INSUFFICIENT_EVIDENCE:
            problems.append("INSUFFICIENT_EVIDENCE_CANNOT_BE_VERIFIED")
    return {"verified": not problems, "problems": problems, "trusts_cain_verified_flag": False,
            "grants_authority": False}


def _load(path: Path) -> Mapping[str, Any]:
    return json.loads(path.read_text())


_KINDS_WITHOUT_SIGNER_KEY = ()  # modes that check no signature, or take --trust


def _signer_trust(out: Mapping[str, Any], args: Any) -> Dict[str, Any]:
    """On the word of no one -- including the artifact. A signature that checks out against the key the artifact
    itself carries proves only that whoever made the artifact signed it. Unless the reader supplies the signer's key
    (--pinned-pub), the result is NOT verified; --allow-unpinned accepts the carried key and says so in the output.
    (Until 2026-10-13 a self-signed artifact made with any key at all verified and exited 0 when no key was pinned.)"""
    out = dict(out)
    if getattr(args, "kind", None) in _KINDS_WITHOUT_SIGNER_KEY:
        return out
    if args.pinned_pub is not None:
        out["signer_trust"] = "PINNED_BY_READER"
    elif args.allow_unpinned:
        out["signer_trust"] = "SELF_ASSERTED_BY_ARTIFACT"
    else:
        out["signer_trust"] = "NOT_ESTABLISHED"
        out["verified"] = False
        out["problems"] = list(out.get("problems") or []) + [
            "SIGNER_NOT_PINNED:supply the signer's public key with --pinned-pub (or --allow-unpinned to accept the "
            "key the artifact carries)"]
    return out


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="clean-room verifier for CAIN ARGUS assurance artifacts")
    ap.add_argument("kind", choices=["certificate", "assurance", "bundle"])
    ap.add_argument("path")
    ap.add_argument("--pinned-pub", default=None)
    ap.add_argument("--allow-unpinned", action="store_true",
                    help="accept the signer key the artifact itself carries; the result is labelled SELF_ASSERTED")
    ap.add_argument("--now", type=float, default=0.0)
    ap.add_argument("--independent-roots", type=int, default=2)
    args = ap.parse_args(argv)
    results: List[Dict[str, Any]] = []
    if args.kind == "bundle":
        root = Path(args.path)
        members = sorted(root.glob("*.json")) if root.is_dir() else []
        if not members:
            # Nothing to verify is not a verified bundle: a missing path or an empty directory used to exit 0.
            results.append({"file": str(root), "verified": False,
                            "problems": ["EMPTY_BUNDLE:not a directory containing at least one .json artifact"]})
        for p in members:
            try:
                rec = _load(p)
            except Exception as e:  # noqa: BLE001
                results.append({"file": str(p), "verified": False, "problems": [f"UNREADABLE:{e}"]})
                continue
            domain = (rec.get("body") or {}).get("assurance_state") is not None and "lease_digest" not in (rec.get("body") or {})
            if domain:
                out = verify_assurance(rec, pinned_pub=args.pinned_pub)
            else:
                out = verify_certificate(rec, pinned_pub=args.pinned_pub, now=args.now,
                                         required_independent_roots=args.independent_roots)
            results.append({"file": p.name, **out})
    else:
        rec = _load(Path(args.path))
        out = (verify_certificate(rec, pinned_pub=args.pinned_pub, now=args.now,
                                  required_independent_roots=args.independent_roots)
               if args.kind == "certificate" else verify_assurance(rec, pinned_pub=args.pinned_pub))
        results.append({"file": Path(args.path).name, **out})
    results = [_signer_trust(r, args) for r in results]
    ok = all(r["verified"] for r in results)
    print(json.dumps({"ok": ok, "results": results}, indent=1))
    return 0 if ok else 1


def _guarded_main() -> int:
    """Input that is missing, unreadable, not JSON or not the expected shape is NOT VERIFIED: a reason and a non-zero
    exit, not a Python traceback. (The exit code was already non-zero; the reader now gets a verdict to act on.)"""
    try:
        return main()
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001 -- anything that stops verification is a refusal
        print(json.dumps({"verified": False, "ok": False,
                          "problems": [f"UNREADABLE_INPUT:{type(e).__name__}:{str(e)[:200]}"]}, indent=1))
        return 1


if __name__ == "__main__":
    raise SystemExit(_guarded_main())
