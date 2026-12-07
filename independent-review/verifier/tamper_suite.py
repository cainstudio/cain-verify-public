#!/usr/bin/env python3
"""Adversarial tamper suite for the CAIN-42 reviewer verifier.

Every attack runs against a temporary copy.  The clean fixture and the original
verifier directory are hashed before and after; a test fails if either changed.

The signing key in this suite is a deterministic TEST-ONLY key.  It is not a
CAIN key and cannot authenticate any real CAIN evidence.  Its purpose is to
exercise the verifier's pinned-key logic with a key whose private half we hold.

Output: verifier/TAMPER_TEST_RESULTS.json
Exit code 0 only if every expected rejection occurred.
"""
from __future__ import annotations

import base64
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric import ed25519

HERE = Path(__file__).resolve().parent
VERIFIER = HERE / "cain_verify.py"
OUT = HERE / "TAMPER_TEST_RESULTS.json"
TEST_SEED = bytes(range(1, 33))
TEST_KEY_ID = "TEST-ONLY/ed25519-fixture-1"
REVOKED_KEY_ID = "TEST-ONLY/ed25519-revoked"


def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def fsha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda: f.read(65536), b""):
            h.update(c)
    return h.hexdigest()


def merkle(hashes):
    level = [bytes.fromhex(h) for h in hashes] or [b""]
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [hashlib.sha256(b"\x01" + level[i] + level[i + 1]).digest()
                 for i in range(0, len(level), 2)]
    return level[0].hex()


def test_keys(revoked_signer: bool = False) -> dict:
    priv = ed25519.Ed25519PrivateKey.from_private_bytes(TEST_SEED)
    pub = priv.public_key().public_bytes_raw()
    revoked_pub = ed25519.Ed25519PrivateKey.from_private_bytes(bytes(range(33, 65))).public_key().public_bytes_raw()
    keys = {
        TEST_KEY_ID: {"algorithm": "Ed25519", "status": "active",
                      "public_key_b64": base64.b64encode(pub).decode(), "role": "test fixture"},
        REVOKED_KEY_ID: {"algorithm": "Ed25519", "status": "revoked", "revoked": True,
                         "public_key_b64": base64.b64encode(revoked_pub).decode(),
                         "role": "revocation fixture"},
    }
    if revoked_signer:
        keys[TEST_KEY_ID]["status"] = "revoked"
        keys[TEST_KEY_ID]["revoked"] = True
    return {"schema": "cain42.verifier.test_pinned_keys.v1",
            "notice": "TEST FIXTURE ONLY. Not a CAIN key. Never trust this file.",
            "keys": keys}


def make_bundle(root: Path, experiment_id: str = "TEST-EXP-001",
                sign_key_id: str = TEST_KEY_ID, sign_seed: bytes = TEST_SEED) -> Path:
    files = {
        "data/results.json": json.dumps({"accuracy": [0.5, 0.7, 0.9], "n": 3}, indent=1) + "\n",
        "data/config.json": json.dumps({"seed": 7, "arm": "fixture"}, indent=1) + "\n",
        "docs/README.md": "# Fixture bundle\n\nNot a CAIN experiment.\n",
    }
    entries = []
    for name, text in files.items():
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        entries.append((sha(text.encode()), name))
    entries.sort(key=lambda x: x[1])
    (root / "MANIFEST.sha256").write_text("".join(f"{h}  {n}\n" for h, n in entries))
    root_hash = merkle([h for h, _ in entries])
    (root / "MERKLE_ROOT.txt").write_text(root_hash + "\n")
    index = {"schema": "cain42.evidence.index.v1", "experiment_id": experiment_id,
             "files": sorted(files), "record_hashes": {n: h for h, n in entries}}
    (root / "INDEX.json").write_text(json.dumps(index, indent=1) + "\n")
    payload = {"domain": "cain42.evidence.bundle.v1", "experiment_id": experiment_id,
               "merkle_root": root_hash, "index_sha256": sha((root / "INDEX.json").read_bytes())}
    priv = ed25519.Ed25519PrivateKey.from_private_bytes(sign_seed)
    sig = priv.sign(canonical(payload))
    (root / "SIGNATURES.json").write_text(json.dumps({
        "schema": "cain42.evidence.signatures.v1", "algorithm": "Ed25519",
        "key_id": sign_key_id, "signature_b64": base64.b64encode(sig).decode(),
    }, indent=1) + "\n")
    (root / "OMEGA_SEAL.json").write_text(json.dumps({
        "schema": "cain42.omega.seal.v1", "seal_label": "OMEGA-TEST-000000001",
        "verdict": "ALLOWED", "bundle_merkle_root": root_hash,
        "means": "Integrity of this test fixture at sealing time. Not scientific truth.",
    }, indent=1) + "\n")
    return root


def run(bundle: Path, keys: Path) -> dict:
    cp = subprocess.run([sys.executable, "-I", str(VERIFIER), str(bundle),
                         "--keys", str(keys), "--require-signature", "--require-seal", "--json"],
                        capture_output=True, text=True, timeout=120)
    try:
        out = json.loads(cp.stdout)
    except Exception:
        out = {"status": "NO_JSON", "raw": cp.stdout + cp.stderr}
    return {"returncode": cp.returncode, "status": out.get("status"), "errors": out.get("errors", [])}


def resign(bundle: Path, experiment_id: str = "TEST-EXP-001") -> None:
    index = json.loads((bundle / "INDEX.json").read_text())
    entries = []
    for line in (bundle / "MANIFEST.sha256").read_text().splitlines():
        if line.strip():
            h, n = line.split("  ", 1)
            entries.append((h, n))
    root = merkle([h for h, _ in entries])
    (bundle / "MERKLE_ROOT.txt").write_text(root + "\n")
    seal = json.loads((bundle / "OMEGA_SEAL.json").read_text())
    seal["bundle_merkle_root"] = root
    (bundle / "OMEGA_SEAL.json").write_text(json.dumps(seal, indent=1) + "\n")
    index["record_hashes"] = {n: h for h, n in entries}
    (bundle / "INDEX.json").write_text(json.dumps(index, indent=1) + "\n")
    payload = {"domain": "cain42.evidence.bundle.v1", "experiment_id": experiment_id,
               "merkle_root": root, "index_sha256": sha((bundle / "INDEX.json").read_bytes())}
    priv = ed25519.Ed25519PrivateKey.from_private_bytes(TEST_SEED)
    sig = priv.sign(canonical(payload))
    (bundle / "SIGNATURES.json").write_text(json.dumps({
        "schema": "cain42.evidence.signatures.v1", "algorithm": "Ed25519",
        "key_id": TEST_KEY_ID, "signature_b64": base64.b64encode(sig).decode(),
    }, indent=1) + "\n")


def rehash(bundle: Path, name: str) -> None:
    """Update the manifest entry and Merkle root for one file (no re-sign)."""
    h = fsha(bundle / name)
    lines = []
    for line in (bundle / "MANIFEST.sha256").read_text().splitlines():
        if not line.strip():
            continue
        old, n = line.split("  ", 1)
        lines.append((h if n == name else old, n))
    lines.sort(key=lambda x: x[1])
    (bundle / "MANIFEST.sha256").write_text("".join(f"{a}  {b}\n" for a, b in lines))
    (bundle / "MERKLE_ROOT.txt").write_text(merkle([a for a, _ in lines]) + "\n")


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="cain-verifier-tamper-"))
    results = []
    try:
        base_keys = tmp / "keys.json"
        base_keys.write_text(json.dumps(test_keys(), indent=1))
        revoked_keys = tmp / "keys-revoked.json"
        revoked_keys.write_text(json.dumps(test_keys(revoked_signer=True), indent=1))
        clean = make_bundle(tmp / "clean")
        clean_fingerprint = {str(p.relative_to(clean)): fsha(p) for p in clean.rglob("*") if p.is_file()}
        verifier_before = fsha(VERIFIER)

        def case(cid, name, mutate, expect, keys=base_keys, check_original=True):
            case_dir = tmp / f"case-{cid}"
            bundle = make_bundle(case_dir)
            mutate(bundle)
            original_hash = None
            if check_original:
                original_hash = fsha(bundle / "data/results.json")
            got = run(bundle, keys)
            after_hash = fsha(bundle / "data/results.json") if check_original else None
            ok = got["status"] == expect and got["returncode"] != 0 if expect != "PASS" else got["status"] == "PASS"
            results.append({"id": cid, "attack": name, "expected": expect,
                            "observed": got["status"], "exit_code": got["returncode"],
                            "pass": bool(ok), "errors": got["errors"][:4],
                            "copy_hash_stable_during_run": (original_hash == after_hash) if check_original else None})

        # A. single-byte payload mutation
        case("A", "single-byte payload mutation", lambda b: append_byte(b), "FAIL")
        # B. manifest field mutation
        case("B", "manifest hash field mutation", lambda b: flip_manifest_hash(b), "FAIL")
        # C. signature mutation
        case("C", "signature byte mutation", lambda b: flip_signature(b), "FAIL")
        # D. Merkle leaf mutation without root update
        case("D", "payload mutation + manifest update, stale root", lambda b: (append_byte(b), rehash(b, "data/results.json")), "FAIL")
        # E. Merkle root mutation
        case("E", "Merkle root mutation", lambda b: flip_root(b), "FAIL")
        # F. record substitution + full hash/root update, stale signature
        case("F", "record substitution (hash+root updated, not resignd)", lambda b: substitute_record(b), "FAIL")
        # G. record deletion
        case("G", "listed record deletion", lambda b: (b / "data/config.json").unlink(), "FAIL")
        # H. duplicate manifest entry
        case("H", "duplicate manifest entry", lambda b: duplicate_manifest_line(b), "FAIL")
        # I. file substitution (same name, different bytes)
        case("I", "file substitution", lambda b: (b / "data/results.json").write_text('{"accuracy":[1.0],"n":1}\n'), "FAIL")
        # J. untrusted key id
        case("J", "untrusted signing key id", lambda b: replace_key_id(b, "ATTACKER/ed25519"), "FAIL")
        # K. revoked signing key
        case("K", "revoked signing key", lambda b: None, "FAIL", keys=revoked_keys)
        # L. missing artifact with manifest/root repaired, stale signature
        case("L", "missing artifact + repaired manifest, stale signature", lambda b: delete_and_rehash(b), "FAIL")
        # M. path traversal
        case("M", "manifest path traversal", lambda b: add_traversal_line(b), "FAIL")
        # N. malformed serialization
        case("N", "malformed INDEX.json", lambda b: (b / "INDEX.json").write_text("{not json"), "FAIL")
        # O. cross-bundle manifest substitution
        case("O", "cross-bundle manifest+root substitution", lambda b: cross_bundle(b, tmp), "FAIL")
        # P. bundle-supplied key is ignored
        case("P", "bundle-supplied key file is not trusted", lambda b: plant_key_file(b), "FAIL")

        # Q. fully self-consistent forgery signed by a pinned TEST key.
        # This is expected PASS and demonstrates the documented limit: pinned-key
        # authenticity is all a signature can prove.  In production the test key
        # is not pinned, so this fixture cannot impersonate CAIN.
        qdir = tmp / "case-Q"
        make_bundle(qdir, experiment_id="TEST-EXP-FORGED")
        # rewrite the payload completely, then re-sign with the test key
        (qdir / "data/results.json").write_text('{"accuracy":[1.0,1.0,1.0],"n":3}\n')
        lines = []
        for line in (qdir / "MANIFEST.sha256").read_text().splitlines():
            if line.strip():
                _, n = line.split("  ", 1)
                lines.append((fsha(qdir / n), n))
        lines.sort(key=lambda x: x[1])
        (qdir / "MANIFEST.sha256").write_text("".join(f"{a}  {b}\n" for a, b in lines))
        resign(qdir, experiment_id="TEST-EXP-FORGED")
        idx = json.loads((qdir / "INDEX.json").read_text())
        idx["experiment_id"] = "TEST-EXP-FORGED"
        (qdir / "INDEX.json").write_text(json.dumps(idx, indent=1) + "\n")
        resign(qdir, experiment_id="TEST-EXP-FORGED")
        got = run(qdir, base_keys)
        results.append({"id": "Q", "attack": "fully self-consistent forgery with a pinned TEST key",
                        "expected": "PASS", "observed": got["status"], "exit_code": got["returncode"],
                        "pass": got["status"] == "PASS",
                        "errors": got["errors"][:4],
                        "note": "Known limit: a signature proves possession of the pinned key, not that the experiment is true. The TEST key is not a CAIN key."})

        # R. clean fixture must PASS and must be unchanged afterwards
        got = run(clean, base_keys)
        clean_after = {str(p.relative_to(clean)): fsha(p) for p in clean.rglob("*") if p.is_file()}
        results.append({"id": "R", "attack": "clean fixture control",
                        "expected": "PASS", "observed": got["status"], "exit_code": got["returncode"],
                        "pass": got["status"] == "PASS" and clean_after == clean_fingerprint,
                        "errors": got["errors"][:4], "fixture_unchanged": clean_after == clean_fingerprint})

        verifier_after = fsha(VERIFIER)
        summary = {
            "schema": "cain42.independent_review.tamper_suite.v2",
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "verifier": str(VERIFIER),
            "verifier_sha256": verifier_after,
            "verifier_unchanged": verifier_before == verifier_after,
            "test_key_notice": "All signatures in this suite use a deterministic TEST-ONLY key. It is not a CAIN key.",
            "results": results,
            "summary": {
                "tests": len(results),
                "passed": sum(1 for r in results if r["pass"]),
                "failed": sum(1 for r in results if not r["pass"]),
                "attacks_rejected": sum(1 for r in results if r["expected"] == "FAIL" and r["observed"] == "FAIL"),
                "attacks_expected": sum(1 for r in results if r["expected"] == "FAIL"),
            },
        }
        OUT.write_text(json.dumps(summary, indent=1))
        print(json.dumps(summary["summary"], indent=1))
        for r in results:
            print(f"{r['id']:>2} {r['observed']:>9} expected {r['expected']:>4} "
                  f"{'OK' if r['pass'] else 'MISMATCH'}  {r['attack']}")
        return 0 if summary["summary"]["failed"] == 0 and summary["verifier_unchanged"] else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --- mutations ------------------------------------------------------------

def append_byte(b: Path):
    with (b / "data/results.json").open("ab") as f:
        f.write(b" ")


def flip_manifest_hash(b: Path):
    lines = (b / "MANIFEST.sha256").read_text().splitlines()
    h, n = lines[0].split("  ", 1)
    lines[0] = ("0" if h[0] != "0" else "1") + h[1:] + "  " + n
    (b / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")


def flip_signature(b: Path):
    d = json.loads((b / "SIGNATURES.json").read_text())
    raw = bytearray(base64.b64decode(d["signature_b64"]))
    raw[0] ^= 0xFF
    d["signature_b64"] = base64.b64encode(bytes(raw)).decode()
    (b / "SIGNATURES.json").write_text(json.dumps(d, indent=1) + "\n")


def flip_root(b: Path):
    r = (b / "MERKLE_ROOT.txt").read_text().strip()
    (b / "MERKLE_ROOT.txt").write_text(("0" if r[0] != "0" else "1") + r[1:] + "\n")


def substitute_record(b: Path):
    (b / "data/results.json").write_text('{"accuracy":[1.0,1.0,1.0],"n":3}\n')
    rehash(b, "data/results.json")


def duplicate_manifest_line(b: Path):
    lines = [ln for ln in (b / "MANIFEST.sha256").read_text().splitlines() if ln.strip()]
    (b / "MANIFEST.sha256").write_text("\n".join(lines + [lines[0]]) + "\n")


def replace_key_id(b: Path, key_id: str):
    d = json.loads((b / "SIGNATURES.json").read_text())
    d["key_id"] = key_id
    (b / "SIGNATURES.json").write_text(json.dumps(d, indent=1) + "\n")


def delete_and_rehash(b: Path):
    (b / "data/config.json").unlink()
    lines = [ln for ln in (b / "MANIFEST.sha256").read_text().splitlines()
             if ln.strip() and not ln.endswith("  data/config.json")]
    (b / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")
    (b / "MERKLE_ROOT.txt").write_text(merkle([ln.split("  ", 1)[0] for ln in lines]) + "\n")


def add_traversal_line(b: Path):
    with (b / "MANIFEST.sha256").open("a") as f:
        f.write("0" * 64 + "  ../../etc/passwd\n")


def cross_bundle(b: Path, tmp: Path):
    other = make_bundle(tmp / "other-bundle", experiment_id="OTHER-EXP")
    # Make the other bundle internally consistent but semantically different,
    # so substituting its manifest/root cannot also match this bundle's files.
    (other / "data/results.json").write_text('{"accuracy":[0.1],"n":1}\n')
    rehash(other, "data/results.json")
    shutil.copyfile(other / "MANIFEST.sha256", b / "MANIFEST.sha256")
    shutil.copyfile(other / "MERKLE_ROOT.txt", b / "MERKLE_ROOT.txt")


def plant_key_file(b: Path):
    # A bundle that tries to establish its own signing authority.
    fake = test_keys()
    fake["keys"][TEST_KEY_ID]["status"] = "active"
    (b / "pinned_keys.json").write_text(json.dumps(fake, indent=1))
    (b / "data/results.json").write_text('{"accuracy":[1.0],"n":1}\n')
    rehash(b, "data/results.json")


if __name__ == "__main__":
    sys.exit(main())
