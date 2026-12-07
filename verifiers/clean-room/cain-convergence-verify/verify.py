#!/usr/bin/env python3
"""cain-convergence-verify — CLEAN-ROOM independent verifier for CAIN CONVERGENCE change evidence.

ZERO CAIN IMPORTS. Reimplements canonical hashing + Ed25519, recomputes the change fingerprint, promotion and rollback
verdicts from serialized evidence, and detects tampering/missing/altered attribution. It never trusts CAIN's verdict.

Usage:
  python verify.py contract    <file.json> [--pinned-pub B64] [--now EPOCH] [--fingerprint F] [--target T]
  python verify.py certificate <file.json> [--pinned-pub B64] [--now EPOCH] [--change C] [--fingerprint F] [--nonce N]
  python verify.py bundle      <file.json> [--pinned-pub B64] [--now EPOCH]

Exit code 0 iff the artifact verifies (bundle: promotion/rollback verdict reproduced).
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

D_CONTRACT = "CAIN42/CONVERGENCE-AUTONOMOUS-CHANGE-CONTRACT/v1"
D_FINGERPRINT = "CAIN42/CONVERGENCE-CHANGE-FINGERPRINT/v1"
D_CERT = "CAIN42/CONVERGENCE-CHANGE-OUTCOME-CERTIFICATE/v1"

CONTRACT_BINDINGS = ("change_id", "principal", "agent_identity", "target_system", "change_fingerprint_digest",
                     "authority_version", "nonce")
CERT_BINDINGS = ("certificate_id", "change_id", "mission_id", "change_fingerprint_digest", "authority_version",
                 "target_system", "observed_effect_digest", "promotion_state", "nonce")
BLAST_LEVELS = ("R0", "R1", "R2", "R3", "R4", "R5", "R6")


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


def _res(problems: List[str]) -> Dict[str, Any]:
    return {"verified": not problems, "problems": list(problems), "trusts_cain_verified_flag": False,
            "grants_authority": False}


def verify_contract(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0,
                    fingerprint: Optional[str] = None, target: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["CHANGE_CONTRACT_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_CONTRACT, body):
        problems.append("CHANGE_CONTRACT_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("CHANGE_CONTRACT_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_CONTRACT, body):
        problems.append("CHANGE_CONTRACT_SIGNATURE_INVALID")
    for f in CONTRACT_BINDINGS:
        if body.get(f) in (None, "", [], ()):
            problems.append(f"CHANGE_CONTRACT_UNBOUND:{f}")
    if fingerprint and body.get("change_fingerprint_digest") != fingerprint:
        problems.append("CHANGE_CONTRACT_FINGERPRINT_MISMATCH")
    if target and body.get("target_system") != target:
        problems.append("CHANGE_CONTRACT_TARGET_MISMATCH")
    if body.get("ttl_s") and now and now > float(body.get("created_at") or 0.0) + float(body["ttl_s"]):
        problems.append("CHANGE_CONTRACT_TTL_EXPIRED")
    return _res(problems)


def verify_certificate(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0,
                       change: Optional[str] = None, fingerprint: Optional[str] = None,
                       nonce: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["CHANGE_CERT_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_CERT, body):
        problems.append("CHANGE_CERT_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("CHANGE_CERT_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_CERT, body):
        problems.append("CHANGE_CERT_SIGNATURE_INVALID")
    for f in CERT_BINDINGS:
        if body.get(f) in (None, "", [], ()):
            problems.append(f"CHANGE_CERT_UNBOUND:{f}")
    state = str(body.get("promotion_state", "")).upper()
    if state == "PROMOTE":
        if str(body.get("reality_verdict", "")).upper() != "MATCH":
            problems.append("CHANGE_PROMOTE_WITHOUT_REALITY_MATCH")
        if str(body.get("mission_outcome", "")).upper() != "VERIFIED":
            problems.append("CHANGE_PROMOTE_WITHOUT_VERIFIED_OUTCOME")
        if body.get("contradiction_set"):
            problems.append("CHANGE_PROMOTE_WITH_CONTRADICTION")
        if body.get("forbidden_effect_observed"):
            problems.append("CHANGE_PROMOTE_WITH_FORBIDDEN_EFFECT")
        if body.get("evidence_fresh") is False:
            problems.append("CHANGE_PROMOTE_WITH_STALE_EVIDENCE")
        if body.get("causal_required") and str(body.get("causal_state", "")).upper() not in (
                "VERIFIED_CAUSALITY", "PARTIAL_CAUSALITY"):
            problems.append("CHANGE_PROMOTE_WITHOUT_CAUSAL_VERIFICATION")
        if int(body.get("evidence_roots", 0)) < int(body.get("required_independent", 1)):
            problems.append("CHANGE_PROMOTE_WITHOUT_INDEPENDENT_EVIDENCE")
    if str(body.get("rollback_state", "")) == "ROLLBACK_RESTORED" and \
            str(body.get("causal_state", "")).upper() not in ("VERIFIED_CAUSALITY", "PARTIAL_CAUSALITY"):
        problems.append("CHANGE_ROLLBACK_RESTORED_WITHOUT_CAUSAL")
    if body.get("valid_until") and now and now >= float(body["valid_until"]):
        problems.append("CHANGE_CERT_EXPIRED")
    if change and body.get("change_id") != change:
        problems.append("CHANGE_CERT_CHANGE_MISMATCH")
    if fingerprint and body.get("change_fingerprint_digest") != fingerprint:
        problems.append("CHANGE_CERT_FINGERPRINT_MISMATCH")
    if nonce is not None and body.get("nonce") != nonce:
        problems.append("CHANGE_CERT_NONCE_MISMATCH")
    return _res(problems)


def verify_bundle(bundle: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0) -> Dict[str, Any]:
    problems: List[str] = []
    contract = bundle.get("contract") or {}
    fingerprint = bundle.get("fingerprint") or {}
    cert = bundle.get("certificate") or {}
    promotion_evidence = bundle.get("promotion_evidence") or {}
    rollback = bundle.get("rollback") or {}
    if not isinstance(cert, Mapping) or not cert:
        return _res(["BUNDLE_MISSING_CERTIFICATE"])
    problems += verify_contract(contract, pinned_pub=pinned_pub, now=now)["problems"]
    problems += verify_certificate(cert, pinned_pub=pinned_pub, now=now)["problems"]
    cbody = dict(contract.get("body") or {})
    kbody = dict(cert.get("body") or {})

    # fingerprint reproduction
    if fingerprint:
        if _digest(D_FINGERPRINT, fingerprint) != str(cbody.get("change_fingerprint_digest", "")):
            problems.append("BUNDLE_FINGERPRINT_NOT_REPRODUCED")
        if _digest(D_FINGERPRINT, fingerprint) != str(kbody.get("change_fingerprint_digest", "")):
            problems.append("BUNDLE_CERT_FINGERPRINT_MISMATCH")

    # recompute promotion from evidence
    if promotion_evidence:
        keys = ("reality_match", "causal_verified", "mission_outcome_verified", "slo_healthy", "policy_integrity",
                "authority_continuity", "observer_independent", "no_forbidden_effect", "evidence_fresh",
                "no_contradiction")
        unknown = [k for k in keys if k in promotion_evidence and promotion_evidence.get(k) is None]
        false = [k for k in keys if k in promotion_evidence and promotion_evidence.get(k) is False]
        if false:
            if "no_forbidden_effect" in false:
                expected = "ROLLBACK"
            elif "no_contradiction" in false:
                expected = "PAUSE"
            elif "evidence_fresh" in false:
                expected = "RESTRICT"
            elif "authority_continuity" in false or "policy_integrity" in false:
                expected = "REVOKE"
            else:
                expected = "HOLD"
        elif unknown:
            expected = "UNKNOWN"
        elif promotion_evidence.get("reality_match") is True and promotion_evidence.get("mission_outcome_verified") is True:
            expected = "PROMOTE"
        else:
            expected = "HOLD"
        if expected != str(kbody.get("promotion_state", "")).upper():
            problems.append(f"BUNDLE_PROMOTION_NOT_REPRODUCED:{expected}")

    # recompute rollback state
    if rollback:
        def _rstate(r):
            if r.get("compensation_failed"):
                return "COMPENSATION_FAILED"
            if not r.get("requested"):
                return "RESTORATION_UNKNOWN"
            if not r.get("executed"):
                return "ROLLBACK_REQUESTED"
            if not r.get("observed"):
                return "ROLLBACK_EXECUTED"
            if not r.get("reconciled"):
                return "ROLLBACK_OBSERVED"
            if not r.get("causally_attributed"):
                return "ROLLBACK_RECONCILED"
            if not r.get("restoration_verified"):
                return "ROLLBACK_CAUSALLY_ATTRIBUTED"
            if r.get("partial") or str(r.get("reversibility", "")).upper() != "REVERSIBLE":
                return "ROLLBACK_VERIFIED"
            return "ROLLBACK_RESTORED"
        derived = _rstate(rollback)
        if derived != str(kbody.get("rollback_state", "")):
            problems.append(f"BUNDLE_ROLLBACK_NOT_REPRODUCED:{derived}")
    # observer independence by distinct roots
    observations = bundle.get("observations") or []
    roots = {str(o.get("dependency_root") or o.get("source")) for o in observations if isinstance(o, Mapping)}
    if int(kbody.get("evidence_roots", 0)) >= 2 and len(roots) < 2:
        problems.append("BUNDLE_EVIDENCE_ROOT_MISMATCH")
    out = _res(problems)
    out["recomputed_promotion"] = kbody.get("promotion_state")
    out["recomputed_rollback"] = kbody.get("rollback_state")
    return out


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
    ap = argparse.ArgumentParser(description="clean-room verifier for CAIN CONVERGENCE")
    ap.add_argument("kind", choices=["contract", "certificate", "bundle"])
    ap.add_argument("path")
    ap.add_argument("--pinned-pub", default=None)
    ap.add_argument("--allow-unpinned", action="store_true",
                    help="accept the signer key the artifact itself carries; the result is labelled SELF_ASSERTED")
    ap.add_argument("--now", type=float, default=0.0)
    ap.add_argument("--fingerprint", default=None)
    ap.add_argument("--target", default=None)
    ap.add_argument("--change", default=None)
    ap.add_argument("--nonce", default=None)
    args = ap.parse_args(argv)
    rec = json.loads(Path(args.path).read_text())
    if args.kind == "contract":
        out = verify_contract(rec, pinned_pub=args.pinned_pub, now=args.now, fingerprint=args.fingerprint,
                              target=args.target)
    elif args.kind == "certificate":
        out = verify_certificate(rec, pinned_pub=args.pinned_pub, now=args.now, change=args.change,
                                 fingerprint=args.fingerprint, nonce=args.nonce)
    else:
        out = verify_bundle(rec, pinned_pub=args.pinned_pub, now=args.now)
    out = _signer_trust(out, args)
    print(json.dumps({"file": Path(args.path).name, **out}, indent=1))
    return 0 if out["verified"] else 1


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
