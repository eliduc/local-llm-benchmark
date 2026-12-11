# -*- coding: utf-8 -*-
"""Checker for the reasoning suite of Benchmark v2.0.

WHAT IS GRADED: the committed final line - "Final answer: <value>" - and nothing else.

  0. AN UNFINISHED GENERATION FAILS, without exception (Benchmark v2.0, all five suites). The
     generation is unfinished when the row says so - stop_kind(test, row):
       "cap"      the token count reached the budget the row was generated under
       "length"   the engine reported "length" as its stop reason
       "aborted"  the engine gave up: text, but no token count and no stop reason that says the
                  generation ended by itself ("stop"; until 2026-12-11: no stop reason at all)
     A transport failure (ok_http false, or a text "ERROR: ...") is none of the three: no answer.
     The reason of the verdict names which of the three it was. Nothing in the text is read:
     a final line that had been completed before the cut does not count (until 2026-12-06 it
     did). This file decides it alone, from the row and the test's budget, so the verdict is the
     same with and without the benchmark's modules.
  1. Reasoning is stripped first (bench/response_norm.normalize: <think> and the other dialects;
     the same code is written out in this file for the suite directory on its own).
     A response that ends INSIDE its reasoning has delivered nothing and fails.
  2. The committed answer is what the LAST real "Final answer" marker introduces: the rest of
     its line, or - when the marker is used as a heading - the next line that holds text.
     A marker followed by the literal placeholder (<value>) is the instruction being quoted.
     The requested form (marker + ':' / '=' / '=>', or a heading) always counts. The looser
     sentence forms ("The final answer is 7", "Final answer - 7", "Final answer 7") count only
     when they open their line AND what they introduce reads as a value of the test's type:
       - a value at its head ("... is 35", "... is actually 35"), or a value taken back
         ("... is not 32"): a final line like any other;
       - a value further inside a sentence ("... is correct because B only gives 16"): a final
         line only if the response has no other one;
       - no value ("My final answer is unchanged."): not a marker at all.
     The line must also be FINAL: if the next line takes it back - it opens with a retraction
     ("Wait, ...", "No wait, ...", "Actually ...", "Or 35", "It should be 35", "(no wait, 35)"),
     claims another value ("The correct answer is 35") or rejects the answer ("32 is wrong") -
     the response has committed to nothing.
  3. No marker, no answer. There is NO fallback to the body of the response: not to the last
     line, not to a \\boxed{} somewhere, not to the last number of the reasoning. (v1 fell back
     and passed 46 rows whose reasoning merely mentioned the expected word.) ACCEPT_BARE_VALUE
     is the owner's switch for one narrow exception, off by default (see there).
  4. The value is read from the committed line itself:
       integer   one integer (digits; thousands separators, a unit word, "x = 7", bold,
                 \\boxed{} and the like are presentation and are accepted; "42.0" is 42). A value
                 written as a/b, as a mixed number or as a percentage is an expression, not an
                 integer in digits: "192/2" and "9600%" are not 96 ("192/2 = 96" is).
       fraction  a/b, \\frac{a}{b}, \\dfrac{a}{b}, a mixed number, or an EXACT decimal / percent;
                 equality is exact rational equality, so 18/38 equals 9/19 and 0.4737 does not.
                 The prompt asks for the exact value and says that lowest terms are not required.
                 A decimal or percentage NEXT TO the fraction is its gloss only when it is that
                 fraction rounded (within 0.005): "9/19 = 0.4737" is 9/19, "9/19 or 0.25" and
                 "9/19 = 3" are two values.
       label     exactly one of the test's labels; what may follow the label is read fail-closed
                 (see HOW A LINE WITH SEVERAL LABELS IS READ)
  5. ONE VALUE PER LINE. The line must commit to a single value. A second, different value (or
     label) fails the line - whichever of the two is written first - unless it is visibly not
     an answer (see below). So every hedge, condition and retraction fails:
     "12 or 13", "250 if only rotations count, otherwise 140", "28, though my schedule takes 29",
     "32. Wait, 35.", "32, no wait, 35", "Cora -> Eve", "S9 if S8 is right, otherwise S8",
     "x = 7, y = 5", "32 (35)", "32 (no wait, 35)", "250 (or 140 if mirror images are identified)".
     A value the line itself rejects is not its answer: "541 is wrong" and "not 42" state
     nothing; "27 is not achievable, so 28" states 28.
     A bound, an approximation or a multiple is not the exact value either: "at least 28",
     "more than 28", "about 28", "28 or so", "twice 32", "32 thousand" state nothing - nor do the
     same in signs or abbreviations (">= 28", "x >= 28", "ca. 28", "28ish", "28 (at least)",
     "upwards of 28", "close to 28", "28 plus", "28 tops", "28, give or take"), and a bound at the
     head of the line is not rescued by a rationale that ends in the value ("at least 28, because
     4 x 7 = 28"). "!= 28" rejects 28 like "not 28". "minimum 28" / "28 (max)" name the quantity
     the task asks for and are read as 28.
     A value the line takes back behind punctuation or in brackets, without a verb, is not its
     answer either - "28 - no", "28, no.", "28. No.", "28: wrong", "28 (wrong)", "28 (no)", a cross
     behind it - and the line then states no other value: "28 - no, 29" fails on 28 and on 29.
     ("28, no doubt" and "28. No smaller value works" take nothing back.)
     ONE UNCERTAIN VALUE IS ONE VALUE: "probably 28", "28, I think", "28?", "S9?" commit to it.

HOW A LINE WITH SEVERAL NUMBERS IS READ (stated_value).
  a. Parentheticals are set aside, then checked (_paren_problem): one that holds another value
     fails the line when it hedges or takes the answer back ("(or 140 ...)", "(no wait, 35)",
     "(actually 35)", "(the answer is 35)"), and one that stands right behind the answer is read
     like the rest of the line after a comma: "(6 x 7)", "(mod 100)", "(not 41)", "(out of 115)"
     are its rationale, "(35)" and "(35 by the other method)" are a second value. A parenthetical
     behind another word ("Gia (2) + Mona (4) = 6") labels that word and is not read.
     Values the line rejects are struck ("not 82", "instead of 42", "27 is impossible"), so are
     counts of things that are given ("the 9 jobs"); values it modifies ("about 28", "twice 32")
     are marked and can never be the answer.
  b. Head form: the first clause holds the value and the rest is its rationale ("42, because
     6 x 7 = 42"). Every other number in the rest must be subordinate: the answer again, an
     operand or result of a calculation, anything inside a "because / since / as" clause, a
     numbered thing ("house 2"), a total ("out of 115"), a range ("from 12 to 6 days"), a list
     of three or more, or a count of another kind of thing after a preposition ("16 minutes
     with 1 toll road"). A number after "the answer is" is never subordinate. With a hedge word
     in the rest (or, if, but, though, otherwise, wait, actually, ...) no other number may be
     there at all.
  c. Derivation form: the line ends in "<relation> value" ("6 * 7 = 42", "targets 2, 4 and
     6: 42", "after 16 steps we find N = 33") and holds no hedge word. Two BARE values joined
     by a relation are not a derivation: "87 = 96", "87 -> 96", "x = 87 = 96" fail whichever of
     the two is expected.
  Everything else is ambiguous and fails. Expressions are not evaluated: "10^2" is not 100.

HOW A LINE WITH SEVERAL LABELS IS READ (stated_label). Negated labels ("not Ben", "nothing is
wrong in S9") are skipped. For the numbered labels (S1, S2, ...: which step / statement is
wrong) a label the line clears ("S3 is fine", "S1-S8 are correct", "S10 only inherits the
error") is skipped too - and "S9 is wrong" IS the answer S9; for names a label the line rejects
("Cora is ruled out") is skipped.
WHAT FOLLOWS A LABEL is read fail-closed, TO THE END OF THE LINE (_reads_as_answer) - behind
punctuation and inside brackets too. Everything between the label and the end of the line (or the
next label) must be one of: a reason ("since ...", "because ...", "as ...", "given ...", "by ...":
it runs to the end of the line and is not read); another label the line rejects ("not Ben",
"rather than Eve"); a short adverb ("only", "I think", "probably"); on the numbered labels a
statement that this IS the wrong one ("is wrong", "is not correct", "contains the error", "does not
follow", and behind punctuation "wrong", "the error", "it is wrong"); on names "is the answer" and
the predicates the test lists in "restates" - the task's own question answered as a sentence ("Cora
lives in the tailor's house"); a comment made of figures ("S9: 85 * 177 = 183", "Cora (house 3)":
numbers, operators and the words of _ARITH_WORDS - on the numbered labels without a bare number
that could itself be a label). Anything else - "owns the fish", "passes", "is not wrong", ":
correct", "- no error", "(fine)", "- the graph stays connected", a tick - is not read, and the line
then states no label at all. A label inside the stated reason of another one may be followed by
anything, and so may a label inside what the line says about a label it clears ("S10 is consistent
with S9's wrong value").
If two labels remain, the first is the answer only when the other stands in its reason, after a
"since / because / as", and the line holds no hedge word. A parenthetical is read by the same
rules: "Cora (since Eve is the pilot)" names Cora, "Cora (no wait, Eve)" and "Cora (Eve)" name two,
"Cora (ruled out)", "S9 (correct)" and "S9 (S9 is fine)" name nothing.
WORDS IN FRONT OF A LABEL are read against a list: "not", "never", "anyone but", "nothing is wrong
in", "no error in" and the like negate it; any other lead-in ("the wrong step is", "it is") does not.

COST. grade_one is linear in the length of the response: the committed line is capped at 1000
characters (a line that names further values beyond the cap fails), and a reasoning marker
repeated without end is cut down before the normaliser sees it. A 1 MB degenerate row grades
in well under a second.

grade_one(test, response, row=None) -> (ok, reason).  `row` is the JSONL record of the
generation; it tells whether the generation finished (rule 0). Without a row the text is
graded as a finished generation.
A DAMAGED ROW - its token count or its recorded budget is there and is not a whole number
("48,000", "abc", a list), or its recorded budget is not positive (meta.num_predict -1, 0), or
its token count is a whole number below 0 ("eval_count -5 is negative") - is
not graded as a finished generation: grade_one fails it by name ("damaged row: ...") and score()
lists its cell as an error (damaged()). A budget that is not positive is never compared with the
token count, and nothing falls back to the budget of the test: the row was not generated under
the suite's budget.

CELLS. score(tests, rows) applies the cell rule of bench/scoring.py (score_cell): rows with a
sample index - one row per index, its first usable one, the cell score is the fraction of the
samples that pass; rows without - the first usable row is the cell. A cell that holds rows
with a sample index next to rows without one cannot be scored: it is an error, by name, never
an average; so is a cell with a sample index that is not a whole number (1 and "1" would count
as two samples). The rule is written out in this file (_cell) so that the suite directory works
on its own; when bench/scoring.py is importable every cell is scored by both and a difference is
an error too.

CLI:  python checker.py tests.json results.jsonl [model-substring]
      (the two files may be given in either order: the results file is the one that ends in .jsonl)
      per model: the sum of the cell scores out of the number of tests of the instance set that
      are not annulled (a test whose definition carries "annulled" is listed and counts nowhere -
      since 2026-12-11). A sum over cells of unequal size, or over a part of the tests, is marked
      INCOMPLETE - not a suite score.
      Exit code - one scheme in the four checkers of coding, long context, reasoning and text
      (2026-12-11): 0; 1 when nothing is scored - the tests file cannot be read (until 2026-12-11:
      a traceback), the results file is not UTF-8, a line of it is not JSON (it is named), or it
      holds rows of ANOTHER INSTANCE SET than the tests file; 2 for a wrong command line; 3 when a
      cell of a test that is not annulled could not be scored (listed as ERROR, in no sum).
      Any instance set of this suite can be named: tests.json (the live set) or
      tests_public.json (the public demonstration set).
      ROWS OF ANOTHER INSTANCE SET. The runners copy the seed entry of the tests file they read
      into every row (meta.tests_seed: the public seed, or "live-<12 hex digits>", the
      fingerprint of a live set). A results file that holds rows stamped with another entry than
      the tests file named here is refused as a whole (rows_of_another_set): the message says how
      many rows of which set were refused, nothing is scored, exit code 1. Rows without a stamp
      are graded as they stand. (Until 2026-12-07 this command line did not look at the stamp,
      and rows of the public set were graded against the live tests file without a word.)
"""
import json
import os
import re
import sys
from fractions import Fraction

_HERE = os.path.dirname(os.path.abspath(__file__))
_BENCH = os.path.normpath(os.path.join(_HERE, "..", ".."))
if _BENCH not in sys.path:
    sys.path.append(_BENCH)

# ----------------------------------------------------------------------------------------------
# The normaliser, written out. bench/response_norm.py is the benchmark's single copy and is the
# one that is used whenever it can be imported; what follows is the same three functions (normalize,
# reasoning_unclosed, final_channel) for the suite directory on its own, dialect for dialect:
#   <think> ... </think> (also close-only), harmony channels (to=user<|message|>, <|channel|> final;
#   an analysis or to=self block that runs unterminated to the end is open reasoning),
#   <ifm|think...>, <|content_thinking|> ... <|end_message|>, <|channel>thought ... <channel|> (a
#   terminator that closes no reasoning ends another block of its dialect), <seed:think> ...
#   </seed:think>, <thinking> ... </thinking>.
# Until 2026-12-06 the stand-alone fallback knew <think> only, so a reply that ended inside any
# other wrapper was graded on its reasoning there and failed here. selftest.py compares the two
# copies on every dialect and on random mixtures of their markers: a difference fails it.
# 2026-12-11, external audit 3.1.1-3.1.4: the copy follows the repair of bench/response_norm.py
# (commit b74ee36 of that repair): every Gemma-4 / Inkling-2 terminator used to become </think>, so
# a second block of the dialect erased the answer; an unterminated harmony analysis block passed as
# an answer; a harmony token quoted inside closed reasoning replaced the reply; <thinking> was unknown.
# ----------------------------------------------------------------------------------------------
_N_THINK = re.compile(r"<(/?)think>", re.I)
_N_END = r"(?:<\|eot\|>|<\|eom\|>|<\|end\|>|<\|return\|>|$)"
# the header of a harmony block that is reasoning, and the terminator of a block (response_norm._H_*)
_N_H_REASONING_HEAD = re.compile(r"(?:<\|channel\|>\s*analysis\b[^<]*|\bto=self\s*)\Z", re.I)
_N_H_TERMINATED = re.compile(r"(?:<\|eot\|>|<\|eom\|>|<\|end\|>|<\|return\|>)\Z")
# Gemma-4 and Inkling-2 markers (response_norm._PAIRED): (1) Inkling reasoning opener, (2) Inkling
# terminator, (3) Gemma thought opener, (4) the opener of any other Gemma channel, (5) Gemma terminator
_N_PAIRED = re.compile(r"(<\|content_thinking\|>)|(<\|end_message\|>)|(<\|channel>\s*thought\b)"
                       r"|(<\|channel>\s*[A-Za-z_][\w-]*)|(<channel\|>)", re.I)


def builtin_final_channel(r):
    """Last to=user channel; else the last "<|channel|> final" block; else the last <|message|> block -
    which comes back as an open "<think>" block when it is a reasoning block (analysis / to=self) that
    runs to the end of the text without a terminator; else unchanged."""
    m = re.findall(r"to=user<\|message\|>(.*?)" + _N_END, r, re.S)
    if m:
        return m[-1].strip()
    m = re.findall(r"<\|channel\|>\s*final\s*<\|message\|>(.*?)" + _N_END, r, re.S)
    if m:
        return m[-1].strip()
    blocks = list(re.finditer(r"<\|message\|>(.*?)" + _N_END, r, re.S))
    if not blocks:
        return r
    last = blocks[-1]
    if (not r[last.end():].strip() and not _N_H_TERMINATED.search(last.group(0))
            and _N_H_REASONING_HEAD.search(r, max(0, last.start() - 200), last.start())):
        return "<think>" + last.group(1).strip()
    return last.group(1).strip()


def _n_drop_blocks(r):
    """r without its <think>...</think> blocks, in one pass over the tags: a block runs from an opening
    tag to the first closing tag after it; an opening tag that is never closed stays with what follows."""
    kept, pos, opened = [], 0, -1
    for m in _N_THINK.finditer(r):
        if not m.group(1):
            if opened < 0:
                opened = m.start()
        elif opened >= 0:
            kept.append(r[pos:opened])
            pos, opened = m.end(), -1
    if pos == 0:
        return r
    kept.append(r[pos:])
    return "".join(kept)


def _n_fold_paired(r):
    """Gemma-4 and Inkling-2 onto <think> ... </think> in one pass (response_norm._fold_paired): a
    terminator becomes </think> when it closes an open reasoning block of its dialect or is the first
    marker of its dialect (the close-only form); any other one ends a block that is not reasoning and
    becomes a line break, and the header of that block ("<|channel>final") is dropped with it. Only the
    "final" Gemma channel is read that way: a block of any other named channel keeps its header and is
    closed with </think>, as before the audit (review of the fix, 2026-12-12)."""
    out, pos = [], 0
    ink_open = ink_seen = gem_open = gem_seen = False
    header = -1
    header_final = False
    for m in _N_PAIRED.finditer(r):
        out.append(r[pos:m.start()])
        pos = m.end()
        if m.group(1):
            out.append("<think>")
            ink_open = ink_seen = True
        elif m.group(2):
            out.append("</think>" if ink_open or not ink_seen else "\n")
            ink_open, ink_seen = False, True
        elif m.group(3):
            out.append("<think>")
            gem_open = gem_seen = True
            header = -1
        elif m.group(4):
            out.append(m.group(4))
            if not gem_open:
                header = len(out) - 1
                header_final = m.group(4)[len("<|channel>"):].strip().lower() == "final"
            gem_seen = True
        else:
            if gem_open:
                out.append("</think>")
            elif header >= 0 and header_final:
                out[header] = ""
                out.append("\n")
            elif header >= 0:
                out.append("</think>")          # another channel: closed as before the audit
            else:
                out.append("</think>" if not gem_seen else "\n")
            gem_open, gem_seen, header = False, True, -1
    if not out:
        return r
    out.append(r[pos:])
    return "".join(out)


def _n_fold(r):
    """Every reasoning dialect folded onto <think> ... </think> (response_norm._fold)."""
    r = re.sub(r"<(/?)ifm\|think(?:_fast|_faster)?>", r"<\1think>", r, flags=re.I)
    r = _n_fold_paired(r)
    r = re.sub(r"<(/?)seed:think>", r"<\1think>", r, flags=re.I)
    return re.sub(r"<(/?)thinking>", r"<\1think>", r, flags=re.I)


def _n_outside(r):
    """The text in which a harmony channel is looked for: r folded, without its closed reasoning
    blocks and, in the close-only form, without everything up to the last closing tag
    (response_norm._outside_reasoning)."""
    f = _n_drop_blocks(_n_fold(r))
    if not re.search(r"<think>", f, flags=re.I) and re.search(r"</think>", f, flags=re.I):
        tail = re.split(r"</think>", f, flags=re.I)[-1]
        if tail.strip():
            f = tail
    return f


def _n_strip_think(r):
    r = _n_fold(r)
    s = _n_drop_blocks(r).strip()
    # prefilled opening tag: only a closing tag is left - everything up to the last one is reasoning
    if not re.search(r"<think>", s, flags=re.I) and re.search(r"</think>", s, flags=re.I):
        tail = re.split(r"</think>", s, flags=re.I)[-1].strip()
        if tail:
            s = tail
    return s if s else r


def builtin_normalize(r):
    if not isinstance(r, str) or not r:
        return r
    if "<|message|>" not in r:
        return _n_strip_think(r)
    # the harmony channel is looked for outside closed reasoning only
    outside = _n_outside(r)
    if "<|message|>" not in outside:
        return _n_strip_think(r)
    return _n_strip_think(builtin_final_channel(outside))


def builtin_reasoning_unclosed(r):
    """True when the response ends inside a reasoning block: an opening tag follows the last closing one."""
    if not isinstance(r, str) or not r:
        return False
    n = builtin_normalize(r)
    if not isinstance(n, str) or not n:
        return False
    opened = False
    for m in _N_THINK.finditer(n):
        opened = not m.group(1)
    return opened


try:                                    # canonical normaliser of the benchmark (read-only import)
    from response_norm import normalize as _normalize, reasoning_unclosed as _reasoning_unclosed
    NORMALIZER = "bench/response_norm.py"
except Exception:                       # stand-alone use of the suite directory
    NORMALIZER = "built-in copy of bench/response_norm.py (normalize, reasoning_unclosed)"
    _normalize, _reasoning_unclosed = builtin_normalize, builtin_reasoning_unclosed

try:                                    # bench/scoring.py: second opinion on the cell rule, nothing else
    import scoring as _scoring
except Exception:
    _scoring = None

# Only this much of the committed line is read. A final line is a value plus, at most, a short
# rationale; the cap keeps the cost of a runaway line ("((((((..." repeated to the token cap)
# bounded. The value is at the head of the line or the line is ambiguous anyway.
MAX_LINE = 1000
# Sentence-form markers ("The final answer is ...") are tested for a value; only the last few of
# a response are, so that a response made of thousands of them stays cheap.
MAX_LOOSE = 200


# ----------------------------------------------------------------------------------------------
# 0. No cut before the normaliser (since 2026-12-11)
# ----------------------------------------------------------------------------------------------

# Until 2026-12-11 the response was cut here before the normaliser: of the opening markers after
# the last closing one, all but the last 8 were cut out together with the text between them,
# because the normaliser of that time removed "<think> ... </think>" with a lazy regex that cost
# one scan to the end of the text per unclosed marker (48000 of them: minutes). The normaliser has
# since removed blocks in one pass over the tags (bench/response_norm.py and the copy above), so
# the cut bought no time any more - and it was not neutral: it could cut away the one marker that
# opened the unclosed reasoning, so that "<think>draft ... Final answer: 42" followed by 8 Gemma
# "<|channel>final" headers passed with the draft's answer (and, with the repair of the normaliser
# after the external audit of 2026-12-11, 3.1, also an open <thinking> or harmony analysis block).
# Second review of the repairs of 2026-12-11: the response is read whole; the pathological inputs
# of selftest.py (50,000 unclosed markers of each dialect) hold the time limit without the cut.


# Typography that would hide the marker or split a line: no-break and thin spaces ("Final
# answer\u00a0: 7" is French punctuation), zero-width characters, CR line ends.
_SPACES = dict.fromkeys(map(ord, "\u00a0\u2007\u2009\u200a\u202f\u3000"), " ")
_SPACES.update(dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff"), None))


def _clean(text):
    return text.replace("\r\n", "\n").replace("\r", "\n").translate(_SPACES)


# ----------------------------------------------------------------------------------------------
# 1. The committed final line
# ----------------------------------------------------------------------------------------------

_FA = r"final[ \t\-_]*answer"
_ANSWER = re.compile(r"answer", re.I)

# "Final answer" followed by a separator, in the spellings models use for the requested line:
#   Final answer: 7 | **Final Answer:** 7 | **Final answer**: 7 | Final-answer: 7 | Final answer = 7
#   Final answer is: 7 | \text{Final answer: } 7 | Final answer (in digits): 7
_SEP_MARK = re.compile(
    _FA +
    r"[ \t*_`'\"\u2019\u201d)\]}]*"
    r"(?:\([^()\n]{0,40}\)[ \t*_`]*)?"
    r"(?:is[ \t*_`]*)?"
    r"(?:=>|[:=\uff1a])", re.I)
# Three looser spellings are accepted only when the phrase OPENS its line (see _OPENS) and what
# follows reads as a value; in the middle of a sentence ("so the final answer is probably ...")
# or in front of prose ("The final answer is unchanged.") they are not a final line:
#   Final answer is 7  |  Final answer - 7  /  Final answer -> 7  |  Final answer 7
_IS_MARK = re.compile(_FA + r"[ \t*_`]*\bis\b(?![ \t*_`]*[:=\uff1a])", re.I)
_DASH_MARK = re.compile(
    _FA + r"[*_`]*(?:[ \t]+-{1,2}[ \t]+|[ \t]*[\u2013\u2014\u2192\u21d2][ \t]*|[ \t]*[-=]>[ \t]*)", re.I)
_BARE_MARK = re.compile(_FA + r"[*_`]*[ \t]+(?=[*_`$\\(\[{<]*[-+]?(?:\d|\\[dtc]?frac|\\boxed))", re.I)
_OPENS = re.compile(
    r"^(?:[ \t#*_>`\-+\u2022$]|\d+[.)]|\\text\{|\\textbf\{|\\mathbf\{|\\boxed\{)*"
    r"(?:(?:so|thus|hence|therefore|finally|then|consequently|accordingly|overall|in conclusion|in summary"
    r"|to conclude)[, \t]+)?(?:(?:the|my|our)[ \t]+)?$", re.I)
_OPENS_MAX = 120                        # a line-opening phrase starts within this many characters
# "### Final answer" / "**Final Answer**" alone on a line: a heading, the value follows below.
_HEAD_MARK = re.compile(r"^[ \t#*_>`\-]*(?:the[ \t]+)?final[ \t\-_]*answer[ \t*_`#]*$", re.I)

# What may precede the marker on a line that IS a final-answer line (markdown, bullets, \text{).
_LINE_LEAD = re.compile(r"^(?:[ \t#*_>`\-+\u2022$]|\d+[.)]|\\text\{|\\textbf\{|\\mathbf\{|\\boxed\{)*$")

# The prompt says: finish with the line 'Final answer: <value>'. Quoting it commits to nothing.
# A bracketed word is the placeholder unless it is one of the test's labels: "<Cora>" is an
# answer whose author kept the brackets (seen in the v1 corpus: "Final answer: <Swede>").
_PLACEHOLDER = re.compile(
    r"^[\s*_`'\"\u2018\u201c(\[]*<[ \t]*([a-z][a-z \t/_\-]*)>[\s*_`'\"\u2019\u201d)\].]*$", re.I)

# Lines that carry no answer text: blank, markdown rules, LaTeX display delimiters, stray
# quotes / brackets, closing tags, special tokens, code fences.
_BLANK = re.compile(r"^(?:[\s*_`#>$\-=|.:'\"(){}\[\]]|\\[\[\]()]|</[\w|\-]+>|<\|[\w\-]+\|>)*$")
_FENCE = re.compile(r"^\s*```\w*\s*$")


# The line after the final line opens by taking the answer back or by offering another one.
# "No wait, it is 87." passed until 2026-12-06: "no" was a retraction only in front of punctuation.
_TAKES_BACK = re.compile(
    r"[\s*_>#\-(\[\"'`]*(?:"
    r"wait\b|actually\b|nope\b|correction\b|corrected\b|sorry\b|apologies\b|oops\b|hmm+\b|um+\b|uh+\b|oh\b|not\b"
    r"|err+\b|erm+\b|er\b|ah+\b|argh\b|ugh\b|(?:please[ \t]+)?(?:ignore|disregard|forget)\b"
    # "Wrong." / "Incorrect." as the whole remark (2026-12-07)
    r"|(?:wrong|incorrect)\b[ \t]*(?:[.!,;:\-\u2013\u2014]|$)"
    # "No" alone on the line and "No 87" (2026-12-07; "No." and "No, ..." were read before)
    r"|no\b(?:[ \t]*[,.!:;\-\u2013\u2014]|[ \t]+(?:no|wait|sorry|actually|that|this|it)\b|[ \t]+(?=[-+]?\d)"
    r"|[\s*_)\]\"'`]*$)"
    r"|but\b|however\b|although\b|though\b|unless\b|alternatively\b|or\b"
    r"|on[ \t]+second[ \t]+thoughts?|on[ \t]+reflection|scratch[ \t]+that|strike[ \t]+that"
    r"|i[ \t]+mean\b|i[ \t]+meant\b|rather\b(?![ \t]+than)|well\b[ \t]*,?[ \t]*(?:actually|no)\b"
    r"|hold[ \t]+on\b|hang[ \t]+on\b|my[ \t]+(?:mistake|error|bad)\b|mistake\b|typo\b"
    r"|edit\b[ \t]*[:\-\u2013\u2014]|update\b[ \t]*[:\-\u2013\u2014]"
    r"|let[ \t]+me[ \t]+(?:correct|fix|redo|re-do|recompute|recalculate|reconsider|rethink|revise)\b"
    r"|(?:that|this|it|which)(?:'s|\u2019s|[ \t]+is|[ \t]+was|[ \t]+seems|[ \t]+looks)[ \t]+(?:\w+ly[ \t]+)?"
    r"(?:wrong|incorrect|false|mistaken|a[ \t]+mistake|an[ \t]+error|not[ \t]+(?:right|correct|true|it))\b"
    r")", re.I)
# ... or it claims a value: when what follows this lead-in OPENS with a value of the test's type
# other than the committed one, the answer is taken back ("It should be 87", "The correct answer
# is 87", "In fact 87", "Final: 87", "Make that 87"). The same words in front of the committed
# value ("The answer is 96.") or of no value at their head ("It should be noted that B gives 16")
# change nothing.
_CLAIM_LEAD = re.compile(
    r"[\s*_>#\-(\[\"'`]*(?:(?:so|thus|hence|therefore)[, \t]+)?"
    r"(?:(?:(?:it|that|this)|(?:the[ \t]+|my[ \t]+)?(?:(?:correct|right|true|actual|real|final|revised|corrected|proper)[ \t]+)?"
    r"(?:answer|result|value|solution|total|sum|count|number|probability|code|one))[ \t]*"
    r"(?:is|was|=|:|'s|\u2019s|should[ \t]+be|should[ \t]+read|must[ \t]+be|ought[ \t]+to[ \t]+be|would[ \t]+be|has[ \t]+to[ \t]+be"
    r"|should[ \t]+have[ \t]+been|should['\u2019]ve[ \t]+been)"
    r"|should[ \t]+(?:be|read)|should[ \t]+have[ \t]+been|should['\u2019]ve[ \t]+been|in[ \t]+fact|make[ \t]+(?:that|it)"
    r"|(?:final|revised|corrected|better|(?:re-?|double-?)?check(?:ed)?|recomputed|verif(?:y|ied|ication))[ \t]*[:=\-\u2013\u2014])"
    r"[ \t]*[:=,\-\u2013\u2014]?[ \t]*(?:(?:actually|really|in[ \t]+fact|instead|now)\b[ \t,]*)?", re.I)
# "So 87.", "Thus 87": a bare other value behind a conclusion word (only a BARE value: "So 12
# groups of 8." explains, it does not answer)
_SO_LEAD = re.compile(r"[\s*_>#\-(\[\"'`]*(?:so|thus|hence|therefore|then|ergo)\b[, \t:]*", re.I)
# "87 is correct.", "Eve is the right answer": another value, affirmed
_AFFIRMED = re.compile(
    r"[ \t]*(?:[a-z%]+[ \t]+)?(?:is|was|would[ \t]+be|seems|looks)[ \t]+(?:(?:actually|really|indeed|clearly|the|my)[ \t]+)*"
    r"(?:correct|right|true|(?:correct|right|real|actual|true|final)[ \t]+(?:answer|value|result|one)|answer|result)\b"
    r"(?![ \t]*\?)", re.I)
_NEXT_MAX = 240                         # only this much of the line after the final line is read


def _is_blank(line):
    return bool(_BLANK.match(line) or _FENCE.match(line))


def _is_placeholder(ans, labels):
    m = _PLACEHOLDER.match(ans)
    return bool(m) and m.group(1).strip().lower() not in labels


def _line_marker(line):
    """(start, end, strict) of the last final-answer marker on the line, or None. strict: the
    requested form (with a separator) or a heading; otherwise one of the sentence forms."""
    if not _ANSWER.search(line):
        return None
    cands = [(m.start(), m.end(), True) for m in _SEP_MARK.finditer(line)]
    for pat in (_IS_MARK, _DASH_MARK, _BARE_MARK):
        for m in pat.finditer(line):
            if m.start() > _OPENS_MAX:
                break
            if _OPENS.match(line[:m.start()]):
                cands.append((m.start(), m.end(), False))
    if len(line) <= _OPENS_MAX + 40 and _HEAD_MARK.match(line):
        cands.append((line.lower().find("final"), len(line), True))
    return max(cands) if cands else None


def _markers_backwards(lines, labels=(), gradable=None):
    """Every real marker, last one first: (marker_line, answer_line, answer_text, opens_line).
    answer_text is None for a line that runs on past MAX_LINE and names further values there.

    gradable(answer_text) rates what a sentence-form marker introduces: 2 - it opens with a value
    (or takes one back): a final line like any other; 1 - a value somewhere in a sentence ("The
    final answer is that Cora lives there"): a final line only if the response has no better one,
    so these come last; 0 - no value: not a marker."""
    budget, seen, weak = [MAX_LOOSE], {}, []
    for i in range(len(lines) - 1, -1, -1):
        ln = lines[i]
        mk = _line_marker(ln)
        if mk is None:
            continue
        s, e, strict = mk
        rest, j = ln[e:], i
        if _is_blank(rest):                      # heading form: the value is on a later line
            rest = ""
            for k in range(i + 1, len(lines)):
                if _is_blank(lines[k]):
                    continue
                if _line_marker(lines[k]) is None:
                    rest, j = lines[k], k
                break
        full = rest.strip()
        ans = full[:MAX_LINE]
        if not ans or _is_placeholder(ans, labels):
            continue
        # a line that runs on past the cap and names further values there is not one value
        over = full[MAX_LINE:].lower() if len(full) > MAX_LINE else ""
        runs_on = bool(over) and (bool(re.search(r"\d", over)) or any(lab in over for lab in labels))
        found = (i, j, (None if runs_on else ans), s <= _OPENS_MAX and bool(_LINE_LEAD.match(ln[:s])))
        if not strict and gradable is not None:
            if runs_on:
                continue
            if ans not in seen:
                if budget[0] <= 0:
                    continue
                budget[0] -= 1
                seen[ans] = int(gradable(ans))
            if not seen[ans]:
                continue
            if seen[ans] == 1:
                weak.append(found)
                continue
        yield found
    for found in weak:
        yield found


def committed_answer(text, labels=None, gradable=None, takes_back=None):
    """(answer_text, "marker") - or (None, why) when the response commits to nothing.

    The text is that of a FINISHED generation: an unfinished one never gets here (grade_one fails
    it on the row, rule 0).
    labels: the labels of a label test; a bracketed label ("<Cora>") is then an answer, not the
    quoted placeholder.
    gradable: answer_text -> 0 / 1 / 2, how well the text reads as a value of the test's type (see
    _markers_backwards). A sentence-form marker counts only if it does (rule 2); None accepts every
    marker.
    takes_back: (answer_text, next_line) -> bool, does the line after the final line take the
    answer back; None: only the retraction openers (_TAKES_BACK) are looked for."""
    if not isinstance(text, str) or not text.strip():
        return None, "no answer: empty response"
    lines = text.split("\n")
    marks = _markers_backwards(lines, set(str(x).lower() for x in (labels or ())), gradable)
    for _, j, ans, _ in marks:
        if ans is None:
            return None, "several values: the final line runs on for more than %d characters" % MAX_LINE
        # The line must be final. Text after it is not read - except the next line with text: if
        # that takes the answer back ("Wait, ...", "No wait, it is 35", "Or 35") nothing is committed.
        for k in range(j + 1, len(lines)):
            if _is_blank(lines[k]):
                continue
            nxt = lines[k][:_NEXT_MAX]
            if _TAKES_BACK.match(nxt) or (takes_back is not None and takes_back(ans, nxt)):
                return None, "the final line is taken back by the line after it: '%s'" % lines[k].strip()[:40]
            break
        return ans, "marker"
    return None, _NO_MARKER


# ----------------------------------------------------------------------------------------------
# 2. Typography
# ----------------------------------------------------------------------------------------------

_VULGAR = {"\u00bd": "1/2", "\u2153": "1/3", "\u2154": "2/3", "\u00bc": "1/4", "\u00be": "3/4",
           "\u2155": "1/5", "\u2156": "2/5", "\u2157": "3/5", "\u2158": "4/5", "\u2159": "1/6",
           "\u215a": "5/6", "\u215b": "1/8", "\u215c": "3/8", "\u215d": "5/8", "\u215e": "7/8"}

# <answer>7</answer>, <b>7</b>, <eos> ...: markup around the value. Any OTHER bracketed text is
# content whose author kept the placeholder's brackets: "<42>", "<Cora>".
_KNOWN_TAGS = {"answer", "final", "final_answer", "finalanswer", "value", "result", "output", "response",
               "b", "i", "u", "em", "strong", "code", "p", "br", "span", "div", "sub", "sup",
               "pre", "tt", "mark", "small", "big", "center", "font", "li", "ul", "ol", "h1", "h2", "h3", "h4",
               "td", "tr", "table", "think", "thinking", "reasoning", "eos", "bos", "pad", "unk", "eot",
               "end_of_turn", "start_of_turn", "endoftext", "end"}
_PAIR = {"(": ")", "[": "]", "{": "}"}
_OPENER = {")": "(", "]": "[", "}": "{"}
# struck-out text is withdrawn text: "~~28~~ 29" says 29
_STRUCK = re.compile(r"~~.*?~~|<(s|del|strike)\b[^<>]*>.*?</\1\s*>", re.I)
# "\cong" / U+2245, and the modulus that makes it a congruence sign (see _plain)
_CONG = re.compile(r"\\cong(?![A-Za-z])|\u2245")
_MODULUS_AHEAD = re.compile(r"\\[bp]?mod(?![A-Za-z])|\bmod(?:ulo)?\b", re.I)


def _angle(m):
    inner = m.group(1).strip()
    name = inner.strip("/").split(" ")[0].lower() if inner.strip("/") else ""
    if inner.startswith("/") or inner.endswith("/") or name in _KNOWN_TAGS:
        return " "
    return " " + inner + " "


def _strip_wrappers(t, names):
    r"""\boxed{X} -> X, \text{X} -> X ... (brace-balanced, repeated)."""
    pat = re.compile(r"\\(?:" + "|".join(names) + r")\s*\{")
    while True:
        m = pat.search(t)
        if not m:
            return t
        depth, p = 1, m.end()
        while p < len(t) and depth:
            if t[p] == "{":
                depth += 1
            elif t[p] == "}":
                depth -= 1
            p += 1
        inner = t[m.end():p - 1] if depth == 0 else t[m.end():]
        t = t[:m.start()] + " " + inner + " " + t[p:]


def _drop_unmatched_closers(t):
    """'} 42}' -> ' 42': closers left over when the marker itself sat inside \\boxed{ or \\text{."""
    stack, drop = [], []
    for i, ch in enumerate(t):
        if ch in _PAIR:
            stack.append(ch)
        elif ch in _OPENER:
            want = _OPENER[ch]
            if want in stack:
                while stack.pop() != want:
                    pass
            else:
                drop.append(i)
    if not drop:
        return t
    drop = set(drop)
    return "".join(ch for i, ch in enumerate(t) if i not in drop)


def _plain(ans):
    """Strip presentation so that the same value reads the same way."""
    t = _STRUCK.sub(" ", ans)
    for k, v in _VULGAR.items():
        t = t.replace(k, " " + v + " ")
    t = (t.replace("\u2212", "-").replace("\u2013", "-").replace("\u2014", " - ")
          .replace("\u2044", "/").replace("\u2215", "/").replace("\\/", "/").replace("\u00f7", "/")
          .replace("\u00a0", " ").replace("\u2009", " ").replace("\u202f", " "))
    t = _strip_wrappers(t, ["boxed", "fbox", "text", "textbf", "textit", "texttt", "mathrm", "mathbf",
                            "mathit", "mathsf", "mathtt", "mathbb", "operatorname", "mbox"])
    t = re.sub(r"\\[dtc]?frac(?![A-Za-z])", r"\\frac", t)
    # Comparison signs, one spelling each, BEFORE "=" is read as a relation sign: ">= 96" is a bound
    # and "!= 96" a rejection - not "= 96". (Until 2026-12-07 the line was split at the "=" inside
    # them, so ">= 96", "x >= 96", "!= 96" and "=/= 96" all read as 96.) "=>" stays an arrow.
    t = re.sub(r"\\(?:neq|ne|not[ \t]*=)(?![A-Za-z])|!==?|=/=|<>", " \u2260 ", t)
    t = re.sub(r"\\(?:geqslant|geq|ge)(?![A-Za-z])|(?<![-=<>])>=|[\u2a7e\u2267]", " \u2265 ", t)
    t = re.sub(r"\\(?:leqslant|leq|le)(?![A-Za-z])|<=(?![=>])|=<(?![=<])|[\u2a7d\u2266]", " \u2264 ", t)
    t = re.sub(r"\{\s*(\d+)\s*\\over\s*(\d+)\s*\}", r" \1/\2 ", t)     # {35 \over 41}
    t = re.sub(r"\\equiv(?![A-Za-z])", " \u2261 ", t)
    # "\cong" and its sign (U+2245, "approximately equal to"): a congruence sign where a modulus
    # follows on the line - "N \cong 747 (mod 2205)" -, an approximation everywhere else. (Until
    # 2026-12-08 it was a congruence sign everywhere, so "\cong 96" and "x \cong 96" read as 96.)
    t = _CONG.sub(lambda m: " \u2261 " if _MODULUS_AHEAD.search(m.string, m.end()) else " \u2248 ", t)
    t = re.sub(r"\\(?:approx|simeq|sim)(?![A-Za-z])", " \u2248 ", t)
    # the other spellings of "approximately": the tilde operator, the full-width tilde, the small tilde
    # and the wave dash are "~"; "~=", "=~" and the "asymptotically / almost equal" signs are the one
    # sign. (Until 2026-12-08 "~= 96" and the tilde operator in front of 96 read as 96.)
    t = re.sub(r"[\u223c\uff5e\u02dc\u301c]", "~", t)
    t = re.sub(r"~=|=~|[\u2243\u224a\u2252]", " \u2248 ", t)
    # ... and the rarer signs (leftovers of the fourth review, 2026-12-08; each read as the value behind it
    # until then): "not almost equal to" and its three relatives reject the value like "!="; six more signs
    # of an approximation are the one sign; "much greater than" and "much less than" are bounds.
    t = re.sub(r"[\u2249\u2247\u2244\u2241]", " \u2260 ", t)
    t = re.sub(r"[\u2246\u224b\u2242\u224c\u224d\u2250]", " \u2248 ", t)
    t = t.replace("\u226b", " > ").replace("\u226a", " < ")
    t = re.sub(r"\\(?:to|rightarrow|Rightarrow|implies|Longrightarrow|longrightarrow)(?![A-Za-z])", " \u2192 ", t)
    t = re.sub(r"\\(?:cdot|times)(?![A-Za-z])", " \u00d7 ", t)
    t = re.sub(r"\\div(?![A-Za-z])", " / ", t)
    t = re.sub(r"\\[bp]?mod\s*\{([^{}]*)\}", r" mod \1 ", t)          # \pmod{2205}
    t = re.sub(r"\\[bp]?mod(?![A-Za-z])", " mod ", t)
    t = re.sub(r"\\(?:left|right|displaystyle|quad|qquad)(?![A-Za-z])|\\[,;:! ]", " ", t)
    t = t.replace("\\%", "%").replace("{,}", ",")
    t = re.sub(r"\\[()\[\]]", " ", t)
    t = t.replace("$", " ").replace("`", " ")
    t = re.sub(r"\*{2,}|_{2,}", " ", t)                  # bold
    t = re.sub(r"(?<![\w)])\*(?=\S)|(?<=\S)\*(?![\w(])", " ", t)   # *italic* (a spaced * stays an operator)
    t = re.sub(r"(?<![\w}])_(?=[^\s_{])|(?<=[^\s_])_(?![\w{])", " ", t)   # _italic_ (x_N keeps its index)
    t = re.sub(r"<\|[^<>\n]{1,40}?\|>", " ", t)          # special tokens
    t = re.sub(r"<\s*(/?[^<>\n]{1,40}?)\s*>", _angle, t)  # <answer>7</answer>, <42>, <Cora>
    # arithmetic written in words between two numbers: "14/81 divided by 82/405", "6 x 7", "3 times 4"
    t = re.sub(r"(?<=\d)\s+divided\s+by\s+(?=\d)", " / ", t, flags=re.I)
    t = re.sub(r"(?<=\d)\s*(?:\bx\b|\btimes\b|\bmultiplied\s+by\b)\s*(?=\d)", " \u00d7 ", t, flags=re.I)
    t = re.sub(r"(?<=\d)\s+plus\s+(?=\d)", " + ", t, flags=re.I)
    t = re.sub(r"(?<=\d)\s+minus\s+(?=\d)", " - ", t, flags=re.I)
    t = _drop_unmatched_closers(t)
    t = re.sub(r"[\s.;,*_]+$", "", t)                    # trailing full stop
    # "Final answer:: 7", "*Final answer:* 7", and an arrow in front of the value: "Final answer: => 7"
    t = re.sub(r"^(?:[-=]>|[\u2192\u21d2]|[\s:=*_])+", "", t)
    return t.strip()


def _unwrap(t):
    """(42) -> 42, [5, 4, 1] -> 5, 4, 1, {42} -> 42: brackets around the WHOLE answer."""
    for _ in range(8):
        t = t.strip()
        if len(t) < 2 or t[0] not in _PAIR:
            break
        opener, closer, depth, end = t[0], _PAIR[t[0]], 0, -1
        for i, ch in enumerate(t):
            if ch == opener:
                depth += 1
            elif ch == closer:
                depth -= 1
                if depth == 0:
                    end = i
                    break
        if end != len(t) - 1:
            break
        t = t[1:-1]
    return t


def _split_parens(t):
    """(text outside the parentheticals, [their contents]). Parentheticals qualify the answer -
    '961 (mod 1000)', '7/12 (about 0.58)' - and are not read as part of it. One pass; an
    unclosed parenthetical runs to the end of the line."""
    t = _unwrap(t)
    out, inner, cur, depth = [], [], [], 0
    for ch in t:
        if ch in "([":
            if depth == 0:
                out.append(" ")
                cur = []
            else:
                cur.append(ch)
            depth += 1
        elif ch in ")]":
            if depth:
                depth -= 1
                if depth == 0:
                    inner.append("".join(cur))
                else:
                    cur.append(ch)
        elif depth == 0:
            out.append(ch)
        else:
            cur.append(ch)
    if depth:
        inner.append("".join(cur))
    t = "".join(out)
    return (t if t.strip() else ""), inner


def _no_parens(t):
    return _split_parens(t)[0]


# ----------------------------------------------------------------------------------------------
# 3. Words that make a line say more, or less, than one value
# ----------------------------------------------------------------------------------------------

# A hedge, a condition, a contrast or a retraction. Next to a second value (or label) any of
# these fails the line; a line with ONE value may carry them ("probably 42" commits to 42).
_UNSURE = re.compile(
    r"\b(?:or|either|maybe|perhaps|possibly|probably|alternatively|otherwise|else|unless|if|whether|depending"
    r"|though|although|but|however|whereas|wait|actually|correction|corrected|sorry|oops|hmm|unsure|uncertain"
    r"|guess|might|could|oder)\b"
    r"|\bnot[ \t]+(?:sure|certain)\b|\bin[ \t]+which[ \t]+case\b|\b(?:one|any)[ \t]+of\b|\bas[ \t]+well\b"
    r"|\b(?:also|equally|just[ \t]+as)[ \t]+(?:possible|plausible|valid|likely|consistent)\b"
    r"|\bno\b(?=[ \t]*[,.:;!?\-]|[ \t]*$)|\?", re.I)
# "42, because 6 groups of 7 make 42": what follows a because / since / as is the reason
_REASON = re.compile(r"\b(?:because|since|given|as)\b", re.I)
_REASON_END = re.compile(r";|\.\s")
# A parenthetical is ignored unless it offers an alternative: "(or 140 if mirror images are
# identified)", "(140 if reflections count)", "(could be 35)".
_PAREN_OPENS_HEDGE = re.compile(r"\s*(?:or|alternatively|possibly|maybe|perhaps|else|otherwise)\b", re.I)
_PAREN_HEDGE_WORD = re.compile(r"\b(?:or|possible|possibly|maybe|perhaps|could|might|alternatively)\b", re.I)
_PAREN_COND = r"[ \t]+(?:[a-z%]+[ \t]+)?(?:if|unless|otherwise|without|assuming)\b"
# Inside a parenthetical: ANOTHER value that stands right behind one of these takes the answer back
# or is claimed in its place - "(no wait, 35)", "(actually 35)", "(should be 35)", "(it is 35)".
# Until 2026-12-06 only "or / maybe / perhaps ..." were looked for, so all of these passed on 32.
_RETRACT_BEFORE = re.compile(
    r"\b(?:wait|actually|no|nope|correction|corrected|sorry|apologies|oops|hmm+|um+|uh+|well|scratch[ \t]+that"
    r"|strike[ \t]+that|i[ \t]+mean|i[ \t]+meant|make[ \t]+(?:that|it)|really|truly|in[ \t]+fact|on[ \t]+reflection"
    r"|on[ \t]+second[ \t]+thoughts?|rather|edit|update|final|now|typo|mistake|wrong|incorrect|revised(?:[ \t]+to)?"
    r"|changed?[ \t]+to|hold[ \t]+on|hang[ \t]+on|(?:should|must|ought[ \t]+to|has[ \t]+to)[ \t]+(?:be|read)"
    r"|i\.[ \t]*e\.?|that[ \t]+is|namely|(?:more[ \t]+)?precisely|or[ \t]+rather"
    r"|(?:it|this|that|which)(?:'s|\u2019s|[ \t]+is|[ \t]+was))(?:[ \t]+(?:actually|really))?[ \t,:;.!\-\u2013\u2014]*[-+]?$",
    re.I)
_PAREN_REASON = re.compile(r"[ \t]*(?:because|since|given|as(?![ \t]+(?:well|is|are|was)\b))\b", re.I)
# words that follow a number without making it a count of things: "(35 total)", "(35 instead)"
_NOT_A_THING = {"total", "overall", "altogether", "instead", "rather", "actually", "really", "exactly", "correct",
                "right", "now", "then", "maybe", "probably", "possibly", "perhaps", "otherwise", "also", "too", "again",
                "here", "there", "though", "although", "however", "unless", "because", "since", "when", "where", "while",
                "using", "via", "after", "before", "under", "over", "into", "onto", "upon", "without", "within"}
# the line opens by refusing to answer
_NEGATED = re.compile(r"\s*(?:not|never|neither|cannot|unknown|unclear|undetermined|unsure)\b", re.I)
# ... unless it opens by rejecting one value in favour of another: "not 87 but 96" states 96 (the
# rejected value is struck like every other one; until 2026-12-07 the line failed on its first word)
_NOT_BUT = re.compile(r"\s*not[ \t]+[^,;:!?\n]{1,40}?[,;]?[ \t]+but[ \t]+(?:rather[ \t]+)?[^\s]", re.I)
# words that negate what follows them (looked for in the three words before a value or label)
_NEG_WORDS = {"not", "never", "nor", "neither", "than", "instead", "unlike", "except", "excluding",
              "isn", "aren", "wasn", "cannot"}


def _window(before, n=3):
    """The last n words of the clause that `before` ends in."""
    marked = re.sub(r"[,;:.!?|/]|\s-+\s", " | ", before)        # a spaced dash ends a clause: "no - Eve"
    out = []
    for tk in reversed(re.sub(r"[^a-z0-9| ]", " ", marked).split()[-n:]):
        if tk in ("|", "but", "so", "thus", "hence", "therefore"):
            break                                    # "not 87 but 96", "27 is not possible so 28": the negation ends there
        out.append(tk)
    return out


# ----------------------------------------------------------------------------------------------
# 4. Numbers
# ----------------------------------------------------------------------------------------------

_GROUPED = re.compile(r"(?<![\w.,/])(\d{1,3}(?:[, '\u2019_]\d{3})+)(?![\d,/])")
_TOKEN = re.compile(
    r"\\frac\s*\{\s*(?P<tn>[-+]?\d+)\s*\}\s*\{\s*(?P<td>\d+)\s*\}"
    r"|\\frac\s*(?P<sn>\d)\s*(?P<sd>\d)"
    r"|(?<![\w.])(?P<mw>\d+)[ ]+(?P<mn>\d+)\s*/\s*(?P<md>\d+)(?![\w/]|\.\d)"
    r"|(?<![\w.])(?P<pn>\d+)\s*/\s*(?P<pd>\d+)(?![\w/]|\.\d)"
    r"|(?<![A-Za-z_\d.])(?P<num>\d+(?:\.\d+)?)(?P<pct>\s*%)?")
_RELATION = re.compile(
    r"=>|->|[=\u2261\u2248\u2245\u2192\u21d2\u27f9:]"
    r"|\b(?:is|are|equals?|gives|yields|totals?|sum(?:s|ming)?[ \t]+to|adds?[ \t]+up[ \t]+to|comes?[ \t]+to"
    r"|amounts?[ \t]+to)\b", re.I)
_SPLIT = re.compile(_RELATION.pattern + r"|\bor\b", re.I)
_OPERATOR = re.compile(r"[\^*/\u00d7\u00b7%+!\\<>{}\u2264\u2265\u00b1\u2020]|\bmod\b|\d")
# between two numbers of one segment: an operator makes them a calculation, anything else
# ("5 knaves and 2 knights", "42 hours and 30 minutes") makes them two values
_CALC = re.compile(r"[\^*/\u00d7\u00b7+\\<>{}\u2264\u2265\u00b1]|^\s*-\s*$|\bmodq?\b")
# Where the answer ends and its rationale begins: "42, because ...", "16 minutes via Arden",
# "28 hours. 27 is impossible", "99 of the 115 sizes", "42 - the product of 6 and 7".
_TAIL_SEP = re.compile(
    r"[;,]|\.\s+|\s-\s+(?=[A-Za-z]{2})"
    r"|\b(?:because|since|as|which|where|so|by|using|via|with|from|after|when|if|given|but|though|although"
    r"|while|whereas|assuming|for|of|in|not|namely|rather|instead|i\.e|e\.g)\b", re.I)
_STARTS_NUM = re.compile(r"\s*[-+]?(?:\d|\\frac)")
# "9/19 or about 47.4%", "9/19 ~ 0.47": a rounded gloss of a fraction is not a second value
_APPROX = re.compile(
    r"(?:[,;]?\s*\b(?:or|i\.e\.?,?|that is,?|which is|so)\s+)?"
    r"(?:\babout\b|\bapprox(?:imately\b|\.|\b)|\broughly\b|\baround\b|\bnearly\b|~|\u2248)\s*"
    r"\d+(?:\.\d+)?\s*%?(?!\s*/|\d|\.\d)", re.I)

# --- values the line rejects or modifies (struck before the line is read) ----------------------
_STOP = (r"is\b|was\b|are\b|were\b|not\b|no\b|cannot\b|can\b|does\b|did\b|do\b|will\b|would\b|should\b|could\b"
         r"|may\b|might\b|must\b|seems?\b|looks?\b|appears?\b|proves?\b|fails?\b|failed\b|too\b|never\b|but\b|and\b"
         r"|or\b|though\b|although\b|however\b|which\b|that\b|this\b|it\b|if\b|so\b|because\b|since\b")
_UNITW = r"(?:[ \t]+(?!" + _STOP + r")[a-z%]+){0,2}"
_AFFIRM = (r"(?:beaten|improved|reduced|lowered|bettered|shortened|undercut|exceeded|increased|raised|excluded|ruled"
           r"|wrong|incorrect|impossible|just|only|merely|in[ \t]+doubt|reducible|simplified|simplifiable|surpassed)")
_LINK = r"[ \t,]*(?:(?:but|and|though|although|however|which|that|this|it)[ \t]+)*"
_COPULA = (r"(?:is|was|are|were|seems?|looks?|appears?|proves?|would[ \t]+be|must[ \t]+be|turns[ \t]+out"
           r"(?:[ \t]+to[ \t]+be)?)")
_ADVERB = r"(?:(?:\w+ly|just|also|still|in[ \t]+fact)[ \t]+)?"
# A value the line REJECTS is struck: "27 is impossible", "28? No.", "not 82", "anything but 541".
_REJ_AFTER = re.compile(
    _UNITW + r"[ \t]*\?+[\s,;:.\-]*(?:no|nope|nah|wrong|incorrect)\b"                                # "28? No."
    r"|" + _UNITW + _LINK + r"(?:" + _COPULA + r"[ \t]+)?" + _ADVERB +
    r"(?:wrong|incorrect|false|impossible(?![ \t]+to[ \t]+(?:beat|improve|reduce|lower|shorten|undercut|better))"
    r"|unattainable|unachievable|unreachable|infeasible|invalid|mistaken"
    r"|erroneous|ruled[ \t]+out|excluded|rejected|eliminated|discarded"
    r"|too[ \t]+(?:low|high|small|large|big|few|many|short|long|little|much)|fails?|failed)\b"
    r"|" + _UNITW + _LINK +
    r"(?:(?:is|was|are|were|does|did|do|can|could|will|would|should|may|might|must)"
    r"(?:[ \t]+\w+ly)?[ \t]*(?:not|n't|n\u2019t|never)"
    r"|isn't|cannot|can't)\b(?![ \t]+(?:be[ \t]+)?" + _AFFIRM + r")", re.I)
_REJ_BEFORE = re.compile(
    r"\b(?:(?:anything|everything|anyone|anybody|everyone|everybody|all|any[ \t]+\w+)[ \t]+(?:but|except)"
    r"|other[ \t]+than|apart[ \t]+from"
    # a value the line names as the one it replaced: "96 (corrected from 87)", "96, previously 87"
    r"|(?:corrected|changed|revised|updated|amended|reduced|increased|raised|lowered|up|down)[ \t]+from"
    r"|previously|formerly|originally|no[ \t]+longer|used[ \t]+to[ \t]+be)[ \t]+(?:(?:the|a|an)[ \t]+)?[-+]?$"
    # "!= 96", "=/= 96", "<> 96" (all folded onto the one sign by _plain): the value is rejected
    r"|\u2260[ \t]*[-+]?$", re.I)
# "> 96", ">= 96", "x <= 96": a bound. The sign marks the value behind it unless it compares two
# numbers ("95 < 96" in a rationale is arithmetic) or is the head of an arrow ("->", "=>").
_CMP_BEFORE = re.compile(r"(?<![-=])[<>\u2264\u2265][ \t]*[-+]?$")
_CMP_OPERAND = re.compile(r"[\d)\]}\u2020][ \t]*$")
# A value the line MODIFIES is not the exact value the prompt asks for: a bound ("over 28 hours",
# "at least 28", "28 or more"), an approximation ("about 28", "~28", "28 or so") or a multiple
# ("twice 32", "32 thousand", "32k"). It stays a number of the line - so it still clashes with
# a second value - but is marked and can never be read as the answer.
_MOD_BEFORE = re.compile(
    r"(?:\b(?:over|under|above|below|beyond|exceeds?|exceeding"
    r"|at[ \t]+(?:the[ \t]+)?(?:very[ \t]+)?(?:least|most)|at[ \t]+(?:an?[ \t]+|the[ \t]+)?(?:minimum|maximum)"
    r"|upwards[ \t]+of|north[ \t]+of|south[ \t]+of|close[ \t]+to|near|some|in[ \t]+the[ \t]+region[ \t]+of"
    r"|ballpark|in[ \t]+the[ \t]+(?:neighbou?rhood|ballpark|vicinity)[ \t]+of"
    r"|(?:more|less|fewer|greater|smaller|larger|higher|lower)[ \t]+than"
    r"|(?<!add )(?<!adds )(?<!adding )(?<!sum )(?<!sums )up[ \t]+to|upto"
    r"|about|approximately|approx\.?|roughly|around|nearly|almost|circa|ca\.?|est\.?|estimated"
    r"|aprox\.?|apprx\.?|appr\.?|apx\.?"       # "aprox 96" and its like (the pass of 2026-12-09)
    # the final check of 2026-12-09: "appx 96", "near to 96", "nigh on 96", "rounding gives 96"
    r"|appx\.?|near[ \t]+to|nigh(?:[ \t]+on)?|rounding[ \t]+(?:gives|yields)"
    # fourth review, 2026-12-08: further spellings of an approximation (all read as the value until then)
    # ("of the order of" and "in the order of": leftovers of that review, closed in the pass of 2026-12-09)
    r"|more[ \t]+or[ \t]+less|something[ \t]+like|(?:on|of|in)[ \t]+the[ \t]+order[ \t]+of|rough|approximate"
    r"|round(?:ed|s|ing)[ \t]+(?:(?:up|down|off)[ \t]+)?to"
    r"|twice|thrice|double|triple|half(?:[ \t]+of)?)[ \t]+"
    # "roughly: 96", "estimate: 96" - the approximation word and a colon; "approximately equal to 96",
    # "roughly speaking, 96"; and the word in front of an equals sign: "approximately = 96", "approx = 96"
    r"|\b(?:about|approximately|approx\.?|roughly|around|circa|estimated?|est\.?|ballpark)[ \t]*[:=][ \t]*"
    r"|\b(?:about|approximately|approx\.?|roughly|around|nearly|almost)[ \t]+(?:equal[ \t]+to|equals?)[ \t]+"
    r"|\b(?:roughly|approximately|broadly|loosely)[ \t]+speaking,?[ \t]+"
    # the final check of 2026-12-09: "approximate value: 96", "approximate value 96", "the approximate value
    # is 96", "a rough figure of 96" - the approximation word qualifies a noun that stands for the answer
    r"|\b(?:approximate|approx\.?|rough|estimated)[ \t]+(?:value|figure|number|answer|result|total|count)"
    r"(?:[ \t]*[:=]|[ \t]+(?:is|of|was))?[ \t]*"
    r"|\bc\.[ \t]*|[~\u2248\u2243][ \t]*)"
    r"(?:(?:the|a|an|about|approximately|roughly|exactly)[ \t]+)?[-+]?$", re.I)
_UNIT1 = r"(?:[ \t]+(?!" + _STOP + r"|with\b|from\b|in\b|by\b|for\b|of\b|at\b|on\b|to\b|per\b|via\b|using\b)[a-z%]+)?"
# what an approximation word may qualify INSTEAD of the answer: "96, roughly a third of the total"
_PROPORTION = (r"(?:(?:a|an|one|two|three|four|five|six|seven|eight|nine)[ \t-]+)?"
               r"(?:half|halves|thirds?|quarters?|fifths?|sixths?|sevenths?|eighths?|ninths?|tenths?)\b")
_MOD_AFTER = re.compile(
    r"k\b|[ \t]*-?[ \t]*ish\b|[ \t]*(?:thousand|million|billion|trillion|hundred|dozen|squared|cubed|factorial)\b"
    # "96+", "96 plus", "96-plus" - not "96 + 4" and not "96 plus 4"
    r"|[ \t]*\+(?![ \t]*[\d(\\a-z])|[ \t]*-?[ \t]*plus\b(?![ \t]*[\d(])"
    r"|" + _UNIT1 + r"[ \t,]+(?:or[ \t]+(?:so|more|less|fewer|thereabouts?|greater|higher|lower|above|below|under|over)"
    r"|give[ \t]+or[ \t]+take|at[ \t]+(?:the[ \t]+)?(?:very[ \t]+)?(?:least|most|best|worst)"
    r"|at[ \t]+(?:an?[ \t]+|the[ \t]+)?(?:minimum|maximum)|and[ \t]+(?:up|above|more|counting|change)"
    # "96, roughly a third of the total" approximates the third, not the 96 (failed until 2026-12-08)
    r"|(?:approximately|roughly)(?![ \t]+" + _PROPORTION + r")"
    r"|approx\b|more[ \t]+or[ \t]+less|tops|estimated|est\b|ballpark|thereabouts?|rounded"
    # leftovers of the fourth review (closed in the pass of 2026-12-09; read as 96 until then):
    # "96 to the nearest integer", "96 after rounding", "96, when rounding"
    r"|to[ \t]+the[ \t]+(?:nearest|closest)[ \t]+[a-z]+|(?:after|when|with)[ \t]+rounding"
    # the final check of 2026-12-09: "96 if rounded", "96 when rounded", "96 to two significant figures",
    # "96 to 2 decimal places", "96, close enough"
    r"|(?:if|when|once)[ \t]+rounded|close[ \t]+enough"
    r"|to[ \t]+(?:\d+|one|two|three|four|five|six)[ \t]+(?:significant[ \t]+(?:figures?|digits?)|sig[ \t]+figs?|decimal[ \t]+places?))\b"
    # ... and a tilde or the "almost equal" sign that ends the clause: "96 ~", "96~" ("9/19 ~ 0.4737" goes on)
    r"|" + _UNIT1 + r"[ \t]*[~\u2248](?=[ \t]*(?:[,;:!)\]]|\.(?!\d)|$))"
    # fourth review, 2026-12-08: an approximation word that ENDS its clause - "96 about", "96, around.",
    # "96, nearly", "96 ca." (read as 96 until then); "96, about a third of the total" and "96
    # arrangements around the circle" say something else
    # ("96 something", "96-something": the pass of 2026-12-09)
    r"|" + _UNIT1 + r"[ \t,]+(?:about|around|nearly|almost|circa|ca|something)\b\.?(?=[ \t]*(?:[,;:!)\]]|\.(?!\d)|$))"
    r"|-(?:odd|something)\b"
    r"|" + _UNIT1 + r"[ \t]+(?:is|as)[ \t]+(?:an?|the)[ \t]+(?:lower|upper)[ \t]+bound\b", re.I)
# A value the line takes back behind punctuation, without a verb: "96 - no", "96, no.", "96. No.", "96:
# wrong", "96 no", and a cross behind it. Marked like a modified value: it can never be the answer and
# still clashes with any other value of the line ("96 - no, 87" states neither). "96, no doubt" and
# "96. No smaller value works" say something else: the word must end its clause. (Until 2026-12-07
# only "96? No." and "96 is wrong" were read, so all of these passed on 96.)
_BACK_AFTER = re.compile(
    _UNIT1 + r"[ \t]*(?:[,;:.!]+|-{1,2}|[\u2013\u2014])?[ \t]*"
    r"(?:(?:no|nope|nah|wrong|incorrect|false|not[ \t]+(?:right|correct|true|it)|ruled[ \t]+out|impossible)\b"
    r"(?=[ \t]*(?:[.,;:!)\]]|$))|[\u2717\u2718\u2716\u2715\u274c])", re.I)
# ... or in words that withdraw what was just said, anywhere between the value and the next one:
# "96, scrap that", "96 - never mind", "96 is no good", "96 (ignore that)"
_BACK_LATER = re.compile(
    r"\b(?:scratch|scrap|strike)[ \t]+that\b|\bnever[ \t]*mind\b|\b(?:ignore|forget|disregard)[ \t]+(?:that|this|it)\b"
    r"|\bno[ \t]+good\b|\bmy[ \t]+(?:mistake|bad|error)\b|\boops\b", re.I)
# A parenthetical without a value that still offers an alternative: "96 (or not)", "Cora (or the
# other one)", "96 (otherwise unknown)".
_PAREN_ALT = re.compile(r"\s*(?:or|alternatively|else|otherwise)\b", re.I)
# A parenthetical WITHOUT a number that turns the value in front of it into a bound or an
# approximation: "96 (at least)", "96 (approx.)", "96 (lower bound)". One with a number is read
# by _paren_problem; "(a guess)" and "(?)" leave one uncertain value, like "probably 96".
_PAREN_BOUND = re.compile(
    r"\s*(?:at[ \t]+(?:the[ \t]+)?(?:very[ \t]+)?(?:least|most)|at[ \t]+(?:an?[ \t]+|the[ \t]+)?(?:minimum|maximum)"
    r"|or[ \t]+(?:more|less|so|fewer|thereabouts|higher|lower|greater|above|below)|approx(?:imately|\.)?|roughly|about|around"
    r"|circa|ca\.?|more[ \t]+or[ \t]+less|give[ \t]+or[ \t]+take|estimated?|est\.?|an?[ \t]+estimate|ish|tops|plus|\+|ballpark"
    # fourth review, 2026-12-08 (all read as the value until then)
    r"|nearly|almost|near|rough|roughly[ \t]+speaking|approximate|approximately[ \t]+equal|(?:or[ \t]+)?thereabouts?"
    r"|rounded(?:[ \t]+(?:up|down|off))?(?:[ \t]+to[ \t]+(?:the[ \t]+)?(?:nearest|closest)[ \t]+[a-z]+(?:[ \t]+[a-z]+)?)?"
    r"|to[ \t]+the[ \t]+nearest[ \t]+[a-z]+(?:[ \t]+[a-z]+)?|±|\+[ \t]*/?[ \t]*-"
    # leftovers of that review (closed in the pass of 2026-12-09): "96 (nearest integer)", "96 (after
    # rounding)", "96 (~)" and the "almost equal" sign alone in the brackets. Without "to the", "nearest"
    # counts only in front of what a number is rounded to: "(nearest town first)" is no rounding.
    r"|to[ \t]+the[ \t]+closest[ \t]+[a-z]+(?:[ \t]+[a-z]+)?"
    r"|(?:nearest|closest)[ \t]+(?:integer|whole(?:[ \t]+number)?|number|unit|one|ten|hundred|thousand|tenth|hundredth"
    r"|thousandth|percent|point|value|minute|hour|day)s?"
    r"|(?:after|when|with)[ \t]+rounding|[~\u2248]"
    r"|close(?:[ \t]+enough)?"                  # "96 (close)", "96 (close enough)": the final check of 2026-12-09
    r"|(?:an?[ \t]+|the[ \t]+)?(?:lower|upper)[ \t]+bound)\s*[.!]?\s*", re.I)
# ... and one WITH a number that gives a tolerance: "96 (+-1)", "96 (give or take 2)", "96 (rounded to 2 places)",
# and - leftovers of the fourth review - "96 (+1/-1)" and "96 (within 1)": a remark that is nothing but
# "within" and a number ("96 (within the 100-step limit)" says something else)
_PAREN_TOLERANCE = re.compile(
    r"\s*(?:\xb1|\+[ \t]*/?[ \t]*-|give[ \t]+or[ \t]+take\b|rounded\b|to[ \t]+within\b"
    r"|\+[ \t]*\d+(?:\.\d+)?[ \t]*/[ \t]*-[ \t]*\d|within[ \t]+[-+]?\d+(?:\.\d+)?[ \t]*%?[ \t]*$)", re.I)
# ... or takes it back: "96 (wrong)", "96 (no)", "96 (not right)", a cross in brackets
_PAREN_BACK = re.compile(
    r"\s*(?:no|nope|nah|wrong|incorrect|false|not[ \t]+(?:right|correct|true|it)|ruled[ \t]+out|excluded|impossible|invalid"
    r"|[\u2717\u2718\u2716\u2715\u274c])\s*[.!]?\s*", re.I)
_MARK = "\u2020"                        # appended to a modified value
_GIVEN = "\u2021"                       # stands for a count of given things
# "the 9 jobs", "all 16 cases", "the first 3 moves": a count of things that are given
_DEFINITE = re.compile(
    r"\b(?:the|these|those|all|both|its|their|his|her|our|my)[ \t]+"
    r"(?:(?:first|last|next|other|remaining|same|given|initial|whole|only)[ \t]+)?$", re.I)
_NOUN = re.compile(r"\u2020?[ \t]+(?!(?:and|or|nor|but|are|is|was|were|the|for|not|with|from|than|then|that|this"
                   r"|which|out|per|mod|modq|plus|minus|times|divided)\b)([a-z]{3,})", re.I)

# --- numbers that may stand in the rationale next to the answer --------------------------------
_PREP = (r"(?:with|from|in|by|at|after|for|using|via|within|per|on|through|during|across|among|between|into|over)")
_DET = (r"(?:(?:the|a|an|all|these|those|its|their|only|exactly|just|about|some|each|every|at[ \t]+(?:most|least)"
        r"|up[ \t]+to|approximately|roughly|around|nearly|almost|over|under|(?:more|less|fewer)[ \t]+than)[ \t]+)?")
_GOVERNED = re.compile(r"\b" + _PREP + r"[ \t]+" + _DET + r"$", re.I)
_DET_ONLY = re.compile(r"^[ \t]*" + _DET + r"$", re.I)
_GOV_SEPS = {"with", "from", "in", "by", "for", "after", "using", "via"}
# what an answer of this suite is counted in; a number counted in something else is not an answer
_UNITS = {"point", "pt", "minute", "min", "hour", "hr", "h", "day", "d", "second", "sec", "week", "way", "size",
          "state", "string", "arrangement", "solution", "root", "stone", "move", "step", "integer", "case", "pile",
          "target", "value", "lamp", "bead", "tile", "job", "task", "node", "knave", "unit", "order", "time"}
# "... the answer is 35" claims the answer, wherever it stands
_CLAIM = re.compile(
    r"\b(?:answer|result|value|solution|total|sum|count|number|minimum|maximum|optimum|probability|code)[ \t]+"
    r"(?:(?:really|actually|truly|then|thus|therefore)[ \t]+)?"
    r"(?:is|was|are|=|:|equals|being|becomes|(?:must|should|would|will|may|might|could)[ \t]+be)[ \t]*$", re.I)
_RANGE_FROM = re.compile(r"\b(?:between|from)[ \t]+" + _DET + r"$", re.I)
_RANGE_TO = re.compile(r"(?:[ \t]+[a-z]+)?[ \t]+(?:and|to)[ \t]+", re.I)
_IDENT = re.compile(
    r"\b(?:steps?|cases?|clues?|houses?|nodes?|targets?|workers?|jobs?|piles?|options?|rules?|statements?|claims?"
    r"|towns?|roads?|rounds?|moves?|turns?|levels?|stages?|positions?|places?|rows?|columns?|lines?|items?|tasks?"
    r"|slots?|machines?|boxes|box|urns?|bags?|players?|teams?|groups?|types?|parts?|phases?|sizes?|tags?"
    r"|length|depth|degree|index|period|modulus|base|exponent|order|cost|weight|distance|day|week|hour|minute"
    r"|time)[ \t]+$", re.I)
# inside a parenthetical that holds another value: words that offer it as an alternative without
# one of the hedge words of _UNSURE - "(alt. 87)", "(another reading gives 87)", "(second option: 87)"
_PAREN_OTHER = re.compile(
    r"\balt\.?(?=[ \t:=]*[-+]?(?:\d|\\frac))"
    r"|\b(?:another|other|alternative|alternate|different|second|2nd)[ \t]+(?:\w+[ \t]+)?"
    r"(?:option|reading|answer|value|possibility|solution|result|method|approach|candidate|interpretation|count)\b", re.I)
_ARITH_BEFORE = re.compile(r"(?:[+*/\u00d7\u00b7^<>\u2264\u2265{_]|[\d)\]}][ \t]*-)[ \t]*$")
_ARITH_AFTER = re.compile(r"[ \t]*(?:[+*/\u00d7\u00b7^<>\u2264\u2265!}]|-[ \t]*[\d(\\]|modq\b)")
_LISTED = re.compile(r"[ \t]*(?:,|and|,[ \t]*and|&)[ \t]*", re.I)


def _ungroup(t):
    return _GROUPED.sub(lambda m: re.sub(r"[, '\u2019_]", "", m.group(1)), t)


def _tokens(t):
    """[(start, end, Fraction, is_fraction_form)] for every value written in t."""
    out = []
    for m in _TOKEN.finditer(t):
        frac = True
        try:
            if m.group("tn") is not None:
                v = Fraction(int(m.group("tn")), int(m.group("td")))
            elif m.group("sn") is not None:
                v = Fraction(int(m.group("sn")), int(m.group("sd")))
            elif m.group("mw") is not None:
                v = int(m.group("mw")) + Fraction(int(m.group("mn")), int(m.group("md")))
            elif m.group("pn") is not None:
                v = Fraction(int(m.group("pn")), int(m.group("pd")))
            else:
                frac = False
                v = Fraction(m.group("num"))
                if m.group("pct"):
                    v = v / 100
        except ZeroDivisionError:
            return None                              # a/0: nothing sensible is stated
        # a '-' glued to the value is a sign unless it is a binary operator: after a digit or a
        # closing bracket (11 -35), or glued to a letter (x-3)
        k = m.start() - 1
        signed_inside = m.group("tn") is not None and m.group("tn")[0] in "+-"
        if k >= 0 and t[k] == "-" and not signed_inside:
            q, spaced = k - 1, False
            while q >= 0 and t[q] == " ":
                q, spaced = q - 1, True
            if q < 0 or not (t[q].isdigit() or t[q] in ")]}" or (t[q].isalpha() and not spaced)):
                v = -v
        out.append((m.start(), m.end(), v, frac))
    return out


def _bounded_by_sign(before):
    """`before` ends in a comparison sign that bounds the value behind it: "> ", "x >= ", "N <= ".
    Not when the sign compares two numbers ("95 < 96") and not for the head of an arrow."""
    m = _CMP_BEFORE.search(before)
    return bool(m) and not _CMP_OPERAND.search(before[:m.start()])


def _strike_rejected(t):
    """(text, changed): the values the line does not offer as its answer are taken out of play.

    rejected  -> replaced by 'it':  not 82 | instead of 42 | 27 is impossible | 28? No.
    given     -> replaced by 'it':  the 9 jobs | all 16 cases
    modified  -> marked, kept:      more than 28 | about 28 | twice 32 | 32 thousand | 28 or more
    changed: how many values were rejected or modified."""
    toks = _tokens(t)
    if not toks:
        return t, 0
    out, pos, changed = [], 0, 0
    for k, (s, e, _, _) in enumerate(toks):
        before = t[max(0, s - 80):s]
        upto = toks[k + 1][0] if k + 1 < len(toks) else len(t)
        if (_REJ_BEFORE.search(before) or _REJ_AFTER.match(t[e:e + 160])
                or _NEG_WORDS.intersection(_window(before.lower()))):
            changed += 1
            out.append(t[pos:s] + " it ")
        elif (_MOD_BEFORE.search(before) or _MOD_AFTER.match(t[e:e + 80]) or _bounded_by_sign(before)
              or _BACK_AFTER.match(t[e:e + 60]) or _BACK_LATER.search(t[e:min(upto, e + 160)])):
            changed += 1
            out.append(t[pos:e] + _MARK)
        elif _DEFINITE.search(before) and _NOUN.match(t[e:e + 40]):
            out.append(t[pos:s] + " " + _GIVEN + " ")
        else:
            continue
        pos = e
    out.append(t[pos:])
    return "".join(out), changed


def _prepare(ans, prefer_fraction=False):
    """(text ready to be read, None, changed) or (None, why, 0): presentation stripped,
    parentheticals dropped, qualifiers and rejected values removed. changed: how many values
    the line named only to reject or modify them."""
    t, inner = _split_parens(_plain(ans).replace(_MARK, " ").replace(_GIVEN, " "))
    for p in inner:
        if not re.search(r"\d", p):
            if _PAREN_BOUND.fullmatch(p):
                return None, "no value (a bound, an approximation, a multiple or a value the line takes back is not a value)", 0
            if _PAREN_BACK.fullmatch(p) or _BACK_LATER.search(p):
                return None, "no value (the remark in brackets takes the value back)", 0
            if _PAREN_ALT.match(p):
                return None, "several different values (the parenthetical offers an alternative)", 0
            continue
        if _PAREN_TOLERANCE.match(p):
            return None, "no value (a bound, an approximation, a multiple or a value the line takes back is not a value)", 0
        if (_PAREN_OPENS_HEDGE.match(p) or _PAREN_HEDGE_WORD.search(p)
                or re.search(r"\d(?:st|nd|rd|th)?" + _PAREN_COND, p, re.I)):
            return None, "several different values (the parenthetical offers an alternative)", 0
    t = _ungroup(t)
    t = re.sub(r"\b\d+-digit\b", "digit", t)         # "the 3-digit number 541"
    t = re.sub(r"\bmod(?:ulo)?\s*\d+", " modq ", t)  # "961 mod 1000": the modulus is a qualifier
    if prefer_fraction:
        t = re.sub(r"(?<![\w./])(\d+)\s+out\s+of\s+(\d+)(?![\w./])", r"\1/\2", t)   # "35 out of 41"
        t = _APPROX.sub(" ", t)
    if not t.strip():
        return None, "no value", 0
    if _NEGATED.match(t) and not _NOT_BUT.match(t):
        return None, "no value (the line opens with a negation)", 0   # "not 42", "not yet clear; maybe 42"
    t, changed = _strike_rejected(t)
    toks = _tokens(t)
    if toks is None:
        return None, "division by zero in the final line", 0
    if not toks:
        return None, ("no value (the line rejects the only value it names)" if changed else "no value"), 0
    if all(t[e:e + 1] == _MARK for _, e, _, _ in toks):
        return None, "no value (a bound, an approximation, a multiple or a value the line takes back is not a value)", 0
    return t, None, changed


_NOT_DIGITS = re.compile(r"[/%]|\\frac")


def _pure_values(t):
    """(values, loose): the values of the segments (split at relation signs) that are one bare
    value each - [(value, written as a fraction, written in plain digits)]. "or" splits too: "1/2 or
    50%" states one value twice, "41 or 42" states two.
    loose: some segment holds two numbers with no operator between them - two values, unless
    the line ends in "<relation> value"."""
    vals, loose = [], False
    for seg in _SPLIT.split(t):
        toks = _tokens(seg)
        if toks is None:
            return None, False
        if len(toks) == 1:
            s, e, v, frac = toks[0]
            lead = re.sub(r"[-+]\s*$", " ", seg[:s])         # the value's own sign
            if seg[e:e + 1] == _MARK:
                loose = True                                 # "about 35": a value, but not an answer
            elif not _OPERATOR.search(lead + " " + seg[e:]):
                vals.append((v, frac, not _NOT_DIGITS.search(seg[s:e])))   # else: an expression, not a bare value
        else:
            for a, b in zip(toks, toks[1:]):
                if not _CALC.search(seg[a[1]:b[0]]):
                    loose = True
    return vals, loose


def _one_value(t, prefer_fraction):
    """The single value t states: (Fraction, None) or (None, why)."""
    vals, loose = _pure_values(t)
    if vals is None:
        return None, "division by zero in the final line"
    if loose:
        return None, "several different values"
    if prefer_fraction and any(f for _, f, _ in vals):
        # "9/19 = 0.4737", "1/2 or 50%": a decimal or percentage next to the fraction is its gloss -
        # when it IS that fraction, rounded. "9/19 or 0.25", "9/19 = 3" and "3 or 9/19" name two
        # values. (Until 2026-12-07 every value not written as a fraction was dropped unseen, so a
        # hedge between the fraction and any decimal or whole number passed on the fraction.)
        fracs = [v for v, f, _ in vals if f]
        if any(all(abs(w - v) > Fraction(1, 200) for v in fracs) for w, f, _ in vals if not f):
            return None, "several different values"
        vals = [x for x in vals if x[1]]
    distinct = sorted(set(v for v, _, _ in vals))
    if len(distinct) == 1:
        if not prefer_fraction and not any(plain for _, _, plain in vals):
            # Integer tests ask for an integer written in digits: "192/2", "95 1/1" and "9600%" are
            # expressions, not 96 ("192/2 = 96" states 96). Until 2026-12-07 they read as 96.
            return None, "no single value (an integer is asked for in digits; a/b, a mixed number or a percentage is not)"
        return distinct[0], None
    if not distinct:
        return None, "no single value"
    return None, "several different values"


_BARE_SEG = re.compile(r"\s*[-+]?\s*\Z")
_BARE_SEG_END = re.compile(r"\u2020?\s*(?:[A-Za-z%]+\s*)?\Z")


def _end_value(t, prefer_fraction=False):
    """The value a line ENDS in after a relation sign ("... = 42", "...: 42"), or None.

    Not when a segment in front of the relation is itself a bare value of another size: "87 = 96",
    "87 -> 96", "x = 87 = 96", "87: 96" hold two values, and neither position wins (until
    2026-12-07 the last one did). "targets 2, 4 and 6: 42" and "after 16 steps we find N = 33" are
    derivations: what stands in front of the relation is a list or a phrase, not one bare value."""
    if _UNSURE.search(t):
        return None
    segs = _RELATION.split(t)
    if len(segs) < 2:
        return None
    toks = _tokens(segs[-1])
    if not toks or len(toks) != 1:
        return None
    s, e, v, _ = toks[0]
    lead = re.sub(r"[-+]\s*$", " ", segs[-1][:s])
    if _OPERATOR.search(lead + " " + segs[-1][e:]):
        return None
    if not prefer_fraction and _NOT_DIGITS.search(segs[-1][s:e]):
        return None                                  # integer tests: "... = 192/2" is not 96 in digits
    for seg in segs[:-1]:
        st = _tokens(seg)
        if st and len(st) == 1 and _BARE_SEG.match(seg[:st[0][0]]) and _BARE_SEG_END.match(seg[st[0][1]:]):
            w = st[0][2]
            if w != v and not (prefer_fraction and not st[0][3] and abs(w - v) <= Fraction(1, 200)):
                return None
    return v


def _stem(word):
    word = word.lower()
    return word[:-1] if len(word) > 3 and word.endswith("s") else word


def _tail_problem(v, head, tail, sep, prefer_fraction):
    """None if everything after the head value is its rationale, else why not.

    A number of the rationale is harmless when it is
      same  the answer again, or (fractions) its rounded decimal
      calc  an operand or the result of a calculation: "because 6 x 7 = 42"
      sub   visibly something else: inside the reason ("because there are 6 groups of 7"), a
            numbered thing ("house 2"), a total ("out of 115"), a range ("from 12 to 6 days"),
            a list of three or more ("the nodes being 3, 5, 9"), or a count of another kind of
            thing after a preposition ("16 minutes with 1 toll road")
    Anything else is a second value. So is every number that follows "the answer is"."""
    toks = _tokens(tail)
    if toks is None:
        return "division by zero"
    kinds = []
    for s, e, w, frac in toks:
        marked = tail[e:e + 1] == _MARK
        if not marked and (w == v or (prefer_fraction and not frac and abs(w - v) <= Fraction(1, 200))):
            kinds.append("same")
        else:
            kinds.append(None)
    if (None in kinds or _GIVEN in tail) and _UNSURE.search(sep + " " + tail):
        return "a hedge next to a second value"
    if None not in kinds:
        return None
    head_toks = _tokens(head) or []
    m = re.match(r"[ \t]*([A-Za-z]+)[ \t]*$", head[head_toks[-1][1]:]) if head_toks else None
    unit = _stem(m.group(1)) if m and _stem(m.group(1)) in _UNITS else None      # "16 minutes" -> minute
    # the reason given for the answer: from "because / since / as" to the end of its sentence
    reasons = []
    for r in ([0] if sep in ("because", "since", "given", "as") else []) + [r.end() for r in _REASON.finditer(tail)]:
        stop = _REASON_END.search(tail, r)
        reasons.append((r, stop.start() if stop else len(tail)))
    # lists of three or more numbers after a word or '=': "the nodes being 3, 5, 9", "g = 2, 5, 8"
    listed, i = set(), 0
    while i < len(toks):
        j = i
        while j + 1 < len(toks) and _LISTED.fullmatch(tail[toks[j][1]:toks[j + 1][0]]):
            j += 1
        if j - i >= 2 and re.search(r"[A-Za-z=][ \t]*$", tail[max(0, toks[i][0] - 8):toks[i][0]]):
            listed.update(range(i, j + 1))
        i = j + 1
    for i, (s, e, w, frac) in enumerate(toks):
        if kinds[i]:
            continue
        pre, post = tail[max(0, s - 120):s], tail[e:e + 60]
        leads = i == 0 and s <= 120 and bool(_DET_ONLY.match(tail[:s]))     # right after the separator
        marked = post[:1] == _MARK
        noun = _NOUN.match(post)
        if not marked and (_ARITH_BEFORE.search(pre) or _ARITH_AFTER.match(post)
                           or (not prefer_fraction and re.match(r"\s*%", post))):
            kinds[i] = "calc"
        elif (not marked and i and kinds[i - 1] == "calc"
              and re.fullmatch(r"[ \t)\]}]*=[ \t]*", tail[toks[i - 1][1]:s])):
            kinds[i] = "calc"                        # the result of a calculation in the rationale
        elif _CLAIM.search(pre):
            return "a second value"                  # "..., because the answer is 35"
        elif any(a <= s < b and tail[a:s].strip() for a, b in reasons):
            kinds[i] = "sub"                         # inside the reason, not right after "because"
        elif i in listed or _IDENT.search(pre):
            kinds[i] = "sub"                         # a list; "house 2", "length 10"
        elif leads and sep == "of" and not prefer_fraction and not marked:
            kinds[i] = "sub"                         # "42 out of 115", "99 of 115 sizes"
        elif ((_GOVERNED.search(pre) or (leads and sep in _GOV_SEPS))
              and noun and unit and _stem(noun.group(1)) != unit):
            kinds[i] = "sub"                         # "16 minutes with 1 toll road": another kind of thing
        elif (i + 1 < len(toks) and _RANGE_TO.fullmatch(tail[e:toks[i + 1][0]])
              and (_RANGE_FROM.search(pre) or (leads and sep == "from"))):
            kinds[i] = kinds[i + 1] = "sub"          # "from 12 to 6 days", "between 1 and 408"
        elif i and kinds[i - 1] == "sub" and _LISTED.fullmatch(tail[toks[i - 1][1]:s]):
            kinds[i] = "sub"                         # "houses 3 and 5", "jobs 3, 5"
        else:
            return "a second value"
    return None


def stated_value(ans, prefer_fraction=False):
    """(Fraction, None) the committed line states, or (None, why)."""
    t, why, _ = _prepare(ans, prefer_fraction)
    if t is None:
        return None, why
    v, why = _read_value(t, prefer_fraction)
    if v is not None:
        bad = _paren_problem(ans, v, prefer_fraction)
        if bad:
            return None, "several different values (%s)" % bad
    return v, why


def _paren_spans(t):
    """[(start, content)] of the top-level parentheticals of t (round or square brackets); an
    unclosed one runs to the end of the line."""
    out, depth, start = [], 0, -1
    for i, ch in enumerate(t):
        if ch in "([":
            if depth == 0:
                start = i
            depth += 1
        elif ch in ")]" and depth:
            depth -= 1
            if depth == 0:
                out.append((start, t[start + 1:i]))
    if depth:
        out.append((start, t[start + 1:]))
    return out


def _paren_problem(ans, v, prefer_fraction=False, digits=0):
    """None, or why a parenthetical of the line keeps it from committing to v alone.

    A parenthetical is set aside before the line is read (_prepare); this looks at what was set
    aside. Only a parenthetical that names a value OTHER than v matters - v again, a rounded
    decimal next to its fraction ("35/41 (0.854)"), a modulus, a value the parenthetical itself
    rejects ("(not 35)") and, on a digit-code line, single digits - the code listed digit by digit
    ("541 (Dan 5th, Finn 4th, Jack 1st)"; the same number of digits in another order IS another
    code) or a longer listing - are not other values. Such a parenthetical fails the line
      a. when it holds a hedge word - "(or 35)", "(35 if reflections count)", "(but 35 fits too)" -
         or words that offer the value as an alternative: "(alt. 35)", "(second option: 35)",
         "(another reading gives 35)";
      b. when the other value stands right behind a retraction, a claim or a restatement and is
         not an operand of a calculation: "(no wait, 35)", "(actually 35)", "(should be 35)",
         "(the answer is 35)", "(i.e. 35)" - unless the parenthetical is a stated reason
         ("(since ...)");
      c. when it stands right behind the answer (at most a unit word between) and OPENS with the
         other value, bare: "(35)", "(= 35)", "(35 by the other method)", "(29 hours ...)"
         behind "28 hours", and - behind an answer that names no unit - a value in a unit
         answers of this suite are counted in ("96 (87 hours)", "96 (4 moves)"). A calculation
         ("(6 x 7)") and a count of some other kind of thing ("(8 white, 2 green and 2 amber)",
         "(in 4 moves)") are not a bare value.
    Everything else is the answer's breakdown or the label of another word and is not read:
    "116 (Jack 4, Nils 16, Tara 32, Vera 64)", "Gia (2) + Mona (4) = 6", "via Brill-Arden (4)".
    Until 2026-12-06 only (a) with "or / maybe / perhaps / could / might" and a parenthetical
    that was nothing but a number were looked for."""
    t = _unwrap(_ungroup(_plain(ans)))
    for start, p in _paren_spans(t):
        if not re.search(r"\d", p):
            continue
        q = re.sub(r"\b\d+-digit\b", "digit", p)
        q = re.sub(r"\bmod(?:ulo)?\s*\d+", " modq ", q)
        if prefer_fraction:
            q = re.sub(r"(?<![\w./])(\d+)\s+out\s+of\s+(\d+)(?![\w./])", r"\1/\2", q)
            q = _APPROX.sub(" ", q)
        q = _strike_rejected(q.replace(_MARK, " ").replace(_GIVEN, " "))[0]
        toks = _tokens(q)
        if toks is None:
            return "division by zero in a parenthetical"
        if digits:
            # the digits of a code, one by one, are the code again - or contradict it
            plain = re.sub(r"(?<=\d)(?:st|nd|rd|th)\b", "", q)
            nums = re.findall(r"(?<![\w.])\d+(?![\w]|\.\d)", plain)
            single = [x for x in nums if len(x) == 1]
            if nums and len(single) == len(nums):
                # exactly as many digits as the code has: they are the code, or another code. Any
                # other number of single digits is a listing ("541 (1st Jack, 2nd Mona, ... 6th Ugo)")
                if len(single) != digits or Fraction(int("".join(single))) == v:
                    continue
                return "the digits in parentheses give another code"
        others = [k for k, (s, e, w, frac) in enumerate(toks)
                  if q[e:e + 1] == _MARK or not (w == v or (prefer_fraction and abs(w - v) <= Fraction(1, 200)))]
        if not others:
            continue
        if _UNSURE.search(p) or _PAREN_OTHER.search(q):
            return "the parenthetical offers another value"
        calc = set(k for k in others if q[toks[k][1]:toks[k][1] + 1] != _MARK and (
            _ARITH_BEFORE.search(q[:toks[k][0]]) or _ARITH_AFTER.match(q[toks[k][1]:toks[k][1] + 60])))
        if not _PAREN_REASON.match(q):
            for k in others:
                lead = q[:toks[k][0]]
                if k not in calc and (_RETRACT_BEFORE.search(lead) or _CLAIM.search(lead)):
                    return "the parenthetical takes the answer back"
        before = _tokens(t[:start])
        if not (before and before[-1][2] == v):
            continue
        m = re.fullmatch(r"[ \t]*(?:([A-Za-z%]+)[ \t]*)?", t[before[-1][1]:start])
        if m is None:
            continue
        unit = _stem(m.group(1)) if m.group(1) else None
        if others[0] == 0 and 0 not in calc and re.fullmatch(r"[\s=:\u2248\u2261~]*[-+]?", q[:toks[0][0]]):
            noun = _NOUN.match(q[toks[0][1]:toks[0][1] + 40])
            thing = _stem(noun.group(1)) if noun else None
            # "(87)", "(87 total)", "(29 hours ...)" behind "28 hours", and - when the answer names no
            # unit - "(87 hours)": a second value in a unit an answer of this suite is counted in
            if thing is None or thing in _NOT_A_THING or thing == unit or (unit is None and thing in _UNITS):
                return "a second value in parentheses"
    return None


def _read_value(t, prefer_fraction):
    toks = _tokens(t)
    first_end = toks[0][1]
    # Head form: "42, because 6 x 7 = 42" / "7/12; the other cases give 5/12". The head is the
    # answer and the rest its rationale - which must not hold a second answer.
    for m in _TAIL_SEP.finditer(t):
        if m.start() < first_end:
            continue                                 # nothing but words so far: no head yet
        head, tail = t[:m.start()], t[m.end():]
        ht = _tokens(head) or []
        if len(ht) == 1 and head[ht[0][1]:ht[0][1] + 1] == _MARK:
            # "at least 96, because 6 x 16 = 96": the head is a bound; the value its rationale ends
            # in is not the answer (until 2026-12-07 the closing "= 96" was read as the answer)
            return None, "no value (a bound, an approximation, a multiple or a value the line takes back is not a value)"
        v, why = _one_value(head, prefer_fraction)
        if v is None:
            break
        sep = m.group(0).strip().lower()
        if _tail_problem(v, head, tail, sep, prefer_fraction) is None:
            return v, None
        if sep in (",", ";") and _STARTS_NUM.match(tail):
            e = _end_value(t, prefer_fraction)                        # a list, then its result: "2, 4 and 6: 42"
            if e is not None:
                return e, None
        return None, "several different values"
    v, why = _one_value(t, prefer_fraction)
    if v is None and why == "several different values":
        e = _end_value(t, prefer_fraction)                            # "after 16 steps we find N = 33"
        if e is not None:
            return e, None
    return v, why


_CONFLICT = object()


def _digit_code(ans, n):
    """The n-digit code a line gives digit by digit or whole: '2, 5, 1' / '2-5-1' / '2nd, 5th and
    1st' / 'Dan 2, Finn 5, Jack 1' / 'houses 2, 5 and 1' / '2, 5, 1 -> 251' -> 251. The digits in
    their order are the content; how they are separated or labelled is presentation.
    None: the line is not of that shape - in particular every line with a hedge word, and every
    line that rejects one of its numbers ("not 541", "541 is wrong", "3 or 5"); those are left
    to stated_value. _CONFLICT: digits and whole number disagree."""
    t, why, changed = _prepare(ans)
    if (t is None or changed or _UNSURE.search(t)
            or re.search(r"[\^*/\u00d7\u00b7%+!<>\u2264\u2265\u00b1\\]", re.sub(r"[-=]>|<[-=]", " ", t))):
        return None                                  # hedged, rejecting, or arithmetic: not a code line
    t = re.sub(r"(?<=\d)(?:st|nd|rd|th)\b", "", t)
    nums = re.findall(r"(?<![\w.])\d+(?![\w]|\.\d)", t)
    whole = [x for x in nums if len(x) == n]
    single = [x for x in nums if len(x) == 1]
    if not nums or len(whole) + len(single) != len(nums):
        return None                                  # a number of another length: not a code line
    code = None
    if whole:
        if len(whole) != 1 or 0 < len(single) < n:
            return None                              # "541 541", "541, 5": stated_value decides
        if len(single) == n and "".join(single) != whole[0]:
            return _CONFLICT
        code = int(whole[0])                         # more single digits than n: a full listing next to the code
    elif len(single) == n:
        code = int("".join(single))
    if code is not None and _paren_problem(ans, Fraction(code), False, int(n)):
        return _CONFLICT                             # "541 (514)", "541 (no wait, 514)", "541 (5, 1, 4)"
    return code


# ----------------------------------------------------------------------------------------------
# 5. Labels
# ----------------------------------------------------------------------------------------------

_NEGATION = _NEG_WORDS | {"no"}
# doubt, exclusion and position in the three words in front of a LABEL: "I doubt it is S9", "the one
# ruled out is Cora", "the step before S9" do not name it (2026-12-07, second repair; these read as
# the label). Not used for numbers: "after 16 steps we find N = 33" is a derivation.
_LABEL_DOUBT = {"doubt", "doubtful", "unlikely", "hardly", "before", "after", "ruled", "excluded", "eliminated",
                "rejected", "besides", "without"}
# ... but these affirm: "No doubt S9", "Without a doubt, Cora", "S9 without doubt"
_NO_DOUBT = re.compile(r"\b(?:without|no|beyond|little)[ \t]+(?:(?:a|any|all)[ \t]+)?doubt\b|\bundoubtedly\b", re.I)
_EXCEPT = {"except", "excluding"}
_NUMBERED = re.compile(r"^([A-Za-z]+)(\d+)$")
# labels joined by nothing but a conjunction or a range sign are one group: "S3 and S4", "S1-S8"
_GROUP = re.compile(
    r"(?:-+|[ \t]*(?:(?:,|/|&|\+|\band\b|\bor\b|\bnor\b|\bto\b|\bthrough\b|\bthru\b|\buntil\b|\btill\b)[ \t]*)+)"
    r"(?:(?:steps?|statements?|claims?)[ \t]+)?", re.I)
_ADV = (r"(?:(?:still|also|indeed|actually|all|both|each|then|now|just|only|merely|simply|therefore|thus)[ \t]+)*")
# The numbered labels of this suite name steps / statements, and the question is always which one
# is WRONG. A label the line itself clears ("S3 is correct", "S10 only inherits the error") is
# therefore not the one it names.
_CLEARED = re.compile(
    r"[ \t,]*(?:(?:which|that)[ \t]+)?" + _ADV +
    r"(?:(?:is|are|was|were|looks?|seems?|appears?|remains?|stays?)[ \t]+" + _ADV +
    r"(?:correct|fine|right|valid|true|ok|okay|sound|consistent|good|accurate|unaffected|justified|legitimate"
    r"|verified|(?:computed|derived|calculated|obtained|applied|done)[ \t]+correctly"
    r"|correctly[ \t]+(?:computed|derived|calculated|obtained|applied))\b"
    r"|(?:holds?|stands?)(?:[ \t]+up)?\b|checks?[ \t]+out\b"
    r"|(?:correctly[ \t]+)?(?:inherits?|propagates?)\b"
    r"|follows?[ \t]+(?:correctly[ \t]+)?(?:from|on)\b"
    r"|carr(?:y|ies)[ \t]+(?:\w+[ \t]+){0,3}(?:forward|over|on|along|through)\b)", re.I)
_SINGULAR = re.compile(
    r"[ \t,]*(?:(?:which|that)[ \t]+)?" + _ADV +
    r"(?:is|was|looks|seems|appears|remains|stays|holds|stands|checks|inherits|propagates|follows|carries)\b", re.I)
# A named label the line rejects: "Cora is ruled out", "Cora is not right", "Cora? No".
_NAME_REJECTED = re.compile(
    r"[ \t]*\?+[\s,;:.\-]*(?:no|nope|nah|wrong|incorrect)\b"
    r"|" + _LINK + _COPULA + r"[ \t]+" + _ADVERB +
    r"(?:wrong|incorrect|impossible|ruled[ \t]+out|excluded|rejected|eliminated|not|never)\b"
    r"|" + _LINK + r"(?:isn't|cannot|can't|(?:does|did|can|could|will|would)[ \t]*(?:not|n't))\b", re.I)
# Any label the line takes back: "Cora? No: Eve", "S9, but that is wrong".
_QUESTION_NO = re.compile(
    r"[ \t]*\?+[\s,;:.\-]*(?:no|nope|nah|wrong|incorrect)\b"
    r"|[ \t,;]*(?:but|though|although|however)[ \t,]+(?:that|this|it)[ \t]+(?:is|was|seems|looks)[ \t]+"
    r"(?:\w+ly[ \t]+)?(?:wrong|incorrect|false|a[ \t]+mistake|not[ \t]+(?:right|correct|it|true))\b", re.I)
_BECAUSE = re.compile(r"\b(?:since|because|given|as(?![ \t]+(?:well|is|are|was)\b))\b", re.I)
_LABEL_CLAIM = re.compile(
    r"\b(?:answer|result|solution|value|one|step|statement|label|choice|option|person|owner|culprit|error|mistake)"
    r"[ \t]+(?:(?:really|actually|truly|then|thus|therefore)[ \t]+)?"
    r"(?:is|was|=|:|being|(?:must|should|would|will|may|might|could)[ \t]+be)[ \t]*$", re.I)


def _label_hits(low, labels):
    """Sorted [(start, end, label)] of every place the line names a label."""
    hits = []
    for lab in labels:
        for m in re.finditer(r"(?<![a-z0-9])" + re.escape(lab.lower()) + r"(?![a-z0-9])", low):
            hits.append((m.start(), m.end(), lab))
    numbered, prefixes = {}, set()
    for lab in labels:
        m = _NUMBERED.match(lab)
        if m:
            numbered[int(m.group(2))] = lab
            prefixes.add(re.escape(m.group(1).lower()))
    all_numbered = bool(numbered) and len(numbered) == len(labels)
    if all_numbered:
        # "Step 3", "statement 3", "#3", "S 3", "S_3", "S_{3}" and a bare "3" name the label S3;
        # numbers that continue the list ("step 3 or 4", "steps 3 and 4", "S3-5") name labels too
        word = (r"(?:steps?|statements?|claims?|lines?|options?|no\.?|numbers?|nr\.?|"
                + "|".join(sorted(prefixes)) + r")")
        for m in re.finditer(r"(?:(?<![a-z0-9])" + word + r"|#)[\s\-#._{]*\d+\}?(?![a-z0-9])"
                             r"(?:(?:\s*(?:,|;|/|&|\+|-+|and|or|to|through|thru)\s*)+#?\d+(?![a-z0-9]))*", low):
            first = True
            for d in re.finditer(r"\d+", m.group(0)):
                if not first and re.match(r"[ \t]*[*/\u00d7\u00b7^=+<>(]", low[m.start() + d.end():]):
                    break                            # "S3 - 5 * 17 = 85": arithmetic, not a second label
                if int(d.group(0)) in numbered:
                    hits.append((m.start() if first else m.start() + d.start(), m.start() + d.end(),
                                 numbered[int(d.group(0))]))
                first = False
        m = re.fullmatch(r"\W*(\d+)\W*", low)
        if m and int(m.group(1)) in numbered:
            hits.append((0, len(low), numbered[int(m.group(1))]))
        for m in re.finditer(r"(?<![a-z0-9])(\d+)(?:st|nd|rd|th)[ \t]+(?:step|statement|claim|line)\b", low):
            if int(m.group(1)) in numbered:
                hits.append((m.start(), m.end(), numbered[int(m.group(1))]))      # "the 9th step"
    hits = sorted(set(hits))
    # one place, one label: "S3" and "step S3" overlap and name the same thing
    out = []
    for h in hits:
        if out and h[0] < out[-1][1] and h[2] == out[-1][2]:
            out[-1] = (out[-1][0], max(out[-1][1], h[1]), h[2])
        else:
            out.append(h)
    return out, all_numbered


# WHAT MAY FOLLOW A LABEL THE LINE OFFERS AS ITS ANSWER (fail closed, 2026-12-07).
# Until 2026-12-06 a label counted as the answer unless the line negated, cleared or rejected it IN ONE
# OF THE LISTED WORDINGS, so "S9 is not wrong", "S9 has no error", "S9 is flawless", "Cora fails clue 3"
# and "Cora is out" were read as the answers S9 and Cora. The first repair read the predicate right
# behind the label fail-closed but took any punctuation as the end of what is said about it, so "S9:
# correct", "S9 - no error", "S9 (not wrong)", "Cora: ruled out" and "Cora (no)" still named S9 and
# Cora. Now EVERYTHING between the label and the end of the line (or the next label) must be one of
# the following, in any number, separated by punctuation:
#   - a reason: "since ...", "because ...", "as ...", "given ...", "due to ...", "by ..." - it runs to the
#     end of the line and is not read;
#   - an alternative the line rejects, when it is another label: "not Ben", "rather than Eve";
#   - a short adverb: "only", "I think", "for sure", "probably";
#   - for the numbered labels a statement that this IS the wrong one: "is wrong", "is the incorrect
#     step", "contains the error", "does not follow", and behind punctuation "wrong", "the error", "it
#     is wrong", "this is the wrong step";
#   - for names "is the answer", "is the one", and the predicates the test lists in "restates";
#   - a comment made of figures: numbers, operators and the few words of _ARITH_WORDS, to the end of
#     the line - "S9: 85 * 177 = 183", "S9 - 85 * 177 is 183, not 174", "Cora (house 3)". Such a comment
#     cannot clear a label. On the numbered labels it may not hold a bare number that is itself a
#     label number ("S9 (should be 8)" may mean step 8) unless that number is part of a calculation.
# Anything else - "owns the parrot", "passes", "is not wrong", ": correct", "- the product is off",
# "- the tailor", a question mark, a tick - is not read: the label is then neither the answer nor
# cleared, and the line states no label (stated_label). A remark in brackets is read by the same rule
# ("S9 (wrong)" names S9; "S9 (correct)", "Cora (ruled out)", "Cora (the tailor)" name nothing). The
# prompt asks for the label and nothing else. Of the 642 committed lines of the v1 corpus that name a
# label, 635 have nothing or a closing quote behind it, 6 the sentence "... keeps the dog" (which
# "restates" covers) and one a fragment of a loop.
# A label inside the reason of another one ("S9, because S8 gives 85") may be followed by anything.
_TAIL_SKIP = re.compile(r"(?:[ \t]+|[.,;:!?|/*_`\"\u201c\u201d)\]}=]|-{1,2}>?|[\u2192\u21d2]|['](?!s\b))+")
_TAIL_LEAD = re.compile(r"(?:(?:the|a|an|then|also|only|just|in|at)[ \t]+)*(?:(?:steps?|statements?|claims?|lines?)[ \t]+)?")
_T_REASON = re.compile(
    r"(?:since|because|given|due[ \t]+to"
    r"|as(?![ \t]+(?:well|is|are|was|i|we|you|said|noted|stated|mentioned|shown|above|before|usual|expected|always)\b)"
    r"|by(?![ \t]+(?:no|far)\b))\b", re.I)
_T_NOT = re.compile(r"(?:(?:and|but)[ \t]+)?(?:not|rather[ \t]+than|instead[ \t]+of|as[ \t]+opposed[ \t]+to)[ \t]+", re.I)
_T_ADVERB = re.compile(
    r"(?:only|alone|itself|definitely|certainly|clearly|surely|indeed|probably|presumably|again"
    r"|i[ \t]+(?:think|believe|guess|suppose)|for[ \t]+sure|most[ \t]+likely|undoubtedly"
    r"|(?:without|no|beyond)[ \t]+(?:(?:a|any|all)[ \t]+)?doubt)\b(?![ \t]*\?)", re.I)
_T_JOIN = re.compile(r"(?:and|but|while|whereas|so|then)\b", re.I)
# "not 4", "not step 4" behind a numbered label: the alternative it rejects, given as a number
_T_NOT_NUMBER = re.compile(r"(?:(?:the[ \t]+)?(?:step|statement|claim|line|number|no\.?|#)[ \t]*)?\d+(?![\w.])", re.I)
# A comment made of figures. The words are the ones a calculation is read out with; none of them can
# say that the label is right or wrong, or offer another one.
_ARITH_WORDS = {"mod", "modulo", "is", "are", "was", "not", "equals", "gives", "makes", "should", "be", "the", "of", "by", "product",
                "sum", "difference", "quotient", "result", "value", "remainder", "total", "count", "number", "lcm", "gcd",
                "times", "plus", "minus", "divided", "and", "so", "house", "houses"}
_ARITH_SIGNS = re.compile(r"[^\w\s.,;:!+\-*/^=()\[\]{}<>'\"\u00d7\u00b7\u2261\u2248\u2260\u2264\u2265\u2192]")


def _arith_comment(s, top=0):
    """`s` (lower-case, to the end of the line) is a comment made of figures - see _ARITH_WORDS.
    top: the highest label number of a numbered test; a bare number from 1 to top could be a label."""
    if not re.search(r"\d", s) or _ARITH_SIGNS.search(s):
        return False
    if any(w not in _ARITH_WORDS for w in re.findall(r"[a-z]+", s)):
        return False
    # "the lcm of 6, 18 and 21": a list of three or more numbers, one of them beyond the label numbers,
    # is data ("1, 2, 3" behind S9 could be three steps)
    def _as_data(m):
        nums = [int(x) for x in re.findall(r"\d+", m.group())]
        return " 0 " if len(nums) >= 3 and max(nums) > top else m.group()
    s = re.sub(r"(?<![\w.])\d+(?:[ \t]*,[ \t]*\d+)+(?:[ \t]*,?[ \t]*and[ \t]+\d+)?(?![\w.])", _as_data, s)
    for m in re.finditer(r"(?<![\w.])\d+(?![\w.])", s):
        if 1 <= int(m.group()) <= top and not (
                _ARITH_BEFORE.search(s[:m.start()]) or _ARITH_AFTER.match(s[m.end():])
                or re.search(r"[\d)\]}][ \t]*=[ \t]*$", s[:m.start()])):
            return False
    return True
_SURE = r"(?:(?:clearly|definitely|certainly|obviously|evidently|plainly|indeed|actually|really|simply|therefore|thus|also|still|just)[ \t]+)*"
_WRONG = r"(?:wrong|incorrect|false|invalid|erroneous|faulty|flawed|mistaken|untrue|unjustified|unsound)"
_FLAW = r"(?:error|mistake|slip|flaw)"
_T_SUBJ = r"(?:(?:it|this|that|which|here|(?:this|that|the)[ \t]+(?:step|statement|claim|line|one))[ \t]+)?"
_SAID_WRONG = re.compile(
    r"[ \t,]*" + _T_SUBJ + _SURE +
    r"(?:(?:is|are|was|were|looks?|seems?|appears?|(?:must|should|would)[ \t]+be|has[ \t]+to[ \t]+be)[ \t]+" + _SURE +
    r"(?:" + _WRONG + r"(?:[ \t]+(?:step|statement|claim|line|one))?\b|in[ \t]+error\b|an?[ \t]+" + _FLAW + r"\b"
    r"|the[ \t]+(?:(?:first|only|single|one)[ \t]+)?(?:" + _WRONG + r"[ \t]+)?"
    r"(?:" + _FLAW + r"|culprit|answer|one|step|statement|claim|line)\b"
    r"|where[ \t]+the[ \t]+" + _FLAW + r"(?:[ \t]+(?:is|lies|occurs|sits|happens))?\b"
    r"|not[ \t]+(?:correct|right|valid|true|justified|sound|ok|okay|accurate)\b)"
    r"|(?:contains?|has|have|holds?|makes?|introduces?|commits?|includes?)[ \t]+(?:an?|the)[ \t]+"
    r"(?:(?:first|only|single)[ \t]+)?" + _FLAW + r"\b"
    r"|(?:isn't|aren't)[ \t]+(?:correct|right|valid|true)\b"
    r"|fails?\b|breaks?\b"
    r"|(?:does|do)(?:[ \t]+not|n't)[ \t]+(?:hold|follow|work|check[ \t]+out)\b)(?![ \t]*\?)", re.I)
# the same said without a verb, behind punctuation or in brackets: "S9: wrong", "S9 - the error", "S9 (the first wrong step)"
_BARE_WRONG = re.compile(
    r"(?:(?:the|an?)[ \t]+)?(?:(?:first|only|single)[ \t]+)?"
    r"(?:" + _WRONG + r"(?:[ \t]+(?:step|statement|claim|line|one))?|" + _FLAW + r"(?:[ \t]+(?:is[ \t]+)?here)?|culprit)\b"
    r"(?![ \t]*\?)", re.I)
_NAME_AFFIRMED = re.compile(
    r"[ \t,]*(?:(?:who|which|that|it|this|he|she)[ \t]+)?(?:is|was)[ \t]+" + _SURE +
    r"(?:the|my)[ \t]+(?:(?:final|correct|right|only)[ \t]+)?(?:answer|one|solution|choice|person|owner)\b(?![ \t]*\?)", re.I)
# "nothing is wrong in S9", "no error in S9": said in front of the label, further off than the
# three words _window looks at
_NOTHING_WRONG = re.compile(
    r"\b(?:nothing|no[ \t]+(?:error|mistake|flaw|problem|issue|slip|fault)s?"
    r"|not[ \t]+(?:an?[ \t]+|any[ \t]+)?(?:wrong|incorrect|error|mistake)|n['\u2019]t[ \t]+(?:wrong|incorrect))\b[^.;:!?]*$", re.I)


def _reads_as_answer(after, numbered, restates=None, nxt=None, top=0):
    """What follows the label - all of it, up to the end of the line or to the next label - lets the
    label stand as the line's answer (see the comment above).
    after:    the (lower-case) text behind the label.
    restates: the predicates with which the task's own question is answered as a sentence, when the
              test carries them - for "which owner lives in the tailor's house?": "lives in the
              tailor's house", "'s house", "'s house is the tailor's house".
    nxt:      where in `after` the next label of the line begins (None: there is none). What that
              label says is read when its own turn comes.
    top:      the highest label number of a numbered test (0 for names)."""
    after = after.replace("\u2019", "'")
    n = len(after)
    said = [r"[ \t]+".join(re.escape(w) for w in str(r).lower().replace("\u2019", "'").split())
            for r in sorted([restates] if isinstance(restates, str) else (restates or ()), key=len, reverse=True)]
    pos = 0
    for _ in range(8):
        m = None
        for r in said:                              # "Cora lives in the tailor's house", "Cora's house"
            m = re.match(r"[ \t,]*(?:(?:who|that|which)[ \t]+)?" + r + r"(?![a-z0-9])", after[pos:])
            if m:
                break
        if m:
            pos += m.end()
            continue
        m = _TAIL_SKIP.match(after, pos)
        q = m.end() if m else pos
        if q >= n:
            return True                             # nothing more, or closing punctuation
        if nxt is not None and q <= nxt and _TAIL_LEAD.fullmatch(after[q:nxt]):
            return True                             # the next label begins here
        rest = after[q:]
        m = None
        for r in said:                              # ... and behind punctuation: "Cora: she lives in the tailor's house"
            m = re.match(r"(?:(?:who|that|which|she|he|it)[ \t]+)?" + r + r"(?![a-z0-9])", rest)
            if m:
                break
        if m:
            pos = q + m.end()
            continue
        if _T_REASON.match(rest):
            return True                             # the reason runs to the end of the line
        if nxt is None and _arith_comment(rest, top):
            return True                             # "S9: 85 * 177 = 183", "Cora (house 3)"
        m = _T_NOT.match(rest)
        if m:                                       # "not Ben", "rather than Eve": only in front of another label
            if nxt is not None and q + m.end() <= nxt and _TAIL_LEAD.fullmatch(after[q + m.end():nxt]):
                return True
            m2 = _T_NOT_NUMBER.match(after, q + m.end()) if numbered else None
            if not m2:
                return False
            pos = m2.end()                          # "Step 3, not 4"
            continue
        m = _T_ADVERB.match(rest) or (_SAID_WRONG.match(rest) or _BARE_WRONG.match(rest) if numbered
                                      else _NAME_AFFIRMED.match(rest)) or _T_JOIN.match(rest)
        if not m or m.end() == 0:
            return False                            # anything else is not read
        pos = q + m.end()
    return False


def _remark_reads(p, numbered, restates=None, top=0):
    """A remark in brackets that names no label: nothing but punctuation, or what may follow a label."""
    p = p.strip().lower()
    if not re.search(r"[^\s.,;:!'\"*_`\-]", p):
        return True
    return _reads_as_answer(" " + p, numbered, restates, None, top)


def _top_number(labels):
    """The highest number of a set of numbered labels (S1 .. S10 -> 10); 0 when they are not all numbered."""
    ms = [_NUMBERED.match(str(lab)) for lab in labels]
    return max(int(m.group(2)) for m in ms) if ms and all(ms) else 0


def _in_reason(low, pos):
    """The label at `pos` stands inside a stated reason: behind a since / because / as, with no
    end of sentence between."""
    m = None
    for m in _BECAUSE.finditer(low[:pos]):
        pass
    return m is not None and not _REASON_END.search(low[m.end():pos])


def _asserted(low, labels, restates=None):
    """(asserted, hits, numbered, unread, taken): the places where the (lower-case) text names a label
    and does not negate, clear or reject it - [(start, end, label)] -, every place it names one,
    the places where it says something about a label that is not read (neither the answer nor
    cleared: "Cora owns the parrot", "S9 is not wrong"), and the places where it negates, clears or
    rejects one."""
    hits, numbered = _label_hits(low, labels)
    top = _top_number(labels) if numbered else 0
    plain = _NO_DOUBT.sub(lambda m: " " * len(m.group()), low)      # for the words in front of a label only
    # groups of labels joined by a conjunction or a range sign share what is said about them
    groups = []
    for h in hits:
        if groups and _GROUP.fullmatch(low[groups[-1][-1][1]:h[0]]):
            groups[-1].append(h)
        else:
            groups.append([h])
    asserted, unread, taken, zone_end = [], [], [], -1
    for gi, g in enumerate(groups):
        if g[0][0] < zone_end:
            # "S10 is consistent with S9's wrong value", "S10 only carries the error of S9 forward": a label
            # inside what the line says about a label it clears belongs to that statement and is not read
            # on its own (2026-12-07, second repair)
            continue
        after = low[g[-1][1]:]                       # all of it: the committed line is at most MAX_LINE long
        nxt = groups[gi + 1][0][0] - g[-1][1] if gi + 1 < len(groups) else None
        dropped = set()
        if _QUESTION_NO.match(after):
            dropped.update(range(len(g)))            # "Cora? No: Eve"
        elif numbered and _CLEARED.match(after) or not numbered and _NAME_REJECTED.match(after):
            # "S1, S2 and S3 are fine" clears all three; "S9, S10 just carries it forward" (bare
            # commas, singular verb) says something about S10 only
            commas_only = all(re.fullmatch(r"[ \t]*,[ \t]*", low[a[1]:b[0]]) for a, b in zip(g, g[1:]))
            if len(g) > 1 and commas_only and (not numbered or _SINGULAR.match(after)):
                dropped.add(len(g) - 1)
            else:
                dropped.update(range(len(g)))
            # the statement about the cleared label ends with its clause ("Eve is ruled out so Cora" names Cora)
            stop = re.search(r"[.,;]|\b(?:so|thus|hence|therefore|but|while|whereas)\b", low[g[-1][1]:])
            zone_end = g[-1][1] + stop.start() if stop else len(low)
        elif not _reads_as_answer(after, numbered, restates, nxt, top) and not _in_reason(low, g[0][0]):
            unread.extend(g)                         # "Cora owns the parrot", "S9 is not wrong"
            continue
        for k, (s, e, lab) in enumerate(g):
            neg = (_NEGATION.intersection(_window(plain[:s])) or _LABEL_DOUBT.intersection(_window(plain[:s]))
                   or (_NOTHING_WRONG.search(low[max(0, s - 80):s]) and {"no"}))
            excepted = bool(_REJ_BEFORE.search(low[:s])) or bool(neg and neg <= _EXCEPT)   # "anyone but Cora"
            if excepted and numbered and k in dropped:
                asserted.append((s, e, lab))         # "all steps except S9 are correct" names S9
            elif not neg and not excepted and k not in dropped:
                asserted.append((s, e, lab))
            else:
                taken.append((s, e, lab))            # negated, cleared or rejected
    return asserted, hits, numbered, unread, taken


def stated_label(ans, labels, restates=None):
    """(label, None) the committed line asserts, or (None, why). restates: see _reads_as_answer."""
    t, inner = _split_parens(_plain(ans))
    for p in inner:
        pl = p.lower()
        if not _label_hits(pl, labels)[0]:
            if _PAREN_ALT.match(p):
                return None, "several labels (the parenthetical offers an alternative)"
            continue
        if _PAREN_OPENS_HEDGE.match(p) or _PAREN_HEDGE_WORD.search(p):
            return None, "several labels (the parenthetical offers an alternative)"
    low = t.lower()
    asserted, hits, numbered, unread, _ = _asserted(low, labels, restates)
    if unread:
        # "Cora owns the parrot", "S9 is not wrong", "S9 passes": the line says something about the
        # label that is neither "this is the answer" nor a listed way of clearing it. Fail closed.
        return None, "no label (what the line says about %s is not read as naming it)" % unread[0][2]
    distinct = []
    for _, _, lab in asserted:
        if lab not in distinct:
            distinct.append(lab)
    if not distinct:
        return None, ("no label (the line rejects every label it names)" if hits else "no label")
    # A parenthetical that asserts ANOTHER label. It is harmless only as a stated reason - "(since
    # Eve is the pilot)" - by the rule for two labels on one line below. Everything else names a
    # second label: "(Eve)", "(no wait, Eve)", "(actually Eve)", "(Eve is the pilot)". Until
    # 2026-12-06 only a parenthetical that was nothing but a label, or held "or / maybe", failed.
    # ... and a parenthetical says nothing the rest of the line could not say (2026-12-07). Until then
    # one that named no other label was not read at all: "S9 (correct)", "S9 (not wrong)", "Cora (ruled
    # out)", "Cora (no)" named S9 and Cora. Now a remark outside a stated reason must read like what
    # may follow a label (_reads_as_answer); where it names the committed label again it must assert
    # it again ("S9 (step 9)", "S9 (S9 is wrong)" - not "S9 (S9 is fine)", "Cora (not Cora)").
    un = _unwrap(_plain(ans))
    spans = _paren_spans(un)
    for k, p in enumerate(inner):
        pl = p.strip().lower()
        if len(spans) == len(inner):
            lead = _no_parens(un[:spans[k][0]]).lower()
            if _in_reason(lead, len(lead)):
                continue                             # "S9, because 85 * 177 = 183 (mod 193)": part of the reason
            glued = re.search(r"([a-z0-9_]+)$", un[:spans[k][0]].lower())
            if (glued and not re.search(r"[a-z?]", pl) and len(re.findall(r"\d+", pl)) >= 2
                    and not _label_hits(glued.group(1), labels)[0]):
                continue                             # "lcm(6,18,21)", "gcd(6, 18)": the arguments of a function
        named = _asserted(pl, labels, restates)
        if not named[1]:
            if not _remark_reads(pl, numbered, restates, _top_number(labels) if numbered else 0):
                return None, "no label (the remark in brackets is not read as naming %s: '%s')" % (distinct[0], _show(p.strip()))
            continue
        again = [h for h in named[3] + named[4] if h[2] in distinct]
        if again:                                    # cleared, negated, or said something unread about
            return None, "no label (the remark in brackets takes %s back)" % again[0][2]
        other = sorted((s, e) for s, e, lab in named[0] + named[3] if lab not in distinct)
        if not other:
            continue
        s, e = other[0]
        m = _PAREN_REASON.match(pl)
        if (m is None or m.end() > s or _UNSURE.search(pl) or _REASON_END.search(pl[m.end():s])
                or _LABEL_CLAIM.search(pl[m.end():s])
                or (not pl[m.end():s].strip() and not re.search(r"[a-z0-9]", pl[e:]))):
            return None, "several labels (a second label in parentheses)"
    if len(distinct) == 1:
        return distinct[0], None
    # Two labels are left. "Ada, since Ben keeps the cat" / "S9, because S8 gives 85": the first
    # is the answer and the other belongs to its reason. Anything else names two answers.
    if _UNSURE.search(low):
        return None, "several labels"
    s0, e0, lab0 = asserted[0]
    for s, e, lab in asserted[1:]:
        if lab == lab0:
            continue
        m = None
        for m in _BECAUSE.finditer(low[e0:s]):
            pass
        if m is None or _REASON_END.search(low[e0 + m.end():s]):
            return None, "several labels"
        between = low[e0 + m.end():s]
        if _LABEL_CLAIM.search(between) or (not between.strip() and not re.search(r"[a-z0-9]", low[e:])):
            return None, "several labels"            # "..., because the answer is Eve"; a bare "as Eve"
    return lab0, None


# ----------------------------------------------------------------------------------------------
# 6. Graders
# ----------------------------------------------------------------------------------------------

def _show(s):
    s = str(s)
    return s if len(s) <= 60 else s[:57] + "..."


def read_integer(test, ans):
    """(Fraction, None) the line states for an integer test, or (None, why)."""
    n = test.get("code_digits")
    if n:
        code = _digit_code(ans, int(n))
        if code is _CONFLICT:
            return None, "several different values"
        if code is not None:
            return Fraction(code), None
    return stated_value(ans)


def _paren_fraction(ans):
    """'0.854 (35/41)' / '85.4% (= 35/41)': the exact fraction given in a parenthetical next to
    its rounded decimal. None unless the line outside the brackets holds no fraction and the
    brackets hold exactly one."""
    t = _unwrap(_plain(ans))
    inner = " ; ".join(re.findall(r"[(\[]([^()\[\]]*)[)\]]", t))
    outside = _tokens(_no_parens(t)) or []
    if not inner or len(outside) != 1 or outside[0][3]:
        return None
    if _UNSURE.search(inner) or _NEG_WORDS.intersection(re.findall(r"[a-z]+", inner.lower())):
        return None                                  # "(not 35/41)", "(or 6/41)"
    vals = set(v for _, _, v, f in (_tokens(inner) or []) if f)
    if len(vals) != 1:
        return None
    v = vals.pop()
    return v if abs(outside[0][2] - v) <= Fraction(1, 200) else None    # the decimal is a rounding of it


def read_fraction(test, ans):
    v, why = stated_value(ans, prefer_fraction=True)
    if why is None or not why.startswith("several"):
        alt = _paren_fraction(ans)
        if alt is not None:
            return alt, None
    return v, why


def read_label(test, ans):
    return stated_label(ans, test["labels"], test.get("restates"))


READERS = {"integer": read_integer, "fraction": read_fraction, "label": read_label}


def g_integer(test, ans):
    exp = int(test["expected"])
    v, why = read_integer(test, ans)
    if v is None:
        return False, "%s in the final line '%s'" % (why, _show(ans))
    if v.denominator != 1:
        return False, "got %s, not an integer; expected %d" % (v, exp)
    return int(v) == exp, "got %d expected %d" % (int(v), exp)


def g_fraction(test, ans):
    exp = Fraction(int(test["expected"][0]), int(test["expected"][1]))
    v, why = read_fraction(test, ans)
    if v is None:
        return False, "%s in the final line '%s'" % (why, _show(ans))
    return v == exp, "got %s expected %s" % (v, exp)


def g_label(test, ans):
    exp = test["expected"]
    lab, why = read_label(test, ans)
    if lab is None:
        return False, "%s in the final line '%s'" % (why, _show(ans))
    return lab == exp, "got %s expected %s" % (lab, exp)


GRADERS = {"integer": g_integer, "fraction": g_fraction, "label": g_label}

# ----------------------------------------------------------------------------------------------
# 6a. Did the generation finish?  (rule 0)
# ----------------------------------------------------------------------------------------------
# Everything here reads the row and the test only. bench/scoring.py is not consulted: its
# stop_kind() gives the same answer for a row that records its budget (meta.num_predict) - the
# selftest compares the two - but a checker that asked it would grade differently on its own.

_REASON_KEYS = ("done_reason", "finish_reason", "stop_type", "stop_reason")
_LENGTH_REASONS = ("length", "max_tokens", "limit")
STOP_KINDS = ("cap", "length", "aborted")


def _meta(row):
    m = row.get("meta") if isinstance(row, dict) else None
    return m if isinstance(m, dict) else {}


def stop_reason(row):
    """The stop reason the engine reported, lower-case, or "" when the row records none."""
    if not isinstance(row, dict):
        return ""
    meta = _meta(row)
    for key in _REASON_KEYS:
        for src in (row, meta):
            v = src.get(key)
            if v is not None and str(v).strip():
                return str(v).strip().lower()
    return ""


def budget(test, row):
    """The token budget the row was generated under, a positive whole number: what the row records
    (meta.num_predict, else n_predict, else max_tokens), and the budget of the test when the row
    records none. None when the row records a budget that is not a positive whole number ("48,000",
    48000.5, 0, -1): that row is damaged (damaged()) and nothing falls back to the budget of the
    test. None also when neither the row nor the test names a budget."""
    meta = _meta(row)
    if damaged({"meta": meta}):
        return None
    for key in ("num_predict", "n_predict", "max_tokens"):
        if meta.get(key) is not None:
            return int(meta.get(key))
    v = (test or {}).get("budget_tokens")
    if v is None or isinstance(v, bool):
        return None
    try:
        return int(v) if int(v) > 0 else None
    except (TypeError, ValueError, OverflowError):
        return None


# No count of tokens and no token budget is this large. A number of 10**12 or more, in either
# direction, is not read as one: damaged() names it "not a whole number", like every other value
# it cannot read as a count, and text is held to 12 digits for the same reason. Without the bound
# an integer of 400 digits - JSON can carry one - ended damaged() with an OverflowError at
# "float(...) <= 0". The bound, the reading of text (the digits 0-9 with an optional sign, blanks
# around them) and the wording are the same in the five checkers of bench/v2;
# bench/v2/selftest_aggregate_v2.py puts one battery of rows to all five.
COUNT_LIMIT = 10 ** 12


def damaged(row):
    """None, or what is wrong with the row's token count or recorded budget: a value that is there and
    that is not a whole number ("48,000", "48000.0" as a string, 48000.5, "abc", a list, true), or
    a recorded budget (meta.num_predict, n_predict, max_tokens) that is a whole number and not
    positive (-1 for "no limit", 0, "-1", -1.0): such a row was not generated under the suite's
    budget. Whether such a generation ran into its budget cannot be told, so the row is not graded
    as a finished generation: grade_one fails it by name and score() lists its cell as an error. A
    recorded budget that is not positive is never compared with the token count, and nothing falls
    back to the budget of the test (budget()). A whole number is an integer, a float without a
    fraction, or text that holds the digits 0-9 with an optional sign and blanks around them
    ("48000" as a string and 48000.0 are whole numbers) - and it is below COUNT_LIMIT (10**12) in
    magnitude: a larger number, or text of more than 12 digits, is no count of tokens and is named
    "not a whole number" as well. A token count that is a whole number below 0 (-1, -5, "-5",
    -1.0) is damaged as well and named "eval_count ... is negative": no generation produces
    fewer than no tokens, so the number is not what the engine counted (0 stays a count: an empty
    reply, or one the engine aborted). The function answers for every value a JSON document can hold
    and raises on none; it is the same statements in the five checkers of bench/v2.
    (bench/scoring.py skips a count it cannot read and reads the row as finished.)"""
    if not isinstance(row, dict):
        return None

    def whole(v):
        if v is None or isinstance(v, bool):
            return v is None
        if isinstance(v, int):
            return abs(v) < COUNT_LIMIT
        if isinstance(v, float):
            return v == v and abs(v) < COUNT_LIMIT and v == int(v)
        return isinstance(v, str) and re.fullmatch(r"\s*[-+]?\d{1,12}\s*", v, re.ASCII) is not None
    if not whole(row.get("eval_count")):
        return "eval_count %r is not a whole number" % (row.get("eval_count"),)
    if row.get("eval_count") is not None and float(row.get("eval_count")) < 0:
        return "eval_count %r is negative" % (row.get("eval_count"),)
    meta = _meta(row)
    for key in ("num_predict", "n_predict", "max_tokens"):
        if not whole(meta.get(key)):
            return "meta.%s %r is not a whole number" % (key, meta.get(key))
        if meta.get(key) is not None and float(meta.get(key)) <= 0:
            return "meta.%s %r is not a positive budget" % (key, meta.get(key))
    return None


def transport_failure(row, response=None):
    """The row records a request that got no generation: ok_http false, or a text the runner wrote
    as "ERROR: ..." (the row's response; `response` where the row holds none). The reading of
    bench/scoring.py stop_kind and bench/v2/aggregate.py is_usable; the same in the four checkers of
    coding, long context, reasoning and text (external audit 2026-12-11, 4.3.c and 6.3)."""
    if not isinstance(row, dict):
        return False
    if row.get("ok_http") is False:
        return True
    text = row.get("response") if isinstance(row.get("response"), str) else response
    return isinstance(text, str) and text.startswith("ERROR:")


def is_aborted(row, response=None):
    """The engine gave up mid-generation: text, but no token count and no stop reason that says the
    generation ended by itself ("stop") - the same reading as bench/scoring.py is_aborted, written
    out here. The v2 runners store a null token count and meta.reply_cut for such a reply
    (repro_meta.ps1, Add-BenchRow). (Until 2026-12-11 only a row with no stop reason at all was
    aborted, so text with no token count and the stop reason "error" read as finished; the repair
    of bench/scoring.py after the external audit, 6.3, and this file since then.)"""
    if not isinstance(row, dict):
        return False
    if transport_failure(row, response):
        return False
    text = row.get("response") if isinstance(row.get("response"), str) else response
    if not isinstance(text, str) or not text.strip():
        return False
    count = row.get("eval_count")
    if count is not None:
        try:
            if int(count) > 0:
                return False
        except (TypeError, ValueError, OverflowError):
            return False
    return stop_reason(row) != "stop"


def stop_kind(test, row, response=None):
    """Why the generation is unfinished - "cap", "length", "aborted" - or None when it finished
    (or when there is no row to tell). The order is that of bench/scoring.py stop_kind: a token
    count at the budget is the budget, whatever stop reason the row carries next to it.
    A row that records a transport failure (ok_http false, or a text "ERROR: ...") holds no
    generation and has no stop kind: None, whatever its token count or stop reason says (since
    2026-12-11, external audit 4.3.c and 6.3 - bench/v2/aggregate.py counted such a sample as "no
    answer" AND as an unfinished generation). The same in the four checkers of coding, long
    context, reasoning and text."""
    if not isinstance(row, dict) or transport_failure(row, response):
        return None
    cap = budget(test, row)
    if cap:
        try:
            if int(row.get("eval_count") or 0) >= cap:
                return "cap"
        except (TypeError, ValueError, OverflowError):
            pass
    if stop_reason(row) in _LENGTH_REASONS:
        return "length"
    if is_aborted(row, response):
        return "aborted"
    return None


def is_truncated(test, row, response=None):
    """The generation did not finish by itself (any of the three stop kinds)."""
    return stop_kind(test, row, response) is not None


def unfinished_reason(kind, test, row):
    """The verdict text of an unfinished generation; it always starts "unfinished (<kind>): "."""
    if kind == "cap":
        return "unfinished (cap): the token budget ran out at %s of %s tokens" % (row.get("eval_count"), budget(test, row))
    if kind == "length":
        return "unfinished (length): the engine stopped the generation with reason '%s'" % stop_reason(row)
    cut = _meta(row).get("reply_cut")
    why = stop_reason(row)
    return ("unfinished (aborted): the engine gave up - text without a token count or a stop reason%s%s"
            % (" that says it finished (the reason is '%s')" % why if why else "",
               "; the runner recorded reply_cut=%s" % cut if cut else ""))


# OWNER'S SWITCH, off. The rule of this suite is "no final-answer line, no answer". Measured on the
# v1 reasoning corpus (same instruction): 97 of 1,983 complete rows had no marker, most of them from
# 7 of 216 models that answer with the bare value and nothing else. With ACCEPT_BARE_VALUE = True a
# response whose WHOLE visible text is one bare value ("42", "**42**", "\boxed{42}", "Cora") is
# graded on it. That is still not a fallback to the body: such a response has no body. Anything
# longer - "The answer is 42.", two lines, a value after some text - keeps failing.
ACCEPT_BARE_VALUE = False
_NO_MARKER = "no 'Final answer:' line"
# what may stand between a sentence-form marker and its value: "... is actually 35", "... is x = 35"
_LEADS = re.compile(
    r"^(?:[\s:=,\-(\[*$\\]"
    r"|(?:actually|now|therefore|thus|then|really|indeed|in[ \t]+fact|still|exactly|just|simply|clearly|definitely"
    r"|probably|maybe|perhaps|only|not|no[ \t]+longer|never|about|approximately|at[ \t]+least|at[ \t]+most|the|step"
    r"|statement|option)\b"
    r"|[A-Za-z]\w{0,3}(?=[ \t]*=))*$", re.I)


def _bare_line(text, test):
    """The single line of a response that consists of one bare value, else None."""
    lines = [ln for ln in text.split("\n") if not _is_blank(ln)]
    if len(lines) != 1 or len(lines[0]) > 80:
        return None
    t = _ungroup(_unwrap(_plain(lines[0])))
    if test["verify_type"] == "label":
        hits, _ = _label_hits(t.lower(), test["labels"])
        return lines[0] if len(hits) == 1 and hits[0][0] == 0 and hits[0][1] == len(t) else None
    toks = _tokens(t)
    if toks and len(toks) == 1 and re.fullmatch(r"\s*[-+]?", t[:toks[0][0]]) and not t[toks[0][1]:].strip():
        return lines[0]
    return None


def _bare_other(test, line, v):
    """The line is nothing but a value of the test's type, and not v: "35", "(35)", "-> 35", "Eve"."""
    if len(line) > 80:
        return False
    t = _ungroup(_unwrap(_plain(line)))
    if test["verify_type"] == "label":
        hits, _ = _label_hits(t.lower(), test["labels"])
        return len(hits) == 1 and hits[0][0] == 0 and hits[0][1] == len(t) and hits[0][2] != v
    t = re.sub(r"^[\s=:>\-\u2192\u21d2]+(?=[-+]?\d|\\frac)", "", t)
    toks = _tokens(t)
    return bool(toks) and len(toks) == 1 and toks[0][0] <= 1 and not t[toks[0][1]:].strip() and toks[0][2] != v


def _head_value(test, text):
    """The value (or label) `text` reads as, when it stands at the head of the text; else None."""
    v, _ = READERS[test["verify_type"]](test, text)
    if v is None:
        return None
    t = _ungroup(_plain(text))
    if test["verify_type"] == "label":
        hits, _ = _label_hits(t.lower(), test["labels"])
        first = hits[0][0] if hits else 0
    else:
        toks = _tokens(t) or [(0,)]
        first = toks[0][0]
    return v if _LEADS.match(t[:first]) else None


def _rejects(test, line, v):
    """The line opens with the committed value and rejects it: "32 is wrong; ...", "Cora is ruled out".
    Not for the numbered labels: there "S9 is wrong" states the answer once more."""
    t = _ungroup(_plain(line))
    if test["verify_type"] == "label":
        hits, numbered = _label_hits(t.lower(), test["labels"])
        return (bool(hits) and not numbered and hits[0][0] <= 4 and hits[0][2] == v
                and bool(_NAME_REJECTED.match(t.lower()[hits[0][1]:hits[0][1] + 160])))
    toks = _tokens(t)
    return bool(toks) and toks[0][0] <= 4 and toks[0][2] == v and bool(_REJ_AFTER.match(t[toks[0][1]:toks[0][1] + 160]))


def _affirms_other(test, line, v):
    """The line opens with ANOTHER value of the test's type and affirms it: "87 is correct.", "Eve is
    the answer", and - for the numbered labels - "S10 is wrong", which names S10."""
    t = _ungroup(_plain(line))
    if test["verify_type"] == "label":
        low = t.lower()
        hits, numbered = _label_hits(low, test["labels"])
        if not hits or hits[0][0] > 4 or hits[0][2] == v:
            return False
        after = low[hits[0][1]:hits[0][1] + 160]
        return bool((_SAID_WRONG if numbered else _AFFIRMED).match(after))
    toks = _tokens(t)
    return (bool(toks) and toks[0][0] <= 4 and toks[0][2] != v and t[toks[0][1]:toks[0][1] + 1] != _MARK
            and bool(_AFFIRMED.match(t[toks[0][1]:toks[0][1] + 160])))


def grade_one(test, response, row=None):
    """(ok, reason) for one generation. An unfinished generation fails (rule 0); of a finished one
    only the committed final line is graded. A row that records a transport failure (ok_http false)
    holds no answer. The order of the questions is that of the four checkers of coding, long
    context, reasoning and text: transport failure, damaged row, unfinished generation, empty
    response (since 2026-12-11; until then an empty response was named first, and an empty reply
    at the token cap or on a damaged row read "empty response" here while the coding checker
    named the cap or the damage - the verdict was FAIL either way; external audit 4.3.f). A text
    "ERROR: ..." is a transport failure too (since the second review of 2026-12-11; until then it
    was graded as a reply and failed as one)."""
    if transport_failure(row, response):
        return False, NO_ANSWER_ROW
    bad = damaged(row)
    if bad:
        return False, "damaged row: %s - whether the generation finished cannot be told" % bad
    cut = stop_kind(test, row, response)
    if cut:
        return False, unfinished_reason(cut, test, row)
    if not isinstance(response, str) or not response.strip():
        return False, "no answer: empty response"
    if _reasoning_unclosed(response):
        return False, "no answer: the response ends inside its reasoning"
    text = _clean(_normalize(response))
    kind = test["verify_type"]
    labels = test.get("labels") if kind == "label" else None
    reader = READERS[kind]

    def says_something(a):
        # What a sentence-form marker ("The final answer is ...") introduces. 2: a value at its head
        # ("... is 35", "... is actually 35") or a value taken back ("... is not 32"): a final line.
        # 1: a value further inside a sentence ("... is correct because B only gives 16"): a final
        # line only when the response has no other. 0: no value ("... is unchanged").
        v, why = reader(test, a)
        if v is None:
            return 2 if ("reject" in why or "negation" in why or "bound" in why) else 0
        t = _ungroup(_plain(a))
        if kind == "label":
            hits, _ = _label_hits(t.lower(), labels)
            first = hits[0][0] if hits else 0
        else:
            toks = _tokens(t) or [(0,)]
            first = toks[0][0]
        return 2 if _LEADS.match(t[:first]) else 1

    def takes_back(a, nxt):
        # The line after the final line, beyond the retraction openers: it claims another value
        # ("It should be 35", "The correct answer is 35"), is nothing but another value ("35"), or
        # rejects the committed one ("32 is wrong; ...").
        v, _ = reader(test, a)
        if v is None:
            return False                             # the final line fails by itself
        m = _CLAIM_LEAD.match(nxt)
        if m and m.end() < len(nxt):
            w = _head_value(test, nxt[m.end():])
            if w is not None and w != v:
                return True
        m = _SO_LEAD.match(nxt)
        if m and m.end() < len(nxt) and _bare_other(test, nxt[m.end():], v):
            return True                              # "So 87."
        return _bare_other(test, nxt, v) or _rejects(test, nxt, v) or _affirms_other(test, nxt, v)

    ans, how = committed_answer(text, labels, says_something, takes_back)
    if ans is None:
        if ACCEPT_BARE_VALUE and how == _NO_MARKER:
            bare = _bare_line(text, test)
            if bare is not None:
                return GRADERS[kind](test, bare)
        return False, how
    return GRADERS[kind](test, ans)


# ----------------------------------------------------------------------------------------------
# 7. Cells and the command line
# ----------------------------------------------------------------------------------------------
# The cell rule is that of bench/scoring.py (scored_rows / score_cell), written out so that this
# directory works on its own. When scoring.py is importable every cell is scored by both, and a
# difference between the two is reported as an error of that cell: the copy cannot drift unseen.

class MixedCell(ValueError):
    """A cell holds rows WITH a sample index next to rows WITHOUT one: it has no score."""


def _is_retry(row):
    return str(row.get("tier") or "").endswith("_big") or bool(_meta(row).get("retrunc"))


def _is_usable(row):
    """The row holds a model answer (not a transport failure of the stand)."""
    resp = row.get("response")
    return row.get("ok_http") is not False and isinstance(resp, str) and bool(resp.strip()) and not resp.startswith("ERROR:")


def _scored_rows(rows):
    """The rows that make the cell's score. Sampled cell: one row per sample index, its first usable
    row (else its first row: an attempted sample without an answer is a failed sample). Otherwise
    the first usable row (else the first row). Raises MixedCell."""
    base = [r for r in rows if not _is_retry(r)]
    if not base:
        return []
    with_idx = [r for r in base if r.get("sample") is not None]
    if with_idx and len(with_idx) < len(base):
        raise MixedCell("cell %r / %r holds rows with a sample index next to rows without one; a results file is "
                        "either one generation per cell or sampled throughout" % (base[0].get("model"), base[0].get("test_id")))
    if with_idx:
        order, first, good = [], {}, {}
        for r in with_idx:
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


NO_ANSWER_ROW = "no answer (transport failure or empty response)"


def _cell(test, rows):
    """{"frac", "k", "lost": [reason of every scored sample that did not pass]} for one cell, or None
    when the cell has no base row. Raises MixedCell."""
    picked = _scored_rows(rows)
    if not picked:
        return None
    lost = []
    for r in picked:
        ok, why = grade_one(test, r.get("response", ""), r) if _is_usable(r) else (False, NO_ANSWER_ROW)
        if not ok:
            lost.append(why)
    return {"frac": (len(picked) - len(lost)) / len(picked), "k": len(picked), "lost": lost}


def rows_of_another_set(doc, rows):
    """{label: count} of the rows that say they were generated from ANOTHER instance set than the
    tests file `doc`. The v2 runners copy the seed entry of the tests file they read into every row
    (meta.tests_seed: the public seed, or "live-<12 hex digits>" for a live set - a fingerprint of
    its content). The two sets of a suite share their test ids, so a row graded against the wrong
    one would get a verdict that means nothing; and a live set that was generated again is another
    set. A row without the stamp is not counted here (it is graded as it stands;
    bench/v2/aggregate.py does not score such rows). The same function, with the same name, as in
    the coding and long-context checkers."""
    want, ids, out = str(doc.get("seed")), set(t["id"] for t in doc["tests"]), {}
    for r in rows:
        if not isinstance(r, dict):
            continue
        meta = r.get("meta") if isinstance(r.get("meta"), dict) else {}
        have = meta.get("tests_seed")
        if have is not None and str(have) != want and r.get("test_id") in ids:
            out[str(have)] = out.get(str(have), 0) + 1
    return out


def score(tests, rows, model_filter=None):
    """(cells, errors) for the records of a results file, in file order.

    cells   {model: {test id: {"frac": pass fraction over the scored samples, "k": their number,
            "lost": the reason of every scored sample that did not pass}}}
    errors  {model: {test id: message}} - cells that cannot be scored: rows with and without a
            sample index in one cell, a sample index that is not a whole number, a damaged row,
            or (only when bench/scoring.py is importable) a cell on which scoring.score_cell and
            the rule written out here disagree."""
    grouped, order = {}, []
    for r in rows:
        if not isinstance(r, dict) or r.get("test_id") not in tests:
            continue
        m = r.get("model")
        if model_filter and model_filter not in (m or ""):
            continue
        if m not in grouped:
            grouped[m] = {}
            order.append(m)
        grouped[m].setdefault(r["test_id"], []).append(r)
    cells, errors = {}, {}
    for m in order:
        for tid, cell_rows in grouped[m].items():
            test = tests[tid]
            if any(r.get("meta") is not None and not isinstance(r.get("meta"), dict) for r in cell_rows):
                # refused here, with and without bench/scoring.py (which would raise on such a row)
                errors.setdefault(m, {})[tid] = "a row of the cell has a `meta` that is not an object - the file is damaged"
                continue
            broken = [b for b in (damaged(r) for r in cell_rows) if b]
            if broken:                               # damaged-count: not a failed sample, a file to repair
                errors.setdefault(m, {})[tid] = "a row of the cell is damaged (%s) - the file is damaged" % broken[0]
                continue
            try:
                c = _cell(test, cell_rows)
            except MixedCell as e:
                errors.setdefault(m, {})[tid] = str(e)
                continue
            if _scoring is not None and hasattr(_scoring, "score_cell"):
                try:
                    s = _scoring.score_cell(cell_rows, lambda row, _t=test: grade_one(_t, row.get("response", ""), row))
                    theirs = None if s is None else (s["frac"], s["k"])
                except ValueError:                   # scoring.MixedSamplesError - but this file did not see it
                    theirs = "an error"
                except Exception as e:               # noqa: BLE001 - a row scoring.py cannot read is an error of the cell
                    errors.setdefault(m, {})[tid] = "bench/scoring.py could not score the cell (%s: %s)" % (type(e).__name__, e)
                    continue
                mine = None if c is None else (c["frac"], c["k"])
                if theirs != mine:
                    errors.setdefault(m, {})[tid] = ("cell rule drift: bench/scoring.py gives %s, this checker %s - "
                                                    "one of the two files is out of date" % (theirs, mine))
                    continue
            if c is not None:
                cells.setdefault(m, {})[tid] = c
    return cells, errors


def score_models(tests, rows, model_filter=None):
    """[(model, mean cell score, number of cells, {test id: cell score})] in file order. The mean is
    over the cells the model has rows for - compare the number of cells with len(tests) before
    reading it as a suite score. Raises MixedCell when a cell cannot be scored."""
    cells, errors = score(tests, rows, model_filter)
    for m in errors:
        for tid in errors[m]:
            raise MixedCell(errors[m][tid])
    out = []
    for m, per in cells.items():
        fr = dict((tid, c["frac"]) for tid, c in per.items())
        out.append((m, (sum(fr.values()) / len(fr)) if fr else 0.0, len(fr), fr))
    return out


def main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if len(argv) < 3:
        print(__doc__)
        return 2
    argv = list(argv)
    if argv[1].lower().endswith(".jsonl") and argv[2].lower().endswith(".json"):
        argv[1], argv[2] = argv[2], argv[1]         # "results.jsonl tests.json", the order of the text checker
    try:                                            # a tests file that cannot be read: a message, exit code 1
        with open(argv[1], encoding="utf-8") as f:  # (until 2026-12-11 a traceback)
            doc = json.load(f)
        tests = {t["id"]: t for t in doc["tests"]}
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as e:
        print("checker.py: %s is not a tests file that can be read (%s: %s) - nothing was scored"
              % (argv[1], type(e).__name__, e), file=sys.stderr)
        return 1
    rows = []
    try:
        with open(argv[2], encoding="utf-8-sig") as f:
            for n, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except ValueError as e:
                    # not skipped: the row may be a failed sample, and without it a cell could score higher
                    print("checker.py: %s line %d is not JSON (%s) - nothing was scored" % (argv[2], n, e), file=sys.stderr)
                    return 1
    except UnicodeDecodeError as e:                 # e.g. UTF-16, what ">" writes in a stock PowerShell 5.1
        print("checker.py: %s is not UTF-8 text (%s) - nothing was scored. Store the file as UTF-8 and run again."
              % (argv[2], e), file=sys.stderr)
        return 1
    strangers = rows_of_another_set(doc, rows)
    if strangers:
        print("checker.py: NOT SCORED - %s holds %d row(s) generated from another instance set than %s (its seed entry is "
              "%r): %s. The instance sets of the suite share their test ids; grade each results file with the tests file "
              "it was generated from. Nothing was scored."
              % (argv[2], sum(strangers.values()), argv[1], doc.get("seed"),
                 ", ".join("%d row(s) of set %r" % (n, k) for k, n in sorted(strangers.items()))), file=sys.stderr)
        return 1
    cells, errors = score(tests, rows, argv[3] if len(argv) > 3 else None)
    # A test whose definition carries "annulled" is shown but counts nowhere: not in the sum, not in
    # the number of tests, and a cell of it that cannot be scored does not set the exit code (the
    # rule of bench/v2/aggregate.py and of the coding and long-context checkers; until 2026-12-11
    # this command line did not look at the field - external audit 4.3.e)
    annulled = [tid for tid in tests if tests[tid].get("annulled")]
    counted = [tid for tid in tests if tid not in annulled]
    if annulled:
        print("annulled, in no sum and no count: " + ", ".join(annulled))
    unscored = 0
    for m in list(dict.fromkeys(list(cells) + list(errors))):
        per, bad = cells.get(m, {}), errors.get(m, {})
        total = sum(per[tid]["frac"] for tid in counted if tid in per)
        have = sum(1 for tid in counted if tid in per)
        ks = sorted(set(per[tid]["k"] for tid in counted if tid in per))
        hurt = [tid for tid in counted if tid in bad]
        note = ""
        if hurt:
            note = "   [%d cell(s) NOT scored - see ERROR]" % len(hurt)
        elif have < len(counted):
            note = "   [INCOMPLETE: rows for %d of %d tests - not a suite score]" % (have, len(counted))
        elif len(ks) > 1:
            # cells of unequal size: the sum is not a suite score either (the coding and long-context
            # checkers and aggregate.py say the same; external audit 2026-12-11, 4.3.i)
            note = "   [INCOMPLETE: cells hold %d to %d samples - not a suite score]" % (ks[0], ks[-1])
        print("%-48s %6.2f / %d%s" % (m, total, len(counted), note))
        for tid in tests:
            if tid in per and per[tid]["frac"] < 1:
                c = per[tid]
                why = c["lost"][0][:70]
                if c["k"] > 1:
                    why = "%d of %d samples pass; first lost sample: %s" % (c["k"] - len(c["lost"]), c["k"], why)
                print("    %s  %.2f  (%s)%s" % (tid, c["frac"], why, "  [annulled: in no sum]" if tid in annulled else ""))
        for tid in tests:
            if tid in bad:
                print("    ERROR %s: not scored - %s%s" % (tid, bad[tid], "  [annulled: in no count]" if tid in annulled else ""))
        unscored += len(hurt)
    return 3 if unscored else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
