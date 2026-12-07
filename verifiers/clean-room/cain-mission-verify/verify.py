#!/usr/bin/env python3
"""cain-mission-verify — CLEAN-ROOM independent verifier for CAIN EPICENTER mission contracts and completion certificates.

ZERO CAIN IMPORTS. Reimplements canonical hashing + Ed25519 verification and RECOMPUTES the completion verdict from
the serialized evidence alone. It never trusts CAIN's own verdict; a perfectly signed wrong mission is still wrong.

Usage:
  python verify.py contract    <file.json> [--pinned-pub B64] [--now EPOCH] [--objective O]
  python verify.py certificate <file.json> [--pinned-pub B64] [--now EPOCH] [--mission M] [--nonce N]
  python verify.py bundle      <file.json> [--pinned-pub B64] [--now EPOCH]

Exit code 0 iff the artifact verifies (and the bundle recomputes to a non-COMPLETE-safe verdict).
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric import ed25519

D_CONTRACT = "CAIN42/EPICENTER-MISSION-CONTRACT/v1"
D_CERT = "CAIN42/EPICENTER-MISSION-COMPLETION-CERTIFICATE/v1"
D_RECOVERY = "CAIN42/EPICENTER-MISSION-RECOVERY-CONTRACT/v1"
D_GRAPH = "CAIN42/EPICENTER-MISSION-GRAPH/v1"

CONTRACT_BINDINGS = ("mission_id", "principal", "agent_identity", "objective", "nonce")
CERT_BINDINGS = ("certificate_id", "mission_id", "agent_identity", "objective", "authority_version",
                 "mission_graph_digest", "evidence_digest", "completion_verdict", "nonce")
CONSEQUENCE_ORDER = ("LOW", "MEDIUM", "HIGH", "CRITICAL")
INCOMPLETE_GRADES = ("UNKNOWN", "INSUFFICIENT", "CONTRADICTED", "UNSUPPORTED", "E0_UNSUPPORTED")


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


def _rank(x: Any) -> int:
    try:
        return CONSEQUENCE_ORDER.index(str(x).upper())
    except ValueError:
        return len(CONSEQUENCE_ORDER)


def verify_contract(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0,
                    objective: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["CONTRACT_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_CONTRACT, body):
        problems.append("CONTRACT_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("CONTRACT_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_CONTRACT, body):
        problems.append("CONTRACT_SIGNATURE_INVALID")
    for f in CONTRACT_BINDINGS:
        if body.get(f) in (None, "", [], ()):
            problems.append(f"CONTRACT_UNBOUND:{f}")
    if not body.get("required_subgoals") and not body.get("success_conditions"):
        problems.append("CONTRACT_NO_SUCCESS_DEFINITION")
    if str(body.get("authority_ceiling", "")).upper() not in CONSEQUENCE_ORDER:
        problems.append("CONTRACT_AUTHORITY_UNKNOWN")
    if body.get("mission_expiry") and now and now >= float(body["mission_expiry"]):
        problems.append("CONTRACT_EXPIRED")
    if objective and body.get("objective") != objective:
        problems.append("CONTRACT_OBJECTIVE_MISMATCH")
    return _res(problems)


def verify_certificate(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0,
                       mission: Optional[str] = None, nonce: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["CERT_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_CERT, body):
        problems.append("CERT_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("CERT_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_CERT, body):
        problems.append("CERT_SIGNATURE_INVALID")
    for f in CERT_BINDINGS:
        if body.get(f) in (None, "", [], ()):
            problems.append(f"CERT_UNBOUND:{f}")
    if str(body.get("completion_verdict", "")).upper() not in (
            "VERIFIED_COMPLETE", "PARTIALLY_COMPLETE", "FAILED", "IN_DOUBT"):
        problems.append("CERT_VERDICT_UNKNOWN")
    if str(body.get("completion_verdict", "")).upper() == "VERIFIED_COMPLETE":
        required = set(body.get("required_subgoals") or [])
        completed = set(body.get("completed_subgoals") or [])
        if required - completed:
            problems.append("CERT_COMPLETE_WITH_MISSING_SUBGOALS")
        grade = str(body.get("evidence_grade", "")).upper()
        if grade in INCOMPLETE_GRADES or grade not in (
                "E3_CRYPTOGRAPHICALLY_BOUND", "E4_INDEPENDENTLY_VERIFIED", "E5_MULTI_SOURCE",
                "CRYPTOGRAPHICALLY_BOUND", "INDEPENDENTLY_VERIFIED", "MULTI_SOURCE"):
            problems.append("CERT_COMPLETE_ON_INSUFFICIENT_EVIDENCE")
        if body.get("prediction_state") in ("FAILED", "QUARANTINED", "UNVERIFIED"):
            problems.append("CERT_COMPLETE_WITH_UNTRUSTWORTHY_PREDICTION")
    if body.get("valid_until") and now and now >= float(body["valid_until"]):
        problems.append("CERT_EXPIRED")
    if mission and body.get("mission_id") != mission:
        problems.append("CERT_MISSION_MISMATCH")
    if nonce is not None and body.get("nonce") != nonce:
        problems.append("CERT_NONCE_MISMATCH")
    return _res(problems)


def verify_bundle(bundle: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0) -> Dict[str, Any]:
    """Independently recompute the mission verdict from serialized evidence. Same input -> same verdict."""
    problems: List[str] = []
    contract = bundle.get("contract")
    cert = bundle.get("certificate")
    if not isinstance(contract, Mapping) or not isinstance(cert, Mapping):
        return _res(["BUNDLE_MISSING_CONTRACT_OR_CERTIFICATE"])
    c_ok = verify_contract(contract, pinned_pub=pinned_pub, now=now)
    problems += c_ok["problems"]
    k_ok = verify_certificate(cert, pinned_pub=pinned_pub, now=now)
    problems += k_ok["problems"]
    cbody = dict(contract.get("body") or {})
    kbody = dict(cert.get("body") or {})

    # mission identity / authority binding across contract + certificate
    if cbody.get("mission_id") != kbody.get("mission_id"):
        problems.append("BUNDLE_MISSION_ID_MISMATCH")
    if cbody.get("objective") != kbody.get("objective"):
        problems.append("BUNDLE_OBJECTIVE_MISMATCH")
    if cbody.get("agent_identity") != kbody.get("agent_identity"):
        problems.append("BUNDLE_AGENT_MISMATCH")

    # recompute required-subgoal completion from the graph if present
    graph = bundle.get("graph")
    required = set(cbody.get("required_subgoals") or [])
    completed = set(kbody.get("completed_subgoals") or [])
    if isinstance(graph, Mapping):
        effects = {n.get("node_id"): n for n in graph.get("nodes", []) if n.get("kind") == "EFFECT"}
        verified_effects = {nid for nid, n in effects.items()
                            if n.get("observed_effect") and n.get("independently_verified")}
        verified_labels = {n.get("label") or nid for nid, n in effects.items() if nid in verified_effects}
        known_labels = {n.get("label") or nid for nid, n in effects.items()}
        claimed = set(kbody.get("effects_observed") or [])
        if claimed - known_labels:
            problems.append("BUNDLE_EFFECT_NOT_IN_GRAPH")

        def _subgoal_satisfied(sid: str) -> bool:
            children = [e for a, e in graph.get("edges", []) if a == sid]
            if not children:
                return False
            return all(e in verified_effects for e in children)
        recomputed_complete = all(_subgoal_satisfied(s) for s in required) and bool(required)
        if str(kbody.get("completion_verdict", "")).upper() == "VERIFIED_COMPLETE" and not recomputed_complete:
            problems.append("BUNDLE_VERDICT_NOT_REPRODUCED")
        if (claimed - verified_labels) and str(kbody.get("completion_verdict", "")).upper() == "VERIFIED_COMPLETE":
            problems.append("BUNDLE_UNVERIFIED_REQUIRED_EFFECT")
    # evidence independence (roots must differ)
    evidence = bundle.get("evidence") or []
    roots = {str(e.get("independence_root") or e.get("evidence_id")) for e in evidence if isinstance(e, Mapping)}
    if len(evidence) >= 2 and len(roots) < 2 and str(kbody.get("completion_verdict", "")).upper() == \
            "VERIFIED_COMPLETE":
        problems.append("BUNDLE_EVIDENCE_NOT_INDEPENDENT")
    if any(isinstance(e, Mapping) and e.get("contradicts") for e in evidence) and \
            str(kbody.get("completion_verdict", "")).upper() == "VERIFIED_COMPLETE":
        problems.append("BUNDLE_CONTRADICTED_EVIDENCE")
    out = _res(problems)
    out["recomputed_completion"] = "VERIFIED_COMPLETE" if not problems else "NOT_REPRODUCED"
    return out


def _res(problems: Sequence[str]) -> Dict[str, Any]:
    return {"verified": not problems, "problems": list(problems), "trusts_cain_verified_flag": False,
            "grants_authority": False}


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
    ap = argparse.ArgumentParser(description="clean-room verifier for CAIN EPICENTER missions")
    ap.add_argument("kind", choices=["contract", "certificate", "bundle"])
    ap.add_argument("path")
    ap.add_argument("--pinned-pub", default=None)
    ap.add_argument("--allow-unpinned", action="store_true",
                    help="accept the signer key the artifact itself carries; the result is labelled SELF_ASSERTED")
    ap.add_argument("--now", type=float, default=0.0)
    ap.add_argument("--objective", default=None)
    ap.add_argument("--mission", default=None)
    ap.add_argument("--nonce", default=None)
    args = ap.parse_args(argv)
    rec = json.loads(Path(args.path).read_text())
    if args.kind == "contract":
        out = verify_contract(rec, pinned_pub=args.pinned_pub, now=args.now, objective=args.objective)
    elif args.kind == "certificate":
        out = verify_certificate(rec, pinned_pub=args.pinned_pub, now=args.now, mission=args.mission,
                                 nonce=args.nonce)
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
