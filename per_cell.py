"""Per-cell verdicts of the reasoning suite under the scoring protocol in force, one line per model.

    python -B per_cell.py tests_reason3.json results_reason3.jsonl [model_substr] [--code-dir DIR]

    <model>   8/10  t01:P(52) t02:F(48) t03:F~(51) t04:F^(47) t05:0.67(50) t06:- ...

  P      the base attempt passes            F    it fails, and the generation finished by itself
  F~     fails, generation ran to its token budget          (scoring.stop_kind "cap")
  F|     fails, the engine stopped it for length            ("length")
  F!     fails, the engine aborted it mid-generation        ("aborted": text, no token statistics)
  F^     fails; a larger-budget retry passes. Shown, never counted (after ~ | ! when both apply)
  0.67   several indexed samples: the fraction that passes
  -      the model has no base row for this test
  (52)   tokens per second of the scored attempt

Until 2026-12-06 this script was best-of: a cell passed if ANY stored row passed, the retry rows
included, and the grader was called without the row, so a generation cut at its token cap was
graded as if it had finished. On the corpus of 2026-12-04 that gave 1,763 passed reasoning cells
against 1,672 under the published rule (graders as of 2026-12-06; all 91 cells are base attempts
that ran to their token cap). It now calls master_table.score_rows, i.e. scoring.score_cell with
the row passed to the grader - the same path as the page.
"""
import json
import os
import sys

BENCH = os.path.dirname(os.path.abspath(__file__))
if BENCH not in sys.path:
    sys.path.insert(0, BENCH)
import master_table as MT  # noqa: E402

MARK = {"cap": "~", "length": "|", "aborted": "!"}


def cell_text(tid, c):
    if c is None:
        return "%s:-" % tid
    if c["f"] >= 1:
        v = "P"
    elif c["f"] > 0:
        v = MT.fmt_num(round(c["f"], 2))
    else:
        v = "F"
    if c["f"] < 1:
        v += "".join(MARK[k] for k in (c.get("sk") or "").split("+") if k in MARK)
        if c["rt"]:
            v += "^"
    return "%s:%s(%d)" % (tid, v, round(c["tok"] or 0))


def main(argv):
    args = list(argv)
    code_dir = None
    if "--code-dir" in args:
        i = args.index("--code-dir")
        code_dir = os.path.abspath(args[i + 1])
        del args[i:i + 2]
        sys.path.insert(0, code_dir)
    if len(args) < 2:
        # This text is the usage message. The version it names is the one scoring.py carries: until
        # 2026-12-07 the docstring named the first version in words, and that was printed two versions later.
        sys.exit(__doc__.rstrip() + "\n\nScoring protocol in force: %s (scoring.PROTOCOL_VERSION).\n" % MT.scoring.PROTOCOL_VERSION)
    from grader_reason import grade_one
    with open(args[0], encoding="utf-8") as fh:
        tests = {t["id"]: t for t in json.load(fh)["tests"]}
    order = sorted(tests)
    mf = args[2] if len(args) > 2 else None
    path = os.path.abspath(args[1])
    try:
        cells, models, _ = MT.load_rows([os.path.basename(path)], os.path.dirname(path), tests)
    except MT.StudyDataError as e:
        sys.exit("FAILED: %s" % e)
    cells = {k: v for k, v in cells.items() if not mf or mf in k[0]}
    scored = MT.score_rows(tests, cells, MT.make_grade(grade_one))
    for m in sorted(scored):
        s = MT.summarize(scored[m], order)
        print("%-30s %5s/%d  %s" % (m.split("/")[-1], MT.fmt_num(s["passes"]), len(order),
                                    " ".join(cell_text(t, scored[m].get(t)) for t in order)))
    print("protocol %s: P/F is the BASE attempt; ^ = a larger-budget retry passes (not counted); "
          "~ | ! = the lost generation did not finish (token budget / engine length / engine abort)"
          % MT.scoring.PROTOCOL_VERSION)


if __name__ == "__main__":
    main(sys.argv[1:])
