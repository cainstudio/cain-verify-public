# Review Status — literal, not aspirational

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

**Generated:** 2026-12-07

---

## Milestone table

| Milestone | Required evidence | Current | Notes |
|---|---|---|---|
| **READY FOR INDEPENDENT REVIEW** | Public evidence, executable verification, reproduction instructions, claim register, negative results, limitations, reviewer templates, no dependence on engine source or vendor infrastructure. | **YES** | This package. Verified by `verification/verify_chain.py`. |
| **INDEPENDENTLY REVIEWED** | At least one unaffiliated researcher completed a documented review, published under their own control. | **NO** | 0 reviewers. No names, affiliations, quotes or badges are claimed. |
| **INDEPENDENTLY REPLICATED** | An unaffiliated party re-ran the experiment under a protocol fixed in advance and obtained a consistent result, or a clearly bounded partial reproduction. | **NO** | 0 replications. Record-level re-analysis is not replication. |

A fourth state is sometimes useful:

| State | Current |
|---|---|
| **RECORD-LEVEL REPRODUCED (same package, same team)** | Yes: vendor verifiers 22/22 (KSR-83) and 15/15 (KSR-92); independent re-analysis matches. |
| **EXTERNALLY REVIEWED** | No. |
| **EXTERNALLY REPLICATED** | No. |

---

## What was actually executed for this package

| Check | Result | Where |
|---|---|---|
| KSR-83 manifest, Merkle root, prereg hash, 22 checks | PASS 22/22 | `verification/VERIFICATION_REPORT.json` |
| KSR-92 manifest, Merkle root, prereg hash, 15 checks | PASS 15/15 | `verification/VERIFICATION_REPORT.json` |
| Full chain verification (includes seal hash, verdict and seal-root binding) | PASS 32/32 | `verification/VERIFICATION_REPORT.json` |
| Review-time attested bundle verifier (`ksr92-attested`, Ed25519 + seal) | PASS (exit 0) | `verifier/AUDIT_RESULTS.json` |
| Review-time attested bundle verifier (`ksr83-attested`, Ed25519 + DENIED seal) | PARTIAL (exit 3 — DENIED seal preserved) | `verifier/AUDIT_RESULTS.json` |
| Reviewer verifier tamper suite (16 attacks + 2 controls) | PASS 18/18 (16/16 attacks rejected) | `verifier/TAMPER_TEST_RESULTS.json` |
| Dual-TSA external RFC 3161 timestamp anchor (DigiCert + Sectigo, OS root CAs) | PASS 11/11 (review-time anchor) | `anchors/verify_rfc3161.py` |
| Detached Ed25519 review-time attestation | KSR-92 PASS; KSR-83 PARTIAL (seal DENIED) | `ATTESTATION.md`, `verifier/` |
| Independent recomputation of every KSR-83 contrast | PASS (mean and p within tolerance) | `analysis/REANALYSIS_RESULTS.json` |
| Independent recomputation of every KSR-92 contrast | PASS (mean, p, decision class) | `analysis/REANALYSIS_RESULTS.json` |
| Phase 3 factorial coverage | 9 of 10 cells present or approximate; SINGLE-GENERATION missing | `analysis/PHASE3_FACTORIAL_GAP.json` |
| Tamper detection (byte flip, delete, manifest rewrite, Merkle rewrite) | 4/4 rejected | `adversarial/TAMPER_TEST_RESULTS.json` |
| Fully self-consistent forgery accepted by the record-level verifier | Yes (documented limitation) | `adversarial/TAMPER_TEST_RESULTS.json` T6 |
| Stats calibration (type I, family-wise error, optional stopping) | See results | `benchmarks/evaluator_calibration/RESULTS.json` |
| External review | Not performed | — |
| External replication | Not performed | — |

---

## Exact science-state declarations

These are the only allowed headline declarations for this package:

1. **AGI: NOT ESTABLISHED.** No claim in the register meets a general-intelligence
   bar. Constructed benchmark gains do not change this.
2. **RSI: EXPERIMENTAL.** First-order inheritance is supported but preliminary on
   constructed substrates. Second-order meta-improvement and generational
   compounding are not demonstrated; KSR-83's measured late−early slope is
   negative.
3. **LEVEL E: NOT ESTABLISHED.** No Level E claim is made or supported.

Do not collapse these into one "PASS". Do not convert "ready for review" into
"reviewed". Do not convert "record-level reproduced" into "independently
replicated".

### Seal status (not a pass/fail badge)

| Record | Official seal | Verdict | `authorizes` |
|---|---|---|---|
| KSR-83 | `OMEGA-000002051` | **DENIED** (verifier stage; packaging) | **false** |
| KSR-92 | `OMEGA-000002065` | ALLOWED | true |

KSR-83 is **not** a sealed/authorised record. The earlier `OMEGA-000002016`
label was never issued for it. A denial is not an approval.

---

## Open blockers to a stronger scientific status

| Blocker | Type | Consequence |
|---|---|---|
| No external reviewer | Participation | Cannot claim INDEPENDENTLY REVIEWED. |
| No external replication | Participation | Cannot claim INDEPENDENTLY REPLICATED. |
| Engine source withheld | IP | Cannot re-execute the invention engine; only record-level analysis. |
| Task generator internal | Design | Held-out status is asserted, not independently provable. |
| One host / one programme | Design | Common-mode and selection risks remain. |
| No pre-run external timestamp of historical preregistrations | Provenance | Ordering of freeze vs run is operator-asserted; review-time package and pinned keys are now externally timestamped via DigiCert + Sectigo RFC 3161 TSAs (`anchors/verify_rfc3161.py`). |
| No blinded external novelty judge | Evaluation | KSR-83 novelty is exact but internal. |
| Self-consistent forgery accepted | Cryptographic limit | Seals and manifests prove integrity relative to an anchor, not truth. |

Each blocker is mapped to a mitigation or a required next experiment in
`docs/KNOWN_LIMITATIONS.md` and `docs/CIRCULAR_VALIDATION_REGISTER.md`.
