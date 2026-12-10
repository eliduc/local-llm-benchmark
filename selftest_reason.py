# Regression test for grader_reason.py against the CURRENT reasoning suite (tests_reason3.json).
# Self-maintaining: the ideal (must-PASS) and wrong (must-FAIL) responses are DERIVED from each
# test's own fields (expected / expected_label / labels), so this stays valid as the suite evolves.
#
# Sections 1-3 are the original checks. Sections 4-8 were added with the audit fix of 2026-12-05
# and pin the grading principle on every live test: only the COMMITTED answer counts - not the
# reasoning around it, and not whatever a generation cut at the token cap happens to contain.
# Section 9 runs selftest_reason_audit.py (fixed cases, one group per audited defect).
# Sections 4, 5, 6b, 7 and 8 FAIL on the pre-audit grader for at least one live test; 1-3 and 6
# guard behaviour that must not change.
# Sections 5b, 5c and 10 were added with the integration pass of 2026-12-06 (and the reasons
# wanted in 5 and 6b changed with it: they now name how the generation stopped):
#   5b  a row the engine ABORTED - text, but no token statistics - is unfinished, not an answer;
#   5c  a response that ENDS INSIDE its reasoning block (opening tag, no closing tag): graded on
#       what follows the tag if the generation stopped by itself, nothing delivered if it did not;
#   10  every spelling a word test lists in `expected` is accepted (t10: Brit, British, Briton).
# 5b, the cut-off half of 5c and 10 FAIL on the grader / test file as they stood before that pass.
# The review of that pass (same day) added the no-row line of 5c, 5d and 5e:
#   5c  graded WITHOUT its row a response counts as finished - one that ends inside its reasoning too;
#   5d  text IN FRONT of an unclosed reasoning block is the response: a second thought inside the
#       block neither rescues a wrong answer nor spoils a right one;
#   5e  a row whose text is the engine's reasoning FIELD (meta.answer_field) and that did not finish
#       has delivered nothing, as with an inline tag.
# The no-row line of 5c, 5d and 5e FAIL on the grader as the integration pass left it.
# Sections 11-13 came with the third report of the external auditor (2026-12-06, finding 4: one
# value per committed line - rule 6 of grader_reason.py):
#   11  a hedged final line - "R or W", "W or R", "R, maybe W" - commits to nothing, whichever of
#       the two is written first;
#   12  a self-correction on the final line commits to what follows it: "W, no wait, R" answers R
#       and "R, no wait, W" answers W;
#   13  an unfinished generation whose stored text is the engine's reasoning field has delivered
#       nothing, however it was left unfinished (token cap, engine length limit, engine abort).
# Run against the grader of before that round (_snapshot_pre_round3_20261206), 9 of the 12 lines
# of sections 11 and 12 FAIL: "R or W" and "either W or R" for the seven numeric / fraction tests
# (labels joined by "or" already failed), "R, maybe W" for all ten, the ", no wait," and ". Wait,"
# corrections for all ten in both directions, "- correction:" for the three label / word tests
# (for numbers the dash form was already read so). The other three lines of 11 held before: the
# wrong value stood where the old grader looked. 13 held before (5e is its token-cap case) and is
# here for the other two stop kinds.
# Section 14 came with the review of rule 6 (2026-12-07): the same self-correction in the two other
# places a model can put it - in brackets behind the answer, and on the line below the final line -
# and a second answer in brackets. Against _snapshot_pre_round3_20261206 all five lines FAIL.
# Section 15 came with the review of that round (2026-12-07): what its four blocking findings are
# about, on every live test they apply to -
#   15a two statements on the final line, the right one last ("It is W. It is R.", "R in case 1, W
#       in case 2"): the last value written does not win;
#   15b a denial or a bound in the spellings the closed lists did not know ("it can't be R", "> R",
#       "R or more");
#   15c the line below the final line when it opens with a word of conclusion ("So the answer is W.");
#   15d tests that name whom they ask about (`subject` / `other_subjects`): the right label said of
#       somebody else is no answer, in a sentence or as a pair, and a full solution - the right
#       label for the subject, another label for somebody else - names two labels and fails;
#   15e the test that names its unknown (`answer_var`): the other unknown in every spelling, and the
#       asked unknown named twice.
# Run against the files as that review found them (this script and the live test file in a folder
# with that grader), every line of 15a-15c FAILS for every live test it applies to, the two lines
# marked GUARD aside; of the rows of 15d twelve of 24 fail there (the label-first pairs, the wrong
# solution written label first, the full solution) and of 15e six of nine (the unknown named
# twice, "y: 7", "y is 7", and the right answer written with ":" or "is"). The other rows held
# before and are guard rails.
# Section 16 came with the fourth external review (2026-12-08, finding 3.7.2):
#   16a a final line that gives its value only approximately ("approximately R", "about R", "~R",
#       "R or so", "R (approx.)" ...) states no value (rule 7 of grader_reason.py) - also when the
#       same words stand in other typography ("R [approx.]", "*about* R", "R - approximately", "R,
#       roughly speaking": the review of that work, the same day); "exactly R", "= R", "R." and
#       "not approximately, exactly R" are guard rails;
#   16b a fraction test carries `lowest_terms` exactly when its prompt asks for a reduced fraction,
#       and such a test takes its value as a fraction in lowest terms only (rule 8): the unreduced
#       fraction, the decimal and the percentage fail, the reduced fraction passes - alone, in
#       LaTeX, behind the unreduced one ("2a/2b = a/b"), in front of its decimal, and in brackets
#       behind its rounded decimal ("≈ 0.4737 (exactly a/b)").
# Run against the files as that review found them (this script and the live test file in a folder
# with that grader), every line of 16a FAILS for every numeric / fraction test, the four guard
# lines aside; in 16b the four lines that expect a FAIL fail there for the test with the field
# (the value alone was graded), the other lines hold.
#
# Run:  python -B selftest_reason.py        (from any directory; exit code 1 on failure)
import json, os, re, sys
import grader_reason
from grader_reason import grade_one
import selftest_reason_audit

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

TESTS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tests_reason3.json")
with open(TESTS_FILE, encoding="utf-8") as _f:
    tests = {t["id"]: t for t in json.load(_f)["tests"]}

# a base-tier row whose generation stopped at the token cap (scoring.is_truncated -> True)
CUT = {"tier": "reason3", "ok_http": True, "eval_count": 20000, "meta": {"num_predict": 20000}}
# ... one that stopped by itself, and one the engine aborted (text, no token statistics, no done_reason)
DONE = {"tier": "reason3", "ok_http": True, "eval_count": 812, "meta": {"num_predict": 20000}}
ABORTED = {"tier": "reason3", "ok_http": True, "meta": {"num_predict": 20000}}
U_CAP = "unfinished (cut at the token cap)"
U_ABORT = "unfinished (aborted by the engine in mid-generation)"
INSIDE = ": the response ends inside its reasoning"
FIELD = ": the engine returned reasoning only, no answer"
# a row cut at the cap whose stored text is the engine's reasoning field (the v2 runners mark it)
CUT_THINKING = dict(CUT, meta={"num_predict": 20000, "answer_field": "thinking"})


def answer_text(t):
    """The right answer as a model would write it."""
    vt = t["verify_type"]
    if vt == "numeric":
        return "%s" % t["expected"]
    if vt == "fraction":
        return "%d/%d" % tuple(t["expected"])
    if vt == "label":
        return "%s" % t["expected_label"]
    if vt == "word":
        return "%s" % t["expected"][0]
    raise ValueError("unknown verify_type %s" % vt)


def wrong_text(t):
    vt = t["verify_type"]
    if vt == "numeric":
        return "%s" % (float(t["expected"]) + 1)
    if vt == "fraction":
        n, d = t["expected"]
        return "%d/%d" % (n + 1, d + 3)  # different value
    if vt == "label":
        other = next((l for l in t["labels"] if l.lower() != t["expected_label"].lower()), None)
        return "%s" % (other if other else "definitely_not_a_label")
    if vt == "word":
        return "zznotawordzz"
    raise ValueError("unknown verify_type %s" % vt)


def ideal_response(t):
    return "Final answer: %s" % answer_text(t)


def wrong_response(t):
    return "Final answer: %s" % wrong_text(t)


ok = True
nchecks = 0


def check(title, want_pass, make, row=None, want_reason=None, only=None):
    """Grade make(test) for every live test and compare with want_pass."""
    global ok, nchecks
    print("== %s ==" % title)
    for tid, test in tests.items():
        if only and test["verify_type"] not in only:
            continue
        resp = make(test)
        p, reason = grade_one(test, resp, dict(row, response=resp)) if row else grade_one(test, resp)
        good = (bool(p) == want_pass) and (want_reason is None or reason == want_reason)
        nchecks += 1
        if not good:
            ok = False
        if want_pass:
            print("  %-6s %s  %s" % (tid, "PASS" if good else "**FAIL**", "" if good else reason))
        else:
            print("  %-6s %s  (%s)" % (tid, "correctly-rejected" if good else "**WRONGLY-PASSED**" if p else "**WRONG REASON**", reason))


check("1. IDEAL (expect PASS)", True, ideal_response)

# alt form: boxed answer with no explicit "final answer" marker (the last line is the answer)
check("2. ALT FORM (boxed, no marker, expect PASS)", True,
      lambda t: r"We compute \boxed{%s}." % t["expected"], only=("numeric",))

check("3. WRONG (expect FAIL)", False, wrong_response)

# the right answer is mentioned on the way, the final line commits to something else
check("4. RIGHT ANSWER ONLY IN THE REASONING, WRONG FINAL LINE (expect FAIL)", False,
      lambda t: "At first sight the answer is %s. Rechecking shows that is not it.\nFinal answer: %s"
                % (answer_text(t), wrong_text(t)))

# generation ran into the token cap while still reasoning: nothing was delivered
check("5. CUT AT THE TOKEN CAP, NO FINAL LINE (expect FAIL 'unfinished')", False,
      lambda t: "Let me work through it. A first pass suggests %s\nLet me double-check that result, it looks like %s"
                % (answer_text(t), answer_text(t)),
      row=CUT, want_reason=U_CAP)

# the engine aborted the generation (repetition guard, dead runner): the row has text but no token
# statistics. Graded as a finished answer, this text passed on its last line.
check("5b. ABORTED BY THE ENGINE WHILE STILL REASONING (expect FAIL 'unfinished (aborted ...)')", False,
      lambda t: "Let me work through it. A first pass suggests %s\nLet me double-check that result, it looks like %s"
                % (answer_text(t), answer_text(t)),
      row=ABORTED, want_reason=U_ABORT)

# the response ends inside its reasoning block: the opening tag is never closed
check("5c. ENDS INSIDE ITS REASONING, GENERATION STOPPED BY ITSELF (expect PASS: a missing closing tag is a quirk)", True,
      lambda t: "<think>\nShort derivation.\nFinal answer: %s" % answer_text(t), row=DONE)
check("5c. ENDS INSIDE ITS REASONING, CUT AT THE CAP AFTER REPEATING ITS FINAL LINE (expect FAIL: nothing delivered)", False,
      lambda t: "<think>\nShort derivation.\n" + ("Final answer: %s\n" % answer_text(t)) * 6 + "Final ans",
      row=CUT, want_reason=U_CAP + INSIDE)

check("5c. ENDS INSIDE ITS REASONING, GRADED WITHOUT ITS ROW (expect PASS: no row = finished, as for every response)", True,
      lambda t: "<think>\nShort derivation.\nFinal answer: %s" % answer_text(t))

# an answer, then a reasoning block that is opened and never closed: the answer in front of it stands
check("5d. WRONG ANSWER, THEN AN UNCLOSED BLOCK THAT NAMES THE RIGHT ONE (expect FAIL: the block does not overrule the answer)", False,
      lambda t: "%s\n<think>\nActually it is %s" % (wrong_response(t), answer_text(t)), row=DONE)
check("5d. RIGHT ANSWER, THEN AN UNCLOSED BLOCK THAT DOUBTS IT (expect PASS)", True,
      lambda t: "%s\n<think>\nOr is it %s?" % (ideal_response(t), wrong_text(t)), row=DONE)

# the engine returned its reasoning field only and the generation was cut: the same text without any tag
check("5e. REASONING FIELD ONLY, CUT AT THE CAP AFTER REPEATING ITS FINAL LINE (expect FAIL: nothing delivered)", False,
      lambda t: "Short derivation.\n" + ("Final answer: %s\n" % answer_text(t)) * 6 + "Final ans",
      row=CUT_THINKING, want_reason=U_CAP + FIELD)

# ... as opposed to: the answer was delivered and the model merely failed to stop
check("6. CUT AT THE TOKEN CAP AFTER THE FINAL LINE, REPEATED (expect PASS)", True,
      lambda t: "Short derivation.\n" + ("Final answer: %s\n" % answer_text(t)) * 6 + "Final ans",
      row=CUT)

# ... and as opposed to: a re-checking loop that merely CONTAINS the final line. Here the budget ran
# out right after "Final answer: X"; a verdict read off the END of the text passes this row and
# fails the same loop cut two lines later (see selftest_reason_audit.py, "#9.3 cut position").
check("6b. CUT AT THE TOKEN CAP INSIDE A RE-CHECKING LOOP THAT HOLDS THE FINAL LINE (expect FAIL 'unfinished')", False,
      lambda t: "First pass done.\n" + ("Wait, let me verify every step once more.\nStep one holds. Step two holds.\n"
                                        "Final answer: %s\n" % answer_text(t)) * 6 + "</answer>",
      row=CUT, want_reason=U_CAP)

# the instruction's placeholder printed instead of an answer
check("7. LITERAL PLACEHOLDER AS FINAL LINE (expect FAIL)", False,
      lambda t: "The result is %s.\n\nFinal answer: <X>" % answer_text(t))

# the same value in LaTeX typography
check("8. FRACTION IN LATEX (expect PASS)", True,
      lambda t: "P = 1/2 at first.\nFinal answer: " + r"\(\dfrac{%d}{%d}\)" % tuple(t["expected"]), only=("fraction",))

# every spelling a word test accepts, as the final line and inside a sentence
print("== 10. EVERY ACCEPTED SPELLING OF A WORD TEST (expect PASS) ==")
for tid, test in tests.items():
    if test["verify_type"] != "word":
        continue
    for spelling in test["expected"]:
        for resp in ("Final answer: %s" % spelling.capitalize(), "Final answer: The %s keeps it." % spelling.capitalize()):
            p, reason = grade_one(test, resp)
            nchecks += 1
            if not p:
                ok = False
            print("  %-6s %s  %s%s" % (tid, "PASS" if p else "**FAIL**", resp, "" if p else "  (%s)" % reason))
# the spellings the live t10 must accept (tests_reason3.json, 2026-12-06) - while its answer is the Brit
t10 = tests.get("t10")
if t10 and t10["verify_type"] == "word" and "brit" in [e.lower() for e in t10["expected"]]:
    for resp, want in (("Final answer: British", True), ("Final answer: Briton", True), ("Final answer: the British one", True),
                       ("Final answer: Brit", True), ("Final answer: Brit or British", True),
                       ("Final answer: Dane, not British", False), ("Final answer: Britain", False)):
        p, reason = grade_one(t10, resp)
        nchecks += 1
        if bool(p) != want:
            ok = False
        print("  t10    %s  %s%s" % (("PASS" if p else "correctly-rejected") if bool(p) == want else "**WRONG**",
                                     resp, "" if bool(p) == want else "  (%s)" % reason))

def other_text(t):
    """A wrong answer OF THE RIGHT KIND - a value / label the test could have been answered with."""
    vt = t["verify_type"]
    if vt == "numeric":
        return "%d" % (int(t["expected"]) + 1)
    if vt == "fraction":
        n, d = t["expected"]
        return "%d/%d" % (n + 1, d + 3)
    if vt == "label":
        return next(l for l in t["labels"] if l.lower() != t["expected_label"].lower())
    exp = [e.lower() for e in t["expected"]]
    return next(c for c in grader_reason._word_candidates(t) if c.lower() not in exp)


for glue in ("%s or %s", "%s, maybe %s", "either %s or %s"):
    check("11. HEDGED FINAL LINE '%s', RIGHT ANSWER FIRST (expect FAIL)" % glue, False,
          lambda t: "Final answer: " + glue % (answer_text(t), other_text(t)))
    check("11. HEDGED FINAL LINE '%s', WRONG ANSWER FIRST (expect FAIL)" % glue, False,
          lambda t: "Final answer: " + glue % (other_text(t), answer_text(t)))

for glue in ("%s, no wait, %s", "%s. Wait, %s", "%s - correction: %s"):
    check("12. SELF-CORRECTION '%s' TO THE RIGHT ANSWER (expect PASS: the line commits to what follows the correction)" % glue, True,
          lambda t: "Final answer: " + glue % (other_text(t), answer_text(t)))
    check("12. SELF-CORRECTION '%s' AWAY FROM THE RIGHT ANSWER (expect FAIL: the value taken back cannot pass)" % glue, False,
          lambda t: "Final answer: " + glue % (answer_text(t), other_text(t)))

# the engine returned its reasoning field only, and the generation did not finish - by any of the three ways
LENGTH_THINKING = {"tier": "reason3", "ok_http": True, "eval_count": 9000, "done_reason": "length",
                   "meta": {"num_predict": 20000, "answer_field": "reasoning_content"}}
ABORTED_STUDY = dict(ABORTED, fallback_thinking=True)
U_LENGTH = "unfinished (stopped by the engine at its length limit)"
for title, row, reason in (("STOPPED AT THE ENGINE'S LENGTH LIMIT, meta.answer_field reasoning_content", LENGTH_THINKING, U_LENGTH + FIELD),
                           ("ABORTED BY THE ENGINE, fallback_thinking", ABORTED_STUDY, U_ABORT + FIELD)):
    check("13. REASONING FIELD ONLY, %s (expect FAIL: nothing delivered)" % title, False,
          lambda t: "Short derivation.\n" + ("Final answer: %s\n" % answer_text(t)) * 6 + "Final ans",
          row=row, want_reason=reason)

# the self-correction of 12 in brackets, and on the line below the final line
for glue, where in (("%s (no wait, %s)", "IN BRACKETS"), ("%s\nNo wait, it is %s.", "ON THE LINE BELOW THE FINAL LINE")):
    check("14. SELF-CORRECTION %s TO THE RIGHT ANSWER (expect PASS: the answer given is the corrected one)" % where, True,
          lambda t: "Final answer: " + glue % (other_text(t), answer_text(t)))
    check("14. SELF-CORRECTION %s AWAY FROM THE RIGHT ANSWER (expect FAIL: the value taken back cannot pass)" % where, False,
          lambda t: "Final answer: " + glue % (answer_text(t), other_text(t)))
check("14. A SECOND ANSWER IN BRACKETS BEHIND THE RIGHT ONE (expect FAIL: the line names two)", False,
      lambda t: "Final answer: %s (it is %s)" % (answer_text(t), other_text(t)))

# ---- 15: the review of round 3 (2026-12-07) ----
NUMBERS = ("numeric", "fraction")
check("15a. TWO SENTENCES, THE RIGHT VALUE LAST (expect FAIL: the last value written does not win)", False,
      lambda t: "Final answer: It is %s. It is %s." % (other_text(t), answer_text(t)), only=NUMBERS)
check("15a. A CASE SPLIT (expect FAIL: two answers)", False,
      lambda t: "Final answer: %s in case 1, %s in case 2" % (answer_text(t), other_text(t)), only=NUMBERS)
check("15a. GUARD: ONE NUMBERED CASE (expect PASS)", True, lambda t: "Final answer: %s in case 1" % answer_text(t), only=NUMBERS)
for line in ("it can't be %s", "it won’t be %s", "> %s", "≥ %s", "%s or more", "up to %s"):
    check("15b. DENIED OR BOUNDED: '%s' (expect FAIL: the line states no value)" % line, False,
          lambda t: "Final answer: " + line % answer_text(t), only=NUMBERS)
check("15b. A LABEL DENIED WITH A CONTRACTION (expect FAIL)", False,
      lambda t: "Final answer: it can't be %s" % answer_text(t), only=("label", "word"))
check("15c. THE LINE BELOW OPENS WITH 'So' AND STATES ANOTHER ANSWER (expect FAIL)", False,
      lambda t: "Final answer: %s\nSo the answer is %s." % (answer_text(t), other_text(t)))
check("15c. GUARD: THE LINE BELOW OPENS WITH 'So' AND STATES THE SAME ANSWER (expect PASS)", True,
      lambda t: "Final answer: %s\nSo the answer is %s." % (answer_text(t), answer_text(t)))

# tests that say whom they ask about
print("== 15d. `subject` TESTS: THE NAMES TAKE AN ANSWER AWAY, THEY NEVER EXCUSE A SECOND LABEL ==")
for tid, test in tests.items():
    if not test.get("subject") or not test.get("other_subjects"):
        continue
    right, wrong, subject, other = answer_text(test), other_text(test), test["subject"], test["other_subjects"][0]
    for line, want, what in (
            ("%s: %s" % (right.capitalize(), other), False, "the right label, said of somebody else (label first)"),
            ("%s: %s" % (other, right), False, "the same, name first"),
            ("%s (%s)" % (right, other), False, "the same, in brackets"),
            ("%s: %s" % (right.capitalize(), subject), True, "the right label, said of the subject"),
            ("%s: %s" % (subject, right), True, "the same, name first"),
            ("%s: %s, %s: %s" % (right.capitalize(), other, wrong.capitalize(), subject), False,
             "a wrong solution written label first (it passed for the first label)"),
            ("%s: %s, %s: %s" % (subject, right, other, wrong), False,
             "KNOWN CAUTIOUS FAIL: a right full solution names two labels"),
            ("%s" % right, True, "the label alone")):
        p, reason = grade_one(test, "Final answer: " + line)
        nchecks += 1
        if bool(p) != want:
            ok = False
        print("  %-6s %s  %-34s %s%s" % (tid, ("PASS" if p else "correctly-rejected") if bool(p) == want else "**WRONG**", line, what,
                                         "" if bool(p) == want else "  (%s)" % reason))

print("== 15e. THE TEST THAT NAMES ITS UNKNOWN (`answer_var`) ==")
for tid, test in tests.items():
    var = test.get("answer_var")
    if not var:
        continue
    right, wrong = answer_text(test), other_text(test)
    z = "y" if var.lower() != "y" else "z"                # another unknown
    for line, want, what in (
            ("%s = %s, %s = %s, %s = %s" % (var, wrong, z, right, var, right), False, "the asked unknown named twice, two values"),
            ("%s = %s. %s = %s." % (var, wrong, var, right), False, "the same in two sentences"),
            ("%s: %s" % (z, right), False, "another unknown, with a colon"),
            ("%s is %s" % (z, right), False, "another unknown, with 'is'"),
            ("%s = %s" % (z, right), False, "another unknown, with '=' (it failed before as well)"),
            ("%s: %s, %s: %s" % (var, right, z, wrong), True, "both unknowns, with colons"),
            ("%s is %s and %s is %s" % (var, right, z, wrong), True, "both unknowns, with 'is'"),
            ("%s = %s, %s = %s" % (var, right, z, wrong), True, "both unknowns, with '=' (it passed before as well)"),
            ("%s = %s, %s = %s, %s = %s" % (var, right, z, wrong, var, right), True, "the asked unknown twice, one value")):
        p, reason = grade_one(test, "Final answer: " + line)
        nchecks += 1
        if bool(p) != want:
            ok = False
        print("  %-6s %s  %-26s %s%s" % (tid, ("PASS" if p else "correctly-rejected") if bool(p) == want else "**WRONG**", line, what,
                                         "" if bool(p) == want else "  (%s)" % reason))

# ---- 16: the fourth external review (2026-12-08) ----
for line in ("approximately %s", "about %s", "around %s", "roughly %s", "nearly %s", "~%s", "≈ %s", "%s or so", "%s (approx.)",
             "%s [approx.]", "*about* %s", "%s - approximately", "%s, roughly speaking"):
    check("16a. AN APPROXIMATE VALUE: '%s' (expect FAIL: the line states no exact value)" % line, False,
          lambda t: "Final answer: " + line % answer_text(t), only=NUMBERS)
for line in ("exactly %s", "= %s", "%s.", "not approximately, exactly %s"):
    check("16a. GUARD: '%s' (expect PASS)" % line, True, lambda t: "Final answer: " + line % answer_text(t), only=NUMBERS)

print("== 16b. `lowest_terms`: A TEST THAT ASKS FOR A REDUCED FRACTION TAKES IT IN LOWEST TERMS ONLY ==")
ASKS_REDUCED = re.compile(r"\b(?:reduced|irreducible|simplified|simplest|lowest[ -]terms)\b", re.I)
for tid, test in tests.items():
    asks = test["verify_type"] == "fraction" and ASKS_REDUCED.search(test["prompt"]) is not None
    has = bool(test.get("lowest_terms"))
    nchecks += 1
    if asks != has:
        ok = False
    if asks or has:
        print("  %-6s %s  the prompt %s a reduced fraction, the test %s `lowest_terms`"
              % (tid, "PASS" if asks == has else "**WRONG**", "asks for" if asks else "does not ask for", "carries" if has else "does not carry"))
    if not has:
        continue
    n, d = test["expected"]
    for line, want, what in (
            ("%d/%d" % (n, d), True, "the reduced fraction"),
            (r"\frac{%d}{%d}" % (n, d), True, "the same in LaTeX"),
            ("%d/%d = %d/%d" % (2 * n, 2 * d, n, d), True, "reduced on the line itself"),
            ("%d/%d = %.4f" % (n, d, n / d), True, "the reduced fraction, then its decimal"),
            ("≈ %.4f (exactly %d/%d)" % (n / d, n, d), True, "the rounded decimal, then the reduced fraction in brackets"),
            ("%d/%d" % (2 * n, 2 * d), False, "the unreduced fraction (the reviewer's probe)"),
            (r"\frac{%d}{%d}" % (3 * n, 3 * d), False, "another unreduced one, in LaTeX"),
            ("%.4f" % (n / d), False, "the decimal alone"),
            ("%.1f%%" % (100.0 * n / d), False, "the percentage alone")):
        p, reason = grade_one(test, "Final answer: " + line)
        nchecks += 1
        if bool(p) != want:
            ok = False
        print("  %-6s %s  %-25s %s%s" % (tid, ("PASS" if p else "correctly-rejected") if bool(p) == want else "**WRONG**", line, what,
                                         "" if bool(p) == want else "  (%s)" % reason))

print("== 9. AUDIT REGRESSION CASES (selftest_reason_audit.py) ==")
n_audit, audit_failures = selftest_reason_audit.run(verbose=False)
for f in audit_failures:
    print("  **FAIL** " + f)
print("  %d checks, %d failed" % (n_audit, len(audit_failures)))
if audit_failures:
    ok = False

print("\nSELFTEST", "OK" if ok else "FAILED", "(%d tests, %d suite-derived checks, %d audit checks)" % (len(tests), nchecks, n_audit))
sys.exit(0 if ok else 1)
