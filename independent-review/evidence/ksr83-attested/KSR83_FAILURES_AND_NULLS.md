# KSR-83 — failures, nulls and negative results

First-class evidence, kept with the same prominence as the positives.

1. **G0a v1 (completion × pooling, 8 procedures): FAIL.** LOSO headroom −0.0031; hindsight ceiling +0.027.
2. **G0a v2 (completion × probe allocation, 16 procedures): FAIL.** LOSO headroom
   +0.0069; hindsight ceiling
   +0.0174.
3. **Second-order meta-improvement: BLOCKED, not PASS.** H3/H4 preregistered as blocked before the confirmatory.
   Running them would have produced 0.000 by construction, which is not evidence.
4. **Probe allocation is not a plateau-breaker.** It was the anti-plateau hypothesis; it improved nothing
   measurable (probe effect table in `KSR83_META_IMPROVEMENT.json`).
5. **Transfer ceiling is low, and mostly flat across arms.** S3 far transfer
   0.544 for FULL; the transfer signal is
   weak and near the floor, so H6 is reported but is not a strong generalisation claim.
6. **Host load.** Runtime inflated by external load (load average > 40 during the run). No result depends on it.
7. **Shuffled-failure-memory control did not degrade performance (H2b null).** FULL 0.441 vs
   SHUFFLED_FAILURE_MEMORY 0.426 (+0.016, p=0.71). Diagnosis of the lead task still used the lead task's own
   labels; only the *pooled* evidence was corrupted, and pooling is attempted only when the merged table has
   at least two overlapping cells. The control therefore perturbs a secondary pathway and does not isolate
   "learning from the right failure". H2a (random argument-pair diagnosis) is the load-bearing control.
8. **More compute is not ruled out (H5 direction is negative).** COMPUTE_2X_NONRECURSIVE reached 0.530 vs FULL
   0.441 (diff -0.089, p=0.086, not significant). The preregistered "not compute" claim is NOT established:
   twice the invention attempts, with no meta-selection, was at least as good. This weakens any attribution of
   the capability gain to the recursive machinery specifically, and is reported as an open threat.
9. **Cost efficiency is worse than the frozen baseline.** 1.14 units per admitted primitive relative to the
   frozen best procedure; the probing policy buys evidence that does not pay for itself at this budget.
