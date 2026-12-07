# Analysis

- `reanalyse_ksr.py` — independent recomputation of every KSR-83 and KSR-92
  contrast from published raw rows. Output: `REANALYSIS_RESULTS.json`.
- `phase3_factorial.py` — maps existing arms onto the ten-arm RSI factorial and
  reports missing cells. Output: `PHASE3_FACTORIAL_GAP.json`.

Both use only `tools/stats.py` and the standard library. Neither imports CAIN
code or the CAIN verifiers.
