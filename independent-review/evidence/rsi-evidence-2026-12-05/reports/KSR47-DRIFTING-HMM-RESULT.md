# KSR-47 — drifting-transition HMM: the result

**Status: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**

## Design

Four hidden regimes; persistence `p_e` redrawn each epoch from Uniform(0.50, 0.99);
40 missions/epoch; 16 epochs; 12 salts; observation noise σ=0.9 so the regime is
**partially** observable and the transition model actually matters.

The first run at σ=0.35 was degenerate: the regime was almost perfectly observable,
so every arm scored ~0.95 and the transition model was never exercised. The σ=0.9
run is the valid test.

## Result

| Mechanism | Accuracy |
|---|---:|
| ORACLE | 1.000 |
| **FIXED_MIX** (fixed Bayesian mixture over p) | **0.634** |
| RESET (online estimate, reset each epoch) | 0.562 |
| FIXED_SINGLE (p = 0.80) | 0.559 |
| CHAIN (online Beta + forgetting, inherited) | **0.460** |

| Contrast | Effect | 95% CI | MDE80 | Status |
|---|---:|---|---:|---|
| CHAIN − FIXED_MIX | −0.173 | [−0.200, −0.147] | 0.038 | **NEGATIVE** |
| CHAIN − RESET | −0.102 | [−0.126, −0.077] | 0.035 | **NEGATIVE** |
| CHAIN − FIXED_SINGLE | −0.099 | [−0.124, −0.073] | 0.037 | **NEGATIVE** |
| FIXED_MIX − FIXED_SINGLE | +0.075 | [0.056, 0.094] | 0.027 | CONFIRMED |

No adaptation-speed improvement appears across epochs for either CHAIN or FIXED_MIX.

## Verdict

**Negative. The strongest fixed stateful mechanism wins, and the chain is the
worst non-oracle arm.** Inheritance/forgetting actively hurt: the estimator is
driven by argmax-inferred regimes, which are noisy under partial observability,
while the fixed mixture uses the marginal predictive likelihood and averages over
`p` instead of committing to a noisy point estimate.

This rules out naive online transition estimation as a compounding mechanism.

## What would change it

1. **Meta-learn the estimator's hyperparameters** (forgetting, prior) across
   epochs, against a fixed-hyperparameter estimator on fresh epochs. This is the
   only path where the chain can improve the *improver* rather than just run it.
2. **Proper filtering** — particle filter or Baum-Welch with marginalisation,
   not argmax regime inference.
3. **Drift outside the fixed support** — a wide/unbounded `p` range, with the
   chain covering it and no fixed grid.
4. Path 1 (open-ended generation) or path 3 (sample efficiency at matched compute).

The KSR-47 artifacts are preserved. This report does not modify them.

**External reproduction: NONE.**
