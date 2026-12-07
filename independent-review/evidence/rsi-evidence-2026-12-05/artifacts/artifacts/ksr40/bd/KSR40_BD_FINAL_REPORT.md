# KSR-40 (this session) — complementary substrate and the compounding verdict

**Status: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**

## Verdict

**SUBSTRATE UNLOCKED · COMPOUNDING NOT ESTABLISHED.**

The KSR-39 ceiling is broken. The new two-family substrate has
complementarity **0.338542**
(95% CI [0.171875, 0.34375], gate 0.15), and a development-only selector captures
**1.0** of it.

But recursion adds nothing over the strongest fixed portfolio:

| Comparison | Effect | 95% CI | MDE80 | Status |
|---|---:|---|---:|---|
| CHAIN − BEST_FIXED_PORTFOLIO | -0.013671875 | [-0.04281278675569749, 0.01546903675569749] | 0.040984104748597136 | INFORMATIVE_NULL |
| CHAIN − RESET | 0.173828125 | [0.055147689344697756, 0.29250856065530223] | 0.1669134942407923 | UNDERPOWERED |

## Gates

| Gate | Status | Basis |
|---|---|---|
| G0 substrate | PASS | two families, shared cap |
| G1 complementarity | PASS | 0.338542, CI lower 0.171875 >= 0.15 |
| G2 shared budget | PASS | max spent 96 / 96 |
| G3 inheritance | UNDERPOWERED | MDE 0.1669134942407923 > 0.05 |
| G4 recursive improvement | FAIL | accuracy did not improve |
| G5 beats best fixed portfolio | FAIL | INFORMATIVE_NULL |
| G6 generalization | BLOCKED | not run |
| G7 independent reproduction | BLOCKED | 0 external |

## Why

The gate proves a context-dependent choice exists. A fixed portfolio already
makes that choice perfectly because the family signal is strong. Recursion can
only add value when the evidence needed to choose is scarce or shifting, so the
null is the correct result on this substrate.

## Next falsifiable step

Make selection evidence scarce and the mechanism space generative (probe budget,
shrinkage, allocation rule as inherited objects), and test whether a descendant
mechanism beats its ancestor on fresh missions with MDE <= 0.05.

**External reproduction: NONE.**
