# KSR-50 — the needle and the learned prior

**Status: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**

## Result

Target: a conjunction of 4 hidden literals over 40 Boolean features. Programs are
depth-4 decision trees. Both arms get exactly 3000 tree evaluations.

| Arm | Balanced accuracy |
|---|---:|
| UNIFORM (random trees over all features) | 0.774 |
| **MI_PRIOR (top features by mutual information)** | **0.964** |

Contrast **+0.1905**, 95% CI **[0.159, 0.222]**, MDE80 **0.0449**, n=20
→ **CONFIRMED**.

The prior recovers **3.95 / 4** hidden literals. Uniform search does not.

Raw accuracy was misleading (0.94 for "always 0" because the positive rate is
1/16); balanced accuracy is the correct metric here.

## What this establishes

Condition #1, first half: **a learned prior finds a needle that uniform search at
equal depth and budget cannot.** That is a genuine, decision-grade search result.

## The boundary

`MI_PRIOR` is a **fixed prior** computed from the development data. A fixed MI
prior using the same data ties it. So this demonstrates the value of *learning a
prior from data*, not compounding beyond the strongest fixed prior.

## The next falsifiable test

Meta-learn the feature prior across a sequence of fresh needle tasks and compare
it to a **fixed MI prior with the best fixed k/threshold** selected on training
tasks:

- Gate: meta-prior − fixed-prior ≥ 0.05 on fresh tasks, MDE ≤ 0.05.
- If it passes, the chain has improved the *improver* (the prior), not just used
  it.
- If it ties, the fixed prior is the ceiling and the programme moves to a
  different primitive class.

Artifacts: `scripts/ksr50/needle_prior.py`, `artifacts/ksr50/BD_NEEDLE_AUDIT.json`.

**External reproduction: NONE.**
