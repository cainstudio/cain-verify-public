# KSR-46 — fixed-stateful control audit

**Status: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**

## What KSR-46 shows

KSR-46's target sequence is a **deterministic period-6 cycle** repeated four
times. The chain learns the cycle and drives regret from ~3.01 to ~0.007. RESET
(re-learns each block) stays at ~3.0. That is a real within-class adaptation
result.

## The missing control

KSR-46's `FIXED` arm is a **constant operator** (regret ~6.0). That is not the
strongest fixed stateful mechanism. A fixed **phase-indexed lookup table** —
observe one cycle, then replay it by block phase — learns nothing meta and is a
fixed mechanism.

On the same targets and seeds:

| Block | CHAIN regret | Fixed-cycle regret |
|---|---:|---:|
| 0–5 | ~3.0 | ~3.0 |
| 6 | 2.984 | **−0.016** |
| 7–23 | ~0 | ~0 |

Last-cycle contrast (n=36): **CHAIN − FIXED_CYCLE = 0.0000**, identical
(CI [0, 0], MDE 0). The fixed-cycle accuracy is 1 from block 6 onward.

## Verdict

**FIXED STATEFUL MATCHES THE CHAIN.** KSR-46 measures online memorisation of a
deterministic schedule, not compounding beyond a fixed stateful mechanism. The
reported CHAIN vs FIXED contrast is also not decision-grade by the authors' own
MDE rule (MDE 1.31).

## What this does not take away

- The chain genuinely learns the recurrence; RESET genuinely fails to.
- The metric (regret per block) is the right kind of metric.
- The world is correctly non-stationary; the fixed *constant* policy is
  correctly suboptimal.

The issue is only the choice of strongest fixed comparator.

## The next falsifiable step

Replace the deterministic cycle with a **hidden Markov regime** whose transition
matrix is unknown:

- strongest fixed control = a fixed HMM with the best fixed transition matrix
  (or the true one);
- chain = learns transitions online and inherits them;
- the chain can only win if the transition matrix **changes** across epochs, or
  if it identifies the active transitions from fewer observations at matched
  compute.

A fixed HMM with the true matrix ties an optimal learner, by construction. That
is why the stochastic version must include transition drift, not just noise.

**External reproduction: NONE.**
