"""Shared scoring contract for all three suites (first written 2026-12-05 as "protocol v2";
the version of the rules is PROTOCOL_VERSION below, with its history).

Why this module exists. Until v1 a cell's verdict was BEST-OF over every row stored for it:
`any(pass)`. Rows accumulated unevenly - some models got a second attempt with a larger token
budget (tiers `new_big`, `reason3_big`), others did not - so the published score was pass@1 for
half the table and pass@2/3 for the other half. Measured on the corpus: of 117 FAIL->PASS flips
from those retries, 70 happened INSIDE the original budget, i.e. they were second stochastic
draws, not budget rescues. The external audit of 2026-12-05 (Error #4) is right about this.

The v2 rule, applied identically to every model:

  * A cell is scored on its BASE attempt(s) only: rows whose tier is not a retry tier.
  * Retry rows are kept in the corpus and reported as secondary information
    ("passes with a larger budget"), never folded into the score.
  * If the base tier holds several rows WITHOUT a `sample` index (historical accidents such as
    a model benchmarked twice), only the first usable one counts - the rest are duplicates.
  * If base rows carry a `sample` index (protocol-v2 multi-sample runs), every sample counts and
    the cell score is the pass FRACTION over samples: an unbiased pass@1 estimate, not a best-of.

Everything that aggregates rows into a score - master_table.py, build_combined.py, the CLIs of
grader_text.py / grader_reason.py - must go through `score_cell` so the rule cannot drift.

Graders keep the signature  grade_one(test, response, row=None) -> (ok, reason) ; `row` is the
full JSONL record and lets a grader see whether the generation finished by itself.

"Unfinished" (is_truncated) covers three cases, all treated alike by the graders:
  * the token budget ran out (eval_count reached the budget);
  * the engine reported done_reason "length" (budget or context window exhausted);
  * the engine aborted the generation: text is present but the row has no token statistics and
    no done_reason. 29 corpus rows have this shape; every one ends mid-sentence in a run of one
    repeated character. Before 2026-12-05 they were graded as finished answers and two of them
    passed on a draft that sat inside the reasoning.
`stop_kind(row)` tells the three apart for display.

What a token budget is (v4.1, 2026-12-08). A budget is a positive whole number below 10**12
(`as_budget`). A row that records something else as its budget - meta.num_predict, n_predict or
max_tokens of -1 (an engine's "no limit"), 0, "64k", 20000.5 or 10**400 - records no budget this
module can name: `budget(row)` is None for it, the value is never compared with the token count
as a cap, and neither another field nor the default of the row's tier stands in for it. Such a
row was generated under other limits than the tables', so the aggregation refuses it by name
(`budget_problem`, used by master_table.load_rows) instead of letting it reach a verdict. Until
v4.1 a recorded -1 was returned as the budget, and every such row read as cut at the cap
(0 >= -1); 0 and a text were passed over and the tier's default stood in. No stored row records
such a value.
"""
import json
import re

# Version of the SCORING RULES (this contract plus what the graders and the aggregation do with a
# stored answer). Two components since 2026-12-06 (third external review, finding 3):
#   major - raised when a change moves a stored verdict, score or place;
#   minor - raised when the contract, a guard, an interval or the reading of an edge-case row
#           changes WITHOUT moving any stored verdict.
# It is not the version of the task sets ("Benchmark v2.0" names new TASKS) and not the stamp a
# runner writes into a row (meta.protocol_version names the runner set that generated the row).
PROTOCOL_HISTORY = (
    ("v2.0", "2026-12-05", "first external audit: base attempt only, retries reported not scored, "
                           "one rule for unfinished generations, WTF outside the score, ties as groups"),
    ("v2.1", "2026-12-06", "second list of the auditor: interval of the weighted score itself, sampler and "
                           "sample-index guards, a zero token count with text is an engine abort, one answer "
                           "for SQL / stdio / long-context, family switch recounts every table - no stored "
                           "verdict moved"),
    ("v3.0", "2026-12-06", "third report of the auditor: an unfinished coding answer no longer passes on a "
                           "repeated block outside a closed reasoning section, a hedged final line in "
                           "reasoning fails and a self-corrected one is read as its corrected value, WTF task E "
                           "annulled, the row measured under other conditions is unranked - stored verdicts moved"),
    ("v4.0", "2026-12-08", "fourth review: in reasoning a final line that gives its value only approximately "
                           "fails and a test that asks for a reduced fraction takes the fraction in lowest terms "
                           "only, the first word of a text t04 bullet is judged by a hand classification of the "
                           "words the stored answers open a bullet with - one stored verdict moved"),
    ("v4.1", "2026-12-08", "fourth review, the reading of a recorded token budget: a value that is not a "
                           "positive whole number below 10**12 (-1, 0, a text) is not a budget - it is never "
                           "compared with the token count as a cap, no default stands in for it, and the "
                           "aggregation refuses the row - no stored verdict moved"),
    ("v4.2", "2026-12-11", "external audit of the published repository: the graders read what the stated rules "
                           "describe where they did not (a denied or hedged label, the sign in front of a fraction, "
                           "an answer in front of a reasoning block that is never closed, a file header above its "
                           "fence), the normaliser pairs each reasoning terminator with its block, a row in a form "
                           "no runner writes is refused - no stored verdict moved"),
)
PROTOCOL_VERSION = PROTOCOL_HISTORY[-1][0]

# Token budgets used when a row carries no meta (pre-2026-07-12 rows and some retry runners).
_DEFAULT_BUDGET = {
    "new": 20000, "new_big": 60000,
    "reason3": 20000, "reason3_big": 45056,
    "text": 16000,
}


def tier(row):
    return str((row or {}).get("tier") or "")


def is_retry(row):
    """A second attempt with a larger token budget. Never part of the score.

    meta.retrunc is read as the runners write it, a JSON boolean. Any other value (the text
    "false", 0, 1) - and a `meta` that is not an object, on which this raises AttributeError - is
    a record no runner writes: record_problem names it, and the callers refuse such a row before
    it gets here (master_table.load_rows, the graders' command lines, per_cell.py, score_tags.py;
    external audit of 2026-12-11, 6.3)."""
    t = tier(row)
    if t.endswith("_big"):
        return True
    meta = (row or {}).get("meta") or {}
    return bool(meta.get("retrunc"))


def is_usable(row):
    """The row holds a model answer (as opposed to a transport failure of the stand)."""
    if not row:
        return False
    if row.get("ok_http") is False:
        return False
    resp = row.get("response")
    if not isinstance(resp, str) or not resp.strip():
        return False
    if resp.startswith("ERROR:"):
        return False
    # A zero token count used to mean "unusable" outright. That is right for the rows it was
    # written for (a stall: no text, or an ERROR text - both rejected above), but a row that HAS
    # text and reports 0 tokens is an engine abort whose runner wrote 0 instead of null. It is an
    # answer attempt - unfinished (see is_aborted) - not a stand failure to be skipped in favour
    # of a later row. No corpus row has this shape; the rule exists so that none can slip through.
    return True


# Where a row records the token budget its generation was given, in the order they are read.
BUDGET_KEYS = ("num_predict", "n_predict", "max_tokens")
# No token budget is this large. JSON can carry an integer of 400 digits, and 1e400 is read as
# infinity: a number of 10**12 or more is not a budget. (The bound of the Benchmark v2.0 checkers.)
BUDGET_LIMIT = 10 ** 12
# A budget written as text: 1 to 12 ASCII digits, with a sign and ASCII blanks around them allowed.
# re.ASCII on purpose: without it \s also takes the control characters 0x1c-0x1f and the blanks of
# other scripts, and int() does not read all of them ("\x1f48\x1f" raises ValueError).
_WHOLE_TEXT = re.compile(r"\s*[-+]?[0-9]{1,12}\s*\Z", re.ASCII)


def as_budget(v):
    """`v` read as a token budget: a POSITIVE whole number below BUDGET_LIMIT, as an int - or None.

    A budget is an int, a float without a fraction (20000.0) or digits written as text ("20000").
    Everything else is not one: -1 (an engine's "no limit"), 0, "-1", -1.0, 20000.5, "64k",
    "48,000", "abc", an empty text, true, a list, NaN, infinity, 10**12, 10**400."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, float):
        if v != v or abs(v) >= BUDGET_LIMIT or v != int(v):
            return None
    elif isinstance(v, int):
        if abs(v) >= BUDGET_LIMIT:
            return None
    elif not (isinstance(v, str) and _WHOLE_TEXT.match(v)):
        return None
    n = int(v)
    return n if n > 0 else None


def budget_problem(row):
    """None, or what is wrong with the token budget the row RECORDS - a text for a message.

    A row records a budget where meta.num_predict, meta.n_predict or meta.max_tokens (BUDGET_KEYS)
    is there and is not null. Each of them that is there has to read as a budget (as_budget); the
    first that does not is named: "its recorded token budget (meta.num_predict = -1) is not a
    positive whole number below 10**12". A row that records no budget has no problem: budget()
    gives it the budget of its runner. Measured on 2026-12-08: 10,444 of the 13,332 stored rows
    record a budget, each as a JSON integer above zero, so no stored row has a problem.

    master_table.load_rows refuses a row with a problem, so it reaches no verdict in the published
    tables; budget() gives None for it wherever else it is read."""
    meta = row.get("meta") if isinstance(row, dict) else None
    if not isinstance(meta, dict):
        return None
    for key in BUDGET_KEYS:
        v = meta.get(key)
        if v is not None and as_budget(v) is None:
            return ("its recorded token budget (meta.%s = %s) is not a positive whole number below 10**12"
                    % (key, _show(v)))
    return None


def record_problem(row):
    """None, or what is wrong with a field of the row that the scoring reads - a text for a message.

    The fields the runners write in one form only, read in no other (external audit of 2026-12-11,
    6.3): `meta` is an object or null; meta.retrunc, where it is there and not null, is a JSON
    boolean (the text "false" read as a set flag, and the row's answer left the score as a retry);
    `eval_count`, where it is there and not null, is not a boolean (true read as one token); and
    the recorded token budget is one (budget_problem). No runner writes another form and no stored
    row has one (measured 2026-12-11 over the stored rows of the three suites). A row with a
    problem is not scored: the graders' command lines report its cell as not scored; the
    aggregation of the published tables refuses budget_problem's rows by name (master_table.load_rows)."""
    if not isinstance(row, dict):
        return "the row is not an object"
    meta = row.get("meta")
    if meta is not None and not isinstance(meta, dict):
        return "its `meta` field is %s, not an object" % _show(meta)
    retrunc = (meta or {}).get("retrunc")
    if retrunc is not None and not isinstance(retrunc, bool):
        return "its meta.retrunc = %s is not a JSON boolean (true / false)" % _show(retrunc)
    if isinstance(row.get("eval_count"), bool):
        return "its eval_count = %s is a boolean, not a number of tokens" % _show(row["eval_count"])
    return budget_problem(row)


def _show(v):
    """A stored value for a message: as JSON, cut to 60 characters (10**400 has 401 digits)."""
    try:
        s = json.dumps(v, ensure_ascii=True)
    except (TypeError, ValueError):
        s = repr(v)
    return s if len(s) <= 60 else s[:40] + "... (%d characters)" % len(s)


def budget(row):
    """Token budget the row was generated under - a positive whole number below BUDGET_LIMIT - or
    None if it cannot be determined.

    What the row records comes first: meta.num_predict, else n_predict, else max_tokens. A
    recorded value that is not a budget (as_budget, budget_problem) is never returned, and nothing
    stands in for it: the answer is None, also when another of the three fields holds a budget,
    and also when the row's tier has a default. A row that records nothing gets the budget of the
    runner that wrote it: num_ctx - 4096 for a retry row that records num_ctx, else the default
    of its tier; None where neither is known (WTF rows, rows of an unknown tier)."""
    meta = (row or {}).get("meta") or {}
    named = None
    for key in BUDGET_KEYS:
        v = meta.get(key)
        if v is None:
            continue
        b = as_budget(v)
        if b is None:
            return None                 # a damaged record: no budget, and no stand-in
        if named is None:
            named = b
    if named is not None:
        return named
    # runbench_retrunc.ps1 rows have no meta but record num_ctx; its budget is num_ctx - 4096
    if is_retry(row) and row.get("num_ctx"):
        ctx = as_budget(row["num_ctx"])
        if ctx is not None and ctx > 4096:
            return ctx - 4096
    t = tier(row)
    if str((row or {}).get("test_id") or "").startswith("wtf_"):
        return None
    return _DEFAULT_BUDGET.get(t)


def _done_reason(row):
    meta = (row or {}).get("meta") or {}
    v = (row or {}).get("done_reason")
    if v is None:
        v = meta.get("done_reason")
    return None if v is None else str(v).strip().lower()


def is_aborted(row):
    """Text was returned but the engine never finished the generation: no token statistics, and
    no stop reason that says it finished. Happens when the runner dies or aborts mid-generation
    (repetition guard, out-of-memory). The text is whatever had been produced so far, not an
    answer the model chose to end.

    With no token count (or a count of 0) only done_reason "stop" says that the generation
    ended by itself ("length" is its own stop kind, see stop_kind). Until the external audit of
    2026-12-11 (6.3) only an absent or empty stop reason made such a row aborted, so a row with
    done_reason "error" and 0 tokens read as finished - narrower than the rule of protocol v2.1
    ("a zero token count with text is an engine abort"). The stored rows carry no other stop
    reason than null, "stop" and "length"."""
    if not is_usable(row):
        return False
    ec = row.get("eval_count")
    if ec is not None:
        try:
            if int(ec) > 0:
                return False
        except (TypeError, ValueError, OverflowError):      # OverflowError: a count of infinity (1e400 in the file)
            return False
    return _done_reason(row) != "stop"


def stop_kind(row):
    """Why an unfinished generation stopped: "cap", "length", "aborted" - or None if it finished.

    "cap" needs a budget: budget(row) is a positive whole number or None, and with None the token
    count is compared with nothing. A row whose recorded budget is not a budget (-1, 0, a text)
    is therefore never "cap"; it can still be "length" or "aborted".

    A transport failure (ok_http false, or a text the runner wrote as "ERROR: ...") is no
    generation at all and has no stop kind: None. Until the external audit of 2026-12-11 (6.3) such
    a row with a token count at the cap, or with done_reason "length", was marked as cut at the cap
    or stopped by the engine; its verdict never depended on it (score_cell does not grade it)."""
    if not row:
        return None
    resp = row.get("response")
    if row.get("ok_http") is False or (isinstance(resp, str) and resp.startswith("ERROR:")):
        return None
    cap = budget(row)
    if cap is not None:
        try:
            if int(row.get("eval_count") or 0) >= cap:
                return "cap"
        except (TypeError, ValueError, OverflowError):
            pass
    if _done_reason(row) == "length":
        return "length"
    if is_aborted(row):
        return "aborted"
    return None


def is_truncated(row):
    """True when the generation did not finish by itself (see the module docstring).

    The budget comparison is exact on purpose. The old dashboard rule (eval_count >= 98% of the
    budget) and the retrunc selector (>= 19900) both misfiled natural stops just under the cap as
    cut-offs: Qwen4 t27 stopped by itself at 19994 of 20000 with a complete answer.
    """
    return stop_kind(row) is not None


class MixedSamplesError(ValueError):
    """A cell holds base rows WITH a sample index next to base rows WITHOUT one."""


def base_rows(rows):
    return [r for r in rows if not is_retry(r)]


def has_mixed_samples(rows):
    """True when the base rows of one cell mix the two layouts: legacy rows (no `sample`) and
    multi-sample rows (`sample` = 1, 2, ...). The two cannot be combined into one score: taking
    the sampled rows silently discards the legacy answer (a later one-sample top-up would replace
    a stored result, against "the first answer counts"), and taking the legacy row discards the
    samples. So it is an error for whoever aggregates - found by the external audit, 2026-12-06."""
    base = base_rows(rows)
    with_idx = sum(1 for r in base if r.get("sample") is not None)
    return 0 < with_idx < len(base)


def retry_rows(rows):
    return [r for r in rows if is_retry(r)]


def scored_rows(rows):
    """The rows that determine the cell's score, in the order they were written.

    Multi-sample cells (rows with a `sample` index): one row per index - its first usable row.
    A cell that mixes indexed and un-indexed base rows raises MixedSamplesError.
    Single-sample cells: the first usable base row; if none is usable, the first base row
    (an attempted-but-empty cell is a failed cell, not a missing one).
    """
    base = base_rows(rows)
    if not base:
        return []
    if has_mixed_samples(rows):
        r0 = base[0]
        raise MixedSamplesError(
            "cell %r / %r holds base rows with a sample index next to rows without one; "
            "a table is either one generation per cell or sampled throughout - move the sampled "
            "run to its own results file" % (r0.get("model"), r0.get("test_id")))
    sampled = [r for r in base if r.get("sample") is not None]
    if sampled:
        # one row per sample index: the first usable one; if a sample has only stand failures,
        # its first row (an attempted sample with no answer is a failed sample, not a missing one).
        # A timeout row followed by a successful resume of the same sample must not score as a fail.
        order, first, good = [], {}, {}
        for r in sampled:
            k = r.get("sample")
            # a sample index is a whole number: 1 next to "1" or 1.0 would count one sample twice
            if isinstance(k, bool) or not isinstance(k, int):
                raise MixedSamplesError(
                    "cell %r / %r: sample index %r is not a whole number" % (r.get("model"), r.get("test_id"), k))
            if k not in first:
                first[k] = r
                order.append(k)
            if k not in good and is_usable(r):
                good[k] = r
        return [good.get(k, first[k]) for k in order]
    usable = [r for r in base if is_usable(r)]
    return [usable[0]] if usable else [base[0]]


def score_cell(rows, grade):
    """Score one (model, test) cell under the current rules (PROTOCOL_VERSION).

    rows  - every row stored for the cell, in file order.
    grade - callable(row) -> (ok, reason); wrap the suite's grade_one, passing row=row.

    Returns None if the cell has no base row at all (the model never ran this test), else a dict:
      frac      pass fraction over the scored samples, 0.0 .. 1.0
      passed    frac >= 0.5  (with a single sample this is simply the verdict)
      k         number of scored samples
      row       the row whose verdict is shown (first passing scored row, else first)
      reason    grader reason of that row
      rows      every scored row, in sample order. Speed and token counts of a multi-sample cell
                must be taken over ALL of them (use the median): `row` is a passing sample by
                construction, so numbers read from it alone are biased towards the generations
                that succeeded.
      truncated any scored sample did not finish by itself (token cap, context, engine abort)
      retry     None if the cell has no retry rows; else True/False - did any retry pass
      attempts  total rows stored for the cell
    """
    picked = scored_rows(rows)
    if not picked:
        return None
    graded = []
    for r in picked:
        if is_usable(r):
            ok, why = grade(r)
        else:
            ok, why = False, "no answer (transport failure or empty response)"
        graded.append((bool(ok), why, r))
    npass = sum(1 for ok, _, _ in graded if ok)
    frac = npass / len(graded)
    show = next((g for g in graded if g[0]), graded[0])
    retries = retry_rows(rows)
    retry = None
    if retries:
        retry = False
        for r in retries:
            if is_usable(r) and grade(r)[0]:
                retry = True
                break
    return {
        "frac": frac,
        "passed": frac >= 0.5,
        "k": len(graded),
        "row": show[2],
        "reason": show[1],
        "rows": [r for _, _, r in graded],
        "truncated": any(is_truncated(r) for _, _, r in graded),
        "retry": retry,
        "attempts": len(rows),
    }


def _selftest():
    def g(row):
        return (row.get("_ok", False), "x")
    base_fail = {"tier": "new", "ok_http": True, "response": "a", "eval_count": 20000, "_ok": False}
    big_pass = {"tier": "new_big", "ok_http": True, "response": "b", "eval_count": 1500, "_ok": True}
    s = score_cell([base_fail, big_pass], g)
    assert s["passed"] is False and s["retry"] is True and s["truncated"] is True, s
    dup1 = {"tier": "new", "ok_http": True, "response": "a", "eval_count": 100, "_ok": False}
    dup2 = {"tier": "new", "ok_http": True, "response": "b", "eval_count": 100, "_ok": True}
    assert score_cell([dup1, dup2], g)["passed"] is False            # a second draw does not count
    s1 = dict(dup1, sample=1); s2 = dict(dup2, sample=2); s3 = dict(dup2, sample=3)
    s = score_cell([s1, s2, s3], g)
    assert abs(s["frac"] - 2 / 3) < 1e-9 and s["k"] == 3 and s["passed"], s
    err = {"tier": "new", "ok_http": False, "response": "ERROR: timeout", "eval_count": 0}
    ok = {"tier": "new", "ok_http": True, "response": "c", "eval_count": 50, "_ok": True}
    assert score_cell([err, ok], g)["passed"] is True                 # stand failure, then a real answer
    assert score_cell([err], g)["passed"] is False
    assert score_cell([big_pass], g) is None                          # retry only: never ran the base test
    near = {"tier": "new", "eval_count": 19994, "meta": {"num_predict": 20000}}
    assert is_truncated(near) is False and is_truncated(dict(near, eval_count=20000)) is True
    assert budget({"tier": "reason3_big", "num_ctx": 49152}) == 45056
    # a stand failure followed by a successful resume of the SAME sample index scores the resume
    e2 = dict(err, sample=2)
    s = score_cell([dict(ok, sample=1), e2, dict(ok, sample=3), dict(ok, sample=2)], g)
    assert s["frac"] == 1.0 and s["k"] == 3, s
    s = score_cell([dict(ok, sample=1), e2, dict(ok, sample=3)], g)       # never resumed: a failed sample
    assert abs(s["frac"] - 2 / 3) < 1e-9 and s["k"] == 3, s
    # engine abort: text, no statistics, no stop reason -> unfinished
    ab = {"tier": "new", "ok_http": True, "response": "def f(): return '1111111111"}
    assert is_aborted(ab) and is_truncated(ab) and stop_kind(ab) == "aborted"
    assert not is_aborted(dict(ab, eval_count=812)) and stop_kind(dict(ab, eval_count=812)) is None
    assert not is_aborted(dict(ab, meta={"done_reason": "stop"}))
    assert stop_kind({"tier": "new", "response": "x", "eval_count": 9000, "done_reason": "length"}) == "length"
    assert stop_kind(dict(near, eval_count=20000)) == "cap" and stop_kind(near) is None
    assert not is_aborted(err) and not is_truncated(err)                  # a transport error is not an answer at all
    # text with a ZERO token count: an abort written as 0 instead of null - an unfinished answer,
    # and it must not be skipped in favour of a later row
    ab0 = dict(ab, eval_count=0)
    assert is_usable(ab0) and is_aborted(ab0) and stop_kind(ab0) == "aborted"
    assert not is_usable({"tier": "new", "ok_http": True, "response": "", "eval_count": 0})
    later = {"tier": "new", "ok_http": True, "response": "c", "eval_count": 50, "_ok": True}
    assert scored_rows([ab0, later]) == [ab0]
    # legacy row + sampled row in one cell: an error, never a silent choice
    assert has_mixed_samples([dup1, s2]) and not has_mixed_samples([s1, s2]) and not has_mixed_samples([dup1, dup2])
    assert not has_mixed_samples([dup1, big_pass])                        # a retry row is not a base row
    try:
        score_cell([dup1, s2], g)
        raise AssertionError("mixed cell was scored")
    except MixedSamplesError:
        pass
    s = score_cell([s1, s2, s3], g)
    assert s["rows"] == [s1, s2, s3], s                                   # all samples, not only the shown one
    for bad in ("1", 1.0, True):                                          # a sample index is a whole number
        try:
            score_cell([s1, dict(dup2, sample=bad)], g)
            raise AssertionError("sample index %r was accepted" % (bad,))
        except MixedSamplesError:
            pass
    # ---- a token budget is a positive whole number below 10**12 (v4.1). Anything else a row records
    # under meta.num_predict / n_predict / max_tokens is not a budget: budget() never returns it, the
    # token count is never compared with it, and nothing stands in for it.
    def text_row(count, **meta):
        return {"tier": "text", "ok_http": True, "response": "x", "eval_count": count, "meta": meta}
    inf = float("inf")
    not_budgets = (-1, 0, "-1", -1.0, 10 ** 12, 10 ** 400, "abc",        # the cases of the decision
                   -(10 ** 400), 0.0, "0", "", " ", "64k", "48,000", "20000.0", 20000.5, True, False, [20000],
                   {"n": 20000}, float("nan"), inf, -inf, 1e300, "1" * 13,
                   "\x1f48\x1f", "\x1c20000", "\xa020000", "20000 ", "２０")    # blanks and digits int() and re read differently
    for bad in not_budgets:
        assert as_budget(bad) is None, bad
        for key in BUDGET_KEYS:
            r = text_row(50, **{key: bad})
            assert budget(r) is None, (key, bad, budget(r))                # not the value, and not the tier's 16,000
            why = budget_problem(r)
            assert why and ("meta.%s = " % key) in why and "not a positive whole number below 10**12" in why, (key, bad, why)
            for count in (0, 50, 16000, 10 ** 9, None, "abc"):               # never "cap", whatever the count is
                r = text_row(count, **{key: bad})
                assert stop_kind(r) != "cap" and (count != 50 or (stop_kind(r) is None and not is_truncated(r))), (key, bad, count)
            assert stop_kind(dict(text_row(50, **{key: bad}), done_reason="length")) == "length", (key, bad)
            assert stop_kind(text_row(None, **{key: bad})) == "aborted", (key, bad)
        # one damaged field is enough, wherever a readable one stands next to it
        assert budget(text_row(50, num_predict=bad, max_tokens=16000)) is None, bad
        assert budget(text_row(50, num_predict=16000, max_tokens=bad)) is None and budget_problem(text_row(50, num_predict=16000, max_tokens=bad)), bad
        # a retry row: neither num_ctx nor the tier stands in for a damaged record ...
        assert budget({"tier": "reason3_big", "num_ctx": 49152, "meta": {"num_predict": bad}}) is None, bad
        # ... and a num_ctx no budget can be derived from is passed over: the tier's default applies
        assert budget({"tier": "reason3_big", "num_ctx": bad}) == 45056, bad
    assert len(_show(10 ** 400)) < 80 and budget_problem(text_row(50, num_predict=10 ** 400)).count("0") < 80
    assert budget({"tier": "reason3_big", "num_ctx": 4096}) == 45056 and budget({"tier": "x_big", "num_ctx": 4096}) is None
    assert budget({"tier": "x_big", "num_ctx": 4097}) == 1 and budget({"tier": "x_big", "num_ctx": 28672}) == 24576
    # what IS a budget: an int, a float without a fraction, digits as text - read as before
    for good, want in ((20000, 20000), (20000.0, 20000), ("20000", 20000), (" 20000 ", 20000), ("+20000", 20000),
                       (1, 1), (10 ** 12 - 1, 10 ** 12 - 1)):
        assert as_budget(good) == want and type(as_budget(good)) is int, good
        r = text_row(want, num_predict=good)
        assert budget(r) == want and budget_problem(r) is None and stop_kind(r) == "cap", good
        assert stop_kind(text_row(want - 1, num_predict=good)) is None or want == 1, good
    assert budget(text_row(50, num_predict=None, n_predict=None, max_tokens=32000)) == 32000       # null records nothing
    assert budget(text_row(50, num_predict=20000, n_predict=30000, max_tokens=32000)) == 20000     # the first of the three
    assert budget(text_row(50)) == 16000 and budget_problem(text_row(50)) is None                  # no record: the tier's default
    assert budget_problem({"tier": "text"}) is None and budget_problem({"tier": "text", "meta": None}) is None
    assert budget({"tier": "new", "meta": {"num_predict": -1}}) is None and stop_kind(
        {"tier": "new", "ok_http": True, "response": "x", "eval_count": 0, "meta": {"num_predict": -1}, "done_reason": "stop"}) is None   # was "cap": 0 >= -1
    # a count of infinity is a count that cannot be converted: skipped, like a text, not a traceback
    assert stop_kind(text_row(inf, num_predict=16000)) is None and not is_aborted(text_row(inf, num_predict=16000))
    # ---- external audit of 2026-12-11, 6.3 --------------------------------------------------------
    # (a) meta.retrunc is a JSON boolean: the text "false" or a number is a record nobody writes, named
    for bad in ("false", "0", "true", 0, 1, 0.0, [], {}):
        why = record_problem(text_row(50, num_predict=16000, retrunc=bad))
        assert why and "meta.retrunc" in why and "not a JSON boolean" in why, (bad, why)
    for good in (True, False, None):
        assert record_problem(text_row(50, num_predict=16000, retrunc=good)) is None, good
    assert record_problem(text_row(50)) is None and record_problem({"tier": "text", "meta": None}) is None
    # (b) a meta that is not an object: named by record_problem, so that every caller can refuse the
    # row before is_retry raises on it (the graders' command lines did not: a traceback)
    for bad in ("oops", [1], 5, True, [], 0, ""):
        r = {"tier": "new", "ok_http": True, "response": "x", "eval_count": 50, "meta": bad}
        assert "not an object" in record_problem(r), bad
    assert record_problem("x") == "the row is not an object"
    # (c) a transport failure has no stop kind, whatever count or stop reason it carries
    for tf in ({"ok_http": False, "response": "", "eval_count": 20000},
               {"ok_http": False, "response": "x", "eval_count": 20000, "done_reason": "length"},
               {"ok_http": True, "response": "ERROR: timeout", "eval_count": 20000}):
        row = dict(tf, tier="new", meta={"num_predict": 20000})
        assert stop_kind(row) is None and not is_truncated(row), tf
        assert score_cell([row], g)["truncated"] is False, tf
    # ... an empty answer cut at the cap is not a transport failure: it keeps its stop kind
    assert stop_kind({"tier": "new", "ok_http": True, "response": "", "eval_count": 20000, "meta": {"num_predict": 20000}}) == "cap"
    # (d) text with no token count: only done_reason "stop" says the generation finished
    for dr in ("error", "unload", "load", " Error "):
        assert is_aborted(dict(ab, done_reason=dr)) and stop_kind(dict(ab0, done_reason=dr)) == "aborted", dr
    assert not is_aborted(dict(ab0, done_reason="stop")) and stop_kind(dict(ab0, done_reason="STOP")) is None
    assert stop_kind(dict(ab0, done_reason="length")) == "length"
    # (e) a boolean token count is no count of tokens
    for b in (True, False):
        assert "boolean" in record_problem(dict(text_row(50, num_predict=16000), eval_count=b)), b
    assert record_problem(text_row(None, num_predict=16000)) is None and record_problem(text_row(0, num_predict=16000)) is None
    # ... and record_problem names a damaged budget as budget_problem does
    assert record_problem(text_row(50, num_predict=-1)) == budget_problem(text_row(50, num_predict=-1))
    print("scoring selftest OK (protocol %s)" % PROTOCOL_VERSION)


if __name__ == "__main__":
    _selftest()
