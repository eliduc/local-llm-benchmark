#!/usr/bin/env python3
"""Checker of the v2 coding suite (Benchmark v2.0 task set).

    grade_one(test, response, row=None) -> (ok, reason)

The signature every v2 suite shares. Two things happen here, in this order.

1. An unfinished generation fails - always (third external review, 2026-12-06). When `row` says
   that the generation did not finish by itself, the verdict is FAIL whatever the text holds, and
   the reason names which of the three it was (stop_kind below):
       "unfinished: cut at the token cap"                       eval_count reached the budget
       "unfinished: the engine stopped it with done_reason length"
       "unfinished: the engine aborted the generation"          text, but no token count and no stop reason
   The engine's stop reason is read as the reasoning and text checkers read it (stop_reason): the
   row's done_reason, finish_reason, stop_type or stop_reason, each on the row or in its meta; the
   values "length", "max_tokens" and "limit" are a length stop, and the reason then names the
   field and the value the row carries ("... with finish_reason length").
   A model that does not stop is not rescued by a code block it wrote on the way. This is stricter
   than bench/grader.py, which grades what an unfinished generation had delivered. The rule is
   written out in this file and needs no other module: the same row gets the same verdict and the
   same reason when the checker is used without bench/scoring.py. `row=None` means "nothing is
   known about the stop" and the text is graded as a finished answer.
   A DAMAGED row fails by name before that question is asked: a row whose token count
   (eval_count) or recorded budget (meta.num_predict / n_predict / max_tokens) is there and is
   not a whole number ("48,000", "abc", 900.5, a list), or whose recorded budget is a whole
   number that is not positive (-1, which engines read as "no limit"; 0), or whose token count
   is a whole number below 0 ("eval_count -5 is negative"). Whether the first kind of
   generation ran into its budget cannot be told; the second was not generated under the
   budget of the suite at all; the third carries a count no engine gave. grade_one answers "damaged row: ...", and score() does not score
   the cell (the command line lists it with the cells that could not be scored). A budget that
   is not positive is never compared with the token count as a cap, and the budget of the test
   never stands in for it (named_budget, stop_kind). The same rule, in the same words, as in the
   other four checkers of bench/v2 (damaged below).

2. A finished answer is graded by the benchmark's coding grader (bench/grader.py, grade_one),
   used unchanged; everything task-specific lives in the tests file:

     python    the model's code block is imported as a module and the test's hidden `asserts` run
               against it: a table of hidden cases (edge cases included), where the prompt states a
               complexity a scale case under a CPU-time limit, and for the class tasks replayed
               call scripts. Lists and tuples are the same rendering of a sequence.
     sqlite    the model's single SELECT must return the expected rows on EVERY fixture: `setup` /
               `expected` plus `more_cases` (NULL values, empty tables, ties, the trap of each task).
     stdio     the model's program is run once per case; its output is compared token by token.
     project   the files the model returns replace their originals in `files`; the hidden
               `test_code` then exercises the documented behaviour of the package.

   What the grader does before any of that (grader.answer_text, grader.answer_candidates):
   everything up to the last closing reasoning tag is cut away, so drafts in the chain of thought
   are neither graded nor searched; a response with nothing after its reasoning has delivered no
   answer and fails; and ONE block of the answer is run - the last block that is a version of the
   solution (for a python test: that defines what the hidden cases call; for sqlite: that is a
   query; for stdio: that is a complete program) - so a correct draft does not rescue a different
   final version, while a usage example after the solution does no harm. Nothing is ever decided
   by looking for a word in the text.

   Without bench/grader.py and the modules it imports (bench/scoring.py, bench/response_norm.py)
   grade_one still fails unfinished and empty generations as above and raises BenchModulesMissing
   for anything else - it never guesses a verdict.

Usage as a script (needs the benchmark modules; a cell is scored by scoring.score_cell: the pass
fraction over its k samples):

    python checker.py results_coding.jsonl                        # tests.json next to this file (the live set)
    python checker.py tests_public.json results.jsonl [scored.csv]   # rows generated from the public set

A model gets a mean only for a COMPLETE run: every test attempted, every cell scored, the same
number of samples in every cell. Anything less is printed as INCOMPLETE, without a mean. A
complete run whose cells hold another number of samples than the tests file asks for
(samples_per_cell) keeps its mean and says both numbers next to "complete". Rows that name another
token budget than the tests file gives (meta.num_predict against budget_tokens) are scored as
they stand and listed.

Rows of another instance set. The runners copy the seed entry of the tests file they read into
every row (meta.tests_seed: the public seed, or "live-<12 hex digits>" - a fingerprint of the
content of a live set). A results file that holds rows stamped with ANOTHER entry than the tests
file is refused as a whole: nothing is scored, the message says how many rows of which set were
refused, exit code 1. Rows without a stamp are scored as they stand (bench/v2/aggregate.py does
not score such rows).

Exit code: 0; 1 when something could not be scored - a cell that mixes rows with and without a
sample index or holds a damaged row, or rows that were generated from another instance set than
the tests file; 2 for wrong arguments, a tests or results file that cannot be read or is not what
it should be (the message says which line), or missing benchmark modules.
"""
import json
import os
import re
import sys

sys.dont_write_bytecode = True            # importing the benchmark modules must not write into their directory
HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.environ.get("LLM_BENCH_DIR") or os.path.normpath(os.path.join(HERE, "..", ".."))

# bench/grader.py and what it imports (scoring.py, response_norm.py) - read-only. Looked for in
# BENCH and nowhere else: a stranger module that happens to be called "grader" somewhere on
# sys.path is not it.
grader = scoring = None
_NOT_THERE = "no grader.py and scoring.py in that folder"
if all(os.path.isfile(os.path.join(BENCH, name)) for name in ("grader.py", "scoring.py")):
    if BENCH not in sys.path:
        sys.path.insert(0, BENCH)
    try:
        import grader   # noqa: E402
        import scoring  # noqa: E402
        _NOT_THERE = ""
    except ImportError as _e:               # a module grader.py itself imports is missing
        grader = scoring = None
        _NOT_THERE = "%s: %s" % (type(_e).__name__, _e)

GROUPS = ("algorithmic", "bugfix-project", "spec-module")
NO_ANSWER = "no answer (transport failure or empty response)"      # a sample scoring.score_cell does not grade


class BenchModulesMissing(RuntimeError):
    """A finished answer cannot be graded without bench/grader.py and the modules it imports."""


def _need_bench():
    if grader is None:
        raise BenchModulesMissing(
            "grading a finished answer needs the benchmark's grader.py and the modules it imports (scoring.py, "
            "response_norm.py) in %s - %s. Set LLM_BENCH_DIR to the folder that holds them. Unfinished and empty "
            "generations are failed without them." % (BENCH, _NOT_THERE))


# ---- unfinished generations: the same verdict with and without the benchmark modules -----------
STOP_WORDING = {"cap": "cut at the token cap",
                "length": "the engine stopped it with done_reason length",
                "aborted": "the engine aborted the generation"}


BUDGET_KEYS = ("num_predict", "n_predict", "max_tokens")
# No count of tokens and no token budget is this large. A number of 10**12 or more, in either
# direction, is not read as one: JSON can carry an integer of 400 digits, and "float(...) <= 0" in
# damaged() would stop on it with an OverflowError - the command line would end in a traceback
# instead of naming a damaged row (found by the review of 2026-12-08). damaged() names such a
# number "not a whole number", like every other value it cannot read as a count; text is held to
# 12 digits for the same reason. The bound and its wording are those of bench/v2/longctx_code/checker.py.
COUNT_LIMIT = 10 ** 12


def as_budget(v):
    """`v` read as a token budget: a POSITIVE whole number below COUNT_LIMIT - an int, a float
    without a fraction, or digits written as text - as an int. None for everything else: -1 ("no
    limit"), 0, 900.5, "32k", true, a list, 10**400. The same reading of "whole number" as
    damaged()."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, float):
        if v != v or abs(v) >= COUNT_LIMIT or v != int(v):
            return None
    elif isinstance(v, int):
        if abs(v) >= COUNT_LIMIT:
            return None
    elif not (isinstance(v, str) and re.fullmatch(r"\s*[-+]?\d{1,12}\s*", v, re.ASCII)):
        return None
    n = int(v)
    return n if n > 0 else None


def names_budget(row):
    """True when `row` says anything at all about its token budget: one of meta.num_predict,
    n_predict, max_tokens is there - whether or not the value can be used as a budget."""
    meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
    return any(meta.get(key) is not None for key in BUDGET_KEYS)


def named_budget(row):
    """The token budget `row` says it was generated under - meta.num_predict, else n_predict, else
    max_tokens - as a positive whole number, or None. None means one of two things: the row names
    no budget (names_budget is false), or one of the three fields holds something that is no
    budget - a number that is not positive (-1, 0) or not whole, text that is no number. The
    second kind of row is a damaged row (damaged): what it names is never used as a cap, and
    neither another of its fields nor the budget of the test stands in for it (stop_kind)."""
    meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
    found = None
    for key in BUDGET_KEYS:
        if meta.get(key) is None:
            continue
        budget = as_budget(meta[key])
        if budget is None:
            return None
        if found is None:
            found = budget
    return found


# The engine's stop reason, as the reasoning and text checkers of bench/v2 read it: the first of
# these fields that holds something, on the row or in its meta. Ollama writes done_reason; an
# OpenAI-compatible server finish_reason; llama.cpp's native endpoint stop_type ("limit").
_REASON_KEYS = ("done_reason", "finish_reason", "stop_type", "stop_reason")
_LENGTH_REASONS = ("length", "max_tokens", "limit")


def stop_field(row):
    """(field, value) of the stop reason the engine reported - the value in lower case - or
    ("", "") when the row records none."""
    if not isinstance(row, dict):
        return "", ""
    meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
    for key in _REASON_KEYS:
        for src in (row, meta):
            v = src.get(key)
            if v is not None and str(v).strip():
                return key, str(v).strip().lower()
    return "", ""


def stop_reason(row):
    """The stop reason the engine reported, lower-case, or "" when the row records none."""
    return stop_field(row)[1]


def damaged(row):
    """None, or what is wrong with the row's token count or recorded budget: a value that is there and
    that int() does not read as a whole number ("48,000", "48000.0" as a string, 48000.5, "abc", a
    list, true). Whether such a generation ran into its budget cannot be told, so the row is not
    graded as a finished generation: grade_one fails it by name and score() lists its cell as an
    error. ("48000" as a string and 48000.0 as a number are whole numbers.) A recorded budget that
    is a whole number but not positive - meta.num_predict / n_predict / max_tokens of -1 ("no
    limit"), 0, "-1", -1.0 - is damaged in the same way and named "... is not a positive budget":
    the row was not generated under the budget of the suite, so it is not graded as a finished
    answer, its value is never compared with eval_count as a cap, and the budget of the test does
    not stand in for it. A number of COUNT_LIMIT (10**12) or more, in either direction, is no
    count of tokens and is named "not a whole number" as well: the line below that tests for a
    positive budget converts to a float, and an integer of 400 digits would end it with an
    OverflowError instead of an answer. Text is a whole number when it holds the digits 0-9 -
    at most 12 of them - with an optional sign and blanks around them, and nothing else. A
    token count that is a whole number below 0 (-1, -5, "-5", -1.0) is damaged as well and named
    "eval_count ... is negative": no generation produces fewer than no tokens, so the number is
    not what the engine counted (0 stays a count: an empty reply, or one the engine aborted). The
    function answers for every value a JSON document can hold and raises on none. It is the
    one of the other four checkers of bench/v2 - the same statements, with the line that
    fetches meta spelled out here, where the reasoning and text checkers call their helper
    _meta - and gives the same answer as they do on every row; bench/scoring.py skips such a
    count and reads the row as finished."""
    if not isinstance(row, dict):
        return None

    def whole(v):
        if v is None or isinstance(v, bool):
            return v is None
        if isinstance(v, int):
            return abs(v) < COUNT_LIMIT
        if isinstance(v, float):
            return v == v and abs(v) < COUNT_LIMIT and v == int(v)
        return isinstance(v, str) and re.fullmatch(r"\s*[-+]?\d{1,12}\s*", v, re.ASCII) is not None
    if not whole(row.get("eval_count")):
        return "eval_count %r is not a whole number" % (row.get("eval_count"),)
    if row.get("eval_count") is not None and float(row.get("eval_count")) < 0:
        return "eval_count %r is negative" % (row.get("eval_count"),)
    meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
    for key in ("num_predict", "n_predict", "max_tokens"):
        if not whole(meta.get(key)):
            return "meta.%s %r is not a whole number" % (key, meta.get(key))
        if meta.get(key) is not None and float(meta.get(key)) <= 0:
            return "meta.%s %r is not a positive budget" % (key, meta.get(key))
    return None


def stop_kind(row, test=None, response=None):
    """Why the generation behind `row` did not finish by itself: "cap", "length" or "aborted" -
    or None when it finished, or when no row is given.

    Written out here so that it does not depend on bench/scoring.py. On rows that NAME their
    budget (meta.num_predict / n_predict / max_tokens) and carry the engine's stop reason as
    done_reason "length" it is the reading of scoring.stop_kind; selftest.py compares the two on
    such rows. On other rows the two differ: a row that names no budget is held here to the
    budget of the test, `budget_tokens`, while scoring.py falls back on the budgets of the corpus
    tiers and, for a retry row, on num_ctx - neither of which a v2 row carries; and scoring.py
    reads done_reason "length" only, not the other fields and values of stop_reason.
    A budget is a positive whole number. A row that names something else as its budget (-1, 0,
    "32k": a damaged row, which grade_one fails by name before it asks this function) has no cap
    here: its value is not compared with eval_count, and the budget of the test is not taken in
    its place - "cap" is never the answer for such a row. (Until 2026-12-08 a recorded budget of
    -1 was used as the cap, and every such row read as cut at the cap: 0 >= -1.)
      cap      eval_count reached the budget
      length   the engine's stop reason (stop_reason: done_reason, finish_reason, stop_type or
               stop_reason, on the row or in its meta) is "length", "max_tokens" or "limit"
      aborted  the row holds text, no positive token count and no stop reason
    """
    if not row:
        return None
    cap = named_budget(row)
    if cap is None and test and not names_budget(row):
        cap = as_budget(test.get("budget_tokens"))
    if cap is not None and cap > 0:
        try:
            if int(row.get("eval_count") or 0) >= cap:
                return "cap"
        except (TypeError, ValueError, OverflowError):
            pass
    reason = stop_reason(row)
    if reason in _LENGTH_REASONS:
        return "length"
    text = row.get("response") if isinstance(row.get("response"), str) else response
    if (row.get("ok_http") is not False and isinstance(text, str) and text.strip()
            and not text.startswith("ERROR:") and reason == ""):
        count = row.get("eval_count")
        if count is None:
            return "aborted"
        try:
            if int(count) <= 0:
                return "aborted"
        except (TypeError, ValueError, OverflowError):
            pass
    return None


def unfinished(row, test=None, response=None):
    """"unfinished: <which of the three>" for a generation that did not finish by itself, else "".
    For a length stop the reason names the field and the value the row carries: "done_reason
    length" for a row of the v2 runners, "finish_reason length" or "done_reason max_tokens" for
    a row that spells it the other way."""
    kind = stop_kind(row, test, response)
    if kind == "length":
        return "unfinished: the engine stopped it with %s %s" % stop_field(row)
    return "unfinished: " + STOP_WORDING[kind] if kind else ""


def grade_one(test, response, row=None):
    """(ok, reason) for one response to one test of this suite.

    `row` is the full JSONL record, or None when nothing is known about how the generation
    stopped. A damaged row fails by name; an unfinished generation fails before its text is
    looked at; a finished one is graded by bench/grader.py."""
    bad = damaged(row)
    if bad:
        return False, "damaged row: %s - whether the generation finished cannot be told" % bad
    why = unfinished(row, test, response)
    if why:
        return False, why
    if not isinstance(response, str) or not response.strip():
        return False, "empty response"
    _need_bench()
    return grader.grade_one(test, response, row)


# ---- command line ---------------------------------------------------------------------------------
class InputError(Exception):
    """A tests file or a results file the command line cannot use."""


def load_suite(path=None):
    """(the tests file as a dict, {test id: test}); default: tests.json next to this file.
    InputError when the file is not a tests file."""
    path = path or os.path.join(HERE, "tests.json")
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except OSError as e:
        raise InputError("the tests file %s cannot be read (%s)" % (path, e.strerror or e))
    except ValueError as e:
        raise InputError("the tests file %s is not JSON (%s)" % (path, e))
    if not isinstance(doc, dict) or not isinstance(doc.get("tests"), list) \
            or not all(isinstance(t, dict) and "id" in t for t in doc["tests"]):
        raise InputError("%s is not a tests file: it has no \"tests\" list of test definitions" % path)
    return doc, {t["id"]: t for t in doc["tests"]}


def load_tests(path=None):
    return load_suite(path)[1]


def read_rows(path):
    """The rows of a results file: one JSON object per line. InputError for anything else."""
    rows = []
    try:
        with open(path, encoding="utf-8-sig") as f:
            for n, line in enumerate(f, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    raise InputError("%s: line %d is not JSON" % (path, n))
                if not isinstance(row, dict):
                    raise InputError("%s: line %d is JSON but not an object; a row is one JSON object per line"
                                     % (path, n))
                rows.append(row)
    except OSError as e:
        raise InputError("the results file %s cannot be read (%s)" % (path, e.strerror or e))
    except UnicodeError as e:
        raise InputError("the results file %s is not UTF-8 text (%s)" % (path, e))
    return rows


def rows_of_another_set(doc, rows):
    """{label: count} of rows that say they were generated from ANOTHER instance set than `doc`.
    The v2 runners stamp the seed entry of the tests file they read into meta.tests_seed
    ("live-<12 hex digits>" for a live set - a fingerprint of its content -, the number for the
    public one). The two sets share their test ids, so a row graded against the wrong one would
    get a verdict that means nothing; and a live set that was generated again is another set."""
    want, ids, out = str(doc.get("seed")), set(t["id"] for t in doc["tests"]), {}
    for r in rows:
        meta = r.get("meta") if isinstance(r.get("meta"), dict) else {}
        have = meta.get("tests_seed")
        if have is not None and str(have) != want and r.get("test_id") in ids:
            out[str(have)] = out.get(str(have), 0) + 1
    return out


def score(tests, rows):
    """-> (cells, problems)
    cells     {model: {test id: scoring.score_cell(...) plus "failed": the reason of every scored
              sample that did not pass}} - the cell's own "reason" is that of its first PASSING
              sample, which says nothing about a cell that scored 1/3 or 2/3
    problems  [(model, test id, message)]: cells that cannot be scored - because they hold rows
              with a sample index next to rows without one, or a sample index that is not a whole
              number (scoring.MixedSamplesError: neither layout may silently win), or because one
              of their rows is damaged (damaged(): a file to repair, not a failed sample). Such a
              cell has no score."""
    _need_bench()
    by_cell = {}
    for r in rows:
        if r.get("test_id") in tests:
            by_cell.setdefault((r.get("model"), r["test_id"]), []).append(r)
    cells, problems = {}, []
    for (model, tid), rs in by_cell.items():
        verdicts = {}
        broken = [b for b in (damaged(r) for r in rs) if b]
        if broken:
            problems.append((model, tid, "a row of the cell is damaged (%s) - the file is damaged" % broken[0]))
            cells.setdefault(model, {})
            continue

        def grade(r, t=tests[tid], verdicts=verdicts):
            verdicts[id(r)] = grade_one(t, r.get("response", ""), r)
            return verdicts[id(r)]
        try:
            s = scoring.score_cell(rs, grade)
        except scoring.MixedSamplesError as e:
            problems.append((model, tid, str(e)))
            cells.setdefault(model, {})
            continue
        if s is None:
            continue
        # a sample score_cell did not hand to the grader holds no answer; if its generation did not
        # finish either (an empty reply at the token cap), the reason says that instead
        s["failed"] = [verdicts[id(r)][1] if id(r) in verdicts else unfinished(r, tests[tid]) or NO_ANSWER
                       for r in s["rows"] if not verdicts.get(id(r), (False,))[0]]
        cells.setdefault(model, {})[tid] = s
    return cells, problems


def samples_wanted(doc):
    """The number of samples per cell the tests file asks for (its "samples_per_cell"), or None
    when it names none."""
    n = doc.get("samples_per_cell")
    return n if isinstance(n, int) and not isinstance(n, bool) and n > 0 else None


def summarize(tests, res, unscored=0, wanted=None):
    """One model's cells -> {"mean", "groups", "attempted", "n", "k", "complete", "status"}.

    The mean is the mean pass fraction over ALL tests of the suite and exists only for a COMPLETE
    run: every test attempted (annulled tests apart), every cell scored, and the same number of
    samples in every cell. A run that stopped after 20 of 30 tasks has no comparable score -
    neither 20/20 nor 20/30 - and is reported as incomplete instead (the rule of master_table.py
    for the published tables). A group mean exists under the same condition.

    `wanted`: the samples per cell the tests file asks for (samples_wanted). A complete run with
    another number in every cell keeps its mean - it is the mean of the samples there are - and
    its status says both numbers."""
    ids = [i for i in tests if not tests[i].get("annulled")]
    got = [i for i in ids if i in res]
    ks = sorted(set(res[i]["k"] for i in got))
    why = []
    if unscored:
        why.append("%d cell(s) could not be scored" % unscored)
    if len(got) < len(ids):
        why.append("%d of %d tests attempted" % (len(got), len(ids)))
    if len(ks) > 1:
        why.append("cells hold %d to %d samples" % (ks[0], ks[-1]))
    complete = not why and bool(ids)

    status = "complete" if complete else "INCOMPLETE: " + "; ".join(why or ["no tests"])
    if complete and wanted and ks != [wanted]:
        status += "; %d sample(s) per cell, the tests file asks for %d" % (ks[0], wanted)

    def mean(sel):
        return sum(res[i]["frac"] for i in sel) / len(sel) if complete and sel else None
    return {"mean": mean(ids), "groups": [mean([i for i in ids if tests[i].get("group") == g]) for g in GROUPS],
            "attempted": len(got), "n": len(ids), "k": "/".join(map(str, ks)) or "-", "complete": complete,
            "status": status}


def other_budgets(tests, res):
    """{(budget the rows name, budget_tokens of the test): number of rows} over the scored rows of
    one model's cells that were generated under ANOTHER token budget than the tests file gives.
    Such a row is graded as it stands (unfinished when eval_count reached the budget the ROW
    names), but its answer had other room than the suite gives: with meta.num_predict 48000 and a
    test budget of 32000, an answer of 40,000 tokens counts as finished. The command line lists
    these rows instead of scoring them silently."""
    out = {}
    for tid, s in res.items():
        want = as_budget(tests[tid].get("budget_tokens"))
        for r in s["rows"]:
            have = named_budget(r)
            if have and want and have != want:
                out[(have, want)] = out.get((have, want), 0) + 1
    return out


def main(argv=None):
    """Exit code 0; 1 when something could not be scored; 2 for a usage error, a file that cannot
    be read or is not what it should be, or missing benchmark modules."""
    args = list(sys.argv[1:] if argv is None else argv)
    if any(a in ("-h", "--help") for a in args):
        print(__doc__)
        return 0
    if not 1 <= len(args) <= 3:
        print(__doc__)
        return 2
    tests_path = args.pop(0) if len(args) >= 2 and args[0].lower().endswith(".json") else None
    results_path = args.pop(0)
    csv_path = args.pop(0) if args else None
    try:
        doc, tests = load_suite(tests_path)
        rows = read_rows(results_path)
    except InputError as e:
        print("cannot score: %s" % e)
        return 2
    strangers = rows_of_another_set(doc, rows)
    if strangers:
        print("NOT SCORED: %s holds rows generated from another instance set than %s (seed entry %r): %s. The "
              "sets share their test ids; grade each results file with the tests file it was generated from."
              % (results_path, tests_path or "tests.json", doc.get("seed"),
                 ", ".join("%d row(s) of set %r" % (n, k) for k, n in sorted(strangers.items()))))
        return 1
    try:
        cells, problems = score(tests, rows)
    except BenchModulesMissing as e:
        print("cannot score: %s" % e)
        return 2
    ids = list(tests)
    bad = set((m, t) for m, t, _ in problems)
    print("suite %s, instance set %r, %d tests; scoring rules: protocol %s (bench/scoring.py)"
          % (doc.get("suite"), doc.get("set", doc.get("seed")), len(ids), scoring.PROTOCOL_VERSION))
    annulled = [i for i in ids if tests[i].get("annulled")]
    if annulled:
        print("annulled, in no mean and no count: " + ", ".join(annulled))
    width = max([len(str(m)) for m in cells] + [5]) + 2
    print("model".ljust(width) + "".join(i.split("_")[0].rjust(5) for i in ids)
          + "   mean" + "".join(g[:6].rjust(8) for g in GROUPS) + "    k  status")
    out = ["model," + ",".join(ids) + ",mean," + ",".join(GROUPS) + ",samples,attempted,complete,rows_under_another_budget"]

    def shown(x, fmt, missing):
        return fmt % x if x is not None else missing
    budgets = {}
    for model in sorted(cells, key=str):
        res = cells[model]
        info = summarize(tests, res, sum(1 for m, _ in bad if m == model), samples_wanted(doc))
        other = other_budgets(tests, res)
        if other:
            budgets[model] = other
        print(str(model).ljust(width)
              + "".join(("?" if (model, i) in bad else "%.2f" % res[i]["frac"] if i in res else "-").rjust(5) for i in ids)
              + shown(info["mean"], "  %5.3f", "      -") + "".join(shown(g, "%8.3f", "       -") for g in info["groups"])
              + info["k"].rjust(5) + "  " + info["status"]
              + ("; %d row(s) under ANOTHER TOKEN BUDGET, see below" % sum(other.values()) if other else ""))
        out.append(",".join([str(model)]
                            + ["?" if (model, i) in bad else "%.4f" % res[i]["frac"] if i in res else "" for i in ids]
                            + [shown(info["mean"], "%.4f", "")] + [shown(g, "%.4f", "") for g in info["groups"]]
                            + [info["k"], "%d/%d" % (info["attempted"], info["n"]), "yes" if info["complete"] else "no",
                               str(sum(other.values()))]))
    listed = [(m, i) for m in sorted(cells, key=str) for i in ids if i in cells[m] and cells[m][i]["frac"] < 1]
    if listed:
        print("\n--- cells below 1.00: why each lost sample failed ---")
    for model, tid in listed:
        s = cells[model][tid]
        print("  %s %s %.2f: %d of %d samples failed: %s"
              % (model, tid, s["frac"], len(s["failed"]), s["k"], " | ".join(r[:160] for r in dict.fromkeys(s["failed"]))))
    if budgets:
        print("\n--- rows generated under another token budget than the tests file gives (graded as they stand; "
              "not comparable with a run under the suite's budget) ---")
        for model in sorted(budgets, key=str):
            for (have, want), n in sorted(budgets[model].items()):
                print("  %s: %d scored row(s) name a budget of %d tokens; the tests file gives %d"
                      % (model, n, have, want))
    if problems:
        print("\n--- cells that could NOT be scored (shown as ? above; in no mean) ---")
        for model, tid, message in problems:
            print("  %s %s: %s" % (model, tid, message))
    if csv_path:
        with open(csv_path, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(out) + "\n")
        print("\nwrote " + csv_path)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
