# -*- coding: utf-8 -*-
"""Checker for the TEXT suite of Benchmark v2.0.

    grade_one(test, response, row=None) -> (ok: bool, reason: str)

`test` is one entry of an instance set (tests.json - the live set - or tests_public.json), `response`
the raw model output, `row` the full JSONL record (optional; it tells whether the generation
finished). Without a row the text is graded as a finished generation.

GRADING PRINCIPLES
  0. AN UNFINISHED GENERATION FAILS, without exception (Benchmark v2.0, all five suites). The
     generation is unfinished when the row says so - stop_kind(test, row):
       "cap"      the token count reached the budget the row was generated under
       "length"   the engine reported "length" as its stop reason
       "aborted"  the engine gave up: text, but no token count and no stop reason that says the
                  generation ended by itself ("stop"; until 2026-12-11: no stop reason at all)
     A transport failure (ok_http false, or a text "ERROR: ...") is none of the three: no answer.
     The reason of the verdict names which of the three it was. Nothing in the text is read: a
     reply that is the complete answer and nothing else does not count (until 2026-12-06 it did).
     This file decides it alone, from the row and the test's budget, so the verdict is the same
     with and without the benchmark's modules.
  1. Only the DELIVERED answer is judged. Reasoning wrappers are removed with the benchmark's
     canonical response_norm.normalize; a response that ends inside its reasoning, or that has
     nothing outside it, has delivered nothing and fails.
  2. The answer is located by position, never by searching prose for the expected value:
       - JSON tasks:  the LAST complete top-level JSON value of the required type;
       - short answers: the last line marked "ANSWER:", else the final non-empty line. An ANSWER
         line that the next line of text takes back ("Wait, ...", "No, ...", "Actually ...", "Or
         Y.", "Not sure.", "Wrong."), or that is followed by a line that is nothing but another
         value ("Y", "It is Y."), is not an answer;
       - rewriting tasks: the text between the last BEGIN / END marker lines - every line of it
         counts - or the whole reply when no markers are used.
     The prompts state these three rules in the same words.
  3. Values are compared after normalisation, so equivalent renderings are the same answer:
     1250 = "1,250" = 1250.0; 2031-03-07 = "7 March 2031"; "Tarrow, Quenby" = "Quenby Tarrow";
     KX-417 = kx417; case, accents, surrounding quotes and markdown marks are ignored.
     A VALUE THAT IS HEDGED, put as a question or taken back is not that value - outside brackets
     ("maybe X", "X, I guess", "X?", "X - no", "X. No.", "2350, scrap that", "2350 or
     NOT_IN_TEXT": _WAVER, _MARKS) as well as inside them.
     A closing remark in brackets is set aside only when it is visibly not a second answer: no
     hedge or retraction in it and no other value of the field's kind ("2350 (no wait, 2400)",
     "X (or Y)", "X (I think)", "X (wrong)", "NOT_IN_TEXT (probably RS-16)" fail; "X (the
     trainer's birthplace)", "4100 [entries 41, 134]" pass) - see _HEDGE, remark_problem,
     parse_number, is_abstain. What may be another value: one word of another value of the task
     ("X (Ziahaev when back)"), a capitalised word that is not the remark's first, a first word
     that is capitalised and no ordinary opener, a single capital letter that does not stand
     behind "source" / "table" / ... ("D (was E)", "D (E in source B)"). A number is not read past
     what rejects, bounds, approximates or multiplies it ("not 2350", ">= 2350", "about 2350",
     "2350 approx", "2350 (at least)", "close to 2350", "2350 thousand", "2350k"). The
     abstention token may carry a remark only when the remark says that something is absent and
     holds nothing that reads as an answer ("NOT_IN_TEXT (twelve)", "NOT_IN_TEXT?" fail).
     Tasks flagged "strict" (schema extraction) enforce what their prompts spell out instead,
     because producing that schema IS the task there: the JSON types, dates as YYYY-MM-DD, JSON
     null, no other keys, codes and listed words exactly as written (KX-417 is not kx417 there),
     a person's name given name first - and nothing else in the string: no remark is set aside,
     and a question mark, quotes or markup inside the string are not the value (case, outer spaces
     and one closing full stop are).
  4. No prompt asks for a form of the answer that this file does not enforce (selftest.py holds the
     list): where the checker is lenient the prompt does not demand, where the prompt demands the
     checker fails the other form.
  5. The checker never raises on model output; anything unparseable is a failed cell.

USAGE AS A SCRIPT - score a results file:

    python checker.py results_v2_text.jsonl [tests file]
        the tests file defaults to tests.json next to this file (the live set) and, where that is
        not there, to tests_public.json; the two files may be given in either order (the results
        file is the one that ends in .jsonl)

Every (model, test) cell is scored by the cell rule of bench/scoring.py (scoring.score_cell), like
the other four v2 checkers and every published number of the benchmark - see score() below. The
rule is also written out in this file (_cell), so that the suite directory works on its own: where
bench/scoring.py is importable every cell is scored by both and a difference is an ERROR of that
cell; where it is not, the copy alone scores, and a line on stderr says so. Printed per model: the
sum of the cell scores (each a pass fraction over the samples of the cell) out of the number of
tests - marked INCOMPLETE when the model has rows for only a part of the tests -, then the cells
below 1.00 with the reason of the first lost sample. A cell that holds rows
with a sample index next to rows without one, or a sample index that is not a whole number, cannot
be scored: it is listed as an ERROR, left out of the sum, and the exit code is 3 - with and without
bench/scoring.py. Exit code 1 - nothing is scored: the results file is not UTF-8, or a line of it is
not JSON (the line is named on stderr; a row left out could raise a cell's score), or the file holds
rows of ANOTHER INSTANCE SET than the tests file. The results file may begin with a byte-order mark.
A row whose token count or recorded budget is there and is not a whole number ("16,000", "abc"),
or whose recorded budget is not positive (meta.num_predict -1, 0), or whose token count is a
whole number below 0 ("eval_count -5 is negative"), is a damaged row: grade_one
fails it by name and its cell is an ERROR (damaged()). A budget that is not positive is never
compared with the token count, and nothing falls back to the budget of the test: the row was not
generated under the suite's budget.
ROWS OF ANOTHER INSTANCE SET. The runners copy the seed entry of the tests file they read into
every row (meta.tests_seed: the public seed, or "live-<12 hex digits>", the fingerprint of a live
set). A results file that holds rows stamped with another entry than the tests file named here is
refused as a whole (rows_of_another_set): the message says how many rows of which set were refused,
nothing is scored, exit code 1. Rows without a stamp are graded as they stand. (Until 2026-12-07
this command line did not look at the stamp, and rows of the public set were graded against the
live tests file without a word.)
"""
import datetime
import json
import os
import re
import sys
import unicodedata

_HERE = os.path.dirname(os.path.abspath(__file__))
_BENCH = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _BENCH not in sys.path:
    sys.path.append(_BENCH)          # appended, so nothing in bench/ can shadow this suite's modules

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


try:
    from response_norm import normalize, reasoning_unclosed      # the benchmark's single copy
    NORM_SOURCE = "bench/response_norm.py"
except Exception:                                                # pragma: no cover - the suite directory on its own
    NORM_SOURCE = "fallback: the copy of bench/response_norm.py in this file"
    normalize, reasoning_unclosed = builtin_normalize, builtin_reasoning_unclosed

try:                                    # bench/scoring.py: second opinion on the cell rule, nothing else
    import scoring as _scoring
except Exception:                                                # pragma: no cover
    _scoring = None

try:
    from response_norm import final_channel as _final_channel
except Exception:                                                # pragma: no cover
    _final_channel = builtin_final_channel

# The reasoning wrappers response_norm folds onto <think> ... </think> (keep in step with that file;
# <thinking> since the external audit of 2026-12-11, 3.1.4).
_R_OPEN = re.compile(r"<think>|<ifm\|think(?:_fast|_faster)?>|<\|content_thinking\|>|<\|channel>\s*thought\b"
                     r"|<seed:think>|<thinking>", re.I)
_R_CLOSE = re.compile(r"</think>|</ifm\|think(?:_fast|_faster)?>|<\|end_message\|>|<channel\|>|</seed:think>"
                      r"|</thinking>", re.I)
_THINK_TAG = re.compile(r"</?think>", re.I)
_FLOOD = 32


def _reasoning_flood(response):
    """True when the reply ends in a runaway loop of reasoning-open tags ("<think><think><think>...").

    response_norm strips reasoning with a lazy regex that rescans the rest of the text for every
    opening tag that is never closed, so 16,000 of them cost quadratic time. Such a reply ends
    inside its reasoning by definition (every opener after the last closing tag is unclosed), which
    is exactly what reasoning_unclosed() would report - this only gets there in linear time. Fewer
    than _FLOOD unclosed openers are left to the canonical code."""
    try:
        seg = _final_channel(response)
    except Exception:
        return False
    if not isinstance(seg, str):
        return False
    last = 0
    for m in _R_CLOSE.finditer(seg):
        last = m.end()
    n = 0
    for _ in _R_OPEN.finditer(seg, last):
        n += 1
        if n >= _FLOOD:
            return True
    return False

# A reply that is nothing but one closed reasoning block ("<think> ... ANSWER: X </think>" and then
# nothing). bench/response_norm.py deliberately hands the block's text to the grader in that case (a
# template that prefills <think> makes an instruct model answer inside it), and the Ollama runners do
# the same one step earlier: when .response is empty they store .thinking as the response. Grading it
# keeps the two backends equal. Set to False to fail such replies as "no delivered answer" instead
# (selftest.py checks both settings). This is a benchmark-wide policy choice - see README.
REASONING_ONLY_IS_REPLY = True

ABSTAIN = "NOT_IN_TEXT"
NO_ANSWER = "no delivered answer"
MAX_VALUE_CHARS = 400      # no scalar answer of this suite is longer; anything longer is not "a value"
MAX_JSON_DEPTH = 8         # the answers nest 3 levels deep (4 with a wrapper object); deeper is not an answer

# --------------------------------------------------------------------------------------------
# normalisation of scalar values
# --------------------------------------------------------------------------------------------
# Markup tags a reply may be wrapped in (<response>, </answer>, <br>). Lower-case names only: a value a model
# copies into the angle brackets of the format line ("ANSWER: <Fymigate>", "<KX-417>") is not a tag.
# The second form is a leaked chat-template token (<|im_end|>, <|eot_id|>, <|endoftext|>).
_TAG = re.compile(r"</?[a-z_][a-z0-9_:.|-]*>|<[|\uFF5C][^<>\n]{1,48}[|\uFF5C]>")
_PUNCT = {0x2018: "'", 0x2019: "'", 0x201A: "'", 0x201C: '"', 0x201D: '"', 0x201E: '"',
          0x2010: "-", 0x2011: "-", 0x2012: "-", 0x2013: "-", 0x2014: "-", 0x2212: "-",
          0x00A0: " ", 0x202F: " ", 0x2009: " ", 0x2007: " ", 0x00D7: "x",
          # the "not equal" sign: NFKD would split it into "=" and a combining stroke, and the stroke is
          # dropped below - "ANSWER: <not equal> 2350" would read "= 2350"
          0x2260: " != ",
          # the small tilde: NFKD would split it into a space and a combining tilde, and the combining tilde
          # is dropped below - the small tilde in front of 2350 read as 2350 (leftover of the fourth review,
          # closed in the pass of 2026-12-09; the sign stood in _NUM_WAVER, where it could never match)
          0x02DC: "~"}


def _fold(s):
    """ASCII-fold: accents dropped, typographic quotes / dashes / spaces mapped to plain ones."""
    s = unicodedata.normalize("NFKD", str(s).translate(_PUNCT))
    return "".join(c for c in s if not unicodedata.combining(c))


_EMPH = re.compile(r"[*_]+")


def _emph(m):
    """A run of * / _ is emphasis markup unless it sits inside a word (snake_case, 3*4)."""
    s, a, b = m.string, m.start(), m.end()
    if a > 0 and b < len(s) and s[a - 1].isalnum() and s[b].isalnum():
        return m.group(0)
    return ""


def _strip_markup(s):
    """Remove presentation marks: tags, backticks, bold / italic markers (not underscores inside words).
    One pass per rule and no backtracking: the time is linear in the length of the text."""
    s = _TAG.sub(" ", str(s)).replace("`", "")
    s = s.replace("**", "").replace("__", "")
    return _EMPH.sub(_emph, s)


def split_remark(s):
    """(value, remark): `s` without ONE closing remark in round or square brackets - "Fymigate (the
    birthplace)", "4100 litres [entries 41, 134]" - and the text of that remark, None when there is
    none. A value that is nothing but brackets is left alone."""
    s = s.rstrip()
    for o, c in (("(", ")"), ("[", "]")):
        if s.endswith(c):
            i = s.rfind(o)
            if i > 0 and c not in s[i + 1:-1]:
                return s[:i].rstrip(), s[i + 1:-1]
    return s, None


def _drop_remark(s):
    """`s` without its closing remark. Whether the remark may be set aside is decided by
    remark_problem (strings, names, dates, codes), parse_number and is_abstain - not here."""
    return split_remark(s)[0]


# A REMARK IS SET ASIDE ONLY WHEN IT IS VISIBLY NOT A SECOND ANSWER (2026-12-07). Until then every
# closing remark was dropped unread, so "2350 (no wait, 2400)", "Stake Glymordard (or Thudume
# Gruforel)", "closed (or open)" and "NOT_IN_TEXT (probably RS-16)" passed on what stood in front of
# the bracket. A remark fails the value when it
#   - holds a hedge or a retraction: or, maybe, perhaps, possibly, probably, alternatively, wait,
#     actually, no, sorry, instead, could, might, guess, a question mark, the abstention token;
#   - holds another value of the field's kind: another date, another code, another number that is
#     neither an operand of a calculation that gives the value nor a reference to entries / lines /
#     facts, another entity or listed word of the task, or nothing but capitalised words ("(Staetuby)").
#     A remark that opens with "not" rejects what it names and is an explanation.
# Everything else - "(the trainer's birthplace)", "[fact 12]", "(two days before the audit)", "(3600 -
# 450 + 1550 - 600)" - is presentation, as before.
# words that withdraw what was just said: "2350, scrap that", "X - never mind", "X (ignore that)"
_WITHDRAWS = (r"\b(?:scratch|scrap|strike)[ \t]+that\b|\bnever[ \t]*mind\b|\b(?:ignore|forget|disregard)[ \t]+(?:that|this|it)\b"
              r"|\bno[ \t]+good\b|\bmy[ \t]+(?:mistake|bad|error)\b")
_HEDGE = re.compile(
    r"\b(?:or|either|maybe|perhaps|possibly|probably|presumably|likely|unlikely|alternatively|otherwise|else|instead|wait"
    r"|actually|sorry|oops|correction|corrected|could|might|guess|guessing|unsure|uncertain|unclear|unless|nope"
    # 2026-12-07, second repair: "(I think)", "(wrong)", "(ruled out)", "(tbc)", "(not right)" passed
    r"|think|believe|suppose|assume|assuming|doubt|doubtful|hmm+|tbc|tbd|wrong|incorrect|mistaken|impossible|excluded"
    r"|allegedly|supposedly|apparently|seemingly|reportedly|reckon|wager"
    r"|eliminated|rejected|no(?!\.[ \t]*\d))\b"
    r"|\?|\bnot[ \t]+(?:sure|certain|right|correct|true|it|her|him|them|this|that|so|the[ \t]+(?:one|answer|case))\b"
    r"|\bruled[ \t]+out\b|\bto[ \t]+be[ \t]+confirmed\b|\bnot[ \t_]+in[ \t_]+(?:the[ \t_]+)?text\b|" + _WITHDRAWS, re.I)
# A remark that is nothing but a pointer to where the value comes from: "[entries 41, 134]", "(Source A)",
# "(see fact 12)", "(per rule 2)". (Until the second repair of 2026-12-07 a remark that merely BEGAN like
# one was not read further: "(per source B: Staetuby)" and "[entry 41: 2400]" passed.)
_REFERS = re.compile(
    r"\s*(?:see[ \t]+|cf\.?[ \t]+|from[ \t]+|per[ \t]+|as[ \t]+(?:of|in|per)[ \t]+|according[ \t]+to[ \t]+)?"
    r"(?:the[ \t]+)?(?:entr(?:y|ies)|lines?|rows?|facts?|items?|notes?|sources?|pages?|steps?|rules?|clues?|tables?"
    r"|sections?|paragraphs?|messages?|records?|refs?|nos?\.?|#)(?![A-Za-z])"
    r"(?:[ \t]*(?:\d+|[A-Za-z]\b|and\b|to\b|[,;&.#-]))*\s*", re.I)
# Marks that put a value in question or cross it out, wherever they stand: "Stake Glymordard?", "2350 ?".
_MARKS = re.compile(r"[?\u00bf\u2717\u2718\u2716\u2715\u274c]")
# Words with which a value is hedged, taken back or rejected OUTSIDE a remark in brackets: "maybe X", "X, I
# guess", "X - no", "X. No.", "not X", "X is wrong", "X or NOT_IN_TEXT". (Until the second repair of
# 2026-12-07 only the bracketed forms and a few listed sentences were read.)
_WAVER = re.compile(
    r"\b(?:or|either|neither|nor|maybe|perhaps|possibly|probably|presumably|likely|unlikely|alternatively|otherwise|else"
    r"|instead|unless|if|whether|could|might|guess|guessing|think|believe|suppose|assume|assuming|unsure|uncertain|unclear"
    r"|doubt|doubtful|wait|actually|sorry|oops|correction|corrected|nope|hmm+|tbc|tbd"
    r"|allegedly|supposedly|apparently|seemingly|reportedly|reckon|wager"
    r"|not|never|none|cannot|wrong|incorrect|mistaken|impossible|excluded|eliminated|rejected|no(?!\.[ \t]*\d))\b"
    r"|n't\b|\bruled[ \t]+out\b|\bto[ \t]+be[ \t]+confirmed\b|\bas[ \t]+far[ \t]+as\b|" + _WITHDRAWS, re.I)
# ... and what makes a NUMBER something other than the exact figure, anywhere in the value: an
# approximation, a bound, a multiple. ("over", "under", "about", "max" and the like count only right in
# front of the number - _NUM_NOT_BEFORE: "the total over all pickings is 8990" states 8990.)
_NUM_WAVER = re.compile(
    r"\b(?:approx|approximately|approximate|roughly|nearly|almost|circa|estimate|estimated|estimates|est|ish|tops|bound|ballpark"
    r"|give[ \t]+or[ \t]+take|give-or-take|more[ \t]+or[ \t]+less|close[ \t]+to|upwards[ \t]+of|north[ \t]+of|south[ \t]+of"
    r"|something[ \t]+like|in[ \t]+the[ \t]+region[ \t]+of|(?:in[ \t]+)?the[ \t]+(?:neighbou?rhood|ballpark|vicinity)[ \t]+of"
    r"|at[ \t]+(?:the[ \t]+)?(?:very[ \t]+)?(?:least|most)|at[ \t]+(?:an?[ \t]+|the[ \t]+)?(?:minimum|maximum)"
    # fourth review, 2026-12-08: further spellings of an approximation (all read as the figure until then)
    r"|rough|rounded|rounding|rounds[ \t]+(?:(?:up|down|off)[ \t]+)?to|to[ \t]+the[ \t]+nearest|on[ \t]+the[ \t]+order[ \t]+of"
    r"|and[ \t]+change|thereabout"
    r"|thousand|million|billion|trillion|hundred|dozen|squared|cubed|twice|double|triple|thereabouts)\b"
    # LaTeX commands for an approximation, a bound or "not equal" (the pass of 2026-12-09 added all but the
    # four that stood here: "\geq 2350", "\le 2350", "\neq 2350", "\gg 2350" read as the figure), and the signs
    r"|\\(?:sim|simeq|approx|approxeq|thickapprox|thicksim|backsim|cong|doteq|geq?|geqslant|leq?|leqslant|gg|ll|neq?"
    r"|gtrsim|lesssim|gtrapprox|lessapprox|propto)(?![A-Za-z])"
    r"|[~\u223c\u301c\u2243\u2245\u2248\u224a\u2252\u2264\u2265\u00b1<>\u226a\u226b\u2a7d\u2a7e\u2266\u2267\u2246\u224b\u2242\u224c\u224d\u2250]", re.I)
# What an approximation word may qualify INSTEAD of the figure: "2350 (about a third of the total)", "2350
# litres, roughly half of the capacity". Such a phrase is set aside before a value or a remark is searched
# for a hedge. (Until 2026-12-08 "about" or "roughly" anywhere in a remark failed the figure.)
_PART = (r"(?:(?:a|an|one|two|three|four|five|six|seven|eight|nine)[ \t-]+)?"
         r"(?:half|halves|thirds?|quarters?|fifths?|sixths?|sevenths?|eighths?|ninths?|tenths?)\b")
_APPROX_PART = re.compile(r"\b(?:about|around|approximately|approx\.?|roughly|nearly|almost)[ \t]+" + _PART, re.I)
# "source B", "Source A", "rule 2", "entries 41 and 134" inside a longer remark: the letter or number names
# the source, not a value
_REF_PHRASE = re.compile(
    r"\b(?:entr(?:y|ies)|lines?|rows?|facts?|items?|notes?|sources?|pages?|steps?|rules?|clues?|tables?|sections?"
    r"|paragraphs?|messages?|records?|refs?)[ \t]+(?:[A-Za-z]\b|\d+)(?:[ \t]*(?:,|and\b|&)[ \t]*(?:[A-Za-z]\b|\d+))*", re.I)
# first words of a remark that are ordinary words, not names: "(The trainer's birthplace)", "(See fact 12)"
_REMARK_OPENERS = frozenset(
    "the a an see from per as according in on at by this that it its his her their one two three four five six seven "
    "eight nine ten source sources entry entries fact facts line lines rule rules step steps note notes since because "
    "after before when where who which born named given listed stated mentioned only also both all for with of to is "
    "was he she they we mr mrs ms dr".split())


def clean(v):
    """A value as written, without wrappers: markup, surrounding quotes, closing punctuation."""
    s = _fold(_strip_markup(v)).strip()
    for _ in range(3):
        s = s.strip()
        s = s.rstrip(".;,!").strip()
        if len(s) >= 2 and s[0] in "\"'" and s[-1] in "\"'":
            s = s[1:-1]
        elif len(s) >= 2 and s[0] in "([" and s[-1] in ")]" and s.count(s[0]) == 1:
            s = s[1:-1]
    return s.strip()


def canon_text(v):
    """Case-, accent-, punctuation- and spacing-insensitive form of a string value."""
    return " ".join(re.findall(r"[a-z0-9]+", clean(v).lower()))


def canon_code(v):
    """Identifier form: KX-417 = kx417 = 'KX 417'."""
    return "".join(re.findall(r"[A-Z0-9]+", clean(v).upper()))


_TITLES = {"dr", "mr", "mrs", "ms", "mx", "prof", "professor", "sir"}


def canon_name(v):
    """Person name as an order-free token tuple: 'Tarrow, Quenby' = 'Quenby Tarrow' = 'Dr. Quenby Tarrow'."""
    s = _drop_remark(clean(v).lower())
    return tuple(sorted(t for t in re.findall(r"[a-z0-9]+", s) if t not in _TITLES))


_GUESS = re.compile(
    r"\b(?:either|maybe|perhaps|possibly|probably|presumably|likely|alternatively|otherwise|could|might|may|guess|guessing"
    r"|should[ \t]+be|would[ \t]+be|must[ \t]+be|would[ \t]+say|i'd[ \t]+say|think|believe|suppose|assume|assuming"
    r"|estimate[ds]?|approximately|approx|roughly|unless)\b|\?|^\s*or\b", re.I)
_ABSENT = re.compile(
    r"\b(?:no|not|never|none|nothing|nowhere|without|missing|absent|unknown|unstated|unspecified|silent|lacks?"
    r"|omits?|omitted)\b|n't\b", re.I)


def is_abstain(v):
    """The stated abstention token in any rendering: NOT_IN_TEXT, "not in text", "Not in the text.",
    and the token followed by a remark in brackets that EXPLAINS it ("NOT_IN_TEXT (no siding is
    given)", "(the text gives no siding for Genostford)"). A value beside the token ("NOT_IN_TEXT
    2850", "not in text; maybe RS-16") is a hedge, not an abstention - and so is the token put as a
    question ("NOT_IN_TEXT?") and everything in the remark that is not an explanation: a digit, a
    code, a number word, a guessing word or a question mark ("(probably RS-16)", "(maybe 2850)",
    "[RS-16]", "(twelve)", "(my guess: Tiazen Musiwev)"), and any remark that does not say that
    something is absent ("(Tiazen Musiwev)", "(see paragraph 2)"). Until 2026-12-07 the remark was
    dropped before it was looked at."""
    if not isinstance(v, str) or len(v) > MAX_VALUE_CHARS:
        return False
    body, remark = split_remark(clean(v))
    s = clean(body)
    if re.search(r"\d", s) or _MARKS.search(s):
        return False                            # "NOT_IN_TEXT 2850", "NOT_IN_TEXT?"
    if "".join(re.findall(r"[a-z]+", s.lower())) not in ("notintext", "notinthetext"):
        return False
    if remark is None or not re.search(r"[A-Za-z0-9?]", remark):
        return True
    # The remark may only EXPLAIN the abstention: it must say that something is absent ("no siding is
    # given", "the text does not say", "not stated") and hold nothing that reads as an answer - no digit,
    # no code, no number word, no guessing word, no question mark. (Until the second repair of 2026-12-07
    # a remark failed only on a listed guessing word: "(twelve)", "(it may be twelve)", "(try twelve)" passed.)
    if re.search(r"\d", remark) or _CODE_TOKEN.search(remark) or _GUESS.search(remark) or _MARKS.search(remark):
        return False
    if any(w in _NUMWORD or w in ("hundred", "thousand", "dozen") for w in re.findall(r"[a-z]+", remark.lower())):
        return False
    return _ABSENT.search(remark) is not None


_REMARK = re.compile(r"\([^()]*\)|\[[^\[\]]*\]")
# An identifier such as M-49, TK599 or SH-1042 is not a quantity: "Tank M-49 holds 4,100 litres" states one number.
_CODE_TOKEN = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]{1,4}-?\d[\w-]*")
_NUMWORD = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen twenty".split())}
# A number in words with the thing it counts: "one shift", "one shift a day", "two ferry trips a day". The word
# must open the value, and only the thing counted (one or two words) and its period may follow. Not read: a second number word, a fraction, a scale or
# a comparison ("two thirds", "three dozen", "one more", "twenty one"). (Until 2027-01-01 only the bare word
# was read, so "one shift a day" failed for the answer 1 although "1 shift a day" passed.)
_NUMWORD_UNIT = re.compile(r"(%s) ([a-z]+)(?: ([a-z]+))??(?: (?:a|an|per|each|every) ([a-z]+))?" % "|".join(_NUMWORD))
_NUMWORD_NOT_UNIT = re.compile(
    r"%s|a|an|the|this|that|and|or|of|to|by|in|on|at|as|per|each|every|plus|minus|times|point|over|under|above|below"
    r"|more|less|fewer|extra|additional|further|other|another|half|halves|thirds?|quarters?|fourths?|fifths?|sixths?|sevenths?|eighths?"
    r"|ninths?|tenths?|hundred(?:s|ths?)?|thousand(?:s|ths?)?|millions?|billions?|trillions?|dozens?|scores?|pairs?|couples?"
    r"|fold|percent|pct|something|odd|ish|max|min|maximum|minimum|too|few|many|ago" % "|".join(_NUMWORD))
_NUM = re.compile(r"(?<![\w.,])[-+]?(?:\d{1,3}(?:[, _'](?=\d{3}(?!\d))\d{3})+|\d+)(?:\.\d+)?(?!\d)")


def _numbers(s):
    """(text, [(start, end, value)]): `s` folded to ASCII, and every number written in it (thousands
    separators understood) with its place in that text."""
    out = []
    s = _fold(s)
    # a decimal comma ("3,5", "12,75") - told apart from a thousands group by its 1-2 digits
    s = re.sub(r"(?<![\w.,])(\d+),(\d{1,2})(?![\d,.])", r"\1.\2", s)
    for m in _NUM.finditer(s):
        tok = re.sub(r"[, _']", "", m.group(0))
        try:
            out.append((m.start(), m.end(), float(tok)))
        except ValueError:
            pass
    return s, out


def numbers_in(s):
    """Every number written in `s` (thousands separators understood), as floats."""
    return [v for _, _, v in _numbers(s)[1]]


# A number the value itself rejects, bounds, approximates or multiplies is not that number: "not
# 2350", "2350? No.", "2350 is wrong", "more than 2350", "about 2350", ">= 2350", "2350 or more",
# "2350 thousand", "2350k", "2350e3", "2350+", "2350%". (Until 2026-12-07 the single number of a
# value was read whatever stood around it.)
_NUM_NOT_BEFORE = re.compile(
    r"(?:\b(?:not|never|no[ \t]+longer|anything[ \t]+but|other[ \t]+than|except|isn't|wasn't|aren't"
    r"|about|approximately|approx\.?|roughly|around|nearly|almost|circa|ca\.?|c\.|est\.?|some|near|over|under|above|below|beyond"
    r"|aprox\.?|apprx\.?|appr\.?|apx\.?"       # "aprox 151" and its like (the pass of 2026-12-09)
    # the final check of 2026-12-09: "appx 2350", "near to 2350", "nigh on 2350", and a half of the figure
    # ("half 2350", "half of 2350") - right in front of the number only: "roughly half of the capacity" behind
    # a figure says something else
    r"|appx\.?|near[ \t]+to|nigh(?:[ \t]+on)?|half(?:[ \t]+of)?"
    r"|max\.?|min\.?|maximum|minimum"
    r"|exceeds?|exceeding|(?:more|less|fewer|greater|smaller|higher|lower)[ \t]+than|at[ \t]+(?:least|most)|up[ \t]+to"
    # "about: 2350", "about equal to 2350" (2026-12-08; the plain "about 2350" was read already)
    r"|(?:about|around)[ \t]*:|(?:about|around)[ \t]+(?:equal[ \t]+to|equals?)"
    # "of the order of 2350", "in the order of 2350" (the pass of 2026-12-09; "on the order of" is in
    # _NUM_WAVER) - right in front of the number only: "the total of the order is 2350" states 2350
    r"|(?:of|in)[ \t]+the[ \t]+order[ \t]+of)"
    r"|[<>~\u2248\u2264\u2265])[ \t]*(?:(?:the|a|an)[ \t]+)?[-+]?[$]?[ \t]*$", re.I)
_NUM_NOT_AFTER = re.compile(
    r"[ \t]*\?"
    r"|[ \t]*(?:[a-z%]+[ \t]+){0,2}(?:is|was|are|were|seems|looks)[ \t]+(?:\w+ly[ \t]+)?"
    r"(?:wrong|incorrect|false|mistaken|impossible|ruled[ \t]+out|excluded|not[ \t]+(?:right|correct|true|it))\b"
    r"|[ \t]*(?:thousand|million|billion|trillion|hundred|dozen)\b|[ \t]*(?:k|mn|bn)\b|e[-+]?\d|-?[ \t]*ish\b|[ \t]*%|[ \t]*\+"
    # the final check of 2026-12-09: "2350 to two significant figures", "2350 litres to three decimal places"
    r"|[ \t]+(?:[a-z]+[ \t]+)?to[ \t]+(?:one|two|three|four|five|six)[ \t]+(?:significant[ \t]+(?:figures?|digits?)|sig[ \t]+figs?"
    r"|decimal[ \t]+places?)\b"
    r"|[ \t]*(?:[a-z]+[ \t]+)?(?:max|min|maximum|minimum)\b|[ \t]*-?[ \t]*plus\b(?![ \t]*[\d(])|-(?:odd|something)\b"
    r"|[ \t]+(?:[a-z]+[ \t]+)?(?:or[ \t]+(?:more|less|so|fewer|above|below|over|under|thereabouts)"
    r"|and[ \t]+(?:more|up|counting|above)|at[ \t]+(?:least|most)|(?:approximately|roughly)(?![ \t]+" + _PART + r")"
    r"|give[ \t]+or[ \t]+take)\b"
    # 2026-12-08: an approximation word that ENDS the clause - "2350 about", "2350 litres, around", "2350 odd";
    # "2350 litres, about a third of the total" says something else
    # (and "2350 ca.", "2350 litres ca", "2350 something" - the pass of 2026-12-09)
    # ("2350, close enough": the final check of 2026-12-09)
    r"|[ \t]*,?[ \t]+(?:[a-z]+,?[ \t]+)?(?:about|around|odd|ca|something|close[ \t]+enough)\b\.?(?=[ \t]*(?:[,;:!)\]]|\.(?!\d)|$))", re.I)
_NUM_MILLION = re.compile(r"M\b")       # case-sensitive: "2350M" is millions, "2350 m" and "2350m" are metres
_ARITH = re.compile(r"[-+*/=\u00d7]|\bx\b")


def _calc_gives(text, nums, value):
    """The numbers of a remark are one calculation - an operator between every two of them - that does
    not give another result than `value`: "(3600 - 450 + 1550 - 600)" next to 4100. What follows an
    "=" must be the value; a chain of + and - is worked out; products and quotients are not."""
    if len(nums) < 2:
        return False
    ops = []
    for (_, e, _), (s, _, _) in zip(nums, nums[1:]):
        between = text[e:s]
        m = _ARITH.findall(between)
        if not m or re.search(r"[A-Za-z]{2,}[^A-Za-z]+[A-Za-z]{2,}", between):
            return False                # no operator, or a phrase between the two numbers
        ops.append(m[-1])
    if "=" in ops:
        last = len(ops) - 1 - ops[::-1].index("=")
        return abs(nums[last + 1][2] - value) < 1e-6 and last == len(ops) - 1
    if all(o in "+-" for o in ops):
        total = nums[0][2]
        for o, (_, _, x) in zip(ops, nums[1:]):
            total = total + x if o == "+" else total - x
        return abs(total - value) < 1e-6
    return True


# "2350 (nearest integer)", "2350 litres (nearest ten)", "(closest whole number)": the figure is rounded.
# "nearest" counts in front of what a number is rounded to - "(the nearest depot)" is no rounding. (Read as
# the figure until the pass of 2026-12-09; "to the nearest" stood in _NUM_WAVER already.)
_NEAREST = re.compile(
    r"\b(?:nearest|closest)[ \t]+(?:integer|whole(?:[ \t]+number)?|number|unit|one|ten|hundred|thousand|tenth|hundredth"
    r"|thousandth|percent|point|value|\d+|lit(?:re|er)|kilo(?:gram|metre|meter)?|kg|km|met(?:re|er)|minute|hour|day"
    r"|euro|dollar|cent|pound)s?\b", re.I)


# "2350 (no rounding needed)", "2350, no rounding", "2350 (exact, not rounded)", "2350 (no approximation)",
# "2350 litres (rounded figures were not needed)": the answer says that the figure is NOT rounded. Until the
# final check of 2026-12-09 such an answer failed - on "no" or "not", which reject a value, and on "rounding"
# or "rounded", which approximate one. The phrase is set aside before the value is read; whatever else the
# value says is read as before ("about 2350, no rounding" still fails on "about").
_NOT_ROUNDED = re.compile(
    r"\b(?:no|not|without|never)[ \t]+(?:any[ \t]+|further[ \t]+|an?[ \t]+)?"
    r"(?:rounding|rounded|approximation|approximated|approximate|estimate|estimated|estimation)"
    r"(?:[ \t]+(?:up|down|off))?(?:[ \t]+(?:(?:is|was|were)[ \t]+)?(?:needed|required|necessary|applied|involved|used))?\b"
    r"|\b(?:rounding|rounded[ \t]+figures?|approximation)[ \t]+(?:is|was|were)[ \t]+not[ \t]+"
    r"(?:needed|required|necessary|applied|involved|used)\b", re.I)


def _number_remarks_ok(remarks, value, same=()):
    """Every bracketed remark next to a number may be set aside: no hedge, no approximation or bound
    ("(approx.)", "(at least)", "(est.)"), and no other number that is not the value again (or one of
    `same`: the value in another notation the task accepts), a calculation that gives it, or a
    reference ("[entries 41, 134]")."""
    for r in remarks:
        # "(about a third of the total)" approximates the third, not the figure; "(about)", "(roughly)" and
        # "(about 2400)" still hedge it
        r = _APPROX_PART.sub(" a part ", r)
        if (_HEDGE.search(r) or _MARKS.search(r) or _NUM_WAVER.search(r)
                or re.search(r"\b(?:about|around|max|min|minimum|maximum)\b", r, re.I)
                or re.fullmatch(r"\s*(?:plus|\+|near|odd|ca\.?|c\.|close(?:[ \t]+enough)?)\s*", r, re.I) or _NEAREST.search(r)):
            return False                # "(maybe)", "(approx.)", "(at least)", "(lower bound)", "(est.)", "(ish)", "(ca.)"
        # "entry 301", "entries 41 and 134", "fact 12" point at where the value comes from - also inside a
        # longer remark ("the stock-take of entry 301 and the top-ups"); "[entry 41: 2400]" still holds 2400
        text, nums = _numbers(_CODE_TOKEN.sub(" ", _REF_PHRASE.sub(" ", r)))
        if not nums or _REFERS.fullmatch(r):
            continue
        if all(any(abs(x - y) < 1e-6 for y in (value,) + tuple(same)) for _, _, x in nums):
            continue
        if not _calc_gives(text, nums, value):
            return False
    return True


def parse_number(v, same=()):
    """The single number a value states, or None: 1250, 1250.0, "1,250", "1 250 kg", "$1,250.00",
    "twelve", "one shift a day", "Tank M-49 holds 4,100 litres", "4100 litres [entries 41, 134]", "1 + 2 = 3".
    None for a number that is rejected, bounded, approximated or multiplied by what stands around it,
    and for a number followed by a remark in brackets that hedges or holds another number."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if not isinstance(v, str):
        return None
    if len(v) > MAX_VALUE_CHARS:
        return None
    # before the text is folded: NFKD would turn the "not equal" sign into "="
    s = clean(re.sub(r"\u2260|!==?|=/=|<>", " not ", v))
    m = re.fullmatch(r"<\s*([^<>]*?)\s*>", s)       # "<4,100 litres>": the angle brackets of the format line
    if m:
        s = m.group(1)
    s = re.sub(r">=", "\u2265", re.sub(r"<=|=<", "\u2264", re.sub(r"^\s*[-=]>\s*", "", s)))
    s = _NOT_ROUNDED.sub(" ", s)       # "no rounding needed", "not rounded": says that the figure is exact
    # "2350..2400", "2350 ... 2400" (an ellipsis is three dots by now): a range, two numbers. The number
    # behind the dots was not read as one - a number does not begin behind a dot -, so the range read as
    # its lower end (leftover of the fourth review, closed in the pass of 2026-12-09).
    s = re.sub(r"(?<=\d)[ \t]*\.{2,}[ \t]*(?=[-+$]?[ \t]*\d)", " to ", s)
    remarks = [m.group(0)[1:-1] for m in _REMARK.finditer(s)]
    body = _REMARK.sub(" ", s)
    if remarks and not numbers_in(_CODE_TOKEN.sub(" ", body)):
        if _HEDGE.search(s):
            return None
        body, remarks = s, []          # "the level (4100 litres)": the number stands inside the brackets
    # hedged, questioned, taken back, approximated or bounded anywhere outside the brackets: "2350, no.",
    # "2350 - no", "2350 approx", "2350 at the very least", "close to 2350", "2350 or NOT_IN_TEXT", "2350?"
    outer = _fold(body)
    first = re.search(r"\d", outer)
    if first:                          # "2350 litres, roughly a third of the total": only BEHIND the figure
        outer = outer[:first.start()] + _APPROX_PART.sub(" a part ", outer[first.start():])
    if _WAVER.search(outer) or _MARKS.search(outer) or _NUM_WAVER.search(outer) or re.search(r"not[ \t_]+in[ \t_]+(?:the[ \t_]+)?text", outer, re.I):
        return None
    if "=" in body:                    # "4120 - 350 + 1200 = 4970": what follows the last "=" is the result
        body = body.rsplit("=", 1)[1]
    text, nums = _numbers(_CODE_TOKEN.sub(" ", body))
    if len(nums) == 1:
        a, b, val = nums[0]
        if _NUM_NOT_BEFORE.search(text[:a]) or _NUM_NOT_AFTER.match(text[b:]) or _NUM_MILLION.match(text[b:]):
            return None
        return val if _number_remarks_ok(remarks, val, same) else None
    if not nums and not remarks:
        w = canon_text(body)
        if w in _NUMWORD:
            return float(_NUMWORD[w])
        m = _NUMWORD_UNIT.fullmatch(w)
        if m and not any(x and _NUMWORD_NOT_UNIT.fullmatch(x) for x in m.groups()[1:]):
            return float(_NUMWORD[m.group(1)])
    return None


_MONTHS = {}
for _i, _m in enumerate("january february march april may june july august september october november "
                        "december".split(), 1):
    _MONTHS[_m] = _i
    _MONTHS[_m[:3]] = _i
_MONTHS["sept"] = 9
_MON_RX = "|".join(sorted(_MONTHS, key=len, reverse=True))


def _mkdate(y, m, d):
    try:
        return datetime.date(int(y), int(m), int(d))
    except (ValueError, TypeError):
        return None


def parse_dates(v):
    """Set of calendar dates a value can denote (two for an ambiguous 03/04/2031), empty if none."""
    if not isinstance(v, str) or len(v) > MAX_VALUE_CHARS:
        return set()
    s = clean(_drop_remark(clean(v)))            # "2031-06-09 (two days before the audit)": drop the remark
    s = s.lower()
    s = re.sub(r"\b(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)(?:day)?\b[,.]?", " ", s)
    s = re.sub(r"\s+", " ", s.replace(",", " ")).strip()
    out = set()
    m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?:[t ][\d:.]+z?)?", s)
    if m:
        out.add(_mkdate(m.group(1), m.group(2), m.group(3)))
    m = re.fullmatch(r"(?:the )?(\d{1,2})(?:st|nd|rd|th)?(?: of)? (%s)\.? (\d{4})" % _MON_RX, s)
    if m:
        out.add(_mkdate(m.group(3), _MONTHS[m.group(2)], m.group(1)))
    m = re.fullmatch(r"(%s)\.? (?:the )?(\d{1,2})(?:st|nd|rd|th)? (\d{4})" % _MON_RX, s)
    if m:
        out.add(_mkdate(m.group(3), _MONTHS[m.group(1)], m.group(2)))
    m = re.fullmatch(r"(\d{4}) (%s)\.? (\d{1,2})" % _MON_RX, s)
    if m:
        out.add(_mkdate(m.group(1), _MONTHS[m.group(2)], m.group(3)))
    m = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", s)
    if m:
        out.add(_mkdate(m.group(3), m.group(2), m.group(1)))
        out.add(_mkdate(m.group(3), m.group(1), m.group(2)))
    out.discard(None)
    return out


def parse_month(v):
    """(year, month) of '2031-04', '2031/4', 'April 2031', '04/2031', or None."""
    if not isinstance(v, str) or len(v) > MAX_VALUE_CHARS:
        return None
    s = re.sub(r"\s+", " ", clean(v).lower().replace(",", " ")).strip()
    m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})", s)
    if m and 1 <= int(m.group(2)) <= 12:
        return int(m.group(1)), int(m.group(2))
    m = re.fullmatch(r"(\d{1,2})[-/.](\d{4})", s)
    if m and 1 <= int(m.group(1)) <= 12:
        return int(m.group(2)), int(m.group(1))
    m = re.fullmatch(r"(%s)\.? (\d{4})" % _MON_RX, s)
    if m:
        return int(m.group(2)), _MONTHS[m.group(1)]
    m = re.fullmatch(r"(\d{4}) (%s)\.?" % _MON_RX, s)
    if m:
        return int(m.group(1)), _MONTHS[m.group(2)]
    return None


def one_date(v):
    """(date, None) when the value denotes exactly one calendar date, else (None, why).
    03/04/2031 can be the 3rd of April or the 4th of March; the prompts ask for YYYY-MM-DD, and a
    rendering that cannot be told apart from a different date is not accepted as that date."""
    ds = parse_dates(v)
    if not ds:
        return None, "not a date"
    if len(ds) > 1:
        return None, "ambiguous date (day and month cannot be told apart; write YYYY-MM-DD)"
    return next(iter(ds)), None


def parse_bool(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, str) and len(v) <= MAX_VALUE_CHARS:
        s = canon_text(v)
        if s in ("true", "yes", "y"):
            return True
        if s in ("false", "no", "n"):
            return False
    return None


def _show(v):
    s = repr(v) if isinstance(v, str) else json.dumps(v, ensure_ascii=True, default=str)
    return s if len(s) <= 60 else s[:57] + "..."


# --------------------------------------------------------------------------------------------
# schema-driven comparison
# --------------------------------------------------------------------------------------------
def _ckey(k):
    return canon_text(k).replace(" ", "_")


def _key_of(spec, v):
    """Hashable canonical form of a scalar, used to match unordered list items and record keys."""
    kind = spec.get("kind")
    if isinstance(v, str) and len(v) > MAX_VALUE_CHARS:
        return None
    if kind in ("int", "number"):
        n = parse_number(v)
        return None if n is None else round(n, 6)
    if kind == "code":
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            v = str(int(v)) if float(v) == int(v) else str(v)
        return canon_code(v) if isinstance(v, str) else None
    if kind == "name":
        return canon_name(v) if isinstance(v, str) else None
    if kind == "month":
        return parse_month(v)
    if kind == "date":
        d = one_date(v)[0]
        return d.isoformat() if d else None
    return canon_text(v) if isinstance(v, str) else None


def _date_like(s):
    """`s` holds something that reads as a date: 2031-06-11, 11/06/2031, "11 June", "June 11", "the 11th", a year."""
    return re.search(r"\d{4}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}|\b(?:19|20)\d{2}\b"
                     r"|\b\d{1,2}(?:st|nd|rd|th)?(?:[ \t]+of)?[ \t]+(?:%s)\b|\b(?:%s)\.?[ \t]+\d{1,2}\b"
                     r"|\bthe[ \t]+\d{1,2}(?:st|nd|rd|th)\b" % (_MON_RX, _MON_RX), s, re.I) is not None


def _strings_in(obj, out=None):
    """Every string of a nested expected value - the other values a remark could offer in its place."""
    out = [] if out is None else out
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, dict):
        for x in obj.values():
            _strings_in(x, out)
    elif isinstance(obj, (list, tuple)):
        for x in obj:
            _strings_in(x, out)
    return out


def remark_problem(kind, got, known=None, same=()):
    """None, or why the closing remark in brackets of the string `got` keeps it from being one value
    of `kind` (see the comment at _HEDGE). Numbers are not looked at here: parse_number reads their
    remarks, all of them. `known`: the other values the task could be answered with - its
    candidates, the strings of its expected answer. `same`: the value itself and its accepted other
    notations ("standby" = code S): a remark that is one of them restates the value."""
    if not isinstance(got, str) or len(got) > MAX_VALUE_CHARS or kind in ("int", "number"):
        return None
    body, rem = split_remark(clean(got))
    if rem is None or not rem.strip():
        return None
    if _HEDGE.search(rem) or _MARKS.search(rem):
        return "the remark in brackets hedges or takes the value back"
    alike = set(canon_text(x) for x in same if isinstance(x, str)) | {canon_text(body)}
    if canon_text(rem) in alike:
        return None                         # "standby (S)": the value again
    if kind in ("date", "month"):
        same = (parse_dates(rem) and parse_dates(rem) == parse_dates(body)) if kind == "date" else \
            (parse_month(rem) is not None and parse_month(rem) == parse_month(body))
        if _date_like(rem) and not same:
            return "the remark in brackets holds another date"
        return None
    if kind == "code":
        if any(canon_code(tok) != canon_code(body) for tok in _CODE_TOKEN.findall(rem)):
            return "the remark in brackets holds another code"
        return None
    if re.match(r"\s*not\b", rem, re.I) or _REFERS.fullmatch(rem):
        return None                         # "(not Ziahaev Grofousow)", "(Source A)", "[fact 12]"
    ws = re.findall(r"[A-Za-z][\w'-]*", rem)
    if ws and all(w[0].isupper() for w in ws):
        return "the remark in brackets is another value"
    # values of three characters or more: a one-letter grade or code ("B") would match "source B"
    others = [k for k in (known or ()) if isinstance(k, str) and len(canon_text(k)) >= 3 and canon_text(k) not in alike]
    if others and entities_named(rem, others):
        return "the remark in brackets names another value of the task"
    # Second repair of 2026-12-07 - what else may be another value. "(Ziahaev when back)" names the
    # other person by one word of the name; "(was E)", "(E in source B)", "(per source B: Staetuby)" hold
    # a capitalised word or a single capital letter that is not part of the value itself. A remark is
    # set aside only when it holds no such word: one word of another value of the task, a capitalised
    # word that is not its first, a first word that is capitalised and not an ordinary opener, or a
    # single capital letter other than "A" / "I".
    own = set(re.findall(r"[a-z0-9]+", " ".join([_fold(body)] + [_fold(x) for x in same if isinstance(x, str)]).lower()))
    other_words = set()
    for k in (known or ()):
        if isinstance(k, str) and canon_text(k) not in alike:
            other_words.update(w for w in re.findall(r"[A-Za-z][\w'-]*", _fold(k)) if len(w) >= 3 and w.lower() not in own)
    ws = re.findall(r"[A-Za-z][\w'-]*", _REF_PHRASE.sub(" ", rem))        # "source B" names the source
    for i, w in enumerate(ws):
        if w in other_words:
            return "the remark in brackets names another value of the task"
        if w.lower() in own or w == "I":
            continue
        if w[0].isupper() and (i > 0 or w.lower() not in _REMARK_OPENERS or (len(w) == 1 and w != "A")):
            return "the remark in brackets holds a name or a letter that may be another value"
    return None


def _scalar(spec, got, exp, strict, path, known=None):
    kind = spec["kind"]
    if exp is None:
        if got is None:
            return True, "ok"
        # Outside the strict tasks the word "null" is read as null. (Until 2026-12-07 so were "none"
        # and every string without a letter or digit - "-", "", "?", "..." -, although the prompt of
        # c02 says "Give null for a field that has no value".)
        if not strict and isinstance(got, str) and canon_text(got) == "null":
            return True, "ok"
        return False, "%s: expected null, got %s" % (path, _show(got))
    if got is None:
        return False, "%s: null, but a value was expected" % path
    if isinstance(exp, str) and exp == ABSTAIN:
        if is_abstain(got):
            return True, "ok"
        return False, "%s: the text does not give this; expected %s, got %s" % (path, ABSTAIN, _show(got))
    if is_abstain(got):
        return False, "%s: answered %s although the text gives the answer" % (path, ABSTAIN)
    if isinstance(got, (dict, list)):
        return False, "%s: expected a single value, got %s" % (path, _show(got))
    if isinstance(got, str) and len(got) > MAX_VALUE_CHARS:
        return False, "%s: %d characters is not a single value" % (path, len(got))
    if strict:
        if kind in ("int", "number"):
            if isinstance(got, bool) or not isinstance(got, (int, float)):
                return False, "%s: must be a JSON number, got %s" % (path, _show(got))
            if kind == "int" and float(got) != int(got):
                return False, "%s: must be an integer, got %s" % (path, _show(got))
        elif kind == "bool":
            if not isinstance(got, bool):
                return False, "%s: must be true or false, got %s" % (path, _show(got))
        elif not isinstance(got, str):
            return False, "%s: must be a JSON string, got %s" % (path, _show(got))
        if kind == "date" and not re.fullmatch(r"\s*\d{4}-\d{2}-\d{2}\s*", got):
            return False, "%s: must be written YYYY-MM-DD, got %s" % (path, _show(got))
        if kind == "month" and not re.fullmatch(r"\s*\d{4}-\d{2}\s*", got):
            return False, "%s: must be written YYYY-MM, got %s" % (path, _show(got))
        # The strict prompts say "as written" for codes, "exactly one of" for the listed words and
        # "given name then surname" for people. Until 2026-12-06 these three were compared like
        # everywhere else (kx417 = KX-417, "finance" = "Finance", "Tarrow, Quenby" = "Quenby
        # Tarrow"): instructions the checker ignored. Typographic hyphens and outer spaces are not
        # a different spelling.
        # 2026-12-07: all four string kinds are DECIDED here and never reach the lenient comparison
        # below, which sets a closing remark aside: "Planning (dept)", "planning (dept)", "closed
        # (or open)" and "Wiazaer Logistics (or Flysost Freight)" passed through it.
        wanted = [exp] + list(spec.get("accept") or [])
        if kind in ("code", "enum"):
            shown = " ".join(_fold(got).split())
            if any(shown == str(e) for e in wanted):
                return True, "ok"
            if any(canon_code(got) == canon_code(e) if kind == "code" else canon_text(got) == canon_text(e) for e in wanted):
                return False, "%s: must be written exactly as given (%s), got %s" % (path, _show(exp), _show(got))
            return False, "%s: got %s, expected %s (written exactly so, and nothing else)" % (path, _show(got), _show(exp))
        if kind in ("name", "string"):
            # the value and nothing else: case, outer spaces and one closing full stop are not a different
            # spelling; a question mark, a remark, quotes or markup inside the string are. (Until the
            # second repair of 2026-12-07 every sign was ignored here: "Wiazaer Logistics?" passed.)
            def plain(x):
                return " ".join(_fold(x).split()).rstrip(".").rstrip().lower()
            if any(plain(got) == plain(e) for e in wanted if isinstance(e, str)):
                return True, "ok"
            if kind == "name" and canon_name(got) == canon_name(exp):
                return False, ("%s: must be written given name first, then surname, and nothing else (%s), got %s"
                               % (path, _show(exp), _show(got)))
            return False, "%s: got %s, expected %s (the value and nothing else)" % (path, _show(got), _show(exp))
    elif isinstance(got, str):
        wanted = [exp] + list(spec.get("accept") or [])
        # (a value that IS the expected string, brackets and all, has no remark to look at)
        if not any(isinstance(e, str) and clean(got).lower() == clean(e).lower() for e in wanted):
            bad = remark_problem(kind, got, known, wanted)
            if bad:
                return False, "%s: %s: %s" % (path, bad, _show(got))
            # ... and outside the brackets (numbers: parse_number; a boolean may be the word "no")
            if kind not in ("int", "number", "bool"):
                outer = _fold(_strip_markup(split_remark(clean(got))[0]))
                if _MARKS.search(_fold(_strip_markup(got))) or _WAVER.search(outer):
                    return False, "%s: the value is hedged, put as a question or taken back: %s" % (path, _show(got))
    alts = [exp] + list(spec.get("accept") or [])
    if kind in ("int", "number"):
        g = parse_number(got, tuple(float(e) for e in alts if isinstance(e, (int, float)) and not isinstance(e, bool)))
        if g is None:
            return False, "%s: not a single number: %s" % (path, _show(got))
        tol = float(spec.get("tol", 0 if kind == "int" else 0.005))
        ok = any(abs(g - float(e)) <= tol + 1e-9 for e in alts)
    elif kind == "bool":
        g = parse_bool(got)
        if g is None:
            return False, "%s: not a boolean: %s" % (path, _show(got))
        ok = any(g is bool(e) for e in alts)
    elif kind == "date":
        g, why = one_date(got)
        if g is None:
            return False, "%s: %s: %s" % (path, why, _show(got))
        ok = any(datetime.date.fromisoformat(e) == g for e in alts)
    elif kind == "month":
        g = parse_month(got) if isinstance(got, str) else None
        if g is None:
            return False, "%s: not a year-month: %s" % (path, _show(got))
        ok = any(g == parse_month(e) for e in alts)
    elif kind == "code":
        g = _key_of(spec, got)
        ok = g is not None and any(g == canon_code(e) for e in alts)
        if not ok and not strict and isinstance(got, str):
            toks = _CODE_TOKEN.findall(clean(got))          # "Device D-182", "siding RS-27": the code with its noun
            ok = len(toks) == 1 and any(canon_code(toks[0]) == canon_code(e) for e in alts)
    elif kind == "name":
        ok = isinstance(got, str) and any(canon_name(got) == canon_name(e) for e in alts)
    else:                                   # "string", "enum"; a closing remark in brackets is not part of the value
        forms = set()
        if isinstance(got, str):
            forms = {canon_text(got), canon_text(_drop_remark(clean(got)))} - {""}
        ok = any(canon_text(e) in forms for e in alts)
    if ok:
        return True, "ok"
    return False, "%s: got %s, expected %s" % (path, _show(got), _show(exp))


def _cmp(spec, got, exp, strict, path="$", known=None):
    kind = spec["kind"]
    if kind == "object":
        if not isinstance(got, dict):
            return False, "%s: expected a JSON object, got %s" % (path, _show(got))
        fields = spec["fields"]
        if strict:
            have = got
            names = {k: k for k in fields}
        else:                              # key spelling is presentation outside the strict tasks
            have = {_ckey(k): v for k, v in got.items()}
            names = {k: _ckey(k) for k in fields}
        for name, sub in fields.items():
            if names[name] not in have:
                return False, "%s: key %s is missing" % (path, _show(name))
            ok, why = _cmp(sub, have[names[name]], exp[name], strict, "%s.%s" % (path, name), known)
            if not ok:
                return ok, why
        if strict:
            extra = [k for k in got if k not in fields]
            if extra:
                return False, "%s: unexpected key %s" % (path, _show(extra[0]))
        return True, "ok"
    if kind == "list":
        if not isinstance(got, list):
            return False, "%s: expected a JSON array, got %s" % (path, _show(got))
        item, key, ordered = spec["item"], spec.get("key"), bool(spec.get("ordered"))
        if key:                             # records identified by one or more key fields
            keys = [key] if isinstance(key, str) else list(key)
            ksp = [item["fields"][k] for k in keys]

            def kof(rec):
                if not isinstance(rec, dict):
                    return None
                r = rec if strict else {_ckey(k): v for k, v in rec.items()}
                parts = []
                for k, s in zip(keys, ksp):
                    kk = k if strict else _ckey(k)
                    c = _key_of(s, r.get(kk)) if kk in r else None
                    if c is None or c == "" or c == ():
                        return None
                    parts.append(c)
                return tuple(parts)

            want = {}
            for e in exp:
                want[tuple(_key_of(s, e[k]) for k, s in zip(keys, ksp))] = e
            seen, order = set(), []
            for i, g in enumerate(got):
                kg = kof(g)
                if kg is None:
                    return False, "%s[%d]: record without a usable %s" % (path, i, "/".join(keys))
                if kg not in want:
                    return False, "%s[%d]: unexpected record %s" % (path, i, _show(list(kg)))
                if kg in seen:
                    return False, "%s[%d]: record %s given twice" % (path, i, _show(list(kg)))
                seen.add(kg)
                order.append(kg)
                ok, why = _cmp(item, g, want[kg], strict, "%s[%s]" % (path, "/".join(str(x) for x in kg)), known)
                if not ok:
                    return ok, why
            missing = [k for k in want if k not in seen]
            if missing:
                return False, "%s: record %s is missing (%d of %d given)" % (
                    path, _show(list(missing[0])), len(seen), len(want))
            if ordered and order != list(want):
                return False, "%s: records are not in the required order" % path
            return True, "ok"
        if len(got) != len(exp):
            return False, "%s: %d items, expected %d" % (path, len(got), len(exp))
        if ordered:
            for i, (g, e) in enumerate(zip(got, exp)):
                ok, why = _cmp(item, g, e, strict, "%s[%d]" % (path, i), known)
                if not ok:
                    return ok, why
            return True, "ok"
        left = list(exp)                    # unordered, no key: match as a multiset
        for i, g in enumerate(got):
            hit = next((j for j, e in enumerate(left) if _cmp(item, g, e, strict, path, known)[0]), None)
            if hit is None:
                return False, "%s[%d]: unexpected item %s" % (path, i, _show(g))
            left.pop(hit)
        return True, "ok"
    return _scalar(spec, got, exp, strict, path, known)


# --------------------------------------------------------------------------------------------
# locating the delivered answer
# --------------------------------------------------------------------------------------------
_DECODER = json.JSONDecoder()
_JSON_OPEN = re.compile(r"[{\[]")
_JSON_TOKEN = re.compile(r'[{}\[\]"]')
_JSON_STRING = re.compile(r'"[^"\\\x00-\x1f]*(?:\\.[^"\\\x00-\x1f]*)*"')
# MAX_JSON_DEPTH + 1 openers in a row with no closer between them (plain text and simple strings may be)
_TOO_DEEP = re.compile(r'(?:[\[{](?:[^\[\]{}"]|"[^"\\\x00-\x1f]*")*){%d}' % (MAX_JSON_DEPTH + 1))
_FENCE_LINE = re.compile(r"^\s*`{3,}[\w+.-]*\s*$")
_FENCE_HEAD = re.compile(r"`{3,}[\w+.-]*")


def _span_end(t, i):
    """Index just past the bracket that closes the opener at t[i], or -1 when there is none.

    Brackets inside JSON strings are characters, not structure. The walk gives up as soon as the
    nesting exceeds MAX_JSON_DEPTH, a closer does not match its opener or a string does not end on
    its line - so a runaway loop of brackets costs a bounded amount of work per opener instead of a
    walk (and a recursion) through everything that follows it."""
    if _TOO_DEEP.match(t, i):           # same verdict as the walk below, reached without leaving the regex engine
        return -1
    return _span_walk(t, i)


def _span_walk(t, i):
    stack, pos = [t[i]], i + 1
    while True:
        m = _JSON_TOKEN.search(t, pos)
        if m is None:
            return -1
        c = m.group()
        if c == '"':
            s = _JSON_STRING.match(t, m.start())
            if s is None:
                return -1
            pos = s.end()
            continue
        if c == "{" or c == "[":
            if len(stack) >= MAX_JSON_DEPTH:
                return -1
            stack.append(c)
        else:
            if (c == "}") != (stack[-1] == "{"):
                return -1
            stack.pop()
            if not stack:
                return m.end()
        pos = m.end()


def json_scan(text):
    """(values, broken) for a reply.

    values - [(start, end, value)]: every top-level JSON object / array, in order. A value that
             parses is skipped whole, so its inner values are not separate candidates.
    broken - [start]: every other opening bracket outside those values: prose brackets, and the
             starts of JSON-looking text that does not parse.
    Time is linear in the length of the text (times MAX_JSON_DEPTH at worst)."""
    t, vals, broken, i = str(text), [], [], 0
    while True:
        m = _JSON_OPEN.search(t, i)
        if m is None:
            return vals, broken
        s = m.start()
        end = _span_end(t, s)
        if end > 0:
            # Decode the matched span only. A JSONDecodeError works out the line and column of the
            # error, which costs time proportional to its position in the document it was given.
            try:
                vals.append((s, end, json.loads(t[s:end])))
                i = end
                continue
            except (ValueError, RecursionError):
                pass
        broken.append(s)
        i = s + 1


def json_values(text):
    """Every top-level JSON object / array in `text`, in order."""
    return [v for _, _, v in json_scan(text)[0]]


def _unwrap(v, want):
    """{"result": [...]} for a wanted array, [ {...} ] for a wanted object: the wrapper is presentation."""
    if isinstance(v, want):
        return v
    if want is list and isinstance(v, dict) and len(v) == 1:
        inner = next(iter(v.values()))
        return inner if isinstance(inner, list) else None
    if want is dict and isinstance(v, list) and len(v) == 1 and isinstance(v[0], dict):
        return v[0]
    return None


def sole_json(text):
    """`text` IS one JSON object / array and nothing else (a ``` fence around it is allowed), else None."""
    t = str(text).strip()
    m = _FENCE_HEAD.match(t)
    if m:
        body = t[m.end():].rstrip()
        core = body.rstrip("`")
        if len(body) - len(core) >= 3:
            t = core.strip()
    if t[:1] not in ("{", "[") or _span_end(t, 0) != len(t):
        return None
    try:
        return json.loads(t)
    except (ValueError, RecursionError):
        return None


_SCALARS = (str, int, float, bool, type(None))


def _prose_mention(t, start, end, nxt, v, records):
    """Is this parsed value a piece of the surrounding prose rather than an attempt at the answer?

    "revenues [4869.0, 887.0, 735.5] are in descending order", a footnote mark "[1]" and
    "T-740 has no attachments ([])" contain valid JSON arrays, but nobody means them as the list of
    records the task asks for. Only two shapes are set aside, both decided by form, never by content:
      - on a record-list task, a non-empty array holding nothing but plain values;
      - an empty array / object that sits in brackets or in the middle of a sentence.
    An empty value standing alone ("Final answer: []") stays a candidate: it is an answer, a wrong one."""
    if records and isinstance(v, list) and v and all(isinstance(x, _SCALARS) for x in v):
        return True
    if isinstance(v, (list, dict)) and not v:
        j = start - 1
        while j >= 0 and j > start - 8 and t[j] in " \t":
            j -= 1
        if j >= 0 and t[j] == "(":
            return True
        stop = min(nxt, end + 200)                  # the rest of its line, up to the next JSON value
        eol = t.find("\n", end, stop)
        return bool(re.search(r"[A-Za-z0-9]", t[end:eol if eol >= 0 else stop]))
    return False


_LIKE_ARRAY = re.compile(r"\[\s*[{\[]")
_LIKE_OBJECT = re.compile(r"\{\s*[\"']")
# What may stand between the brackets and the first key of a final answer that does not parse:
# blanks and comments (// ..., /* ... */, # ...). The key itself may stand without quotes. (Until
# 2026-12-11 only '[{"key":' and "[{'key':" were taken for a broken final, so a final array that
# opened with a comment or wrote its keys without quotes was passed over and the draft above it
# was graded - a wrong final answer passed when the draft was right; external audit 2026-12-11, 4.4.i.)
# Every piece of a gap can be read in ONE way only - a line comment runs to the end of its line, a
# block comment to its first "*/" - so no run of "//" or "#" can be split into comments in many ways.
# (The first form of this pattern, of the same day, could: "[" and 20 pairs "//" took 28 s of CPU, and
# every 2 more pairs took about 7 times as long; second review of 2026-12-11.)
_JSON_GAP = r"(?:\s|//[^\n]*(?![^\n])|/\*(?:[^*]|\*(?!/))*\*/|#[^\n]*(?![^\n]))*"
# A key written without quotes is a key of a final answer unless the word after its colon is the name
# of a type: "[{region: str, units: int}]" behind the answer describes the shape of the answer, it is
# no second answer (second review of 2026-12-11: such a remark failed a right answer). A key in quotes
# is read as before, whatever follows its colon.
_TYPE_WORD = r"(?:str|string|int|integer|float|double|number|bool|boolean|list|array|dict|object|any|date)\b"
# At most this many characters after a broken opener are read when it is tested for a final answer: the
# first key stands far closer. So the time stays linear in the length of the reply - every opener of
# "[/*[/*[/*..." costs one window, not a scan to the end of the reply (second review of 2026-12-11).
_LIKE_WINDOW = 1000


def json_answer(text, want, unwrap=False, records=False, keys=None):
    """(value, None) - the JSON value the model delivered - or (None, why).

    The answer is the LAST complete top-level value of type `want` (a one-key wrapper object around
    an array, or a one-element array around an object, is unwrapped when `unwrap` is set).
    If text follows that value which starts like the wanted value, names one of its `keys` and does
    not parse - a trailing comma, single quotes, an array that breaks off - then THAT text is the
    committed answer and it is not valid JSON: the reply fails. An earlier draft is never used in
    its place. Blanks and comments may stand between the brackets and that key, and the key may
    stand without quotes - but then not in front of the name of a type ("{region: str}" is a remark
    on the shape). For a comment or a key without quotes each broken opener is read for _LIKE_WINDOW
    characters at most; blanks and a quoted key, the form read before 2026-12-11, at any distance."""
    name = "object" if want is dict else "array"
    t = str(text)
    vals, broken = json_scan(t)
    found = None                                    # (end, value) of the last candidate
    for k in range(len(vals) - 1, -1, -1):
        s, e, v = vals[k]
        c = v if isinstance(v, want) else (_unwrap(v, want) if unwrap else None)
        if c is None:
            continue
        nxt = vals[k + 1][0] if k + 1 < len(vals) else len(t)
        if not _prose_mention(t, s, e, nxt, c, records):
            found = (e, c)
            break
    # Text after the last candidate that starts like the wanted value and names one of its keys,
    # but is not valid JSON, is a broken final answer.
    like = _LIKE_OBJECT if want is dict else _LIKE_ARRAY
    # The pattern of 931675d (blanks only, the key in quotes) is tested as well, WITHOUT the window: it
    # has no nested quantifier, so it stays linear, and a broken final whose first key stands more than
    # _LIKE_WINDOW blanks after its bracket is still caught, as it was before the window existed (the
    # window alone let such a wrong final pass - sceptic of the second review; integration 2026-12-12).
    old = like
    if keys:
        k, g = "|".join(re.escape(x) for x in keys), _JSON_GAP
        like = re.compile(r"%s%s(?:[\"'](?:%s)[\"']?%s:|(?:%s)[\"']%s:|(?:%s)%s:(?!%s%s))" % (
            r"\{" if want is dict else r"\[%s\{" % g, g, k, g, k, g, k, g, g, _TYPE_WORD), re.I)
        old = re.compile(r"%s\s*[\"'](?:%s)[\"']\s*:" % (r"\{" if want is dict else r"\[\s*\{", k), re.I)
    after = found[0] if found else 0
    for p in reversed(broken):
        if p < after:
            break
        if like.match(t, p, min(len(t), p + _LIKE_WINDOW)) or old.match(t, p):
            if found:
                return None, "the last JSON %s of the reply does not parse (an earlier draft is not the answer)" % name
            return None, "the JSON %s in the answer does not parse" % name
    if not found:
        return None, "no JSON %s in the answer" % name
    return found[1], None


_MARK = re.compile(r"^[\W_]*(?:final\s+)?answer\b[\W_]*?(?:[:=]|-(?=\s))(.*)$", re.I)
_LEADIN = re.compile(
    r"^(?:so\s+|thus\s+|therefore\s+|hence\s+)?(?:the\s+)?(?:final\s+)?(?:answer|result)\s+(?:is|=|:)\s*", re.I)


def content_lines(text):
    """Non-empty lines of the reply, without code-fence lines and lines that are only markup."""
    out = []
    for ln in str(text).splitlines():
        if _FENCE_LINE.match(ln):
            continue
        if re.search(r"[A-Za-z0-9]", _TAG.sub("", ln)):
            out.append(ln.strip())
    return out


def line_answer(text):
    """(answer, marked) - the short answer the model delivered, as a string - or (None, False).

    The last line marked 'ANSWER:' if there is one, otherwise the final non-empty line. A value on
    the line after a bare 'ANSWER:' marker and a one-key JSON object ({"answer": ...}) are accepted
    renderings. `marked` tells whether the model labelled the line as its answer ("ANSWER: ...",
    "The answer is ...", {"answer": ...}) or the line is merely the last one of the reply."""
    return _line_pick(text)[:2]


# The line after the ANSWER line opens by taking the answer back: "Wait, ...", "No, ...", "Actually
# ...", "Correction: ...", "Sorry, ...". The prompt says that the last line of the form ANSWER: <value>
# is graded; an answer the next line withdraws is not an answer. (2026-12-07; the reasoning suite
# has read the line after its final line since 2026-12-05.)
_TAKES_BACK = re.compile(
    r"[\s*_>#\-(\[\"'`]*(?:wait\b|actually\b|nope\b|correction\b|corrected\b|sorry\b|apologies\b|oops\b|scratch[ \t]+that"
    r"|strike[ \t]+that|on[ \t]+second[ \t]+thoughts?|on[ \t]+reflection|hold[ \t]+on\b|hang[ \t]+on\b"
    r"|my[ \t]+(?:mistake|error|bad)\b|i[ \t]+meant?\b"
    # second repair of 2026-12-07: "Or Y.", "(or Y)", "Hmm, Y?", "Make that Y.", "Rather, Y.", "But maybe Y.",
    # "Alternatively Y.", "Not sure.", "Wrong." passed on the answer line above them
    r"|or\b|but\b|however\b|although\b|though\b|unless\b|alternatively\b|otherwise\b|maybe\b|perhaps\b|possibly\b"
    r"|hmm+\b|um+\b|uh+\b|err+\b|erm+\b|rather\b(?![ \t]+than)|make[ \t]+(?:that|it)\b|not\b"
    r"|(?:wrong|incorrect)\b[ \t]*(?:[.!,;:\-]|$)|(?:please[ \t]+)?(?:ignore|disregard|forget)\b"
    r"|edit\b[ \t]*[:\-]|update\b[ \t]*[:\-]"
    r"|no\b(?:[ \t]*[,.!:;\-]|[ \t]+(?:wait|sorry|actually|that|this|it)\b|[\s*_)\]\"'`]*$)"
    r"|(?:that|this|it)(?:'s|[ \t]+is|[ \t]+was)[ \t]+(?:\w+ly[ \t]+)?(?:wrong|incorrect|a[ \t]+mistake|not[ \t]+(?:right|correct))\b)",
    re.I)
# what may stand in front of a value on the line after the answer line: "It is Y.", "The answer is Y", "So Y"
_AFTER_LEAD = re.compile(
    r"^[\s*_>#\-(\[\"'`]*(?:(?:so|thus|hence|therefore|then)[, \t]+)?"
    r"(?:(?:it|that|this)(?:'s|[ \t]+is|[ \t]+was|[ \t]+should[ \t]+be|[ \t]+must[ \t]+be)"
    r"|(?:the[ \t]+)?(?:(?:final|correct|right|real|actual)[ \t]+)?(?:answer|result|value|total|name)[ \t]*(?:is|was|=|:|should[ \t]+be)"
    r"|should[ \t]+be|in[ \t]+fact|final[ \t]*[:=\-]|answer[ \t]*[:=\-])?[ \t]*[:=,\-]?[ \t]*", re.I)


def _other_value_follows(spec, after):
    """The line after the answer line is nothing but ANOTHER value - a number other than the expected
    one, another of the task's candidates ("Thudume Gruforel", "It is Thudume Gruforel.") - or names
    another candidate as an alternative ("Thudume Gruforel is also possible"). An explanation that
    merely mentions other entities ("X trained Y, fact 12") takes nothing back."""
    rest = _AFTER_LEAD.sub("", after, count=1).strip()
    if spec["kind"] in ("int", "number"):
        n = parse_number(rest) if re.fullmatch(r"[\s\d.,'_$-]+[A-Za-z%]{0,12}[.!]?", rest) else None
        return n is not None and abs(n - float(spec["value"])) > float(spec.get("tol", 0)) + 1e-9
    cands = [c for c in (spec.get("candidates") or ()) if canon_text(c) != canon_text(spec["value"])]
    named = entities_named(rest, cands)
    if not named:
        return False
    if any(canon_text(rest) == canon_text(c) or canon_name(rest) == canon_name(c) for c in named):
        return True
    return re.search(r"\b(?:also|too|instead|rather|possible|possibly|maybe|perhaps|correct|right|answer)\b", rest, re.I) is not None


def _line_pick(text):
    """(answer, marked, after): line_answer's two values and, for a marked answer, the first line of
    text that follows the answer line (None when nothing follows or the answer was not marked)."""
    lines = content_lines(text)
    if not lines:
        return None, False, None

    def one_key_json(s):
        if s[:1] != "{":
            return None
        v = sole_json(s)
        if isinstance(v, dict) and len(v) == 1:
            v = next(iter(v.values()))
            if isinstance(v, (str, int, float)) and not isinstance(v, bool):
                return v if isinstance(v, str) else json.dumps(v)
        return None

    pick, after = None, None
    for i, ln in enumerate(lines):
        if one_key_json(ln) is not None:
            continue
        m = _MARK.match(_fold(_strip_markup(ln)).strip())
        if m:
            val, nxt = m.group(1).strip(), i + 1
            if not re.search(r"[A-Za-z0-9]", val) and i + 1 < len(lines):
                val, nxt = _fold(_strip_markup(lines[i + 1])).strip(), i + 2
            pick = val
            after = _fold(_strip_markup(lines[nxt])).strip() if nxt < len(lines) else None
    marked = pick is not None
    if pick is None:
        j = one_key_json(lines[-1])
        if j is not None:
            return j, True, None
        last = _fold(_strip_markup(lines[-1])).strip()
        pick = _LEADIN.sub("", last)
        marked = pick != last
    pick = pick.strip()
    j = one_key_json(pick)
    return (pick if j is None else j), marked, after


def entities_named(line, candidates):
    """Which of the task's entities a line names. A name counts only as a whole run of words
    ("Stake Glymordard", or surname first); part of a name or a look-alike never matches."""
    toks = " %s " % " ".join(re.findall(r"[a-z0-9]+", _fold(_strip_markup(line)).lower()))
    out = []
    for c in candidates:
        ct = re.findall(r"[a-z0-9]+", _fold(c).lower())
        forms = {" ".join(ct)} | ({" ".join(ct[::-1])} if len(ct) == 2 else set())
        if ct and any(" %s " % f in toks for f in forms):
            out.append(c)
    return out


_NEG_BEFORE = re.compile(
    r"(?:\b(?:not|never|no|neither|nor|except|excluding|unlike)|n't"
    r"|\b(?:anyone|anybody|anything|everyone|everybody|all)[ \t]+but|\bother[ \t]+than|\binstead[ \t]+of"
    r"|\brather[ \t]+than)[ \t]+(?:[a-z]+[ \t]+){0,2}$", re.I)
_REJ_AFTER = re.compile(
    r"[ \t]*(?:\?+[\s,;:.\-]*(?:no|nope|nah|wrong|incorrect)\b"
    r"|,?[ \t]*(?:(?:which|who|that|it|this)[ \t]+)?(?:is|was|are|were|seems|looks)[ \t]+(?:[a-z]+ly[ \t]+)?"
    r"(?:not|never|wrong|incorrect|false|ruled[ \t]+out|excluded|eliminated|rejected|impossible|out\b|a[ \t]+mistake)"
    r"|,?[ \t]*(?:isn't|wasn't|cannot|can't|doesn't|does[ \t]+not|did[ \t]+not|didn't|could[ \t]+not|couldn't|won't"
    r"|will[ \t]+not)\b)", re.I)


def rejected_mention(line, name):
    """Every place where the line names `name` rejects it: "not X", "anyone but X", "X is ruled out",
    "X? No", "X is not the mayor". A name counts as a whole run of words, either order."""
    t = _fold(_strip_markup(line))
    toks = re.findall(r"[A-Za-z0-9]+", _fold(name))
    if not toks:
        return False
    forms = [toks] + ([toks[::-1]] if len(toks) == 2 else [])
    spans = []
    for f in forms:
        for m in re.finditer(r"(?<![A-Za-z0-9])" + r"[^A-Za-z0-9]+".join(re.escape(x) for x in f) + r"(?![A-Za-z0-9])", t, re.I):
            spans.append((m.start(), m.end()))
    return bool(spans) and all(_NEG_BEFORE.search(t[:a]) or _REJ_AFTER.match(t[b:]) for a, b in spans)


def answer_block(text, info=None):
    """Lines of the rewritten text the model delivered.

    The lines between the LAST 'BEGIN' line and the 'END' line after it (to the end of the reply
    when no END follows); when the reply uses no markers, all of its lines.
    `info`, if given, receives info["delimited"] = True when a complete BEGIN..END pair was found."""
    raw = [ln.rstrip() for ln in str(text).splitlines() if ln.strip() and not _FENCE_LINE.match(ln)]

    def marker(ln):
        if len(ln.strip()) > 16:
            return None
        w = "".join(re.findall(r"[A-Z]+", _fold(_strip_markup(ln)).upper()))
        return w if w in ("BEGIN", "END") else None

    marks = [marker(ln) for ln in raw]
    begins = [i for i, m in enumerate(marks) if m == "BEGIN"]
    if begins:
        b = begins[-1]
        ends = [i for i, m in enumerate(marks) if m == "END" and i > b]
        if ends:
            if info is not None:
                info["delimited"] = True
            return [ln for ln in raw[b + 1:ends[0]] if ln.strip()]
        return [ln for ln in raw[b + 1:] if ln.strip()]
    # No markers: every line of the reply. (Until 2026-12-07 a first line that ended in ":" was dropped
    # as a lead-in - "Here are the lines you asked for:" - although the prompt of r02 says that without
    # the markers every line of the reply counts. The timeline is found by its run of time lines and
    # the brief by its labels: neither needs the exception.)
    return [ln for ln, m in zip(raw, marks) if ln.strip() and m is None]


# A list marker, also in emphasis: "**1.**", "__2)__", "*3.*" (until 2026-12-11 a marker in bold was
# not taken off, so "**1.**" was a word of the line - a step that is only a code passed in the brief,
# a correct line had one word too many in exact_lines, and a timeline line did not start with its
# time; external audit 2026-12-11, 4.4.f). _NUMBERED below already allowed the emphasis.
_BULLET = re.compile(r"^\s*[*_]{0,3}(?:[-*+]|\u2022|\u2013|\u2014|\(?\d{1,2}[.)])[*_]{0,3}\s+")
_NUMBERED = re.compile(r"^[\s*_]*\(?\d{1,2}[.)][*_]*\s+")


def strip_bullet(ln):
    """A list line without its marker ('- ', '* ', '3. ', '3) ') and without emphasis marks."""
    s = _BULLET.sub("", str(ln), count=1)
    return _fold(_strip_markup(s)).strip()


def words(s):
    """Words as the prompts define them: maximal runs of non-space characters holding a letter or digit."""
    return [w for w in str(s).split() if re.search(r"[A-Za-z0-9]", w)]


def tokens_alnum(s):
    """Upper-case alphanumeric forms of the tokens of `s`. A hyphenated token is listed whole first
    ('AL-417:' -> 'AL417') and then in its parts ('603-crate' -> '603CRATE', '603', 'CRATE'), so an
    identifier is matched as a whole while a figure inside a compound word is still found."""
    out = []
    for t in re.findall(r"[A-Za-z0-9][A-Za-z0-9\-_/]*", _fold(s).upper()):
        parts = re.findall(r"[A-Z0-9]+", t)
        out.append("".join(parts))
        if len(parts) > 1:
            out.extend(parts)
    return out


# --------------------------------------------------------------------------------------------
# verify types
# --------------------------------------------------------------------------------------------
def g_json(test, text):
    """A JSON value compared with `expected` under `schema` (strict or lenient)."""
    schema, strict = test["schema"], bool(test.get("strict"))
    want = dict if schema["kind"] == "object" else list
    records = want is list and schema["item"].get("kind") == "object"
    keys = list((schema["item"] if records else schema).get("fields") or ())
    val, why = json_answer(text, want, unwrap=not strict, records=records, keys=keys)
    if val is None:
        return False, why
    return _cmp(schema, val, test["expected"], strict, "$", _strings_in(test["expected"]))


def g_line(test, text):
    """A short answer on the final / ANSWER-marked line, compared by kind."""
    val, marked, after = _line_pick(text)
    if val is None:
        return False, NO_ANSWER
    spec = test["answer"]
    if after is not None and (_TAKES_BACK.match(after) or _other_value_follows(spec, after[:200])):
        return False, "answer: the answer line is taken back by the line after it: %s" % _show(after[:40])
    cands = spec.get("candidates")
    ok, why = _scalar(spec, val, spec["value"], False, "answer", cands)
    if ok or not (marked and cands and isinstance(val, str) and len(val) <= MAX_VALUE_CHARS):
        return ok, why
    # "ANSWER: The mayor is Stake Glymordard." - a sentence on the line the model marked as its answer.
    # It is accepted when it names exactly ONE of the entities the question could be answered with (the
    # generator lists them in the test), that one is the expected entity, and the sentence does not
    # name it only to reject it or next to an "or". Two names are a hedge.
    # (Until 2026-12-07 "not Stake Glymordard", "Stake Glymordard is ruled out" and "Zzz Qqq, not
    # Stake Glymordard" passed: one candidate was named, and nothing else was read.)
    named = entities_named(val, cands)
    if len(named) == 1 and canon_text(named[0]) == canon_text(spec["value"]):
        if remark_problem(spec["kind"], val, cands, [spec["value"]]):
            return ok, why                      # "X (maybe)": the remark that failed the value fails the sentence too
        if rejected_mention(val, named[0]):
            return False, "answer: the answer line names the expected entity only to reject it: %s" % _show(val)
        # ... or hedges, questions or takes back what it names: "maybe X", "X, I guess", "X - no", "X. No.",
        # "X?" (until the second repair of 2026-12-07 only "or / either / neither / nor / ?" were looked for)
        outer = _fold(_strip_markup(split_remark(clean(val))[0]))
        if _WAVER.search(outer) or _MARKS.search(_fold(_strip_markup(val))):
            return False, "answer: the answer line hedges, questions or takes back what it names: %s" % _show(val)
        return True, "ok"
    if len(named) > 1:
        return False, "answer: the answer line names %d candidates: %s" % (len(named), _show(val))
    return ok, why


def g_conflicts(test, text):
    """A JSON array naming the (id, field) cells on which two sources disagree, with both values."""
    arr, why = json_answer(text, list, unwrap=True, records=True, keys=("id", "field", "a", "b"))
    if arr is None:
        return False, why
    kinds = test["field_kinds"]
    want = {(canon_code(e["id"]), canon_text(e["field"])): e for e in test["expected"]}
    seen = set()
    for i, g in enumerate(arr):
        if not isinstance(g, dict):
            return False, "$[%d]: expected an object" % i
        r = {_ckey(k): v for k, v in g.items()}
        if not isinstance(r.get("id"), str) or not isinstance(r.get("field"), str):
            return False, "$[%d]: needs string values for \"id\" and \"field\"" % i
        k = (canon_code(r["id"]), canon_text(r["field"]))
        if k not in want:
            return False, "$[%d]: %s / %s is not a real disagreement" % (i, r["id"], r["field"])
        if k in seen:
            return False, "$[%d]: %s / %s listed twice" % (i, r["id"], r["field"])
        seen.add(k)
        e = want[k]
        for side in ("a", "b"):
            if side not in r:
                return False, "$[%d]: key \"%s\" is missing" % (i, side)
            # `<side>_accept` lists the same value in the other source's notation (2450 L = 2.45 m3,
            # "standby" = code S): quoting a source as it is written is not a wrong answer.
            spec = {"kind": kinds[e["field"]], "tol": 0.0005, "accept": e.get(side + "_accept")}
            ok, why = _scalar(spec, r[side], e[side], False, "$[%s/%s].%s" % (e["id"], e["field"], side),
                              _strings_in([e.get("a"), e.get("b"), e.get("a_accept"), e.get("b_accept")]))
            if not ok:
                return ok, why
    missing = [k for k in want if k not in seen]
    if missing:
        e = want[missing[0]]
        return False, "disagreement %s / %s not reported (%d of %d found)" % (
            e["id"], e["field"], len(seen), len(want))
    return True, "ok"


# "am" / "pm" make a 12-hour time only when they stand right behind it, with nothing but blanks
# between ("07:00 PM", "07:00pm", "[07:00] p.m."). Behind a dash, a colon or a comma they open the
# description: "14:00 - PM team signs off", "07:00: AM shift" (until 2026-12-11 these failed as
# times "not in 24-hour form"; external audit 2026-12-11, 4.4.g). "07:00 PM team ..." still fails:
# whether PM belongs to the time or to the description cannot be told, and read as a 12-hour time
# it may name another hour than the one it shows.
_TIME24 = re.compile(r"^[\[(]?(\d{1,2}):(\d{2})(?::\d{2}(?!\d))?(?!\d)[\])]?(?:[ \t]*(a\.?m\b\.?|p\.?m\b\.?))?", re.I)


def g_timeline(test, text):
    """Exactly N lines, chronological; each starts with its 24-hour time and holds the event's code
    and a description (at least one more word), within the word limit."""
    info = {}
    block = answer_block(text, info)
    items, run = [], []
    if info.get("delimited"):
        # Between BEGIN and END every line of text is one of the N lines: the prompt says "exactly N
        # lines" and "every line between them counts". (Until 2026-12-07 only the lines that start with
        # a clock time were counted there, so a heading, a note or an eighth line of prose passed.)
        items = [s for s in (strip_bullet(ln) for ln in block) if words(s)]
        stray = [s for s in items if not _TIME24.match(s)]
        if stray:
            return False, ("%d lines between BEGIN and END, and this one does not start with a HH:MM time: %s"
                           % (len(items), stray[0][:40]))
    else:
        for ln in block:                    # no markers: the last unbroken run of lines that start with a clock time
            s = strip_bullet(ln)
            if _TIME24.match(s):
                run.append(s)
            else:
                if run:
                    items = run
                run = []
        if run:
            items = run
    events, maxw = test["events"], int(test["max_words"])
    if not items:
        return False, "no line starting with a HH:MM time"
    if len(items) != len(events):
        return False, "%d timeline lines, expected %d" % (len(items), len(events))
    codes = {canon_code(e["code"]) for e in events}
    for i, (s, e) in enumerate(zip(items, events), 1):
        m = _TIME24.match(s)
        if m.group(3):
            return False, "line %d: time is not in 24-hour form: %s" % (i, s[:24])
        hh, mm = int(m.group(1)), int(m.group(2))
        if hh > 23 or mm > 59:
            return False, "line %d: not a clock time: %s" % (i, s[:24])
        if "%02d:%02d" % (hh, mm) != e["time"]:
            return False, "line %d: time %02d:%02d, expected %s (wrong order or wrong conversion)" % (
                i, hh, mm, e["time"])
        toks = set(tokens_alnum(s))
        if canon_code(e["code"]) not in toks:
            return False, "line %d: event code %s missing" % (i, e["code"])
        if (toks & codes) - {canon_code(e["code"])}:
            return False, "line %d: carries another event's code" % i
        n = len(words(s))
        if n > maxw:
            return False, "line %d: %d words, limit %d" % (i, n, maxw)
        if n < 3:
            return False, "line %d: no description" % i
    return True, "ok"


def g_exact_lines(test, text):
    """Exactly K lines in a required order; line k has exactly W_k words and carries its required tokens.
    A list marker in front of a line is not one of its words (the prompt says so)."""
    block = answer_block(text)
    spec = test["lines"]
    lines = [strip_bullet(x) for x in block]
    lines = [ln for ln in lines if words(ln)]
    if len(lines) != len(spec):
        return False, "%d lines, expected %d" % (len(lines), len(spec))
    lead = [canon_code(sp["require"][0]) for sp in spec]
    # names that belong to one line only (product, place): a line that also carries another line's is
    # either in the wrong position or not "one line per product"
    own = [{canon_code(r) for r in sp["require"] if not str(r).isdigit()} for sp in spec]
    for i, (ln, sp) in enumerate(zip(lines, spec), 1):
        toks = set(tokens_alnum(ln))
        for req in sp["require"]:
            if canon_code(req) not in toks:
                other = next((j for j, c in enumerate(lead, 1) if j != i and c in toks), None)
                if other:
                    return False, "line %d: is about the item that belongs on line %d (wrong order)" % (i, other)
                return False, "line %d: required element %s missing" % (i, req)
        other = next((j for j, o in enumerate(own, 1) if j != i and o & toks), None)
        if other:
            return False, "line %d: also names the product or place of line %d" % (i, other)
        ws = words(ln)
        n, want = len(ws), int(sp["words"])
        # "3. Kanikaex is kept ...": the marker "3." has been taken off (strip_bullet) and is not counted.
        # The prompt says that a list marker is not a word of the line; until 2026-12-06 it said "do not
        # number or bullet the lines", and a numbered line passed with either count.
        if n != want:
            return False, "line %d: %d words, required exactly %d" % (i, n, want)
        if len({"".join(re.findall(r"[a-z0-9]+", w.lower())) for w in ws}) * 10 < n * 7:
            return False, "line %d: is padding (the same words repeated), not a sentence" % i
    return True, "ok"


_LABEL = re.compile(r"^[\W_]*([A-Za-z]+)[\W_]*?:(.*)$")
_LABEL_DASH = re.compile(r"^[\W_]*(title|owner|due|steps)\s*-\s+(.*)$", re.I)


def _brief_value(lab, v):
    """What a field of the brief says, for telling two copies of it apart: the owner by name, the
    due date as a date (a text that holds none by its words), the title by its words."""
    if lab == "OWNER":
        return canon_name(v)
    if lab == "DUE":
        due, _ = one_date(v)
        return due if due is not None else canon_text(v)
    return canon_text(v)


def g_brief(test, text):
    """Labelled fields in a fixed order (TITLE, OWNER, DUE) followed by STEPS in execution order."""
    block = answer_block(text)
    order = ["TITLE", "OWNER", "DUE", "STEPS"]
    found, steps, pos = {}, [], []
    late = []                                           # a field label again, under STEPS, on a line without a list marker
    cur = None
    for ln in block:
        s = _fold(_strip_markup(ln)).strip()
        m = _LABEL.match(s)
        if not (m and m.group(1).upper() in order):
            m = _LABEL_DASH.match(s) or m                   # "TITLE - Audit preparation"
        lab = m.group(1).upper() if m else None
        if lab not in order and re.fullmatch(r"[\W_]*steps[\W_]*", s, re.I):
            lab, m = "STEPS", None
        if lab in ("TITLE", "OWNER", "DUE") and lab in found:
            # The field once more. With the same value it is read as before (an extra line); with
            # another one the brief names two owners (dates, titles) and commits to neither (until
            # 2026-12-11 the second was ignored and "OWNER: <right>" / "OWNER: <wrong>" passed;
            # external audit 2026-12-11, 4.4.e).
            again = clean(m.group(2)) if m else ""
            if cur != "STEPS":
                if _brief_value(lab, again) != _brief_value(lab, found[lab]):
                    return False, "field %s is given twice, with two values: %s and %s" % (
                        lab, _show(found[lab]), _show(again))
            elif not _BULLET.match(ln):
                # Under STEPS a line is a step of the list as before - "- Due: inspect VA-63 before
                # noon" is a step that begins with a word, not a second DUE (second review of
                # 2026-12-11: the first form of this check failed such a brief). Only where the prompt
                # says that the line is NOT a step - no list marker, under numbered steps - is it a
                # second copy of the field; whether the steps are numbered is known after the loop.
                late.append((lab, again))
        if lab in order and lab not in found:
            found[lab] = clean(m.group(2)) if m else ""
            pos.append(lab)
            cur = lab
            if lab == "STEPS" and words(found[lab]):
                steps.append((strip_bullet(found[lab]), bool(_NUMBERED.match(found[lab]))))
            continue
        if cur == "STEPS" and words(s):
            steps.append((strip_bullet(ln), bool(_NUMBERED.match(ln))))
    # The layout numbers the steps. In a numbered list only the numbered lines are steps: a sub-point,
    # a note or a closing remark under them is not a step. Such a line is not graded - unless it
    # names a code: the prompt says that a line without a number must not name any. (Until
    # 2026-12-07 "- Lock panel PN-85" under the numbered steps - the task the note says to leave out -
    # passed, because the line was not a step.)
    numbered = any(n for _, n in steps)
    for lab, again in (late if numbered else []):
        if _brief_value(lab, again) != _brief_value(lab, found[lab]):
            return False, "field %s is given twice, with two values: %s and %s" % (lab, _show(found[lab]), _show(again))
    loose = [st for st, n in steps if numbered and not n]
    steps = [st for st, n in steps if n or not numbered]
    for lab in order:
        if lab not in found:
            return False, "field %s is missing" % lab
    if pos != order:
        return False, "fields are not in the order TITLE, OWNER, DUE, STEPS"
    tw = len(words(found["TITLE"]))
    if tw < 1 or tw > int(test["title_max_words"]):
        return False, "TITLE has %d words, allowed 1 to %d" % (tw, int(test["title_max_words"]))
    # a remark in brackets behind the name or the date may not hedge or offer another one
    others = [n for n in test.get("not_owner") or []]
    bad = remark_problem("name", found["OWNER"], others) or remark_problem("date", found["DUE"])
    if bad:
        return False, "%s: %s" % ("OWNER" if remark_problem("name", found["OWNER"], others) else "DUE", bad)
    for lab in ("OWNER", "DUE"):                # "OWNER: Senal Quakend?" (second repair of 2026-12-07)
        if _MARKS.search(found[lab]):
            return False, "%s: the value is put as a question or crossed out: %s" % (lab, _show(found[lab]))
    if canon_name(found["OWNER"]) != canon_name(test["owner"]):
        return False, "OWNER: got %s, expected %s" % (_show(found["OWNER"]), _show(test["owner"]))
    due, why = one_date(found["DUE"])
    if due is None and parse_dates(found["DUE"]):
        return False, "DUE: %s: %s" % (why, _show(found["DUE"]))
    if due != datetime.date.fromisoformat(test["due"]):
        return False, "DUE: got %s, expected %s" % (_show(found["DUE"]), test["due"])
    want = [canon_code(c) for c in test["steps"]]
    if len(steps) != len(want):
        return False, "%d steps, expected %d" % (len(steps), len(want))
    known = set(want)
    barred = {canon_code(c) for c in test.get("excluded", [])}     # codes of things that are not part of the job
    for st in loose:
        if set(tokens_alnum(st)) & (known | barred) or _CODE_TOKEN.search(_fold(st)):
            return False, "a line under STEPS that is not a numbered step names a code: %s" % st[:40]
    got = []
    for i, st in enumerate(steps, 1):
        toks = list(dict.fromkeys(tokens_alnum(st)))
        hit = [t for t in toks if t in known]
        if len(hit) != 1:
            return False, "step %d names %d of the codes, must name exactly one" % (i, len(hit))
        if barred & set(toks):
            return False, "step %d also names a code that is not part of the job" % i
        if len(words(st)) < 2:
            return False, "step %d is only a code, not a step" % i
        got.append(hit[0])
    if got != want:
        return False, "steps are not in the order they must be carried out"
    return True, "ok"


_GRADERS = {
    "json": g_json,
    "line": g_line,
    "conflicts": g_conflicts,
    "timeline": g_timeline,
    "exact_lines": g_exact_lines,
    "brief": g_brief,
}
VERIFY_TYPES = tuple(sorted(_GRADERS))


# --------------------------------------------------------------------------------------------
# did the generation finish?  (principle 0)
# --------------------------------------------------------------------------------------------
# Everything here reads the row and the test only. bench/scoring.py is not consulted: its
# stop_kind() gives the same answer for a row that records its budget (meta.num_predict) - the
# selftest compares the two - but a checker that asked it would grade differently on its own.
# (Until 2026-12-06 an engine abort was recognised only through scoring.is_truncated, i.e. not at
# all when this directory stood alone.)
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


def grade_one(test, response, row=None):
    """(ok, reason) for one response; see the module docstring for the rules. The order of the
    questions is that of the four checkers of coding, long context, reasoning and text: transport
    failure, damaged row, unfinished generation, empty response (since 2026-12-11; until then an
    empty response was named first, and an empty reply at the token cap or on a damaged row read
    "empty response" here while the coding checker named the cap or the damage - the verdict was
    FAIL either way; external audit 4.3.f). A text "ERROR: ..." is a transport failure too (since
    the second review of 2026-12-11; until then it was graded as a reply and failed as one)."""
    if transport_failure(row, response):
        return False, NO_ANSWER + " (transport failure)"
    try:
        bad = damaged(row)
        if bad:
            return False, "damaged row: %s - whether the generation finished cannot be told" % bad
        cut = stop_kind(test, row, response)
        if cut:
            return False, unfinished_reason(cut, test, row)
        if not isinstance(response, str) or not response.strip():
            return False, NO_ANSWER + " (empty response)"
        if _reasoning_flood(response) or reasoning_unclosed(response):
            return False, NO_ANSWER + ": the response ends inside its reasoning"
        text = normalize(response)
        if not isinstance(text, str) or not text.strip():
            return False, NO_ANSWER + " (nothing left after the reasoning was removed)"
        if _THINK_TAG.search(text):
            # Nothing follows the (closed) reasoning block, so normalize() hands back the reasoning
            # itself - its documented fallback, see REASONING_ONLY_IS_REPLY above.
            if not REASONING_ONLY_IS_REPLY:
                return False, NO_ANSWER + ": the answer exists only inside the reasoning block"
            text = _THINK_TAG.sub("\n", text)
            if not text.strip():
                return False, NO_ANSWER + " (empty reasoning block)"
        fn = _GRADERS.get(test.get("verify_type"))
        if fn is None:
            return False, "unknown verify_type %r" % (test.get("verify_type"),)
        ok, why = fn(test, text)
        return bool(ok), str(why)
    except Exception as e:              # model output must never crash a grading run
        return False, "checker error: %s: %s" % (type(e).__name__, e)


# --------------------------------------------------------------------------------------------
# a results file scored cell by cell (the command line, and score() for integrators)
# --------------------------------------------------------------------------------------------
# The cell rule is that of bench/scoring.py (scored_rows / score_cell), written out so that this
# directory works on its own. Where scoring.py is importable every cell is scored by both, and a
# difference between the two is an error of that cell: the copy cannot drift unseen.

class MixedCell(ValueError):
    """A cell holds rows WITH a sample index next to rows WITHOUT one: it has no score."""


class ScoringUnavailable(RuntimeError):
    """Kept for callers that catch it. Not raised since 2026-12-06: the cell rule is written out in
    this file, so a results file can be scored without bench/scoring.py."""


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
        raise MixedCell("cell %r / %r holds base rows with a sample index next to rows without one; a results file is "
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


def _cell(test, rows):
    """{"frac", "k", "rows", "lost"} for one cell - the pass fraction over its scored samples, their
    number, the scored rows and the reason of every one that did not pass - or None when the cell
    has no base row. Raises MixedCell. A row that holds no answer (transport failure, empty or
    "ERROR: ..." response) is a failed sample; its reason is still the checker's own wording."""
    picked = _scored_rows(rows)
    if not picked:
        return None
    lost = []
    for r in picked:
        ok, why = grade_one(test, r.get("response", ""), row=r)
        if not _is_usable(r):
            ok, why = False, (why if not ok else NO_ANSWER + " (a stand-failure row)")
        if not ok:
            lost.append(why)
    return {"frac": (len(picked) - len(lost)) / len(picked), "k": len(picked), "rows": picked, "lost": lost}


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


def score(tests, rows):
    """Score JSONL records -> (cells, errors).

    tests is {test id: test}, rows every record of a results file in file order. The cell rule:
      * rows with a sample index: one row per index, its first USABLE row. A sample that failed on
        the stand (transport failure, empty or "ERROR: ..." response) and was resumed is scored on
        the row that resumed it; a sample that only ever failed on the stand is a failed sample.
        The cell score is the FRACTION of its samples that pass;
      * rows without a sample index: the first usable row is the cell, later rows are duplicates;
      * rows with and without a sample index in one cell, or a sample index that is not a whole
        number (1 and "1" would be two samples): no score.
    It is the rule of scoring.score_cell in bench/scoring.py. Where that module is importable each
    cell is scored by it as well, and a cell on which the two differ is an error.

    cells   {model: {test id: {"frac", "k", "rows", "lost": the reason of every scored sample that
            did not pass, in sample order}}}
    errors  {model: {test id: message}} - the cells that cannot be scored
    """
    grouped = {}
    for r in rows:
        if isinstance(r, dict) and r.get("test_id") in tests:
            grouped.setdefault(r.get("model"), {}).setdefault(r["test_id"], []).append(r)
    cells, errors = {}, {}
    both = _scoring is not None and hasattr(_scoring, "score_cell")
    for model, per_test in grouped.items():
        for tid, cell_rows in per_test.items():
            test = tests[tid]
            if any(r.get("meta") is not None and not isinstance(r.get("meta"), dict) for r in cell_rows):
                # refused here, with and without bench/scoring.py (which would raise on such a row)
                errors.setdefault(model, {})[tid] = "a row of the cell has a `meta` that is not an object - the file is damaged"
                continue
            broken = [b for b in (damaged(r) for r in cell_rows) if b]
            if broken:                              # damaged-count: not a failed sample, a file to repair
                errors.setdefault(model, {})[tid] = "a row of the cell is damaged (%s) - the file is damaged" % broken[0]
                continue
            try:
                c = _cell(test, cell_rows)
            except MixedCell as e:
                errors.setdefault(model, {})[tid] = str(e)
                continue
            if both:
                try:
                    s = _scoring.score_cell(cell_rows, lambda r, test=test: grade_one(test, r.get("response", ""), row=r))
                    theirs = None if s is None else (s["frac"], s["k"])
                except ValueError:                  # scoring.MixedSamplesError - but this file did not see it
                    theirs = "an error"
                except Exception as e:              # a row scoring.py cannot read is an error of the cell
                    errors.setdefault(model, {})[tid] = "bench/scoring.py could not score the cell (%s: %s)" % (type(e).__name__, e)
                    continue
                mine = None if c is None else (c["frac"], c["k"])
                if theirs != mine:
                    errors.setdefault(model, {})[tid] = ("cell rule drift: bench/scoring.py gives %s, this checker %s - "
                                                        "one of the two files is out of date" % (theirs, mine))
                    continue
            if c is None:                       # retry rows only: the base test was never run
                continue
            cells.setdefault(model, {})[tid] = c
    return cells, errors


def main(argv=None):
    """CLI: python checker.py results.jsonl [tests.json] - per model the sum of the cell scores over
    the tests that are not annulled (a test whose definition carries "annulled" is listed and
    counts nowhere - since 2026-12-11, external audit 4.3.e). A sum over cells of unequal size, or
    over a part of the tests, is marked INCOMPLETE - not a suite score.

    Exit code - one scheme in the four checkers of coding, long context, reasoning and text
    (2026-12-11): 0; 1 when nothing is scored - the tests file cannot be read (until 2026-12-11: a
    traceback), the results file is not UTF-8, a line of it is not JSON (named on stderr), or it
    holds rows of another instance set than the tests file (their number is said); 2 for a wrong
    command line; 3 when at least one cell of a test that is not annulled could not be scored (it
    is listed as an ERROR and is in no sum). A byte-order mark at the start of the results file is
    ignored."""
    import argparse
    ap = argparse.ArgumentParser(description="Score a results JSONL file with the text checker of Benchmark v2.0 "
                                             "(every cell by the cell rule of bench/scoring.py).")
    ap.add_argument("results")
    ap.add_argument("tests", nargs="?", default=None,
                    help="instance file; default: tests.json next to checker.py, else tests_public.json")
    a = ap.parse_args(argv)
    if a.tests is not None and a.results.lower().endswith(".json") and a.tests.lower().endswith(".jsonl"):
        a.results, a.tests = a.tests, a.results     # "tests.json results.jsonl", the order of the reasoning checker
    if a.tests is None:
        a.tests = os.path.join(_HERE, "tests.json")
        if not os.path.exists(a.tests):
            a.tests = os.path.join(_HERE, "tests_public.json")     # a published copy holds the public set only
    if not (_scoring is not None and hasattr(_scoring, "score_cell")):
        print("checker.py: bench/scoring.py is not importable from %s - the cells are scored by the copy of its cell "
              "rule in this file (first usable row per sample, fraction over samples, no mixed cells)." % _BENCH,
              file=sys.stderr)
    try:                                            # a tests file that cannot be read: a message, exit code 1
        with open(a.tests, encoding="utf-8") as f:
            doc = json.load(f)
        tests = {t["id"]: t for t in doc["tests"]}
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as e:
        print("checker.py: %s is not a tests file that can be read (%s: %s) - nothing was scored"
              % (a.tests, type(e).__name__, e), file=sys.stderr)
        return 1
    rows = []
    # utf-8-sig, as the coding, reasoning and long-context checkers open their input: a results file
    # that begins with a byte-order mark (Windows PowerShell 5.1 writes one into every file it creates
    # with "-Encoding utf8") is read like one without.
    try:
        with open(a.results, encoding="utf-8-sig") as f:
            for n, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except ValueError as e:
                    # Not skipped: the row may be a failed sample, and a cell scored without it could
                    # score HIGHER than the file warrants.
                    print("checker.py: %s line %d is not JSON (%s) - nothing was scored. A row that cannot be "
                          "read is not skipped: without it a cell could score higher than the file warrants. "
                          "Repair or remove that line and run again." % (a.results, n, e), file=sys.stderr)
                    return 1
    except UnicodeDecodeError as e:             # e.g. UTF-16, what ">" writes in a stock PowerShell 5.1
        print("checker.py: %s is not UTF-8 text (%s) - nothing was scored. Store the file as UTF-8 and run "
              "again." % (a.results, e), file=sys.stderr)
        return 1
    strangers = rows_of_another_set(doc, rows)
    if strangers:
        print("checker.py: NOT SCORED - %s holds %d row(s) generated from another instance set than %s (its seed entry is "
              "%r): %s. The instance sets of the suite share their test ids; grade each results file with the tests file "
              "it was generated from. Nothing was scored."
              % (a.results, sum(strangers.values()), a.tests, doc.get("seed"),
                 ", ".join("%d row(s) of set %r" % (n, k) for k, n in sorted(strangers.items()))), file=sys.stderr)
        return 1
    cells, errors = score(tests, rows)
    annulled = [tid for tid in tests if tests[tid].get("annulled")]
    counted = [tid for tid in tests if tid not in annulled]
    if annulled:
        print("annulled, in no sum and no count: " + ", ".join(annulled))
    unscored = 0
    for model in sorted(set(cells) | set(errors), key=str):
        total, fails, ks = 0.0, [], set()
        for tid in tests:
            s = cells.get(model, {}).get(tid)
            if s is None:
                continue
            if tid not in annulled:
                total += s["frac"]              # the pass fraction of the cell
                ks.add(s["k"])
            if s["frac"] < 1:
                why = s["lost"][0][:70]
                if s["k"] > 1:
                    why = "%d of %d samples pass; first lost sample: %s" % (s["k"] - len(s["lost"]), s["k"], why)
                fails.append("%s %.2f (%s)%s" % (tid, s["frac"], why, "  [annulled: in no sum]" if tid in annulled else ""))
        bad = [(tid, errors[model][tid]) for tid in tests if tid in errors.get(model, {})]
        hurt = [tid for tid, _ in bad if tid not in annulled]
        have = sum(1 for tid in counted if tid in cells.get(model, {}))
        ks = sorted(ks)
        note = ""
        if hurt:
            note = "   [%d cell(s) NOT scored - see ERROR]" % len(hurt)
        elif have < len(counted):
            # as the reasoning checker prints it: a sum over a part of the tests is not a suite score
            note = "   [INCOMPLETE: rows for %d of %d tests - not a suite score]" % (have, len(counted))
        elif len(ks) > 1:
            # cells of unequal size: the sum is not a suite score either (the coding and long-context
            # checkers and aggregate.py say the same; external audit 2026-12-11, 4.3.i)
            note = "   [INCOMPLETE: cells hold %d to %d samples - not a suite score]" % (ks[0], ks[-1])
        print("%-60s %6.2f / %d%s" % (model, total, len(counted), note))
        for f_ in fails:
            print("      " + f_)
        for tid, problem in bad:
            print("      ERROR %s: not scored - %s%s" % (tid, problem, "  [annulled: in no count]" if tid in annulled else ""))
        unscored += len(hurt)
    return 3 if unscored else 0


if __name__ == "__main__":
    sys.exit(main())
