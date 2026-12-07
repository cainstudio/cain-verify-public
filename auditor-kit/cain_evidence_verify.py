#!/usr/bin/env python3
"""Standalone CAIN-52 evidence verifier. Imports NOTHING from CAIN.

    python3 cain_evidence_verify.py verify bundle.json --pins pins.json
    python3 cain_evidence_verify.py inspect bundle.json
    python3 cain_evidence_verify.py merkle-demo

Exit codes: 0 VALID, 2 INVALID, 3 UNVERIFIABLE, 4 DISPUTED, 5 REVOKED, 6 INCOMPLETE.
Requires Python 3 and `cryptography`.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
from pathlib import Path

D_EVIDENCE = "CAIN52/EVIDENCE/v1"
D_STH = "CAIN52/SIGNED-TREE-HEAD/v1"
D_RECEIPT = "CAIN52/WITNESS-RECEIPT/v1"
EMPTY = hashlib.sha256(b"").digest()
CODE = {"VALID": 0, "INVALID": 2, "UNVERIFIABLE": 3, "DISPUTED": 4, "REVOKED": 5, "INCOMPLETE": 6}


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def leaf(d):
    return hashlib.sha256(b"\x00" + d).digest()


def node(l, r):
    return hashlib.sha256(b"\x01" + l + r).digest()


def split(n):
    k = 1
    while k * 2 < n:
        k *= 2
    return k


def subtree(ls):
    if not ls:
        return EMPTY
    if len(ls) == 1:
        return ls[0]
    k = split(len(ls))
    return node(subtree(ls[:k]), subtree(ls[k:]))


def root(ls):
    return subtree(list(ls))


def verify_inclusion(lf, index, size, proof, rh):
    if size <= 0 or not (0 <= index < size):
        return False
    r, fn, sn = lf, index, size - 1
    for p in proof:
        if len(p) != 32 or sn == 0:
            return False
        if fn & 1 or fn == sn:
            r = node(p, r)
            while not (fn & 1) and fn != 0:
                fn >>= 1
                sn >>= 1
        else:
            r = node(r, p)
        fn >>= 1
        sn >>= 1
    return sn == 0 and r == rh


def verify_consistency(m, n, proof, rm, rn):
    if m > n or m < 0:
        return False
    if m == n:
        return not proof and rm == rn
    if m == 0:
        return True
    proof = list(proof)
    if not proof:
        return False
    fn, sn = m - 1, n - 1
    while fn & 1:
        fn >>= 1
        sn >>= 1
    if fn == 0:
        fr = sr = rm
    else:
        fr = sr = proof.pop(0)
    for c in proof:
        if sn == 0:
            return False
        if (fn & 1) or (fn == sn):
            fr = node(c, fr)
            sr = node(c, sr)
            while not (fn & 1) and fn != 0:
                fn >>= 1
                sn >>= 1
        else:
            sr = node(sr, c)
        fn >>= 1
        sn >>= 1
    return fr == rm and sr == rn


def sig_ok(pub_b64, sig_b64, domain, fields):
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        digest = hashlib.sha256(canon({"domain": domain, **fields})).digest()
        Ed25519PublicKey.from_public_bytes(base64.b64decode(pub_b64)).verify(
            base64.b64decode(sig_b64), digest)
        return True
    except InvalidSignature:
        return False
    except Exception:  # noqa: BLE001
        return False


def verify(bundle, pins):
    problems, dims = [], {}
    if bundle.get("schema") != "cain52.evidence-bundle.v1":
        problems.append("INVALID:SCHEMA")
    pp = str(pins.get("producer") or "")
    lp = str(pins.get("log") or "")
    wk = {str(k): str(v) for k, v in (pins.get("witnesses") or {}).items()}
    if not (pp and lp and wk):
        problems.append("UNVERIFIABLE:PINS_REQUIRED")
    keys = bundle.get("keys") or {}
    if pp and keys.get("producer") and keys["producer"] != pp:
        problems.append("INVALID:PRODUCER_KEY_SUBSTITUTION")
    if lp and keys.get("log") and keys["log"] != lp:
        problems.append("INVALID:LOG_KEY_SUBSTITUTION")
    revoked = {str(r.get("public_key")) for r in bundle.get("revoked_keys") or []}
    if pp in revoked:
        problems.append("REVOKED:PRODUCER")
    if lp in revoked:
        problems.append("REVOKED:LOG")
    for wid, p in wk.items():
        if p in revoked:
            problems.append("REVOKED:WITNESS:" + wid)

    records = bundle.get("records") or []
    leaves, auth, order = [], True, True
    for i, r in enumerate(records, 1):
        if int(r.get("seq", -1)) != i:
            order = False
            problems.append(f"INVALID:SEQUENCE_GAP:{i}")
        fields = {"seq": int(r["seq"]), "event": r["event"]}
        leaves.append(leaf(canon(fields)))
        if pp and not sig_ok(pp, r.get("signature", ""), D_EVIDENCE, fields):
            auth = False
            problems.append(f"INVALID:PRODUCER_SIGNATURE:{i}")
    dims["authenticity"] = "VALID" if auth and records else "INVALID"
    dims["ordering"] = "VALID" if order and records else "INVALID"
    dims["event_truth"] = "NOT_ESTABLISHED"

    ck = bundle.get("checkpoint") or {}
    cb = ck.get("body") or {}
    if cb.get("schema") != "cain52.signed-tree-head.v1":
        problems.append("INVALID:CHECKPOINT_SCHEMA")
    if lp:
        if ck.get("public_key") and ck["public_key"] != lp:
            problems.append("INVALID:LOG_KEY_SUBSTITUTION")
        if not sig_ok(lp, ck.get("signature", ""), D_STH, cb):
            problems.append("INVALID:CHECKPOINT_SIGNATURE")
    size = int(cb.get("tree_size", -1))
    if size != len(records):
        problems.append(f"INCOMPLETE:CHECKPOINT_SIZE_{size}_RECORDS_{len(records)}")
    rh = str(cb.get("root_hex", ""))
    if rh != root(leaves).hex():
        problems.append("INVALID:ROOT_MISMATCH")
    dims["completeness"] = "VALID_RELATIVE_TO_COMMITTED_DATASET" if size == len(records) else "INCOMPLETE"

    proofs = {int(p["seq"]): p for p in bundle.get("inclusion") or []}
    for i, lf in enumerate(leaves, 1):
        p = proofs.get(i)
        if not p:
            problems.append(f"INCOMPLETE:INCLUSION_MISSING:{i}")
            continue
        if not verify_inclusion(lf, int(p["index"]), int(p["tree_size"]),
                                [bytes.fromhex(x) for x in p["proof"]],
                                bytes.fromhex(p["root_hex"])):
            problems.append(f"INVALID:INCLUSION:{i}")
    dims["inclusion"] = "VALID" if not any(x.startswith(("INVALID:INCLUSION", "INCOMPLETE:INCLUSION")) for x in problems) else "INVALID"

    prev = bundle.get("previous_checkpoint")
    if prev:
        pb = prev.get("body") or {}
        if lp and not sig_ok(lp, prev.get("signature", ""), D_STH, pb):
            problems.append("INVALID:PREVIOUS_CHECKPOINT")
        if int(pb.get("tree_size", 0)) > size:
            problems.append("DISPUTED:TREE_SIZE_ROLLBACK")
        if int(pb.get("tree_size", 0)) == size and pb.get("root_hex") != rh:
            problems.append("DISPUTED:SAME_SIZE_DIFFERENT_ROOT")
        cons = bundle.get("consistency")
        if cons:
            if not verify_consistency(int(cons["from_size"]), int(cons["to_size"]),
                                      [bytes.fromhex(x) for x in cons["proof"]],
                                      bytes.fromhex(cons["from_root_hex"]),
                                      bytes.fromhex(cons["to_root_hex"])):
                problems.append("INVALID:CONSISTENCY_PROOF")
        else:
            problems.append("INCOMPLETE:CONSISTENCY_PROOF_MISSING")

    accepted = []
    for r in bundle.get("witness_receipts") or []:
        wid = str(r.get("witness_id"))
        rb = r.get("body") or {}
        pub = wk.get(wid, "")
        if not pub:
            problems.append("UNVERIFIABLE:WITNESS_KEY_NOT_PINNED:" + wid)
            continue
        if not sig_ok(pub, r.get("signature", ""), D_RECEIPT, rb):
            problems.append("INVALID:WITNESS_RECEIPT:" + wid)
            continue
        if rb.get("tree_size") != size or rb.get("root_hex") != rh or rb.get("log_id") != cb.get("log_id"):
            problems.append("INVALID:WITNESS_CHECKPOINT_MISMATCH:" + wid)
            continue
        accepted.append(r)
    pol = pins.get("policy") or {}
    threshold = int(pol.get("threshold", 2))
    distinct = int(pol.get("required_distinct_operators", 2))
    minlvl = int(pol.get("minimum_independence_level", 2))
    ops = {str(r.get("operator")) for r in accepted}
    lvl = min((int(r.get("level", 0)) for r in accepted), default=0)
    met = len(accepted) >= threshold and len(ops) >= distinct and lvl >= minlvl
    dims["witness"] = {"accepted": len(accepted), "operators": sorted(ops), "level": lvl,
                       "threshold_met": met}
    if not met:
        problems.append("UNVERIFIABLE:WITNESS_THRESHOLD")

    open_d = [d for d in bundle.get("disputes") or []
              if str(d.get("status", "OPEN")).upper() in ("OPEN", "INVESTIGATING", "CONFIRMED", "UNRESOLVED")]
    if open_d:
        problems.append("DISPUTED:OPEN_DISPUTES")
    for o in bundle.get("observations") or []:
        claimed = next((r["event"].get("result_digest") for r in records
                        if r["event"].get("event_id") == o.get("event_id")), None)
        if claimed and o.get("observed_digest") and claimed != o["observed_digest"]:
            problems.append("DISPUTED:OBSERVATION_CONFLICT:" + str(o.get("event_id")))
    dims["observed_execution"] = ("DISPUTED" if any(p.startswith("DISPUTED:OBS") for p in problems)
                                  else "NOT_PROVIDED" if not bundle.get("observations") else "OBSERVED_MATCH")

    if any(p.startswith("INVALID") for p in problems):
        v = "INVALID"
    elif any(p.startswith("REVOKED") for p in problems):
        v = "REVOKED"
    elif any(p.startswith("DISPUTED") for p in problems):
        v = "DISPUTED"
    elif any(p.startswith("INCOMPLETE") for p in problems):
        v = "INCOMPLETE"
    elif any(p.startswith("UNVERIFIABLE") for p in problems):
        v = "UNVERIFIABLE"
    else:
        v = "VALID"
    return {"schema": "cain52.standalone-verification.v1", "verdict": v, "dimensions": dims,
            "problems": problems,
            "note": "independent verifier: no CAIN imports. VALID is not event truth."}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("verify"); v.add_argument("bundle"); v.add_argument("--pins", required=True)
    i = sub.add_parser("inspect"); i.add_argument("bundle")
    m = sub.add_parser("merkle-demo"); m.add_argument("--n", type=int, default=8)
    a = ap.parse_args(argv)
    if a.cmd == "inspect":
        b = json.loads(Path(a.bundle).read_text())
        print(json.dumps({"records": len(b.get("records") or []),
                          "checkpoint": b.get("checkpoint", {}).get("body", {}),
                          "receipts": len(b.get("witness_receipts") or []),
                          "verdict_without_pins": "UNVERIFIABLE"}, indent=2))
        return 0
    if a.cmd == "merkle-demo":
        ls = [leaf(canon({"i": i})) for i in range(a.n)]
        p = []
        def proof(idx, arr):
            if len(arr) == 1:
                return []
            k = split(len(arr))
            return proof(idx, arr[:k]) + [subtree(arr[k:])] if idx < k else proof(idx - k, arr[k:]) + [subtree(arr[:k])]
        pr = proof(a.n - 1, ls)
        print(json.dumps({"size": a.n, "root": root(ls).hex(),
                          "inclusion_verified": verify_inclusion(ls[-1], a.n - 1, a.n, pr, root(ls))}, indent=2))
        return 0
    b = json.loads(Path(a.bundle).read_text())
    pins = json.loads(Path(a.pins).read_text())
    rep = verify(b, pins)
    print(json.dumps(rep, indent=2, sort_keys=True))
    return CODE.get(rep["verdict"], 2)


if __name__ == "__main__":
    sys.exit(main())
