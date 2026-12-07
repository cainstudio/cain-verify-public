<!-- Root-level copy for the Phase 9 deliverable index. Canonical copy: docs/INDEPENDENT_REPRODUCTION_GUIDE.md -->

# Independent Reproduction Guide

**Status line:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED

This guide separates three activities that are often conflated:

| Activity | What it means | Possible here? |
|---|---|---|
| **Record-level verification** | Recompute the published statistics from published rows and check hashes. | **Yes**, fully offline. |
| **Partial reproduction** | Re-run part of the analysis or a reference scorer on published tasks. | **Yes** for the analysis; **no** for the withheld engine. |
| **Independent replication** | An unaffiliated party runs the experiment with an independent generator, scorer and analysis under a protocol fixed in advance. | **Not yet done.** The package provides the protocol. |

Never describe record-level verification as complete reproduction.

---

## 1. Environment

- Python 3.10 or newer. The package uses only the standard library.
- No network access is required for the checks.
- No API key, no model weights, no CAIN package, no private key.
- Disk: about 10 MB for the repository, about 50 MB of temporary space during
  the verifier runs.
- Time: `setup.sh` under 2 minutes on a normal laptop (the calibration fixture
  is the slowest part; see §6 if you want to skip it).

Create an isolated environment if you like:

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -V
```

There is no `requirements.txt` because there are no third-party dependencies.
If you add any, pin exact versions and record them.

---

## 2. One command

```bash
git clone https://github.com/cainstudio/cain-42-independent-review.git
cd cain-42-independent-review
./setup.sh
```

Expected high-level output:

```
KSR-83  records: 22/22 checks
KSR-92  records: 15/15 checks
independent re-analysis: all published contrasts reproduce
Phase 3 factorial: 9/10 cells present or approximate; SINGLE-GENERATION missing
tamper suite: 4/4 partial tampering rejected; self-consistent forgery accepted (documented)
calibration: type-I near nominal; optional stopping inflates FPR
```

The exact JSON is written to:

- `verification/VERIFICATION_REPORT.json`
- `analysis/REANALYSIS_RESULTS.json`
- `analysis/PHASE3_FACTORIAL_GAP.json`
- `adversarial/TAMPER_TEST_RESULTS.json`
- `benchmarks/evaluator_calibration/RESULTS.json`

If any hash or statistic fails, `setup.sh` exits non-zero.

---

## 3. Record-level reproduction, step by step

### 3.1 KSR-83

```bash
python3 -I evidence/ksr83/verify_ksr83_offline.py evidence/ksr83
```

Expected: `22/22 checks passed`.

What it checks: manifest hashes, no unlisted files, Merkle root, preregistration
hash, raw coverage of every arm × seed, every generation present, arm set, every
primary contrast recomputed from raw, Holm, the pass rule, H1a invention count,
the meta gate, the verdict logic, cost totals, zero API spend, and the status
line.

What it does not check: the engine, the task generator, external novelty, or
whether a self-consistent record is true.

### 3.2 KSR-92

```bash
python3 -I evidence/ksr92/verify_ksr92_offline.py evidence/ksr92
```

Expected: `15/15 checks passed`.

What it adds: recomputation of all 260 lineages, per-seed metrics, every paired
t-test with Holm, decision classes, reliability, operator orbits under four
symmetry groups, and the verdict logic.

### 3.3 Independent re-analysis (not the vendor verifier)

```bash
python3 analysis/reanalyse_ksr.py
```

This uses `tools/stats.py`, written for this package, not the vendor verifier.
It recomputes:

- every KSR-83 contrast from `arms[arm].raw[metric]`;
- every KSR-92 contrast from the 260 published lineages;
- t, p, 95% t interval, bootstrap interval, exact sign-flip p where n ≤ 16;
- Holm correction and decision class;
- generation slopes.

Expected: all means and p-values match within `2e-6` (KSR-92 numbers are rounded
to six decimals), and all KSR-92 decision classes match.

If you disagree with a method choice (e.g. t interval vs bootstrap), replace it
in `tools/stats.py` and re-run. Report the disagreement. The package does not
hide the fact that KSR-92 H8's t interval includes zero while a percentile
bootstrap interval slightly excludes zero; the preregistered method is the t
test, so the claim stays "not demonstrated".

---

## 4. What can be re-executed

| Component | Re-executable? | How |
|---|---|---|
| KSR-83 record statistics | Yes | `analysis/reanalyse_ksr.py` |
| KSR-92 record statistics | Yes | `analysis/reanalyse_ksr.py` |
| KSR-83 task generator / engine | **No** | Withheld; hashes only |
| KSR-92 task generator / engine | **No** | Withheld; hashes only |
| E354 engine | **No** here | Upstream source; verifier 18/18 upstream |
| Vendor record verifiers | Yes | `python3 -I ...` |
| Phase 3 factorial analysis | Yes | `analysis/phase3_factorial.py` |
| Statistical calibration | Yes | `benchmarks/evaluator_calibration/simulate.py` |
| Tamper tests | Yes | `adversarial/tamper_suite.py` |
| Live hosted platform | **No** | Out of scope; no credentials |

---

## 5. If model weights or proprietary components cannot be distributed

CAIN-42's experiments in this package are **not** neural-weight experiments. They
are deterministic constructed-substrate experiments with zero model calls and
zero API spend. The proprietary component is the engine source, not weights.

For records that do use external models (not the core RSI records here), the
required protocol is:

1. Publish the exact model identifier and version, or a frozen endpoint
   identifier and the date.
2. Publish every prompt and every response, or a hash-addressed transcript.
3. Publish the sampling parameters and seeds where the provider supports them.
4. State which parts cannot be reproduced without the provider.
5. If weights are unavailable, run the protocol with at least two different
   models and report both. A result that depends on one undisclosed model is not
   independently reproducible.

Do not describe a run that used an unavailable model as "reproducible". Mark it
`PARTIAL — PROVIDER-DEPENDENT`.

---

## 6. Calibration fixture

```bash
python3 benchmarks/evaluator_calibration/simulate.py
```

This is a known-ground-truth simulation, not a CAIN experiment. It checks:

- single-test type-I error near 0.05;
- family-wise error inflation without correction, and control with Holm;
- optional-stopping inflation (peeking and stopping at p < .05);
- approximate power for a paired design with delta 0.5 and unit SD.

If your machine is slow, reduce `trials` in the script; the seed is fixed so the
result is deterministic. Record the reduced trial count in your report.

---

## 7. Creating a genuine independent replication

Use `docs/PHASE3_PREREGISTRATION_TEMPLATE.json`. The minimum viable protocol:

1. **Choose a claim.** Start with C-03 (inheritance) or C-08 (reuse vs
   memorisation). These are the strongest and the most falsifiable.
2. **Write a generator.** It must not be CAIN's generator. Freeze it and its
   seeds. Publish a commitment hash to a public timestamp before running.
3. **Write a scorer.** It must not import CAIN code. Include known-answer tests
   for the scorer.
4. **Define the arms.** At least FROZEN, RESET, ADAPTIVE, INHERITANCE,
   NO-INHERITANCE, COMPUTE-MATCHED, and the meta arm if testing meta.
5. **Match budgets.** Count candidate evaluations, solver calls, wall time and
   model calls. Publish the ledger.
6. **Fix the primary outcome, SESOI, alpha, correction, stopping rule and
   exclusions.** Publish before the run.
7. **Run all seeds. Do not drop failures.**
8. **Analyse with a script you wrote.** Publish the raw rows.
9. **Report the result, positive or negative.** A failed replication is a
   scientific result; it is not a personal attack.

A credible replication report states:

- which claim was tested;
- what was held out and how the hold-out was committed;
- how the scorer was kept independent;
- how compute was matched;
- what the result was, with CI and effect size;
- what could not be reproduced;
- what would change the reviewer's mind.

---

## 8. Reproducibility failure modes to watch for

1. **Same-team "independent" verifier.** A second script written by the same team
   is a useful cross-check, not an independent evaluator.
2. **Self-consistent forgery.** A party that controls the whole record can make
   hashes and statistics agree. External anchoring is required.
3. **Nominal hold-out.** If the generator and the system were developed together,
   the hold-out may be contaminated even if the split is real.
4. **Compute mismatch.** Twice the attempts can beat a smarter procedure. KSR-83's
   COMPUTE_2X arm is a live example.
5. **Metric drift.** A metric changed after a pilot is a design degree of
   freedom. It must be disclosed (it is in KSR-83/92) and re-frozen for a
   replication.
6. **Selection on the outcome.** Publishing only the arms that won is fatal.
   This package preserves the nulls; check that your own replication does too.
7. **Pseudo-replication.** Treating generations or repeated measurements as
   independent samples inflates n. Aggregate by seed or by independent task.
8. **Bootstrap vs t interval disagreement.** Report both and predefine which is
   primary. Do not choose the one that excludes zero after seeing the data.

---

## 9. Expected output schema

Every analysis output in this package is JSON with:

```json
{
  "schema": "cain42.independent_review.<name>.v1",
  "status_line": "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED",
  "generated_utc": "...",
  "method": "...",
  "result": {},
  "limitations": "..."
}
```

If you write your own analysis, keep the same fields so results can be compared
without prose.

---

## 10. Reporting a reproduction

Use `templates/REVIEW_REPORT.md`. Include:

- the exact commit of this package;
- the exact command and its output;
- any deviation from this guide;
- whether the result is `RECORD_LEVEL_REPRODUCED`,
  `PARTIAL_REPRODUCTION`, `INDEPENDENT_REPLICATION`, or
  `FAILED_TO_REPRODUCE`;
- a statement of what was **not** reproduced.

Publish it in a repository you control. Do not ask CAIN to host your report as a
condition of review.
