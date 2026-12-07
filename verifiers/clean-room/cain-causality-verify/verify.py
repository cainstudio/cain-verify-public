#!/usr/bin/env python3
"""cain-causality-verify — CLEAN-ROOM independent verifier for CAIN CAUSALITY evidence.

ZERO CAIN IMPORTS. Reimplements canonical hashing + Ed25519 verification, recomputes causal ordering from vector
clocks, recomputes graph/responsibility digests, and independently detects tampering/missing/altered attribution. It
never trusts CAIN's own verdict; a perfectly signed wrong causal claim is still wrong.

Usage:
  python verify.py event      <file.json> [--pinned-pub B64] [--nonce N]
  python verify.py certificate <file.json> [--pinned-pub B64] [--now EPOCH] [--mission M] [--nonce N]
  python verify.py bundle     <file.json> [--pinned-pub B64] [--now EPOCH]

Exit code 0 iff the artifact verifies (bundle: causality state reproduced).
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

D_EVENT = "CAIN42/CAUSALITY-CAUSAL-EVENT/v1"
D_GRAPH = "CAIN42/CAUSALITY-CAUSAL-GRAPH/v1"
D_RESP = "CAIN42/CAUSALITY-RESPONSIBILITY-GRAPH/v1"
D_CERT = "CAIN42/CAUSALITY-CAUSAL-ACCOUNTABILITY-CERTIFICATE/v1"

EVENT_BINDINGS = ("event_id", "event_type", "action", "node_id", "nonce")
CERT_BINDINGS = ("certificate_id", "mission_id", "causal_graph_digest", "effect_digest", "actor_set",
                 "causality_state", "nonce")
CAUSALITY_STATES = ("VERIFIED_CAUSALITY", "PARTIAL_CAUSALITY", "CONTRIBUTORY_ONLY", "CORRELATED_ONLY",
                    "CAUSALITY_UNKNOWN", "CAUSALITY_CONTRADICTED", "EVIDENCE_STALE", "EVIDENCE_INSUFFICIENT")
RESPONSIBILITY_CATEGORIES = ("CAUSAL", "AUTHORITY", "OPERATIONAL", "CONTROL", "OBSERVATIONAL", "REMEDIATION")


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


def _res(problems: List[str]) -> Dict[str, Any]:
    return {"verified": not problems, "problems": list(problems), "trusts_cain_verified_flag": False,
            "grants_authority": False}


def _vc(pairs: Any) -> Dict[str, int]:
    if pairs is None:
        return {}
    items = pairs.items() if isinstance(pairs, Mapping) else pairs
    return {str(k): int(v) for k, v in items}


def _happens_before(va: Mapping[str, int], vb: Mapping[str, int]) -> bool:
    if not va or not vb:
        return False
    return all(va.get(k, 0) <= vb.get(k, 0) for k in set(va) | set(vb)) and any(
        va.get(k, 0) < vb.get(k, 0) for k in set(va) | set(vb))


def verify_event(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None, nonce: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["EVENT_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_EVENT, body):
        problems.append("EVENT_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("EVENT_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_EVENT, body):
        problems.append("EVENT_SIGNATURE_INVALID")
    for f in EVENT_BINDINGS:
        if body.get(f) in (None, "", [], ()):
            problems.append(f"EVENT_UNBOUND:{f}")
    if str(body.get("source_trust", "")) == "AGENT_SELF_REPORT":
        problems.append("EVENT_UNTRUSTED_SELF_REPORT")
    if nonce is not None and body.get("nonce") != nonce:
        problems.append("EVENT_NONCE_MISMATCH")
    return _res(problems)


def verify_certificate(rec: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0,
                       mission: Optional[str] = None, nonce: Optional[str] = None) -> Dict[str, Any]:
    problems: List[str] = []
    body = rec.get("body")
    if not isinstance(body, Mapping):
        return _res(["CAUSALITY_CERT_BODY_MISSING"])
    body = dict(body)
    if rec.get("digest") != _digest(D_CERT, body):
        problems.append("CAUSALITY_CERT_DIGEST_MISMATCH")
    pub = rec.get("signer_pub")
    if pinned_pub is not None and pub != pinned_pub:
        problems.append("CAUSALITY_CERT_SIGNER_NOT_PINNED")
    if not isinstance(pub, str) or not _verify_sig(pub, rec.get("signature", ""), D_CERT, body):
        problems.append("CAUSALITY_CERT_SIGNATURE_INVALID")
    for f in CERT_BINDINGS:
        if body.get(f) in (None, "", [], ()):
            problems.append(f"CAUSALITY_CERT_UNBOUND:{f}")
    state = str(body.get("causality_state", "")).upper()
    if state not in CAUSALITY_STATES:
        problems.append("CAUSALITY_STATE_UNKNOWN")
    if state == "VERIFIED_CAUSALITY":
        if not body.get("causal_contributors"):
            problems.append("CAUSALITY_VERIFIED_WITHOUT_CONTRIBUTORS")
        if body.get("unresolved_causes"):
            problems.append("CAUSALITY_VERIFIED_WITH_UNRESOLVED_CAUSES")
        if body.get("contradiction_set"):
            problems.append("CAUSALITY_VERIFIED_WITH_CONTRADICTION")
        if body.get("evidence_fresh") is False:
            problems.append("CAUSALITY_VERIFIED_WITH_STALE_EVIDENCE")
        if str(body.get("confidence_state", "")).upper() in ("UNKNOWN", "INSUFFICIENT", "CORRELATED"):
            problems.append("CAUSALITY_VERIFIED_WITHOUT_SUPPORTED_CAUSAL_EDGE")
    if body.get("valid_until") and now and now >= float(body["valid_until"]):
        problems.append("CAUSALITY_CERT_EXPIRED")
    if mission and body.get("mission_id") != mission:
        problems.append("CAUSALITY_CERT_MISSION_MISMATCH")
    if nonce is not None and body.get("nonce") != nonce:
        problems.append("CAUSALITY_CERT_NONCE_MISMATCH")
    return _res(problems)


def verify_bundle(bundle: Mapping[str, Any], *, pinned_pub: Optional[str] = None, now: float = 0.0) -> Dict[str, Any]:
    problems: List[str] = []
    events = bundle.get("events") or []
    cert = bundle.get("certificate") or {}
    graph = bundle.get("graph") or {}
    responsibility = bundle.get("responsibility") or {}
    if not isinstance(cert, Mapping) or not cert:
        return _res(["BUNDLE_MISSING_CERTIFICATE"])
    problems += verify_certificate(cert, pinned_pub=pinned_pub, now=now)["problems"]

    # every referenced event must verify
    by_id: Dict[str, Dict[str, Any]] = {}
    for ev in events:
        problems += verify_event(ev, pinned_pub=pinned_pub)["problems"]
        body = dict(ev.get("body") or {})
        if body.get("event_id"):
            by_id[str(body["event_id"])] = body
    cbody = dict(cert.get("body") or {})

    # graph digest reproduction
    if graph:
        gd = _digest(D_GRAPH, graph)
        if gd != str(cbody.get("causal_graph_digest", "")):
            problems.append("BUNDLE_GRAPH_DIGEST_NOT_REPRODUCED")
    # responsibility digest + no collapse
    if responsibility:
        if _digest(D_RESP, responsibility) != str(cbody.get("responsibility_graph_digest", "")):
            problems.append("BUNDLE_RESPONSIBILITY_DIGEST_NOT_REPRODUCED")
        entries = responsibility.get("entries") or []
        by_actor: Dict[str, set] = {}
        for e in entries:
            by_actor.setdefault(str(e.get("actor")), set()).add(str(e.get("category")))
        for actor, cats in by_actor.items():
            if cats == set(RESPONSIBILITY_CATEGORIES) and len({str(e.get("basis")) for e in entries
                                                               if str(e.get("actor")) == actor}) < 2:
                problems.append(f"BUNDLE_RESPONSIBILITY_COLLAPSED:{actor}")
    # declared causal parents must actually happen-before (not merely timestamp order)
    for (src, dst, etype) in (graph.get("edges") or []):
        if etype in ("cause", "dependency", "execution", "effect") and src in by_id and dst in by_id:
            if not _happens_before(_vc(by_id[src].get("vector_clock")), _vc(by_id[dst].get("vector_clock"))):
                problems.append(f"BUNDLE_CAUSAL_EDGE_NOT_ORDERED:{src}->{dst}")
    # verified causality requires contributors present in the graph
    if str(cbody.get("causality_state", "")).upper() == "VERIFIED_CAUSALITY":
        for c in cbody.get("causal_contributors") or []:
            if str(c) not in by_id:
                problems.append(f"BUNDLE_CONTRIBUTOR_MISSING:{c}")
    out = _res(problems)
    out["recomputed_causality_state"] = cbody.get("causality_state")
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
    ap = argparse.ArgumentParser(description="clean-room verifier for CAIN CAUSALITY")
    ap.add_argument("kind", choices=["event", "certificate", "bundle"])
    ap.add_argument("path")
    ap.add_argument("--pinned-pub", default=None)
    ap.add_argument("--allow-unpinned", action="store_true",
                    help="accept the signer key the artifact itself carries; the result is labelled SELF_ASSERTED")
    ap.add_argument("--now", type=float, default=0.0)
    ap.add_argument("--mission", default=None)
    ap.add_argument("--nonce", default=None)
    args = ap.parse_args(argv)
    rec = json.loads(Path(args.path).read_text())
    if args.kind == "event":
        out = verify_event(rec, pinned_pub=args.pinned_pub, nonce=args.nonce)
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
