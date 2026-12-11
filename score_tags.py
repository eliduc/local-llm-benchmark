"""Coding / text / reasoning scores of the given model tags under the scoring protocol in force
(scoring.PROTOCOL_VERSION: the help text and the first line of the output print it; nothing in
this file names a version in words).

    python -B score_tags.py <exact model tag> [<tag> ...]
                            [--data-dir DIR] [--code-dir DIR] [--cells FILE] [--allow-stale]

--code-dir replaces the graders (grader*.py) and the test files (tests_*.json), nothing else:
master_table.py and scoring.py are always the ones next to this script (they are loaded before the
option is read). A code dir that holds its own scoring.py, master_table.py or response_norm.py and
differs from the one here is refused, exit code 1 - until the external audit of 2026-12-11 (6.4)
such a run was graded half with the old code and half with the new, and said nothing.

One line per tag:

    <tag> | c 30/32 *2(cap 2) ^1 tok/s 71 | t 9/10 | r 8/10 *1(aborted 1: t07)

  30/32   passed / tasks of the suite, on the BASE attempt (scoring.score_cell). A suite that was
          run only in part prints what was attempted and the size of the suite: 18/20 (of 32).
  *N(..)  N lost tasks whose generation did not finish by itself, split by scoring.stop_kind:
          cap (token budget reached), length (engine reported "length"), aborted (the engine
          gave up: text without token statistics). For text and reasoning the tasks are named.
  ^N      N lost tasks pass on a larger-budget retry. Information only: never part of the score.
  tok/s   mean speed of the scored coding attempts. Not comparable between models (METHODOLOGY.md).

What changed on 2026-12-06 (the base-attempt rule of the 2026-12-05 audit reached this script last):
  * It scored text and reasoning BEST-OF over every stored row (`any(...)`), so a model with a
    larger-budget retry was scored on two attempts next to models scored on one, and it called
    the grader without the row, so a generation cut at its token cap was graded as a finished
    answer. Both suites now go through master_table.score_rows -> scoring.score_cell, with the
    row passed to the grader - the same code path as the published page.
  * "capped" was `eval_count >= 19900` on EVERY row of the cell. A natural stop just under the
    budget (19,994 of 20,000) was reported as capped, and a cell whose retry was shorter was not.
    It is now scoring.stop_kind of the scored attempt.
  * Coding was read from master_matrix.csv, which is written even when the grader crashed on a
    row and is never checked against the corpus. It now comes from master_cells.json through
    master_table.load_cells, which refuses a stale or crash-marked file; in that case the coding
    column prints "n/a" and the exit code is 2 - a stale score is not printed.
"""
import argparse
import json
import os
import sys

BENCH = os.path.dirname(os.path.abspath(__file__))
if BENCH not in sys.path:
    sys.path.insert(0, BENCH)
import master_table as MT  # noqa: E402

SUITES = (("t", "tests_text.json", "results_text.jsonl", "grader_text"),
          ("r", "tests_reason3.json", "results_reason3.jsonl", "grader_reason"))

# What --code-dir does NOT replace (see the module docstring). response_norm.py is listed as well:
# whether a grader's import of it is served from the code dir depends on what was imported first.
SHARED = ("master_table.py", "scoring.py", "response_norm.py")


def code_dir_problem(code_dir):
    """None, or why `code_dir` cannot stand in for the graders here: it holds a copy of a module
    of SHARED that differs from the one next to this script (external audit of 2026-12-11, 6.4)."""
    for name in SHARED:
        theirs, mine = os.path.join(code_dir, name), os.path.join(BENCH, name)
        if not os.path.isfile(theirs):
            continue
        try:
            with open(theirs, "rb") as a, open(mine, "rb") as b:
                same = a.read() == b.read()
        except OSError as e:
            return "cannot compare %s of --code-dir with the one in %s (%s)" % (name, BENCH, e)
        if not same:
            return ("--code-dir %s holds a %s that differs from the one in %s. --code-dir replaces the graders "
                    "(grader*.py) and tests_*.json only; this module would still be taken from %s, and the run "
                    "would be graded half with one version and half with the other. Run the copy of this script "
                    "that lives in the code dir instead." % (code_dir, name, BENCH, BENCH))
    return None


def describe(s, cells=None, ids=(), name_tasks=True):
    """One suite of one model -> '30/32 *2(cap 2) ^1'. s = MT.summarize(...)."""
    if not s["attempted"]:
        return "-"
    if s["complete"]:
        txt = "%s/%d" % (MT.fmt_num(s["passes"]), s["n"])
    else:
        txt = "%s/%d (of %d)" % (MT.fmt_num(s["passes"]), s["attempted"], s["n"])
    if s["unfin"]:
        parts = []
        for kind, n in s["unfin_kinds"].items():
            who = ""
            if name_tasks and cells is not None:
                tids = [t for t in ids if t in cells and cells[t]["f"] < 1 and kind in (cells[t].get("sk") or "").split("+")]
                who = ": " + ",".join(t.split("_")[0] for t in tids)
            parts.append("%s %d%s" % (kind, n, who))
        txt += " *%d(%s)" % (s["unfin"], "; ".join(parts))
    if s["rescued"]:
        txt += " ^%d" % s["rescued"]
    return txt


def cells_problem(cells):
    """None, or a message naming the first row of `cells` ({(model, test id): [rows]}) whose fields
    the scoring reads are in a form no runner writes (scoring.record_problem: a meta that is not an
    object, a meta.retrunc that is not a JSON boolean, a boolean eval_count, a recorded budget that
    is none). Such a row is refused here, not scored: master_table.load_rows refuses the budgets
    only, and a meta.retrunc "false" read as set took the row's answer out of the score without a
    word (external audit of 2026-12-11, 6.3). No stored row has such a field (measured that day)."""
    for (model, tid), rows in sorted(cells.items()):
        for r in rows:
            why = MT.scoring.record_problem(r)
            if why:
                return "model %s, test %s: a row whose fields cannot be read - %s" % (model, tid, why)
    return None


def score_suite(tests_file, results_file, grader_module, tags, data_dir, tests_dir):
    """-> {tag: (summary, cells, test ids)} for the tags that have rows in this suite."""
    with open(os.path.join(tests_dir, tests_file), encoding="utf-8") as fh:
        tests = {t["id"]: t for t in json.load(fh)["tests"]}
    order = list(tests)
    cells, _, _ = MT.load_rows([results_file], data_dir, tests)
    cells = {k: v for k, v in cells.items() if k[0] in tags}        # grade only what was asked for
    problem = cells_problem(cells)
    if problem:
        raise MT.StudyDataError("%s: %s" % (results_file, problem))
    grade = MT.make_grade(__import__(grader_module).grade_one)       # passes row= to the grader
    scored = MT.score_rows(tests, cells, grade)
    return {m: (MT.summarize(c, order), c, order) for m, c in scored.items()}


def main(argv=None):
    # the version is the one scoring.py carries: until 2026-12-07 this text named the first version in words
    ap = argparse.ArgumentParser(description="Scores of the given exact model tags under scoring protocol %s."
                                             % MT.scoring.PROTOCOL_VERSION)
    ap.add_argument("tags", nargs="+", help="exact model tags as stored in the result rows")
    ap.add_argument("--data-dir", default=BENCH, help="where results_*.jsonl and master_cells.json are")
    ap.add_argument("--code-dir", default=None, help="take the graders and tests_*.json from here instead")
    ap.add_argument("--cells", default=None, help="coding cells written by master_table.py (default: <data-dir>/master_cells.json)")
    ap.add_argument("--allow-stale", action="store_true",
                    help="print coding scores from a master_cells.json that does not match the corpus / grader")
    a = ap.parse_args(argv)
    data = os.path.abspath(a.data_dir)
    tests_dir = os.path.abspath(a.code_dir) if a.code_dir else data
    if a.code_dir:
        problem = code_dir_problem(os.path.abspath(a.code_dir))
        if problem:
            sys.stderr.write("FAILED: %s\n" % problem)
            return 1
        sys.path.insert(0, os.path.abspath(a.code_dir))
    tags = list(dict.fromkeys(a.tags))
    rc = 0

    coding = None
    try:
        blob = MT.load_cells(a.cells, data, a.code_dir, a.allow_stale)
        coding = {m: rec["cells"] for m, rec in blob["models"].items()}
        base = blob["base"]
    except MT.CellsError as e:
        sys.stderr.write("coding: n/a - %s\n" % e)
        rc = 2

    out = {}
    try:
        for letter, tf, rf, gm in SUITES:
            out[letter] = score_suite(tf, rf, gm, set(tags), data, tests_dir)
    except MT.StudyDataError as e:
        sys.stderr.write("FAILED: %s\n" % e)
        return 1

    print("protocol %s: a cell is its BASE attempt; retries (^) are shown, never counted" % MT.scoring.PROTOCOL_VERSION)
    for t in tags:
        if coding is None:
            c = "n/a"
        elif t in coding and MT.summarize(coding[t], base)["attempted"]:
            s = MT.summarize(coding[t], base)
            c = "%s tok/s %s" % (describe(s, name_tasks=False), round(s["avg"]) if s["avg"] else "-")
        else:
            c = "-"
        cols = [(describe(*out[letter][t]) if t in out[letter] else "-") for letter, _, _, _ in SUITES]
        print("%-70s | c %s | t %s | r %s" % (t, c, cols[0], cols[1]))
    return rc


if __name__ == "__main__":
    sys.exit(main())
