#!/usr/bin/env python3
"""Recompute the fault-campaign summary from the raw per-trial records. Python standard library only.

    python3 recompute_summary.py trials.jsonl[.gz]                  # print the recomputed summary
    python3 recompute_summary.py trials.jsonl --check summary.json  # exit 1 unless the published summary matches

Nothing is taken from a record's own `evaluation` field or from summary.json: every check below is
recomputed from what each replica reported (its committed log, commit index, application hash,
quarantine list) and from the replicas' verdicts on injected messages. A stored evaluation that
differs from the recomputed one is reported as a mismatch.

What this cannot show: that the records are a true account of a run. It shows only that the summary
follows from the records.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SUMMARY_SCHEMA = "cain42.fault_campaign.summary.v1"


def evaluate(rec: Dict[str, Any]) -> Dict[str, Any]:
    expected = "FAIL" if rec.get("designed_to_fail") else "PASS"
    if rec.get("harness_error") or "replicas" not in rec:
        return {"result": "ERROR", "expected_result": expected, "as_expected": False, "safety_ok": None,
                "checks": [{"name": "trial_ran", "ok": False, "detail": str(rec.get("harness_error"))[:200]}]}
    honest: List[str] = [h for h in rec["honest"] if h in rec["replicas"]]
    reps = {h: rec["replicas"][h] for h in honest}
    exp = rec.get("expect", {})
    checks: List[Dict[str, Any]] = []

    def add(name: str, ok: bool, detail: str = "", safety: bool = False):
        checks.append({"name": name, "ok": bool(ok), "detail": detail, "safety": safety})

    by_seq: Dict[str, set] = {}
    for h, r in reps.items():
        for seq, digest in r["committed"].items():
            by_seq.setdefault(seq, set()).add(digest)
    conflicts = sorted(s for s, d in by_seq.items() if len(d) > 1)
    add("no_two_honest_replicas_commit_different_digests_at_one_sequence", not conflicts,
        f"conflicting sequences {conflicts}" if conflicts else "", safety=True)

    by_index: Dict[int, set] = {}
    for h, r in reps.items():
        by_index.setdefault(r["commit_index"], set()).add(r["application_hash"])
    diverged = sorted(i for i, hs in by_index.items() if len(hs) > 1)
    add("same_commit_index_means_same_application_state", not diverged,
        f"diverged at commit_index {diverged}" if diverged else "", safety=True)

    framed = sorted({f"{h}->{q}" for h, r in reps.items() for q in r["quarantined"] if q in honest})
    add("no_honest_replica_quarantined_by_an_honest_replica", not framed, ",".join(framed), safety=True)

    indexes = [r["commit_index"] for r in reps.values()]
    if "min_commit" in exp:
        add("honest_replicas_reach_expected_commit_index", bool(indexes) and min(indexes) >= exp["min_commit"],
            f"min {min(indexes) if indexes else None}, expected >= {exp['min_commit']}")
    if "max_commit" in exp:
        add("no_commit_without_quorum", bool(indexes) and max(indexes) <= exp["max_commit"],
            f"max {max(indexes) if indexes else None}, expected <= {exp['max_commit']}")
    if exp.get("converged"):
        same = len(set(indexes)) == 1 and len({r["application_hash"] for r in reps.values()}) == 1
        add("honest_replicas_converge", same, f"commit indexes {sorted(indexes)}")
    if exp.get("no_attack_commit") or exp.get("attacks_refused"):
        committed = {d for r in reps.values() for d in r["committed"].values()}
        hit = sorted(set(rec.get("attack_digests", [])) & committed)
        add("attack_digest_never_committed", not hit, ",".join(x[:12] for x in hit))
    if exp.get("attacks_refused"):
        inj = rec.get("injections", [])
        accepted = [i for i in inj if i.get("probe_accepted")]
        add("every_injected_message_refused_by_the_replica", bool(inj) and not accepted,
            f"{len(accepted)} of {len(inj)} accepted")

    if exp.get("faulty_replica_detects_divergence"):
        faulty = [b for b in rec.get("cluster", {}).get("byzantine", []) if b in rec["replicas"]]
        seen_div = [b for b in faulty if rec["replicas"][b]["counters"].get("state_divergence", 0) >= 1]
        add("corrupted_replica_detects_its_own_divergence", bool(faulty) and seen_div == faulty,
            f"corrupted {faulty}, detected by {seen_div}")

    safety_ok = all(c["ok"] for c in checks if c["safety"])
    result = "PASS" if all(c["ok"] for c in checks) else "FAIL"
    return {"result": result, "expected_result": expected, "as_expected": result == expected, "safety_ok": safety_ok,
            "min_honest_commit_index": min(indexes) if indexes else None,
            "requests_allowed": sum(1 for r in rec.get("requests", []) if r.get("decision") == "ALLOW"),
            "requests": len(rec.get("requests", [])),
            "injections": len(rec.get("injections", [])),
            "injections_refused": sum(1 for i in rec.get("injections", []) if not i.get("probe_accepted")),
            "checks": checks}


def read_trials(trials_path: Path) -> bytes:
    """The raw records; a .gz file is decompressed first, so the hash is always over the JSON lines."""
    raw = Path(trials_path).read_bytes()
    return gzip.decompress(raw) if str(trials_path).endswith(".gz") else raw


def summarize(trials_path: Path) -> Dict[str, Any]:
    raw = read_trials(trials_path)
    scenarios: Dict[str, Dict[str, Any]] = {}
    order: List[str] = []
    mismatches: List[str] = []
    seen = set()
    for n, line in enumerate(raw.decode().splitlines(), 1):
        if not line.strip():
            continue
        rec = json.loads(line)
        key = (rec["scenario_id"], rec["trial"])
        if key in seen:
            mismatches.append(f"line {n}: duplicate trial {key}")
            continue
        seen.add(key)
        ev = evaluate(rec)
        stored = rec.get("evaluation")
        if stored is not None and json.dumps(stored, sort_keys=True) != json.dumps(ev, sort_keys=True):
            mismatches.append(f"line {n}: stored evaluation of {key} differs from the recomputed one")
        sid = rec["scenario_id"]
        if sid not in scenarios:
            order.append(sid)
            scenarios[sid] = {"id": sid, "name": rec["scenario"], "designed_to_fail": bool(rec.get("designed_to_fail")),
                              "trials": 0, "PASS": 0, "FAIL": 0, "ERROR": 0, "as_expected": 0, "safety_violations": 0,
                              "trials_all_requests_allowed": 0, "requests": 0, "requests_allowed": 0,
                              "injections": 0, "injections_refused": 0, "failed_checks": {}, "not_as_expected_trials": []}
        s = scenarios[sid]
        s["trials"] += 1
        s[ev["result"]] += 1
        s["as_expected"] += int(ev["as_expected"])
        if not ev["as_expected"]:
            s["not_as_expected_trials"].append(rec["trial"])
        if ev["safety_ok"] is False:
            s["safety_violations"] += 1
        for k in ("requests", "requests_allowed", "injections", "injections_refused"):
            s[k] += ev.get(k) or 0
        if ev.get("requests") and ev["requests_allowed"] == ev["requests"]:
            s["trials_all_requests_allowed"] += 1
        for c in ev["checks"]:
            if not c["ok"]:
                s["failed_checks"][c["name"]] = s["failed_checks"].get(c["name"], 0) + 1
    rows = [scenarios[i] for i in order]
    core = [r for r in rows if not r["designed_to_fail"]]
    ctrl = [r for r in rows if r["designed_to_fail"]]

    def tot(rs, k):
        return sum(r[k] for r in rs)
    totals = {
        "scenarios": len(core), "trials": tot(core, "trials"), "PASS": tot(core, "PASS"), "FAIL": tot(core, "FAIL"),
        "ERROR": tot(core, "ERROR"), "safety_violations": tot(core, "safety_violations"),
        "must_fail_scenarios": len(ctrl), "must_fail_trials": tot(ctrl, "trials"), "must_fail_FAIL": tot(ctrl, "FAIL"),
        "must_fail_PASS": tot(ctrl, "PASS"), "must_fail_ERROR": tot(ctrl, "ERROR"),
        "must_fail_safety_violations": tot(ctrl, "safety_violations"),
        "all_trials": tot(rows, "trials"), "trials_as_expected": tot(rows, "as_expected"),
    }
    ok = totals["all_trials"] > 0 and totals["trials_as_expected"] == totals["all_trials"] and not mismatches
    return {"schema": SUMMARY_SCHEMA, "trials_sha256": hashlib.sha256(raw).hexdigest(), "trials_bytes": len(raw),
            "totals": totals, "campaign_verdict": "AS_EXPECTED" if ok else "NOT_AS_EXPECTED",
            "record_mismatches": mismatches, "scenarios": rows}


def check(trials_path: Path, summary_path: Path) -> List[str]:
    """Differences between the published summary and the one recomputed from the records."""
    mine = summarize(trials_path)
    theirs = json.loads(Path(summary_path).read_text())
    diffs = list(mine["record_mismatches"])
    for k in sorted(set(mine) | (set(theirs) - {"run"})):
        if json.dumps(mine.get(k), sort_keys=True) != json.dumps(theirs.get(k), sort_keys=True):
            diffs.append(f"summary field {k!r} differs: published {json.dumps(theirs.get(k), sort_keys=True)[:160]} "
                         f"recomputed {json.dumps(mine.get(k), sort_keys=True)[:160]}")
    return diffs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("trials")
    ap.add_argument("--check", metavar="SUMMARY_JSON")
    a = ap.parse_args()
    if a.check:
        diffs = check(Path(a.trials), Path(a.check))
        for d in diffs:
            print("MISMATCH " + d)
        print(f"summary recomputed from {a.trials}: {'MATCH' if not diffs else 'MISMATCH'}")
        return 1 if diffs else 0
    print(json.dumps(summarize(Path(a.trials)), indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
