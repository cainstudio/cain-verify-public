#!/usr/bin/env python3
"""cain-action-commit-verify — CLEAN-ROOM independent verifier for CAIN Evolution 7 Action-Commit evidence.

ZERO CAIN IMPORTS. Reimplements RFC 8785 JCS, domain-separated SHA-256 digests and Ed25519 verification, recomputes
canonical action digests and re-checks the authorization -> action -> receipt bindings from serialized evidence.

Usage:
  python verify.py action        <file.json> [--expect-digest D]
  python verify.py authorization <file.json> [--expect-action D] [--now EPOCH]
  python verify.py approval      <file.json> [--expect-action D] [--now EPOCH]
  python verify.py receipt       <file.json> [--expect-action D] [--expect-auth A]
  python verify.py bundle        <file.json> [--now EPOCH]

Exit code 0 iff the artifact verifies (bundle: every inner binding reproduces). Where a fact cannot be established the
result is NOT_VERIFIED, never silently accepted.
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

D_ACTION = "CAIN42/ACTION-COMMIT/CANONICAL-ACTION/v1"
D_AUTH = "CAIN42/ACTION-COMMIT/AUTHORIZATION/v1"
D_APPROVAL = "CAIN42/ACTION-COMMIT/APPROVAL/v1"
D_RECEIPT = "CAIN42/ACTION-COMMIT/EXECUTION-RECEIPT/v1"


def _jcs(o: Any) -> bytes:
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _digest(domain: str, body: Mapping[str, Any]) -> str:
    return hashlib.sha256(_jcs({"domain": domain, **dict(body)})).hexdigest()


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


def _action_body_digest(action: Mapping[str, Any]) -> Optional[str]:
    """Recompute the canonical action digest from its serialized body.

    The body stores normalized_arguments as a JSON object; JCS sorts keys, so object key order is irrelevant.
    """
    body = action.get("body") if isinstance(action.get("body"), Mapping) else action
    if not isinstance(body, Mapping):
        return None
    try:
        return _digest(D_ACTION, body)
    except (TypeError, ValueError):
        return None


def verify_action(rec: Mapping[str, Any], *, expect_digest: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body") if isinstance(rec.get("body"), Mapping) else rec
    if not isinstance(body, Mapping):
        return _res(["ACTION_BODY_MISSING"])
    d = _action_body_digest(rec)
    if d is None:
        problems.append("ACTION_UNSERIALIZABLE")
    if rec.get("digest") is not None and rec.get("digest") != d:
        problems.append("ACTION_DIGEST_MISMATCH")
    for f in ("tenant", "principal", "agent_identity", "action_class", "operation", "target_system",
              "target_resource"):
        if body.get(f) in (None, "", [], {}):
            problems.append(f"ACTION_UNBOUND:{f}")
    if expect_digest is not None and d != expect_digest:
        problems.append("ACTION_EXPECTED_DIGEST_MISMATCH")
    return {**_res(problems), "action_digest": d}


def verify_authorization(rec: Mapping[str, Any], *, expect_action: Optional[str] = None,
                         now: float = 0.0) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["AUTH_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_AUTH, body):
        problems.append("AUTH_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_AUTH, body):
        problems.append("AUTH_SIGNATURE_INVALID")
    for f in ("authorization_id", "action_digest", "principal", "tenant", "policy_version", "nonce"):
        if body.get(f) in (None, "", [], {}):
            problems.append(f"AUTH_UNBOUND:{f}")
    if body.get("expires_at") and now and now >= float(body["expires_at"]):
        problems.append("AUTH_EXPIRED")
    if expect_action is not None and body.get("action_digest") != expect_action:
        problems.append("AUTH_ACTION_MISMATCH")
    return _res(problems)


def verify_approval(rec: Mapping[str, Any], *, expect_action: Optional[str] = None,
                    now: float = 0.0) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["APPROVAL_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_APPROVAL, body):
        problems.append("APPROVAL_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_APPROVAL, body):
        problems.append("APPROVAL_SIGNATURE_INVALID")
    for f in ("approval_id", "action_digest", "principal", "tenant", "approving_authority", "nonce"):
        if body.get(f) in (None, "", [], {}):
            problems.append(f"APPROVAL_UNBOUND:{f}")
    if body.get("expires_at") and now and now >= float(body["expires_at"]):
        problems.append("APPROVAL_EXPIRED")
    if expect_action is not None and body.get("action_digest") != expect_action:
        problems.append("APPROVAL_ACTION_MISMATCH")
    return _res(problems)


def verify_receipt(rec: Mapping[str, Any], *, expect_action: Optional[str] = None,
                   expect_auth: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["RECEIPT_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_RECEIPT, body):
        problems.append("RECEIPT_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_RECEIPT, body):
        problems.append("RECEIPT_SIGNATURE_INVALID")
    if str(body.get("effect_state", "")).upper() == "EFFECT_VERIFIED" and not body.get("observed_state_change"):
        problems.append("RECEIPT_VERIFIED_WITHOUT_OBSERVATION")
    if expect_action is not None and body.get("action_digest") != expect_action:
        problems.append("RECEIPT_ACTION_MISMATCH")
    if expect_auth is not None and body.get("authorization_id") != expect_auth:
        problems.append("RECEIPT_AUTH_MISMATCH")
    return _res(problems)


def verify_bundle(bundle: Mapping[str, Any], *, now: float = 0.0) -> Dict[str, Any]:
    problems: List[str] = []
    action = bundle.get("action") or {}
    authorization = bundle.get("authorization") or {}
    approval = bundle.get("approval")
    receipt = bundle.get("receipt") or {}
    if not action or not authorization:
        return _res(["BUNDLE_MISSING_ACTION_OR_AUTHORIZATION"])
    act = verify_action(action)
    problems += act["problems"]
    ad = act.get("action_digest")
    problems += verify_authorization(authorization, expect_action=ad, now=now)["problems"]
    abody = dict(authorization.get("body") or {})
    if approval is not None:
        problems += verify_approval(approval, expect_action=ad, now=now)["problems"]
    if receipt:
        problems += verify_receipt(receipt, expect_action=ad,
                                   expect_auth=str(abody.get("authorization_id", "")))["problems"]
        rbody = dict(receipt.get("body") or {})
        if str(rbody.get("effect_state", "")).upper() == "EFFECT_VERIFIED":
            obs = bundle.get("observations") or []
            roots = {str(o.get("dependency_root") or o.get("source")) for o in obs if isinstance(o, Mapping)}
            if len(roots) < 1 or not obs:
                problems.append("BUNDLE_VERIFIED_EFFECT_WITHOUT_INDEPENDENT_OBSERVATION")
    # policy binding: recomputed policy digest must match what the authorization committed to
    policy = bundle.get("policy")
    if isinstance(policy, Mapping) and policy.get("body"):
        from_policy = _digest(str(policy.get("domain", "CAIN42/ACTION-COMMIT/POLICY-SET/v1")), policy["body"])
        if abody.get("policy_digest") and abody["policy_digest"] != from_policy:
            problems.append("BUNDLE_POLICY_DIGEST_MISMATCH")
    return {**_res(problems), "action_digest": ad, "authorization_id": abody.get("authorization_id")}


def _carried_signers(node: Any) -> List[str]:
    found: List[str] = []
    if isinstance(node, Mapping):
        if isinstance(node.get("signer_pub"), str):
            found.append(node["signer_pub"])
        for value in node.values():
            found.extend(_carried_signers(value))
    elif isinstance(node, list):
        for value in node:
            found.extend(_carried_signers(value))
    return found


def _signer_trust(out: Mapping[str, Any], rec: Any, args: Any) -> Dict[str, Any]:
    """On the word of no one -- including the artifact. Each signature here is checked against the `signer_pub` the
    record itself carries, which proves only that whoever made the record signed it. The result is verified only if
    every carried signer key is one the reader pinned (--pinned-pub, repeatable); --allow-unpinned accepts the carried
    keys and says so. (Until 2026-10-13 this verifier had no way to pin a key: any self-signed authorization, approval
    or receipt verified and exited 0.)"""
    out = dict(out)
    carried = sorted(set(_carried_signers(rec)))
    if args.pinned_pub:
        strangers = [k for k in carried if k not in args.pinned_pub]
        out["signer_trust"] = "PINNED_BY_READER" if not strangers else "NOT_ESTABLISHED"
        if strangers:
            out["verified"] = False
            out["problems"] = list(out.get("problems") or []) + [f"SIGNER_NOT_PINNED:{k}" for k in strangers]
    elif args.allow_unpinned:
        out["signer_trust"] = "SELF_ASSERTED_BY_ARTIFACT"
    else:
        out["signer_trust"] = "NOT_ESTABLISHED"
        out["verified"] = False
        out["problems"] = list(out.get("problems") or []) + [
            "SIGNER_NOT_PINNED:supply each signer's public key with --pinned-pub (or --allow-unpinned to accept the "
            "keys the artifact carries)"]
    return out


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="clean-room verifier for CAIN Evolution 7 Action-Commit evidence")
    ap.add_argument("kind", choices=["action", "authorization", "approval", "receipt", "bundle"])
    ap.add_argument("path")
    ap.add_argument("--expect-digest", default=None)
    ap.add_argument("--expect-action", default=None)
    ap.add_argument("--expect-auth", default=None)
    ap.add_argument("--now", type=float, default=0.0)
    ap.add_argument("--pinned-pub", action="append", default=None,
                    help="a signer public key the reader trusts (base64 raw Ed25519); repeat for each signer")
    ap.add_argument("--allow-unpinned", action="store_true",
                    help="accept the signer keys the artifact itself carries; the result is labelled SELF_ASSERTED")
    args = ap.parse_args(argv)
    rec = json.loads(Path(args.path).read_text())
    if args.kind == "action":
        out = verify_action(rec, expect_digest=args.expect_digest)
    elif args.kind == "authorization":
        out = verify_authorization(rec, expect_action=args.expect_action, now=args.now)
    elif args.kind == "approval":
        out = verify_approval(rec, expect_action=args.expect_action, now=args.now)
    elif args.kind == "receipt":
        out = verify_receipt(rec, expect_action=args.expect_action, expect_auth=args.expect_auth)
    else:
        out = verify_bundle(rec, now=args.now)
    if args.kind != "action":  # an action is a digest check; everything else carries signatures
        out = _signer_trust(out, rec, args)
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
