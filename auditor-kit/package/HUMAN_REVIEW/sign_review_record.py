#!/usr/bin/env python3
"""Create and sign an independent review record with the REVIEWER'S OWN Ed25519 key (stdlib only).

    python3 -I HUMAN_REVIEW/sign_review_record.py keygen KEYFILE              # new 32-byte seed (keep it secret)
    python3 -I HUMAN_REVIEW/sign_review_record.py pubkey KEYFILE              # print base64 public key + fingerprint
    python3 -I HUMAN_REVIEW/sign_review_record.py sign KEYFILE RECORD.json OUT.json
    python3 -I HUMAN_REVIEW/sign_review_record.py verify PUBKEY_B64 OUT.json

The signature covers the canonical JSON (sorted keys, compact separators, UTF-8) of the record without the
"reviewer_signature_b64" field, exactly as VERIFIER/cain42_verify.py checks it for independent_review_record
evidence. Publish your public key through a channel YOU control. The developer must never hold your key.
"""
import base64, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # keep the auditor's extracted kit byte-identical to the signed one
sys.path.insert(0, os.path.join(HERE, "..", "FIXTURES"))
import make_fixtures as MF  # noqa: E402

REQUIRED = ["schema", "reviewer", "independent", "verdict", "reviewed_kit_version", "reviewed_archive_sha256",
            "scope_audited", "scope_not_audited", "reviewed_at_utc"]


def main(a):
    if len(a) >= 2 and a[0] == "keygen":
        if os.path.exists(a[1]):
            sys.exit("refusing to overwrite an existing key file")
        fd = os.open(a[1], os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.write(fd, base64.b64encode(os.urandom(32)) + b"\n"); os.close(fd)
        return main(["pubkey", a[1]])
    if len(a) >= 2 and a[0] == "pubkey":
        pub = MF.public_key(base64.b64decode(open(a[1]).read().strip()))
        print(json.dumps({"public_key_b64": MF.b64(pub), "fingerprint_sha256": MF.V.sha256_hex(pub)}, indent=1)); return 0
    if len(a) == 4 and a[0] == "sign":
        seed = base64.b64decode(open(a[1]).read().strip())
        rec = json.load(open(a[2], encoding="utf-8"))
        missing = [k for k in REQUIRED if k not in rec]
        if missing:
            sys.exit(f"record is missing {missing}")
        if rec.get("schema") != "cain42.independent_review_record.v1" or rec.get("independent") is not True:
            sys.exit("schema must be cain42.independent_review_record.v1 and independent must be true")
        rec.pop("reviewer_signature_b64", None)
        rec["reviewer_signature_b64"] = MF.b64(MF.sign(seed, MF.V.canonical(rec)))
        open(a[3], "wb").write(MF.V.canonical(rec)); print(f"signed -> {a[3]}"); return 0
    if len(a) == 3 and a[0] == "verify":
        rec = json.load(open(a[2], encoding="utf-8"))
        body = {k: v for k, v in rec.items() if k != "reviewer_signature_b64"}
        ok = MF.V.ed25519_verify(base64.b64decode(a[1]), MF.V.canonical(body), base64.b64decode(rec["reviewer_signature_b64"]))
        print("VALID" if ok else "INVALID"); return 0 if ok else 10
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
