"""Coding matrix under the scoring protocol - the one place where coding rows become a score.

    python -B master_table.py [--out-dir DIR] [--jobs N] [--cache FILE | --no-cache]

Writes into --out-dir (default: the benchmark directory):
  master_matrix.csv   one line per model, legacy layout (model, <test ids>, score, avg_tok_s)
  master_cells.json   per-cell detail read by build_combined.py / build_report.py

The version of the scoring rules is scoring.PROTOCOL_VERSION (two components, see scoring.py); this
file never spells it out. "Protocol v2" in the notes below is the name the rules had when each note
was written: v2.0 on 2026-12-05, v2.1 after the second review.

What changed against the pre-audit script (external audit 2026-12-05, errors #4, #6.1, #17):

  * Protocol v2. A cell is scored by scoring.score_cell: the BASE attempt only. The old loop was
    `cells[k] = cells.get(k, False) or p` - best-of over every stored row - so a model that had
    been given a second attempt with a larger budget was scored pass@2 next to models scored
    pass@1. Retry rows are still graded, but only reported ("passes with a larger budget").
  * `score` counts the 32 base tasks only. The 5 WTF tasks were given to 28 of 220 models; with
    them inside the count those 28 could reach 33 and nobody else could. WTF keeps its own columns.
  * Verdicts are cached, keyed by (test definition, stored row, grader source), and uncached rows
    are graded in a process pool. A full regrade used to take about 54 minutes in one thread,
    every time, even when nothing had changed. The cache is master_table_cache.json in the data
    directory; it is safe to delete (the next run is then a cold one).
  * --out-dir, so a trial run does not overwrite the published matrix.

This module is import-safe (nothing runs at import): build_combined.py and summary_table.py reuse
load_rows(), score_rows(), summarize(), rank_groups(), wilson() and integral_interval() so the
three suites, the page and the summary of METHODOLOGY.md 4.5 cannot drift apart.

Integration pass 2026-12-06:
  * A lost cell says WHY its generation did not finish - scoring.stop_kind of the scored row:
    "cap" (token budget reached), "length" (the engine reported done_reason length), "aborted"
    (text without token statistics: the engine gave up mid-generation). The tables used to print
    one label, "cut at the token limit", for all of them.
  * Rows of the 2026-12-05 sampling study (results_study_*.jsonl) can never enter this
    aggregation: load_rows() refuses the files, rows that carry the study's protocol stamp, and
    (repair of 2026-12-06) every row generated under a sampler setting other than the corpus's:
    one table holds ONE sampler setting, TABLE_SAMPLING. The first version of the guard asked for
    one setting per MODEL and per suite, so a model re-run completely without sampler fields was
    accepted and stood, unmarked, among 220 rows measured at temperature 0.2.
  * A slow or timed-out FAIL that was not re-measured is never written to the verdict cache.
  * Cells carry the GPU placement of the scored attempt (meta.devices) where the runner recorded
    it, so that speed can be shown together with the conditions it was measured under.

Second review, 2026-12-06 (auditor's findings 1, 3, 4):
  * integral_interval(): the 95% interval of the weighted score I itself, built from the per-suite
    Wilson intervals by the square-and-add rule (MOVER, Newcombe). The page used to print the
    Wilson interval of the pooled count p/52 next to I; that is an interval for another quantity,
    and I lay outside it for 7 of the 206 ranked models at equal weights.
  * load_rows() checks the temperature the row RECORDS (meta.temp), not only the `sampling` field:
    a row filed as the tables' sampler setting whose recorded temperature is not 0.2 stops the
    build (temp_problem). Models registered in models_meta.json -> run_conditions are exempt.
    Repair after the review of that fix: the check also reads meta.sampler_temperature (written by
    the staged runners) and three names no runner writes (TEMP_FIELDS); a `sampling` value that is
    not a text, two sampling fields that disagree (sampling_problem) and a `meta` that is not an
    object stop the load with a message instead of being read as "the tables' setting" or ending
    in a traceback.
  * The published tables are one generation per cell. load_rows() refuses a row that carries a
    `sample` index, and - for callers that load sampled files on purpose (allow_samples=True) -
    a cell that mixes indexed and un-indexed base rows. scoring.MixedSamplesError never reaches
    a caller as a traceback: it is re-raised as StudyDataError, which every command line catches.
  * Speed and token count of a cell are the MEDIAN over all of its scored samples
    (score_cell()["rows"]), not the numbers of the first sample that passed.

Third report of the auditor, 2026-12-06 (errors 3, 5, 7.1; questions 12 and 17):
  * The cells file carries the full two-component protocol version and its date ("protocol",
    "protocol_date"); load_cells() refuses a file written under any other version, so two builds
    made under different rules cannot be mixed, and can be told apart by looking at the file.
  * A test definition may carry "annulled": {"date", "reason"} (annulment()). Such a test is still
    graded and its cell is still stored, but it is in neither `base` nor `wtf` of the cells file -
    the two lists every reader counts over - so it enters no score, no count and no denominator.
    The file lists it under "annulled", with the reason, for whoever displays it.
  * A cell says whether its scored generation used more tokens than the table allows a task
    (cell["ob"], TABLE_BUDGET): the rows of one June run were generated under twice the budget and
    record nothing about it, so the token count is the only trace in the data.
  * models_meta.json -> run_conditions may mark a model "unranked" (read_run_conditions()): shown
    with its score and conditions, but without a place and outside every tie group.
  * load_rows() refuses a row of the tables' sampler setting that records a SENT top-p or top-k
    other than what the runner of its engine sends (sent_problem(), TABLE_SENT): nothing on
    Ollama, 0.9 and 40 on llama.cpp. Until then only the temperature was checked, and a row
    recording temperature 0.2 next to top-p 0.95 was read as a row of the tables' setting.

Repair after the review of that pass, 2026-12-07:
  * sent_problem() is fail-closed on texts: only the three markers the runners write
    (NOT_SENT_TEXTS) mean "not sent"; any other text that is not a number - "0,95", "0.95 (sent)" -
    cannot be read and refuses the row (it used to be read as "not sent" and passed on Ollama).
    The record is also read one level down (meta.sent / meta.options / a top-level options) and
    under other spellings of the name, and a row of an engine the tables have no runner for is
    refused when it records anything about a sent top-p / top-k.
  * The marker next to a value in force (meta.sampler_top_p_source) is read the same way: "sent"
    and "card" - a vendor-card value the runner put into the request - make the value a sent one
    (SOURCE_SENT), the four markers of an inherited value are not looked at (SOURCE_INHERITED),
    and any other marker cannot be read and refuses the row. Only "sent" used to be read.
  * The two hand-written flags that decide what the tables count are read strictly, and anything
    but the documented form raises DefinitionError: "annulled" on a test definition (an object
    with a reason; true, a text and {} used to annul) and "unranked" in run_conditions (true or
    false; "true" as a text used to mean ranked).

Fourth review, 2026-12-08 (the budget a row records):
  * load_rows() refuses a row whose recorded token budget is not a budget (scoring.budget_problem):
    meta.num_predict, n_predict or max_tokens that is there and is not a positive whole number
    below 10**12 - -1 (an engine's "no limit"), 0, a text, a fraction, 10**400. Such a row was
    generated under other limits than the tables' and must not reach a verdict silently. Until
    then scoring.py took a recorded -1 for the budget, so every such row was "cut at the cap",
    and read 0 or a text as no record, so the budget of the row's tier stood in. The text and
    reasoning tables read their rows through load_rows() as well (build_combined.py,
    summary_table.py), so the one refusal covers the three suites. No stored row is refused.
"""
import argparse
import ast
import concurrent.futures
import hashlib
import inspect
import json
import math
import os
import re
import shutil
import sys
import tempfile
import time

BENCH = os.path.dirname(os.path.abspath(__file__))
if BENCH not in sys.path:
    sys.path.insert(0, BENCH)
import scoring  # noqa: E402  (the shared scoring contract; lives next to this file)

TESTFILES = ["tests.json", "tests2.json", "tests3.json", "tests4.json", "tests5.json",
             "tests_longctx.json", "tests_wtf.json"]
RESFILES = ["results.jsonl", "results2.jsonl", "results3.jsonl", "results4.jsonl",
            "results5.jsonl", "results_lcpp.jsonl", "results_long.jsonl",
            "results_fill.jsonl", "results_lcpp_long.jsonl", "results_new.jsonl"]
CACHE_NAME = "master_table_cache.json"
CELLS_NAME = "master_cells.json"
MATRIX_NAME = "master_matrix.csv"
# Layout of one cell in master_cells.json. Bump when a reader would misread an older file:
#   2 (2026-12-06)  "sk" = why the lost attempt is unfinished, "dev" = GPU placement of the attempt
#   3 (2026-12-06)  "ob" = the scored generation used more tokens than the table's budget;
#                   top level: "annulled" {test id: {date, reason}}, and `base` / `wtf` no longer
#                   hold annulled tests; "protocol_date" next to the two-component "protocol"
CELLS_SCHEMA = 3
# Token budget of the published tables, per task (METHODOLOGY.md section 1). Every row of the corpus
# that records its budget was generated under it; a scored generation that used MORE tokens was
# generated under another budget, whatever the row says or omits (cell["ob"]). WTF has two budgets,
# one per engine, recorded in the rows, and is not checked.
TABLE_BUDGET = {"coding": 20000, "text": 16000, "reason": 20000}
# scoring.stop_kind values, in the order they are listed when one cell holds more than one
STOP_KINDS = ("cap", "length", "aborted")
# Bump when the meaning of a cached verdict changes without the grader source changing.
CACHE_SCHEMA = "1"
# Grader versions kept side by side in the cache file. More than one, so that going back to the
# previous grader (a reverted edit, an A/B measurement with --code-dir) is not another cold run.
MAX_GENERATIONS = 3
# A FAIL that took at least this long is re-measured with the pool idle, like a reported timeout.
# grader.py tries several code blocks per response and reports the reason of the LAST one, so a
# block that hit the time limit under load can hide behind "AssertionError" from a later block.
# Its shortest time limit is 15 s (stdio), so every job that contains a timed-out block ran
# longer than this; ordinary failing jobs finish in a second or two.
SLOW_FAIL_S = 12.0


def is_wtf(tid):
    """The AtCoder World Tour Finals tasks: a separate, optional set - never part of the score."""
    return str(tid).startswith("wtf_")


def annulment(test):
    """A test definition's "annulled" record -> {"date": text, "reason": text}, or None.

    A test is annulled when its definition carries  "annulled": {"date": "...", "reason": "..."}
    (the task itself turned out to be defective: WTF task E, whose prompt does not state the rule
    its hidden cases assume). The graders still grade such a test when asked, and its rows stay in
    the corpus; the aggregation leaves it out of every score, count and denominator and shows it
    as annulled, with the reason.

    The flag is written by hand, so it is read strictly (repair after the review of 2026-12-07;
    until then true, any text - "false" and "no" too - and an empty object all annulled a test):
      * an absent field, null and false do not annul;
      * the documented object annuls: "reason" a non-empty text (an annulment has to say why, the
        page prints it), "date" a text or absent;
      * anything else - true, a text, a number, a list, an object without a reason, a date or a
        reason that is not a text - raises DefinitionError: whether a task counts is not guessed
        from a value nobody documented, in either direction."""
    v = test.get("annulled") if isinstance(test, dict) else None
    if v is None or v is False:
        return None
    tid = test.get("id") if isinstance(test, dict) else None
    if isinstance(v, dict):
        reason, date = v.get("reason"), v.get("date")
        if isinstance(reason, str) and reason.strip() and (date is None or isinstance(date, str)):
            return {"date": (date or "").strip(), "reason": reason.strip()}
    raise DefinitionError(
        "test %r: its \"annulled\" field is %s. An annulled test carries  \"annulled\": {\"date\": \"YYYY-MM-DD\", "
        "\"reason\": \"why the task is defective\"}  with a non-empty reason; a test that counts carries no such field "
        "(or null, or false). Nothing else is read as either: correct the test definition."
        % (tid, json.dumps(v, ensure_ascii=True)[:200]))


def annulled_tests(tests, order=None):
    """{test id: annulment record} for the annulled tests, in the order given (default: the dict's)."""
    out = {}
    for t in (order if order is not None else tests):
        a = annulment(tests.get(t))
        if a is not None:
            out[t] = a
    return out


# ----------------------------------------------------------------------------- loading

def load_tests(testfiles=TESTFILES, src_dir=BENCH):
    tests, order = {}, []
    for f in testfiles:
        with open(os.path.join(src_dir, f), encoding="utf-8") as fh:
            for t in json.load(fh)["tests"]:
                tests[t["id"]] = t
                if t["id"] not in order:
                    order.append(t["id"])
    return tests, order


def _sha(text):
    return hashlib.sha1(text.encode("utf-8", "surrogatepass")).hexdigest()


def test_hash(test):
    """Identity of a test definition for the verdict cache: everything a grader can read.

    The "annulled" record is left out. It says what the AGGREGATION does with the test (count it
    nowhere); the graders grade an annulled test exactly as before, so annulling a test - or
    lifting the annulment - changes no verdict and must not send its rows through the sandbox
    again."""
    if isinstance(test, dict) and "annulled" in test:
        test = {k: v for k, v in test.items() if k != "annulled"}
    return _sha(json.dumps(test, sort_keys=True, ensure_ascii=False))


def row_hash(row, line=None):
    """Identity of a stored row for the verdict cache.

    The WHOLE row, not just the response text: under the grade_one(test, response, row=row)
    contract a grader may look at the row (scoring.is_truncated reads eval_count, tier and
    meta), so two rows with the same text can deserve different verdicts. Hashing the stored
    line is the cheapest way to cover every field a grader could read.
    """
    if line is not None:
        return _sha(line)
    return _sha(json.dumps(row, sort_keys=True, ensure_ascii=False))


# The sampler setting of the published tables, in the vocabulary of the rows' `sampling` field:
# "protocol" = the runner sent temperature 0.2. The Ollama runners sent that and nothing else about
# sampling (top-p, top-k and the rest came from the model package or the engine's defaults); the
# llama.cpp runner also pinned top-p 0.9 and top-k 40 - so "protocol" is one instruction per
# engine, not one identical sampler across engines. Every row of the corpus is that setting; rows
# written before the field existed carry none and are read as it. Every other value marks a row
# of another setting, and such a row is refused in a corpus file whatever the value is. The values
# that exist are the words of the no-sampler arm: "vendor" in the rows of the 2026-12-05 study, and
# "vendor_declared" / "engine_default" / "vendor_card" (and "unpinned") in the vocabulary of the v2
# runners. Under "vendor", "vendor_declared" and "engine_default" NO sampler field was sent - the
# values the model package declares apply, or the engine's defaults where it declares none. Under
# "vendor_card" the package declares none and the runner SENT the values of the model's entry in
# bench\vendor_cards.json: fields were sent, and not the tables'. What an entry may hold is one strict
# rule (METHODOLOGY.md 2.13, agreed with the external auditor on 2026-12-09): values the author
# states as a recommendation in the README - the model card - of the author's own repository; values
# of that repository's generation_config.json only when the README does not mention sampling
# parameters at all; nothing when the README gives only ranges or the conditions of the author's own
# evaluations. (This comment said "published on the model card" until 2026-12-09.)
# That is a different measurement: on 2026-12-05 it moved one model's coding score from 28.7 to
# 31.3 of 32. Scores measured under two settings are not comparable, so a table holds one -
# changing this constant is a change of the protocol (METHODOLOGY.md section 7), not a
# configuration switch.
TABLE_SAMPLING = "protocol"
# ... and the temperature that setting sends. A row filed under TABLE_SAMPLING that RECORDS another
# temperature (meta.temp) was not generated under it, whatever its `sampling` field says or omits.
TABLE_TEMP = 0.2


class StudyDataError(Exception):
    """Rows that do not belong in the published tables were handed to the corpus aggregation: rows
    of the sampling study, rows generated under another sampler setting than the tables' (by their
    `sampling` field or by the temperature they record), rows of a multi-sample run (a `sample`
    index; a cell mixing indexed and un-indexed rows), or rows that record a token budget that is
    no budget (scoring.budget_problem). A score computed from them would stand in a table whose
    other rows were measured differently."""


class DefinitionError(StudyDataError):
    """A flag that decides what the tables COUNT is written in a way nobody documented: the
    "annulled" record of a test definition (annulment()) or "unranked" in models_meta.json ->
    run_conditions (read_run_conditions()). Both are written by hand. A subclass of StudyDataError
    so that every command line that reports a refused corpus reports this the same way - a message
    and an exit code, nothing written - without a handler of its own."""


def is_study_file(name):
    """results_study_*.jsonl: the k=3 sampling study of 2026-12-05 (two models, two sampling arms
    stored under ONE model tag, three samples each). Not corpus data."""
    return os.path.basename(str(name)).lower().startswith("results_study")


def is_study_row(row):
    """A row stamped by the study driver (protocol_version "v2-study"), wherever it was copied to."""
    meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
    return any(isinstance(v, str) and "study" in v.lower()
               for v in (row.get("protocol_version"), meta.get("protocol_version")))


def sampling_arm(row):
    """Which sampler settings the row was generated under: its `sampling` field, else
    meta.sampling (where bench_v2.ps1 writes it), else "protocol". Rows written before the field
    existed, and corpus rows of the v2 runners, carry neither: that is the "protocol" arm (the
    same reading as the runners' resume logic)."""
    meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
    for v in (row.get("sampling"), meta.get("sampling")):
        if isinstance(v, str) and v.strip():
            return v.strip().lower()
    return "protocol"


def sampling_problem(row):
    """None when the row's own record of its sampler setting can be read and agrees with itself;
    otherwise a text that says what is wrong (repair after the review of 2026-12-06).

    A row can name its setting in two places: its `sampling` field and meta.sampling (the staged
    runners write the second, and copy it to the first for a run without sampler fields).
    sampling_arm() takes the first text it finds. That left two holes, neither of which
    any runner produces, both of which a hand-edited or converted row can:
      * a value that is not a text - a list, an object, a number, false - was read as "no record",
        and the row was filed as the tables' setting;
      * `sampling` = "protocol" next to meta.sampling = "vendor": the first one won, and the row
        was accepted although half of its own record says it was generated without sampler fields.
    Null, an absent field and an empty text record nothing and are not a problem."""
    meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
    said = []
    for name, v in (("sampling", row.get("sampling")), ("meta.sampling", meta.get("sampling"))):
        if v is None:
            continue
        if not isinstance(v, str):
            return "its `%s` field is %r, which is not a text, so its sampler setting cannot be read" % (name, v)
        if v.strip():
            said.append((name, v.strip().lower()))
    if len(said) == 2 and said[0][1] != said[1][1]:
        return "it names two sampler settings: %s = %r and %s = %r" % (said[0][0], said[0][1], said[1][0], said[1][1])
    return None


# Where a row can record a temperature. meta.temp is what the request carried: every runner that
# writes a meta block writes it (measured on 2026-12-06: 9,820 of the 12,176 corpus rows, and every
# one is the number 0.2). meta.sampler_temperature is the value that was in force, written by the
# staged v2 runners next to meta.temp. The other three are written by no runner of this benchmark
# and by no corpus row; they are looked at so that a row made by some other script cannot carry
# its temperature past the check under another name.
TEMP_FIELDS = (("meta", "temp"), ("meta", "sampler_temperature"), ("meta", "temperature"), (None, "temp"), (None, "temperature"))


def recorded_temps(row):
    """[(field name, value)] for every place of TEMP_FIELDS where the row records a temperature
    (null and absent fields record nothing), and the field "temperature" of a nested record under
    one of SENT_CONTAINERS, in meta or at the top level (meta.sent.temperature,
    meta.options.temperature, options.temperature) - read for top-p and top-k by sent_records,
    and for the temperature too since 2026-12-11 (external audit, 1.7). No corpus row holds such a
    record (counted again on 2026-12-11: 0 of the 13 332 rows of the 19 files bench/results*.jsonl
    - RESFILES and every results_*.jsonl), so no verdict of the published tables moves."""
    meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
    out = []
    for where, key in TEMP_FIELDS:
        v = (meta if where else row).get(key)
        if v is not None:
            out.append((("meta." + key) if where else key, v))
    for where, base in (("meta.", meta), ("", row)):
        for box in SENT_CONTAINERS:
            nested = base.get(box)
            if isinstance(nested, dict) and nested.get("temperature") is not None:
                out.append(("%s%s.temperature" % (where, box), nested.get("temperature")))
    return out


def is_table_temp(v):
    """Is the recorded value the tables' temperature? A number or a numeric string ("0.2") is
    compared with TABLE_TEMP. Anything else - 0.6, 1.0, "model default", "not sent", a boolean, a
    list, an empty string, NaN - is not."""
    num = None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        num = float(v)
    elif isinstance(v, str):
        try:
            num = float(v.strip())
        except ValueError:
            num = None
    return num is not None and abs(num - TABLE_TEMP) < 1e-9


def temp_problem(row, with_field=False):
    """(False, None) when every temperature the row records agrees with the tables' setting, or
    when none is recorded; (True, value) for the first record that does not. with_field=True adds
    the name of that field: (True, value, "meta.temp").

    The records are the fields of TEMP_FIELDS (see there and is_table_temp). A row that records
    another temperature was generated some other way, and sampling_arm() alone would file it as
    "protocol" as long as nobody wrote a `sampling` field."""
    for name, v in recorded_temps(row):
        if not is_table_temp(v):
            return (True, v, name) if with_field else (True, v)
    return (False, None, None) if with_field else (False, None)


# What the runner of each engine SENT about top-p and top-k under the tables' setting, next to
# temperature 0.2: the Ollama runners nothing, the llama.cpp runner top-p 0.9 and top-k 40 (the
# request literals of repro_meta.ps1: New-OllamaBody / New-LcppBody; selftest_aggregate.py compares
# this table with those functions). None = "the request does not carry the field".
TABLE_SENT = {"ollama": {"top_p": None, "top_k": None},
              "llama.cpp": {"top_p": 0.9, "top_k": 40}}
SENT_FIELDS = ("top_p", "top_k")
# The texts that say in words "the request did not carry this field". These three and no other:
# "not sent" is what the v2 runners write (repro_meta.ps1, $script:BenchNotSent), "engine default"
# is the earlier wording of that marker and what the agentic harness writes on its own, "model
# default" is what the driver of the 2026-12-05 study wrote. Compared without case and outer blanks.
NOT_SENT_TEXTS = ("not sent", "engine default", "model default")
# Where a row can say what its request carried, besides meta itself and the top level of the row:
# a nested record under one of these names, in meta or at the top level (meta.sent.top_p,
# meta.options.top_p, options.top_k - the shape of an Ollama request body). No runner of this
# benchmark writes one and no corpus row has one (measured 2026-12-07: no meta block of the 12,176
# corpus rows holds an object, no row has a top-level `sent` or `options`); they are read so that
# a row made by some other script cannot carry its top-p past the check one level down.
SENT_CONTAINERS = ("sent", "options")
# What meta.sampler_<field>_source says about the value in force (repro_meta.ps1, "sampler settings
# that applied" - the six markers the v2 runners write, and no other):
#   the runner put the value into the request -> it is a SENT value, to be held against TABLE_SENT.
#     "card" is one of these: the value comes from the model's entry in vendor_cards.json and was sent
#     with the request. The marker is "card" also when the entry was read in generation_config.json,
#     which the rule of METHODOLOGY.md 2.13 admits only when the author's README names no sampling value;
#   the value was in force without being sent -> not looked at ("unknown": the runner could not
#     establish the value in force; what it sent it always knows).
# Compared without case and outer blanks. A marker that is none of the six cannot be read.
SOURCE_SENT = ("sent", "card")
SOURCE_INHERITED = ("package", "engine", "engine-documented", "unknown")


def row_engine(row):
    """"ollama" / "llama.cpp" as the row records it, else None.

    meta.engine where it is written (every llama.cpp row of the corpus, every row of the v2
    runners); a row with meta.ollama (the Ollama version; 8,959 corpus rows) and no meta.engine is
    an Ollama row. A row without a meta block records no engine."""
    meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
    e = meta.get("engine")
    if isinstance(e, str) and e.strip():
        e = e.strip().lower()
        return {"llamacpp": "llama.cpp", "llama-cpp": "llama.cpp", "lcpp": "llama.cpp"}.get(e, e)
    if meta.get("ollama") is not None:
        return "ollama"
    return None


def _sent_value(v):
    """One record of what a request carried for top-p / top-k -> ("absent" | "not sent" | "sent" |
    "unreadable", number or None).

    A number or a numeric text is a sent value. One of NOT_SENT_TEXTS says in words that the field
    was left to the model or the engine. null, an absent field and an empty text record nothing.
    Everything else cannot be read and is reported as such: a boolean, a list, an object - and any
    OTHER text. Until the review of 2026-12-07 every text that float() could not parse was filed
    under "not sent", so a row recording a sent top-p as "0,95" (a decimal comma: what a
    culture-sensitive conversion writes on a non-English Windows), "0.95 (sent)" or "sent: 0.95"
    passed on Ollama, where "not sent" is what the runner does. The check of the temperature next
    to it (is_table_temp) was fail-closed all along; this one now is too."""
    if v is None:
        return "absent", None
    if isinstance(v, bool) or isinstance(v, (list, dict)):
        return "unreadable", None
    if isinstance(v, (int, float)):
        return "sent", float(v)
    if isinstance(v, str):
        t = v.strip()
        if not t:
            return "absent", None
        try:
            return "sent", float(t)
        except ValueError:
            pass
        if " ".join(t.lower().split()) in NOT_SENT_TEXTS:
            return "not sent", None
    return "unreadable", None


def _sent_field(key):
    """"top_p" / "top_k" when the key names that field in any spelling - top_p, topP, top-p,
    "Top K" (letters only, case ignored) - else None. meta.sampler_top_p is NOT such a key: it is
    the value in force, read separately and only where the row marks it as sent."""
    if not isinstance(key, str):
        return None
    return {"topp": "top_p", "topk": "top_k"}.get(re.sub(r"[^a-z]", "", key.lower()))


def sent_records(row):
    """[(field, where it is recorded, kind, number, value as stored)] for top_p and top_k: every
    place where the row says what the REQUEST carried -
      * meta.<field> (the v2 runners) and a top-level <field> (no runner writes it), in any
        spelling of the name (_sent_field);
      * the same one level down, in a nested record named in SENT_CONTAINERS (meta.sent.top_p,
        meta.options.top_p, options.top_k; no runner writes one);
      * meta.sampler_<field> when meta.sampler_<field>_source is one of SOURCE_SENT: "sent", or
        "card" (the value in force, which the v2 runners mark as put into the request by them);
      * meta.sampler_<field>_source itself when it is a marker nobody documented - neither one of
        SOURCE_SENT nor one of SOURCE_INHERITED: kind "unreadable source". Whether the value in
        force was sent cannot be read from it.
    A value in force that came from the model package or from the engine's defaults is not a sent
    value and is not looked at: under the tables' setting those are inherited, and differ between
    models by design (METHODOLOGY 2.13). A value in force without any source marker is not looked
    at either: nothing says it was sent (the v2 runners always write the marker). Other sampler
    fields a request can carry (min-p, a repetition penalty, mirostat) are not looked at: no
    runner of the tables sends one.

    Second repair after the review of 2026-12-07: until then only the marker "sent" was read, so
    a value sent from a vendor card ("card") and a value under a marker of some other wording
    ("request", "Sent by runner") were both taken for values in force that had not been sent -
    the same fail-open reading that _sent_value had for texts."""
    meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
    places = [("meta.", meta), ("", row)]
    for prefix, d in (("meta.", meta), ("", row)):
        for c in SENT_CONTAINERS:
            if isinstance(d.get(c), dict):
                places.append((prefix + c + ".", d[c]))
    found = {f: [] for f in SENT_FIELDS}
    for prefix, d in places:
        for key, v in d.items():
            f = _sent_field(key)
            if f is None:
                continue
            kind, num = _sent_value(v)
            if kind != "absent":
                found[f].append((f, prefix + key, kind, num, v))
    for f in SENT_FIELDS:
        src = meta.get("sampler_%s_source" % f)
        if src is None or (isinstance(src, str) and not src.strip()):
            continue                        # no marker: nothing says the value in force was sent
        marker = " ".join(src.lower().split()) if isinstance(src, str) else None
        if marker in SOURCE_SENT:
            v = meta.get("sampler_" + f)
            kind, num = _sent_value(v)
            found[f].append((f, "meta.sampler_" + f, "unreadable" if kind in ("absent", "not sent") else kind, num, v))
        elif marker not in SOURCE_INHERITED:
            found[f].append((f, "meta.sampler_%s_source" % f, "unreadable source", None, src))
    return [rec for f in SENT_FIELDS for rec in found[f]]


def sent_problem(row):
    """None when nothing the row records about a SENT top-p or top-k contradicts the tables'
    setting; otherwise a text that says what does (third report of the auditor, error 7.1).

    The tables' setting is one instruction per engine (TABLE_SENT): temperature 0.2 and nothing
    else on Ollama; temperature 0.2, top-p 0.9 and top-k 40 on llama.cpp. So
      * a row of an Ollama run that records a sent top-p or top-k - any number - was not generated
        under it;
      * a row of a llama.cpp run that records another number than 0.9 / 40, or says in words that
        the field was not sent, was not either;
      * a row that records no engine must not record a number that neither runner sends;
      * a row that names an engine the tables have no runner for ("vllm") and records anything
        about a sent top-p or top-k is refused: there is nothing to compare its record with
        (until the review of 2026-12-07 it was read like a row without an engine and passed with
        the llama.cpp values);
      * a record that cannot be read - a boolean, a list, an object, or a text that is neither a
        number nor one of NOT_SENT_TEXTS - refuses the row like any other row whose sampler
        record cannot be read; so does a meta.sampler_<field>_source that is none of the markers
        the runners write (SOURCE_SENT, SOURCE_INHERITED).
    A row that records nothing about top-p and top-k passes: no row of the corpus does record
    them (measured on 2026-12-06: 0 of 12,176), the runner scripts of the time vouch for what was
    sent. The check does not look at values that were in force without being sent."""
    recs = sent_records(row)
    if not recs:
        return None
    name = lambda f: f.replace("_", "-")

    def said(f, kind, num):
        if kind == "not sent":
            return "that no %s was sent" % name(f)
        return "a sent %s of %s" % (name(f), fmt_num(num) if num == num and abs(num) < 1e6 else repr(num))

    def fits(e, f, kind, num):
        want = TABLE_SENT[e][f]
        return want is None if kind == "not sent" else (want is not None and abs(num - want) < 1e-9)

    def sends(e, f):
        want = TABLE_SENT[e][f]
        return "the %s runner sends %s" % (e, "no %s" % name(f) if want is None else "%s %s" % (name(f), fmt_num(want)))

    for f, where, kind, num, raw in recs:
        if kind == "unreadable":
            return ("its record of the %s that was sent (%s = %s) cannot be read: it is neither a number nor one of the "
                    "texts that say the field was not sent (%s)"
                    % (name(f), where, json.dumps(raw, ensure_ascii=True)[:80], ", ".join('"%s"' % t for t in NOT_SENT_TEXTS)))
        if kind == "unreadable source":
            return ("its marker of where the %s in force came from (%s = %s) cannot be read: it is none of the markers the "
                    "runners write (%s: the value was sent with the request; %s: it was not), so whether that value was sent "
                    "is not known"
                    % (name(f), where, json.dumps(raw, ensure_ascii=True)[:80], ", ".join('"%s"' % t for t in SOURCE_SENT),
                       ", ".join('"%s"' % t for t in SOURCE_INHERITED)))
    engine = row_engine(row)
    if engine in TABLE_SENT:
        for f, where, kind, num, _ in recs:
            if not fits(engine, f, kind, num):
                return "it records %s (%s); under the tables' sampler setting %s" % (said(f, kind, num), where, sends(engine, f))
        return None
    engines = sorted(TABLE_SENT)
    if engine is not None:
        # an engine the tables have no runner for: its record cannot be held against any instruction
        f, where, kind, num, _ = recs[0]
        return ("it names the engine %r and records %s (%s); the tables hold rows of two engines only (%s), and what a "
                "request of another engine carried cannot be checked against either runner"
                % (engine, said(f, kind, num), where, " and ".join(engines)))
    # no engine recorded: the record must be what ONE of the runners sends
    for f, where, kind, num, _ in recs:
        if not any(fits(e, f, kind, num) for e in engines):
            return ("it records %s (%s) and no engine; under the tables' sampler setting %s"
                    % (said(f, kind, num), where, " and ".join(sends(e, f) for e in engines)))
    if not any(all(fits(e, f, kind, num) for f, _, kind, num, _ in recs) for e in engines):
        return ("it records %s and no engine; neither runner sends that combination (%s)"
                % (" and ".join("%s (%s)" % (said(f, kind, num), where) for f, where, kind, num, _ in recs),
                   "; ".join(", ".join(sends(e, f) for f in SENT_FIELDS) for e in engines)))
    return None


def canon_key(tag, canon_map):
    """Corpus model tag -> canonical model key: models_meta.json "canon" where the tag is listed,
    else the tag normalised. One function for the page builder, the summary and the sampler guard,
    so that "the model registered under this key" means the same row everywhere."""
    if tag in canon_map:
        return canon_map[tag]
    s = str(tag).lower()
    if s.startswith("hf.co/"):
        s = s.rsplit("/", 1)[-1]
    return re.sub(r"[^a-z0-9.]+", "-", s).strip("-")


def read_run_conditions(meta):
    """models_meta.json -> "run_conditions", normalised: {canon key: {"note": text, "unranked": bool}}.

    A model is registered there when its rows were NOT generated under the corpus conditions (one
    run of June 2026). An entry is either the note alone, as a text, or an object
        {"note": "what differed, in the page's language", "unranked": true}
    "unranked": true (third report of the auditor, error 5) means: the row is shown with its score
    and its conditions, but it has no place, is counted in no tie group and is outside the integral
    ranking - a score measured under another temperature and twice the token budget is not a place
    among scores measured under the tables' conditions. Keys that start with "_" are comments. An
    entry without a note registers nothing: an exception has to say what differed.

    "unranked" is true, false or absent. Any other value - "true" as a text, 1, "yes" - raises
    DefinitionError (repair after the review of 2026-12-07; until then such a value was read as
    "ranked" without a word, and a row the registry meant to take out of the ranking kept its
    place): whether a row has a place is not guessed from a value nobody documented."""
    rc = meta.get("run_conditions") if isinstance(meta, dict) and isinstance(meta.get("run_conditions"), dict) else {}
    out = {}
    for k, v in rc.items():
        if not isinstance(k, str) or k.startswith("_"):
            continue
        note, unranked = v, False
        if isinstance(v, dict):
            note, unranked = v.get("note"), v.get("unranked", False)
            if unranked is None:
                unranked = False
            if not isinstance(unranked, bool):
                raise DefinitionError(
                    "models_meta.json -> run_conditions -> %r: \"unranked\" is %s; it must be true or false (or absent, "
                    "which means false). Whether the row has a place is not guessed from anything else: correct the entry."
                    % (k, json.dumps(unranked, ensure_ascii=True)[:80]))
        if isinstance(note, str) and note.strip():
            out[k] = {"note": note.strip(), "unranked": unranked}
    return out


def run_condition_models(bench):
    """-> callable(model tag) -> bool: is the model registered in <bench>/models_meta.json under
    "run_conditions" as generated under other conditions than the corpus? (One run of June 2026.)
    Such a model is named on the page as the exception; the checks of the recorded temperature and
    of a sent top-p / top-k do not stop on it. No registry in the directory (a bare fixture):
    nobody is exempt."""
    try:
        with open(os.path.join(bench, "models_meta.json"), encoding="utf-8") as fh:
            meta = json.load(fh)
    except (OSError, ValueError):
        return lambda tag: False
    if not isinstance(meta, dict):
        return lambda tag: False
    canon_map = meta.get("canon") if isinstance(meta.get("canon"), dict) else {}
    keys = set(read_run_conditions(meta))      # DefinitionError on an unreadable "unranked": the load stops
    return lambda tag: isinstance(tag, str) and canon_key(tag, canon_map) in keys


def load_rows(resfiles=RESFILES, bench=BENCH, tests=None, warn=None, allow_samples=False):
    """-> (cells, models, hashes)

    cells   {(model, test_id): [row, ...]} in file order, files in the given order
    models  model names in order of first appearance
    hashes  {id(row): row_hash} (the rows stay alive in `cells`, so id() is stable)

    A line that is not valid JSON (a runner was still writing it, or a copy was cut short) is
    skipped WITH a warning. The two old loaders disagreed - one crashed and left yesterday's
    table in place, the other dropped the row without a word; both hid the problem. A row
    without a model name or a test id cannot belong to any cell and is skipped the same way.

    Raises StudyDataError (nothing is returned, so nothing can be scored) when
      * a file is named results_study_*: the study keeps two sampling arms under one model tag,
        and scoring.scored_rows takes one row per sample index - it would silently score
        whichever arm was written first;
      * a row carries the study's protocol stamp (someone appended study rows to a corpus file);
      * a row was generated under a sampler setting other than TABLE_SAMPLING - any row of the
        file, scored or not, a retry included: one table holds one sampler setting, and a retry
        arrow must describe the same setting as the cell it sits on;
      * a row's own record of its sampler setting cannot be read or contradicts itself
        (sampling_problem): a `sampling` or meta.sampling value that is not a text, or the two
        fields naming different settings;
      * a row filed under TABLE_SAMPLING records another temperature than TABLE_TEMP (meta.temp
        or one of the other fields of TEMP_FIELDS, see temp_problem) - unless its model is
        registered in models_meta.json -> run_conditions;
      * a row filed under TABLE_SAMPLING records a SENT top-p or top-k other than what the runner
        of its engine sends (TABLE_SENT, see sent_problem) - with the same registered exception;
      * a row's `meta` is neither null nor an object: meta is where a row records the temperature
        sent, its token budget and whether it is a retry, so such a row can neither be checked
        nor scored (scoring.is_retry would raise on it);
      * a row records a token budget that is not a budget (scoring.budget_problem): meta.num_predict,
        n_predict or max_tokens that is there and is not a positive whole number below 10**12 -
        -1 (an engine's "no limit"), 0, a text, a fraction. The row was generated under other
        limits than the tables', and whether its generation was cut at a cap cannot be told
        (scoring.budget gives None for it). Any row of the file, scored or not, a retry included,
        and no model is exempt: run_conditions registers a run measured under other conditions,
        not a record that cannot be read;
      * a row in another form that scoring.record_problem names: a meta.retrunc that is not a JSON
        boolean (the text "false" was read as a set flag), an eval_count that is a boolean (true
        was read as one token). Since 2026-12-12 (external audit of 2026-12-11, 6.3.a / 6.3.e; the
        graders' command lines refused such rows from 2026-12-11); no stored row has either form;
      * a row carries a `sample` index. The published tables are one generation per cell by
        definition: a model scored on k samples has a fractional score that falls between the
        tiers of 220 models scored on one, and a one-sample top-up of an existing cell would
        replace the stored answer. Sampled runs live in results_study_*.jsonl and
        results_v2_*.jsonl and are scored by their own tools.
    allow_samples=True is for a caller that reads a sampled file on purpose: rows with a sample
    index are then accepted, but a cell whose base rows mix indexed and un-indexed rows
    (scoring.has_mixed_samples) is still refused - the two layouts cannot be combined into one
    score. No published table is built that way.
    """
    warn = warn or (lambda s: sys.stderr.write(s + "\n"))
    exempt = run_condition_models(bench)
    cells, models, hashes, seen = {}, [], {}, set()
    where = {}                # (model, test_id) -> "file line n" of its first row, for messages
    for f in resfiles:
        if is_study_file(f):
            raise StudyDataError(
                "%s is a file of the sampling study (results_study_*.jsonl). Study rows are never part "
                "of the corpus: they hold two sampling arms under one model tag. Remove it from the "
                "list of result files; the study has its own script, study_table.py." % f)
        p = os.path.join(bench, f)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8-sig") as fh:
            for no, ln in enumerate(fh, 1):
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    r = json.loads(ln)
                except ValueError:
                    warn("WARN: %s line %d is not valid JSON - row skipped" % (f, no))
                    continue
                if not isinstance(r, dict):
                    warn("WARN: %s line %d is not a JSON object - row skipped" % (f, no))
                    continue
                m, tid = r.get("model"), r.get("test_id")
                if r.get("meta") is not None and not isinstance(r.get("meta"), dict):
                    kind = {str: "a text", list: "a list", bool: "a boolean", int: "a number", float: "a number"}.get(
                        type(r.get("meta")), type(r.get("meta")).__name__)
                    raise StudyDataError(
                        "%s line %d (model %r, test %r): its `meta` field is %s, not an object. meta is where a "
                        "row records the temperature that was sent, its token budget and whether it is a retry; a "
                        "row whose meta cannot be read can neither be shown to belong to these tables nor be "
                        "scored. No runner writes such a row: repair it or remove it from %s."
                        % (f, no, m, tid, kind, f))
                bad_budget = scoring.budget_problem(r)
                if bad_budget:
                    raise StudyDataError(
                        "%s line %d (model %r, test %r): %s. A token budget is a positive whole number: -1 is an engine's "
                        "\"no limit\", and 0, a text or a fraction is no number of tokens to generate. A row that records "
                        "such a value was generated under other limits than the tables' (METHODOLOGY.md section 1, 2.6): "
                        "whether its generation was cut at a cap cannot be told, and neither another field of the row "
                        "nor the budget of its tier is taken in its place. The runners of the tables record the budget "
                        "they sent, a positive number: repair the row or remove it from %s."
                        % (f, no, m, tid, bad_budget, f))
                # the other forms scoring.record_problem names (integration of the fixes of the external audit,
                # 2026-12-12, 6.3.a / 6.3.e: the graders' command lines refused them, this path read them)
                bad_record = scoring.record_problem(r)
                if bad_record:
                    raise StudyDataError(
                        "%s line %d (model %r, test %r): %s. No runner writes such a row, and the scoring cannot read "
                        "it as it stands (a text 'false' read as a set retry flag, true read as one token): repair "
                        "the row or remove it from %s." % (f, no, m, tid, bad_record, f))
                if is_study_row(r):
                    raise StudyDataError(
                        "%s line %d (model %r, test %r) is a row of the sampling study (protocol stamp "
                        "%r). Study rows must not be appended to a corpus file: remove them."
                        % (f, no, m, tid, (r.get("meta") or {}).get("protocol_version") or r.get("protocol_version")))
                if sampling_arm(r) != TABLE_SAMPLING:
                    raise StudyDataError(
                        "%s line %d (model %r, test %r) was generated under the sampler setting %r. The tables "
                        "hold one sampler setting only, %r (temperature 0.2 sent by the runner): scores measured "
                        "under different sampler settings are not comparable and must not stand in one table "
                        "(METHODOLOGY.md 2.13, 6.1). A run with other sampler settings is a study - its rows "
                        "belong in results_study_*.jsonl, which study_table.py reads. Remove these rows from %s."
                        % (f, no, m, tid, sampling_arm(r), TABLE_SAMPLING, f))
                unreadable = sampling_problem(r)
                if unreadable:
                    raise StudyDataError(
                        "%s line %d (model %r, test %r): %s. The tables hold one sampler setting only, %r "
                        "(temperature 0.2 sent by the runner), and a row is taken for it only when nothing in the "
                        "row says otherwise (METHODOLOGY.md 2.13, section 5). No runner writes such a row: "
                        "repair it or remove it from %s."
                        % (f, no, m, tid, unreadable, TABLE_SAMPLING, f))
                bad_temp, temp, temp_field = temp_problem(r, with_field=True)
                if bad_temp and not exempt(m):
                    raise StudyDataError(
                        "%s line %d (model %r, test %r) records the temperature %r (%s). The tables hold "
                        "rows generated with temperature %s sent by the runner: scores measured "
                        "under different sampler settings are not comparable and must not stand in one table "
                        "(METHODOLOGY.md 2.13, 6.1). The row's `sampling` field does not say so (it is absent, or "
                        "says protocol), which is why the recorded temperature is checked as well. A run with other sampler settings is a "
                        "study - its rows belong in results_study_*.jsonl. Remove these rows from %s; if the "
                        "run is to stay in the tables as a declared exception, register the model in "
                        "models_meta.json -> \"run_conditions\"."
                        % (f, no, m, tid, temp, temp_field, TABLE_TEMP, f))
                bad_sent = sent_problem(r)
                if bad_sent and not exempt(m):
                    raise StudyDataError(
                        "%s line %d (model %r, test %r): %s. The tables hold rows generated under one instruction "
                        "per engine - temperature %s sent, and on llama.cpp also top-p %s and top-k %s; a row whose "
                        "request carried anything else about top-p or top-k is another sampler setting, and scores "
                        "measured under different sampler settings must not stand in one table (METHODOLOGY.md 2.13, "
                        "6.1). The row's `sampling` field does not say so (it is absent, or says protocol), which is "
                        "why what the row records as sent is checked as well. A run with other sampler settings is a "
                        "study - its rows belong in results_study_*.jsonl. Remove these rows from %s; if the run is "
                        "to stay in the tables as a declared exception, register the model in models_meta.json -> "
                        "\"run_conditions\"."
                        % (f, no, m, tid, bad_sent, TABLE_TEMP, fmt_num(TABLE_SENT["llama.cpp"]["top_p"]),
                           fmt_num(TABLE_SENT["llama.cpp"]["top_k"]), f))
                if r.get("sample") is not None and not allow_samples:
                    mixed = any(x.get("sample") is None and not scoring.is_retry(x) for x in cells.get((m, tid), []))
                    raise StudyDataError(
                        "%s line %d (model %r, test %r) carries a sample index (sample = %r)%s. The published "
                        "tables are one generation per cell: a multi-sample run gives a fractional score that "
                        "cannot share tie groups with models measured on one generation, and it must never "
                        "replace an answer that is already stored (METHODOLOGY.md 2.1, 2.13). Sampled runs "
                        "belong in results_study_*.jsonl (study_table.py) or results_v2_<suite>.jsonl (the v2 "
                        "checkers). Remove these rows from %s."
                        % (f, no, m, tid, r.get("sample"),
                           ", and the cell already holds a row without one (%s): the two layouts cannot be "
                           "combined into one score" % where.get((m, tid), "earlier in the corpus") if mixed else "", f))
                if not isinstance(m, str) or not m or not isinstance(tid, str) or not tid:
                    warn("WARN: %s line %d has no model name or no test id - row skipped" % (f, no))
                    continue
                if tests is not None and tid not in tests:
                    continue
                where.setdefault((m, tid), "%s line %d" % (f, no))
                cells.setdefault((m, tid), []).append(r)
                hashes[id(r)] = row_hash(r, ln)
                if m not in seen:
                    seen.add(m)
                    models.append(m)
    for (m, tid), rows in cells.items():
        # only reachable with allow_samples: a legacy row next to sampled rows of the same cell
        if scoring.has_mixed_samples(rows):
            raise StudyDataError(
                "the cell %r / %r (first row: %s) holds base rows with a sample index next to rows without "
                "one. The two layouts cannot be combined into one score: taking the sampled rows discards the "
                "stored answer, taking the stored answer discards the samples. Move the sampled run to a "
                "results file of its own." % (m, tid, where.get((m, tid), "?")))
    return cells, models, hashes


def scored_rows(rows):
    """scoring.scored_rows, with the one error it can raise turned into a message for the command
    line: a cell that mixes rows with and without a sample index (scoring.MixedSamplesError)."""
    try:
        return scoring.scored_rows(rows)
    except scoring.MixedSamplesError as e:
        raise StudyDataError(str(e))


def input_stamp(files, directory):
    """[name, size, mtime_ns] per existing file - lets a reader detect a stale master_cells.json."""
    out = []
    for f in files:
        p = os.path.join(directory, f)
        if os.path.exists(p):
            st = os.stat(p)
            out.append([f, st.st_size, st.st_mtime_ns])
    return out


# ----------------------------------------------------------------------------- grader plumbing

def make_grade(grade_one):
    """Adapt a suite's grade_one to callable(test, row) -> (ok, reason).

    Contract 2 of the audit fix: graders take grade_one(test, response, row=None). A grader that
    still has the two-argument signature (the pristine pre-audit copies, used to measure
    before/after) is called without `row` instead of crashing.
    """
    try:
        params = inspect.signature(grade_one).parameters
        takes_row = "row" in params or any(p.kind is p.VAR_KEYWORD for p in params.values())
    except (TypeError, ValueError):
        takes_row = True

    def grade(test, row):
        resp = row.get("response", "")
        if takes_row:
            return grade_one(test, resp, row=row)
        return grade_one(test, resp)
    grade.takes_row = takes_row
    return grade


def _local_module(name, dirs):
    for d in dirs:
        p = os.path.join(d, name + ".py")
        if os.path.isfile(p):
            return p
    return None


def grader_fingerprint(entry="grader", dirs=(BENCH,)):
    """Hash of the grader's source and of every local module it imports, plus the interpreter.

    Static (ast) on purpose: walking sys.modules would make the hash depend on what the calling
    process happened to import, and a cache that is valid from master_table.py but not from
    build_combined.py is worse than no cache. The Python version is part of it because the
    verdict comes from RUNNING model code.
    """
    todo, seen, h = [entry], {}, hashlib.sha1()
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        p = _local_module(name, dirs)
        if p is None:
            continue
        with open(p, "rb") as fh:
            src = fh.read()
        seen[name] = src
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                todo.extend(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                todo.append(node.module.split(".")[0])
    h.update(("schema=%s py=%d.%d\n" % (CACHE_SCHEMA, sys.version_info[0], sys.version_info[1])).encode())
    for name in sorted(seen):
        h.update(name.encode() + b"\0" + hashlib.sha1(seen[name]).digest())
    return h.hexdigest()


class VerdictCache:
    """Verdicts on disk: {grader fingerprint: {test_hash:row_hash: [ok, reason]}} in one JSON file.

    The full key of a verdict is therefore (test definition, stored row, grader source): edit one
    test and only its rows are regraded, edit the grader and nothing of the old generation is
    reused. The file keeps the MAX_GENERATIONS most recently written grader versions and drops older
    ones, so it cannot grow without bound. Saved atomically (temp file + replace) because a long
    cold run is exactly the kind of run that gets interrupted; before saving, the file is read
    again and merged, so two runs sharing it do not erase each other's work.
    """

    def __init__(self, path, fingerprint):
        self.path, self.fingerprint, self.dirty = path, fingerprint, 0
        self.gens = self._read()
        self.data = self.gens.setdefault(fingerprint, {"used": 0, "verdicts": {}})["verdicts"]

    def _read(self):
        """-> {fingerprint: {"used": unix time, "verdicts": {...}}}; {} if missing or unreadable."""
        if not self.path or not os.path.exists(self.path):
            return {}
        try:
            with open(self.path, encoding="utf-8") as fh:
                blob = json.load(fh)
        except (OSError, ValueError):
            return {}           # a damaged cache costs a cold run, never a wrong verdict
        if not isinstance(blob, dict):
            return {}
        gens = blob.get("generations")
        if gens is None and isinstance(blob.get("verdicts"), dict) and blob.get("fingerprint"):
            # the single-generation layout written by the first version of this cache
            gens = {blob["fingerprint"]: {"used": 0, "verdicts": blob["verdicts"]}}
        out = {}
        for fp, g in (gens or {}).items():
            if isinstance(g, dict) and isinstance(g.get("verdicts"), dict):
                out[fp] = {"used": g.get("used") or 0, "verdicts": g["verdicts"]}
        return out

    def get(self, key):
        v = self.data.get(key)
        return (bool(v[0]), v[1]) if v else None

    def put(self, key, ok, why):
        self.data[key] = [1 if ok else 0, why]
        self.dirty += 1

    def save(self):
        if not self.path or not self.dirty:
            return
        for fp, g in self._read().items():
            if fp != self.fingerprint:
                self.gens[fp] = g                       # another run's generation: theirs is newer
            else:
                for k, v in g["verdicts"].items():      # same grader, concurrent run: union
                    self.data.setdefault(k, v)
        self.gens[self.fingerprint] = {"used": time.time(), "verdicts": self.data}
        keep = sorted(self.gens, key=lambda fp: self.gens[fp]["used"], reverse=True)[:MAX_GENERATIONS]
        self.gens = {fp: self.gens[fp] for fp in keep}
        tmp = self.path + ".tmp%d" % os.getpid()
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"protocol": scoring.PROTOCOL_VERSION, "generations": self.gens}, fh, ensure_ascii=False)
        os.replace(tmp, self.path)
        self.dirty = 0


# ---- worker side -------------------------------------------------------------------------
_W = {}


def _init_worker(src_dirs, testfiles, cwd_root, tests_dir=None):
    """Runs once in every pool process.

    Each worker gets its OWN empty working directory. Model programs are run by grader.py; some
    of its execution paths do not set cwd, so a program that writes "out.txt" writes it into the
    cwd of whoever is grading. Serially that only littered the benchmark directory; in a pool two
    programs writing the same relative name would corrupt each other's run.
    """
    for d in reversed(src_dirs):
        if d not in sys.path:
            sys.path.insert(0, d)
    if cwd_root:
        d = os.path.join(cwd_root, "w%d" % os.getpid())
        os.makedirs(d, exist_ok=True)
        os.chdir(d)
    import grader
    _W["tests"], _ = load_tests(testfiles, tests_dir or src_dirs[0])
    _W["grade"] = make_grade(grader.grade_one)


def _grade_job(job):
    """-> (index, ok, reason, seconds, crashed)"""
    i, tid, row = job
    t0 = time.time()
    try:
        ok, why = _W["grade"](_W["tests"][tid], row)
        return i, bool(ok), str(why), time.time() - t0, False
    except Exception as e:  # a grader bug must not abort a 7,600-row run (audit #14)
        return i, False, "grader-crash: %s: %s" % (type(e).__name__, e), time.time() - t0, True


# A time limit in a grader reason: "timeout>60s", "... [timeout in block 2 of 4]". Anchored on a
# word start, because t10_html_clock's structural reason quotes the JS function it looked for
# ("missing ['one of setinterval|settimeout|...']") - a plain substring match re-measured those
# ordinary fails for nothing.
_TIMEOUT = re.compile(r"(?<![a-z])timeout", re.I)


def is_suspect(res, slow_s=None):
    """A FAIL that may be the grading host's fault: a time limit was hit, or the job was slow.

    res = (index, ok, reason, seconds, crashed) as returned by _grade_job.
    """
    slow_s = SLOW_FAIL_S if slow_s is None else slow_s
    return (not res[1]) and (not res[4]) and bool(_TIMEOUT.search(res[2]) or res[3] >= slow_s)


def default_jobs():
    # Half the logical CPUs: model code is CPU-bound and every job also starts an interpreter.
    # Oversubscribing turns "slow but correct" into "timeout", i.e. into a false FAIL.
    return max(1, min(8, (os.cpu_count() or 2) // 2))


def grade_rows(tests, cells, hashes, src_dirs=(BENCH,), testfiles=TESTFILES, jobs=None,
               cache=None, confirm_timeouts=True, log=None, tests_dir=None, slow_fail_s=None):
    """Grade every row that scoring.score_cell will ask about. -> (verdicts, stats)

    verdicts {id(row): (ok, reason)}
    Only scored base rows and retry rows are graded; surplus duplicate base rows are never
    looked at by the protocol, so executing them was pure cost.
    """
    log = log or (lambda s: None)
    jobs = default_jobs() if jobs is None else jobs
    thash = {tid: test_hash(t) for tid, t in tests.items()}
    verdicts, todo = {}, []
    for (m, tid), rows in cells.items():
        for r in scored_rows(rows) + scoring.retry_rows(rows):
            if id(r) in verdicts or not scoring.is_usable(r):
                continue
            key = thash[tid] + ":" + hashes[id(r)]
            hit = cache.get(key) if cache else None
            if hit is not None:
                verdicts[id(r)] = hit
            else:
                verdicts[id(r)] = None
                todo.append((key, tid, r, m))
    stats = {"rows": len(verdicts), "cached": len(verdicts) - len(todo), "graded": len(todo),
             "crashed": [], "rechecked": 0, "overturned": 0, "unconfirmed": 0, "seconds": 0.0, "jobs": jobs}
    if not todo:
        return verdicts, stats
    t0 = time.time()
    cwd_root = tempfile.mkdtemp(prefix="bench_grade_cwd_")
    results = {}

    def run(indices, workers, label):
        done, last = 0, time.time()
        if workers <= 0:  # in-process: for debugging and tiny unit tests only
            old = os.getcwd()
            _init_worker(list(src_dirs), testfiles, cwd_root, tests_dir)
            try:
                for i in indices:
                    results[i] = _grade_job((i, todo[i][1], todo[i][2]))
            finally:
                os.chdir(old)
            return
        with concurrent.futures.ProcessPoolExecutor(
                max_workers=workers, initializer=_init_worker,
                initargs=(list(src_dirs), testfiles, cwd_root, tests_dir)) as ex:
            futs = [ex.submit(_grade_job, (i, todo[i][1], todo[i][2])) for i in indices]
            try:
                for fu in concurrent.futures.as_completed(futs):
                    res = fu.result()
                    results[res[0]] = res
                    done += 1
                    if cache is not None and not res[4] and not is_suspect(res, slow_fail_s):
                        cache.put(todo[res[0]][0], res[1], res[2])
                    if time.time() - last > 30:
                        last = time.time()
                        log("  %s: %d/%d rows, %.0f s" % (label, done, len(indices), time.time() - t0))
                        if cache is not None:
                            cache.save()
            except BaseException:
                # keep what is already graded: an interrupted cold run resumes instead of restarting
                for fu in futs:
                    fu.cancel()
                if cache is not None:
                    cache.save()
                raise

    try:
        run(range(len(todo)), jobs, "grading")
        # A time limit hit while the pool was busy says "slow under load", not "wrong". Before
        # such a FAIL is believed (and cached) the row is graded again with the pool nearly idle:
        # at most two at a time. A real endless loop times out again; a correct program that
        # needed 50 of its 60 seconds does not lose its cell to how busy the grading host was.
        suspects = sorted(i for i, res in results.items() if is_suspect(res, slow_fail_s))
        confirmed = set()
        if suspects and confirm_timeouts:
            # Also with --jobs 1 (the default on a 2-3 CPU host): the first pass was serial there,
            # but the host can still have been busy with something else, and a FAIL that the cache
            # will repeat for ever deserves a second measurement.
            stats["rechecked"] = len(suspects)
            before = {i: results[i][1] for i in suspects}
            quiet = 2 if jobs >= 4 else min(1, jobs)
            log("  re-checking %d slow or timed-out FAIL verdict(s), %d at a time" % (len(suspects), max(1, quiet)))
            run(suspects, quiet, "re-checking")
            stats["overturned"] = sum(1 for i in suspects if results[i][1] != before[i])
            confirmed = set(suspects)
        stats["unconfirmed"] = len(suspects) - len(confirmed)
    finally:
        shutil.rmtree(cwd_root, ignore_errors=True)
    for i, (key, tid, r, m) in enumerate(todo):
        _, ok, why, _, crashed = results[i]
        verdicts[id(r)] = (ok, why)
        if crashed:
            # scored as a FAIL for this run, never cached: the next run tries again
            stats["crashed"].append([m, tid, why])
        elif cache is not None and (i in confirmed or not is_suspect(results[i], slow_fail_s)):
            # A slow or timed-out FAIL enters the cache only after it has been re-measured. With
            # --no-confirm-timeouts it is used for this run and measured again by the next one:
            # until 2026-12-06 it was cached, and a later default run trusted it without a re-check.
            cache.put(key, ok, why)
    if cache is not None:
        cache.save()
    stats["seconds"] = time.time() - t0
    return verdicts, stats


# ----------------------------------------------------------------------------- scoring

def devices_of(row):
    """GPU placement the row was generated on, as the v2 runners record it in meta.devices
    ("1" = one card, "0,1" = both). None for rows written before the field existed: their
    meta.gpus is a hard-coded label of the stand, not the placement of that run."""
    meta = (row or {}).get("meta")
    v = meta.get("devices") if isinstance(meta, dict) else None
    if isinstance(v, (list, tuple)):
        v = ",".join(str(x) for x in v)
    if v is None or isinstance(v, bool):
        return None
    v = ",".join(x for x in re.split(r"[\s,;]+", str(v).strip()) if x)
    return v or None


def lost_stop_kinds(lost_rows):
    """Why the LOST scored attempts of a cell did not finish: "cap", "length", "aborted", joined
    with "+" when a multi-sample cell holds more than one kind; None when every lost attempt
    finished by itself (a plainly wrong answer). Only scoring.stop_kind decides - the marker
    "ran into the token limit" must never appear on a generation that stopped by itself."""
    kinds = {scoring.stop_kind(r) for r in lost_rows}
    return "+".join(k for k in STOP_KINDS if k in kinds) or None


def _mid(xs):
    """Median of the numbers given (the mean of the two middle ones for an even count); None for none."""
    xs = sorted(xs)
    if not xs:
        return None
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0


def _measured(xs):
    """The values that are a measurement: numbers, not booleans, finite and above zero. (Until
    2026-12-11 _cell took any truthy number: True as 1.0, a negative count, NaN and -Infinity,
    which then reached the median and master_cells.json - external audit, 1.7. No stored row
    holds such a value: on 2026-12-11 the 13 332 rows of the 19 files bench/results*.jsonl -
    RESFILES and every results_*.jsonl - held 85 speeds and 56 token counts of 0, which were left
    out before too, and none of the others.)"""
    return [x for x in xs if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x > 0]


def _speeds(xs):
    """The speeds _cell takes the median of: the measurements (_measured) below SPEED_CAP when
    there is one, else the measurements as they are. A speed at or above SPEED_CAP is the
    sentinel of a failed measurement; next to a real speed it would pull the median of a
    multi-sample cell up, [100, 150000] to 75 050, under the cap and into the averages (external
    audit of 2026-12-11, 1.7). A cell that holds ONLY sentinels keeps one: the matrices print the
    speed of every cell, and summarize and build_combined leave it out of every average. On
    2026-12-11 the 13 stored cells with a sentinel held nothing else (no cell of the 19 files
    bench/results*.jsonl mixes the two, in one file or across files), so no published number
    moves."""
    good = _measured(xs)
    below = [x for x in good if x < SPEED_CAP]
    return below or good


def over_budget(rows, table_budget):
    """Did a scored generation use more tokens than the table allows a task? -> True / False.

    table_budget is the budget of the published table for this task (TABLE_BUDGET), or None when
    the task has none to compare with (WTF). A generation cannot produce more tokens than its own
    budget, so a token count above the table's budget shows that the row was generated under a
    larger one - also when the row itself records no budget, as the rows of the June 2026 runs do
    not. It says nothing about the answer: such a cell keeps its verdict and is marked."""
    if not table_budget:
        return False
    for r in rows:
        ev = r.get("eval_count")
        if isinstance(ev, (int, float)) and not isinstance(ev, bool) and ev > table_budget:
            return True
    return False


def _cell(s, lost_rows=(), table_budget=None):
    """scoring.score_cell result -> the compact, JSON-friendly cell both builders consume.

    f    pass fraction over the scored samples      k    number of scored samples
    tr   some scored sample did not finish by itself (also set on a PASSED cell: an answer that
         was complete before the generation ran on into its cap)
    sk   why the lost sample(s) did not finish - see lost_stop_kinds(); None for a passed cell
    rt   None / False / True: is there a larger-budget retry, and does it pass
    tok  tokens per second and  ev  output tokens: the MEDIAN over every scored sample that records
         the number (s["rows"]). With one sample - every cell of the published tables - that is
         simply the row's own number. Until 2026-12-06 both were read from the reported attempt,
         which is the first sample that PASSED: in a multi-sample cell that is a number chosen by
         its outcome (the generations that succeeded tend to be the shorter ones).
    dev  GPU placement (meta.devices) shared by the scored samples that record one; None when
         none records it, or when they ran on different placements (one median then mixes two
         conditions and carries no tag)
    ob   a scored sample used more tokens than the table's budget for the task (over_budget());
         False where the caller gives no table budget
    n    rows stored for the cell               why  the grader's reason for the reported attempt
    """
    rows = s.get("rows") or [s["row"] or {}]
    tok = _mid(_speeds([r.get("tok_s") for r in rows]))
    ev = _mid(_measured([r.get("eval_count") for r in rows]))
    devs = {devices_of(r) for r in rows} - {None}
    return {"f": s["frac"], "k": s["k"], "tr": bool(s["truncated"]), "sk": lost_stop_kinds(lost_rows),
            "rt": s["retry"],
            "tok": tok,
            "ev": int(round(ev)) if ev is not None else None,
            "dev": devs.pop() if len(devs) == 1 else None,
            "ob": over_budget(rows, table_budget),
            "n": s["attempts"], "why": s["reason"]}


def score_rows(tests, cells, grade, table_budget=None):
    """{(model, test_id): rows} -> {model: {test_id: cell}} under the scoring protocol.

    grade is callable(test, row) -> (ok, reason) - make_grade(...) of the suite's grade_one, or a
    lookup into verdicts precomputed by grade_rows(). Every suite goes through this function,
    and this function goes through scoring.score_cell: there is no second scoring rule.
    table_budget: the table's token budget per task - a number for the whole suite, or a
    callable(test id) -> number or None; it only sets the cell's "ob" mark (over_budget()).
    """
    out = {}
    for (m, tid), rows in cells.items():
        if tid not in tests:
            continue
        passed = set()

        def g(r, _t=tests[tid], _passed=passed):
            v = grade(_t, r)
            if v[0]:
                _passed.add(id(r))
            return v
        try:
            s = scoring.score_cell(rows, g)
        except scoring.MixedSamplesError as e:
            raise StudyDataError(str(e))
        if s is None:
            # retry rows only: the model never ran the base test, so there is no cell to score
            continue
        # the scored samples that were lost (a row score_cell did not grade is a stand failure: lost)
        lost = [r for r in s["rows"] if id(r) not in passed]
        out.setdefault(m, {})[tid] = _cell(s, lost, table_budget(tid) if callable(table_budget) else table_budget)
    return out


def _median(xs):
    xs = sorted(x for x in xs if x)
    if not xs:
        return 0
    n = len(xs)
    return int(xs[n // 2] if n % 2 else round((xs[n // 2 - 1] + xs[n // 2]) / 2.0))


# A cell speed at or above this many tokens per second is not a measurement but a sentinel (a runner
# that divided by a near-zero duration): such a cell keeps its verdict and enters no speed mean.
SPEED_CAP = 100000


def summarize(cells, ids):
    """Aggregate one model's cells over the test ids `ids` (a suite, or the base / WTF half of coding).

    passes     sum of pass fractions (an integer while every cell has one sample)
    n          number of tests in the set
    attempted  how many of them the model has a base row for
    complete   attempted == n ; only complete suites are ranked or enter the integral - a model
               that ran 20 of 32 tasks has no comparable score yet, neither 20/20 nor 20/32
    unfin      lost cells whose scored attempt did not finish by itself (cell["sk"])
    unfin_kinds  the same count split by scoring.stop_kind: {"cap": n, "length": n, "aborted": n}
               (a multi-sample cell with two kinds is counted under each)
    rescued    lost cells that pass on a larger-budget retry - information only, not in passes
    over       cells whose scored generation used more tokens than the table's budget (cell["ob"]),
               passed or lost; over_passed counts the passed ones among them
    avg        mean tok/s over the scored attempts (a speed at or above SPEED_CAP is a sentinel and
               left out, here and in by_dev) ; etok  median output tokens per task
    devs       GPU placements of those attempts where the runner recorded them (meta.devices),
               e.g. ["1"] or ["0,1", "1"]; "?" stands for attempts with no record. Speed measured
               on different placements is not one number: by_dev gives the mean tok/s of each.
    """
    got = [cells[t] for t in ids if t in cells]
    lost = [c for c in got if c["f"] < 1]
    toks = [c["tok"] for c in got if c["tok"] and c["tok"] < SPEED_CAP]
    kinds = {}
    for c in lost:
        for k in (c.get("sk") or "").split("+"):
            if k:
                kinds[k] = kinds.get(k, 0) + 1
    by_dev = {}
    for c in got:
        if c["tok"] and c["tok"] < SPEED_CAP:
            by_dev.setdefault(c.get("dev") or "?", []).append(c["tok"])
    return {"passes": sum(c["f"] for c in got), "n": len(ids), "attempted": len(got),
            "complete": bool(ids) and len(got) == len(ids),
            "unfin": sum(1 for c in lost if c.get("sk")),
            "unfin_kinds": {k: kinds[k] for k in STOP_KINDS if k in kinds},
            "rescued": sum(1 for c in lost if c["rt"]),
            "over": sum(1 for c in got if c.get("ob")),
            "over_passed": sum(1 for c in got if c.get("ob") and c["f"] >= 1),
            "avg": (sum(toks) / len(toks)) if toks else 0.0,
            "devs": sorted(by_dev),
            "by_dev": {d: sum(v) / len(v) for d, v in sorted(by_dev.items())},
            "etok": _median([c["ev"] for c in got])}


def n_devices(dev):
    """"1" -> 1, "0,1" -> 2; None for "?" (not recorded)."""
    if not dev or dev == "?":
        return None
    return len([x for x in dev.split(",") if x])


def fmt_num(x):
    """30 -> '30', 30.5 -> '30.5', 30.6667 -> '30.67' (multi-sample cells make scores fractional)."""
    s = "%.2f" % x
    return s.rstrip("0").rstrip(".")


def rank_groups(rows, score, label):
    """Sort best-first and give every row its TIE GROUP as (first, last) position.

    Rows with equal scores share one group: five models tied for 54th are all "54-58". The old
    tables printed 1..N straight through ties and ordered a tie by tok/s (or by VRAM), which
    read as a ranking where none exists - and tok/s was measured under different GPU splits, so
    it is not even a like-for-like number. Inside a group the order is alphabetical by label.
    """
    out = sorted(rows, key=lambda r: (-round(score(r), 9), str(label(r)).lower(), str(label(r))))
    i = 0
    while i < len(out):
        j = i
        while j + 1 < len(out) and round(score(out[j + 1]), 9) == round(score(out[i]), 9):
            j += 1
        for x in range(i, j + 1):
            out[x]["pos"] = (i + 1, j + 1)
        i = j + 1
    return out


def fmt_pos(pos):
    return "%d" % pos[0] if pos[0] == pos[1] else "%d-%d" % pos


def wilson(passes, n, z=1.959963984540054):
    """95% Wilson score interval for a pass rate of `passes` out of `n` cells -> (lo, hi)."""
    if n <= 0:
        return (0.0, 1.0)
    p = passes / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return (max(0.0, c - h), min(1.0, c + h))


def integral_interval(parts):
    """The integral score and its 95% interval. -> (I, lo, hi)

    parts = [(K, passes, n), ...]: one entry per suite - its weight (the weights sum to 1), the
    sum of its pass fractions and its number of tasks. A suite with weight 0 contributes nothing.

        I  = sum K_s * F_s                         F_s = passes_s / n_s
        lo = I - sqrt(sum K_s^2 * (F_s - l_s)^2)   [l_s, u_s] = the suite's own Wilson interval
        hi = I + sqrt(sum K_s^2 * (u_s - F_s)^2)

    This is the square-and-add rule for a weighted sum of independent proportions (MOVER; Newcombe
    1998 for a difference of two, here with weights K_s). It is an interval for I ITSELF:
      * it contains I by construction, for every model and every choice of weights;
      * it moves with the weights; with one suite at weight 1 it IS that suite's Wilson interval;
      * it stays inside [0, 1], because lo >= sum K_s * l_s and hi <= sum K_s * u_s.
    The page used to print, next to I, the Wilson interval of the pooled count (p_c + p_t + p_r)
    out of 52. That is an interval for the unweighted pass rate over the 52 cells - another
    quantity: at equal weights one text task moves I 3.2 times as far as one coding task, and I
    lay outside "its" interval for 7 of the 206 ranked models (found by the external audit,
    2026-12-06). It also had the width of 52 trials, where the weighted score at equal weights
    has the precision of about 38.9 (effective_n).

    What it covers: the tasks as a sample - cells are treated as independent draws, each passed
    with the suite's rate. What it does not cover: the variation between two runs of the same
    model on the same tasks (one generation per cell; the sampling study measured that
    separately), and anything systematic - engine, sampler setting, grader.
    """
    I = lo2 = hi2 = 0.0
    for K, passes, n in parts:
        if K <= 0 or n <= 0:
            continue
        f = passes / n
        l, u = wilson(passes, n)
        I += K * f
        lo2 += (K * (f - l)) ** 2
        hi2 += (K * (u - f)) ** 2
    return I, max(0.0, I - lo2 ** 0.5), min(1.0, I + hi2 ** 0.5)


def effective_n(parts):
    """1 / sum(K_s^2 / n_s): the number of equally weighted cells that would give the weighted score
    the same sampling variance (for equal pass rates). parts = [(K, n), ...]. Equal weights over
    32 + 10 + 10 tasks: 9 / (1/32 + 1/10 + 1/10) = 38.9, not 52."""
    d = sum(K * K / n for K, n in parts if K > 0 and n > 0)
    return 1.0 / d if d else 0.0


# ----------------------------------------------------------------------------- the coding build

def _signature_takes_row(src_dirs):
    """Static look at grader.grade_one - used only to warn, the workers adapt by themselves."""
    p = _local_module("grader", src_dirs)
    try:
        with open(p, encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
    except (OSError, SyntaxError, TypeError):
        return None
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "grade_one":
            names = [a.arg for a in node.args.args + node.args.kwonlyargs]
            return "row" in names or node.args.kwarg is not None
    return None


def protocol_date(version=None):
    """The date the given version of the scoring rules took force (default: the current one), from
    scoring.PROTOCOL_HISTORY; "" for a version the history does not list."""
    version = scoring.PROTOCOL_VERSION if version is None else version
    for v, date, _ in scoring.PROTOCOL_HISTORY:
        if v == version:
            return date
    return ""


def protocol_major(version):
    """"v3.0" -> "v3": the component that changes when stored verdicts, scores or places move."""
    return str(version).split(".")[0]


def code_dirs(code_dir=None):
    """Where grader.py and the modules it imports are looked up: --code-dir first, then here."""
    dirs = [os.path.abspath(code_dir)] if code_dir else []
    if BENCH not in dirs:
        dirs.append(BENCH)
    return dirs


def build(bench=BENCH, code_dir=None, jobs=None, cache_path=None, use_cache=True,
          confirm_timeouts=True, resfiles=RESFILES, testfiles=TESTFILES, log=None, slow_fail_s=None):
    """Grade and score the coding corpus. Returns the dict that is written as master_cells.json.

    bench     the data directory: results*.jsonl, and tests*.json unless code_dir is given
    code_dir  optional other version of grader.py + tests*.json (e.g. the pre-audit backup)
    """
    log = log or (lambda s: None)
    src_dirs = code_dirs(code_dir)
    tests_dir = os.path.abspath(code_dir) if code_dir else bench
    tests, order = load_tests(testfiles, tests_dir)
    # read first: an "annulled" record nobody documented stops the run here (DefinitionError), before a row is graded
    annulled = annulled_tests(tests, order)
    cells, models, hashes = load_rows(resfiles, bench, tests, log)
    fp = grader_fingerprint("grader", src_dirs)
    cache = None
    if use_cache:
        cache = VerdictCache(cache_path or os.path.join(bench, CACHE_NAME), fp)
    if _signature_takes_row(src_dirs) is False:
        log("WARN: grader.grade_one has no `row` parameter (pre-audit grader) - "
            "it cannot tell a truncated generation from a finished one.")
    verdicts, stats = grade_rows(tests, cells, hashes, src_dirs, testfiles, jobs, cache,
                                 confirm_timeouts, log, tests_dir, slow_fail_s)
    scored = score_rows(tests, cells, lambda t, r: verdicts[id(r)],
                        table_budget=lambda t: None if is_wtf(t) else TABLE_BUDGET["coding"])
    # An annulled test is graded and its cells are stored like any other, but it is in neither of
    # the two lists that every reader counts over: no score, no count, no denominator holds it.
    base = [t for t in order if not is_wtf(t) and t not in annulled]
    wtf = [t for t in order if is_wtf(t) and t not in annulled]
    return {
        "protocol": scoring.PROTOCOL_VERSION,
        "protocol_date": protocol_date(),
        "cells_schema": CELLS_SCHEMA,
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "grader": fp,
        "grader_takes_row": _signature_takes_row(src_dirs),
        "inputs": input_stamp(resfiles, bench) + input_stamp(testfiles, tests_dir),
        "order": order, "base": base, "wtf": wtf, "annulled": annulled,
        "stats": stats,
        "models": {m: {"cells": scored.get(m, {})} for m in models},
    }


class CellsError(Exception):
    """master_cells.json is missing, from another protocol, or does not describe the current corpus."""


def load_cells(path=None, bench=BENCH, code_dir=None, allow_stale=False, warn=None,
               resfiles=RESFILES, testfiles=TESTFILES):
    """Read master_cells.json for the report builders - and refuse a stale one.

    Grading coding and building the page are two steps. If the corpus, the tests or the grader
    changed in between, the page would publish yesterday's coding scores next to today's text
    and reasoning without a hint; the old CSV hand-off had exactly that trap ("stale report =
    master_table.py crashed"). The file therefore carries a stamp of its inputs and of the grader
    source, and a mismatch is an error unless allow_stale is set.

    A KNOWN LIMIT (external audit of 2026-12-11, 1.7; the published tables are frozen, so it is
    written down here and not changed): the stamp holds neither master_table.py itself nor
    models_meta.json. An edit of the cell code of this file (_cell, the guards of load_rows) is
    not noticed - CELLS_SCHEMA names the layout of a cell, not the code that fills it; and a model
    taken out of run_conditions in models_meta.json after master_cells.json was written is not
    held against its rows again until master_table.py runs (the unranked marks are not affected:
    build_combined.py reads them from models_meta.json at every build). Run master_table.py after
    either change. Adding them to the stamp would mark the frozen master_cells.json stale once
    and ask for a run that the freeze rules out.
    """
    warn = warn or (lambda s: sys.stderr.write(s + "\n"))
    path = path or os.path.join(bench, CELLS_NAME)
    if not os.path.exists(path):
        raise CellsError("%s not found. Run  python -B master_table.py  first - it grades the coding corpus." % path)
    with open(path, encoding="utf-8") as fh:
        blob = json.load(fh)
    if blob.get("protocol") != scoring.PROTOCOL_VERSION:
        # The whole version is compared, both components. Another major version means that stored
        # verdicts, scores or places moved; another minor one that a guard, an interval or the reading
        # of an edge-case row changed. Either way the file was not produced by these rules, and a
        # page built from it would carry this build's version stamp over the other build's cells.
        was = blob.get("protocol")
        kind = ("scores and places are not comparable between the two" if protocol_major(was) != protocol_major(scoring.PROTOCOL_VERSION)
                else "the scores are comparable, but the file was not checked by the rules of this build")
        raise CellsError("%s was written under protocol %r, this build is %r (%s). Re-run master_table.py."
                         % (path, was, scoring.PROTOCOL_VERSION, kind))
    if blob.get("cells_schema") != CELLS_SCHEMA:
        # e.g. a file from before 2026-12-06: its cells do not say WHY a generation is unfinished,
        # and a page built from them would have to call every one of them "cut at the token limit"
        raise CellsError("%s was written by another version of master_table.py (cell layout %r, this build "
                         "reads %r). Re-run  python -B master_table.py  (verdicts are cached, so it is quick)."
                         % (path, blob.get("cells_schema"), CELLS_SCHEMA))
    tests_dir = os.path.abspath(code_dir) if code_dir else bench
    now = input_stamp(resfiles, bench) + input_stamp(testfiles, tests_dir)
    was = {x[0]: list(x[1:]) for x in blob.get("inputs", [])}
    stale = ["%s changed since master_table.py ran" % n for n, size, mt in now if was.get(n) != [size, mt]]
    stale += ["%s is gone" % n for n in was if n not in {x[0] for x in now}]
    grader_changed = blob.get("grader") != grader_fingerprint("grader", code_dirs(code_dir))
    if grader_changed:
        stale.append("grader.py (or a module it imports) changed since master_table.py ran")
    if stale:
        # the hint must not promise a quick run when the cause empties the cache
        hint = ("a changed grader means every row is graded again: allow about half an hour, unless the cache "
                "still holds this version of the grader" if grader_changed
                else "verdicts are cached, so it is quick")
        msg = ("%s is STALE:\n  - %s\nRe-run  python -B master_table.py  (%s)."
               % (path, "\n  - ".join(stale), hint))
        if not allow_stale:
            raise CellsError(msg + "\nOr pass --allow-stale to build from it anyway.")
        warn("WARN: " + msg)
    crashed = (blob.get("stats") or {}).get("crashed", [])
    if crashed:
        # A crash is not a verdict. master_table.py scores such a cell as a fail so that its own
        # table can be printed, but a page built from it would publish "the grader broke" as "the
        # model failed" (a fixture that does not load crashes on EVERY model of that test).
        msg = ("%s records %d row(s) on which the coding grader CRASHED:\n  - %s\n"
               "Fix the grader (or the test fixture) and re-run  python -B master_table.py ."
               % (path, len(crashed), "\n  - ".join("%s / %s: %s" % tuple(c) for c in crashed[:20])
                  + ("\n  - ... and %d more" % (len(crashed) - 20) if len(crashed) > 20 else "")))
        if not allow_stale:
            raise CellsError(msg + "\nOr pass --allow-stale to publish those cells as fails.")
        warn("WARN: " + msg)
    return blob


def code(tid):
    if tid.startswith("t_longctx_"):
        return "LE" if "early" in tid else "LL"
    if tid.startswith("wtf_"):
        return "W" + tid.split("_")[1][0].upper()  # wtf_a_mincut -> WA
    mm = re.match(r"t(\d+)", tid)
    return mm.group(1) if mm else tid[:2]


def _mark(c):
    """One-character cell for the console table."""
    if c is None:
        return "-"
    if c["f"] >= 1:
        return "+" if c.get("ob") else "P"      # + = passed with more tokens than the table's budget allows
    if c["f"] > 0:
        return "%d" % int(c["f"] * 10)          # multi-sample cell: tenths of the pass fraction
    if c["rt"]:
        return "^"                              # lost, but a larger-budget retry passes
    sk = (c.get("sk") or "").split("+")[0]      # why the lost attempt did not finish (scoring.stop_kind)
    return {"cap": "~", "length": "|", "aborted": "!"}.get(sk, ".")


def csv_cell(c):
    if c is None:
        return ""
    return "1" if c["f"] >= 1 else ("0" if c["f"] <= 0 else fmt_num(c["f"]))


def render(result):
    """-> (console lines, csv text). CSV keeps the legacy column layout other scripts index into."""
    order, base, wtf = result["order"], result["base"], result["wtf"]
    hdr = ("model".ljust(28) + "  " + " ".join(code(t).rjust(2) for t in order)
           + "   score    WTF  avgT/s")
    lines = [hdr, "-" * len(hdr)]
    rows_csv = ["model," + ",".join(order) + ",score,avg_tok_s"]
    for m in sorted(result["models"]):
        cells = result["models"][m]["cells"]
        b, w = summarize(cells, base), summarize(cells, wtf)
        cellstr = "".join(_mark(cells.get(t)).rjust(3) for t in order)
        score = "%s/%d" % (fmt_num(b["passes"]), b["attempted"])
        wtfs = ("%s/%d" % (fmt_num(w["passes"]), w["attempted"])) if w["attempted"] else "-"
        lines.append(m.ljust(28) + " " + cellstr + "  %7s %6s %6.1f" % (score, wtfs, b["avg"]))
        rows_csv.append("%s,%s,%s,%.1f" % (m, ",".join(csv_cell(cells.get(t)) for t in order),
                                          score, b["avg"]))
    lines.append("")
    lines.append("protocol %s: a cell is its BASE attempt; retries are shown, never counted." % result["protocol"])
    lines.append("legend: P=pass  +=pass, with more tokens than the table's budget of %d allows a task  "
                 ".=fail (the generation finished)  ~=fail, generation ran to its token budget  "
                 "|=fail, engine stopped it for length  !=fail, engine aborted it (no token statistics)  "
                 "^=fail, passes on a larger-budget retry (not counted)  -=not run" % TABLE_BUDGET["coding"])
    lines.append("score = the %d base tasks (t01-t30 + LE/LL long-context) | WTF = the %d AtCoder finals "
                 "tasks that count, passed/attempted, never part of score | avgT/s over the base tasks, information only"
                 % (len(base), len(wtf)))
    for tid, a in (result.get("annulled") or {}).items():
        lines.append("annulled: %s (%s)%s - graded and shown above, counted in no score and no total%s"
                     % (code(tid), tid, (" on %s" % a["date"]) if a.get("date") else "",
                        (": %s" % a["reason"]) if a.get("reason") else ""))
    return lines, "\n".join(rows_csv) + "\n"


def _write_atomic(path, text):
    tmp = path + ".tmp%d" % os.getpid()
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, path)


def _safe_streams():
    """Printing must never be what stops a run. The table can hold text that the console's code
    page cannot encode - the reason of an annulled task is written in Russian - and with stdout
    redirected to a file on a cp1252 console print() raised UnicodeEncodeError BEFORE the cells
    file was written. Characters the stream cannot encode are replaced; the files are UTF-8."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass


def main(argv=None):
    _safe_streams()
    ap = argparse.ArgumentParser(description="Grade the coding corpus under scoring protocol %s." % scoring.PROTOCOL_VERSION)
    ap.add_argument("--out-dir", default=BENCH,
                    help="where master_matrix.csv and master_cells.json go (default: the benchmark directory)")
    ap.add_argument("--jobs", type=int, default=None,
                    help="grading processes (default: half the logical CPUs, at most 8)")
    ap.add_argument("--cache", default=None, help="verdict cache file (default: %s in the data directory)" % CACHE_NAME)
    ap.add_argument("--no-cache", action="store_true", help="grade everything, read and write no cache")
    ap.add_argument("--no-confirm-timeouts", action="store_true",
                    help="trust slow / timed-out FAILs measured while the pool was busy (faster, can produce false "
                         "FAILs; such verdicts are used for this run only and are not cached)")
    ap.add_argument("--data-dir", default=BENCH,
                    help="read results*.jsonl (and tests*.json, unless --code-dir is given) from here")
    ap.add_argument("--code-dir", default=None,
                    help="take grader.py and tests*.json from this directory instead (to measure another version)")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)

    def log(s):
        print(s, file=sys.stderr, flush=True)

    try:
        result = build(bench=os.path.abspath(a.data_dir), code_dir=a.code_dir, jobs=a.jobs, cache_path=a.cache,
                       use_cache=not a.no_cache, confirm_timeouts=not a.no_confirm_timeouts, log=log)
    except StudyDataError as e:
        print("BUILD FAILED: %s" % e, file=sys.stderr)
        return 1
    lines, csv_text = render(result)
    print("\n".join(lines))
    _write_atomic(os.path.join(a.out_dir, MATRIX_NAME), csv_text)
    _write_atomic(os.path.join(a.out_dir, CELLS_NAME), json.dumps(result, ensure_ascii=False))
    st = result["stats"]
    print("\nrows needed %d: %d from cache, %d graded in %.0f s with %d process(es); "
          "slow or timed-out FAILs re-checked with the pool idle: %d (overturned: %d)"
          % (st["rows"], st["cached"], st["graded"], st["seconds"], st["jobs"],
             st["rechecked"], st["overturned"]))
    if st.get("unconfirmed"):
        print("%d slow or timed-out FAIL(s) were NOT re-measured (--no-confirm-timeouts): used for this run, "
              "not cached - the next run measures them again" % st["unconfirmed"])
    print("wrote %s and %s in %s" % (MATRIX_NAME, CELLS_NAME, a.out_dir))
    if st["crashed"]:
        print("!!! the grader CRASHED on %d row(s); they are scored as FAIL in this run and were not cached:" % len(st["crashed"]))
        for m, tid, why in st["crashed"]:
            print("    %s  %s  %s" % (m, tid, why))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
