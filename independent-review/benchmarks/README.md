# Benchmarks and calibration

- `evaluator_calibration/simulate.py` — known-ground-truth calibration of the
  statistical pipeline: type-I error, family-wise error, optional-stopping
  inflation, power. This is a simulation fixture, not a CAIN experiment.
- The benchmark specifications themselves are in
  `docs/BENCHMARK_SPECIFICATIONS.md`. The engine is withheld, so a reviewer who
  wants to execute a new benchmark must write an independent generator and
  scorer (see `docs/PHASE3_PREREGISTRATION_TEMPLATE.json`).
