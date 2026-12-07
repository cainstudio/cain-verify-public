#!/usr/bin/env python3
"""cain-chain-verify — CLEAN-ROOM independent verifier for CAIN Evolution 10 execution-chain evidence.

ZERO CAIN IMPORTS. Reimplements canonical JSON, domain-separated SHA-256 digests and Ed25519 verification, and
RECOMPUTES the chain outcome verdict from the serialized evidence events alone. It never trusts the coordinator's
claimed verdict.

Usage:
  python verify.py capability <file.json> [--pinned-pub B64] [--now EPOCH] [--expect-audience A] [--expect-destination D]
  python verify.py bundle     <file.json> [--pinned-pub B64]

Exit code 0 iff the artifact verifies (bundle: the claimed verdict is reproduced from the events).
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

D_CAP = "CAIN42/EXECUTION-CHAIN/CAPABILITY/v1"
D_EVENT = "CAIN42/EXECUTION-CHAIN/EVIDENCE-EVENT/v1"
D_BUNDLE = "CAIN42/EXECUTION-CHAIN/EVIDENCE-BUNDLE/v1"
GENESIS = "0" * 64
MANDATORY = ("PROPOSAL", "AUTHORIZATION", "ADMISSION", "EXECUTOR_RECEIPT", "OBSERVATION")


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


def verify_capability(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0,
                      expect_audience: Optional[str] = None, expect_destination: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["CAPABILITY_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_CAP, body):
        problems.append("CAPABILITY_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("CAPABILITY_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_CAP, body):
        problems.append("CAPABILITY_SIGNATURE_INVALID")
    for f in ("capability_id", "chain_id", "step_id", "issuer", "subject_workload", "parent_action_digest", "audience",
              "tenant", "operation", "resource", "parameter_digest", "policy_revision", "nonce"):
        if body.get(f) in (None, "", [], ()):
            problems.append(f"CAPABILITY_UNBOUND:{f}")
    if now and body.get("expires_at") and now >= float(body["expires_at"]):
        problems.append("CAPABILITY_EXPIRED")
    if expect_audience is not None and body.get("audience") != expect_audience:
        problems.append("CAPABILITY_AUDIENCE_MISMATCH")
    if expect_destination is not None and body.get("destination") != expect_destination:
        problems.append("CAPABILITY_DESTINATION_MISMATCH")
    return _res(problems)


def recompute_verdict(bundle_body: Mapping[str, Any]) -> Dict[str, Any]:
    events = [dict(e) for e in bundle_body.get("events", [])]
    chain_id = bundle_body.get("chain_id")
    execution_id = bundle_body.get("execution_id")
    required = list(bundle_body.get("required_steps", []))
    problems: List[str] = []
    prev = GENESIS
    seen = set()
    for e in events:
        if e.get("chain_id") != chain_id or e.get("execution_id") != execution_id:
            problems.append("CROSS_CHAIN_EVENT")
        if e.get("prev_hash") != prev:
            problems.append("HASH_CHAIN_BROKEN")
        if e.get("seq") in seen:
            problems.append("DUPLICATE_EVENT_SEQ")
        seen.add(e.get("seq"))
        prev = _digest(D_EVENT, e)
    if problems:
        return {"verdict": "INVALID", "problems": problems}
    by_step: Dict[str, set] = {}
    observations: Dict[str, str] = {}
    for e in events:
        by_step.setdefault(str(e.get("step_id")), set()).add(str(e.get("kind")).upper())
        if str(e.get("kind")).upper() == "OBSERVATION":
            observations[str(e.get("step_id"))] = str((e.get("detail") or {}).get("verdict", "OBSERVED_UNKNOWN"))
    contradicted = sorted(s for s, v in observations.items() if v == "OBSERVED_MISMATCH")
    if contradicted:
        return {"verdict": "CONTRADICTED", "contradicted_steps": contradicted, "problems": []}
    if not required:
        return {"verdict": "NOT_APPLICABLE", "problems": ["NO_REQUIRED_STEPS"]}
    missing = []
    complete = 0
    for step in required:
        miss = [k for k in MANDATORY if k not in by_step.get(step, set())]
        if miss:
            missing.append({"step": step, "missing": miss})
        else:
            complete += 1
    verdict = "VERIFIED" if complete == len(required) else ("UNVERIFIED" if complete == 0 else "PARTIALLY_VERIFIED")
    return {"verdict": verdict, "required_steps": len(required), "complete_steps": complete, "missing": missing,
            "problems": []}


def verify_bundle(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["BUNDLE_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_BUNDLE, body):
        problems.append("BUNDLE_DIGEST_MISMATCH")
    recomputed = recompute_verdict(body)
    claimed = str(body.get("outcome_verdict", "")).upper()
    if claimed != recomputed["verdict"]:
        problems.append("OUTCOME_VERDICT_NOT_REPRODUCED")
    out = _res(problems)
    out.update({"claimed_verdict": claimed, "recomputed_verdict": recomputed["verdict"],
                "missing": recomputed.get("missing", [])})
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
    ap = argparse.ArgumentParser(description="clean-room verifier for CAIN Evolution 10 execution-chain evidence")
    ap.add_argument("kind", choices=["capability", "bundle"])
    ap.add_argument("path")
    ap.add_argument("--pinned-pub", default=None)
    ap.add_argument("--allow-unpinned", action="store_true",
                    help="accept the signer key the artifact itself carries; the result is labelled SELF_ASSERTED")
    ap.add_argument("--now", type=float, default=0.0)
    ap.add_argument("--expect-audience", default=None)
    ap.add_argument("--expect-destination", default=None)
    args = ap.parse_args(argv)
    rec = json.loads(Path(args.path).read_text())
    if args.kind == "capability":
        out = verify_capability(rec, pinned_pub=args.pinned_pub, now=args.now, expect_audience=args.expect_audience,
                                expect_destination=args.expect_destination)
    else:
        out = verify_bundle(rec, pinned_pub=args.pinned_pub)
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
