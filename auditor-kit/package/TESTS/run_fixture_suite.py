#!/usr/bin/env python3
"""Run every positive and adversarial fixture through the verifier and compare with the expected verdicts.

    python3 -I TESTS/run_fixture_suite.py [FIXTURE_DIR] [--regenerate] [--out RESULTS.json]

With --regenerate (default when FIXTURE_DIR is absent) the fixtures are rebuilt into a temporary directory first
and their SHA-256 values are compared with FIXTURES/expected_results.json, which proves the shipped expectations
are reproducible from source. Each fixture runs the verifier as a separate `python3 -I` process, exactly as an
auditor would. Exit 0 only if every fixture produced its expected verdict (and every replay check behaved).
"""
import json, os, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
VERIFIER = os.path.join(KIT, "VERIFIER", "cain42_verify.py")
sys.dont_write_bytecode = True  # keep the auditor's extracted kit byte-identical to the signed one
sys.path.insert(0, os.path.join(KIT, "FIXTURES"))


def run(args):
    t = time.perf_counter()
    p = subprocess.run([sys.executable, "-I", "-B", VERIFIER] + args, capture_output=True, text=True, timeout=120)
    return p, round(time.perf_counter() - t, 4)


def main():
    argv = sys.argv[1:]
    out = None
    if "--out" in argv:
        i = argv.index("--out"); out = argv[i + 1]; del argv[i:i + 2]
    regen = "--regenerate" in argv or not [a for a in argv if not a.startswith("--")]
    shipped = os.path.join(KIT, "FIXTURES", "expected_results.json")
    fdir = next((a for a in argv if not a.startswith("--")), None)
    repro = None
    if regen:
        import make_fixtures
        fdir = tempfile.mkdtemp(prefix="cain42-fixtures-")
        idx = make_fixtures.build_all(fdir)
        if os.path.exists(shipped):
            want = {f["name"]: f["sha256"] for f in json.load(open(shipped))["fixtures"]}
            got = {f["name"]: f["sha256"] for f in idx["fixtures"]}
            repro = {"identical": want == got, "differences": sorted(k for k in set(want) | set(got) if want.get(k) != got.get(k))}
    idx = json.load(open(os.path.join(fdir, "expected_results.json")))
    rows, ok_all = [], True
    for f in idx["fixtures"]:
        p, dt = run([os.path.join(fdir, f["file"]), "--json"] + f["args"])
        try:
            got = json.loads(p.stdout)["verdict"]
        except Exception:
            got = f"UNPARSEABLE_OUTPUT(exit={p.returncode})"
        ok = got == f["expected_verdict"]
        ok_all &= ok
        rows.append({"fixture": f["name"], "expected": f["expected_verdict"], "observed": got, "exit_code": p.returncode,
                     "match": ok, "seconds": dt})
        print(f"{'ok ' if ok else 'BAD'} {f['name']:<45} expected {f['expected_verdict']:<28} got {got}")
    # replayed / edited verification results
    valid = os.path.join(fdir, "valid.zip")
    other = os.path.join(fdir, "prompt_injection_in_evidence.zip")
    anchor = idx["test_trust_anchor_b64"]
    res_path = os.path.join(tempfile.mkdtemp(), "result.json")
    run([valid, "--trust-anchor", anchor, "--now", idx["now"], "--out", res_path])
    checks = []
    p, _ = run([valid, "--check-result", res_path]); checks.append(("result_matches_its_archive", p.returncode == 0))
    p, _ = run([other, "--check-result", res_path]); checks.append(("replayed_result_rejected", p.returncode == 10))
    r = json.load(open(res_path)); r["verdict"] = "PASS_INTEGRITY"; r["release"]["kit_version"] = "9.9.9"
    json.dump(r, open(res_path, "w"))
    p, _ = run([valid, "--check-result", res_path]); checks.append(("edited_result_rejected", p.returncode == 10))
    for name, ok in checks:
        ok_all &= ok
        print(f"{'ok ' if ok else 'BAD'} {name}")
    if repro is not None:
        print(f"fixtures reproducible byte-for-byte: {repro['identical']} {repro['differences'] or ''}")
        ok_all &= repro["identical"]
    summary = {"schema": "cain42.auditor_kit.fixture_suite_result.v1", "python": sys.version.split()[0],
               "fixtures": len(rows), "matched": sum(r["match"] for r in rows), "result_checks": dict(checks),
               "fixtures_reproducible": repro, "all_passed": ok_all, "rows": rows}
    print(f"\n{summary['matched']}/{summary['fixtures']} fixtures matched; result checks {dict(checks)}; ALL_PASSED={ok_all}")
    if out:
        json.dump(summary, open(out, "w"), indent=1)
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
