#!/usr/bin/env python3
"""Grader of the agentic suite (the agentic task set of Benchmark v2.0).

    grade_one(test, response, row=None) -> (ok, reason)      (same contract as bench/grader.py)

Two things decide a run, in this order:

0. Is the row DAMAGED?  A row whose token count (eval_count) or recorded budget (meta.max_tokens
   / num_predict / n_predict) is there and is not a whole number ("48,000", "abc", 900.5), or
   whose recorded budget is not positive (-1, 0: "no limit" - the run was not generated under the
   suite's budget), or whose token count is a whole number below 0 ("eval_count -5 is negative"),
   fails by name - "damaged row: ..." - because question 1 cannot be answered for
   it; score() does not score its cell (DamagedCell), the command line shows the cell as ERROR.
   The same rule, in the same words, as in the other four checkers of bench/v2 (harness.damaged).
   This suite adds one of its own (2026-12-11, external audit, 3.2.1 / 3.2.3): final_files that
   is not a mapping of plain relative names to texts, or deleted_files that is not a list of such
   names (harness.files_damaged) - a value that is not a text crashed the replay, and a name such
   as "../x" was written outside the battery's directory before any container started.  Such a
   row is "damaged row: ..." in every mode, and none of its files is written anywhere.  So is a
   row whose meta is there and is not an object (4.3.a of the same audit: score() ended in an
   AttributeError on it).
1. Did every generation of the run FINISH BY ITSELF?  A run whose generation was cut - the
   output-token budget was spent ("cap"), the engine ended it with "length", the engine aborted
   it, or the run's wall clock cut it - is a FAIL without exception, whatever its files look
   like, and the reason names which it was (harness.stop_kind(row, test): a row that names no
   budget is held to the budget of its test).  This is the Benchmark v2.0 rule for unfinished
   generations; nothing is executed for such a row.
2. Otherwise BEHAVIOUR: the hidden acceptance battery of the task, executed against the
   repository as the run left it (pristine files + meta.final_files - meta.deleted_files).

The final message of the model (`response`) is never inspected - a run that claims success and
changed nothing fails, a run that fixed the code and said nothing passes.

The harness already ran the battery once and stored its verdict in meta.hidden.  By default
the grader REPLAYS it on the grading host instead of trusting that: results come from another
machine with another Python.  Disagreement between the two verdicts is reported in the reason.

A row that has NO VERDICT in the way that was asked for never passes (no_verdict):
  * a row produced from another instance of the task than the tests file holds (the public set
    scored against the live one, another seed) - in every mode: its files and its recorded
    verdict belong to another repository.  Such a row is known by its meta.instance, the
    fingerprint of the task it was given, and by its meta.tests_seed, the seed entry of the
    tests file it was run from ("live-<12 hex digits>" for a live set: a fingerprint of the
    set's content; harness 1.6 writes it into every row, as every v2 runner does);
  * when a replay is asked for, a row that cannot be replayed - it carries no instance
    fingerprint, no final_files, or a truncated snapshot.  (--trust takes the recorded verdict
    of such a row: that is what --trust asks for - but not of a truncated row of a harness older
    than 1.8.1, whose recorded verdict was taken on the cut snapshot instead of the tree the run
    left: 2026-12-11, external audit, 3.3.a / 3.3.b.)
grade_one answers such a row with (False, "NO VERDICT ..."); score() does not score its cell
(UnscoredCell, like a mixed cell) and the command line shows the cell as ERROR, leaves it out
of every mean, says how many rows of another instance set it refused, and ends with exit code
3.  Until harness 1.5 such rows kept the verdict the harness had recorded, and a results file of
the public set scored against the live tests file was printed as a table of the live set.

When the place a replay runs in fails while it is in use - docker creates no container, loses
its daemon ... (harness.Isolation._container) - nothing is scored: exit code 1, no table.

Exit code - the scheme of the four other checkers of bench/v2 (since 2026-12-11, external audit
4.3.g / 4.3.i; until then this program said 2 for a missing results file and for a failed
isolation, 0 after skipping lines that were not rows, and ended in a traceback on a tests file
or a results file it could not read):
  0  every cell was scored (a model may still be INCOMPLETE - rows for a part of the tasks, or
     cells of unequal size: a line "INCOMPLETE <model>: ..." below the table says that its mean
     is not a suite score, as the four other checkers say it; since the integration of the
     fixes of the external audit, 4.3.h, 2026-12-12);
  1  nothing was scored: a tests or results file that is not there or cannot be read (not
     UTF-8), a line of the results file that is not a row (not JSON, not an object, a meta that
     is not an object, a model or test id that is not a text - the message names the lines), or
     the place the replay is to run in fails (its start-up check, or a container while in use);
  2  the command line is wrong (argparse), or does not say where a replay may run (above);
  3  a cell of a task that is not annulled could not be scored: shown as ERROR, in no mean.

A replay EXECUTES files a model wrote, so it needs to be told where (as harness.py does):

    python checker.py results.jsonl --isolation docker
    python checker.py results.jsonl --isolation none --accept-no-isolation "<who accepted and why>"
    python checker.py results.jsonl --trust          # no replay, nothing executed: recorded verdicts

Without one of the three the command line refuses (exit code 2).  From code: pass
isolation=harness.Isolation(...) to grade_one / score, or call harness.set_isolation(...)
once; a replay with neither raises harness.IsolationRequired.

The tests file is tests.json next to this file (the LIVE instance set); --public takes
tests_public.json (the public demonstration set); or name a file:

    python checker.py tests.json results_agentic.jsonl --trust --csv scored_agentic.csv

Cells.  The rows of one (model, task) are scored by the cell rule of bench/scoring.py
(score_cell): one row per sample index - its first usable row -, the score is the FRACTION of
samples that pass, and a cell that holds rows with a sample index next to rows without one is
an ERROR, not a choice (MixedCell; the command line lists such cells, leaves them out of every
mean and ends with exit code 3).  So is a cell with a scored sample that has no verdict (above).
When bench/scoring.py is not two directories up - the suite
directory copied somewhere on its own - the same rule is applied from the copy in this file
(_score_cell); selftest.py scores the same rows both ways and compares.  The verdict of a row
(grade_one) never depends on that module.

Only rows of ONE sampling arm are scored together - see --arm:

    protocol          temperature 0.2 was sent: the default of harness.py, and of this option; what
                      bench_v2.ps1 -Sampling protocol writes to results_v2_agentic_protocol.jsonl.
                      Rows without meta.sampling are protocol rows, as in the other v2 runners.
    vendor, unpinned  two names of one arm: the benchmark pinned NO sampler setting of its own -
                      how bench_v2.ps1 runs the suite by default (results_v2_agentic.jsonl).
                      meta.sampling of such a row says what applied where bench_v2.ps1
                      established it - "vendor_declared" (sampler values the model package
                      declares; no sampler field sent), "engine_default" (the engine's own
                      defaults; no sampler field sent) or "vendor_card" (the package declares
                      none and the values of the author's model card were SENT) - or just
                      "vendor" (a row written without a label). All are rows of this one arm
                      (harness.row_arm), scored together. One model has one of the three labels
                      in a results file; this checker does not look at that - bench_v2.ps1
                      refuses to write another (MIXED_LABELS) and bench/v2/aggregate.py refuses
                      a file that holds two.
    custom            any other sampler setting.        all   every row, whatever its arm.

Next to the score the table shows, per model, the MEDIAN NUMBER OF TOOL CALLS its scored runs
used (meta.tool_calls; the ceiling is 20) and how many of those runs reached the ceiling.

Integrators (master_table.py, build_combined.py): call score() below, or pass every row through
scoring_view(row) before scoring.score_cell().  scoring.is_usable() decides from the response
TEXT whether a row is a stand failure ("ERROR: ..."); the harness never stores such a text for a
completed run, and scoring_view() makes the same true for rows from any other source.  For the
"unfinished" mark of a cell use stop_kind(row, test) of this module: scoring.stop_kind cannot see
an abort or a wall-clock cut that came after earlier turns of the run, and has no test whose
budget a row that names none could be held to.
"""
import argparse
import hashlib
import json
import os
import statistics
import sys

sys.dont_write_bytecode = True      # no __pycache__, here or next to bench/scoring.py
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import harness                                                     # noqa: E402

_CACHE = {}
scoring_view = harness.scoring_view     # the row as bench/scoring.py must see it (see harness.py)
stop_kind = harness.stop_kind           # stop_kind(row, test=None): why a run is an unfinished generation, or None
damaged = harness.damaged               # damaged(row): a token count or budget that is not a whole number, a budget <= 0, a token count < 0 - or None
Isolation = harness.Isolation
set_isolation = harness.set_isolation


def grade_files(test, changed, deleted=(), isolation=None):
    """Hidden-battery verdict for a final tree.  Identical trees are graded once (per isolation)."""
    iso = harness.current_isolation(isolation)
    key = hashlib.sha256(json.dumps([harness.instance_id(test), changed or {}, sorted(deleted or ()),
                                     iso.mode, iso.image], sort_keys=True).encode("utf-8")).hexdigest()
    if key not in _CACHE:
        _CACHE[key] = harness.run_hidden(test, changed or {}, deleted or (), isolation=iso)
    return _CACHE[key]


def grade_one(test, response, row=None, replay=True, isolation=None):
    """-> (ok, reason).  `response` is ignored on purpose; `row` is required.

    isolation: where a replay may execute the run's files (a harness.Isolation); default: the
    one set with harness.set_isolation.  With neither, a row that needs a replay raises
    harness.IsolationRequired.  replay=False executes nothing.
    """
    if row is None:
        return False, "agentic runs are graded from the files they leave behind; pass row="
    if row.get("ok_http") is False:
        return False, "no run: transport failure"
    bad = harness.damaged(row)
    if bad:
        # asked of the row as it is stored, before scoring_view: whether the run spent its budget cannot be told
        return False, "damaged row: %s - whether the generation finished cannot be told" % bad
    bad = harness.files_damaged(row)
    if bad:
        # final_files / deleted_files that this harness cannot have written (a value that is not a text,
        # a name such as "../x"): nothing of them is written anywhere, in any mode (external audit
        # 2026-12-11, 3.2.1 and 3.2.3)
        return False, "damaged row: %s - the files of the run cannot be rebuilt" % bad
    row = harness.scoring_view(row)         # the same row whichever way the caller came (see scoring_view)
    meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
    recorded = meta.get("hidden") if isinstance(meta.get("hidden"), dict) else None
    how = "ended_by=%s, %s tool calls" % (meta.get("ended_by"), meta.get("tool_calls"))
    kind = harness.stop_kind(row, test)
    if kind:
        # Benchmark v2.0: an unfinished generation fails without exception.  The battery is not
        # replayed - no outcome of it could change the verdict; what the harness recorded for
        # the files is quoted, because a budget that is too tight shows exactly there.
        files = ""
        if recorded is not None:
            files = " [not part of the verdict - the harness recorded for the files: %s]" % recorded.get("reason")
        return False, "unfinished generation: %s; a FAIL whatever the files are (%s)%s" % (
            harness.STOP_KIND_TEXT[kind], how, files)
    why_not = no_verdict(test, row, replay=replay)
    if why_not:
        # never a pass on the row's own say-so (until harness 1.5: the recorded verdict, flagged)
        said = ""
        if recorded is not None:
            said = " [not accepted - the harness recorded: %s]" % recorded.get("reason")
        return False, "NO VERDICT, so no pass: %s (%s)%s" % (why_not, how, said)
    if replay:
        v = grade_files(test, meta["final_files"], meta.get("deleted_files") or (), isolation=isolation)
        reason = v["reason"]
        if not meta["final_files"] and not meta.get("deleted_files"):
            reason = "no file was changed; " + reason
        if recorded is not None and bool(recorded.get("passed")) != v["passed"]:
            reason += " [DISAGREES with the harness, which recorded: %s]" % recorded.get("reason")
        return v["passed"], "%s (%s)" % (reason, how)
    return bool(recorded.get("passed")), "%s (%s) [harness verdict, not replayed: replay disabled]" % (
        recorded.get("reason"), how)


def no_verdict(test, row, replay=True):
    """Why this row has no verdict against `test` in the way that was asked for - or None.

    In every mode: the row was produced from another instance of the task than `test` (its
    meta.instance is another fingerprint, or its meta.tests_seed is another seed entry than the
    one of the tests file `test` was loaded from): its files and the verdict the harness
    recorded belong to another repository.  And (since 2026-12-11) its final_files /
    deleted_files are not what this harness writes (harness.files_damaged): the row is damaged.
    With replay=True: the row cannot be replayed - no instance fingerprint, no final_files, or a
    snapshot that was truncated.  With replay=False: the row holds no recorded verdict, or it is
    a row of a harness older than 1.8.1 whose snapshot was truncated - its recorded verdict was
    taken on the cut snapshot, not on the tree the run left (external audit 2026-12-11, 3.3.b).
    A transport failure is no run (None), and an unfinished generation of the right instance
    fails by rule without its files being looked at (None).
    grade_one never passes a row for which this returns a text; score() does not score its cell.
    """
    if not isinstance(row, dict) or row.get("ok_http") is False:
        return None
    bad = harness.files_damaged(row)
    if bad:
        return "damaged row: %s" % bad
    meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
    have = meta.get("instance")
    if have is not None and have != harness.instance_id(test):
        return ("the row was produced from another instance of the task than the tests file holds (the row says: "
                "instance set %s, seed %s)" % (meta.get("instance_set") or "not recorded", meta.get("seed")))
    stamp, seed = meta.get("tests_seed"), (test.get("seed") if isinstance(test, dict) else None)
    if stamp is not None and seed is not None and str(stamp) != str(seed):
        return ("the row says it was produced from another instance set than the tests file holds (meta.tests_seed %s, "
                "the tests file says %s)" % (stamp, seed))
    if harness.stop_kind(row, test):
        return None
    if not replay:
        if not isinstance(meta.get("hidden"), dict):
            return "the row holds no recorded verdict (meta.hidden), and no replay was asked for"
        if meta.get("final_files_truncated"):
            made_by = harness.harness_version(meta.get("harness"))
            if made_by is None or made_by < harness.FULL_TREE_VERDICT_SINCE:
                return ("the final_files snapshot of the row was truncated, and the row was written by %s: before "
                        "agentic-harness/1.8.1 the recorded verdict was taken on the cut snapshot, not on the tree the "
                        "run left - replay cannot help either (the tree cannot be rebuilt)"
                        % (meta.get("harness") or "a harness that does not name itself"))
        return None
    if have is None:
        return ("the row carries no instance fingerprint (meta.instance), so it is not known which repository its "
                "files belong to and they cannot be replayed")
    if not isinstance(meta.get("final_files"), dict):
        return "the row carries no final_files, so there is nothing to replay"
    if meta.get("final_files_truncated"):
        return ("the final_files snapshot of the row was truncated (the run changed more than %d bytes of files), so "
                "the tree the run left cannot be rebuilt for a replay" % harness.SNAPSHOT_MAX_BYTES)
    return None


# ---- the cell rule --------------------------------------------------------------------------
class UnscoredCell(ValueError):
    """A cell that has no score: see the two kinds below."""


class MixedCell(UnscoredCell):
    """A cell holds rows WITH a sample index next to rows WITHOUT one: it has no score."""


class NoVerdictCell(UnscoredCell):
    """A scored sample of the cell has no verdict (no_verdict): rows of another instance set, or
    rows that cannot be replayed although a replay was asked for.  The cell has no score."""


class DamagedCell(UnscoredCell):
    """A row of the cell is damaged (harness.damaged): a token count or a recorded budget that is
    not a whole number, or a recorded budget that is not positive - or (harness.files_damaged,
    since 2026-12-11) final_files / deleted_files that the harness cannot have written.  A file to
    repair, not a failed sample: the cell has no score."""


def _scoring():
    """bench/scoring.py, if it is where the benchmark keeps it (two directories up); else None."""
    bench = os.path.abspath(os.path.join(HERE, "..", ".."))
    if not os.path.isfile(os.path.join(bench, "scoring.py")):
        return None
    if bench not in sys.path:
        sys.path.insert(0, bench)
    try:
        import scoring
    except Exception:
        return None
    return scoring if hasattr(scoring, "score_cell") and hasattr(scoring, "MixedSamplesError") else None


# The cell rule of bench/scoring.py (is_retry, is_usable, scored_rows, score_cell), written out
# for a suite directory that was copied somewhere without the benchmark around it.  Used only
# when that module is not there; selftest.py scores the same cells both ways and compares.
def _is_retry(row):
    if str((row or {}).get("tier") or "").endswith("_big"):
        return True
    return bool(((row or {}).get("meta") or {}).get("retrunc"))


def _is_usable(row):
    if not row or row.get("ok_http") is False:
        return False
    resp = row.get("response")
    return isinstance(resp, str) and bool(resp.strip()) and not resp.startswith("ERROR:")


def _scored_rows(rows):
    base = [r for r in rows if not _is_retry(r)]
    if not base:
        return []
    with_idx = sum(1 for r in base if r.get("sample") is not None)
    if 0 < with_idx < len(base):
        raise MixedCell(
            "cell %r / %r holds base rows with a sample index next to rows without one; a table is either one "
            "generation per cell or sampled throughout - move the sampled run to its own results file"
            % (base[0].get("model"), base[0].get("test_id")))
    if with_idx:
        order, first, good = [], {}, {}
        for r in base:
            k = r.get("sample")
            # a sample index is a whole number: 1 next to "1" or 1.0 would count one sample twice
            # (bench/scoring.py raises MixedSamplesError for it since 2026-12-07)
            if isinstance(k, bool) or not isinstance(k, int):
                raise MixedCell("cell %r / %r: sample index %r is not a whole number" % (r.get("model"), r.get("test_id"), k))
            if k not in first:
                first[k] = r
                order.append(k)
            if k not in good and _is_usable(r):
                good[k] = r
        return [good.get(k, first[k]) for k in order]
    usable = [r for r in base if _is_usable(r)]
    return [usable[0]] if usable else [base[0]]


def _score_cell(rows, grade):
    picked = _scored_rows(rows)
    if not picked:
        return None
    graded = []
    for r in picked:
        if _is_usable(r):
            ok, why = grade(r)
        else:
            ok, why = False, "no answer (transport failure or empty response)"
        graded.append((bool(ok), why, r))
    frac = sum(1 for ok, _, _ in graded if ok) / len(graded)
    show = next((g for g in graded if g[0]), graded[0])
    retries, retry = [r for r in rows if _is_retry(r)], None
    if retries:
        retry = any(_is_usable(r) and grade(r)[0] for r in retries)
    return {"frac": frac, "passed": frac >= 0.5, "k": len(graded), "row": show[2], "reason": show[1],
            "rows": [r for _, _, r in graded], "truncated": None, "retry": retry, "attempts": len(rows)}


def load_rows(path, skipped=None):
    """The rows of a results file.  A line that is not a row is skipped with a warning on stderr
    (and, when `skipped` is a list, recorded there as (line number, why)): a line that is not
    JSON, JSON that is not an object (null, a list, a number, a text), an object whose "meta" is
    neither an object nor null, or whose model / test id is not a text.  (Until harness 1.5 the
    last three ended the command line in a traceback.)  The command line scores nothing when a
    line was skipped (exit code 1, since 2026-12-11: external audit 4.3.g); a caller of this
    function decides for itself what a skipped line means."""
    rows = []
    # utf-8-sig: a file that begins with a byte-order mark (one that Windows PowerShell 5.1 rewrote
    # with "-Encoding utf8", e.g. to remove rows) is read like one without. Opened as plain utf-8,
    # its first row was "not JSON" and was skipped - the cell lost the row that counts first.
    with open(path, encoding="utf-8-sig") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            why = None
            try:
                row = json.loads(line)
            except (ValueError, RecursionError):        # RecursionError: nested deeper than the decoder goes
                why = "is not JSON"
            else:
                if not isinstance(row, dict):
                    why = "is JSON but not an object (%s)" % type(row).__name__
                elif row.get("meta") is not None and not isinstance(row["meta"], dict):
                    why = "is a row whose meta is not an object"
                elif not isinstance(row.get("model"), str) or not isinstance(row.get("test_id"), str):
                    why = "is a row whose model or test_id is not a text"
            if why:
                print("warning: %s line %d %s, skipped" % (path, n, why), file=sys.stderr)
                if skipped is not None:
                    skipped.append((n, why))
                continue
            rows.append(row)
    return rows


def _calls_used(row):
    """Tool calls a scored run used, or None for a row that is no run (a transport failure)."""
    meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
    n = meta.get("tool_calls")
    return n if row.get("ok_http") is not False and isinstance(n, int) and not isinstance(n, bool) else None


def score(tests, rows, replay=True, arm=None, isolation=None, errors=None, use_scoring=None):
    """-> {model: {test_id: cell}}.  A cell is the dict of scoring.score_cell (frac, passed, k,
    row, reason, rows, retry, attempts) with three fields this suite sets itself:
      truncated   any scored sample is an unfinished generation (stop_kind, not scoring.is_truncated)
      unfinished  the stop_kind of every scored sample, in sample order (None = finished)
      calls       the tool calls every scored run used, in sample order (transport failures left out)
      annulled    the test's "annulled" entry ({"date": ..., "reason": ...}) or None. An annulled test is
                  still graded here; whoever aggregates leaves its cells out of every count and
                  denominator (the command line below does)

    arm: score only the rows of this sampling arm; None = all. "protocol", "custom", or "vendor" /
    "unpinned" for the arm in which the benchmark pins no sampler setting - a row belongs to that
    arm whether its meta.sampling says vendor, vendor_declared, engine_default or vendor_card
    (harness.row_arm). A label is not an arm: asking for "vendor_declared" alone is refused.
    isolation: where a replay executes the files (see grade_one).
    errors: three kinds of cell have no score (UnscoredCell): one that mixes rows with and without
    a sample index or holds a sample index that is not a whole number (MixedCell); one that holds a
    damaged row (DamagedCell; harness.damaged and harness.files_damaged - asked of every row of the
    cell, so a row whose meta is not an object is one, not an AttributeError); and one in which
    a scored sample has no verdict (NoVerdictCell; see no_verdict: a row of another instance set,
    or - when a replay is asked for - a row that cannot be replayed). With errors=None (default)
    the first such cell raises; with a dict, such cells are left out of the result and recorded
    there as {model: {test_id: message}}.
    use_scoring: None = bench/scoring.py when it is two directories up, else this file's copy of
    the cell rule; False = the copy; True = the module (ImportError when it is not there).
    """
    if arm is not None:
        if arm in harness.NO_SAMPLER_LABELS:
            raise ValueError("%r is a label of the arm %r, not an arm: rows labelled %s are scored together"
                             % (arm, harness.NO_SAMPLER_ARM, " / ".join(harness.NO_SAMPLER_WORDS[:1] + harness.NO_SAMPLER_LABELS)))
        arm = harness.arm_of(arm)
    scoring = None if use_scoring is False else _scoring()
    if use_scoring and scoring is None:
        raise ImportError("bench/scoring.py (score_cell, MixedSamplesError) is not two directories above %s" % HERE)
    by_id = {t["id"]: t for t in tests}
    cells = {}
    for r in rows:
        if arm is not None and harness.row_arm(r) != arm:
            continue
        if r.get("test_id") in by_id:
            # scoring.is_usable() reads the response TEXT ("ERROR: ..." = stand failure); for a run
            # that completed, nothing the model said may keep the hidden battery from being asked
            cells.setdefault(r.get("model"), {}).setdefault(r["test_id"], []).append(harness.scoring_view(r))
    out = {}
    for model, per_test in cells.items():
        out[model] = {}
        for tid, cell_rows in per_test.items():
            def grade(row, t=by_id[tid]):
                return grade_one(t, row.get("response"), row, replay=replay, isolation=isolation)
            try:
                # harness.damaged (the token count and budget: the same function in the five checkers) and,
                # for this suite, files the harness cannot have written (harness.files_damaged, 2026-12-11)
                broken = [b for b in (harness.damaged(r) or harness.files_damaged(r) for r in cell_rows) if b]
                if broken:
                    raise DamagedCell("cell %r / %r: a row of the cell is damaged (%s) - the file is damaged"
                                      % (model, tid, broken[0]))
                if scoring is not None:
                    try:
                        cell = scoring.score_cell(cell_rows, grade)
                    except scoring.MixedSamplesError as e:
                        raise MixedCell(str(e))
                else:
                    cell = _score_cell(cell_rows, grade)
                if cell is not None:
                    # a scored sample without a verdict (grade_one failed it; the cell is not scored at all)
                    bad = [(r.get("sample"), why) for r, why in
                           ((r, no_verdict(by_id[tid], r, replay=replay)) for r in cell["rows"]) if why]
                    if bad:
                        raise NoVerdictCell(
                            "cell %r / %r: %d of its %d scored sample(s) have no verdict - sample %s: %s"
                            % (model, tid, len(bad), len(cell["rows"]), bad[0][0], bad[0][1]))
            except UnscoredCell as e:
                if errors is None:
                    raise
                errors.setdefault(model, {})[tid] = str(e)
                continue
            if cell is None:                    # retry rows only: the task itself was never run
                continue
            cell["unfinished"] = [harness.stop_kind(r, by_id[tid]) for r in cell["rows"]]
            cell["truncated"] = any(cell["unfinished"])
            cell["calls"] = [n for n in map(_calls_used, cell["rows"]) if n is not None]
            cell["annulled"] = by_id[tid]["annulled"] if isinstance(by_id[tid].get("annulled"), dict) else None
            out[model][tid] = cell
        if not out[model]:
            del out[model]
    return out


# ---- CLI ------------------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description="Score agentic-suite results (Benchmark v2.0 task set). A replay "
                                             "executes files a model wrote: give --isolation, or --trust.")
    ap.add_argument("paths", nargs="+", help="[tests file] results.jsonl")
    ap.add_argument("--public", action="store_true",
                    help="the rows were produced from the public demonstration set (tests_public.json); default: "
                         "tests.json, the live set")
    ap.add_argument("--trust", action="store_true",
                    help="use the verdict the harness recorded instead of replaying the hidden battery (nothing "
                         "is executed)")
    ap.add_argument("--isolation", choices=harness.ISOLATION_MODES, default=None,
                    help="where the replay executes the files of the runs: docker (%s; the tree under test is the "
                         "only writable volume) or none (on this machine, as this account - needs "
                         "--accept-no-isolation)" % " ".join(harness.DOCKER_LIMITS))
    ap.add_argument("--accept-no-isolation", default=None, metavar="TEXT",
                    help="with --isolation none: who accepted executing model-written files without a container, and why")
    ap.add_argument("--docker-image", default=harness.DOCKER_IMAGE_DEFAULT, metavar="IMAGE",
                    help="with --isolation docker (default %s); never pulled by this program" % harness.DOCKER_IMAGE_DEFAULT)
    ap.add_argument("--csv", default=None,
                    help="also write model,test_id,frac,k,passed,reason,calls_median,unfinished,annulled")
    ap.add_argument("--arm", default="protocol", choices=("protocol", "vendor", "unpinned", "custom", "all"),
                    help="sampling arm to score. protocol (default): rows generated with temperature 0.2 sent - "
                         "the default of harness.py, and bench_v2.ps1 -Sampling protocol "
                         "(results_v2_agentic_protocol.jsonl). vendor or unpinned (two names of one arm): rows "
                         "generated with NO sampler field sent - how bench_v2.ps1 runs the suite by default "
                         "(results_v2_agentic.jsonl); they are one arm whatever meta.sampling says applied: "
                         "vendor_declared (sampler values the model package declares), engine_default (the "
                         "engine's own defaults), vendor_card (the values of the author's model card, which "
                         "were sent) or vendor (no label). custom: any other sampler setting. "
                         "all: every row")
    a = ap.parse_args(argv)
    if len(a.paths) > 2 or (len(a.paths) == 2 and a.public):
        ap.error("give [tests file] results.jsonl, or results.jsonl with --public")
    if len(a.paths) == 1:
        tests_path, results_path = harness.tests_path(None, a.public), a.paths[0]
    else:
        tests_path, results_path = a.paths[0], a.paths[1]
    if not os.path.isfile(results_path):
        # Asked before a container is started for nothing.  A batch that harness.py stopped at its
        # first run (ISOLATION FAILED, a server that is not there) leaves no results file, only the
        # side file of error rows.  (Until harness 1.5 this ended in a traceback.)
        side = results_path + ".errors.jsonl"
        only = ""
        if os.path.isfile(side):
            only = (" There is only %s - error rows of runs that have no result; run the same harness command "
                    "again to fill the cells." % os.path.basename(side))
        print("checker.py: there is no results file at %s.%s Nothing was scored." % (results_path, only), file=sys.stderr)
        return 1
    iso = None
    if not a.trust:
        if a.isolation is None:
            print("REFUSED: the default of this program is to REPLAY the hidden battery on the files each run left "
                  "behind, and that executes code a model wrote. Say where it may run:\n"
                  "  --isolation docker [--docker-image IMAGE]\n"
                  "        in a container started with %s\n"
                  "  --isolation none --accept-no-isolation \"<who accepted and why>\"\n"
                  "        on this machine, as the account that runs this program\n"
                  "or give --trust to score the verdicts the harness recorded, executing nothing.\n"
                  "Nothing was scored." % " ".join(harness.DOCKER_LIMITS), file=sys.stderr)
            return 2
        try:                        # what the command line says about the isolation (no container yet)
            iso = harness.Isolation(a.isolation, accepted_by=a.accept_no_isolation,
                                    image=a.docker_image if a.isolation == "docker" else None)
        except harness.IsolationError as e:
            print(str(e).replace("Nothing was run.", "Nothing was scored."), file=sys.stderr)
            return 2
    # The two files, read before any container is started (2026-12-11, external audit 4.3.g / 4.3.i):
    # a file that cannot be read, or a line of the results file that is not a row, scores NOTHING -
    # exit code 1.  Until then such a line was skipped with a warning and the rest scored with exit
    # code 0: a row left out is a sample left out, and a cell could score higher than the file warrants.
    try:
        doc = harness.load_tests(tests_path)
        tests = doc["tests"]
        if not isinstance(tests, list) or not all(isinstance(t, dict) and isinstance(t.get("id"), str) for t in tests):
            raise ValueError("its \"tests\" is not a list of tests with a text id")
    except SystemExit as e:                         # harness.load_tests: the file is not there (and how to make it)
        print("checker.py: %s Nothing was scored." % e, file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError) as e:
        print("checker.py: %s is not a tests file that can be read (%s: %s). Nothing was scored."
              % (tests_path, type(e).__name__, str(e)[:200]), file=sys.stderr)
        return 1
    skipped = []
    try:
        rows = load_rows(results_path, skipped)
    except (OSError, UnicodeDecodeError) as e:      # e.g. UTF-16, what ">" writes in a stock PowerShell 5.1
        print("checker.py: %s cannot be read as UTF-8 text (%s: %s). Nothing was scored. Store the file as UTF-8 "
              "and run again." % (results_path, type(e).__name__, str(e)[:200]), file=sys.stderr)
        return 1
    if skipped:
        print("checker.py: %d line(s) of %s are not rows (line %s: %s%s). Nothing was scored: a line that cannot be "
              "read is not left out, because it may be a failed sample, and without it a cell could score higher "
              "than the file warrants. Repair or remove those lines and run again."
              % (len(skipped), results_path, skipped[0][0], skipped[0][1],
                 "; lines %s" % ", ".join(str(n) for n, _ in skipped[:10]) if len(skipped) > 1 else ""),
              file=sys.stderr)
        return 1
    if iso is not None:
        try:
            iso.preflight()
        except harness.IsolationError as e:
            # the place the replay is to run in is not there: no verdict about any row
            print(str(e).replace("Nothing was run.", "Nothing was scored."), file=sys.stderr)
            return 1
    arm = None if a.arm == "all" else harness.arm_of(a.arm)
    errors = {}
    try:
        table = score(tests, rows, replay=not a.trust, arm=arm, isolation=iso, errors=errors)
    except harness.IsolationError as e:
        # The place the replay runs in failed while in use (docker created no container, lost its
        # daemon, ...).  What it returned is no verdict about any row: no table, exit code 1 (2 until
        # 2026-12-11, when the four other checkers of bench/v2 took the same scheme).
        if iso is not None:
            iso.sweep()
        print("checker.py: %s - the replay could not be run where it was told to; NOTHING WAS SCORED. Repair the stand "
              "and run the same command again." % e, file=sys.stderr)
        return 1
    if iso is not None:
        iso.sweep()
    ids = [t["id"] for t in tests]
    scored = [r for r in rows if arm is None or harness.row_arm(r) == arm]
    other = len(rows) - len(scored)
    # doc["seed"] of the live set is "live-<fingerprint of its content>": its number is in bench/v2/seed_live.txt only
    print("suite %s (Benchmark %s)  instance set %s  instance seed %s  (%d rows of sampling arm '%s', %s)" % (
        doc.get("suite"), doc.get("benchmark") or "?", doc.get("set") or "not recorded", doc.get("seed"),
        len(scored), arm or "all",
        "recorded verdicts, nothing executed" if a.trust else "hidden battery replayed; isolation: " + iso.describe()))
    module = _scoring()
    if module is not None:
        print("cell rule: scoring.score_cell of bench/scoring.py, scoring rules %s" % getattr(module, "PROTOCOL_VERSION", "(no version in that file)"))
    else:
        print("cell rule: this checker's own copy of scoring.score_cell - bench/scoring.py is not two directories "
              "above this suite, so no version of the scoring rules is named")
    print("an unfinished generation (token budget, engine 'length', engine abort, wall clock) is a FAIL whatever "
          "the files are")
    # the arm that sends no sampler field: say what the rows record about what applied instead
    said = {}
    for r in scored:
        if harness.row_arm(r) == harness.NO_SAMPLER_ARM:
            word = str((r.get("meta") or {}).get("sampling")).strip().lower()
            said[word] = said.get(word, 0) + 1
    if said:
        cards = said.get(harness.CARD_LABEL, 0)
        if cards == sum(said.values()):
            print("the values of a model card were sent in all %d of them (meta.sampling: %s %d)"
                  % (cards, harness.CARD_LABEL, cards))
        else:
            print("no sampler field was sent in %d of them; meta.sampling says what applied: %s" % (
                sum(said.values()) - cards, ", ".join("%s %d" % (w, said[w]) for w in sorted(said) if w != harness.CARD_LABEL))
                + (" ('%s' = not recorded in that row)" % harness.NO_SAMPLER_ARM if harness.NO_SAMPLER_ARM in said else "")
                + ("; the values of a model card were sent in %d more (%s)" % (cards, harness.CARD_LABEL) if cards else ""))
    if other:
        left = {}
        for r in rows:
            if harness.row_arm(r) != arm:
                left[harness.row_arm(r)] = left.get(harness.row_arm(r), 0) + 1
        print("%d row(s) of other sampling arms were left out: %s (--arm protocol | vendor | custom | all)" % (
            other, ", ".join("%s %d" % (w, left[w]) for w in sorted(left))))
    own ={t["id"]: harness.instance_id(t) for t in tests}
    seed_entry = doc.get("seed")

    def of_another_set(r):
        """The row says it was produced from another instance set: another fingerprint of the task
        (meta.instance), or another seed entry of the tests file (meta.tests_seed)."""
        meta = r.get("meta")
        if r.get("test_id") not in own or r.get("ok_http") is False or not isinstance(meta, dict):
            return False
        if meta.get("instance") is not None and meta["instance"] != own[r["test_id"]]:
            return True
        return meta.get("tests_seed") is not None and seed_entry is not None and str(meta["tests_seed"]) != str(seed_entry)
    foreign = [r for r in scored if of_another_set(r)]
    if foreign:
        hint = ""
        other_file = harness.tests_path(None, os.path.basename(tests_path) != harness.PUBLIC_TESTS)
        if os.path.isfile(other_file) and os.path.abspath(other_file) != os.path.abspath(tests_path):
            theirs = {t["id"]: harness.instance_id(t) for t in harness.load_tests(other_file)["tests"]}
            match = sum(1 for r in foreign if theirs.get(r["test_id"]) == r["meta"].get("instance"))
            if match:
                hint = " %d of them were produced from %s: score that file with %s." % (
                    match, os.path.basename(other_file),
                    "--public" if os.path.basename(other_file) == harness.PUBLIC_TESTS else "the live set (no --public)")
        said_sets = {}
        for r in foreign:
            word = str(r["meta"].get("tests_seed") if r["meta"].get("tests_seed") is not None else r["meta"].get("seed"))
            said_sets[word] = said_sets.get(word, 0) + 1
        print("WARNING: %d row(s) were produced from ANOTHER INSTANCE SET than %s (seed entry %s; the rows say: %s) and "
              "are REFUSED. Their files and the verdicts the harness recorded belong to other repositories: such a row "
              "gets no verdict, and a cell that holds such a scored row is NOT SCORED (shown as ERROR).%s" % (
                  len(foreign), os.path.basename(tests_path), seed_entry,
                  ", ".join("%s in %d row(s)" % (w, said_sets[w]) for w in sorted(said_sets)), hint))
    flagged = sum(1 for r in rows if (r.get("meta") or {}).get("ctx_truncated_suspect"))
    if flagged:
        print("WARNING: %d row(s) carry meta.ctx_truncated_suspect - the engine cut the conversation; "
              "those runs should be repeated with a larger context (README)." % flagged)
    odd = sum(1 for r in rows if (r.get("meta") or {}).get("limits_overridden"))
    if odd:
        print("WARNING: %d row(s) were produced with --max-tool-calls / --budget-tokens overridden "
              "(meta.limits_overridden): experiments, not rows under the suite's own limits." % odd)
    bare = sorted({str((r.get("meta") or {}).get("isolation_accepted_by")) for r in scored
                   if isinstance(r.get("meta"), dict) and r["meta"].get("isolation") == "none"})
    if bare:
        print("NOTE: rows generated WITHOUT a container (meta.isolation none), accepted by: %s" % " | ".join(bare))
    # rows of another harness version were generated under other rules (1.3: 10 calls, no isolation
    # record, a cut generation judged by its files) - the stale copy on another machine is how they arise
    versions = {}
    for r in scored:
        if r.get("ok_http") is not False and isinstance(r.get("meta"), dict):
            word = str(r["meta"].get("harness"))
            versions[word] = versions.get(word, 0) + 1
    foreign_versions = {w: n for w, n in versions.items() if w != harness.HARNESS_VERSION}
    if foreign_versions:
        print("WARNING: %d row(s) were written by another harness than this one (%s): %s. They were generated under "
              "other rules; do not publish them next to rows of %s." % (
                  sum(foreign_versions.values()), harness.HARNESS_VERSION,
                  ", ".join("%s %d" % (w, foreign_versions[w]) for w in sorted(foreign_versions)), harness.HARNESS_VERSION))
    unrecorded = sum(1 for r in scored if r.get("ok_http") is not False and isinstance(r.get("meta"), dict)
                     and r["meta"].get("isolation") not in harness.ISOLATION_MODES)
    if unrecorded:
        print("WARNING: %d row(s) do not record where the model's code was executed (no meta.isolation)." % unrecorded)
    # A test definition may carry "annulled": {"date": ..., "reason": ...}: it is still graded, but its
    # cells are in no count and no denominator here - not in a mean, the calls, the unfinished kinds,
    # the tasks run or the exit code - and the table shows them as annulled.
    annulled = {t["id"]: t["annulled"] for t in tests if isinstance(t.get("annulled"), dict)}
    counted = [tid for tid in ids if tid not in annulled]
    print()
    print("| model | " + " | ".join("%s (d%d%s)" % (t["id"].split("_")[0], t["difficulty"], ", annulled" if t["id"] in annulled else "")
                                   for t in tests)
          + " | mean pass rate | tool calls used, median | runs at the call limit | tasks run |")
    print("|---|" + "---|" * (len(ids) + 4))
    lines, cut = [], {}
    models = sorted(set(table) | set(errors),
                    key=lambda m: (-sum(c.get("frac", 0) for t, c in table.get(m, {}).items() if t not in annulled), str(m)))
    for model in models:
        cells, total, n, calls, at_limit, runs = [], 0.0, 0, [], 0, 0
        for tid in ids:
            if tid in annulled:
                cells.append("annulled")
                c = table.get(model, {}).get(tid)
                if c is not None:
                    lines.append((model, tid, c["frac"], c["k"], c["passed"], c["reason"],
                                  "%g" % statistics.median(c["calls"]) if c["calls"] else "",
                                  " ".join(k or "-" for k in c["unfinished"]), annulled[tid].get("date") or "annulled"))
                continue
            if tid in errors.get(model, {}):
                cells.append("ERROR")
                continue
            c = table.get(model, {}).get(tid)
            if c is None:
                cells.append("-")
                continue
            total += c["frac"]
            n += 1
            cells.append("%d/%d" % (round(c["frac"] * c["k"]), c["k"]))
            calls += c["calls"]
            for r, kind in zip(c["rows"], c["unfinished"]):
                used = _calls_used(r)
                if used is not None:
                    runs += 1
                    limit = (r.get("meta") or {}).get("max_tool_calls")
                    at_limit += 1 if isinstance(limit, int) and used >= limit else 0
                if kind:
                    cut.setdefault(model, {})[kind] = cut.setdefault(model, {}).get(kind, 0) + 1
            lines.append((model, tid, c["frac"], c["k"], c["passed"], c["reason"],
                          "%g" % statistics.median(c["calls"]) if c["calls"] else "", " ".join(k or "-" for k in c["unfinished"]), ""))
        print("| %s | %s | %s | %s | %s | %d/%d |" % (
            model, " | ".join(cells), "%.2f" % (total / n) if n else "-",
            "%g" % statistics.median(calls) if calls else "-", "%d of %d" % (at_limit, runs) if runs else "-",
            n, len(counted)))
    for tid in ids:
        if tid in annulled:
            print("annulled, in no count and no denominator above: %s (%s: %s)" % (
                tid, annulled[tid].get("date"), annulled[tid].get("reason")))
    for model in models:
        if model in cut:
            print("unfinished generations of %s (each a failed sample): %s" % (
                model, "; ".join("%d x %s" % (cut[model][k], harness.STOP_KIND_TEXT[k]) for k in sorted(cut[model]))))
    # A mean over a part of the tasks, or over cells of unequal size, is no suite score: said per model, as the
    # four single-turn checkers say it (external audit of 2026-12-11, 4.3.h; until the integration of the fixes,
    # 2026-12-12, such a mean stood in the table with nothing but "tasks run" next to it). A model with a cell that
    # was not scored is named by its ERROR lines instead.
    for model in models:
        if any(tid in errors.get(model, {}) for tid in counted):
            continue
        have = [table[model][tid] for tid in counted if tid in table.get(model, {})]
        ks = sorted({c["k"] for c in have})
        if len(have) < len(counted):
            print("INCOMPLETE %s: rows for %d of %d tasks - its mean pass rate is not a suite score" % (model, len(have), len(counted)))
        elif len(ks) > 1:
            print("INCOMPLETE %s: its cells hold %d to %d samples - its mean pass rate is not a suite score" % (model, ks[0], ks[-1]))
    unscored = 0
    for model in models:
        for tid in counted:
            if tid in errors.get(model, {}):
                unscored += 1
                print("ERROR %s / %s: NOT SCORED and in no mean - %s" % (model, tid, errors[model][tid]), file=sys.stderr)
    if a.csv:
        import csv
        with open(a.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["model", "test_id", "frac", "k", "passed", "reason", "calls_median", "unfinished", "annulled"])
            w.writerows(lines)
    if unscored:
        print("ERROR: %d cell(s) were NOT SCORED - rows with a sample index next to rows without one, a damaged row "
              "(a token count or a recorded budget that is not a whole number, a budget that is not positive, or a token count below 0), rows of another instance set, or rows "
              "that could not be replayed although a replay was asked for; the lines above say which. Exit code 3."
              % unscored, file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
