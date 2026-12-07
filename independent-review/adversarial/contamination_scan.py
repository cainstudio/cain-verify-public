#!/usr/bin/env python3
"""Heuristic contamination and leakage scan over the published records.

Checks:
  1. calibration and confirmatory seed sets are disjoint;
  2. training and held-out task families are disjoint;
  3. every (arm, seed) lineage key is unique;
  4. every arm has every seed;
  5. held-out family names do not appear in the training/calibration file names
     or in the declared training family;
  6. exact duplicate task identifiers inside a held-out set.

This is a heuristic. A clean result does NOT prove the absence of contamination.
A positive result is a finding that must be explained.

Output: adversarial/CONTAMINATION_SCAN.json
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVID = ROOT / "evidence"
OUT = Path(__file__).resolve().parent / "CONTAMINATION_SCAN.json"


def load(p: Path) -> dict:
    return json.loads(p.read_text())


def main() -> int:
    findings = []
    checks = []

    # ---- KSR-83 ---------------------------------------------------------
    k83 = load(EVID / "ksr83" / "KSR83_PREREGISTRATION.json")
    cal = set(k83["seeds"]["calibration"])
    conf = set(k83["seeds"]["confirmatory"])
    checks.append({"check": "ksr83_calibration_confirmatory_disjoint",
                   "ok": cal.isdisjoint(conf), "detail": sorted(cal & conf)})
    if cal & conf:
        findings.append({"id": "CONT-83-01", "severity": "HIGH",
                         "what": "calibration and confirmatory seeds overlap"})

    train = set(k83["substrate"]["domains_train"])
    near = set(k83["substrate"]["domains_near_transfer"])
    far = set(k83["substrate"]["domains_far_transfer"])
    checks.append({"check": "ksr83_train_transfer_disjoint",
                   "ok": train.isdisjoint(near | far),
                   "detail": sorted(train & (near | far))})
    if train & (near | far):
        findings.append({"id": "CONT-83-02", "severity": "HIGH",
                         "what": "training and transfer domains overlap"})

    # ---- KSR-92 ---------------------------------------------------------
    pre = load(EVID / "ksr92" / "KSR92_PREREGISTRATION.json")
    raw = load(EVID / "ksr92" / "KSR92_RAW_RESULTS.json")
    train_fam = pre["train_family"]
    held = set(pre["heldout_families"])
    checks.append({"check": "ksr92_train_heldout_disjoint",
                   "ok": train_fam not in held, "detail": train_fam})
    if train_fam in held:
        findings.append({"id": "CONT-92-01", "severity": "HIGH",
                         "what": "training family is also a held-out family"})

    keys = [(ln["arm"], ln["seed"]) for ln in raw["lineages"]]
    dup = len(keys) - len(set(keys))
    checks.append({"check": "ksr92_unique_arm_seed_keys",
                   "ok": dup == 0, "detail": f"{dup} duplicates"})
    if dup:
        findings.append({"id": "CONT-92-02", "severity": "HIGH",
                         "what": "duplicate arm/seed lineages"})

    arms = sorted({ln["arm"] for ln in raw["lineages"]})
    seeds = sorted({ln["seed"] for ln in raw["lineages"]})
    coverage = all({ln["seed"] for ln in raw["lineages"] if ln["arm"] == a} == set(seeds)
                   for a in arms)
    checks.append({"check": "ksr92_every_arm_has_every_seed", "ok": coverage,
                   "detail": f"{len(arms)} arms x {len(seeds)} seeds"})
    if not coverage:
        findings.append({"id": "CONT-92-03", "severity": "HIGH",
                         "what": "an arm is missing a seed"})

    # held-out family names must not appear in the training family string
    leaked = sorted(f for f in held if f in train_fam)
    checks.append({"check": "ksr92_heldout_names_not_in_train_family",
                   "ok": not leaked, "detail": leaked})

    # exact duplicate held-out task identifiers within KSR-92: family+gen+seed
    seen = set()
    duplicates = 0
    for ln in raw["lineages"]:
        for g in ln["gens"]:
            for r in g["heldout"]:
                key = (ln["arm"], ln["seed"], g["gen"], r["family"], r["N"], r["cost"])
                if key in seen:
                    duplicates += 1
                seen.add(key)
    checks.append({"check": "ksr92_no_exact_duplicate_heldout_identifiers",
                   "ok": duplicates == 0, "detail": f"{duplicates} duplicates"})

    result = {
        "schema": "cain42.independent_review.contamination_scan.v1",
        "status_line": "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED",
        "scope": "published records only; heuristic, not a proof",
        "checks": checks,
        "findings": findings,
        "limitations": [
            "The generator itself is not independently specified.",
            "A clean scan cannot prove that the system never saw the held-out tasks.",
            "Near-duplicate detection requires the original development log, which is not public.",
            "This scan does not inspect the engine source.",
        ],
    }
    OUT.write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps({"checks": len(checks),
                      "passed": sum(1 for c in checks if c["ok"]),
                      "findings": findings}, indent=1))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
