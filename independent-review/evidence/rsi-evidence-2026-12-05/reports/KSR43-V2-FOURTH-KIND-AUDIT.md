# KSR-43 v2 — fourth kind (ensemble): what it establishes

**Status: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**

## Result

The fourth kind and the ensemble operator add a **real capability**:

| Fixed level | Final-suite mean |
|---|---:|
| L0 static | 0.305 |
| L1 probe(breadth/depth) | 0.443 |
| L2 + two-stage | 0.522 |
| L3 + restart | 0.640 |
| **L4 + ensemble** | **0.736** |

Every fixed step is decision-grade on the same final suite:

| Step | Effect | 95% CI | MDE80 |
|---|---:|---|---:|
| L1 − L0 | +0.138 | [0.105, 0.171] | 0.047 |
| L2 − L1 | +0.079 | [0.065, 0.093] | 0.020 |
| L3 − L2 | +0.119 | [0.093, 0.144] | 0.036 |
| **L4 − L3 (ensemble)** | **+0.096** | **[0.075, 0.117]** | **0.030** |

## But it is not compounding beyond a fixed composition

The chain climbs L0→L1→L2→L3→L4 (all admitted) and then ties a **fixed L4
deployed at generation 0**:

**CHAIN(final) − FIXED_L4 = +0.0014**, 95% CI **[−0.0129, +0.0157]**,
MDE80 **0.0204**, p = 0.847 → **INFORMATIVE_NULL**.

## A labeling correction

The relayed “G4 vs G3 = +0.045, diluted by false positives” is a **no-op
generation**. The observed levels are:

```
gen 0 -> level 1 (admitted)
gen 1 -> level 2 (admitted)
gen 2 -> level 3 (admitted)
gen 3 -> level 4 (admitted)   <- ensemble acquired here
gen 4 -> level 4 (no change)  <- G4_vs_G3 is this row
```

The ensemble gain is the **L3→L4** step (+0.096), which the v2 report labels
“G3 vs G2”. The flat “G4 vs G3” is the absence of a fifth mechanism, not a
measurement-noise failure.

## The structural reason

In a finite, stationary, declared mechanism space, the best fixed composition is
the ceiling. An adaptive chain can reach it, but cannot exceed it without paying
exploration cost. Adding a fifth and sixth declared operator raises the ceiling
to L5/L6; the chain will again tie a fixed L5/L6. That is capability expansion,
which is real and useful, but it is not recursive self-improvement.

## The two frontiers that could actually compound

1. **Open-ended generative space.** The chain synthesizes new operators/programs
   rather than selecting declared ones, and is compared to the best fixed program
   at equal synthesis depth. Compounding requires finding better programs than
   any fixed-depth baseline can express.
2. **Non-stationary world with measured adaptation.** No fixed composition stays
   optimal; the chain's performance after each shift improves across shifts
   (learning to adapt), while fixed and reset controls do not.

Until one of those is demonstrated against the correct strongest-fixed control,
the compounding claim stays unestablished. The KSR-43 artifacts are preserved;
this audit does not modify them.

**External reproduction: NONE.**
