# -*- coding: utf-8 -*-
"""Regression tests for response_norm.py: one case per reasoning dialect, old and new.

    python -B selftest_norm.py                                         the code next to this file
    python -B selftest_norm.py _backup_pre_audit_20261205 --old        the pre-audit copy: verifies that
                                                                        every [new] check FAILS there
                                                                        and every [kept] check passes
    python -B selftest_norm.py _backup_post_fixes_20261206 --post      the copy from before the integration
                                                                        pass of 2026-12-06: every [integ]
                                                                        check FAILS there, all others pass
    python -B selftest_norm.py <snapshot> --prerepair                   the files as that pass left them,
                                                                        before its review: every [repair]
                                                                        check FAILS there, all others pass
    python -B selftest_norm.py <copy of the files as the review of 2026-12-07 found them> --review3
                                                                        every [review3] check FAILS there,
                                                                        all others pass
    python -B selftest_norm.py <copy of commit 931675d> --audit1211    every [audit1211] check FAILS there,
                                                                        all others pass

[audit1211] (2026-12-11, the external audit of commit 931675d, section 3.1): the terminator of
Gemma-4 (<channel|>) and of Inkling-2 (<|end_message|>) closes reasoning only when it closes an open
reasoning block of its dialect or is its first marker (the close-only form); any other one ends a
block that is not reasoning - a "final" channel, a stray closer - and its answer is kept; a harmony
analysis (or to=self) block that runs to the end unterminated is open reasoning; a "<|message|>"
quoted inside closed reasoning is not the reply's channel; <thinking> is folded like <think>. Judged
by --audit1211 only; [a12kept] are its guard rails.

[review3] (2026-12-07): reasoning_field_only() compares the row's marks without regard to case and to
blanks round them, and reads the flag also as 1 or as the text "true"; it is judged by --review3 only.

Checks tagged [new] cover what changed on 2026-12-05, [integ] what changed on 2026-12-06 and [repair]
what the review of that day changed again - a regression test that passes on the old code tests
nothing, which is what `--old` / `--post` / `--prerepair` check. [repair] checks are judged only
against the pre-review snapshot (there is no backup folder of that state; the repair kept a copy in
its scratch folder). Checks tagged [kept] pass on every copy: they pin behaviour that must not move
(the reasoning grader calls the same normalize()). Exits non-zero on any mismatch.

[integ] covers two things:
  * delivered_text() / split_unclosed(): the one rule both graders apply to a response that ends
    inside its reasoning (finished -> the text after the opening tag; unfinished -> nothing);
    [repair]: text IN FRONT of the unclosed tag is the answer when there is any - a second thought
    inside the block does not overrule it; and reasoning_field_only(), the same rule for a row
    whose text is the engine's reasoning field (no tag in the text says so);
  * COST: normalize(), reasoning_unclosed() and delivered_text() are linear in the input. Each is
    timed on a 1 MB input made of one marker repeated, for every dialect, in CPU time (the machine
    is shared; wall-clock would measure the neighbours). The sizes double from 1,000 characters and
    the check stops at the first size that is already too slow, so the quadratic code this
    replaces fails after a few seconds instead of running for ten minutes.

Adding a dialect to response_norm.py? Add its row to CASES (closed form, and the unclosed / close-only
forms if the dialect has them) and its opening marker to FLOODS. The idempotence and "returns str"
checks then cover it automatically.
"""
import os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith("--")]
CODE = os.path.abspath(args[0]) if args else HERE
OLD = "--old" in sys.argv
POST = "--post" in sys.argv
PRE = "--prerepair" in sys.argv
RV = "--review3" in sys.argv
A12 = "--audit1211" in sys.argv
sys.path.insert(0, CODE)
import response_norm as rn

normalize = rn.normalize
unclosed = getattr(rn, "reasoning_unclosed", None)      # absent in the pre-audit copy
delivered = getattr(rn, "delivered_text", None)         # absent before 2026-12-06
split_unclosed = getattr(rn, "split_unclosed", None)    # absent before 2026-12-06
field_only = getattr(rn, "reasoning_field_only", None)  # absent before the review of 2026-12-06

COT = "The user wants one word. Options: positive, negative. Draft:\n- Offers a 14-inch OLED screen\nSo: negative."

# (tag, name, raw response, expected normalize() output)
CASES = [
    # ---- dialects handled before 2026-12-05: must not move
    ("kept", "plain answer, no markers", "negative", "negative"),
    ("kept", "plain multi-line answer", "- A\n- B\n- C", "- A\n- B\n- C"),
    ("kept", "<think> pair", "<think>" + COT + "</think>\n\nnegative", "negative"),
    ("kept", "<think> pair, upper case tags", "<THINK>" + COT + "</THINK>negative", "negative"),
    ("kept", "two <think> blocks", "<think>a</think>first <think>b</think>second", "first second"),
    ("kept", "close-only </think> (prefilled opening tag)", COT + "</think>\n\nnegative", "negative"),
    ("kept", "close-only, several closers: text after the LAST one", "a</think>b</think>negative", "negative"),
    ("kept", "harmony to=user channel",
     "to=self<|message|>" + COT + "<|eom|><|start|>assistant to=user<|message|>negative<|eot|>", "negative"),
    ("kept", "harmony named channels (analysis / final)",
     "<|channel|> analysis<|message|> " + COT + " <|end|><|start|> assistant<|channel|> final<|message|> negative", "negative"),
    ("kept", "harmony bare <|message|> fallback", "<|start|>assistant<|message|>negative<|eot|>", "negative"),
    ("kept", "ifm dialect (K2-Horizon)", "<ifm|think>" + COT + "</ifm|think>negative", "negative"),
    ("kept", "ifm dialect, _fast variant", "<ifm|think_fast>" + COT + "</ifm|think_fast>negative", "negative"),
    ("kept", "ifm dialect, _faster variant", "<ifm|think_faster>" + COT + "</ifm|think_faster>negative", "negative"),
    ("kept", "Inkling dialect", "<|content_thinking|>" + COT + "<|end_message|>negative", "negative"),
    ("kept", "Inkling dialect, drafts inside the reasoning",
     "<|content_thinking|>- draft one\n- draft two\n- draft three<|end_message|>- A\n- B\n- C", "- A\n- B\n- C"),
    ("kept", "closed block with nothing after it falls back to the text", "<think>negative</think>", "<think>negative</think>"),
    # ---- the pair rule, case by case (it is one pass over the tags since 2026-12-06; these pin that
    #      it removes exactly what the regex <think>.*?</think> removed)
    ("kept", "opening tags inside a block belong to the block", "<think>a<think>b</think>answer", "answer"),
    ("kept", "a closing tag in front of a block: the block goes, then the close-only rule cuts at the stray tag",
     "x</think>y<think>z</think>answer", "yanswer"),
    ("kept", "a block left open keeps everything after its opening tag", "<think>a</think>draft<think>rest", "draft<think>rest"),
    ("kept", "three blocks and text between them", "a<think>1</think>b<think>2</think>c<think>3</think>d", "abcd"),
    ("kept", "mixed-case tags pair with each other", "<Think>a</THINK>answer", "answer"),
    # ---- the two wrappers that reached the graders untouched until 2026-12-05
    ("new", "Gemma thought channel", "<|channel>thought\n" + COT + "<channel|>negative", "negative"),
    ("new", "Gemma thought channel, answer on new lines",
     "<|channel>thought\n- draft one\n- draft two<channel|>- A\n- B\n- C", "- A\n- B\n- C"),
    ("new", "Gemma close-only (prefilled opening marker, TheDrummer_Orion)", COT + "<channel|>negative", "negative"),
    ("new", "Gemma thought channel, JSON answer in a fence",
     "<|channel>thought\nPlan: {\"draft\": 1}<channel|>```json\n{\"name\": \"x\"}\n```", "```json\n{\"name\": \"x\"}\n```"),
    ("new", "Gemma thought channel, two blocks", "<|channel>thought\na<channel|>first <|channel>thought\nb<channel|>second", "first second"),
    ("new", "Gemma thought channel in front of a reasoning-suite answer line",
     "<|channel>thought\n131 - 35 = 96. Final answer: 95? No, 96.<channel|>Final answer: 96", "Final answer: 96"),
    ("new", "Seed-OSS <seed:think>", "<seed:think>\n" + COT + "</seed:think>negative", "negative"),
    ("new", "Seed-OSS close-only (opening tag prefilled by the template)", COT + "</seed:think>negative", "negative"),
    ("new", "Seed-OSS, budget-reflection tags inside the reasoning",
     "<seed:think>a<seed:cot_budget_reflect>used 10</seed:cot_budget_reflect>b</seed:think>Reykjavik", "Reykjavik"),
    # ---- must NOT be mistaken for one of the above
    ("kept", "harmony <|channel|> is not the Gemma <|channel> marker",
     "<|channel|> final<|message|> negative", "negative"),
    ("kept", "an unknown Gemma channel name is left alone", "<|channel>final\nnegative", "<|channel>final\nnegative"),
    ("kept", "a channel name that merely starts with 'thought' is not the thought channel",
     "<|channel>thoughtful\nnegative", "<|channel>thoughtful\nnegative"),
]

# ---- the external audit of 2026-12-11 (section 3.1): (tag, name, raw response, expected normalize() output)
F96 = "Final answer: 96"
AUDIT1211 = [
    ("audit1211", "Gemma: the answer in a 'final' block, then a closing line (the auditor's string)",
     "<|channel>thought\n" + COT + "<channel|>\n<|channel>final\n" + F96 + "<channel|>\nHope this helps!", F96 + "\n\nHope this helps!"),
    ("audit1211", "Gemma: the answer in a 'final' block, nothing after it",
     "<|channel>thought\n" + COT + "<channel|>\n<|channel>final\n" + F96 + "<channel|>", F96),
    ("audit1211", "Gemma: a stray closer behind the answer, then a turn marker",
     "<|channel>thought\n" + COT + "<channel|>" + F96 + "<channel|>\n<turn|>", F96 + "\n\n<turn|>"),
    ("audit1211", "Gemma: a stray closer with text behind it keeps the answer in front of it",
     "<|channel>thought\na<channel|>b<channel|>c", "b\nc"),
    ("audit1211", "Gemma: a loop that closes a 'final' block on every lap (3.1.1.b)",
     "<|channel>thought\n" + COT + "<channel|>" + ("<|channel>final\n" + F96 + "<channel|>\n") * 3,
     F96 + "\n\n\n" + F96 + "\n\n\n" + F96),
    ("audit1211", "Gemma: a 'final' channel closed by its terminator loses its header, keeps its text",
     "<|channel>final\nnegative<channel|>", "negative"),
    ("audit1211", "Inkling: the answer, a second terminator, a closing line (the auditor's string)",
     "<|content_thinking|>" + COT + "<|end_message|>" + F96 + "<|end_message|>\nHope this helps!", F96 + "\n\nHope this helps!"),
    ("audit1211", "Inkling close-only: the answer, a second terminator, a closing line",
     COT + "<|end_message|>" + F96 + "<|end_message|>\nHope", F96 + "\n\nHope"),
    ("audit1211", "harmony: a '<|message|>' quoted inside <think> is not the reply's channel (3.1.3)",
     "<think>the token <|message|>wrong<|end|> is harmony</think>\n" + F96, F96),
    ("audit1211", "harmony: a 'to=user' quoted inside <think>", "<think>to=user<|message|>wrong<|end|></think>\n" + F96, F96),
    ("audit1211", "harmony: a '<|message|>' inside a Gemma thought", "<|channel>thought\nx <|message|>wrong<|end|> y<channel|>" + F96, F96),
    ("audit1211", "<thinking> ... </thinking> (3.1.4)", "<thinking>draft 87</thinking>\n" + F96, F96),
    ("audit1211", "<Thinking> in another letter case", "<Thinking>draft 87</Thinking>\n" + F96, F96),
    ("audit1211", "a harmony analysis block left unterminated is handed over as open reasoning (3.1.2)",
     "<|channel|>analysis<|message|>" + F96, "<think>" + F96),
    ("a12kept", "Gemma real shape: one thought block, then the answer", "<|channel>thought\n" + COT + "<channel|>" + F96, F96),
    ("a12kept", "Gemma close-only", COT + "<channel|>" + F96, F96),
    ("a12kept", "Gemma: two thought blocks", "<|channel>thought\na<channel|>first <|channel>thought\nb<channel|>second", "first second"),
    ("a12kept", "Inkling real shape", "<|content_thinking|>" + COT + "<|end_message|>" + F96, F96),
    ("a12kept", "Inkling close-only", COT + "<|end_message|>" + F96, F96),
    ("a12kept", "an unknown Gemma channel that nothing closes is left alone", "<|channel>final\nnegative", "<|channel>final\nnegative"),
    # review of the fix (2026-12-12): only the "final" channel is answer text; any other named channel
    # is not guessed at and is closed as before the audit, so its drafts never become the answer
    ("a12kept", "Gemma: another named channel closed by its terminator is reasoning, as before the audit",
     "<|channel>analysis\nmaybe X<channel|>I could not find it.", "I could not find it."),
    ("a12kept", "Gemma: a thought block, another named channel, then the answer",
     "<|channel>thought\na<channel|><|channel>analysis\nmaybe X<channel|>" + F96, F96),
    ("audit1211", "Gemma: another named channel in front of a 'final' block",
     "<|channel>analysis\nmaybe 87<channel|><|channel>final\n" + F96 + "<channel|>", F96),
    ("a12kept", "harmony: a terminated analysis block, then the final channel",
     "<|channel|>analysis<|message|>cot 87<|end|><|start|>assistant<|channel|>final<|message|>" + F96 + "<|return|>", F96),
    ("a12kept", "harmony: a terminated analysis block with nothing after it is handed over as before",
     "<|channel|>analysis<|message|>" + F96 + "<|end|>", F96),
    ("a12kept", "harmony: the final channel left unterminated is the answer", "<|channel|>final<|message|>" + F96, F96),
    ("a12kept", "harmony outside closed reasoning still wins", "<think>a</think><|channel|>final<|message|>" + F96 + "<|return|>", F96),
    ("a12kept", "'thinking' as a word is not a tag", "I was thinking: " + F96, "I was thinking: " + F96),
]
# (tag, name, raw response, expected reasoning_unclosed())
UNCLOSED_A12 = [
    ("audit1211", "harmony analysis block left unterminated", "<|channel|>analysis<|message|>" + F96 + "\n" + F96, True),
    ("audit1211", "harmony to=self block left unterminated", "to=self<|message|>" + F96, True),
    ("audit1211", "<thinking> never closed", "<thinking>maybe " + F96, True),
    ("a12kept", "harmony analysis block terminated", "<|channel|>analysis<|message|>" + F96 + "<|end|>", False),
    ("a12kept", "harmony final channel left unterminated", "<|channel|>final<|message|>" + F96, False),
    ("a12kept", "Gemma: answer in a closed 'final' block", "<|channel>thought\na<channel|><|channel>final\nb<channel|>", False),
]

# (tag, name, raw response, expected reasoning_unclosed())
UNCLOSED = [
    ("new", "Gemma thought channel never closed (shisa-de-1)", "<|channel>thought\n" + COT + " (Negative ------", True),
    ("new", "<think> never closed", "<think>" + COT, True),
    ("new", "<seed:think> never closed", "<seed:think>" + COT, True),
    ("new", "Inkling reasoning never closed", "<|content_thinking|>" + COT, True),
    ("new", "ifm reasoning never closed", "<ifm|think>" + COT, True),
    ("new", "closed block, then a second one left open", "<think>a</think>draft<think>" + COT, True),
    ("new", "closed Gemma channel with an answer", "<|channel>thought\n" + COT + "<channel|>negative", False),
    ("new", "close-only form with an answer", COT + "<channel|>negative", False),
    ("new", "plain answer", "negative", False),
    ("new", "closed block with nothing after it (normalize falls back, not 'unclosed')", "<think>negative</think>", False),
    ("new", "None / empty", None, False),
]

# delivered_text(raw, finished): (tag of the "finished" check, name, raw response, expected when
# finished, expected when unfinished). None = "ended inside its reasoning and never finished: nothing
# was delivered". [repair] rows are the review of 2026-12-06: text in front of the unclosed tag.
DELIVERED = [
    ("integ", "answer written inside an unclosed <think> (TwIL-LM3)", "<think>\n11 + 120 - 35 = 96\nFinal answer: 96",
     "\n11 + 120 - 35 = 96\nFinal answer: 96", None),
    ("integ", "unclosed Gemma thought channel", "<|channel>thought\nnegative", "\nnegative", None),
    ("integ", "unclosed <seed:think>", "<seed:think>Reykjavik", "Reykjavik", None),
    ("integ", "unclosed Inkling block", "<|content_thinking|>Reykjavik", "Reykjavik", None),
    ("integ", "unclosed ifm block", "<ifm|think>Reykjavik", "Reykjavik", None),
    ("integ", "blank lines in front of the tag are not text: the block opens the response", "\n \n<think>\nnegative", "\nnegative", None),
    ("repair", "an answer, then an unclosed block with a second thought: the answer in front stands",
     "Final answer: knave\n<think>\nActually Fi is a knight", "Final answer: knave\n", None),
    ("repair", "the same for a one-word answer", "Tokyo\n<think>\nHmm. The gala city was Reykjavik", "Tokyo\n", None),
    ("repair", "a closed block, the answer, then a second block left open: the answer between them",
     "<think>a</think>draft<think>final text", "draft", None),
    ("repair", "the price: a preamble in front of the tag is taken for the answer",
     "Let me think.\n<think>\nFinal answer: 96", "Let me think.\n", None),
    # a closing tag in `before` (the template prefilled the opening one): "in front" starts behind it
    ("repair", "prefilled reasoning closed by its tag, the answer, then a block left open: the answer behind the closing tag",
     "could be positive</think>negative<think>or neutral", "negative", None),
    ("integ", "prefilled reasoning closed by its tag, then a block left open: the reasoning is not text in front",
     "Final answer: 96 as a draft</think>\n<think>\nFinal answer: 95", "\nFinal answer: 95", None),
    ("integ", "prefilled reasoning and a stray opening tag, nothing on either side: the text as normalize() leaves it",
     "negative</think><think>", "negative</think>", None),
    ("integ", "the block opens at the FIRST unclosed tag; later opening tags are text inside it",
     "<think>a<think>b", "a<think>b", None),
    ("integ", "nothing after the opening tag: a stray tag, the text in front of it is the answer", "Reykjavik\n<think>", "Reykjavik\n", None),
    ("integ", "only an opening tag", "<think>", "", None),
    # not inside a block at the end: normalize(), whatever `finished` says
    ("integ", "closed block with an answer", "<think>" + COT + "</think>negative", "negative", "negative"),
    ("integ", "close-only form with an answer", COT + "</think>negative", "negative", "negative"),
    ("integ", "plain answer", "negative", "negative", "negative"),
    ("integ", "closed block with nothing after it (normalize falls back to the text)", "<think>negative</think>", "<think>negative</think>", "<think>negative</think>"),
    ("integ", "harmony final channel", "<|channel|> analysis<|message|> x <|end|><|start|> assistant<|channel|> final<|message|> negative", "negative", "negative"),
    ("integ", "null response: no text, and not the 'inside its reasoning' signal", None, "", ""),
    ("integ", "empty response", "", "", ""),
    ("integ", "a number where a string should be", 12.5, "", ""),
]

# reasoning_field_only(row): (name, row, expected). The row, not a tag, says that the stored text is
# the engine's reasoning field - what the staged v2 runners write, and the study rows of 2026-12-05.
FIELD_ONLY = [
    ("Ollama runner stored .thinking (meta.answer_field)", {"meta": {"answer_field": "thinking"}}, True),
    ("llama.cpp runner stored reasoning_content", {"meta": {"answer_field": "reasoning_content"}}, True),
    ("sampling-study row: fallback_thinking", {"fallback_thinking": True, "meta": {}}, True),
    ("reasoning stored in front of an answer: an answer WAS returned", {"meta": {"answer_field": "reasoning_content+content"}}, False),
    ("fallback_thinking false", {"fallback_thinking": False, "meta": {"num_predict": 20000}}, False),
    ("an ordinary row", {"meta": {"num_predict": 20000}}, False),
    ("a legacy row without meta", {"tier": "text"}, False),
    ("meta is not a mapping", {"meta": "x"}, False),
    ("no row", None, False),
]
# ... in spellings no runner writes (review of 2026-12-07: the comparison was exact). (name, row, expected, tag)
FIELD_SPELLINGS = [
    ("meta.answer_field 'Thinking'", {"meta": {"answer_field": "Thinking"}}, True, "review3"),
    ("meta.answer_field 'THINKING'", {"meta": {"answer_field": "THINKING"}}, True, "review3"),
    ("meta.answer_field ' thinking '", {"meta": {"answer_field": " thinking "}}, True, "review3"),
    ("meta.answer_field 'Reasoning_Content'", {"meta": {"answer_field": "Reasoning_Content"}}, True, "review3"),
    ("fallback_thinking 'true' (a text)", {"fallback_thinking": "true"}, True, "review3"),
    ("fallback_thinking ' True '", {"fallback_thinking": " True "}, True, "review3"),
    ("fallback_thinking 1", {"fallback_thinking": 1}, True, "review3"),
    ("'Reasoning_Content+Content': an answer WAS returned", {"meta": {"answer_field": "Reasoning_Content+Content"}}, False, "kept"),
    ("fallback_thinking 'false'", {"fallback_thinking": "false"}, False, "kept"),
    ("fallback_thinking 0", {"fallback_thinking": 0}, False, "kept"),
    ("fallback_thinking 2", {"fallback_thinking": 2}, False, "kept"),
    ("meta.answer_field is not a text", {"meta": {"answer_field": ["thinking"]}}, False, "kept"),
    ("meta.answer_field 'content'", {"meta": {"answer_field": "Content"}}, False, "kept"),
]

# One marker repeated: what a runaway generation looks like. normalize() and its companions are timed
# on 1 MB of each. The first two are the case the 2026-12-06 change is about (thousands of opening
# tags, no closing one); the rest show that no other dialect has the same problem.
FLOODS = ["<think>", "<think>x\n", "<|channel>thought ", "<seed:think>", "<|content_thinking|>a", "<ifm|think>",
          "</think>", "<channel|>", "<think>a</think>", "<|channel>   ", "to=user<|message|>a", "<|message|>a",
          "<|channel|> final ", "<|channel|>  "]
SIZES = tuple(1000 * 2 ** k for k in range(10)) + (1000000,)     # 1,000 ... 512,000, then 1 MB
STEP_LIMIT = 0.5      # CPU seconds a size below 1 MB may take before the check gives up
FINAL_LIMIT = 5.0     # CPU seconds 1 MB may take (measured 2026-12-06: 0.02 - 0.16 s)

results = []   # (tag, name, ok, detail)

def check(tag, name, fn):
    try:
        ok, detail = fn()
    except Exception as e:                      # an API missing in an older copy is a failed check
        ok, detail = False, "%s: %s" % (type(e).__name__, e)
    results.append((tag, name, bool(ok), detail))

def cpu(fn):
    t = time.process_time()
    fn()
    return time.process_time() - t

slowest = [0.0, ""]

def linear(fn, unit):
    """fn on `unit` repeated up to 1 MB: (ok, detail). The sizes double; linear code takes twice
    as long per step, quadratic code four times as long and is stopped at STEP_LIMIT."""
    if OLD:
        # [integ] checks are not judged against the pre-audit copy, and timing its quadratic code costs minutes
        if fn is not normalize or unit in QUADRATIC_BEFORE:
            return False, "not run against the pre-audit copy"
    d = 0.0
    for n in SIZES:
        text = unit * (n // len(unit))
        d = cpu(lambda: fn(text))
        if n < SIZES[-1] and d > STEP_LIMIT:
            return False, "already %.1f s CPU for %d characters of %r" % (d, n, unit)
    if d > slowest[0]:
        slowest[:] = [d, unit]
    return d <= FINAL_LIMIT, "%.2f s CPU for 1 MB of %r (limit %.0f s)" % (d, unit, FINAL_LIMIT)

for tag, name, raw, want in CASES:
    check(tag, name, lambda raw=raw, want=want: (normalize(raw) == want, "got %r" % (normalize(raw),)))
    # IDEMPOTENCE: the sweep scripts re-apply normalize() to already-normalised files. Tagged [kept]
    # whatever the case's own tag: a second pass changed nothing before 2026-12-05 either (the old
    # code left the new wrappers alone), and it must change nothing now that they are cut.
    check("kept", name + "  [idempotent]",
          lambda raw=raw: (normalize(normalize(raw)) == normalize(raw), "second pass gave %r" % (normalize(normalize(raw)),)))

for tag, name, raw, want in AUDIT1211:
    check(tag, name, lambda raw=raw, want=want: (normalize(raw) == want, "got %r" % (normalize(raw),)))
    check("a12kept", name + "  [idempotent]",
          lambda raw=raw: (normalize(normalize(raw)) == normalize(raw), "second pass gave %r" % (normalize(normalize(raw)),)))
for tag, name, raw, want in UNCLOSED_A12:
    check(tag, "reasoning_unclosed: " + name, lambda raw=raw, want=want: (unclosed(raw) is want, "got %r" % (unclosed(raw),)))
    check(tag, "reasoning_unclosed: " + name + "  [verdict survives normalize]",
          lambda raw=raw, want=want: (unclosed(normalize(raw)) is want, "got %r" % (unclosed(normalize(raw)),)))
for unit in ("<|end_message|>", "<|channel>final ", "<|channel>final <channel|>", "<thinking>", "<think><|message|>a</think>"):
    check("a12kept", "linear time: normalize on 1 MB of %r" % unit, lambda unit=unit: linear(normalize, unit))

# an unclosed block is not cut (there is no answer to cut down to) - but it must still be a str,
# stable under a second pass, and still recognisable as unclosed afterwards
for tag, name, raw, want in UNCLOSED:
    check(tag, name, lambda raw=raw, want=want: (unclosed(raw) is want, "got %r" % (unclosed(raw),)))
    if isinstance(raw, str):
        check("kept", name + "  [idempotent]",
              lambda raw=raw: (normalize(normalize(raw)) == normalize(raw), "second pass differs"))
        check(tag, name + "  [verdict survives normalize]",
              lambda raw=raw, want=want: (unclosed(normalize(raw)) is want, "got %r" % (unclosed(normalize(raw)),)))

# non-strings pass straight through (a null response once took the dashboard build down)
for v in (None, "", 0, 12.5, ["x"]):
    check("kept", "passthrough of %r" % (v,), lambda v=v: (normalize(v) is v or normalize(v) == v, "got %r" % (normalize(v),)))
check("kept", "normalize(str) returns str for every case",
      lambda: (all(isinstance(normalize(c[2]), str) for c in CASES), ""))

# ---- 2026-12-06: the shared rule for a response that ends inside its reasoning
for tag, name, raw, fin, unfin in DELIVERED:
    check(tag, "delivered_text, finished: " + name,
          lambda raw=raw, fin=fin: (delivered(raw, True) == fin and delivered(raw) == fin, "got %r" % (delivered(raw, True),)))
    check("integ", "delivered_text, unfinished: " + name,
          lambda raw=raw, unfin=unfin: (delivered(raw, False) == unfin and type(delivered(raw, False)) is type(unfin),
                                        "got %r" % (delivered(raw, False),)))
    if isinstance(raw, str):
        # the rule agrees with reasoning_unclosed(): None exactly for the responses that one flags
        check("integ", "delivered_text is None exactly when reasoning_unclosed: " + name,
              lambda raw=raw: ((delivered(raw, False) is None) is unclosed(raw), "unclosed=%r" % (unclosed(raw),)))
for name, r, want in FIELD_ONLY:
    check("repair", "reasoning_field_only: " + name, lambda r=r, want=want: (field_only(r) is want, "got %r" % (field_only(r),)))
for name, r, want, tag in FIELD_SPELLINGS:
    # (the guard rails among them are judged like [repair] checks: the function is absent before the review of 2026-12-06)
    check("review3" if tag == "review3" else "repair", "reasoning_field_only: " + name,
          lambda r=r, want=want: (field_only(r) is want, "got %r" % (field_only(r),)))
check("integ", "split_unclosed: text in front of the block and text inside it",
      lambda: (split_unclosed("draft<think>rest") == ("draft", "rest") and split_unclosed("<think>a</think>b") is None
               and split_unclosed("a</think>b") is None and split_unclosed("") is None and split_unclosed(None) is None,
               "got %r" % (split_unclosed("draft<think>rest"),)))

# ---- 2026-12-06: cost. Tagged [integ] for the two unclosed-marker floods of every dialect that
# folds onto <think> (quadratic before), [kept] for the rest (linear before and now).
QUADRATIC_BEFORE = {"<think>", "<think>x\n", "<|channel>thought ", "<seed:think>", "<|content_thinking|>a", "<ifm|think>"}
for unit in FLOODS:
    tag = "integ" if unit in QUADRATIC_BEFORE else "kept"
    check(tag, "linear time: normalize on 1 MB of %r" % unit, lambda unit=unit: linear(normalize, unit))
for unit in ("<think>", "<|channel>thought ", "<think>a</think>"):
    # reasoning_unclosed() dates from 2026-12-05, so where it was already linear the check is [new]
    tag = "integ" if unit in QUADRATIC_BEFORE else "new"
    check(tag, "linear time: reasoning_unclosed on 1 MB of %r" % unit, lambda unit=unit: linear(unclosed, unit))
    check("integ", "linear time: delivered_text on 1 MB of %r" % unit,
          lambda unit=unit: linear(lambda t: (delivered(t, True), delivered(t, False)), unit))
# the review of 2026-12-06 made delivered_text() look for the last closing tag in front of an open block
check("integ", "linear time: delivered_text on 1 MB of 'x</think>' followed by an open block",
      lambda: linear(lambda t: (delivered(t + "<think>y", True), delivered(t + "<think>y", False)), "x</think>"))
check("new", "a flood of 2,000 unclosed tags comes back unchanged (bar the last line break) and counts as unclosed",
      lambda: ((lambda t: normalize(t) == t.strip() and unclosed(t) is True)("<think>x\n" * 2000), ""))

def count(tag, ok=None):
    return sum(1 for r in results if r[0] == tag and (ok is None or r[2] is ok))

if OLD or POST or PRE or RV or A12:
    # against an older copy: a check that claims to test a change must FAIL there, the rest must pass
    must_fail = "new" if OLD else "integ" if POST else "repair" if PRE else "review3" if RV else "audit1211"
    # the pre-audit copy predates what [integ] is about; [repair] is judged against its own snapshot only,
    # [review3] against the files as the review of 2026-12-07 found them only; [audit1211] and its guard
    # rails [a12kept] by --audit1211 only
    a12 = ("audit1211", "a12kept")
    not_judged = (("integ", "repair", "review3") + a12 if OLD else ("repair", "review3") + a12 if POST
                  else ("review3",) + a12 if PRE else a12 if RV else ())
    wrong = [r for r in results if r[0] not in not_judged and ((r[0] == must_fail) == r[2])]
    for tag, name, ok, detail in wrong:
        print("  **%s** [%s] %s  (%s)" % ("NOT A REGRESSION TEST" if tag == must_fail else "OLD CODE DIFFERS", tag, name, detail))
    others = [r for r in results if r[0] != must_fail and r[0] not in not_judged]
    print("old code %s: %d [%s] checks, %d fail there as they should; %d other checks, %d pass there%s"
          % (CODE, count(must_fail), must_fail, count(must_fail, False), len(others), sum(1 for r in others if r[2]),
             "".join("; %d [%s] checks not judged against this copy" % (count(t), t) for t in not_judged)))
    # a check can fail on the old copy for a wrong result or because the function / argument it
    # calls did not exist yet; the second kind shows that the feature is new, not that a result changed
    absent = sum(1 for r in results if r[0] == must_fail and not r[2]
                 and str(r[3]).split(":")[0] in ("AttributeError", "TypeError", "NameError", "ImportError"))
    print("  (%d of the failing [%s] checks fail there with a wrong result, %d because what they call does not exist in that copy)"
          % (count(must_fail, False) - absent, must_fail, absent))
    mode = "--old" if OLD else "--post" if POST else "--prerepair" if PRE else "--review3" if RV else "--audit1211"
    print("\nSELFTEST %s" % mode, "OK" if not wrong else "FAILED")
    sys.exit(0 if not wrong else 1)

bad = [r for r in results if not r[2]]
for tag, name, ok, detail in results:
    if not ok:
        print("  **FAIL** [%s] %s  (%s)" % (tag, name, detail))
print("%d checks (%d new, %d integ, %d repair, %d review3, %d audit1211, %d kept), %d failed  (code: %s)"
      % (len(results), count("new"), count("integ"), count("repair"), count("review3"), count("audit1211"),
         count("kept") + count("a12kept"), len(bad), CODE))
print("linear time: the slowest 1 MB input took %.2f s CPU (%r)" % (slowest[0], slowest[1]))
if bad:
    print("  failed by tag:", {t: sum(1 for r in bad if r[0] == t) for t in sorted(set(r[0] for r in bad))})
print("\nSELFTEST", "OK" if not bad else "FAILED")
sys.exit(0 if not bad else 1)
