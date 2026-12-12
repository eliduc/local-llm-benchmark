# -*- coding: utf-8 -*-
"""Regression tests for grader_reason.py - one group per defect of the external audit (2026-12-05).

Self-contained on purpose: the test definitions are inline, so the cases stay valid when
tests_reason3.json is regenerated with other numbers. The responses are the shapes found in the
real corpus (model named in the note where a row was copied). Column PRE says what the pre-audit
grader did with the case: "wrong" = it returned the opposite verdict (the case is a regression
test for the fix), "same" = it already agreed (the case guards behaviour that must not change).

Besides the case table: committed_answer() on text as response_norm hands it over (DIRECT), the
cut-position property (a generation cut at the token cap gets the same verdict wherever the cut
falls - _cut_position_checks), reason strings, and the CLI aggregation.

INTEG (2026-12-06, the integration pass) is a second case table with its own column POST: what
the grader did BEFORE that pass - the copy in _backup_post_fixes_20261206, with the scoring.py
of that day. "wrong" = another verdict or another reason there (a regression test for the
pass), "same" = it already agreed (a guard rail, or a case that pins a branch no test pinned).
Topics: the stop kind in the reason of an unfinished row (token cap / done_reason length /
aborted by the engine); one rule for a response that ends inside its reasoning, shared with the
text grader; "411 - the smallest ..."; the phrase "Final Answer" as a heading; labels joined by
"or"; a sign after a wrapper's brace; "**" as power; and COST - grading is linear in the length
of the response, timed in CPU seconds on inputs of up to 1 MB.

REPAIR (2026-12-06, the review of that pass) is a third table. Its column WAS says what the
grader did as the integration pass left it, before the review: "wrong" = another verdict or
another reason there, "same" = it already agreed. Topics: a response graded without its row counts
as finished (also one that ends inside its reasoning); text IN FRONT of an unclosed reasoning
block is the response, and a second thought inside the block does not overrule it; a row whose
text is the engine's reasoning field; a dash followed by a correction ("96 - no wait, 87"); an
expression written with units ("131 liters - 35 liters = 96 liters"); two shapes that were
still quadratic. REPAIR rows are judged against the pre-review snapshot only (there is no backup
folder of that state; the repair kept a copy in its scratch folder), not by --post.

ROUND3 (2026-12-06, third report of the external auditor, finding 4 and 6.2) is a fourth table.
Its column WAS says what the grader did before that round - the copy in
_snapshot_pre_round3_20261206: "wrong" = another verdict or another reason there, "same" = it
already agreed (a guard rail round the change). Topics: ONE VALUE per committed line (rule 6 of
grader_reason.py) - hedges, conditions, a second value, an expression left unevaluated, the
value of another unknown (`answer_var`), labels of another subject (`subject`), boxes, a line
that runs on; SELF-CORRECTION and its switch; the command line (a cell of several samples is
listed as soon as one sample is lost, its speed is the median over its samples, a cell that
mixes two layouts is an error, not a traceback); and - as guard rails, they held before - an
unfinished generation whose text is the engine's reasoning field has delivered nothing, for
each of the three ways a generation can be left unfinished. ROUND3 rows are judged by --round3
only: the older copies know neither the rule nor the test fields.
The review of rule 6 (2026-12-07, same round, same WAS column) added the groups "in brackets",
"formula", "line below" and the second "denied" and "not a second value" groups: the auditor's
self-correction in the two other places a model can put it - in brackets behind the answer and
on the line below the final line; that line read with the final line when it opens with a word
of a closed list or is very short ("96" / "The answer is 87.", "96" / "87"); a parenthetical
read by the rule of the line ("96 (it is 87)"); brackets that are part of a formula; bounds
("at least 96"); a value or label rejected BEHIND its name ("96, which is wrong", "knight?
No."); "if not" as a hedge; a denial that belongs to the label in front ("not knave but
knight"); "_87_" as emphasis; the task restated behind the value ("354 ... divisible by 13").
The command-line checks gained the annulled test (shared contract 4 of the round: graded and
shown, counted nowhere).
REVIEW3 (2026-12-07, the review of that round) is a fifth table with two columns: SNAP says what
the grader of _snapshot_pre_round3_20261206 does with the case, WAS what the files did as the
review found them (the repair kept a copy in its scratch folder) - "wrong" = another verdict or
another reason there, "same" = it already agreed. Topics, one group each: WHOSE LABEL - the
names of a `subject` test never excuse a second label (a full solution names several labels and
fails; for a day it passed, and written label first a wrong solution passed with it), they
only take the one label of a line away when the line says it of somebody else, in a sentence
or as a pair ("Ben is the chef", "Chef: Ben"); THE ASKED UNKNOWN - an unknown named twice with
two values, and every spelling of "y = 7" (":", "is", ":=", an arrow); ONE STATEMENT - the last
of two stated values does not win ("It is 87. It is 96.", "96 in case 1, 87 in case 2");
DENIED OR BOUNDED - contractions and comparison signs; THE LINE BELOW - words of conclusion
and what may stand in front of a listed word; ROUNDING - a decimal next to a fraction;
REASONING FIELD - the row's marks compared without regard to case. Rows whose note says
KNOWN CAUTIOUS FAIL are right answers the rule loses, rows that say KNOWN LIMIT wrong or
doubtful ones it lets through: both are pinned so that they do not move unnoticed.
REVIEW3 rows are judged by --review3 (column WAS) and by --round3 (column SNAP).
With them goes one property, checked on 4,500 random lines (_names_only_take_away): no line
passes on a test that names its subject and fails on the same test without the names.
Nine cases of the older tables moved to REVIEW3 with that review (one of CASES, one of REPAIR,
seven of ROUND3): full solutions that passed on a `subject` test and fail now.
DOC6 holds every example that the docstring of rule 6 quotes, with the verdict the text gives
it; it is judged against the current code only.
REVIEW4 (2026-12-08, the fourth external review, finding 3.7.2) is a sixth table. Its column WAS
says what the files did as that review found them (the engineer kept a copy in his scratch
folder): "wrong" = another verdict or another reason there, "same" = it already agreed. Topics:
AN EXACT VALUE (rule 7 of grader_reason.py) - a word or sign of approximation in front of the
value, behind it, in brackets or at the head of the line fails the line ("approximately 96",
"~96", "96 or so", "96 (approx.)"), and the honest lines that must not start failing ("exactly
96", a unit, a thousands separator, a self-correction that ends in a clean number, a mark that
stands on another number, a congruence, "9/19 ≈ 0.4737" on a fraction test); LOWEST TERMS (rule
8) - a fraction test whose definition carries `lowest_terms` (FRACR, as the live t05 does) takes
the value as a fraction in lowest terms only, a test without the field grades the value alone.
Rows whose note says KNOWN LIMIT are doubtful lines the closed lists let through, KNOWN CAUTIOUS
FAIL a right answer they lose: both are pinned. REVIEW4 rows are judged by --review4 only.
The review of that work (the same day) added four groups to the table: APPROXIMATE TYPOGRAPHY -
the same words behind a glued unit, a dash, a colon or an ellipsis, in square brackets and
between single emphasis marks ("96L approx.", "96 liters - approximately", "96 [approx.]",
"*about* 96"), with the honest lines next to them; EXACT IN BRACKETS - the exact value in
brackets behind its rounding states the value ("≈ 0.4737 (exactly 9/19)", "≈ 96 (exactly 96)":
the second was a KNOWN CAUTIOUS FAIL of this table and is a pass); DENIED MARK - "not
approximately, exactly 96"; LOWEST TERMS, LONG LINE - a line too long to examine passes only
when every spelling of its value is the reduced one.
One case moved here from REVIEW3: "~7" was a pass ("a tilde in the answer is not the mark of a
struck value") and is a fail - the tilde is the mark of an approximate value.
DOC7 holds every example that the docstring of rules 7 and 8 quotes; like DOC6 it is judged
against the current code only.
Five cases of the older tables changed with that round. Three now name what the test asks
about (NUM7X: answer_var x; JOBS: subject Ada), as the live tests t02 and t08 do - their
verdicts did not move, and without those fields the same lines fail (ROUND3). Two were PASS
and are FAIL under rule 6 ("96 liters - 35 fewer than before", "96 liters = 96000 ml"): they
moved to ROUND3.
REVIEW5 (2026-12-09, the fifth external review, finding 3.4) is a seventh table, and it is about
a reason, not a verdict. A final line that gives a value and a tolerance with the sign typed in
ASCII ("96 +/- 1", "96 +- 1") failed with "got 1.0 expected 96.0"; it fails now with the reason
the sign itself always got ("96 ± 1": several values). The table pins those reasons, the honest
lines next to them, and the KNOWN LIMIT that the rewording leaves: the line is still read as the
number behind the sign, so it passes on a test that expects that number. With the table goes
one property, checked on generated lines (_tolerance_is_reason_only): graded with the list of
ASCII tolerance signs emptied, no line changes its verdict, and a reason differs only on a line
that fails and holds such a sign. REVIEW5 is judged against the current code only.

AUDIT1211 (2026-12-11, the external audit of the published repository, section 6.2) is an
eighth table, judged against the current code; its WAS column says what the grader of 931675d
(the audited commit) does with each line - "wrong" there, "same" as now - and is checked with
--audit1211 against a copy of that commit. A minus in front of \frac or of a bracket is the sign
of the value; ".5" is a number; a box followed by "no wait, 87" is corrected like any other final
line - but only by a correction that takes the box back, with nothing but the corrected value
behind it: a box followed by "(wait, 87 was my first guess)" names two values and fails, as on
931675d (the review of 2026-12-12; the first version of the fix, f2f44d1, passed it for 87, and
`python -B selftest_reason_audit.py <copy of f2f44d1>` fails those rows), and so does a box
followed by "wait, 87?" - a question mark behind the correction asks, it does not take the box
back (2026-12-12; d0de52e passed it for 87); "0.4737
(approximately 9/19)" does not state the reduced fraction; "-0.499" is not a rounding of -1/2;
"about x = 7" is an approximate value. "9/19, so 18/38" keeps its PASS on purpose (one spelling
in lowest terms is enough - the rule METHODOLOGY.md states). With the table go more
checks: a row the scoring cannot read makes the command line report the cell, not crash
(scoring.record_problem), and per_cell.py and score_tags.py refuse such a row by name; `--code-dir`
of the two tools refuses a code dir whose scoring.py differs from the one the tool runs with
(section 6.4: such a run was graded half with each version), and per_cell.py's legend promises no
fraction for a sampled file, which it refuses; and the cost check itself (_linear) gives a step below 1 MB a limit that
grows with its size, so a linear grader that a busy host slows down no longer fails it at 512,000
characters, while a quadratic one still stops long before 1 MB.

Run:  python -B selftest_reason_audit.py                                        (selftest_reason.py runs it too)
      python -B selftest_reason_audit.py _backup_post_fixes_20261206 --post     checks the POST column: every
            "wrong" case and every [integ] check FAILS on that copy, everything else passes there
      python -B selftest_reason_audit.py <snapshot> --prerepair                 checks the WAS column the same
            way against the files as the integration pass left them
      python -B selftest_reason_audit.py _snapshot_pre_round3_20261206 --round3 checks the WAS column of ROUND3
            and the SNAP column of REVIEW3: every "wrong" case and every [round3] check FAILS on that copy,
            everything else passes there
      python -B selftest_reason_audit.py <copy of the files as the review of 2026-12-07 found them> --review3
            checks the WAS column of REVIEW3 the same way
      python -B selftest_reason_audit.py <copy of the files as the review of 2026-12-08 found them> --review4
            checks the WAS column of REVIEW4 the same way; every other check passes on that copy
      python -B selftest_reason_audit.py <copy of commit 931675d> --audit1211
            checks the WAS column of AUDIT1211 and the record checks that go with it: every "wrong"
            check FAILS on that copy, every "same" row passes there (the two checks of _linear test
            this file, not the copy, and are not judged there)
"""
import contextlib, io, json, os, re, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
_MAIN = __name__ == "__main__"
_ARGS = [a for a in sys.argv[1:] if not a.startswith("--")] if _MAIN else []
POST = _MAIN and "--post" in sys.argv
PRE = _MAIN and "--prerepair" in sys.argv
R3 = _MAIN and "--round3" in sys.argv
RV = _MAIN and "--review3" in sys.argv
R4 = _MAIN and "--review4" in sys.argv
A12 = _MAIN and "--audit1211" in sys.argv
CODE = os.path.abspath(_ARGS[0]) if _ARGS else HERE
if CODE != HERE:
    sys.path.insert(0, CODE)          # grader_reason, response_norm and scoring of that copy
import grader_reason
from grader_reason import grade_one

NUM7 = {"id": "n7", "verify_type": "numeric", "expected": 7}
NUM96 = {"id": "n96", "verify_type": "numeric", "expected": 96}
NUM354 = {"id": "n354", "verify_type": "numeric", "expected": 354}
NUM659 = {"id": "n659", "verify_type": "numeric", "expected": 659}
NUM961 = {"id": "n961", "verify_type": "numeric", "expected": 961}
FRAC = {"id": "f", "verify_type": "fraction", "expected": [9, 19]}
FRACR = dict(FRAC, id="fr", lowest_terms=True)        # a test whose prompt asks for a reduced fraction (the live t05)
KK = {"id": "kk", "verify_type": "label", "labels": ["knight", "knave"], "expected_label": "knight"}
JOB = {"id": "job", "verify_type": "label", "labels": ["nurse", "pilot", "chef", "actor"], "expected_label": "chef"}
WORD = {"id": "w", "verify_type": "word", "expected": ["brit"],
        "prompt": "Four houses in a row. Each has a distinct color (red, green, blue, white), nationality "
                  "(Dane, Brit, Swede, Finn), pet (cat, dog, bird, fish), and drink (tea, milk, coffee, water).\n"
                  "Clues:\n- The Brit lives in the red house.\nWhich nationality keeps the dog?"}
WORD_BARE = {"id": "wb", "verify_type": "word", "expected": ["brit"]}                 # no prompt, no labels
WORD_LABELS = {"id": "wl", "verify_type": "word", "expected": ["brit"], "labels": ["Dane", "Brit", "Swede", "Finn"]}
# a second accepted spelling that is not in the prompt's candidate list
WORD_SYN = dict(WORD, id="ws", expected=["brit", "british"])
NUM25 = {"id": "n25", "verify_type": "numeric", "expected": 25}
# Tests that say what they ask about, as the live t02 / t08 / t09 / t10 do since 2026-12-06 (the
# grader of before that day ignores the fields, so a case keeps its old verdict on the old copies).
NUM7X = dict(NUM7, id="n7x", answer_var="x")
JOBS = dict(JOB, id="jobs", subject="Ada", other_subjects=["Ben", "Coe", "Dia"])
KKS = dict(KK, id="kks", subject="Fi", other_subjects=["Ari", "Cy", "El", "Bo"])
WORDS = dict(WORD, id="words", subject="dog", other_subjects=["cat", "bird", "fish"])

# a base-tier row whose generation stopped at the token cap, and one that stopped by itself
CUT = {"tier": "reason3", "ok_http": True, "eval_count": 20000, "meta": {"num_predict": 20000}}
DONE = {"tier": "reason3", "ok_http": True, "eval_count": 812, "meta": {"num_predict": 20000}}


def L(*lines):
    return "\n".join(lines)


EIKOS_BLOCK = L("We count integers from 1 to 1213 divisible by at least one of 3, 5, or 7.",
                r"\[", "404 + 242 + 173 - 80 - 57 - 34 + 11 = 659.", r"\]", "",
                "Final answer: 659", "Rationale: ")

# Loops that run into the token cap (shapes of TheDrummer_Orion-26B t08 and Fara1.5-4B t10).
# ORION: still deliberating - the final-answer line is one step of a verification loop.
# FARA4: settled - the answer was given, then the same final line again and again with a
#        restatement in between ("</answer>" stands in for the closing tag of the real row so that
#        the case does not depend on what response_norm does with reasoning tags).
ORION_LOOP = L("    *   Wait, let me re-read the clues one more time.", "    *   1. Dia is not the nurse.",
               "    *   2. Ben is not the chef.", "", "    *   Everything is correct.", "",
               "    *   Ada's job is chef.", "", "    *   Final answer: chef.", "", "")
ORION_HEAD = "    *   People: Ada, Ben, Coe, Dia\n    *   Jobs: nurse, pilot, chef, actor\n\n"
FARA4_LOOP = ("I have already solved the puzzle and confirmed that House 3 contains the Brit who keeps the dog.\n\n"
              + "Final answer: Brit\n</answer>\n\n" * 5)
FARA4_HEAD = "All clues satisfied. Dog is kept by the Brit.\n\nFinal answer: Brit\n</answer>\n\n"

# (group, test, response, row, want_pass, PRE, note)
CASES = [
    # ---- audit #2: g_word must not search the whole response -------------------------------
    ("#2 word", WORD, L("The Brit lives in the red house. So the dog is with the Dane.", "Final answer: Dane"),
     None, False, "wrong", "reasoning quotes the clue, answer names another nationality (devstral:24b)"),
    ("#2 word", WORD, L("House 3: red, Brit, water. The dog belongs to the Swede in house 3.", "",
                        "**Final answer:**", "Final answer: <Swede>"),
     None, False, "wrong", "NVIDIA-Nemotron-3-Nano-Omni"),
    ("#2 word", WORD, L("- House 3: red, Brit", "", "**Final answer: The Dane keeps the dog.**"),
     None, False, "wrong", "Luciole-23B"),
    ("#2 word", WORD, "Final answer: Swede. (The Brit has the fish.)",
     None, False, "wrong", "the expected word appears after the committed candidate"),
    ("#2 word", WORD, L("   - House 3: red, Brit, dog, water", "", "**Final answer: <dog>**."),
     None, False, "wrong", "kanana2-30b: the final line names no nationality"),
    ("#2 word", WORD, L("The Brit lives in the red house. The dog must be in house 3, the red one,",
                        "but let me re-read: the animal is in H2 = red,"),
     CUT, False, "wrong", "EXAONE-4.5-33B: cut at the cap inside the reasoning, no final line"),
    ("#2 word", WORD, L("The Brit has the fish.", "The Sweger is house 2.", "The Swi"),
     DONE, False, "wrong", "Lythri-7B: runaway that ends mid-word below the cap"),
    ("#2 word", WORD_BARE, L("The Brit lives in the red house.", "Final answer: Dane"),
     None, False, "wrong", "word test without a candidate list: still only the committed line counts"),
    ("#2 word", WORD, L("House 3 is the Brit's house.", "", "Final answer: Brit"), None, True, "same", ""),
    ("#2 word", WORD, "**Final answer: The Brit keeps the dog.**", None, True, "same", ""),
    ("#2 word", WORD, "The Brit keeps the dog.", None, True, "same", "Qwopus3.8-27B-Flash: one line, no marker"),
    ("#2 word", WORD, "Final answer: <Brit>", None, True, "same", "answer typed into the template brackets"),
    ("#2 word", WORD, L("Final answer: Brit", "Rationale: the Dane keeps the bird and the Swede the fish."),
     None, True, "same", "Eikos-27B: a rationale after the final line must not fail the answer"),
    ("#2 word", WORD, "Final answer: the Brit, not the Dane", None, True, "same", ""),
    ("#2 word", WORD, "Final answer: Dane", None, False, "same", ""),
    ("#2 word", WORD_LABELS, "Final answer: Finn (the Brit keeps the cat)", None, False, "wrong", "explicit labels field"),
    ("#2 word", WORD_BARE, "Final answer: Brit", None, True, "same", ""),
    ("#2 word", WORD_SYN, "Final answer: British", None, True, "same",
     "every `expected` spelling counts, also one that is not in the prompt's candidate list"),
    ("#2 word", WORD_SYN, "Final answer: Brit", None, True, "same", ""),
    ("#2 word", WORD_SYN, "Final answer: Dane, not British", None, False, "wrong", "the alias inside a negation"),
    ("#2 word", WORD_SYN, L("The British one lives in the red house.", "Final answer: Swede"), None, False, "wrong", ""),

    # ---- audit #8: fractions --------------------------------------------------------------
    ("#8 fraction", FRAC, r"Final answer: \frac{9}{19}", None, True, "wrong", ""),
    ("#8 fraction", FRAC, r"Final answer: $\dfrac{9}{19}$", None, True, "wrong", ""),
    ("#8 fraction", FRAC, r"Final answer: \boxed{\frac{9}{19}}", None, True, "wrong", ""),
    ("#8 fraction", FRAC, r"**Final answer: \boxed{\dfrac{9}{19}}**", None, True, "wrong", "openthaigpt-r1-32b"),
    ("#8 fraction", FRAC, L(r"= \frac{1}{4} \cdot \frac{36}{19} = \frac{9}{19}", "$$", "", "---", "",
                           "### Final Answer", "", "$$", r"\text{Final answer: } \frac{9}{19}", "$$"),
     None, True, "wrong", "qwen3:32b"),
    ("#8 fraction", FRAC, L("P(R|B1) = 3/6 = 1/2 and P(R|B2) = 5/9.", "Yes, 9/19.", "", r"Final answer: \(\frac{9}{19}\)."),
     None, True, "wrong", "Whittle-Qwen-3.8-35B: an intermediate 1/2 was graded instead of the final line"),
    ("#8 fraction", FRAC, L("P(B1) = 1/2, P(R|B1) = 1/2.", "Final answer: 0.4737"),
     None, True, "wrong", "a decimal final answer lost to the first fraction of the derivation"),
    ("#8 fraction", FRAC, r"$$\boxed{\dfrac{9}{19}}$$", None, True, "wrong", "Qwen3.8-2B-Distill: no marker"),
    ("#8 fraction", FRAC, L("P(R) = 19/36.", "", r"The probability that the red ball came from Box 1 is \boxed{\dfrac{9}{19}}."),
     None, True, "wrong", "Bala-30B-A3B: no marker, the last line is the answer"),
    ("#8 fraction", FRAC, L("Is it 9/19? No.", r"Final answer: \frac{9}{26}"),
     None, False, "wrong", "a discarded 9/19 in the reasoning used to pass a wrong final line"),
    ("#8 fraction", FRAC, L("We get 0.4737.", r"Final answer: \frac{9}{28}"),
     None, False, "wrong", "same through the decimal fallback"),
    ("#8 fraction", FRAC, L("    *   P(B1|R) = (1/4) / (19/36) = 9/19", "", "    *   Final answer is 9/19.", "",
                           "    *   Box 1: 3 red, 3 blue", "    *   P(R|B1) = 3/6 = 1/2"),
     CUT, False, "wrong", "TheDrummer_Orion-26B: still re-deriving when the budget ran out"),
    ("#8 fraction", FRAC, "Final answer: 9/19", None, True, "same", ""),
    ("#8 fraction", FRAC, "Final answer: 18/38", None, True, "same", "not reduced, same value"),
    ("#8 fraction", FRAC, "Final answer: 0.474", None, True, "same", ""),
    ("#8 fraction", FRAC, "Final answer: (1/4)/(19/36) = 9/19", None, True, "wrong", "the value the line ends with"),
    ("#8 fraction", FRAC, "9/19", None, True, "same", ""),
    ("#8 fraction", FRAC, L("so we get 9/19 here", "Final answer: 1/2"), None, False, "same", ""),
    ("#8 fraction", FRAC, r"**Final answer: $\frac{9}{28}$**", None, False, "same", ""),
    ("#8 fraction", FRAC, "Final answer: 47.37%", None, True, "wrong", "a probability written as a percentage"),
    ("#8 fraction", FRAC, "Final answer: 47%", None, False, "same", "two digits are not the value (tolerance 0.001)"),
    ("#8 fraction", FRAC, "Final answer: -9/19", None, False, "same", ""),
    ("#8 fraction", NUM25, "Final answer: 25%", None, True, "same",
     "a NUMERIC test reads the number as written: the percent sign must not turn 25 into 0.25"),
    ("#8 fraction", NUM25, "Final answer: 0.25", None, False, "same", ""),
    ("#8 fraction", FRAC, L(r"$$", r"\boxed{\dfrac{9}{26}}", "$$", "", "Final answer:", "",
                           r"**Final answer: $\boxed{\dfrac{9}{26}}$**"), None, False, "same", "AMALIA-9B"),

    # ---- audit #9.1: \boxed anywhere outranked the final line -------------------------------
    ("#9.1 boxed", NUM961, L(r"so \boxed{x\equiv86\pmod{125}} and x = 961.", "", "Final answer: 961"),
     None, True, "wrong", "VibeThinker-3B: 86 was read out of an intermediate box"),
    ("#9.1 boxed", NUM961, L(r"\boxed{961} was my first result, but the recheck gives 861.", "Final answer: 861"),
     None, False, "wrong", "a box in the reasoning must not override the final line"),
    ("#9.1 boxed", NUM961, r"**Final Answer:** The last three digits of \(27^{176}\) are \(\boxed{961}\).",
     None, True, "same", "laguna-xs-2.1: a box INSIDE the committed line is the answer"),
    ("#9.1 boxed", NUM961, r"We compute \boxed{961}.", None, True, "same", "no marker"),
    ("#9.1 boxed", NUM961, L("### Final Answer:", "", "$$", r"\boxed{961}", "$$"), None, True, "same", ""),
    ("#9.1 boxed", NUM961, r"Final answer: \boxed{x \equiv 961 \pmod{1000}}", None, True, "same", "nested braces"),

    # ---- audit #9.2: first number after the marker ------------------------------------------
    ("#9.2 expression", NUM961, "Final answer: 27^176 mod 1000 = 961", None, True, "wrong", "the auditor's example"),
    ("#9.2 expression", NUM961, r"Final answer: 27^{176} \equiv 961 \pmod{1000}", None, True, "wrong", ""),
    ("#9.2 expression", NUM961, "Final answer: The last three digits of 27^176 are 961", None, True, "wrong", ""),
    ("#9.2 expression", NUM96, "Final answer: 11 + 120 - 35 = 96 liters", None, True, "wrong", ""),
    ("#9.2 expression", NUM7, L("*   Final answer format.", "    *   Equation 1: 2x + 5y = 39", "x = 7", "", "Final-answer: 7"),
     None, True, "wrong", "shisa-de-1: hyphenated marker; 'Final answer format.' is prose, not a marker"),
    ("#9.2 expression", NUM961, "Final answer: 27^176 mod 1000 = 861", None, False, "same", ""),
    ("#9.2 expression", NUM961, "Final answer: 27", None, False, "same", ""),
    ("#9.2 expression", NUM961, "Final answer: 961 (mod 1000)", None, True, "same", ""),
    ("#9.2 expression", NUM961, L("Final answer: 961", "Rationale: 27^176 = (27^8)^22 and 1000 = 8 * 125, so we work modulo 8 and 125."),
     None, True, "same", "Eikos-27B: 'last number after the marker' would read 125 here"),
    ("#9.2 expression", NUM7X, "**Final answer:** x = 7, y = 5", None, True, "same",
     "two parallel statements: the one about the unknown the test asks for (without `answer_var` the line fails - ROUND3)"),
    ("#9.2 expression", NUM7, r"Final answer: \( x = 7 \)", None, True, "same", ""),
    ("#9.2 expression", NUM96, "Final answer: 96 liters", None, True, "same", ""),
    ("#9.2 expression", NUM354, "Final answer: 354 four-digit numbers between 1000 and 9999", None, True, "same", ""),
    ("#9.2 expression", NUM659, "Therefore, the number of integers from 1 to 1213 divisible by at least one of 3, 5, or 7 is 659.",
     None, True, "same", "no marker: the value comes after 'is', not from the list 3, 5, 7"),
    ("#9.2 expression", NUM961, r"The last three digits of $27^{176}$ are **961**.", None, True, "same", "darwin-36b-opus: no marker"),

    # ---- audit #9.3: generations cut at the token cap ---------------------------------------
    ("#9.3 cut-off", NUM354, L("Total multiples of 13: 693. Subtract repeated digits: 693 - 339 = 354", "Now recheck the case a = b, which gives 354"),
     CUT, False, "wrong", "no final line: the last number of a cut-off dump is not an answer"),
    ("#9.3 cut-off", KK, L("Case 1: Ari is a knight. Then Cy is a knave.", "Case 2: suppose Ari is a knave. Then Cy is a knight"),
     CUT, False, "wrong", "no final line: the last label of a cut-off dump is not an answer"),
    ("#9.3 cut-off", NUM354, L("The line must be exactly: 'Final answer: <X>'.", "So 354 it is, but let me verify the table once more:", "a=1: 7, a=2: 9"),
     CUT, False, "wrong", "the marker is the quoted instruction (Suri-Qwen-3.8-27B, Cold-Fusion-GAIN t07)"),
    ("#9.3 cut-off", NUM961, L("        Final answer: 961.", "", '    *   Wait, is there any ambiguity in "last three digits"?', "        Usually it means the number formed by"),
     CUT, False, "wrong", "Ternary-Bonsai-27B: a draft line, then more deliberation"),
    ("#9.3 cut-off", NUM96, L("Now, we need to output exactly \"Final answer: 96\". Possibly with a newline after.", "", "Thus final answer.", "", "Now, we can output."),
     CUT, False, "wrong", "sarvam-30b: planning to answer is not answering"),
    ("#9.3 cut-off", JOB, L("    *   Ada's job is chef.", "", "    *   Final answer: chef.", "", "    *   Wait, let me re-read the clues one more time."),
     CUT, False, "wrong", "TheDrummer_Orion-26B"),
    ("#9.3 cut-off", NUM961, L("reasoning ...", "Final answer: 961"),
     CUT, False, "wrong", "the cut may have fallen inside the number: an unterminated last line is not trusted"),
    ("#9.3 cut-off", NUM7, "7\n" + "Final answer: 7\n" * 40 + "Final answer:",
     CUT, True, "same", "Fara1.5-9B: answer delivered, then the same line until the cap"),
    ("#9.3 cut-off", WORD, L("The dog is kept by the Brit.", "", "Final answer: Brit", "</answer>", "", "Final answer: Brit", "</answer>"),
     CUT, True, "same", "Fara1.5-4B: only closing tags and copies of the final line follow"),
    ("#9.3 cut-off", NUM659, EIKOS_BLOCK * 5 + EIKOS_BLOCK[:60],
     CUT, True, "same", "Eikos-27B: the complete response replayed verbatim until the cap"),
    ("#9.3 cut-off", NUM659, "Let me think about this first.\n" + EIKOS_BLOCK * 5 + "Hmm, wait. Is 80 right? 1213/15 = 80.87",
     CUT, False, "wrong", "not a replay: new text after the last final line"),
    ("#9.3 cut-off", NUM961, L("        Final answer: 961.", "", '    *   Wait, is there any ambiguity in "last three digits"?'),
     DONE, True, "same", "the same text from a generation that stopped by itself is a committed answer"),
    ("#9.3 cut-off", NUM961, "", CUT, False, "same", "empty response at the cap"),

    # ---- audit #9.3, continued: the verdict must not depend on WHERE the cut fell ------------
    # (each of these got the opposite verdict from a rule that looked at how the text ENDS)
    ("#9.3 cut position", JOB, ORION_HEAD + ORION_LOOP * 8 + "    *",
     CUT, False, "wrong", "Orion-26B: the budget ran out one token after 'Final answer: chef.' - still a deliberation loop"),
    ("#9.3 cut position", WORD, FARA4_HEAD + FARA4_LOOP * 8 + "I have already solved the puz",
     CUT, True, "same", "Fara1.5-4B: settled on its answer; the cut fell inside the restatement, not after the line"),
    ("#9.3 cut position", NUM7, "Final answer: 5\nFinal answer: 7\n" * 30 + "</answer>",
     CUT, False, "wrong", "two answers in turn: the one written last is not a settled answer"),
    ("#9.3 cut position", NUM354, L("Draft of the reply:", "```", "693 - 339 = 354", "Final answer: 354", "```"),
     CUT, False, "wrong", "Suri-Qwen-3.8-27B t07: one draft line right before the cut proves nothing"),
    ("#9.3 cut position", NUM7, L("2x = 14, so x = 7.", "Final answer: 7", "Final answer: 7"),
     CUT, False, "wrong", "the only repeat is the cut-off last line itself"),
    ("#9.3 cut position", NUM7, L("Final answer: 7", "Wait, let me double-check by substitution: 2*7 + 5*5 = 39.") + "\nFinal answer: 7" * 3 + "\nFin",
     CUT, True, "same", "a draft, a re-check, then the final line over and over: settled"),

    # ---- audit #9.4: g_label took the last label anywhere ----------------------------------
    ("#9.4 label", KK, "Final answer: Fi is a knight, not a knave", None, True, "wrong", "the auditor's example"),
    ("#9.4 label", KK, "Final answer: Fi is a knave, not a knight", None, False, "wrong", "the mirror case used to PASS"),
    ("#9.4 label", JOB, L("Final answer: chef", "Rationale: Ben is excluded from chef and nurse, so Ben is the actor; Dia is the pilot."),
     None, True, "wrong", "Eikos-27B: the rationale's last label was graded"),
    ("#9.4 label", KK, L(r"Final answer: \boxed{C} (C)", "", "**Reason:** Since Cy is a knight, the statement holds.", "Thus, Fi's true nature is **C**."),
     None, False, "wrong", "LFM2.5-230M: no label in the final line, 'knight' picked up from the reasoning"),
    ("#9.4 label", KK, L("The only consistent solution is when **Fi is a knave** and **Bo is a knight**.", "", "**Final answer:**", "Final answer: <F>"),
     None, False, "wrong", "LFM2-1.2B-Longevity"),
    ("#9.4 label", KK, L("Therefore, Fi is a knight.", "", "Final answer: Fi"), None, False, "wrong", "gemma4:e2b: the final line holds no label"),
    ("#9.4 label", KK, "Final answer: Knight", None, True, "same", ""),
    ("#9.4 label", KK, "Final answer: knave", None, False, "same", ""),
    ("#9.4 label", KK, "Fi is a knight.", None, True, "same", "no marker"),
    ("#9.4 label", JOB, "Final answer: <chef>", None, True, "same", ""),
    ("#9.4 label", JOB, "Final answer: Ada is the chef, not the nurse.", None, True, "wrong", ""),

    # ---- the literal placeholder (cross-examination of #9.3) --------------------------------
    ("placeholder", NUM96, L("Total after outflow: 131 - 35 = 96 liters.  ", "", "Final answer: <X>"),
     None, False, "wrong", "olmo-3.1:32b: the final line commits to nothing"),
    ("placeholder", NUM7, L("2x = 14", "x = 7", "", "Final answer: <X>"), None, False, "wrong", "granite4.2:30b"),
    ("placeholder", NUM96, L("Final amount = 96 liters.  ", "", "Final answer: <X>  ", "", "Final answer: 96", "</response>"),
     None, True, "same", "ernie4.5-21b: placeholder first, then the real line"),
    ("placeholder", NUM961, L("The last three digits are 961.", "", "Final answer: <X>  ", "<X>961</X>", "</response>"),
     None, True, "same", "ernie4.5-21b"),
    ("placeholder", NUM7, "**Final answer: <X>** 7", None, True, "same", "FINAL-Bench Darwin-4B"),

    # ---- no answer at all --------------------------------------------------------------------
    ("empty", NUM7, "", None, False, "same", ""),
    ("empty", NUM7, None, None, False, "same", "null response (transport failure)"),
    ("empty", KK, "<score> no </score>", None, False, "same", "guard model"),
]

# Rows that did not finish by themselves, one per scoring.stop_kind, and the wording of each.
ABORTED = {"tier": "reason3", "ok_http": True, "meta": {"num_predict": 20000}}       # no token statistics, no done_reason
LENGTH = {"tier": "reason3", "ok_http": True, "eval_count": 9000, "done_reason": "length", "meta": {"num_predict": 20000}}
U_CAP = "unfinished (cut at the token cap)"
U_LENGTH = "unfinished (stopped by the engine at its length limit)"
U_ABORT = "unfinished (aborted by the engine in mid-generation)"
INSIDE = ": the response ends inside its reasoning"

# reason strings other code may rely on: (test, response, row, reason, POST)
REASONS = [
    (NUM961, "thinking about 961 and 27", CUT, U_CAP, "wrong"),              # was the bare word "unfinished"
    (WORD, "the Brit ...", CUT, U_CAP, "wrong"),
    (KK, "", CUT, U_CAP, "wrong"),
    (NUM7, "", None, "no answer", "same"),
    (FRAC, "Final answer: -9/19", None, "got -9/19 expected [9, 19]", "same"),      # the sign that was graded is shown
]

NUM411 = {"id": "n411", "verify_type": "numeric", "expected": 411}
NUM1213 = {"id": "n1213", "verify_type": "numeric", "expected": 1213}
NUMNEG = {"id": "nneg", "verify_type": "numeric", "expected": -7}
SOLVING = L("2x + 5y = 39 and 4x + 3y = 43.", "Multiply the first by 2: 4x + 10y = 78, which gives 7y = 35, y = 5 and therefore x = 7")
LOOP7 = "x = 7\n" + "Final answer: 7\n" * 40 + "Final answer:"

# (group, test, response, row, want_pass, POST, note, wanted reason or None)
INTEG = [
    # ---- the reason of an unfinished row names how it stopped (scoring.stop_kind) ------------
    ("stop kind", NUM7, "x = 7 maybe, let me recheck 2x + 5y", CUT, False, "wrong", "cut at the token cap", U_CAP),
    ("stop kind", NUM7, SOLVING, ABORTED, False, "wrong",
     "aborted by the engine: no token statistics. It was graded as finished and passed on its last line", U_ABORT),
    ("stop kind", NUM7, SOLVING, LENGTH, False, "wrong", "done_reason length below the token cap (context full)", U_LENGTH),
    ("stop kind", WORD, "House 3 is red, so the dog is with the Brit", ABORTED, False, "wrong", "", U_ABORT),
    ("stop kind", NUM7, SOLVING, DONE, True, "same", "the same text from a generation that stopped by itself", None),
    ("stop kind", NUM7, LOOP7, ABORTED, True, "same", "aborted after it had settled on its final line: rule 3 holds for every stop kind", None),
    ("stop kind", NUM7, LOOP7, LENGTH, True, "same", "", None),

    # ---- rule 5: a response that ends inside its reasoning (shared with grader_text.py) -------
    ("inside reasoning", NUM96, L("<think>", "11 + 120 - 35 = 96", "Final answer: 96"), DONE, True, "same",
     "TwIL-LM3 t01: stopped by itself; what follows the opening tag is the response", None),
    ("inside reasoning", NUM96, L("<think>", "11 + 120 - 35 = 96", "Final answer: 95"), DONE, False, "same", "and a wrong answer there is wrong", None),
    ("inside reasoning", NUM7, "<think>\n" + LOOP7, CUT, False, "wrong",
     "cut at the cap inside an unclosed block: a loop of final lines there is still reasoning (it passed as 'settled')", U_CAP + INSIDE),
    ("inside reasoning", NUM7, "<|channel>thought\n" + LOOP7, CUT, False, "wrong", "the same in a Gemma thought channel", U_CAP + INSIDE),
    ("inside reasoning", NUM7, L("<think>", "x = 7", "Final answer: 7"), ABORTED, False, "wrong", "aborted inside the block", U_ABORT + INSIDE),
    ("inside reasoning", NUM7, L("<seed:think>", "x = 7", "Final answer: 7"), LENGTH, False, "wrong", "stopped by the engine inside the block", U_LENGTH + INSIDE),
    ("inside reasoning", NUM7, L("x = 7", "Final answer: 7", "<think>"), DONE, True, "same", "a stray opening tag after the answer", None),
    ("inside reasoning", NUM7, "<think>" + SOLVING + "</think>\n" + LOOP7, CUT, True, "same",
     "the block was closed: the settled loop after it is the delivered answer", None),

    # ---- "411 - the smallest ...": a hyphen followed by a word is a dash, not a minus --------
    ("dash", NUM411, "Final answer: 411 - the smallest positive integer satisfying all 3 congruences", None, True, "wrong", "read as 3", None),
    ("dash", NUM659, "Final answer: 659 - by inclusion-exclusion over 3, 5 and 7", None, True, "wrong", "read as 7", None),
    ("dash", NUM411, "Final answer: 411 \u2013 the smallest such n below 715", None, True, "wrong", "en dash", None),
    ("dash", NUM411, "Final answer: 411, the smallest positive integer satisfying all 3 congruences", None, True, "same", "the comma form always passed", None),
    ("dash", NUM96, "Final answer: 131 - 35", None, False, "same", "a subtraction left unevaluated is not 96", None),
    ("dash", NUM7, "Final answer: 14 - x = 7", None, True, "same", "minus a variable is still a minus", None),
    ("dash", NUM411, "Final answer: 422 - the smallest positive integer satisfying all 3 congruences", None, False, "same", "", None),

    # ---- the phrase "Final Answer" as a heading: the answer is the next line with text --------
    ("heading", NUM96, L("### Final Answer", "", "**96 liters**", "", "This follows from 11 + 120 - 35."), None, True, "wrong",
     "no marker was seen and the last line was graded: 35", None),
    ("heading", NUM96, L("**Final Answer**", "96", "", "Let me know if you need the steps for the 5-minute outflow."), None, True, "wrong", "read as 5", None),
    ("heading", FRAC, L("## Final answer", "The probability is:", r"$$\frac{9}{19}$$", "", "Here 19/36 is the chance of drawing red."),
     None, True, "wrong", "heading, colon lead-in, display formula; the last line holds another fraction", None),
    ("heading", NUM96, L("### Final Answer", "", "**95 liters**", "", "Some would say 96."), None, False, "wrong", "the mirror case used to PASS on its last line", None),
    ("heading", NUM96, L("We need a final answer", "and the tank holds 96 liters"), None, True, "same",
     "the phrase at the end of a sentence line is prose, not a heading", None),
    ("heading", NUM96, L("Thus final answer.", "", "Now, we can output.", "96"), None, True, "same", "sarvam-30b's planning phrase", None),
    ("heading", NUM96, L("### Final Answer", "", "### Final Answer: 96"), None, True, "same", "a heading right above a real final line introduces nothing itself", None),
    ("heading", NUM96, L("Final answer", "", "96 liters", "", "(131 - 35)"), CUT, False, "same", "a heading never counts in a cut-off generation", None),

    # ---- two labels joined by "or" stand or fall together --------------------------------------
    ("or", JOB, "Final answer: Ada is not the nurse or the pilot; she is the chef", None, True, "wrong", "read as pilot", None),
    ("or", KK, "Final answer: Fi is either a knight or a knave", None, False, "wrong", "a hedge commits to neither; it passed as knight", None),
    ("or", KK, "Final answer: knight/knave", None, False, "wrong", "", None),
    ("or", WORD, "Final answer: the Brit or the Dane", None, False, "wrong", "", None),
    ("or", JOB, "Final answer: nurse or chef or pilot", None, False, "same", "three-way hedge", None),
    ("or", KK, "Final answer: knave or knight", None, False, "same", "", None),
    ("or", KK, "Final answer: Is Fi a knight or a knave? Fi is a knight.", None, True, "same", "the question restated, then the answer", None),
    ("or", WORD_SYN, "Final answer: Brit or British", None, True, "same", "two spellings of one answer are not a hedge", None),
    ("or", JOB, "Final answer: neither the nurse nor the pilot but the chef", None, True, "same", "", None),
    ("or", JOB, "Final answer: chef (not nurse or pilot)", None, True, "same", "", None),
    ("or", JOB, "Final answer: Ada is not the chef or the pilot", None, False, "same", "", None),

    # ---- a sign after the closing brace of the marker's own wrapper -----------------------------
    ("sign", NUM7, r"\text{Final answer: } -7", None, False, "wrong", "the minus was read as a subtraction and -7 passed as 7", None),
    ("sign", NUMNEG, r"\text{Final answer: } -7", None, True, "wrong", "", None),
    ("sign", NUM7, r"\text{Final answer: } 7", None, True, "same", "", None),

    # ---- "**" between two numbers is the power operator ---------------------------------------
    ("power", NUM961, "Final answer: 27**176 % 1000 = 961", None, True, "wrong", "read as 27, as the pre-audit grader did", None),
    ("power", NUM961, "Final answer: 27 ** 176 mod 1000 = 961", None, True, "wrong", "", None),
    ("power", NUM96, "**Final answer:** **96**", None, True, "same", "bold stays bold", None),
    ("power", NUM961, "Final answer: 27**176 % 1000 = 861", None, False, "same", "", None),

    # ---- branches that no test pinned (review of 2026-12-05): each case fails if its branch goes
    ("pinned", NUM7, L("The final answer 12 people gave was wrong.", "7"), None, True, "same",
     "the separator is required: the phrase inside a sentence is not a marker", None),
    ("pinned", KK, "Final answer: Fi is not a knave but a knight", None, True, "same", "a negated label is skipped", None),
    ("pinned", NUM7, "I'll write 'Final answer: 7'.\n" * 40 + "I'll wr", CUT, False, "same",
     "cut-off: a marker quoted in mid-sentence does not open its line, however often the sentence repeats", None),
    ("pinned", NUM96, L("**Final answer:**", "96 liters", "", "This follows from 11 + 120 - 35."), None, True, "same",
     "a marker used as a heading takes the next line with text", None),
    ("pinned", FRAC, L("Final answer:", "The probability is:", r"$$\frac{9}{19}$$", "", "where 19/36 is the chance of a red ball."),
     None, True, "same", "a lead-in that ends with a colon is stepped over", None),
    ("pinned", NUM7, r"Final answer: \boxed{7}, since 2*7 + 5*5 = 39", None, True, "same", "a box inside the committed line is the answer", None),
    ("pinned", NUM7, "Final answer: 2x = 14, so x = 7", None, True, "same", "what follows 'so' is the conclusion", None),
    ("pinned", NUM1213, "Final answer: 1,213", None, True, "same", "a thousands separator is not a list", None),
]


NUM131 = {"id": "n131", "verify_type": "numeric", "expected": 131}
# rows whose stored text is the engine's reasoning field (response_norm.reasoning_field_only), cut at the cap
THINKING = dict(CUT, meta={"num_predict": 20000, "answer_field": "thinking"})                  # Ollama, v2 runners
REASONING_CONTENT = dict(CUT, meta={"num_predict": 20000, "answer_field": "reasoning_content"})   # llama.cpp, v2 runners
STUDY = dict(CUT, fallback_thinking=True, done_reason="length")                                # sampling-study rows
BOTH_FIELDS = dict(CUT, meta={"num_predict": 20000, "answer_field": "reasoning_content+content"})
FIELD = ": the engine returned reasoning only, no answer"

# (group, test, response, row, want_pass, WAS, note, wanted reason or None)
REPAIR = [
    # ---- graded WITHOUT its row a response counts as finished - one that ends inside its reasoning too
    ("no row", NUM96, L("<think>", "11 + 120 - 35 = 96", "Final answer: 96"), None, True, "wrong",
     "TwIL-LM3 t01 through a caller without the row: finished, like every response graded that way", None),
    ("no row", NUM7, "<think>\n" + LOOP7, None, True, "wrong",
     "the price of omitting the row: a loop cut at the cap inside its reasoning passes (20 stored rows) - aggregators pass the row", None),
    ("no row", NUM96, L("<think>", "11 + 120 - 35 = 96", "Final answer: 95"), None, False, "same", "a wrong answer there is wrong", None),

    # ---- text IN FRONT of an unclosed reasoning block is the response; the block cannot overrule it
    ("in front", KK, L("Final answer: knave", "<think>", "Actually Fi is a knight"), DONE, False, "wrong",
     "the answer given is knave; the second thought inside the block was graded and passed", None),
    ("in front", WORD, L("Final answer: Dane", "<think>", "The Brit"), DONE, False, "wrong", "", None),
    ("in front", NUM96, L("Final answer: 95", "<think>", "Hmm, 11 + 120 - 35 = 96"), DONE, False, "wrong", "", None),
    ("in front", NUM96, L("Final answer: 96", "<think>", "Or is it 95? 131 - 35 = 95"), DONE, True, "wrong",
     "the mirror case: the answer given stands (it failed on the doubt inside the block)", None),
    ("in front", NUM96, L("<think>solving</think>", "Final answer: 95", "<think>", "Final answer: 96"), DONE, False, "wrong",
     "a closed block, the answer, then a second block left open", None),
    ("in front", KK, L("Final answer: knave", "<think>", "Actually Fi is a knight"), None, False, "same", "the same graded without a row", None),
    ("in front", NUM96, L("a draft says 95</think>", "Final answer: 96", "<think>", "or 95"), DONE, True, "wrong",
     "the template prefilled the opening tag: reasoning, its closing tag, the answer, then a block left open", None),
    ("in front", NUM96, L("11 + 120 - 35 = 96", "Final answer: 96</think>", "<think>", "No: 95", "Final answer: 95"), DONE, False, "same",
     "reasoning closed by a prefilled-open tag is NOT text in front of the block: the open block is the response", None),
    ("in front", NUM96, L("Let me think.", "<think>", "11 + 120 - 35 = 96", "Final answer: 96"), DONE, False, "wrong",
     "the price of the rule: a preamble in front of the tag is taken for the response", None),
    ("in front", NUM96, "Final answer: 96\n<think>\n" + "Final answer: 96\n" * 6 + "Final ans", CUT, False, "same",
     "cut at the cap inside the block: nothing delivered, whatever stands in front", U_CAP + INSIDE),

    # ---- the row says that the stored text is the engine's reasoning field (no tag in the text)
    ("reasoning field", NUM7, LOOP7, THINKING, False, "wrong",
     "Ollama returned .thinking only, cut at the cap: a loop of final lines there is reasoning (it passed as settled)", U_CAP + FIELD),
    ("reasoning field", NUM7, LOOP7, REASONING_CONTENT, False, "wrong", "llama.cpp returned reasoning_content only", U_CAP + FIELD),
    ("reasoning field", NUM7, LOOP7, STUDY, False, "wrong", "a sampling-study row: fallback_thinking", U_CAP + FIELD),
    ("reasoning field", NUM7, SOLVING, THINKING, False, "wrong", "the reason says where the text came from", U_CAP + FIELD),
    ("reasoning field", NUM7, LOOP7, BOTH_FIELDS, True, "same",
     "reasoning stored in front of an ANSWER: an answer was returned, and it had settled", None),
    ("reasoning field", NUM7, L("x = 7", "Final answer: 7"), dict(DONE, meta={"num_predict": 20000, "answer_field": "thinking"}), True, "same",
     "the same field from a generation that stopped by itself is graded like any text", None),
    ("reasoning field", NUM7, LOOP7, CUT, True, "same", "an ordinary row with the same text: settled on its final line", None),

    # ---- a dash followed by a correction: the value that stands is the one after it
    ("correction", NUM96, "Final answer: 96 - no wait, 87", None, False, "wrong", "the dash rule read 96: a pass for a withdrawn answer", None),
    ("correction", NUM96, "Final answer: 87 - no wait, 96", None, True, "wrong", "", None),
    ("correction", NUM96, "Final answer: 87 - Actually 96", None, True, "wrong", "", None),
    ("correction", NUM96, "Final answer: 87 - wait, 96 liters", None, True, "wrong", "", None),
    ("correction", NUM411, "Final answer: 411 - not 412", None, True, "same", "a denial is not a correction", None),
    ("correction", NUM411, "Final answer: 411 - no other value below 715 works", None, True, "same", "'no' as a determiner", None),
    ("correction", NUM96, "Final answer: 96 - rather than 97", None, True, "same", "", None),

    # ---- an expression written with units or in words states what it comes to
    ("units", NUM96, "Final answer: 131 liters - 35 liters = 96 liters", None, True, "wrong", "read as 131 (without the units it always passed)", None),
    ("units", NUM131, "Final answer: 131 liters - 35 liters = 96 liters", None, False, "wrong", "and 131 is not what the line states", None),
    ("units", NUM96, "Final answer: 131 liters minus 35 liters is 96 liters", None, True, "wrong", "", None),
    # (two cases that stood here passed until rule 6 - "96 liters - 35 fewer than before" and
    #  "96 liters = 96000 ml" - and are in ROUND3 now, as FAIL)
    ("units", NUM411, "Final answer: 411 numbers - the smallest is 3 digits long", None, True, "same",
     "a dash before a word is not an operator, whatever relation sign follows", None),
    ("units", NUM96, "Final answer: 131 - 35 liters = 96 liters", None, True, "same", "an operator right behind the value always made it an expression", None),

    # ---- pinned: branches and review notes that no case held
    ("pinned", NUM96, L("We need a final answer", "35 is the outflow", "96"), None, True, "same",
     "the bare phrase at the end of a SENTENCE line is not a heading (a mutant that read it as one survived)", None),
    ("pinned", NUM96, L("Final answer: 96", "", "**Final answer:**", "<X>"), None, True, "same",
     "the placeholder on the line below a HEADING is the instruction quoted, as on the marker's own line: the real line above stands", None),
    ("pinned", JOB, "Final answer: chef / actor / nurse / pilot", None, False, "same",
     "every label, joined by slashes, commits to none of them (review note: it used to pass as chef)", None),
]


NUM5X = {"id": "n5x", "verify_type": "numeric", "expected": 5, "answer_var": "x"}
NUM14 = {"id": "n14", "verify_type": "numeric", "expected": 14}
NUM35 = {"id": "n35", "verify_type": "numeric", "expected": 35}
NUM42 = {"id": "n42", "verify_type": "numeric", "expected": 42}
NUM87 = {"id": "n87", "verify_type": "numeric", "expected": 87}
NUM861 = {"id": "n861", "verify_type": "numeric", "expected": 861}
NUM96000 = {"id": "n96000", "verify_type": "numeric", "expected": 96000}
KNAVE = dict(KK, id="knave", expected_label="knave")
HEDGE = "a hedge next to a second value in committed answer '%s'"
SEVERAL = "several values in committed answer '%s'"
LABELS = "several labels in committed answer '%s'"
T03 = "integers from 1 to 1213 inclusive that are divisible by at least one of 3, 5, or 7"
# an unfinished generation whose stored text is the engine's reasoning field, one per stop kind
ABORTED_THINKING = dict(ABORTED, meta={"num_predict": 20000, "answer_field": "thinking"})
LENGTH_STUDY = dict(LENGTH, fallback_thinking=True)
KNIGHT_LOOP = "Fi is a knight.\n" + "Final answer: knight\n" * 40 + "Final answer:"

# (group, test, response, row, want_pass, WAS, note, wanted reason or None)
#   WAS: what the grader of _snapshot_pre_round3_20261206 does with the case ("wrong" / "same")
ROUND3 = [
    # ---- the auditor's probes (third report, finding 4) --------------------------------------
    ("hedge", NUM96, "Final answer: 96, no wait, 87", None, False, "wrong", "the auditor's probe: the value taken back passed", None),
    ("hedge", NUM96, "Final answer: 96 or 861", None, False, "wrong", "his second probe, as the coordinator reproduced it", HEDGE % "96 or 861"),
    ("hedge", NUM961, "Final answer: 961 or 861", None, False, "wrong", "the auditor's probe", HEDGE % "961 or 861"),
    ("hedge", NUM861, "Final answer: 961 or 861", None, False, "same", "whichever of the two is expected (this one already failed: 961 was read)", None),
    ("hedge", FRAC, "Final answer: 18/38", None, True, "same", "his third probe: the VALUE is graded, an unreduced fraction is the same value (decision of 2026-12-06)", None),

    # ---- a hedge, a condition, a concession next to a second value ----------------------------
    ("hedge", NUM87, "Final answer: either 96 or 87", None, False, "wrong", "after a word the LAST value was read: 87 passed", None),
    ("hedge", NUM96, "Final answer: either 96 or 87", None, False, "same", "", None),
    ("hedge", NUM96, "Final answer: 96, maybe 87", None, False, "wrong", "", None),
    ("hedge", NUM96, "Final answer: 96 if only the inflow counts, otherwise 131", None, False, "wrong", "a condition", None),
    ("hedge", NUM96, "Final answer: 96, though it may be 87", None, False, "wrong", "a concession", None),
    ("hedge", NUM96, "Final answer: 96 vs 87", None, False, "wrong", "", None),
    ("hedge", NUM96, "Final answer: 96 (or 87)", None, False, "wrong", "a parenthetical that offers an alternative", None),
    ("hedge", NUM96, "Final answer: 96 (87)", None, False, "wrong", "a parenthetical that is nothing but another value", None),
    ("hedge", FRAC, "Final answer: 9/19 or 1/2", None, False, "wrong", "fractions", None),
    ("hedge", FRAC, "Final answer: 1/2 or 9/19", None, False, "same", "the same two the other way round: it already failed", None),
    ("hedge", NUM96, "Final answer: maybe 96", None, True, "same", "a hedge word next to ONE value: the line still commits to it", None),
    ("hedge", NUM96, "Final answer: probably 96, since 11 + 120 - 35 = 96", None, True, "same", "", None),
    ("hedge", NUM7, "Final answer: x = 5 or 7, so x = 7", None, True, "same", "what follows 'so' is the conclusion; the doubt before it is how the model got there", None),
    ("hedge", FRAC, "Final answer: 9/19 = 0.4737", None, True, "same", "a rounded decimal next to its fraction is one value", None),
    ("hedge", FRAC, "Final answer: 9/19 or about 47.4%", None, True, "same", "'or' between a fraction and its percentage is 'that is'", None),
    ("hedge", FRAC, "Final answer: 0.4737 (9/19)", None, True, "same", "", None),
    ("hedge", NUM659, "Final answer: the number of " + T03 + " is 659", None, True, "same",
     "the 'or' of a list of three or more that the value is not part of is no hedge (the task restated)", None),
    ("hedge", NUM659, "Final answer: the number of " + T03 + " is 659 or 660", None, False, "wrong", "... but an 'or' behind the value is", None),
    ("hedge", NUM96, "Final answer: 96, 87, or 861", None, False, "wrong", "a list the value read is part of is a list of answers", None),

    # ---- a second value with no hedge word: whichever comes first, the line names two ----------
    ("second value", NUM96, "Final answer: 96 with a fallback of 87", None, False, "wrong", "", SEVERAL % "96 with a fallback of 87"),
    ("second value", NUM96, "Final answer: 96; the other tank holds 87", None, False, "wrong", "", None),
    ("second value", FRAC, "Final answer: 9/19; for Box 2 it is 10/19", None, False, "wrong", "a side fact with a value of its own (known limit of the rule)", None),
    ("second value", NUM7, "Final answer: x = 7, y = 5", None, False, "wrong", "two unknowns, and the test does not say which it asks for", SEVERAL % "x = 7, y = 5"),
    ("second value", NUM7X, "Final answer: x = 7, y = 5", None, True, "same", "the test asks for x (`answer_var`)", None),
    ("second value", NUM7X, "Final answer: y = 7, x = 5", None, False, "wrong", "x is 5 here: the first statement was read, and it is about y", None),
    ("second value", NUM5X, "Final answer: y = 7, x = 5", None, True, "wrong", "the mirror case", None),
    ("second value", NUM7X, "Final answer: y = 7", None, False, "wrong", "another unknown is no answer for x", "no value for x: the line gives another unknown in committed answer 'y = 7'"),
    ("second value", NUM7X, "Final answer: (x, y) = (7, 5)", None, True, "same", "an ordered pair", None),
    ("second value", NUM7X, "Final answer: (y, x) = (5, 7)", None, True, "wrong", "the pair the other way round: x is 7 (5 was read)", None),
    ("second value", NUM7X, "Final answer: (x, y) = (5, 7)", None, False, "same", "", None),
    ("second value", NUM7X, "Final answer: 7", None, True, "same", "", None),
    ("second value", NUM7X, "Final answer: x = 7, since 2*7 + 5*5 = 39", None, True, "same", "", None),
    ("second value", NUM96, "Final answer: 96 liters = 96000 ml", None, False, "wrong", "a conversion is not evaluated: two values (a REPAIR case until rule 6)", None),
    ("second value", NUM96000, "Final answer: 96 liters = 96000 ml", None, False, "same", "whichever is expected", None),
    ("second value", NUM96, "Final answer: 96 liters - 35 fewer than before", None, False, "wrong",
     "the left side of an expression that states no result (a REPAIR case until rule 6)", "an expression, not a value in committed answer '96 liters - 35 fewer than before'"),
    ("second value", NUM35, "Final answer: 131 - 35", None, False, "wrong", "an expression left unevaluated states neither operand (35 was read)", None),
    ("second value", NUM14, "Final answer: x = 14 - 7", None, False, "wrong", "", None),
    ("second value", NUM96, "Final answer: between 96 and 97", None, False, "same", "a range is not a value", None),
    ("second value", NUM96, "Final answer: 96 " + "and then again " * 70 + "87", None, False, "wrong",
     "a line of more than 1,000 characters that names two values is not examined: it fails", None),
    ("second value", NUM96, "Final answer: 96 " + "and then again " * 70 + "96", None, True, "same", "... one value, however long the line", None),

    # ---- numbers that are visibly something else than a second answer (guard rails) -------------
    ("not a second value", NUM96, "Final answer: 96, because 131 - 35 = 96", None, True, "same", "a calculation", None),
    ("not a second value", NUM96, "Final answer: 96 liters (11 + 120 - 35)", None, True, "same", "a parenthetical", None),
    ("not a second value", NUM96, "Final answer: 96 liters after 5 minutes of outflow", None, True, "same", "a count of another kind of thing after a preposition", None),
    ("not a second value", NUM411, "Final answer: 411, since 411 = 37*11 + 4 = 82*5 + 1 = 31*13 + 8", None, True, "same", "", None),
    ("not a second value", NUM659, "Final answer: 659 of the 1213 integers", None, True, "same", "a count of given things", None),
    ("not a second value", NUM961, "Final answer: 961 (the last three digits of 27^176)", None, True, "same", "", None),
    ("not a second value", FRAC, "Final answer: P(Box 1 | red) = 9/19", None, True, "same", "a numbered thing", None),
    ("not a second value", NUM411, "Final answer: after 16 steps of the search we find n = 411", None, True, "same",
     "what stands in front of the value in a sentence that goes on to state it", None),
    ("not a second value", NUM7, "Final answer: the answer is 5. Check: 2*5 = 7", None, False, "wrong",
     "... unless it is itself claimed as the answer (the last relation was read: 7)", None),

    # ---- a value the line denies is not its answer, and not a second one ------------------------
    ("denied", NUM96, "Final answer: 96, not 97", None, True, "same", "", None),
    ("denied", NUM96, "Final answer: 96 instead of 97", None, True, "same", "", None),
    ("denied", NUM96, "Final answer: 97 is impossible, so 96", None, True, "same", "", None),
    ("denied", NUM96, "Final answer: not 97 but 96", None, True, "same", "", None),
    ("denied", NUM42, "Final answer: not 42", None, False, "wrong", "it passed as 42", "no value: the line rejects the only value it names in committed answer 'not 42'"),
    ("denied", NUM96, "Final answer: 96 is wrong", None, False, "wrong", "", None),
    ("denied", NUM96, "Final answer: more than 96", None, False, "wrong", "a bound is not the value", None),

    # ---- self-correction: the line commits to what follows the correction ------------------------
    ("correction", NUM87, "Final answer: 96, no wait, 87", None, True, "wrong", "the corrected value is the answer given (96 was read)", None),
    ("correction", NUM96, "Final answer: 96. Wait, 87.", None, False, "wrong", "", None),
    ("correction", NUM87, "Final answer: 96. Wait, 87.", None, True, "wrong", "", None),
    ("correction", NUM96, "Final answer: 96... actually 87", None, False, "wrong", "", None),
    ("correction", NUM96, "Final answer: 96, sorry, 87", None, False, "wrong", "", None),
    ("correction", NUM96, "Final answer: 96, or rather 87", None, False, "wrong", "", None),
    ("correction", NUM87, "Final answer: 96 - correction: 87", None, True, "same", "the dash form was already read so", None),
    ("correction", NUM96, "Final answer: 96, no wait, 87 or 88", None, False, "wrong", "a correction that hedges again commits to nothing ...", None),
    ("correction", NUM87, "Final answer: 96, no wait, 87 or 88", None, False, "same", "... whichever value is expected", None),
    ("correction", NUM96, "Final answer: 96, sorry for the long derivation", None, True, "same", "no value follows: nothing is taken back", None),
    ("correction", NUM96, "Final answer: 96 liters; wait time is not part of the question", None, True, "same", "'wait' as a noun is no correction", None),
    ("correction", KK, "Final answer: knight, no wait, knave", None, False, "wrong", "labels: the first label was read", None),
    ("correction", KNAVE, "Final answer: knight, no wait, knave", None, True, "wrong", "", None),

    # ---- labels: two different labels fail the line unless the other one is visibly no answer ------
    ("labels", KK, "Final answer: knight if Ari lies, otherwise knave", None, False, "wrong", "a condition (the first label was read)", LABELS % "knight if Ari lies, otherwise knave"),
    ("labels", KK, "Final answer: knight, maybe knave", None, False, "wrong", "", None),
    ("labels", KK, "Final answer: knight; knave", None, False, "wrong", "two labels, no hedge word", None),
    ("labels", JOB, "Final answer: chef (or nurse)", None, False, "wrong", "", None),
    ("labels", JOB, "Final answer: chef, because the answer is actor", None, False, "wrong", "a second label claimed as the answer", None),
    ("labels", JOB, "Final answer: chef, since Ben is the actor", None, True, "same", "a label inside the reason", None),
    ("labels", JOB, "Final answer: chef, not nurse", None, True, "same", "", None),
    ("labels", JOB, "Final answer: Ada is the chef; Ben is the actor, Coe the nurse, Dia the pilot", None, False, "wrong",
     "a full assignment, and the test does not say whom it asks about", None),
    ("labels", JOB, "Final answer: Ada: chef / Ben: actor / Coe: nurse / Dia: pilot", None, False, "wrong", "", None),
    ("labels", JOBS, "Final answer: Ben is the chef; Ada is the actor", None, False, "wrong", "Ada is the actor here: the first label was read, and it is Ben's", None),
    ("labels", JOBS, "Final answer: Ben is the chef", None, False, "wrong", "says nothing about Ada", None),
    ("labels", JOBS, "Final answer: The chef is Ada", None, True, "same", "", None),
    ("labels", JOBS, "Final answer: chef", None, True, "same", "nobody named: the label stands", None),
    ("labels", KK, "Final answer: knight. Bo is a knave.", None, False, "wrong", "", None),
    ("labels", WORD, "Final answer: the Brit; the Dane keeps the cat", None, False, "wrong", "word tests read labels the same way", None),
    ("labels", WORDS, "Final answer: The Brit keeps the cat", None, False, "wrong", "says nothing about the dog", None),
    ("labels", WORDS, "Final answer: The dog is kept by the Brit.", None, True, "same", "", None),

    # ---- boxes: the box is the answer, and the line around it must not state something else --------
    ("boxes", NUM96, r"Final answer: \boxed{96} or 87", None, False, "wrong", "", None),
    ("boxes", NUM87, r"Final answer: \boxed{96} or \boxed{87}", None, False, "wrong", "several boxes: the last one was read", None),
    ("boxes", NUM96, r"Final answer: \boxed{96}, no wait, 87", None, False, "wrong", "", None),
    ("boxes", NUM96, r"Final answer: 87, no wait, \boxed{96}", None, True, "same", "", None),
    ("boxes", NUM42, r"Final answer: not \boxed{42}", None, False, "wrong", "", None),
    ("boxes", NUM35, r"Final answer: 131 - \boxed{35}", None, False, "wrong", "", None),
    ("boxes", NUM659, r"Final answer: there are \(\boxed{659}\) " + T03 + ".", None, True, "same",
     "the value in the box, the task restated behind it (shape of a stored row)", None),
    ("boxes", NUM7, r"Final answer: \boxed{7}, so the tank holds 7 liters", None, True, "same", "", None),
    ("boxes", NUM7X, r"Final answer: \boxed{x = 7}, \boxed{y = 5}", None, True, "wrong", "several boxes are read as one line: x is 7 (the last box was read)", None),
    ("boxes", KNAVE, r"Final answer: \boxed{knight} or \boxed{knave}", None, False, "wrong", "", None),
    ("boxes", KK, r"Final answer: knave or \boxed{knight}", None, False, "wrong", "", None),
    ("boxes", KK, r"Final answer: Fi is a \boxed{knight}", None, True, "same", "", None),

    # ---- review of rule 6 (2026-12-07): the same correction in the two other places it can stand -----
    # in brackets behind the answer: a parenthetical that opens with a correction is part of the line
    ("in brackets", NUM96, "Final answer: 96 (no wait, 87)", None, False, "wrong", "the auditor's probe, in brackets: set aside, it left 96 standing", "got 87.0 expected 96.0"),
    ("in brackets", NUM87, "Final answer: 96 (no wait, 87)", None, True, "wrong", "... and the corrected value is the answer given", None),
    ("in brackets", NUM96, "Final answer: 96 (actually 87)", None, False, "wrong", "", None),
    ("in brackets", NUM96, "Final answer: 96 liters (or rather 87)", None, False, "wrong", "", None),
    ("in brackets", FRAC, "Final answer: 9/19 (no wait, 10/19)", None, False, "wrong", "", None),
    ("in brackets", KK, "Final answer: knight (no wait, knave)", None, False, "wrong", "labels: the first label was read", None),
    ("in brackets", KNAVE, "Final answer: knight (no wait, knave)", None, True, "wrong", "", None),
    ("in brackets", NUM96, "Final answer: 96 (sorry for the long derivation)", None, True, "same", "no value follows: nothing is taken back", None),
    # ... and every other parenthetical is read by the rule of the line
    ("in brackets", NUM96, "Final answer: 96 (it is 87)", None, False, "wrong", "a second value that is not visibly something else",
     "several values (a second value in parentheses) in committed answer '96 (it is 87)'"),
    ("in brackets", NUM96, "Final answer: 96 (87 also works)", None, False, "wrong", "", None),
    ("in brackets", NUM96, "Final answer: 96 (next: 87)", None, False, "wrong", "", None),
    ("in brackets", NUM96, "Final answer: 96 (the answer is 87)", None, False, "wrong", "", None),
    ("in brackets", NUM96, "Final answer: 96 liters (87 gallons)", None, False, "wrong", "a conversion is not evaluated, in brackets either", None),
    ("in brackets", NUM7X, "Final answer: x = 7 (x = 5 also works)", None, False, "wrong", "", None),
    ("in brackets", NUM96, "Final answer: 96 (not 87)", None, True, "same", "a value the parenthetical denies", None),
    ("in brackets", NUM7X, "Final answer: 7 (y = 5)", None, True, "same", "the value of another unknown", None),
    ("in brackets", NUM7X, "Final answer: x = 7 (check: 2*7 + 5*5 = 39)", None, True, "same", "a calculation", None),
    ("in brackets", NUM411, "Final answer: 411 (= 37*11 + 4)", None, True, "same", "", None),
    ("in brackets", NUM961, "Final answer: 961 (mod 1000)", None, True, "same", "", None),
    ("in brackets", NUM659, "Final answer: 659 (out of 1213)", None, True, "same", "a total", None),
    ("in brackets", NUM659, "Final answer: 659 (divisible by 3, 5, or 7)", None, True, "same", "a list of three", None),
    ("in brackets", NUM96, "Final answer: 96 liters (after 11 minutes)", None, True, "same", "a count of another kind of thing after a preposition", None),
    ("in brackets", NUM411, "Final answer: 411 (since 411 = 37*11 + 4)", None, True, "same", "inside the reason", None),
    ("in brackets", NUM411, "Final answer: 411 (since the answer is 1126)", None, False, "wrong", "... unless the reason claims the answer", None),
    ("in brackets", FRAC, "Final answer: 9/19 (or about 47.4%)", None, True, "same", "'or' in front of the same value in another notation offers nothing else", None),
    ("in brackets", FRAC, "Final answer: 9/19 (3 red of 6 in Box 1, 5 red of 9 in Box 2)", None, False, "wrong",
     "KNOWN LIMIT: a side remark with numbers of its own fails the line (the cautious side)", None),
    # a bracket that is part of a formula is no aside: its numbers are operands of the line
    ("formula", FRAC, "Final answer: (1/4) / (19/36) = 9/19", None, True, "same", "", None),
    ("formula", FRAC, "Final answer: 9/19 = (1/4)/(19/36)", None, True, "same", "", None),
    ("formula", FRAC, "Final answer: 9/19 = 1/4 / 19/36", None, True, "same", "a slash behind a complete fraction is a division", None),
    ("formula", FRAC, "Final answer: P(Box 1 | red) = (1/2 * 1/2) / (19/36) = 9/19", None, True, "same", "", None),
    ("formula", NUM7, "Final answer: x = (39 - 25)/2 = 7", None, True, "same", "", None),
    ("formula", NUM7, "Final answer: 7, since 2(7) + 5(5) = 39", None, True, "same", "a bracket glued to a number is a multiplication", None),
    ("formula", NUM7X, "Final answer: x = 7 (2(7) + 5(5) = 39)", None, True, "same", "a formula inside an aside", None),
    ("formula", NUM961, "Final answer: 27^(176) mod 1000 = 961", None, True, "same", "", None),
    ("formula", NUM96, "Final answer: (11 + 120) - 35 = 96", None, True, "wrong", "with the bracket set aside the line read -35", None),
    ("formula", NUM96, "Final answer: 96 - (35)", None, False, "wrong", "an expression left unevaluated (with the bracket set aside it read 96)",
     "an expression, not a value in committed answer '96 - (35)'"),
    ("formula", NUM96, "Final answer: 96(87)", None, False, "wrong", "glued, but no sign behind it: a second value, not a product", None),
    ("formula", NUM96, "Final answer: (96)", None, True, "same", "", None),
    ("formula", NUM96, "Final answer: The answer (96) is correct", None, True, "same", "", None),
    # the task restated behind the value (shapes of stored final lines, with the value in front)
    ("not a second value", NUM354, "Final answer: 354 four-digit numbers with distinct digits are divisible by 13", None, True, "same",
     "an operation named in front of a number: 'divisible by 13'", None),
    ("not a second value", NUM354, r"Final answer: There are \(\boxed{354}\) 4-digit numbers (from 1000 to 9999) that have four distinct digits AND are divisible by 13.",
     None, True, "same", "t07 restated around the box", None),
    ("not a second value", NUM411, "Final answer: n = 411 (remainder 4 mod 11, remainder 1 mod 5, remainder 8 mod 13)", None, True, "same", "named quantities", None),

    # on the line below the final line: the next line with text, when it opens with a correction
    ("line below", NUM96, "Final answer: 96\nNo wait, it is 87.", None, False, "wrong", "the final line taken back on the next line passed for 96", "got 87.0 expected 96.0"),
    ("line below", NUM87, "Final answer: 96\nNo wait, it is 87.", None, True, "wrong", "", None),
    ("line below", NUM96, "Final answer: 96\n\n**Correction:** 87", None, False, "wrong", "blank lines and markdown in between", None),
    ("line below", NUM96, "Final answer: 96\nBut wait, 87.", None, False, "wrong", "", None),
    ("line below", NUM96, "Final answer: 96\n(sorry, 87)", None, False, "wrong", "", None),
    ("line below", NUM96, "### Final Answer\n96\nActually, 87.", None, False, "wrong", "the heading form of the marker", None),
    ("line below", KK, "Final answer: knight\nActually, Fi is a knave.", None, False, "wrong", "labels", None),
    ("line below", KNAVE, "Final answer: knight\nActually, Fi is a knave.", None, True, "wrong", "", None),
    ("line below", WORD, "Final answer: Brit\nNo wait, the Swede keeps the dog.", None, False, "wrong", "word tests", None),
    ("line below", NUM96, "Final answer: 96\nWait, that's not right.", None, False, "wrong", "taken back, and nothing put in its place",
     "no value: the line rejects the only value it names in committed answer '96 ; Wait, that's not right.'"),
    ("line below", NUM96, "Final answer: 96\nNo wait, 87 or 88.", None, False, "wrong", "a correction that hedges commits to nothing ...", None),
    ("line below", NUM87, "Final answer: 96\nNo wait, 87 or 88.", None, False, "same", "... whichever value is expected", None),
    # ... or with another word of the closed list (a hedge, a retraction, a new claim), or is no longer than three words
    ("line below", NUM96, "Final answer: 96\nThe answer is 87.", None, False, "wrong", "a second answer claimed on the next line", None),
    ("line below", NUM87, "Final answer: 96\nThe answer is 87.", None, False, "same", "... whichever of the two is expected", None),
    ("line below", NUM96, "Final answer: 96\nOr 87.", None, False, "wrong", "", None),
    ("line below", NUM96, "Final answer: 96\nNot 96 but 87.", None, False, "wrong", "", None),
    ("line below", KK, "Final answer: knight\nNot knight but knave.", None, False, "wrong", "", None),
    ("line below", NUM96, "Final answer: 96\nThat is wrong, 87.", None, False, "wrong", "", None),
    ("line below", NUM87, "Final answer: 96\nThat is wrong, 87.", None, True, "wrong", "the value rejected is not the answer, the one put in its place is", None),
    ("line below", NUM96, "Final answer: 96\n87", None, False, "wrong", "a line that is nothing but another value", None),
    ("line below", NUM96, "Final answer: 96\n\n**87**", None, False, "wrong", "", None),
    ("line below", WORD, "Final answer: Brit\nthe Swede", None, False, "wrong", "", None),
    ("line below", NUM35, "Final answer: 35\nResult: 96", None, False, "wrong", "a line below that is not a correction can only add to the final line ...", None),
    ("line below", NUM96, "Final answer: 35\nResult: 96", None, False, "same",
     "... never stand in for it (read as one line the two state 96, the value behind the last relation sign)", None),
    ("line below", NUM96, "Final answer: 96\nResult: 96", None, True, "same", "", None),
    ("line below", NUM7, "Final answer: x =\n7", None, False, "same", "a final line without a value is not completed by the line below", None),
    ("line below", JOB, "Final answer: nurse\nchef", None, False, "same", "labels: two answers, whichever is expected", None),
    ("line below", NUM96, "Final answer: 96\n(96 liters)", None, True, "same", "a short line that brings no other value changes nothing", None),
    ("line below", NUM96, "Final answer: 96\nIt is 96 liters.", None, True, "same", "", None),
    ("line below", NUM96, "Final answer: 96\n**Reasoning:**\n11 + 120 - 35 = 96, not 87", None, True, "same", "a heading is read, and what stands below it is not", None),
    ("line below", JOB, "Final answer: <chef>\n" + r"\boxed{\text{chef}}", None, True, "same", "the same label once more (a stored row: qwen3:1.7b t08)", None),
    ("line below", NUM659, "Final answer: 659\nThe answer is obtained by inclusion-exclusion: 404 + 242 + 173 - 80 - 57 - 34 + 11.", None, True, "same",
     "a line that opens with a listed word and brings only a calculation", None),
    ("line below", NUM96, "Final answer: 96\nRationale: 11 + 120 - 35 = 96, and not 87.", None, True, "same", "a rationale is not read (shape of 7 stored rows)", None),
    ("line below", NUM96, "Final answer: 96\nNote that 87 would be the level a minute earlier.", None, True, "same",
     "KNOWN LIMIT: a longer line behind the final line that does not open with a listed word is not read", None),
    ("line below", NUM96, "Final answer: 96\nThis follows from the steps above.\nNo wait, 87.", None, True, "same", "KNOWN LIMIT: only the NEXT line with text is looked at", None),
    ("line below", NUM96, "Final answer: 96\nActually, 11 + 120 - 35 = 96 confirms it.", None, True, "same", "a line that opens with such a word and ends in the same value changes nothing", None),
    ("line below", NUM96, "Final answer: 96\nWait, let me double-check: 96 = 131 - 35. Yes.", None, False, "wrong",
     "KNOWN LIMIT: a re-check written 'value = expression' behind a correction word is read as an expression (the cautious side)", None),
    ("line below", NUM7, "x = 7\n" + "Final answer: 7\nNo wait, 8.\n" * 20 + "Final answer:", CUT, False, "same",
     "an unfinished generation is judged as a whole (rule 3), not by its next line", U_CAP),

    # a bound, and a value or label the line rejects BEHIND it
    ("denied", NUM96, "Final answer: at least 96", None, False, "wrong", "a bound is not the value", None),
    ("denied", NUM96, "Final answer: at most 96 liters", None, False, "wrong", "", None),
    ("denied", NUM96, "Final answer: anything but 96", None, False, "wrong", "", None),
    ("denied", NUM96, "Final answer: 96, which is wrong", None, False, "wrong", "", None),
    ("denied", NUM96, "Final answer: 96. Hmm, wait, that is not right.", None, False, "wrong", "", None),
    ("denied", NUM96, "Final answer: 96 - no, that is wrong", None, False, "wrong", "", None),
    ("denied", NUM96, "Final answer: 96. That is correct.", None, True, "same", "", None),
    ("denied", NUM96, "Final answer: 96, which is the level after 5 minutes", None, True, "same", "", None),
    ("denied", KK, "Final answer: knight? No.", None, False, "wrong", "labels: only a denial in FRONT of a label was seen", None),
    ("denied", KK, "Final answer: knight is wrong", None, False, "wrong", "", None),
    ("denied", KK, "Final answer: knight, which is wrong", None, False, "wrong", "", None),
    ("denied", KK, "Final answer: anything but a knight", None, False, "wrong", "", None),
    ("denied", KK, "Final answer: knave is impossible, so knight", None, True, "wrong", "the label rejected is not a second answer (the line failed for naming two)", None),
    ("denied", KK, "Final answer: Is Fi a knight or a knave? Fi is a knight.", None, True, "same", "a question is not a rejection", None),
    # whose label it is, where a conjunction and no comma stands between two statements
    ("labels", KKS, "Final answer: Bo is a knight and Fi is a knave", None, False, "wrong", "", None),
    ("labels", KKS, "Final answer: Fi is a knight and Fi is a knave", None, False, "wrong", "two labels of the one the test asks about", None),
    ("labels", KKS, "Final answer: Fi is a knight and a knave", None, False, "wrong", "", None),
    ("labels", KKS, "Final answer: Fi is honest and a knight", None, True, "same", "a half without a name is said of nobody in particular: the label stands", None),
    ("labels", JOBS, "Final answer: Ben is the chef and Ada is the actor", None, False, "wrong", "", None),
    ("denied", KK, "Final answer: Fi is a knight because Cy is wrong", None, True, "same", "it is Cy who is wrong: a label is rejected only by what stands right behind it", None),
    ("denied", dict(NUM96, id="n28", expected=28), "Final answer: 27 hours is impossible, so 28", None, True, "same", "... a number also across what it is counted in", None),
    ("denied", NUM96, "Final answer: 96 if not 109", None, False, "wrong", "'if not' leans towards the second value: a hedge, not a denial", None),
    ("denied", KK, "Final answer: knight if not knave", None, False, "wrong", "", None),
    ("denied", KK, "Final answer: not knave but knight", None, True, "wrong", "the denial is knave's (the look-back ran across the label in front: no label was read)", None),
    ("denied", KK, "Final answer: not knight but knave", None, False, "same", "", None),
    ("denied", JOB, "Final answer: Ada is not the nurse and the pilot; she is the chef", None, True, "wrong", "'and' joins a label to the one denied in front of it", None),
    ("denied", JOB, "Final answer: Dia is not the nurse and Ada is the chef", None, True, "same", "... but not across a sentence of its own", None),
    ("second value", NUM96, "Final answer: 96 _87_", None, False, "wrong", "an underscore with nothing in front of it is emphasis, not a subscript", None),
    ("second value", NUM7, "Final answer: x_1 = 7", None, True, "same", "a subscript is part of a name", None),
    ("denied", JOB, "Final answer: chef; nurse is ruled out", None, True, "same", "", None),

    # ---- contract 2 (guard rails): unfinished + the engine's reasoning field = nothing delivered -----
    ("reasoning field", NUM7, LOOP7, ABORTED_THINKING, False, "same", "aborted by the engine, text from .thinking", U_ABORT + FIELD),
    ("reasoning field", NUM7, LOOP7, LENGTH_STUDY, False, "same", "stopped at the engine's length limit, a study row", U_LENGTH + FIELD),
    ("reasoning field", KK, KNIGHT_LOOP, THINKING, False, "same", "a label test, cut at the token cap", U_CAP + FIELD),
    ("reasoning field", WORD, "Final answer: Brit\n" * 40 + "Final answer:", REASONING_CONTENT, False, "same", "a word test", U_CAP + FIELD),
    ("reasoning field", KK, KNIGHT_LOOP, CUT, True, "same", "the same text as an ANSWER that the model kept repeating: delivered", None),
]


def FA(line):
    return "Final answer: " + line


# rows that mark the text as the engine's reasoning field in a spelling no runner writes
CAPITAL_FIELD = dict(CUT, meta={"num_predict": 20000, "answer_field": "Thinking"})
PADDED_FIELD = dict(CUT, meta={"num_predict": 20000, "answer_field": " reasoning_content "})
STUDY_TEXT = dict(CUT, fallback_thinking="true", done_reason="length")
STUDY_ONE = dict(CUT, fallback_thinking=1, done_reason="length")

# (group, test, response, row, want_pass, SNAP, WAS, note, wanted reason or None)
#   SNAP: what the grader of _snapshot_pre_round3_20261206 does with the case ("wrong" / "same")
#   WAS:  what the files did as the review of 2026-12-07 found them
# The two columns were filled in by grading every row with the three copies (the repair's scratch
# folder, gen_review3.py); --round3 and --review3 check them.
REVIEW3 = [
    # ---- whose label
    ("whose label", JOBS, FA("Chef: Ben, Actor: Coe, Pilot: Dia, Nurse: Ada"), None, False, "wrong", "wrong", "the reviewer's probe: a wrong solution, label first - every label went to the name of the pair before, and it passed as chef", "several labels in committed answer 'Chef: Ben, Actor: Coe, Pilot: Dia, Nurse: Ada'"),
    ("whose label", WORDS, FA("Brit: cat, Swede: fish, Finn: bird, Dane: dog"), None, False, "wrong", "wrong", "the same on the word test: the line says the Dane keeps the dog", None),
    ("whose label", WORDS, FA("Brit (cat), Swede (fish), Finn (bird), Dane (dog)"), None, False, "wrong", "wrong", "", None),
    ("whose label", WORDS, FA("1: Brit/cat, 2: Swede/fish, 3: Finn/bird, 4: Dane/dog"), None, False, "wrong", "wrong", "", None),
    ("whose label", KKS, FA("Knight: Ari, El. Knave: Cy, Bo, Fi."), None, False, "wrong", "wrong", "grouped by type: the line says Fi is a knave", None),
    ("whose label", JOBS, FA("Chef: Ben"), None, False, "wrong", "wrong", "one pair, label first: it passed while 'Ben is the chef' failed", "no label for Ada: the line says its label of another in committed answer 'Chef: Ben'"),
    ("whose label", JOBS, FA("Chef (Ben)"), None, False, "wrong", "wrong", "", None),
    ("whose label", JOBS, FA("chef, Ben"), None, False, "wrong", "wrong", "", None),
    ("whose label", KKS, FA("Knight: Bo"), None, False, "wrong", "wrong", "", None),
    ("whose label", WORDS, FA("Brit: cat"), None, False, "wrong", "wrong", "", None),
    ("whose label", JOBS, FA("Ben is the chef"), None, False, "wrong", "wrong", "the sentence form failed before and fails now", "no label for Ada: the line says its label of another in committed answer 'Ben is the chef'"),
    ("whose label", JOBS, FA("Ben: chef"), None, False, "wrong", "same", "name first", None),
    ("whose label", JOBS, FA("Ben's job: chef"), None, False, "wrong", "same", "a name in the possessive", None),
    ("whose label", JOB, FA("Chef: Ben"), None, True, "same", "same", "a test that does not say whom it asks about cannot know (as before round 3)", None),
    ("whose label", JOBS, FA("Chef: Ada"), None, True, "same", "same", "the same shapes with the subject", None),
    ("whose label", JOBS, FA("Ada: chef"), None, True, "same", "same", "", None),
    ("whose label", JOBS, FA("chef (Ada)"), None, True, "same", "same", "", None),
    ("whose label", JOBS, FA("Ada's job: chef"), None, True, "same", "same", "", None),
    ("whose label", KKS, FA("Knight: Ari, El, Fi"), None, True, "same", "same", "a list of names that holds the subject", None),
    ("whose label", JOBS, FA("chef, since Ben is the actor"), None, True, "same", "same", "a label inside the reason is no second answer, with the names or without", None),
    ("whose label", KKS, FA("knight, since assuming Fi is a knave leads to a contradiction"), None, True, "same", "same", "... also when the reason names the subject", None),
    ("whose label", JOBS, FA("chef (by elimination)"), None, True, "same", "same", "", None),
    ("whose label", JOBS, FA("Chef, Ben being excluded"), None, True, "same", "same", "a clause that says more than a name decides nothing about the label next to it", None),
    ("whose label", JOBS, FA("Ada is the chef; Ben is the actor, Coe the nurse, Dia the pilot"), None, False, "wrong", "wrong", "KNOWN CAUTIOUS FAIL: a full solution names several labels (a case of the first audit, #9.4, until this review)", None),
    ("whose label", JOBS, FA("Ada: chef / Ben: actor / Coe: nurse / Dia: pilot"), None, False, "wrong", "wrong", "KNOWN CAUTIOUS FAIL (a REPAIR case until this review)", None),
    ("whose label", KKS, FA("knight. Bo is a knave."), None, False, "wrong", "wrong", "KNOWN CAUTIOUS FAIL (the next six were ROUND3 cases that passed)", None),
    ("whose label", WORDS, FA("the Brit; the Dane keeps the cat"), None, False, "wrong", "wrong", "KNOWN CAUTIOUS FAIL", None),
    ("whose label", WORDS, FA("The Dane keeps the cat; the Brit keeps the dog"), None, False, "same", "wrong", "KNOWN CAUTIOUS FAIL", None),
    ("whose label", KKS, FA("Fi is a knight and Bo is a knave"), None, False, "wrong", "wrong", "KNOWN CAUTIOUS FAIL", "several labels in committed answer 'Fi is a knight and Bo is a knave'"),
    ("whose label", KKS, FA("Fi is a knight while Bo is a knave"), None, False, "wrong", "wrong", "KNOWN CAUTIOUS FAIL", None),
    ("whose label", KKS, FA("Bo is a knave and Fi is a knight"), None, False, "same", "wrong", "KNOWN CAUTIOUS FAIL", None),
    ("whose label", WORDS, FA("The Brit keeps the dog and the Dane keeps the cat"), None, False, "wrong", "wrong", "KNOWN CAUTIOUS FAIL", None),
    ("whose label", KKS, FA("Knight: Fi. Knave: Bo."), None, False, "wrong", "same", "KNOWN CAUTIOUS FAIL: right, label first", None),
    ("whose label", JOBS, FA("Chef: Ada, Nurse: Coe, Pilot: Dia, Actor: Ben"), None, False, "wrong", "same", "KNOWN CAUTIOUS FAIL", None),
    ("whose label", KKS, FA("Knave: Bo, Fi — knight: Ari"), None, False, "same", "same", "the line that shows why the excuse is gone: it says Fi is a knave", None),

    # ---- the asked unknown
    ("the asked unknown", NUM7X, FA("x = 5, y = 7, x = 7"), None, False, "wrong", "wrong", "the reviewer's probe: x named twice - it passed for 7, the grader of before round 3 failed it", "several values in committed answer 'x = 5, y = 7, x = 7'"),
    ("the asked unknown", NUM7X, FA("x = 5; y = 7; x = 7"), None, False, "same", "wrong", "", None),
    ("the asked unknown", NUM7X, FA("x = 5, y = 3, x = 7"), None, False, "same", "wrong", "", None),
    ("the asked unknown", NUM7X, FA("x = 5. x = 7."), None, False, "wrong", "wrong", "two statements of x, whatever stands between them", None),
    ("the asked unknown", NUM7X, FA("x = 5 x = 7"), None, False, "wrong", "wrong", "", None),
    ("the asked unknown", NUM7X, FA("x = 5 → x = 7"), None, False, "wrong", "wrong", "", None),
    ("the asked unknown", NUM7X, FA("y: 7"), None, False, "wrong", "wrong", "every spelling of 'y = 7' is another unknown", "no value for x: the line gives another unknown in committed answer 'y: 7'"),
    ("the asked unknown", NUM7X, FA("y is 7"), None, False, "wrong", "wrong", "", "no value for x: the line gives another unknown in committed answer 'y is 7'"),
    ("the asked unknown", NUM7X, FA("y := 7"), None, False, "wrong", "wrong", "", None),
    ("the asked unknown", NUM7X, FA("y == 7"), None, False, "wrong", "wrong", "", None),
    ("the asked unknown", NUM7X, FA("y → 7"), None, False, "wrong", "wrong", "", None),
    ("the asked unknown", NUM7X, FA("y equals 7"), None, False, "wrong", "wrong", "", None),
    ("the asked unknown", NUM7X, FA("y ≈ 7"), None, False, "wrong", "wrong", "", None),
    ("the asked unknown", NUM7X, FA("the value of y is 7"), None, False, "wrong", "wrong", "", None),
    ("the asked unknown", NUM7X, FA("y — 7"), None, False, "wrong", "wrong", "", None),
    ("the asked unknown", NUM7X, FA("the y-value is 7"), None, True, "same", "same", "KNOWN LIMIT: only a single letter right in front of the sign is read as an unknown", None),
    ("the asked unknown", NUM7X, FA("x: 7, y: 5"), None, True, "same", "wrong", "the right answer in every spelling (it passed only with '=')", None),
    ("the asked unknown", NUM7X, FA("x is 7 and y is 5"), None, True, "same", "wrong", "", None),
    ("the asked unknown", NUM7X, FA("x is 7, y is 5"), None, True, "same", "wrong", "", None),
    ("the asked unknown", NUM7X, FA("x → 7, y → 5"), None, True, "same", "wrong", "", None),
    ("the asked unknown", NUM7X, FA("y: 5, x: 7"), None, True, "wrong", "wrong", "", None),
    ("the asked unknown", NUM7X, FA("x = 7, y = 5"), None, True, "same", "same", "the two stored rows", None),
    ("the asked unknown", NUM7X, FA("x = 7, y = 5, x = 7"), None, True, "same", "same", "x twice, the same value", None),
    ("the asked unknown", NUM7X, FA("x = 7, y = 5, 2x = 14"), None, True, "same", "wrong", "a check behind the solution is a calculation", None),
    ("the asked unknown", NUM7X, FA("x: 7"), None, True, "same", "same", "", None),
    ("the asked unknown", NUM7X, FA("the value of x is 7"), None, True, "same", "same", "", None),
    ("the asked unknown", NUM7X, FA("The answer is 7"), None, True, "same", "same", "a word in front of 'is' is no unknown", None),
    ("the asked unknown", NUM7X, FA("A: 7"), None, False, "wrong", "wrong", "KNOWN LIMIT: a single letter in front of ':' is read as an unknown", None),
    ("the asked unknown", NUM7X, FA("y = 5 or 7"), None, False, "wrong", "wrong", "a hedge behind the value of the other unknown: with that value set aside the line read 7", "a hedge next to a second value in committed answer 'y = 5 or 7'"),
    ("the asked unknown", NUM7X, FA("x = 7 or y = 7"), None, False, "wrong", "wrong", "", None),
    ("the asked unknown", NUM7X, FA("x = 7 (or y = 5)"), None, False, "wrong", "wrong", "the same in brackets", None),
    ("the asked unknown", NUM7X, FA("maybe x = 7, y = 5"), None, True, "same", "same", "a hedge word in FRONT of the first value is no hedge between two", None),
    ("the asked unknown", NUM7X, FA("x = 7 (y = 5)"), None, True, "same", "same", "", None),

    # ---- one statement
    ("one statement", NUM96, FA("96 in case 1, 87 in case 2"), None, False, "wrong", "wrong", "the reviewer's probe: a case split", "several values in committed answer '96 in case 1, 87 in case 2'"),
    ("one statement", NUM96, FA("96 in case 1 and 87 in case 2"), None, False, "wrong", "wrong", "", None),
    ("one statement", NUM96, FA("96 for part 1 and 87 for part 2"), None, False, "wrong", "wrong", "", None),
    ("one statement", NUM96, FA("96 at stage 1, 87"), None, False, "wrong", "wrong", "", None),
    ("one statement", NUM96, FA("96 from step 2 and 87"), None, False, "wrong", "wrong", "", None),
    ("one statement", NUM354, FA("354 in case 1, 355 in case 2"), None, False, "wrong", "wrong", "", None),
    ("one statement", NUM659, FA("659 by rule 1, 660"), None, False, "wrong", "wrong", "", None),
    ("one statement", NUM96, FA("96 liters after 5 minutes, 87"), None, False, "wrong", "same", "any explained number was continued the same way", None),
    ("one statement", NUM96, FA("It is 87. It is 96."), None, False, "wrong", "wrong", "the reviewer's probe: two sentences, the last value won", "several values in committed answer 'It is 87. It is 96.'"),
    ("one statement", NUM87, FA("It is 87. It is 96."), None, False, "same", "same", "... whichever is expected", None),
    ("one statement", NUM96, FA("The tank holds 87 liters. The tank holds 96 liters."), None, False, "wrong", "wrong", "", None),
    ("one statement", NUM96, FA("x = 87. x = 96."), None, False, "wrong", "wrong", "", None),
    ("one statement", NUM96, FA("Total 87. Result: 96."), None, False, "wrong", "wrong", "", None),
    ("one statement", NUM96, FA("x = 87 x = 96"), None, False, "wrong", "wrong", "no sentence mark between them either", None),
    ("one statement", NUM96, FA("tank = 87 | tank = 96"), None, False, "wrong", "wrong", "", None),
    ("one statement", NUM96, FA("Result 87, i.e. the tank holds 96"), None, False, "wrong", "wrong", "", None),
    ("one statement", NUM96, FA("First attempt 87 - the tank holds 96"), None, False, "wrong", "wrong", "", None),
    ("one statement", NUM96, FA("96 in case 1"), None, True, "same", "same", "one numbered thing", None),
    ("one statement", NUM96, FA("The tank holds 96 liters after 5 minutes of outflow"), None, True, "same", "same", "", None),
    ("one statement", NUM411, FA("after 16 steps of the search we find n = 411"), None, True, "same", "same", "a count after a preposition (the table of rule 6)", None),
    ("one statement", NUM96, FA("96 in cases 1 and 2"), None, False, "wrong", "same", "KNOWN CAUTIOUS FAIL: several numbered things are not told from several answers", None),
    ("one statement", NUM7, FA("Solving 2 equations gives x = 7"), None, False, "wrong", "wrong", "KNOWN CAUTIOUS FAIL: a count in front of the value, no preposition", None),
    ("one statement", NUM96, FA("96 with 1, 2, 87"), None, True, "same", "same", "KNOWN LIMIT: a list of three or more is never read as answers", None),

    # ---- denied or bounded
    ("denied or bounded", NUM96, FA("it can't be 96"), None, False, "wrong", "wrong", "the reviewer's probe: only isn't / aren't / wasn't / cannot were known", "no value: the line rejects the only value it names in committed answer 'it can't be 96'"),
    ("denied or bounded", NUM96, FA("it won't be 96"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", NUM96, FA("it couldn't be 96"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", NUM96, FA("it shouldn't be 96"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", NUM96, FA("96 isn't right"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", NUM96, FA("96 isn’t correct"), None, False, "wrong", "wrong", "a curly apostrophe", None),
    ("denied or bounded", NUM96, FA("96 doesn’t work"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", NUM96, FA("it can`t be 96"), None, False, "wrong", "wrong", "a backtick for the apostrophe", None),
    ("denied or bounded", NUM96, FA("it cant be 96"), None, False, "wrong", "wrong", "no apostrophe at all", None),
    ("denied or bounded", NUM96, FA("96 isnt right"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", NUM96, FA("the dot product is 96"), None, True, "same", "same", "'dot' is no contraction", None),
    ("denied or bounded", NUM96, FA("⩾ 96"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", NUM96, FA("> 96"), None, False, "wrong", "wrong", "a comparison sign is a bound", "no value: the line rejects the only value it names in committed answer '> 96'"),
    ("denied or bounded", NUM96, FA("≥ 96"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", NUM96, FA("<96"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", NUM96, FA("≠ 96"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", NUM96, FA("!= 96"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", NUM96, FA("x ≠ 96"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", NUM96, FA("\\geq 96"), None, False, "wrong", "wrong", "LaTeX", None),
    ("denied or bounded", NUM96, FA("over 96"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", NUM96, FA("up to 96"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", NUM96, FA("exceeds 96"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", NUM96, FA("minimum 96"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", NUM96, FA("96 or more"), None, False, "wrong", "wrong", "a bound behind the value", None),
    ("denied or bounded", NUM96, FA("96 liters or more"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", NUM96, FA("96+"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", NUM96, FA("<96>"), None, True, "same", "same", "the prompt's brackets round the answer are no comparison (41 stored rows)", None),
    ("denied or bounded", NUM96, FA("<X>96</X>"), None, True, "same", "same", "", None),
    ("denied or bounded", NUM96, FA("<<96>>"), None, True, "same", "same", "", None),
    ("denied or bounded", NUM96, FA("=> 96"), None, True, "same", "same", "an arrow is no comparison", None),
    ("denied or bounded", NUM96, FA("after 5 min 96 liters remain"), None, True, "same", "same", "'min' is minutes, not a minimum", None),
    ("denied or bounded", NUM96, FA("the maximum is 96"), None, True, "same", "same", "a bound word that does not stand right in front of the value", None),
    ("denied or bounded", NUM659, FA("659 (inclusion–exclusion over 3, 5 and 7)"), None, True, "same", "same", "a bound word in front of a list of three bounds nothing", None),
    ("denied or bounded", NUM96, FA("96, which is > 87"), None, True, "same", "wrong", "the value bounded is no second answer", None),
    ("denied or bounded", FRAC, FA("9/19 cannot be reduced further"), None, True, "same", "wrong", "'cannot be reduced' says the fraction is in lowest terms (it was read as a rejection)", None),
    ("denied or bounded", FRAC, FA("9/19, which cannot be reduced"), None, True, "same", "same", "", None),
    ("denied or bounded", FRAC, FA("9/19 cannot be right"), None, False, "wrong", "same", "", None),
    ("denied or bounded", KK, FA("Fi can't be a knight"), None, False, "wrong", "wrong", "labels: the same contractions", None),
    ("denied or bounded", KK, FA("Fi couldn't be a knight"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", KK, FA("Fi won't be a knight"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", KK, FA("Fi ain't a knight"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", KK, FA("Fi isnt a knight"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", JOB, FA("Ada can't be the chef"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", WORD, FA("It can't be the Brit"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", KK, FA("Fi ≠ knight"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", KK, FA("Fi is a non-knight"), None, False, "wrong", "wrong", "", None),
    ("denied or bounded", KK, FA("\"Fi is a knight\" is false"), None, False, "wrong", "wrong", "a rejection behind a closing quote", None),
    ("denied or bounded", KK, FA("Fi can't be a knave, so knight"), None, True, "wrong", "wrong", "the label denied is no second answer (the line failed for naming two)", None),
    ("denied or bounded", WORD, FA("It can't be the Dane, so the Brit"), None, True, "wrong", "wrong", "", None),
    ("denied or bounded", KK, FA("It is false that Fi is a knight"), None, True, "same", "same", "KNOWN LIMIT: a denial further away than three words is not seen", None),
    ("denied or bounded", WORD, FA("The Brit does not keep the dog"), None, True, "same", "same", "KNOWN LIMIT: a denial behind the label, outside the closed list", None),

    # ---- line below
    ("line below", NUM96, FA("96\nSo the answer is 87."), None, False, "wrong", "wrong", "'so' was a lead-in of the first alternative only", None),
    ("line below", NUM96, FA("96\nThus the tank contains 87 liters."), None, False, "wrong", "wrong", "a word of conclusion opens the line, whatever follows", None),
    ("line below", NUM96, FA("96\nTherefore, the answer is 87."), None, False, "wrong", "wrong", "", None),
    ("line below", NUM96, FA("96\nSo it is 87."), None, False, "wrong", "wrong", "", None),
    ("line below", NUM96, FA("96\nOn reflection, it should be 87."), None, False, "wrong", "wrong", "", None),
    ("line below", NUM96, FA("96\nI take that back: 87."), None, False, "wrong", "wrong", "", None),
    ("line below", NUM96, FA("96\nResult = 87 liters in the tank at the end"), None, False, "wrong", "wrong", "", None),
    ("line below", NUM96, FA("96\nP.S. I meant 87."), None, False, "wrong", "wrong", "'P.S.' in front of the correction", None),
    ("line below", NUM87, FA("96\nP.S. I meant 87."), None, True, "wrong", "wrong", "... and the corrected value is the answer given", None),
    ("line below", NUM96, FA("96\n— Wait, no: 87."), None, False, "wrong", "wrong", "a dash in front of it", None),
    ("line below", NUM96, FA("96\n1. Wait, no: 87."), None, False, "wrong", "wrong", "a list number in front of it", None),
    ("line below", KK, FA("knight\nSo Fi is a knave."), None, False, "wrong", "wrong", "labels", None),
    ("line below", NUM96, FA("96\nSo the tank holds 96 liters."), None, True, "same", "same", "the same value again changes nothing", None),
    ("line below", NUM96, FA("96\nSo 11 + 120 - 35 = 96."), None, True, "same", "same", "", None),
    ("line below", KK, FA("knight\nSo Fi is a knight."), None, True, "same", "same", "", None),
    ("line below", NUM96, FA("96\nStep 1: 20 * 6 = 120 liters flow in."), None, True, "same", "same", "a rationale that opens with no listed word is not read", None),
    ("line below", NUM96, FA("96\n87. That is it"), None, False, "wrong", "wrong", "a number in front of a listed word may be a list number or a value: the line is read whole", None),
    ("line below", NUM96, FA("96\nSo 120 liters flow in and 35 out."), None, False, "wrong", "wrong", "KNOWN CAUTIOUS FAIL: a rationale that opens with 'so' and brings other numbers", None),
    ("line below", KK, FA("knight\nFi is a knave."), None, True, "same", "same", "KNOWN LIMIT: four words, no listed opening - not read", None),

    # ---- rounding
    ("rounding", FRAC, FA("9/19 or 0.478"), None, False, "wrong", "wrong", "within 0.005 of 9/19, but not 9/19 rounded: two answers (it passed as one value written twice)", None),
    ("rounding", FRAC, FA("0.4737 or 0.477"), None, False, "wrong", "wrong", "", None),
    ("rounding", FRAC, FA("9/19, about 47%"), None, True, "same", "same", "", None),
    ("rounding", FRAC, FA("9/19 ≈ 0.473"), None, True, "same", "same", "cut off, not rounded", None),
    ("rounding", FRAC, FA("0.474 or 0.4737"), None, True, "same", "same", "one value at two precisions", None),
    ("rounding", FRAC, FA("\\frac{1/4}{19/36} = \\frac{9}{19}"), None, True, "same", "same", "numerator and denominator of a fraction of fractions are operands", None),

    # ---- reasoning field
    ("reasoning field", NUM7, LOOP7, CAPITAL_FIELD, False, "wrong", "wrong", "meta.answer_field 'Thinking'", "unfinished (cut at the token cap): the engine returned reasoning only, no answer"),
    ("reasoning field", NUM7, LOOP7, PADDED_FIELD, False, "wrong", "wrong", "meta.answer_field ' reasoning_content '", "unfinished (cut at the token cap): the engine returned reasoning only, no answer"),
    ("reasoning field", NUM7, LOOP7, STUDY_TEXT, False, "wrong", "wrong", "fallback_thinking 'true' (a text)", None),
    ("reasoning field", NUM7, LOOP7, STUDY_ONE, False, "wrong", "wrong", "fallback_thinking 1", None),
    ("reasoning field", NUM7, LOOP7, THINKING, False, "same", "same", "the spelling the runners write", "unfinished (cut at the token cap): the engine returned reasoning only, no answer"),
]


# Every example that rule 6 of grader_reason.py's docstring quotes, with the verdict the text gives
# it: the docstring may only say what the code does. (test, the final line, PASS?) - judged against
# the current code only; most of them are ROUND3 rows as well, where the older copies are judged.
def _n(v, **kw):
    return dict({"id": "n%s" % v, "verify_type": "numeric", "expected": v}, **kw)


DOC6 = [
    # not a second answer
    (FRAC, "9/19 = 0.4737", True), (FRAC, "9/19, about 47%", True), (_n(28), "28, not 27", True), (NUM96, "96 rather than 97", True),
    (_n(28), "27 is impossible, so 28", True), (NUM411, "411, the smallest n below 715", True),
    (NUM96, "11 + 120 - 35 = 96", True), (NUM7, "2x = 14, so x = 7", True), (NUM961, "27^176 mod 1000 = 961", True),
    (NUM7, "7, since 2*7 + 5*5 = 39", True),
    (FRAC, "9/19 for Box 1", True), (NUM354, "354 numbers divisible by 13", True), (NUM411, "411, remainder 4 mod 11", True),
    (NUM7, "7 out of 36", True), (NUM659, "659 integers from 1 to 1213", True), (NUM659, "659 are divisible by one of 3, 5, or 7", True),
    (NUM411, "411 satisfies all 3 congruences", True), (NUM96, "96 liters after 5 minutes", True),
    (NUM411, "after 16 steps we find n = 411", True),
    (NUM7X, "x = 7, y = 5", True), (NUM7X, "x: 7, y: 5", True), (NUM7X, "x is 7 and y is 5", True), (NUM7X, "(x, y) = (7, 5)", True),
    (NUM7X, "y = 7", False), (NUM7X, "y: 7", False), (NUM7X, "y is 7", False),
    # a second answer
    (NUM96, "96 or 861", False), (NUM96, "either 96 or 87", False), (NUM96, "96, maybe 87", False),
    (NUM96, "96 if the valve is open, otherwise 87", False), (NUM96, "96 (or 87)", False),
    (NUM7X, "y = 5 or 7", False), (NUM7X, "x = 7 or y = 7", False), (NUM7X, "x = 7 (or y = 5)", False),
    (NUM96, "96 vs 87", False), (FRAC, "9/19; for Box 2 it is 10/19", False), (NUM96, "96 liters = 96000 ml", False),
    (NUM7, "x = 7, y = 5", False), (FRAC, "9/19 or 0.478", False),
    (NUM96, "It is 87. It is 96.", False), (_n(87), "It is 87. It is 96.", False), (NUM96, "x = 87 x = 96", False), (_n(87), "x = 87 x = 96", False),
    (NUM7X, "x = 5, y = 7, x = 7", False), (_n(5, answer_var="x"), "x = 5, y = 7, x = 7", False),
    (NUM96, "96 in case 1, 87 in case 2", False), (_n(87), "96 in case 1, 87 in case 2", False),
    (_n(131), "131 - 35", False), (_n(35), "131 - 35", False), (NUM96, "131 - 35", False),
    # denied or bounded: never the answer
    (_n(42), "not 42", False), (_n(42), "more than 42", False), (_n(42), "it can't be 42", False), (_n(42), "it cant be 42", False),
    (_n(42), "at least 42", False), (_n(42), "> 42", False), (_n(42), "42 or more", False), (_n(42), "42+", False),
    (NUM659, "659 - by inclusion-exclusion over 3, 5 and 7", True),
    (_n(42), "42 is wrong", False), (_n(42), "42 isn't right", False), (_n(42), "42? No.", False), (_n(42), "42, which is wrong", False),
    (_n(42), "42 was a mistake", False), (_n(42), "42. Wait, that is not right.", False),
    (_n(42), "it is false that the answer is 42", True), (_n(42), "42 fails", True),
    (NUM96, "it can't be 96", False), (NUM96, "> 96", False), (NUM96, "96 or more", False),
    # brackets
    (NUM961, "961 (mod 1000)", True), (NUM96, "96 (11 + 120 - 35)", True), (NUM411, "411 (= 37*11 + 4)", True),
    (NUM96, "96 liters (after 11 minutes)", True), (NUM7, "7 (since 2*7 + 5*5 = 39)", True), (NUM96, "96 (not 87)", True),
    (NUM7X, "7 (y = 5)", True), (NUM7, "7 (y = 5)", False),
    (NUM96, "96 (87)", False), (NUM96, "96 (it is 87)", False), (NUM96, "96 (87 also works)", False), (NUM96, "96 (next: 87)", False),
    (NUM96, "96 liters (87 gallons)", False), (NUM96, "96 (87 if the outflow starts earlier)", False), (NUM96, "96 (could be 87)", False),
    (FRAC, "(1/4) / (19/36) = 9/19", True), (NUM7, "x = (39 - 25)/2 = 7", True), (_n(39), "2(7) + 5(5) = 39", True),
    (NUM96, "96 - (35)", False), (_n(35), "96 - (35)", False), (_n(61), "96 - (35)", False),
    # self-correction
    (_n(87), "96, no wait, 87", True), (NUM96, "96, no wait, 87", False), (_n(87), "96. Wait, 87", True), (_n(87), "96 - correction: 87", True),
    (_n(87), "96 (no wait, 87)", True), (NUM96, "96 (no wait, 87)", False), (_n(87), "96 (actually 87)", True), (NUM96, "96 (actually 87)", False),
    (_n(87), "96\nNo wait, it is 87.", True), (NUM96, "96\nNo wait, it is 87.", False), (NUM96, "96\nWait, that's not right.", False),
    # the line below
    (NUM96, "96\nThe answer is 87.", False), (_n(87), "96\nThe answer is 87.", False), (NUM96, "96\n87", False), (_n(87), "96\n87", False),
    (NUM96, "96\nSo the tank holds 87 liters.", False), (_n(87), "96\nSo the tank holds 87 liters.", False),
    (NUM96, "96\n(96 liters)", True), (NUM96, "96\nSo the tank holds 96 liters.", True), (NUM96, "96\nReasoning:", True),
    (NUM96, "96\nIt is 96 liters.", True), (NUM96, "96\nThat is wrong.", False),
    (NUM96, "96\nActually, 87.", False), (NUM96, "96\n**Correction:** 87", False), (NUM96, "96\nOr 87.", False), (NUM96, "96\nNot 96 but 87.", False),
    (NUM96, "96\nIt is 87.", False), (NUM96, "96\nFinal: 87", False), (NUM96, "96\n(87)", False), (NUM96, "96\n= 87", False),
    (NUM96, "35\nResult: 96", False), (_n(35), "35\nResult: 96", False), (NUM7, "x =\n7", False), (_n(87), "96\nThat is wrong, 87.", True),
    (NUM96, "96 if not 109", False), (NUM96, "96 _87_", False),
    # labels
    (KK, "knight or knave", False), (KK, "knight if Ari lies, otherwise knave", False), (KK, "knight; knave", False), (KK, "knight (it is knave)", False),
    (KK, "knight, not knave", True), (KK, "knave is impossible, so knight", True), (JOB, "chef, since Ben is the actor", True),
    (JOBS, "chef, since Ben is the actor", True),
    (JOBS, "Ada is the chef; Ben is the actor", False), (JOB, "Ada is the chef; Ben is the actor", False),
    (JOBS, "Chef: Ada, Nurse: Coe, Pilot: Dia, Actor: Ben", False),
    (JOBS, "Ben is the chef", False), (JOBS, "Chef: Ben", False), (JOBS, "Ben's job: chef", False),
    (JOBS, "Chef: Ben, Actor: Coe, Pilot: Dia, Nurse: Ada", False),
    # known limits
    (FRAC, "9/19 (3 red of 6 in Box 1)", False), (NUM96, "96 in cases 1 and 2", False), (KKS, "knight. Bo is a knave.", False), (KK, "knight. Bo is a knave.", False),
    (NUM96, "96 or eighty-seven", True), (NUM96, "twice 96", True), (NUM96, "96 thousand", True),
    (NUM96, "maybe 96", True), (NUM96, "96?", True),
    (KK, "Fi is not a knight", False), (KK, "Fi can't be a knight", False), (KK, "It is false that Fi is a knight", True), (WORD, "The Brit does not keep the dog", True),
    (NUM7X, "A: 7", False), (NUM7X, "the y-value is 7", True), (NUM96, "96 with 1, 2, 87", True),
    (NUM96, "96\nNote that 87 is also possible.", True), (KK, "knight\nFi is a knave.", True),
    (NUM96, "96\nActually, 11 + 120 - 35 = 96 confirms it", True), (NUM96, "96\nWait, let me double-check: 96 = 131 - 35", False),
    (NUM96, "96\nSo 120 liters flow in and 35 out", False),
    (_n(87), "96, actually 87", True), (NUM7, "7, actually 2*7 + 5*5 = 39", False), (_n(39), "7, actually 2*7 + 5*5 = 39", True),
]


# committed_answer() called directly, i.e. on text as it looks AFTER response_norm.normalize: these
# shapes carry reasoning tags, and what normalize does with a text that ends in "</think>" is that
# module's business (it may hand over the text unchanged or nothing at all - both must fail safely).
# (text, truncated, wanted answer or None, wanted how/why)
DIRECT = [
    # Fara1.5-4B t10 as it was cut: right behind a closing reasoning tag. One token later normalize
    # would hand over only what follows that tag, so the text before it cannot decide the verdict.
    (L("The dog is kept by the Brit.", "", "Final answer: Brit", "</think>", "", "Final answer: Brit", "</think>"),
     True, None, "unfinished"),
    (L("The dog is kept by the Brit.", "", "Final answer: Brit", "</think>", "", "Final answer: Brit", "</think>"),
     False, "Brit", "marker"),                         # the same text from a generation that stopped by itself
    (L("The dog is kept by the Brit.", "", "Final answer: Brit", "</answer>", "", "Final answer: Brit", "</answer>"),
     True, "Brit", "marker"),                          # not a reasoning tag: settled on its final line
    (L("reasoning ...", "Final answer: 961", "</think>"), True, None, "unfinished"),
    (L("reasoning ...", "Final answer: 961", "</think>"), False, "961", "marker"),     # same text, finished by itself
    (L("We need simple arithmetic. 11 + 120 - 35 = 96. Final answer: 96.") + "\n</think>" * 50,
     True, None, "unfinished"),                        # BAAI_AREX-2 t01: a thought, then closing tags only
    ("", True, None, "unfinished"),
    ("", False, None, "no answer"),
    ("   \n\n", False, None, "no answer"),
    (None, False, None, "no answer"),
    ("</think>\n```\n$$", False, None, "no answer"),   # markup only
    ("9/19", False, "9/19", "last line"),
    ("9/19", True, None, "unfinished"),                # the same two characters from a row cut at the cap
]


# ---- REVIEW4 (2026-12-08, the fourth external review): rules 7 and 8 of grader_reason.py
# (group, test, response, row, want_pass, WAS, note, wanted reason or None)
#   WAS: what the files did as the review of 2026-12-08 found them ("wrong" / "same"). The column
#   was filled in by grading every row with that copy and with the current files (the engineer's
#   scratch folder, gen_review4.py); --review4 checks it.
REVIEW4 = [
    # ---- approximate
    ("approximate", NUM96, FA("approximately 96"), None, False, "wrong", "the reviewer's probe: it passed for 96", "an approximate value in committed answer 'approximately 96'"),
    ("approximate", NUM96, FA("about 96"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("around 96"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("roughly 96"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("nearly 96"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("almost 96"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("close to 96"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("near 96"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("circa 96"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("ca. 96"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("approx. 96"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("Approximately 96 liters"), None, False, "wrong", "with what it is counted in", None),
    ("approximate", NUM96, FA("The tank holds about 96 liters."), None, False, "wrong", "inside a sentence", None),
    ("approximate", NUM96, FA("The answer is approximately 96 liters"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("It is roughly equal to 96"), None, False, "wrong", "small words between the mark and the value", None),
    ("approximate", NUM96, FA("almost exactly 96"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("at about 96 liters"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("approximately: 96"), None, False, "wrong", "a colon behind the word", None),
    ("approximate", NUM96, FA("roughly x = 96"), None, False, "wrong", "an unknown between the word and the value", None),
    ("approximate", NUM96, FA("more or less 96"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("something like 96"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("in the region of 96"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("an estimated 96 liters"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("My estimate is 96"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("rounded to 96"), None, False, "wrong", "", None),
    ("approximate", NUM659, FA("about 659 integers"), None, False, "wrong", "", None),
    ("approximate", NUM96, FA("Approximately, the tank holds 96 liters"), None, False, "wrong", "the line opens with the word and a comma: approximate as a whole", None),
    # ---- approximate sign
    ("approximate sign", NUM96, FA("~96"), None, False, "wrong", "the tilde", "an approximate value in committed answer '~96'"),
    ("approximate sign", NUM96, FA("~ 96 liters"), None, False, "wrong", "", None),
    ("approximate sign", NUM96, FA("≈ 96"), None, False, "wrong", "the almost-equal sign", None),
    ("approximate sign", NUM96, FA("\\approx 96"), None, False, "wrong", "LaTeX", None),
    ("approximate sign", NUM96, FA("$\\approx 96$"), None, False, "wrong", "", None),
    ("approximate sign", NUM96, FA("\\sim 96"), None, False, "wrong", "", None),
    ("approximate sign", NUM96, FA("=~ 96"), None, False, "wrong", "", None),
    ("approximate sign", NUM96, FA("**~96**"), None, False, "wrong", "inside bold marks", None),
    ("approximate sign", NUM96, FA("11 + 120 - 35 ≈ 96"), None, False, "wrong", "what the calculation comes to is given approximately", None),
    ("approximate sign", NUM96, FA("\\boxed{\\approx 96}"), None, False, "wrong", "inside the box", None),
    ("approximate sign", NUM96, FA("approximately \\boxed{96}"), None, False, "wrong", "in front of the box", None),
    ("approximate sign", NUM7X, FA("x ≈ 7"), None, False, "wrong", "the asked unknown, approximately", None),
    ("approximate sign", NUM7X, FA("x ~ 7"), None, False, "wrong", "", None),
    ("approximate sign", NUM7X, FA("~7"), None, False, "wrong", "until this review a REVIEW3 row: 'a tilde in the answer is not the mark of a struck value' - it is the mark of an approximate one", None),
    ("approximate sign", NUM7X, FA("x ≈ 7, y ≈ 5"), None, False, "wrong", "", None),
    ("approximate sign", NUM411, FA("n ≈ 411"), None, False, "wrong", "", None),
    # ---- approximate behind
    ("approximate behind", NUM96, FA("96 or so"), None, False, "wrong", "", "an approximate value in committed answer '96 or so'"),
    ("approximate behind", NUM96, FA("96 liters or so"), None, False, "wrong", "what it is counted in stands in between", None),
    ("approximate behind", NUM96, FA("96 or thereabouts"), None, False, "wrong", "", None),
    ("approximate behind", NUM96, FA("96ish"), None, False, "wrong", "", None),
    ("approximate behind", NUM96, FA("96-ish"), None, False, "wrong", "", None),
    ("approximate behind", NUM96, FA("96, more or less"), None, False, "wrong", "", None),
    ("approximate behind", NUM96, FA("96, give or take"), None, False, "wrong", "", None),
    ("approximate behind", NUM96, FA("96, approximately."), None, False, "wrong", "the word ends its clause", None),
    ("approximate behind", NUM96, FA("96 approx."), None, False, "wrong", "", None),
    ("approximate behind", NUM96, FA("96 liters, roughly"), None, False, "wrong", "", None),
    ("approximate behind", NUM96, FA("96 (approx.)"), None, False, "wrong", "a parenthetical that says nothing else: it was set aside unread", "an approximate value in committed answer '96 (approx.)'"),
    ("approximate behind", NUM96, FA("96 (approximately)"), None, False, "wrong", "", None),
    ("approximate behind", NUM96, FA("96 liters (roughly)"), None, False, "wrong", "", None),
    ("approximate behind", NUM96, FA("96 (rounded)"), None, False, "wrong", "", None),
    ("approximate behind", NUM96, FA("(approx.) 96"), None, False, "wrong", "at the head of the line it marks the value behind it", None),
    ("approximate behind", NUM96, FA("(≈ 96)"), None, False, "wrong", "the whole answer in brackets", None),
    ("approximate behind", NUM96, FA("96, no wait, about 96"), None, False, "wrong", "what follows the correction is approximate", None),
    # ---- exact
    ("exact", NUM96, FA("96"), None, True, "same", "", None),
    ("exact", NUM96, FA("exactly 96"), None, True, "same", "", None),
    ("exact", NUM96, FA("= 96"), None, True, "same", "", None),
    ("exact", NUM96, FA("96 liters."), None, True, "same", "a unit", None),
    ("exact", NUM659, FA("1,213 - 554 = 659"), None, True, "same", "a thousands separator", None),
    ("exact", NUM96, FA("The tank holds 96 liters at the end."), None, True, "same", "", None),
    ("exact", NUM96, FA("11 + 120 - 35 = 96"), None, True, "same", "", None),
    ("exact", NUM96, FA("97, no wait, 96"), None, True, "same", "a self-correction that ends in a clean number", None),
    ("exact", NUM96, FA("about 97, no wait, exactly 96"), None, True, "same", "the approximate value was taken back", None),
    ("exact", NUM96, FA("96 liters after about 5 minutes"), None, True, "same", "the mark stands on another number", None),
    ("exact", NUM96, FA("96 liters after approximately 5 minutes"), None, True, "wrong", "the same with another word (it failed for 'several values': only 'about' was known there)", None),
    ("exact", NUM96, FA("96 liters, roughly two-thirds of the tank"), None, True, "same", "the word belongs to what follows it", None),
    ("exact", NUM96, FA("96 (about two-thirds of the tank)"), None, True, "same", "", None),
    ("exact", NUM96, FA("almost certainly 96"), None, True, "same", "a word of uncertainty, not of approximation", None),
    ("exact", NUM96, FA("maybe 96"), None, True, "same", "KNOWN LIMIT (rule 6): uncertainty next to one value commits to it", None),
    ("exact", NUM96, FA("probably 96"), None, True, "same", "KNOWN LIMIT: the same", None),
    ("exact", NUM96, FA("96?"), None, True, "same", "KNOWN LIMIT: the same", None),
    ("exact", NUM96, FA("Roughly speaking the tank holds 96 liters"), None, True, "same", "KNOWN LIMIT: the word is far from the value and no comma follows it", None),
    ("exact", NUM96, FA("96, which is an approximation"), None, True, "same", "KNOWN LIMIT: worded otherwise than the closed lists", None),
    ("exact", NUM96, FA("96 ≈ 96.0"), None, True, "same", "one spelling of the value carries no mark", None),
    ("exact", NUM961, FA("27^176 ≡ 961 (mod 1000)"), None, True, "same", "a congruence is exact", None),
    ("exact", NUM961, FA("27^176 ≅ 961 (mod 1000)"), None, True, "same", "'≅' is read as a congruence, like \\cong", None),
    ("exact", NUM961, FA("27^{176} \\equiv 961 \\pmod{1000}"), None, True, "same", "", None),
    ("exact", NUM7X, FA("2x ≈ 14, so x = 7"), None, True, "same", "what follows the conclusion is exact", None),
    ("exact", NUM7X, FA("x = 7, y = 5"), None, True, "same", "", None),
    # ---- fraction, value
    ("fraction, value", FRAC, FA("9/19 ≈ 0.4737"), None, True, "same", "9/19 is stated exactly and then rounded", None),
    ("fraction, value", FRAC, FA("0.4737 ≈ 9/19"), None, True, "same", "", None),
    ("fraction, value", FRAC, FA("9/19 (approximately 0.474)"), None, True, "same", "", None),
    ("fraction, value", FRAC, FA("approximately 9/19"), None, False, "wrong", "", "an approximate value in committed answer 'approximately 9/19'"),
    ("fraction, value", FRAC, FA("≈ 9/19"), None, False, "wrong", "", None),
    ("fraction, value", FRAC, FA("≈ 0.4737"), None, False, "wrong", "the only spelling of the value is marked", None),
    ("fraction, value", FRAC, FA("about 0.4737"), None, False, "wrong", "", None),
    ("fraction, value", FRAC, FA("0.4737 (rounded)"), None, False, "wrong", "", None),
    ("fraction, value", FRAC, FA("9/19 or so"), None, False, "wrong", "", None),
    ("fraction, value", FRAC, FA("18/38"), None, True, "same", "a fraction test WITHOUT `lowest_terms` grades the value alone, as before", None),
    ("fraction, value", FRAC, FA("0.4737"), None, True, "same", "the same", None),
    ("fraction, value", FRAC, FA("47.4%"), None, True, "same", "the same", None),
    # ---- lowest terms
    ("lowest terms", FRACR, FA("18/38"), None, False, "wrong", "the reviewer's probe: it passed for 9/19", "got 18/38 expected [9, 19] in lowest terms (the task asks for a reduced fraction)"),
    ("lowest terms", FRACR, FA("\\frac{18}{38}"), None, False, "wrong", "", None),
    ("lowest terms", FRACR, FA("27/57"), None, False, "wrong", "", None),
    ("lowest terms", FRACR, FA("0.4737"), None, False, "wrong", "a decimal is no fraction a/b", "got 0.4737 expected [9, 19] in lowest terms (the task asks for a reduced fraction)"),
    ("lowest terms", FRACR, FA("0.474"), None, False, "wrong", "", None),
    ("lowest terms", FRACR, FA("47.37%"), None, False, "wrong", "", None),
    ("lowest terms", FRACR, FA("4.5/9.5"), None, False, "wrong", "not two whole numbers", None),
    ("lowest terms", FRACR, FA("18/38 ≈ 0.4737"), None, False, "wrong", "", None),
    ("lowest terms", FRACR, FA("9/19, no wait, 18/38"), None, False, "wrong", "the reduced form was taken back", None),
    ("lowest terms", FRACR, FA("18/38, not 9/19"), None, False, "wrong", "the reduced form is denied", None),
    ("lowest terms", FRACR, FA("9/19"), None, True, "same", "", "got 9/19 expected [9, 19]"),
    ("lowest terms", FRACR, FA("9/19."), None, True, "same", "", None),
    ("lowest terms", FRACR, FA("9 / 19"), None, True, "same", "", None),
    ("lowest terms", FRACR, FA("\\frac{9}{19}"), None, True, "same", "", None),
    ("lowest terms", FRACR, FA("\\boxed{\\dfrac{9}{19}}"), None, True, "same", "", None),
    ("lowest terms", FRACR, FA("<9/19>"), None, True, "same", "the prompt's angle brackets kept around the answer", None),
    ("lowest terms", FRACR, FA("The probability is 9/19."), None, True, "same", "", None),
    ("lowest terms", FRACR, FA("18/38 = 9/19"), None, True, "same", "reduced on the line itself", None),
    ("lowest terms", FRACR, FA("18/38, no wait, 9/19"), None, True, "same", "", None),
    ("lowest terms", FRACR, FA("9/19 = 0.4737"), None, True, "same", "another spelling next to the reduced one does not matter", None),
    ("lowest terms", FRACR, FA("9/19, about 47%"), None, True, "same", "", None),
    ("lowest terms", FRACR, FA("(1/4) / (19/36) = 9/19"), None, True, "same", "", None),
    ("lowest terms", FRACR, FA("10/19"), None, False, "same", "a wrong value fails with the reason it always had", "got 10/19 expected [9, 19]"),
    ("lowest terms", FRACR, FA("approximately 9/19"), None, False, "wrong", "", None),
    # ---- the line below
    ("the line below", NUM96, "Working.\nFinal answer: 96\nApproximately.", None, False, "wrong", "a short line below is read with the final line", None),
    ("the line below", FRACR, "Working.\nFinal answer: 18/38\nThat is 9/19.", None, True, "same", "the reduced form on the line below, which is read with the final line", None),
    ("the line below", FRACR, "Working.\nFinal answer: 9/19\nNo wait, 18/38", None, False, "wrong", "a correction on the line below takes the reduced form back", None),
    # ==== the review of rules 7 and 8, 2026-12-08 (the same day). WAS is still what the files did as the fourth review
    # found them; what the rules did between that review's first implementation and its own review is in the notes.
    # ---- approximate typography
    ("approximate typography", NUM96, FA("96L approx."), None, False, "wrong", "a unit glued to the value", "an approximate value in committed answer '96L approx.'"),
    ("approximate typography", NUM96, FA("96L or so"), None, False, "wrong", "", None),
    ("approximate typography", NUM96, FA("96 liters - approximately"), None, False, "wrong", "a dash in front of the mark", None),
    ("approximate typography", NUM96, FA("96 liters — approximately"), None, False, "wrong", "", None),
    ("approximate typography", NUM96, FA("96 liters: approximately"), None, False, "wrong", "a colon", None),
    ("approximate typography", NUM96, FA("96 liters... approximately"), None, False, "wrong", "an ellipsis", None),
    ("approximate typography", NUM96, FA("96 [approx.]"), None, False, "wrong", "square brackets", "an approximate value in committed answer '96 [approx.]'"),
    ("approximate typography", NUM96, FA("[approx.] 96"), None, False, "wrong", "", None),
    ("approximate typography", NUM96, FA("*about* 96"), None, False, "wrong", "single emphasis marks around the word", "an approximate value in committed answer '*about* 96'"),
    ("approximate typography", NUM96, FA("_about_ 96"), None, False, "wrong", "", None),
    ("approximate typography", NUM96, FA("96 _approx._"), None, False, "wrong", "", None),
    ("approximate typography", NUM96, FA("*Approximately*, the tank holds 96 liters"), None, False, "wrong", "", None),
    ("approximate typography", NUM96, FA("96, roughly speaking"), None, False, "wrong", "", None),
    ("approximate typography", NUM96, FA("96L"), None, True, "same", "a glued unit alone", None),
    ("approximate typography", NUM96, FA("96 liters - roughly two-thirds of the tank"), None, True, "same", "behind a dash too the word belongs to what follows it", None),
    ("approximate typography", NUM96, FA("96 liters: roughly two-thirds of the tank"), None, True, "same", "", None),
    ("approximate typography", NUM96, FA("96 [liters]"), None, True, "same", "square brackets that hold no mark", None),
    ("approximate typography", NUM96, FA("*96*"), None, True, "same", "emphasis around the value", None),
    ("approximate typography", NUM96, FA("2 * 48 = 96"), None, True, "same", "a single * is a multiplication sign", None),
    ("approximate typography", NUM96, FA("96 liters / approximately"), None, True, "same", "KNOWN LIMIT: a slash is not one of the signs that may stand in front of the mark", None),
    ("approximate typography", NUM96, FA("96 {approx.}"), None, True, "same", "KNOWN LIMIT: braces are not read as brackets", None),
    ("approximate typography", NUM96, FA("96 ~"), None, True, "same", "KNOWN LIMIT: a sign BEHIND the value is not read", None),
    # ---- exact in brackets
    ("exact in brackets", NUM96, FA("≈ 96 (exactly 96)"), None, True, "same", "the brackets state the value exactly (a KNOWN CAUTIOUS FAIL of this table until its review)", None),
    ("exact in brackets", NUM96, FA("approximately 96 (96 exactly)"), None, True, "same", "", None),
    ("exact in brackets", NUM7X, FA("x ≈ 7 (x = 7)"), None, True, "same", "", None),
    ("exact in brackets", FRAC, FA("≈ 0.4737 (exactly 9/19)"), None, True, "same", "the reviewer's probe: it failed as approximate", None),
    ("exact in brackets", FRACR, FA("≈ 0.4737 (exactly 9/19)"), None, True, "same", "... and the reduced fraction the prompt asks for is on the line", "got 0.4737 expected [9, 19]"),
    ("exact in brackets", FRACR, FA("approximately 0.4737 (9/19)"), None, True, "same", "", None),
    ("exact in brackets", NUM96, FA("≈ 96 (exactly)"), None, False, "wrong", "the brackets hold no value", None),
    ("exact in brackets", NUM96, FA("approximately 96 (not exactly 96)"), None, False, "wrong", "the brackets deny the value", None),
    ("exact in brackets", NUM96, FA("≈ 96 (roughly 96 liters)"), None, False, "wrong", "the value in the brackets carries a mark itself", None),
    ("exact in brackets", NUM96, FA("≈ 96 (exactly 87)"), None, False, "same", "another value", None),
    ("exact in brackets", NUM7X, FA("x ≈ 7 (y = 7)"), None, False, "wrong", "the value of another unknown", None),
    ("exact in brackets", FRACR, FA("≈ 0.4737 (≈ 9/19)"), None, False, "wrong", "", None),
    ("exact in brackets", NUM96, FA("≈ 96 liters (after 96 minutes)"), None, True, "same", "KNOWN LIMIT: what the same number in the brackets is said of is not asked", None),
    # ---- denied mark
    ("denied mark", NUM96, FA("not approximately, exactly 96"), None, True, "same", "the reviewer's probe: it failed as approximate", None),
    ("denied mark", NUM96, FA("96 exactly, not approximately"), None, True, "same", "", None),
    ("denied mark", NUM96, FA("not about 96"), None, False, "same", "without a comma the value itself is denied", None),
    # ---- lowest terms, long line
    ("lowest terms, long line", FRACR, FA("18/38, not 9/19; " * 60 + "18/38"), None, False, "wrong", "more than MAX_LINE characters: the denial is not read, so every spelling must be the reduced one (it passed)", None),
    ("lowest terms, long line", FRACR, FA("9/19 = " * 160 + "9/19"), None, True, "same", "every spelling is the reduced one", None),
    ("lowest terms, long line", FRACR, FA("18/38 = 9/19 = " * 75 + "9/19"), None, False, "wrong", "KNOWN CAUTIOUS FAIL: reduced on the line itself, but too long to examine", None),
]

# Every example that the docstring of rules 7 and 8 of grader_reason.py quotes, with the verdict
# the text gives it - judged against the current code only, like DOC6.
DOC7 = [
    (NUM96, "approximately 96", False), (NUM96, "about 96", False), (NUM96, "roughly 96", False), (NUM96, "~96", False),
    (NUM96, "≈ 96", False), (NUM96, "nearly 96", False), (NUM96, "96 or so", False), (NUM96, "96ish", False),
    (NUM96, "96 (approx.)", False), (NUM96, "96 or 87", False),
    (FRAC, "9/19 ≈ 0.4737", True), (FRAC, "9/19, about 47%", True), (NUM96, "96 liters after about 5 minutes", True),
    (NUM96, "96, which is an approximation", True), (NUM96, "Roughly speaking the tank holds 96 liters", True),
    (NUM96, "maybe 96", True), (NUM96, "probably 96", True), (NUM961, "27^176 ≅ 961 (mod 1000)", True),
    (FRACR, "9/19", True), (FRACR, "\\frac{9}{19}", True), (FRACR, "18/38 = 9/19", True), (FRACR, "9/19 = 0.4737", True),
    (FRACR, "18/38", False), (FRACR, "0.4737", False), (FRACR, "47.4%", False),
    (FRAC, "18/38", True), (FRAC, "0.4737", True), (FRAC, "47.4%", True),
    # the comment above _APPROX_BEFORE
    (NUM96, "approximately: 96", False), (NUM7X, "roughly x = 7", False), (NUM96, "almost exactly 96", False),
    (NUM96, "almost certainly 96", True), (NUM7X, "x ≈ 7", False), (NUM96, "96 liters or so", False),
    (NUM96, "96, approximately.", False), (NUM96, "96 liters, roughly two-thirds of the tank", True),
    (NUM96, "96 (roughly)", False), (NUM96, "96 (an estimate)", False), (NUM96, "96 (rounded)", False), (NUM96, "96 (≈)", False),
    (NUM96, "Approximately, the tank holds 96 liters", False), (FRAC, "≈ 9/19", False), (FRAC, "about 0.4737", False),
    (NUM96, "I think 96", True), (NUM96, "96?", True),
    # what the review of 2026-12-08 added to the docstring of rules 7 and 8 ...
    (NUM96, "96 liters - approximately", False), (NUM96, "96 [approx.]", False), (NUM96, "*about* 96", False),
    (FRAC, "≈ 0.4737 (exactly 9/19)", True), (FRACR, "≈ 0.4737 (exactly 9/19)", True), (NUM96, "≈ 96 (exactly 96)", True),
    (NUM96, "not approximately, exactly 96", True), (NUM96, "96 liters / approximately", True),
    (NUM96, "≈ 96 liters (after 96 minutes)", True), (NUM96, "96L approx.", False), (NUM96, "96, roughly speaking", False),
    (FRACR, "18/38, not 9/19", False), (FRACR, "18/38 = 9/19 = " * 75 + "9/19", False),
    (NUM96, "96 {approx.}", True), (NUM96, "96 ~", True),
    # ... and to the comment above _APPROX_BEFORE
    (NUM96, "96L or so", False), (NUM96, "96: roughly.", False),
    (NUM96, "96 _approx._", False), (NUM96, "≈ 96 (roughly 96 liters)", False), (NUM96, "≈ 96 (not exactly 96)", False),
]

# ---- REVIEW5 (2026-12-09, the fifth external review, finding 3.4): the REASON of a line that
# gives a value and a tolerance with the sign typed in ASCII. (test, final line, want_pass,
# wanted reason or None, note). No verdict moved with it - _tolerance_is_reason_only checks that
# on generated lines - so the table pins reasons, and the two passes that stay a KNOWN LIMIT.
NUM1 = {"id": "n1", "verify_type": "numeric", "expected": 1}
REVIEW5 = [
    (NUM96, "96 +/- 1", False, SEVERAL % "96 +/- 1", "the reviewer's probe: it failed with 'got 1.0 expected 96.0'"),
    (NUM96, "96 ± 1", False, SEVERAL % "96 ± 1", "the sign itself: the reason the ASCII spellings share (it always had it)"),
    (NUM96, "96 +- 1", False, SEVERAL % "96 +- 1", "the other ASCII spelling"),
    (NUM96, "96+/-1", False, SEVERAL % "96+/-1", "glued (it said 'got -1.0 expected 96.0')"),
    (NUM96, "96 + / - 1", False, SEVERAL % "96 + / - 1", "blanks inside the sign"),
    (NUM96, "x = 96 +/- 1", False, SEVERAL % "x = 96 +/- 1", "behind an unknown"),
    (NUM96, "96 +/- 1%", False, SEVERAL % "96 +/- 1%", "a tolerance in per cent"),
    (NUM96, "96 +/- 0", False, SEVERAL % "96 +/- 0", "a tolerance of nothing is still a second number"),
    (NUM96, "97 +/- 1", False, SEVERAL % "97 +/- 1", "a wrong value with a tolerance that would reach the right one"),
    (NUM96, "96 liters +/- 1", False, SEVERAL % "96 liters +/- 1", "with a unit in between it always failed for this reason"),
    (NUM96, "96 (+/- 1)", False, "several values (a second value in parentheses) in committed answer '96 (+/- 1)'", "in brackets: unchanged"),
    (FRAC, "9/19 +/- 0.01", False, SEVERAL % "9/19 +/- 0.01", "a fraction test (it said 'got 0.01 expected [9, 19]')"),
    (FRAC, "9/19 ± 0.01", False, SEVERAL % "9/19 ± 0.01", "the sign itself on a fraction test"),
    # one value with the sign in front of it: the "±" reading commits to that value, so the reason stays
    (NUM96, "+/- 96", True, None, "one value behind the sign: read as 96, as '± 96' is"),
    (NUM96, "+/-96", False, "got -96.0 expected 96.0", "KNOWN CAUTIOUS FAIL: glued, the hyphen is read as a minus sign ('±96' passes); the reason is unchanged"),
    # honest lines next to them keep verdict and reason
    (NUM96, "11 + 120 - 35 = 96", True, None, "an expression with its result"),
    (NUM96, "95 + 1", False, "an expression, not a value in committed answer '95 + 1'", "an expression left unevaluated: its own reason"),
    (NUM96, "87", False, "got 87.0 expected 96.0", "a wrong value without a sign: the reason it always had"),
    # KNOWN LIMIT: only the reason of a failing line was reworded. Which number the line is read as
    # is unchanged, so it still passes where that number is the expected one.
    (NUM1, "96 +/- 1", True, None, "KNOWN LIMIT: read as 1, the number behind the sign ('96 ± 1' fails for 1 as well)"),
    (NUM96, "1 +/- 96", True, None, "KNOWN LIMIT: the same, the other way round ('1 ± 96' fails)"),
    (NUM1, "96 ± 1", False, SEVERAL % "96 ± 1", "the sign itself fails whichever of its two numbers is expected"),
]


# ---- AUDIT1211 (2026-12-11, the external audit of commit 931675d, section 6.2). (claim, test,
# final line, want_pass, WAS on 931675d: "wrong" / "same", note). Judged against the current code;
# --audit1211 <copy> checks the WAS column (module docstring).
FRACM = {"id": "fm", "verify_type": "fraction", "expected": [-9, 19]}
HALF = {"id": "h", "verify_type": "fraction", "expected": [1, 2]}
HALFM = {"id": "hm", "verify_type": "fraction", "expected": [-1, 2]}
NUMM96 = {"id": "nm96", "verify_type": "numeric", "expected": -96}
NUMM87 = {"id": "nm87", "verify_type": "numeric", "expected": -87}
NUM05 = {"id": "n05", "verify_type": "numeric", "expected": 0.5}
NUM5 = {"id": "n5", "verify_type": "numeric", "expected": 5}
AUDIT1211 = [
    # r1: the sign in front of \frac was dropped: "-\frac{9}{19}" passed for 9/19 and failed for -9/19
    ("r1", FRAC, "-\\frac{9}{19}", False, "wrong", "a minus in front of \\frac is the sign of the value"),
    ("r1", FRACM, "-\\frac{9}{19}", True, "wrong", "... so the line is -9/19"),
    ("r1", FRAC, "$-\\frac{9}{19}$", False, "wrong", "in math mode"),
    ("r1", FRACM, "-\\dfrac{9}{19}", True, "wrong", "\\dfrac"),
    ("r1", FRAC, "x = -\\frac{9}{19}", False, "wrong", "behind an unknown"),
    ("r1", FRACR, "-\\frac{9}{19}", False, "wrong", "on a lowest-terms test"),
    ("r1", FRACM, "\\frac{-9}{19}", True, "same", "the sign in the numerator"),
    ("r1", FRACM, "-9/19", True, "same", "a slash fraction"),
    ("r1", FRAC, "1 -\\frac{10}{19} = \\frac{9}{19}", True, "same", "a subtraction with its result: the result is the value"),
    # r2: "-(96)" was read as 96
    ("r2", NUM96, "-(96)", False, "wrong", "a minus in front of a bracket is the sign of the value"),
    ("r2", NUMM96, "-(96)", True, "wrong", "... so the line is -96"),
    ("r2", NUM96, "x = -(96)", False, "wrong", "behind an unknown"),
    ("r2", NUM96, "(96)", True, "same", "a bracket alone"),
    ("r2", NUM96, "131 - (35) = 96", True, "same", "a subtraction with its result"),
    ("r2", NUM96, "- (96)", True, "same", "KNOWN LIMIT: with a blank behind it the minus is read as a dash, as in '- 96'"),
    # r3: ".5" was read as 5
    ("r3", NUM05, ".5", True, "wrong", "a decimal without its leading zero"),
    ("r3", NUM5, ".5", False, "wrong", "... is not 5"),
    ("r3", FRAC, ".4737", True, "wrong", "the rounding of 9/19 without its leading zero"),
    ("r3", NUM96, "96.", True, "same", "a full stop behind the value"),
    ("r3", NUM96, "...96", True, "same", "an ellipsis in front of it"),
    # r4: a box followed by a correction was read as the box (and the corrected value failed)
    ("r4", NUM87, "\\boxed{96}, no wait, 87", True, "wrong", "the correction stands, as on a line without a box (SELF_CORRECTION_STANDS)"),
    ("r4", NUM87, "\\boxed{96} (no wait, 87)", True, "wrong", "the correction in brackets"),
    ("r4", NUM96, "\\boxed{96}, no wait, 87", False, "same", "the boxed value is not the answer"),
    ("r4", NUM96, "\\boxed{96}, sorry for the detour", True, "same", "an apology is not a correction"),
    ("r4", NUM96, "\\boxed{96} or 87", False, "same", "a hedge stays a hedge"),
    # r4, the review of the fix (2026-12-12): only a correction that TAKES THE BOX BACK commits to the
    # value after it - nothing but that value behind the correction. Text there that says what the
    # other value was leaves two values on the line, as on 931675d. The first version of the fix
    # (f2f44d1) passed each of the next five lines for 87.
    ("r4", NUM87, "\\boxed{96} (wait, 87 was my first guess)", False, "same", "the bracket says what 87 was: two values"),
    ("r4", NUM87, "\\boxed{96}. Wait, 87 was the old figure", False, "same", "the old figure is no correction of the box"),
    ("r4", NUM87, "\\boxed{96} -- wait, I first got 87", False, "same", "behind a dash"),
    ("r4", NUM87, "\\boxed{96} (sorry, the previous draft said 87)", False, "same", "an apology for an earlier draft"),
    ("r4", NUM87, "\\boxed{96}\nWait, 87 was my first guess.", False, "same", "on the line below"),
    ("r4", NUM96, "\\boxed{96} (wait, 87 was my first guess)", False, "same", "... and for the boxed value: the line names two values"),
    ("r4", NUM87, "\\boxed{96}, no wait, it is 87.", True, "wrong", "a lead that states the corrected value anew"),
    ("r4", NUM87, "\\boxed{96}\nNo wait, it is 87.", True, "wrong", "the correction on the line below"),
    ("r4", NUMM87, "\\boxed{96}, no wait, -87", True, "wrong", "a negative corrected value"),
    ("r4", NUM87, "\\boxed{96} liters, no wait, 87", False, "same", "KNOWN CAUTIOUS FAIL: words between the box and the correction"),
    ("r4", NUM87, "\\boxed{96}, no wait, 87 liters", False, "same", "KNOWN CAUTIOUS FAIL: a word behind the corrected value"),
    # r4, a question behind the box (2026-12-12): a correction with a question mark behind it asks, it
    # does not take the box back - the line fails as several values, as on 931675d. d0de52e passed
    # the first three of these lines for 87.
    ("r4", NUM87, "\\boxed{96}, wait, 87?", False, "same", "a question mark behind the corrected value: a question, not a take-back"),
    ("r4", NUM87, "\\boxed{96} (no wait, 87)?", False, "same", "... behind the closing bracket"),
    ("r4", NUM87, "\\boxed{96}\nWait, 87?", False, "same", "... on the line below"),
    ("r4", NUM96, "\\boxed{96}, wait, 87?", False, "same", "... and the box does not pass either: the line names two values"),
    # r5: DISPUTED, kept: one spelling in lowest terms is enough (METHODOLOGY.md, the lowest-terms rule)
    ("r5", FRACR, "9/19, so 18/38", True, "same", "kept on purpose: the reduced fraction is stated, as in '18/38 = 9/19'"),
    # r6: an approximation mark in front of the fraction behind a decimal
    ("r6", FRACR, "0.4737 (approximately 9/19)", False, "wrong", "'approximately 9/19' does not state the reduced fraction"),
    ("r6", FRACR, "0.4737 (~9/19)", False, "wrong", "the tilde"),
    ("r6", FRACR, "0.4737 (about 9/19)", False, "wrong", "'about'"),
    ("r6", FRACR, "\u2248 0.4737 (exactly 9/19)", True, "same", "the documented form: the bracket states the value"),
    ("r6", FRACR, "9/19 \u2248 0.4737", True, "same", "the fraction first"),
    ("r6", FRAC, "0.4737 (approximately 9/19)", True, "same", "a test that does not ask for lowest terms: the rounding is the value"),
    # r7: a negative value was rounded toward zero, so "-0.499" counted as a rounding of -1/2
    ("r7", HALFM, "-1/2 or -0.499", False, "wrong", "-0.499 is not -1/2 rounded (it would be -0.500)"),
    ("r7", HALF, "1/2 or 0.499", False, "same", "the positive twin always failed"),
    ("r7", HALFM, "-1/2 = -0.5", True, "same", "an honest rounding"),
    ("r7", FRACM, "-9/19 = -0.474", True, "same", "rounded"),
    ("r7", FRACM, "-9/19 = -0.473", True, "same", "truncated (as for 9/19 = 0.473)"),
    # r8: a word of approximation in front of an assignment was not seen
    ("r8", NUM7X, "about x = 7", False, "wrong", "an approximate value"),
    ("r8", NUM7X, "nearly x: 7", False, "wrong", "with a colon"),
    ("r8", NUM7X, "close to x = 7", False, "wrong", "'close to'"),
    ("r8", NUM7X, "approximately x = 7", False, "same", "it always failed"),
    ("r8", NUM7X, "x = 7", True, "same", "the plain assignment"),
]


def _audit1211_row_checks():
    """[(name, ok)]: a row the scoring cannot read makes score_cell_cli report the cell, not crash
    and not score it (scoring.record_problem; external audit of 2026-12-11, 6.3). On 931675d each of
    these raised (AttributeError) or scored a guess."""
    out = []
    good = dict(DONE, model="m", test_id="n96", response="Final answer: 96")
    for what, row in (("meta is a text", dict(good, meta="oops")),
                      ("meta.retrunc is the text 'false'", dict(good, meta=dict(DONE["meta"], retrunc="false"))),
                      ("eval_count is true", dict(good, eval_count=True))):
        try:
            cell, problem = grader_reason.score_cell_cli(NUM96, [row])
            ok = cell is None and isinstance(problem, str) and problem.startswith("a row of this cell cannot be read: ")
            seen = problem
        except Exception as e:
            ok, seen = False, "%s: %s" % (type(e).__name__, e)
        out.append(("score_cell_cli: %s - the cell is reported, not scored (got %r)" % (what, seen), ok))
    return out


def _code_dir_checks():
    """[(name, ok)]: the two command-line tools of the reasoning and text tables (external audit of
    2026-12-11). --code-dir of per_cell.py and score_tags.py replaces the graders and the test files
    only; a code dir whose scoring.py (master_table.py, response_norm.py) differs from the one the
    tool runs with is refused, not graded half with each (6.4.a). per_cell.py refuses a sampled
    file, and its legend no longer promises a fraction for one (6.4.b). Both refuse a row that
    scoring.record_problem names (6.3). Run against the tools of the code under test; on 931675d
    each check fails."""
    import shutil
    import subprocess
    out = []
    root = tempfile.mkdtemp(prefix="st_codedir_")
    try:
        same, other = os.path.join(root, "same"), os.path.join(root, "other")
        for d in (same, other):
            os.mkdir(d)
            for name in ("grader_reason.py", "scoring.py", "response_norm.py"):
                shutil.copyfile(os.path.join(CODE, name), os.path.join(d, name))
        with open(os.path.join(other, "scoring.py"), "a", encoding="utf-8") as f:
            f.write("\n# a later version of the scoring\n")
        try:
            sys.path.insert(0, CODE)
            import score_tags
            problem_same, problem_other = score_tags.code_dir_problem(same), score_tags.code_dir_problem(other)
            ok = problem_same is None and isinstance(problem_other, str) and "scoring.py" in problem_other
            seen = "%r / %r" % (problem_same, (problem_other or "")[:80])
        except Exception as e:
            ok, seen = False, "%s: %s" % (type(e).__name__, e)
        finally:
            sys.path.remove(CODE)
        out.append(("score_tags.code_dir_problem: an identical scoring.py passes, a different one is named (%s)" % seen, ok))
        tests, rows = os.path.join(root, "tests.json"), os.path.join(root, "results.jsonl")
        with open(tests, "w", encoding="utf-8") as f:
            json.dump({"tests": [NUM96]}, f)
        with open(rows, "w", encoding="utf-8") as f:
            f.write(json.dumps(dict(DONE, model="m", test_id=NUM96["id"], response="Final answer: 96")) + "\n")
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        for tool, args in (("per_cell.py", [tests, rows]), ("score_tags.py", ["m", "--data-dir", root])):
            seen = []
            for d in (other, same):
                p = subprocess.run([sys.executable, "-B", os.path.join(CODE, tool)] + args + ["--code-dir", d],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=300)
                said = p.stderr + p.stdout
                seen.append((p.returncode, said))
            (rc_other, said_other), (_rc_same, said_same) = seen
            ok = (rc_other != 0 and "FAILED:" in said_other and "scoring.py" in said_other
                  and "FAILED: --code-dir" not in said_same)
            out.append(("%s --code-dir: a different scoring.py is refused, the same one is not (exit %d: %s)" % (
                tool, rc_other, said_other.strip().splitlines()[-1][:120] if said_other.strip() else ""), ok))
        # 6.4.b: per_cell.py refuses a file of sampled rows (master_table.load_rows) - and its legend no
        # longer promises a fraction "0.67" for such a cell, which no file could ever show
        sampled = os.path.join(root, "sampled.jsonl")
        with open(sampled, "w", encoding="utf-8") as f:
            for k in (0, 1, 2):
                f.write(json.dumps(dict(DONE, model="m", test_id=NUM96["id"], sample=k, response="Final answer: 96")) + "\n")
        p = subprocess.run([sys.executable, "-B", os.path.join(CODE, "per_cell.py"), tests, sampled],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=300)
        with open(os.path.join(CODE, "per_cell.py"), encoding="utf-8") as f:
            legend = f.read()
        ok = (p.returncode != 0 and "several indexed samples" not in legend
              and not re.search(r"\bt\d\d:\d*\.\d", legend.split('"""')[1]))     # no "t05:0.67" in the usage text
        out.append(("per_cell.py: a sampled file is refused (exit %d) and the legend promises no fraction for it" % p.returncode, ok))
        # 6.3 on the path of the published tables: per_cell.py and score_tags.py read the rows through
        # master_table.load_rows, which let a meta.retrunc "false" through - the row counted as a retry
        # and its cell vanished without a word. Both tools now refuse such a row by name.
        bad = os.path.join(root, "results_reason3.jsonl")
        with open(bad, "w", encoding="utf-8") as f:
            f.write(json.dumps(dict(DONE, model="m", test_id=NUM96["id"], response="Final answer: 96",
                                    meta=dict(DONE["meta"], retrunc="false"))) + "\n")
        shutil.copyfile(tests, os.path.join(root, "tests_reason3.json"))
        with open(os.path.join(root, "tests_text.json"), "w", encoding="utf-8") as f:
            json.dump({"tests": []}, f)                 # score_tags.py reads the text suite first
        open(os.path.join(root, "results_text.jsonl"), "w").close()
        for tool, args in (("per_cell.py", [tests, bad]), ("score_tags.py", ["m", "--data-dir", root])):
            p = subprocess.run([sys.executable, "-B", os.path.join(CODE, tool)] + args,
                               capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=300)
            said = p.stderr + p.stdout
            ok = p.returncode != 0 and "FAILED:" in said and "meta.retrunc" in said
            out.append(("%s: a row with meta.retrunc 'false' is refused by name (exit %d: %s)" % (
                tool, p.returncode, said.strip().splitlines()[-1][:120] if said.strip() else ""), ok))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return out


def _linear_harness_checks():
    """[(name, ok)]: the cost check itself, with a fake grader and a fake clock (external audit of
    2026-12-11, 6.5). A linear grader that takes 1.5 s of CPU at 512,000 characters - a busy host -
    passes: the step limit grows with the size. A quadratic one stops before 1 MB is ever graded."""
    out = []
    for what, cost, want, stop_before_mb in (("linear, 1.5 s at 512,000 characters", lambda n: 1.5 * n / 512000, True, False),
                                              ("quadratic, 1 s at 64,000 characters", lambda n: (n / 64000.0) ** 2, False, True)):
        clock, sizes = [0.0], []

        def fake_grade(test, text, row, cost=cost):
            sizes.append(len(text))
            clock[0] += cost(len(text))
            return False, "fake"
        try:
            ok, detail = _linear(lambda n: "x" * n, DONE, (NUM7,), grade=fake_grade, clock=lambda: clock[0])
            good = ok == want and ((max(sizes) < SIZES[-1]) if stop_before_mb else True)
        except TypeError as e:                     # a copy whose _linear takes neither
            good, detail = False, "%s: %s" % (type(e).__name__, e)
        out.append(("the cost check, %s: %s - %s" % (what, "passes" if want else "fails before 1 MB", detail), good))
    return out


def _tolerance_is_reason_only():
    """(ok, detail): the rewording of finding 3.4 moves no verdict. Lines built from a value, a
    sign and a tolerance in many spellings are graded with the grader as it is and with its list
    of ASCII tolerance signs emptied (which is the grader of before the rewording): every verdict
    is the same, a reason differs only on a line that fails and holds an ASCII tolerance sign, and
    at least one reason does differ."""
    signs = ["+/-", "+-", "+ / -", "±", "-/+", "\\pm", "+", "-", "/", "or", ","]
    heads = ["", "x = ", "The tank holds ", "about ", "\\boxed{", "("]
    lines = []
    for a in ("96", "1", "97", "9/19", "0.01", "0"):
        for b in ("1", "96", "0", "0.01", "9/19"):
            for s in signs:
                for h in heads:
                    tail = "}" if h.endswith("{") else ")" if h == "(" else ""
                    for sp in (" ", ""):
                        lines.append(h + a + sp + s + sp + b + tail)
                        lines.append(h + a + " liters" + sp + s + sp + b + " liters" + tail)
                lines.append(s + " " + a)
                lines.append(a + " " + s + " " + b + " = " + a)
                lines.append(a + "\nNo wait, " + b + " " + s + " " + a)
    tests = (NUM96, NUM1, NUM7X, FRAC, FRACR)
    now = [grade_one(t, "Final answer: " + l) for t in tests for l in lines]
    kept = grader_reason._PM_ASCII
    grader_reason._PM_ASCII = re.compile(r"(?!)")
    try:
        was = [grade_one(t, "Final answer: " + l) for t in tests for l in lines]
    finally:
        grader_reason._PM_ASCII = kept
    asked = [(t, l) for t in tests for l in lines]
    verdicts = [q for q, w, n in zip(asked, was, now) if bool(w[0]) != bool(n[0])]
    reworded = [q for q, w, n in zip(asked, was, now) if w[1] != n[1]]
    strays = [q for q, w, n in zip(asked, was, now) if w[1] != n[1] and (n[0] or not kept.search(q[1]))]
    ok = not verdicts and not strays and bool(reworded)
    return ok, "%d lines x %d tests: %d verdicts differ, %d reasons reworded, %d of them on a line that passes or holds no ASCII tolerance sign%s" % (
        len(lines), len(tests), len(verdicts), len(reworded), len(strays),
        "" if ok else " - e.g. %r" % ((verdicts or strays or [("no reason was reworded at all", "")])[0][1],))


def _cut_position_checks():
    """Audit #9.3: a generation that ran into the token cap could as well have been cut a few
    tokens earlier or later. Grade every prefix across the last two rounds of a loop: the verdict
    must be the same at each cut. (number of checks, failures)"""
    loops = [
        (JOB, ORION_HEAD, ORION_LOOP, False, "deliberation loop that contains its final-answer line"),
        (WORD, FARA4_HEAD, FARA4_LOOP, True, "settled: final line repeated, a restatement in between"),
        (NUM7, "x = 7\n", "Final answer: 7\n", True, "the final line and nothing else"),
        (NUM7, "", "Final answer: 5\nFinal answer: 7\n", False, "two answers in turn"),
        (NUM659, "", EIKOS_BLOCK, True, "complete response replayed verbatim"),
        (NUM961, "Let me compute 27^176 mod 1000.\n", "So I will write:\nFinal answer: 961\nDone.\n(checking the format once more)\n", False,
         "planning loop: the line is quoted as what will be written"),
        # The real Fara1.5-4B t10 row, reasoning tags and all: here response_norm takes part (it
        # hands over what follows the last </think>, or everything when nothing follows). Which
        # verdict comes out is that module's business too, so only the property is pinned (None):
        # the same verdict at every cut. Pre-fix the grader passed the cuts right behind a tag.
        (WORD, FARA4_HEAD.replace("</answer>", "</think>"), FARA4_LOOP.replace("</answer>", "</think>"), None,
         "loop of final line + closing reasoning tag, through response_norm"),
    ]
    bad = []
    for test, head, block, want, note in loops:
        text = head + block * 12
        seen = {}
        for cut in range(len(text) - 2 * len(block), len(text) + 1):
            resp = text[:cut]
            ok = bool(grade_one(test, resp, dict(CUT, response=resp))[0])
            seen.setdefault(ok, cut)
        if len(seen) != 1 or (want is not None and want not in seen):
            other = min(seen.values()) if len(seen) > 1 else -1
            bad.append("%s - wanted %s at every cut, got %s (e.g. a differing verdict at cut %d: %r)" % (
                note, "the same verdict" if want is None else "PASS" if want else "FAIL",
                " and ".join("PASS" if k else "FAIL" for k in sorted(seen)), other, text[:max(other, 0)][-60:]))
    return len(loops), bad


def _direct_checks():
    bad = []
    for text, truncated, want_ans, want_how in DIRECT:
        got = grader_reason.committed_answer(text, truncated)
        if got != (want_ans, want_how):
            bad.append("committed_answer(%r, truncated=%s): wanted %r, got %r" % ((text or "")[-50:], truncated, (want_ans, want_how), got))
    return len(DIRECT), bad


def _run_main(tests, rows):
    """(exit code, output lines) of `grader_reason.py tests.json results.jsonl`, run in-process on
    two files in a temporary directory of its own."""
    with tempfile.TemporaryDirectory() as d:
        tp, rp = os.path.join(d, "tests.json"), os.path.join(d, "results.jsonl")
        with open(tp, "w", encoding="utf-8") as f:
            json.dump({"tests": list(tests.values())}, f)
        with open(rp, "w", encoding="utf-8") as f:
            f.write("".join(json.dumps(r) + "\n" for r in rows))
        argv, buf = sys.argv, io.StringIO()
        sys.argv = ["grader_reason.py", tp, rp]
        try:
            with contextlib.redirect_stdout(buf):
                code = grader_reason.main()
        finally:
            sys.argv = argv
    return code, buf.getvalue().splitlines()


def _names_only_take_away():
    """The property behind the first finding of the review of 2026-12-07: `subject` / `other_subjects`
    may take an answer away ("Ben is the chef"), they never excuse anything - so no line may PASS on
    a test that names its subject and FAIL on the same test without the names. Checked on 4,500
    lines of random words, names, labels and marks (a fixed seed), 1,500 for each of the three
    tests. (As the review found the files, the names set the labels of the others aside, and nine
    of these lines passed that fail without the names - "chef : Ben a is nurse ; ; Dia" as chef
    for Ada.) -> (name, ok)"""
    import random
    rnd = random.Random(20261207)
    soups = ((JOBS, "Ada Ben Coe Dia chef nurse pilot actor is the a not and or , ; . : ( ) / - 's job since so".split()),
             (KKS, "Fi Ari Cy El Bo knight knave is a the not and or , ; . : ( ) / - 's type since so".split()),
             (WORDS, "dog cat bird fish Brit Dane Swede Finn keeps the a not and or , ; . : ( ) / - 's pet since so".split()))
    bad = []
    for test, words in soups:
        bare = {k: v for k, v in test.items() if k not in ("subject", "other_subjects")}
        for _ in range(1500):
            line = " ".join(rnd.choice(words) for _ in range(rnd.randint(1, 9)))
            if grade_one(test, FA(line))[0] and not grade_one(bare, FA(line))[0]:
                bad.append(line)
    return ("of 4,500 random lines of names, labels and marks none passes on a test that names its subject and fails on the same "
            "test without the names%s" % ("" if not bad else " - %d do, e.g. %r" % (len(bad), bad[0])), not bad)


def _switch_checks():
    """SELF_CORRECTION_STANDS, the owner's switch, in its other position: a self-correction on the
    committed line then fails the line whichever value is expected. One check: [(name, ok)]."""
    out = []
    keep = getattr(grader_reason, "SELF_CORRECTION_STANDS", None)
    grader_reason.SELF_CORRECTION_STANDS = False
    try:
        for test, resp, want in ((NUM96, "Final answer: 96, no wait, 87", False), (NUM87, "Final answer: 96, no wait, 87", False),
                                 (NUM96, "Final answer: 87 - no wait, 96", False), (NUM96, "Final answer: 96. Wait, 87.", False),
                                 (KK, "Final answer: knave, no wait, knight", False), (KNAVE, "Final answer: knave, no wait, knight", False),
                                 # ... in brackets and on the line below the final line as well
                                 (NUM96, "Final answer: 96 (no wait, 87)", False), (NUM87, "Final answer: 96 (no wait, 87)", False),
                                 (NUM96, "Final answer: 96\nNo wait, it is 87.", False), (NUM87, "Final answer: 96\nNo wait, it is 87.", False),
                                 (KK, "Final answer: knight\nActually, Fi is a knave.", False), (KNAVE, "Final answer: knight\nActually, Fi is a knave.", False),
                                 (NUM96, "Final answer: 96\nRationale: 11 + 120 - 35 = 96", True), (NUM96, "Final answer: 96 (sorry for the long derivation)", True),
                                 (NUM96, "Final answer: actually 96", True), (NUM96, "Final answer: 96, sorry for the long derivation", True)):
            ok, why = grade_one(test, resp)
            if bool(ok) != want:
                out.append("wanted %s for %r expecting %s, got %s (%s)"
                           % ("PASS" if want else "FAIL", resp, test.get("expected", test.get("expected_label")), ok, why))
    finally:
        if keep is None:
            del grader_reason.SELF_CORRECTION_STANDS
        else:
            grader_reason.SELF_CORRECTION_STANDS = keep
    return [("SELF_CORRECTION_STANDS = False: a self-correction fails the line whichever value is expected, and a line "
             "without one is read as ever%s" % ("" if not out else " - " + "; ".join(out)), not out)]


def _cli_checks():
    """The CLI aggregates through scoring.score_cell and keeps its line format.
    (number of checks, failures)"""
    bad = []
    checks = [0]
    tests = {"n7": NUM7, "kk": KK}
    def row(model, tid, resp, tier="reason3", ev=500, tok=40.0, **kw):
        r = {"model": model, "test_id": tid, "tier": tier, "ok_http": True, "response": resp,
             "eval_count": ev, "tok_s": tok, "meta": {"num_predict": 20000 if tier == "reason3" else 45056}}
        r.update(kw)
        return r
    rows = [
        # A: base attempt cut off, retry with the big budget passes -> NOT a pass: only the base attempt is scored
        row("A", "n7", "x = 7 maybe, let me recheck 2x + 5y", ev=20000, tok=10.0),
        row("A", "n7", "Final answer: 7", tier="reason3_big", tok=99.0),
        row("A", "kk", "Final answer: knight", tok=30.0),
        # B: plain pass
        row("B", "n7", "Final answer: 7", tok=50.0),
        # C: two base rows without a sample index - only the first counts (no second draw)
        row("C", "n7", "Final answer: 8"),
        row("C", "n7", "Final answer: 7"),
        # D: a stand failure is not an attempt; the real answer after it counts
        row("D", "n7", "ERROR: timeout", ok_http=False, ev=0, tok=0),
        row("D", "n7", "Final answer: 7", tok=20.0),
        # E: retry row only - the base test never ran, the cell does not exist
        row("E", "n7", "Final answer: 7", tier="reason3_big"),
        # F: a cell of several samples: the cell is worth its pass FRACTION, 2 of 3
        row("F", "n7", "Final answer: 7", sample=1),
        row("F", "n7", "Final answer: 8", sample=2),
        row("F", "n7", "Final answer: 7", sample=3),
        row("F", "kk", "Final answer: knight"),
        # G: one pass in three samples - a failed cell that still contributes a third
        row("G", "n7", "Final answer: 8", sample=1),
        row("G", "n7", "Final answer: 7", sample=2),
        row("G", "n7", "Final answer: 9", sample=3),
    ]
    rows += [
        # H: three samples with three speeds and three token counts. The first sample that PASSES is the
        # fastest one (90 tok/s, 100 tokens): the cell's speed is the median over all three (20), not 90
        row("H", "n7", "Final answer: 7", sample=1, tok=90.0, ev=100),
        row("H", "n7", "Final answer: 8", sample=2, tok=10.0, ev=900),
        row("H", "n7", "Final answer: 7", sample=3, tok=20.0, ev=300),
    ]
    got = {m: (npass, ntests, avg, fails) for m, npass, ntests, avg, fails in grader_reason.score_models(tests, rows)}
    def expect(cond, what, integ=False, r3=False):
        checks[0] += 1
        if integ:
            INTEG_EXTRA.append(("CLI: " + what, bool(cond)))      # judged by run(): must fail on the --post copy
        elif r3:
            ROUND3_EXTRA.append(("CLI: " + what, bool(cond)))     # judged by run(): must fail on the --round3 copy
        elif not cond:
            bad.append(what)
    expect(got["G"][3] and got["G"][3][0][1] == "1/3 samples passed; got 8.0 expected 7.0",
           "G: a failed multi-sample cell shows the reason of a sample that FAILED (it showed the passing one's: "
           "'got 7.0 expected 7.0'), got %r" % (got["G"][3],), integ=True)
    expect(got["A"][0] == 1 and got["A"][1] == 2, "A: retry pass must not be scored, got %r" % (got["A"],))
    expect(got["A"][3] and got["A"][3][0][0] == "n7" and "unfinished" in got["A"][3][0][1] and "retry PASS" in got["A"][3][0][1],
           "A: failed cell should report 'unfinished' and the retry verdict, got %r" % (got["A"][3],))
    expect(abs(got["A"][2] - 20.0) < 1e-9, "A: avg tok/s must come from the scored rows (10, 30), got %r" % (got["A"][2],))
    expect(got["B"][0] == 1, "B: %r" % (got["B"],))
    expect(got["C"][0] == 0, "C: a second base row is a second draw, got %r" % (got["C"],))
    expect(got["D"][0] == 1, "D: transport failure then a real answer, got %r" % (got["D"],))
    expect(got["E"][0] == 0 and not got["E"][3], "E: retry-only cell must be absent, got %r" % (got["E"],))
    expect(abs(got["F"][0] - (2 / 3 + 1)) < 1e-9,
           "F: a 2-of-3 cell counts 2/3 (as in master_table.py), not 1; got %r" % (got["F"],))
    expect(got["F"][3] == [("n7", "2/3 samples passed; got 8.0 expected 7.0")],
           "F: a cell that lost one sample of three is LISTED - it adds less than 1 to the score - with the reason of "
           "the lost sample (it was left out of the list at one half and above), got %r" % (got["F"][3],), r3=True)
    expect(abs(got["H"][2] - 20.0) < 1e-9,
           "H: the speed of a cell of several samples is the MEDIAN over all of them, 20 (it was the first passing "
           "sample's, 90), got %r" % (got["H"][2],), r3=True)
    try:
        cell, problem = grader_reason.score_cell_cli(NUM7, [r for r in rows if r["model"] == "H"])
        numbers = (cell["tok_s"], cell["eval_count"], cell["lost_reason"], problem)
    except Exception as e:
        numbers = "%s: %s" % (type(e).__name__, e)
    expect(numbers == (20.0, 300, "got 8.0 expected 7.0", None),
           "H: score_cell_cli gives the median speed and the median token count of ALL scored samples and the reason of "
           "the lost one, got %r" % (numbers,), r3=True)
    # a cell that holds a row without a sample index next to rows with one cannot be scored: an
    # error line and exit code 1, not a traceback (and not a silent choice between the two layouts)
    mixed = [row("I", "n7", "Final answer: 7"), row("I", "n7", "Final answer: 7", sample=1), row("I", "kk", "Final answer: knight")]
    try:
        (m, score, _, _, fails), = grader_reason.score_models(tests, mixed)
        seen = (score, [(tid, str(why)[:11]) for tid, why in fails])
    except Exception as e:
        seen = "%s: %s" % (type(e).__name__, str(e)[:60])
    expect(seen == (1.0, [("n7", "NOT SCORED:")]),
           "I: a cell that mixes rows with and without a sample index is reported as not scored and is in no sum "
           "(it raised scoring.MixedSamplesError), got %r" % (seen,), r3=True)
    for name, some, want_code, want_lines in (
            ("a results file with such a cell", mixed, 1, [grader_reason.format_model_line("I", 1, 2, 40.0), "    ERROR n7: NOT SCORED: "]),
            ("the file with the sampled cells", [r for r in rows if r["model"] in ("F", "H")], 0,
             [grader_reason.format_model_line("F", 2 / 3 + 1, 2, 40.0), "    FAIL n7: 2/3 samples passed; got 8.0 expected 7.0",
              grader_reason.format_model_line("H", 2 / 3, 2, 20.0), "    FAIL n7: 2/3 samples passed; got 8.0 expected 7.0"])):
        try:
            code, lines = _run_main(tests, some)
            good = code == want_code and len(lines) == len(want_lines) and all(a.startswith(b) for a, b in zip(lines, want_lines))
        except Exception as e:
            code, lines, good = "%s: %s" % (type(e).__name__, str(e)[:60]), [], False
        expect(good, "main() on %s: exit code %r and the lines %r; got %r, %r" % (name, want_code, want_lines, code, lines), r3=True)
    # an annulled test (shared contract 4 of round 3) is graded and shown, and counted nowhere:
    # not in the score, not in the number of tests, not in the speed
    annul = {"n7": NUM7, "kk": dict(KK, annulled={"date": "2026-12-06", "reason": "a probe of the selftest"})}
    for name, kk_resp, kk_text in (("lost", "Final answer: knave", "got 'knave' expected 'knight'"), ("passed", "Final answer: knight", "pass")):
        some = [row("J", "n7", "Final answer: 7", tok=50.0), row("J", "kk", kk_resp, tok=10.0)]
        try:
            seen = grader_reason.score_models(annul, some)
            code, lines = _run_main(annul, some)
        except Exception as e:
            seen, code, lines = "%s: %s" % (type(e).__name__, str(e)[:60]), None, []
        expect(seen == [("J", 1.0, 1, 50.0, [("kk", "ANNULLED: " + kk_text)])] and code == 0
               and lines == [grader_reason.format_model_line("J", 1, 1, 50.0), "    ANNULLED kk: %s - in no sum" % kk_text],
               "J: the cell of an annulled test that %s is listed as annulled and is in neither the score, the number of tests "
               "nor the speed (the field was not read); got %r, exit code %r, lines %r" % (name, seen, code, lines), r3=True)
    # the documented object annuls; an absent field, null and false do not; every other value is an error
    annul_forms = [({"annulled": {"date": "2026-12-06", "reason": "r"}}, True), ({"annulled": {"reason": "r"}}, True),
                   ({}, False), ({"annulled": None}, False), ({"annulled": False}, False)] + \
                  [({"annulled": v}, "error") for v in ({}, True, "why", "false", "", 0, 1, [], {"date": "d"}, {"reason": ""}, {"reason": "r", "date": 5})]

    def reading(fn, error):
        out = []
        for t, _ in annul_forms:
            try:
                out.append(bool(fn(t)))
            except error:
                out.append("error")
        return out
    try:
        forms = reading(grader_reason.is_annulled, grader_reason.DefinitionError)
    except Exception as e:
        forms = "%s: %s" % (type(e).__name__, e)
    expect(forms == [want for _, want in annul_forms],
           "is_annulled: the documented object annuls, an absent field / null / false do not, anything else raises DefinitionError; got %r" % (forms,), r3=True)
    # Only against the code next to this file. NEVER import master_table from an older copy: the
    # pre-audit one (_backup_pre_audit_20261205) is a script without a __main__ guard - importing
    # it grades the corpus in the current directory with the pre-audit grader and writes
    # master_matrix.csv there (found the hard way on 2026-12-07, in selftest_text.py --old).
    mt_path = os.path.join(HERE, "master_table.py")
    if CODE != HERE:
        theirs = "not compared when the selftest runs against an older copy"
    elif not os.path.isfile(mt_path) or "__main__" not in open(mt_path, encoding="utf-8").read():
        theirs = "master_table.py is missing or has no __main__ guard: not imported"
    else:
        try:
            import master_table as MT
            if os.path.abspath(MT.__file__) != os.path.abspath(mt_path):
                theirs = "master_table was imported from %s, not from the directory of this file" % MT.__file__
            else:
                theirs = reading(lambda t: MT.annulment(t) is not None, MT.DefinitionError)
        except Exception as e:
            theirs = "%s: %s" % (type(e).__name__, e)
    if CODE == HERE:
        expect(forms == theirs, "is_annulled reads every one of those forms as master_table.annulment() does (the function the published "
                                "table uses); grader_reason %r, master_table %r" % (forms, theirs))
    try:
        code, lines = _run_main({"n7": NUM7, "kk": dict(KK, annulled=True)}, [row("K", "n7", "Final answer: 7")])
    except Exception as e:
        code, lines = "%s: %s" % (type(e).__name__, str(e)[:60]), []
    expect(code == 2 and len(lines) == 1 and lines[0].startswith("ERROR: test 'kk': its \"annulled\" field is true."),
           "an 'annulled' field that is not in the documented form stops the command line: a message, exit code 2, nothing scored; "
           "got exit code %r, lines %r" % (code, lines), r3=True)
    expect(abs(got["G"][0] - 1 / 3) < 1e-9 and got["G"][3] and got["G"][3][0][1].startswith("1/3 samples passed"),
           "G: a 1-of-3 cell counts 1/3 and is listed as failed, got %r" % (got["G"],))
    expect(list(got) == ["A", "B", "C", "D", "E", "F", "G", "H"], "models sorted, got %r" % (list(got),))
    only = grader_reason.score_models(tests, rows, "B")
    expect([m for m, *_ in only] == ["B"], "model filter")
    line = grader_reason.format_model_line("hf.co/x/Model-27B-GGUF:Q4_K_M", 9, 10, 41.26)
    expect(line == "%-44s %2d/%d  avg %.1f tok/s" % ("hf.co/x/Model-27B-GGUF:Q4_K_M", 9, 10, 41.26), "line format changed: %r" % line)
    expect(re.match(r"^\S+\s+9/10\s+avg 41\.3 tok/s$", line) is not None, "line format changed: %r" % line)
    # whole scores print exactly as the old "%2d" did, also when they arrive as a float sum
    expect(grader_reason.format_model_line("m", 1 / 3 + 1 / 3 + 1 / 3 + 8, 10, 5.0) == "%-44s %2d/%d  avg %.1f tok/s" % ("m", 9, 10, 5.0),
           "a whole score must print as an integer")
    frac_line = grader_reason.format_model_line("m", 2 / 3 + 1, 2, 40.0)
    expect(re.match(r"^m\s+1\.67/2\s+avg 40\.0 tok/s$", frac_line) is not None, "fractional score line: %r" % frac_line)
    return checks[0], bad


# ---- COST: grading is linear in the length of the response --------------------------------------
# One pattern repeated up to 1 MB - what a runaway generation looks like - graded in CPU time (the
# machine is shared; wall-clock would measure the neighbours). The sizes double from 1,000 characters
# and a check stops at the first size that is already too slow, so the quadratic code this
# replaces fails within seconds instead of running for minutes.
SIZES = tuple(1000 * 2 ** k for k in range(10)) + (1000000,)     # 1,000 ... 512,000, then 1 MB
STEP_LIMIT = 1.0      # CPU seconds one grade_one call may take at a size below 1 MB before the check gives up -
                      # or the share of FINAL_LIMIT the size stands for, if that is more (see _linear)
FINAL_LIMIT = 10.0    # CPU seconds one grade_one call may take at 1 MB (measured 2026-12-06: 0.02 - 1.0 s;
                      # on 2026-12-11, with the host busy, up to 1.2 s at 1 MB and 0.6 s at 512,000)
SLOWEST = [0.0, ""]
INTEG_EXTRA = []      # (name, ok) of [integ] checks that are not rows of the INTEG table
ROUND3_EXTRA = []     # (name, ok) of [round3] checks that are not rows of the ROUND3 table


def _flood(unit):
    return lambda n: unit * (n // len(unit))


# (POST, WAS, what, text of n characters, row) - "wrong" = too slow on that older copy
COST = [
    ("wrong", "same", "'Final answer:' heading lines, nothing else", _flood("Final answer:\n"), DONE),
    ("wrong", "same", "a committed line of nested brackets", lambda n: "Final answer: " + "(" * (n // 2) + "7" + ")" * (n // 2), DONE),
    ("wrong", "same", "a committed line: 'mod', a megabyte of blanks, no number", lambda n: "Final answer: 27 mod" + " " * n + "x", DONE),
    ("wrong", "same", "'<think>' repeated, never closed (the normaliser)", _flood("<think>"), DONE),
    ("wrong", "same", "the same, cut at the token cap", _flood("<think>"), CUT),
    ("same", "same", "'Final answer: 7' lines, cut at the token cap", _flood("Final answer: 7\n"), CUT),
    ("same", "same", "blank lines", _flood("\n"), DONE),
    ("same", "same", "'x = 1, ' repeated on one line", _flood("x = 1, "), DONE),
    # the review of 2026-12-06: the heading form of the marker gave back its run of blanks one by one
    # (a regression of the integration pass: the copy before it takes no time here) ...
    ("same", "wrong", "'Final answer', a megabyte of blanks, more text on the line", lambda n: "Final answer" + " " * n + "x", DONE),
    ("same", "wrong", "the same with tabs", lambda n: "Final answer" + "\t" * n + "x", DONE),
    ("same", "wrong", "lines of 'Final answer', 1,000 blanks and more text", _flood("Final answer" + " " * 1000 + "x\n"), DONE),
    # ... and the line below many headings was tested for the placeholder once per heading
    ("wrong", "wrong", "'Final answer:' headings above one line that opens with half a megabyte of blanks",
     lambda n: "Final answer:\n" * (n // 28) + " " * (n // 2) + "x", DONE),
    ("same", "same", "'Final answer' headings without a colon above the same line",
     lambda n: "Final answer\n" * (n // 26) + " " * (n // 2) + "x", DONE),
]
if not POST:
    # Not run against the old copy: it copied the rest of the line out once per marker, which for
    # 1 MB is tens of gigabytes. The check on 2,000 markers below covers that copy instead.
    COST.append(("same", "same", "one line holding 70,000 'Final answer:' markers", _flood("Final answer: "), DONE))
# Shapes that exercise what rule 6 added (2026-12-06, third report): a committed line a megabyte
# long that names many values, corrections, labels, names, boxes. "n/a": not judged against the
# copies of before that round, which have none of this code (the snapshot of before it passes them).
R3_TESTS = (NUM7X, FRAC, KKS, JOBS, WORDS)
if not (POST or PRE):
    COST += [
        ("n/a", "n/a", "a committed line of a megabyte of different numbers", lambda n: "Final answer: " + ", ".join(map(str, range(n // 7))), DONE, R3_TESTS),
        ("n/a", "n/a", "'x = 1, y = 2, ' repeated on one line", _flood("x = 1, y = 2, "), DONE, R3_TESTS),
        ("n/a", "n/a", "a value, then ', no wait' repeated with no value behind it", lambda n: "Final answer: 96" + ", no wait" * (n // 9), DONE, R3_TESTS),
        ("n/a", "n/a", "'96, no wait, 87. ' repeated on one line", _flood("96, no wait, 87. "), DONE, R3_TESTS),
        ("n/a", "n/a", "a value, then '(or 8) ' repeated", lambda n: "Final answer: 7 " + "(or 8) " * (n // 7), DONE, R3_TESTS),
        ("n/a", "n/a", "'knight, knave, ' repeated on one line", _flood("knight, knave, "), DONE, R3_TESTS),
        ("n/a", "n/a", "'Fi is a knight since Bo is a knave ' repeated (no clause marks)", _flood("Fi is a knight since Bo is a knave "), DONE, R3_TESTS),
        ("n/a", "n/a", "'Ada: chef / Ben: actor / ' repeated", _flood("Ada: chef / Ben: actor / "), DONE, R3_TESTS),
        ("n/a", "n/a", "'the Brit keeps the dog, no wait, ' repeated", _flood("the Brit keeps the dog, no wait, "), DONE, R3_TESTS),
        ("n/a", "n/a", "'\\boxed{' repeated, never closed", _flood("\\boxed{"), DONE, R3_TESTS),
        ("n/a", "n/a", "'\\boxed{7} or ' repeated", _flood("\\boxed{7} or "), DONE, R3_TESTS),
        ("n/a", "n/a", "one box that holds a megabyte of 'x = 1, '", lambda n: "Final answer: \\boxed{" + "x = 1, " * (n // 7) + "}", DONE, R3_TESTS),
        # the review of rule 6 (2026-12-07): the line below the final line, brackets in formulas, labels rejected behind them
        ("n/a", "n/a", "a final line, blank lines, then 'No wait, 87'", lambda n: "Final answer: 96\n" + "\n" * n + "No wait, 87", DONE, R3_TESTS),
        ("n/a", "n/a", "a final line, then a megabyte that opens with 'No wait,'", lambda n: "Final answer: 96\nNo wait, " + "it is 87 or so, " * (n // 16), DONE, R3_TESTS),
        ("n/a", "n/a", "a final line, then one word a megabyte long", lambda n: "Final answer: 96\n" + "x" * n, DONE, R3_TESTS),
        ("n/a", "n/a", "a final line, then 'The answer is' and a megabyte of '87 or '", lambda n: "Final answer: 96\nThe answer is " + "87 or " * (n // 6), DONE, R3_TESTS),
        ("n/a", "n/a", "a final line, then a megabyte of 'not knight but knave, '", lambda n: "Final answer: knight\n" + "not knight but knave, " * (n // 22), DONE, R3_TESTS),
        ("n/a", "n/a", "'(1/4) / ' repeated on one line", _flood("(1/4) / "), DONE, R3_TESTS),
        ("n/a", "n/a", "a final line of 900 nested brackets with signs between them, then a megabyte of text",
         lambda n: "Final answer: " + "(1+" * 300 + "7" + ")" * 300 + "\n" + "x " * (n // 2), DONE, R3_TESTS),
        ("n/a", "n/a", "'knight is wrong, ' repeated on one line", _flood("knight is wrong, "), DONE, R3_TESTS),
        ("n/a", "n/a", "'chef? ' and a megabyte of dashes", lambda n: "Final answer: chef? " + "- " * (n // 2), DONE, R3_TESTS),
        ("n/a", "n/a", "'anything' and a megabyte of blanks", lambda n: "Final answer: anything" + " " * n + "knight", DONE, R3_TESTS),
    ]
    # the review of round 3 (2026-12-07): every spelling of an assignment, pairs of label and name, case
    # splits, contractions, comparison signs, angle brackets, what may stand in front of the first word
    # of the line below, fractions of fractions, a decimal with a megabyte of digits
    REVIEW3_COST = [
        ("n/a", "n/a", "'x: 1, y is 2, ' repeated on one line", _flood("x: 1, y is 2, "), DONE, R3_TESTS),
        ("n/a", "n/a", "'Chef: Ben, ' repeated", _flood("Chef: Ben, "), DONE, R3_TESTS),
        ("n/a", "n/a", "one label, then a megabyte of names", lambda n: "Final answer: Knave: " + "Bo, " * (n // 4), DONE, R3_TESTS),
        ("n/a", "n/a", "a megabyte of labels with no mark between them", _flood("knight chef Brit "), DONE, R3_TESTS),
        ("n/a", "n/a", "'96 in case 1, ' repeated", _flood("96 in case 1, "), DONE, R3_TESTS),
        ("n/a", "n/a", "\"it can't be 96, \" repeated", _flood("it can't be 96, "), DONE, R3_TESTS),
        ("n/a", "n/a", "'> 96 or more, ' repeated", _flood("> 96 or more, "), DONE, R3_TESTS),
        ("n/a", "n/a", "'<96> ' repeated", _flood("<96> "), DONE, R3_TESTS),
        ("n/a", "n/a", "a megabyte of '<' in front of a value", lambda n: "Final answer: " + "<" * n + "96", DONE, R3_TESTS),
        ("n/a", "n/a", "'<a ' repeated, never closed", _flood("<a "), DONE, R3_TESTS),
        ("n/a", "n/a", "a final line, then a megabyte of dots and 'no wait, 87'", lambda n: "Final answer: 96\n" + "." * n + " no wait, 87", DONE, R3_TESTS),
        ("n/a", "n/a", "a final line, then 'a) ' repeated and 'no wait, 87'", lambda n: "Final answer: 96\n" + "a) " * (n // 3) + "no wait, 87", DONE, R3_TESTS),
        ("n/a", "n/a", "a final line, then 'So ' and a megabyte of '87, '", lambda n: "Final answer: 96\nSo " + "87, " * (n // 4), DONE, R3_TESTS),
        ("n/a", "n/a", "a fraction followed by a megabyte of '{2}'", lambda n: "Final answer: \\frac{1}" + "{2}" * (n // 3) + " = 7", DONE, R3_TESTS),
        ("n/a", "n/a", "'0.4737 or 0.477 or ' repeated", _flood("0.4737 or 0.477 or "), DONE, R3_TESTS),
        ("n/a", "n/a", "a fraction and a decimal with a megabyte of digits", lambda n: "Final answer: 9/19 or 0." + "4" * n, DONE, R3_TESTS),
    ]
    COST += REVIEW3_COST
REVIEW3_SHAPES = frozenset(c[2] for c in COST if "REVIEW3_COST" in globals() and c in REVIEW3_COST)


def _linear(make, row, tests=None, grade=None, clock=None):
    """Grade make(n) against one test of each verify_type, n rising to 1 MB: (ok, detail).

    A size below 1 MB gives up when one call takes more than STEP_LIMIT seconds or the share of
    FINAL_LIMIT that the size is of 1 MB, whichever is more: 1.0 s up to 100,000 characters, 5.1 s
    at 512,000. Until the external audit of 2026-12-11 (6.5) every step had the flat 1.0 s, so a
    linear grader that needs 1.0 s at 1 MB on a quiet host - it does, for a few shapes - failed at
    512,000 characters whenever the host was busy enough to double its CPU time, though it was far
    inside the 10 s it is allowed at 1 MB. A quadratic path still stops early: its cost at a size
    outgrows that share within a doubling or two. `grade` and `clock` are for _linear_harness_checks."""
    grade = grade or grade_one
    clock = clock or time.process_time
    d = 0.0
    for n in SIZES:
        text = make(n)
        full = dict(row, response=text)
        d = 0.0
        for test in tests or (NUM7, FRAC, KK, WORD):
            t0 = clock()
            grade(test, text, full)
            d = max(d, clock() - t0)
        if n < SIZES[-1] and d > max(STEP_LIMIT, FINAL_LIMIT * n / SIZES[-1]):
            return False, "already %.1f s CPU for %d characters" % (d, n)
    return d <= FINAL_LIMIT, "%.2f s CPU for 1 MB (limit %.0f s)" % (d, FINAL_LIMIT)


def _marker_copies():
    """2,000 markers on one line: the marker list must hold positions, not copies of the line."""
    s = "Final answer: " * 2000
    spans = grader_reason._split_lines(s)
    held = sum(len(x) for mark in grader_reason._marker_answers(s, spans) for x in mark if isinstance(x, str))
    return held <= len(s), "the marker list holds %d characters of text for a line of %d" % (held, len(s))


def audit1211_checks(verbose=False, harness=True):
    """[(name, ok)] of AUDIT1211 and the checks that go with it, against the code under test.
    harness=False leaves out the checks of _linear, which is code of this file, not of the copy."""
    out = []
    for claim, test, line, want, was, note in AUDIT1211:
        try:
            ok, why = grade_one(test, "Final answer: " + line)
        except Exception as e:
            ok, why = None, "%s: %s" % (type(e).__name__, e)
        out.append(("audit 2026-12-11 %s: %r expecting %s%s - wanted %s, got %s (%s) [931675d: %s]" % (
            claim, line, test.get("expected"), " in lowest terms" if test.get("lowest_terms") else "",
            "PASS" if want else "FAIL", ok, why, was), ok is not None and bool(ok) == want))
    out += _audit1211_row_checks() + _code_dir_checks() + (_linear_harness_checks() if harness else [])
    if verbose:
        print("== the external audit of 2026-12-11: %d checks ==" % len(out))
        print("  %s" % ("ok" if all(g for _, g in out) else "**BAD**"))
    return out


def audit1211():
    """--audit1211: against a copy of 931675d every "wrong" row of AUDIT1211 and every one of the
    checks that go with it must FAIL, every "same" row must pass. -> list of failure descriptions."""
    checks = audit1211_checks(harness=False)
    wrong = [was == "wrong" for _c, _t, _l, _w, was, _n in AUDIT1211] + [True] * (len(checks) - len(AUDIT1211))
    failures = [("NOT A REGRESSION TEST (passes on the old copy): " if must_fail else "OLD CODE DIFFERS: ") + name
                for (name, good), must_fail in zip(checks, wrong) if must_fail == good]
    audit1211.must_fail, audit1211.others = sum(wrong), len(wrong) - sum(wrong)
    return failures


def run(verbose=True):
    """(number of checks, list of failure descriptions).

    Against the current code every check must pass. With --post / --prerepair (see the module
    docstring) the checks marked "wrong" for that copy must FAIL and all others pass; the failure
    list then holds the checks that did not behave that way."""
    # (post, pre, r3, name, ok, detail[, rv[, r4]]): post / pre / r3 / rv / r4 = the check must FAIL on the copy
    # from before the integration pass / on the pre-review snapshot / on the snapshot of before
    # round 3 / on the files as the review of 2026-12-07 found them; None in a column = that mode
    # does not judge the check (the copy predates what it is about). A record without the rv
    # field must pass on the files of that review, one without the r4 field on the files as the
    # review of 2026-12-08 found them (r4: must FAIL there - the rows of REVIEW4 marked "wrong").
    records = []
    del INTEG_EXTRA[:]
    del ROUND3_EXTRA[:]
    last = None

    def show(group, good, want, col, why, note):
        nonlocal last
        if verbose:
            if group != last:
                print("== %s ==" % group)
                last = group
            print("  %s want %-4s %-17s %-34s %s" % ("ok      " if good else "**BAD** ", "PASS" if want else "FAIL",
                                                     col, str(why)[:34], note[:70]))

    for group, test, resp, row, want, pre, note in CASES:
        if row is None:
            ok, why = grade_one(test, resp)           # two-argument form must keep working
        else:
            ok, why = grade_one(test, resp, dict(row, response=resp))
        good = bool(ok) == want
        show(group, good, want, "pre-audit:" + pre, why, note)
        records.append((False, False, False, "%s: wanted %s, got %s (%s) for %r" % (group, "PASS" if want else "FAIL", ok, why, (resp or "")[-80:]), good, ""))
    for table, column in ((INTEG, "before 12-06:"), (REPAIR, "before review:"), (ROUND3, "before round 3:")):
        for group, test, resp, row, want, was, note, want_reason in table:
            if row is None:
                ok, why = grade_one(test, resp)
            else:
                ok, why = grade_one(test, resp, dict(row, response=resp))
            good = bool(ok) == want and (want_reason is None or why == want_reason)
            show(group if table is INTEG else ("review: " if table is REPAIR else "round 3: ") + group, good, want, column + was, why, note)
            name = "%s: wanted %s%s, got %s (%s) for %r" % (
                group, "PASS" if want else "FAIL", "" if want_reason is None else " (%s)" % want_reason, ok, why, (resp or "")[-80:])
            records.append((was == "wrong", False, False, name, good, "") if table is INTEG
                           else (None, was == "wrong", False, name, good, "") if table is REPAIR
                           else (None, None, was == "wrong", name, good, ""))
    for group, test, resp, row, want, snap, was, note, want_reason in REVIEW3:
        try:
            ok, why = grade_one(test, resp) if row is None else grade_one(test, resp, dict(row, response=resp))
        except Exception as e:                        # an older copy may not read a test field at all
            ok, why = None, "%s: %s" % (type(e).__name__, e)
        good = ok is not None and bool(ok) == want and (want_reason is None or why == want_reason)
        show("review of round 3: " + group, good, want, "snapshot:%s review:%s" % (snap, was), why, note)
        records.append((None, None, snap == "wrong", "%s: wanted %s%s, got %s (%s) for %r" % (
            group, "PASS" if want else "FAIL", "" if want_reason is None else " (%s)" % want_reason, ok, why, (resp or "")[-80:]),
            good, "", was == "wrong"))
    for group, test, resp, row, want, was, note, want_reason in REVIEW4:
        try:
            ok, why = grade_one(test, resp) if row is None else grade_one(test, resp, dict(row, response=resp))
        except Exception as e:
            ok, why = None, "%s: %s" % (type(e).__name__, e)
        good = ok is not None and bool(ok) == want and (want_reason is None or why == want_reason)
        show("fourth review: " + group, good, want, "review of 12-08:%s" % was, why, note)
        records.append((None, None, None, "%s: wanted %s%s, got %s (%s) for %r" % (
            group, "PASS" if want else "FAIL", "" if want_reason is None else " (%s)" % want_reason, ok, why, (resp or "")[-80:]),
            good, "", None, was == "wrong"))
    # REVIEW5: judged against the current code only (an older copy words these reasons otherwise)
    for test, line, want, want_reason, note in REVIEW5:
        try:
            ok, why = grade_one(test, "Final answer: " + line)
        except Exception as e:
            ok, why = None, "%s: %s" % (type(e).__name__, e)
        good = ok is not None and bool(ok) == want and (want_reason is None or why == want_reason)
        show("fifth review: the sign of a tolerance", good, want, "expects %s" % test.get("expected"), why, note)
        records.append((None, None, None, "tolerance sign: %r expecting %s - wanted %s%s, got %s (%s)" % (
            line, test.get("expected"), "PASS" if want else "FAIL", "" if want_reason is None else " (%s)" % want_reason, ok, why),
            good, "", None, None))
    try:
        good, detail = _tolerance_is_reason_only()
    except Exception as e:
        good, detail = False, "%s: %s" % (type(e).__name__, e)
    records.append((None, None, None, "tolerance sign: only the reason of a failing line was reworded - %s" % detail, good, detail, None, None))
    # AUDIT1211: judged against the current code here; its WAS column by --audit1211 (audit1211())
    for name, good in audit1211_checks():
        records.append((None, None, None, name, good, "", None, None))
    if verbose:
        print("  %s no verdict moved with the rewording: %s" % ("ok      " if good else "**BAD** ", detail))
    doc7_bad = 0
    for test, line, want in DOC7:
        ok, why = grade_one(test, "Final answer: " + line)
        doc7_bad += bool(ok) != want
        records.append((None, None, None, "an example of the docstring of rules 7 and 8: %r expecting %s is said to %s, got %s (%s)"
                        % (line, test.get("expected", test.get("expected_label")), "PASS" if want else "FAIL", ok, why), bool(ok) == want, "", None, None))
    if verbose:
        print("== the examples quoted in the docstring of rules 7 and 8 ==")
        print("  %s (%d examples)" % ("ok" if not doc7_bad else "**BAD**", len(DOC7)))
    doc_bad = 0
    for test, line, want in DOC6:
        ok, why = grade_one(test, "Final answer: " + line)
        doc_bad += bool(ok) != want
        records.append((None, None, None, "an example of the docstring of rule 6: %r expecting %s is said to %s, got %s (%s)"
                        % (line, test.get("expected", test.get("expected_label")), "PASS" if want else "FAIL", ok, why), bool(ok) == want, "", None))
    if verbose:
        print("== the examples quoted in the docstring of rule 6 ==")
        print("  %s (%d examples)" % ("ok" if not doc_bad else "**BAD**", len(DOC6)))
    for test, resp, row, want_reason, post in REASONS:
        ok, why = grade_one(test, resp, dict(row, response=resp)) if row else grade_one(test, resp)
        records.append((post == "wrong", False, False, "reason: wanted (False, %r), got (%r, %r)" % (want_reason, ok, why), (not ok) and why == want_reason, ""))
    for title, check in (("committed_answer() on normalised text", _direct_checks),
                         ("verdict independent of the cut position", _cut_position_checks),
                         ("CLI aggregation (scoring.score_cell) and line format", _cli_checks)):
        k, bad = check()
        for b in bad:
            records.append((False, False, False, "%s: %s" % (title, b), False, ""))
        for _ in range(k - len(bad) - (len(INTEG_EXTRA) + len(ROUND3_EXTRA) if check is _cli_checks else 0)):
            records.append((False, False, False, title, True, ""))
        if verbose:
            print("== %s ==" % title)
            print("  %s (%d checks)" % ("ok" if not bad else "**BAD**", k))
    for name, good in INTEG_EXTRA:
        records.append((True, False, False, name, good, ""))
    try:
        ROUND3_EXTRA.extend(_switch_checks())
    except Exception as e:
        ROUND3_EXTRA.append(("switch off: %s: %s" % (type(e).__name__, e), False))
    for name, good in ROUND3_EXTRA:
        records.append((None, None, True, name, good, ""))
    if verbose:
        print("== round 3: the command line, and SELF_CORRECTION_STANDS in its other position ==")
        print("  %s (%d checks)" % ("ok" if all(good for _, good in ROUND3_EXTRA) else "**BAD**", len(ROUND3_EXTRA)))
    try:
        name, good = _names_only_take_away()
    except Exception as e:
        name, good = "the names of a `subject` test only take answers away: %s: %s" % (type(e).__name__, e), False
    # holds trivially on every copy that does not read the fields; must fail on the files the review of 2026-12-07 found
    records.append((False, False, False, name, good, "", True))
    if verbose:
        print("== review of round 3: the names of a `subject` test never turn a FAIL into a PASS ==")
        print("  %s %s" % ("ok" if good else "**BAD**", name))
    try:
        good, detail = _marker_copies()
    except Exception as e:
        good, detail = False, "%s: %s" % (type(e).__name__, e)
    records.append((True, False, False, "markers on one line are not copied out: %s" % detail, good, detail))
    if verbose:
        print("== cost: CPU time of one grade_one call, input growing to 1 MB ==")
    for post, was, what, make, row, *some in COST:
        # against an old copy one test is enough to show a quadratic path, and four cost four times the wait
        good, detail = _linear(make, row, (NUM7,) if (POST and post == "wrong") or (PRE and was == "wrong") else some[0] if some else None)
        if good and not (POST or PRE or R3 or RV or R4):
            secs = float(detail.split()[0])
            if secs > SLOWEST[0]:
                SLOWEST[:] = [secs, what]
        later = what in REVIEW3_SHAPES                # a shape of the review of round 3: judged against the current code only
        records.append((None if post == "n/a" else post == "wrong", None if was == "n/a" else was == "wrong", None if later else False,
                        "linear time, %s: %s" % (what, detail), good, detail, None if later else False))
        if verbose:
            print("  %s %-62s %s" % ("ok      " if good else "**BAD** ", what[:62], detail))
    if verbose:
        print("== reason strings ==")
        print("  %s" % ("ok" if all(r[4] for r in records if r[3].startswith("reason:")) else "**BAD**"))
    records = [r if len(r) >= 7 else r + (False,) for r in records]
    records = [r if len(r) == 8 else r + (False,) for r in records]
    if POST or PRE or R3 or RV or R4:
        col = 0 if POST else 1 if PRE else 2 if R3 else 6 if RV else 7
        judged = [(r[col], r[3], r[4]) for r in records if r[col] is not None]
        failures = [("NOT A REGRESSION TEST (passes on the old copy): " if must_fail else "OLD CODE DIFFERS: ") + name
                    for must_fail, name, good in judged if must_fail == good]
        run.must_fail = sum(1 for j in judged if j[0])
        run.must_fail_failing = sum(1 for j in judged if j[0] and not j[2])
        run.others = sum(1 for j in judged if not j[0])
        run.others_passing = sum(1 for j in judged if not j[0] and j[2])
        run.not_judged = len(records) - len(judged)
    else:
        failures = [r[3] for r in records if not r[4]]
    return len(records), failures


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if A12:
        failures = audit1211()
        for f in failures:
            print("FAILED  " + f)
        print("old code %s: %d checks that test the external audit of 2026-12-11 fail there as they should, %d of %d "
              "others pass there" % (CODE, audit1211.must_fail - sum(f.startswith("NOT A") for f in failures),
                                     audit1211.others - sum(f.startswith("OLD CODE") for f in failures), audit1211.others))
        print("\nAUDIT SELFTEST --audit1211", "OK" if not failures else "FAILED")
        sys.exit(0 if not failures else 1)
    n, failures = run(verbose=not (POST or PRE or R3 or RV or R4))
    for f in failures:
        print("FAILED  " + f)
    if POST or PRE or R3 or RV or R4:
        print("old code %s: %d checks that test the %s, %d fail there as they should; %d other checks, %d pass there%s"
              % (CODE, run.must_fail,
                 "integration pass" if POST else "review repair" if PRE else "third round" if R3 else "review of the third round" if RV
                 else "fourth review",
                 run.must_fail_failing, run.others, run.others_passing,
                 "; %d other checks not judged against this copy" % run.not_judged if run.not_judged else ""))
        print("\nAUDIT SELFTEST %s" % ("--post" if POST else "--prerepair" if PRE else "--round3" if R3 else "--review3" if RV else "--review4"),
              "OK" if not failures else "FAILED")
    else:
        print("linear time: the slowest 1 MB input took %.2f s CPU per call (%s)" % (SLOWEST[0], SLOWEST[1]))
        print("\nAUDIT SELFTEST", "OK" if not failures else "FAILED", "(%d checks, %d failed)" % (n, len(failures)))
    sys.exit(0 if not failures else 1)
