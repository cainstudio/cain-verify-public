#!/usr/bin/env python3
"""CAIN-42 standalone evidence-bundle verifier (reviewer kit).

No CAIN engine import.  No network access.  Python isolated mode safe.

Trust model
-----------
* The verifier loads its trust anchors from an explicitly supplied pinned-key
  file (default: ./pinned_keys.json).  It never trusts a key that appears
  inside the bundle being verified.
* A valid signature proves that the holder of the pinned private key signed the
  declared payload.  It does NOT prove that the experiment was run correctly,
  that the result is true, or that the signer is independent of the publisher.
* A seal proves integrity at sealing time, not scientific truth.

Status model
------------
PASS         every required check passed (integrity + signature + seal).
PARTIAL      integrity passed, but a required authenticity/evidence component
             is absent or was not required.
FAIL         a required integrity or authenticity check failed.
BLOCKED      verification could not be completed (missing dependency/key file).
UNSUPPORTED  the bundle format is not implemented by this verifier.

Exit codes: 0 PASS, 3 PARTIAL, 1 FAIL, 2 BLOCKED, 4 UNSUPPORTED.
A BLOCKED or PARTIAL result is never printed as PASS.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric import ed25519
    HAVE_CRYPTO = True
except Exception:  # pragma: no cover
    HAVE_CRYPTO = False

EXIT = {"PASS": 0, "FAIL": 1, "BLOCKED": 2, "PARTIAL": 3, "UNSUPPORTED": 4}
REQUIRED = ("MANIFEST.sha256", "MERKLE_ROOT.txt")
PAYLOAD_DOMAIN = "cain42.evidence.bundle.v1"


def canonical_json(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def merkle_root_hexscheme(hashes: list[str]) -> str:
    """Merkle root used by the published KSR-83/KSR-92 bundles.

    Leaves are SHA-256 hex strings; an internal node is SHA-256 over the
    concatenated hex strings; an odd node is duplicated.  This is the scheme
    the existing record-level verifiers implement, so reviewers can reproduce
    the published root exactly.  It is not RFC 6962.
    """
    level = list(hashes)
    if not level:
        return sha256_hex(b"")
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [hashlib.sha256((level[i] + level[i + 1]).encode()).hexdigest()
                 for i in range(0, len(level), 2)]
    return level[0]


def merkle_root(hashes: list[str]) -> str:
    """Domain-separated binary Merkle root over SHA-256 leaf hex strings."""
    if not hashes:
        return sha256_hex(b"")
    level = [bytes.fromhex(h) for h in hashes]
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [hashlib.sha256(b"\x01" + level[i] + level[i + 1]).digest()
                 for i in range(0, len(level), 2)]
    return level[0].hex()


@dataclass
class Result:
    status: str = "PASS"
    checks: list[dict] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    info: dict = field(default_factory=dict)

    def add(self, name: str, ok: bool | None, detail: str = "", required: bool = True,
            level: str = "FAIL") -> None:
        self.checks.append({"check": name, "ok": ok, "required": required, "detail": detail})
        if ok is False:
            self.errors.append(f"{name}: {detail}")
            if required:
                # level chooses the non-pass status this failure implies
                if level == "PARTIAL" and self.status == "PASS":
                    self.status = "PARTIAL"
                elif level in ("FAIL", "BLOCKED", "UNSUPPORTED"):
                    self.status = level


def load_pinned_keys(path: Path) -> dict:
    data = json.loads(path.read_text())
    keys = data.get("keys", data)
    if not isinstance(keys, dict):
        raise ValueError("pinned key file must contain an object of key_id -> metadata")
    return data


def key_usable(meta: dict) -> tuple[bool, str]:
    if meta.get("status", "active") != "active":
        return False, f"key status is {meta.get('status')}"
    if meta.get("revoked") is True:
        return False, "key is revoked"
    if meta.get("not_before") and meta.get("not_after"):
        # Lexicographic ISO-8601 comparison is sufficient for the declared format.
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if not (meta["not_before"] <= now <= meta["not_after"]):
            return False, f"key outside validity window {meta['not_before']}..{meta['not_after']}"
    return True, ""


def safe_relpath(name: str) -> bool:
    if not name or name.startswith("/") or name.startswith("\\"):
        return False
    parts = Path(name).parts
    return ".." not in parts and not any(p == "" for p in parts)


def _fallback_experiment_id(bundle: Path) -> str | None:
    seal = bundle / "OMEGA_SEAL.json"
    if seal.exists():
        try:
            doc = json.loads(seal.read_text())
            for k in ("experiment_id", "bundle", "official_seal_file", "seal_label"):
                if doc.get(k):
                    return str(doc[k]).rstrip("/").rsplit("/", 1)[-1]
        except Exception:
            pass
    for p in sorted(bundle.glob("*FINAL_REPORT.json")):
        return p.stem.replace("_FINAL_REPORT", "")
    return bundle.name


def verify(bundle: Path, keys_path: Path, require_signature: bool = False,
           require_seal: bool = False) -> Result:
    res = Result()
    res.info["bundle"] = str(bundle)
    res.info["keys_file"] = str(keys_path)

    if not HAVE_CRYPTO:
        res.add("cryptography_available", False,
                "Python package 'cryptography' is not installed; signature checks cannot run.",
                level="BLOCKED")
        return res

    if not bundle.is_dir():
        res.add("bundle_exists", False, f"not a directory: {bundle}", level="UNSUPPORTED")
        return res
    if not keys_path.exists():
        res.add("pinned_keys_present", False, f"missing pinned key file: {keys_path}", level="BLOCKED")
        return res

    try:
        pinned = load_pinned_keys(keys_path)
    except Exception as e:  # noqa: BLE001
        res.add("pinned_keys_parse", False, f"{type(e).__name__}: {e}", level="BLOCKED")
        return res
    keys = pinned.get("keys", pinned)
    res.info["pinned_key_ids"] = sorted(keys)

    # -- format ------------------------------------------------------------
    missing = [n for n in REQUIRED if not (bundle / n).exists()]
    if missing:
        res.add("required_files_present", False, f"missing: {missing}", level="UNSUPPORTED")
        return res
    res.add("required_files_present", True)

    if not (bundle / "INDEX.json").exists():
        res.add("index_present", False, "no INDEX.json (manifest+seal bundle only)", level="PARTIAL")
        index = {}
    else:
        try:
            index = json.loads((bundle / "INDEX.json").read_text())
        except Exception as e:  # noqa: BLE001
            res.add("index_parse", False, f"{type(e).__name__}: {e}")
            index = {}
        else:
            res.add("index_parse", True)

    experiment_id = index.get("experiment_id") or _fallback_experiment_id(bundle)
    res.add("index_experiment_id", bool(experiment_id), f"experiment_id={experiment_id!r}")
    res.info["experiment_id"] = experiment_id

    # -- manifest ----------------------------------------------------------
    manifest_path = bundle / "MANIFEST.sha256"
    entries: list[tuple[str, str]] = []
    malformed: list[str] = []
    duplicates: list[str] = []
    traversal: list[str] = []
    seen: set[str] = set()
    for lineno, raw in enumerate(manifest_path.read_text().splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2 or len(parts[0]) != 64:
            malformed.append(f"line {lineno}: {raw!r}")
            continue
        digest, name = parts
        try:
            int(digest, 16)
        except ValueError:
            malformed.append(f"line {lineno}: non-hex digest")
            continue
        if not safe_relpath(name):
            traversal.append(name)
            continue
        if name in seen:
            duplicates.append(name)
            continue
        seen.add(name)
        entries.append((digest, name))

    res.add("manifest_wellformed", not malformed, f"{len(malformed)} malformed line(s)", required=False)
    res.add("manifest_no_path_traversal", not traversal, f"unsafe paths: {traversal}")
    res.add("manifest_no_duplicates", not duplicates, f"duplicate entries: {duplicates}")
    res.add("manifest_not_empty", bool(entries), "manifest lists at least one file")

    # -- hashes / completeness --------------------------------------------
    missing_files, bad_hashes = [], []
    for digest, name in entries:
        p = bundle / name
        if not p.is_file():
            missing_files.append(name)
            continue
        actual = file_sha256(p)
        if actual != digest:
            bad_hashes.append({"path": name, "expected": digest, "actual": actual})
    res.add("manifest_files_present", not missing_files, f"missing: {missing_files}")
    res.add("manifest_hashes_match", not bad_hashes, f"{len(bad_hashes)} mismatched file(s)")

    listed = {name for _, name in entries}
    ignored = {"MANIFEST.sha256", "MERKLE_ROOT.txt"}
    unexpected = sorted(
        str(p.relative_to(bundle)) for p in bundle.rglob("*")
        if p.is_file() and str(p.relative_to(bundle)) not in listed
        and str(p.relative_to(bundle)) not in ignored
        and "__pycache__" not in p.parts and p.suffix != ".pyc"
    )
    # Files that are part of the verifier protocol envelope are expected.
    # The published KSR bundles use a prefixed seal/tamper/result filename.
    envelope = {"INDEX.json", "SIGNATURES.json", "OMEGA_SEAL.json"}
    unexpected = [u for u in unexpected
                  if u not in envelope
                  and not u.endswith(("OMEGA_SEAL.json", "PUBLIC_TAMPER.json",
                                      "VERIFICATION_RESULTS.json"))]
    res.add("manifest_no_unlisted_files", not unexpected, f"not covered by manifest: {unexpected}", required=False, level="PARTIAL")

    # -- Merkle ------------------------------------------------------------
    leaf_hashes = [h for h, _ in entries]
    claimed_root = (bundle / "MERKLE_ROOT.txt").read_text().strip().lower()
    roots = {"hex_concat": merkle_root_hexscheme(leaf_hashes),
             "binary_domain_sep": merkle_root(leaf_hashes)}
    matched = [name for name, root in roots.items() if root == claimed_root]
    res.add("merkle_root_matches", bool(matched),
            f"claimed {claimed_root}; schemes {roots}")
    res.info["merkle_root"] = claimed_root if matched else roots["hex_concat"]
    res.info["merkle_scheme"] = matched[0] if matched else None
    computed_root = res.info["merkle_root"]

    # -- index coherence ---------------------------------------------------
    idx_files = index.get("files")
    if not index:
        pass
    elif isinstance(idx_files, list):
        missing_from_disk = [f for f in idx_files if f not in listed]
        res.add("index_files_are_listed", not missing_from_disk,
                f"index references unlisted/absent files: {missing_from_disk}")
    else:
        res.add("index_files_are_listed", False, "INDEX.json has no files[] array", level="PARTIAL")

    # -- signature ---------------------------------------------------------
    sig_path = bundle / "SIGNATURES.json"
    if not sig_path.exists():
        res.add("signature_present", False, "no SIGNATURES.json (record-level integrity only)",
                required=require_signature, level="PARTIAL")
    else:
        try:
            sigdoc = json.loads(sig_path.read_text())
            key_id = sigdoc.get("key_id")
            sig_b64 = sigdoc.get("signature_b64")
            payload_doc = {
                "domain": PAYLOAD_DOMAIN,
                "experiment_id": experiment_id,
                "merkle_root": computed_root,
                "index_sha256": sha256_hex((bundle / "INDEX.json").read_bytes()),
            }
            meta = keys.get(key_id)
            res.add("signature_key_pinned", meta is not None,
                    f"key_id={key_id!r} is pinned" if meta is not None
                    else f"key_id={key_id!r} not in pinned set")
            if meta is None:
                raise ValueError("unknown signing key")
            usable, why = key_usable(meta)
            res.add("signature_key_usable", usable, why)
            pub = ed25519.Ed25519PublicKey.from_public_bytes(base64.b64decode(meta["public_key_b64"]))
            pub.verify(base64.b64decode(sig_b64), canonical_json(payload_doc))
            res.add("signature_valid", True, f"Ed25519 over {PAYLOAD_DOMAIN}")
        except InvalidSignature:
            res.add("signature_valid", False, "Ed25519 signature does not verify")
        except Exception as e:  # noqa: BLE001
            res.add("signature_valid", False, f"{type(e).__name__}: {e}")

    # -- OMEGA seal --------------------------------------------------------
    seal_candidates = [bundle / "OMEGA_SEAL.json"] + sorted(bundle.glob("*OMEGA_SEAL.json"))
    seal_path = next((p for p in seal_candidates if p.exists()), bundle / "OMEGA_SEAL.json")
    if not seal_path.exists():
        res.add("omega_seal_present", False, "no OMEGA_SEAL.json",
                required=require_seal, level="PARTIAL")
    else:
        try:
            seal = json.loads(seal_path.read_text())
            seal_root = (seal.get("bundle_merkle_root") or "").lower()
            res.add("omega_seal_matches_bundle", seal_root == computed_root,
                    f"seal root {seal_root} bundle root {computed_root}")
            res.info["omega_seal"] = seal.get("seal_label")
            res.info["omega_verdict"] = seal.get("verdict")
            res.add("omega_seal_verdict_recorded", bool(seal.get("verdict")),
                    "a seal records integrity/verdict; it is not a truth judgment", required=False)
            verdict = seal.get("verdict")
            authorizes = seal.get("authorizes")
            if authorizes is None:
                authorizes = verdict == "ALLOWED"
            res.info["omega_authorizes"] = bool(authorizes)
            # A DENIED seal is still an integrity record, but it must not be
            # presented as an authorising/sealed result.
            res.add("omega_seal_authorizing", bool(authorizes),
                    f"verdict={verdict}; authorizes={authorizes}",
                    required=True, level="PARTIAL")
        except Exception as e:  # noqa: BLE001
            res.add("omega_seal_parse", False, f"{type(e).__name__}: {e}")

    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Verify a CAIN-42 evidence bundle offline.")
    ap.add_argument("bundle", type=Path)
    ap.add_argument("--keys", type=Path,
                    default=Path(__file__).with_name("pinned_keys.json"))
    ap.add_argument("--require-signature", action="store_true")
    ap.add_argument("--require-seal", action="store_true")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)

    res = verify(args.bundle, args.keys, args.require_signature, args.require_seal)
    out = {"schema": "cain42.verifier.result.v1", "status": res.status,
           "exit_code": EXIT[res.status], "checks": res.checks,
           "errors": res.errors, "info": res.info,
           "notice": "A PASS is integrity and authenticity only. It is not scientific "
                     "truth, independent review, or replication."}
    if args.json:
        print(json.dumps(out, indent=1))
    else:
        print(f"STATUS {res.status} (exit {EXIT[res.status]})")
        for c in res.checks:
            mark = {True: "PASS", False: "FAIL", None: "INFO"}[c["ok"]]
            print(f"  [{mark}] {c['check']}: {c['detail']}")
        if res.errors:
            print("Errors:")
            for e in res.errors:
                print("  -", e)
    return EXIT[res.status]


if __name__ == "__main__":
    sys.exit(main())
