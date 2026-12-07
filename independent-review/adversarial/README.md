# Adversarial tests

- `tamper_suite.py` — byte flip, deletion, manifest rewrite, Merkle rewrite and
  a fully self-consistent forgery. T6 demonstrates the structural limit: a
  record-level verifier cannot distinguish a self-consistent forgery from a true
  record.
- `contamination_scan.py` — heuristic seed/domain/duplicate checks. A clean scan
  is not proof of no contamination.
- `TAMPER_TEST_RESULTS.json`, `CONTAMINATION_SCAN.json` — the executed results.

The vendored evidence is never modified; all attacks run on temporary copies.
