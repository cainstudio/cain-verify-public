# KSR-49 — the equal-depth control

**Status: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**

## The one design with the correct control

`scripts/ksr49/gp_synthesis.py` compares a population+crossover synthesis chain
against **uniform random search at the same tree depth and the same total number
of evaluations**. That is the right control for path 1/3.

| Arm | Held-out score |
|---|---:|
| CHAIN (population, crossover, feature prior) | 0.5117 |
| FIXED (uniform random, same depth, same budget) | 0.5109 |

Contrast: **+0.0008**, 95% CI **[−0.0235, +0.0251]**, MDE80 **0.0335**, p = 0.94
→ **INCONCLUSIVE (null)**.

The learned prior, crossover, and population add nothing over uniform search at
matched depth and evaluations.

## The generative-lineage result has a depth mismatch

The headline "CHAIN 1.0 vs FIXED_DEPTH_2 0.125" compares a chain that composes to
**depth 6** against a fixed synthesizer limited to **depth 2**. That is not
equal-depth. The equal-depth control above is the correct comparison, and it is a
null. The random-target falsifier is well designed — the advantage does disappear
on shuffled targets — but it does not repair the depth mismatch.

## Verdict

**Path 1 and path 3 are not established at equal depth and budget.** The
synthesis layer generates deeper compositions, which is real, but a fixed
synthesizer at the same depth has the same reach. G8 (new primitive invention) is
already PARTIAL: the operators are compositions of five declared primitives.

## Where the whole programme now stands

| Path | Strongest fixed control | Result |
|---|---|---|
| 1. Open-ended generation | equal-depth, equal-budget uniform search | null (this run) |
| 2. Non-stationary adaptation | fixed stateful mixture / fixed γ | null; fixed mixture wins |
| 3. Sample efficiency | equal-evaluation uniform search | null (this run) |

All three proposed escapes have now been tested against the best fixed member of
their own class, and none has produced a decision-grade gain in this lineage.

## What would actually change the verdict

1. A DSL where uniform search at equal depth and equal budget **provably cannot**
   find the target, while a learned prior does.
2. A synthesized **primitive outside the declared set**, with a control that
   cannot express it.
3. A measured sample-efficiency gain with MDE ≤ SESOI.
4. External reproduction (still 0).

KSR-49's artefacts are preserved; this audit does not modify them.

**External reproduction: NONE.**
