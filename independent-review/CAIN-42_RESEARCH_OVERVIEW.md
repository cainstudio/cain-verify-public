<!-- Root-level copy for the Phase 9 deliverable index. Canonical copy: docs/CAIN-42_RESEARCH_OVERVIEW.md -->

# CAIN-42 — Research Overview for an Independent Reader

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

**Audience:** an AI researcher, evaluation specialist, statistician or security
researcher who has never read CAIN-42's internal architecture.

---

## 1. What CAIN-42 is, in one page

CAIN-42 is two things:

1. **A governance and evidence system.** It gates consequential actions by an AI
   agent, records signed evidence, and publishes offline-verifiable records. The
   governance claims are out of scope for this review except where they affect
   evidence provenance.
2. **A research organism.** It runs constructed experiments about whether a
   system can improve its own ability to improve. The relevant records are
   KSR-83 (certified invention), KSR-92 (shared mechanism discovery), and the
   curated RSI evidence package of 2026-12-05 (KSR-39..KSR-50).

This package is about (2). The governance system matters here only because it
produces the seals and the record-level verifiers.

---

## 2. The research question

The central question is not "does the system get better at tasks?" Many systems
do. The question is:

> Does CAIN-42 improve its **ability to improve** across generations, or does it
> merely improve performance on a fixed curriculum?

That distinction requires separating seven levels:

| Level | What it means | What it is not |
|---|---|---|
| 1. Ordinary task learning | Solving more tasks after training | Not RSI |
| 2. Within-generation optimisation | Searching harder inside one generation | Not RSI |
| 3. Knowledge inheritance | Carrying a learned mechanism forward | Not compounding by itself |
| 4. Cross-generation transfer | The carried mechanism helps on new tasks/domains | Necessary, not sufficient |
| 5. Recursive improvement | The improvement procedure gets better | Needs a process-level contrast |
| 6. Second-order meta-improvement | The meta-procedure improves the improver | Needs a meta-level contrast at matched budget |
| 7. Genuine compounding | Later generations improve faster or more than earlier ones | A flat or negative slope falsifies it |

The published records are explicit about which levels they support. The short
answer: levels 1–3 are supported on constructed substrates; level 4 is partial;
levels 5–7 are not established.

---

## 3. KSR-83 — certified invention and the limits of meta-improvement

### 3.1 Substrate

Finite algebras whose 2-ary clone is enumerated exactly. A hidden operator
generates tasks of the form `f = h(u, v)`. Targets and admitted primitives are
certified outside the frozen clone by enumeration, so "outside the frozen
vocabulary" is a membership test, not a judgement.

- 16 fresh seeds × 10 arms × 6 generations.
- Training domains: Z5, LAT5, GF2. Far transfer: S3. Near transfer: Z7, LAT7.
- Preregistration frozen before the confirmatory run.

### 3.2 What was measured

| Contrast | Result | Reading |
|---|---|---|
| FULL vs NO_INHERITANCE (late success) | +0.398, 95% CI [+0.316, +0.481], p=3.2e-08 | Strong first-order inheritance |
| FULL vs NO_DIAGNOSIS | +0.435, 95% CI [+0.361, +0.509], p=2.5e-09 | Diagnosis is causal for invention |
| FULL vs SHUFFLED_FAILURE_MEMORY | +0.016, 95% CI [−0.073, +0.104], p=0.71 | **Null**: the control did not isolate the intended pathway |
| FULL vs COMPUTE_2X_NONRECURSIVE | −0.089, 95% CI [−0.191, +0.014], p=0.086 | Twice the compute was at least as good; the "not compute" claim is not established |
| FULL far transfer vs frozen | −0.047, 95% CI [−0.144, +0.050], p=0.32 | **No transfer advantage** |
| FULL late−early | −0.225, 95% CI [−0.284, −0.166] | **Performance declines across generations** |
| FULL late−early vs RESET | +0.020, 95% CI [−0.072, +0.111], p=0.66 | No compounding advantage over reset |
| Cost per admitted primitive vs frozen best | 1.143× | **Worse** than the frozen baseline (rule ≤ 0.8) |
| Second-order meta headroom | +0.0069 vs threshold +0.10 | **Gate failed; meta test preregistered as blocked** |

### 3.3 What this means

The record supports a narrow causal claim: on this substrate, inheriting a
learned mechanism and using diagnostic failures produces more certified
out-of-closure primitives than not inheriting or not diagnosing. It does **not**
show that the system gets better at getting better. The two independent
procedure spaces both lacked meta-headroom, and the observed late−early slope is
negative. A system that reaches the best fixed procedure in a closed class is
not exhibiting recursive self-improvement.

### 3.4 What it does not mean

- "Novel" means outside the frozen 2-ary clone, not outside the generator's
  parametric family.
- The hidden-operator families are parametric and the completion classes match
  them.
- No blinded external judge scored novelty.
- The engine is withheld; the public verifier is record-level.

---

## 4. KSR-92 — shared mechanism discovery

### 4.1 Substrate

Finite-field task families with a learned class prior. 20 seeds × 10 generations
× 13 arms. Primary metric: held-out cost as a fraction of the full table, plus
1.0 per false identification, generations 7–9. Lower is better.

### 4.2 What was measured

| Test | Result | Reading |
|---|---|---|
| H1 reuse vs no sharing | +0.847 (control−full), p≈0, Holm≈0 | Strong: inheritance beats memorising every task |
| H2 reuse vs strong per-task search | +0.0025, 95% CI [−0.005, +0.010], p=0.51 | **Null**: not better than a strong per-task fit |
| H3 vs human-designed shared model | −0.0018, p=0.68 | **Null** |
| H4 invariance ablation | +0.652, p≈0 | Strong: the invariant profile matters |
| H5 latent mapping | −0.0045, p=0.24 | **Null** |
| H6 symmetry | 0.0 | **Identical / vacuous** |
| H7a shuffled tasks | +0.0032, p=0.69 | **Underpowered** |
| H7b shuffled arguments | +0.0036, p=0.62 | **Null** |
| H7c random shared model | +0.0468, p=0.0018, Holm=0.0198 | Confirmed, but small |
| H8 second-order vs frozen | +0.0091, 95% CI [−0.0009, +0.0192], p=0.071, Holm=0.71 | **Null**: no second-order gain |
| H9 vs reset | +0.0157, p=0.0005, Holm=0.0065 | Significant but **below SESOI (0.02)** |
| H10 vs compute-matched non-recursive | −0.00035, p=0.92 | **Null**: no compounding over matched compute |
| H11 within-lineage improvement | +0.0082, p=0.41 | **Underpowered** |
| H12 cross-domain (BOOL2, LAT5) | +0.0021, p=0.87 | **Underpowered / no transfer** |
| H13 reliability | false-ID rate 1.43% vs 1.57%, gate ≤1% | **FAIL** |

### 4.3 What this means

KSR-92 shows that a learned class prior can reduce discovery cost relative to
memorisation (H1) and that invariance matters (H4). It does **not** show that the
learned mechanism beats a strong per-task search (H2), that it transfers across
domains (H12), that it compounds across generations (H10/H11), or that the
improver improves (H8). The reliability gate also fails.

The honest headline is a positive **reuse** result and a set of **nulls** on the
stronger RSI claims.

---

## 5. The curated 2026-12-05 package (KSR-39..KSR-50)

This package contains both positive and negative results. The main pattern:

- A complementary two-family substrate exists and is measurable.
- A learned prior finds a needle that uniform search at equal depth and budget
  cannot (KSR-50, +0.1905).
- The engine reliably reaches the best fixed member of a closed mechanism class
  (composition, schedule, HMM, program search) and **does not exceed it**.
- Compounding beyond the strongest fixed member is not established
  (CHAIN − BEST_FIXED_PORTFOLIO = −0.014, informative null).
- External reproduction: 0.

This is consistent with KSR-83/92: first-order gains are real on constructed
substrates; second-order compounding is not.

---

## 6. Why the evidence is not enough for RSI

1. **Tasks are generated by the same programme.** The strongest records use
   internally generated task families. Held-out splits are real within the
   generator, but the generator itself is not independent.
2. **Scoring is internal.** The public verifiers are record-level. They can
   recompute a published statistic; they cannot independently score a new
   candidate.
3. **The engine is withheld.** A reviewer cannot re-execute the invention
   process, only re-analyse its outputs.
4. **No external novelty judge.** KSR-83's novelty is exact relative to a frozen
   clone, but no blinded external researcher scored it.
5. **No second-order headroom.** Both KSR-83 procedure spaces failed the
   preregistered headroom gate. The meta test was blocked, not passed.
6. **No compounding.** KSR-83's late−early slope is negative; KSR-92's
   compute-matched and within-lineage contrasts are null or underpowered.
7. **No external review or replication.** 0 and 0.

None of this makes the first-order results worthless. It bounds them.

---

## 7. What an independent reviewer should try to falsify

In priority order:

1. **KSR-83 H1b / KSR-92 H1 (inheritance).** Build an independent task generator
   and scorer. Does the inheritance advantage survive? If not, the strongest
   positive claim falls.
2. **KSR-83 H2a (diagnosis).** Design a control that isolates diagnosis from
   pooled evidence. KSR-83's H2b null suggests the published control did not.
3. **Second-order RSI.** Construct a substrate with real meta-headroom (a
   hindsight oracle must beat the best fixed procedure by a meaningful margin).
   Then test whether a meta-learner captures it at matched budget. If there is no
   headroom, the experiment cannot support second-order RSI.
4. **Compounding.** Run enough generations with a preregistered slope test and a
   RESET and compute-matched control. A flat slope is a null, not a win.
5. **Transfer.** Use a genuinely different domain, not another family from the
   same generator.
6. **Integrity.** Try the self-consistent forgery in
   `adversarial/tamper_suite.py` T6. Then design an external anchor that makes it
   detectable.

---

## 8. One-paragraph summary for a citation

> CAIN-42 reports constructed-substrate experiments on recursive
> self-improvement. Its strongest published results are first-order: certified
> out-of-closure primitive invention and inheritance (KSR-83 FULL vs
> NO_INHERITANCE +0.398, 95% CI +0.316 to +0.481) and reuse versus memorisation
> (KSR-92 H1). The same records report measured nulls for second-order
> meta-improvement (KSR-83 blocked on a headroom gate; KSR-92 H8 p=0.071,
> Holm=0.71), generational compounding (KSR-83 late−early −0.225; KSR-92 H10
> null), and cross-domain transfer. No independent external review or replication
> has been obtained. AGI is not established; RSI is experimental; Level E is not
> established.

---

## 9. Where to go next

- Claim-level detail: `docs/RSI_CLAIM_REGISTER.md`
- Methods: `docs/EXPERIMENTAL_METHODOLOGY.md`
- Statistics: `docs/STATISTICAL_VALIDATION.md`
- Failures: `docs/NEGATIVE_RESULTS.md`
- Limits: `docs/KNOWN_LIMITATIONS.md`
- Circular dependencies: `docs/CIRCULAR_VALIDATION_REGISTER.md`
- Reproduction: `docs/INDEPENDENT_REPRODUCTION_GUIDE.md`
- Security: `docs/SECURITY_REVIEW_SCOPE.md`
- Hostile review: `docs/CLAIM_CHALLENGE_REGISTER.md`
