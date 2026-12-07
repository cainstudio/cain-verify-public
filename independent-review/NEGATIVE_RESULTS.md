<!-- Root-level copy for the Phase 9 deliverable index. Canonical copy: docs/NEGATIVE_RESULTS.md -->

# Negative Results, Nulls and Contradictions

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

Negative results are first-class evidence. This document preserves them with the
same prominence as the positives. Nothing here is hidden behind a "future work"
paragraph.

---

## 1. KSR-83

| ID | Result | Value | What it means |
|---|---|---|---|
| N-83-01 | FULL vs SHUFFLED_FAILURE_MEMORY | +0.016, 95% CI [−0.073, +0.104], p=0.71 | The specificity control did not degrade performance. The published control perturbed a secondary pathway, so "learning from the right failure" is not isolated. |
| N-83-02 | FULL vs COMPUTE_2X_NONRECURSIVE | −0.089, 95% CI [−0.191, +0.014], p=0.086 | Twice the invention attempts, with no meta-selection, was at least as good. The "not compute" claim is not established. |
| N-83-03 | Far transfer vs frozen | −0.047, 95% CI [−0.144, +0.050], p=0.32 | No cross-domain transfer advantage. |
| N-83-04 | Late−early within FULL | −0.225, 95% CI [−0.284, −0.166], p=6.85e-07 | Performance **declines** across generations. The claim "later generations improve" is contradicted. |
| N-83-05 | Late−early vs RESET | +0.020, 95% CI [−0.072, +0.111], p=0.66 | No compounding advantage over resetting. |
| N-83-06 | Meta headroom v1 (8 procedures) | −0.0031 | No headroom for a meta-policy. |
| N-83-07 | Meta headroom v2 (16 procedures) | +0.0069 | Still below the +0.10 gate. H3/H4 blocked. |
| N-83-08 | Meta vs frozen best (H3) | −0.021, p=0.63 | No second-order gain. |
| N-83-09 | Strategy inheritance vs reset (H4) | +0.051, p=0.29 | Not significant. |
| N-83-10 | Cost per admitted primitive | 1.143× frozen best | Worse than the frozen baseline; the probing policy does not pay for itself at this budget. |
| N-83-11 | Probe allocation as anti-plateau | No measurable effect | The anti-plateau hypothesis failed. |
| N-83-12 | Transfer ceiling | S3 far transfer 0.544, near the floor | The transfer signal is weak. |

**Root cause measured:** on Z5 the probe reward is 0.062 for all 16 procedures; on
GF2 it spans 0.260–0.469, but GF2's observable signature `[False,False,False]` is
shared with Z5 and LAT5. The policy's state does not identify the mechanism, so
no signature-conditioned policy can beat a global default.

**What would change it:** a substrate where the observable signature identifies
the mechanism, a meta-policy with a real headroom oracle, and a positive
late−early slope that beats RESET and compute-matched controls. None of these is a
re-analysis; they are a new experiment.

---

## 2. KSR-92

| ID | Result | Value | What it means |
|---|---|---|---|
| N-92-01 | H2 vs strong per-task fit | +0.0025, 95% CI [−0.005, +0.010], p=0.51 | The learned mechanism does not beat a strong per-task search. The practical advantage is narrow (reuse vs no reuse only). |
| N-92-02 | H3 vs human-designed model | −0.0018, p=0.68 | No advantage over a human prior. |
| N-92-03 | H5 latent mapping | −0.0045, p=0.24 | Null. |
| N-92-04 | H6 symmetry | 0.0000 | Identical; the test is vacuous because the total-degree bound dominates. |
| N-92-05 | H7a shuffled tasks | +0.0032, p=0.69 | Underpowered. |
| N-92-06 | H7b shuffled arguments | +0.0036, p=0.62 | Null. |
| N-92-07 | H8 second-order vs frozen | +0.0091, 95% CI [−0.0009, +0.0192], p=0.071, Holm=0.71 | No second-order gain demonstrated. |
| N-92-08 | H9 vs reset | +0.0157, p=0.0005, Holm=0.0065 | Significant but **below SESOI 0.02**; not a practical win. |
| N-92-09 | H10 vs compute-matched | −0.00035, p=0.92 | No compounding over matched compute. |
| N-92-10 | H11 within lineage | +0.0082, p=0.41 | Underpowered. |
| N-92-12 | H12 cross-domain | +0.0021, p=0.87 | Underpowered; no cross-domain transfer. |
| N-92-13 | H13 reliability | False-ID 1.43% vs gate ≤1% | **FAIL**. |
| N-92-14 | Shared operator identity | Same-lineage G2 orbit rate 0.13575 vs chance 0.140843, z=−0.926 | No shared operator identity; the generator draws independently. |
| N-92-15 | H14 identity | No shared operator under any justified group | The "four operators" of KSR-91 are not one operator across tasks. |

**Honest headline:** a learned class prior reduces cost relative to memorisation
(H1) and invariance matters (H4), but the mechanism does not beat strong per-task
search, does not transfer across domains, does not compound, and does not improve
the improver.

---

## 3. Curated 2026-12-05 package (KSR-39..KSR-50)

| ID | Result | Value | Reading |
|---|---|---:|---|
| N-RSI-01 | CHAIN vs best fixed portfolio | −0.014 | INFORMATIVE_NULL; no compounding beyond the best fixed composition |
| N-RSI-02 | KSR-47 drifting HMM | chain 0.460 vs fixed mixture 0.634 | The fixed mixture wins |
| N-RSI-03 | KSR-47b meta-learned hyperparameters | +0.0005, MDE 0.0025 | Null |
| N-RSI-04 | KSR-49 program synthesis vs uniform at equal depth/budget | +0.0008, MDE 0.0335 | Null |
| N-RSI-05 | KSR-50b meta-learned prior width vs best fixed | +0.0033, MDE 0.097 | Null |
| N-RSI-06 | External reproduction | 0 | None |

Positive in the same package: KSR-50 learned prior vs uniform needle search
+0.1905, CI [+0.159, +0.222], MDE 0.0449. The package itself says it does not
establish compounding beyond the strongest fixed member.

---

## 4. E354

| ID | Result | Value | Reading |
|---|---|---:|---|
| N-E354-01 | Level 2 process improvement vs global search Arm D | Arm I lost by −0.2846 | Local step-bounded search lost to uniform global search in a 6D continuous space |
| N-E354-02 | Arm I vs causal-only Arm E | −0.0402 | The integrated method did not dominate a simpler causal arm |
| N-E354-03 | Cross-domain transfer | 3/4 positive pairs failed Holm | Partial transfer only |
| N-E354-04 | Track B vs random | 93.75% vs 87.5%, p=0.254 | Not significant |
| N-E354-05 | Independent reproduction | BLOCKED (0 external) | No external replication |
| N-E354-06 | Human expert blinded review | BLOCKED | No panel |

E354 also reports strong positive results (causal world modelling, research
refusal, continual learning, archive advantage), but the negative Level 2 result
is the one that bounds the RSI claim.

---

## 5. KSR-90 (joint factorisation)

| ID | Result | Reading |
|---|---|---|
| N-90-01 | Shared operator + shared h + roles | Best operator explains **1/8** tasks |
| N-90-02 | Oracle P with projection argument | **0/8** |
| N-90-03 | Oracle P with affine argument | **0/8** |
| N-90-04 | Premise `h(P, projection)` | FAIL |
| N-90-05 | True RSI | FAIL |

The structural correction is real: the second argument is itself a degree-2 term.
This is a preserved negative result, not a hidden one.

---

## 6. Cryptographic and evaluation negatives

| ID | Result | Reading |
|---|---|---|
| N-CRYPTO-01 | A fully self-consistent forged KSR-83 bundle is accepted 22/22 by the vendor verifier | Record-level integrity is not truth. External anchoring is required. |
| N-EVAL-01 | Evaluator integrity is tested only against a finite 14-vector suite (E354) | Does not guarantee universal evaluator security. |
| N-EVAL-02 | No blinded external novelty judge | KSR-83 novelty is exact but internal. |
| N-EVAL-03 | No independent task generator | Held-out status is asserted, not independently provable. |
| N-EVAL-04 | No external timestamp of preregistration | Freeze ordering is operator-asserted. |

---

## 7. What is *not* a negative result

Do not misread the following:

- A null on second-order RSI is not proof that RSI is impossible. It is proof
  that this substrate and this design did not demonstrate it.
- A negative late−early slope in six generations is not proof that longer runs
  would fail. It is proof that the published claim "later generations improve"
  is contradicted on the published record.
- A failure to beat a strong per-task search is not proof that the learned
  mechanism is useless. It limits the claim to reuse vs no reuse.
- A record-level verifier pass is not a scientific endorsement.

The correct response to each is a better experiment, not a rhetorical upgrade.

---

## 8. What would make the negative results less damaging

1. A preregistered replication with an independent generator that shows a
   positive, robust inheritance effect.
2. A meta-experiment with real headroom (hindsight oracle beats the best fixed
   procedure by a meaningful margin) and a meta-learner that captures it at
   matched budget.
3. A long-horizon run with a positive slope that beats RESET and compute-matched
   controls.
4. A genuinely different domain with a preregistered transfer effect.
5. An external blinded novelty judge.
6. An external timestamp and an external replication.

Until then, the negative results stay in the headline, not in an appendix.
