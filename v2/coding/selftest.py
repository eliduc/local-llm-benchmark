#!/usr/bin/env python3
"""Self-test of the v2 coding suite. Exits non-zero on any failure.

    python selftest.py              # both instance sets that are on disk (both together: about 8
                                    # minutes with --jobs 2 on a busy host, 2026-12-09; slow wrong
                                    # answers run into their limits)
    python selftest.py --set public # tests_public.json and its three directories only
    python selftest.py --set live   # tests.json and its three directories only
    python selftest.py --only c05   # tasks whose id starts with the prefix
    python selftest.py --fast       # skip the generator-reproducibility check
    python selftest.py --dir D      # test a suite directory other than the one this file is in
    python selftest.py --width 24   # nothing else: check W, the width of every task family over the 24
                                    # fixed seeds 910000 + 7919*k - the table of README.md, "Seeds"
                                    # (README.md has the time; --width alone is --width 24)

What is checked for EACH instance set (messages carry [live] or [public]):
  1. the suite contract: 30 tasks (20 algorithmic / 6 bug-fix projects / 4 spec modules), unique
     ids, the required fields, one uniform token budget, num_ctx covering prompt + budget, and
     what the set says about its seed
  2. every reference answer passes through checker.grade_one - in a row of a generation that
     finished, and wrapped in reasoning tags with a broken draft inside the reasoning - within the
     20 s verification bound; for the project tasks also with the file names rendered three other
     ways (on the line before the block, as a markdown heading, as a bare path comment)
  3. a generation with no delivered answer fails: empty, reasoning only, prose only
  4. a generation that did not finish by itself fails although it holds the reference answer, and
     the reason names which of the three it was: token cap, done_reason length, engine abort
  5. every wrong answer of the set (at least two per task, the mistakes models actually make)
     FAILS, and where the manifest names the expected reason (e.g. the time limit of the scale
     case for a quadratic solution) it fails for that reason and not by accident
  6. every other CORRECT answer of the set PASSES: a different algorithm of the required
     complexity (a recursive segment tree where the reference uses skip pointers), another
     rendering of the result, a return value the prompt leaves open. These are the answers a
     checker tuned to its own reference would wrongly fail
  7. the answers that PASSED the first release and should not have (independent attack of
     2026-12-05: validation after the replay and exclusion rules, a cached leader that rescans, a
     painter with one byte per piece, float truncation, chained-replace unescaping, ...) are all
     still among the wrong answers - see ATTACK_REGRESSIONS - and therefore fail under check 5
  8. the generator reproduces the tests file and the three directories byte for byte from the
     set's seed (the live seed is read from its file; where that file is absent the check is
     skipped with a note); a live set names its seed nowhere
Checked once:
  9. the checker's own reading of "unfinished" agrees with bench/scoring.py on every row that
     names its budget; a recorded budget that is not positive (-1, 0, "-1", -1.0 under any of the
     three keys) makes a damaged row and is never read as a cap; so does a number of 10**12 or
     more, which is no count of tokens (an integer of 400 digits must not end the checker with an
     exception); a copy of checker.py WITHOUT the
     benchmark modules gives the same verdicts and reasons for unfinished, damaged and empty
     generations and raises, instead of guessing, for an answer it cannot run
 10. one block of an answer is run (what the checker's docstring says of bench/grader.py): a
     correct version followed by a different final version fails, the other order passes, a
     usage example or an outline after the solution does no harm
 11. the command line: a run that did not reach every test is INCOMPLETE and has no mean; a
     cell that mixes rows with and without a sample index is an error message and exit code 1,
     not a traceback; rows generated from the other instance set are refused; a lost sample is
     listed with the kind of stop; rows that name another token budget are listed; rows whose
     recorded budget is not positive are not scored; a complete run with another number of
     samples per cell than the tests file asks for says both numbers; a file it cannot use is a
     message and exit code 2
 12. gen.py: --live neither prints nor writes the value of its seed; a seed that is neither
     public nor live, and a partial build, are not written into the suite folder - however that
     folder is spelled (the guard is asked directly, and gen.py is run against a scratch copy of
     the suite) - nor is a live set of another seed file; a live seed file that holds the public
     seed is refused
 13. what a set of another seed never shares with the public set (gen.draw_task): no prompt is
     word for word the public one - the families named in gen.SAME_PROMPT_EXCEPTIONS apart -,
     the hidden cases of no task are the public ones, and no task has the RULES of the public
     instance (`_rules`, the behaviour rules a task module says it drew: no names, no notation)
     or its reference answer as a text - the families named in gen.SAME_ANSWER_EXCEPTIONS apart.
     Both constants are empty today. Checked three ways: on the two sets on disk (the guarantee
     holds for every seed by construction, so the live set of any season must show it; the rules
     are not in a tests file, so there it is prompt, hidden cases and reference text); on sets
     built from the fixed seeds GENERATOR_SEEDS, where every family that is not exempt must show
     a DIFFERENT prompt text under the public seed and under each fixed seed, every task module
     must name its rules, and every exempt family must show exactly one text; and on made-up
     task families that force the re-draw, the loud failure and
     the exemption - among them a family that has the public rules under other names (re-drawn)
     and one whose module names no rules (the build stops) -, and show that the generator
     compares prompts and hidden cases as the tests files hold them. README.md must name every
     exempt family in a paragraph about its constant (an empty constant needs none)
 14. the fourth thing a set of another seed never is: passed by a reference answer of the public
     set. gen.draw_task runs the public reference answer against every instance it draws and
     draws again when it passes (gen.public_answer_passes), so this too holds for every seed by
     construction - the families named in gen.SAME_ANSWER_EXCEPTIONS apart. Checked on the two
     sets on disk and on the sets of GENERATOR_SEEDS: the reference answer of the public
     instance, graded against the hidden cases of the same task as the tests file holds them,
     FAILS; on the generator's own control (the same answer passes the PUBLIC instance, for all
     30 families: a grader that fails everything would prove nothing); and on made-up families
     whose hidden cases do not tell their rules apart in some draws (re-drawn, by the real
     grader) or in all of them (the build stops). (Until 2026-12-09 the generator did not run
     the answer, and for the live set this was a note that decided nothing: in a rehearsal of a
     season rotation the public answer of c07_crowd_step passed a scratch season under a green
     self-test.)
 15. c07_crowd_step by exhaustion (external review of 2026-12-09, finding 3.2). The family has
     48 rule sets: 24 priority orders x 2 turn directions. For every ordered pair of different
     rule sets, the reference answer of one FAILS at least one FIXED hidden case of the other -
     the cases every instance of a rule set holds, the random grids left out. So no draw of the
     grids is needed to tell two rule sets apart, and no seed gives an instance that an answer
     with another rule set passes. The control: without the six cases of two walkers that claim
     one cell, which the task got on 2026-12-09, there are such pairs. (Check 14 runs the public
     answer against the sets on disk and of the fixed seeds; this one does not sample.)
 15-c12. c12_config_parse by exhaustion, the way check 15 does it for c07. The family has 48 rule
     sets since 2026-12-09 (it had 4): 2 x 2 x 2 x 3 x 2 - a `+` sign allowed or not, the boolean
     words in any letter case or in lower case, one trailing comma in a list allowed or an
     error, a key that is assigned again (an error, the last value counts, the first value
     counts), the missing parent tables of a header created or an error. For every ordered pair
     of different rule sets, the reference answer of one FAILS at least one FIXED hidden case of
     the other - the hand-written cases every instance of a rule set holds, the random documents
     left out. It is run under two notations: that of the public instance, and one that differs
     from it in every sign and word. So the reference answer of the public instance fails each
     of the 47 other rule sets written in its own notation by the fixed cases alone, and no seed
     gives an instance that an answer with another rule set passes. The control: the fixed cases
     that read the same in all 48 instances tell no pair apart; what tells them apart is the 15
     cases of the five seeded rules. And the public instance must have the rule set it had before
     the widening: its reference answer was committed with that rule set, and the generator keeps
     a season away from the rule set of the public instance only. With another public rule set a
     season could draw an instance that the committed answer passes, under a green self-test.
 15-c21. c21_proj_zones by exhaustion, the same way. The family has 36 rule sets since 2026-12-09
     (6 before): 3 no-match rules x 4 normalise rules x 3 rules for a postcode that is not a str.
     The task module builds one instance of every rule set from one stream, so the 36 packages
     hold the same tables and differ in their rules alone. Eight FIXED hidden cases stand at the
     head of every hidden test of the family: the first is about the longest prefix and has the
     same answer under every rule set; each of the seven others is there for one of the three
     choices. For every ordered pair of different rule sets (36 x 35), the reference answer of
     one passes the first case of the other and FAILS at least one of its seven others. The
     controls: every reference answer passes its own eight; without the cases of one of the three
     choices exactly the pairs that differ in that choice alone pass; in all 36 instances every
     stored wrong answer fails a fixed case - the four that leave the lookup wrong fail the first
     case, the three with one rule of another rule set pass it - and the stored other correct
     answer passes all eight; and checker.grade_one grades one row of the table (the rule set of
     the public instance against all 36) and the four answers with a wrong lookup: it agrees,
     and its reason names the case and shows the call.
 15-c25. c25_proj_template by exhaustion, the way check 15 does it for c07 (the family was widened
     from 4 to 48 rule sets on 2026-12-09: 2 directions of a filter chain x 2 first positions x 2
     rules on positions in a string x 2 lengths of a missing value x 3 rules for a None item in a
     joined list). Every instance of a rule set holds the same FIXED hidden cases, the table
     RULE_CASES of its hidden test, which holds no seeded word. For every ordered pair of
     different rule sets, the reference answer of one, put over the files of the other's instance,
     FAILS at least one fixed case of the other: no draw of the seeded words is needed to tell two
     rule sets apart. The control: without the fixed cases of one rule, exactly the pairs that
     differ in that rule alone pass. The reference answer of the public instance, graded by
     checker.grade_one against one instance of every rule set, passes its own rule set and no
     other. And the public instance has the rules it was PUBLISHED with before the widening
     (the module's PUBLISHED_RULES, written out in the check): the answer published then passes
     that rule set alone, and the generator gives no live instance the rules of the public one.
 15-c26. c26_proj_matching by exhaustion, as check 15 does it for c07. The family was widened on
     2026-12-09 from 4 sets of rules to 72: 2 places of a partly filled order in the queue x 4
     trade prices x 3 forms of an entry of levels() x 3 orders of its list. One instance of every
     set is built by the task module. For every ordered pair of different sets (5,112) the
     reference answer of one FAILS at least one FIXED hidden case of the other - the nine cases at
     the head of every hidden test, the random order flows left out -, and every reference answer
     passes its own. The control: without the two cases in which a limit order crosses at other
     prices than its own, the 216 pairs that differ in the trade price alone pass every fixed
     case. And the grader: the reference answer of the PUBLIC instance, graded by
     checker.grade_one against the 72 instances, passes the one of its own set of rules and fails
     the other 71. And the public instance has the rules it was PUBLISHED with before the
     widening (the module's PUBLISHED_RULES, written out in the check): the answer published
     then has these rules, and the generator gives no live instance the rules of the public one.
     (As first delivered the widened module gave the public seed another set, and the answer
     published before passed instances a season could draw: review of 2026-12-09. The sequence
     of the values in the module's LEVELS and ORDER was changed for this at the merge.)
 16. c01_quota_breach by exhaustion, the same way. The family has 32 rule sets since it was
     widened on 2026-12-09 (4 before): 2 comparisons at the limit x 2 first positions x 4 orders
     of the result x 2 tuple forms (tasks.c01_quota_breach.all_rules). The instance of every rule
     set is built by the task module itself, for two draws of the names and amounts. For every
     ordered pair of different rule sets (32 x 31 = 992), the reference answer of one FAILS at
     least one FIXED hidden case of the other - the cases every instance holds, the random ones
     left out - and passes its own. The control: without the two cases named "order of the
     result" there are pairs that pass, each of them two rule sets that differ only in what the
     result is ordered by (the position or the user name). And the public instance has the rule
     set it had before the widening (`>=`, positions from 0, ordered by position ascending,
     (user, position) tuples): the answer that lay in ref_public/ until then, kept here as a
     text, passes the fixed cases of that rule set and of no other. A live instance never has
     the public rule set (check 13), so the old public answer passes no instance that is kept.
A mode of its own and no part of the ordinary run, which keeps its two fixed seeds (`--width N`):
  W. the width of every task family over the fixed seeds 910000 + 7919*k, k = 0 to N-1. Each set is
     built by the generator's own command line (gen.py --seed S --outdir D, a process per set, into
     the temporary folder of this self-test, removed as soon as it has been read) and held against
     the public instance by the function that holds the sets of GENERATOR_SEEDS against it in the
     ordinary run (held_against_public: checks 13 and 14 are read one way in both). Required, per
     task: at least 12 different prompt texts over 24 seeds or more - over fewer seeds half of
     them, rounded up, and two of two (width_need) -; no prompt is the public one; no hidden cases,
     no rules and no reference file are the public ones; the reference answer of the public
     instance passes the hidden cases of none of the sets; and, the control of that, the set's own
     reference answer passes them. Printed: the table of README.md ("How far the instances of a
     family differ, measured") and the figures of the paragraphs under it. Exit code 1 when a
     requirement is not met. Mandatory after any change to gen.py or to a task module
     (bench/v2/RUN_PLAN.md, section 6).

Nothing here is a statement about one particular live seed: what is said of the GENERATOR is
checked on the public seed and on GENERATOR_SEEDS, never by comparing the live set of the season
with the public one - checks 13 and 14 apart, which hold for every seed by construction. A season
rotation (a new seed, gen.py --live) leaves this self-test green without an edit. What is true of
the current season only - how many tasks were re-drawn - is printed as a note.

The grader is imported read-only from bench/ (two levels up); no bytecode is written there.
"""
import argparse
import ast
import concurrent.futures
import contextlib
import filecmp
import importlib
import io
import itertools
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import types

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)

import checker          # noqa: E402  (imports bench/grader.py and bench/scoring.py)
import gen              # noqa: E402

SETS = (("live", "tests.json"), ("public", "tests_public.json"))
REQUIRED = ("id", "title", "group", "category", "difficulty", "measures", "prompt", "verify_type",
            "budget_tokens", "num_ctx", "ref")
VERIFY_FIELDS = {"python": ("lang", "asserts"), "sqlite": ("setup", "expected", "more_cases"),
                 "stdio": ("cases",), "project": ("files", "test_code")}
GROUP_COUNTS = {"algorithmic": 20, "bugfix-project": 6, "spec-module": 4}
BUDGET = 32000
VERIFY_BOUND_S = 20.0
# Wrong answers that passed the first release of this suite (independent attack, 2026-12-05). Each
# stands for a rule or a complexity requirement that had no hidden case. They must stay among the
# wrong answers (where check 5 proves that they fail, the slow ones by the time limit): removing one
# from its task module, or a seed whose data stops catching it, fails the self-test instead of
# reopening the gap.
ATTACK_REGRESSIONS = {
    "c28_mod_standings": ("validates_only_counting_matches", "replaced_games_not_validated", "excluded_games_not_validated"),
    "c14_leaders_expiring": ("cached_leader_rescan", "max_over_distinct_totals"),
    "c13_paint_runs": ("bytearray_slice_paint", "slice_repaint", "array_slice_repaint"),
    "c06_expr_table": ("float_truncation",),
    "c30_mod_sheet": ("float_truncation",),
    "c12_config_parse": ("sequential_replace_unescape", "unescape_backslash_first", "header_inner_spaces", "bool_as_int"),
    "c19_shift_cover": ("pruned_list_linear_search", "dp_slice_minimum"),
    "c02_span_parse": ("non_ascii_digits",),
    "c08_version_pick": ("stage_number_leading_zeros",),
    "c29_mod_txstore": ("type_insensitive_change",),
    "c03_sql_paid_totals": ("status_case_insensitive",),
}
SLOW_REGRESSIONS = {"cached_leader_rescan", "max_over_distinct_totals", "slice_repaint", "array_slice_repaint",
                    "pruned_list_linear_search", "dp_slice_minimum"}       # must fail BY THE TIME LIMIT
# The fixed seeds on which statements about the GENERATOR are checked, next to the public seed
# (check 13, and check 12, which builds a live set from each through a scratch seed file). They are
# constants of this file and no season's seed: what is checked on them does not change when the
# live seed does. (Until 2026-12-08 a list of "prompts that do not depend on the seed" was checked
# by comparing the live set with the public one. It had been read off one pair of sets, was true
# for one live seed only and failed after the season rotation of 2026-12-07.)
GENERATOR_SEEDS = (987654321987, 987654321988)
VERIFY_KEYS = ("asserts", "setup", "expected", "more_cases", "cases", "files", "test_code")   # the hidden cases of a test
FAILURES = []
TAG = [""]                      # "[live] " / "[public] " while a set is being tested
ROOT = tempfile.mkdtemp(prefix="selftest_coding_")
# The three reasons, written out: taken from checker.STOP_WORDING they would follow any change of
# the wording, and a checker that gave one wording to all three kinds of stop would still pass.
UNFINISHED = {"cap": "unfinished: cut at the token cap",
              "length": "unfinished: the engine stopped it with done_reason length",
              "aborted": "unfinished: the engine aborted the generation"}


def fail(msg):
    FAILURES.append(TAG[0] + msg)
    print("  FAIL " + TAG[0] + msg)


def expect(ok, msg, detail=""):
    """A named check outside the per-task loops: printed either way."""
    if ok:
        print("  ok   " + TAG[0] + msg)
    else:
        fail(msg + ("   <- " + str(detail)[:300] if detail else ""))
    return ok


def note(msg):
    """Something worth knowing that is neither a pass nor a failure - for example a fact that is
    true of the current season's seed only."""
    print("  note " + TAG[0] + msg)


def hidden_cases(test):
    """The verification data of a test - what an answer is run against."""
    return {k: v for k, v in test.items() if k in VERIFY_KEYS}


def row_of(response, kind, named=True):
    """A stored row for `response` whose generation ended in the given way. `named`: the row names
    its budget in meta.num_predict (as the v2 runners write it); otherwise it has no budget."""
    row = {"tier": "v2_coding", "ok_http": True, "response": response, "eval_count": 900}
    meta = {"num_predict": BUDGET} if named else {}
    if kind == "cap":
        row["eval_count"] = BUDGET
    elif kind == "length":
        meta["done_reason"] = "length"
    elif kind == "aborted":
        row["eval_count"] = None
        meta["done_reason"] = ""
    elif kind == "finished":
        meta["done_reason"] = "stop"
    else:
        raise ValueError(kind)
    if meta:
        row["meta"] = meta
    return row


def as_response(test, text):
    vt = test["verify_type"]
    if vt == "project":
        return text                              # already a model-style answer with `# file:` blocks
    lang = "sql" if vt == "sqlite" else "python"
    return "```%s\n%s\n```\n" % (lang, text.rstrip("\n"))


def with_reasoning(test, answer):
    draft = {"sqlite": "```sql\nSELECT nothing FROM nowhere\n```",
             "project": "```python\n# file: nowhere.py\ndef broken(:\n```"}.get(
                 test["verify_type"], "```python\ndef broken(:\n    pass\n```")
    return ("<think>\nLet me think about the rules and write a first draft.\n" + draft +
            "\nThat draft is wrong, I will redo it.\n</think>\n\nHere is the solution.\n\n" + answer +
            "\nThis handles the edge cases described in the task.\n")


_FILE_HEADER = re.compile(r"```python\n# file: ([^\n]+)\n")


def project_renderings(answer):
    """The reference answer of a project task with the file names written the other ways models
    write them. The prompt asks for `# file: path` as the first line INSIDE each code block; these
    are the same answer with the name outside the block (the way the prompt itself shows files),
    as a markdown heading, and as a bare path comment. None of them may cost the cell."""
    return [("file name on the line before the block", _FILE_HEADER.sub(lambda m: "# file: %s\n```python\n" % m.group(1), answer)),
            ("file name as a markdown heading", _FILE_HEADER.sub(lambda m: "**%s**\n\n```python\n" % m.group(1), answer)),
            ("file name as a bare path comment", _FILE_HEADER.sub(lambda m: "```python\n# %s\n" % m.group(1), answer))]


def expected_reason(expect_, why):
    """Does the grader's reason `why` name the failure the manifest expects?

    A wrong answer that is expected to run out of time is stopped either by the harness's CPU-time
    limit ("TimeLimit: ...") or - on a host so busy that the CPU seconds do not come in time - by
    the grader's wall-clock subprocess timeout ("timeout>60s"). Both are the expected failure.
    """
    if expect_ in ("TimeLimit", "timeout"):
        return "TimeLimit" in why or "timeout>" in why
    return expect_ in why


def read(dirpath, rel):
    with open(os.path.join(dirpath, rel.replace("/", os.sep)), encoding="utf-8") as f:
        return f.read()


def check_contract(doc, tests, partial, tests_name):
    name = doc.get("set")
    # the fingerprint of the set's content: both sets carry it as "instance_set", and the seed
    # entry of a live set is the word "live" with it - what the runners copy into every row
    ident = gen.instance_id(doc.get("tests"))
    seed_ok = ((name == "live" and doc.get("seed") == "live-" + ident)
               or (name == "public" and doc.get("seed") == gen.SEED_PUBLIC and type(doc.get("seed")) is int)
               or (name == "custom" and type(doc.get("seed")) is int and doc.get("seed") != gen.SEED_PUBLIC))
    if doc.get("suite") != "coding" or doc.get("benchmark") != "v2.0" or not seed_ok:
        fail("%s header: suite / benchmark / set / seed: %r" % (tests_name, {k: v for k, v in doc.items() if k != "tests"}))
    if doc.get("instance_set") != ident or not re.fullmatch(r"[0-9a-f]{12}", ident):
        fail("%s header: instance_set %r is not the fingerprint of the tests it holds (%s)"
             % (tests_name, doc.get("instance_set"), ident))
    if tests_name == "tests_public.json" and name != "public":
        fail("tests_public.json does not hold the public set (it says set %r)" % name)
    if tests_name == "tests.json" and name == "public":
        fail("tests.json holds the public set; the public set belongs in tests_public.json")
    ids = [t.get("id") for t in tests]
    if len(set(ids)) != len(ids):
        fail("duplicate test ids")
    for t in tests:
        tid = t.get("id")
        miss = [k for k in REQUIRED if k not in t]
        miss += [k for k in VERIFY_FIELDS.get(t.get("verify_type"), ("<verify_type>",)) if k not in t]
        if miss:
            fail("%s: missing fields %s" % (tid, miss))
            continue
        if not (isinstance(t["difficulty"], int) and 1 <= t["difficulty"] <= 5):
            fail("%s: difficulty" % tid)
        if t["budget_tokens"] != BUDGET:
            fail("%s: budget_tokens %r (the budget of this suite is %d)" % (tid, t["budget_tokens"], BUDGET))
        need = len(t["prompt"]) / 3.0 + t["budget_tokens"]
        if not (need <= t["num_ctx"] <= 81920):
            fail("%s: num_ctx %s does not cover prompt + budget (%d) or exceeds 81920" % (tid, t["num_ctx"], need))
        if not t["prompt"].isascii():
            fail("%s: non-ASCII prompt" % tid)
        if not t["ref"].startswith(gen.set_dirs(name or "custom")[0] + "/"):
            fail("%s: the reference %s is not in the reference directory of this set" % (tid, t["ref"]))
    if not partial:
        if len(tests) != 30:
            fail("expected 30 tests, found %d" % len(tests))
        for grp, n in GROUP_COUNTS.items():
            have = sum(1 for t in tests if t.get("group") == grp)
            if have != n:
                fail("group %s: %d tasks, expected %d" % (grp, have, n))
        if len(set(t["budget_tokens"] for t in tests)) != 1 or len(set(t["num_ctx"] for t in tests)) != 1:
            fail("budget_tokens / num_ctx are not uniform across the suite")


def regen_check(suite_dir, doc, tests_name):
    name = doc["set"]
    dirs = gen.set_dirs(name)
    if name == "live":
        if not os.path.isfile(gen.SEED_LIVE_FILE):
            print("  note " + TAG[0] + "regeneration not checked: the live seed file is not on this machine")
            return
        how, said = ["--live"], "gen.py --live"
    elif name == "public":
        how, said = [], "gen.py"
    else:
        how, said = ["--seed", str(doc["seed"])], "gen.py --seed %d" % doc["seed"]
    out = os.path.join(ROOT, "regen_" + name)
    shutil.rmtree(out, ignore_errors=True)
    # the generator next to THIS file: a directory made by `gen.py --outdir D` holds no gen.py
    p = subprocess.run([sys.executable, "-B", os.path.join(HERE, "gen.py")] + how + ["--outdir", out],
                       capture_output=True, text=True)
    if p.returncode != 0:
        fail("%s failed: %s" % (said, ((p.stderr or p.stdout).strip().splitlines() or ["no output"])[-1]))
        return
    drawn = [l for l in p.stdout.splitlines() if l.startswith("re-drawn:")]
    if drawn:                                # a fact about this set's seed: reported, nothing is asserted about it
        note("%s says of this set - %s" % (said, drawn[0]))
    names = [tests_name] + ["%s/%s" % (sub, n) for sub in dirs for n in sorted(os.listdir(os.path.join(suite_dir, sub)))]
    regen = ["%s/%s" % (sub, n) for sub in dirs for n in os.listdir(os.path.join(out, sub))]
    extra = sorted(set(regen) - set(names))
    diff = [n for n in names if not (os.path.exists(os.path.join(out, n)) and
            filecmp.cmp(os.path.join(suite_dir, n), os.path.join(out, n), shallow=False))]
    expect(not diff and not extra, "generator: %s reproduces %s, %s/, %s/ and %s/ byte for byte (%d files)"
           % ((said, tests_name) + dirs + (len(names),)), (diff + extra)[:6])
    if name == "live":
        secret = str(gen.read_live_seed())
        texts = [p.stdout + p.stderr] + [read(suite_dir, n) for n in names]
        expect(not any(secret in x for x in texts),
               "the value of the live seed is in none of the %d files of the set, nor in what gen.py --live printed" % len(names))
    shutil.rmtree(out, ignore_errors=True)


# ================================================================================================
# one instance set
# ================================================================================================
def run_set(d, set_name, tests_name, a):
    TAG[0] = "[%s] " % set_name
    with open(os.path.join(d, tests_name), encoding="utf-8") as f:
        doc = json.load(f)
    tests = [t for t in doc["tests"] if not a.only or t["id"].startswith(a.only)]
    partial = bool(a.only) or len(doc["tests"]) != 30 and os.path.basename(d) != "coding"
    print("\n=== %s: suite %s, task set %s, instance set %r (seed entry %r), %d tests, checker %s ==="
          % (tests_name, doc.get("suite"), doc.get("benchmark"), doc.get("set"), doc.get("seed"), len(tests),
             os.path.join(HERE, "checker.py")))
    check_contract(doc, tests, partial, tests_name)
    _, wrong_dir, accept_dir = gen.set_dirs(doc.get("set") or "custom")
    manifest = json.loads(read(d, wrong_dir + "/manifest.json"))
    accepted = json.loads(read(d, accept_dir + "/manifest.json"))

    # references: sequential, timed
    ref_time = {}
    for t in tests:
        tid = t["id"]
        try:
            answer = as_response(t, read(d, t["ref"]))
        except OSError:
            fail("%s: reference %s missing" % (tid, t.get("ref")))
            continue
        t0 = time.perf_counter()
        ok, why = checker.grade_one(t, answer, row_of(answer, "finished"))
        ref_time[tid] = time.perf_counter() - t0
        if not ok:
            fail("%s: reference does not pass: %s" % (tid, why))
        if ref_time[tid] > VERIFY_BOUND_S:
            fail("%s: verification took %.1f s (bound %.0f s)" % (tid, ref_time[tid], VERIFY_BOUND_S))
        ok, why = checker.grade_one(t, with_reasoning(t, answer))
        if not ok:
            fail("%s: reference inside a reasoning+prose answer does not pass: %s" % (tid, why))
        if t["verify_type"] == "project":
            for label, rendered in project_renderings(answer):
                ok, why = checker.grade_one(t, rendered)
                if not ok:
                    fail("%s: reference with the %s does not pass: %s" % (tid, label, why))
        for label, resp in (("empty", ""), ("reasoning only", "<think>\n" + answer + "\n</think>\n"),
                            ("prose only", "I was not able to complete this task in the space available.")):
            ok, why = checker.grade_one(t, resp)
            if ok:
                fail("%s: a generation with no delivered answer (%s) PASSES" % (tid, label))
        # a generation that did not finish fails whatever it holds - here: the reference answer
        for kind, want in UNFINISHED.items():
            for named in (True, False):
                got = checker.grade_one(t, answer, row_of(answer, kind, named))
                if got != (False, want):
                    fail("%s: the reference answer in a generation that did not finish (%s%s) gives %r, expected a "
                         "FAIL with the reason %r" % (tid, kind, "" if named else ", budget taken from the test", got, want))

    # other correct answers: must pass; sequential and timed, like the references
    acc = {}
    for t in tests:
        for alt in accepted.get(t["id"], []):
            t0 = time.perf_counter()
            ok, why = checker.grade_one(t, as_response(t, read(d, alt["file"])))
            acc.setdefault(t["id"], []).append((alt, ok, why, time.perf_counter() - t0))
            if not ok:
                fail("%s: correct answer '%s' (%s) FAILS: %s" % (t["id"], alt["label"], alt["what"], why))

    # wrong answers: must fail, in parallel (they are independent subprocess runs)
    jobs = []
    for t in tests:
        ws = manifest.get(t["id"], [])
        if len(ws) < 2:
            fail("%s: fewer than two wrong answers" % t["id"])
        have = {w["label"]: w for w in ws}
        for label in ATTACK_REGRESSIONS.get(t["id"], ()):
            if label not in have:
                fail("%s: the wrong answer '%s' (it passed the first release) is missing from %s/" % (t["id"], label, wrong_dir))
            elif label in SLOW_REGRESSIONS and have[label].get("expect") != "TimeLimit":
                fail("%s: the wrong answer '%s' is not marked to fail by the time limit" % (t["id"], label))
        for w in ws:
            jobs.append((t, w))
    results = {}

    def run(job):
        t, w = job
        t0 = time.perf_counter()
        ok, why = checker.grade_one(t, as_response(t, read(d, w["file"])))
        return t["id"], w, ok, why, time.perf_counter() - t0

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
        for tid, w, ok, why, dt in ex.map(run, jobs):
            results.setdefault(tid, []).append((w, ok, why, dt))
            if ok:
                fail("%s: wrong answer '%s' (%s) PASSES" % (tid, w["label"], w["mistake"]))
            elif w.get("expect") and not expected_reason(w["expect"], why):
                fail("%s: wrong answer '%s' fails for another reason than expected (%r): %s"
                     % (tid, w["label"], w["expect"], why))

    print("\n%-24s %-4s %-8s %7s  %-18s %s" % ("task", "diff", "verify", "ref s", "wrong (must fail)",
                                               "other correct answers (must pass)"))
    for t in tests:
        tid = t["id"]
        rs = results.get(tid, [])
        print("%-24s %-4d %-8s %7.2f  %-18s %s"
              % (tid, t["difficulty"], t["verify_type"], ref_time.get(tid, float("nan")),
                 "%d/%d fail" % (sum(1 for _, ok, _, _ in rs if not ok), len(rs)),
                 ", ".join("%s %s %.1fs" % (alt["label"], "pass" if ok else "FAIL", dt)
                           for alt, ok, _, dt in acc.get(tid, []))))
        if a.only:
            for w, ok, why, dt in rs:
                print("      %-22s %5.1fs  %s" % (w["label"], dt, why[:110]))
    nw = sum(len(v) for v in results.values())
    na = sum(len(v) for v in acc.values())
    print("\n%sreferences: %d/%d pass (max %.2f s, total %.1f s), each of them FAILS in a generation that did not "
          "finish (3 kinds of stop); wrong answers: %d/%d fail; other correct answers: %d/%d pass (max %.2f s)"
          % (TAG[0], sum(1 for t in tests if not any(m.startswith(TAG[0] + t["id"] + ": reference") for m in FAILURES)),
             len(tests), max(ref_time.values() or [0]), sum(ref_time.values()),
             sum(1 for v in results.values() for _, ok, _, _ in v if not ok), nw,
             sum(1 for v in acc.values() for _, ok, _, _ in v if ok), na,
             max([dt for v in acc.values() for _, _, _, dt in v] or [0])))
    reg = [(tid, label) for tid, labels in ATTACK_REGRESSIONS.items() if any(t["id"] == tid for t in tests)
           for label in labels]
    reg_ok = sum(1 for tid, label in reg
                 if any(w["label"] == label and not ok for w, ok, _, _ in results.get(tid, [])))
    print("%sattack regressions (answers that passed the first release): %d/%d present and failing" % (TAG[0], reg_ok, len(reg)))
    if not a.fast and not a.only:
        regen_check(d, doc, tests_name)
    TAG[0] = ""
    return doc, {t["id"]: t for t in doc["tests"]}, manifest


# ================================================================================================
# checks that do not depend on the instance set
# ================================================================================================
def stop_kind_grid(test):
    """Rows that name their budget, in every combination that matters for "did it finish?"."""
    rows = []
    for count in (None, 0, 1, 900, BUDGET - 1, BUDGET, BUDGET + 4000, "x", "900"):
        for where, reason in (("none", None), ("row", ""), ("row", "stop"), ("row", "length"), ("row", " LENGTH "),
                              ("meta", ""), ("meta", "stop"), ("meta", "length"), ("meta", "Length"),
                              # a stop reason that is neither "stop" nor a length stop (the repair of 2026-12-11, 6.3)
                              ("row", "error"), ("meta", "unload")):
            for response in ("some text", "", "   ", "ERROR: timeout", None):
                for ok_http in (True, False, None):
                    for key in ("num_predict", "n_predict", "max_tokens"):
                        row = {"tier": "v2_coding", "test_id": test["id"], "eval_count": count, "meta": {key: BUDGET}}
                        if response is not None:
                            row["response"] = response
                        if ok_http is not None:
                            row["ok_http"] = ok_http
                        if where == "row":
                            row["done_reason"] = reason
                        elif where == "meta":
                            row["meta"]["done_reason"] = reason
                        rows.append(row)
    return rows


STANDALONE = r"""
import json, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import checker
cases = json.load(open(sys.argv[2], encoding="utf-8"))
out = {"bench_modules": checker.grader is not None or checker.scoring is not None, "verdicts": []}
for test, response, row in cases:
    try:
        out["verdicts"].append(list(checker.grade_one(test, response, row)))
    except checker.BenchModulesMissing:
        out["verdicts"].append("BenchModulesMissing")
print(json.dumps(out))
"""


def scoring_before_1211(scoring):
    """True when bench/scoring.py predates its repair after the external audit of 2026-12-11 (6.3): it gives a stop
    kind to a text 'ERROR: ...' at the token cap."""
    return scoring.stop_kind({"tier": "v2_coding", "ok_http": True, "response": "ERROR: x", "eval_count": 10 ** 6,
                              "meta": {"num_predict": 1000}}) is not None


def stop_rule_1211(row, theirs, pre):
    """What the checker's stop_kind must give for `row`, where scoring.stop_kind gives `theirs`. A transport failure
    (ok_http false, or a text 'ERROR: ...') has no stop kind. From a scoring.py older than its repair after the
    external audit of 2026-12-11 (6.3) the answer is also corrected where that repair changed it: text with no token
    count (or 0) and a stop reason other than 'stop' or a length stop is aborted. With the repaired scoring.py its
    answer stands - there the two files must agree on every row."""
    resp = row.get("response")
    if row.get("ok_http") is False or (isinstance(resp, str) and resp.startswith("ERROR:")):
        return None
    if pre and theirs is None and isinstance(resp, str) and resp.strip():
        count = row.get("eval_count")
        try:
            zero = count is None or int(count) <= 0
        except (TypeError, ValueError, OverflowError):
            zero = False
        reason = row.get("done_reason")
        if reason is None:
            reason = (row.get("meta") or {}).get("done_reason")
        if zero and reason is not None and str(reason).strip().lower() not in ("", "stop"):
            return "aborted"
    return theirs


def check_stop_kinds(tests, d):
    t = tests[next(iter(tests))]
    grid = stop_kind_grid(t)
    # a transport failure (ok_http false, or a text 'ERROR: ...') has no stop kind (external audit 2026-12-11, 4.3.c,
    # and the repair of bench/scoring.py, 6.3); text with no token count and a stop reason other than 'stop' is aborted
    pre = scoring_before_1211(checker.scoring)
    want = [stop_rule_1211(r, checker.scoring.stop_kind(r), pre) for r in grid]
    differ = [r for r, w in zip(grid, want) if checker.stop_kind(r, t) != w]
    held = sum(1 for r, w in zip(grid, want) if w != checker.scoring.stop_kind(r))
    kinds = {k: sum(1 for r in grid if checker.stop_kind(r, t) == k) for k in ("cap", "length", "aborted", None)}
    expect(not differ and all(kinds.values()),
           "the checker's own stop_kind agrees with scoring.stop_kind on %d rows that name their budget - None on a "
           "transport failure (ok_http false or a text 'ERROR: ...'), 'aborted' on text with no token count and a stop "
           "reason other than 'stop' (audit 2026-12-11, 4.3.c and 6.3) (cap %d, length %d, aborted %d, finished %d)%s"
           % (len(grid), kinds["cap"], kinds["length"], kinds["aborted"], kinds[None],
              "" if not pre else "; bench/scoring.py is older than its repair of 2026-12-11 (6.3): %d rows were held to "
              "the rule of that repair instead of to its answer" % held), differ[:2])
    bare = {"tier": "v2_coding", "ok_http": True, "response": "text", "eval_count": BUDGET}
    expect(checker.stop_kind(bare, t) == "cap" and checker.scoring.stop_kind(bare) is None
           and checker.stop_kind(dict(bare, eval_count=BUDGET - 1, done_reason="stop"), t) is None
           and checker.stop_kind(None, t) is None,
           "a row that does not name its budget is held to the budget of the test; no row, no verdict about the stop")

    # The engine's stop reason in the other spellings the reasoning and text checkers read: an
    # OpenAI-compatible server says finish_reason, llama.cpp's own endpoint stop_type "limit", and
    # "max_tokens" is a length stop under another name. (Old: only done_reason "length" was read, so
    # the reference answer in such a row PASSED here and failed in v2/reasoning.)
    answer = as_response(t, read(d, t["ref"]))
    fin = lambda **kw: dict(row_of(answer, "finished"), **kw)
    in_meta = lambda **kw: dict(row_of(answer, "finished"), meta=dict({"num_predict": BUDGET}, **kw))
    spelled = (("done_reason max_tokens", fin(done_reason="max_tokens"), "done_reason max_tokens"),
               ("finish_reason length on the row", dict(fin(finish_reason="length"), meta={"num_predict": BUDGET}), "finish_reason length"),
               ("finish_reason Length in meta", in_meta(finish_reason=" Length "), "finish_reason length"),
               ("stop_type limit", dict(fin(stop_type="limit"), meta={"num_predict": BUDGET}), "stop_type limit"),
               ("stop_reason max_tokens in meta", in_meta(stop_reason="max_tokens"), "stop_reason max_tokens"),
               ("an empty done_reason on the row, length in meta", dict(fin(done_reason=""), meta={"num_predict": BUDGET, "done_reason": "length"}),
                "done_reason length"))
    got = [(label, checker.stop_kind(r, t), checker.grade_one(t, answer, r)) for label, r, _ in spelled]
    expect(all(kind == "length" and v == (False, "unfinished: the engine stopped it with " + said)
               for (label, kind, v), (_, _, said) in zip(got, spelled)),
           "a length stop under another field or word (done_reason max_tokens, finish_reason length on the row or in meta, "
           "stop_type limit, stop_reason) is an unfinished generation: the reference answer FAILS and the reason names the "
           "field and the value", [(label, kind, v) for label, kind, v in got if kind != "length" or v[0]][:3])
    other_stop = [dict(fin(finish_reason="stop"), meta={"num_predict": BUDGET}), dict(fin(stop_type="eos"), meta={"num_predict": BUDGET}),
                  dict(fin(finish_reason="stop", eval_count=None), meta={"num_predict": BUDGET})]
    expect(all(checker.stop_kind(r, t) is None for r in other_stop) and checker.grade_one(t, answer, other_stop[0])[0],
           "... and a stop reason that is no length stop (finish_reason stop, stop_type eos) is a finished generation, also "
           "where it is the only field that says the engine ended the reply itself (no token count: not 'aborted')",
           [checker.stop_kind(r, t) for r in other_stop])

    # A damaged row: a token count or a recorded budget that is not a whole number. Whether the
    # generation ran into its budget cannot be told. (Old: the count was skipped and the reference
    # answer in such a row passed.)
    broken = (("eval_count '48,000'", fin(eval_count="48,000")), ("eval_count 'abc'", fin(eval_count="abc")),
              ("eval_count 900.5", fin(eval_count=900.5)), ("eval_count '900.0' as text", fin(eval_count="900.0")),
              ("eval_count a list", fin(eval_count=[900])), ("eval_count true", fin(eval_count=True)),
              ("meta.num_predict '32k'", in_meta(num_predict="32k", done_reason="stop")),
              ("meta.max_tokens 32000.5", in_meta(max_tokens=32000.5, done_reason="stop")),
              ("meta.n_predict a list", in_meta(n_predict=[1], done_reason="stop")))
    got = [(label, checker.damaged(r), checker.grade_one(t, answer, r)) for label, r in broken]
    expect(all(bad and not ok and why == "damaged row: %s - whether the generation finished cannot be told" % bad
               for _, bad, (ok, why) in got),
           "a damaged row - a token count or a recorded budget that is not a whole number (%d spellings) - FAILS by name, "
           "'damaged row: ...', whatever its text is" % len(broken), [(label, bad, v) for label, bad, v in got if not bad or v[0]][:3])
    whole = [fin(eval_count="900"), fin(eval_count=900.0), fin(eval_count=" 900 "), in_meta(num_predict=str(BUDGET), done_reason="stop"),
             in_meta(num_predict=float(BUDGET), done_reason="stop"), fin()]
    expect(all(checker.damaged(r) is None for r in whole) and checker.damaged(None) is None
           and all(checker.grade_one(t, answer, r)[0] for r in whole),
           "... and a whole number written as text or as a float (\"900\", 900.0, \"%d\") is a whole number: such a row is "
           "graded, and the reference answer in it passes" % BUDGET, [checker.damaged(r) for r in whole])

    # A token count below zero (finding 3.1 of the external review of 2026-12-09): a whole number, and no
    # count an engine gave. 0 stays a count. (Old: damaged() answered nothing for -5, the reference answer in
    # such a row passed, and the model was ranked on it.)
    below_zero = (-1, -5, "-5", -1.0, " -5 ", -(10 ** 12 - 1))
    got = [(v, checker.damaged(fin(eval_count=v)), checker.grade_one(t, answer, fin(eval_count=v))) for v in below_zero]
    expect(all(bad == "eval_count %r is negative" % (v,)
               and verdict == (False, "damaged row: %s - whether the generation finished cannot be told" % bad)
               for v, bad, verdict in got),
           "a token count below zero (-1, -5, \"-5\", -1.0; %d spellings) makes a damaged row named 'eval_count <value> is "
           "negative': the reference answer in it FAILS by that name" % len(below_zero),
           [g for g in got if g[1] != "eval_count %r is negative" % (g[0],) or g[2][0]][:3])
    zero = (0, "0", 0.0, "-0", -0.0)
    expect(all(checker.damaged(fin(eval_count=v)) is None for v in zero),
           "... and a count of zero, however it is written (0, \"0\", 0.0, \"-0\", -0.0), is a count: the row is not damaged",
           [checker.damaged(fin(eval_count=v)) for v in zero])

    # A recorded budget that is not positive (fourth external review, 2026-12-08). -1 is what an
    # engine reads as "no limit": the row was not generated under the budget of the suite. It is a
    # damaged row by name, like a budget that is not a whole number, and its value is never a cap.
    # (Old: named_budget returned -1, stop_kind compared 900 >= -1, and every such row - the
    # reference answer in it too - was reported as cut at the token cap.)
    keys = ("num_predict", "n_predict", "max_tokens")
    budget_row = lambda count, **meta: dict(fin(eval_count=count), meta=dict(meta, done_reason="stop"))
    unlimited = [("meta.%s %r, %d tokens" % (key, v, count), budget_row(count, **{key: v}), key, v)
                 for key in keys for v in (-1, 0, "-1", -1.0) for count in (900, BUDGET)]
    unlimited.append(("meta.num_predict %d next to meta.max_tokens -1" % BUDGET,
                      budget_row(BUDGET, num_predict=BUDGET, max_tokens=-1), "max_tokens", -1))
    got = [(label, checker.damaged(r), checker.grade_one(t, answer, r)) for label, r, _, _ in unlimited]
    by_name = ["meta.%s %r is not a positive budget" % (key, v) for _, _, key, v in unlimited]
    expect(all(bad == name and verdict == (False, "damaged row: %s - whether the generation finished cannot be told" % name)
               for (_, bad, verdict), name in zip(got, by_name)),
           "a recorded budget that is not positive - -1, 0, \"-1\", -1.0 under meta.num_predict, meta.n_predict and "
           "meta.max_tokens (%d rows) - makes a damaged row: the reference answer in it FAILS by name, 'damaged row: "
           "meta.<key> <value> is not a positive budget ...'" % len(unlimited),
           [(label, bad, v) for (label, bad, v), name in zip(got, by_name) if bad != name or v[0]][:3])
    got = [(label, checker.stop_kind(r, t), checker.unfinished(r, t), checker.named_budget(r)) for label, r, _, _ in unlimited]
    expect(all(kind is None and why == "" and budget is None for _, kind, why, budget in got),
           "... and such a value is never a cap: the reference answer in a row with meta.num_predict -1 is NOT reported as "
           "cut at the token cap - not at 900 tokens (old: 900 >= -1) and not at %d, where the budget of the test would "
           "say so if it stood in; named_budget names no budget for these rows" % BUDGET,
           [g for g in got if g[1:] != (None, "", None)][:3])

    # A number that is no count of tokens: 10**12 or more, in either direction (review of 2026-12-08). JSON can
    # carry an integer of 400 digits, and float() in the line that tests for a positive budget cannot hold it.
    # (Old: damaged() raised OverflowError on such a budget and the command line ended in a traceback; the same
    # digits written as text were read as a positive budget and the row was scored.) Text is a whole number only
    # when it holds the digits 0-9 with an optional sign and blanks around them: digits between two control
    # characters ended damaged() and as_budget() with a ValueError until the pass of 2026-12-09 - the pattern
    # read the character as a blank and int() does not -, and digits of another script were read as a budget.
    huge = [("%s: %s" % (where, label), fin(eval_count=v) if where == "eval_count" else budget_row(900, **{where: v}))
            for label, v in (("an integer of 400 digits", 10 ** 400), ("minus an integer of 400 digits", -10 ** 400),
                             ("400 digits as text", "9" * 400), ("10**12", 10 ** 12), ("1e300", 1e300),
                             ("13 digits as text", "1" + "0" * 12), ("Infinity", float("inf")), ("minus Infinity", float("-inf")),
                             ("NaN", float("nan")), ("digits between two control characters", "\x1f48\x1f"),
                             ("digits between no-break spaces", "\u00a048\u00a0"), ("digits of another script", "\u0664\u0668"))
            for where in ("eval_count",) + keys]
    try:                                        # (a row whose token COUNT is such a number still names its budget)
        got = [(label, checker.damaged(r), checker.grade_one(t, answer, r),
                None if label.startswith("eval_count") else checker.named_budget(r)) for label, r in huge]
        raised = ""
    except Exception as e:                      # what this check is for: nothing may raise on such a row
        got, raised = [], "%s: %s" % (type(e).__name__, str(e)[:80])
    expect(not raised and all(bad and bad.endswith("is not a whole number") and budget is None
                              and verdict == (False, "damaged row: %s - whether the generation finished cannot be told" % bad)
                              for _, bad, verdict, budget in got),
           "a number that is no count of tokens - 10**12 or more in either direction, up to an integer of 400 digits, "
           "Infinity and NaN, as a number or as text - and text that is not the digits 0-9 (control characters, no-break "
           "spaces, digits of another script), as the token count or under each of the three budget keys (%d rows), makes a "
           "damaged row named '... is not a whole number': nothing raises, the reference answer in it FAILS by name, and the "
           "value is never a budget" % len(huge), raised or [(label, str(bad)[:60], v[0]) for label, bad, v, _ in got if not bad or v[0]][:3])
    edge = [budget_row(900, num_predict=10 ** 12 - 1), budget_row(900, max_tokens="9" * 12), fin(eval_count=10 ** 12 - 1)]
    expect(all(checker.damaged(r) is None for r in edge) and checker.as_budget(10 ** 12 - 1) == 10 ** 12 - 1
           and checker.as_budget("9" * 12) == 10 ** 12 - 1 and checker.as_budget(10 ** 12) is None
           and checker.as_budget("9" * 400) is None and checker.as_budget(10 ** 400) is None
           and checker.as_budget(1e300) is None and checker.COUNT_LIMIT == 10 ** 12
           and all(checker.as_budget(v) is None for v in (float("inf"), float("nan"), "\x1f48\x1f", "\u00a048\u00a0", "\u0664\u0668"))
           and checker.as_budget(" 48000" + chr(10)) == 48000,
           "... and a whole number below 10**12 is read as before: the bound is checker.COUNT_LIMIT; as_budget reads text as "
           "damaged() does and raises on none of these values")
    positive = [budget_row(count, **{key: v}) for key in keys for v in (2 * BUDGET, str(2 * BUDGET), float(2 * BUDGET))
                for count in (BUDGET + 4000, 2 * BUDGET)]
    got = [(r["eval_count"], checker.damaged(r), checker.named_budget(r), checker.stop_kind(r, t), checker.grade_one(t, answer, r))
           for r in positive]
    expect(all(bad is None and budget == 2 * BUDGET and kind == ("cap" if count == 2 * BUDGET else None)
               and (verdict == (False, UNFINISHED["cap"]) if count == 2 * BUDGET else verdict[0])
               for count, bad, budget, kind, verdict in got),
           "... and a positive budget is read as before, under each of the three keys and written as %d, \"%d\" or %.1f: "
           "the row is held to the budget IT names - the reference answer passes at %d tokens and is cut at the cap at %d"
           % (2 * BUDGET, 2 * BUDGET, 2 * BUDGET, BUDGET + 4000, 2 * BUDGET), [g for g in got if g[1] or g[2] != 2 * BUDGET][:3])

    # the same verdicts without the benchmark modules: a copy of checker.py alone, LLM_BENCH_DIR empty
    alone, empty = os.path.join(ROOT, "alone"), os.path.join(ROOT, "no_bench_here")
    os.makedirs(alone)
    os.makedirs(empty)
    shutil.copy(os.path.join(HERE, "checker.py"), alone)
    cases = [(t, answer, row_of(answer, kind, named)) for kind in ("cap", "length", "aborted") for named in (True, False)]
    cases += [(t, answer, r) for _, r, _ in spelled] + [(t, answer, r) for _, r in broken]
    cases += [(t, answer, r) for _, r, _, _ in unlimited]
    cases += [(t, "", row_of("", "finished")), (t, "", None), (t, "   ", row_of("   ", "cap")),
              (t, answer, row_of(answer, "finished")), (t, answer, None)]
    path = os.path.join(ROOT, "standalone_cases.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cases, f)
    env = dict(os.environ, LLM_BENCH_DIR=empty)
    env.pop("PYTHONPATH", None)
    p = subprocess.run([sys.executable, "-B", "-c", STANDALONE, alone, path], capture_output=True, text=True, env=env,
                       cwd=alone)
    try:
        got = json.loads(p.stdout)
    except ValueError:
        got = {"bench_modules": None, "verdicts": [], "error": (p.stderr or p.stdout)[-300:]}
    here = [list(checker.grade_one(*c)) for c in cases]
    expect(got["bench_modules"] is False, "a copy of checker.py with no benchmark modules in reach imports and runs", got)
    expect(got["verdicts"][:-2] == here[:-2] and not any(v[0] for v in here[:-2]),
           "without the benchmark modules: the same verdict and the same reason for all %d unfinished, damaged and empty "
           "generations" % (len(cases) - 2), (got["verdicts"][:-2], here[:-2]))
    expect(got["verdicts"][-2:] == ["BenchModulesMissing"] * 2 and all(v[0] for v in here[-2:]),
           "without the benchmark modules a finished answer is not graded at all: BenchModulesMissing, no guess",
           got["verdicts"][-2:])
    # a benchmark folder whose grader.py cannot be imported (a module it needs is missing): the same again
    half = os.path.join(ROOT, "half_a_bench")
    os.makedirs(half)
    with open(os.path.join(half, "grader.py"), "w", encoding="utf-8") as f:
        f.write("import scoring\nfrom a_module_that_is_not_there import something\n")
    with open(os.path.join(half, "scoring.py"), "w", encoding="utf-8") as f:
        f.write("PROTOCOL_VERSION = 'none'\n")
    p = subprocess.run([sys.executable, "-B", "-c", STANDALONE, alone, path], capture_output=True, text=True,
                       env=dict(env, LLM_BENCH_DIR=half), cwd=alone)
    try:
        got = json.loads(p.stdout)
    except ValueError:
        got = {"bench_modules": None, "verdicts": [], "error": (p.stderr or p.stdout)[-300:]}
    expect(got["bench_modules"] is False and got["verdicts"][:-2] == here[:-2]
           and got["verdicts"][-2:] == ["BenchModulesMissing"] * 2,
           "a benchmark folder whose grader.py cannot be imported is the same case: no traceback, the same verdicts for "
           "unfinished and empty generations, BenchModulesMissing for the rest", got)


def check_one_answer(tests, manifest, d):
    """What checker.py's docstring says bench/grader.py does with several blocks, for one test of
    each kind that runs a single block."""
    for vt, usage in (("python", "```python\nprint(\"an illustration only\")\n```\n"),
                      ("sqlite", "```text\n| a | b |\n| 1 | 2 |\n```\n"),
                      ("stdio", "```text\n3\n1 2 3\n```\n")):
        t = next((x for x in tests.values() if x["verify_type"] == vt), None)
        if t is None:
            continue
        ref = as_response(t, read(d, t["ref"]))
        wrong = as_response(t, read(d, manifest[t["id"]][0]["file"]))
        cases = {"a correct version, then a different, wrong final version": (ref + "\nBetter:\n\n" + wrong, False),
                 "a wrong version, then the right final version": (wrong + "\nCorrected:\n\n" + ref, True),
                 "the right version, then a block that is not a version of the solution": (ref + "\nFor example:\n\n" + usage, True)}
        if vt == "python":
            name = checker.grader.required_names(t)[0]
            kind = "class" if name[:1].isupper() else "def"
            stub = "```python\n%s %s%s:\n    ...\n```\n" % (kind, name, "" if kind == "class" else "(*args)")
            cases["the right version, then an outline of it ('...')"] = (ref + "\nInterface:\n\n" + stub, True)
        for label, (response, want) in cases.items():
            ok, why = checker.grade_one(t, response, row_of(response, "finished"))
            expect(ok == want, "one answer, %s (%s): %s %s" % (vt, t["id"], "passes" if want else "fails", label), why)


def run_cli(args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = checker.main(args)
    return code, out.getvalue()


def check_command_line(tests_path, tests, seed_entry, other):
    ids = list(tests)

    def rows_for(model, tid, k):
        """k samples of one cell, each a generation that did not finish - cap, length, abort in
        turn - so that the cell fails without any code being run."""
        out = []
        for i in range(1, k + 1):
            r = row_of("```python\npass\n```", ("cap", "length", "aborted")[(i - 1) % 3])
            r.update(model=model, test_id=tid, sample=i)
            r["meta"]["tests_seed"] = seed_entry
            out.append(r)
        return out

    real = checker.grade_one

    def graded(test, response, row=None):
        """The real verdict for what is unfinished; a PASS for the one marked answer, so that the
        aggregation is tested on fractions without running 30 references again."""
        if response == "MARKED-AS-PASSING" and not checker.unfinished(row, test, response):
            return True, "ok"
        return real(test, response, row)

    rows = []
    for tid in ids:
        rs = rows_for("all-thirty", tid, 3)
        if tid == ids[0]:
            for r in rs[:2]:                                   # 2 of 3 samples of the first test pass
                r.update(response="MARKED-AS-PASSING", eval_count=900)
                r["meta"]["done_reason"] = "stop"
        rows += rs
    for tid in ids[:20]:
        rows += rows_for("stopped-after-20", tid, 3)
    for tid in ids:
        rows += rows_for("uneven", tid, 2 if tid == ids[-1] else 3)
    for tid in ids:
        rows += rows_for("mixed", tid, 3)
    legacy = dict(row_of("```python\npass\n```", "cap"), model="mixed", test_id=ids[0])       # no sample index
    rows.append(legacy)
    for tid in ids:                                            # an empty reply with the whole budget spent
        rows.append(dict(row_of("", "cap"), model="silent", test_id=tid, sample=1))
    path = os.path.join(ROOT, "rows_cli.jsonl")
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in rows))
    csv_path = os.path.join(ROOT, "scored.csv")
    checker.grade_one = graded
    try:
        code, text = run_cli([tests_path, path, csv_path])
    finally:
        checker.grade_one = real
    lines = {l.split()[0]: l for l in text.splitlines() if l and not l.startswith(" ")}
    mean = (2 / 3) / len(ids)
    no_mean = lambda line: not re.search(r"\s[01]\.\d{3}\s", line)
    expect("%5.3f" % mean in lines.get("all-thirty", "") and lines["all-thirty"].rstrip().endswith("complete"),
           "command line: a run that reached every test gets its mean over all %d tests (%.3f) and is marked complete"
           % (len(ids), mean), lines.get("all-thirty"))
    expect("INCOMPLETE: 20 of %d tests attempted" % len(ids) in lines.get("stopped-after-20", "")
           and no_mean(lines["stopped-after-20"]),
           "command line: a run that stopped after 20 of %d tests is INCOMPLETE and has no mean, overall or per group"
           % len(ids), lines.get("stopped-after-20"))
    expect("INCOMPLETE: cells hold 2 to 3 samples" in lines.get("uneven", "") and no_mean(lines["uneven"]),
           "command line: a run whose cells hold 2 to 3 samples is INCOMPLETE and has no mean", lines.get("uneven"))
    expect(code == 3 and " ? " in lines.get("mixed", "") + " " and "could not be scored" in lines.get("mixed", "")
           and "holds base rows with a sample index next to rows without one" in text and no_mean(lines.get("mixed", "")),
           "command line: a cell that holds rows with and without a sample index - no traceback, the cell is shown as "
           "'?', the message names the cell, the run has no mean, the exit code is 3 (the scheme of 2026-12-11: 3 for a "
           "cell that could not be scored, as in the reasoning and text checkers; until then 1)", (code, lines.get("mixed")))
    want = "all-thirty %s 0.00: 3 of 3 samples failed: %s" % (ids[1], " | ".join(UNFINISHED[k] for k in ("cap", "length", "aborted")))
    expect(want in text, "command line: a lost sample that did not finish is listed with the kind of stop - cap, length, "
           "abort - not as 'cut at the token cap' for all three", [l for l in text.splitlines() if ids[1] in l][:2])
    expect("all-thirty %s 0.67: 1 of 3 samples failed: %s" % (ids[0], UNFINISHED["aborted"]) in text,
           "command line: a cell at 2/3 is listed with the reason of the one sample that failed")
    expect("protocol %s (bench/scoring.py)" % checker.scoring.PROTOCOL_VERSION in text.splitlines()[0],
           "command line: the header names the version of the scoring rules that bench/scoring.py carries", text.splitlines()[0])
    expect("silent %s 0.00: 1 of 1 samples failed: %s" % (ids[0], UNFINISHED["cap"]) in text
           and "  complete" in lines.get("silent", ""),
           "command line: an empty reply that used up the budget is listed as cut at the token cap, not as a transport "
           "failure", lines.get("silent"))
    with open(tests_path, encoding="utf-8") as f:
        asked = json.load(f).get("samples_per_cell")
    expect(asked == 3 and lines.get("silent", "").rstrip().endswith("complete; 1 sample(s) per cell, the tests file asks for 3")
           and "0.000" in lines.get("silent", "") and lines.get("all-thirty", "").rstrip().endswith("complete"),
           "command line: a complete run with one sample in every cell keeps its mean and says both numbers - the tests "
           "file asks for 3 samples per cell; a run with three is plainly 'complete'",
           (asked, lines.get("silent", "")[-90:], lines.get("all-thirty", "")[-30:]))
    table = {l.split(",")[0]: l.split(",") for l in read(ROOT, "scored.csv").splitlines()}
    head = table["model"]
    col = lambda model, name: table[model][head.index(name)]
    expect(col("all-thirty", "complete") == "yes" and col("all-thirty", "mean") == "%.4f" % mean
           and col("stopped-after-20", "complete") == "no" and col("stopped-after-20", "mean") == ""
           and col("stopped-after-20", "attempted") == "20/%d" % len(ids) and col("stopped-after-20", "algorithmic") == ""
           and col("mixed", ids[0]) == "?" and col("mixed", "mean") == "",
           "command line: the CSV carries the mean only for the complete run, and says attempted / complete for every model",
           (table.get("all-thirty", [])[-6:], table.get("stopped-after-20", [])[-6:]))

    # a test whose definition is annulled: shown, but in no mean and no count
    with open(tests_path, encoding="utf-8") as f:
        doc = json.load(f)
    doc["tests"][-1]["annulled"] = {"date": "2026-12-06", "reason": "self-test"}
    path_annulled = os.path.join(ROOT, "tests_annulled.json")
    with open(path_annulled, "w", encoding="utf-8") as f:
        json.dump(doc, f)
    checker.grade_one = graded
    try:
        code, text = run_cli([path_annulled, path])
    finally:
        checker.grade_one = real
    lines = {l.split()[0]: l for l in text.splitlines() if l and not l.startswith(" ")}
    mean = (2 / 3) / (len(ids) - 1)
    expect("annulled, in no mean and no count: %s" % ids[-1] in text and "%5.3f" % mean in lines.get("all-thirty", "")
           and lines["all-thirty"].rstrip().endswith("complete")
           and "INCOMPLETE: 20 of %d tests attempted" % (len(ids) - 1) in lines.get("stopped-after-20", ""),
           "command line: a test whose definition says 'annulled' is shown but counts nowhere - the mean is over the "
           "other %d tests (%.3f), and so is 'attempted'" % (len(ids) - 1, mean),
           (lines.get("all-thirty", "")[-60:], lines.get("stopped-after-20", "")[-60:]))

    foreign = [dict(r, meta=dict(r["meta"], tests_seed=other)) for r in rows_for("all-thirty", ids[0], 3)]
    path2 = os.path.join(ROOT, "rows_other_set.jsonl")
    with open(path2, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in foreign))
    code, text = run_cli([tests_path, path2])
    expect(code == 1 and text.startswith("NOT SCORED") and "all-thirty" not in text
           and ("3 row(s) of set %r" % str(other)) in text and repr(seed_entry) in text,
           "command line: rows generated from the other instance set (%r) are not scored against %s: the message says "
           "how many rows of which set were refused and names the seed entry of the tests file; exit code 1"
           % (other, os.path.basename(tests_path)), (code, text[:300]))
    # ... and so are rows of another LIVE set: the seed entry of a live set is the word with a fingerprint
    # of its content, so a live set that was generated again is another set (old: every live set said
    # "live", and rows of two seasons were scored together). Tried on a copy of this tests file whose
    # header reads as a live set's does.
    with open(tests_path, encoding="utf-8") as f:
        as_live = json.load(f)
    as_live.update(seed="live-" + as_live["instance_set"], set="live")
    path_live = os.path.join(ROOT, "tests_as_live.json")
    with open(path_live, "w", encoding="utf-8") as f:
        json.dump(as_live, f)
    season = lambda entry: [dict(r, meta=dict(r["meta"], tests_seed=entry)) for r in rows_for("all-thirty", ids[0], 3)]
    with open(path2, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in season("live-0123456789ab")))
    code, text = run_cli([path_live, path2])
    expect(code == 1 and text.startswith("NOT SCORED") and "3 row(s) of set 'live-0123456789ab'" in text
           and repr(as_live["seed"]) in text,
           "command line: rows of ANOTHER live set (another fingerprint in the seed entry) are not scored against a live "
           "set: message with the number of rows, exit code 1", (code, text[:300]))
    with open(path2, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in season(as_live["seed"])))
    code, text = run_cli([path_live, path2])
    expect(code == 0 and "NOT SCORED" not in text and "all-thirty" in text,
           "command line: ... and rows that carry the seed entry of that live set are scored", (code, text[:300]))

    # a damaged row: its cell is not scored (shown as '?'), the run has no mean, exit code 1
    hurt = []
    for tid in ids:
        for r in rows_for("damaged-count", tid, 3):
            if tid == ids[0] and r["sample"] == 2:
                r["eval_count"] = "48,000"
            hurt.append(r)
    path_hurt = os.path.join(ROOT, "rows_damaged.jsonl")
    with open(path_hurt, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in hurt))
    code, text = run_cli([tests_path, path_hurt])
    line = next((l for l in text.splitlines() if l.startswith("damaged-count")), "")
    expect(code == 3 and " ? " in line + " " and "1 cell(s) could not be scored" in line and no_mean(line)
           and ("damaged-count %s: a row of the cell is damaged (eval_count '48,000' is not a whole number)" % ids[0]) in text,
           "command line: a cell that holds a damaged row (eval_count \"48,000\") is not scored - shown as '?', listed with "
           "the reason, the run has no mean, exit code 3 (old: the row was graded as a finished generation)",
           (code, line[-140:], text[-300:]))

    # rows that name another token budget than the tests file gives: scored as they stand, and listed
    doubled = []
    for tid in ids:
        for r in rows_for("double-budget", tid, 1):
            r.update(response="MARKED-AS-PASSING", eval_count=BUDGET + 4000)    # more than the suite gives, finished by itself
            r["meta"].update(num_predict=2 * BUDGET, done_reason="stop")
            doubled.append(r)
    path3 = os.path.join(ROOT, "rows_other_budget.jsonl")
    with open(path3, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in doubled))
    csv3 = os.path.join(ROOT, "scored_other_budget.csv")
    checker.grade_one = graded
    try:
        code, text = run_cli([tests_path, path3, csv3])
    finally:
        checker.grade_one = real
    line = next((l for l in text.splitlines() if l.startswith("double-budget")), "")
    table3 = {l.split(",")[0]: l.split(",") for l in read(ROOT, "scored_other_budget.csv").splitlines()}
    expect(code == 0 and "1.000" in line and "%d row(s) under ANOTHER TOKEN BUDGET" % len(ids) in line
           and "double-budget: %d scored row(s) name a budget of %d tokens; the tests file gives %d"
           % (len(ids), 2 * BUDGET, BUDGET) in text
           and table3["double-budget"][table3["model"].index("rows_under_another_budget")] == str(len(ids))
           and col("all-thirty", "rows_under_another_budget") == "0",
           "command line: rows that name another token budget than the tests file gives are scored as they stand - an "
           "answer of %d tokens under a budget of %d passes - and are listed with both budgets, in the CSV as well"
           % (BUDGET + 4000, BUDGET), (code, line[-120:], text[-300:]))

    # rows whose recorded budget is not positive (meta.num_predict -1, "no limit"): damaged rows. Their cells
    # are not scored; they are not listed as a run "under another token budget of -1 tokens", and no sample
    # is called cut at the cap. Next to them a model whose rows name the budget of the suite, as a control.
    unlimited = []
    for tid in ids:
        for model, budget in (("no-limit", -1), ("with-budget", BUDGET)):
            for r in rows_for(model, tid, 1):
                r.update(response="MARKED-AS-PASSING", eval_count=900)
                r["meta"].update(num_predict=budget, done_reason="stop")
                unlimited.append(r)
    path5 = os.path.join(ROOT, "rows_no_limit.jsonl")
    with open(path5, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in unlimited))
    checker.grade_one = graded
    try:
        code, text = run_cli([tests_path, path5])
    finally:
        checker.grade_one = real
    line = next((l for l in text.splitlines() if l.startswith("no-limit")), "")
    control = next((l for l in text.splitlines() if l.startswith("with-budget")), "")
    expect(code == 3 and line.split()[1:len(ids) + 1] == ["?"] * len(ids) and no_mean(line)
           and "INCOMPLETE: %d cell(s) could not be scored" % len(ids) in line
           and ("no-limit %s: a row of the cell is damaged (meta.num_predict -1 is not a positive budget)" % ids[0]) in text
           and "cut at the token cap" not in text and "ANOTHER TOKEN BUDGET" not in text and "budget of -1" not in text
           and "1.000" in control and "complete" in control and "INCOMPLETE" not in control,
           "command line: rows that record a budget of -1 (meta.num_predict) are damaged rows - every cell of the run is "
           "shown as '?' and listed with the reason, the run has no mean, exit code 3; nothing is called cut at the cap "
           "and nothing is listed as a run under a budget of -1 tokens (old: a mean of 0.000, every sample 'cut at the "
           "token cap'); the same answers in rows that name the budget of the suite score 1.000",
           (code, line[-150:], control[-80:]))

    # input the command line cannot use: a message, never a traceback - exit code 1 for a file that cannot be
    # used (nothing was scored), 2 for a command line that is wrong (the scheme of 2026-12-11; until then 2 for both)
    path4 = os.path.join(ROOT, "rows_not_objects.jsonl")
    with open(path4, "w", encoding="utf-8") as f:
        f.write(json.dumps(doubled[0]) + "\n[1, 2]\n")
    not_tests = os.path.join(ROOT, "not_a_tests_file.json")
    with open(not_tests, "w", encoding="utf-8") as f:
        f.write("[1, 2]\n")
    for args, what, said, want in (
            ([tests_path, path4], "a results line that is JSON but not an object", "line 2 is JSON but not an object", 1),
            ([tests_path, os.path.join(ROOT, "no_such_results.jsonl")], "a results file that is not there", "cannot be read", 1),
            ([os.path.join(ROOT, "no_such_tests.json"), path], "a tests file that is not there", "cannot be read", 1),
            ([not_tests, path], "a tests file that is no tests file", "is not a tests file", 1),
            ([tests_path, path.replace(".jsonl", ".txt")], "a file whose kind cannot be told from its name", "cannot tell what", 2),
            ([], "no argument", "Usage as a script", 2)):
        try:
            code, text = run_cli(args)
        except BaseException as e:                       # noqa: BLE001 - a traceback or SystemExit is the failure
            code, text = None, "%s: %s" % (type(e).__name__, e)
        expect(code == want and said in text, "command line: %s - a message and exit code %d, not a traceback" % (what, want),
               (code, text[:200]))
    code, text = run_cli(["--help"])
    expect(code == 0 and "Usage as a script" in text, "command line: --help prints the usage and exits with 0", code)


def check_audit_1211(tests_path, tests, d):
    """The repairs after the external audit of 2026-12-11 (4.1, 4.3, 6.1.g), each with the case that
    showed the defect."""
    import csv as csv_module
    import hashlib
    with open(tests_path, encoding="utf-8") as f:
        doc = json.load(f)
    t = next(x for x in tests.values() if x["verify_type"] == "python")
    ref = as_response(t, read(d, t["ref"]))
    folder = os.path.join(ROOT, "audit_1211")
    os.makedirs(folder, exist_ok=True)
    tests_copy = os.path.join(folder, "tests.json")
    shutil.copyfile(tests_path, tests_copy)
    digest = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
    before = digest(tests_copy)
    odd_name = 'a,b,"c'
    finished = dict(row_of(ref, "finished"), model=odd_name, test_id=t["id"], sample=1)
    finished["meta"]["tests_seed"] = doc["seed"]
    results = os.path.join(folder, "results.jsonl")
    with open(results, "w", encoding="utf-8") as f:
        f.write(json.dumps(finished) + "\n")

    # 4.1.a: the two files in the order of the text checker - the tests file is read, not overwritten
    code, text = run_cli([results, tests_copy])
    expect(code == 0 and digest(tests_copy) == before and odd_name in text,
           "audit 4.1.a: 'checker.py results.jsonl tests.json' (the order of the text checker) reads the tests file and "
           "scores the rows; the tests file is unchanged (until 2026-12-11 it was overwritten with the CSV table)",
           (code, text[:200]))
    for args, what in (([tests_copy, results, os.path.join(folder, "x.json")], "a table to write that ends in .json"),
                       ([results, tests_copy, "--csv", tests_copy], "--csv naming the tests file"),
                       ([results, "--csv", results], "--csv naming the results file"),
                       ([results, tests_copy, os.path.join(folder, "x.csv"), os.path.join(folder, "y.csv")], "two tables")):
        code, text = run_cli(args)
        expect(code == 2 and digest(tests_copy) == before and not os.path.exists(os.path.join(folder, "x.json"))
               and not os.path.exists(os.path.join(folder, "x.csv")),
               "audit 4.1.a: %s - a usage error (exit code 2); nothing is written" % what, (code, text[:200]))
    # 4.1.b: the table is written with the csv module - a model name with a comma and a quote is one field
    table = os.path.join(folder, "scored.csv")
    code, text = run_cli([results, tests_copy, "--csv", table])
    rows = list(csv_module.reader(open(table, encoding="utf-8", newline=""))) if os.path.isfile(table) else []
    expect(code == 0 and len(rows) == 2 and len(rows[1]) == len(rows[0]) and rows[1][0] == odd_name
           and digest(tests_copy) == before and not [n for n in os.listdir(folder) if n.endswith(".tmp")],
           "audit 4.1.b: the CSV table keeps a model name with a comma and a quote in one field (every row has as many "
           "fields as the header), and no temporary file is left behind",
           (code, [len(r) for r in rows], rows[1][:1] if len(rows) > 1 else rows))

    # 4.3.a: a row whose meta is not an object - the cell is not scored, by name; no traceback
    for meta in ("abc", [1], 5, True):
        hurt = dict(finished, meta=meta)
        try:
            cells, problems = checker.score(tests, [hurt])
            said = problems[0][2] if problems else ""
        except Exception as e:                           # noqa: BLE001 - a traceback is the failure
            cells, said = {}, "RAISED %s: %s" % (type(e).__name__, e)
        try:
            checker.grade_one(t, ref, hurt)
            raised = ""
        except checker.UnreadableRow as e:
            raised = str(e)
        except Exception as e:                           # noqa: BLE001
            raised = "another exception: %s" % type(e).__name__
        expect("`meta` that is not an object" in said and not cells.get(odd_name)
               and "`meta` that is not an object" in raised,
               "audit 4.3.a: a row whose meta is %r - score() lists its cell as one that cannot be scored, grade_one "
               "raises UnreadableRow with the reason (until 2026-12-11 bench/scoring.py raised AttributeError)" % (meta,),
               (said, raised))
    # 4.3.b: a transport failure holds no answer, whatever text the row carries
    got = checker.grade_one(t, ref, dict(finished, ok_http=False))
    expect(got == (False, checker.NO_ANSWER),
           "audit 4.3.b: grade_one on a row with ok_http false and a full answer: no answer (until 2026-12-11 it passed)", got)
    # 4.3.c: such a row has no stop kind, also at the cap or with done_reason length
    kinds = [checker.stop_kind(dict(row_of(ref, k), ok_http=False), t) for k in ("cap", "length", "aborted")]
    expect(kinds == [None, None, None],
           "audit 4.3.c: stop_kind of a row with ok_http false is None at the cap and with done_reason length "
           "(aggregate.py counted it as 'no answer' AND as an unfinished generation)", kinds)
    # 4.3 (budget): a finished row that names no budget is graded under the budget this file used. The reply has
    # prose in front of its code: bench/grader.py grades a reply that OPENS with a code fence whole even when it
    # reads the row as cut (its rule 2b), so the bare reference would pass with and without the repair (second
    # review of 2026-12-11: the first form of this check did not fail on the code of 931675d).
    prose = "Here is the solution.\n\n" + ref
    v1_tier = {"tier": "new", "ok_http": True, "response": prose, "eval_count": BUDGET - 7000, "meta": {}}
    got = checker.grade_one(t, prose, v1_tier)
    keep_view = checker.graded_view
    try:
        checker.graded_view = lambda row, test: row          # the row handed on as it was until 2026-12-11
        bypassed = checker.grade_one(t, prose, v1_tier)
    finally:
        checker.graded_view = keep_view
    expect(checker.stop_kind(v1_tier, t) is None and checker.scoring.is_truncated(v1_tier) and got[0] and not bypassed[0],
           "audit 4.3: a row of %d tokens that names no budget and carries the v1 tier 'new' is finished under the "
           "test's budget of %d; bench/grader.py is handed the row with that budget and grades the answer - prose and "
           "then the code - which passes (handed on as it was until 2026-12-11, bench/scoring.py reads it under the "
           "tier's 20,000 tokens and the answer is erased: FAIL)" % (BUDGET - 7000, BUDGET),
           (checker.stop_kind(v1_tier, t), got, bypassed))
    # second review of 2026-12-11 (6.3 of bench/scoring.py, followed here): a text 'ERROR: ...' is a transport failure;
    # text with no token count and a stop reason other than 'stop' is aborted
    err = dict(row_of("ERROR: timed out", "cap"))
    err_len = dict(row_of("ERROR: timed out", "finished"), done_reason="length")
    got = [checker.stop_kind(err, t), checker.stop_kind(err_len, t), checker.grade_one(t, err["response"], err)]
    expect(got == [None, None, (False, checker.NO_ANSWER)],
           "review 4.3.c: a text 'ERROR: ...' (ok_http true) has no stop kind at the cap or with done_reason length, and "
           "holds no answer (aggregate.py reads it as no answer; until then it was also an unfinished generation)", got)
    for reason in ("error", "unload"):
        r = dict(row_of(ref, "finished"), eval_count=0, done_reason=reason)
        got = (checker.stop_kind(r, t), checker.grade_one(t, ref, r))
        expect(got[0] == "aborted" and got[1] == (False, UNFINISHED["aborted"]),
               "review 6.3: text with 0 tokens and the stop reason %r is aborted, as bench/scoring.py reads it since its "
               "repair (until then: finished, and graded)" % reason, got)
    r = dict(row_of(ref, "finished"), eval_count=0, done_reason="stop")
    expect(checker.stop_kind(r, t) is None and checker.grade_one(t, ref, r)[0],
           "review 6.3: text with 0 tokens and the stop reason 'stop' is finished, as before", checker.grade_one(t, ref, r))
    # 4.3.f: the order of the questions - transport failure, damaged row, unfinished generation, empty response
    got = [checker.grade_one(t, "", dict(row_of("", "cap")))[1], checker.grade_one(t, "", dict(row_of("", "finished"), eval_count="abc"))[1],
           checker.grade_one(t, "", dict(row_of("", "finished")))[1]]
    expect(got[0] == UNFINISHED["cap"] and got[1].startswith("damaged row: eval_count 'abc'") and got[2] == "empty response",
           "audit 4.3.f: an empty reply at the cap is named as cut at the cap, on a damaged row as damaged, else as empty", got)

    # 4.3.e: a cell of an annulled test that cannot be scored makes the run neither INCOMPLETE nor exit code 3
    annulled = json.loads(json.dumps(doc))
    victim = annulled["tests"][1]["id"]
    annulled["tests"][1]["annulled"] = {"date": "2026-12-11", "reason": "self-test"}
    path_a = os.path.join(folder, "tests_annulled.json")
    with open(path_a, "w", encoding="utf-8") as f:
        json.dump(annulled, f)
    rows_a = []
    for tid in tests:                                    # unfinished generations: failed without running any code
        r = dict(row_of("```python\npass\n```", "cap"), model="annulled-hurt", test_id=tid, sample=1)
        if tid == victim:
            r["eval_count"] = "abc"
        rows_a.append(r)
    path_rows = os.path.join(folder, "rows_annulled.jsonl")
    with open(path_rows, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in rows_a))
    code, text = run_cli([path_a, path_rows])
    line = next((l for l in text.splitlines() if l.startswith("annulled-hurt")), "")
    expect(code == 0 and "  complete" in line and "INCOMPLETE" not in line and "(an annulled test: in no count)" in text,
           "audit 4.3.e: a damaged row in an annulled test is listed but counts nowhere - the run is complete, exit code 0 "
           "(until 2026-12-11: INCOMPLETE and exit code 1)", (code, line[-80:]))

    # 6.1.g: cases_block passes the keyword arguments of a case; a table without them is written as before
    H = gen.H
    plain = H.cases_block("f", [{"label": "one", "args": (1,), "want": 2}])
    expect(plain == "_T_cases = [\n    ('case 1 (one)', (1,), 2, None),\n]\n"
                    "for _T_label, _T_args, _T_want, _T_raises in _T_cases:\n    _T_run(_T_label, f, _T_args, _T_want, _T_raises)\n",
           "audit 6.1.g: a table of hidden cases without keyword arguments is written exactly as before", plain)
    block = H.cases_block("f", [{"label": "plain", "args": (1,), "want": 2},
                                {"label": "member", "args": (1,), "kwargs": {"member": True}, "want": 1}])
    src = "def f(x, member=False):\n    return x if member else x + 1\n"
    wrong = "def f(x, member=False):\n    return x + 1\n"
    outcome = []
    for code_ in (src, wrong):
        ns = H.helpers_ns()
        exec(compile(code_, "<f>", "exec"), ns)
        try:
            exec(compile(block, "<cases>", "exec"), ns)
            outcome.append("pass")
        except AssertionError as e:
            outcome.append("fail: %s" % e)
    expect(outcome[0] == "pass" and outcome[1].startswith("fail: case 2 (member)")
           and H.failed_cases(wrong, "f", [{"label": "member", "args": (1,), "kwargs": {"member": True}, "want": 1}]),
           "audit 6.1.g: a case with keyword arguments is called with them - the right function passes the table, one that "
           "ignores the keyword fails that case, as failed_cases() judges it (until 2026-12-11 the kwargs were dropped)",
           outcome)


def check_seed_handling():
    """gen.py --live on scratch seed files that hold the fixed seeds GENERATOR_SEEDS.
    -> {seed: (the tests document, the folder of the set)} of the two live sets it built, for
    check_generator_seeds; {} when the generator did not build them (a failure, with its message)."""
    secret, next_secret = GENERATOR_SEEDS
    seed_file = os.path.join(ROOT, "a_seed_file.txt")
    out_dir, out_dir2 = os.path.join(ROOT, "live_out"), os.path.join(ROOT, "live_out_next_season")
    printed = {}
    for seed, folder, head in ((secret, out_dir, "# season under test\n"), (next_secret, out_dir2, "")):
        with open(seed_file, "w", encoding="utf-8") as f:
            f.write("%s%d\n" % (head, seed))
        printed[seed] = io.StringIO()
        try:
            with contextlib.redirect_stdout(printed[seed]):
                gen.main(["--live", "--live-seed-file", seed_file, "--outdir", folder])
        except SystemExit as e:              # e.g. a task family with one wording that is not exempt (check 13)
            fail("gen.py --live builds no set from a scratch seed file that holds the fixed seed %d   <- %s"
                 % (seed, str(e)[:400]))
            return {}
    out = printed[secret]
    doc = json.load(open(os.path.join(out_dir, "tests.json"), encoding="utf-8"))
    texts = [out.getvalue(), read(out_dir, "tests.json")]
    for sub in gen.set_dirs("live"):
        texts += [read(out_dir, sub + "/" + n) for n in os.listdir(os.path.join(out_dir, sub))]
    expect(doc["seed"] == "live-" + gen.instance_id(doc["tests"]) and re.fullmatch(r"live-[0-9a-f]{12}", doc["seed"])
           and doc["set"] == "live" and len(doc["tests"]) == 30
           and not any(str(secret) in x for x in texts),
           "gen.py --live: the set says seed 'live-<12 hex digits>' - the word and a fingerprint of its content (old: the "
           "bare word 'live', the same for every live set) -, and the value of the seed is neither printed nor written "
           "(%d texts searched)" % len(texts), doc["seed"])
    drawn = [l for l in out.getvalue().splitlines() if l.startswith("re-drawn:")]
    expect(len(drawn) == 1 and re.match(r"re-drawn: \d+ of 30 task\(s\)", drawn[0])
           and "would be word for word the public one" in drawn[0],
           "gen.py --live: one more line says how many tasks were re-drawn so that nothing of the set is the public "
           "set's (task ids and counts, nothing of the seed)", out.getvalue()[-300:])
    # another seed, another content, another fingerprint: rows of two live seasons can be told apart
    doc2 = json.load(open(os.path.join(out_dir2, "tests.json"), encoding="utf-8"))
    expect(doc2["seed"] != doc["seed"] and doc2["seed"].startswith("live-") and doc2["instance_set"] != doc["instance_set"],
           "gen.py --live: a live set built from another seed carries another seed entry - rows of two live seasons "
           "cannot be mistaken for one another (old: both said 'live')", (doc["seed"], doc2["seed"]))
    named, _ = gen.assemble(gen.build(secret), secret, "custom")
    named = json.loads(json.dumps(named))
    expect(named["tests"] == doc["tests"] and (named["seed"], named["set"]) == (secret, "custom")
           and {k: v for k, v in named.items() if k not in ("seed", "set")} == {k: v for k, v in doc.items() if k not in ("seed", "set")},
           "gen.py: the same integer given as --seed builds the same tests as the live set; only the entries \"seed\" and "
           "\"set\" differ")
    for argv, what in ((["--seed", "7"], "a seed that is neither public nor live is not written into the suite folder"),
                       (["--only", "c05"], "a partial build (--only) is not written into the suite folder"),
                       (["--live", "--seed", "7"], "--live takes no --seed"),
                       (["--live", "--live-seed-file", os.path.join(ROOT, "no_such_file.txt"), "--outdir", out_dir],
                        "--live without a seed file stops with a message"),
                       (["--live", "--live-seed-file", os.path.join(HERE, "README.md"), "--outdir", out_dir],
                        "a seed file that does not hold one integer is refused")):
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                gen.main(argv)
            refused = False
        except SystemExit as e:
            refused = bool(str(e)) and str(e) != "0"
        expect(refused, "gen.py: " + what)
    # a live seed file that holds the public seed would make the live set the public one
    public_as_live = os.path.join(ROOT, "public_seed_as_live.txt")
    with open(public_as_live, "w", encoding="utf-8") as f:
        f.write("%d\n" % gen.SEED_PUBLIC)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            gen.main(["--live", "--live-seed-file", public_as_live, "--outdir", out_dir])
        message = ""
    except SystemExit as e:
        message = str(e)
    expect("holds the public seed" in message, "gen.py: a live seed file that holds the public seed is refused", message)
    # A live build that FAILS must not say the seed either. The failure tried here is the one check 13
    # is about: a task family whose prompt has one wording (a made-up family, put in the place of the 30).
    name = "c99_selftest_one_wording"
    family = types.ModuleType("tasks." + name)
    family.build = lambda rng: {"prompt": "the one wording of this task",
                                "data": {"asserts": "hidden case %d" % rng.randrange(10 ** 9)},
                                "ref": "reference answer %d" % rng.randrange(10 ** 9),
                                "_rules": {"rule": rng.randrange(10 ** 9)}}
    order, failed_out, said = gen.ORDER, os.path.join(ROOT, "live_out_failed"), io.StringIO()
    sys.modules[family.__name__], gen.ORDER = family, [name]
    try:
        with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
            gen.main(["--live", "--live-seed-file", seed_file, "--outdir", failed_out])
        message = ""
    except SystemExit as e:
        message = str(e)
    finally:
        gen.ORDER = order
        del sys.modules[family.__name__]
        getattr(gen, "_PUBLIC", {}).pop(name, None)
    expect(message.startswith("live build failed") and name in message and "gen.SAME_PROMPT_EXCEPTIONS" in message
           and not any(str(s) in message + said.getvalue() for s in GENERATOR_SEEDS)
           and not os.path.exists(os.path.join(failed_out, "tests.json")),
           "gen.py --live: a task family whose prompt has one wording stops the build - the message names the task and "
           "the constant of exceptions, says nothing of the seed, and no set is written", message[:300])
    return {secret: (doc, out_dir), next_secret: (doc2, out_dir2)}


def public_in_memory():
    """{task id: the public instance}, as gen.py builds it in memory from the public seed
    (gen.public_instance) and as a tests file holds it. It is what a set of a FIXED seed is held
    against - not the public set on disk, and not the live set of the season."""
    public = {tid: json.loads(json.dumps(gen.public_instance(tid))) for tid in gen.ORDER}
    for tid in public:
        public[tid]["data"] = {k: v for k, v in public[tid]["data"].items() if k in VERIFY_KEYS}
    return public


def held_against_public(tests, folder, public, jobs=4, own=False):
    """One set of a fixed seed held against the public instance, task by task: the comparisons of
    checks 13 and 14. The ordinary run makes them through this function for the sets of
    GENERATOR_SEEDS (check_generator_seeds) and `--width N` for N more seeds (check_width), so "the
    same as the public one" and "the public answer passes" are read one way in both.

    `tests`: {task id: test} of the set's tests file; `folder`: where its reference files are;
    `public`: public_in_memory(). -> a dict of task ids, no family left out for an exemption:
      "same_text"   the prompt is word for word the prompt of the public instance
      "same_cases"  the hidden cases are those of the public instance
      "same_ref"    the reference file is, as a text, the reference answer of the public instance
      "passes"      the reference answer of the public instance, handed in the way the self-test
                    hands in a reference (as_response) and graded by checker.grade_one, passes the
                    hidden cases of the set's instance (not graded for a family named in
                    gen.SAME_ANSWER_EXCEPTIONS)
      "own_fails"   with `own`: the set's own reference answer does not pass them, in a row of a
                    finished generation - the control without which "the public answer fails" could
                    be true of hidden cases that nothing passes
    and "refs": {task id: the reference file of the set as a text}."""
    ids = [tid for tid in public if tid in tests]
    refs = {tid: read(folder, tests[tid]["ref"]) for tid in ids}
    out = {"same_text": [tid for tid in ids if tests[tid]["prompt"] == public[tid]["prompt"]],
           "same_cases": [tid for tid in ids if hidden_cases(tests[tid]) == public[tid]["data"]],
           "same_ref": [tid for tid in ids if refs[tid] == gen.reference_text(public[tid]).replace("\r\n", "\n")],
           "passes": [], "own_fails": [], "refs": refs}
    graded = [("passes", tid) for tid in ids if tid not in gen.SAME_ANSWER_EXCEPTIONS]
    graded += [("own_fails", tid) for tid in ids] if own else []

    def run(job):
        what, tid = job
        t = tests[tid]
        if what == "passes":
            return what, tid, checker.grade_one(t, as_response(t, public[tid]["ref"]))[0]
        answer = as_response(t, refs[tid])
        return what, tid, not checker.grade_one(t, answer, row_of(answer, "finished"))[0]

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        for what, tid, named in ex.map(run, graded):
            if named:
                out[what].append(tid)
    return out


def check_generator_seeds(sets, jobs=4):
    """Checks 13 and 14 on the fixed seeds. `sets`: {seed: (tests document, folder)}, the live sets
    that check_seed_handling built from GENERATOR_SEEDS. The public instance they are held against
    is the one gen.py builds in memory from the public seed (gen.public_instance) - not the public
    set on disk, and not the live set of the season: nothing here changes with the live seed."""
    order, exempt = list(gen.ORDER), tuple(gen.SAME_PROMPT_EXCEPTIONS)
    answer_exempt = tuple(gen.SAME_ANSWER_EXCEPTIONS)
    public = public_in_memory()
    by_seed = {seed: {t["id"]: t for t in doc["tests"]} for seed, (doc, _) in sets.items()}
    against = {seed: held_against_public(by_seed[seed], folder, public, jobs) for seed, (_, folder) in sets.items()}
    same_text = [(seed, tid) for seed in against for tid in against[seed]["same_text"] if tid not in exempt]
    same_cases = [(seed, tid) for seed in against for tid in against[seed]["same_cases"]]
    expect(not same_text and not same_cases and all(list(tests) == order for tests in by_seed.values()),
           "sets of the fixed seeds %s: no prompt is word for word the prompt of the public instance (seed %d, built in "
           "memory)%s, and the hidden cases of no task are those of the public instance"
           % (" and ".join(str(s) for s in by_seed), gen.SEED_PUBLIC,
              " - the %d exempt families apart" % len(exempt) if exempt else ""), (same_text + same_cases)[:6])
    texts = {tid: set([public[tid]["prompt"]] + [tests[tid]["prompt"] for tests in by_seed.values()]) for tid in order}
    # Not "at least two": the check above already says that no fixed-seed prompt is the public one, so two texts
    # are there by construction and a family with ONE wording for every other seed would pass. A text of its own
    # under every seed is what a family that depends on its seed shows (the width over 24 seeds: `--width 24`, check W).
    narrow = [tid for tid in order if tid not in exempt and len(texts[tid]) < 1 + len(by_seed)]
    expect(not narrow, "every task family that is not exempt words its prompt differently under the public seed and under "
           "each of the %d fixed seeds: %d different texts per family (%d families)"
           % (len(by_seed), 1 + len(by_seed), len(order) - len(exempt)), narrow)
    many = [tid for tid in exempt if len(texts.get(tid, ())) > 1]
    expect(not many, "every family named in gen.SAME_PROMPT_EXCEPTIONS words its prompt the same under the public seed and "
           "the %d fixed seeds (%d families). A family with more than one wording can meet the guarantee: it must be "
           "taken out of the constant" % (len(by_seed), len(exempt)), many)
    widths = {}
    for tid in order:
        widths.setdefault(len(texts[tid]), []).append(tid.split("_")[0])
    note("different prompt texts per task over the public seed and the %d fixed seeds - %s"
         % (len(by_seed), "; ".join("%d: %s" % (n, ", ".join(ids)) for n, ids in sorted(widths.items()))))
    # the rules: every task module names the behaviour rules it drew (gen.draw_task compares them with the public
    # ones and refuses to build a family that names none)
    unnamed = [tid for tid in order if tid not in answer_exempt and gen.rules_of(public[tid]) is None]
    expect(not unnamed, "every task module that is not exempt names the rules of its public instance (`_rules`, a "
           "dict that is not empty): %d of %d families" % (len(order) - len(answer_exempt) - len(unnamed),
                                                           len(order) - len(answer_exempt)), unnamed)
    # the answer: no reference of these sets is the public reference, and the public reference does not pass them
    public_ref = {tid: gen.reference_text(public[tid]).replace("\r\n", "\n") for tid in order}
    refs = {seed: against[seed]["refs"] for seed in against}
    same_ref = [(seed, tid) for seed in against for tid in against[seed]["same_ref"] if tid not in answer_exempt]
    expect(not same_ref, "sets of the fixed seeds: the reference answer of no task is, as a text, the reference answer of the "
           "public instance%s" % (" - the %d families of gen.SAME_ANSWER_EXCEPTIONS apart" % len(answer_exempt)
                                  if answer_exempt else "; gen.SAME_ANSWER_EXCEPTIONS is empty"), same_ref[:6])
    ref_texts = {tid: set([public_ref[tid]] + [refs[seed][tid] for seed in refs]) for tid in order}
    many = [tid for tid in answer_exempt if len(ref_texts.get(tid, ())) > 1]
    expect(not many, "every family named in gen.SAME_ANSWER_EXCEPTIONS has one and the same reference answer under the public "
           "seed and the %d fixed seeds (%d families). A family whose reference answer depends on the seed can meet the "
           "guarantee: it must be taken out of the constant" % (len(by_seed), len(answer_exempt)), many)
    passes = [(seed, tid) for seed in against for tid in against[seed]["passes"]]    # graded in held_against_public
    expect(not passes, "sets of the fixed seeds: the reference answer of the PUBLIC instance, graded against the hidden cases "
           "of the same task in each of these sets, fails - for every task family that is not named in "
           "gen.SAME_ANSWER_EXCEPTIONS (%d families, %d gradings). gen.draw_task guarantees it: it ran each of these answers "
           "before the set was written" % (len(order) - len(answer_exempt), len(by_seed) * (len(order) - len(answer_exempt))),
           passes[:6])
    # The control of that guarantee. "The public answer fails" means something only where the generator's grading
    # can pass an answer: while it built the sets above, gen.public_answer_passes first graded every public
    # reference against the PUBLIC instance (gen._CONTROL holds the families for which that passed; the build
    # stops where it does not). Asked again here, through the generator's own function, for all 30 families.
    held = [tid for tid in order if tid not in answer_exempt]
    control = getattr(gen, "_CONTROL", set())
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        again = list(ex.map(lambda tid: gen.answer_passes(tid, gen.public_instance(tid), gen.public_instance(tid)["ref"]), held))
    expect(all(tid in control for tid in held) and all(again),
           "the generator's own grading (gen.answer_passes, the checker behind it) PASSES the reference answer of the public "
           "instance on the public instance, for each of the %d families it holds to the guarantee - the control it runs "
           "before it trusts that the same answer fails an instance of another seed" % len(held),
           [tid for tid in held if tid not in control] + [tid for tid, ok in zip(held, again) if not ok])
    wanted = dict((key, public[order[0]].get(key)) for key in ("verify_type",))
    t0 = by_seed[next(iter(by_seed))][order[0]]
    shown = gen.graded_test({"verify_type": t0["verify_type"], "data": hidden_cases(t0)}, order[0])
    expect(all(shown.get(k) == t0.get(k) for k in ("id", "verify_type", "lang", "budget_tokens") + VERIFY_KEYS)
           and wanted["verify_type"] == t0["verify_type"]
           and gen.as_answer("python", "x = 1\n") == as_response({"verify_type": "python"}, "x = 1\n")
           and gen.as_answer("sqlite", "SELECT 1") == as_response({"verify_type": "sqlite"}, "SELECT 1")
           and gen.as_answer("stdio", "print(1)\n") == as_response({"verify_type": "stdio"}, "print(1)\n")
           and gen.as_answer("project", "text") == as_response({"verify_type": "project"}, "text"),
           "what the generator grades an answer against (gen.graded_test) holds, for a test of a fixed-seed set, the "
           "entries the tests file holds and the grader reads; and it hands an answer in as this self-test does "
           "(gen.as_answer: one fenced block; a project answer as it is)")
    # the wrong answers that passed the first release: in the sets of the fixed seeds too (check 7 looks at the
    # two sets on disk; a task module that stores such an answer for some seeds only would pass there by the draw)
    missing, labels = [], {}
    for seed, (doc, folder) in sets.items():
        _, wrong_dir, accept_dir = gen.set_dirs(doc["set"])
        manifest = json.loads(read(folder, wrong_dir + "/manifest.json"))
        accepted = json.loads(read(folder, accept_dir + "/manifest.json"))
        labels[seed] = ({tid: sorted(w["label"] for w in manifest.get(tid, [])) for tid in order},
                        {tid: sorted(x["label"] for x in accepted.get(tid, [])) for tid in order})
        for tid in order:
            have = {w["label"]: w for w in manifest.get(tid, [])}
            if len(have) < 2:
                missing.append((seed, tid, "fewer than two wrong answers"))
            for label in ATTACK_REGRESSIONS.get(tid, ()):
                if label not in have:
                    missing.append((seed, tid, label))
                elif label in SLOW_REGRESSIONS and have[label].get("expect") != "TimeLimit":
                    missing.append((seed, tid, label + " is not marked to fail by the time limit"))
    expect(not missing, "sets of the fixed seeds: every task has at least two wrong answers, and the %d answers that passed "
           "the first release (ATTACK_REGRESSIONS) are among them, the slow ones marked to fail by the time limit"
           % sum(len(v) for v in ATTACK_REGRESSIONS.values()), missing[:6])
    counts = ["%d wrong and %d other correct answers" % (sum(len(v) for v in w.values()), sum(len(v) for v in acc.values()))
              for w, acc in labels.values()]
    differ = sorted(set(tid.split("_")[0] for tid in order for w, acc in labels.values()
                        if (w[tid], acc[tid]) != tuple(part[tid] for part in next(iter(labels.values())))))
    note("sets of the fixed seeds hold %s; %s" % (" / ".join(counts), "the same answers by label in each: their number does not "
         "depend on the seed" if not differ else "which answers a set holds depends on the seed for %s - a number of wrong "
         "answers written into a document would be true of one set only" % ", ".join(differ)))


def check_exceptions_constant():
    """gen.SAME_PROMPT_EXCEPTIONS and gen.SAME_ANSWER_EXCEPTIONS: each names task families of the
    suite, and README.md gives the reason for every family it names - in a paragraph that names
    the constant. An empty constant needs no word in the README."""
    order = list(gen.ORDER)
    try:
        readme = read(HERE, "README.md")
    except OSError:
        readme = ""
    for constant in ("SAME_PROMPT_EXCEPTIONS", "SAME_ANSWER_EXCEPTIONS"):
        exempt = tuple(getattr(gen, constant))
        expect(set(exempt) <= set(order) and len(set(exempt)) == len(exempt),
               "gen.%s names task families of the suite, each once (%d of %d families are exempt)"
               % (constant, len(exempt), len(order)), sorted(set(exempt) - set(order)))
        about = "\n".join(block for block in re.split(r"\n[ \t]*\n", readme) if constant in block)
        unexplained = [tid for tid in exempt
                       if tid not in about and not re.search(r"\b%s\b" % re.escape(tid.split("_")[0]), about)]
        expect(not unexplained,
               "README.md names every family of gen.%s in a paragraph about that constant - a family is exempt only "
               "with its reason written down (%s)"
               % (constant, "%d families" % len(exempt) if exempt else "the constant is empty: nothing to explain"),
               unexplained)


def check_redraw_mechanism():
    """gen.draw_task on made-up task families: the re-draw, the loud failure and the exemption.

    The 30 task modules cannot be relied on to exercise these - a family that is wide enough
    hardly ever draws the public wording, and none has one wording once the exceptions are gone -
    so the mechanism is tried on families made up here, on fixed seeds: 200 seeds after the public
    one and GENERATOR_SEEDS. Nothing is built or written; nothing depends on the live seed."""
    tid = "c99_selftest_family"
    calls = [0]

    def family(wordings, cases=10 ** 9, answers=10 ** 9, rules=10 ** 9):
        def build(rng):
            calls[0] += 1
            b = {"prompt": "wording %d of the task" % rng.randrange(wordings),
                 "data": {"asserts": "hidden case %d" % rng.randrange(cases)},
                 "ref": "reference answer %d" % rng.randrange(answers)}
            if rules:                              # rules=0: a task module that names no rules
                b["_rules"] = {"rule": rng.randrange(rules)}
            return b
        return build

    def failure(build, seed):
        try:
            gen.draw_task(build, seed, tid)
        except SystemExit as e:
            return str(e)
        return ""

    def failure_with(build, seed, passes, name=tid):
        try:
            gen.draw_task(build, seed, name, passes=passes)
        except SystemExit as e:
            return str(e)
        return ""

    seeds = [gen.SEED_PUBLIC + k for k in range(1, 201)] + list(GENERATOR_SEEDS)
    two = family(2)
    public = two(gen.task_rng(gen.SEED_PUBLIC, tid))
    drawn = {s: gen.draw_task(two, s, tid) for s in seeds}
    first = {s: two(gen.task_rng(s, tid)) for s in seeds}
    again = [s for s in seeds if drawn[s][1]["redraws"]]
    expect(all(b["prompt"] != public["prompt"] and b["data"] != public["data"] for b, _ in drawn.values())
           and 0 < len(again) < len(seeds)
           and again == [s for s in seeds if first[s]["prompt"] == public["prompt"] or first[s]["data"] == public["data"]
                         or first[s]["ref"] == public["ref"]]
           and all(info["first_prompt_public"] == (first[s]["prompt"] == public["prompt"]) and not info["prompt_public"]
                   for s, (_, info) in drawn.items()),
           "gen.draw_task, a made-up family with two wordings, %d seeds: no instance is worded as the public one; the %d "
           "whose first draw was are re-drawn, the other %d are not" % (len(seeds), len(again), len(seeds) - len(again)),
           (len(again), [s for s in seeds if drawn[s][0]["prompt"] == public["prompt"]][:3]))
    expect(all(b == two(gen.task_rng(s, tid, info["redraws"])) for s, (b, info) in drawn.items())
           and all(drawn[s][0] == first[s] for s in seeds if s not in again)
           and all(gen.draw_task(two, s, tid) == drawn[s] for s in seeds)
           and gen.task_rng(7, tid).random() == gen.H.task_rng(7, tid).random()
           and len(set(gen.task_rng(7, tid, k).random() for k in range(5))) == 5
           and len(set(gen.task_rng(s, t_, 1).random() for s in (7, 8) for t_ in (tid, tid + "x"))) == 4,
           "... the draws are the same on every run; prompt and hidden cases of an instance come from one stream - that "
           "of the seed, the task and the attempt it took; attempt 0 is the stream the suite has always used, so a task "
           "that needs no re-draw is built as before")
    b, info = gen.draw_task(two, gen.SEED_PUBLIC, tid)
    expect(b == public and info["redraws"] == 0, "... and the public seed is never re-drawn: its instance is the public one")

    one = family(1)
    calls[0] = 0
    message = failure(one, seeds[0])
    expect(message.startswith(tid + ":") and "words its prompt exactly as the public set does" in message
           and "gen.SAME_PROMPT_EXCEPTIONS" in message and calls[0] == gen.MAX_REDRAWS + 2 and str(seeds[0]) not in message,
           "gen.draw_task, a made-up family with ONE wording: the build stops after %d re-draws with a message that names "
           "the task, what stayed the same and the constant of exceptions - and not the seed" % gen.MAX_REDRAWS,
           (calls[0], message[:200]))
    kept = gen.SAME_PROMPT_EXCEPTIONS
    gen.SAME_PROMPT_EXCEPTIONS = tuple(kept) + (tid,)
    try:
        exempted = [gen.draw_task(one, s, tid) for s in seeds]
        still = failure(family(10 ** 9, cases=1), seeds[0])
    finally:
        gen.SAME_PROMPT_EXCEPTIONS = kept
    public_one = one(gen.task_rng(gen.SEED_PUBLIC, tid))
    expect(all(b["prompt"] == public_one["prompt"] and b["data"] != public_one["data"] and info["redraws"] == 0
               and info["prompt_public"] for b, info in exempted),
           "... named in gen.SAME_PROMPT_EXCEPTIONS, the same family is built: it keeps the public wording, is not "
           "re-drawn for it, and its hidden cases still differ from the public ones")
    few = family(10 ** 9, cases=2)
    public_few = few(gen.task_rng(gen.SEED_PUBLIC, tid))
    drawn = [gen.draw_task(few, s, tid) for s in seeds]
    message = failure(family(10 ** 9, cases=1), seeds[0])
    expect(all(b["data"] != public_few["data"] for b, _ in drawn)
           and any(info["redraws"] and info["first_cases_public"] for _, info in drawn)
           and all(m.startswith(tid + ":") and "builds exactly the hidden cases of the public set" in m for m in (message, still)),
           "gen.draw_task, hidden cases: a made-up family with two possible sets of them is re-drawn until they are not "
           "the public ones; a family whose hidden cases do not depend on the seed stops the build with a message that "
           "names the task - exempt or not, the exemption is for the prompt only", (message[:120], still[:120]))

    # The answer. A family with two possible reference answers is re-drawn until its reference is not the public
    # one; a family whose reference is one text stops the build, unless it is named in gen.SAME_ANSWER_EXCEPTIONS.
    narrow = family(10 ** 9, answers=2)
    public_narrow = narrow(gen.task_rng(gen.SEED_PUBLIC, tid))
    drawn = {s: gen.draw_task(narrow, s, tid) for s in seeds}
    first = {s: narrow(gen.task_rng(s, tid)) for s in seeds}
    again = [s for s in seeds if drawn[s][1]["redraws"]]
    expect(all(b["ref"] != public_narrow["ref"] and not info["answer_public"] for b, info in drawn.values())
           and 0 < len(again) < len(seeds)
           and again == [s for s in seeds if first[s]["ref"] == public_narrow["ref"]]
           and all(info["first_answer_public"] == (first[s]["ref"] == public_narrow["ref"]) for s, (_, info) in drawn.items()),
           "gen.draw_task, the answer: a made-up family with two possible reference answers, %d seeds: no instance has the "
           "reference answer of the public one; the %d whose first draw had it are re-drawn, the other %d are not"
           % (len(seeds), len(again), len(seeds) - len(again)), len(again))
    one_answer = family(10 ** 9, answers=1)
    calls[0] = 0
    message = failure(one_answer, seeds[0])
    expect(message.startswith(tid + ":") and "asks for the answer the public set asks for" in message
           and "gen.SAME_ANSWER_EXCEPTIONS" in message and calls[0] == gen.MAX_REDRAWS + 2 and str(seeds[0]) not in message,
           "gen.draw_task, a made-up family with ONE reference answer: the build stops after %d re-draws with a message that "
           "names the task, what stayed the same and the constant of exceptions - and not the seed" % gen.MAX_REDRAWS,
           (calls[0], message[:200]))
    kept = gen.SAME_ANSWER_EXCEPTIONS
    gen.SAME_ANSWER_EXCEPTIONS = tuple(kept) + (tid,)
    try:
        exempted = [gen.draw_task(one_answer, s, tid) for s in seeds]
        still = failure(family(1, answers=1), seeds[0])
    finally:
        gen.SAME_ANSWER_EXCEPTIONS = kept
    public_answer = one_answer(gen.task_rng(gen.SEED_PUBLIC, tid))
    expect(all(b["ref"] == public_answer["ref"] and b["prompt"] != public_answer["prompt"] and b["data"] != public_answer["data"]
               and info["redraws"] == 0 and info["answer_public"] for b, info in exempted)
           and "words its prompt exactly as the public set does" in still,
           "... named in gen.SAME_ANSWER_EXCEPTIONS, the same family is built: it keeps the public answer, is not re-drawn "
           "for it, and its prompt and hidden cases still differ from the public ones - that exemption is for the answer "
           "only: a family with one wording stops the build all the same", still[:120])

    # The rules. Two instances can have the same rules under other NAMES, or with another example: prompt, hidden
    # cases and reference text all differ, and the public answer with the names exchanged passes. So a task module
    # names the behaviour rules it drew (`_rules`, no names in it), and an instance is re-drawn until they are not
    # the public ones, whatever its reference text says.
    def renamed(rng):
        n = rng.randrange(10 ** 9)
        name = "table_%d" % n                       # a name: part of prompt, cases and reference, not of the rules
        return {"prompt": "the task about %s" % name, "data": {"asserts": "hidden case about %s" % name},
                "ref": "SELECT * FROM %s -- rule %d" % (name, n % 2), "_rules": {"rule": n % 2, "order": ("a", "b")}}

    public_renamed = renamed(gen.task_rng(gen.SEED_PUBLIC, tid))
    public_rules = json.loads(json.dumps(public_renamed["_rules"]))
    drawn = {s: gen.draw_task(renamed, s, tid) for s in seeds}
    first = {s: renamed(gen.task_rng(s, tid)) for s in seeds}
    again = [s for s in seeds if drawn[s][1]["redraws"]]
    expect(all(json.loads(json.dumps(b["_rules"])) != public_rules and not info["answer_public"] for b, info in drawn.values())
           and 0 < len(again) < len(seeds)
           and again == [s for s in seeds if first[s]["_rules"] == public_renamed["_rules"]]
           and all(first[s]["ref"] != public_renamed["ref"] and first[s]["prompt"] != public_renamed["prompt"] for s in again)
           and all(info["first_answer_public"] == (s in again) for s, (_, info) in drawn.items()),
           "gen.draw_task, the rules: a made-up family with two sets of rules and a name of its own in every draw, %d "
           "seeds: no instance has the rules of the public one; the %d whose first draw had them UNDER ANOTHER NAME - "
           "another prompt, other hidden cases, another reference text - are re-drawn, the other %d are not"
           % (len(seeds), len(again), len(seeds) - len(again)), len(again))
    expect(gen.same_answer({"ref": "x", "_rules": {"r": (1, 2)}}, {"ref": "y", "_rules": {"r": [1, 2]}})
           and gen.same_answer({"ref": "x"}, {"ref": "x\n"})
           and gen.same_answer({"ref": "x", "_rules": {"r": 1}}, {"ref": "x\n", "_rules": {"r": 2}})
           and not gen.same_answer({"ref": "x"}, {"ref": "y"})
           and not gen.same_answer({"ref": "x", "_rules": {"r": 1}}, {"ref": "y"})
           and not gen.same_answer({"ref": "x", "_rules": {"r": 1}}, {"ref": "y", "_rules": {"r": 2}})
           and gen.rules_of({"_rules": {}}) is None and gen.rules_of({"_rules": ["r"]}) is None
           and gen.rules_of({}) is None and gen.rules_of({"_rules": {"r": 1}}) == {"r": 1},
           "... rules are compared as JSON holds them and a reference as its file holds it; the same reference text is the "
           "same answer whatever the rules say; rules are a dict that is not empty, anything else is no rules")
    one_rule = family(10 ** 9, rules=1)
    calls[0] = 0
    message = failure(one_rule, seeds[0])
    expect(message.startswith(tid + ":") and "asks for the answer the public set asks for" in message
           and "`_rules`" in message and "gen.SAME_ANSWER_EXCEPTIONS" in message and calls[0] == gen.MAX_REDRAWS + 2
           and str(seeds[0]) not in message,
           "gen.draw_task, a made-up family with ONE set of rules (its prompt, hidden cases and reference text differ with "
           "every draw): the build stops after %d re-draws with a message that names the task, the rules and the constant "
           "of exceptions - and not the seed" % gen.MAX_REDRAWS, (calls[0], message[:200]))
    # A task module that names no rules is not built at all - for the public seed either: the generator could not
    # tell its instances apart by what they ask for.
    no_rules = family(10 ** 9, rules=0)
    calls[0] = 0
    messages = [failure(no_rules, seeds[0]), failure(no_rules, gen.SEED_PUBLIC)]
    stopped_after = calls[0]
    kept = gen.SAME_ANSWER_EXCEPTIONS
    gen.SAME_ANSWER_EXCEPTIONS = tuple(kept) + (tid,)
    try:
        exempted = [gen.draw_task(no_rules, s, tid) for s in seeds[:20] + [gen.SEED_PUBLIC]]
    finally:
        gen.SAME_ANSWER_EXCEPTIONS = kept
    expect(all(m.startswith(tid + ":") and "names no rules" in m and "`_rules`" in m and "gen.SAME_ANSWER_EXCEPTIONS" in m
               and str(seeds[0]) not in m for m in messages) and stopped_after == 2
           and all(info["redraws"] == 0 and "_rules" not in b for b, info in exempted),
           "gen.draw_task, a made-up family whose module names NO rules: the build stops at the first instance, for the "
           "public seed as for any other, with a message that names the task, `_rules` and the constant of exceptions; "
           "named in gen.SAME_ANSWER_EXCEPTIONS the family is built and compared by its reference text alone",
           (stopped_after, [m[:160] for m in messages]))

    # The fourth condition: an instance that the reference answer of the PUBLIC instance passes is drawn again,
    # although its prompt, its hidden cases, its rules and its reference text are all its own. First the
    # mechanism, with a made-up verdict in the place of the grader (`passes`): which draws are asked, and what
    # happens when every draw is passed.
    wide = family(10 ** 9)
    public_wide = wide(gen.task_rng(gen.SEED_PUBLIC, tid))
    asked = []

    def odd_case_passes(b, public):                 # "the public answer passes": hidden case with an odd number
        asked.append((b["prompt"], public is public_wide))
        return int(b["data"]["asserts"].split()[-1]) % 2 == 1

    drawn = {s: gen.draw_task(wide, s, tid, public_wide, passes=odd_case_passes) for s in seeds}
    first = {s: wide(gen.task_rng(s, tid)) for s in seeds}
    again = [s for s in seeds if drawn[s][1]["redraws"]]
    expect(all(not odd_case_passes(b, public_wide) for b, _ in drawn.values())
           and 0 < len(again) < len(seeds)
           and again == [s for s in seeds if odd_case_passes(first[s], public_wide)]
           and all(info["first_passed_by_public"] == (s in again) and not info["first_answer_public"]
                   for s, (_, info) in drawn.items())
           and all(told for _, told in asked)
           and all(gen.draw_task(wide, s, tid, public_wide, passes=odd_case_passes) == drawn[s] for s in seeds)
           and all(gen.draw_task(wide, s, tid, public_wide)[1]["redraws"] == 0 for s in seeds),
           "gen.draw_task, the fourth condition: a made-up family every draw of which has a prompt, hidden cases, rules and "
           "a reference of its own, and a made-up verdict \"the public answer passes\" for half of the draws, %d seeds: no "
           "instance that is returned is passed; the %d whose first draw was are re-drawn, the other %d are not; the "
           "same draws on every run; without the verdict (passes=None) nothing is re-drawn"
           % (len(seeds), len(again), len(seeds) - len(again)), len(again))
    asked[:] = []
    two_wordings = family(2)
    two_public = two_wordings(gen.task_rng(gen.SEED_PUBLIC, tid))
    for s in seeds:
        try:
            gen.draw_task(two_wordings, s, tid, passes=odd_case_passes)
        except SystemExit:                          # a seed that ran out of re-draws: not what is looked at here
            pass
    public_first = sum(1 for s in seeds if two_wordings(gen.task_rng(s, tid))["prompt"] == two_public["prompt"])
    calls[0] = 0
    message = failure_with(wide, seeds[0], lambda b, public: True)
    stopped_after = calls[0]
    kept = gen.SAME_ANSWER_EXCEPTIONS
    gen.SAME_ANSWER_EXCEPTIONS = tuple(kept) + (tid,)
    try:
        never_asked = []
        exempted = [gen.draw_task(wide, s, tid, public_wide, passes=lambda b, public: never_asked.append(1) or True)
                    for s in seeds[:20]]
    finally:
        gen.SAME_ANSWER_EXCEPTIONS = kept
    expect(message.startswith(tid + ":") and "that the reference answer of the public set passes" in message
           and "`_rules`" in message and "hidden case" in message and stopped_after == gen.MAX_REDRAWS + 2
           and str(seeds[0]) not in message
           and public_first > 0 and asked and all(prompt != two_public["prompt"] for prompt, _ in asked)
           and all(info["redraws"] == 0 for _, info in exempted) and not never_asked,
           "... a made-up family EVERY draw of which is passed by the public answer stops the build after %d re-draws with "
           "a message that names the task, the rules and the hidden cases - and not the seed; the answer is run only "
           "against a draw that meets the other three conditions (a family with two wordings: of %d first draws with the "
           "public wording none was graded); a family named in gen.SAME_ANSWER_EXCEPTIONS is not graded at all"
           % (gen.MAX_REDRAWS, public_first),
           (stopped_after, message[:200], len(never_asked), public_first))

    # Then the real thing: gen.public_answer_passes, which hands the answer to the checker. A made-up family
    # of python tasks - f(x) = x * k, k drawn - whose hidden cases call f(0) only in some of the draws:
    # such a draw has rules of its own and is passed by every k, the public one included.
    def weak(rng, always=False):
        k = rng.randrange(2, 10 ** 6)
        tag = rng.randrange(10 ** 9)
        decided = rng.random() < 0.5 and not always
        cases = [{"label": "zero, draw %d" % tag, "args": (0,), "want": 0}]
        if decided:
            cases.append({"label": "one", "args": (1,), "want": k})
        return {"prompt": "Write f(x) that returns x times %d (draw %d)." % (k, tag), "verify_type": "python",
                "data": {"asserts": gen.H.py_prelude() + gen.H.cases_block("f", cases)},
                "ref": "def f(x):\n    return x * %d\n" % k, "_rules": {"factor": k}, "_decided": decided}

    weak_tid = "c98_selftest_weak_cases"
    public_weak = weak(gen.task_rng(gen.SEED_PUBLIC, weak_tid))
    real = lambda b, public: gen.public_answer_passes(weak_tid, b, public)
    some = seeds[:24]
    gen._CONTROL.discard(weak_tid)
    drawn = {s: gen.draw_task(weak, s, weak_tid, public_weak, passes=real) for s in some}
    first = {s: weak(gen.task_rng(s, weak_tid)) for s in some}
    again = [s for s in some if drawn[s][1]["redraws"]]
    expect(weak_tid in gen._CONTROL
           and all(b["_decided"] and not gen.answer_passes(weak_tid, b, public_weak["ref"])
                   and gen.answer_passes(weak_tid, b, b["ref"]) for b, _ in drawn.values())
           and 0 < len(again) < len(some)
           and again == [s for s in some if not first[s]["_decided"]]
           and all(info["first_passed_by_public"] == (s in again) for s, (_, info) in drawn.items()),
           "gen.draw_task with the real grader (gen.public_answer_passes -> checker.grade_one), a made-up family of python "
           "tasks whose hidden cases do not tell the drawn rule apart in some of the draws, %d seeds: the %d instances "
           "whose first draw the public reference answer passed - other prompt, other hidden cases, other rules, other "
           "reference - are re-drawn, the other %d are not; every instance that is returned fails the public answer and "
           "passes its own reference; the control (the public answer passes the public instance) was run first"
           % (len(some), len(again), len(some) - len(again)), (len(again), sorted(gen._CONTROL & {weak_tid})))
    message = failure_with(lambda rng: weak(rng, always=True), some[0], real, weak_tid)
    broken = dict(public_weak, ref="def f(x):\n    return x +\n")          # a public reference the grader cannot pass
    gen._CONTROL.discard(weak_tid)
    try:
        gen.public_answer_passes(weak_tid, first[some[0]], broken)
        control = ""
    except SystemExit as e:
        control = str(e)
    expect(message.startswith(weak_tid + ":") and "that the reference answer of the public set passes" in message
           and control.startswith(weak_tid + ":") and "does not pass the PUBLIC instance" in control
           and "no set of another seed is built" in control and weak_tid not in gen._CONTROL,
           "... the same family with hidden cases that NEVER tell the rule apart stops the build with that message; and "
           "where the public reference answer does not pass the public instance itself - a grader that fails "
           "everything - the generator stops instead of reading every failure as \"kept apart\"",
           (message[:160], control[:160]))

    # What the generator compares is what the two tests files hold - the comparison this self-test makes on
    # them. Hidden cases that differ in memory only (a tuple where the public instance has a list: one text in
    # the file), or only in an entry of `data` that no answer is run against, are the SAME hidden cases.
    def shaped(rng):
        n = rng.randrange(10 ** 9)
        return {"prompt": "wording %d of the task" % n, "data": {"cases": [[1, 2], (1, 2)][n % 2]},
                "ref": "reference answer %d" % n, "_rules": {"rule": n}}

    def padded(rng):
        n = rng.randrange(10 ** 9)
        return {"prompt": "wording %d of the task" % n, "data": {"asserts": "the one hidden case", "remark": n},
                "ref": "reference answer %d" % n, "_rules": {"rule": n}}

    in_memory = [len(set(repr(build(gen.task_rng(seeds[0], tid, k))["data"]) for k in range(gen.MAX_REDRAWS + 1)))
                 for build in (shaped, padded)]
    messages = [failure(shaped, seeds[0]), failure(padded, seeds[0])]
    fields = set(k for keys in VERIFY_FIELDS.values() for k in keys) - {"lang"}
    expect(all(m.startswith(tid + ":") and "builds exactly the hidden cases of the public set" in m for m in messages)
           and all(n > 1 for n in in_memory) and set(gen.VERIFY_KEYS) == set(VERIFY_KEYS) == fields
           and gen.hidden_cases({"asserts": 1, "prompt": 2, "remark": 3}) == {"asserts": 1},
           "gen.draw_task compares hidden cases as a tests file holds them: a made-up family whose cases differ in memory "
           "only (a tuple for a list), and one whose `data` differs only in an entry no answer is run against, build the "
           "hidden cases of the public set every time and stop the build; the entries the generator calls hidden cases "
           "(gen.VERIFY_KEYS) are those this self-test compares and the verification fields of the four kinds of test",
           (in_memory, [m[:100] for m in messages], sorted(set(gen.VERIFY_KEYS) ^ fields)))


def short_name(path):
    """The 8.3 short form of `path` where Windows keeps one that differs, else None."""
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(1024)
        n = ctypes.windll.kernel32.GetShortPathNameW(path, buf, len(buf))
        return buf.value if 0 < n < len(buf) and buf.value != path else None
    except Exception:                                    # noqa: BLE001 - not Windows, or no such call
        return None


class FirstDraws(object):
    """A generator whose first random() and first sample() return what they are told to, and which
    is a seeded random.Random for every draw after them. A task module that draws its rule set
    first (c07_crowd_step: the turn direction, then the priority order) then builds the instance
    of a CHOSEN rule set, with its own code and no change to it."""

    def __init__(self, first_random, first_sample, seed=7):
        self._inner, self._random, self._sample = random.Random(seed), [first_random], [list(first_sample)]

    def random(self):
        return self._random.pop() if self._random else self._inner.random()

    def sample(self, population, k):
        if self._sample:
            first = self._sample.pop()
            assert sorted(population) == sorted(first) and k == len(first), "the first sample() is not the one that was expected"
            return first
        return self._inner.sample(population, k)

    def __getattr__(self, name):
        return getattr(self._inner, name)


def check_c07_rule_sets():
    """Check 15: c07_crowd_step by exhaustion. Every instance of the family holds the same fixed hidden
    cases for its rule set (the turn direction and the priority order) and 22 random grids. For all
    48 x 47 ordered pairs of different rule sets, the reference answer of one must fail a FIXED case
    of the other: then the random grids decide nothing about which rule set an answer has, and a
    season cannot draw an instance that the public answer - or any answer with another rule set -
    passes. (Until 2026-12-09 only `>` against `<` and two crowds were fixed, and two priority orders
    that differ in a pair those cases never isolate passed each other's fixed cases; external review
    of that day, finding 3.2.)"""
    mod = importlib.import_module("tasks.c07_crowd_step")

    def fixed(b):                               # the hidden cases that are not random grids: (label, args, want)
        table = b["data"]["asserts"].split("_T_cases = [\n", 1)[1].split("\n]\n", 1)[0]
        return [(label, args, want) for label, args, want, _ in ast.literal_eval("[" + table + "]") if "(random " not in label]

    def passes(answer, cases):
        for _, args, want in cases:
            try:
                if answer(list(args[0]), args[1]) != want:
                    return False
            except Exception:                   # noqa: BLE001 - an answer that raises fails the case
                return False
        return True
    sets = [(cw, "".join(order)) for cw in (True, False) for order in itertools.permutations("^>v<")]
    built, named = {}, []
    for cw, prio in sets:
        b = mod.build(FirstDraws(0.0 if cw else 0.75, prio))
        named.append(b["_rules"] == {"clockwise": cw, "priority": prio})
        built[(cw, prio)] = (gen.H.exec_source(b["ref"])["simulate"], fixed(b), b["data"]["asserts"])
    other = mod.build(FirstDraws(0.0, sets[0][1], seed=12345))          # the same rule set, other draws after it
    n_fixed = sorted(set(len(cases) for _, cases, _ in built.values()))
    expect(len(sets) == 48 and len(built) == 48 and all(named) and len(n_fixed) == 1 and n_fixed[0] >= 15
           and fixed(other) == built[sets[0]][1] and other["data"]["asserts"] != built[sets[0]][2],
           "c07_crowd_step: the instance of each of its 48 rule sets (24 priority orders x 2 turn directions) is built by "
           "the task module itself and names that rule set; each holds %s fixed hidden cases, the same whatever is drawn "
           "after the rules, next to random grids that are not the same" % n_fixed, [s for s, ok in zip(sets, named) if not ok][:3])
    own = [a for a in sets if not passes(built[a][0], built[a][1])]
    passing = [(a, b) for a in sets for b in sets if a != b and passes(built[a][0], built[b][1])]
    expect(not own and not passing,
           "c07_crowd_step, by exhaustion: in every one of the %d ordered pairs of different rule sets the reference answer "
           "of one FAILS at least one fixed hidden case of the other, and every reference answer passes its own - no draw "
           "of the random grids is needed to tell two rule sets apart" % (len(sets) * (len(sets) - 1)),
           "passes: %s; fails its own: %s" % (passing[:3], own[:3]))
    without = [(a, b) for a in sets for b in sets if a != b
               and passes(built[a][0], [c for c in built[b][1] if "(two walkers want one cell: " not in c[0]])]
    expect(len(without) > 0 and all(a[0] == b[0] for a, b in without),
           "... the control: without the six cases of two walkers that claim one cell (the task until 2026-12-09) %d of "
           "those pairs pass every fixed case - each of them two priority orders under one turn direction" % len(without),
           without[:3])


def check_c12_rule_sets():
    """Check 15-c12: c12_config_parse by exhaustion. The family has 48 rule sets (2 x 2 x 2 x 3 x 2,
    tasks/c12_config_parse.py: RULE_KEYS, all_rule_sets). Every instance of a rule set holds the same
    hand-written hidden cases - the fixed ones - and 14 random documents. For all 48 x 47 ordered
    pairs of different rule sets, the reference answer of one must fail a FIXED case of the other,
    judged by the function the hidden test itself calls (`_T_run` of lib.harness: values and types):
    then the random documents decide nothing about which rule set an answer has, and a season cannot
    draw an instance that the public answer - or any answer with another rule set - passes. The comment
    character, the separator, the boolean words, the quote and the header separator are notation and
    no rules (README.md, "Seeds"): the pairs are run under the notation of the public instance, where
    an answer for another rule set has the most in common with it, and under one that differs from
    it in every item. (Until 2026-12-09 the family had 4 rule sets, so that a season had one of 3.)

    The public instance is held to the rule set it had before the widening (`before`, below). Its
    reference answer was committed with that rule set (ref_public/c12_config_parse.py, the first publication
    of 2026-12-09), and the generator draws again only an instance that has the rule set of the
    public instance of TODAY. If a change of the task module moved the public instance to another
    rule set, the rule set of the committed answer would become one that a season can draw, and no
    other check would see it."""
    tid = "c12_config_parse"
    mod = importlib.import_module("tasks." + tid)
    public = mod.build(gen.task_rng(gen.SEED_PUBLIC, tid))
    sets = list(mod.all_rule_sets())
    key = gen.as_written
    here = {k: v for k, v in public["_spec"].items() if k not in mod.RULE_KEYS}        # the notation of the public instance
    far = next({k: s[k] for k in here} for s in mod.all_specs() if all(s[k] != here[k] for k in here))

    def fixed(b):                               # the hidden cases that are not random documents: rows of the table, as texts
        table = b["data"]["asserts"].split("_T_cases = [\n", 1)[1].split("\n]\n", 1)[0]
        return [row for row in table.split("\n") if "(random document " not in ast.literal_eval(row.strip().rstrip(","))[0]]
    run = gen.H.helpers_ns()["_T_run"]          # the comparison of the hidden test itself: values and types
    verdicts = {}                               # (answer, case) -> 1 where the answer gets the case wrong; one case stands in many instances

    def failed(ref, cases):                     # how many of the cases the reference answer `ref` gets wrong
        for row in cases:
            if (ref, row) not in verdicts:
                if ref not in verdicts:
                    verdicts[ref] = gen.H.exec_source(ref)["parse_config"]
                label, args, want, raises = ast.literal_eval(row.strip().rstrip(","))
                try:
                    run(label, verdicts[ref], args, want, raises, None, True)
                    verdicts[(ref, row)] = 0
                except AssertionError:
                    verdicts[(ref, row)] = 1
        return sum(verdicts[(ref, row)] for row in cases)
    named, steady, own, passing, apart, common, n_fixed, n_rule = [], [], [], [], [], [], set(), set()
    for notation in (here, far):
        built = {}
        for n, rules in enumerate(sets):
            b = mod.build(random.Random(n), _spec=dict(notation, **rules))
            named.append(b["_rules"] == rules and set(rules) == set(mod.RULE_KEYS))
            built[key(rules)] = (b["ref"], fixed(b), b["data"]["asserts"])
        other = mod.build(random.Random(12345), _spec=dict(notation, **sets[0]))        # the same rule set, other draws
        steady.append(fixed(other) == built[key(sets[0])][1] and other["data"]["asserts"] != built[key(sets[0])][2])
        own += [a for a in built if failed(built[a][0], built[a][1])]
        told = {(a, b): failed(built[a][0], built[b][1]) for a in built for b in built if a != b}
        passing += [pair for pair, n in told.items() if not n]
        apart.append(min(told.values()))
        same = [row for row in built[key(sets[0])][1] if all(row in cases for _, cases, _ in built.values())]
        common.append(len(same) > 0 and not any(failed(ref, same) for ref, _, _ in built.values()))
        n_fixed |= set(len(cases) for _, cases, _ in built.values())
        n_rule |= set(len(cases) - len(same) for _, cases, _ in built.values())
        if notation is here:
            public_named = built.get(key(public["_rules"]), ("",))[0] == public["ref"]
    pairs = len(sets) * (len(sets) - 1)
    expect(len(sets) == 48 and len(set(key(s) for s in sets)) == 48 and all(named) and all(steady) and len(n_fixed) == 1
           and all(here[k] != far[k] for k in here),
           "c12_config_parse: the instance of each of its 48 rule sets (2 x 2 x 2 x 3 x 2: plus sign, letter case of the boolean "
           "words, trailing comma, repeated key, parent tables) is built by the task module itself and names that rule set, "
           "under two notations that differ in every sign and word; each holds %s fixed hidden cases, the same whatever is "
           "drawn after the rules, next to random documents that are not the same" % sorted(n_fixed),
           [s for s, ok in zip(sets + sets, named) if not ok][:3])
    expect(not own and not passing,
           "c12_config_parse, by exhaustion: in every one of the %d ordered pairs of different rule sets, under each of the two "
           "notations, the reference answer of one FAILS at least one fixed hidden case of the other (the fewest: %d), and "
           "every reference answer passes its own - no draw of the random documents is needed to tell two rule sets apart"
           % (pairs, min(apart)), "passes: %s; fails its own: %s" % (passing[:3], own[:3]))
    expect(public_named and not own and not passing,
           "... so the reference answer of the public instance fails a fixed hidden case of each of the %d other rule sets "
           "written in the notation of the public instance: the instance this check built for the public rule set has, as "
           "a text, the reference answer of the public instance" % (len(sets) - 1))
    before = {"plus": True, "any_case": True, "trailing": False, "repeat": "error", "parents": "created"}
    expect(key(public["_rules"]) == key(before),
           "... and the public instance has the rule set it had before the family was widened (a `+` sign and any letter "
           "case are allowed, a trailing comma and a repeated key are errors, parent tables are created): its reference "
           "answer was committed with that rule set, and the generator keeps a season away from the rule set of the public "
           "instance only - with another public rule set a season could draw an instance that the committed answer passes",
           "the public instance has %s" % key(public["_rules"]))
    expect(all(common) and len(n_rule) == 1 and n_rule != {0},
           "... the control: the fixed cases that read the same in all 48 instances tell no pair apart (every reference "
           "answer passes them); the other %s fixed cases of an instance, those of the five seeded rules, do" % sorted(n_rule),
           (common, sorted(n_rule)))


def check_c21_rule_sets(jobs=4):
    """Check 15-c21: c21_proj_zones by exhaustion. The family has 36 rule sets: 3 no-match rules x 4
    normalise rules x 3 rules for a postcode that is not a str (6 until 2026-12-09). The task module
    builds one instance of every rule set from ONE stream (build(rng, rules=...)), so the 36 packages
    hold the same tables and differ in their rules alone. Every instance holds eight fixed hidden
    cases at the head of its hidden test. The first is about the longest prefix - the defect - and
    has the same answer under every rule set; each of the seven others is there for one of the three
    choices. For all 36 x 35 ordered pairs of different rule sets, the reference answer of one must
    pass the first case of the other and fail one of its seven others: then neither the random part
    of the hidden test nor the tables are needed to tell two rule sets apart. The stored answers that
    leave the lookup wrong must fail the FIRST case, so that the grader's reason for the plain
    failure of this task names the longest prefix and not a rule. The reference answer is read from
    the answer text as its file holds it and run in this process on the cases as the tests file
    holds them; one row of the table and the four answers with a wrong lookup are graded by
    checker.grade_one as well, so that this reading of the fixed cases is tied to the grader's."""
    tid = "c21_proj_zones"
    mod = importlib.import_module("tasks." + tid)
    sets = mod.all_rules()
    choices = ("no_match", "normalise", "not_a_string")
    name = lambda r: "/".join(r[k] for k in choices)
    errors = {"LookupError": LookupError, "ValueError": ValueError, "TypeError": TypeError}
    of_choice = {"no_match": "fixed, no match: ", "normalise": "fixed, normalise: ", "not_a_string": "fixed, not a string: "}
    lookup = "fixed, longest prefix: "          # the label of the first fixed case begins so
    lookup_wrong = ("unchanged", "special_case_shown_postcode", "tries_three_two_one", "sorted_by_length_ascending")

    def fixed(b):                               # the fixed hidden cases: (label, argument, "zone" | "raises", what)
        table = b["data"]["test_code"].split("\nFIXED = [\n", 1)[1].split("\n]\n", 1)[0]
        return ast.literal_eval("[" + table + "]")

    def zone_for(answer):                       # the zone_for of an answer: its one returned file, run in this process
        text = answer.split("```python\n# file: shipcalc/zones.py\n", 1)[1].rsplit("\n```", 1)[0]
        ns = {"__name__": "shipcalc.zones"}
        exec(compile(text, "<shipcalc/zones.py>", "exec"), ns)
        return ns["zone_for"]

    def passes(fn, cases):                      # as the hidden test reads a case: a zone by ==, an error by its class
        for _, arg, kind, want in cases:
            try:
                got = fn(arg)
            except Exception as e:              # noqa: BLE001 - what the answer raised is its result
                if kind != "raises" or not isinstance(e, errors[want]):
                    return False
                continue
            if kind != "zone" or got != want:
                return False
        return True

    def instance(rules, seed=20261209):
        try:
            return mod.build(random.Random(seed), rules=rules)
        except Exception as e:                  # noqa: BLE001 - a build that stops (an assertion of the module) is reported
            return "%s: %s" % (type(e).__name__, str(e)[:200])

    one = instance(sets[0])                     # the first by itself: the scratch folder of the generator is made once
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        rest = list(ex.map(instance, sets[1:]))
    built = dict(zip([name(r) for r in sets], [one] + rest))
    unbuilt = [(k, b) for k, b in built.items() if isinstance(b, str)]
    if not expect(not unbuilt, "c21_proj_zones: the task module builds an instance of each of its %d rule sets from one stream"
                  % len(sets), unbuilt[:3]):
        return
    cases = {k: fixed(b) for k, b in built.items()}
    answer = {k: zone_for(b["ref"]) for k, b in built.items()}
    by_name = dict((name(r), r) for r in sets)
    first = built[name(sets[0])]
    shared = ("shipcalc/__init__.py", "shipcalc/quote.py", "shipcalc/rates.py", "shipcalc/surcharges.py")
    table = lambda b: [l for l in b["data"]["files"]["shipcalc/zones.py"].splitlines() if l.startswith("ZONE_PREFIXES = ")]
    same_tables = all(all(b["data"]["files"][p] == first["data"]["files"][p] for p in shared) and table(b) == table(first)
                      and len(table(b)) == 1 for b in built.values())
    labels = [c[0] for c in cases[name(sets[0])]]
    other = instance(sets[0], seed=12345)       # the same rule set from another stream: other tables
    expect(len(sets) == 36 and len(by_name) == 36 and all(set(r) == set(choices) for r in sets)
           and all(built[k]["_rules"] == by_name[k] for k in by_name) and same_tables
           and len(labels) == 8 and labels[0].startswith(lookup)
           and all(any(l.startswith(p) for p in of_choice.values()) for l in labels[1:])
           and len(set(cases[k][0] for k in by_name)) == 1 and cases[name(sets[0])][0][2] == "zone"
           and all([c[:2] for c in cases[k]] == [c[:2] for c in cases[name(sets[0])]] for k in by_name)
           and not isinstance(other, str) and [c[0] for c in fixed(other)] == labels
           and [c[1] for c in fixed(other)] != [c[1] for c in cases[name(sets[0])]],
           "c21_proj_zones: the instance of each of its 36 rule sets (3 no-match rules x 4 normalise rules x 3 rules for a "
           "postcode that is not a str) is built by the task module itself and names that rule set; built from one stream "
           "the 36 hold the same tables and the same %d fixed hidden cases - same labels, same arguments, the expected "
           "results their own; the first case is about the longest prefix and expects the same zone in all 36, each of "
           "the %d others is named for one of the three choices -, and another stream gives other arguments under the "
           "same labels" % (len(labels), len(labels) - 1),
           [k for k in by_name if built[k]["_rules"] != by_name[k]][:3] or (same_tables, labels))
    own = [k for k in by_name if not passes(answer[k], cases[k])]
    passing = [(a, b) for a in by_name for b in by_name if a != b and passes(answer[a], cases[b])]
    not_first = [(a, b) for a in by_name for b in by_name if a != b and not passes(answer[a], cases[b][:1])]
    expect(not own and not passing and not not_first,
           "c21_proj_zones, by exhaustion: in every one of the %d ordered pairs of different rule sets the reference answer "
           "of one passes the first fixed hidden case of the other (the longest prefix) and FAILS at least one of its seven "
           "others, and every reference answer passes its own eight - with the same tables in both, so the rules alone "
           "tell two rule sets apart" % (len(by_name) * (len(by_name) - 1)),
           "passes: %s; fails its own: %s; fails the first case: %s" % (passing[:3], own[:3], not_first[:3]))
    # the control: every choice has cases of its own. Without them exactly the pairs that differ in that choice alone pass
    for choice, prefix in of_choice.items():
        without = [(a, b) for a in by_name for b in by_name if a != b
                   and passes(answer[a], [c for c in cases[b] if not c[0].startswith(prefix)])]
        alone = [(a, b) for a in by_name for b in by_name if a != b
                 and [k for k in choices if by_name[a][k] != by_name[b][k]] == [choice]]
        expect(len(without) > 0 and sorted(without) == sorted(alone),
               "... the control: without the fixed cases of the choice `%s` (\"%s...\") %d of those pairs pass every other "
               "fixed case - exactly the pairs of rule sets that differ in this choice alone" % (choice, prefix.strip(), len(without)),
               (len(without), len(alone), without[:2]))
    # the stored answers of all 36 instances, on the fixed cases: every wrong answer fails one, the other correct answer passes
    wrong_pass = [(k, w["label"]) for k, b in built.items() for w in b["wrong"] if passes(zone_for(w["text"]), cases[k])]
    alt_fail = [(k, a["label"]) for k, b in built.items() for a in b.get("accept", ()) if not passes(zone_for(a["text"]), cases[k])]
    n_wrong = sorted(set(len(b["wrong"]) for b in built.values()))
    n_alt = sorted(set(len(b.get("accept", ())) for b in built.values()))
    expect(not wrong_pass and not alt_fail and n_wrong == [7] and n_alt == [1],
           "c21_proj_zones: in each of the 36 instances every stored wrong answer (%s per instance, three of them the repair "
           "with one rule of another rule set) fails a fixed hidden case, and the stored other correct answer (%s per "
           "instance) passes all of them" % (n_wrong, n_alt), (wrong_pass[:3], alt_fail[:3]))
    # the first fixed case is about the lookup alone. A stored answer that leaves the lookup wrong fails it - so the first
    # failure of the plain wrong answer of this task is named for the longest prefix, not for a rule -, and a stored
    # answer that finds the longest prefix and carries one rule of another rule set passes it
    odd_first = [(k, w["label"]) for k, b in built.items() for w in b["wrong"]
                 if passes(zone_for(w["text"]), cases[k][:1]) != (w["label"] not in lookup_wrong)]
    n_lookup = sorted(set(sum(w["label"] in lookup_wrong for w in b["wrong"]) for b in built.values()))
    expect(not odd_first and n_lookup == [len(lookup_wrong)],
           "c21_proj_zones: in each of the 36 instances the %d stored wrong answers that leave the lookup wrong (%s) fail "
           "the FIRST fixed hidden case, the one about the longest prefix, and the other %s pass that case"
           % (len(lookup_wrong), ", ".join(lookup_wrong), sorted(set(len(b["wrong"]) - len(lookup_wrong) for b in built.values()))),
           (odd_first[:3], n_lookup))
    # one row of the table through the grader: the reference answer of the rule set the PUBLIC instance has, against the
    # whole hidden test of all 36 instances. The grader must agree with the reading above, and name a fixed case - one
    # of the seven about the rules, with the call. And the four stored answers with a wrong lookup of that instance:
    # the grader's reason must name the first case and show its postcode.
    row = name(gen.public_instance(tid)["_rules"])

    def graded(k):
        return (k,) + tuple(checker.grade_one(gen.graded_test(built[k], tid), built[row]["ref"]))

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        verdicts = list(ex.map(graded, list(by_name)))
    odd = [(k, ok, why[:80]) for k, ok, why in verdicts
           if ok != (k == row) or (k != row and ("fixed, " not in why or lookup in why or "zone_for(" not in why))]
    expect(row in by_name and not odd,
           "... one row of that table graded by checker.grade_one: the reference answer of the rule set of the public "
           "instance (%s), with the tables of the other instance, passes the hidden test of its own rule set and fails "
           "that of each of the 35 others, and the grader's reason names a fixed case each time - one of the seven about "
           "the rules, with the call" % row, odd[:3])
    if row in by_name:
        said = "%s: zone_for(%r)" % tuple(cases[row][0][:2])      # what a failure of the first case says: label and call
        reasons = [(w["label"],) + tuple(checker.grade_one(gen.graded_test(built[row], tid), w["text"]))
                   for w in built[row]["wrong"] if w["label"] in lookup_wrong]
        odd = [(label, ok, why[:120]) for label, ok, why in reasons if ok or said not in why]
        expect(len(reasons) == len(lookup_wrong) and said.startswith(lookup) and not odd,
               "... and the %d stored answers with a wrong lookup of that instance graded by checker.grade_one: each fails, "
               "and the grader's reason names the first fixed case and shows the call (\"%s\")" % (len(reasons), said),
               odd[:3])


def check_c25_rule_sets(jobs=4):
    """Check 15-c25: c25_proj_template by exhaustion. The family has 48 rule sets (the five choices of
    the module's RULES: 2 x 2 x 2 x 2 x 3). Every instance holds, in its hidden test, the table
    RULE_CASES - the fixed hidden cases of its rule set, with no seeded word in them - and the
    table CASES with the seeded words. For all 48 x 47 ordered pairs of different rule sets, the
    reference answer of one, put over the files of the other's instance as the grader puts an
    answer over them, must fail a FIXED case of the other: then the seeded words decide nothing
    about which rule set an answer has, and a season cannot draw an instance that the public
    answer - or any repair written for another rule set - passes. The pairs are run inside this
    process (the module's load_render compiles the package texts; nothing is written). The
    reference answer of the PUBLIC instance is also graded the way an answer of a model is
    (checker.grade_one), against one instance of every rule set.

    The public instance must keep the rules it was published with before the family was widened
    on 2026-12-09 (`published` below). The answer published then (ref_public/c25_proj_template.md
    as it was pushed on 2026-12-09: 2,269 bytes, sha256 3c9df2e0bf52ab51...) passes the instances
    of that rule set and of no other (measured through the grader on
    2026-12-09). While the public seed draws that rule set, the generator gives it to no live
    instance; a change to the module that makes the public seed draw another rule set would put
    the published one among the rule sets a season can draw, and this check stops it."""
    tid = "c25_proj_template"
    mod = importlib.import_module("tasks." + tid)
    sets, rules = mod.all_rules(), [name for name, _ in mod.RULES]
    key = gen.as_written

    def fixed(b):                               # the table RULE_CASES of the hidden test: (rule, template, data, want)
        lines = [line for line in b["data"]["test_code"].splitlines() if line.startswith("RULE_CASES = ")]
        return ast.literal_eval(lines[0].split(" = ", 1)[1]) if len(lines) == 1 else []

    def passes(render, cases):
        for _, template, data, want in cases:
            try:
                if render(template, data) != want:
                    return False
            except Exception:                   # noqa: BLE001 - an answer that raises fails the case
                return False
        return True
    other = mod.build(random.Random(12345), rules=sets[0])              # the first rule set, other words than below
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:     # a build runs four processes
        instances = list(ex.map(lambda job: mod.build(random.Random(700 + job[0]), rules=job[1]), enumerate(sets)))
    built, named = {}, []
    for r, b in zip(sets, instances):
        answer = {path: b["_fixed"][path] for path in mod.ANSWER_FILES}
        named.append(b["_rules"] == r and b["ref"] == gen.H.project_response(answer))
        built[key(r)] = (b, answer, fixed(b), r)
    n_fixed = sorted(set(len(cases) for _, _, cases, _ in built.values()))
    # the fixed cases of a rule follow from the value of that rule alone: one version of them per value, in all sets
    versions = {}
    for _, _, cases, r in built.values():
        for rule in rules:
            versions.setdefault((rule, r[rule]), set()).add(repr([c for c in cases if c[0] == rule]))
    one_rule = (all(len(v) == 1 and len(ast.literal_eval(next(iter(v)))) >= 2 for v in versions.values())
                and len(set(next(iter(v)) for v in versions.values())) == len(versions) == sum(len(v) for _, v in mod.RULES))
    expect(len(sets) == 48 and len(built) == 48 and all(named) and len(n_fixed) == 1 and n_fixed[0] >= 10 and one_rule
           and fixed(other) == built[key(sets[0])][2] and other["data"]["test_code"] != built[key(sets[0])][0]["data"]["test_code"],
           "c25_proj_template: the instance of each of its 48 rule sets (%s) is built by the task module itself, names "
           "that rule set and has the two files of its repair as its reference answer; each holds %s fixed hidden cases, "
           "the same whatever words are drawn, next to cases that are not the same; every fixed case belongs to one rule "
           "(at least two cases a rule) and is the same in all rule sets that have that rule alike"
           % (" x ".join(str(len(values)) for _, values in mod.RULES), n_fixed), [s for s, ok in zip(sets, named) if not ok][:3])

    def answer_on(a, b):                         # render() of the instance of rule set b under the reference answer of rule set a
        return mod.load_render(dict(built[b][0]["data"]["files"], **built[a][1]))
    pairs = [(a, b) for a in built for b in built if a != b]
    own = [a for a in built if not passes(answer_on(a, a), built[a][2])]
    passing = [(a, b) for a, b in pairs if passes(answer_on(a, b), built[b][2])]
    expect(not own and not passing,
           "c25_proj_template, by exhaustion: in every one of the %d ordered pairs of different rule sets the reference answer "
           "of one FAILS at least one fixed hidden case of the other, and every reference answer passes its own - no draw of "
           "the seeded words is needed to tell two rule sets apart" % len(pairs),
           "passes: %s; fails its own: %s" % (passing[:3], own[:3]))
    without = {rule: [(a, b) for a, b in pairs if passes(answer_on(a, b), [c for c in built[b][2] if c[0] != rule])]
               for rule in rules}
    alone = lambda a, b, rule: all((built[a][3][name] != built[b][3][name]) == (name == rule) for name in rules)
    expect(all(len(without[rule]) == 48 * (len(dict(mod.RULES)[rule]) - 1) and all(alone(a, b, rule) for a, b in without[rule])
               for rule in rules),
           "... the control: without the fixed cases of one rule, the pairs that pass every other fixed case are exactly the "
           "pairs of rule sets that differ in that rule alone (%s)" % ", ".join("%s %d" % (rule, len(without[rule])) for rule in rules),
           [(rule, pair) for rule in rules for pair in without[rule] if not alone(pair[0], pair[1], rule)][:3])
    # The same through the grader, for the answer anyone can read: the reference answer of the public instance.
    public = gen.public_instance(tid)
    tests = {k: gen.graded_test(built[k][0], tid) for k in built}
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        graded = dict(zip(tests, ex.map(lambda k: checker.grade_one(tests[k], as_response(tests[k], public["ref"]))[0], tests)))
    mine = key(public["_rules"])
    expect(mine in graded and graded[mine] and not [k for k in graded if k != mine and graded[k]],
           "c25_proj_template: the reference answer of the public instance, graded by checker.grade_one against one instance "
           "of every rule set, passes the instance of its own rule set (the control) and FAILS each of the other %d"
           % (len(graded) - 1), [k for k in graded if (k == mine) != bool(graded[k])][:3])
    published = {"filters": "right_to_left", "first_position": 0, "text_positions": False, "missing_length": "missing",
                 "join_none": "text"}
    expect(public["_rules"] == published and mod.PUBLISHED_RULES == published and published in sets,
           "c25_proj_template: the public instance has the rules it was published with before the family was widened "
           "(filter chain right to left, first position 0, no positions in a string, the length of a missing value is "
           "missing, a None item joins as the text None) - the answer published then passes that rule set alone, and no "
           "live instance is given the rules of the public instance", public["_rules"])


def check_c26_rule_sets(jobs=4):
    """Check 15-c26: c26_proj_matching by exhaustion. The family has 72 sets of rules (2 places of a
    partly filled order in the queue x 4 trade prices x 3 forms of an entry of levels() x 3 orders of
    its list), all of them in the two files a repair returns. The hidden test of every instance
    begins with a table of nine FIXED cases, the same in every instance apart from its price; 400
    random order flows follow. One instance of every set is built here by the task module. For all
    72 x 71 ordered pairs of different sets the reference answer of one, put into the defective
    package of the other as an answer is, must fail a fixed case of the other; the cases are run
    inside this process by the task module's fixed_failure, the function its build() uses for the
    same check on every instance. The grader is asked too: the reference answer of the PUBLIC
    instance is graded by checker.grade_one against all 72 instances and must pass the one of its
    own set of rules and no other - no season can draw an instance that the public answer passes.

    The public instance must keep the rules it was published with before the family was widened
    on 2026-12-09 (`published` below; ref_public/c26_proj_matching.md as it was pushed that day
    had 2,801 bytes, sha256 3010290a8077d7ba...). The generator keeps a season away from the rules
    of the public instance of TODAY only: if the public seed drew another set, the published set
    would be one a season can draw, and the answer published then would pass that instance as it
    stands (it holds no seeded word). Which set the public seed draws depends on the sequence of
    the values in the module's PARTIAL, PRICE, LEVELS and ORDER."""
    tid = "c26_proj_matching"
    mod = importlib.import_module("tasks." + tid)
    sets = mod.all_rules()
    named = [gen.as_written(r) for r in sets]
    n = len(sets)
    again = mod.build(random.Random("check 15-c26, other draws"), rules=sets[0])   # also the first build: one thread
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        built = list(ex.map(lambda i: mod.build(random.Random("check 15-c26, set %d" % i), rules=sets[i]), range(n)))

    def answer_files(text):                     # {path: text} of a project answer as the suite writes one
        return {m.group(1): m.group(2) + "\n" for m in re.finditer(r"```python\n# file: ([^\n]+)\n(.*?)\n```", text, re.S)}

    def fixed(b):                               # the table FIXED of an instance, prices as distances from its price
        code = b["data"]["test_code"]
        price = int(re.search(r"(?m)^P = (\d+)$", code).group(1))
        return [(label, [op[:2] + (op[2] if op[2] is None else op[2] - price,) + op[3:] if op[0] == "submit" else op
                         for op in ops]) for label, ops in ast.literal_eval("[" + mod.fixed_table(code))]
    answers = [answer_files(b["ref"]) for b in built]
    tables = [fixed(b) for b in built + [again]]
    expect(n == 72 and len(set(named)) == n and all(gen.as_written(b["_rules"]) == r for b, r in zip(built, named))
           and all(a == mod.repaired(r) and sorted(a) == sorted(mod.REPAIRED) for a, r in zip(answers, sets))
           and len(set(b["ref"] for b in built)) == n and again["ref"] == built[0]["ref"]
           and all(t == tables[0] for t in tables) and len(tables[0]) == 9
           and again["data"]["test_code"] != built[0]["data"]["test_code"],
           "c26_proj_matching: the instance of each of its 72 sets of rules (2 places of a partly filled order in the queue "
           "x 4 trade prices x 3 forms of an entry of levels() x 3 orders of its list) is built by the task module itself "
           "and names that set; the 72 reference answers are 72 different texts, each the two repaired files; every hidden "
           "test begins with the same %d fixed cases, the price of the instance apart, whatever else is drawn"
           % len(tables[0]), [r for b, r in zip(built, named) if gen.as_written(b["_rules"]) != r][:3])

    def failure(a, b, leave_out=()):            # the answer of set a against the fixed cases of the instance of set b
        return mod.fixed_failure(dict(built[b]["data"]["files"], **answers[a]), built[b]["data"]["test_code"], leave_out)
    own = [named[i] for i in range(n) if failure(i, i) is not None]
    passing = [(named[a], named[b]) for a in range(n) for b in range(n) if a != b and failure(a, b) is None]
    expect(not own and not passing,
           "c26_proj_matching, by exhaustion: in every one of the %d ordered pairs of different sets of rules the reference "
           "answer of one FAILS at least one fixed hidden case of the other, and every reference answer passes its own - "
           "no draw of the random order flows is needed to tell two sets of rules apart" % (n * (n - 1)),
           "passes: %s; fails its own: %s" % (passing[:2], own[:2]))
    differ = lambda a, b: [k for k in sets[a] if sets[a][k] != sets[b][k]]
    without = [(a, b) for a in range(n) for b in range(n) if a != b and failure(a, b, (mod.TRADE_PRICE_CASE,)) is None]
    expect(len(without) > 0 and without == [(a, b) for a in range(n) for b in range(n) if differ(a, b) == ["trade_price"]],
           "... the control: without the two cases in which a limit order crosses at other prices than its own, %d of "
           "those pairs pass every fixed case - exactly the pairs that differ in the trade price alone" % len(without),
           [(named[a], named[b]) for a, b in without if differ(a, b) != ["trade_price"]][:2])
    public = gen.public_instance(tid)
    home = [i for i in range(n) if named[i] == gen.as_written(gen.rules_of(public))]
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        graded = list(ex.map(lambda i: gen.answer_passes(tid, built[i], public["ref"]), range(n)))
    expect(len(home) == 1 and [i for i in range(n) if graded[i]] == home
           and [i for i in range(n) if failure(home[0], i) is None] == home and answer_files(public["ref"]) == answers[home[0]],
           "... the grader: the reference answer of the PUBLIC instance, graded by checker.grade_one against the instances "
           "of the 72 sets of rules, passes the one that has its own set of rules and fails the other %d (the fixed cases, "
           "run inside this process, say the same)" % (n - 1),
           "the grader passes: %s; the public set of rules: %s" % ([named[i] for i in range(n) if graded[i]][:3],
                                                                 [named[i] for i in home]))
    published = {"partial_fill": "keeps_place", "trade_price": "resting", "levels": "price_qty", "levels_order": "best_first"}
    expect(gen.rules_of(public) == published and mod.PUBLISHED_RULES == published and published in sets,
           "c26_proj_matching: the public instance has the rules it was published with before the family was widened (a "
           "partly filled order keeps its place, a fill trades at the price of the resting order, an entry of levels() is "
           "(price, quantity), the best price first) - the answer published then has these rules, and no live instance is "
           "given the rules of the public instance", gen.rules_of(public))


def check_c01_rule_sets():
    """Check 16: c01_quota_breach by exhaustion. The family has 32 rule sets (the module's all_rules():
    2 comparisons at the limit x 2 first positions x 4 orders of the result x 2 tuple forms; it had 4
    until 2026-12-09). Every instance holds 11 fixed hidden cases - the same in structure under every
    seed, which gives them their names and the scale of their amounts - and 22 random ones. For all
    32 x 31 ordered pairs of different rule sets, the reference answer of one must fail a FIXED case
    of the other, as the harness of the hidden cases judges it (lib.harness.failed_cases, _T_run):
    then the random cases decide nothing about which rule set an answer has, and a season cannot draw
    an instance that the public answer - or the reference answer of any other rule set - passes. The
    instances are built by the task module itself, each rule set handed in (build(rng, rules)), for
    two draws of the names and amounts. The module makes the same check on every instance it builds;
    here it is made from outside, on the hidden cases as a tests file holds them.

    The public instance must keep the rule set it had before the widening (`kept` below). The answer
    that lay in ref_public/ until 2026-12-09 (`before`, its text) is then the answer of the PUBLIC
    rule set, which the generator keeps away from every other seed. Which set the public seed draws
    depends on the sequence of the values in the module's COMPARE, FIRST_POSITION, ORDER and TUPLE:
    the first version of the widened module gave the public seed another rule set, and the old
    public answer passed the instance of one of the 24 width seeds, 1044623 (review of 2026-12-09)."""
    mod = importlib.import_module("tasks.c01_quota_breach")
    sets, draws = mod.all_rules(), (7, 12345)

    def fixed(b):                               # the hidden cases that are not random ones, as failed_cases takes them
        table = b["data"]["asserts"].split("_T_cases = [\n", 1)[1].split("\n]\n", 1)[0]
        return [{"label": label, "args": args, "want": want} for label, args, want, _ in ast.literal_eval("[" + table + "]")
                if "(random " not in label]

    def passes(ref, cases):
        return not gen.H.failed_cases(ref, "first_breaches", cases)
    built, named = {}, []                       # (draw, index of the rule set) -> (reference answer, fixed cases)
    for draw in draws:
        for i, rules in enumerate(sets):
            b = mod.build(random.Random(draw), rules)
            named.append(b["_rules"] == rules)
            built[(draw, i)] = (b["ref"], fixed(b))
    n, idx = len(sets), range(len(sets))
    by_seed = mod.build(random.Random(7))       # the generator's own call: the stream draws the rule set
    n_fixed = sorted(set(len(cases) for _, cases in built.values()))
    expect(n == 32 and len(set(gen.as_written(r) for r in sets)) == 32 and all(named) and by_seed["_rules"] in sets
           and len(set(built[(draws[0], i)][0] for i in idx)) == 32
           and all(built[(draws[0], i)][0] == built[(draws[1], i)][0] and built[(draws[0], i)][1] != built[(draws[1], i)][1] for i in idx)
           and len(n_fixed) == 1 and n_fixed[0] >= 11,
           "c01_quota_breach: the instance of each of its 32 rule sets (2 comparisons at the limit x 2 first positions x 4 "
           "orders of the result x 2 tuple forms) is built by the task module itself and names that rule set; the "
           "reference answer is one text per rule set, the same in both draws of the names and amounts; each instance "
           "holds %s fixed hidden cases, with other names and amounts in the two draws" % n_fixed,
           [sets[k % n] for k, ok in enumerate(named) if not ok][:3])
    own = [(draw, sets[i]) for draw in draws for i in idx if not passes(*built[(draw, i)])]
    passing = [(draw, sets[i], sets[j]) for draw in draws for i in idx for j in idx
               if i != j and passes(built[(draw, i)][0], built[(draw, j)][1])]
    expect(not own and not passing,
           "c01_quota_breach, by exhaustion: in every one of the %d ordered pairs of different rule sets the reference answer "
           "of one FAILS at least one fixed hidden case of the other, and every reference answer passes its own - in each of "
           "the %d draws; no draw of the random cases is needed to tell two rule sets apart" % (n * (n - 1), len(draws)),
           "passes: %s; fails its own: %s" % (passing[:3], own[:3]))
    without = [(draw, sets[i], sets[j]) for draw in draws for i in idx for j in idx if i != j
               and passes(built[(draw, i)][0], [c for c in built[(draw, j)][1] if "(order of the result: " not in c["label"]])]
    key_only = lambda a, b: (all(a[k] == b[k] for k in ("breach_when", "first_position", "tuple"))
                             and a["order"].split("_")[1] == b["order"].split("_")[1])
    expect(len(without) > 0 and all(key_only(a, b) for _, a, b in without),
           "... the control: without the two cases named \"order of the result\" %d of those pairs pass every fixed case "
           "(counted over the %d draws: %d) - each of them two rule sets that differ only in what the result is ordered "
           "by, the position or the user name" % (len(set((gen.as_written(a), gen.as_written(b)) for _, a, b in without)),
                                                   len(draws), len(without)), without[:3])
    kept = {"breach_when": ">=", "first_position": 0, "order": "position_ascending", "tuple": "user_position"}
    before = ("def first_breaches(events, limit):\n    totals = {}\n    breached = set()\n    out = []\n"
              "    for pos, (user, amount) in enumerate(events, 0):\n        totals[user] = totals.get(user, 0) + amount\n"
              "        if user not in breached and totals[user] >= limit:\n            breached.add(user)\n"
              "            out.append((user, pos))\n    return out\n")
    public_rules = gen.rules_of(gen.public_instance("c01_quota_breach"))
    passed = [(draw, sets[i]) for draw in draws for i in idx if passes(before, built[(draw, i)][1])]
    expect(public_rules == kept == mod.PUBLIC_RULES and passed == [(draw, kept) for draw in draws],
           "c01_quota_breach: the public instance has the rule set it had before the family was widened (>=, positions "
           "from 0, ordered by position ascending, (user, position) tuples), and the answer that lay in ref_public/ until "
           "2026-12-09 passes the fixed hidden cases of that rule set and of none of the other 31, in each of the %d draws"
           % len(draws), "public rules: %s; the old public answer passes: %s" % (public_rules, passed[:4]))


def check_suite_folder_guard():
    """gen.py must know its own folder however the path is spelled. The guard is asked directly
    here, and through gen.py's command line only on a scratch COPY of the suite: if the guard
    failed on the real folder, the generator would replace the live set."""
    ignores_case = os.path.normcase("Aa") == "aa"
    # a gen.py without the function is tested on the rule it had before: the path strings compared
    is_suite_folder = getattr(gen, "is_suite_folder", None) or (lambda path: os.path.abspath(path) == HERE)
    expect(hasattr(gen, "is_suite_folder"), "gen.py asks one function, is_suite_folder, before it writes into a folder")
    spellings = [("as gen.py knows it", HERE), ("with a trailing separator", HERE + os.sep),
                 ("through a subfolder and '..'", os.path.join(HERE, "tasks", "..")),
                 ("with forward slashes", HERE.replace(os.sep, "/"))]
    try:
        spellings.append(("relative to the working directory", os.path.relpath(HERE)))
    except ValueError:                                   # the working directory is on another drive
        pass
    if ignores_case:
        spellings += [("in upper case", HERE.upper()), ("in lower case", HERE.lower())]
    if short_name(HERE):
        spellings.append(("as its 8.3 short name", short_name(HERE)))
    wrong = [label for label, path in spellings if not is_suite_folder(path)]
    expect(not wrong, "gen.is_suite_folder knows the suite folder under %d spellings (%s)"
           % (len(spellings), "; ".join(label for label, _ in spellings)), wrong)
    others = (("the folder above", os.path.dirname(HERE)), ("its tasks folder", os.path.join(HERE, "tasks")),
              ("a folder somewhere else", ROOT), ("a folder that does not exist", os.path.join(ROOT, "nowhere")),
              ("a sibling whose name begins like it", HERE + "_copy"))
    wrong = [label for label, path in others if is_suite_folder(path)]
    expect(not wrong, "gen.is_suite_folder: %s are not the suite folder" % ", ".join(label for label, _ in others), wrong)

    # the command line, on a scratch copy of the suite (generator modules only; nothing is built)
    copy = os.path.join(ROOT, "guard", "v2", "coding")
    os.makedirs(copy)
    for name in ("gen.py", "checker.py"):                # a set of another seed is graded by the generator: the checker
        shutil.copy(os.path.join(HERE, name), copy)
    for sub in ("lib", "tasks"):
        shutil.copytree(os.path.join(HERE, sub), os.path.join(copy, sub), ignore=shutil.ignore_patterns("__pycache__"))
    with open(os.path.join(copy, "..", "seed_live.txt"), "w", encoding="utf-8") as f:
        f.write("424242\n")
    other_seed = os.path.join(ROOT, "guard", "another_seed.txt")
    with open(other_seed, "w", encoding="utf-8") as f:
        f.write("515151\n")
    respelled = copy.upper() if ignores_case else os.path.join(copy, "..", "coding")
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env["LLM_BENCH_DIR"] = BENCH                         # the copy's checker finds the benchmark's grader there
    for argv, what in ((["--seed", "7"], "a set of another seed, no --outdir"),
                       (["--seed", "7", "--outdir", respelled], "a set of another seed, --outdir the suite folder spelled differently"),
                       (["--seed", "7", "--outdir", copy + os.sep], "a set of another seed, --outdir the suite folder with a trailing separator"),
                       (["--only", "c05", "--outdir", respelled], "a part of the public set, --outdir the suite folder spelled differently"),
                       (["--live", "--only", "c05", "--outdir", respelled], "a part of the live set, --outdir the suite folder spelled differently"),
                       (["--live", "--live-seed-file", other_seed], "a live set from another seed file than the suite's"),
                       (["--live", "--live-seed-file", other_seed, "--outdir", respelled],
                        "a live set from another seed file, --outdir the suite folder spelled differently")):
        before = set(os.listdir(copy))
        p = subprocess.run([sys.executable, "-B", os.path.join(copy, "gen.py")] + argv, capture_output=True, text=True,
                           env=env, cwd=ROOT)
        written = sorted(set(os.listdir(copy)) - before)
        for name in written:                             # leave the copy as it was for the next case
            path = os.path.join(copy, name)
            shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
        expect(p.returncode != 0 and "suite folder" in p.stderr and not written,
               "gen.py refuses to write into its suite folder: %s (tried on a scratch copy)" % what,
               (p.returncode, p.stderr[-200:], written))
    # the control: what the suite folder is for is still written - the live set, from the suite's own seed file
    p = subprocess.run([sys.executable, "-B", os.path.join(copy, "gen.py"), "--live"], capture_output=True, text=True,
                       env=env, cwd=ROOT)
    made = os.path.join(copy, "tests.json")
    expect(p.returncode == 0 and os.path.isfile(made) and all(os.path.isdir(os.path.join(copy, sub)) for sub in gen.set_dirs("live"))
           and json.load(open(made, encoding="utf-8")).get("set") == "live",
           "gen.py --live, run in that scratch copy, writes the live set into its suite folder (the guard stops other "
           "sets, not this one)", (p.returncode, (p.stderr or p.stdout)[-200:]))


def check_two_sets(live, public, d, grade=True, jobs=4):
    """The guarantee of gen.draw_task on the two sets on disk (folder `d`): the set in tests.json -
    the live set of whatever season, or a set of another seed - against the public one.

    This is the one place where the live set is compared with the public set. It may be, because
    what is checked holds for EVERY seed other than the public one by construction: the generator
    re-draws a task until neither its prompt nor its hidden cases nor its rules nor its reference
    answer are those of the public instance (the rules are not in a tests file; prompt, hidden
    cases and reference text are compared here). The check therefore cannot fail by the draw of a
    seed. (The
    hidden cases used to differ by chance only. Measured on 2026-12-08, generator as it was
    before: the 24 sets of seeds 910000 + 7919*k and the public set, 300 pairs of sets per task,
    no two with the same hidden cases of any task - and still nothing stopped a draw from
    repeating them.)

    That the public reference answer FAILS the hidden cases of the set in tests.json is graded
    here too (`grade`), and it is a check: since 2026-12-09 gen.draw_task runs every public
    reference answer against the instance it drew and draws again when it passes, so no set this
    generator writes - under any seed - is passed by one. (Before that it was a note that decided
    nothing, and a scratch season of a rotation rehearsal was passed by the public answer of
    c07_crowd_step under a green self-test.)"""
    exempt, answer_exempt = tuple(gen.SAME_PROMPT_EXCEPTIONS), tuple(gen.SAME_ANSWER_EXCEPTIONS)
    expect(list(live) == list(public), "the two sets hold the same %d tasks in the same order" % len(public),
           sorted(set(live) ^ set(public)))
    common = [i for i in live if i in public]
    same_cases = [i for i in common if hidden_cases(live[i]) == hidden_cases(public[i])]
    expect(not same_cases, "the hidden cases of every task differ between the two sets", same_cases)
    same_text = [i for i in common if live[i]["prompt"] == public[i]["prompt"]]
    expect(not [i for i in same_text if i not in exempt],
           "no prompt of tests.json is word for word the prompt of the public set%s"
           % (" - the %d task families of gen.SAME_PROMPT_EXCEPTIONS apart" % len(exempt) if exempt else
              "; gen.SAME_PROMPT_EXCEPTIONS is empty, no task family is exempt"),
           [i for i in same_text if i not in exempt])
    if exempt:
        note("gen.SAME_PROMPT_EXCEPTIONS exempts %d task families from that guarantee (%s); in tests.json %d of them "
             "are worded exactly as in the public set"
             % (len(exempt), ", ".join(i.split("_")[0] for i in exempt), sum(1 for i in same_text if i in exempt)))
    note("without the guarantee some prompts of a season would be the public ones by the draw; with it the number is "
         "zero for every seed. How many tasks of THIS set were re-drawn is in the note of the reproducibility check "
         "(\"re-drawn: ...\", printed by gen.py; not shown with --fast or --only, or where the live seed file is absent)")
    try:
        refs = {i: (read(d, live[i]["ref"]), read(d, public[i]["ref"])) for i in common}
    except OSError as e:
        fail("a reference answer of one of the two sets cannot be read: %s" % e)
        return
    same_ref = [i for i in common if refs[i][0] == refs[i][1]]
    expect(not [i for i in same_ref if i not in answer_exempt],
           "no reference answer of tests.json is, as a text, the reference answer of the same task in the public set%s"
           % (" - the %d task families of gen.SAME_ANSWER_EXCEPTIONS apart" % len(answer_exempt) if answer_exempt else
              "; gen.SAME_ANSWER_EXCEPTIONS is empty, no task family is exempt"),
           [i for i in same_ref if i not in answer_exempt])
    if answer_exempt:
        note("gen.SAME_ANSWER_EXCEPTIONS exempts %d task families from that guarantee (%s): their reference answer is the "
             "same text for every seed, so the answer in the public set passes them; in tests.json %d of them have the "
             "reference answer of the public set"
             % (len(answer_exempt), ", ".join(i.split("_")[0] for i in answer_exempt),
                sum(1 for i in same_ref if i in answer_exempt)))
    if not grade:
        return
    graded = [i for i in common if i not in answer_exempt]

    def run(i):
        return i, checker.grade_one(live[i], as_response(live[i], refs[i][1]))[0]

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        passing = [i for i, ok in ex.map(run, graded) if ok]
    expect(not passing,
           "no reference answer of the public set passes the hidden cases of the same task in tests.json (%d task families "
           "graded%s). gen.draw_task ran each of them against the instance it drew and would have drawn again, so this "
           "holds for every seed. If a task is named here: the set was not written by this generator as it is now "
           "(generate it again: gen.py --live), or the grading of this machine is not the generator's; either way the "
           "set is NOT run, and the task is reported - its module leaves a seeded choice out of `_rules`, or its hidden "
           "cases do not tell two sets of rules apart"
           % (len(graded), " - the %d families of gen.SAME_ANSWER_EXCEPTIONS apart" % len(answer_exempt) if answer_exempt else ""),
           passing)


# ================================================================================================
# --width N: the width of every task family over N fixed seeds (check W, a mode of its own)
# ================================================================================================
WIDTH_SEED0, WIDTH_STEP = 910000, 7919      # the fixed seeds of the width: 910000 + 7919*k, k = 0, 1, 2, ...
WIDTH_DEFAULT = 24                          # `--width` without a number
WIDTH_TEXTS = 12                            # different prompt texts every task family must show over 24 seeds or more
# What the process of one seed does: the generator's own command line, `gen.py --seed S --outdir D`
# (gen.main: build, assemble, write). No file of a set holds the rules a task module drew (`_rules`)
# or what a draw took (`_draw`), so the process also reads both off what gen.main hands to
# gen.assemble, and prints them as one line of JSON after what gen.py said.
WIDTH_BUILD = r"""
import contextlib, io, json, sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import gen
kept, assemble = [], gen.assemble
gen.assemble = lambda built, *a, **kw: (kept.append(built), assemble(built, *a, **kw))[1]
said = io.StringIO()
with contextlib.redirect_stdout(said):
    gen.main(["--seed", sys.argv[2], "--outdir", sys.argv[3]])
print(json.dumps({"said": said.getvalue(),
                  "rules": {b["id"]: gen.as_written(gen.rules_of(b)) for b in kept[0]},
                  "draw": {b["id"]: b["_draw"] for b in kept[0]}}))
"""


def width_seeds(n):
    return [WIDTH_SEED0 + WIDTH_STEP * k for k in range(n)]


def width_need(n):
    """How many different prompt texts every task family must show over n seeds: 12 (WIDTH_TEXTS)
    over 24 seeds or more; over fewer seeds the same share - half of n, rounded up -, and two of
    two, so that the smallest run that can compare two sets still requires them to differ. One
    seed has one text. (Over more than 24 seeds the number stays 12: a family without a seeded
    example has as many texts as rule sets - c07 has 47 besides the public one - and a requirement
    that grew with n would ask for more texts than such a family has.)"""
    return min(WIDTH_TEXTS, max((n + 1) // 2, min(n, 2)))


def check_width(n, jobs=4):
    """Check W, `selftest.py --width N`: the sets of the fixed seeds 910000 + 7919*k, k = 0 to n-1,
    each built by gen.py's command line in a process of its own (`jobs` at a time) into the
    temporary folder of the self-test, held against the public instance (held_against_public, as
    the ordinary run holds the sets of GENERATOR_SEEDS) and removed. Prints the table of README.md,
    "How far the instances of a family differ, measured", and the figures of the paragraphs under
    it; what is required is in width_need and in the module docstring."""
    seeds, need = width_seeds(n), width_need(n)
    order = list(gen.ORDER)
    exempt, answer_exempt = tuple(gen.SAME_PROMPT_EXCEPTIONS), tuple(gen.SAME_ANSWER_EXCEPTIONS)
    public = public_in_memory()
    public_rules = {tid: gen.as_written(gen.rules_of(public[tid])) for tid in order}
    root = os.path.join(ROOT, "width")
    os.makedirs(root)
    short = lambda tid: tid.split("_")[0]
    print("\n=== check W: the width over the %d fixed seed(s) %d + %d*k, k = 0 to %d; every task family must show at least "
          "%d different prompt text(s) ===" % (n, WIDTH_SEED0, WIDTH_STEP, n - 1, need))

    def build(seed):
        out = os.path.join(root, str(seed))
        p = subprocess.run([sys.executable, "-B", "-c", WIDTH_BUILD, HERE, str(seed), out], capture_output=True, text=True)
        return seed, out, p

    facts = ("same_text", "same_cases", "same_rules", "same_ref", "passes", "own_fails")
    texts, rule_sets = {tid: set() for tid in order}, {tid: set() for tid in order}
    found = {key: [] for key in facts}                       # (seed, task) of everything that must not be
    passed = {tid: 0 for tid in order}                       # sets whose instance the public reference answer passes
    redrawn = {tid: 0 for tid in order}
    first = {key: 0 for key in ("first_answer_public", "first_prompt_public", "first_cases_public", "first_passed_by_public")}
    built, unbuilt, idents, t0 = [], [], set(), time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        for seed, out, p in ex.map(build, seeds):
            try:
                info = json.loads(p.stdout.strip().splitlines()[-1])
                with open(os.path.join(out, "tests.json"), encoding="utf-8") as f:
                    doc = json.load(f)
                tests = {t["id"]: t for t in doc["tests"]}
                whole = (p.returncode == 0 and list(tests) == order and (doc.get("set"), doc.get("seed")) == ("custom", seed)
                         and all(os.path.isdir(os.path.join(out, sub)) for sub in gen.set_dirs("custom")))
                said = "the set is not the whole set of that seed" if not whole else ""
            except (ValueError, IndexError, KeyError, TypeError, OSError):
                whole, said = False, ((p.stderr or p.stdout).strip().splitlines() or ["no output"])[-1]
            if not whole:
                unbuilt.append(seed)
                print("  seed %d: gen.py --seed %d --outdir D builds no set   <- %s" % (seed, seed, said[:600]))
                shutil.rmtree(out, ignore_errors=True)
                continue
            held = held_against_public(tests, out, public, jobs, own=True)
            shutil.rmtree(out, ignore_errors=True)              # 2 to 3 MB a set: not kept
            held["same_rules"] = [tid for tid in order if info["rules"][tid] == public_rules[tid]]
            built.append(seed)
            idents.add(doc["instance_set"])
            for key in facts:
                found[key] += [(seed, tid) for tid in held[key]]
            again = []
            for tid in order:
                texts[tid].add(tests[tid]["prompt"])
                rule_sets[tid].add(info["rules"][tid])
                passed[tid] += tid in held["passes"]
                draw = info["draw"][tid]
                if draw["redraws"]:
                    redrawn[tid] += 1
                    again.append(short(tid))
                    for key in first:
                        first[key] += bool(draw.get(key))
            print("  seed %d (%d of %d, %.0f s): built and held against the public instance; re-drawn: %s"
                  % (seed, len(built) + len(unbuilt), n, time.time() - t0, ", ".join(again) or "no task"))
    expect(not unbuilt, "gen.py --seed S --outdir D builds the whole set of each of the %d seeds, with every guarantee of "
           "gen.draw_task (the build stops where a task cannot be kept apart from the public instance)" % n, unbuilt)
    if not built:
        return
    m = len(built)
    cell = lambda tid: "| %s | %d | %d | %d of %d " % (tid, len(texts[tid]), len(rule_sets[tid]), passed[tid], m)
    half = (len(order) + 1) // 2
    print("\n| task | texts | rule sets | public answer passes | task | texts | rule sets | public answer passes |")
    print("|---|---|---|---|---|---|---|---|")
    for i in range(half):
        print(cell(order[i]) + (cell(order[i + half]) if i + half < len(order) else "| | | | ") + "|")
    print("\ntexts: different prompt texts among the %d sets; rule sets: different `_rules` among the %d instances; public "
          "answer passes: sets in which the reference answer of the public instance passes the hidden cases of the task" % (m, m))
    print("fewer than %d texts: %s" % (m, ", ".join("%s %d" % (short(tid), len(texts[tid])) for tid in order
                                                      if len(texts[tid]) < m) or "no task"))
    print("fewer than %d rule sets: %s" % (need, ", ".join("%s (%d)" % (short(tid), len(rule_sets[tid])) for tid in order
                                                          if len(rule_sets[tid]) < need) or "no task"))
    print("re-drawn by the generator: %d of the %d task instances - the first draw had the rules or the reference answer of "
          "the public instance: %d; the public prompt: %d; the public hidden cases: %d; other rules, and passed by the public "
          "reference answer: %d%s"
          % (sum(redrawn.values()), m * len(order), first["first_answer_public"], first["first_prompt_public"],
             first["first_cases_public"], first["first_passed_by_public"],
             "; per task: " + ", ".join("%s in %d" % (short(tid), k) for tid, k in redrawn.items() if k) if any(redrawn.values()) else ""))
    print("different instance sets: %d of %d\n" % (len(idents), m))

    held_to = [tid for tid in order if tid not in exempt]
    width = sorted((len(texts[tid]), short(tid)) for tid in held_to)
    expect(not [x for x in width if x[0] < need],
           "every task family shows at least %d different prompt texts over the %d sets (required: %d over 24 seeds or more; "
           "over fewer seeds half of them, rounded up, and two of two)%s - the narrowest: %s"
           % (need, m, WIDTH_TEXTS, " - the %d families of gen.SAME_PROMPT_EXCEPTIONS apart" % len(exempt) if exempt else "",
              ", ".join("%s %d" % (name, k) for k, name in width[:3])), ["%s %d" % (name, k) for k, name in width if k < need])
    named = lambda key, apart=(): [(seed, short(tid)) for seed, tid in found[key] if tid not in apart]
    expect(not named("same_text", exempt), "no prompt of the %d sets is word for word the prompt of the public instance "
           "(%d prompts)" % (m, m * len(held_to)), named("same_text", exempt)[:8])
    expect(not named("same_cases"), "the hidden cases of no task of the %d sets are those of the public instance" % m,
           named("same_cases")[:8])
    expect(not named("same_rules", answer_exempt), "no instance of the %d sets has the rules of the public instance (`_rules`, "
           "as the task module of the building process named them)" % m, named("same_rules", answer_exempt)[:8])
    expect(not named("same_ref", answer_exempt), "no reference file of the %d sets is, as a text, the reference answer of the "
           "public instance" % m, named("same_ref", answer_exempt)[:8])
    expect(not named("passes"), "the reference answer of the public instance passes the hidden cases of the same task in none "
           "of the %d sets (%d gradings by checker.grade_one)" % (m, m * (len(order) - len(answer_exempt))), named("passes")[:8])
    expect(not named("own_fails"), "the control: in each of the %d sets every task's own reference answer passes its hidden "
           "cases (%d gradings)" % (m, m * len(order)), named("own_fails")[:8])


def closing(what):
    if FAILURES:
        print("\n%s FAILED: %d problem(s)" % (what, len(FAILURES)))
        for m in FAILURES:
            print("  - " + m)
        return 1
    print("\n%s OK" % what)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=HERE)
    ap.add_argument("--set", default="all", choices=("all", "live", "public"))
    ap.add_argument("--only", default=None)
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--jobs", type=int, default=4, help="parallel grading of WRONG answers; also the number of instances "
                                                        "built and of answers graded at a time in the checks 15-c21, "
                                                        "15-c25 and 15-c26; with --width also the number of sets built "
                                                        "at a time")
    ap.add_argument("--width", type=int, nargs="?", const=WIDTH_DEFAULT, default=None, metavar="N",
                    help="nothing else: check W - build the sets of the N fixed seeds %d + %d*k (N = %d when the number is "
                         "left out), hold each against the public instance and print the table of README.md, 'Seeds' "
                         "(some minutes; the README has the time). Takes --jobs and no other option"
                         % (WIDTH_SEED0, WIDTH_STEP, WIDTH_DEFAULT))
    a = ap.parse_args()
    d = os.path.abspath(a.dir)
    t_start = time.time()
    if a.width is not None:
        if a.width < 1 or a.only or a.fast or a.set != "all" or d != HERE:
            ap.error("--width N (N at least 1) is a mode of its own: it takes --jobs and none of --dir, --set, --only, --fast")
        check_width(a.width, jobs=a.jobs)
        print("the width over %d fixed seed(s); %.0f s" % (a.width, time.time() - t_start))
        return closing("WIDTH")
    present = [s for s in SETS if os.path.isfile(os.path.join(d, s[1]))]
    chosen = [s for s in present if a.set in ("all", s[0])]
    if a.set != "all" and not chosen:
        fail("the %s set (%s) is not in %s" % (a.set, dict(SETS)[a.set], d))
    if a.set == "all" and d == HERE:
        if not any(s[0] == "public" for s in present):
            fail("the public instance set (tests_public.json) is not on disk")
        if not any(s[0] == "live" for s in present):
            print("note: no live set (tests.json) on this machine: only the public set is tested")
    loaded = {}
    for name, tests_name in chosen:
        loaded[name] = run_set(d, name, tests_name, a)
    if len(loaded) == 2:
        print("\n=== the two instance sets on disk ===")
        check_two_sets(loaded["live"][1], loaded["public"][1], d, grade=not (a.fast or a.only), jobs=a.jobs)
    if loaded and not a.only:
        print("\n=== checker, command line, generator ===")
        name = "public" if "public" in loaded else next(iter(loaded))
        doc, tests, manifest = loaded[name]
        check_stop_kinds(tests, d)
        check_one_answer(tests, manifest, d)
        check_command_line(os.path.join(d, dict(SETS)[name]), tests, doc["seed"],
                           other="live-0123456789ab" if doc["set"] != "live" else gen.SEED_PUBLIC)
        check_audit_1211(os.path.join(d, dict(SETS)[name]), tests, d)
        check_exceptions_constant()
        check_redraw_mechanism()
        check_c07_rule_sets()
        check_c12_rule_sets()
        check_c21_rule_sets(jobs=a.jobs)
        check_c25_rule_sets(jobs=a.jobs)
        check_c26_rule_sets(jobs=a.jobs)
        check_c01_rule_sets()
        if not a.fast:
            sets = check_seed_handling()
            if sets:
                check_generator_seeds(sets, jobs=a.jobs)
        check_suite_folder_guard()
    print("\ninstance sets tested: %s; %.0f s" % (", ".join(loaded) or "none", time.time() - t_start))
    return closing("SELFTEST")


if __name__ == "__main__":
    try:
        code = main()
    finally:
        shutil.rmtree(ROOT, ignore_errors=True)
    sys.exit(code)
