#!/usr/bin/env python3
"""cain-execution-integrity-verify — CLEAN-ROOM independent verifier for CAIN Evolution 9 evidence.

ZERO CAIN IMPORTS. Reimplements canonical JSON, domain-separated SHA-256 digests and Ed25519 verification, and
RECOMPUTES the effect verdict from the serialized receipt + independent observation. It never trusts the broker's
claimed effect state.

Usage:
  python verify.py lease      <file.json> [--pinned-pub B64] [--now EPOCH] [--expect-operation D] [--expect-target T]
  python verify.py receipt    <file.json> [--pinned-pub B64] [--expect-operation D]
  python verify.py observation <file.json> [--pinned-pub B64] [--expect-operation D]
  python verify.py manifest   <file.json> [--pinned-pub B64]
  python verify.py bundle     <file.json> [--pinned-pub B64] [--now EPOCH]

Exit code 0 iff the artifact verifies (bundle: the claimed effect state is reproduced from the observation).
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

D_LEASE = "CAIN42/EXECUTION-INTEGRITY/EXECUTION-LEASE/v1"
D_RECEIPT = "CAIN42/EXECUTION-INTEGRITY/EXECUTION-RECEIPT/v1"
D_OBSERVATION = "CAIN42/EXECUTION-INTEGRITY/OBSERVATION/v1"
D_MANIFEST = "CAIN42/EXECUTION-INTEGRITY/ACTION-MANIFEST/v1"
D_EFFECT = "CAIN42/EXECUTION-INTEGRITY/EXACT-EFFECT/v1"
D_AUTH = "CAIN42/ACTION-COMMIT/AUTHORIZATION/v1"

EFFECT_STATES = ("EFFECT_VERIFIED", "EFFECT_UNVERIFIED", "EFFECT_UNKNOWN", "EFFECT_CONTRADICTED", "NO_EFFECT")
OBS_VERDICTS = ("OBSERVED_MATCH", "OBSERVED_MISMATCH", "OBSERVED_UNKNOWN", "OBSERVER_UNAVAILABLE")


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


def _res(problems: List[str]) -> Dict[str, Any]:
    return {"verified": not problems, "problems": list(problems), "trusts_cain_verified_flag": False,
            "grants_authority": False}


def verify_lease(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0,
                 expect_operation: Optional[str] = None, expect_target: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["LEASE_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_LEASE, body):
        problems.append("LEASE_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("LEASE_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_LEASE, body):
        problems.append("LEASE_SIGNATURE_INVALID")
    for f in ("lease_id", "operation_digest", "action_digest", "target", "executor_identity", "policy_version",
              "authorization_id", "nonce"):
        if body.get(f) in (None, "", [], ()):
            problems.append(f"LEASE_UNBOUND:{f}")
    if now and body.get("expires_at") and now >= float(body["expires_at"]):
        problems.append("LEASE_EXPIRED")
    if expect_operation is not None and body.get("operation_digest") != expect_operation:
        problems.append("LEASE_OPERATION_MISMATCH")
    if expect_target is not None and body.get("target") != expect_target:
        problems.append("LEASE_TARGET_MISMATCH")
    return _res(problems)


def verify_receipt(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None,
                   expect_operation: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["RECEIPT_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_RECEIPT, body):
        problems.append("RECEIPT_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("RECEIPT_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_RECEIPT, body):
        problems.append("RECEIPT_SIGNATURE_INVALID")
    if str(body.get("effect_state", "")).upper() not in EFFECT_STATES:
        problems.append("RECEIPT_EFFECT_STATE_UNKNOWN")
    if str(body.get("effect_state", "")).upper() == "EFFECT_VERIFIED" and not body.get("observation_digest"):
        problems.append("RECEIPT_VERIFIED_WITHOUT_OBSERVATION")
    if expect_operation is not None and body.get("operation_digest") != expect_operation:
        problems.append("RECEIPT_OPERATION_MISMATCH")
    return _res(problems)


def verify_observation(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None,
                       expect_operation: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["OBSERVATION_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_OBSERVATION, body):
        problems.append("OBSERVATION_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("OBSERVATION_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_OBSERVATION, body):
        problems.append("OBSERVATION_SIGNATURE_INVALID")
    if str(body.get("verdict", "")).upper() not in OBS_VERDICTS:
        problems.append("OBSERVATION_VERDICT_UNKNOWN")
    if expect_operation is not None and body.get("operation_digest") != expect_operation:
        problems.append("OBSERVATION_OPERATION_MISMATCH")
    return _res(problems)


def verify_manifest(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["MANIFEST_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_MANIFEST, body):
        problems.append("MANIFEST_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("MANIFEST_SIGNER_NOT_PINNED")
    if pub is not None and not _verify_sig(pub, rec.get("signature", ""), D_MANIFEST, body):
        problems.append("MANIFEST_SIGNATURE_INVALID")
    for f in ("action_digest", "executor_identity", "mission_digest", "plan_digest", "policy_version", "lease_id",
              "target"):
        if body.get(f) in (None, "", [], ()):
            problems.append(f"MANIFEST_UNBOUND:{f}")
    effect = body.get("effect") or {}
    if not effect.get("effect_digest") or not effect.get("target"):
        problems.append("MANIFEST_NO_EFFECT_COMMITMENT")
    return _res(problems)


def _recompute_effect(observation: Mapping[str, Any], receipt: Mapping[str, Any]) -> str:
    obs_body = dict(observation.get("body") or {})
    rec_body = dict(receipt.get("body") or {})
    verdict = str(obs_body.get("verdict", "OBSERVED_UNKNOWN")).upper()
    if rec_body.get("result_class") == "FAILURE":
        return "NO_EFFECT"
    return {"OBSERVED_MATCH": "EFFECT_VERIFIED", "OBSERVED_MISMATCH": "EFFECT_CONTRADICTED"}.get(
        verdict, "EFFECT_UNVERIFIED")


def verify_bundle(bundle: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0) -> Dict[str, Any]:
    problems: List[str] = []
    lease = bundle.get("lease") or {}
    receipt = bundle.get("receipt") or {}
    observation = bundle.get("observation") or {}
    authorization = bundle.get("authorization") or {}
    manifest = bundle.get("manifest")
    if not lease or not receipt:
        return _res(["BUNDLE_MISSING_LEASE_OR_RECEIPT"])
    lres = verify_lease(lease, pinned_pub=pinned_pub, now=now)
    problems += lres["problems"]
    lbody = dict(lease.get("body") or {})
    problems += verify_receipt(receipt, pinned_pub=pinned_pub,
                               expect_operation=lbody.get("operation_digest"))["problems"]
    if observation:
        problems += verify_observation(observation, pinned_pub=pinned_pub,
                                       expect_operation=lbody.get("operation_digest"))["problems"]
    rbody = dict(receipt.get("body") or {})
    if rbody.get("lease_id") and lbody.get("lease_id") and rbody.get("lease_id") != lbody.get("lease_id"):
        problems.append("BUNDLE_RECEIPT_LEASE_MISMATCH")
    if rbody.get("action_digest") and lbody.get("action_digest") and rbody.get("action_digest") != lbody.get("action_digest"):
        problems.append("BUNDLE_RECEIPT_ACTION_MISMATCH")
    if authorization:
        abody = dict(authorization.get("body") or {})
        if authorization.get("digest") != _digest(D_AUTH, abody):
            problems.append("BUNDLE_AUTHORIZATION_DIGEST_MISMATCH")
        if abody.get("action_digest") and abody.get("action_digest") != lbody.get("action_digest"):
            problems.append("BUNDLE_AUTHORIZATION_ACTION_MISMATCH")
    if manifest is not None:
        problems += verify_manifest(manifest, pinned_pub=pinned_pub)["problems"]
    recomputed = _recompute_effect(observation, receipt)
    claimed = str(rbody.get("effect_state", "")).upper()
    if claimed != recomputed:
        problems.append("EFFECT_STATE_NOT_REPRODUCED")
    out = _res(problems)
    out.update({"claimed_effect_state": claimed, "recomputed_effect_state": recomputed})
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
    ap = argparse.ArgumentParser(description="clean-room verifier for CAIN Evolution 9 execution-integrity evidence")
    ap.add_argument("kind", choices=["lease", "receipt", "observation", "manifest", "bundle"])
    ap.add_argument("path")
    ap.add_argument("--pinned-pub", default=None)
    ap.add_argument("--allow-unpinned", action="store_true",
                    help="accept the signer key the artifact itself carries; the result is labelled SELF_ASSERTED")
    ap.add_argument("--now", type=float, default=0.0)
    ap.add_argument("--expect-operation", default=None)
    ap.add_argument("--expect-target", default=None)
    args = ap.parse_args(argv)
    rec = json.loads(Path(args.path).read_text())
    if args.kind == "lease":
        out = verify_lease(rec, pinned_pub=args.pinned_pub, now=args.now, expect_operation=args.expect_operation,
                           expect_target=args.expect_target)
    elif args.kind == "receipt":
        out = verify_receipt(rec, pinned_pub=args.pinned_pub, expect_operation=args.expect_operation)
    elif args.kind == "observation":
        out = verify_observation(rec, pinned_pub=args.pinned_pub, expect_operation=args.expect_operation)
    elif args.kind == "manifest":
        out = verify_manifest(rec, pinned_pub=args.pinned_pub)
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
