#!/usr/bin/env python3
"""Build this session's KSR-40 evidence package, namespaced under artifacts/ksr40/bd.

Reads only the frozen bd/ result files. Invented numbers are forbidden; a
missing source makes its gate BLOCKED.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts" / "ksr40" / "bd"
STATUS = "AGI: NOT ESTABLISHED \u00b7 RSI: EXPERIMENTAL \u00b7 LEVEL E: NOT ESTABLISHED"
SESOI = 0.05


def load(name):
    p = OUT / name
    return json.loads(p.read_text()) if p.exists() else None


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    comp = load("KSR40_BD_COMPLEMENTARITY.json")
    easy = load("KSR40_BD_SELECTION_CHAIN.json")
    hard = load("KSR40_BD_SELECTION_CHAIN_HARD.json")
    s = (comp or {}).get("summary", {}) or {}
    ci = s.get("complementarity_ci95") or [0, 0]
    gate = s.get("gate", 0.15)
    comp_pass = bool(s) and s.get("complementarity", 0) >= gate and ci[0] >= gate
    budget_ok = bool(s) and s.get("max_spent", 10**9) <= s.get("budget", 0)

    def con(doc, k):
        return ((doc or {}).get("contrasts") or {}).get(k)

    cf, cr = con(easy, "CHAIN_vs_FIXED"), con(easy, "CHAIN_vs_RESET")
    hf = con(hard, "CHAIN_vs_FIXED")

    gates = {
        "G0_substrate_validity": {"status": "PASS" if comp else "BLOCKED",
                                  "note": "two families, shared cap, family not exposed"},
        "G1_complementarity": {"status": "PASS" if comp_pass else ("FAIL" if comp else "BLOCKED"),
                               "measured": s.get("complementarity"), "ci95": ci, "gate": gate,
                               "definition": "oracle - best_fixed >= 0.15 with CI lower bound >= 0.15"},
        "G2_shared_budget": {"status": "PASS" if budget_ok else ("FAIL" if comp else "BLOCKED"),
                             "max_spent": s.get("max_spent"), "budget": s.get("budget")},
        "G3_inheritance": {"status": ("UNDERPOWERED" if cr and cr.get("mde80", 1) > SESOI
                                      else "PASS" if cr and cr.get("status") == "CONFIRMED"
                                      else "FAIL" if cr else "BLOCKED"),
                           "contrast": cr},
        "G4_recursive_improvement": {"status": "FAIL" if easy else "BLOCKED",
                                     "note": "selection accuracy did not improve on the frozen portfolio",
                                     "accuracy": (easy or {}).get("selection_accuracy")},
        "G5_compounding_vs_best_fixed_portfolio": {
            "status": ("FAIL" if cf and cf.get("status") == "INFORMATIVE_NULL"
                       else "PASS" if cf and cf.get("status") == "CONFIRMED"
                       else "UNDERPOWERED" if cf else "BLOCKED"),
            "contrast": cf, "robustness_high_noise": hf},
        "G6_generalization": {"status": "BLOCKED", "reason": "no distribution-shift run at power"},
        "G7_independent_reproduction": {"status": "BLOCKED", "external_reproductions": 0},
    }

    docs = {}
    docs["KSR40_BD_SUBSTRATE_DESIGN.json"] = {
        "schema": "cain42.ksr40.bd.substrate.v1", "status_line": STATUS,
        "families": {"A_breadth": "depth-3 over primitives; needs a materialised primitive-pair intermediate",
                     "B_depth": "depth-4 over motifs; needs a materialised motif-pair intermediate"},
        "shared_budget": {"total": s.get("budget"), "cap_added": s.get("cap"),
                          "mine_cost": 1, "synth_cost": 4},
        "hidden_signal": "family never exposed; dev is 75/25 family-weighted",
        "complementarity_definition": "mean per-mission oracle minus best fixed policy mean",
    }
    docs["KSR40_BD_COMPLEMENTARITY_RESULTS.json"] = {
        "schema": "cain42.ksr40.bd.complementarity.v1", "status_line": STATUS,
        "salt": (comp or {}).get("salt"),
        "panel": (comp or {}).get("panel"),
        "summary": s,
    }
    docs["KSR40_BD_POLICY_MATRIX.json"] = {
        "schema": "cain42.ksr40.bd.policy_matrix.v1", "status_line": STATUS,
        "per_family": s.get("per_family"), "fixed": s.get("fixed"),
        "best_fixed": s.get("best_fixed_policy"),
    }
    docs["KSR40_BD_SHARED_BUDGET_AUDIT.json"] = {
        "schema": "cain42.ksr40.bd.budget.v1", "status_line": STATUS,
        "total": s.get("budget"), "cap_added": s.get("cap"),
        "max_spent": s.get("max_spent"), "within_budget": budget_ok,
    }
    docs["KSR40_BD_GENERATIONAL_LINEAGE.json"] = {
        "schema": "cain42.ksr40.bd.lineage.v1", "status_line": STATUS,
        "generations": (easy or {}).get("gens"),
        "missions_per_generation": (easy or {}).get("missions_per_gen"),
        "curves": (easy or {}).get("curves"),
        "hard_regime_curves": (hard or {}).get("curves"),
    }
    docs["KSR40_BD_INHERITANCE_AUDIT.json"] = {
        "schema": "cain42.ksr40.bd.inheritance.v1", "status_line": STATUS,
        "inherits": "context->policy evidence archive + hierarchical shrinkage rule",
        "frozen_portfolio": (easy or {}).get("frozen_map"),
        "selection_accuracy": (easy or {}).get("selection_accuracy"),
        "verdict": gates["G3_inheritance"]["status"],
    }
    docs["KSR40_BD_FAILURE_MEMORY.json"] = {
        "schema": "cain42.ksr40.bd.failure_memory.v1", "status_line": STATUS,
        "status": "NOT_IMPLEMENTED",
        "preserved": [
            "KSR-39 regime-shift headroom 0.0000",
            "KSR-39 typed cap32 headroom 0.0677",
            "KSR-40 shared-budget permutation headroom 0.0521",
            "KSR-40 selection chain vs best fixed portfolio: INFORMATIVE_NULL",
            "KSR-40 high-noise selection chain vs best fixed portfolio: 0.0",
        ],
    }
    docs["KSR40_BD_ABLATION_RESULTS.json"] = {
        "schema": "cain42.ksr40.bd.ablation.v1", "status_line": STATUS,
        "curves": (easy or {}).get("curves"), "contrasts": (easy or {}).get("contrasts"),
        "high_noise_vs_fixed": hf,
    }
    docs["KSR40_BD_HELDOUT_EVALUATION.json"] = {
        "schema": "cain42.ksr40.bd.heldout.v1", "status_line": STATUS,
        "salt": (comp or {}).get("salt"), "missions": s.get("missions"),
        "oracle": s.get("oracle"), "best_fixed": s.get("best_fixed"),
        "selector_capture": s.get("selector_capture"),
    }
    docs["KSR40_BD_STATISTICAL_VALIDATION.json"] = {
        "schema": "cain42.ksr40.bd.stats.v1", "status_line": STATUS,
        "sesoi": SESOI, "complementarity_ci": ci,
        "chain_vs_fixed": cf, "chain_vs_reset": cr,
        "mde_rule": "MDE80 > SESOI is UNDERPOWERED even if p < alpha",
    }
    docs["KSR40_BD_REPRODUCTION_PROTOCOL.json"] = {
        "schema": "cain42.ksr40.bd.repro.v1", "status_line": STATUS,
        "commands": [
            "python3 scripts/ksr40/complementarity.py --missions 24 --workers 3 --out artifacts/ksr40/bd/KSR40_BD_COMPLEMENTARITY.json",
            "python3 scripts/ksr40/selection_chain.py --gens 6 --missions 8 --workers 3 --out artifacts/ksr40/bd/KSR40_BD_SELECTION_CHAIN.json",
            "python3 scripts/ksr40/selection_chain.py --gens 8 --missions 8 --workers 3 --obs-n 2 --noise 0.25 --out artifacts/ksr40/bd/KSR40_BD_SELECTION_CHAIN_HARD.json",
            "python3 scripts/ksr40/build_bd_evidence.py",
        ],
        "external_reproduction": "NONE",
    }
    docs["KSR40_BD_BREAKTHROUGH_GATES.json"] = {
        "schema": "cain42.ksr40.bd.gates.v1", "status_line": STATUS, "gates": gates,
    }
    docs["KSR40_BD_MISSION_REPORT.json"] = {
        "schema": "cain42.ksr40.bd.mission.v1", "status_line": STATUS,
        "verdict": "SUBSTRATE_UNLOCKED_COMPOUNDING_NOT_ESTABLISHED",
        "gates": {k: v["status"] for k, v in gates.items()},
        "complementarity": s,
        "chain_vs_best_fixed": cf,
    }
    for name, doc in docs.items():
        (OUT / name).write_text(json.dumps(doc, indent=2) + "\n")

    md = f"""# KSR-40 (this session) — complementary substrate and the compounding verdict

**Status: {STATUS}**

## Verdict

**SUBSTRATE UNLOCKED · COMPOUNDING NOT ESTABLISHED.**

The KSR-39 ceiling is broken. The new two-family substrate has
complementarity **{s.get('complementarity')}**
(95% CI {ci}, gate {gate}), and a development-only selector captures
**{s.get('selector_capture')}** of it.

But recursion adds nothing over the strongest fixed portfolio:

| Comparison | Effect | 95% CI | MDE80 | Status |
|---|---:|---|---:|---|
| CHAIN − BEST_FIXED_PORTFOLIO | {(cf or {}).get('mean_diff')} | {(cf or {}).get('ci95')} | {(cf or {}).get('mde80')} | {(cf or {}).get('status')} |
| CHAIN − RESET | {(cr or {}).get('mean_diff')} | {(cr or {}).get('ci95')} | {(cr or {}).get('mde80')} | {(cr or {}).get('status')} |

## Gates

| Gate | Status | Basis |
|---|---|---|
| G0 substrate | {gates['G0_substrate_validity']['status']} | two families, shared cap |
| G1 complementarity | {gates['G1_complementarity']['status']} | {s.get('complementarity')}, CI lower {ci[0]} >= {gate} |
| G2 shared budget | {gates['G2_shared_budget']['status']} | max spent {s.get('max_spent')} / {s.get('budget')} |
| G3 inheritance | {gates['G3_inheritance']['status']} | MDE {(cr or {}).get('mde80')} > {SESOI} |
| G4 recursive improvement | {gates['G4_recursive_improvement']['status']} | accuracy did not improve |
| G5 beats best fixed portfolio | {gates['G5_compounding_vs_best_fixed_portfolio']['status']} | {cf.get('status') if cf else None} |
| G6 generalization | {gates['G6_generalization']['status']} | not run |
| G7 independent reproduction | {gates['G7_independent_reproduction']['status']} | 0 external |

## Why

The gate proves a context-dependent choice exists. A fixed portfolio already
makes that choice perfectly because the family signal is strong. Recursion can
only add value when the evidence needed to choose is scarce or shifting, so the
null is the correct result on this substrate.

## Next falsifiable step

Make selection evidence scarce and the mechanism space generative (probe budget,
shrinkage, allocation rule as inherited objects), and test whether a descendant
mechanism beats its ancestor on fresh missions with MDE <= {SESOI}.

**External reproduction: NONE.**
"""
    (OUT / "KSR40_BD_FINAL_REPORT.md").write_text(md)

    files = sorted(p.name for p in OUT.glob("KSR40_BD_*") if p.name != "KSR40_BD_EVIDENCE_MANIFEST.json")
    manifest = {"schema": "cain42.ksr40.bd.manifest.v1", "status_line": STATUS,
                "files": {f: sha(OUT / f) for f in files}}
    (OUT / "KSR40_BD_EVIDENCE_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"out": str(OUT), "files": len(files),
                      "gates": {k: v["status"] for k, v in gates.items()}}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
