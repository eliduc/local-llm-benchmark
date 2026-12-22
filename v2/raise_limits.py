#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The owner's rule on limits (2026-12-09; in the table of Benchmark v2.0 since 2026-12-20): a
generation that the token budget cut is no error. The sample is generated again with the budget
raised x2 and, if that generation is cut too, x4 - then the owner is asked. aggregate.py scores the
raised generation in the cut sample's place ("LIMITS" in its head). This file does the two steps on
the grading workstation around a run of bench_v2_raise.ps1 on the GPU machine:

    python -B raise_limits.py plan  --suite coding --model TAG --factor 2 --rows ROWS.jsonl --tests tests.json --out PLAN.json
    python -B raise_limits.py merge --plan PLAN.json --raised RAISED.jsonl [--raised ...] --rows ROWS.jsonl --tests tests.json [--dry-run]

plan   finds the samples of one model in one suite that need the step `factor`: for x2, a sample
       whose scored row (the cell rule of aggregate.py on the rows generated under the suite's own
       limits) was cut by the budget - the suite checker's stop kind "cap" or "length" - and that
       has no usable x2 row yet; for x4, a sample whose x2 row (the first usable one) was cut too
       and that has no usable x4 row yet - unless that x2 row ends in a repetition (aggregate.py,
       looped): a loop is the model's failure and is not raised further (the owner's decision of
       2026-12-22); the plan says how many there are. The plan names test ids, sample indices and the numbers
       of each test (budget_tokens and num_ctx, as the tests file has them, and as they are to be
       sent: budget x factor, context + budget x (factor - 1)) - no prompt, no answer, no seed
       entry. It also lists what the rows of the model say about how they were generated (KV cache
       type, think, stop list, the Ollama version, the sampling label), so that the raised run is
       started with the same switches. bench_v2_raise.ps1 on the GPU machine reads the plan.
merge  takes the rows a raised run wrote (bench_v2_raise.ps1: one file per number of samples) and
       appends them to the results file of the suite: each row gets the sample index of the sample
       it stands for (the plan's order: the i-th generated sample of a test is the i-th sample the
       plan names for it; the generated index is kept as meta.limit_raise_run_sample) and
       meta.limit_raise = factor. Before anything is written every row is checked: the model and the
       test are the plan's, the row says it was generated with exactly the raised budget and context
       (meta.num_predict, meta.num_ctx), and its meta.tests_seed is the seed entry of the tests file
       (compared, never printed). A row that is already in the results file is not written twice.
       Nothing is written when one row fails a check, or with --dry-run.
Exit code 0; 1 when a check fails or nothing is to be done where something was expected; 2 for a usage
error.
"""
import argparse
import hashlib
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aggregate as A  # noqa: E402

SINGLE_TURN = ("coding", "reasoning", "text", "longctx_code")


class Refused(Exception):
    pass


def _rows_of(path, model):
    return [r for r in A.read_rows(path) if r.get("model") == model]


def _cells(rows):
    cells = {}
    for r in rows:
        cells.setdefault(r.get("test_id"), []).append(r)
    return cells


def _conditions(rows):
    """What the rows of the model say about how they were generated - the switches of a raised run."""
    keys = {"kv_cache": "kv_cache", "think": "think", "stop": "stop", "ollama": "ollama", "engine": "engine",
            "runner_set": "runner_set", "runner_lib": "runner_lib", "devices": "devices",
            "devices_requested": "devices_requested", "flash_attn": "flash_attn"}
    out = {}
    for r in rows:
        meta = A._meta(r)
        for k, name in keys.items():
            if k in meta:
                v = json.dumps(meta[k], sort_keys=True, ensure_ascii=False)
                out.setdefault(name, {}).setdefault(v, 0)
                out[name][v] += 1
        lab = A.row_label(r) or "protocol"
        out.setdefault("sampling", {}).setdefault(lab, 0)
        out["sampling"][lab] += 1
    return out


def plan(a):
    if a.suite not in SINGLE_TURN:
        raise Refused("the suite %s: raised limits are for the four single-turn suites; the agentic suite's budget, "
                      "wall clock and tool-call limit belong to its harness" % a.suite)
    if a.factor not in A.RAISE_FACTORS:
        raise Refused("--factor %s: the steps of the rule are %s" % (a.factor, ", ".join(map(str, A.RAISE_FACTORS))))
    suite = A.load_v2_suite(a.suite, a.tests)
    rows = _rows_of(a.rows, a.model)
    if not rows:
        raise Refused("%s has no rows of %r" % (a.rows, a.model))
    items, loops = [], 0
    for tid, cell in sorted(_cells(rows).items(), key=lambda kv: str(kv[0])):
        if tid not in suite.by_id or tid in suite.annulled:
            continue
        test = suite.by_id[tid]
        own, raises = [], []
        for r in cell:
            f, wrong = A.raise_factor(r)
            if wrong:
                raise Refused("%s / %s: %s" % (a.model, tid, wrong))
            (raises if f else own).append(r)
        own = [r for r in own if not suite.foreign(test, r)]     # rows of another instance set are no samples here
        need = []
        for p in A.scored_rows(own):
            if not (A.is_usable(p) and suite.stop_kind(test, p) in A.LIMIT_KINDS):
                continue
            prev = p
            step_ok = True
            for f in A.RAISE_FACTORS:
                if f == a.factor:
                    break
                step = [r for r in raises if r.get("sample") == p.get("sample") and A.raise_factor(r)[0] == f
                        and A.is_usable(r)]
                if not step or suite.stop_kind(A.raised_test(test, f), step[0]) not in A.LIMIT_KINDS:
                    step_ok = False         # the step before was not made, or its generation finished
                    break
                prev = step[0]
                if A.looped(prev):          # it repeated itself: the model's failure, no larger budget (2026-12-22)
                    loops += 1
                    step_ok = False
                    break
            if not step_ok:
                continue
            done = [r for r in raises if r.get("sample") == p.get("sample") and A.raise_factor(r)[0] == a.factor
                    and A.is_usable(r)]
            if not done:
                need.append(p.get("sample"))
        if need:
            b, c = A._count(test.get("budget_tokens")), A._count(test.get("num_ctx"))
            if not (b and c):
                raise Refused("test %s names no budget_tokens / num_ctx" % tid)
            rt = A.raised_test(test, a.factor)
            items.append({"test_id": tid, "samples": sorted(need), "budget_tokens": b, "num_ctx": c,
                          "raised_budget_tokens": rt["budget_tokens"], "raised_num_ctx": rt["num_ctx"]})
    doc = {"rule": "the owner's rule on limits (2026-12-09), raised step x%d" % a.factor, "suite": a.suite,
           "model": a.model, "factor": a.factor, "items": items,
           "samples": sum(len(i["samples"]) for i in items), "looped_not_raised": loops,
           "rows_say": _conditions([r for r in rows if A.raise_factor(r)[0] is None])}
    text = json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True) + "\n"
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    print("PLAN %s %s x%d: %d sample(s) in %d task(s)%s" % (a.suite, a.model, a.factor, doc["samples"], len(items),
                                                         (" -> " + a.out) if a.out else ""))
    if loops:
        print("  %d sample(s) looped at the step before: the model's failure, not raised further" % loops)
    for i in items:
        print("  %s samples %s: budget %d -> %d, context %d -> %d" % (i["test_id"], i["samples"], i["budget_tokens"],
                                                                    i["raised_budget_tokens"], i["num_ctx"], i["raised_num_ctx"]))
    for k, v in sorted(doc["rows_say"].items()):
        print("  rows say %s: %s" % (k, ", ".join("%s (%d)" % (w, n) for w, n in sorted(v.items()))))
    return 0


def _line_key(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest()


def merge(a):
    with open(a.plan, encoding="utf-8") as f:
        p = json.load(f)
    factor, model, suite_name = p["factor"], p["model"], p["suite"]
    if factor not in A.RAISE_FACTORS or suite_name not in SINGLE_TURN:
        raise Refused("the plan names factor %r / suite %r" % (factor, suite_name))
    with open(a.tests, encoding="utf-8") as f:
        seed = json.load(f).get("seed")
    items = {i["test_id"]: i for i in p["items"]}
    new, problems = [], []
    for path in a.raised:
        for r in A.read_rows(path):
            tid = r.get("test_id")
            where = "%s: %s / %s sample %r" % (os.path.basename(path), r.get("model"), tid, r.get("sample"))
            if r.get("model") != model:
                problems.append(where + ": another model than the plan's")
                continue
            if tid not in items:
                problems.append(where + ": a test the plan does not name")
                continue
            it, meta = items[tid], A._meta(r)
            i = r.get("sample")
            if not isinstance(i, int) or isinstance(i, bool) or not 1 <= i <= len(it["samples"]):
                continue                      # a sample the run made beyond what the plan needs for this test
            if A.whole(meta.get("num_predict")) != it["raised_budget_tokens"]:
                problems.append(where + ": meta.num_predict %r, the raised budget is %d" % (meta.get("num_predict"), it["raised_budget_tokens"]))
            if A.whole(meta.get("num_ctx")) != it["raised_num_ctx"]:
                problems.append(where + ": meta.num_ctx %r, the raised context is %d" % (meta.get("num_ctx"), it["raised_num_ctx"]))
            if str(meta.get("tests_seed")) != str(seed):
                problems.append(where + ": meta.tests_seed is not the seed entry of the tests file")
            if A.RAISE_KEY in meta:
                problems.append(where + ": already carries meta.%s" % A.RAISE_KEY)
            row = dict(r)
            row["meta"] = dict(meta)
            row["meta"][A.RAISE_KEY] = factor
            row["meta"]["limit_raise_run_sample"] = i
            row["sample"] = it["samples"][i - 1]
            new.append(row)
    want = sum(len(i["samples"]) for i in p["items"])
    got = {(r["test_id"], r["sample"]) for r in new}
    missing = [(t, s) for t, i in items.items() for s in i["samples"] if (t, s) not in got]
    if missing:
        problems.append("the raised files hold no row for %d planned sample(s): %s" % (
            len(missing), ", ".join("%s sample %d" % m for m in missing[:8])))
    if problems:
        for m in problems:
            print("REFUSED " + m)
        print("MERGE REFUSED: %d problem(s); nothing was written" % len(problems))
        return 1
    have = {_line_key(r) for r in A.read_rows(a.rows)} if os.path.isfile(a.rows) else set()
    todo = [r for r in new if _line_key(r) not in have]
    print("MERGE %s %s x%d: %d planned sample(s), %d row(s) found, %d new, %d already in %s"
          % (suite_name, model, factor, want, len(new), len(todo), len(new) - len(todo), a.rows))
    for r in todo:
        print("  %s sample %d (run sample %d): eval_count %s, done_reason %s, usable %s"
              % (r["test_id"], r["sample"], r["meta"]["limit_raise_run_sample"], r.get("eval_count"),
                 A._meta(r).get("done_reason"), A.is_usable(r)))
    if a.dry_run or not todo:
        print("nothing written" + (" (--dry-run)" if a.dry_run else ""))
        return 0
    with open(a.rows, "rb") as f:
        tail = f.read()[-1:] if os.path.getsize(a.rows) else b"\n"
    with open(a.rows, "a", encoding="utf-8", newline="\n") as f:
        if tail != b"\n":
            f.write("\n")
        for r in todo:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("WRITTEN %d row(s) to %s" % (len(todo), a.rows))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Raised limits: plan a raised run, merge its rows (see the head of this file).")
    sub = ap.add_subparsers(dest="cmd")
    pp = sub.add_parser("plan")
    pp.add_argument("--suite", required=True)
    pp.add_argument("--model", required=True)
    pp.add_argument("--factor", type=int, required=True)
    pp.add_argument("--rows", required=True)
    pp.add_argument("--tests", required=True)
    pp.add_argument("--out")
    pm = sub.add_parser("merge")
    pm.add_argument("--plan", required=True)
    pm.add_argument("--raised", action="append", required=True)
    pm.add_argument("--rows", required=True)
    pm.add_argument("--tests", required=True)
    pm.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if not a.cmd:
        ap.print_help()
        return 2
    try:
        return plan(a) if a.cmd == "plan" else merge(a)
    except (Refused, A.InputError) as e:
        print("REFUSED %s" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
