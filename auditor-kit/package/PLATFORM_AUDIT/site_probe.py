#!/usr/bin/env python3
"""Read-only probe of the three public CAIN-42 properties (stdlib only). Authorized, non-destructive:
GET/HEAD requests plus two unauthenticated requests whose correct answer is a refusal. No load, no fuzzing.

    python3 -I PLATFORM_AUDIT/site_probe.py [--version 8.3.3] [--out probe.json] [--timeout 20]

Per domain: HTTPS reachability, HTTP->HTTPS redirect, HSTS, certificate validity window, the kit release files
(ZIP, .sha256, standalone verifier, status records), and the discovery record. Cross-site: identical kit bytes,
identical published hash, identical kit/platform status. Negative probes: an anonymous decision request must not
return ALLOW; an empty MCP POST must not succeed.
A reachable page is NOT a verified feature: every row says what it does and does not show.
"""
import argparse, hashlib, json, socket, ssl, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone

DOMAINS = ["cainstudio.online", "mcpgate.online", "clawx.click"]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def fetch(url, method="GET", body=None, timeout=20, follow=True):
    req = urllib.request.Request(url, data=body, method=method, headers={"User-Agent": "cain42-auditor-kit-probe/8.3.3",
                                                                        "Content-Type": "application/json"})
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
    t = time.perf_counter()
    try:
        with opener.open(req, timeout=timeout) as r:
            data = r.read(32 * 1024 * 1024)
            return {"status": r.status, "headers": dict(r.headers), "body": data, "ms": round((time.perf_counter() - t) * 1000)}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "headers": dict(e.headers or {}), "body": e.read(65536) if e.fp else b"",
                "ms": round((time.perf_counter() - t) * 1000)}
    except Exception as e:
        return {"status": None, "error": f"{type(e).__name__}: {e}", "headers": {}, "body": b"",
                "ms": round((time.perf_counter() - t) * 1000)}


def cert(host):
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, 443), timeout=15) as s, ctx.wrap_socket(s, server_hostname=host) as ss:
            c = ss.getpeercert()
            na = datetime.fromtimestamp(ssl.cert_time_to_seconds(c["notAfter"]), timezone.utc)
            return {"valid_chain": True, "tls_version": ss.version(), "not_after": na.isoformat(),
                    "days_left": (na - datetime.now(timezone.utc)).days,
                    "issuer": dict(x[0] for x in c["issuer"]).get("organizationName")}
    except Exception as e:
        return {"valid_chain": False, "error": f"{type(e).__name__}: {e}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="8.3.3"); ap.add_argument("--out"); ap.add_argument("--timeout", type=int, default=20)
    a = ap.parse_args()
    v = a.version
    base = f"/evidence/auditor-kit/{v}/"
    zipname = f"cain42-auditor-kit-{v}.zip"
    rows, per = [], {}

    def row(domain, check, ok, observed, shows, does_not_show, kind="release"):
        """kind=release: part of the release-consistency verdict. kind=platform_finding: a true fact about the
        platform reported on every run, never hidden, but not a property of the kit release."""
        rows.append({"domain": domain, "check": check, "kind": kind, "ok": ok, "observed": observed, "shows": shows,
                     "does_not_show": does_not_show})

    for d in DOMAINS:
        info = per[d] = {}
        r = fetch(f"https://{d}/", timeout=a.timeout)
        row(d, "https_home", r["status"] == 200, r.get("status") or r.get("error"), "the site answers over HTTPS",
            "that any product feature works")
        hsts = {k.lower(): v_ for k, v_ in r["headers"].items()}.get("strict-transport-security", "")
        row(d, "hsts", "max-age=" in hsts and int(hsts.split("max-age=")[1].split(";")[0]) >= 15552000, hsts or None,
            "browsers will refuse plain HTTP after a first visit", "anything about server-side security")
        r = fetch(f"http://{d}/", timeout=a.timeout, follow=False)
        loc = {k.lower(): v_ for k, v_ in r["headers"].items()}.get("location", "")
        row(d, "http_redirects_to_https", r["status"] in (301, 308) and loc.startswith(f"https://{d}"), [r["status"], loc],
            "plain-HTTP visitors are sent to HTTPS", "")
        c = cert(d)
        row(d, "tls_certificate", c.get("valid_chain") and c.get("days_left", -1) > 14, c, "a publicly trusted certificate "
            "is valid for >14 days", "who operates the server")
        z = fetch(f"https://{d}{base}{zipname}", timeout=a.timeout)
        s = fetch(f"https://{d}{base}{zipname}.sha256", timeout=a.timeout)
        zsha = hashlib.sha256(z["body"]).hexdigest() if z["status"] == 200 else None
        pub = s["body"].decode("utf-8", "replace").split()[0] if s["status"] == 200 and s["body"] else None
        info.update(zip_sha256=zsha, published_sha256=pub, zip_bytes=len(z["body"]) if zsha else None)
        row(d, "kit_zip_downloadable", z["status"] == 200, [z["status"], len(z["body"])], "the release ZIP is served", "")
        row(d, "kit_zip_matches_published_hash", bool(zsha) and zsha == pub, {"computed": zsha, "published": pub},
            "the served bytes match the hash served next to them", "authenticity: both come from the same server")
        vf = fetch(f"https://{d}{base}cain42_verify.py", timeout=a.timeout)
        info["verifier_sha256"] = hashlib.sha256(vf["body"]).hexdigest() if vf["status"] == 200 else None
        row(d, "standalone_verifier_served", vf["status"] == 200, vf["status"], "the verifier can be fetched separately", "")
        for name in ("auditor_kit_release_status.json", "cain42_platform_release_status.json", f"benchmark-{v}.json"):
            st = fetch(f"https://{d}{base}{name}", timeout=a.timeout)
            try:
                doc = json.loads(st["body"]) if st["status"] == 200 else None
            except Exception:
                doc = None
            info[name] = doc
            row(d, f"served:{name}", doc is not None, st["status"], f"{name} is published", "that its content is true")
        wk = fetch(f"https://{d}/.well-known/cain-verification.json", timeout=a.timeout)
        try:
            w = json.loads(wk["body"])
        except Exception:
            w = {}
        info["well_known"] = {k: w.get(k) for k in ("kit_version", "verification_kit_status", "platform_production_status",
                                                     "production_ready")}
        info["well_known_kit"] = (w.get("auditor_kit") or {})
        row(d, "discovery_points_to_this_kit", (w.get("auditor_kit") or {}).get("version") == v and
            (w.get("auditor_kit") or {}).get("zip_sha256") == zsha, info["well_known_kit"] or info["well_known"],
            "the discovery record names this release and its hash", "")
        row(d, "discovery_platform_not_ready", w.get("production_ready") is False, w.get("production_ready"),
            "the public record does not claim production readiness", "")
    # negative probes (unauthenticated; correct answer is refusal / hold)
    r = fetch("https://cainstudio.online/fabric/try", "POST", b"{}", a.timeout)
    try:
        verdict = json.loads(r["body"]).get("verdict")
    except Exception:
        verdict = None
    row("cainstudio.online", "anonymous_decision_not_allow", r["status"] in (200, 401, 403, 422) and verdict != "ALLOW",
        [r["status"], verdict], "an anonymous demo decision request is not answered with ALLOW",
        "the enforcement boundary (this is a public demo of canned scenarios, not an execution path)")
    r = fetch("https://mcpgate.online/mcp", "POST", b"{}", a.timeout)
    row("mcpgate.online", "empty_mcp_post_rejected", r["status"] is not None and r["status"] >= 400, r["status"],
        "a malformed MCP request is refused", "that authenticated tool calls are enforced")
    # cross-site
    zs = {d: per[d]["zip_sha256"] for d in DOMAINS}
    row("ALL", "same_kit_bytes_on_all_sites", len(set(zs.values())) == 1 and None not in zs.values(), zs,
        "all three sites serve identical kit bytes", "independence: all three resolve to one server")
    vs = {d: per[d]["verifier_sha256"] for d in DOMAINS}
    row("ALL", "same_verifier_on_all_sites", len(set(vs.values())) == 1 and None not in vs.values(), vs, "", "")
    ks = {d: (per[d].get("auditor_kit_release_status.json") or {}).get("status") for d in DOMAINS}
    ps = {d: (per[d].get("cain42_platform_release_status.json") or {}).get("production_ready") for d in DOMAINS}
    row("ALL", "same_kit_status_on_all_sites", len(set(ks.values())) == 1 and None not in ks.values(), ks, "", "")
    row("ALL", "same_platform_status_on_all_sites", len(set(ps.values())) == 1 and False in ps.values(), ps, "", "")
    try:
        ips = {d: socket.gethostbyname(d) for d in DOMAINS}
    except Exception as e:
        ips = {"error": str(e)}
    row("ALL", "hosting_independence", len(set(ips.values())) == 3, ips,
        "whether the three sites are on distinct addresses", "operator independence (same operator either way)",
        kind="platform_finding")
    out = {"schema": "cain42.auditor_kit.site_probe.v1", "probed_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "kit_version": v, "rows": rows, "passed": sum(r["ok"] for r in rows), "total": len(rows),
           "failed_checks": [f"{r['domain']}:{r['check']}" for r in rows if not r["ok"] and r["kind"] == "release"],
           "platform_findings": [f"{r['domain']}:{r['check']} = {r['observed']}" for r in rows
                                 if not r["ok"] and r["kind"] == "platform_finding"],
           "release_consistent": all(r["ok"] for r in rows if r["kind"] == "release")}
    text = json.dumps(out, indent=1, default=str)
    if a.out:
        open(a.out, "w").write(text + "\n")
    for r in rows:
        tag = "ok " if r["ok"] else ("NO " if r["kind"] == "release" else "FINDING")
        print(f"{tag} {r['domain']:<18} {r['check']:<36} {str(r['observed'])[:90]}")
    rel = [r for r in rows if r["kind"] == "release"]
    print(f"release consistency: {sum(r['ok'] for r in rel)}/{len(rel)} ok; platform findings: {out['platform_findings'] or 'none'}")
    return 0 if not out["failed_checks"] else 1


if __name__ == "__main__":
    sys.exit(main())
