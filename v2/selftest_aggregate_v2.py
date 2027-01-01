#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Selftest of bench/v2/aggregate.py and bench/v2/pilot_check.py.

    python -B selftest_aggregate_v2.py              # everything
    python -B selftest_aggregate_v2.py --no-study   # without regrading the study rows (about a minute)
    python -B selftest_aggregate_v2.py --no-real    # no answer is graded by the five real checkers (part 3 is left out)

Part 1 - constructed results with known answers (verdicts are injected, nothing is graded):
the cell rule against bench/scoring.py; a clear leader, a statistical tie, models at, inside and
outside the stage-two margin, an incomplete model, cells with different k inside a suite, k that
differs between suites, a suite missing, k below stage one, rows under another budget, an
annulled task; the interval contains I and narrows as k grows; the league is what the
construction says - a model leaves the leaders' league only when the paired 95% interval
excludes 0 AND the sign-flip p-value adjusted by Holm is below 0.05, and no model with a lower I
stays in it -; the stage-two list follows the threshold and league 1;
the resampling is reproducible; the sign-flip test against plain enumeration; sampling arms -
three labels are one arm between models, and a file in which one model has two sampler settings
is refused -; rows of another instance set.
The repairs after the review of 2026-12-07, each a case that fails on the files as they were:
the verdict cache keeps the way of grading in its key (one row graded in two ways is graded
twice); rows that hold an answer and record no instance set are not scored; a token budget, a
tool-call limit or a count written as text or as a float is read as the number it is, and one
that cannot be read is not passed; an agentic run that used more calls than the suite allows,
or records neither a call limit nor its calls, is a run under other limits; a sample index that
is not a whole number; fewer than one bootstrap replicate.
The integration of 2026-12-07 (decisions of the coordinator on the open points of that review),
again each a case that fails on the files as they were: the league rule; one sampler setting
per model in a file; a cell with a damaged row and an agentic run without a verdict are errors,
not failed samples; an agentic run that names no budget is held to its test's by the suite's
own stop_kind (a failed sample of a ranked model, where this program used to unrank it); the
seed entry of every live set is a fingerprint of its content, and all five checkers refuse rows
of another set.
The repair after the review of that integration (2026-12-07, late evening), each again a case
that fails on the files as they were: the old name of the no-sampler arm is the two words
"vendor" and "unpinned" and nothing that merely begins like them ("unpinned:vendor_declared"
next to a label is a second setting, in the function and on both command lines); the refusal
of two settings belongs to the arm that is scored (README rule 0a, as a command line); which
refusal a stale harness copy gets (HARNESS_REFUSED before the card is asked about); the check
RUN_PLAN.md prescribes on the GPU machine runs with the files that go there; the disclosure of
the live seed's value is on record in README.md.
The decisions after the fourth external review (2026-12-08), each again a case that fails on the
files as they were: the league rule has two conditions - the reviewer's example, two models that
differ on four tasks in one direction (interval off 0, exact p = 0.125), is not separated, five
tasks (p = 0.0625) are not, six (p = 0.03125) are, and a p-value below 0.05 next to an interval
that includes 0 separates nobody; the sign-flip p-value is exact beyond 30 tasks whenever the
differences lie on a grid, and Monte-Carlo only otherwise; the headline weights 0.25 / 0.25 /
0.20 / 0.15 / 0.15 with the index at equal weights next to them, which decides nothing; a
recorded token budget that is not positive (-1, 0, "-1", -1.0) is a damaged row by one rule -
one battery of rows put to the five damaged() functions and to aggregate.py; the budget rule of
pilot_check.py read from counts with exact binomial bounds - one honest answer cut at the budget
in a six-task suite is "undecided", not "too tight" -; and a loop seen in the tool calls of an
agentic run.
The repair after the review of that work (2026-12-08), each a check that did not exist or could
not fail: the interval of I, the interval of a paired difference and the sign-flip test use the
weights of I - three values known by hand, in the functions and in a table; a Monte-Carlo
p-value is marked in the printed table; `aggregate.py --study` weighs its task sets equally,
asked of the command line; a row on which a checker's damaged() raises (then a budget of 400
digits; since 2026-12-09 only a checker made up for the case does) is an error cell and not a
traceback, and a recorded budget is read as the checkers read it; the
loop rule on tool calls with a case on each of its boundaries; the NOTE line for generations cut
by the wall clock or aborted by the engine (which have a rule of the gate since 2026-12-09,
below); the live seed searched as a whole number; and the numbers README.md,
RUN_PLAN.md and the heads of the two programs quote, recomputed - among them how often the gate
as a whole gives each verdict of its budget rule.
The documents pass that ended that round (2026-12-08; fourth external review, 3.1): three checks
compared the live sets with the public ones against COUNTS read off one season - nine coding
prompts, one agentic opening message - and two of them failed when the season was rotated. In
their place stands what holds for every live seed by construction of the five generators: no task
of a live set has the prompt of its public instance, and the constants that would exempt a task
family are empty. The table of suites in README.md is held against the public sets; which runner
set and which test files the GPU machine holds is not written by hand, the documents point to the
receipt of the last copy. No check of this file and no sentence it checks is true of one live seed
only: a rotation (a new seed, gen.py --live in the five suites) leaves it green without an edit.
The pass that closed the leftovers of that round (2026-12-09): one rule for a number that is no
count of tokens - 10**12 or more, an integer of 400 digits, Infinity, text of more than 12 digits
or with anything but the digits 0-9 in it - in the five damaged() functions and in aggregate.py,
on one battery of values put to all of them: the same answer from each, and no exception (three
of the five raised OverflowError on a budget of 400 digits, all five ValueError on digits between
control characters); the reason of a damaged row keeps its end when it is cut; a task family that
a generator's exceptions constant names is left out of the comparison of the ten tests files; and
what RUN_PLAN.md says of the GPU machine itself - tags, disk space, the second card, Docker - is
the coordinator's report of 2026-12-08, said the same in every place of the plan, with the pool
tables counted against the text.
The pass after the external auditor's report of 2026-12-09, each again a case that fails on the
files as they were: a token count below zero (-1, -5, "-5", -1.0) is a damaged row named
"eval_count ... is negative" in the five damaged() functions, zero stays a count, and the model
is not ranked on such a row in any of the five suites - in the agentic suite the harness's view
of a row used to write an estimated count over -5, 0.5 and false before damaged() was asked, so
the cell was scored; pilot_check.py never calls a count below zero "no token count"; its rule on
generations cut by the wall clock or aborted by the engine (more than 10% of a suite's
generations, or 2 or more in a suite of 6 tasks or fewer, with the models and tasks named) and
its rule on tool calls in two forms (the 95th percentile from 20 passing runs on; below that the
largest value and the median, every value printed), each with cases at, below and above its
thresholds; and the sentences of README.md and RUN_PLAN.md about both rules and about what was
decided that day and is not built.
The pass after the external audit of the statistics (2026-12-11), each again a case that fails
on the files as they were (part_audit_1211_*, and the cases of part 1 changed with it): the
league rule - the leaders are every model with the highest I, a model is separated from them
only when the interval excludes 0 against each and the sign-flip p-value adjusted by Holm over
the round is below 0.05, and the league reaches down by I (the auditor's inversion, a model of
league 2 above one of league 1, and a league that depended on the names of two models with the
same I; pools of ten models that do not differ split into two leagues or more in 44 of 60
simulated pools before, 14 now); stage two takes league 1 whole; the interval of I scales the
deviations by sqrt(n/(n-1)) and is never narrower than the binomial spread of a suite's pass rate
(a model that passed every sample had [1, 1]); k and other limits of a suite with weight 0
decide nothing; a context below the suite's, a wrapper's warning about the context and a run the
engine's context cut (and, by the owner's decision of 2026-12-14, an agentic context below the
suite's that no run could have filled: no other limit, said in the flags; by his decision of
2026-12-16, a run of llama.cpp flagged as cut for a prompt count far below the text sent whose
largest prompt and budget fit in its context: scored, and said in the flags - with every
condition of that rule broken once); one reading of the
sampling label; a transport failure of another
instance set; the cache's fingerprint of a suite read from two tests files and of the modules
above bench/v2; the loop detectors of pilot_check.py on a thinking tail and on reads that record
no path; 1 of 2 long answers is undecided; `--suites ,` is an error; and three repairs of
master_table.py and study_table.py that move no stored figure.

Part 2 - the sampling study of 2026-12-05. A frozen copy of its coding verdicts (passes out of
3 per task, as graded on 2026-12-07; identical to the coordinator's verdict file of 2026-12-06)
must give the coordinator's figures: Inkling without sampler fields minus temperature 0.2 =
+2.67 of 32, 95% interval +0.67 to +5.00, sign-flip p = 0.031; Qwen4 -0.33, interval -2.33 to
+1.33 - since 2026-12-11 with the bounds moved away from the difference by sqrt(32/31), the
scaling of the deviations that the bootstrap has had since that day (external audit, 1.2):
+0.63 to +5.04 and -2.37 to +1.36. Then the real rows are graded again by the published-table
graders as they are NOW, through aggregate.py, and compared with the frozen copy: a difference
is PRINTED, cell by cell,
and is not a failure of this selftest - the graders are allowed to change, and a verdict that
rests on a time limit measured on a loaded machine is not a fact.

Part 3 - the five real checkers on the PUBLIC instance sets: reference answers pass through
aggregate.py's adapters, an unfinished generation of each kind fails with its kind named, and
aggregate.py's cell scores equal those of each suite's own score(); a damaged row makes its
cell an error in each of the five suites, here and in the suite's own score(); the guards of
part 1 on the real reasoning and agentic suites; the command lines, among them one --cache file
used first with --agentic-trust and then with a replay. The kinds of checks the suites have (no
structural test without execution), the seed policy of bench/v2/README.md - the fingerprint in
every tests file, what the seed protects, what may leave the workstation - and what README.md
and RUN_PLAN.md say about the runner, the harness, the GPU machine and the suites' own command
lines are checked against the files.

Part 4 - pilot_check.py on constructed rows: every reason it can give, and the boundaries;
then every rule with its evidence taken away - no prompt count, no token count, no tool calls,
no passing run, stand failures, an arm the file does not hold, a tests file that names no
budget or no context - which must be a reason and never a silent OK.

What it executes: answers of the study (part 2), public reference answers of the coding and
long-context suites (part 3), and ONE agentic replay without a container (part 3): on runs
that changed no file, so the files executed are the benchmark's own public task files and
their hidden tests, none written by a model.

What it writes: files in a temporary folder that it removes, and one verdict cache in the
system's temporary folder (v2_aggregate_selftest_study_cache.json), so that a second run does
not execute the study's answers again; the cache is used only while every benchmark source
file it was produced by is unchanged. Exit code 0 when no check failed.
"""
import io
import itertools
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import aggregate as A      # noqa: E402
import pilot_check as P    # noqa: E402

BENCH = A.BENCH
FAILED, CHECKS = [], [0]


def check(cond, what):
    CHECKS[0] += 1
    if not cond:
        FAILED.append(what)
        print("FAIL  " + what)
    return bool(cond)


def note(text):
    print("NOTE  " + text)


def section(text):
    print("\n--- " + text)


def _short(value):
    """A value for a label or a message: its repr, cut when it is long (an integer of 400 digits)."""
    text = repr(value)
    return text if len(text) <= 24 else "%s... (%d characters)" % (text[:8], len(text))


# =============================================================================================
# constructed suites and rows
# =============================================================================================
BUDGET = 1000


def make_suite(name, n, annulled=(), budget=BUDGET, num_ctx=4000, extra=None):
    tests = []
    for i in range(1, n + 1):
        t = {"id": "%s%02d" % (name, i), "budget_tokens": budget, "num_ctx": num_ctx}
        t.update(extra or {})
        tests.append(t)
    for tid in annulled:
        tests.append({"id": tid, "budget_tokens": budget, "num_ctx": num_ctx,
                      "annulled": {"date": "2026-12-06", "reason": "constructed"}})
    return A.Suite(name, tests, lambda t, r: (bool(r["_ok"]), "constructed verdict"), lambda t, r: r.get("_kind"),
                   {"suite": name, "benchmark": "constructed", "set": "constructed", "seed": 1})


def make_rows(model, suite, passes, k=3, tokens=300, seconds=2.0, budget=BUDGET, **more):
    """passes: {test id: number of passing samples} (missing -> 0), for the tests named in `only`
    or all tests of the suite. The first `passes` samples of a cell pass."""
    only = more.pop("only", None)
    rows = []
    for t in suite.tests:
        tid = t["id"]
        if (only is not None and tid not in only) or (only is None and t.get("annulled")):
            continue
        kk = k[tid] if isinstance(k, dict) else k
        for s in range(1, kk + 1):
            row = {"tier": "v2_" + suite.name, "model": model, "test_id": tid, "sample": s, "ok_http": True,
                   "response": "an answer", "eval_count": tokens, "total_s": seconds, "done_reason": "stop",
                   "sampling": "vendor_declared", "meta": {"num_predict": budget, "engine": "ollama"},
                   "_ok": s <= passes.get(tid, 0)}
            row.update(more)
            rows.append(row)
    return rows


def all_pass(suite, k=3, fail=()):
    return dict((tid, 0 if tid in fail else k) for tid in suite.ids)


def ids_of(suite, numbers):
    return ["%s%02d" % (suite.name, i) for i in numbers]


def model_of(table, name):
    for m in table["models"]:
        if m["model"] == name:
            return m
    return None


# =============================================================================================
# Part 1
# =============================================================================================
def part_cell_rule():
    section("the cell rule, against bench/scoring.py")
    ok = {"tier": "v2_x", "ok_http": True, "response": "c", "eval_count": 50}
    err = {"tier": "v2_x", "ok_http": False, "response": "ERROR: timeout", "eval_count": 0}
    big = {"tier": "v2_x_big", "ok_http": True, "response": "b", "eval_count": 9}
    cells = {
        "three samples": [dict(ok, sample=1), dict(ok, sample=2), dict(ok, sample=3)],
        "failed sample resumed": [dict(ok, sample=1), dict(err, sample=2), dict(ok, sample=3), dict(ok, sample=2, response="resumed")],
        "failed sample never resumed": [dict(ok, sample=1), dict(err, sample=2), dict(ok, sample=3)],
        "no sample index, two rows": [dict(ok, response="first"), dict(ok, response="second")],
        "stand failure, then an answer": [dict(err), dict(ok)],
        "retry rows only": [dict(big)],
        "retry row next to samples": [dict(ok, sample=1), dict(big), dict(ok, sample=2)],
        "empty response at index 2": [dict(ok, sample=1), dict(ok, sample=2, response="  "), dict(ok, sample=2, response="again")],
    }
    mixed = [dict(ok), dict(ok, sample=2)]
    try:
        A.scored_rows(mixed)
        check(False, "a cell with and without sample indices must raise MixedCell")
    except A.MixedCell:
        check(True, "")
    picked = A.scored_rows(cells["failed sample resumed"])
    check([r["response"] for r in picked] == ["c", "resumed", "c"], "a resumed sample is scored on the row that resumed it")
    check(len(A.scored_rows(cells["failed sample never resumed"])) == 3, "a sample that only failed on the stand stays a (failed) sample")
    check(A.scored_rows(cells["retry rows only"]) == [], "retry rows alone are no cell")
    if not os.path.isfile(os.path.join(BENCH, "scoring.py")):
        note("bench/scoring.py is not there: the copy of the cell rule was not compared with it")
        return
    if BENCH not in sys.path:
        sys.path.append(BENCH)
    import scoring
    for name, rows in cells.items():
        check(A.scored_rows(rows) == scoring.scored_rows(rows), "cell rule differs from scoring.scored_rows on: %s" % name)
        check(all(A.is_usable(r) == scoring.is_usable(r) and A.is_retry(r) == scoring.is_retry(r) for r in rows),
              "is_usable / is_retry differ from bench/scoring.py on: %s" % name)
    try:
        scoring.scored_rows(mixed)
        check(False, "scoring.scored_rows no longer raises on a mixed cell - the copy here does")
    except scoring.MixedSamplesError:
        check(True, "")
    # a sample index that is not a whole number: bench/scoring.py refuses the cell (since 2026-12-07),
    # and this program lists it as an error (part_guards) - neither counts 1 and "1" as two samples
    for odd in ([dict(ok, sample=1), dict(ok, sample="1")], [dict(ok, sample=1.0)], [dict(ok, sample=True), dict(ok, sample=2)]):
        try:
            scoring.scored_rows(odd)
            check(False, "bench/scoring.py scores a cell with the sample indices %r" % [r["sample"] for r in odd])
        except scoring.MixedSamplesError as e:
            check("not a whole number" in str(e), "scoring.py on sample indices %r: %s" % ([r["sample"] for r in odd], e))
    check(A.scoring_rules_version() == scoring.PROTOCOL_VERSION, "scoring_rules_version() is not scoring.PROTOCOL_VERSION")
    src = _read(os.path.join(HERE, "aggregate.py")) + _read(os.path.join(HERE, "pilot_check.py"))
    check(not re.search(r"protocol v\d", src), "a protocol version is written out in aggregate.py / pilot_check.py")


def constructed():
    """Three suites (30, 20 and 6 tasks; equal weights) and the models of the docstring."""
    sa = make_suite("a", 30, annulled=("a_annulled",))
    sb = make_suite("b", 20)
    sc = make_suite("c", 6)
    suites = [sa, sb, sc]
    rows = {"a": [], "b": [], "c": []}

    def add(model, pa, pb, pc, **kw):
        for s, p in ((sa, pa), (sb, pb), (sc, pc)):
            if p is not None:
                rows[s.name] += make_rows(model, s, p, **kw.get(s.name, {}))
    base = (all_pass(sa, fail=ids_of(sa, (28, 29, 30))), all_pass(sb, fail=ids_of(sb, (19, 20))), all_pass(sc, fail=ids_of(sc, (6,))))
    add("leader", *base)
    # the annulled task: the leader has rows for it, all failing - they must count nowhere
    rows["a"] += [dict(r, test_id="a_annulled", _ok=False) for r in make_rows("leader", sa, {}, only=["a01"])]
    tie = dict(base[0]); tie["a01"] = 2; tie["a02"] = 2; tie["a28"] = 1
    add("tie", tie, base[1], base[2])
    near_in = dict(base[0]); near_in.update((t, 0) for t in ids_of(sa, (1, 2, 3)))
    add("near-in", near_in, base[1], base[2])
    four = dict(base[0]); four.update((t, 0) for t in ids_of(sa, (1, 2, 3, 4)))
    add("four-tasks", four, base[1], base[2])
    near_out = dict(base[0]); near_out.update((t, 0) for t in ids_of(sa, (1, 2, 3, 4, 5)))
    add("near-out", near_out, base[1], base[2])
    edge = dict(base[1]); edge.update((t, 0) for t in ids_of(sb, (1, 2, 3)))
    add("edge", base[0], edge, base[2])
    six = dict(base[0]); six.update((t, 0) for t in ids_of(sa, (1, 2, 3, 4, 5, 6)))
    add("six-tasks", six, base[1], base[2])
    seven = dict(six); seven["a07"] = 2
    add("seven", seven, base[1], base[2])
    far = (all_pass(sa, fail=ids_of(sa, range(13, 31))), all_pass(sb, fail=ids_of(sb, range(9, 21))), all_pass(sc, fail=ids_of(sc, (3, 4, 5, 6))))
    add("far", *far)
    k5a = dict((t, 5 if v else 0) for t, v in base[0].items()); k5a["a01"] = 0
    add("k5", k5a, dict((t, 5 if v else 0) for t, v in base[1].items()), dict((t, 5 if v else 0) for t, v in base[2].items()),
        a={"k": 5}, b={"k": 5}, c={"k": 5})
    kd = dict((t, 5 if v else 0) for t, v in base[0].items()); kd["a02"] = 0
    add("k-differs", kd, base[1], base[2], a={"k": 5})
    add("incomplete", base[0], base[1], base[2], a={"only": ids_of(sa, range(1, 21))})
    mixed_k = dict((t, 5 if t in ids_of(sa, range(1, 6)) else 3) for t in sa.ids)
    add("mixed-k", dict((t, mixed_k[t] if base[0][t] else 0) for t in sa.ids), base[1], base[2], a={"k": mixed_k})
    add("no-suite-c", base[0], base[1], None)
    add("k1", dict((t, 1 if v else 0) for t, v in base[0].items()), dict((t, 1 if v else 0) for t, v in base[1].items()),
        dict((t, 1 if v else 0) for t, v in base[2].items()), a={"k": 1}, b={"k": 1}, c={"k": 1})
    add("other-budget", base[0], base[1], base[2], b={"meta": {"num_predict": 2 * BUDGET, "engine": "ollama"}})
    return suites, rows


def part_table():
    section("a constructed table: leader, tie, margin, incomplete, mixed k, missing suite")
    suites, rows = constructed()
    table = A.build_table(suites, rows)
    m = dict((r["model"], r) for r in table["models"])
    leader = m["leader"]
    exp_leader = (27 / 30.0 + 18 / 20.0 + 5 / 6.0) / 3.0
    check(abs(leader["I"] - exp_leader) < 1e-12, "I of the leader is %r, expected %r" % (leader["I"], exp_leader))
    check(leader["suites"]["a"]["n"] == 30 and "a_annulled" not in leader["suites"]["a"]["p"],
          "the annulled task is counted (n = %s)" % leader["suites"]["a"]["n"])
    check(abs(leader["suites"]["a"]["mean"] - 0.9) < 1e-12, "the annulled task moved the suite score")
    check(table["suites"][0]["annulled"].get("a_annulled", {}).get("reason") == "constructed", "the annulled task is not listed")
    ranked = sorted(r["model"] for r in table["models"] if r["ranked"])
    check(ranked == sorted(["leader", "tie", "near-in", "four-tasks", "near-out", "edge", "six-tasks", "seven", "far", "k5", "k-differs"]),
          "ranked models: %s" % ranked)
    why = dict((r["model"], " | ".join(r["why_unranked"])) for r in table["models"] if not r["ranked"])
    check("20 of 30 tasks attempted" in why.get("incomplete", ""), "incomplete: %s" % why.get("incomplete"))
    check("cells hold 3 to 5 samples" in why.get("mixed-k", "") and m["mixed-k"]["k"] == "3-5 MIXED",
          "mixed-k: %s / k %s" % (why.get("mixed-k"), m["mixed-k"]["k"]))
    check(why.get("no-suite-c") == "c no rows", "no-suite-c: %s" % why.get("no-suite-c"))
    check("stage one asks for 3" in why.get("k1", ""), "k1: %s" % why.get("k1"))
    check("token budget 2000, the suite's is 1000" in why.get("other-budget", ""), "other-budget: %s" % why.get("other-budget"))
    for name in why:
        check(m[name]["I"] is None and m[name]["league"] is None and m[name]["interval"] is None,
              "%s is unranked but carries a score, a league or an interval" % name)
    check(m["incomplete"]["suites"]["a"]["mean"] is None and m["incomplete"]["suites"]["a"]["partial_mean"] is not None,
          "an incomplete suite has a suite score")
    check(m["k-differs"]["ranked"] and m["k-differs"]["k"] == "5/3/3 DIFFERS" and m["k-differs"]["flags"],
          "k that differs between suites: ranked %s, k %r, flags %s" % (m["k-differs"]["ranked"], m["k-differs"]["k"], m["k-differs"]["flags"]))
    check(m["k5"]["k"] == "5" and m["leader"]["k"] == "3", "k next to the model: %r, %r" % (m["k5"]["k"], m["leader"]["k"]))
    # the interval contains I
    for r in table["models"]:
        if r["ranked"]:
            check(r["interval"][0] <= r["I"] <= r["interval"][1], "%s: I %.4f outside its interval %s" % (r["model"], r["I"], r["interval"]))
            check(r["interval"][0] < r["I"] < r["interval"][1], "%s: the interval is degenerate %s" % (r["model"], r["interval"]))
    # The league is what the construction says, by the rule of 2026-12-11 (external audit, 1.1; THE LEAGUE in the
    # head of aggregate.py): a model leaves the league of the leader(s) only when the paired 95% interval excludes 0
    # AND the sign-flip p-value, ADJUSTED BY HOLM over the ten comparisons with the leader, is below 0.05. Ten
    # comparisons: only "far" leaves (p < 0.001). Six tasks in one direction (p = 0.03125, 8 x 0.03125 = 0.25
    # adjusted) and seven (p = 2/128, 9 x 2/128 = 0.140625) stay - under the rule of 2026-12-08 they were league 2.
    # (The reviewer's example of 2026-12-08 - four and five tasks stay, six leave - is asked of two-model tables
    # below, where the family is one comparison and Holm changes nothing.)
    exp_league = {"leader": 1, "tie": 1, "near-in": 1, "four-tasks": 1, "near-out": 1, "edge": 1, "k5": 1, "k-differs": 1,
                  "six-tasks": 1, "seven": 1, "far": 2}
    got_league = dict((r["model"], r["league"]) for r in table["models"] if r["ranked"])
    check(got_league == exp_league, "leagues: %s" % got_league)
    check(leader["vs_leader"]["is_leader"] and m["far"]["vs_leader"]["is_leader"] and not m["six-tasks"]["vs_leader"]["is_leader"]
          and leader["vs_leader"]["co_leaders"] == [] and m["far"]["vs_leader"]["co_leaders"] == [],
          "league leaders: leader and far, each alone")
    # the rule, checked on every ranked model against the interval and the p-values the table itself carries
    for r in table["models"]:
        if r["ranked"] and not r["vs_leader"]["is_leader"]:
            d = r["vs_leader"]
            off = d["lo"] > 1e-12 or d["hi"] < -1e-12
            check(not d["separated"] and d["interval_excludes_0"] == off and d["p_below"] == (d["p"] < 0.05)
                  and d["holm_family"] == 10 and d["p_holm"] >= d["p"] and not (off and d["p_holm"] < 0.05 and not d["separated_alone"]),
                  "%s is in league %s although the interval to that league's leader excludes 0 and its Holm p is below 0.05: %s"
                  % (r["model"], r["league"], d))
            if not off:
                want = "the interval of the paired difference includes 0"
            elif d["p"] >= 0.05:
                want = "the interval of the paired difference excludes 0, but the sign-flip p-value (%.4g) is not below 0.05" % d["p"]
            else:
                want = ("the interval of the paired difference excludes 0 and the sign-flip p-value is %.4g, but adjusted for the 10 "
                        "comparisons with the leader (Holm) it is %.4g, not below 0.05" % (d["p"], d["p_holm"]))
            check(d["because"] == want, "%s: the table gives another reason for its league than its numbers do: %r" % (r["model"], d["because"]))
        if r["ranked"] and r["league"] != 1:
            t = r["vs_top"]
            check(t["separated"] and t["interval_excludes_0"] and t["p_below"] and t["lo"] > 1e-12 and t["p"] < 0.05,
                  "%s is outside league 1 although its interval to the leader includes 0 or p is not below 0.05: %s" % (r["model"], t))
    six, seven = m["six-tasks"]["vs_leader"], m["seven"]["vs_leader"]
    check(abs(six["p"] - 0.03125) < 1e-12 and abs(six["p_holm"] - 0.25) < 1e-12 and six["separated_unadjusted"]
          and abs(seven["p"] - 2 / 128.0) < 1e-12 and abs(seven["p_holm"] - 9 * 2 / 128.0) < 1e-12 and seven["separated_unadjusted"]
          and m["far"]["vs_top"]["p"] < 0.001,
          "Holm over the ten comparisons: seven 2/128 -> 0.140625 (the second smallest p of ten: x 9), six-tasks 0.03125 -> 0.25 "
          "(the third: x 8): %s / %s"
          % (six.get("p_holm"), seven.get("p_holm")))
    vs = m["tie"]["vs_leader"]
    check(vs["lo"] <= 0 <= vs["hi"] and "includes 0" in vs["because"], "tie: the interval of the paired difference must include 0: %s" % vs)
    vs = m["near-in"]["vs_leader"]
    check(vs["lo"] <= 1e-12 and abs(vs["p"] - 0.25) < 1e-12 and vs["differ"] == 3, "near-in (3 tasks, one direction): %s" % vs)
    # FOUR tasks of 30 in one direction - the reviewer's case: the percentile interval excludes 0 (a resample
    # misses all four with a chance of (26/30)^30 = 1.4%), the exact two-sided sign-flip test gives p = 0.125.
    # Read alone the interval separated this model (the rule of 2026-12-07); it is NOT separated.
    vs = m["four-tasks"]["vs_leader"]
    check(vs["lo"] > 0 and vs["interval_excludes_0"] and abs(vs["p"] - 0.125) < 1e-12 and vs["p_how"] == "exact" and not vs["p_below"]
          and not vs["separated"] and m["four-tasks"]["league"] == 1 and vs["differ"] == 4 and "is not below 0.05" in vs["because"],
          "four-tasks (4 tasks, one direction): the interval excludes 0 and p = 0.125, so it stays in league 1: league %s, %s"
          % (m["four-tasks"]["league"], vs))
    # FIVE: interval off 0, p = 0.0625 - still not separated
    vs = m["near-out"]["vs_leader"]
    check(vs["lo"] > 0 and vs["interval_excludes_0"] and abs(vs["p"] - 0.0625) < 1e-12 and not vs["separated"] and m["near-out"]["league"] == 1
          and vs["leader"] == "leader" and "vs_top" not in m["near-out"],
          "near-out (5 tasks, one direction): the interval excludes 0 and p = 0.0625, so it stays in league 1: league %s, %s"
          % (m["near-out"]["league"], vs))
    # SIX: interval off 0 and p = 0.03125 - separated when it is the only comparison (a table of the leader and
    # six-tasks alone), not separated among ten (above); and the reviewer's four and five stay in either table
    alone = {}
    for name in ("four-tasks", "near-out", "six-tasks"):
        pair = dict((s, [r for r in rs if r["model"] in ("leader", name)]) for s, rs in rows.items())
        alone[name] = model_of(A.build_table(suites, pair), name)
    vs = alone["six-tasks"]["vs_top"]
    check(vs["lo"] > 0 and abs(vs["p"] - 0.03125) < 1e-12 and vs["interval_excludes_0"] and vs["p_below"] and vs["separated"]
          and alone["six-tasks"]["league"] == 2 and alone["four-tasks"]["league"] == 1 and alone["near-out"]["league"] == 1
          and abs(alone["near-out"]["vs_leader"]["p_holm"] - 0.0625) < 1e-12 and alone["near-out"]["vs_leader"]["holm_family"] == 1,
          "two-model tables: six-tasks (6 tasks, one direction, p = 0.03125) is separated from the leader, four and five tasks "
          "(p = 0.125, 0.0625) are not: %s" % dict((k, v["league"]) for k, v in alone.items()))
    vs = m["far"]["vs_top"]
    check(vs["separated"] and vs["p"] < 0.001, "far: separated from the leader: %s" % vs)
    check(m["seven"]["league"] == 1 and m["seven"]["vs_leader"]["leader"] == "leader" and "vs_top" not in m["seven"],
          "seven is in league 1, compared with the leader: %s" % m["seven"]["vs_leader"])
    rule = table["resampling"]
    check(rule.get("p_below") == 0.05 == A.P_BELOW and "only when BOTH hold" in rule["league_rule"] and "excludes 0" in rule["league_rule"]
          and "below 0.05" in rule["league_rule"] and "decides nothing" not in rule["league_rule"] and "adjusted by Holm" in rule["league_rule"]
          and "not below the lowest of those" in rule["league_rule"],
          "the table does not state the league rule with its two conditions, Holm and the reach down: %s" % rule)
    for r in table["models"]:
        if r["ranked"] and not r["vs_leader"]["is_leader"]:
            d = r["vs_leader"]
            check(abs(d["diff"] - (m[d["leader"]]["I"] - r["I"])) < 1e-9, "%s: paired difference %.6f is not I_leader - I" % (r["model"], d["diff"]))
            check(d["lo"] <= d["diff"] <= d["hi"], "%s: the paired interval does not contain the difference" % r["model"])
    # stage two follows the threshold AND league 1 (since 2026-12-11, external audit 1.1) - all of them, by rule
    st = table["stage_two"]
    check(abs(st["threshold"] - (exp_leader - 0.05)) < 1e-12 and st["leader"] == "leader", "stage two threshold %r" % st["threshold"])
    by_rule = sorted(r["model"] for r in table["models"] if r["ranked"] and (r["I"] >= exp_leader - 0.05 - 1e-12 or r["league"] == 1)
                     and r["k_min"] < 5)
    check(sorted(st["needs_k"]) == by_rule, "needs k = 5: %s, by the rule: %s" % (sorted(st["needs_k"]), by_rule))
    check(sorted(st["needs_k"]) == sorted(["leader", "tie", "near-in", "four-tasks", "edge", "k-differs", "near-out", "six-tasks", "seven"]),
          "needs k = 5: %s" % sorted(st["needs_k"]))
    check(abs((leader["I"] - m["edge"]["I"]) - 0.05) < 1e-12 and "edge" in st["needs_k"], "a model exactly at the margin is inside it")
    check(st["done"] == ["k5"] and m["k5"]["stage_two"] == "has k = 5", "k5 is inside the margin and done: %s" % st["done"])
    check(sorted(st["below"]) == ["far"], "below the margin and outside league 1: %s" % sorted(st["below"]))
    check(m["near-out"]["I"] < st["threshold"] and m["near-out"]["stage_two"] == "needs k = 5" and m["far"]["stage_two"] == "not needed"
          and m["leader"]["stage_two"] == "needs k = 5",
          "stage two text per model: near-out is below the margin but in league 1, so it needs k = 5; far does not")
    # reproducible, and a model's numbers do not depend on the others
    again = A.build_table(suites, rows)
    check(A.to_json(table) == A.to_json(again), "two runs on the same rows give different JSON")
    shuffled = {}
    rnd = random.Random(7)
    for s, rs in rows.items():
        by_model = {}
        for r in rs:
            by_model.setdefault(r["model"], []).append(r)
        names = sorted(by_model)
        rnd.shuffle(names)
        shuffled[s] = [r for n in names for r in by_model[n]]
    check(A.to_json(A.build_table(suites, shuffled)) == A.to_json(table), "the order of the models in the files changes the table")
    fewer = dict((s, [r for r in rs if r["model"] not in ("far", "tie")]) for s, rs in rows.items())
    t2 = dict((r["model"], r) for r in A.build_table(suites, fewer)["models"])
    pair = ("leader", "diff", "lo", "hi", "p", "interval_excludes_0", "separated_unadjusted")
    check(t2["leader"]["interval"] == leader["interval"]
          and [t2["near-out"]["vs_leader"][key] for key in pair] == [m["near-out"]["vs_leader"][key] for key in pair],
          "removing other models changed a model's interval or its paired comparison with the leader")
    # ... but Holm's adjustment is over the comparisons of the round, so the adjusted p-value depends on how many
    # models are compared with the leader (since 2026-12-11, external audit 1.1) - by design, and said in the table
    check(t2["near-out"]["vs_leader"]["holm_family"] == m["near-out"]["vs_leader"]["holm_family"] - 2
          and t2["near-out"]["vs_leader"]["p_holm"] <= m["near-out"]["vs_leader"]["p_holm"],
          "with two models fewer the family of Holm is two smaller and the adjusted p not larger: %s / %s"
          % (t2["near-out"]["vs_leader"]["holm_family"], m["near-out"]["vs_leader"]["holm_family"]))
    # the bootstrap of 2026-12-11 (deviations scaled by sqrt(n/(n-1)), the binomial floor; external audit 1.2) draws
    # the same resamples as before; its interval holds the one of 2026-12-07, (0.7499999999999999, 0.9722222222222221)
    golden = (0.7389620146863216, 0.9783375957115759)
    check(tuple(leader["interval"]) == golden and golden[0] < 0.7499999999999999 and 0.9722222222222221 < golden[1],
          "the leader's interval is %r; with seed %d it was %r - the resampling stream changed"
          % (tuple(leader["interval"]), A.RESAMPLING_SEED, golden))
    check(table["resampling"]["seed"] == A.RESAMPLING_SEED == 20261207 and table["resampling"]["bootstrap_replicates"] == 10000,
          "the seed and the number of replicates are not the ones stated")
    # weights
    w = A.build_table(suites, rows, weights={"a": 1, "b": 1, "c": 0})
    wm = dict((r["model"], r) for r in w["models"])
    check(wm["no-suite-c"]["ranked"] and abs(wm["leader"]["I"] - 0.9) < 1e-12 and not w["default_weights"],
          "a suite with weight 0 is not needed for a place; I = 0.9 at weights 1/1/0")
    check(table["default_weights"] and all(abs(v - 1 / 3.0) < 1e-12 for v in table["weights"].values()), "default weights of a constructed table")
    # (three constructed suites weigh the same, so here the index at equal weights is I itself; the five
    # suites of Benchmark v2.0 and their headline weights are in part_weights)
    check(all(r["I_equal"] is not None and abs(r["I_equal"] - r["I"]) < 1e-12 for r in table["models"] if r["ranked"])
          and all(r["I_equal"] is None for r in table["models"] if not r["ranked"]),
          "I_equal: a ranked model carries the index at equal weights, an unranked one carries none")
    # --unranked, --min-k, --compare
    u = dict((r["model"], r) for r in A.build_table(suites, rows, unranked={"leader": "run under other settings"})["models"])
    check(not u["leader"]["ranked"] and "by declaration" in " ".join(u["leader"]["why_unranked"]) and u["tie"]["league"] == 1
          and u["tie"]["vs_leader"]["is_leader"], "--unranked takes the model out of the ranking and the next one leads")
    k1 = dict((r["model"], r) for r in A.build_table(suites, rows, min_k=1)["models"])
    check(k1["k1"]["ranked"], "--min-k 1 ranks a k = 1 model")
    c = A.build_table(suites, rows, compare=[("six-tasks", "leader")])["comparisons"][0]
    check(abs(c["suites"]["a"]["in_tasks"][0] + 6.0) < 1e-9 and c["suites"]["a"]["b_better"] == 6 and "b" not in
          [s for s, v in c["suites"].items() if v["differ"]], "--compare six-tasks leader: %s" % c["suites"]["a"])
    # the printed table
    text = A.render_markdown(table)
    for line in text.splitlines():
        cols = [x.strip() for x in line.split("|")]
        if len(cols) > 6 and re.fullmatch(r"\d+", cols[1] or ""):
            i = float(cols[4])
            lo, hi = [float(x) for x in cols[5].split(" - ")]
            check(lo <= i <= hi, "printed I %s is outside the printed interval %s" % (cols[4], cols[5]))
            check(cols[6] == cols[4], "printed I at equal weights %s is not the printed I %s of a table with equal weights" % (cols[6], cols[4]))
    check("| unranked | incomplete |" in text and "INCOMPLETE 20/30" in text, "the printed table shows an incomplete model as such")
    head = [x.strip() for x in next(ln for ln in text.splitlines() if ln.startswith("| league |")).split("|")]
    check(head[1:8] == ["league", "model", "k", "I", "95% interval", "I at equal weights", "leader - model [95% interval], p"],
          "the columns of the printed table: %s" % head[1:8])
    check(len(set(ln.count("|") for ln in text.split("## Stage two")[0].splitlines() if ln.startswith("|"))) == 1,
          "the rows of the printed table do not all have the same number of columns")
    # the printed table says of a model whose interval is off 0 and whose p is not below 0.05 that it was not separated
    line = next(ln for ln in text.splitlines() if ln.startswith("| 1 | four-tasks |"))
    check(re.search(r"p = 0\.125, Holm p = [01]\.\d{3} - not separated: p is not below 0\.05 \|", line) is not None,
          "the printed row of four-tasks does not say why it was not separated: %s" % line)
    line = next(ln for ln in text.splitlines() if ln.startswith("| 1 | six-tasks |"))
    check("p = 0.031, Holm p = 0.250 - not separated: p adjusted by Holm is not below 0.05 |" in line,
          "the printed row of six-tasks (p 0.03125, 0.25 adjusted) does not say why it was not separated: %s" % line)
    line = next(ln for ln in text.splitlines() if ln.startswith("| 1 | near-in |"))
    check("p = 0.250" in line and "not separated" not in line, "the printed row of near-in (its interval includes 0): %s" % line)
    check("only when BOTH hold" in text and "below 0.05" in text and "decides nothing: places, intervals, leagues and stage two use I" in text
          and "adjusted by Holm" in text and "never below the binomial variance" in text,
          "the head of the printed table does not state the league rule, the interval, or what the index at equal weights is for")
    printed = re.search(r"^Needs k = 5: (.*)\.$", text, re.M)
    check(printed is not None and printed.group(1).split(", ") == st["needs_k"] and len(st["needs_k"]) == 9,
          "the printed stage-two list is %r, the table's is %s" % (printed.group(1) if printed else None, st["needs_k"]))
    printed = re.search(r"^Below the margin, k = 3 is enough: (.*)\.$", text, re.M)
    check(printed is not None and printed.group(1).split(", ") == st["below"], "the printed list of models below the margin")
    check("annulled and in no count: a_annulled" in text, "the annulled task is printed")
    # a table over fewer suites than Benchmark v2.0 has says which were left out
    check(A.suites_left_out(["reasoning", "text"]) == ["coding", "longctx_code", "agentic"] and A.suites_left_out(A.SUITE_ORDER) == []
          and A.suites_left_out(["coding", "reasoning", "text", "longctx_code"]) == ["agentic"],
          "suites_left_out: %s" % A.suites_left_out(["reasoning", "text"]))
    part = A.render_markdown(dict(table, suites_left_out=["agentic"]))
    check("NOTE: this table covers 3 of the 4 suites of Benchmark v2.0; left out: agentic. Its I, places and leagues are those of "
          "the suites named above, not of the full table." in part, "a table that leaves a suite out does not say so in its head")
    check("left out" not in text and "left out" not in A.render_markdown(dict(table, suites_left_out=[])),
          "a table that leaves no suite out says that it does")
    json.loads(A.to_json(table))
    check("_scored" not in json.loads(A.to_json(table)), "the per-sample detail leaked into the JSON")
    return suites, rows


def part_weights():
    """The five suites of Benchmark v2.0 under their headline weights (decision of 2026-12-08), on
    constructed suites that carry their names and their numbers of tasks."""
    section("the headline weights of the five suites, and the index at equal weights next to them")
    sizes = {"coding": 30, "reasoning": 28, "text": 22, "longctx_code": 6, "agentic": 6}
    want = {"coding": 0.25, "reasoning": 0.25, "text": 0.20, "longctx_code": 0.15, "agentic": 0.15}
    check(A.DEFAULT_WEIGHTS == want and A.default_weights(A.SUITE_ORDER) == want and abs(sum(want.values()) - 1.0) < 1e-12
          and A.WEIGHTS_FIXED == "2026-12-08",
          "the headline weights are coding 0.25, reasoning 0.25, text 0.20, longctx_code 0.15, agentic 0.15, fixed on 2026-12-08: %s"
          % A.default_weights(A.SUITE_ORDER))
    check(abs(want["longctx_code"] + want["agentic"] - 0.30) < 1e-12 and abs(want["agentic"] / 6 - 1 / 40.0) < 1e-12
          and abs(want["coding"] / 30 - 1 / 120.0) < 1e-12,
          "the twelve tasks of the two six-task suites carry 30% of I; one of them moves I by 1/40, a coding task by 1/120")
    check(A.equal_weights(want) == dict((s, 0.2) for s in A.SUITE_ORDER) and A.equal_weights({"a": 0.7, "b": 0.3, "c": 0.0}) == {"a": 0.5, "b": 0.5, "c": 0.0},
          "equal_weights: the same weight for every suite that is part of I, none for a suite with weight 0")
    # a table over fewer suites: the weights of its suites, scaled to sum to 1
    part = A.default_weights(["reasoning", "text"])
    check(abs(part["reasoning"] - 0.25 / 0.45) < 1e-12 and abs(part["text"] - 0.20 / 0.45) < 1e-12, "the weights of a two-suite table: %s" % part)
    suites = [make_suite(name, sizes[name]) for name in A.SUITE_ORDER]
    by = dict((s.name, s) for s in suites)
    rows = dict((name, []) for name in A.SUITE_ORDER)

    def add(model, **passed):                       # passed: {suite: number of tasks passed in all three samples}
        for name in A.SUITE_ORDER:
            s = by[name]
            rows[name] += make_rows(model, s, dict((tid, 3 if i < passed[name] else 0) for i, tid in enumerate(s.ids)))
    # "big" is better where the weight is: 0.25 * 0.8 + 0.25 + 0.20 + 0.15 * 0.5 + 0.15 * 0.5 = 0.80; equal weights 0.76
    add("big", coding=24, reasoning=28, text=22, longctx_code=3, agentic=3)
    # "small" is perfect on the two six-task suites: 0.15 + 0.1875 + 0.10 + 0.15 + 0.15 = 0.7375; equal weights 0.77
    add("small", coding=18, reasoning=21, text=11, longctx_code=6, agentic=6)
    # one task less than "big" in coding, and one task less in agentic
    add("big-minus-coding", coding=23, reasoning=28, text=22, longctx_code=3, agentic=3)
    add("big-minus-agentic", coding=24, reasoning=28, text=22, longctx_code=3, agentic=2)
    table = A.build_table(suites, rows)
    m = dict((r["model"], r) for r in table["models"])
    check(table["default_weights"] and table["weights"] == want and table["equal_weights"] == dict((s, 0.2) for s in A.SUITE_ORDER)
          and table["weights_fixed"] == "2026-12-08", "a table over the five suites uses the headline weights: %s" % table["weights"])
    check(abs(m["big"]["I"] - 0.80) < 1e-12 and abs(m["big"]["I_equal"] - 0.76) < 1e-12 and abs(m["small"]["I"] - 0.7375) < 1e-12
          and abs(m["small"]["I_equal"] - 0.77) < 1e-12,
          "I under the headline weights and I at equal weights: big %r / %r, small %r / %r"
          % (m["big"]["I"], m["big"]["I_equal"], m["small"]["I"], m["small"]["I_equal"]))
    check(abs((m["big"]["I"] - m["big-minus-coding"]["I"]) - 1 / 120.0) < 1e-12 and abs((m["big"]["I"] - m["big-minus-agentic"]["I"]) - 1 / 40.0) < 1e-12,
          "one coding task moves I by 1/120, one agentic task by 1/40: %r, %r"
          % (m["big"]["I"] - m["big-minus-coding"]["I"], m["big"]["I"] - m["big-minus-agentic"]["I"]))
    # EVERYTHING THAT DECIDES USES I. At equal weights "small" would lead (0.77 against 0.76); the table is
    # led by "big", its order is that of I, and stage two takes its leader and its threshold from I.
    order = [r["model"] for r in table["models"]]
    # (small is below the margin of I; it needs k = 5 all the same because the data do not tell it from the leader -
    # league 1, since 2026-12-11 - not because of the index at equal weights, at which it would lead)
    check(order[0] == "big" and order.index("small") > order.index("big-minus-agentic") and table["stage_two"]["leader"] == "big"
          and abs(table["stage_two"]["threshold"] - 0.75) < 1e-12 and m["small"]["I"] < table["stage_two"]["threshold"]
          and m["small"]["league"] == 1 and "small" in table["stage_two"]["needs_k"]
          and m["small"]["I_equal"] > m["big"]["I_equal"],
          "the order of the table and stage two follow I, not the index at equal weights: order %s, stage two %s" % (order, table["stage_two"]))
    # (These two checks say that the POINT estimates agree. They cannot fail for an interval resampled at other
    # weights - every interval is widened to contain its point estimate; the weights of the two intervals and
    # of the sign-flip test are pinned by the three values known by hand further down.)
    for r in table["models"]:
        check(r["interval"][0] <= r["I"] <= r["interval"][1], "%s: I %.4f is outside its interval %s (headline weights)" % (r["model"], r["I"], r["interval"]))
        if not r["vs_leader"]["is_leader"]:
            d = r["vs_leader"]
            check(abs(d["diff"] - (m[d["leader"]]["I"] - r["I"])) < 1e-9,
                  "%s: the paired difference %.6f is not I_leader - I under the headline weights" % (r["model"], d["diff"]))
    d = A.paired_difference(dict((s, m["big"]["suites"][s]["p"]) for s in A.SUITE_ORDER),
                            dict((s, m["small"]["suites"][s]["p"]) for s in A.SUITE_ORDER), table["weights"], "big", "small")
    check(abs(d["diff"] - 0.0625) < 1e-12, "big minus small under the headline weights is 0.0625: %r" % d["diff"])
    # ---- THE INTERVAL OF I, THE INTERVAL OF A PAIRED DIFFERENCE AND THE SIGN-FLIP TEST USE THE WEIGHTS OF I
    # (repair of 2026-12-08: no check failed when one of the three was computed as if every suite counted one
    # fifth). Three values known by hand, each of which comes out differently at other weights - asked of the
    # three functions and of a table.
    def perfect(**worse):                           # worse: {suite: (indices of tasks that always fail)}
        return dict((name, dict((tid, 0.0 if i in worse.get(name, ()) else 1.0) for i, tid in enumerate(by[name].ids))) for name in A.SUITE_ORDER)
    # 1. Perfect but for three of the six agentic tasks, which always fail: I = 1 - 0.15 / 2 = 0.925. A resample of
    # that suite passes X of 6 with X binomial(6, 1/2): P(X = 0) = 1/64 = 1.6% is below the 2.5% of a tail and
    # P(X <= 1) = 7/64 = 10.9% is above it, so the percentiles are X = 1 and X = 5. Since 2026-12-11 the deviations
    # of a suite are scaled by f = sqrt(6/5) (external audit, 1.2) - the agentic mean of a resample is 1/2 + (X/6 - 1/2) f -
    # so the interval is 0.85 + 0.15 (1/2 - f/3) = 0.870229 to 0.85 + 0.15 (1/2 + f/3) = 0.979771. (Without f: 0.875
    # to 0.975, the figures of 2026-12-08; at one fifth per suite: 0.8333 to 0.9667.) This is the bootstrap WITHOUT
    # the variance floor (floor=False); with it, the four suites that pass everything widen the interval (below).
    half = perfect(agentic=(0, 1, 2))
    f = math.sqrt(6 / 5.0)
    by_lo, by_hi = 0.85 + 0.15 * (0.5 - f / 3.0), 0.85 + 0.15 * (0.5 + f / 3.0)
    i, lo, hi = A.score_interval(half, want, "half-agentic", floor=False)
    check(abs(i - 0.925) < 1e-12 and abs(lo - by_lo) < 1e-12 and abs(hi - by_hi) < 1e-12,
          "the interval of I is resampled under the weights of I: I %.6f, interval %.6f to %.6f (by hand: 0.925, %.6f to %.6f)"
          % (i, lo, hi, by_lo, by_hi))
    i_f, lo_f, hi_f = A.score_interval(half, want, "half-agentic", k_by_suite=dict((s, 3) for s in A.SUITE_ORDER))
    check(i_f == i and lo_f < lo and hi_f > hi and hi_f <= 1.0,
          "... and with the floor (k = 3) the suites that pass every sample add their binomial variance: %.6f to %.6f" % (lo_f, hi_f))
    # 2. Its paired difference to a perfect model: 0.075, from 0.15 (1/2 - f/3) = 0.020229 to 0.15 (1/2 + f/3) = 0.129771
    # (0.025 to 0.125 without f; the paired interval has no floor: where every task is equal the difference is 0)
    d = A.paired_difference(perfect(), half, want, "perfect", "half-agentic")
    pd_lo, pd_hi = 0.15 * (0.5 - f / 3.0), 0.15 * (0.5 + f / 3.0)
    check(abs(d["diff"] - 0.075) < 1e-12 and abs(d["lo"] - pd_lo) < 1e-12 and abs(d["hi"] - pd_hi) < 1e-12 and d["p"] == 0.25,
          "the interval of a paired difference is resampled under the weights of I: %+.6f [%+.6f, %+.6f], p %r (by hand: +0.075 "
          "[%+.6f, %+.6f], p 0.25)" % (d["diff"], d["lo"], d["hi"], d["p"], pd_lo, pd_hi))
    # 3. The sign-flip test. One model fails three coding tasks (each 1/120 of I), the other two agentic tasks (each
    # 1/40): in units of 1/120 the differences are -1, -1, -1, +3, +3, their sum +3. Of the 32 sign patterns 20
    # give a sum of 3 or more in absolute value: p = 0.625. (With a task of every suite counted alike - 5 : 1
    # instead of 3 : 1 - it would be 0.5.)
    three_coding, two_agentic = perfect(coding=(0, 1, 2)), perfect(agentic=(0, 1))
    d = A.paired_difference(three_coding, two_agentic, want, "three-coding", "two-agentic")
    by_hand = sum(1 for signs in itertools.product((1, -1), repeat=5) if abs(sum(x * y for x, y in zip(signs, (-1, -1, -1, 3, 3)))) >= 3) / 32.0
    check(by_hand == 0.625 and abs(d["p"] - 0.625) < 1e-12 and d["p_how"] == "exact" and abs(d["diff"] - 3 / 120.0) < 1e-12 and d["differ"] == 5,
          "the sign-flip p-value weighs a task as I does: p %r (by hand %r), difference %+.6f" % (d["p"], by_hand, d["diff"]))
    # ... and the same three values in a TABLE of the five suites (build_table hands the weights of I on)
    rows2 = dict((name, []) for name in A.SUITE_ORDER)
    for model, worse in (("perfect", {}), ("half-agentic", {"agentic": (0, 1, 2)}), ("three-coding", {"coding": (0, 1, 2)}),
                         ("two-agentic", {"agentic": (0, 1)})):
        for name in A.SUITE_ORDER:
            rows2[name] += make_rows(model, by[name], dict((tid, 0 if i in worse.get(name, ()) else 3) for i, tid in enumerate(by[name].ids)))
    t2 = A.build_table(suites, rows2, compare=[("three-coding", "two-agentic")])
    h = model_of(t2, "half-agentic")
    check(abs(h["I"] - 0.925) < 1e-12 and [h["interval"][0], h["interval"][1]] == [lo_f, hi_f] and abs(h["I_equal"] - 0.9) < 1e-12,
          "in a table: the interval of half-agentic is the one score_interval gives with the k of its cells (3), %.6f to %.6f, "
          "around 0.925 (I at equal weights 0.9): %r %r %r" % (lo_f, hi_f, h["I"], h["interval"], h["I_equal"]))
    v = h["vs_leader"]
    check(v["leader"] == "perfect" and abs(v["diff"] - 0.075) < 1e-12 and abs(v["lo"] - pd_lo) < 1e-12 and abs(v["hi"] - pd_hi) < 1e-12
          and v["p"] == 0.25 and h["league"] == 1 and v["interval_excludes_0"] and not v["separated"],
          "in a table: perfect minus half-agentic is +0.075 [%+.6f, %+.6f], p = 0.25 - three tasks, not separated: %s" % (pd_lo, pd_hi, v))
    c = t2["comparisons"][0]["I"]
    check(abs(c["p"] - 0.625) < 1e-12 and c["p_how"] == "exact" and abs(c["diff"] - 0.025) < 1e-12,
          "in a table: three-coding minus two-agentic is +0.025 with p = 0.625: %r, %r" % (c["diff"], c["p"]))
    text = A.render_markdown(table)
    check("I = 0.25 x coding + 0.25 x reasoning + 0.2 x text + 0.15 x longctx_code + 0.15 x agentic (the headline weights, fixed on "
          "2026-12-08, before any row of Benchmark v2.0 existed)." in text
          and "\"I at equal weights\" (0.2 x coding + 0.2 x reasoning + 0.2 x text + 0.2 x longctx_code + 0.2 x agentic) is printed next "
              "to I for information and decides nothing" in text,
          "the head of the table does not name the headline weights, when they were fixed, and the index at equal weights")
    line = [x.strip() for x in next(ln for ln in text.splitlines() if "| small |" in ln).split("|")]
    check(line[4] == "0.738" and line[6] == "0.770", "the printed row of small: I %s, I at equal weights %s" % (line[4], line[6]))
    doc = json.loads(A.to_json(table))
    check(abs(dict((r["model"], r) for r in doc["models"])["small"]["I_equal"] - 0.77) < 1e-12 and doc["equal_weights"]["agentic"] == 0.2
          and doc["weights"]["agentic"] == 0.15 and doc["weights_fixed"] == "2026-12-08",
          "the JSON carries the index at equal weights, both sets of weights and the date the weights were fixed")
    # other weights are said to be other weights; given equal weights, I is the index at equal weights
    eq = A.build_table(suites, rows, weights=dict((s, 1.0) for s in A.SUITE_ORDER))
    em = dict((r["model"], r) for r in eq["models"])
    check(not eq["default_weights"] and "(NOT the headline weights)." in A.render_markdown(eq) and eq["models"][0]["model"] == "small"
          and abs(em["small"]["I"] - 0.77) < 1e-12 and abs(em["small"]["I_equal"] - em["small"]["I"]) < 1e-12,
          "--weights with one fifth each: the table says they are not the headline weights, and small leads")
    two = A.build_table([by["reasoning"], by["text"]], {"reasoning": rows["reasoning"], "text": rows["text"]})
    check(two["default_weights"] and "(the default weights of these suites, scaled to sum to 1)." in A.render_markdown(two)
          and abs(two["weights"]["reasoning"] - 0.25 / 0.45) < 1e-12,
          "a table over two of the five suites uses their headline weights scaled to sum to 1 and says so")
    # the study's task sets are not the five suites: equal weights, said in the table
    note = A.build_table(suites, rows, weights=A.study_weights(suites), weights_note=A.STUDY_WEIGHTS_NOTE)
    check("(%s)." % A.STUDY_WEIGHTS_NOTE in A.render_markdown(note) and "equal weights" in A.STUDY_WEIGHTS_NOTE
          and A.study_weights(suites) == dict((s, 1.0) for s in A.SUITE_ORDER),
          "the weights of the --study table are equal and the table says why")
    # ... and THE COMMAND LINE does it (repair of 2026-12-08: the checks above ask the two helper functions, not
    # run()). `aggregate.py --study` is run on three constructed task sets that carry the names of the study's -
    # coding, reasoning, text - under the study's file names in a temporary folder; left to the headline weights
    # of those names it would print 0.357 / 0.357 / 0.286.
    tmp = tempfile.mkdtemp(prefix="v2agg_studyweights_")
    real_load = A.load_study_suites
    try:
        three = [make_suite(name, sizes[name]) for name in ("coding", "reasoning", "text")]
        for su in three:
            with open(os.path.join(tmp, A.STUDY_FILES[su.name]), "w", encoding="utf-8", newline="\n") as f:
                for r in make_rows("m", su, all_pass(su, fail=su.ids[:2])):
                    f.write(json.dumps(r) + "\n")
        A.load_study_suites = lambda bench=None: three

        def command(*more):
            real_out, sys.stdout = sys.stdout, io.StringIO()
            try:
                code = A.main(["--study", "--no-write", "--dir", tmp, "--replicates", "200"] + list(more))
                return code, sys.stdout.getvalue()
            finally:
                sys.stdout = real_out
        code, text = command()
        check(code == 0 and ("I = 0.333 x coding + 0.333 x reasoning + 0.333 x text (%s)." % A.STUDY_WEIGHTS_NOTE) in text
              and "| 1 | m [unpinned] |" in text,
              "`aggregate.py --study` weighs its three task sets equally and says why (exit %s):\n%s" % (code, text[:700]))
        code, text = command("--weights", "coding=2,reasoning=1,text=1")
        check(code == 0 and "I = 0.5 x coding + 0.25 x reasoning + 0.25 x text (NOT the headline weights)." in text,
              "`aggregate.py --study --weights ...` uses the weights it is given and says that they are not the headline "
              "weights (exit %s):\n%s" % (code, text[:700]))
    finally:
        A.load_study_suites = real_load
        shutil.rmtree(tmp, ignore_errors=True)


def part_interval_narrows():
    section("the interval narrows as k grows")
    rnd = random.Random(20261207)
    truth = [0.5] * 64
    widths = []
    for k in (1, 3, 9, 27):
        p = dict(("t%02d" % i, sum(1 for _ in range(k) if rnd.random() < q) / float(k)) for i, q in enumerate(truth))
        i, lo, hi = A.score_interval({"s": p}, {"s": 1.0}, "k%d" % k)
        check(lo <= i <= hi, "k = %d: I outside the interval" % k)
        widths.append(hi - lo)
    check(widths[0] > widths[1] > widths[2] > widths[3], "widths for k = 1, 3, 9, 27: %s" % ["%.3f" % w for w in widths])
    check(widths[0] > 1.5 * widths[1] and widths[1] > 1.5 * widths[2], "the interval should shrink by about sqrt(3) per step: %s" % widths)
    # Tasks that all have the same p: until 2026-12-11 they left no interval at all (width 0 - a model that passed
    # every sample had [1, 1]); now the suite's variance is never below the binomial variance of its pass rate
    # (external audit, 1.2): 60 passes of 90 samples, pbar = 60.5/91, a normal spread of pbar (1 - pbar) / 90
    flat = dict(("t%02d" % i, 2 / 3.0) for i in range(30))
    i, lo, hi = A.score_interval({"s": flat}, {"s": 1.0}, "flat", k_by_suite={"s": 3})
    pbar = 60.5 / 91.0
    half_width = 1.959964 * math.sqrt(pbar * (1 - pbar) / 90.0)
    check(lo < i < hi and abs((hi - lo) / 2.0 - half_width) < 0.1 * half_width,
          "tasks that all have the same p get the binomial interval of their pass rate: %r %r %r (half width by hand %.4f)" % (lo, i, hi, half_width))
    check(A.score_interval({"s": flat}, {"s": 1.0}, "flat") == (i, lo, hi) and A.infer_k(list(flat.values())) == 3,
          "the k of a suite is read from its pass fractions when the caller does not give it (2/3 -> 3)")
    full = dict(("t%02d" % i, 1.0) for i in range(30))
    i, lo, hi = A.score_interval({"s": full}, {"s": 1.0}, "full", k_by_suite={"s": 3})
    check(i == 1.0 == hi and lo < 0.99 and A.score_interval({"s": full}, {"s": 1.0}, "full", floor=False) == (1.0, 1.0, 1.0),
          "a model that passed every sample is no longer known to the last digit: [%.4f, %.4f] (without the floor [1, 1])" % (lo, hi))
    # the spread BETWEEN tasks does not go away with k: half the tasks always pass, half never
    split = dict(("t%02d" % i, float(i % 2)) for i in range(64))
    i, lo, hi = A.score_interval({"s": split}, {"s": 1.0}, "split")
    check(hi - lo > 0.2, "between-task spread: the interval is %.3f wide" % (hi - lo))
    # stratified: a suite with weight 0 contributes nothing
    i2, lo2, hi2 = A.score_interval({"s": split, "z": flat}, {"s": 1.0, "z": 0.0}, "split")
    check((i2, lo2, hi2) == (i, lo, hi), "a suite with weight 0 changed the interval")


def brute_signflip(d):
    d = [x for x in d if abs(x) > 1e-12]
    if not d:
        return 1.0
    obs = abs(sum(d)) - 1e-9
    hits = sum(1 for signs in itertools.product((1, -1), repeat=len(d)) if abs(sum(s * x for s, x in zip(signs, d))) >= obs)
    return hits / float(2 ** len(d))


def part_signflip():
    section("the sign-flip test")
    check(A.signflip_p([1 / 3.0] * 4)[0] == 0.125 and A.signflip_p([1 / 3.0] * 5)[0] == 0.0625 and A.signflip_p([1 / 3.0] * 6)[0] == 0.03125,
          "one-direction differences: 4, 5, 6 tasks must give 0.125, 0.0625, 0.03125")
    check(A.signflip_p([])[0] == 1.0 and A.signflip_p([0.0, 0.0])[0] == 1.0 and A.signflip_p([0.5, -0.5])[0] == 1.0, "no difference: p = 1")
    rnd = random.Random(3)
    worst = 0.0
    for _ in range(60):
        n = rnd.randint(1, 12)
        d = [rnd.choice((-1, -2, 1, 2, 3, 0)) / 3.0 * rnd.choice((1 / 30.0, 1 / 20.0, 1 / 6.0)) for _ in range(n)]
        worst = max(worst, abs(A.signflip_p(d)[0] - brute_signflip(d)))
    check(worst < 1e-12, "the split-in-two count differs from plain enumeration by %g" % worst)
    # more than 30 tasks that differ: still EXACT when the differences lie on a grid (whole multiples of one
    # unit - what pass fractions, task counts and decimal weights give); Monte-Carlo only where they do not
    p, how = A.signflip_p([0.01] * 40)
    check(how == "exact" and abs(p - 2.0 / 2 ** 40) < 1e-24, "40 one-direction differences on a grid: exactly 2 / 2^40, got %r %s" % (p, how))
    p, how = A.signflip_p([0.01] * 40, grid=False)
    check(how == "monte-carlo" and abs(p - 1.0 / (A.SIGNFLIP_DRAWS + 1)) < 1e-12, "the same without the grid: Monte-Carlo, %r %s" % (p, how))
    p, how = A.signflip_p([0.01, -0.01] * 20)
    check(p == 1.0, "40 balanced differences: %r %s" % (p, how))
    mixed = [0.01] * 20 + [-0.01] * 14
    exact = A.signflip_p(mixed)
    p1 = A.signflip_p(mixed, A._rng("x"), grid=False)
    p2 = A.signflip_p(mixed, A._rng("x"), grid=False)
    check(p1 == p2 and p1[1] == "monte-carlo" and 0.2 < p1[0] < 0.5, "the Monte-Carlo test is seeded: %r %r" % (p1, p2))
    # 34 values of +-1: the sum is 6 or more in absolute value for 2 * P(X >= 20) of the patterns, X binomial(34, 1/2)
    by_hand = 2.0 * sum(math.comb(34, j) for j in range(20, 35)) / 2 ** 34
    check(exact[1] == "exact" and abs(exact[0] - by_hand) < 1e-15 and abs(exact[0] - p1[0]) < 0.02,
          "34 differences on a grid: exact %r, counted by hand %r, Monte-Carlo %r" % (exact, by_hand, p1))
    # the count on a grid against plain enumeration (forced: exact_max=0 leaves the split in two halves out),
    # with the differences a table has - pass fractions of k = 3 and 5, the five suites' weights and task counts
    units = [w / n for w, n in ((0.25, 30), (0.25, 28), (0.20, 22), (0.15, 6), (0.15, 6))]
    worst, cases = 0.0, 0
    for _ in range(80):
        d = [rnd.choice((-5, -3, -2, -1, 1, 2, 3, 5)) / rnd.choice((3.0, 5.0, 15.0)) * rnd.choice(units) for _ in range(rnd.randint(1, 12))]
        if abs(sum(d)) < 1e-9:
            continue
        got = A.signflip_p(d, exact_max=0)
        cases += 1 if got[1] == "exact" else 0
        worst = max(worst, abs(got[0] - brute_signflip(d)))
    check(worst < 1e-12 and cases >= 70, "the count on a grid differs from plain enumeration by %g (%d cases counted exactly)" % (worst, cases))
    # a full-size comparison - 92 tasks, every one differs, k = 3 against k = 5 - is counted exactly
    full = [u * (rnd.randint(0, 5) / 5.0 - rnd.randint(0, 3) / 3.0) for u, n in zip(units, (30, 28, 22, 6, 6)) for _ in range(n)]
    p, how = A.signflip_p(full)
    pm, howm = A.signflip_p(full, A._rng("full"), grid=False)
    check(how == "exact" and howm == "monte-carlo" and abs(p - pm) < 0.02 and sum(1 for x in full if abs(x) > 1e-12) > 30,
          "92 tasks with pass fractions of k = 3 and k = 5: exact %r, Monte-Carlo %r" % ((p, how), (pm, howm)))
    # values on no common grid, more than 30 of them: Monte-Carlo, and it says so
    odd = [math.sqrt(q) / 1000.0 for q in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89,
                                            97, 101, 103, 107, 109, 113, 127, 131, 137)]
    check(A._on_a_grid(odd) is None and A.signflip_p(odd, A._rng("odd"))[1] == "monte-carlo", "33 values on no common grid are estimated")
    # THE LEAGUE RULE (2026-12-08; fourth external review, 3.3), on the reviewer's example: two models that
    # differ on exactly 4 tasks in one direction. The percentile interval is off 0 while the exact two-sided
    # test gives p = 0.125: NOT separated. Five tasks, p = 0.0625: not separated. Six, p = 0.03125: separated.
    for n in (30, 92):
        for tasks, p_exact, apart in ((4, 0.125, False), (5, 0.0625, False), (6, 0.03125, True)):
            a = dict(("t%02d" % i, 1.0) for i in range(n))
            b = dict(a)
            for i in range(tasks):
                b["t%02d" % i] = 2 / 3.0
            d = A.paired_difference({"s": a}, {"s": b}, {"s": 1.0}, "a", "b")
            check(d["lo"] > 0 and d["interval_excludes_0"] and d["p"] == p_exact and d["p_how"] == "exact" and d["p_below"] == apart
                  and d["separated"] == apart and d["differ"] == tasks,
                  "%d tasks of %d differ by one sample in one direction (interval off 0, p = %s): separated must be %s: %s"
                  % (tasks, n, p_exact, apart, d))
    # ... and a difference whose interval includes 0 does not separate
    a = dict(("t%02d" % i, 1.0) for i in range(30))
    b = dict(a, t00=0.0, t01=0.0, t02=0.0)
    d = A.paired_difference({"s": a}, {"s": b}, {"s": 1.0}, "a", "b")
    check(d["lo"] <= 1e-12 and not d["interval_excludes_0"] and not d["separated"], "three tasks of 30 in one direction: the interval includes 0: %s" % d)
    same = A.paired_difference({"s": a}, {"s": dict(a)}, {"s": 1.0}, "a", "b")
    check(not same["separated"] and same["diff"] == 0 and same["p"] == 1.0, "two identical models are not separated: %s" % same)
    none = A.paired_difference({"s": a}, {"z": dict(a)}, {"s": 0.5, "z": 0.5}, "a", "b")
    check(none["diff"] is None and none["p"] is None and not none["separated"] and not none["p_below"] and not none["interval_excludes_0"],
          "two models without a common task: no difference, no p-value, not separated: %s" % none)
    # the rule itself, on all four combinations - and with a p-value that is missing
    check(A.separation(0.01, 0.05, 0.03) == (True, True, True) and A.separation(-0.05, -0.01, 0.03) == (True, True, True),
          "interval off 0 and p below 0.05: separated")
    check(A.separation(0.01, 0.05, 0.125) == (True, False, False) and A.separation(0.01, 0.05, 0.0625) == (True, False, False)
          and A.separation(0.01, 0.05, 0.05) == (True, False, False), "interval off 0, p not below 0.05: not separated")
    check(A.separation(-0.01, 0.05, 0.01) == (False, True, False) and A.separation(0.0, 0.05, 0.001) == (False, True, False),
          "p below 0.05, interval includes 0: not separated")
    check(A.separation(-0.01, 0.05, 0.5) == (False, False, False), "neither: not separated")
    check(A.separation(0.01, 0.05, None) == (True, False, False) and A.separation(None, None, 0.01) == (False, True, False),
          "a p-value that is missing never separates, and neither does an interval that is missing")
    # P SMALL BUT THE INTERVAL INCLUDES 0, through paired_difference and a table. No constructed pair of
    # models gives this by itself: where the test is significant the percentile interval - the narrower of
    # the two - is off 0 as well (a search over 60 000 constructed pairs on 2026-12-08 found none). So the
    # interval is put in by hand, for the six-task pair above whose p is 0.03125.
    a = dict(("t%02d" % i, 1.0) for i in range(30))
    b = dict(a)
    for i in range(6):
        b["t%02d" % i] = 2 / 3.0
    s = make_suite("s", 30)
    pair = {"s": make_rows("first", s, all_pass(s)) + make_rows("second", s, dict((t, 2 if i < 6 else 3) for i, t in enumerate(s.ids)))}
    real_interval, real_p = A._percentile_interval, A.signflip_p
    try:
        A._percentile_interval = lambda values, level=A.LEVEL: (-0.01, 0.05)
        d = A.paired_difference({"s": a}, {"s": b}, {"s": 1.0}, "a", "b")
        check(d["p"] == 0.03125 and d["p_below"] and not d["interval_excludes_0"] and not d["separated"] and d["lo"] == -0.01,
              "p = 0.03125 and an interval that includes 0: not separated: %s" % d)
        t = A.build_table([s], pair)
        second = model_of(t, "second")
        check(second["league"] == 1 and second["vs_leader"]["because"] == "the interval of the paired difference includes 0"
              and second["vs_leader"]["p_below"], "... and in a table that model stays in league 1: %s" % second["vs_leader"])
    finally:
        A._percentile_interval = real_interval
    # ... and a missing p-value next to an interval that is off 0: the table keeps the model in the league
    # and prints that there is no p-value
    try:
        A.signflip_p = lambda values, rng=None, **kw: (None, None)
        t = A.build_table([s], pair)
        second = model_of(t, "second")
        check(second["league"] == 1 and second["vs_leader"]["interval_excludes_0"] and second["vs_leader"]["p"] is None
              and not second["vs_leader"]["separated"], "a missing p-value separated a model: %s" % second["vs_leader"])
        check("no p-value" in A.render_markdown(t), "a table with a missing p-value cannot be printed, or does not say that it is missing")
    finally:
        A.signflip_p = real_p
    t = A.build_table([s], pair)
    check(model_of(t, "second")["league"] == 2 and model_of(t, "second")["vs_top"]["separated"],
          "(without the two stand-ins the six-task pair is separated: league %s)" % model_of(t, "second")["league"])
    # a Monte-Carlo p-value is marked in the printed table, an exact one is not
    check(A._p(0.016, "monte-carlo") == "p = 0.016 (Monte-Carlo)" and A._p(0.016, "exact") == "p = 0.016" and A._p(0.0001) == "p < 0.001"
          and A._p(None) == "no p-value", "how a p-value is printed")
    # ... IN THE TABLE ITSELF, not only by the formatter (repair of 2026-12-08: render_markdown could stop
    # handing "how" on without a check failing). First with a stand-in that hands back an estimate: the row of
    # a model that stays with its leader, and the "to the top leader" text of a model outside league 1.
    try:
        A.signflip_p = lambda values, rng=None, **kw: (0.2, "monte-carlo")
        t = A.build_table([s], pair)
        row = next(ln for ln in A.render_markdown(t).splitlines() if "| second |" in ln)
        check(model_of(t, "second")["league"] == 1 and ", p = 0.200 (Monte-Carlo) - not separated: p is not below 0.05 |" in row,
              "the printed row of a model compared with its leader does not mark an estimated p-value: %s" % row)
        A.signflip_p = lambda values, rng=None, **kw: (0.016, "monte-carlo")
        t = A.build_table([s], pair)
        row = next(ln for ln in A.render_markdown(t).splitlines() if "| second |" in ln)
        check(model_of(t, "second")["league"] == 2 and "leader of league 2; to the top leader " in row and row.count(", p = 0.016 (Monte-Carlo) |") == 1,
              "the 'to the top leader' text of a model outside league 1 does not mark an estimated p-value: %s" % row)
    finally:
        A.signflip_p = real_p
    check("(Monte-Carlo)" not in A.render_markdown(A.build_table([s], pair)), "(an exact p-value is not marked: the same table without the stand-in)")
    # Then without a stand-in: two suites whose weights have no common unit (1 and the square root of 2), 36
    # tasks that differ in both directions. No exact count is possible, the test is estimated from the seeded
    # generator of the pair, and the table, its JSON and the printed comparison say so.
    u, w = make_suite("u", 20), make_suite("w", 20)
    off_grid = {}
    for su in (u, w):
        off_grid[su.name] = (make_rows("first", su, dict((tid, 2 if i < 7 else 3) for i, tid in enumerate(su.ids)))
                             + make_rows("second", su, dict((tid, 2 if 7 <= i < 18 else 3) for i, tid in enumerate(su.ids))))
    t = A.build_table([u, w], off_grid, weights={"u": 1.0, "w": math.sqrt(2.0)}, compare=[("first", "second")])
    second, text = model_of(t, "second"), A.render_markdown(t)
    row = next(ln for ln in text.splitlines() if "| second |" in ln)
    v = second["vs_leader"]
    check(v["p_how"] == "monte-carlo" and v["differ"] == 36 and 0.05 < v["p"] < 0.95 and second["league"] == 1
          and (", %s" % A._p(v["p"], "monte-carlo")) in row and "(Monte-Carlo)" in row,
          "36 differing tasks under weights without a common unit: the p-value is estimated and the printed row says so: %s / %s" % (v, row))
    doc = json.loads(A.to_json(t))
    check(dict((r["model"], r) for r in doc["models"])["second"]["vs_leader"]["p_how"] == "monte-carlo"
          and doc["comparisons"][0]["I"]["p_how"] == "monte-carlo" and ("sign-flip %s (monte-carlo)" % A._p(v["p"])) in text
          and A.build_table([u, w], off_grid, weights={"u": 1.0, "w": math.sqrt(2.0)})["models"][1]["vs_leader"]["p"] == v["p"],
          "the JSON and the printed comparison say that the p-value was estimated, and the same input gives the same estimate")


# the coding verdicts of the study, frozen: passes out of 3 per task, in the order of
# tests_all.json + tests_longctx.json (t01 ... t30, t_longctx_early, t_longctx_late)
STUDY_CODING = {
    ("inkling-2-mini:latest", "protocol"): "33323333331112333333333333331333",
    ("inkling-2-mini:latest", "unpinned"): "33333333332233333333333333333333",
    ("qwen4:latest", "protocol"): "33333333332333331323333332333333",
    ("qwen4:latest", "unpinned"): "33333333331333332133333332333333",
}
STUDY_OTHER = {
    "reasoning": {("inkling-2-mini:latest", "protocol"): "3333330333", ("inkling-2-mini:latest", "unpinned"): "3333330333",
                  ("qwen4:latest", "protocol"): "3333330333", ("qwen4:latest", "unpinned"): "3333330333"},
    "text": {("inkling-2-mini:latest", "protocol"): "3332333333", ("inkling-2-mini:latest", "unpinned"): "3333333333",
             ("qwen4:latest", "protocol"): "3333333333", ("qwen4:latest", "unpinned"): "3333333332"},
}
# the coordinator's figures (study_stats.py on the verdict file of 2026-12-06), in tasks of 32
STUDY_EXPECT = {"inkling-2-mini:latest": (8 / 3.0, 2 / 3.0, 5.0, 0.03125), "qwen4:latest": (-1 / 3.0, -7 / 3.0, 4 / 3.0, 1.0)}


def study_expect_now(diff, lo, hi):
    """The coordinator's interval as the bootstrap of 2026-12-11 gives it: the same resamples, the deviations
    of the 32 tasks scaled by sqrt(32/31) (external audit, 1.2) - so the bounds move away from the difference by
    that factor, and the difference and p stay."""
    f = math.sqrt(32 / 31.0)
    return diff + (lo - diff) * f, diff + (hi - diff) * f


def part_study_frozen():
    section("the study, frozen verdicts: the coordinator's figures")
    for model, (diff, lo, hi, p) in sorted(STUDY_EXPECT.items()):
        own = dict(("t%02d" % i, int(c) / 3.0) for i, c in enumerate(STUDY_CODING[(model, "unpinned")]))
        pinned = dict(("t%02d" % i, int(c) / 3.0) for i, c in enumerate(STUDY_CODING[(model, "protocol")]))
        d = A.paired_difference({"coding": own}, {"coding": pinned}, {"coding": 1.0}, model + " [unpinned]", model + " [protocol]")
        got = (d["diff"] * 32, d["lo"] * 32, d["hi"] * 32, d["p"])
        lo2, hi2 = study_expect_now(diff, lo, hi)
        check(all(abs(g - e) < 1e-6 for g, e in zip(got, (diff, lo2, hi2, p))),
              "%s, no sampler fields minus temperature 0.2: %+.2f [%+.2f, %+.2f], p = %.3f; the coordinator has %+.2f [%+.2f, %+.2f], "
              "p = %.3f, which is [%+.4f, %+.4f] with the deviations scaled by sqrt(32/31) as since 2026-12-11"
              % ((model,) + got + (diff, lo, hi, p, lo2, hi2)))
        print("      %s: %+.2f of 32, 95%% interval %+.2f to %+.2f, sign-flip p = %.3f" % ((model,) + got))


def part_study_live(cache_dir):
    section("the study, graded again by the published-table graders as they are now")
    files = dict((s, os.path.join(BENCH, f)) for s, f in A.STUDY_FILES.items())
    missing = [f for f in files.values() if not os.path.isfile(f)]
    if missing:
        note("study rows not found (%s): the live comparison was skipped" % ", ".join(missing))
        return
    try:
        suites = A.load_study_suites(BENCH)
    except A.InputError as e:
        note("the published-table graders could not be loaded (%s): the live comparison was skipped" % e)
        return
    rows = dict((s.name, A.read_rows(files[s.name])) for s in suites)
    cache = A.VerdictCache(os.path.join(cache_dir, "v2_aggregate_selftest_study_cache.json"), A.code_fingerprint(suites))
    table = A.build_table(suites, rows, split_arms=True, compare=A.study_pairs(rows), cache=cache,
                          weights=A.study_weights(suites), weights_note=A.STUDY_WEIGHTS_NOTE)     # as `aggregate.py --study` builds it
    try:
        cache.save()
    except OSError:
        pass
    check(all(abs(w - 1 / 3.0) < 1e-12 for w in table["weights"].values()) and ("(%s)." % A.STUDY_WEIGHTS_NOTE) in A.render_markdown(table),
          "the study's three task sets are weighted equally, and its table says why: %s" % table["weights"])
    # ... and that is what the COMMAND LINE prints on the real rows (the table above was built with the weights
    # this selftest handed in; the verdicts come from the cache it has just filled)
    real_out, sys.stdout = sys.stdout, io.StringIO()
    try:
        code = A.main(["--study", "--no-write", "--cache", cache.path])
        printed = sys.stdout.getvalue()
    finally:
        sys.stdout = real_out
    check(code == 0 and ("I = 0.333 x coding + 0.333 x reasoning + 0.333 x text (%s)." % A.STUDY_WEIGHTS_NOTE) in printed
          and printed == A.render_markdown(dict(table, files=dict((s.name, os.path.basename(files[s.name])) for s in suites), suites_left_out=[]),
                                           "Sampling study of 2026-12-05 (published-table graders)"),
          "`python aggregate.py --study --no-write` prints the table with equal weights that this selftest built (exit %s): %s"
          % (code, printed[:500]))
    models = dict((m["model"], m) for m in table["models"])
    check(sorted(models) == sorted("%s [%s]" % k for k in STUDY_CODING), "the study splits into: %s" % sorted(models))
    check(all(m["ranked"] and m["k"] == "3" for m in models.values()), "every arm of the study is a complete k = 3 run of the three suites")
    check([s["tasks"] for s in table["suites"]] == [32, 10, 10], "the study suites hold %s tasks" % [s["tasks"] for s in table["suites"]])
    frozen = dict(STUDY_OTHER, coding=STUDY_CODING)
    changed = []
    for s in suites:
        for (model, arm), digits in frozen[s.name].items():
            got = models["%s [%s]" % (model, arm)]["suites"][s.name]["p"]
            for tid, c in zip(s.ids, digits):
                if abs(got[tid] - int(c) / 3.0) > 1e-9:
                    cell = table["_scored"][s.name]["%s [%s]" % (model, arm)]["cells"][tid]
                    changed.append("%s / %s [%s] / %s: frozen %s/3, now %d/3 (%s)" % (
                        s.name, model, arm, tid, c, round(got[tid] * 3), " | ".join(sorted(set(x["reason"][:90] for x in cell["samples"] if not x["ok"]))) or "all pass"))
    if changed:
        note("the current graders give other verdicts than the frozen copy on %d cell(s) - reported, not a failure:" % len(changed))
        for line in changed:
            print("      " + line)
    else:
        print("      every one of the 208 cells has the frozen verdicts")
    for c in table["comparisons"]:
        model = c["a"][:c["a"].rindex(" [")]
        v = c["suites"]["coding"]
        got = (v["in_tasks"][0], v["in_tasks"][1], v["in_tasks"][2], v["p"])
        exp = STUDY_EXPECT[model]
        exp = (exp[0],) + study_expect_now(*exp[:3]) + (exp[3],)
        same = all(abs(g - e) < 1e-6 for g, e in zip(got, exp))
        print("      %s, coding, no sampler fields minus temperature 0.2: %+.2f of 32, 95%% interval %+.2f to %+.2f, sign-flip p = %.3f - %s"
              % ((model,) + got + ("the coordinator's figures" if same else "DIFFERS from the coordinator's %+.2f [%+.2f, %+.2f], p = %.3f" % exp,)))
        if not changed:
            check(same, "%s: the verdicts are the frozen ones but the figures differ from the coordinator's" % model)


def part_arms_and_sets():
    section("sampling arms, instance sets, cells that cannot be scored")
    s = make_suite("s", 4)
    own = make_rows("m", s, all_pass(s))
    pinned = [dict(r, sampling="protocol") for r in make_rows("m", s, {})]
    try:
        A.build_table([s], {"s": own + pinned})
        check(False, "a file with two sampling arms was scored")
    except A.InputError as e:
        check("2 sampling arms" in str(e), "two arms in one file: %s" % e)
    t = A.build_table([s], {"s": own + pinned}, split_arms=True, min_k=1)
    names = sorted(m["model"] for m in t["models"])
    check(names == ["m [protocol]", "m [unpinned]"], "--split-arms: %s" % names)
    by = dict((m["model"], m) for m in t["models"])
    check(by["m [unpinned]"]["I"] == 1.0 and by["m [protocol]"]["I"] == 0.0, "the arms are scored apart")
    t = A.build_table([s], {"s": own + pinned}, arm="unpinned")
    check([m["model"] for m in t["models"]] == ["m"] and t["models"][0]["I"] == 1.0 and any("left out" in n for n in t["notes"]),
          "--arm unpinned scores that arm only and says what it left out")
    s2 = make_suite("z", 4)
    try:
        A.build_table([s, s2], {"s": own, "z": [dict(r, sampling="protocol") for r in make_rows("m", s2, {})]})
        check(False, "files of different arms were made into one table")
    except A.InputError as e:
        check("different sampling arms" in str(e), "files of different arms: %s" % e)
    for label, arm in (("", "protocol"), ("protocol", "protocol"), ("vendor", "unpinned"), ("unpinned", "unpinned"),
                       ("vendor_declared", "unpinned"), ("engine_default", "unpinned"), ("vendor_card", "unpinned"),
                       ("unpinned: vendor_declared or engine_default", "unpinned"), ("Custom", "custom")):
        check(A.arm_of(label) == arm, "arm_of(%r) = %r" % (label, A.arm_of(label)))
    # the words of the unpinned arm are those of the runners' library (repro_meta.ps1, Get-BenchArm)
    lib = os.path.join(BENCH, "repro_meta.ps1")
    if os.path.isfile(lib):
        m = re.search(r"function Get-BenchArm\b.*?@\(([^)]*)\)\s*-contains", _read_any(lib), re.S)
        words = sorted(re.findall(r'"([^"]+)"', m.group(1))) if m else None
        check(words == sorted(A.UNPINNED_WORDS), "the labels of the unpinned arm: repro_meta.ps1 has %s, aggregate.py %s"
              % (words, sorted(A.UNPINNED_WORDS)))
    else:
        note("bench/repro_meta.ps1 is not there: the labels of the unpinned arm were not compared with it")
    # a file that holds the three labels of the unpinned arm is ONE arm - between models
    def card(rows, model="m", **values):
        out = []
        for r in rows:
            meta = dict(r["meta"])
            for name, v in values.items():
                meta["sampler_" + name], meta["sampler_%s_source" % name] = v, "card"
            out.append(dict(r, model=model, sampling="vendor_card", meta=meta))
        return out
    three = ([dict(r, model="declares", sampling="vendor_declared") for r in own]
             + [dict(r, model="default", sampling="engine_default") for r in own]
             + card(own, "carded", temperature=0.7, top_p=0.8))
    t = A.build_table([s], {"s": three})
    by = dict((m["model"], m) for m in t["models"])
    check(sorted(by) == ["carded", "declares", "default"] and all(m["ranked"] and m["league"] == 1 for m in by.values())
          and [by[n]["sampling"] for n in ("carded", "declares", "default")] == [["vendor_card"], ["vendor_declared"], ["engine_default"]]
          and t["suites"][0]["arms"] == {"unpinned": 36},
          "three models labelled vendor_declared, engine_default and vendor_card are one arm and one table: %s"
          % dict((n, (m["ranked"], m["sampling"])) for n, m in by.items()))
    check(A.row_arm({"meta": {"sampling": "engine_default"}}) == "unpinned" and A.row_arm({}) == "protocol", "row_arm reads meta.sampling")
    # ... and ONE sampler setting within a model: the samples of a cell are pooled, so a file in which one
    # model has rows under two labels is refused (the first version scored it and listed both labels)
    def refused(rows, **kw):
        try:
            A.build_table([s], {"s": rows}, **kw)
        except A.InputError as e:
            return str(e)
        return ""
    half = lambda label: [dict(r, sampling=label) if r["sample"] == 3 else r for r in own]     # own: vendor_declared
    why = refused(half("engine_default"))
    check("rows of m under 2 sampler settings of the sampling arm 'unpinned' (engine_default, 4 row(s); vendor_declared, 8 row(s))" in why
          and "MIXED_LABELS" in why and "Nothing was scored" in why,
          "one model with vendor_declared and engine_default rows in one file was scored: %r" % why[:300])
    why = refused(half("vendor_card"))
    check("under 2 sampler settings" in why and "vendor_card [no value with the source 'card'], 4 row(s)" in why,
          "one model with vendor_declared and vendor_card rows in one file was scored: %r" % why[:300])
    check("under 2 sampler settings" in refused(half("engine_default"), split_arms=True),
          "--split-arms is no way around two sampler settings inside one arm")
    check("under 3 sampler settings" in refused([dict(r, sampling=("vendor_declared", "engine_default", "vendor_card")[r["sample"] - 1]) for r in own]),
          "one model under all three labels was scored")
    # the arm's name before the labels existed says nothing was sent: it may stand next to either
    # no-sampler label (the runners go on next to such rows), never next to a card's values
    for old in ("vendor", "unpinned"):
        check(refused(half(old)) == "" and refused([dict(r, sampling=old if r["sample"] == 3 else "engine_default") for r in own]) == "",
              "rows that say %r next to vendor_declared / engine_default rows of the same model are one setting" % old)
        why = refused([dict(r, sampling=old) if r["sample"] == 3 else r for r in card(own, temperature=0.7)])
        check("under 2 sampler settings" in why and ("'%s' (the arm's name before the labels existed), 4 row(s)" % old) in why,
              "rows that say %r next to vendor_card rows of the same model were scored: %r" % (old, why[:300]))
    # ... and the old name is those TWO WORDS, nothing that merely begins like one of them. arm_of reads
    # "unpinned: ..." as this arm too (it is what a dry run prints where a run writes the label), and the
    # version before the repair of 2026-12-07 took every such word for the old name: a model with
    # engine_default rows and 'unpinned:vendor_declared' rows was scored as one setting, and so were card
    # values under 'unpinned:vendor_card' next to engine_default. For the runners any stored word but
    # "vendor" and "unpinned" is another label (repro_meta.ps1, Get-BenchLabelCheck, $old).
    for word in ("unpinned:vendor_declared", "unpinned: engine_default", "unpinned:x"):
        for first in ("vendor_declared", "engine_default"):
            why = refused([dict(r, sampling=word if r["sample"] == 3 else first) for r in own])
            check("under 2 sampler settings" in why and ("%s, 4 row(s)" % word) in why and ("%s, 8 row(s)" % first) in why
                  and "before the labels existed" not in why,
                  "one model with %s rows and %r rows in one file was scored as one setting: %r" % (first, word, why[:300]))
        check(refused([dict(r, sampling=word) for r in own]) == "",
              "a model whose rows all say %r has one setting and must not be refused" % word)
        # the old name stands next to the two labels that send nothing, and next to nothing else
        why = refused([dict(r, sampling=word if r["sample"] == 3 else "vendor") for r in own])
        check("under 2 sampler settings" in why and "'vendor' (the arm's name before the labels existed), 8 row(s)" in why,
              "rows that say 'vendor' next to %r rows of the same model were scored: %r" % (word, why[:300]))
    why = refused([dict(r, sampling=("unpinned:a", "unpinned:b", "unpinned:a")[r["sample"] - 1]) for r in own])
    check("under 2 sampler settings" in why, "one model under 'unpinned:a' and 'unpinned:b' was scored: %r" % why[:300])
    why = refused([dict(r, sampling="unpinned:vendor_card") if r["sample"] == 3 else dict(r, sampling="engine_default", meta=own[0]["meta"])
                   for r in card(own, temperature=0.7)])
    check("under 2 sampler settings" in why and "unpinned:vendor_card, 4 row(s)" in why,
          "card values under the word 'unpinned:vendor_card' next to engine_default rows of the same model were scored: %r" % why[:300])
    check(refused([dict(r, sampling=("vendor", "unpinned", "vendor")[r["sample"] - 1]) for r in own]) == "",
          "rows that say 'vendor' and rows that say 'unpinned' are both the old name of the arm: one setting")
    old_words = getattr(A, "OLD_ARM_WORDS", ())
    check(old_words == ("vendor", "unpinned") and getattr(A, "NO_FIELD_LABELS", ()) == ("vendor_declared", "engine_default"),
          "the old name of the arm is the two words 'vendor' and 'unpinned'; it stands next to vendor_declared / engine_default only")
    if os.path.isfile(lib):
        src = _read_any(lib)
        m = re.search(r"function Get-BenchLabelCheck\b.*?\$old\s*=\s*@\(([^)\r\n]*)\)", src, re.S)
        words = []
        for item in (m.group(1).split(",") if m else []):
            item = item.strip()
            var = re.fullmatch(r"\$script:(\w+)", item)
            if var:
                d = re.search(r"^\$script:%s\s*=\s*\"([^\"]+)\"" % re.escape(var.group(1)), src, re.M)
                item = '"%s"' % d.group(1) if d else item
            words.append(item.strip('"'))
        check(sorted(words) == sorted(old_words),
              "what a row said before the labels existed: repro_meta.ps1 (Get-BenchLabelCheck, $old) has %s, aggregate.py %s"
              % (sorted(words), sorted(old_words)))
    # vendor_card rows of one model: the values that were sent must be the same; their spelling need not
    # be (the agentic harness stores what it is handed as text), and neither must the card's address
    spelled = [dict(r, meta=dict(r["meta"], sampler_temperature="0.70", sampler_card_url="https://example.invalid/b"))
               if r["sample"] == 3 else r for r in card(own, temperature=0.7, top_p=0.8)]
    check(refused(spelled) == "", "one card value spelled 0.7 and \"0.70\" is one setting: %r" % refused(spelled)[:200])
    other = [dict(r, meta=dict(r["meta"], sampler_temperature=0.6)) if r["sample"] == 3 else r for r in card(own, temperature=0.7, top_p=0.8)]
    why = refused(other)
    check("under 2 sampler settings" in why and "vendor_card [temperature 0.6, top_p 0.8], 4 row(s)" in why
          and "vendor_card [temperature 0.7, top_p 0.8], 8 row(s)" in why,
          "vendor_card rows of one model generated with two different temperatures were scored: %r" % why[:300])
    # a label the wrapper hands the agentic harness under meta.sampling_label counts like the label itself
    hidden = [dict((k, v) for k, v in dict(r, meta=dict(r["meta"], sampling="vendor", sampling_label="engine_default")).items() if k != "sampling")
              if r["sample"] == 3 else r for r in own]
    check("under 2 sampler settings" in refused(hidden), "a second label under meta.sampling_label was not seen")
    check(A.stored_label({"sampling": "Vendor_Card "}) == "vendor_card" and A.stored_label({"meta": {"sampling": "vendor", "sampling_label": "engine_default"}})
          == "engine_default" and A.stored_label({"meta": {"sampling": "vendor"}}) == "vendor" and A.stored_label({}) == "protocol",
          "stored_label reads the sampling field, else meta.sampling_label, else meta.sampling, else protocol")
    # rows that are not scored are not judged: --arm protocol leaves the unpinned rows out, mixed or not
    t = A.build_table([s], {"s": half("engine_default") + pinned}, arm="protocol", min_k=1)
    check([m["model"] for m in t["models"]] == ["m"] and t["models"][0]["I"] == 0.0, "--arm protocol next to an unpinned arm with two labels")
    check("under 2 sampler settings" in refused(half("engine_default") + pinned, arm="unpinned"), "--arm unpinned scores the arm with two labels")
    # rows of another instance set are not scored
    doc = {"seed": "live", "tests": s.tests}
    s3 = A.Suite("s", s.tests, s.grade, s.stop_kind, foreign=A._tests_seed_check(doc))
    foreign = [dict(r, meta=dict(r["meta"], tests_seed=20261205)) for r in own]
    t = A.build_table([s3], {"s": foreign})
    check(not t["models"][0]["ranked"] and "another instance set" in " ".join(t["models"][0]["why_unranked"]) and A.problems(t),
          "rows generated from another instance set must not be scored: %s" % t["models"][0]["why_unranked"])
    t = A.build_table([s3], {"s": [dict(r, meta=dict(r["meta"], tests_seed="live")) for r in own]})
    check(t["models"][0]["ranked"] and not A.problems(t), "rows of the right instance set are scored")
    # the agentic reading of "another set", asked of the function itself: the task fingerprint first, then
    # the seed entry the row carries. (In a table the agentic checker's no_verdict() catches the same rows
    # as cell errors, so without this a change of the second half would show in no check.)
    af = A.agentic_foreign(lambda test: "fp-of-" + test["id"], "live-aaaaaaaaaaaa")
    at = {"id": "t1"}
    stamped = lambda **meta: {"response": "x", "meta": dict({"instance": "fp-of-t1"}, **meta)}
    why = af(at, stamped(tests_seed="live-bbbbbbbbbbbb"))
    check(isinstance(why, str) and why.startswith(A.ANOTHER_SET) and "tests_seed live-bbbbbbbbbbbb" in why
          and "the tests file says live-aaaaaaaaaaaa" in why,
          "an agentic run with the task's fingerprint and the seed entry of another set is a run of another set: %r" % (why,))
    check(af(at, stamped(tests_seed="live-aaaaaaaaaaaa")) is None and af(at, stamped()) is None,
          "an agentic run with the task's fingerprint and this set's seed entry, or none, belongs to the set")
    why = af(at, stamped(instance="fp-of-another", tests_seed="live-aaaaaaaaaaaa"))
    check(isinstance(why, str) and why.startswith(A.ANOTHER_SET) and "another instance of the task" in why,
          "an agentic run with another task fingerprint is a run of another set whatever seed entry it carries: %r" % (why,))
    why = af(at, {"response": "x", "meta": {"tests_seed": "live-aaaaaaaaaaaa"}})
    check(isinstance(why, str) and why.startswith(A.NOT_RECORDED), "an agentic run without meta.instance records no set: %r" % (why,))
    check(af(at, {"ok_http": False, "meta": {}}) is None, "a transport failure holds no answer to any instance")
    # a cell with and without a sample index
    bad = own + [dict(own[0], sample=None)]
    del bad[-1]["sample"]
    t = A.build_table([s], {"s": bad})
    check(not t["models"][0]["ranked"] and "cannot be scored" in " ".join(t["models"][0]["why_unranked"]) and A.problems(t),
          "a mixed cell: %s" % t["models"][0]["why_unranked"])
    # an unknown test id is said; names that differ by :latest are said
    t = A.build_table([s], {"s": own + [dict(own[0], test_id="nope")] + make_rows("m:latest", s, all_pass(s))})
    check(any("not in the tests file" in f for f in model_of(t, "m")["flags"]) and any(":latest" in n for n in t["notes"]),
          "unknown test ids and :latest twins are reported")
    # a transport failure is a failed sample; an unusable row is not graded
    fail = [dict(r, ok_http=False, response="ERROR: timeout", _ok=True) if r["sample"] == 1 else r for r in own]
    t = A.build_table([s], {"s": fail})
    check(abs(t["models"][0]["I"] - 2 / 3.0) < 1e-12 and t["models"][0]["suites"]["s"]["no_answer"] == 4, "a transport failure is a failed sample")
    said = "s: 4 of 12 sample(s) hold no answer (a transport failure, an error text or an empty reply) and are scored as failed samples"
    check(t["models"][0]["flags"] == [said] and ("- m: " + said) in A.render_markdown(t),
          "the table does not say that samples without an answer were scored as failed: %s" % t["models"][0]["flags"])
    check(A.build_table([s], {"s": own})["models"][0]["flags"] == [], "a model whose every sample holds an answer carries no such note")
    # cost columns: medians over tasks of per-task medians
    cost = []
    for i, tid in enumerate(s.ids):
        cost += make_rows("m", s, all_pass(s), only=[tid], tokens=100 * (i + 1), seconds=float(i + 1))
    cost[0]["eval_count"] = None                        # an aborted generation carries no count
    v = A.build_table([s], {"s": cost})["models"][0]["suites"]["s"]
    check(v["tokens_median"] == 250 and v["seconds_median"] == 2.5, "medians: %s tokens, %s s" % (v["tokens_median"], v["seconds_median"]))
    kinds = [dict(r, _kind="cap") if r["sample"] == 2 and r["test_id"] == s.ids[0] else r for r in own]
    v = A.build_table([s], {"s": kinds})["models"][0]["suites"]["s"]
    check(v["unfinished"] == {"cap": 1} and v["samples"] == 12, "unfinished generations are counted by kind: %s" % v["unfinished"])
    # a results file with a line that is not JSON stops everything
    tmp = tempfile.mkdtemp(prefix="v2agg_")
    try:
        path = os.path.join(tmp, "r.jsonl")
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(own[0]) + "\n{broken\n")
        try:
            A.read_rows(path)
            check(False, "a line that is not JSON was skipped")
        except A.InputError:
            check(True, "")
        with open(path, "w", encoding="utf-8-sig") as f:
            f.write(json.dumps(own[0]) + "\n\n" + json.dumps(own[1]) + "\n")
        check(len(A.read_rows(path)) == 2, "a file with a byte-order mark and an empty line is read")
        # integration of the fixes of 2026-12-12 (note of 4.3.a): a meta that is neither null nor an object stops
        # everything, as in the coding, long-context and agentic checkers; a null meta is no meta and is read
        said = []
        for meta in ("a text", [1], 5, True):
            with open(path, "w", encoding="utf-8") as f:
                f.write(json.dumps(own[0]) + "\n" + json.dumps(dict(own[1], meta=meta)) + "\n")
            try:
                A.read_rows(path)
                said.append((meta, "read"))
            except A.InputError as e:
                said.append((meta, "line 2" in str(e) and "not an object" in str(e)))
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(dict(own[0], meta=None)) + "\n")
        check(said == [(m, True) for m in ("a text", [1], 5, True)] and len(A.read_rows(path)) == 1,
              "a row whose meta is not an object stops the aggregation with its line named; a null meta is read "
              "(until 2026-12-12 such a row was read with an empty meta and the reasoning and text checkers graded it): %s" % (said,))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def part_cache():
    section("the verdict cache: one row graded in two ways is graded twice")
    s = make_suite("s", 4)
    rows = make_rows("m", s, {})
    calls = {}

    def suite_of(how, passes):
        def grade(t, r):
            calls[how] = calls.get(how, 0) + 1
            return passes, "constructed: " + how
        return A.Suite("s", s.tests, grade, source="constructed checker (%s)" % how, grading=how)
    tmp = tempfile.mkdtemp(prefix="v2agg_cache_")
    try:
        path = os.path.join(tmp, "c.json")

        def table(how, passes, fingerprint="code-1"):
            cache = A.VerdictCache(path, fingerprint)
            t = A.build_table([suite_of(how, passes)], {"s": rows}, cache=cache)
            cache.save()
            return t["models"][0]["I"]
        check(table("recorded", True) == 1.0 and calls == {"recorded": 12}, "first run: every row is graded once (%s)" % calls)
        # the defect of the first version: the key held the suite's name, the test and the row only, so a
        # replay found the verdicts an earlier --agentic-trust run had stored and printed them as replayed
        check(table("replayed", False) == 0.0 and calls.get("replayed") == 12,
              "a verdict stored under one way of grading was reused under another (calls: %s)" % calls)
        check(table("recorded", False) == 1.0 and calls["recorded"] == 12,
              "the same way of grading, the same code, the same rows: the stored verdicts are used (calls: %s)" % calls)
        check(table("recorded", False, "code-2") == 0.0 and calls["recorded"] == 24, "other code: the cache file is not used")
        with open(path, "w", encoding="utf-8") as f:
            f.write("[1, 2]")
        check(table("recorded", True, "code-2") == 1.0, "a cache file that is not a cache is ignored, not a crash")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    check(A.Suite("s", s.tests, None, source="some checker").grading == "some checker", "by default the way of grading is the checker named")
    a = A.code_fingerprint([])
    check(a == A.code_fingerprint([]) and len(a) == 64, "the fingerprint of the code is stable within a run")
    # what the fingerprint covers: the programs of this folder, also when the benchmark folder is elsewhere
    files = [os.path.basename(p) for p in A.fingerprint_files([s])]
    check("aggregate.py" in files and "pilot_check.py" in files, "the fingerprint does not cover aggregate.py / pilot_check.py: %s" % files)
    bench = A.BENCH
    A.BENCH = tempfile.gettempdir()                      # what LLM_BENCH_DIR does: the benchmark folder is not the parent of this one
    try:
        elsewhere = [os.path.basename(p) for p in A.fingerprint_files([])]
    finally:
        A.BENCH = bench
    check("aggregate.py" in elsewhere and "pilot_check.py" in elsewhere,
          "with the benchmark folder elsewhere the programs of this folder dropped out of the fingerprint: %s" % elsewhere)


def part_limits():
    section("limits: a sample cut by the token budget is no error; a raised generation is scored in its place "
            "(the owner's rule of 2026-12-09, in the table since 2026-12-20)")
    s = make_suite("s", 4)
    base = make_rows("m", s, all_pass(s))

    def cut(rows, tid="s01", sample=2, kind="cap"):
        return [dict(r, _kind=kind, _ok=False) if (r["test_id"] == tid and r["sample"] == sample) else r for r in rows]

    def raised(f, ok=True, kind=None, tid="s01", sample=2, budget=None, **meta):
        mm = {"num_predict": budget if budget is not None else BUDGET * f, "engine": "ollama", A.RAISE_KEY: f}
        mm.update(meta)
        r = {"tier": "v2_s", "model": "m", "test_id": tid, "sample": sample, "ok_http": True, "response": "an answer",
             "eval_count": 300, "total_s": 2.0, "done_reason": "stop", "sampling": "vendor_declared", "meta": mm, "_ok": ok}
        if kind:
            r["_kind"] = kind
        if sample is None:
            del r["sample"]
        return r

    def one(rows):
        t = A.build_table([s], {"s": rows})
        m = model_of(t, "m")
        return m, m["suites"]["s"], " | ".join(m["flags"]), " | ".join(m["why_unranked"]), A.render_markdown(t)

    # ---- the helpers
    check([A.raise_factor(r) for r in ({}, {"meta": {}}, {"meta": {A.RAISE_KEY: 2}}, {"meta": {A.RAISE_KEY: "4"}}, {"meta": {A.RAISE_KEY: 4.0}})]
          == [(None, None), (None, None), (2, None), (4, None), (4, None)], "raise_factor: no mark is no factor; 2 and 4 are factors, as text or number")
    check(A.raise_factor({"meta": {A.RAISE_KEY: 8}}) == (8, None) and A.OWNER_FACTORS == (8,), "raise_factor: 8 is a factor, and one the owner decides")
    for bad in (3, 1, 16, True, "x2", None, 2.5, -2):
        f, why = A.raise_factor({"meta": {A.RAISE_KEY: bad}})
        check(f is None and why and "is not one of 2, 4, 8" in why, "raise_factor(%r) is no factor and says so: %r" % (bad, why))
    t0 = {"id": "x", "budget_tokens": 32000, "num_ctx": 36864}
    check(A.raised_test(t0, 2) == {"id": "x", "budget_tokens": 64000, "num_ctx": 68864}
          and A.raised_test(t0, 4) == {"id": "x", "budget_tokens": 128000, "num_ctx": 132864}
          and A.raised_test(t0, None) is t0 and A.raised_test(t0, 1) is t0 and t0["budget_tokens"] == 32000,
          "raised_test: budget x factor, context grown by the tokens added; the test itself is not changed")
    # ---- no raised row: the cut sample is a failed sample, as before, and said to be no error
    plain = cut(base, kind=None)                            # the same sample, failed in substance
    m0, s0, f0, w0, md0 = one(plain)
    m1, s1, f1, w1, md1 = one(cut(base))
    check(m1["I"] == m0["I"] and m1["interval"] == m0["interval"] and m1["ranked"],
          "a sample cut by the budget and not raised yet is scored as a failed sample: I %s, as %s" % (m1["I"], m0["I"]))
    check(s1["limit_cut"] == 1 and s1["raised"] == {} and s1["raise_unused"] == 0 and s0["limit_cut"] == 0,
          "the suite counts the cut sample: %r / %r" % (s1["limit_cut"], s0["limit_cut"]))
    check("cut by the token budget - NOT an error" in f1 and "NOT an error" not in f0, "the flags say it is no error: %s" % f1)
    check("(cap / length: the budget, not an error)" in md1 and "not an error" not in md0,
          "the column of unfinished generations says it is the budget, not an error")
    m1l, s1l, f1l, _, _ = one(cut(base, kind="length"))
    check(s1l["limit_cut"] == 1 and "NOT an error" in f1l, "stop kind length is the budget too")
    m1a, s1a, f1a, _, _ = one(cut(base, kind="aborted"))
    check(s1a["limit_cut"] == 0 and "NOT an error" not in f1a, "stop kind aborted is not the budget")
    # ---- x2, finished and right: scored in the cut sample's place
    full, _, _, _, _ = one(base)
    m2, s2, f2, w2, md2 = one(cut(base) + [raised(2)])
    check(m2["ranked"] and m2["I"] == full["I"] == 1.0, "a raised x2 generation that finished and is right takes the sample's place: I %s" % m2["I"])
    check(s2["raised"] == {"x2": 1} and s2["limit_cut"] == 0 and s2["raise_unused"] == 0, "counted as raised x2: %r" % ({k: s2[k] for k in ("raised", "limit_cut", "raise_unused")},))
    check("generated again with the budget raised" in f2 and "x2: 1" in f2 and "raised and scored: x2 1" in md2, "flags and table say it: %s" % f2)
    # ---- x2 finished and wrong: a failed sample, now in substance
    m3, s3, f3, _, _ = one(cut(base) + [raised(2, ok=False)])
    check(m3["I"] == m0["I"] and s3["raised"] == {"x2": 1} and s3["limit_cut"] == 0, "a raised generation that is wrong is a failed sample: I %s" % m3["I"])
    # ---- x2 cut again: still the budget; x4 takes its place only then
    m4, s4, f4, _, _ = one(cut(base) + [raised(2, ok=False, kind="cap")])
    check(m4["I"] == m0["I"] and s4["limit_cut"] == 1 and s4["raised"] == {"x2": 1} and "NOT an error" in f4,
          "a raised x2 generation cut again stays the budget: %r" % ({k: s4[k] for k in ("raised", "limit_cut")},))
    # ---- a raised generation that was cut too and repeats itself: the model's failure (the owner's decision of 2026-12-22)
    loop = "I check the next item of the list again and it is still the same one. " * 400
    prose = " ".join("w%d" % i for i in range(6000))
    check(A.looped({"response": loop}) and A.looped({"response": prose + " " + loop}) and not A.looped({"response": prose})
          and not A.looped({"response": loop + " " + prose[-A.LOOP_TAIL:]}), "looped: the end of the text decides, not its start")
    check(not any(A.looped(r) for r in ({}, {"response": None}, {"response": ""}, {"response": "same words " * 25})),
          "looped: no text and a short text are no loop")
    m4l, s4l, f4l, _, md4l = one(cut(base) + [dict(raised(2, ok=False, kind="cap"), response=loop)])
    check(m4l["I"] == m0["I"] and m4l["ranked"] and s4l["looped"] == 1 and s4l["limit_cut"] == 0 and s4l["raised"] == {"x2": 1},
          "a raised generation that looped is a failed sample and not the budget: %r" % ({k: s4l[k] for k in ("looped", "limit_cut", "raised")},))
    check("1 of 12 sample(s) looped" in f4l and "the model's failure" in f4l and "NOT an error" not in f4l
          and "(looped: the model's failure)" in md4l and "not an error" not in md4l, "flags and table say it is the model's failure: %s" % f4l)
    _, s4p, f4p, _, _ = one(cut(base) + [dict(raised(2, ok=False, kind="cap"), response=prose)])
    check(s4p["looped"] == 0 and s4p["limit_cut"] == 1 and "NOT an error" in f4p, "a long raised generation that does not repeat stays the budget")
    _, s4o, f4o, _, _ = one([dict(r, response=loop) for r in cut(base)])
    check(s4o["looped"] == 0 and s4o["limit_cut"] == 1 and "NOT an error" in f4o, "a cut sample under the suite's own limits is raised first, loop or not")
    m4f, s4f, _, _, _ = one(cut(base) + [dict(raised(2), response=loop)])
    check(m4f["I"] == 1.0 and s4f["looped"] == 0, "a raised generation that finished is graded, however much of it repeats")
    both = cut(cut(base), tid="s02") + [dict(raised(2, ok=False, kind="cap"), response=loop), dict(raised(2, ok=False, kind="cap", tid="s02"), response=prose)]
    _, s4b, _, _, md4b = one(both)
    check(s4b["looped"] == 1 and s4b["limit_cut"] == 1 and "the budget, not an error; but 1 of them looped: the model's failure" in md4b,
          "a loop and a long one side by side are counted apart")
    m5, s5, _, _, _ = one(cut(base) + [raised(2, ok=False, kind="cap"), raised(4)])
    check(m5["I"] == 1.0 and s5["raised"] == {"x4": 1} and s5["limit_cut"] == 0 and s5["raise_unused"] == 0,
          "x4 takes the place of a cut x2: I %s, %r" % (m5["I"], s5["raised"]))
    m6, s6, f6, _, _ = one(cut(base) + [raised(2), raised(4, ok=False)])
    check(m6["I"] == 1.0 and s6["raised"] == {"x2": 1} and s6["raise_unused"] == 1 and "take no sample's place" in f6,
          "x4 does not count when x2 finished: I %s, unused %d" % (m6["I"], s6["raise_unused"]))
    # ---- first draws made with the raised budget at once (meta.limit_first, since 2027-01-01)
    def first(rows, f=2, **kw):
        return [dict(r, meta=dict(r["meta"], num_predict=BUDGET * f, **{A.FIRST_KEY: f}), **kw) for r in rows]

    check([A.first_factor(r) for r in ({}, {"meta": {A.FIRST_KEY: 2}}, {"meta": {A.FIRST_KEY: "4"}})] == [(None, None), (2, None), (4, None)],
          "first_factor: no mark is no factor; 2 and 4 are factors")
    check(all(A.first_factor({"meta": {A.FIRST_KEY: bad}})[0] is None and A.first_factor({"meta": {A.FIRST_KEY: bad}})[1] for bad in (8, 3, 1, True, None, "x2"))
          and A.first_factor({"meta": {A.FIRST_KEY: 2, A.RAISE_KEY: 2}})[0] is None, "first_factor: 8, other numbers and both marks at once are no factor")
    mf, sf, ff, _, _ = one(first(base))
    check(mf["ranked"] and mf["I"] == 1.0 and sf["raised"] == {} and sf["raise_unused"] == 0 and sf["first_raised"] == {"x2": {"n": 12, "over": 0}}
          and "first_raised" not in s0, "first draws with twice the budget make the cell: %r" % (sf.get("first_raised"),))
    check("generated with the budget raised x2 from the first draw on; 0 of them used more" in ff and "other limits" not in ff, "the flags say it: %s" % ff)
    unmarked, _, fu, wu, _ = one([dict(r, meta=dict(r["meta"], num_predict=BUDGET * 2)) for r in base])
    check("token budget %d, the suite's is %d" % (BUDGET * 2, BUDGET) in fu + wu, "the same rows without the mark are rows of other limits: %s" % (fu + wu)[:200])
    tc = {"id": "x", "budget_tokens": 4000, "num_ctx": 9000}
    rc = {"ok_http": True, "response": "an answer", "eval_count": 900, "meta": {"num_predict": 4000, "num_ctx": 8000, "prompt_tokens": 3000, A.FIRST_KEY: 2}}
    check(A.default_conditions(tc, rc) is None and A.first_fits(tc, rc) == {"ctx": 8000, "want": 9000, "peak": 3000, "budget": 4000},
          "a smaller context that held prompt and whole budget is no other limit for a marked first draw")
    check("context 8000" in A.default_conditions(tc, dict(rc, meta=dict(rc["meta"], prompt_tokens=4001)))
          and "context 8000" in A.default_conditions(tc, dict(rc, meta={k: v for k, v in rc["meta"].items() if k != "prompt_tokens"}))
          and "context 8000" in A.default_conditions(tc, dict(rc, meta={k: v for k, v in rc["meta"].items() if k != A.FIRST_KEY})),
          "it is when they did not fit, when the prompt is not recorded, and for a row without the mark")
    _, so, _, _, _ = one(first(base, eval_count=BUDGET + 1))
    check(so["first_raised"] == {"x2": {"n": 12, "over": 12}}, "a sample that used more than the suite's own budget is counted: %r" % (so["first_raised"],))
    mf1, sf1, _, _, _ = one(cut(first(base)))
    check(mf1["I"] == m0["I"] and sf1["limit_cut"] == 1, "a first draw cut at twice the budget is a failed sample until it is raised")
    mf2, sf2, _, _, _ = one(cut(first(base)) + [raised(2)])
    check(mf2["I"] == m0["I"] and sf2["raise_unused"] == 1, "an x2 row does not take the place of a first draw that had x2 already")
    mf4, sf4, _, _, _ = one(cut(first(base)) + [raised(4)])
    check(mf4["I"] == 1.0 and sf4["raised"] == {"x4": 1} and sf4["limit_cut"] == 0 and sf4["first_raised"]["x2"]["n"] == 11, "the next step above its own factor does: %r" % (sf4["raised"],))
    mfw, sfw, _, _, _ = one(cut(first(base), kind=None) + [raised(4)])
    check(mfw["I"] == m0["I"] and sfw["raise_unused"] == 1, "a wrong first draw is never replaced")
    mfb, _, _, wb, _ = one([dict(r, meta=dict(r["meta"], **{A.FIRST_KEY: 3})) if r["test_id"] == "s01" else r for r in base])
    check(not mfb["ranked"] and "limit_first" in wb, "a mark with another number makes the cell not scored: %s" % wb[:160])
    m7, s7, _, _, _ = one(cut(base) + [raised(4)])
    check(m7["I"] == m0["I"] and s7["raise_unused"] == 1 and s7["limit_cut"] == 1, "x4 without x2 takes no place: unused %d" % s7["raise_unused"])
    # ---- x8 (the owner's word for a named sample, 2026-12-23): counts only when the x4 row was cut too
    c2, c4 = raised(2, ok=False, kind="cap"), raised(4, ok=False, kind="cap")
    m7a, s7a, _, _, md7a = one(cut(base) + [c2, c4, raised(8)])
    check(m7a["I"] == 1.0 and s7a["raised"] == {"x8": 1} and s7a["limit_cut"] == 0 and s7a["raise_unused"] == 0 and "raised and scored: x8 1" in md7a,
          "x8 takes the place of a cut x4: I %s, %r" % (m7a["I"], s7a["raised"]))
    m7b, s7b, f7b, _, _ = one(cut(base) + [c2, c4])
    check(m7b["I"] == m0["I"] and s7b["raised"] == {"x4": 1} and s7b["limit_cut"] == 1 and "x8 where the owner says so" in f7b,
          "an x4 generation cut again stays the budget until the owner decides: %s" % f7b)
    m7c, s7c, _, _, _ = one(cut(base) + [c2, raised(4, ok=False), raised(8)])
    m7d, s7d, _, _, _ = one(cut(base) + [c2, raised(8)])
    check(m7c["I"] == m7d["I"] == m0["I"] and s7c["raise_unused"] == s7d["raise_unused"] == 1, "x8 takes no place when x4 finished, or was never made")
    # ---- a raised row for a sample that was not cut, or one that holds no answer
    m8, s8, f8, _, _ = one(cut(base, kind=None) + [raised(2)])
    check(m8["I"] == m0["I"] and s8["raise_unused"] == 1 and s8["raised"] == {}, "a wrong sample (not cut) is never replaced by a raised row")
    m9, s9, _, _, _ = one(cut(base) + [dict(raised(2), response="ERROR: timed out", ok_http=False)])
    check(m9["I"] == m0["I"] and s9["raise_unused"] == 1 and s9["limit_cut"] == 1, "a raised row without an answer takes no place")
    m10, s10, _, _, _ = one(cut(base) + [raised(2, ok=False), raised(2)])
    check(m10["I"] == m0["I"] and s10["raise_unused"] == 1, "of two x2 rows of one sample the first usable one counts (file order), not the better one")
    m11, s11, _, _, _ = one(cut(base) + [raised(2, sample=3)])
    check(m11["I"] == m0["I"] and s11["raise_unused"] == 1, "a raised row counts for the sample it names only")
    # ---- the cell rule is the rule of the rows under the suite's own limits: a raised row adds no sample
    check(s2["samples"] == s1["samples"] == 12 and s8["samples"] == 12, "raised rows add no sample: %d" % s2["samples"])
    # ---- marks that cannot be read, and rows that do not say the raised limits
    for bad, said in (({A.RAISE_KEY: 3}, "is not one of 2, 4, 8"), ({A.RAISE_KEY: "x2"}, "is not one of 2, 4, 8")):
        r = raised(2)
        r["meta"].update(bad)
        mb, sb, _, wb, _ = one(cut(base) + [r])
        check(not mb["ranked"] and said in wb, "a raised row with mark %r: the cell is not scored: %s" % (bad, wb))
    mb, _, _, wb, _ = one(cut(base) + [raised(2, sample=None)])
    check(not mb["ranked"] and "without a sample index" in wb, "a raised row without a sample index: %s" % wb)
    mb, _, _, wb, _ = one(cut(base) + [raised(2, budget=BUDGET)])
    check(not mb["ranked"] and "other limits" in wb, "a raised row that says the suite's own budget is a row under other limits: %s" % wb)
    mb, _, _, wb, _ = one(cut(base) + [raised(2, budget=BUDGET * 4)])
    check(not mb["ranked"] and "other limits" in wb, "a raised x2 row that says x4's budget is a row under other limits: %s" % wb)
    # ---- the agentic suite (since 2026-12-23): the instance of a run covers its budget, so a raised run is asked which
    #      instance it is - and whether it has a verdict - against the raised test
    inst = lambda t: "%s/%s" % (t["id"], t["budget_tokens"])
    ag = A.Suite("agentic", s.tests, s.grade, s.stop_kind, {"suite": "agentic", "benchmark": "constructed", "set": "constructed", "seed": 1},
                 foreign=A.agentic_foreign(inst), unscored=lambda t, r: None if r["meta"]["instance"] == inst(t) else "another instance",
                 instance_id=inst)

    def agentic(rows):
        out = [dict(r, tier="agentic", meta=dict(r["meta"], instance="%s/%d" % (r["test_id"], BUDGET * (r["meta"].get(A.RAISE_KEY) or 1)))) for r in rows]
        t = A.build_table([ag], {"agentic": out})
        return out, model_of(t, "m")
    _, ma = agentic(cut(base) + [raised(2)])
    check(ma["ranked"] and ma["I"] == 1.0 and ma["suites"]["agentic"]["raised"] == {"x2": 1},
          "a raised agentic run takes the cut one's place: I %s, %s" % (ma["I"], " | ".join(ma["why_unranked"])))
    out, _ = agentic(cut(base) + [raised(2)])
    out[-1]["meta"]["instance"] = "s01/%d" % BUDGET
    ma = model_of(A.build_table([ag], {"agentic": out}), "m")
    check(ma["suites"]["agentic"]["raised"] == {} and ma["suites"]["agentic"]["limit_cut"] == 1 and any("another instance" in w for w in ma["flags"] + ma["why_unranked"]),
          "a raised agentic run that says the instance with the suite's own budget is not a run of the raised test: %r" % (ma["flags"],))
    cutrow = dict(raised(2, ok=False, kind="cap"), response="(no final message; the loop ended by token_budget after 9 tool calls)")
    _, ml = agentic(cut(base) + [dict(cutrow, meta=dict(cutrow["meta"], **{A.LAST_TURN_KEY: loop}))])
    _, mp = agentic(cut(base) + [dict(cutrow, meta=dict(cutrow["meta"], **{A.LAST_TURN_KEY: prose}))])
    check(ml["suites"]["agentic"]["looped"] == 1 and mp["suites"]["agentic"]["looped"] == 0 and mp["suites"]["agentic"]["limit_cut"] == 1,
          "a raised agentic run cut again: the end of its last generation (meta.%s) says whether it looped" % A.LAST_TURN_KEY)
    # ---- the scoring of rows without a raised row is the scoring of bench/scoring.py, unchanged
    check(A.scored_rows([r for r in cut(base) if r["test_id"] == "s01"]) == [r for r in cut(base) if r["test_id"] == "s01"],
          "scored_rows is not asked about raised rows")


def part_redraw():
    section("drawn again: a generation that ended by itself in its reasoning gave no answer; the next draw under the same "
            "limits is scored in its place (the owner's rule of 2026-12-09, in the table since 2026-12-28)")
    s = make_suite("s", 4)
    base = make_rows("m", s, all_pass(s))
    off = {"answer_field": "thinking", "done_reason": "stop"}

    def broke(rows, tid="s01", sample=2, ok=False, **meta):
        return [dict(r, _ok=ok, meta=dict(r.get("meta") or {}, **dict(off, **meta))) if (r["test_id"], r["sample"]) == (tid, sample) else r for r in rows]

    def drawn(draw, ok=True, tid="s01", sample=2, kind=None, factor=None, **meta):
        r = [dict(x) for x in base if (x["test_id"], x["sample"]) == (tid, 2)][0]
        r.update(sample=sample, _ok=ok, _kind=kind, meta=dict(r.get("meta") or {}, answer_field="response", done_reason="stop"))
        r["meta"][A.REDRAW_KEY] = draw
        if factor:
            r["meta"].update({A.RAISE_KEY: factor, "num_predict": BUDGET * factor})
        r["meta"].update(meta)
        if sample is None:
            del r["sample"]
        return r

    def one(rows):
        m = model_of(A.build_table([s], {"s": rows}), "m")
        p = m["suites"]["s"]
        return m["I"], (p["redrawn"], p["broke_off"], p["redraw_unused"]), p, " | ".join(m["flags"]), " | ".join(m["why_unranked"])

    check([A.redraw_of(r)[0] for r in ({}, {"meta": {A.REDRAW_KEY: 2}}, {"meta": {A.REDRAW_KEY: "3"}})] == [None, 2, 3], "redraw_of: no mark, 2, 3")
    good = {"ok_http": True, "response": "x"}
    check([A.broke_off(dict(good, meta=m)) for m in (off, dict(off, done_reason="length"), dict(off, answer_field="response"), {})]
          == [True, False, False, False] and not A.broke_off({"ok_http": True, "response": "", "meta": off}), "broke_off: only a reasoning that ended by itself")
    full, lost = one(base), one(broke(base))
    check(full[0] == 1.0 and full[1] == (0, 0, 0) and "drawn again" not in full[3], "nothing broke off: nothing is said")
    check(lost[0] < 1 and lost[1] == (0, 1, 0) and "without an answer" in lost[3], "a draw that broke off stays a failed sample and is said: %s" % (lost[:2],))
    check(one(broke(base, ok=True))[:2] == lost[:2], "a draft inside the reasoning that would pass is no answer either")
    check(one(broke(base) + [drawn(2, **off), drawn(3, **off)])[:2] == (lost[0], (1, 1, 0)), "nor is it one after three draws")
    got = one(broke(base) + [drawn(2)])
    check(got[0] == 1.0 and got[1] == (1, 0, 0) and got[2]["samples"] == 12 and "were drawn again" in got[3], "the second draw takes its place and adds no sample: %s" % (got[:2],))
    check(one([drawn(2)] + broke(base))[0] == 1.0, "wherever in the file it stands")
    got = one(broke(base) + [drawn(2, ok=False)])
    check(got[0] == lost[0] and got[1] == (1, 0, 0), "a second draw that is wrong is wrong")
    check(one(broke(base) + [drawn(2, ok=False), drawn(3)])[:2] == (lost[0], (1, 0, 1)), "a wrong second draw is never replaced by a right third one")
    check(one(broke(base) + [drawn(2, ok=False), drawn(2)])[:2] == (lost[0], (1, 0, 1)), "nor by another second draw")
    check(one(broke(base) + [drawn(2, ok=False, **off), drawn(3)])[:2] == (1.0, (1, 0, 0)), "a second draw that broke off again: the third")
    got = one(broke(base) + [drawn(2, ok=False, **off), drawn(3, ok=False, **off)])
    check(got[:2] == (lost[0], (1, 1, 0)), "three draws without an answer: a failed sample, and said: %s" % (got[:2],))
    check(one(broke(base) + [drawn(3)])[:2] == (lost[0], (0, 1, 1)), "a third draw without a second takes no place")
    wrong = [dict(r, _ok=False) if (r["test_id"], r["sample"]) == ("s01", 2) else r for r in base]
    check(one(wrong + [drawn(2)])[:2] == (lost[0], (0, 0, 1)), "a wrong answer is never drawn again")
    check(one(broke(base, ok=True) + [drawn(2, ok=False)])[0] == lost[0], "whether the draw that broke off would pass is not looked at")
    check(one(broke(base) + [drawn(2, sample=3)])[:2] == (lost[0], (0, 1, 1)), "a redraw counts for the sample it names only")
    check(one(broke(base) + [dict(drawn(2), response="ERROR: timed out", ok_http=False)])[:2] == (lost[0], (0, 1, 1)), "a redraw the stand lost takes no place")
    # ---- together with the raised limits
    cut = [dict(r, _ok=False, _kind="cap") if (r["test_id"], r["sample"]) == ("s01", 2) else r for r in base]
    x2 = drawn(2, ok=False, factor=2, **off)
    del x2["meta"][A.REDRAW_KEY]
    got = one(cut + [x2])
    check(got[1] == (0, 1, 0) and got[2]["raised"] == {"x2": 1} and got[0] == lost[0], "the raised generation broke off: said")
    got = one(cut + [x2, drawn(2, factor=2)])
    check(got[0] == 1.0 and got[1] == (1, 0, 0) and got[2]["raised"] == {"x2": 1} and got[2]["raise_unused"] == 0, "its redraw at the same factor takes its place: %s" % (got[:2],))
    check(one(cut + [x2, drawn(2)])[:2] == (lost[0], (0, 1, 1)), "a redraw at other limits does not")
    x2ok = drawn(2, factor=2)
    del x2ok["meta"][A.REDRAW_KEY]
    got = one(broke(base) + [drawn(2, ok=False, kind="cap"), x2ok])
    check(got[0] == 1.0 and got[2]["raised"] == {"x2": 1} and got[2]["limit_cut"] == 0, "a redraw the budget cut is raised like any other sample: %s" % (got[:2],))
    # ---- marks that cannot be read
    for bad in (1, 4, True, "x", None):
        r = drawn(2)
        r["meta"][A.REDRAW_KEY] = bad
        check("is not one of 2, 3" in one(broke(base) + [r])[4], "meta.redraw %r: the cell is not scored" % (bad,))
    check("without a sample index" in one(broke(base) + [drawn(2, sample=None)])[4], "a redraw without a sample index: the cell is not scored")

    # ---- raise_limits.py redraw, on the public coding set
    import raise_limits as RL
    tests = os.path.join(HERE, "coding", "tests_public.json")
    with open(tests, encoding="utf-8") as f:
        doc = json.load(f)
    t = doc["tests"][0]
    b, c, tid = t["budget_tokens"], t["num_ctx"], t["id"]
    tmp = tempfile.mkdtemp(prefix="redraw_selftest_")

    def row(sample, tokens=100, budget=b, ctx=c, **meta):
        return {"tier": "v2_coding", "model": "m", "test_id": tid, "sample": sample, "ok_http": True, "response": "no code here", "eval_count": tokens,
                "sampling": "vendor_declared", "meta": dict({"num_predict": budget, "num_ctx": ctx, "tests_seed": doc["seed"], "answer_field": "response", "done_reason": "stop"}, **meta)}
    try:
        rf, nf = os.path.join(tmp, "rows.jsonl"), os.path.join(tmp, "new.jsonl")

        def write(path, rows):
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write("".join(json.dumps(r) + "\n" for r in rows))

        def merge(rows, draw=2, sample=2, *extra):
            write(nf, rows)
            out, old = io.StringIO(), sys.stdout
            sys.stdout = out
            try:
                code = RL.main(["redraw", "--suite", "coding", "--model", "m", "--draw", str(draw), "--only", "%s:%d" % (tid, sample), "--raised", nf,
                                "--rows", rf, "--tests", tests] + list(extra))
            finally:
                sys.stdout = old
            check(str(doc["seed"]) not in out.getvalue(), "the seed entry is not printed")
            return code, len(A.read_rows(rf))
        start = [row(1), row(2, **off), row(3, b)]
        write(rf, start)
        check(merge([row(1)], 2, 2, "--dry-run") == (0, 3), "redraw --dry-run writes nothing")
        for what, rows, sample, draw in (("the draw before did not break off", [row(1)], 1, 2), ("a third draw before the second", [row(1)], 2, 3),
                                         ("another budget", [row(1, budget=2 * b)], 2, 2), ("another context", [row(1, ctx=c + 1)], 2, 2),
                                         ("another set", [row(1, tests_seed="x")], 2, 2), ("two rows", [row(1), row(1)], 2, 2), ("no row", [], 2, 2),
                                         ("an empty row", [dict(row(1), response="", ok_http=False)], 2, 2), ("another model", [dict(row(1), model="o")], 2, 2),
                                         ("a marked row", [row(1, redraw=2)], 2, 2), ("another arm", [dict(row(1), sampling="vendor_card")], 2, 2)):
            check(merge(rows, draw, sample) == (1, 3), "redraw refused, nothing written: %s" % what)
        check(merge([row(1, **off)]) == (0, 4) and merge([row(1, **off)]) == (0, 4), "a second draw is written once")
        check(merge([row(1, b)], 3) == (0, 5), "and the third, when the second broke off too")
        last = A.read_rows(rf)[-1]
        check((last["sample"], last["meta"][A.REDRAW_KEY], A.RAISE_KEY in last["meta"]) == (2, 3, False), "it carries the sample it stands for and its number")
        pf = os.path.join(tmp, "plan.json")
        RL.main(["plan", "--suite", "coding", "--model", "m", "--factor", "2", "--rows", rf, "--tests", tests, "--out", pf])
        with open(pf, encoding="utf-8") as f:
            check([i["samples"] for i in json.load(f)["items"]] == [[2, 3]], "a redraw the budget cut is planned for x2 like the sample cut at once")
        write(rf, start + [row(3, 100, 2 * b, c + b, **dict(off, **{A.RAISE_KEY: 2}))])
        check(merge([row(1, 100, 2 * b, c + b)], 2, 3) == (1, 4), "a raised generation that broke off: not without --factor")
        check(merge([row(1, 100, 2 * b, c + b)], 2, 3, "--factor", "2") == (0, 5) and A.read_rows(rf)[-1]["meta"][A.RAISE_KEY] == 2, "with it, at the same factor")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def part_raise_tool():
    section("raise_limits.py: the plan of a raised run, and the merge of its rows (public coding set)")
    import raise_limits as RL
    tests = os.path.join(HERE, "coding", "tests_public.json")
    with open(tests, encoding="utf-8") as f:
        doc = json.load(f)
    t1, t2 = doc["tests"][0], doc["tests"][1]
    b1, c1 = t1["budget_tokens"], t1["num_ctx"]
    tmp = tempfile.mkdtemp(prefix="raise_selftest_")
    try:
        def row(tid, sample, tokens, budget=None, ctx=None, **meta):
            mm = {"num_predict": budget or b1, "num_ctx": ctx or c1, "tests_seed": doc["seed"], "kv_cache": "q8_0", "think": "not sent"}
            mm.update(meta)
            return {"tier": "v2_coding", "model": "m", "test_id": tid, "sample": sample, "ok_http": True, "response": "no code here",
                    "eval_count": tokens, "sampling": "vendor_declared", "meta": mm}
        rows = [row(t1["id"], 1, 100), row(t1["id"], 2, b1), row(t1["id"], 3, b1),
                row(t2["id"], 1, 100), row(t2["id"], 2, 100), row(t2["id"], 3, b1 - 1),
                row(t1["id"], 1, b1, model_note="another model")]
        rows[-1]["model"] = "other"
        rf, pf = os.path.join(tmp, "rows.jsonl"), os.path.join(tmp, "plan.json")
        with open(rf, "w", encoding="utf-8") as f:
            f.write("".join(json.dumps(r) + "\n" for r in rows))
        out = io.StringIO()
        old, sys.stdout = sys.stdout, out
        try:
            code = RL.main(["plan", "--suite", "coding", "--model", "m", "--factor", "2", "--rows", rf, "--tests", tests, "--out", pf])
        finally:
            sys.stdout = old
        with open(pf, encoding="utf-8") as f:
            plan = json.load(f)
        check(code == 0 and plan["samples"] == 2 and [(i["test_id"], i["samples"]) for i in plan["items"]] == [(t1["id"], [2, 3])],
              "plan x2: the two samples of the first task that reached the budget, none of the second: %r" % (plan["items"],))
        it = plan["items"][0]
        check(it["raised_budget_tokens"] == 2 * b1 and it["raised_num_ctx"] == c1 + b1 and "q8_0" in json.dumps(plan["rows_say"]),
              "the plan names the raised numbers and what the rows say about how they were generated")
        check("prompt" not in json.dumps(plan) and doc["tests"][0].get("prompt", "\x00")[:40] not in json.dumps(plan),
              "the plan holds no prompt")
        code4 = RL.main(["plan", "--suite", "coding", "--model", "m", "--factor", "4", "--rows", rf, "--tests", tests, "--out", os.path.join(tmp, "p4.json")])
        with open(os.path.join(tmp, "p4.json"), encoding="utf-8") as f:
            check(code4 == 0 and json.load(f)["samples"] == 0, "plan x4 before any x2 row: nothing to do")
        check(RL.main(["plan", "--suite", "coding", "--model", "m", "--factor", "2", "--rows", rf, "--tests", tests, "--only", t1["id"] + ":1"]) == 1,
              "plan refuses --only for a sample that was not cut")
        only = RL.main(["plan", "--suite", "coding", "--model", "m", "--factor", "2", "--rows", rf, "--tests", tests, "--only", t1["id"] + ":3",
                        "--out", os.path.join(tmp, "p_only.json")])
        with open(os.path.join(tmp, "p_only.json"), encoding="utf-8") as f:
            check(only == 0 and [i["samples"] for i in json.load(f)["items"]] == [[3]], "plan --only: the named sample and no other")
        for extra in ([], ["--only", t1["id"] + ":3"], ["--owner-word", "2026-12-23: 8x"], ["--only", t1["id"] + ":3", "--owner-word", "8x"]):
            check(RL.main(["plan", "--suite", "coding", "--model", "m", "--factor", "8", "--rows", rf, "--tests", tests] + extra) == 1,
                  "plan x8 without the named samples and the owner's words with their date is refused: %r" % (extra,))
        check(RL.main(["plan", "--suite", "coding", "--model", "m", "--factor", "3", "--rows", rf, "--tests", tests]) == 1,
              "plan refuses a factor that is not a step of the rule")

        # the raised run's rows: samples 1..n of the run, in the plan's order
        def raised_rows(**kw):
            rr = [row(t1["id"], 1, 500, budget=2 * b1, ctx=c1 + b1), row(t1["id"], 2, 2 * b1, budget=2 * b1, ctx=c1 + b1)]
            for r in rr:
                r["meta"].update(kw)
            return rr
        xf = os.path.join(tmp, "raised.jsonl")

        def merge(rr, *extra):
            with open(xf, "w", encoding="utf-8") as f:
                f.write("".join(json.dumps(r) + "\n" for r in rr))
            return RL.main(["merge", "--plan", pf, "--raised", xf, "--rows", rf, "--tests", tests] + list(extra))
        before = open(rf, encoding="utf-8").read()
        check(merge(raised_rows(num_predict=b1)) == 1 and open(rf, encoding="utf-8").read() == before,
              "merge refuses rows that do not say the raised budget, and writes nothing")
        check(merge(raised_rows(tests_seed="another")) == 1 and open(rf, encoding="utf-8").read() == before,
              "merge refuses rows of another instance set")
        check(merge(raised_rows()[:1]) == 1 and open(rf, encoding="utf-8").read() == before,
              "merge refuses when a planned sample has no row")
        check(merge(raised_rows(), "--dry-run") == 0 and open(rf, encoding="utf-8").read() == before, "--dry-run writes nothing")
        check(merge(raised_rows()) == 0, "merge of right rows")
        got = [r for r in A.read_rows(rf) if A.raise_factor(r)[0]]
        check(sorted((r["test_id"], r["sample"], r["meta"]["limit_raise_run_sample"], r["meta"][A.RAISE_KEY]) for r in got)
              == [(t1["id"], 2, 1, 2), (t1["id"], 3, 2, 2)], "each raised row carries the sample it stands for and the factor: %r"
              % [(r["sample"], r["meta"].get("limit_raise_run_sample")) for r in got])
        check(merge(raised_rows()) == 0 and len([r for r in A.read_rows(rf) if A.raise_factor(r)[0]]) == 2, "a second merge writes nothing twice")
        # the table: sample 2 is replaced by an x2 row that finished (wrong: no code), sample 3 by one cut again
        suite = A.load_v2_suite("coding", tests)
        t = A.build_table([suite], {"coding": [r for r in A.read_rows(rf) if r["model"] == "m"]})
        sm = model_of(t, "m")["suites"]["coding"]
        check(sm["raised"] == {"x2": 2} and sm["limit_cut"] == 1 and sm["raise_unused"] == 0,
              "the real checker: two samples raised x2, one of them cut again at the raised budget - the only sample cut now (the "
              "second task's sample one token short of the budget was never cut): %r" % ({k: sm[k] for k in ("raised", "limit_cut", "raise_unused")},))
        code4 = RL.main(["plan", "--suite", "coding", "--model", "m", "--factor", "4", "--rows", rf, "--tests", tests, "--out", os.path.join(tmp, "p4.json")])
        with open(os.path.join(tmp, "p4.json"), encoding="utf-8") as f:
            p4 = json.load(f)
        check(code4 == 0 and [(i["test_id"], i["samples"], i["raised_budget_tokens"], i["raised_num_ctx"]) for i in p4["items"]]
              == [(t1["id"], [3], 4 * b1, c1 + 3 * b1)], "plan x4: only the sample whose x2 row was cut again: %r" % (p4["items"],))
        # x8: the x4 row of sample 3 was cut too, the owner named the sample
        with open(rf, encoding="utf-8") as f, open(os.path.join(tmp, "rows_x4.jsonl"), "w", encoding="utf-8") as g:
            g.write(f.read() + json.dumps(row(t1["id"], 3, 4 * b1, budget=4 * b1, ctx=c1 + 3 * b1, **{A.RAISE_KEY: 4})) + "\n")
        code8 = RL.main(["plan", "--suite", "coding", "--model", "m", "--factor", "8", "--rows", os.path.join(tmp, "rows_x4.jsonl"), "--tests", tests,
                         "--only", t1["id"] + ":3", "--owner-word", "2026-12-23: 8x", "--out", os.path.join(tmp, "p8.json")])
        with open(os.path.join(tmp, "p8.json"), encoding="utf-8") as f:
            p8 = json.load(f)
        check(code8 == 0 and p8["owner_word"] == "2026-12-23: 8x"
              and [(i["test_id"], i["samples"], i["raised_budget_tokens"], i["raised_num_ctx"]) for i in p8["items"]] == [(t1["id"], [3], 8 * b1, c1 + 7 * b1)],
              "plan x8: the named sample whose x4 row was cut, with the owner's words: %r" % (p8["items"],))
        lf, loop = os.path.join(tmp, "rows_loop.jsonl"), "I check the next item of the list again and it is still the same one. " * 400
        with open(lf, "w", encoding="utf-8") as f:
            f.write("".join(json.dumps(dict(r, response=loop) if A.raise_factor(r)[0] and r["sample"] == 3 else r) + "\n" for r in A.read_rows(rf)))
        code5 = RL.main(["plan", "--suite", "coding", "--model", "m", "--factor", "4", "--rows", lf, "--tests", tests, "--out", os.path.join(tmp, "p5.json")])
        with open(os.path.join(tmp, "p5.json"), encoding="utf-8") as f:
            p5 = json.load(f)
        check(code5 == 0 and p5["samples"] == 0 and p5["looped_not_raised"] == 1 and p4["looped_not_raised"] == 0,
              "plan x4: a sample whose x2 row looped is not raised further (the owner's decision of 2026-12-22): %r" % (p5["items"],))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def part_raise_agentic():
    section("raise_limits.py on the agentic suite: plan, merge and score of a raised run (public set, recorded verdicts)")
    import raise_limits as RL
    tests = os.path.join(HERE, "agentic", "tests_public.json")
    suite = A.load_v2_suite("agentic", tests, agentic={"mode": "trust"})
    t1, t2 = suite.tests[0], suite.tests[1]
    b, c, seed = t1["budget_tokens"], t1["num_ctx"], suite.header["seed"]
    tmp = tempfile.mkdtemp(prefix="raise_selftest_")
    try:
        def row(t, sample, tokens, f=1, ok=True, name=None, **meta):
            rt = A.raised_test(t, f)
            cutoff = tokens >= rt["budget_tokens"]
            mm = {"max_tokens": rt["budget_tokens"], "num_ctx": rt["num_ctx"], "ctx_loaded": rt["num_ctx"], "max_tool_calls": t["max_tool_calls"],
                  "tool_calls": 3, "peak_prompt_tokens": 900, "usage_estimated": False, "harness": suite_harness, "ended_by": "token_budget" if cutoff else "final_answer",
                  "instance": suite.instance_id(rt), "tests_seed": seed, "final_files": {}, "deleted_files": [], "final_files_truncated": False,
                  "hidden": {"passed": ok, "reason": "constructed"}, "unfinished": "cap" if cutoff else None, "transcript": name}
            mm.update(meta)
            return {"tier": "agentic", "model": "m", "test_id": t["id"], "sample": sample, "ok_http": True, "passed": ok and not cutoff,
                    "response": "(no final message)" if cutoff else "done", "eval_count": tokens, "sampling": "vendor_declared", "meta": mm}
        suite_harness = sys.modules["v2_checker_agentic"].harness.HARNESS_VERSION
        rf, pf, xdir = os.path.join(tmp, "rows.jsonl"), os.path.join(tmp, "plan.json"), os.path.join(tmp, "raise")
        rows = [row(t, i, b if (t is t1 and i == 2) else 700) for t in suite.tests for i in (1, 2, 3)]
        rows.append(dict(row(t2, 1, b, ctx_loaded=c - 1), model="small"))
        with open(rf, "w", encoding="utf-8") as f:
            f.write("".join(json.dumps(r) + "\n" for r in rows))
        args = ["--suite", "agentic", "--rows", rf, "--tests", tests]
        code = RL.main(["plan", "--model", "m", "--factor", "2", "--out", pf] + args)
        with open(pf, encoding="utf-8") as f:
            plan = json.load(f)
        check(code == 0 and [(i["test_id"], i["samples"], i["raised_budget_tokens"], i["raised_num_ctx"]) for i in plan["items"]] == [(t1["id"], [2], 2 * b, c + b)]
              and plan["items"][0]["raised_instance"] == suite.instance_id(A.raised_test(t1, 2)) != suite.instance_id(t1),
              "plan: the run its token budget cut, with the fingerprint of the raised test: %r" % (plan["items"],))
        code = RL.main(["plan", "--model", "small", "--factor", "2", "--out", os.path.join(tmp, "ps.json")] + args)
        with open(os.path.join(tmp, "ps.json"), encoding="utf-8") as f:
            ps = json.load(f)
        check(code == 0 and ps["samples"] == 0 and ps["window_too_small"] == 1, "plan: a run whose engine loaded less context than the suite's is not raised")
        # a tool call the budget cut, which the engine answered with HTTP 500 (meta.budget_cut, since 2027-01-01)
        def failed(t, sample, used, mark, f=1, **more):
            r = row(t, sample, used, f=f, ok=False, ended_by="http_error", unfinished=None, hidden=None, **({A.CUT_CALL_KEY: mark} if mark is not None else {}))
            r.update(ok_http=False, passed=False, response="ERROR: http 500: unexpected end of JSON input", **more)
            return r

        good = {"generated": 300, "left": 300, "source": "engine log"}
        check(A.cut_call(failed(t1, 2, b - 300, good)) and A.cut_call(failed(t1, 2, 2 * b - 300, good, f=2)), "cut_call: the generation used up what was left of the budget")
        check(not any(A.cut_call(r) for r in (failed(t1, 2, b - 300, None), failed(t1, 2, b - 301, good), failed(t1, 2, b - 300, dict(good, generated=299)),
                                              failed(t1, 2, b - 300, dict(good, source="")), failed(t1, 2, b - 300, True), failed(t1, 2, b, dict(good, generated=0, left=0)),
                                              dict(failed(t1, 2, b - 300, good), ok_http=True))),
              "cut_call: not without the mark, with numbers that do not agree, without a source, with nothing left, or for an answer")

        def told(cell):
            own = [r for r in rows if r["model"] == "m" and not (r["test_id"] == t1["id"] and r["sample"] == 2)] + cell
            m = model_of(A.build_table([suite], {"agentic": own}), "m")
            s = m["suites"]["agentic"]
            return s["p"][t1["id"]], s["limit_cut"], s["no_answer"], s["raised"], s["raise_unused"]

        third = 2 / 3
        check(told([failed(t1, 2, b - 300, None)]) == (third, 0, 1, {}, 0), "a failed call without the mark is a failed sample without an answer: %r" % (told([failed(t1, 2, b - 300, None)]),))
        check(told([failed(t1, 2, b - 300, good)]) == (third, 1, 0, {}, 0), "with the mark it is the budget, and a failed sample until it is raised: %r" % (told([failed(t1, 2, b - 300, good)]),))
        two = row(t1, 2, 900, f=2, **{A.RAISE_KEY: 2})
        check(told([failed(t1, 2, b - 300, good), two]) == (1.0, 0, 0, {"x2": 1}, 0), "the raised run takes its place: %r" % (told([failed(t1, 2, b - 300, good), two]),))
        check(told([failed(t1, 2, b - 300, None), two]) == (third, 0, 1, {}, 1), "but not the place of a failed call without the mark")
        again, four = failed(t1, 2, 2 * b - 300, good, f=2), row(t1, 2, 900, f=4, **{A.RAISE_KEY: 4})
        again["meta"][A.RAISE_KEY] = 2
        check(told([failed(t1, 2, b - 300, good), again]) == (third, 1, 0, {"x2": 1}, 0) and told([failed(t1, 2, b - 300, good), again, four]) == (1.0, 0, 0, {"x4": 1}, 0),
              "a raised run whose call the budget cut again goes on to x4: %r" % (told([failed(t1, 2, b - 300, good), again]),))
        cf = os.path.join(tmp, "cut.jsonl")
        with open(cf, "w", encoding="utf-8") as f:
            f.write("".join(json.dumps(r) + "\n" for r in [r for r in rows if r["model"] == "m" and r["sample"] != 2] + [failed(t1, 2, b - 300, good), failed(t2, 2, b - 300, None)]))
        code = RL.main(["plan", "--suite", "agentic", "--tests", tests, "--rows", cf, "--model", "m", "--factor", "2", "--out", os.path.join(tmp, "pc.json")])
        with open(os.path.join(tmp, "pc.json"), encoding="utf-8") as f:
            pc = json.load(f)
        check(code == 0 and [(i["test_id"], i["samples"]) for i in pc["items"]] == [(t1["id"], [2])], "plan: the cut call is raised, the failed call without the mark is not: %r" % (pc["items"],))
        os.makedirs(os.path.join(xdir, "x.jsonl.transcripts", "m"))
        xf, tname = os.path.join(xdir, "x.jsonl"), "x.jsonl.transcripts/m/one.json"
        with open(os.path.join(xdir, *tname.split("/")), "w", encoding="utf-8") as f:
            json.dump({"turns": [{"reasoning": "first", "content": ""}, {"reasoning": "again " * 9000, "content": "end"}]}, f)

        def merge(r):
            with open(xf, "w", encoding="utf-8") as f:
                f.write(json.dumps(r) + "\n")
            return RL.main(["merge", "--plan", pf, "--raised", xf, "--rows", rf, "--tests", tests])
        before = open(rf, encoding="utf-8").read()
        for what, bad in (("the suite's own budget", row(t1, 1, 900, name=tname)), ("another instance", row(t1, 1, 900, f=2, name=tname, instance="0" * 16)),
                          ("no transcript", row(t1, 1, 900, f=2, name="x.jsonl.transcripts/m/none.json"))):
            check(merge(bad) == 1 and open(rf, encoding="utf-8").read() == before, "merge refuses a raised agentic row: %s" % what)
        # the path of the transcript comes out of a row: only the form the harness writes, inside the raised file's own folder
        with open(os.path.join(xdir, "outside.json"), "w", encoding="utf-8") as f:
            f.write("{}")
        for bad in ("../rows.jsonl", "outside.json", "x.jsonl.transcripts/../outside.json", "x.jsonl.transcripts/m/../../outside.json", "x.jsonl.transcripts/m\\one.json",
                    os.path.join(xdir, "outside.json").replace("\\", "/"), "x.jsonl.transcripts/./one.json", "y.jsonl.transcripts/m/one.json", "", None, 5, ["m"]):
            check(merge(row(t1, 1, 900, f=2, name=bad)) == 1 and open(rf, encoding="utf-8").read() == before, "merge refuses a transcript path of another form: %r" % (bad,))
        check(merge(row(t1, 1, 2 * b, f=2, name=tname)) == 0, "merge of a right row")
        got = [r for r in A.read_rows(rf) if A.raise_factor(r)[0]]
        check(len(got) == 1 and got[0]["sample"] == 2 and got[0]["meta"][A.LAST_TURN_KEY].endswith("again \nend") and len(got[0]["meta"][A.LAST_TURN_KEY]) == A.LOOP_TAIL
              and os.path.isfile(os.path.join(tmp, *got[0]["meta"]["transcript"].split("/"))), "the row names its sample, holds the end of its last generation, and its transcript lies beside the rows")
        sm = model_of(A.build_table([suite], {"agentic": [r for r in A.read_rows(rf) if r["model"] == "m"]}), "m")
        check(sm["ranked"] and sm["suites"]["agentic"]["raised"] == {"x2": 1} and sm["suites"]["agentic"]["looped"] == 1,
              "the real checker: raised x2, cut again, a repetition - the model's failure: %s" % " | ".join(sm["why_unranked"] + sm["flags"]))
        with open(rf, "w", encoding="utf-8") as f:
            f.write(before + json.dumps(row(t1, 2, 900, f=2, **{A.RAISE_KEY: 2})) + "\n")
        sm = model_of(A.build_table([suite], {"agentic": [r for r in A.read_rows(rf) if r["model"] == "m"]}), "m")
        check(sm["ranked"] and sm["I"] == 1.0, "the real checker: a raised run that finished and passes takes the cut one's place: I %s %s" % (sm["I"], sm["why_unranked"]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def part_guards():
    section("rows that do not say which instance set or which limits they were generated under")
    s = make_suite("s", 4)
    doc = {"seed": "live", "tests": s.tests}
    live = A.Suite("s", s.tests, s.grade, s.stop_kind, foreign=A._tests_seed_check(doc))
    own = [dict(r, meta=dict(r["meta"], tests_seed="live")) for r in make_rows("m", s, all_pass(s))]

    def one(suite, rows):
        t = A.build_table([suite], {suite.name: rows})
        m = t["models"][0]
        return m, " | ".join(m["why_unranked"]), A.problems(t)
    m, why, bad = one(live, own)
    check(m["ranked"] and m["I"] == 1.0 and not bad, "rows that name the set of the tests file are scored")
    # ---- no stamp at all: the first version scored such rows, whatever set they came from
    bare = [dict(r, meta=dict((k, v) for k, v in r["meta"].items() if k != "tests_seed")) for r in own]
    m, why, bad = one(live, bare)
    check(not m["ranked"] and "instance set not recorded" in why and "12 row(s)" in why and bad and m["suites"]["s"]["attempted"] == 0,
          "rows that hold an answer and carry no meta.tests_seed must not be scored: ranked %s, %s" % (m["ranked"], why))
    elsewhere = [dict(r, tests_seed="live", meta=dict(r["meta"], tests_set="live")) for r in bare]
    m, why, bad = one(live, elsewhere)
    check(not m["ranked"] and "instance set not recorded" in why and bad, "the stamp under another name is no stamp: %s" % why)
    m, why, bad = one(live, [dict(r, meta=dict(r["meta"], tests_seed=20261205)) for r in own])
    check(not m["ranked"] and "another instance set" in why and bad, "rows of another set: %s" % why)
    # a transport failure answers no instance: without a stamp it stays a failed sample
    lost = [dict(r, ok_http=False, response="ERROR: timed out", meta={}) if r["sample"] == 1 else r for r in own]
    m, why, bad = one(live, lost)
    check(m["ranked"] and abs(m["I"] - 2 / 3.0) < 1e-12 and not bad, "a transport failure without a stamp is a failed sample: %s %s" % (m["I"], why))
    # ---- a sample index that is not a whole number: 1 and "1" would be two samples of one cell
    m, why, bad = one(live, own + [dict(own[0], sample="1")])
    check(not m["ranked"] and "not a whole number" in why and bad, "a sample index written as text: %s" % why)
    m, why, bad = one(live, [dict(r, sample=float(r["sample"])) for r in own])
    check(not m["ranked"] and "not a whole number" in why, "a sample index written as a float: %s" % why)
    # ---- the token budget a row names, however it is spelled
    # A budget is read as the five suite checkers read it (budget_value: a text counts when it is digits with an
    # optional sign). The texts "2000.0", "2e3" and "2_000" are "not a whole number" for the checkers' damaged(),
    # and this program says the same sentence (repair of 2026-12-08: it read them as 2000 through whole()).
    for spelled, text in ((2000, "token budget 2000, the suite's is 1000"), ("2000", "token budget 2000, the suite's is 1000"),
                          (2000.0, "token budget 2000, the suite's is 1000"), (" +2000 ", "token budget 2000, the suite's is 1000"),
                          ("2000.0", "meta.num_predict '2000.0' is not a whole number"), ("2e3", "meta.num_predict '2e3' is not a whole number"),
                          ("2_000", "meta.num_predict '2_000' is not a whole number"), ("2k", "meta.num_predict '2k' is not a whole number")):
        m, why, bad = one(live, [dict(r, meta=dict(r["meta"], num_predict=spelled)) for r in own])
        check(not m["ranked"] and text in why, "num_predict %r: ranked %s, %s" % (spelled, m["ranked"], why))
    check([A.budget_value(v) for v in (7, "7", " 7 ", "+7", "-7", 7.0, -1.0, "7.0", "7e0", "7_0", "0.0", True, None, "7k", 7.5, "", float("inf"), [7],
                                       10 ** 12 - 1, "9" * 12, 10 ** 12, "9" * 13, 1e12, 10 ** 400, float("nan"), "\u0667", "\x1f7\x1f")]
          == [7, 7, 7, 7, -7, 7, -1, None, None, None, None, None, None, None, None, None, None, None,
              10 ** 12 - 1, 10 ** 12 - 1, None, None, None, None, None, None, None],
          "budget_value() on its examples: a text is a budget only when it is at most 12 of the digits 0-9 with an optional "
          "sign, and a number only below 10**12 in magnitude")
    # ---- ONLY A POSITIVE WHOLE NUMBER IS A BUDGET (fourth external review, 3.4; decision of 2026-12-08). A
    # recorded budget of -1 or 0 - an engine's "no limit" - is not the suite's budget: the model is unranked,
    # in the words the five checkers' damaged() uses, under each of the three keys, whatever stands under the
    # other keys. (This is the line for a suite whose checker has no damaged(), as the constructed one here;
    # with the five real checkers the cell is an error before it - part_damaged_battery, part_real_checkers.)
    for key in A.BUDGET_KEYS:
        for value in (-1, 0, "-1", -1.0):
            said = "meta.%s %r is not a positive budget" % (key, value)
            m, why, bad = one(live, [dict(r, meta=dict(r["meta"], **{key: value})) for r in own])
            check(not m["ranked"] and m["I"] is None and ("rows generated under other limits than the suite's (%s in 12 row(s))" % said) in why,
                  "%s %r: ranked %s, %s" % (key, value, m["ranked"], why))
            row = {"eval_count": 5, "meta": {key: value}}
            check(A.named_budget(row) == (None, said) and A.row_budget(row) is None and P.budget_of({"budget_tokens": 1000}, row) is None,
                  "%s %r: named_budget %r, and pilot_check.budget_of falls back to the budget of the test (%r)"
                  % (key, value, A.named_budget(row), P.budget_of({"budget_tokens": 1000}, row)))
    check(A.named_budget({"meta": {"num_predict": 1000, "max_tokens": -1}}) == (None, "meta.max_tokens -1 is not a positive budget")
          and A.named_budget({"meta": {"n_predict": "abc", "max_tokens": -1}}) == (None, "meta.n_predict 'abc' is not a whole number"),
          "named_budget looks at all three keys and names the first value that is no budget")
    check(A.named_budget({"meta": {"num_predict": 1000}}) == (1000, None) and A.named_budget({"meta": {"max_tokens": "1000"}}) == (1000, None)
          and A.named_budget({"meta": {}}) == (None, None) and A.named_budget({}) == (None, None)
          and A.named_budget({"meta": {"n_predict": 700, "max_tokens": 900}}) == (700, None),
          "named_budget: a positive whole number is the budget (the first of the three keys), no key is no budget")
    check(P.budget_of({"budget_tokens": 1000}, {}) == 1000 and P.budget_of({"budget_tokens": 1000}, {"meta": {"num_predict": 500}}) == 500
          and P.budget_of({}, {}) is None, "pilot_check.budget_of: the row's budget, else the test's, else none")
    for spelled in (1000, "1000", 1000.0, " 1000 "):
        m, why, bad = one(live, [dict(r, meta=dict(r["meta"], num_predict=spelled)) for r in own])
        check(m["ranked"], "num_predict %r is the suite's budget: %s" % (spelled, why))
    check([A.whole(v) for v in (7, "7", 7.0, "7.0", " 7 ", True, None, "7k", 7.5, "", float("inf"), float("nan"), [7])]
          == [7, 7, 7, 7, 7, None, None, None, None, None, None, None, None], "whole() on its examples")
    # ---- the agentic guards (constructed suite; the real one is exercised with the real checkers)
    tests = [{"id": "g%d" % i, "budget_tokens": 1000, "num_ctx": 4000, "max_tool_calls": 20} for i in (1, 2, 3, 4)]
    ag = A.Suite("agentic", tests, lambda t, r: (bool(r["_ok"]), "constructed"), lambda t, r: r.get("_kind"),
                 foreign=A.agentic_foreign(lambda t: "fp-" + t["id"]), conditions=A.agentic_conditions)

    def runs(tokens=300, **meta):
        out = []
        for t in tests:
            for k in (1, 2, 3):
                mm = {"max_tokens": 1000, "max_tool_calls": 20, "tool_calls": 7, "instance": "fp-" + t["id"], "engine": "ollama"}
                mm.update(meta)
                out.append({"tier": "agentic", "model": "m", "test_id": t["id"], "sample": k, "ok_http": True, "response": "Done.",
                            "eval_count": tokens, "total_s": 9.0, "sampling": "vendor_declared", "_ok": True,
                            "meta": dict((key, v) for key, v in mm.items() if v is not DROP)})
        return out
    m, why, bad = one(ag, runs())
    check(m["ranked"] and m["I"] == 1.0 and not bad, "agentic runs of this instance under the suite's limits are scored: %s" % why)
    m, why, bad = one(ag, runs(instance=DROP))
    check(not m["ranked"] and "instance set not recorded" in why and "no meta.instance" in why and bad,
          "an agentic run without meta.instance must not be scored: ranked %s, %s" % (m["ranked"], why))
    m, why, bad = one(ag, runs(instance="0123456789abcdef"))
    check(not m["ranked"] and "another instance of the task" in why and bad, "an agentic run of another instance: %s" % why)
    for spelled in (25, "25", 25.0, "25.0"):
        m, why, bad = one(ag, runs(max_tool_calls=spelled, tool_calls=23))
        check(not m["ranked"] and "tool-call limit 25, the suite's is 20" in why, "max_tool_calls %r: ranked %s, %s" % (spelled, m["ranked"], why))
    m, why, bad = one(ag, runs(max_tool_calls="many"))
    check(not m["ranked"] and "a tool-call limit that cannot be read ('many')" in why, "an unreadable tool-call limit: %s" % why)
    for used in (23, "23", 23.0):
        m, why, bad = one(ag, runs(max_tool_calls=DROP, tool_calls=used))
        check(not m["ranked"] and "23 tool calls used, the suite's limit is 20" in why,
              "no limit recorded and %r calls used: ranked %s, %s" % (used, m["ranked"], why))
    m, why, bad = one(ag, runs(max_tool_calls=DROP, tool_calls=20))
    check(m["ranked"], "no limit recorded, 20 calls used: the run stayed inside the suite's limit (%s)" % why)
    m, why, bad = one(ag, runs(max_tool_calls="20", tool_calls="20"))
    check(m["ranked"], "the suite's limit written as text is the suite's limit (%s)" % why)
    # neither the limit nor the calls: nothing shows that the run kept to the suite's limit
    m, why, bad = one(ag, runs(max_tool_calls=DROP, tool_calls=DROP))
    check(not m["ranked"] and "neither a tool-call limit nor the tool calls used are recorded (the suite's limit is 20)" in why,
          "a run that records neither its tool-call limit nor its calls: ranked %s, %s" % (m["ranked"], why))
    m, why, bad = one(ag, runs(tool_calls=DROP))
    check(m["ranked"], "the suite's limit named and no calls recorded: the row says which limit the run was held to (%s)" % why)
    m, why, bad = one(ag, runs(max_tool_calls=DROP, tool_calls=0))
    check(m["ranked"], "no limit recorded and 0 calls used is a count, not a missing one (%s)" % why)
    # A run that names no token budget is held to the budget of its test by the suite's own
    # stop_kind(row, test) - the checker fails it as cut at the budget - so it is no longer a run
    # "under other limits" here (until 2026-12-07 this program unranked the model, because the
    # agentic stop_kind had no test to fall back on; the real suite is exercised in part 3).
    for tokens in (1000, "1250", 999):
        check(A.agentic_conditions(tests[0], runs(tokens=tokens, max_tokens=DROP)[0]) is None,
              "a run that names no token budget (%r tokens) is a run under other limits: %s"
              % (tokens, A.agentic_conditions(tests[0], runs(tokens=tokens, max_tokens=DROP)[0])))
    m, why, bad = one(ag, runs(tokens=1000, max_tokens=DROP))
    check(m["ranked"] and not bad, "no budget named: the model is ranked, the verdict is the checker's (%s)" % why)
    m, why, bad = one(ag, runs(max_tokens=2000))
    check(not m["ranked"] and "token budget 2000, the suite's is 1000" in why, "another agentic budget: %s" % why)
    m, why, bad = one(ag, runs(limits_overridden=["max_tool_calls"]))
    check(not m["ranked"] and "limits overridden: max_tool_calls" in why, "limits the row says were overridden: %s" % why)
    # ---- a damaged row and a scored row without a verdict: the cell is an error, not a failed sample
    def hooked(**kw):
        return A.Suite("s", s.tests, s.grade, s.stop_kind, foreign=A._tests_seed_check(doc), **kw)
    spoiled = [dict(r, eval_count="48,000") if (r["test_id"], r["sample"]) == (s.ids[0], 2) else r for r in own]
    m, why, bad = one(hooked(damaged=lambda r: "eval_count %r is not a whole number" % (r["eval_count"],)
                             if isinstance(r.get("eval_count"), str) else None), spoiled)
    check(not m["ranked"] and "1 cell(s) cannot be scored (a row of the cell is damaged (eval_count '48,000' is not a whole number))" in why
          and bad and m["suites"]["s"]["attempted"] == 3,
          "a cell that holds a damaged row is an error, the model has no place: ranked %s, %s" % (m["ranked"], why))
    m, why, bad = one(live, spoiled)
    check(m["ranked"] and not bad, "(a suite whose checker has no damaged() scores what its grade() says: %s)" % why)
    # a checker whose damaged() RAISES on a row cannot read that row: the cell is an error that names the exception,
    # never a traceback of this program. (None of the five checkers of bench/v2 raises on a value a JSON document
    # can hold - part_damaged_battery -, so the case is made here with a constructed checker.)
    def raising(r):
        if isinstance(r.get("eval_count"), str):
            raise OverflowError("int too large to convert to float")
        return None
    try:
        m, why, bad = one(hooked(damaged=raising), spoiled)
    except Exception as e:
        m, why, bad = {"ranked": None, "suites": {"s": {"attempted": None}}}, "RAISED %s: %s" % (type(e).__name__, e), False
    check(m["ranked"] is False and bad and "a row of the cell is damaged (the suite checker cannot read the row: damaged() raised "
          "OverflowError: int too large to convert to float)" in why,
          "a cell with a row on which the checker's damaged() raises is an error that names the exception, the model has no "
          "place: ranked %s, %s" % (m["ranked"], why))
    # what is wrong with a damaged row stands at the END of the checker's sentence, behind the value: a value of 400
    # digits must not push it out of the error (until the pass of 2026-12-09 the reason was cut after 300 characters)
    long_reason = "meta.num_predict %d is not a whole number" % (10 ** 400)
    clipped = A.clip_middle(long_reason)
    check(A.clip_middle("eval_count '48,000' is not a whole number") == "eval_count '48,000' is not a whole number"
          and len(clipped) <= A.REASON_MAX and clipped.startswith("meta.num_predict 1000000") and clipped.endswith(" is not a whole number")
          and " ... " in clipped,
          "clip_middle: a reason that is too long keeps its beginning and its end (%d characters: %s ... %s)"
          % (len(clipped), clipped[:30], clipped[-30:]))
    m, why, bad = one(hooked(unscored=lambda t, r: "nothing to replay" if (r["test_id"], r["sample"]) == (s.ids[1], 3) else None), own)
    check(not m["ranked"] and "1 of its 3 scored sample(s) have no verdict and are not scored - sample 3: nothing to replay" in why
          and bad and m["suites"]["s"]["attempted"] == 3 and s.ids[1] not in m["suites"]["s"]["p"],
          "a cell in which a scored sample has no verdict is not scored - neither as a failed sample nor at all: "
          "ranked %s, %s" % (m["ranked"], why))
    # a sample that holds no answer is asked nothing: a transport failure stays a failed sample
    lost2 = [dict(r, ok_http=False, response="ERROR: timed out") if r["sample"] == 3 else r for r in own]
    m, why, bad = one(hooked(unscored=lambda t, r: "never asked of a row without an answer"), [r for r in lost2 if r["sample"] == 3])
    check(not bad and "no verdict" not in why and m["suites"]["s"]["no_answer"] == 4, "a transport failure is not asked for a verdict: %s" % why)
    # ---- the number of bootstrap replicates
    for n in (0, -5):
        try:
            A.build_table([s], {"s": make_rows("m", s, all_pass(s))}, replicates=n)
            check(False, "%d bootstrap replicates were accepted" % n)
        except A.InputError as e:
            check("at least 1" in str(e), "replicates %d: %s" % (n, e))


def part_damaged_battery():
    """Fourth external review, 3.4, and the decision of 2026-12-08: a recorded token budget that is not
    positive makes a DAMAGED row - one rule in the five damaged() functions (the four single-turn
    checkers and agentic/harness.py) and in aggregate.py. One battery of rows is put to all five."""
    section("a recorded budget that is not positive: the five damaged() functions answer alike, and aggregate.py with them")
    suites = {}
    for name in A.SUITE_ORDER:
        try:
            suites[name] = A.load_v2_suite(name, public=True, agentic={"mode": "trust"})     # nothing is executed
        except A.InputError as e:
            check(False, "suite %s cannot be loaded: %s" % (name, e))
    if len(suites) < 5:
        return
    mods = dict((name, sys.modules["v2_checker_" + name]) for name in A.SUITE_ORDER)
    harness = getattr(mods["agentic"], "harness", None)
    funcs = dict((name, getattr(mods[name], "damaged", None)) for name in ("coding", "longctx_code", "reasoning", "text"))
    funcs["agentic/harness.py"] = getattr(harness, "damaged", None)
    if not check(all(callable(f) for f in funcs.values()) and getattr(mods["agentic"], "damaged", None) is funcs["agentic/harness.py"],
                 "every checker of bench/v2 has damaged(row), and the agentic checker's is the harness's: %s"
                 % sorted(n for n, f in funcs.items() if not callable(f))):
        return
    check(all(suites[name].damaged is getattr(mods[name], "damaged") for name in A.SUITE_ORDER),
          "aggregate.py asks each suite's own damaged() about a row")
    not_positive = (-1, 0, "-1", -1.0)                # the four values the decision names
    # ONE RULE FOR NUMBERS THAT ARE NO COUNT OF TOKENS (the pass of 2026-12-09). A whole number
    # is a count or a budget only below 10**12 in magnitude; text is a whole number when it holds the digits 0-9, at
    # most 12 of them, with an optional sign and blanks around them. Everything else that stands where a count or a
    # budget should stand is "not a whole number" - in the five damaged() functions and in aggregate.py, in the same
    # words - and NO value a JSON document can hold makes one of them raise. (Before that pass the coding and the
    # long-context checker had the bound and the other three did not: they took 10**12 for a budget and stopped with
    # an OverflowError on a recorded budget of 400 digits; and all five stopped with a ValueError on the text
    # "\x1f48\x1f" - a control character their pattern read as a blank and int() does not.)
    limit, huge = 10 ** 12, 10 ** 400
    no_count = (limit, limit + 1, -limit, -(limit + 1), 2 ** 63, -(2 ** 63), 5 * 10 ** 15, huge, -huge, 10 ** 4000,       # integers
                1e12, -1e12, 1e15, 1e300, -1e300, 1.7976931348623157e308, float("inf"), float("-inf"), float("nan"),     # floats
                "9" * 13, "-" + "9" * 13, "1" + "0" * 12, "0" * 12 + "1", "4" * 400, "-" + "4" * 400, "9" * 5000,          # text
                "\x1f48\x1f", "\xa048\xa0", "\u0664\u0668", "\uff14\uff18", "NaN", "Infinity", "-Infinity", "1e400")
    below = ((limit - 1, limit - 1), ("9" * 12, limit - 1), ("0" * 11 + "1", 1), (1e11, 10 ** 11), (999999999999.0, limit - 1),
             ("+" + "9" * 12, limit - 1), (" 48000\n", 48000), ("\t48000\r\n", 48000))                 # (value, the budget it is)
    below_not_positive = (-(limit - 1), "-" + "9" * 12, -999999999999.0)
    battery, budget_rows = [], []
    for key in A.BUDGET_KEYS:
        for value in not_positive + ("0", -5, " -1 ", 0.0, 1, 48000, "48000", 48000.0, " 48000 ", "48,000", "48000.0", "64k", "abc",
                                     900.5, [48000], True, False, "", None, {}, {"n": 48000}, [], [[48000]],
                                     "1e3", "1_000", "0.0", "-1.0", "+7", "-0", -0.0, 5e-324, 0.1
                                     ) + no_count + tuple(v for v, _ in below) + below_not_positive:
            battery.append(("meta.%s = %s" % (key, _short(value)), {"eval_count": 900, "response": "x", "done_reason": "stop", "meta": {key: value}}))
            budget_rows.append(battery[-1])
    below_zero = (-1, -5, "-5", -1.0, " -5 ", "-1", -900)       # token counts below zero: whole numbers, and no count an engine gave
    zero = (0, "0", "-0", -0.0, "+0", " 0 ")                    # ... while zero, however it is written, stays a count
    for value in (900, "900", 900.0, "9,00", "900.0", 900.5, 0.5, -0.5, [9], True, False, None, {}) + below_zero + zero + no_count + tuple(v for v, _ in below) + below_not_positive:
        battery.append(("eval_count = %s" % _short(value), {"eval_count": value, "response": "x", "meta": {"num_predict": 48000}}))
        battery.append(("eval_count = %s, no meta" % _short(value), {"eval_count": value, "response": "x"}))
    battery += [("num_predict 48000 next to max_tokens -1", {"eval_count": 900, "meta": {"num_predict": 48000, "max_tokens": -1}}),
                ("n_predict 'abc' next to max_tokens -1", {"eval_count": 900, "meta": {"n_predict": "abc", "max_tokens": -1}}),
                ("num_predict -1 next to n_predict 0", {"eval_count": 900, "meta": {"num_predict": -1, "n_predict": 0}}),
                ("eval_count '9,00' next to num_predict -1", {"eval_count": "9,00", "meta": {"num_predict": -1}}),
                ("num_predict 48000 next to max_tokens of 400 digits", {"eval_count": 900, "meta": {"num_predict": 48000, "max_tokens": huge}}),
                ("num_predict of 400 digits next to n_predict -1", {"eval_count": 900, "meta": {"num_predict": huge, "n_predict": -1}}),
                ("eval_count of 400 digits next to num_predict -1", {"eval_count": huge, "meta": {"num_predict": -1}}),
                ("a row without meta", {"eval_count": 900, "response": "x"}), ("meta that is not an object", {"eval_count": 900, "meta": "x"}),
                ("meta that is a number of 400 digits", {"eval_count": 900, "meta": huge}), ("meta that is a list", {"eval_count": 900, "meta": [huge]}),
                ("an empty row", {})]
    differ, raised, answers = [], [], {}
    for label, row in battery:
        got = {}
        for name, f in sorted(funcs.items()):
            try:
                got[name] = f(json.loads(json.dumps(row)))    # the row as Python reads it from a JSON line (Infinity, NaN)
            except Exception as e:                           # a row must be answered, not raised on
                got[name] = "RAISED %s: %s" % (type(e).__name__, str(e)[:80])
                raised.append((label, name, got[name]))
        answers[label] = got["coding"]
        if len(set(got.values())) != 1:
            differ.append((label, dict((n, str(a)[-60:]) for n, a in got.items())))
    check(not raised, "damaged(row) raised on %d row(s) of the battery, first: %s" % (len(raised), raised[:1]))
    check(not differ, "the five damaged() functions do not give the same answer on %d of the %d rows of the battery, first: %s"
          % (len(differ), len(battery), differ[:1]))
    # aggregate.py reads a recorded budget AS THE CHECKERS DO: on every row of the battery that carries one value
    # under one budget key, named_budget gives the sentence damaged() gives - or none where damaged() gives none
    # (repair of 2026-12-08: it read the texts "1e3", "1_000" and "48000.0" as numbers, and called the texts "0.0"
    # and "-1.0" "not a positive budget" where the checkers say "not a whole number"; the pass of 2026-12-09: it took
    # 10**12 and 1e300 for budgets), and its functions that read a budget raise on none of them
    apart, agg_raised = [], []
    for label, row in budget_rows:
        try:
            said = A.named_budget(json.loads(json.dumps(row)))[1]
            A.row_budget(json.loads(json.dumps(row)))
            A.default_conditions({"budget_tokens": 48000}, json.loads(json.dumps(row)))
        except Exception as e:
            said = "RAISED %s" % type(e).__name__
            agg_raised.append((label, said))
        if said != answers[label]:
            apart.append((label, str(answers[label])[-60:], str(said)[-60:]))
    check(not agg_raised, "aggregate.py (named_budget, row_budget, default_conditions) raised on %d row(s) of the battery, first: %s"
          % (len(agg_raised), agg_raised[:1]))
    check(not apart, "aggregate.named_budget and the checkers' damaged() read a recorded budget differently on %d of %d rows, first: %s"
          % (len(apart), len(budget_rows), apart[:3]))
    # ... and WHAT the one answer is. The bound is one constant with one value in the six files:
    homes = dict((name, mods[name]) for name in ("coding", "longctx_code", "reasoning", "text"))
    homes.update({"agentic/harness.py": harness, "aggregate.py": A})
    check(all(getattr(m, "COUNT_LIMIT", None) == limit for m in homes.values()),
          "COUNT_LIMIT is 10**12 in the five checkers and in aggregate.py: %s"
          % dict((n, getattr(m, "COUNT_LIMIT", None)) for n, m in homes.items() if getattr(m, "COUNT_LIMIT", None) != limit))
    wrong_big = []
    for value in no_count:
        for key in A.BUDGET_KEYS:
            row = json.loads(json.dumps({"eval_count": 900, "response": "x", "done_reason": "stop", "meta": {key: value}}))
            want = "meta.%s %r is not a whole number" % (key, row["meta"][key])
            if answers["meta.%s = %s" % (key, _short(value))] != want or A.named_budget(row) != (None, want) or A.budget_value(row["meta"][key]) is not None:
                wrong_big.append(("meta.%s" % key, _short(value), str(answers["meta.%s = %s" % (key, _short(value))])[-40:]))
        row = json.loads(json.dumps({"eval_count": value}))
        if answers["eval_count = %s" % _short(value)] != "eval_count %r is not a whole number" % (row["eval_count"],):
            wrong_big.append(("eval_count", _short(value), str(answers["eval_count = %s" % _short(value)])[-40:]))
    check(not wrong_big, "a number of 10**12 or more in either direction - an integer (10**12, 2**63, 400 digits), a float (1e12, 1e300, "
          "Infinity, NaN), text of more than 12 digits - and text that is not the digits 0-9 (a control character, a no-break "
          "space, digits of another script) is '... is not a whole number' as the token count and under each budget key, in the "
          "five checkers and in aggregate.py (%d values); wrong: %s" % (len(no_count), wrong_big[:3]))
    wrong_small = []
    for value, n in below:
        for key in A.BUDGET_KEYS:
            if answers["meta.%s = %s" % (key, _short(value))] is not None or A.named_budget({"meta": {key: value}}) != (n, None):
                wrong_small.append((key, _short(value), answers["meta.%s = %s" % (key, _short(value))], A.named_budget({"meta": {key: value}})))
        if answers["eval_count = %s" % _short(value)] is not None:
            wrong_small.append(("eval_count", _short(value), answers["eval_count = %s" % _short(value)]))
    for value in below_not_positive:
        for key in A.BUDGET_KEYS:
            want = "meta.%s %r is not a positive budget" % (key, value)
            if answers["meta.%s = %s" % (key, _short(value))] != want or A.named_budget({"meta": {key: value}}) != (None, want):
                wrong_small.append((key, _short(value), answers["meta.%s = %s" % (key, _short(value))]))
        if answers["eval_count = %s" % _short(value)] != "eval_count %r is negative" % (value,):
            wrong_small.append(("eval_count", _short(value), answers["eval_count = %s" % _short(value)]))
    check(not wrong_small, "... while a whole number below 10**12 is read as before: 10**12 - 1, twelve digits as text and 1e11 are "
          "budgets and counts, and their negatives are whole numbers - no positive budget, and a negative token count; wrong: %s" % wrong_small[:3])
    # A TOKEN COUNT BELOW ZERO (external review of 2026-12-09, finding 3.1). -5 is a whole number, so until that day
    # damaged() answered nothing for it in all five checkers: the row was graded as a finished answer and the model was
    # ranked on it. No engine counts fewer than no tokens: the row is damaged, named "eval_count <value> is negative",
    # in the same words in the five (the battery above already holds that they agree and that none raises). Zero stays
    # a count - an empty reply, or one the engine aborted.
    wrong_neg = []
    for value in below_zero:
        for label in ("eval_count = %s" % _short(value), "eval_count = %s, no meta" % _short(value)):
            if answers[label] != "eval_count %r is negative" % (value,):
                wrong_neg.append((label, answers[label]))
    for value in zero:
        for label in ("eval_count = %s" % _short(value), "eval_count = %s, no meta" % _short(value)):
            if answers[label] is not None:
                wrong_neg.append((label, answers[label]))
    for value in (0.5, -0.5, False):                  # not whole numbers: named as such, not as negative
        if answers["eval_count = %s" % _short(value)] != "eval_count %r is not a whole number" % (value,):
            wrong_neg.append(("eval_count = %s" % _short(value), answers["eval_count = %s" % _short(value)]))
    check(not wrong_neg and len(below_zero) == 7,
          "a token count below zero - -1, -5, \"-5\", -1.0 and three more spellings - is a damaged row named 'eval_count <value> is "
          "negative' in the five damaged() functions, with and without a recorded budget, and zero (0, \"0\", \"-0\", -0.0) stays "
          "a count; wrong: %s" % wrong_neg[:3])
    count_rule = ("    if not whole(row.get(\"eval_count\")):\n"
                  "        return \"eval_count %r is not a whole number\" % (row.get(\"eval_count\"),)\n"
                  "    if row.get(\"eval_count\") is not None and float(row.get(\"eval_count\")) < 0:\n"
                  "        return \"eval_count %r is negative\" % (row.get(\"eval_count\"),)\n")
    for rel in ("coding/checker.py", "longctx_code/checker.py", "reasoning/checker.py", "text/checker.py", "agentic/harness.py"):
        src = _read_any(os.path.join(HERE, *rel.split("/"))).replace("\r\n", "\n")
        check(src.count(count_rule) == 1, "%s: damaged() does not hold the two statements about a negative token count, character "
              "for character, right after its test for a whole number (found %d time(s))" % (rel, src.count(count_rule)))
    for name in A.SUITE_ORDER:
        s = suites[name]
        t = s.tests[0]
        key = "max_tokens" if name == "agentic" else "num_predict"
        rows = []
        for model in ("m1", "m2", "m3"):
            for k in (1, 2, 3):
                meta = {"engine": "ollama", key: huge if (model, k) == ("m2", 2) else t["budget_tokens"], "num_ctx": t["num_ctx"],
                        "tests_seed": s.header.get("seed"), "done_reason": "stop"}
                if name == "agentic":
                    meta.update({"instance": harness.instance_id(t), "max_tool_calls": t["max_tool_calls"], "tool_calls": 3,
                                 "ended_by": "final_answer", "hidden": {"passed": False, "reason": "constructed"}, "final_files": {}})
                rows.append({"tier": "v2_" + name, "model": model, "test_id": t["id"], "sample": k, "ok_http": True, "response": "x",
                             "eval_count": 900, "total_s": 1.0, "done_reason": "stop", "sampling": "vendor_declared", "meta": meta})
        try:
            per = A.score_suite(s, rows)["m2"]
            table_row = model_of(A.build_table([s], {name: rows}), "m2")
            gate = P.check([s], {name: rows})[name]
            outcome = None
        except Exception as e:                          # what the repair of 2026-12-08 removed: a traceback of this program
            outcome = "%s: %s" % (type(e).__name__, e)
        if not check(outcome is None, "%s: a row with a recorded budget of 400 digits ends aggregate.py or pilot_check.py with %s" % (name, outcome)):
            continue
        err = per["errors"].get(t["id"]) or ""
        # the cell is an error, in the checker's own words (the suite's damaged() answers; before the pass of 2026-12-09, which gave the five one bound, three of them raised here and the error named the exception)
        # (the number stands in the middle of the checker's sentence: aggregate.clip_middle keeps both ends of it)
        check(err.startswith("a row of the cell is damaged (meta.%s 1000000" % key) and err.endswith(" is not a whole number)")
              and len(err) <= 240 and t["id"] not in per["cells"] and not per["conditions"],
              "%s: a row with a recorded budget of 400 digits is an error cell, named 'meta.%s ... is not a whole number' by the "
              "suite's checker: errors %s ... %s, conditions %s"
              % (name, key, str(per["errors"])[:90], err[-40:], sorted(per["conditions"])[:1]))
        check(not table_row["ranked"] and table_row["I"] is None and any(r.startswith("incomplete: m2") for r in gate["reasons"]),
              "%s: the model with that row is not ranked, and the gate calls its run incomplete: %s / %s"
              % (name, " | ".join(table_row["why_unranked"])[:200], [r[:80] for r in gate["reasons"]][:3]))
        # ... and the same for a TOKEN COUNT that is no count (400 digits, Infinity as Python reads it from JSON)
        for count in (huge, float("inf")):
            rows_c = [dict(r, eval_count=count, meta=dict(r["meta"], **{key: t["budget_tokens"]})) if (r["model"], r["sample"]) == ("m2", 2)
                      else dict(r, meta=dict(r["meta"], **{key: t["budget_tokens"]})) for r in rows]
            try:
                per_c = A.score_suite(s, rows_c)["m2"]
                ranked_c = model_of(A.build_table([s], {name: rows_c}), "m2")["ranked"]
                P.check([s], {name: rows_c})
                err_c = per_c["errors"].get(t["id"]) or ""
            except Exception as e:
                err_c, ranked_c = "RAISED %s: %s" % (type(e).__name__, str(e)[:80]), None
            check(err_c.startswith("a row of the cell is damaged (eval_count ") and err_c.endswith(" is not a whole number)") and ranked_c is False,
                  "%s: a row with a token count of %s is an error cell, named by the suite's checker, and the model is not ranked: "
                  "%s ... %s" % (name, _short(count), err_c[:90], err_c[-40:]))
        # ... and for a TOKEN COUNT BELOW ZERO (finding 3.1 of 2026-12-09), and for the two other counts the agentic view
        # used to hide: the row is that of a run that did work (three tool calls), and until that day harness.scoring_view
        # - which stands between the stored row and damaged() here and in the agentic checker's score() - wrote an
        # estimated count of 1 over -5, 0.5 and false, so the cell was SCORED. The cell is an error by the checker's name,
        # the model is not ranked, and the gate calls the run incomplete - it does not say that an answer "carries no
        # token count", which is what it said of -5 while the checkers let the row through.
        for count in (-1, -5, "-5", -1.0, 0.5, False):
            rows_c = [dict(r, eval_count=count, meta=dict(r["meta"], **{key: t["budget_tokens"]})) if (r["model"], r["sample"]) == ("m2", 2)
                      else dict(r, meta=dict(r["meta"], **{key: t["budget_tokens"]})) for r in rows]
            want = ("a row of the cell is damaged (eval_count %r is negative)" if count not in (0.5, False)
                    else "a row of the cell is damaged (eval_count %r is not a whole number)") % (count,)
            try:
                per_c = A.score_suite(s, rows_c)["m2"]
                m2 = model_of(A.build_table([s], {name: rows_c}), "m2")
                gate_c = P.check([s], {name: rows_c})[name]["reasons"]
                got_c = (per_c["errors"].get(t["id"]), t["id"] in per_c["cells"], m2["ranked"], m2["I"])
            except Exception as e:
                got_c, gate_c = ("RAISED %s: %s" % (type(e).__name__, str(e)[:80]), None, None, None), []
            check(got_c == (want, False, False, None),
                  "%s: a row with a token count of %r is an error cell, named by the suite's checker, in no score, and the model is "
                  "not ranked: %s" % (name, count, got_c))
            check(any(r.startswith("incomplete: m2") and want in r for r in gate_c) and not any("carry no token count" in r for r in gate_c),
                  "%s: the gate calls the run of the model with a token count of %r incomplete, with the checker's sentence, and "
                  "does not say that an answer carries no token count: %s" % (name, count, [r[:110] for r in gate_c][:4]))
    # the rule itself: -1, 0, "-1", -1.0 under each of the three keys is a damaged row, by this name, in all five
    wrong = []
    for key in A.BUDGET_KEYS:
        for value in not_positive:
            said = "meta.%s %r is not a positive budget" % (key, value)
            row = {"eval_count": 900, "response": "x", "done_reason": "stop", "meta": {key: value}}
            for name, f in sorted(funcs.items()):
                try:
                    answer = f(dict(row, meta=dict(row["meta"])))
                except Exception as e:
                    answer = "RAISED %s: %s" % (type(e).__name__, e)
                if answer != said:
                    wrong.append((name, key, value, answer))
            # ... and aggregate.py reads the row alike, in the same words
            if A.named_budget(row) != (None, said) or A.default_conditions({"budget_tokens": 48000}, row) != said:
                wrong.append(("aggregate.py", key, value, A.named_budget(row)))
    check(not wrong, "a recorded budget of -1, 0, \"-1\" or -1.0 under meta.num_predict / n_predict / max_tokens is a damaged row, named "
          "'meta.<key> <value> is not a positive budget', in all five damaged() functions and in aggregate.named_budget; %d of the "
          "%d answers differ, first: %s" % (len(wrong), len(A.BUDGET_KEYS) * len(not_positive) * (len(funcs) + 1), wrong[:3]))
    # the two lines of the rule stand in the five sources character for character, right after the test for a whole number
    rule = ("        if not whole(meta.get(key)):\n"
            "            return \"meta.%s %r is not a whole number\" % (key, meta.get(key))\n"
            "        if meta.get(key) is not None and float(meta.get(key)) <= 0:\n"
            "            return \"meta.%s %r is not a positive budget\" % (key, meta.get(key))\n")
    for rel in ("coding/checker.py", "longctx_code/checker.py", "reasoning/checker.py", "text/checker.py", "agentic/harness.py"):
        src = _read_any(os.path.join(HERE, *rel.split("/"))).replace("\r\n", "\n")
        check(src.count(rule) == 1, "%s: damaged() does not hold the two lines of the rule, character for character, right after its "
              "test for a whole number (found %d time(s))" % (rel, src.count(rule)))
    # such a number is never a cap, and nothing falls back to the budget of the test: asked of each checker's
    # stop_kind through aggregate.py's adapter, for a generation that produced as many tokens as the test allows
    capped = []
    for name in A.SUITE_ORDER:
        s = suites[name]
        t = s.tests[0]
        for key in A.BUDGET_KEYS:
            for value in not_positive:
                for tokens in (900, t["budget_tokens"], t["budget_tokens"] + 5):
                    row = {"model": "m", "test_id": t["id"], "ok_http": True, "response": "x", "eval_count": tokens, "done_reason": "stop",
                           "meta": {key: value, "done_reason": "stop", "ended_by": "final_answer"}}
                    try:
                        kind = s.stop_kind(t, row)
                    except Exception as e:
                        kind = "RAISED %s: %s" % (type(e).__name__, e)
                    if kind is not None:
                        capped.append((name, key, value, tokens, kind))
    check(not capped, "a recorded budget that is not positive is never compared with the token count, and nothing falls back to "
          "the budget of the test: stop_kind must name no kind for such a row; it does in %d case(s), first: %s" % (len(capped), capped[:3]))
    # in a table: the cell that holds such a row is an error, the model is incomplete in the suite and unranked
    for name in A.SUITE_ORDER:
        s = suites[name]
        t = s.tests[0]
        key = "max_tokens" if name == "agentic" else "num_predict"
        rows = []
        for k in (1, 2, 3):
            meta = {"engine": "ollama", key: -1 if k == 2 else t["budget_tokens"], "num_ctx": t["num_ctx"], "tests_seed": s.header.get("seed"),
                    "done_reason": "stop"}
            if name == "agentic":
                meta.update({"instance": harness.instance_id(t), "max_tool_calls": t["max_tool_calls"], "tool_calls": 3,
                             "ended_by": "final_answer", "hidden": {"passed": False, "reason": "constructed"}, "final_files": {}})
            rows.append({"tier": "v2_" + name, "model": "no-limit", "test_id": t["id"], "sample": k, "ok_http": True, "response": "x",
                         "eval_count": 900, "total_s": 1.0, "done_reason": "stop", "sampling": "vendor_declared", "meta": meta})
        per = A.score_suite(s, rows)["no-limit"]
        said = "a row of the cell is damaged (meta.%s -1 is not a positive budget)" % key
        check(per["errors"].get(t["id"]) == said and t["id"] not in per["cells"] and not per["conditions"],
              "%s: a cell with a row recorded under budget -1 is an error in aggregate.py, in the checkers' words: %s"
              % (name, per["errors"] or sorted(per["cells"])))
        m = A.build_table([s], {name: rows})["models"][0]
        check(not m["ranked"] and m["I"] is None and said in " | ".join(m["why_unranked"]),
              "%s: the model with that cell is not ranked: %s" % (name, " | ".join(m["why_unranked"])[:240]))


# =============================================================================================
# Part 3 - the real checkers, public sets
# =============================================================================================
VERIFY_TYPES = {
    "coding": {"python", "sqlite", "stdio", "project"},
    "reasoning": {"integer", "fraction", "label"},
    "text": {"json", "line", "conflicts", "timeline", "exact_lines", "brief"},
    "longctx_code": {"exact_int", "python"},
    "agentic": {"agentic_hidden_tests"},
}
PUBLIC_SEED = 20261205
SEED_MIN_DIGITS = 15       # the shortest live seed a generator draws (part_files reads the number from their sources)
# The constant of each generator that names task families exempt from "no task of another seed repeats its public
# instance" (decision D1(b) of 2026-12-08). Every one is an empty tuple; part_files reads them from the sources.
EXEMPT_CONSTANTS = {"coding": ("SAME_PROMPT_EXCEPTIONS", "SAME_ANSWER_EXCEPTIONS"), "reasoning": ("SAME_PROMPT_AS_PUBLIC_ALLOWED",),
                    "text": ("SAME_PROMPT_AS_PUBLIC_ALLOWED",), "longctx_code": ("SAME_AS_PUBLIC_ALLOWED",),
                    "agentic": ("PROMPT_MAY_EQUAL_PUBLIC",)}
# ... and which of them lets a family keep the PROMPT of its public instance (coding's second constant is about the
# answer only). A family named there is a documented exception: the comparison of the ten tests files leaves it out,
# as the suite's own selftest does (the pass of 2026-12-09; the README must name it - checked below).
PROMPT_EXEMPT_CONSTANT = {"coding": "SAME_PROMPT_EXCEPTIONS", "reasoning": "SAME_PROMPT_AS_PUBLIC_ALLOWED",
                          "text": "SAME_PROMPT_AS_PUBLIC_ALLOWED", "longctx_code": "SAME_AS_PUBLIC_ALLOWED",
                          "agentic": "PROMPT_MAY_EQUAL_PUBLIC"}


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _code_names(source, word):
    """True when `word` stands in the CODE of a Python source - a name, an attribute, a keyword or a text the
    program uses - and not merely in a docstring or a comment. A source that does not parse counts as naming it."""
    import ast
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return True
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if (isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and body
                and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant)
                and isinstance(body[0].value.value, str)):
            node.body = body[1:] or [ast.Pass()]
    return word.lower() in ast.dump(tree).lower()


def _read_any(path):
    """A text file of another area (a script, a document): with or without a byte-order mark."""
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        return f.read()


def gate_chances(n, shares, model_confidence=None):
    """{"too tight" | "within" | "undecided": chance}: how often pilot_check.py gives each verdict of its
    budget rule to a pilot in which model i has n honest answers, each of them longer than 70% of the budget
    with the chance shares[i]. Every combination of the models' counts is enumerated with its binomial
    chance; the verdict is the gate's (check_suite): "too tight" when the answers of ONE model show a share
    above 5% or all answers pooled do, else "within" when the pooled answers show at most 5%, else
    "undecided". model_confidence: another confidence for the tests on one model alone (default: the gate's)."""
    alone = [P.shown_above(x, n) if model_confidence is None else P.shown_above(x, n, confidence=model_confidence) for x in range(n + 1)]
    pooled = [P.judge_share(x, len(shares) * n) for x in range(len(shares) * n + 1)]
    dists = [[math.comb(n, x) * q ** x * (1 - q) ** (n - x) for x in range(n + 1)] for q in shares]
    out = {"too tight": 0.0, "within": 0.0, "undecided": 0.0}

    def walk(i, total, chance, tight):
        if i == len(dists):
            out["too tight" if tight or pooled[total] == "above" else "within" if pooled[total] == "within" else "undecided"] += chance
            return
        for x, p in enumerate(dists[i]):
            if p > 0.0:
                walk(i + 1, total + x, chance * p, tight or alone[x])
    walk(0, 0, 1.0, False)
    return out


def _seed_needle(seed_text):
    """What is searched in the files of bench/v2 for the live seed: the number as a WHOLE number - with no
    digit before or after it -, not as a run of digits inside a longer number."""
    return re.compile(rb"(?<![0-9])" + re.escape(seed_text.encode("ascii")) + rb"(?![0-9])")


def _range_pct(values):
    """"15% to 26%" for the smallest and the largest of some chances, in whole per cent."""
    return "%d%% to %d%%" % (round(100 * min(values)), round(100 * max(values)))


def top_level_constant(source, name):
    """The value a module assigns to `name` at its top level when that is a literal; "?" when it is no literal;
    None when the module does not assign the name. Read from the source: the five gen.py share their module name."""
    import ast
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            try:
                return ast.literal_eval(node.value)
            except ValueError:
                return "?"
    return None


def fingerprint(tests):
    """12 hex digits over the tests of a tests file - written out here, not imported from a gen.py:
    the formula the five generators share (instance_id / set_fingerprint)."""
    import hashlib
    blob = json.dumps(tests, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("ascii")).hexdigest()[:12]


def part_files():
    section("what the files say: kinds of checks, instance sets, seeds")
    live_seed, seeds, prompts = None, {}, {}
    seed_file = os.path.join(HERE, "seed_live.txt")
    # How long a seed is: the three generators that draw one write 10 ** e + a random number below 9 * 10 ** e,
    # a number of e + 1 digits (read from their sources: 15 digits in reasoning and text, 18 in agentic).
    drawn = []
    for name in A.SUITE_ORDER:
        gen = os.path.join(HERE, name, "gen.py")
        if os.path.isfile(gen):
            drawn += [int(e) + 1 for e, e2 in re.findall(r"10 \*\* (\d+) \+ secrets\.randbelow\(9 \* 10 \*\* (\d+)\)", _read(gen)) if e == e2]
    # the search itself, on a made-up number (not the seed): found where it stands as a number, not inside a longer one
    made_up = _seed_needle("314159265358979")
    check(made_up.search(b'{"seed": 314159265358979, "x": 1}') is not None and made_up.search(b"seed 314159265358979\n") is not None
          and made_up.search(b'"id": 93141592653589791') is None and made_up.search(b"3141592653589793") is None
          and made_up.search(b"1.314159265358979") is not None,
          "the search for the seed in the other files finds a whole number and no run of digits inside a longer number")
    if drawn:
        check(min(drawn) >= SEED_MIN_DIGITS, "a generator draws a live seed of fewer than %d digits (the generators draw: %s)"
              % (SEED_MIN_DIGITS, sorted(drawn)))
    else:
        note("no gen.py draws a seed in the form this selftest reads (10 ** e + secrets.randbelow(9 * 10 ** e)): the length of a "
             "drawn seed was not compared with the %d digits asked of seed_live.txt" % SEED_MIN_DIGITS)
    if check(os.path.isfile(seed_file), "bench/v2/seed_live.txt is not there"):
        text = _read(seed_file).strip().lstrip("﻿")
        if check(re.fullmatch(r"\d+", text) is not None, "bench/v2/seed_live.txt does not hold one integer"):
            # A seed shorter than the generators draw is easy to guess, and cannot be told from an ordinary number
            # in the other files: that is said here, about the seed, instead of naming files that hold "31337"
            # (repair of 2026-12-08). The number of digits is not secret: every drawn seed has 15 or 18.
            if check(len(text) >= SEED_MIN_DIGITS, "bench/v2/seed_live.txt holds a number of fewer than %d digits. The generators draw 15 "
                     "or 18; a shorter seed is easy to guess, and the search for it in the other files was not made" % SEED_MIN_DIGITS):
                live_seed = text
    for name in A.SUITE_ORDER:
        for fn, kind in (("tests.json", "live"), ("tests_public.json", "public")):
            path = os.path.join(HERE, name, fn)
            if not check(os.path.isfile(path), "%s/%s is not there" % (name, fn)):
                continue
            text = _read(path)
            doc = json.loads(text)
            types = set(t.get("verify_type") for t in doc["tests"])
            check(types <= VERIFY_TYPES[name], "%s/%s has verify types %s; bench/v2/README.md describes %s"
                  % (name, fn, sorted(types - VERIFY_TYPES[name]), sorted(VERIFY_TYPES[name])))
            check("structural" not in types, "%s/%s holds a structural test (one that is not executed)" % (name, fn))
            check(doc.get("set") == kind, "%s/%s says set %r, expected %r" % (name, fn, doc.get("set"), kind))
            check(doc.get("benchmark") == "v2.0", "%s/%s does not name its benchmark: %r" % (name, fn, doc.get("benchmark")))
            # the fingerprint of the set's content, the same formula in all five gen.py: both sets carry
            # it as "instance_set", and the seed entry of a live set is the word "live" with it
            ident = fingerprint(doc["tests"])
            check(doc.get("instance_set") == ident, "%s/%s: instance_set %r is not the fingerprint of its tests (%s)"
                  % (name, fn, doc.get("instance_set"), ident))
            if kind == "public":
                check(doc.get("seed") == PUBLIC_SEED, "%s/%s: seed %r, the public demonstration seed is %d" % (name, fn, doc.get("seed"), PUBLIC_SEED))
            else:
                check(doc.get("seed") == "live-" + ident and re.fullmatch(r"live-[0-9a-f]{12}", str(doc.get("seed"))) is not None,
                      "%s/%s: its seed entry is %r, not the word live with the fingerprint of its content (live-%s)"
                      % (name, fn, doc.get("seed"), ident))
                seeds[name] = doc.get("seed")
            prompts.setdefault(name, {})[kind] = [(t["id"], t["prompt"]) for t in doc["tests"]]
            check(all(t.get("budget_tokens") and t.get("num_ctx") for t in doc["tests"]), "%s/%s: a test without budget_tokens / num_ctx" % (name, fn))
        gen = os.path.join(HERE, name, "gen.py")
        if check(os.path.isfile(gen), "%s/gen.py is not there" % name):
            src = _read(gen)
            check("seed_live.txt" in src and str(PUBLIC_SEED) in src and "--live" in src and "--public" in src,
                  "%s/gen.py does not read ../seed_live.txt for --live and seed %d for --public" % (name, PUBLIC_SEED))
    check(len(seeds) == 5 and len(set(seeds.values())) == 5, "the five live sets carry five different seed entries: %s" % sorted(seeds))
    # which tasks have, word for word, the same prompt in the live and in the public set (README.md, "Seeds"): by id,
    # whatever the order of the two files
    same, ids_differ = {}, []
    for name, both in prompts.items():
        public = dict(both.get("public", ()))
        same[name] = [tid.split("_")[0] for tid, prompt in both.get("live", ()) if public.get(tid) == prompt]
        if sorted(public) != sorted(tid for tid, _ in both.get("live", ())):
            ids_differ.append(name)
    check(not ids_differ, "the live set and the public set of a suite hold the same task ids; not so in: %s" % ids_differ)
    if live_seed:
        # the live seed is in seed_live.txt and in no other file of bench/v2: no tests file, no reference
        # folder, no generator, no document. Searched as a WHOLE NUMBER - not as a run of digits inside a
        # longer number, which a file may hold by chance.
        holders, needle = [], _seed_needle(live_seed)
        for root, dirs, files in os.walk(HERE):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for fn in files:
                path = os.path.join(root, fn)
                if os.path.abspath(path) == os.path.abspath(seed_file):
                    continue
                try:
                    with open(path, "rb") as f:
                        if needle.search(f.read()) is not None:
                            holders.append(os.path.relpath(path, HERE))
                except OSError:
                    pass
        check(not holders, "the number of bench/v2/seed_live.txt is also in: %s" % holders[:5])
    # The figures of README.md's table of suites are those of the PUBLIC set: one seed, the same on every day. The
    # tasks, the budgets and the kinds of checks are the same for every seed - a set holds every task family -, and
    # that is checked on the live files as well. The contexts are computed from the prompts in two suites (coding: one
    # context that holds the longest prompt of the set; text: the smallest of three per task), so a season with longer
    # prompts can have another one: a difference there is a NOTE about the season, not a failure. (Until 2026-12-08
    # the table was compared with tests.json - a statement of the document that could be true of one season only.)
    def sizes_of(path):
        tests = [t for t in json.loads(_read(path))["tests"] if not t.get("annulled")]
        types = {}
        for t in tests:
            types[t["verify_type"]] = types.get(t["verify_type"], 0) + 1
        per_ctx = {}
        for t in tests:
            per_ctx[t["num_ctx"]] = per_ctx.get(t["num_ctx"], 0) + 1
        return (len(tests), sorted(set(t["budget_tokens"] for t in tests)), types, sorted(per_ctx)), per_ctx
    sizes, ctx_counts = {}, {}
    for name in A.SUITE_ORDER:
        public, live = os.path.join(HERE, name, "tests_public.json"), os.path.join(HERE, name, "tests.json")
        if os.path.isfile(public):
            sizes[name], ctx_counts[name] = sizes_of(public)
            if os.path.isfile(live):
                (n, budgets, types, contexts), _ = sizes_of(live)
                check((n, budgets, types) == sizes[name][:3],
                      "%s: the live set does not hold the tasks, budgets and kinds of checks of the public set (live: %d tasks, budgets %s, %s; "
                      "public: %d tasks, budgets %s, %s)" % ((name, n, budgets, sorted(types.items())) + (sizes[name][0], sizes[name][1], sorted(sizes[name][2].items()))))
                if contexts != sizes[name][3]:
                    note("%s: the contexts of the live set (%s) are not those of the public set (%s), which the table of README.md gives: "
                         "the prompts of this season have another length" % (name, contexts, sizes[name][3]))
    readme = os.path.join(HERE, "README.md")
    if check(os.path.isfile(readme), "bench/v2/README.md is not there"):
        text = _read(readme)
        for name, (n, budgets, types, contexts) in sizes.items():
            m = re.search(r"^\| `%s` \| (\d+) \| ([\d ,]+) \|(.*)$" % re.escape(name), text, re.M)
            if check(m is not None, "bench/v2/README.md has no row for the suite %s" % name):
                check(int(m.group(1)) == n, "README.md says %s has %s tasks, tests_public.json has %d" % (name, m.group(1), n))
                said = sorted(int(x.replace(" ", "")) for x in m.group(2).split(","))
                check(said == budgets, "README.md says the budget of %s is %s, tests_public.json has %s" % (name, said, budgets))
                for vt, count in sorted(types.items()):
                    check("`%s` %d" % (vt, count) in m.group(3), "README.md, suite %s: tests_public.json has %d tasks of type %s" % (name, count, vt))
                for ctx in contexts:
                    check("{:,}".format(ctx).replace(",", " ") in m.group(3), "README.md, suite %s: tests_public.json has a context of %d" % (name, ctx))
        total = sum(v[0] for v in sizes.values())
        check(total == 92 or "92" not in text, "README.md / RUN_PLAN.md speak of 92 tasks; the tests files hold %d" % total)
        # the three contexts of the text suite, with the number of tasks at each, as the table and RUN_PLAN.md give them
        tc = ctx_counts.get("text", {})
        check(" | 24 576 (%d tasks), 53 248 (%d), 81 920 (%d) | " % (tc.get(24576, 0), tc.get(53248, 0), tc.get(81920, 0)) in text
              and sorted(tc) == [24576, 53248, 81920] and "The figures below are those of the public set" in " ".join(text.split()),
              "README.md, the table of suites: the text suite's tasks per context are those of the public set (%s), and the document "
              "says that its figures are the public set's" % sorted(tc.items()))
        # README.md, "Seeds": what the suites' OWN command lines do with rows of another instance set
        src = dict((name, _read_any(os.path.join(HERE, name, "checker.py"))) for name in A.SUITE_ORDER
                   if os.path.isfile(os.path.join(HERE, name, "checker.py")))
        if check(len(src) == 5 and "compares this paragraph with" in text, "README.md no longer carries the paragraph about the suites' own command lines"):
            for name in ("coding", "longctx_code", "reasoning", "text"):
                check("def rows_of_another_set" in src[name] and 'have is not None and str(have) != want' in src[name]
                      and "NOT SCORED" in src[name] and "row(s) of set %r" in src[name],
                      "README.md says the %s checker refuses a results file that holds rows stamped with another set, says "
                      "how many, and grades rows without a stamp; its source no longer reads that way" % name)
            check("class NoVerdictCell" in src["agentic"] and "another instance of the task" in src["agentic"]
                  and 'meta.get("tests_seed")' in src["agentic"] and "are REFUSED" in src["agentic"],
                  "README.md says the agentic checker gives a row of another set no verdict and says how many it refused; "
                  "its source no longer reads that way")
            check("refuse such rows" in text and "do not look at the stamp" not in text,
                  "README.md still says that some checker does not look at the stamp of a row")
        flat = " ".join(text.split())                     # the document without its line breaks, for sentences
        # README.md: a damaged row is not graded in any of the five suites, by one function
        check("A damaged row is not graded - in all five suites" in flat
              and all("def damaged(row)" in src.get(name, "") for name in ("coding", "longctx_code", "reasoning", "text"))
              and "damaged = harness.damaged" in src.get("agentic", "")
              and "def damaged(row)" in _read_any(os.path.join(HERE, "agentic", "harness.py")),
              "README.md says every checker has damaged(row); one of the five does not")
        # README.md, "Seeds": what the seed protects. Until 2026-12-08 three checks stood here that held the live sets
        # against COUNTS - nine coding prompts and one agentic opening message "the same text in both sets" - which had
        # been read off one pair of sets; the next live seed made two of them fail (fourth external review, 3.1). What
        # is checked now holds for EVERY live seed, by construction of the five generators (decision D1(b)):
        #   - no task of a live set has, word for word, the prompt it has in the public set - the ten tests files;
        #   - the constants that would exempt a task family from that are empty in the five gen.py - read from the
        #     sources -, and a family one of them names is named in the paragraph of README.md as well;
        #   - every generator refuses a live seed file that holds the public seed - the words of its refusal;
        #   - the paragraph says so. Nothing in it or here is counted off one season: the numbers it quotes are those
        #     the READMEs of the suites give for 24 FIXED seeds, and they are compared with those READMEs.
        gens = dict((name, _read(os.path.join(HERE, name, "gen.py"))) for name in A.SUITE_ORDER if os.path.isfile(os.path.join(HERE, name, "gen.py")))
        if check(len(same) == 5, "the prompts of the two sets could not be compared: %s" % sorted(same)):
            for name in A.SUITE_ORDER:
                listed = top_level_constant(gens.get(name, ""), PROMPT_EXEMPT_CONSTANT[name])
                listed = set(str(x).split("_")[0] for x in listed) if isinstance(listed, (tuple, list)) else set()
                repeated = [tid for tid in same[name] if tid not in listed]
                check(repeated == [], "%s: %d task(s) of the live set have, word for word, the prompt they have in the public set (%s). "
                      "The generator guarantees that none does, whatever the live seed is (README.md, \"Seeds\")%s"
                      % (name, len(repeated), ", ".join(repeated),
                         " - apart from the families its constant %s names: %s" % (PROMPT_EXEMPT_CONSTANT[name], ", ".join(sorted(listed)))
                         if listed else ""))
        if check(len(gens) == 5, "a gen.py is missing: %s" % sorted(set(A.SUITE_ORDER) - set(gens))):
            i, j = text.find("**What the seed protects, stated plainly.**"), text.find("How the files keep to this")
            para = " ".join(text[i:j].split()) if 0 <= i < j else ""
            check(bool(para), "README.md no longer has the paragraph \"What the seed protects, stated plainly\" in front of \"How the files keep to this\"")
            exempt, unread = [], []
            for name in A.SUITE_ORDER:
                for constant in EXEMPT_CONSTANTS[name]:
                    value = top_level_constant(gens[name], constant)
                    if isinstance(value, (tuple, list)):
                        exempt += [(name, constant, str(x)) for x in value]
                    else:
                        unread.append("%s/gen.py: %s = %r" % (name, constant, value))
                    check("`%s`" % constant in para, "README.md, \"What the seed protects\", does not name the constant %s of %s/gen.py" % (constant, name))
            check(not unread, "the constant that names the exempt task families of a generator is not a tuple its source assigns: %s" % unread)
            check(("those constants are empty in all five generators" in para and "no task family is exempt" in para) == (not exempt)
                  and all(("`%s`" % x.split("_")[0]) in para or ("`%s`" % x) in para for _, _, x in exempt),
                  "README.md, \"What the seed protects\": it says that no task family is exempt exactly while the exceptions constants of "
                  "the five generators are empty, and names every family one of them holds; the generators have: %s"
                  % (["%s/gen.%s: %s" % e for e in exempt] or "all empty"))
            refuses = dict((name, any(w in gens[name] for w in ("is the public seed", "holds the public seed", "holds the seed of the public set")))
                           for name in A.SUITE_ORDER)
            check(all(refuses.values()) and "Each also refuses a live seed file that holds the public seed" in para,
                  "README.md says each generator refuses a live seed file that holds the public seed; no such refusal in the source of: %s"
                  % sorted(n for n, ok in refuses.items() if not ok))
            functions = {"coding": ("`coding/gen.py`, `draw_task`", "def draw_task("), "longctx_code": ("`longctx_code/gen.py`, `draw_task`", "def draw_task("),
                         "agentic": ("`agentic/gen.py`, `instantiate`", "def instantiate("), "reasoning": ("(`gen.build`)", "def build("),
                         "text": ("(`gen.build`)", "def build(")}
            check(all(said in para and code in gens[name] for name, (said, code) in functions.items()),
                  "README.md, \"What the seed protects\", names the function of each generator that draws a task again; not found: %s"
                  % sorted(name for name, (said, code) in functions.items() if said not in para or code not in gens[name]))
            for said in ("no task of a generated set has, word for word, the prompt it has in the public set",
                         "stops with an error that names the task when no draw differs",
                         "These are measurements on named seeds", "They are not statements about the present live seed, and no sentence of this file is one",
                         "The task FAMILIES are public", "A set is kept apart from the PUBLIC set and from nothing else"):
                check(said in para, "README.md, \"What the seed protects\", no longer says: %r" % said)
            for gone in ("Nine of the 30 coding prompts do not depend on the seed", "21 of the 30", "the opening message of one task (`ag02`) reads the same in both sets",
                         "every prompt differs between the two sets", "checks these counts against the ten tests files"):
                check(gone not in flat, "README.md again carries a statement that was read off one pair of sets: %r" % gone)
            # the numbers the paragraph quotes for the 24 fixed seeds 910000 + 7919*k are those of the suites' own READMEs
            # (each suite's engineer measured them and its selftest repeats part of it; they do not depend on the live seed)
            suite_readme = dict((name, _read(os.path.join(HERE, name, "README.md"))) for name in A.SUITE_ORDER
                                if os.path.isfile(os.path.join(HERE, name, "README.md")))
            if check(len(suite_readme) == 5, "a README.md of a suite is missing: %s" % sorted(set(A.SUITE_ORDER) - set(suite_readme))):
                cod = [(int(a), int(c)) for a, _, c in re.findall(r"\| c\d\d_\w+ \| (\d+) \| (\d+) \| (\d+) of 24 (?=\|)", suite_readme["coding"])]
                rea = [(int(a), int(c)) for a, _, c in re.findall(r"(?m)^\| r\d\d \| [^|]+ \| (\d+) \| (\d+) \| (\d+) \|$", suite_readme["reasoning"])]
                txt = [(int(a), int(c)) for a, _, c in re.findall(r"(?m)^\| [a-z]\d\d_\w+ \| (\d+) \| (\d+) \| (\d+) \|$", suite_readme["text"])]
                lcx = [(int(a), int(c)) for a, c in re.findall(r"(?m)^\| `lc\d_\w+` \| (\d+) \| (\d+)\b", suite_readme["longctx_code"])]
                agn = [(int(a), int(c), int(d)) for a, c, d in
                       re.findall(r"(?m)^\| `ag\d\d` \| (\d+) \| \d+ \| \d+ \| \d+ \| \d+ \| (\d+) \| (\d+) \|$", suite_readme["agentic"])]
                rflat, aflat_ = " ".join(suite_readme["reasoning"].split()), " ".join(suite_readme["agentic"].split())
                counts = (len(cod), len(rea), len(txt), len(lcx), len(agn))
                if check(counts == (30, 28, 22, 6, 6), "the tables of the 24 fixed seeds in the READMEs of the suites could not be read "
                         "(rows found: coding %d, reasoning %d, text %d, long-context code %d, agentic %d)" % counts):
                    check(all(a == 24 for a, _ in rea + txt + lcx) and "24 for every task of reasoning, text and long-context code" in para
                          and ("at least %d for every coding task, and 24 for %d of the 30" % (min(a for a, _ in cod), sum(a == 24 for a, _ in cod))) in para
                          and ("%d to %d opening messages for the six agentic tasks" % (min(a for a, _, _ in agn), max(a for a, _, _ in agn))) in para,
                          "README.md, the width: the numbers of different prompt texts per task among the 24 fixed seeds are not those of "
                          "the suites' READMEs (coding: at least %d, 24 for %d of 30; agentic %d to %d; reasoning, text, long-context code "
                          "all 24: %s)" % (min(a for a, _ in cod), sum(a == 24 for a, _ in cod), min(a for a, _, _ in agn),
                                           max(a for a, _, _ in agn), all(a == 24 for a, _ in rea + txt + lcx)))
                    in_reasoning = sum(c for _, c in rea)
                    check(not any(c for _, c in cod + txt + lcx) and not any(c or d for _, c, d in agn)
                          and "none, for every task of coding, text, long-context code and agentic" in para
                          and ("In reasoning it passes on %d of the %d task-seeds, 16 of them on the four tasks whose answer is one of a few labels"
                               % (in_reasoning, 24 * len(rea))) in para
                          and ("%d of %d task-seeds" % (in_reasoning, 24 * len(rea))) in rflat and "16 of 96 on the four label tasks" in rflat,
                          "README.md, the width: in how many of the 24 fixed seeds the reference answer of the public instance passes is "
                          "not what the suites' READMEs give (reasoning: %d of %d task-seeds; elsewhere none: %s)"
                          % (in_reasoning, 24 * len(rea), not any(c for _, c in cod + txt + lcx) and not any(c or d for _, c, d in agn)))
                    check("44 of the 276 pairs" in para and "44 of the 276 pairs share the answer of at least one of the six tasks" in aflat_
                          and "in coding from eight" in para and "8 in c02 and c23" in " ".join(suite_readme["coding"].split()),
                          "README.md, what the seed does not protect: 44 of the 276 pairs of seeds (agentic/README.md) and the eight sets "
                          "of rules of the narrowest coding families (coding/README.md) are no longer what those files say")
                for where, heading in (("coding", "## Seeds: a public set and a live set"), ("reasoning", "## What the live seed protects"),
                                       ("text", "## What the live seed protects"), ("longctx_code", "### What the live seed protects"),
                                       ("agentic", "## Seeds: the public set and the live set")):
                    check(heading in suite_readme[where] and ("\"%s\"" % heading.lstrip("# ")) in para,
                          "README.md points to the section \"%s\" of %s/README.md for its table; the section or the pointer is gone"
                          % (heading.lstrip("# "), where))
        # README.md: what a whole number is - one reading, one bound, in the five checkers and in aggregate.py. The rule
        # is said as part_damaged_battery finds it on its battery of rows (same answer from the five, no exception), and
        # as the sources have it: the constant, the test for an integer and for a float, the pattern for text.
        whole_lines = ("            return abs(v) < COUNT_LIMIT\n",
                       "            return v == v and abs(v) < COUNT_LIMIT and v == int(v)\n",
                       "        return isinstance(v, str) and re.fullmatch(r\"\\s*[-+]?\\d{1,12}\\s*\", v, re.ASCII) is not None\n")
        for rel in ("coding/checker.py", "longctx_code/checker.py", "reasoning/checker.py", "text/checker.py", "agentic/harness.py"):
            source = _read_any(os.path.join(HERE, *rel.split("/"))).replace("\r\n", "\n")
            check(source.count("\nCOUNT_LIMIT = 10 ** 12\n") == 1 and all(source.count(line) == 1 for line in whole_lines),
                  "%s: damaged() does not read a whole number by the three lines the five checkers share (an integer and a float "
                  "below COUNT_LIMIT = 10 ** 12, text of at most 12 of the digits 0-9); found %s"
                  % (rel, [source.count("\nCOUNT_LIMIT = 10 ** 12\n")] + [source.count(line) for line in whole_lines]))
        for said in ("**What a whole number is - one reading in the five checkers and in `aggregate.py`.**",
                     "text that holds the digits 0-9 with an optional sign and blanks around them",
                     "only below 10^12 in magnitude (`COUNT_LIMIT` in the five checkers and in `aggregate.py`)",
                     "is no count of tokens and is named \"not a whole number\", as the token count and under each of the three budget keys",
                     "`damaged(row)` gives an answer for every value a JSON document can hold and raises on none",
                     "fails if two answers differ or one of them raises"):
            check(said in flat, "README.md no longer says what a whole number is for the five checkers and aggregate.py: %r" % said)
        for gone in ("One case is not yet read alike by the five", "Which bound becomes the rule of all five is an open decision",
                     "have no such bound"):
            check(gone not in flat, "README.md still says that the five checkers do not read a number of 10^12 or more alike: %r" % gone)
        # README.md, "Seeds": what may leave the workstation
        for said in ("to the GPU machine", "never leave the workstation", "`seed_live.txt`; `ref/` of every suite; coding's `wrong/` and `accept/`",
                     "not published until the season is rotated"):
            check(said in flat, "README.md no longer says what may leave the workstation (%r)" % said)
        # ... with the harness in the open part (it holds nothing of the live set): what goes to the GPU machine
        # "and nowhere else" is the live tests.json. (Until the repair of 2026-12-07 the harness stood in that row.)
        check("the agentic harness (`agentic/harness.py`), the public seed" in flat
              and "| the live `tests.json` of each suite | to the GPU machine, because the runs need them" in flat
              and "and the agentic harness (`agentic/harness.py`) | to the GPU machine" not in flat,
              "README.md, \"Seeds\": the agentic harness belongs to the open part; only the live tests.json goes to the GPU "
              "machine and nowhere else")
        # README.md, "Seeds": the one disclosure of the seed's value (2026-12-06) stands next to the rule. A README
        # that only says "never leave the workstation" says more than is true. (The paragraph is history: a later
        # rotation of the season leaves it, and this check, as they are.)
        check("One disclosure, on record" in flat and "printed the content of `seed_live.txt` once" in flat
              and "request to the model API" in flat and "the season was rotated on 2026-12-07, before any v2.0 row existed" in flat
              and "the present seed has been printed nowhere" in flat and "Nothing has been rotated" not in flat,
              "README.md, \"Seeds\", does not record that the value of the first live seed was printed into an agent session on "
              "2026-12-06 and that the season was rotated for it on 2026-12-07, before any row existed")
        # ... and the record that was false (fourth external review, 3.1, second root cause): README.md and RUN_PLAN.md
        # said that the six selftests had been run again after that rotation; two of them failed. The sentence is gone
        # from both, the documents say that it was false, and what they record of a run names its day (below).
        plan_flat_ = " ".join(_read(os.path.join(HERE, "RUN_PLAN.md")).split()) if os.path.isfile(os.path.join(HERE, "RUN_PLAN.md")) else ""
        check("and the six selftests were run again" not in flat and "the six selftests were run again" not in plan_flat_
              and "six selftests run again)" not in plan_flat_
              and "**What that rotation showed, and a record that was false.**" in text and "two of the six failed" in flat
              and "was written before the runs had ended and was false - two of the six failed" in plan_flat_,
              "README.md and RUN_PLAN.md no longer say that the six selftests were run again after the rotation of 2026-12-07; both "
              "say that the record was false (two of the six failed)")
        check("each has to end with exit code 0 WITHOUT any file being edited" in flat and "What a rotation does not do" in flat,
              "README.md, rotating the season: every selftest has to pass after a rotation with no file edited, and the paragraph "
              "says what a rotation does not do")
        # The record of the selftest runs (decision D9 of 2026-12-08: a sentence that says a selftest was run names the
        # day and is written after the run). README.md, "Seeds", and RUN_PLAN.md, section 6, conditions 3 and 9, are in
        # ONE of two states: no run is on record - the README points to condition 9, both conditions say OPEN -, or all
        # three places name one day, with the words "on the files as they are" and "exit code 0". A selftest cannot
        # know whether a run was made; it can see that the three places agree. (This check ran green in both states.)
        rec = re.search(r"On (\d{4}-\d\d-\d\d), after that work, the six selftests of this folder \(`reasoning`, `text`, `longctx_code`, "
                        r"`coding`, `agentic` and `selftest_aggregate_v2\.py`\) and `bench\\selftest_aggregate\.py` were run on the files as "
                        r"they are, and each ended with exit code 0", flat)
        no_record = "until that line names a date, no such run is on record" in flat
        c9 = re.search(r"\| 9 \| The selftests of the five suites and `selftest_aggregate_v2\.py` pass on the workstation \| "
                       r"(OPEN|true) on (\d{4}-\d\d-\d\d)[^|]*\|", plan_flat_)
        c3 = re.search(r"\(auditor, error 2\) \| (OPEN|true on the workstation) on (\d{4}-\d\d-\d\d)", plan_flat_)
        if rec is None:
            agree = (no_record and c9 is not None and c3 is not None and c9.group(1) == "OPEN" and c3.group(1) == "OPEN")
        else:
            agree = (not no_record and c9 is not None and c3 is not None and c9.group(1) == "true" and c3.group(1) != "OPEN"
                     and rec.group(1) == c9.group(2) == c3.group(2)
                     and "on the files as they are" in c9.group(0) and "each ended with exit code 0" in c9.group(0))
        check(agree, "README.md (\"Seeds\") and RUN_PLAN.md (section 6, conditions 3 and 9) do not say the same about the run of the "
              "selftests: either no run is on record in any of the three places, or all three name one day (README: %s; "
              "condition 9: %s; condition 3: %s)"
              % (rec.group(1) if rec else ("no run on record" if no_record else "neither sentence"),
                 " on ".join(c9.groups()) if c9 else "not found", " on ".join(c3.groups()) if c3 else "not found"))
        # README.md, rule 0a: two sampler settings of one model are refused where their arm is SCORED - not
        # "whatever the switches" (--arm naming another arm leaves the rows out; part_cli runs both)
        check("is refused whenever that arm is scored" in flat and "refused whatever the switches" not in flat
              and "those two words exactly" in flat and "is a setting of its own" in flat,
              "README.md, rule 0a, does not say when a file with two sampler settings of one model is refused (whenever that "
              "arm is scored) or which words are the arm's old name (two, exactly)")
        # README.md: the league rule, the registry this program does not read
        asrc = _read(os.path.join(HERE, "aggregate.py"))
        code = asrc.split('"""', 2)[2]
        aflat = " ".join(asrc.split())
        # the league rule of 2026-12-08, as changed on 2026-12-11 (external audit, 1.1): both conditions, Holm's
        # adjustment, the co-leaders and the reach down, in README.md and at the head of aggregate.py, with the numbers
        # the code has (what the rule DOES is checked in part_table, part_signflip and part_audit_1211_league)
        check("A model is separated from the leaders only when BOTH hold: the interval excludes 0 against every leader, and the "
              "adjusted p-value is below 0.05" in flat
              and "adjusted by Holm" in flat and "the league reaches down" in flat and "all of them when two or more have the same" in flat
              and "Never on the interval alone" in flat and "A p-value that is missing separates nobody" in flat
              and "League 1 is every model whose interval includes 0" not in flat and "deciding nothing" not in flat
              and "League 1 is the leader and every model not separated from it" not in flat
              and "A MODEL IS SEPARATED FROM THE LEADERS ONLY WHEN BOTH HOLD" in aflat and "ADJUSTED BY HOLM" in aflat
              and "REACHES DOWN" in aflat and "interval excludes 0 - that alone" not in aflat
              and A.P_BELOW == 0.05 and A.LEVEL == 0.95,
              "README.md and the head of aggregate.py do not state the league rule as the code has it (the interval excludes 0 AND "
              "the p-value adjusted by Holm < 0.05; co-leaders; the league reaches down by I)")
        check("up to 30 tasks that differ" in flat and A.SIGNFLIP_EXACT_MAX == 30 and "20 000 seeded sign patterns" in flat
              and A.SIGNFLIP_DRAWS == 20000 and "10 000 replicates" in flat and A.BOOT_REPLICATES == 10000 and "marks it \"Monte-Carlo\"" in flat,
              "README.md, rules 4 and 5: the numbers of the resampling are not those of aggregate.py")
        check("does not read `bench/models_meta.json`" in flat and "models_meta" not in code and "--unranked MODEL=REASON" in flat,
              "README.md says aggregate.py does not read bench/models_meta.json; its code names that file")
        # the weights of the headline index: the numbers and the date of README.md are those of aggregate.py
        said = re.search(r"weights coding ([\d.]+), reasoning ([\d.]+), text ([\d.]+), long-context code ([\d.]+), agentic ([\d.]+) "
                         r"\(`DEFAULT_WEIGHTS`\)\. They were fixed on (\d{4}-\d\d-\d\d), before any row of Benchmark v2\.0 existed", flat)
        check(said is not None and [float(x) for x in said.groups()[:5]] == [A.DEFAULT_WEIGHTS[s] for s in A.SUITE_ORDER]
              and said.group(6) == A.WEIGHTS_FIXED and "The weights are a choice, not a finding" in flat
              and "as information; it decides nothing" in flat and "The weights are a CHOICE, not a finding" in aflat
              and ("FIXED ON %s" % A.WEIGHTS_FIXED) in aflat and "one fifth per suite (`DEFAULT_WEIGHTS`" not in flat,
              "README.md, rule 3, does not give the headline weights of aggregate.py (%s, fixed on %s), or no longer says that they "
              "are a choice and that the index at equal weights decides nothing" % (A.DEFAULT_WEIGHTS, A.WEIGHTS_FIXED))
        # the budget rule of the gate: the numbers of README.md are those of pilot_check.py
        check("at most 5% of the honest answers are longer than 70% of the budget" in flat and "at 90% confidence on each side" in flat
              and "45 honest answers when none is long, 77 with one, 105 with two" in flat and "**Undecided - too few answers**" in flat
              and (P.TAIL_SHARE, P.BUDGET_SHARE, P.GATE_CONFIDENCE) == (0.05, 0.70, 0.90) and [P.answers_needed(x) for x in (0, 1, 2)] == [45, 77, 105]
              and "(`meta.calls`)" in flat,
              "README.md, the gate: the budget rule (5%, 70%, 90%, 45 / 77 / 105 answers, undecided) is not the one of pilot_check.py")
        # a recorded budget that is not positive: the paragraph, and rule 7 no longer says the checkers differ
        check("is not a POSITIVE whole number" in flat and "`-1`, `0`, `\"-1\"`, `-1.0`" in flat
              and "is never compared with the token count as a cap, and nothing falls back to the budget of the test for it" in flat
              and "do not read such a row alike" not in flat and "ONLY A POSITIVE WHOLE NUMBER IS A BUDGET" in aflat
              and "the five checkers do not read the row alike" not in aflat,
              "README.md and the head of aggregate.py do not state the one rule for a recorded budget that is not positive")
    # what README.md and RUN_PLAN.md say about the runner and the agentic harness
    plan = os.path.join(HERE, "RUN_PLAN.md")
    docs = (_read(readme) if os.path.isfile(readme) else "") + (_read(plan) if os.path.isfile(plan) else "")
    runner = os.path.join(BENCH, "bench_v2.ps1")
    if os.path.isfile(runner):
        rs = _read_any(runner)
        check("-Isolation docker" in docs and "ISOLATION_REQUIRED" in docs and "ISOLATION_REQUIRED" in rs and "$Isolation" in rs
              and "$AcceptNoIsolation" in rs, "the documents give the agentic command with -Isolation, as bench_v2.ps1 requires it")
        check("(plus the isolation switch" not in docs, "RUN_PLAN.md still writes the agentic command without its isolation switch")
        for word in ("VENDOR_CARD_UNSUPPORTED", "samples_per_cell", "HARNESS_REFUSED", "MIXED_LABELS"):
            check(word in docs and word in rs, "the documents speak of %s; bench_v2.ps1 does not (or they no longer do)" % word)
        # the owner's decision of 2026-12-07: on the GPU machine the agentic suite runs inside Docker
        # only. Every command line the plan gives for the agentic suite is the docker form.
        plan_text = _read(plan) if os.path.isfile(plan) else ""
        commands = [ln for ln in plan_text.splitlines() if ln.startswith("    ") and "bench_v2.ps1" in ln and "-Suite agentic" in ln]
        check(commands and all("-Isolation docker" in ln and "-Isolation none" not in ln for ln in commands),
              "RUN_PLAN.md: an agentic command line that is not the docker form: %s" % commands)
        check("only inside Docker" in plan_text and "2026-12-07" in plan_text,
              "RUN_PLAN.md no longer records the owner's decision that the agentic suite runs only inside Docker")
        # The facts the coordinator gave for the plan, in place of "check on the machine". They are the state of
        # ANOTHER machine on a named day - 2026-12-08, after the owner had the models outside the plan removed - and
        # this selftest cannot look at that machine: what it holds is that the plan says ONE thing in its places (the
        # list at its head, section 2 with the pool tables, section 5, conditions 1, 4 and 10, section 8) and names
        # the day. (Until the pass of 2026-12-09 these checks and those places held the state of 2026-12-07: twelve
        # tags, 16 GiB, "space has to be freed before any pull".)
        check("check on the machine" not in docs, "the documents still tell the reader to check something on the machine")
        plan_flat0 = " ".join(plan_text.split())
        on_machine = ("inkling-2-mini:latest", "qwen4:latest", "qwen3.8:27b", "qwen38-turbo-fcf-neocoder:q4_K_M")
        gone = ("hf.co/SC117/QwenPaw-Flash-9B-MTP-GGUF:q4_K_M", "hf.co/apus-ailab/APUS-OpenJev-v1-35B-A3B-GGUF:q4_K_M",
                "hf.co/agentionai/Qwen3.8-27B-AP-GGUF:q4_K_M", "hf.co/JetBrains/Qwen3.8-3.6-27B-blend-GGUF:q4_K_M",
                "hf.co/bartowski/Altworld_Hemmingway-1-GGUF:q4_K_M", "hf.co/Accio-Lab/occamy-1.0-GGUF:q4_K_M",
                "hf.co/mradermacher/NeoHorse-1-4B-GGUF:q4_K_M", "hf.co/JackAgentLead/Jack-3.8-27B-Coder-16GB-VRAM:latest")
        listed = [ln.strip() for ln in plan_text.splitlines() if ln.startswith("    ") and (ln.strip() in on_machine or ln.strip() in gone)]
        check(sorted(listed) == sorted(on_machine) and "On 2026-12-08 these four Ollama tags are on it:" in plan_flat0
              and "four Ollama tags are on the machine (section 2)" in plan_flat0 and "twelve Ollama tags" not in plan_flat0,
              "RUN_PLAN.md, its head and section 2: the Ollama tags on the GPU machine on 2026-12-08 are four, listed by name, "
              "and the eight that were removed that day are no longer listed: %s" % sorted(listed))
        # the pool tables say the same as that list: which lines are on the machine, which one is a GGUF file to be
        # packaged, and how many are left to pull or download - counted here from the rows of the tables
        rows = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in plan_text.splitlines() if re.match(r"\| \d+ \| ", ln)]
        pool = dict((int(r[0]), (r[2], r[-1])) for r in rows if len(r) == 8 and r[0].isdigit())
        there = sorted(n for n, (tag, weights) in pool.items() if weights == "on the machine (2026-12-08)")
        packaged = sorted(n for n, (tag, weights) in pool.items() if "is on the machine's disk (2026-12-08)" in weights and "to be packaged again" in weights)
        fetched = sorted(n for n, (tag, weights) in pool.items() if weights in ("to be pulled again", "GGUF to be downloaded again"))
        words = {11: "eleven", 12: "twelve", 10: "ten"}
        check(len(pool) == 15 and sorted(pool[n][0].strip("`") for n in there) == sorted(on_machine[:3]) and packaged == [8]
              and "Qwen-AgentWorld-35B-A3B-UD-Q4_K_M.gguf" in pool[8][1] and len(there) + len(packaged) + len(fetched) == 15
              and ("%s of its fifteen models" % words.get(len(fetched), "?")) in plan_flat0
              and ("%s of the fifteen models are not on the machine" % words.get(len(fetched), "?")) in plan_flat0
              and ("%s models of the pool are not on the machine" % words.get(len(fetched), "?").capitalize()) in plan_flat0
              and "on the machine (2026-12-07)" not in plan_text and "| `qwen38-turbo-fcf-neocoder:q4_K_M` |" in plan_text,
              "RUN_PLAN.md, the pool tables against the list of tags: three pool models are on the machine (2026-12-08), line 8 "
              "is a GGUF file on its disk that has to be packaged, and the rest - %d, the number the text gives in words in "
              "section 2, condition 10 and section 8 - is to be pulled or downloaded; read from the tables: on the machine %s, "
              "to be packaged %s, to be fetched %s" % (len(fetched), there, packaged, fetched))
        check(plan_flat0.count("671.7 GiB") >= 4 and "16 GiB" not in plan_text and "space has to be freed before any pull" not in plan_flat0
              and "Free space is still checked before every pull, and nothing else is removed without the owner" in plan_flat0
              # Until the final check of 2026-12-09 the plan retold, in four places, what the receipt of the last copy
              # said of the machine ("it still says 5.3 GiB free"; "the set of 2026-12-07 is there"; "the two runner
              # selftests NOT completed there"; "as they were on 2026-12-07"), and this check required the first of
              # them: the copy of 2026-12-09 made all four false under a green selftest. The plan now points to the
              # receipt's entries and to the two programs that read it, and retells none of it.
              and "This plan does not retell that reading" in plan_flat0 and "the receipt is the newer of the two" in plan_flat0
              and "5.3 GiB" not in plan_flat0 and "the set of 2026-12-07 is there" not in plan_flat0
              and "the two runner selftests NOT completed there" not in plan_flat0
              and "as they were on 2026-12-07" not in plan_flat0 and "the receipt records it as unlocked" not in plan_flat0
              and "(its entry `check_c_selftests`)" in plan_flat0 and "(its entry `also_copied`)" in plan_flat0
              and "The condition is true while that NOTE names no file" in plan_flat0,
              "RUN_PLAN.md: 671.7 GiB are free on the system disk of the GPU machine on 2026-12-08 - in its head, section 2, "
              "section 5 and condition 10 - and the older figures (16 GiB; space to be freed before any pull) are gone; what "
              "the receipt of the last copy says of the machine, of the runner selftests there and of the six v2 files is "
              "pointed to (its entries state_of_host, check_c_selftests, also_copied) and not retold")
        check("the RTX 5090, is not visible to the system (since 2026-12-05)" in plan_flat0
              and "NOT true on 2026-12-08: the RTX 5090 has not been visible to the system since 2026-12-05" in plan_flat0
              and "one llama.cpp build is on the machine, b12977" in plan_flat0 and "off the bus" not in plan_flat0,
              "RUN_PLAN.md: the second card (not visible since 2026-12-05, condition 1) and the llama.cpp build of the GPU "
              "machine are stated as the coordinator gave them on 2026-12-08")
        check("AS OF THE TABLE OF 2026-12-06" in plan_text and "master_matrix.csv" in plan_text,
              "RUN_PLAN.md no longer marks its legacy scores as those of the table of 2026-12-06")
        check("prepared, not installed" in plan_flat0 and "State on 2026-12-08: Docker is prepared, not installed" in plan_flat0
              and "the installer is downloaded (its signature was checked on 2026-12-07)" in plan_flat0
              and "State on 2026-12-07" not in plan_flat0 and "State on 2026-12-07" not in " ".join((_read(readme) if os.path.isfile(readme) else "").split()),
              "RUN_PLAN.md (its head and condition 4) and README.md no longer say how far the installation of Docker on the "
              "GPU machine had got on 2026-12-08")
        # the league rule and the weights, as the plan puts them to the owner
        flat_plan = " ".join(plan_text.split())
        check("a model is separated from the leaders only when BOTH hold - the 95% interval of the paired difference excludes 0 "
              "against every leader, and the two-sided sign-flip p-value, adjusted by Holm over the comparisons with the leaders, "
              "is below 0.05" in flat_plan and "the league reaches down" in flat_plan and "and every model of league 1" in flat_plan
              and "League 1 is every model whose 95% interval of the paired difference to the leader includes 0" not in flat_plan,
              "RUN_PLAN.md does not state the league rule of aggregate.py (the interval excludes 0 AND the Holm p < 0.05, the "
              "league reaches down, stage two takes league 1)")
        said = re.search(r"The weights of `I` are coding ([\d.]+), reasoning ([\d.]+), text ([\d.]+), long-context code ([\d.]+), agentic "
                         r"([\d.]+)\. They were fixed on (\d{4}-\d\d-\d\d), before any row existed", flat_plan)
        check(said is not None and [float(x) for x in said.groups()[:5]] == [A.DEFAULT_WEIGHTS[s] for s in A.SUITE_ORDER]
              and said.group(6) == A.WEIGHTS_FIXED and "They are a choice, not a finding" in flat_plan
              and "is printed next to `I` as information and decides nothing" in flat_plan and "`I` at one fifth per suite" not in flat_plan,
              "RUN_PLAN.md, section 5, does not give the headline weights of aggregate.py, when they were fixed and that they are a choice")
        # the pilot: one sample in the three large suites, three in the two six-task suites - read from the commands
        pilot = dict((re.search(r"-Suite (\w+)", ln).group(1), re.search(r"-Samples (\d+)", ln).group(1)) for ln in plan_text.splitlines()
                     if ln.startswith("    ") and "bench_v2.ps1" in ln and "-Suite " in ln and "-Samples " in ln)
        small = sorted(name for name, (n, _, _, _) in sizes.items() if n <= 6)
        check(pilot == dict((name, "3" if name in small else "1") for name in A.SUITE_ORDER) and small == ["agentic", "longctx_code"]
              and "three in the two six-task suites, `longctx_code` and `agentic`" in flat_plan,
              "RUN_PLAN.md, section 3: the pilot commands run the two six-task suites with -Samples 3 and the other three with "
              "-Samples 1: %s" % pilot)
        # the gate's budget rule as the plan words it, against pilot_check.py
        check("(45 answers when none is long, 77 with one, 105 with two)" in flat_plan and "at 90% confidence on each side" in flat_plan
              and "With ONE such answer among the 54 the gate says \"undecided - too few answers\"" in flat_plan
              and "With six or more it says \"too tight\"" in flat_plan
              and [P.judge_share(x, 54) for x in (0, 1, 5, 6)] == ["within", "undecided", "undecided", "above"] and P.judge_share(1, 90) == "within",
              "RUN_PLAN.md, sections 3 and 4: what the budget rule says of 54 and of 90 answers is not what pilot_check.py says")
        # ... and of the three large suites at one sample: three models times the tasks of the suite
        large = dict((name, 3 * sizes[name][0]) for name in ("coding", "reasoning", "text") if name in sizes)
        check(large == {"coding": 90, "reasoning": 84, "text": 66} and "90 answers in coding, 84 in reasoning and 66 in text" in flat_plan
              and "in coding and reasoning also when one is" in flat_plan
              and [P.judge_share(0, n) for n in (90, 84, 66)] == ["within"] * 3
              and [P.judge_share(1, n) for n in (90, 84, 66)] == ["within", "within", "undecided"]
              and [P.judge_share(2, n) for n in (90, 84)] == ["undecided"] * 2,
              "RUN_PLAN.md, section 3: what one sample per cell of the three large suites gives the budget rule (%s answers) is not "
              "what pilot_check.py says" % large)
        # the open points the plan keeps on record
        check("grow `longctx_code` and `agentic` from 6 to 10 to 12 tasks each" in flat_plan and "`results_speed.jsonl` is read by nothing" in flat_plan
              and "results_speed" not in _read(os.path.join(HERE, "aggregate.py")) and "results_speed" not in _read(os.path.join(HERE, "pilot_check.py")),
              "RUN_PLAN.md no longer carries the open points (season 2: more tasks in the two six-task suites; results_speed.jsonl "
              "is read by nothing) - or a program of this folder now reads that file and the plan still says none does")
        # ---- THE NUMBERS THE DOCUMENTS QUOTE, each recomputed here from the constants of the two programs and
        # from the tests files (repair of 2026-12-08: several of them were tied to nothing, so a changed number
        # in a document or in a program passed this selftest).
        readme_flat = " ".join(_read(readme).split()) if os.path.isfile(readme) else ""
        pflat = " ".join(_read(os.path.join(HERE, "pilot_check.py")).split())
        aflat2 = " ".join(_read(os.path.join(HERE, "aggregate.py")).split())
        if check(len(sizes) == 5 and len(pilot) == 5, "the five suites and the five pilot commands were not all read: %s / %s" % (sorted(sizes), pilot)):
            # (a) what one task weighs: at one fifth per suite and under the headline weights
            n_cod, six_task = sizes["coding"][0], [name for name in A.SUITE_ORDER if sizes[name][0] == 6]
            w = A.DEFAULT_WEIGHTS
            facts = (sum(sizes[name][0] for name in six_task), round(100 * 0.2 * len(six_task)), round(6 / 0.2), round(n_cod / 0.2),
                     round(100 * sum(w[name] for name in six_task)), round(6 / w["agentic"]), round(n_cod / w["coding"]))
            said = re.search(r"the (\d+) tasks of the two six-task suites carried (\d+)% of `I`, and one of them moved `I` by 1/(\d+) where a coding "
                             r"task moved it by 1/(\d+)\. Now the twelve carry (\d+)%: a task of a six-task suite moves `I` by 1/(\d+), a coding "
                             r"task by 1/(\d+)\.", readme_flat)
            head = re.search(r"the (\d+) tasks of the two six-task suites carried (\d+)% of I - one of them moved I by 1/(\d+), one coding task by "
                             r"1/(\d+)\. With these weights the twelve carry (\d+)%: a six-task task moves I by 1/(\d+), a coding task by 1/(\d+)\.", aflat2)
            plan5 = re.search(r"the twelve tasks of the two six-task suites carried (\d+)% of the score, now they carry (\d+)%", flat_plan)
            check(facts == (12, 40, 30, 150, 30, 40, 120) and six_task == ["longctx_code", "agentic"] and w["longctx_code"] == w["agentic"]
                  and said is not None and tuple(int(x) for x in said.groups()) == facts
                  and head is not None and tuple(int(x) for x in head.groups()) == facts
                  and plan5 is not None and tuple(int(x) for x in plan5.groups()) == (facts[1], facts[4])
                  and "one task of them moves `I` three times as far as a coding task" in readme_flat
                  and abs((w["agentic"] / 6) / (w["coding"] / n_cod) - 3.0) < 1e-12,
                  "what one task weighs (12 tasks; 40%% and 1/30, 1/150 at one fifth per suite; 30%% and 1/40, 1/120 now; three times a "
                  "coding task) is not what README.md rule 3, the head of aggregate.py and RUN_PLAN.md section 5 say: computed %s" % (facts,))
            # (b) the tool-call rule: the smallest number of calls of one passing run that is a reason
            limit = 20
            reason_from = min(c for c in range(1, limit + 1) if c / float(limit) > P.CALLS_SHARE + 1e-12)
            said = re.search(r"one passing run that used (\d+) calls or more would be a reason", flat_plan)
            check(said is not None and int(said.group(1)) == reason_from == 15 and P.percentile([0.5] * 18 + [reason_from / float(limit)], P.PERCENTILE) > P.CALLS_SHARE,
                  "RUN_PLAN.md, section 4: under the percentile alone, one passing run of fewer than 20 would be a reason from %d calls on "
                  "(CALLS_SHARE %s of %d)" % (reason_from, P.CALLS_SHARE, limit))
            # ... and what the plan says of fewer than 20 passing runs instead: the largest value and the median, in calls
            few_said = re.search(r"the largest value is at most \d+% of the limit \((\d+) calls\) and the median at most \d+% \((\d+) calls\)", flat_plan)
            top_calls = max(c for c in range(1, limit + 1) if "max" not in P.calls_judgement([(1, limit)] * 18 + [(c, limit)])["exceeded"])
            mid_calls = max(c for c in range(1, limit + 1) if "median" not in P.calls_judgement([(c, limit)] * 19)["exceeded"])
            check(few_said is not None and tuple(int(x) for x in few_said.groups()) == (top_calls, mid_calls) == (17, 10),
                  "RUN_PLAN.md, section 4: with fewer than 20 passing runs the largest value may be %d calls and the median %d of the limit "
                  "of %d (pilot_check.calls_judgement); the plan names %s" % (top_calls, mid_calls, limit, few_said.groups() if few_said else None))
            # (c) the ceiling on a six-task suite, for a model that passes a task nine times in ten
            check("reaches in about half of all pilots" in flat_plan and abs(0.9 ** 6 - 0.5) < 0.05
                  and "which the same model reaches in about one pilot in seven" in flat_plan and round(1 / 0.9 ** 18) == 7
                  and "\"above 95%\" means six of six" in flat_plan and 5 / 6.0 <= P.CEILING < 1 and 17 / 18.0 <= P.CEILING,
                  "RUN_PLAN.md, section 3: six of six in about half of all pilots (0.9^6 = %.3f), eighteen of eighteen in about one "
                  "pilot in seven (0.9^18 = 1 in %.1f)" % (0.9 ** 6, 1 / 0.9 ** 18))
            # (d) where "too tight" begins: pooled over three models, and for one model alone
            per_model = dict((name, sizes[name][0] * int(pilot[name])) for name in A.SUITE_ORDER)
            tight_pooled = dict((name, min(x for x in range(3 * n + 1) if P.judge_share(x, 3 * n) == "above")) for name, n in per_model.items())
            tight_alone = dict((name, min(x for x in range(n + 1) if P.judge_share(x, n) == "above")) for name, n in per_model.items())
            check(tight_pooled["coding"] == tight_pooled["reasoning"] and tight_alone["coding"] == tight_alone["reasoning"]
                  and ("or it says \"too tight\": from %d such answers in text and %d in coding or reasoning, or from %d of one model's answers in "
                       "text and %d in coding or reasoning" % (tight_pooled["text"], tight_pooled["coding"], tight_alone["text"], tight_alone["coding"])) in flat_plan
                  and per_model["agentic"] == per_model["longctx_code"] == 18 and tight_pooled["agentic"] == 6 and tight_alone["agentic"] == 3
                  and "With six or more it says \"too tight\" - and also with three of one model's eighteen" in flat_plan,
                  "RUN_PLAN.md, section 3: from how many long answers the gate says \"too tight\" - pooled %s, one model alone %s"
                  % (tight_pooled, tight_alone))
            check(not any(P.judge_share(x, 18) == "within" for x in range(19)) and P.judge_share(0, 54) == "within"
                  and "needs three samples per cell before it can say \"within the rule\" (with one sample it can only say \"too tight\" or "
                      "\"undecided\")" in readme_flat
                  and "needs three samples per cell before it can say \"within the rule\"" in flat_plan
                  and "per cell to say anything" not in readme_flat and "per cell to say anything" not in flat_plan,
                  "README.md and RUN_PLAN.md: with one sample the two six-task suites can get \"too tight\" or \"undecided\" from the "
                  "budget rule; three samples are what \"within the rule\" needs")
            # (e) how often the gate as a whole gives each verdict of the budget rule, at the sizes of the planned
            # pilot: every combination of the three models' counts enumerated (gate_chances)
            ns = sorted(set(per_model.values()))
            at = dict((q, [gate_chances(n, [q] * 3) for n in ns]) for q in (0.01, 0.02, 0.05, 0.10))
            tight5 = _range_pct([c["too tight"] for c in at[0.05]])
            within2, undecided2 = _range_pct([c["within"] for c in at[0.02]]), _range_pct([c["undecided"] for c in at[0.02]])
            within1 = _range_pct([c["within"] for c in at[0.01]])
            passed10 = math.ceil(1000 * max(c["within"] for c in at[0.10])) / 10.0
            one_bad = [gate_chances(n, [0.15, 0.0, 0.0]) for n in ns]
            split = 1.0 - (1.0 - P.GATE_CONFIDENCE) / 3
            one_bad_split = [gate_chances(n, [0.15, 0.0, 0.0], split) for n in ns]
            tight5_split = max(gate_chances(n, [0.05] * 3, split)["too tight"] for n in ns)
            found, found_split = _range_pct([c["too tight"] for c in one_bad]), _range_pct([c["too tight"] for c in one_bad_split])
            note("the budget rule over three pilot models with %s answers each: share 5%% - too tight in %s of pilots; share 2%% - within "
                 "in %s, undecided in %s; share 1%% - within in %s; share 10%% - within in fewer than %.1f%%; one model at 15%% - found in "
                 "%s (with the level split three ways: %s, false alarms at 5%% at most %.1f%%)"
                 % (ns, tight5, within2, undecided2, within1, passed10, found, found_split, 100 * tight5_split))
            check((ns[0], ns[-1]) == (18, 30) and all(abs(sum(c.values()) - 1.0) < 1e-9 for cs in at.values() for c in cs)
                  and ("the gate says \"too tight\" in %s of pilots of the planned size (three models, %d to %d answers each)" % (tight5, ns[0], ns[-1])) in readme_flat
                  and ("a suite whose share is 10%% passes in fewer than %.1f%% of such pilots" % passed10) in readme_flat
                  and ("with a share of 2%% it says \"within\" in %s of such pilots and \"undecided\" in %s" % (within2, undecided2)) in readme_flat,
                  "README.md, the gate: how often the budget rule gives each verdict at the planned sizes %s is not what pilot_check.py "
                  "gives (too tight at 5%%: %s; within / undecided at 2%%: %s / %s; passed at 10%%: fewer than %.1f%%)"
                  % (ns, tight5, within2, undecided2, passed10))
            check(("computed for three models with %d to %d answers each" % (ns[0], ns[-1])) in flat_plan
                  and ("gets \"within\" in %s of pilots and \"undecided\" in %s; one with a share of 1%% gets \"within\" in %s" % (within2, undecided2, within1)) in flat_plan
                  and ("the gate says \"too tight\" in %s of pilots, where a single test stays below 10%%" % tight5) in flat_plan
                  and ("a suite with a share of 10%% is passed in fewer than %.1f%% of pilots" % passed10) in flat_plan
                  and ("in %s of pilots instead of %s" % (found_split, found)) in flat_plan and tight5_split < 0.10
                  and "would keep the false alarms under 10%" in flat_plan,
                  "RUN_PLAN.md, section 4 and section 8 point 14: how often the budget rule gives each verdict at the planned sizes "
                  "is not what pilot_check.py gives (within at 1%%: %s; one model at 15%%: %s, split %s)" % (within1, found, found_split))
            check(("in %s of pilots of three models" % tight5) in pflat and ("in %s of pilots instead of %s" % (found_split, found)) in pflat
                  and ("in fewer than %.1f%% of such pilots" % passed10) in pflat
                  and ("say \"within\" in %s of cases and \"undecided\" in %s" % (within2, undecided2)) in pflat
                  and "(18 to 30 per model)" in pflat and "EACH TEST IS MADE AT 90% BY ITSELF; THE VERDICT IS NOT" in pflat
                  and all(1.0 - P.binom_cdf(min(x for x in range(n + 1) if P.shown_above(x, n)) - 1, n, P.TAIL_SHARE) < 1.0 - P.GATE_CONFIDENCE
                          for n in ns + [3 * n for n in ns]),
                  "the head of pilot_check.py: how often the gate as a whole says \"too tight\", \"within\" and \"undecided\" is not what "
                  "its own judge_share gives")
            # (f) the loop rule on tool calls and the generations no rule judges, as the documents word them
            check("at least 6 of the last 8 calls of the run repeat calls it had already made since it last changed a file, one of them for "
                  "at least the third time" in readme_flat
                  and "at least 6 of the last 8 calls repeat calls the run had already made since it last changed a file, one of them for at "
                      "least the third time" in flat_plan
                  and P.LOOP_CALLS_TAIL == 8 and P.LOOP_CALLS_REPEATS * P.LOOP_CALLS_TAIL == 6 and P.LOOP_CALLS_ROUNDS == 3
                  and "of a run with 6 or 7 calls: three quarters of them; a run with fewer calls is never a loop" in readme_flat
                  and "of a run with 6 or 7 calls three quarters of them, and a run with fewer calls is never a loop" in flat_plan
                  and P.LOOP_CALLS_MIN == 6 and P.LOOP_CALLS_REPEATS == 0.75,
                  "README.md and RUN_PLAN.md: a loop in the tool calls is at least 6 of the last 8 calls repeating, one of them for at "
                  "least the third time - the constants of pilot_check.py say otherwise, or the documents no longer say it")
            # the rule on generations cut by the wall clock or aborted by the engine (2026-12-09), in the numbers of pilot_check.py;
            # the cases are in part_pilot. No document may still say that no rule judges them.
            share, small, few = "%d%%" % round(100 * P.STOPS_SHARE), P.STOPS_SMALL_SUITE, P.STOPS_FEW
            check(("generations that were cut by the wall clock of the agentic harness or aborted by the engine are more than %s of the "
                   "suite's generations, or there are %d or more of them in a suite of %d tasks or fewer" % (share, few, small)) in readme_flat
                  and ("The rule **stops** says how many of them a suite may hold: at most %s of its generations, and fewer than %d in a "
                       "suite of %d tasks or fewer" % (share, few, small)) in readme_flat
                  and ("are at most %s of the suite's generations, and in a suite of %d tasks or fewer (`longctx_code`, `agentic`) there is "
                       "at most one of them" % (share, small)) in flat_plan and few == 2
                  and ("more than %s of a suite's generations, or %d or more in a suite of %d tasks or fewer, and the suite is `NOT OK`"
                       % (share, few, small)) in flat_plan
                  and ("more than %s of its generations (STOPS_SHARE; all pilot models together), or when there are %d or more of them "
                       "(STOPS_FEW) in a suite of %d tasks or fewer (STOPS_SMALL_SUITE" % (share, few, small)) in pflat
                  and (P.STOPS_SHARE, P.STOPS_SMALL_SUITE, P.STOPS_FEW) == (0.10, 6, 2) and P.JUDGED_STOPS == ("cap", "length")
                  and "two of the 54 generations of a six-task suite, and 10, 9 and 7 of the 90, 84 and 66 generations" in flat_plan
                  and [n for n in range(1, 91) if P.stops_exceeded(n, 54, 6)][0] == 2
                  and [[n for n in range(1, g + 1) if P.stops_exceeded(n, g, g // 3)][0] for g in (90, 84, 66)] == [10, 9, 7]
                  and not any(old in text for text in (readme_flat, flat_plan, pflat)
                              for old in ("The gate has no rule for a generation", "No rule of the gate judges", "NO RULE JUDGES",
                                          "judged by no rule of the gate", "ended that way can still be")),
                  "README.md, RUN_PLAN.md and the head of pilot_check.py: the rule on generations cut by the wall clock or aborted by the "
                  "engine - more than 10%% of a suite's generations, or 2 or more in a suite of 6 tasks or fewer - is not worded with the "
                  "numbers of pilot_check.py, or a document still says that no rule judges such generations")
            # the rule on tool calls in its two forms (2026-12-09), in the numbers of pilot_check.py
            runs, p95, top, mid = P.CALLS_MIN_RUNS, round(100 * P.CALLS_SHARE), round(100 * P.CALLS_FEW_MAX), round(100 * P.CALLS_FEW_MEDIAN)
            check(("with %d passing runs or more, their %dth percentile exceeds %d%% of the limit; with fewer than %d, the largest value "
                   "exceeds %d%% of the limit or the median exceeds %d%%" % (runs, P.PERCENTILE, p95, runs, top, mid)) in readme_flat
                  and ("With %d passing runs or more: their %dth percentile is at most %d%% of the limit of 20. With fewer than %d"
                       % (runs, P.PERCENTILE, p95, runs)) in flat_plan
                  and ("the largest value is at most %d%% of the limit (17 calls) and the median at most %d%% (10 calls), and the report "
                       "prints every value" % (top, mid)) in flat_plan and (20 * top, 20 * mid) == (1700, 1000)
                  and ("the largest value is held to %d%% of the limit and the median to %d%%" % (top, mid)) in flat_plan
                  and ("%d passing runs or more (CALLS_MIN_RUNS): their %dth percentile exceeds %d%% of the limit (CALLS_SHARE)"
                       % (runs, P.PERCENTILE, p95)) in pflat
                  and ("the largest value exceeds %d%% of the limit (CALLS_FEW_MAX) or the median exceeds %d%% (CALLS_FEW_MEDIAN" % (top, mid)) in pflat
                  and (runs, p95, top, mid) == (20, 70, 85, 50)
                  and not any(old in text for text in (readme_flat, flat_plan, pflat)
                              for old in ("This rule still reads a nearest-rank percentile", "still reads a nearest-rank percentile of the",
                                          "so ONE passing run above 70% of the limit is then a reason")),
                  "README.md, RUN_PLAN.md and the head of pilot_check.py: the rule on tool calls - the 95th percentile at most 70%% of the "
                  "limit from 20 passing runs on; below that the largest value at most 85%% and the median at most 50%% - is not worded "
                  "with the numbers of pilot_check.py, or a document still describes the rule as it was")
            # the decisions of 2026-12-09 that are NOT built are said to be not built, where the code can be asked - and the
            # one that was built the same morning (coding/selftest.py --width) is named as the command it is
            gens = dict((n, _read_any(os.path.join(HERE, n, "gen.py"))) for n in A.SUITE_ORDER if os.path.isfile(os.path.join(HERE, n, "gen.py")))
            coding_selftest = os.path.join(HERE, "coding", "selftest.py")
            check("Not built: no `gen.py` takes such a list" in flat_plan and "no generator takes a list of retired seeds" in readme_flat
                  and not any(_code_names(src, "retired") for src in gens.values()) and len(gens) == 5
                  and "`coding`: `python -B selftest.py --width 24`" in flat_plan
                  and "the coding suite has no command for it" not in flat_plan and "`coding`: there is no such command" not in flat_plan
                  and "the coding selftest has no mode for the width check" not in readme_flat
                  and (not os.path.isfile(coding_selftest) or '"--width"' in _read_any(coding_selftest))
                  and "`longctx_code`: `python -B selftest.py --width 24`" in flat_plan
                  and '"--width"' in _read_any(os.path.join(HERE, "longctx_code", "selftest.py"))
                  and "`agentic`: `python -B selftest.py --seed-table`" in flat_plan
                  and '"--seed-table"' in _read_any(os.path.join(HERE, "agentic", "selftest.py"))
                  and "requires at least 12 different prompts for every task" in flat_plan
                  and all(re.search(r"(?m)^WIDTH_MIN = 12$", _read_any(os.path.join(HERE, n, "selftest.py"))) for n in ("reasoning", "text")),
                  "RUN_PLAN.md and README.md on the decisions of 2026-12-09: no generator takes a list of retired seeds - the documents "
                  "must say so while that is so - and the plan names the command of the width check over 24 seeds that each suite has "
                  "(coding and longctx_code: --width, agentic: --seed-table, reasoning and text: WIDTH_MIN = 12). Until the morning of "
                  "2026-12-09 coding had no such command and the documents said so; a document that still says it, or a suite whose "
                  "selftest no longer has its switch, fails here")
            # The rule on stops also counts an agentic run that ended at its time limit BETWEEN two turns (check of
            # 2026-12-09; the cases are in part_pilot and, on the real suite, in part_real_checkers): the three places
            # say so, with the name the gate lists such a run under, and README.md and the head of pilot_check.py say
            # of every ending the harness records where the gate sees it.
            endings = ("final_answer", "empty_turn", "tool_call_limit", "token_budget", "length_cut", "engine_abort", "wall_clock_cut",
                       "wall_clock", "http_error", "isolation_error")
            check("An agentic run that ended at its time limit between two turns (`meta.ended_by` is `wall_clock`) is counted with them, "
                  "under the name `time_limit`" in readme_flat
                  and "The same rule counts an agentic run whose time limit passed between two turns" in readme_flat
                  and "Where the gate sees the other endings the harness records in `meta.ended_by`" in readme_flat
                  and all(("`%s`" % e) in readme_flat for e in endings)
                  and "an agentic run that ended at its time limit between two turns counts as one of them" in flat_plan
                  and "The rule counts one more thing: an agentic run whose time limit" in flat_plan
                  and "the rule also counts an agentic run that ended at its time limit between two turns" in flat_plan
                  and "and agentic runs that ended at their time limit between two turns (below)" in pflat
                  and 'listed as "time_limit" (TIME_LIMIT_KIND)' in pflat and all(e in pflat for e in endings)
                  and (P.TIME_LIMIT_ENDING, P.TIME_LIMIT_KIND) == ("wall_clock", "time_limit"),
                  "README.md, RUN_PLAN.md and the head of pilot_check.py: the rule on stops also counts an agentic run that ended at "
                  "its time limit between two turns (meta.ended_by wall_clock, listed as time_limit) - a document no longer says so, "
                  "or README.md or the head of pilot_check.py no longer names every ending the harness records")
            # README.md, "Rotating the season", and RUN_PLAN.md, section 8, point 16 (check of 2026-12-09, in the wording
            # the external auditor agreed to that day): the procedure sentence ITSELF says what is published at a rotation
            # until the generators take a list of retired seeds (the five narrow families were widened on 2026-12-09) - the old
            # tests.json files and the rows, no reference answer of any family, and not the old seed. (It used to begin
            # "publish the old seed_live.txt", with the restriction fifty lines below it, and then held back the answers
            # of the five narrow families only.) When a gen.py takes such a list, the check above fails first, and this
            # sentence is rewritten with it.
            check("Rotating the season, as it is done today: publish the old live `tests.json` of the five suites and the rows, and "
                  "nothing else of the old season - no reference answer of any family" in readme_flat
                  and "do NOT publish the old `seed_live.txt`, because the generator rebuilds every reference answer from it" in readme_flat
                  and "publish the old `seed_live.txt` together with" not in readme_flat
                  and "is open once its seed is published" not in readme_flat
                  and "folders without the reference answers of the five narrow families" not in readme_flat
                  and "the answers of the other families are published" not in readme_flat
                  # (the five narrow families were widened on 2026-12-09; since R3 the sentence says so, and names the list of
                  # retired seeds as the one thing still to be built)
                  and ("This holds until the generators take a list of retired seeds (\"What a rotation does not do\", below); the "
                       "five narrow families (`c01`, `c12`, `c25` and `c26` of coding, `ag06` of agentic) were widened to at least "
                       "12 sets of rules on 2026-12-09") in readme_flat
                  and "This holds until two things are done" not in readme_flat
                  and ("only the retired live `tests.json` files and the rows are published - not the retired `seed_live.txt` and no "
                       "reference answer at all") in flat_plan
                  and "are not published when a season is rotated" not in flat_plan,
                  "README.md, \"Rotating the season\", and RUN_PLAN.md, section 8, point 16: the documents do not say what is "
                  "published at a rotation today (the old tests.json files and the rows; no reference answer of any family; not the "
                  "old seed - until the generators take a list of retired seeds; c01, c12, c25, c26 and ag06 were widened on 2026-12-09), or a "
                  "sentence again tells the operator to publish the old seed_live.txt or the reference answers of the other families")
            # (g) the seed check, as README.md words it
            check(("has the %d digits or more that a generator draws and occurs, as a whole number, in no other file under `bench/v2`" % SEED_MIN_DIGITS)
                  in readme_flat, "README.md, \"Seeds\", does not say what this selftest checks of the number in seed_live.txt")
            # (h) RUN_PLAN.md, section 6, condition 3 names three parts of the long-context selftest and records no run
            lsrc = os.path.join(HERE, "longctx_code", "selftest.py")
            if os.path.isfile(lsrc):
                lhead = _read_any(lsrc)[:12000]
                check("has a part for each of the three (O, U and D in its head)" in flat_plan
                      and all(re.search(r"^\s+%s\s+%s" % (letter, word), lhead, re.M) for letter, word in (("O", "one answer"), ("U", "unfinished"), ("D", "parsing")))
                      and "checks all three and passes" not in flat_plan,
                      "RUN_PLAN.md, section 6, condition 3: longctx_code/selftest.py is said to have the parts O, U and D for the three "
                      "properties, and no run of it is recorded in that line")
        # Which refusal a STALE harness copy gets. The runner's first question - does the harness accept the
        # run and its isolation - is put for every model and ends with HARNESS_REFUSED; the question about a
        # vendor card comes after it. So a copy without --isolation (the harness of 2026-12-06) is refused for
        # every model before the card is asked about; VENDOR_CARD_UNSUPPORTED is what a copy with --isolation
        # and without the label gets. (Until the repair of 2026-12-07 the plan said twice that the copy on the
        # GPU machine gets VENDOR_CARD_UNSUPPORTED. And until 2026-12-08 both documents said in their own words
        # WHICH copy that machine holds - "1.3, copied 2026-12-06" -, which the copy of 2026-12-07 had made false
        # before the sentence was a day old. They name no state by hand now: see the receipt check below.)
        i_ref, i_card = rs.find('Log ("HARNESS_REFUSED'), rs.find('Log ("VENDOR_CARD_UNSUPPORTED')
        check(0 <= i_ref < i_card and "return" in rs[i_ref:i_card],
              "bench_v2.ps1 no longer refuses a harness that does not accept the run (HARNESS_REFUSED) before it asks "
              "about a vendor card - README.md and RUN_PLAN.md say it does")
        flat_docs = " ".join(docs.split())
        check("Next to a copy older still (1.3, the harness of 2026-12-06, no `--isolation`) the runner stops for EVERY model with "
              "`HARNESS_REFUSED`, at the first question, and never comes to ask about the card" in flat_plan
              and "stops `-Suite agentic` for every model with `HARNESS_REFUSED`, with or without an entry" in flat_plan
              and "stops every model at the runner's first question (`HARNESS_REFUSED`)" in flat_docs,
              "the documents no longer say that a harness copy without --isolation is refused for every model with "
              "HARNESS_REFUSED, before the card is asked about")
        for stale in ("the one on the GPU machine today is such a copy",
                      "with the harness copy that is there today `-Suite agentic` stops with `VENDOR_CARD_UNSUPPORTED`",
                      "(older than the one in this folder) the runner stops such a model"):
            check(stale not in flat_docs, "the documents again say that the harness copy on the GPU machine gets "
                  "VENDOR_CARD_UNSUPPORTED (%r)" % stale)
        # WHICH runner set, harness and tests files the GPU machine holds changes with every copy, so neither document
        # says it in a sentence of its own any more (documents pass of 2026-12-08; such sentences had been out of date
        # twice). They point to the receipt of the last copy and to the program that reads it; a state they do quote
        # carries the day it was read, and nothing here holds such a quotation against the receipt of a later copy.
        for stale in ("the copy on the GPU machine on 2026-12-07)", "The copy on the GPU machine today is older still",
                      "The harness copy that is there today (1.3)", "it holds the set copied on 2026-12-06, which has no such switch",
                      "changed after the copy of 2026-12-06 (live instance sets"):
            check(stale not in flat_docs, "the documents again say in their own words which copy the GPU machine holds (%r); "
                  "that is the receipt's to say" % stale)
        receipt = os.path.join(BENCH, "_staging_runners_v2", "DEPLOYED_gpu_host.json")
        check("`bench\\_staging_runners_v2\\DEPLOYED_gpu_host.json`" in flat_docs and "`_staging_runners_v2\\DEPLOYED_gpu_host.json`" in flat_plan
              and "prints a line `RECEIPT gpu-host:`" in flat_plan and "Which copy the GPU machine holds is not written here" in flat_docs
              and "Which copy the GPU machine holds is recorded by the receipt of the last copy, not here" in flat_plan
              and (os.path.isfile(receipt) or not os.path.isdir(os.path.dirname(receipt))),
              "README.md and RUN_PLAN.md point to the receipt of the last copy to the GPU machine (bench/_staging_runners_v2/"
              "DEPLOYED_gpu_host.json) and to the RECEIPT line of selftest_runner_deploy.py for what that machine holds; the pointer "
              "is gone, or the receipt is not there")
        if os.path.isfile(receipt):
            # The present state, as a NOTE: which of the v2 files the receipt records for the GPU machine are other
            # files on the workstation now (read from the first digits of the hashes the receipt gives). RUN_PLAN.md,
            # section 6, condition 6, reads the state of that condition from this NOTE. The receipt is written by
            # hand after a copy. The one of 2026-12-09 first listed the six files under another key, `also_on_host`,
            # and the NOTE - which read `also_copied` and nothing else - said "0 are other files ... and 0 are the
            # same" under a green selftest: after a rotation that reads as "nothing to copy" (final check of that
            # day). So both keys are read, a receipt that lists no v2 file gets a NOTE that says so, and THAT THE
            # RECEIPT LISTS THE SIX FILES, EACH WITH THE DIGITS OF ITS HASH, IS A CHECK. Nothing here depends on the
            # live seed: which files differ is a NOTE, that they can be compared is the check.
            wanted = ["v2/%s/tests.json" % name for name in A.SUITE_ORDER] + ["v2/agentic/harness.py"]
            try:
                import hashlib
                rc = json.loads(_read_any(receipt))
                listed = {}
                for key in ("also_on_host", "also_copied"):          # `also_copied` is the key of every receipt but one
                    if isinstance(rc.get(key), dict):
                        listed.update(rc[key])
                digits = dict((rel, re.search(r"sha256 begins ([0-9a-f]{8,64})", str(said))) for rel, said in listed.items())
                unlisted = sorted(rel for rel in wanted if digits.get(rel) is None)
                check(not unlisted, "the receipt of the last copy to the GPU machine (bench/_staging_runners_v2/DEPLOYED_gpu_host.json, "
                      "deployed %s) lists the five v2 tests.json and the agentic harness under `also_copied`, each as \"sha256 begins "
                      "<digits>\": without them nobody can tell from the receipt which sets that machine holds (RUN_PLAN.md, section "
                      "6, condition 6). Not listed, or without the digits of a hash: %s" % (rc.get("deployed"), unlisted))
                differ, alike, absent = [], [], []
                for rel in sorted(rel for rel in listed if rel.startswith("v2/")):
                    here = os.path.join(HERE, *rel.split("/")[1:])
                    if digits[rel] is None or not os.path.isfile(here):
                        absent.append(rel)
                        continue
                    with open(here, "rb") as f:
                        (alike if hashlib.sha256(f.read()).hexdigest().startswith(digits[rel].group(1)) else differ).append(rel)
                head = "the receipt of the last copy to the GPU machine (%s, %s)" % (
                    rc.get("deployed"), "marked stale" if isinstance(rc.get("stale"), dict) else "not marked stale")
                if not (differ or alike):
                    note("%s records no v2 file that could be compared (it lists them under neither `also_copied` nor "
                         "`also_on_host`, or without hashes): NOTHING WAS COMPARED - this says nothing about what that machine "
                         "holds; compare the five tests.json and agentic/harness.py by hash before any run" % head)
                else:
                    note("%s: of the v2 files it records, %d are other files on the workstation now (%s) and %d are the same (%s)%s%s"
                         % (head, len(differ), ", ".join(differ) or "-", len(alike), ", ".join(alike) or "-",
                            "; not compared, no hash in the receipt or no such file here: %s" % ", ".join(absent) if absent else "",
                            " - copy them again with the runner set before any run (RUN_PLAN.md, section 6, conditions 5 and 6)"
                            if differ else ""))
            except (ValueError, OSError, AttributeError) as e:
                check(False, "the receipt of the last copy to the GPU machine could not be read (%s): which v2 files that machine "
                      "holds cannot be told from it" % e)
        snap = os.path.join(BENCH, "_snapshot_pre_round3_20261206", "v2", "agentic", "harness.py")
        if os.path.isfile(snap):
            old = _read_any(snap)
            check('"agentic-harness/1.3"' in old and '"--isolation"' not in old and "vendor_card" not in old
                  and "1.3, the harness of 2026-12-06, no `--isolation`" in flat_plan,
                  "RUN_PLAN.md says the harness of 2026-12-06 is version 1.3 and has no --isolation; the snapshot of that "
                  "day reads otherwise")
            # the wrapper's first question, put to that harness (argparse answers before anything is read)
            r = subprocess.run([sys.executable, "-X", "utf8", "-B", snap, "--isolation", "docker", "--base-url", "http://127.0.0.1:9/v1",
                                "--model", "example.invalid/a-model", "--samples", "0", "--out", os.path.join(tempfile.gettempdir(), "v2agg_no_such_file.jsonl")],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            check(r.returncode == 2 and "unrecognized arguments" in r.stderr and "--isolation" in r.stderr,
                  "the harness of 2026-12-06, asked the runner's first question, must refuse --isolation: exit %s, %s"
                  % (r.returncode, r.stderr[-200:]))
        else:
            note("the snapshot of 2026-12-06 is not there: what RUN_PLAN.md says about the harness copy on the GPU machine was "
                 "not compared with that harness")
        # Condition 4 (c): what the plan prescribes ON THE GPU MACHINE must be something the files that go there can
        # do. Until the repair of 2026-12-07 it was the suite's selftest with --real-docker, which needs the public
        # part of the suite (not copied there) and, next to a live tests.json, the live ref folder (never copied).
        check("(c) The harness's own start-up check through the real docker on that machine" in flat_plan
              and "(c) The suite's own selftest through the real docker on that machine" not in flat_plan
              and "names the checkers, the generators and their libraries, the suites' selftests, the public sets and their "
                  "reference folders as never copied to the GPU machine" in flat_plan
              and "needs an exception to that rule" in flat_plan and "part R of the agentic selftest cannot run there" in flat_plan,
              "RUN_PLAN.md, section 6, condition 4 (c): the check prescribed on the GPU machine is not the harness's own "
              "start-up check, or the plan no longer says why the selftest's part R cannot run there")
        deploy = os.path.join(BENCH, "_staging_runners_v2", "DEPLOY.md")
        if os.path.isfile(deploy):
            dflat = " ".join(_read_any(deploy).split())
            check("Never copied there" in dflat and "the checkers, the generators and their libraries, the suites' selftests" in dflat
                  and "`v2\\<suite>\\tests_public.json`" in dflat and "`ref_public\\`" in dflat,
                  "RUN_PLAN.md says DEPLOY.md, section 1, keeps the checkers, generators, selftests and the public sets off the "
                  "GPU machine; DEPLOY.md no longer reads that way - condition 4 (c) and section 8, point 4, have to follow it")
        else:
            note("bench/_staging_runners_v2/DEPLOY.md is not there: the rule RUN_PLAN.md quotes from it was not compared")
        agentic_readme = os.path.join(HERE, "agentic", "README.md")
        if os.path.isfile(agentic_readme):
            aflat = " ".join(_read(agentic_readme).split())
            check("`python -B selftest.py --quick --real-docker python:3.12-slim` on that machine" not in aflat
                  and "the harness's own start-up check" in aflat and "part R runs in a folder without `tests.json`" in aflat,
                  "agentic/README.md, \"Isolation\", still prescribes the selftest's part R on the GPU machine, where its files "
                  "are not copied")
        # RUN_PLAN.md, section 5a: the name of the speed definition and its window are those of bench_speed.ps1
        speed = os.path.join(BENCH, "bench_speed.ps1")
        if os.path.isfile(speed):
            ssrc = _read_any(speed)
            name_ = re.search(r'(?m)^\$SpeedSet\s*=\s*"([^"]+)"', ssrc)
            window = re.search(r"(?m)^\$SpeedDecodeMin\s*=\s*(\d+);\s*\$SpeedDecodeMax\s*=\s*(\d+)", ssrc)
            check(name_ is not None and window is not None and ("The definition is named `%s` since" % name_.group(1)) in flat_plan
                  and ("counts when %s to %s tokens were generated and the engine reports that the token limit ended the generation"
                       % window.groups()) in flat_plan and '"ignore_eos"' in ssrc and "SPEED INCOMPLETE" in ssrc
                  and "its measurement ends `SPEED INCOMPLETE`" in flat_plan,
                  "RUN_PLAN.md, section 5a: the speed definition is not the one of bench_speed.ps1 (%s, %s tokens)"
                  % (name_.group(1) if name_ else "no name found", "%s to %s" % window.groups() if window else "no window found"))
        else:
            note("bench/bench_speed.ps1 is not there: what RUN_PLAN.md says about the speed definition was not compared with it")
        # the vendor cards: what the two documents say of bench/vendor_cards.json is said while the file is so
        cards_p = os.path.join(BENCH, "vendor_cards.json")
        if os.path.isfile(cards_p):
            try:
                cards = [c for c in json.loads(_read_any(cards_p)).get("cards", [])
                         if any(not str(n).lower().startswith("example.invalid/") for n in c.get("models", []))]
            except (ValueError, AttributeError):
                cards = None
            none_said = [w for w in ("No vendor card has been entered", "The file ships without an entry for a real model",
                                     "ships with one example entry that matches no model.", ": no model has an entry.",
                                     "No pool model has an entry at the time of writing") if w in flat_docs]
            if cards:
                missing = []
                for c in cards:
                    values = "(%s)" % ", ".join("%s %s" % (k, json.dumps(v)) for k, v in c.get("sampler", {}).items())
                    if not any(("`%s` %s" % (n, values)) in flat_plan for n in c.get("models", [])):
                        missing.append("%s %s" % (c.get("models"), values))
                # (until R3 this asked for "no row labelled `vendor_card` exists"; the main run of 2026-12-09 made such rows)
                _rflat = " ".join((_read(readme) if os.path.isfile(readme) else "").split())
                check(not none_said and not missing and "and entries for real models as their cards are read" in flat_docs
                      and "have rows of the main run labelled `vendor_card`" in _rflat
                      and "no row labelled `vendor_card` exists" not in _rflat,
                      "bench/vendor_cards.json holds %d entr%s for real models: the documents may not say that it holds none (%s), and "
                      "RUN_PLAN.md, section 3a, names each with the values of its card (not named so: %s)"
                      % (len(cards), "y" if len(cards) == 1 else "ies", none_said or "they do not", missing or "none"))
            else:
                check(cards is not None and "entries for three pool models" not in flat_plan,
                      "bench/vendor_cards.json holds no entry for a real model (or cannot be read); RUN_PLAN.md, section 3a, names three")
        else:
            note("bench/vendor_cards.json is not there: what the documents say about vendor cards was not compared with it")
    else:
        note("bench/bench_v2.ps1 is not there: what the documents say about the runner was not compared with it")
    hs = os.path.join(HERE, "agentic", "harness.py")
    if os.path.isfile(hs):
        hsrc = _read_any(hs)
        m = re.search(r'^DOCKER_IMAGE_DEFAULT = "([^"]+)"', hsrc, re.M)
        check(m is not None and ("`%s`" % m.group(1)) in docs, "the documents name another docker image than the harness's default (%s)"
              % (m.group(1) if m else "not found"))
        m = re.search(r"^DEFAULT_MAX_TOOL_CALLS = (\d+)", hsrc, re.M)
        limits = sorted(set(t.get("max_tool_calls") for t in json.loads(_read(os.path.join(HERE, "agentic", "tests.json")))["tests"]))
        check(limits == [20] and m is not None and m.group(1) == "20" and "limit of 20" in docs and "at most 20 tool calls" in docs,
              "the documents say the agentic limit is 20 tool calls; the tests file has %s" % limits)
        check(not re.search(r"harness \(?version 1\.\d|harness 1\.\d", docs), "the documents name a harness version; the harness has moved on before")
        # what the documents say the docker mode does: two modes, nothing downloaded, three refusals
        check(re.search(r'^ISOLATION_MODES = \("docker", "none"\)', hsrc, re.M) is not None,
              "the documents say the agentic harness offers docker and none; its ISOLATION_MODES reads otherwise")
        check('"--pull", "never"' in hsrc and "--pull never" in docs, "the documents say the harness starts containers with --pull never")
        # the flags of every container, as RUN_PLAN.md, section 6, condition 4 (c), gives them (fourth external review,
        # 3.7.3: three were added on 2026-12-08), and what the probe container is judged by
        r = subprocess.run([sys.executable, "-X", "utf8", "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import harness; "
                            "print(' '.join(harness.DOCKER_LIMITS)); print(harness.TMPFS_SIZE_MB)", os.path.dirname(hs)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        said = (r.stdout.strip().splitlines() + ["", ""])[:2]
        flat_plan_ = " ".join((_read(plan) if os.path.isfile(plan) else "").split())
        check(r.returncode == 0 and bool(said[0]) and ("the harness's flags - `%s` -" % said[0]) in flat_plan_
              and all(flag in said[0] for flag in ("--cap-drop ALL", "--security-opt no-new-privileges", "--tmpfs /tmp:size=%sm" % said[1]))
              and ("that `/tmp` holds at most %s MB, that the process can gain no new privileges and holds no Linux capability" % said[1]) in flat_plan_
              and all(w in hsrc for w in ("NoNewPrivs", "CapBnd", "statvfs")) and "been seen in no real container" in flat_plan_,
              "RUN_PLAN.md, section 6, condition 4 (c): the flags of a container are those of harness.DOCKER_LIMITS (%s), the probe "
              "is judged by the size of /tmp, NoNewPrivs and the capability set as well, and none of it has been seen in a real "
              "container" % (said[0] or r.stderr[-200:]))
        for said in ("no docker client", "the docker daemon does not answer", "is not on this machine"):
            check(said in hsrc, "the documents describe the harness's refusal %r; harness.py no longer has it" % said)
        ast = os.path.join(HERE, "agentic", "selftest.py")
        check("--real-docker" in docs and os.path.isfile(ast) and '"--real-docker"' in _read_any(ast),
              "the documents prescribe agentic/selftest.py --real-docker; that selftest has no such option")
        # the documents say the three labels are one arm for the harness too, and that it accepts a run
        # that sends a card's values under the label vendor_card: asked of the harness as bench_v2.ps1 asks
        # (its arguments are read; --samples 0 runs nothing, --isolation none executes nothing here)
        tmp = tempfile.mkdtemp(prefix="v2agg_card_")
        try:
            ask = [sys.executable, "-X", "utf8", "-B", hs, "--isolation", "none", "--accept-no-isolation",
                   "selftest_aggregate_v2.py: a question with --samples 0, nothing is run", "--base-url", "http://127.0.0.1:9/v1",
                   "--model", "example.invalid/a-model", "--public", "--out", os.path.join(tmp, "r.jsonl"), "--samples", "0",
                   "--sampling", "vendor", "--temperature", "0.7", "--top-p", "0.8",
                   "--meta", "sampling=vendor_card", "--meta", "sampling_label=vendor_card", "--meta", "top_k=not sent",
                   "--meta", "sampler_card_url=https://example.invalid/card", "--meta", "sampler_card_date=2026-12-07"]
            r = subprocess.run(ask, capture_output=True, text=True, encoding="utf-8", errors="replace")
            check(r.returncode == 0 and "sampling=vendor " in r.stdout and not os.path.exists(os.path.join(tmp, "r.jsonl")),
                  "the documents say the agentic harness accepts a run that sends a model card's values under the label "
                  "vendor_card; asked with --samples 0 it answers: exit %s, %s" % (r.returncode, (r.stderr or r.stdout)[-300:]))
            r = subprocess.run([a for a in ask if a not in ("--temperature", "0.7", "--top-p", "0.8")], capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            check(r.returncode == 1 and "carry no sampler field" in r.stderr, "... and refuses that label on a run that sends no "
                  "sampler field: exit %s, %s" % (r.returncode, r.stderr[-200:]))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        # The command RUN_PLAN.md gives for condition 4 (c) - the harness's start-up check on the GPU machine - is
        # taken from the plan and run in a folder that holds what goes to that machine and nothing else: harness.py
        # and a tests file (here the PUBLIC content under the live file's name; the live set is not copied about).
        # It must need no other file of the suite, send nothing and write nothing. Run with "--isolation none" in
        # place of "--isolation docker": the docker form would ask this machine's daemon and start a container.
        plan_now = _read(plan) if os.path.isfile(plan) else ""
        cmds = [ln.strip() for ln in plan_now.splitlines() if ln.startswith("    ") and "harness.py" in ln and "--samples 0" in ln]
        if check(len(cmds) == 1 and cmds[0].startswith("<python 3.10+> -B bench\\v2\\agentic\\harness.py ") and " --isolation docker " in cmds[0],
                 "RUN_PLAN.md gives one command for condition 4 (c): the harness with --isolation docker and --samples 0: %s" % cmds):
            tmp = tempfile.mkdtemp(prefix="v2agg_startup_")
            try:
                there = os.path.join(tmp, "bench", "v2", "agentic")
                os.makedirs(there)
                shutil.copyfile(hs, os.path.join(there, "harness.py"))
                shutil.copyfile(os.path.join(HERE, "agentic", "tests_public.json"), os.path.join(there, "tests.json"))
                words = cmds[0].split()[cmds[0].split().index("-B") + 2:]
                at = words.index("--isolation")
                words[at:at + 2] = ["--isolation", "none", "--accept-no-isolation", "selftest_aggregate_v2.py: --samples 0, nothing is run"]
                r = subprocess.run([sys.executable, "-X", "utf8", "-B", os.path.join(there, "harness.py")] + words, cwd=tmp,
                                   capture_output=True, text=True, encoding="utf-8", errors="replace")
                left = sorted(os.path.relpath(os.path.join(d, f), tmp).replace(os.sep, "/") for d, _, fs in os.walk(tmp) for f in fs)
                check(r.returncode == 0 and "\nisolation: none - accepted by: " in r.stdout and "samples=0" in r.stdout
                      and left == ["bench/v2/agentic/harness.py", "bench/v2/agentic/tests.json"],
                      "the command of RUN_PLAN.md, condition 4 (c), in a folder that holds harness.py and tests.json only (with "
                      "--isolation none): exit %s, files afterwards %s\n%s" % (r.returncode, left, (r.stderr or r.stdout)[-300:]))
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        check("def preflight" in hsrc and "the probe container took %.1f s from start to end" in hsrc and 'print("isolation: %s" % iso.describe()' in hsrc,
              "RUN_PLAN.md says the harness's start-up check runs a probe container and prints how long it took in its "
              "'isolation:' line; harness.py no longer reads that way")
        check("The three labels are ONE arm" in " ".join(docs.split()) and "VENDOR_CARD_UNSUPPORTED" in docs and '"vendor_card"' in hsrc,
              "the documents say the three labels are one arm for the agentic harness too; harness.py does not know vendor_card")
    return sizes


def _unfinished_variants(row, budget):
    return {
        "cap": dict(row, eval_count=budget),
        "length": dict(row, done_reason="length"),
        "aborted": dict(row, eval_count=None, done_reason=None),
    }


def part_real_checkers():
    section("the five checkers of bench/v2 behind aggregate.py's adapters (public sets)")
    suites, rows, expect = {}, {}, {}
    refs = {}
    # ---- reasoning, text: the whole suite ----
    for name in ("reasoning", "text"):
        try:
            suites[name] = A.load_v2_suite(name, public=True)
        except A.InputError as e:
            check(False, "suite %s cannot be loaded: %s" % (name, e))
            continue
    if "reasoning" in suites:
        answers = json.loads(_read(os.path.join(HERE, "reasoning", "ref_public", "answers.json")))["answers"]
        for t in suites["reasoning"].tests:
            v = answers[t["id"]]
            refs[("reasoning", t["id"])] = "Working it through step by step.\n\nFinal answer: %s" % (
                "%s/%s" % tuple(v) if isinstance(v, (list, tuple)) else v)
    if "text" in suites:
        for t in suites["text"].tests:
            refs[("text", t["id"])] = _read(os.path.join(HERE, "text", "ref_public", t["id"] + ".ref.txt")).rstrip("\n")
    # ---- coding, long-context code: one task of every verify type (their answers are executed) ----
    picked = {}
    for name in ("coding", "longctx_code"):
        try:
            suites[name] = A.load_v2_suite(name, public=True)
        except A.InputError as e:
            check(False, "suite %s cannot be loaded: %s" % (name, e))
            continue
        seen = {}
        for t in suites[name].tests:
            seen.setdefault(t["verify_type"], t)
        picked[name] = list(seen.values())
        for t in picked[name]:
            folder = os.path.join(HERE, name, "ref_public")
            if name == "coding":
                ext = {"sqlite": ".sql", "project": ".md"}.get(t["verify_type"], ".py")
                text = _read(os.path.join(folder, t["id"] + ext))
                if t["verify_type"] != "project":
                    text = "```%s\n%s\n```\n" % ("sql" if t["verify_type"] == "sqlite" else "python", text.rstrip("\n"))
            elif t["verify_type"] == "exact_int":
                text = _read(os.path.join(folder, t["id"] + ".txt"))
            else:
                text = "```python\n%s\n```\n" % _read(os.path.join(folder, t["id"] + ".py")).rstrip("\n")
            refs[(name, t["id"])] = text
    # ---- agentic: recorded verdicts (--agentic-trust; nothing is executed) ----
    try:
        suites["agentic"] = A.load_v2_suite("agentic", public=True, agentic={"mode": "trust"})
    except A.InputError as e:
        check(False, "suite agentic cannot be loaded: %s" % e)
    try:
        A.load_v2_suite("agentic", public=True, agentic=None)
        check(False, "the agentic suite was loaded without being told where a replay may execute")
    except A.InputError as e:
        check("--agentic-trust" in str(e), "the refusal names the three ways: %s" % str(e)[:80])

    def single_turn_row(suite, t, model, sample, response, **kw):
        row = {"tier": "v2_" + suite.name, "model": model, "test_id": t["id"], "sample": sample, "ok_http": True,
               "tok_s": 50.0, "eval_count": 900, "total_s": 18.0, "done_reason": "stop", "sampling": "vendor_declared",
               "response": response,
               "meta": {"engine": "ollama", "num_predict": t["budget_tokens"], "num_ctx": t["num_ctx"],
                        "tests_seed": suite.header.get("seed"), "sampling": "vendor_declared", "prompt_tokens": 400}}
        row.update(kw)
        return row

    for name in ("coding", "reasoning", "text", "longctx_code"):
        if name not in suites:
            continue
        s = suites[name]
        tests = picked.get(name) or [t for t in s.tests if not t.get("annulled")]
        rs = []
        for i, t in enumerate(tests):
            ref = refs[(name, t["id"])]
            for k in (1, 2, 3):
                rs.append(single_turn_row(s, t, "reference", k, ref))
                rs.append(single_turn_row(s, t, "silent", k, "I am not able to answer this."))
                # "two-of-three": sample 3 of every task is an unfinished generation of a kind that rotates
                kind = ("cap", "length", "aborted")[i % 3]
                base = single_turn_row(s, t, "two-of-three", k, ref)
                rs.append(_unfinished_variants(base, t["budget_tokens"])[kind] if k == 3 else base)
                expect[(name, t["id"])] = kind
        rows[name] = rs
    if "agentic" in suites:
        s = suites["agentic"]
        harness = sys.modules["v2_checker_agentic"].harness
        rs = []
        for i, t in enumerate(s.tests):
            for k in (1, 2, 3):
                def run(model, passed, ended="final_answer", tokens=5200, calls=7):
                    return {"tier": "agentic", "model": model, "test_id": t["id"], "sample": k, "ok_http": True, "tok_s": 60.0,
                            "eval_count": tokens, "total_s": 95.0, "passed": passed, "response": "Done.",
                            "meta": {"engine": "ollama", "harness": harness.HARNESS_VERSION, "max_tokens": t["budget_tokens"],
                                     "num_ctx": t["num_ctx"], "max_tool_calls": t["max_tool_calls"], "sampling": "vendor_declared",
                                     "ended_by": ended, "done_reason": "stop", "tool_calls": calls,
                                     "hidden": {"passed": passed, "reason": "recorded by the harness"},
                                     "final_files": {"a.py": "x = 1\n"}, "deleted_files": [], "instance": harness.instance_id(t),
                                     "instance_set": "public", "seed": PUBLIC_SEED}}
                rs.append(run("reference", True))
                rs.append(run("silent", False, calls=20))
                kind = ("cap", "length", "aborted", "wall_clock")[i % 4]
                if k == 3:
                    cut = run("two-of-three", True)
                    if kind == "cap":
                        cut["eval_count"] = t["budget_tokens"]
                        cut["meta"]["ended_by"] = "token_budget"
                    else:
                        cut["meta"]["ended_by"] = {"length": "length_cut", "aborted": "engine_abort", "wall_clock": "wall_clock_cut"}[kind]
                    rs.append(cut)
                else:
                    rs.append(run("two-of-three", True))
                expect[("agentic", t["id"])] = kind
        rows["agentic"] = rs
    order = [n for n in A.SUITE_ORDER if n in suites]
    scored, _, _ = A.score_all([suites[n] for n in order], rows)
    for name in order:
        s = suites[name]
        per = scored[name]
        tests = picked.get(name) or [t for t in s.tests if not t.get("annulled")]
        bad_ref = [t["id"] for t in tests if per["reference"]["cells"][t["id"]]["p"] != 1.0]
        check(not bad_ref, "%s: the public reference answer does not pass through the adapter: %s%s" % (
            name, bad_ref[:5], (" - " + per["reference"]["cells"][bad_ref[0]]["samples"][0]["reason"][:160]) if bad_ref else ""))
        bad_silent = [t["id"] for t in tests if per["silent"]["cells"][t["id"]]["p"] != 0.0]
        check(not bad_silent, "%s: an answer that says nothing passes: %s" % (name, bad_silent[:5]))
        for t in tests:
            cell = per["two-of-three"]["cells"][t["id"]]
            kind = expect[(name, t["id"])]
            last = cell["samples"][2]
            check(abs(cell["p"] - 2 / 3.0) < 1e-12 and cell["k"] == 3, "%s %s: an unfinished third sample must give 2/3, got %.3f" % (name, t["id"], cell["p"]))
            check(last["kind"] == kind and not last["ok"], "%s %s: unfinished kind %r, the adapter says %r (ok %s)" % (name, t["id"], kind, last["kind"], last["ok"]))
            check("unfinished" in last["reason"].lower(), "%s %s: the reason does not say unfinished: %s" % (name, t["id"], last["reason"][:120]))
            check(all(x["kind"] is None for x in cell["samples"][:2]), "%s %s: a finished generation has a stop kind" % (name, t["id"]))
        # the suite's own score() must give the same cell scores
        mod = sys.modules["v2_checker_" + name]
        try:
            if name == "agentic":
                theirs = mod.score(s.tests, rows[name], replay=False, arm=None)
            else:
                theirs = mod.score(s.by_id, rows[name])
            cells = theirs[0] if isinstance(theirs, tuple) else theirs
            differ = [(m, t["id"]) for m in ("reference", "silent", "two-of-three") for t in tests
                      if abs(cells[m][t["id"]]["frac"] - per[m]["cells"][t["id"]]["p"]) > 1e-12]
        except Exception as e:                   # the shape of score() is the suite's business
            note("%s: checker.score() could not be read as this selftest expects (%s: %s) - cell scores not cross-checked"
                 % (name, type(e).__name__, str(e)[:100]))
        else:
            check(not differ, "%s: aggregate.py and the suite's own score() disagree on %s" % (name, differ[:5]))
    # ---- a damaged row: its cell is an error in every one of the five suites, here and in the suite's own score() ----
    # (Until the integration of 2026-12-07 only the reasoning and text checkers knew such a row; the other
    # three graded it as a finished generation, and this program counted what any of them answered as a sample.)
    for name in order:
        s = suites[name]
        mod = sys.modules["v2_checker_" + name]
        tests = picked.get(name) or [t for t in s.tests if not t.get("annulled")]
        first = tests[0]["id"]
        hurt = [dict(r, eval_count="48,000") if (r["test_id"], r["sample"]) == (first, 2) else r
                for r in rows[name] if r["model"] == "reference"]
        bad_row = next(r for r in hurt if r["eval_count"] == "48,000")
        ok, why = s.grade(s.by_id[first], s.view(bad_row))
        check(callable(getattr(mod, "damaged", None)) and bool(mod.damaged(bad_row)) and s.damaged(bad_row) == mod.damaged(bad_row)
              and not ok and why == "damaged row: eval_count '48,000' is not a whole number - whether the generation finished cannot be told",
              "%s: the checker fails a row whose token count is not a whole number by name, in the words all five share: %s"
              % (name, why[:120]))
        per = A.score_suite(s, hurt)["reference"]
        check("a row of the cell is damaged (eval_count '48,000' is not a whole number)" in per["errors"].get(first, "")
              and first not in per["cells"] and len(per["cells"]) == len(tests) - 1,
              "%s: aggregate.py does not score a cell that holds a damaged row - it is an error, not a sample: %s"
              % (name, per["errors"] or sorted(per["cells"])[:3]))
        table = A.build_table([s], {name: hurt})
        check(not table["models"][0]["ranked"] and A.problems(table) and "cannot be scored" in " ".join(table["models"][0]["why_unranked"]),
              "%s: the model with that cell has no place, and the exit code says that something was not scored" % name)
        try:
            if name == "agentic":
                errs = {}
                cells = mod.score(s.tests, hurt, replay=False, arm=None, errors=errs)
                listed = "damaged" in errs.get("reference", {}).get(first, "")
            else:
                cells, errs = mod.score(s.by_id, hurt)
                if isinstance(errs, dict):               # reasoning, text: {model: {test id: message}}
                    listed = "damaged" in errs.get("reference", {}).get(first, "")
                else:                                    # coding, long-context code: [(model, test id, message)]
                    listed = any(m == "reference" and t == first and "damaged" in msg for m, t, msg in errs)
            listed = listed and first not in cells.get("reference", {})
        except Exception as e:                           # the shape of score() is the suite's business
            note("%s: checker.score() could not be read as this selftest expects (%s: %s) - the damaged cell was not cross-checked"
                 % (name, type(e).__name__, str(e)[:100]))
        else:
            check(listed, "%s: the suite's own score() lists that cell as an error too, and does not score it" % name)
    # ---- ... and the same for a row recorded under a budget that is not positive (-1, an engine's "no limit"):
    # a damaged row in each suite's own grade_one() and score(), by the name all five share, and an error cell
    # here. (Until 2026-12-08 three checkers took -1 for the budget and two fell back to the budget of the
    # test - fourth external review, 3.4.)
    for name in order:
        s = suites[name]
        mod = sys.modules["v2_checker_" + name]
        tests = picked.get(name) or [t for t in s.tests if not t.get("annulled")]
        first = tests[0]["id"]
        key = "max_tokens" if name == "agentic" else "num_predict"
        said = "meta.%s -1 is not a positive budget" % key
        hurt = [dict(r, meta=dict(r["meta"], **{key: -1})) if (r["test_id"], r["sample"]) == (first, 2) else r
                for r in rows[name] if r["model"] == "reference"]
        bad_row = next(r for r in hurt if r["meta"].get(key) == -1)
        ok, why = s.grade(s.by_id[first], s.view(bad_row))
        check(mod.damaged(bad_row) == said and not ok and why.startswith("damaged row: " + said),
              "%s: the checker fails the reference answer in a row recorded under budget -1 by name (damaged row: %s ...): %s"
              % (name, said, why[:160]))
        per = A.score_suite(s, hurt)["reference"]
        check(per["errors"].get(first) == "a row of the cell is damaged (%s)" % said and first not in per["cells"]
              and len(per["cells"]) == len(tests) - 1 and not per["conditions"],
              "%s: aggregate.py does not score the cell of a row recorded under budget -1: %s" % (name, per["errors"] or sorted(per["cells"])[:3]))
        try:
            if name == "agentic":
                errs = {}
                cells = mod.score(s.tests, hurt, replay=False, arm=None, errors=errs)
                listed = said in errs.get("reference", {}).get(first, "")
            else:
                cells, errs = mod.score(s.by_id, hurt)
                if isinstance(errs, dict):               # reasoning, text: {model: {test id: message}}
                    listed = said in errs.get("reference", {}).get(first, "")
                else:                                    # coding, long-context code: [(model, test id, message)]
                    listed = any(m == "reference" and t == first and said in msg for m, t, msg in errs)
            listed = listed and first not in cells.get("reference", {})
        except Exception as e:                           # the shape of score() is the suite's business
            note("%s: checker.score() could not be read as this selftest expects (%s: %s) - the cell of the row under budget -1 "
                 "was not cross-checked" % (name, type(e).__name__, str(e)[:100]))
        else:
            check(listed, "%s: the suite's own score() lists the cell of a row recorded under budget -1 as an error too, and does "
                  "not score it" % name)
    # ---- rows of another instance set: every checker has its own refusal (README.md, "Seeds") ----
    for name in order:
        s = suites[name]
        mod = sys.modules["v2_checker_" + name]
        mine = [r for r in rows[name] if r["model"] == "reference"]
        other = [dict(r, meta=dict(r["meta"], tests_seed="live-0123456789ab")) for r in mine]
        if name == "agentic":
            said = [mod.no_verdict(s.by_id[r["test_id"]], r, replay=False) for r in other]
            check(all(w and "another instance set" in w and "live-0123456789ab" in w for w in said)
                  and not any(mod.no_verdict(s.by_id[r["test_id"]], r, replay=False) for r in mine),
                  "agentic: a row whose meta.tests_seed names another set has no verdict in the suite's checker: %s" % (said[:1],))
        else:
            doc = {"seed": s.header.get("seed"), "tests": s.tests}
            check(mod.rows_of_another_set(doc, other + mine) == {"live-0123456789ab": len(other)} and mod.rows_of_another_set(doc, mine) == {},
                  "%s: the suite's checker counts the rows stamped with another set (rows_of_another_set): %s"
                  % (name, mod.rows_of_another_set(doc, other + mine)))
        m = A.build_table([s], {name: other})["models"][0]
        check(not m["ranked"] and "another instance set" in " | ".join(m["why_unranked"]) and "live-0123456789ab" in " | ".join(m["why_unranked"]),
              "%s: aggregate.py does not score rows stamped with another live set: %s" % (name, " | ".join(m["why_unranked"])[:200]))
    # ---- rows that do not say which instance set or which limits they belong to, on the real suites ----
    def judged(suite, rs):
        t = A.build_table([suite], {suite.name: rs})
        m = t["models"][0]
        return m, " | ".join(m["why_unranked"]), A.problems(t)
    if "reasoning" in suites:
        s = suites["reasoning"]
        ref = [r for r in rows["reasoning"] if r["model"] == "reference"]
        m, why, bad = judged(s, ref)
        check(m["ranked"] and m["I"] == 1.0 and not bad, "reasoning: the reference rows of the public set are ranked on the public tests file")
        m, why, bad = judged(s, [without(r, "tests_seed") for r in ref])
        check(not m["ranked"] and "instance set not recorded" in why and bad and m["suites"]["reasoning"]["attempted"] == 0,
              "reasoning: rows without meta.tests_seed were scored (ranked %s): %s" % (m["ranked"], why[:200]))
        try:
            live = A.load_v2_suite("reasoning")
            m, why, bad = judged(live, [without(r, "tests_seed") for r in ref])
            check(not m["ranked"] and "instance set not recorded" in why and bad,
                  "reasoning: public rows without a stamp were scored against the LIVE tests file (ranked %s)" % m["ranked"])
            m, why, bad = judged(live, ref)
            check(not m["ranked"] and "another instance set" in why and bad, "reasoning: public rows against the live tests file: %s" % why[:200])
        except A.InputError as e:
            check(False, "the live reasoning suite cannot be loaded: %s" % e)
    if "agentic" in suites:
        s = suites["agentic"]
        ref = [r for r in rows["agentic"] if r["model"] == "reference"]

        def change(tokens=None, **meta):
            out = []
            for r in ref:
                mm = dict(r["meta"])
                mm.update(meta)
                r2 = dict(r, meta=dict((k, v) for k, v in mm.items() if v is not DROP))
                if tokens is not None:
                    r2["eval_count"] = tokens
                out.append(r2)
            return out
        m, why, bad = judged(s, ref)
        check(m["ranked"] and m["I"] == 1.0 and not bad, "agentic: the reference runs are ranked (%s)" % why[:200])
        budget, limit = s.tests[0]["budget_tokens"], s.tests[0]["max_tool_calls"]
        for label, rs, text in (
                ("no meta.instance", change(instance=DROP), "instance set not recorded"),
                ("another meta.instance", change(instance="0123456789abcdef"), "another instance of the task"),
                ("limit written as text, more calls used", change(max_tool_calls=str(limit + 5), tool_calls=limit + 3),
                 "tool-call limit %d, the suite's is %d" % (limit + 5, limit)),
                ("limit written as a float", change(max_tool_calls=float(limit + 5), tool_calls=limit + 3),
                 "tool-call limit %d, the suite's is %d" % (limit + 5, limit)),
                ("no limit recorded, more calls used than the suite allows", change(max_tool_calls=DROP, tool_calls=limit + 3),
                 "%d tool calls used, the suite's limit is %d" % (limit + 3, limit)),
                ("neither a limit nor the calls recorded", change(max_tool_calls=DROP, tool_calls=DROP),
                 "neither a tool-call limit nor the tool calls used are recorded (the suite's limit is %d)" % limit),
                ("another budget", change(max_tokens=2 * budget), "token budget %d, the suite's is %d" % (2 * budget, budget))):
            m, why, bad = judged(s, rs)
            check(not m["ranked"] and m["I"] is None and text in why, "agentic, %s: ranked %s, %s" % (label, m["ranked"], why[:240]))
        # A run that names NO token budget is held to the budget of its test by the suite's own
        # stop_kind(row, test): every such sample is an unfinished generation, a failed sample of a
        # ranked model - in the suite's checker and here alike. (Until 2026-12-07 the suite's checker
        # passed such a run, having no test to fall back on, and this program unranked the model.)
        mod = sys.modules["v2_checker_agentic"]
        spent = change(tokens=budget + 8000, max_tokens=DROP)
        m, why, bad = judged(s, spent)
        v = m["suites"]["agentic"]
        check(m["ranked"] and m["I"] == 0.0 and not bad and v["unfinished"] == {"cap": len(spent)} and "names no token budget" not in why,
              "agentic, no budget named and more tokens generated than the suite's budget: ranked %s, I %s, unfinished %s, %s"
              % (m["ranked"], m["I"], v["unfinished"], why[:200]))
        own_cells = mod.score(s.tests, spent, replay=False, arm=None)["reference"]
        check(all(c["frac"] == 0.0 and c["unfinished"] == ["cap"] * 3 for c in own_cells.values()) and len(own_cells) == len(s.tests),
              "agentic: ... and the suite's own score() gives the same cells - 0/3, cut at the budget (the two agree on a run "
              "that names no budget): %s" % dict((t, (c["frac"], c["unfinished"])) for t, c in own_cells.items()))
        m, why, bad = judged(s, change(tokens=budget - 1, max_tokens=DROP))
        check(m["ranked"] and m["I"] == 1.0 and not m["suites"]["agentic"]["unfinished"],
              "agentic, no budget named and one token below the suite's budget: a finished run (%s)" % why[:200])
        # A scored run without a verdict in the way that was asked for (--agentic-trust: no recorded
        # verdict) is not scored. (Until 2026-12-07 the checker's "NO VERDICT" answer was counted here as
        # a failed sample: the model stayed ranked, on a verdict nobody gave.)
        first = s.tests[0]["id"]
        blank = [dict(r, meta=dict((k, x) for k, x in r["meta"].items() if k != "hidden")) if (r["test_id"], r["sample"]) == (first, 2) else r
                 for r in ref]
        m, why, bad = judged(s, blank)
        check(not m["ranked"] and bad and "1 of its 3 scored sample(s) have no verdict and are not scored - sample 2" in why
              and "no recorded verdict" in why and m["suites"]["agentic"]["attempted"] == len(s.tests) - 1,
              "agentic, a run without a recorded verdict under --agentic-trust: its cell is not scored (ranked %s): %s"
              % (m["ranked"], why[:260]))
        errs = {}
        own_cells = mod.score(s.tests, blank, replay=False, arm=None, errors=errs)
        check("have no verdict" in errs.get("reference", {}).get(first, "") and first not in own_cells.get("reference", {}),
              "agentic: ... and the suite's own score() does not score that cell either: %s" % errs)
        # THE GATE'S RULE "stops" AND EVERY ENDING THE HARNESS RECORDS (check of 2026-12-09), on the real suite with the
        # harness's own stop_kind. A run whose time limit passed BETWEEN two turns (meta.ended_by "wall_clock") has no
        # kind of unfinished generation and is graded on its files; the rule as first written read the kinds only,
        # and a pilot in which every agentic run ended that way was OK. It is one more stop of the rule, listed as
        # "time_limit". The other endings: the model's own (final_answer, empty_turn) and the call limit are no
        # stops; token_budget and length_cut have their own rules; engine_abort and wall_clock_cut were counted
        # from the start; http_error and isolation_error are rows without an answer ("incomplete").
        n_ref, seen = len(ref), {}
        for ending in ("final_answer", "empty_turn", "tool_call_limit", "wall_clock", "token_budget", "length_cut", "engine_abort",
                       "wall_clock_cut"):
            gate = P.check([s], {"agentic": change(ended_by=ending)}, min_models=1)["agentic"]
            seen[ending] = (gate["other_stops"]["kinds"], gate["models"]["reference"]["unfinished"],
                            gate["models"]["reference"]["runs_ended_at_time_limit"], gate["other_stops"]["exceeded"])
        check(seen == {"final_answer": ({}, {}, 0, False), "empty_turn": ({}, {}, 0, False), "tool_call_limit": ({}, {}, 0, False),
                       "wall_clock": ({"time_limit": n_ref}, {}, n_ref, True),
                       "token_budget": ({}, {"cap": n_ref}, 0, False), "length_cut": ({}, {"length": n_ref}, 0, False),
                       "engine_abort": ({"aborted": n_ref}, {"aborted": n_ref}, 0, True),
                       "wall_clock_cut": ({"wall_clock": n_ref}, {"wall_clock": n_ref}, 0, True)},
              "agentic, the gate's rule on stops for each ending of a scored run (what the rule counts, the kinds of unfinished "
              "generation, the runs at their time limit, whether the rule is exceeded): %s" % seen)
        gate = P.check([s], {"agentic": change(ended_by="wall_clock")}, min_models=1)["agentic"]
        check(any(r.startswith("stops: %d of the %d generation(s) of the suite (100.0%%) were cut by the wall clock or aborted by the engine, "
                               "or are runs that ended at their time limit between two turns (time_limit %d) - " % (n_ref, n_ref, n_ref))
                  and ("They are - reference: %s (time_limit) x3, " % first) in r for r in gate["reasons"])
              and gate["models"]["reference"]["pass_rate"] == 1.0 and gate["budget_counts"]["honest"] == n_ref,
              "agentic: a pilot in which EVERY run ended at its time limit between two turns is NOT OK by the rule on stops (until "
              "the check of 2026-12-09 it was OK); the runs keep their verdicts and stay in the counts of the budget rule: %s"
              % [r[:260] for r in gate["reasons"]])
        for ending in ("http_error", "isolation_error"):
            lost = [dict(r, ok_http=False, response="ERROR: timeout before the first response (3600 s)", eval_count=0, passed=False,
                         meta=dict(r["meta"], ended_by=ending)) for r in ref]
            gate = P.check([s], {"agentic": lost}, min_models=1)["agentic"]
            check(gate["other_stops"]["n"] == 0 and any(r.startswith("incomplete: %d of the %d generation(s) of reference hold no answer "
                                                                     "because the stand failed" % (n_ref, n_ref)) for r in gate["reasons"]),
                  "agentic: runs that ended as %s are rows without an answer - \"incomplete\", and no stop of the rule on stops: %s"
                  % (ending, [r[:160] for r in gate["reasons"]]))
        # ... and those ten are every ending the harness can write (if this fails, the harness has a new one: decide what
        # the gate does with it, and say so in the head of pilot_check.py and in README.md)
        hsrc = _read_any(os.path.join(HERE, "agentic", "harness.py"))
        written = set(w for line in re.findall(r"(?m)^\s+ended(?:, \w+)* = (?!meta\.get)(.*)$", hsrc) for w in re.findall(r'"([a-z_]+)"', line))
        check(written == {"final_answer", "empty_turn", "tool_call_limit", "token_budget", "length_cut", "engine_abort", "wall_clock_cut",
                          "wall_clock", "http_error", "isolation_error"}
              and mod.harness.UNFINISHED_ENDINGS == {"token_budget": "cap", "length_cut": "length", "engine_abort": "aborted",
                                                     "wall_clock_cut": "wall_clock"}
              and re.search(r'(?m)^\s+ended = "wall_clock"$', hsrc) is not None and P.TIME_LIMIT_ENDING == "wall_clock"
              and 'ok_http = ended not in ("http_error", "isolation_error")' in hsrc,
              "agentic/harness.py records other endings of a run than the ten the gate's rule on stops was decided for, or names "
              "them otherwise: %s" % sorted(written))
        try:
            replay = A.load_v2_suite("agentic", public=True, agentic={
                "mode": "none", "accepted_by": "selftest_aggregate_v2.py: the suite is only loaded here, nothing is graded with it"})
            check(replay.grading != s.grading and "replayed|none" in replay.grading and s.grading.endswith("|recorded")
                  and "hidden tests replayed; isolation: none" in replay.source and "nothing executed" in s.source,
                  "agentic: recorded verdicts and a replay are two ways of grading: %r / %r" % (s.grading, replay.grading))
            # what has no verdict depends on the way that was asked for: a run without its files cannot be
            # replayed, and its recorded verdict is taken under --agentic-trust (nothing is executed here:
            # the question is asked before any grading)
            no_files = dict(ref[0], meta=dict((k, x) for k, x in ref[0]["meta"].items() if k != "final_files"))
            t0 = s.by_id[no_files["test_id"]]
            check(replay.unscored(t0, no_files) and "final_files" in replay.unscored(t0, no_files) and s.unscored(t0, no_files) is None
                  and replay.unscored(t0, ref[0]) is None,
                  "agentic: a run without final_files has no verdict when a replay is asked for, and has its recorded one under "
                  "--agentic-trust: %r / %r" % (replay.unscored(t0, no_files), s.unscored(t0, no_files)))
        except A.InputError as e:
            check(False, "the agentic suite cannot be loaded for a replay without isolation: %s" % e)
    # a tests file that names no seed cannot tell its rows from another set's
    tmp = tempfile.mkdtemp(prefix="v2agg_noseed_")
    try:
        doc = json.loads(_read(os.path.join(HERE, "text", "tests_public.json")))
        doc.pop("seed", None)
        path = os.path.join(tmp, "tests_noseed.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f)
        try:
            A.load_v2_suite("text", tests_file=path)
            check(False, "a tests file without a seed entry was accepted")
        except A.InputError as e:
            check("names no seed entry" in str(e), "a tests file without a seed entry: %s" % e)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return suites, rows, picked


def part_cli(suites, rows, picked):
    section("the command lines, on the public sets")
    tmp = tempfile.mkdtemp(prefix="v2agg_cli_")
    try:
        for name, rs in rows.items():
            with open(os.path.join(tmp, "results_v2_%s.jsonl" % name), "w", encoding="utf-8", newline="\n") as f:
                for r in rs:
                    f.write(json.dumps(r) + "\n")
        py = sys.executable
        base = [py, "-X", "utf8", "-B", os.path.join(HERE, "aggregate.py"), "--public", "--dir", tmp, "--out-dir", os.path.join(tmp, "out")]
        r = subprocess.run(base + ["--suites", "reasoning,text"], capture_output=True, text=True, encoding="utf-8")
        check(r.returncode == 0, "aggregate.py --suites reasoning,text: exit code %s\n%s" % (r.returncode, r.stderr[-600:]))
        doc = None
        if os.path.isfile(os.path.join(tmp, "out", "v2_table.json")):
            doc = json.loads(_read(os.path.join(tmp, "out", "v2_table.json")))
        if check(doc is not None, "v2_table.json was not written"):
            m = dict((x["model"], x) for x in doc["models"])
            check(abs(m["reference"]["I"] - 1.0) < 1e-12 and m["reference"]["league"] == 1 and m["silent"]["I"] == 0.0
                  and abs(m["two-of-three"]["I"] - 2 / 3.0) < 1e-12, "I of the three constructed models: %s"
                  % dict((k, v["I"]) for k, v in m.items()))
            check(m["silent"]["league"] > 1 and m["two-of-three"]["league"] > 1, "leagues on the public sets: %s" % dict((k, v["league"]) for k, v in m.items()))
            check(doc["scoring_rules"] == A.scoring_rules_version(), "the JSON names the scoring rules of bench/scoring.py")
            check(abs(doc["weights"]["reasoning"] - 0.25 / 0.45) < 1e-12 and abs(doc["weights"]["text"] - 0.20 / 0.45) < 1e-12
                  and doc["default_weights"] and doc["equal_weights"] == {"reasoning": 0.5, "text": 0.5}
                  and doc["stage_two"]["needs_k"] == ["reference"],
                  "weights (the headline weights of the two suites, scaled to sum to 1) and stage two of the two-suite table: %s" % doc["weights"])
            check(abs(m["two-of-three"]["I_equal"] - 2 / 3.0) < 1e-12 and m["reference"]["I_equal"] == 1.0
                  and "(the default weights of these suites, scaled to sum to 1)." in r.stdout and "| I at equal weights |" in r.stdout,
                  "the two-suite table carries and prints the index at equal weights")
            check(m["reference"]["sampling"] == ["vendor_declared"] and m["two-of-three"]["suites"]["text"]["unfinished"], "the JSON carries labels and unfinished kinds")
        check(os.path.isfile(os.path.join(tmp, "out", "v2_table.md")) and "| 1 | reference | 3 | 1.000 |" in r.stdout, "the markdown table is printed and written")
        # a table over fewer than the five suites says so, in the printout and in the JSON
        check("NOTE: this table covers 2 of the 5 suites of Benchmark v2.0; left out: coding, longctx_code, agentic." in r.stdout
              and doc is not None and doc.get("suites_left_out") == ["coding", "longctx_code", "agentic"],
              "a table over two suites does not say which three were left out: %s" % (doc or {}).get("suites_left_out"))
        first = _read(os.path.join(tmp, "out", "v2_table.json")) if doc is not None else ""
        r2 = subprocess.run(base + ["--suites", "reasoning,text"], capture_output=True, text=True, encoding="utf-8")
        check(r2.returncode == 0 and _read(os.path.join(tmp, "out", "v2_table.json")) == first, "a second run writes a different v2_table.json")
        # all five suites: coding and long-context code hold one task per verify type -> incomplete -> unranked
        r = subprocess.run(base + ["--agentic-trust"], capture_output=True, text=True, encoding="utf-8")
        check(r.returncode == 0 and "| unranked | reference |" in r.stdout and "coding incomplete" in r.stdout,
              "five suites with an incomplete coding run: exit %s, unranked expected\n%s" % (r.returncode, (r.stdout + r.stderr)[-500:]))
        full = json.loads(_read(os.path.join(tmp, "out", "v2_table.json"))) if r.returncode == 0 else {}
        check("NOTE: this table covers" not in r.stdout and full.get("suites_left_out") == [],
              "a table over all five suites must not say that suites were left out: %s" % full.get("suites_left_out"))
        r = subprocess.run(base, capture_output=True, text=True, encoding="utf-8")
        check(r.returncode == 2 and "--agentic-trust" in r.stderr, "an agentic file without --agentic-trust / --agentic-isolation must be refused (exit %s)" % r.returncode)
        r = subprocess.run(base + ["--suites", "reasoning,text", "--compare", "reference", "two-of-three", "--no-write"],
                           capture_output=True, text=True, encoding="utf-8")
        check(r.returncode == 0 and "**reference minus two-of-three**" in r.stdout, "--compare prints the paired difference")
        # rows of the public sets against the live tests files: refused, exit code 1
        r = subprocess.run([py, "-X", "utf8", "-B", os.path.join(HERE, "aggregate.py"), "--dir", tmp, "--no-write", "--suites", "reasoning,text"],
                           capture_output=True, text=True, encoding="utf-8")
        check(r.returncode == 1 and "another instance set" in r.stdout, "public rows against the live tests file: exit %s" % r.returncode)
        # pilot_check on the same files: the reference model is a ceiling, the silent one a floor
        r = subprocess.run([py, "-X", "utf8", "-B", os.path.join(HERE, "pilot_check.py"), "--public", "--dir", tmp, "--suites", "reasoning,text",
                            "--json", os.path.join(tmp, "pilot.json")], capture_output=True, text=True, encoding="utf-8")
        check(r.returncode == 1 and "reasoning: NOT OK - " in r.stdout and "ceiling: reference scores 100.0%" in r.stdout
              and "floor: silent scores 0%" in r.stdout, "pilot_check.py on the public sets: exit %s\n%s" % (r.returncode, (r.stdout + r.stderr)[-700:]))
        check(os.path.isfile(os.path.join(tmp, "pilot.json")), "pilot_check.py --json wrote nothing")
        check("  graded by: bench/v2/reasoning/checker.py\n" in r.stdout and "  graded by: bench/v2/text/checker.py\n" in r.stdout,
              "pilot_check.py does not name the checker of each suite")
        # Numbers of 400 digits in a results file, on the two command lines (repair of 2026-12-08, and the pass that
        # gave the five checkers one bound). A TOKEN COUNT of 400 digits in every row: the suite's checker names each
        # row damaged ("not a whole number"), every cell is an error, nothing is scored - exit code 1, the checker's
        # words in the output, no traceback. A TIME of 400 digits is no matter of the checkers: it reaches a median
        # of this program, and the command line says that the number is too large to compute with - exit code 2.
        for field, code, said in (("eval_count", 1, "is not a whole number"), ("total_s", 2, "a number in the results is too large to compute with")):
            big = os.path.join(tmp, "big_" + field)
            os.makedirs(big)
            with open(os.path.join(big, "results_v2_reasoning.jsonl"), "w", encoding="utf-8", newline="\n") as f:
                for row in rows["reasoning"]:
                    f.write(json.dumps(dict(row, **{field: 10 ** 400})) + "\n")
            for prog in ("aggregate.py", "pilot_check.py"):
                r2 = subprocess.run([py, "-X", "utf8", "-B", os.path.join(HERE, prog), "--public", "--dir", big, "--suites", "reasoning"]
                                    + (["--no-write"] if prog == "aggregate.py" else []), capture_output=True, text=True, encoding="utf-8")
                check(r2.returncode == code and "Traceback" not in r2.stderr + r2.stdout and said in (r2.stdout if code == 1 else r2.stderr)
                      and (code == 2 or ("is damaged" in r2.stdout and "too large to compute with" not in r2.stderr)),
                      "%s on rows with a %s of 400 digits: exit %s (expected %d and %r), %s"
                      % (prog, field, r2.returncode, code, said, (r2.stderr or r2.stdout)[-300:]))
        # --arm in the words the rows use: the same report as without it; an arm the file does not hold is named
        pilot = [py, "-X", "utf8", "-B", os.path.join(HERE, "pilot_check.py"), "--public", "--dir", tmp, "--suites", "reasoning,text"]
        for word in ("vendor_declared", "engine_default", "vendor_card", "vendor", "unpinned"):
            r2 = subprocess.run(pilot + ["--arm", word], capture_output=True, text=True, encoding="utf-8")
            check(r2.returncode == 1 and r2.stdout == r.stdout, "pilot_check.py --arm %s differs from the report without --arm (exit %s)\n%s"
                  % (word, r2.returncode, r2.stdout[-300:]))
        r2 = subprocess.run(pilot + ["--arm", "protocol"], capture_output=True, text=True, encoding="utf-8")
        check(r2.returncode == 1 and "reasoning: NOT OK - incomplete: no row of sampling arm 'protocol' (the file holds: unpinned " in r2.stdout,
              "pilot_check.py --arm protocol on a file of the other arm: exit %s\n%s" % (r2.returncode, r2.stdout[-300:]))
        # one model under two sampler labels in one results file: refused by both programs, exit code 2
        # ... and the same for a second word that only BEGINS like the arm's old name ("unpinned:..."): until
        # the repair of 2026-12-07 both programs built the table and listed the two words side by side
        for folder, second in (("two_labels", "engine_default"), ("two_spellings", "unpinned:vendor_declared")):
            two = os.path.join(tmp, folder)
            os.makedirs(two)
            with open(os.path.join(two, "results_v2_reasoning.jsonl"), "w", encoding="utf-8", newline="\n") as f:
                for row in rows["reasoning"]:
                    if row["model"] == "reference" and row["sample"] == 3:
                        row = dict(row, sampling=second, meta=dict(row["meta"], sampling=second))
                    f.write(json.dumps(row) + "\n")
            for prog, extra in (("aggregate.py", ["--no-write"]), ("pilot_check.py", [])):
                r2 = subprocess.run([py, "-X", "utf8", "-B", os.path.join(HERE, prog), "--public", "--dir", two, "--suites", "reasoning"] + extra,
                                    capture_output=True, text=True, encoding="utf-8")
                check(r2.returncode == 2 and "rows of reference under 2 sampler settings of the sampling arm 'unpinned'" in r2.stderr
                      and ("(%s, " % second) in r2.stderr and "before the labels existed" not in r2.stderr
                      and "MIXED_LABELS" in r2.stderr and "Nothing was scored" in r2.stderr and "Traceback" not in r2.stderr
                      and "| reference |" not in r2.stdout,
                      "%s on a results file in which one model has rows labelled vendor_declared and rows labelled %s: exit %s\n%s"
                      % (prog, second, r2.returncode, (r2.stderr or r2.stdout)[-400:]))
        # README rule 0a, as a command line: the refusal belongs to the arm that is SCORED. A file that also holds
        # complete protocol rows of the same models is scored with --arm protocol - the unpinned rows are left
        # out, two labels or not - and refused with --arm unpinned and with --split-arms
        both = os.path.join(tmp, "two_labels_and_protocol")
        os.makedirs(both)
        with open(os.path.join(both, "results_v2_reasoning.jsonl"), "w", encoding="utf-8", newline="\n") as f:
            for row in rows["reasoning"]:
                f.write(json.dumps(dict(row, sampling="protocol", meta=dict(row["meta"], sampling="protocol"))) + "\n")
                if row["model"] == "reference" and row["sample"] == 3:
                    row = dict(row, sampling="engine_default", meta=dict(row["meta"], sampling="engine_default"))
                f.write(json.dumps(row) + "\n")
        scored_arm = [py, "-X", "utf8", "-B", os.path.join(HERE, "aggregate.py"), "--public", "--dir", both, "--suites", "reasoning", "--no-write"]
        r2 = subprocess.run(scored_arm + ["--arm", "protocol"], capture_output=True, text=True, encoding="utf-8")
        check(r2.returncode == 0 and "| reference |" in r2.stdout and "rows of other sampling arms than 'protocol' were left out" in r2.stdout
              and "sampler settings" not in r2.stderr,
              "--arm protocol on a file whose unpinned rows hold two labels of one model: the protocol arm is scored, the "
              "others left out (exit %s)\n%s" % (r2.returncode, (r2.stderr or r2.stdout)[-400:]))
        for extra in (["--arm", "unpinned"], ["--arm", "vendor_declared"], ["--split-arms"]):
            r2 = subprocess.run(scored_arm + extra, capture_output=True, text=True, encoding="utf-8")
            check(r2.returncode == 2 and "rows of reference under 2 sampler settings of the sampling arm 'unpinned'" in r2.stderr
                  and "| reference |" not in r2.stdout,
                  "%s on the same file scores the arm that holds two labels of one model and must refuse it: exit %s\n%s"
                  % (" ".join(extra), r2.returncode, (r2.stderr or r2.stdout)[-400:]))
        # usage errors end with exit code 2 and one line, not a traceback
        for extra in (["--replicates", "0"], ["--min-k", "0"]):
            r2 = subprocess.run(base + ["--suites", "reasoning,text", "--no-write"] + extra, capture_output=True, text=True, encoding="utf-8")
            check(r2.returncode == 2 and "Traceback" not in r2.stderr and "at least 1" in r2.stderr, "aggregate.py %s: exit %s\n%s"
                  % (" ".join(extra), r2.returncode, r2.stderr[-300:]))
        # ---- one --cache file, first the recorded verdicts, then a replay: the replay must be a replay ----
        if "agentic" in suites:
            harness = sys.modules["v2_checker_agentic"].harness
            p5 = os.path.join(tmp, "p5")
            os.makedirs(p5)
            with open(os.path.join(p5, "results_v2_agentic.jsonl"), "w", encoding="utf-8", newline="\n") as f:
                for t in suites["agentic"].tests:
                    for k in (1, 2, 3):
                        # a run that claims success and changed no file: the harness "recorded" a pass,
                        # a replay of the hidden tests on the untouched repository fails
                        f.write(json.dumps({
                            "tier": "agentic", "model": "claims-pass-changed-nothing", "test_id": t["id"], "sample": k, "ok_http": True,
                            "tok_s": 60.0, "eval_count": 5200, "total_s": 95.0, "passed": True, "response": "Done.",
                            "meta": {"engine": "ollama", "harness": harness.HARNESS_VERSION, "max_tokens": t["budget_tokens"],
                                     "num_ctx": t["num_ctx"], "max_tool_calls": t["max_tool_calls"], "sampling": "vendor_declared",
                                     "ended_by": "final_answer", "done_reason": "stop", "tool_calls": 7, "peak_prompt_tokens": 9000,
                                     "hidden": {"passed": True, "reason": "recorded by the harness"}, "final_files": {},
                                     "deleted_files": [], "instance": harness.instance_id(t), "instance_set": "public",
                                     "seed": PUBLIC_SEED}}) + "\n")
            cmd = [py, "-X", "utf8", "-B", os.path.join(HERE, "aggregate.py"), "--public", "--dir", p5, "--suites", "agentic", "--no-write",
                   "--cache", os.path.join(p5, "verdicts.json")]
            # the replay executes the hidden tests on the benchmark's own, untouched public task files: no model wrote any of them
            accept = ["--agentic-isolation", "none", "--accept-no-isolation",
                      "selftest_aggregate_v2.py: the runs changed no file, so only the benchmark's own public task files are executed"]

            def score_line(out):
                return next((ln for ln in out.splitlines() if ln.startswith("| ") and "claims-pass-changed-nothing" in ln), "")
            r1 = subprocess.run(cmd + ["--agentic-trust"], capture_output=True, text=True, encoding="utf-8")
            check(r1.returncode == 0 and "| 3 | 1.000 |" in score_line(r1.stdout) and "nothing executed" in r1.stdout,
                  "recorded verdicts: exit %s, %s\n%s" % (r1.returncode, score_line(r1.stdout), r1.stderr[-300:]))
            r2 = subprocess.run(cmd + accept, capture_output=True, text=True, encoding="utf-8")
            check(r2.returncode == 0 and "hidden tests replayed; isolation: none" in r2.stdout and "| 3 | 0.000 |" in score_line(r2.stdout),
                  "a replay after a --agentic-trust run with the same --cache shows the recorded verdicts: exit %s, %s\n%s"
                  % (r2.returncode, score_line(r2.stdout), r2.stderr[-300:]))
            r3 = subprocess.run(cmd + ["--agentic-trust"], capture_output=True, text=True, encoding="utf-8")
            check(r3.returncode == 0 and "| 3 | 1.000 |" in score_line(r3.stdout), "and the recorded verdicts are still found under their own key")
            # pilot_check.py shares the cache: the same two answers
            pc = [py, "-X", "utf8", "-B", os.path.join(HERE, "pilot_check.py"), "--public", "--dir", p5, "--suites", "agentic", "--min-models", "1",
                  "--cache", os.path.join(p5, "verdicts.json")]
            q1 = subprocess.run(pc + ["--agentic-trust"], capture_output=True, text=True, encoding="utf-8")
            q2 = subprocess.run(pc + accept, capture_output=True, text=True, encoding="utf-8")
            check("ceiling: claims-pass-changed-nothing scores 100.0%" in q1.stdout and "floor: claims-pass-changed-nothing scores 0%" in q2.stdout,
                  "pilot_check.py with one cache and two ways of grading: %s / %s" % (q1.stdout[-200:], q2.stdout[-200:]))
            # ... and each report says which of the two it was
            check("graded by: bench/v2/agentic/checker.py (the verdicts the harness recorded, nothing executed)" in q1.stdout
                  and "graded by: bench/v2/agentic/checker.py (hidden tests replayed; isolation: none" in q2.stdout,
                  "pilot_check.py does not say whether the agentic verdicts are recorded ones or a replay")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# =============================================================================================
# Part 4 - pilot_check.py
# =============================================================================================
def pilot_rows(suite, rates=(0.8, 0.6, 0.3), tokens=None, k=3, models=("strong-a", "strong-b", "small"), prompt=400):
    """Three models; the first int(rate * n) tasks pass. tokens(model, task index, sample) -> count.
    prompt: the prompt tokens the engine counted, in meta.prompt_tokens of every row (None: no such field)."""
    rows = []
    n = len(suite.ids)
    for model, rate in zip(models, rates):
        passes = dict((tid, k if i < int(round(rate * n)) else 0) for i, tid in enumerate(suite.ids))
        rs = make_rows(model, suite, passes, k=k)
        for r in rs:
            i = suite.ids.index(r["test_id"])
            r["eval_count"] = tokens(model, i, r["sample"]) if tokens else 200 + 10 * i
            if prompt is not None:
                r["meta"] = dict(r["meta"], prompt_tokens=prompt)
        rows += rs
    return rows


DROP = object()      # a meta value that means: this row does not carry the field


def verdict(suite, rows, **kw):
    return P.check([suite], {suite.name: rows}, **kw)[suite.name]


def part_pilot():
    section("pilot_check.py: every reason, and the boundaries")
    s = make_suite("s", 20)
    rep = verdict(s, pilot_rows(s))
    check(rep["reasons"] == [], "a calibrated pilot is OK: %s" % rep["reasons"])
    check(rep["pass_rate_range"] == [0.3, 0.8] and rep["models"]["strong-a"]["finished_tokens_share"]["n"] == 60,
          "pass-rate range and the number of finished answers: %s" % rep["pass_rate_range"])
    check(rep["tasks_always_passed_by_all"] == 6 and rep["tasks_never_passed_by_any"] == 4, "tasks all pass / none passes: %s, %s"
          % (rep["tasks_always_passed_by_all"], rep["tasks_never_passed_by_any"]))
    text = P.render({"s": rep}, ["s"])
    check(text.rstrip().endswith("VERDICT\ns: OK"), "the report ends with one line per suite: %r" % text[-40:])
    # the report says who gave the verdicts and in which way: a gate built on the verdicts the
    # harness recorded must not read like one built on a replay
    for how in ("constructed checker (the verdicts the harness recorded, nothing executed)",
                "constructed checker (hidden tests replayed; isolation: somewhere)"):
        named = A.Suite("s", s.tests, s.grade, s.stop_kind, s.header, source=how)
        rep2 = verdict(named, pilot_rows(named))
        check(rep2.get("graded_by") == how and ("  graded by: %s\n" % how) in P.render({"s": rep2}, ["s"]),
              "the pilot report does not say how the suite was graded (%s): %r" % (how, rep2.get("graded_by")))
    # ceiling and its boundary; floor
    rep = verdict(s, pilot_rows(s, rates=(1.0, 0.6, 0.3)))
    check(any(r.startswith("ceiling: strong-a scores 100.0%") for r in rep["reasons"]), "ceiling: %s" % rep["reasons"])
    rep = verdict(s, pilot_rows(s, rates=(0.95, 0.6, 0.3)))
    check(rep["reasons"] == [], "95%% exactly is not above the ceiling: %s" % rep["reasons"])
    # between 95% and 100%: 58 of 60 generations pass
    rows = pilot_rows(s, rates=(1.0, 0.6, 0.3))
    for r in rows:
        if r["model"] == "strong-a" and r["test_id"] == s.ids[-1] and r["sample"] > 1:
            r["_ok"] = False
    rep = verdict(s, rows)
    check(rep["reasons"] == ["ceiling: strong-a scores 96.7% (above 95%)"], "58 of 60 is a ceiling: %s" % rep["reasons"])
    rep = verdict(s, pilot_rows(s, rates=(0.8, 0.6, 0.0)))
    check(rep["reasons"] == ["floor: small scores 0%"], "floor: %s" % rep["reasons"])
    text = P.render({"s": rep}, ["s"])
    check(text.rstrip().endswith("s: NOT OK - floor: small scores 0%"), "the final line names the reason: %r" % text[-60:])
    # ---- THE BUDGET RULE: at most 5% of the honest answers are longer than 70% of the budget, decided from
    # counts with exact binomial bounds at 90% on each side (fourth external review, 3.6)
    def long_tail(share):
        return lambda model, i, sample: 800 if model == "strong-a" and (i * 3 + sample) % 100 < share * 100 else 300
    rep = verdict(s, pilot_rows(s, tokens=long_tail(0.10)))             # 9 of strong-a's 60 answers at 80% of the budget
    check(len(rep["reasons"]) == 1 and rep["reasons"][0].startswith(
        "budget: too tight for strong-a - 9 of its 60 honest answers are longer than 70% of the budget (0 of them cut at it): with 90% "
        "confidence the share of such answers is at least ") and rep["budget_verdict"] == "too tight"
          and rep["models"]["strong-a"]["budget_counts"]["long"] == 9 and rep["budget_counts"]["long_shows"] == "undecided",
          "9 of one model's 60 answers at 80%% of the budget: too tight for that model: %s" % rep["reasons"])
    rep = verdict(s, pilot_rows(s, tokens=long_tail(0.04)))             # 3 of 60, 3 of 180 pooled
    check(rep["reasons"] == [] and rep["budget_verdict"] == "within" and rep["budget_counts"]["long"] == 3 and rep["budget_counts"]["honest"] == 180,
          "3 of 180 answers at 80%% of the budget is within the rule: %s" % rep["reasons"])
    rep = verdict(s, pilot_rows(s, tokens=lambda m, i, k: 700))
    check(rep["reasons"] == [] and rep["budget_counts"]["long"] == 0, "70%% exactly is not longer than 70%%: %s" % rep["reasons"])
    rep = verdict(s, pilot_rows(s, tokens=lambda m, i, k: 701))
    check(len(rep["reasons"]) == 3 and all(r.startswith("budget: too tight for") for r in rep["reasons"]) and rep["budget_counts"]["long"] == 180,
          "70.1%% is, for every model: %s" % rep["reasons"])
    check(rep["pooled_p95_with_cut_offs"] is not None and abs(rep["pooled_p95_with_cut_offs"] - 0.701) < 1e-9,
          "the nearest-rank percentile is still reported, as information")

    def spread(suite, n_long, k=3, cut=False):
        """A calibrated pilot in which n_long answers, spread evenly over the three models, are at 80% of the
        budget - or, with cut=True, ran into the budget while still saying new things."""
        rows, left = pilot_rows(suite, k=k), n_long
        per_model = dict((mm, 0) for mm in ("strong-a", "strong-b", "small"))
        while left > 0:
            for mm in ("strong-a", "strong-b", "small"):
                if left > 0:
                    per_model[mm] += 1
                    left -= 1
        for r in rows:
            if per_model[r["model"]] > 0:
                per_model[r["model"]] -= 1
                if cut:
                    r.update(_kind="cap", _ok=False, eval_count=BUDGET, response=honest, done_reason="length")
                else:
                    r["eval_count"] = 800
        return rows
    honest = "\n".join("step %d: the remaining %d cases need a separate argument, namely %d" % (i, 977 - i, i * i) for i in range(400))
    loop = "let me check again.\n" * 600
    # 180 answers of three models (20 tasks, k = 3): within up to 4 long answers, undecided from 5, too tight from 14
    rep = verdict(s, spread(s, 4))
    check(rep["reasons"] == [] and rep["budget_verdict"] == "within", "4 long answers of 180: within the rule: %s" % rep["reasons"])
    rep = verdict(s, spread(s, 5))
    check(rep["budget_verdict"] == "undecided" and len(rep["reasons"]) == 1 and rep["reasons"][0].startswith(
        "budget: undecided - too few answers: 5 of the 180 honest answers are longer than 70% of the budget (0 of them cut at it); with 90% "
        "confidence on each side the share of such answers is at least ") and "which shows neither that it is above 5% nor that it is at "
          "most 5%. More samples of this suite decide it, not another budget: with 5 such answer(s), 184 honest answers in all show a "
          "share of at most 5%" in rep["reasons"][0],
          "5 long answers of 180: undecided, and the reason says how many answers decide: %s" % rep["reasons"])
    rep = verdict(s, spread(s, 13))
    check(rep["budget_verdict"] == "undecided" and len(rep["reasons"]) == 1, "13 long answers of 180: still undecided: %s" % rep["reasons"])
    rep = verdict(s, spread(s, 14))
    check(rep["budget_verdict"] == "too tight" and rep["reasons"] == [r for r in rep["reasons"] if r.startswith(
        "budget: too tight - 14 of the 180 honest answers are longer than 70% of the budget (0 of them cut at it): with 90% confidence")]
          and len(rep["reasons"]) == 1, "14 long answers of 180, no model alone above the rule: too tight for all pooled: %s" % rep["reasons"])
    text = P.render({"s": verdict(s, spread(s, 5))}, ["s"])
    check("  budget rule, all models: 5 of 180 honest answers are longer than 70% of the budget (0 of them cut at it); with 90% confidence on "
          "each side that share is at least " in text and "(the rule: at most 5%) - UNDECIDED, too few answers: with 5 such answer(s) it "
          "takes 184 honest answers to show a share of at most 5%" in text
          and "    budget rule: 60 honest answers, 2 longer than 70% of the budget (0 of them cut at it)\n" in text,
          "the report prints the counts and the bounds behind the budget verdict:\n%s" % text[-900:])
    text = P.render({"s": verdict(s, spread(s, 0))}, ["s"])
    check("budget rule, all models: 0 of 180 honest answers are longer than 70% of the budget (0 of them cut at it); with 90% confidence on "
          "each side that share is at least 0.0% and at most 1.3% (the rule: at most 5%) - WITHIN THE RULE: the data show a share of at "
          "most 5%" in text, "the report prints the counts behind an OK as well:\n%s" % text[-600:])
    # ---- A SIX-TASK SUITE - the reviewer's case. With one sample a suite has 18 answers of three models, with
    # three samples 54. ONE honest answer cut at the budget (1 of 6 for its model, 1 of 18, 1 of 54) used to be
    # "too tight"; it is "undecided - too few answers", and the remedy is more samples.
    six = make_suite("six", 6)
    for k, n in ((1, 18), (3, 54)):
        rep = verdict(six, spread(six, 1, k=k, cut=True))
        check(rep["budget_verdict"] == "undecided" and not any(r.startswith("budget: too tight") for r in rep["reasons"])
              and [r for r in rep["reasons"] if r.startswith("budget:")] == [r for r in rep["reasons"] if r.startswith(
                  "budget: undecided - too few answers: 1 of the %d honest answers are longer than 70%% of the budget (1 of them cut at it)" % n)
                  and "with 1 such answer(s), 77 honest answers in all show a share of at most 5%" in r]
              and rep["budget_counts"] == dict(rep["budget_counts"], honest=n, long=1, cut=1) and rep["models"]["strong-a"]["cap_not_loops"] == 1,
              "a six-task suite at k = %d, one honest answer cut at the budget: undecided, never too tight: %s" % (k, rep["reasons"]))
    rep = verdict(six, pilot_rows(six, k=1))
    check(rep["budget_verdict"] == "undecided" and any("0 of the 18 honest answers" in r and "45 honest answers in all" in r for r in rep["reasons"]),
          "a six-task suite at one sample, no long answer: 18 answers cannot show a share of at most 5%%: %s" % rep["reasons"])
    rep = verdict(six, pilot_rows(six, k=3))
    check(rep["budget_verdict"] == "within" and not any(r.startswith("budget:") for r in rep["reasons"]),
          "a six-task suite at three samples, no long answer: 54 answers show it: %s" % rep["reasons"])
    rep = verdict(six, spread(six, 1, k=5, cut=True))
    check(rep["budget_verdict"] == "within" and rep["budget_counts"]["honest"] == 90 and not any(r.startswith("budget:") for r in rep["reasons"]),
          "... and at five samples one answer cut at the budget among 90 is within the rule: %s" % rep["reasons"])
    rep = verdict(six, spread(six, 6, k=3, cut=True))
    check(rep["budget_verdict"] == "too tight" and [r for r in rep["reasons"] if r.startswith("budget:")] == [r for r in rep["reasons"] if r.startswith(
        "budget: too tight - the budget cut 6 of the 54 honest answers (generations that ran into it without looking like a loop): with 90% "
        "confidence it cuts at least ")],
          "six of 54 answers cut at the budget, two per model: the data show the budget cuts more than 5%%: %s" % rep["reasons"])
    rep = verdict(six, spread(six, 5, k=3, cut=True))
    check(rep["budget_verdict"] == "undecided", "five of 54: undecided (%s)" % rep["budget_verdict"])
    # one model alone can show "too tight" - two of its six answers cut - while the pooled count cannot
    rows = pilot_rows(six, k=1)
    n = 0
    for r in rows:
        if r["model"] == "small" and n < 2:
            r.update(_kind="cap", _ok=False, eval_count=BUDGET, response=honest, done_reason="length")
            n += 1
    rep = verdict(six, rows)
    check(rep["budget_verdict"] == "too tight" and rep["budget_counts"]["long_shows"] == "undecided"
          and any(r.startswith("budget: too tight for small - the budget cut 2 of its 6 honest answers") for r in rep["reasons"])
          and not any(r.startswith("budget: undecided") for r in rep["reasons"]),
          "two of one model's six answers cut at the budget: too tight for that model: %s" % rep["reasons"])
    # ---- generations cut at the budget: honest ones are answers the budget cut, loops are not

    def cut(text_of):
        rows = pilot_rows(s)
        n = 0
        for r in rows:
            if r["model"] == "strong-b" and r["sample"] == 3 and n < 8:      # 8 of 60 generations: 13%
                r.update(_kind="cap", _ok=False, eval_count=BUDGET, response=text_of, done_reason="length")
                n += 1
        return rows
    rep = verdict(s, cut(honest))
    m = rep["models"]["strong-b"]
    check(m["unfinished"] == {"cap": 8} and m["cap_not_loops"] == 8 and m["cap_loops"] == 0 and m["p95_with_cut_offs"] == 1.0
          and m["budget_counts"]["honest"] == 60 and m["budget_counts"]["cut"] == 8 and m["budget_counts"]["long"] == 8
          and any(r.startswith("budget: too tight for strong-b - the budget cut 8 of its 60 honest answers") for r in rep["reasons"]),
          "answers cut at the budget while still saying new things make the budget too tight: %s / %s" % (m, rep["reasons"]))
    check(m["finished_tokens_share"]["p95"] <= 0.7, "the finished answers alone would have passed the rule")
    rep = verdict(s, cut(loop))
    m = rep["models"]["strong-b"]
    check(m["cap_loops"] == 8 and m["cap_not_loops"] == 0 and rep["reasons"] == [] and m["budget_counts"]["honest"] == 52
          and rep["budget_counts"]["honest"] == 172, "loops cut at the budget are not the budget's fault: %s" % rep["reasons"])
    check(P.looks_like_loop(loop) and P.looks_like_loop("7" * 9000) and not P.looks_like_loop(honest) and not P.looks_like_loop("short"),
          "the loop heuristic on its four examples")
    rows = pilot_rows(s)
    rows[5].update(thinking="x = x + 1\n" * 3000, response="", _kind="cap", _ok=False, eval_count=BUDGET)
    rep = verdict(s, rows)
    check(rep["models"]["strong-a"]["cap_loops"] == 1, "a loop in the engine's reasoning field is seen")
    # ---- the numbers the rule is made of
    check(all(abs(P.binom_cdf(k, n, p) - sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, k + 1))) < 1e-12
              for n in (1, 6, 18, 54, 90) for p in (0.05, 0.3, 0.5) for k in range(-1, n + 1)),
          "binom_cdf against the sum written out")
    check([P.answers_needed(x) for x in (0, 1, 2)] == [45, 77, 105] and P.GATE_CONFIDENCE == 0.90 and P.TAIL_SHARE == 0.05
          and P.BUDGET_SHARE == 0.70 and P.PERCENTILE == 95,
          "answers needed to show a share of at most 5%% at 90%%: %s" % [P.answers_needed(x) for x in (0, 1, 2)])
    check(0.95 ** 45 < 0.10 <= 0.95 ** 44, "45 answers without a long one: 0.95^45 is the first power below 10%")
    check([P.judge_share(x, 54) for x in range(0, 8)] == ["within"] + ["undecided"] * 5 + ["above"] * 2
          and [P.judge_share(x, 6) for x in (0, 1, 2)] == ["undecided", "undecided", "above"]
          and [P.judge_share(x, 18) for x in (0, 2, 3)] == ["undecided", "undecided", "above"]
          and [P.judge_share(x, 90) for x in (0, 1, 2, 7, 8)] == ["within", "within", "undecided", "undecided", "above"]
          and P.judge_share(0, 44) == "undecided" and P.judge_share(0, 45) == "within" and P.judge_share(0, 0) == "undecided",
          "what a count shows at 6, 18, 54 and 90 answers: %s" % [P.judge_share(x, 54) for x in range(0, 8)])
    lo, hi = P.share_bounds(0, 54)
    check(lo == 0.0 and abs(hi - (1 - 0.1 ** (1 / 54.0))) < 1e-9 and P.share_bounds(54, 54)[1] == 1.0
          and abs(P.share_bounds(54, 54)[0] - 0.1 ** (1 / 54.0)) < 1e-9 and P.share_bounds(3, 0) == (None, None),
          "the bounds of 0 of 54 and of 54 of 54: %r, %r" % ((lo, hi), P.share_bounds(54, 54)))
    for x, n in ((1, 54), (6, 54), (2, 90), (9, 60)):
        lo, hi = P.share_bounds(x, n)
        check(abs((1.0 - P.binom_cdf(x - 1, n, lo)) - 0.10) < 1e-6 and abs(P.binom_cdf(x, n, hi) - 0.10) < 1e-6
              and P.shown_above(x, n) == (lo > 0.05) and P.shown_at_most(x, n) == (hi < 0.05),
              "the bounds of %d of %d are where the two tail chances are 10%%, and the verdicts are the bounds against 5%%: %r" % (x, n, (lo, hi)))
    # the bounds assume one chance for every generation; tasks and models differ. A count of independent
    # generations with DIFFERENT chances has lighter tails beyond its mean than the binomial with the average
    # chance, so the two verdicts err to the careful side: checked here on a six-task suite, nine generations
    # per task (three models, three samples), in which the chance of a long answer sits on one or two tasks
    def count_dist(chances):
        dist = [1.0]
        for p in chances:
            dist = [(dist[i] if i < len(dist) else 0.0) * (1 - p) + (dist[i - 1] * p if i else 0.0) for i in range(len(dist) + 1)]
        return dist
    for per_task in ((0.30, 0, 0, 0, 0, 0), (0.15, 0.15, 0, 0, 0, 0), (0.6, 0, 0, 0, 0, 0), (0.05,) * 6, (0.9, 0.3, 0, 0, 0, 0)):
        chances = [p for p in per_task for _ in range(9)]
        mean = sum(chances) / 54.0
        dist = count_dist(chances)
        heavier = [c for c in range(0, 55) if (c >= 54 * mean + 1 and sum(dist[c:]) > 1.0 - P.binom_cdf(c - 1, 54, mean) + 1e-12)
                   or (c <= 54 * mean - 1 and sum(dist[:c + 1]) > P.binom_cdf(c, 54, mean) + 1e-12)]
        check(not heavier, "chances %s per task: the count has a heavier tail than the binomial with the average chance at %s" % (per_task, heavier))
    # ---- a loop in the TOOL CALLS of a run (agentic rows carry them as meta.calls; they hold no conversation)
    def call(n, tool, path=None, ok=True, error=None):
        entry = {"n": n, "tool": tool, "ok": ok, "source": "native", "seconds": 0.01, "result_chars": 120}
        if path is not None:
            entry["path"] = path
        if error is not None:
            entry["error"] = error
        return entry

    def calls_of(*steps):
        return [call(i + 1, *step) if isinstance(step, tuple) else call(i + 1, step) for i, step in enumerate(steps)]
    working = calls_of("list_files", ("read_file", "a.py"), ("read_file", "test_a.py"), ("write_file", "a.py"), "run_tests", ("write_file", "a.py"),
                       "run_tests", ("read_file", "a.py"), ("write_file", "a.py"), "run_tests", ("write_file", "a.py"), "run_tests")
    reading = calls_of(*[("read_file", "a.py")] * 9)
    testing = calls_of(("read_file", "a.py"), ("write_file", "a.py"), *["run_tests"] * 8)
    two_step = calls_of(*[("read_file", "a.py"), ("read_file", "b.py")] * 4)
    failing = calls_of(*[("write_file", "a.py", False, "error: content must be a string holding the whole file")] * 8)
    check(P.repeated_calls(working) == [False] * 12 and not P.calls_look_like_loop(working),
          "write, test, write, test is work: no call repeats one made since the last write: %s" % P.repeated_calls(working))
    check(P.repeated_calls(reading) == [False] + [True] * 8 and P.calls_look_like_loop(reading), "the same file read nine times is a loop")
    check(P.repeated_calls(testing) == [False, False, False] + [True] * 7 and P.calls_look_like_loop(testing),
          "the tests run eight times without a change in between is a loop: %s" % P.repeated_calls(testing))
    check(P.repeated_calls(two_step) == [False, False] + [True] * 6 and P.calls_look_like_loop(two_step), "two files read in turn, four times over, is a loop")
    check(P.repeated_calls(failing) == [False] + [True] * 7 and P.calls_look_like_loop(failing), "the same failing call eight times is a loop")
    check(not P.calls_look_like_loop(calls_of(*[("read_file", "a.py")] * 5)), "five calls are too few to call a loop")
    # The numbers of the rule, each pinned by a case on its boundary (repair of 2026-12-08: the share of repeats
    # and the error message as part of "the same call" were checked by nothing).
    # LOOP_CALLS_REPEATS = 0.75: of the last eight calls FIVE repeats are no loop, SIX are.
    five_of_8 = calls_of("list_files", ("read_file", "a.py"), ("write_file", "a.py"), *["run_tests"] * 6)
    six_of_8 = five_of_8 + calls_of("run_tests")
    check(P.repeated_calls(five_of_8)[-8:].count(True) == 5 and not P.calls_look_like_loop(five_of_8)
          and P.repeated_calls(six_of_8)[-8:].count(True) == 6 and P.calls_look_like_loop(six_of_8)
          and (P.LOOP_CALLS_TAIL, P.LOOP_CALLS_MIN, P.LOOP_CALLS_REPEATS, P.LOOP_CALLS_ROUNDS) == (8, 6, 0.75, 3),
          "of the last 8 calls 5 repeats are no loop and 6 are: %s / %s" % (P.call_rounds(five_of_8), P.call_rounds(six_of_8)))
    # LOOP_CALLS_MIN = 6: six executed calls can be a loop, five cannot (above); of a run with 6 or 7 calls three
    # quarters must repeat - 5 of 6 and 6 of 7 are a loop, 4 of 6 and 5 of 7 are not
    a_py, b_py, c_py = ("read_file", "a.py"), ("read_file", "b.py"), ("read_file", "c.py")
    check(P.calls_look_like_loop(calls_of(*[a_py] * 6)) and not P.calls_look_like_loop(calls_of(a_py, b_py, a_py, a_py, a_py, a_py))
          and P.calls_look_like_loop(calls_of(*[a_py] * 7)) and not P.calls_look_like_loop(calls_of(a_py, b_py, a_py, a_py, a_py, a_py, a_py))
          and P.repeated_calls(calls_of(a_py, b_py, a_py, a_py, a_py, a_py)).count(True) == 4
          and not P.calls_look_like_loop(calls_of(a_py, b_py, c_py, a_py, a_py, a_py, a_py)),
          "a run of 6 or 7 calls is a loop when three quarters of them repeat (5 of 6, 6 of 7), and not with fewer (4 of 6, 5 of 7)")
    # the error message is part of the call: a test run that fails eight times with eight DIFFERENT first lines is
    # eight different calls - something changed between them -, with the SAME line it is one call made eight times
    moving = calls_of(*[("run_tests", None, False, "FAILED test_a.py::test_%d - AssertionError" % i) for i in range(8)])
    stuck = calls_of(*[("run_tests", None, False, "FAILED test_a.py::test_1 - AssertionError")] * 8)
    check(P.repeated_calls(moving) == [False] * 8 and not P.calls_look_like_loop(moving)
          and P.repeated_calls(stuck) == [False] + [True] * 7 and P.calls_look_like_loop(stuck),
          "failed calls with different messages are different calls: %s / %s" % (P.repeated_calls(moving), P.repeated_calls(stuck)))
    # ... and so are the path and the outcome
    check(P.repeated_calls(calls_of(*[("read_file", "%s.py" % c) for c in "abcdefgh"])) == [False] * 8
          and P.repeated_calls(calls_of(("read_file", "a.py"), ("read_file", "a.py", False, "error: no such file"), ("read_file", "a.py"))) == [False, False, True],
          "the path and the outcome of a call are part of the call")
    # LOOP_CALLS_ROUNDS = 3 - a judgement, for the careful side: a run that reads six files and then each of them
    # ONCE more before its first write ends on six repeats and is NO loop (reading one's sources a second time
    # is not yet a circle; cut at the budget there, the run counts against the budget). With the third reading
    # begun it is one.
    files6 = [("read_file", "%s.py" % c) for c in "abcdef"]
    second_pass = calls_of(*(files6 + files6))
    check(P.call_rounds(second_pass) == [1] * 6 + [2] * 6 and P.repeated_calls(second_pass)[-8:].count(True) == 6
          and not P.calls_look_like_loop(second_pass) and P.calls_look_like_loop(calls_of(*(files6 + files6 + files6[:1])))
          and P.call_rounds(working) == [1] * 12 and P.call_rounds(reading) == list(range(1, 10)),
          "six files read a second time are no loop; a call made the third time with nothing changed in between makes one: %s"
          % P.call_rounds(second_pass))
    check(P.calls_look_like_loop(working + calls_of(*["run_tests"] * 9)) and not P.calls_look_like_loop(reading + working),
          "what counts is the END of the run: work that ends in circles is a loop, circles that end in work are not")
    limit_hit = reading[:4] + [{"n": None, "tool": "read_file", "ok": False, "note": "not executed: tool-call limit reached"}] * 6
    check(P.repeated_calls(limit_hit) == [False, True, True, True] and not P.calls_look_like_loop(limit_hit),
          "calls that were not executed are no calls of the run")
    check(not P.calls_look_like_loop(None) and not P.calls_look_like_loop("read_file") and not P.calls_look_like_loop([]) and P.repeated_calls([1, "x", {}]) == [],
          "a row without a list of calls has no loop in it")
    check(P.run_looks_like_loop({"response": loop}) == "text" and P.run_looks_like_loop({"response": "Done.", "meta": {"calls": reading}}) == "tool calls"
          and P.run_looks_like_loop({"response": "Done.", "meta": {"calls": working}}) is None and P.run_looks_like_loop({"response": "Done."}) is None,
          "run_looks_like_loop: the text, then the tool calls")
    # the entries are what bench/v2/agentic/harness.py writes into a row (if this fails the harness changed its format)
    hs = os.path.join(HERE, "agentic", "harness.py")
    if os.path.isfile(hs):
        hsrc = _read_any(hs)
        check('entry = {"n": used, "tool": c.name, "ok": ok,' in hsrc and 'entry["path"] = c.args["path"]' in hsrc and 'entry["error"] = ' in hsrc
              and '"calls": calls_log,' in hsrc and '"note": "not executed: tool-call limit reached"' in hsrc
              and re.search(r'"name": "write_file"', hsrc) is not None and P.WRITING_TOOLS == ("write_file",)
              and sorted(re.findall(r'^        "name": "(\w+)",$', hsrc, re.M)) == ["list_files", "read_file", "run_tests", "write_file"],
              "pilot_check.repeated_calls reads meta.calls as the agentic harness writes it (n, tool, ok, path, error; write_file is "
              "the one tool that changes a file); harness.py no longer reads that way")
    else:
        note("bench/v2/agentic/harness.py is not there: the format of meta.calls was not compared with it")
    # engine 'length' before the budget; engine aborts are reported, not judged
    rows = pilot_rows(s)
    rows[3].update(_kind="length", _ok=False, done_reason="length")
    rows[4].update(_kind="aborted", _ok=False, eval_count=None)
    rep = verdict(s, rows)
    check(len(rep["reasons"]) == 1 and rep["reasons"][0].startswith("length: 1 generation"), "engine 'length': %s" % rep["reasons"])
    check(rep["models"]["strong-a"]["unfinished"] == {"aborted": 1, "length": 1}, "kinds are counted per model")
    # THE RULE "stops" (external review of 2026-12-09, answer 10): generations that ended for another reason than the
    # token budget or the engine's "length" - an engine abort, the agentic wall clock - are in no count of the budget
    # rule, and a suite is NOT OK when they are more than 10% of its generations, or 2 or more in a suite of 6 tasks
    # or fewer; the reason names the models and the tasks. Within the rule the verdict block carries a NOTE line.
    # (Until that day no rule judged them: a suite in which a third of the generations ended by a wall clock was OK.)
    text = P.render({"s": rep}, ["s"])
    left = rep["other_stops"]
    check((left["kinds"], left["n"], left["generations"], left["exceeded"], left["count_allowed"], left["where"])
          == ({"aborted": 1}, 1, 180, False, None, {"strong-a": [["s02", "aborted"]]})
          and text.rstrip().endswith("  NOTE s: 1 of 180 generation(s) were cut by the wall clock or aborted by the engine (aborted 1). "
                                     "That is within the rule on such stops (at most 10% of a suite's generations); they are in no "
                                     "count of the budget rule."),
          "one aborted generation of 180: within the rule on stops, and the verdict block says so in a NOTE:\n%s" % text[-420:])
    calm = verdict(s, pilot_rows(s))
    check((calm["other_stops"]["kinds"], calm["other_stops"]["n"], calm["other_stops"]["exceeded"]) == ({}, 0, False)
          and "NOTE" not in P.render({"s": calm}, ["s"]) and P.JUDGED_STOPS == ("cap", "length"),
          "a pilot without such generations carries no NOTE line")

    def stopped(suite, n_stops, kinds=("wall_clock",)):
        """The pilot rows of `suite` with n_stops of the FAILING generations cut short, by the kinds in turn."""
        rows, n = pilot_rows(suite), 0
        for r in rows:
            if not r["_ok"] and n < n_stops:
                kind = kinds[n % len(kinds)]
                r.update(_kind=kind, eval_count=None if kind == "aborted" else 400)
                n += 1
        assert n == n_stops, (n, n_stops)
        return verdict(suite, rows)
    check((P.STOPS_SHARE, P.STOPS_SMALL_SUITE, P.STOPS_FEW) == (0.10, 6, 2)
          and [P.stops_exceeded(n, 180, 20) for n in (0, 1, 17, 18, 19, 60)] == [False, False, False, False, True, True]
          and [P.stops_exceeded(n, 54, 6) for n in (0, 1, 2, 5, 6)] == [False, False, True, True, True]
          and [P.stops_exceeded(n, 63, 7) for n in (1, 2, 6, 7)] == [False, False, False, True]
          and [P.stops_exceeded(n, 12, 4) for n in (1, 2)] == [False, True] and P.stops_exceeded(1, 9, 3) and not P.stops_exceeded(0, 0, 6),
          "the rule on stops: more than 10%% of the generations (18 of 180 is not, 19 is; 6 of 63 is not, 7 is), or 2 or more in a "
          "suite of 6 tasks or fewer (1 of 54 is not, 2 are)")
    rep = stopped(s, 18)                                # exactly 10% of 180: within the rule
    text = P.render({"s": rep}, ["s"])
    check(rep["reasons"] == [] and rep["other_stops"]["n"] == 18 and not rep["other_stops"]["exceeded"]
          and "s: OK\n  NOTE s: 18 of 180 generation(s) were cut by the wall clock or aborted by the engine (wall_clock 18). That is "
              "within the rule on such stops (at most 10% of a suite's generations)" in text,
          "18 of 180 generations cut by the wall clock are exactly 10%%: within the rule, a NOTE: %s\n%s" % (rep["reasons"], text[-400:]))
    rep = stopped(s, 19, kinds=("wall_clock", "aborted"))      # one more: above 10%
    text = P.render({"s": rep}, ["s"])
    check(rep["reasons"] == [
        "stops: 19 of the 180 generation(s) of the suite (10.6%) were cut by the wall clock or aborted by the engine (aborted 9, "
        "wall_clock 10) - a suite may hold at most 10% such generations. They are - strong-a: s17 (aborted), s17 (wall_clock) x2, "
        "s18 (aborted) x2, s18 (wall_clock), s19 (aborted), s19 (wall_clock) x2, s20 (aborted) x2, s20 (wall_clock); strong-b: "
        "s13 (aborted), s13 (wall_clock) x2, s14 (aborted) x2, s14 (wall_clock), s15 (wall_clock)"]
          and "NOTE" not in text and "s: NOT OK - stops: 19 of the 180" in text,
          "19 of 180 generations cut by the wall clock or aborted are above 10%%: NOT OK, and the reason names the models and "
          "the tasks: %s" % rep["reasons"])
    rep = stopped(s, 60)                                # A THIRD of the suite's generations ended by a wall clock
    check(len(rep["reasons"]) == 1 and rep["reasons"][0].startswith(
        "stops: 60 of the 180 generation(s) of the suite (33.3%) were cut by the wall clock or aborted by the engine (wall_clock 60) "
        "- a suite may hold at most 10% such generations. They are - small: s07 (wall_clock) x3, ") and "; strong-a: s17 (wall_clock) x3, " in rep["reasons"][0]
          and rep["reasons"][0].endswith("; strong-b: s13 (wall_clock) x3, s14 (wall_clock) x3, s15 (wall_clock) x3, s16 (wall_clock) x3, "
                                         "s17 (wall_clock) x3, s18 (wall_clock) x3, s19 (wall_clock) x3, s20 (wall_clock) x3")
          and any(r.startswith("stops: 78 of the 180") and "small: s07 (wall_clock) x3, " in r and " and 6 more; strong-a: " in r
                  for r in stopped(s, 78)["reasons"])
          and rep["budget_verdict"] == "within" and rep["budget_counts"]["honest"] == 120,
          "a third of the generations (60 of 180) ended by a wall clock: the suite is NOT OK (until 2026-12-09 it was OK with a "
          "NOTE), whatever the budget rule says of the others: %s" % [r[:400] for r in rep["reasons"]])
    six, seven = make_suite("six", 6), make_suite("seven", 7)
    rep = stopped(six, 1, kinds=("aborted",))
    text = P.render({"six": rep}, ["six"])
    check(rep["reasons"] == [] and rep["other_stops"]["count_allowed"] == 1
          and "six: OK\n  NOTE six: 1 of 54 generation(s) were cut by the wall clock or aborted by the engine (aborted 1). That is within "
              "the rule on such stops (at most 10% of a suite's generations, and fewer than 2 in a suite of 6 tasks or fewer)" in text,
          "a suite of 6 tasks, ONE generation aborted by the engine: within the rule, a NOTE: %s\n%s" % (rep["reasons"], text[-400:]))
    rep = stopped(six, 2, kinds=("aborted", "wall_clock"))
    check(rep["reasons"] == [
        "stops: 2 of the 54 generation(s) of the suite (3.7%) were cut by the wall clock or aborted by the engine (aborted 1, "
        "wall_clock 1) - a suite of 6 tasks or fewer may hold fewer than 2 such generations (and no suite more than 10% of its "
        "generations). They are - strong-a: six06 (aborted), six06 (wall_clock)"],
          "a suite of 6 tasks, TWO such generations: NOT OK although they are 3.7%% of the generations, and the reason names the "
          "model and the task: %s" % rep["reasons"])
    rep = stopped(six, 6)
    check(len(rep["reasons"]) == 1 and rep["reasons"][0].startswith(
        "stops: 6 of the 54 generation(s) of the suite (11.1%) were cut by the wall clock or aborted by the engine (wall_clock 6) - "
        "a suite may hold at most 10% such generations. They are - strong-a: six06 (wall_clock) x3; strong-b: six05 (wall_clock) x3"),
          "a suite of 6 tasks, six such generations: above 10%%, and the reason says that: %s" % rep["reasons"])
    check(stopped(seven, 2)["reasons"] == [] and stopped(seven, 6)["reasons"] == []
          and [r[:53] for r in stopped(seven, 7)["reasons"]] == ["stops: 7 of the 63 generation(s) of the suite (11.1%)"],
          "a suite of 7 tasks is held to the share alone: 2 and 6 of 63 such generations are within the rule, 7 are not")
    # a token count below zero is never called "no token count" (finding 3.1 of 2026-12-09). With the five suites of
    # bench/v2 such a row does not get this far - its cell is an error (part_damaged_battery) -, so this is asked of a
    # constructed suite, whose checker names no damaged row
    for count in (-1, -5, "-5", -1.0):
        rows = pilot_rows(s)
        rows[5]["eval_count"] = count
        rep = verdict(s, rows)
        check(rep["reasons"] == ["budget: not judged - 1 finished answer(s) of strong-a carry a token count below zero (s02): no engine "
                                 "counted that, the rows are damaged"]
              and rep["models"]["strong-a"]["finished_with_negative_token_count"] == 1
              and rep["models"]["strong-a"]["finished_without_token_count"] == 0
              and "finished answers with a token count BELOW ZERO (damaged rows): 1" in P.render({"s": rep}, ["s"]),
              "a finished answer with a token count of %r: the gate says the count is below zero, not that there is none: %s"
              % (count, rep["reasons"]))
    rows = pilot_rows(s)
    rows[5]["eval_count"] = None
    check(verdict(s, rows)["reasons"] == ["budget: not judged - 1 finished answer(s) of strong-a carry no token count (s02)"],
          "... while a finished answer without a token count is still named that way")
    # measured prompt tokens against the context and against the estimate
    sp = make_suite("s", 20, extra={"prompt_tokens_estimated": {"chars_div_3_6": 2000, "pessimistic": 2500}})
    rows = pilot_rows(sp)
    for r in rows:
        r["meta"] = dict(r["meta"], prompt_tokens=2900)
    rep = verdict(sp, rows)
    check(rep["reasons"] == [] and abs(rep["prompt_measured_over_estimate_max"] - 1.16) < 1e-9 and any("1.16 times" in n for n in rep["notes"]),
          "2900 + 1000 fits 4000; the estimate was too low and that is said: %s %s" % (rep["reasons"], rep["notes"]))
    rows[7]["meta"] = dict(rows[7]["meta"], prompt_tokens=3200)
    rep = verdict(sp, rows)
    check(len(rep["reasons"]) == 1 and rep["reasons"][0].startswith("context: measured prompt 3200 tokens + budget 1000 exceed num_ctx 4000 by 200"),
          "context overflow: %s" % rep["reasons"])
    rows = pilot_rows(s, prompt=None)
    for r in rows:
        r["prompt_eval_count"] = 400
    check(verdict(s, rows)["reasons"] == [], "rows that carry the count under the engine's own name, prompt_eval_count, are measured")
    rows[0]["prompt_eval_count"] = 3500
    got = verdict(s, rows)["reasons"]
    check(len(got) == 1 and got[0].startswith("context: measured prompt 3500 tokens + budget 1000 exceed num_ctx 4000 by 500"),
          "the engine's prompt_eval_count field is read as well: %s" % got)
    # long prompts are listed one by one: the estimate, what the engine counted, whether it fits
    lp = make_suite("s", 20, budget=16000, num_ctx=81920, extra={"prompt_tokens_estimated": {"chars_div_3_6": 49000, "pessimistic": 59800}})
    rows = pilot_rows(lp, tokens=lambda m, i, k: 4000)
    for r in rows:
        r["meta"] = dict(r["meta"], num_predict=16000, prompt_tokens=61000 + (500 if r["model"] == "small" else 0))
    rep = verdict(lp, rows)
    first = rep["long_prompts"][0]
    check(len(rep["long_prompts"]) == 20 and first == {"test": "s01", "estimate": 59800, "engine_min": 61000, "engine_max": 61500,
                                                       "budget": 16000, "num_ctx": 81920, "fits": True, "models_without_count": []}
          and rep["reasons"] == [], "long prompts: %s / %s" % (first, rep["reasons"]))
    check("s01: estimated 59800, the engine counted 61000 to 61500; with the budget of 16000 in a context of 81920: fits" in P.render({"s": rep}, ["s"]),
          "the long prompts are printed")
    for r in rows:
        r["meta"] = dict(r["meta"], prompt_tokens=66000)
    rep = verdict(lp, rows)
    check(rep["long_prompts"][0]["fits"] is False and any(r.startswith("context: measured prompt 66000 tokens + budget 16000 exceed num_ctx 81920 by 80") for r in rep["reasons"]),
          "a long prompt that does not fit: %s" % rep["reasons"])
    # agentic: calls used by passing runs against the limit
    ag = make_suite("agentic", 6, extra={"max_tool_calls": 20})

    def agentic_rows(calls_of, **meta):
        rows = pilot_rows(ag, rates=(5 / 6.0, 0.5, 1 / 6.0), prompt=None)
        for r in rows:
            r["meta"] = dict(r["meta"], tool_calls=calls_of(r), max_tool_calls=20, peak_prompt_tokens=2600, prompt_tokens=19000)
            r["meta"].update(meta)
            for key in [k for k, v in r["meta"].items() if v is DROP]:
                del r["meta"][key]
        return rows
    rep = verdict(ag, agentic_rows(lambda r: 9 if r["_ok"] else 20))
    check(rep["reasons"] == [] and rep["models"]["small"]["runs_at_limit"] == 15 and rep["call_limit"] == 20,
          "passing runs at 9 of 20 calls are fine, whatever the failing ones do: %s" % rep["reasons"])
    rep = verdict(ag, agentic_rows(lambda r: 18 if r["_ok"] else 20))
    check(len(rep["reasons"]) == 1 and rep["reasons"][0].startswith("calls: the 95th percentile of the tool calls used by passing runs is 90%"),
          "passing runs at 18 of 20 calls: %s" % rep["reasons"])
    rep = verdict(ag, agentic_rows(lambda r: 14))
    check(rep["reasons"] == [], "14 of 20 is exactly 70%%: %s" % rep["reasons"])
    check(rep["calls_rule"]["form"] == "percentile" and rep["calls_rule"]["passing_runs"] == 27
          and "  calls rule, 27 passing runs (20 or more: the p95 is judged, at most 70% of the limit): kept" in P.render({"agentic": rep}, ["agentic"]),
          "27 passing runs: the rule on tool calls reads their 95th percentile, and the report says which form it used")
    # THE RULE ON TOOL CALLS WITH FEWER THAN 20 PASSING RUNS (external review of 2026-12-09, answer 9): the 95th
    # percentile of so few values is their maximum, so one passing run above 70% of the limit used to fail the suite.
    # Below 20 passing runs the largest value is held to 85% of the limit and the median to 50%, and every value is
    # printed; from 20 on the percentile rule stands as it was.
    check((P.CALLS_MIN_RUNS, P.CALLS_FEW_MAX, P.CALLS_FEW_MEDIAN, P.CALLS_SHARE, P.PERCENTILE) == (20, 0.85, 0.50, 0.70, 95),
          "the constants of the rule on tool calls: 20 passing runs, 85%, 50%; 70% for the 95th percentile")
    J = lambda *used: P.calls_judgement([(u, 20) for u in used])
    check(J()["form"] is None and J()["exceeded"] == [] and J(17)["form"] == "few runs"
          and [J(u)["exceeded"] for u in (10, 11, 17, 18)] == [[], ["median"], ["median"], ["max", "median"]]
          and [J(*([10] * 18 + [u]))["exceeded"] for u in (16, 17, 18, 20)] == [[], [], ["max"], ["max"]]           # the largest value: 80%, 85%, 90%, 100%
          and [J(*([10] * a + [11] * (19 - a)))["exceeded"] for a in (11, 10, 9)] == [[], [], ["median"]]             # the median of 19: its 10th value
          and J(*([10] * 9 + [11] * 10))["median"] == 0.55 and J(*([18] * 5))["exceeded"] == ["max", "median"]
          and J(*([10] * 19 + [20]))["form"] == "percentile" and J(*([10] * 19 + [20]))["exceeded"] == []          # 20 runs: p95 is the 19th value
          and J(*([10] * 18 + [20]))["form"] == "few runs" and J(*([10] * 18 + [20]))["exceeded"] == ["max"]        # 19 runs: the largest value
          and J(*([12] * 20))["exceeded"] == [] and J(*([12] * 19))["exceeded"] == ["median"]                        # 60%: under 70%, above 50%
          and J(*([14] * 20))["exceeded"] == [] and J(*([15] * 20))["exceeded"] == ["p95"]
          and J(*([10] * 18 + [15, 15]))["exceeded"] == ["p95"] and J(*([10] * 18 + [15]))["exceeded"] == []
          and J(3, 1, 2)["values"] == [[1, 20], [2, 20], [3, 20]],
          "calls_judgement at, below and above each threshold: with fewer than 20 passing runs the largest value (85%%) and the "
          "median (50%%), from 20 on the 95th percentile (70%%): %s / %s" % (J(*([10] * 18 + [18])), J(*([10] * 9 + [11] * 10))["exceeded"]))

    def few_passing(calls):
        """The agentic pilot with len(calls) passing runs (taken from the three models in turn, so that none scores
        0%), which used calls[i] tool calls; every other run fails at the limit."""
        rows, by_model, keep = agentic_rows(lambda r: 20), {}, []
        for r in rows:
            if r["_ok"]:
                by_model.setdefault(r["model"], []).append(r)
        while len(keep) < len(calls):
            for m in sorted(by_model):
                if by_model[m] and len(keep) < len(calls):
                    keep.append(by_model[m].pop(0))
        for rest in by_model.values():
            for r in rest:
                r["_ok"] = False
        for r, n in zip(keep, calls):
            r["meta"] = dict(r["meta"], tool_calls=n)
        return verdict(ag, rows)
    rep = few_passing([10] * 18 + [17])                 # 19 passing runs: largest 85%, median 50% - both AT their thresholds
    text = P.render({"agentic": rep}, ["agentic"])
    check(rep["reasons"] == [] and rep["calls_rule"]["form"] == "few runs" and rep["calls_rule"]["passing_runs"] == 19
          and ("  calls rule, 19 passing run(s) (fewer than 20: the largest value is judged, at most 85% of the limit, and the median, "
               "at most 50%): largest 85%, median 50% - kept; the calls they used: " + "10, " * 18 + "17 of 20\n") in text,
          "19 passing runs, one at 17 of 20 calls and the others at 10: the rule is kept (until 2026-12-09 that one run was a reason), "
          "and the report prints every value: %s" % rep["reasons"])
    rep = few_passing([10] * 18 + [18])                 # the largest value above 85%
    check(rep["reasons"] == ["calls: of the tool calls used by the 19 passing run(s) - fewer than 20, so the largest value and the median "
                             "are judged, not the 95th percentile - the largest is 90% of the limit (allowed: 85%); the calls they used: "
                             + "10, " * 18 + "18 of 20"],
          "19 passing runs, one at 18 of 20 calls: a reason that names the largest value and prints all of them: %s" % rep["reasons"])
    rep = few_passing([10] * 9 + [11] * 10)             # the median above 50%
    check(rep["reasons"] == ["calls: of the tool calls used by the 19 passing run(s) - fewer than 20, so the largest value and the median "
                             "are judged, not the 95th percentile - the median is 55% of the limit (allowed: 50%); the calls they used: "
                             + "10, " * 9 + "11, " * 9 + "11 of 20"],
          "19 passing runs with a median of 11 of 20 calls: a reason that names the median: %s" % rep["reasons"])
    check(few_passing([10] * 10 + [11] * 9)["reasons"] == [], "... and with a median of 10 of 20 calls, exactly 50%, the rule is kept")
    rep = few_passing([18] * 5)
    check(len(rep["reasons"]) == 1 and "the largest is 90% of the limit (allowed: 85%) and the median is 90% of the limit (allowed: 50%); "
          "the calls they used: 18, 18, 18, 18, 18 of 20" in rep["reasons"][0],
          "five passing runs at 18 of 20 calls: both thresholds are named in one reason: %s" % rep["reasons"])
    rep19, rep20 = few_passing([10] * 18 + [20]), few_passing([10] * 19 + [20])
    check(len(rep19["reasons"]) == 1 and "the largest is 100% of the limit (allowed: 85%)" in rep19["reasons"][0]
          and rep20["reasons"] == [] and rep20["calls_rule"]["form"] == "percentile" and rep20["calls_rule"]["passing_runs"] == 20,
          "the boundary between the two forms: one passing run at the limit among 19 is a reason (the largest value), among 20 it "
          "is not (the 95th percentile is the 19th value): %s / %s" % (rep19["reasons"], rep20["reasons"]))
    rep19, rep20 = few_passing([12] * 19), few_passing([12] * 20)
    check(len(rep19["reasons"]) == 1 and "the median is 60% of the limit (allowed: 50%)" in rep19["reasons"][0] and rep20["reasons"] == [],
          "... and passing runs that all used 12 of 20 calls: a reason among 19 (the median), none among 20 (the percentile is "
          "below 70%%): %s / %s" % (rep19["reasons"], rep20["reasons"]))
    rows = agentic_rows(lambda r: 9)
    rows[2]["meta"] = dict(rows[2]["meta"], ctx_truncated_suspect="prompt tokens fell")
    rep = verdict(ag, rows)
    check(any(r.startswith("context: 1 run(s) are flagged ctx_truncated_suspect") for r in rep["reasons"])
          and any(r.startswith("incomplete: %s - " % rows[2]["model"]) for r in rep["reasons"]),
          "ctx_truncated_suspect is a reason, and since 2026-12-11 the cell of that run is not scored, so its model is incomplete: %s"
          % rep["reasons"])
    # ... but not a flag that is no cut by the owner's decision of 2026-12-16 (aggregate.agentic_cut_counted): a run of
    # llama.cpp flagged for a prompt count far below the text sent, whose largest prompt + budget (2600 + 1000) fit in the
    # context the server was started with (4000), is scored like any other run - no reason of the pilot check either.
    # The same flag on an Ollama row stands, and is a reason as before
    lc = dict(engine="llama.cpp", server_ctx=4000, usage_estimated=False, ended_by="final_answer")
    plain = verdict(ag, agentic_rows(lambda r: 9, **lc))
    rows = agentic_rows(lambda r: 9, **lc)
    rows[2]["meta"]["ctx_truncated_suspect"] = "300 prompt tokens reported for a conversation of 5000 characters"
    rep = verdict(ag, rows)
    rows[2]["meta"]["engine"] = "ollama"
    rep_o = verdict(ag, rows)
    check(rep["reasons"] == plain["reasons"] and not any(r.startswith("context:") for r in rep["reasons"])
          and any(r.startswith("context: 1 run(s) are flagged ctx_truncated_suspect") for r in rep_o["reasons"])
          and any(r.startswith("incomplete: %s - " % rows[2]["model"]) for r in rep_o["reasons"]),
          "a flagged run of llama.cpp that could not have reached the window is no reason of the pilot check (2026-12-16); "
          "the same flag on an Ollama row is: %s / %s / %s" % (plain["reasons"], rep["reasons"], rep_o["reasons"]))
    # A run cut at the token budget whose TOOL CALLS went round in circles is a loop, not an answer the budget
    # cut. (Until 2026-12-08 only the final message of a run was looked at, so every agentic run cut at the
    # budget counted against the budget - fourth external review, 3.6.)
    def cut_runs(calls):
        rows = agentic_rows(lambda r: 9 if r["_ok"] else 20)
        n = 0
        for r in rows:
            if r["model"] == "strong-b" and r["sample"] == 3 and n < 4:
                r.update(_kind="cap", _ok=False, eval_count=BUDGET, response="(no final message; the loop ended by token_budget after 12 tool calls)")
                r["meta"] = dict(r["meta"])
                if calls is not None:
                    r["meta"]["calls"] = calls
                n += 1
        return rows
    rep = verdict(ag, cut_runs(reading))
    m = rep["models"]["strong-b"]
    check(m["unfinished"] == {"cap": 4} and m["cap_loops"] == 4 and m["cap_loops_seen_in_tool_calls"] == 4 and m["cap_not_loops"] == 0
          and m["budget_counts"]["honest"] == 14 and not any(r.startswith("budget:") for r in rep["reasons"]) and rep["budget_verdict"] == "within",
          "agentic runs cut at the budget while reading one file over and over are loops: %s / %s" % (m, rep["reasons"]))
    check("of the 4 cut at the token budget: 4 look like a loop (4 by their tool calls), 0 do not" in P.render({"agentic": rep}, ["agentic"]),
          "the report says how many loops were seen in the tool calls")
    for calls, what in ((working, "a run that was still working"), (None, "a row that lists no calls"),
                        (second_pass, "a run that had read its six files a second time")):
        rep = verdict(ag, cut_runs(calls))
        m = rep["models"]["strong-b"]
        check(m["cap_loops"] == 0 and m["cap_not_loops"] == 4 and m["budget_counts"] == dict(m["budget_counts"], honest=18, long=4, cut=4)
              and any(r.startswith("budget: too tight for strong-b - the budget cut 4 of its 18 honest answers") for r in rep["reasons"]),
              "agentic runs cut at the budget, %s: honest answers the budget cut: %s / %s" % (what, m, rep["reasons"]))
    # THE RULE "stops" AND THE RUN THAT ENDED AT ITS TIME LIMIT BETWEEN TWO TURNS (check of 2026-12-09). The agentic
    # harness ends a run whose wall clock runs out in two ways: it cuts the generation that is being written
    # (meta.ended_by "wall_clock_cut", the kind "wall_clock"), or - between two turns - it ends the loop (meta.ended_by
    # "wall_clock"). In the second case every generation finished, the run is graded on its files and has no kind.
    # The rule as first written read the kinds only: a pilot in which EVERY agentic run ended that way was OK. Such
    # a run is one more stop of the rule, listed as "time_limit" with its model and task; it stays in the counts of
    # the budget rule and of the rule on tool calls.
    def tool_runs(suite):
        """The pilot rows of a suite with a tool-call limit: a passing run used 9 of 20 calls, a failing one 20, and
        every run ended by a final answer."""
        rows = pilot_rows(suite, rates=(5 / 6.0, 0.5, 1 / 6.0), prompt=None)
        for r in rows:
            r["meta"] = dict(r["meta"], tool_calls=9 if r["_ok"] else 20, max_tool_calls=20, peak_prompt_tokens=2600,
                             prompt_tokens=19000, ended_by="final_answer")
        return rows

    def at_time_limit(suite, n_limit, passing=False, also=()):
        """... with meta.ended_by "wall_clock" on n_limit of the failing runs (passing=True: of the passing ones), and
        the kinds of `also` on further failing runs: an engine abort, a generation the wall clock cut."""
        rows, n, extra = tool_runs(suite), 0, list(also)
        for r in rows:
            if r["_ok"] == passing and n < n_limit:
                r["meta"]["ended_by"] = "wall_clock"
                n += 1
            elif not r["_ok"] and extra:
                kind = extra.pop(0)
                r.update(_kind=kind, eval_count=None if kind == "aborted" else 400)
                r["meta"]["ended_by"] = {"aborted": "engine_abort", "wall_clock": "wall_clock_cut"}[kind]
        assert n == n_limit and not extra, (n, n_limit, extra)
        return verdict(suite, rows)
    SAID = "were cut by the wall clock or aborted by the engine, or are runs that ended at their time limit between two turns"
    STAYS = "a run that ended at its time limit stays in the counts of the other rules: its generations finished."
    calm = verdict(ag, tool_runs(ag))
    text = P.render({"agentic": calm}, ["agentic"])
    check(calm["reasons"] == [] and (calm["other_stops"]["kinds"], calm["other_stops"]["n"]) == ({}, 0) and "NOTE" not in text
          and "time limit between two turns" not in text and [m["runs_ended_at_time_limit"] for m in calm["models"].values()] == [0, 0, 0]
          and (P.TIME_LIMIT_ENDING, P.TIME_LIMIT_KIND) == ("wall_clock", "time_limit"),
          "an agentic pilot in which every run ended by a final answer is OK and carries no NOTE: %s" % calm["reasons"])
    for ending in ("empty_turn", "tool_call_limit"):                   # the model's own ending, the limit of the task: no stops
        rows = tool_runs(ag)
        for r in rows:
            r["meta"]["ended_by"] = ending
        rep = verdict(ag, rows)
        check(rep["reasons"] == [] and rep["other_stops"]["n"] == 0, "runs that ended by %s are no stops: %s" % (ending, rep["reasons"]))
    rep = at_time_limit(ag, 1)                          # ONE of 54: below the threshold of a six-task suite
    text = P.render({"agentic": rep}, ["agentic"])
    left = rep["other_stops"]
    check(rep["reasons"] == []
          and (left["kinds"], left["n"], left["exceeded"], left["where"]) == ({"time_limit": 1}, 1, False, {"strong-a": [["agentic06", "time_limit"]]})
          and rep["models"]["strong-a"]["runs_ended_at_time_limit"] == 1 and rep["models"]["strong-a"]["unfinished"] == {}
          and ("agentic: OK\n  NOTE agentic: 1 of 54 generation(s) " + SAID + " (time_limit 1). That is within the rule on such stops "
               "(at most 10% of a suite's generations, and fewer than 2 in a suite of 6 tasks or fewer); " + STAYS + "\n") in text
          and "    runs that ended at their time limit between two turns: 1 of 18 (every generation in them finished; the rule on "
              "stops counts them)\n" in text,
          "a suite of 6 tasks, ONE run that ended at its time limit between two turns: within the rule, a NOTE that names it: "
          "%s\n%s" % (rep["reasons"], text[-520:]))
    rep = at_time_limit(ag, 2)                          # TWO of 54: the threshold of a six-task suite
    check(rep["reasons"] == ["stops: 2 of the 54 generation(s) of the suite (3.7%) " + SAID + " (time_limit 2) - a suite of 6 tasks or "
                             "fewer may hold fewer than 2 such generations (and no suite more than 10% of its generations). They are - "
                             "strong-a: agentic06 (time_limit) x2"]
          and rep["budget_counts"]["honest"] == calm["budget_counts"]["honest"] == 54 and rep["budget_verdict"] == "within"
          and rep["calls_rule"] == calm["calls_rule"]
          and [m["pass_rate"] for m in rep["models"].values()] == [m["pass_rate"] for m in calm["models"].values()],
          "a suite of 6 tasks, TWO runs that ended at their time limit between two turns: NOT OK, the reason names the model and "
          "the task, and the two runs stay in the counts of the budget rule and of the rule on tool calls: %s" % rep["reasons"])
    rep = at_time_limit(ag, 1, also=("aborted",))       # one run at its time limit and one engine abort: two stops of one rule
    check(rep["reasons"] == ["stops: 2 of the 54 generation(s) of the suite (3.7%) " + SAID + " (aborted 1, time_limit 1) - a suite of 6 "
                             "tasks or fewer may hold fewer than 2 such generations (and no suite more than 10% of its generations). They "
                             "are - strong-a: agentic06 (aborted), agentic06 (time_limit)"],
          "a suite of 6 tasks, one run at its time limit and one generation the engine aborted: the two are counted together: %s"
          % rep["reasons"])
    rep = at_time_limit(ag, 2, passing=True)            # runs that PASS on their files and ended at the time limit count as well
    check(len(rep["reasons"]) == 1 and rep["reasons"][0].startswith("stops: 2 of the 54 generation(s) of the suite (3.7%) " + SAID)
          and rep["reasons"][0].endswith("They are - strong-a: agentic01 (time_limit) x2")
          and rep["calls_rule"]["passing_runs"] == 27 and rep["models"]["strong-a"]["pass_rate"] == calm["models"]["strong-a"]["pass_rate"],
          "two PASSING runs that ended at their time limit: counted by the rule on stops, and still passing runs of the rule on "
          "tool calls: %s" % rep["reasons"])
    rep = at_time_limit(ag, 18)                         # a third of the runs
    every = tool_runs(ag)
    for r in every:
        r["meta"]["ended_by"] = "wall_clock"
    rep54 = verdict(ag, every)                          # EVERY run of the pilot
    check(len(rep["reasons"]) == 1 and rep["reasons"][0].startswith(
        "stops: 18 of the 54 generation(s) of the suite (33.3%) " + SAID + " (time_limit 18) - a suite may hold at most 10% such "
        "generations. They are - small: agentic02 (time_limit) x3, ")
          and len(rep54["reasons"]) == 1 and rep54["reasons"][0].startswith(
        "stops: 54 of the 54 generation(s) of the suite (100.0%) " + SAID + " (time_limit 54) - a suite may hold at most 10% such "
        "generations. They are - small: agentic01 (time_limit) x3, ")
          and [m["runs_ended_at_time_limit"] for m in rep54["models"].values()] == [18, 18, 18] and rep54["budget_counts"]["honest"] == 54
          and [m["pass_rate"] for m in rep54["models"].values()] == [m["pass_rate"] for m in calm["models"].values()],
          "a third of the agentic runs, and EVERY agentic run, ended at the time limit between two turns: NOT OK (until the check "
          "of 2026-12-09 such a pilot was OK, without a NOTE): %s / %s" % ([r[:200] for r in rep["reasons"]], [r[:200] for r in rep54["reasons"]]))
    # (the suite is not named "big": a row whose tier ends in "_big" is a retry row and is not scored)
    wide = make_suite("wide", 20, extra={"max_tool_calls": 20})         # a suite of more than 6 tasks is held to the share alone
    rep = at_time_limit(wide, 18)                       # exactly 10% of 180
    text = P.render({"wide": rep}, ["wide"])
    check(rep["reasons"] == [] and ("wide: OK\n  NOTE wide: 18 of 180 generation(s) " + SAID + " (time_limit 18). That is within the rule "
                                    "on such stops (at most 10% of a suite's generations); " + STAYS + "\n") in text,
          "18 of 180 runs that ended at their time limit are exactly 10%%: within the rule, a NOTE: %s\n%s" % (rep["reasons"], text[-400:]))
    rep = at_time_limit(wide, 19)                       # one more
    check(len(rep["reasons"]) == 1 and rep["reasons"][0].startswith(
        "stops: 19 of the 180 generation(s) of the suite (10.6%) " + SAID + " (time_limit 19) - a suite may hold at most 10% such "
        "generations. They are - strong-a: wide18 (time_limit) x3, "),
          "19 of 180 runs that ended at their time limit are above 10%%: NOT OK: %s" % [r[:260] for r in rep["reasons"]])
    rep = at_time_limit(wide, 17, also=("wall_clock",))  # 17 + 1 generation the wall clock cut: 18, within the rule
    text = P.render({"wide": rep}, ["wide"])
    check(rep["reasons"] == [] and rep["other_stops"]["kinds"] == {"time_limit": 17, "wall_clock": 1}
          and ("wide: OK\n  NOTE wide: 18 of 180 generation(s) " + SAID + " (time_limit 17, wall_clock 1). That is within the rule on such "
               "stops (at most 10% of a suite's generations); the cut and the aborted ones are in no count of the budget rule; " + STAYS + "\n") in text
          and rep["budget_counts"]["honest"] == 179,
          "17 runs at their time limit and one generation cut by the wall clock, of 180: within the rule, and the NOTE says which of "
          "them the budget rule counts: %s\n%s" % (rep["reasons"], text[-460:]))
    rep = at_time_limit(wide, 17, also=("wall_clock", "aborted"))
    check(len(rep["reasons"]) == 1 and rep["reasons"][0].startswith(
        "stops: 19 of the 180 generation(s) of the suite (10.6%) " + SAID + " (aborted 1, time_limit 17, wall_clock 1) - a suite may hold "
        "at most 10% such generations. They are - "),
          "17 runs at their time limit, one cut generation and one aborted one, of 180: above 10%% together: %s" % [r[:260] for r in rep["reasons"]])
    # not a run at its time limit: a stand failure that carries the word (no answer - "incomplete"); and a run that has a
    # kind of unfinished generation is counted once, under its kind
    rows = tool_runs(ag)
    rows[0] = dict(rows[0], ok_http=False, response="ERROR: timeout before the first response (3600 s)", eval_count=0,
                   meta=dict(rows[0]["meta"], ended_by="wall_clock"))
    rep = verdict(ag, rows)
    check(rep["other_stops"]["n"] == 0 and len(rep["reasons"]) == 1
          and rep["reasons"][0].startswith("incomplete: 1 of the 18 generation(s) of strong-a hold no answer because the stand failed"),
          "a stand failure is no run that ended at its time limit, whatever its meta.ended_by says: %s" % rep["reasons"])
    rows = tool_runs(ag)
    rows[-1].update(_kind="wall_clock", eval_count=400)
    rows[-1]["meta"]["ended_by"] = "wall_clock"
    rep = verdict(ag, rows)
    check(rep["reasons"] == [] and rep["other_stops"]["kinds"] == {"wall_clock": 1} and not rows[-1]["_ok"]
          and rep["models"]["small"]["runs_ended_at_time_limit"] == 0,
          "a run with a kind of unfinished generation is counted once, under its kind: %s / %s" % (rep["reasons"], rep["other_stops"]["kinds"]))
    check(P.ended_at_time_limit({"ok_http": True, "response": "x", "meta": {"ended_by": "wall_clock"}})
          and not P.ended_at_time_limit({"ok_http": True, "response": "x", "meta": {"ended_by": "wall_clock_cut"}})
          and not P.ended_at_time_limit({"ok_http": False, "response": "ERROR: x", "meta": {"ended_by": "wall_clock"}})
          and not P.ended_at_time_limit({"response": "x"}) and not P.ended_at_time_limit({"response": "x", "meta": "wall_clock"})
          and not P.ended_at_time_limit({"response": "x", "meta": {"ended_by": ["wall_clock"]}}),
          "ended_at_time_limit reads meta.ended_by of a row that is no stand failure")
    # incomplete pilots
    rows = [r for r in pilot_rows(s) if not (r["model"] == "small" and r["test_id"] in s.ids[10:])]
    rep = verdict(s, rows)
    check(any(r.startswith("incomplete: small - incomplete: 10 of 20 tasks attempted") for r in rep["reasons"]), "a model that stopped half-way: %s" % rep["reasons"])
    rep = verdict(s, pilot_rows(s, rates=(0.8, 0.3), models=("strong-a", "small")))
    check(rep["reasons"] == ["incomplete: 2 model(s) piloted, the pilot is 3"], "two models: %s" % rep["reasons"])
    check(verdict(s, pilot_rows(s, rates=(0.8, 0.3), models=("strong-a", "small")), min_models=2)["reasons"] == [], "--min-models 2")
    z = make_suite("z", 10)
    both = P.check([s, z], {"s": pilot_rows(s), "z": pilot_rows(z, models=("strong-a", "strong-b"), rates=(0.8, 0.6))})
    check(any(r == "incomplete: small has no rows in this suite" for r in both["z"]["reasons"]) and both["s"]["reasons"] == [],
          "a pilot model without rows in one suite: %s" % both["z"]["reasons"])
    none = P.check([s, z], {"s": pilot_rows(s), "z": None})
    check(none["z"]["reasons"] == ["incomplete: no results file, no row"], "a suite without a results file: %s" % none["z"]["reasons"])
    rows = pilot_rows(s)
    for r in rows:
        if r["model"] == "small":
            r["meta"] = dict(r["meta"], num_predict=5000)
    rep = verdict(s, rows)
    check(any("rows generated under other limits" in r for r in rep["reasons"]), "rows under another budget: %s" % rep["reasons"])
    check(P.percentile(list(range(1, 21)), 95) == 19 and P.percentile([4, 9], 95) == 9 and P.percentile(list(range(1, 101)), 95) == 95,
          "nearest-rank percentiles")
    return ag, agentic_rows


def without(row, *keys):
    """The row with these meta fields removed."""
    return dict(row, meta=dict((k, v) for k, v in row["meta"].items() if k not in keys))


def part_pilot_evidence(ag, agentic_rows):
    section("pilot_check.py: a rule whose evidence is missing is a reason, never a silent OK")
    s = make_suite("s", 20)

    def starts(rep, *prefixes):
        """The reasons are exactly these, by their beginnings, in any order."""
        got = sorted(rep["reasons"])
        return len(got) == len(prefixes) and all(g.startswith(p) for g, p in zip(got, sorted(prefixes)))
    # ---- context: the prompt tokens the engine counted
    rep = verdict(s, pilot_rows(s, prompt=None))
    check(starts(rep, "context: not measured - no row of 20 task(s) carries the engine's prompt count (s01, s02, s03 and 17 more)"),
          "rows without any engine prompt count: %s" % rep["reasons"])
    text = P.render({"s": rep}, ["s"])
    check("tasks WITHOUT an engine prompt count from any model: s01" in text and "engine prompt count on 0 of the 20 task(s) attempted" in text
          and text.rstrip().splitlines()[-1].startswith("s: NOT OK - context: not measured"), "the report shows what was not measured")
    for spelled in (3200, "3200", 3200.0, "3200.0"):
        rows = pilot_rows(s)
        rows[7]["meta"] = dict(rows[7]["meta"], prompt_tokens=spelled)
        rep = verdict(s, rows)
        check(starts(rep, "context: measured prompt 3200 tokens + budget 1000 exceed num_ctx 4000 by 200"),
              "a prompt count written as %r: %s" % (spelled, rep["reasons"]))
    rep = verdict(s, [dict(r, meta=dict(r["meta"], prompt_tokens="many")) for r in pilot_rows(s)])
    check(starts(rep, "context: not measured - no row of 20 task(s)"), "a count that cannot be read is no count: %s" % rep["reasons"])
    rep = verdict(s, [dict(r, meta=dict(r["meta"], prompt_tokens=0)) for r in pilot_rows(s)])
    check(starts(rep, "context: not measured - no row of 20 task(s)"), "a count of zero is no count: %s" % rep["reasons"])
    # one model without counts, the others with: its tokenizer is its own
    rows = [without(r, "prompt_tokens") if r["model"] == "small" else r for r in pilot_rows(s)]
    rep = verdict(s, rows)
    check(starts(rep, "context: not measured for small - its rows of 20 task(s) carry no engine prompt count (s01, s02, s03 and 17 more)"),
          "one pilot model without prompt counts: %s" % rep["reasons"])
    check(rep["models"]["small"]["tasks_with_prompt_count"] == 0 and rep["models"]["strong-a"]["tasks_with_prompt_count"] == 20
          and rep["tasks_without_prompt_count"] == [], "prompt counts per model")
    # one row of a (model, task) pair with a count is enough
    rows = [r if r["sample"] == 1 else without(r, "prompt_tokens") for r in pilot_rows(s)]
    check(verdict(s, rows)["reasons"] == [], "the count on one sample of each cell measures the cell's prompt")
    # a SHORT prompt on which a model has only an aborted generation is left to the other models' counts ...
    rows = pilot_rows(s, k=1)
    for i, r in enumerate(rows):
        if r["model"] == "small" and r["test_id"] == "s15":
            rows[i] = without(dict(r, _kind="aborted", _ok=False, eval_count=None, done_reason=None), "prompt_tokens")
    rep = verdict(s, rows)
    check(rep["reasons"] == [] and rep["models"]["small"]["tasks_with_prompt_count"] == 19 and rep["models"]["small"]["unfinished"] == {"aborted": 1},
          "a short prompt with one aborted generation of one model: %s" % rep["reasons"])
    # ... a LONG one is not: every pilot model needs its own count there
    lp = make_suite("s", 20, budget=16000, num_ctx=81920, extra={"prompt_tokens_estimated": {"chars_div_3_6": 49000, "pessimistic": 59800}})
    rows = [dict(r, meta=dict(r["meta"], num_predict=16000)) for r in pilot_rows(lp, k=1, tokens=lambda m, i, k: 4000, prompt=61000)]
    check(verdict(lp, rows)["reasons"] == [], "the long-prompt pilot at one sample is OK when everything is there")
    for i, r in enumerate(rows):
        if r["model"] == "small" and r["test_id"] == "s15":
            rows[i] = without(dict(r, _kind="aborted", _ok=False, eval_count=None, done_reason=None), "prompt_tokens")
    rep = verdict(lp, rows)
    check(starts(rep, "context: not measured for small - its rows of 1 task(s) carry no engine prompt count (s15)"),
          "a long prompt one model has no count for: %s" % rep["reasons"])
    entry = [x for x in rep["long_prompts"] if x["test"] == "s15"][0]
    check(entry["models_without_count"] == ["small"] and "s15: estimated 59800, the engine counted 61000; with the budget of 16000 in a "
          "context of 81920: fits; NO count for small" in P.render({"s": rep}, ["s"]), "the long prompt is listed with the model that has no count")
    # long by another model's count, though the tests file holds no estimate
    bare = make_suite("s", 20, budget=16000, num_ctx=81920)
    rows = [dict(r, meta=dict(r["meta"], num_predict=16000)) for r in pilot_rows(bare, k=1, tokens=lambda m, i, k: 4000, prompt=30000)]
    for i, r in enumerate(rows):
        if r["model"] == "small" and r["test_id"] == "s15":
            rows[i] = without(dict(r, _kind="aborted", _ok=False, eval_count=None, done_reason=None), "prompt_tokens")
    check(starts(verdict(bare, rows), "context: not measured for small - its rows of 1 task(s)"), "a prompt is long by what the other models counted")
    # ---- budget: finished answers and their token counts
    rows = pilot_rows(s)
    for r in rows:
        if r["model"] == "strong-b":
            del r["eval_count"]
    rep = verdict(s, rows)
    check(starts(rep, "budget: not judged - 60 finished answer(s) of strong-b carry no token count (s01, s02, s03 and 17 more)"),
          "finished answers without a token count: %s" % rep["reasons"])
    check("finished answers WITHOUT a token count: 60" in P.render({"s": rep}, ["s"]), "and the report shows them")
    rows = pilot_rows(s)
    del rows[0]["eval_count"]
    rep = verdict(s, rows)
    check(starts(rep, "budget: not judged - 1 finished answer(s) of strong-a carry no token count (s01)"),
          "one finished answer without a token count: %s" % rep["reasons"])
    rows = pilot_rows(s)
    for r in rows:
        r["eval_count"] = str(r["eval_count"])
    check(verdict(s, rows)["reasons"] == [], "token counts written as text are counts")
    rows = pilot_rows(s, tokens=lambda m, i, k: 701)
    for r in rows:
        r["eval_count"] = float(r["eval_count"])
    rep = verdict(s, rows)
    check(len(rep["reasons"]) == 3 and all(r.startswith("budget: too tight for") for r in rep["reasons"]), "token counts written as floats are judged: %s" % rep["reasons"])
    rows = pilot_rows(s)
    for r in rows:
        if r["model"] == "small":
            r.update(_kind="cap", _ok=False, eval_count=BUDGET, response="let me check again.\n" * 600)
    rep = verdict(s, rows)
    check(starts(rep, "budget: not judged - small has no finished answer with a token count", "floor: small scores 0%"),
          "a model whose every generation looped into the budget: %s" % rep["reasons"])
    # ---- generations that hold no answer
    rows, n = pilot_rows(s), 0
    for i, r in enumerate(rows):
        if r["model"] == "small" and r["sample"] == 3 and n < 15:
            rows[i] = dict(r, ok_http=False, response="ERROR: timed out", eval_count=0, done_reason="", meta={"engine": "ollama"})
            n += 1
    rep = verdict(s, rows)
    check(starts(rep, "incomplete: 15 of the 60 generation(s) of small hold no answer because the stand failed"),
          "15 of 60 generations are error rows: %s" % rep["reasons"])
    check(rep["models"]["small"]["stand_failures"] == 15 and rep["models"]["small"]["empty_replies"] == 0
          and "generations without an answer: 15 of 60 - 15 stand failure(s)" in P.render({"s": rep}, ["s"]), "the report shows the error rows")
    rows = pilot_rows(s)
    rows[2] = dict(rows[2], response="ERROR: the connection was closed")           # ok_http true, the runner's error text
    check(starts(verdict(s, rows), "incomplete: 1 of the 60 generation(s) of strong-a hold no answer"), "an ERROR text is a stand failure too")
    rows, n = pilot_rows(s), 0
    for r in rows:
        if r["model"] == "small" and r["sample"] == 3 and n < 4:
            r["response"] = ""
            n += 1
    rep = verdict(s, rows)
    check(rep["reasons"] == [] and rep["models"]["small"]["empty_replies"] == 4 and any("small gave 4 empty replies" in x for x in rep["notes"])
          and "generations without an answer: 4 of 60 - 0 stand failure(s) (transport failure or time limit), 4 empty replies"
          in P.render({"s": rep}, ["s"]), "empty replies are the model's: shown, failed samples, not a reason: %s / %s" % (rep["reasons"], rep["notes"]))
    check(P.is_stand_failure({"ok_http": False, "response": "x"}) and P.is_stand_failure({"ok_http": True, "response": "ERROR: x"})
          and not P.is_stand_failure({"ok_http": True, "response": ""}) and not P.is_stand_failure({"response": "an answer"}), "is_stand_failure")
    # ---- calls: the suite with a tool-call limit
    rep = verdict(ag, agentic_rows(lambda r: 9, tool_calls=DROP))
    check(starts(rep, "calls: not judged - 15 passing run(s) of strong-a record no tool calls or no limit",
                 "calls: not judged - 9 passing run(s) of strong-b record no tool calls or no limit",
                 "calls: not judged - 3 passing run(s) of small record no tool calls or no limit"),
          "passing runs that record no tool calls: %s" % rep["reasons"])
    check("passing runs WITHOUT recorded tool calls or limit: 15" in P.render({"agentic": rep}, ["agentic"]), "and the report shows them")
    for spelled in ("19", 19.0, "19.0"):
        rep = verdict(ag, agentic_rows(lambda r: spelled))
        check(starts(rep, "calls: the 95th percentile of the tool calls used by passing runs is 95% of the limit of 20"),
              "tool calls written as %r: %s" % (spelled, rep["reasons"]))
    for spelled in ("20", 20.0):
        check(verdict(ag, agentic_rows(lambda r: 9, max_tool_calls=spelled))["reasons"] == [], "a limit written as %r is the limit" % (spelled,))
    rep = verdict(ag, agentic_rows(lambda r: 18, max_tool_calls=DROP))
    check(starts(rep, "calls: the 95th percentile of the tool calls used by passing runs is 90% of the limit of 20"),
          "a run that names no limit is held to the test's: %s" % rep["reasons"])
    rows = agentic_rows(lambda r: 9)
    for r in rows:
        r["_ok"] = False
    rep = verdict(ag, rows)
    check(starts(rep, "calls: not judged - no pilot run passed", "floor: small scores 0%", "floor: strong-a scores 0%", "floor: strong-b scores 0%"),
          "no run passed: %s" % rep["reasons"])
    # ---- context of a multi-turn run: the largest prompt the engine counted
    for spelled in (DROP, 0, None, "none"):
        rep = verdict(ag, agentic_rows(lambda r: 9, peak_prompt_tokens=spelled))
        check(starts(rep, "context: not measured - 18 finished run(s) of small record no engine prompt count",
                     "context: not measured - 18 finished run(s) of strong-a record no engine prompt count",
                     "context: not measured - 18 finished run(s) of strong-b record no engine prompt count"),
              "agentic runs whose peak prompt count is %s: %s" % ("absent" if spelled is DROP else repr(spelled), rep["reasons"]))
    rep = verdict(ag, agentic_rows(lambda r: 9, peak_prompt_tokens="2600"))
    check(rep["reasons"] == [] and abs(rep["models"]["small"]["peak_prompt_share_max"] - 0.65) < 1e-12, "a peak prompt count written as text")
    check("largest prompt of a turn, share of the context: at most 65%; finished runs WITHOUT an engine prompt count: 0"
          in P.render({"agentic": rep}, ["agentic"]), "the report shows the largest prompt of a turn")
    rows = agentic_rows(lambda r: 9)
    rows[4]["meta"]["ctx_pressure"] = True
    rep = verdict(ag, rows)
    check(rep["reasons"] == [] and any("1 run(s) are flagged ctx_pressure" in x for x in rep["notes"]), "ctx_pressure is a note: %s" % rep["notes"])
    # a prompt LARGER than the context of the task: the run had another context than the suite's - a reason since
    # 2026-12-11 (external audit, 1.4; before, its share of 112% was collected and nothing was said)
    rows = agentic_rows(lambda r: 9)
    rows[4]["meta"]["peak_prompt_tokens"] = 4500
    rep = verdict(ag, rows)
    check(len(rep["reasons"]) == 1 and rep["reasons"][0].startswith(
              "context: the largest prompt of a turn, 4500 tokens, is above the task's num_ctx 4000 by 500 (")
          and "the run had a larger context than the suite's" in rep["reasons"][0],
          "a peak prompt of 4500 tokens against a context of 4000 is a reason: %s" % rep["reasons"])
    check(verdict(ag, agentic_rows(lambda r: 9, peak_prompt_tokens=4000))["reasons"] == [],
          "a peak prompt exactly at the context of the task is not above it")
    # ---- the sampling arm, in the words of aggregate.py
    rows = pilot_rows(s)                                         # labelled vendor_declared
    for word in (None, "unpinned", "vendor_declared", "engine_default", "vendor", "Vendor_Declared "):
        rep = verdict(s, rows, arm=word)
        check(rep["reasons"] == [] and len(rep["models"]) == 3, "--arm %r on rows labelled vendor_declared: %s" % (word, rep["reasons"]))
    rep = verdict(s, rows, arm="protocol")
    check(rep["reasons"] == ["incomplete: no row of sampling arm 'protocol' (the file holds: unpinned 180)"],
          "an arm the file does not hold: %s" % rep["reasons"])
    check(verdict(s, [])["reasons"] == ["incomplete: the results file holds no row"], "an empty results file")
    # ---- a recorded budget that is not positive (-1, an engine's "no limit"): the answer is measured against
    # nothing - not against -1, and not against the budget of the test by a silent fallback. (With the five
    # real checkers such a row is damaged and its cell is not scored at all; this is a suite without damaged().)
    rows = pilot_rows(s)
    rows[0]["meta"] = dict(rows[0]["meta"], num_predict=-1)
    rep = verdict(s, rows)
    check(starts(rep, "incomplete: strong-a has rows generated under other limits than the suite's (meta.num_predict -1 is not a positive "
                      "budget in 1 row(s))",
                 "budget: not judged - 1 finished answer(s) of strong-a have no token budget to be measured against (s01)")
          and rep["models"]["strong-a"]["finished_without_budget"] == 1 and rep["models"]["strong-a"]["budget_counts"]["honest"] == 59
          and "finished answers WITHOUT a token budget to be measured against: 1" in P.render({"s": rep}, ["s"]),
          "a row recorded under budget -1: not measured against the budget of the test: %s" % rep["reasons"])
    # ---- the numbers of the TESTS file the two rules are measured against
    no_ctx = make_suite("s", 20, num_ctx=None)
    rep = verdict(no_ctx, pilot_rows(no_ctx))
    check(rep["reasons"] == ["context: not judged - the tests file names no context for 20 task(s) (s01, s02, s03 and 17 more)"],
          "a tests file without num_ctx: %s" % rep["reasons"])
    no_budget = make_suite("s", 20, budget=None)
    rep = verdict(no_budget, pilot_rows(no_budget))                # the rows name their own budget of 1000
    check(rep["reasons"] == ["budget: not judged - the tests file names no token budget for 20 task(s) (s01, s02, s03 and 17 more)"],
          "a tests file without budget_tokens: %s" % rep["reasons"])


# =============================================================================================
# The external audit of 2026-12-11 (statistics): a regression test for every claim that was fixed
# =============================================================================================
FIVE_SIZES = (("coding", 30), ("reasoning", 28), ("text", 22), ("longctx_code", 6), ("agentic", 6))


def five_suites():
    """Constructed suites with the names and sizes of Benchmark v2.0 (so the headline weights apply)."""
    return [make_suite(name, n) for name, n in FIVE_SIZES]


def table_of(suites, models, k=3, **kw):
    """models: {name: {suite: {test id: passes}}} -> build_table."""
    rows = dict((s.name, []) for s in suites)
    for name, per in models.items():
        for s in suites:
            rows[s.name] += make_rows(name, s, per[s.name], k=k)
    return A.build_table(suites, rows, **kw)


def part_audit_1211_league():
    section("external audit 2026-12-11, 1.1: the league rule - co-leaders, Holm, a league that reaches down by I")
    # Holm's adjustment by hand
    check(A.holm_adjusted([0.01, 0.04, 0.03]) == [0.03, 0.06, 0.06] and A.holm_adjusted([None, 0.01]) == [None, 0.02]
          and A.holm_adjusted([0.02, 0.02]) == [0.04, 0.04] and A.holm_adjusted([0.6, 0.7]) == [1.0, 1.0] and A.holm_adjusted([]) == [],
          "holm_adjusted: [0.01, 0.04, 0.03] -> [0.03, 0.06, 0.06]; a missing p stays missing and counts as 1; equal p, equal "
          "adjusted p; capped at 1: %s" % A.holm_adjusted([0.01, 0.04, 0.03]))
    suites = five_suites()
    by = dict((s.name, s) for s in suites)
    base = dict((s.name, dict((tid, 3 if i < round(0.75 * len(s.ids)) else 0) for i, tid in enumerate(s.ids))) for s in suites)

    def variant(**changes):                       # changes: {suite: {task index: passes}}
        out = dict((name, dict(v)) for name, v in base.items())
        for name, ch in changes.items():
            for i, c in ch.items():
                out[name][by[name].ids[i]] = c
        return out
    # 1.1.a, THE INVERSION. "B" loses 8 coding tasks, all one way (p = 2/256); "C" loses 16 reasoning tasks and wins 7
    # (p about 0.09) and has the lower I. Under the rule of 2026-12-08 B (the higher I) was league 2 and C league 1,
    # printed above it. Now B is separated on its own, C is not, and the league reaches down to C.
    reasoning_pass = [i for i in range(28) if base["reasoning"][by["reasoning"].ids[i]] == 3]
    reasoning_fail = [i for i in range(28) if base["reasoning"][by["reasoning"].ids[i]] == 0]
    models = {"A": base, "B": variant(coding=dict((i, 0) for i in range(8))),
              "C": variant(reasoning=dict([(i, 0) for i in reasoning_pass[:16]] + [(i, 3) for i in reasoning_fail[:7]]))}
    t = table_of(suites, models)
    m = dict((r["model"], r) for r in t["models"])
    pa = dict((name, dict((s, m[name]["suites"][s]["p"]) for s in m[name]["suites"])) for name in "ABC")
    old_b = A.paired_difference(pa["A"], pa["B"], t["weights"], "A", "B")
    old_c = A.paired_difference(pa["A"], pa["C"], t["weights"], "A", "C")
    check(m["A"]["I"] > m["B"]["I"] > m["C"]["I"] and old_b["separated"] and not old_c["separated"]
          and abs(old_b["p"] - 2 / 256.0) < 1e-12 and old_c["p"] > 0.05,
          "the inversion of the audit: B (higher I) is separated from the leader on its own, C (lower I) is not - under the rule "
          "of 2026-12-08 B was league 2 below C in league 1: I %s, p %s / %s"
          % ([round(m[x]["I"], 4) for x in "ABC"], old_b["p"], old_c["p"]))
    check([r["model"] for r in t["models"]] == ["A", "B", "C"] and all(m[x]["league"] == 1 for x in "ABC")
          and m["B"]["vs_leader"]["separated_alone"] and not m["B"]["vs_leader"]["separated"]
          and abs(m["B"]["vs_leader"]["p_holm"] - 2 * 2 / 256.0) < 1e-12 and not m["C"]["vs_leader"]["separated_alone"]
          and m["B"]["vs_leader"]["because"].startswith("separated from A on its own (p 0.007812, 0.01562 adjusted by Holm), but a model "
                                                         "with a lower I is not"),
          "... now the league reaches down to C: A, B, C in league 1 in the order of I, B marked separated on its own: %s"
          % dict((x, (m[x]["league"], m[x]["vs_leader"].get("because"))) for x in "ABC"))
    row_b = next(ln for ln in A.render_markdown(t).splitlines() if ln.startswith("| 1 | B |"))
    check("- separated on its own, in the league because a model with a lower I is not separated" in row_b,
          "the printed row of B says why a model that is separated on its own is in league 1: %s" % row_b)
    # 1.1.a2: C is below the margin (I_A - I_C = 0.080) but in league 1 - it needs k = 5 as B and A do
    check(m["A"]["I"] - m["C"]["I"] > 0.05 and t["stage_two"]["needs_k"] == ["A", "B", "C"] and t["stage_two"]["below"] == [],
          "stage two takes league 1 whole: C, below the margin, needs k = 5: %s" % t["stage_two"])
    # 1.1.b, THE TIE-BREAK. X and Y have the same I (they swap eight coding tasks); Mid_M is Y with six more coding tasks
    # lost. Under the rule of 2026-12-08 the name that sorts first led, and Mid_M was league 1 under one pair of names
    # and league 2 under the other. Now X and Y are co-leaders and Mid_M's league does not depend on the names.
    x = base
    y = variant(coding=dict([(i, 0) for i in range(8)] + [(i, 3) for i in range(22, 30)]))
    mid = dict((name, dict(v)) for name, v in y.items())
    for i in range(8, 14):
        mid["coding"][by["coding"].ids[i]] = 0
    seen = []
    for xn, yn in (("Alpha_X", "Zeta_Y"), ("Zeta_X", "Alpha_Y")):
        tt = dict((r["model"], r) for r in table_of(suites, {xn: x, yn: y, "Mid_M": mid})["models"])
        seen.append((tt[xn]["league"], tt[yn]["league"], tt["Mid_M"]["league"], tt[xn]["vs_leader"]["is_leader"],
                     tt[yn]["vs_leader"]["is_leader"], sorted(tt["Mid_M"]["vs_leader"]["co_leaders"]) == sorted([xn, yn]),
                     round(tt["Mid_M"]["vs_leader"]["p"], 12)))
    check(seen[0] == seen[1] and seen[0][:5] == (1, 1, 1, True, True) and seen[0][5],
          "two models with the same I are co-leaders, and the league of a third does not depend on their names: %s" % seen)
    # no model of a lower league has a higher I than a model of a higher one - on pools drawn at random
    rnd = random.Random(20261211)
    w = A.default_weights([s.name for s in suites])
    inversions, pools = 0, 0
    for _ in range(12):
        pools += 1
        q = dict((s.name, [rnd.random() for _ in s.ids]) for s in suites)
        p = {}
        for j in range(8):
            shift = rnd.choice((0.0, 0.0, 0.1, 0.25))
            p["m%d" % j] = dict((s.name, dict((tid, sum(1 for _ in range(3) if rnd.random() < max(0.0, qq - shift)) / 3.0)
                                               for tid, qq in zip(s.ids, q[s.name]))) for s in suites)
        ranked = [{"model": name, "I": A.weighted_score(v, w)} for name, v in p.items()]
        ranked.sort(key=lambda r: (-r["I"], r["model"]))
        memo = {}

        def versus(a, b, _p=p, _memo=memo):
            if (a, b) not in _memo:
                _memo[(a, b)] = A.paired_difference(_p[a], _p[b], w, a, b, 300)
            return _memo[(a, b)]
        A.assign_leagues(ranked, versus)
        inversions += sum(1 for r1 in ranked for r2 in ranked if r1["league"] < r2["league"] and r1["I"] < r2["I"] - 1e-12)
    check(inversions == 0, "%d pools of eight models with real differences: %d pair(s) where a model of a lower league has a higher I"
          % (pools, inversions))
    # 1.1.c, THE ERROR UNDER THE NULL. Pools of ten models that do not differ (every task's chance drawn uniformly, 92
    # tasks, k = 3, 300 replicates, 150 pools, a fixed seed): the rule of 2026-12-08 split them into two or more leagues
    # in 100 of 150, the rule of 2026-12-11 in 19. Reduced, not removed: the rest is the leader's selection, which Holm
    # does not cover - a known limit, THE LEAGUE in aggregate.py. The bounds leave room: under 16 seeds the counts were
    # 11 to 26 of 150 now and 74 to 100 before (60 pools, the first version of this check, gave 14 against a bound of 15).
    rnd = random.Random(20261211)
    names = [s.name for s in suites]
    old_split = new_split = 0
    runs = 150
    sizes = dict(FIVE_SIZES)
    for _ in range(runs):
        q = dict((s, [rnd.random() for _ in range(n)]) for s, n in FIVE_SIZES)
        p = {}
        for j in range(10):
            p["m%02d" % j] = dict((s, dict(("%s%02d" % (s[:2], i), sum(1 for _ in range(3) if rnd.random() < qq) / 3.0)
                                           for i, qq in enumerate(q[s]))) for s in sizes)
        ranked = [{"model": name, "I": A.weighted_score(v, w)} for name, v in p.items()]
        ranked.sort(key=lambda r: (-r["I"], r["model"]))
        memo = {}

        def versus(a, b, _p=p, _memo=memo):
            if (a, b) not in _memo:
                _memo[(a, b)] = A.paired_difference(_p[a], _p[b], w, a, b, 300)
            return _memo[(a, b)]
        lead = ranked[0]["model"]
        old_split += 1 if any(versus(lead, r["model"])["separated"] for r in ranked[1:]) else 0
        A.assign_leagues(ranked, versus)
        new_split += 1 if any(r["league"] != 1 for r in ranked) else 0
    check(names == list(sizes) and old_split >= 0.4 * runs and new_split <= 0.25 * runs and 2 * new_split <= old_split,
          "pools of ten equal models split into two or more leagues: %d of %d under the rule of 2026-12-08, %d of %d now "
          "(at most a quarter, and at most half the old count; still above the 5%% of one comparison - a known limit)"
          % (old_split, runs, new_split, runs))
    print("      equal models, ten per pool: split in %d of %d pools (rule of 2026-12-08: %d)" % (new_split, runs, old_split))


def part_audit_1211_interval():
    section("external audit 2026-12-11, 1.2: the interval of I - the scaling by sqrt(n/(n-1)) and the binomial floor")
    vals = A._inflated([0.0, 1.0])
    check(abs(vals[0] - (0.5 - 0.5 * math.sqrt(2))) < 1e-12 and abs(vals[1] - (0.5 + 0.5 * math.sqrt(2))) < 1e-12
          and A._inflated([0.7]) == [0.7] and A._inflated([]) == [],
          "_inflated scales the deviations of a suite by sqrt(n/(n-1)): %s" % vals)
    check(abs(A.suite_floor([1.0] * 6, 3) - (18.5 / 19.0) * (0.5 / 19.0) / 18.0) < 1e-15
          and abs(A.suite_floor([0.0] * 6, 3) - A.suite_floor([1.0] * 6, 3)) < 1e-15
          and A.infer_k([0.0, 1.0]) == 1 and A.infer_k([0.2, 0.4]) == 5 and A.infer_k([1 / 3.0, 1.0]) == 3,
          "suite_floor is pbar (1 - pbar) / (n k), pbar = (passes + 1/2) / (n k + 1); infer_k reads k from the fractions")
    # a model that passed every sample of all 92 tasks: [1, 1] until 2026-12-11; now its lower bound is below 1
    suites = five_suites()
    perfect = dict((s.name, all_pass(s)) for s in suites)
    t = table_of(suites, {"perfect": perfect, "other": dict((s.name, all_pass(s, fail=s.ids[:1])) for s in suites)})
    pm = model_of(t, "perfect")
    check(pm["I"] == 1.0 and pm["interval"][1] == 1.0 and 0.95 < pm["interval"][0] < 0.999,
          "a model that passed every sample of every task gets an interval below 1: %s" % pm["interval"])
    # coverage near the ceiling, a small version of the grid of 2026-12-11: 99% of the tasks always solved, the others
    # with a chance of 0.3, k = 3, 150 runs. The bootstrap without the floor covers the score of that population in about
    # 60% of runs (it has no width when no unsolved task is drawn); with it, in about all.
    rnd = random.Random(1211)
    w = A.default_weights([s for s, _ in FIVE_SIZES])
    truth = sum(w[s] * (0.99 + 0.01 * 0.3) for s, _ in FIVE_SIZES)
    hit_floor = hit_plain = 0
    runs = 150
    for j in range(runs):
        p = {}
        for s, n in FIVE_SIZES:
            p[s] = dict(("%s%02d" % (s, i), (3 if rnd.random() < 0.99 else sum(1 for _ in range(3) if rnd.random() < 0.3)) / 3.0)
                        for i in range(n))
        _, lo, hi = A.score_interval(p, w, "run%d" % j, replicates=400, k_by_suite=dict((s, 3) for s, _ in FIVE_SIZES))
        hit_floor += 1 if lo - 1e-12 <= truth <= hi + 1e-12 else 0
        _, lo, hi = A.score_interval(p, w, "run%d" % j, replicates=400, floor=False)
        hit_plain += 1 if lo - 1e-12 <= truth <= hi + 1e-12 else 0
    check(hit_floor >= 0.9 * runs and hit_plain <= 0.75 * runs,
          "near the ceiling the interval covers the population's score in %d of %d runs (without the floor %d)" % (hit_floor, runs, hit_plain))
    print("      99%% of the tasks always solved: covered in %d of %d runs, %d without the floor" % (hit_floor, runs, hit_plain))


def part_audit_1211_conditions():
    section("external audit 2026-12-11, 1.4 to 1.7: context, weight 0, labels, transport failures, the cache")
    # ---- 1.4: the context a row records
    s = make_suite("s", 4, num_ctx=4000)
    test = s.tests[0]
    row = make_rows("m", s, all_pass(s))[0]
    check(A.default_conditions(test, dict(row, meta=dict(row["meta"], num_ctx=2000))) == "context 2000, the suite's is 4000"
          and A.default_conditions(test, dict(row, meta=dict(row["meta"], num_ctx=4000))) is None
          and A.default_conditions(test, dict(row, meta=dict(row["meta"], num_ctx="4000"))) is None
          and A.default_conditions(test, dict(row, meta=dict(row["meta"], num_ctx=8000))) is None
          and "cannot be read" in (A.default_conditions(test, dict(row, meta=dict(row["meta"], num_ctx="64k"))) or "")
          and A.default_conditions(test, row) is None,
          "a recorded context below the test's is another limit; the same, a larger one or none recorded is not")
    ag_test = {"id": "a01", "budget_tokens": BUDGET, "num_ctx": 65536, "max_tool_calls": 20}
    ag_row = {"model": "m", "test_id": "a01", "sample": 1, "ok_http": True, "response": "Done.", "eval_count": 300,
              "meta": {"max_tokens": BUDGET, "max_tool_calls": 20, "tool_calls": 7, "engine": "ollama", "num_ctx": 65536,
                       "server_ctx": 65536, "ctx_loaded": 65536}}
    said = [A.agentic_conditions(ag_test, dict(ag_row, meta=dict(ag_row["meta"], **extra))) for extra in (
        {}, {"ctx_warning": "model package declares num_ctx 4096; the server's 65536 does not apply"}, {"model_num_ctx": 4096},
        {"ctx_loaded": 32768}, {"ctx_loaded": "all"}, {"ctx_warning": "  "}, {"model_num_ctx": 131072})]
    check(said[0] is None and "warned about the context" in (said[1] or "") and said[2] == "context 4096 (meta.model_num_ctx), the suite's is 65536"
          and said[3] == "context 32768 (meta.ctx_loaded), the suite's is 65536" and "cannot be read" in (said[4] or "")
          and said[5] is None and said[6] is None,
          "agentic: a ctx_warning, or a model_num_ctx / ctx_loaded below the test's context, is another limit: %s" % said)
    ag = A.Suite("agentic", [dict(ag_test, id="a%02d" % i) for i in range(1, 4)], lambda t, r: (True, "constructed"),
                 lambda t, r: None, conditions=A.agentic_conditions)
    rows = []
    for i in range(1, 4):
        for k in (1, 2, 3):
            rows.append(dict(ag_row, test_id="a%02d" % i, sample=k, meta=dict(ag_row["meta"])))
    rows[4]["meta"]["ctx_truncated_suspect"] = "prompt tokens fell from 9000 to 4000"
    entry = A.score_all([ag], {"agentic": rows})[0]["agentic"]["m"]
    t = A.build_table([ag], {"agentic": rows})
    check("a02" in entry["errors"] and "a02" not in entry["cells"] and entry["ctx_cut"] == {"a02": 1}
          and "cut by the engine's context" in entry["errors"]["a02"] and not model_of(t, "m")["ranked"],
          "a scored agentic run the engine's context cut is no failed sample: its cell is not scored and the model is "
          "incomplete: %s / %s" % (entry["errors"], model_of(t, "m")["why_unranked"]))
    # ---- the owner's decision of 2026-12-14: a smaller context is other limits only when the run could have needed more.
    # The case it was made for: a model whose largest context is 40960, loaded with it although the server asks for
    # 65536; its largest prompt 8929 tokens, the budget 32000
    warn = "/api/ps reports the model loaded with context 40960, not 65536"
    warned = "the wrapper warned about the context of the run (%s)" % warn
    sm_test = {"id": "a01", "budget_tokens": 32000, "num_ctx": 65536, "max_tool_calls": 20}
    sm_row = {"model": "m", "test_id": "a01", "sample": 1, "ok_http": True, "response": "Done.", "eval_count": 5000,
              "meta": {"max_tokens": 32000, "max_tool_calls": 20, "tool_calls": 7, "engine": "ollama", "num_ctx": 65536,
                       "server_ctx": "65536", "ctx_loaded": "40960", "model_num_ctx": None, "ctx_warning": warn,
                       "peak_prompt_tokens": 8929, "usage_estimated": False, "ended_by": "final_answer"}}

    def sm(drop=(), **extra):
        meta = dict(sm_row["meta"], **extra)
        for key in drop:
            meta.pop(key, None)
        return A.agentic_conditions(sm_test, dict(sm_row, meta=meta))
    said = {"a": sm(), "b": sm(peak_prompt_tokens=9000), "c": sm(drop=("peak_prompt_tokens",)), "d": sm(usage_estimated=True),
            "e": sm(ctx_truncated_suspect="prompt tokens fell from 9000 to 4000"), "f": sm(ctx_loaded="all"),
            "f2": sm(drop=("ctx_warning",), ctx_loaded="all"), "edge": sm(peak_prompt_tokens=8960), "over": sm(peak_prompt_tokens=8961),
            "g": sm(drop=("ctx_warning", "ctx_loaded"), model_num_ctx=4096, peak_prompt_tokens=100),
            "cut": sm(ended_by="wall_clock_cut"), "larger": sm(ctx_loaded=131072), "d2": sm(drop=("usage_estimated",)),
            "spent": A.agentic_conditions(sm_test, dict(sm_row, eval_count=33000)),
            # an ending after which a request was left unanswered, or none recorded, or one the harness does not write
            "noend": sm(drop=("ended_by",)), "unknown": sm(ended_by="stopped"),
            "http": A.agentic_conditions(sm_test, dict({k: v for k, v in sm_row.items() if k != "ok_http"},
                                                       meta=dict(sm_row["meta"], ended_by="http_error"))),
            "iso": A.agentic_conditions(sm_test, dict({k: v for k, v in sm_row.items() if k != "ok_http"},
                                                      meta=dict(sm_row["meta"], ended_by="isolation_error"))),
            # the output of the run not recorded, or not a count
            "noeval": A.agentic_conditions(sm_test, dict(sm_row, eval_count=None)),
            "negeval": A.agentic_conditions(sm_test, dict(sm_row, eval_count=-1)),
            # only the package's declaration, no report of the engine on the loaded model: no measurement
            "pkg": sm(drop=("ctx_warning", "ctx_loaded"), model_num_ctx=40960), "pkg_w": sm(drop=("ctx_loaded",), model_num_ctx=40960)}
    ends = dict((e, sm(ended_by=e)) for e in ("final_answer", "empty_turn", "token_budget", "length_cut", "engine_abort",
                                               "tool_call_limit", "wall_clock"))
    check(said["a"] is None and said["edge"] is None and all(v is None for v in ends.values())
          and all(said[k] == warned for k in ("b", "c", "d", "d2", "e", "f", "over", "cut", "larger", "spent", "noend",
                                              "unknown", "http", "iso", "noeval", "negeval", "pkg_w"))
          and said["f2"] == "a context that cannot be read (meta.ctx_loaded 'all')"
          and said["g"] == "context 4096 (meta.model_num_ctx), the suite's is 65536"
          and said["pkg"] == "context 40960 (meta.model_num_ctx), the suite's is 65536"
          and A.agentic_ctx_below(sm_test, sm_row) == {"ctx": 40960, "want": 65536, "peak": 8929, "budget": 32000},
          "agentic, the owner's decision of 2026-12-14: a context of 40960 below the suite's 65536 is no other limit when the "
          "largest prompt + the budget fit in it (8929 + 32000; 8960 + 32000 exactly) after every ending that leaves no "
          "request unanswered, and stays one in the old words when they do not (9000, 8961), when the prompt count is "
          "missing, estimated (or not said to be the engine's) or cut, when a request never came back (wall_clock_cut, an "
          "error ending, an ending the harness does not write, none recorded), when the output is above the budget or not "
          "recorded, when only the package declares the context (model_num_ctx 40960, no ctx_loaded), when a context "
          "cannot be read, for model_num_ctx 4096 with a prompt of 100, and for a warning without a smaller context: "
          "%s / %s" % (said, ends))
    ag = A.Suite("agentic", [dict(sm_test, id="a%02d" % i) for i in range(1, 4)], lambda t, r: (True, "constructed"),
                 lambda t, r: None, conditions=A.agentic_conditions, ctx_below=A.agentic_ctx_below)
    rows = []
    for i in range(1, 4):
        for k in (1, 2, 3):
            rows.append(dict(sm_row, test_id="a%02d" % i, sample=k, meta=dict(sm_row["meta"], peak_prompt_tokens=8000 + 100 * i + k)))
    rows[-1]["meta"]["peak_prompt_tokens"] = 8929
    t = A.build_table([ag], {"agentic": rows})
    flag = ("agentic: 9 scored run(s) had a context of 40960, below the suite's 65536, and none could have needed more "
            "(largest prompt 8929 + budget 32000 = 40929 tokens) - not other limits, by the owner's decision of 2026-12-14")
    check(model_of(t, "m")["ranked"] and flag in model_of(t, "m")["flags"] and ("- m: " + flag) in A.render_markdown(t),
          "agentic: a model whose smaller context could not have bound any run is ranked, and its flags say so: %s / %s"
          % (model_of(t, "m")["why_unranked"], model_of(t, "m")["flags"]))
    # ---- the owner's decision of 2026-12-16: the flag of a cut stands only if the request could have reached the window.
    # The kind of case it was made for (the numbers are made up, of the same size): a model served by llama.cpp, started
    # with a context of 65536, whose prompt counts are far below the text sent (its chat template leaves out the prose of a
    # turn that calls a tool); largest prompt 9100, budget 32000
    ratio = "3600 prompt tokens reported for a conversation of 36000 characters"
    fell = "prompt tokens fell from 9100 to 4000 between turns"
    cc_test = {"id": "a01", "budget_tokens": 32000, "num_ctx": 65536, "max_tool_calls": 20}
    cc_row = {"model": "m", "test_id": "a01", "sample": 1, "ok_http": True, "response": "Done.", "eval_count": 31500,
              "meta": {"max_tokens": 32000, "max_tool_calls": 20, "tool_calls": 20, "engine": "llama.cpp", "num_ctx": 65536,
                       "server_ctx": "65536", "peak_prompt_tokens": 9100, "usage_estimated": False,
                       "ended_by": "tool_call_limit", "ctx_truncated_suspect": ratio}}

    def cc(drop=(), eval_count=31500, **extra):
        meta = dict(cc_row["meta"], **extra)
        for key in drop:
            meta.pop(key, None)
        return A.agentic_cut_counted(cc_test, dict(cc_row, eval_count=eval_count, meta=meta))
    counted = {"engine": "llama.cpp", "ctx": 65536, "peak": 9100, "budget": 32000}
    said = {"a": cc(), "edge": cc(peak_prompt_tokens=33536), "padded": cc(ctx_truncated_suspect=" %s " % ratio),
            # 1. the wording: a count that fell always stands; so does any other text, or none
            "fell": cc(ctx_truncated_suspect=fell), "other": cc(ctx_truncated_suspect="the engine cut the conversation"),
            "both": cc(ctx_truncated_suspect=ratio + "; " + fell), "true": cc(ctx_truncated_suspect=True),
            "none": cc(drop=("ctx_truncated_suspect",)),
            # 2. the engine: Ollama cuts silently and reports the count after the cut
            "ollama": cc(engine="ollama"), "noengine": cc(drop=("engine",)), "Llama": cc(engine="LLAMA.CPP"),
            # 3. the context: server_ctx missing or unreadable; num_ctx recorded too - the smaller one decides, and one that
            #    is recorded but no positive whole number (0, empty, false) cannot be read
            "nosrv": cc(drop=("server_ctx",)), "badsrv": cc(server_ctx="64k"), "zerosrv": cc(server_ctx=0),
            "num_small": cc(num_ctx=40960), "num_fits": cc(num_ctx=41100), "num_over": cc(num_ctx=41099),
            "srv_small": cc(server_ctx="41099"), "num_bad": cc(num_ctx="all"), "num_zero": cc(num_ctx=0),
            "num_empty": cc(num_ctx=""), "num_false": cc(num_ctx=False), "nonum": cc(drop=("num_ctx",)),
            # 4. what the bound needs
            "est": cc(usage_estimated=True), "noest": cc(drop=("usage_estimated",)), "nopeak": cc(drop=("peak_prompt_tokens",)),
            "wall": cc(ended_by="wall_clock_cut"), "http": cc(ended_by="http_error"), "noend": cc(drop=("ended_by",)),
            "spent": cc(eval_count=32001), "atbudget": cc(eval_count=32000), "noeval": cc(eval_count=None),
            "negeval": cc(eval_count=-1),
            # 5. the largest prompt + the budget above the context
            "over": cc(peak_prompt_tokens=33537)}
    stand = ("fell", "other", "both", "true", "none", "ollama", "noengine", "Llama", "nosrv", "badsrv", "zerosrv", "num_small",
             "num_over", "srv_small", "num_bad", "num_zero", "num_empty", "num_false", "est", "noest", "nopeak", "wall", "http",
             "noend", "spent", "noeval", "negeval", "over")
    check(said["a"] == counted and said["padded"] == counted and said["atbudget"] == counted and said["nonum"] == counted
          and said["edge"] == dict(counted, peak=33536) and said["num_fits"] == dict(counted, ctx=41100)
          and all(said[k] is None for k in stand),
          "agentic, the owner's decision of 2026-12-16: a run of llama.cpp flagged for a prompt count far below the text "
          "sent is no cut when its largest prompt + the budget fit in the context it had (9100 + 32000 in 65536; 33536 + "
          "32000 exactly; num_ctx 41100 below server_ctx decides), and the flag stands for a count that fell or any other "
          "wording, for Ollama or no engine, for a server_ctx missing, unreadable or 0, for a num_ctx or server_ctx below "
          "the sum or a num_ctx that cannot be read (also 0, empty or false), for an estimated output count or none "
          "recorded, for a missing largest prompt, for wall_clock_cut, an error ending or none, for an output above the "
          "budget or not recorded, and for 33537 + 32000: %s" % said)
    # the rule of 2026-12-14 takes a counted flag for no flag; a flag that stands keeps the run under other limits
    lc_row = dict(sm_row, meta=dict(sm_row["meta"], engine="llama.cpp", ctx_truncated_suspect=ratio))
    check(A.agentic_conditions(sm_test, lc_row) is None
          and A.agentic_ctx_below(sm_test, lc_row) == {"ctx": 40960, "want": 65536, "peak": 8929, "budget": 32000}
          and A.agentic_conditions(sm_test, dict(lc_row, meta=dict(lc_row["meta"], engine="ollama"))) == warned
          and A.agentic_conditions(sm_test, dict(lc_row, meta=dict(lc_row["meta"], ctx_truncated_suspect=fell))) == warned,
          "agentic: the rule of 2026-12-14 reads a flag that is no cut (2026-12-16) as no flag, and one that stands as before")
    # in the table: the cells are scored and the flags say so; a flag that stands keeps its cell an error, also next to a
    # counted one, and the model incomplete
    ag = A.Suite("agentic", [dict(cc_test, id="a%02d" % i) for i in range(1, 4)], lambda t, r: (True, "constructed"),
                 lambda t, r: None, conditions=A.agentic_conditions, ctx_below=A.agentic_ctx_below)
    rows = []
    for name in ("m", "o", "f"):
        for i in range(1, 4):
            for k in (1, 2, 3):
                meta = dict(cc_row["meta"], peak_prompt_tokens=4000 + 100 * i + k)
                del meta["ctx_truncated_suspect"]
                rows.append(dict(cc_row, model=name, test_id="a%02d" % i, sample=k, meta=meta))
    for j in (1, 3, 4, 8):                                   # m: four flagged runs, the largest prompt 9100 among them
        rows[j]["meta"]["ctx_truncated_suspect"] = ratio
    rows[8]["meta"]["peak_prompt_tokens"] = 9100
    rows[9 + 4]["meta"].update(ctx_truncated_suspect=ratio, engine="ollama")    # o: a02, sample 2
    rows[18 + 3]["meta"]["ctx_truncated_suspect"] = ratio                      # f: a02, sample 1 counted ...
    rows[18 + 5]["meta"]["ctx_truncated_suspect"] = fell                       # ... and sample 3 cut
    scored = A.score_all([ag], {"agentic": rows})[0]["agentic"]
    t = A.build_table([ag], {"agentic": rows})
    flag = ("agentic: 4 scored run(s) flagged as cut by the engine's context (meta.ctx_truncated_suspect, a prompt count "
            "far below the text sent) are counted: llama.cpp context 65536, largest prompt 9100 + budget 32000 = 41100 <= "
            "65536 tokens, so no request could have reached the window - by the owner's decision of 2026-12-16")
    check(scored["m"]["errors"] == {} and sorted(scored["m"]["cells"]) == ["a01", "a02", "a03"]
          and all(c["k"] == 3 for c in scored["m"]["cells"].values()) and scored["m"]["ctx_cut"] == {}
          and scored["m"]["cut_counted"] == {"llama.cpp/65536": dict(counted, rows=4)}
          and model_of(t, "m")["ranked"] and flag in model_of(t, "m")["flags"] and ("- m: " + flag) in A.render_markdown(t)
          and sorted(scored["o"]["errors"]) == ["a02"] and scored["o"]["ctx_cut"] == {"a02": 1}
          and scored["o"]["cut_counted"] == {} and not model_of(t, "o")["ranked"]
          and sorted(scored["f"]["errors"]) == ["a02"] and scored["f"]["ctx_cut"] == {"a02": 1}
          and "1 of its 3 scored sample(s) were cut by the engine's context" in scored["f"]["errors"]["a02"]
          and scored["f"]["cut_counted"] == {} and not model_of(t, "f")["ranked"]
          and not any("are counted" in x for x in model_of(t, "o")["flags"] + model_of(t, "f")["flags"]),
          "agentic: four flagged runs of llama.cpp that could not have reached the window are scored and said in the flags; "
          "an Ollama run with the same flag, and a run whose count fell next to a counted one, keep their cells errors: "
          "%s / %s / %s" % (dict((n, (scored[n]["errors"], scored[n]["ctx_cut"], scored[n]["cut_counted"])) for n in "mof"),
                            model_of(t, "m")["flags"], model_of(t, "m")["why_unranked"]))
    # ---- 1.5: a suite with weight 0 decides nothing
    a, b = make_suite("a", 6), make_suite("b", 6)
    rows = {"a": make_rows("k5", a, all_pass(a, k=5), k=5) + make_rows("budget", a, all_pass(a)),
            "b": make_rows("k5", b, all_pass(b)) + make_rows("budget", b, all_pass(b), budget=2 * BUDGET,
                                                             meta={"num_predict": 2 * BUDGET, "engine": "ollama"})}
    t = dict((r["model"], r) for r in A.build_table([a, b], rows, weights={"a": 1.0, "b": 0.0})["models"])
    check(t["k5"]["ranked"] and t["k5"]["k"] == "5" and t["k5"]["stage_two"] == "has k = 5" and t["budget"]["ranked"]
          and any("a suite with weight 0, not part of I" in f for f in t["budget"]["flags"]),
          "weights a = 1, b = 0: k = 3 in b does not make a k = 5 model 'need k = 5', and other limits in b unrank nobody: "
          "%s / %s" % ((t["k5"]["k"], t["k5"]["stage_two"]), (t["budget"]["ranked"], t["budget"]["flags"])))
    # ---- 1.6: row_label reads what stored_label reads, in its order
    words = (None, "protocol", "vendor", "vendor_declared", "engine_default", "vendor_card", "unpinned")
    differ = []
    for top in words:
        for lab in words:
            for ms in words:
                r = {"meta": dict((k, v) for k, v in (("sampling_label", lab), ("sampling", ms)) if v)}
                if top:
                    r["sampling"] = top
                if A.arm_of(A.row_label(r) or "protocol") != A.arm_of(A.stored_label(r)):
                    differ.append((top, lab, ms))
    check(not differ and A.row_label({"meta": {"sampling_label": "vendor_declared"}}) == "vendor_declared"
          and A.row_label({"sampling": "vendor", "meta": {"sampling_label": "vendor_card"}}) == "vendor",
          "row_label and stored_label name one arm for every row (%d combinations differ: %s)" % (len(differ), differ[:3]))
    foreign = A.agentic_foreign(lambda t: "fp-" + t["id"], seed="7")
    lost = {"ok_http": False, "meta": {}}
    check(foreign({"id": "a01"}, lost) is None and foreign({"id": "a01"}, dict(lost, meta={"instance": "fp-a01"})) is None
          and (foreign({"id": "a01"}, dict(lost, meta={"instance": "fp-other"})) or "").startswith(A.ANOTHER_SET)
          and (foreign({"id": "a01"}, dict(lost, meta={"tests_seed": "8"})) or "").startswith(A.ANOTHER_SET)
          and foreign({"id": "a01"}, dict(lost, meta={"tests_seed": "7"})) is None,
          "a transport failure that records another instance or another seed is a row of another set; one that records "
          "nothing stays a failed sample")
    # ---- 1.7: the cache's fingerprint holds every tests file of a suite, and the modules of the folder above bench/v2
    tmp = tempfile.mkdtemp(prefix="v2agg_audit1211_")
    try:
        f1, f2 = os.path.join(tmp, "one.json"), os.path.join(tmp, "two.json")
        for f in (f1, f2):
            with open(f, "w", encoding="utf-8") as fh:
                fh.write('{"tests": []}\n')
        two = A.Suite("coding", [], lambda t, r: (True, ""), tests_file=(f1, f2))
        before = A.code_fingerprint([two])
        with open(f2, "w", encoding="utf-8") as fh:
            fh.write('{"tests": [], "edited": 1}\n')
        check(set(A.fingerprint_files([two])) >= {os.path.abspath(f1), os.path.abspath(f2)} and A.code_fingerprint([two]) != before,
              "a suite read from two tests files (the study's coding set) fingerprints both, and an edit of the second is a new "
              "fingerprint")
        real_bench = A.BENCH
        try:
            A.BENCH = tmp                         # as with LLM_BENCH_DIR pointing to another folder
            listed = [os.path.normcase(f) for f in A.fingerprint_files([two])]
        finally:
            A.BENCH = real_bench
        above = [os.path.normcase(os.path.abspath(getattr(mod, "__file__", "") or "")) for mod in list(sys.modules.values())
                 if os.path.normcase(os.path.dirname(os.path.abspath(getattr(mod, "__file__", "") or "x"))) ==
                 os.path.normcase(os.path.dirname(HERE)) and (getattr(mod, "__file__", "") or "").endswith(".py")]
        check(above and all(f in listed for f in above),
              "with the benchmark folder elsewhere, the modules loaded from the folder above bench/v2 (%s) are still fingerprinted"
              % ", ".join(os.path.basename(f) for f in above))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    src = _read(os.path.join(HERE, "aggregate.py"))
    check("tuple(sorted(w))" not in src and "tuple(sorted((s, float(v)) for s, v in w.items()))" in src,
          "the memo of paired differences is keyed by the weights, not by the names of the suites alone")


def part_audit_1211_pilot():
    section("external audit 2026-12-11, 1.3 and 1.7: the loop detectors and the edges of pilot_check.py")
    loop = "\n".join(["Let me check the file again."] * 400)
    short = {"response": "42", "meta": {"thinking_tail": loop}}
    check(P.run_looks_like_loop(short) == "text" and P.run_looks_like_loop({"response": "42", "meta": {}}) is None
          and P.run_looks_like_loop({"response": "42", "meta": {"last_generation_tail": loop}}) == "text",
          "a loop kept in meta.thinking_tail (or meta.last_generation_tail) next to a short response is a loop")
    honest = "\n".join("step %d: a new line of reasoning" % i for i in range(60))
    check(P.row_text({"response": honest, "meta": {"thinking_tail": honest[-500:]}}) == honest
          and P.row_text({"response": "the answer", "meta": {"last_generation_tail": "thinking ... the answer"}}) == "thinking ... the answer"
          and P.run_looks_like_loop({"response": honest, "meta": {"last_generation_tail": honest}}) is None,
          "a tail the response already holds (or that holds the response) is read once, never twice - text read twice would "
          "look like a loop")
    # a reasoning that drafts the answer and a response that copies the draft - whole, or cut at the cap a few lines before
    # its end - look like one text said twice when joined, though neither part repeats itself (sceptic of the fix, round 1)
    draft = ["    result = compute_value(item_%03d, factor=%d)  # step" % (i, i) for i in range(60)]
    think = "\n".join(["reasoning %02d: weighing the approach" % i for i in range(10)] + ["Final code:"] + draft)
    copies = ["\n".join(draft), "\n".join(draft[:57])]
    check(all(P.looks_like_loop(P.row_text({"response": c, "meta": {"thinking_tail": think}})) for c in copies)
          and all(P.run_looks_like_loop({"response": c, "meta": {"thinking_tail": think}}) is None for c in copies)
          and all(P.run_looks_like_loop({"response": c, "thinking": think}) is None for c in copies),
          "a draft in the reasoning (meta.thinking_tail or the field thinking) copied by the response is no loop, though the "
          "joined text looks like one: each part is judged on its own")
    false_loops = cases = 0
    for pre_n in (0, 10, 30):
        for draft_n in (20, 60, 120):
            d = ["    result = compute_value(item_%03d, factor=%d)  # step" % (i, i) for i in range(draft_n)]
            t = "\n".join(["reasoning %02d: weighing the approach" % i for i in range(pre_n)] + ["Final code:"] + d)
            for cut in range(draft_n // 2, draft_n + 1, 3):
                for row in ({"response": "\n".join(d[:cut]), "meta": {"thinking_tail": t}},
                            {"response": "\n".join(d[:cut]), "thinking": t}):
                    cases += 1
                    false_loops += P.run_looks_like_loop(row) is not None
    check(cases > 100 and false_loops == 0, "drafts of 20 to 120 lines copied whole or cut from half way: %d of %d are a loop"
          % (false_loops, cases))
    fresh = "\n".join("line %d of the answer: something new" % i for i in range(40))
    check(P.run_looks_like_loop({"response": fresh, "meta": {"thinking_tail": loop}}) is None
          and P.run_looks_like_loop({"response": fresh, "thinking": loop}) is None
          and P.run_looks_like_loop({"response": "42", "thinking": loop}) == "text"
          and P.run_looks_like_loop({"response": "", "meta": {"thinking_tail": loop}}) == "text"
          and P.run_looks_like_loop({"response": loop, "meta": {"thinking_tail": think}}) == "text"
          and P.run_looks_like_loop({"response": "\n".join(["Let me check."] * 5), "meta": {"thinking_tail": think}}) is None,
          "the end of the generation decides: a loop the model left behind before 40 new lines is no loop; a loop before a short "
          "response ('42', '') is one; a response that loops is one; five repeated lines are too few to judge")
    # A response that loops after 12,000 characters of new reasoning in meta.thinking_tail - the row the runners write for
    # every reasoning model since 2026-12-11: the tail fills the window of looks_like_loop when the parts are joined, so the
    # joined view alone called a looping answer of 30 lines (or one line of 4,000 characters) an honest cut (sceptic of the
    # fix, round 2; integration 2026-12-12). The text judged before 2026-12-11 - thinking and response - decides there too.
    long_tail = "\n".join("thought %04d: a new consideration about the task at hand" % i for i in range(260))[:12000]
    one_line = "\n".join(["Answer: the value is computed from the table below and the result is final."] * 30)
    one_long = "Answer: " + "the same words again " * 200
    check(len(long_tail) == 12000
          and P.run_looks_like_loop({"response": one_line, "meta": {"thinking_tail": long_tail}}) == "text"
          and P.run_looks_like_loop({"response": one_long, "meta": {"thinking_tail": long_tail}}) == "text"
          and P.run_looks_like_loop({"response": one_line, "meta": {}}) == "text"
          and P.run_looks_like_loop({"response": fresh, "meta": {"thinking_tail": long_tail}}) is None,
          "a looping answer after a 12,000-character reasoning tail is a loop: 30 repeated lines, or one line of %d characters "
          "(an answer of new lines after the same tail is none)" % len(one_long))
    aliased = [{"n": i, "tool": "read_file", "ok": True} for i in range(1, 9)]
    pathed = [{"n": i, "tool": "read_file", "ok": True, "path": "src/a.py"} for i in range(1, 9)]
    check(P.call_rounds(aliased) == [1] * 8 and not P.calls_look_like_loop(aliased) and P.calls_look_like_loop(pathed)
          and P.call_rounds([{"n": 1, "tool": "run_tests", "ok": True}, {"n": 2, "tool": "run_tests", "ok": True}]) == [1, 2],
          "successful reads that record no path (an alias) are new calls each time, not one file read eight times: %s"
          % P.call_rounds(aliased))
    check(P.judge_share(1, 2) == "undecided" and P.judge_share(2, 2) == "above" and P.judge_share(1, 1) == "above"
          and P.judge_share(0, 2) == "undecided",
          "1 long answer of 2 is undecided (Hoeffding's bound does not hold there), 2 of 2 is too tight: %s"
          % [P.judge_share(x, n) for x, n in ((1, 2), (2, 2), (1, 1))])
    err, real_err = io.StringIO(), sys.stderr
    try:
        sys.stderr = err
        code = P.main(["--suites", ","])
    finally:
        sys.stderr = real_err
    check(code == 2 and "names no suite" in err.getvalue(), "pilot_check.py --suites , is an error, exit 2 (was 0): %s %r" % (code, err.getvalue()))


def part_audit_1211_v1():
    """master_table.py and study_table.py (the published tables are frozen: these fixes move no stored figure)."""
    section("external audit 2026-12-11, 1.7: master_table._cell, recorded_temps and study_table.py")
    if BENCH not in sys.path:
        sys.path.insert(0, BENCH)
    import master_table as MT
    import study_table as ST

    def cell(toks=None, evs=None):
        rows = [{"tok_s": t} for t in toks] if toks is not None else [{"eval_count": e} for e in evs]
        return MT._cell({"frac": 1.0, "k": len(rows), "truncated": False, "retry": None, "attempts": len(rows), "reason": "",
                         "rows": rows, "row": rows[0]})
    nan, inf = float("nan"), float("inf")
    check(cell([100, 150000])["tok"] == 100 and cell([150000])["tok"] == 150000 and cell([200000, 150000])["tok"] == 175000
          and cell([True, -5, nan, -inf, inf, 50])["tok"] == 50 and cell([True])["tok"] is None and cell([0, 0.0])["tok"] is None
          and cell(evs=[True, -3, nan, 200])["ev"] == 200 and cell(evs=[nan])["ev"] is None,
          "_cell: a speed sentinel next to a real speed is left out ([100, 150000] -> 100, was 75050); a cell of sentinels keeps "
          "them (the matrices print it); True, negatives, NaN and infinities are no measurement")
    row = {"meta": {"temp": 0.2, "options": {"temperature": 0.7}}}
    check(("meta.options.temperature", 0.7) in MT.recorded_temps(row)
          and MT.temp_problem(row, with_field=True) == (True, 0.7, "meta.options.temperature")
          and ("sent.temperature", 1.0) in MT.recorded_temps({"sent": {"temperature": 1.0}})
          and MT.temp_problem({"meta": {"temp": 0.2, "sent": {"temperature": 0.2}}}) == (False, None),
          "recorded_temps reads a temperature one level down (meta.options, meta.sent, options, sent), as sent_records does for "
          "top-p: %s" % MT.recorded_temps(row))
    tests = {"t1": {"id": "t1"}, "t2": {"id": "t2"}}
    grade = lambda t, r: (bool(r.get("_ok")), "")

    def r_(tid, ok, **kw):
        out = {"model": "m", "test_id": tid, "sample": 1, "response": "x", "eval_count": 50, "meta": {"num_predict": 100}, "_ok": ok}
        out.update(kw)
        return out
    runs = {("m", "protocol"): {1: {"t1": [r_("t1", True, done_reason="length")], "t2": [r_("t2", False, eval_count=100)]}}}
    e = ST.score_runs(runs, tests, ["t1", "t2"], grade)[("m", "protocol")]
    check(e["unfinished"] == {"length": 1, "cap": 1} and e["unfinished_passed"] == 1 and e["unfinished_passed_by_kind"] == {"length": 1},
          "study_table.score_runs counts the passes among unfinished rows by kind: %s" % e)
    result = {"suites": {"coding": {"m|protocol": e}, "text": {}, "reason": {}}, "declared": {}}
    line = [ln for ln in ST.doc_table(result) if ln.startswith("| ")][-1]
    check("1 of 2 (1 of 2 coding, 0 of 0 text; every one a fail)" in line,
          "doc_table prints the passes among the rows cut at the cap - none here; the passing row stopped at 'length': %s" % line)
    short = {("m", "protocol"): {1: {"t1": [r_("t1", True)]}}}
    try:
        ST.score_runs(short, tests, ["t1", "t2"], grade)
        refused = None
    except ST.StudyError as ex:
        refused = str(ex)
    check(refused is not None and "1 of the 2 tests" in refused, "a study run with a test missing is refused, not averaged as a fail: %s" % refused)
    tmp = tempfile.mkdtemp(prefix="v2agg_audit1211_study_")
    try:
        path = os.path.join(tmp, "rows.jsonl")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"model": "m", "test_id": "t1", "meta": "a text"}) + "\n")
        try:
            ST.read_rows(path, lambda s: None)
            refused = None
        except ST.StudyError as ex:
            refused = str(ex)
        check(refused is not None and "line 1" in refused and "not an object" in refused,
              "a study row whose meta is not an object is refused with its line, not a traceback: %s" % refused)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    part_cell_rule()
    part_table()
    part_weights()
    part_interval_narrows()
    part_signflip()
    part_arms_and_sets()
    part_cache()
    part_guards()
    part_limits()
    part_redraw()
    part_raise_tool()
    part_raise_agentic()
    part_damaged_battery()
    part_study_frozen()
    part_audit_1211_league()
    part_audit_1211_interval()
    part_audit_1211_conditions()
    part_audit_1211_pilot()
    part_audit_1211_v1()
    part_files()
    if "--no-real" in argv:
        note("--no-real: no answer was graded by the five real checkers (only their damaged() and stop_kind() were asked, "
             "in the battery of rows)")
    else:
        suites, rows, picked = part_real_checkers()
        part_cli(suites, rows, picked)
    part_pilot_evidence(*part_pilot())
    if "--no-study" in argv:
        note("--no-study: the study rows were not graded again")
    else:
        part_study_live(tempfile.gettempdir())
    print("\nselftest_aggregate_v2: %d checks, %d failed%s" % (CHECKS[0], len(FAILED), "" if FAILED else " - OK"))
    for what in FAILED:
        print("  FAILED: " + what.splitlines()[0][:200])
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
