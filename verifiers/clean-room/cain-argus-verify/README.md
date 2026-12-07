# cain-argus-verify

A **clean-room** independent verifier for CAIN ARGUS assurance artifacts. It has **zero CAIN imports**: it
reimplements canonical serialization (sorted keys, no whitespace, ASCII JSON), domain-separated SHA-256 digests, and
Ed25519 verification from the published specification, then recomputes the ARGUS verdict from the artifact body.

It never trusts CAIN's own `verified` flag.

## Usage

```bash
python verify.py certificate <file.json> [--pinned-pub <b64>] [--now <epoch>] [--independent-roots N]
python verify.py assurance   <file.json> [--pinned-pub <b64>]
python verify.py bundle      <dir> [--pinned-pub <b64>] [--now <epoch>]
```

Exit code `0` iff every artifact verifies. Requires `cryptography` (Ed25519).

## What it checks (certificate)

- the canonical digest of the body;
- the Ed25519 signature, optionally against a pinned signer public key;
- the assurance state is one of VERIFIED / MONITORED / RECERTIFIED;
- revocation is not REVOKED; behavioral deviation does not exceed the anomaly threshold;
- evidence independence is not CORRELATED / INSUFFICIENT / UNKNOWN;
- at least `--independent-roots` distinct evidence roots;
- the certificate is not expired (when `--now` is given);
- the certificate is bound to a lease digest and an assurance digest.

## What it does NOT do

It does not prove the agent is safe, does not contact CAIN, does not grant authority, and does not validate the
assurance object's semantics beyond the certificate bindings. It is a verification aid, not a third-party audit.
