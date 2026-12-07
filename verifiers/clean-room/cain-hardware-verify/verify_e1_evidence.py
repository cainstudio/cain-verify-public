#!/usr/bin/env python3
"""Standalone verifier for a CAIN-42 E1 hardware-attestation evidence file.

Imports NOTHING from CAIN. It re-implements the TPM 2.0 parsing/verification it needs, so
the verdict does not depend on the claimant's code. Needs Python 3 and `cryptography`.

Usage:
    python3 verify_e1_evidence.py evidence.json --pinned-ak ak_public.pem
    python3 verify_e1_evidence.py evidence.json --pinned-ak ak_public.pem --pinned-ak-name <hex>
    python3 verify_e1_evidence.py evidence.json --pinned-ak ak_public.pem --allow-simulated

Without --pinned-ak it refuses (exit 3) and prints the SHA-256 fingerprint of the AK the
evidence claims, so you can compare it against a key you obtained yourself.

Exit 0 only when every check passes. A simulated evidence file is refused unless
--allow-simulated is passed (it then reports SIMULATED, never VERIFIED).
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import struct
import sys

TPM_GENERATED = 0xFF544347
ST_QUOTE = 0x8018
ALG = {0x0004: ("sha1", 20, hashlib.sha1), 0x000B: ("sha256", 32, hashlib.sha256),
       0x000C: ("sha384", 48, hashlib.sha384), 0x000D: ("sha512", 64, hashlib.sha512)}
SIG_RSASSA, SIG_RSAPSS, SIG_ECDSA = 0x0014, 0x0015, 0x0018


class Bad(ValueError):
    pass


class R:
    def __init__(self, b):
        self.b, self.p = b, 0

    def take(self, n):
        if self.p + n > len(self.b):
            raise Bad("TRUNCATED")
        v = self.b[self.p:self.p + n]
        self.p += n
        return v

    def u8(self):
        return self.take(1)[0]

    def u16(self):
        return struct.unpack(">H", self.take(2))[0]

    def u32(self):
        return struct.unpack(">I", self.take(4))[0]

    def u64(self):
        return struct.unpack(">Q", self.take(8))[0]

    def sized(self):
        return self.take(self.u16())


def strip(b):
    if len(b) >= 2 and struct.unpack(">H", b[:2])[0] == len(b) - 2:
        return b[2:]
    return b


def parse_attest(b):
    r = R(strip(b))
    if r.u32() != TPM_GENERATED:
        raise Bad("BAD_MAGIC")
    if r.u16() != ST_QUOTE:
        raise Bad("NOT_A_QUOTE")
    signer = r.sized()
    extra = r.sized()
    clock, reset, restart = r.u64(), r.u32(), r.u32()
    safe = bool(r.u8())
    fw = r.u64()
    count = r.u32()
    if count > 16:
        raise Bad("BAD_SELECTION_COUNT")
    sels = []
    for _ in range(count):
        alg = r.u16()
        size = r.u8()
        if size > 32:
            raise Bad("BAD_SELECT_SIZE")
        bm = r.take(size)
        sels.append((alg, tuple(i for i in range(size * 8) if bm[i // 8] & (1 << (i % 8)))))
    digest = r.sized()
    if r.p != len(r.b):
        raise Bad("TRAILING_BYTES")
    return {"raw": r.b, "signer": signer, "extra": extra, "clock": clock, "reset": reset,
            "restart": restart, "safe": safe, "fw": fw, "sels": sels, "digest": digest}


def parse_sig(b):
    r = R(b)
    alg, halg = r.u16(), r.u16()
    if alg in (SIG_RSASSA, SIG_RSAPSS):
        sig = r.sized()
        out = (alg, halg, sig)
    elif alg == SIG_ECDSA:
        if r.u16() != halg:
            raise Bad("ECDSA_HASH_MISMATCH")
        rr, ss = r.sized(), r.sized()
        out = (alg, halg, der(rr, ss))
    else:
        raise Bad("UNSUPPORTED_SIG_ALG")
    if r.p != len(r.b):
        raise Bad("SIG_TRAILING_BYTES")
    return out


def der(r, s):
    def i(v):
        v = v.lstrip(b"\x00") or b"\x00"
        if v[0] & 0x80:
            v = b"\x00" + v
        return b"\x02" + ln(len(v)) + v

    body = i(r) + i(s)
    return b"\x30" + ln(len(body)) + body


def ln(n):
    if n < 0x80:
        return bytes([n])
    b = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([0x80 | len(b)]) + b


def pcr_digest(values, sels):
    if not sels:
        raise Bad("NO_PCR_SELECTION")
    algs = {a for a, _ in sels}
    if len(algs) != 1:
        raise Bad("MULTI_BANK_UNSUPPORTED")
    alg = sels[0][0]
    if alg not in ALG:
        raise Bad("UNSUPPORTED_HASH")
    _, size, ctor = ALG[alg]
    h = ctor()
    for a, idxs in sels:
        for i in idxs:
            if i not in values:
                raise Bad(f"PCR_MISSING:{i}")
            v = bytes(values[i])
            if len(v) != size:
                raise Bad(f"PCR_WRONG_SIZE:{i}")
            h.update(v)
    return h.digest()


def parse_log(b):
    out, p = [], 0
    while p < len(b):
        if p + 12 <= len(b):
            idx, etype, n = struct.unpack(">III", b[p:p + 12])
            if 1 <= n <= 8:
                c = p + 12
                ds = {}
                ok = True
                for _ in range(n):
                    if c + 2 > len(b):
                        ok = False
                        break
                    alg = struct.unpack(">H", b[c:c + 2])[0]
                    c += 2
                    if alg not in ALG or c + ALG[alg][1] > len(b):
                        ok = False
                        break
                    ds[alg] = b[c:c + ALG[alg][1]]
                    c += ALG[alg][1]
                if ok and c + 4 <= len(b):
                    es = struct.unpack(">I", b[c:c + 4])[0]
                    c += 4
                    if c + es <= len(b):
                        out.append((idx, ds))
                        p = c + es
                        continue
        if p + 32 <= len(b):
            idx, etype = struct.unpack(">II", b[p:p + 8])
            d = b[p + 8:p + 28]
            es = struct.unpack(">I", b[p + 28:p + 32])[0]
            if p + 32 + es <= len(b):
                out.append((idx, {0x0004: d}))
                p += 32 + es
                continue
        raise Bad(f"LOG_TRUNCATED_AT:{p}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("evidence")
    ap.add_argument("--pinned-ak", required=False, help="PEM public key you obtained yourself")
    ap.add_argument("--pinned-ak-name", default=None, help="expected TPM Name (hex)")
    ap.add_argument("--allow-simulated", action="store_true")
    args = ap.parse_args(argv)

    ev = json.load(open(args.evidence))
    report = {"schema": "cain42.e1.verification-report.v1", "file": args.evidence,
              "claims": {}, "problems": [], "verdict": "FAIL"}
    try:
        quote = base64.b64decode(ev["quote_b64"])
        sig = base64.b64decode(ev["signature_b64"])
        att = parse_attest(quote)
        sig_alg, hash_alg, sig_bytes = parse_sig(sig)
    except Exception as e:  # noqa: BLE001
        report["problems"].append(f"PARSE:{type(e).__name__}:{e}")
        print(json.dumps(report, indent=2))
        return 1

    if ev.get("simulated"):
        if not args.allow_simulated:
            report["problems"].append("SIMULATED_EVIDENCE_REFUSED")
            report["claims"]["hardware_backed"] = False
            print(json.dumps(report, indent=2))
            return 1
        report["claims"]["simulated"] = True

    ak_pem = open(args.pinned_ak, "rb").read() if args.pinned_ak else ev.get("ak_public_pem", "").encode()
    if not args.pinned_ak:
        try:
            from cryptography.hazmat.primitives import serialization
            k = serialization.load_pem_public_key(ak_pem)
            der = k.public_bytes(serialization.Encoding.DER,
                                 serialization.PublicFormat.SubjectPublicKeyInfo)
            report["unpinned_ak_fingerprint"] = "sha256:" + hashlib.sha256(der).hexdigest()
        except Exception:  # noqa: BLE001
            pass
        report["problems"].append("AK_NOT_PINNED: pass --pinned-ak with a key you trust")
        print(json.dumps(report, indent=2))
        return 3

    # 1. nonce
    nonce = bytes.fromhex(ev["nonce_hex"])
    nonce_ok = att["extra"] == nonce
    report["claims"]["nonce_bound"] = nonce_ok
    if not nonce_ok:
        report["problems"].append("NONCE_MISMATCH")

    # 2. AK name
    if args.pinned_ak_name:
        name_ok = att["signer"].hex().lower() == args.pinned_ak_name.lower()
        report["claims"]["ak_name_bound"] = name_ok
        if not name_ok:
            report["problems"].append("AK_NAME_MISMATCH")

    # 3. signature
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa

        key = serialization.load_pem_public_key(ak_pem)
        if hash_alg not in ALG:
            raise Bad("UNSUPPORTED_HASH")
        ch = {0x0004: hashes.SHA1, 0x000B: hashes.SHA256, 0x000C: hashes.SHA384,
              0x000D: hashes.SHA512}[hash_alg]
        digest = ALG[hash_alg][2](att["raw"]).digest()
        if isinstance(key, rsa.RSAPublicKey):
            if sig_alg == SIG_RSASSA:
                key.verify(sig_bytes, digest, padding.PKCS1v15(), ch())
            elif sig_alg == SIG_RSAPSS:
                key.verify(sig_bytes, digest,
                           padding.PSS(mgf=padding.MGF1(ch()), salt_length=ALG[hash_alg][1]), ch())
            else:
                raise Bad("KEY_ALG_SIGNATURE_MISMATCH")
        elif isinstance(key, ec.EllipticCurvePublicKey):
            if sig_alg != SIG_ECDSA:
                raise Bad("KEY_ALG_SIGNATURE_MISMATCH")
            key.verify(sig_bytes, digest, ec.ECDSA(ch()))
        else:
            raise Bad("UNSUPPORTED_AK")
        report["claims"]["signature_valid"] = True
    except InvalidSignature:
        report["claims"]["signature_valid"] = False
        report["problems"].append("SIGNATURE_INVALID")
    except Exception as e:  # noqa: BLE001
        report["claims"]["signature_valid"] = False
        report["problems"].append(f"SIGNATURE_UNVERIFIABLE:{type(e).__name__}")

    # 4. PCR digest
    pcrs = {int(k): bytes.fromhex(v) for k, v in ev["pcrs"].items()}
    try:
        recomputed = pcr_digest(pcrs, att["sels"])
        pcr_ok = recomputed == att["digest"]
    except Bad as e:
        pcr_ok = False
        report["problems"].append(str(e))
    report["claims"]["pcr_digest_match"] = pcr_ok
    if not pcr_ok and not any(p.startswith("PCR_") for p in report["problems"]):
        report["problems"].append("PCR_DIGEST_MISMATCH")

    # 5. event log
    if ev.get("event_log_b64"):
        log = base64.b64decode(ev["event_log_b64"])
        try:
            entries = parse_log(log)
            for alg in {a for _, ds in entries for a in ds}:
                if alg not in ALG:
                    continue
                replayed = {}
                for idx, ds in entries:
                    if alg not in ds:
                        continue
                    prev = replayed.get(idx, b"\x00" * ALG[alg][1])
                    replayed[idx] = ALG[alg][2](prev + ds[alg]).digest()
                measured = {i for i, _ in entries}
                covered = [i for i in (i for _, idxs in att["sels"] for i in idxs) if i in measured]
                if not covered:
                    report["problems"].append("EVENT_LOG_COVERS_NO_SELECTED_PCR")
                for i in covered:
                    if replayed[i] != pcrs.get(i):
                        report["problems"].append(f"EVENT_LOG_PCR_MISMATCH:{i}")
            report["claims"]["event_log_replayed"] = not any(
                p.startswith("EVENT_LOG") for p in report["problems"])
        except Bad as e:
            report["claims"]["event_log_replayed"] = False
            report["problems"].append(f"EVENT_LOG_INVALID:{e}")

    # 6. policy
    pol = ev.get("policy") or {}
    import time
    now = ev.get("verified_at") or time.time()
    if pol.get("secure_boot_required", True) and ev.get("secure_boot") is not True:
        report["problems"].append("SECURE_BOOT_NOT_ENABLED")
    allowed = pol.get("allowed_cain_release_digests") or []
    if allowed and ev.get("cain_release_digest") not in allowed:
        report["problems"].append("UNAUTHORIZED_CAIN_RELEASE")
    profile = (pol.get("pcr_profile") or {}).get("sha256") or {}
    for idx, expected in profile.items():
        got = pcrs.get(int(idx))
        if got is None:
            report["problems"].append(f"PCR_MISSING:{idx}")
        elif got.hex().lower() != str(expected).lower():
            report["problems"].append(f"PCR_MISMATCH:{idx}")
    if pol.get("issued_at") and pol.get("max_policy_age_s"):
        if now - float(pol["issued_at"]) > float(pol["max_policy_age_s"]):
            report["problems"].append("STALE_REFERENCE_VALUE_POLICY")

    report["claims"]["grants_authority"] = False
    report["claims"]["note"] = ("Hardware identity, measured boot and freshness are separate claims. "
                                "A passing report never authorizes an action.")
    report["verdict"] = "VERIFIED" if not report["problems"] else "FAIL"
    if report["verdict"] == "VERIFIED" and ev.get("simulated"):
        # Internally consistent, but it is software evidence. Never call this hardware verification.
        report["verdict"] = "SIMULATED_CONSISTENT"
    print(json.dumps(report, indent=2))
    return 0 if report["verdict"] in ("VERIFIED", "SIMULATED_CONSISTENT") else 1


if __name__ == "__main__":
    sys.exit(main())
