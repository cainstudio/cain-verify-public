# Status statement

This file is the canonical status line for this repository. Do not cite anything
here without it.

```
AGI:               NOT ESTABLISHED
RSI:               EXPERIMENTAL (Pathways 1-3 only; zero neural weight modification)
LEVEL E:           NOT ESTABLISHED
External benchmarks: 0 completed (8 audited, all BLOCKED)
Independent reproductions: 0
Independent reviewers: 0
Third-party audit: none
SOC 2 / ISO 42001: none
Patent: none
Hardware attestation: none (no TEE on any host)
```

## What "verification" means here

1. **Record-level verification** — recompute hashes and statistics from published
   rows. Fully offline and possible today. This is what `./verify.sh` does.
2. **Partial reproduction** — re-run part of the analysis or a reference scorer on
   published tasks. Possible for the analysis; not for the withheld engine.
3. **Independent replication** — an unaffiliated party runs the experiment with an
   independent generator, scorer and analysis under a protocol fixed in advance.
   **Not yet done.** This repository provides the protocol and the tooling.

Never describe (1) as (3).

## What a green `./verify.sh` proves

- The bytes in the published bundles are internally consistent.
- Signatures, digests, Merkle paths and quorum arithmetic check out against the
  public keys the verifier is told to trust.
- The verifiers reject the included tamper fixtures.

It does **not** prove:

- that the underlying scientific claim is true;
- that the model or engine is correct;
- that the results generalize;
- that the vendor's key was not used to sign something wrong;
- that any external benchmark was passed.

## Source

Mirrors `clawx-site/agi-rsi/AGI_RSI_DECLARATION.md` and `KNOWN_LIMITATIONS.json`
from FIRME AI CORPORATION's published evidence surface.
