"""Quick coding score of one model straight from a results file (diagnostic; the published table
comes from master_table.py).

Usage:  python quick_grade.py <model-name-or-substring> [results.jsonl ...]

With no results file the script reads the same files master_table.py does (RESULT_FILES below),
from the directory this script is in - so a model whose rows live in a legacy file (gemma4:12b)
is found, and the answer does not depend on the directory the command was started from. Until
2026-12-06 the default was the single file "results_new.jsonl" relative to the current directory.

Three things changed on 2026-12-05 (audit #12 and the protocol-v2 contract in scoring.py):

  * Test definitions are read from the SPLIT files - the same ones master_table.py grades with.
    This script used to read tests_all.json, a hand-maintained copy that had drifted on t12, so it
    reported 4 t12 failures the published table counts as passes.
  * A cell is scored by scoring.score_cell: the BASE attempt decides, a larger-budget retry is
    reported but not folded in. The old loop let the LAST row of a cell win, i.e. best-of-latest.
  * Rows are grouped by exact model name. The filter is still a substring, but when it matches
    several models each one is scored separately; the old loop merged all of them into one score
    (the last row of any matching model won each cell).

Second audit, 2026-12-06 (finding 7, suggestion 5):

  * The score is the SUM OF PASS FRACTIONS (scoring.score_cell()["frac"], the call
    master_table.py makes for a cell): a cell with several numbered samples counts as the
    fraction of them that pass, and the total is printed with decimals when it is not whole
    (30.67/32). Until then such a cell was rounded to passed / failed at one half.
    Speed is the median over all samples of a cell, not that of the first passing one.
    Where this matters: on the file of a sampled run given on the command line. The corpus
    files read by default held no row with a sample index on 2026-12-06, and master_table.py
    refuses such a row outright (the published tables are one generation per cell), so there
    the score is a whole number, here and in the table.
  * A failing line says when the lost generation did not finish by itself ("unfinished: the
    engine aborted the generation" for a row that holds text but a token count of 0 or none).
  * A cell that holds numbered samples next to un-numbered rows cannot be scored
    (scoring.MixedSamplesError): it is listed as an ERROR with the reason, left out of the score,
    and the exit code is 3.

Exit code: 0; 1 no row matches the filter; 2 usage; 3 at least one cell could not be scored.
"""
import sys, json, os

from grader import score_cell_cli, lost_text, fmt_score   # one cell = scoring.score_cell, as in master_table.py
from gen_tests_all import SPLIT_FILES

HERE = os.path.dirname(os.path.abspath(__file__))
TEST_FILES = SPLIT_FILES + ["tests_longctx.json"]   # the 32 standard cells; WTF tasks are graded elsewhere
# The corpus of the coding suite, in the order master_table.py reads it (master_table.RESFILES;
# selftest_coding_tests.py checks that the two lists are the same).
RESULT_FILES = ["results.jsonl", "results2.jsonl", "results3.jsonl", "results4.jsonl",
                "results5.jsonl", "results_lcpp.jsonl", "results_long.jsonl",
                "results_fill.jsonl", "results_lcpp_long.jsonl", "results_new.jsonl"]


def load_tests():
    tests = {}
    for tf in TEST_FILES:
        with open(os.path.join(HERE, tf), encoding="utf-8") as f:
            for t in json.load(f)["tests"]:
                tests[t["id"]] = t
    return tests


def main(argv, root=HERE):
    """`root`: the directory the default result files are read from (the selftest passes a temp copy)."""
    if not argv:
        print(__doc__)
        return 2
    model_filter = argv[0]
    if len(argv) > 1:
        resfiles = argv[1:]
    else:
        resfiles = [p for p in (os.path.join(root, name) for name in RESULT_FILES) if os.path.exists(p)]
    tests = load_tests()

    cells = {}                       # model -> test_id -> rows in file order (files in the order given)
    for resfile in resfiles:
        with open(resfile, encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                model = r.get("model") or ""
                if model_filter in model and r.get("test_id") in tests:
                    cells.setdefault(model, {}).setdefault(r["test_id"], []).append(r)

    if not cells:
        print(f"{model_filter}: no rows in {', '.join(os.path.basename(p) for p in resfiles) or 'any results file'}")
        return 1
    unscored = 0
    for model, by_test in cells.items():
        total, toks, lost, errors = 0.0, [], [], []
        for tid, test in tests.items():
            if tid not in by_test:
                continue
            s, problem = score_cell_cli(test, by_test[tid])
            if problem:
                errors.append((tid, problem))        # numbered samples next to un-numbered rows: no score
                continue
            if s is None:
                continue             # retry rows only: the base test was never run
            total += s["frac"]       # the pass fraction of the cell (scoring.score_cell)
            if s["frac"] < 1:
                note = "  [passes on a larger-budget retry - not counted]" if s["retry"] else ""
                lost.append(("FAIL" if s["frac"] <= 0 else "PART", tid, lost_text(s)[:200] + note))
            if s["tok_s"]:
                toks.append(s["tok_s"])
        avg = sum(toks) / len(toks) if toks else 0
        flag = f"  [{len(errors)} cell(s) NOT scored - see ERROR]" if errors else ""
        print(f"{model}: {fmt_score(total)}/{len(tests)}  ({len(by_test)} present)  avg {avg:.1f} tok/s{flag}")
        for word, tid, text in lost:
            print(f"  {word} {tid}: {text}")
        for tid, problem in errors:
            print(f"  ERROR {tid}: not scored - {problem}")
        unscored += len(errors)
    return 3 if unscored else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
