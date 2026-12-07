# clawx.click: inspection procedure

**Role (as claimed):** hardened runtime and evidence surface; local execution boundary, identity and approval features; serves evidence bundles under `/evidence/`. Runtime APIs (`/health`, `/.well-known/*`, `/fabric/*`, `/api/*`) are proxied to the same gateway as cainstudio.online.

| # | Check | How | Distinguish |
|---|---|---|---|
| 1 | Transport and kit release | `site_probe.py`. The previous kit returned **404** here; the 8.0.0 kit must be served | |
| 2 | Status file | `/clawx-status.json` (a 3-site health probe written by the operator) | Self-reported health |
| 3 | Released vs planned | For every feature on the homepage, find evidence of it working (a demo you ran, an evidence bundle with a hash, or a test). Otherwise record it as planned or unverified | |
| 4 | Identity and approval | Approval-required flows (`REQUIRE_APPROVAL`): who approves, and how the approval is bound to the action? Needs a test tenant | |
| 5 | Local execution boundary | Any feature that executes code locally: what isolates it? Needs source and a test environment | |
| 6 | Shared backend | `/.well-known/cain-verification.json` here is the gateway's file. It is the same record, not an independent copy | Same operator, same server |
