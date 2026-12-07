# Independent Reviewer Handbook

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

This handbook is written for a researcher who has never seen CAIN-42 and does not
want to read its architecture. It tells you what is claimed, what is actually
published, what you can check in an hour, what you can check in a day, and what
cannot be checked without the withheld engine.

You do not need to sign an NDA. You do not need to contact the authors. You do
not need to trust the authors' evaluator. You do need to be willing to publish
your result, including a negative one.

---

## 0. Ground rules

1. **You are reviewing claims, not a company.** The unit of review is a numbered
   claim in `docs/RSI_CLAIM_REGISTER.md`, not the project's self-description.
2. **A passing hash is not a true result.** The package includes a test that
   demonstrates a fully self-consistent forgery is accepted by the record-level
   verifier (`adversarial/TAMPER_TEST_RESULTS.json`, T6). Integrity and truth are
   different properties.
3. **A seal is not a review.** OMEGA seals record operator-signed integrity at a
   point in time. They are not endorsements and they are not external.
4. **Do not upgrade a claim because the authors are transparent about a
   limitation.** Transparency is necessary, not sufficient.
5. **Do not downgrade a claim merely because the task is synthetic.** Constructed
   benchmarks can support narrow causal claims. They cannot support general RSI.
6. **Publish the null.** If a check fails, that is a result. Do not average it
   away.

---

## 1. What is being claimed

Read `docs/CAIN-42_RESEARCH_OVERVIEW.md` (10 minutes) and the claim register
(20 minutes). The short version:

| Claim family | Current status | What would change it |
|---|---|---|
| Certified out-of-closure invention (KSR-83) | Supported but preliminary | An independent task generator and a blinded novelty judge, or a failed replication |
| First-order inheritance (KSR-83, KSR-92) | Supported but preliminary | A replication where the inheritance advantage disappears under an independent evaluator |
| Failure-directed invention (KSR-83) | Partially supported | A control that isolates diagnosis from pooled evidence (H2b was null) |
| Second-order meta-improvement | **Not demonstrated** | A preregistered study with real meta-headroom and a gain at matched budget |
| Generational compounding | **Not established / contradicted** | A positive, replicated late−early slope that beats RESET and compute-matched controls |
| Cross-domain transfer | **Not demonstrated** | A significant, replicated transfer to a genuinely different domain |
| AGI / Level E | **Not established** | Extraordinary evidence, not a benchmark win |

---

## 2. One-hour checks (record level)

```bash
git clone https://github.com/cainstudio/cain-42-independent-review.git
cd cain-42-independent-review
./setup.sh
```

Then inspect:

- `verification/VERIFICATION_REPORT.json` — every hash, manifest, Merkle root and
  vendor-verifier result.
- `analysis/REANALYSIS_RESULTS.json` — independent recomputation of every KSR-83
  and KSR-92 contrast, with t, p, CI, effect size and Holm correction.
- `analysis/PHASE3_FACTORIAL_GAP.json` — which RSI factorial cells exist and
  which are missing.
- `adversarial/TAMPER_TEST_RESULTS.json` — what tampering is caught and what is
  not.

At this point you can already answer:

- Do the published numbers recompute from the published raw data? (Yes, to
  numerical tolerance.)
- Does the package claim external review? (No.)
- Does the vendor verifier detect a fully re-forged self-consistent record? (No;
  T6. This is a fundamental limit, not a bug in the verifier.)

### Exercises that take minutes

1. Change one byte in `evidence/ksr83/KSR83_STATISTICS.json` and run the vendor
   verifier. It must fail. Restore the file with `git checkout`.
2. Recompute one contrast by hand from `evidence/ksr83/KSR83_STATISTICS.json`
   (`arms[arm].raw.late_success`) and compare it to the published `diff`.
3. Take KSR-92 H8 (second-order RSI) and compute the 95% CI yourself. Notice
   that the t interval includes zero while a percentile bootstrap interval in
   this package slightly excludes zero. The preregistered test is the t test and
   Holm correction; the bootstrap is reported for transparency, not to rescue
   the claim. This is exactly the kind of analysis choice a reviewer should
   challenge.

---

## 3. One-day checks (design and statistics)

Read `docs/EXPERIMENTAL_METHODOLOGY.md`, `docs/STATISTICAL_VALIDATION.md` and
`docs/BENCHMARK_SPECIFICATIONS.md`. Then check:

### 3.1 Preregistration integrity

- KSR-83 preregistration hash: `b2ccb094…` (full value in the record).
- KSR-92 preregistration hash: `1ab7cba0…`.
- Were the primary outcomes fixed before the confirmatory run? The records say
  yes; the package cannot prove the wall-clock ordering without an external
  timestamp. A reviewer should demand an external timestamp (OpenTimestamps,
  a public ledger, or a third-party archive) for the next study.
- Were H3/H4 in KSR-83 preregistered as blocked? Yes. They are reported as
  secondary, not rescued.

### 3.2 Multiplicity and selection

- KSR-83 uses Holm over seven preregistered primaries.
- KSR-92 uses Holm over its paired comparisons.
- Check that no additional arm was added after freeze. The records include the
  pilot disclosure and the excluded/blocked tests.
- Check that `p < .05` is not treated as practical significance. The package uses
  SESOI (0.05 for KSR-83, 0.02 for KSR-92) and reports `SIGNIFICANT_BELOW_SESOI`
  where relevant.

### 3.3 Independent units

- Are the 16 or 20 seeds independent? They are seeded runs of a deterministic
  simulator. They are independent draws conditional on the generator, but they
  are not independent tasks from an external distribution.
- Are repeated measurements of the same lineage treated as independent? Check
  the aggregation: KSR-83 aggregates per seed, KSR-92 aggregates generations
  7–9 per seed. Do not let a reviewer treat 16 seeds × 6 generations as 96
  independent samples.

### 3.4 Negative controls

- KSR-83: NO_INHERITANCE, NO_DIAGNOSIS, SHUFFLED_FAILURE_MEMORY, COMPUTE_2X.
- KSR-92: NO_SHARING, TASK_SPECIFIC_FIT, RANDOM_SHARED_MODEL, SHUFFLED_TASKS,
  SHUFFLED_ARGUMENTS, NO_INVARIANCE_LEARNING, FROZEN_DISCOVERY, RESET_DISCOVERY,
  COMPUTE_MATCHED_NONRECURSIVE.
- Ask of each: does the control isolate the causal mechanism, or does it perturb
  a secondary pathway? KSR-83's H2b null is an example of a control that did not
  isolate the intended pathway.

---

## 4. One-week checks (replication and adversarial evaluation)

You will need your own task generator and evaluator. The package gives you a
frozen template: `docs/PHASE3_PREREGISTRATION_TEMPLATE.json`.

Minimum credible replication:

1. **Write the task generator yourself.** Do not use CAIN's generator or its
   task families. Freeze the generator and its seeds before running.
2. **Hold out tasks.** The evaluated tasks must never be visible to the system
   during development. Publish a commitment to the held-out set before the run.
3. **Write the scorer yourself.** Do not import CAIN code. If the task is
   deterministic, publish a reference scorer and a set of known-answer tests.
4. **Match budgets.** Count candidate evaluations, solver calls, wall time and
   any model calls. A win at 2× compute is not a win.
5. **Include the ten arms** in `docs/PHASE3_PREREGISTRATION_TEMPLATE.json`
   (RESET, RANDOM, FROZEN, ADAPTIVE, INHERITANCE, NO-META, NO-TRANSFER,
   SINGLE-GENERATION, MULTIGENERATIONAL, RECURSIVE-META-IMPROVEMENT).
6. **Predefine the primary outcome, SESOI, alpha, correction, stopping rule and
   exclusions.** Publish them before the run.
7. **Blind where possible.** At minimum, the scorer should not know which arm
   produced a record. For novelty, use an external blinded judge.
8. **Publish failures.** Every dropped seed, failed arm and null contrast stays
   in the record.

A replication is not "the same code produced the same JSON." It is an
independent implementation, an independent task distribution and an independent
analysis that tests the same claim.

---

## 5. What cannot be reproduced from this package

| Missing | Consequence |
|---|---|
| CAIN engine source (withheld by IP rule) | You cannot re-derive primitive tables or re-execute KSR-83/KSR-92. You can only re-analyse published rows. |
| Original task generator state | You cannot prove that the published held-out tasks were never seen during development. |
| Private signing keys | You cannot sign a record as CAIN. You can verify public signatures if keys are published. |
| Live infrastructure | You cannot test hosted behaviour, latency, consensus or isolation from this package. |
| External human novelty panel | KSR-83 novelty is exact but internal; no blinded external judge has scored it. |

These are disclosed, not hidden. A reviewer should state explicitly which parts
of a reproduction are record-level, which are re-execution, and which are
unavailable.

---

## 6. How to report

Use `templates/REVIEW_REPORT.md` and `templates/REVIEW_ATTESTATION.json`.
Publish your report in a repository you control. Suggested contents:

1. Reviewer identity and affiliation (or "independent, unaffiliated").
2. Conflict-of-interest statement, including any payment.
3. Exact commit hash of this package and of any upstream record you used.
4. Claims reviewed and claims not reviewed.
5. Commands run and their output.
6. Findings by severity (CRITICAL/HIGH/MEDIUM/LOW/INFORMATIONAL).
7. For each finding: evidence, expected vs observed, and a falsifier.
8. A clear milestone statement:
   - `RECORD_LEVEL_REPRODUCED`
   - `PARTIAL_REPRODUCTION`
   - `INDEPENDENT_REPLICATION`
   - `REVIEW_COMPLETED_NO_REPLICATION`
   - `REVIEW_FAILED_TO_REPRODUCE`
9. Limitations of your own review.
10. Permission (or not) for CAIN to link to your report.

Do not use the words "approved", "certified" or "endorsed" unless your own
review process actually grants them. This package does not grant them.

---

## 7. Conflicts of interest and ethics

- Paid review is allowed but must be disclosed. A paid review is not an
  unaffiliated review for the purpose of the milestone table; the package records
  it as `PAID_OR_AFFILIATED`.
- Do not test the live platform without authorization. This package is offline.
- Do not attempt to extract withheld engine source or private keys.
- Security issues: `security@cainstudio.online`. Please do not publish an
  unpatched critical exploit before a reasonable disclosure window.
- Code of conduct: `CODE_OF_CONDUCT.md`.

---

## 8. Suggested review questions

Use these to structure a hostile review. They are also in
`docs/CLAIM_CHALLENGE_REGISTER.md`.

1. What evidence would disprove the strongest claim?
2. What alternative explanation fits the result without RSI?
3. Is the evaluation independent of the system being evaluated?
4. Is the task genuinely held out, or only nominally held out?
5. Is the result robust to a different evaluator implementation?
6. Does the improvement survive a new domain?
7. Does the improvement compound across generations, or is it a fixed-curriculum
   gain?
8. Does the meta-improver itself improve, at matched budget?
9. Are failures and nulls preserved?
10. Could the evaluator be rewarding superficial optimisation?

If the answer to 3, 4, 5, 6, 7 or 8 is "no" or "unknown", the corresponding
claim cannot be upgraded beyond "supported but preliminary" or "not
demonstrated".

---

## 9. Quick reference: exact commands

```bash
# full offline check
./setup.sh

# individual pieces
python3 verification/build_index.py
python3 verification/verify_chain.py
python3 analysis/reanalyse_ksr.py
python3 analysis/phase3_factorial.py
python3 adversarial/tamper_suite.py
python3 benchmarks/evaluator_calibration/simulate.py

# vendor verifiers, isolated interpreter
python3 -I evidence/ksr83/verify_ksr83_offline.py evidence/ksr83
python3 -I evidence/ksr92/verify_ksr92_offline.py evidence/ksr92

# inspect the record
python3 -m json.tool evidence/ksr83/KSR83_FINAL_REPORT.json | less
python3 -m json.tool evidence/ksr92/KSR92_FAILURE_REGISTRY.json | less
```

No network. No API key. No CAIN import.
