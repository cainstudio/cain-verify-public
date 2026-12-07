# Claim Challenge Register — Internal Hostile Review

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

This is the hostile review performed before declaring the package ready for
external review. For every major claim:

1. What evidence would disprove it?
2. What alternative explanation fits the result?
3. Is the evaluation independent?
4. Is the task genuinely held out?
5. Is the result statistically robust?
6. Can another implementation reproduce it?
7. Does the improvement survive a new domain?
8. Does it compound across generations?
9. Does the meta-improver itself improve?
10. Are failures preserved?
11. Could the evaluator be rewarding superficial optimisation?

Where a claim fails a question, it is downgraded. The downgrades are in
`docs/RSI_CLAIM_REGISTER.md`; this file records the reasoning.

---

## C-02 — certified out-of-closure invention

| Question | Answer |
|---|---|
| What would disprove it? | A seed where no primitive is admitted, or an admitted table found inside the enumerated clone. |
| Alternative explanation | The completion class is tuned to the generator family; "outside the clone" is a narrow formal property, not open-ended invention. |
| Independent evaluation? | No. The engine and generator are internal. |
| Genuinely held out? | The held-out tasks are real within the generator, but the generator is not independent. |
| Statistically robust? | Yes for the 16/16 rate; the threshold is 0.90 and the result is 1.00. |
| Another implementation? | Not demonstrated. |
| New domain? | No. |
| Compounds? | No. |
| Meta-improves? | Not applicable. |
| Failures preserved? | Yes: the failure registries and negative results are published. |
| Superficial optimisation? | The exact membership test limits this, but the family is narrow. |

**Verdict:** Supported but preliminary. Do not upgrade to "open-ended invention".

**Strongest counterargument:** the hidden-operator families are parametric
(quadratic forms, threshold reversal, twisted products) and the completion
classes match them. A system that re-expresses a known family has not
demonstrated open-ended invention. The record itself says this.

---

## C-03 — first-order inheritance (KSR-83)

| Question | Answer |
|---|---|
| What would disprove it? | A replication where INHERITANCE ≤ NO_INHERITANCE, or the effect disappears under an independent scorer. |
| Alternative explanation | More compute/attempts, not inheritance. The COMPUTE_2X arm was at least as good (−0.089). |
| Independent evaluation? | No. |
| Genuinely held out? | Nominally yes; generator internal. |
| Statistically robust? | Strong: +0.398, CI [+0.316, +0.481], p=3.2e-8, Holm=1.9e-7. |
| Another implementation? | Not demonstrated. |
| New domain? | No (far transfer null). |
| Compounds? | No (slope negative). |
| Meta-improves? | No. |
| Failures preserved? | Yes. |
| Superficial optimisation? | Possible: the metric is held-out success on generated tasks; a scorer bug or generator bias could produce it. |

**Verdict:** Supported but preliminary.

**Strongest counterargument:** the compute control. Twice the attempts without
meta-selection reached 0.530 vs FULL 0.441. The gain may reflect more effective
search effort rather than a recursive mechanism. Until an independent
compute-matched replication separates these, the causal attribution to recursion
is not clean.

---

## C-04 — failure-directed diagnosis

| Question | Answer |
|---|---|
| What would disprove it? | A control that isolates diagnosis and shows no effect, or a replication where the NO_DIAGNOSIS contrast vanishes. |
| Alternative explanation | The NO_DIAGNOSIS arm is weak; the SHUFFLED_FAILURE_MEMORY control did not degrade performance (+0.016, p=0.71), so the effect may be generic search, not diagnosis. |
| Independent evaluation? | No. |
| Genuinely held out? | Nominally. |
| Statistically robust? | The H2a contrast is strong; the specificity control is null. |
| Another implementation? | Not demonstrated. |
| New domain? | No. |
| Compounds? | No. |
| Meta-improves? | No. |
| Failures preserved? | Yes, including the null. |
| Superficial optimisation? | Possible; the control did not isolate the pathway. |

**Verdict:** Partially supported.

**Strongest counterargument:** the published specificity control failed. A
positive contrast against a weak diagnosis baseline does not prove that
"learning from the right failure" is the mechanism.

---

## C-05 / C-10 — second-order meta-improvement

| Question | Answer |
|---|---|
| What would disprove it? | A positive, replicated meta contrast at matched budget with real headroom. |
| Alternative explanation | There is no meta-headroom on this substrate; the observed secondary contrast is noise. |
| Independent evaluation? | No. |
| Genuinely held out? | Fresh tasks were planned but the confirmatory meta test was blocked. |
| Statistically robust? | The null is clear under the preregistered method. |
| Another implementation? | Not demonstrated. |
| New domain? | No. |
| Compounds? | No. |
| Meta-improves? | **Not demonstrated.** |
| Failures preserved? | Yes: the headroom gate and the blocked tests are published. |
| Superficial optimisation? | The opposite risk: a meta-policy could look good by fitting the procedure space. The headroom gate is designed to prevent this. |

**Verdict:** Not demonstrated. This is the central negative result.

**Strongest counterargument against a positive reading:** two independent
procedure spaces both lack headroom. Running the meta test anyway would have
produced zero by construction; reporting it as a win would be invalid. The record
correctly blocks it.

**What would change it:** a substrate where a hindsight oracle beats the best
fixed procedure by ≥ 0.10, and a meta-learner that captures that gain on fresh
tasks at matched budget. That is a new experiment.

---

## C-06 — generational compounding (KSR-83)

| Question | Answer |
|---|---|
| What would disprove it? | A positive late−early slope with a CI excluding zero and a win over RESET. |
| Alternative explanation | The observed slope is negative; the "gain" is early learning, not compounding. |
| Independent evaluation? | No. |
| Genuinely held out? | Nominally. |
| Statistically robust? | The negative slope is significant (p=6.9e-7). |
| Another implementation? | Not demonstrated. |
| New domain? | No. |
| Compounds? | **Contradicted on this record.** |
| Meta-improves? | No. |
| Failures preserved? | Yes. |
| Superficial optimisation? | A fixed-curriculum gain could look like compounding; the late−early test is designed to catch this, and it does. |

**Verdict:** Contradicted for the specific claim "later generations improve".
The broader claim "RSI is impossible" is not supported either; six generations is
short.

**Strongest counterargument:** six generations may be too few. The correct
conclusion is that the published record does not show compounding, not that
compounding can never occur.

---

## C-08 / C-09 — reuse vs strong per-task search (KSR-92)

| Question | Answer |
|---|---|
| What would disprove C-08? | A replication where reuse is not better than no sharing. |
| What would disprove C-09? | A replication where reuse beats a strong per-task fit with a meaningful effect. |
| Alternative explanation for C-08 | Memorisation is a weak baseline; beating it is easy. |
| Independent evaluation? | No. |
| Genuinely held out? | Nominally; internal generator. |
| Statistically robust? | C-08 is strong; C-09 is null. |
| Another implementation? | Not demonstrated. |
| New domain? | No. |
| Compounds? | No. |
| Meta-improves? | No. |
| Failures preserved? | Yes. |
| Superficial optimisation? | The false-ID penalty helps, but the reliability gate fails (1.43% vs ≤1%). |

**Verdict:** C-08 supported but preliminary; C-09 not demonstrated.

**Strongest counterargument:** the practical claim is narrow. Beating
memorisation is not the same as beating a competent per-task search. The record
itself says H2 is a null.

---

## C-11 / C-12 — compounding and transfer (KSR-92)

| Question | Answer |
|---|---|
| What would disprove it? | A positive H10/H11 or H12 with adequate power. |
| Alternative explanation | The effects are too small for the sample size; the design is underpowered at the SESOI. |
| Independent evaluation? | No. |
| Genuinely held out? | Nominally. |
| Statistically robust? | H10 null; H11/H12 underpowered. |
| Another implementation? | Not demonstrated. |
| New domain? | H12 is the cross-domain test and it is null/underpowered. |
| Compounds? | No. |
| Meta-improves? | No. |
| Failures preserved? | Yes. |
| Superficial optimisation? | Possible; the mechanism could fit the training family. |

**Verdict:** Not demonstrated.

**Strongest counterargument:** an underpowered null is not evidence of absence.
The claim register says "not demonstrated", not "proven absent". A larger,
independent study is required.

---

## C-14 — E354 first-order RSI

| Question | Answer |
|---|---|
| What would disprove it? | A replication where the evolved organism does not beat frozen/compute-matched baselines. |
| Alternative explanation | Constructed suites; global search Arm D beat the integrated method at Level 2. |
| Independent evaluation? | No. |
| Genuinely held out? | Clean-checkout replication exists, but same team and same generator. |
| Statistically robust? | Strong on the constructed suites; partial on transfer. |
| Another implementation? | Not demonstrated. |
| New domain? | 3/4 transfer pairs failed Holm. |
| Compounds? | 4/4 generations on the constructed suite; not externally replicated. |
| Meta-improves? | +0.087, p=0.0005 on procedural meta-parameters; scoped narrowly. |
| Failures preserved? | Yes. |
| Superficial optimisation? | Possible; the suites are constructed. |

**Verdict:** Supported but preliminary.

**Strongest counterargument:** the Level 2 process improvement lost to uniform
global search. A method that is worse than random search in a low-dimensional
space is not a general improvement procedure. The scope is narrow.

---

## C-15 / C-16 — evidence integrity vs truth

| Question | Answer |
|---|---|
| What would disprove C-15? | A hash mismatch or a verifier failure on the published bundle. |
| What would disprove C-16? | A verifier that rejects a fully self-consistent forgery. |
| Alternative explanation for C-15 | The bundle is internally consistent but could be forged. |
| Independent evaluation? | The re-analysis is independent of the vendor verifier, but same reviewer. |
| Genuinely held out? | Not applicable. |
| Statistically robust? | Not a statistical claim. |
| Another implementation? | The independent re-analysis is a second implementation. |
| New domain? | Not applicable. |
| Compounds? | Not applicable. |
| Meta-improves? | Not applicable. |
| Failures preserved? | Yes: T6 is published. |
| Superficial optimisation? | A verifier pass can create false confidence; the package warns explicitly. |

**Verdict:** C-15 demonstrated for integrity; C-16 contradicted by T6.

**Strongest counterargument:** a hash chain under one party's control cannot
prove truth. The package says so and provides the forgery test. External
anchoring is the only mitigation.

---

## C-17 — Level E

| Question | Answer |
|---|---|
| What would disprove it? | A clear, replicated demonstration of the Level E criteria. |
| Alternative explanation | There is no Level E evidence in the package. |
| Independent evaluation? | No. |
| Genuinely held out? | Not applicable. |
| Statistically robust? | Not applicable. |
| Another implementation? | Not applicable. |
| New domain? | Not applicable. |
| Compounds? | Not applicable. |
| Meta-improves? | Not applicable. |
| Failures preserved? | Yes. |
| Superficial optimisation? | The risk is rhetorical, not empirical. |

**Verdict:** Not demonstrated. The status remains NOT ESTABLISHED.

---

## C-18 / C-19 — external review and replication

| Question | Answer |
|---|---|
| What would disprove the "0 external" fact? | A published external review or replication. |
| Alternative explanation | None; the count is checkable. |
| Independent evaluation? | The statement is about independence itself. |
| Genuinely held out? | Not applicable. |
| Statistically robust? | Not applicable. |
| Another implementation? | Not applicable. |
| New domain? | Not applicable. |
| Compounds? | Not applicable. |
| Meta-improves? | Not applicable. |
| Failures preserved? | Yes. |
| Superficial optimisation? | The risk is fabricating reviewers; the package explicitly forbids it. |

**Verdict:** The fact is 0 and 0. The milestone is not achieved.

---

## Overall hostile verdict

The package is **READY FOR INDEPENDENT REVIEW** and **not** independently
reviewed or replicated. The strongest claims are first-order and preliminary.
The second-order and compounding claims are not demonstrated. The evidence chain
is internally consistent but not truth-preserving without an external anchor.

The honest one-sentence conclusion:

> CAIN-42 has published a serious, self-critical body of constructed-substrate
> experiments that supports first-order inheritance and reuse, and that reports
> measured nulls for second-order meta-improvement, compounding and transfer; it
> has not been independently reviewed or replicated, and it does not establish
> AGI, RSI, or Level E.

If that sentence is too weak for a headline, the headline is wrong.
