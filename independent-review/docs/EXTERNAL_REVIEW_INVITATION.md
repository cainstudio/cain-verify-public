# Invitation to Independent Review

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

**No one has agreed to review CAIN-42. This document is an invitation, not a
record of participation. There are no reviewer names, institutional
endorsements or approval badges in this package.**

---

## 1. The research question

Does CAIN-42 improve its **ability to improve** across generations, or does it
merely improve performance on a fixed curriculum?

This is the recursive-self-improvement (RSI) question. It is easy to confuse
with ordinary task learning. The published records try to separate:

1. ordinary task learning;
2. within-generation optimisation;
3. knowledge inheritance;
4. cross-generation transfer;
5. recursive improvement;
6. second-order meta-improvement;
7. genuine compounding.

The strongest published results are first-order: certified out-of-closure
invention and inheritance on constructed substrates. The second-order and
compounding claims are **not demonstrated** in the published records.

---

## 2. What is public

| Resource | Location | What it is |
|---|---|---|
| Independent review package | `https://github.com/cainstudio/cain-42-independent-review` | Evidence, verifiers, re-analysis, protocols, templates |
| Upstream repository | `https://github.com/cainstudio/Cain-42` | Full project history and additional records |
| KSR-83 record | `evidence/ksr83/` in the review package | Certified invention, 16 seeds × 10 arms × 6 generations |
| KSR-92 record | `evidence/ksr92/` in the review package | Shared mechanism discovery, 20 × 10 × 13 |
| Curated RSI evidence | `evidence/rsi-evidence-2026-12-05/` | KSR-39..KSR-50, including nulls |
| Evidence index | `SCIENTIFIC_EVIDENCE_INDEX.json` | Machine-readable chain of evidence |
| Claim register | `docs/RSI_CLAIM_REGISTER.md` | Every material claim with status and counterargument |

No engine source, private key, customer data, or live credential is required.
The package is offline and uses only the Python standard library.

---

## 3. What you can check in an hour

```bash
git clone https://github.com/cainstudio/cain-42-independent-review.git
cd cain-42-independent-review
./setup.sh
```

You will get:

- KSR-83 record verification 22/22;
- KSR-92 record verification 15/15;
- an independent re-analysis that reproduces every published contrast;
- a Phase 3 factorial coverage report;
- a tamper suite showing what is caught and what is not;
- a calibration fixture for the statistics.

You can then decide whether the claims are worth a deeper review.

---

## 4. What we are asking you to challenge

In priority order:

1. **C-03 / C-08 — first-order inheritance and reuse.** Do the strongest
   positive results survive an independent task generator and scorer? If not,
   the headline falls.
2. **C-04 — failure-directed diagnosis.** KSR-83 H2b was a null. Design a control
   that isolates diagnosis from pooled evidence. Does the effect survive?
3. **C-05 / C-10 — second-order RSI.** Both records measured a meta-headroom gate
   and failed it. Is there a substrate with real headroom, and can a meta-learner
   capture it at matched budget?
4. **C-06 / C-11 — compounding.** KSR-83's late−early slope is negative; KSR-92's
   compute-matched contrast is null. Is there any positive, replicated
   compounding signal?
5. **C-07 / C-12 — transfer.** Does the mechanism transfer to a genuinely
   different domain?
6. **C-15 / C-16 — evidence.** The tamper suite shows a fully self-consistent
   forgery is accepted. Can you design an external anchor that makes it
   detectable?
7. **C-20 — contamination.** Can you show that the held-out tasks were, or were
   not, seen during development?

You do not have to accept the framing. If you think the claim register is wrong,
say so and publish your own.

---

## 5. What we are not asking

- We are not asking for an endorsement.
- We are not asking you to keep findings confidential, except for a reasonable
  security disclosure window.
- We are not asking you to use CAIN's evaluator, generator, or infrastructure.
- We are not asking you to sign an NDA for the public record.
- We are not offering a badge, a logo, or a "partner" label.
- We are not claiming that anyone has already reviewed the work.

---

## 6. Suitable communities and specialties

We are inviting researchers in:

- recursive self-improvement and meta-learning;
- continual learning and catastrophic forgetting;
- AI evaluation, benchmark design and contamination;
- reproducibility and open science;
- applied statistics and experimental design;
- cryptography and software supply-chain security;
- multi-agent systems and governance.

A useful review can come from a single researcher with one week and a laptop.
You do not need a lab. You do need to be willing to publish the result,
including a negative one.

We are not naming individuals or institutions in this document. Naming someone
would imply that they have agreed, and none has.

---

## 7. Practical requirements

| Item | Requirement |
|---|---|
| Compute | A laptop is enough for record-level verification; an independent replication needs 1–4 CPU-hours for a small constructed study |
| Cost | $0 API for the core records; an independent replication may cost compute only |
| Data | Public; no personal data |
| Code | Public; standard library only |
| Access | No credentials, no NDA for the public record |
| Time | 1 hour for orientation; 1 day for a design review; 1 week for a replication |
| Output | A report you publish under your own control |

If you need funding or compute, say so. We will disclose whether it was provided
and will record a funded review as `PAID_OR_AFFILIATED`, not as unaffiliated.

---

## 8. Evidence format

- Raw JSON records with SHA-256 manifests.
- Merkle roots.
- Preregistrations with hashes.
- Record-level verifiers (zero CAIN imports).
- A machine-readable evidence index.
- Claim register with per-claim status.
- Negative results and failure registries.
- Reproduction protocol and templates.

If a record is missing, say so. The package lists what cannot be reproduced
(`docs/INDEPENDENT_REPRODUCTION_GUIDE.md`).

---

## 9. Limitations you should know before accepting

- The engine source is withheld. You cannot re-execute the invention engine.
- The task generator is internal. The held-out split is real within the
  generator, but the generator is not independent.
- The evaluator is internal. The public verifiers are record-level.
- No external timestamp fixes the preregistration freeze.
- No blinded external novelty judge has scored KSR-83.
- A fully self-consistent forgery passes the record-level verifier.
- No external review or replication exists.
- The second-order and compounding claims are null or negative in the published
  records.

These are not hidden in an appendix. They are in the first document you will
read.

---

## 10. How to respond

Open an issue on the review repository, or email the contact below. A short
message is enough:

> "I am [name/independent], I work on [area], I am interested in [claim]. I can
> spend [time]. I have / do not have a conflict of interest. I intend / do not
> intend to publish."

You do not need to ask permission to review. The package is public. If you want
to be listed as a reviewer after you publish, say so; otherwise you will not be
listed.

**Contact:** `security@cainstudio.online` (general), or open a public issue.

---

## 11. What happens after a review

- Your report stays yours. CAIN may link to it with your permission.
- The evidence index will record the review only if you consent.
- A negative finding will be added to `docs/NEGATIVE_RESULTS.md` and the claim
  register will be downgraded if warranted.
- A critical security finding will be handled under coordinated disclosure.
- No review will be described as an endorsement.

The goal is not to collect logos. It is to find out what is true.
