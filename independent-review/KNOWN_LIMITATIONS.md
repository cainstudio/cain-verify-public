<!-- Root-level copy for the Phase 9 deliverable index. Canonical copy: docs/KNOWN_LIMITATIONS.md -->

# Known Limitations

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

This is the uncomfortable list. Each item states the limitation, its consequence,
and what would remove it. If a limitation has no feasible fix, it says so.

---

## A. Scientific limitations

### L-01 — Constructed substrates only

**What:** The core RSI records (KSR-83, KSR-92) run on constructed finite
algebras and finite-field task families. E354 uses constructed suites too.

**Consequence:** The results support narrow causal claims about these substrates.
They do not support general intelligence, real-world discovery, or broad
transfer.

**Would remove it:** A replication on an external, independently specified domain
with a real held-out set and an independent scorer. Not a new constructed suite.

**Feasible now?** Partially; requires an independent researcher and compute.

### L-02 — No second-order RSI demonstrated

**What:** KSR-83's meta-headroom gate failed (0.0069 < 0.10); KSR-92 H8 was a
null (p=0.071, Holm=0.71); E354's Level 2 lost to global search.

**Consequence:** The central RSI claim is not established. First-order
inheritance is not recursive self-improvement.

**Would remove it:** A preregistered experiment with real meta-headroom, a
meta-learner that captures it at matched budget, on fresh tasks, replicated
independently.

**Feasible now?** Requires a new design and an independent party. Not a
re-analysis.

### L-03 — No compounding

**What:** KSR-83's late−early slope is −0.225 (negative, CI excludes zero);
KSR-92 H10 is null and H11 underpowered.

**Consequence:** "Later generations improve faster" is contradicted or not
demonstrated. A flat curve is not compounding.

**Would remove it:** A long-horizon run with a positive slope, a CI excluding
zero, and a win over RESET and compute-matched controls.

### L-04 — Weak cross-domain transfer

**What:** KSR-83 far transfer −0.047 (n.s.); KSR-92 H12 +0.0021 (underpowered);
E354 3/4 transfer pairs failed Holm.

**Consequence:** The mechanism is not shown to generalise beyond its family.

**Would remove it:** A genuinely different generator with a preregistered
transfer effect.

### L-05 — Internal tasks and scorer

**What:** The task generator and scorer are part of the same programme. The public
verifiers are record-level and written by the same team.

**Consequence:** The evaluation is not independent. Held-out status is asserted,
not externally provable.

**Would remove it:** An independent generator, a hidden held-out set, and an
independent scorer. This is the single most important missing piece.

### L-06 — No blinded external novelty judge

**What:** KSR-83 novelty is exact relative to a frozen clone, but no external
blinded researcher scored it.

**Consequence:** "Novel" is a formal property, not an externally validated
scientific novelty claim.

**Would remove it:** A blinded panel or a formal novelty criterion that does not
depend on the generator's family.

### L-07 — Small effects and underpowered nulls

**What:** KSR-92 H8/H11/H12 have MDEs near or above the SESOI.

**Consequence:** The nulls are "no effect of the preregistered size detected",
not "proven absent".

**Would remove it:** More seeds, a hierarchical model, or an equivalence test with
a prespecified margin.

### L-08 — Pilot degrees of freedom

**What:** Both KSR-83 and KSR-92 disclose unsealed pilots that changed the metric
or the survival model before the confirmatory run.

**Consequence:** The design is not fully preregistered from the first run. The
pilot is disclosed, but a reviewer cannot verify that no other pilot informed the
final design.

**Would remove it:** A fresh preregistration for the replication, with no pilot
reuse, or a full pilot ledger.

### L-09 — One host, one implementation

**What:** The runs were executed on one host by one team.

**Consequence:** Common-mode failures, host load, and implementation-specific
artefacts cannot be excluded.

**Would remove it:** A replication on a different host with an independent
implementation.

### L-10 — No external timestamp

**What:** The preregistration is hosted by the operator. There is no public
timestamp or transparency-log entry that fixes the freeze time.

**Consequence:** The ordering of freeze vs run is operator-asserted.

**Would remove it:** Publish the preregistration hash to a public timestamp
(OpenTimestamps, a public ledger, a university archive) before the run.

---

## B. Evidence and cryptographic limitations

### L-11 — Record-level verification is not replication

**What:** The public verifiers recompute statistics from published rows. They do
not re-execute the engine or re-score new candidates.

**Consequence:** A reviewer can confirm internal consistency, not the truth of the
result.

**Would remove it:** Engine source or an independent reimplementation, plus an
independent scorer.

### L-12 — Self-consistent forgery is accepted

**What:** `adversarial/tamper_suite.py` T6 constructs a fully self-consistent
forged KSR-83 bundle (raw curves, statistics, report verdict, manifest, Merkle
root) and the vendor verifier accepts it 22/22.

**Consequence:** A party that controls the whole record can forge a record that
the record-level verifier accepts. Hashes prove consistency, not correspondence
to reality.

**Would remove it:** External anchoring: a public timestamp of the raw record, a
transparency log, or an independent custodian. A stronger hash cannot fix this.

### L-13 — Operator-controlled seals

**What:** OMEGA seals are issued by an operator-controlled service with an
operator-held key.

**Consequence:** A seal proves that an operator-signed record existed at a point
in time. It is not an independent endorsement and not a scientific truth claim.

**KSR-83 specifically:** its official seal is `OMEGA-000002051` with verdict
**DENIED** and `authorizes=false`; the earlier label `OMEGA-000002016` was never
issued for that bundle. KSR-83 is therefore **not** an allowed/sealed record,
even though it verifies 22/22 after the packaging fix. Of the two strongest
records, only KSR-92 has an ALLOWED seal.

**Would remove it:** A third-party timestamp/transparency anchor and independent
custody.

### L-14 — Withheld engine source

**What:** The KSR-83/KSR-92 engine is withheld by IP rule. Only hashes are
published.

**Consequence:** A reviewer cannot re-derive primitive tables or re-execute the
invention process. The strongest possible reproduction is record-level.

**Would remove it:** A source-available review licence under NDA for named
reviewers, or a clean-room independent reimplementation. Both require an
organizational decision, not a code change.

### L-15 — No external security review

**What:** No external security firm has reviewed the cryptographic evidence
system.

**Consequence:** The security claims are internal. Findings F42-01..10 are from an
internal audit; some remain open.

**Would remove it:** Commission an external review under
`docs/SECURITY_REVIEW_SCOPE.md`. Funding and authorization are external
dependencies.

---

## C. Participation limitations

### L-16 — Zero external reviewers

**What:** No unaffiliated researcher has completed a documented review.

**Consequence:** The milestone is READY FOR INDEPENDENT REVIEW, not INDEPENDENTLY
REVIEWED.

**Would remove it:** A real reviewer publishes a real report. It cannot be
manufactured by CAIN.

### L-17 — Zero external replications

**What:** No unaffiliated party has re-run an experiment and obtained a consistent
result.

**Consequence:** The milestone INDEPENDENTLY REPLICATED is not achieved.

**Would remove it:** An independent replication. Record-level re-analysis is not
enough.

### L-18 — Recruitment depends on trust and funding

**What:** Reviewers may require compensation, compute, or institutional approval.
CAIN cannot compel participation.

**Consequence:** The external milestones may remain at zero for a long time.

**Would remove it:** A credible invitation, a budget, and a conflict-of-interest
policy. The invitation is in `docs/EXTERNAL_REVIEW_INVITATION.md`.

---

## D. Scope limitations

### L-19 — Governance claims are out of scope

**What:** This package reviews RSI and evidence claims. It does not audit the
governance kernel, the hosted platform, PBFT consensus, or the product claims.

**Consequence:** A reader should not infer that governance claims are verified by
this package.

**Would remove it:** A separate governance/security review with its own scope.

### L-20 — Live infrastructure is not tested

**What:** No credentials, no live endpoint tests, no load tests.

**Consequence:** Hosted behaviour, latency, isolation and availability are not
covered.

**Would remove it:** An authorized live review with a separate scope and rules of
engagement.

### L-21 — Legal and IP constraints

**What:** Some evidence cannot be published (engine source, private keys,
customer data, certain model weights).

**Consequence:** The package is not a full source release. It is the maximum
public evidence consistent with the IP policy.

**Would remove it:** A legal decision to release more, or a controlled review
environment. Not a technical fix.

---

## E. Honesty constraints

### L-22 — Status labels are not achievements

**What:** "READY FOR INDEPENDENT REVIEW" is an infrastructure state.

**Consequence:** It must never be displayed as "reviewed", "approved",
"certified" or "independently verified".

**Would remove it:** Nothing. This is a permanent labelling rule.

### L-23 — A negative result is not a failure of the package

**What:** The package reports nulls and contradictions prominently.

**Consequence:** A reader who wants a success story will be disappointed. That is
intentional.

**Would remove it:** Nothing. Scientific quality requires preserving the nulls.

### L-24 — No aggregate score

**What:** The package does not compute a single "scientific score" or "RSI score".

**Consequence:** Claims must be read individually, with their own evidence and
limitations.

**Would remove it:** Nothing. Aggregation would hide exactly the distinctions that
matter.

---

## Quick reference: what is feasible now vs blocked

| Limitation | Fixable by this package? | Blocker |
|---|---|---|
| Record-level verification | Yes | — |
| Independent re-analysis | Yes | — |
| Tamper/forgery tests | Yes | — |
| Independent generator/scorer | No | Needs an independent researcher |
| Engine re-execution | No | IP decision |
| External security review | No | Funding/authorization |
| External review | No | Participation |
| External replication | No | Participation + compute |
| Public timestamp of prereg | No | Requires a public anchor before the run |
| Source release | No | Legal/IP decision |
