# Reproduce KSR-92 offline

```
python3 -I verify_ksr92_offline.py .
```

Stdlib only; imports no CAIN code. It recomputes the salt commitment, every per-seed metric, every paired t-test with Holm correction and decision class, the reliability check, the operator orbits under all four symmetry groups from scratch, and the verdicts, then checks the manifest and Merkle root.

Engine source is withheld (CAIN-42 IP rule); its SHA-256 hashes are in KSR92_PREREGISTRATION.json.
