# KSR-50b — meta-learning the prior width

**Status: AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED**

## Result

Fresh needle tasks with `k_t ∈ {2..6}` hidden literals; 50 dev examples; the
meta table maps a context (number of high-MI features) to a width `k`.

| Arm | Balanced accuracy |
|---|---:|
| ORACLE (true k per task) | 0.742 |
| META (learned context→k table) | 0.697 |
| FIXED_K (best fixed k = 3) | 0.694 |
| CONTEXTUAL (k = high-MI count) | 0.641 |

| Contrast | Effect | 95% CI | MDE80 | Status |
|---|---:|---|---:|---|
| META − FIXED_K | +0.0033 | [−0.065, +0.072] | 0.097 | UNDERPOWERED |
| META − CONTEXTUAL | +0.0558 | [−0.059, +0.171] | 0.164 | UNDERPOWERED |

The meta table adds **+0.003** over the best fixed width. The oracle is only
0.742, so per-task width selection has little headroom to exploit. Increasing n
will not rescue a 0.3-point effect.

## Verdict

**The fixed prior is the ceiling for this prior class. Meta-learning its width
adds nothing.**

This is the exact boundary between the two KSR-50 results:

- **KSR-50:** a learned MI prior beats uniform search by **+0.1905**
  (CI [0.159, 0.222], MDE 0.045) — **CONFIRMED**. Prior learning from data is real.
- **KSR-50b:** meta-learning the prior across tasks adds **+0.003** over the best
  fixed prior — no gain. Improving the improver, at this level, is not supported.

## What would change it

1. A task distribution where the optimal prior varies strongly and is identifiable
   from a small dev set (this one does not provide that).
2. A **new primitive class**, not a composition of the declared primitives, with
   a control that cannot express it.
3. A measured sample-efficiency gain at matched compute.
4. External reproduction.

Artifacts: `scripts/ksr50/meta_prior.py`, `artifacts/ksr50/BD_META_PRIOR_AUDIT.json`.

**External reproduction: NONE.**
