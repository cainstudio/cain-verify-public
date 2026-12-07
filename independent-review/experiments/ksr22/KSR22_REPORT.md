# KSR-22 — does the improvement procedure itself improve?

Generated: 2026-12-07T12:19:17Z  
Status: **AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**

## Result in one sentence

**Inheritance works, but evolving the meta-selector does not improve future first-order improvements, failure memory did not help, and the generational curve is negative.** This is a negative KSR-22 result and it is published as such.

## What was run

- Independent reimplementation of the KSR-21 permutation-closure concept; Z/64, 8 primitives, depth-2 mechanisms, 72 candidates.
- 13 preregistered arms × 30 seeds × 10 generations, matched candidate budget.
- Held-out family 4 never used for development or selection.
- 0 model calls, $0 API spend, single host.

## The ten demanded outcomes

| # | Outcome | Verdict | Evidence |
|---|---|---|---|
| 1 | Reproduce KSR-21 from source and raw data | **PARTIAL** | Rows reproduce +0.1033 exactly: recomputed 0.103299. Engine source is withheld, so the engine was not re-run. |
| 2 | Identify why the previous meta-selector failed | **DIAGNOSED** | KSR-21 charged-selector harm reproduced (-0.01128). KSR-22 FULL 0.8250 < FROZEN_META 0.8367; the best arm removes causal diagnosis (0.8500). Selection signal does not transfer. |
| 3 | Invent a genuinely better meta-selector | **NOT SUPPORTED** | Cross-family selector +0.0367 (p=0.324); uncertainty-aware +0.0033 (p=0.922). Exploratory, not confirmatory. |
| 4 | Failure memory causally improves future discovery | **NOT SUPPORTED** | FULL − NO_FAILURE_MEMORY = -0.0117, Holm p=1.000. Removing diagnosis was *better* (0.8500). |
| 5 | Second-order improver improves the first-order improver | **NOT ESTABLISHED** | FULL − FROZEN_META_SELECTOR = -0.0117, Holm p=1.000. |
| 6 | Prove inheritance across ≥10 generations | **SUPPORTED** | NO_INHERITANCE − RESET = +0.2167, 95% CI [0.135, 0.298], Holm p=4.52e-05. |
| 7 | Improve on a completely unseen family | **NOT SUPPORTED** | FULL − RANDOM = +0.1583, Holm p=0.059; FULL − FROZEN_KSR21 = +0.0967, Holm p=0.112. Direction positive, power insufficient. |
| 8 | Beat human-designed and compute-matched controls | **PARTIAL / UNDERPOWERED** | FULL 0.8250 vs HUMAN 0.7583 vs COMPUTE 0.7167; H3 +0.1083, Holm p=0.072. Not confirmed. |
| 9 | Genuine generational compounding | **CONTRADICTED** | Late−early = -0.1361, 95% CI [-0.182, -0.09], Holm p=9.2e-06; FULL slope -0.0085. |
| 10 | Independently reproducible evidence on all surfaces | **DELIVERED (vendor-side)** | Manifest, Merkle root, Ed25519 signature, offline verifier, 30-seed raw runs, public review repo. Independent replication remains 0. |

## Arm summary (held-out family 4)

| Arm | Held-out | SD | Slope |
|---|---|---|---|
| NO_CAUSAL_DIAGNOSIS | 0.8500 | 0.0525 | -0.0139 |
| NO_FAILURE_MEMORY | 0.8367 | 0.0754 | -0.0090 |
| SHUFFLED_FAILURE_MEMORY | 0.8367 | 0.0742 | -0.0138 |
| FROZEN_META_SELECTOR | 0.8367 | 0.1829 | +0.0009 |
| FULL_RECURSIVE_META_IMPROVER | 0.8250 | 0.1337 | -0.0085 |
| RANDOM_META_SELECTOR | 0.8050 | 0.1556 | -0.0063 |
| HUMAN_DESIGNED_IMPROVER | 0.7583 | 0.1018 | -0.0146 |
| FROZEN_KSR21 | 0.7283 | 0.2120 | -0.0099 |
| NO_INHERITANCE | 0.7217 | 0.1690 | -0.0088 |
| COMPUTE_MATCHED_NONRECURSIVE | 0.7167 | 0.1868 | -0.0032 |
| NO_AUTONOMOUS_INVENTION | 0.7133 | 0.1586 | -0.0026 |
| RANDOM_IMPROVER | 0.6667 | 0.2530 | -0.0073 |
| RESET_EVERY_GENERATION | 0.5050 | 0.1373 | -0.0301 |

## Why the selector failed

The selector optimises a development-family score. The held-out family is different, and the diagnosis feature is rewarded for explaining failures that do not recur. The result is a selector that spends compute and admits more mechanisms without improving future improvement. This is the same failure mode KSR-21 reported as a harmful charged selector, now reproduced in an independent implementation.

## What is *not* claimed

- No Level E, AGI, established RSI, or independent reproduction.
- No second-order improvement.
- No compounding.
- No claim that KSR-21's engine was re-run.

## Reproduction

```bash
python3 experiments/ksr22/recheck_ksr21.py
python3 experiments/ksr22/ksr22.py
python3 experiments/ksr22/exploratory_selector.py
python3 -I experiments/ksr22/verify_ksr22_offline.py experiments/ksr22
```
