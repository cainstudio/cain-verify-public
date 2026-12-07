#!/usr/bin/env python3
"""cain-federation-verify — CLEAN-ROOM independent verifier for CAIN Evolution 12 federation evidence.

ZERO CAIN IMPORTS. Reimplements canonical JSON, domain-separated SHA-256 digests, Ed25519 verification, membership
governance checks, assurance checks, cross-log consistency checks, and a structured federation verdict. It never trusts
a producer-supplied "VERIFIED" boolean.

Usage:
  python verify.py membership <manifest.json> [--pinned-pub B64]
  python verify.py assurance  <file.json>   # {"policy":..., "achieved":[...], "now":...}
  python verify.py crosslog   <file.json>   # cross-log result body
  python verify.py bundle     <file.json> [--trust trust.json]

Exit code 0 iff the artifact verifies.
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

D_MEMBERSHIP = "CAIN42/FEDERATION/MEMBERSHIP/v1"
D_BUNDLE = "CAIN42/FEDERATION/BUNDLE/v1"
ASSURANCE_LEVELS = ("LOCAL_INTEGRITY", "INDEPENDENT_OBSERVER", "CROSS_LOG_TRANSPARENCY", "FEDERATION_QUORUM",
                    "HARDWARE_ATTESTED", "EXTERNAL_ASSURANCE")


def _canon(o: Any) -> bytes:
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def _digest(domain: str, body: Mapping[str, Any]) -> str:
    return hashlib.sha256(_canon({"domain": domain, **dict(body)})).hexdigest()


def _verify_sig(pub: str, sig: str, domain: str, body: Mapping[str, Any]) -> bool:
    try:
        ed25519.Ed25519PublicKey.from_public_bytes(base64.b64decode(pub)).verify(
            base64.b64decode(sig), _digest(domain, body).encode())
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


def _res(problems: Sequence[str]) -> Dict[str, Any]:
    return {"verified": not problems, "problems": list(problems), "trusts_cain_verified_flag": False,
            "grants_authority": False}


def verify_membership(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["MEMBERSHIP_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_MEMBERSHIP, body):
        problems.append("MEMBERSHIP_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("MEMBERSHIP_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_MEMBERSHIP, body):
        problems.append("MEMBERSHIP_SIGNATURE_INVALID")
    if not body.get("approved_by"):
        problems.append("MEMBERSHIP_NOT_APPROVED")
    thr = int(body.get("quorum_threshold", 0))
    if thr < 1 or thr > len(body.get("members", [])):
        problems.append("MEMBERSHIP_THRESHOLD_INVALID")
    return _res(problems)


def verify_assurance(body: Mapping[str, Any]) -> Dict[str, Any]:
    policy = dict(body.get("policy") or {})
    achieved = set(body.get("achieved") or [])
    now = float(body.get("now", 0.0))
    freshness = float(policy.get("freshness_seconds", 0.0) or 0.0)
    times = dict(body.get("evidence_time") or {})
    revoked = set(body.get("revoked") or [])
    missing = []
    for level in policy.get("required", []):
        if level not in ASSURANCE_LEVELS:
            missing.append({"level": level, "reason": "UNKNOWN_LEVEL"})
        elif level in revoked:
            missing.append({"level": level, "reason": "REVOKED"})
        elif level not in achieved:
            missing.append({"level": level, "reason": "NOT_ESTABLISHED"})
        elif now and freshness and level in times and (now - float(times[level])) > freshness:
            missing.append({"level": level, "reason": "STALE"})
    require_all = bool(policy.get("require_all", True))
    satisfied = (not missing) if require_all else bool([l for l in policy.get("required", []) if l in achieved])
    return {"satisfied": satisfied, "missing": missing, "downgrade_prevented": not satisfied}


def verify_cross_log(body: Mapping[str, Any]) -> Dict[str, Any]:
    state = str(body.get("state", "")).upper()
    included = list(body.get("included") or [])
    omitted = list(body.get("omitted") or [])
    unavailable = list(body.get("unavailable") or [])
    problems: List[str] = []
    if not state:
        problems.append("STATE_MISSING")  # a body that states nothing has nothing to be consistent with
    if state == "CROSS_LOG_CONFIRMED" and len(included) < 2:
        problems.append("CROSS_LOG_CONFIRMED_WITHOUT_MULTIPLE_LOGS")
    if omitted and state != "INCONSISTENT":
        problems.append("OMISSION_NOT_MARKED_INCONSISTENT")
    if not included and state in ("CROSS_LOG_CONFIRMED", "LOCALLY_INCLUDED"):
        problems.append("INCLUDED_STATE_WITHOUT_INCLUSION")
    return {**_res(problems), "state": state, "included": included, "omitted": omitted, "unavailable": unavailable}


def verify_bundle(rec: Mapping[str, Any], trust: Mapping[str, Any]) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["BUNDLE_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_BUNDLE, body):
        problems.append("BUNDLE_DIGEST_MISMATCH")
    membership = body.get("membership") or {}
    mres = verify_membership(membership, pinned_pub=trust.get("membership_pub")) if membership else {"problems": ["NO_MEMBERSHIP"]}
    cross = verify_cross_log(body.get("cross_log") or {})
    ass = verify_assurance(body.get("assurance") or {})
    # F13-04 fix: the federation quorum must be carried as SIGNED member statements and verified, not asserted.
    quorum = body.get("federation_quorum") or {}
    qeval = _verify_quorum_statements(membership, quorum, str(quorum.get("checkpoint_digest", "")))
    quorum_ok = qeval["quorum_met"]
    parts = {"cryptographic_integrity": not problems, "membership_valid": not mres["problems"],
             "cross_log_valid": not cross["problems"], "cross_log_state": cross.get("state"),
             "assurance_satisfied": ass["satisfied"], "federation_quorum": quorum_ok,
             "federation_quorum_verified_members": qeval["verified_members"],
             "outcome": (body.get("outcome") or {}).get("status", "OUTCOME_UNKNOWN")}
    mandatory = parts["cryptographic_integrity"] and parts["membership_valid"] and parts["cross_log_valid"] \
        and parts["assurance_satisfied"] and quorum_ok
    parts["final_verdict"] = "VERIFIED" if mandatory else ("INCONSISTENT" if cross.get("state") == "INCONSISTENT"
                                                           else "PARTIALLY_VERIFIED")
    out = _res(problems + mres["problems"] + cross["problems"] + ([] if quorum_ok else ["FEDERATION_QUORUM_NOT_VERIFIED"]))
    out["parts"] = parts
    return out


def _verify_quorum_statements(membership: Mapping[str, Any], quorum: Mapping[str, Any],
                              checkpoint_digest: str) -> Dict[str, Any]:
    """Verify signed federation quorum statements against membership keys (duplicates counted once)."""
    mbody = dict(membership.get("body") or membership)
    pub_by_member = {}
    for m in mbody.get("members", []):
        if isinstance(m, (list, tuple)) and len(m) >= 3:
            pub_by_member[str(m[0])] = str(m[2])
    threshold = int(quorum.get("threshold", 1))
    accepted = {}
    rejected = []
    equivocation = False
    for rec in quorum.get("statements") or []:
        body = dict(rec.get("body") or {})
        mid = str(body.get("member_id"))
        pub = pub_by_member.get(mid)
        if pub is None:
            rejected.append({"member_id": mid, "reason": "NOT_A_MEMBER"})
            continue
        if rec.get("digest") != _digest("CAIN42/FEDERATION/QUORUM-STATEMENT/v1", body):
            rejected.append({"member_id": mid, "reason": "DIGEST_MISMATCH"})
            continue
        if not _verify_sig(pub, rec.get("signature", ""), "CAIN42/FEDERATION/QUORUM-STATEMENT/v1", body):
            rejected.append({"member_id": mid, "reason": "SIGNATURE_INVALID"})
            continue
        if checkpoint_digest and body.get("checkpoint_digest") != checkpoint_digest:
            rejected.append({"member_id": mid, "reason": "CHECKPOINT_MISMATCH"})
            continue
        if str(body.get("decision")).upper() == "ACCEPT":
            accepted[mid] = True
        else:
            if str(body.get("reason")) in ("EQUIVOCATION", "ROLLBACK", "INCONSISTENT"):
                equivocation = True
            rejected.append({"member_id": mid, "reason": body.get("reason")})
    return {"quorum_met": len(accepted) >= threshold and not equivocation, "verified_members": sorted(accepted),
            "verified_count": len(accepted), "threshold": threshold, "rejected": rejected, "equivocation": equivocation}


_KINDS_WITHOUT_SIGNER_KEY = ('assurance', 'crosslog')  # modes that check no signature against a reader-supplied key


def _signer_trust(out: Mapping[str, Any], args: Any) -> Dict[str, Any]:
    """On the word of no one -- including the artifact. A signature that checks out against the key the artifact
    itself carries proves only that whoever made the artifact signed it. Unless the reader supplies the signer's key
    (--pinned-pub), the result is NOT verified; --allow-unpinned accepts the carried key and says so in the output.
    (Until 2026-10-13 a self-signed artifact made with any key at all verified and exited 0 when no key was pinned.)"""
    out = dict(out)
    if getattr(args, "kind", None) in _KINDS_WITHOUT_SIGNER_KEY:
        return out
    if args.pinned_pub is not None or (args.kind == "bundle" and args.trust):  # a bundle takes its keys from --trust
        out["signer_trust"] = "PINNED_BY_READER"
    elif args.allow_unpinned:
        out["signer_trust"] = "SELF_ASSERTED_BY_ARTIFACT"
    else:
        out["signer_trust"] = "NOT_ESTABLISHED"
        out["verified"] = False
        out["problems"] = list(out.get("problems") or []) + [
            "SIGNER_NOT_PINNED:supply the signer's public key with --pinned-pub, or --trust for a bundle (or "
            "--allow-unpinned to accept the key the artifact carries)"]
    return out


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="clean-room verifier for CAIN Evolution 12 federation evidence")
    ap.add_argument("kind", choices=["membership", "assurance", "crosslog", "bundle"])
    ap.add_argument("path")
    ap.add_argument("--pinned-pub", default=None)
    ap.add_argument("--allow-unpinned", action="store_true",
                    help="accept the signer key the artifact itself carries; the result is labelled SELF_ASSERTED")
    ap.add_argument("--trust", default=None)
    args = ap.parse_args(argv)
    rec = json.loads(Path(args.path).read_text())
    if args.kind == "membership":
        out = verify_membership(rec, pinned_pub=args.pinned_pub)
    elif args.kind == "assurance":
        result = verify_assurance(rec)
        # A policy that requires nothing is satisfied by anything, including an empty file: that is not a verification.
        problems = [] if (rec.get("policy") or {}).get("required") else ["NO_REQUIRED_ASSURANCE_LEVELS"]
        out = {**result, "verified": result["satisfied"] and not problems, "problems": problems,
               "grants_authority": False}
    elif args.kind == "crosslog":
        out = verify_cross_log(rec)
    else:
        trust = json.loads(Path(args.trust).read_text()) if args.trust else {}
        out = verify_bundle(rec, trust)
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
