# CAIN-42 · Public Verification Surface

This repository contains **only the parts of CAIN-42 that let an outside party check
CAIN-42 evidence**. It contains no trust-kernel source, no policy or risk engine, no
consensus implementation, no model weights, and no private keys.

> **Status:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED
>
> 0 official external benchmarks completed · 0 independent external reproductions.
> A verifier pass proves **integrity of a record**, not the truth of a scientific claim.
> See [`STATUS.md`](STATUS.md) before citing anything in this repository.

## Why this exists

Verification has two halves:

| Half | Question | Where it lives |
|---|---|---|
| **Checker** | "Can I recompute your claim from the bytes you published?" | **This repository** |
| **Maker** | "How do you decide allow/deny, and how do you generate improvements?" | Private. Deliberately not here. |

Publishing the checker is what makes independent review possible. Publishing the maker
would transfer the defensible IP and still would not constitute verification. This
repository is the checker.

## Quickstart

```bash
git clone https://github.com/cainstudio/cain-verify-public.git
cd cain-verify-public
./verify.sh
```

`verify.sh` works offline. It requires Python 3.10+ and the `cryptography` package
(`pip install cryptography`). Exit code `0` means every check in this repository passed.

To also run the full independent re-analysis and tamper suite:

```bash
./verify.sh --full
```

## What is inside

| Path | What it is | What it proves |
|---|---|---|
| `verifiers/public-verifier/` | `CAIN42_PUBLIC_VERIFIER/verify_cain42.py`, zero CAIN imports | Ed25519 (RFC 8032), canonical JSON (RFC 8785), quorum arithmetic, `2f+1` commit certificates, RFC 6962 Merkle root-of-roots, equivocation and rejoin proofs |
| `verifiers/clean-room/` | 19 independent `cain-*-verify` verifiers | Each re-derives one evidence family's verdict from the serialized bytes: chain, witness, mission journal, oracle, causality, execution integrity/truth, federation, mesh, interop, convergence, reality, atlas, argus, action-commit, launchpad, mission, mission-control, hardware (E1) |
| `human-verification-kit/` | Self-contained offline kit (manifests, Merkle fixtures, public keys, negative tests, 7-gate policy) | Artifact digests, PBFT quorum certificate, Merkle inclusion/consistency, release-gate fail-closed behaviour |
| `auditor-kit/` | `cain_evidence_verify.py`, fault campaign, 30+ tamper fixtures | Whether a submitted evidence package is authentic, complete, non-stale, and internally consistent |
| `independent-review/` | Snapshot of the published reviewer package (KSR-83, KSR-92, re-analysis, tamper suite, negative results) | Record-level recomputation of published statistics and honest negative results |
| `evidence-schema/` | Published evidence, identity and proof-carrying-action schemas | The on-the-wire format, so anyone can rebuild a verifier |
| `fixtures/sample-evidence-bundle/` | A signed sample evidence bundle | A known-good input for the public verifier |

Canonical upstream for the reviewer package:
<https://github.com/cainstudio/cain-42-independent-review>.

## What is intentionally absent

The following are **not** in this repository and will not be released here:

- the 16-stage causal decision pipeline / trust kernel;
- the asymmetric temporal trust evaluator;
- single-use argument-bound approval and revocation logic;
- MCPGate policy, risk and blast-radius scoring;
- the PBFT consensus implementation (only its **verifier** is public);
- causal world-model selection and the RSI meta-proposer / archive selection heuristics;
- memory authority and consolidation algorithms;
- signing keys, key management, and the builder side of the evidence fabric;
- accepted-mutation lineage and evaluation corpora.

## Honest limits

- A verifier pass is **integrity, not scientific truth**. A perfectly signed wrong
  prediction is still wrong.
- The evidence in the reviewer package is **self-generated and signed with a
  vendor-controlled key**. No independent witness, no TEE, no third-party audit.
- No official external benchmark (ARC-AGI-2/3, METR, SWE-bench Pro, LiveCodeBench,
  CLADDER, OSWorld/WebArena) has been completed. All are `BLOCKED`.
- Zero external researchers have reproduced the published runs.

## License

Apache License 2.0. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
The vendored evidence records in `independent-review/` retain their original
provenance and licenses.
