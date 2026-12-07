#!/usr/bin/env bash
# One-command independent review setup.
# Requires Python 3.10+ and git. No network, no API key, no CAIN package.
set -euo pipefail

cd "$(dirname "$0")"

PY="${PYTHON:-python3}"
if ! command -v "$PY" >/dev/null 2>&1; then
  echo "ERROR: $PY not found. Install Python 3.10+." >&2
  exit 2
fi

"$PY" - <<'PY'
import sys
if sys.version_info < (3, 10):
    sys.exit("ERROR: Python 3.10+ required; found %s" % sys.version.split()[0])
PY

echo "== 1/12 build evidence index =="
"$PY" verification/build_index.py

echo "== 2/12 independent re-analysis of KSR-83 and KSR-92 =="
"$PY" analysis/reanalyse_ksr.py

echo "== 3/12 Phase 3 factorial coverage =="
"$PY" analysis/phase3_factorial.py

echo "== 4/12 record-level tamper and self-consistent-forgery suite =="
"$PY" adversarial/tamper_suite.py

echo "== 5/12 contamination scan (heuristic) =="
"$PY" adversarial/contamination_scan.py

echo "== 6/12 statistical calibration =="
"$PY" benchmarks/evaluator_calibration/simulate.py >/dev/null
echo "calibration written to benchmarks/evaluator_calibration/RESULTS.json"

echo "== 7/12 full chain verification =="
"$PY" verification/verify_chain.py

echo "== 8/12 reviewer verifier kit (18 tamper attacks + attested bundles) =="
"$PY" verifier/tamper_suite.py >/dev/null
echo "tamper suite written to verifier/TAMPER_TEST_RESULTS.json"
# ksr92-attested returns 0 (PASS); ksr83-attested returns 3 (PARTIAL) because
# its official seal OMEGA-000002051 is DENIED (preserved, not upgraded).
set +e
"$PY" verifier/verify_all.py --profile fast >/dev/null
VERIFIER_RC=$?
set -e
echo "verifier audit exit=$VERIFIER_RC (0 PASS, 3 PARTIAL, 1 FAIL, 2 BLOCKED)"

echo "== 9/12 cross-generation instrument (preregistered design) =="
"$PY" benchmarks/crossgen/crossgen_harness.py >/dev/null
echo "instrument result written to benchmarks/crossgen/RESULTS.json"

echo "== 10/12 held-out benchmark commitment =="
"$PY" benchmarks/heldout/benchmark.py verify-commitment --dir benchmarks/heldout/run-2026-12-07

echo "== 11/12 dual-TSA RFC 3161 external timestamp anchor =="
"$PY" -I anchors/verify_rfc3161.py >/dev/null
echo "external RFC 3161 anchor verified offline (DigiCert + Sectigo)"

echo "== 12/12 KSR-22 second-order RSI verifier =="
"$PY" -I experiments/ksr22/verify_ksr22_offline.py experiments/ksr22 >/dev/null
echo "KSR-22 verifier PASS (negative on second-order; inheritance confirmed)"

echo
echo "READY FOR INDEPENDENT REVIEW (infrastructure)."
echo "NOT independently reviewed. NOT independently replicated."
echo "External reviewers: 0. External replications: 0."
echo
echo "Reports:"
echo "  verification/VERIFICATION_REPORT.json"
echo "  analysis/REANALYSIS_RESULTS.json"
echo "  analysis/PHASE3_FACTORIAL_GAP.json"
echo "  adversarial/TAMPER_TEST_RESULTS.json"
echo "  adversarial/CONTAMINATION_SCAN.json"
echo "  benchmarks/evaluator_calibration/RESULTS.json"
echo "  verifier/TAMPER_TEST_RESULTS.json"
echo "  verifier/AUDIT_RESULTS.json"
echo "  benchmarks/crossgen/RESULTS.json"
echo "  benchmarks/heldout/run-2026-12-07/SCORE.json"
echo "  experiments/ksr22/KSR22_REPORT.md"
