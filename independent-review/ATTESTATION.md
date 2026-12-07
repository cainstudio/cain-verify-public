# Detached operator attestation (review-time)

**Status line:** `AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED`

This package now carries a **real Ed25519 signature** over each record bundle,
made with the operator-held key `cain42/evidence/2026-12`. It closes the
detached-signature gap. It does **not** make the signer independent.

## What was signed

| Record | Envelope | Signature result | Seal |
|---|---|---|---|
| KSR-92 | `evidence/ksr92-attested/` | **PASS** | `OMEGA-000002065` ALLOWED |
| KSR-83 | `evidence/ksr83-attested/` | integrity + signature **PASS**; overall **PARTIAL** | `OMEGA-000002051` **DENIED** |

The KSR-83 result is `PARTIAL` because the official seal is a signed denial
(`authorizes=false`). Integrity and authenticity are present; authorisation is
not. Do not describe KSR-83 as sealed.

## What is in the envelope

The attested directories are copies of the published record with two added
files:

- `INDEX.json` — experiment id, the manifest file list, every record hash, the
  Merkle root and the manifest SHA-256.
- `SIGNATURES.json` — key id, algorithm, signed payload and signature.

The historical `evidence/ksr83/` and `evidence/ksr92/` directories, their
`MANIFEST.sha256`, `MERKLE_ROOT.txt` and the seal Merkle roots are unchanged.
The signature is over the canonical payload:

```json
{
  "domain": "cain42.evidence.bundle.v1",
  "experiment_id": "KSR83|KSR92",
  "merkle_root": "<bundle Merkle root>",
  "index_sha256": "<sha256 of INDEX.json>"
}
```

## Verify it yourself

No CAIN engine import, no network:

```bash
python3 -I verifier/cain_verify.py evidence/ksr92-attested \
  --keys verifier/pinned_keys.json --require-signature --require-seal
python3 -I verifier/cain_verify.py evidence/ksr83-attested \
  --keys verifier/pinned_keys.json --require-signature --require-seal
```

Expected:

- KSR-92: `PASS` (exit 0).
- KSR-83: `PARTIAL` (exit 3), with `omega_seal_authorizing: verdict=DENIED`.

The signed payload and the public key pin are in `INDEX.json` and
`verifier/pinned_keys.json`. The private key is not in this package.

## What this proves — and what it does not

**Proves:** the holder of the pinned operator key signed this record at review
time; the manifest files, Merkle root and index hash match.

**Does not prove:** that the operator is independent, that the experiment was
designed or executed correctly, that the scientific claim is true, or that any
external party reviewed or replicated it. The attestation itself says this in
`SIGNATURES.json`.

External reviews: **0**. External replications: **0**.
