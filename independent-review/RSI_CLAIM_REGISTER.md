<!-- Root-level copy for the Phase 9 deliverable index. Canonical copy: docs/RSI_CLAIM_REGISTER.md -->

# RSI Claim Register

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

Every material claim is mapped to evidence and classified with one of six labels:

- **Demonstrated** — the stated fact is directly established by an executed check
  or an arithmetic identity. This does not mean the surrounding scientific claim
  is established.
- **Supported but preliminary** — the published evidence is consistent and
  statistically strong, but an independent task generator, scorer, or
  replication is missing.
- **Partially supported** — some components hold and others do not; the claim as
  stated is too broad.
- **Not demonstrated** — the evidence is null, blocked, underpowered or absent.
- **Contradicted** — the available evidence points against the claim.
- **Not independently reproduced** — the claim may be internally supported, but
  no unaffiliated party has reproduced it.

The classification is per claim. There is no aggregate scientific PASS.

---

## Summary table

| ID | Claim | Evidence | Status |
|---|---|---|---|
| C-01 | CAIN-42 has achieved AGI | No benchmark or capability evidence meets an AGI bar; status is NOT ESTABLISHED | **Not demonstrated** |
| C-02 | KSR-83 admitted at least one exactly certified out-of-closure primitive in ≥90% of seeds | 16/16 seeds; exact membership test against enumerated clone | **Supported but preliminary** |
| C-03 | Inheriting the learned mechanism causes higher held-out success (KSR-83) | FULL 0.441 vs NO_INHERITANCE 0.043; +0.398, 95% CI +0.316 to +0.481, p=3.2e-08, Holm=1.9e-07 | **Supported but preliminary** |
| C-04 | Failure-directed diagnosis causes more invention (KSR-83) | FULL vs NO_DIAGNOSIS +0.435, p=2.5e-09; but FULL vs SHUFFLED_FAILURE_MEMORY +0.016, p=0.71 | **Partially supported** |
| C-05 | The meta-improver improves itself (KSR-83) | Headroom gate 0.0069 < 0.10; H3 −0.021, p=0.63; H4 +0.051, p=0.29; H3/H4 preregistered blocked | **Not demonstrated** |
| C-06 | Performance compounds across generations (KSR-83) | Late−early −0.225, 95% CI −0.284 to −0.166; vs RESET +0.020, p=0.66 | **Contradicted** (the specific "later generations improve" claim) |
| C-07 | The learned mechanism transfers to a far domain (KSR-83) | H6 far transfer −0.047, 95% CI −0.144 to +0.050, p=0.32 | **Not demonstrated** |
| C-08 | A learned class mechanism beats memorising each task (KSR-92) | H1 +0.847, Holm≈0 | **Supported but preliminary** |
| C-09 | The learned mechanism beats a strong per-task search (KSR-92) | H2 +0.0025, 95% CI −0.005 to +0.010, p=0.51 | **Not demonstrated** |
| C-10 | The discovery process improves itself across generations (KSR-92) | H8 +0.0091, p=0.071, Holm=0.71 | **Not demonstrated** |
| C-11 | Recursive discovery compounds over matched compute (KSR-92) | H10 −0.00035, p=0.92; H11 +0.0082, p=0.41 | **Not demonstrated** |
| C-12 | The learned mechanism transfers across domains (KSR-92) | H12 +0.0021, p=0.87, underpowered | **Not demonstrated** |
| C-13 | KSR-92 held-out reliability gate passes | False-ID 1.43% vs gate ≤1% | **Contradicted** |
| C-14 | E354 first-order RSI and causal world modelling are supported | Internal 9-arm, 4-generation campaign; clear-room verifier 18/18; no external reproduction | **Supported but preliminary** |
| C-15 | The published records are cryptographically intact | KSR-83 verifier 22/22; KSR-92 15/15; manifests and Merkle roots recompute | **Demonstrated** (integrity only) |
| C-16 | The record-level verifier proves scientific truth | A fully self-consistent forgery is accepted (T6) | **Contradicted** |
| C-17 | The system is Level E | No Level E evidence is presented or claimed | **Not demonstrated** |
| C-18 | An independent party has reviewed CAIN-42 | 0 external reviewers | **Not demonstrated** (fact: 0) |
| C-19 | An independent party has replicated a CAIN-42 experiment | 0 external replications | **Not demonstrated** (fact: 0) |
| C-20 | Benchmark contamination and task leakage are ruled out | No independent generator or contamination audit | **Not demonstrated** |

---

## Structured records for the major RSI claims

### C-03 — KSR-83 first-order inheritance

1. **Null hypothesis:** FULL_RECURSIVE_META late-generation held-out success is
   not greater than NO_INHERITANCE.
2. **Alternative hypothesis:** FULL > NO_INHERITANCE.
3. **Design:** 16 preregistered seeds, 10 arms, 6 generations, paired by seed.
4. **Evaluation population:** held-out tasks in the final two generations on the
   constructed algebra substrate.
5. **Baselines:** NO_INHERITANCE, NO_DIAGNOSIS, SHUFFLED_FAILURE_MEMORY,
   COMPUTE_2X_NONRECURSIVE, RESET_META, META_FROZEN_BEST.
6. **Primary outcome:** late-generation held-out success.
7. **Statistical method:** paired t test, 95% CI, Holm over 7 primaries.
8. **Actual result:** +0.398, 95% CI [+0.316, +0.481], t=10.34, p=3.23e-08,
   Holm=1.94e-07.
9. **Confidence interval:** as above; excludes zero and exceeds SESOI 0.05.
10. **Limitations:** constructed substrate; internal task generator; engine
    withheld; single host; no independent scorer; the COMPUTE_2X arm was at
    least as good (−0.089), so the gain is not cleanly attributed to recursion
    rather than more attempts.

### C-04 — KSR-83 failure-directed diagnosis

1. **Null:** FULL is not greater than NO_DIAGNOSIS.
2. **Alternative:** FULL > NO_DIAGNOSIS.
3. **Design:** paired by seed, same 16 × 10 × 6 campaign.
4. **Population:** final two generations.
5. **Baselines:** NO_DIAGNOSIS (random argument-pair diagnosis);
   SHUFFLED_FAILURE_MEMORY (true labels from another task).
6. **Primary outcome:** late-generation held-out success.
7. **Method:** paired t, Holm.
8. **Result:** vs NO_DIAGNOSIS +0.435, p=2.53e-09, Holm=1.77e-08. Vs
   SHUFFLED_FAILURE_MEMORY +0.016, 95% CI [−0.073, +0.104], p=0.71.
9. **CI:** the load-bearing contrast excludes zero; the specificity control does
   not.
10. **Limitations:** the shuffled-memory control perturbed a secondary pathway,
    so "learning from the right failure" is not isolated. The claim is therefore
    partially supported: diagnosis in some form matters, but the published
    control does not prove the intended mechanism.

### C-05 — KSR-83 second-order meta-improvement

1. **Null:** the meta-procedure does not outperform the best fixed procedure on
   fresh tasks at matched budget.
2. **Alternative:** the meta-procedure improves the improver.
3. **Design:** two independent procedure spaces calibrated before freeze; a
   licensed confirmatory meta test required headroom ≥ +0.10.
4. **Population:** fresh unseen starting parents and task suites (planned).
5. **Baselines:** frozen best procedure, reset, random change, human-designed
   meta.
6. **Primary outcome:** late-generation success / procedure gain.
7. **Method:** preregistered headroom gate; H3/H4 blocked if headroom < 0.10;
   otherwise paired tests with Holm.
8. **Result:** headroom v1 −0.0031; v2 +0.0069; both below +0.10. H3 −0.021
   (p=0.63), H4 +0.051 (p=0.29), reported as secondary only.
9. **CI:** H3 [−0.111, +0.069]; H4 [−0.048, +0.149]. Both include zero.
10. **Limitations:** this is a null on this substrate, not a proof that
    meta-improvement is impossible. The correct conclusion is that the substrate
    cannot demonstrate it.

### C-06 — KSR-83 generational compounding

1. **Null:** the late−early slope is ≤ 0.
2. **Alternative:** late−early > 0 and exceeds RESET by a meaningful margin.
3. **Design:** within-arm paired late−early, plus paired comparison to RESET.
4. **Population:** 16 seeds, generations 4–5 vs 0–1.
5. **Baselines:** RESET_META; META_FROZEN_BEST; COMPUTE_2X.
6. **Primary outcome:** late−early success.
7. **Method:** one-sample t for H7a; paired t for H7b; Holm.
8. **Result:** H7a −0.225, 95% CI [−0.284, −0.166], p=6.85e-07,
   Holm=3.42e-06. H7b vs RESET +0.020, 95% CI [−0.072, +0.111], p=0.66.
9. **CI:** the slope is negative and excludes zero; the RESET contrast includes
   zero.
10. **Limitations:** six generations may be too few to observe compounding, but
    the observed direction is negative, so the claim "later generations improve"
    is contradicted on this record. A longer run is a new experiment, not a rescue.

### C-08 — KSR-92 reuse versus memorisation

1. **Null:** inherited mechanism cost equals NO_SHARING.
2. **Alternative:** inherited mechanism cost is lower.
3. **Design:** 20 seeds × 10 generations × 13 arms; paired by seed.
4. **Population:** held-out families in generations 7–9.
5. **Baselines:** NO_SHARING, TASK_SPECIFIC_FIT, HUMAN_SHARED_MODEL,
   RANDOM_SHARED_MODEL.
6. **Primary outcome:** penalised held-out cost (lower is better).
7. **Method:** paired t, Holm.
8. **Result:** +0.847 (control−full), 95% CI [+0.832, +0.861], Holm≈0.
9. **CI:** excludes zero by a wide margin.
10. **Limitations:** beats memorisation, but **not** a strong per-task search
    (C-09). The claim is therefore about reuse versus no reuse, not about
    superior discovery.

### C-10 — KSR-92 second-order RSI

1. **Null:** FULL_RECURSIVE_DISCOVERY does not beat FROZEN_DISCOVERY.
2. **Alternative:** FULL beats its frozen predecessor at matched budget.
3. **Design:** 20 seeds, paired by seed, generations 7–9.
4. **Population:** held-out finite-field families.
5. **Baselines:** FROZEN_DISCOVERY, RESET_DISCOVERY,
   COMPUTE_MATCHED_NONRECURSIVE.
6. **Primary outcome:** penalised held-out cost.
7. **Method:** paired t, Holm over the preregistered family.
8. **Result:** +0.00915, 95% CI [−0.00086, +0.01916], t=1.91, p=0.071,
   Holm=0.710.
9. **CI:** includes zero under the preregistered t interval. A percentile
   bootstrap in this package gives [+0.0002, +0.0185]; that disagreement is a
   reason for caution, not a reason to upgrade the claim. The preregistered
   method is the t test.
10. **Limitations:** underpowered for a 0.02 SESOI; a null here does not prove
    impossibility. It does mean no second-order gain is demonstrated.

### C-14 — E354 first-order RSI and causal world modelling

1. **Null:** E354's evolved organism does not beat frozen/compute-matched
   baselines.
2. **Alternative:** it does, on the preregistered constructed suites.
3. **Design:** 9 arms, 4 generations, clean-checkout fresh-seed replication.
4. **Population:** constructed discovery, causal, capability, transfer and
   continual-learning suites.
5. **Baselines:** frozen G0 at 1× and 2× compute, random local perturbation,
   standard eval-select, global search, causal-only, diversity-only.
6. **Primary outcome:** task success / transfer / causal error, depending on the
   subsystem.
7. **Method:** paired tests with Holm; clean-checkout replication.
8. **Result:** G7 first-order RSI +0.307 vs frozen G0 1×; G8 second-order
   +0.087, p=0.0005; G13 external reproduction BLOCKED (0 external).
9. **CI:** reported per subsystem in the upstream package.
10. **Limitations:** all suites are constructed; Level 2 (process improvement)
    lost to global search Arm D in a 6D continuous space; no external
    reproduction; engine public only as hashes in this package.

### C-15 — Cryptographic integrity

1. **Claim:** the published KSR-83 and KSR-92 records are internally consistent
   and unmodified relative to their manifests.
2. **Check:** SHA-256 of every listed file, Merkle root recomputation,
   preregistration hash, vendor verifier.
3. **Result:** KSR-83 22/22; KSR-92 15/15; all hashes match.
4. **Status:** **Demonstrated** for integrity.
5. **Limit:** T6 shows a fully self-consistent forgery passes. Integrity is not
   truth, and an operator-controlled seal is not an external anchor.

### C-16 — Verifier proves truth

**Contradicted.** The tamper suite constructs a self-consistent forged KSR-83
bundle (modified raw curves, recomputed statistics, rewritten report verdict,
rebuilt manifest and Merkle root) and the vendor verifier accepts it 22/22. This
is expected: a record-level verifier checks consistency, not correspondence to
reality. The mitigation is independent execution and an external timestamp /
transparency anchor, not a stronger hash.

---

## Claims deliberately not made

The following are **not** claimed anywhere in this package:

- AGI, general intelligence, or human-level capability.
- Established RSI, exponential improvement, or a "self-improving improver".
- Level E, Level F, superintelligence, or a singularity.
- Open-ended invention beyond the generator's parametric family.
- Broad real-world or cross-domain transfer.
- Independent review, independent replication, external endorsement, or
  third-party approval.
- That an OMEGA seal is scientific truth.
- That a record-level verifier is an independent evaluator.
- That a constructed benchmark win is a product or safety claim.
