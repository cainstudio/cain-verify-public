#!/usr/bin/env python3
"""KSR-92 standalone offline verifier. Imports NO CAIN code.

Recomputes from the published raw data: the salt commitment, every per-seed primary metric, every paired
test (Student t, Holm), every decision class, the reliability check, the operator-orbit analysis under all
four symmetry groups (orbits are rebuilt from scratch on 5x5 tables), and the final verdicts. Checks the
manifest hashes and Merkle root.

usage: python3 -I verify_ksr92_offline.py [bundle_dir]
"""
import hashlib, itertools, json, sys
from pathlib import Path
import math

ALPHA = 0.05
POWER_Z = 0.8416212335729143
Z975 = 1.959963984540054


def _betacf(a, b, x):
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c if abs(c) > 1e-300 else 1e300
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c if abs(c) > 1e-300 else 1e300
        de = d * c
        h *= de
        if abs(de - 1.0) < 1e-14:
            break
    return h


def betainc(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1 - x) / b


def t_sf2(t, df):
    """two-sided p-value of Student t."""
    return betainc(df / 2.0, 0.5, df / (df + t * t))


def t_quantile975(df):
    lo, hi = 0.0, 50.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if t_sf2(mid, df) > 0.05:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def paired(diffs, sesoi):
    """diffs = control - treatment (positive favours treatment, lower cost is better)."""
    n = len(diffs)
    m = sum(diffs) / n
    sd = (sum((d - m) ** 2 for d in diffs) / (n - 1)) ** 0.5 if n > 1 else 0.0
    if sd == 0:
        p = 0.0 if m != 0 else 1.0
        lo = hi = m
        mde = 0.0
    else:
        se = sd / n ** 0.5
        t = m / se
        p = t_sf2(abs(t), n - 1)
        tq = t_quantile975(n - 1)
        lo, hi = m - tq * se, m + tq * se
        mde = (Z975 + POWER_Z) * se
    return {"n": n, "mean": round(m, 6), "sd": round(sd, 6), "ci95": [round(lo, 6), round(hi, 6)],
            "p": round(p, 8), "mde80": round(mde, 6), "sesoi": sesoi,
            "n_required_80": (math.ceil(((Z975 + POWER_Z) * sd / sesoi) ** 2) if sd > 0 else n)}


def classify(r, p_adj):
    """RSD-1 decision classes on a Holm-adjusted p."""
    if r["sd"] == 0 and r["mean"] == 0:
        return "IDENTICAL"
    sig = p_adj < ALPHA
    if sig and r["mean"] > 0 and r["mean"] >= r["sesoi"]:
        return "CONFIRMED"
    if sig and r["mean"] > 0:
        return "SIGNIFICANT_BELOW_SESOI"
    if sig and r["mean"] < 0:
        return "NEGATIVE"
    if r["mde80"] <= r["sesoi"]:
        return "INFORMATIVE_NULL"
    return "UNDERPOWERED"


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj = [0.0] * len(ps)
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = run
    return adj


STATUS = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED"
SKIP = {"MANIFEST.sha256", "MERKLE_ROOT.txt", "VERIFICATION_RESULTS.json", "KSR92_OMEGA_SEAL.json"}
P = 5


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def merkle(hs):
    lv = list(hs)
    if not lv:
        return hashlib.sha256(b"").hexdigest()
    while len(lv) > 1:
        if len(lv) % 2:
            lv.append(lv[-1])
        lv = [hashlib.sha256((lv[i] + lv[i + 1]).encode()).hexdigest() for i in range(0, len(lv), 2)]
    return lv[0]


def penalised(rows, fams=None):
    rs = [r for r in rows if fams is None or r["family"] in fams]
    return sum(r["norm_cost"] + (1.0 if r["false_id"] else 0.0) for r in rs) / len(rs)


def seed_metric(lin, gens, fams=None):
    return penalised([r for g in lin["gens"] if g["gen"] in gens for r in g["heldout"]], fams)


# ---- orbits rebuilt from scratch
def table(c):
    return tuple((c[0] + c[1] * a + c[2] * b + c[3] * a * b + c[4] * a * a + c[5] * b * b) % P for a in range(P) for b in range(P))


def in_map(f):
    return [f(a, b)[0] * P + f(a, b)[1] for a in range(P) for b in range(P)]


IN = {"scale_a": in_map(lambda a, b: ((2 * a) % P, b)), "shift_a": in_map(lambda a, b: ((a + 1) % P, b)),
      "scale_b": in_map(lambda a, b: (a, (2 * b) % P)), "shift_b": in_map(lambda a, b: (a, (b + 1) % P)),
      "swap": in_map(lambda a, b: (b, a)), "shear": in_map(lambda a, b: ((a + b) % P, b))}
OUT = {"out_scale": lambda y: (2 * y) % P, "out_shift": lambda y: (y + 1) % P}
GROUPS = {"G0_identity": ([], []), "G1_output_affine": ([], ["out_scale", "out_shift"]),
          "G2_separate_affine_swap_output": (["scale_a", "shift_a", "scale_b", "shift_b", "swap"], ["out_scale", "out_shift"]),
          "G3_AGL2_output": (["scale_a", "shift_a", "scale_b", "shift_b", "swap", "shear"], ["out_scale", "out_shift"])}


def labels(g):
    keys = sorted({table(c) for c in itertools.product(range(P), repeat=6)})
    idx = {t: i for i, t in enumerate(keys)}
    par = list(range(len(keys)))

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    ins, outs = GROUPS[g]
    for t in keys:
        for u in [tuple(t[j] for j in IN[k]) for k in ins] + [tuple(OUT[k](v) for v in t) for k in outs]:
            a, b = find(idx[t]), find(idx[u])
            if a != b:
                par[a] = b
    return {t: find(idx[t]) for t in keys}, len({find(i) for i in range(len(keys))})


def tup(s):
    return tuple(int(ch) for ch in s)


def verify(base):
    c = []

    def check(n, ok, d=""):
        c.append({"check": n, "ok": bool(ok), "detail": str(d)[:300]})
    lines = (base / "MANIFEST.sha256").read_text().strip().splitlines()
    listed, ds, bad = set(), [], []
    for line in lines:
        dg, rel = line.split("  ", 1)
        listed.add(rel)
        ds.append(dg)
        if not (base / rel).is_file() or sha(base / rel) != dg:
            bad.append(rel)
    present = {str(p.relative_to(base)) for p in base.rglob("*") if p.is_file()} - SKIP
    check("manifest_hashes", not bad, bad[:3])
    check("no_unlisted_files", not sorted(present - listed), sorted(present - listed)[:3])
    check("merkle_root", merkle(ds) == (base / "MERKLE_ROOT.txt").read_text().strip())

    pre = json.loads((base / "KSR92_PREREGISTRATION.json").read_text())
    raw = json.loads((base / "KSR92_RAW_RESULTS.json").read_text())
    st = json.loads((base / "KSR92_STATISTICS.json").read_text())
    rep = json.loads((base / "KSR92_FINAL_REPORT.json").read_text())
    ident = json.loads((base / "KSR92_IDENTITY.json").read_text())
    check("prereg_hash_bound", rep["prereg_sha256"] == sha(base / "KSR92_PREREGISTRATION.json"))
    check("salt_commitment", hashlib.sha256(raw["salt_revealed"].encode()).hexdigest() == pre["salt_commitment_sha256"])
    L = {}
    for lin in raw["lineages"]:
        L.setdefault(lin["arm"], {})[lin["seed"]] = lin
    check("all_arms_all_seeds", set(L) == set(pre["arms"]) and all(len(L[a]) == pre["seeds"] for a in L),
          {a: len(L[a]) for a in L})
    check("all_generations", all(len(l["gens"]) == pre["generations"] for a in L for l in L[a].values()))
    if not all(x["ok"] for x in c):
        return {"ok": False, "n_checks": len(c), "n_passed": sum(x["ok"] for x in c), "checks": c}
    seeds = sorted(L["FULL_RECURSIVE_DISCOVERY"])
    full = L["FULL_RECURSIVE_DISCOVERY"]
    LAST, EARLY, SES = [7, 8, 9], [0, 1, 2], pre["sesoi"]
    tests = []
    for cmp in pre["comparisons"]:
        d = [seed_metric(L[cmp["control"]][s], LAST, cmp["families"]) - seed_metric(full[s], LAST, cmp["families"]) for s in seeds]
        r = paired(d, SES)
        r["id"] = cmp["id"]
        tests.append(r)
    r = paired([seed_metric(full[s], EARLY) - seed_metric(full[s], LAST) for s in seeds], SES)
    r["id"] = "H11_within_lineage_improvement"
    tests.append(r)
    adj = holm([t["p"] for t in tests])
    pub = {t["id"]: t for t in st["tests"]}
    mism = []
    for t, a in zip(tests, adj):
        dec = classify(t, a)
        q = pub.get(t["id"])
        if q is None or abs(q["mean"] - t["mean"]) > 1e-6 or abs(q["p_holm"] - round(a, 8)) > 1e-6 or q["decision"] != dec:
            mism.append(t["id"])
        t["decision"] = dec
    check("paired_tests_recomputed", not mism, mism)
    rows = lambda arm: [x for s in seeds for g in L[arm][s]["gens"] for x in g["heldout"]]
    fr = sum(x["false_id"] for x in rows("FULL_RECURSIVE_DISCOVERY")) / len(rows("FULL_RECURSIVE_DISCOVERY"))
    tr = sum(x["false_id"] for x in rows("TASK_SPECIFIC_FIT")) / len(rows("TASK_SPECIFIC_FIT"))
    check("reliability_recomputed", st["reliability"]["pass"] == (fr <= 0.01 and fr <= tr)
          and abs(st["reliability"]["full_false_id_rate"] - fr) < 1e-6, (fr, tr))

    # identity
    raw_i = ident["raw"]
    null = [tup(s) for s in raw_i["null_draws"]]
    chains = [[tup(s) for s in ch] for ch in raw_i["chains"]]
    k91 = [tup(s) for s in raw_i["ksr91_tables"]]
    id_bad = []
    for g in GROUPS:
        lab, n_orb = labels(g)
        from collections import Counter
        cnt = Counter(lab[t] for t in null)
        p_pair = sum((v / len(null)) ** 2 for v in cnt.values())
        cp = [lab[ch[i]] == lab[ch[j]] for ch in chains for i, j in itertools.combinations(range(len(ch)), 2)]
        rate = sum(cp) / len(cp)
        z = (rate - p_pair) / (p_pair * (1 - p_pair) / len(cp)) ** 0.5
        ol = [lab[t] for t in k91]
        same = sum(ol[i] == ol[j] for i, j in itertools.combinations(range(4), 2))
        pubg = ident["orbit_analysis"]["groups"][g]
        if pubg["n_orbits_in_class"] != n_orb or abs(pubg["chance_pair_same_orbit"] - round(p_pair, 6)) > 1e-6 \
                or abs(pubg["chain_same_orbit_rate"] - round(rate, 6)) > 1e-6 or pubg["ksr91_same_orbit_pairs"] != f"{same}/6" \
                or abs(pubg["chain_z_vs_chance"] - round(z, 3)) > 1e-3:
            id_bad.append(g)
        if g == "G2_separate_affine_swap_output":
            z2 = z
    check("orbit_analysis_recomputed", not id_bad, id_bad)
    check("identity_verdict_follows", (rep["verdicts"]["03_shared_operator_identity"]["verdict"] == "FAIL") == (z2 <= 2.326))

    v = rep["verdicts"]
    dec = {t["id"]: t["decision"] for t in tests}
    pos = lambda i: dec[i] == "CONFIRMED"
    expect = {
        "06_reusable_mechanism_discovery": pos("H1_reuse_vs_no_sharing") and pos("H2_reuse_vs_task_specific"),
        "08_cross_domain_transfer": pos("H12_cross_domain_vs_task_specific"),
        "11_second_order_recursive_improvement": pos("H8_second_order_vs_frozen"),
        "12_multigenerational_compounding": pos("H10_compounding_vs_compute_matched") and pos("H11_within_lineage_improvement"),
    }
    vb = [k for k, e in expect.items() if (v[k]["verdict"] == "PASS") != e]
    check("verdicts_follow_from_tests", not vb, vb)
    check("external_pending", v["13_independent_novelty_validation"]["verdict"] == "NOT_OBTAINED"
          and v["14_independent_reproduction"]["verdict"] == "NOT_OBTAINED")
    check("status_line", rep["status_line"] == STATUS)
    check("zero_model_calls", rep.get("model_calls") == 0)
    ok = all(x["ok"] for x in c)
    return {"ok": ok, "n_checks": len(c), "n_passed": sum(x["ok"] for x in c), "checks": c}


if __name__ == "__main__":
    base = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent
    res = verify(base)
    for x in res["checks"]:
        print(("PASS " if x["ok"] else "FAIL ") + x["check"] + (f" [{x['detail']}]" if x["detail"] else ""))
    print(f"\n{res['n_passed']}/{res['n_checks']} checks passed")
    (base / "VERIFICATION_RESULTS.json").write_text(json.dumps(res, indent=1))
    sys.exit(0 if res["ok"] else 1)
