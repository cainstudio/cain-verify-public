# Public Surface Update Log

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

This log records where the independent-review section and canonical publication
state were deployed, verified by live HTTP checks on 2026-12-07 (`scripts/audit/ksr93_live_audit.py`).

| Surface | Source changed | Live check (2026-12-07) | Note |
|---|---|---|---|
| GitHub `cainstudio/cain-42-independent-review` | Yes | **Live 200** | Public repository; GitHub Actions CI passes on Python 3.10, 3.11, 3.12 |
| CAIN Studio status page `https://cainstudio.online/independent-review.html` | Yes | **Live 200** | Deployed to gateway web root and verified |
| MCPGate status page `https://mcpgate.online/independent-review.html` | Yes | **Live 200** | Deployed and verified |
| ClawX status page `https://clawx.click/independent-review.html` | Yes | **Live 200** | Deployed and verified |
| Canonical state `/publication-state.json` (all 3 domains) | Yes | **Live 200 (identical SHA-256)** | Distinguishes KSR-92 (`OMEGA-000002065`, experiment seal) from `OMEGA-000002069` (content ledger) |
| Three-site homepages (`cainstudio.online`, `mcpgate.online`, `clawx.click`) | Yes | **Live 200 (0 discrepancies)** | All 3 show KSR-92, `AGI: NOT ESTABLISHED`, `RSI: EXPERIMENTAL`, `0` external reviewers |
| Keystone public key `/keystone/public-key` (all 3 domains) | Yes | **Live 200** | Valid 32-byte Ed25519 key reachable on all 3 domains |
| Public evidence paths `/evidence/` (cainstudio + clawx) | Yes | **Live 200** | 39/39 canonical auditor paths resolve; 250/250 same-origin links pass |
| External RFC 3161 anchors (`anchors/rfc3161/{digicert,sectigo}.tsr`) | Yes | **Verified offline** | Dual-TSA public-PKI timestamps (DigiCert + Sectigo) verify against OS root CAs |
| Public verifier docs (`CAIN42_PUBLIC_VERIFIER/README.md`, `public-verifiers/README.md`) | Yes | Committed | Links to the review package |

## What a live surface must show

- READY FOR INDEPENDENT REVIEW: YES
- INDEPENDENTLY REVIEWED: NO (0 reviewers)
- INDEPENDENTLY REPLICATED: NO (0 replications)
- AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED
- A link to the public evidence and reviewer instructions
- No fabricated reviewer names, affiliations or badges

If a surface shows anything stronger, it is wrong.
