<!-- Root-level copy for the Phase 9 deliverable index. Canonical copy: docs/BENCHMARK_SPECIFICATIONS.md -->

# Benchmark Specifications

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

This document specifies the tasks behind the published claims, the scoring rules,
the held-out protocol, and what an independent benchmark would need in order to
test the same claims without reusing CAIN's generator.

A specification is not a result. Executing these specifications with a new
generator is a replication attempt; executing the published record-level
verifier is not.

---

## 1. KSR-83 — certified out-of-closure invention

### 1.1 Task family

- Carrier: finite algebras `B` with a finite set of frozen 2-ary operations.
- The 2-ary clone `Cl_2(B)` is enumerated exactly by closure.
- A hidden operator family generates tasks `f(x) = h_gen(u(x), v(x))`, where
  `u`, `v` are depth-1 terms over frozen operations plus true earlier hidden
  operations.
- Families used: ring quadratic forms, chain threshold/reversal, twisted S3
  products.
- Train domains: Z5, LAT5, GF2. Far transfer: S3. Near transfer: Z7, LAT7.

### 1.2 What counts as an invention

A candidate primitive is admitted only if:

1. its table is a total 2-ary function on the carrier;
2. the table is **not** in the enumerated frozen clone `Cl_2(B)`;
3. the table is certified by exact enumeration, not by sampling;
4. the candidate is used in a later generation and the use is traceable.

"Novel" therefore means exactly "outside this frozen clone". It does not mean
novel relative to the generator's parametric family, and it does not mean
externally novel in the scientific sense.

### 1.3 Scoring

- **Primary:** late-generation held-out success (proportion of held-out tasks
  solved in the final two generations).
- **Secondary:** early success, late−early delta, admitted primitives, certified
  primitives, transfer near/far, compute units, probe points.
- **Certified invention rate:** fraction of seeds with at least one admitted
  primitive (H1a). Threshold 0.90.
- **Cost:** compute units per admitted primitive; rule ≤ 0.8× the frozen best.

### 1.4 Held-out protocol

- Tasks are generated deterministically from `(arm, seed, salt, generation)`.
- The confirmatory salt is frozen in the preregistration.
- Evaluation seeds are disjoint from calibration seeds.
- No task is dropped after freeze.
- The generator is internal. The hold-out is real within the generator, but the
  generator itself was not independently specified. This is the central
  limitation.

### 1.5 Negative controls

- `NO_INHERITANCE`: no cross-generation carry.
- `NO_DIAGNOSIS`: random argument-pair diagnosis.
- `SHUFFLED_FAILURE_MEMORY`: true labels from another task.
- `COMPUTE_2X_NONRECURSIVE`: twice the attempts, no meta.
- `RESET_META`: re-initialise each generation.
- `RANDOM_META_CHANGE`: random change at matched budget.
- `META_FROZEN_BEST` / `META_FROZEN_DEFAULT`: fixed procedures.
- `HUMAN_DESIGNED_META`: human baseline.

### 1.6 Independent re-specification (what a reviewer should build)

1. Choose a different finite algebra or a different combinatorial domain.
2. Enumerate its clone (or a well-defined closure) exactly.
3. Write a generator with a family that is **not** one of the three above.
4. Freeze the generator and seeds; publish a commitment hash to a public
   timestamp.
5. Implement an independent scorer with known-answer tests.
6. Run the ten-arm factorial in `docs/PHASE3_PREREGISTRATION_TEMPLATE.json`.
7. Report the same primary outcome and the same controls.

A replication that reuses CAIN's three families is a **partial** replication at
best, because it shares the generator's inductive bias.

---

## 2. KSR-92 — shared mechanism discovery

### 2.1 Task family

- Finite fields and a lattice generator; tasks are functions on a finite carrier.
- Training family: Q5L.
- Held-out families: Q7L, Q11P, Q5ARG3, Q5LAT4, BOOL2, CUB5, LAT5.
- Cross-domain subset: BOOL2 (Boolean GF(2)) and LAT5 (lattice generator).
- The system learns a class prior (degree profile, invariance, validation
  survival model) and applies it to held-out families.

### 2.2 Scoring

For each seed, over held-out tasks in generations 7–9:

```
primary = mean( norm_cost + 1.0 * false_id )
norm_cost = observations_used / full_table_size
```

Lower is better. A false identification costs a full unit. Positive contrast =
control − FULL, so positive means FULL is better.

Auxiliary outcomes:

- generation curve of penalised cost;
- family table for the last three generations;
- false-identification rate;
- second-order state trajectory;
- CPU seconds and model calls.

### 2.3 Arms

`NO_SHARING`, `TASK_SPECIFIC_FIT`, `HUMAN_SHARED_MODEL`, `RANDOM_SHARED_MODEL`,
`SHUFFLED_TASKS`, `SHUFFLED_ARGUMENTS`, `NO_LATENT_MAPPING`,
`NO_SYMMETRY_SEARCH`, `NO_INVARIANCE_LEARNING`, `FROZEN_DISCOVERY`,
`RESET_DISCOVERY`, `COMPUTE_MATCHED_NONRECURSIVE`,
`FULL_RECURSIVE_DISCOVERY`.

### 2.4 Held-out protocol

- 20 seeds × 10 generations × 13 arms.
- Salt commitment published before the run; salt revealed in the raw record.
- All lineages analysed; no task dropped.
- Primary metric fixed before the run.
- Cross-domain families are never trained on.

### 2.5 Known issues

- H6 (symmetry) is vacuous: the total-degree bound dominates per-variable bounds.
- H13 reliability fails: 1.43% false IDs vs a ≤1% gate.
- H2 does not beat a strong per-task fit; the practical advantage is narrow.
- H12 is underpowered and shows no cross-domain advantage.

### 2.6 Independent re-specification

1. Use a task family that is not finite-field polynomial discovery. For example:
   a different algebraic structure, a program-synthesis grammar, a planning
   domain, or a real dataset with a held-out split fixed before development.
2. Implement the same contrast structure: reuse vs no sharing vs strong per-task
   fit vs random shared model vs shuffled controls.
3. Keep the false-identification penalty or replace it with a predeclared cost
   model. Do not remove it after seeing results.
4. Match compute on solver calls, candidate evaluations and wall time.
5. Preregister the primary metric, SESOI and Holm family.

---

## 3. The ten-arm RSI factorial

The mission requires a factorial that separates ordinary learning from
compounding. The published records do not contain every cell. The following is
the specification for a new, independent experiment.

| Arm | Manipulation | What it isolates | Published analogue |
|---|---|---|---|
| `FROZEN` | No adaptation; frozen predecessor | Baseline | `META_FROZEN_BEST`, `FROZEN_DISCOVERY` |
| `RESET` | Re-initialise each generation | Value of inheritance | `RESET_META`, `RESET_DISCOVERY` |
| `RANDOM` | Random change at matched budget | Value of directed change | `RANDOM_META_CHANGE`, `RANDOM_SHARED_MODEL` |
| `ADAPTIVE` | Within-generation selection/search | Within-generation optimisation | `TASK_SPECIFIC_FIT` (approx.) |
| `INHERITANCE` | Carry the learned mechanism forward | Cross-generation carry | `FULL` vs `NO_INHERITANCE` |
| `NO-META` | Object-level learning, meta-policy disabled | Meta contribution | `NO_DIAGNOSIS` (approx.) |
| `NO-TRANSFER` | Learn but forbid cross-task/domain transfer | Transfer contribution | **Missing** |
| `SINGLE-GENERATION` | One generation, same total compute | Multi-generation contribution | **Missing** |
| `MULTIGENERATIONAL` | Several generations with inheritance | Compounding | `FULL` 0–5 / 0–9 |
| `RECURSIVE-META-IMPROVEMENT` | The improvement mechanism itself is updated | Second-order RSI | `FULL` vs frozen meta (blocked/null) |

### 3.1 Required outcomes

For every arm, report:

- task success;
- generalisation to held-out tasks;
- sample efficiency;
- compute efficiency;
- test efficiency;
- knowledge retention;
- transfer performance;
- regression / forgetting;
- performance variance;
- improvement across generations;
- improvement in the improvement mechanism itself.

### 3.2 Required controls

- identical total compute across arms;
- identical evaluation tasks and seeds;
- held-out tasks never visible during development;
- RESET and FROZEN arms;
- compute-matched non-recursive arm;
- random and shuffled controls;
- negative control with a deliberately broken mechanism;
- single-generation arm at the same total compute.

### 3.3 Decision rule (suggested, preregister before running)

- **First-order inheritance:** INHERITANCE > RESET with Holm p < .05 and effect
  ≥ SESOI.
- **Second-order RSI:** RECURSIVE-META-IMPROVEMENT > best fixed meta with Holm
  p < .05 and effect ≥ SESOI, at matched budget, on fresh tasks.
- **Compounding:** positive late−early slope, CI excluding zero, and
  MULTIGENERATIONAL > RESET and > SINGLE-GENERATION at matched total compute.
- **Transfer:** improvement on a domain generated by a different process, with a
  preregistered effect size.

A flat slope is a null. A fixed-curriculum gain is not compounding. A better
inference procedure is not automatically RSI.

---

## 4. Executable fixtures in this package

| Fixture | What it executes | Path |
|---|---|---|
| Independent re-analysis of KSR-83/92 | Statistics from published rows | `analysis/reanalyse_ksr.py` |
| Phase 3 coverage | Maps existing arms onto the factorial | `analysis/phase3_factorial.py` |
| Statistical calibration | Known-truth type-I/power simulations | `benchmarks/evaluator_calibration/simulate.py` |
| Tamper suite | Integrity attacks and self-consistent forgery | `adversarial/tamper_suite.py` |
| Chain verifier | Hashes, manifests, Merkle roots, verifier runs | `verification/verify_chain.py` |

These fixtures test the **analysis and evidence chain**, not the CAIN engine. They
are the executable part of the benchmark specification that can be run without
the engine.

---

## 5. What is missing for a complete independent benchmark

1. An independent task generator with a frozen, externally timestamped
   commitment.
2. An independent scorer with known-answer tests.
3. A hidden held-out set not derivable from the public generator.
4. A blinded judge for novelty and for arm identity where feasible.
5. A compute ledger that counts every candidate evaluation.
6. A preregistered analysis plan with a fixed SESOI and Holm family.
7. A public raw record for every arm, including failures.
8. An external replication by a party with no financial or employment link.

Until 1–8 exist, the benchmark specification is a plan, not a replication.
