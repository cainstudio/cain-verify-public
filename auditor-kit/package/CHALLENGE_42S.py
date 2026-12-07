#!/usr/bin/env python3
"""CAIN-42 42-Second Evidence Challenge: everything this kit can check, under one timer (stdlib only).

    python3 -I CHALLENGE_42S.py KIT.zip --trust-anchor B64 --expect-sha256 HEX [--online] [--out challenge.json]

Run it from the extracted kit directory, or anywhere, with KIT.zip being the downloaded release. Stages:
  1  initial evidence verdict on KIT.zip  (VERIFIER/cain42_verify.py, fresh `python3 -I` process)
  2  self-consistency gate: every file of THIS extracted kit must byte-match the manifest just verified;
     otherwise nothing else from the extraction is executed
  3  adversarial verifier suite: regenerate 51 fixtures, prove byte-reproducibility, run all + replay checks
  4  AI-review validator suite: 23 review fixtures, exact rule-family matching
  5  (--online) read-only probe of cainstudio.online, mcpgate.online, clawx.click
PASS_42S requires stages 1-4 (and 5 if requested) to pass and total wall time <= 42 s.

What a PASS_42S means: the release is the signed, complete, consistent, fresh set of bytes; the verifier rejects
every attack in the fixture set; the AI-review validator rejects every bad review in its set; (online) the three
sites serve the same kit and status. What it does NOT mean: that CAIN-42's security, consensus or enforcement
claims are true, that anyone independent reviewed them, or that the platform is production ready. No 42-second
procedure can establish those; FULL_AUDIT_RUNBOOK.md is how you test them.
"""
import argparse, hashlib, io, json, os, subprocess, sys, time, zipfile
from datetime import datetime, timezone

sys.dont_write_bytecode = True  # never add __pycache__ to the extracted kit the auditor is inspecting
KIT = os.path.dirname(os.path.abspath(__file__))


def run(cmd, timeout=120):
    t = time.perf_counter()
    p = subprocess.run([sys.executable, "-I", "-B"] + cmd, capture_output=True, text=True, timeout=timeout, cwd=KIT)
    return p, round(time.perf_counter() - t, 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archive"); ap.add_argument("--trust-anchor", required=True); ap.add_argument("--expect-sha256", required=True)
    ap.add_argument("--expect-version"); ap.add_argument("--online", action="store_true"); ap.add_argument("--now")
    ap.add_argument("--budget", type=float, default=42.0); ap.add_argument("--out")
    a = ap.parse_args()
    archive = os.path.abspath(a.archive)
    T0 = time.perf_counter()
    stages, ok_all = [], True

    def stage(name, ok, seconds, detail):
        nonlocal ok_all
        ok_all &= bool(ok)
        stages.append({"stage": name, "ok": bool(ok), "seconds": seconds, "detail": detail})
        print(f"[{'PASS' if ok else 'FAIL'}] {name:<34} {seconds:>7.3f}s  {json.dumps(detail)[:110]}", flush=True)

    # 1 initial verdict
    cmd = ["VERIFIER/cain42_verify.py", archive, "--trust-anchor", a.trust_anchor, "--expect-sha256", a.expect_sha256]
    cmd += ["--expect-version", a.expect_version] if a.expect_version else []
    cmd += ["--now", a.now] if a.now else []
    p, dt = run(cmd)
    try:
        res = json.loads(p.stdout)
    except Exception:
        res = {"verdict": f"UNPARSEABLE(exit={p.returncode})", "counts": {}, "checks": []}
    v_ok = res["verdict"] in ("PASS_INTEGRITY", "PASS_INTEGRITY_WITH_WARNINGS")
    warns = [c["id"] for c in res.get("checks", []) if c["status"] == "WARN"]
    stage("1 initial evidence verdict", v_ok, dt, {"verdict": res["verdict"], "counts": res.get("counts"), "warnings": warns})
    if not v_ok:
        return finish(a, archive, stages, False, T0, res)
    # 2 the code about to run must be the code that was just verified
    t = time.perf_counter()
    z = zipfile.ZipFile(io.BytesIO(open(archive, "rb").read()))
    root = z.namelist()[0].split("/")[0]
    manifest = json.loads(z.read(f"{root}/RELEASE_MANIFEST.json"))
    mism = []
    for e in manifest["files"]:
        lp = os.path.join(KIT, *e["path"].split("/"))
        if not os.path.isfile(lp) or hashlib.sha256(open(lp, "rb").read()).hexdigest() != e["sha256"]:
            mism.append(e["path"])
    stage("2 extracted kit == verified bytes", not mism, round(time.perf_counter() - t, 3),
          {"files_checked": len(manifest["files"]), "mismatched": mism[:10]})
    if mism:
        return finish(a, archive, stages, False, T0, res)
    # 3 adversarial verifier suite
    p, dt = run(["TESTS/run_fixture_suite.py", "--regenerate", "--out", os.devnull], timeout=300)
    last = (p.stdout.strip().splitlines() or [""])[-1]
    stage("3 adversarial verifier suite", p.returncode == 0, dt, last)
    # 4 AI review validator suite
    p, dt = run(["TESTS/run_ai_review_suite.py"], timeout=300)
    last = (p.stdout.strip().splitlines() or [""])[-1]
    stage("4 AI-review validator suite", p.returncode == 0, dt, last)
    # 5 online
    if a.online:
        import tempfile
        pj = os.path.join(tempfile.mkdtemp(), "probe.json")
        p, dt = run(["PLATFORM_AUDIT/site_probe.py", "--version", manifest["kit_version"], "--out", pj], timeout=300)
        try:
            pr = json.load(open(pj))
            ok5 = pr["release_consistent"] and p.returncode == 0
            detail = {"release_checks_failed": pr["failed_checks"], "platform_findings": pr["platform_findings"]}
        except Exception:
            ok5, detail = False, {"error": (p.stdout + p.stderr)[-300:]}
        stage("5 three-site release consistency", ok5, dt, detail)
        if ok5 and detail["platform_findings"]:
            print(f"       PLATFORM FINDINGS (true, reported, not release defects): {detail['platform_findings']}")
    return finish(a, archive, stages, ok_all, T0, res)


def finish(a, archive, stages, ok_all, T0, res):
    total = round(time.perf_counter() - T0, 3)
    within = total <= a.budget
    verdict = "PASS_42S" if ok_all and within else ("PASS_OVER_BUDGET" if ok_all else "FAIL")
    out = {"schema": "cain42.auditor_kit.challenge_42s.v1",
           "run_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "archive_sha256": hashlib.sha256(open(archive, "rb").read()).hexdigest(),
           "release": res.get("release"), "online": a.online, "budget_seconds": a.budget, "total_seconds": total,
           "verdict": verdict, "stages": stages,
           "establishes": "integrity/authenticity (relative to YOUR anchor), completeness, consistency and freshness of the "
                          "release; verifier and AI-review validator behaviour on their adversarial sets; (online) "
                          "three-site release consistency",
           "does_not_establish": "truth of CAIN-42 security/consensus/enforcement claims; independent review; platform "
                                 "production readiness (platform status recorded in the package: "
                                 f"{res.get('platform_status_as_recorded_in_package')})"}
    print("-" * 72)
    print(f"CHALLENGE VERDICT: {verdict}   total {total}s (budget {a.budget}s)")
    print("Platform production readiness is NOT decided here.", out["does_not_establish"].split("(")[-1].rstrip(")"))
    if a.out:
        open(a.out, "w").write(json.dumps(out, indent=1, default=str) + "\n")
    return 0 if verdict == "PASS_42S" else 1


if __name__ == "__main__":
    sys.exit(main())
