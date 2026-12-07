# CAIN-42 Auditor Kit — public verification subset

This directory contains the reusable part of the CAIN-42 auditor kit: a
stdlib-only evidence verifier, its adversarial fixtures, the fault campaign, the
release public key, and the schemas. It lets an engineer who has never seen
CAIN-42 check a published evidence package **without trusting the developer's
success messages**.

The full auditor kit also bundles the vendor's own signed evidence records and
its internal IP/valuation records. That material is **not** published here: it
is vendor financial evidence, not verification tooling. Reviewers who need it
can request it under a review agreement.

## What is here

| Path | What it is |
|---|---|
| `cain_evidence_verify.py` | Standalone verifier (imports nothing from CAIN). `verify`, `inspect`, `merkle-demo` |
| `fault-campaign/` | Reproducible fault-injection campaign |
| `signatures/`, `release_key.json` | Public release key and detached signatures |
| `package/VERIFIER/` | The CAIN-52 package verifier |
| `package/SCHEMAS/` | JSON schemas |
| `package/FIXTURES/` | Positive and adversarial test archives (hostile test data) |
| `package/` docs | Runbook, threat model, keys/trust, known limitations, per-site audit procedures |

## Run it

```bash
python3 cain_evidence_verify.py merkle-demo
python3 cain_evidence_verify.py verify <bundle.json> --pins <pins.json>
python3 cain_evidence_verify.py inspect <bundle.json>
```

Exit codes: `0 VALID`, `2 INVALID`, `3 UNVERIFIABLE`, `4 DISPUTED`, `5 REVOKED`,
`6 INCOMPLETE`.

## What this kit is not

It is not an audit and it certifies nothing. Everything it checks was produced by
the developer. The platform's own release status is `RELEASE_GATE_BLOCKED`
(`production_ready: false`), and this kit does not change that. A passing kit run
is record integrity, not independent truth.

Status: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED.
