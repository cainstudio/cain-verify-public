# KSR-83 reproduction guide

## Record-level (no engine required)

```
python3 -I verify_ksr83_offline.py .
```
Checks manifest hashes, Merkle root, preregistration hash, raw coverage, all seven primary contrasts, Holm,
verdict logic, invention counts, cost totals, and the PENDING external gates.

## Engine-level (engine source withheld from the public bundle)

```
python3 scripts/evolution_ksr83_calibrate.py     # 6 calibration seeds, oracle tables
python3 scripts/evolution_ksr83_gates.py         # G0a/G0b/G0c/G0d
python3 scripts/evolution_ksr83_freeze.py        # freeze (must precede the confirmatory)
python3 scripts/evolution_ksr83_confirm.py --seeds 8100-8115 --arms ... --out artifacts/ksr83/confirm/confirm.jsonl
python3 scripts/evolution_ksr83_stats.py artifacts/ksr83/confirm/confirm.jsonl artifacts/ksr83/KSR83_STATISTICS.json
```

Seeds, salt, engine hashes and the procedure space are frozen in `KSR83_PREREGISTRATION.json`.
Nothing is sampled at confirmatory time; every lineage is deterministic given (arm, seed, salt).
