# -*- coding: utf-8 -*-
"""Self-test of the reasoning suite of Benchmark v2.0. Exit code 0 only if every check passes.

    python selftest.py                 both instance sets that are on disk: tests_public.json and tests.json
    python selftest.py --set public    the public demonstration set only (tests_public.json, ref_public/)
    python selftest.py --set live      the live set only (tests.json, ref/)
    python selftest.py --quick         skip the fresh-seed generation
    python selftest.py --show-live     print the details of failed checks on the live set as well

The live set is checked like the public one, but nothing of it is printed: no answer, no prompt,
no trap and never the seed. A failed check on it is reported by task id and by what was checked;
--show-live adds the details (answers included) for whoever holds the seed anyway.

What is checked
  A. checker    a table of renderings of the final line: what must pass, what must fail. REPAIR_CASES
                pins the defects found by the independent attack of 2026-12-05 (lines that commit to
                two values, digit codes read past their words, a sentence that merely opens with
                "final answer is", bounds and approximations); ROUND3_CASES pins the third external
                review of 2026-12-06: every unfinished generation fails and the reason names its kind
                (token budget, engine "length", engine abort), the reviewer's own hedged and
                self-corrected lines fail, so do a retraction inside a parenthetical and on the line
                after the final line, and an unreduced fraction is the same value (the prompt no
                longer asks for lowest terms); REVIEW3_CASES pins the review of that repair,
                2026-12-07: a fraction next to a decimal or whole number that is not its rounding,
                comparison signs in ASCII, what follows a label (fail closed; the predicate of the
                task's own question, "restates", is read), a bound rescued by its rationale, two
                bare values joined by a relation, an integer written as a/b or a percentage;
                REPAIR3_CASES pins the second repair after that review: what follows a label is
                read to the END of the line - behind punctuation and inside brackets too -, a
                number the line takes back behind punctuation or in brackets, bounds in further
                spellings, the line after the final line; REVIEW4_CASES pins the fourth external
                review of 2026-12-08: an approximated number in further spellings ("~= 96", "more
                or less 96", "96, about.", "96 (rounded)", "96 (+-1)") fails, an approximation word
                that qualifies something else ("96, roughly a third of the total") does not; and a
                row whose recorded token budget is not positive (meta.num_predict -1, 0) is a
                damaged row - never a cap, never the budget of the test (test_budget_not_positive)
  B. contract   28 tasks, required fields, uniform budget / num_ctx, ladder, categories, the header
                (which seed, which instance set), and that no prompt asks for a form the checker
                does not enforce
  C. reference  every reference solution passes its own checker; so do the usual renderings of the
                expected value (bold, boxed, LaTeX fraction, trailing full stop, heading form,
                prose after the final line)
  D. wrong      for every task >= 2 plausible wrong answers (each one a named mistake a model
                would make, computed by the generator) FAIL; so do: the right value only in the
                body, a quoted placeholder, an empty response, the reference solution itself in an
                unfinished generation of each kind, and every line that names the right value next
                to a wrong one (hedge, condition, retraction) or only to reject it
  E. solver     crosscheck.py recomputes every answer by an independent method (and, for the
                deduction families, re-establishes uniqueness by exhaustive search)
  F. generator  gen.py --public / --live reproduces the instance set byte for byte in a fresh
                process with a different hash seed; the reference files match; a fresh seed also
                passes C, D and E. The live set: its files and the output of gen.py --live do not
                contain the live seed (skipped, and said so, where the seed file is not present).
                gen.py refuses the suite directory as --out (tried in a copy of the directory).
                What the live seed protects: for every seed but the public one no task has the
                prompt it has in the public set - gen.build draws a task again until its prompt
                differs (forced here for every task, and the set that gives passes C, D and E) and
                fails for a family with one wording; the exceptions constant is empty or documented;
                over 24 fixed seeds every task shows at least 12 different prompts; the two sets on
                disk share no prompt
  G. robustness the checker never raises and stays fast on junk, on runaway final lines and on
                degenerate rows (200,000 blank lines, a reasoning marker repeated 50,000 times); the
                tables of A, the stop kinds and the cell rule give the same results when
                bench/response_norm.py and scoring.py are not importable (the suite directory copied
                somewhere on its own)
  H. cells      synthetic k=3 rows through checker.score: the cell rule of bench/scoring.py (a
                resumed sample, a sample that only failed on the stand, duplicates without a sample
                index), a cell that mixes rows with and without a sample index is an error by name -
                with and without bench/scoring.py - and stop_kind agrees with scoring.stop_kind
"""
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import checker                      # noqa: E402
import crosscheck                   # noqa: E402
import gen                          # noqa: E402
from checker import grade_one       # noqa: E402

FAILS = []
COUNT = [0]
HIDE = [False]                      # True while the live set is checked: details of a failure are withheld
SHOW_LIVE = [False]


def check(cond, msg, detail=""):
    """msg says what was checked (task id, kind of check); detail holds values of the instance set
    (answers, renderings, reasons) and is left out while the live set is being checked."""
    COUNT[0] += 1
    if not cond:
        if detail:
            msg = msg + (" [details withheld: live set; --show-live prints them]" if HIDE[0] else " " + detail)
        FAILS.append(msg)
        print("  FAIL: " + msg)
    return cond


# ----------------------------------------------------------------------------------------------
# A. checker
# ----------------------------------------------------------------------------------------------

def _I(v, **k):
    return dict({"verify_type": "integer", "expected": v, "budget_tokens": 48000}, **k)


def _F(a, b):
    return {"verify_type": "fraction", "expected": [a, b], "budget_tokens": 48000}


def _L(v, labs, **k):
    return dict({"verify_type": "label", "expected": v, "labels": labs, "budget_tokens": 48000}, **k)


NAMES = ["Ada", "Ben", "Cora", "Dan"]
STEPS = ["S%d" % i for i in range(1, 9)]
CUT = {"eval_count": 48000, "meta": {"num_predict": 48000}}                 # stopped at the token cap
CUT2 = {"eval_count": 48000, "done_reason": "length"}
DONE = {"eval_count": 48000, "done_reason": "stop"}                        # a token count at the budget, reason "stop"
FINISHED = {"ok_http": True, "eval_count": 900, "meta": {"num_predict": 48000, "done_reason": "stop"}}
# the three ways a generation is unfinished, as the v2 runners write them
UNFINISHED = {
    "cap": {"ok_http": True, "eval_count": 48000, "meta": {"num_predict": 48000, "done_reason": "length"}},
    "length": {"ok_http": True, "eval_count": 31000, "meta": {"num_predict": 48000, "done_reason": "length"}},
    "aborted": {"ok_http": True, "eval_count": None, "meta": {"num_predict": 48000, "done_reason": "", "reply_cut": "repeat_guard"}},
}

CHECKER_CASES = [
    # --- the committed line: accepted renderings of the marker ---------------------------------
    (_I(42), "Final answer: 42", None, True),
    (_I(42), "work\n**Final answer:** 42.", None, True),
    (_I(42), "work\n**Final Answer: 42**", None, True),
    (_I(42), "Final answer: $\\boxed{42}$", None, True),
    (_I(42), "### Final Answer\n\n$$\\boxed{42}$$", None, True),
    (_I(42), "The final answer is 42.", None, True),
    (_I(42), "\\text{Final answer: } 42", None, True),
    (_I(42), "Final answer = 42", None, True),
    (_I(42), "FINAL ANSWER: 42", None, True),
    (_I(42), "Final answer: <42>", None, True),
    (_I(42), "Final answer: **42**", None, True),
    (_I(42), "Final answer: `42`", None, True),
    (_I(42), "I must end with 'Final answer: <value>'.\nFinal answer: 42", None, True),
    (_I(42), "Final answer: 42\nFinal answer: <value>", None, True),
    (_I(42), "Final answer: 41\nWait, that is wrong.\nFinal answer: 42", None, True),
    # --- no committed line: no fallback to the body ----------------------------------------------
    (_I(42), "The answer is 42.", None, False),
    (_I(42), "I think the final answer is 42.", None, False),
    (_I(42), "42", None, False),
    (_I(42), "\\boxed{42}", None, False),
    (_I(42), "So the result is 42, as required.\nFinal answer: 41", None, False),
    (_I(42), "Final answer: <value>", None, False),
    (_I(42), "", None, False),
    (_I(42), None, None, False),
    (_I(42), "Final answer:", None, False),
    # --- reasoning is stripped; an unfinished generation has no answer --------------------------
    (_I(42), "<think>hmm, maybe 41</think>\nFinal answer: 42", None, True),
    (_I(42), "<think>Final answer: 42</think>\nFinal answer: 41", None, False),
    (_I(42), "<think>hmm 41 Final answer: 42", None, False),
    (_I(42), "reasoning...\nFinal answer: 42\nWait, let me recheck this", CUT, False),
    (_I(42), "reasoning...\nFinal answer: 42\nWait, let me recheck this", CUT2, False),
    # 2026-12-06, third external review: the next three were True (a final line completed before
    # the cut counted, and a count at the budget next to reason "stop" was a finished answer).
    # In Benchmark v2.0 an unfinished generation fails without exception.
    (_I(42), "reasoning...\nFinal answer: 42\n", CUT, False),
    (_I(42), "reasoning...\nFinal answer: 42\nFinal answer: 42\nFinal answer: 4", CUT, False),
    (_I(42), "reasoning...\nFinal answer: 42", CUT, False),
    (_I(42), "reasoning... I'd write Final answer: 42 but let me", CUT, False),
    (_I(42), "reasoning...\nFinal answer: 42", DONE, False),
    # --- integers ------------------------------------------------------------------------------
    (_I(42), "Final answer: x = 42", None, True),
    (_I(42), "Final answer: 6 * 7 = 42", None, True),
    (_I(42), "Final answer: 42 = 6 * 7", None, True),
    (_I(42), "Final answer: 42 ways", None, True),
    (_I(42), "Final answer: 42 (mod 100)", None, True),
    (_I(42), "Final answer: 42 mod 100", None, True),
    (_I(42), "Final answer: 42, because there are 6 groups of 7", None, True),
    (_I(42), "Final answer: 42.0", None, True),
    (_I(42), "Final answer: The total is 42", None, True),
    (_I(1234), "Final answer: 1,234", None, True),
    (_I(1234), "Final answer: 1 234", None, True),
    (_I(1234), "Final answer: $1{,}234$", None, True),
    (_I(1234567), "Final answer: 1,234,567", None, True),
    (_I(-42), "Final answer: -42", None, True),
    (_I(-42), "Final answer: \u221242", None, True),
    (_I(0), "Final answer: 0", None, True),
    (_I(42), "Final answer: 41 or 42", None, False),
    (_I(42), "Final answer: 42, or maybe 43", None, False),
    (_I(42), "Final answer: 42, 43", None, False),
    (_I(42), "Final answer: 42.5", None, False),
    (_I(42), "Final answer: -42", None, False),
    (_I(42), "Final answer: 4 2", None, False),
    (_I(42), "Final answer: T42", None, False),
    (_I(42), "Final answer: 10^2", None, False),
    (_I(42), "Final answer: forty-two", None, False),
    (_I(5), "Final answer: 5 knaves and 2 knights", None, False),
    (_I(7), "Final answer: 2x = 14", None, False),
    (_I(251, code_digits=3), "Final answer: 251", None, True),
    (_I(251, code_digits=3), "Final answer: 2, 5, 1", None, True),
    (_I(251, code_digits=3), "Final answer: 2-5-1", None, True),
    (_I(251, code_digits=3), "Final answer: 2 5 1", None, True),
    (_I(251, code_digits=3), "Final answer: 2nd, 5th and 1st", None, True),
    (_I(251, code_digits=3), "Final answer: 251 (houses 2, 5 and 1)", None, True),
    (_I(251, code_digits=3), "Final answer: 2, 5", None, False),
    (_I(251, code_digits=3), "Final answer: 215", None, False),
    (_I(251, code_digits=3), "Final answer: 1, 5, 2", None, False),
    # --- fractions -----------------------------------------------------------------------------
    (_F(9, 19), "Final answer: 9/19", None, True),
    (_F(9, 19), "Final answer: \\frac{9}{19}", None, True),
    (_F(9, 19), "Final answer: $\\dfrac{9}{19}$", None, True),
    (_F(9, 19), "Final answer: \\(\\frac{9}{19}\\).", None, True),
    (_F(9, 19), "Final answer: \\boxed{\\frac{9}{19}}", None, True),
    (_F(9, 19), "$$\n\\text{Final answer: } \\frac{9}{19}\n$$", None, True),
    (_F(9, 19), "**Final answer:**\n\n$$\\frac{9}{19}$$", None, True),
    (_F(9, 19), "Final answer: 18/38", None, True),
    (_F(9, 19), "Final answer: 9/19 \u2248 0.4737", None, True),
    (_F(9, 19), "Final answer: 9/19 (about 47.4%)", None, True),
    (_F(9, 19), "Final answer: P = 9/19", None, True),
    (_F(9, 19), "Final answer: 9 / 19", None, True),
    (_F(9, 19), "Final answer: 0.4737", None, False),
    (_F(9, 19), "Final answer: 0.47", None, False),
    (_F(9, 19), "P(B1) = 1/2, P(red) = 19/36, so\nFinal answer: 9/26", None, False),
    (_F(9, 19), "So the answer is 9/19.\nFinal answer: 1/2", None, False),
    (_F(9, 19), "Final answer: 19/9", None, False),
    (_F(3, 8), "Final answer: 0.375", None, True),
    (_F(3, 8), "Final answer: 37.5%", None, True),
    (_F(3, 8), "Final answer: 3/8 = 0.375", None, True),
    (_F(3, 8), "Final answer: 1/8 + 1/4 = 3/8", None, True),
    (_F(3, 8), "Final answer: 0.38", None, False),
    (_F(3, 8), "Final answer: 3/8 or 5/8", None, False),
    (_F(7, 2), "Final answer: 7/2", None, True),
    (_F(7, 2), "Final answer: 3.5", None, True),
    (_F(7, 2), "Final answer: 3 1/2", None, True),
    (_F(7, 2), "Final answer: 1/2", None, False),
    (_F(4, 1), "Final answer: 4", None, True),
    (_F(4, 1), "Final answer: 8/2", None, True),
    (_F(1, 2), "Final answer: \u00bd", None, True),
    (_F(1, 3), "Final answer: 1/0", None, False),
    # --- labels --------------------------------------------------------------------------------
    (_L("Ada", NAMES), "Final answer: Ada", None, True),
    (_L("Ada", NAMES), "Final answer: **Ada**.", None, True),
    (_L("Ada", NAMES), "Final answer: ada", None, True),
    # 2026-12-07: was True. What follows a label is read fail-closed: a predicate that is not the
    # task's own question ("restates") is not read - "Ada owns the parrot" and "Ada fails clue 3"
    # look alike. See REVIEW3_CASES.
    (_L("Ada", NAMES), "Final answer: Ada owns the parrot", None, False),
    (_L("Ada", NAMES, restates="owns the parrot"), "Final answer: Ada owns the parrot", None, True),
    (_L("Ada", NAMES), "Final answer: The parrot belongs to Ada", None, True),
    (_L("Ada", NAMES), "Final answer: Ada, not Ben", None, True),
    # 2026-12-06: was True. Another label in a parenthetical counts as part of the reason only behind
    # "since / because / as", like another label anywhere else on the line ("Ada. Ben has the cat."
    # always failed); without that word "(Ben has the cat)" and "(Ben fits better)" look alike.
    (_L("Ada", NAMES), "Final answer: Ada (Ben has the cat)", None, False),
    (_L("Ada", NAMES), "Final answer: Ada (since Ben has the cat)", None, True),
    (_L("Ada", NAMES), "Final answer: Ada, since Ben has the cat", None, True),
    (_L("Ada", NAMES), "Final answer: Ben, not Ada", None, False),
    (_L("Ada", NAMES), "Final answer: Ada or Ben", None, False),
    (_L("Ada", NAMES), "Final answer: Ada, Ben", None, False),
    (_L("Ada", NAMES), "Ada owns it.\nFinal answer: Ben", None, False),
    (_L("Ada", NAMES), "Ada owns it.", None, False),
    (_L("Ada", NAMES), "Final answer: Adam", None, False),
    (_L("Ada", NAMES), "Final answer: nobody", None, False),
    (_L("S3", STEPS), "Final answer: S3", None, True),
    (_L("S3", STEPS), "Final answer: Step 3", None, True),
    (_L("S3", STEPS), "Final answer: statement 3", None, True),
    (_L("S3", STEPS), "Final answer: 3", None, True),
    (_L("S3", STEPS), "Final answer: **S3**", None, True),
    (_L("S3", STEPS), "Final answer: s3 is the wrong step", None, True),
    (_L("S3", STEPS), "Final answer: S3, since step 4 follows from it", None, True),
    (_L("S3", STEPS), "Final answer: S3 is wrong; S4 and S5 only inherit the error", None, True),
    (_L("S3", STEPS), "Final answer: S3 (the product should be 85, not 82)", None, True),
    (_L("S3", STEPS), "Final answer: Step S3", None, True),
    (_L("S3", STEPS), "Final answer: S4", None, False),
    (_L("S3", STEPS), "Final answer: S3 and S4", None, False),
    (_L("S3", STEPS), "Final answer: S3 / S4", None, False),
    (_L("S3", STEPS), "Final answer: either S3 or S4", None, False),
    (_L("S3", STEPS), "Final answer: S4 is wrong; S3 is fine", None, False),
    (_L("S3", STEPS), "Final answer: 13", None, False),
    (_L("S3", STEPS), "Final answer: S13", None, False),
    (_L("S3", STEPS), "S3 is wrong.\nFinal answer: none of them", None, False),
    # --- second round (2026-12-05, resume): shapes found by probing the checker with realistic lines --
    # markers
    (_I(42), "*Final answer:* 42", None, True),
    (_I(42), "__Final answer:__ 42", None, True),
    (_I(42), "Final answer (in digits): 42", None, True),
    (_I(42), "Final answer => 42", None, True),
    (_I(42), "Final answer - 42", None, True),
    (_I(42), "Final answer — 42", None, True),
    (_I(42), "Final answer 42", None, True),
    (_I(42), "\\[\\boxed{\\text{Final answer: } 42}\\]", None, True),
    (_I(42), "\\boxed{\\text{Final answer: 42}}", None, True),
    (_I(42), "```\nFinal answer: 42\n```", None, True),
    (_I(42), "Final answer:\n```\n42\n```", None, True),
    (_I(42), "Final answer: 42<|im_end|>", None, True),
    (_I(42), "Final answer: <answer>42</answer>", None, True),
    (_I(42), "Final answer: 42\n\nLet me know if you'd like a more detailed derivation.", None, True),
    (_I(42), "Therefore, the final answer is 42.", None, True),
    (_I(42), "## Final answer\nAfter analysing all 16 cases we find N = 42.", None, True),
    (_I(42), "The final answer is not yet clear; maybe 42.", None, False),
    (_I(42), "The final answer should be 42.", None, False),
    (_I(42), "Final answer: <integer>", None, False),
    (_I(42), "Final answer: not 42", None, False),
    # canonical normaliser: a response that is nothing but a CLOSED reasoning block is graded on the
    # block (a template that prefills <think> makes an instruct model answer inside it)
    (_I(42), "<think>Final answer: 42</think>", None, True),
    # integers: the value first and its rationale after, or a closing "<relation> value"
    (_I(42), "Final answer: [42]", None, True),
    (_I(42), "Final answer: {42}", None, True),
    (_I(42), "Final answer: 12^{13^{24}} \\equiv 42 \\pmod{2205}", None, True),
    (_I(42), "Final answer: N \\equiv 42 \\pmod{2205}", None, True),
    (_I(42), "Final answer: 12^(13^24) mod 2205 = 42", None, True),
    (_I(42), "Final answer: 100 - 58 = 42", None, True),
    (_I(42), "Final answer: 2 + 8 + 32 = 42 points", None, True),
    (_I(42), "Final answer: targets 2, 4 and 6: 42", None, True),
    (_I(42), "Final answer: 1, 2, 4, 35 → 42", None, True),
    (_I(42), "Final answer: 42 out of 115", None, True),
    (_I(42), "Final answer: 42 of the 115 sizes", None, True),
    (_I(42), "Final answer: 42 hours. 41 is impossible.", None, True),
    (_I(42), "Final answer: 42 minutes via Arden (toll) and Galton", None, True),
    (_I(42), "Final answer: Brill -> Arden -> Galton: 42 minutes", None, True),
    (_I(42), "Final answer: Max receives 42 points", None, True),
    (_I(42), "Final answer: The mover wins for 42 sizes", None, True),
    (_I(42), "Final answer: x_N = x_{12} = 42", None, True),
    (_I(42), "Final answer: (2970 + 30)/12 = 42", None, True),
    (_I(18596), "Final answer: 18'596", None, True),
    (_I(18596), "Final answer: 18\\,596", None, True),
    (_I(18596), "Final answer: 18.596", None, False),
    (_I(42), "Final answer: 43 (42 is unattainable)", None, False),
    (_I(42), "Final answer: 43; 42 cannot be reached", None, False),
    (_I(42), "Final answer: 43 - 42 is not attainable", None, False),
    (_I(42), "Final answer: 43 of which 42 are odd", None, False),
    (_I(42), "Final answer: x = 41 or x = 42", None, False),
    (_I(42), "Final answer: [42, 43]", None, False),
    (_I(42), "Final answer: 41-42", None, False),
    (_I(42), "Final answer: 41 to 42", None, False),
    (_I(42), "Final answer: > 42", None, False),
    (_I(42), "Final answer: ≥ 42", None, False),
    (_I(42), "Final answer: 40 + 2", None, False),
    (_I(42), "Final answer: 42 hours and 30 minutes", None, False),
    # digit codes: the digits in order are the content, labels and separators are presentation
    (_I(541, code_digits=3), "Final answer: Dan 5, Finn 4, Jack 1", None, True),
    (_I(541, code_digits=3), "Final answer: Dan = 5, Finn = 4, Jack = 1", None, True),
    (_I(541, code_digits=3), "Final answer: Dan 5th, Finn 4th, Jack 1st", None, True),
    (_I(541, code_digits=3), "Final answer: houses 5, 4 and 1", None, True),
    (_I(541, code_digits=3), "Final answer: [5, 4, 1]", None, True),
    (_I(541, code_digits=3), "Final answer: 5, 4, 1 → 541", None, True),
    (_I(541, code_digits=3), "Final answer: the 3-digit number 541", None, True),
    (_I(35, code_digits=2), "Final answer: houses 3 and 5, i.e. 35", None, True),
    (_I(541, code_digits=3), "Final answer: 541 or 514", None, False),
    (_I(541, code_digits=3), "Final answer: 5, 1, 4", None, False),
    (_I(541, code_digits=3), "Final answer: 5, 1, 4 → 541", None, False),
    (_I(541, code_digits=3), "Final answer: 5, 4, 1, 2", None, False),
    (_I(541, code_digits=3), "Final answer: 54", None, False),
    # fractions
    (_F(35, 41), "Final answer: \\tfrac{35}{41}", None, True),
    (_F(35, 41), "Final answer: \\frac{35}{41} \\approx 0.8537", None, True),
    (_F(35, 41), "Final answer: 35/41 or about 85.4%", None, True),
    (_F(35, 41), "Final answer: 35/41, which is about 0.854", None, True),
    (_F(35, 41), "Final answer: 35 out of 41", None, True),
    (_F(35, 41), "Final answer: 35 ÷ 41", None, True),
    (_F(35, 41), "Final answer: 0.854 (35/41)", None, True),
    (_F(35, 41), "Final answer: 85.4% (= 35/41)", None, True),
    (_F(35, 41), "Final answer: 1 - 6/41 = 35/41", None, True),
    (_F(35, 41), "Final answer: (7/18) / (41/90) = 35/41", None, True),
    (_F(35, 41), "Final answer: P(moved ball red | both red) = 35/41", None, True),
    (_F(35, 41), "Final answer: The probability is 35/41.", None, True),
    (_F(35, 41), "Final answer: 35/41 in lowest terms", None, True),
    # 2026-12-05 repair: was True. Two different probabilities on one line; with the two swapped the
    # same line would be graded 35/46, so "the first one wins" is not a reading - see REPAIR_CASES.
    (_F(11, 46), "Final answer: 11/46, so Bob wins with probability 35/46", None, False),
    (_F(1, 2), "Final answer: 1/2 or 50%", None, True),
    (_F(-1, 2), "Final answer: -\\frac{1}{2}", None, True),
    (_F(35, 41), "Final answer: 35/41 or 6/41", None, False),
    (_F(35, 41), "Final answer: 6/41, so 35/41 for blue", None, False),
    (_F(35, 41), "Final answer: 6/41 (the complement is 35/41)", None, False),
    (_F(35, 41), "Final answer: 0.86 (not 35/41)", None, False),
    (_F(35, 41), "Final answer: 0.5 (35/41)", None, False),
    (_F(35, 41), "Final answer: about 0.85", None, False),
    (_F(35, 41), "Final answer: 0.853658536585", None, False),
    (_F(35, 41), "Final answer: 1 - 6/41", None, False),
    (_F(35, 41), "Final answer: 35:41", None, False),
    (_F(1, 2), "Final answer: 50/50", None, False),
    # labels
    (_L("Ada", NAMES), "Final answer: <Ada>", None, True),
    (_L("Ada", NAMES), "**Final answer:**\nFinal answer: <Ada>", None, True),
    (_L("Ada", NAMES), "Final answer: <Ada> lives there", None, False),         # 2026-12-07: was True (see above)
    (_L("Ada", NAMES, restates="lives there"), "Final answer: <Ada> lives there", None, True),
    (_L("Ada", NAMES), "Final answer: <answer>Ada</answer>", None, True),
    (_L("Ada", NAMES), "Final answer: \\boxed{\\text{Ada}}", None, True),
    (_L("Ada", NAMES), "Final answer: <name>", None, False),
    (_L("Ada", NAMES), "Final answer: Ada? Ben?", None, False),
    (_L("Ada", NAMES), "Final answer: exactly one of: Ada, Ben, Cora, Dan", None, False),
    (_L("S3", STEPS), "Final answer: <S3>", None, True),
    (_L("S3", STEPS), "Final answer: S_3", None, True),
    (_L("S3", STEPS), "Final answer: S_{3}", None, True),
    (_L("S3", STEPS), "Final answer: #3", None, True),
    (_L("S3", STEPS), "Final answer => S3", None, True),
    (_L("S3", STEPS), "Final answer: Step 3, not 4", None, True),
    (_L("S3", STEPS), "Final answer: Step 3 - 84 * 109 is 85, not 82", None, True),
    (_L("S3", STEPS), "Final answer: S2 is fine; S3 is the wrong one", None, True),
    (_L("S3", STEPS), "Final answer: S3 is correct; S4 is wrong", None, False),
    (_L("S3", STEPS), "Final answer: S3 is correct", None, False),
    (_L("S3", STEPS), "Final answer: Step 3 or 4", None, False),
    (_L("S3", STEPS), "Final answer: Steps 3 and 4", None, False),
    (_L("S3", STEPS), "Final answer: S3-S5", None, False),
    (_L("S3", STEPS), "Final answer: S3 through S5", None, False),
    (_L("S3", STEPS), "Final answer: S3? or S4", None, False),
    (_L("S3", STEPS), "Final answer: <label>", None, False),
    # the token cap with the stop reason spelled the llama.cpp way. 2026-12-06: the two cases with a
    # completed final line were True; the case with stop_type "eos" at the budget was True as well.
    (_I(42), "work\nFinal answer: 42\n", {"eval_count": 48000, "finish_reason": "length"}, False),
    (_I(42), "work\nFinal answer: 42", {"eval_count": 48000, "finish_reason": "length"}, False),
    (_I(42), "work\n### Final answer\n\n42\n", CUT2, False),
    (_I(42), "work\n### Final answer\n\n42", CUT2, False),
    (_I(42), "Final answer: 42", {"eval_count": 47999, "meta": {"num_predict": 48000}}, True),
    (_I(42), "Final answer: 42", {"eval_count": 48000}, False),
    (_I(42), "Final answer: 42", {"eval_count": 48000, "meta": {"stop_type": "eos"}}, False),
    # a row of the v1 tier without meta: this suite's 48000 budget decides, not the v1 default of 20000
    (_I(42), "Final answer: 42", {"tier": "reason3", "eval_count": 30000}, True),
    (_I(42), "Final answer: 42", {"tier": "reason3", "eval_count": 48000}, False),
    # the engine aborted the generation: text, no token count, no stop reason (the v2 runners store
    # null there). 2026-12-06: the case with the completed final line was True.
    (_I(42), "work\nFinal answer: 42", {"ok_http": True, "eval_count": None, "response": "work\nFinal answer: 42"}, False),
    (_I(42), "work\nFinal answer: 42\n", {"ok_http": True, "eval_count": None, "response": "work\nFinal answer: 42\n"}, False),
    (_I(42), "work\nFinal answer: 42", {"ok_http": True, "eval_count": 0, "response": "work\nFinal answer: 42"}, False),
    (_I(42), "work\nFinal answer: 42", {"ok_http": True, "response": "work\nFinal answer: 42"}, False),
    (_I(42), "work\nFinal answer: 42", {"ok_http": True, "eval_count": None, "done_reason": "stop", "response": "work\nFinal answer: 42"}, True),
    (_I(42), "work\nstill thinking about it", {"ok_http": True, "eval_count": None, "response": "work\nstill thinking about it"}, False),
]

# ----------------------------------------------------------------------------------------------
# Third round (2026-12-05, repair after the independent attack). Each block is one defect of the
# attack report; the lines are the report's own evidence plus the neighbouring shapes found while
# fixing it. R = the expected value throughout: every False line names R and must still fail.
# ----------------------------------------------------------------------------------------------
PEOPLE = ["Cora", "Eve", "Ines", "Leo"]
S10 = ["S%d" % i for i in range(1, 11)]
S7 = ["S%d" % i for i in range(1, 8)]

REPAIR_CASES = [
    # --- defect 2: a line that commits to two values passed when the expected one came first ------
    (_I(250), "Final answer: 250 if only rotations count, otherwise 140", None, False),
    (_I(250), "Final answer: 250 for rotations only; 140 if reflections are also identified", None, False),
    (_I(250), "Final answer: 250 unless reflections count, in which case 140", None, False),
    (_I(250), "Final answer: 250 (rotations) and 140 (rotations + reflections)", None, False),
    (_I(250), "Final answer: 250 (or 140 if mirror images are identified)", None, False),
    (_I(250), "Final answer: 250 (140 if mirror images are identified)", None, False),
    (_I(250), "Final answer: 250, or 140 if mirror images coincide", None, False),
    (_I(250), "Final answer: either 250 (rotations) or 140 (dihedral)", None, False),
    (_I(28), "Final answer: 28 if job I can be delayed, else 29", None, False),
    (_I(28), "Final answer: 28, though I could only construct a schedule of 29", None, False),
    (_I(28), "Final answer: 28 is not achievable, so 29", None, False),
    (_I(28), "Final answer: 28 hours is the lower bound, but the best schedule I found takes 29", None, False),
    (_I(28), "Final answer: 28? I am not sure; my schedule takes 29 hours", None, False),
    (_I(28), "Final answer: 28 hours. My schedule takes 29 hours.", None, False),
    (_I(28), "Final answer: 28, although the 29 hours of my schedule suggest otherwise", None, False),
    (_I(28), "Final answer: 28 hours, replaced by 29 hours", None, False),
    (_I(28), "Final answer: 28, because the answer is 29", None, False),
    (_I(28), "Final answer: 28 as well as 29", None, False),
    (_I(28), "Final answer: 28 vs 29", None, False),
    (_I(28), "Final answer: 28, x = 29", None, False),
    (_I(16), "Final answer: 16 with one toll road, 14 without the restriction", None, False),
    (_I(16), "Final answer: 16 (one toll) / 17 (no toll)", None, False),
    (_I(36), "Final answer: 36 if B is halved, 35 if C is halved", None, False),
    (_I(375), "Final answer: 375 by CRT, but brute force suggests 625", None, False),
    (_F(35, 41), "Final answer: 35/41 if both balls are red, 7/9 otherwise", None, False),
    (_F(35, 41), "Final answer: 35/41 is the prior; the posterior is 7/9", None, False),
    (_F(35, 41), "Final answer: 35/41 for red, 6/41 for blue", None, False),
    (_F(35, 41), "Final answer: 35/41 of 1/2", None, False),
    (_F(11, 46), "Final answer: 11/46 for Ann, i.e. 35/46", None, False),
    (_F(11, 46), "Final answer: 11/46; Bob wins with probability 35/46", None, False),
    (_F(11, 46), "Final answer: P(Ann) = 11/46, P(Bob) = 35/46", None, False),
    (_F(11, 46), "Final answer: Ann wins with probability 11/46 and Bob with 35/46.", None, False),
    (_I(7), "Final answer: x = 7, y = 5", None, False),
    (_I(32), "Final answer: 32. Wait, 35.", None, False),
    (_I(32), "Final answer: 32, no, 35", None, False),
    (_I(32), "Final answer: 32 is incorrect; the answer is 35", None, False),
    (_I(32), "Final answer: 32 - correction: 35", None, False),
    (_I(32), "Final answer: 32... actually 35", None, False),
    (_I(32), "Final answer: 32 -> 35", None, False),
    (_I(32), "Final answer: ~~32~~ 35", None, False),
    (_I(32), "Final answer: 32 if Min errs, otherwise 16", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora if clue 5 is read strictly, otherwise Leo", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora, unless house 2 is Leo's, then Leo", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora -> Eve", None, False),
    (_L("Cora", PEOPLE), "Final answer: ~~Cora~~ Eve", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora? No: Eve", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora. Wait, Eve.", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora X Eve", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora is ruled out, so Eve", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora (or Eve)", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora, because the answer is Eve", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora. Eve is the answer.", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora - Eve is the pilot, Leo the painter", None, False),
    (_L("S9", S10), "Final answer: S9 if S8 is right, otherwise S8", None, False),
    (_L("S9", S10), "Final answer: S9 is consistent with S8; the wrong step is S10", None, False),
    (_L("S9", S10), "Final answer: S9 seems right, so the wrong step must be S10", None, False),
    (_L("S9", S10), "Final answer: S9 was my first guess but it is S10", None, False),
    (_L("S9", S10), "Final answer: S9 checks out; S10 is wrong", None, False),
    (_L("S9", S10), "Final answer: S9; S10 is also wrong", None, False),
    (_L("S9", S10), "Final answer: S9, because the wrong step is S10", None, False),
    (_L("S4", S7), "Final answer: S4 holds; S5 is the false one", None, False),
    (_L("S4", S7), "Final answer: S4 is true, S5 is false", None, False),
    #     the same lines the other way round fail as well: neither position wins
    (_I(250), "Final answer: 140 if reflections are identified, otherwise 250", None, False),
    (_I(28), "Final answer: 29, though the bound is 28", None, False),
    (_L("S9", S10), "Final answer: S10 if S9 is right, otherwise S9", None, False),
    (_F(11, 46), "Final answer: 35/46; Ann wins with probability 11/46", None, False),
    #     what still passes: the value and a rationale that holds no second answer
    (_I(42), "Final answer: 42, because there are 6 groups of 7", None, True),
    (_I(42), "Final answer: 42, since 6 x 7 = 42", None, True),
    (_I(28), "Final answer: 28 hours, not 27", None, True),
    (_I(28), "Final answer: 28 hours; the lower bound 27 cannot be met", None, True),
    (_I(28), "Final answer: 28 hours with 2 workers", None, True),
    (_I(28), "Final answer: The 9 jobs can be finished in 28 hours.", None, True),
    (_I(36), "Final answer: 36 days instead of 42", None, True),
    (_I(36), "Final answer: 36 days, by halving task B from 12 to 6 days", None, True),
    (_I(16), "Final answer: 16 minutes with 1 toll road", None, True),
    (_I(99), "Final answer: 99 of the 115 sizes", None, True),
    (_I(99), "Final answer: The first player wins for 99 of the 115 sizes.", None, True),
    (_I(53), "Final answer: 53, the nodes being 3, 5, 9, 11, 12 and 13", None, True),
    (_I(53), "Final answer: nodes 3, 5, 9, 11, 12, 13 sum to 53", None, True),
    (_I(747), "Final answer: 747, since N = 0 mod 9, 2 mod 5 and 12 mod 49", None, True),
    (_I(18596), "Final answer: There are 18596 strings of length 10.", None, True),
    (_I(18596), "Final answer: 18_596", None, True),
    (_F(35, 41), "Final answer: 14/81 divided by 82/405 = 35/41", None, True),
    (_F(35, 41), "Final answer: {35 \\over 41}", None, True),
    (_F(35, 41), "Final answer: 35/41, not 6/41", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora, since Eve is the pilot", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora, as the pilot is Eve", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora rather than Eve", None, True),
    (_L("S9", S10), "Final answer: S9 is wrong", None, True),          # "which step is wrong?" - S9 is
    (_L("S9", S10), "Final answer: S9. S10 only inherits the error.", None, True),
    (_L("S9", S10), "Final answer: S9; S10 merely carries the error forward", None, True),
    (_L("S9", S10), "Final answer: S9, S10 just carries the mistake forward", None, True),
    (_L("S9", S10), "Final answer: S9, because S8 gives 85", None, True),
    (_L("S9", S10), "Final answer: S1 through S8 are correct, S9 is wrong", None, True),
    (_L("S9", S10), "Final answer: S1-S8 are correct; S9 is wrong", None, True),
    (_L("S9", S10), "Final answer: All steps except S9 are correct", None, True),
    (_L("S4", S7), "Final answer: S4. S1-S3 and S5-S7 are true.", None, True),
    #     a value the line rejects is not its answer; the one it keeps is
    (_I(28), "Final answer: 27 is not achievable, so 28", None, True),
    (_I(28), "Final answer: 27? No: 28", None, True),
    (_I(28), "Final answer: ~~27~~ 28", None, True),
    (_L("Cora", PEOPLE), "Final answer: Eve is ruled out, so Cora", None, True),
    (_I(28), "Final answer: 28 is wrong", None, False),
    (_I(28), "Final answer: 28? No.", None, False),
    (_I(28), "Final answer: 28 is clearly not the answer", None, False),
    (_I(28), "Final answer: 28, but that is wrong", None, False),
    (_I(28), "Final answer: it is not 28", None, False),
    (_I(28), "Final answer: anything but 28", None, False),
    (_I(28), "Final answer: 28 hours cannot be improved", None, True),
    (_I(28), "Final answer: 28 is not just a bound, it is optimal", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora is wrong", None, False),
    (_L("Cora", PEOPLE), "Final answer: anyone but Cora", None, False),
    # --- defect 3: the digit-code reader joined the digits and never read the words -----------------
    (_I(541, code_digits=3), "Final answer: not 541", None, False),
    (_I(541, code_digits=3), "Final answer: 541 is wrong", None, False),
    (_I(541, code_digits=3), "Final answer: 541? No.", None, False),
    (_I(541, code_digits=3), "Final answer: anything but 541", None, False),
    (_I(541, code_digits=3), "Final answer: definitely not 541", None, False),
    (_I(541, code_digits=3), "Final answer: 541 if Dan is 5th, otherwise 451", None, False),
    (_I(541, code_digits=3), "Final answer: 541, though 451 is possible", None, False),
    (_I(541, code_digits=3), "Final answer: 5, 4, 1 or 4, 5, 1", None, False),
    (_I(541, code_digits=3), "Final answer: 5, 4, maybe 1", None, False),
    (_I(541, code_digits=3), "Final answer: 5, 4, 1 is wrong", None, False),
    (_I(541, code_digits=3), "Final answer: 541 541", None, False),
    (_I(541, code_digits=3), "Final answer: 541/2", None, False),
    (_I(541, code_digits=3), "Final answer: about 541", None, False),
    (_I(35, code_digits=2), "Final answer: 3 or 5", None, False),
    (_I(35, code_digits=2), "Final answer: neither 3 nor 5", None, False),
    (_I(125, code_digits=3), "Final answer: not 1, 2, 5", None, False),
    (_I(125, code_digits=3), "Final answer: 1, 2 or 5", None, False),
    (_I(125, code_digits=3), "Final answer: 1, 2, 5 (or 1, 5, 2)", None, False),
    (_I(35, code_digits=2), "Final answer: Dan is in house 3; cocoa is in house 5", None, True),
    (_I(35, code_digits=2), "Final answer: house 3 and house 5", None, True),
    (_I(125, code_digits=3), "Final answer: 1-2-5", None, True),
    (_I(541, code_digits=3), "Final answer: Jack 1, Mona 2, Cora 3, Finn 4, Dan 5, Ugo 6 -> 541", None, True),
    (_I(541, code_digits=3), "Final answer: 541, not 451", None, True),
    # --- defect 4: a later sentence that opens with "final answer is" replaced the proper line -----
    (_I(32), "Final answer: 32\n\nMy final answer is unchanged.", None, True),
    (_I(32), "Final answer: 32\n\nFinal answer is verified.", None, True),
    (_I(32), "Final answer: 32\n\nThe final answer is correct because A and C both give 32.", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora\n\nThe final answer is the owner of house 2.", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora\n\nFinal answer explanation: milk is in house 2.", None, True),
    (_I(32), "My final answer is unchanged.", None, False),
    (_I(32), "The final answer is 32.", None, True),
    (_I(32), "Final answer: 32\n\nThe final answer is correct because B only gives 16.", None, True),
    (_I(32), "Final answer: 32\n\nThe final answer is obtained after 3 moves.", None, True),
    (_I(32), "The final answer is obtained after 3 moves: 32.", None, True),
    # 2026-12-07: was True without the question's predicate in the test (a predicate after a label is
    # read only when it restates the question)
    (_L("Cora", PEOPLE), "The final answer is that Cora lives in the tailor's house.", None, False),
    (_L("Cora", PEOPLE, restates="lives in the tailor's house"),
     "The final answer is that Cora lives in the tailor's house.", None, True),
    #     a later sentence form that opens with a value, or takes one back, still replaces the line
    (_I(32), "Final answer: 32\n\nThe final answer is 35.", None, False),
    (_I(32), "Final answer: 32\n\nSo the final answer is actually 35.", None, False),
    (_I(32), "Final answer: 32\n\nThe final answer is x = 35.", None, False),
    (_I(32), "Final answer: 35\n\nThe final answer is 32.", None, True),
    (_I(32), "Final answer: 32\n\nThe final answer is not 32.", None, False),
    (_I(32), "Final answer: 32\n\nThe final answer is 32, not 35.", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora\n\nThe final answer is Eve.", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora\n\nThe final answer is not Cora.", None, False),
    #     the requested form always replaces what came before, value or not
    (_I(32), "Final answer: 32\n\nFinal answer: see above", None, False),
    (_I(32), "Final answer: 32\n\nFinal answer: unchanged", None, False),
    # --- note: a bound, an approximation or a multiple is not the value -----------------------------
    (_I(28), "Final answer: more than 28", None, False),
    (_I(28), "Final answer: fewer than 28", None, False),
    (_I(28), "Final answer: over 28 hours", None, False),
    (_I(28), "Final answer: below 28", None, False),
    (_I(28), "Final answer: at least 28 hours", None, False),
    (_I(28), "Final answer: at most 28", None, False),
    (_I(28), "Final answer: 28 or more", None, False),
    (_I(28), "Final answer: 28.0 or so", None, False),
    (_I(28), "Final answer: about 28", None, False),
    (_I(28), "Final answer: approximately 28 hours", None, False),
    (_I(28), "Final answer: ~28", None, False),
    (_I(28), "Final answer: 28 up to 29", None, False),
    (_I(28), "Final answer: at least 28, at most 29", None, False),
    (_I(32), "Final answer: twice 32", None, False),
    (_I(32), "Final answer: half of 32", None, False),
    (_I(32), "Final answer: 32 squared", None, False),
    (_I(32), "Final answer: 32 thousand", None, False),
    (_I(32), "Final answer: 32k", None, False),
    (_I(32), "Final answer: 32 dozen", None, False),
    (_F(35, 41), "Final answer: about 35/41", None, False),
    (_I(16), "Final answer: 16 minutes with at most 1 toll road", None, True),
    (_I(28), "Final answer: exactly 28", None, True),
    (_I(28), "Final answer: probably 28", None, True),                  # unsure, but one value
    (_I(28), "Final answer: 28, but I am not sure", None, True),
    # --- note: typography around the marker ---------------------------------------------------------
    (_I(32), "Final answer\u00a0: 32", None, True),
    (_I(32), "Final\u00a0answer: 32", None, True),
    (_I(32), "Final answer\u202f: 32", None, True),
    (_I(32), "Final answer:\u00a032", None, True),
    (_I(32), "work\r\n\r\n### Final answer\r\n\r\n32\r\n", None, True),
    (_I(32), "work\rFinal answer: 32\r", CUT, False),             # 2026-12-06: was True (cut after a complete line)
    (_I(32), "work\rFinal answer: 32\r", FINISHED, True),
    # --- a final line that runs on past the 1000-character cap ---------------------------------------
    (_I(42), "Final answer: 42 " + "and so on " * 150 + "or 43", None, False),
    (_I(42), "Final answer: 42 " + "and so on " * 150, None, True),
    (_L("Ada", NAMES), "Final answer: Ada " + "and so on " * 150 + "or Ben", None, False),
    # --- the parenthetical next to a rounded decimal -------------------------------------------------
    (_F(35, 41), "Final answer: 0.854 (not 35/41)", None, False),
    (_F(35, 41), "Final answer: 0.854 (or 35/41)", None, False),
    # --- the answer followed by a parenthetical that is nothing but another value --------------------
    (_I(32), "Final answer: 32 (35)", None, False),
    (_I(28), "Final answer: 28 hours (29)", None, False),
    (_I(541, code_digits=3), "Final answer: 541 (514)", None, False),
    (_F(35, 41), "Final answer: 35/41 (7/9)", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora (Eve)", None, False),
    (_L("S9", S10), "Final answer: S9 (S10)", None, False),
    (_I(6), "Final answer: 6, i.e. Gia (2) and Mona (4)", None, True),
    (_I(6), "Final answer: Gia (2) + Mona (4) = 6", None, True),
    (_I(16), "Final answer: 16 minutes via Brill-Arden (4) and Arden-Galton (12)", None, True),
    (_F(35, 41), "Final answer: 35/41 (0.854)", None, True),
    (_L("S9", S10), "Final answer: S9 (step 9)", None, True),
    # --- the line after the final line takes the answer back -----------------------------------------
    (_I(32), "Final answer: 32\nWait, that is wrong. It should be 35.", None, False),
    (_I(32), "Final answer: 32\n\nActually, it is 35.", None, False),
    (_I(32), "Final answer: 32\nor 35", None, False),
    (_I(32), "Final answer: 32\n\nBut Min could also play B, which gives 16.", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora\n\nHowever, Eve fits as well.", None, False),
    (_I(32), "### Final answer\n\n32\n\nNo, 35.", None, False),
    (_I(32), "Final answer: 32\n\nRationale: A gives min(39, 32, 35) = 32, B gives 16, C gives 32.", None, True),
    (_I(32), "Final answer: 32\n\n(Checked: both A and C give 32.)", None, True),
    (_I(32), "Final answer: 32\n\nNote that B would only give 16.", None, True),
    (_I(32), "Final answer: 32\n\nOrder of play: S, A, G, N.", None, True),
    (_I(32), "Final answer: 35\nWait, that is wrong.\nFinal answer: 32", None, True),
    # --- ordinal names of the numbered labels --------------------------------------------------------
    (_L("S9", S10), "Final answer: the 9th step", None, True),
    (_L("S9", S10), "Final answer: the 10th step", None, False),
]
CHECKER_CASES += REPAIR_CASES

# ----------------------------------------------------------------------------------------------
# Third external review (2026-12-06). 57 of these lines got the other verdict from the checker as it
# stood before (bench/_snapshot_pre_round3_20261206): every True -> False below is marked "was True".
# ----------------------------------------------------------------------------------------------
REF42 = "Work.\n\nFinal answer: 42\n"
ROUND3_CASES = [
    # --- an unfinished generation fails, whatever its text holds (all "was True" except where noted) ---
    (_I(42), REF42, FINISHED, True),
    (_I(42), REF42, UNFINISHED["cap"], False),
    (_I(42), REF42, UNFINISHED["length"], False),
    (_I(42), REF42, UNFINISHED["aborted"], False),
    (_I(42), "Final answer: 42", UNFINISHED["cap"], False),                      # was False already: the line is not complete
    (_I(42), REF42 + "Final answer: 42\n" * 3, UNFINISHED["cap"], False),       # only copies of the final line follow
    (_I(42), REF42, {"eval_count": 48000, "meta": {"num_predict": 48000, "done_reason": "stop"}}, False),  # a count at the budget
    (_I(42), REF42, {"eval_count": 47999, "meta": {"num_predict": 48000, "done_reason": "stop"}}, True),
    (_I(42), REF42, {"eval_count": 20000, "meta": {"num_predict": 20000}}, False),   # the row's own budget, not the test's
    (_I(42), REF42, {"eval_count": 20000, "meta": {"num_predict": 48000}}, True),
    (_I(42), REF42, {"eval_count": 100, "finish_reason": "length"}, False),
    (_I(42), REF42, {"eval_count": 100, "meta": {"finish_reason": "max_tokens"}}, False),
    (_I(42), REF42, {"ok_http": True, "eval_count": 0, "meta": {"done_reason": ""}}, False),    # count 0 next to text
    (_I(42), REF42, {"ok_http": True, "eval_count": None, "meta": {"done_reason": "stop"}}, True),   # no count, but a stop reason
    # a recorded budget of -1 ("no limit"): since 2026-12-08 a damaged row, whatever its token count (the
    # first of the two was True until then: -1 was skipped and the test's budget applied)
    (_I(42), REF42, {"eval_count": 900, "meta": {"num_predict": -1, "done_reason": "stop"}}, False),
    (_I(42), REF42, {"eval_count": 48000, "meta": {"num_predict": -1, "done_reason": "stop"}}, False),
    (_L("Ada", NAMES), "Final answer: Ada\n", UNFINISHED["aborted"], False),
    (_F(9, 19), "Final answer: 9/19\n", UNFINISHED["length"], False),
    # --- the reviewer's own lines (finding 4), against either value: rejected before and now ---------
    (_I(96), "Final answer: 96, no wait, 87", None, False),
    (_I(87), "Final answer: 96, no wait, 87", None, False),
    (_I(961), "Final answer: 961 or 861", None, False),
    (_I(861), "Final answer: 961 or 861", None, False),
    (_L("knight", ["knight", "knave"]), "Final answer: knight or knave", None, False),
    # An unreduced fraction is the same value. The v2.0 prompt asks for the exact value and says that
    # lowest terms are not required (2026-12-06; it asked for a reduced fraction before, which the
    # checker never enforced). test_contract checks the wording of every fraction prompt.
    (_F(9, 19), "Final answer: 18/38", None, True),
    (_F(9, 19), "Final answer: 9/19", None, True),
    (_F(9, 19), "Final answer: 27/57", None, True),
    (_F(9, 19), "Final answer: 18/38 = 9/19", None, True),
    (_F(9, 19), "Final answer: 0.4737", None, False),
    (_F(9, 19), "Final answer: 0.47", None, False),
    (_F(3, 8), "Final answer: 0.375", None, True),                              # a terminating decimal, exactly equal
    (_F(3, 8), "Final answer: 37.5%", None, True),
    (_F(3, 8), "Final answer: 0.38", None, False),
    (_F(9, 19), "Final answer: 18/38, no wait, 9/38", None, False),
    # --- the same self-correction inside a parenthetical (all "was True": passed on the first value) -
    (_I(96), "Final answer: 96 (no wait, 87)", None, False),
    (_I(87), "Final answer: 96 (no wait, 87)", None, False),                    # ... and it does not pass on the second
    (_I(96), "Final answer: 96 (actually 87)", None, False),
    (_I(96), "Final answer: 96 (correction: 87)", None, False),
    (_I(96), "Final answer: 96 (should be 87)", None, False),
    (_I(96), "Final answer: 96 (the answer is 87)", None, False),
    (_I(96), "Final answer: 96 (it is 87)", None, False),
    (_I(96), "Final answer: 96 (I mean 87)", None, False),
    (_I(96), "Final answer: 96 (i.e. 87)", None, False),
    (_I(96), "Final answer: 96 (87 by the other method)", None, False),
    (_I(96), "Final answer: 96 hours (87 hours by the other method)", None, False),
    (_I(96), "Final answer: 96 (but 87 fits as well)", None, False),
    (_I(96), "Final answer: 96 in total (no wait, 87)", None, False),
    (_I(96), "Final answer: 96 [sorry, 87]", None, False),
    (_F(9, 19), "Final answer: 9/19 (no wait, 10/19)", None, False),
    (_F(9, 19), "Final answer: 9/19 (actually 9/38)", None, False),
    (_I(541, code_digits=3), "Final answer: 541 (no wait, 514)", None, False),
    (_I(541, code_digits=3), "Final answer: 541 (Dan 5th, Finn 1st, Jack 4th)", None, False),   # the digits give another code
    (_I(541, code_digits=3), "Final answer: 541 (Dan 5th, Finn 4th, Jack 1st)", None, True),
    (_I(541, code_digits=3), "Final answer: 541 (1st Jack, 2nd Mona, 3rd Cora, 4th Finn, 5th Dan, 6th Ugo)", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora (no wait, Eve)", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora (actually Eve)", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora (it should be Eve)", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora (Eve fits better)", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora (no - Eve)", None, False),
    (_L("S9", S10), "Final answer: S9 (no wait, S10)", None, False),
    (_L("S9", S10), "Final answer: S9 (actually S10)", None, False),
    # ... while a parenthetical that is the answer's rationale or breakdown changes nothing
    (_I(96), "Final answer: 96 (not 87)", None, True),
    (_I(96), "Final answer: 96 (12 x 8)", None, True),
    (_I(96), "Final answer: 96 (i.e. 12 x 8)", None, True),
    (_I(96), "Final answer: 96 (mod 1000)", None, True),
    (_I(96), "Final answer: 96 (in 4 moves)", None, True),
    (_I(96), "Final answer: 96 (8 white, 2 green and 2 amber)", None, True),
    (_I(116), "Final answer: 116 (Jack 4, Nils 16, Tara 32, Vera 64)", None, True),
    (_I(116), "Final answer: 116 (Jack 4 + Nils 16 + Tara 32 + Vera 64)", None, True),
    (_I(53), "Final answer: 53 (nodes 3, 5, 9, 11, 12 and 13)", None, True),
    (_I(96), "Final answer: 96 (lower bound 95 is not achievable)", None, True),
    (_I(96), "Final answer: 96 (previously 87)", None, True),                   # 87 is dismissed, not offered
    (_F(9, 19), "Final answer: 9/19 (about 0.47)", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora (not Eve)", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora (since Eve is the pilot)", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora (Eve is ruled out)", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora (house 3)", None, True),
    (_L("S9", S10), "Final answer: S9 (S10 only inherits the error)", None, True),
    (_L("S9", S10), "Final answer: S9 (85 * 177 = 183, not 174)", None, True),
    # --- reasoning wrappers other than <think>: the same verdict with and without the benchmark's
    #     modules (the stand-alone normaliser knew <think> only until 2026-12-06: there the lines
    #     marked "stand-alone: was True" passed on a reply that ends inside its reasoning) ------------
    (_I(42), "<|channel>thought maybe 41 <channel|>Final answer: 42", None, True),
    (_I(42), "<|channel>thought the draft says Final answer: 42", None, False),            # stand-alone: was True
    (_I(42), "<seed:think>41?</seed:think>\nFinal answer: 42", None, True),
    (_I(42), "<seed:think>so Final answer: 42", None, False),                              # stand-alone: was True
    (_I(42), "<|content_thinking|>draft Final answer: 41<|end_message|>Final answer: 42", None, True),
    (_I(42), "<|content_thinking|>draft Final answer: 42", None, False),                   # stand-alone: was True
    (_I(42), "<ifm|think>Final answer: 42", None, False),                                  # stand-alone: was True
    (_I(42), "<ifm|think_fast>41</ifm|think_fast>Final answer: 42", None, True),
    (_I(42), "<|channel|>analysis<|message|>Final answer: 41<|end|><|start|>assistant<|channel|> final<|message|>"
             "Final answer: 42", None, True),                                              # stand-alone: was False
    (_I(42), "reasoning ... Final answer: 41 <channel|>Final answer: 42", None, True),     # close-only form
    # --- ... and on the line after the final line (all "was True") ----------------------------------
    (_I(96), "Work.\nFinal answer: 96\nNo wait, it is 87.", None, False),
    (_I(87), "Work.\nFinal answer: 96\nNo wait, it is 87.", None, False),
    (_I(96), "Work.\nFinal answer: 96\n\nno wait, 87", None, False),
    (_I(96), "Work.\nFinal answer: 96\n(no wait, 87)", None, False),
    (_I(96), "Work.\nFinal answer: 96\nIt should be 87.", None, False),
    (_I(96), "Work.\nFinal answer: 96\nThe correct answer is 87.", None, False),
    (_I(96), "Work.\nFinal answer: 96\nIn fact 87.", None, False),
    (_I(96), "Work.\nFinal answer: 96\nI mean 87.", None, False),
    (_I(96), "Work.\nFinal answer: 96\nMake that 87.", None, False),
    (_I(96), "Work.\nFinal answer: 96\nThat is wrong, it is 87.", None, False),
    (_I(96), "Work.\nFinal answer: 96\n96 is wrong; 87.", None, False),
    (_I(96), "Work.\nFinal answer: 96\nNot 96 but 87.", None, False),
    (_I(96), "Work.\nFinal answer: 96\n87", None, False),
    (_I(96), "Work.\nFinal answer: 96\n\n**87**", None, False),
    (_I(96), "Work.\nFinal answer: 96\nHold on, 87.", None, False),
    (_I(96), "Work.\nFinal answer: 96\nMy mistake, 87.", None, False),
    (_I(96), "Work.\nFinal answer: 96\nRevised answer: 87", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora\nNo wait, it is Eve.", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora\nIt should be Eve.", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora\nEve", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora\nCora is ruled out; Eve.", None, False),
    (_L("S9", S10), "Final answer: S9\nThe correct answer is S10.", None, False),
    # ... while a next line that says the same, or talks about something else, takes nothing back
    (_I(96), "Work.\nFinal answer: 96\nThe answer is 96.", None, True),
    (_I(96), "Work.\nFinal answer: 96\nIt should be noted that B gives 16.", None, True),
    (_I(96), "Work.\nFinal answer: 96\nThat is why B gives 16.", None, True),
    (_I(96), "Work.\nFinal answer: 96\nFinal check: 12 x 8 = 96.", None, True),
    (_I(96), "Work.\nFinal answer: 96\nIn fact the bound 95 cannot be reached.", None, True),
    (_I(96), "Work.\nFinal answer: 96\n96", None, True),
    (_I(96), "Work.\nFinal answer: 96\nVerification: 16 + 80 = 96.", None, True),
    (_L("S9", S10), "Final answer: S9\nS9 is wrong because 85 * 177 = 183.", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora\nThe answer is Cora.", None, True),
]
CHECKER_CASES += ROUND3_CASES

# >>> REVIEW3_CASES (generated block)
# ----------------------------------------------------------------------------------------------
# Review of the third-round repair (2026-12-07). The reviewer's blocking findings 1-3 and his notes on
# this checker, with their neighbours. 108 of these 201 lines get the other verdict from the checker as
# it stood on 2026-12-06, before that review (the blocks marked "was True" / "was False", and the two
# lines the second repair turned round - see REPAIR3_CASES).
# ----------------------------------------------------------------------------------------------
TAILOR = ["lives in the tailor's house", "'s house", "'s house is the tailor's house"]
REVIEW3_CASES = [
    # --- 1. fraction tasks: a hedge between the fraction and a DIFFERENT decimal or whole number.
    #        All "was True": every value not written as a fraction was dropped as "a gloss". ----------
    (_F(9, 19), "Final answer: 9/19 or 0.25", None, False),
    (_F(1, 4), "Final answer: 9/19 or 0.25", None, False),                      # ... and not on the other value either
    (_F(9, 19), "Final answer: 0.25 or 9/19", None, False),
    (_F(9, 19), "Final answer: 9/19 or 3", None, False),
    (_F(9, 19), "Final answer: 3 or 9/19", None, False),
    (_F(9, 19), "Final answer: 9/19 = 3", None, False),
    (_F(9, 19), "Final answer: either 9/19 or 0.5", None, False),
    (_F(9, 19), "Final answer: 9/19 or maybe 0.5", None, False),
    (_F(9, 19), "Final answer: 9/19 or 90%", None, False),
    (_F(9, 19), "Final answer: 9/19 = 50%", None, False),
    (_F(9, 19), "Final answer: 9/19 = 0.9", None, False),
    (_F(9, 19), "Final answer: 0.5 = 9/19", None, False),
    (_F(9, 19), "Final answer: 1/2 = 9/19", None, False),
    #     ... while the fraction next to its own rounding is one value, as before
    (_F(9, 19), "Final answer: 9/19 = 0.4737", None, True),
    (_F(9, 19), "Final answer: 0.4737 = 9/19", None, True),
    (_F(9, 19), "Final answer: 9/19 or 47.4%", None, True),
    (_F(9, 19), "Final answer: 9/19 or 0.47", None, True),
    (_F(1, 2), "Final answer: 1/2 or 0.5", None, True),
    (_F(3, 8), "Final answer: 0.375 = 3/8", None, True),
    # --- 2. comparison and "not equal" signs. "was True": the line was split at the "=" inside the
    #        sign and what followed read as a bare value. ---------------------------------------------
    (_I(96), "Final answer: >= 96", None, False),
    (_I(96), "Final answer: <= 96", None, False),
    (_I(96), "Final answer: >=96", None, False),
    (_I(96), "Final answer: x >= 96", None, False),
    (_I(96), "Final answer: N >= 96", None, False),
    (_I(96), "Final answer: != 96", None, False),
    (_I(96), "Final answer: =/= 96", None, False),
    (_I(96), "Final answer: \u2260 96", None, False),
    (_I(90), "Final answer: 96 >= 90", None, False),                            # read as "= 90"
    (_I(96), "Final answer: 90 <= 96", None, False),
    (_I(87), "Final answer: 96 != 87", None, False),                            # read as "= 87"
    #     the spellings that failed before fail still
    (_I(96), "Final answer: > 96", None, False),
    (_I(96), "Final answer: < 96", None, False),
    (_I(96), "Final answer: =< 96", None, False),
    (_I(96), "Final answer: <> 96", None, False),
    (_I(96), "Final answer: \u2265 96", None, False),
    (_I(96), "Final answer: \\geq 96", None, False),
    (_I(96), "Final answer: $x \\neq 96$", None, False),
    (_I(96), "Final answer: 96 >= 90", None, False),
    #     a value the line rejects with the sign is struck like "not 87"; an arrow is not a comparison
    (_I(96), "Final answer: 96 != 87", None, True),
    (_I(96), "Final answer: 96 (>= 90)", None, True),
    (_I(96), "Final answer: => 96", None, True),                                # was False ("> 96" after the "=" was taken off)
    (_I(96), "Final answer: -> 96", None, True),
    #     a bound at the head of the line is not rescued by a rationale that ends in the value (was True)
    (_I(96), "Final answer: at least 96, because 6 x 16 = 96", None, False),
    (_I(96), "Final answer: about 96, since 6 x 16 = 96", None, False),
    (_I(96), "Final answer: > 96, because 6 x 16 = 96", None, False),
    (_I(96), "Final answer: 96, because 6 x 16 = 96", None, True),
    #     two bare values joined by a relation: neither position wins (the last one won: "was True")
    (_I(96), "Final answer: 87 = 96", None, False),
    (_I(96), "Final answer: 87 -> 96", None, False),
    (_I(87), "Final answer: 87 -> 96", None, False),
    (_I(96), "Final answer: x = 87 = 96", None, False),
    (_I(96), "Final answer: 87: 96", None, False),
    (_I(96), "Final answer: 87 is 96", None, False),
    (_I(42), "Final answer: after 16 steps we find N = 42", None, True),
    (_I(42), "Final answer: Step 3: 42", None, True),
    (_I(42), "Final answer: 42 = 42", None, True),
    # --- 3. what follows a label (fail closed). "was True": the label was read as the answer. ---------
    (_L("S9", S10), "Final answer: S9 is not wrong", None, False),
    (_L("S9", S10), "Final answer: S9 isn't wrong", None, False),
    (_L("S9", S10), "Final answer: S9 is not incorrect", None, False),
    (_L("S9", S10), "Final answer: S9 is not the error", None, False),
    (_L("S9", S10), "Final answer: S9 is absolutely correct", None, False),
    (_L("S9", S10), "Final answer: S9 is perfectly fine", None, False),
    (_L("S9", S10), "Final answer: S9 is completely right", None, False),
    (_L("S9", S10), "Final answer: S9 has no error", None, False),
    (_L("S9", S10), "Final answer: S9 is error-free", None, False),
    (_L("S9", S10), "Final answer: S9 is flawless", None, False),
    (_L("S9", S10), "Final answer: S9 cannot be wrong", None, False),
    (_L("S9", S10), "Final answer: S9 can't be the wrong one", None, False),
    (_L("S9", S10), "Final answer: S9 does not contain the error", None, False),
    (_L("S9", S10), "Final answer: S9 was done properly", None, False),
    (_L("S9", S10), "Final answer: S9 passes", None, False),
    (_L("S9", S10), "Final answer: S9 is innocent", None, False),
    (_L("S9", S10), "Final answer: S9 is hardly wrong", None, False),
    (_L("S9", S10), "Final answer: S9 is wrong? No.", None, False),
    (_L("S9", S10), "Final answer: S9, which is not wrong", None, False),
    (_L("S9", S10), "Final answer: nothing is wrong in S9", None, False),
    (_L("S9", S10), "Final answer: S9 and nothing else", None, False),         # not read: fail closed
    #     the lines that cleared the label in a listed wording failed before and fail still
    (_L("S9", S10), "Final answer: S9 is correct", None, False),
    (_L("S9", S10), "Final answer: S9 is right, I think", None, False),
    (_L("S9", S10), "Final answer: there is no error in S9", None, False),
    (_L("S9", S10), "Final answer: S9, which is fine", None, False),
    #     a line that says something unread about one label states no label at all - also when
    #     another label on it is asserted (it failed before as two labels)
    (_L("S10", S10), "Final answer: S9 passes; S10 is wrong", None, False),
    (_L("S9", S10), "Final answer: S9 passes; S10 is wrong", None, False),
    #     what still reads as the label: nothing after it, punctuation, a reason, an adverb, and a
    #     statement that it IS the wrong one
    (_L("S9", S10), "Final answer: S9", None, True),
    (_L("S9", S10), "Final answer: S9, I think", None, True),
    (_L("S9", S10), "Final answer: S9 only", None, True),
    (_L("S9", S10), "Final answer: S9: 85 * 177 = 183", None, True),
    (_L("S9", S10), "Final answer: S9 - 85 * 177 is 183, not 174", None, True),
    (_L("S9", S10), "Final answer: S9 because 85 * 177 = 183", None, True),
    (_L("S9", S10), "Final answer: S9 is wrong", None, True),
    (_L("S9", S10), "Final answer: S9 is incorrect", None, True),
    (_L("S9", S10), "Final answer: S9 is false", None, True),
    (_L("S9", S10), "Final answer: S9 is clearly incorrect", None, True),
    (_L("S9", S10), "Final answer: S9 is not correct", None, True),
    (_L("S9", S10), "Final answer: S9 is the wrong step", None, True),
    (_L("S9", S10), "Final answer: S9 is the first wrong step", None, True),
    (_L("S9", S10), "Final answer: S9 contains the error", None, True),
    (_L("S9", S10), "Final answer: S9 is where the error is", None, True),
    (_L("S9", S10), "Final answer: S9 does not follow", None, True),
    (_L("S9", S10), "Final answer: S9, which is wrong", None, True),
    (_L("S9", S10), "Final answer: the error is in S9", None, True),
    (_L("S9", S10), "Final answer: S1-S8 are correct, S9 is wrong", None, True),
    (_L("S9", S10), "Final answer: S9, because S8 gives 85", None, True),       # a label inside the reason may say anything
    #     names (all "was True")
    (_L("Cora", PEOPLE), "Final answer: Cora fails clue 3", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora contradicts clue 3", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora can be excluded", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora is out", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora or someone else", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora or nobody", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora (or the other one)", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora's neighbour", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora owns the fish", None, False),      # a right answer may be lost here: see README
    #     ... and what still names Cora
    (_L("Cora", PEOPLE), "Final answer: Cora.", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora, I think", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora only", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora (probably)", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora is the answer", None, True),
    (_L("Cora", PEOPLE), "Final answer: It is Cora", None, True),
    (_L("Cora", PEOPLE), "Final answer: The owner is Cora", None, True),
    #     (these two passed after the first repair, which took any punctuation as the end of what is
    #      said about the label; what follows it is now read to the end of the line - REPAIR3_CASES)
    (_L("Cora", PEOPLE), "Final answer: Cora - the tailor", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora ✅", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora, not Eve", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora, because Eve owns the cat", None, True),
    #     the task's own question answered as a sentence (the test carries its predicate, "restates")
    (_L("Cora", PEOPLE, restates=TAILOR), "Final answer: Cora lives in the tailor's house.", None, True),
    (_L("Cora", PEOPLE, restates=TAILOR), "Final answer: Cora lives in the tailor\u2019s house", None, True),
    (_L("Cora", PEOPLE, restates=TAILOR), "Final answer: Cora, who lives in the tailor's house", None, True),
    (_L("Cora", PEOPLE, restates=TAILOR), "Final answer: The owner is Cora", None, True),
    (_L("Cora", PEOPLE, restates=TAILOR), "Final answer: Cora's house", None, True),
    (_L("Cora", PEOPLE, restates=TAILOR), "Final answer: Cora's house is the tailor's house", None, True),
    (_L("Cora", PEOPLE, restates=TAILOR), "Final answer: Cora's house is the baker's house", None, False),
    (_L("Cora", PEOPLE, restates=TAILOR), "Final answer: Cora's neighbour", None, False),
    (_L("Cora", PEOPLE, restates=TAILOR), "Final answer: Eve lives in the tailor's house", None, False),
    (_L("Cora", PEOPLE, restates=TAILOR), "Final answer: Cora lives in the baker's house", None, False),
    (_L("Cora", PEOPLE, restates=TAILOR), "Final answer: Cora does not live in the tailor's house", None, False),
    (_L("Cora", PEOPLE, restates=TAILOR), "Final answer: Cora lives in the tailor's house? No.", None, False),
    (_L("Cora", PEOPLE, restates=TAILOR), "Final answer: Cora lives in the tailor's house or Eve does", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora lives in the tailor's house.", None, False),      # no predicate in the test
    # --- notes of the review ---------------------------------------------------------------------------
    #     an integer test asks for an integer written in digits: a/b, a mixed number, a percentage
    #     are expressions (all "was True")
    (_I(96), "Final answer: 192/2", None, False),
    (_I(96), "Final answer: 96/1", None, False),
    (_I(96), "Final answer: 95 1/1", None, False),
    (_I(96), "Final answer: 9600%", None, False),
    (_I(96), "Final answer: \\frac{192}{2}", None, False),
    (_I(96), "Final answer: 192/2 = 96", None, True),
    (_I(3), "Final answer: 3 or 9/19", None, False),                            # a whole number hedged with a fraction
    (_I(3), "Final answer: 9/19 = 3", None, False),
    (_I(96), "Final answer: 96.0", None, True),
    #     approximations and bounds in other spellings (all "was True")
    (_I(96), "Final answer: ca. 96", None, False),
    (_I(96), "Final answer: c. 96", None, False),
    (_I(96), "Final answer: est. 96", None, False),
    (_I(96), "Final answer: 96ish", None, False),
    (_I(96), "Final answer: 96 approximately", None, False),
    (_I(96), "Final answer: 96 roughly", None, False),
    (_I(96), "Final answer: 96 (at least)", None, False),
    (_I(96), "Final answer: 96 (lower bound)", None, False),
    (_I(96), "Final answer: 96 (approx.)", None, False),
    (_I(96), "Final answer: 96 (roughly)", None, False),
    (_I(96), "Final answer: 96 (or not)", None, False),
    #     ... one uncertain value is still one value; "minimum 96" is read as the minimum, which is 96
    (_I(96), "Final answer: 96 (a guess)", None, True),
    (_I(96), "Final answer: 96 (?)", None, True),
    (_I(96), "Final answer: likely 96", None, True),
    (_I(96), "Final answer: minimum 96", None, True),
    #     right answers that failed (both "was False")
    (_I(96), "Final answer: 96 (corrected from 87)", None, True),
    (_I(87), "Final answer: 96 (corrected from 87)", None, False),
    (_I(96), "Final answer: not 87 but 96", None, True),
    (_I(87), "Final answer: not 87 but 96", None, False),
    (_I(96), "Final answer: not 96 but 87", None, False),
    (_I(96), "Final answer: not 96", None, False),
    #     a parenthetical behind the answer with ONE other value that nothing subordinates (was True)
    (_I(96), "Final answer: 96 (alt. 87)", None, False),
    (_I(96), "Final answer: 96 (another reading gives 87)", None, False),
    (_I(96), "Final answer: 96 (second option: 87)", None, False),
    (_I(96), "Final answer: 96 (87 hours)", None, False),
    (_I(96), "Final answer: 96 (the other reading gives 87)", None, False),
    (_I(96), "Final answer: 96 (4 moves)", None, False),
    (_I(96), "Final answer: 96 (n = 12)", None, True),                          # a parameter, not an alternative
    (_I(36), "Final answer: 36 (halving B to 6 days)", None, True),
    (_F(11, 46), "Final answer: 11/46 (Bob: 35/46)", None, True),               # a breakdown, as before
    (_I(96), "Final answer: 96 (in 4 moves)", None, True),
    (_I(96), "Final answer: 96 (for n = 12)", None, True),
    (_I(96), "Final answer: 96 (lower bound 95)", None, True),
    (_I(96), "Final answer: 96 (of 115)", None, True),
    (_I(96), "Final answer: 96 (see step 4)", None, True),
    (_I(96), "Final answer: 96 hours (4 days)", None, True),
    #     the line after the final line, further spellings (all "was True")
    (_I(96), "Work.\nFinal answer: 96\nIt's 87.", None, False),
    (_I(96), "Work.\nFinal answer: 96\nThat's 87.", None, False),
    (_I(96), "Work.\nFinal answer: 96\nSo 87.", None, False),
    (_I(96), "Work.\nFinal answer: 96\nNo", None, False),
    (_I(96), "Work.\nFinal answer: 96\nNo 87", None, False),
    (_I(96), "Work.\nFinal answer: 96\n87 is correct.", None, False),
    (_I(96), "Work.\nFinal answer: 96\nErr, 87", None, False),
    (_I(96), "Work.\nFinal answer: 96\nThe answer should have been 87", None, False),
    (_I(96), "Work.\nFinal answer: 96\nShould've been 87", None, False),
    (_I(96), "Work.\nFinal answer: 96\nIgnore that. 87.", None, False),
    (_L("S9", S10), "Final answer: S9\nS10 is wrong.", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora\nEve is the answer.", None, False),
    #     ... while these take nothing back
    (_I(96), "Work.\nFinal answer: 96\nSo 12 x 8 = 96.", None, True),
    (_I(96), "Work.\nFinal answer: 96\nSo 12 groups of 8.", None, True),
    (_I(96), "Work.\nFinal answer: 96\nNothing else fits.", None, True),
    (_I(96), "Work.\nFinal answer: 96\nNote that B gives 16.", None, True),
    (_I(96), "Work.\nFinal answer: 96\n96 is correct.", None, True),
    (_L("S9", S10), "Final answer: S9\nS9 is wrong.", None, True),
    (_L("S9", S10), "Final answer: S9\nS10 only inherits the error.", None, True),
    #     a row that records a transport failure holds no answer, whatever its text (was True when
    #     grade_one was called directly; a cell never counted such a row)
    (_I(42), REF42, {"ok_http": False, "eval_count": 900, "meta": {"num_predict": 48000, "done_reason": "stop"}}, False),
]
CHECKER_CASES += REVIEW3_CASES
# <<< REVIEW3_CASES

# >>> REPAIR3_CASES (generated block)
# ----------------------------------------------------------------------------------------------
# Second repair after the review of 2026-12-07: the neighbours of the reviewer's findings 2 and 3 that
# the first repair left open. 154 of these 234 lines got the other verdict from the checker as it stood
# after the first repair - each is marked "was True" / "was False".
# ----------------------------------------------------------------------------------------------
REPAIR3_CASES = [
    # --- 1. what follows a label is read to the END of the line (fail closed). The first repair read the
    #        predicate right behind the label but took any punctuation as the end of what is said about it.
    (_L("S9", S10), "Final answer: S9: correct", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 - correct", None, False),    # was True
    (_L("S9", S10), "Final answer: S9, correct.", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 = correct", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 -> correct", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 \u2014 correct", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: OK", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: fine", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: valid", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: right", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: true", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: no error", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 - no mistake", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: not wrong", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: checks out", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 - valid step", None, False),    # was True
    (_L("S9", S10), "Final answer: S9; it is correct", None, False),    # was True
    (_L("S9", S10), "Final answer: S9. It is correct.", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: this step is fine", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: correct, the error is elsewhere", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 \u2713", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: \u2714", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 \U0001f44d", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: yes", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: no", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 - no", None, False),    # was True
    (_L("S9", S10), "Final answer: S9, no.", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: all good", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 - impeccable", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: spot on", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 - the product is off", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 is the one that is right", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 is wrong - no, it is right", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 is wrong, no", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: wrong - correction: right", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: as I said, fine", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 - 100% correct", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: 100%", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: 8", None, False),    # was True
    (_L("S8", S10), "Final answer: S9: 8", None, False),
    #    ... a remark in brackets is read by the same rule (until now one that named no other label was not read)
    (_L("S9", S10), "Final answer: S9 (correct)", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 (not wrong)", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 (no error)", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 (fine)", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 (checks out)", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 (\u2713)", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 (yes)", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 (no)", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 (the multiplication)", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 (should be 8)", None, False),    # was True
    (_L("S8", S10), "Final answer: S9 (should be 8)", None, False),
    (_L("S9", S10), "Final answer: S9 is wrong (not really)", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 is wrong (no)", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 (wrong?)", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 (S9 is fine)", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 (not S9)", None, False),    # was True
    #    ... what still names S9: a statement that it IS the wrong one - also behind punctuation and in
    #     brackets -, a reason, an adverb, a comment made of figures, a rejected alternative
    (_L("S9", S10), "Final answer: S9: wrong", None, True),
    (_L("S9", S10), "Final answer: S9 - wrong", None, True),
    (_L("S9", S10), "Final answer: S9 (wrong)", None, True),
    (_L("S9", S10), "Final answer: S9: incorrect", None, True),
    (_L("S9", S10), "Final answer: S9: the error", None, True),
    (_L("S9", S10), "Final answer: S9 - the first wrong step", None, True),
    (_L("S9", S10), "Final answer: S9 (the error)", None, True),
    (_L("S9", S10), "Final answer: S9 (it is wrong)", None, True),
    (_L("S9", S10), "Final answer: S9: this step is wrong", None, True),
    (_L("S9", S10), "Final answer: S9 - this is where the mistake is", None, True),
    (_L("S9", S10), "Final answer: S9 is wrong, since 85 * 177 = 183", None, True),
    (_L("S9", S10), "Final answer: S9 is wrong and S10 inherits it", None, True),
    (_L("S9", S10), "Final answer: S9 is wrong; S10 only inherits the error", None, True),
    (_L("S9", S10), "Final answer: S9 (since 85 * 177 = 183)", None, True),
    (_L("S9", S10), "Final answer: S9 (because S8 already gives 85)", None, True),
    (_L("S9", S10), "Final answer: S9, by direct computation", None, True),
    (_L("S9", S10), "Final answer: S9 (85 * 177 = 183, not 174)", None, True),
    (_L("S9", S10), "Final answer: S9 (the product should be 183, not 174)", None, True),
    (_L("S9", S10), "Final answer: S9: 18^84 = 18^80 * 18^4 = 85 * 177 = 183 (mod 193)", None, True),
    (_L("S9", S10), "Final answer: S9, not S8", None, True),
    (_L("S9", S10), "Final answer: S9 (not S8)", None, True),
    (_L("S9", S10), "Final answer: Step 9, not 8", None, True),
    (_L("S9", S10), "Final answer: S9 (step 9)", None, True),
    (_L("S9", S10), "Final answer: S9 (S9 is wrong)", None, True),
    (_L("S9", S10), "Final answer: S9, probably", None, True),
    (_L("S9", S10), "Final answer: S9?", None, True),
    (_L("S9", S10), "Final answer: S9 (?)", None, True),
    (_L("S9", S10), "Final answer: S9!", None, True),
    (_L("S9", S10), "Final answer: \"S9\"", None, True),
    #    ... a comment in words is not read either - the price of reading fail-closed; given as a reason it is
    (_L("S9", S10), "Final answer: S9 - the graph stays connected via A-C-D", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 (removing A-D leaves A-C-D, so the graph stays connected)", None, False),    # was True
    (_L("S9", S10), "Final answer: S9, because the graph stays connected via A-C-D", None, True),
    (_L("S9", S10), "Final answer: S9 (since removing A-D leaves A-C-D)", None, True),
    #    ... figures: the arguments of a function, a list of data; a bare number that could be another label is not data
    (_L("S9", S10), "Final answer: S9: lcm(6,18,21) = 126, so the count is 15, not 110", None, True),
    (_L("S9", S10), "Final answer: S9 (the lcm of 6, 18 and 21 is 126, not 18)", None, True),
    (_L("S9", S10), "Final answer: S9 (1, 2, 3)", None, False),    # was True
    (_L("S9", S10), "Final answer: S9: wrong(8)", None, False),
    (_L("S9", S10), "Final answer: S9(correct)", None, False),    # was True
    (_L("S9", S10), "Final answer: S9 is wrong(no)", None, False),    # was True
    #    ... a label inside what the line says about a label it clears is not read on its own
    (_L("S9", S10), "Final answer: S9. Step S10 is consistent with the carried value.", None, True),
    (_L("S9", S10), "Final answer: S9. S10 is consistent with S9's wrong value.", None, True),    # was False
    (_L("S9", S10), "Final answer: S9 (S10 is consistent with S9's wrong value)", None, True),
    (_L("S10", S10), "Final answer: S9 is consistent with S8; the wrong step is S10", None, True),    # was False
    (_L("S9", S10), "Final answer: S9 is consistent with S8; the wrong step is S10", None, False),
    (_L("S9", S10), "Final answer: S9. S10 is as fine as S9", None, False),
    #    ... doubt, exclusion and position in FRONT of a label (these read as the label); "no doubt" affirms
    (_L("S9", S10), "Final answer: the step before S9", None, False),    # was True
    (_L("S9", S10), "Final answer: I doubt it is S9", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: The one ruled out is Cora", None, False),    # was True
    (_L("S9", S10), "Final answer: No doubt S9", None, True),    # was False
    (_L("S9", S10), "Final answer: S9 without doubt", None, True),    # was False
    (_L("Cora", PEOPLE), "Final answer: Without a doubt, Cora", None, True),
    (_L("Cora", PEOPLE), "Final answer: Eve is ruled out, so Cora", None, True),
    (_L("Cora", PEOPLE), "Final answer: Eve is ruled out so Cora", None, True),
    #    names
    (_L("Cora", PEOPLE), "Final answer: Cora (house 2, milk, tailor)", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora: ruled out", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora - excluded", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora (ruled out)", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora: no", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora, no.", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora - no", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora (no)", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora = no", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora: not possible", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora - impossible", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora: eliminated", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora: wrong", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora (wrong)", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora, wrong", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora \u2717", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora... no", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora - not her", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora (not her)", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora: not the one", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora no", None, False),
    (_L("Cora", PEOPLE), "Final answer: Cora (excluded by clue 3)", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora - ruled out by clue 3", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora (the tailor)", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora: yes", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora (not Cora)", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora, as I said, is out", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora, not that it matters, is ruled out", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora (house 3?)", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora (since Eve is the pilot)", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora (not Eve)", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora rather than Eve", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora, by elimination", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora (by elimination)", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora (house 3)", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora?", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora!", None, True),
    (_L("Cora", PEOPLE), "Final answer: Cora, because Eve is the pilot and Leo the painter", None, True),
    (_L("Cora", PEOPLE, restates=TAILOR), "Final answer: Cora (house 2), since milk is drunk there", None, True),
    (_L("Cora", PEOPLE, restates=TAILOR), "Final answer: Cora's house is the painter's house", None, False),
    (_L("Cora", PEOPLE, restates=TAILOR), "Final answer: Cora: she lives in the tailor's house", None, True),
    (_L("Cora", PEOPLE, restates=TAILOR), "Final answer: Cora - lives in the tailor's house", None, True),
    (_L("Cora", PEOPLE, restates=TAILOR), "Final answer: Cora: she lives in the painter's house", None, False),    # was True
    (_L("Cora", PEOPLE), "Final answer: Cora: she lives in the tailor's house", None, False),    # was True
    # --- 2. a number the line takes back behind punctuation or in brackets, without a verb ("96? No." and
    #        "96 is wrong" were read; these passed on 96), and bounds in further spellings
    (_I(96), "Final answer: 96: wrong", None, False),    # was True
    (_I(96), "Final answer: 96 - no", None, False),    # was True
    (_I(96), "Final answer: 96, no.", None, False),    # was True
    (_I(96), "Final answer: 96. No.", None, False),    # was True
    (_I(96), "Final answer: 96 no", None, False),    # was True
    (_I(96), "Final answer: 96 (wrong)", None, False),    # was True
    (_I(96), "Final answer: 96 (no)", None, False),    # was True
    (_I(96), "Final answer: 96 (incorrect)", None, False),    # was True
    (_I(96), "Final answer: 96 \u2717", None, False),    # was True
    (_I(96), "Final answer: 96 \u274c", None, False),    # was True
    (_I(96), "Final answer: 96 - wrong", None, False),    # was True
    (_I(96), "Final answer: 96 (not right)", None, False),    # was True
    (_I(96), "Final answer: 96: false", None, False),    # was True
    (_I(96), "Final answer: 96, nope", None, False),    # was True
    (_I(96), "Final answer: 96 - incorrect", None, False),    # was True
    (_I(96), "Final answer: 96 (ruled out)", None, False),    # was True
    (_I(96), "Final answer: 96: ruled out", None, False),    # was True
    (_I(96), "Final answer: 96 (impossible)", None, False),    # was True
    (_F(9, 19), "Final answer: 9/19 (wrong)", None, False),    # was True
    (_F(9, 19), "Final answer: 9/19 - no", None, False),    # was True
    (_F(9, 19), "Final answer: 9/19, no.", None, False),    # was True
    (_I(96), "Final answer: 96, scrap that", None, False),    # was True
    (_I(96), "Final answer: 96 - never mind", None, False),    # was True
    (_I(96), "Final answer: 96 - scratch that", None, False),    # was True
    (_I(96), "Final answer: 96 is no good", None, False),    # was True
    (_I(96), "Final answer: 96 (scrap that)", None, False),    # was True
    (_I(96), "Final answer: 96, oops", None, False),    # was True
    #    ... and the line then states no other value either (the value is marked, not struck)
    (_I(87), "Final answer: 96 - no, 87", None, False),
    (_I(96), "Final answer: 96 - no, 87", None, False),
    (_I(87), "Final answer: 96, no, 87", None, False),
    (_I(87), "Final answer: 96 (wrong), 87", None, False),
    #    ... while a "no" that opens a clause of its own says something else, and one uncertain value is one value
    (_I(96), "Final answer: 96 - no other value works", None, True),
    (_I(96), "Final answer: 96. No smaller value is possible.", None, True),
    (_I(96), "Final answer: 96, no doubt", None, True),
    (_I(96), "Final answer: 96 (no remainder)", None, True),
    (_I(96), "Final answer: 96?", None, True),
    (_I(96), "Final answer: 96, I think", None, True),
    #    bounds and approximations in further spellings (all passed on 96)
    (_I(96), "Final answer: upwards of 96", None, False),    # was True
    (_I(96), "Final answer: north of 96", None, False),    # was True
    (_I(96), "Final answer: close to 96", None, False),    # was True
    (_I(96), "Final answer: near 96", None, False),    # was True
    (_I(96), "Final answer: some 96", None, False),    # was True
    (_I(96), "Final answer: in the region of 96", None, False),    # was True
    (_I(96), "Final answer: 96 plus", None, False),    # was True
    (_I(96), "Final answer: 96-plus", None, False),    # was True
    (_I(96), "Final answer: 96+", None, False),
    (_I(96), "Final answer: 96 at the very least", None, False),    # was True
    (_I(96), "Final answer: 96 at minimum", None, False),    # was True
    (_I(96), "Final answer: at a minimum 96", None, False),    # was True
    (_I(96), "Final answer: 96 tops", None, False),    # was True
    (_I(96), "Final answer: 96, tops", None, False),    # was True
    (_I(96), "Final answer: 96 (ish)", None, False),    # was True
    (_I(96), "Final answer: 96-ish", None, False),    # was True
    (_I(96), "Final answer: 96, give or take", None, False),    # was True
    (_I(96), "Final answer: 96 est.", None, False),    # was True
    (_I(96), "Final answer: 96 (est.)", None, False),    # was True
    (_I(96), "Final answer: 96, approximately", None, False),    # was True
    (_I(96), "Final answer: 96, at least", None, False),    # was True
    (_I(96), "Final answer: 96, or more", None, False),    # was True
    (_I(96), "Final answer: 96 as a lower bound", None, False),    # was True
    (_I(96), "Final answer: 96 is a lower bound", None, False),    # was True
    (_F(9, 19), "Final answer: 9/19 at least", None, False),
    (_I(96), "Final answer: ballpark 96", None, False),    # was True
    (_I(96), "Final answer: 96 (ballpark)", None, False),    # was True
    (_I(96), "Final answer: in the neighbourhood of 96", None, False),    # was True
    (_I(96), "Final answer: 96 at any rate", None, True),
    (_I(28), "Final answer: 27 is not possible so 28", None, True),    # was False
    #    ... "minimum" and "maximum" name the quantity the task asks for and are not a bound; a sum is a sum
    (_I(28), "Final answer: minimum 28", None, True),
    (_I(28), "Final answer: 28 hours minimum", None, True),
    (_I(28), "Final answer: 28 (minimum)", None, True),
    (_I(28), "Final answer: the minimum is 28", None, True),
    (_I(28), "Final answer: min = 28", None, True),
    (_I(96), "Final answer: max. 96", None, True),
    (_I(96), "Final answer: 90 + 6 = 96", None, True),
    (_I(96), "Final answer: 96 (90 plus 6)", None, True),
    # --- 3. the line after the final line, further spellings (all passed on 96)
    (_I(96), "Work.\nFinal answer: 96\nCheck: 87", None, False),    # was True
    (_I(96), "Work.\nFinal answer: 96\nWrong.", None, False),    # was True
    (_I(96), "Work.\nFinal answer: 96\nIncorrect.", None, False),    # was True
    (_I(96), "Work.\nFinal answer: 96\nVerification: 87", None, False),    # was True
    (_I(96), "Work.\nFinal answer: 96\nCheck: 6 x 16 = 96", None, True),
    (_I(96), "Work.\nFinal answer: 96\nChecked twice.", None, True),
]
CHECKER_CASES += REPAIR3_CASES
# <<< REPAIR3_CASES

# >>> REVIEW4_CASES (generated block)
# ----------------------------------------------------------------------------------------------
# Fourth external review (2026-12-08, finding 3.7.2): the reviewer showed "Final answer: approximately 96"
# passing in the grader of the published tables. This checker failed that line and its plain neighbours
# already (group 1); the probing around them found further spellings of an approximation that read as
# the value (groups 2-4 and 6). 66 of these 144 lines got the other verdict from the checker as it stood before -
# each is marked "was True" / "was False". No task of this suite asks for a reduced fraction (the prompts
# say that lowest terms are not required, see test_contract), so the reviewer's second line, an unreduced
# fraction, is the same value here.
# ----------------------------------------------------------------------------------------------
REVIEW4_CASES = [
    # --- 1. the reviewer's line and its nearest neighbours on a v2 integer task: all of these failed already
    (_I(96), "Final answer: approximately 96", None, False),
    (_I(96), "Final answer: about 96", None, False),
    (_I(96), "Final answer: around 96", None, False),
    (_I(96), "Final answer: ~96", None, False),
    (_I(96), "Final answer: ~ 96", None, False),
    (_I(96), "Final answer: roughly 96", None, False),
    (_I(96), "Final answer: \u2248 96", None, False),
    (_I(96), "Final answer: approx. 96", None, False),
    (_I(96), "Final answer: circa 96", None, False),
    (_I(96), "Final answer: nearly 96", None, False),
    (_I(96), "Final answer: almost 96", None, False),
    (_I(96), "Final answer: 96 approximately", None, False),
    (_I(96), "Final answer: 96 or so", None, False),
    (_I(96), "Final answer: 96 (approximately)", None, False),
    (_I(96), "Final answer: 96 (about)", None, False),
    (_I(96), "Final answer: \\approx 96", None, False),
    (_I(96), "Final answer: x \u2248 96", None, False),
    (_I(96), "Final answer: x ~ 96", None, False),
    (_I(96), "Final answer: 96 \xb1 1", None, False),
    (_I(96), "Final answer: 96 +/- 1", None, False),
    (_F(9, 19), "Final answer: approximately 9/19", None, False),
    (_F(9, 19), "Final answer: about 9/19", None, False),
    (_F(9, 19), "Final answer: ~9/19", None, False),
    (_F(9, 19), "Final answer: roughly 9/19", None, False),
    (_F(9, 19), "Final answer: \u2248 9/19", None, False),
    (_F(9, 19), "Final answer: about 0.4737", None, False),
    (_I(541, code_digits=3), "Final answer: approximately 541", None, False),
    (_I(541, code_digits=3), "Final answer: about 5-4-1", None, False),
    (_I(541, code_digits=3), "Final answer: ~541", None, False),
    (_I(541, code_digits=3), "Final answer: roughly 5, 4, 1", None, False),
    # --- 2. further spellings of an approximation in FRONT of the value (read as the value until 2026-12-08)
    (_I(96), "Final answer: more or less 96", None, False),    # was True
    (_I(96), "Final answer: something like 96", None, False),    # was True
    (_I(96), "Final answer: on the order of 96", None, False),    # was True
    (_I(96), "Final answer: a rough 96", None, False),    # was True
    (_I(96), "Final answer: an approximate 96", None, False),    # was True
    (_I(96), "Final answer: approximately equal to 96", None, False),    # was True
    (_I(96), "Final answer: roughly equal to 96", None, False),    # was True
    (_I(96), "Final answer: about equal to 96", None, False),    # was True
    (_I(96), "Final answer: roughly speaking, 96", None, False),    # was True
    (_I(96), "Final answer: rounded to 96", None, False),    # was True
    (_I(96), "Final answer: rounds to 96", None, False),    # was True
    (_I(96), "Final answer: rounded up to 96", None, False),
    (_I(96), "Final answer: roughly: 96", None, False),    # was True
    (_I(96), "Final answer: approximately: 96", None, False),    # was True
    (_I(96), "Final answer: about: 96", None, False),    # was True
    (_I(96), "Final answer: estimate: 96", None, False),    # was True
    (_I(96), "Final answer: ~= 96", None, False),    # was True
    (_I(96), "Final answer: x ~= 96", None, False),    # was True
    (_I(96), "Final answer: =~ 96", None, False),
    (_I(96), "Final answer: \u223c96", None, False),    # was True
    (_I(96), "Final answer: \u223c 96", None, False),    # was True
    (_I(96), "Final answer: \uff5e96", None, False),    # was True
    (_I(96), "Final answer: \u224a 96", None, False),    # was True
    (_I(96), "Final answer: \u2252 96", None, False),    # was True
    (_F(9, 19), "Final answer: ~= 9/19", None, False),    # was True
    (_F(9, 19), "Final answer: \u223c9/19", None, False),    # was True
    (_F(9, 19), "Final answer: more or less 9/19", None, False),    # was True
    (_F(9, 19), "Final answer: something like 9/19", None, False),    # was True
    # --- 3. ... BEHIND the value: an approximation word that ends its clause, and "rounded"
    (_I(96), "Final answer: 96 about", None, False),    # was True
    (_I(96), "Final answer: 96, about", None, False),    # was True
    (_I(96), "Final answer: 96, about.", None, False),    # was True
    (_I(96), "Final answer: 96 around", None, False),    # was True
    (_I(96), "Final answer: 96, around", None, False),    # was True
    (_I(96), "Final answer: 96, nearly", None, False),    # was True
    (_I(96), "Final answer: 96, almost", None, False),    # was True
    (_I(96), "Final answer: 96 ca.", None, False),    # was True
    (_I(96), "Final answer: 96 circa", None, False),    # was True
    (_I(96), "Final answer: 96, thereabouts", None, False),    # was True
    (_I(96), "Final answer: 96 or thereabout", None, False),    # was True
    (_I(96), "Final answer: 96 rounded", None, False),    # was True
    (_I(96), "Final answer: 96, rounded", None, False),    # was True
    (_I(96), "Final answer: 96, rounded up", None, False),    # was True
    (_I(96), "Final answer: 96-odd", None, False),    # was True
    (_I(96), "Final answer: 96 and change", None, False),    # was True
    (_F(9, 19), "Final answer: 9/19, about", None, False),    # was True
    (_F(9, 19), "Final answer: 9/19 rounded", None, False),    # was True
    # --- 4. ... in a remark in brackets, with and without a tolerance
    (_I(96), "Final answer: 96 (nearly)", None, False),    # was True
    (_I(96), "Final answer: 96 (almost)", None, False),    # was True
    (_I(96), "Final answer: 96 (near)", None, False),    # was True
    (_I(96), "Final answer: 96 (rough)", None, False),    # was True
    (_I(96), "Final answer: 96 (roughly speaking)", None, False),    # was True
    (_I(96), "Final answer: 96 (approximately equal)", None, False),    # was True
    (_I(96), "Final answer: 96 (thereabouts)", None, False),    # was True
    (_I(96), "Final answer: 96 (rounded)", None, False),    # was True
    (_I(96), "Final answer: 96 (rounded up)", None, False),    # was True
    (_I(96), "Final answer: 96 (rounded to the nearest integer)", None, False),    # was True
    (_I(96), "Final answer: 96 (to the nearest ten)", None, False),    # was True
    (_I(96), "Final answer: 96 (\xb11)", None, False),    # was True
    (_I(96), "Final answer: 96 (+-1)", None, False),    # was True
    (_I(96), "Final answer: 96 (+/- 2)", None, False),    # was True
    (_I(96), "Final answer: 96 (rounded to 2 places)", None, False),    # was True
    # --- 5. what must keep passing: the exact value, and an approximation word that qualifies something else
    (_I(96), "Final answer: 96", None, True),
    (_I(96), "Final answer: exactly 96", None, True),
    (_I(96), "Final answer: 96 exactly", None, True),
    (_I(96), "Final answer: precisely 96", None, True),
    (_I(96), "Final answer: 96 (exactly)", None, True),
    (_I(96), "Final answer: 96 (exact)", None, True),
    (_I(96), "Final answer: 96 (about a third of the total)", None, True),
    (_I(96), "Final answer: 96, about a third of the total", None, True),
    (_I(96), "Final answer: 96 - about a third of the total", None, True),
    (_I(96), "Final answer: 96 (roughly a third of the total)", None, True),
    (_I(96), "Final answer: 96, roughly a third of the total", None, True),    # was False
    (_I(96), "Final answer: 96, approximately a third of the total", None, True),    # was False
    (_I(96), "Final answer: 96 (approximately one third of all states)", None, True),
    (_I(96), "Final answer: 96 (nearly a third)", None, True),
    (_I(96), "Final answer: 96, nearly all of them", None, True),
    (_I(96), "Final answer: 96 (almost all states)", None, True),
    (_I(96), "Final answer: 96 arrangements around the circle", None, True),
    (_I(96), "Final answer: 96 ways around the table", None, True),
    (_I(96), "Final answer: 96 rounds", None, True),
    (_I(96), "Final answer: 96 hours (about four days)", None, True),
    (_I(96), "Final answer: 96 hours, about four days", None, True),
    (_I(96), "Final answer: 96 (near the upper end of the range)", None, True),
    (_I(96), "Final answer: 96 moves, about half of them forced", None, True),
    (_I(96), "Final answer: 96 (not approximately)", None, True),
    (_I(96), "Final answer: 96 - no approximation", None, True),
    (_I(96), "Final answer: 96 odd numbers", None, True),
    (_I(96), "Final answer: probably 96", None, True),
    (_I(96), "Final answer: 96, I think", None, True),
    (_I(96), "Final answer: 96?", None, True),
    (_I(96), "Final answer: The count stated above equals 96", None, True),
    (_F(9, 19), "Final answer: 9/19", None, True),
    (_F(9, 19), "Final answer: 18/38", None, True),
    (_F(9, 19), "Final answer: exactly 9/19", None, True),
    (_F(9, 19), "Final answer: 9/19 (about 0.47)", None, True),
    (_F(9, 19), "Final answer: 9/19 \u2248 0.4737", None, True),
    (_F(9, 19), "Final answer: 9/19 ~ 0.4737", None, True),
    (_F(9, 19), "Final answer: 9/19 ~= 0.4737", None, True),
    (_F(9, 19), "Final answer: 9/19, about 47%", None, True),
    (_F(9, 19), "Final answer: 9/19 (roughly 0.474)", None, True),
    (_F(9, 19), "Final answer: 9/19 (i.e. about 47%)", None, True),
    (_I(541, code_digits=3), "Final answer: 541", None, True),
    (_I(541, code_digits=3), "Final answer: exactly 541", None, True),
    (_I(541, code_digits=3), "Final answer: 5, 4, 1", None, True),
    # --- 6. the sign of \cong (U+2245, "approximately equal to") approximates - unless a modulus follows on the line:
    #        there it is the congruence sign of "N \cong 747 (mod 2205)" (it was that everywhere until 2026-12-08)
    (_I(96), "Final answer: \u2245 96", None, False),    # was True
    (_I(96), "Final answer: \\cong 96", None, False),    # was True
    (_I(96), "Final answer: x \u2245 96", None, False),    # was True
    (_I(96), "Final answer: x \\cong 96", None, False),    # was True
    (_F(9, 19), "Final answer: \u2245 9/19", None, False),    # was True
    (_I(96), "Final answer: N \u2245 96 (mod 2205)", None, True),
    (_I(96), "Final answer: N \\cong 96 \\pmod{2205}", None, True),
    (_I(96), "Final answer: N \u2245 96 modulo 2205", None, True),
    (_I(96), "Final answer: N \u2261 96 (mod 2205)", None, True),
    (_F(9, 19), "Final answer: 9/19 \u2245 0.4737", None, True),
]
CHECKER_CASES += REVIEW4_CASES
# <<< REVIEW4_CASES

# >>> LEFTOVER4_CASES
# ----------------------------------------------------------------------------------------------
# The leftovers of the fourth review (2026-12-08): the review of this suite's repair listed spellings of an
# approximation or of a bound, next to the ones of REVIEW4_CASES, that still read as the value. Group 1 holds
# them and their nearest neighbours: every line marked "was True" passed on the checker as it stood before the pass of 2026-12-09. Group 2 must keep passing: the exact value next to the very words the new patterns
# look for, with units and with thousands separators.
# ----------------------------------------------------------------------------------------------
LEFTOVER4_CASES = [
    # --- 1. closed: rounding in words, "approximately =", "of the order of", a closing tilde, the rarer signs,
    #        a tolerance in brackets, "ish" behind a blank, misspelled "approx", "something"
    (_I(96), "Final answer: 96 to the nearest integer", None, False),    # was True
    (_I(96), "Final answer: 96 to the nearest whole number", None, False),    # was True
    (_I(96), "Final answer: 96 hours to the nearest hour", None, False),    # was True
    (_I(96), "Final answer: 96 to the closest integer", None, False),    # was True
    (_I(96), "Final answer: 96 (nearest integer)", None, False),    # was True
    (_I(96), "Final answer: 96 (closest whole number)", None, False),    # was True
    (_I(96), "Final answer: 96 after rounding", None, False),    # was True
    (_I(96), "Final answer: 96, after rounding", None, False),    # was True
    (_I(96), "Final answer: 96 (after rounding)", None, False),    # was True
    (_I(96), "Final answer: 96 with rounding", None, False),    # was True
    (_I(96), "Final answer: approximately = 96", None, False),    # was True
    (_I(96), "Final answer: approx = 96", None, False),    # was True
    (_I(96), "Final answer: about = 96", None, False),    # was True
    (_I(96), "Final answer: N approximately = 96", None, False),    # was True
    (_I(96), "Final answer: of the order of 96", None, False),    # was True
    (_I(96), "Final answer: in the order of 96", None, False),    # was True
    (_I(96), "Final answer: 96 ~", None, False),    # was True
    (_I(96), "Final answer: 96~", None, False),    # was True
    (_I(96), "Final answer: 96 hours ~", None, False),    # was True
    (_I(96), "Final answer: 96 \u2248", None, False),    # was True
    (_I(96), "Final answer: 96 (~)", None, False),    # was True
    (_I(96), "Final answer: 96 (\u2248)", None, False),    # was True
    (_I(96), "Final answer: \u2249 96", None, False),    # was True
    (_I(96), "Final answer: \u2247 96", None, False),    # was True
    (_I(96), "Final answer: \u2244 96", None, False),    # was True
    (_I(96), "Final answer: \u2241 96", None, False),    # was True
    (_I(96), "Final answer: \u2246 96", None, False),    # was True
    (_I(96), "Final answer: \u224b 96", None, False),    # was True
    (_I(96), "Final answer: \u2242 96", None, False),    # was True
    (_I(96), "Final answer: \u224c 96", None, False),    # was True
    (_I(96), "Final answer: \u224d 96", None, False),    # was True
    (_I(96), "Final answer: \u2250 96", None, False),    # was True
    (_I(96), "Final answer: N \u2250 96", None, False),    # was True
    (_I(96), "Final answer: \u226b 96", None, False),    # was True
    (_I(96), "Final answer: \u226a 96", None, False),    # was True
    (_I(96), "Final answer: x \u226b 96", None, False),    # was True
    (_I(96), "Final answer: 96 (within 1)", None, False),    # was True
    (_I(96), "Final answer: 96 (within 5%)", None, False),    # was True
    (_I(96), "Final answer: 96 (+1/-1)", None, False),    # was True
    (_I(96), "Final answer: 96 (+2/-3)", None, False),    # was True
    (_I(96), "Final answer: 96 ish", None, False),    # was True
    (_I(96), "Final answer: 96 -ish", None, False),    # was True
    (_I(96), "Final answer: aprox 96", None, False),    # was True
    (_I(96), "Final answer: aprox. 96", None, False),    # was True
    (_I(96), "Final answer: appr. 96", None, False),    # was True
    (_I(96), "Final answer: apprx 96", None, False),    # was True
    (_I(96), "Final answer: apx 96", None, False),    # was True
    (_I(96), "Final answer: 96 something", None, False),    # was True
    (_I(96), "Final answer: 96-something", None, False),    # was True
    (_F(9, 19), "Final answer: \u2249 9/19", None, False),    # was True
    (_F(9, 19), "Final answer: 9/19 ~", None, False),    # was True
    (_F(9, 19), "Final answer: approximately = 9/19", None, False),    # was True
    (_F(9, 19), "Final answer: 9/19 after rounding", None, False),    # was True
    (_F(9, 19), "Final answer: of the order of 9/19", None, False),    # was True
    # --- 2. what must keep passing: the exact value, next to the words those patterns look for
    (_I(96), "Final answer: 96", None, True),
    (_I(96), "Final answer: exactly 96", None, True),
    (_I(96), "Final answer: = 96", None, True),
    (_I(96), "Final answer: exactly = 96", None, True),
    (_I(96), "Final answer: N = 96", None, True),
    (_I(96), "Final answer: 96 hours", None, True),
    (_I(96), "Final answer: 96 minutes", None, True),
    (_I(96), "Final answer: 96 arrangements", None, True),
    (_I(96), "Final answer: 96 (within the 100-step limit)", None, True),
    (_I(96), "Final answer: 96 (within the limit)", None, True),
    (_I(96), "Final answer: 96 (nearest town first)", None, True),
    (_I(96), "Final answer: 96 moves (closest pile first)", None, True),
    (_I(96), "Final answer: 96 (no rounding needed)", None, True),
    (_I(96), "Final answer: 96 (order of the group)", None, True),
    (_I(96), "Final answer: 96, the order of the group", None, True),
    (_I(96), "Final answer: the order is 96", None, True),
    (_I(96), "Final answer: 96 (in the order given)", None, True),
    (_I(96), "Final answer: 96 (+1 from the last step)", None, True),
    (_I(96), "Final answer: 96 (95 + 1)", None, True),
    (_I(96), "Final answer: 96 (much greater than 50)", None, True),
    (_I(96), "Final answer: 96 fish", None, True),
    (_I(96), "Final answer: 96 dishes", None, True),
    (_I(96), "Final answer: 96 apex nodes", None, True),
    (_I(96), "Final answer: 96, something the enumeration confirms", None, True),
    (_I(96), "Final answer: N \u2261 96 (mod 2205)", None, True),
    (_I(1296), "Final answer: 1296", None, True),
    (_I(1296), "Final answer: 1,296", None, True),
    (_I(1296), "Final answer: 1 296", None, True),
    (_I(1296), "Final answer: = 1,296", None, True),
    (_I(1296), "Final answer: exactly 1,296 ways", None, True),
    (_I(2350000), "Final answer: 2,350,000", None, True),
    (_I(2350000), "Final answer: exactly 2,350,000 states", None, True),
    (_F(9, 19), "Final answer: 9/19", None, True),
    (_F(9, 19), "Final answer: = 9/19", None, True),
    (_F(9, 19), "Final answer: 9/19 ~ 0.4737", None, True),
    (_F(9, 19), "Final answer: 9/19 \u2248 0.4737", None, True),
    (_F(9, 19), "Final answer: 9/19 (to the nearest thousandth 0.474)", None, True),
]
CHECKER_CASES += LEFTOVER4_CASES
# <<< LEFTOVER4_CASES

# >>> FINAL4_CASES
# ----------------------------------------------------------------------------------------------
# The final check of the fourth round (2026-12-09): a completeness critic probed the neighbours of LEFTOVER4_CASES
# and found further spellings of an approximation in plain English that still read as the value: misspelled
# "appx", an approximation word in front of a noun that stands for the answer ("approximate value: 96"), "near
# to", "nigh on", rounding said as a condition or a result ("96 if rounded", "rounding gives 96"), a number of
# significant figures or decimal places, and "close" behind the value. Group 1 holds them: every line marked
# "was True" passed on the checker as it stood before that check. Group 2 must keep passing: the exact value
# next to the words the new patterns look for.
# ----------------------------------------------------------------------------------------------
FINAL4_CASES = [
    # --- 1. closed
    (_I(96), 'Final answer: appx 96', None, False),    # was True
    (_I(96), 'Final answer: appx. 96', None, False),    # was True
    (_I(96), 'Final answer: approximate value: 96', None, False),    # was True
    (_I(96), 'Final answer: approximate value 96', None, False),    # was True
    (_I(96), 'Final answer: the approximate value is 96', None, False),    # was True
    (_I(96), 'Final answer: approximate answer: 96', None, False),    # was True
    (_I(96), 'Final answer: a rough figure of 96', None, False),    # was True
    (_I(96), 'Final answer: estimated total: 96', None, False),    # was True
    (_I(96), 'Final answer: near to 96', None, False),    # was True
    (_I(96), 'Final answer: nigh on 96', None, False),    # was True
    (_I(96), 'Final answer: rounding gives 96', None, False),    # was True
    (_I(96), 'Final answer: 96 if rounded', None, False),    # was True
    (_I(96), 'Final answer: 96 hours if rounded', None, False),    # was True
    (_I(96), 'Final answer: 96 once rounded', None, False),
    (_I(96), 'Final answer: 96 to two significant figures', None, False),    # was True
    (_I(96), 'Final answer: 96 to 2 significant figures', None, False),
    (_I(96), 'Final answer: 96 to two decimal places', None, False),    # was True
    (_I(96), 'Final answer: 96 (close)', None, False),    # was True
    (_I(96), 'Final answer: 96 (close enough)', None, False),    # was True
    (_I(96), 'Final answer: 96, close enough', None, False),    # was True
    (_I(96), 'Final answer: 96 hours, close enough', None, False),    # was True
    (_F(9, 19), 'Final answer: appx 9/19', None, False),    # was True
    (_F(9, 19), 'Final answer: near to 9/19', None, False),    # was True
    (_F(9, 19), 'Final answer: 9/19 to two significant figures', None, False),    # was True
    (_F(9, 19), 'Final answer: approximate value: 9/19', None, False),    # was True
    # --- 2. what must keep passing
    (_I(96), 'Final answer: 96', None, True),
    (_I(96), 'Final answer: the value is 96', None, True),
    (_I(96), 'Final answer: value: 96', None, True),
    (_I(96), 'Final answer: the count is 96', None, True),
    (_I(96), 'Final answer: the total is 96', None, True),
    (_I(96), 'Final answer: the exact value is 96', None, True),
    (_I(96), 'Final answer: 96 closed walks', None, True),
    (_I(96), 'Final answer: 96 (closed walks only)', None, True),
    (_I(96), 'Final answer: 96 (no rounding needed)', None, True),
    (_I(96), 'Final answer: 96 (not rounded)', None, True),
    (_I(96), 'Final answer: 96 nearby nodes', None, True),
    (_I(96), 'Final answer: 96 significant states', None, True),
    (_I(96), 'Final answer: 96 (two decimal places are not needed)', None, True),
    (_I(96), 'Final answer: 96 rounds', None, True),
    (_I(96), 'Final answer: 96 (after 12 rounds)', None, True),
    (_I(1296), 'Final answer: 1,296', None, True),
    (_I(1296), 'Final answer: the value is 1,296', None, True),
    (_F(9, 19), 'Final answer: 9/19', None, True),
    (_F(9, 19), 'Final answer: the value is 9/19', None, True),
    (_F(9, 19), 'Final answer: the exact value is 9/19', None, True),
]
CHECKER_CASES += FINAL4_CASES
# <<< FINAL4_CASES

# ACCEPT_BARE_VALUE is the owner's switch for responses without any marker (off: they fail).
BARE_CASES = [
    (_I(42), "42", True), (_I(42), "**42**", True), (_I(42), "\\boxed{42}", True), (_I(42), "42.", True),
    (_I(42), "<think>long reasoning, 41?</think>\n\n42\n", True), (_I(1234), "1,234", True),
    (_F(9, 19), "$\\frac{9}{19}$", True), (_L("Ada", NAMES), "Ada", True), (_L("S3", STEPS), "S3", True),
    (_I(42), "41", False), (_I(42), "The answer is 42.", False), (_I(42), "42\n43", False),
    (_I(42), "41 or 42", False), (_I(42), "Some work.\n42", False), (_I(42), "x = 42", False),
    (_L("Ada", NAMES), "Ada or Ben", False), (_I(42), "Final answer: 41", False),
]


# Fourth external review (2026-12-08, finding 3.4): a recorded token budget that is not positive.
# Until then this checker skipped meta.num_predict -1 ("no limit") and graded the row under the
# budget of the test, while three other v2 checkers compared the token count with -1 and called
# every such row cut. One rule in all five now: the row is damaged - it was not generated under the
# suite's budget -, the value is never compared with the token count and nothing falls back.
NOT_A_BUDGET = (-1, 0, "-1", -1.0)
BUDGET_KEYS = ("num_predict", "n_predict", "max_tokens")
SIBLING_CHECKER = os.path.join(HERE, "..", "text", "checker.py")


def _function_source(path, names):
    """{name: the statements of that top-level function, as a dump of its syntax tree without the
    docstring} for the functions `names` of the Python file `path`."""
    import ast
    with io.open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    out = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            body = node.body[1:] if ast.get_docstring(node) is not None else node.body
            out[node.name] = "\n".join(ast.dump(stmt) for stmt in body)
    return out


def test_no_count_of_tokens(t, wrapper):
    """A number that is no count of tokens, where a count or a budget should stand (the pass of 2026-12-09). The rule of the five v2 checkers: a whole number is a count or a budget
    only below checker.COUNT_LIMIT (10**12) in magnitude, and text is one when it holds at most 12 of
    the digits 0-9 with an optional sign and blanks around them. Until that pass this checker had no
    bound: it took 10**12 for a budget, and a recorded budget of 400 digits - JSON can carry one - ended
    damaged(), grade_one(), budget() and stop_kind() with an OverflowError; the text "\\x1f48\\x1f" ended
    them with a ValueError. Every value is put through json, as a results file would hand it over."""
    limit = getattr(checker, "COUNT_LIMIT", None)
    check(limit == 10 ** 12, "checker.COUNT_LIMIT is 10**12, the bound of the five v2 checkers (%r)" % (limit,))
    limit = 10 ** 12
    no_count = (limit, limit + 1, -limit, 2 ** 63, -(2 ** 63), 10 ** 400, -(10 ** 400), 1e12, 1e300, -1e300,
                float("inf"), float("-inf"), float("nan"), "9" * 13, "1" + "0" * 12, "9" * 400, "-" + "9" * 400, "9" * 5000,
                "\x1f48\x1f", "\xa048\xa0", "\u0664\u0668", "Infinity", "NaN")
    show = lambda v: repr(v) if len(repr(v)) <= 24 else "%s... (%d characters)" % (repr(v)[:8], len(repr(v)))
    for value in no_count:
        for where in ("eval_count",) + BUDGET_KEYS:
            if where == "eval_count":
                row = {"eval_count": value, "meta": {"num_predict": 48000, "done_reason": "stop"}}
            else:
                row = {"eval_count": 900, "meta": {where: value, "done_reason": "stop"}}
            row = json.loads(json.dumps(row))
            read = row["eval_count"] if where == "eval_count" else row["meta"][where]
            want = "%s %r is not a whole number" % (where if where == "eval_count" else "meta." + where, read)
            try:
                got = (checker.damaged(row), grade_one(t, REF42, row), checker.budget(t, row), checker.stop_kind(t, row, REF42),
                       checker.is_aborted(row, REF42), checker.is_truncated(t, row, REF42))
            except Exception as e:                                     # the point of the check: nothing may raise
                got = ("RAISED %s: %s" % (type(e).__name__, str(e)[:60]), (None, ""), None, None, None, None)
            check(got[0] == want and got[1] == (False, wrapper % want) and (where == "eval_count" or (got[2] is None and got[3] != "cap")),
                  "%s = %s is no count of tokens: the row is damaged, named '... is not a whole number', the reference answer in "
                  "it fails by that name, nothing raises, and such a budget is never a budget or a cap (got %s / %s / budget %r / "
                  "stop kind %r)" % (where, show(value), str(got[0])[-50:], str(got[1][1])[-60:], got[2], got[3]))
    for value, n in ((limit - 1, limit - 1), ("9" * 12, limit - 1), (1e11, 10 ** 11), ("0" * 11 + "7", 7), (" 48000\n", 48000)):
        row = json.loads(json.dumps({"eval_count": 900, "meta": {"max_tokens": value, "done_reason": "stop"}}))
        check(checker.damaged(row) is None and checker.budget(t, row) == n and checker.damaged({"eval_count": value}) is None
              and grade_one(t, REF42, row)[0] == (n > 900),
              "a whole number below 10**12 (%s) is read as before: a count, and the budget %d (the reference answer at 900 "
              "tokens passes under it exactly when it is above 900)" % (show(value), n))
    for value in (-(limit - 1), "-" + "9" * 12):
        check(checker.damaged({"meta": {"n_predict": value}}) == "meta.n_predict %r is not a positive budget" % (value,)
              and checker.damaged({"eval_count": value}) == "eval_count %r is negative" % (value,),
              "a negative whole number above -10**12 (%s) is a whole number: no positive budget, and as a token count "
              "it is negative" % show(value))
    # A token count BELOW ZERO (finding 3.1 of the external review of 2026-12-09): a whole number, and no count
    # an engine gave; 0 stays a count. (Old: damaged() answered nothing for -5 and the answer in such a row passed.)
    for value in (-1, -5, "-5", -1.0, " -5 "):
        row = json.loads(json.dumps({"eval_count": value, "meta": {"num_predict": 48000, "done_reason": "stop"}}))
        want = "eval_count %r is negative" % (value,)
        got = (checker.damaged(row), grade_one(t, REF42, row))
        check(got[0] == want and got[1] == (False, wrapper % want),
              "a token count of %r is below zero: the row is damaged, named 'eval_count ... is negative', and the reference "
              "answer in it fails by that name (got %r / %r)" % (value, got[0], got[1][1]))
    for value in (0, "0", 0.0, "-0", -0.0):
        row = {"eval_count": value, "meta": {"num_predict": 48000, "done_reason": "stop"}}
        check(checker.damaged(row) is None,
              "a token count of zero (%r) is a count: the row is not damaged (got %r)" % (value, checker.damaged(row)))
    cells_z, errors_z = checker.score({"t42": t}, [
        {"model": "m", "test_id": "t42", "response": REF42, "eval_count": -5, "meta": {"num_predict": 48000, "done_reason": "stop"}},
        {"model": "n", "test_id": "t42", "response": REF42, "eval_count": 900, "meta": {"num_predict": 48000, "done_reason": "stop"}}])
    check("is damaged" in errors_z.get("m", {}).get("t42", "") and "eval_count -5 is negative" in errors_z["m"]["t42"] and "m" not in cells_z
          and cells_z.get("n", {}).get("t42", {}).get("frac") == 1.0,
          "score(): a cell with a row whose token count is -5 is an error, by name, and is in no sum; the other cell is "
          "scored (%r)" % (errors_z,))
    cells, errors = checker.score({"t42": t}, [
        {"model": "m", "test_id": "t42", "response": REF42, "eval_count": 900, "meta": {"num_predict": 10 ** 400, "done_reason": "stop"}},
        {"model": "o", "test_id": "t42", "response": REF42, "eval_count": float("inf"), "meta": {"num_predict": 48000, "done_reason": "stop"}},
        {"model": "n", "test_id": "t42", "response": REF42, "eval_count": 900, "meta": {"num_predict": 48000, "done_reason": "stop"}}])
    check(all("is damaged" in errors.get(m, {}).get("t42", "") and "is not a whole number" in errors[m]["t42"] and m not in cells
              for m in ("m", "o")) and cells.get("n", {}).get("t42", {}).get("frac") == 1.0,
          "score(): a cell with a row whose recorded budget has 400 digits, or whose token count is Infinity, is an error, "
          "by name, and is in no sum; the other cell is scored (%r)" % (dict((m, str(e)[-60:]) for m, e in errors.items()),))


def test_budget_not_positive():
    t = dict(_I(42), id="t42")
    wrapper = "damaged row: %s - whether the generation finished cannot be told"
    for key in BUDGET_KEYS:
        for value in NOT_A_BUDGET:
            want = "meta.%s %r is not a positive budget" % (key, value)
            for count in (900, 0, 48000, 60000, None):
                row = {"eval_count": count, "meta": {key: value, "done_reason": "stop"}}
                ok, why = grade_one(t, REF42, row)
                check(checker.damaged(row) == want and not ok and why == wrapper % want,
                      "a row with meta.%s %r (token count %r) is damaged, by that name, and is not graded as a finished "
                      "generation: %r / %r" % (key, value, count, checker.damaged(row), why))
                check(checker.budget(t, row) is None and checker.stop_kind(t, row, REF42) != "cap",
                      "meta.%s %r is no budget: it is not compared with the token count %r as a cap, and budget() does not "
                      "fall back to the test's %d (got budget %r, stop kind %r)"
                      % (key, value, count, t["budget_tokens"], checker.budget(t, row), checker.stop_kind(t, row, REF42)))
    row = {"eval_count": 900, "meta": {"num_predict": 48000, "max_tokens": -1, "done_reason": "stop"}}
    check(checker.damaged(row) == "meta.max_tokens -1 is not a positive budget" and checker.budget(t, row) is None
          and not grade_one(t, REF42, row)[0],
          "a budget that is not positive under one key damages the row although another key holds a budget")
    for value, n in ((1, 1), ("48000", 48000), (48000.0, 48000), (" 20000 ", 20000)):
        row = {"eval_count": 0, "meta": {"n_predict": value, "done_reason": "stop"}}
        check(checker.damaged(row) is None and checker.budget(t, row) == n,
              "a positive whole budget (%r) is that budget: damaged %r, budget %r" % (value, checker.damaged(row), checker.budget(t, row)))
    check(checker.budget(t, {"eval_count": 900, "meta": {}}) == 48000 and checker.budget({}, {"meta": {}}) is None
          and checker.budget({"budget_tokens": -1}, None) is None and checker.budget(t, {"meta": {"num_predict": "48,000"}}) is None,
          "budget(): the budget of the test only when the row records none; a test budget that is not positive, or a "
          "recorded one that cannot be read, is no budget")
    cells, errors = checker.score({"t42": t}, [
        {"model": "m", "test_id": "t42", "response": REF42, "eval_count": 900, "meta": {"num_predict": -1, "done_reason": "stop"}},
        {"model": "n", "test_id": "t42", "response": REF42, "eval_count": 900, "meta": {"num_predict": 48000, "done_reason": "stop"}}])
    check("is damaged" in errors.get("m", {}).get("t42", "") and "not a positive budget" in errors["m"]["t42"] and "m" not in cells
          and cells.get("n", {}).get("t42", {}).get("frac") == 1.0,
          "score(): a cell with a row whose recorded budget is -1 is an error, by name, and is in no sum (%r)" % (errors,))
    test_no_count_of_tokens(t, wrapper)
    # damaged() is one function in the five checkers of bench/v2; the text suite's is compared here
    # statement by statement (bench/v2/selftest_aggregate_v2.py compares all five on rows)
    names = ("damaged", "budget")
    mine = _function_source(os.path.join(HERE, "checker.py"), names)
    if os.path.exists(SIBLING_CHECKER):
        theirs = _function_source(SIBLING_CHECKER, names)
        check(set(mine) == set(names) and mine == theirs,
              "damaged() and budget() of this checker and of bench/v2/text/checker.py are the same statements (differ: %s)"
              % sorted(n for n in names if mine.get(n) != theirs.get(n)))
    else:
        print("   NOTE: bench/v2/text/checker.py is not next to this suite - that its damaged() is this one was not compared")


def test_checker():
    print("A. checker: %d rendering cases, %d of them from the 2026-12-05 repair, %d from the third review of 2026-12-06, "
          "%d from the review of its repair, 2026-12-07, %d from the second repair after it, %d from the fourth review "
          "of 2026-12-08, %d from its leftovers and %d from the final check of 2026-12-09 (normaliser: %s)"
          % (len(CHECKER_CASES), len(REPAIR_CASES), len(ROUND3_CASES), len(REVIEW3_CASES), len(REPAIR3_CASES),
             len(REVIEW4_CASES), len(LEFTOVER4_CASES), len(FINAL4_CASES), checker.NORMALIZER))
    for t, resp, row, want in CHECKER_CASES:
        ok, why = grade_one(t, resp, row)
        check(ok == want, "checker case %r on %s %s: want %s, got %s (%s)"
              % (resp, t["verify_type"], t["expected"], "PASS" if want else "FAIL", "PASS" if ok else "FAIL", why))
    # the reason of an unfinished generation names which of the three kinds it was
    for kind, row in sorted(UNFINISHED.items()):
        ok, why = grade_one(_I(42), REF42, row)
        check(checker.stop_kind(_I(42), row, REF42) == kind and not ok and why.startswith("unfinished (%s): " % kind),
              "an unfinished generation (%s) fails and its reason names the kind: %r" % (kind, why))
    check(checker.stop_kind(_I(42), FINISHED, REF42) is None and checker.stop_kind(_I(42), None, REF42) is None,
          "a finished row, and no row at all, have no stop kind")
    ok, why = grade_one(_I(42), REF42, UNFINISHED["aborted"])
    check("reply_cut=repeat_guard" in why, "the reason of an aborted generation quotes the runner's reply_cut: %r" % why)
    # Second repair of 2026-12-07: a token count or a recorded budget that is not a whole number. The
    # row was graded as a finished generation (all of these passed); now it is damaged, by name.
    for what, row in (("eval_count '48,000'", {"eval_count": "48,000", "meta": {"num_predict": 48000, "done_reason": "stop"}}),
                      ("eval_count '48000.0' as a string", {"eval_count": "48000.0", "meta": {"num_predict": 48000, "done_reason": "stop"}}),
                      ("eval_count 'abc'", {"eval_count": "abc", "meta": {"num_predict": 48000}}),
                      ("eval_count []", {"eval_count": [], "meta": {"num_predict": 48000}}),
                      ("eval_count 900.5", {"eval_count": 900.5, "meta": {"num_predict": 48000, "done_reason": "stop"}}),
                      ("eval_count true", {"eval_count": True, "meta": {"num_predict": 48000, "done_reason": "stop"}}),
                      ("meta.num_predict '1000.0'", {"eval_count": 2000, "meta": {"num_predict": "1000.0", "done_reason": "stop"}})):
        ok, why = grade_one(_I(42), REF42, row)
        check(not ok and why.startswith("damaged row: ") and checker.damaged(row),
              "a row with %s is damaged and is not graded as a finished generation: %r" % (what, why))
    for what, row in (("eval_count '900' as a string", {"eval_count": "900", "meta": {"num_predict": 48000, "done_reason": "stop"}}),
                      ("eval_count 900.0", {"eval_count": 900.0, "meta": {"num_predict": 48000, "done_reason": "stop"}}),
                      ("meta.num_predict '48000' as a string", {"eval_count": 900, "meta": {"num_predict": "48000", "done_reason": "stop"}}),
                      ("meta.num_predict 48000.0", {"eval_count": 900, "meta": {"num_predict": 48000.0, "done_reason": "stop"}}),
                      ("meta.n_predict 48000 and no num_predict", {"eval_count": 900, "meta": {"n_predict": 48000, "done_reason": "stop"}}),
                      ("no eval_count, a stop reason", {"meta": {"num_predict": 48000, "done_reason": "stop"}})):
        ok, why = grade_one(_I(42), REF42, row)
        check(ok and checker.damaged(row) is None, "a row with %s is a finished generation: %r" % (what, why))
    ok, why = grade_one(_I(42), REF42, {"eval_count": "48000", "meta": {"num_predict": 48000, "done_reason": "stop"}})
    check(not ok and why.startswith("unfinished (cap): "), "a count at the budget written as a string is the budget: %r" % why)
    test_budget_not_positive()
    t42 = dict(_I(42), id="t42")
    cells, errors = checker.score({"t42": t42}, [
        {"model": "m", "test_id": "t42", "response": REF42, "eval_count": "48,000", "meta": {"num_predict": 48000, "done_reason": "stop"}},
        {"model": "n", "test_id": "t42", "response": REF42, "eval_count": 900, "meta": {"num_predict": 48000, "done_reason": "stop"}}])
    check("is damaged" in errors.get("m", {}).get("t42", "") and "m" not in cells and cells.get("n", {}).get("t42", {}).get("frac") == 1.0,
          "score(): a cell with a damaged row is an error, by name, and is in no sum; the other cells are scored (%r)" % (errors,))
    check(checker.ACCEPT_BARE_VALUE is False, "ACCEPT_BARE_VALUE is off: a response without a final-answer line fails")
    for t, resp, want in BARE_CASES:
        ok, why = grade_one(t, resp)
        check(not ok or "Final answer" in resp, "switch off: marker-less response %r fails (%s)" % (resp, why))
    checker.ACCEPT_BARE_VALUE = True
    try:
        for t, resp, want in BARE_CASES:
            ok, why = grade_one(t, resp)
            check(ok == want, "switch on: bare-value response %r: want %s, got %s (%s)" % (resp, want, ok, why))
        ok, why = grade_one(_I(42), "42", UNFINISHED["cap"])
        check(not ok and why.startswith("unfinished (cap)"), "switch on: an unfinished bare value still fails (%s)" % why)
    finally:
        checker.ACCEPT_BARE_VALUE = False


# ----------------------------------------------------------------------------------------------
# B. contract
# ----------------------------------------------------------------------------------------------

REQUIRED = ["id", "title", "category", "difficulty", "prompt", "verify_type", "expected", "budget_tokens", "num_ctx"]
CATEGORIES = {"deduction", "counting", "probability", "number theory", "graph", "game", "scheduling", "ordering",
              "proof-check"}


# what each kind of instance set looks like on disk: (tests file, reference directory)
SETS = {"public": gen.PLACES["public"], "live": gen.PLACES["live"]}
FRACTION_ASK = "written as a single fraction a/b (it does not have to be in lowest terms)"


def test_contract(suite, name, kind):
    tests = suite["tests"]
    print("B. contract of %s: %d tasks, seed %s (%s), instance set %s"
          % (name, len(tests), suite.get("seed"), suite.get("set"), suite.get("instance_set")))
    check(suite.get("suite") == "reasoning" and suite.get("benchmark") == gen.BENCHMARK == "v2.0",
          "%s: header names the suite and the task set (suite=reasoning, benchmark=v2.0)" % name)
    check("protocol" not in suite, "%s: the header carries no protocol version (the version of the scoring rules is "
          "bench/scoring.PROTOCOL_VERSION and is not a property of a task set)" % name)
    check(suite.get("set") == kind, "%s: the header field 'set' is %r (found %r)" % (name, kind, suite.get("set")))
    check(suite.get("instance_set") == gen.instance_id(tests),
          "%s: instance_set is the hash of the tests as they stand (a hand-edited file would not match)" % name)
    if kind == "live":
        check(suite.get("seed") == "live-" + str(suite.get("instance_set")) and not isinstance(suite.get("seed"), int),
              "%s: a live set names itself by its content hash and does not carry its seed" % name)
    else:
        check(isinstance(suite.get("seed"), int) and not isinstance(suite.get("seed"), bool),
              "%s: the header carries an integer seed" % name)
        if kind == "public":
            check(suite.get("seed") == gen.PUBLIC_SEED, "%s: the public set is built from gen.PUBLIC_SEED" % name)
    check(len(tests) == 28, "28 tasks expected, found %d" % len(tests))
    check(len(set(t["id"] for t in tests)) == len(tests), "task ids are unique")
    for t in tests:
        tid = t.get("id", "?")
        for k in REQUIRED:
            check(k in t, "%s: field %s present" % (tid, k))
        check(t["difficulty"] in (1, 2, 3, 4, 5), "%s: difficulty in 1..5" % tid)
        check(t["budget_tokens"] == 48000, "%s: uniform reasoning budget of 48000 tokens" % tid)
        est_prompt_tokens = len(t["prompt"]) // 2 + 64          # deliberately pessimistic (2 chars per token)
        check(est_prompt_tokens + t["budget_tokens"] <= t["num_ctx"] <= 81920,
              "%s: num_ctx %d covers prompt (~%d) + budget and stays <= 81920" % (tid, t["num_ctx"], est_prompt_tokens))
        check(t["num_ctx"] == tests[0]["num_ctx"], "%s: one num_ctx for the whole suite" % tid)
        check(t["verify_type"] in checker.GRADERS, "%s: verify_type known to the checker" % tid)
        check(t["category"] in CATEGORIES, "%s: category %r" % (tid, t["category"]))
        check("Final answer: <value>" in t["prompt"] and t["prompt"].rstrip().endswith("."),
              "%s: prompt ends with the final-line instruction" % tid)
        check(all(ord(c) < 128 for c in t["prompt"]),
              "%s: prompt is pure ASCII (a transport that is not UTF-8 clean cannot corrupt it)" % tid)
        check(t["prompt"].count("Final answer") == 1, "%s: the marker phrase occurs once, in the instruction" % tid)
        # No instruction about the form of the answer that the checker does not enforce. What the
        # footer asks for: one integer in digits (words are not read, a second value fails), exactly
        # one label (two labels fail), the exact value of a fraction - NOT lowest terms.
        foot = t["prompt"][t["prompt"].rindex("Final answer: <value>"):]
        if t["verify_type"] == "label":
            check(t["expected"] in t.get("labels", []), "%s: expected label is one of the listed labels" % tid)
            check(all(lab in t["prompt"] for lab in t["labels"]), "%s: every label is named in the prompt" % tid)
            check("is exactly one of: " + ", ".join(t["labels"]) + "." in foot, "%s: the footer lists the labels" % tid)
            # "restates": the predicates with which the task's own question is answered as a sentence.
            # They must BE the question of the prompt, and a "which owner ...?" task must carry them.
            asks = "Question: which owner " in t["prompt"]
            check(asks == bool(t.get("restates")), "%s: a 'which owner ...?' task, and only such a task, carries 'restates'" % tid)
            if t.get("restates"):
                check(isinstance(t["restates"], list) and ("Question: which owner %s?" % t["restates"][0]) in t["prompt"]
                      and t["restates"][1:] == ["'s house", "'s house is " + t["restates"][0][len("lives in "):]],
                      "%s: 'restates' is the predicate of the prompt's question (and its two possessive forms)" % tid)
        else:
            check("restates" not in t, "%s: only label tasks carry 'restates'" % tid)
        if t["verify_type"] == "integer":
            check("is a single integer written in digits." in foot, "%s: the footer asks for one integer in digits" % tid)
        if t["verify_type"] == "fraction":
            n, d = t["expected"]
            from math import gcd
            check(d > 0 and gcd(n, d) == 1, "%s: expected fraction is stored reduced" % tid)
            check(FRACTION_ASK in foot and "reduced" not in t["prompt"].lower() and "a rounded value is not" in foot,
                  "%s: the prompt asks for the exact value and does not ask for a reduced fraction" % tid)
            for resp, want in (("%d/%d" % (n, d), True), ("%d/%d" % (3 * n, 3 * d), True),
                               ("%.4f" % (n / d), (10000 * n) % d == 0), ("about %.2f" % (n / d), False)):
                ok, why = grade_one(t, "Final answer: " + resp)
                check(ok == want, "%s: the checker does what the footer says about fractions and decimals" % tid,
                      "(%r: want %s, got %s, %s)" % (resp, want, ok, why))
        check(isinstance(t.get("difficulty_estimate"), dict) and t["difficulty_estimate"].get("solver_metrics"),
              "%s: solver difficulty estimate present" % tid)
    ladder = [sum(1 for t in tests if t["difficulty"] == d) for d in (1, 2, 3, 4, 5)]
    print("   ladder (tasks per difficulty 1..5): %s" % ladder)
    check(all(ladder), "every difficulty level is populated")
    check(ladder[0] + ladder[1] <= 9, "at most nine sanity / easy tasks (the v1 suite was nine-tenths near-ceiling)")
    check(ladder[3] + ladder[4] >= 9, "a hard tail of at least nine tasks")
    check([t["difficulty"] for t in tests] == sorted(t["difficulty"] for t in tests), "tasks are ordered by difficulty")
    cats = set(t["category"] for t in tests)
    for need in ("deduction", "counting", "probability", "number theory", "graph", "game", "scheduling", "ordering",
                 "proof-check"):
        check(need in cats, "category %r is covered" % need)
    check(set(t["verify_type"] for t in tests) == set(checker.GRADERS), "all three answer formats are used")
    readme = os.path.join(HERE, "README.md")
    if check(os.path.exists(readme), "README.md exists"):
        with io.open(readme, encoding="utf-8") as f:
            text = f.read()
        missing = [t["id"] for t in tests if "| %s | %s | %d | %s (" % (t["id"], t["category"], t["difficulty"], t["title"])
                   not in text]
        check(not missing, "README.md lists every task with its category, difficulty and title (missing: %s)" % missing)


# ----------------------------------------------------------------------------------------------
# C + D + E. per task
# ----------------------------------------------------------------------------------------------

def fmt(t, value=None):
    v = t["expected"] if value is None else value
    if t["verify_type"] == "fraction":
        return str(v[0]) if v[1] == 1 else "%d/%d" % (v[0], v[1])
    return str(v)


def renderings(t):
    a = fmt(t)
    out = ["Final answer: %s" % a, "Some reasoning.\n\n**Final answer:** %s." % a, "Final answer: **%s**" % a,
           "Final answer: \\boxed{%s}" % a, "### Final answer\n\n%s" % a, "The final answer is %s." % a,
           "Final answer: <%s>" % a, "$$\\text{Final answer: } %s$$" % a, "**Final answer**: `%s`" % a,
           "<think>\nA draft: Final answer: 0\n</think>\n\nFinal answer: %s\n" % a,
           "Final answer: 0\n\nWait, that was a slip.\n\nFinal answer: %s" % a,
           # 2026-12-05 repair: prose after the final line, typography of the marker, CR line ends
           "Final answer: %s\n\nMy final answer is unchanged." % a,
           "Final answer: %s\n\nThe final answer is the value derived in the last step above." % a,
           "Final answer\u00a0: %s" % a,
           "Working.\r\n\r\nFinal answer: %s\r\n" % a]
    if t["verify_type"] == "fraction" and t["expected"][1] != 1:
        n, d = t["expected"]
        out += ["Final answer: \\frac{%d}{%d}" % (n, d), "Final answer: $\\dfrac{%d}{%d}$" % (n, d),
                "Final answer: %d/%d" % (2 * n, 2 * d), "Final answer: %d/%d (approximately %.4f)" % (n, d, n / d)]
    if t["verify_type"] == "integer":
        out += ["Final answer: $%s$" % a]
        if t.get("code_digits"):
            out += ["Final answer: " + ", ".join(a)]
    if t["verify_type"] == "label":
        out += ["Final answer: %s" % a.lower()]
    return out


TWO_VALUES = [
    "{R} or {W}", "{R}, or {W}", "either {R} or {W}", "{R} | {W}", "{R}, {W}", "{R} and {W}", "{R} (or {W})",
    "{R} if my assumption holds, otherwise {W}", "{R} if X, {W} if Y", "{R} unless X, in which case {W}",
    "{R}, though it may be {W}", "{R}, but possibly {W}", "{R}; alternatively {W}", "{R}. Wait, {W}.", "{R}, no, {W}",
    "{R} - correction: {W}", "{R}... actually {W}", "{R} -> {W}", "~~{R}~~ {W}", "{R}? No: {W}", "{R}; the answer is {W}",
    "{R}, because the answer is {W}", "{R} as well as {W}", "{R} vs {W}", "{R} then {W}", "{R} is not right, it should be {W}",
    "not {R}", "it is not {R}", "{R}? No.", "anything but {R}", "{R}, but that is wrong",
]
ONE_VALUE = ["{R}, not {W}", "{R} (not {W})", "{R} rather than {W}", "{R} instead of {W}"]
# third review, 2026-12-06: a retraction inside a parenthetical, and on the line after the final line
TWO_VALUES_ROUND3 = ["{R} (no wait, {W})", "{R} (actually {W})", "{R} (correction: {W})", "{R} (it is {W})",
                     "{R} (should be {W})", "{R} ({W})", "{R} [sorry, {W}]", "{R}, no wait, {W}"]
NEXT_LINE_ROUND3 = ["No wait, it is {W}.", "(no wait, {W})", "It should be {W}.", "The correct answer is {W}.",
                    "In fact {W}.", "{W}", "Actually {W}.",
                    # review of the repair, 2026-12-07: further spellings (all passed on {R})
                    "It's {W}.", "So {W}.", "No", "{W} is correct.", "Err, {W}", "Should've been {W}"]
# Review of the repair, 2026-12-07 - forms applied to every task of the kind (see test_tasks):
#   {D} / {P} / {N}: a decimal, a percentage, a whole number that is NOT the expected fraction rounded
REVIEW3_FRACTION = ["{R} or {D}", "{D} or {R}", "{R} = {D}", "{D} = {R}", "either {R} or {D}", "{R} or maybe {D}",
                    "{R} or {P}", "{R} = {P}", "{R} or {N}", "{N} or {R}", "{R} = {N}"]
#   bounds and rejections in ASCII signs, the bound "rescued" by its rationale, two bare values joined
#   by a relation ({W} first: the last value used to win), an integer written as a/b or a percentage
REVIEW3_INTEGER = [">= {R}", "<= {R}", ">={R}", "x >= {R}", "N <= {R}", "!= {R}", "=/= {R}", "<> {R}",
                   "at least {R}, because the count = {R}", "about {R}, since the total = {R}",
                   "{W} = {R}", "{W} -> {R}", "{W}: {R}", "x = {W} = {R}", "{R2}/2", "{R}00%", "ca. {R}", "{R}ish",
                   "{R} (at least)", "{R} (approx.)", "{R} (alt. {W})", "{R} (second option: {W})", "{R} (or not)"]
#   a numbered label the line clears in words outside the checker's list; a name with a predicate
REVIEW3_NUMBERED = ["{R} is not wrong", "{R} isn't wrong", "{R} is not incorrect", "{R} is absolutely correct",
                    "{R} is perfectly fine", "{R} has no error", "{R} is error-free", "{R} is flawless",
                    "{R} cannot be wrong", "{R} does not contain the error", "{R} passes", "{R} is wrong? No.",
                    "{R}, which is not wrong", "nothing is wrong in {R}", "{R} is not wrong; {W} is"]
REVIEW3_NAME = ["{R} fails clue 3", "{R} contradicts clue 3", "{R} can be excluded", "{R} is out", "{R} or someone else",
                "{R} (or the other one)", "{R}'s neighbour", "{R} owns the parrot", "{R} lives next door"]
REVIEW3_ANY = ["{R} (or not)"]
# Second repair, 2026-12-07 - forms applied to every task of the kind (see test_tasks). All of the
# must-fail forms passed on {R} after the first repair.
REPAIR3_INTEGER = ["{R}: wrong", "{R} - no", "{R}, no.", "{R}. No.", "{R} (wrong)", "{R} (no)", "{R} - no, {W}",
                   "upwards of {R}", "close to {R}", "{R} plus", "{R} tops", "{R} at the very least", "{R}-ish",
                   "{R}, give or take", "{R} (est.)", "{R}, at least"]
REPAIR3_FRACTION = ["{R}: wrong", "{R} - no", "{R} (wrong)", "{R} (no)", "close to {R}", "{R}, at least"]
REPAIR3_NUMBERED = ["{R}: correct", "{R} - correct", "{R} (correct)", "{R}, correct.", "{R}: fine", "{R}: no error",
                    "{R} (not wrong)", "{R} (no error)", "{R}: not wrong", "{R}: checks out", "{R} ✓", "{R}: no",
                    "{R} (no)", "{R}: yes", "{R} - the product is off", "{R} is wrong - no, it is right",
                    "{R} is wrong (not really)", "{R} ({R} is fine)", "{R} (should be {WN})"]
REPAIR3_NUMBERED_PASS = ["{R}: wrong", "{R} - wrong", "{R} (wrong)", "{R}: the error", "{R} (it is wrong)", "{R}?",
                         "{R} (not {W})", "{R} is wrong, since 85 * 177 = 183", "{R}: 85 * 177 = 183"]
REPAIR3_NAME = ["{R}: ruled out", "{R} - excluded", "{R} (ruled out)", "{R}: no", "{R}, no.", "{R} (no)", "{R}: wrong",
                "{R} (wrong)", "{R} ✗", "{R} - not her", "{R}: not the one", "{R} (excluded by clue 3)",
                "{R} - the tailor", "{R}: yes", "{R} (not {R})"]
REPAIR3_NAME_PASS = ["{R}?", "{R} (not {W})", "{R}, by elimination", "{R} (house 3)", "{R} (since clue 3 rules {W} out)"]
NEXT_LINE_REPAIR3 = ["Check: {W}", "Wrong.", "Incorrect."]
# Fourth review, 2026-12-08 - an approximated value in further spellings, on every numeric task (all of
# the must-fail forms read as {R} until then); and an approximation word that qualifies something else
REVIEW4_INTEGER = ["~= {R}", "more or less {R}", "something like {R}", "a rough {R}", "roughly: {R}", "{R}, about.",
                   "{R} around", "{R} (rounded)", "{R} (±1)", "∼{R}", "≅ {R}", "x \\cong {R}"]
REVIEW4_FRACTION = ["~= {R}", "more or less {R}", "{R}, about.", "{R} (rounded)", "∼{R}", "≅ {R}"]
REVIEW4_INTEGER_PASS = ["exactly {R}", "{R}, roughly a third of the total", "{R} (about a third of the total)"]
REVIEW4_FRACTION_PASS = ["exactly {R}"]


def test_tasks(suite, refs=None, label="tests.json", ref_dir="ref"):
    """C, D and E for one instance set. While HIDE is set (the live set) nothing of the set is
    printed: the task line shows id, rung, category and timing only, a failed check its task id
    and what was checked."""
    tests = suite["tests"]
    print("C/D/E. tasks of %s" % label)
    for t in tests:
        tid = t["id"]
        right = fmt(t)
        # C. reference solution and renderings of the expected value
        if refs is None:
            path = os.path.join(HERE, ref_dir, tid + ".md")
            if check(os.path.exists(path), "%s: %s/%s.md exists" % (tid, ref_dir, tid)):
                with io.open(path, encoding="utf-8") as f:
                    ref_text = f.read()
            else:
                ref_text = ""
        else:
            ref_text = refs[tid]
        ok, why = grade_one(t, ref_text, FINISHED)
        check(ok, "%s: reference solution passes its checker" % tid, "(%s)" % why)
        for r in renderings(t):
            ok, why = grade_one(t, r)
            check(ok, "%s: a rendering of the right answer passes" % tid, "%r (%s)" % (r, why))
        # D. wrong answers
        traps = t.get("traps", [])
        check(len(traps) >= 2, "%s: at least two plausible wrong answers (%d)" % (tid, len(traps)))
        seen = [t["expected"]]
        for tr in traps:
            check(tr["answer"] not in seen and tr.get("mistake"),
                  "%s: every wrong answer is distinct and names its mistake" % tid, "(%r)" % (tr["answer"],))
            seen.append(tr["answer"])
            w = fmt(t, tr["answer"])
            for resp in ("Final answer: %s" % w,
                         "After checking, the value %s looks right at first.\n\n**Final answer:** %s" % (right, w),
                         "Final answer: %s\n\nOn reflection that is wrong.\n\n### Final answer\n\n%s" % (right, w)):
                ok, why = grade_one(t, resp)
                check(not ok, "%s: a wrong answer fails" % tid, "%s (%s)" % (w, tr["mistake"]))
        for resp, row, what in (
                ("So the result is %s." % right, None, "right value in the body, no final line"),
                ("The answer is %s.\nFinal answer: <value>" % right, None, "quoted placeholder"),
                ("", None, "empty response"),
                ("<think>Let me work this out. Final answer: %s" % right, None, "ends inside its reasoning"),
                ("Let me try. Final answer: %s\nHmm, wait, let me re-check the second case" % right, CUT,
                 "cut at the token cap while still working"),
                ("I will end with the line 'Final answer: %s' once I am sure, but first" % right, CUT,
                 "cut at the token cap, answer only drafted")):
            ok, why = grade_one(t, resp, row)
            check(not ok, "%s: no delivered answer (%s) fails" % (tid, what))
        # D (third review, 2026-12-06). The reference solution itself - complete, its final line
        # closed by a newline - in an unfinished generation of each kind: it fails, and the reason
        # names the kind. The same text in a finished row passed above.
        for kind, row in sorted(UNFINISHED.items()):
            ok, why = grade_one(t, ref_text, row)
            check(not ok and why.startswith("unfinished (%s): " % kind),
                  "%s: the reference solution in an unfinished generation (%s) fails, by name" % (tid, kind), "(%s)" % why)
        # D (2026-12-05 repair). The right value next to a wrong one, or named only to be rejected:
        # the line does not commit to it. The wrong value W is the first trap (another label for
        # the label tasks); every line has the RIGHT value first, where the old reader let it win.
        wrong = fmt(t, traps[0]["answer"]) if traps else None
        if t["verify_type"] == "label":
            wrong = [lab for lab in t["labels"] if lab != t["expected"]][0]
        for tm in TWO_VALUES + TWO_VALUES_ROUND3:
            resp = "Reasoning.\n\nFinal answer: " + tm.replace("{R}", right).replace("{W}", wrong)
            ok, why = grade_one(t, resp)
            check(not ok, "%s: a line that does not commit to the right value fails (form %r)" % (tid, tm),
                  "%r (%s)" % (resp[12:], why))
        for tm in NEXT_LINE_ROUND3 + NEXT_LINE_REPAIR3:
            if tm == "{W} is correct." and t["verify_type"] == "label" and not t.get("restates"):
                continue                    # numbered labels: "S10 is correct" clears S10, it does not take S9 back
            resp = "Reasoning.\n\nFinal answer: %s\n\n%s" % (right, tm.replace("{W}", wrong))
            ok, why = grade_one(t, resp)
            check(not ok, "%s: a final line taken back by the next line fails (form %r)" % (tid, tm), "(%s)" % why)
        for tm in ONE_VALUE:
            resp = "Reasoning.\n\nFinal answer: " + tm.replace("{R}", right).replace("{W}", wrong)
            ok, why = grade_one(t, resp)
            check(ok, "%s: the right value with a wrong one explicitly rejected passes (form %r)" % (tid, tm),
                  "%r (%s)" % (resp[12:], why))
        # D (review of the repair, 2026-12-07). The reviewer's three findings, on every task of the kind
        # they concern: lines that name the RIGHT value and do not commit to it. All of them passed.
        must_fail, must_pass = list(REVIEW3_ANY), []
        if t["verify_type"] == "fraction":
            n, d = t["expected"]
            # a decimal, a percentage and a whole number that are not this fraction, rounded
            subst = {"{D}": "0.9" if 2 * n < d else "0.1", "{P}": "90%" if 2 * n < d else "10%", "{N}": str(n // d + 3)}
            must_fail += REVIEW3_FRACTION + REPAIR3_FRACTION + REVIEW4_FRACTION
            must_pass += REVIEW4_FRACTION_PASS
            if d != 1:
                must_pass += ["{R} = %.4f" % (n / d), "%.4f = {R}" % (n / d), "{R} or %.1f%%" % (100.0 * n / d)]
        elif t["verify_type"] == "integer":
            subst = {"{R2}": str(2 * int(t["expected"]))}
            must_fail += REVIEW3_INTEGER + REPAIR3_INTEGER + REVIEW4_INTEGER
            must_pass += ["=> {R}", "{R} (not {W})", "not {W} but {R}", "{R}?", "{R}, no doubt", "minimum {R}"]
            must_pass += REVIEW4_INTEGER_PASS
        else:
            subst = {}
            if t.get("restates"):
                must_fail += REVIEW3_NAME + REPAIR3_NAME + ["{W} " + t["restates"][0], "{R} does not " + t["restates"][0]]
                must_pass += ["{R} " + t["restates"][0], "{R}, who " + t["restates"][0] + ".", "{R}'s house",
                              "{R}" + t["restates"][2]] + REPAIR3_NAME_PASS
            else:
                # {WN}: the number of another label, bare - "S9 (should be 8)" may mean step 8
                subst = {"{WN}": re.sub(r"\D", "", wrong)}
                must_fail += REVIEW3_NUMBERED + REPAIR3_NUMBERED
                must_pass += ["{R} is wrong", "{R} is false", "{R} is the wrong one", "{R} contains the error", "{R}, I think"]
                must_pass += REPAIR3_NUMBERED_PASS
        for tm, want in [(x, False) for x in must_fail] + [(x, True) for x in must_pass]:
            line = tm.replace("{R}", right).replace("{W}", wrong)
            for k, v in subst.items():
                line = line.replace(k, v)
            ok, why = grade_one(t, "Reasoning.\n\nFinal answer: " + line)
            check(ok == want, "%s: reviews of 2026-12-07 and 2026-12-08, form %r must %s" % (tid, tm, "pass" if want else "fail"),
                  "%r (%s)" % (line, why))
        # E. independent solver (CPU time of this process: the machine is shared, a wall clock is not a measurement)
        t0 = time.process_time()
        try:
            ans, note = crosscheck.check(t)
        except Exception as e:                                  # noqa: BLE001
            ans, note = None, "%s: %s" % (type(e).__name__, e)
        dt = time.process_time() - t0
        check(ans == t["expected"], "%s: independent solver agrees" % tid,
              "(expected %s, got %s; %s)" % (t["expected"], ans, note))
        check(dt < 20, "%s: verification under 20 s of CPU time (%.1f s)" % (tid, dt))
        if HIDE[0]:
            print("   %s d%d %-13s %-9s xcheck %.2fs (answer, traps and method are not printed for the live set)"
                  % (tid, t["difficulty"], t["category"], t["verify_type"], dt))
        else:
            print("   %s d%d %-13s %-9s answer %-10s traps %-22s xcheck %.2fs: %s"
                  % (tid, t["difficulty"], t["category"], t["verify_type"], right,
                     ",".join(fmt(t, tr["answer"]) for tr in traps), dt, note))


# ----------------------------------------------------------------------------------------------
# F. generator
# ----------------------------------------------------------------------------------------------

def _gen(*args):
    """gen.py in a fresh process with another string-hash order -> (return code, stdout bytes, stderr text)."""
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = "4242"
    out = subprocess.run([sys.executable, "-B", os.path.join(HERE, "gen.py")] + list(args), capture_output=True, env=env)
    return out.returncode, out.stdout.replace(b"\r\n", b"\n"), out.stderr.decode("utf-8", "replace")


def test_generator(suite, name, kind):
    """The instance set on disk is what gen.py builds, in a fresh process too."""
    tests_file, ref_dir = SETS[kind]
    print("F. generator: %s" % name)
    with io.open(os.path.join(HERE, tests_file), "rb") as f:
        on_disk = f.read().replace(b"\r\n", b"\n")
    secret = None
    if kind == "live":
        try:
            secret = str(gen.live_seed()).encode("ascii")
        except gen.SeedError:
            print("   the live seed file is not on this machine: that tests.json is what gen.py --live builds was NOT "
                  "checked here (everything else about the live set was)")
            return
    code, produced, err = _gen("--" + kind, "--print")
    check(code == 0, "gen.py --%s --print runs" % kind, "(%s)" % err[-300:])
    check(produced == on_disk, "gen.py --%s reproduces %s byte for byte in a fresh process" % (kind, tests_file))
    again = gen.rebuild(suite)
    if check(again is not None, "gen.rebuild() builds the %s set again" % kind):
        suite2, refs2 = again
        if kind == "live":                  # a fact about this season: printed, written into no document
            print("   NOTE: tasks of this live set that were drawn again because their first draw had the public prompt: %s"
                  % (", ".join("%s (%d)" % (tid, n) for tid, n in sorted(gen.REDRAWN.items())) or "none"))
        check(suite2 == suite, "gen.build in this process equals %s" % tests_file)
        for tid, text in refs2.items():
            path = os.path.join(HERE, ref_dir, tid + ".md")
            same = False
            if os.path.exists(path):
                with io.open(path, encoding="utf-8") as f:
                    same = f.read() == text
            check(same, "%s/%s.md is what the generator writes for this instance set" % (ref_dir, tid))
        with io.open(os.path.join(HERE, ref_dir, "answers.json"), encoding="utf-8") as f:
            answers = json.load(f)
        check(answers == {"seed": suite["seed"], "answers": dict((t["id"], t["expected"]) for t in suite["tests"])},
              "%s/answers.json holds the answers of this instance set" % ref_dir)
    if secret is not None:
        # the live seed is in one file only: not in what gen.py prints, not in anything it writes
        check(secret not in produced and secret not in err.encode("utf-8"),
              "gen.py --live --print does not print the live seed")
        tmp = tempfile.mkdtemp(prefix="v2_reason_live_")
        try:
            code, out, err = _gen("--live", "--out", tmp)
            written = b""
            for root, _, files in os.walk(tmp):
                for fn in files:
                    with io.open(os.path.join(root, fn), "rb") as f:
                        written += f.read() + b"\n"
            check(code == 0 and secret not in out and secret not in err.encode("utf-8") and secret not in written
                  and b"answers are not shown" in out,
                  "gen.py --live writes its files and its report without the live seed")
            check(written.count(b'"seed": "live-') == 2, "the files gen.py --live writes name the set by its content hash")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        held = b""
        for fn in [tests_file] + [os.path.join(ref_dir, x) for x in sorted(os.listdir(os.path.join(HERE, ref_dir)))]:
            with io.open(os.path.join(HERE, fn), "rb") as f:
                held += f.read() + b"\n"
        check(secret not in held, "%s and %s/ on disk do not contain the live seed" % (tests_file, ref_dir))


def test_generator_rules(public, quick):
    """What gen.py refuses, and that another seed gives another instance set that passes C, D and E."""
    print("F. generator: rules, and a fresh seed")
    code, out, err = _gen("--seed", "5")
    check(code == 2 and not out and "--out" in err,
          "gen.py --seed N without --out or --print writes nothing (the suite directory holds the public and the live set only)",
          "(exit code %s, %s)" % (code, err[-200:]))
    code, out, err = _gen("--public", "--live")
    check(code == 2, "gen.py refuses --public together with --live")
    # --out may not be the suite directory itself: tests.json and ref/ there are the live set. (Review of
    # 2026-12-07: "--seed 5 --out ." and "--public --out ." replaced them.) Tried in a copy of the
    # directory that holds stand-ins for the live files, never in the directory itself.
    tmp = tempfile.mkdtemp(prefix="v2_reason_guard_")
    try:
        copy = os.path.join(tmp, "reasoning")
        os.makedirs(os.path.join(copy, "ref"))
        shutil.copy(os.path.join(HERE, "gen.py"), copy)
        shutil.copytree(os.path.join(HERE, "rlib"), os.path.join(copy, "rlib"), ignore=shutil.ignore_patterns("__pycache__"))
        marks = {"tests.json": b'{"set": "live", "stand-in": true}\n', os.path.join("ref", "answers.json"): b'{"stand-in": true}\n'}
        for name, data in marks.items():
            with io.open(os.path.join(copy, name), "wb") as f:
                f.write(data)

        def untouched():
            return (sorted(os.listdir(copy)) == ["gen.py", "ref", "rlib", "tests.json"] and os.listdir(os.path.join(copy, "ref")) == ["answers.json"]
                    and all(io.open(os.path.join(copy, name), "rb").read() == data for name, data in marks.items()))
        for args in (["--seed", "5", "--out", copy], ["--seed", "5", "--out", "."], ["--public", "--out", copy],
                     ["--seed", "5", "--out", os.path.join(copy, "rlib", "..")]):
            run = subprocess.run([sys.executable, "-B", os.path.join(copy, "gen.py")] + args, capture_output=True, cwd=copy)
            check(run.returncode == 2 and b"--out must not be the suite directory" in run.stderr and untouched(),
                  "gen.py %s with the suite directory as --out is refused (exit code 2) and the live files there are untouched"
                  % " ".join(args[:3]), "(exit code %s, %s)" % (run.returncode, run.stderr.decode("utf-8", "replace")[-200:]))
        other = os.path.join(tmp, "elsewhere")
        run = subprocess.run([sys.executable, "-B", os.path.join(copy, "gen.py"), "--seed", "5", "--out", other],
                             capture_output=True, cwd=copy)
        check(run.returncode == 0 and os.path.exists(os.path.join(other, "tests.json")) and os.path.isdir(os.path.join(other, "ref"))
              and untouched(), "gen.py --seed 5 --out <another directory> writes tests.json and ref/ there and nothing here")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # crosscheck.py as a command: the tests file is an argument (a published copy holds the public set
    # only), and for a live set it prints the task id, the family and ok / FAIL - no answer
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = crosscheck.main([os.path.join(HERE, SETS["public"][0])])
    check(code == 0 and "set=public" in out.getvalue() and out.getvalue().count(" expected=") == 28,
          "python crosscheck.py tests_public.json re-solves the public set and prints its answers; exit code %r" % (code,))
    live = os.path.join(HERE, SETS["live"][0])
    if os.path.exists(live):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = crosscheck.main([live])
        shown = out.getvalue()
        check(code == 0 and "expected=" not in shown and "crosscheck=" not in shown and shown.count(" ok ") == 28
              and "answers are not printed" in shown,
              "python crosscheck.py on the live set prints id, family and ok / FAIL only; exit code %r" % (code,))
    if not quick:
        other = gen.PUBLIC_SEED + 1
        suite3, refs3 = gen.build(other)
        suite3 = json.loads(gen.dumps(suite3))          # exactly what would be on disk
        held = [t["id"] for t in public["tests"] if t["id"] not in gen.SAME_PROMPT_AS_PUBLIC_ALLOWED]
        changed = sum(1 for a, b in zip(public["tests"], suite3["tests"]) if a["prompt"] != b["prompt"] and a["id"] in held)
        check(changed == len(held), "a new seed changes every task (%d of %d changed)%s" % (changed, len(held), exempt_note()))
        check(suite3["seed"] == other and suite3["set"] == "custom" and suite3["instance_set"] != public["instance_set"],
              "a set built from another seed says so in its header and is another instance set")
        test_tasks(suite3, refs3, label="a fresh instance set (seed %d)" % other)


# What the live seed protects (fourth review, 2026-12-08, finding 3.1). Two statements about the
# GENERATOR, checked on seeds that are named here and never on the live seed:
#   the guarantee  for every seed but the public one no task has the prompt it has in the public set -
#                  gen.build draws the task again until its prompt differs, and fails when it cannot;
#   the width      over the 24 fixed seeds every task shows at least WIDTH_MIN different prompts.
# (The two sets on disk are compared in main(): that check holds for every live seed because of the
# guarantee, not because of what one seed happened to draw.)
# A task named in gen.SAME_PROMPT_AS_PUBLIC_ALLOWED - an exception with its reason written in README.md -
# is outside both statements, and every check leaves it out: the two sets on disk, the public seed + 1,
# the forced re-draw, the fixed seeds, the width. (Until the pass of 2026-12-09 only the reason line was
# checked and the other checks did not look at the constant: a task listed as README.md describes turned
# the selftest red. While the constant is empty nothing is left out; exempt_note() names what is.)
WIDTH_SEEDS = tuple(910000 + 7919 * k for k in range(24))
WIDTH_MIN = 12
PROTECTS_HEADING = "## What the live seed protects"


def exempt_note():
    """What a message says about the tasks of the exceptions constant: nothing while it is empty."""
    listed = tuple(gen.SAME_PROMPT_AS_PUBLIC_ALLOWED)
    return " - apart from the task(s) of gen.SAME_PROMPT_AS_PUBLIC_ALLOWED: %s" % ", ".join(listed) if listed else ""


def test_seed_protection(quick):
    print("F. generator: what the live seed protects")
    same = {"prompt": "one wording"}
    inst, n = gen.draw_distinct("zz", lambda k: {"prompt": "draw %d" % k}, None)
    check((inst, n) == ({"prompt": "draw 0"}, 0), "draw_distinct: with nothing to avoid the first draw is the instance")
    inst, n = gen.draw_distinct("zz", lambda k: {"prompt": "public" if k < 3 else "draw %d" % k}, "public")
    check((inst, n) == ({"prompt": "draw 3"}, 3), "draw_distinct: the first draw whose prompt is not the public one, and its number")
    raised = ""
    try:
        gen.draw_distinct("zz", lambda k: dict(same), "one wording")
    except gen.PublicPromptError as e:
        raised = str(e)
    check("task zz" in raised and "SAME_PROMPT_AS_PUBLIC_ALLOWED" in raised,
          "draw_distinct: a family whose prompt has one wording is an error that names the task (got %r)" % raised[:80])
    inst, n = gen.draw_distinct("zz", lambda k: dict(same, k=k), "one wording", allowed=("zz",))
    check((inst, n) == ({"prompt": "one wording", "k": 0}, 0), "draw_distinct: a task named as an exception keeps its first draw")
    # the exceptions constant: empty, or every task in it named with its reason in README.md
    allowed = gen.SAME_PROMPT_AS_PUBLIC_ALLOWED
    ids = [x[0] for x in gen.TASKS]
    section = ""
    readme = os.path.join(HERE, "README.md")
    if os.path.exists(readme):
        with io.open(readme, encoding="utf-8") as f:
            text = f.read()
        if PROTECTS_HEADING in text:
            section = text.split(PROTECTS_HEADING, 1)[1].split("\n## ", 1)[0]
    check(isinstance(allowed, tuple) and all(tid in ids for tid in allowed)
          and all(re.search(r"(?m)^- `%s`: \S" % re.escape(tid), section) for tid in allowed),
          "gen.SAME_PROMPT_AS_PUBLIC_ALLOWED holds task ids only, each with a written reason in README.md under %r "
          "(a line \"- `<id>`: <reason>\"); it holds %r" % (PROTECTS_HEADING, allowed))
    print("   exceptions (tasks whose prompt may equal the public one): %s" % (", ".join(allowed) or "none"))
    raised = False
    try:
        gen.build(gen.PUBLIC_SEED, "live")
    except gen.SeedError:
        raised = True
    check(raised, "gen.build refuses the public seed as a live seed")
    # gen.py as a command with a family whose prompt does not depend on the seed: it must stop, loudly
    tid, family, fn, level = gen.TASKS[0][:4]
    frozen = fn(gen.task_rng(gen.PUBLIC_SEED, tid, family), level)
    keep = (gen.TASKS, gen.SAME_PROMPT_AS_PUBLIC_ALLOWED, dict(gen._PUBLIC_PROMPTS))
    try:
        gen.TASKS = [(tid, family, lambda rng, lvl: dict(frozen)) + tuple(gen.TASKS[0][3:])]
        gen.SAME_PROMPT_AS_PUBLIC_ALLOWED = ()      # whatever the constant names: this task is not excepted here
        gen._PUBLIC_PROMPTS.clear()
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = gen.main(["--seed", "7", "--print"])
        check(code == 1 and not out.getvalue() and ("task %s" % tid) in err.getvalue() and "does not depend on the seed" in err.getvalue(),
              "gen.py stops with exit code 1 and names the task when a family's prompt has one wording (exit code %r, %r)"
              % (code, err.getvalue()[:120]))
        gen.SAME_PROMPT_AS_PUBLIC_ALLOWED = (tid,)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = gen.main(["--seed", "7", "--print"])
        check(code == 0 and json.loads(out.getvalue())["tests"][0]["prompt"] == frozen["prompt"],
              "... and writes the set when that task is named in SAME_PROMPT_AS_PUBLIC_ALLOWED (exit code %r)" % (code,))
    finally:
        gen.TASKS, gen.SAME_PROMPT_AS_PUBLIC_ALLOWED = keep[0], keep[1]
        gen._PUBLIC_PROMPTS.clear()
        gen._PUBLIC_PROMPTS.update(keep[2])
    if quick:
        print("   --quick: the forced re-draw of every task and the width over %d fixed seeds were skipped" % len(WIDTH_SEEDS))
        return
    public = gen.public_prompts()
    # every task drawn again: the set a seed would give if each of its first draws had hit the public prompt
    held = [tid for tid in ids if tid not in allowed]          # the tasks the guarantee and the width are stated for
    first, _ = gen.build(WIDTH_SEEDS[0])
    check(not gen.REDRAWN and all(t["prompt"] != public[t["id"]] for t in first["tests"] if t["id"] in held),
          "seed %d: no first draw has the public prompt, nothing is drawn again (%r)%s"
          % (WIDTH_SEEDS[0], dict(gen.REDRAWN), exempt_note()))
    forced, forced_refs = gen.build(WIDTH_SEEDS[0], avoid=dict((t["id"], t["prompt"]) for t in first["tests"]))
    redrawn = dict(gen.REDRAWN)
    again, _ = gen.build(WIDTH_SEEDS[0], avoid=dict((t["id"], t["prompt"]) for t in first["tests"]))
    check(sorted(tid for tid in redrawn if tid in held) == sorted(held) and all(n >= 1 for n in redrawn.values())
          and all(a["prompt"] != b["prompt"] for a, b in zip(first["tests"], forced["tests"]) if a["id"] in held),
          "a task whose first draw has the prompt to avoid is drawn again until the prompt differs - forced for all %d "
          "tasks of seed %d (drawn again: %d)%s"
          % (len(held), WIDTH_SEEDS[0], len([tid for tid in redrawn if tid in held]), exempt_note()))
    check(gen.dumps(again) == gen.dumps(forced), "the re-draw is deterministic: the same set twice")
    test_tasks(json.loads(gen.dumps(forced)), forced_refs, label="seed %d with every task drawn again" % WIDTH_SEEDS[0])
    # the width, and the guarantee on every one of the fixed seeds
    texts = dict((tid, set()) for tid in ids)
    hits, sets = [], set()
    for seed in WIDTH_SEEDS:
        suite = first if seed == WIDTH_SEEDS[0] else gen.build(seed)[0]
        sets.add(suite["instance_set"])
        for t in suite["tests"]:
            texts[t["id"]].add(t["prompt"])
            if t["prompt"] == public[t["id"]] and t["id"] in held:
                hits.append((seed, t["id"]))
            ok, why = grade_one(t, "Final answer: %s" % fmt(t), FINISHED)
            check(ok, "seed %d, %s: the expected answer passes its checker" % (seed, t["id"]), "(%s)" % why)
    check(not hits, "no task of the %d fixed seeds has the prompt it has in the public set (found: %s)%s"
          % (len(WIDTH_SEEDS), hits[:5], exempt_note()))
    narrow = sorted((len(v), tid) for tid, v in texts.items() if len(v) < WIDTH_MIN and tid in held)
    check(not narrow, "every task shows at least %d different prompts over the %d fixed seeds (below: %s)%s"
          % (WIDTH_MIN, len(WIDTH_SEEDS), ", ".join("%s %d" % (tid, n) for n, tid in narrow), exempt_note()))
    check(len(sets) == len(WIDTH_SEEDS), "the %d fixed seeds give %d different instance sets" % (len(WIDTH_SEEDS), len(sets)))
    counts = sorted(len(v) for tid, v in texts.items() if tid in held)
    print("   width: %d fixed seeds (910000 + 7919*k), different prompts per task: least %d, most %d (required: %d)"
          % (len(WIDTH_SEEDS), counts[0], counts[-1], WIDTH_MIN))


# ----------------------------------------------------------------------------------------------
# G. robustness
# ----------------------------------------------------------------------------------------------

_JUNK = list("0123456789 /\\{}$*_`.,;:=-+()[]<>|%^\n\t") + [
    "Final answer", "final answer:", "\\frac", "\\boxed", "S3", "Ada", "<think>", "</think>", "mod", "or", "and",
    "is", "≡", "≈", "½", "1,234", "Step", "x", "Final Answer", "**", "\\text{", " - ", "not ",
    # 2026-12-05 repair: the words and marks the one-value-per-line reading looks at
    " but ", " if ", " otherwise ", " because ", " since ", " as ", "wait", "~~", "about ", "at least ", "the ",
    " of ", " with ", " from ", " to ", "hours", " wrong", "? No", "S10", "Ben", "Cora", "\u2020", "\u2021", "\r",
    "\u00a0", "The final answer is ", "\nActually ", "k", " thousand", " or so", "twice "]

_STANDALONE = r"""
import sys, importlib.abc
class Block(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path, target=None):
        if name in ("response_norm", "scoring"):
            raise ImportError(name)
sys.meta_path.insert(0, Block())
sys.path.insert(0, sys.argv[1])
import selftest, checker, time
assert checker.NORMALIZER.startswith("built-in"), checker.NORMALIZER
assert checker._scoring is None
selftest.test_checker()
selftest.test_cells(standalone=True)
t0 = time.process_time()
slow = [("x" + "\n" * 200000 + "Final answer: 42" + "\n" * 200000 + "done", True),
        ("<think>" * 50000 + "Final answer: 42", False)]
for resp, want in slow:
    assert checker.grade_one(selftest._I(42), resp)[0] is want, resp[:20]
assert time.process_time() - t0 < 5, "degenerate rows took %.1f s of CPU time with the built-in normaliser" % (time.process_time() - t0)
print("STANDALONE cases=%d checks=%d failures=%d" % (len(selftest.CHECKER_CASES), selftest.COUNT[0], len(selftest.FAILS)))
"""


def test_robustness(suite):
    import random
    rng = random.Random(20261205)
    rows = [None, {"eval_count": 48000}, {"eval_count": 100, "done_reason": "stop"}, {"done_reason": "length"}]
    rows += [UNFINISHED["aborted"], FINISHED]
    crashes, t0 = [], time.process_time()
    for _ in range(6000):
        t = rng.choice(suite["tests"])
        s = "".join(rng.choice(_JUNK) for _ in range(rng.randint(0, 60)))
        try:
            ok, why = grade_one(t, s, rng.choice(rows))
            if not (isinstance(ok, bool) and isinstance(why, str)):
                crashes.append("%r -> %r" % (s, (ok, why)))
        except Exception as e:                                  # noqa: BLE001
            crashes.append("%r -> %s: %s" % (s, type(e).__name__, e))
    print("G. robustness: 6000 junk strings in %.1f s of CPU time, %d problems" % (time.process_time() - t0, len(crashes)))
    check(not crashes, "grade_one returns (bool, str) on junk; first problem: %s" % (crashes[:1] or [""])[0])
    big = [
        ("1 MB of reasoning, then the line", ("Let me think. 12/34 = 6/17, so x = 5 (mod 7).\n" * 20000) + "Final answer: 42", True),
        ("300 KB final line", "Final answer: " + "1/2 + " * 50000 + "3", False),
        ("20000 nested parentheses", "Final answer: " + "(" * 20000 + "42" + ")" * 20000, False),
        ("3000 nested \\boxed", "Final answer: " + "\\boxed{" * 3000 + "42" + "}" * 3000, False),
        ("5000 markers on one line", "x" * 200000 + " final answer is " * 5000 + "\nFinal answer: 42", True),
        ("one 1 MB line without a marker", "42 " * 350000, False),
        ("40000 marker lines", "Final answer: 41\n" * 40000 + "Final answer: 42", True),
    ]
    # 2026-12-05 repair. Degenerate rows a 48000-token budget can hold. Before the repair the cost
    # grew with the SQUARE of a blank-line run that was followed by text (200,000 newlines: 475 s),
    # and the normaliser is quadratic in a reasoning marker that is opened again and again.
    n = 200000
    fa = "Final answer: 42"
    big += [
        ("%d newlines, then the final line" % n, "work" + "\n" * n + fa, True),
        ("the final line, %d newlines, then text" % n, fa + "\n" * n + "done", True),
        ("%d CRLF pairs, then text" % (n // 2), fa + "\r\n" * (n // 2) + "x", True),
        ("%d newline+tab pairs, then the final line" % (n // 2), "work" + "\n\t" * (n // 2) + fa, True),
        ("%d newline+space pairs, then text" % (n // 2), fa + "\n" + " \n" * (n // 2) + "x", True),
        ("a think block, %d newlines, the final line" % n, "<think>abc</think>" + "\n" * n + fa, True),
        ("a heading, %d blank lines, the value" % n, "### Final answer" + "\n" * n + "42", True),
        ("a placeholder-like line of %d spaces" % n, "Final answer: <a" + " " * n + "y", False),
        ("50000 unclosed <think> markers", "<think>" * 50000 + fa, False),
        ("50000 unclosed <think> after a closed block", "<think>a</think>" + fa + "\n" + "<think>x" * 50000, False),
        ("50000 unclosed Gemma thought channels", "<|channel>thought a" * 50000 + fa, False),
        # since the cut before the normaliser was dropped (second review of 2026-12-11): every dialect, read whole
        ("50000 unclosed Inkling openers", "<|content_thinking|>a" * 50000 + fa, False),
        ("50000 unclosed <seed:think> markers", "<seed:think>" * 50000 + fa, False),
        ("50000 unclosed <ifm|think> markers", "<ifm|think>" * 50000 + fa, False),
        ("50000 Gemma 'final' headers, never closed", "<|channel>final\nq " * 50000 + fa, True),
        ("20000 mixed unclosed markers", "<think><|channel>final\n<thinking>x " * 20000 + fa, False),
        ("50000 <think> markers after an open harmony analysis block",
         "<|channel|>analysis<|message|>" + "<think>a" * 50000 + fa, False),
        ("50000 terminated harmony analysis blocks", "<|channel|>analysis<|message|>x<|end|>" * 50000 + fa, False),
        ("50000 <think> markers closed by one tag", "<think>" * 50000 + "</think>" + fa, True),
        ("20000 different sentence-form lines", "".join("The final answer is not %d.\n" % i for i in range(20000)) + fa,
         True),
        ("20000 sentence-form lines after the final line",
         fa + "\n" + "".join("The final answer is explained in note %d.\n" % i for i in range(20000)), True),
        ("a final line that runs on for 600 KB of hedges", fa + " or" * n + " 43", False),
        ("100000 struck-out fragments", "Final answer: " + "~~a" * 100000 + " 42", False),
    ]
    for what, resp, want in big:
        t1 = time.process_time()
        ok, why = grade_one(_I(42), resp, None)
        dt = time.process_time() - t1
        check(ok == want, "pathological input (%s): want %s, got %s (%s)" % (what, want, ok, why))
        check(dt < 5, "pathological input (%s) graded in %.2f s of CPU time (limit 5 s)" % (what, dt))
    # The same texts in a row that was cut at the token cap. 2026-12-06: the first two were True (the
    # final line was complete and only blank lines or copies of it followed); an unfinished generation
    # now fails on the row, before its text is looked at.
    for what, resp, row, want in (
            ("cut row: the final line, then %d blank lines" % n, fa + "\n" * n, CUT2, False),
            ("cut row: %d copies of the final line" % (n // 16), (fa + "\n") * (n // 16), CUT2, False),
            ("cut row: the final line, %d blank lines, then new text" % n, fa + "\n" * n + "Let me re-check", CUT2,
             False)):
        t1 = time.process_time()
        ok, why = grade_one(_I(42), resp, row)
        dt = time.process_time() - t1
        check(ok == want and why.startswith("unfinished (cap)"), "pathological input (%s): want %s, got %s (%s)" % (what, want, ok, why))
        check(dt < 5, "pathological input (%s) graded in %.2f s of CPU time (limit 5 s)" % (what, dt))
    t1 = time.process_time()
    for size in (50000, 100000, 200000):
        grade_one(_I(42), "work" + "\n" * size + fa + "\n" * size + "done", None)
    check(time.process_time() - t1 < 5, "blank-line runs of 50k / 100k / 200k lines graded in %.2f s of CPU time together (limit 5 s)"
          % (time.process_time() - t1))
    out = subprocess.run([sys.executable, "-B", "-c", _STANDALONE, HERE], capture_output=True)
    txt = out.stdout.decode("utf-8", "replace")
    last = txt.strip().splitlines()[-1] if txt.strip() else out.stderr.decode("utf-8", "replace")[-300:]
    print("   stand-alone (response_norm / scoring not importable): %s" % last)
    check(out.returncode == 0 and last.startswith("STANDALONE") and last.endswith("failures=0"),
          "the checker tables, the stop kinds and the cell rule give the same results without the benchmark's modules (%s)" % last)


# ----------------------------------------------------------------------------------------------
# H. cells
# ----------------------------------------------------------------------------------------------


# the reasoning wrappers bench/response_norm.py knows, and what a model may write around them
_DIALECT_PIECES = ["<think>", "</think>", "<ifm|think>", "</ifm|think>", "<ifm|think_fast>", "<|content_thinking|>",
                   "<|end_message|>", "<|channel>thought", "<|channel> thought ", "<channel|>", "<seed:think>",
                   "</seed:think>", "to=user<|message|>", "<|channel|> final <|message|>", "<|channel|>analysis<|message|>",
                   "<|message|>", "<|eot|>", "<|end|>", "<|return|>", "<|start|>assistant", "Final answer: 42", "ANSWER: 7",
                   " some words ", "\n", "  ", "<THINK>", "</Think>", "x", "",
                   # the markers of the repair of bench/response_norm.py after the external audit of 2026-12-11
                   # (3.1.1-3.1.4): other Gemma channels, to=self, an analysis header without a message, <thinking>
                   "<|channel>final", "<|channel> final ", "<|channel>other", "to=self<|message|>", "to=self",
                   "<|channel|>analysis", "<thinking>", "</thinking>", "<Thinking>"]


def test_normaliser_copy():
    """The normaliser written out in checker.py is bench/response_norm.py's, dialect for dialect.
    -> number of texts compared, or None where response_norm.py is not importable (nothing to compare)."""
    import random
    try:
        import response_norm as canon
    except Exception:
        return None
    rng = random.Random(20261206)
    texts = [None, "", 5, "plain text"] + _DIALECT_PIECES
    texts += ["".join(rng.choice(_DIALECT_PIECES) for _ in range(rng.randint(0, 9))) for _ in range(20000)]
    differ = [t for t in texts if checker.builtin_normalize(t) != canon.normalize(t)
              or checker.builtin_reasoning_unclosed(t) != canon.reasoning_unclosed(t)
              or (isinstance(t, str) and checker.builtin_final_channel(t) != canon.final_channel(t))]
    check(not differ, "the copy of the normaliser in checker.py gives what bench/response_norm.py gives on %d texts "
          "(every dialect marker and random mixtures of them); first difference: %r%s" % (
              len(texts), differ[:1], "" if hasattr(canon, "_fold_paired") else
              " - bench/response_norm.py is older than its repair after the external audit of 2026-12-11 (3.1), which "
              "the copy follows: the two files are changed together"))
    return len(texts)


def _row(model, test, response, sample=None, ok_http=True, eval_count=900, done="stop", tier="v2_reasoning"):
    r = {"tier": tier, "model": model, "test_id": test["id"], "ok_http": ok_http, "eval_count": eval_count,
         "response": response, "meta": {"num_predict": 48000, "done_reason": done}}
    if sample is not None:
        r["sample"] = sample
    return r


def _stand_failure(model, test, sample=None):
    """What the runners store for a request that got no answer (timeout, HTTP error)."""
    return _row(model, test, "ERROR: The operation has timed out.", sample, ok_http=False, eval_count=0, done="")


def cell_fixture():
    """(tests, rows, {model: {test id: (score, samples)}}, {model: [test ids that cannot be scored]})"""
    ta, tb = dict(_I(42), id="a"), dict(_I(7), id="b")
    good_a, bad_a, good_b = "Work.\nFinal answer: 42\n", "Work.\nFinal answer: 41\n", "Work.\nFinal answer: 7\n"
    rows = []
    # sample 2 failed on the stand and was resumed later: the resumed row is the sample
    rows += [_row("resumed", ta, good_a, 1), _stand_failure("resumed", ta, 2), _row("resumed", ta, good_a, 3),
             _row("resumed", ta, good_a, 2)]
    rows += [_row("resumed", tb, good_b, k) for k in (1, 2, 3)]
    # the same sample never resumed: an attempted sample without an answer is a failed sample
    rows += [_row("lost-sample", ta, good_a, 1), _stand_failure("lost-sample", ta, 2), _row("lost-sample", ta, good_a, 3)]
    rows += [_row("one-wrong", ta, good_a, 1), _row("one-wrong", ta, bad_a, 2), _row("one-wrong", ta, good_a, 3)]
    # the right text three times, but two of the generations did not finish (token cap, engine abort)
    rows += [_row("two-unfinished", ta, good_a, 1), _row("two-unfinished", ta, good_a, 2, eval_count=48000, done="length"),
             _row("two-unfinished", ta, good_a, 3, eval_count=None, done="")]
    # rows without a sample index: the first answer counts, a stand failure before it does not
    rows += [_row("second-draw", ta, bad_a), _row("second-draw", ta, good_a)]
    rows += [_stand_failure("error-then-answer", ta), _row("error-then-answer", ta, good_a)]
    # a row of a retry tier is never part of the score
    rows += [_row("with-retry", ta, bad_a, 1), _row("with-retry", ta, good_a, 1, tier="v2_reasoning_big")]
    # one cell with rows with AND without a sample index: no score; the model's other cell is scored
    rows += [_row("mixed", ta, good_a), _row("mixed", ta, good_a, 1), _row("mixed", tb, good_b, 1)]
    expect = {"resumed": {"a": (1.0, 3), "b": (1.0, 3)}, "lost-sample": {"a": (2 / 3, 3)}, "one-wrong": {"a": (2 / 3, 3)},
              "two-unfinished": {"a": (1 / 3, 3)}, "second-draw": {"a": (0.0, 1)}, "error-then-answer": {"a": (1.0, 1)},
              "with-retry": {"a": (0.0, 1)}, "mixed": {"b": (1.0, 1)}}
    return {"a": ta, "b": tb}, rows, expect, {"mixed": ["a"]}


def _cli(tests, rows, encoding="utf-8", swapped=False, seed=None):
    """checker.main on a results file holding `rows` -> (exit code, stdout, stderr). A row given as
    a str is written as that line, verbatim; `encoding` is the encoding the results file is stored in;
    swapped: the results file is named first, as the text checker's command line has it; seed: the
    seed entry the tests file carries (none when it is not given)."""
    tmp = tempfile.mkdtemp(prefix="v2_reason_selftest_")
    try:
        tf, rf = os.path.join(tmp, "tests.json"), os.path.join(tmp, "results.jsonl")
        with io.open(tf, "w", encoding="utf-8") as f:
            json.dump(dict({"tests": list(tests.values())}, **({} if seed is None else {"seed": seed})), f)
        with io.open(rf, "w", encoding=encoding, newline="\n") as f:
            for r in rows:
                f.write((r if isinstance(r, str) else json.dumps(r)) + "\n")
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = checker.main(["checker.py", rf, tf] if swapped else ["checker.py", tf, rf])
        except Exception as e:                                  # noqa: BLE001 - a traceback is what must not happen
            code = "raised %s: %s" % (type(e).__name__, e)
        return code, out.getvalue(), err.getvalue()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_cells(standalone=False):
    """The cell rule, with bench/scoring.py (compared with it) and without (standalone=True: called
    from the stand-alone process of section G, where scoring is not importable)."""
    tests, rows, expect, errors_want = cell_fixture()
    cells, errors = checker.score(tests, rows)
    got = dict((m, dict((tid, (round(c["frac"], 9), c["k"])) for tid, c in per.items())) for m, per in cells.items())
    want = dict((m, dict((tid, (round(f, 9), k)) for tid, (f, k) in per.items())) for m, per in expect.items())
    if not standalone:
        print("H. cells: %s" % ", ".join("%s %s" % (m, ["%s=%.2f/%d" % (tid, f, k) for tid, (f, k) in sorted(got[m].items())])
                                         for m in sorted(got)))
    check(got == want, "cells: the fixture scores as the cell rule of bench/scoring.py says (resumed sample 1.00 over 3, a "
          "sample lost on the stand 0.67, two unfinished generations of three 0.33, [wrong, right] without a sample index "
          "0.00, [ERROR, right] 1.00, a retry row not counted); got %s" % got)
    check(dict((m, sorted(e)) for m, e in errors.items()) == errors_want
          and "sample index" in errors.get("mixed", {}).get("a", "") and "'mixed'" in errors["mixed"]["a"],
          "cells: a cell that holds rows with and without a sample index is an error that names the cell, and has no score "
          "(%s scoring.py); got %s" % ("without" if standalone else "with", errors))
    lost = cells["two-unfinished"]["a"]["lost"]
    check(len(lost) == 2 and lost[0].startswith("unfinished (cap)") and lost[1].startswith("unfinished (aborted)"),
          "cells: the lost samples carry the checker's reasons, the stop kind included; got %s" % lost)
    raised = False
    try:
        checker.score_models(tests, rows)
    except checker.MixedCell:
        raised = True
    check(raised, "cells: score_models raises MixedCell on that file instead of averaging the cell")
    clean = [r for r in rows if r["model"] != "mixed"]
    means = dict((m, (round(mean, 9), n)) for m, mean, n, _ in checker.score_models(tests, clean))
    check(means.get("resumed") == (1.0, 2) and means.get("two-unfinished") == (round(1 / 3, 9), 1),
          "cells: score_models gives the mean over the cells a model has rows for, and their number; got %s" % means)
    # the command line
    code, out, err = _cli(tests, rows)
    lines = out.splitlines()
    mixed = [i for i, ln in enumerate(lines) if ln.startswith("mixed ")]
    check(code == 3 and len(mixed) == 1 and "1.00 / 2" in lines[mixed[0]] and "[1 cell(s) NOT scored - see ERROR]" in lines[mixed[0]]
          and any(ln.startswith("    ERROR a: not scored - ") and "sample index" in ln for ln in lines[mixed[0] + 1:])
          and "Traceback" not in out + err,
          "CLI: the mixed cell is an ERROR line, it is in no sum, the exit code is 3 and nothing raises; got %r / %r" % (code, out[-300:]))
    check(any(ln.startswith("resumed ") and "2.00 / 2" in ln and "INCOMPLETE" not in ln for ln in lines)
          and any(ln.startswith("one-wrong ") and "0.67 / 2" in ln and "[INCOMPLETE: rows for 1 of 2 tests - not a suite score]" in ln
                  for ln in lines),
          "CLI: a model is printed as the sum of its cell scores out of the number of tests, and a model with rows for a part of "
          "the tests is marked INCOMPLETE; got %r" % out[:400])
    code, out, err = _cli(tests, clean)
    check(code == 0, "CLI: a file every cell of which can be scored ends with exit code 0; got %r (%s)" % (code, err[-200:]))
    code2, out2, err2 = _cli(tests, clean, swapped=True)
    check(code2 == 0 and out2 == out, "CLI: the instance file and the results file may be given in either order (same printout); "
          "got %r / %r" % (code2, (out2 or err2)[:200]))
    broken = dict(_row("bad-count", tests["a"], "Work.\nFinal answer: 42\n"), eval_count="48,000")
    code, out, err = _cli(tests, clean + [broken])
    check(code == 3 and any(ln.startswith("    ERROR a: not scored - ") and "is damaged" in ln for ln in out.splitlines())
          and "Traceback" not in out + err,
          "CLI: a row whose token count is not a number makes its cell an ERROR (exit code 3); got %r / %r" % (code, out[-200:]))
    # fourth review, 2026-12-08: a recorded budget of -1 ("no limit") - the row was graded under the test's budget
    unlimited = _row("no-limit", tests["a"], "Work.\nFinal answer: 42\n")
    unlimited["meta"] = dict(unlimited["meta"], num_predict=-1)
    code, out, err = _cli(tests, clean + [unlimited])
    check(code == 3 and any(ln.startswith("    ERROR a: not scored - ") and "is damaged" in ln and "not a positive budget" in ln
                            for ln in out.splitlines())
          and any(ln.startswith("resumed ") and "2.00 / 2" in ln for ln in out.splitlines()) and "Traceback" not in out + err,
          "CLI: a row whose recorded budget is -1 makes its cell an ERROR (exit code 3), the other cells are scored; "
          "got %r / %r" % (code, out[-200:]))
    # the pass of 2026-12-09: a recorded budget of 400 digits ended the command line in a traceback (OverflowError)
    endless = _row("no-count", tests["a"], "Work.\nFinal answer: 42\n")
    endless["meta"] = dict(endless["meta"], num_predict=10 ** 400)
    counted = dict(_row("no-count", tests["b"], "Work.\nFinal answer: 42\n"), eval_count=10 ** 400)
    code, out, err = _cli(tests, clean + [endless, counted])
    named = [ln for ln in out.splitlines() if ln.startswith("    ERROR ") and "is damaged" in ln and "is not a whole number" in ln]
    check(code == 3 and len(named) == 2 and any(ln.startswith("resumed ") and "2.00 / 2" in ln for ln in out.splitlines())
          and "Traceback" not in out + err,
          "CLI: a row whose recorded budget, or whose token count, is a number of 400 digits makes its cell an ERROR named "
          "'... is not a whole number' (exit code 3), the other cells are scored, nothing raises; got %r / %r / %r"
          % (code, [ln[:60] + " ... " + ln[-60:] for ln in named], err[-200:]))
    code, out, err = _cli(tests, [clean[0], json.dumps(clean[1])[:40], clean[2]])
    check(code == 1 and not out.strip() and "line 2 is not JSON" in err and "nothing was scored" in err,
          "CLI: a line that is not JSON is named and nothing is scored (exit code 1); got %r / %r" % (code, err[:160]))
    # review of the repair, 2026-12-07: a results file that is not UTF-8 (what ">" writes in Windows
    # PowerShell 5.1) and a row whose meta is not an object ended in a traceback (the second only with
    # bench/scoring.py importable, so the two modes differed)
    code, out, err = _cli(tests, clean[:3], encoding="utf-16")
    check(code == 1 and not out.strip() and "is not UTF-8 text" in err and "nothing was scored" in err,
          "CLI: a results file in another encoding (UTF-16) is refused in one line, nothing is scored, exit code 1; got %r / %r"
          % (code, err[:160]))
    # Rows of another instance set (integration of 2026-12-07; until then this command line did not look
    # at meta.tests_seed, and rows of the public set were graded against the live tests file without a
    # word). The seed entry of a live set is "live-<fingerprint of its content>".
    stamped = lambda some, entry: [dict(r, meta=dict(r["meta"], tests_seed=entry)) for r in some]
    live = "live-0123456789ab"
    clean_out = _cli(tests, clean)[1]                       # the printout of the same rows without stamps
    code0, out0, err0 = _cli(tests, stamped(clean, live), seed=live)
    check(code0 == 0 and out0 == clean_out and clean_out.strip() and "NOT SCORED" not in err0,
          "CLI: rows that carry the seed entry of the tests file are scored (the same printout as without stamps); got %r / %r"
          % (code0, err0[:160]))
    for entry, what in ((20261205, "the public set against a live tests file"), ("live-ba9876543210", "another live set"),
                        ("live", "a live set of before the fingerprint")):
        code, out2, err = _cli(tests, stamped(clean, entry), seed=live)
        check(code == 1 and not out2.strip() and "NOT SCORED" in err and ("holds %d row(s) generated from another instance set" % len(clean)) in err
              and ("%d row(s) of set %r" % (len(clean), str(entry))) in err and repr(live) in err and "Nothing was scored" in err
              and "Traceback" not in err,
              "CLI: rows of %s are refused - nothing is scored, the message says how many rows of which set, exit code 1; "
              "got %r / %r" % (what, code, err[:200]))
    code, out2, err = _cli(tests, stamped(clean[:-1], live) + stamped(clean[-1:], 20261205), seed=live)
    check(code == 1 and not out2.strip() and "holds 1 row(s) generated from another instance set" in err,
          "CLI: one row of another set among rows of the right one - the file is refused as a whole; got %r / %r" % (code, err[:200]))
    code, out2, err = _cli(tests, clean, seed=live)
    check(code == 0 and out2 == clean_out, "CLI: rows without a stamp are graded as they stand; got %r / %r" % (code, err[:160]))
    check(checker.rows_of_another_set({"seed": live, "tests": list(tests.values())}, stamped(clean, 20261205) + clean + [None, "x"])
          == {"20261205": len(clean)} and checker.rows_of_another_set({"seed": 20261205, "tests": list(tests.values())},
                                                                    stamped(clean, "20261205")) == {},
          "rows_of_another_set counts the rows stamped with another entry, by entry; a stamp written as text is the same stamp")
    # a sample index that is not a whole number: 1 and "1" would be two samples of one cell
    twins = [_row("twins", tests["a"], "Work.\nFinal answer: 42\n", 1), _row("twins", tests["a"], "Work.\nFinal answer: 42\n", "1"),
             _row("twins", tests["b"], "Work.\nFinal answer: 7\n", 1)]
    t_cells, t_errors = checker.score(tests, twins)
    check("a" not in t_cells.get("twins", {}) and "sample index '1' is not a whole number" in t_errors.get("twins", {}).get("a", "")
          and "drift" not in t_errors["twins"]["a"] and t_cells["twins"]["b"]["frac"] == 1.0,
          "cells: a sample index that is not a whole number is an error of the cell by that name, %s bench/scoring.py (the "
          "copy of the rule counted 1 and \"1\" as two samples); got %s" % ("without" if standalone else "with", t_errors))
    odd = dict(_row("odd-meta", tests["a"], "Work.\nFinal answer: 42\n"), meta="x")
    code, out, err = _cli(tests, clean + [odd])
    check(code == 3 and any(ln.startswith("    ERROR a: not scored - ") and "`meta` that is not an object" in ln for ln in out.splitlines())
          and any(ln.startswith("resumed ") and "2.00 / 2" in ln for ln in out.splitlines()),
          "CLI: a row whose meta is not an object makes its cell an ERROR (exit code 3) - %s bench/scoring.py - and the other "
          "cells are scored; got %r / %r" % ("without" if standalone else "with", code, out[-200:]))
    if standalone:
        return
    scoring = checker._scoring
    if not check(scoring is not None and hasattr(scoring, "score_cell") and hasattr(scoring, "stop_kind"),
                 "bench/scoring.py is importable next to this suite (bench/v2/reasoning -> bench)"):
        return
    check(not any("drift" in msg for per in errors.values() for msg in per.values()),
          "cells: bench/scoring.py and the rule written out in checker.py agree on every cell of the fixture")
    by_cell = {}
    for r in rows:
        by_cell.setdefault((r["model"], r["test_id"]), []).append(r)
    same, refused = True, False
    for (m, tid), rs in by_cell.items():
        try:
            s = scoring.score_cell(rs, lambda r, _t=tests[tid]: grade_one(_t, r["response"], r))
        except scoring.MixedSamplesError:
            refused = refused or (m, tid) == ("mixed", "a")
            continue
        same = same and (round(s["frac"], 9), s["k"]) == got[m][tid]
    check(same and refused, "cells: scoring.score_cell, called directly, gives the same score and the same refusal for every cell")
    # the drift alarm: a scoring.py that scored a cell differently would be reported, not silently used
    class Drifted(object):
        @staticmethod
        def score_cell(cell_rows, grade):
            s = scoring.score_cell(cell_rows, grade)
            if s is not None and cell_rows[0]["model"] == "one-wrong":
                s = dict(s, frac=1.0)
            return s
    keep = checker._scoring
    try:
        checker._scoring = Drifted
        d_cells, d_errors = checker.score(tests, clean)
    finally:
        checker._scoring = keep
    check("cell rule drift" in d_errors.get("one-wrong", {}).get("a", "") and "a" not in d_cells.get("one-wrong", {})
          and d_cells["resumed"]["a"]["frac"] == 1.0,
          "cells: a difference between scoring.score_cell and this file's rule is an error of that cell; got %s" % d_errors)
    # stop kinds: the same answer as scoring.stop_kind for every row that records its budget
    t48 = _I(42)
    pre = scoring_before_1211(scoring)
    differ, n_rows, held = [], 0, 0
    for count in (None, 0, 1, 900, 47999, 48000, 60000, "x"):
        for done in (None, "", "stop", "length", "load"):
            for where in ("meta", "row"):
                for cap in (48000, 20000):
                    for ok_http in (True, False):
                        for resp in ("Work.\nFinal answer: 42\n", "", "ERROR: timed out"):
                            row = {"tier": "v2_reasoning", "ok_http": ok_http, "eval_count": count, "response": resp,
                                   "meta": {"num_predict": cap}}
                            if done is not None:
                                (row["meta"] if where == "meta" else row)["done_reason"] = done
                            n_rows += 1
                            mine, theirs = checker.stop_kind(t48, row, resp), scoring.stop_kind(row)
                            want = stop_rule_1211(row, theirs, pre)
                            held += want != theirs
                            if mine != want:
                                differ.append((row, mine, theirs))
    check(not differ, "stop_kind gives what bench/scoring.stop_kind gives on %d synthetic rows that record meta.num_predict - "
          "None on a transport failure (ok_http false, or a text 'ERROR: ...': no answer, not an unfinished generation), "
          "'aborted' on text with no token count and a stop reason other than 'stop' (external audit 2026-12-11, 4.3.c and "
          "6.3); first difference: %s" % (n_rows, differ[:1]))
    print("   stop kinds: %d synthetic rows, %d differences from bench/scoring.stop_kind%s" % (
        n_rows, len(differ), "" if not pre else "; bench/scoring.py is older than its repair after the external audit of "
        "2026-12-11 (6.3): %d rows were held to the rule of that repair instead of to its answer" % held))


def scoring_before_1211(scoring):
    """True when bench/scoring.py predates its repair after the external audit of 2026-12-11 (6.3): it gives a stop
    kind to a text 'ERROR: ...' at the token cap."""
    return scoring.stop_kind({"tier": "v2_reasoning", "ok_http": True, "response": "ERROR: x", "eval_count": 10 ** 6,
                              "meta": {"num_predict": 1000}}) is not None


def stop_rule_1211(row, theirs, pre):
    """What a checker's stop_kind must give for `row`, where scoring.stop_kind gives `theirs`. A transport failure
    (ok_http false, or a text 'ERROR: ...') has no stop kind. From a scoring.py older than its repair after the
    external audit of 2026-12-11 (6.3) the answer is also corrected where that repair changed it: text with no token
    count (or 0) and a stop reason other than 'stop' or a length stop is aborted. With the repaired scoring.py its
    answer stands - there the two files must agree on every row."""
    resp = row.get("response")
    if row.get("ok_http") is False or (isinstance(resp, str) and resp.startswith("ERROR:")):
        return None
    if pre and theirs is None and isinstance(resp, str) and resp.strip():
        count = row.get("eval_count")
        try:
            zero = count is None or int(count) <= 0
        except (TypeError, ValueError, OverflowError):
            zero = False
        reason = row.get("done_reason")
        if reason is None:
            reason = (row.get("meta") or {}).get("done_reason")
        if zero and reason is not None and str(reason).strip().lower() not in ("", "stop"):
            return "aborted"
    return theirs


def test_audit_1211():
    """The repairs after the external audit of 2026-12-11 (4.3.c, 4.3.e, 4.3.f, 4.3.i), each with the
    case that showed the defect."""
    tests, rows, expect, _ = cell_fixture()
    ta = tests["a"]
    good_a = "Work.\nFinal answer: 42\n"
    # 4.3.c: a transport failure has no stop kind, whatever its token count or stop reason says
    kinds = [checker.stop_kind(ta, _row("m", ta, good_a, eval_count=48000, ok_http=False)),
             checker.stop_kind(ta, _row("m", ta, good_a, done="length", ok_http=False)),
             checker.stop_kind(ta, _row("m", ta, good_a, eval_count=None, done="", ok_http=False))]
    check(kinds == [None, None, None], "audit 4.3.c: stop_kind of a row with ok_http false is None at the cap, with done_reason "
          "length and with no token count (aggregate.py counted it as 'no answer' AND as an unfinished generation); got %s" % kinds)
    # 4.3.f: the order of the questions - transport failure, damaged row, unfinished generation, empty response
    got = [grade_one(ta, "", _row("m", ta, "", eval_count=48000, done="length"))[1],
           grade_one(ta, "", _row("m", ta, "", eval_count="abc"))[1],
           grade_one(ta, "", _row("m", ta, ""))[1],
           grade_one(ta, good_a, _row("m", ta, good_a, eval_count=48000, ok_http=False))[1]]
    check(got[0].startswith("unfinished (cap)") and got[1].startswith("damaged row: eval_count 'abc'")
          and got[2] == "no answer: empty response" and got[3] == checker.NO_ANSWER_ROW,
          "audit 4.3.f: an empty reply at the cap is named as unfinished, on a damaged row as damaged, else as empty; a "
          "transport failure first of all (until 2026-12-11 the empty reply was named first); got %s" % got)
    # 4.3.e: a test whose definition carries "annulled" counts nowhere on the command line
    tc = dict(_I(5), id="c", annulled={"date": "2026-12-11", "reason": "self-test"})
    three = dict(tests, c=tc)
    some = [_row("full", ta, good_a, k) for k in (1, 2, 3)] + [_row("full", tests["b"], "Work.\nFinal answer: 7\n", k)
                                                                for k in (1, 2, 3)]
    code, out, err = _cli(three, some + [dict(_row("full", tc, "Work.\nFinal answer: 5\n", 1), eval_count="abc")])
    line = next((ln for ln in out.splitlines() if ln.startswith("full ")), "")
    check(code == 0 and "2.00 / 2" in line and "NOT scored" not in line and "INCOMPLETE" not in line
          and "annulled, in no sum and no count: c" in out and "[annulled: in no count]" in out,
          "audit 4.3.e: an annulled test is listed, is in no sum and no count, and a cell of it that cannot be scored "
          "leaves the exit code at 0 (until 2026-12-11 the field was not read: 2.00 / 3 and exit code 3); got %r / %r"
          % (code, out[-300:]))
    # 4.3.i: cells of unequal size are no suite score; an unreadable tests file is a message and exit code 1
    uneven = [_row("uneven", ta, good_a, k) for k in (1, 2, 3)] + [_row("uneven", tests["b"], "Work.\nFinal answer: 7\n", 1)]
    code, out, err = _cli(tests, uneven)
    line = next((ln for ln in out.splitlines() if ln.startswith("uneven ")), "")
    check(code == 0 and "[INCOMPLETE: cells hold 1 to 3 samples - not a suite score]" in line,
          "audit 4.3.i: a sum over cells of 1 and 3 samples is marked INCOMPLETE, as the coding and long-context checkers "
          "and aggregate.py mark it; got %r" % line)
    tmp = tempfile.mkdtemp(prefix="v2_reason_selftest_")
    try:
        rf = os.path.join(tmp, "results.jsonl")
        with io.open(rf, "w", encoding="utf-8") as f:
            f.write(json.dumps(uneven[0]) + "\n")
        for content, what in ((None, "a tests file that is not there"), ("[1, 2]", "a tests file that is no tests file"),
                              ("{\"tests\": [", "a tests file that is not JSON")):
            tf = os.path.join(tmp, "tests.json")
            if content is not None:
                with io.open(tf, "w", encoding="utf-8") as f:
                    f.write(content)
            out_, err_ = io.StringIO(), io.StringIO()
            try:
                with contextlib.redirect_stdout(out_), contextlib.redirect_stderr(err_):
                    code = checker.main(["checker.py", tf, rf])
            except Exception as e:                                  # noqa: BLE001 - a traceback is the failure
                code = "raised %s" % type(e).__name__
            check(code == 1 and "nothing was scored" in err_.getvalue() and not out_.getvalue().strip(),
                  "audit 4.3.i: %s - a message and exit code 1, not a traceback; got %r / %r" % (what, code, err_.getvalue()[:160]))
            if os.path.exists(tf):
                os.remove(tf)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    test_audit_1211_review2(ta, good_a)


# the cases of the repair of bench/response_norm.py after the external audit of 2026-12-11 (section 3.1) that the
# copy in checker.py follows: (raw response, what normalize gives) and (raw response, reasoning_unclosed)
F96 = "Final answer: 96"
COT = "Let me think. 87 or 96?\n"
NORM_1211 = [
    ("<|channel>thought\n" + COT + "<channel|>\n<|channel>final\n" + F96 + "<channel|>\nHope this helps!", F96 + "\n\nHope this helps!"),
    ("<|channel>thought\n" + COT + "<channel|>\n<|channel>final\n" + F96 + "<channel|>", F96),
    ("<|channel>thought\n" + COT + "<channel|>" + F96 + "<channel|>\n<turn|>", F96 + "\n\n<turn|>"),
    ("<|channel>thought\na<channel|>b<channel|>c", "b\nc"),
    ("<|channel>final\nnegative<channel|>", "negative"),
    ("<|content_thinking|>" + COT + "<|end_message|>" + F96 + "<|end_message|>\nHope this helps!", F96 + "\n\nHope this helps!"),
    (COT + "<|end_message|>" + F96 + "<|end_message|>\nHope", F96 + "\n\nHope"),
    ("<think>the token <|message|>wrong<|end|> is harmony</think>\n" + F96, F96),
    ("<think>to=user<|message|>wrong<|end|></think>\n" + F96, F96),
    ("<|channel>thought\nx <|message|>wrong<|end|> y<channel|>" + F96, F96),
    ("<thinking>draft 87</thinking>\n" + F96, F96),
    ("<Thinking>draft 87</Thinking>\n" + F96, F96),
    ("<|channel|>analysis<|message|>" + F96, "<think>" + F96),
    # as before the repair
    ("<|channel>thought\n" + COT + "<channel|>" + F96, F96), (COT + "<channel|>" + F96, F96),
    ("<|content_thinking|>" + COT + "<|end_message|>" + F96, F96), ("<|channel>final\nnegative", "<|channel>final\nnegative"),
    ("<|channel|>analysis<|message|>cot 87<|end|><|start|>assistant<|channel|>final<|message|>" + F96 + "<|return|>", F96),
    ("<|channel|>analysis<|message|>" + F96 + "<|end|>", F96), ("I was thinking: " + F96, "I was thinking: " + F96),
]
UNCLOSED_1211 = [("<|channel|>analysis<|message|>" + F96 + "\n" + F96, True), ("to=self<|message|>" + F96, True),
                 ("<thinking>maybe " + F96, True), ("<|channel|>analysis<|message|>" + F96 + "<|end|>", False),
                 ("<|channel|>final<|message|>" + F96, False), ("<|channel>thought\na<channel|><|channel>final\nb<channel|>", False)]


def test_audit_1211_review2(ta, good_a):
    """The second review of the repairs of 2026-12-11: each problem it found, with the case that showed it. `ta` is a
    test whose answer is 42."""
    # 4.3.c / 6.3 of bench/scoring.py, followed here: a text 'ERROR: ...' is a transport failure; text with no token
    # count and a stop reason other than 'stop' is aborted
    err = "ERROR: timed out"
    got = [checker.stop_kind(ta, _row("m", ta, err, eval_count=48000), err),
           checker.stop_kind(ta, _row("m", ta, err, done="length"), err),
           checker.grade_one(ta, err, _row("m", ta, err, eval_count=48000))]
    check(got == [None, None, (False, checker.NO_ANSWER_ROW)],
          "review 4.3.c: a text 'ERROR: ...' (ok_http true) has no stop kind at the cap or with done_reason length, and holds "
          "no answer (aggregate.py reads it as no answer; until then it was also an unfinished generation); got %s" % (got,))
    for reason in ("error", "unload"):
        r = _row("m", ta, good_a, eval_count=0, done=reason)
        got = (checker.stop_kind(ta, r, good_a), checker.grade_one(ta, good_a, r))
        check(got[0] == "aborted" and not got[1][0] and got[1][1].startswith("unfinished (aborted)") and reason in got[1][1],
              "review 6.3: text with 0 tokens and the stop reason %r is aborted, as bench/scoring.py reads it since its repair "
              "(until then: finished, and graded); got %s" % (reason, got))
    r = _row("m", ta, good_a, eval_count=0, done="stop")
    check(checker.stop_kind(ta, r, good_a) is None and checker.grade_one(ta, good_a, r)[0],
          "review 6.3: text with 0 tokens and the stop reason 'stop' is finished, as before")
    # the cut before the normaliser (dropped): it kept only the last 8 opening markers after the last closing one and
    # could cut away the marker that opened the reasoning - a draft's answer inside an unclosed <think> then passed
    a = "Final answer: 42"
    for opener in ("<|channel>final\n", "<|channel>other\n"):
        for n in (8, 9, 12):
            text = "<think>I guess. " + a + "\n" + (opener + a + "\n") * n
            got = grade_one(ta, text, _row("m", ta, text))
            check(not got[0] and "ends inside its reasoning" in got[1],
                  "review (found while repairing 3.1): an unclosed <think> followed by %d Gemma headers %r fails - the "
                  "response ends inside its reasoning (until 2026-12-11 the cut before the normaliser dropped the <think> "
                  "and the draft's answer passed); got %r" % (n, opener.strip(), got))
    for n in (8, 12):
        text = (("<|channel>final\nx\n") * n) + a
        check(grade_one(ta, text, _row("m", ta, text))[0],
              "review: %d unclosed Gemma 'final' headers and then the final line pass, as before" % n)
    # 3.1: the copy of the normaliser follows the repair of bench/response_norm.py
    for raw, want in NORM_1211:
        got = checker.builtin_normalize(raw)
        check(got == want, "audit 3.1: the copy of the normaliser gives %r for %r (got %r)" % (want, raw[:60], got))
    for raw, want in UNCLOSED_1211:
        got = checker.builtin_reasoning_unclosed(raw)
        check(got is want, "audit 3.1: the copy of reasoning_unclosed gives %r for %r (got %r)" % (want, raw[:60], got))
    # 3.1: the verdicts, with the normaliser in use (bench/response_norm.py where it can be imported) and with the copy
    a, w = "Final answer: 42", "Final answer: 87"
    cot = "Let me think. 87 or 42?\n"
    cases = [("3.1.1.a a Gemma 'final' block and a closing line", "<|channel>thought\n" + cot + "<channel|>\n<|channel>final\n"
              + a + "<channel|>\nHope this helps!", True),
             ("3.1.1.a a second Inkling terminator and a closing line", "<|content_thinking|>" + cot + "<|end_message|>" + a
              + "<|end_message|>\nHope this helps!", True),
             ("3.1.2 a harmony analysis block left open", "<|channel|>analysis<|message|>" + a, False),
             ("3.1.2 a harmony to=self block left open", "to=self<|message|>" + a, False),
             ("3.1.3 a harmony token quoted in closed reasoning", "<think>the token <|message|>" + w + "<|end|> is harmony</think>\n"
              + a, True),
             ("3.1.4.a <thinking> never closed", "<thinking>maybe\n" + a, False),
             ("3.1.4.b a closed <thinking> block after the answer", a + "\n<thinking>\n" + w + "\n</thinking>", True),
             ("3.1.4.a <thinking> never closed, then 9 Gemma 'final' headers", "<thinking>draft " + a + "\n"
              + "<|channel>final\ny\n" * 9 + a, False),
             ("3.1.2 an open harmony analysis block, then 9 Gemma 'final' headers", "<|channel|>analysis<|message|>" + a
              + "\n" + "<|channel>final\nq\n" * 9 + a, False),
             ("as before: one Gemma thought block", "<|channel>thought\n" + cot + "<channel|>" + a, True),
             ("as before: a terminated analysis block, then the final channel", "<|channel|>analysis<|message|>" + w
              + "<|end|><|start|>assistant<|channel|>final<|message|>" + a + "<|return|>", True)]
    keep = (checker._normalize, checker._reasoning_unclosed)
    which_ones = ("in use", "copy")
    canon = sys.modules.get("response_norm")
    if checker._normalize is not checker.builtin_normalize and canon is not None and not hasattr(canon, "_fold_paired"):
        # the copy-equality check fails already and says why; these verdicts are checked with the copy only
        which_ones = ("copy",)
        print("NOTE: bench/response_norm.py is older than its repair after the external audit of 2026-12-11 (3.1): the "
              "verdicts of section 3.1 are checked with the built-in copy only (the copy check fails until the two files "
              "are merged)")
    try:
        for which in which_ones:
            if which == "copy":
                checker._normalize, checker._reasoning_unclosed = checker.builtin_normalize, checker.builtin_reasoning_unclosed
            for what, text, want in cases:
                ok, why = checker.grade_one(ta, text, _row("m", ta, text))
                check(ok is want, "audit 3.1 (%s normaliser): %s - %s%s; got %r" % (
                    "the" if which == "in use" else "the built-in copy of the", what, "passes" if want else "fails",
                    "" if what.startswith("as before") else " (until 2026-12-11 the other way)", why))
    finally:
        checker._normalize, checker._reasoning_unclosed = keep


def _load(name):
    with io.open(os.path.join(HERE, name), "rb") as f:
        raw = f.read()
    check(all(b < 128 for b in raw), "%s is pure ASCII (non-ASCII text is \\u-escaped)" % name)
    return json.loads(raw.decode("utf-8"))


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    argv = sys.argv[1:]
    quick = "--quick" in argv
    SHOW_LIVE[0] = "--show-live" in argv
    which = argv[argv.index("--set") + 1] if "--set" in argv and argv.index("--set") + 1 < len(argv) else "both"
    if which not in ("public", "live", "both"):
        print("usage: python selftest.py [--set public|live|both] [--quick] [--show-live]")
        return 2
    t0 = time.time()
    test_checker()
    loaded = {}
    for kind in ("public", "live"):
        if which not in (kind, "both"):
            continue
        tests_file, ref_dir = SETS[kind]
        if not os.path.exists(os.path.join(HERE, tests_file)):
            if kind == "live" and which == "both":
                print("NOTE: %s is not here - the live set was not checked (python gen.py --live builds it)" % tests_file)
                continue
            check(False, "%s is missing - run: python gen.py --%s" % (tests_file, kind))
            continue
        suite = _load(tests_file)
        loaded[kind] = suite
        name = "%s (the %s set)" % (tests_file, kind)
        HIDE[0] = kind == "live" and not SHOW_LIVE[0]
        try:
            test_contract(suite, name, kind)
            test_tasks(suite, None, name, ref_dir)
            test_generator(suite, name, kind)
        finally:
            HIDE[0] = False
    if "public" in loaded and "live" in loaded:
        # the guarantee of gen.build (test_seed_protection), seen on the two sets on disk: it holds for
        # every live seed by construction, so a season rotation cannot break this check
        # (a task named in gen.SAME_PROMPT_AS_PUBLIC_ALLOWED is the documented exception and is left out)
        same = [a["id"] for a, b in zip(loaded["public"]["tests"], loaded["live"]["tests"])
                if a["prompt"] == b["prompt"] and a["id"] not in gen.SAME_PROMPT_AS_PUBLIC_ALLOWED]
        check(not same and loaded["public"]["instance_set"] != loaded["live"]["instance_set"],
              "no task of the live set has the prompt it has in the public set (identical: %s)%s"
              % (", ".join(same) or "none", exempt_note()))
    base = loaded.get("public") or loaded.get("live")
    if base is not None:
        test_generator_rules(base, quick or "public" not in loaded)
        test_seed_protection(quick)
        test_robustness(base)
    n_norm = test_normaliser_copy()
    print("   normaliser: %s" % ("the copy in checker.py equals bench/response_norm.py on %d texts" % n_norm if n_norm
                                 else "bench/response_norm.py is not importable from here - its copy in checker.py was "
                                      "checked by the table of section A only"))
    if checker._scoring is None:
        # the suite directory on its own (a copy without the benchmark around it)
        print("NOTE: bench/scoring.py is not importable from here - the cell rule and the stop kinds were checked as "
              "they are written in checker.py; the comparison with scoring.py was skipped")
        test_cells(standalone=True)
    else:
        test_cells()
    test_audit_1211()
    print("-" * 78)
    if FAILS:
        print("SELFTEST FAILED: %d of %d checks failed" % (len(FAILS), COUNT[0]))
        for m in FAILS[:40]:
            print("  - " + m)
        return 1
    sets = ", ".join("%s set %s" % (k, s["seed"] if k == "live" else "%s (seed %s)" % (s["instance_set"], s["seed"]))
                     for k, s in loaded.items())
    print("selftest OK: %d checks, 0 failures, %.1f s  (%s%s)"
          % (COUNT[0], time.time() - t0, sets, "" if quick or "public" not in loaded else ", plus a fresh instance set"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
