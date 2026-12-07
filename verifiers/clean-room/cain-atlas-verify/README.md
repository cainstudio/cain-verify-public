# cain-atlas-verify

A **clean-room** independent verifier for CAIN ATLAS federated assurance certificates. It has **zero CAIN imports**:
it reimplements canonical serialization (sorted keys, no whitespace, ASCII JSON), domain-separated SHA-256 digests,
and Ed25519 verification from the published specification, then recomputes the verdict from the certificate body.

It never trusts CAIN's own `verified` flag.

## Usage

```bash
python verify.py certificate <file.json> [--pinned-pub B64] [--now EPOCH] [--action CLASS] [--amount N]
python verify.py bundle      <dir> [--pinned-pub B64] [--now EPOCH]
```

Exit code `0` iff every artifact verifies. Requires `cryptography` (Ed25519).

## What it checks

- the canonical digest of the body;
- the Ed25519 signature, optionally against a pinned signer public key;
- all required bindings are present (agent, organization, assurance level, evidence digest, validity, nonce,
  permitted action classes, consequence ceiling);
- revocation state is not REVOKED; the certificate is not expired (when `--now` is given);
- the requested action class is permitted; the transaction amount is within the limit.

## What it does NOT do

It does not prove the agent is safe, does not contact CAIN, does not grant authority, and does not replace a
third-party audit. It is a verification aid.
