# External Dual-TSA RFC 3161 Trusted Timestamp Anchor

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

This directory holds **two independent, review-time RFC 3161 trusted timestamps**
issued by public commercial PKI Time Stamping Authorities (**DigiCert** and
**Sectigo**) over `rfc3161/ANCHOR_MANIFEST.json`. Both verify offline directly
against your operating system's standard trusted root CA store — no
operator-supplied CA certificates are required.

`ANCHOR_MANIFEST.json` commits the exact SHA-256 digests of 15 immutable
cryptographic and preregistration artifacts:

- `verifier/pinned_keys.json` (all 4 active Ed25519 signing public keys)
- `evidence/ksr92-attested/{INDEX.json,SIGNATURES.json,MANIFEST.sha256,MERKLE_ROOT.txt,KSR92_OMEGA_SEAL.json}`
- `evidence/ksr83-attested/{INDEX.json,SIGNATURES.json,MANIFEST.sha256,MERKLE_ROOT.txt,KSR83_OMEGA_SEAL.json}`
- `evidence/ksr92/KSR92_PREREGISTRATION.json` and `evidence/ksr83/KSR83_PREREGISTRATION.json`
- `benchmarks/heldout/run-2026-12-07/COMMITMENT.json` and `benchmarks/crossgen/PREREGISTRATION.json`

## Offline verification

```bash
python3 anchors/verify_rfc3161.py
```

Or directly with OpenSSL against the system root CA store:

```bash
openssl ts -verify \
  -data anchors/rfc3161/ANCHOR_MANIFEST.json \
  -in anchors/rfc3161/digicert.tsr \
  -CAfile /etc/ssl/certs/ca-certificates.crt

openssl ts -verify \
  -data anchors/rfc3161/ANCHOR_MANIFEST.json \
  -in anchors/rfc3161/sectigo.tsr \
  -CAfile /etc/ssl/certs/ca-certificates.crt
```

## Honest scope and limitations

- **What this proves:** the 15 anchored files (including the pinned Ed25519
  public keys and attested bundle signatures) existed in this exact byte state
  at the UTC times independently signed by DigiCert and Sectigo on 2026-12-07.
  Any post-anchor substitution of the pinned keys or attested bundles is
  cryptographically detectable against these independent public-PKI tokens.
- **What this does NOT prove:** these are **review-time** anchors. They do
  **not** retroactively prove that KSR-83 or KSR-92 preregistrations were frozen
  before their original runs, nor do they constitute scientific approval,
  independent human review, or external replication.
