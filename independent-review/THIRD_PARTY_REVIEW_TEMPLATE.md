<!-- Root-level copy for the Phase 9 deliverable index. Canonical copy: docs/THIRD_PARTY_REVIEW_TEMPLATE.md -->

# Third-Party Review Template

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

This template is for an independent reviewer. It is not an endorsement, and using
it does not grant CAIN-42 any right to describe you as an approver. Publish your
report under your own control.

---

## 1. Reviewer identification

| Field | Value |
|---|---|
| Name | |
| Affiliation (or "independent / unaffiliated") | |
| Contact (optional, public) | |
| Review date | |
| Package commit reviewed | |
| Upstream record commit(s) | |
| Conflict of interest | |
| Funding (if any) | |
| Paid or affiliated? | Yes / No |

If paid or affiliated, the review is recorded as `PAID_OR_AFFILIATED`, not as an
unaffiliated review.

---

## 2. Scope

Claims reviewed (list IDs from `docs/RSI_CLAIM_REGISTER.md`):

- [ ] C-02
- [ ] C-03
- [ ] C-04
- [ ] C-05
- [ ] C-06
- [ ] C-07
- [ ] C-08
- [ ] C-09
- [ ] C-10
- [ ] C-11
- [ ] C-12
- [ ] C-13
- [ ] C-14
- [ ] C-15
- [ ] C-16
- [ ] C-17
- [ ] C-18
- [ ] C-19
- [ ] C-20

Claims explicitly not reviewed:

---

## 3. Method

| Item | Value |
|---|---|
| Environment (OS, Python, hardware) | |
| Package commit | |
| Commands run | |
| Record-level verification? | Yes / No |
| Independent re-analysis? | Yes / No |
| Independent task generator? | Yes / No |
| Independent scorer? | Yes / No |
| Blinded evaluation? | Yes / No |
| External timestamp used? | Yes / No |
| Network used? | Yes / No |

Attach command transcripts or a log file. Do not paraphrase a passing test; show
the output.

---

## 4. Results by claim

For each claim reviewed:

| Claim | Published status | Your status | Evidence | Notes |
|---|---|---|---|---|
| | | | | |

Allowed statuses: `Demonstrated`, `Supported but preliminary`,
`Partially supported`, `Not demonstrated`, `Contradicted`,
`Not independently reproduced`.

Do not collapse the claims into a single overall PASS. If you must give a summary,
use a sentence that preserves the distinctions, e.g.:

> "First-order inheritance reproduced at record level; second-order and
> compounding claims not demonstrated; no external replication performed."

---

## 5. Findings

### CRITICAL

| ID | Finding | Evidence | Expected vs observed | Remediation | Retest |
|---|---|---|---|---|---|
| | | | | | |

### HIGH

| ID | Finding | Evidence | Expected vs observed | Remediation | Retest |
|---|---|---|---|---|---|
| | | | | | |

### MEDIUM

| ID | Finding | Evidence | Expected vs observed | Remediation | Retest |
|---|---|---|---|---|---|
| | | | | | |

### LOW

| ID | Finding | Evidence | Expected vs observed | Remediation | Retest |
|---|---|---|---|---|---|
| | | | | | |

### INFORMATIONAL

| ID | Finding | Evidence | Note |
|---|---|---|---|
| | | | |

A finding is not resolved until a retest confirms the fix. Do not accept a
promise.

---

## 6. Reproduction status

Select one:

- [ ] `RECORD_LEVEL_REPRODUCED` — hashes and published statistics recompute; no
      new experiment.
- [ ] `PARTIAL_REPRODUCTION` — some components re-executed, others not; state
      exactly which.
- [ ] `INDEPENDENT_REPLICATION` — independent generator, scorer and analysis; a
      consistent result.
- [ ] `REVIEW_COMPLETED_NO_REPLICATION` — review done, no replication attempted.
- [ ] `FAILED_TO_REPRODUCE` — a check failed; state what and why.

Never label record-level verification as replication.

---

## 7. What you could not test

List every component you could not test and why:

- engine source withheld;
- no private keys;
- no live infrastructure;
- no external timestamp;
- no independent generator;
- compute limits;
- time limits;
- legal/NDA limits.

This section is required. A review with no limitations is not credible.

---

## 8. Strongest counterargument

State the strongest argument against the claim you reviewed, even if you reject
it. Example:

> "The KSR-83 inheritance gain could be explained by the COMPUTE_2X control
> matching or exceeding FULL (−0.089), so the gain may reflect more attempts
> rather than the recursive mechanism."

Then state whether the evidence rules it out. If it does not, downgrade the
claim.

---

## 9. Falsifiers

For each claim you reviewed, state what evidence would change your mind:

| Claim | Falsifier |
|---|---|
| | |

---

## 10. Overall statement

Write 3–10 sentences. Include:

- what you verified;
- what you did not verify;
- what you believe is supported;
- what you believe is not supported;
- whether you attempted a replication;
- whether your review was paid or affiliated.

Do not use "approved", "certified" or "endorsed" unless your own process grants
those terms and you define them.

---

## 11. Publication and linking

- [ ] I will publish this report in a repository I control.
- [ ] CAIN-42 may link to my report without editing it.
- [ ] CAIN-42 may quote the overall statement verbatim.
- [ ] CAIN-42 may **not** describe me as an endorser or approver.
- [ ] I prefer to remain anonymous in CAIN's public index (the report can still
      be public).

Signature (optional):

Date:

---

## 12. Machine-readable attestation

Complete `templates/REVIEW_ATTESTATION.json` if you want your review to be
indexed. The schema is deliberately narrow: it records what you did, not a
badge. CAIN will not alter it.

If you do not want to be indexed, do not complete it. A public report is enough.
