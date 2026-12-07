# Circular Validation Register

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

The final principle of the review mission is that CAIN-42 must not be the sole
judge of its own intelligence, its own improvement, or the validity of its own
evidence. This register lists every circular dependency found in the published
records, classifies its materiality, and states the mitigation status.

**Materiality scale:**

- **Fatal** — the claim cannot be evaluated at all without breaking the circle.
- **Material** — the circle can plausibly explain the result.
- **Moderate** — the circle weakens but does not explain the result.
- **Minor** — the circle is present but bounded.

**Mitigation status:** `MITIGATED`, `PARTIALLY_MITIGATED`, `OPEN`, `STRUCTURAL`.

---

## 1. Register

| ID | Circular dependency | Where | Materiality | Status | Mitigation / residual risk |
|---|---|---|---|---|---|
| CV-01 | CAIN generates its own experimental tasks | KSR-83 hidden operator families; KSR-92 finite-field families; E354 constructed suites | **Material** | **OPEN** | A reviewer must write an independent generator. The package specifies how; no external generator exists yet. Residual: the held-out split is real within the generator, but the generator's inductive bias is shared. |
| CV-02 | CAIN generates its own answers/candidates | The invention engine proposes primitives; the discovery process proposes mechanisms | **Material** | **OPEN** | The engine is withheld, so an independent reimplementation is required. Record-level analysis cannot check candidate quality. |
| CV-03 | CAIN scores its own answers | Internal evaluators compute success, cost, false IDs | **Material** | **PARTIALLY_MITIGATED** | Independent re-analysis (`analysis/reanalyse_ksr.py`) recomputes published scores from raw rows, but does not score new candidates. An independent scorer is still missing. |
| CV-04 | CAIN selects its own successful experiments | KSR publication pipeline; README highlights successful KSRs | **Material** | **PARTIALLY_MITIGATED** | This package preserves nulls and contradictions (see `NEGATIVE_RESULTS.md`) and includes the failure registries. Residual: the set of experiments that were run but never published is unknown. |
| CV-05 | CAIN evaluates its own improvements | H3/H4 meta contrasts; H8 second-order; E354 Level 2 | **Material** | **OPEN** | The published meta gates failed or were null, which is honest. But the evaluation of "improvement" is still internal. An independent meta-evaluation is required. |
| CV-06 | CAIN determines its own success criteria | SESOI, alpha, Holm family, gates | **Material** | **PARTIALLY_MITIGATED** | Criteria are preregistered and disclosed, and the package re-applies them independently. Residual: the criteria were chosen by the operator; a reviewer may choose different ones. |
| CV-07 | Internal evaluator validates internal evaluator | Vendor verifiers written by the same team; evaluator-integrity suite (E354) | **Material** | **PARTIALLY_MITIGATED** | Independent re-analysis and tamper suite exist. But the task generator and scorer remain internal. |
| CV-08 | Operator-controlled seal | OMEGA seals signed by an operator key | **Moderate** | **STRUCTURAL** | A seal proves operator-signed integrity at a time. It cannot prove truth or independence. External timestamp/custody is required. |
| CV-09 | "Independent" verifier written by the same team | `verify_ksr83_offline.py`, `verify_ksr92_offline.py`, E354 `OFFLINE_VERIFIER.py` | **Material** | **PARTIALLY_MITIGATED** | These are zero-import record-level verifiers, useful as cross-checks. This package adds a separate statistics implementation and a tamper suite. They are still same-team artefacts. |
| CV-10 | Benchmark contamination / task leakage | Internal generator; no contamination audit | **Material** | **OPEN** | No independent contamination scan exists. The package specifies a held-out commitment protocol. |
| CV-11 | Selection on the outcome | Only some KSRs are promoted; pilots disclosed but not fully logged | **Material** | **PARTIALLY_MITIGATED** | Failure registries and negative results are published. Residual: the full experiment ledger is not independently auditable. |
| CV-12 | Same host / same implementation | All core runs on one host by one team | **Moderate** | **OPEN** | Requires an independent replication on a different host. |
| CV-13 | Self-reported compute ledger | Cost units, API spend, wall time | **Minor** | **PARTIALLY_MITIGATED** | The package recomputes cost totals from published rows where possible; it cannot verify the original metering. |
| CV-14 | Self-reported novelty | "Outside the frozen clone" | **Moderate** | **PARTIALLY_MITIGATED** | The membership test is exact and reproducible; external scientific novelty is not judged. A blinded external judge is missing. |
| CV-15 | Self-reported "no external review" status | The package itself states 0 reviewers | **Minor** | **MITIGATED** | The claim is falsifiable and checkable: any reviewer can publish a report. The package does not name anyone. |

---

## 2. Why each circle matters

### CV-01 — self-generated tasks

If the same programme designs the task distribution and the learner, the learner
can exploit the generator's inductive bias. A held-out split within the generator
does not remove this. The KSR-83 parametric families and the matching completion
classes are a concrete example.

**Required break:** an independent generator, frozen and timestamped before the
run, with a task family the system has not seen.

### CV-02 — self-generated candidates

The invention engine proposes the primitives and the system selects them. The
public record contains the admitted tables and their certificates, but not the
search process. A reviewer cannot tell whether the search was broad or whether
the candidate set was curated.

**Required break:** an independent reimplementation or a source-available review
licence, plus a candidate-level log.

### CV-03 — self-scoring

The internal evaluator computes success and cost. The public verifier recomputes
the same formulas from the same rows. That catches arithmetic errors and
tampering, not evaluator bias.

**Required break:** an independent scorer with known-answer tests, applied to
fresh candidates.

### CV-04 — self-selection of experiments

Publication bias is the classic failure. The package preserves the nulls it was
given, but it cannot know what was never published.

**Required break:** a complete experiment ledger, including abandoned runs, and
an external audit of the ledger.

### CV-05 — self-evaluation of improvement

The meta-contrast is defined, run and scored internally. KSR-83's headroom gate
failed, which is a point in favour of honesty, but it does not make the
meta-evaluation independent.

**Required break:** an independent meta-evaluation with a real headroom oracle.

### CV-06 — self-chosen success criteria

SESOI and alpha are choices. They are preregistered, which limits p-hacking, but
the choice itself is not independent. A reviewer may reasonably choose a
different SESOI.

**Required break:** a reviewer-specified SESOI, fixed before the replication.

### CV-07 — evaluator validating evaluator

A second script by the same team can share the same bug or the same bias. The
zero-import property is necessary, not sufficient.

**Required break:** an independent implementation and an independent judge.

### CV-08 — operator seal

A signature proves who signed, not whether the signed statement is true. The seal
is useful for integrity and provenance. It is not a scientific endorsement.

**Required break:** external timestamping and independent custody.

### CV-09 — same-team "independent" verifier

The word "independent" in the verifier name means "does not import the engine",
not "written by an unaffiliated party". The package is explicit about this.

**Required break:** an unaffiliated verifier.

### CV-10 — contamination

If the system was developed with knowledge of the evaluation tasks, the held-out
set is contaminated. No public contamination audit exists.

**Required break:** a commitment to a hidden set before development, and an
independent audit of the development log.

### CV-11 — outcome selection

The published KSR set is a selected set. The package includes the failures it was
given, but not a complete registry of every experiment ever run.

**Required break:** an append-only experiment ledger.

### CV-12 — common mode

One host, one implementation, one team. A hardware or software common-mode
failure could produce a consistent but wrong result.

**Required break:** an independent replication on different infrastructure.

### CV-13 — self-reported compute

The cost ledger is self-reported. The package can recompute totals from published
rows, not from the original meter.

**Required break:** an externally metered run.

### CV-14 — self-reported novelty

The clone-membership test is exact. That is a genuine strength. But "outside the
frozen clone" is not the same as "scientifically novel". The generator's family
bounds the claim.

**Required break:** a blinded external novelty judge and a family-independent
criterion.

### CV-15 — self-reported external status

The package states 0 external reviewers. This is falsifiable: if a reviewer
completes a review, the statement changes. There is no incentive to fake it, and
the package has no place to name a fake reviewer.

**Required break:** none; the statement is already conservative.

---

## 3. Required independent validation procedures (A–J)

The mission asks for ten mechanisms. This is where each stands.

| Mechanism | Status in this package | What is still missing |
|---|---|---|
| **A. External benchmark datasets** | Not used by the core RSI records. E354 uses constructed suites. | A real external dataset with a frozen split. |
| **B. Hidden held-out evaluation sets** | Internal held-out splits exist; no externally hidden set. | A commitment to a set the system never sees, held by a reviewer. |
| **C. Independently specified task generators** | Specification provided (`BENCHMARK_SPECIFICATIONS.md`); no independent generator. | A reviewer-written generator. |
| **D. Independent scoring implementations** | `analysis/reanalyse_ksr.py` is an independent statistics implementation; not an independent task scorer. | A reviewer-written scorer. |
| **E. Blind evaluation** | Not performed. | Arm-blind scoring and a blinded novelty judge. |
| **F. Preregistered success criteria** | Present for KSR-83/92; no external timestamp. | An externally timestamped preregistration. |
| **G. Frozen baselines** | Present (FROZEN, RESET, compute-matched). | An independent implementation of the baselines. |
| **H. Independent statistical analysis** | Present in this package. | An unaffiliated statistician's analysis. |
| **I. Counterfactual experiments** | Present as arms (NO_INHERITANCE, NO_DIAGNOSIS, RESET, COMPUTE_2X). | More counterfactuals, especially for transfer and meta. |
| **J. Negative controls** | Present and preserved. | A known-null control on the reviewer's own substrate. |

---

## 4. What no single component may decide

The package enforces the following rule in its own outputs:

> No single CAIN component may be the sole authority for whether CAIN improved.

Concretely:

- The claim register does not accept an internal evaluator's verdict as final.
- The reproduction guide distinguishes record-level verification from
  replication.
- The status file separates READY / REVIEWED / REPLICATED.
- The tamper suite demonstrates that a self-consistent record can be forged, so
  integrity alone is not authority.
- The Phase 3 template requires an independent generator and scorer.
- The security scope requires an external review, not an internal one.

The residual problem is participation, not design: the independent components do
not exist until an independent person builds them.

---

## 5. Priority order for breaking the circles

1. **Independent task generator + scorer** (breaks CV-01, CV-02, CV-03, CV-07,
   CV-09, CV-10).
2. **Externally timestamped preregistration** (breaks CV-06 and the freeze-order
   problem).
3. **Independent replication** (breaks CV-12 and confirms or falsifies CV-01..05).
4. **External security review** (breaks the internal-audit circle for the
   evidence system).
5. **Complete experiment ledger** (breaks CV-04 and CV-11).
6. **External novelty judge** (breaks CV-14).
7. **External custody / transparency anchor** (breaks CV-08 and the T6 forgery
   limit).

Items 1–3 are scientific. Items 4–7 are infrastructural and organizational. None
can be completed by writing more documentation.
