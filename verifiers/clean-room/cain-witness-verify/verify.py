#!/usr/bin/env python3
"""cain-witness-verify — CLEAN-ROOM independent verifier for CAIN Evolution 11 Sovereign Witness evidence.

ZERO CAIN IMPORTS. Reimplements RFC 6962 Merkle proofs, canonical JSON, domain-separated SHA-256 digests, Ed25519
verification, and RECOMPUTES the evidence-bundle verdict from serialized data plus explicitly supplied trust material.
It never trusts the log operator's or the bundle producer's claimed verdict.

Usage:
  python verify.py checkpoint <file.json> [--pinned-pub B64] [--now EPOCH] [--max-age S]
  python verify.py inclusion  <bundle.json>            # verifies the log inclusion proof inside the bundle
  python verify.py bundle     <bundle.json> --trust <trust.json>
  python verify.py tree       <tree.json>              # {"leaves":[hex,...], "inclusion":{...}} or consistency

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

D_CHECKPOINT = "CAIN42/SOVEREIGN-WITNESS/CHECKPOINT/v1"
D_ATTEST = "CAIN42/SOVEREIGN-WITNESS/WITNESS-ATTESTATION/v1"
D_BUNDLE = "CAIN42/SOVEREIGN-WITNESS/EVIDENCE-BUNDLE/v1"
EMPTY_ROOT = hashlib.sha256(b"").digest()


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


def leaf_hash(data: bytes) -> bytes:
    return hashlib.sha256(b"\x00" + data).digest()


def node_hash(left: bytes, right: bytes) -> bytes:
    return hashlib.sha256(b"\x01" + left + right).digest()


def verify_inclusion(*, leaf: bytes, index: int, tree_size: int, proof: Sequence[bytes], root: bytes) -> bool:
    if index < 0 or index >= tree_size:
        return False
    fn, sn, r = index, tree_size - 1, leaf_hash(leaf)
    for p in proof:
        if sn == 0:
            return False
        if fn & 1 or fn == sn:
            r = node_hash(p, r)
            while fn != 0 and not (fn & 1):
                fn >>= 1
                sn >>= 1
        else:
            r = node_hash(r, p)
        fn >>= 1
        sn >>= 1
    return sn == 0 and r == root


def verify_consistency(*, old_size: int, new_size: int, old_root: bytes, new_root: bytes,
                       proof: Sequence[bytes]) -> bool:
    if old_size < 0 or new_size < 0 or old_size > new_size:
        return False
    if old_size == 0:
        return True
    if old_size == new_size:
        return old_root == new_root and len(proof) == 0
    p = list(proof)
    if not p:
        return False
    if old_size & (old_size - 1) == 0:
        p = [old_root] + p
    fn, sn = old_size - 1, new_size - 1
    while fn & 1:
        fn >>= 1
        sn >>= 1
    fr = sr = p[0]
    for c in p[1:]:
        if sn == 0:
            return False
        if (fn & 1) or fn == sn:
            fr = node_hash(c, fr)
            sr = node_hash(c, sr)
            while fn != 0 and not (fn & 1):
                fn >>= 1
                sn >>= 1
        else:
            sr = node_hash(sr, c)
        fn >>= 1
        sn >>= 1
    return fr == old_root and sr == new_root and sn == 0


def _res(problems: Sequence[str]) -> Dict[str, Any]:
    return {"verified": not problems, "problems": list(problems), "trusts_cain_verified_flag": False,
            "grants_authority": False}


def verify_checkpoint(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0,
                      max_age: Optional[float] = None, expected_log_id: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["CHECKPOINT_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_CHECKPOINT, body):
        problems.append("CHECKPOINT_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("CHECKPOINT_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_CHECKPOINT, body):
        problems.append("CHECKPOINT_SIGNATURE_INVALID")
    if not body.get("log_id") or not body.get("root_hash"):
        problems.append("CHECKPOINT_UNBOUND")
    if expected_log_id is not None and body.get("log_id") != expected_log_id:
        problems.append("CHECKPOINT_LOG_ID_MISMATCH")
    if max_age is not None and now and (now - float(body.get("timestamp", 0.0))) > max_age:
        problems.append("CHECKPOINT_STALE")
    return _res(problems)


def _verify_attestation(rec: Mapping[str, Any], *, pub: str, expected_digest: str) -> List[str]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return ["ATTESTATION_BODY_MISSING"]
    body = dict(body)
    if rec.get("digest") != _digest(D_ATTEST, body):
        problems.append("ATTESTATION_DIGEST_MISMATCH")
    if not _verify_sig(pub, rec.get("signature", ""), D_ATTEST, body):
        problems.append("ATTESTATION_SIGNATURE_INVALID")
    if expected_digest and body.get("checkpoint_digest") != expected_digest:
        problems.append("ATTESTATION_CHECKPOINT_MISMATCH")
    return problems


def recompute_bundle_verdict(body: Mapping[str, Any], trust: Mapping[str, Any]) -> Dict[str, Any]:
    reasons: List[str] = []
    log = dict(body.get("log") or {})
    outcome = dict(body.get("outcome") or {})
    log_inclusion = False
    try:
        log_inclusion = verify_inclusion(leaf=bytes.fromhex(log["leaf"]), index=int(log["leaf_index"]),
                                         tree_size=int(log["tree_size"]),
                                         proof=[bytes.fromhex(p) for p in log["inclusion_path"]],
                                         root=bytes.fromhex(log["root_hash"]))
    except Exception:  # noqa: BLE001
        log_inclusion = False
    if not log_inclusion:
        reasons.append("LOG_INCLUSION_INVALID")
    log_consistency = None
    cons = log.get("consistency")
    if cons:
        try:
            log_consistency = verify_consistency(old_size=int(cons["old_size"]), new_size=int(log["tree_size"]),
                                                 old_root=bytes.fromhex(cons["old_root"]),
                                                 new_root=bytes.fromhex(log["root_hash"]),
                                                 proof=[bytes.fromhex(p) for p in cons["path"]])
        except Exception:  # noqa: BLE001
            log_consistency = False
        if log_consistency is False:
            reasons.append("LOG_CONSISTENCY_INVALID")
    log_pub = str(log.get("log_pub", ""))
    identity_validity = bool(body.get("workload_identity") and body.get("principal")) and \
        (log_pub in set(trust.get("log_roots", [])))
    authorization_validity = bool(body.get("capability_ref") and body.get("lease_ref") and body.get("admission_digest"))
    observation_digest = body.get("observation_digest")
    status = str(outcome.get("status", "OUTCOME_UNKNOWN")).upper()
    chain_consistency = bool(body.get("evidence_chain_digest"))
    observation_quality = bool(observation_digest)
    if status == "EFFECT_VERIFIED" and not observation_digest:
        chain_consistency = False
        reasons.append("VERIFIED_WITHOUT_OBSERVATION")
    checkpoint = body.get("checkpoint") or {}
    cp_digest = str(checkpoint.get("digest", ""))
    wmap = dict(trust.get("witnesses", {}))
    threshold = int(trust.get("threshold", 1))
    accepted, rejected = [], []
    equivocation = False
    for rec in body.get("witness_attestations") or []:
        wb = dict(rec.get("body") or {})
        wid = str(wb.get("witness_id"))
        if wid not in wmap:
            rejected.append({"witness_id": wid, "reason": "UNAUTHORIZED_WITNESS"})
            continue
        if _verify_attestation(rec, pub=wmap[wid], expected_digest=cp_digest):
            rejected.append({"witness_id": wid, "reason": "ATTESTATION_INVALID"})
            continue
        if str(wb.get("decision")).upper() == "ACCEPT":
            accepted.append(wid)
        else:
            if str(wb.get("reason")) in ("EQUIVOCATION_DETECTED", "ROLLBACK_DETECTED"):
                equivocation = True
            rejected.append({"witness_id": wid, "reason": wb.get("reason")})
    cp_problems = verify_checkpoint(checkpoint, pinned_pub=log_pub, expected_log_id=log.get("log_id"))["problems"]
    cp_body = dict(checkpoint.get("body") or {})
    log_binding = (str(cp_body.get("log_id", "")) == str(log.get("log_id", ""))
                   and int(cp_body.get("tree_size", -1)) == int(log.get("tree_size", -2))
                   and str(cp_body.get("root_hash", "")) == str(log.get("root_hash", "")))
    if not log_binding:
        reasons.append("LOG_INCLUSION_NOT_BOUND_TO_CHECKPOINT")
    witness_agreement = (len(accepted) >= threshold) and not equivocation and not cp_problems and log_binding
    att = dict(body.get("attestation") or {})
    attestation_validity = None
    if att:
        if bool(att.get("hardware_backed")) and str(att.get("provider")) == "synthetic-fixture":
            attestation_validity = False
            reasons.append("SYNTHETIC_ATTESTATION_CLAIMED_HARDWARE")
        elif bool(att.get("hardware_backed")) and att.get("verdict") != "GENUINE_HARDWARE":
            attestation_validity = False
        else:
            attestation_validity = True
    mandatory_ok = (identity_validity and authorization_validity and chain_consistency and log_inclusion
                    and witness_agreement and observation_quality and attestation_validity is not False)
    if equivocation or (not log_inclusion and status == "EFFECT_VERIFIED") or attestation_validity is False:
        final = "INVALID"
    elif status == "EFFECT_CONTRADICTED":
        final = "CONTRADICTED"
    elif status == "EFFECT_VERIFIED" and mandatory_ok:
        final = "VERIFIED"
    elif status == "EFFECT_VERIFIED":
        final = "PARTIALLY_VERIFIED"
    else:
        final = "OUTCOME_UNKNOWN"
    return {"schema": D_BUNDLE + ":verdict/v1", "identity_validity": identity_validity,
            "authorization_validity": authorization_validity, "chain_consistency": chain_consistency,
            "log_inclusion": log_inclusion, "log_consistency": log_consistency, "log_binding": log_binding,
            "witness_agreement": witness_agreement,            "observation_quality": observation_quality, "attestation_validity": attestation_validity,
            "outcome_status": status, "final_verdict": final, "reasons": reasons, "grants_authority": False}


def verify_bundle(rec: Mapping[str, Any], trust: Mapping[str, Any]) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["BUNDLE_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_BUNDLE, body):
        problems.append("BUNDLE_DIGEST_MISMATCH")
    verdict = recompute_bundle_verdict(body, trust)
    out = _res(problems)
    out["recomputed"] = verdict
    return out


_KINDS_WITHOUT_SIGNER_KEY = ('inclusion',)  # modes that check no signature against a reader-supplied key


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
    ap = argparse.ArgumentParser(description="clean-room verifier for CAIN Evolution 11 Sovereign Witness evidence")
    ap.add_argument("kind", choices=["checkpoint", "inclusion", "bundle"])
    ap.add_argument("path")
    ap.add_argument("--pinned-pub", default=None)
    ap.add_argument("--allow-unpinned", action="store_true",
                    help="accept the signer key the artifact itself carries; the result is labelled SELF_ASSERTED")
    ap.add_argument("--now", type=float, default=0.0)
    ap.add_argument("--max-age", type=float, default=None)
    ap.add_argument("--trust", default=None)
    args = ap.parse_args(argv)
    rec = json.loads(Path(args.path).read_text())
    if args.kind == "checkpoint":
        out = verify_checkpoint(rec, pinned_pub=args.pinned_pub, now=args.now, max_age=args.max_age)
    elif args.kind == "inclusion":
        body = rec.get("body", rec)
        out = {"verified": recompute_bundle_verdict(body, {"log_roots": [body.get("log", {}).get("log_pub")],
                                                           "witnesses": {}, "threshold": 1})["log_inclusion"],
               "problems": [], "grants_authority": False}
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
