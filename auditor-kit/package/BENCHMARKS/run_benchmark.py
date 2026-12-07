#!/usr/bin/env python3
"""Benchmark the 42-Second Initial Evidence Verdict (stdlib only).

    python3 -I BENCHMARKS/run_benchmark.py KIT.zip --trust-anchor B64 --expect-sha256 HEX [--expect-version V]
        [--runs 30] [--verifier PATH] [--isolate-network] [--cold] [--expected-verdict V] [--threshold 42] [--out F.json]

Every run is a fresh `python3 -I` process (no warm interpreter), timed from process start to exit, including
interpreter start-up, reading the ZIP, and every check. Nothing is excluded: failed or slow runs count.
--isolate-network  run each verification inside a new network namespace (`unshare -rn`, Linux, unprivileged);
                   the harness first proves isolation by showing an outbound connect fails inside it.
--cold             before each run, evict the ZIP and verifier from the page cache with posix_fadvise(DONTNEED)
                   (the Python interpreter and stdlib stay cached; this is recorded as "partially cold").
PASS iff every run exits with the expected verdict and wall time <= threshold.
"""
import argparse, hashlib, json, os, platform, shutil, statistics, subprocess, sys, time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))


def utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def env():
    cpu = mem = fs = "unknown"
    try:
        cpu = next(l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name"))
    except Exception:
        cpu = platform.processor() or "unknown"
    try:
        mem = next(l.split(":", 1)[1].strip() for l in open("/proc/meminfo") if l.startswith("MemTotal"))
    except Exception as exc:
        mem = f"unknown ({exc})"
    try:
        best = ""
        cwd = os.path.realpath(os.getcwd())
        for l in open("/proc/mounts"):
            dev, mnt, typ = l.split()[:3]
            if cwd.startswith(mnt) and len(mnt) > len(best):
                best, fs = mnt, typ
    except Exception as exc:
        fs = f"unknown ({exc})"
    return {"cpu": cpu, "logical_cpus": os.cpu_count(), "memory": mem, "os": platform.platform(),
            "python": sys.version.split()[0], "python_executable": sys.executable, "filesystem": fs,
            "hostname_sha256": hashlib.sha256(platform.node().encode()).hexdigest()[:16]}


def evict(paths):
    for p in paths:
        try:
            fd = os.open(p, os.O_RDONLY)
            os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
            os.close(fd)
        except Exception:
            return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archive"); ap.add_argument("--trust-anchor", required=True); ap.add_argument("--expect-sha256", required=True)
    ap.add_argument("--expect-version"); ap.add_argument("--runs", type=int, default=30)
    ap.add_argument("--verifier", default=os.path.join(HERE, "..", "VERIFIER", "cain42_verify.py"))
    ap.add_argument("--isolate-network", action="store_true"); ap.add_argument("--cold", action="store_true")
    ap.add_argument("--expected-verdict", default=None); ap.add_argument("--threshold", type=float, default=42.0)
    ap.add_argument("--now"); ap.add_argument("--out")
    a = ap.parse_args()
    verifier = os.path.realpath(a.verifier)
    cmd = [sys.executable, "-I", verifier, a.archive, "--trust-anchor", a.trust_anchor, "--expect-sha256", a.expect_sha256]
    if a.expect_version:
        cmd += ["--expect-version", a.expect_version]
    if a.now:
        cmd += ["--now", a.now]
    isolation = {"requested": a.isolate_network, "effective": False, "proof": None}
    prefix = []
    if a.isolate_network:
        if not shutil.which("unshare"):
            sys.exit("--isolate-network needs util-linux unshare")
        prefix = ["unshare", "-rn"]
        probe = subprocess.run(prefix + [sys.executable, "-I", "-c",
                               "import socket\ntry:\n socket.create_connection(('1.1.1.1',443),timeout=3);print('CONNECTED')\n"
                               "except OSError as e:\n print('BLOCKED',type(e).__name__,e.errno)"], capture_output=True, text=True)
        isolation["proof"] = (probe.stdout or probe.stderr).strip()
        isolation["effective"] = probe.stdout.startswith("BLOCKED")
        if not isolation["effective"]:
            sys.exit(f"network isolation could not be proven: {isolation['proof']}")
    rows = []
    for i in range(a.runs):
        evicted = evict([a.archive, verifier]) if a.cold else None
        start = utc(); t0 = time.perf_counter()
        p = subprocess.run(prefix + cmd, capture_output=True, text=True, timeout=600)
        dt = time.perf_counter() - t0; end = utc()
        try:
            r = json.loads(p.stdout)
            verdict, inner = r["verdict"], r["elapsed_seconds"]
            valid_output = (r["schema"] == "cain42.auditor_kit.verdict.v1" and r["exit_code"] == p.returncode
                            and r["input"]["archive_sha256"] == a.expect_sha256 and bool(r["does_not_prove"]))
        except Exception:
            verdict, inner, valid_output = f"UNPARSEABLE(exit={p.returncode})", None, False
        rows.append({"run": i + 1, "start_utc": start, "finish_utc": end, "wall_seconds": round(dt, 4),
                     "verifier_internal_seconds": inner, "exit_code": p.returncode, "verdict": verdict,
                     "output_valid": valid_output, "cache_evicted": evicted})
    walls = sorted(r["wall_seconds"] for r in rows)
    expected = a.expected_verdict or rows[0]["verdict"]
    failures = [r["run"] for r in rows if r["verdict"] != expected or not r["output_valid"] or r["wall_seconds"] > a.threshold]
    p95 = walls[max(0, int(round(0.95 * len(walls))) - 1)]
    res = {
        "schema": "cain42.auditor_kit.benchmark.v1", "generated_at_utc": utc(),
        "scope": "42-Second Initial Evidence Verdict only (integrity/authenticity/consistency/freshness). Not an audit.",
        "archive": os.path.basename(a.archive), "archive_sha256": sha(a.archive), "verifier_sha256": sha(verifier),
        "command": " ".join(prefix + cmd), "runs": a.runs, "network": isolation,
        "cache_state": "partially cold (ZIP + verifier evicted; interpreter cached)" if a.cold else "warm page cache, fresh process",
        "environment": env(), "expected_verdict": expected, "threshold_seconds": a.threshold,
        "stats_wall_seconds": {"min": walls[0], "median": round(statistics.median(walls), 4), "p95": p95, "max": walls[-1],
                               "mean": round(statistics.mean(walls), 4)},
        "failure_count": len(failures), "failed_runs": failures,
        "target_met": not failures and len(rows) >= 30,
        "target_rule": "every run (>=30) produced the expected verdict with valid output in <= threshold seconds; no run excluded",
        "raw_runs": rows,
    }
    text = json.dumps(res, indent=1)
    if a.out:
        open(a.out, "w").write(text + "\n")
    print(json.dumps({k: res[k] for k in ("archive_sha256", "runs", "cache_state", "network", "expected_verdict",
                                           "stats_wall_seconds", "failure_count", "target_met")}, indent=1))
    return 0 if res["target_met"] else 1


if __name__ == "__main__":
    sys.exit(main())
