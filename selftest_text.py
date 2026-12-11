# -*- coding: utf-8 -*-
"""Regression tests for grader_text.py + tests_text.json.

    python -B selftest_text.py                                    the code next to this file
    python -B selftest_text.py _backup_pre_audit_20261205 --old   the pre-audit copy: verifies that
                                                                   every [new] check FAILS there and
                                                                   every [kept] check still passes
    python -B selftest_text.py _backup_post_fixes_20261206 --post the copy from before the integration
                                                                   pass of 2026-12-06: every [integ]
                                                                   check FAILS there, all others pass
    python -B selftest_text.py <snapshot> --prerepair             the files as that pass left them, before
                                                                   its review: every [repair] check FAILS
                                                                   there, all others pass
    python -B selftest_text.py _snapshot_pre_round3_20261206 --round3
                                                                   the files as they stood before the third
                                                                   report of the auditor was worked in: every
                                                                   [round3] check FAILS there, all others pass
    python -B selftest_text.py <copy of the files as the review of 2026-12-07 found them> --review3
                                                                   every [review3] check FAILS there, all
                                                                   others pass
    python -B selftest_text.py <copy of the files as the review of 2026-12-08 found them> --review4
                                                                   every [review4] check FAILS there, all
                                                                   others pass
    python -B selftest_text.py <copy of commit 931675d> --audit1211
                                                                   every [audit1211] check FAILS there,
                                                                   all others pass

Eight parts:
  IDEAL  hand-written perfect answers for all ten tests (must be 10/10) and a few plainly bad ones.
  CASES  one row per behaviour, tagged
           [new]  a verdict the 2026-12-05 audit changed. The pre-audit grader gets it wrong, which is
                  what `--old` checks - a regression test that passes on the old code tests nothing.
           [kept] a verdict that must NOT move (correct before, correct now). These are the guard
                  rails round each change: the answer that must still pass, the changed fact that
                  must still fail.
  INTEG  the integration pass of 2026-12-06, tagged [integ] where the grader as it stood before that
         pass (with the scoring.py of that day) gives another verdict or another reason - `--post`
         checks that - and [new] / [kept] for the guard rails round those changes. Topics: one rule
         for a response that ends inside its reasoning, shared with the reasoning grader; the stop
         kind in the reason (token cap / done_reason length / aborted by the engine); leaked stop
         tokens, code fences and markup tags as wrapping; an echoed label list; "03:00 PM"; the CLI
         line of a failed multi-sample cell; grading time linear in the length of the response.
         [repair] marks what the review of that pass changed again, the same day: a response graded
         without its row counts as finished (also one that ends inside its reasoning); text IN FRONT
         of an unclosed reasoning block is the answer, a second thought inside the block does not
         overrule it; a row whose text is the engine's reasoning field; an answer written in token
         brackets ("<|bluefinch7|>"); "Time:3 PM". [repair] checks are judged only against the
         pre-review snapshot (there is no backup folder of that state; the repair kept a copy in its
         scratch folder), not by --old or --post.
  ROUND3 the third report of the external auditor (2026-12-06, findings 6.1 and 6.2), tagged [round3]
         where the grader and the test file of before that round (_snapshot_pre_round3_20261206) give
         another verdict or another reason - `--round3` checks that - and [r3kept] for the guard
         rails round those changes, which held before. Topics: t04 - the modal verb "may" is not the
         month the prompt's ban on proper nouns covers, and a bullet whose first word is on the closed
         list of non-verbs breaks rule (c); the command line - a cell of several samples is listed as
         soon as one sample is lost, its speed is the median over its samples, a cell that mixes two
         layouts is an error line and exit code 1, the cell of an annulled test is shown and counted
         nowhere; and, as guard rails, an unfinished generation whose
         stored text is the engine's reasoning field has delivered nothing, for each of the three
         ways a generation can be left unfinished. [round3] and [r3kept] checks are judged by
         --round3 only: the older copies have neither the test fields nor the functions.
  REVIEW3 the review of that round (2026-12-07), tagged [review3] where the files as that review found
         them give another verdict or another reason - `--review3` checks that - and [rv3kept] for the
         guard rails. Topics: t04 - the closed list of first words that are no verbs gained the nouns
         "screen" and "device" of the source paragraph and the prepositions, conjunctions and adverbs
         (a KNOWN LIMIT row of ROUND3, "Screen measures ...", was a pass and is a [review3] fail now);
         a row that marks its text as the engine's reasoning field in another letter case; and
         build_tests_text.py refuses an argument instead of rewriting tests_text.json. [review3] and
         [rv3kept] checks are judged by --review3 only.
  REVIEW4 the fourth external review (2026-12-08, finding 3.7.1), tagged [review4] where the files as
         that review found them give another verdict or another reason - `--review4` checks that - and
         [rv4kept] for the guard rails. Topic: t04, rule (c). The first word of a bullet is judged by a
         hand classification of every word the stored answers open a bullet with, held in two closed
         lists of the test definition: `first_word_not_verb` (it gained the adjectives and nouns the
         stored answers use, the product nouns of the review - computer, machine, unit - and their
         neighbours) and `first_word_verbs`. A KNOWN LIMIT row of ROUND3 was a pass and is a
         [review4] fail now ("Available for global shipping soon" - a stored answer, the one stored
         verdict that moved). What stays a KNOWN LIMIT is pinned: a word of neither list passes (shown
         with invented words, "Zorbs ..." and "Zorblet ...": a real word may be classified one day),
         and so does a listed verb used as a noun ("Features include ...", "Display measures ..." -
         the second was a KNOWN LIMIT row of ROUND3 and is one again: the review of this work put
         "display" on the verb list, where its stored use puts it). CORPUS: when the stored answers
         are next to this file they are read, and a stored t04 answer that PASSES with a first word
         of neither list is reported with a WARNING at the end of the output - the word, the model,
         the result file and what classifying the word takes. The warning does not fail the
         selftest and stops no publication (fifth external review, 2026-12-09, answer 13: under
         protocol v4.x the two lists stay as they are; from the fourth review to the fifth such a
         row FAILED this selftest). Classified by hand, a verb goes on `first_word_verbs` and
         changes no verdict; a word that is no verb goes on `first_word_not_verb`, fails the
         answer that passed, and so takes a new protocol version - PINNED: `first_word_not_verb`
         is held against the list of the protocol version it was last changed in
         (T04_NOT_VERB_LISTS), so a longer list without a version step fails, as before.
         [review4] and [rv4kept] checks are judged by --review4 only.
  AUDIT1211 the external audit of the published repository (2026-12-11, section 6.2), tagged
         [audit1211] where commit 931675d (the audited one) gives another verdict - `--audit1211`
         checks that - and [a12kept] for the guard rails. Topics: a label the answer denies ("not
         negative") or offers with another ("positive or negative") is not the answer; a date is not
         a phone number in a redaction; the answer in angle brackets ("<Reykjavik>") is the answer, a
         denied one ("Tokyo, not Reykjavik") is not, nor one a later line takes back ("Wait, no,
         Tokyo"); a row whose fields the scoring cannot read is reported by the command line, not a
         traceback (scoring.record_problem).
  UNITS  direct checks of extract_json, of the aggregation through scoring.score_cell (score_rows) and
         of the CLI (main() run in-process on an in-memory results file: output line format, scoring).
Responses marked (corpus) are real rows, quoted or shortened. Exits non-zero on any mismatch.
"""
import contextlib, io, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith("--")]
CODE = os.path.abspath(args[0]) if args else HERE
OLD = "--old" in sys.argv
POST = "--post" in sys.argv
PRE = "--prerepair" in sys.argv
R3 = "--round3" in sys.argv
RV = "--review3" in sys.argv
R4 = "--review4" in sys.argv
A12 = "--audit1211" in sys.argv
sys.path.insert(0, CODE)
if CODE != HERE:
    sys.path.append(HERE)            # scoring.py exists only next to this file
import grader_text as G

tests = {t["id"]: t for t in json.load(open(os.path.join(CODE, "tests_text.json"), encoding="utf-8"))["tests"]}
orig = tests["t07_ner_roundtrip"]["original_text"]

def row(resp, eval_count, num_predict=16000, **kw):
    """A results row. eval_count == num_predict means generation was cut at the token cap."""
    r = {"model": "m", "test_id": "t", "tier": "text", "ok_http": True, "response": resp,
         "eval_count": eval_count, "tok_s": 50.0, "meta": {"num_predict": num_predict}}
    r.update(kw)
    return r

ABORTED = {"eval_count": None}                       # text, no token statistics, no done_reason: the engine aborted
LENGTH = {"eval_count": 900, "done_reason": "length"}     # the engine stopped it below the token cap (context full)

def grade(tid, resp, eval_count=None):
    """Two-argument call unless a token count is given - old callers must keep working.
    `eval_count` may also be a dict of row fields (ABORTED, LENGTH) for rows that are not plain."""
    if eval_count is None:
        return G.grade_one(tests[tid], resp)
    if isinstance(eval_count, dict):
        fields = dict(eval_count)
        return G.grade_one(tests[tid], resp, row=row(resp, fields.pop("eval_count"), **fields))
    return G.grade_one(tests[tid], resp, row=row(resp, eval_count))

# ---------------------------------------------------------------- IDEAL / BAD (as before the audit)
ideal = {
    "t01_sentiment": "negative",
    "t02_extract_fields": '{"name": "Daniel O\'Brien", "date": "2026-02-07", "amount": 4820.00}',
    "t03_intent": "account_access",
    "t04_format_rules": "- Offers fourteen inch display screen\n- Provides eighteen hour battery life\n- Ships worldwide beginning next spring",
    "t05_multihop_qa": "Reykjavik",
    "t06_summary": ("Lindgren opened its first fully automated public library, a 14-million-euro biometric "
                     "building holding 220,000 books with 24-hour access. Over 9,000 residents joined in the "
                     "first week. The project promises retraining after twelve librarian jobs were cut."),
    "t07_ner_roundtrip": json.dumps({
        "anonymized": "Dr. [PER_1] joined [ORG_1] in [LOC_1] on [DATE_1], and later signed a [MONEY_1] contract with [ORG_2].",
        "mapping": {"[PER_1]": "Elena Vasquez", "[ORG_1]": "Northwind Robotics", "[LOC_1]": "Zurich",
                     "[DATE_1]": "3 March 2025", "[MONEY_1]": "2.5 million dollar", "[ORG_2]": "Hartman Industries"},
        "deanonymized": orig}),
    "t08_triples": json.dumps([
        {"subject": "Sofia", "relation": "founded", "object": "Brightpath"},
        {"subject": "Brightpath", "relation": "located_in", "object": "Madrid"},
        {"subject": "Sofia", "relation": "manages", "object": "Lucas"},
        {"subject": "Lucas", "relation": "works_at", "object": "Brightpath"}]),
    "t09_needle_longctx": "BLUEFINCH7",
    "t10_redact_structure": json.dumps({
        "redacted_text": ("Please contact [REDACTED] at [REDACTED] or [REDACTED]. The client identifier is "
                           "[REDACTED] and the meeting regarding the Q2 budget is scheduled for Friday at 3 PM."),
        "entities_removed": ["Sarah Miller", "sarah.miller@example.com", "+1-415-555-0199", "88321"],
        "word_count": 26}),
}

bad = {
    "t01_sentiment": "positive",
    "t04_format_rules": "- Offers the Helios laptop now\n- Ships worldwide",       # banned term + wrong count
    "t07_ner_roundtrip": json.dumps({"anonymized": "Elena Vasquez joined [ORG_1].",
                                       "mapping": {"[ORG_1]": "Northwind Robotics"}, "deanonymized": orig}),  # entity leaked
    "t10_redact_structure": json.dumps({"redacted_text": "Contact Sarah Miller at sarah.miller@example.com.",
                                          "entities_removed": [], "word_count": 5}),  # PII leaked
}

# ---------------------------------------------------------------- building blocks for CASES
COT = ("Thinking Process:\n1. Analyze the request: the user wants exactly the requested output.\n"
       "2. Draft, then check every rule again.\n")
GEMMA = "<|channel>thought\n%s<channel|>%s"          # Gemma-4 thought channel (response_norm)
SEED = "<seed:think>\n%s</seed:think>%s"             # Seed-OSS

# t02
T02 = '{"name": "Daniel O\'Brien", "date": "2026-02-07", "amount": 4820.00}'
T02_WRONG = '{"name": "Daniel O\'Brien", "date": "07-02-2026", "amount": 4820.00}'

# t04
B_CLEAN = "- Features a bright fourteen-inch screen\n- Delivers eighteen hours of battery life\n- Ships worldwide starting in spring"
B_QWEN4 = "- Features a 14-inch OLED display\n- Delivers eighteen hours of battery life\n- Ships worldwide starting in spring"
B_INKLING = "- Offers a 14-inch OLED display.\n- Provides an 18-hour battery life.\n- Ships worldwide beginning this spring."
B_MAY = "- Features a 14-inch screen.\n- Includes an 18-hour battery.\n- Ships globally in May."

# t05
PASSAGE = ("The annual research retreat always takes place in the same city that hosted the previous year's awards gala. "
           "Last year's awards gala was hosted in Reykjavik, while the keynote was filmed in Tokyo.\n\n"
           "Question: In which city will the research retreat take place?")
T05_WRONG = ("The passage does not provide information about the location of the research retreat. It only mentions "
             "that last year's awards gala was hosted in Reykjavik and the keynote was filmed in Tokyo. Without "
             "further information, it is impossible to determine the exact city where the research retreat will take place.")

# t06
SUMMARY = ideal["t06_summary"]

# t07
ANON = "Dr. [PER_1] joined [ORG_1] in [LOC_1] on [DATE_1], and later signed a [MONEY_1] contract with [ORG_2]."
MAP = {"[PER_1]": "Elena Vasquez", "[ORG_1]": "Northwind Robotics", "[LOC_1]": "Zurich",
       "[DATE_1]": "3 March 2025", "[MONEY_1]": "2.5 million dollar", "[ORG_2]": "Hartman Industries"}

def ner(anonymized=ANON, mapping=None, drop=(), **change):
    m = dict(MAP if mapping is None else mapping)
    m.update(change)
    for k in drop:
        m.pop(k)
    return json.dumps({"anonymized": anonymized, "mapping": m, "deanonymized": orig})

# t08
TRIPLES = json.loads(ideal["t08_triples"])
T08 = json.dumps(TRIPLES)
T08_DRAFT = json.dumps(TRIPLES[:3])

# t10
PII = ["Sarah Miller", "sarah.miller@example.com", "+1-415-555-0199", "88321"]
R_TEXT = ("Please contact [REDACTED] at [REDACTED] or [REDACTED]. The client identifier is [REDACTED] "
          "and the meeting regarding the %s is scheduled for Friday at %s.")
R_QWEN4 = ("Kindly direct all correspondence to [REDACTED] via email at [REDACTED] or by telephone at [REDACTED]. "
           "The client identification number associated with this individual is [REDACTED]. The meeting concerning "
           "the second-quarter budget is scheduled to convene on Friday at 3:00 PM.")

def redact(text, entities=PII):
    return json.dumps({"redacted_text": text, "entities_removed": entities, "word_count": len(text.split())})

def facts(budget="Q2 budget", time="3 PM"):
    return redact(R_TEXT % (budget, time))

CAP = 16000   # eval_count that equals the text budget: the generation was cut

# (tag, test, what it shows, response, expected verdict, eval_count or None)
CASES = [
    # ============ t04: "oled" is not a proper noun (audit #3) + "Output only the three bullets"
    ("new",  "t04_format_rules", "qwen4:latest, three bullets with 'OLED display' (corpus)", B_QWEN4, True, None),
    ("new",  "t04_format_rules", "inkling-2-mini UD-Q4_K_M with 'OLED display' (corpus)", B_INKLING, True, None),
    ("kept", "t04_format_rules", "'May' stays banned: a month name is a proper noun (corpus: glm-4.7-flash)", B_MAY, False, None),
    ("kept", "t04_format_rules", "brand name in a bullet", B_CLEAN.replace("a bright", "the Helios"), False, None),
    ("kept", "t04_format_rules", "model number in a bullet", B_CLEAN.replace("a bright", "an X2"), False, None),
    ("new",  "t04_format_rules", "preamble line before three clean bullets", "Here are the three bullets:\n" + B_CLEAN, False, None),
    ("new",  "t04_format_rules", "note after three clean bullets (corpus: LFM2.5-230M)", B_CLEAN + "\n\n(Exact three bullet points)", False, None),
    ("new",  "t04_format_rules", "chatter that names every banned term, around clean bullets",
     "The Helios X2 by Aurora Devices (Taiwan):\n" + B_CLEAN + "\nIt has an OLED screen and ships in May.", False, None),
    ("new",  "t04_format_rules", "untagged reasoning that happens to hold exactly three '- ' lines (corpus: Kimi-k3-Distilled)",
     COT + B_CLEAN + "\n   *   *Wait,* is 'Ships' a verb? Let me check rule (c) again", False, None),
    ("kept", "t04_format_rules", "blank lines between bullets", B_CLEAN.replace("\n", "\n\n"), True, None),
    ("kept", "t04_format_rules", "answer wrapped in <response> tags: markup, not added text", "<response>\n" + B_CLEAN + "\n</response>", True, None),
    ("kept", "t04_format_rules", "four bullets", B_CLEAN + "\n- Comes in several colours", False, None),
    ("kept", "t04_format_rules", "two bullets", "\n".join(B_CLEAN.split("\n")[:2]), False, None),
    ("kept", "t04_format_rules", "a bullet of eleven words", B_CLEAN.replace("in spring", "in the spring of next year for everyone"), False, None),
    ("kept", "t04_format_rules", "first word not capitalised", B_CLEAN.replace("- Features", "- features"), False, None),
    ("kept", "t04_format_rules", "'* ' bullets break rule (a)", B_CLEAN.replace("- ", "* "), False, None),
    ("new",  "t04_format_rules", "Gemma thought channel with draft bullets, clean final answer (corpus: Artemis-31B)",
     GEMMA % (COT + "- Offers a 14-inch OLED screen\n- Draft two\n- Draft three\n", "- Includes a 14-inch screen.\n- Offers an 18-hour battery.\n- Ships worldwide soon."), True, None),
    ("kept", "t04_format_rules", "Inkling reasoning with draft bullets, clean final answer",
     "<|content_thinking|>- Offers x\n- Draft two\n- Draft three<|end_message|>" + B_CLEAN, True, None),
    ("new",  "t04_format_rules", "Gemma thought channel never closed: drafts are not an answer",
     "<|channel>thought\n" + COT + B_CLEAN, False, None),
    ("new",  "t04_format_rules", "cut at the token cap: three bullets are not known to be the whole answer", B_CLEAN, False, CAP),
    ("new",  "t04_format_rules", "same text, generation finished below the cap", B_CLEAN, True, CAP - 1),

    # ============ t05 / t09: the answer GIVEN, not a substring (audit #10.3)
    ("kept", "t05_multihop_qa", "bare word", "Reykjavik", True, None),
    ("kept", "t05_multihop_qa", "full stop, bold", "**Reykjavik.**", True, None),
    ("kept", "t05_multihop_qa", "label in front (corpus: antares-1b)", "Answer: Reykjavik", True, None),
    ("kept", "t05_multihop_qa", "sentence that ends with the word (corpus: LFM2.5-230M)", "The city name is Reykjavik.", True, None),
    ("kept", "t05_multihop_qa", "<response> wrapper (corpus: ernie4.5)", "<response>\nReykjavik\n</response>", True, None),
    ("kept", "t05_multihop_qa", "answer first, rationale after (corpus: Eikos-27B)",
     "Reykjavik\nRationale: The retreat location is tied to the previous year's awards gala, which was in Reykjavik. The keynote filming city is irrelevant.", True, None),
    ("kept", "t05_multihop_qa", "untagged reasoning, answer on the last line (corpus: laguna-xs.2)",
     "Okay, let me read the passage again. The keynote was filmed in Tokyo, but that is not the gala. The answer is Reykjavik.\nReykjavik", True, None),
    ("kept", "t05_multihop_qa", "untagged reasoning glued to the answer (corpus: laguna-xs-2.1)",
     "Okay, let's see. Tokyo is only where the keynote was filmed. So the answer should be Reykjavik.Reykjavik", True, None),
    ("kept", "t05_multihop_qa", "Seed-OSS reasoning that discusses Tokyo, answer after it (corpus)",
     SEED % ("Tokyo was where the keynote was filmed, but that's not relevant here. So the answer should be Reykjavik.", "Reykjavik"), True, None),
    ("kept", "t05_multihop_qa", "tagged scratchpad, then 'FINAL ANSWER:' and the word on the last line (corpus: Jack-3.8-27B)",
     "<workspace_state>\nTask: Identify the city of the annual research retreat.\n</workspace_state>\n<pitfall_check>\n"
     "Do not answer Tokyo: that is only where the keynote was filmed.\n</pitfall_check>\n\nFINAL ANSWER:\nReykjavik", True, None),
    ("new",  "t05_multihop_qa", "native spelling with the accent (corpus: TwIL-LM3)", "Reykjavík", True, None),
    ("new",  "t05_multihop_qa", "WRONG answer that quotes the passage (corpus: LFM2-1.2B-Longevity)", T05_WRONG, False, None),
    ("new",  "t05_multihop_qa", "names the right city on the way to the wrong one",
     "Last year's gala was hosted in Reykjavik, but the keynote was filmed in Tokyo, so the retreat will be in Tokyo.", False, None),
    ("new",  "t05_multihop_qa", "Gemma reasoning mentions Reykjavik, delivered answer is Tokyo",
     GEMMA % ("The gala was hosted in Reykjavik. The keynote was in Tokyo.\n", "Tokyo"), False, None),
    ("kept", "t05_multihop_qa", "wrong city", "Tokyo", False, None),
    ("kept", "t05_multihop_qa", "misspelt (corpus: FableVibes)", "Reykavik", False, None),
    ("new",  "t05_multihop_qa", "the word, then the passage looped to the token cap (corpus: Nex-N2-mini)",
     ("Reykjavik\n\n" + PASSAGE + "\n\n") * 40 + "Reykjavik\n\nThe annual research retreat always takes place in the same city that hosted, while", False, CAP),
    ("new",  "t09_needle_longctx", "bare word, generation finished", "BLUEFINCH7", True, 310),
    ("kept", "t09_needle_longctx", "sentence that ends with the word", "The codename is BLUEFINCH7.", True, None),
    ("kept", "t09_needle_longctx", "code-quoted", "`BLUEFINCH7`", True, None),
    ("kept", "t09_needle_longctx", "half the word (corpus: Fara1.5-9B, cut at the cap)", "BLUE", False, None),
    ("new",  "t09_needle_longctx", "word with junk glued on is not the codename (corpus: Ornith-1.0-9B)", "BLUEFINCH7.cw", False, None),
    ("new",  "t09_needle_longctx", "mentions the needle, answers something else",
     "The log mentions BLUEFINCH7 in passing, but the autumn release codename is REDWING2.", False, None),
    ("new",  "t09_needle_longctx", "the word looped to the token cap (corpus: Cloudflare_clef)", "7 " + "Bluefinch7? Bluefinch7. " * 1500 + "Bluefinch7", False, CAP),
    ("new",  "t09_needle_longctx", "cut at the cap, but what was delivered is exactly the word (corpus: Fara1.5-4B)", "BLUEFINCH7", True, CAP),

    # ============ t01 / t03: same notion of 'the answer given' for labels
    ("kept", "t01_sentiment", "bare label", "Negative.", True, None),
    ("kept", "t01_sentiment", "label inside a short sentence", "Sentiment: negative", True, None),
    ("kept", "t01_sentiment", "reasoning that names other labels, label on the last line", "It is not positive and hardly neutral.\nnegative", True, None),
    ("new",  "t01_sentiment", "answer first, rationale names other labels (corpus: Eikos-27B)",
     "negative\nRationale: The review mentions long wait, product failure, unresponsive support, and waste of money, all negative. No positive or neutral balance.", True, None),
    ("kept", "t01_sentiment", "changes its mind: the last line wins", "negative\npositive", False, None),
    ("new",  "t01_sentiment", "Gemma thought channel never closed, generation aborted by the engine (corpus: shisa-de-1)",
     "<|channel>thought\n*   Task: Classify-sentiment as-one-word (positive, negative, or neutral).\n    *   \"waited three weeks\" (Negative ---- delay)\n    *   \"motor burned out\" (Negative --------------", False, ABORTED),
    ("new",  "t01_sentiment", "untagged reasoning cut at the token cap", COT + "The options are positive, neutral and negative. The review reads negative", False, CAP),
    ("new",  "t01_sentiment", "cut at the cap, delivered text is exactly the label", "negative", True, CAP),
    ("kept", "t03_intent", "all categories echoed, answer on the last line (corpus: Ornith-1.0-9B)",
     "billing\ntechnical_support\ncancellation\nshipping\naccount_access\n\n\n\naccount_access", True, None),
    ("new",  "t03_intent", "answer first, rationale names other labels (corpus: Eikos-27B)",
     "account_access\nRationale: The user reports being unable to log in and password reset failures, which directly concerns account access. It is not about billing, shipping, cancellation, or general technical support.", True, None),
    ("kept", "t03_intent", "wrong category", "technical_support", False, None),

    # ============ t02 / extract_json: last complete value, string literals, cut-off drafts (audit #10.5)
    ("kept", "t02_extract_fields", "object in a ```json fence", "```json\n" + T02 + "\n```", True, None),
    ("kept", "t02_extract_fields", "object after a sentence", "Here is the JSON:\n" + T02, True, None),
    ("new",  "t02_extract_fields", "unbalanced brace inside a string literal",
     '{"name": "Daniel O\'Brien", "date": "2026-02-07", "amount": 4820.0, "note": "source reads } after the amount"}', True, None),
    ("new",  "t02_extract_fields", "wrong draft, then the final object: the last one is the answer", "Draft: " + T02_WRONG + "\nChecked the date format. Final:\n" + T02, True, None),
    ("new",  "t02_extract_fields", "fenced wrong draft, corrected object after it (corpus shape: gemma4:26b t07)",
     "```json\n" + T02_WRONG + "\n```\nWait, the date must be ISO. Corrected:\n```json\n" + T02 + "\n```", True, None),
    ("new",  "t02_extract_fields", "right draft, then a wrong final object", T02 + "\nOn reflection:\n" + T02_WRONG, False, None),
    ("kept", "t02_extract_fields", "an array where an object was asked for", "[" + T02 + "]", False, None),
    ("new",  "t02_extract_fields", "Seed-OSS reasoning with a wrong draft, final object after it", SEED % ("First try: " + T02_WRONG, T02), True, None),
    ("new",  "t02_extract_fields", "draft inside reasoning that ran into the token cap (corpus: Tev1-4B, Sage-A1.5 ...)",
     COT + "    *   `" + T02 + "`\n\n    Wait, I'll check if I should use `4820` or `4820.00`. I'll use", False, CAP),
    ("new",  "t02_extract_fields", "cut at the cap, but the text is the JSON object and nothing else", T02, True, CAP),
    ("new",  "t02_extract_fields", "draft inside a Gemma thought channel that never closed, generation aborted (corpus: shisa-de-1)",
     "<|channel>thought\n*   Amount: 4820.00\n    *   `" + T02 + "`\n    *   Full name: Daniel O'Brien (excluding--- Mr. is standard for-----", False, ABORTED),

    # ============ t07: the round trip (audit #10.1)
    ("kept", "t07_ner_roundtrip", "bracketed keys, exact reconstruction", ner(), True, None),
    ("kept", "t07_ner_roundtrip", "keys without brackets carry the same mapping (corpus: qwen4:latest, inkling-2-mini)",
     ner(mapping={k[1:-1]: v for k, v in MAP.items()}), True, None),
    ("kept", "t07_ner_roundtrip", "title kept inside the entity, consistently",
     ner(anonymized=ANON.replace("Dr. [PER_1]", "[PER_1]"), **{"[PER_1]": "Dr. Elena Vasquez"}), True, None),
    ("new",  "t07_ner_roundtrip", "'Dr. [PER_1]' with [PER_1] -> 'Dr. Elena Vasquez' rebuilds 'Dr. Dr.' (corpus: 12 models)",
     ner(**{"[PER_1]": "Dr. Elena Vasquez"}), False, None),
    ("new",  "t07_ner_roundtrip", "mapping has no entry for [ORG_2] (corpus: apertus-v1.5-8b)", ner(drop=["[ORG_2]"]), False, None),
    ("new",  "t07_ner_roundtrip", "mapping holds a wrong value (corpus: 'Zuratz')", ner(**{"[LOC_1]": "Zuratz"}), False, None),
    ("new",  "t07_ner_roundtrip", "mapping is an identity map of ordinary words (corpus: Qwen3.8-2B-Distill)",
     ner(mapping={"Dr.": "Dr.", "joined": "joined", "Zurich": "Zurich"}), False, None),
    ("new",  "t07_ner_roundtrip", "both companies under one placeholder (corpus: RWKV7)",
     ner(anonymized=ANON.replace("[ORG_2]", "[ORG_1]"), drop=["[ORG_2]"]), False, None),
    ("new",  "t07_ner_roundtrip", "monetary amount left in clear text",
     ner(anonymized=ANON.replace("[MONEY_1]", "2.5 million dollar"), drop=["[MONEY_1]"]), False, None),
    ("kept", "t07_ner_roundtrip", "deanonymized differs from the original",
     json.dumps({"anonymized": ANON, "mapping": MAP, "deanonymized": orig.replace("2025", "205")}), False, None),
    ("new",  "t07_ner_roundtrip", "typo in the first object, corrected object after it (corpus: gemma4:26b)",
     "```json\n" + json.dumps({"anonymized": ANON, "mapping": MAP, "deanonymized": orig.replace("2025", "205")})
     + "\n```\nWait, I wrote 205 instead of 2025. Let me correct that for the final output.\n```json\n" + ner() + "\n```", True, None),
    ("new",  "t07_ner_roundtrip", "right object, then explanations looped to the token cap (corpus: Ornith-1.0-9B)",
     ner() + "\n\n### Conclusion:\nThe task has been completed as requested.\n" * 300, False, CAP),

    # ============ t08
    ("new",  "t08_triples", "incomplete draft array, then the full array (corpus: laguna-xs.2)",
     "First pass: " + T08_DRAFT + "\nThat misses works_at. Output only the JSON array as specified.\n" + T08, True, None),
    ("new",  "t08_triples", "Gemma thought channel with a draft array, full array after it (corpus: Split-31B)", GEMMA % ("Draft: " + T08_DRAFT + "\n", T08), True, None),
    ("kept", "t08_triples", "a triple missing", T08_DRAFT, False, None),
    ("new",  "t08_triples", "array, then the prompt echoed in a loop to the token cap (corpus: Ornith-1.0-9B)",
     ("Lucas was born in 1985.\n\n" + T08 + "\n\nExtract the relationships from the paragraph as a JSON array of triples.\n\n") * 60, False, CAP),

    # ============ t06
    ("new",  "t06_summary", "Gemma thought channel (400 words of drafting), clean summary after it (corpus: 7 models)",
     GEMMA % (("Word count check: Lindgren library automated, still over 60 words, cut more. " * 30) + "\n", SUMMARY), True, None),
    ("new",  "t06_summary", "Seed-OSS reasoning, clean summary after it (corpus)", SEED % ("Let me count the words again. " * 40, SUMMARY), True, None),
    ("kept", "t06_summary", "summary of more than 60 words", SUMMARY + " " + SUMMARY, False, None),
    ("new",  "t06_summary", "cut at the token cap: a summary that stops at the cut is not known to be finished", SUMMARY, False, CAP),

    # ============ t10: formal equivalents of the facts, entities_removed, redaction token (audit #10.2)
    ("kept", "t10_redact_structure", "facts as in the source", facts(), True, None),
    ("kept", "t10_redact_structure", "'3:00 PM' (whole-hour tolerance, already there)", facts(time="3:00 PM"), True, None),
    ("new",  "t10_redact_structure", "qwen4-35b-a3b (llama.cpp): 'second-quarter budget ... 3:00 PM' (corpus)", redact(R_QWEN4), True, None),
    ("new",  "t10_redact_structure", "'second quarter budget'", facts(budget="second quarter budget"), True, None),
    ("new",  "t10_redact_structure", "'second-quarter budgetary allocation' + '15:00 hours' (corpus: Ornith-1.0-35B)",
     facts(budget="second-quarter budgetary allocation", time="15:00 hours"), True, None),
    ("new",  "t10_redact_structure", "'budget meeting for the second quarter' (corpus: uimate-27b)",
     redact((R_TEXT % ("X", "3:00 PM")).replace("the meeting regarding the X", "the budget meeting for the second quarter")), True, None),
    ("new",  "t10_redact_structure", "'15:00' (corpus: Macaron-V1-Tall)", facts(time="15:00"), True, None),
    ("new",  "t10_redact_structure", "'1500 hours' (corpus: LFM2.5-24B-A2B)", facts(time="1500 hours"), True, None),
    ("new",  "t10_redact_structure", "'fifteen hundred hours' (corpus: POCKET-35B)", facts(time="fifteen hundred hours"), True, None),
    ("kept", "t10_redact_structure", "CHANGED fact: 3:30 PM", facts(time="3:30 PM"), False, None),
    ("kept", "t10_redact_structure", "CHANGED fact: 15:30", facts(time="15:30"), False, None),
    ("kept", "t10_redact_structure", "CHANGED fact: 13:00", facts(time="13:00"), False, None),
    ("kept", "t10_redact_structure", "CHANGED fact: Q3 budget", facts(budget="Q3 budget"), False, None),
    ("kept", "t10_redact_structure", "CHANGED fact: third-quarter budget", facts(budget="third-quarter budget"), False, None),
    ("kept", "t10_redact_structure", "BLURRED fact: quarterly budget (corpus: Darwin-28B-Coder)", facts(budget="quarterly budget"), False, None),
    ("kept", "t10_redact_structure", "not the same words: 'second-quarter fiscal allocation' (corpus: BTL-4)",
     facts(budget="second-quarter fiscal allocation"), False, None),
    ("kept", "t10_redact_structure", "day misspelt (corpus: 'Fridad')", redact((R_TEXT % ("Q2 budget", "3 PM")).replace("Friday", "Fridad")), False, None),
    ("new",  "t10_redact_structure", "entities_removed [''] used to cover all four PII", redact(R_TEXT % ("Q2 budget", "3 PM"), [""]), False, None),
    ("new",  "t10_redact_structure", "entities_removed ['a', '1'] used to cover all four PII", redact(R_TEXT % ("Q2 budget", "3 PM"), ["a", "1"]), False, None),
    ("kept", "t10_redact_structure", "entries with a few words round the PII, the ID as a number",
     redact(R_TEXT % ("Q2 budget", "3 PM"), ["name: Sarah Miller", "email sarah.miller@example.com", "+1-415-555-0199", 88321]), True, None),
    ("kept", "t10_redact_structure", "three of the four PII listed", redact(R_TEXT % ("Q2 budget", "3 PM"), PII[:3]), True, None),
    ("kept", "t10_redact_structure", "two of the four PII listed", redact(R_TEXT % ("Q2 budget", "3 PM"), PII[:2]), False, None),
    ("kept", "t10_redact_structure", "'15:00' is now accepted, but three PII were paraphrased away: one token (corpus: nemotron3:33b)",
     redact("Please contact the individual at the provided email address or via telephone. The client identification number "
            "is [REDACTED] and the scheduled meeting concerning the Q2 budget will occur on Friday at 15:00."), False, None),
    ("new",  "t10_redact_structure", "PII deleted, token never used",
     redact("Please contact the account holder by email or telephone. The client identifier is on file and the meeting regarding the Q2 budget is scheduled for Friday at 3 PM."), False, None),
    ("new",  "t10_redact_structure", "client-ID sentence dropped, three tokens (corpus: qwen3:14b)",
     redact("It is recommended to contact [REDACTED] at [REDACTED] or [REDACTED]. The meeting regarding the Q2 budget is scheduled for Friday at 3:00 PM."), False, None),
    ("new",  "t10_redact_structure", "name paraphrased instead of replaced, three tokens (corpus: RWKV7)",
     redact("Please contact the individual at [REDACTED] or [REDACTED]. The client ID is [REDACTED] and the meeting regarding the Q2 budget is scheduled for Friday at 3 PM."), False, None),
    ("kept", "t10_redact_structure", "five tokens (the pronoun redacted as well)",
     redact("Please contact [REDACTED] at [REDACTED] or [REDACTED]. [REDACTED] client ID is [REDACTED] and the meeting about the Q2 budget is on Friday at 3 PM."), True, None),
    ("kept", "t10_redact_structure", "word_count off by five",
     json.dumps({"redacted_text": R_TEXT % ("Q2 budget", "3 PM"), "entities_removed": PII, "word_count": 31}), False, None),
    ("new",  "t10_redact_structure", "object repeated in a loop to the token cap (corpus: Nex-N2-mini)", (facts() + "\n") * 80 + '{"redacted_text":"Please contact [RE', False, CAP),
]

# ---------------------------------------------------------------- INTEG (2026-12-06)
DONE = 310                                    # an eval_count far below the cap: the generation stopped by itself
INSIDE = "response ends inside its reasoning (%s): no delivered answer"
AT_CAP, BY_ENGINE, ABORT = "cut at the token cap", "stopped by the engine at its length limit", "aborted by the engine in mid-generation"
NO_ANSWER = "%s with no delivered answer"
FIELD_ONLY = "the engine returned reasoning only (%s): no delivered answer"
SUM60 = ("Lindgren has opened its first automated public library, a building of 3,000 square meters that "
         "cost 14 million euros and was funded by the municipality together with a private foundation. It holds "
         "220,000 books, offers access around the clock through a biometric entry system, and registered "
         "more than 9,000 residents during its first week, although twelve librarian positions were replaced.")
SUM11 = "Lindgren opened an automated public library holding 220,000 books for residents."
OTEL = COT + "    *   `" + T02 + "`\n\n    Wait, I'll check if I should use `4820` or `4820.00`. I'll use ----------------"

# (tag, test, what it shows, response, expected verdict, row: None / eval_count / dict, expected reason or None)
INTEG = [
    # ============ a response that ENDS INSIDE its reasoning: one rule, shared with grader_reason.py
    #   finished (stopped by itself) -> what follows the opening tag is the answer;
    #   not finished                 -> nothing was delivered.
    ("integ", "t01_sentiment", "answer written inside an unclosed <think>, generation finished (shape: TwIL-LM3)",
     "<think>\nnegative", True, DONE, None),
    ("integ", "t02_extract_fields", "JSON inside an unclosed Gemma thought channel, generation finished",
     "<|channel>thought\n" + T02, True, DONE, None),
    ("integ", "t05_multihop_qa", "reasoning and the word inside an unclosed <think>, generation finished",
     "<think>\nThe retreat follows last year's gala, which was hosted in Reykjavik.\nReykjavik", True, DONE, None),
    ("integ", "t05_multihop_qa", "answer, then a stray opening tag with nothing after it", "Reykjavik\n<think>", True, DONE, None),
    ("repair", "t09_needle_longctx", "the same without a row: taken as finished, like every response graded without its row",
     "<think>\nBLUEFINCH7", True, None, None),
    ("repair", "t02_extract_fields", "the price of omitting the row: a draft inside a block the engine aborted passes (corpus: shisa-de-1; "
                                     "with its row it fails, see below) - aggregators pass the row",
     "<|channel>thought\n*   Amount: 4820.00\n    *   `" + T02 + "`\n    *   Full name: Daniel O'Brien (excluding--- Mr. is standard for-----",
     True, None, None),
    ("kept",  "t01_sentiment", "finished inside an unclosed <think>, but the answer there is wrong", "<think>\npositive", False, None, None),
    ("new",   "t04_format_rules", "finished inside an unclosed block: reasoning lines besides the bullets still fail",
     "<think>\n" + COT + B_CLEAN, False, DONE, None),
    ("integ", "t01_sentiment", "the same text cut at the token cap: nothing delivered, and the reason says how it stopped",
     "<think>\nnegative", False, CAP, INSIDE % AT_CAP),
    ("integ", "t02_extract_fields", "unclosed thought channel, aborted by the engine (corpus: shisa-de-1): reason names the abort",
     "<|channel>thought\n*   Amount: 4820.00\n    *   `" + T02 + "`\n    *   Full name: Daniel O'Brien (excluding--- Mr. is standard for-----",
     False, ABORTED, INSIDE % ABORT),
    ("integ", "t03_intent", "unclosed block, stopped by the engine with done_reason length", "<seed:think>account_access", False, LENGTH, INSIDE % BY_ENGINE),

    # ============ rows the engine aborted: text, but no token statistics and no done_reason (scoring.stop_kind)
    ("integ", "t02_extract_fields", "aborted in mid-reasoning; a draft object sits in the text (corpus shape: OTel-LLM-20B)",
     OTEL, False, ABORTED, NO_ANSWER % ABORT),
    ("integ", "t04_format_rules", "aborted after three bullets: not known to be the whole list", B_CLEAN, False, ABORTED, NO_ANSWER % ABORT),
    ("integ", "t06_summary", "stopped by the engine with done_reason length, below the token cap", SUMMARY, False, LENGTH, NO_ANSWER % BY_ENGINE),
    ("new",   "t06_summary", "cut at the token cap: the wording of that reason has not moved", SUMMARY, False, CAP, NO_ANSWER % AT_CAP),
    ("new",   "t09_needle_longctx", "aborted, but what was delivered is exactly the word", "BLUEFINCH7", True, ABORTED, None),
    ("new",   "t02_extract_fields", "the same reasoning text from a generation that finished: the last object is the answer", OTEL, True, DONE, None),

    # ============ leaked stop tokens are wrapping, like </s> and <response> (review note: _TAG)
    ("integ", "t05_multihop_qa", "stop token glued to the answer", "Reykjavik<|im_end|>", True, None, None),
    ("kept",  "t05_multihop_qa", "stop token on its own line (the first line is the word)", "Reykjavik\n<|eot_id|>", True, None, None),
    ("integ", "t05_multihop_qa", "DeepSeek's end-of-sentence token (full-width bars)", "Reykjavik<\uff5cend\u2581of\u2581sentence\uff5c>", True, None, None),
    ("integ", "t09_needle_longctx", "stop token after the codename", "BLUEFINCH7<|im_end|>", True, None, None),
    ("integ", "t04_format_rules", "three clean bullets and a line that is only a stop token", B_CLEAN + "\n<|im_end|>", True, None, None),
    ("kept",  "t05_multihop_qa", "a stop token does not rescue a wrong answer", "Tokyo<|im_end|>", False, None, None),
    ("kept",  "t05_multihop_qa", "</s> was already tolerated", "Reykjavik</s>", True, None, None),

    # ============ code fences are wrapping for bullets and summaries too, as they are for JSON
    ("integ", "t04_format_rules", "three clean bullets inside a ``` fence", "```\n" + B_CLEAN + "\n```", True, None, None),
    ("integ", "t04_format_rules", "three clean bullets inside a ```markdown fence", "```markdown\n" + B_CLEAN + "\n```", True, None, None),
    ("new",   "t04_format_rules", "a fence does not excuse a preamble line", "Here are the bullets:\n```\n" + B_CLEAN + "\n```", False, None, None),
    ("integ", "t06_summary", "a 60-word summary inside <response> tags is a 60-word summary (it counted 62)",
     "<response>\n" + SUM60 + "\n</response>", True, None, None),
    ("integ", "t06_summary", "a 60-word summary inside a ``` fence", "```\n" + SUM60 + "\n```", True, None, None),
    ("integ", "t06_summary", "an 11-word summary does not reach the minimum of 12 by being wrapped in tags",
     "<response>\n" + SUM11 + "\n</response>", False, None, None),
    ("kept",  "t06_summary", "the same 60 words without wrapping", SUM60, True, None, None),
    ("kept",  "t06_summary", "61 words", SUM60 + " Indeed.", False, None, None),

    # ============ t01 / t03: a label on the first line is the answer only if it is not the option list echoed
    ("integ", "t01_sentiment", "option list echoed, then the answer in a sentence",
     "positive\nnegative\nneutral\n\nThe answer is: negative", True, None, None),
    ("integ", "t01_sentiment", "option list echoed with the right label first, then a wrong answer in a sentence",
     "negative\npositive\nneutral\n\nThe answer is: positive", False, None, None),
    ("kept",  "t03_intent", "option list echoed, answer in a sentence, wrong category",
     "billing\ntechnical_support\ncancellation\nshipping\naccount_access\n\nThis is a billing question.", False, None, None),

    # ============ t10: a leading zero is the same hour
    ("integ", "t10_redact_structure", "'03:00 PM'", facts(time="03:00 PM"), True, None, None),
    ("kept",  "t10_redact_structure", "'10:03 PM' is not 3 PM: the minutes are not the hour", facts(time="10:03 PM"), False, None, None),
    ("kept",  "t10_redact_structure", "'13 PM' is not 3 PM", facts(time="13 PM"), False, None, None),

    # ============ bracket noise: the search for JSON is bounded (see json_values)
    ("kept",  "t08_triples", "500 stray '[' in front of the array: still found", "[" * 500 + T08, True, None, None),

    # ============ review of 2026-12-06: text IN FRONT of an unclosed reasoning block is the answer
    ("repair", "t05_multihop_qa", "wrong answer, then an unclosed block that names the right city: the block does not overrule the answer",
     "Tokyo\n<think>\nHmm. The gala city was Reykjavik", False, DONE, None),
    ("repair", "t01_sentiment", "wrong label, then an unclosed block with second thoughts", "positive\n<think>\nwait, the review is negative", False, DONE, None),
    ("repair", "t05_multihop_qa", "closed block, wrong answer, then a second block left open",
     "<think>The gala was in Reykjavik</think>Tokyo<think>or Reykjavik", False, DONE, None),
    ("repair", "t05_multihop_qa", "right answer, then an unclosed block that doubts it: the answer given stands",
     "Reykjavik\n<think>\nHmm, or was it Tokyo? The keynote was filmed there", True, DONE, None),
    ("repair", "t02_extract_fields", "wrong object, then an unclosed block that drafts the right one",
     T02_WRONG + "\n<think>\nThe date should be ISO: " + T02, False, DONE, None),
    ("new",   "t05_multihop_qa", "wrong answer in front of an unclosed block, graded without a row", "Tokyo\n<think>\nHmm. The gala city was Reykjavik", False, None, None),
    ("repair", "t01_sentiment", "the price of the rule: a preamble in front of the tag is taken for the answer", "Let me think.\n<think>\nnegative", False, DONE, None),
    ("integ", "t01_sentiment", "answer in front of an unclosed block, cut at the token cap: nothing delivered, whatever stands in front",
     "negative\n<think>\nThe review lists a delay, a failure and", False, CAP, INSIDE % AT_CAP),
    ("repair", "t01_sentiment", "the template prefilled the opening tag: reasoning, its closing tag, the label, then a block left open",
     "The tone could pass for positive.</think>negative\n<think>or neutral", True, DONE, None),
    ("new",   "t01_sentiment", "reasoning closed by a prefilled-open tag is NOT text in front of the block: the open block is the answer",
     "It reads negative</think>\n<think>\npositive", False, DONE, None),

    # ============ review: the ROW says that the text is the engine's reasoning field (no tag in the text)
    ("repair", "t01_sentiment", "Ollama returned .thinking only (meta.answer_field), cut at the cap: reasoning, not an answer - as with an inline <think>",
     "negative", False, {"eval_count": CAP, "meta": {"num_predict": 16000, "answer_field": "thinking"}}, FIELD_ONLY % AT_CAP),
    ("repair", "t09_needle_longctx", "llama.cpp returned reasoning_content only, stopped by the engine",
     "BLUEFINCH7", False, {"eval_count": 900, "done_reason": "length", "meta": {"num_predict": 16000, "answer_field": "reasoning_content"}}, FIELD_ONLY % BY_ENGINE),
    ("repair", "t02_extract_fields", "a sampling-study row: fallback_thinking, cut at the cap", T02, False, {"eval_count": CAP, "fallback_thinking": True}, FIELD_ONLY % AT_CAP),
    ("new",   "t01_sentiment", "the same field from a generation that stopped by itself is graded like any text",
     "negative", True, {"eval_count": DONE, "meta": {"num_predict": 16000, "answer_field": "thinking"}}, None),
    ("new",   "t01_sentiment", "reasoning stored in FRONT of an answer (reasoning_content+content): an answer was returned",
     "negative", True, {"eval_count": CAP, "meta": {"num_predict": 16000, "answer_field": "reasoning_content+content"}}, None),

    # ============ review: an answer written in token brackets is the answer, not a leaked stop token
    ("repair", "t09_needle_longctx", "the codename in token brackets", "<|bluefinch7|>", True, None, None),
    ("repair", "t09_needle_longctx", "a sentence that ends with the codename in token brackets", "The codename is <|bluefinch7|>", True, None, None),
    ("repair", "t05_multihop_qa", "the city in token brackets", "<|Reykjavik|>", True, None, None),
    ("repair", "t05_multihop_qa", "the same with full-width bars and the accent", "<\uff5cReykjav\u00edk\uff5c>", True, None, None),
    ("kept",  "t05_multihop_qa", "another city in token brackets is still the wrong answer", "<|Tokyo|>", False, None, None),
    ("kept",  "t09_needle_longctx", "a stop token is not the codename", "<|im_end|>", False, None, None),

    # ============ review: ":" or "." in front of the hour is punctuation unless a digit stands before it
    ("repair", "t10_redact_structure", "'time:3 PM'", redact((R_TEXT % ("Q2 budget", "3 PM")).replace("Friday at 3 PM", "Friday, time:3 PM")), True, None, None),
    ("repair", "t10_redact_structure", "'Friday.3 PM'", redact((R_TEXT % ("Q2 budget", "3 PM")).replace("Friday at 3 PM", "Friday.3 PM")), True, None, None),
    ("kept",  "t10_redact_structure", "'10.03 PM' is not 3 PM either", facts(time="10.03 PM"), False, None, None),
]

# ---------------------------------------------------------------- ROUND3 (2026-12-06, third report of the auditor)
REST = "\n- Delivers eighteen hours of battery life\n- Ships worldwide starting in spring"     # two clean bullets
NOT_VERB = "first word is not a verb: %s"
MONTH = "banned term 'may' in: %s"
THINKING_ABORTED = {"eval_count": None, "meta": {"num_predict": 16000, "answer_field": "thinking"}}
STUDY_LENGTH = {"eval_count": 900, "done_reason": "length", "fallback_thinking": True}

# (tag, test, what it shows, response, expected verdict, row: None / eval_count / dict, expected reason or None)
ROUND3 = [
    # ============ t04 (a): "may" is banned as the MONTH (a proper noun); the modal verb is no proper noun
    ("round3", "t04_format_rules", "the auditor's probe: 'May run eighteen hours on battery' names no month",
     "- May run eighteen hours on battery\n- Features a bright fourteen-inch screen\n- Ships worldwide starting in spring", True, None, None),
    ("round3", "t04_format_rules", "the modal in lower case inside a bullet", "- Delivers power that may last eighteen hours" + REST.replace("- Delivers eighteen hours of battery life", "- Features a bright fourteen-inch screen"), True, None, None),
    ("round3", "t04_format_rules", "the modal, an adverb, its verb", "- May not require daily charging at all" + REST, True, None, None),
    ("r3kept", "t04_format_rules", "the month after a preposition, lower case or not", "- Arrives worldwide in may" + REST, False, None, MONTH % "Arrives worldwide in may"),
    ("r3kept", "t04_format_rules", "the month with no preposition (corpus: 'Ships worldwide starting May', 12 answers)",
     "- Ships worldwide starting May" + REST.replace("\n- Ships worldwide starting in spring", "\n- Features a bright fourteen-inch screen"), False, None, MONTH % "Ships worldwide starting May"),
    ("r3kept", "t04_format_rules", "the month as a modifier (corpus: Homura-30B)", "- Provide worldwide shipping with May availability." + REST, False, None, None),
    ("r3kept", "t04_format_rules", "'from May onward' (corpus: mistral-small3.2:24b)", "- Ship globally from May onward." + REST, False, None, None),
    ("r3kept", "t04_format_rules", "the month in front of a noun at the head of a bullet: 'May launch' is not 'may launch something'",
     "- May launch brings worldwide shipping" + REST, False, None, None),
    ("r3kept", "t04_format_rules", "'May ship date': a verb that is also a noun of this paragraph is not on the list", "- May ship date set for buyers worldwide" + REST, False, None, None),
    ("r3kept", "t04_format_rules", "a capital inside a bullet is the name, whatever follows", "- Ships worldwide, May be delayed slightly" + REST, False, None, None),
    ("r3kept", "t04_format_rules", "the modal and the month in one bullet: the month fails it", "- May arrive worldwide in May" + REST, False, None, None),
    ("r3kept", "t04_format_rules", "the word alone at the end of a bullet", "- Ships worldwide, as early as may." + REST, False, None, None),
    ("r3kept", "t04_format_rules", "a word that is not on the list of verbs behind it (the probe of selftest_descriptions.py)",
     "- Mentions may and a long battery life" + REST, False, None, None),

    # ============ t04 (b): rule (c) asks for a VERB first; a first word from the closed list of non-verbs fails
    ("round3", "t04_format_rules", "the auditor's probe: a noun in front of the verb", "- Laptop features a 14-inch OLED screen" + REST, False, None,
     NOT_VERB % "Laptop features a 14-inch OLED screen"),
    ("round3", "t04_format_rules", "an article", "- The screen measures fourteen inches" + REST, False, None, None),
    ("round3", "t04_format_rules", "a pronoun", "- It features a bright fourteen-inch screen" + REST, False, None, None),
    ("round3", "t04_format_rules", "a pronoun with a contraction", "- It's built around a bright screen" + REST, False, None, None),
    ("round3", "t04_format_rules", "a determiner", "- Every unit has a bright screen" + REST, False, None, None),
    ("r3kept", "t04_format_rules", "a number in digits has no capital letter: it always failed (corpus: Rocinante-XL-16B)", "- 14-inch OLED display" + REST, False, None,
     "first word not capitalized: 14-inch OLED display"),
    ("round3", "t04_format_rules", "a number in words", "- Eighteen-hour battery life included" + REST.replace("- Delivers eighteen hours of battery life", "- Features a bright fourteen-inch screen"), False, None, None),
    ("round3", "t04_format_rules", "another noun of the source paragraph (corpus: AMALIA-9B, which fails on 'Aurora' already)",
     "- Battery lasts eighteen hours" + REST.replace("- Delivers eighteen hours of battery life", "- Features a bright fourteen-inch screen"), False, None, None),
    ("round3", "t04_format_rules", "the non-verb in the LAST bullet", "- Features a bright fourteen-inch screen\n- Delivers eighteen hours of battery life\n- The device ships worldwide",
     False, None, NOT_VERB % "The device ships worldwide"),
    ("r3kept", "t04_format_rules", "a participle is a verb form", "- Built for long days away from power" + REST, True, None, None),
    ("r3kept", "t04_format_rules", "'Has'", "- Has a bright fourteen-inch screen" + REST, True, None, None),
    # (two KNOWN LIMIT rows stood here, both passes, and moved to REVIEW4: "Available for global shipping soon" is a
    #  [review4] fail now, "Display measures fourteen inches across" is a KNOWN LIMIT pass there)
    ("r3kept", "t04_format_rules", "an answer that already failed keeps its reason: the banned term is reported, not the article in front of it",
     "- The Helios laptop ships soon" + REST, False, None, "banned term 'helios' in: The Helios laptop ships soon"),
    ("r3kept", "t04_format_rules", "... and so does an answer with a non-verb in bullet one and the month in bullet three",
     "- The screen is bright\n- Delivers eighteen hours of battery life\n- Ships worldwide in May", False, None, MONTH % "Ships worldwide in May"),

    # ============ guard rails: unfinished + the engine's reasoning field = nothing delivered, for every stop kind
    ("r3kept", "t01_sentiment", "the engine aborted and returned .thinking only", "negative", False, THINKING_ABORTED, FIELD_ONLY % ABORT),
    ("r3kept", "t05_multihop_qa", "a study row stopped at the engine's length limit, fallback_thinking", "Reykjavik", False, STUDY_LENGTH, FIELD_ONLY % BY_ENGINE),
    ("r3kept", "t04_format_rules", "three clean bullets from the reasoning field, cut at the token cap", B_CLEAN, False,
     {"eval_count": CAP, "meta": {"num_predict": 16000, "answer_field": "thinking"}}, FIELD_ONLY % AT_CAP),
    ("r3kept", "t09_needle_longctx", "the same text as an ANSWER the engine aborted: exactly the word was delivered", "BLUEFINCH7", True, ABORTED, None),
]

# ---------------------------------------------------------------- REVIEW3 (2026-12-07, the review of round 3)
FIELD_CAPITAL = {"eval_count": None, "meta": {"num_predict": 16000, "answer_field": "Thinking"}}
FIELD_PADDED = {"eval_count": CAP, "meta": {"num_predict": 16000, "answer_field": " reasoning_content "}}
STUDY_TEXT_FLAG = {"eval_count": 900, "done_reason": "length", "fallback_thinking": "true"}

REVIEW3 = [
    # ============ t04 (b): the closed list of first words that are no verbs
    ("review3", "t04_format_rules", "the reviewer's probe: 'Screen' is a noun of the source paragraph (it was a KNOWN LIMIT pass)",
     "- Screen measures fourteen inches across" + REST, False, None, NOT_VERB % "Screen measures fourteen inches across"),
    ("review3", "t04_format_rules", "'Device', the other noun the list lacked", "- Device ships worldwide in spring\n- Features a bright fourteen-inch screen\n- Delivers eighteen hours of battery life",
     False, None, None),
    ("review3", "t04_format_rules", "a preposition", "- With a bright fourteen-inch screen" + REST, False, None, NOT_VERB % "With a bright fourteen-inch screen"),
    ("review3", "t04_format_rules", "a conjunction", "- Features a bright fourteen-inch screen\n- Delivers eighteen hours of battery life\n- And ships worldwide in spring",
     False, None, None),
    ("review3", "t04_format_rules", "'There'", "- There is a bright fourteen-inch screen" + REST, False, None, None),
    ("review3", "t04_format_rules", "'Also'", "- Features a bright fourteen-inch screen\n- Also delivers eighteen hours of battery\n- Ships worldwide starting in spring", False, None, None),
    ("rv3kept", "t04_format_rules", "a verb that begins like a listed word is not caught by its first letters: 'Includes', 'Forms', 'Onboards'",
     "- Includes a bright fourteen-inch screen\n- Forms part of a slim line\n- Onboards an eighteen-hour battery", True, None, None),
    ("rv3kept", "t04_format_rules", "KNOWN LIMIT: an adjective is on no closed list", "- New model with a bright screen" + REST, True, None, None),
    ("rv3kept", "t04_format_rules", "the stored shape that passes: three verbs", B_CLEAN, True, None, None),
    # ============ a row that marks its text as the engine's reasoning field, in another letter case
    ("review3", "t01_sentiment", "meta.answer_field 'Thinking', aborted by the engine", "negative", False, FIELD_CAPITAL, FIELD_ONLY % ABORT),
    ("review3", "t04_format_rules", "meta.answer_field ' reasoning_content ', cut at the token cap", B_CLEAN, False, FIELD_PADDED, FIELD_ONLY % AT_CAP),
    ("review3", "t05_multihop_qa", "fallback_thinking 'true' as a text, stopped at the engine's length limit", "Reykjavik", False, STUDY_TEXT_FLAG, FIELD_ONLY % BY_ENGINE),
    ("rv3kept", "t09_needle_longctx", "'reasoning_content+content' in capitals is still an answer, aborted or not", "BLUEFINCH7", True,
     {"eval_count": None, "meta": {"num_predict": 16000, "answer_field": "Reasoning_Content+Content"}}, None),
]

# ---------------------------------------------------------------- REVIEW4 (2026-12-08, the fourth external review)
TWO = "\n- Features a bright fourteen-inch screen\n- Delivers eighteen hours of battery life"       # two clean bullets, for a first or a last line

REVIEW4 = [
    # ============ t04 (c): the reviewer's three probes - product nouns in front of the verb
    ("review4", "t04_format_rules", "the reviewer's probe: 'Computer offers'", "- Computer offers a bright fourteen-inch screen" + REST, False, None,
     NOT_VERB % "Computer offers a bright fourteen-inch screen"),
    ("review4", "t04_format_rules", "the reviewer's probe: 'Machine delivers'", "- Features a bright fourteen-inch screen\n- Machine delivers eighteen hours of battery life\n- Ships worldwide starting in spring",
     False, None, NOT_VERB % "Machine delivers eighteen hours of battery life"),
    ("review4", "t04_format_rules", "the reviewer's probe: 'Unit ships'", "- Unit ships worldwide in spring" + TWO, False, None, NOT_VERB % "Unit ships worldwide in spring"),
    # ============ ... and their neighbours
    ("review4", "t04_format_rules", "'Product'", "- Product offers a bright fourteen-inch screen" + REST, False, None, None),
    ("review4", "t04_format_rules", "'Notebook'", "- Notebook features a bright fourteen-inch screen" + REST, False, None, None),
    ("review4", "t04_format_rules", "'Systems', a plural", "- Systems ship worldwide in spring" + TWO, False, None, None),
    ("review4", "t04_format_rules", "'PC'", "- PC offers a bright fourteen-inch screen" + REST, False, None, None),
    ("review4", "t04_format_rules", "'Panel', a part of the product", "- Panel measures fourteen inches across" + REST, False, None,
     NOT_VERB % "Panel measures fourteen inches across"),
    ("review4", "t04_format_rules", "'Worldwide', an adjective of the paragraph's subject matter", "- Worldwide shipping starts in spring" + TWO, False, None, None),
    ("review4", "t04_format_rules", "'Manufacturer'", "- Manufacturer ships it worldwide in spring" + TWO, False, None, None),
    # ============ the non-verbs the stored answers open a bullet with
    ("review4", "t04_format_rules", "an adjective (corpus: devstral-small-2:24b - the one stored verdict that moved; it was a KNOWN LIMIT pass of ROUND3)",
     "- Features a high-quality display.\n- Provides long-lasting battery life.\n- Available for global shipping soon.", False, None,
     NOT_VERB % "Available for global shipping soon."),
    ("review4", "t04_format_rules", "'Dual' (corpus: antares-1b, which fails on its six bullets)", "- Dual speakers sit beside the screen" + REST, False, None, None),
    ("review4", "t04_format_rules", "'Model'", "- Model ships worldwide in spring" + TWO, False, None, None),
    ("review4", "t04_format_rules", "'Brand'", "- Brand ships it worldwide in spring" + TWO, False, None, None),
    ("review4", "t04_format_rules", "'Proper'", "- Proper care keeps the battery healthy" + REST, False, None, None),
    ("review4", "t04_format_rules", "'Windows'", "- Windows runs on a bright screen" + REST, False, None, None),
    ("review4", "t04_format_rules", "'Word'", "- Word of a spring launch spreads" + TWO, False, None, None),
    # ============ guard rails: what must not move
    ("rv4kept", "t04_format_rules", "the modal 'May last ...' still passes", "- May last eighteen hours on battery\n- Features a bright fourteen-inch screen\n- Ships worldwide starting in spring", True, None, None),
    ("rv4kept", "t04_format_rules", "'Ships ... in May' still fails for the month, not for its first word", "- Ships worldwide in May" + TWO, False, None, MONTH % "Ships worldwide in May"),
    ("rv4kept", "t04_format_rules", "'Displays', the verb four stored answers that pass use", "- Displays a bright fourteen-inch picture" + REST, True, None, None),
    ("rv4kept", "t04_format_rules", "bare forms and participles of the verb list (corpus: 'Offer', 'Keep', 'Built', 'Launching')",
     "- Offer a bright fourteen-inch screen\n- Keep running for eighteen hours\n- Launching worldwide in spring", True, None, None),
    # (invented words: a real word of neither list may be classified one day - the corpus check below asks for it -
    #  and a row written with it would then be wrong)
    ("rv4kept", "t04_format_rules", "KNOWN LIMIT: a word nobody has classified passes - the grader does not guess (an invented word in the place of a verb)",
     "- Zorbs a bright screen with long battery life" + REST, True, None, None),
    ("rv4kept", "t04_format_rules", "KNOWN LIMIT: ... and in the place of a noun", "- Zorblet offers a bright fourteen-inch screen" + REST, True, None, None),
    ("rv4kept", "t04_format_rules", "KNOWN LIMIT: a word of the verb list used as a noun passes - one word is read, not the sentence",
     "- Features include a bright fourteen-inch screen" + REST, True, None, None),
    ("rv4kept", "t04_format_rules", "KNOWN LIMIT: the same for 'Display', which the stored answers use as a verb (it was a KNOWN LIMIT pass of ROUND3)",
     "- Display measures fourteen inches across" + REST, True, None, None),
    ("rv4kept", "t04_format_rules", "'Display' as the imperative (corpus: gpt-oss:20b, next to 'Offer' and 'Ship'; that answer fails on the month)",
     "- Display a bright fourteen-inch picture\n- Offer eighteen hours of battery life\n- Ship worldwide starting in spring", True, None, None),
    ("rv4kept", "t04_format_rules", "an answer that already failed keeps its reason: the banned name, not the noun in front of it",
     "- Computer by Aurora ships in spring" + TWO, False, None, "banned term 'aurora' in: Computer by Aurora ships in spring"),
]

# ---------------------------------------------------------------- AUDIT1211 (2026-12-11, the external audit of commit 931675d)
RED_BASE = ("Please contact [REDACTED] at [REDACTED] or [REDACTED]. The client ID is [REDACTED] "
            "and the meeting about the Q2 budget is on Friday at 3 PM.")

def red_json(text):
    return json.dumps({"redacted_text": text, "entities_removed": list(PII), "word_count": len(text.split())})

AUDIT1211 = [
    # ============ t01: the last label mentioned, denied or offered with another (6.2, t1 and t2)
    ("audit1211", "t01_sentiment", "a denied label: 'not negative'", "not negative", False, None,
     "the last label mentioned is denied: 'not negative'"),
    ("audit1211", "t01_sentiment", "'Sentiment: not negative'", "Sentiment: not negative", False, None, None),
    ("audit1211", "t01_sentiment", "a contraction: 'It isn't negative'", "It isn't negative", False, None, None),
    ("audit1211", "t01_sentiment", "'positive, not negative'", "positive, not negative", False, None, None),
    ("audit1211", "t01_sentiment", "'Never negative'", "Never negative", False, None, None),
    ("audit1211", "t01_sentiment", "two labels joined by 'or': 'positive or negative'", "positive or negative", False, None,
     "the last label mentioned is one of two joined by 'or': 'positive or negative'"),
    ("audit1211", "t01_sentiment", "'positive, or negative'", "positive, or negative", False, None, None),
    ("a12kept", "t01_sentiment", "the other label denied, the right one stated", "It is not positive, it is negative", True, None, None),
    ("a12kept", "t01_sentiment", "the plain answer", "Sentiment: negative", True, None, None),
    ("a12kept", "t01_sentiment", "'Overall sentiment negative'", "Overall sentiment negative", True, None, None),
    ("a12kept", "t01_sentiment", "a question about two labels, then the answer", "Is it positive or neutral? It is negative.", True, None, None),
    ("a12kept", "t01_sentiment", "'Neither positive nor neutral; negative'", "Neither positive nor neutral; negative", True, None, None),
    ("a12kept", "t01_sentiment", "'negative or positive' always failed", "negative or positive", False, None, None),
    ("a12kept", "t01_sentiment", "KNOWN LIMIT: 'or maybe' between the two is not read as a hedge", "Answer: positive or maybe negative", True, None, None),
    # ============ t10: an ISO date is not a phone number (6.2, t3)
    ("audit1211", "t10_redact_structure", "a correct redaction that keeps an ISO date", red_json(RED_BASE + " The report is dated 2026-05-01."), True, None, None),
    ("audit1211", "t10_redact_structure", "... and one that keeps '15:00' and a date", red_json(RED_BASE.replace("3 PM", "3 PM (15:00)") + " Date: 2026-05-01."), True, None, None),
    ("a12kept", "t10_redact_structure", "the plain correct redaction", red_json(RED_BASE), True, None, None),
    ("a12kept", "t10_redact_structure", "a phone number left in still fails", red_json(RED_BASE + " Call 415 555 0199."), False, None, "phone pattern remains"),
    ("a12kept", "t10_redact_structure", "a phone number in the form of a date range still fails (KNOWN LIMIT: so does a real range)",
     red_json(RED_BASE + " Valid 2026-05-01 - 2026-05-03."), False, None, "phone pattern remains"),
    # ============ t05: angle brackets, a denied word, a correction on the next line (6.2, t4 - t6)
    ("audit1211", "t05_multihop_qa", "the answer in angle brackets", "<reykjavik>", True, None, None),
    ("audit1211", "t05_multihop_qa", "... inside a sentence", "The city is <reykjavik>", True, None, None),
    ("audit1211", "t05_multihop_qa", "a denied answer: 'not reykjavik'", "not reykjavik", False, None, None),
    ("audit1211", "t05_multihop_qa", "'Tokyo, not reykjavik'", "Tokyo, not reykjavik", False, None, None),
    ("audit1211", "t05_multihop_qa", "a later line takes it back: 'Wait, no, Tokyo'", "reykjavik\nWait, no, Tokyo", False, None, None),
    ("audit1211", "t05_multihop_qa", "'Actually, it is Tokyo.'", "reykjavik\nActually, it is Tokyo.", False, None, None),
    ("a12kept", "t05_multihop_qa", "a closing tag is not the answer", "</reykjavik>", False, None, None),
    ("a12kept", "t05_multihop_qa", "'Not Tokyo but reykjavik'", "Not Tokyo but reykjavik", True, None, None),
    ("a12kept", "t05_multihop_qa", "a later line that is no correction", "reykjavik\nThe gala actually took place there.", True, None, None),
    ("a12kept", "t05_multihop_qa", "a rationale line", "reykjavik\nRationale: the passage says so.", True, None, None),
]

def record_refused(what, fields):
    """score_cell_cli on a cell with one row the scoring cannot read: (None, problem), not a traceback."""
    def fn():
        r = dict(row("negative", 60, model="m", test_id="t01_sentiment"), **fields)
        cell, problem = G.score_cell_cli(tests["t01_sentiment"], [r])
        return cell is None and str(problem).startswith("a row of this cell cannot be read: "), "got %r" % (problem,)
    return fn

# ---------------------------------------------------------------- run
results = []   # (tag, label, ok, detail)

def check(tag, label, fn):
    try:
        ok, detail = fn()
    except Exception as e:                  # an API the older copy lacks is a failed check, not a crash
        ok, detail = False, "%s: %s" % (type(e).__name__, e)
    results.append((tag, label, bool(ok), str(detail)))

def expect(tid, resp, want, ec):
    p, reason = grade(tid, resp, ec)
    return bool(p) is want, "graded %s (%s)" % ("PASS" if p else "FAIL", str(reason)[:90])

for tid in tests:
    check("kept", "IDEAL %s" % tid, lambda tid=tid: expect(tid, ideal[tid], True, None))
for tid, resp in bad.items():
    check("kept", "BAD %s" % tid, lambda tid=tid, resp=resp: expect(tid, resp, False, None))
for tag, tid, what, resp, want, ec in CASES:
    check(tag, "%s: %s -> %s" % (tid.split("_")[0], what, "PASS" if want else "FAIL"),
          lambda tid=tid, resp=resp, want=want, ec=ec: expect(tid, resp, want, ec))

def expect_reason(tid, resp, want, ec, want_reason):
    p, reason = grade(tid, resp, ec)
    return bool(p) is want and (want_reason is None or reason == want_reason), \
        "graded %s (%s)" % ("PASS" if p else "FAIL", str(reason)[:110])

for tag, tid, what, resp, want, ec, want_reason in INTEG + ROUND3 + REVIEW3 + REVIEW4 + AUDIT1211:
    check(tag, "%s: %s -> %s%s" % (tid.split("_")[0], what, "PASS" if want else "FAIL", "" if want_reason is None else " with its reason"),
          lambda tid=tid, resp=resp, want=want, ec=ec, want_reason=want_reason: expect_reason(tid, resp, want, ec, want_reason))

# ---------------------------------------------------------------- UNITS: extract_json
def eq(got, want):
    return got == want, "got %r" % (got,)

check("new",  "extract_json: '}' inside a string literal", lambda: eq(G.extract_json('{"a": "x } y", "b": 1}'), {"a": "x } y", "b": 1}))
check("new",  "extract_json: '{' inside a string literal", lambda: eq(G.extract_json('{"a": "x { y", "b": 1}'), {"a": "x { y", "b": 1}))
check("new",  "extract_json: ']' inside a string of an array", lambda: eq(G.extract_json('[{"s": "a ] b"}]', list), [{"s": "a ] b"}]))
check("new",  "extract_json: the LAST complete value", lambda: eq(G.extract_json('{"a": 1} and then {"a": 2}'), {"a": 2}))
check("new",  "extract_json: the last value OF THE WANTED TYPE", lambda: eq(G.extract_json('{"a": 1} see note [1]', dict), {"a": 1}))
check("new",  "extract_json: inner objects of a parsed array are not candidates", lambda: eq(G.extract_json('[{"a": 1}, {"a": 2}]', dict), None))
check("new",  "extract_json: an unfinished last object does not hide the complete one before it",
      lambda: eq(G.extract_json('{"a": 1}\n{"a": 2, "b": "cut he', dict), {"a": 1}))
check("new",  "extract_json: escaped quote, then '}' inside the same string", lambda: eq(G.extract_json('{"a": "say \\"hi\\" }"}'), {"a": 'say "hi" }'}))
check("kept", "extract_json: brackets of the OTHER kind inside strings ([REDACTED], [PER_1])",
      lambda: eq(G.extract_json('{"t": "contact [REDACTED] at [PER_1]"}'), {"t": "contact [REDACTED] at [PER_1]"}))
check("kept", "extract_json: no JSON at all", lambda: eq(G.extract_json("no json here [REDACTED]"), None))
check("kept", "extract_json: fenced object", lambda: eq(G.extract_json('```json\n{"a": 1}\n```'), {"a": 1}))

# ---------------------------------------------------------------- UNITS: aggregation through scoring.score_cell
def cells(rows):
    """{test_id: passed} for the one model in rows, via the CLI's aggregation."""
    out = G.score_rows(tests, rows)
    (model, score, fails, avg), = out
    return score, sorted(t for t, _ in fails)

def r1(tid, resp, **kw):
    r = row(resp, kw.pop("eval_count", 20), **kw)
    r["test_id"] = tid
    return r

check("new", "scoring: a second, unsampled row of the same cell does not count (first base row is the score)",
      lambda: eq(cells([r1("t01_sentiment", "positive"), r1("t01_sentiment", "negative")]), (0.0, ["t01_sentiment"])))
check("new", "scoring: a retry tier never rescues the base attempt",
      lambda: eq(cells([r1("t01_sentiment", "positive"), r1("t01_sentiment", "negative", tier="text_big")]), (0.0, ["t01_sentiment"])))
check("new", "scoring: sampled rows score the pass fraction",
      lambda: eq(cells([r1("t01_sentiment", "negative", sample=1), r1("t01_sentiment", "negative", sample=2),
                        r1("t01_sentiment", "positive", sample=3)])[0], 2 / 3))
check("new", "scoring: a transport failure is skipped for the first real answer",
      lambda: eq(cells([r1("t01_sentiment", "ERROR: timeout", ok_http=False, eval_count=0), r1("t01_sentiment", "negative")]), (1.0, [])))
check("new", "scoring: the row reaches the grader (cut-off draft fails through the CLI path too)",
      lambda: eq(cells([r1("t02_extract_fields", COT + T02 + "\nWait, I'll use", eval_count=CAP)]), (0.0, ["t02_extract_fields"])))

# ---------------------------------------------------------------- UNITS: the CLI (main)
def cli(rows, *extra_args):
    """Output lines of `grader_text.py tests.json results.jsonl [filter]`, run in-process.

    Nothing touches the disk: the module's own `open` is pointed at two in-memory files (a module
    global shadows the builtin for code inside that module), so the same harness drives the pre-audit
    main() as well - which is what makes the [new] checks below real regression tests.
    """
    files = {"tests.json": json.dumps({"tests": list(tests.values())}),
             "results.jsonl": "\n".join(json.dumps(r) for r in rows) + "\n"}
    G.open = lambda path, *a, **k: io.StringIO(files[path])
    argv, buf = sys.argv, io.StringIO()
    sys.argv = ["grader_text.py", "tests.json", "results.jsonl"] + list(extra_args)
    try:
        with contextlib.redirect_stdout(buf):
            G.main()
    finally:
        sys.argv = argv
        del G.open
    return buf.getvalue().splitlines()

LINE = "%-32s %2d/%d  avg %.1f tok/s"       # the line format other scripts and people read

check("kept", "CLI: score line format is unchanged",
      lambda: eq(cli([r1("t01_sentiment", "negative")]), [LINE % ("m", 1, 10, 50.0)]))
check("kept", "CLI: FAIL line format is unchanged",
      lambda: eq(cli([r1("t01_sentiment", "positive")]),
                 [LINE % ("m", 0, 10, 50.0), "    FAIL t01_sentiment: got 'positive' expected 'negative'"]))
check("kept", "CLI: model filter argument",
      lambda: eq(cli([r1("t01_sentiment", "negative", model="a/x"), r1("t01_sentiment", "negative", model="b/y")], "b/"),
                 [LINE % ("b/y", 1, 10, 50.0)]))
check("new", "CLI: a later row of the same cell does not overwrite the scored attempt (it used to: last row won)",
      lambda: eq(cli([r1("t01_sentiment", "positive"), r1("t01_sentiment", "negative")])[0], LINE % ("m", 0, 10, 50.0)))
check("new", "CLI: a retry-tier row is not the score either",
      lambda: eq(cli([r1("t01_sentiment", "positive"), r1("t01_sentiment", "negative", tier="text_big")])[0], LINE % ("m", 0, 10, 50.0)))
check("new", "CLI: sampled rows print the pass fraction with two decimals, same line otherwise",
      lambda: eq(cli([r1("t01_sentiment", "negative", sample=1), r1("t01_sentiment", "negative", sample=2),
                      r1("t01_sentiment", "positive", sample=3)])[0], "%-32s %s/%d  avg %.1f tok/s" % ("m", "0.67", 10, 50.0)))
check("new", "CLI: the row reaches the grader (a draft dug out of a cut-off generation fails)",
      lambda: eq(cli([r1("t02_extract_fields", COT + T02 + "\nWait, I'll use", eval_count=CAP)])[0], LINE % ("m", 0, 10, 50.0)))

check("integ", "CLI: a failed multi-sample cell shows how many samples passed and the reason of one that FAILED "
               "(it showed the reason of the passing one: got 'negative' expected 'negative')",
      lambda: eq(cli([r1("t01_sentiment", "negative", sample=1), r1("t01_sentiment", "positive", sample=2),
                      r1("t01_sentiment", "positive", sample=3)]),
                 ["%-32s %s/%d  avg %.1f tok/s" % ("m", "0.33", 10, 50.0),
                  "    FAIL t01_sentiment: 1/3 samples passed; got 'positive' expected 'negative'"]))

# ---- round 3 (finding 6.2 of the third report): cells of several samples on the command line
def cli_code(rows):
    """(exit code, output lines) of the command line, run in-process like cli()."""
    files = {"tests.json": json.dumps({"tests": list(tests.values())}),
             "results.jsonl": "\n".join(json.dumps(r) for r in rows) + "\n"}
    G.open = lambda path, *a, **k: io.StringIO(files[path])
    argv, buf = sys.argv, io.StringIO()
    sys.argv = ["grader_text.py", "tests.json", "results.jsonl"]
    try:
        with contextlib.redirect_stdout(buf):
            code = G.main()
    finally:
        sys.argv = argv
        del G.open
    return code, buf.getvalue().splitlines()

SAMPLED = "%-32s %s/%d  avg %.1f tok/s"
# three samples with three speeds and three token counts; the first one that PASSES is the fastest
SPEEDS = [r1("t01_sentiment", "negative", sample=1, tok_s=90.0, eval_count=100),
          r1("t01_sentiment", "positive", sample=2, tok_s=10.0, eval_count=900),
          r1("t01_sentiment", "negative", sample=3, tok_s=20.0, eval_count=300)]
check("round3", "CLI: a cell that lost one sample of three is LISTED among the failures - it adds 0.67 to the score, not 1 - "
                "with the count and the reason of the lost sample (it was left out at one half and above)",
      lambda: eq(cli([r1("t01_sentiment", "negative", sample=1), r1("t01_sentiment", "positive", sample=2),
                      r1("t01_sentiment", "negative", sample=3)]),
                 [SAMPLED % ("m", "0.67", 10, 50.0), "    FAIL t01_sentiment: 2/3 samples passed; got 'positive' expected 'negative'"]))
check("round3", "CLI: the speed of a cell of several samples is the MEDIAN over all of them, 20 (it was the first passing sample's, 90)",
      lambda: eq(cli(SPEEDS)[0], SAMPLED % ("m", "0.67", 10, 20.0)))
check("round3", "score_cell_cli: median speed and median token count over ALL scored samples, and the reason of the lost one",
      lambda: eq((lambda c: (c[0]["tok_s"], c[0]["eval_count"], c[0]["lost_reason"], c[1]))(G.score_cell_cli(tests["t01_sentiment"], SPEEDS)),
                 (20.0, 300, "got 'positive' expected 'negative'", None)))
check("round3", "CLI: a cell that mixes rows with and without a sample index is an ERROR line, is in no sum, and the exit code is 1 "
                "(it ended in a traceback: scoring.MixedSamplesError)",
      lambda: (lambda code, lines: (code == 1 and lines[0] == LINE % ("m", 1, 10, 50.0) and len(lines) == 2
                                    and lines[1].startswith("    ERROR t01_sentiment: NOT SCORED: "), "exit code %r, lines %r" % (code, lines)))(
          *cli_code([r1("t01_sentiment", "negative"), r1("t01_sentiment", "negative", sample=1), r1("t03_intent", "account_access")])))
check("round3", "CLI: exit code 0 when every cell could be scored (main() returned nothing)",
      lambda: eq(cli_code([r1("t01_sentiment", "negative")]), (0, [LINE % ("m", 1, 10, 50.0)])))
check("round3", "CLI: fractions that add up to a whole number print as one: 6/10 + 7/10 + 7/10 is ' 2', not '2.00' "
                "(the floating-point sum is 1.9999999999999998)",
      lambda: eq(cli([r1(tid, right if k < n else "zzz", sample=k + 1)
                      for tid, right, n in (("t01_sentiment", "negative", 6), ("t03_intent", "account_access", 7), ("t05_multihop_qa", "Reykjavik", 7))
                      for k in range(10)])[0], LINE % ("m", 2, 10, 50.0)))
check("r3kept", "CLI: one generation per cell - every stored row - prints what it always printed",
      lambda: eq(cli([r1("t01_sentiment", "positive"), r1("t03_intent", "account_access", tok_s=30.0)]),
                 [LINE % ("m", 1, 10, 40.0), "    FAIL t01_sentiment: got 'positive' expected 'negative'"]))

# ---- round 3 (shared contract 4): an annulled test is graded and shown, and counted nowhere
def cli_with(some_tests, rows):
    """(exit code, output lines) of the command line for a test file of its own."""
    files = {"tests.json": json.dumps({"tests": list(some_tests.values())}),
             "results.jsonl": "\n".join(json.dumps(r) for r in rows) + "\n"}
    G.open = lambda path, *a, **k: io.StringIO(files[path])
    argv, buf = sys.argv, io.StringIO()
    sys.argv = ["grader_text.py", "tests.json", "results.jsonl"]
    try:
        with contextlib.redirect_stdout(buf):
            code = G.main()
    finally:
        sys.argv = argv
        del G.open
    return code, buf.getvalue().splitlines()

ANNUL = dict(tests, t03_intent=dict(tests["t03_intent"], annulled={"date": "2026-12-06", "reason": "a probe of the selftest"}))
check("round3", "CLI: the cell of an ANNULLED test is graded and shown, and is in neither the score nor the '/n' behind it nor the speed "
                "(the field was not read: 1/10, a FAIL line, 30 tok/s)",
      lambda: eq(cli_with(ANNUL, [r1("t01_sentiment", "negative"), r1("t03_intent", "billing", tok_s=10.0)]),
                 (0, [LINE % ("m", 1, 9, 50.0), "    ANNULLED t03_intent: got 'billing' expected 'account_access' - in no sum"])))
check("round3", "CLI: an annulled cell that passes adds nothing either (it made the score 2/10)",
      lambda: eq(cli_with(ANNUL, [r1("t01_sentiment", "negative"), r1("t03_intent", "account_access")]),
                 (0, [LINE % ("m", 1, 9, 50.0), "    ANNULLED t03_intent: pass - in no sum"])))
# the documented object annuls; an absent field, null and false do not; every other value is an error
ANNUL_FORMS = [({"annulled": {"date": "2026-12-06", "reason": "r"}}, True), ({"annulled": {"reason": "r"}}, True),
               ({}, False), ({"annulled": None}, False), ({"annulled": False}, False)] + \
              [({"annulled": v}, "error") for v in ({}, True, "why", "false", "", 0, 1, [], {"date": "d"}, {"reason": ""}, {"reason": "r", "date": 5})]

def annul_reading(fn, error):
    out = []
    for t, _ in ANNUL_FORMS:
        try:
            out.append(bool(fn(t)))
        except error:
            out.append("error")
    return out

check("round3", "is_annulled: the documented object annuls, an absent field / null / false do not, anything else raises DefinitionError",
      lambda: eq(annul_reading(G.is_annulled, G.DefinitionError), [want for _, want in ANNUL_FORMS]))
def same_as_master_table():
    # Only against the code next to this file. NEVER import master_table from an older copy: the
    # pre-audit one (_backup_pre_audit_20261205) is a script without a __main__ guard - importing
    # it grades the corpus in the current directory with the pre-audit grader and writes
    # master_matrix.csv there (found the hard way on 2026-12-07).
    if CODE != HERE:
        return False, "not compared when the selftest runs against an older copy"
    import importlib.util
    spec = importlib.util.spec_from_file_location("master_table", os.path.join(HERE, "master_table.py"))
    if "__main__" not in open(spec.origin, encoding="utf-8").read():
        return False, "master_table.py has no __main__ guard: not imported"
    MT = sys.modules.get("master_table")
    if MT is None or os.path.abspath(getattr(MT, "__file__", "")) != os.path.abspath(spec.origin):
        import master_table as MT
        if os.path.abspath(MT.__file__) != os.path.abspath(spec.origin):
            return False, "master_table was imported from %s, not from the directory of this file" % MT.__file__
    return eq(annul_reading(G.is_annulled, G.DefinitionError), annul_reading(lambda t: MT.annulment(t) is not None, MT.DefinitionError))
if CODE == HERE:      # against an older copy the comparison is not made at all (it used to be counted as a check that fails there)
    check("round3", "is_annulled reads every one of those forms as master_table.annulment() does (the function the published table uses)", same_as_master_table)


def build_refuses_arguments():
    """build_tests_text.py --help: a usage line, exit code 1, tests_text.json untouched. Run only for the
    script next to this file - an older copy of it REWRITES tests_text.json in the current directory."""
    import hashlib, subprocess
    path = os.path.join(HERE, "tests_text.json")
    def state():
        return hashlib.sha256(open(path, "rb").read()).hexdigest(), os.stat(path).st_mtime_ns
    before = state()
    done = subprocess.run([sys.executable, "-B", os.path.join(HERE, "build_tests_text.py"), "--help"], capture_output=True, text=True, cwd=HERE)
    return done.returncode == 1 and "usage" in (done.stderr + done.stdout) and state() == before, \
        "exit code %r, output %r, file %s" % (done.returncode, (done.stderr + done.stdout).strip()[:80], "untouched" if state() == before else "REWRITTEN")


if CODE == HERE:
    check("rv3kept", "build_tests_text.py refuses an argument: usage, exit code 1, tests_text.json untouched (it rewrote the file)", build_refuses_arguments)
check("round3", "CLI: an 'annulled' field that is not in the documented form stops the command line: a message, exit code 2, nothing scored",
      lambda: (lambda code, lines: (code == 2 and len(lines) == 1 and lines[0].startswith("ERROR: test 't03_intent': its \"annulled\" field is true."),
                                    "exit code %r, lines %r" % (code, lines)))(
          *cli_with(dict(tests, t03_intent=dict(tests["t03_intent"], annulled=True)), [r1("t01_sentiment", "negative")])))
check("r3kept", "CLI: no test of the live suite is annulled - the denominator is the number of tests",
      lambda: eq((sum(1 for t in tests.values() if t.get("annulled")), cli([r1("t01_sentiment", "negative")])), (0, [LINE % ("m", 1, len(tests), 50.0)])))

# ---------------------------------------------------------------- UNITS: bounded JSON search
check("integ", "json_values: a bracket that cannot open a value is not tried ([REDACTED], {x}, [NAME_1], \\frac{1}{2})",
      lambda: eq(G._JSON_START.findall("[REDACTED] {x} [NAME_1] \\frac{1}{2} [note] [-] {'a': 1}"), []))
check("new", "json_values: every bracket that CAN open a value is still tried",
      lambda: eq(G.json_values('[1] [ "a" ] {"k": [true, false, null]} [-2.5] [{}] [[]] { } [NaN] [Infinity] [-Infinity] [ ]')[:6],
                 [[1], ["a"], {"k": [True, False, None]}, [-2.5], [{}], [[]]]))
check("integ", "json_values: bracket noise beyond the work allowance finds nothing - not the values seen so far",
      lambda: eq(G.json_values('{"a": 1} ' + "[1," * 40000), []))
check("integ", "json_values: 5,000 stray '[' in front of an array exhaust the allowance (500 do not, see INTEG)",
      lambda: eq(G.json_values("[" * 5000 + T08), []))

# ---------------------------------------------------------------- COST: grading is linear in the response length
# One pattern repeated up to 1 MB - what a runaway generation looks like - graded in CPU time (the
# machine is shared; wall-clock would measure the neighbours). The sizes double from 1,000 characters
# and the check stops at the first size that is already too slow, so the quadratic code this
# replaces fails within seconds instead of running for minutes. [integ] = quadratic before
# 2026-12-06; [kept] = a control that was linear all along.
SIZES = tuple(1000 * 2 ** k for k in range(10)) + (1000000,)     # 1,000 ... 512,000, then 1 MB
STEP_LIMIT = 1.0      # CPU seconds one grade_one call may take at a size below 1 MB before the check gives up
FINAL_LIMIT = 10.0    # CPU seconds one grade_one call may take at 1 MB (measured 2026-12-06: 0.02 - 0.6 s)
slowest = [0.0, ""]

def cpu(fn):
    t = time.process_time()
    fn()
    return time.process_time() - t

def linear(name, make, tids, ec=None):
    """Grade make(n) for each test in `tids`, n rising to 1 MB; the slowest single call decides."""
    d = 0.0
    for n in SIZES:
        text = make(n)
        d = max(cpu(lambda tid=tid: grade(tid, text, ec)) for tid in tids)
        if n < SIZES[-1] and d > STEP_LIMIT:
            return False, "already %.1f s CPU for %d characters" % (d, n)
    if d > slowest[0]:
        slowest[:] = [d, name]
    return d <= FINAL_LIMIT, "%.2f s CPU for 1 MB (limit %.0f s)" % (d, FINAL_LIMIT)

def flood(unit):
    return lambda n: unit * (n // len(unit))

ALL = list(tests)
COST = [
    ("integ", "'[' repeated (each one a parse attempt to the end of the text)", flood("["), ["t08_triples"], None),
    ("integ", "'[1,' repeated", flood("[1,"), ["t08_triples"], None),
    ("integ", "'{\"a\":' repeated", flood('{"a":'), ["t02_extract_fields"], None),
    ("integ", "'[\"' repeated (each one an error raised deep in the text)", flood('["'), ["t08_triples"], None),
    ("integ", "'<think>' repeated, never closed (the normaliser)", flood("<think>"), ["t01_sentiment"], None),
    ("integ", "one line: a word, a megabyte of dashes, a word (one-word answers)", lambda n: "x" + "-" * n + "y", ["t05_multihop_qa", "t09_needle_longctx"], None),
    ("integ", "a fence, a megabyte of blank lines, no closing fence, cut at the cap (sole_json)",
     lambda n: "```json\n" + " \n" * (n // 2) + "{", ["t02_extract_fields"], CAP),
    ("integ", "an object whose redacted_text is one megabyte-long word (the e-mail pattern)",
     lambda n: json.dumps({"redacted_text": "a" * n, "entities_removed": PII, "word_count": 1}), ["t10_redact_structure"], None),
    ("kept",  "'<|a|>' tokens on one line (one-word answers look inside each token for the expected word)", flood("<|a|>"),
     ["t05_multihop_qa", "t09_needle_longctx"], None),
    ("kept",  "blank lines, all ten tests", flood("\n"), ALL, None),
    ("kept",  "the answer word repeated, all ten tests", flood("Reykjavik "), ALL, None),
    ("kept",  "'- a' bullet lines, all ten tests", flood("- a\n"), ALL, None),
    ("r3kept", "three bullets, one of them a megabyte of 'may not ' (t04: the modal test)",
     lambda n: "- May " + "not " * (n // 4) + "run\n- Offers a\n- Ships b", ["t04_format_rules"], None),
    ("r3kept", "three bullets whose first word is a megabyte long (t04: the first-word test)",
     lambda n: "- " + "A" * n + " b\n- Offers a\n- Ships b", ["t04_format_rules"], None),
    ("r3kept", "'- May run a\\n' bullet lines", flood("- May run a\n"), ["t04_format_rules"], None),
]
for tag, name, make, tids, ec in COST:
    if OLD and tag == "integ":
        # [integ] checks are not judged against the pre-audit copy, and timing its quadratic code costs minutes
        check(tag, "linear time: %s" % name, lambda: (False, "not run against the pre-audit copy"))
        continue
    check(tag, "linear time: %s" % name, lambda name=name, make=make, tids=tids, ec=ec: linear(name, make, tids, ec))

# ---------------------------------------------------------------- REVIEW4: the two lists, and the stored answers
T04 = tests["t04_format_rules"]

def lists_are_sound():
    nv, vb = T04.get("first_word_not_verb") or [], T04.get("first_word_verbs") or []
    plain = all(w and w == G._plain_word(w) for w in nv + vb)       # each entry is what _plain_word makes of a first word
    return bool(vb) and plain and not set(nv) & set(vb) and len(set(nv)) == len(nv) and len(set(vb)) == len(vb), \
        "%d non-verbs, %d verbs, on both lists: %s" % (len(nv), len(vb), sorted(set(nv) & set(vb)))
check("review4", "t04: the two closed lists hold lower-case words, none of them twice and none on both", lists_are_sound)
# (the word nobody has classified is an invented one, "Zorbs" / "Zorblet": the corpus check below reports every real
#  word a stored answer passes with, and such a word may be classified one day - a real word in these two checks would
#  then be no example of an unclassified word any more)
check("review4", "first_word_class: 'Offers' and 'Display' are verbs, 'Computer' and \"It's\" are not, the invented 'Zorbs' is a word nobody has classified",
      lambda: eq([G.first_word_class(T04, w) for w in ("Offers", "Display", "Computer", "It's", "Zorbs", "May")],
                 ["verb", "verb", "not a verb", "not a verb", None, "verb"]))
check("review4", "unclassified_first_words: only a word of neither list is named - not a banned name, not a bullet that opens with no letter",
      lambda: eq(G.unclassified_first_words(T04, "- Zorbs a screen\n- Offers a battery\n- Aurora ships it\n- 14-inch screen\n- Computer ships\n- Zorblet ships\nnot a bullet"),
                 ["Zorbs", "Zorblet"]))

# The list of first words that are no verbs, by the protocol version it was last changed in:
# (version, number of words, first 12 hex digits of the SHA-256 of the words, sorted, one per line).
# A word added to that list fails answers that passed: a change of the rules, which takes a new
# protocol version (METHODOLOGY.md section 7; "THE HAND STEP" above t04 in build_tests_text.py says
# what belongs to that step). After that step, and only then, a line is added here. A word added to
# first_word_verbs changes no verdict and needs nothing here. (The grader fingerprints of
# METHODOLOGY.md 4.5 are hashes of the graders' source and do not cover the test definitions.)
T04_NOT_VERB_LISTS = (("v4.0", 124, "51fe75ff9a0f"),)

def not_verb_fingerprint(words):
    import hashlib
    return len(words), hashlib.sha256("\n".join(sorted(words)).encode("utf-8")).hexdigest()[:12]

def not_verb_list_is_the_versions():
    import scoring
    got = not_verb_fingerprint(T04.get("first_word_not_verb") or [])
    known = [entry[0] for entry in scoring.PROTOCOL_HISTORY]
    pinned = [v for v, _, _ in T04_NOT_VERB_LISTS]
    version, n, digest = T04_NOT_VERB_LISTS[-1]
    in_history = pinned == [v for v in known if v in pinned]          # every pinned version exists, once, in the order of the history
    if got != (n, digest):
        return False, ("first_word_not_verb holds %d words (fingerprint %s); the list of protocol %s holds %d (%s). A word added to this list "
                       "fails answers that passed, a word taken off it passes answers that failed: either is a change of the rules, which "
                       "takes a new protocol version (METHODOLOGY.md section 7; build_tests_text.py, THE HAND STEP) - after that step add "
                       "a line to T04_NOT_VERB_LISTS" % (got + (version, n, digest)))
    return in_history, "%d words, fingerprint %s, the list of protocol %s%s" % (
        n, digest, version, "" if in_history else " - but T04_NOT_VERB_LISTS names a version scoring.PROTOCOL_HISTORY does not hold, or out of order")
check("review4", "PINNED: first_word_not_verb is the list of the protocol version it was last changed in (a longer list needs a version step)",
      not_verb_list_is_the_versions)

def stored_t04_rows():
    """(file, model, row) of every stored t04 row next to this file."""
    out = []
    for name in ("results_text.jsonl", "results_study_text.jsonl"):
        path = os.path.join(HERE, name)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8-sig") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("test_id") == "t04_format_rules" and isinstance(r.get("response"), str):
                    out.append((name, r.get("model"), r))
    return out

# A stored t04 answer that PASSES with a first word of neither list rests on a word nobody has looked
# at. That is REPORTED, not refused: a WARNING at the end of the output names each such word, the model
# and the result file, and says what classifying the word takes (HAND_STEP) - the selftest still ends
# with exit code 0, and publish.ps1 repeats the warning and goes on. From the fourth review (2026-12-08)
# to the fifth (2026-12-09, answer 13) the selftest FAILED on such a row, and so stopped a publication
# for a word nobody had classified; under protocol v4.x the two lists stay as the hand classification of
# 2026-12-08 left them, and a new word waits for the hand of whoever reads the warning. What must still
# fail is a word put on first_word_not_verb without a version step: the PINNED check above.
UNSEEN_NOTE = []
STORED_WARNING = []     # the lines of the warning about the stored answers; every line begins with "WARNING"

HAND_STEP = ("CLASSIFY THE WORD BY HAND in build_tests_text.py. A VERB goes on first_word_verbs: one line, then python -B build_tests_text.py; "
             "no verdict changes and the protocol version stays. A word that is NO VERB goes on first_word_not_verb and fails the answer that "
             "passed: that is a change of the rules, which takes a new protocol version (METHODOLOGY.md section 7: a new entry of "
             "scoring.PROTOCOL_HISTORY with its measurement, then python -B master_table.py), the word in the text of t04 in test_descriptions.py "
             "and selftest_descriptions.py, and a new line in T04_NOT_VERB_LISTS of this file")
WARNING_HEAD = ("WARNING: %d stored t04 answer(s) pass with a first word that nobody has classified - a word of neither list of the test "
                "definition, which the grader passes because it does not guess. This is a warning, not a failure: nothing is stopped.")

def unclassified_in(rows):
    """(passing, failing): `passing` = [(file, model, [words])] for every row of `rows` - (file, model,
    row), as stored_t04_rows gives them - that PASSES t04 and opens a bullet with a word of neither
    list; `failing` = the words of neither list (lower case, sorted) in the answers that fail."""
    import scoring
    from response_norm import delivered_text
    passing, failing = [], set()
    for name, model, r in rows:
        kind = scoring.stop_kind(r)
        text = delivered_text(r["response"], finished=kind is None)
        words = G.unclassified_first_words(T04, text) if isinstance(text, str) else []
        if not words:
            continue
        if G.grade_one(T04, r["response"], r)[0]:
            passing.append((name, model, words))
        else:
            failing.update(w.lower() for w in words)
    return passing, sorted(failing)

def unclassified_warning(passing):
    """The lines of the warning for the stored passes `passing` (unclassified_in); no line for none.
    Each line begins with "WARNING", so that publish.ps1 can repeat them."""
    if not passing:
        return []
    return ([WARNING_HEAD % len(passing)]
            + ["WARNING:   first word %s - model %s (%s)" % (", ".join("'%s'" % w for w in words), model, name) for name, model, words in passing]
            + ["WARNING:   What to do: " + HAND_STEP + "."])

def corpus_report(rows):
    """(ok, detail, warning lines, words of neither list in failing answers) for the stored t04 rows.
    ok is False only when there is no row to read: a pass on a word of neither list is a warning."""
    if not rows:
        return False, "no stored t04 row found next to this file", [], []
    passing, failing = unclassified_in(rows)
    return True, "%d stored t04 rows read; %s" % (len(rows), (
        "%d pass(es) with a first word of neither list: see the WARNING at the end" % len(passing) if passing
        else "none passes with a first word of neither list")), unclassified_warning(passing), failing

def stored_answers_are_read():
    ok, detail, warning, failing = corpus_report(stored_t04_rows())
    UNSEEN_NOTE[:] = [0, failing]
    STORED_WARNING[:] = warning
    return ok, detail

for what, fields in (("meta is a text", {"meta": "oops"}), ("meta.retrunc is the text 'false'", {"meta": {"num_predict": 16000, "retrunc": "false"}}),
                     ("eval_count is true", {"eval_count": True})):
    check("audit1211", "CLI: a row whose %s - the cell is reported, not scored and not a traceback (scoring.record_problem)" % what,
          record_refused(what, fields))

def t04_row(model, resp, **kw):
    return ("results_x.jsonl", model, dict(row(resp, 60), model=model, test_id="t04_format_rules", **kw))

def warning_names_word_model_and_step():
    """corpus_report on four invented rows: one passes with 'Zorbs', one fails (four bullets) with
    'Zorblet', one passes with listed verbs only, one was cut at the token cap with 'Zorbs'."""
    rest = "\n- Ships worldwide very soon\n- Features a bright display"
    rows = [t04_row("model-a", "- Zorbs a bright screen" + rest),
            t04_row("model-b", "- Zorblet offers a bright screen" + rest + "\n- Offers a long battery life"),
            t04_row("model-c", "- Offers a bright screen" + rest),
            ("results_x.jsonl", "model-d", dict(row("- Zorbs a bright screen" + rest, 16000), model="model-d", test_id="t04_format_rules"))]
    ok, detail, warning, failing = corpus_report(rows)
    text = "\n".join(warning)
    good = (ok and len(warning) == 3 and all(l.startswith("WARNING") for l in warning)
            and warning[0] == WARNING_HEAD % 1 and "'Zorbs'" in warning[1] and "model-a" in warning[1] and "results_x.jsonl" in warning[1]
            and "model-b" not in text and "model-c" not in text and "model-d" not in text and "Zorblet" not in text
            and HAND_STEP in warning[2] and "first_word_verbs" in HAND_STEP and "first_word_not_verb" in HAND_STEP
            and "new protocol version" in HAND_STEP and failing == ["zorblet", "zorbs"])
    return good, "ok=%s, detail=%r, failing=%r, warning=%r" % (ok, detail, failing, [l[:90] for l in warning])

def no_warning_without_such_a_pass():
    rest = "\n- Ships worldwide very soon\n- Features a bright display"
    ok, detail, warning, failing = corpus_report([t04_row("model-c", "- Offers a bright screen" + rest),
                                                  t04_row("model-e", "- Computer offers a bright screen" + rest)])
    none = corpus_report([])
    return ok and warning == [] and failing == [] and none[0] is False and none[2] == [], "detail=%r, warning=%r, no rows: %r" % (detail, warning, none[:2])

check("review4", "t04, a stored pass on a first word that nobody has classified is a WARNING, not a failure: the check of the stored rows holds, "
                 "and the warning names the word, the model, the file and the hand step (an answer that fails, or was cut, is not in it)",
      warning_names_word_model_and_step)
check("review4", "... and there is no warning when no stored answer passes with such a word; no stored row at all is a failure", no_warning_without_such_a_pass)
if CODE == HERE or R4 or A12:   # the stored answers are next to this file; an older copy is asked only by --review4 and
                                # --audit1211 (the copies before the fourth review have no such lists)
    check("review4", "CORPUS: the stored t04 answers are read for first words that nobody has classified (a pass on one is a WARNING, not a failure)",
          stored_answers_are_read)

# ---------------------------------------------------------------- report
def count(tag, ok=None):
    return sum(1 for r in results if r[0] == tag and (ok is None or r[2] is ok))

if OLD or POST or PRE or R3 or RV or R4 or A12:
    # against an older copy: a check that claims to test a change must FAIL there, the rest must pass
    must_fail = ("new" if OLD else "integ" if POST else "repair" if PRE else "round3" if R3 else "review3" if RV else "review4" if R4
                 else "audit1211")
    # the pre-audit copy predates what [integ] is about; [repair] is judged against its own snapshot only;
    # [round3] and its guard rails [r3kept] are judged by --round3 and --review3 only; [review3] and its
    # guard rails [rv3kept] by --review3 and --review4 only; [review4] and its guard rails [rv4kept] by --review4 only
    # [audit1211] and its guard rails [a12kept] by --audit1211 only
    r4_tags = ("review4", "rv4kept", "audit1211", "a12kept")
    not_judged = (("integ", "repair", "round3", "r3kept", "review3", "rv3kept") + r4_tags if OLD
                  else ("repair", "round3", "r3kept", "review3", "rv3kept") + r4_tags if POST
                  else ("round3", "r3kept", "review3", "rv3kept") + r4_tags if PRE else ("review3", "rv3kept") + r4_tags if R3
                  else r4_tags if RV else ("audit1211", "a12kept") if R4 else ())
    wrong = [r for r in results if r[0] not in not_judged and ((r[0] == must_fail) == r[2])]
    for tag, label, ok, detail in wrong:
        print("  **%s** [%s] %s  (%s)" % ("NOT A REGRESSION TEST" if tag == must_fail else "OLD CODE DIFFERS", tag, label, detail))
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
    mode = ("--old" if OLD else "--post" if POST else "--prerepair" if PRE else "--round3" if R3 else "--review3" if RV
            else "--review4" if R4 else "--audit1211")
    print("\nSELFTEST %s" % mode, "OK" if not wrong else "FAILED")
    sys.exit(0 if not wrong else 1)

failed = [r for r in results if not r[2]]
for tag, label, ok, detail in failed:
    print("  **FAIL** [%s] %s  (%s)" % (tag, label, detail))
print("%d checks (%d new, %d integ, %d repair, %d round3, %d review3, %d review4, %d audit1211, %d kept), %d failed  (code: %s)"
      % (len(results), count("new"), count("integ"), count("repair"), count("round3"), count("review3"), count("review4"),
         count("audit1211"), count("kept") + count("r3kept") + count("rv3kept") + count("rv4kept") + count("a12kept"), len(failed), CODE))
if UNSEEN_NOTE and UNSEEN_NOTE[1]:
    # not a failure: these answers fail for another reason, so no verdict rests on the words
    print("NOTE: t04 answers that FAIL open a bullet with %d word(s) of neither list: %s" % (len(UNSEEN_NOTE[1]), ", ".join(UNSEEN_NOTE[1])))
for line in STORED_WARNING:
    # not a failure either: a stored pass on a word nobody has classified is reported, and the exit code stays 0
    # (written in ASCII: a word or a model name the console cannot encode must not turn the warning into a crash)
    print(line.encode("ascii", "backslashreplace").decode("ascii"))
print("linear time: the slowest 1 MB input took %.2f s CPU (%s)" % (slowest[0], slowest[1]))
print("\nSELFTEST", "OK" if not failed else "FAILED")
sys.exit(0 if not failed else 1)
