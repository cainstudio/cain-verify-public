# KSR-48 — 48-rung recursive intelligence compounding mission

**Status: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**

**Mission state: BLOCKED at Phase 0. Zero rungs validated. No rung is counted because code exists.**

This is the honest mission-control record for the 48-rung prompt. It separates
three things the prompt and the vision deliberately keep distinct:

1. cryptographic/software integrity,
2. a real, bounded, within-family experimental result,
3. a scientific claim about recursive intelligence compounding.

Only (1) and (2) are present. (3) is not.

---

## 1. What was verified in this session

| Check | Result |
|---|---|
| Live host readiness | **BLOCKED** — load 89.0 on 8 cores (11.1×), swap 0.40/15.7 GiB free |
| Readiness gate refuses execution | **PASS** — `run_rungs.py --execute --confirm` exits 3 with the blocker named |
| KSR-48 lineage/registry tests | **PASS** — 12/12 (5 lineage + 7 productivity) |
| Starting-lineage manifest is honest | **PASS** — G0 is a validated *fixed operator*, not a recursive improver |
| External reproductions | **0** |
| Concurrent campaigns left untouched | KSR-36, KSR-37, KSR-38 (no kill, no overwrite) |

The host is running three concurrent KSR campaigns plus long-lived platform
daemons. Adding a 48-rung confirmatory chain would corrupt the compute matching
of the studies already in flight and would not finish. The gate is correct to
refuse.

---

## 2. Phase 0 — compute readiness (measured, not assumed)

```
cpu_cores        8
load_average     ~89–103   (11–13× oversubscribed)
RAM              30 GiB total, ~18 GiB available
swap             15.7 GiB total, 0.40 GiB free  -> exhausted
GPU              absent
disk             600 GiB, 80% used, ~117 GiB free
model calls      0 (mission budget)
```

**Verdict: BLOCKED.** This is not a warning; it is the mission's own stop
condition. Expensive execution is refused, the checkpoint is preserved, and no
completed-mission report is manufactured.

Per-rung budget when unblocked: 1 rung at a time, 2 workers max, sequential
checkpoint to `LINEAGE_LEDGER.jsonl`, one worker reserved for the offline
verifier. `max_parallel_rungs = 1`.

---

## 3. Phase 1 — the true starting point

The canonical KSR numbering is an **experiment index**, not a rung count. There
is no canonical artifact that names a *validated 12th recursive-intelligence
rung*. The 12th-rung claim is preserved as **unverified**; it is not used as a
starting generation.

| Question | Answer | Source |
|---|---|---|
| Highest actually completed generation | KSR-35 sealed campaign, n=12 paired | `artifacts/ksr35/` |
| Highest independently reproducible | **none** (0 external reproductions) | `KSR35_AUDIT_SUMMARY.json` |
| Strongest validated archive | G0 = fixed operator `[16,128,1,2,"all","pairs"]`, sealed quality 0.73298 | `artifacts/ksr48/STARTING_LINEAGE_MANIFEST.json` |
| Strongest validated selection rule | SR-V1 fixed pool, margin adoption, **no diagnosis** | same |
| Recursive meta-improver | **not inherited** — loses to its own ablation (−0.0706) and to the human rule (−0.0605) | KSR-35 |
| Is G0 recursive? | **No.** It is a validated fixed operator. | manifest caveat |
| Failed / negative results retained | diagnosis-recursive arm, KSR-34 plateau, KSR-36 import failure, KSR-37 incomplete | archive + predecessor list |

This is the critical honest fact: **the strongest defensible starting point is
not evidence of recursive self-improvement.** G0 is a good fixed operator. The
recursive arm is *worse* than removing the recursion. The chain starts from a
neutral, verified base, not from a claimed 12th rung.

---

## 4. The 48-rung machinery (built, gated, not executed)

`cain/ksr48/rung.py` + `scripts/ksr48/run_rungs.py` implement the contract the
mission demands:

- **Asset A** — append-only, hash-chained archive (`root_g = sha256(root_{g-1} || record_g)`)
  with provenance, score, generation, parent, and the rule that produced each entry.
- **Asset B** — a selection rule inherited across generations (UCB over
  `n_candidates`, `margin`, `proposal_source`), snapshotted and versioned.
- **Fresh held-out worlds** per rung; a fixed measuring stick is scored but never
  used for selection.
- **Compute-matched controls**: `RESET` (no inheritance, same evaluations) and
  `RANDOM_COMMITTED` (same evaluations, pre-committed draw).
- **Rollback**: a rung that is not `VALIDATED` does not advance the registry; the
  parent archive and rule are preserved.
- **Sequential, resumable**: one rung at a time; ledger append; dry-run plan for
  all 48; readiness gate checked before every rung.

What it does **not** do:

- It does not write a new policy program. Candidates come from a
  **240-policy human-declared grammar** (bottleneck B2). This is Level 2, not
  invention of new mechanisms.
- It does not transfer across domains. All worlds share the `perm_deep`
  substrate (bottleneck B3).
- It does not evaluate itself independently. The evaluator is the same team's
  code (bottleneck B6).
- It does not make model calls. `model_calls = 0`.

---

## 5. New instrument: improver productivity and the 2×/3× hypothesis

The vision's central quantity is not "does capability rise?" but "does the
organism produce **more validated improvements per fixed compute** than its
predecessor?" That was not measurable in the existing chain analysis, which
reported final capability and slopes.

`cain/ksr48/productivity.py` now measures it:

- unit: **validated improvements per 1,000 candidate deployment rollouts**;
- `proposal_productivity` — admitted by the candidate's own rule;
- `validated_productivity` — admitted **and** the rung passed its fresh held-out
  contrast; a rung that fails contributes **zero**;
- adjacent-rung ratio with a bootstrap CI and `P(ratio ≥ 2)`, `P(ratio ≥ 3)`;
- `SUPPORTED / REJECTED / INCONCLUSIVE / NOT_ESTIMABLE` per comparison.

Current output (`artifacts/ksr48/IMPROVER_PRODUCTIVITY.json`):

```
validated_rungs: 0
doubling_supported: 0
tripling_supported: 0
status: NOT_TESTED
```

That is the correct result: with no validated rung there is no doubling or
tripling claim, and the code refuses to divide by an empty predecessor.

---

## 6. Vision → evidence, capability by capability

| Capability the vision demands | Current state | Missing instrument |
|---|---|---|
| Discover unknown weaknesses | Partial — 6 measured bottlenecks (B1–B6) | detection on worlds the system did not help design |
| Invent competing solutions | **No** — selects inside 240 declared policies | a substrate where the organism writes a new mechanism |
| Design informative experiments | Partial — prereg, SESOI, MDE in KSR-35/38 | expected-information-gain selection, measured |
| Identify causal gains | Partial — RESET/RANDOM/ablation controls | matched-compute control for the *meta* rule itself |
| Improve the selection rule | Partial — UCB over 4 rules, inherited | rule that beats its own ablation on fresh worlds |
| Preserve validated discoveries | **Yes (bounded)** — hash-chained archive | external reproduction |
| Reject misleading improvements | **Yes (bounded)** — strict-improvement admission, rollback | adversarial false-breakthrough injection |
| Transfer across domains | **No** — `perm_deep` only | a genuinely disjoint domain |
| Improve future research productivity | **Not measured before now** | productivity series over VALIDATED rungs |
| Multigenerational matched-resource gain | **No** — KSR-34 NOT_SUPPORTED; PWR-RSI-1 null | a chain longer than 6 with a significant contrast |
| Independent reproduction | **No** — 0 attestations | third-party run |

**Stage assessment**

- **Stage 1 (performs research):** partial. It runs preregistered, controlled,
  reproducible experiments on a constructed substrate.
- **Stage 2 (improves its research capability):** **not established.** The
  recursive arm loses to its own ablation.
- **Stage 3 (recursively improves the improver):** **not established.** No
  validated rung exists.

---

## 7. Why 48 rungs were not executed — and the deeper reason

The immediate reason is Phase 0: the host is 11× oversubscribed with swap
exhausted, and the gate correctly refuses. Running 48 rungs here would be both
unfinishable and scientifically invalid (the controls would not be
compute-matched to the concurrent campaigns).

The deeper reason is structural. Even with an idle 64-core host, **the current
substrate cannot answer the central question**, because its "invention" step is
a selection over six human-declared integers. A 48-rung chain over that grammar
would produce 48 numbered folders and a within-family curve — exactly the
outcome the vision rejects.

The binding constraints, in order:

1. **B2 — expressiveness.** No mechanism writes a new policy program. Until the
   organism can synthesize and validate a *new* mechanism, "improve the
   improver" is a choice among four rules.
2. **B3 — single domain.** All worlds share one substrate. Cross-domain transfer
   cannot be claimed.
3. **B6 — independence.** Zero external reproductions; every seal is self-issued.
   An evaluator written by the same team is *frozen*, not *independent*.
4. **B4 — power.** 80% of the line's matched contrasts could not detect a
   5-point effect. Any 48-rung claim needs a pre-declared MDE and enough worlds
   per rung.

---

## 8. What would change the verdict (falsifiable next steps)

In priority order, each with a kill criterion:

1. **Replace the declared grammar with a program-writing improver** under an AST
   allowlist and a sandbox. *Kill:* if synthesized mechanisms do not beat the
   best fixed operator on fresh worlds at matched compute, the expressiveness
   hypothesis is false.
2. **Add one genuinely disjoint domain** and make cross-domain transfer a
   preregistered endpoint. *Kill:* if gains do not transfer, the archive is
   domain-specific.
3. **Run the 48-rung chain sequentially on an idle host** with the productivity
   instrument as the primary endpoint, one rung per checkpoint. *Kill:* if the
   doubling CI excludes 2 for k consecutive rungs, report NO COMPOUNDING.
4. **Obtain one external attestation** on any single bundle. Until then, every
   result is `EXTERNAL_REPRODUCTION = 0`.

None of these is claimed to work. They are the experiments that would make the
vision testable rather than rhetorical.

---

## 9. Reproduction

```bash
# Phase 0 — live readiness (no execution)
python3 scripts/ksr48/compute_readiness.py

# 48-rung plan, no execution
python3 scripts/ksr48/run_rungs.py --dry-run

# Execution is refused while BLOCKED (exits 3, names the blocker)
python3 scripts/ksr48/run_rungs.py --execute --confirm --rungs 1

# Productivity / 2x-3x analysis over whatever the ledger contains
python3 scripts/ksr48/analyse_productivity.py

# Tests
python3 -m pytest tests/test_ksr48_lineage.py tests/test_ksr48_productivity.py -q
```

---

## 10. Honest statement

The mission did not produce 48 validated rungs. It produced:

- a measured **BLOCKED** readiness verdict and a gate that enforces it;
- a reconciled starting lineage that **refuses** the unverified 12th-rung claim
  and starts from a validated *fixed operator*, explicitly not RSI;
- the sequential, resumable, rollback-capable 48-rung machinery;
- a new, strict instrument for the doubling/tripling hypothesis that returns
  `NOT_TESTED` rather than a fabricated ratio;
- preserved negative results (KSR-34, KSR-35, PWR-RSI-1, KSR-36 failure).

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**
