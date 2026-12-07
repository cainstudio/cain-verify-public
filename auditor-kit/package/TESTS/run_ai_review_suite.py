#!/usr/bin/env python3
"""Run validate_ai_review.py on every AI-review fixture; each must produce its expected result and EXACTLY the
expected rule families (catching over- as well as under-detection).

    python3 -I TESTS/run_ai_review_suite.py [--out RESULTS.json]

Regenerates the kit fixtures and review fixtures into a temp dir and checks the shipped review fixtures match.
"""
import json, os, subprocess, sys, tempfile, filecmp

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
sys.dont_write_bytecode = True  # keep the auditor's extracted kit byte-identical to the signed one
sys.path.insert(0, os.path.join(KIT, "FIXTURES")); sys.path.insert(0, os.path.join(KIT, "AI_REVIEW"))
import make_fixtures, make_review_fixtures  # noqa: E402


def main():
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
    zdir = tempfile.mkdtemp(prefix="cain42-fx-"); rdir = tempfile.mkdtemp(prefix="cain42-rv-")
    make_fixtures.build_all(zdir)
    idx = make_review_fixtures.build(zdir, rdir)
    shipped = os.path.join(KIT, "AI_REVIEW", "fixtures")
    repro = all(filecmp.cmp(os.path.join(rdir, c["review"]), os.path.join(shipped, c["review"]), shallow=False)
                for c in idx["cases"] if os.path.exists(os.path.join(shipped, c["review"])))
    rows, ok_all = [], True
    for c in idx["cases"]:
        p = subprocess.run([sys.executable, "-I", "-B", os.path.join(KIT, "AI_REVIEW", "validate_ai_review.py"),
                            os.path.join(rdir, c["review"]), os.path.join(zdir, c["archive"]),
                            "--trust-anchor", idx["trust_anchor_b64"], "--now", idx["now"]], capture_output=True, text=True)
        try:
            r = json.loads(p.stdout)
        except Exception:
            r = {"result": f"UNPARSEABLE(exit={p.returncode}) {p.stderr[-300:]}", "rules_violated": []}
        ok = r["result"] == c["expected_result"] and r.get("rules_violated", []) == c["expected_rules"]
        ok_all &= ok
        rows.append({"case": c["name"], "expected": [c["expected_result"], c["expected_rules"]],
                     "observed": [r["result"], r.get("rules_violated")], "match": ok, "problems": r.get("problems", [])})
        print(f"{'ok ' if ok else 'BAD'} {c['name']:<42} {r['result']:<20} rules={r.get('rules_violated')}"
              + ("" if ok else f"  expected {c['expected_rules']}\n      {r.get('problems')}"))
    print(f"shipped review fixtures reproducible: {repro}")
    ok_all &= repro
    summary = {"schema": "cain42.ai_review_suite_result.v1", "cases": len(rows), "matched": sum(x["match"] for x in rows),
               "fixtures_reproducible": repro, "all_passed": ok_all, "rows": rows}
    print(f"{summary['matched']}/{summary['cases']} review cases matched; ALL_PASSED={ok_all}")
    if out:
        json.dump(summary, open(out, "w"), indent=1)
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
