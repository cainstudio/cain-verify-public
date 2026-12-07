# KSR-47b — meta-learned hyperparameters: path 2 closes

**Status: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**

## Result

The last path-2 test: learn the transition estimator's forgetting rate across
epochs, against the best fixed rate and a fixed ensemble.

| Mechanism | Accuracy |
|---|---:|
| ORACLE | 1.000 |
| RESET (no inherited counts) | 0.9632 |
| ENSEMBLE (fixed cumulative meta-rule) | 0.9626 |
| CHAIN (recency meta-rule, inherited) | 0.9625 |
| FIXED (best γ = 0.99) | 0.9620 |

| Contrast | Effect | 95% CI | MDE80 | Status |
|---|---:|---|---:|---|
| CHAIN − FIXED | +0.0005 | [−0.0012, +0.0023] | 0.0025 | INFORMATIVE_NULL |
| CHAIN − ENSEMBLE | −0.0001 | [−0.0007, +0.0004] | 0.0008 | INFORMATIVE_NULL |
| ENSEMBLE − FIXED | +0.0007 | [−0.0011, +0.0024] | 0.0026 | INFORMATIVE_NULL |

All non-oracle arms are at 0.962–0.963. Meta-learning adds nothing; even RESET is
indistinguishable.

## Verdict

**Path 2 is closed.** Non-stationary adaptation, as constructed here, does not
compound beyond the strongest fixed stateful mechanism. Inheritance and
meta-learning of the estimator's hyperparameters are not separable from a fixed
estimator with the best hyperparameters.

## The structural lesson (measured three times now)

| Construct | Strongest fixed member | Chain |
|---|---|---|
| Stationary per-mission rules | fixed composition ties (KSR-43/44) | no gain |
| Deterministic schedule | fixed phase table ties (KSR-46) | no gain |
| Drifting HMM | fixed mixture wins (KSR-47) | loses |
| Drifting HMM + meta-hyper | fixed γ ties (this run) | no gain |

A fixed control can instantiate any member of a closed mechanism class. Adaptation
and meta-learning inside the class cannot exceed it.

## What remains

1. **Open-ended generation** — synthesize new operators/programs; compare with the
   best fixed program at equal synthesis depth. This is the only path that leaves
   the class by construction.
2. **Sample-efficiency at matched compute** — the chain must identify the active
   mechanism from fewer observations than any fixed learner with the same budget.

Anything else reproduces the tie, by construction. The KSR-47 artifacts are
preserved.

**External reproduction: NONE.**
