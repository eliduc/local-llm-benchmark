#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Checker of the long-context code suite (Benchmark v2.0 task set).

    grade_one(test, response, row=None) -> (ok, reason)

One entry point for both verify types of this suite, with the signature every v2 checker shares.
The suite must be scored through THIS function: bench/grader.py alone does not know exact_int and
applies neither the rule for unfinished generations nor the bug-fix rule below.

An unfinished generation fails - always (third external review, 2026-12-06). When `row` says
that the generation did not finish by itself, the verdict is FAIL whatever the text holds, and
the reason names which of the three it was (stop_kind below):
    "unfinished: cut at the token cap"                       eval_count reached the budget
    "unfinished: the engine stopped it with done_reason length"
    "unfinished: the engine aborted the generation"          text, but no token count and no stop
                                                             reason that says it finished ("stop")
The engine's stop reason is read as the reasoning and text checkers read it (stop_reason): the
row's done_reason, finish_reason, stop_type or stop_reason, each on the row or in its meta; the
values "length", "max_tokens" and "limit" are a length stop, and the reason then names the field
and the value the row carries ("... with finish_reason length").
A model that does not stop is not rescued by an answer it wrote on the way: an `ANSWER:` line
followed by a re-check that runs into the cap, a code block followed by a loop. (Until this rule
such a row passed here when its reasoning was closed, and failed in v2/reasoning.) The rule is
written out in this file and needs no other module: the same row gets the same verdict and the
same reason when the checker is used without bench/scoring.py. `row=None` means "nothing is
known about the stop" and the text is graded as a finished answer.

A DAMAGED row fails by name before that question is asked: a row whose token count (eval_count)
or recorded budget (meta.num_predict / n_predict / max_tokens) is there and is not a whole number
("48,000", "abc", 900.5, a list), or whose recorded budget is a whole number that is not positive
(-1 for "no limit", 0, "-1", -1.0): that row was not generated under the suite's budget; or whose
token count is a whole number below 0 ("eval_count -5 is negative": a count no engine gave). Whether
such a generation ran into its budget cannot be told; grade_one answers "damaged row: ...", and
score() does not score the cell (the command line lists it with the cells that could not be
scored). A budget is a positive whole number everywhere in this file (as_budget): what a damaged
row records is never compared with eval_count as a cap, and the budget of the test never stands in
for it (named_budget, stop_kind). The same rule, in the same words, as in the other four checkers
of bench/v2 (damaged below). (Until 2026-12-08 a recorded budget of -1 was used as the cap here,
and every such row read as cut at the cap - 0 >= -1 -, while the reasoning and text checkers
graded the same row under the budget of the test; fourth external review, finding 3.4.)

What needs bench/grader.py: grading a FINISHED answer. Its reasoning is cut away with
grader.answer_text() and code is run with grader.run_python(). Without that module and the ones
it imports (bench/scoring.py, bench/response_norm.py) grade_one still fails unfinished and empty
generations as above and raises BenchModulesMissing for anything else - it never guesses a verdict.

  python      the answer is code (a corrected function or a new function). The code is appended
              to the test's preamble - the whole code base - and the hidden cases run against it.
              ONE piece of code is run per answer (answer_code below) - the rule of the benchmark
              grader, "one answer, not a best-of over blocks", with this suite's notion of what a
              version of the solution is:
                * implement tasks: a block that defines the new function. The LAST such block
                  is the answer; a correct draft does not rescue a different final version.
                * bug-fix tasks: a block that REWRITES a name of the code base, i.e. binds it
                  to something else than the listing does. If the blocks of a reply rewrite
                  more than one name, they are applied TOGETHER and graded as one answer - a
                  reply that offers a rewrite of three different functions "in case it is one
                  of these" is not graded one block at a time. If they rewrite one name, the
                  LAST block that does is the answer.
                * A block that only restates code of the listing unchanged (the old function
                  quoted next to its fix, a caller shown for context) is not a version; nor is
                  an outline; nor a usage example, a test, printed output. An outline is a
                  definition with a body of placeholders only (`pass`, `...`, a docstring, `raise
                  NotImplementedError` - what bench/grader.py calls an outline) or with an
                  ELISION in its body: a `...` statement anywhere in it, or a comment that
                  BEGINS with an ellipsis (`# ...`, `# ... unchanged`, `# [...]`) on one of its
                  lines or below its last statement. Dots at the end of a comment or inside a
                  string are no elision: `return n  # at least one...` is a line of a complete
                  function.
                * A block Python cannot parse is still a version when it defines the name at
                  column 0 and elides nothing: a final version with a syntax error is the final
                  version, and fails as one. Such text elides code where an ellipsis stands in
                  the place of code: a line that begins with one, `def name(...)`, a body that
                  begins with one on the line of its colon (`def name(code): ... as above`), or
                  a comment that begins with one.
                * No block is a version (the function was renamed, there is no fence at all):
                  the one block grader.answer_candidates() names for such an answer - the last
                  block tagged as Python, else the last block, else the whole text. (Text
                  without a fence that Python cannot read and that holds no def or class line
                  is prose: "no code block".)
              One run may take PY_TIMEOUT seconds (a correct answer needs well under one).
              Presentation that bench/grader.py does not read is normalised first: ~~~ fences, a
              fence line with attributes (```python title="x.py"), a `from __future__` line (the
              code is appended to the listing), a bare "python" line in front of unfenced code.
  exact_int   the answer is one integer (trace questions). Judged here.

What "the answer" is, for exact_int:
  * Reasoning is not the answer. Everything up to the last closing reasoning tag is cut away by
    grader.answer_text(), the same rule the coding grader applies, so a number that appears only
    in the chain of thought can neither pass nor fail a cell.
  * The prompt asks for a last line `ANSWER: <integer>`. The answer line is the LAST line that
    STARTS with that marker (after markdown decoration) and carries a number - a model may
    correct itself, but a remark further down that merely contains the words "the answer is"
    is a remark, not the answer line. Accepted renderings of the line: any case, bold / code /
    quote / heading / list decoration, `=` or `is` instead of the colon, "Final answer", the
    value on the following line, a unit or full stop after the value, kept angle brackets,
    \\boxed{...}.
  * How an integer may be written (_to_int): plain digits, or digits grouped in threes by ONE
    kind of separator that cannot be a decimal point in an English text - comma, space,
    underscore, apostrophe (11,297 / 11 297 / 11_297 / 11'297). A DOT IS ALWAYS A DECIMAL POINT,
    never a thousands separator: 11.297 is the decimal eleven point three, not 11297, and a
    line whose value is a decimal fails. A decimal whose digits after the point are all zero
    is the integer in front of the point (4473.0 is 4473 - and 16.000 is sixteen, not sixteen
    thousand); it is taken for the value only when the line holds no integer written as one.
  * The line must give ONE value. With an equals sign the value is the side that is a single
    number ("ANSWER: 11550 + 5198 = 16748", "ANSWER: f(12) = 4473", "ANSWER: 16748 cents =
    167.48 EUR"). A remark in parentheses is a remark ("ANSWER: 16748 (7 racks)") unless it
    offers an alternative ("(or 11550 if ...)"). A line that names several different integers -
    "16748 or 11550", "16748, 11550", "16748 - 1" - is not an answer and fails, whichever of
    them is right; so does a line that joins its integer to a decimal with "or" / "otherwise"
    ("16748 or 167.5"). Dates, quoted strings and codes like "QS-4821" are not counted as values.
  * A value joined to ANOTHER line by a hedge word is half of two: a line that ends in "or",
    "or else", "alternatively" or "otherwise" ("ANSWER: 16748 or" - the alternative follows) or
    begins with "or", "alternatively", "otherwise" or "else" ("Or 16748.") gives no answer.
  * A line that says what the answer is NOT gives no answer: its value right behind "not",
    "n't", "never" or "cannot" ("ANSWER: not 16748", "it cannot be 16748"). A negation in front
    of another number denies that one ("16748 cents, not 167.48 EUR" gives 16748).
  * A value given as an approximation or as a bound is not the value (_approximates): a word or
    sign of approximation, or of an inequality, right in front of the number - "approximately
    16748", "about", "around", "roughly", "circa", "nearly", "~16748", the almost-equal signs,
    "\\approx", "at least 16748", "more than", "up to", "> 16748", ">=" - or right behind it -
    "16748 or so", "16748-ish", "16748+", "16748 or more", "give or take", and at the end of
    the clause "16748 approximately", "16748 (approx.)", "16748, roughly". A colon, an equals
    sign, a comma, a dash or an opening bracket may stand between the word and the number
    ("approximately: 16748", "about - 16748", "approximately (16748)"), and markup does not hide
    the word ("<b>approximately 16748</b>"). The word may also end the line above the value
    ("ANSWER: approximately" / "16748", "It comes to about" / "16748"). In front of ANOTHER number
    it qualifies that number: "16748 cents (about 167.48 EUR)" and "16748, roughly a third of the
    total" give 16748. A word of doubt is no approximation: "probably 16748" gives 16748.
    (Until 2026-12-08 all of these read as 16748; fourth external review, 3.7.2.)
  * What is NOT an approximation or a bound, and gives 16748: a markup tag around the value
    ("<b>16748</b>", "<answer>16748</answer>" - the bracket that closes a tag is no "greater
    than"); an arrow ("-> 16748", "=> 16748", "|> 16748", also "ANSWER => 16748"); over, under,
    above and below unless the number stands right behind them ("as shown above: 16748" and
    "carried over = 16748" are exact, "above 16748" is a bound); an inequality sign with a number
    right in front of it, which compares two numbers ("16748 (4400 <= 16748)"). (The first form of
    the rule failed all of these; found by the review of that work, 2026-12-08.)
  * Only when no line starts with the marker: the marker inside a sentence ("So the answer is
    16748."), then a \\boxed value (the last one), then the last line of the reply. The rules
    above hold for these fallbacks too. The text after an in-sentence marker is read like an
    answer line. A boxed line fails when it boxes two different values or when it holds several
    values and a hedge word ("\\boxed{15545} or \\boxed{16748}", "\\boxed{16748} or 15545"). The
    last line fails in the same case ("So the total is 15545 or 16748.", "15545, alternatively
    16748", "16.748 or 16748"), whichever value is right; a last line that shows its working
    without such a word ("base 11550 plus 5198 gives 16748", "15545, no wait, 16748") is read as
    the number it ends on - unless that number is denied ("15545, not 16748"). A boxed line or
    a last line also fails when the line of text above it ends in one of the joining words
    ("15545 or" / "16748"). Hedge words: or, either, alternatively, otherwise, else.
  * There is no search through the text for the expected value, anywhere.

Usage as a script (needs the benchmark modules; cells are scored by scoring.score_cell):

    python checker.py tests.json results.jsonl                   # the live set
    python checker.py tests_public.json results.jsonl            # rows generated from the public set
    python checker.py --prompt-tokens tests.json results.jsonl   # engine prompt token counts next to the estimates

The two files may be given in either order: the results file is the one that ends in .jsonl
(since 2026-12-11, as in the coding, reasoning and text checkers).

A model gets a mean only for a COMPLETE run: every test attempted, every cell scored, the same
number of samples in every cell. How many samples a cell should hold is not checked unless the
tests file names "samples_per_cell" (the files of this suite do not): then a complete run with
another number says both next to "complete". Rows that name another token budget than the tests
file gives (meta.num_predict against budget_tokens) are scored as they stand and listed.

Rows of another instance set. The runners copy the seed entry of the tests file they read into
every row (meta.tests_seed: the public seed, or "live-<12 hex digits>" - a fingerprint of the
content of a live set). A results file that holds rows stamped with ANOTHER entry than the tests
file is refused as a whole: nothing is scored, the message says how many rows of which set were
refused, exit code 1. Rows without a stamp are scored as they stand (bench/v2/aggregate.py does
not score such rows).

Exit code - one scheme in the four checkers of coding, long context, reasoning and text (since
2026-12-11, external audit 4.3.i; until then this file said 1 for a cell that could not be scored
and 2 for a file that could not be read, where the reasoning and text checkers said 3 and 1):
  0  every cell was scored (a run may still be INCOMPLETE - that is said on its line);
  1  nothing was scored: a tests or results file that cannot be read or is not what it should be
     (the message says which line), rows generated from another instance set than the tests file
     given, or missing benchmark modules;
  2  the command line is wrong;
  3  a cell of a test that is not annulled could not be scored - it mixes rows with and without a
     sample index, holds a damaged row, or a row whose meta is not an object; it is shown as ?
     and is in no mean.
"""
import ast
import functools
import html
import io
import json
import os
import re
import sys
import tokenize

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.environ.get("LLM_BENCH_DIR") or os.path.normpath(os.path.join(HERE, "..", ".."))
sys.dont_write_bytecode = True            # importing the benchmark modules must not write into their directory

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


class BenchModulesMissing(RuntimeError):
    """A finished answer cannot be graded without bench/grader.py and the modules it imports."""


def _need_bench():
    if grader is None:
        raise BenchModulesMissing(
            "grading a finished answer needs the benchmark's grader.py and the modules it imports (scoring.py, "
            "response_norm.py) in %s - %s. Set LLM_BENCH_DIR to the folder that holds them. Unfinished and empty "
            "generations are failed without them." % (BENCH, _NOT_THERE))


# =============================================================================================
# unfinished generations - the same verdict with and without the benchmark modules
# =============================================================================================
STOP_WORDING = {"cap": "cut at the token cap",
                "length": "the engine stopped it with done_reason length",
                "aborted": "the engine aborted the generation"}


BUDGET_KEYS = ("num_predict", "n_predict", "max_tokens")
# What a row records as a token count or as a budget is below this in magnitude. A number of this
# size or more is no count of tokens - no runner writes one -, and a whole number too large for a
# float (JSON can carry an integer of 400 digits) would stop damaged() with an OverflowError at
# "float(...) <= 0": damaged() names it "not a whole number", like every other value it cannot
# read as a count. (Found by the review of 2026-12-08; text is held to 12 digits for the same
# reason - int() refuses a string of more than 4,300 digits.)
COUNT_LIMIT = 10 ** 12


def as_budget(v):
    """`v` read as a token budget: a POSITIVE whole number below COUNT_LIMIT - an int, a float
    without a fraction, or digits written as text - as an int. None for everything else: -1 ("no
    limit"), 0, 900.5, "16k", true, a list, 10**400. "Whole number" is read as damaged() reads it."""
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
    "16k": a damaged row, which grade_one fails by name before it asks this function) has no cap
    here: its value is not compared with eval_count, and the budget of the test is not taken in
    its place - "cap" is never the answer for such a row. (Until 2026-12-08 a recorded budget of
    -1 was used as the cap, and every such row read as cut at the cap: 0 >= -1.)
      cap      eval_count reached the budget
      length   the engine's stop reason (stop_reason: done_reason, finish_reason, stop_type or
               stop_reason, on the row or in its meta) is "length", "max_tokens" or "limit"
      aborted  the row holds text, no positive token count and no stop reason that says the
               generation ended by itself ("stop"; until 2026-12-11 only a row with no stop reason
               at all - the repair of bench/scoring.py is_aborted after the external audit, 6.3)
    A row that records a transport failure (ok_http false, or a text "ERROR: ...") holds no
    generation and has no stop kind: None, whatever its token count or stop reason says (since
    2026-12-11, external audit 4.3.c and 6.3 - bench/v2/aggregate.py counted such a sample as "no
    answer" AND as an unfinished generation). The same in the four checkers of coding, long
    context, reasoning and text.
    """
    if not isinstance(row, dict) or not row or transport_failure(row, response):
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
    if isinstance(text, str) and text.strip() and reason != "stop":
        count = row.get("eval_count")
        if count is None:
            return "aborted"
        try:
            if int(count) <= 0:
                return "aborted"
        except (TypeError, ValueError, OverflowError):
            pass
    return None


def transport_failure(row, response=None):
    """The row records a request that got no generation: ok_http false, or a text the runner wrote
    as "ERROR: ..." (the row's response; `response` where the row holds none). The reading of
    bench/scoring.py stop_kind and bench/v2/aggregate.py is_usable; the same in the four checkers of
    coding, long context, reasoning and text (external audit 2026-12-11, 4.3.c and 6.3)."""
    if not isinstance(row, dict):
        return False
    if row.get("ok_http") is False:
        return True
    text = row.get("response") if isinstance(row.get("response"), str) else response
    return isinstance(text, str) and text.startswith("ERROR:")


def unfinished(row, test=None, response=None):
    """"unfinished: <which of the three>" for a generation that did not finish by itself, else "".
    For a length stop the reason names the field and the value the row carries: "done_reason
    length" for a row of the v2 runners, "finish_reason length" or "done_reason max_tokens" for
    a row that spells it the other way."""
    kind = stop_kind(row, test, response)
    if kind == "length":
        return "unfinished: the engine stopped it with %s %s" % stop_field(row)
    return "unfinished: " + STOP_WORDING[kind] if kind else ""


# =============================================================================================
# exact_int
# =============================================================================================
_FENCE = re.compile(r"^\s*(```|~~~)")
# the marker itself: "ANSWER:", "Answer =", "Final answer is", "Answer (in cents):" - never "is not"
_MARK = re.compile(r"\b(?:final\s+)?answer\s*(?:\([^()]*\)\s*)?(?:is\b(?!\s+not\b)\s*[:=]?|[:=])\s*", re.I)
_BOXED = re.compile(r"\\boxed\s*\{\s*(?:\\text\s*\{)?([^{}]*)\}")
_NUMBER = re.compile(r"(?<![\w.])[-+\u2212]?\d[\d.,_'\u00a0\u202f]*")
_NUMBER_SPACED = re.compile(r"(?<![\w.])[-+\u2212]?\d{1,3}(?: \d{3})+(?![\d.,])")
_QUOTED = re.compile(r'"[^"\n]*"')
_PAREN = re.compile(r"\([^()]*\)")
_DATE = re.compile(r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)")
_CODE = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]{1,8}-\d+")                 # QS-4821, L-550: identifiers, not values
_HEDGE = re.compile(r"\b(?:or|alternatively|otherwise|else|either)\b", re.I)
# a hedge word a line BEGINS or ENDS with joins it to an alternative that stands on another line:
# "16748 or" / "Or 16748." / "Otherwise 16748". ("else" only at the start: "16748 and nothing else")
_HEDGE_AT_START = re.compile(r"\A\W*(?:or|alternatively|otherwise|else)\b", re.I)
_HEDGE_AT_END = re.compile(r"\b(?:or(?:\s+else)?|alternatively|otherwise)\W*\Z", re.I)
# a word that denies the number right behind it: "not 16748", "isn't 16748", "cannot be 16748"
_NEGATION = re.compile(r"(?:\bnot|n['’]t|\bnever|\bcannot)\s+(?:(?:be|equal|to|exactly|quite)\s+)*(?=[-+−]?\d)",
                       re.I)
_PAIRS = {"<": ">", "(": ")", "[": "]", "{": "}", '"': '"', "'": "'"}
# "Alternative answer: 5" names an answer the reply does NOT give
_NOT_THE_ANSWER = frozenset(("alternative", "alternate", "another", "other", "possible", "wrong", "incorrect",
                             "previous", "earlier", "initial", "naive", "tentative"))
# A value given as an APPROXIMATION or as a BOUND is not the value: "approximately 16748", "~16748",
# "about 16748", "at least 16748", "> 16748", "16748 or so", "16748 (approx.)". The word or sign has
# to stand at the value itself - right in front of its number, or right behind it at the end of the
# clause; in front of ANOTHER number it qualifies that one ("16748 cents (about 167.48 EUR)" and
# "16748, roughly a third of the total" give 16748). Fourth external review (2026-12-08), 3.7.2:
# the reader of the published reasoning tables let "approximately 96" pass; this one did too.
# What must NOT count (the review of that repair, 2026-12-08, found exact answers failed here):
# markup around an exact value - "<b>16748</b>", "<answer>16748</answer>": the ">" that closes a tag
# is no "greater than" (_TAG takes tags away before the search); the words over / under / above /
# below when they do not govern the number ("as shown above: 16748", "carried over = 16748" - they
# count only with the number right behind them: "above 16748"); the pipe arrow "|> 16748"; and an
# inequality between TWO numbers ("16748 (4400 <= 16748)" compares, it does not bound the answer).
_APPROX_WORDS = (r"approximately|approximatly|aproximately|approx\.?|appr\.|aprox\.?|about|around|roughly|circa|ca\."
                 r"|nearly|almost|near|close[ \t]+to"
                 r"|approximate(?:[ \t]+(?:value|total|result|answer|figure|amount|sum))?(?:[ \t]+(?:is|of))?"
                 r"|in[ \t]+the[ \t]+(?:region|neighbou?rhood|ballpark|range|vicinity)[ \t]+of"
                 r"|(?:on|of)[ \t]+the[ \t]+order[ \t]+of"
                 r"|something[ \t]+like|somewhere[ \t]+(?:around|near|about)|more[ \t]+or[ \t]+less|give[ \t]+or[ \t]+take"
                 r"|(?:an[ \t]+)?estimated(?:[ \t]+(?:at|to[ \t]+be))?|est\."
                 r"|(?<!no )(?<!not an )(?<!not a )(?<!not my )(?<!without an )estimate(?:[ \t]+(?:of|is))?")
_BOUND_WORDS = (r"at[ \t]+least|at[ \t]+most|at[ \t]+(?:the[ \t]+)?(?:minimum|maximum)"
                r"|(?:more|less|fewer|greater|higher|lower|smaller|larger|bigger)[ \t]+than"
                r"|up[ \t]+to|upwards?[ \t]+of|(?:a[ \t]+)?(?:minimum|maximum)[ \t]+of|exceed(?:s|ing)?")
# ... these four bound a number only when it stands right behind them, with nothing but blanks between
_BOUND_PREPOSITIONS = r"over|under|above|below"
# ~ and its relatives, the "almost equal" signs, the plus-minus sign, and their LaTeX names
_APPROX_SIGNS = r"[~˜∼≃≅≈≊≒～±]=?|=~|\\(?:approx|simeq|sim|cong|pm)(?![A-Za-z])"
# The signs of an inequality. An arrow is none ("f(12) -> 4473", "=> 4473", "|> 4473"), nor is a
# kept angle bracket ("<4473>", taken away by _ANGLED before the text is searched), nor the prompt
# of an interpreter (">>> 4473"), nor the bracket of a markup tag ("<b>4473</b>": _TAG).
_INEQUALITY_SIGNS = (r"\\(?:lesssim|gtrsim|leq?|geq?|lt|gt)(?![A-Za-z])"
                     r"|[≤≥≲≳]|(?<!<)<=?(?![<-])|(?<![-=>|])>=?(?!>)")
_APPROX_FRONT = re.compile(
    r"(?:(?:(?<![A-Za-z])(?:%s|%s)(?![A-Za-z])|%s|(?P<inequality>%s))"
    r"(?:[ \t]*[:=]?[ \t]*(?:(?:equal[ \t]+to|equals?|to|the|a|an|exactly|just|only)[ \t]+)*"   # "approximately: 16748", "about the 16748"
    r"|[ \t]*,[ \t]*|[ \t]*[-–—][ \t]+)"                                                         # "approximately, 16748", "about - 16748"
    r"|(?<![A-Za-z])(?:%s)[ \t]+)"                                                               # "above 16748"
    r"[(\[\"'“‘]?[ \t]*(?=[-+−]?\d)"                                                             # "approximately (16748)", "~ [16748]"
    % (_APPROX_WORDS, _BOUND_WORDS, _APPROX_SIGNS, _INEQUALITY_SIGNS, _BOUND_PREPOSITIONS), re.I)
_APPROX_BEHIND = re.compile(
    r"[ \t]*(?:[A-Za-z%]+[ \t]*){0,2}?(?:"                                        # a unit may stand between: "16748 cents or so"
    r"-?ish(?![A-Za-z])|\([ \t]*ish[ \t]*\)"                                      # 16748-ish, 16748 (ish)
    r"|[+±](?=[ \t]*(?:[).,;:!?]|\Z))"                                            # 16748+, 16748±
    r"|\(?[ \t]*(?:[~≈]|\\approx|\\sim)[ \t]*\)?(?=[ \t]*(?:[.,;:!?]|\Z))"        # 16748~, 16748 (≈)
    r"|,?[ \t]*\(?[ \t]*(?:or[ \t]+(?:so(?![ \t]+(?:I|we|it|they|you|he|she)\b)|thereabouts?|more|less|fewer|higher|lower"
    r"|greater|larger|bigger|smaller|above"
    r"|below|about[ \t]+that|close[ \t]+to[ \t]+it)|give[ \t]+or[ \t]+take|more[ \t]+or[ \t]+less|plus[ \t]+or[ \t]+minus"
    r"|and[ \t]+(?:up|above|more))(?![A-Za-z])"                                   # 16748 or so, 16748 or more, give or take
    r"|,?[ \t]*(?:[-–—][ \t]*)?\(?[ \t]*(?:"
    r"(?:approximately|approximate|roughly|thereabouts?|(?:an?[ \t]+)?(?:rough[ \t]+)?estimate|estimated"
    r"|at[ \t]+least|at[ \t]+most|at[ \t]+(?:the[ \t]+)?(?:minimum|maximum))"
    r"[ \t]*\)?(?:[ \t]*\([^()\n]*\))?[ \t]*(?:[,;:!?]|\.?[ \t]*\Z|\.[ \t]+(?-i:[A-Z]))"   # 16748 approximately / , roughly / (approximately). / - approximately
    r"|(?:approx|est)\.?[ \t]*\)?\.?[ \t]*(?:[,;:!?]|\Z))"                        # 16748 (approx.) - but "16748 (approx. 167.48 EUR)" is exact
    r"|(?:,|[-–—]|\()[ \t]*(?:about|around)[ \t]*\)?[ \t]*(?:[,;:!?]|\.?[ \t]*\Z)"   # 16748 (about) / , around.
    r")", re.I)
# the word or sign at the END of a line, the value on the next one: "ANSWER: approximately" / "16748",
# "It comes to about" / "16748", "So about:" / "16748" ("... is what the question is about." ends in a
# full stop and says nothing about the value)
_APPROX_AT_END = re.compile(
    r"(?:(?<![A-Za-z])(?:approximately|approx\.?|roughly|circa|at[ \t]+least|at[ \t]+most"
    r"|(?:more|less|fewer|greater)[ \t]+than|up[ \t]+to"
    r"|(?:is|are|was|be|to|of|at|returns?|gives?|yields?|equals?|totals?)[ \t]+(?:about|around)"
    r"|(?:about|around)(?=[ \t]*:))"
    r"|[~≃≅≈]|\\(?:approx|simeq|sim|cong))"
    r"[ \t]*[:=]?[ \t]*\Z", re.I)
# ... and an ANSWER line that holds nothing but such a word or sign, the value on the next line
_APPROX_ALONE = re.compile(r"(?:%s|%s|%s|%s)" % (_APPROX_WORDS, _BOUND_WORDS, _APPROX_SIGNS, _INEQUALITY_SIGNS), re.I)
# a markup tag: <b>, </answer>, <br/>, <span style="color:green"> - a name, and attributes only in the
# form name=value ("<approximately 16748>" is no tag: those are the angle brackets of the format line)
_TAG = re.compile(r"</?[A-Za-z][A-Za-z0-9_:.-]*(?:[ \t]+[^<>\n=]*=[^<>\n]*)?[ \t]*/?>")
_INSIDE_OUT = re.compile(r">([-+−]?\d[\d.,_']*)<")                         # ">16748<": what is left of a tag pair
_ANGLED = re.compile(r"<+[ \t]*([-+−]?\d[\d.,_'   ]*?)[ \t]*>+")    # <16748>, <<16748>>: brackets kept from the format line
SEVERAL = "the answer line offers more than one value"
NEGATED = "the answer line says what the answer is not"
APPROXIMATE = "the answer line gives its value as an approximation or a bound, not as an exact integer"
NO_INTEGER = "the answer line holds no integer"
DECIMAL = "the answer line gives a decimal number, not an integer"
NEXT_LINE_MAX = 60        # "ANSWER:" + the value on the next line: that line must be short


def _plain(line):
    """A line without markdown / LaTeX decoration. A strike-through mark (~~) is decoration; a
    single tilde is kept, because in front of a number it says "approximately" (until 2026-12-08
    every tilde was dropped here, and "ANSWER: ~4473" read as 4473)."""
    line = _BOXED.sub(lambda m: " " + m.group(1) + " ", line)
    line = re.sub(r"\\\(|\\\)|\\\[|\\\]|\$", " ", line)
    line = re.sub(r"[*`]|~{2,}|(?<![0-9A-Za-z])_+|_+(?![0-9A-Za-z])", "", line)
    return line.strip().lstrip(">#- \t").strip()


def _head(line):
    """`line` without what may stand in front of the marker: bullets, quotes, brackets, a list number."""
    line = re.sub(r"^[^A-Za-z0-9]+", "", line)
    return re.sub(r"^\d{1,2}[.)]\s+", "", line)


_GROUPED = re.compile(r"\d{1,3}([,_'\u00a0\u202f ])\d{3}(?:\1\d{3})*")      # 11,297  11 297  11_297  11'297
_DECIMAL = re.compile(r"(?<![\w.])\d+\.\d")


def _to_int(token):
    """The integer a numeric token writes, or None when the token is a number but not an integer.

    Plain digits, or digits grouped in threes by ONE kind of separator - comma, space, underscore,
    apostrophe - none of which is a decimal point in an English text. A dot is ALWAYS a decimal
    point, never a separator: with nothing but zeros after it the token is the integer in front of
    it (4473.0 -> 4473, and 16.000 -> 16), with any other digit it is a decimal and no integer
    (11.297, 44.73; a second dot, 1.234.567, likewise). Until 2026-12-06 a dot followed by three
    digits was read as continental grouping, so the decimal 11.297 passed as 11297 (third external
    review, finding 2.3)."""
    t = token.strip().rstrip(".,").replace("\u2212", "-")
    neg = t.startswith("-")
    t = t.lstrip("+-")
    whole, dot, fraction = t.partition(".")
    if dot and not re.fullmatch(r"0+", fraction):
        return None
    if not (re.fullmatch(r"\d+", whole) or _GROUPED.fullmatch(whole)):
        return None
    v = int(re.sub(r"\D", "", whole))
    return -v if neg else v


def _numbers(text, spaced=False):
    """Integer values written in `text`, in order. Tokens that are numbers but not integers
    (44.73) are reported as None so that they still count as 'a number was written here'."""
    spans, out = [], []
    if spaced:
        for m in _NUMBER_SPACED.finditer(text):
            spans.append((m.start(), m.end(), _to_int(m.group())))
    for m in _NUMBER.finditer(text):
        if any(s <= m.start() < e for s, e, _ in spans):
            continue
        spans.append((m.start(), m.end(), _to_int(m.group())))
    for _, _, v in sorted(spans):
        out.append(v)
    return out


def _unwrap(s):
    """`s` without brackets or quotes that enclose ALL of it: <16748>, (16748 cents), "16748"."""
    s = s.strip()
    while len(s) >= 2 and s[0] in _PAIRS and s[-1] == _PAIRS[s[0]]:
        inner, opener, closer = s[1:-1], s[0], _PAIRS[s[0]]
        if opener == closer:
            if opener in inner:
                break
        else:
            depth = 0
            for ch in inner:
                depth += (ch == opener) - (ch == closer)
                if depth < 0:
                    break
            if depth:
                break
        s = inner.strip()
    return s


def _no_identifiers(text):
    return _CODE.sub(" ", _DATE.sub(" ", text))


def _ints(text, decimals=True):
    """(the integers written in `text`, the count of all numeric tokens). With decimals=False a
    token written with a decimal part ("203.00") is a number but not an integer."""
    spans, text = [], _no_identifiers(text)
    for rx in (_NUMBER_SPACED, _NUMBER):
        for m in rx.finditer(text):
            if not any(s <= m.start() < e for s, e, _ in spans):
                value, token = _to_int(m.group()), m.group().strip().rstrip(".,")
                if not decimals and "." in token:       # written with a decimal point: 203.00, 16.000
                    value = None
                spans.append((m.start(), m.end(), value))
    return [v for _, _, v in sorted(spans) if v is not None], len(spans)


def _value(rest):
    """What the text after the marker gives as its value:
         (int, None)       exactly one value
         (None, reason)    numbers, but not one value
         (None, None)      no number at all - not an answer line (e.g. the format quoted back)

    "20300 cents, i.e. 203.00 EUR" gives 20300: a token with a decimal part counts as an integer
    ("ANSWER: 4473.0") only when the line holds no integer written as one. A line whose only
    number is a decimal that is not an integer ("ANSWER: 11.297") gives no value: DECIMAL."""
    value, why = _value_of(rest, decimals=False)
    if value is None and why == NO_INTEGER:
        value, why = _value_of(rest, decimals=True)
        if value is None and why == NO_INTEGER and _DECIMAL.search(_no_identifiers(rest)):
            why = DECIMAL
    return value, why


def _denies(text, value):
    """True if `value` stands in `text` right behind a negation: "not 16748", "isn't 16748",
    "cannot be 16748". (A negation in front of another number - "16748 cents, not 167.48 EUR" -
    denies that other number.)"""
    for m in _NEGATION.finditer(text):
        denied = _NUMBER_SPACED.match(text, m.end()) or _NUMBER.match(text, m.end())
        if denied and _to_int(denied.group()) == value:
            return True
    return False


def _number_at(text, pos):
    """The integer written at `pos` of `text`, a sign in front of its digits left out; None when
    no integer stands there."""
    while pos < len(text) and text[pos] in "-+−":
        pos += 1
    m = _NUMBER_SPACED.match(text, pos) or _NUMBER.match(text, pos)
    return _to_int(m.group()) if m else None


def _number_ends_at(text, pos):
    """True if a number is the last thing in `text` before `pos` (blanks between do not count)."""
    head = text[:pos].rstrip(" \t")
    last = None
    for last in _NUMBER.finditer(head):
        pass
    return last is not None and last.end() == len(head)


def _approximates(text, value):
    """True if `value` stands in `text` as an approximation or as a bound: an approximation word or
    sign, or the word or sign of an inequality, right in front of its number ("approximately 16748",
    "about 16748", "~16748", "\\approx 16748", "at least 16748", "> 16748" - a colon, an equals
    sign, a comma, a dash, an opening bracket or quote may stand between: "approximately: 16748",
    "about - 16748", "approximately (16748)") or right behind it ("16748 or so", "16748-ish",
    "16748+", "16748~", "16748 or more", and at the end of the clause "16748 approximately", "16748
    (approx.)", "16748, roughly", "16748 - approximately", "16748 (about)"). In front of another
    number the word qualifies that number: "16748 cents (about 167.48 EUR)" approximates the
    conversion, and "16748, roughly a third of the total" the third.

    What is no approximation and no bound: markup tags around the value ("<b>16748</b>": the ">"
    of a tag is not "greater than"); over / under / above / below with anything but blanks between
    them and the number ("as shown above: 16748", "carried over = 16748"); an inequality sign with
    a number right in front of it, which compares two numbers ("16748 (4400 <= 16748)"). A sign
    written as an HTML entity is the sign ("&gt; 16748" is "> 16748", "=&gt; 16748" an arrow)."""
    flat = html.unescape(_no_identifiers(text))
    flat = _INSIDE_OUT.sub(lambda m: " " + m.group(1) + " ",
                           _ANGLED.sub(lambda m: " " + m.group(1) + " ", _TAG.sub(" ", flat)))
    for m in _APPROX_FRONT.finditer(flat):
        if m.group("inequality") and _number_ends_at(flat, m.start("inequality")):
            continue                                # "4400 <= 16748": two numbers compared, no bound on the answer
        hedged = _number_at(flat, m.end())
        if hedged is not None and abs(hedged) == abs(value):
            return True
    for rx in (_NUMBER_SPACED, _NUMBER):
        for m in rx.finditer(flat):
            if _to_int(m.group()) == value:
                end = m.start() + len(m.group().rstrip(" .,_'  "))
                if _APPROX_BEHIND.match(flat, end):
                    return True
    return False


def _value_of(rest, decimals):
    def ints(text):
        return _ints(text, decimals)
    s = whole = _QUOTED.sub(" ", _unwrap(rest))
    remarks = []
    while True:
        m = _PAREN.search(s)
        if not m:
            break
        remarks.append(m.group()[1:-1])
        s = s[:m.start()] + " " + s[m.end():]
    single, mixed, tokens, integers = set(), False, 0, 0
    for side in re.split(r"=+", s):                 # "11550 + 5198 = 16748": each side on its own
        found, n = ints(side)
        tokens += n
        integers += len(found)
        if len(set(found)) == 1:
            single.add(found[0])
        elif found:
            mixed = True
    if len(single) > 1:
        return None, SEVERAL
    if single:
        value = next(iter(single))
        if tokens > integers and _HEDGE.search(s):
            return None, SEVERAL                    # "16748 or 167.5", "16.000 or 4473": an integer OR another number
        for remark in remarks:
            if _HEDGE.search(remark) and any(x != value for x in ints(remark)[0]):
                return None, SEVERAL                # "16748 (or 11550 if the closure does not count)"
        if _HEDGE_AT_START.search(s) or _HEDGE_AT_END.search(s):
            return None, SEVERAL                    # "16748 or" / "Or 16748.": the other value is on another line
        if _denies(s, value):
            return None, NEGATED                    # "not 16748"
        if _approximates(whole, value):
            return None, APPROXIMATE                # "approximately 16748", "~16748", "at least 16748", "16748 or so"
        return value, None
    if mixed:
        return None, SEVERAL                        # "16748 or 11550", "16748 - 1", "16748, 11550"
    inside = [x for remark in remarks for x in ints(remark)[0]]
    if len(set(inside)) == 1:
        if _approximates(whole, inside[0]):
            return None, APPROXIMATE                # "the total (approximately 16748)"
        return inside[0], None                      # "the total (16748)", "int(16748)"
    if inside:
        return None, SEVERAL
    if tokens or any(ints(remark)[1] for remark in remarks):
        return None, NO_INTEGER
    return None, None


def _uncommitted(line):
    """Why `line` - a line of the fallbacks of extract_int, which carries no marker - does not
    commit to one value, or None when it does (or shows its working and ends on one).
      SEVERAL  it holds more than one value as _value reads it (several different integers, an
               integer next to a decimal, one value next to a hedge word the line begins or ends
               with) AND one of the hedge words or / either / alternatively / otherwise / else:
               "So the total is 15545 or 16748." offers two answers, "Or 16748." is the second
               half of two; "base 11550 plus 5198 gives 16748" shows its working and ends on one
      NEGATED  its one value stands right behind a negation: "So the total is not 16748."
      APPROXIMATE  its one value is given as an approximation or a bound: "So it is roughly 16748." """
    why = _value(line)[1]
    if why in (NEGATED, APPROXIMATE) or (why == SEVERAL and _HEDGE.search(_QUOTED.sub(" ", line))):
        return why
    return None


def _line_above(text, start):
    """The last line of content in `text` before position `start`, without decoration ("" if none)."""
    for raw in reversed(text[:start].splitlines()):
        if raw.strip() and not _FENCE.match(raw):
            line = _plain(raw)
            if line:
                return line
    return ""


def _after(line, m):
    """The text of `line` behind the marker match `m`. A marker that ends in the "=" of an arrow
    ("ANSWER => 16748", "The answer is => 16748") gives the sign back: what follows is "=> 16748",
    an arrow, and not "> 16748", a bound."""
    rest = line[m.end():]
    return "=" + rest if rest.startswith(">") and line[m.end() - 1] == "=" else rest


def _names_alternative(line):
    """True if a marker of `line` is introduced as something else than the answer ("Alternative answer: 5")."""
    for m in _MARK.finditer(line):
        before = re.search(r"([A-Za-z]+)\W*$", line[:m.start()])
        if before and before.group(1).lower() in _NOT_THE_ANSWER:
            return True
    return False


def extract_int(text):
    """(value, how) - the integer the delivered text of a FINISHED generation gives as its answer,
    or (None, reason). (An unfinished generation never gets here: grade_one fails it first.)"""
    content = [_plain(l) for l in text.splitlines() if l.strip() and not _FENCE.match(l)]
    content = [l for l in content if l]
    if not content:
        return None, "no answer text"
    # (1) the requested line: the LAST line that starts with the marker and carries a number
    for pos in range(len(content) - 1, -1, -1):
        head = _head(content[pos])
        m = _MARK.match(head)
        if not m:
            continue
        rest = _after(head, m)
        if (pos + 1 < len(content) and len(content[pos + 1]) <= NEXT_LINE_MAX
                and not _MARK.match(_head(content[pos + 1]))):
            if not rest.strip(" .:;-"):
                rest = content[pos + 1]                             # the value on the next line
            elif ((_APPROX_AT_END.search(rest) or _APPROX_ALONE.fullmatch(rest.strip(" .,:;-")))
                  and _value(rest) == (None, None)):
                rest = rest + " " + content[pos + 1]                # "ANSWER: approximately" / "16748"
        value, why = _value(rest)
        if value is None and why is None:
            continue                                                # e.g. the format line quoted back
        return (value, "answer line") if value is not None else (None, why)
    # (2) no such line: the marker inside a sentence, last sentence first
    for pos in range(len(content) - 1, -1, -1):
        line = content[pos]
        if _names_alternative(line):
            continue
        for m in _MARK.finditer(line):
            value, why = _value(_after(line, m))
            if value is None and why is None:
                continue
            return (value, "answer sentence") if value is not None else (None, why)
    # (3) a boxed value: the last one, unless its line does not commit to one value
    boxed = list(_BOXED.finditer(text))
    if boxed:
        m = boxed[-1]
        start, end = text.rfind("\n", 0, m.start()) + 1, text.find("\n", m.end())
        line = text[start:len(text) if end < 0 else end]
        on_line = set(tuple(_numbers(b, spaced=True)) for b in _BOXED.findall(line)) - {()}
        if len(on_line) > 1:
            return None, SEVERAL                    # "\boxed{15545}, \boxed{16748}"
        why = _uncommitted(_plain(line))
        if why:
            return None, why                        # "\boxed{15545} or \boxed{16748}", "\boxed{16748} or 15545"
        above = _line_above(text, start)
        if _HEDGE_AT_END.search(above):
            return None, SEVERAL                    # "15545 or" / "\boxed{16748}"
        if _APPROX_AT_END.search(above):
            return None, APPROXIMATE                # "It is approximately" / "\boxed{16748}"
        nums = _numbers(m.group(1), spaced=True)
        if len(nums) == 1 and nums[0] is not None:
            if _denies(_plain(line), nums[0]):
                return None, NEGATED                # "15545, not \boxed{16748}"
            if _approximates(_plain(line), nums[0]):
                return None, APPROXIMATE            # "11550 + 5198 \approx \boxed{16748}"
            return nums[0], "boxed value"
    # (4) no marker at all: the last line
    last = content[-1]
    if _names_alternative(last):
        return None, "no answer line (the last line names an alternative)"
    if len(content) > 1 and _HEDGE_AT_END.search(content[-2]):
        return None, SEVERAL                        # "15545 or" / "16748": the last line is the second of two
    if len(content) > 1 and _APPROX_AT_END.search(content[-2]):
        return None, APPROXIMATE                    # "The call returns approximately" / "16748"
    value, why = _value(last)
    if value is not None:
        return value, "last line"
    why = _uncommitted(last)
    if why:
        return None, why                            # "So the total is 15545 or 16748.", "So it is not 16748."
    ints = _ints(_QUOTED.sub(" ", last))[0]
    if ints:
        if _denies(_QUOTED.sub(" ", last), ints[-1]):
            return None, NEGATED                    # "It is 15545, not 16748"
        if _approximates(_QUOTED.sub(" ", last), ints[-1]):
            return None, APPROXIMATE                # "base 11550 plus 5198 gives roughly 16748"
        return ints[-1], "last line"                # working and no marker: the number the reply ends on
    return None, "no answer line"


def grade_exact(test, response, row=None):
    """A finished generation's answer to an exact_int test (grade_one has failed every other one)."""
    text = grader.answer_text(response, graded_view(row, test))
    if not text.strip():
        return False, "no delivered answer: reasoning only"
    value, how = extract_int(text)
    if value is None:
        return False, how
    if value == test["expected"]:
        return True, "ok" if how == "answer line" else "ok (%s)" % how
    return False, "answered %d, expected %d" % (value, test["expected"])


# =============================================================================================
# python
# =============================================================================================
PY_TIMEOUT = 20            # seconds the ONE run of an answer may take (wall clock; normal answers: 0.1 - 0.8 s)

_FENCE_LINE = re.compile(r"^([ \t]*)(`{3,}|~{3,})[ \t]*([^\n`]*?)[ \t]*$")
_PLAIN_FENCE = re.compile(r"^[ \t]*`{3,}[A-Za-z0-9]*[ \t]*$")
_BLOCK = re.compile(r"```[a-zA-Z0-9]*\s*\n(.*?)```", re.S)                # the fence rule of bench/grader.py
_FUTURE = re.compile(r"(?m)^from[ \t]+__future__[ \t]+import[^\n]*\n?")
_BARE_LANG = re.compile(r"\A\s*(?:python3?|py)[ \t]*\r?\n", re.I)
_DOTS = r"(?:\.\.\.|\u2026)"
# A comment that stands where code was left out BEGINS with an ellipsis, bare or in brackets:
# "# ...", "#...", "# ... unchanged", "# [...]", "# (...) as before". A comment that merely ends
# in dots or holds them somewhere ("# at least the minimum...", "# round up ... then clamp") leaves
# nothing out. (Until 2026-12-07 any comment with three dots anywhere made its function an outline,
# so a COMPLETE final version with such a comment was skipped and the draft above it was graded.)
_ELISION = re.compile(r"#[ \t]*[\[(<{]?[ \t]*" + _DOTS)


def _elision_lines(source):
    """{line number (1-based): column} of the comments of `source` that begin with an ellipsis
    (_ELISION). The comments are taken from Python's tokenizer, so "# ..." inside a string is not
    one; text the tokenizer refuses is searched line by line instead."""
    out = {}
    try:
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type == tokenize.COMMENT and _ELISION.match(tok.string):
                out[tok.start[0]] = tok.start[1]
    except (tokenize.TokenError, SyntaxError, ValueError):
        out = {}
        for n, line in enumerate(source.split("\n"), 1):
            m = _ELISION.search(line)
            if m:
                out[n] = m.start()
    return out


def normalise_fences(text):
    """Fence lines in the one form bench/grader.py reads: ~~~ becomes ```, and an info string is
    cut down to its language word (```python title="quote.py", ```{python}, ``` python)."""
    out = []
    for line in text.split("\n"):
        cr = "\r" if line.endswith("\r") else ""
        body = line[:-1] if cr else line
        m = None if _PLAIN_FENCE.match(body) else _FENCE_LINE.match(body)
        if m:
            indent, marks, info = m.groups()
            lang = re.match(r"[{.\s]*([A-Za-z0-9]*)", info).group(1)
            body = indent + ("```" if marks[0] == "~" else marks) + lang
        out.append(body + cr)
    return "\n".join(out)


def _clean_code(code):
    """A `from __future__` line is legal only at the top of a file; the answer is appended to the listing."""
    return _FUTURE.sub("", code)


def _fingerprint(node):
    """What a top-level definition DOES, as text: docstring, comments and layout do not count."""
    body = list(getattr(node, "body", []))
    if (body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)):
        body = body[1:]
    head = ast.dump(node.args) if hasattr(node, "args") else "|".join(ast.dump(b) for b in getattr(node, "bases", []))
    return type(node).__name__ + "|" + head + "|" + "|".join(ast.dump(b) for b in body)


def _placeholder(stmt):
    """A statement that stands where code would be: `pass`, `...`, a bare string (a docstring),
    `raise NotImplementedError` with or without a message - the list of bench/grader.py."""
    if isinstance(stmt, ast.Pass):
        return True
    if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
        return stmt.value.value is Ellipsis or isinstance(stmt.value.value, str)
    if isinstance(stmt, ast.Raise) and stmt.exc is not None and stmt.cause is None:
        exc = stmt.exc.func if isinstance(stmt.exc, ast.Call) else stmt.exc
        return isinstance(exc, ast.Name) and exc.id == "NotImplementedError"
    return False


def _is_sketch(node, elided=None, until=0):
    """A definition that is an outline and not code. ("The caller, in outline:
    def quote_x(code, qty, day, account): ...") An outline shows code, it does not replace any.

    What bench/grader.py calls an outline (its _is_outline, written out here): a body of nothing
    but placeholders - `pass`, `...`, a docstring, `raise NotImplementedError` - and a class of
    such methods. And, this suite's own and wider: an ELISION in the body - a `...` statement
    somewhere in it, or a comment that begins with an ellipsis - because a function of this code
    base shown with a part left out is a quotation, not a rewrite. Dots at the end of a comment,
    or inside a string, are no elision.

    `elided` is {line: column} of the comments that begin with an ellipsis (_elision_lines). One
    of them belongs to the definition when it stands on its lines, or BELOW its last statement,
    indented deeper than its `def` and above line `until` + 1, where the next statement begins:
    "def quote_x(code):" / "    site = normalise(code)" / "    # ... the rest as before" is the
    commonest way to quote the head of a function, and Python counts that comment to no statement."""
    body = list(node.body)
    if all(_placeholder(b) or (isinstance(b, ast.AnnAssign) and b.value is None)
           or (isinstance(node, ast.ClassDef) and isinstance(b, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
               and _is_sketch(b, elided)) for b in body):
        return True
    if any(isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and n.value.value is Ellipsis
           for n in ast.walk(node)):
        return True
    return any(node.lineno <= line <= node.end_lineno
               or (node.end_lineno < line <= until and column > node.col_offset)
               for line, column in (elided or {}).items())


def _first_line(node):
    """The line a statement begins on, decorators included."""
    return min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", ())])


def _assigned_names(target, node, out):
    """What an assignment to `target` binds, into `out`: a name it stores to (also inside a tuple,
    a list or a starred target), and for an item or an attribute (RATES["A"] = 5, o.x = 1) the name
    of the container it changes, as a "Mutate" of the statement. A name that only stands in the
    index or in front of an attribute's dot is READ, not bound: CACHE[target] = 1 changes CACHE
    and leaves target alone. (Until 2026-12-11 every name anywhere in the target counted as
    rebound, so a usage example after a bug fix - seen[quote] = quote("A") - was taken for the
    last rewrite of quote and graded instead of the fix; external audit 2026-12-11, 4.2.j.)"""
    if isinstance(target, ast.Name):
        if isinstance(target.ctx, ast.Store):
            out[target.id] = "Assign|" + ast.dump(node.value)
    elif isinstance(target, (ast.Tuple, ast.List)):
        for element in target.elts:
            _assigned_names(element, node, out)
    elif isinstance(target, ast.Starred):
        _assigned_names(target.value, node, out)
    elif isinstance(target, (ast.Subscript, ast.Attribute)):
        root = target.value
        while isinstance(root, (ast.Subscript, ast.Attribute)):
            root = root.value
        if isinstance(root, ast.Name):
            out[root.id] = "Mutate|" + ast.dump(node)


def _bindings(tree, source=""):
    """{name: fingerprint} of everything a module binds at top level (None for a mere outline)."""
    out, elided = {}, _elision_lines(source) if source else {}

    def visit(body, end=0):
        """`end`: the last line that can still belong to the last statement of `body` (0: its own lines only)."""
        for i, node in enumerate(body):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                until = _first_line(body[i + 1]) - 1 if i + 1 < len(body) else end
                out[node.name] = None if _is_sketch(node, elided, until) else _fingerprint(node)
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    _assigned_names(target, node, out)
            elif isinstance(node, (ast.AnnAssign, ast.AugAssign)) and isinstance(node.target, ast.Name):
                out[node.target.id] = type(node).__name__ + "|" + ast.dump(node)
            elif isinstance(node, (ast.If, ast.Try, ast.With, ast.For, ast.While)):
                visit(node.body)
                visit(getattr(node, "orelse", []))
                visit(getattr(node, "finalbody", []))
                for handler in getattr(node, "handlers", []):
                    visit(handler.body)
    visit(tree.body, len(source.split("\n")) + 1)
    return out


def _parse(code):
    try:
        return ast.parse(code)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None


@functools.lru_cache(maxsize=16)
def _listing_bindings(preamble):
    tree = _parse(preamble)
    return _bindings(tree) if tree is not None else {}


def _base_bindings(test):
    """Fingerprints of the top-level names of the test's code base. Keyed by the listing itself:
    the live and the public instance set use the same test ids for different code bases."""
    return _listing_bindings(test.get("preamble", ""))


_DEF_AT_COLUMN_0 = re.compile(r"(?m)^(?:async[ \t]+)?(?:def|class)[ \t]+([A-Za-z_]\w*)")
_ANY_DEF = re.compile(r"(?m)^[ \t]*(?:async[ \t]+)?(?:def|class)[ \t]+[A-Za-z_]\w*")
# Text Python cannot parse elides code where an ellipsis stands IN THE PLACE of code: a line that
# begins with one ("    ...", "    ... (unchanged) ..."), a parameter list that is one
# ("def quote_x(...):"), a body that begins with one on the line of its colon ("def quote_x(code):
# ...", "else: ... as before"), or a comment that begins with one (_ELISION). Three dots anywhere
# else - at the end of a comment, inside a string or a call - elide nothing.
_COMPOUND = r"(?:async[ \t]+)?(?:def|class|if|elif|else|for|while|try|except|finally|with)\b"
_ELIDES = re.compile(r"(?m)^[ \t]*%s"                                                  # a line that begins with one
                     r"|^[ \t]*(?:async[ \t]+)?def[ \t]+\w+[ \t]*\([ \t]*%s[ \t]*\)"     # def name(...)
                     r"|^[ \t]*%s[^#\n]*:[ \t]*%s"                                      # def name(code): ...
                     r"|%s" % (_DOTS, _DOTS, _COMPOUND, _DOTS, _ELISION.pattern))        # a comment that begins with one


def defined_names(code):
    """Top-level names `code` really defines: an outline (see _is_sketch) defines nothing.

    A block Python cannot parse counts by its `def NAME` / `class NAME` lines at column 0 - a final
    version with a syntax error is still the final version, and has to fail as one instead of
    handing the verdict back to the draft above it - unless it elides code (_ELIDES): text that
    neither parses nor is complete is an outline."""
    tree = _parse(code)
    if tree is None:
        return set() if _ELIDES.search(code) else set(_DEF_AT_COLUMN_0.findall(code))
    return {name for name, fp in _bindings(tree, code).items() if fp is not None}


def rewritten_names(test, code):
    """Names of the code base that `code` binds to something ELSE than the listing does. (Of a block
    that cannot be parsed: the names of the code base it defines - see defined_names.)"""
    base = _base_bindings(test)
    tree = _parse(code)
    if tree is None:
        return {name for name in defined_names(code) if name in base}
    return {name for name, fp in _bindings(tree, code).items()
            if fp is not None and name in base and base[name] != fp}


def answer_code(test, text):
    """(code, note) - the ONE piece of code of delivered answer `text` that is run for python test
    `test`; (None, "") when the answer holds none. `note` says which block was chosen when the
    answer holds more than one candidate. The rule is in the module docstring ("python")."""
    blocks = [_clean_code(grader.dedent_block(b)) for b in _BLOCK.findall(text)]
    blocks = [b for b in blocks if b.strip()]
    if test.get("task_type") == "fix":
        changed = [rewritten_names(test, b) for b in blocks]
        names = sorted(set().union(*changed)) if changed else []
        if len(names) > 1:                      # several functions rewritten: ONE answer, applied together
            shown = ", ".join(names[:4]) + (", ..." if len(names) > 4 else "")
            return ("\n\n\n".join(b for b, c in zip(blocks, changed) if c),
                    "the reply rewrites %d names of the code base (%s); its blocks were applied together"
                    % (len(names), shown))
        versions, what = [b for b, c in zip(blocks, changed) if c], "rewrite " + (names[0] if names else "")
    else:
        name = (test.get("meta") or {}).get("new_function")
        versions, what = [b for b in blocks if name and name in defined_names(b)], "define %s" % name
    if versions:
        if len(set(versions)) == 1:
            return versions[-1], ""
        return versions[-1], "graded: the last of %d blocks that %s" % (len(versions), what)
    # no block is a version of the solution: the one block the benchmark grader names for such an answer
    cands, note = grader.answer_candidates(test, text)
    if not cands or not cands[0].strip():
        return None, ""
    code = _clean_code(cands[0])
    # Prose - no fence, no definition, nothing Python can read - is "no code block", not the
    # SyntaxError of running a sentence. (Text that does not parse fails either way.)
    if "```" not in text and _parse(code) is None and not _ANY_DEF.search(code):
        return None, ""
    return code, note.strip(" []")


def _run(test, code, timeout):
    return grader.run_python(code, test["asserts"], timeout=timeout, preamble=test.get("preamble", ""),
                             forbid=test.get("forbid_calls", ()))


def grade_python(test, response, row=None):
    """A finished generation's answer to a python test (grade_one has failed every other one)."""
    text = grader.answer_text(response, graded_view(row, test))
    if not text.strip():
        return False, "no delivered answer: reasoning only"
    text = normalise_fences(text)
    if "```" not in text:
        text = _BARE_LANG.sub("", text)
    code, note = answer_code(test, text)
    if code is None:
        return False, "no code block"
    ok, why = _run(test, code, PY_TIMEOUT)
    if not note:
        return ok, why
    return ok, ("%s (%s)" if ok else "%s [%s]") % (why, note)


# =============================================================================================
class UnreadableRow(ValueError):
    """A row whose `meta` is there and is not a JSON object. No verdict is given for it: the file
    is damaged. score() lists the cell as one that could not be scored; grade_one raises this,
    so that bench/v2/aggregate.py stops with the message instead of counting a failed sample
    that nobody graded. (Until 2026-12-11 bench/scoring.py ended such a call with an
    AttributeError; external audit 4.3.a.) damaged() does not name such a row: that function is
    the same in the five checkers of bench/v2 and answers None for it."""


def meta_problem(row):
    """The sentence for a row whose `meta` is there and is not an object, else ""."""
    if isinstance(row, dict) and row.get("meta") is not None and not isinstance(row.get("meta"), dict):
        return "a row of the cell has a `meta` that is not an object - the file is damaged"
    return ""


def graded_view(row, test):
    """The row as bench/grader.py is given it. grade_one has decided by now, by the rule of THIS
    file, that the generation finished; a row that names no token budget is held here to the
    budget of the test (stop_kind), while bench/scoring.py - which grader.answer_text asks again
    - falls back on the budget of the row's v1 tier and could read the generation as cut and
    erase its answer. Such a row is handed on with the budget this file used (meta.num_predict =
    budget_tokens), so that both files read it under one budget (external audit 2026-12-11,
    4.3). A row that names its budget - every row of the v2 runners - is handed on unchanged."""
    if not isinstance(row, dict) or names_budget(row):
        return row
    cap = as_budget((test or {}).get("budget_tokens"))
    if cap is None:
        return row
    meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
    return dict(row, meta=dict(meta, num_predict=cap))


def grade_one(test, response, row=None):
    """(ok, reason) for one response to one test of this suite.

    `row` is the full JSONL record, or None when nothing is known about how the generation
    stopped. The order of the questions is that of the four checkers of coding, long context,
    reasoning and text (since 2026-12-11, external audit 4.3.b/4.3.f): a row that records a
    transport failure (ok_http false) holds no answer (until then a direct call with such a row
    and a full answer passed here; bench/scoring.py and bench/v2/aggregate.py never hand such a
    row to grade_one, so no count was affected); a damaged row fails by name; an unfinished
    generation fails before its text is looked at; an empty response holds no answer. A row
    whose meta is not an object raises UnreadableRow. A text "ERROR: ..." is a transport failure
    too (since the second review of 2026-12-11; until then it was graded as a reply and failed as one)."""
    if transport_failure(row, response):
        return False, NO_ANSWER
    if meta_problem(row):
        raise UnreadableRow("%s / %s: %s" % (row.get("model"), row.get("test_id"), meta_problem(row)))
    bad = damaged(row)
    if bad:
        return False, "damaged row: %s - whether the generation finished cannot be told" % bad
    why = unfinished(row, test, response)
    if why:
        return False, why
    if not isinstance(response, str) or not response.strip():
        return False, "empty response"
    _need_bench()
    if test["verify_type"] == "exact_int":
        return grade_exact(test, response, row)
    if test["verify_type"] == "python":
        return grade_python(test, response, row)
    raise ValueError("test %r: this suite has no verify_type %r" % (test.get("id"), test["verify_type"]))


# =============================================================================================
# command line
# =============================================================================================
NO_ANSWER = "no answer (transport failure or empty response)"      # a sample scoring.score_cell does not grade


class InputError(Exception):
    """A tests file or a results file the command line cannot use."""


def load_suite(path):
    """(the tests file as a dict, {test id: test}). InputError when the file is not a tests file."""
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except OSError as e:
        raise InputError("the tests file %s cannot be read (%s)" % (path, e.strerror or e))
    except ValueError as e:
        raise InputError("the tests file %s is not JSON (%s)" % (path, e))
    tests = doc.get("tests") if isinstance(doc, dict) else None
    if not isinstance(tests, list) or not all(isinstance(t, dict) and "id" in t for t in tests):
        raise InputError("%s is not a tests file: it has no \"tests\" list of test definitions" % path)
    return doc, {t["id"]: t for t in doc["tests"]}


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
              of their rows is damaged (damaged(): a file to repair, not a failed sample) or has
              a `meta` that is not an object (meta_problem; the words of the reasoning and text
              checkers - until 2026-12-11 bench/scoring.py ended this function with an
              AttributeError on such a row). Such a cell has no score."""
    _need_bench()
    by_cell = {}
    for r in rows:
        if r.get("test_id") in tests:
            by_cell.setdefault((r.get("model"), r["test_id"]), []).append(r)
    cells, problems = {}, []
    for (model, tid), rs in by_cell.items():
        verdicts = {}
        unreadable = [p for p in (meta_problem(r) for r in rs) if p]
        if unreadable:
            problems.append((model, tid, unreadable[0]))
            cells.setdefault(model, {})
            continue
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
    when it names none - the tests files gen.py of this suite writes name none."""
    n = doc.get("samples_per_cell")
    return n if isinstance(n, int) and not isinstance(n, bool) and n > 0 else None


def summarize(tests, res, unscored=0, wanted=None):
    """One model's cells -> {"mean", "attempted", "n", "k", "complete", "status"}.

    The mean is the mean pass fraction over ALL tests of the suite and exists only for a COMPLETE
    run: every test attempted (annulled tests apart), every cell scored, and the same number of
    samples in every cell. A run that stopped half-way has no comparable score - neither over the
    tests it reached nor over all of them - and is reported as incomplete instead.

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
    return {"mean": sum(res[i]["frac"] for i in ids) / len(ids) if complete else None,
            "attempted": len(got), "n": len(ids), "k": "/".join(map(str, ks)) or "-", "complete": complete,
            "status": status}


def other_budgets(tests, res):
    """{(budget the rows name, budget_tokens of the test): number of rows} over the scored rows of
    one model's cells that were generated under ANOTHER token budget than the tests file gives.
    Such a row is graded as it stands (unfinished when eval_count reached the budget the ROW
    names), but its answer had other room than the suite gives: with meta.num_predict 32000 and a
    test budget of 16000, an answer of 20,000 tokens counts as finished. The command line lists
    these rows instead of scoring them silently."""
    out = {}
    for tid, s in res.items():
        want = as_budget(tests[tid].get("budget_tokens"))
        for r in s["rows"]:
            have = named_budget(r)          # a positive whole number or None; a row that names anything else is damaged
            if have and want and have != want:
                out[(have, want)] = out.get((have, want), 0) + 1
    return out


def prompt_token_report(tests, rows, out=print):
    """Put the prompt token count the ENGINE reported (meta.prompt_tokens of a row; it includes the
    chat template) next to the two estimates each test records. The estimates were made without a
    tokenizer; this is the comparison that says how good they are, and whether prompt + budget
    really fit into num_ctx for the model that was run."""
    seen = {}
    for r in rows:
        meta = r.get("meta") if isinstance(r.get("meta"), dict) else {}
        if r.get("test_id") in tests and isinstance(meta.get("prompt_tokens"), int) and meta["prompt_tokens"] > 0:
            seen.setdefault(r.get("model"), {}).setdefault(r["test_id"], set()).add(meta["prompt_tokens"])
    if not seen:
        out("no row of these tests records meta.prompt_tokens: nothing to compare")
        return
    out("%-36s %-18s %10s %12s %10s %8s  %s" % ("model", "test", "chars/3.6", "pessimistic", "engine", "ratio",
                                               "engine + budget <= num_ctx"))
    for model in sorted(seen, key=str):
        worst = 0.0
        for tid in tests:
            if tid not in seen[model]:
                continue
            t = tests[tid]
            est = t.get("prompt_tokens_estimated") or {}
            engine = max(seen[model][tid])
            ratio = engine / est["pessimistic"] if est.get("pessimistic") else float("nan")
            worst = max(worst, ratio) if ratio == ratio else worst
            total = engine + int(t.get("budget_tokens") or 0)
            fits = "yes (%d of %d)" % (total, t["num_ctx"]) if total <= t["num_ctx"] else \
                "NO: %d tokens, num_ctx is %d" % (total, t["num_ctx"])
            out("%-36s %-18s %10s %12s %10d %8.3f  %s" % (model, tid, est.get("chars_div_3_6", "-"),
                                                        est.get("pessimistic", "-"), engine, ratio, fits))
        if worst:
            out("%-36s largest engine / pessimistic ratio: %.3f%s" % (
                model, worst, "" if worst <= 1 else "  <- the pessimistic estimate was too LOW for this tokenizer"))


def main(argv=None):
    """Exit code 0; 1 when nothing was scored (a file that cannot be read or is not what it should
    be, rows of another instance set, missing benchmark modules); 2 for a usage error; 3 when a
    cell of a test that is not annulled could not be scored."""
    args = list(sys.argv[1:] if argv is None else argv)
    if any(a in ("-h", "--help") for a in args):
        print(__doc__)
        return 0
    tokens_only = "--prompt-tokens" in args
    args = [a for a in args if a != "--prompt-tokens"]
    if len(args) != 2:
        print(__doc__)
        return 2
    if args[0].lower().endswith(".jsonl") and args[1].lower().endswith(".json"):
        args = [args[1], args[0]]                  # "results.jsonl tests.json", the order of the text checker
    try:
        doc, tests = load_suite(args[0])
        rows = read_rows(args[1])
    except InputError as e:
        print("cannot score: %s" % e)
        return 1
    strangers = rows_of_another_set(doc, rows)
    if strangers:
        print("NOT SCORED: %s holds rows generated from another instance set than %s (seed entry %r): %s. The "
              "sets share their test ids; grade each results file with the tests file it was generated from."
              % (args[1], args[0], doc.get("seed"),
                 ", ".join("%d row(s) of set %r" % (n, k) for k, n in sorted(strangers.items()))))
        return 1
    if tokens_only:
        prompt_token_report(tests, rows)
        return 0
    try:
        cells, problems = score(tests, rows)
    except BenchModulesMissing as e:
        print("cannot score: %s" % e)
        return 1
    ids = list(tests)
    bad = {(m, t) for m, t, _ in problems}
    # A cell of an annulled test is shown, but it counts nowhere - neither when it is scored nor when
    # it cannot be (until 2026-12-11 such a cell made the model INCOMPLETE and the exit code 1;
    # external audit 4.3.e)
    counted = {(m, t) for m, t in bad if not tests[t].get("annulled")}
    print("suite %s, instance set %r, %d tests; scoring rules: protocol %s (bench/scoring.py)"
          % (doc.get("suite"), doc.get("set", doc.get("seed")), len(ids), scoring.PROTOCOL_VERSION))
    annulled = [i for i in ids if tests[i].get("annulled")]
    if annulled:
        print("annulled, in no mean and no count: " + ", ".join(annulled))
    width = max([len(str(m)) for m in cells] + [5]) + 2
    print("model".ljust(width) + "".join(i.split("_")[0].rjust(6) for i in ids) + "    mean    k  status")
    budgets = {}
    for model in sorted(cells, key=str):
        res = cells[model]
        info = summarize(tests, res, sum(1 for m, _ in counted if m == model), samples_wanted(doc))
        marks = "".join(("?" if (model, i) in bad else "%.2f" % res[i]["frac"] if i in res else "-").rjust(6)
                        for i in ids)
        other = other_budgets(tests, res)
        if other:
            budgets[model] = other
        print(str(model).ljust(width) + marks
              + ("   %5.3f" % info["mean"] if info["complete"] else "       -") + info["k"].rjust(5)
              + "  " + info["status"]
              + ("; %d row(s) under ANOTHER TOKEN BUDGET, see below" % sum(other.values()) if other else ""))
    listed = [(m, i) for m in sorted(cells, key=str) for i in ids if i in cells[m] and cells[m][i]["frac"] < 1]
    if listed:
        print("\n--- cells below 1.00: why each lost sample failed ---")
    for model, tid in listed:
        s = cells[model][tid]
        print("  %s %s: %d of %d samples failed: %s" % (model, tid, len(s["failed"]), s["k"],
                                                       " | ".join(dict.fromkeys(s["failed"]))))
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
            print("  %s %s: %s%s" % (model, tid, message,
                                     " (an annulled test: in no count)" if tests[tid].get("annulled") else ""))
    return 3 if counted else 0


if __name__ == "__main__":
    sys.exit(main())
