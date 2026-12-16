#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The gate between the pilot and the pool: is Benchmark v2.0 calibrated?

    python pilot_check.py --agentic-trust                 # results_v2_<suite>.jsonl in the benchmark folder
    python pilot_check.py --dir D --agentic-isolation docker --json report.json
    python pilot_check.py --suites coding,reasoning,text  # the suites that were piloted

Before any model of the pool is run, three models go through the suites (third external review,
questions 8 and 18: two strong ones and a small one). This program reads their results files -
the same files, tests and checkers as aggregate.py, whose loading and cell scoring it uses - and
reports, per suite:

  graded by    which checker gave the verdicts, and for the agentic suite in which way: the
               verdicts the harness recorded (--agentic-trust, nothing executed) or a replay of
               the hidden tests, and where the replay ran.
  pass rates   the suite score of every pilot model and the range between them; how many tasks
               every model always passes and how many no model ever passes.
  no answer    per model, the generations that hold no answer: stand failures (a transport
               failure or the time limit of a request: ok_http false, or an "ERROR: ..." text)
               and empty replies of a call that did return.
  tokens       the output tokens of FINISHED answers as a share of the token budget, per model
               and pooled: median, 90th and 95th percentile, maximum; how many finished answers
               carry no token count; and the COUNTS the budget rule is decided by (below): the
               honest answers, how many of them are longer than 70% of the budget, how many were
               cut at it, and the bounds those counts give.
  unfinished   the share of generations that did not finish by themselves, by kind (token budget,
               engine "length", engine abort, and what else the suite's checker names), per model;
               for the ones cut at the token budget, how many look like a loop (LOOP_* below, two
               heuristics: on the tail of the text - the same lines over and over, or, where the
               tail has too few lines to tell, text that compresses to almost nothing; and, for a
               run with tools, on the tool calls the row lists in meta.calls - the last calls of
               the run repeat calls it had already made since it last changed a file, one of
               them for at least the third time).
               A generation that did not finish for another reason than the token budget or the
               engine's "length" - an engine abort, the wall clock of the agentic harness - is
               counted here and is in no count of the budget rule; the rule "stops" below
               judges how many of them a suite may hold. Where a suite holds some and stays
               within that rule, the verdict block says so in a NOTE line under the suite.
               An agentic run whose time limit passed BETWEEN two turns (meta.ended_by
               "wall_clock") is no unfinished generation - every generation in it finished,
               and it is graded on its files - and has no kind here; the report prints the
               number of such runs per model, and the rule "stops" counts them as well.
  prompt       the prompt tokens the ENGINE counted (meta.prompt_tokens, which the runners copy
               from the engine's answer; also read: prompt_eval_count) against the estimate the
               tests file records, and whether measured prompt + budget fits the context of the
               test; every long prompt (LONG_PROMPT tokens or more) is listed with both numbers;
               per model, on how many tasks the engine's count is there at all. Agentic: the
               largest prompt of any turn (meta.peak_prompt_tokens) as a share of the context.
  calls        the suite with a tool-call limit (agentic): calls used against the limit - all
               runs, and the runs that passed.

and it ends with ONE LINE PER SUITE: "OK", or "NOT OK" and every reason. The reasons, all of them
rules of this file:

  ceiling      the best pilot model scores above 95% (CEILING): the suite cannot tell strong
               models apart.
  floor        a pilot model scores 0%: the suite says nothing about that class.
  budget       THE RULE (third external review): the 95th percentile of the output length of
               honest answers is at most 70% of the token budget (BUDGET_SHARE) - which is the
               same as: AT MOST 5% (TAIL_SHARE) OF THE HONEST ANSWERS ARE LONGER THAN 70% OF THE
               BUDGET. An honest answer is a finished answer, or a generation that ran into the
               budget WITHOUT looking like a loop; the second kind counts as longer than 70%: a
               budget that cuts honest answers must not pass by leaving them out.
               THE VERDICT is read from COUNTS, with their uncertainty (fourth external review,
               3.6: a percentile of six or eighteen numbers is their maximum, so one honest
               answer at the budget used to fail a six-task suite). y of the n honest answers
               of all pilot models of the suite are longer than 70% of the budget, x of them
               cut at it. Each count gives an exact binomial bound on the share behind it, at
               90% confidence on each side (GATE_CONFIDENCE; share_bounds):
                 too tight   the data SHOW a share above 5%: a count as high as y would be seen
                             in fewer than 10% of pilots if the share were 5%. Asked of all
                             pilot models pooled and of each model alone ("too tight for M": a
                             budget that is too small for one kind of model is too small). The
                             reason names the cut answers when x alone shows it.
                 within      the data SHOW a share of at most 5%: a count as low as y would be
                             seen in fewer than 10% of pilots if the share were 5%. Only the
                             pooled answers can show this; it takes 45 honest answers without a
                             long one, 77 with one, 105 with two (answers_needed).
                 undecided   neither: TOO FEW ANSWERS. A reason too - the suite is NOT OK -, and
                             the remedy is more samples, not another budget; the reason says
                             how many answers would decide.
               The bounds are exact for independent generations that share one chance of being
               long. Tasks and models differ, so the chances differ; a count of independent
               generations with different chances spreads less than the binomial count with
               their average chance (Hoeffding 1956), so the bounds then err to the careful
               side - for "too tight" from a count of n x 5% + 1 up, which every count the
               bound calls "too tight" reaches but 1 of 1 (one generation: its count IS
               binomial) and 1 of 2; that one is "undecided" (judge_share; external audit of
               2026-12-11). The share they speak of is the average over the pilot's generations.
               EACH TEST IS MADE AT 90% BY ITSELF; THE VERDICT IS NOT. "Too tight" is asked
               several times of one suite - of every pilot model and of all pooled - and any of
               the answers decides, so the gate as a whole says "too tight" more often than one
               test does: when the share is exactly 5% for every model, in 15% to 26% of pilots
               of three models with the answers the plan gives them (18 to 30 per model), where
               each single test stays below 10%. That is a false alarm on a suite at the edge
               of the rule, never a hidden problem; the per-model tests are kept at 90% because
               a budget that is too small for one kind of model is what they are there to find
               (split three ways, their level would keep the false alarms under 10% and find
               one model with a share of 15% in 28% to 48% of pilots instead of 52% to 68%).
               "Within" is asked once and keeps its level: a suite whose share is 10% is passed
               in fewer than 0.4% of such pilots. "Undecided" is the usual verdict of a pilot
               of this size, also for a suite well inside the rule: with a share of 2% the same
               pilots say "within" in 26% to 50% of cases and "undecided" in 50% to 71%
               (selftest_aggregate_v2.py recomputes these numbers from judge_share).
               An agentic row lists the tool calls of its run (meta.calls) and not the
               conversation: a run cut at the budget is seen as a loop when its last calls
               repeat themselves (calls_look_like_loop) or its final message does; a loop
               inside one long generation is not seen, and such a run counts as honest.
               NOT JUDGED, which is a reason too: a pilot model has no honest answer to judge
               by; some finished answers carry no token count, a token count below zero, or
               no token budget to be measured against; the tests file names no token budget
               for a task.
  length       a generation was stopped by the engine with "length" before the budget was spent:
               prompt + budget did not fit the context the engine ran with.
  stops        generations that were cut by the wall clock of the agentic harness or aborted by
               the engine (every kind of unfinished generation but the token budget and the
               engine's "length", which have their own rules), and agentic runs that ended
               at their time limit between two turns (below). A suite is NOT OK when they are
               more than 10% of its generations (STOPS_SHARE; all pilot models together), or
               when there are 2 or more of them (STOPS_FEW) in a suite of 6 tasks or fewer
               (STOPS_SMALL_SUITE: longctx_code and agentic, where 10% of a pilot's 54
               generations would let five pass). The reason names the models and the tasks.
               A plain threshold, agreed with the external review of 2026-12-09 (answer 10): a
               suite in which the stand cut or lost a visible part of the generations is not
               passed in silence. One such generation in a small suite, or up to 10% in a
               large one, is left to the NOTE line.
               THE RUN THAT ENDED AT ITS TIME LIMIT BETWEEN TWO TURNS. The agentic harness
               ends a run in two ways when its wall clock runs out: it cuts the generation
               that is being written (meta.ended_by "wall_clock_cut", the kind "wall_clock"),
               or - when the limit passes between two turns - it ends the loop before the
               next request (meta.ended_by "wall_clock", TIME_LIMIT_ENDING). In the second
               case every generation finished, the run is graded on its files and has no
               kind of unfinished generation. A wall clock that is too short for the machine
               produces both, so a scored run of the second kind is one more stop of this
               rule, listed as "time_limit" (TIME_LIMIT_KIND) with its model and task. It
               stays in the counts of the budget rule and of the rule "calls": its
               generations finished. (As first written on 2026-12-09 the rule read the kinds
               of unfinished generation only: a pilot in which every agentic run ended at
               its time limit between two turns was OK. Found by the check of that day.)
               THE OTHER ENDINGS the harness records in meta.ended_by, and where this file
               sees each: final_answer and empty_turn - the model ended the run itself;
               not a stop, the run is graded on its files. tool_call_limit - the limit of
               the task, not of the stand: the rule "calls" reads the calls of passing runs
               against it, and the report prints how many runs were at the limit.
               token_budget - the rule "budget" (kind "cap"). length_cut - the rule "length".
               engine_abort and wall_clock_cut - this rule (kinds "aborted", "wall_clock").
               http_error (also a time limit that passed before the first response) and
               isolation_error - stand failures, rows without an answer or rows that are
               missing from the results file: "incomplete".
  context      measured prompt tokens + budget exceed the context of the test, or an agentic run
               is flagged meta.ctx_truncated_suspect and the flag stands (not one that is no cut
               by the owner's decision of 2026-12-16: aggregate.agentic_cut_counted).
               NOT MEASURED, which is a reason too: a task for which no row of any pilot model
               carries the engine's prompt count; a pilot model without a count of its own for
               a task on which it has a finished answer, or for a long prompt (LONG_PROMPT
               tokens or more, by the estimate of the tests file or by another model's count) -
               a prompt is not the same number of tokens for every model, and one row of the
               (model, task) pair with a count is enough; agentic: a finished run that records
               no engine prompt count, in which a conversation the engine cut could not have
               been noticed. NOT JUDGED: the tests file names no context for a task.
  calls        agentic: runs that solve the task are close to the limit of tool calls. Read from
               the calls used by PASSING runs of all pilot models, in one of two forms (external
               review of 2026-12-09, answer 9):
                 20 passing runs or more (CALLS_MIN_RUNS): their 95th percentile exceeds 70% of
                 the limit (CALLS_SHARE). A nearest-rank percentile; from 20 values on it is
                 no longer the largest one.
                 fewer than 20 passing runs: the largest value exceeds 85% of the limit
                 (CALLS_FEW_MAX) or the median exceeds 50% (CALLS_FEW_MEDIAN; nearest-rank,
                 like every percentile here). The 95th percentile of so few values is their
                 maximum, and one passing run above 70% would fail the suite; a count with
                 bounds, the form of the budget rule, would need 45 passing runs to say
                 "within", which a pilot of 54 runs has only when five runs in six pass. Every
                 value is printed, in
                 the report and in the reason.
               NOT JUDGED, which is a reason too: no pilot run passed, or a passing run records
               no tool calls or no limit.
  incomplete   a pilot model has no complete run of the suite (tasks missing, cells with different
               numbers of samples, cells that cannot be scored, rows that cannot be matched to
               the instance set of the tests file), has rows generated under other limits than
               the suite's, or has stand failures among its generations (the same runner command
               generates those samples again); fewer than three models were piloted
               (--min-models); the results file is missing, or holds no row of the sampling arm
               that was asked for.

A rule whose evidence is missing is never passed in silence: where the rows do not carry what a
rule reads, the suite is NOT OK and the reason says what is missing. Counts are read as whole
numbers whether a row carries them as numbers or as text (aggregate.whole). A token budget is a
positive whole number (aggregate.named_budget): for a row that records anything else (-1, 0,
"64k") nothing falls back to the budget of the test - with the five suites of bench/v2 such a
row is a damaged row and its cell is not scored at all. So is a row whose token count is below
zero: its model's run is "incomplete", and a finished answer with such a count is never said to
"carry no token count" - where a suite's checker lets it through, the reason says that the count
is below zero. An empty reply of a
call that did return is the model's answer - a failed sample, shown, not a reason: no runner
command would generate it again.

--arm takes the same words as aggregate.py (unpinned, vendor, vendor_declared, engine_default
and vendor_card are one arm; protocol is the other). What aggregate.py refuses, this program
refuses with it (exit code 2): a file with two sampling arms and no --arm, and a file in which
one model has rows under two sampler settings of an arm (aggregate.sampler_settings). What
aggregate.py does not score is not scored here either: rows of another instance set, cells
with a damaged row, a sample index that is not a whole number, or an agentic run without a
verdict - such a suite is "incomplete".

Percentiles are nearest-rank: the smallest value with at least q% of the values at or below it.
Nothing here is a timing verdict; seconds are not judged.

Exit code 0 when every suite is OK, 1 when one is not, 2 for a usage error, a suite that
cannot be loaded, or a row that carries a count too large to compute with (a message, no
traceback: aggregate.too_large).
"""
import argparse
import json
import math
import os
import sys
import zlib

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import aggregate as A   # noqa: E402

CEILING = 0.95
BUDGET_SHARE = 0.70
CALLS_SHARE = 0.70            # 20 passing runs or more: the 95th percentile of their tool calls, as a share of the limit
CALLS_MIN_RUNS = 20           # with fewer passing runs the percentile is the largest value: the two thresholds below
CALLS_FEW_MAX = 0.85          # ... the largest value, as a share of the limit
CALLS_FEW_MEDIAN = 0.50       # ... the median (nearest-rank)
STOPS_SHARE = 0.10            # wall-clock cuts + engine aborts: more than this share of a suite's generations is a reason
STOPS_SMALL_SUITE = 6         # ... and in a suite of this many tasks or fewer ...
STOPS_FEW = 2                 # ... this many of them are a reason
TIME_LIMIT_ENDING = "wall_clock"   # meta.ended_by of an agentic run whose time limit passed BETWEEN two turns (agentic/harness.py)
TIME_LIMIT_KIND = "time_limit"     # the name the rule "stops" lists such a run under: it has no kind of unfinished generation
PERCENTILE = 95
TAIL_SHARE = 0.05             # "the 95th percentile is at most X" says: at most this share of the answers is above X
GATE_CONFIDENCE = 0.90        # the confidence of each one-sided bound the budget rule is decided by
MIN_MODELS = 3
LONG_PROMPT = 10000           # prompts estimated or measured at this many tokens or more are listed one by one
LOOP_TAIL_CHARS = 12000       # how much of the end of the text is looked at
LOOP_MIN_LINES = 20           # with at least this many non-empty lines in the tail ...
LOOP_UNIQUE_LINES = 0.6       # ... fewer than this share of distinct lines is a loop
LOOP_MIN_CHARS = 2000         # with fewer lines, and at least this many characters in the tail ...
LOOP_ZLIB_RATIO = 0.15        # ... a compressed size below this share of the size is a loop
LOOP_CALLS_TAIL = 8           # tool calls: the last calls of a run that are looked at
LOOP_CALLS_MIN = 6            # with at least this many calls there ...
LOOP_CALLS_REPEATS = 0.75     # ... this share of them repeating an earlier call ...
LOOP_CALLS_ROUNDS = 3         # ... and one of them made for at least this many-th time is a loop
JUDGED_STOPS = ("cap", "length")  # the kinds of unfinished generation the rules "budget" and "length" judge; the rule "stops" judges the others
WRITING_TOOLS = ("write_file",)   # the tool of bench/v2/agentic/harness.py that changes the files a run works on
PATH_TOOLS = ("read_file", "list_files")  # its tools that read what a path names (call_rounds)


def percentile(values, q):
    """Nearest-rank percentile of a non-empty list."""
    values = sorted(values)
    return values[max(0, int(math.ceil(q / 100.0 * len(values))) - 1)]


# ---- a share, from a count: exact binomial bounds ------------------------------------------------
def binom_cdf(k, n, p):
    """P(X <= k) for X binomial(n, p), summed term by term (logarithms: no overflow for large n)."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 0.0
    total, lp, lq = 0.0, math.log(p), math.log(1.0 - p)
    for i in range(0, k + 1):
        total += math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq)
    return min(1.0, total)


def shown_above(x, n, share=TAIL_SHARE, confidence=GATE_CONFIDENCE):
    """x of n: do the data SHOW that the share behind the count is above `share`? Yes when a count
    of x or more would be seen with a chance below 1 - confidence if the share were `share`."""
    return n > 0 and 1.0 - binom_cdf(x - 1, n, share) < 1.0 - confidence


def shown_at_most(x, n, share=TAIL_SHARE, confidence=GATE_CONFIDENCE):
    """x of n: do the data SHOW that the share behind the count is at most `share`? Yes when a
    count of x or fewer would be seen with a chance below 1 - confidence if the share were `share`."""
    return n > 0 and binom_cdf(x, n, share) < 1.0 - confidence


def share_bounds(x, n, confidence=GATE_CONFIDENCE):
    """(lower, upper): the exact binomial (Clopper-Pearson) bounds of the share behind x of n, each
    ONE-SIDED at `confidence`: the share is at least `lower` with that confidence, and at most
    `upper` with that confidence. shown_above is "lower > share", shown_at_most "upper < share".
    (None, None) for n = 0."""
    if n <= 0:
        return None, None
    alpha = 1.0 - confidence

    def solve(f):                                # f falls from above alpha to below it on (0, 1)
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2.0
            if f(mid) > alpha:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2.0
    lower = 0.0 if x <= 0 else 1.0 - solve(lambda q: 1.0 - binom_cdf(x - 1, n, 1.0 - q))
    upper = 1.0 if x >= n else solve(lambda p: binom_cdf(x, n, p))
    return lower, upper


def answers_needed(x, share=TAIL_SHARE, confidence=GATE_CONFIDENCE, limit=100000):
    """The smallest number of answers among which a count of x shows a share of at most `share`
    (shown_at_most): 45 for none, 77 for one, 105 for two at the defaults. None beyond `limit`."""
    n = x + 1
    while n <= limit:
        if shown_at_most(x, n, share, confidence):
            return n
        n += 1
    return None


def judge_share(x, n, share=TAIL_SHARE, confidence=GATE_CONFIDENCE):
    """"above" | "within" | "undecided": what x of n shows about the share behind the count.
    One count is "undecided" whatever the binomial bound says: 1 of 2. There, generations with
    different chances (0.10 and 0.00, an average of 5%) see a count as high as 1 in 10.0% of
    pilots - not fewer than 10%, as the bound promises; Hoeffding's theorem, which the head of
    this file leans on, holds from a count of n x share + 1 up, and 1 is below 1.1 there. A
    search of every n up to 200 finds no other such count, and none on the side of "within"
    up to 400 (external audit of 2026-12-11, 1.7). "Undecided" is not OK either: the remedy
    is more samples."""
    if n == 2 and x == 1 and abs(share - TAIL_SHARE) < 1e-12 and abs(confidence - GATE_CONFIDENCE) < 1e-12:
        return "undecided"
    if shown_above(x, n, share, confidence):
        return "above"
    if shown_at_most(x, n, share, confidence):
        return "within"
    return "undecided"


def text_parts(row):
    """[the reasoning, the tail of the last generation, the response]: the parts of what the model
    wrote that the row holds, in the order they were written; a part the row does not hold is
    left out. The reasoning is the engine's reasoning field, if the row has one. Since 2026-12-11
    (external audit, 1.3) also what a row keeps of the reasoning in meta: the tail of the engine's
    reasoning field (meta.thinking_tail - the single-turn runner on Ollama keeps the field only
    when the response is empty, so a loop in it next to a short response at the budget was read
    as an honest cut), and the tail of the last generation of an agentic run
    (meta.last_generation_tail). A tail is read only when the response does not already hold it,
    and the response is left out when the tail of the last generation holds it: the same text
    kept twice is one part, not two."""
    meta = A._meta(row)
    resp = row.get("response") if isinstance(row.get("response"), str) else ""

    def unseen(t):
        return isinstance(t, str) and bool(t.strip()) and t.strip() not in resp
    think = row.get("thinking")
    if not (isinstance(think, str) and think):
        think = meta.get("thinking_tail") if unseen(meta.get("thinking_tail")) else None
    last = meta.get("last_generation_tail") if unseen(meta.get("last_generation_tail")) else None
    if last is not None and resp.strip() and resp.strip() in last:
        resp = ""                                 # the tail of the last generation holds the response
    return [p for p in (think, last, resp) if isinstance(p, str) and p]


def row_text(row):
    """What the model wrote, as one text: the parts of text_parts, the response last."""
    return "\n".join(text_parts(row))


def looks_like_loop(text):
    """The tail of the text repeats itself. A heuristic, used for one thing only: to tell a
    generation that ran into the token budget while repeating itself from one that was still
    saying new things."""
    tail = (text or "")[-LOOP_TAIL_CHARS:]
    lines = [ln.strip() for ln in tail.splitlines() if ln.strip()]
    if len(lines) >= LOOP_MIN_LINES:
        # enough lines to judge by: the same lines over and over. Lines that differ - a long
        # enumeration, say - are not a loop here, however alike they look.
        return len(set(lines)) / float(len(lines)) < LOOP_UNIQUE_LINES
    raw = tail.encode("utf-8", "replace")
    return len(raw) >= LOOP_MIN_CHARS and len(zlib.compress(raw, 9)) / float(len(raw)) < LOOP_ZLIB_RATIO


def judgeable(text):
    """The tail of the text is long enough for looks_like_loop to judge by: LOOP_MIN_LINES
    non-empty lines, or LOOP_MIN_CHARS characters. A shorter text is never a loop on its own."""
    tail = (text or "")[-LOOP_TAIL_CHARS:]
    return (len([ln for ln in tail.splitlines() if ln.strip()]) >= LOOP_MIN_LINES
            or len(tail.encode("utf-8", "replace")) >= LOOP_MIN_CHARS)


def text_looks_like_loop(row):
    """The text the row holds ends in a loop (looks_like_loop), judged for the careful side - a
    loop that is not there would take a cut answer out of the budget rule, which can let a budget
    pass. Two views must agree:
    - the last part of text_parts that is long enough to judge on its own (judgeable) - the end
      of the generation - looks like a loop by itself. A reasoning that drafts the answer and a
      response that copies the draft (whole, or cut at the cap a few lines before its end) look
      like one text said twice when they are joined, though neither part repeats itself; and a
      loop the model left behind in its reasoning, after which it wrote new text until the
      budget ran out, is no generation that ran into the budget while repeating itself. A short
      response ("42") is no view at all: then the part before it decides;
    - the parts joined (row_text) look like a loop too - or the text that was judged before
      2026-12-11 does: the field thinking and the response, without the meta tails. So a row that
      holds no meta tail is a loop only where it was one before, and a response that loops after a
      long reasoning tail is still one: 12,000 characters of new reasoning in front of it fill the
      window of looks_like_loop and would hide a looping answer of a few hundred lines (integration
      of the fixes, 2026-12-12: the runners write meta.thinking_tail next to every answer of a
      reasoning model).
    When no part is judgeable, there is no loop. Where the views disagree the run counts as an
    honest answer the budget cut, which can only make a budget look tighter (NOT OK: a person
    looks), never pass one (external audit of 2026-12-11, 1.3: the reader of meta.thinking_tail
    must not make loops out of texts read side by side). KNOWN LIMIT: a row that keeps the
    reasoning glued in front of the answer in its response (meta.answer_field
    "reasoning_content+content", the llama.cpp runners) is one part, which nothing here can split:
    a draft the answer copies can still look like a loop there."""
    parts = text_parts(row)
    before = "\n".join(x for x in (row.get("thinking"), row.get("response")) if isinstance(x, str) and x)
    if not (looks_like_loop("\n".join(parts)) or looks_like_loop(before)):
        return False
    for part in reversed(parts):
        if judgeable(part):
            return looks_like_loop(part)
    return False


def call_rounds(calls):
    """[1, 2, 1, 3, ...] for the tool calls a run EXECUTED, in order: the how-manieth time the
    call was made since the run last changed a file (1: a new call; 2 or more: a repeat).

    calls: meta.calls of an agentic row, as bench/v2/agentic/harness.py writes it - one entry per
    tool call, {"n": its number, "tool", "ok", "path" (where the call names one), "error" (the first
    line of the message, for a call that failed), ...}; an entry without a number is a call that was
    not executed (the limit was reached) and is left out. The row does not hold the arguments or
    the results, so "the same call" is judged by what it does hold, and only where it is safe:
    a call is a REPEAT when it changed nothing - any call but a successful write - and the same
    tool, path, outcome and error message were already seen SINCE THE LAST SUCCESSFUL WRITE. The
    files were the same then, so the call returned what it had returned before. Two failed calls
    with different messages are different calls: something changed between them. A successful
    write is never a repeat (its content is not in the row) and starts the memory afresh: write,
    test, write, test is work, not a loop.
    A successful call of a tool that names a path (PATH_TOOLS) whose entry holds NO path is a new
    call every time, and is not remembered: the harness takes the path from the argument "path"
    or from its aliases (file, filename, directory) but writes entry["path"] only from "path", so
    six reads of six files through an alias looked like one file read six times - a loop that was
    not there, which took a cut answer out of the budget rule (external audit of 2026-12-11, 1.3).
    A failed such call keeps its error message, which names what failed."""
    seen, out = {}, []
    for entry in calls if isinstance(calls, (list, tuple)) else ():
        if not isinstance(entry, dict) or A.whole(entry.get("n")) is None:
            continue
        ok = bool(entry.get("ok"))
        if ok and entry.get("tool") in WRITING_TOOLS:
            seen = {}
            out.append(1)
            continue
        if ok and entry.get("tool") in PATH_TOOLS and not isinstance(entry.get("path"), str):
            out.append(1)
            continue
        mark = (str(entry.get("tool")), str(entry.get("path")), ok, None if ok else str(entry.get("error")))
        seen[mark] = seen.get(mark, 0) + 1
        out.append(seen[mark])
    return out


def repeated_calls(calls):
    """[True | False, ...] for the tool calls a run EXECUTED, in order: is the call a repeat - made
    for the second time or more since the run last changed a file (call_rounds)?"""
    return [n > 1 for n in call_rounds(calls)]


def calls_look_like_loop(calls):
    """The run ended going round in circles: of its last LOOP_CALLS_TAIL executed tool calls - at
    least LOOP_CALLS_MIN of them - LOOP_CALLS_REPEATS or more are repeats, AND one of them was
    made for at least the LOOP_CALLS_ROUNDS-th time (call_rounds). A heuristic, used like
    looks_like_loop: to tell a run that spent its token budget in circles from one that was
    still working. The second condition is a judgement, made for the careful side: a run that
    read six files and then read each of them ONCE more before its first write ends on six
    repeats, and reading one's sources a second time is not yet a circle - cut at the budget
    there, it stays an honest answer the budget cut and counts against the budget. A call made
    a third time with nothing changed in between is a circle. False for a row that lists no
    calls. The thresholds have not been tried on real runs; the pilot is their first."""
    tail = call_rounds(calls)[-LOOP_CALLS_TAIL:]
    return (len(tail) >= LOOP_CALLS_MIN and sum(1 for n in tail if n > 1) >= LOOP_CALLS_REPEATS * len(tail)
            and max(tail) >= LOOP_CALLS_ROUNDS)


def run_looks_like_loop(row):
    """What the row holds of the generation looks like a loop: its text (the reasoning and the
    response: text_looks_like_loop), or - a run with tools - the list of its tool calls (meta.calls).
    -> None | "text" | "tool calls"."""
    if text_looks_like_loop(row):
        return "text"
    if calls_look_like_loop(A._meta(row).get("calls")):
        return "tool calls"
    return None


def budget_of(test, row):
    """The token budget the generation ran under: what the row records, else the test's. None when
    the row names something that is no budget (not a positive whole number: aggregate.named_budget)
    - nothing falls back to the budget of the test for such a row - or when neither names one."""
    have, wrong = A.named_budget(row)
    if wrong is not None:
        return None
    return have or A._count(test.get("budget_tokens"))


def prompt_tokens_measured(row):
    """Prompt tokens the ENGINE counted for a single-turn row, or None: meta.prompt_tokens (the
    runners copy the engine's count there), else the engine's own field name on the row or in
    meta. Read as a whole number (aggregate.whole): 70000, "70000" and 70000.0 are one count."""
    meta = A._meta(row)
    for v in (meta.get("prompt_tokens"), row.get("prompt_eval_count"), meta.get("prompt_eval_count")):
        n = A._count(v)
        if n:
            return n
    return None


def peak_prompt_tokens(row):
    """Agentic: the largest prompt the engine counted in any turn of the run
    (meta.peak_prompt_tokens; meta.prompt_tokens of such a row is the SUM over the turns), or
    None when the row records none."""
    return A._count(A._meta(row).get("peak_prompt_tokens"))


def prompt_tokens_estimated(test):
    """The estimate the tests file records for a prompt (the pessimistic one where there are two)."""
    est = test.get("prompt_tokens_estimated")
    if isinstance(est, dict):
        est = est.get("pessimistic") or est.get("chars_div_3_6")
    if est is None:
        est = test.get("prompt_tokens_est")
    return est if isinstance(est, (int, float)) and not isinstance(est, bool) and est > 0 else None


def is_stand_failure(row):
    """The row holds no answer because the STAND failed: a transport failure or the time limit of
    the request (ok_http false, or the runners' "ERROR: ..." text). The same runner command
    generates such a sample again. An empty reply of a call that returned is not one."""
    resp = row.get("response")
    return row.get("ok_http") is False or (isinstance(resp, str) and resp.startswith("ERROR:"))


def _first(items, n=3):
    """"a, b, c" or "a, b, c and 4 more" for a list of names."""
    items = list(items)
    return ", ".join(items[:n]) + (" and %d more" % (len(items) - n) if len(items) > n else "")


def _share(values):
    if not values:
        return None
    return {"n": len(values), "median": percentile(values, 50), "p90": percentile(values, 90),
            "p95": percentile(values, PERCENTILE), "max": max(values)}


def stops_exceeded(n, generations, tasks):
    """The rule "stops": n generations of a suite were cut by the wall clock or aborted by the engine,
    or are runs that ended at their time limit between two turns (ended_at_time_limit), of
    `generations` in all, in a suite of `tasks` tasks. True when that is more than STOPS_SHARE of the
    generations, or STOPS_FEW or more in a suite of STOPS_SMALL_SUITE tasks or fewer."""
    if n <= 0:
        return False
    return n > STOPS_SHARE * generations + 1e-9 or (tasks <= STOPS_SMALL_SUITE and n >= STOPS_FEW)


def ended_at_time_limit(row):
    """True for a run whose time limit passed BETWEEN two turns: the agentic harness ended the loop there
    (meta.ended_by TIME_LIMIT_ENDING), every generation of the run had finished, and the run is graded on
    its files. Such a run has no kind of unfinished generation; the rule "stops" counts it as one more
    stop, under the name TIME_LIMIT_KIND. A stand failure is no such run: it holds no answer, and a
    pilot that holds one is "incomplete"."""
    return not is_stand_failure(row) and A._meta(row).get("ended_by") == TIME_LIMIT_ENDING


def _stops_said(kinds):
    """What the generations the rule "stops" counted are, in words. kinds: {kind: number}. The runs that
    ended at their time limit between two turns are named when there are some (TIME_LIMIT_KIND)."""
    if kinds.get(TIME_LIMIT_KIND):
        return ("were cut by the wall clock or aborted by the engine, or are runs that ended at their time limit "
                "between two turns")
    return "were cut by the wall clock or aborted by the engine"


def _stops_counted(kinds):
    """The last sentence of the NOTE line: in which other counts the generations of the rule "stops" are.
    A generation that was cut or aborted is in no count of the budget rule; a run that ended at its time
    limit between two turns is in every count it would be in otherwise - its generations finished."""
    limit, all_of_them = kinds.get(TIME_LIMIT_KIND, 0), sum(kinds.values())
    if not limit:
        return "they are in no count of the budget rule."
    stays = "a run that ended at its time limit stays in the counts of the other rules: its generations finished."
    return stays if limit == all_of_them else "the cut and the aborted ones are in no count of the budget rule; " + stays


def calls_judgement(pairs):
    """The rule "calls" on the passing runs of a suite. pairs: [(calls used, limit), ...], one per passing run.
    -> {"passing_runs": n, "form": "percentile" (CALLS_MIN_RUNS runs or more) | "few runs" | None (no run),
        "p95", "max", "median": shares of the limit (nearest-rank), "values": [[used, limit], ...] in rising
        order of the share, "exceeded": [what is above its threshold, ...] - empty when the rule is kept}."""
    pairs = sorted(([int(u), int(l)] for u, l in pairs), key=lambda p: (p[0] / float(p[1]), p[0], p[1]))
    shares = [u / float(l) for u, l in pairs]
    out = {"passing_runs": len(pairs), "form": None, "p95": None, "max": None, "median": None, "values": pairs, "exceeded": []}
    if not pairs:
        return out
    out.update(p95=percentile(shares, PERCENTILE), max=max(shares), median=percentile(shares, 50))
    if len(pairs) >= CALLS_MIN_RUNS:
        out["form"] = "percentile"
        if out["p95"] > CALLS_SHARE + 1e-12:
            out["exceeded"].append("p95")
    else:
        out["form"] = "few runs"
        if out["max"] > CALLS_FEW_MAX + 1e-12:
            out["exceeded"].append("max")
        if out["median"] > CALLS_FEW_MEDIAN + 1e-12:
            out["exceeded"].append("median")
    return out


def _calls_values(pairs):
    """"9, 9, 17 of 20" for [[9, 20], [9, 20], [17, 20]]; "9/20, 14/25" when the runs had different limits."""
    limits = sorted(set(l for _, l in pairs))
    if len(limits) == 1:
        return "%s of %d" % (", ".join("%d" % u for u, _ in pairs), limits[0])
    return ", ".join("%d/%d" % (u, l) for u, l in pairs)


def _stops_where(where):
    """"strong-a: s04 (aborted), s05 (wall_clock) x2; small: s01 (aborted)" - the models and tasks of the
    generations the rule "stops" counts. where: {model: [(test id, kind), ...]}."""
    out = []
    for model in sorted(where, key=lambda m: (m.lower(), m)):
        seen = {}
        for tid, kind in where[model]:
            seen[(tid, kind)] = seen.get((tid, kind), 0) + 1
        out.append("%s: %s" % (model, _first(["%s (%s)%s" % (tid, kind, " x%d" % n if n > 1 else "")
                                               for (tid, kind), n in sorted(seen.items())], 8)))
    return "; ".join(out)


def budget_counts(finished, honest_cut):
    """The counts the budget rule is decided by, for the honest answers of one model or of all pilot
    models. finished: the output length of every finished answer as a share of its budget;
    honest_cut: the generations cut at the budget that do not look like a loop - honest answers
    too, and longer than BUDGET_SHARE of the budget by what happened to them.
    -> {"honest": n, "long": y of them longer than BUDGET_SHARE of the budget, "cut": x of those cut
    at the budget, "long_bounds" / "cut_bounds": [lower, upper] of the share behind each count
    (share_bounds), "long_shows" / "cut_shows": "above" | "within" | "undecided" (judge_share; None
    when there is no honest answer)}."""
    n = len(finished) + honest_cut
    over = sum(1 for share in finished if share > BUDGET_SHARE + 1e-12) + honest_cut
    return {"honest": n, "long": over, "cut": honest_cut,
            "long_bounds": list(share_bounds(over, n)), "cut_bounds": list(share_bounds(honest_cut, n)),
            "long_shows": judge_share(over, n) if n else None, "cut_shows": judge_share(honest_cut, n) if n else None}


def _too_tight(c, whose):
    """The sentence of a "budget: too tight" reason, from the counts that show it (budget_counts)."""
    conf, allowed, share = round(100 * GATE_CONFIDENCE), round(100 * TAIL_SHARE), round(100 * BUDGET_SHARE)
    if c["cut_shows"] == "above":
        return ("the budget cut %d of %s %d honest answers (generations that ran into it without looking like a loop): "
                "with %d%% confidence it cuts at least %.1f%% of such answers, and the rule allows %d%% of them to be longer "
                "than %d%% of the budget" % (c["cut"], whose, c["honest"], conf, 100 * c["cut_bounds"][0], allowed, share))
    return ("%d of %s %d honest answers are longer than %d%% of the budget (%d of them cut at it): with %d%% confidence "
            "the share of such answers is at least %.1f%%, and the rule allows %d%% - the %dth percentile of the answer "
            "length is above %d%% of the budget" % (c["long"], whose, c["honest"], share, c["cut"], conf,
                                                     100 * c["long_bounds"][0], allowed, PERCENTILE, share))


def _undecided(c, whose):
    """The sentence of a "budget: undecided" reason (budget_counts of all pilot models)."""
    conf, allowed, share = round(100 * GATE_CONFIDENCE), round(100 * TAIL_SHARE), round(100 * BUDGET_SHARE)
    need = answers_needed(c["long"])
    return ("too few answers: %d of %s %d honest answers are longer than %d%% of the budget (%d of them cut at it); with "
            "%d%% confidence on each side the share of such answers is at least %.1f%% and at most %.1f%%, which shows "
            "neither that it is above %d%% nor that it is at most %d%%. More samples of this suite decide it, not another "
            "budget: %s" % (c["long"], whose, c["honest"], share, c["cut"], conf, 100 * c["long_bounds"][0],
                            100 * c["long_bounds"][1], allowed, allowed,
                            "with %d such answer(s), %d honest answers in all show a share of at most %d%%"
                            % (c["long"], need, allowed) if need else "no number of answers within reach would"))


def check_suite(suite, per_model, min_models=MIN_MODELS, expected=(), arm=None, arms_in_file=None):
    """per_model: aggregate.score_suite(...) of the pilot's rows; None when the suite has no
    results file; empty when the file holds no row (of the sampling arm that was asked for).
    expected: the models of the pilot (those with rows in any suite); one without rows here is a
    reason. arm, arms_in_file: the arm that was asked for and {arm: rows} of the file, for the
    message when no row is left. -> the report of one suite; report["reasons"] is empty when the
    suite is OK."""
    rep = {"suite": suite.name, "tasks": len(suite.ids), "graded_by": suite.source, "models": {}, "reasons": [], "notes": []}
    if per_model is None:
        rep["reasons"].append("incomplete: no results file, no row")
        return rep
    if not per_model:
        held = ", ".join("%s %d" % (a, n) for a, n in sorted((arms_in_file or {}).items()))
        rep["reasons"].append("incomplete: no row of sampling arm %r (the file holds: %s)" % (arm, held) if arm and held
                              else "incomplete: the results file holds no row")
        return rep
    names = sorted(per_model, key=lambda m: (m.lower(), m))
    # a suite of multi-turn runs under a tool-call limit (the agentic suite): its prompt grows from
    # turn to turn, its rows record the largest one, and its calls are judged against the limit
    multi = any(A._count(t.get("max_tool_calls")) for t in suite.tests if not t.get("annulled"))
    rep["tool_call_limit_suite"] = multi
    for model in sorted(set(expected) - set(per_model), key=lambda m: (m.lower(), m)):
        rep["reasons"].append("incomplete: %s has no rows in this suite" % model)
    # the two numbers of the tests file that the budget rule and the context rule are measured against
    for rule, key, what in (("budget", "budget_tokens", "token budget"), ("context", "num_ctx", "context")):
        bare = [t for t in suite.ids if not A._count(suite.by_id[t].get(key))]
        if bare:
            rep["reasons"].append("%s: not judged - the tests file names no %s for %d task(s) (%s)"
                                  % (rule, what, len(bare), _first(bare)))
    pooled, pooled_cut, always, never, tight_for = [], 0, 0, 0, []
    worst_ctx, ratio_max, lengths, suspects, pressure = None, None, 0, 0, 0
    peak_over = None                              # agentic: the largest prompt of a turn above the task's num_ctx
    passing_calls_all, limit_seen, passing_unjudged = [], None, 0
    passing_pairs_all = []                        # (calls used, limit) of every passing run: what the rule "calls" reads
    other_stops, generations_all = {}, 0          # what the rule "stops" counts, by kind (wall-clock cuts, engine aborts, runs
                                                  # that ended at their time limit between two turns); all generations
    other_where = {}                              # ... and where they are: {model: [(test id, kind), ...]}
    counts = {}                                   # (model, test id) -> the engine's prompt counts of its rows
    answered = set()                              # (model, test id) with at least one finished answer
    for model in names:
        entry = per_model[model]
        summary = A.summarize_suite(suite, entry)
        # rows the engine's context cut: since 2026-12-11 aggregate.py does not score their cells (an error of the
        # cell, "ctx_cut"), so they are counted here and not among the samples below; since 2026-12-16 ctx_cut holds
        # only flags that stand, and a flagged run that is no cut is scored (aggregate.agentic_cut_counted)
        suspects += sum((entry.get("ctx_cut") or {}).values())
        finished, honest_cut, kinds, loops, generations = [], 0, {}, 0, 0
        loops_by_calls = 0                        # of the loops: seen in the list of tool calls, not in the text
        uncounted, failures, empty = [], 0, 0     # finished answers without a token count; stand failures; empty replies
        negative = []                             # finished answers whose token count is below zero (a damaged row)
        unbudgeted = []                           # finished answers with a token count and no budget to measure it against
        calls, passing_calls, at_limit, runs, unjudged = [], [], 0, 0, []
        time_limits = 0                           # runs that ended at their time limit between two turns
        peaks, blind = [], []                     # agentic: largest prompt / context; finished runs with no prompt count
        for tid in suite.ids:
            cell = entry["cells"].get(tid)
            if cell is None:
                continue
            test = suite.by_id[tid]
            ctx = A._count(test.get("num_ctx"))
            for s in cell["samples"]:
                row = s["row"]
                meta = A._meta(row)
                generations += 1
                if not s["usable"]:
                    if is_stand_failure(row):
                        failures += 1
                    else:
                        empty += 1
                budget = budget_of(test, row)
                tokens = A._count(row.get("eval_count"))
                if s["kind"]:
                    kinds[s["kind"]] = kinds.get(s["kind"], 0) + 1
                    if s["kind"] not in JUDGED_STOPS:
                        other_stops[s["kind"]] = other_stops.get(s["kind"], 0) + 1
                        other_where.setdefault(model, []).append((tid, s["kind"]))
                    if s["kind"] == "cap":
                        # a loop in the text the row holds, or - a run with tools - in the list of its
                        # tool calls (meta.calls); anything else that ran into the budget is an honest
                        # answer the budget cut
                        seen_in = run_looks_like_loop(row)
                        if seen_in:
                            loops += 1
                            loops_by_calls += 1 if seen_in == "tool calls" else 0
                        else:
                            honest_cut += 1
                    elif s["kind"] == "length":
                        lengths += 1
                elif s["usable"]:
                    answered.add((model, tid))
                    if tokens and budget:
                        finished.append(tokens / float(budget))
                    elif tokens:
                        unbudgeted.append(tid)
                    elif (A.whole(row.get("eval_count")) or 0) < 0:
                        # a count below zero is not "no count": the row is damaged. The five checkers of
                        # bench/v2 name such a row and its cell is not scored at all, so this line is
                        # reached only for a suite whose checker does not ask (a constructed one)
                        negative.append(tid)
                    else:
                        uncounted.append(tid)
                if not s["kind"] and ended_at_time_limit(row):
                    # the run's time limit passed between two turns: no unfinished generation and no
                    # kind, so nothing above took it for a stop. One more stop of the rule "stops";
                    # the run stays in the counts of the budget rule (above) and of the rule "calls"
                    time_limits += 1
                    other_stops[TIME_LIMIT_KIND] = other_stops.get(TIME_LIMIT_KIND, 0) + 1
                    other_where.setdefault(model, []).append((tid, TIME_LIMIT_KIND))
                if multi:
                    peak = peak_prompt_tokens(row)
                    if peak:
                        if ctx:
                            peaks.append(peak / float(ctx))
                            if peak > ctx:
                                # a prompt larger than the suite's context: the run had another context than
                                # the suite's (external audit of 2026-12-11, 1.4)
                                over = (peak - ctx, model, tid, peak, ctx)
                                peak_over = max(peak_over, over) if peak_over else over
                    elif s["usable"] and not s["kind"]:
                        blind.append(tid)
                    if meta.get("ctx_pressure"):
                        pressure += 1
                else:
                    measured = prompt_tokens_measured(row)
                    if measured:
                        counts.setdefault((model, tid), []).append(measured)
                        est = prompt_tokens_estimated(test)
                        if est:
                            ratio_max = max(ratio_max or 0.0, measured / float(est))
                        if ctx and budget and measured + budget > ctx:
                            over = (measured + budget - ctx, model, tid, measured, budget, ctx)
                            worst_ctx = max(worst_ctx, over) if worst_ctx else over
                if meta.get("ctx_truncated_suspect") and A.agentic_cut_counted(test, row) is None:
                    # a flag that stands; one that is no cut by the owner's decision of 2026-12-16 (a run of
                    # llama.cpp that could not have reached the window) is scored like any other run
                    suspects += 1
                if multi and not is_stand_failure(row):
                    used = A.calls_used(row)
                    limit = A._count(meta.get("max_tool_calls")) or A._count(test.get("max_tool_calls"))
                    if used is not None and limit:
                        limit_seen = limit
                        runs += 1
                        calls.append(used / float(limit))
                        at_limit += 1 if used >= limit else 0
                        if s["ok"]:
                            passing_calls.append(used / float(limit))
                            passing_pairs_all.append((used, limit))
                    elif s["ok"]:
                        unjudged.append(tid)
        judged = finished + [1.0] * honest_cut
        mine = budget_counts(finished, honest_cut)
        rep["models"][model] = {
            "status": summary["status"], "complete": summary["complete"], "k": [summary["k_min"], summary["k_max"]],
            "pass_rate": summary["mean"] if summary["complete"] else summary["partial_mean"],
            "generations": generations, "stand_failures": failures, "empty_replies": empty,
            "unfinished": kinds, "cap_loops": loops, "cap_loops_seen_in_tool_calls": loops_by_calls, "cap_not_loops": honest_cut,
            "runs_ended_at_time_limit": time_limits,
            "finished_tokens_share": _share(finished), "finished_without_token_count": len(uncounted),
            "finished_with_negative_token_count": len(negative),
            "finished_without_budget": len(unbudgeted),
            # the counts the budget rule reads; the nearest-rank percentile next to them is information
            "budget_counts": mine, "p95_with_cut_offs": percentile(judged, PERCENTILE) if judged else None,
            "tasks_with_prompt_count": None if multi else sum(1 for t in suite.ids if (model, t) in counts),
            "tasks_attempted": sum(1 for t in suite.ids if t in entry["cells"]),
            "peak_prompt_share_max": max(peaks) if peaks else None, "runs_without_prompt_count": len(blind) if multi else None,
            "calls_share": _share(calls), "passing_calls_share": _share(passing_calls), "runs": runs, "runs_at_limit": at_limit,
            "passing_runs_without_calls": len(unjudged) if multi else None,
        }
        pooled += finished
        pooled_cut += honest_cut
        generations_all += generations
        passing_calls_all += passing_calls
        passing_unjudged += len(unjudged)
        if not summary["complete"]:
            rep["reasons"].append("incomplete: %s - %s" % (model, summary["status"]))
        if entry["conditions"]:
            rep["reasons"].append("incomplete: %s has rows generated under other limits than the suite's (%s)" % (
                model, "; ".join("%s in %d row(s)" % (w, n) for w, n in sorted(entry["conditions"].items()))))
        if failures:
            rep["reasons"].append(
                "incomplete: %d of the %d generation(s) of %s hold no answer because the stand failed (a transport "
                "failure or the time limit of a request) - the same runner command generates those samples again"
                % (failures, generations, model))
        # the budget rule, asked of this model alone: only "too tight" can be shown by one model's
        # answers (a share of at most 5% takes 45 answers or more; that is asked of all models pooled)
        if mine["long_shows"] == "above":
            tight_for.append(model)
            rep["reasons"].append("budget: too tight for %s - %s" % (model, _too_tight(mine, "its")))
        if negative:
            rep["reasons"].append("budget: not judged - %d finished answer(s) of %s carry a token count below zero (%s): "
                                  "no engine counted that, the rows are damaged"
                                  % (len(negative), model, _first(sorted(set(negative)))))
        if uncounted:
            rep["reasons"].append("budget: not judged - %d finished answer(s) of %s carry no token count (%s)"
                                  % (len(uncounted), model, _first(sorted(set(uncounted)))))
        elif not mine["honest"] and not unbudgeted and not negative:
            rep["reasons"].append("budget: not judged - %s has no finished answer with a token count" % model)
        if unbudgeted:
            rep["reasons"].append("budget: not judged - %d finished answer(s) of %s have no token budget to be measured "
                                  "against (%s)" % (len(unbudgeted), model, _first(sorted(set(unbudgeted)))))
        if blind:
            rep["reasons"].append(
                "context: not measured - %d finished run(s) of %s record no engine prompt count (%s): a conversation "
                "the engine cut could not have been noticed" % (len(blind), model, _first(sorted(set(blind)))))
        if unjudged:
            rep["reasons"].append("calls: not judged - %d passing run(s) of %s record no tool calls or no limit (%s)"
                                  % (len(unjudged), model, _first(sorted(set(unjudged)))))
        if empty:
            rep["notes"].append("%s gave %d empty repl%s: failed samples, which no runner command generates again"
                                % (model, empty, "y" if empty == 1 else "ies"))
    rates = [(rep["models"][m]["pass_rate"], m) for m in names if rep["models"][m]["pass_rate"] is not None]
    rep["pass_rate_range"] = [min(rates)[0], max(rates)[0]] if rates else None
    for tid in suite.ids:
        ps = [per_model[m]["cells"][tid]["p"] for m in names if tid in per_model[m]["cells"]]
        if len(ps) == len(names):
            always += 1 if all(p == 1 for p in ps) else 0
            never += 1 if all(p == 0 for p in ps) else 0
    rep["tasks_always_passed_by_all"], rep["tasks_never_passed_by_any"] = always, never
    # Generations that did not finish for another reason than the token budget or the engine's
    # "length" (an engine abort, the agentic wall clock): they are in no count of the budget rule,
    # and the rule "stops" says how many a suite may hold (stops_exceeded). Within the rule they
    # are not a reason; the verdict block then says in a NOTE that there are some. The same rule
    # counts the runs that ended at their time limit between two turns (ended_at_time_limit, the
    # kind name TIME_LIMIT_KIND); those stay in the counts of the other rules.
    n_stops = sum(other_stops.values())
    rep["other_stops"] = {"kinds": other_stops, "n": n_stops, "generations": generations_all,
                          "share": n_stops / float(generations_all) if generations_all else None,
                          "share_allowed": STOPS_SHARE,
                          "count_allowed": STOPS_FEW - 1 if len(suite.ids) <= STOPS_SMALL_SUITE else None,
                          "where": dict((m, [list(x) for x in v]) for m, v in other_where.items()),
                          "exceeded": stops_exceeded(n_stops, generations_all, len(suite.ids))}
    rep["pooled_finished_tokens_share"] = _share(pooled)
    judged = pooled + [1.0] * pooled_cut
    rep["pooled_p95_with_cut_offs"] = percentile(judged, PERCENTILE) if judged else None
    # ---- the budget rule on the honest answers of all pilot models: counts, bounds, verdict ----
    everyone = budget_counts(pooled, pooled_cut)
    rep["budget_counts"] = everyone
    rep["budget_rule"] = {"longer_than_share_of_budget": BUDGET_SHARE, "share_allowed": TAIL_SHARE, "confidence": GATE_CONFIDENCE,
                          "answers_needed_at_this_count": answers_needed(everyone["long"]) if everyone["honest"] else None}
    if not everyone["honest"]:
        rep["budget_verdict"] = "not judged"
    elif tight_for or everyone["long_shows"] == "above":
        rep["budget_verdict"] = "too tight"
    else:
        rep["budget_verdict"] = everyone["long_shows"]            # "within" or "undecided"
    rep["prompt_measured_over_estimate_max"] = ratio_max
    # ---- the engine's prompt counts, task by task (single-turn suites) ----
    # A task nobody counted is not measured. Where others did count it, a model still needs its
    # own count when it has a finished answer on the task, or when the prompt is long: a prompt is
    # not the same number of tokens for every model. (A short prompt on which a model has only
    # generations the engine aborted or the stand lost is left to the other models' counts.)
    rep["long_prompts"], unmeasured, model_missing = [], [], {}
    for tid in (() if multi else suite.ids):
        test = suite.by_id[tid]
        attempted = [m for m in names if tid in per_model[m]["cells"]]
        counted = [m for m in attempted if (m, tid) in counts]
        if not attempted:
            continue                              # nobody ran it: "incomplete" says so
        if not counted:
            unmeasured.append(tid)
            continue
        got = [n for m in counted for n in counts[(m, tid)]]
        est = prompt_tokens_estimated(test)
        is_long = max(max(got), est or 0) >= LONG_PROMPT
        if is_long:
            budget, ctx = budget_of(test, {}), A._count(test.get("num_ctx"))
            rep["long_prompts"].append({"test": tid, "estimate": est, "engine_min": min(got), "engine_max": max(got),
                                        "budget": budget, "num_ctx": ctx,
                                        "fits": (max(got) + budget <= ctx) if ctx and budget else None,
                                        "models_without_count": [m for m in attempted if m not in counted]})
        for m in attempted:
            if m not in counted and (is_long or (m, tid) in answered):
                model_missing.setdefault(m, []).append(tid)
    rep["tasks_without_prompt_count"] = unmeasured
    rep["call_limit"] = limit_seen
    rep["passing_calls_share"] = _share(passing_calls_all)
    rep["passing_runs_above_calls_share"] = sum(1 for c in passing_calls_all if c > CALLS_SHARE + 1e-12)
    rep["calls_rule"] = calls_judgement(passing_pairs_all)
    if len(names) < min_models:
        rep["reasons"].append("incomplete: %d model(s) piloted, the pilot is %d" % (len(names), min_models))
    if rates and max(rates)[0] > CEILING + 1e-12:
        rep["reasons"].append("ceiling: %s scores %.1f%% (above %.0f%%)" % (max(rates)[1], 100 * max(rates)[0], 100 * CEILING))
    for rate, m in rates:
        if rate <= 0.0:
            rep["reasons"].append("floor: %s scores 0%%" % m)
    if rep["budget_verdict"] == "too tight" and not tight_for:
        rep["reasons"].append("budget: too tight - %s" % _too_tight(everyone, "the"))
    elif rep["budget_verdict"] == "undecided":
        rep["reasons"].append("budget: undecided - %s" % _undecided(everyone, "the"))
    if lengths:
        rep["reasons"].append("length: %d generation(s) were stopped by the engine with 'length' before the token budget "
                              "was spent - prompt + budget did not fit the context the engine ran with" % lengths)
    if rep["other_stops"]["exceeded"]:
        small = len(suite.ids) <= STOPS_SMALL_SUITE and n_stops <= STOPS_SHARE * generations_all + 1e-9
        rep["reasons"].append(
            "stops: %d of the %d generation(s) of the suite (%.1f%%) %s "
            "(%s) - %s. They are - %s"
            % (n_stops, generations_all, 100.0 * n_stops / generations_all, _stops_said(other_stops),
               ", ".join("%s %d" % (k, other_stops[k]) for k in sorted(other_stops)),
               "a suite of %d tasks or fewer may hold fewer than %d such generations (and no suite more than %.0f%% of its "
               "generations)" % (STOPS_SMALL_SUITE, STOPS_FEW, 100 * STOPS_SHARE) if small
               else "a suite may hold at most %.0f%% such generations" % (100 * STOPS_SHARE),
               _stops_where(other_where)))
    if worst_ctx:
        rep["reasons"].append("context: measured prompt %d tokens + budget %d exceed num_ctx %d by %d (%s, %s)"
                              % (worst_ctx[3], worst_ctx[4], worst_ctx[5], worst_ctx[0], worst_ctx[1], worst_ctx[2]))
    if peak_over:
        rep["reasons"].append("context: the largest prompt of a turn, %d tokens, is above the task's num_ctx %d by %d (%s, %s) - "
                              "the run had a larger context than the suite's" % (peak_over[3], peak_over[4], peak_over[0],
                                                                                  peak_over[1], peak_over[2]))
    if unmeasured:
        rep["reasons"].append("context: not measured - no row of %d task(s) carries the engine's prompt count (%s), so it "
                              "is not known whether prompt + budget fit the context" % (len(unmeasured), _first(unmeasured)))
    for m in sorted(model_missing, key=lambda x: (x.lower(), x)):
        rep["reasons"].append("context: not measured for %s - its rows of %d task(s) carry no engine prompt count (%s); a "
                              "prompt is not the same number of tokens for every model"
                              % (m, len(model_missing[m]), _first(model_missing[m])))
    if suspects:
        rep["reasons"].append("context: %d run(s) are flagged ctx_truncated_suspect - the engine cut the conversation" % suspects)
    share, rule = rep["passing_calls_share"], rep["calls_rule"]
    if rule["form"] == "percentile" and rule["exceeded"]:
        rep["reasons"].append("calls: the %dth percentile of the tool calls used by passing runs is %.0f%% of the limit "
                              "of %s (limit %.0f%%)" % (PERCENTILE, 100 * share["p95"], limit_seen, 100 * CALLS_SHARE))
    elif rule["form"] == "few runs" and rule["exceeded"]:
        said = []
        if "max" in rule["exceeded"]:
            said.append("the largest is %.0f%% of the limit (allowed: %.0f%%)" % (100 * rule["max"], 100 * CALLS_FEW_MAX))
        if "median" in rule["exceeded"]:
            said.append("the median is %.0f%% of the limit (allowed: %.0f%%)" % (100 * rule["median"], 100 * CALLS_FEW_MEDIAN))
        rep["reasons"].append("calls: of the tool calls used by the %d passing run(s) - fewer than %d, so the largest value "
                              "and the median are judged, not the %dth percentile - %s; the calls they used: %s"
                              % (rule["passing_runs"], CALLS_MIN_RUNS, PERCENTILE, " and ".join(said),
                                 _calls_values(rule["values"])))
    elif multi and not share and not passing_unjudged:
        rep["reasons"].append("calls: not judged - no pilot run passed, so the calls a solution needs are not known")
    if pressure:
        rep["notes"].append("%d run(s) are flagged ctx_pressure by the harness: the largest prompt of a turn was above "
                            "90%% of the context" % pressure)
    if ratio_max and ratio_max > 1.0:
        rep["notes"].append("the engine counted up to %.2f times the prompt tokens the tests file estimates" % ratio_max)
    return rep


def check(suites, rows_by_suite, arm=None, cache=None, min_models=MIN_MODELS):
    """-> {suite name: report}. The rows are scored exactly as aggregate.py scores them. arm: any
    word aggregate.arm_of reads (vendor_declared, engine_default, vendor_card, vendor and
    unpinned are one arm)."""
    arm = A.arm_of(arm) if arm else None
    scored, arms, _ = A.score_all(suites, rows_by_suite, arm=arm, cache=cache)
    models = set(m for per in scored.values() if per for m in per)
    return dict((s.name, check_suite(s, scored[s.name], min_models, models, arm=arm, arms_in_file=arms.get(s.name)))
                for s in suites)


def _pct(x):
    return "-" if x is None else "%.0f%%" % (100 * x)


def render(reports, order):
    out = []
    for name in order:
        rep = reports[name]
        out.append("== %s (%d tasks)" % (name, rep["tasks"]))
        if rep.get("graded_by"):
            out.append("  graded by: %s" % rep["graded_by"])
        for model, m in rep["models"].items():
            out.append("  %s" % model)
            out.append("    pass rate %s   k %s   %s" % (
                "-" if m["pass_rate"] is None else "%.3f" % m["pass_rate"],
                "-" if m["k"][0] is None else (str(m["k"][0]) if m["k"][0] == m["k"][1] else "%d-%d" % tuple(m["k"])), m["status"]))
            if m["stand_failures"] or m["empty_replies"]:
                out.append("    generations without an answer: %d of %d - %d stand failure(s) (transport failure or time "
                           "limit), %d empty repl%s" % (m["stand_failures"] + m["empty_replies"], m["generations"],
                                                        m["stand_failures"], m["empty_replies"],
                                                        "y" if m["empty_replies"] == 1 else "ies"))
            f = m["finished_tokens_share"]
            if f:
                out.append("    output tokens of %d finished answers, share of the budget: median %s, p90 %s, p%d %s, max %s"
                           % (f["n"], _pct(f["median"]), _pct(f["p90"]), PERCENTILE, _pct(f["p95"]), _pct(f["max"])))
            if m["finished_without_token_count"]:
                out.append("    finished answers WITHOUT a token count: %d" % m["finished_without_token_count"])
            if m.get("finished_with_negative_token_count"):
                out.append("    finished answers with a token count BELOW ZERO (damaged rows): %d" % m["finished_with_negative_token_count"])
            if m.get("finished_without_budget"):
                out.append("    finished answers WITHOUT a token budget to be measured against: %d" % m["finished_without_budget"])
            c = m.get("budget_counts")
            if c and c["honest"]:
                out.append("    budget rule: %d honest answers, %d longer than %s of the budget (%d of them cut at it)%s"
                           % (c["honest"], c["long"], _pct(BUDGET_SHARE), c["cut"],
                              " - TOO TIGHT for this model: with %s confidence the share is at least %.1f%%"
                              % (_pct(GATE_CONFIDENCE), 100 * c["long_bounds"][0]) if c["long_shows"] == "above" else ""))
            if m["tasks_with_prompt_count"] is not None:
                out.append("    engine prompt count on %d of the %d task(s) attempted" % (m["tasks_with_prompt_count"], m["tasks_attempted"]))
            else:
                out.append("    largest prompt of a turn, share of the context: %s; finished runs WITHOUT an engine prompt "
                           "count: %d" % ("at most " + _pct(m["peak_prompt_share_max"]) if m["peak_prompt_share_max"] is not None
                                          else "not recorded", m["runs_without_prompt_count"]))
            cut = sum(m["unfinished"].values())
            out.append("    unfinished generations: %d of %d (%s)%s" % (
                cut, m["generations"], _pct(cut / float(m["generations"])) if m["generations"] else "-",
                (": " + ", ".join("%s %d" % (k, m["unfinished"][k]) for k in sorted(m["unfinished"]))) if cut else ""))
            if m.get("runs_ended_at_time_limit"):
                out.append("    runs that ended at their time limit between two turns: %d of %d (every generation in them "
                           "finished; the rule on stops counts them)" % (m["runs_ended_at_time_limit"], m["generations"]))
            if m["unfinished"].get("cap"):
                out.append("    of the %d cut at the token budget: %d look like a loop%s, %d do not (honest answers the "
                           "budget cut; nearest-rank p%d with them at 100%%: %s)"
                           % (m["unfinished"]["cap"], m["cap_loops"],
                              " (%d by their tool calls)" % m["cap_loops_seen_in_tool_calls"] if m.get("cap_loops_seen_in_tool_calls") else "",
                              m["cap_not_loops"], PERCENTILE, _pct(m["p95_with_cut_offs"])))
            c = m["calls_share"]
            if c:
                p = m["passing_calls_share"]
                out.append("    tool calls, share of the limit: median %s, p%d %s, max %s; %d of %d runs at the limit; "
                           "passing runs: %s" % (_pct(c["median"]), PERCENTILE, _pct(c["p95"]), _pct(c["max"]), m["runs_at_limit"],
                                                 m["runs"], "p%d %s of %d" % (PERCENTILE, _pct(p["p95"]), p["n"]) if p else "none"))
            if m["passing_runs_without_calls"]:
                out.append("    passing runs WITHOUT recorded tool calls or limit: %d" % m["passing_runs_without_calls"])
        if rep.get("pass_rate_range"):
            out.append("  pass-rate range %.3f - %.3f; tasks every model always passes: %d; tasks no model ever passes: %d"
                       % (rep["pass_rate_range"][0], rep["pass_rate_range"][1], rep["tasks_always_passed_by_all"],
                          rep["tasks_never_passed_by_any"]))
        f = rep.get("pooled_finished_tokens_share")
        if f:
            out.append("  all models, %d finished answers, share of the budget: median %s, p90 %s, p%d %s, max %s; p%d with the "
                       "cut-offs that did not loop: %s" % (f["n"], _pct(f["median"]), _pct(f["p90"]), PERCENTILE, _pct(f["p95"]),
                                                          _pct(f["max"]), PERCENTILE, _pct(rep["pooled_p95_with_cut_offs"])))
        c = rep.get("budget_counts")
        if c and c["honest"]:
            said = {"within": "WITHIN THE RULE: the data show a share of at most %s" % _pct(TAIL_SHARE),
                    "undecided": "UNDECIDED, too few answers: with %d such answer(s) it takes %s honest answers to show a share "
                                 "of at most %s" % (c["long"], rep["budget_rule"]["answers_needed_at_this_count"], _pct(TAIL_SHARE)),
                    "too tight": "TOO TIGHT: " + ("the data show a share above %s" % _pct(TAIL_SHARE) if c["long_shows"] == "above"
                                                  else "shown by the answers of one model (above)")}[rep["budget_verdict"]]
            out.append("  budget rule, all models: %d of %d honest answers are longer than %s of the budget (%d of them cut at "
                       "it); with %s confidence on each side that share is at least %.1f%% and at most %.1f%% (the rule: at "
                       "most %s) - %s" % (c["long"], c["honest"], _pct(BUDGET_SHARE), c["cut"], _pct(GATE_CONFIDENCE),
                                          100 * c["long_bounds"][0], 100 * c["long_bounds"][1], _pct(TAIL_SHARE), said))
        if rep.get("passing_calls_share"):
            out.append("  tool calls of the %d passing runs: %d used more than %s of the limit of %s; nearest-rank p%d %s"
                       % (rep["passing_calls_share"]["n"], rep.get("passing_runs_above_calls_share", 0), _pct(CALLS_SHARE),
                          rep.get("call_limit"), PERCENTILE, _pct(rep["passing_calls_share"]["p95"])))
            rule = rep.get("calls_rule") or {}
            if rule.get("form") == "percentile":
                out.append("  calls rule, %d passing runs (%d or more: the p%d is judged, at most %s of the limit): %s"
                           % (rule["passing_runs"], CALLS_MIN_RUNS, PERCENTILE, _pct(CALLS_SHARE),
                              "EXCEEDED" if rule["exceeded"] else "kept"))
            elif rule.get("form") == "few runs":
                out.append("  calls rule, %d passing run(s) (fewer than %d: the largest value is judged, at most %s of the limit, "
                           "and the median, at most %s): largest %s, median %s - %s; the calls they used: %s"
                           % (rule["passing_runs"], CALLS_MIN_RUNS, _pct(CALLS_FEW_MAX), _pct(CALLS_FEW_MEDIAN), _pct(rule["max"]),
                              _pct(rule["median"]), "EXCEEDED" if rule["exceeded"] else "kept", _calls_values(rule["values"])))
        if rep.get("prompt_measured_over_estimate_max"):
            out.append("  prompt tokens, engine count over the estimate of the tests file: at most %.2f"
                       % rep["prompt_measured_over_estimate_max"])
        for lp in rep.get("long_prompts") or ():
            out.append("    %s: estimated %s, the engine counted %d%s; with the budget of %s in a context of %s: %s%s" % (
                lp["test"], "-" if lp["estimate"] is None else "%d" % lp["estimate"], lp["engine_min"],
                "" if lp["engine_min"] == lp["engine_max"] else " to %d" % lp["engine_max"], lp["budget"], lp["num_ctx"],
                "-" if lp["fits"] is None else ("fits" if lp["fits"] else "DOES NOT FIT"),
                "; NO count for %s" % ", ".join(lp["models_without_count"]) if lp["models_without_count"] else ""))
        if rep.get("tasks_without_prompt_count"):
            out.append("  tasks WITHOUT an engine prompt count from any model: %s" % _first(rep["tasks_without_prompt_count"], 6))
        for note in rep["notes"]:
            out.append("  note: %s" % note)
        out.append("")
    out.append("VERDICT")
    for name in order:
        reasons = reports[name]["reasons"]
        out.append("%s: %s" % (name, "OK" if not reasons else "NOT OK - " + "; ".join(reasons)))
        left = reports[name].get("other_stops") or {}
        if left.get("n") and not left.get("exceeded"):
            out.append("  NOTE %s: %d of %d generation(s) %s (%s). That is within "
                       "the rule on such stops (%s); %s"
                       % (name, left["n"], left["generations"], _stops_said(left["kinds"]),
                          ", ".join("%s %d" % (k, left["kinds"][k]) for k in sorted(left["kinds"])),
                          "at most %s of a suite's generations%s" % (
                              _pct(STOPS_SHARE), "" if left.get("count_allowed") is None else
                              ", and fewer than %d in a suite of %d tasks or fewer" % (STOPS_FEW, STOPS_SMALL_SUITE)),
                          _stops_counted(left["kinds"])))
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Is Benchmark v2.0 calibrated? (see the head of this file)")
    ap.add_argument("--dir", default=A.BENCH, help="folder of the results files (default: the benchmark folder)")
    ap.add_argument("--results", action="append", metavar="SUITE=FILE")
    ap.add_argument("--tests", action="append", metavar="SUITE=FILE")
    ap.add_argument("--public", action="store_true", help="rows were generated from the public sets")
    ap.add_argument("--suites", default=None, help="comma-separated suites that were piloted (default: all five)")
    ap.add_argument("--arm", default=None, help="check only the rows of this sampling arm (the words of aggregate.py: "
                                                "unpinned = vendor = vendor_declared = engine_default = vendor_card; protocol)")
    ap.add_argument("--min-models", type=int, default=MIN_MODELS)
    ap.add_argument("--agentic-trust", action="store_true")
    ap.add_argument("--agentic-isolation", choices=("docker", "none"), default=None)
    ap.add_argument("--accept-no-isolation", default=None, metavar="TEXT")
    ap.add_argument("--docker-image", default=None)
    ap.add_argument("--cache", default=None, metavar="FILE")
    ap.add_argument("--json", default=None, metavar="FILE", help="also write the report as JSON")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    try:
        names = [s.strip() for s in (a.suites.split(",") if a.suites else A.SUITE_ORDER) if s.strip()]
        if not names:
            # "--suites ," named no suite, and a gate asked about nothing said OK (exit 0) until 2026-12-11
            # (external audit, 1.7)
            raise A.InputError("--suites %r names no suite (the suites: %s)" % (a.suites, ", ".join(A.SUITE_ORDER)))
        for s in names:
            if s not in A.SUITE_ORDER:
                raise A.InputError("no suite %r (the suites: %s)" % (s, ", ".join(A.SUITE_ORDER)))
        tests = A._pairs(a.tests, "--tests")
        files = {s: os.path.join(a.dir, "results_v2_%s.jsonl" % s) for s in names}
        files.update(A._pairs(a.results, "--results"))
        agentic = {"mode": "trust"} if a.agentic_trust else (
            {"mode": a.agentic_isolation, "accepted_by": a.accept_no_isolation, "image": a.docker_image}
            if a.agentic_isolation else None)
        suites = []
        for s in names:
            there = os.path.isfile(files[s])
            suites.append(A.load_v2_suite(s, tests.get(s), a.public, agentic if (s != "agentic" or there or agentic) else {"mode": "trust"}))
        rows = dict((s, A.read_rows(files[s]) if os.path.isfile(files[s]) else None) for s in names)
        cache = A.VerdictCache(a.cache, A.code_fingerprint(suites)) if a.cache else None
        reports = check(suites, rows, arm=a.arm, cache=cache, min_models=a.min_models)
        if cache is not None:
            cache.save()
        report = render(reports, names)
    except A.InputError as e:
        print("pilot_check.py: %s" % e, file=sys.stderr)
        return 2
    except OverflowError as e:                   # a count of hundreds of digits in a row: a message, not a traceback
        print("pilot_check.py: %s" % A.too_large(e), file=sys.stderr)
        return 2
    rules = A.scoring_rules_version()
    print("pilot check of Benchmark v2.0; cells scored as aggregate.py scores them; scoring rules: %s"
          % ("protocol %s (bench/scoring.py)" % rules if rules else "bench/scoring.py not found, no version named"))
    print("files: " + "; ".join("%s - %s" % (s, files[s] if rows[s] is not None else "NOT THERE") for s in names) + "\n")
    sys.stdout.write(report)
    if a.json:
        with open(a.json, "w", encoding="utf-8", newline="\n") as f:
            json.dump(reports, f, indent=1, sort_keys=True)
            f.write("\n")
    return 0 if all(not reports[s]["reasons"] for s in names) else 1


if __name__ == "__main__":
    sys.exit(main())
