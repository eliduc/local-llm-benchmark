"""Global normalisation pass over the stored TEXT and REASONING rows of every model, with a
per-model report. Same pass as normalize_sweep.py; this one also prints the most affected models.

What it does: rewrites `response` to response_norm.normalize(response) (final channel, reasoning
stripped) in results_reason3.jsonl and results_text.jsonl. Idempotent: a second run changes 0 rows.

NOT NEEDED FOR SCORES, and NOT a step before master_table.py. The earlier text of this docstring
said "run it right before master_table.py / build_combined.py". That was wrong twice over:
master_table.py grades the CODING corpus, which must never be normalised, and since 2026-10-01
the text and reasoning graders apply normalize() themselves at grade time. What this pass changes
is only what is stored, and it is lossy (the chain of thought is discarded; the original file is
kept as .bak_<stamp>). Every scp of a results file from the GPU box brings the raw rows back.

CODING ROWS ARE REFUSED. Until 2026-12-05 this script imported a file list that still contained
results_new.jsonl, so one `--apply` would have rewritten 4151 of its 7210 rows (136 models
substantively; 3823 rows losing more than a tenth of their text) - audit 2026-12-05, #18. The list
now holds text and reasoning only, and the shared guard in normalize_channel_rows.py refuses any
file containing rows of another tier, whatever it is called: nothing is written and the exit code
is 2. See that module's docstring for the measurements and for the override flag.

Files are looked up next to this script, not in the current directory (they used to be opened by
bare name, so a run from the project root would have rewritten the stale copies lying there).
A file named with --file that does not exist stops the run. How a file is written - only the
changed rows differ, the swap is atomic, an existing backup is never overwritten, a file named
twice is processed once - is described in normalize_channel_rows.py, where that code lives.

Usage: python normalize_all.py [--apply] [--file NAME ...]     (dry run unless --apply)
Exit code: 0 done or dry run, 2 refused - nothing written, 1 a write failed (see the output).
Regression test: selftest_normalize_guard.py
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# The file list, the guard and the rewrite loop live in ONE place. This script used to carry its
# own copy of the loop and borrow the list; that is how the list came to include coding here.
# FILES and normalize are imported only so that `from normalize_all import FILES` keeps working.
from normalize_channel_rows import FILES, normalize, parse_args, run

def main(argv=None):
    a = parse_args(sys.argv[1:] if argv is None else argv, __doc__, with_model=False)
    return run(a.file, a.apply, a.allow_coding, per_model_report=True)

if __name__ == "__main__":
    sys.exit(main())
