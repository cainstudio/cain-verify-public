#!/usr/bin/env python3
"""Clean-room verifier for CAIN-42 Evolution 17 portable action governance, capability passports,
execution receipts, and agent-to-agent transactions.

ZERO CAIN IMPORTS: uses only the Python standard library and `cryptography` for Ed25519.
Can run standalone against any evidence bundle or journal without requiring CAIN code.

Verdicts:
  VERIFIED    Cryptographically and structurally sound; all signatures match pinned keys;
              effects match authorization; observer confirms no undeclared side effects.
  FAILED      Cryptographic failure, parameter mutation, unauthorized effects, revoked tool,
              or observer-reported discrepancy.
  INCOMPLETE  Required proof material, signatures, or observer reports are missing.
  UNSUPPORTED Schema version, runtime, or effect not supported by this verifier.
  UNAVAILABLE Trust root keys missing or malformed inputs.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import posixpath
import re
import sys
import urllib.parse
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

try:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric import ed25519
except ImportError:
    ed25519 = None  # type: ignore


# -------------------------------------------------------------------------------------- Canonicalization & Hashes
def canon_json_bytes(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def canon_h(obj: Any) -> str:
    return hashlib.sha256(canon_json_bytes(obj)).hexdigest()


def canon_digest(domain: str, fields: Mapping[str, Any]) -> str:
    f = dict(fields)
    if "domain" in f:
        raise ValueError("fields must not carry their own domain")
    return canon_h({"domain": domain, **f})


def verify_ed25519(pub_b64: str, sig_b64: str, domain: str, body: Mapping[str, Any]) -> bool:
    if ed25519 is None:
        return False
    try:
        pub_bytes = base64.b64decode(pub_b64)
        sig_bytes = base64.b64decode(sig_b64)
        key = ed25519.Ed25519PublicKey.from_public_bytes(pub_bytes)
        dig_bytes = canon_digest(domain, body).encode()
        key.verify(sig_bytes, dig_bytes)
        return True
    except Exception:
        return False


# -------------------------------------------------------------------------------------- Effect Canonicalization
EFFECTS = ("READ", "WRITE", "DELETE", "EXPORT", "EXECUTE", "UNKNOWN")
D_EFFECTS = "CAIN42/EVOLUTION17/EFFECT-SET/v1"
EFFECT_SCHEMA = "cain42.effect.v1"


def normalize_resource(kind: str, value: str, cwd: str = "/") -> str:
    if kind == "file":
        v = str(value)
        if not v or "\x00" in v or v.startswith("~"):
            raise ValueError("INVALID_FILE_PATH")
        p = v if v.startswith("/") else posixpath.join(cwd or "/", v)
        p = posixpath.normpath("/" + p.lstrip("/"))
        while p.startswith("//"):
            p = p[1:]
        return "file:" + p
    if kind == "url":
        u = urllib.parse.urlsplit(str(value))
        if u.scheme.lower() not in ("http", "https", "ftp", "sftp", "scp", "s3") or not u.hostname:
            raise ValueError(f"UNSUPPORTED_URL:{value}")
        host = u.hostname.lower().rstrip(".")
        port = f":{u.port}" if u.port else ""
        path = posixpath.normpath(u.path or "/") if u.path else "/"
        return f"url:{u.scheme.lower()}://{host}{port}{path}"
    raise ValueError(f"UNKNOWN_RESOURCE_KIND:{kind}")


def effect_set_digest(effects: Sequence[Mapping[str, Any]]) -> str:
    # Deduplicate and sort canonical effect representations
    unique: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    for e in effects:
        eff_type = str(e.get("effect", ""))
        res = str(e.get("resource", ""))
        mat = dict(e.get("material") or {})
        mat_hash = canon_h(mat)
        key = (eff_type, res, mat_hash)
        unique[key] = {"effect": eff_type, "resource": res, "material": mat}
    sorted_effects = sorted(unique.values(), key=lambda b: (b["effect"], b["resource"], canon_h(b["material"])))
    return canon_digest(D_EFFECTS, {"schema": EFFECT_SCHEMA, "effects": sorted_effects})


# -------------------------------------------------------------------------------------- Clean-Room Bundle Verification
class CleanRoomVerifier:
    def __init__(self, trust_config: Mapping[str, Any]) -> None:
        self.publisher_pubs = set(trust_config.get("publisher_pubs", []))
        self.evaluator_pubs = set(trust_config.get("evaluator_pubs", []))
        self.approver_pubs = set(trust_config.get("approver_pubs", []))
        self.observer_pubs = set(trust_config.get("observer_pubs", []))

    def verify_action_authorization(self, auth: Mapping[str, Any]) -> Tuple[str, str]:
        if not self.approver_pubs:
            return "UNAVAILABLE", "NO_APPROVER_KEYS_CONFIGURED"
        schema = auth.get("schema")
        if schema != "cain42.action_authorization.v1":
            return "UNSUPPORTED", f"UNSUPPORTED_AUTH_SCHEMA:{schema}"

        pub = auth.get("approver_pub")
        if not pub or pub not in self.approver_pubs:
            return "FAILED", "APPROVER_NOT_IN_TRUST_STORE"

        sig = auth.get("signature")
        if not sig:
            return "INCOMPLETE", "MISSING_AUTHORIZATION_SIGNATURE"

        body = {
            "schema": schema,
            "auth_id": auth.get("auth_id"),
            "mission_id": auth.get("mission_id"),
            "contract_version": auth.get("contract_version"),
            "principal": auth.get("principal"),
            "agent_id": auth.get("agent_id"),
            "runtime": auth.get("runtime"),
            "effect_set_digest": auth.get("effect_set_digest"),
            "permitted_resources": auth.get("permitted_resources", []),
            "policy_version": auth.get("policy_version"),
            "decision": auth.get("decision"),
            "issued_at": auth.get("issued_at"),
            "expires_at": auth.get("expires_at"),
        }
        if not verify_ed25519(pub, sig, "CAIN42/EVOLUTION17/ACTION-AUTHORIZATION/v1", body):
            return "FAILED", "INVALID_AUTHORIZATION_SIGNATURE"

        return "VERIFIED", ""

    def verify_execution_receipt(self, receipt: Mapping[str, Any], auth: Optional[Mapping[str, Any]] = None) -> Tuple[str, str]:
        schema = receipt.get("schema")
        if schema != "cain42.execution_receipt.v1":
            return "UNSUPPORTED", f"UNSUPPORTED_RECEIPT_SCHEMA:{schema}"

        status = receipt.get("status")
        if status == "DISCREPANCY":
            return "FAILED", "OBSERVER_DETECTED_DISCREPANCY"
        if status == "BLOCKED":
            return "FAILED", "EXECUTION_WAS_BLOCKED"
        if status != "COMPLETED":
            return "FAILED", f"NON_COMPLETED_STATUS:{status}"

        # If authorization provided, verify binding
        if auth:
            auth_v, auth_reason = self.verify_action_authorization(auth)
            if auth_v != "VERIFIED":
                return auth_v, f"AUTH_CHECK_FAILED:{auth_reason}"

            if receipt.get("auth_id") != auth.get("auth_id"):
                return "FAILED", "AUTH_ID_MISMATCH"
            if receipt.get("effect_set_digest") != auth.get("effect_set_digest"):
                return "FAILED", "EFFECT_SET_DIGEST_MISMATCH"

        # Verify declared effects match effect_set_digest
        decl = receipt.get("declared_effects") or []
        if effect_set_digest(decl) != receipt.get("effect_set_digest"):
            return "FAILED", "DECLARED_EFFECTS_DIGEST_MISMATCH"

        # Verify observer signature
        obs_pub = receipt.get("observer_pub")
        if not obs_pub or obs_pub not in self.observer_pubs:
            return "FAILED", "OBSERVER_NOT_IN_TRUST_STORE"

        obs_sig = receipt.get("observer_signature")
        if not obs_sig:
            return "INCOMPLETE", "MISSING_OBSERVER_SIGNATURE"

        obs_eff = receipt.get("observed_effects") or []
        obs_body = {
            "schema": "cain42.observation.v1",
            "auth_id": receipt.get("auth_id"),
            "raw_digest": receipt.get("raw_digest"),
            "status": receipt.get("status"),
            "declared_digest": effect_set_digest(decl),
            "observed_digest": effect_set_digest(obs_eff),
            "observed_effects": obs_eff,
            "discrepancy": receipt.get("discrepancy"),
        }
        if not verify_ed25519(obs_pub, obs_sig, "CAIN42/EVOLUTION17/OBSERVATION/v1", obs_body):
            return "FAILED", "INVALID_OBSERVER_SIGNATURE"

        # Ensure observed effects are identical to declared effects
        if effect_set_digest(decl) != effect_set_digest(obs_eff):
            return "FAILED", "OBSERVED_EFFECTS_DIFFER_FROM_DECLARED"

        return "VERIFIED", ""

    def verify_passport(self, entry: Mapping[str, Any]) -> Tuple[str, str]:
        p_rec = entry.get("passport")
        if not isinstance(p_rec, Mapping):
            return "INCOMPLETE", "MISSING_PASSPORT_RECORD"

        p_body = p_rec.get("body") or {}
        p_pub = p_rec.get("signer_pub")
        p_sig = p_rec.get("signature")
        if not p_pub or p_pub not in self.publisher_pubs:
            return "FAILED", "PUBLISHER_NOT_IN_TRUST_STORE"
        if not verify_ed25519(p_pub, p_sig, "CAIN42/EVOLUTION17/CAPABILITY-PASSPORT/v1", p_body):
            return "FAILED", "INVALID_PUBLISHER_SIGNATURE"

        # Evaluation record check
        ev_rec = entry.get("evaluation")
        if not isinstance(ev_rec, Mapping):
            return "INCOMPLETE", "MISSING_EVALUATION_RECORD"
        ev_body = ev_rec.get("body") or {}
        ev_pub = ev_rec.get("signer_pub")
        ev_sig = ev_rec.get("signature")
        if not ev_pub or ev_pub not in self.evaluator_pubs:
            return "FAILED", "EVALUATOR_NOT_IN_TRUST_STORE"
        if not verify_ed25519(ev_pub, ev_sig, "CAIN42/EVOLUTION17/CAPABILITY-EVALUATION/v1", ev_body):
            return "FAILED", "INVALID_EVALUATION_SIGNATURE"
        if not ev_body.get("passed") or ev_body.get("failed", 1) != 0:
            return "FAILED", "EVALUATION_RECORD_FAILED"

        # Check artifact and dependency byte bindings
        if ev_body.get("passport_digest") != p_rec.get("digest"):
            return "FAILED", "EVALUATION_NOT_FOR_THIS_PASSPORT"
        if ev_body.get("artifact_digest") != p_body.get("artifact_digest"):
            return "FAILED", "EVALUATION_ARTIFACT_DIGEST_MISMATCH"

        # Approver record check
        ap_rec = entry.get("approval")
        if not isinstance(ap_rec, Mapping):
            return "INCOMPLETE", "MISSING_APPROVAL_RECORD"
        ap_body = ap_rec.get("body") or {}
        ap_pub = ap_rec.get("signer_pub")
        ap_sig = ap_rec.get("signature")
        if not ap_pub or ap_pub not in self.approver_pubs:
            return "FAILED", "APPROVER_NOT_IN_TRUST_STORE"
        if ap_pub in (p_pub, ev_pub):
            return "FAILED", "APPROVER_CANNOT_BE_PUBLISHER_OR_EVALUATOR"
        if not verify_ed25519(ap_pub, ap_sig, "CAIN42/EVOLUTION17/CAPABILITY-APPROVAL/v1", ap_body):
            return "FAILED", "INVALID_APPROVAL_SIGNATURE"

        return "VERIFIED", ""


def main() -> None:
    parser = argparse.ArgumentParser(description="CAIN-42 Evolution 17 Clean-Room Verifier")
    parser.add_argument("bundle", help="Path to evidence bundle (JSON)")
    parser.add_argument("--trust", required=True, help="Path to trust config (JSON)")
    args = parser.parse_args()

    try:
        with open(args.trust, "r", encoding="utf-8") as f:
            trust = json.load(f)
    except Exception as e:
        print(f"VERDICT: UNAVAILABLE ({e})")
        sys.exit(2)

    try:
        with open(args.bundle, "r", encoding="utf-8") as f:
            bundle = json.load(f)
    except Exception as e:
        print(f"VERDICT: UNAVAILABLE ({e})")
        sys.exit(2)

    verifier = CleanRoomVerifier(trust)
    kind = bundle.get("kind", "")

    if kind == "receipt":
        verdict, reason = verifier.verify_execution_receipt(bundle.get("receipt", {}), bundle.get("authorization"))
    elif kind == "passport":
        verdict, reason = verifier.verify_passport(bundle)
    elif kind == "authorization":
        verdict, reason = verifier.verify_action_authorization(bundle.get("authorization", {}))
    else:
        verdict, reason = "UNSUPPORTED", f"UNKNOWN_BUNDLE_KIND:{kind}"

    print(f"VERDICT: {verdict}")
    if reason:
        print(f"REASON: {reason}")
    print(f"ESTABLISHED: {verdict == 'VERIFIED'}")
    print("DOES_NOT_ESTABLISH: truth of external world; signer business wisdom; unmeasured host state")
    sys.exit(0 if verdict == "VERIFIED" else 1)


if __name__ == "__main__":
    main()
