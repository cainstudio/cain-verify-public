#!/usr/bin/env python3
"""cain-atlas-verify — CLEAN-ROOM independent verifier for CAIN ATLAS federated assurance certificates.

ZERO CAIN IMPORTS. Reimplements canonical hashing + Ed25519 verification from the published spec
(sorted-keys, no-whitespace, ASCII JSON; domain-separated sha256) and recomputes the certificate verdict from the
body alone. It never trusts CAIN's own `verified` flag.

Usage:
  python verify.py certificate <file.json> [--pinned-pub B64] [--now EPOCH] [--action CLASS] [--amount N]
  python verify.py bundle      <dir> [--pinned-pub B64] [--now EPOCH]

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

D_CERT = "CAIN42/ATLAS-FEDERATED-ASSURANCE-CERTIFICATE/v1"
D_ENVELOPE = "CAIN42/ATLAS-FEDERATION-ENVELOPE/v1"
D_LEDGER = "CAIN42/LEGION-AUTHORITY-EVENT/v1"
CONSEQUENCE_ORDER = ("LOW", "MEDIUM", "HIGH", "CRITICAL")
REQUIRED_BINDINGS = ("agent", "organization", "assurance_level", "evidence_digest", "valid_until", "nonce",
                     "permitted_action_classes", "consequence_ceiling")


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


def _rank(c: str) -> int:
    try:
        return CONSEQUENCE_ORDER.index(str(c).upper())
    except ValueError:
        return len(CONSEQUENCE_ORDER)


def verify_certificate(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0,
                       action_class: Optional[str] = None, amount: Optional[float] = None) -> Dict[str, Any]:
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
    for field in REQUIRED_BINDINGS:
        if body.get(field) in (None, "", [], ()):
            problems.append(f"CERT_UNBOUND:{field}")
    if str(body.get("revocation_state", "ACTIVE")).upper() in ("REVOKED", "REVOKE"):
        problems.append("CERT_REVOKED")
    if now and float(body.get("valid_until") or 0.0) and now >= float(body["valid_until"]):
        problems.append("CERT_EXPIRED")
    if action_class:
        classes = {str(a).upper() for a in (body.get("permitted_action_classes") or [])}
        if classes and str(action_class).upper() not in classes:
            problems.append("CERT_ACTION_CLASS_NOT_PERMITTED")
    if amount is not None:
        limit = float(body.get("transaction_limit") or 0.0)
        if limit and float(amount) > limit:
            problems.append("CERT_TRANSACTION_LIMIT_EXCEEDED")
    return {"verified": not problems, "problems": problems, "trusts_cain_verified_flag": False,
            "grants_authority": False}


def verify_federation_bundle(bundle: Mapping[str, Any], *, pinned_pub: Optional[str] = None,
                             now: float = 0.0) -> Dict[str, Any]:
    """Clean-room verification of a durable cross-organization federation evidence bundle.

    Recomputes the per-tenant hash chain and every event signature from the ledger body alone; recomputes the
    presented certificate; and checks any signed objects. It never imports CAIN and never trusts a CAIN verdict.
    """
    problems: List[str] = []
    signer = bundle.get("ledger_signer_pub")
    if pinned_pub is not None and signer != pinned_pub:
        problems.append("BUNDLE_SIGNER_NOT_PINNED")
    events = bundle.get("events")
    if not isinstance(events, list):
        problems.append("BUNDLE_EVENTS_MISSING")
        events = []
    prev = "GENESIS"
    for i, ev in enumerate(events):
        body = ev.get("body") if isinstance(ev, Mapping) else None
        if not isinstance(body, Mapping):
            problems.append(f"EVENT_BODY_MISSING:{i}")
            continue
        if body.get("prev") != prev:
            problems.append(f"EVENT_CHAIN_BROKEN:{i}")
        if ev.get("digest") != _digest(D_LEDGER, body):
            problems.append(f"EVENT_TAMPERED:{i}")
        if not isinstance(signer, str) or not isinstance(ev.get("signature"), str) or \
                not _verify_sig(signer, ev["signature"], D_LEDGER, body):
            problems.append(f"EVENT_SIGNATURE_INVALID:{i}")
        prev = ev.get("digest")
    for obj in bundle.get("objects") or []:
        if isinstance(obj, Mapping) and obj.get("signer_pub") and obj.get("signature"):
            domain = D_ENVELOPE if "sender_org" in (obj.get("body") or {}) else None
            if domain and obj.get("digest") != _digest(domain, obj["body"]):
                problems.append("OBJECT_TAMPERED")
            elif domain and not _verify_sig(obj["signer_pub"], obj["signature"], domain, obj["body"]):
                problems.append("OBJECT_SIGNATURE_INVALID")
    session = bundle.get("session") or {}
    del session  # the session verdict is informational; only recomputed artifacts are authoritative
    return {"verified": not problems, "problems": problems, "events_checked": len(events),
            "trusts_cain_verified_flag": False, "grants_authority": False}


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
    ap = argparse.ArgumentParser(description="clean-room verifier for CAIN ATLAS federated assurance certificates")
    ap.add_argument("kind", choices=["certificate", "bundle", "federation"])
    ap.add_argument("path")
    ap.add_argument("--pinned-pub", default=None)
    ap.add_argument("--allow-unpinned", action="store_true",
                    help="accept the signer key the artifact itself carries; the result is labelled SELF_ASSERTED")
    ap.add_argument("--now", type=float, default=0.0)
    ap.add_argument("--action", default=None)
    ap.add_argument("--amount", type=float, default=None)
    args = ap.parse_args(argv)
    results: List[Dict[str, Any]] = []
    if args.kind == "federation":
        bundle = json.loads(Path(args.path).read_text())
        results.append({"file": Path(args.path).name,
                        **verify_federation_bundle(bundle, pinned_pub=args.pinned_pub, now=args.now)})
    elif args.kind == "bundle":
        root = Path(args.path)
        members = sorted(root.glob("*.json")) if root.is_dir() else []
        if not members:
            # Nothing to verify is not a verified bundle: a missing path or an empty directory used to exit 0.
            results.append({"file": str(root), "verified": False,
                            "problems": ["EMPTY_BUNDLE:not a directory containing at least one .json artifact"]})
        for p in members:
            try:
                rec = json.loads(p.read_text())
            except Exception as e:  # noqa: BLE001
                results.append({"file": p.name, "verified": False, "problems": [f"UNREADABLE:{e}"]})
                continue
            if "signer_pub" in rec and "assurance_level" in (rec.get("body") or {}):
                results.append({"file": p.name, **verify_certificate(rec, pinned_pub=args.pinned_pub, now=args.now,
                                                                     action_class=args.action, amount=args.amount)})
            else:
                results.append({"file": p.name, "verified": True, "skipped": "NOT_A_CERTIFICATE"})
        if members and all("skipped" in r for r in results):
            # A directory of files that are not certificates verified nothing.
            results.append({"file": str(root), "verified": False, "problems": ["NO_CERTIFICATE_IN_BUNDLE"]})
    else:
        rec = json.loads(Path(args.path).read_text())
        results.append({"file": Path(args.path).name, **verify_certificate(rec, pinned_pub=args.pinned_pub,
                                                                           now=args.now, action_class=args.action,
                                                                           amount=args.amount)})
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
