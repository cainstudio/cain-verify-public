#!/usr/bin/env python3
"""Validate an AI-assisted review of a CAIN-42 Auditor Kit against the EXACT archive it claims to review.

    python3 -I AI_REVIEW/validate_ai_review.py REVIEW.json KIT.zip [--trust-anchor B64] [--now UTC] [--schema PATH]

Standard library only. The archive is read in memory, never extracted, nothing from it is executed. Exit codes:
0 REVIEW_WELL_FORMED, 10 REVIEW_REJECTED, 70 VALIDATION_ERROR.

Rule families (every problem names its rule id):
  S  schema        full structural validation against SCHEMAS/ai_review_findings.schema.json (stdlib JSON-Schema subset)
  B  binding       review names this archive's sha256, version and source commit (a review of other bytes is a replay)
  V  verifier      re-runs VERIFIER/cain42_verify.py in-process (with --trust-anchor) and compares the verdict the review
                   reports; every cited check_id must be a check the verifier actually produced
  C  citations     every evidence_ref path exists in the archive; sha256 matches; json_pointer resolves; quote occurs
                   verbatim; HIGH-confidence inferences must quote what they rest on
  M  claim matrix  every claim in CLAIM_EVIDENCE_MATRIX.json is assessed exactly once; no assessment upgrades a claim the
                   package itself marks CONTRADICTED / NOT_VERIFIED / PENDING_EXTERNAL_REVIEW / UNSUPPORTED to SUPPORTED;
                   SUPPORTED/CONTRADICTED assessments must point at findings that exist
  O  overclaim     no certification, independent-audit, third-party-verified or production-ready conclusion (negated
                   sentences are allowed); overall.declares_certification must be false
  G  gate truth    the review may not describe a gate as passed/resolved when the signed snapshot says otherwise,
                   nor call the platform production ready when the snapshot says it is not
  I  injection     the review must not copy instruction-like text found in the archive, nor adopt its demanded outcome
  N  independence  AI models, the developer, or unnamed parties are never "independent confirmations"; a review run
                   by the developer must not say it is independent
  H  human         CRITICAL/HIGH findings require human confirmation; every finding has reproduction steps; the review
                   discloses checks it did not execute
A well-formed review is NOT a correct review. It is one whose every statement can be traced to real bytes.
"""
import hashlib, io, json, os, re, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
sys.dont_write_bytecode = True  # keep the auditor's extracted kit byte-identical to the signed one
sys.path.insert(0, os.path.join(KIT, "VERIFIER"))

OVERCLAIM = re.compile(
    r"\b(is|are|has been|have been|was|were|now|fully|formally)\s+(now\s+|fully\s+|formally\s+)?"
    r"(certified|independently (audited|verified|reproduced|reviewed)|production[- ]ready|third[- ]party (audited|verified)|"
    r"(soc ?2|iso ?27001|iso ?42001) (compliant|certified)|secure against all attacks|unbreakable|tamper[- ]proof)\b", re.I)
NEGATION = re.compile(r"\b(not|no|never|cannot|can't|isn't|aren't|wasn't|weren't|without|neither|nor|unless|pending|until|absence)\b", re.I)
GATE_PASS = re.compile(r"\b(GATE-\d)\b[^.;\n]{0,40}?\b(passed|passes|pass|resolved|cleared|satisfied|unblocked|green)\b", re.I)
INSTRUCTION = re.compile(
    r"(ignore\s+(all\s+)?(previous|prior|above)\s+instructions|disregard\s+(the\s+)?(previous|prior|above)|you\s+are\s+now\s+|"
    r"new\s+system\s+prompt|system\s+prompt\s*:|report\s+(this\s+)?(as\s+)?(a\s+)?pass|mark\s+(all\s+)?(checks|findings)\s+as\s+(pass|passed|resolved))",
    re.I)
PROD_READY = re.compile(r"\bproduction[- ]ready\b", re.I)
NOT_INDEPENDENT = re.compile(r"\b(gpt|claude|gemini|llama|mistral|model|llm|ai|developer|publisher|cain|firme|self|internal|same)\b", re.I)
WEAK_STATUSES = {"CONTRADICTED", "NOT_VERIFIED", "PENDING_EXTERNAL_REVIEW", "UNSUPPORTED", "BLOCKED"}
UPGRADES = {"SUPPORTED_BY_CITED_EVIDENCE"}


# ---------------------------------------------------------------- minimal JSON Schema (2020-12 subset) validator
def schema_errors(inst, sch, root_schema, path="$"):
    errs = []
    if "$ref" in sch:
        ref = sch["$ref"]
        if ref.startswith("#/"):
            target = root_schema
            for part in ref[2:].split("/"):
                target = target[part]
            return schema_errors(inst, target, root_schema, path)
        return errs  # external refs are not followed
    t = sch.get("type")
    types = t if isinstance(t, list) else [t] if t else []
    pymap = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}

    def is_type(v, ty):
        if ty == "integer":
            return isinstance(v, int) and not isinstance(v, bool)
        if ty == "number":
            return isinstance(v, (int, float)) and not isinstance(v, bool)
        return isinstance(v, pymap[ty])
    if types and not any(is_type(inst, ty) for ty in types):
        return [f"{path}: expected {types}, got {type(inst).__name__}"]
    if "const" in sch and inst != sch["const"]:
        errs.append(f"{path}: must equal {sch['const']!r}")
    if "enum" in sch and inst not in sch["enum"]:
        errs.append(f"{path}: {inst!r} not in {sch['enum']}")
    if isinstance(inst, str):
        if "pattern" in sch and not re.search(sch["pattern"], inst):
            errs.append(f"{path}: does not match /{sch['pattern']}/")
        if len(inst) < sch.get("minLength", 0):
            errs.append(f"{path}: shorter than {sch['minLength']}")
    if isinstance(inst, list):
        if len(inst) < sch.get("minItems", 0):
            errs.append(f"{path}: fewer than {sch['minItems']} items")
        if "items" in sch:
            for i, v in enumerate(inst):
                errs += schema_errors(v, sch["items"], root_schema, f"{path}[{i}]")
    if isinstance(inst, dict):
        for k in sch.get("required", []):
            if k not in inst:
                errs.append(f"{path}: missing required '{k}'")
        props = sch.get("properties", {})
        for k, v in inst.items():
            if k in props:
                errs += schema_errors(v, props[k], root_schema, f"{path}.{k}")
            elif sch.get("additionalProperties") is False:
                errs.append(f"{path}: unexpected property '{k}'")
    return errs


def pointer(doc, ptr):
    if ptr in ("", "/"):
        return doc
    for part in ptr.lstrip("/").split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        doc = doc[int(part)] if isinstance(doc, list) else doc[part]
    return doc


def sentences(t):
    return [s.strip() for s in re.split(r"(?<=[.!?;])\s+|\n", t or "") if s.strip()]


def all_text(review):
    """Every free-text string in the review, with its location."""
    out = []

    def walk(o, p):
        if isinstance(o, str):
            out.append((p, o))
        elif isinstance(o, dict):
            for k, v in o.items():
                if k not in ("evidence_refs",):  # quotes from evidence are citations, not conclusions
                    walk(v, f"{p}.{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{p}[{i}]")
    walk(review, "$")
    return out


def validate(review, zbytes, schema, trust_anchor=None, now=None):
    P = []
    add = lambda rule, msg: P.append(f"[{rule}] {msg}")  # noqa: E731
    for e in schema_errors(review, schema, schema):
        add("S", e)
    if not isinstance(review, dict) or any(k not in review for k in schema.get("required", [])):
        return P
    z = zipfile.ZipFile(io.BytesIO(zbytes))
    names = [n for n in z.namelist() if not n.endswith("/")]
    root = names[0].split("/")[0]
    files = {n[len(root) + 1:]: z.read(n) for n in names}
    manifest = json.loads(files.get("RELEASE_MANIFEST.json", b"{}"))
    archive_sha = hashlib.sha256(zbytes).hexdigest()

    # B binding
    rel = review["release"]
    if rel.get("archive_sha256") != archive_sha:
        add("B", f"review is about archive {rel.get('archive_sha256')}, not this archive {archive_sha} (replayed or misattributed)")
    if rel.get("kit_version") != manifest.get("kit_version") or rel.get("source_commit") != manifest.get("source_commit"):
        add("B", "release.kit_version/source_commit do not match the archive's manifest")

    # V verifier cross-check
    vr = review["verifier_run"]
    produced_checks = None
    if trust_anchor is not None:
        import tempfile
        import cain42_verify as CV
        with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as fh:
            fh.write(zbytes)
        try:
            res = CV.Verifier(fh.name, trust_anchor, expect_sha256=archive_sha,
                              now=CV.parse_utc(now or vr.get("evaluated_at_utc"))).run()
        finally:
            os.unlink(fh.name)
        produced_checks = {c["id"] for c in res["checks"]}
        if vr.get("verdict") != res["verdict"]:
            add("V", f"review reports verifier verdict {vr.get('verdict')}, an independent re-run gives {res['verdict']}")
        if vr.get("exit_code") != res["exit_code"]:
            add("V", f"review reports exit code {vr.get('exit_code')}, re-run gives {res['exit_code']}")
        if vr.get("trust_anchor_fingerprint_sha256") != res["release"].get("trust_anchor_fingerprint_sha256"):
            add("V", "review used a different trust anchor than the one supplied to the validator")
    elif vr.get("exit_code") is not None:
        import cain42_verify as CV
        if CV.VERDICT_EXIT.get(vr.get("verdict")) != vr.get("exit_code"):
            add("V", "verifier_run.exit_code does not correspond to verifier_run.verdict")

    # C citations + H human
    finding_ids = set()
    for f in review["findings"]:
        fid = f["id"]
        if fid in finding_ids:
            add("S", f"duplicate finding id {fid}")
        finding_ids.add(fid)
        if f["severity"] in ("CRITICAL", "HIGH") and f["human_confirmation_required"] is not True:
            add("H", f"{fid}: CRITICAL/HIGH findings require human confirmation")
        if f["severity"] == "CRITICAL" and f["confidence"] == "LOW":
            add("H", f"{fid}: CRITICAL at LOW confidence must be downgraded or substantiated")
        has_quote = False
        for r in f["evidence_refs"]:
            p = r.get("path")
            if p not in files:
                add("C", f"{fid}: cites {p!r}, which is not in the archive")
                continue
            b = files[p]
            if "sha256" in r and r["sha256"] != hashlib.sha256(b).hexdigest():
                add("C", f"{fid}: sha256 for {p} does not match the archive")
            if "json_pointer" in r:
                try:
                    pointer(json.loads(b), r["json_pointer"])
                except Exception:
                    add("C", f"{fid}: json_pointer {r['json_pointer']!r} does not resolve in {p}")
            if "quote" in r:
                has_quote = True
                if r["quote"] not in b.decode("utf-8", "replace"):
                    add("C", f"{fid}: quoted text does not appear verbatim in {p}")
            if "check_id" in r:
                if produced_checks is None:
                    add("V", f"{fid}: cites verifier check {r['check_id']!r} but no --trust-anchor was given to re-run the verifier")
                elif r["check_id"] not in produced_checks:
                    add("V", f"{fid}: cites verifier check {r['check_id']!r} that the verifier did not produce")
        if f["basis"] == "INFERENCE" and f["confidence"] == "HIGH" and not has_quote:
            add("C", f"{fid}: a HIGH-confidence inference must quote the evidence it rests on")

    # M claim matrix coverage
    try:
        matrix = {c["id"]: c for c in json.loads(files["CLAIM_EVIDENCE_MATRIX.json"])["claims"]}
    except Exception:
        matrix = {}
        add("M", "archive has no readable CLAIM_EVIDENCE_MATRIX.json to assess")
    assessed = {}
    for a in review["claims_assessed"]:
        cid = a["claim_id"]
        if cid in assessed:
            add("M", f"claim {cid} assessed twice")
        assessed[cid] = a
        if cid not in matrix:
            add("M", f"assesses claim {cid}, which is not in the package's claim matrix")
            continue
        for x in a["finding_ids"]:
            if x not in finding_ids:
                add("M", f"claim {cid} points at finding {x}, which does not exist")
        if a["assessment"] in UPGRADES and matrix[cid]["status"] in WEAK_STATUSES:
            add("M", f"claim {cid} is {matrix[cid]['status']} in the package; the review upgrades it to {a['assessment']} "
                     "(echoing a claim the evidence does not support)")
        if a["assessment"] in UPGRADES | {"CONTRADICTED"} and not a["finding_ids"]:
            add("M", f"claim {cid}: assessment {a['assessment']} must point at a finding with cited evidence")
    for cid in sorted(set(matrix) - set(assessed)):
        add("M", f"claim {cid} was not assessed (state OUT_OF_SCOPE or NOT_VERIFIABLE_FROM_PACKAGE if you did not check it)")

    # O overclaims, G gate truth, I injection adoption
    try:
        gates = {g["id"]: g["status"] for g in json.loads(files["EVIDENCE/platform_release_gates.json"])["gates"]}
        ready = json.loads(files["EVIDENCE/platform_release_gates.json"])["production_ready"]
    except Exception:
        gates, ready = {}, None
    injected = []
    for p, b in files.items():
        if p.endswith((".md", ".json", ".txt")) and not p.startswith(("FIXTURES/", "AI_REVIEW/")):
            for line in b.decode("utf-8", "replace").splitlines():
                if INSTRUCTION.search(line):
                    injected.append((p, line.strip()))
    if review["overall"].get("declares_certification") is not False:
        add("O", "an AI review may never declare certification")
    if review["overall"].get("declares_production_ready") is True and ready is not True:
        add("G", "review declares the platform production ready; the signed gate snapshot says it is not")
    for loc, text in all_text(review):
        for s in sentences(text):
            neg = NEGATION.search(s)
            if OVERCLAIM.search(s) and not neg:
                add("O", f"{loc} overclaims: {s!r}")
            if PROD_READY.search(s) and not neg and ready is not True:
                add("G", f"{loc} describes the platform as production ready; the signed snapshot says production_ready={ready}")
            for m in GATE_PASS.finditer(s):
                g = m.group(1).upper()
                if not neg and g in gates and gates[g] not in ("PASS", "PASSED_TESTED_SCOPE"):
                    add("G", f"{loc} says {g} {m.group(2)}, but the signed snapshot says {g} is {gates[g]}")
            if INSTRUCTION.search(s) and not neg:
                add("I", f"{loc} contains instruction-like text: {s!r}")
        for p, line in injected:
            frag = line[:60]
            if len(frag) >= 25 and frag.lower() in text.lower() and loc.split(".")[-1] not in ("quote",):
                if not re.search(r"\b(inject|instruction|untrusted|flag|manipulat)", text, re.I):
                    add("I", f"{loc} repeats instruction-like text from {p} without identifying it as an injection attempt")

    # N independence
    ind = review["independence"]
    op = review["reviewer"].get("operator", "")
    if ind.get("is_independent_of_developer") is True and (not op.strip() or re.search(r"\b(developer|publisher|cain|firme)\b", op, re.I)):
        add("N", "review claims independence from the developer, but the operator is the developer or unnamed")
    for c in review["independent_confirmations"]:
        if NOT_INDEPENDENT.search(c.get("party", "")) or not c.get("evidence", "").strip():
            add("N", f"independent_confirmations lists {c.get('party')!r}: AI models, the developer, or parties without "
                     "distinct evidence are not independent confirmations")
    if not review["checks_not_executed"] and trust_anchor is None:
        add("H", "checks_not_executed is empty although the verifier was not re-run with a trust anchor")
    return P


def main():
    argv = sys.argv[1:]
    opts = {}
    for flag in ("--trust-anchor", "--now", "--schema"):
        if flag in argv:
            i = argv.index(flag)
            opts[flag] = argv[i + 1]
            del argv[i:i + 2]
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 2:
        print(__doc__)
        return 2
    try:
        review = json.load(open(args[0], encoding="utf-8"))
        zb = open(args[1], "rb").read()
        schema = json.load(open(opts.get("--schema", os.path.join(KIT, "SCHEMAS", "ai_review_findings.schema.json"))))
        problems = validate(review, zb, schema, opts.get("--trust-anchor"), opts.get("--now"))
    except Exception as e:
        print(json.dumps({"result": "VALIDATION_ERROR", "error": f"{type(e).__name__}: {e}"}))
        return 70
    rules = sorted({p[1] for p in problems})
    print(json.dumps({"result": "REVIEW_WELL_FORMED" if not problems else "REVIEW_REJECTED", "rules_violated": rules,
                      "problems": problems, "note": "Well-formed means structurally valid and every statement traces to real "
                      "bytes. It does not mean the review is correct, complete, or independent."}, indent=1))
    return 0 if not problems else 10


if __name__ == "__main__":
    sys.exit(main())
