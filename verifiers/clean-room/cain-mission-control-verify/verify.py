#!/usr/bin/env python3
"""cain-mission-control-verify — CLEAN-ROOM independent verifier for CAIN Evolution 8 Mission Control evidence.

ZERO CAIN IMPORTS. Reimplements RFC-8785-style canonical JSON, domain-separated SHA-256 digests and Ed25519
verification, and RECOMPUTES the mission outcome verdict from the serialized criteria evidence alone. It never trusts
the supervisor's claimed verdict: a perfectly signed wrong outcome is still wrong.

Usage:
  python verify.py mission <file.json> [--pinned-pub B64] [--now EPOCH] [--expect-digest D]
  python verify.py plan    <file.json> [--pinned-pub B64] [--expect-mission-digest D] [--expect-digest D]
  python verify.py bundle  <file.json> [--pinned-pub B64] [--now EPOCH]

Exit code 0 iff the artifact verifies; for a bundle, the claimed outcome verdict must equal the recomputed verdict.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric import ed25519

D_MISSION = "CAIN42/MISSION-CONTROL/MISSION-SPEC/v1"
D_PLAN = "CAIN42/MISSION-CONTROL/MISSION-PLAN/v1"
D_EVIDENCE = "CAIN42/MISSION-CONTROL/EVIDENCE-BUNDLE/v1"

INDEPENDENT_SOURCES = frozenset({
    "TARGET_STATE", "READ_AFTER_WRITE", "SIGNED_RECEIPT", "FILE_DIFF", "CONTENT_HASH", "DB_TRANSACTION",
    "TEST_RESULT", "EXTERNAL_OPERATION_ID", "HUMAN_ACCEPTANCE", "TRUSTED_DEVICE_TELEMETRY",
    "INDEPENDENT_OBSERVATION", "REPRODUCED_OBSERVATION",
})
AGENT_CLAIM_SOURCES = frozenset({"AGENT_REPORT", "SELF_REPORT", "TOOL_HTTP_200", "LLM_ASSERTION"})
GRADES = ("VERIFIED", "PARTIALLY_VERIFIED", "UNVERIFIED", "CONTRADICTED", "NOT_APPLICABLE")
_RANK = {"NOT_APPLICABLE": 0, "UNVERIFIED": 1, "PARTIALLY_VERIFIED": 2, "VERIFIED": 3}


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


def verify_mission(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0,
                   expect_digest: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["MISSION_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_MISSION, body):
        problems.append("MISSION_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("MISSION_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_MISSION, body):
        problems.append("MISSION_SIGNATURE_INVALID")
    for f in ("mission_id", "tenant", "principal", "objective", "nonce"):
        if body.get(f) in (None, "", [], ()):
            problems.append(f"MISSION_UNBOUND:{f}")
    if not body.get("success_criteria"):
        problems.append("MISSION_NO_SUCCESS_CRITERIA")
    if not body.get("resource_scope"):
        problems.append("MISSION_SCOPE_MISSING")
    if now and body.get("expires_at") and now >= float(body["expires_at"]):
        problems.append("MISSION_EXPIRED")
    if expect_digest is not None and rec.get("digest") != expect_digest:
        problems.append("MISSION_EXPECTED_DIGEST_MISMATCH")
    return _res(problems)


def verify_plan(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None,
                expect_mission_digest: Optional[str] = None, expect_digest: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["PLAN_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_PLAN, body):
        problems.append("PLAN_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("PLAN_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_PLAN, body):
        problems.append("PLAN_SIGNATURE_INVALID")
    for f in ("plan_id", "mission_id", "mission_digest", "policy_version", "nonce"):
        if body.get(f) in (None, "", [], ()):
            problems.append(f"PLAN_UNBOUND:{f}")
    if not body.get("actions"):
        problems.append("PLAN_NO_ACTIONS")
    if expect_mission_digest is not None and body.get("mission_digest") != expect_mission_digest:
        problems.append("PLAN_MISSION_MISMATCH")
    if expect_digest is not None and rec.get("digest") != expect_digest:
        problems.append("PLAN_EXPECTED_DIGEST_MISMATCH")
    return _res(problems)


def _effective(criterion: Mapping[str, Any], e: Mapping[str, Any]) -> Tuple[str, List[str]]:
    findings: List[str] = []
    grade = str(e.get("grade", "UNVERIFIED")).upper()
    eff = grade if grade in GRADES else "UNVERIFIED"
    if eff == "VERIFIED" and str(e.get("source", "")) in AGENT_CLAIM_SOURCES:
        eff = "PARTIALLY_VERIFIED"
        findings.append("AGENT_CLAIM_NOT_INDEPENDENT")
    if eff == "VERIFIED" and bool(criterion.get("independently_observable", True)) and \
            str(e.get("source", "")) not in INDEPENDENT_SOURCES:
        eff = "PARTIALLY_VERIFIED"
        findings.append("VERIFIED_WITHOUT_INDEPENDENT_SOURCE")
    if bool(e.get("contradicts")) or grade == "CONTRADICTED":
        eff = "CONTRADICTED"
    return eff, findings


def recompute_outcome(required_criteria: Sequence[Mapping[str, Any]],
                      evidence: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    by_crit: Dict[str, Mapping[str, Any]] = {}
    for e in evidence:
        cid = str(e.get("criterion_id", ""))
        prev = by_crit.get(cid)
        if prev is None:
            by_crit[cid] = e
            continue
        # CONTRADICTED always wins; otherwise the stronger grade wins
        if bool(prev.get("contradicts")) or str(prev.get("grade", "")).upper() == "CONTRADICTED":
            continue
        if bool(e.get("contradicts")) or str(e.get("grade", "")).upper() == "CONTRADICTED":
            by_crit[cid] = e
        elif _RANK.get(str(e.get("grade", "")).upper(), 0) > _RANK.get(str(prev.get("grade", "")).upper(), 0):
            by_crit[cid] = e
    findings: List[str] = []
    per: List[Dict[str, Any]] = []
    required = [c for c in required_criteria if c.get("required", True)]
    any_contradicted = any_missing = False
    all_verified = True
    for c in required:
        cid = str(c.get("criterion_id", ""))
        e = by_crit.get(cid)
        if e is None:
            any_missing = True
            all_verified = False
            per.append({"criterion_id": cid, "grade": "NOT_PRESENT", "required": True})
            continue
        eff, f = _effective(c, e)
        findings += f
        if eff != "VERIFIED":
            all_verified = False
        if eff == "CONTRADICTED":
            any_contradicted = True
        per.append({"criterion_id": cid, "grade": eff, "required": True})
    roots = {str(by_crit[c["criterion_id"]].get("independence_root", "")) for c in required
             if c["criterion_id"] in by_crit
             and str(by_crit[c["criterion_id"]].get("source", "")) in INDEPENDENT_SOURCES}
    if len(required) >= 2 and len(roots) < 2 and all_verified:
        findings.append("EVIDENCE_NOT_INDEPENDENT")
        all_verified = False
    if any_contradicted:
        verdict = "FAILED"
    elif all_verified and required:
        verdict = "COMPLETED_VERIFIED"
    elif any_missing:
        verdict = "IN_DOUBT"
    else:
        verdict = "PARTIALLY_COMPLETE"
    return {"verdict": verdict, "required_criteria": len(required), "per_criterion": per, "findings": findings}


def verify_bundle(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["BUNDLE_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_EVIDENCE, body):
        problems.append("BUNDLE_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("BUNDLE_SIGNER_NOT_PINNED")
    if rec.get("signature") is not None and (
            not isinstance(pub, str) or not isinstance(rec.get("signature"), str) or
            not _verify_sig(pub, rec["signature"], D_EVIDENCE, body)):
        problems.append("BUNDLE_SIGNATURE_INVALID")
    for f in ("bundle_id", "mission_digest", "plan_digest"):
        if body.get(f) in (None, "", [], ()):
            problems.append(f"BUNDLE_UNBOUND:{f}")
    required = [dict(c) for c in body.get("required_criteria", []) if isinstance(c, Mapping)]
    evidence = [dict(e) for e in body.get("criteria_evidence", []) if isinstance(e, Mapping)]
    recomputed = recompute_outcome(required, evidence)
    claimed = dict(body.get("outcome") or {})
    claimed_verdict = str(claimed.get("verdict", "")).upper()
    if claimed_verdict != recomputed["verdict"]:
        problems.append("OUTCOME_VERDICT_NOT_REPRODUCED")
    if claimed_verdict == "COMPLETED_VERIFIED" and recomputed["verdict"] != "COMPLETED_VERIFIED":
        problems.append("COMPLETION_CLAIM_UNSUPPORTED")
    out = _res(problems)
    out.update({"claimed_verdict": claimed_verdict, "recomputed_verdict": recomputed["verdict"],
                "recomputed_per_criterion": recomputed["per_criterion"]})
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
    ap = argparse.ArgumentParser(description="clean-room verifier for CAIN Evolution 8 Mission Control evidence")
    ap.add_argument("kind", choices=["mission", "plan", "bundle"])
    ap.add_argument("path")
    ap.add_argument("--pinned-pub", default=None)
    ap.add_argument("--allow-unpinned", action="store_true",
                    help="accept the signer key the artifact itself carries; the result is labelled SELF_ASSERTED")
    ap.add_argument("--now", type=float, default=0.0)
    ap.add_argument("--expect-digest", default=None)
    ap.add_argument("--expect-mission-digest", default=None)
    args = ap.parse_args(argv)
    rec = json.loads(Path(args.path).read_text())
    if args.kind == "mission":
        out = verify_mission(rec, pinned_pub=args.pinned_pub, now=args.now, expect_digest=args.expect_digest)
    elif args.kind == "plan":
        out = verify_plan(rec, pinned_pub=args.pinned_pub, expect_mission_digest=args.expect_mission_digest,
                          expect_digest=args.expect_digest)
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
