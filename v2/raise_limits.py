#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The owner's rule on limits (2026-12-09; in the table of Benchmark v2.0 since 2026-12-20): a
generation that the token budget cut is no error. The sample is generated again with the budget
raised x2 and, if that generation is cut too, x4 - then the owner is asked, and x8 is made only for the
samples the owner names. aggregate.py scores the raised generation in the cut sample's place ("LIMITS"
in its head). This file does the two steps on the grading workstation around a run of
bench_v2_raise.ps1 on the GPU machine (all five suites; the agentic one since 2026-12-23):

    python -B raise_limits.py plan  --suite coding --model TAG --factor 2 --rows ROWS.jsonl --tests tests.json --out PLAN.json
    python -B raise_limits.py merge --plan PLAN.json --raised RAISED.jsonl [--raised ...] --rows ROWS.jsonl --tests tests.json [--dry-run]

plan   finds the samples of one model in one suite that need the step `factor`: for x2, a sample
       whose scored row (the cell rule of aggregate.py on the rows generated under the suite's own
       limits) was cut by the budget - the suite checker's stop kind "cap" or "length" - and that
       has no usable x2 row yet; for x4, a sample whose x2 row (the first usable one) was cut too
       and that has no usable x4 row yet - unless that x2 row ends in a repetition (aggregate.py,
       looped): a loop is the model's failure and is not raised further (the owner's decision of
       2026-12-22); the plan says how many there are. For x8 the same is asked of the x4 row, and the
       command line must name the samples (--only TEST:SAMPLE,...) and quote the owner (--owner-word
       "date: words"); the plan keeps the quotation. --only works with every factor. The plan names test ids, sample indices and the numbers
       of each test (budget_tokens and num_ctx, as the tests file has them, and as they are to be
       sent: budget x factor, context + budget x (factor - 1)) - no prompt, no answer, no seed
       entry. It also lists what the rows of the model say about how they were generated (KV cache
       type, think, stop list, the Ollama version, the sampling label), so that the raised run is
       started with the same switches. bench_v2_raise.ps1 on the GPU machine reads the plan.
       Agentic: the budget is the one budget of a whole run. A sample whose engine loaded less context
       than the suite's (meta.ctx_loaded: the model's own window ends there) is not raised - the larger
       budget would not fit - and the plan says how many there are. The plan names the fingerprint each
       raised test must have (raised_instance); bench_v2_raise.ps1 compares it on the GPU machine.
merge  takes the rows a raised run wrote (bench_v2_raise.ps1: one file per number of samples) and
       appends them to the results file of the suite: each row gets the sample index of the sample
       it stands for (the plan's order: the i-th generated sample of a test is the i-th sample the
       plan names for it; the generated index is kept as meta.limit_raise_run_sample) and
       meta.limit_raise = factor. Before anything is written every row is checked: the model and the
       test are the plan's, the row says it was generated with exactly the raised budget and context
       (meta.num_predict - an agentic run: meta.max_tokens -, meta.num_ctx), and its meta.tests_seed is
       the seed entry of the tests file (compared, never printed). An agentic run must also be one of the
       raised instance, and its transcript must lie where the row says (beside the raised file): it is
       copied to the transcripts of the results file, and the end of its last generation goes into the
       row as meta.limit_raise_last_turn, where aggregate.py looks for a repetition. A row that is already in the results file is not written twice.
       Nothing is written when one row fails a check, or with --dry-run.
redraw takes the rows of generations that were drawn again under the SAME limits because the draw before them
       ended by itself in the middle of its reasoning (aggregate.py, DRAWN AGAIN; the owner's rule of 2026-12-09,
       three draws in all) and appends them in the same way: each row gets the sample index of the sample it stands
       for, meta.redraw = the number of the draw and, with --factor, meta.limit_raise. Refused when the draw before
       it did not break off, when the numbers or the set are not the test's, or when a sample has no row or two:
    python -B raise_limits.py redraw --suite coding --model TAG --draw 2 [--factor 2] --only TEST:SAMPLE,... --raised NEW.jsonl --rows ROWS.jsonl --tests tests.json [--dry-run]
       (one row per test in NEW.jsonl; plan and merge above read a redrawn generation in the place of the one it stands for)
Exit code 0; 1 when a check fails or nothing is to be done where something was expected; 2 for a usage
error.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aggregate as A  # noqa: E402

SUITES = ("coding", "reasoning", "text", "longctx_code", "agentic")


class Refused(Exception):
    pass


def _suite(name, tests):
    """The suite as aggregate.py loads it. Nothing is graded here, so the agentic checker needs no place
    to execute anything ("trust": the verdicts the harness recorded)."""
    return A.load_v2_suite(name, tests, agentic={"mode": "trust"} if name == "agentic" else None)


def _only(text):
    """--only "test:sample,test:sample" -> {(test, sample)}, or None when it was not given."""
    if text is None:
        return None
    out = set()
    for part in text.split(","):
        tid, _, i = part.strip().rpartition(":")
        if not tid or not i.isdigit() or int(i) < 1:
            raise Refused("--only %r: write TEST:SAMPLE,TEST:SAMPLE,..." % part)
        out.add((tid, int(i)))
    return out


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
            "runner_set": "runner_set", "runner_lib": "runner_lib", "devices": "devices", "gguf": "gguf",
            "release": "release", "isolation": "isolation", "ctx_loaded": "ctx_loaded",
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
    if a.suite not in SUITES:
        raise Refused("no suite %r (the suites: %s)" % (a.suite, ", ".join(SUITES)))
    if a.factor not in A.RAISE_FACTORS:
        raise Refused("--factor %s: the steps of the rule are %s" % (a.factor, ", ".join(map(str, A.RAISE_FACTORS))))
    only, word = _only(a.only), (a.owner_word or "").strip()
    if a.factor in A.OWNER_FACTORS and not (only and len(word.split()) >= 2):
        raise Refused("--factor %d is made only for samples the owner has named: say which (--only TEST:SAMPLE,...) and quote "
                      "the owner (--owner-word \"date: words\")" % a.factor)
    suite = _suite(a.suite, a.tests)
    rows = [suite.view(r) for r in _rows_of(a.rows, a.model)]
    if not rows:
        raise Refused("%s has no rows of %r" % (a.rows, a.model))
    items, loops, small, seen = [], 0, 0, set()
    for tid, cell in sorted(_cells(rows).items(), key=lambda kv: str(kv[0])):
        if tid not in suite.by_id or tid in suite.annulled:
            continue
        test = suite.by_id[tid]
        own, raises, redraws = [], [], []
        for r in cell:
            f, wrong = A.raise_factor(r)
            draw, odd = A.redraw_of(r)
            if wrong or odd:
                raise Refused("%s / %s: %s" % (a.model, tid, wrong or odd))
            (redraws if draw else raises if f else own).append(r)
        own = [r for r in own if not suite.foreign(test, r)]     # rows of another instance set are no samples here
        need = []
        for p in A.scored_rows(own):
            p = A.settled(p, None, redraws, set())
            if not (A.is_usable(p) and suite.stop_kind(test, p) in A.LIMIT_KINDS):
                continue
            prev = p
            step_ok = True
            for f in A.RAISE_FACTORS:
                if f == a.factor:
                    break
                step = [r for r in raises if r.get("sample") == p.get("sample") and A.raise_factor(r)[0] == f
                        and A.is_usable(r)]
                prev = A.settled(step[0], f, redraws, set()) if step else None
                if not step or suite.stop_kind(A.raised_test(test, f), prev) not in A.LIMIT_KINDS:
                    step_ok = False         # the step before was not made, or its generation finished
                    break
                if A.looped(prev):          # it repeated itself: the model's failure, no larger budget (2026-12-22)
                    loops += 1
                    step_ok = False
                    break
            if not step_ok:
                continue
            done = [r for r in raises if r.get("sample") == p.get("sample") and A.raise_factor(r)[0] == a.factor
                    and A.is_usable(r)]
            if done or (only is not None and (tid, p.get("sample")) not in only):
                continue
            seen.add((tid, p.get("sample")))
            loaded, want = A.whole(A._meta(p).get("ctx_loaded")), A._count(test.get("num_ctx"))
            if a.suite == "agentic" and loaded and want and loaded < want:
                small += 1                  # the engine gave less than the suite asks for: the model's own window
                continue
            need.append(p.get("sample"))
        if need:
            b, c = A._count(test.get("budget_tokens")), A._count(test.get("num_ctx"))
            if not (b and c):
                raise Refused("test %s names no budget_tokens / num_ctx" % tid)
            rt = A.raised_test(test, a.factor)
            items.append({"test_id": tid, "samples": sorted(need), "budget_tokens": b, "num_ctx": c,
                          "raised_budget_tokens": rt["budget_tokens"], "raised_num_ctx": rt["num_ctx"]})
            if suite.instance_id:
                items[-1]["raised_instance"] = suite.instance_id(rt)
    if only is not None and only - seen:
        raise Refused("--only names sample(s) that do not need the step x%d: %s" % (
            a.factor, ", ".join("%s sample %d" % m for m in sorted(only - seen))))
    doc = {"rule": "the owner's rule on limits (2026-12-09), raised step x%d" % a.factor, "suite": a.suite,
           "model": a.model, "factor": a.factor, "items": items,
           "samples": sum(len(i["samples"]) for i in items), "looped_not_raised": loops, "window_too_small": small,
           "rows_say": _conditions([r for r in rows if A.raise_factor(r)[0] is None])}
    if word:
        doc["owner_word"] = word
    text = json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True) + "\n"
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    print("PLAN %s %s x%d: %d sample(s) in %d task(s)%s" % (a.suite, a.model, a.factor, doc["samples"], len(items),
                                                         (" -> " + a.out) if a.out else ""))
    if loops:
        print("  %d sample(s) looped at the step before: the model's failure, not raised further" % loops)
    if small:
        print("  %d sample(s) not raised: the engine loaded less context than the suite asks for, a larger budget does not fit" % small)
    for i in items:
        print("  %s samples %s: budget %d -> %d, context %d -> %d" % (i["test_id"], i["samples"], i["budget_tokens"],
                                                                    i["raised_budget_tokens"], i["num_ctx"], i["raised_num_ctx"]))
    for k, v in sorted(doc["rows_say"].items()):
        print("  rows say %s: %s" % (k, ", ".join("%s (%d)" % (w, n) for w, n in sorted(v.items()))))
    return 0


def _line_key(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest()


def _transcript(raised, said):
    """The transcript a raised row names -> (its path, its folder, its file name), or None. The path comes out of a
    row, so it is not used as it stands: it must have the one form the harness writes - <raised file>.transcripts/
    <model>/<run>.json, every part of letters, digits, '.', '_' and '-' and none made of dots only - and the file must
    lie, links resolved, in the transcripts folder of the raised file itself."""
    root = os.path.basename(raised) + ".transcripts"
    parts = said.split("/") if isinstance(said, str) else []
    if (len(parts) != 3 or parts[0] != root or not parts[2].endswith(".json")
            or not all(re.fullmatch(r"[A-Za-z0-9._-]+", p) and p.strip(".") for p in parts[1:])):
        return None
    base = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(raised)), root))
    src = os.path.realpath(os.path.join(base, parts[1], parts[2]))
    if os.path.dirname(os.path.dirname(src)) != base or not os.path.isfile(src):
        return None
    return src, parts[1], parts[2]


def _last_turn(path):
    """The end of the last generation of an agentic run, reasoning and message, as long as looped reads it."""
    with open(path, encoding="utf-8") as f:
        turns = json.load(f).get("turns") or [{}]
    return "\n".join(t for t in (turns[-1].get("reasoning"), turns[-1].get("content")) if isinstance(t, str) and t)[-A.LOOP_TAIL:]


def merge(a):
    with open(a.plan, encoding="utf-8") as f:
        p = json.load(f)
    factor, model, suite_name = p["factor"], p["model"], p["suite"]
    if factor not in A.RAISE_FACTORS or suite_name not in SUITES:
        raise Refused("the plan names factor %r / suite %r" % (factor, suite_name))
    with open(a.tests, encoding="utf-8") as f:
        seed = json.load(f).get("seed")
    suite = _suite(suite_name, a.tests)
    items = {i["test_id"]: i for i in p["items"]}
    new, problems, copies = [], [], []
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
            if A.row_budget(r) != it["raised_budget_tokens"]:
                problems.append(where + ": the row says the budget %s, the raised budget is %d" % (A.row_budget(r), it["raised_budget_tokens"]))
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
            if suite_name == "agentic":
                other = suite.foreign(A.raised_test(suite.by_id[tid], factor), r)
                if other:                                       # (its text names a set; the live one is not printed)
                    problems.append(where + ": not a run of the raised test of the plan (meta.instance)")
                found = _transcript(path, meta.get("transcript"))
                if not found:
                    problems.append(where + ": its transcript is not in the transcripts folder of the raised file (%r)" % (meta.get("transcript"),))
                    continue
                src, folder, leaf = found
                name = "%s.transcripts/%s/raise_x%d_%s" % (os.path.basename(a.rows), folder, factor, leaf)
                row["meta"]["transcript"] = name
                row["meta"][A.LAST_TURN_KEY] = _last_turn(src)
                copies.append((src, os.path.join(os.path.dirname(os.path.abspath(a.rows)), *name.split("/"))))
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
    todo = _new_rows(a.rows, new)
    print("MERGE %s %s x%d: %d planned sample(s), %d row(s) found, %d new, %d already in %s"
          % (suite_name, model, factor, want, len(new), len(todo), len(new) - len(todo), a.rows))
    for r in todo:
        print("  %s sample %d (run sample %d): eval_count %s, done_reason %s, usable %s"
              % (r["test_id"], r["sample"], r["meta"]["limit_raise_run_sample"], r.get("eval_count"),
                 A._meta(r).get("done_reason"), A.is_usable(r)))
    if a.dry_run or not todo:
        print("nothing written" + (" (--dry-run)" if a.dry_run else ""))
        return 0
    for src, dst in copies:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
    return _append(a.rows, todo)


def _new_rows(path, rows):
    have = {_line_key(r) for r in A.read_rows(path)} if os.path.isfile(path) else set()
    return [r for r in rows if _line_key(r) not in have]


def _append(path, todo):
    with open(path, "rb") as f:
        tail = f.read()[-1:] if os.path.getsize(path) else b"\n"
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        if tail != b"\n":
            f.write("\n")
        for r in todo:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("WRITTEN %d row(s) to %s" % (len(todo), path))
    return 0


def redraw(a):
    """The rows of a further draw under the same limits -> the results file (see the head of this file)."""
    if a.suite not in SUITES or a.suite == "agentic":
        raise Refused("redraw is made for the single-turn suites, not for %r" % a.suite)
    if a.draw not in A.REDRAW_DRAWS or (a.factor is not None and a.factor not in A.RAISE_FACTORS):
        raise Refused("--draw is one of %s, --factor one of %s" % (A.REDRAW_DRAWS, A.RAISE_FACTORS))
    with open(a.tests, encoding="utf-8") as f:
        seed = json.load(f).get("seed")
    suite, cells, problems, new = _suite(a.suite, a.tests), _cells(_rows_of(a.rows, a.model)), [], []
    fresh = [r for path in a.raised for r in A.read_rows(path)]
    only = _only(a.only)
    if len({t for t, _ in only}) != len(only):
        raise Refused("one sample of a test at a time: the new rows name the test alone")
    named = {t for t, _ in only}
    problems += ["a row of %s / %s is not asked for" % (r.get("model"), r.get("test_id")) for r in fresh
                 if r.get("model") != a.model or r.get("test_id") not in named]
    for tid, i in sorted(only):
        where, rows = "%s sample %d" % (tid, i), [r for r in fresh if r.get("test_id") == tid]
        if tid not in suite.by_id or len(rows) != 1:
            problems.append("%s: %d new row(s), or no such test" % (where, len(rows)))
            continue
        old = [r for r in cells.get(tid, []) if r.get("sample") == i]
        redraws = [r for r in old if A.redraw_of(r)[0]]
        first = [r for r in old if not A.redraw_of(r)[0] and A.raise_factor(r)[0] == a.factor and A.is_usable(r)]
        before = A.settled(first[0], a.factor, redraws, set()) if first else None
        row, meta = dict(rows[0]), A._meta(rows[0])
        test = A.raised_test(suite.by_id[tid], a.factor)
        if before is not None and _line_key(dict(row, sample=i, meta=_marked(meta, a))) == _line_key(before):
            print("  %s: already in %s" % (where, a.rows))
            continue
        if before is None or not A.broke_off(before) or (A.redraw_of(before)[0] or 1) != a.draw - 1:
            problems.append("%s: the draw before number %d is not there or did not break off" % (where, a.draw))
        if not A.is_usable(row):
            problems.append("%s: the new row holds nothing (the stand failed): it is made again, not merged" % where)
        if A.row_budget(row) != test.get("budget_tokens") or A.whole(meta.get("num_ctx")) != test.get("num_ctx"):
            problems.append("%s: budget %s / context %s are not the test's" % (where, A.row_budget(row), meta.get("num_ctx")))
        if str(meta.get("tests_seed")) != str(seed):
            problems.append("%s: meta.tests_seed is not the seed entry of the tests file" % where)
        if before is not None and A.row_label(row) != A.row_label(before):
            problems.append("%s: another sampling label than the draw before" % where)
        if A.RAISE_KEY in meta or A.REDRAW_KEY in meta:
            problems.append("%s: the new row is already marked" % where)
        row["sample"], row["meta"] = i, _marked(meta, a)
        new.append(row)
    if problems:
        for m in problems:
            print("REFUSED " + m)
        print("REDRAW REFUSED: %d problem(s); nothing was written" % len(problems))
        return 1
    for r in new:
        print("  %s sample %d, draw %d: eval_count %s, done_reason %s, %s" % (r["test_id"], r["sample"], a.draw, r.get("eval_count"),
              A._meta(r).get("done_reason"), "broke off again" if A.broke_off(r) else "has an answer or was cut"))
    if a.dry_run or not new:
        print("nothing written" + (" (--dry-run)" if a.dry_run else ""))
        return 0
    return _append(a.rows, new)


def _marked(meta, a):
    out = dict(meta)
    out[A.REDRAW_KEY] = a.draw
    if a.factor is not None:
        out[A.RAISE_KEY] = a.factor
    return out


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
    pp.add_argument("--only", help="only these samples: TEST:SAMPLE,TEST:SAMPLE,... (required with a step the owner decides)")
    pp.add_argument("--owner-word", help="the owner's decision, quoted with its date (required with a step the owner decides)")
    pm = sub.add_parser("merge")
    pm.add_argument("--plan", required=True)
    pm.add_argument("--raised", action="append", required=True)
    pm.add_argument("--rows", required=True)
    pm.add_argument("--tests", required=True)
    pm.add_argument("--dry-run", action="store_true")
    pr = sub.add_parser("redraw")
    for name in ("--suite", "--model", "--only", "--rows", "--tests"):
        pr.add_argument(name, required=True)
    pr.add_argument("--raised", action="append", required=True)
    pr.add_argument("--draw", type=int, required=True)
    pr.add_argument("--factor", type=int)
    pr.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if not a.cmd:
        ap.print_help()
        return 2
    try:
        return {"plan": plan, "merge": merge, "redraw": redraw}[a.cmd](a)
    except (Refused, A.InputError) as e:
        print("REFUSED %s" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
