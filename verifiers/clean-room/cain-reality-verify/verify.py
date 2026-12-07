#!/usr/bin/env python3
"""cain-reality-verify — CLEAN-ROOM independent verifier for CAIN REALITY snapshots, expected states and ground-truth.

ZERO CAIN IMPORTS. Reimplements canonical hashing + Ed25519 verification and RECOMPUTES the reconciliation from the
serialized bundle alone. It never trusts CAIN's own verdict; a perfectly signed false ground truth is still false.

Usage:
  python verify.py snapshot    <file.json> [--pinned-pub B64] [--now EPOCH] [--nonce N]
  python verify.py expected    <file.json> [--pinned-pub B64] [--nonce N]
  python verify.py certificate <file.json> [--pinned-pub B64] [--now EPOCH] [--mission M] [--nonce N]
  python verify.py bundle      <file.json> [--pinned-pub B64] [--now EPOCH]

Exit code 0 iff the artifact verifies (bundle: verdict reproduced and not contradicted).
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

D_SNAPSHOT = "CAIN42/REALITY-EXTERNAL-STATE-SNAPSHOT/v1"
D_EXPECTED = "CAIN42/REALITY-EXPECTED-STATE/v1"
D_GT = "CAIN42/REALITY-GROUND-TRUTH-CERTIFICATE/v1"

SNAP_BINDINGS = ("state_id", "environment_id", "nonce")
EXPECTED_BINDINGS = ("expected_id", "mission_id", "environment_id", "nonce")
GT_BINDINGS = ("certificate_id", "mission_id", "environment_id", "authority_version", "effect_fingerprint",
               "expected_state_digest", "observed_state_digest", "external_source_id", "observer_identity",
               "reconciliation_verdict", "ground_truth_verdict", "nonce")
GT_VERDICTS = ("VERIFIED_GROUND_TRUTH", "PARTIAL_GROUND_TRUTH", "CONTRADICTED", "UNKNOWN", "STALE", "UNAVAILABLE")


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


def _res(problems: Sequence[str]) -> Dict[str, Any]:
    return {"verified": not problems, "problems": list(problems), "trusts_cain_verified_flag": False,
            "grants_authority": False}


def verify_snapshot(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0,
                    nonce: Optional[str] = None, max_age_s: Optional[float] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["SNAPSHOT_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_SNAPSHOT, body):
        problems.append("SNAPSHOT_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("SNAPSHOT_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_SNAPSHOT, body):
        problems.append("SNAPSHOT_SIGNATURE_INVALID")
    for f in SNAP_BINDINGS:
        if body.get(f) in (None, "", [], ()):
            problems.append(f"SNAPSHOT_UNBOUND:{f}")
    src = body.get("source") or {}
    if not src.get("source_id") or not src.get("trust_class"):
        problems.append("SNAPSHOT_UNBOUND:source")
    if body.get("integrity_ok") is False:
        problems.append("SNAPSHOT_INTEGRITY_FAILED")
    if max_age_s is not None and now and body.get("timestamp") and now - float(body["timestamp"]) > max_age_s:
        problems.append("SNAPSHOT_STALE")
    if nonce is not None and body.get("nonce") != nonce:
        problems.append("SNAPSHOT_NONCE_MISMATCH")
    return _res(problems)


def verify_expected(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None,
                    nonce: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["EXPECTED_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_EXPECTED, body):
        problems.append("EXPECTED_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("EXPECTED_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_EXPECTED, body):
        problems.append("EXPECTED_SIGNATURE_INVALID")
    for f in EXPECTED_BINDINGS:
        if body.get(f) in (None, "", [], ()):
            problems.append(f"EXPECTED_UNBOUND:{f}")
    if str(body.get("source")) not in ("CONTRACT", "EFFECT_CONTRACT", "POLICY"):
        problems.append("EXPECTED_SOURCE_NOT_AUTHORIZED")
    if nonce is not None and body.get("nonce") != nonce:
        problems.append("EXPECTED_NONCE_MISMATCH")
    return _res(problems)


def verify_certificate(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0,
                       mission: Optional[str] = None, nonce: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["GT_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_GT, body):
        problems.append("GT_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("GT_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_GT, body):
        problems.append("GT_SIGNATURE_INVALID")
    for f in GT_BINDINGS:
        if body.get(f) in (None, "", [], ()):
            problems.append(f"GT_UNBOUND:{f}")
    verdict = str(body.get("ground_truth_verdict", "")).upper()
    if verdict not in GT_VERDICTS:
        problems.append("GT_VERDICT_UNKNOWN")
    if verdict == "VERIFIED_GROUND_TRUTH":
        if str(body.get("reconciliation_verdict", "")).upper() != "MATCH":
            problems.append("GT_VERIFIED_WITHOUT_MATCH")
        if str(body.get("causal_status", "")).upper() in ("CONTRADICTED", "UNKNOWN"):
            problems.append("GT_VERIFIED_WITH_UNSAFE_CAUSAL")
        if int(body.get("evidence_roots", 0)) < int(body.get("required_independent", 1)):
            problems.append("GT_VERIFIED_WITHOUT_INDEPENDENT_EVIDENCE")
    if body.get("valid_until") and now and now >= float(body["valid_until"]):
        problems.append("GT_EXPIRED")
    if mission and body.get("mission_id") != mission:
        problems.append("GT_MISSION_MISMATCH")
    if nonce is not None and body.get("nonce") != nonce:
        problems.append("GT_NONCE_MISMATCH")
    return _res(problems)


def _rule_match(rule: str, expected: Any, observed: Any) -> bool:
    r = str(rule or "exact").lower()
    if r == "exact":
        return str(expected) == str(observed)
    if r == "prefix":
        return str(observed).startswith(str(expected))
    if r == "contains":
        return str(expected) in str(observed)
    if r == "present":
        return observed not in (None, "")
    return str(expected) == str(observed)


def recompute_reconciliation(expected: Mapping[str, Any], observed: Mapping[str, Any],
                             rules: Mapping[str, Any]) -> Dict[str, Any]:
    matched = mismatched = missing = 0
    fields = []
    for k, ev in expected.items():
        if k not in observed:
            fields.append({"field": k, "result": "MISSING"}); missing += 1; continue
        ok = _rule_match(rules.get(k, "exact"), ev, observed[k])
        fields.append({"field": k, "result": "MATCH" if ok else "MISMATCH", "expected": ev, "observed": observed[k]})
        matched += 1 if ok else 0
        mismatched += 0 if ok else 1
    if mismatched:
        verdict = "MISMATCH"
    elif matched and missing:
        verdict = "PARTIAL_MATCH"
    elif matched and not missing:
        verdict = "MATCH"
    else:
        verdict = "UNKNOWN"
    return {"verdict": verdict, "fields": fields}


def _derive_gt(recon: str, causal: str, roots: int, required: int) -> str:
    recon, causal = recon.upper(), causal.upper()
    if recon in ("CONTRADICTED", "MISMATCH"):
        return "CONTRADICTED"
    if recon == "STALE":
        return "STALE"
    if recon == "UNAVAILABLE":
        return "UNAVAILABLE"
    if recon == "UNKNOWN" or causal in ("CONTRADICTED", "UNKNOWN"):
        return "UNKNOWN"
    if recon == "PARTIAL_MATCH":
        return "PARTIAL_GROUND_TRUTH"
    if recon == "MATCH":
        if causal in ("CAUSALLY_AMBIGUOUS", "TEMPORALLY_CORRELATED") or int(roots) < int(required):
            return "PARTIAL_GROUND_TRUTH"
        return "VERIFIED_GROUND_TRUTH"
    return "UNKNOWN"


def verify_bundle(bundle: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0) -> Dict[str, Any]:
    problems: List[str] = []
    expected = bundle.get("expected") or {}
    observed = bundle.get("observed") or {}
    rules = bundle.get("rules") or {}
    cert = bundle.get("certificate") or {}
    if not isinstance(cert, Mapping) or not cert:
        return _res(["BUNDLE_MISSING_CERTIFICATE"])
    problems += verify_certificate(cert, pinned_pub=pinned_pub, now=now)["problems"]
    recon = recompute_reconciliation(expected, observed, rules)
    cbody = dict(cert.get("body") or {})
    if recon["verdict"] != str(cbody.get("reconciliation_verdict", "")).upper():
        problems.append("BUNDLE_RECONCILIATION_NOT_REPRODUCED")
    derived = _derive_gt(recon["verdict"], cbody.get("causal_status", "UNKNOWN"),
                         int(cbody.get("evidence_roots", 0)), int(cbody.get("required_independent", 1)))
    if derived != str(cbody.get("ground_truth_verdict", "")).upper():
        problems.append("BUNDLE_GROUND_TRUTH_NOT_REPRODUCED")
    out = _res(problems)
    out["recomputed_reconciliation"] = recon["verdict"]
    out["recomputed_ground_truth"] = derived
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
    ap = argparse.ArgumentParser(description="clean-room verifier for CAIN REALITY")
    ap.add_argument("kind", choices=["snapshot", "expected", "certificate", "bundle"])
    ap.add_argument("path")
    ap.add_argument("--pinned-pub", default=None)
    ap.add_argument("--allow-unpinned", action="store_true",
                    help="accept the signer key the artifact itself carries; the result is labelled SELF_ASSERTED")
    ap.add_argument("--now", type=float, default=0.0)
    ap.add_argument("--mission", default=None)
    ap.add_argument("--nonce", default=None)
    args = ap.parse_args(argv)
    rec = json.loads(Path(args.path).read_text())
    if args.kind == "snapshot":
        out = verify_snapshot(rec, pinned_pub=args.pinned_pub, now=args.now, nonce=args.nonce)
    elif args.kind == "expected":
        out = verify_expected(rec, pinned_pub=args.pinned_pub, nonce=args.nonce)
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
