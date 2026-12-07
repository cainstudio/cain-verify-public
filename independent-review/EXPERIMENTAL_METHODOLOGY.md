<!-- Root-level copy for the Phase 9 deliverable index. Canonical copy: docs/EXPERIMENTAL_METHODOLOGY.md -->

# Experimental Methodology

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

This document describes how the published experiments were designed, what was
frozen before execution, what was changed afterwards (if anything), and where the
method is weaker than the claim. It is written to be auditable without the CAIN
engine.

---

## 1. Common design commitments

The stronger records share a set of commitments. A reviewer should check each
one against the record, not against the prose.

| Commitment | KSR-83 | KSR-92 |
|---|---|---|
| Preregistration frozen before confirmatory run | Yes, hash `b2ccb094…` | Yes, hash `1ab7cba0…` |
| Seeds fixed before run | 16 confirmatory seeds 8100–8115; disjoint calibration seeds 7000–7005 | 20 seeds 0–19 |
| Arms fixed before run | 10 | 13 |
| Primary outcome fixed | late-generation held-out success | penalised held-out cost, gens 7–9 |
| SESOI fixed | 0.05 | 0.02 |
| Alpha fixed | 0.05 | 0.05 |
| Multiplicity correction | Holm over 7 primaries | Holm over paired comparisons |
| Stopping rule | all seeds × arms to completion; no seed dropped | all lineages to completion |
| Exclusions | none after freeze | none; all lineages analysed |
| Engine hashes recorded | Yes | Yes |
| Negative controls | 6+ arms | 8+ arms |
| Failed attempts preserved | Yes | Yes, with pilot disclosure |
| External timestamp of freeze | **No** | **No** |
| Independent task generator | **No** | **No** |
| Independent scorer | **No** | **No** |
| Blinded evaluation | **No** | **No** |

The last five rows are the reason the status is "supported but preliminary" and
not "demonstrated".

---

## 2. KSR-83 design

### 2.1 Question

Can the system invent primitives that are *exactly* outside a frozen vocabulary,
and does inheritance/diagnosis cause the gain, without the gain being explained
by more compute or by meta-improvement?

### 2.2 Substrate

- Finite algebras with an enumerated 2-ary clone.
- Hidden operator families: ring quadratic forms, chain threshold/reversal,
  twisted S3 products.
- Task form: `f = h_gen(u, v)`, where `u, v` are depth-1 terms over frozen
  operators and true earlier hidden operators.
- A primitive is admitted only if its table is certified outside the frozen
  clone by enumeration.

### 2.3 Arms

| Arm | Purpose |
|---|---|
| `FULL_RECURSIVE_META` | Full system: inheritance + diagnosis + meta-policy |
| `META_FROZEN_BEST` | Best fixed procedure from calibration |
| `META_FROZEN_DEFAULT` | Default fixed procedure |
| `HUMAN_DESIGNED_META` | Human-designed meta-policy |
| `RESET_META` | Re-initialise each generation |
| `RANDOM_META_CHANGE` | Random change at matched budget |
| `NO_INHERITANCE` | No cross-generation inheritance |
| `NO_DIAGNOSIS` | Random argument-pair diagnosis |
| `SHUFFLED_FAILURE_MEMORY` | True labels from another task |
| `COMPUTE_2X_NONRECURSIVE` | Twice the invention attempts, no meta |

### 2.4 Primary family (7 tests, Holm)

- H1b: FULL > NO_INHERITANCE.
- H2a: FULL > NO_DIAGNOSIS.
- H2b: FULL > SHUFFLED_FAILURE_MEMORY.
- H5: FULL > COMPUTE_2X_NONRECURSIVE.
- H6: FULL far transfer > META_FROZEN_BEST.
- H7a: FULL late−early > 0.
- H7b: FULL late−early > RESET late−early.

H3 (meta vs frozen best) and H4 (strategy inheritance vs reset) were
preregistered as **blocked** because the meta-headroom gate failed. They are
reported as secondary and must not be read as confirmatory.

### 2.5 What was changed after the pilot

The record discloses two unsealed pilot revisions:

1. Penalising false identifications in the primary metric.
2. Replacing a validation-length ratchet with an audited wrong-hypothesis
   survival model.
3. An explicit calibration decision after the pilot showed the improver starves
   its own evidence.

The pilot did not set a threshold to make FULL win. The pilot is disclosed in
the preregistration. A reviewer should still treat the pilot as a design degree
of freedom and demand a fresh preregistration for a replication.

### 2.6 Known methodological weaknesses

- The generator families are parametric and the completion classes match them.
  "Novel" means outside the clone, not outside the family.
- The shuffled-memory control did not isolate the intended pathway (H2b null).
- The compute control was at least as good, so the gain is not cleanly
  attributable to recursion.
- The late−early slope is negative, which is the opposite of compounding.
- The engine is withheld, so the public check is record-level.

---

## 3. KSR-92 design

### 3.1 Question

Can the discovery process find a reusable mechanism behind different operators,
inherit it, transfer it to excluded families and domains, and improve itself
across generations?

### 3.2 Substrate

- Finite-field task families with a learned class prior.
- Training family: Q5L.
- Held-out families: Q7L, Q11P, Q5ARG3, Q5LAT4, BOOL2, CUB5, LAT5.
- Cross-domain subset: BOOL2 (Boolean GF(2)) and LAT5 (lattice generator).
- 20 seeds × 10 generations × 13 arms = 260 lineages.

### 3.3 Primary metric

For each seed, mean over held-out tasks in generations 7–9 of:

```
observations / full_table_size  +  1.0 per false identification
```

Lower is better. Positive contrast = FULL better (control − FULL).

### 3.4 Arms

`NO_SHARING`, `TASK_SPECIFIC_FIT`, `HUMAN_SHARED_MODEL`, `RANDOM_SHARED_MODEL`,
`SHUFFLED_TASKS`, `SHUFFLED_ARGUMENTS`, `NO_LATENT_MAPPING`,
`NO_SYMMETRY_SEARCH`, `NO_INVARIANCE_LEARNING`, `FROZEN_DISCOVERY`,
`RESET_DISCOVERY`, `COMPUTE_MATCHED_NONRECURSIVE`,
`FULL_RECURSIVE_DISCOVERY`.

### 3.5 Pilot disclosure

Two unsealed pilots on salt `pilot-alpha` (seed 0, 3–4 generations) led to:

1. penalising false identifications;
2. replacing a validation-length ratchet with an audited survival model;
3. an explicit calibration decision after the improver starved its own evidence.

In the pilot, FULL did not beat HUMAN_SHARED_MODEL or TASK_SPECIFIC_FIT. No
threshold was set to make it do so.

### 3.6 Known methodological weaknesses

- H1 beats memorisation, but H2 does not beat strong per-task search. The
  practical claim is therefore narrow.
- H6 is vacuous (total-degree bound dominates per-variable bounds).
- H7a/H7b/H11/H12 are underpowered for the SESOI.
- The reliability gate fails (false-ID 1.43% vs ≤1%).
- The learned mechanism's benefit is small relative to a strong per-task fit.

---

## 4. E354 design (related, not vendored)

E354 is a broader constructed-suite package with nine arms, four generations,
clean-checkout fresh-seed replication and a zero-import offline verifier (18/18
upstream). It reports:

- first-order RSI vs frozen G0 (+0.307);
- second-order procedural meta-optimisation (+0.087, p=0.0005);
- clean-checkout replication 4/4 generations;
- Level 2 process improvement **losing** to global search Arm D in a 6D
  continuous space;
- 3/4 cross-domain pairs failing Holm significance;
- independent reproduction BLOCKED (0 external).

The full package is at the upstream repository path `E354/`. It is not vendored
here because it contains engine source. Its verifier and manifest are
record-level and can be run upstream.

---

## 5. What "preregistered" does and does not mean here

**It means:** the hypotheses, seeds, arms, SESOI, alpha, correction and stopping
rule are in a file whose hash is recorded before the confirmatory run, and the
record includes pilot disclosures and blocked tests.

**It does not mean:** an external party witnessed the freeze. The preregistration
is hosted by the same operator. There is no public timestamp, transparency log
entry, or third-party archive that independently fixes the freeze time. A
reviewer should ask for one in the next study (OpenTimestamps, a public ledger,
or a university archive).

**What would strengthen it:** publish the preregistration hash to a public
transparency log before the run, then publish the run's raw record afterwards.
The package's `docs/PHASE3_PREREGISTRATION_TEMPLATE.json` includes this
requirement.

---

## 6. Evaluation independence

The published evaluation is internal. The public verifiers are record-level
implementations written by the same team. They recompute statistics from
published rows; they do not generate tasks, score new candidates, or choose
which experiment to run.

This package adds:

- an independent statistics implementation (`tools/stats.py`);
- an independent re-analysis of every published contrast
  (`analysis/reanalyse_ksr.py`);
- a known-ground-truth calibration of the analysis pipeline
  (`benchmarks/evaluator_calibration/`);
- a tamper and self-consistent-forgery suite (`adversarial/tamper_suite.py`).

It does **not** add an independent task generator or an independent judge. That
is the main missing piece for a true replication, and it is the first thing a
reviewer should build.

---

## 7. Deviations and exclusions

| Record | Deviation | Handling |
|---|---|---|
| KSR-83 | Two unsealed pilots changed the metric and survival model | Disclosed in prereg; pilot seeds disjoint from confirmatory |
| KSR-83 | H3/H4 blocked by headroom gate | Reported as secondary; not counted as confirmatory |
| KSR-92 | Two unsealed pilots changed false-ID penalty and survival model | Disclosed in prereg; pilot salt separate |
| KSR-92 | H6 vacuous | Reported as IDENTICAL, not as a win |
| KSR-92 | H13 reliability fails | Reported as FAIL, not hidden |
| Both | Host load during KSR-83 | Runtime inflated; no result depends on it |
| Both | No external timestamp | Disclosed; limits freeze ordering |
| Both | No external scorer | Disclosed; limits independence |

No failed seed was dropped. No arm was removed after freeze. No exclusion was
applied after the confirmatory run.

---

## 8. How to audit the method in one sitting

1. Read the preregistration, then the final report. Check that every primary
   outcome in the report appears in the preregistration.
2. Check that the number of seeds, arms and generations in the report equals the
   preregistration and the raw record.
3. Check that blocked/secondary tests are labelled as such and are not counted in
   the primary family.
4. Check that the SESOI is used in the decision rule, not only mentioned.
5. Check that the Holm family is exactly the preregistered family, no more and no
   less.
6. Check that a null is reported as a null, including when it undermines the
   headline.
7. Check that the compute control is matched on the same units that matter.
8. Check that a cross-domain claim uses a genuinely different generator, not
   another family from the same generator.
9. Check that a compounding claim has a positive slope with a CI that excludes
   zero and beats RESET/compute-matched.
10. Check that "independent" means unaffiliated, not "a second script written by
    the same team".

If any of 1–10 fails, downgrade the claim in your report. Do not average it with
the claims that pass.
