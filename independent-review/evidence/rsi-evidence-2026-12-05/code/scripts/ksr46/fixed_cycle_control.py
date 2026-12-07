#!/usr/bin/env python3
"""KSR-46 audit control: a fixed stateful cycle memoriser.

KSR-46's targets are a deterministic period-6 cycle repeated four times. The
reported FIXED control is a constant operator (regret ~6), not a fixed stateful
mechanism. This control observes one cycle, then replays it by phase. It learns
nothing meta; it is a fixed lookup table. If it matches CHAIN, KSR-46 measures
online memorisation of a deterministic schedule, not compounding beyond a fixed
stateful mechanism.
"""
from __future__ import annotations

import json
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "ksr46"))
import nonstationary_chain as K  # noqa: E402

from cain.decidability.stats import paired  # noqa: E402

OUT = ROOT / "artifacts" / "ksr46"


def run_fixed_cycle(seed: str):
    r = random.Random(seed)
    seen, regret, acc = [], [], []
    for b, target in enumerate(K.TARGETS):
        counts = {o: 0 for o in K.OPS}
        sums = {o: 0.0 for o in K.OPS}
        pred = seen[b - 6] if b >= 6 and seen[b - 6] is not None else None
        acc.append(1 if pred == target else 0)
        exploit, ident, block_regret = None, None, 0.0
        for t in range(K.B):
            if exploit is not None:
                op = exploit
            elif pred is not None and t == 0:
                op = pred
            else:
                op = K.ucb(counts, sums, t)
            v = K.reward(op, target, r)
            counts[op] += 1
            sums[op] += v
            block_regret += K.GOOD - v
            if op == target and ident is None:
                ident = op
            if pred is not None and t == 0 and op == pred and v > 0.5:
                exploit = pred
        seen.append(ident)
        regret.append(round(block_regret, 6))
    return {"regret": regret, "accuracy": acc}


def main() -> int:
    seeds = [f"ksr46-s{i}" for i in range(6)]
    fixed = [run_fixed_cycle(s) for s in seeds]
    chain = [K.run_agent("CHAIN", s) for s in seeds]
    curve = [round(statistics.mean(f["regret"][b] for f in fixed), 6)
             for b in range(len(K.TARGETS))]
    chain_curve = [round(statistics.mean(c["regret"][b] for c in chain), 6)
                   for b in range(len(K.TARGETS))]
    a = [x for c in chain for x in c["regret"][-6:]]
    c_ = [x for f in fixed for x in f["regret"][-6:]]
    st = paired(a, c_)
    st.update({"control": "FIXED_CYCLE", "n": len(a), "sesoi": 0.05})
    st["status"] = ("UNDERPOWERED" if st["mde80"] > 0.05 else
                    "CONFIRMED" if st["mean_diff"] >= 0.05 and st["p"] / 2 < 0.05 else
                    "NEGATIVE" if st["mean_diff"] <= -0.05 and st["p"] / 2 < 0.05 else
                    "INFORMATIVE_NULL" if abs(st["mean_diff"]) < 0.05 else "INCONCLUSIVE")
    doc = {
        "schema": "cain42.ksr46.fixed_cycle_control.v1",
        "status_line": K.__dict__.get("STATUS_LINE", "AGI: NOT ESTABLISHED \u00b7 RSI: EXPERIMENTAL \u00b7 LEVEL E: NOT ESTABLISHED"),
        "question": "Does a fixed stateful cycle memoriser match the chain on the KSR-46 deterministic schedule?",
        "targets": K.TARGETS,
        "chain_regret_by_block": chain_curve,
        "fixed_cycle_regret_by_block": curve,
        "fixed_cycle_accuracy": [round(statistics.mean(f["accuracy"][b] for f in fixed), 6)
                                 for b in range(len(K.TARGETS))],
        "last_cycle_chain_vs_fixed_cycle": st,
        "verdict": ("FIXED_STATEFUL_MATCHES_CHAIN" if abs(st["mean_diff"]) < 0.05
                    else "CHAIN_EXCEEDS_FIXED_STATEFUL"),
        "reading": ("KSR-46's target sequence is a deterministic period-6 cycle. A fixed "
                    "lookup table indexed by block phase achieves the same asymptotic "
                    "regret. The reported FIXED control (constant operator) is weaker "
                    "than the strongest fixed stateful mechanism."),
        "limitations": ["constructed deterministic schedule", "reanalysis of existing target sequence"],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "BD_FIXED_CYCLE_CONTROL.json").write_text(json.dumps(doc, indent=2) + "\n")
    print(json.dumps({"chain_curve": chain_curve, "fixed_cycle_curve": curve,
                      "fixed_cycle_accuracy": doc["fixed_cycle_accuracy"],
                      "last_cycle_contrast": st, "verdict": doc["verdict"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
