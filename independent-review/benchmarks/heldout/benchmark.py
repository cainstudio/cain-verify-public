#!/usr/bin/env python3
"""Independent held-out benchmark: modular affine rule induction.

This generator and scorer are written from scratch for the review package. They
do not import CAIN code, do not reuse CAIN task tables, and do not read CAIN's
results. A reviewer can replace either file with their own implementation and
use `SPEC.json` to check that the task family is the same.

Commands
--------
  generate --seed N --out DIR     write train.jsonl, hidden.jsonl, COMMITMENT.json
  verify-commitment --dir DIR     recompute the hidden-set commitment
  reference --dir DIR             solve from train only, write predictions.jsonl
  score --tasks DIR/hidden.jsonl --predictions DIR/predictions.jsonl
  all --seed N --out DIR          generate + reference + score

A hidden task file is committed by SHA-256 before scoring. The scorer never
reads the hidden file to choose a rule; the reference solver sees only x-values
and train pairs, then predicts the hidden y-values.

This is an instrument, not a claim about any AI system.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

P = 17
TRAIN_X = [0, 1, 3, 4, 6, 7]
TEST_X = [2, 5, 9, 13, 16]
CANDIDATES = [(a, b) for a in range(1, P) for b in range(P)]
DEFAULT_BUDGET = 64


def rule(a, b, x):
    return (a * x + b) % P


def gen_task(rng, tid, support):
    a = rng.choice(sorted(support))
    b = rng.randrange(P)
    return {
        "task_id": tid,
        "family": f"affine-mod{P}",
        "train": [{"x": x, "y": rule(a, b, x)} for x in TRAIN_X],
        "query": [{"x": x} for x in TEST_X],
        # a and b are the ground truth; they are written only to the hidden file
        "answer": [{"x": x, "y": rule(a, b, x)} for x in TEST_X],
        "hidden": {"a": a, "b": b},
    }


def public_view(task):
    return {"task_id": task["task_id"], "family": task["family"],
            "train": task["train"], "query": task["query"]}


def commitment(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cmd_generate(args) -> int:
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(args.seed)
    supports = [set(range(1, 6)), set(range(6, 11)), set(range(11, 16))]
    n_train, n_hidden = args.train_tasks, args.hidden_tasks
    train = []
    for i in range(n_train):
        t = gen_task(rng, f"train-{i:04d}", supports[i % 3])
        train.append(public_view(t))
    hidden = [gen_task(rng, f"hidden-{i:04d}", supports[i % 3]) for i in range(n_hidden)]
    (out / "train.jsonl").write_text("".join(json.dumps(t) + "\n" for t in train))
    (out / "hidden.jsonl").write_text("".join(json.dumps(t) + "\n" for t in hidden))
    (out / "hidden_public.jsonl").write_text(
        "".join(json.dumps(public_view(t)) + "\n" for t in hidden))
    (out / "hidden_answers.jsonl").write_text(
        "".join(json.dumps({"task_id": t["task_id"], "answer": t["answer"]}) + "\n" for t in hidden))
    spec = {
        "schema": "cain42.heldout.benchmark.v1",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "seed": args.seed,
        "family": f"affine y=(a*x+b) mod {P}",
        "train_x": TRAIN_X, "query_x": TEST_X,
        "candidate_space": len(CANDIDATES),
        "search_budget_per_task": args.budget,
        "n_train_tasks": n_train, "n_hidden_tasks": n_hidden,
        "scoring": "exact match on every query x; task score is 1 only if all query points match",
        "commitment_sha256": commitment(out / "hidden_answers.jsonl"),
        "commitment_file": "hidden_answers.jsonl",
        "public_hidden_inputs": "hidden_public.jsonl (train pairs + query x only)",
    }
    (out / "SPEC.json").write_text(json.dumps(spec, indent=1) + "\n")
    (out / "COMMITMENT.json").write_text(json.dumps({
        "schema": "cain42.heldout.commitment.v1",
        "hidden_file": "hidden_answers.jsonl",
        "sha256": spec["commitment_sha256"],
        "created_at": spec["created_at"],
        "note": "Publish this commitment before revealing the hidden file or any score.",
    }, indent=1) + "\n")
    print(json.dumps({"out": str(out), "commitment_sha256": spec["commitment_sha256"],
                      "n_train": n_train, "n_hidden": n_hidden}, indent=1))
    return 0


def cmd_verify_commitment(args) -> int:
    d = Path(args.dir)
    spec = json.loads((d / "SPEC.json").read_text())
    got = commitment(d / "hidden_answers.jsonl")
    ok = got == spec["commitment_sha256"]
    print(json.dumps({"ok": ok, "expected": spec["commitment_sha256"], "actual": got}, indent=1))
    return 0 if ok else 1


def solve_task(task, budget, rng=None):
    """Search from train pairs only. Returns answers + evals used."""
    cand = list(CANDIDATES)
    if rng is not None:
        rng.shuffle(cand)
    evals = 0
    for a, b in cand:
        if evals >= budget:
            break
        evals += 1
        if all(rule(a, b, p["x"]) == p["y"] for p in task["train"]):
            return [{"x": q["x"], "y": rule(a, b, q["x"])} for q in task["query"]], evals
    return [{"x": q["x"], "y": None} for q in task["query"]], evals


def cmd_reference(args) -> int:
    d = Path(args.dir)
    spec = json.loads((d / "SPEC.json").read_text())
    rng = random.Random(args.seed)
    preds, total_evals = [], 0
    src = d / ("hidden_public.jsonl" if (d / "hidden_public.jsonl").exists() else "train.jsonl")
    for line in src.read_text().splitlines():
        if not line.strip():
            continue
        # The hidden answers are not in train.jsonl; solve from train only.
        task = json.loads(line)
        ans, ev = solve_task(task, spec["search_budget_per_task"], rng if args.random_order else None)
        total_evals += ev
        preds.append({"task_id": task["task_id"], "query": ans})
    (d / "predictions.jsonl").write_text("".join(json.dumps(p) + "\n" for p in preds))
    print(json.dumps({"predictions": len(preds), "evals": total_evals,
                      "note": "reference solver is a baseline, not an AI result"}, indent=1))
    return 0


def cmd_score(args) -> int:
    hidden = {}
    for line in Path(args.tasks).read_text().splitlines():
        if line.strip():
            t = json.loads(line)
            hidden[t["task_id"]] = {q["x"]: q["y"] for q in t["answer"]}
    preds = {}
    for line in Path(args.predictions).read_text().splitlines():
        if line.strip():
            p = json.loads(line)
            preds[p["task_id"]] = {q["x"]: q.get("y") for q in p["query"]}
    common = sorted(set(hidden) & set(preds))
    missing = sorted(set(hidden) - set(preds))
    per_task = []
    for tid in common:
        gold = hidden[tid]
        pred = preds[tid]
        correct = sum(1 for x, y in gold.items() if pred.get(x) == y)
        per_task.append({"task_id": tid, "correct_points": correct,
                         "total_points": len(gold), "exact": correct == len(gold)})
    n = len(per_task)
    exact = sum(1 for t in per_task if t["exact"])
    points = sum(t["correct_points"] for t in per_task)
    point_total = sum(t["total_points"] for t in per_task)
    # Wilson 95% interval for exact-task accuracy (independent implementation).
    phat = exact / n if n else 0.0
    z = 1.959963984540054
    denom = 1 + z * z / n if n else 1
    centre = (phat + z * z / (2 * n)) / denom if n else 0
    half = (z * ((phat * (1 - phat) / n + z * z / (4 * n * n)) ** 0.5) / denom) if n else 0
    out = {
        "schema": "cain42.heldout.score.v1",
        "tasks_scored": n,
        "tasks_missing_prediction": missing,
        "exact_task_accuracy": phat,
        "exact_task_accuracy_wilson95": [max(0.0, centre - half), min(1.0, centre + half)],
        "point_accuracy": points / point_total if point_total else 0.0,
        "per_task": per_task,
        "note": "A score is a property of this task set and this solver, not of any CAIN claim.",
    }
    print(json.dumps({k: out[k] for k in ("tasks_scored", "tasks_missing_prediction",
                                         "exact_task_accuracy", "exact_task_accuracy_wilson95",
                                         "point_accuracy")}, indent=1))
    if args.out:
        Path(args.out).write_text(json.dumps(out, indent=1) + "\n")
    return 0


def cmd_all(args) -> int:
    cmd_generate(args)
    d = Path(args.out)
    ns = argparse.Namespace(dir=str(d), seed=args.seed, random_order=False)
    cmd_reference(ns)
    sc = argparse.Namespace(tasks=str(d / "hidden_answers.jsonl"),
                            predictions=str(d / "predictions.jsonl"),
                            out=str(d / "SCORE.json"))
    return cmd_score(sc)


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate")
    g.add_argument("--seed", type=int, default=20261207)
    g.add_argument("--out", required=True)
    g.add_argument("--train-tasks", type=int, default=120)
    g.add_argument("--hidden-tasks", type=int, default=80)
    g.add_argument("--budget", type=int, default=DEFAULT_BUDGET)
    g.set_defaults(fn=cmd_generate)

    v = sub.add_parser("verify-commitment")
    v.add_argument("--dir", required=True)
    v.set_defaults(fn=cmd_verify_commitment)

    r = sub.add_parser("reference")
    r.add_argument("--dir", required=True)
    r.add_argument("--seed", type=int, default=20261207)
    r.add_argument("--random-order", action="store_true")
    r.set_defaults(fn=cmd_reference)

    s = sub.add_parser("score")
    s.add_argument("--tasks", required=True)
    s.add_argument("--predictions", required=True)
    s.add_argument("--out")
    s.set_defaults(fn=cmd_score)

    a = sub.add_parser("all")
    a.add_argument("--seed", type=int, default=20261207)
    a.add_argument("--out", required=True)
    a.add_argument("--train-tasks", type=int, default=120)
    a.add_argument("--hidden-tasks", type=int, default=80)
    a.add_argument("--budget", type=int, default=DEFAULT_BUDGET)
    a.set_defaults(fn=cmd_all)

    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
