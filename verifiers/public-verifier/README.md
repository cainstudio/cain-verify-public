# CAIN-42 Independent Clean-Room Verifier

## Overview
`verify_cain42.py` is a standalone, clean-room cryptographic verifier designed to validate CAIN-42 evidence bundles without importing CAIN runtime packages, contacting external network endpoints, or relying on any UI.

## Capabilities Verified
1. **RFC 8032 Ed25519 Cryptographic Signatures**
2. **RFC 8785 Canonical JSON Determinism**
3. **Quorum Intersection & Arithmetic:** $Q = \lceil(N + f + 1) / 2\rceil$
4. **Commit Certificates:** Requires $2f+1$ distinct signed commits matching sequence and request digest
5. **RFC 6962 Binary Merkle Trees & Root of Roots**
6. **Immunity Registry Regression Pinning** (28 confirmed Byzantine vulnerabilities)

## Execution
```bash
python3 CAIN42_PUBLIC_VERIFIER/verify_cain42.py [BUNDLE_DIRECTORY]
```
Exit code is `0` if all cryptographic checks pass and `1` on any failure.

## Independent review package

For a full third-party review environment — claim register, KSR-83/KSR-92
re-analysis, Phase 3 factorial coverage, tamper suite, negative results,
limitations and reviewer templates — see:

- https://github.com/cainstudio/cain-42-independent-review
- https://cainstudio.online/independent-review.html

Status: **READY FOR INDEPENDENT REVIEW · NOT INDEPENDENTLY REVIEWED · NOT
INDEPENDENTLY REPLICATED**. A verifier pass is integrity, not scientific truth.
