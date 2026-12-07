# Cryptographic Verification and Chain of Evidence

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

This document explains what the cryptographic evidence does, what it does not do,
and how to check it from a clean environment. The machine-readable chain is
`SCIENTIFIC_EVIDENCE_INDEX.json`; the check is `verification/verify_chain.py`.

---

## 1. The chain

For every published experiment:

```
preregistration
   -> dataset / task generator
   -> configuration / engine hashes
   -> raw record
   -> analysis / statistics
   -> result report
   -> Merkle root
   -> OMEGA seal (operator-signed)
   -> public conclusion
```

The index records, for each experiment:

- experiment ID;
- repository commit (upstream and package);
- preregistration path and SHA-256;
- dataset path and SHA-256;
- configuration fingerprint;
- raw-record path and SHA-256;
- verifier path and SHA-256;
- result fingerprint;
- manifest SHA-256 and Merkle root;
- seal label, number, verdict and limitation;
- external review and reproduction status;
- claim IDs that depend on it.

A reviewer can recompute every field. Nothing is trusted because the vendor says
so.

---

## 2. What the checks prove

| Check | Proves | Does not prove |
|---|---|---|
| SHA-256 of a file | The bytes match the recorded digest | The bytes are true |
| Manifest | Every listed file is present and unchanged | No unlisted file matters |
| Merkle root | The set of listed digests is committed to by one root | The root is externally known |
| Preregistration hash | The file matches the hash in the record | The file existed before the run |
| Vendor verifier | The record is internally consistent | The result is scientifically valid |
| OMEGA seal | An operator key signed a record at a time | Independent review or truth |
| External timestamp (missing) | A record existed before a public point in time | The result is correct |
| Independent replication (missing) | An unaffiliated party obtained a consistent result | The result is universal |

The distinction between the first six rows and the last two is the whole point
of this section.

---

## 3. One-command verification

```bash
./setup.sh
```

or:

```bash
python3 verification/build_index.py
python3 verification/verify_chain.py
```

`verify_chain.py`:

1. checks the status line and the milestone flags;
2. recomputes every recorded SHA-256;
3. checks each vendored manifest and Merkle root;
4. checks each preregistration hash;
5. runs each vendor verifier in a clean temporary copy with `python3 -I`;
6. checks that the package does not claim external review or replication;
7. checks the independent re-analysis result;
8. checks that the tamper suite was executed.

Output: `verification/VERIFICATION_REPORT.json`.

Expected:

- KSR-83: 22/22.
- KSR-92: 15/15.
- All hashes match.
- `all_required_checks_pass: true`.

If a check fails, the command exits non-zero. Do not ignore it.

---

## 4. The seal

An OMEGA seal is an operator-signed record. It is useful for:

- showing that a bundle existed in a particular form at a particular time;
- detecting later edits;
- linking a public conclusion to a record.

It is **not**:

- an independent review;
- an endorsement;
- a scientific truth claim;
- a substitute for replication;
- a proof that the operator did not fabricate the record.

The seal record itself says this. The two records have different seal outcomes:

| Record | Seal | Verdict | `authorizes` | Meaning |
|---|---|---|---|---|
| KSR-83 | `OMEGA-000002051` | **DENIED** | **false** | The seal service said NO at the `verifier` stage (packaging: unlisted presentation files). The published record is a signed denial, not an authorisation. |
| KSR-92 | `OMEGA-000002065` | ALLOWED | true | Every stage passed at sealing time. |

For KSR-92:

> "Integrity of the record at sealing time (verifier 15/15 + IP guard). Not
> external review, not scientific truth."

For KSR-83, an earlier version hard-coded `OMEGA-000002016`, a label that was
never issued for this bundle (it belongs to KSR-46); the record now says so.
That correction is honest and is disclosed in the record, but it does **not**
turn the denial into an approval. The vendored bundle verifies 22/22 because the
unlisted presentation files were removed; that is a packaging fix, not a
re-seal. **Do not describe KSR-83 as sealed, allowed or authorised.**

---

## 5. A demonstrated limit: the self-consistent forgery

`adversarial/tamper_suite.py` runs seven tests. T1–T5 show that the manifest and
Merkle chain catches partial tampering:

| Test | Attack | Result |
|---|---|---|
| T1 | clean bundle | ACCEPT 22/22 |
| T2 | one byte appended to a listed file | REJECT |
| T3 | delete a listed failure record | REJECT |
| T4 | rewrite one manifest hash | REJECT |
| T5 | rewrite the Merkle root | REJECT |
| T6 | fully self-consistent forgery | **ACCEPT 22/22** |
| T7 | claim-inflation gate | ACCEPT (no external claim) |

T6 modifies the raw confirm curves, recomputes the statistics, updates the report
verdict, rewrites the manifest and Merkle root, and the vendor verifier accepts
the result. This is not a bug in the verifier; it is the definition of a
record-level check. A hash chain can prove internal consistency, not external
correspondence.

The package's own `verification/verify_chain.py` adds two bindings the vendor
verifier does not: it records the seal file's SHA-256, and it requires the
seal's `bundle_merkle_root` to equal the manifest root. A T6-style forgery that
rebuilds the manifest but cannot re-sign the seal is therefore rejected by
`verify_chain.py`. An attacker who holds the operator signing key can still
re-sign; that is why the limit is structural, not solved.

**Implication:** a seal or a verifier pass is evidence of integrity relative to
an anchor, not evidence of truth. The mitigation is external anchoring:

- publish the raw record hash to a public transparency log or timestamp service
  before the run;
- have an independent custodian hold the record;
- have an independent party execute the analysis from a copy they control.

Without one of these, a determined operator can forge a self-consistent record.
The package says so rather than hiding it.

---

## 6. Keys and signatures

- The public key registry is published in the upstream repository
  (`PINNED_SIGNER_KEYS.json`). It includes keys for the daily package, the
  publisher, the evidence bundle and the docket.
- Private keys are not in this package and must never be.
- The operator has rotated keys after an exposure; the registry records
  revocations. A reviewer should check the revocation list, not just the key.
- A signature proves possession of a private key. It does not prove that the
  signer is honest, independent, or correct.
- Do not trust a key served by the same host as the record. Pin the fingerprint
  from an independent source (a prior commit, a published paper, a transparency
  log).

If you find a private key, token or credential in this repository, report it to
`security@cainstudio.online` immediately. Do not exploit it.

---

## 7. Replay, substitution and manifest attacks

The record-level design should resist:

| Attack | Expected defence | Check |
|---|---|---|
| Manifest substitution | Merkle root + seal | T4/T5 |
| File substitution | SHA-256 per file | T2 |
| Silent deletion | manifest completeness | T3 |
| Partial edit | recomputation from raw | T2/T4 |
| Replay of an old record | version/commit fields | inspect `upstream_git_commit` and seal label |
| Total re-forgery | external anchor | **T6 fails**; needs external timestamp |
| Key substitution | pinned key fingerprint | compare with an independent source |
| Revoked key reuse | revocation list | check the registry |

An external security review should test the hosted verification path, key
management and revocation propagation. That is out of scope here.

---

## 8. How to check a single file

```bash
sha256sum evidence/ksr83/KSR83_STATISTICS.json
python3 - <<'PY'
import json
idx = json.load(open("SCIENTIFIC_EVIDENCE_INDEX.json"))
for e in idx["experiments"]:
    if e["experiment_id"] == "KSR-83":
        print(e["raw_record"])
PY
```

Compare the digest. If it differs, the record has changed since the index was
built. Rebuild the index only if you trust the change; otherwise treat it as a
provenance failure.

---

## 9. What an auditor should demand next

1. An external timestamp of the preregistration and the raw record.
2. A signature from an independent custodian, not only the operator.
3. A transparency log entry that can be checked without the operator's server.
4. A key ceremony with a published, independently witnessed fingerprint.
5. A revocation test that propagates to an offline verifier.
6. A third-party security review of key management and manifest handling.
7. A clean-room execution of the verifier by an unaffiliated party, with the
   output published.

Items 1–3 would close the T6 gap. Items 4–6 are in
`docs/SECURITY_REVIEW_SCOPE.md`. Item 7 is the external milestone this package
cannot achieve alone.
