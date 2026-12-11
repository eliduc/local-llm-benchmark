# -*- coding: utf-8 -*-
"""Canonical response normalisation - the ONE copy of it.

WHY THIS FILE EXISTS. The same two transforms (final channel, then strip reasoning) used to live
only in normalize_channel_rows.py, which rewrites LOCAL results files. Every scp from the GPU box
silently reverts that, so correct scores depended on somebody re-running the sweep before each
build. The nightly task did it;
a manual rebuild after an scp would quietly publish depressed scores. Now the graders call this at
grade time, where it cannot be skipped, and the sweep imports the same code instead of copying it.

APPLIED BY: grader_text.py and grader_reason.py (in grade_one), and normalize_channel_rows.py.
NOT APPLIED BY grader.py (coding) - ON PURPOSE. Measured twice, independently:
  2026-09-08 over 4014 coding rows: 7 regressions vs 4 gains
  2026-09-30 over 140 models:      13 regressions vs 3 gains
because extract_code_candidates already tries several fenced blocks and a working draft often sits
INSIDE the reasoning; cutting to the final channel throws those candidates away.

Idempotent: rows with no channel markers and no stray </think> come back unchanged, and
normalize(normalize(x)) == normalize(x) for every dialect below (selftest_norm.py checks both) and
for every row of the text and reasoning corpora (measured 2026-12-05: 0 of 4565 rows differ on a
second pass). The one shape that never was idempotent, before or after the 2026-12-05 additions, is
a harmony block that itself contains further harmony markers with no terminator between them
("to=user<|message|> a to=user<|message|> b"): each pass peels one layer. No stored row has it.

REASONING DIALECTS HANDLED (each has a case in selftest_norm.py - add the case with the dialect):
  <think> ... </think>                       plain; also the close-only form (prefilled opening tag)
  to=user<|message|> / <|channel|> final     harmony-style channels (final_channel)
  <ifm|think> ... </ifm|think>               K2-Horizon (+ _fast / _faster)
  <|content_thinking|> ... <|end_message|>   Inkling 2
  <|channel>thought ... <channel|>           Gemma 4 family, also close-only        (added 2026-12-05)
  <seed:think> ... </seed:think>             Seed-OSS                               (added 2026-12-05)
  <thinking> ... </thinking>                 the coding grader and the agentic harness knew it; one
                                             stored coding row (Darwin-28B-Coder t12) (added 2026-12-11)

EXTERNAL AUDIT OF 2026-12-11 (section 3.1). Four corrections, none of which moves a stored verdict,
a reason or even the text normalize() returns (measured over the 4,806 stored text and reasoning
rows, tables and study):
  * Gemma-4 <channel|> and Inkling-2 <|end_message|> end EVERY block of their dialect, not only the
    reasoning block (bench/grader.py says the same of Inkling). Each was folded onto </think>, so a
    reply with a second block - "<|channel>thought ..<channel|><|channel>final\nFinal answer: 96
    <channel|>\nHope this helps!" - lost its answer: everything up to the LAST closing tag counted
    as reasoning. Now a terminator closes reasoning only when it closes an open reasoning block of
    its dialect, or when it is the first marker of its dialect (the close-only form of a template
    that prefills the opening marker); any other terminator ends a block that is not reasoning and
    becomes a line break, and the header of such a Gemma block ("<|channel>final") is dropped with
    it (_fold_paired). Only the "final" channel is read that way: a Gemma block of any other named
    channel is closed as before the audit (review of the fix, 2026-12-12; no stored row names a
    Gemma channel other than "thought"). The coding grader keeps its own rule 1 (every <channel|> closes reasoning,
    bench/grader.py answer_text) - see METHODOLOGY.md, known issues of the frozen graders.
  * A harmony analysis block (or a to=self block) that runs, unterminated, to the end of the text
    is reasoning the model never left: final_channel hands it over as an open <think> block, so
    reasoning_unclosed() and delivered_text() treat it like any other unclosed reasoning. It was
    handed over as plain text and could pass as the answer.
  * The harmony channel is looked for OUTSIDE closed reasoning only: a "<|message|>...<|end|>" a
    model quotes inside <think>...</think> used to replace the whole reply (normalize).
  * <thinking> ... </thinking> is folded onto <think> like the other dialects.

normalize(text) -> str is the stable contract for both graders. reasoning_unclosed(text) answers
the companion question "did the response END inside its reasoning?" - see its docstring - and
delivered_text(text, finished) applies the ONE rule both graders use for such a response.
reasoning_field_only(row) answers the same question for a row whose text carries no tag because
the engine had already split the reasoning off (the runner stored that field as the response).

COST: every function here is linear in the length of the input (2026-12-06). The pair rule used to
be the lazy regex <think>.*?</think>, which rescans the rest of the text from every opening tag
that has no closing tag after it: 9,000 unclosed "<think>" took 2.5 s of CPU, and 150,000 (1 MB, a
runaway loop of the marker) would take about ten minutes at that rate; it now takes under 0.1 s.
selftest_norm.py times a 1 MB input of every dialect marker.
"""
import re

# Every dialect is folded onto this pair first (strip_think), so one pattern finds all reasoning tags.
_THINK_TAG = re.compile(r"<(/?)think>", re.I)

# The header of a harmony block that is REASONING - the two forms bench/grader.py _REASONING_OPEN
# knows: the named analysis channel and the addressed to=self form (audit of 2026-12-11, 3.1.2).
_H_REASONING_HEAD = re.compile(r"(?:<\|channel\|>\s*analysis\b[^<]*|\bto=self\s*)\Z", re.I)
_H_TERMINATED = re.compile(r"(?:<\|eot\|>|<\|eom\|>|<\|end\|>|<\|return\|>)\Z")


def final_channel(r):
    """Last to=user channel; fall back to the last <|message|> block; else unchanged.

    When that last block is a REASONING block (analysis / to=self) that runs to the end of the text
    without a terminator, it comes back as an open "<think>" block: the model never left its
    reasoning (audit of 2026-12-11, 3.1.2)."""
    END = r"(?:<\|eot\|>|<\|eom\|>|<\|end\|>|<\|return\|>|$)"
    m = re.findall(r"to=user<\|message\|>(.*?)" + END, r, re.S)
    if m:
        return m[-1].strip()
    # NAMED-CHANNEL VARIANT (llm-jp-4-33b-thinking): channels are named, not addressed -
    #   <|channel|> analysis<|message|> ...cot... <|end|><|start|> assistant<|channel|> final<|message|> ...answer...
    # The generic <|message|> fallback below would return the analysis channel here, because this
    # dialect terminates blocks with <|end|> rather than <|eot|>/<|eom|>.
    m = re.findall(r"<\|channel\|>\s*final\s*<\|message\|>(.*?)" + END, r, re.S)
    if m:
        return m[-1].strip()
    blocks = list(re.finditer(r"<\|message\|>(.*?)" + END, r, re.S))
    if not blocks:
        return r
    last = blocks[-1]
    # ("$" in END also matches in front of a final line break: what follows the block is checked
    # for blanks, not for being empty)
    if (not r[last.end():].strip() and not _H_TERMINATED.search(last.group(0))
            and _H_REASONING_HEAD.search(r, max(0, last.start() - 200), last.start())):
        return "<think>" + last.group(1).strip()
    return last.group(1).strip()

def _drop_think_blocks(r):
    """`r` without its <think>...</think> blocks: exactly what
    re.sub(r"<think>.*?</think>", "", r, flags=re.S | re.I) returns, in ONE pass over the tags.
    A block runs from an opening tag to the first closing tag after it (opening tags in between are
    part of the block); a closing tag with no block open stays; an opening tag that is never closed
    stays with everything after it. The regex found the same blocks but, for an opening tag with no
    closing tag after it, only after scanning to the end of the text - once per such tag."""
    kept, pos, opened = [], 0, -1
    for m in _THINK_TAG.finditer(r):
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

# Gemma-4 and Inkling-2 markers, one pattern: (1) Inkling reasoning opener, (2) Inkling terminator,
# (3) Gemma thought opener, (4) the opener of any other Gemma channel, (5) Gemma terminator.
_PAIRED = re.compile(r"(<\|content_thinking\|>)|(<\|end_message\|>)|(<\|channel>\s*thought\b)"
                     r"|(<\|channel>\s*[A-Za-z_][\w-]*)|(<channel\|>)", re.I)


def _fold_paired(r):
    """Gemma-4 and Inkling-2 folded onto <think> ... </think>, in ONE pass over their markers.

    Their terminator ends every block of the dialect. It becomes </think> when it closes an open
    reasoning block of its dialect, or when it is the first marker of its dialect in the text (the
    close-only form: a template that prefills the opening marker, TheDrummer_Orion). A Gemma block
    of the "final" channel is the answer: its terminator becomes a line break and its header
    ("<|channel>final") is dropped. A Gemma block of any OTHER channel is not guessed at: its header
    stays and its terminator becomes </think>, as every terminator did before the audit - so what
    stands up to it counts as reasoning, never as the answer (review of the fix, 2026-12-12: the
    first version read every named channel like "final", and the drafts of an "analysis" block
    became answer text). An Inkling terminator, or a Gemma terminator that closes no header, behind
    a block already closed ends a block that is not reasoning and becomes a line break. A header
    that nothing closes, and a header inside an open reasoning block, stay as they are.
    (Audit of 2026-12-11, 3.1.1: every terminator used to become </think>.)"""
    out, pos = [], 0
    ink_open = ink_seen = gem_open = gem_seen = False
    header = -1                                 # index in `out` of a Gemma header still waiting for its terminator
    header_final = False                        # ... and whether it names the "final" channel
    for m in _PAIRED.finditer(r):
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


def _fold(r):
    """Every reasoning dialect of this module folded onto <think> ... </think>."""
    # IFM DIALECT (K2-Horizon): reasoning is wrapped in <ifm|think>...</ifm|think> (also _fast/_faster
    # variants per the GGUF chat template); fold it onto plain <think> so the rules below apply unchanged.
    r = re.sub(r"<(/?)ifm\|think(?:_fast|_faster)?>", r"<\1think>", r, flags=re.I)
    # INKLING 2 and GEMMA 4 (see strip_think for the shapes; _fold_paired for the pairing)
    r = _fold_paired(r)
    # SEED-OSS DIALECT (ByteDance Seed-OSS-36B): <seed:think> ...cot... </seed:think> ...answer...
    r = re.sub(r"<(/?)seed:think>", r"<\1think>", r, flags=re.I)
    # <thinking> ... </thinking> (audit of 2026-12-11, 3.1.4)
    return re.sub(r"<(/?)thinking>", r"<\1think>", r, flags=re.I)


def _outside_reasoning(r):
    """r folded, without its closed reasoning blocks and - in the close-only form - without
    everything up to the last closing tag: the text in which a harmony channel is looked for."""
    f = _drop_think_blocks(_fold(r))
    if not re.search(r"<think>", f, flags=re.I) and re.search(r"</think>", f, flags=re.I):
        tail = re.split(r"</think>", f, flags=re.I)[-1]
        if tail.strip():
            f = tail
    return f


def strip_think(r):
    """Drop <think>...</think>. BACKEND PARITY: Ollama /api/generate splits reasoning into `.thinking`
    and leaves `.response` clean, but llama.cpp with --reasoning-format none keeps <think> INLINE.
    Format-strict text graders then judge the reasoning too - e.g. Qwen3.8 wrote the banned word "May"
    while thinking and lost a cell whose actual answer was correct (text 5/10 vs a true 10/10).
    Falls back to the original when stripping would leave nothing."""
    # Every dialect is folded onto <think> ... </think> by _fold(); what the dialects look like:
    # INKLING DIALECT (Thinking Machines Inkling 2): a model message is a sequence of content blocks;
    # the reasoning block opens with <|content_thinking|> and is terminated by <|end_message|>, after
    # which the answer follows. Measured on Inkling-2-Mini UD-Q4_K_M, llama.cpp b12720, 2026-11-25:
    # all three probe responses had exactly the shape
    #     <|content_thinking|> ...cot... <|end_message|> ...answer...
    # with reasoning_content empty (--reasoning-format none keeps it inline, as for every other model).
    # Leaving it in place is not a small penalty but a wrecking ball, because THIS model drafts and
    # counts inside the chain of thought: asked for exactly 3 bullets it wrote 3 candidate "- ..."
    # lines while thinking, so g_format_rules would have counted 6 and failed a perfect answer; asked
    # for a 25-40 word summary it rehearsed the sentence and tallied the words, so g_summary would
    # have measured 200+ words instead of 31. Fold onto plain <think> so the rules below apply
    # unchanged. Note <|end_message|> cannot collide with the harmony <|message|> pattern above - that
    # regex needs the literal "<|message|>", which "<|end_message|>" does not contain.
    # GEMMA-4 DIALECT (gemma-4 finetunes: Artemis, Orion, Goetia, Split, scotoma, Winnow, Gemory,
    # shisa-de, Nemotron-3.5-Bolt ...): the reasoning is a "thought" channel,
    #     <|channel>thought ...cot... <channel|> ...answer...
    # These are NOT the harmony tokens final_channel handles - harmony writes "<|channel|>" with a
    # second bar, so neither pattern can match the other. Until 2026-12-05 this wrapper reached the
    # graders untouched: 111 text rows and 148 reasoning rows of 12 models were judged on their chain
    # of thought (a correct three-bullet answer failed "17 bullets != 3" on the drafts above it).
    # Some templates prefill the opening marker, so TheDrummer_Orion rows carry "<channel|>" only;
    # folding onto <think> hands that close-only form to the PREFILLED-OPEN rule below for free.
    # The "thought" channel is reasoning and the "final" channel is the answer - its header is dropped
    # when a terminator closes it, and its text stays (audit of 2026-12-11). A block of any other
    # channel is not guessed at: it is closed as before the audit (review of 2026-12-12; _fold_paired).
    # IFM (K2-Horizon, <ifm|think>), SEED-OSS (<seed:think>) and <thinking>: plain renamings of the pair.
    r = _fold(r)
    s = _drop_think_blocks(r).strip()
    # PREFILLED-OPEN VARIANT: when the GGUF template prefills the opening <think>, the model never
    # emits it and the row carries a CLOSING tag only - so the pair regex above matches nothing and
    # the whole chain-of-thought reaches the grader (Qwen3.8-9B: text 5/10, with 3574-word "summaries"
    # for a 60-word cell; the real answer sat after </think>). Everything up to the last closing tag
    # is reasoning. Narrow on purpose: only fires when NO opening tag is present anywhere.
    if not re.search(r"<think>", s, flags=re.I) and re.search(r"</think>", s, flags=re.I):
        tail = re.split(r"</think>", s, flags=re.I)[-1].strip()
        if tail:
            s = tail
    return s if s else r

def normalize(r):
    # Rows can carry a null/missing response (timeouts, PULL_FAILED bails), and the regexes below
    # raise TypeError on None - which took the whole dashboard build down once. Pass non-strings
    # straight through; the graders handle emptiness themselves.
    if not isinstance(r, str) or not r:
        return r
    if "<|message|>" not in r:
        return strip_think(r)               # no harmony channel: final_channel would return r itself
    # The harmony channel is looked for outside closed reasoning only: a "<|message|>" the model
    # quotes while thinking is not a channel of its reply (audit of 2026-12-11, 3.1.3).
    outside = _outside_reasoning(r)
    if "<|message|>" not in outside:
        return strip_think(r)
    return strip_think(final_channel(outside))


def split_unclosed(n):
    """(before, inside) when the NORMALISED text `n` ends inside a reasoning block, else None.

    `n` is text as normalize() returns it: every dialect folded onto <think>, closed blocks gone.
    What is left ends inside a block when an opening tag follows the last closing tag; the block
    opens at the FIRST such tag (later opening tags are text inside it). `inside` is the text after
    that tag, `before` the text in front of it."""
    if not isinstance(n, str) or not n:
        return None
    opened = None
    for m in _THINK_TAG.finditer(n):
        if m.group(1):
            opened = None
        elif opened is None:
            opened = m
    if opened is None:
        return None
    return n[:opened.start()], n[opened.end():]


def reasoning_unclosed(r):
    """True when the response ENDS INSIDE a reasoning block: a wrapper was opened and never closed.

    normalize() leaves such a text alone on purpose (there is no answer to cut down to), so a grader
    that only calls normalize() goes on to judge the chain of thought - and a draft or a stray number
    inside it can pass the cell. shisa-de-1 passed two text cells that way: the row is
    "<|channel>thought ..." broken off in mid-sentence, and the JSON the grader accepted was a line of
    the model's own notes. It needs no token counts, so it also catches rows whose eval_count is
    missing. What a grader should DO with such a response is delivered_text() below.

    Not the same as "nothing after a CLOSED block": there normalize() falls back to the reasoning
    text deliberately (a template that prefills <think> makes an instruct model answer inside it).
    """
    if not isinstance(r, str) or not r:
        return False
    return split_unclosed(normalize(r)) is not None


def delivered_text(r, finished=True):
    """The text a grader judges: normalize(r), with ONE rule for a response that ends inside its
    reasoning (an opening tag that is never closed). Both graders call this, so the suites agree.

      finished=True   the generation stopped by itself (scoring.stop_kind(row) is None - which is
                      also what a grader called without a row has to assume, as for every other
                      response). Two shapes:
                      * the block OPENS the response (nothing but blanks in front of the tag):
                        the model chose to end there, so what follows the tag is its answer and
                        is graded like any other text; the missing closing tag is a formatting
                        quirk (TwIL-LM3 writes every answer as "<think> ... Final answer: 96");
                      * there is text IN FRONT of the tag (and behind the last closing tag, if
                        any stands there): that text is what the model delivered outside its
                        reasoning, and it is the answer. What follows the tag is
                        reasoning and earns nothing - "Final answer: knave / <think> / Actually
                        Fi is a knight" answers knave, "Reykjavik <think>" answers Reykjavik.
                        (2026-12-06, review: the text after the tag used to win whenever there
                        was any, so a second thought inside the block passed against the answer
                        the model had given. The price is a preamble: "Let me think. <think> ...
                        Final answer: 96" is graded on "Let me think." and fails. A false FAIL
                        on a shape no stored row has, against a false PASS.)
      finished=False  the generation was cut at the token cap, stopped by the engine or aborted
                      while still inside the block: reasoning is not an answer and nothing else
                      was delivered. Returns None.

    Until 2026-12-06 grader_text.py failed both cases and grader_reason.py graded both.
    A response that does not end inside a block comes back as normalize(r), whatever `finished` is.
    None always means "ended inside its reasoning, unfinished" and nothing else: a null or other
    non-string response comes back as "" (no text), which the graders fail in their own words."""
    n = normalize(r)
    if not isinstance(n, str):
        return ""
    parts = split_unclosed(n)
    if parts is None:
        return n
    if not finished:
        return None
    before, inside = parts
    # "In front of the tag" means behind the last CLOSING tag, if `before` holds one: a template that
    # prefills the opening tag leaves "reasoning </think> answer <think> ...", and the reasoning
    # ahead of that closing tag is no more an answer here than it is for normalize(). (Only closing
    # tags can be left in `before`: an opening tag with a closing tag after it was a block.)
    last = None
    for m in _THINK_TAG.finditer(before):
        if m.group(1):
            last = m
    front = before[last.end():] if last else before
    if front.strip():
        return front              # an answer stands in front of the open block
    if inside.strip():
        return inside             # the block opens the response (or follows closed reasoning)
    return before                 # nothing on either side of the tag: normalize()'s own fallback


def reasoning_field_only(row):
    """True when the row's stored text is the engine's REASONING field and nothing else: the
    answer field came back empty, so the runner stored the reasoning in its place.

    The same generation looks different on the two engines. llama.cpp with --reasoning-format
    none keeps the tags inline, so a generation that never left its reasoning is stored as
    "<think> ..." and delivered_text() sees the open block. Ollama splits the reasoning into
    .thinking; the runner then stores that text with NO tag, and nothing in the text says that
    it is reasoning - but the row does:
      meta.answer_field == "thinking"            Ollama runners of the v2 runner set
      meta.answer_field == "reasoning_content"   llama.cpp runners, server-side reasoning split
      fallback_thinking == True                  the sampling-study rows of 2026-12-05
    The graders treat such a row exactly like the inline shape (the one rule of delivered_text):
    finished -> the text is what the model delivered and is graded; unfinished -> the model was
    still reasoning when it was stopped and nothing was delivered, whatever the text repeats.
    "reasoning_content+content" (reasoning stored in front of an answer) is NOT this case: an
    answer was returned, and the text is graded like any untagged reasoning followed by one.
    The two values are compared without regard to case and to blanks round them, and the flag
    also counts as 1 or as the text "true" (review of 2026-12-07: the comparison was exact, so a
    row that said "Thinking" or "true" would have been graded as an answer. The runners write
    the spellings listed above; no stored row has another).
    """
    if not isinstance(row, dict):
        return False
    flag = row.get("fallback_thinking")
    if flag is True or (isinstance(flag, str) and flag.strip().lower() == "true") or \
            (isinstance(flag, (int, float)) and not isinstance(flag, bool) and flag == 1):
        return True
    meta = row.get("meta")
    field = meta.get("answer_field") if isinstance(meta, dict) else None
    return isinstance(field, str) and field.strip().lower() in ("thinking", "reasoning_content")
