# -*- coding: utf-8 -*-
"""GLOBAL normalisation pass over every stored TEXT and REASONING row (all models).

Why it existed: normalize_channel_rows.py is LOCAL-only and matches `model` EXACTLY, so each scp
from the GPU machine silently reverted it for every already-tabled model, and a bare/substring
model filter normalised nothing at all. This walks all rows model-agnostically instead.

NOT NEEDED FOR SCORES ANY MORE. Since 2026-10-01 grader_text.py and grader_reason.py call the same
response_norm.normalize() at grade time, so a published score does not depend on whether this was
run. It changes only what is stored, and it is lossy: the chain of thought is discarded (the
original file is kept as .bak_<stamp>). Do not treat it as a step before master_table.py.

CODING IS EXCLUDED AND REFUSED (results_new.jsonl and every other file with coding rows). A
measured pre/post diff on 2026-09-08 over all 4014 coding rows showed 7 REGRESSIONS against 4
gains - including Serenity-27B and huihui-qwen3.8-27b-ablit falling 32/32 -> 31/32, MiniCPM5-1B
8 -> 6 - because real code sometimes sits in the channel/think span this strips; a second
measurement on 2026-09-30 gave 13 against 3. Coding is graded on raw rows.
Until 2026-12-05 that exclusion was only this file's own FILES list, while the two sibling scripts
still listed results_new.jsonl. Now there is ONE default list (normalize_channel_rows.FILES) and a
guard that does not depend on it: a file with any row outside the text/reasoning tiers is refused,
nothing is written to any file, exit code 2. See normalize_channel_rows.py for the override flag
and for what it takes to use it.

Idempotent: a second run reports changed=0. Backs each touched file up as .bak_<stamp> and never
writes over a backup that exists. Only the changed rows differ in the rewritten file; the swap is
atomic; a file named twice is processed once; a file named with --file that does not exist stops
the run (all of that lives in normalize_channel_rows.py).
Usage: python normalize_sweep.py [--apply] [--file NAME ...]     (dry run unless --apply)
Exit code: 0 done or dry run, 2 refused - nothing written, 1 a write failed (see the output).
Regression test: selftest_normalize_guard.py
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# One list, one guard, one rewrite loop - all in normalize_channel_rows.py. FILES and normalize are
# imported only so that `from normalize_sweep import FILES` / `normalize` keep working.
from normalize_channel_rows import FILES, normalize, parse_args, run

def main(argv=None):
    a = parse_args(sys.argv[1:] if argv is None else argv, __doc__, with_model=False)
    return run(a.file, a.apply, a.allow_coding)

if __name__ == "__main__":
    sys.exit(main())
