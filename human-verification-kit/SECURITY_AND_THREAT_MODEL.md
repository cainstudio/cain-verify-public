# Security & Threat Model: CAIN-42 Verification Kit

## 1. What This Offline Verifier Proves
1. **Mathematical Quorum Validity:** Proves that the commit certificate carries at least $Q=3$ valid, distinct Ed25519 signatures from authorized cluster nodes over the exact RFC 8785 canonical payload.
2. **Merkle Proof Integrity:** Validates RFC 6962 inclusion and consistency proofs against positive and negative test fixtures.
3. **Evidence Immutability:** Validates that all evidence files match the SHA-256 digests in the signed manifest.
4. **Release Gate Consistency:** Validates that the 7 mandatory release gates are evaluated fail-closed, with unprovisioned multi-cloud infrastructure (GATE-2) and unsigned third-party audit (GATE-6) strictly recorded as BLOCKED.

## 2. What This Offline Verifier Does Not Prove
1. **Live Cloud State:** It cannot magically observe remote cloud instances from a disconnected machine.
2. **Hardware Enclaves:** It verifies software evidence; it does not attest physical processor state.
3. **Implementation Correctness:** It verifies cryptographic evidence receipts and test outputs, not the entire proprietary compiler pipeline.
4. **Independent Audit:** Self-run local verification is NOT an independent third-party audit. GATE-6 remains BLOCKED.
