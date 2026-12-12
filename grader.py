#!/usr/bin/env python3
"""Grade local-LLM coding outputs against bench/tests.json.

Reads a results JSONL (one record per model+test with the raw `response`),
extracts the model's code, runs objective verification, and prints a scored
matrix. Untrusted model code is executed in a child process, under a time limit
that ends the child's whole process tree (see "running model code" and SECURITY.md).

Usage:
  python grader.py tests.json results.jsonl [scored_out.csv]

Contract shared with grader_text.py / grader_reason.py (see scoring.py):
  grade_one(test, response, row=None) -> (ok, reason)
`row` is the full JSONL record when the caller has it. The grader judges the DELIVERED answer:
  * reasoning text is not the answer (answer_text below);
  * presentation is neither penalised nor rewarded;
  * a generation that did not finish by itself - the token cap, done_reason "length" or an
    engine abort, told apart by scoring.stop_kind(row) - counts in two cases only: its answer
    stands after a CLOSED reasoning block, or the response opens with its answer. Anything else
    was still reasoning when it was stopped and has delivered nothing, whatever block the text
    ends repeating (until 2026-12-06 a block repeated at the end of a text without reasoning
    tags was taken for a delivered answer; third external review, error 1);
  * a row whose stored text is the engine's reasoning FIELD (the runner's mark, see
    response_norm.reasoning_field_only) and whose generation did not finish has delivered
    nothing either - the rule of the text and reasoning graders;
  * of several versions of the solution in one answer the LAST is the answer, for every kind
    of test: a correct draft does not rescue a wrong final version, and exactly one block of an
    answer is run (answer_candidates below; ANSWER_BLOCK_RULE). A block that only outlines the
    solution - `...`, `pass`, a docstring or `raise NotImplementedError` for a body - is not a
    version of it.
grade_one raises instead of returning a verdict in two cases, neither of them the model's doing:
TestDefinitionError (the test cannot grade anything) and LauncherError (the host could not set
the execution up: no sandbox, Job Object, token, label or child process; the program was not run).
Regression tests: selftest_coding.py (must stay green; it exits non-zero on any failure).

The command line (main below) is a diagnostic: the published table comes from master_table.py.
It scores a cell with the call that script makes - scoring.score_cell - and adds up the pass
fractions. The published tables hold one generation per cell (master_table.load_rows refuses a
row that carries a sample index), so a fractional cell never occurs there; it occurs when this
command line is pointed at the file of a sampled run, which it accepts.

Deployment: this file imports scoring.py and response_norm.py and needs both in the same
directory - a copy of grader.py taken elsewhere (the GPU-host mirror, a scratch folder) must
take them along.
"""
import sys, json, re, subprocess, tempfile, os, sqlite3, textwrap, shutil, ast, time
import builtins, functools, secrets, signal, stat, threading

import scoring  # is_truncated / stop_kind (did the generation finish by itself?), score_cell for the CLI
# The runner's mark that a row's stored text is the engine's reasoning field - one definition for
# the three graders. Nothing else of response_norm is used here: its text normalisation serves
# the text and reasoning suites (see answer_text, rule 1).
from response_norm import reasoning_field_only

PY = sys.executable

# Executing model-generated code. Every program runs in a child process with a scrubbed, minimal
# environment (it cannot read the harness's environment: API keys, tokens, paths), in a fresh
# working directory, with no stdin but the test's own input, under a time limit that ends its
# whole process tree, under limits on memory and on the number of processes, and - on Windows,
# with RESTRICTED_TOKEN on - under a restricted, low-integrity copy of the operator's token. That
# token lets it write where the host says "low integrity" and nowhere else: to the working
# directory and the temp directory of its own execution, to the working and temp directories of
# every OTHER execution that exists at that moment (they carry the same label), and to whatever
# else the host labels low (the profile's AppData\LocalLow). It cannot write to the account's
# other files, and not to the directory that holds its own program and the harness. (Only stdin
# is detached from the operator's console. The console itself is shared with the grader: a
# program that reads the keyboard directly - msvcrt.getch(), CONIN$ - waits for the operator
# until its time limit.)
# NONE OF THIS IS A SANDBOX. The program runs on the grading host as the operator's account: it
# can READ whatever that account can - the corpus, the graders, the user profile -, use the
# network, inspect the harness that checks it, END any process of the account (the grader
# included) and reach into a program of another execution that runs beside it. SECURITY.md
# states what each measure stops and what it does not. Whether the remaining risk is acceptable
# is the owner's decision - no comment in this file makes it.
# (TEMP and TMP are in this list for the launcher's own use - a caller of _run_child that names
# no sandbox; every execution of this module hands the child the `tmp` of its sandbox instead.)
_KEEP_ENV = ("SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATHEXT",
             "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE", "COMSPEC")
_SAFE_ENV = {k: v for k, v in os.environ.items() if k.upper() in _KEEP_ENV}
# minimal PATH: just System32 (child python is launched by full path, so it needs no PATH to start);
# off Windows the system directories. (Until the external audit of 2026-12-11, 6.1, the Windows
# value was joined on every host and read "C:\Windows/System32" on Linux. wtf_tools/cpu_child.py
# child_env gives the same environment; selftest_wtf.py holds the two against each other.)
_SAFE_ENV["PATH"] = (os.path.join(os.environ.get("SYSTEMROOT", r"C:\Windows"), "System32") if os.name == "nt"
                     else "/usr/bin:/bin")
# One encoding on both ends of the pipe (audit 2026-12-05, #14). The parent used to decode child
# output with its LOCALE codec (cp1252 on the grading host, UTF-8 if somebody launches Python in
# UTF-8 mode) while the child - whose environment is scrubbed above - always wrote cp1252. Two
# verdicts depended on that accident: a correct solution that prints a non-cp1252 character at
# import died with UnicodeEncodeError (false FAIL), and a byte the parent's codec cannot decode
# killed subprocess's reader thread, leaving stdout None (false FAIL, or an uncaught TypeError in
# run_project that aborted the whole grading run). Decoding with errors="replace" alone is only
# half a fix - the child has to actually WRITE UTF-8, hence these two variables.
_SAFE_ENV["PYTHONIOENCODING"] = "utf-8"
_SAFE_ENV["PYTHONUTF8"] = "1"

# Max fenced blocks extract_code_candidates() returns (plus the answer's first block). Under the
# shipped block rule, ANSWER_BLOCK_RULE = "one-answer", the grader runs ONE block per answer and
# this bound is not reached. It applies to the two older settings of that switch, which try
# several blocks. No file outside this one calls extract_code_candidates any more: the checker
# v2/longctx_code/checker.py, which did until the third report of the auditor (2026-12-06),
# calls answer_text, answer_candidates, dedent_block and run_python.
# This is a COST BOUND, not a claim about responses: 1,125 corpus cells carry 4+ fenced blocks
# and one WikiQwen-4B response carries 99 (measured 2026-12-04). Blocks beyond the cap are never
# tried. Raising it multiplies subprocess runs on every FAILING cell (each up to the 60 s
# timeout).
MAX_CODE_CANDIDATES = 3

# Which block of an answer is graded (audit 2026-12-05, #11, second half: "one answer, not a
# best-of over blocks"; second audit 2026-12-06, finding 7: the same for SQL, stdio and the
# long-context tests). The rule itself is answer_candidates(); this constant switches it.
#   "one-answer"       every kind of test that runs a block runs exactly ONE: the LAST block of
#                      the delivered answer that is a version of the solution -
#                        python   the last block that defines the symbol(s) the test's asserts
#                                 call. Blocks that merely USE the symbol (example usage, tests,
#                                 printed output) are not versions of the solution. For the two
#                                 long-context tests, whose asserts call functions of the module
#                                 the test ships itself, the last block that defines one of
#                                 those functions (the answer replaces one of them). A block
#                                 that only OUTLINES the solution - `...`, `pass`, a docstring
#                                 or `raise NotImplementedError` where the body would be - is
#                                 not a version either (third external review, 2026-12-06,
#                                 question 3; _is_outline, answer_candidates);
#                        sqlite   the last block that is a query (starts with SELECT, WITH or
#                                 VALUES; schema, sample data and printed output are not);
#                        stdio    the last block that is a complete Python program - one that
#                                 reads the input and writes output (an example input, the
#                                 expected output and a fragment are not).
#                      An answer in which no block qualifies is graded on its last block tagged
#                      with the test's language, else on its last block (no fence at all: on the
#                      whole text, as always).
#   "last-definition"  the rule of the morning of 2026-12-06: python answers as above when a
#                      block defines the test's own symbol(s); every other case - sqlite, stdio,
#                      the long-context tests, python answers without such a block - "any-block".
#   "any-block"        the rule until 2026-12-06: up to MAX_CODE_CANDIDATES blocks, last first,
#                      plus the first block; the cell passes if ANY of them verifies.
# Why not simply "the last block", the remedy the first audit proposed: measured on the corpus
# that fails about 113 passing cells, dozens of which (34 to 64, depending on who classifies)
# are a correct solution FOLLOWED by a usage/demo/output block - a brand-new presentation penalty.
# Measured on the corpus, 2026-12-06 (7,610 rows, 7,170 protocol-v2 cells):
#   "last-definition" against "any-block": 4,080 python answers hold a block that defines the
#   tested symbol (the recount made for the second audit; the first count, earlier that day,
#   gave 4,088), 44 of them two or more DIFFERENT versions of it; 2 cells change, both
#   PASS -> FAIL, none the other way: Nex-N2-mini t18 (working code, then 97 copies of a rewrite
#   that lost its indentation) and t19 (working code, then a walk through four more variants
#   that ends alternating two wrong ones). No answer of the form "solution, then demo" changes.
#   "one-answer" against "last-definition" (every execution of model code memoised, so the two
#   rules were compared on identical executions): the three kinds of test it changes hold 1,333
#   rows, 1,074 of them with a delivered answer, 741 of those passing (504 sqlite, 1 stdio, 236
#   long-context). 47 answers hold more than one block the old rule would have tried (14 sqlite,
#   5 stdio, 28 long-context); 15 of the 47 pass, every one on the block the old rule tried
#   FIRST - no passing row was a second try. With the 4 python answers in which no block
#   defines the tested symbol (all four fail on every block) that makes 51 rows whose list of
#   blocks changes, and NO verdict changes, in either direction. In 9 failing rows another
#   block is graded than the old rule tried first: 8 long-context answers that end by quoting
#   the asserts back (now graded on the functions they rewrote) and 1 sqlite answer that ends
#   with schema and sample data (now graded on its query). How well a version is recognised:
#   every sqlite answer with a fenced block holds a query block; every stdio answer with one
#   holds exactly one complete program; of the fenced long-context answers all but 6 (failing
#   ones: they define other functions, only quote the test, or fence a line of prose) hold a
#   block that defines a function the asserts call.
#   Review of that change, same day (which fence tags name the language, and the last resort -
#   see _LANG_TAGS): the blocks that would be run and the note were computed for all 5,353 rows
#   with a delivered answer by the grader before and after it, under each of the three
#   settings - identical on every row, so no verdict and no reason changes.
#   The outline rule (third external review, same day), on the same corpus: of 4,557 python
#   answers with a delivered text, 4 hold a block that only outlines the solution; in none of
#   them does an outline stand after a real version, so no verdict changes. One row is graded on
#   another block and fails on both (antares-1b t04: the only blocks that name both functions
#   are two copies of an outline, so the answer has no version and its last python block is
#   graded). selftest_coding.py h11.
# What "the last version" costs. No corpus answer has any of these shapes; each is pinned as a
# stated price in selftest_coding.py (h4, h7, h8, h10), so that it cannot change unnoticed:
#   * a later block that is A query, A complete program or a definition of ANOTHER function the
#     asserts call, without being the answer, is graded as the answer: a part of the query
#     quoted again in the explanation, an untagged block of prose that begins with the word
#     With / Select / Values, a brute-force checker after the program, a called function
#     restated unchanged after the fix, a variant of the query for another database;
#   * a final SQL version that does not BEGIN with SELECT / WITH / VALUES (an EXPLAIN of it, a
#     view followed by a query on the view, a line of a shell session) is not seen as a query,
#     and the query above it is graded - what is left of "a correct draft rescues a wrong
#     final version";
#   * a python-tagged block that Python cannot parse counts as a program when it speaks of
#     input and print; a fix followed by a quote of the original definition is graded on the
#     quote; a test whose called functions delegate to a helper (neither long-context module:
#     none of their functions calls anything) is graded on the last block when the fix of the
#     helper is followed by another block.
ANSWER_BLOCK_RULE = "one-answer"
_BLOCK_RULES = ("one-answer", "last-definition", "any-block")

# In-process SQL has no subprocess timeout to fall back on: bound it explicitly (see _sqlite_rows).
SQL_TIMEOUT_S = 20


class TestDefinitionError(RuntimeError):
    """The TEST is broken, not the model's answer (a fixture that does not load, a structural test
    that requires nothing). Raised on purpose and swallowed nowhere: reported as a model failure
    it would silently zero - or silently pass - the test for every model in the table."""


# ---- the delivered answer ---------------------------------------------------------------------
# Reasoning dialects seen in the coding corpus (2026-12-05: 7,610 rows / 220 models):
#   </think>                     3,640 rows / 127 models; mostly close-ONLY, because the chat
#                                template prefills the opening tag and the model never emits it
#   <|channel>thought..<channel|>  Gemma-4 family, 328 rows closed + 111 cut before closing
#   <|channel|>analysis<|message|> .. <|channel|>final<|message|>   harmony (llm-jp, OTel), 117 rows
#                                / 4 models; OTel decorates the header ("final code block<|message|>")
#   to=self<|message|> .. to=user<|message|>   harmony addressed form (Homura-30B), 32 rows
#   <ifm|think>..</ifm|think>    K2-Horizon / IFM (also _fast, _faster), 65 rows, llama.cpp
#   <seed:think>..</seed:think>  Seed-OSS, 34 rows
#   <|content_thinking|>..<|end_message|>   Inkling 2, 67 rows, llama.cpp
#   <Thinking>..</Thinking>      one row (Darwin-28B-Coder t12)
_REASONING_CLOSE = re.compile(
    r"</think(?:ing)?>|</ifm\|think(?:_fast|_faster)?>|<channel\|>|</seed:think>"
    r"|<\|channel\|>\s*final\b[^<]*<\|message\|>|\bto=user\s*<\|message\|>", re.I)
# Inkling: <|end_message|> terminates ANY content block of that dialect, so it ends reasoning
# only when it closes a <|content_thinking|> block. Found as a pair for that reason - by two
# literal searches (_closing_tags), not by one `open.*?end` pattern: that pattern rescans to the
# end of the text from every opening tag that has no partner, which is quadratic on a model stuck
# emitting the opening tag (8,000 repeats took about 9 s; a loop to the 60k-token cap did not
# finish in ten minutes) - and this runs in the grader's own process, where nothing times it out.
_INKLING_OPEN = re.compile(r"<\|content_thinking\|>", re.I)
_INKLING_END = re.compile(r"<\|end_message\|>", re.I)
_REASONING_OPEN = re.compile(
    r"<think(?:ing)?>|<ifm\|think(?:_fast|_faster)?>|<\|channel>|<seed:think>|<\|content_thinking\|>"
    r"|<\|channel\|>\s*analysis\b[^<]*<\|message\|>|\bto=self\s*<\|message\|>", re.I)


def _closing_tags(response):
    """(start, end) of every tag that closes a reasoning block, in text order."""
    spans = [m.span() for m in _REASONING_CLOSE.finditer(response)]
    pos = 0
    while True:
        opened = _INKLING_OPEN.search(response, pos)
        closed = _INKLING_END.search(response, opened.end()) if opened else None
        if not closed:
            break                               # no further pair: whatever opens later never closes
        spans.append(closed.span())
        pos = closed.end()
    return sorted(spans)


def answer_text(response, row=None):
    """The part of `response` that is the model's ANSWER, as opposed to its reasoning.

    Rule 1 - everything up to the LAST closing reasoning tag is reasoning and is not graded.
    Why (audit 2026-12-05, #11): the llama.cpp runner strips <think>...</think> before it stores
    a row, the Ollama runner stores the raw text. Grading the raw text gave Ollama rows extra
    attempts - fenced drafts inside the chain of thought, and for the substring test t10 mere
    WORDS in it (11 models passed t10 with a setTimeout clock because their reasoning mentioned
    setInterval, while a clean-output model with the same clock failed). It also cost them cells:
    a fenced draft in the reasoning outranked an unfenced final answer. Cutting here, at grade
    time, treats both engines alike and cannot be reverted by an scp of the results file (which
    is why this is not a normalisation pass over the corpus). Implemented locally, on purpose
    independent of the text normalisation of response_norm.py: that serves the text and
    reasoning suites and hands the reasoning block itself over when nothing follows it - for
    code that would bring the drafts straight back. Here the rule is only "after the last
    closing tag".

    A response with no reasoning tag at all is returned whole - plain-text reasoning cannot be
    told from an answer, and inventing a boundary would be guessing. A two-argument grade_one
    call applies rules 1 and 3 only.

    Rule 2 - needs `row`, and applies only when the generation DID NOT FINISH BY ITSELF
    (scoring.is_truncated). Three ways of not finishing, told apart by scoring.stop_kind and
    treated alike: the token cap was reached, the engine reported done_reason "length", or the
    engine aborted mid-generation (text but no token statistics; 21 coding rows, each ending in
    a run of one repeated character). The model did not stop by itself, so the question is
    whether it had delivered an answer before it was stopped (the contract shared by all three
    graders: an unfinished generation with no delivered answer is a FAIL, not a lottery over the
    drafts the stop happened to leave behind). A naturally finished response is never touched by
    this rule.
      2a  The reasoning was closed (rule 1 found a tag): the text after it is the answer, as far
          as it got. If a reasoning block was opened again and never closed, that part is dropped.
          One case needs more than "after the last tag", or the verdict would depend on where
          the cap happened to fall: a model that loops "answer, closing tag, answer, closing
          tag, ..." is cut somewhere inside its next lap, and what follows the last tag is then
          only the stump of that lap. The answer is what the last COMPLETE lap delivered (see
          _replayed_lap).
      2b  No closing tag, and the text OPENS with a fenced block - or with the `# file:` header
          line of one, which is where the project prompts themselves put that header: the answer
          was given at once and the model then failed to stop (Nex-N2-mini, Ornith-1.0). Graded
          whole, minus a reasoning block that was opened afterwards and never closed.
      2c  Anything else was still reasoning when it was stopped: nothing was delivered. That
          includes EVERY text that opened a reasoning block and never closed it (2b apart): the
          block begins at its first opening tag, so the text ends inside it, and a block the
          reasoning ends replaying is a draft the model never released ("Thus, the answer should
          be: <block> But we need to ensure ...", lap after lap). The text and reasoning graders
          rule the same way (response_norm.delivered_text returns None for the shape).
          It also includes the text WITHOUT any reasoning tag that ends replaying one and the
          same block ("I am done thinking. <block>", 136 times over). Until 2026-12-06 that
          shape was a third way of having delivered an answer: the block was graded (one fenced
          block in at least three consecutive copies, or the files of one multi-file answer
          lap after lap, with nothing new after the last copy). It was removed on the third
          external review (error 1, question 1b): in most of those rows the loop very likely
          ran inside a reasoning block whose opening tag the chat template had prefilled, so
          that the tag is not in the stored text - 29 of the 36 rows that passed that way came
          from models that close a reasoning tag in at least 90% of their finished rows - and
          nothing in a row tells that case from an answer given outside any reasoning. A model
          that cannot stop is failed here either way; the rule no longer guesses which it was.
          What the removal cost on the stored corpus is recorded in selftest_coding.py (c6).
      2d  The row says that the stored text is the engine's reasoning FIELD - the answer field
          came back empty and the runner stored the reasoning in its place
          (response_norm.reasoning_field_only: meta.answer_field "thinking" or
          "reasoning_content", or fallback_thinking true in the sampling-study rows): nothing
          was delivered, whatever the text opens with, closes or repeats. The same generation
          stored with an inline opening tag fails by 2c; without this rule the verdict would
          depend on which engine split the reasoning off. A FINISHED row with that mark is
          graded like any other finished text (rules 1 and 3): the model ended there, so what
          it wrote is what it delivered - as in grader_text.py and grader_reason.py. Measured
          2026-12-06: no row of the coding corpus carries either field (the staged runners write
          meta.answer_field; no model has been run on them); of the 384 coding rows of the
          2026-12-05 sampling study 9 carry fallback_thinking, all 9 cut at the token cap, and
          all 9 failed before as well (untagged reasoning, 2c) - only their reason changes.
    Why 2c reaches text with no tag at all: most reasoning in the corpus is stored WITHOUT an
    opening tag (the chat template prefills it, or the Ollama runner stored the .thinking field
    because .response was empty), so a row cut before its reasoning ended is plain text with
    drafts in it. Measured on the corpus (2026-12-05, protocol v2, 7,170 cells): 175 cells
    passed on such drafts - 57 with an explicit opening tag that was never closed (Qwen3.8-27B
    on llama.cpp "passed" t10 with responses of 20,000 and 60,000 tokens that never emit the
    page), 118 with no tag at all. Of those 118, 108 belong to models that close a reasoning
    block in at least 90% of their finished rows; the other 10 were read one by one and are
    deliberation cut mid-sentence ("Now, test with s = 'ab' ... Works." a hundred times over).
    What 2c cannot see, and what is a false FAIL when it occurs: prose first, then the answer,
    then runaway text into the cap, with no reasoning tag anywhere - a preface is told from
    reasoning only by the fence or the header that opens the response.

    Rule 3 - a FINISHED response (or a two-argument call, where nothing is known about the stop)
    that opens a reasoning block after its last closing tag and never closes it. The block opens
    at the FIRST such tag; opening tags after it are text inside it.
      * Text IN FRONT of the tag (behind the last closing tag, if any): that is what the model
        delivered outside its reasoning, and it is the answer; what follows the tag is reasoning
        and earns nothing ("ANSWER: 16748 / <think> wait, 99" answers 16748).
      * Nothing but blanks in front of the tag: the block opens the response, the model stopped
        by itself, so the text AFTER the tag is what it delivered - failing it for the missing
        closing tag would be a formatting penalty (TwIL-LM3 opens every response with <think>
        and never closes it; 15 finished coding rows of 3 models have the shape, 2026-12-06).
      * Nothing on either side: the empty text.
    (Until the external audit of 2026-12-11, 6.1, the text after the tag won whenever there was
    any, so "ANSWER: 99999 / <think> maybe 16748" passed on 16748 and "ANSWER: 16748 / <think>
    wait 99" failed - against response_norm.delivered_text, whose rule changed on 2026-12-06 while
    this one did not. Measured on the stored coding rows: the rule changes what is graded for 2
    of them, and both fail under either rule.) The same shape in an UNFINISHED row is rule 2: there the
    open block is never the answer, because nobody chose to end it - it is dropped from an
    answer delivered before it (2a, 2b), and without one nothing was delivered (2c), whatever
    the block holds or ends replaying.
    This is the rule of response_norm.delivered_text(), which the text and reasoning graders
    call, restated here for the tags of this module (see rule 1 for why it is not imported).
    """
    if not isinstance(response, str) or not response:
        return ""
    tags = _closing_tags(response)
    # After a cut, drop the blank run the tag leaves behind: "final<|message|> def f(): ..." would
    # otherwise hand the whole-text-as-code fallback a first line that starts with a space.
    text = response[tags[-1][1]:].lstrip() if tags else response
    if row is not None and scoring.is_truncated(row):
        if reasoning_field_only(row):
            return ""                           # 2d: the stored text is the engine's reasoning field
        if not tags:
            if not _OPENS_WITH_ANSWER.match(text):
                return ""                       # 2c: still reasoning when it was stopped
        else:
            text = _replayed_lap(response, tags) or text    # 2a; in a loop, the last complete lap
        m = _REASONING_OPEN.search(text)
        if m:
            text = text[:m.start()]             # 2a / 2b: a reasoning block opened and never closed
        return text
    opened = _REASONING_OPEN.search(text)       # rule 3: a block opened and never closed
    if opened:
        front = text[:opened.start()]
        if front.strip():
            return front                        # an answer stands in front of the open block
        inside = text[opened.end():]
        if opened.group(0).lower() == "<|channel>":     # Gemma names the channel after the tag
            inside = _GEMMA_THOUGHT.sub("", inside, count=1)
        text = inside.lstrip() if inside.strip() else front
    return text


# The opening line of a fenced block: ``` + a language tag, optionally followed by `:path`
# (```python:pkg/file.py - the file name of a project answer, see _project_answer).
_FENCE_INFO = r"[a-zA-Z0-9]*(?::[^\s`]+)?"
_FENCED = re.compile(r"```(?P<info>" + _FENCE_INFO + r")\s*\n(?P<body>.*?)```", re.S)
# Rule 2b of answer_text: the text opens with a fence, or with the header line of a fenced file.
_OPENS_WITH_ANSWER = re.compile(r"\s*(?:#[ \t]*file:[^\n]*\n\s*)?```", re.I)
# Rule 3 of answer_text: Gemma writes "<|channel>thought"; the channel name is not answer text.
_GEMMA_THOUGHT = re.compile(r"\A\s*thought\b", re.I)


def _info_path(info):
    """The file path a fence info string names (```python:pkg/file.py -> "pkg/file.py"), or None.
    Only something that looks like a file is taken for one - it has a directory separator or an
    extension that starts with a letter - so that ```python:3 is not a file called "3"."""
    lang, sep, path = (info or "").partition(":")
    path = path.strip("`\"'")
    if sep and path and ("/" in path or "\\" in path or re.search(r"\.[A-Za-z]\w*$", path)):
        return path
    return None


# Laps of a loop that closes its reasoning on every lap (_replayed_lap). An answer delivered twice
# is the ordinary "draft, then the final copy" of a model that is still working; from the third
# identical lap on it is a loop.
_REPLAY_MIN_COPIES = 3


def _lap_blocks(lap: str):
    """The fenced blocks one lap of a tag-separated loop delivers (_FENCED matches with a body).
    A reasoning block the lap opens again is not part of them (answer_text drops it too)."""
    m = _REASONING_OPEN.search(lap)
    return [b for b in _FENCED.finditer(lap[:m.start()] if m else lap) if b.group("body").strip()]


def _replayed_lap(response: str, tags) -> str:
    """The answer a response ENDS by replaying lap after lap, each lap closed by a reasoning tag;
    "" if it does not end that way. `tags` are its closing tags (_closing_tags); a lap is the
    text that ends at one of them (and starts at the tag before it, the first lap at the start of
    the response); the stump is what follows the last tag.

    The loop: "answer, </think>, answer, </think>, ..." until the token cap. Nex-N2-mini t03
    delivers the correct block 157 times, a closing tag after each, and is cut 21 characters into
    lap 158 - so the text after the last tag is "```python\\ndef bsearch", a SyntaxError. Had the
    cap fallen a few hundred characters later, that text would have held the whole block. Same
    model, same answer, opposite verdicts: the lottery a cut-off row must not be graded by.

    Recognised by this: the last _REPLAY_MIN_COPIES complete laps deliver the same fenced
    blocks, and the stump is nothing new - it is the beginning of one of those laps. Then the
    blocks of the last complete lap are what the model had settled on, and only the blocks are
    returned: a lap between two closing tags may just as well be reasoning (most models never
    emit the opening tag), and its prose must not be graded as an answer. For the same reason
    laps without a fenced block are never a loop. A stump that says something the laps did not
    ("Wait, ...") means the model had left the loop: "", and the stump is graded as it stands.
    This is rule 2a of answer_text - every lap follows a CLOSED reasoning block - and the only
    loop the grader recognises: a loop in a text without any closing tag delivers nothing
    (rule 2c).
    """
    if len(tags) < _REPLAY_MIN_COPIES:
        return ""
    starts = [0] + [end for _, end in tags[:-1]]
    laps, said, answer = [], None, ""           # the complete laps that deliver the same, last first
    for start, (stop, _) in zip(reversed(starts), reversed(tags)):
        lap = response[start:stop]
        blocks = _lap_blocks(lap)
        bodies = [b.group("body").strip() for b in blocks]
        if said is None:
            if not blocks:
                return ""
            said, answer = bodies, "\n\n".join(b.group(0) for b in blocks)
        elif bodies != said:
            break
        laps.append(lap)
    if len(laps) < _REPLAY_MIN_COPIES:
        return ""
    stump = response[tags[-1][1]:].lstrip()
    return answer if any(lap.lstrip().startswith(stump) for lap in laps) else ""


def dedent_block(block: str) -> str:
    """Strip the markdown indentation a fenced block inherits from its surroundings.

    Models that present code inside a bullet or numbered list indent the WHOLE fence body by
    4 or 8 spaces. Handed to Python verbatim that is an IndentationError before a single
    assert runs - a presentation penalty, not a capability measurement.

    Safe by construction: valid module-level Python always has at least one line at column 0,
    so the common prefix is empty and textwrap.dedent is a no-op. Only uniformly indented
    blocks - which cannot run as written - are changed. A tab/space mix shares no common
    prefix and is likewise left alone.
    """
    if not block or not block[:1].isspace():
        return block
    return textwrap.dedent(block)


_FENCE_LINE = re.compile(r"(?m)^[ \t]*```" + _FENCE_INFO + r"[ \t]*\r?$\n?")


def _without_stray_fences(text: str) -> str:
    """`text` minus the lines that are nothing but a fence marker. For text with NO complete
    fenced block only - the callers are the whole-text-as-code fallbacks.

    Why: some models deliver `</think>` + code + a closing fence whose opening partner was never
    emitted, or sits in the reasoning (gnani-evon-v3.3-30B: 17 coding rows; also lfm2.5,
    LFM2-2.6B-Longevity, antares-1b). The fallback then handed Python a file ending in "```" - a
    SyntaxError for a marker that is pure presentation. While fenced drafts inside the reasoning
    were still graded this went unnoticed; once the reasoning is cut away (answer_text) it would
    fail a correct final answer. A fence line can never be part of working code, so dropping it
    cannot turn a failing program into a passing one by itself; prose around the code still
    breaks the parse exactly as before.
    """
    return _FENCE_LINE.sub("", text)


def _tagged(lang):
    """Pattern of a fenced block tagged with `lang` (the tag may carry a `:path`)."""
    return r"```" + re.escape(lang) + r"(?::[^\s`]+)?\s*\n(.*?)```"


_ANY_FENCED = r"```" + _FENCE_INFO + r"\s*\n(.*?)```"


def extract_code(response: str, lang: str) -> str:
    """Pull the first fenced code block; prefer one tagged with `lang`."""
    if not response:
        return ""
    # ```lang ... ```
    m = re.search(_tagged(lang), response, re.S | re.I)
    if m:
        return dedent_block(m.group(1))
    # any fenced block
    m = re.search(_ANY_FENCED, response, re.S)
    if m:
        return dedent_block(m.group(1))
    # no fences: assume whole response is code
    return response

def extract_code_candidates(response: str, lang: str, limit: int = MAX_CODE_CANDIDATES):
    """The fenced blocks of one response in the order the rule "any-block" tries them: the last
    block first, then backwards; blocks tagged with `lang` outrank untagged ones; at most `limit`
    of them, plus the response's first block.

    Under ANSWER_BLOCK_RULE = "any-block" a cell passes if ANY of these verifies. The shipped
    rule, "one-answer", runs one block (answer_candidates, which is what grade_one calls) and
    takes from this list only the answer that has no complete fenced block at all: the whole
    text minus stray fence markers.

    Why the last block comes first: models that emit their chain-of-thought as PLAIN TEXT (no
    <think> tags) and then several draft blocks put the real answer in the LAST block, so a
    first-block-only extractor grades a draft and reports a false fail.

    grade_one passes answer_text(response) here, so tagged reasoning never supplies candidates.
    What this function returns must not change with the block rule (selftest_coding.py h5):
    answer_candidates calls this function under every setting of the switch. No other file
    calls it any more - v2/longctx_code/checker.py, which did until the third report of the
    auditor (2026-12-06), calls answer_text, answer_candidates, dedent_block and run_python.
    """
    if not response:
        return []
    tagged = re.findall(_tagged(lang), response, re.S | re.I)
    untagged = re.findall(_ANY_FENCED, response, re.S)
    cands = []
    for group in (tagged, untagged):
        for block in reversed(group):
            block = dedent_block(block)
            if block.strip() and block not in cands:
                cands.append(block)
    if not cands:
        # no complete fenced block: the whole text is the code (legacy behaviour), minus fence
        # markers that have no partner
        return [_without_stray_fences(response)]
    cands = cands[:limit]
    # Monotonicity guard: the legacy first-block pick must always stay in the running,
    # so no model can score LOWER under this extractor than under the old one.
    legacy = extract_code(response, lang)
    if legacy and legacy not in cands:
        cands.append(legacy)
    return cands


# ---- one answer, not a best-of over blocks ------------------------------------------------------
_UNPARSEABLE = (SyntaxError, ValueError, RecursionError, MemoryError)


def _bound_names(tree):
    """Every name an AST binds anywhere in it (assignment, def, class, import, argument, ...)."""
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            out.add(n.id)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(n.name)
        elif isinstance(n, ast.alias):
            out.add((n.asname or n.name).split(".")[0])
        elif isinstance(n, ast.arg):
            out.add(n.arg)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            out.add(n.name)
    return out


@functools.lru_cache(maxsize=256)
def _required_names(asserts, preamble):
    try:
        tree = ast.parse(asserts)
        have = set(dir(builtins)) | _bound_names(tree)
        if preamble:
            have |= _bound_names(ast.parse(preamble))
    except _UNPARSEABLE:
        return ()
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in have and n.id not in out:
            out.append(n.id)
    return tuple(out)


def required_names(test):
    """The symbols a python test needs the ANSWER to define: the names its asserts use that
    neither the asserts, nor the test's preamble, nor Python itself provide (t01: `lis`; t04:
    `int_to_roman` and `roman_to_int`). Derived from the test, so it cannot drift from it.

    Empty when that cannot be told: the two long-context tests ship the whole module as their
    preamble, so every name the asserts call already exists and the answer only REPLACES one.
    """
    return _required_names(test.get("asserts") or "", test.get("preamble") or "")


def _defined_names(code):
    """The names `code` binds at module level by `def`, `class` or assignment - what "this block
    defines X" means. An import is not a definition (`from solution import lis` in a test block
    USES lis), and neither is anything inside a function or class body. Statements nested in
    module-level `if` / `try` / `with` / loops count: `if __name__ == "__main__":` may hold the
    definitions (run_python handles that case too).

    Text Python cannot parse is searched for `def NAME` / `class NAME` / `NAME =` at column 0:
    a final version with a syntax error is still the final version.
    """
    try:
        tree = ast.parse(code)
    except _UNPARSEABLE:
        return set(re.findall(r"(?m)^(?:async[ \t]+)?(?:def|class)[ \t]+([A-Za-z_]\w*)", code)) \
            | set(re.findall(r"(?m)^([A-Za-z_]\w*)[ \t]*=(?!=)", code))
    out = set()

    def visit(body):
        for n in body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                out.add(n.name)
            elif isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                if isinstance(n, ast.AnnAssign) and n.value is None:
                    continue                    # `x: int` binds nothing
                for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                    # Store context only: `cache[key] = 1` and `obj.attr = 1` bind no name
                    out.update(x.id for x in ast.walk(t) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store))
            else:
                for field in ("body", "orelse", "finalbody"):
                    visit(getattr(n, field, None) or [])
                for h in getattr(n, "handlers", None) or []:
                    visit(h.body)
    visit(tree.body)
    return out


def _placeholder(stmt):
    """Is `stmt` a statement that stands where code would be: `pass`, `...`, a bare string (a
    docstring), `raise NotImplementedError` (with or without a message)?"""
    if isinstance(stmt, ast.Pass):
        return True
    if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
        return stmt.value.value is Ellipsis or isinstance(stmt.value.value, str)
    if isinstance(stmt, ast.Raise) and stmt.exc is not None and stmt.cause is None:
        exc = stmt.exc.func if isinstance(stmt.exc, ast.Call) else stmt.exc
        return isinstance(exc, ast.Name) and exc.id == "NotImplementedError"
    return False


def _is_outline(node):
    """Is definition `node` (a def or class statement) an OUTLINE - a signature with nothing
    behind it? A function: every statement of its body is a placeholder (_placeholder). A class:
    its body holds nothing but placeholders, annotations without a value (`capacity: int`) and
    methods or nested classes that are outlines themselves.

    Narrow on purpose - whatever might still be an implementation is not an outline: a
    definition with a decorator (the decorator may supply the behaviour: @dataclass), a class
    with a base class or keyword (the behaviour may be inherited), a body that returns, assigns
    or calls anything.
    """
    if node.decorator_list:
        return False
    if isinstance(node, ast.ClassDef):
        if node.bases or node.keywords:
            return False
        return all(_placeholder(s) or (isinstance(s, ast.AnnAssign) and s.value is None)
                   or (isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and _is_outline(s))
                   for s in node.body)
    return all(_placeholder(s) for s in node.body)


def _outlined_names(code):
    """The names `code` defines at module level ONLY as an outline (_is_outline): the last `def` /
    `class` statement that binds the name there is one, and no assignment binds it after that.
    Module level is what _defined_names calls it: statements nested in `if` / `try` / `with` /
    loops count. Text Python cannot parse outlines nothing: without a syntax tree a body cannot
    be told from a placeholder, and such a block keeps counting as the version it claims to be.
    """
    try:
        tree = ast.parse(code)
    except _UNPARSEABLE:
        return set()
    last = {}                                   # name -> is its last module-level binding an outline?

    def visit(body):
        for n in body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                last[n.name] = _is_outline(n)
            elif isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                if isinstance(n, ast.AnnAssign) and n.value is None:
                    continue
                for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                    for x in ast.walk(t):
                        if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store):
                            last[x.id] = False
            else:
                for field in ("body", "orelse", "finalbody"):
                    visit(getattr(n, field, None) or [])
                for h in getattr(n, "handlers", None) or []:
                    visit(h.body)
    visit(tree.body)
    return {name for name, outline in last.items() if outline}


@functools.lru_cache(maxsize=64)
def _replaced_names(asserts, preamble):
    try:
        tree = ast.parse(asserts)
        own = _bound_names(tree)
        given = _bound_names(ast.parse(preamble)) if preamble else set()
    except _UNPARSEABLE:
        return ()
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in given and n.id not in own and n.id not in out:
            out.append(n.id)
    return tuple(out)


def replaced_names(test):
    """The names a python test's asserts use that the test's own PREAMBLE defines. An answer to
    such a test does not add a symbol, it REPLACES one of these: the two long-context tests ship
    the whole module as preamble, their asserts call eight of its functions, and the answer is
    the corrected definition of one of them (which one is what the model has to find).
    Derived from the test, like required_names. Empty for a test without a preamble.
    """
    return _replaced_names(test.get("asserts") or "", test.get("preamble") or "")


# Fence tags that name the language of a test, lower case. A block tagged with something else
# (bash, text, json, output, another programming language) is not in that language; an untagged
# block may be.
# An interpreter or a dialect of the language IS the language (review 2026-12-06): a program in a
# block tagged pypy3 is the answer's program, a query in a block tagged mysql or postgresql is
# its query. Until then such a block counted as "another language", so a final version carrying
# one of these tags was passed over and an EARLIER block tagged python / sql was graded in its
# place - a leftover of "any block may pass" in one direction (right draft, wrong final: PASS)
# and a lost answer in the other (wrong draft, right final: FAIL). No corpus answer carries one
# of the tags this added (the fence tags measured that day - python tests: python, text, none;
# sqlite: sql, sqlite, none; stdio and long-context: python, none), so no stored verdict depends
# on this. selftest_coding.py h9.
# The price, stated (selftest_coding.py h10): a correct SQLite query FOLLOWED by a variant for
# another database, tagged with that database's name, is graded on the variant.
# The same tags decide what "the last block tagged with the test's language" is when no block is
# a version (answer_candidates); until the same review that last resort knew only the exact tags
# python and sql, so a block tagged py or sqlite was "a block of the language" for one half of
# the rule and not for the other.
_LANG_TAGS = {"python": ("python", "py", "python3", "py3", "pypy", "pypy3"),
              "sql": ("sql", "sqlite", "sqlite3", "mysql", "mariadb", "postgres", "postgresql", "pgsql", "psql",
                      "plsql", "plpgsql", "tsql", "mssql")}
_ANY_FENCED_TAG = re.compile(r"```(" + _FENCE_INFO + r")\s*\n(.*?)```", re.S)


def _tagged_answer_blocks(text, lang):
    """[(tag, code)] - every complete fenced block of `text`, dedented, in the order the blocks
    START. `tag` is the language tag of the fence, lower case, without a `:path` ("" for none).

    Two scans, as in extract_code_candidates: any fence, and fences tagged `lang`. They can pair
    fences differently when a response holds a stray marker (a closing fence glued to a tag, an
    opening one that never closes), and the tagged scan then finds blocks the other one missed.
    """
    found = {}
    for m in _ANY_FENCED_TAG.finditer(text):
        found.setdefault(m.start(2), (m.group(1).partition(":")[0].lower(), dedent_block(m.group(2))))
    for m in re.finditer(_tagged(lang), text, re.S | re.I):
        found.setdefault(m.start(1), (lang, dedent_block(m.group(1))))
    return [found[k] for k in sorted(found) if found[k][1].strip()]


def _answer_blocks(text, lang):
    """The code of _tagged_answer_blocks, without the tags."""
    return [code for _, code in _tagged_answer_blocks(text, lang)]


_SQL_QUERY_START = re.compile(r"(?:SELECT|WITH|VALUES)\b", re.I)


def _sql_start(code):
    """Where the first statement of SQL text `code` begins: the index after leading white space,
    semicolons, opening parentheses and comments (-- to the end of the line, /* ... */).
    A plain scan, linear in the text: this runs on model text in the grader's own process, and
    a `/\\*.*?\\*/` pattern rescans to the end from every unclosed "/*" (see _closing_tags)."""
    i, n = 0, len(code)
    while i < n:
        if code[i] in " \t\r\n;(":
            i += 1
        elif code.startswith("--", i):
            j = code.find("\n", i)
            i = n if j < 0 else j + 1
        elif code.startswith("/*", i):
            j = code.find("*/", i + 2)
            i = n if j < 0 else j + 2
        else:
            break
    return i


def _is_query(tag, code):
    """Is fenced block `code` a QUERY - what an sqlite test asks for? Decided by how the block
    begins, comments aside: SELECT, WITH (a CTE in front of its SELECT) or VALUES. A block that
    begins with anything else is not the answer: the schema or sample data (CREATE, INSERT), the
    printed result, an explanation, a shell or Python snippet that runs the query. Blocks tagged
    with another language than SQL are never one.

    Decided by the text and not by compiling it, on purpose: a final query with a syntax error
    is still the final query (h6 of selftest_coding.py) - if only what compiles counted, a
    broken final version would hand the verdict back to the draft above it.
    """
    if tag and tag not in _LANG_TAGS["sql"]:
        return False
    return bool(_SQL_QUERY_START.match(code, _sql_start(code)))


_STDIN_NAMES = frozenset(("input", "raw_input", "stdin", "__stdin__", "fileinput"))
_STDOUT_NAMES = frozenset(("print", "stdout", "__stdout__"))
_STDIN_WORDS = re.compile(r"\b(?:input|raw_input|stdin|fileinput)\b|\bopen\s*\(\s*0\b")
_STDOUT_WORDS = re.compile(r"\b(?:print|stdout)\b|\bwrite\s*\(\s*1\b")


def _reads_and_writes(code):
    """(reads stdin, writes stdout, parses) for Python text `code`, by the names it uses:
    input / sys.stdin / fileinput / open(0) / os.read(0, ..) read; print / sys.stdout /
    os.write(1, ..) write. Names are taken from the syntax tree, so the words in a comment or a
    string do not count; text Python cannot parse is searched for the same words instead."""
    try:
        tree = ast.parse(code)
    except _UNPARSEABLE:
        return bool(_STDIN_WORDS.search(code)), bool(_STDOUT_WORDS.search(code)), False
    used, reads, writes = set(), False, False
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            used.add(n.id)
        elif isinstance(n, ast.Attribute):
            used.add(n.attr)
        elif isinstance(n, ast.alias):
            used.update(n.name.split("."))
            if n.asname:
                used.add(n.asname)
        elif isinstance(n, ast.Call) and n.args and isinstance(n.args[0], ast.Constant) and type(n.args[0].value) is int:
            f = n.func
            name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
            reads = reads or (n.args[0].value == 0 and name in ("open", "fdopen", "read"))
            writes = writes or (n.args[0].value == 1 and name in ("open", "fdopen", "write"))
    return reads or bool(used & _STDIN_NAMES), writes or bool(used & _STDOUT_NAMES), True


def _is_program(tag, code, needs_input):
    """Is fenced block `code` a COMPLETE PROGRAM for a stdio test - Python that reads its input
    (when the test's cases have any: `needs_input`) and writes output? That is what tells the
    answer from the other blocks such answers carry: an example input, the expected output, a
    formula, pseudo-code, a fragment of the program quoted again in the explanation.

    A block tagged with another language is never one. A block tagged as Python counts even if
    Python cannot parse it - a final program with a syntax error is still the final program (the
    words are then looked for in the text). An untagged block counts only if it parses: without
    a tag, text that is not Python is an input example, an output or pseudo-code.
    """
    if tag and tag not in _LANG_TAGS["python"]:
        return False
    reads, writes, parses = _reads_and_writes(code)
    if not parses and not tag:
        return False
    return writes and (reads or not needs_input)


def answer_candidates(test, text):
    """(candidates, note) - the code of delivered answer `text` that is run for `test` (a python,
    sqlite or stdio test). `note` is "" or a remark for the reason of a failing verdict.

    Rule "one-answer" (ANSWER_BLOCK_RULE; the comment there lists the three settings): among the
    fenced blocks of the answer, some are VERSIONS OF THE SOLUTION, and the LAST of them is the
    answer. One block, one verdict:
      * a correct draft followed by a different, wrong "final" version FAILS - until 2026-12-06
        any of up to four blocks could pass the cell, i.e. a model that hedged with two versions
        got two attempts (audit 2026-12-05, #11; for sqlite, stdio and the long-context tests
        until the second audit of 2026-12-06, finding 7);
      * a solution followed by blocks that are not versions of it is unaffected. This is why the
        rule is not "the last block" (see ANSWER_BLOCK_RULE).
    What a version is depends on the kind of test:
      python   a block that DEFINES every symbol the test needs (required_names). Blocks that
               only USE it - example usage, tests, printed output - define nothing the test
               needs. A test whose asserts call only what its own preamble defines (the
               long-context tests) has no symbol of its own; there a version is a block that
               defines at least one of the functions the asserts call (replaced_names) - the
               block that quotes the failing asserts back, or shows a calculation, is not one.
               An OUTLINE is not a version either (third external review, question 3): a block
               in which every symbol the test needs - for the long-context tests: every called
               function the block defines - is a signature with a placeholder for a body (`...`,
               `pass`, a docstring, `raise NotImplementedError`; a class of such methods; see
               _is_outline). An interface summary or a "skeleton" written after the solution
               does not displace it; before, the outline was graded as the final version and
               the cell failed on it. An outline can pass no test, so this never fails a cell
               that passed; what it can do is pass a cell on the real version above the
               outline. Deliberately narrow: a block that implements one needed symbol and
               outlines another still counts as the version it is (and fails on the outline),
               because the model's last word on the implemented symbol is in that block;
      sqlite   a block that is a query (_is_query);
      stdio    a block that is a complete program (_is_program).
    When no block is a version - the model renamed the function, split the solution over two
    blocks, wrote the query after a line of prose inside the fence - the answer is still ONE
    block: the last block tagged with the test's language (any tag of _LANG_TAGS: py and
    python3 as well as python, sqlite as well as sql), else the last block; with no complete
    fenced block, the whole text minus stray fence markers. (Under "last-definition", the
    setting before, that case tried every entry of extract_code_candidates, and sqlite, stdio
    and long-context answers always did.)
    """
    cands, note, outlines = _answer_candidates(test, text)
    return cands, note + _outline_remark(outlines)


def _outline_remark(outlines):
    """The remark a verdict carries when blocks AFTER the graded one only outline the solution
    (answer_candidates): a reader of the reason must be able to see that the graded block is not
    the last one that names the function."""
    if not outlines:
        return ""
    return " [not counted: %d later block%s that only outline%s the solution]" % (
        outlines, "" if outlines == 1 else "s", "s" if outlines == 1 else "")


def _answer_candidates(test, text):
    """answer_candidates, plus the number of outline blocks that stand after the graded block and
    were not counted as versions (0 under the two older settings of ANSWER_BLOCK_RULE)."""
    if ANSWER_BLOCK_RULE not in _BLOCK_RULES:
        raise ValueError(f"ANSWER_BLOCK_RULE is {ANSWER_BLOCK_RULE!r}: must be one of {', '.join(map(repr, _BLOCK_RULES))}")
    vt = test["verify_type"]
    lang = {"sqlite": "sql", "stdio": "python"}.get(vt) or test["lang"]
    legacy = extract_code_candidates(text, lang)
    if ANSWER_BLOCK_RULE == "any-block":
        return legacy, "", 0
    one = ANSWER_BLOCK_RULE == "one-answer"
    blocks = _tagged_answer_blocks(text, lang)
    outline = []                        # per block of `claimed`: does it only outline the solution?
    if vt == "python":
        names = required_names(test)
        if names:
            claimed, what = [b for _, b in blocks if _defined_names(b).issuperset(names)], "define " + ", ".join(names)
            if one:                     # an outline: EVERY name the test needs is a signature without a body
                outline = [_outlined_names(b).issuperset(names) for b in claimed]
        elif one:
            names = replaced_names(test)
            claimed, what = [b for _, b in blocks if _defined_names(b).intersection(names)], "define a function the test calls"
            # an outline: none of the called functions it defines has a body
            outline = [not (_defined_names(b).intersection(names) - _outlined_names(b)) for b in claimed]
        else:
            return legacy, "", 0
    elif not one:
        return legacy, "", 0            # "last-definition" knew versions of python answers only
    elif vt == "sqlite":
        claimed, what = [b for tag, b in blocks if _is_query(tag, b)], "are a query"
    elif vt == "stdio":
        needs_input = any(str(c.get("stdin") or "").strip() for c in test.get("cases") or ())
        claimed, what = [b for tag, b in blocks if _is_program(tag, b, needs_input)], "are a complete program"
    else:
        raise ValueError(f"answer_candidates: no block is run for verify_type {vt!r}")
    versions = [b for b, o in zip(claimed, outline or [False] * len(claimed)) if not o]
    if versions:
        last = max(i for i, o in enumerate(outline or [False] * len(claimed)) if not o)
        note = "" if len(versions) == 1 else " [graded: the last of %d blocks that %s]" % (len(versions), what)
        return versions[-1:], note, len(claimed) - 1 - last
    if not one:
        return legacy, "", 0            # "last-definition": no block defines the symbol - any block may pass
    if not blocks:
        return legacy[:1], "", 0        # no complete fenced block: the whole text, minus stray fence markers
    tags = _LANG_TAGS.get(lang, (lang,))
    in_lang = [b for tag, b in blocks if tag in tags]
    if claimed:
        what += " other than as an outline"
    note = "" if len({b for _, b in blocks}) < 2 else " [graded: the last block; the answer has no blocks that %s]" % what
    return (in_lang or [b for _, b in blocks])[-1:], note, 0


def _first_passing(cands, runner, note="", remark=""):
    """Run `runner` over candidate blocks; pass on the first that verifies. Under the shipped
    block rule answer_candidates hands over ONE block, so this is one run and its verdict; the
    rest of this docstring matters for the two older settings of ANSWER_BLOCK_RULE.

    A failing verdict carries the reason of the FIRST block tried - the block the model put last
    in its answer, which is the one a reader takes for the answer. (Until 2026-12-06 it carried
    the reason of the last block tried, i.e. of the earliest and least likely block: a program
    that failed a hidden case was reported with the reason of a draft above it.) A time limit
    hit by ANY block is added to the reason: a time limit hit while the grading host was busy is
    the one failure that may not be the model's, and it must not hide behind another block's
    reason (aggregators re-measure verdicts whose reason mentions a timeout).

    `note` is added to a failing reason, `remark` to the reason of either verdict (the remark
    that outline blocks after the graded one were not counted: _outline_remark).
    """
    if not cands:
        return False, "no code block"
    reasons = []
    for i, code in enumerate(cands):
        ok, reason = runner(code)
        if ok:
            return True, (reason if i == 0 else f"{reason} (block {i + 1} of {len(cands)})") + remark
        reasons.append(reason)
    reason = reasons[0] + note + remark
    timed_out = [str(i + 1) for i, r in enumerate(reasons) if r.startswith("timeout")]
    if timed_out and not reason.startswith("timeout"):
        reason += f" [timeout in block {','.join(timed_out)} of {len(cands)}]"
    return False, reason

# A main-guard in the submitted code: see run_python's docstring.
_MAIN_GUARD = re.compile(r"""if\s+__name__\s*==\s*['"]__main__['"]""")


def forbidden_calls(code: str, names):
    """Which of `names` the submitted code actually REFERENCES, by AST - not by text.

    A test that bans eval/exec used to grep the source string for "eval(" . That reads
    comments and docstrings too, and because the prompts themselves say "No eval()/exec()",
    a model that documented that promise ("No eval()/exec() is used.") failed the test for
    its own documentation while its implementation was perfectly correct. Parsing is the
    check the test always meant. Unparseable code is reported by the run itself, not here.

    A banned name read as an ATTRIBUTE ("builtins.eval", "x.eval") counts - except where the
    code defines a method of that name in one of its classes AND the whole module is closed
    (_closed_module): it imports nothing but a few listed names of re, math, operator and
    typing, and names nothing that can reach the builtins module - no reflection (getattr,
    vars, globals, ...), no dunder name or attribute but __name__ / __init__ / __class__, no
    frame or code attribute, no string that spells "builtins" or a dunder name; none of the ways
    from text to an attribute read or to code: no format, chr, compile or open, no .format /
    .format_map, no class pattern of `match`; and neither the name type nor a class with keywords
    or a metaclass (second review of the fix, 2026-12-12: "{0._" + "_globals__}".format(f) reads a
    dunder whose name no constant holds, and type(lambda: 0)(compile('ev' + 'al', ...), {}) bound
    as a class's eval method hands out the builtin). The type itself stays reachable as the class
    of a class, x.__class__.__class__ (third review): without a code object or an attribute read
    by text no route from it to the builtins is known. In such a module no expression is known to
    reach the builtins module, so "node.eval()" calls the model's own method. An
    expression evaluator (t12, the one task with forbid_calls) naturally gives its node classes
    an eval method, and that was a FAIL for "forbidden call: eval" (external audit of 2026-12-11,
    6.1; no stored answer has the shape).
    Fail-closed at the level of the module, not of the expression: the first version of this
    exemption (2026-12-11) looked only at the expression in front of ".eval", so builtins handed
    over through a parameter, a default argument, a loop or `with` target, a lambda, globals()
    or setattr passed (review of the fix, 2026-12-12) - and so would `re.enum.bltns`, a module
    that imports the builtins module under another name. A module that is not closed is checked
    as before the audit: every .eval attribute counts. `from builtins import eval` counts as
    well (it was not seen).
    """
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        # ValueError: NUL bytes (older Pythons); RecursionError / MemoryError: pathologically nested
        # model text. None of them may end the grading run - the run of the code reports the fail.
        return []
    want = set(names)
    hit = set()
    methods = set()                             # banned names the code defines as methods of its classes
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.module == "builtins":
            hit.update(a.name for a in n.names if a.name in want)      # from builtins import eval
        elif isinstance(n, ast.ClassDef):
            methods.update(b.name for b in n.body
                           if isinstance(b, (ast.FunctionDef, ast.AsyncFunctionDef)) and b.name in want)
    exempt = methods if methods and _closed_module(tree) else set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in want:
            hit.add(n.id)                      # eval(...), or `f = eval` smuggling
        elif isinstance(n, ast.Attribute) and n.attr in want and n.attr not in exempt:
            hit.add(n.attr)                    # builtins.eval(...)
    return sorted(hit)


# _closed_module: the imports a closed module may hold - per module the names it may use (None: every
# name without a leading underscore; math is a C module of functions and numbers). Each name is a
# function, a class, a constant or a typing form; none is a module or reaches one without a dunder
# attribute (selftest_coding.py n5 walks them). `import re` may be used only as `re.<listed name>`.
_CLOSED_IMPORTS = {
    "re": frozenset("compile match fullmatch search sub subn split findall finditer escape error Pattern Match "
                    "A ASCII I IGNORECASE M MULTILINE S DOTALL X VERBOSE".split()),
    "math": None,
    "operator": frozenset("add sub mul truediv floordiv mod pow neg pos abs lt le eq ne gt ge and_ or_ xor "
                          "not_ invert lshift rshift matmul".split()),
    "typing": frozenset("Any Callable Dict FrozenSet Iterable Iterator List Mapping Optional Sequence Set Tuple "
                        "Union".split()),
}
# names a closed module may not use: each reaches the builtins module, a module or a frame by name,
# or runs text (eval and exec count as banned calls in any case) - and, since the review of
# 2026-12-12, the five that read an attribute named by text or build code and classes from text:
# format (a format field "{0.attr}" reads the attribute it names, and the name can be put together
# from pieces that hold no dunder: "{0._" + "_globals__}"), chr (text from numbers), compile and
# type (type(f)(compile(...), {}) makes a function out of text, the 3-argument type a class out of a
# dict of text), open. Only the NAME type is refused: the type stays reachable as x.__class__.__class__;
# no route from it to the builtins is known without compile, a code attribute or an attribute read by
# text, all of which are refused (third review of 2026-12-12).
_REFLECTIVE = frozenset("builtins getattr setattr delattr vars globals locals breakpoint exec eval "
                        "importlib import_module sys inspect format chr compile type open".split())
# attributes a closed module may not read: dunders but these three, frames and code objects, two
# names under which modules hand on other modules (`sys.modules`, `x.builtins`), and the two string
# methods that read attributes named in their format fields (str.format, str.format_map)
_DUNDER_ALLOWED = frozenset(("__init__", "__name__", "__class__"))
_FRAME_PREFIXES = ("f_", "gi_", "cr_", "ag_", "tb_", "co_")
_REACHING_ATTRS = frozenset(("builtins", "modules", "format", "format_map"))
_DUNDER_TEXT = re.compile(r"__\w+__")


def _closed_module(tree):
    """True when nothing in the module `tree` can be the builtins module (see forbidden_calls). Any
    doubt answers False: the module is then checked as it was before the exemption existed."""
    def bad_attr(a):
        a = str(a)
        return (a.startswith("__") and a.endswith("__") and a not in _DUNDER_ALLOWED) \
            or a.startswith(_FRAME_PREFIXES) or a in _REACHING_ATTRS
    modules = {}                                # name bound by `import m [as n]` -> m
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name not in _CLOSED_IMPORTS:
                    return False
                modules[a.asname or a.name] = a.name
        elif isinstance(n, ast.ImportFrom):
            if n.level or n.module is None:
                return False
            if n.module == "__future__":
                continue
            if n.module not in _CLOSED_IMPORTS:
                return False
            allowed = _CLOSED_IMPORTS[n.module]
            for a in n.names:
                if a.name == "*" or a.name.startswith("_") or (allowed is not None and a.name not in allowed):
                    return False
    bases = set()                               # Name nodes that are `<module>.<allowed name>`
    docstrings = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in modules:
            allowed = _CLOSED_IMPORTS[modules[n.value.id]]
            if not n.attr.startswith("_") and (allowed is None or n.attr in allowed):
                bases.add(id(n.value))
        elif isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant):
            docstrings.add(id(n.value))         # a bare string statement is never a value
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            if n.id in _REFLECTIVE or (n.id.startswith("__") and n.id.endswith("__") and n.id != "__name__"):
                return False
            if n.id in modules and id(n) not in bases:
                return False                    # the module itself handed on, or an attribute not listed
        elif isinstance(n, ast.Attribute):
            if bad_attr(n.attr):
                return False
        elif isinstance(n, getattr(ast, "MatchClass", ())):
            # `case C(attr=...)` reads attributes by name, `case C(x)` the ones C.__match_args__ names
            # (text a class can be given): any class pattern, not only one that names a bad attribute
            # (review of 2026-12-12)
            return False
        elif isinstance(n, ast.ClassDef) and n.keywords:
            return False                        # `class C(metaclass=M)`, `class C(B, x=...)`: code runs on the class
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docstrings:
            if "builtins" in n.value or any(m != "__main__" for m in _DUNDER_TEXT.findall(n.value)):
                return False
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            if any(x in _REFLECTIVE or x in modules for x in n.names):
                return False
    return True


# ---- running model code -----------------------------------------------------------------------
# Every sandbox directory this module creates holds this file with this text. It is the proof of
# ownership the clean-up asks for: a directory without it is never removed, whatever its name.
_SANDBOX_PREFIX = "bench_grade_"
_SANDBOX_MARKER = ".bench_grade_sandbox"
_SANDBOX_MARKER_TEXT = "bench/grader.py: sandbox of one execution of model code - safe to delete\n"
_SANDBOX_TMP = "tmp"                # the directory of a sandbox that is the child's TEMP / TMP
STALE_SANDBOX_S = 24 * 3600         # a sandbox this old belongs to no running execution
_swept = False


def _sweep_stale_sandboxes(now=None):
    """Remove sandboxes an earlier grading run left in the temp directory; -> the names removed.

    Removal after a run is best effort, and a run that is killed (Ctrl+C, a crashed worker, a
    reboot) removes nothing: on 2026-12-05, after one day of grading, 23 bench_grade_*
    directories lay in %TEMP%. This runs once per process, before its first sandbox is made.

    A directory is removed only if ALL of this holds, so that nothing is deleted on the strength
    of its name: it sits directly in the temp directory and is a real directory (not a link or a
    junction); its name has the sandbox prefix; it contains the marker file with the exact text
    this module writes at creation; and that marker is older than STALE_SANDBOX_S (a day - no
    execution lasts that long, so a sandbox of a grading run in progress is never touched).
    Directories made by grader versions before 2026-12-06 carry no marker and are left alone. So
    are the bench_grade_cwd_* directories: those are made by master_table.py (the working
    directory of its grading workers), not by this module, and carry no marker either.
    """
    removed = []
    try:
        now = time.time() if now is None else now
        with os.scandir(tempfile.gettempdir()) as it:
            entries = [e for e in it if e.name.startswith(_SANDBOX_PREFIX)]
    except OSError:
        return removed
    for e in entries:
        try:
            if e.is_symlink() or not e.is_dir(follow_symlinks=False) or getattr(os.path, "isjunction", lambda p: False)(e.path):
                continue
            marker = os.path.join(e.path, _SANDBOX_MARKER)
            st = os.lstat(marker)
            if not stat.S_ISREG(st.st_mode) or now - st.st_mtime < STALE_SANDBOX_S:
                continue
            with open(marker, encoding="utf-8", errors="replace") as f:
                if f.read(len(_SANDBOX_MARKER_TEXT) + 1) != _SANDBOX_MARKER_TEXT:
                    continue
        except OSError:
            continue                            # no marker, or not readable: not ours to delete
        _rmtree(e.path)                         # a file left read-only goes as well (2026-12-12)
        if not os.path.exists(e.path):
            removed.append(e.name)
    return removed


def _new_sandbox():
    """(root, cwd) - two fresh directories for ONE execution of model code.

    `root` holds the harness files; `cwd` is an EMPTY directory the child process runs in.
    Why (audit 2026-12-05, #15): only the project path used to set cwd. The python and stdio
    paths ran model programs in the CALLER's working directory - the benchmark directory, next
    to results_*.jsonl - so a model's `open("out.txt", "w")` or a demo that dumps a file landed
    in the corpus directory, and a relative read could see harness files. The caller removes
    `root` (which contains `cwd`) when the run is over - so whatever the program writes to `.`
    goes with it, and so does what it writes to `..` where it can (with RESTRICTED_TOKEN on that
    write is refused, see below). The project path rebuilds the project inside `cwd` instead of
    leaving it empty: its test has to import the project's modules from the working directory.

    `root` also gets the ownership marker that lets a later run remove it if this one cannot
    (_sweep_stale_sandboxes), and a third directory, `tmp` (_SANDBOX_TMP): the TEMP / TMP of the
    child, so that what a program writes "to the temp directory" goes with the sandbox as well
    (until 2026-12-06 the child was handed the grading host's own temp directory).

    With RESTRICTED_TOKEN on, `cwd` and `tmp` - and nothing else - are given the low-integrity
    label (_child_dir): they are where the child may write. `root` itself stays unlabelled, like
    every other directory of the account, so the child's token refuses it every write there: it
    cannot change or replace the program it is, the harness that checks it or the ownership
    marker, and cannot put a file beside them. Neither can a program of ANOTHER execution, which
    runs under the same token - until the review of the third-audit pass (2026-12-07) the whole
    sandbox carried the label, and a program could overwrite mut.py / prog.py in the sandbox of
    an execution running beside it (measured). What stays writable for every graded program is
    the `cwd` and the `tmp` of every sandbox that exists at that moment; for a project test that
    includes the project's files, which have to lie in the working directory.

    The host failing here - no temp directory, a full disk, a file system that takes no label -
    is LauncherError: the sandbox is removed again and the program is not run.
    """
    global _swept
    if not _swept:
        _swept = True
        _sweep_stale_sandboxes()
    try:
        root = tempfile.mkdtemp(prefix=_SANDBOX_PREFIX)
    except OSError as e:
        raise LauncherError("cannot create the sandbox of the grading child (%s: %s)" % (type(e).__name__, e)) from e
    try:
        _put(os.path.join(root, _SANDBOX_MARKER), _SANDBOX_MARKER_TEXT)
        cwd = os.path.join(root, "cwd")
        _child_dir(cwd)
        _child_dir(os.path.join(root, _SANDBOX_TMP))
    except BaseException:
        shutil.rmtree(root, ignore_errors=True)
        raise
    return root, cwd


def _child_dir(path):
    """Create `path`, a directory of a sandbox that the child may WRITE to: its working directory,
    its TEMP. With RESTRICTED_TOKEN on it gets the low-integrity label, inherited by everything
    created in it later (_label_low). LauncherError if the host cannot do either."""
    try:
        os.mkdir(path)
    except OSError as e:
        raise LauncherError("cannot create a directory in the sandbox of the grading child (%s: %s)" % (type(e).__name__, e)) from e
    if RESTRICTED_TOKEN and os.name == "nt":
        _label_low(path)


def _renew_child_dir(path):
    """An empty directory the child may write to, in place of `path`, between two runs of the same
    program -> the directory to use from now on. Used for the TEMP of the stdio path, which every
    case of a test used to share: a program that cached state in its temp directory saw the
    previous case's file (external audit of 2026-12-11, 6.1; SECURITY.md section 3 item 1 promised
    otherwise).

    Normally `path` itself, removed and made again with its label (_child_dir). Its processes are
    dead by then, but Windows releases their files a moment later, hence the retries; a file the
    program marked read-only is removed as well (_rmtree). Whatever still stays - a file the program
    made undeletable for the grader - stays where it is, and the next case gets a new directory
    beside it instead (_fresh_child_dir). What a program writes never raises LauncherError (review
    of the fix, 2026-12-12: the first version raised it when `path` could not be emptied, so a
    program that left a read-only file in its TEMP stopped the whole grading run)."""
    for attempt in range(6):
        _rmtree(path)
        if not os.path.exists(path):
            return _fresh_child_dir(path)
        time.sleep(0.05 * (attempt + 1))
    return _fresh_child_dir(path, beside=True)


def _fresh_child_dir(path, beside=False):
    """`path`, made as _child_dir makes it -> its name. With `beside`, or when something already
    stands at that name, a new directory with a random name next to it instead (tempfile.mkdtemp):
    only a program graded in this sandbox can have put something there - where the sandbox's own
    directory is writable for it, i.e. RESTRICTED_TOKEN off or a host other than Windows - and what
    it put there is its business, not the host's failure. LauncherError only when the host cannot
    make a directory at all."""
    if not beside:
        try:
            os.mkdir(path)
        except FileExistsError:
            pass
        except OSError as e:
            raise LauncherError("cannot create a directory in the sandbox of the grading child (%s: %s)" % (type(e).__name__, e)) from e
        else:
            if RESTRICTED_TOKEN and os.name == "nt":
                _label_low(path)
            return path
    try:
        path = tempfile.mkdtemp(prefix=os.path.basename(path) + "_", dir=os.path.dirname(path))
    except OSError as e:
        raise LauncherError("cannot create a directory in the sandbox of the grading child (%s: %s)" % (type(e).__name__, e)) from e
    if RESTRICTED_TOKEN and os.name == "nt":
        _label_low(path)
    return path


def _is_link(st):
    """An os.lstat result that is a symbolic link, a junction or any other reparse point (Windows)."""
    return bool(stat.S_ISLNK(st.st_mode) or getattr(st, "st_reparse_tag", 0)
                or getattr(st, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _rmtree(path):
    """shutil.rmtree that also takes files and directories the program marked read-only: on a
    failure it clears the mark and tries once more. Errors are ignored - the caller looks at what is
    left. (shutil.rmtree(ignore_errors=True) leaves a read-only file, and its directory, in place.)

    The second try must change nothing outside the tree. A program graded BESIDE this one can write
    into the directories of this sandbox (its `cwd` and `tmp` carry the label every graded program
    may write to), so at any moment it can put a junction or a link in place of a directory of the
    tree, and a path string resolved again then leads out of it. Hence the check and the change of
    the second try go through ONE handle, never through a path string resolved a second time (three
    reviews of 2026-12-12: the first version of this try cleared the mark through a junction swapped
    in after the first error; the second checked the path, but changed it through the path string
    again, so a swap between check and change still cleared the mark outside; and neither looked at
    hard links, which share their read-only mark with the file they name):
      Windows (_again_nt): the entry is opened without following it, and on that handle it must be
        the object os.lstat saw under its name, no link, junction or other reparse point, a file
        with exactly one name, and its final path must lie in the final path of the top. The mark
        is then cleared and the entry deleted through the same handle. While it is open Windows
        refuses to rename a directory above the entry, so nothing can be swapped in after the check.
      POSIX (_again_posix): removing an entry needs a writable directory, so the entry itself is
        never changed. Its directory is opened step by step from the top, each step relative to the
        last and without following a link (O_NOFOLLOW); the entry is checked relative to it (no
        link, a file with one name); then that directory is made writable through its descriptor and
        the entry removed relative to it.
    When anything is in doubt the entry stays where it is: its sandbox stays in the temp directory,
    and the clean-up of stale sandboxes tries again a day later with the same checks
    (_sweep_stale_sandboxes, which removes only what carries the marker) - so a hard link to a file
    elsewhere keeps its sandbox until somebody removes it by hand.
    Not covered: the FIRST try, shutil.rmtree itself, walks by path strings on Windows; a junction
    put in place between its listing of a directory and its removal of an entry makes it delete a
    file without the read-only mark outside the tree (SECURITY.md, section 3, item 1)."""
    top = os.path.abspath(path)
    try:
        top_st = os.lstat(top)
    except (OSError, ValueError):
        top_st = None
    if top_st is not None and (_is_link(top_st) or not stat.S_ISDIR(top_st.st_mode)):
        top_st = None                           # shutil.rmtree refuses it as well
    state = {}                                  # Windows: the final path of the top, found at the first error

    def again(func, p, _exc):
        if top_st is None or func not in (os.unlink, os.remove, os.rmdir):
            return
        try:
            if os.name == "nt":
                _again_nt(p, top, top_st, state)
            else:
                _again_posix(func, p, top, top_st)
        except (OSError, ValueError, NotImplementedError, OverflowError):
            pass
    try:
        if sys.version_info >= (3, 12):
            shutil.rmtree(path, onexc=again)
        else:
            shutil.rmtree(path, onerror=again)
    except OSError:
        pass


_NT_NO_FOLLOW = 0x02000000 | 0x00200000    # FILE_FLAG_BACKUP_SEMANTICS (directories) | FILE_FLAG_OPEN_REPARSE_POINT
_NT_READ_ATTRIBUTES, _NT_WRITE_ATTRIBUTES, _NT_DELETE = 0x80, 0x100, 0x10000


def _nt_handle(w, p, seen, access):
    """Windows: `p` opened without following it, when it is still the object `seen` (an os.lstat
    result) and no reparse point -> (descriptor, handle, os.fstat result); None otherwise. The
    caller closes the descriptor, which closes the handle."""
    h = w.k32.CreateFileW(p, access, 7, None, 3, _NT_NO_FOLLOW, None)  # 7: share all; 3: OPEN_EXISTING
    if not h or h == w.INVALID:
        return None
    try:
        fd = w.msvcrt.open_osfhandle(h, os.O_RDONLY)
    except Exception:
        w.k32.CloseHandle(h)
        return None
    try:
        now = os.fstat(fd)
        if seen.st_ino and os.path.samestat(seen, now) and not _is_link(now):
            return fd, h, now
    except (OSError, ValueError, OverflowError):
        pass
    os.close(fd)
    return None


def _nt_final_path(w, h):
    """Windows: the final path of the open handle `h` (normcase, without the \\\\?\\ prefix), or None."""
    size = 520
    for _ in range(3):
        buf = w.ctypes.create_unicode_buffer(size)
        n = w.k32.GetFinalPathNameByHandleW(h, buf, size, 0)
        if not n:
            return None
        if n < size:
            p = buf.value
            if p.startswith("\\\\?\\UNC\\"):
                p = "\\\\" + p[8:]
            elif p.startswith("\\\\?\\"):
                p = p[4:]
            return os.path.normcase(p)
        size = n + 1
    return None


def _again_nt(p, top, top_st, state):
    """The second try of _rmtree on Windows for the entry `p` (see there): checked and changed
    through one handle. Raises OSError or leaves the entry when anything is in doubt."""
    w = _win()
    if not w:
        return
    if "top" not in state:
        state["top"] = None
        got = _nt_handle(w, top, top_st, _NT_READ_ATTRIBUTES)
        if got:
            try:
                state["top"] = _nt_final_path(w, got[1])
            finally:
                os.close(got[0])
    top_real = state["top"]
    key, top_key = os.path.normcase(os.path.abspath(p)), os.path.normcase(top)
    if top_real is None or not (key == top_key or key.startswith(top_key + os.sep)):
        return
    seen = os.lstat(p)
    isdir = stat.S_ISDIR(seen.st_mode)
    if _is_link(seen) or (not isdir and seen.st_nlink != 1):
        return                                  # a link, or a file with a second name elsewhere
    got = _nt_handle(w, p, seen, _NT_READ_ATTRIBUTES | _NT_WRITE_ATTRIBUTES | _NT_DELETE)
    if not got:
        return
    fd, h, now = got
    try:
        real = _nt_final_path(w, h)
        if (not isdir and now.st_nlink != 1) or real is None or not (
                real == top_real if key == top_key else real.startswith(top_real + os.sep)):
            return
        c = w.ctypes
        basic = w.FILE_BASIC()
        if not w.k32.GetFileInformationByHandleEx(h, 0, c.byref(basic), c.sizeof(basic)):   # 0: FileBasicInfo
            return
        if basic.FileAttributes & 1:                                     # FILE_ATTRIBUTE_READONLY
            new = w.FILE_BASIC()
            new.FileAttributes = (basic.FileAttributes & ~1) or 0x80     # 0 would mean "unchanged": NORMAL
            if not w.k32.SetFileInformationByHandle(h, 0, c.byref(new), c.sizeof(new)):
                return
        gone = c.c_ubyte(1)                                              # FILE_DISPOSITION_INFO.DeleteFile
        w.k32.SetFileInformationByHandle(h, 4, c.byref(gone), 1)         # 4: FileDispositionInfo; gone on close
    finally:
        os.close(fd)


def _again_posix(func, p, top, top_st):
    """The second try of _rmtree off Windows for the entry `p` (see there): its directory is reached
    from the top by descriptors that follow no link, made writable through its descriptor, and the
    entry removed relative to it. Raises OSError or leaves the entry when anything is in doubt."""
    if not (hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY") and hasattr(os, "fchmod")
            and {os.open, os.stat, os.unlink, os.rmdir} <= os.supports_dir_fd):
        return
    ap = os.path.abspath(p)
    if not ap.startswith(top + os.sep):
        return                                  # the top itself: its directory is not part of the tree
    parts = ap[len(top) + 1:].split(os.sep)
    if any(x in ("", ".", "..") for x in parts):
        return
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
    fd = os.open(top, flags)
    try:
        if not os.path.samestat(os.fstat(fd), top_st):
            return
        for part in parts[:-1]:
            fd, up = os.open(part, flags, dir_fd=fd), fd
            os.close(up)
        st = os.stat(parts[-1], dir_fd=fd, follow_symlinks=False)
        isdir = stat.S_ISDIR(st.st_mode)
        if _is_link(st) or isdir != (func is os.rmdir) or (not isdir and st.st_nlink != 1):
            return
        os.fchmod(fd, stat.S_IRWXU)
        (os.rmdir if isdir else os.unlink)(parts[-1], dir_fd=fd)
    finally:
        os.close(fd)


def _put(path, text):
    """Write a harness file of a sandbox - a file whose NAME this module chose. A failure of the
    file system here is the host's (a full disk, a temp directory that has gone), never the
    model's: LauncherError. Text that cannot be encoded is the model's and raises as it always
    did (UnicodeEncodeError; the callers turn it into a failing verdict)."""
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    except OSError as e:
        raise LauncherError("cannot write %s into the sandbox of the grading child (%s: %s)"
                            % (os.path.basename(path), type(e).__name__, e)) from e


def _remove_sandbox(root):
    """Remove a sandbox. Its processes are dead by now (_run_child ends the whole tree), but
    Windows releases their files a moment after they die - hence the few short retries. A file the
    program marked read-only goes as well (_rmtree; since 2026-12-12 - such a file used to keep the
    whole sandbox in the temp directory, and the clean-up of stale sandboxes could not remove it
    either)."""
    for attempt in range(6):
        _rmtree(root)
        if not os.path.exists(root):
            return
        time.sleep(0.05 * (attempt + 1))


# Captured output per stream. A program that prints without end used to grow the GRADER's memory
# until its time limit - a minute of `while True: print(...)` is gigabytes. Beyond this bound the
# tree is ended and the run fails with "output limit exceeded". No corpus program comes near it.
OUTPUT_LIMIT_BYTES = 64 * 1024 * 1024

# Hard limits of the Job Object that holds one execution (third external review, error 8). Until
# 2026-12-06 the job bounded the process tree in time only: inside its window a program could
# commit all the memory of the grading host and start any number of processes.
#   JOB_PROCESS_MEMORY_BYTES  committed memory of ONE process of the execution
#   JOB_MEMORY_BYTES          committed memory of all its processes together
#   JOB_ACTIVE_PROCESSES      processes alive at the same time, the program itself included
# A limit set to 0 or None is not applied. What reaching one looks like to the program: an
# allocation fails (MemoryError in Python), the start of a further process fails (OSError). The
# program is not killed for it; the run fails only if the program then fails its checks, and the
# reason of such a failure names the limit Windows reported as reached (_Job.limits_hit).
# Chosen from a measurement, not from a guess - see the comment under the numbers.
JOB_PROCESS_MEMORY_BYTES = 1024 ** 3
JOB_MEMORY_BYTES = 2 * 1024 ** 3
JOB_ACTIVE_PROCESSES = 32
# Measured 2026-12-06 on the stored corpus: every execution of model code that grading the 7,610
# coding rows and the 384 coding rows of the sampling study needs - 4,373 distinct programs
# (3,952 python, 314 project, 107 stdio; all 33 tests that execute code) - run once through the
# launcher as it was (no limits, the grader's own token) and once through this one:
#   * committed memory of the process: median 9 MiB, 99th percentile 72 MiB; the largest of a
#     program that ended by itself 108 MiB (t13, the 150,000-entry cache). Four programs were
#     still growing when their 60 s were up: 0.9, 5.0, 7.1 and 10.9 GiB - on a host with 31.5 GiB
#     of RAM that grades several programs side by side;
#   * no program started a second process.
# 1 GiB per process is about nine times the largest program that ended by itself; 2 GiB for a
# run lets two processes reach their own limit, not more. 32 processes: the corpus needs one;
# the process pools of the standard library start one worker per core when not told otherwise
# (8 on the grading host), and 32 leaves room for that while it stops a program that keeps
# spawning.
# With the limits no verdict of the 4,373 changes, with the restricted token and without it.
# Three of the four runaway programs now fail on the memory limit, 4 s, 6 s and 35 s into the
# run, with a reason that names it, instead of holding gigabytes until the time limit ends them
# - the same verdict, another reason; the fourth (0.9 GiB) still ends at the time limit.

# The token of the child (third external review, error 8 and question 14). ON: every program is
# started with CreateProcessAsUser under a RESTRICTED, LOW-INTEGRITY copy of the grader's own
# token (_restricted_token), and the working directory and the temp directory of its sandbox
# carry the low-integrity label (_new_sandbox, _child_dir). Windows then refuses the program
# every WRITE to an object of medium integrity or higher - measured for the corpus directory,
# a folder outside it, the user profile, the Startup folder, the host's temp directory, the account's
# Run key in the registry and, since 2026-12-07, the directory of its own sandbox that holds its
# program and the harness - and lets it write where the label says "low": the working and temp
# directories of its sandbox, those of every other sandbox that exists at that moment (all
# executions run under the same token and their directories carry the same label), and whatever
# else on the host is labelled low (the profile's AppData\LocalLow is). The token keeps the
# account's identity, so the program can still READ whatever the account can, use the network,
# end any process of the account, and read and write the memory of a program of another
# execution (same account, same level): this is a write barrier for the account's FILES, not a
# sandbox and not a wall between two programs graded at the same time (SECURITY.md, section 3,
# item 10, has the measurements).
# Measured on the corpus together with the limits above: no verdict of 4,373 programs changes.
# If the token or the label cannot be set up the program is not run and LauncherError is raised
# (see there: it is not a verdict), as with the Job Object: no silent fallback to the weaker
# launcher.
# OFF: the launcher of the morning of 2026-12-06 - subprocess.Popen under the grader's own token -
# with the limits above. One switch, for a host where the token cannot be used; measure before
# trusting verdicts taken with the other setting on a new host.
# Windows only; elsewhere the switch has no effect.
RESTRICTED_TOKEN = True

_WIN = None     # ctypes bindings for the Windows calls of the launcher: loaded on first use, False if unavailable
_WIN_LOCK = threading.Lock()


class _Namespace:
    pass


def _win():
    """The Windows calls the launcher needs (a namespace), or False where they cannot be loaded."""
    global _WIN
    if _WIN is None:
        try:
            import ctypes, msvcrt, _winapi
            from ctypes import wintypes
            w = _Namespace()
            w.ctypes, w.msvcrt, w.winapi = ctypes, msvcrt, _winapi
            k32 = w.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            adv = w.adv = ctypes.WinDLL("advapi32", use_last_error=True)
            ntdll = w.ntdll = ctypes.WinDLL("ntdll")
            H, D, B, P = wintypes.HANDLE, wintypes.DWORD, wintypes.BOOL, ctypes.c_void_p
            SIZE = ctypes.c_size_t

            def api(dll, name, restype, *argtypes):
                f = getattr(dll, name)
                f.restype, f.argtypes = restype, argtypes
                return f
            # the Job Object
            api(k32, "CreateJobObjectW", H, P, wintypes.LPCWSTR)
            api(k32, "SetInformationJobObject", B, H, ctypes.c_int, P, D)
            api(k32, "AssignProcessToJobObject", B, H, H)
            api(k32, "TerminateJobObject", B, H, wintypes.UINT)
            api(k32, "CloseHandle", B, H)
            api(k32, "CreateIoCompletionPort", H, H, H, SIZE, D)
            api(k32, "GetQueuedCompletionStatus", B, H, ctypes.POINTER(D), ctypes.POINTER(SIZE), ctypes.POINTER(P), D)
            api(ntdll, "NtResumeProcess", ctypes.c_long, H)
            # the restricted token, the label of the sandbox, the start of the child
            api(k32, "LocalFree", P, P)
            api(k32, "InitializeProcThreadAttributeList", B, P, D, D, ctypes.POINTER(SIZE))
            api(k32, "UpdateProcThreadAttribute", B, P, D, SIZE, P, SIZE, P, P)
            api(k32, "DeleteProcThreadAttributeList", None, P)
            api(adv, "OpenProcessToken", B, H, D, ctypes.POINTER(H))
            api(adv, "CreateRestrictedToken", B, H, D, D, P, D, P, D, P, ctypes.POINTER(H))
            api(adv, "ConvertStringSidToSidW", B, wintypes.LPCWSTR, ctypes.POINTER(P))
            api(adv, "GetLengthSid", D, P)
            api(adv, "SetTokenInformation", B, H, ctypes.c_int, P, D)
            api(adv, "ConvertStringSecurityDescriptorToSecurityDescriptorW", B, wintypes.LPCWSTR, D, ctypes.POINTER(P), P)
            api(adv, "GetSecurityDescriptorSacl", B, P, ctypes.POINTER(B), ctypes.POINTER(P), ctypes.POINTER(B))
            api(adv, "SetNamedSecurityInfoW", D, wintypes.LPCWSTR, ctypes.c_int, D, P, P, P, P)
            # the second try of the clean-up (_rmtree): one entry, checked and changed through one handle
            api(k32, "CreateFileW", H, wintypes.LPCWSTR, D, D, P, D, D, H)
            api(k32, "GetFinalPathNameByHandleW", D, H, wintypes.LPWSTR, D, D)
            api(k32, "GetFileInformationByHandleEx", B, H, ctypes.c_int, P, D)
            api(k32, "SetFileInformationByHandle", B, H, ctypes.c_int, P, D)

            class FILE_BASIC(ctypes.Structure):         # FILE_BASIC_INFO; a time of 0 is left as it is
                _fields_ = [("CreationTime", ctypes.c_int64), ("LastAccessTime", ctypes.c_int64),
                            ("LastWriteTime", ctypes.c_int64), ("ChangeTime", ctypes.c_int64),
                            ("FileAttributes", wintypes.DWORD)]
            w.FILE_BASIC, w.INVALID = FILE_BASIC, H(-1).value

            class BASIC(ctypes.Structure):
                _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                            ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                            ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                            ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                            ("SchedulingClass", wintypes.DWORD)]

            class IOC(ctypes.Structure):
                _fields_ = [(n, ctypes.c_uint64) for n in
                            ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                             "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

            class EXT(ctypes.Structure):
                _fields_ = [("BasicLimitInformation", BASIC), ("IoInfo", IOC),
                            ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                            ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]

            class PORT(ctypes.Structure):               # JOBOBJECT_ASSOCIATE_COMPLETION_PORT
                _fields_ = [("CompletionKey", P), ("CompletionPort", H)]

            class SIDATTR(ctypes.Structure):            # SID_AND_ATTRIBUTES, the body of TOKEN_MANDATORY_LABEL
                _fields_ = [("Sid", P), ("Attributes", D)]

            class STARTUPINFO(ctypes.Structure):
                _fields_ = [("cb", D), ("lpReserved", wintypes.LPWSTR), ("lpDesktop", wintypes.LPWSTR),
                            ("lpTitle", wintypes.LPWSTR), ("dwX", D), ("dwY", D), ("dwXSize", D), ("dwYSize", D),
                            ("dwXCountChars", D), ("dwYCountChars", D), ("dwFillAttribute", D), ("dwFlags", D),
                            ("wShowWindow", wintypes.WORD), ("cbReserved2", wintypes.WORD), ("lpReserved2", P),
                            ("hStdInput", H), ("hStdOutput", H), ("hStdError", H)]

            class STARTUPINFOEX(ctypes.Structure):
                _fields_ = [("StartupInfo", STARTUPINFO), ("lpAttributeList", P)]

            class PROCINFO(ctypes.Structure):
                _fields_ = [("hProcess", H), ("hThread", H), ("dwProcessId", D), ("dwThreadId", D)]
            api(adv, "CreateProcessAsUserW", B, H, wintypes.LPCWSTR, wintypes.LPWSTR, P, P, B, D, P, wintypes.LPCWSTR,
                ctypes.POINTER(STARTUPINFOEX), ctypes.POINTER(PROCINFO))
            w.EXT, w.PORT, w.SIDATTR, w.STARTUPINFOEX, w.PROCINFO = EXT, PORT, SIDATTR, STARTUPINFOEX, PROCINFO
            w.H, w.D, w.B, w.P, w.SIZE = H, D, B, P, SIZE
            w.token = None                              # _restricted_token: made once per grading process
            _WIN = w
        except Exception:
            _WIN = False
    return _WIN


class LauncherError(RuntimeError):
    """The HOST could not set an execution up - no sandbox, no Job Object, no restricted token, no
    label, no child process - so the program was not run.

    This is not a verdict about the model and is not turned into one: run_python, run_stdio,
    run_project and grade_one let it through (review of the third-audit pass, 2026-12-07). Until
    then such a row failed with a reason "runner-error: ...", which a caller could not tell from a
    failing answer - on a host where, say, the temp directory takes no integrity label every
    executed cell of the table would have been a model's FAIL, cached and published. Raised, it
    reaches master_table.py as a crash of the grader on that row: reported, not cached, and the
    report builders refuse a table that holds one (master_table.load_cells).
    Nothing a model writes can cause it: every place that raises it handles only names, paths
    and handles this module chose itself. ("runner-error" stays the reason of a row whose own
    text cannot be put to work - e.g. code that cannot be encoded for the file it is written to.)
    """


def _need_win():
    w = _win()
    if not w:
        raise LauncherError("the Windows calls that confine the grading child (Job Object, restricted token) cannot be loaded")
    return w


# What Windows reports to the job's completion port when a limit is reached (JOB_OBJECT_MSG_*).
_JOB_MESSAGES = {3: "processes", 9: "memory per process", 10: "memory"}


class _Job:
    """A Windows Job Object holding ONE execution of model code and everything it starts.

    Why (security review 2026-12-05): the time limit used to kill only the direct child. A
    process the program had started lived on after the kill, and if it had inherited the output
    pipe the grader kept waiting for it - 8.2 s under a 3 s limit, and without end for a
    descendant that never exits. A job is the kernel's own list of a process and its descendants:
    terminating it ends them all, a process cannot leave it (breakaway is not allowed), and
    KILL_ON_JOB_CLOSE ends them as well when the grader itself dies, since the last handle to the
    job closes with it.

    Since 2026-12-06 the job also carries hard limits on memory and on the number of processes
    (JOB_PROCESS_MEMORY_BYTES, JOB_MEMORY_BYTES, JOB_ACTIVE_PROCESSES). If they cannot be set the
    program is not run. Which limit a run reached is read from the job's completion port
    (limits_hit); the port is a convenience for the reason string - if it cannot be set up the
    limits hold all the same and the reason just does not name them.
    """

    def __init__(self):
        w = _win()
        self.h = w.k32.CreateJobObjectW(None, None) if w else None
        self.port = None
        if not self.h:
            raise LauncherError("cannot create a Job Object for the grading child")
        info = w.EXT()
        basic = info.BasicLimitInformation
        basic.LimitFlags = 0x2000                               # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if JOB_PROCESS_MEMORY_BYTES:
            basic.LimitFlags |= 0x100                           # JOB_OBJECT_LIMIT_PROCESS_MEMORY
            info.ProcessMemoryLimit = int(JOB_PROCESS_MEMORY_BYTES)
        if JOB_MEMORY_BYTES:
            basic.LimitFlags |= 0x200                           # JOB_OBJECT_LIMIT_JOB_MEMORY
            info.JobMemoryLimit = int(JOB_MEMORY_BYTES)
        if JOB_ACTIVE_PROCESSES:
            basic.LimitFlags |= 0x8                             # JOB_OBJECT_LIMIT_ACTIVE_PROCESS
            basic.ActiveProcessLimit = int(JOB_ACTIVE_PROCESSES)
        if not w.k32.SetInformationJobObject(self.h, 9, w.ctypes.byref(info), w.ctypes.sizeof(info)):   # 9: extended limits
            self.close()
            raise LauncherError("cannot configure the Job Object of the grading child")
        port = w.k32.CreateIoCompletionPort(w.H(-1), None, 0, 1)
        if port:
            assoc = w.PORT(None, port)
            if w.k32.SetInformationJobObject(self.h, 7, w.ctypes.byref(assoc), w.ctypes.sizeof(assoc)):  # 7: completion port
                self.port = port
            else:
                w.k32.CloseHandle(port)

    def adopt(self, proc):
        """Put the (still suspended) process into the job, then let it run."""
        w = _win()
        handle = int(proc._handle)
        if not w.k32.AssignProcessToJobObject(self.h, handle) or w.ntdll.NtResumeProcess(handle) != 0:
            raise LauncherError("cannot place the grading child in its Job Object")

    def limits_hit(self):
        """The limits Windows has reported as reached since the last call, in the words of a reason
        string: "memory per process (N MiB)", "memory (N MiB in all)", "processes (N at a time)".
        Windows does not promise to deliver these messages; an empty answer is not proof that no
        limit was reached."""
        if not self.port:
            return []
        w = _win()
        code, key, pid = w.D(), w.SIZE(), w.P()
        seen = set()
        while w.k32.GetQueuedCompletionStatus(self.port, w.ctypes.byref(code), w.ctypes.byref(key), w.ctypes.byref(pid), 0):
            seen.add(_JOB_MESSAGES.get(code.value))
        mib = 1024 * 1024
        words = {"memory per process": "memory per process (%d MiB)" % ((JOB_PROCESS_MEMORY_BYTES or 0) // mib),
                 "memory": "memory (%d MiB in all)" % ((JOB_MEMORY_BYTES or 0) // mib),
                 "processes": "processes (%d at a time)" % (JOB_ACTIVE_PROCESSES or 0)}
        return [words[k] for k in ("memory per process", "memory", "processes") if k in seen]

    def kill(self):
        if self.h:
            _win().k32.TerminateJobObject(self.h, 1)

    def close(self):
        if self.port:
            _win().k32.CloseHandle(self.port)
            self.port = None
        if self.h:
            _win().k32.CloseHandle(self.h)
            self.h = None


def _restricted_token():
    """The token a child is started under when RESTRICTED_TOKEN is on; made once per grading
    process, from the process's own token:
      * CreateRestrictedToken with DISABLE_MAX_PRIVILEGE | LUA_TOKEN - every privilege but the
        one to traverse directories is removed (shutting the machine down, loading drivers,
        debugging other processes, ...), and administrator groups, should the grader ever be
        started elevated, count for denials only (the elevated case has not been run);
      * integrity level LOW (S-1-16-4096). Every object without a label of its own is "medium",
        and Windows refuses a low process write access to anything medium or above.
    The token still names the same user: READ access is what the account has.
    """
    w = _need_win()
    with _WIN_LOCK:
        if w.token is None:
            c = w.ctypes
            own, new, sid = w.H(), w.H(), w.P()
            try:
                # TOKEN_ASSIGN_PRIMARY | TOKEN_DUPLICATE | TOKEN_QUERY | TOKEN_ADJUST_DEFAULT
                if not w.adv.OpenProcessToken(w.H(w.winapi.GetCurrentProcess()), 0x1 | 0x2 | 0x8 | 0x80, c.byref(own)):
                    raise LauncherError("cannot open the grader's own token (error %d)" % c.get_last_error())
                if not w.adv.CreateRestrictedToken(own, 0x1 | 0x4, 0, None, 0, None, 0, None, c.byref(new)):
                    raise LauncherError("cannot create the restricted token of the grading child (error %d)" % c.get_last_error())
                if not w.adv.ConvertStringSidToSidW("S-1-16-4096", c.byref(sid)):
                    raise LauncherError("cannot build the low-integrity SID (error %d)" % c.get_last_error())
                label = w.SIDATTR(sid, 0x20)                    # SE_GROUP_INTEGRITY
                if not w.adv.SetTokenInformation(new, 25, c.byref(label), c.sizeof(label) + w.adv.GetLengthSid(sid)):   # 25: TokenIntegrityLevel
                    raise LauncherError("cannot lower the integrity level of the grading child's token (error %d)" % c.get_last_error())
                w.token, new = new, w.H()
            finally:
                if sid:
                    w.k32.LocalFree(sid)
                for h in (own, new):
                    if h:
                        w.k32.CloseHandle(h)
    return w.token


def _label_low(path):
    """Give directory `path` the low-integrity label, inherited by everything created in it later:
    a place a child under the restricted token may write to - ANY such child, not only the one of
    this execution. Only ever called on a directory this module has just created inside a
    sandbox (_child_dir). LauncherError if Windows refuses (a file system without labels)."""
    w = _need_win()
    c = w.ctypes
    sd, sacl, present, defaulted = w.P(), w.P(), w.B(), w.B()
    # S: a system ACL holding one mandatory label (ML) - inherited by files and directories (OICI),
    # no write-up (NW), level low (LW)
    if not w.adv.ConvertStringSecurityDescriptorToSecurityDescriptorW("S:(ML;OICI;NW;;;LW)", 1, c.byref(sd), None):
        raise LauncherError("cannot build the low-integrity label (error %d)" % c.get_last_error())
    try:
        if not w.adv.GetSecurityDescriptorSacl(sd, c.byref(present), c.byref(sacl), c.byref(defaulted)) or not sacl:
            raise LauncherError("cannot build the low-integrity label (error %d)" % c.get_last_error())
        rc = w.adv.SetNamedSecurityInfoW(path, 1, 0x10, None, None, None, sacl)    # SE_FILE_OBJECT, LABEL_SECURITY_INFORMATION
        if rc:
            raise LauncherError("cannot label the sandbox of the grading child as low integrity (error %d)" % rc)
    finally:
        w.k32.LocalFree(sd)


class _TokenChild:
    """One child process started SUSPENDED under the restricted token (CreateProcessAsUser), with
    the three pipes of a grading run: the part of subprocess.Popen that _run_child uses (stdin,
    stdout, stderr, _handle, poll, wait, kill, returncode). subprocess cannot start a process
    under another token, hence this class.

    Only the three standard handles are inherited (an explicit handle list, as subprocess passes
    one): a child never holds a pipe of another execution, so parallel executions in one grading
    process cannot keep each other's output pipes open.
    """

    def __init__(self, args, cwd, env, feed_stdin):
        w = _need_win()
        c, api = w.ctypes, w.winapi
        token = _restricted_token()
        self.args, self.returncode, self._handle, self.pid = args, None, None, None
        self.stdin = self.stdout = self.stderr = None
        ours, theirs, attrs = [], [], None          # handles to close on failure / in any case

        def inheritable(handle):
            dup = api.DuplicateHandle(api.GetCurrentProcess(), handle, api.GetCurrentProcess(), 0, True, api.DUPLICATE_SAME_ACCESS)
            theirs.append(dup)
            return dup
        try:
            out_r, out_w = api.CreatePipe(None, 0)
            ours.append(out_r); theirs.append(out_w)
            err_r, err_w = api.CreatePipe(None, 0)
            ours.append(err_r); theirs.append(err_w)
            if feed_stdin:
                in_r, in_w = api.CreatePipe(None, 0)
                theirs.append(in_r); ours.append(in_w)
                h_in = inheritable(in_r)
            else:
                nul = os.open(os.devnull, os.O_RDONLY)
                try:
                    h_in = inheritable(w.msvcrt.get_osfhandle(nul))
                finally:
                    os.close(nul)
            h_out, h_err = inheritable(out_w), inheritable(err_w)
            handles = (w.H * 3)(h_in, h_out, h_err)
            size = w.SIZE()
            w.k32.InitializeProcThreadAttributeList(None, 1, 0, c.byref(size))
            attrs = c.create_string_buffer(size.value)
            if not w.k32.InitializeProcThreadAttributeList(attrs, 1, 0, c.byref(size)):
                attrs = None
                raise LauncherError("cannot prepare the start of the grading child (error %d)" % c.get_last_error())
            if not w.k32.UpdateProcThreadAttribute(attrs, 0, 0x00020002, handles, c.sizeof(handles), None, None):  # HANDLE_LIST
                raise LauncherError("cannot prepare the start of the grading child (error %d)" % c.get_last_error())
            si = w.STARTUPINFOEX()
            si.StartupInfo.cb = c.sizeof(si)
            si.StartupInfo.dwFlags = 0x100                      # STARTF_USESTDHANDLES
            si.StartupInfo.hStdInput, si.StartupInfo.hStdOutput, si.StartupInfo.hStdError = h_in, h_out, h_err
            si.lpAttributeList = c.cast(attrs, w.P)
            block = c.create_unicode_buffer("".join("%s=%s\0" % kv for kv in sorted(env.items(), key=lambda kv: kv[0].upper())) + "\0")
            command = c.create_unicode_buffer(subprocess.list2cmdline(args))
            info = w.PROCINFO()
            # CREATE_SUSPENDED | CREATE_UNICODE_ENVIRONMENT | EXTENDED_STARTUPINFO_PRESENT
            if not w.adv.CreateProcessAsUserW(token, args[0], command, None, None, True, 0x4 | 0x400 | 0x80000,
                                              block, cwd, c.byref(si), c.byref(info)):
                raise LauncherError("cannot start the grading child under the restricted token (error %d)" % c.get_last_error())
            w.k32.CloseHandle(info.hThread)
            self._handle, self.pid = int(info.hProcess), int(info.dwProcessId)
            try:
                # the parent's ends become files; from here on closing them is the caller's business
                self.stdout = os.fdopen(w.msvcrt.open_osfhandle(out_r, os.O_RDONLY), "rb")
                ours.remove(out_r)
                self.stderr = os.fdopen(w.msvcrt.open_osfhandle(err_r, os.O_RDONLY), "rb")
                ours.remove(err_r)
                if feed_stdin:
                    self.stdin = os.fdopen(w.msvcrt.open_osfhandle(in_w, 0), "wb")
                    ours.remove(in_w)
            except BaseException:               # never leave a suspended child behind
                try:
                    api.TerminateProcess(self._handle, 1)
                except OSError:
                    pass
                self.release()
                raise
        finally:
            if attrs is not None:
                w.k32.DeleteProcThreadAttributeList(attrs)
            for h in theirs + ours:                 # the child has its own copies; on failure, ours too
                try:
                    api.CloseHandle(h)
                except OSError:
                    pass

    def poll(self):
        if self.returncode is None and self._handle is not None:
            api = _win().winapi
            if api.WaitForSingleObject(self._handle, 0) == api.WAIT_OBJECT_0:
                self.returncode = api.GetExitCodeProcess(self._handle)
        return self.returncode

    def wait(self, timeout=None):
        if self.returncode is None and self._handle is not None:
            api = _win().winapi
            ms = api.INFINITE if timeout is None else max(0, int(timeout * 1000))
            if api.WaitForSingleObject(self._handle, ms) == api.WAIT_TIMEOUT:
                raise subprocess.TimeoutExpired(self.args, timeout)
            self.returncode = api.GetExitCodeProcess(self._handle)
        return self.returncode

    def kill(self):
        if self.returncode is None and self._handle is not None:
            _win().winapi.TerminateProcess(self._handle, 1)

    def release(self):
        """Close the process handle (the pipes are closed by _run_child)."""
        if self._handle is not None:
            try:
                _win().winapi.CloseHandle(self._handle)
            except OSError:
                pass
            self._handle = None


class _ChildResult:
    """What a finished child left: returncode, stdout, stderr (text), and the limits of its job
    that Windows reported as reached (_Job.limits_hit)."""
    def __init__(self, returncode, stdout, stderr, limits=()):
        self.returncode, self.stdout, self.stderr, self.limits = returncode, stdout, stderr, list(limits)


def _limit_note(run):
    """" [limit of the run reached: ...]" for a _ChildResult or a TimeoutExpired of _run_child whose
    job reported a limit as reached, else "". Added to the reason of a FAILING run only: the limit
    may be why the program failed, and a reader must be able to see that."""
    hit = getattr(run, "limits", None)
    return " [limit of the run reached: %s]" % ", ".join(hit) if hit else ""


def _drain(stream, chunks, overflow):
    """Reader thread: collect a pipe as bytes until it closes; flag output beyond the limit."""
    size = 0
    try:
        while True:
            chunk = stream.read1(65536)
            if not chunk:
                return
            size += len(chunk)
            if size > OUTPUT_LIMIT_BYTES:
                overflow.set()                  # keep reading (and dropping) so nothing blocks
            else:
                chunks.append(chunk)
    except (OSError, ValueError):
        pass


def _feed(pipe, data):
    """Writer thread: the test's input, then EOF. A program that exits without reading is fine."""
    try:
        pipe.write(data)
    except (OSError, ValueError):
        pass
    finally:
        try:
            pipe.close()
        except (OSError, ValueError):
            pass


def _text(chunks):
    # what subprocess's text mode did: UTF-8, undecodable bytes replaced, universal newlines
    return b"".join(chunks).decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n")


def _run_child(script, cwd, timeout, stdin=None, tmp=None):
    """Run one grading program and everything it starts; -> _ChildResult, or TimeoutExpired.

    Every execution of model code goes through here, so the environment, the encoding, the
    working directory, the limits and the time limit cannot differ between paths.

    The time limit is a hard bound on the whole process TREE. On Windows the child is created
    suspended, placed in a Job Object and only then allowed to run, so nothing it starts can be
    outside the job; the job is terminated when the time is up AND when the program itself has
    exited - whatever it left running dies then, and with it the last writer of the output
    pipes, so this function returns. If the job cannot be set up the program is not run at all
    (LauncherError - not a verdict, see that class): a limit that silently binds only sometimes
    is what this replaces. Elsewhere the child leads its own process group, which is killed the
    same way (a program that calls setsid escapes that; not exercised - the grading host is
    Windows).

    The same job limits memory and the number of processes (_Job), and with RESTRICTED_TOKEN on
    the child is started under the restricted low-integrity token (_TokenChild) - or not at all.
    A child that cannot be started at all (the system refuses the process or its pipes) is
    LauncherError as well.

    A consequence of ending the tree when the direct child exits: "the program" is that one
    process. On Windows os.execv() does not replace a process, it starts a successor and exits -
    so a program that re-launches itself that way is over at that moment, the successor is ended
    with the job and its output does not count (a stdio case then fails with "wrong output:
    got []"). Before 2026-12-06 the grader read the pipe until every holder had closed it, so
    such a program passed - and a background process holding the pipe kept the grader waiting,
    which is what had to go. No corpus row calls os.exec* or os.spawn* (searched 2026-12-06).

    stdin: the test's input, byte for byte (UTF-8), or no stdin at all (the null device): an
    inherited console would make `input()` in model code wait for the operator's keyboard until
    the timeout - a verdict that depends on how the grading run was launched. Until 2026-12-06
    the input went through a text layer that turned every "\\n" into "\\r\\n" on Windows; a
    program that reads sys.stdin.buffer saw line ends the task never had.

    tmp: the directory handed to the child as TEMP and TMP - the `tmp` of its sandbox
    (_new_sandbox); every caller in this module passes it. Without it the child gets the temp
    directory of the grading process.
    """
    job = _Job() if os.name == "nt" else None
    env = dict(_SAFE_ENV, TEMP=tmp, TMP=tmp) if tmp else _SAFE_ENV
    proc = None
    out, err, overflow = [], [], threading.Event()
    threads = []
    timed_out = False
    limits = []
    try:
        try:
            if job and RESTRICTED_TOKEN:
                proc = _TokenChild([PY, script], cwd, env, stdin is not None)
            else:
                kw = {"creationflags": 0x4} if job else {"start_new_session": True}     # 0x4: CREATE_SUSPENDED
                proc = subprocess.Popen([PY, script], cwd=cwd, env=env,
                                        stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw)
        except OSError as e:                    # the interpreter, the script and the directory are this module's own
            raise LauncherError("cannot start the grading child (%s: %s)" % (type(e).__name__, e)) from e
        threads =[threading.Thread(target=_drain, args=(proc.stdout, out, overflow), daemon=True),
                   threading.Thread(target=_drain, args=(proc.stderr, err, overflow), daemon=True)]
        if stdin is not None:
            threads.append(threading.Thread(target=_feed, args=(proc.stdin, stdin.encode("utf-8", "replace")), daemon=True))
        if job:
            job.adopt(proc)
        for t in threads:
            t.start()
        deadline = time.monotonic() + timeout
        while proc.poll() is None and not overflow.is_set():
            left = deadline - time.monotonic()
            if left <= 0:
                timed_out = True
                break
            try:
                proc.wait(timeout=min(left, 0.2))
            except subprocess.TimeoutExpired:
                pass
    finally:
        if proc is not None:
            _end_tree(proc, job)
            for t in threads:
                if t.is_alive():
                    t.join(timeout=5)           # the pipes close once the tree is dead
            for pipe in (proc.stdin, proc.stdout, proc.stderr):
                try:
                    if pipe and not any(t.is_alive() for t in threads):
                        pipe.close()
                except (OSError, ValueError):
                    pass
            if isinstance(proc, _TokenChild):
                proc.release()
        if job:
            try:
                limits = job.limits_hit()
            except Exception:
                limits = []                     # the note is a convenience; it must never cost a verdict
            job.close()
    if timed_out:
        expired = subprocess.TimeoutExpired([PY, script], timeout)
        expired.limits = limits
        raise expired
    if overflow.is_set():
        limit = "output limit exceeded (more than %d MiB printed)" % (OUTPUT_LIMIT_BYTES // (1024 * 1024))
        return _ChildResult(proc.returncode or 1, _text(out), _text(err) + "\n" + limit, limits)
    return _ChildResult(proc.returncode, _text(out), _text(err), limits)


def _end_tree(proc, job):
    """End the child and every process it started - at the time limit, and after a normal exit."""
    try:
        if job:
            job.kill()
        elif os.name != "nt":
            os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        pass
    if proc.poll() is None:
        try:
            proc.kill()
        except OSError:
            pass
    try:
        proc.wait(timeout=10)
    except Exception:
        pass


def _last_error_line(p):
    err = (p.stderr or "").strip()
    return err.splitlines()[-1] if err else f"exit {p.returncode}"


# The pass marker. The verifying script prints it after the last check, and a run passes only if
# it exits 0 AND its output contains the marker. Until 2026-12-06 the marker was the fixed
# string below, so a program that printed that string and exited 0 passed asserts that cannot
# pass. Now every execution gets its own random marker (_new_marker), which a program cannot
# know from the prompt, from this source file or from an earlier run.
# What that does NOT stop (see SECURITY.md): model code runs in the same interpreter as the
# checks. A program that inspects its harness - reads the verifying script from disk, walks the
# call stack, patches what the asserts call - can still award itself a pass.
_MARKER = "OK_VERIFIED"


def _new_marker():
    return _MARKER + "_" + secrets.token_hex(16)


def _verdict(p, marker):
    ok = p.returncode == 0 and marker in (p.stdout or "")
    return ok, ("ok" if ok else _last_error_line(p) + _limit_note(p))


# A `from __future__` import has to be the first statement of its module. The preamble of a test
# is put in FRONT of the model's code, so such a line in the code became a SyntaxError (external
# audit of 2026-12-11, 6.1: a correct answer failed for it; no stored answer has the shape). Each
# such line is moved in front of the preamble - a line that opens a bracket it does not close (a
# future import over several lines) is left where it is.
_FUTURE_LINE = re.compile(r"(?m)^from[ \t]+__future__[ \t]+import[^\n]*(?:\n|\Z)")


def _with_preamble(preamble, code):
    """The model's code with the test's preamble in front of it (see _FUTURE_LINE)."""
    if not preamble:
        return code
    futures = _FUTURE_LINE.findall(code)
    if not futures or any(f.count("(") != f.count(")") for f in futures):
        return preamble + "\n\n" + code
    return "".join(f.rstrip("\n") + "\n" for f in futures) + preamble + "\n\n" + _FUTURE_LINE.sub("", code)


def _marker_lines(marker):
    """The last statement of a verifying script: print the pass marker. Written to the file
    descriptor of stdout under a name the model's namespace cannot hold (a dunder name, which the
    driver does not copy over): a model that defines its own `print` - a no-op, a logger - or
    points sys.stdout elsewhere used to swallow the marker, and a correct answer failed with
    "exit 0" (external audit of 2026-12-11, 6.1). What the script printed before still comes out
    first: the buffers of sys.stdout are flushed in front of the marker where they can be."""
    return ("\nimport os as __bench_os__, sys as __bench_sys__\n"
            "try:\n    __bench_sys__.__stdout__.flush()\nexcept Exception:\n    pass\n"
            "__bench_os__.write(1, (%r + '\\n').encode('ascii'))\n" % marker)


def _run_python_as_module(code, asserts, timeout, preamble):
    """Model code is imported as a MODULE; the verification runs in a driver script."""
    d, marker = None, _new_marker()
    try:
        d, cwd = _new_sandbox()
        mut = os.path.join(d, "mut.py")
        _put(mut, _with_preamble(preamble, code))
        drv = os.path.join(d, "drv.py")
        _put(drv, "import runpy\n"
                  "_ns = runpy.run_path(%r, run_name='__model_under_test__')\n"
                  "globals().update({k: v for k, v in _ns.items()\n"
                  "                  if not (k.startswith('__') and k.endswith('__'))})\n"
                  "\n# ---- verification ----\n" % mut
                  + asserts + _marker_lines(marker))
        return _verdict(_run_child(drv, cwd, timeout, tmp=os.path.join(d, _SANDBOX_TMP)), marker)
    except subprocess.TimeoutExpired as e:
        return False, f"timeout>{timeout}s" + _limit_note(e)
    except LauncherError:
        raise                                   # the host's failure, not a verdict about the model
    except Exception as e:
        return False, f"runner-error: {e}"
    finally:
        if d:
            _remove_sandbox(d)


def _run_python_inline(code, asserts, timeout, preamble):
    """Legacy path: model code and verification in ONE script, so the code is `__main__`."""
    marker = _new_marker()
    script = _with_preamble(preamble, code) + "\n\n# ---- verification ----\n" + asserts + _marker_lines(marker)
    d = None
    try:
        d, cwd = _new_sandbox()
        path = os.path.join(d, "main.py")
        _put(path, script)
        return _verdict(_run_child(path, cwd, timeout, tmp=os.path.join(d, _SANDBOX_TMP)), marker)
    except subprocess.TimeoutExpired as e:
        return False, f"timeout>{timeout}s" + _limit_note(e)
    except LauncherError:
        raise
    except Exception as e:
        return False, f"runner-error: {e}"
    finally:
        if d:
            _remove_sandbox(d)


def run_python(code: str, asserts: str, timeout: int = 60, preamble: str = "", forbid=()):
    """Verify the model's code against the test's asserts.

    The code runs as a MODULE, not as `__main__`. Models routinely append a demo or a
    self-test behind `if __name__ == "__main__":` - a block a human reviewer would never
    execute when importing the function. The single-script path DID execute it, so a buggy
    demo, or one whose own expected value was wrong, killed the process before our asserts
    ran: that is a presentation penalty, not a capability measurement.

    Code that DEFINES the names the asserts need inside its own main-guard only works as
    `__main__`, so when module mode fails on guarded code the legacy path is retried. No
    model can therefore score lower than it did before this change.
    """
    if forbid:
        bad = forbidden_calls(code, forbid)
        if bad:
            return False, "forbidden call: " + ", ".join(bad)
    ok, reason = _run_python_as_module(code, asserts, timeout, preamble)
    if ok or reason.startswith("timeout") or not _MAIN_GUARD.search(code):
        return ok, reason
    ok2, reason2 = _run_python_inline(code, asserts, timeout, preamble)
    return (True, reason2 + " (as __main__)") if ok2 else (ok, reason)


def _sql_no_files(action, *_):
    # ATTACH is the one way a single SQL statement reaches the filesystem (VACUUM INTO attaches
    # its target too). The fixture is an in-memory database; nothing a test needs is denied.
    return sqlite3.SQLITE_DENY if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH) else sqlite3.SQLITE_OK


def _sqlite_rows(query, setup, max_rows):
    """Rows of `query` over a fresh in-memory database built by `setup` (at most `max_rows`).

    The query is model-written and runs IN THIS PROCESS, so it gets the bounds a subprocess
    would have got: no file access, a time limit (a runaway recursive CTE would otherwise hang
    the whole grading run, with nothing to kill it), and a row limit (the same CTE can also
    produce rows without end; a result longer than the expected one is wrong whatever follows).
    """
    con = sqlite3.connect(":memory:")
    try:
        try:
            con.executescript(setup)
        except sqlite3.Error as e:
            raise TestDefinitionError(f"sqlite fixture does not load: {e}") from e
        # The answer READS the tables: each prompt (t06, t15, t20) asks for one query that returns
        # rows of the given data. Until the external audit of 2026-12-11 (6.1) a DELETE / INSERT /
        # UPDATE ... RETURNING that returned the expected rows passed; such a statement now fails
        # with "attempt to write a readonly database". No stored verdict moves (the 690 stored
        # sqlite answers, measured 2026-12-11).
        con.execute("PRAGMA query_only = ON")
        deadline = time.monotonic() + SQL_TIMEOUT_S
        con.set_progress_handler(lambda: time.monotonic() > deadline, 10000)  # truthy = interrupt
        con.set_authorizer(_sql_no_files)
        return [list(r) for r in con.execute(query).fetchmany(max_rows)]
    finally:
        con.close()


def run_sqlite(query: str, setup: str, expected, more_cases=()):
    """The query must return `expected` on `setup` AND, for every entry of `more_cases`
    ({"setup": ..., "expected": ...}), that entry's expected rows on that entry's setup.

    One fixture cannot tell a query that is right from one that is right on that data only
    (t06: 25 models passed the single fixture and fail the NULL branch the prompt requires).
    """
    # A malformed case is the TEST's defect and is reported as one. It used to surface as a bare
    # KeyError / TypeError from the lines below - indistinguishable, in the per-cell crash report
    # of the aggregator, from something the model's query had done.
    extra = more_cases or ()
    if not isinstance(extra, (list, tuple)) or not all(
            isinstance(c, dict) and "setup" in c and "expected" in c for c in extra):
        raise TestDefinitionError("more_cases must be a list of {'setup': ..., 'expected': ...}")
    cases = [(setup, expected)] + [(c["setup"], c["expected"]) for c in extra]
    for i, (fixture, want) in enumerate(cases):
        # `expected` is compared with a list of rows: anything else can never be equal to one
        if not isinstance(fixture, str) or not isinstance(want, list):
            raise TestDefinitionError(f"sqlite case {i + 1} of {len(cases)}: setup must be SQL text "
                                      "and expected a list of rows")
    q = query.strip().rstrip(";")
    if not q:
        return False, "empty query"
    for i, (fixture, want) in enumerate(cases):
        where = "" if len(cases) == 1 else f" (case {i + 1} of {len(cases)})"
        try:
            rows = _sqlite_rows(q, fixture, len(want) + 1)
        except TestDefinitionError:
            raise
        except Exception as e:
            # Not only sqlite3.Error: the query is model text and runs in this process, so e.g. a
            # lone surrogate in it raises UnicodeEncodeError. Whatever it is, it fails this cell
            # and must not end the grading run.
            return False, f"sql-error: {e}{where}"
        if rows != want:
            more = ", ..." if len(rows) > len(want) else ""
            return False, f"got {rows}{more} want {want}{where}"
    return True, "ok"


def run_structural(response: str, must_contain, must_contain_any=()):
    """Case-insensitive substring check: every string of `must_contain`, and at least one string
    of each group in `must_contain_any` (a list of lists).

    The groups exist because a single required literal turns a design choice into a verdict:
    t10 demanded "setinterval", so a correct, drift-free setTimeout clock failed. A group lists
    the acceptable alternatives.

    A malformed requirement raises TestDefinitionError instead of grading. The one that matters:
    `must_contain_any` written as a flat list of strings (["setinterval", "settimeout"]) instead
    of a list of groups. Python iterates a string character by character, so every "group" was
    satisfied by any page containing one of its LETTERS - a test that silently passes nearly
    everything. A string where a list belongs, a non-string member and an empty group (which
    nothing can satisfy: a silent zero for every model) are refused for the same reason.
    """
    def strings(x):
        return isinstance(x, (list, tuple)) and all(isinstance(s, str) for s in x)
    if not strings(must_contain or ()):
        raise TestDefinitionError("must_contain must be a list of strings")
    groups = must_contain_any or ()
    if not isinstance(groups, (list, tuple)) or not all(strings(g) and g for g in groups):
        raise TestDefinitionError("must_contain_any must be a list of GROUPS - non-empty lists of strings, "
                                  "one of which has to be present; a flat list of strings is not that")
    low = (response or "").lower()
    missing = [s for s in (must_contain or ()) if s.lower() not in low]
    for group in groups:
        if not any(s.lower() in low for s in group):
            missing.append("one of " + "|".join(group))
    return (len(missing) == 0), ("ok" if not missing else f"missing {missing}")


def run_project(test, response, timeout=60):
    """Multi-file bug-fix: rebuild the project, apply the model's changed file(s), run the test."""
    files = dict(test["files"])
    test_code = test["test_code"]
    # Everything below handles MODEL-controlled text (file names, file bodies, program output).
    # Whatever goes wrong there is this cell's failure - it must never abort the grading run
    # (audit #14: this path used to catch only TimeoutExpired and OSError, so an undecodable
    # byte on the child's stdout escaped as TypeError and took master_table.py down with it).
    try:
        return _run_project(files, test_code, response, timeout)
    except subprocess.TimeoutExpired as e:
        return False, f"timeout>{timeout}s" + _limit_note(e)
    except OSError as e:
        # any remaining filesystem quirk in a model-controlled path (see safe_rel)
        return False, f"unusable project path ({e.__class__.__name__})"
    except LauncherError:
        raise                                   # the host's failure, not a verdict about the model
    except Exception as e:
        return False, f"runner-error: {e.__class__.__name__}: {e}"


# A `# file: <path>` header line (the form the project prompts ask for), as _project_answer reads it.
_HEADER_LINE = re.compile(r"^\s*#\s*file:\s*(.+?)\s*$", re.I)


def _project_blocks(response):
    """[(body, path named by the fence, or None)] - the file bodies a project answer consists of:
    its fenced blocks, or - when it has none - the text itself, split at `# file: <path>` header
    lines.

    The unfenced case is the project twin of the whole-text-as-code fallback the python, sqlite
    and stdio paths always had. It used to be a plain FAIL ("no code block in response"), which
    went unnoticed while fenced drafts in the reasoning carried such cells; once reasoning is cut
    away (answer_text) a correct final answer written without fences would fail for its
    formatting alone - e.g. all five project cells of Nemotron-3.5-Bolt-E4B.

    A `# file: <path>` line directly ABOVE a fence (only blanks between the two) names the file
    of that block when the block names none itself - neither among its first lines nor in the
    fence's info string: it is put in front of the body, where _project_answer reads it. That is
    the form in which the prompts LIST the project's files (v2/coding/lib/harness.py prints the
    header over the fence), and models copy it. Until the external audit of 2026-12-11 (6.1) the
    line was dropped: a file without def/class names could not be mapped, of two such files one
    was kept, and next to a block that named its file the block was lost. 151 of the 1,129
    stored project answers have the shape; no verdict of theirs moves (measured 2026-12-11).
    """
    blocks = []
    for m in _FENCED.finditer(response):
        body, path = dedent_block(m.group("body")), _info_path(m.group("info"))
        if path is None and not any(_HEADER_LINE.match(ln) for ln in body.splitlines()[:3]):
            j = m.start()
            while j > 0 and response[j - 1] in " \t\r\n":
                j -= 1
            above = response[response.rfind("\n", 0, j) + 1:j]
            if _HEADER_LINE.match(above):
                body = above.strip() + "\n" + body
        blocks.append((body, path))
    if blocks:
        return blocks
    return [(b, None) for b in re.split(r"(?mi)^(?=[ \t]*#[ \t]*file:)", _without_stray_fences(response)) if b.strip()]


def _project_answer(files, response):
    """({path: new content}, "") - the project files `response` replaces or adds - or (None, why).

    Which file a block is, in this order:
      1. a `# file: <path>` line among its first three lines - the form the prompts ask for;
      2. the path in the fence's info string: ```python:pkg/file.py (added 2026-12-06: with that
         form the fence itself was not recognised, the blocks paired up wrongly and a correct
         multi-file answer failed with "could not map response to a project file");
      3. only when NO block names its file either way: the project file with which the block
         shares the most def/class names.
    A later block for the same path replaces an earlier one: the last version of a file is the
    one that is run, so this path never was a best-of over alternatives.
    """
    blocks = _project_blocks(response)
    if not blocks:
        return None, "no code block in response"
    applied = {}
    hdr_re = _HEADER_LINE
    for b, info_path in blocks:
        lines = b.splitlines()
        for i in range(min(3, len(lines))):
            m = hdr_re.match(lines[i])
            if m:
                applied[m.group(1).strip().strip('`"\'')] = "\n".join(lines[i + 1:])
                break
        else:
            if info_path:
                applied[info_path] = b
    if not applied:
        def names(src):
            return set(re.findall(r"^(?:def|class)\s+(\w+)", src, re.M))
        base = {p: names(c) for p, c in files.items()}
        for b, _ in blocks:
            bn = names(b); best, score = None, 0
            for p, ns in base.items():
                ov = len(bn & ns)
                if ov > score:
                    best, score = p, ov
            if best and score:
                applied[best] = b
    if not applied:
        return None, "could not map response to a project file"
    return applied, ""


def _run_project(files, test_code, response, timeout):
    applied, why = _project_answer(files, response)
    if applied is None:
        return False, why
    return _run_project_files(files, test_code, applied, timeout)


def _safe_rel(p):
    """A model-controlled file name as a path relative to the rebuilt project: no absolute path,
    no '..' (then the bare file name), none of the characters Windows refuses in a name.

    Models emit placeholder headers like '# file: <path>'; '<>:"|?*' are illegal in Windows file
    names and open() raises OSError(22), which used to kill the whole run - they are taken out of
    every segment, with the blanks round it, FIRST, and only then is the path normalised and
    checked for '..'. In the other order (until the external audit of 2026-12-11, 6.1) the check
    saw '.<.' where the file name became '..': '.<./.<./main.py' passed it as '../../main.py',
    the realpath check of _run_project_files refused to write it, and the file was dropped without
    a word - a false FAIL for a fix the model named that way ('../../main.py' was applied to
    main.py). Now both are applied to main.py."""
    segs = [re.sub(r'[<>:"|?*]', "", s).strip() for s in str(p).replace("\\", "/").split("/")]
    q = "/".join(s for s in segs if s)
    if q:
        q = os.path.normpath(q).replace(os.sep, "/").lstrip("/")
    if not q or q == "." or q.startswith("../") or ".." in q.split("/"):
        q = next((s for s in reversed(segs) if s and s not in (".", "..")), "")
    return q or "model_file.py"


def _run_project_files(files, test_code, applied, timeout):
    """Rebuild the project with the files of `applied` replaced or added, and run its test."""
    # The project is rebuilt one level BELOW a private root, like the cwd of the other paths:
    # built directly under %TEMP%, a model's relative write to `..` landed in the shared temp
    # directory and stayed there after the run.
    root, tmp = _new_sandbox()
    try:
        merged = dict(files)
        for p, c in applied.items():
            merged[_safe_rel(p)] = c
        for p, c in merged.items():
            fp = os.path.join(tmp, p.replace("/", os.sep))
            # defense-in-depth: never write outside tmp even if something slips through
            if os.path.realpath(fp).startswith(os.path.realpath(tmp) + os.sep) is False:
                continue
            os.makedirs(os.path.dirname(fp) or tmp, exist_ok=True)
            with open(fp, "w", encoding="utf-8") as f:
                f.write(c)
        # The test prints the pass marker itself (its last statement). The fixed marker in its
        # source is replaced by this run's random one, so a project file that prints the fixed
        # string and exits earns nothing. A test without the literal keeps the fixed marker.
        marker = _new_marker() if _MARKER in test_code else _MARKER
        # That last statement, print('<marker>') at the top level, is written as _marker_lines writes
        # it, to the file descriptor of stdout: a project module that points sys.stdout elsewhere
        # when it is imported swallowed the marker (review of the audit fix, 2026-12-12; the python
        # paths were changed on 2026-12-11). Every project test of the corpus has that line.
        source = re.sub(r"(?m)^print\((['\"])%s\1\)[ \t]*$" % re.escape(marker),
                        lambda _m: _marker_lines(marker).strip("\n"), test_code.replace(_MARKER, marker))
        runtest = os.path.join(tmp, "_runtest.py")
        with open(runtest, "w", encoding="utf-8") as f:
            f.write(source)
        # cwd is the rebuilt project itself: the test imports the project's modules from it.
        ok, why = _verdict(_run_child(runtest, tmp, timeout, tmp=os.path.join(root, _SANDBOX_TMP)), marker)
        return ok, (why if ok else why + " [changed: " + ",".join(applied.keys()) + "]")
    finally:
        _remove_sandbox(root)

def run_stdio(test, response, timeout=15):
    """Full-program stdin/stdout judge (AtCoder-style). The model's Python program is run once
    per case of the test with the case's stdin; it passes only if stdout matches the expected
    output token-wise for ALL cases; the cases are run in the order of the test definition and
    the first one that fails ends the run. The cases are whatever the test definition carries -
    for the WTF tasks the cases without the "hidden" mark (wtf_oracles calls them the published
    samples of the statement; NO prompt prints them - the model is given no example), followed
    by the hidden cases generated by wtf_oracles/gen_cases.py. Until 2026-12-05 only the former
    were graded.

    Which block of `response` is the program: answer_candidates - under the shipped rule one
    block, the last complete program of the answer. `response` is taken as the delivered answer
    (grade_one hands over answer_text(...), reasoning already cut away)."""
    cands, note, _ = _answer_candidates(dict(test, verify_type="stdio"), response)
    return _first_passing(cands, lambda code: _run_stdio_one(test, code, timeout), note)

def _run_stdio_one(test, code, timeout=15):
    if not code.strip():
        return False, "no code block"
    d = None
    try:
        d, _ = _new_sandbox()
        path = os.path.join(d, "prog.py")
        _put(path, code)
        tmp = os.path.join(d, _SANDBOX_TMP)
        for i, c in enumerate(test["cases"]):
            # a fresh, empty cwd per case: a file the program wrote for one input is gone for the
            # next (a name the program took itself, where it can write to the sandbox, is not reused)
            cwd = _fresh_child_dir(os.path.join(d, f"case{i}"))
            if i:
                tmp = _renew_child_dir(tmp)        # ... and so is one it wrote to its TEMP
            try:
                p = _run_child(path, cwd, timeout, stdin=c["stdin"], tmp=tmp)
            except subprocess.TimeoutExpired as e:
                return False, f"timeout>{timeout}s (case {i})" + _limit_note(e)
            if p.returncode != 0:
                return False, f"runtime error (case {i}): {_last_error_line(p)}" + _limit_note(p)
            out = (p.stdout or "").split()
            if out != str(c["out"]).split():
                return False, f"wrong output (case {i}): got {out[:6]} want {str(c['out']).split()[:6]}" + _limit_note(p)
        return True, "ok"
    except LauncherError:
        raise                                   # the host's failure, not a verdict about the model
    except Exception as e:
        return False, f"runner-error: {e}"
    finally:
        if d:
            _remove_sandbox(d)

_STOP_WORDING = {"cap": "cut at the token cap",
                 "length": "the engine stopped it with done_reason length",
                 "aborted": "the engine aborted the generation"}


def _unfinished(rows):
    """"unfinished: <why>" for rows whose generation did not finish by itself (scoring.stop_kind),
    "" when every one of them finished. E.g. "unfinished: the engine aborted the generation" for
    a row that holds text but no token count - none at all, or a zero (scoring.is_aborted)."""
    kinds = {scoring.stop_kind(r) for r in rows if r is not None} - {None}
    return "unfinished: " + ", ".join(_STOP_WORDING.get(k, str(k)) for k in sorted(kinds)) if kinds else ""


def _unfinished_note(row):
    """" (unfinished: why the generation did not finish by itself)", or "" for a finished one / no row."""
    why = _unfinished([row])
    return " (%s)" % why if why else ""


def grade_one(test, response, row=None):
    """(ok, reason) for one response to one test.

    `row` is the full JSONL record, or None. With None the grader cannot know whether the
    generation finished by itself and applies only rules 1 and 3 of answer_text; every caller
    that has the record should pass it (scoring.score_cell callers do).

    Two exceptions come out of here instead of a verdict, because neither is one: a test
    definition that cannot grade anything (TestDefinitionError) and a host that could not set
    the execution up (LauncherError). Whatever the MODEL's text does is a verdict.
    """
    vt = test["verify_type"]
    text = answer_text(response, row)
    if not text.strip():
        if not isinstance(response, str) or not response.strip():
            return False, "empty response"
        if row is not None and scoring.is_truncated(row) and reasoning_field_only(row):
            # answer_text, rule 2d: the row says its text is the engine's reasoning field
            return False, "no delivered answer: the engine returned reasoning only" + _unfinished_note(row)
        return False, "no delivered answer: reasoning only" + _unfinished_note(row)
    if vt == "project":
        return run_project(test, text)
    if vt == "python":
        cands, note, outlines = _answer_candidates(test, text)
        return _first_passing(
            cands,
            lambda code: run_python(code, test["asserts"], preamble=test.get("preamble", ""),
                                    forbid=test.get("forbid_calls", ())),
            note, _outline_remark(outlines))
    if vt == "sqlite":
        cands, note, _ = _answer_candidates(test, text)
        return _first_passing(
            cands,
            lambda q: run_sqlite(q, test["setup"], test["expected"], test.get("more_cases", ())),
            note)
    if vt == "structural":
        need, need_any = test.get("must_contain") or (), test.get("must_contain_any") or ()
        if not need and not need_any:
            raise TestDefinitionError(f"structural test {test.get('id')!r} requires nothing")
        return run_structural(text, need, need_any)
    if vt == "stdio":
        return run_stdio(test, text)
    return False, f"unknown verify_type {vt}"

# ---- the diagnostic command lines: main() below, and quick_grade.py ------------------------------
def fmt_score(x):
    """30 -> '30', 30.5 -> '30.5', 30.6667 -> '30.67': a sum of pass fractions. Whole while every
    cell holds one sample (always so in the published tables: one generation per cell)."""
    return ("%.2f" % x).rstrip("0").rstrip(".")


def cell_mark(frac):
    """One character for a cell of a console matrix: P passed, . lost, a digit = tenths of the
    pass fraction of a cell with several samples. Those three are marks of master_table.py's
    matrix too; that script has more for a lost cell (^ ~ | !: a passing retry, a generation
    that did not finish). This diagnostic prints all of those as '.'; its failure list says
    when the lost generation did not finish."""
    return "P" if frac >= 1 else "." if frac <= 0 else "%d" % int(frac * 10)


_NO_ANSWER = "no answer (transport failure or empty response)"      # scoring.score_cell's reason for a row it does not grade


def score_cell_cli(test, rows):
    """One (model, test) cell for a diagnostic command line -> (cell, problem).

    cell     scoring.score_cell's result - the call master_table.py makes for a cell, so
             cell["frac"] is the number that script would add up - with these keys added:
               "tok_s"        median tok/s over ALL scored samples (score_cell's "rows"), not the
                              speed of the first passing one; None if no sample recorded a speed
               "lost_reason"  the grader's reason for the first LOST sample, None for a full pass
                              (score_cell's own "reason" is that of a passing sample if any)
               "unfinished"   "" or "unfinished: <why>": a lost sample did not finish by itself
                              (token cap, done_reason length, engine abort)
             None when the cell holds retry rows only: the base test was never run.
    problem  None, or the message of a cell that cannot be scored: a row whose fields the scoring
             reads are in a form no runner writes (scoring.record_problem, since 2026-12-11), or base
             rows with a sample index
             next to base rows without one (scoring.MixedSamplesError). Such a cell has no score
             - neither layout may silently win - and the caller has to report it as an error.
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
    speeds = sorted(r["tok_s"] for r in scored if isinstance(r.get("tok_s"), (int, float)) and r["tok_s"])
    mid = len(speeds) // 2
    s["tok_s"] = None if not speeds else speeds[mid] if len(speeds) % 2 else (speeds[mid - 1] + speeds[mid]) / 2.0
    s["lost_reason"] = reasons.get(id(lost[0]), _NO_ANSWER) if lost else None
    s["unfinished"] = _unfinished(lost)
    return s, None


def lost_text(cell):
    """Why a cell of score_cell_cli is not a full pass, as one line of a diagnostic listing."""
    text = str(cell["lost_reason"])
    if cell["k"] > 1:
        text = "%d of %d samples pass; first lost sample: %s" % (round(cell["frac"] * cell["k"]), cell["k"], text)
    if cell["unfinished"] and cell["unfinished"] not in text:
        text += "  [%s]" % cell["unfinished"]
    return text


def main():
    """python grader.py tests.json results.jsonl [scored_out.csv] -> exit code: 0, or 1 when a
    cell could not be scored (see score_cell_cli). A diagnostic: the published table comes from
    master_table.py."""
    tests_path, results_path = sys.argv[1], sys.argv[2]
    out_csv = sys.argv[3] if len(sys.argv) > 3 else None
    tests = {t["id"]: t for t in json.load(open(tests_path, encoding="utf-8"))["tests"]}
    test_ids = list(tests.keys())

    # (model, test_id) -> every row stored for the cell, in file order
    cell_rows = {}
    with open(results_path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if r.get("test_id") in tests:
                cell_rows.setdefault((r.get("model"), r.get("test_id")), []).append(r)

    # model -> {test_id -> cell}; scored by the shared contract (scoring.score_cell): the BASE attempt
    # decides the cell, larger-budget retries are not folded in, and a cell with several samples counts
    # as its pass FRACTION (scoring.score_cell()["frac"]). (Until 2026-12-06 this loop rounded
    # such a cell to passed / failed at one half; earlier still it let the LAST row of a cell
    # overwrite the others.)
    by_model = {}
    meta = {}
    unscored = []                          # (model, test_id, message): cells that mix two layouts
    for (mid, tid), rows in cell_rows.items():
        cell, problem = score_cell_cli(tests[tid], rows)
        if problem:
            unscored.append((mid, tid, problem))
            by_model.setdefault(mid, {})
            continue
        if cell is None:
            continue                       # retry rows only: the model never ran the base test
        by_model.setdefault(mid, {})[tid] = cell
        meta.setdefault(mid, {})["tier"] = cell["row"].get("tier")
        meta[mid].setdefault("vram", cell["row"].get("vram"))
    bad = {(mid, tid) for mid, tid, _ in unscored}

    # Print matrix
    print(f"\n=== CODING BENCHMARK RESULTS (protocol {scoring.PROTOCOL_VERSION}) ===\n")
    hdr = "model".ljust(34) + "".join(t.replace("t", "").split("_")[0].rjust(4) for t in test_ids) + "     score  tok/s"
    print(hdr); print("-" * len(hdr))
    rows_csv = ["model,tier," + ",".join(test_ids) + ",score,avg_tok_s"]
    for mid in sorted(by_model, key=str):
        res = by_model[mid]
        cells = ""
        toks = []
        total = 0.0
        csv_cells = []
        for tid in test_ids:
            if tid in res:
                frac = res[tid]["frac"]
                cells += (" " + cell_mark(frac) + " ").rjust(4)
                csv_cells.append("1" if frac >= 1 else "0" if frac <= 0 else fmt_score(frac))
                total += frac
                if res[tid]["tok_s"]:
                    toks.append(res[tid]["tok_s"])
            elif (mid, tid) in bad:
                cells += " ? ".rjust(4); csv_cells.append("?")
            else:
                cells += "  -".rjust(4); csv_cells.append("")
        avg = (sum(toks) / len(toks)) if toks else 0
        n_bad = sum(1 for m, _ in bad if m == mid)
        flag = f"  ({n_bad} cell(s) not scored)" if n_bad else ""
        print(str(mid).ljust(34) + cells + f"  {fmt_score(total):>5}/{len(test_ids)}  {avg:6.1f}" + flag)
        rows_csv.append(f"{mid},{meta.get(mid,{}).get('tier','')}," + ",".join(csv_cells) + f",{fmt_score(total)}/{len(test_ids)},{avg:.1f}")

    # Failures detail
    print("\n--- failures ---")
    for mid in sorted(by_model, key=str):
        for tid, cell in by_model[mid].items():
            if cell["frac"] < 1:
                print(f"  {mid} {tid}: {lost_text(cell)}")
    if unscored:
        print("\n--- cells that could NOT be scored (shown as ? above; not in any score) ---")
        for mid, tid, problem in unscored:
            print(f"  {mid} {tid}: {problem}")

    if out_csv:
        with open(out_csv, "w", encoding="utf-8") as f:
            f.write("\n".join(rows_csv) + "\n")
        print(f"\nWrote {out_csv}")
    return 1 if unscored else 0

if __name__ == "__main__":
    sys.exit(main())
