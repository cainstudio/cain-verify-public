# cainstudio.online: inspection procedure

**Role (as claimed):** product home and hosted decision runtime ("CAIN DECIDES"); verification center; evidence registry; signup and billing.

| # | Check | How | Distinguish |
|---|---|---|---|
| 1 | HTTPS, HSTS, redirect, certificate | `site_probe.py` | Transport only |
| 2 | Current kit release | `/evidence/auditor-kit/8.3.3/` serves the ZIP, `.sha256`, `cain42_verify.py`, the status records and `benchmark-8.3.3.json` | Integrity is checked by the verifier, not by the page |
| 3 | Discovery record | `/.well-known/cain-verification.json`: `auditor_kit.version`, `zip_sha256`, `production_ready: false` | |
| 4 | Older kit | `/evidence/verify/cain42-verify.zip` must be marked superseded. It shipped its own trust anchor (KNOWN_LIMITATIONS 13–16) | |
| 5 | Decision demo | `POST /fabric/try` with `{}` returns a canned scenario verdict (`REQUIRE_APPROVAL`). This is a demo, not an execution path | Reachable demo ≠ enforced boundary |
| 6 | Public claims | Compare homepage and verification-center statements with `CLAIM_EVIDENCE_MATRIX.json`. Anything stronger than its claim's status is a finding | |
| 7 | Customer flows (signup, API keys, billing) | Only with a test account the owner has authorised. Do not create load | Untested unless you did it |
| 8 | Finding submission | `/api/v1/audit/disclosure-policy`; submitting a test finding is allowed only if the policy permits it | |
