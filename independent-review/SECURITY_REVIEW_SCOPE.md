<!-- Root-level copy for the Phase 9 deliverable index. Canonical copy: docs/SECURITY_REVIEW_SCOPE.md -->

# External Security Review Scope

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

**Current external review status: NOT COMMISSIONED. 0 external security reviews completed.**

This document is a scope and rules-of-engagement package for an external security
firm or independent researcher. It is not a security audit, and it does not claim
that one has occurred. The internal findings below are from the CAIN-42 internal
audit (`CAIN42_MASTER_STATUS.json`); they are not external findings, and none of
them may be marked externally resolved without an external retest.

---

## 1. Objective

Determine whether the cryptographic evidence system and its verifiers can be
made to:

1. accept a forged or substituted record;
2. accept a record signed by an unauthorized or revoked key;
3. replay an old record as current;
4. verify a manifest that does not match the served evidence;
5. leak authority or evidence across a privilege boundary;
6. hide a modification from an offline verifier;
7. be compromised through a dependency or supply-chain path.

The review is about **evidence integrity and provenance**, not about whether the
scientific claims are true. Those are separate reviews.

---

## 2. In-scope components

| Area | What to review |
|---|---|
| **Key management** | Generation, storage, rotation, revocation, separation of duties, recovery, key ceremony |
| **Signature validation** | Algorithms, domain separation, canonicalization, error handling, fail-closed behaviour |
| **Manifest substitution** | Merkle construction, duplicate leaves, empty-tree handling, path traversal, unlisted files |
| **Merkle verification** | Root recomputation, second-preimage resistance assumptions, inconsistent tree shapes |
| **Replay resistance** | Nonces, epochs, timestamps, version binding, commit binding |
| **Authorization enforcement** | Whether a valid proof can be used as permission; whether a verifier grants authority |
| **Evidence provenance** | Chain from raw record to public conclusion; whether a label can be relabelled |
| **Supply-chain security** | Dependencies, lockfiles, SBOM, build reproducibility, artifact substitution |
| **Verifier isolation** | Zero-import claims, interpreter isolation, environment variables, working directory |
| **Dependency vulnerabilities** | Known CVEs, abandoned packages, typosquatting |
| **Privilege boundaries** | Same-uid residual risk, container escape, file permissions |
| **Tamper resistance** | Offline modification, manifest rewrite, self-consistent forgery |
| **Audit-log integrity** | Append-only guarantees, deletion, truncation, clock manipulation |

---

## 3. Out of scope

- The truth of the scientific claims (separate review; see
  `docs/RSI_CLAIM_REGISTER.md`).
- The hosted platform's availability, latency or capacity (separate review).
- Customer data, production credentials, or live customer environments.
- Social engineering, physical security, or insider threat beyond the evidence
  path.
- Legal or regulatory compliance.
- Any action that modifies production state without written authorization.

---

## 4. Rules of engagement

1. **Written authorization** is required before any live testing.
2. **Offline first.** The package is designed for offline review. Live testing
   requires a separate authorization and a test account.
3. **No denial of service.** Do not run load tests against production.
4. **No data exfiltration.** Use synthetic records. If you encounter real data,
   stop and report.
5. **No credential harvesting.** Do not attempt to extract private keys.
6. **Coordinated disclosure.** Report critical findings privately to
   `security@cainstudio.online` before publication. A reasonable window is 90
   days or a mutually agreed date.
7. **Evidence retention.** Keep logs, commands and outputs. A finding without a
   reproducible test is not a finding.
8. **No claim of endorsement.** Completing the review does not authorize CAIN to
   describe you as an endorser. The report is yours; CAIN may link to it only
   with permission.

---

## 5. Required deliverables

For each finding:

- ID, title, severity (CRITICAL/HIGH/MEDIUM/LOW/INFORMATIONAL);
- affected component and version/commit;
- preconditions;
- reproduction steps and a minimal proof of concept;
- observed vs expected behaviour;
- impact;
- remediation recommendation;
- retest requirement;
- whether the finding is in the public record or a new discovery.

Plus:

- a coverage statement (what was tested and what was not);
- a dependency/SBOM review;
- a key-management assessment;
- a statement of limitations;
- an overall verdict that does **not** collapse all findings into a single
  "PASS".

---

## 6. Severity definitions

| Severity | Definition |
|---|---|
| **CRITICAL** | A forged, substituted or unauthorized record can be accepted as valid with no special access, or authority can be obtained from a proof. |
| **HIGH** | A record can be modified or replayed under realistic conditions, or a verification path can be bypassed with limited access. |
| **MEDIUM** | A defence is weaker than claimed; exploitation requires unusual conditions or chained issues. |
| **LOW** | A hardening gap with limited direct impact. |
| **INFORMATIONAL** | A design observation, documentation issue, or defence-in-depth suggestion. |

---

## 7. Current internal findings (not external)

These are carried from the CAIN-42 internal audit. They are **not** externally
verified. Some are open. A finding is not resolved until an external retest
confirms the fix.

| ID | Component | Severity | Status | Retest required |
|---|---|---|---|---|
| F42-01 | E34 tool boundary | CRITICAL | FIXED (internal) | Yes |
| F42-02 | E34 governed_invoke front door | CRITICAL | FIXED (internal) | Yes |
| F42-03 | E36 collective_gate | HIGH | FIXED (internal) | Yes |
| F42-04 | E37 SovereignDomain | MEDIUM | FIXED (internal) | Yes |
| F42-05 | E35 gate_decide | HIGH | FIXED (internal) | Yes |
| F42-06 | E30 cross-domain / CATCP | HIGH | **OPEN** (protocol change needed: issuer signatures + pinned keys) | Yes |
| F42-07 | E27 govcontrol | MEDIUM | PARTIALLY_FIXED | Yes |
| F42-08 | PBFT replicas | MEDIUM | MITIGATED_IN_LIBRARY (not in live engine) | Yes |
| F42-09 | Hosted gateway sandbox-run | CRITICAL | FIXED_IN_CODE; live only after restart (not verified) | Yes |
| F42-10 | E38 eBPF runtime | MEDIUM | **OPEN** | Yes |

**Important:** "FIXED (internal)" means the internal team believes it is fixed
and has a regression test. It does not mean an external reviewer verified it.

---

## 8. Findings specific to this review package

| ID | Finding | Severity | Status |
|---|---|---|---|
| R-01 | A fully self-consistent forged KSR-83 bundle is accepted by the vendor verifier (T6) | **HIGH** (structural limit) | OPEN; requires external anchoring |
| R-02 | The published KSR-83 bundle originally contained unlisted presentation files (`app.js`, `style.css`, `index.html`, `data/evidence.json`), causing its own verifier to fail 21/22 | LOW (packaging) | MITIGATED in this package by removing unlisted files and recording their hashes |
| R-03 | Record-level verifiers are same-team artefacts | MEDIUM | PARTIALLY_MITIGATED by an independent re-analysis and tamper suite; external verifier still missing |
| R-04 | No external timestamp of preregistration or raw record | HIGH (provenance) | OPEN; requires a public anchor |
| R-05 | No external security review | HIGH (assurance) | OPEN; this scope is the preparation |
| R-06 | Engine source withheld, so candidate-level provenance cannot be audited | MEDIUM | OPEN; IP decision |

R-01 is the most important. A hash chain that is entirely under one party's
control cannot distinguish a true record from a self-consistent forgery. The
correct remediation is external anchoring, not a stronger hash.

---

## 9. Suggested test plan

### 9.1 Offline record tests

1. Recompute every hash and Merkle root.
2. Add an unlisted file; confirm rejection.
3. Remove a listed file; confirm rejection.
4. Rewrite one manifest hash; confirm rejection.
5. Rewrite the Merkle root; confirm rejection.
6. Construct a self-consistent forgery; confirm whether it is accepted.
7. Swap two records with the same shape; confirm version/commit binding.
8. Replay an old record as current; confirm rejection.
9. Substitute a key; confirm pinned-fingerprint rejection.
10. Use a revoked key; confirm rejection.

### 9.2 Key and signature tests

1. Verify domain separation between record types.
2. Check canonicalization (JSON key order, unicode, number formats).
3. Test signature malleability.
4. Test empty and malformed manifests.
5. Test duplicate leaves in the Merkle tree.
6. Test path traversal in manifest paths.
7. Test symlink handling.
8. Test clock manipulation and expiry.
9. Test key rotation and revocation propagation.
10. Test recovery from a lost key.

### 9.3 Isolation and supply chain

1. Confirm the verifier imports no CAIN module (AST and runtime).
2. Confirm `python3 -I` isolation.
3. Check environment-variable influence.
4. Check working-directory influence.
5. Check dependency lockfiles and SBOM.
6. Check for typosquatted packages.
7. Check build reproducibility.
8. Check artifact substitution in CI.

### 9.4 Live tests (only with authorization)

1. Manifest vs served evidence.
2. Replay of an old evidence ID.
3. Cross-tenant evidence access.
4. Rate-limit and enumeration behaviour.
5. Revocation propagation latency.
6. Fail-closed behaviour under dependency failure.

---

## 10. Exit criteria

The external review is complete when:

- every in-scope area has a coverage statement;
- every finding has a severity, reproduction and remediation;
- every CRITICAL/HIGH finding has a retest result;
- the report states what was not tested;
- the report does not claim more than it tested;
- the report is published by the reviewer (or by CAIN with permission).

The package will then record the review in `SCIENTIFIC_EVIDENCE_INDEX.json` with
the reviewer's name only if the reviewer consents. Until then, the status remains
**NOT COMMISSIONED**.

---

## 11. Contact

`security@cainstudio.online`

Please include the package commit, the component, a minimal reproduction, and
whether you intend to publish. Do not include private keys or customer data.
