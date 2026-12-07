# KSR-83 — certified invention and the measured limits of recursive meta-improvement

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**

**Overall: PARTIAL** · **Breakthrough: NOT ESTABLISHED** · **External novelty: PENDING** · **Independent reproduction: PENDING**

Mission date 2026-12-06. Preregistration frozen before the confirmatory run
(`KSR83_PREREGISTRATION.json`, sha256 `b2ccb0947786b2fb44d052fb7cc66f92612ae9ec0e67cc2d903e4a48981775e6`).

## 1. What was tested

Substrate: finite algebras whose frozen clone is enumerated exactly, so "outside the frozen vocabulary" is a
membership test and not a judgement. Hidden operators generate tasks `f = h(u, v)`; targets and admitted tables
are both certified outside `Cl_2(B)` by enumeration. 16 fresh seeds × 10 arms × 6 generations,
plus S3 far transfer and 2 near-transfer domains with an empty object library.

## 2. Primary contrasts (paired by seed, Holm over 7)

| contrast | FULL | control | diff | 95% CI | p / Holm |
|---|---|---|---|---|---|
| H1b_capability_vs_no_inheritance | 0.441 | 0.043 | +0.398 | [+0.316, +0.481] | p=3.23e-08 / holm=1.94e-07 |
| H2a_failure_directed_vs_no_diagnosis | 0.441 | 0.007 | +0.435 | [+0.361, +0.509] | p=2.53e-09 / holm=1.77e-08 |
| H2b_failure_directed_vs_shuffled_memory | 0.441 | 0.426 | +0.016 | [-0.073, +0.104] | p=7.12e-01 / holm=1.00e+00 |
| H5_not_compute_vs_2x | 0.441 | 0.530 | -0.089 | [-0.191, +0.014] | p=8.64e-02 / holm=3.45e-01 |
| H6_far_transfer_vs_frozen | 0.544 | 0.591 | -0.047 | [-0.144, +0.050] | p=3.19e-01 / holm=9.57e-01 |
| H7b_compounding_vs_reset | -0.225 | -0.245 | +0.020 | [-0.072, +0.111] | p=6.57e-01 / holm=1.00e+00 |

H1a: certified out-of-closure primitive admitted in **16/16** seeds
(threshold 90%) → **PASS**.
H7a (within-arm late − early): **-0.225**
(95% CI [-0.284, -0.166]).

Secondary, ungated (computed for transparency, not in the Holm family): H3 meta vs frozen best
-0.021 (p=0.63); H4 vs reset
+0.051 (p=0.29).
H8: cost per admitted primitive ratio **1.143** (rule ≤ 0.8) → **FAIL**.

## 3. The meta-improvement result is a measured null, not a missing experiment

Two independent procedure spaces were calibrated before freeze:

| space | size | LOSO policy − best fixed | hindsight ceiling − best fixed |
|---|---|---|---|
| completion × pooling (KSR-82) | 8 | −0.0031 | +0.027 |
| completion × probe allocation (KSR-83) | 16 | +0.0069 | +0.0173 |

Threshold for a licensed confirmatory meta test: +0.10. Both fail. Per the frozen design, H3 and H4 were
**preregistered as BLOCKED** and are reported only as secondary. With no headroom, a FULL-vs-FROZEN difference
has no pre-specified direction that could be attributed to meta-learning; the observed secondary contrast
-0.021 (p=0.63) is consistent
with that null and is not evidence for or against second-order improvement.

Root cause, measured: on Z5 the probe reward is 0.062 for **all 16** procedures; on GF2 it spans 0.260–0.469,
but GF2's observable signature `[False,False,False]` is shared with Z5 and LAT5. The policy's state does not
identify the mechanism, so no signature-conditioned policy can beat a global default.

## 4. Verdicts (separate, no overall score)

| # | objective | verdict |
|---|---|---|
| 1 | autonomous primitive invention | **PASS** |
| 2 | new object level capability | **PASS** |
| 3 | failure directed invention | **PARTIAL** |
| 4 | research efficiency improvement | **FAIL** |
| 5 | second order meta improvement | **FAIL** |
| 6 | knowledge inheritance | **PASS** |
| 7 | cross domain transfer | **FAIL** |
| 8 | generational compounding | **FAIL** |
| 9 | anti plateau effectiveness | **PARTIAL** |
| 10 | reliability | **PASS** |
| 11 | independent novelty validation | **PENDING** |
| 12 | independent reproduction | **PENDING** |

## 5. Cost

API **$0.00 / $5.00**, 0 calls. Compute units 2.248e+11 over
1.46 CPU-hours across 160 lineages. Failed attempts included.

## 6. Honest limitations

- **Invention scope.** The hidden-operator families are parametric (quadratic forms, threshold reversal, twisted
  products) and the completion classes match them. "Novel" here means exactly outside the frozen 2-ary clone —
  not outside the closure of the generator's family. A system that can only re-express a known family has not
  demonstrated open-ended invention.
- **No external validation.** Novelty is internal and exact; no blinded judge scored it.
- **Meta axis.** Two nulls on two spaces; this does not prove meta-improvement is impossible, only that this
  substrate cannot demonstrate it.
- **Load.** The host was under heavy external load; runtime and cost are inflated relative to a quiet machine.
