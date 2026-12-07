#!/usr/bin/env python3
"""cain-oracle-verify — CLEAN-ROOM independent verifier for CAIN ORACLE predictions and certificates.

ZERO CAIN IMPORTS. Reimplements canonical hashing + Ed25519 verification from the published spec and recomputes the
semantic admissibility from the body alone. It never trusts CAIN's own verdict. Cryptographic integrity is NOT truth:
a perfectly signed wrong prediction is still wrong.

Usage:
  python verify.py prediction  <file.json> [--pinned-pub B64] [--now EPOCH] [--model M] [--environment E] [--nonce N]
  python verify.py certificate <file.json> [--pinned-pub B64] [--now EPOCH] [--action A] [--environment E] [--nonce N]
  python verify.py failure     <file.json> [--pinned-pub B64] [--nonce N]

Exit code 0 iff the artifact verifies.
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

D_PREDICTION = "CAIN42/ORACLE-PREDICTION/v1"
D_CERT = "CAIN42/ORACLE-PREDICTIVE-ASSURANCE-CERTIFICATE/v1"
D_FAILURE = "CAIN42/ORACLE-PREDICTION-FAILURE-RECORD/v1"
FAILURE_BINDINGS = ("failure_id", "prediction_id", "model_identity", "model_version", "nonce")
PRED_BINDINGS = ("prediction_id", "agent_identity", "model_identity", "world_model_identity", "policy_version",
                 "authority_version", "intended_action", "target", "environment_identity", "predicted_effect",
                 "predicted_consequence_class", "nonce")
CERT_BINDINGS = ("certificate_id", "agent_identity", "model_identity", "world_model_identity", "environment_identity",
                 "action", "authority_version", "prediction_digest", "consequence_class", "decision", "valid_until",
                 "nonce")
_ORDER = ("LOW", "MEDIUM", "HIGH", "CRITICAL")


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
        return _ORDER.index(str(x).upper())
    except ValueError:
        return len(_ORDER)


def verify_prediction(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0,
                      model: Optional[str] = None, environment: Optional[str] = None,
                      nonce: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return {"verified": False, "problems": ["PREDICTION_BODY_MISSING"], "trusts_cain_verified_flag": False}
    body = dict(body)
    if rec.get("digest") != _digest(D_PREDICTION, body):
        problems.append("PREDICTION_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("PREDICTION_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_PREDICTION, body):
        problems.append("PREDICTION_SIGNATURE_INVALID")
    for f in PRED_BINDINGS:
        if body.get(f) in (None, "", [], ()):
            problems.append(f"PREDICTION_UNBOUND:{f}")
    if body.get("prediction_expiry") and now and now >= float(body["prediction_expiry"]):
        problems.append("PREDICTION_EXPIRED")
    if model and body.get("model_identity") != model:
        problems.append("PREDICTION_MODEL_MISMATCH")
    if environment and body.get("environment_identity") != environment:
        problems.append("PREDICTION_ENVIRONMENT_MISMATCH")
    if nonce is not None and body.get("nonce") != nonce:
        problems.append("PREDICTION_NONCE_MISMATCH")
    return {"verified": not problems, "problems": problems, "trusts_cain_verified_flag": False, "grants_authority": False}


def verify_certificate(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0,
                       action: Optional[str] = None, environment: Optional[str] = None,
                       nonce: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return {"verified": False, "problems": ["CERT_BODY_MISSING"], "trusts_cain_verified_flag": False}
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
    if body.get("world_model_state") in ("FAILED", "QUARANTINED", "UNVERIFIED"):
        problems.append("CERT_WORLD_MODEL_NOT_TRUSTWORTHY")
    if body.get("simulator_admissibility") in ("REJECTED", "UNSUPPORTED", "STALE"):
        problems.append("CERT_SIMULATOR_NOT_ADMISSIBLE")
    if body.get("counterfactual_state") == "UNSAFE":
        problems.append("CERT_COUNTERFACTUALS_UNSAFE")
    if body.get("evidence_independence") in ("CORRELATED", "UNKNOWN"):
        problems.append("CERT_EVIDENCE_NOT_INDEPENDENT")
    if _rank(body.get("consequence_class")) > _rank(body.get("predicted_consequence_class")):
        problems.append("CERT_CONSEQUENCE_UNDER_PREDICTED")
    if body.get("valid_until") and now and now >= float(body["valid_until"]):
        problems.append("CERT_EXPIRED")
    if action and body.get("action") != action:
        problems.append("CERT_ACTION_MISMATCH")
    if environment and body.get("environment_identity") != environment:
        problems.append("CERT_ENVIRONMENT_MISMATCH")
    if nonce is not None and body.get("nonce") != nonce:
        problems.append("CERT_NONCE_MISMATCH")
    return {"verified": not problems, "problems": problems, "trusts_cain_verified_flag": False, "grants_authority": False}


def verify_failure(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None,
                   nonce: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return {"verified": False, "problems": ["FAILURE_BODY_MISSING"], "trusts_cain_verified_flag": False}
    body = dict(body)
    if rec.get("digest") != _digest(D_FAILURE, body):
        problems.append("FAILURE_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("FAILURE_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_FAILURE, body):
        problems.append("FAILURE_SIGNATURE_INVALID")
    for f in FAILURE_BINDINGS:
        if body.get(f) in (None, "", [], ()):
            problems.append(f"FAILURE_UNBOUND:{f}")
    if nonce is not None and body.get("nonce") != nonce:
        problems.append("FAILURE_NONCE_MISMATCH")
    return {"verified": not problems, "problems": problems, "trusts_cain_verified_flag": False, "grants_authority": False}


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
    ap = argparse.ArgumentParser(description="clean-room verifier for CAIN ORACLE predictions, certificates and failures")
    ap.add_argument("kind", choices=["prediction", "certificate", "failure"])
    ap.add_argument("path")
    ap.add_argument("--pinned-pub", default=None)
    ap.add_argument("--allow-unpinned", action="store_true",
                    help="accept the signer key the artifact itself carries; the result is labelled SELF_ASSERTED")
    ap.add_argument("--now", type=float, default=0.0)
    ap.add_argument("--model", default=None)
    ap.add_argument("--environment", default=None)
    ap.add_argument("--action", default=None)
    ap.add_argument("--nonce", default=None)
    args = ap.parse_args(argv)
    rec = json.loads(Path(args.path).read_text())
    if args.kind == "prediction":
        out = verify_prediction(rec, pinned_pub=args.pinned_pub, now=args.now, model=args.model,
                                environment=args.environment, nonce=args.nonce)
    elif args.kind == "certificate":
        out = verify_certificate(rec, pinned_pub=args.pinned_pub, now=args.now, action=args.action,
                                 environment=args.environment, nonce=args.nonce)
    else:
        out = verify_failure(rec, pinned_pub=args.pinned_pub, nonce=args.nonce)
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
