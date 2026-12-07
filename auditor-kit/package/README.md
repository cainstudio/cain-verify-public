# CAIN-42 Auditor Kit 8.3.3 — public subset

This kit lets an engineer who has never seen CAIN-42 check what its developer
publishes, **without trusting the developer's success messages**.

**What CAIN-42 claims to be.** A runtime that sits between autonomous AI agents
and the actions they take:
`AGENT PROPOSES -> CAIN DECIDES -> MCPGATE ENFORCES -> SYSTEM EXECUTES -> EVIDENCE REMEMBERS`.

**What this kit is NOT.** It is not an audit and it does not certify anything.
Nothing here is independent review: everything was produced by the developer.
The platform's own release status is **`RELEASE_GATE_BLOCKED`
(`production_ready: false`)**, and this kit's quality does not change that.

## Public-release note

This is the verification subset. The vendor's own signed evidence records
(`EVIDENCE/`), the internal IP/valuation records (`IP_AND_VALUATION.md`,
`CLAIM_EVIDENCE_MATRIX.json`, `EVIDENCE/ip_valuation/`), and fixtures that embed
those records are **intentionally excluded**. They are vendor financial evidence,
not tooling, and are available to reviewers on request.

## Start here

| Time | Do this | File |
|---|---|---|
| 42 s | Initial evidence verdict on a package you supply | `QUICKSTART.md` |
| 15 min | Optional time-boxed technical triage (not an audit) | `HUMAN_REVIEW/TRIAGE_15MIN.md` |
| days | Full audit plan | `FULL_AUDIT_RUNBOOK.md`, `HUMAN_REVIEW/FULL_AUDIT_PLAN.md` |
| — | AI-assisted review with a structured, citation-checked output | `AI_REVIEW/INSTRUCTIONS.md` |

## Read before you trust anything

- `ASSURANCE_MODEL.md` — nine properties that are **not** interchangeable:
  integrity, authenticity, provenance, reproducibility, claim substantiation,
  independent reproduction, independent human review, AI-assisted review, and
  production readiness. It says what each verdict proves.
- `KEYS_AND_TRUST.md` — obtain the publisher key **out of band**; the verifier
  never trusts a key shipped inside a package.
- `KNOWN_LIMITATIONS.md` — every material limitation we know about.

## Layout

`VERIFIER/` stdlib-only verifier · `SCHEMAS/` JSON schemas · `FIXTURES/` positive
and adversarial archives · `TESTS/` fixture suite · `BENCHMARKS/` timing harness ·
`PLATFORM_AUDIT/` per-site procedures · `DISTRIBUTED_SYSTEMS/` fault model ·
`HUMAN_REVIEW/` worksheets · `AI_REVIEW/` instructions · `SIGNATURES/` key
information.

Requirements: Python 3.9+. No other packages, no network access.
