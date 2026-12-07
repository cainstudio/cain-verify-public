<!-- Root-level copy for the Phase 9 deliverable index. Canonical copy: docs/STATISTICAL_VALIDATION.md -->

# Statistical Validation

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

This document reports what was recomputed, how, and where the statistical
argument is weaker than a headline. The machine-readable output is
`analysis/REANALYSIS_RESULTS.json`; the calibration fixture is
`benchmarks/evaluator_calibration/RESULTS.json`.

---

## 1. Independent implementation

The re-analysis uses `tools/stats.py`, written for this package. It does not
import the CAIN engine or the CAIN verifier. Components:

| Component | Implementation |
|---|---|
| Mean, sample SD | direct |
| Paired t test | direct, regularized incomplete beta for the t tail |
| 95% CI | t quantile × standard error |
| Effect size | Cohen's dz = mean(diff) / SD(diff) |
| Bootstrap CI | 10,000 deterministic resamples, percentile |
| Sign-flip p | exact enumeration for n ≤ 16; Monte Carlo otherwise |
| Multiplicity | Holm–Bonferroni, preserving input order |
| Power / MDE | normal approximation for a paired design |
| Decision vocabulary | CONFIRMED, SIGNIFICANT_BELOW_SESOI, INFORMATIVE_NULL, UNDERPOWERED, NEGATIVE, IDENTICAL |

Sanity check: t₀.₉₇₅,₂₀ = 2.08596, t₀.₉₇₅,₁₅ = 2.13145, t₀.₉₇₅,₁₉ = 2.09302;
P(|T| ≥ 2.086 | df=20) = 0.049996. These match standard tables.

---

## 2. KSR-83 recomputation

All nine published contrasts were recomputed from the per-seed raw arrays. Every
mean difference and every p-value matches the published value to numerical
tolerance. The seven preregistered primaries were re-corrected with Holm; the
adjusted values match.

| Contrast | Recomputed diff | 95% CI | p | Holm | Published |
|---|---:|---|---:|---:|---|
| H1b FULL vs NO_INHERITANCE | +0.39844 | [+0.3163, +0.4806] | 3.23e-08 | 1.94e-07 | matches |
| H2a FULL vs NO_DIAGNOSIS | +0.43490 | [+0.3606, +0.5092] | 2.53e-09 | 1.77e-08 | matches |
| H2b FULL vs SHUFFLED_MEMORY | +0.01563 | [−0.0730, +0.1043] | 0.7125 | 1.000 | matches |
| H5 FULL vs COMPUTE_2X | −0.08854 | [−0.1914, +0.0143] | 0.0864 | 0.3455 | matches |
| H6 far transfer vs FROZEN | −0.04688 | [−0.1444, +0.0507] | 0.3189 | 0.9566 | matches |
| H7a FULL late−early | −0.22461 | [−0.2840, −0.1663] | 6.85e-07 | 3.42e-06 | matches |
| H7b late−early vs RESET | +0.01953 | [−0.0716, +0.1107] | 0.6572 | 1.000 | matches |
| H3 meta vs FROZEN (secondary) | −0.02083 | [−0.1108, +0.0692] | 0.6289 | — | matches |
| H4 inheritance vs RESET (secondary) | +0.05078 | [−0.0476, +0.1492] | 0.2886 | — | matches |

H1a: 16/16 seeds admitted at least one certified out-of-closure primitive
(threshold 90%) → PASS.

Generation slopes (OLS on the per-seed training curves):

| Arm | Mean late−early |
|---|---:|
| FULL_RECURSIVE_META | −0.2253 |
| RESET_META | −0.2448 |
| META_FROZEN_BEST | −0.2539 |
| COMPUTE_2X_NONRECURSIVE | −0.2318 |
| NO_INHERITANCE | −0.4284 |
| RANDOM_META_CHANGE | −0.2461 |

The FULL arm declines less than RESET, but both decline. The preregistered
contrast H7b (+0.020) is not significant. There is no positive compounding
signal.

---

## 3. KSR-92 recomputation

All contrasts were recomputed from the 260 published lineages. Means, p-values
and decision classes match. Positive effect = control − FULL (FULL better, lower
cost).

| Test | Effect | 95% CI | p | Holm | Decision |
|---|---:|---|---:|---:|---|
| H1 reuse vs no sharing | +0.84654 | [+0.8319, +0.8612] | ~0 | 0 | CONFIRMED |
| H2 vs task-specific | +0.00246 | [−0.0052, +0.0102] | 0.512 | 1.0 | INFORMATIVE_NULL |
| H3 vs human model | −0.00181 | [−0.0108, +0.0072] | 0.678 | 1.0 | INFORMATIVE_NULL |
| H4 invariance | +0.65161 | [+0.6404, +0.6628] | ~0 | 0 | CONFIRMED |
| H5 latent mapping | −0.00451 | [−0.0123, +0.0032] | 0.239 | 1.0 | INFORMATIVE_NULL |
| H6 symmetry | 0.00000 | [0, 0] | 1.0 | 1.0 | IDENTICAL |
| H7a shuffled tasks | +0.00319 | [−0.0135, +0.0199] | 0.694 | 1.0 | UNDERPOWERED |
| H7b shuffled args | +0.00358 | [−0.0112, +0.0184] | 0.619 | 1.0 | INFORMATIVE_NULL |
| H7c random shared | +0.04676 | [+0.0198, +0.0737] | 0.0018 | 0.0198 | CONFIRMED |
| H8 second-order vs frozen | +0.00915 | [−0.00086, +0.01916] | 0.0710 | 0.710 | INFORMATIVE_NULL |
| H9 vs reset | +0.01567 | [+0.0078, +0.0236] | 0.00054 | 0.0065 | SIGNIFICANT_BELOW_SESOI |
| H10 vs compute-matched | −0.00035 | [−0.0078, +0.0071] | 0.922 | 1.0 | INFORMATIVE_NULL |
| H11 within lineage | +0.00818 | [−0.0123, +0.0286] | 0.413 | 1.0 | UNDERPOWERED |
| H12 cross-domain | +0.00206 | [−0.0236, +0.0278] | 0.869 | 1.0 | UNDERPOWERED |

Reliability: FULL false-ID 0.014286, task-specific 0.015714, gate ≤ 0.01 →
FAIL. The published failure is reproduced.

### 3.1 The H8 interval disagreement

For H8, the preregistered t interval is [−0.00086, +0.01916], which includes
zero. A percentile bootstrap interval is [+0.0002, +0.0185], which narrowly
excludes zero. The preregistered method is the t test with Holm correction; the
result is p=0.071, Holm=0.710. The correct conclusion is **not demonstrated**.

This is a useful test of reviewer discipline: if one chose the bootstrap after
seeing the data, one could claim a marginal positive. The package reports both
and keeps the preregistered decision. Any reviewer who prefers the bootstrap
must say so in advance and accept the multiplicity consequences.

---

## 4. Multiplicity

- KSR-83: Holm over seven preregistered primaries. H3/H4 are secondary and
  blocked; they are not in the family.
- KSR-92: Holm over the preregistered paired comparisons (13 including H11).
- The package does not add tests after seeing the data. The generation-slope
  analyses are descriptive and labelled as such; they are not used to upgrade a
  claim.

A reviewer should check that the family is exactly the preregistered family. If
an arm was added after freeze, the family is larger and the correction must be
recomputed.

---

## 5. Effect size vs significance

Statistical significance is not practical significance.

- KSR-92 H9 is significant (Holm=0.0065) but the effect (+0.0157) is below the
  preregistered SESOI (0.02). It is classified `SIGNIFICANT_BELOW_SESOI`, not a
  win.
- KSR-92 H7c is significant (Holm=0.0198) with a small effect (+0.0468) relative
  to the full-table cost.
- KSR-83 H1b is large (+0.398) and exceeds SESOI 0.05.
- KSR-83 H7a is significant in the **negative** direction (−0.225). Significance
  does not rescue compounding; it contradicts it.

Report the effect, the CI and the SESOI together. A p-value alone is not enough.

---

## 6. Pseudo-replication

The unit of independence matters.

- KSR-83: 16 seeds. Each seed contributes one lineage per arm. Generations
  within a lineage are not independent. The analysis aggregates late generations
  per seed, which is correct for the stated contrast.
- KSR-92: 20 seeds. Each seed contributes one lineage per arm. Generations 7–9
  are averaged within seed before the paired test. Treating 20 × 3 = 60
  observations as independent would inflate the degrees of freedom and shrink
  the p-values.
- The 260 lineages are 13 arms × 20 seeds, not 260 independent experiments.

A reviewer should verify the aggregation before trusting any n.

---

## 7. Power and MDE

Using the observed SD of paired differences:

| Contrast | SD(diff) | n | Approx. MDE at 80% power | SESOI | Powered? |
|---|---:|---:|---:|---:|---|
| KSR-83 H1b | 0.154 | 16 | 0.077 | 0.05 | Yes for the observed large effect; not for SESOI |
| KSR-83 H2b | 0.166 | 16 | 0.083 | 0.05 | No for SESOI |
| KSR-92 H8 | 0.0214 | 20 | 0.0134 | 0.02 | No for SESOI |
| KSR-92 H11 | 0.0437 | 20 | 0.0274 | 0.02 | No |
| KSR-92 H12 | 0.0549 | 20 | 0.0344 | 0.02 | No |

The nulls on H8/H11/H12 are therefore **not** strong evidence of absence at the
SESOI. They are evidence that no effect of the preregistered size was detected.
The claim register says "not demonstrated", not "proven absent".

---

## 8. Calibration of the analysis pipeline

`benchmarks/evaluator_calibration/simulate.py` uses known ground truth. Results
(seed 20261207):

| Check | Result | Reading |
|---|---:|---|
| Single-test type-I error (nominal 0.05, 4,000 trials) | 0.04875 | Calibrated |
| Uncorrected family-wise error, 7 tests (2,000 trials) | 0.3075 | Seven uncorrected tests inflate false positives badly |
| Holm family-wise error, 7 tests | 0.0470 | Holm controls at nominal |
| Optional stopping, peek every 5 up to n=100 | 0.248 | Peeking and stopping at p<.05 inflates FPR ~5× |
| Power, delta=0.5, SD=1, n=20 | 0.562 | Moderate; small effects need more seeds |

The optional-stopping result is a warning. If a published arm was selected
because it crossed p<.05 at some point, the nominal p-value is invalid. The
KSR records claim a fixed stopping rule (all seeds to completion). A reviewer
should demand the raw run log to confirm no early stopping.

---

## 9. What would make the statistics stronger

1. An externally timestamped preregistration.
2. An independent generator and scorer.
3. More seeds for the small-effect claims (H8/H11/H12).
4. A hierarchical model that treats seeds and tasks as random effects, rather
   than a paired t test on seed-level aggregates.
5. A equivalence test (TOST) for the nulls, not just a failure to reject.
6. A blinded analysis: the analyst does not know arm labels until after the
   primary result is computed.
7. A predeclared primary interval method (t vs bootstrap) and no switching.
8. A full compute ledger per arm, including failed candidates.
9. A negative-control arm that is known to have no effect, to estimate the
   pipeline's false-positive rate on this substrate.
10. A replication with a different generator family and a different host.

None of these require the withheld engine. All of them require an independent
party.
