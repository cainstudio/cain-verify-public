# Execution Report

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

**Executed:** 2026-12-07 · **Package commits:** main repository `fb650aa63`,
standalone review repository `fa1c421`.

This report records what was actually run for this package. It is not a
scientific result and it is not an external review.

---

## 1. Reproduction success rates

| Activity | Result | Rate | Meaning |
|---|---|---|---|
| Vendor record-level verifier, KSR-83 | 22/22 checks | 100% | Record integrity, not truth |
| Vendor record-level verifier, KSR-92 | 15/15 checks | 100% | Record integrity, not truth |
| Independent re-analysis, KSR-83 contrasts | all means and p-values match | 100% | Arithmetic reproduces |
| Independent re-analysis, KSR-92 contrasts | all means, p-values and decision classes match | 100% | Arithmetic reproduces |
| Full chain verification | 32/32 required checks | 100% | Infrastructure; 24 checks at the original run plus 8 seal/claim checks added 2026-12-07 |
| Review-time attested bundle verifier (`ksr92-attested`, Ed25519 + OMEGA seal) | PASS (exit 0) | 100% | Publication integrity + vendor authenticity (`cain42/evidence/2026-12`), not truth |
| Review-time attested bundle verifier (`ksr83-attested`, Ed25519 + DENIED seal) | PARTIAL (exit 3) | — | Ed25519 signature valid; official seal `OMEGA-000002051` is DENIED (preserved) |
| Reviewer verifier tamper suite | 18/18 (16/16 attacks rejected) | 100% | Offline pinned-key Ed25519 + manifest + Merkle + seal attack suite |
| Dual-TSA external RFC 3161 timestamp anchor (DigiCert + Sectigo) | 11/11 checks | 100% | Review-time external PKI anchor verified offline against OS root CAs (not pre-run) |
| Clean-environment clone + setup (standalone repo) | exit 0, 24/24 on 2026-12-07 | 100% | Historical run before the seal checks; the current package passes 32/32 locally |
| Partial tamper detection | 4/4 rejected | 100% | Byte flip, delete, manifest rewrite, Merkle rewrite |
| Fully self-consistent forgery | accepted | — | **Documented structural limit** |
| Contamination heuristic | 7/7 checks | 100% | Heuristic only; not a proof |
| External reviewer reproduction | 0 | 0% | No external party |
| External replication | 0 | 0% | No external party |

Do not average the top rows into a single "reproduction score". Record-level
reproduction is not replication.

---

## 2. KSR-83 independent re-analysis

All nine published contrasts recomputed from per-seed arrays. Means and p-values
match to numerical tolerance.

| Contrast | Effect | 95% CI | p | Holm |
|---|---:|---|---:|---:|
| H1b FULL vs NO_INHERITANCE | +0.3984 | [+0.3163, +0.4806] | 3.23e-08 | 1.94e-07 |
| H2a FULL vs NO_DIAGNOSIS | +0.4349 | [+0.3606, +0.5092] | 2.53e-09 | 1.77e-08 |
| H2b FULL vs SHUFFLED_MEMORY | +0.0156 | [−0.0730, +0.1043] | 0.7125 | 1.000 |
| H5 FULL vs COMPUTE_2X | −0.0885 | [−0.1914, +0.0143] | 0.0864 | 0.3455 |
| H6 far transfer | −0.0469 | [−0.1444, +0.0507] | 0.3189 | 0.9566 |
| H7a late−early | −0.2246 | [−0.2840, −0.1663] | 6.85e-07 | 3.42e-06 |
| H7b late−early vs RESET | +0.0195 | [−0.0716, +0.1107] | 0.6572 | 1.000 |
| H3 meta vs frozen (secondary) | −0.0208 | [−0.1108, +0.0692] | 0.6289 | — |
| H4 inheritance vs reset (secondary) | +0.0508 | [−0.0476, +0.1492] | 0.2886 | — |

H1a: 16/16 seeds admitted at least one certified out-of-closure primitive.
Second-order meta test: preregistered as blocked (headroom 0.0069 < 0.10).
Compounding: negative slope. The published record is honest; the strongest
positive claim is first-order inheritance.

---

## 3. KSR-92 independent re-analysis

All contrasts recomputed from 260 published lineages. Means, p-values and
decision classes match.

| Test | Effect | 95% CI | p | Holm | Decision |
|---|---:|---|---:|---:|---|
| H1 reuse vs no sharing | +0.8465 | [+0.8319, +0.8612] | ~0 | 0 | CONFIRMED |
| H2 vs task-specific | +0.0025 | [−0.0052, +0.0102] | 0.512 | 1.0 | INFORMATIVE_NULL |
| H3 vs human model | −0.0018 | [−0.0108, +0.0072] | 0.678 | 1.0 | INFORMATIVE_NULL |
| H4 invariance | +0.6516 | [+0.6404, +0.6628] | ~0 | 0 | CONFIRMED |
| H5 latent mapping | −0.0045 | [−0.0123, +0.0032] | 0.239 | 1.0 | INFORMATIVE_NULL |
| H6 symmetry | 0.0000 | [0, 0] | 1.0 | 1.0 | IDENTICAL |
| H7a shuffled tasks | +0.0032 | [−0.0135, +0.0199] | 0.694 | 1.0 | UNDERPOWERED |
| H7b shuffled args | +0.0036 | [−0.0112, +0.0184] | 0.619 | 1.0 | INFORMATIVE_NULL |
| H7c random shared | +0.0468 | [+0.0198, +0.0737] | 0.0018 | 0.0198 | CONFIRMED |
| H8 second-order vs frozen | +0.0091 | [−0.0009, +0.0192] | 0.0710 | 0.710 | INFORMATIVE_NULL |
| H9 vs reset | +0.0157 | [+0.0078, +0.0236] | 0.00054 | 0.0065 | SIGNIFICANT_BELOW_SESOI |
| H10 vs compute-matched | −0.00035 | [−0.0078, +0.0071] | 0.922 | 1.0 | INFORMATIVE_NULL |
| H11 within lineage | +0.0082 | [−0.0123, +0.0286] | 0.413 | 1.0 | UNDERPOWERED |
| H12 cross-domain | +0.0021 | [−0.0236, +0.0278] | 0.869 | 1.0 | UNDERPOWERED |

Reliability: false-ID 1.43% vs a ≤1% gate → FAIL. Second-order RSI: not
demonstrated.

---

## 4. Phase 3 factorial coverage

| Cell | Status |
|---|---|
| FROZEN | PRESENT |
| RESET | PRESENT |
| RANDOM | PRESENT |
| ADAPTIVE | APPROXIMATE |
| INHERITANCE | PRESENT |
| NO-META | APPROXIMATE |
| NO-TRANSFER | APPROXIMATE |
| SINGLE-GENERATION | **MISSING** |
| MULTIGENERATIONAL | PRESENT |
| RECURSIVE-META-IMPROVEMENT | PRESENT (blocked/null) |

A missing cell is a requirement for the next experiment, not a result to invent.

---

## 5. Adversarial results

| ID | Attack | Observed | Verdict |
|---|---|---|---|
| T1 | Clean bundle | ACCEPT 22/22 | Baseline |
| T2 | One byte appended | REJECT | Defended |
| T3 | Listed file deleted | REJECT | Defended |
| T4 | Manifest hash rewritten | REJECT | Defended |
| T5 | Merkle root rewritten | REJECT | Defended |
| T6 | Fully self-consistent forgery | ACCEPT 22/22 | **Structural limit** |
| T7 | Claim inflation | ACCEPT (no external claim) | Defended |

T6 is the important finding: a party controlling the whole record can forge a
record that the record-level verifier accepts. External anchoring is required.
See `docs/CRYPTOGRAPHIC_VERIFICATION.md` and
`security/FINDINGS_REGISTER.json` (R-01).

### 5.1 Seal status

| Record | Seal | Verdict | `authorizes` |
|---|---|---|---|
| KSR-83 | `OMEGA-000002051` | **DENIED** (verifier stage; packaging) | **false** |
| KSR-92 | `OMEGA-000002065` | ALLOWED | true |

The KSR-83 seal is a signed denial, not an approval. The earlier label
`OMEGA-000002016` was never issued for KSR-83 (it belongs to KSR-46).
`verification/verify_chain.py` records and checks the verdict, hashes the seal
file, and requires the seal's bundle root to equal the manifest root. That
rejects a T6-style forgery which does not also re-sign the seal; an attacker
holding the operator key can still re-sign. Do not describe KSR-83 as sealed or
authorised.

---

## 6. Statistical calibration (known ground truth)

| Check | Result |
|---|---:|
| Single-test type-I error, nominal 0.05 | 0.04875 |
| Uncorrected family-wise error, 7 tests | 0.3075 |
| Holm family-wise error, 7 tests | 0.0470 |
| Optional stopping, peek every 5 up to n=100 | 0.248 |
| Power, delta 0.5, SD 1, n=20 | 0.562 |

The optional-stopping result is a warning: peeking and stopping at p<.05
inflates the false-positive rate roughly fivefold. The KSR records claim a fixed
stopping rule; a reviewer should demand the raw run log.

---

## 7. Security findings

| ID | Severity | Status |
|---|---|---|
| R-01 self-consistent forgery accepted | HIGH | OPEN structural |
| R-02 KSR-83 unlisted presentation files | LOW | MITIGATED in this package |
| R-03 same-team record verifiers | MEDIUM | PARTIALLY MITIGATED |
| R-04 external timestamp | MEDIUM | PARTIALLY MITIGATED (dual-TSA DigiCert + Sectigo RFC 3161 review-time anchor; pre-run freeze remains unanchored retroactively) |
| R-05 no external security review | HIGH | OPEN |
| R-06 engine source withheld | MEDIUM | OPEN (IP) |

The internal F42 findings are carried in `security/FINDINGS_REGISTER.json`. None
is externally resolved.

---

## 8. Remaining blockers

1. No independent task generator.
2. No independent scorer.
3. No external timestamp of the preregistration freeze.
4. No blinded external novelty judge.
5. No external reviewer.
6. No external replication.
7. No external security review.
8. Engine source withheld.

These are disclosed, not hidden. The package is ready for review; it has not been
reviewed.

---

## 9. Declaration

> **READY FOR INDEPENDENT REVIEW: YES.**
>
> **INDEPENDENTLY REVIEWED: NO — 0 external reviewers.**
>
> **INDEPENDENTLY REPLICATED: NO — 0 external replications.**
>
> **AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. LEVEL E: NOT ESTABLISHED.**
