# KSR-43 — independent audit

**Status: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**

## What I checked

- `scripts/ksr43/verify_offline.py` → **18/18 checks pass**. Hashes, Merkle root,
  recomputed paired rows, and the tamper test all hold. That is integrity.
- I then asked the question the verifier does not ask: **is the "best fixed"
  control actually the strongest fixed mechanism?**

## The decisive control

The KSR-43 routing levels are deterministic functions of the probe. Deploying each
level as a *fixed* mechanism at generation 0, on the same 48-mission final suite
(all 8 salts):

| Fixed mechanism | Final-suite mean |
|---|---:|
| L0 static global rule | 0.3100 |
| L1 probe(breadth/depth) | 0.4823 |
| L2 + two-stage | 0.5580 |
| **L3 + restart** | **0.7104** |
| Chain, generation 3 | 0.7028 |
| Oracle | 0.7620 |

Paired over 384 observations, generation-3 chain versus **fixed L3**:

**−0.0076**, 95% CI **[−0.0233, +0.0081]**, MDE80 **0.0225**, p = 0.342
→ **INFORMATIVE_NULL**.

KSR-43's `best_fixed` control was **L1 (0.482)**, not L3. The reported
"CHAIN vs best fixed component +0.1296" and "vs fixed global rule +0.3018" are
therefore measured against weaker controls. Against the strongest fixed
composition, the chain does not win.

## Verdict

**COMPOUNDING NOT ESTABLISHED AGAINST THE STRONGEST FIXED MECHANISM.**

The two descendant gains (+0.0708, +0.1551) are real *within the declared
ladder*: each generation climbs one pre-designed rung that covers one more
mission kind. But the top rung is a fixed rule available at generation 0, and a
fixed deployment of it already matches the chain. That is ladder-climbing, not
recursive discovery.

Two additional limits:

- `OP` and `PROBE` are a handcoded payoff table, not a substrate. The result is a
  property of that table.
- The verifier proves integrity and reproducibility from the rows; it does not
  test the control choice or the scientific claim.

## What would change the verdict

1. The strongest fixed control must be the best fixed **composition** (L3, or an
   automatically selected fixed rule) — not the first component.
2. The chain must beat that control on fresh missions with MDE ≤ 0.05.
3. The next component must be genuinely new (e.g., an ensemble operator that no
   fixed rule in the current space can express), not the next declared rung.
4. Replace the handcoded payoff table with a real substrate.

The KSR-43 artifacts are preserved. This audit does not modify them.

**External reproduction: NONE.**
