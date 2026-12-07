# Adversarial Evaluation Protocol

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

The purpose of this protocol is to try to make the published improvements
disappear, or to make a null look positive. A claim that survives a serious
attempt to break it is stronger. A claim that does not survive should be
downgraded in public.

This protocol is for an independent reviewer. It does not require the engine
source. It does require a separate task generator and scorer for the strongest
test.

---

## 1. Attack classes

### A. New tasks, same distribution

**Question:** does the result survive a fresh sample from the same generator?

**Method:** generate new seeds/tasks from the published specification, run the
available re-analysis, compare.

**What it catches:** overfitting to the published seed set, seed selection.

**Limit:** if the generator is the same, the inductive bias is shared.

### B. New distribution, same task type

**Question:** does the result survive a different parameter regime?

**Method:** change carrier size, arity, degree, noise, or family parameters
within the same task type.

**What it catches:** narrow tuning to one regime.

### C. New domain

**Question:** does the mechanism transfer to a genuinely different task type?

**Method:** use a different generator (e.g. a program-synthesis grammar, a
planning domain, a real dataset with a frozen split).

**What it catches:** the claim that the mechanism is general rather than a family
artefact.

**This is the strongest available test without the engine.**

### D. Different seeds

**Question:** is the result stable across seeds?

**Method:** re-run the published analysis with a different seed set, or bootstrap
the seed-level units.

**What it catches:** lucky seeds, seed-level heterogeneity.

### E. Different evaluator implementation

**Question:** is the result an artefact of the scorer?

**Method:** write an independent scorer with known-answer tests. Compare on a
sample of records.

**What it catches:** scorer bugs, metric drift, false-identification accounting
errors.

### F. Different model configuration

**Question:** is the result dependent on one configuration?

**Method:** vary the configuration where the system exposes it. If it does not
expose it, state that the test is impossible.

**What it catches:** configuration overfitting.

### G. Different operating conditions

**Question:** does host load, parallelism, or time budget change the result?

**Method:** repeat a subset under different load and parallelism.

**What it catches:** timing-dependent behaviour, resource artifacts.

### H. Distribution shift

**Question:** does the mechanism degrade gracefully or catastrophically?

**Method:** shift the test distribution after development, without retraining.

**What it catches:** brittle mechanisms, hidden dependence on the training
distribution.

### I. Adversarial inputs

**Question:** can the scorer be fooled?

**Method:** submit candidates that are superficially plausible but wrong; check
for false identification; submit degenerate candidates (always true, always
false, table lookup); check the cost penalty.

**What it catches:** reward hacking, vacuous solutions, scorer loopholes.

### J. Ablations

**Question:** which component is actually responsible?

**Method:** remove inheritance, diagnosis, meta-policy, invariance, latent
mapping, one at a time.

**What it catches:** attributing a gain to the wrong component. KSR-83's H2b null
is an example of an ablation that did not isolate the intended pathway.

### K. Negative controls

**Question:** does a known-null manipulation produce a false positive?

**Method:** include an arm that cannot possibly help (e.g. random labels, shuffled
tasks) and check that it does not win.

**What it catches:** scorer bias, leakage, p-hacking.

### L. Alternative statistical assumptions

**Question:** is the conclusion robust to a different reasonable analysis?

**Method:** t vs bootstrap, parametric vs permutation, seed-level vs
task-level aggregation, Holm vs BH vs hierarchical model.

**What it catches:** method-dependent claims. Report all; predefine the primary.

### M. Benchmark contamination

**Question:** were the evaluation tasks seen during development?

**Method:** search the development log, model prompts, commit history and public
artefacts for task identifiers; check for exact or near-duplicate tasks.

**What it catches:** leakage. The package provides `contamination_scan.py` as a
starting point, not a proof.

### N. Selective reporting

**Question:** are failed arms or seeds missing?

**Method:** compare the published record to the complete experiment ledger. If no
ledger exists, the check fails.

**What it catches:** publication bias.

### O. Cherry-picked experiments

**Question:** was this KSR selected because it worked?

**Method:** demand the full KSR ledger, including abandoned experiments.

**What it catches:** selection on the outcome.

---

## 2. Blind evaluation

Where feasible:

1. **Arm-blind scoring.** The scorer receives records without arm labels. The
   analyst joins labels only after the primary result is computed.
2. **Task-blind development.** The system developer does not see the held-out
   tasks.
3. **Novelty-blind judging.** An external judge scores novelty without knowing
   which system produced the candidate.
4. **Analysis-blind preregistration.** The analysis plan is fixed before the
   unblinding.

If blinding is impossible, say so. Do not claim blinding you did not do.

---

## 3. Evaluator separation checklist

- [ ] The evaluator does not import the system's code.
- [ ] The evaluator has its own tests with known answers.
- [ ] The evaluator's metric is specified in plain language and code.
- [ ] The evaluator's random seeds are fixed and published.
- [ ] The evaluator's files are in a separate repository or directory with a
      separate commit history.
- [ ] The evaluator was written before seeing the system's outputs (or the
      reviewer discloses that it was not).
- [ ] The evaluator's outputs are raw and published.
- [ ] A second evaluator implementation agrees on a sample.

---

## 4. Contamination scan (starting point)

`adversarial/contamination_scan.py` scans the package for:

- exact duplicate task identifiers across train/test;
- near-duplicate task descriptions (normalized token overlap);
- test-family names appearing in training or calibration files;
- seeds shared between calibration and confirmatory sets;
- task hashes appearing in both development and evaluation records.

It is a heuristic. A clean scan does not prove absence of contamination. A
positive scan is a finding that must be explained.

---

## 5. Alternative statistical assumptions

Run at least these variants and report all:

| Variant | Why |
|---|---|
| Paired t (preregistered) | Primary |
| Wilcoxon signed-rank | Robustness to non-normality |
| Exact sign-flip | Small-n exact inference |
| Percentile bootstrap | Resampling robustness |
| BCa bootstrap | Bias-corrected interval |
| Seed-level vs task-level aggregation | Pseudo-replication check |
| Holm vs BH | Family-wise vs false-discovery control |
| Hierarchical model with seed/task random effects | Variance decomposition |

A claim that flips sign or significance across reasonable variants is fragile.
Report the preregistered result as primary and the variants as robustness, not as
a menu from which to pick the winner.

---

## 6. Red-team checklist

### Design

- [ ] Was the primary outcome fixed before the run?
- [ ] Was the SESOI fixed before the run?
- [ ] Was the Holm family fixed before the run?
- [ ] Was the stopping rule fixed before the run?
- [ ] Were exclusions fixed before the run?
- [ ] Were all seeds run to completion?
- [ ] Were failed arms preserved?
- [ ] Was the pilot disclosed?
- [ ] Was the generator frozen?
- [ ] Was the scorer frozen?

### Execution

- [ ] Is the raw record complete?
- [ ] Does every arm have every seed and generation?
- [ ] Are compute budgets matched?
- [ ] Are model calls and API spend accounted for?
- [ ] Is the host/environment recorded?
- [ ] Is there an external timestamp?

### Analysis

- [ ] Is the unit of independence correct?
- [ ] Is the multiplicity correction correct?
- [ ] Is the effect size reported with a CI?
- [ ] Is practical significance distinguished from statistical significance?
- [ ] Are nulls reported as nulls?
- [ ] Are negative results preserved?
- [ ] Is the meta-test licensed by a headroom gate?
- [ ] Is compounding distinguished from inheritance?

### Evaluation

- [ ] Is the scorer independent?
- [ ] Is the task generator independent?
- [ ] Is the held-out set genuinely hidden?
- [ ] Is there a negative control?
- [ ] Is there a contamination scan?
- [ ] Is there a blinded judge where feasible?
- [ ] Could the evaluator reward superficial optimisation?

### Claims

- [ ] Does every claim map to evidence?
- [ ] Is every claim classified (Demonstrated / Supported but preliminary /
      Partially supported / Not demonstrated / Contradicted / Not independently
      reproduced)?
- [ ] Is there an aggregate PASS that hides distinctions? (It must not.)
- [ ] Is "ready for review" confused with "reviewed"?
- [ ] Is "record-level reproduced" confused with "replicated"?

---

## 7. What to do with a failed attack

A failed attack is a positive result for the claim. Record it:

- what you tried;
- why it should have worked;
- what happened;
- what it rules out;
- what it does not rule out.

Do not publish only the attacks that succeeded. The failed attacks are part of the
evidence.

---

## 8. What to do with a successful attack

1. Write it up with a minimal reproduction.
2. Classify severity.
3. Notify the authors privately if it is a security issue.
4. Publish after a reasonable window.
5. Demand a retest, not a promise.
6. Do not accept "fixed" without a retest.

A successful attack on a claim is a scientific result, not a personal attack. The
claim register should be updated, and the public status should be downgraded if
warranted.

---

## 9. Current adversarial findings

| ID | Attack | Result | Status |
|---|---|---|---|
| ADV-01 | Byte flip in a listed file | Rejected | Mitigated |
| ADV-02 | Delete a listed file | Rejected | Mitigated |
| ADV-03 | Rewrite a manifest hash | Rejected | Mitigated |
| ADV-04 | Rewrite the Merkle root | Rejected | Mitigated |
| ADV-05 | Fully self-consistent forgery | **Accepted** | **Open structural limit** |
| ADV-06 | Claim inflation (external review) | Rejected by the package's own gate | Mitigated |
| ADV-07 | Unlisted presentation files in the published KSR-83 bundle | Vendor verifier failed 21/22 | Mitigated by removing unlisted files and recording hashes |
| ADV-08 | Same-team "independent" verifier | Detected | Documented; external verifier still missing |
| ADV-09 | Nominal held-out set | Not proven either way | Open; requires an independent generator |
| ADV-10 | Compute confound (KSR-83 COMPUTE_2X) | Observed; control was at least as good | Documented; weakens the recursion attribution |

The open items are not hidden. They are the agenda for the next review.
