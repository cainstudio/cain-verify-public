# KSR-92 — Shared mechanism discovery

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**

Zero model calls · $0 API · preregistered (`1ab7cba021a58df0…`) · 20 seeds × 10 generations × 13 arms.

## Phase 0–1: the four-operator problem

The KSR-82 generator draws each generation's Z5 operator from an independent random stream. KSR-91's four "distinct" operators are recoveries of those hidden operators: two of the four are **the same hidden operator in two coordinate systems**; the other two are different draws.

| symmetry group | orbits in class | same-lineage pair rate | chance | z |
|---|---:|---:|---:|---:|
| G0_identity | 15625 | 0.0 | 0.000401 | -1.267 |
| G1_output_affine | 782 | 0.00075 | 0.001609 | -1.355 |
| G2_separate_affine_swap_output | 14 | 0.13575 | 0.140843 | -0.926 |
| G3_AGL2_output | 6 | 0.35475 | 0.37382 | -2.493 |

No shared operator exists across tasks. What is shared is the **class**: low-degree polynomial structure. Under the largest group, 'identity' is common between unrelated random draws, so it is not evidence.

## Phase 2–9: does a learned class mechanism make discovery better?

Primary metric: held-out cost as a fraction of the full table (+1 per false identification), generations 7–9. Lower is better. Positive mean = FULL better.

| test | control | FULL | control mean | diff | 95% CI | Holm p | decision |
|---|---|---:|---:|---:|---|---:|---|
| H1_reuse_vs_no_sharing | NO_SHARING | 0.153459 | 1.0 | 0.846541 | [0.831909, 0.861173] | 0.0 | **CONFIRMED** |
| H2_reuse_vs_task_specific | TASK_SPECIFIC_FIT | 0.153459 | 0.15592 | 0.002461 | [-0.005246, 0.010169] | 1.0 | **INFORMATIVE_NULL** |
| H3_vs_human_shared_model | HUMAN_SHARED_MODEL | 0.153459 | 0.15165 | -0.00181 | [-0.010793, 0.007173] | 1.0 | **INFORMATIVE_NULL** |
| H4_invariance | NO_INVARIANCE_LEARNING | 0.153459 | 0.805067 | 0.651607 | [0.640398, 0.662817] | 0.0 | **CONFIRMED** |
| H5_latent_mapping | NO_LATENT_MAPPING | 0.153459 | 0.148954 | -0.004505 | [-0.012258, 0.003248] | 1.0 | **INFORMATIVE_NULL** |
| H6_symmetry | NO_SYMMETRY_SEARCH | 0.153459 | 0.153459 | 0.0 | [0.0, 0.0] | 1.0 | **IDENTICAL** |
| H7a_shuffled_tasks | SHUFFLED_TASKS | 0.153459 | 0.156649 | 0.00319 | [-0.013508, 0.019888] | 1.0 | **UNDERPOWERED** |
| H7b_shuffled_arguments | SHUFFLED_ARGUMENTS | 0.153459 | 0.157034 | 0.003575 | [-0.011225, 0.018374] | 1.0 | **INFORMATIVE_NULL** |
| H7c_random_shared | RANDOM_SHARED_MODEL | 0.153459 | 0.200214 | 0.046755 | [0.019765, 0.073744] | 0.01979692 | **CONFIRMED** |
| H8_second_order_vs_frozen | FROZEN_DISCOVERY | 0.153459 | 0.162607 | 0.009148 | [-0.000863, 0.019159] | 0.7100656 | **INFORMATIVE_NULL** |
| H9_vs_reset | RESET_DISCOVERY | 0.153459 | 0.169132 | 0.015673 | [0.007769, 0.023577] | 0.00652248 | **SIGNIFICANT_BELOW_SESOI** |
| H10_compounding_vs_compute_matched | COMPUTE_MATCHED_NONRECURSIVE | 0.153459 | 0.153107 | -0.000352 | [-0.00776, 0.007055] | 1.0 | **INFORMATIVE_NULL** |
| H12_cross_domain_vs_task_specific | TASK_SPECIFIC_FIT | 0.310568 | 0.312623 | 0.002055 | [-0.02364, 0.02775] | 1.0 | **UNDERPOWERED** |
| H11_within_lineage_improvement | FULL gens 0-2 |  |  | 0.008175 | [-0.012284, 0.028633] | 1.0 | **UNDERPOWERED** |

Reliability: FULL false-identification rate 0.014286 vs task-specific 0.015714 → FAIL.

## Fourteen verdicts

| # | verdict | basis |
|---|---|---|
| 01_two_argument_structural_recovery | **PARTIAL** | KSR-91 Part A re-run: 4/8 tasks decompose as h(U,V), byte-identical to the published record. |
| 02_latent_argument_map_discovery | **FAIL** | H5 (FULL vs NO_LATENT_MAPPING): INFORMATIVE_NULL. |
| 03_shared_operator_identity | **FAIL** | Same-lineage generation pairs share a G2 orbit at 0.13575 vs chance 0.140843 (z=-0.926); under AGL(2,5)+output 0.35475 vs 0.37382. The generator draws each generation independently. |
| 04_transformation_invariant_equivalence | **PARTIAL** | Orbits computed exactly under 4 explicit groups (15625 / 782 / 14 / 6 orbits). The relation is exhibited and resolves KSR-91: two of its four 'distinct' operators are one hidden operator in two coordinate systems. It does not create identity between different draws. |
| 05_identifiability_from_bounded_evidence | **PASS** | FULL needs 0.153459 of a table (penalised) vs 1.0 for memorisation; H1 CONFIRMED. |
| 06_reusable_mechanism_discovery | **PARTIAL** | H1 CONFIRMED; H2 (vs strong per-task search) INFORMATIVE_NULL. |
| 07_cross_task_transfer | **PARTIAL** | held-out families never trained on; H2 INFORMATIVE_NULL; invariance ablation H4 CONFIRMED. |
| 08_cross_domain_transfer | **FAIL** | H12 (Boolean GF(2) + lattice generator) UNDERPOWERED. |
| 09_causal_mechanism_inheritance | **FAIL** | H7a_shuffled_tasks UNDERPOWERED; H7b_shuffled_arguments INFORMATIVE_NULL; H7c_random_shared CONFIRMED; H9_vs_reset SIGNIFICANT_BELOW_SESOI |
| 10_discovery_efficiency_improvement | **FAIL** | H3 (vs human-designed shared model) INFORMATIVE_NULL. |
| 11_second_order_recursive_improvement | **FAIL** | H8 (vs frozen predecessor) INFORMATIVE_NULL. |
| 12_multigenerational_compounding | **FAIL** | H10 (vs compute-matched non-recursive) INFORMATIVE_NULL; H11 (within lineage) UNDERPOWERED. |
| 13_independent_novelty_validation | **NOT_OBTAINED** | No blinded external novelty review has been performed. |
| 14_independent_reproduction | **NOT_OBTAINED** | No independent party has reproduced this result. |

## Limits

Constructed finite-field task families; the c/p form of the validation model and the degree-profile representation are operator-declared, the system learns their parameters. Two families (BOOL2, LAT5) are the cross-domain test. One host. No external reviewer, no independent reproduction. Self-generated evidence key (integrity, not identity). Not general RSI, not AGI.
