# KSR-44 — independent audit

**Status: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**

## What is real

Each rung of the six-kind ladder is a genuine, decision-grade capability gain.
Using KSR-44's own generator (`response_router_chain_v2.py`), fixed levels on the
same final suite (576 observations):

| Fixed level | Mean | Step | 95% CI | MDE80 |
|---|---:|---:|---|---:|
| L0 static | 0.284 | — | — | — |
| L1 probe | 0.387 | +0.103 | [0.079, 0.127] | 0.035 |
| L2 + two-stage | 0.455 | +0.068 | [0.057, 0.079] | 0.016 |
| L3 + restart | 0.556 | +0.102 | [0.082, 0.121] | 0.028 |
| L4 + ensemble | 0.648 | +0.092 | [0.075, 0.109] | 0.024 |
| **L5 + allocation** | **0.741** | **+0.093** | **[0.076, 0.110]** | **0.025** |

The chain reaches L5 on all 8 salts. Compositionally, that is a real result.

## What is not established: compounding beyond the fixed composition

A fixed L5 deployed at generation 0 scores **0.7412**, exactly the chain's final
score. Paired over 576 observations:

**CHAIN(final) − FIXED_L5 = 0.0000** (identical).

KSR-44's `best_fixed` control was **L1 = 0.387**, the first rung. Its headline
"+0.3325 vs best fixed" is measured against that first rung, not against the
strongest fixed composition (L5 = 0.741). Against L5 the chain has no advantage.

## Documentation inconsistency

The final report's table lists G5 "+ allocation" = 0.719, *below* G4 = 0.735.
The artifact shows both generations at **0.7412** (G5 is a no-op), and the base
script `response_router_chain.py` has no allocation operator while `_v2.py` does.
The report and the generator are out of sync.

## The structural reason

For a finite, stationary, declared mechanism space, the best fixed composition is
an upper bound on any adaptive chain's long-run score. The chain can reach that
bound; it cannot exceed it without paying exploration cost. KSR-44 reaches it
exactly. Adding a sixth or seventh declared operator moves the ceiling; it does
not change the claim.

## What would actually compound

1. **Open-ended generative space** — synthesize new operators/programs and compare
   against the best fixed program at equal synthesis depth.
2. **Non-stationary world** — no fixed composition stays optimal; the chain's
   adaptation speed improves across shifts while fixed/reset controls do not.
3. **Sample-efficiency gain at matched compute** — the chain identifies the right
   mechanism from fewer observations than any fixed policy requires.

The KSR-44 artifacts are preserved unmodified.

**External reproduction: NONE.**
