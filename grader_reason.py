# -*- coding: utf-8 -*-
"""Code grader for the reasoning/math/logic benchmark.

WHAT IS GRADED: the model's COMMITTED answer - the line it delivers as its final answer - and
nothing else. Rewritten after the external audit of 2026-12-05 (errors #2, #8, #9), which showed
that the previous grader, whenever the final line did not hold what it was looking for, went
hunting through the whole response:

  * word tests (t10): 'brit' anywhere in the text passed, so "Final answer: Dane" passed because
    the reasoning quotes the clue "The Brit lives in the red house" - 46 rows / 36 models;
  * fraction tests (t05): \\frac{9}{19} was not recognised and the first intermediate fraction of
    the derivation (1/2) was graded instead - 13 exact answers failed;
  * numeric / label tests: a generation cut at the token cap was graded on the last number or the
    last label its cut-off reasoning happened to contain (27% / 53% pass rate on t08 / t09
    regardless of what the model had concluded).

The rules now, identical for every verify_type:

  1. The committed answer is the line introduced by the LAST real "Final answer:" marker. A
     marker followed by the literal placeholder <X> is the instruction being quoted, not an answer.
  2. A finished response with no such line is judged on its last line ("9/19", "\\boxed{96}").
     Asking for a "Final answer:" prefix is presentation; leaving it out is not penalised.
  3. A generation that did not finish by itself (scoring.is_truncated: cut at the token cap,
     stopped by the engine with done_reason "length", or aborted by the engine in mid-generation
     - scoring.stop_kind says which, and the reason string names it) counts as answered only if
     it had stopped producing anything new: since it first wrote its final-answer line it has
     mostly just repeated that line (closing tags aside), or the whole text is one complete
     response replayed verbatim. Otherwise the model was still working when it was stopped:
     verdict "unfinished (...)". Reasoning that mentions or drafts a candidate answer is not a
     delivered answer. The test never looks at how the text happens to END, so the verdict does
     not depend on where the cut fell.
  4. The value is read from the committed line itself, never from the reasoning around it.
     A committed line without a value / label of the right kind is a FAIL.
  5. A response that ends INSIDE its reasoning block (an opening tag that is never closed)
     follows the rule shared with grader_text.py, response_norm.delivered_text: if the generation
     stopped by itself, what follows the opening tag is the response and rules 1-4 apply to it
     (TwIL-LM3 writes "<think> ... Final answer: 96" and stops) - unless there is text IN FRONT
     of the tag: then that text is the response, and a second thought inside the block does not
     overrule it ("Final answer: knave / <think> / Actually Fi is a knight" answers knave). If
     the generation did not finish, nothing was delivered - whatever final-answer lines the
     unfinished reasoning repeats. Graded WITHOUT its row a response counts as finished, this
     shape like every other (see grade_one).
     The same holds when the reasoning is not marked by a tag but by the ROW: the engine split
     it off and returned no answer, so the runner stored the reasoning field as the response
     (response_norm.reasoning_field_only: meta.answer_field "thinking" / "reasoning_content",
     or fallback_thinking in the study rows). Finished: graded like any text. Unfinished:
     nothing delivered - the same generation stored with an inline <think> fails too.
  6. ONE VALUE (third report of the external auditor, 2026-12-06, finding 4). The committed line
     must commit to one value / one label. It is read as before; then every OTHER value on the
     line that differs from the value read must be visibly something else than a second answer,
     or the line names several answers and fails - whichever of them is written first and
     whichever of them is the right one. Until that day "96 or 861" and "96, no wait, 87" passed
     for 96, while "knight or knave" already failed.
       not a second answer            the same value again, or (fraction tests) the same value
                                      rounded or cut off to the two or more places a decimal or
                                      a percentage is written with: "9/19 = 0.4737", "9/19,
                                      about 47%"
                                      a value the line denies or only bounds (closed lists, see
                                      DENIED OR BOUNDED): "28, not 27", "96 rather than 97", "27
                                      is impossible", "the smallest n below 715"
                                      part of a calculation: "11 + 120 - 35 = 96", "2x = 14, so
                                      x = 7", "27^176 mod 1000 = 961"
                                      inside the reason: "7, since 2*7 + 5*5 = 39"
                                      a numbered thing, a named operation or quantity, a total, a
                                      range, a list of three or more, a count of given things, a
                                      count of another kind of thing after a preposition: "Box 1",
                                      "divisible by 13", "remainder 4", "out of 36", "from 1 to
                                      1213", "one of 3, 5, or 7", "all 3 congruences", "96 liters
                                      after 5 minutes", "after 16 steps we find n = 411"
                                      the value of another unknown, when the test names its own
                                      (`answer_var`, t02), in every spelling of the statement:
                                      "x = 7, y = 5", "x: 7, y: 5", "x is 7 and y is 5", "(x, y)
                                      = (7, 5)" - and then "y = 7", "y: 7", "y is 7" alone are
                                      no answer for x
       a second answer (line fails)   next to a hedge: "96 or 861", "either 96 or 87", "96, maybe
                                      87", "96 if ..., otherwise 87", "96 (or 87)" - also when
                                      the second value is another unknown's: "y = 5 or 7", "x =
                                      7 or y = 7", "x = 7 (or y = 5)"
                                      simply a second value: "96 vs 87", "9/19; for Box 2 it is
                                      10/19", "96 liters = 96000 ml" (conversions are not
                                      evaluated), "x = 7, y = 5" when the test names no unknown,
                                      "9/19 or 0.478"
                                      a second statement: "It is 87. It is 96.", "x = 87 x = 96",
                                      "x = 5, y = 7, x = 7", "96 in case 1, 87 in case 2" - the
                                      last value written does not win (it did until the review of
                                      2026-12-07; see _unexplained and _pick)
                                      an expression left unevaluated: "131 - 35" states neither
     DENIED OR BOUNDED. A value is not the line's answer, and not a second answer either, when
       * one of the three words in front of it, within its clause, is not / never / nor /
         neither / than / instead / except / unlike / excluding: "not 42", "more than 42", "it
         can't be 42". Contractions are spelt out before the line is read, whatever stands
         for the apostrophe, and for a closed list of forms (_NT_BARE) also without one: can't,
         cant, cannot, won't, isn't, isnt, doesn't, couldn't, shouldn't ...;
       * a bound stands in front of it - below, under, above, beyond, over, exceeding, exceeds,
         at least, at most, minimum, maximum, up to, upwards of, or equal to, anything but
         (_BOUND_BEFORE), or a sign > < >= <= ≥ ≤ ≠ != and their variants (_CMP_BEFORE) - or
         behind it: "or more", "or less" and the like, "at least", "minimum", a trailing "+", a
         comparison sign (_BOUND_AFTER). "at least 42", "> 42", "42 or more", "42+" state
         nothing; a bound in front of a list of three or more bounds nothing ("over 3, 5 and 7");
       * the line rejects it behind its name: "42 is wrong", "42 isn't right", "42? No.", "42,
         which is wrong", "42 was a mistake", "42. Wait, that is not right." (_REJ_TAIL).
     These are closed lists of words and signs, not a reading of the sentence. A denial that
     stands further away or is worded otherwise is not seen - "it is false that the answer
     is 42" and "42 fails" pass for 42. (Until the review of 2026-12-07 the lists knew three
     contractions and no sign: "it can't be 96", "> 96", "96 or more" passed for 96.)
     BRACKETS. A parenthetical is an aside: it is set aside while the line is read ("961 (mod
     1000)" states 961), and then read by the table above - "(11 + 120 - 35)", "(= 37*11 + 4)",
     "(after 11 minutes)", "(since 2*7 + 5*5 = 39)", "(not 87)" and, with `answer_var`, "(y = 5)"
     are no second answer; "(87)", "(it is 87)", "(87 also works)", "(next: 87)" and "(87
     gallons)" are, and so is one that offers an alternative: "(or 87)", "(87 if the outflow
     starts earlier)", "(could be 87)". Two kinds of brackets are no aside and are read as part
     of the line: a self-correction (below), and a bracket with an arithmetic or relation sign
     or another bracket right next to it - part of a formula: "(1/4) / (19/36) = 9/19", "x =
     (39 - 25)/2 = 7", "2(7) + 5(5) = 39"; "96 - (35)" is then an expression left unevaluated.
     SELF-CORRECTION. "96, no wait, 87" / "96. Wait, 87" / "96 - correction: 87" commit to what
     follows the correction (87): the value taken back cannot pass, the corrected one is the
     answer given. The same words in the two other places a model puts them are read the same
     way: in brackets behind the answer - "96 (no wait, 87)", "96 (actually 87)" - and on the
     line below the final line: "Final answer: 96" / "No wait, it is 87." commits to 87. A
     correction with nothing put in its place leaves no answer: "96" / "Wait, that's not right."
     Behind a box a correction commits to the value after it only when it takes the box back -
     nothing but that value behind the correction (_takes_box_back): "\\boxed{96}, no wait, 87"
     and "\\boxed{96} (no wait, it is 87)" read 87; "\\boxed{96} (wait, 87 was my first guess)"
     names two values and fails whichever is expected (review of 2026-12-12), and so does a
     correction with a question mark behind it: "\\boxed{96}, wait, 87?" asks, it does not take
     the box back.
     SELF_CORRECTION_STANDS = False makes every line with a self-correction fail instead.
     THE LINE BELOW. Text behind the final line is rationale and is not read - except the next
     line that holds text, when it is no longer than three words or opens with a word that
     takes the answer back or states it anew. The openings are a closed list (_BELOW_OPENS;
     the words of a correction are _CORRECTION_WORD), among them: no wait, actually,
     correction, sorry, I meant; or, but, however, not; that / this / it is, should be, must be;
     the answer, the result, the solution, final; so, thus, therefore, hence, in short, in
     conclusion; hold on, on second thought, on reflection, upon re-checking, let me correct /
     redo / reconsider, I take that back, my mistake. A dash, other punctuation, a list number
     or "P.S." in front of such a word is stepped over (_BELOW_SKIP). That line is read together
     with the final line (_line_below, _with_line_below): "96" / "The answer is 87.", "96" / "So
     the tank holds 87 liters." and "96" / "87" name two answers, "96" / "(96 liters)", "96" /
     "So the tank holds 96 liters." and "96" / "Reasoning:" one. Unless it opens with a
     correction or a rejection ("That is wrong, 87."), the line below can only add to the final
     line, never stand in for it: "35" / "Result: 96" names two answers, and "x =" / "7" has no
     answer on its final line.
     LABELS follow the same rule: two different labels fail the line ("knight or knave",
     "knight if Ari lies, otherwise knave", "knight; knave", "knight (it is knave)") unless the
     other one is negated or rejected ("knight, not knave", "knave is impossible, so knight") or
     stands in the reason ("chef, since Ben is the actor"). Whoever the labels are said of: a
     full solution on the final line ("Ada is the chef; Ben is the actor", "Chef: Ada, Nurse:
     Coe ...") names several labels and fails, as it does on a test that does not say whom it
     asks about. A test that does say so (`subject` / `other_subjects`: t08, t09, t10) uses the
     names for one thing only - the ONE label of a line is no answer when the line says it of
     somebody else: "Ben is the chef", "Chef: Ben", "Ben's job: chef" say nothing about Ada.
     (For one day, 2026-12-06/07, the names also set the labels of the others aside, so that a
     full solution passed. A label was then given to the last name in front of it, and in a
     listing written label first - "Chef: Ben, Actor: Coe, Pilot: Dia, Nurse: Ada" - every
     label went to the name of the pair before: that wrong solution passed as chef. The
     review of 2026-12-07 took the excuse out instead of refining it: no stored row needs it -
     two of the stored final lines of t08 / t09 / t10 name another person or pet, and both
     fail either way.)
     A committed line of more than MAX_LINE characters is not examined word by word: if it names
     more than one value it fails.
     Known limits: the rule reads words, not meaning.
       * A side fact with a number or a label of its own fails the line ("9/19; for Box 2 it is
         10/19", "9/19 (3 red of 6 in Box 1)", "96 in cases 1 and 2", "knight. Bo is a knave.",
         "Ada is the chef; Ben is the actor") - the cautious side: a right answer is lost.
       * A second value spelled in words is not seen ("96 or eighty-seven"), and neither is a
         multiple or a magnitude ("twice 96", "96 thousand" read 96).
       * A word of uncertainty next to ONE value does not fail it: "maybe 96", "probably 96",
         "96?" commit to 96. (A word of APPROXIMATION does: rule 7.)
       * The denials, bounds and rejections are closed lists (DENIED OR BOUNDED above); for a
         label too: "Fi is not a knight" and "Fi can't be a knight" state nothing, "It is false
         that Fi is a knight" and "The Brit does not keep the dog" pass for the label.
       * A single letter in front of "=", ":" or "is" is read as an unknown, also where it was
         meant as a caption: with `answer_var` x, "A: 7" is no answer. And only that is read
         as one: "the y-value is 7" passes for x.
       * A list of three or more numbers that the value read is not part of is never read as
         answers ("96 with 1, 2, 87" passes for 96).
       * A tolerance is a second value when its sign is "±" ("96 ± 1" fails, whichever of the two
         is expected). Typed in ASCII the sign is read as arithmetic and the line as the number
         behind it: "96 +/- 1" fails for 96 - with the reason of "96 ± 1" since 2026-12-09, see
         _tolerance_reason - but passes on a test that expects 1.
       * Behind the final line only the NEXT line with text is looked at, and only when it opens
         with a listed word or is very short: "Final answer: 96" / "Note that 87 is also
         possible." passes for 96, "Final answer: knight" / "Fi is a knave." passes for knight,
         and so does a retraction two lines down. A line that is read and only re-checks the
         answer changes nothing when it ends in the same value ("Actually, 11 + 120 - 35 = 96
         confirms it"), but written the other way round ("Wait, let me double-check: 96 = 131 -
         35"), or with other numbers and no result ("So 120 liters flow in and 35 out"), it
         fails the row - the cautious side again.
       * The correction words are a closed list; "actually" is one of them also where it is a
         mere adverb ("96, actually 87" and "7, actually 2*7 + 5*5 = 39" both read what follows).
     Measured on the stored corpus (2,401 usable rows of results_reason3.jsonl and 120 of
     results_study_reason3.jsonl, old rule against new on the same rows): rule 6 changes no
     verdict; 9 rows that failed before fail with another reason. Nine of the 1,845 rows that
     pass carry a second number on the committed line: a calculation or the task restated (7),
     and "x = 7, y = 5" (2 rows of t02, which pass because the test names its unknown).
     The review of 2026-12-07 changed no verdict either; one of those nine rows states its
     reason in other words since. No stored final line of t08 / t09 / t10 holds two different
     labels (0 of 652), and no stored verdict or reason depends on `subject` / `other_subjects`.
  7. AN EXACT VALUE (fourth external review, 2026-12-08, finding 3.7.2). The committed line must
     give its value exactly. A value that carries a mark of approximation is not stated:
     "approximately 96", "about 96", "roughly 96", "~96", "≈ 96", "nearly 96", "96 or so",
     "96ish" and "96 (approx.)" fail, as "96 or 87" does. Until that day they passed for 96.
     The marks are closed lists of words and signs, read right next to the value - in front of
     it, behind it, or as a parenthetical that says nothing else (the lists and what may stand
     between a mark and its value: the comment above _APPROX_BEFORE). The same marks are read
     in this other typography: behind the value a mark may be set off by a comma, a semicolon,
     a colon, a dash or an ellipsis ("96 liters - approximately"), the parenthetical may stand
     in round or in square brackets ("96 [approx.]"), and the word may stand between emphasis
     marks ("*about* 96"). The line fails when no spelling of its value is free of a mark, so a
     fraction test still reads "9/19 ≈ 0.4737" and "9/19, about 47%" as 9/19, stated exactly
     and then rounded - also when the exact spelling stands in brackets behind the rounded one
     ("≈ 0.4737 (exactly 9/19)", "≈ 96 (exactly 96)"); a mark on another number is none on the
     answer ("96 liters after about 5 minutes"); and a mark with "not" right in front of it is
     denied ("not approximately, exactly 96").
     Known limits: an approximation that stands further away or is worded otherwise is not seen
     ("96, which is an approximation", "Roughly speaking the tank holds 96 liters"), and
     neither is a mark in typography other than the above - behind a slash, in braces, or a
     sign BEHIND the value ("96 liters / approximately", "96 {approx.}", "96 ~"); a word of
     uncertainty is no mark ("maybe 96", "probably 96" - see rule 6); "≅" is read as a
     congruence ("27^176 ≅ 961 (mod 1000)"); what the same number in the brackets is said of is
     not asked ("≈ 96 liters (after 96 minutes)" passes for 96); a line of more than MAX_LINE
     characters is not examined.
     (The review of this rule, 2026-12-08, the same day: "96L approx.", "96 liters -
     approximately", "96 [approx.]", "*about* 96" and "96, roughly speaking" passed - the same
     words in other typography - and "≈ 0.4737 (exactly 9/19)" and "not approximately, exactly
     96" failed.)
  8. THE FORM, WHERE THE PROMPT ASKS FOR IT (same review). A fraction test whose definition
     carries "lowest_terms": true - t05, whose prompt says "Give a reduced fraction a/b" - passes
     only when the committed answer writes its value as a fraction of two whole numbers without
     a common factor: "9/19", "\\frac{9}{19}", also next to other spellings ("18/38 = 9/19",
     "9/19 = 0.4737"). "18/38", "0.4737" and "47.4%" name the right value in a form the prompt
     did not ask for, and fail (g_fraction, written_in_lowest_terms). Until that day the value
     alone was graded. The field stands on every fraction test whose prompt asks for a reduced
     fraction and on no other; selftest_reason.py holds field and prompt against each other. A
     fraction test without the field grades the value alone.
     Known limit: a committed line of more than MAX_LINE characters is not examined word by
     word, so a denial in it ("18/38, not 9/19") would not be seen; such a line passes only
     when EVERY spelling of its value is the reduced one - the cautious side ("18/38 = 9/19",
     repeated beyond that length, fails).
     Measured on the stored corpus on 2026-12-08 (the same 2,521 usable rows), again after the
     review of that day: rules 7 and 8 change no verdict and no reason. None of the 2,092
     committed answers carries a mark of approximation, and every stored t05 answer that passes
     (211) writes 9/19.

Cost: grading is linear in the length of the response (selftest_reason_audit.py times 1 MB
inputs of the shapes that used to take time quadratic in it - among them two that the review of
2026-12-06 found still quadratic: the phrase "Final answer" followed by a long run of blanks
and more text on the same line, and many headings above one line that opens with such a run).

Regression tests: selftest_reason.py (derived from the live suite) and selftest_reason_audit.py
(fixed cases grouped by audited defect; its PRE column marks the cases the pre-audit grader got
wrong, the rest guard behaviour that must not change; the INTEG table holds the cases of the
integration pass of 2026-12-06, which the grader as it stood before that pass gets wrong, the
REPAIR table those of the review of that pass, the ROUND3 table those of rule 6 and of the
command line, judged against _snapshot_pre_round3_20261206, and the REVIEW3 table those of the
review of rule 6 on 2026-12-07, judged against that snapshot and against the files as the
review found them, and the REVIEW4 table those of rules 7 and 8, judged against the files as
the fourth review found them on 2026-12-08).

The version of the scoring rules is scoring.PROTOCOL_VERSION; this module states none of its own.
"""
import sys, json, re, bisect
from math import gcd
from response_norm import normalize, delivered_text, reasoning_field_only  # canonical; NOT used by grader.py (coding) - see that module
import scoring


def norm(s):
    return re.sub(r"\s+", " ", str(s).strip().lower())


# ----------------------------------------------------------------------------------------------
# 1. The committed answer
# ----------------------------------------------------------------------------------------------

# "Final answer" + separator, in the spellings models actually use for the requested line:
#   Final answer: 7 | **Final Answer:** 7 | **Final answer**: 7 | Final-answer: 7 | Final answer = 7
#   \text{Final answer: } 7 | <final-answer>: 7
# The separator is REQUIRED. Without it the phrase is prose ("we need a final answer", "the final
# answer format", "Thus final answer.") - the old regex made the separator optional and therefore
# took every such mention inside a reasoning dump for the start of the answer.
# ONE EXCEPTION (2026-12-06): the phrase as a HEADING - alone on its line, nothing but markdown
# around it ("### Final Answer", "**Final Answer**"). The answer is then the next line with text,
# exactly as for "**Final answer:**" used as a heading. Without this the response
#     ### Final Answer / **96 liters** / This follows from 11 + 120 - 35.
# had no marker at all and was read off its last line: 35. The second alternative below matches
# the phrase at the end of a line; _marker_answers keeps it only when it also OPENS the line.
# The run of markup after the phrase is matched ONCE and never given back - written as a
# look-ahead that captures it plus a back-reference, which is how an atomic group is spelt on
# every Python 3 (the possessive "*+" needs 3.11). With a plain "*" the heading alternative made
# the regex try every shorter run and rescan the rest of the blanks each time: "Final answer",
# 32,000 blanks and more text on the line took 8.5 s of CPU, four times the time for 16,000
# (review of 2026-12-06). Giving characters back can never help: a separator is not in the run's
# class, and the look-ahead for the end of the line accepts the full run whenever it accepts a
# shorter one (what it would be given back is blanks, which it skips anyway).
_MARKER = re.compile(r"final[ \t\-_]*answer(?=(?P<run>[ \t*_`'\"\u2019\u201d>)\]}]*))(?P=run)"
                     r"(?:(?P<sep>[:=\uff1a])|(?=[ \t#]*(?:\r?\n|\Z)))", re.I)

# The prompt says: end with the line 'Final answer: <X>'. Models quote that sentence while
# planning, and a few print it verbatim instead of an answer. Either way it commits to nothing.
_PLACEHOLDER = re.compile(r"[\s*_`'\"\u2018\u201c(\[]*<\s*x\s*>", re.I)       # used with match(text, start, end)

# Lines that carry no answer text: blank, markdown rules, LaTeX display delimiters, stray quotes
# and brackets, closing tags (</think>, </response>), special tokens (<|im_end|>), code fences.
# Opening / value tags are NOT blank: "<42>" and "<X>961</X>" are answers.
# (The alternatives start with different characters on purpose: no backtracking on long lines.)
# These three are used with fullmatch(text, start, end) on a stretch of the response, so that a
# line is never copied out just to be looked at.
_BLANK = re.compile(r"(?:[\s*_`#>$\-=|.:'\"(){}\[\]]|\\[\[\]()]|</[\w|\-]+>|<\|[\w\-]+\|>)*")
_FENCE = re.compile(r"\s*```\w*\s*")

# What may precede the marker on a line that IS a final-answer line (markdown, bullets, \text{).
_LINE_LEAD = re.compile(r"(?:[ \t#*_>`\-+\u2022$]|\d+[.)]|\\text\{|\\textbf\{)*")

# The text ends with the tag that closes a reasoning block (response_norm folds every dialect onto
# </think>). See committed_answer() for why that matters in a cut-off generation only.
_REASONING_JUST_CLOSED = re.compile(r"</think>\s*$", re.I)


def _is_blank(s, a=0, b=None):
    """s[a:b] carries no answer text (see _BLANK)."""
    if b is None:
        b = len(s)
    return bool(_BLANK.fullmatch(s, a, b) or _FENCE.fullmatch(s, a, b))


def _split_lines(s):
    """[(start, end)] of every line; the last one is the only line not terminated by a newline."""
    out, pos = [], 0
    for ln in s.split("\n"):
        out.append((pos, pos + len(ln)))
        pos += len(ln) + 1
    return out


def _marker_answers(s, spans):
    """Every real marker with the answer text it introduces:
    [(line_index, start, end, opens_line)] - the answer is s[start:end] (see _answer_text).

    The answer is the rest of the marker's own line; if that is empty ("**Final answer:**" or
    "### Final Answer" used as a heading) it is the next line with text, stepping over a lead-in
    that ends with a colon ("The probability is:" followed by a display formula).

    Linear in len(s). The first version copied the rest of the line out for every marker and
    walked down from every heading through each following line that ends with a colon:
    "Final answer:\\n" 2,000 times took 0.6 s of CPU and four times that for twice as many
    (11,000 times: 40 s in the review of 2026-12-05), and a long line holding thousands of
    markers was copied once per marker. Now positions are passed around instead of text, the
    walk below a heading is done once for all headings (_below), only the first marker of a
    line is tested for opening it, and the line below the headings is tested for the
    placeholder once, not once per heading above it (`quoted`: thousands of headings over one
    line that opens with 250,000 blanks took 18 s of CPU - review of 2026-12-06).
    """
    out, i, prev_line, below, quoted = [], 0, -1, None, {}
    for m in _MARKER.finditer(s):
        while i + 1 < len(spans) and spans[i + 1][0] <= m.start():
            i += 1
        # a marker OPENS its line when only markdown precedes it; no second marker on a line can
        opens = i != prev_line and _LINE_LEAD.fullmatch(s, spans[i][0], m.start()) is not None
        prev_line = i
        if m.group("sep") is None and not opens:
            continue                              # the bare phrase inside a sentence: prose
        start, end = m.end(), spans[i][1]
        own_line = True
        if _is_blank(s, start, end):
            if below is None:
                below = _below(s, spans)
            j = below[i + 1]
            if j is None:
                continue
            own_line = False
            start, end = spans[j]
            if j not in quoted:
                quoted[j] = _PLACEHOLDER.match(s, start, end) is not None
            if quoted[j]:
                continue
        elif _PLACEHOLDER.match(s, start, end):
            continue
        out.append((i, start, end, own_line and opens))
    return out


def _below(s, spans):
    """For every line index j: the line a heading finds its answer on when the lines from j on
    follow it - the first line with text, or, while that line ends with a colon, the one found
    below it (the last such lead-in if nothing follows). None if only blank lines remain.
    One pass from the bottom up; list of len(spans) + 1 entries."""
    res = [None] * (len(spans) + 1)
    for j in range(len(spans) - 1, -1, -1):
        a, b = spans[j]
        if _is_blank(s, a, b):
            res[j] = res[j + 1]
        elif s[a:b].rstrip().endswith(":") and res[j + 1] is not None:
            res[j] = res[j + 1]
        else:
            res[j] = j
    return res


def _answer_text(s, mark):
    """The answer a marker introduces, as text. A closing brace left over from the marker's own
    wrapper is dropped: in "\\text{Final answer: } -7" the answer is "-7", and with the brace in
    front the minus sign was read as a subtraction."""
    return s[mark[1]:mark[2]].strip().lstrip("} \t")


def _settled_on_line(s, spans, i):
    """Since it first wrote final-answer line i, the model has mostly just written it again.

    The model gave its final line and then failed to stop ("Final answer: 7" x 3000 up to the
    cap). The answer was delivered; not stopping is presentation.

    Judged over everything written since the line FIRST appeared - never by what the text happens
    to end with. A deliberation loop ("... Final answer: chef. / Wait, let me re-read the clues
    one more time. / ...") ends with its final-answer line whenever the budget runs out right
    after it, so an "ends with the line" test passes or fails the same loop by the position of the
    cut - the lottery of audit #9.3 again. Measured on the corpus (2026-12-05) by re-cutting each
    of the 88 truncated rows that hold a marker at three points of each of its last 60 lines: an
    ends-with test changed its verdict on 2 rows (Fara1.5-4B t10: PASS, but FAIL at a third of
    the cut points; the t07 draft that gave Suri-Qwen-3.8-27B its 10/10: FAIL, but PASS at 3%)
    and on 8 more loops whenever the cut left a line break after the line; this test on none.
      * In such loops the line is a small part of what the model keeps writing (0-25% of the
        lines in the corpus); where the model has settled on its answer it is nearly everything
        (82% and 100%). Nothing lies in between, so "more than half" is not a tuned threshold.
      * A tie fails, so a two-line loop [line, something else] cannot pass on every other cut.
      * The line must have been repeated at least once: a single final-answer line right before
        the cut proves nothing - the next token could as well have been "Wait".
    """
    last = len(spans) - 1
    final_line = s[spans[i][0]:spans[i][1]].strip()
    same = other = 0
    seen = False
    for j, (a, b) in enumerate(spans):
        ln = s[a:b].strip()
        if not seen:
            seen = ln == final_line
        elif j == last and final_line.startswith(ln):
            pass                              # the cut fell inside one more copy: neither way
        elif ln == final_line:
            same += 1
        elif not _is_blank(ln):
            other += 1
    return same > other


def _is_replay(s, spans, own):
    """The whole generation is ONE block repeated verbatim, with one final-answer line in it.

    A complete response (derivation, final line, rationale) that the model then started over,
    again and again, until the cap: nothing after the first copy is new, so the first copy's final
    line stands. Reasoning loops do not qualify - their preamble is never repeated - which is the
    point: a model still deliberating after it wrote "Final answer: X" has not finished.
    `own` are the final-answer lines of the text (their line indices); if they differ the block
    holds two answers and "the" final line would be whichever came before the cut.
    """
    lines = {s[spans[i][0]:spans[i][1]] for i in own}
    if len(lines) != 1:
        return False
    line = lines.pop()
    occ = [a for a, b in spans if s[a:b] == line]
    body = s.strip()
    for k in range(1, min(len(occ), 4)):          # the block may hold the line more than once
        period = occ[k] - occ[0]
        if 0 < period < len(body) and body.startswith(body[period:]):
            return True
    return False


def _line_below(s, spans, mark):
    """The line below the committed line, when it has to be read with it - else None.

    Text behind the final line is rationale and is not read (15 stored rows have some: "Rationale:
    ...", "**Reasoning:**", "Step 1: ..."), with ONE exception: the next line that holds text, when
      * it opens with a word that takes the answer back or states it anew (_BELOW_OPENS, a closed
        list): "No wait, it is 87.", "Actually, 87.", "**Correction:** 87", "Or 87.", "Not 96 but
        87.", "That is wrong.", "The answer is 87.", "It is 87.", "Final: 87"; or
      * it is no longer than three words: "87", "(87)", "= 87", "the Swede".
    Such a line is the committed line going on, and is handed over with it. How the two are
    read is _with_line_below's business: "96" / "No wait, it is 87." commits to 87, "96" / "The
    answer is 87." and "96" / "87" name two answers, "96" / "That is wrong." names none, and a
    line that brings no other value ("Reasoning:", "It is 96 liters.") changes nothing. Until
    the review of rule 6 (2026-12-07) nothing behind the final line was read, so "Final answer:
    96" followed by "No wait, it is 87." passed for 96.
    On the stored corpus: of the 1,987 finished rows with a marker in the two reasoning files 15
    have text behind the final line; the next line of 6 of them is read (five headings or
    lead-ins, one restatement of the same label) and no verdict changes.
    Only for a response that finished: an unfinished one is judged by what it went on writing as
    a whole (rule 3).
    mark: an entry of _marker_answers. One bisection and one step over blank lines."""
    j = bisect.bisect_right(spans, (mark[1], len(s) + 1)) - 1          # the line the answer stands on
    for k in range(j + 1, len(spans)):
        a, b = spans[k]
        if a == b or _is_blank(s, a, b):
            continue
        a = _BELOW_LEAD.match(s, a, b).end()
        o = _BELOW_SKIP.match(s, a, b).end()          # a dash, a list number, "P.S." in front of the first word
        if _BELOW_OPENS.match(s, o, b):
            # what was stepped over is dropped, unless it holds a digit: "87. That is it" may be a
            # list item or a value, and a value must not be lost (the line is then read whole)
            return s[(a if any(c.isdigit() for c in s[a:o]) else o):b].strip()
        if len(s[a:b].split(None, 3)) <= 3:
            return s[a:b].strip()
        return None
    return None


def committed_answer(text, truncated=False):
    """(answer_text, how) - or (None, why) when the response commits to nothing.

    how: "marker" | "last line" ; why: "unfinished" | "no answer"
    The answer text of a finished response is its committed line - and, behind a line break, the
    line below it when that line has to be read with it (_line_below; read_value and read_label
    take the two apart again).
    """
    if not isinstance(text, str) or not text.strip():
        return None, ("unfinished" if truncated else "no answer")
    s = text
    spans = _split_lines(s)
    marks = _marker_answers(s, spans)

    if truncated:
        # response_norm cuts a response down to what FOLLOWS its reasoning block and hands over
        # the block itself only when nothing follows. For a finished response that fallback is
        # deliberate (a template that prefills <think> makes an instruct model answer inside the
        # block). In a cut-off one it means the budget ran out with the reasoning just closed and
        # the answer still to come - and one token later normalize would have handed over that
        # one token instead of this text. Fara1.5-4B t10 loops "Final answer: Brit / </think>":
        # judged on the whole text it passed when the cut fell right behind a closing tag and was
        # "unfinished" at every other cut (86 of 137 cut points tried). Same generation, same
        # verdict wherever the budget ran out.
        if _REASONING_JUST_CLOSED.search(s):
            return None, "unfinished"
        # Rule 3. The last line of a cut-off text may itself be cut ("Final answer: 96" on the way
        # to 961), so only newline-terminated final-answer lines are trusted, and the marker must
        # open its line: a draft quoted mid-sentence ("I'll write 'Final answer: 7'. Yes.") is
        # reasoning about the answer, not the answer.
        last = len(spans) - 1
        own = [mk for mk in marks if mk[3] and mk[0] < last]
        if not own:
            return None, "unfinished"
        mk = own[-1]
        if _settled_on_line(s, spans, mk[0]) or _is_replay(s, spans, [o[0] for o in own]):
            return _answer_text(s, mk), "marker"
        return None, "unfinished"             # it went on to other things: still generating

    if marks:
        ans, below = _answer_text(s, marks[-1]), _line_below(s, spans, marks[-1])
        return (ans if below is None else ans + "\n" + below), "marker"
    # Rule 2: no marker in a finished response - its last line with text is the answer.
    for a, b in reversed(spans):
        if not _is_blank(s, a, b):
            return s[a:b].strip(), "last line"
    return None, "no answer"


# ----------------------------------------------------------------------------------------------
# 2. Reading a value out of the committed line
# ----------------------------------------------------------------------------------------------

def _last_box(t):
    r"""(start, end, content) of the last \boxed{...} / \fbox{...} of t (brace-balanced; a box
    that is never closed runs to the end of the text), or None when t holds no box with
    something in it."""
    k = max(t.rfind("\\boxed"), t.rfind("\\fbox"))
    if k < 0:
        return None
    o = t.find("{", k)
    if o < 0:
        return None
    depth = 0
    for p in range(o, len(t)):
        if t[p] == "{":
            depth += 1
        elif t[p] == "}":
            depth -= 1
            if depth == 0:
                inner = t[o + 1:p]
                return (k, p + 1, inner) if inner.strip() else None
    return k, len(t), t[o + 1:]


def _unbox(t):
    r"""Content of the last \boxed{...} (brace-balanced), else the text unchanged.

    A box inside the committed answer IS the answer: "The last three digits of 27^{176} are
    \boxed{961}". The old regex stopped at the first '}' and read 86 out of
    \boxed{x\equiv86\pmod{125}}; it also let a box anywhere in the reasoning outrank the final line.
    (Rule 6 adds: the rest of the line must not state something else, and a line with SEVERAL
    boxes is read as a whole - see read_value / read_label.)
    """
    box = _last_box(t)
    return t if box is None else box[2]


_BOX = re.compile(r"\\(?:boxed|fbox)")
_BOX_OR_BRACE = re.compile(r"\\(?:boxed|fbox)\s*\{|[{}]")


def _open_boxes(t):
    r"""t with every \boxed{X} / \fbox{X} replaced by X; the braces of other commands stay. One
    pass over the braces, so a line of thousands of nested boxes costs no more than its length."""
    out, pos, stack = [], 0, []
    for m in _BOX_OR_BRACE.finditer(t):
        g = m.group()
        if g == "{":
            stack.append(False)
            continue
        if g == "}":
            if not stack or not stack.pop():
                continue                          # the brace of something else (or a stray one) stays
        else:
            stack.append(True)
        out.append(t[pos:m.start()])
        out.append(" ")
        pos = m.end()
    out.append(t[pos:])
    return "".join(out)


_LATEX_SYM = [
    (r"\\[dt]?frac(?![A-Za-z])", r"\\frac"),
    (r"\\(?:equiv|cong)(?![A-Za-z])", " \u2261 "),
    (r"\\(?:approx|simeq|approxeq|thickapprox)(?![A-Za-z])", " \u2248 "),
    (r"\\(?:sim|thicksim)(?![A-Za-z])", " ~ "),
    (r"\\(?:to|rightarrow|Rightarrow|implies|Longrightarrow|longrightarrow)(?![A-Za-z])", " \u2192 "),
    (r"\\(?:cdot|times)(?![A-Za-z])", " \u00d7 "),
    (r"\\div(?![A-Za-z])", " \u00f7 "),
    (r"\\(?:geq?|geqslant)(?![A-Za-z])", " \u2265 "),
    (r"\\(?:leq?|leqslant)(?![A-Za-z])", " \u2264 "),
    (r"\\neq?(?![A-Za-z])", " \u2260 "),
    (r"\\gt(?![A-Za-z])", " > "),
    (r"\\lt(?![A-Za-z])", " < "),
    (r"\\[bp]?mod(?![A-Za-z])", " mod "),
    (r"\\(?:left|right|displaystyle|quad|qquad)(?![A-Za-z])|\\[,;:! ]", " "),
    (r"\\%", "%"),
]


def _plain(t):
    """Strip typography (markdown, LaTeX wrappers) so the same value reads the same way."""
    t = t.replace("\u2212", "-").replace("\u2013", "-").replace("\u2044", "/").replace("\u2215", "/")
    t = re.sub(r"\\(?:text|mathrm|mathbf|textbf|mathit|operatorname)\s*\{([^{}]*)\}", r" \1 ", t)
    for pat, rep in _LATEX_SYM:
        t = re.sub(pat, rep, t)
    t = re.sub(r"\\[()\[\]]", " ", t)
    t = t.replace("$", " ").replace("`", " ")
    # "27**176 % 1000 = 961": between two numbers, spaced the same on both sides, ** is the
    # power operator of the programming languages, not bold ("x = 5 **96**" stays bold)
    t = re.sub(r"(?<=[\d)])(?:\*\*| \*\* )(?=[\d(])", "^", t)
    t = re.sub(r"\*{2,}|_{2,}", " ", t)                 # bold; a single * stays (multiplication)
    t = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", t)       # 1,213 -> 1213
    return t


# A value token: \frac{a}{b} | a/b | number. "47.4%" is 0.474 (but "% 1000" is a modulo).
# A number may also open with its decimal point (".5" is 0.5; external audit of 2026-12-11, 6.2:
# it was read as 5). Not after a digit or another point: "96." and "...96" read as before.
_NUM = r"(?:\d+(?:\.\d+)?|(?<![\d.])\.\d+)"
_VALUE = re.compile(
    r"\\frac\s*\{\s*(?P<fn>-?" + _NUM + r")\s*\}\s*\{\s*(?P<fd>" + _NUM + r")\s*\}"
    r"|(?P<n>" + _NUM + r")(?:\s*/\s*(?P<d>" + _NUM + r"))?(?P<pct>\s*%(?!\s*\d))?")

_RELATION = re.compile(
    r"=>|->|[=\u2261\u2248\u2245\u2192\u21d2\u27f9:]"
    r"|\b(?:is|are|was|be|equals?|gives|yields|holds|contains|has|have|leaves)\b", re.I)
# What may follow a value that is the left side of an expression. A hyphen with a space and a
# word after it is a dash, not a minus: "411 - the smallest positive integer satisfying all 3
# congruences" states 411 (taken for a subtraction, it was read as "the last number": 3).
# Unless the word takes the value back: "96 - no wait, 87" corrects itself, and the value that
# stands is the one after the correction. Such a hyphen is read as every hyphen was before the
# dash rule - the line then states its last value (review of 2026-12-06: with the dash rule the
# line read 96, a pass for an answer the model had withdrawn).
_TAKES_BACK = (r"(?i:no\b(?=\s*(?:[,.;:!]|wait\b))|wait\b|actually\b|rather\b(?!\s+than\b)"
               r"|sorry\b|correction\b|scratch\b|oops\b)")
_OPERATOR = re.compile(r"\s*(?:[\^*+\u00d7\u00b7\u00f7%]|-(?!>)(?!\s+(?!" + _TAKES_BACK + r")[A-Za-z]{2})|mod\b)"
                       r"|[A-Za-z({]")
# The left side of an expression written with units or in words: "131 liters - 35 liters = 96
# liters", "131 minus 35 is 96". The first value is then not the answer - provided the line goes
# on to say what the expression comes to (see _pick). An operator has a value behind it; a dash
# before a word ("411 numbers - the smallest ...") is not one.
_UNIT_OPERATOR = re.compile(r"\s*(?:[A-Za-z%\u00b0]+\.?\s*)?"
                            r"(?:[*+/\u00d7\u00b7\u00f7^]|-(?!>)|(?:plus|minus|times)\b)\s*[\d(\\]")
_CLAUSE_SEP = re.compile(r"[;,]|\b(?:and|because|since|where|while|but)\b", re.I)
_THEREFORE = re.compile(r"\b(?:so|thus|hence|therefore)\b", re.I)


def _values(t):
    """[(start, end, value, shown)] for every number / fraction in t, left to right."""
    out = []
    for m in _VALUE.finditer(t):
        if m.group("fn") is not None:
            if float(m.group("fd")) == 0:
                continue
            v = float(m.group("fn")) / float(m.group("fd"))
        else:
            v = float(m.group("n"))
            if m.group("d") is not None:
                if float(m.group("d")) == 0:
                    continue
                v = v / float(m.group("d"))
            if m.group("pct"):
                v = v / 100.0
        # a '-' glued to the value is a sign ("x = -3", "is -24") unless it is a binary operator:
        # after a digit or a closing bracket (11 -35), or glued to a letter (x-3). The same test for
        # a \frac and for a number in brackets: "-\frac{9}{19}" and "-(96)" are negative (external
        # audit of 2026-12-11, 6.2: the sign was looked for in front of a plain number only, so both
        # read as positive values - a pass for the wrong sign, a fail for the right one).
        k = m.start() - 1
        if k >= 1 and t[k] == "(" and t[m.end():m.end() + 1] == ")":
            k -= 1                           # "-(96)": the sign stands in front of the bracket
        signed = False
        if k >= 0 and t[k] == "-":
            q, spaced = k - 1, False
            while q >= 0 and t[q] == " ":
                q, spaced = q - 1, True
            if q < 0 or not (t[q].isdigit() or t[q] in ")]}" or (t[q].isalpha() and not spaced)):
                v, signed = -v, True
        shown = re.sub(r"\s+", "", m.group(0))
        if signed:
            shown = "-" + shown              # the reason string must show what was graded
        out.append((m.start(), m.end(), v, shown))
    return out


def _after_relation(t):
    """First value after the last relation sign that has a value after it."""
    vals = _values(t)
    if not vals:
        return None
    best = None
    for r in _RELATION.finditer(t):
        if r.end() <= vals[-1][0]:
            best = r
    if best is None:
        return None
    for v in vals:
        if v[0] >= best.end():
            return v
    return None


def _shift(v, d):
    return (v[0] + d, v[1] + d, v[2], v[3])


def _pick(t):
    """The value token the line t is read as: (start, end, value, shown), positions in t.
    WHICH value a line states has not changed with rule 6; whether the line states only that
    one is _second_value's business."""
    vals = _values(t)
    if not vals:
        return None
    if all(abs(v[2] - vals[0][2]) < 1e-9 for v in vals):
        return vals[0]                                    # one value, however often it is written
    # "2x = 14, so x = 7": what follows the last "so / thus / therefore" is the conclusion.
    concl = None
    for concl in _THEREFORE.finditer(t):
        pass
    if concl is not None and _values(t[concl.end():]):
        return _shift(_pick(t[concl.end():]), concl.end())
    # "x = 7, y = 5" / "x = 7 and y = 5": parallel statements - the first one is read (and since
    # rule 6 the line fails unless the others belong to another unknown the test knows of).
    # Only when EVERY part is a statement of its own; "one of 3, 5, or 7 is 659" is one sentence.
    parts, pos = [], 0
    for m in _CLAUSE_SEP.finditer(t):
        parts.append((pos, m.start()))
        pos = m.end()
    parts.append((pos, len(t)))
    parts = [(a, b) for a, b in parts if t[a:b].strip()]
    if len(parts) > 1:
        # A part whose value _strike has taken out (the value of another unknown, a value the
        # line denies) is still a statement: in "x = 5, y = 7, x = 7" the line names x twice. With
        # that part counted as none, the line was read after its LAST relation sign and passed
        # for 7 - a pass the grader of before round 3 did not give (review of 2026-12-07).
        stated = [_after_relation(t[a:b]) is not None for a, b in parts]
        if all(st or _STRUCK in t[a:b] for st, (a, b) in zip(stated, parts)) and any(stated):
            a, b = parts[stated.index(True)]
            return _shift(_pick(t[a:b]), a)
    # "354 numbers between 1000 and 9999": the line opens with a bare value.
    # Not when that value opens an expression written with units or in words and the line says
    # what it comes to: "131 liters - 35 liters = 96 liters" states 96 (it was read as 131, a
    # fail for the right answer; without the units the line always passed).
    first = vals[0]
    if not re.search(r"[A-Za-z0-9]", t[:first[0]]) and not _OPERATOR.match(t, first[1]):
        if not (_UNIT_OPERATOR.match(t, first[1]) and _after_relation(t) is not None):
            return first
    # "27^176 mod 1000 = 961", "The last three digits of 27^176 are 961": an expression or a
    # sentence states its value after the last relation sign (audit #9.2: the old code took the
    # FIRST number after the marker and read 27).
    return _after_relation(t) or vals[-1]


# ---- rule 6: one value per line ----------------------------------------------------------------

# A committed line is a value and, at most, a short rationale. A longer line that names more than
# one value is not examined word by word: it fails (the longest stored line that passes has 229
# characters). This also bounds the cost of everything below.
MAX_LINE = 1000

# OWNER'S SWITCH. What a self-correction commits to - on the committed line ("96, no wait, 87"),
# in brackets behind the answer ("96 (no wait, 87)") or on the line below it ("No wait, it is 87."):
#   True   the value after the correction (87) - the value taken back cannot pass, the corrected
#          one is the answer the model gave. This is what the grader already did for the one
#          spelling it knew, "96 - no wait, 87" (review of 2026-12-06).
#   False  nothing: every such line fails, whichever value is expected (the reading of the
#          Benchmark v2.0 reasoning checker).
# No stored row has such a line: regraded with the switch off, none of the 2,521 usable rows of
# the two reasoning files changes its verdict or its reason. selftest_reason_audit.py pins both
# positions.
SELF_CORRECTION_STANDS = True

SEVERAL = "several values"

# A self-correction: a word that takes back what stands in front of it, at the head of a clause
# or of a parenthetical. "wait" and "no" count only as interjections ("Wait, 87", "no, 87"; not
# "wait time", "no other").
_CORRECTION_WORD = (
    r"(?:(?:oh|ah|hmm+|um+|uh|er|well)[,\s]+)?"
    r"(?:no[\s,]+wait\b|no\b(?=\s*[,.;:!])|nope\b|wait\b(?=\s*[,.;:!\-]|\s+(?:no|actually|it|that|i)\b)"
    r"|actually\b|rather\b(?!\s+than\b)|sorry\b|correction\b|corrected\b|scratch\s+that\b|oops\b"
    r"|i\s+meant?\b|make\s+that\b)")
_CORRECTION = re.compile(r"(?:^|[,.;:!?…—(\[]|\.\.\.|\s-{1,2}\s|\bor\s|\band\s|\bbut\s)\s*" + _CORRECTION_WORD, re.I)
# ... at the head of a parenthetical
_PAREN_CORRECTS = re.compile(r"\s*(?:(?:or|and|but)\s+)?" + _CORRECTION_WORD, re.I)
# The line below the committed line (_line_below): what may stand in front of its first word
# (markdown, a bracket, a quote), and the words that make it part of the answer when it opens
# with one of them - a correction, a retraction, a hedge, a new claim. "Rationale:", "Note
# that", "Because", "Step 1" are not among them.
# (Review of 2026-12-07. A dash, an ellipsis, a list number or "P.S." in front of the first word
# hid it - "— Wait, no: 87.", "1. Wait, no: 87." were not read; _BELOW_SKIP now steps over them
# when one of the listed words follows. The leading "so" / "and" belonged to the first alternative
# only, so "So, actually 87" was read and "So the answer is 87." was not. And a line that opens
# with a word of conclusion states the answer anew, whatever follows it: so / thus / therefore /
# hence / in short / in conclusion / to conclude are openings of their own now ("Thus the tank
# contains 87 liters.", "So Fi is a knave."), and the list gained the retractions "on reflection",
# "upon re-checking", "reconsidering", "I take that back".)
_BELOW_LEAD = re.compile(r"[ \t>*_#`\-+(\[\"'‘“•]*")
_BELOW_SKIP = re.compile(r"(?:[ \t>*_#`\-+(\[\"'‘“•–—…|:;,./=]|\d{1,3}[.)](?=[ \t])|[a-z][.)](?=[ \t])"
                         r"|(?:p\.[ \t]?s|n\.?b)\.?(?![a-z])[:,]?)*", re.I)
_BELOW_OPENS = re.compile(
    r"(?:(?:and|then)[,\s]+)?(?:(?:so|thus|therefore|hence)\b|in\s+(?:short|summary|conclusion|fact)\b|to\s+conclude\b"
    r"|(?:the\s+)?(?:final\s+)?(?:result|solution)\b"
    r"|" + _CORRECTION_WORD +
    r"|(?:or|but|however|not|hmm+|edit|update|revised|final)\b"
    r"|(?:hold|hang)\s+on\b|(?:on|upon)\s+(?:second\s+thoughts?|reflection|re-?checking|review)\b|my\s+(?:mistake|bad|error)\b"
    r"|let\s+me\s+(?:correct|fix|redo|reconsider|recheck|re-check)\b|reconsidering\b|i\s+take\s+(?:that|it)\s+back\b"
    r"|(?:should|must)\s+be\b"
    r"|(?:that|this|it|which)(?:'s|’s|\s+(?:is|was|should\s+be|must\s+be))\b"
    r"|(?:the\s+)?(?:(?:correct|right|real|true|actual|final)\s+)?answer\b)", re.I)
# ... and of those, the two openings with which the line below CONTINUES the final line - a
# self-correction, or a rejection of what was just said (_with_line_below)
_BELOW_CONTINUES = re.compile(
    r"(?:(?:so|and|or|but|thus|therefore|hence|then)[,\s]+)?(?:" + _CORRECTION_WORD +
    r"|(?:that|this|it|which)(?:'s|’s|\s+(?:is|was|seems|looks))\s+(?:\w+ly\s+)?"
    r"(?:wrong\b|incorrect\b|false\b|not\s+(?:right|correct|true)\b))", re.I)

# A hedge, a condition, a concession or a retraction. Next to a second value any of these fails
# the line; a line with ONE value may carry them ("maybe 96" commits to 96).
_HEDGE = re.compile(
    r"\b(?:or|either|maybe|perhaps|possibly|alternatively|otherwise|else|unless|if|whether|depending"
    r"|though|although|but|however|whereas|wait|actually|rather|correction|corrected|sorry|oops|nope|hmm+"
    r"|unsure|uncertain|guess|might|could|versus|vs)\b"
    r"|\bnot\s+(?:sure|certain)\b|\bas\s+well\b|\bno\b(?=\s*[,.:;!?\-]|\s*$)|\?", re.I)

# Contractions are spelt out before a committed answer is read (_with_line_below), so that a
# denial is the word "not" however it was typed: "can't" / "can’t" / "cannot" -> "can not",
# "won't" -> "will not", "isn't", "doesn't", "couldn't", "shouldn't" ... -> "is not", "does not" ...
# (Until the review of 2026-12-07 only isn't / aren't / wasn't / cannot were known, by their
# stems, and "it can't be 96", "96 isn’t correct", "Fi won't be a knight" passed for the value
# or label they deny.) The apostrophe may be any of the characters typed for one, a backtick
# included; and it may be missing in the forms of _NT_BARE, which are no other English word
# that an answer line would hold: "cant", "isnt", "doesnt" ...
_APOSTROPHE = "'’‘ʼ′`´"
_NT_SPECIAL = re.compile(r"\b(can|won|ain|shan)[%s]t\b" % _APOSTROPHE, re.I)
_NT_WORD = {"can": "can not", "won": "will not", "ain": "is not", "shan": "shall not"}
_NT = re.compile(r"(?<=[A-Za-z])n[%s]t\b" % _APOSTROPHE, re.I)
_NT_BARE = re.compile(r"\b(?:(can|won|ain)t|(is|are|was|were|do|does|did|has|have|had|could|would|should|must)nt)\b", re.I)
_CANNOT = re.compile(r"\bcannot\b", re.I)


def _spell_out_not(text):
    """text with every contracted "not" written as a word of its own (see above). The length of
    the text changes, so this is done before anything keeps a position in it."""
    if "t" not in text and "T" not in text:
        return text
    text = _NT_SPECIAL.sub(lambda m: _NT_WORD[m.group(1).lower()], text)
    text = _NT_BARE.sub(lambda m: _NT_WORD[m.group(1).lower()] if m.group(1) else m.group(2) + " not", text)
    return _CANNOT.sub("can not", _NT.sub(" not", text))


# words that deny what follows them (looked for in the three words in front of a value)
_NEG_WORDS = {"not", "never", "nor", "neither", "than", "instead", "except", "unlike", "excluding"}
# A bound is not a value either: "the smallest such n below 715", "at least 96", "anything but 96".
# Closed lists - words in front of the value, signs in front of it, words and signs behind it.
# ("more than", "less than", "fewer than", "no more than" ... are denials by their "than".)
# Until the review of 2026-12-07 the list held below / under / above / beyond / exceeding / at
# least / at most / anything but, and no sign: "> 96", "≥ 96", "over 96", "up to 96", "96 or
# more" and "96+" passed for 96. ("min" and "max" are not on it: "5 min" is five minutes.)
# A bound word in front of a LIST of three or more bounds nothing ("inclusion-exclusion over 3,
# 5 and 7"): _strike leaves the numbers of such a list alone.
_BOUND_BEFORE = re.compile(
    r"\b(?:below|under|above|beyond|over|exceeding|exceeds?|at\s+least|at\s+most|at\s+(?:the\s+)?(?:minimum|maximum)"
    r"|(?:minimum|maximum)(?:\s+of)?|up\s+to|upwards?\s+of|or\s+equal\s+to|anything\s+but)\s+(?:the\s+)?[-+]?$", re.I)
# ">", "<", ">=", "<=", "≥", "≤", "≠", "!=" in front of a value. Not an arrow ("->", "=>", "<-",
# "<=>"), and not the angle brackets some models keep from the prompt's "<X>": _line_value has
# taken those away before this is looked at.
_CMP_BEFORE = re.compile(r"(?:(?<![-=<])>=?|<=?(?![-=>])|[≥≤≠≯≮⩾⩽≧≦]|!=|=/=|<>)[ \t]*[-+]?$")
# ... and behind it: "96 or more", "96 liters or less", "96 at least", "96+", "96 < x"
_BOUND_AFTER = re.compile(
    r"(?:[ \t]+(?!(?:or|and|at|is|are|was|were|be|the|a|an)\b)[A-Za-z%]+){0,2}[ \t]+(?:(?:or|and)[ \t]+(?:more|less|fewer|greater|higher|lower|above|below|over|under|up|beyond)\b"
    r"|at[ \t]+(?:the[ \t]+)?(?:least|most|minimum|maximum)\b|minimum\b|maximum\b)"
    r"|[ \t]*\+(?![ \t]*[\d(\\A-Za-z])"
    r"|[ \t]*(?:<=?(?![-=>])|>=?|[≥≤≠]|!=)[ \t]*[A-Za-z0-9(\\]", re.I)
# "<96>", "<X>961</X>", "<answer>96</answer>": angle brackets that open and close around
# something with no blank inside them are brackets, not comparison signs
_ANGLE_PAIR = re.compile(r"<(?=[^\s<>])([^<>]*)(?<=[^\s<>])>")
_GAP = ""                       # stands where such a bracket was until both rounds are done (then a blank)
# a value (or label) the line rejects after naming it: "27 is impossible", "28? No.", "27 cannot
# be met", "96, which is wrong", "96. Wait, that is not right."
_REJ_TAIL = (
    r"[ \t]*(?:\?+[\s,;:.\-]*(?:no|nope|wrong|incorrect)\b"
    r"|(?:is|was|are|were|would[ \t]+be|seems|looks|proved)[ \t]+(?:\w+ly[ \t]+)?"
    r"(?:wrong\b|incorrect\b|false\b|impossible\b|invalid\b|ruled[ \t]+out\b|excluded\b|rejected\b"
    r"|too[ \t]+(?:low|high|small|large|big|few|many|short|long)\b"
    r"|not[ \t]+(?:possible|achievable|attainable|reachable|correct|right|valid|true|it|the[ \t]+answer|a[ \t]+solution"
    r"|enough|allowed)\b|(?:a|an|my|the)[ \t]+(?:mistake|error|typo|miscalculation)\b)"
    r"|(?:cannot|can't|(?:can|could|will|would)[ \t]+not)[ \t]+be\b(?![ \t]+(?:reduced|simplified|cancell?ed|divided|factored)\b)"
    r"|(?:does[ \t]+not|doesn't|did[ \t]+not|didn't|do[ \t]+not|will[ \t]+not|would[ \t]+not|can[ \t]+not|could[ \t]+not)"
    r"[ \t]+(?:work|fit|hold|satisfy|qualify)\b"
    r"|(?:[,.;!]|[ \t]+[-–—]{1,2})[ \t]*(?:(?:hmm+|oh|no|wait|actually|but|sorry|oops)[,.!]?[ \t]+){0,3}"
    r"(?:which|that|this|it)(?:'s|’s|[ \t]+(?:is|was|seems|looks))[ \t]+(?:\w+ly[ \t]+)?"
    r"(?:wrong\b|incorrect\b|false\b|not[ \t]+(?:right|correct|true)\b))")
# behind a NUMBER up to two words may stand in between - what it is counted in: "27 hours is impossible"
_REJ_AFTER = re.compile(
    r"(?:[ \t]+(?!is\b|was\b|are\b|were\b|not\b|no\b|and\b|or\b|but\b|can\b|cannot\b|does\b|did\b)[A-Za-z%]+){0,2}" + _REJ_TAIL, re.I)
# ... behind a LABEL nothing may: in "Fi is a knight because Cy is wrong" it is Cy who is wrong
# (a quote or a bracket that closes around the label may stand in between: '"Fi is a knight" is false')
_LABEL_REJ_AFTER = re.compile("[\"'”’)\\]]*" + _REJ_TAIL, re.I)
_BOUNDARY = re.compile(r"[,;:.!?|/]")
_DENIED_WITH = re.compile(r"\s*,?\s*(?:or|nor|and)\b\s*", re.I)       # "not 5 or 7": the denial covers 7 as well

# ---- what makes a second number visibly something else than a second answer --------------------
_REASON = re.compile(r"\b(?:because|since)\b", re.I)
_REASON_END = re.compile(r";|\.\s")
# "... because the answer is 35" claims the answer, wherever it stands
_CLAIM = re.compile(
    r"\b(?:answer|result|value|solution|total|sum|count|number|probability)\s+"
    r"(?:(?:really|actually|truly|then|thus|therefore)\s+)?"
    r"(?:is|was|are|=|:|equals|being|becomes|(?:must|should|would|will|may|might|could)\s+be)\s*$", re.I)
# a numbered thing: "Box 1", "house 2", "step 3", "modulo 8" - the noun in the singular, one number
_IDENT = re.compile(
    r"\b(?:box|house|step|case|clue|equation|eq|statement|option|rule|part|item|row|column|line|level|round"
    r"|position|place|bag|urn|pile|stage|phase|modulo|mod|base|digit|remainders?)\.?\s*#?\s*$", re.I)
_OUT_OF = re.compile(r"\bout\s+of\s+(?:(?:the|a|all)\s+)?$", re.I)
# "from 1 to 1213", "between 1000 and 9999"
_RANGE = re.compile(
    r"\b(?:from|between)\s+(?:the\s+)?[-+]?\d[\d.]*\s*(?:[A-Za-z%]+\s+)?(?:to|and|through|up\s+to|-)\s*[-+]?\d[\d.]*", re.I)
# "the 3 congruences", "all 4 digits": a count of things that are given
_DEFINITE = re.compile(
    r"\b(?:the|these|those|all|both|its|their|our|my)\s+"
    r"(?:(?:first|last|next|other|remaining|same|given|initial|whole|only)\s+)?$", re.I)
_NOUN_AFTER = re.compile(
    r"[ \t]+(?!(?:and|or|nor|but|are|is|was|were|the|for|not|with|from|than|then|that|this|which|out|per|mod"
    r"|plus|minus|times|divided)\b)[A-Za-z]{3,}")
# "96 liters after 5 minutes": a count of another kind of thing, after a preposition
# (a word of approximation may stand in front of that count - "after about 5 minutes" always, "after
#  approximately / roughly / around / nearly / almost 5 minutes" since the review of 2026-12-08: the
#  mark is on the other number, not on the answer; until then only "about" was known here and the
#  other four made the line fail for "several values")
_GOVERNED = re.compile(
    r"\b(?:with|from|in|by|at|after|for|using|via|within|per|on|through|during|across|among|into|over)\s+"
    r"(?:(?:the|a|an|all|these|those|its|their|only|exactly|just|about|approximately|roughly|around|nearly|almost|some|each|every)\s+)?$", re.I)
_UNIT_AFTER = re.compile(r"[ \t]*-?[ \t]*([A-Za-z]{2,})")
_NOT_A_UNIT = frozenset(
    "and or nor but are is was were the for not with from than then that this which out per mod plus minus times "
    "divided after before in on at by of to as if so because since when while via using within during into over "
    "under an no be equals equal gives yields holds contains has have leaves".split())
# "4-digit", "14-inch", "3 digits long"; "1st", "2nd"
_ADJ_AFTER = re.compile(r"-[A-Za-z]{2,}|[ \t]*-?[ \t]*digits?\b|(?:st|nd|rd|th)\b", re.I)
# "2x = 14", "4x + 10y": a coefficient - a single letter behind the number, then a sign or the end
_COEFF_AFTER = re.compile(r"[A-Za-z](?![A-Za-z])[ \t]*(?:[=+\-*/^)≡≈,;.]|$)")
# an arithmetic sign behind a number makes it an operand: "11 + 120", "131 liters - 35", "27^176",
# "14 - x". A hyphen in front of a word is a dash, and "liters/min" is a unit. A slash behind a
# complete value and in front of a digit is a division ("1/4 / 19/36": the value token "1/4" has
# taken its own slash already).
_OP_AFTER = re.compile(
    r"[ \t]*(?:[*×·÷^+]|%(?=\s*\d)|/(?=\s*[\d(\\])|-(?!>)(?=\s*(?:[\d(\\]|[A-Za-z](?![A-Za-z])))"
    r"|(?:plus|minus|times|mod|modulo)\b"
    r"|[A-Za-z%°]+\.?[ \t]*(?:[*+×·÷^]|-(?!>))[ \t]*[\d(\\]"
    r"|[A-Za-z%°]+\.?[ \t]+(?:plus|minus|times)\b)", re.I)
# ... and so does an operation named in front of it: "divided by 11", "divisible by 13"
_OP_WORD_BEFORE = re.compile(r"\b(?:plus|minus|times|mod|modulo|divided\s+by|multiplied\s+by|divisible\s+by|multiples?\s+of)\s*$", re.I)
# A parenthetical with an arithmetic or relation sign (or another bracket) right next to it is
# part of a formula, not an aside: "(1/4) / (19/36) = 9/19", "x = (39 - 25)/2", "27^(176)".
_SIGN_BEHIND = re.compile(r"[\])} \t]*(?:[*×·÷^+/=≡≈(]|%(?=\s*\d)|mod\b|-(?!>)[ \t]*[\d(\[{\\])", re.I)
_SIGN_IN_FRONT = re.compile(r"(?:[*×·÷^+/=≡≈)]|[\d)\]}][ \t]*-)[\[({ \t]*$")
# between a calculation and what it comes to: "2x = 14", "2*7 + 5*5 = 39"
_RESULT_GAP = re.compile(r"[ \tA-Za-z%°)\]}.]*[=≡≈][ \t]*[-+]?")
# three or more numbers in a row: "3, 5, or 7", "3, 5 and 7"
_LIST_SEP = re.compile(r"\s*(?:,\s*(?:and\b|or\b)?|and\b|or\b|&)\s*", re.I)
# a parenthetical is set aside unless it offers an alternative: "(or 140 if mirror images count)"
_PAREN_OPENS_HEDGE = re.compile(r"\s*(?:or|alternatively|possibly|maybe|perhaps|else|otherwise)\b", re.I)
_PAREN_HEDGE_WORD = re.compile(r"\b(?:or|possible|possibly|maybe|perhaps|could|might|alternatively)\b", re.I)
_PAREN_COND = re.compile(r"\d(?:st|nd|rd|th)?\s+(?:[a-z%]+\s+)?(?:if|unless|otherwise|without|assuming)\b", re.I)


# ---- rule 7: an exact value ----------------------------------------------------------------------
# (Fourth external review, 2026-12-08, finding 3.7.2: "Final answer: approximately 96" passed for 96.)
# A committed line that gives its value only approximately does not state the value. The marks are
# closed lists, read next to the value and nowhere else:
#   in front   a word that can only mean "not exactly" - approximately, approx., roughly, circa, ca.,
#              more or less, give or take, something like, somewhere around, in the region /
#              neighbourhood / vicinity / ballpark of, on the order of, estimate(d), rounded (to),
#              rough / approximate / estimated value | answer | result ... - also with ":", "," or
#              "=" behind it ("approximately: 96") and with an unknown in between ("roughly x = 7");
#              a word that means it only right in front of a number - about, around, nearly, almost,
#              near, close to ("about 96", "almost exactly 96"; not "about the tank", "almost
#              certainly 96"); a sign - ~ and its variants, the almost-equal signs, LaTeX \approx
#              \simeq \sim ("~96", "x ≈ 7"). A few small words may stand between mark and value:
#              equal to, exactly, to, at, is, be, of, the, a, an, just, only.
#   behind     or so, or thereabouts, more or less, give or take, -ish ("96 or so", "96ish"), with
#              what the value is counted in between ("96 liters or so", "96L or so"); approximately,
#              approx., roughly, roughly speaking, rounded - when the clause ends there ("96,
#              approximately."; in "96 liters, roughly two-thirds of the tank" the word belongs to
#              what follows it). A comma, a semicolon, a colon, a dash or an ellipsis may stand in
#              front of the mark ("96 liters - approximately", "96: roughly.").
#   brackets   a parenthetical, round or square, that holds no number and says nothing but such a
#              word - "(approx.)", "(roughly)", "(an estimate)", "(rounded)", "(≈)", "[approx.]" -
#              marks the value in front of it (or, at the head of the line, the value behind it):
#              _mark_approx_asides.
#   emphasis   single emphasis marks around such a word are taken off first ("*about* 96", "96
#              _approx._": _open_approx_emphasis; doubled ones are taken off with all bold).
#   the line   a line that OPENS with approximately / roughly / approx. / more or less and a comma
#              or colon is approximate as a whole ("Approximately, the tank holds 96 liters").
# The line fails when NO spelling of the value it is read as is free of a mark. A fraction test
# reads a rounded decimal as the same value, so "9/19 ≈ 0.4737" and "9/19, about 47%" state 9/19
# exactly and then round it: they pass, "≈ 9/19" and "about 0.4737" do not. An exact spelling in
# brackets behind the rounded one counts as well ("≈ 0.4737 (exactly 9/19)": _exact_in_aside) -
# unless the brackets mark or deny it ("≈ 96 (roughly 96 liters)", "≈ 96 (not exactly 96)").
# Not a mark: "≅" (read as a congruence, like \cong: "27^176 ≅ 961 (mod 1000)"); a word of
# uncertainty ("maybe 96", "probably 96", "I think 96", "96?") - the line still commits to 96, see
# the known limits; a mark that stands on another number ("96 liters after about 5 minutes"); a
# mark with "not" right in front of it ("not approximately, exactly 96": _APPROX_DENIED).
# No stored row has such a line (0 of the 2,092 committed answers of the two reasoning files).
APPROXIMATE = "an approximate value"
_APPROX_MARK = ""           # stands where a parenthetical that only says "approximately" was (a character no response holds)
_APPROX_SIGN = "[~∼～〜≈≃≊≒" + _APPROX_MARK + "]"
_APPROX_NOUN = r"(?:[ \t]+(?:value|answer|result|total|figure|number|count|estimate|guess))?(?:[ \t]+(?:at|as|of|is|to[ \t]+be|to))?"
_APPROX_ADVERB = (
    r"(?:approximately|approximate|approx|roughly|rough|circa|ca\.|more[ \t]+or[ \t]+less|give[ \t]+or[ \t]+take"
    r"|something[ \t]+like|somewhere[ \t]+(?:around|about|near)"
    r"|in[ \t]+the[ \t]+(?:region|neighbou?rhood|vicinity|ballpark)[ \t]+of|on[ \t]+the[ \t]+order[ \t]+of"
    r"|(?:an?[ \t]+)?estimated?|rounded(?:[ \t]+(?:up|down|off))?)")
_APPROX_PREP = r"(?:about|around|nearly|almost|near(?:[ \t]+to)?|close[ \t]+to)"
_APPROX_BRIDGE = r"(?:(?:equal(?:s|[ \t]+to)?|exactly|to|at|is|be|of|the|a|an|just|only)[ \t]+){0,3}"
# ... in front of a value (searched in the 80 characters in front of it, anchored at its start)
_APPROX_BEFORE = re.compile(
    r"(?:(?<![A-Za-z])" + _APPROX_ADVERB + r"(?![A-Za-z])\.?" + _APPROX_NOUN + r"[ \t]*[:,=]?|" + _APPROX_SIGN + r"=?|=~)"
    r"[ \t]*(?:[A-Za-z][ \t]*[=:][ \t]*)?" + _APPROX_BRIDGE + r"[-+]?[ \t]*$"
    r"|(?<![A-Za-z])" + _APPROX_PREP + r"[ \t]+(?:[A-Za-z][ \t]*[=:][ \t]*)?" + _APPROX_BRIDGE + r"[-+]?[ \t]*$", re.I)
# (Both branches let the unknown stand between the mark and the value: "approximately x = 7" and,
# since the external audit of 2026-12-11 (6.2), "about x = 7" - the second branch did not, and
# "about x = 7" passed where "approximately x = 7" failed.)
# ... behind it (matched at its end): a unit glued to the value ("96L"), up to two words of what it
# is counted in, a comma, semicolon, colon, dash or ellipsis, then the mark
_APPROX_AFTER = re.compile(
    r"(?:[A-Za-z%°]{1,6}(?![A-Za-z]))?"
    r"(?:[ \t]+(?!(?:or|and|at|is|are|was|were|be|the|a|an)\b)[A-Za-z%]+){0,2}[ \t]*(?:[,;:—…]|-{1,2}|\.{3})?[ \t]*"
    r"(?:(?:or[ \t]+(?:so|thereabouts?)|thereabouts?|more[ \t]+or[ \t]+less|give[ \t]+or[ \t]+take)(?![A-Za-z])"
    r"|(?:approximately|approx|roughly|rounded)(?![A-Za-z])\.?(?:[ \t]+speaking(?![A-Za-z]))?[ \t]*(?=[.,;:!?)\]]|$)"
    r"|" + _APPROX_MARK + r")"
    r"|-?ish(?![A-Za-z])", re.I)
# ... the whole content of a parenthetical without a number
_APPROX_ASIDE = re.compile(
    r"[ \t]*(?:(?:only|just|but|though|very|an?|the|it[ \t]+is|this[ \t]+is|that[ \t]+is|value|answer|result|is)[ \t]+)*"
    r"(?:approximately|approximate|approx\.?|roughly|rough|about|around|circa|ca\.?|nearly|almost|more[ \t]+or[ \t]+less"
    r"|give[ \t]+or[ \t]+take|or[ \t]+so|or[ \t]+thereabouts?|thereabouts?|estimated?|est\.?|rounded|ballpark|[~∼～〜≈≃≊≒])"
    r"(?:[ \t]+(?:value|answer|result|estimate|figure|guess|only|speaking))?[ \t.!]*", re.I)
# ... at the head of the line
_APPROX_OPENS = re.compile(
    r"[\s*_>#\-]*(?:approximately|approx\.?|roughly(?:[ \t]+speaking)?|more[ \t]+or[ \t]+less|as[ \t]+an[ \t]+(?:estimate|approximation))[ \t]*[,:]", re.I)


# ... a word or sign of approximation between single emphasis marks: "*about* 96", "96 _approx._"
# (a doubled mark, "**about** 96", is taken off by _plain like all bold)
_APPROX_EMPHASIS = re.compile(r"(?<![\w*])([*_])([^*_\n]{1,40})\1(?![\w*])")
# ... "not" right in front of a mark denies it: "not approximately, exactly 96"
_APPROX_DENIED = re.compile(r"(?<![A-Za-z])not[ \t]+$", re.I)
_ASIDE_OPENS = {")": "(", "]": "["}


def _open_approx_emphasis(t):
    """t with the single emphasis marks around a word or sign of approximation overwritten by
    blanks ("*about* 96" -> " about  96"); the text keeps its length. Every other "*" and "_"
    stays where it is: a single "*" is a multiplication sign."""
    def opened(m):
        return " " + m.group(2) + " " if _APPROX_ASIDE.fullmatch(m.group(2)) else m.group()
    return _APPROX_EMPHASIS.sub(opened, t)


def _mark_approx_asides(t):
    """t with every parenthetical - in round or in square brackets - that holds no digit and says
    nothing but "approximately" (_APPROX_ASIDE) overwritten by _APPROX_MARK and blanks; the text
    keeps its length. The mark is read like a sign of approximation next to a value
    (_APPROX_BEFORE, _APPROX_AFTER). Without this "96 (approx.)" read 96: a parenthetical is set
    aside before the line is read."""
    chars, stack = None, []
    for m in re.finditer(r"[()\[\]]", t):
        if m.group() in "([":
            stack.append((m.group(), m.start()))
            continue
        if not stack or stack[-1][0] != _ASIDE_OPENS[m.group()]:
            continue
        a, b = stack.pop()[1], m.start()
        if b - a > 40 or any(c.isdigit() for c in t[a + 1:b]) or not _APPROX_ASIDE.fullmatch(t, a + 1, b):
            continue
        if chars is None:
            chars = list(t)
        chars[a:b + 1] = _APPROX_MARK + " " * (b - a)
    return t if chars is None else "".join(chars)


def _marked(t, o):
    """The value token o of t carries a mark of approximation in front of it or behind it. A
    mark with "not" right in front of it is denied, and is none."""
    m = _APPROX_BEFORE.search(t, max(0, o[0] - 80), o[0])
    if m and not _APPROX_DENIED.search(t, max(0, m.start() - 8), m.start()):
        return True
    return _APPROX_AFTER.match(t, o[1]) is not None


def _approximate(t, toks, tok, fraction):
    """The line t gives the value it is read as (the token tok) only approximately (rule 7): it
    opens with a word of approximation, or every token of toks that spells that value carries a
    mark of approximation in front of it or behind it."""
    if _APPROX_OPENS.match(t):
        return True
    return not any(_same(o, tok, fraction) and not _marked(t, o) for o in toks)


def _exact_in_aside(asides, tok, fraction, var):
    """One of the parentheticals of the line (asides: what each holds) spells the value the line
    is read as exactly - without a mark of approximation, and not as a value it denies: "≈ 0.4737
    (exactly 9/19)", "approximately 96 (96 exactly)". The line then states its value, rounded
    first and exactly behind it (review of 2026-12-08: such a line failed, because the brackets
    are set aside before the line is read)."""
    for p in asides:
        vals = _values(p)
        if not vals:
            continue
        p, rejected, foreign = _strike(p, vals, var)
        if rejected or foreign:
            vals = _values(p)
        if any(_same(o, tok, fraction) for o in vals) and not _approximate(p, vals, tok, fraction):
            return True
    return False


def _after_correction(t, last):
    """t from behind its last self-correction on, when an answer follows that correction; else t
    unchanged. `last`: where the last value / label of t starts (-1: there is none).
    "96, no wait, 87" -> ", 87"; "96, sorry for the detour" stays whole."""
    if not SELF_CORRECTION_STANDS or last < 0:
        return t
    cut = None
    for m in _CORRECTION.finditer(t):
        if m.end() > last:
            break
        cut = m.end()
    return t if cut is None else t[cut:]


_LAST_DIGIT = re.compile(r"\d\D*\Z")


def _last_value_at(t):
    """Index of the last digit of t (every digit belongs to a value token), or -1."""
    m = _LAST_DIGIT.search(t)
    return m.start() if m else -1


def _words_before(before, n=3):
    """The last n words in front of a value, as far back as its clause and the previous number
    reach (lower case): a denial covers the value it stands in front of - in "not 97 but 96" that
    is 97."""
    marked = _BOUNDARY.sub(" | ", before.lower())
    out = []
    for tk in reversed(re.sub(r"[^a-z0-9| ]", " ", marked).split()[-n:]):
        if tk == "|" or tk[0].isdigit():
            break
        out.append(tk)
    return out


def _denies(words, negations):
    """One of the words in front of a value / label (nearest first) denies it. "if not" does
    not: "96 if not 109" leans towards 109 - a hedge, which is what the line then fails on (it
    was read as a denial of 109, and the line passed for 96)."""
    for k, w in enumerate(words):
        if w in negations and not (w == "not" and k + 1 < len(words) and words[k + 1] == "if"):
            return True
    return False


_STRUCK = ""                    # what _strike writes over a value (a character no response holds)


def _strike(t, toks, var):
    """(text, rejected, others): t with the values it does not offer as its answer overwritten
    by _STRUCK (the text keeps its length, so positions stay valid), and how many there were of
    each kind.

      rejected  "not 82", "rather than 97", "instead of 42", "below 715", "27 is impossible", "28? No.";
                and what "or" / "and" joins to a denied value: "not 5 or 7" denies both
      others    the value of another unknown when the test names its own (var): "y = 5" next to
                "x = 7"; "2x + 5y = 39" belongs to y as well - it is not the answer either way
    """
    out, pos, rejected, others = [], 0, 0, 0
    denied_end = None                     # where the value denied last ends
    ranges = [m.span() for m in _RANGE.finditer(t)]      # "from 1 up to 1213": the end of a range is no bound
    listed = set()                                        # "over 3, 5 and 7": nor is a list of three or more bounded
    for i, j in _list_runs(t, toks):
        listed.update(range(i, j + 1))
    for n, (s, e, _, _) in enumerate(toks):
        before = t[max(0, s - 80):s]
        bound = n not in listed and not any(a <= s < b for a, b in ranges) and (
            _BOUND_BEFORE.search(before) or _CMP_BEFORE.search(before) or _BOUND_AFTER.match(t, e))
        if (_denies(_words_before(before), _NEG_WORDS) or bound or _REJ_AFTER.match(t, e)
                or (denied_end is not None and _DENIED_WITH.fullmatch(t, denied_end, s))):
            rejected += 1
            denied_end = e
        elif var and _other_unknown(before, var):
            others += 1
            denied_end = None
        else:
            denied_end = None
            continue
        out.append(t[pos:s])
        out.append(_STRUCK * (e - s))
        pos = e
    if not out:
        return t, 0, 0
    out.append(t[pos:])
    return "".join(out), rejected, others


# An unknown and the value given to it: a single letter, a sign or word of assignment, the value.
# Every spelling of the statement is read alike (review of 2026-12-07: only "=" and "≡" were
# known, so "y = 7" was no answer for x while "y: 7", "y is 7", "y := 7", "y → 7" passed as x = 7,
# and the right answer "x = 7, y = 5" passed while "x: 7, y: 5" and "x is 7 and y is 5" failed
# for naming two values).
_ASSIGNED = re.compile(
    r"(?<![A-Za-z])([A-Za-z])\s*(?::=|==|=>|->|[=≡≈≅→⇒⟹:—]|(?<![A-Za-z])(?:is|was|equals?|being)(?![A-Za-z]))\s*[-+]?\s*$", re.I)


def _other_unknown(before, var):
    m = _ASSIGNED.search(before)
    return bool(m) and m.group(1).lower() != str(var).lower()


def _op_before(t, s):
    """An arithmetic sign stands right in front of the number that starts at s."""
    q = s - 1
    while q >= 0 and t[q] in " \t":
        q -= 1
    if q < 0:
        return False
    c = t[q]
    if c in "*×·÷^%/":
        return True
    if c == "{":
        # 27^{176}, x_{1}; and the numerator or denominator of a fraction of fractions:
        # "\frac{1/4}{19/36} = \frac{9}{19}" (a \frac of two plain numbers is one value token)
        if q > 0 and t[q - 1] == "}":                 # "...}{19/36}": the brace group in front must be \frac's first
            depth = 0
            for p in range(q - 1, max(-1, q - 200), -1):
                depth += (t[p] == "}") - (t[p] == "{")
                if depth == 0:
                    return t.endswith("\\frac", 0, p)
            return False
        return q > 0 and (t[q - 1] in "^_" or t.endswith("\\frac", 0, q))
    if c in "+-":
        r = q - 1
        while r >= 0 and t[r] in " \t":
            r -= 1
        if r < 0:
            return False                              # a sign at the head of the line
        d = t[r]
        if d.isdigit() or d in ")]}":
            return True
        if not d.isalpha():
            return False                              # "= -7", "(-7": a sign
        if c == "+":
            return True
        a = r
        while a >= 0 and t[a].isalpha():
            a -= 1
        if r - a == 1:
            return True                               # "x - 3": a variable
        while a >= 0 and t[a] in " \t":
            a -= 1
        return a >= 0 and t[a].isdigit()              # "131 liters - 35": a unit behind a number
    return c.isalpha() and _OP_WORD_BEFORE.search(t, max(0, s - 16), s) is not None


def _paren_groups(t):
    """[(open, close)] of the outermost balanced (...) groups of t, left to right. One pass."""
    stack, pairs = [], []
    for m in re.finditer(r"[()]", t):
        if m.group() == "(":
            stack.append(m.start())
        elif stack:
            pairs.append((stack.pop(), m.start()))
    # `pairs` is in the order the groups close. Walking it backwards, a group that closes in front
    # of the last outermost group found is itself outermost; every other one lies inside it.
    outer, limit = [], len(t)
    for a, b in reversed(pairs):
        if b < limit:
            outer.append((a, b))
            limit = a
    outer.reverse()
    return outer


def _drop_parentheticals(t, groups=None):
    """t with every balanced (...) group replaced by one space, nested groups included; a bracket
    without a partner stays where it is.

    One pass. It used to be a loop of re.sub(r"\\([^()]*\\)", " ", t) that peeled one nesting level
    per round, so the time grew with the square of the depth: 0.06 s of CPU for a committed line
    of 4,000 nested brackets, sixteen times that for 16,000."""
    if groups is None:
        groups = _paren_groups(t)
    if not groups:
        return t
    out, pos = [], 0
    for a, b in groups:
        out.append(t[pos:a])
        out.append(" ")
        pos = b + 1
    out.append(t[pos:])
    return "".join(out)


def _inline_parentheticals(t):
    """t with the brackets of every parenthetical that is NOT an aside overwritten, so that what
    it holds is read as part of the line (the text keeps its length):

      a self-correction   "96 (no wait, 87)" is "96, no wait, 87" in brackets. Set aside, it
                          left the line passing for 96 - the auditor's probe in another place.
      part of a formula   an arithmetic or relation sign, or another bracket, stands right next
                          to it: "(1/4) / (19/36) = 9/19", "x = (39 - 25)/2 = 7", "27^(176) mod
                          1000", "2(7) + 5(5) = 39" (a bracket glued to what is in front of it
                          is a multiplication). Its numbers are operands, and the line rule
                          sees them as that; "96 - (35)" is then an expression left unevaluated
                          (with the bracket set aside it read 96).

    Every other parenthetical is an aside: _line_value sets it aside and _paren_second reads it.
    Called for lines of at most MAX_LINE characters (the test of what stands next to a bracket
    looks past the brackets beside it)."""
    chars, stack = None, []
    for m in re.finditer(r"[()]", t):
        if m.group() == "(":
            stack.append(m.start())
            continue
        if not stack:
            continue
        a, b = stack.pop(), m.start()
        if _PAREN_CORRECTS.match(t, a + 1, b):
            left = ","
        elif _SIGN_BEHIND.match(t, b + 1) or _SIGN_IN_FRONT.search(t, max(0, a - 40), a):
            left = "*" if a and (t[a - 1].isalnum() or t[a - 1] in ")]") else " "
        else:
            continue
        if chars is None:
            chars = list(t)
        chars[a], chars[b] = left, " "
    return t if chars is None else "".join(chars)


def _same(a, b, fraction):
    """Two value tokens state one value. On a fraction test a decimal or a percentage is the same
    value as the other token when it is that token ROUNDED (or cut off) to the places it is
    written with, two or more: "9/19 = 0.4737", "9/19, about 47%", "0.47 or 0.4737".
    (Until the review of 2026-12-07 "within 0.005 of each other" was enough, so "9/19 or 0.478"
    and "0.4737 or 0.477" - two different answers - were read as one value written twice.)"""
    if abs(a[2] - b[2]) < 1e-9:
        return True
    if not fraction or abs(a[2] - b[2]) > 0.005:
        return False
    return _rounding_of(a, b) or _rounding_of(b, a)


def _rounding_of(r, x):
    """The token r is a decimal or a percentage, and it is the value of x rounded or cut off to
    the decimal places r is written with (as a part of 1: "47.4%" has three)."""
    if _is_ratio(r) or len(r[3]) > 20:                # (a longer run of digits is no rounding; and this is called per token)
        return False
    m = re.fullmatch(r"-?(?:\d+(?:\.(\d+))?|\.(\d+))(%?)", r[3])      # ".4737": a leading point (2026-12-11)
    if not m:
        return False
    places = len(m.group(1) or m.group(2) or "") + (2 if m.group(3) else 0)
    if not 2 <= places <= 12:                         # (beyond 12 places only the same number is the same value)
        return False
    scaled = x[2] * 10 ** places
    # Cut off TOWARDS ZERO: the small step that guards against a float just under a whole number
    # carries the sign of the value. With +1e-9 for a negative value int() cut -500 (from -1/2) to
    # -499, and "-1/2 or -0.499" passed as one value written twice (external audit of 2026-12-11, 6.2).
    return min(abs(r[2] * 10 ** places - round(scaled)),
               abs(r[2] * 10 ** places - int(scaled + (1e-9 if scaled >= 0 else -1e-9)))) < 1e-6


def _is_ratio(tok):
    return "/" in tok[3] or "frac" in tok[3]


def _list_runs(t, toks):
    """[(i, j)]: toks[i..j] are three or more numbers separated by nothing but commas, "and", "or"."""
    runs, i = [], 0
    while i < len(toks):
        j = i
        while j + 1 < len(toks) and _LIST_SEP.fullmatch(t, toks[j][1], toks[j + 1][0]):
            j += 1
        if j - i >= 2:
            runs.append((i, j))
        i = j + 1
    return runs


def _unit(t, end):
    """The noun right behind the number that ends at `end` ("96 liters" -> "liter"), or None."""
    m = _UNIT_AFTER.match(t, end)
    if not m or m.group(1).lower() in _NOT_A_UNIT:
        return None
    word = m.group(1).lower()
    return word[:-1] if len(word) > 3 and word.endswith("s") else word


def _second_value(t, toks, tok, fraction):
    """None when the line t commits to the value token `tok` alone (rule 6), else why it does not.
    toks: every value token of t; tok: the one the line is read as."""
    others = [i for i, o in enumerate(toks) if not _same(o, tok, fraction)]
    if not others:
        return None                                   # one value, however often it is written
    vi = next((i for i, o in enumerate(toks) if o[0] == tok[0]), None)
    if vi is None:
        return SEVERAL                                # (not reached: _pick returns a token of t)
    # the value read is itself an operand: "131 - 35", "x = 14 - 7", "2^10" state no result
    if _OP_AFTER.match(t, tok[1]) or _op_before(t, tok[0]):
        return "an expression, not a value"
    spans = [m.span() for m in _RANGE.finditer(t)]
    if any(a <= tok[0] < b for a, b in spans):
        return "a range, not a value"
    # lists of three or more that the value read is not part of: "one of 3, 5, or 7 is 659"
    listed, blank = set(), []
    for i, j in _list_runs(t, toks):
        if not any(k == vi or _same(toks[k], tok, fraction) for k in range(i, j + 1)):
            listed.update(range(i, j + 1))
            blank.extend((toks[k][1], toks[k + 1][0]) for k in range(i, j))
    # a hedge next to a second value. Where the line opens with its value, only what follows the
    # value counts ("maybe 7, since 2*7 + 5*5 = 39" commits to 7); the "or" of such a list is none.
    probe = t
    for a, b in reversed(blank):
        probe = probe[:a] + "," + " " * (b - a - 1) + probe[b:]
    first = next(i for i, o in enumerate(toks) if _same(o, tok, fraction))
    if _HEDGE.search(probe, toks[first][0] if first == 0 else 0):
        return "a hedge next to a second value"
    # every other value must be visibly something else than a second answer
    return _unexplained(t, toks, others, _unit(t, tok[1]), listed, spans)


def _unexplained(t, toks, others, unit, listed, spans=None):
    """SEVERAL when one of the value tokens toks[i], i in `others`, is not visibly something else
    than a second answer (the table of rule 6), else None.

    t is a committed line or one of its parentheticals. unit: what the value the line is read as
    is counted in ("96 liters" -> "liter"), or None; listed: indices of tokens in a list of three
    or more that the value read is not part of; spans: the ranges of t ("from 1 to 1213")."""
    if spans is None:
        spans = [m.span() for m in _RANGE.finditer(t)]
    reasons = []
    for r in _REASON.finditer(t):
        stop = _REASON_END.search(t, r.end())
        reasons.append((r.end(), stop.start() if stop else len(t)))
    operand = [False] * len(toks)
    for i, o in enumerate(toks):
        s, e = o[0], o[1]
        # x2, B1, S_3: part of a name. (An underscore with nothing in front of it is emphasis, not a
        # subscript: "96 _87_" names 87 - it was taken for part of a name, and the line passed for 96.)
        named = s > 0 and (t[s - 1].isalpha() or (t[s - 1] == "_" and s > 1 and t[s - 2].isalnum()))
        operand[i] = bool(named or _COEFF_AFTER.match(t, e) or _OP_AFTER.match(t, e) or _op_before(t, s))
    kind = [None] * len(toks)
    for i in others:
        s, e = toks[i][0], toks[i][1]
        before = t[max(0, s - 60):s]
        if operand[i]:
            kind[i] = "calc"
        elif i and (operand[i - 1] or kind[i - 1] == "calc") and _RESULT_GAP.fullmatch(t, toks[i - 1][1], s):
            kind[i] = "calc"                          # what a calculation comes to: "2x = 14"
        elif (i in listed or any(a <= s < b for a, b in spans) or _ADJ_AFTER.match(t, e)
              or (_IDENT.search(before) and toks[i][3].isdigit()) or _OUT_OF.search(before)
              or (_DEFINITE.search(before) and _NOUN_AFTER.match(t, e))
              or (_GOVERNED.search(before) and _unit(t, e) not in (None, unit))):
            kind[i] = "sub"
        elif _CLAIM.search(before):
            return SEVERAL                            # "... because the answer is 35"
        elif any(a <= s < b for a, b in reasons):
            kind[i] = "sub"                           # inside the reason
        else:
            # Two excuses stood here until the review of 2026-12-07, and both let a second ANSWER
            # through; no stored row needed either (the stored rows that pass with a second number
            # are explained by the branches above), so they are gone, not narrowed:
            #   * a number behind a "numbered thing" and a comma / "and" / "or" was taken for one
            #     more of them ("houses 3 and 5") - also in "96 in case 1, 87 in case 2", "96 at
            #     stage 1, 87" and "96 liters after 5 minutes, 87";
            #   * a number in front of the value read, with a relation sign anywhere between the
            #     two, was taken for part of the sentence that states the value ("after 16 steps
            #     we find n = 411", which is a count after a preposition anyway) - also in "It is
            #     87. It is 96.", "x = 87 x = 96" and "Result 87, the tank holds 96": the LAST of
            #     two stated values won.
            return SEVERAL
    return None


def _paren_second(t, groups, tok, fraction, var, unit):
    """Why a parenthetical of t offers a second answer, or None.

    A parenthetical qualifies the answer and is set aside before the line is read - but what it
    holds is read by the rule of the line (review of rule 6, 2026-12-07; until then a
    parenthetical failed the line only when it held a hedge word or was nothing but another
    value, so "96 (it is 87)", "96 (87 also works)" and "96 (next: 87)" passed for 96). Only a
    parenthetical that names a value OTHER than the one the line is read as matters; the value
    again, its rounding on a fraction test, a value the parenthetical denies ("(not 87)") and the
    value of another unknown ("(y = 5)", when the test names its own) are not other values.
    Such a parenthetical fails the line
      * when it offers an alternative: "(or 140 if mirror images are identified)", "(could be 35)",
        "(140 if reflections count)";
      * when one of its other values is not visibly something else than a second answer, by the
        table of rule 6 (_unexplained): "(35)", "(= 35)", "(it is 35)", "(35 also works)" fail;
        "(11 + 120 - 35)", "(mod 1000)", "(after 11 minutes)", "(out of 1213)", "(since 2*7 +
        5*5 = 39)" do not.
    (A parenthetical that OPENS with a self-correction - "(no wait, 87)" - is not an aside at
    all: _line_value reads it as part of the line.)
    tok: the value token the line is read as; unit: what it is counted in (_unit), or None."""
    for a, b in groups:
        p = t[a + 1:b]
        vals = _values(p)
        if not vals:
            continue
        p, rejected, foreign = _strike(p, vals, var)
        if rejected or foreign:
            vals = _values(p)
            if foreign and (_PAREN_OPENS_HEDGE.match(p) or _PAREN_HEDGE_WORD.search(p)):
                # the value of another unknown next to a hedge, as on the line itself (_one_value): "x = 7 (or y = 5)"
                return SEVERAL + " (the parenthetical offers an alternative)"
        others = [i for i, v in enumerate(vals) if not _same(v, tok, fraction)]
        if not others:
            continue
        if _PAREN_OPENS_HEDGE.match(p) or _PAREN_COND.search(p):
            return SEVERAL + " (the parenthetical offers an alternative)"
        probe, listed = p, set()
        for i, j in reversed(_list_runs(p, vals)):
            if not any(_same(vals[k], tok, fraction) for k in range(i, j + 1)):
                listed.update(range(i, j + 1))        # a list the value read is not part of
            for k in range(j - 1, i - 1, -1):
                x, y = vals[k][1], vals[k + 1][0]
                probe = probe[:x] + "," + " " * (y - x - 1) + probe[y:]
        if _PAREN_HEDGE_WORD.search(probe):
            return SEVERAL + " (the parenthetical offers an alternative)"
        if _unexplained(p, vals, others, unit, listed):
            return SEVERAL + " (a second value in parentheses)"
    return None


# Marks, in the line around a box, where the value read out of the box stands (see read_value).
_BOX_OPEN, _BOX_CLOSE = "", ""
# an ordered pair of unknowns and its values: "(x, y) = (7, 5)"
_PAIR = re.compile(r"\(\s*([A-Za-z])\s*,\s*([A-Za-z])\s*\)\s*=\s*\(\s*(-?" + _NUM + r"(?:\s*/\s*" + _NUM + r")?)\s*,\s*(-?"
                   + _NUM + r"(?:\s*/\s*" + _NUM + r")?)\s*\)")


def _one_value(t, var, fraction, asides=()):
    """(token, None, unit): the one value the line t commits to, and what it is counted in
    (_unit: "96 liters" -> "liter", or None); (None, why, None): it holds values but does not
    commit to one of them; (None, None, None): it holds no value at all.
    asides: what the parentheticals hold that were set aside before t was read (rule 7 looks
    there for an exact spelling of a value that t gives approximately).

    A value between the marks _BOX_OPEN / _BOX_CLOSE is the one the line is read as (it came out
    of the line's box); without marks _pick decides."""
    t = _after_correction(t, _last_value_at(t))
    # "2x = 14, so x = 7": what follows the last "so / thus / therefore" is the conclusion, and
    # what stands in front of it is how the model got there.
    concl = None
    for concl in _THEREFORE.finditer(t):
        pass
    if concl is not None and _values(t[concl.end():]):
        t = t[concl.end():]
    box = (t.find(_BOX_OPEN), t.find(_BOX_CLOSE))
    if box[0] >= 0 or box[1] >= 0:
        t = t.replace(_BOX_OPEN, " ").replace(_BOX_CLOSE, " ")       # same length: positions stay
    toks = _values(t)
    if not toks:
        return None, None, None
    if len(t) > MAX_LINE:
        if all(abs(v[2] - toks[0][2]) < 1e-9 for v in toks):
            return toks[0], None, None
        return None, SEVERAL + ": the final line runs on for more than %d characters" % MAX_LINE, None
    first = toks[0][0]
    t, rejected, foreign = _strike(t, toks, var)
    if rejected or foreign:
        toks = _values(t)
        if not toks:
            if rejected:
                return None, "no value: the line rejects the only value it names", None
            return None, "no value for %s: the line gives another unknown" % var, None
        if foreign and _HEDGE.search(t, first):
            # The value of another unknown is no second answer ("x = 7, y = 5") - unless a hedge
            # stands behind the first value of the line: "y = 5 or 7", "x = 7 or y = 7" offer two
            # readings, and with the other unknown's value set aside the line read 7 as if
            # nothing else had been said (review of 2026-12-07; like every hedge, it counts next
            # to a second value only: "maybe x = 7, y = 5" opens with its hedge and passes).
            return None, "a hedge next to a second value", None
    if 0 <= box[0] < box[1]:
        tok = next((o for o in toks if box[0] < o[0] < box[1]), None)
        if tok is None:                                # "not \boxed{42}": the line rejects its own box
            return None, "no value: the line rejects the value in its box", None
    else:
        tok = _pick(t)
    why = _second_value(t, toks, tok, fraction)
    if not why and _approximate(t, toks, tok, fraction) and not _exact_in_aside(asides, tok, fraction, var):
        why = APPROXIMATE                             # rule 7: "approximately 96", "~96", "96 or so"
    return (None, why, None) if why else (tok, None, _unit(t, tok[1]))


def _open_angles(t):
    """t with the angle brackets that stand around something replaced by blanks: "<96>",
    "<X>961</X>" - the prompt's angle brackets kept around the answer (41 stored rows) are
    brackets. What is left of "<" and ">" after this is a comparison sign."""
    if "<" not in t:
        return t
    for _ in range(2):                                # twice: "<<96>>"
        t = _ANGLE_PAIR.sub(lambda m: _GAP + m.group(1) + _GAP, t)
    return t.replace(_GAP, " ")


def _line_value(text, percent, var, fraction):
    """((value, shown), None) for one stretch of text without boxes, or (None, why / None)."""
    t = _open_angles(_plain(text))
    if not percent:
        t = re.sub(r"(?<=\d)\s*%(?!\s*\d)", " ", t)
    if var and len(t) <= MAX_LINE:
        # "(x, y) = (7, 5)" says x = 7 and y = 5
        t = _PAIR.sub(lambda m: " %s = %s , %s = %s " % (m.group(1), m.group(3), m.group(2), m.group(4)), t)
    # Parentheticals and a modulus qualify the answer, they are not it:
    # "961 (mod 1000)", "411 (= 37*11 + 4)", "27^176 = 961 mod 1000".
    # ... unless the brackets hold a self-correction or part of a formula (_inline_parentheticals),
    # or nothing but a word of approximation ("96 (approx.)", "96 [approx.]": _mark_approx_asides,
    # rule 7; "*about* 96": _open_approx_emphasis).
    if len(t) <= MAX_LINE:
        if "*" in t or "_" in t:
            t = _open_approx_emphasis(t)
        if "(" in t or "[" in t:
            t = _inline_parentheticals(_mark_approx_asides(t))
    groups = _paren_groups(t)
    asides = [t[a + 1:b] for a, b in groups] if len(t) <= MAX_LINE else ()
    bare = _drop_parentheticals(t, groups)
    # (one \s* in front of the optional brace, not one on each side of it: with two, "mod" and a
    # long run of blanks that no number follows was split between them in every possible way)
    bare = re.sub(r"\bmod\s*(?:\{\s*)?\d+\s*\}?", " ", bare)
    for cand in ((bare, t) if bare != t else (t,)):
        tok, why, unit = _one_value(cand, var, fraction, asides if cand is bare else ())
        if tok is None:
            if why:
                return None, why
            continue                                  # no value outside the brackets: read them too
        if cand is bare and groups:
            if len(t) <= MAX_LINE:
                why = _paren_second(t, groups, tok, fraction, var, unit)
            else:                                     # too long to examine: its brackets must not name another value
                why = None if all(_same(v, tok, fraction) for v in _values(t)) else \
                    SEVERAL + ": the final line runs on for more than %d characters" % MAX_LINE
            if why:
                return None, why
        return (tok[2], tok[3]), None
    return None, None


def _with_line_below(answer, read, same, several):
    """Read a committed answer that may carry the line below the final line (committed_answer puts
    it behind a line break) -> what `read` returns: (answer, None) or (None, why / None).

    read(text) reads one line; same(a, b) says whether two answers it returned are one answer;
    `several` is the reason for a line that names more than one.
      * A line below that OPENS with a self-correction or with a rejection ("No wait, it is 87.",
        "That is wrong, 87.") is the final line going on: the two are read as one line, with
        everything that holds for a correction on the line itself.
      * Any other line below can only ADD to the final line, never stand in for it. The final
        line must commit to its answer by itself; read together with the line below it must
        still commit to that answer and no other. So "35" / "Result: 96" names two answers - read
        as one line it would state 96, the value after the last relation sign - and "x =" /
        "7" has no answer on its final line.
    """
    answer = _spell_out_not(answer)
    line, sep, below = answer.partition("\n")
    if not sep:
        return read(answer)
    joined = line + " ; " + below
    if _BELOW_CONTINUES.match(below):
        return read(joined)
    alone, why = read(line)
    if alone is None:
        return None, why
    both, why = read(joined)
    if both is None:
        return None, why or several
    return (alone, None) if same(alone, both) else (None, several)


def read_value(answer, percent=True, var=None, fraction=False):
    """((value, shown), None) - the ONE value the committed answer states - or (None, why); why is
    None when it holds no value at all. The committed answer is the final line, and with it the
    line below when committed_answer handed one over (_with_line_below).
    """
    return _with_line_below(answer, lambda text: _read_value(text, percent, var, fraction),
                            lambda a, b: _same((0, 0) + a, (0, 0) + b, fraction), SEVERAL)


def _read_value(answer, percent, var, fraction):
    """read_value for one line: ((value, shown), None) or (None, why / None).

    percent=True reads "47.4%" as 0.474 - right for a probability (fraction tests). Numeric tests
    pass percent=False and get the number as written, which is what the pre-audit grader did: for
    a test whose expected value is 25 the answer "25%" must stay 25, not become 0.25.
    var: the unknown the test asks for, if it names one ("x"): the value of another unknown on the
    line is then not a second answer, and not the answer.
    fraction: a rounded decimal next to a fraction is the same value written twice.

    A box is the answer (see _unbox) - and since rule 6 the line around it must not state
    something else ("\\boxed{96} or 87"); a line with several boxes is read as a whole. A
    self-correction behind the box that takes the box back commits to the value after it
    ("\\boxed{96}, no wait, 87" reads 87, with SELF_CORRECTION_STANDS; since 2026-12-11; only
    such a correction since 2026-12-12: _takes_box_back).
    """
    boxes = len(_BOX.findall(answer))
    box = _last_box(answer) if boxes == 1 else None
    if box is None:
        return _line_value(_open_boxes(answer) if boxes > 1 else answer, percent, var, fraction)
    got, why = _line_value(box[2], percent, var, fraction)
    if got is None:
        return None, why
    # the line around the box, with the value read out of the box marked as the one it states
    around = answer[:box[0]] + " " + _BOX_OPEN + got[1] + _BOX_CLOSE + " " + answer[box[1]:]
    seen, why = _line_value(around, percent, var, fraction)
    if seen is None:
        return None, why or SEVERAL
    if not _same((0, 0) + seen, (0, 0) + got, fraction):
        # "\\boxed{96}, no wait, 87": a self-correction BEHIND the box commits to the value after it,
        # as it does on a line without a box ("96, no wait, 87" reads 87) - the line around the box
        # was read through _after_correction already, so `seen` is that value. Until the external
        # audit of 2026-12-11 (6.2) the line failed as "several values" whichever value was expected.
        # Only a correction that takes the box back (_takes_box_back): "\\boxed{96} (wait, 87 was my
        # first guess)" passed for 87 with the first version of the fix (review of 2026-12-12).
        if SELF_CORRECTION_STANDS and _takes_box_back(answer, box[1], seen, percent):
            return seen, None
        return None, SEVERAL + ": the line goes on to state %s after its box" % seen[1]
    return got, None


# What may stand between a correction behind a box and the value it puts in place of the box: a
# few words that state the value anew, and nothing else (_takes_box_back)
_BOX_TAKEBACK_LEAD = re.compile(
    r"[\W_]*(?:(?:(?:it|that|this)(?:['’]s|\s+is)|(?:it\s+)?(?:should|must)\s+be"
    r"|the\s+(?:(?:correct|right|real|final)\s+)?answer\s+is)[\W_]*)?", re.I)
_WORD_CHAR = re.compile(r"[^\W_]")
# A question mark behind the correction makes it a question, not a take-back (_takes_box_back);
# also the full-width one
_QUESTION_MARK = re.compile(r"[?\N{FULLWIDTH QUESTION MARK}]")


def _takes_box_back(answer, end, seen, percent):
    """True when the text behind the box that ends at `end` is ONE self-correction that takes the box
    back and puts the value `seen` in its place: nothing but punctuation between the box and the
    correction, and behind the correction nothing but that value - at most after a lead of
    _BOX_TAKEBACK_LEAD ("it is", "the answer is") - and punctuation.
    "\\boxed{96}, no wait, 87", "\\boxed{96} (no wait, 87)", "\\boxed{96}, actually it is 87." do;
    "\\boxed{96} (wait, 87 was my first guess)", "\\boxed{96}. Wait, 87 was the old figure",
    "\\boxed{96} -- wait, I first got 87" and "\\boxed{96} (sorry, the previous draft said 87)" do
    not: there the text behind the correction says what the other value was, and the line fails as
    several values whichever of the two is expected, as on 931675d (review of 2026-12-12: the first
    version of the fix, 2026-12-11, let any correction word behind the box commit to the value after
    it, and those lines passed for 87). Nor does a correction with a question mark behind it:
    "\\boxed{96}, wait, 87?" and "\\boxed{96} (no wait, 87)?" ask whether it is 87 and fail as
    several values, as on 931675d (from the first version of the fix on they passed for 87; closed
    on 2026-12-12). Anything in doubt is no take-back - the line then fails."""
    if len(answer) - end > MAX_LINE:
        return False
    m = _CORRECTION.search(answer, end)
    if m is None or _WORD_CHAR.search(answer, end, m.start()):
        return False
    rest = _plain(answer[m.end():])
    if _QUESTION_MARK.search(rest):
        return False                                            # "\\boxed{96}, wait, 87?": a question
    if not percent:
        rest = re.sub(r"(?<=\d)\s*%(?!\s*\d)", " ", rest)      # as _line_value reads it
    vals = _values(rest)
    if len(vals) != 1 or abs(vals[0][2] - seen[0]) >= 1e-9:
        return False                                            # (a sign in front of it is punctuation here)
    return bool(_BOX_TAKEBACK_LEAD.fullmatch(rest, 0, vals[0][0])) and not _WORD_CHAR.search(rest, vals[0][1])


def stated_value(answer, percent=True, var=None, fraction=False):
    """(value, shown) the committed line states, or None - also when it states several (rule 6)."""
    return read_value(answer, percent, var, fraction)[0]


# Words that deny the label behind them, looked for in the three words in front of it. Contractions
# and "cannot" arrive spelt out (_spell_out_not), "non-knight" arrives as "non knight".
_NEGATION = {"not", "never", "no", "nor", "neither", "than", "instead", "except", "non", "opposite"}


# Words that may stand between two labels joined by "or": "the nurse or the pilot", "knight/knave".
_OR_FILLER = {"or", "nor", "/", "a", "an", "the", "either"}


def _joined_by_or(between):
    return (bool(between) and ("or" in between or "nor" in between or "/" in between)
            and _OR_FILLER.issuperset(between))


# ... and between a denied label and the next one that the denial covers as well: "not the nurse and the pilot"
_AND_FILLER = {"and", "a", "an", "the"}
# conjunctions that open a clause of its own when the question is whose label it is (`subject`)
_CLAUSE_WORDS = {"and", "while", "whilst", "whereas", "but", "though", "although"}


# Words that hedge between two labels: "knight, maybe knave", "knight if Ari lies, otherwise knave".
# (Contrast words are not among them: "Fi is a knight, while Bo is a knave" is a full solution.)
_LABEL_HEDGE = {"or", "nor", "either", "maybe", "perhaps", "possibly", "alternatively", "otherwise", "else",
                "unless", "if", "whether", "might", "could"}
# ... and, where a self-correction does not stand (SELF_CORRECTION_STANDS off), the words of one
_LABEL_TAKEBACK = {"wait", "actually", "sorry", "correction", "corrected", "oops", "nope", "rather"}
_LABEL_REASON = {"since", "because"}
_LABEL_CLAIM = {"answer", "result", "solution", "choice", "option"}
_STOPS = ("|", "!", "/")              # clause marks in the token stream: soft, hard (; . ! ?), slash
SEVERAL_LABELS = "several labels"
# `subject` tests: the one label of the line is said of somebody else ("Ben is the chef")
NOT_THE_SUBJECT = "no label for %s: the line says its label of another"
_ARTICLES = frozenset(("a", "an", "the"))
_NAME_RUN = 8                         # how many clauses of nothing but names are looked at on each side of a label


def _hedged(between):
    """The words between two labels make them alternatives of each other."""
    if _joined_by_or(between):
        return True
    words = _LABEL_HEDGE if SELF_CORRECTION_STANDS else _LABEL_HEDGE | _LABEL_TAKEBACK
    return not words.isdisjoint(between)


def _line_label(text, labels, same, subject, others):
    """(label, None) - the one label the stretch of text asserts - or (None, why / None)."""
    t = text.lower().replace("_", " ")
    keys = sorted(((re.sub(r"[^a-z0-9 ]", " ", l.lower().replace("_", " ")).split(), l) for l in labels),
                  key=lambda kl: -len(kl[0]))
    spelt = "|".join(r"[^a-z0-9]+".join(map(re.escape, key)) for key, _ in keys if key)
    if spelt:
        named = re.compile(r"(?<![a-z0-9])(?:%s)(?![a-z0-9])" % spelt)
        if SELF_CORRECTION_STANDS:
            last = -1
            for m in named.finditer(t):
                last = m.start()
            t = _after_correction(t, last)
        # A label the line rejects AFTER naming it is denied like one that follows "not": "knave is
        # impossible, so knight" states knight, "knight? No." and "knight, which is wrong" state
        # nothing (until the review of rule 6 only a denial in FRONT of a label was seen, so the
        # first of these failed for naming two labels and the other two passed as knight).
        out, pos = [], 0
        for m in named.finditer(t):
            if _LABEL_REJ_AFTER.match(t, m.end()):
                out.append(t[pos:m.start()])
                out.append(" not ")
                pos = m.start()
        if out:
            out.append(t[pos:])
            t = "".join(out)
    t = re.sub(r"\b(?:anything|anyone|anybody|everyone|everybody|all|any)\s+but\b", " not ", t)   # "anything but a knight"
    t = re.sub(r"≠|!=|=/=", " not ", t)             # "Fi ≠ knight"
    t = re.sub(r"[,:()\[\]{}|]", " | ", t)               # clause boundaries stop a negation
    t = re.sub(r"[;.!?]", " ! ", t)                      # ... and these end a sentence as well
    t = t.replace("/", " / ")                            # so does a slash, and it is an "or" as well
    toks = re.sub(r"[^a-z0-9|!/ ]", " ", t).split()
    hits = []                                            # (start, end, label, negated), left to right
    prev_end = 0
    for i in range(len(toks)):
        for key, label in keys:
            if key and toks[i:i + len(key)] == key:
                # the three words in front of the label, as far back as its clause and the label
                # before it reach: in "not knave but knight" the denial is knave's. (The look-back
                # ran across the label in front: that line named no label at all, and "knight" /
                # "Not knight but knave." on the line below read knight.)
                window = []
                for tk in reversed(toks[max(prev_end, i - 3):i]):
                    if tk in _STOPS:
                        break
                    window.append(tk)
                hits.append((i, i + len(key), label, _denies(window, _NEGATION)))
                prev_end = i + len(key)
                break
    asserted = []                     # (start, end, label) of every label the line asserts
    denied_end, denied_how = None, None   # where the last label that was NOT asserted ends, and why
    alternatives = False              # the line offered two labels as alternatives of each other
    k = 0
    while k < len(hits):
        start, end, label, negated = hits[k]
        if not negated and denied_end is not None:
            between = toks[denied_end:start]
            if (_joined_by_or(between) or (denied_how == "hedge" and _hedged(between))
                    or (denied_how == "negation" and "and" in between and _AND_FILLER.issuperset(between))):
                negated = True        # "... or the pilot", "not the nurse and the pilot": shares the fate of the label before it
        if not negated and k + 1 < len(hits):
            nstart, nend, nlabel, nneg = hits[k + 1]
            if (not nneg and same.get(nlabel, nlabel) != same.get(label, label)
                    and _hedged(toks[end:nstart])):
                denied_end, denied_how = nend, "hedge"    # "A or B": neither is asserted
                alternatives = True
                k += 2
                continue
        if not negated:
            asserted.append((start, end, label))
            denied_end, denied_how = None, None
        else:
            denied_end = end
            if hits[k][3]:
                denied_how = "negation"                   # denied in its own right, not by association
        k += 1
    whose = None                      # whose[n], when the test names whom it asks about: is asserted[n]
    if subject and asserted:          #   said of the subject (True), of somebody else (False), or of nobody named (None)
        names = {str(o).lower(): False for o in (others or ())}
        names[str(subject).lower()] = True
        where = [i for i, tk in enumerate(toks) if tk in names]          # ascending
        asked = [0]                                                       # asked[n]: mentions of the subject among where[:n]
        for i in where:
            asked.append(asked[-1] + (1 if names[toks[i]] else 0))
        # A clause ends at a clause mark - and, for this question, at a conjunction: in "Bo is a
        # knave and Fi is a knight" each half has its own name.
        stops = [i for i, tk in enumerate(toks) if tk in _STOPS or tk in _CLAUSE_WORDS]

        def clause(c):
            """Token span of clause c: what stands between stops[c - 1] and stops[c]."""
            return (stops[c - 1] + 1 if c else 0), (stops[c] if c < len(stops) else len(toks))

        def named_in(a, b):
            """Of toks[a:b]: None if it names nobody, else whether it names the subject."""
            n0, n1 = bisect.bisect_left(where, a), bisect.bisect_left(where, b)
            return None if n0 == n1 else asked[n1] > asked[n0]

        def said_of(start, end):
            c = bisect.bisect_left(stops, start)                          # the label's own clause
            a, b = clause(c)
            who = named_in(a, b)
            if who is not None:
                return who                                # "Ben is the chef", "The chef is Ada"
            if (b - a) - (end - start) > 2 or not _ARTICLES.issuperset(toks[a:start] + toks[end:b]):
                return None                               # the clause says more than the label: nothing is known
            # The label is all its clause holds. It is said of the name next to it when the clause
            # next to it - across marks that do not end a sentence - is nothing but names, or one
            # name in the possessive: "Chef: Ben", "Ben: chef", "chef (Ben)", "Knave: Bo, Cy",
            # "Ben's job: chef". Of the subject, if it is among them.
            found = None
            for step in (-1, 1):
                k = c
                for _ in range(_NAME_RUN):
                    edge = k - 1 if step < 0 else k       # the stop between clause k and the next one that way
                    if not 0 <= edge < len(stops) or toks[stops[edge]] == "!":
                        break
                    k += step
                    x, y = clause(k)
                    if x == y:
                        continue                          # two marks in a row
                    if y - x > 4:
                        break
                    rest = [tk for tk in toks[x:y] if tk not in _ARTICLES]
                    if not rest or not (all(tk in names for tk in rest) or (
                            rest[0] in names and rest[1:2] == ["s"] and len(rest) <= 3 and rest[-1] not in names)):
                        break
                    if named_in(x, y):
                        return True
                    found = False
            return found
        whose = [said_of(a[0], a[1]) for a in asserted]

    def spelling(label):
        return same.get(label, label)
    distinct = []
    for _, _, label in asserted:
        if spelling(label) not in [spelling(d) for d in distinct]:
            distinct.append(label)
    if len(distinct) > 1:
        # "chef, since Ben is the actor": a label inside the reason given for the first one
        # (whoever it is said of: "knight, since assuming Fi is a knave leads to a contradiction")
        first_end = asserted[0][1]
        reasons = [i for i, tk in enumerate(toks) if tk in _LABEL_REASON and i >= first_end]
        ends = [i for i, tk in enumerate(toks) if tk == "!"]
        keep = []
        for start, end, label in asserted:
            k = bisect.bisect_left(reasons, start)
            in_reason = False
            if k:
                r = reasons[k - 1]
                in_reason = (bisect.bisect_left(ends, start) == bisect.bisect_left(ends, r)
                             and _LABEL_CLAIM.isdisjoint(toks[max(r, start - 4):start]))
            if not in_reason and spelling(label) not in [spelling(d) for d in keep]:
                keep.append(label)
        distinct = keep
    if len(distinct) == 1:
        # The test names whom it asks about, and every time the line names this label it says it
        # of somebody else: no answer ("Ben is the chef", "Chef: Ben"). The names are never an
        # EXCUSE: two different labels fail the line whoever they are said of (review of
        # 2026-12-07, see _read_label).
        if whose and all(w is False for w, a in zip(whose, asserted) if spelling(a[2]) == spelling(distinct[0])):
            return None, NOT_THE_SUBJECT % subject
        return distinct[0], None
    return None, (SEVERAL_LABELS if distinct or alternatives else None)


def read_label(answer, labels, same=None, subject=None, others=None):
    """(label, None) - the ONE label the committed answer asserts - or (None, why); why is None when
    it asserts no label at all. The committed answer is the final line, and with it the line below
    when committed_answer handed one over (_with_line_below).
    """
    same = same or {}
    return _with_line_below(answer, lambda text: _read_label(text, labels, same, subject, others),
                            lambda a, b: same.get(a, a) == same.get(b, b), SEVERAL_LABELS)


def _read_label(answer, labels, same, subject, others):
    """read_label for one line: (label, None) or (None, why / None).

    "Fi is a knight, not a knave" -> knight (audit #9.4: the old code took the LAST occurrence and
    read knave). A label inside a negation ("not a knave", "rather than the nurse") is skipped.

    Two labels joined by "or" (or "/") stand or fall together (2026-12-06):
      * after a negation both are denied: "Ada is not the nurse or the pilot; she is the chef"
        states chef (the three-word look-back saw no "not" in front of "pilot" and read pilot);
      * with no negation the line names two answers and commits to neither: "Fi is either a
        knight or a knave" states nothing (it was read as knight - a pass for a hedge). A label
        asserted further on still counts: "Is Fi a knight or a knave? Fi is a knight."
    `same` maps labels that are spellings of ONE answer onto a common name ("Brit or British" is
    not a hedge).

    Rule 6 (third report of the auditor, 2026-12-06). Until then the FIRST asserted label was the
    answer, whatever followed it: "knight, maybe knave", "knight if Ari lies, otherwise knave",
    "knight, no wait, knave" and "knight; knave" all read knight. Now
      * a hedge word between two different labels makes them alternatives, like "or" (_LABEL_HEDGE);
      * a self-correction commits to the label after it (SELF_CORRECTION_STANDS, as for numbers);
      * two different labels that are both asserted fail the line, unless the second stands in the
        reason given for the first ("chef, since Ben is the actor") - whoever they are said of.
    subject / others: the name the question is about and the names it is not about (t08: Ada /
    Ben, Coe, Dia). They can only take an answer away: when the line asserts ONE label and says
    it of somebody else every time it names it, the line has no answer for the subject
    (NOT_THE_SUBJECT). A label is said of somebody
      * when a name stands in its clause - of the subject if the subject is among them ("Ben is
        the chef": Ben's; "The chef is Ada": Ada's). For this question a clause ends at a
        clause mark or at a conjunction (and, while, but, whereas, though);
      * when the label is all its clause holds (articles aside) and the clause next to it,
        across marks that do not end a sentence, is nothing but names or one name in the
        possessive: "Chef: Ben", "Ben: chef", "chef (Ben)", "Ben's job: chef" - again of the
        subject if it is among those names ("Knight: Ari, El, Fi").
    Every other label is said of nobody in particular and stands: "chef", "chef, since Ben is
    the actor", "chef (by elimination)".
    The names never EXCUSE a second label: "Ada is the chef; Ben is the actor" names two labels
    and fails, with or without `subject`. From 2026-12-06 until the review of 2026-12-07 they
    did - a label of somebody else was set aside, and a label in a clause without a name went
    to "the last name before it". Written label first, every label of a listing then went to
    the name of the pair in front: "Chef: Ben, Actor: Coe, Pilot: Dia, Nurse: Ada" passed as
    chef for Ada, "Brit: cat, Swede: fish, Finn: bird, Dane: dog" as Brit for the dog, and
    "Chef: Ben" as chef while "Ben is the chef" failed. Telling a listing written name first
    from one written label first is guesswork on a line like "Knave: Bo, Fi — knight: Ari", so
    the excuse is gone: no stored final line holds two different labels (0 of 652 of t08, t09,
    t10), and a full solution fails like any other line that names two.
    A box is the answer; the line around it must not assert another label, and a line with
    several boxes is read as a whole.
    """
    boxes = len(_BOX.findall(answer))
    box = _last_box(answer) if boxes == 1 else None
    if box is None:
        return _line_label(_open_boxes(answer) if boxes > 1 else answer, labels, same, subject, others)
    got, why = _line_label(box[2], labels, same, subject, others)
    if got is None:
        return None, why
    seen, why = _line_label(answer[:box[0]] + " " + got + " " + answer[box[1]:], labels, same, subject, others)
    if seen is None or same.get(seen, seen) != same.get(got, got):
        return None, why or SEVERAL_LABELS
    return got, None


def stated_label(answer, labels, same=None, subject=None, others=None):
    """The label the committed line asserts, or None - also when it asserts several (rule 6)."""
    return read_label(answer, labels, same, subject, others)[0]


# ----------------------------------------------------------------------------------------------
# 3. Graders (each receives the committed answer, not the response)
# ----------------------------------------------------------------------------------------------

def _show(ans):
    ans = ans.replace("\n", " ; ")              # the line below the final line, if one was read with it
    return ans if len(ans) <= 60 else ans[:57] + "..."


# The sign of a tolerance typed in ASCII: "+/-" (also "+ / -") and "+-".
# (Fifth external review, 2026-12-09, finding 3.4 - a matter of the REASON, not of a verdict.)
# "96 ± 1" names a value and a tolerance and fails for it with SEVERAL: "±" is no arithmetic sign,
# so neither number is an operand of the other. Typed in ASCII the same line is read as an
# expression - "96 +" in front of the number 1 - and so as the value 1: it fails for 96, rightly,
# but the reason said "got 1.0 expected 96.0", a number the model never offered as its answer.
# Such a line now fails with the reason its "±" spelling fails with (_tolerance_reason). ONLY THE
# REASON OF A LINE THAT FAILS ANYWAY IS REWORDED. Which value a line is read as, and so every
# verdict, is what it was: this is no rule, and the protocol version does not move for it.
# KNOWN LIMIT, pinned in selftest_reason_audit.py (REVIEW5) so that it does not move unnoticed:
# because the reading is unchanged, a line with an ASCII tolerance sign still PASSES on a test
# whose expected value is the number the line is read as - "96 +/- 1" where 1 is expected,
# "1 +/- 96" where 96 is. Reading the sign as "±" for the verdict as well would fail both; that
# moves verdicts of lines no stored row holds, so it is a change of the rules and waits for the
# next protocol version (METHODOLOGY.md, section 7).
_PM_ASCII = re.compile(r"\+[ \t]*/[ \t]*-|\+-")


def _tolerance_reason(ans, **reading):
    """For a committed answer that was read as a value other than the expected one: the reason it
    fails for when the ASCII tolerance signs it holds are read as "±", or None when it holds no
    such sign or commits to one value also when read that way ("+/- 96" reads 96 either way)."""
    if not _PM_ASCII.search(ans):
        return None
    got, why = read_value(_PM_ASCII.sub("±", ans), **reading)
    return why if got is None else None


def g_numeric(test, ans):
    # `answer_var` (optional, test definition): the unknown the task asks for - see read_value
    got, why = read_value(ans, percent=False, var=test.get("answer_var"))
    if got is None:
        return False, "%s in committed answer '%s'" % (why or "no number", _show(ans))
    exp = float(test["expected"])
    tol = 0.01 if abs(exp) < 1e6 else abs(exp) * 1e-6
    ok = abs(got[0] - exp) <= tol
    if not ok:
        why = _tolerance_reason(ans, percent=False, var=test.get("answer_var"))
        if why:                                       # "96 +/- 1": a value and a tolerance, as "96 ± 1"
            return False, "%s in committed answer '%s'" % (why, _show(ans))
    return (ok, "got %s expected %s" % (got[0], exp))


_RATIO_SHOWN = re.compile(r"-?\\frac\{-?(\d+)\}\{(\d+)\}|-?(\d+)/(\d+)")   # "-\\frac{9}{19}": the sign in front (2026-12-11)


def _lowest_terms(shown):
    """The value token, as _values shows it, is a fraction of two whole numbers that have no
    common factor: "9/19", "\\frac{9}{19}" - not "18/38", "4.5/9.5", "0.4737", "47.4%"."""
    m = _RATIO_SHOWN.fullmatch(shown)
    if not m:
        return False
    n, d = int(m.group(1) or m.group(3)), int(m.group(2) or m.group(4))
    return d > 0 and gcd(n, d) == 1


def written_in_lowest_terms(answer, value):
    """The committed answer writes `value` as a fraction in lowest terms (_lowest_terms) - in a
    spelling it neither denies nor takes back, and that carries no mark of approximation (rule 7:
    a marked value is not stated): "9/19", "18/38 = 9/19", "9/19 = 0.4737", "≈ 0.4737 (exactly
    9/19)" do, "18/38", "0.4737", "18/38, not 9/19", "9/19, no wait, 18/38" and "0.4737
    (approximately 9/19)" do not. (The last one passed until the external audit of 2026-12-11,
    6.2: the mark of approximation was not looked at here, so "approximately 9/19" and "0.4737"
    each failed and passed together.) The line below the
    final line counts when committed_answer handed it over ("18/38" / "That is 9/19.").
    A line of more than MAX_LINE characters is not examined word by word (rule 6), so a denial in
    it would not be seen: there EVERY spelling of the value has to be the reduced one."""
    t = _open_angles(_plain(_spell_out_not(answer).replace("\n", " ; ")))
    t = _after_correction(t, _last_value_at(t))
    toks = _values(t)
    if len(t) > MAX_LINE:
        spelt = [o for o in toks if abs(o[2] - value) < 1e-9]
        return bool(spelt) and all(_lowest_terms(o[3]) and not _marked(t, o) for o in spelt)
    t, rejected, _ = _strike(t, toks, None)
    if rejected:
        toks = _values(t)
    return any(abs(o[2] - value) < 1e-9 and _lowest_terms(o[3]) and not _marked(t, o) for o in toks)


def g_fraction(test, ans):
    # \frac{a}{b}, \dfrac{a}{b}, a/b and decimals are the same value in different typography
    # (audit #8). Only the committed line is read: an intermediate 1/2 can no longer override it.
    # THE VALUE IS GRADED - and, on a test whose prompt asks for it, THE FORM. A test definition
    # that carries "lowest_terms": true (t05: "Give a reduced fraction a/b") passes only when the
    # committed answer writes the value as a fraction of two whole numbers without a common factor
    # (written_in_lowest_terms): 18/38, 0.4737 and 47.4% name the right value in a form the prompt
    # did not ask for, and fail. Other spellings next to the reduced one do not matter ("18/38 =
    # 9/19", "9/19 = 0.4737"). The value is compared first, so a wrong value fails with the reason
    # it always had. (From 2026-12-06 to the fourth review, 2026-12-08, the value alone was graded
    # on every fraction test: "18/38 is 9/19 as much as 0.4737 is". The review's finding 3.7.2:
    # the prompt asks for the reduced form in so many words. No stored answer is touched - all 211
    # stored t05 answers that pass write 9/19.) A fraction test without the field grades the
    # value alone, as before.
    got, why = read_value(ans, fraction=True)
    if got is None:
        return False, "%s in committed answer '%s'" % (why or "no fraction/decimal", _show(ans))
    exp = test["expected"][0] / test["expected"][1]
    if abs(got[0] - exp) >= 1e-3:
        why = _tolerance_reason(ans, fraction=True)
        if why:                                       # "9/19 +/- 0.01": the reason of "9/19 ± 0.01"
            return False, "%s in committed answer '%s'" % (why, _show(ans))
        return False, "got %s expected %s" % (got[1], test["expected"])
    if test.get("lowest_terms") and not written_in_lowest_terms(ans, exp):
        return False, "got %s expected %s in lowest terms (the task asks for a reduced fraction)" % (got[1], test["expected"])
    return True, "got %s expected %s" % (got[1], test["expected"])


def g_label(test, ans):
    exp = test["expected_label"].lower()
    # `subject` / `other_subjects` (optional, test definition): whom the question is about - see read_label
    got, why = read_label(ans, test["labels"], subject=test.get("subject"), others=test.get("other_subjects"))
    if got is None:
        return False, "%s in committed answer '%s'" % (why or "no label", _show(ans))
    return (got.lower() == exp, "got '%s' expected '%s'" % (got, exp))


def _word_candidates(test):
    """The answer set a word test chooses from.

    Needed to tell "the Brit" from "Swede. (The Brit has the fish.)". Taken from an explicit
    `labels` field if the test has one, else from the prompt's own list - "nationality (Dane,
    Brit, Swede, Finn)" - i.e. the parenthesised list that contains the expected word.
    Every `expected` entry is a candidate too: a test may accept spellings that are in neither
    list (expected: ["brit", "british"]), and the pre-audit grader honoured each of them.
    """
    exp = [e.lower() for e in test["expected"]]
    cands = []
    if test.get("labels"):
        cands = list(test["labels"])
    else:
        for grp in re.findall(r"\(([^()]*)\)", test.get("prompt") or ""):
            items = [x.strip() for x in grp.split(",") if x.strip()]
            if len(items) > 1 and any(e in [x.lower() for x in items] for e in exp):
                cands = items
                break
    have = {c.lower() for c in cands}
    return cands + [e for e in test["expected"] if e.lower() not in have]


def g_word(test, ans):
    # No whole-response fallback (audit #2): the verdict is the candidate the committed line names.
    exp = [e.lower() for e in test["expected"]]
    cands = _word_candidates(test)
    # every accepted spelling is the same answer: "Brit or British" names one nationality, not two
    got, why = read_label(ans, cands, same={c: "=expected" for c in cands if c.lower() in exp},
                          subject=test.get("subject"), others=test.get("other_subjects"))
    if got is None:
        if why:
            return False, "%s in committed answer '%s'" % (why, _show(ans))
        return False, "none of %s in committed answer '%s'" % (test["expected"], _show(ans))
    if got.lower() in exp:
        return True, "ok"
    return False, "got '%s' expected %s" % (got, test["expected"])


GRADERS = {"numeric": g_numeric, "fraction": g_fraction, "label": g_label, "word": g_word}


# How an unfinished generation stopped, in words (keys: scoring.stop_kind).
STOPPED = {"cap": "cut at the token cap",
           "length": "stopped by the engine at its length limit",
           "aborted": "aborted by the engine in mid-generation"}


def unfinished_reason(kind):
    """Reason string of a generation that did not finish by itself and delivered no answer."""
    return "unfinished (%s)" % STOPPED[kind]


def grade_one(test, resp, row=None):
    """(ok, reason). `row` is the full JSONL record; it tells whether the generation finished by
    itself and, if not, how it was stopped (scoring.stop_kind: token cap, done_reason length,
    aborted by the engine). Without it the response is taken as finished - EVERY response, also
    one that ends inside its reasoning block - so aggregators must pass it: of the 142 stored
    reasoning rows that end inside their reasoning 136 did not finish, and graded without their
    rows 20 of those pass on a final-answer line the unfinished reasoning holds. (For a few hours on
    2026-12-06 "no row" meant "nothing delivered" for that shape. It was taken back in review:
    the rule both graders share is stop_kind(row) is None, METHODOLOGY.md 4.3 and per_cell.py
    count the cells of the old no-row rule with it, and selftest_descriptions.py probes it.)"""
    kind = scoring.stop_kind(row) if row else None
    if kind is not None and reasoning_field_only(row):
        # rule 5 for a row whose text is the engine's reasoning FIELD (no tag in the text says so)
        return False, unfinished_reason(kind) + ": the engine returned reasoning only, no answer"
    # normalise at GRADE time: the file-level sweep is reverted by every scp (see response_norm.py)
    text = delivered_text(resp, finished=kind is None)
    if text is None:                  # rule 5: stopped inside its reasoning block (kind is never None here)
        return False, unfinished_reason(kind) + ": the response ends inside its reasoning"
    ans, how = committed_answer(text, kind is not None)
    if ans is None:
        return False, (unfinished_reason(kind) if how == "unfinished" else how)
    return GRADERS[test["verify_type"]](test, ans)


def extract_number(resp):
    """Number stated by the committed answer of a finished response (kept for ad-hoc scripts)."""
    ans, _ = committed_answer(normalize(resp))
    got = stated_value(ans, percent=False) if ans else None
    return got[0] if got else None


# ----------------------------------------------------------------------------------------------
# 4. CLI
# ----------------------------------------------------------------------------------------------

_NO_ANSWER = "no answer (transport failure or empty response)"   # scoring.score_cell's reason for a row it does not grade
NOT_SCORED = "NOT SCORED: "                                       # prefix of a cell that cannot be scored
ANNULLED = "ANNULLED: "                                           # prefix of the cell of an annulled test


class DefinitionError(ValueError):
    """The "annulled" field of a test definition is written in a way nobody documented."""


def is_annulled(test):
    """The test definition carries "annulled" (a defective task: graded when asked, counted nowhere).

    Read as master_table.annulment() reads it (strictly, since the review of 2026-12-07): an absent
    field, null and false do not annul; the documented object - "reason" a non-empty text, "date" a
    text or absent - does; anything else (true, a text, a number, a list, an object without a
    reason) raises DefinitionError, because whether a task counts is not guessed from a value
    nobody documented. (No test of this suite is annulled today.)"""
    v = test.get("annulled") if isinstance(test, dict) else None
    if v is None or v is False:
        return False
    if isinstance(v, dict):
        reason, date = v.get("reason"), v.get("date")
        if isinstance(reason, str) and reason.strip() and (date is None or isinstance(date, str)):
            return True
    raise DefinitionError(
        "test %r: its \"annulled\" field is %s. An annulled test carries  \"annulled\": {\"date\": \"YYYY-MM-DD\", "
        "\"reason\": \"why the task is defective\"}  with a non-empty reason; a test that counts carries no such field "
        "(or null, or false). Nothing else is read as either: correct the test definition."
        % (test.get("id") if isinstance(test, dict) else None, json.dumps(v, ensure_ascii=True)[:200]))


def _median(xs):
    """Median of the numbers given (the mean of the two middle ones for an even count); None for none."""
    xs = sorted(xs)
    if not xs:
        return None
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0


def score_cell_cli(test, rows):
    """One (model, test) cell for the command line -> (cell, problem).

    cell     scoring.score_cell's result - the call master_table.py makes for a cell, so
             cell["frac"] is the number that script adds up - with these keys added:
               "tok_s"        median tok/s over ALL scored samples (score_cell's "rows"), None if
                              no sample recorded a speed
               "eval_count"   median output tokens over the same samples, None if none recorded
               "lost_reason"  the grader's reason for the first LOST sample, None for a full pass
                              (score_cell's own "reason" is that of a passing sample if any)
             Until 2026-12-06 speed was read from score_cell's "row", which in a cell with
             several samples is the first one that PASSED - a number chosen by its outcome.
             None when the cell holds retry rows only: the base test was never run.
    problem  None, or the message of a cell that cannot be scored: a row whose fields the scoring
             reads are in a form no runner writes (scoring.record_problem, since 2026-12-11), or base
             rows with a sample index
             next to base rows without one (scoring.MixedSamplesError). Neither layout may
             silently win, so the cell has no score and the caller reports it as an error.
    """
    reasons = {}

    def grade(r):
        v = grade_one(test, r.get("response", ""), r)
        if not v[0]:
            reasons[id(r)] = v[1]
        return v
    # A row whose fields the scoring reads are in a form no runner writes (scoring.record_problem:
    # meta not an object, a meta.retrunc that is not a boolean, a boolean token count, a damaged
    # token budget) cannot be scored: the cell is reported, not scored on a guess - and not a
    # traceback (external audit of 2026-12-11, 6.3).
    for r in rows:
        bad = scoring.record_problem(r)
        if bad:
            return None, "a row of this cell cannot be read: %s" % bad
    try:
        s = scoring.score_cell(rows, grade)
    except scoring.MixedSamplesError as e:
        return None, str(e)
    if s is None:
        return None, None
    scored = s.get("rows") or [s["row"]]
    lost = [r for r in scored if id(r) in reasons or not scoring.is_usable(r)]
    s["tok_s"] = _median([r["tok_s"] for r in scored if isinstance(r.get("tok_s"), (int, float)) and r["tok_s"]])
    s["eval_count"] = _median([r["eval_count"] for r in scored
                               if isinstance(r.get("eval_count"), (int, float)) and r["eval_count"]])
    s["lost_reason"] = str(reasons.get(id(lost[0]), _NO_ANSWER)) if lost else None
    return s, None


def score_models(tests, rows, model_filter=None):
    """Aggregation through scoring.score_cell: [(model, score, ntests, avg_tok_s, fails)].

    A cell is scored on its BASE attempt only; a retry with a larger budget is reported next to
    a failed cell but never turns it into a pass. The old CLI graded whichever row came last, so
    a model with a retry row was scored on its second attempt and the others on their first.
    `score` is the sum of the cells' pass fractions, as in master_table.py and grader_text.py: a
    whole number while every cell holds one sample, fractional once a cell was run with several
    (`sample`-indexed rows) - counting such a cell as 0 or 1 would turn pass@1 back into a vote.
    `fails` lists (test_id, text) for every cell that is not a full pass - also a cell of several
    samples of which most passed (until 2026-12-06 such a cell was left out when half or more of
    its samples passed, although it adds less than 1 to the score) - and, with the text
    NOT_SCORED + message, every cell that could not be scored (see score_cell_cli); such a
    cell is in no sum.
    An ANNULLED test (is_annulled) is graded like any other and is in no sum either: not in
    `score`, not in `ntests`, not in the speed. Its cell is listed in `fails` with the text
    ANNULLED + "pass" or the reason it would have failed with.
    `avg_tok_s` is the mean over the counted cells of each cell's median speed (score_cell_cli).
    """
    cells, order = {}, []
    for r in rows:
        m = r.get("model")
        if model_filter and model_filter not in (m or ""):
            continue
        if m not in cells:
            cells[m] = {}
            order.append(m)
        cells[m].setdefault(r.get("test_id"), []).append(r)
    out = []
    counted = sum(1 for t in tests.values() if not is_annulled(t))
    for m in sorted(order, key=str):
        score, fails, toks = 0.0, [], []
        for tid, test in tests.items():
            if tid not in cells[m]:
                continue
            sc, problem = score_cell_cli(test, cells[m][tid])
            if problem:
                fails.append((tid, NOT_SCORED + problem))
                continue
            if sc is None:          # retry rows only: the base test was never run
                continue
            reason = "pass"
            if sc["frac"] < 1:
                reason = sc["lost_reason"]
                if sc["k"] > 1:
                    # the count first, then the reason of a sample that was LOST (score_cell's own
                    # reason is a passing sample's: "1/3 samples passed; got 7.0 expected 7.0")
                    reason = "%d/%d samples passed; %s" % (round(sc["frac"] * sc["k"]), sc["k"], reason)
                if sc["retry"] is not None:
                    reason += " [retry %s - not scored]" % ("PASS" if sc["retry"] else "FAIL")
            if is_annulled(test):
                fails.append((tid, ANNULLED + reason))
                continue
            score += sc["frac"]
            if sc["frac"] < 1:
                fails.append((tid, reason))
            if sc["tok_s"]:
                toks.append(sc["tok_s"])
        out.append((m, score, counted, sum(toks) / len(toks) if toks else 0, fails))
    return out


def format_model_line(model, score, ntests, avg):
    # "<model> <pass>/<n>  avg <tok/s> tok/s" - other scripts parse this line; do not change it.
    # Byte-identical to the old "%2d/%d" for a whole score, i.e. for every corpus without
    # multi-sample cells; a fractional score prints with two decimals (same as grader_text.py).
    whole = round(score, 6)                    # 1/3 + 1/3 + 1/3 must print as 1, not 1.00
    shown = "%2d" % whole if whole == int(whole) else "%.2f" % score
    return "%-44s %s/%d  avg %.1f tok/s" % (model, shown, ntests, avg)


def main():
    """python grader_reason.py tests.json results.jsonl [model-substring] -> exit code 0, or 1
    when a cell could not be scored (it is printed as an ERROR line and is in no sum), or 2 when
    a test definition carries an "annulled" field that is not in the documented form (a message,
    nothing scored). The cell of an annulled test is printed as an ANNULLED line and is in
    neither the score nor the "/n" behind it. A diagnostic: the published table is built by
    build_combined.py."""
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    with open(sys.argv[1], encoding="utf-8") as f:
        tests = {t["id"]: t for t in json.load(f)["tests"]}
    results_path = sys.argv[2]
    model_filter = sys.argv[3] if len(sys.argv) > 3 else None
    rows = []
    with open(results_path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except Exception:
                continue
    unscored = 0
    try:
        scored = score_models(tests, rows, model_filter)
    except DefinitionError as e:
        print("ERROR: %s" % e)
        return 2
    for m, score, ntests, avg, fails in scored:
        print(format_model_line(m, score, ntests, avg))
        for tid, reason in fails:
            if str(reason).startswith(NOT_SCORED):
                unscored += 1
                print("    ERROR %s: %s" % (tid, str(reason)))
            elif str(reason).startswith(ANNULLED):
                print("    ANNULLED %s: %s - in no sum" % (tid, str(reason)[len(ANNULLED):120]))
            else:
                print("    FAIL %s: %s" % (tid, str(reason)[:120]))
    return 1 if unscored else 0


if __name__ == "__main__":
    sys.exit(main())
