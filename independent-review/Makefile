.PHONY: all setup verify analyse tamper calibration clean

PY ?= python3

all: setup

setup:
	./setup.sh

verify:
	$(PY) verification/build_index.py
	$(PY) verification/verify_chain.py

analyse:
	$(PY) analysis/reanalyse_ksr.py
	$(PY) analysis/phase3_factorial.py

tamper:
	$(PY) adversarial/tamper_suite.py
	$(PY) adversarial/contamination_scan.py

calibration:
	$(PY) benchmarks/evaluator_calibration/simulate.py

clean:
	rm -f verification/VERIFICATION_REPORT.json
	rm -f analysis/REANALYSIS_RESULTS.json analysis/PHASE3_FACTORIAL_GAP.json
	rm -f adversarial/TAMPER_TEST_RESULTS.json adversarial/CONTAMINATION_SCAN.json
	rm -f benchmarks/evaluator_calibration/RESULTS.json
