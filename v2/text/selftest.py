# -*- coding: utf-8 -*-
"""Self-test of the TEXT suite of Benchmark v2.0. Exit code 0 only if every check holds.

    python selftest.py                 both instance sets that are on disk: tests_public.json and tests.json
    python selftest.py --set public    the public demonstration set only (tests_public.json, ref_public/)
    python selftest.py --set live      the live set only (tests.json, ref/)
    python selftest.py --quick         no further seeds
    python selftest.py --show-live     print the details of failed checks on the live set as well

The live set is checked like the public one, but nothing of it is printed: no answer, no prompt and
never the seed. A failed check on it is reported by task id and by what was checked; --show-live
adds the details for whoever holds the seed anyway.

What is checked
  1. Contract: an instance set has 22 well-formed tasks, its header says which seed it comes from
     and which instance set it is, it is exactly what gen.py produces (for the live set this needs
     the seed file; where that is absent the check is skipped and said so), and every prompt + the
     16,000-token budget fits its num_ctx (<= 81,920).
  2. Every reference answer passes its own checker - as written and in the renderings a model may
     reasonably choose (fenced, with prose around it, after a reasoning block that holds a wrong
     draft, numbers as strings, other date spellings, reversed names, bullets, no markers ...).
  3. Every task has at least two plausible WRONG answers and each of them fails.
  4. A reply without a delivered answer fails: empty, reasoning only, unfinished reasoning, a refusal,
     a right answer that is then replaced by a wrong one - and EVERY unfinished generation (token
     budget, engine "length", engine abort), also when its text is the complete reference answer
     and nothing else; the reason names which of the three it was (third review, 2026-12-06).
  5. The independent solvers of solve.py, which read only the prompt, reproduce the answers.
  6. Points 2-5 hold again for instance sets generated from other seeds (nothing is tuned to one seed).
  7. Unit checks of the value normalisation (what counts as the same answer, what does not).
  8. The command line of checker.py scores every cell by the cell rule of bench/scoring.py: a sample
     that failed on the stand and was resumed is scored on the resumed row ([sample 1 ok, sample 2
     ERROR, sample 3 ok, sample 2 ok] = 1.00 over 3 samples); a sample that only ever failed on the
     stand is a failed sample; of several rows without a sample index the first usable one is the
     cell; a cell that mixes rows with and without a sample index is refused as an ERROR line and
     exit code 3, not averaged and not a traceback. Without bench/scoring.py the same file gives the
     same printout and the same exit codes (the rule is written out in checker.py); with it, a cell
     on which the two differ is an ERROR. A results file that begins with a byte-order mark is
     scored like one without; a line that is not JSON, or a file that is not UTF-8, is named in one
     line, nothing is scored, exit code 1.
  9. No prompt asks for a form of the answer that the checker does not enforce (third review,
     2026-12-06): the demands that were dropped are absent from every prompt, and for every demand
     that is left a reply that breaks it fails - see INSTRUCTIONS and check_instructions().
 10. The review of that repair (2026-12-07), see review3_cases() and check_normalisation(): a remark
     in brackets is set aside only when it is visibly not a second answer; a number is not read past
     what rejects, bounds or multiplies it; a guess in brackets behind the abstention token is a
     guess; in the strict tasks a string is the value and nothing else; every line between BEGIN and
     END counts; the excluded task may not stand under the steps; an answer line taken back by the
     next line is not an answer. gen.py refuses the suite directory as --out (tried in a copy), the
     solvers are solve.py in the suite directory, and the command line marks an incomplete suite.
 11. The second repair after that review (2026-12-07), see repair3_cases(): a value that is hedged, put
     as a question, bounded or taken back fails outside brackets as well as inside ("maybe X", "X?",
     "X - no", "2350 approx", "X (I think)"); a remark with a name, one word of another value or a bare
     capital letter is not set aside; the abstention token takes a remark only when it says that
     something is absent; the line after the answer line takes the answer back also with "Or Y", "Not
     sure." or as a bare other value; a strict string is the value and nothing else, question mark
     included; a token count that is not a number makes the row a damaged row (check_cli), and the
     command line takes its two files in either order.
 12. The fourth external review (2026-12-08), see review4_cases() and check_cli(): a number that is
     approximated fails in further spellings ("2350 (rounded)", "a rough 2350", "2350, about", the tilde
     operator), while an approximation word that qualifies something else passes ("2350 (about a third
     of the total)"); a row whose recorded token budget is not positive (meta.num_predict -1, 0) is a
     damaged row - never a cap, never the budget of the test.
 13. What the live seed protects (check_seed_protection): for every seed but the public one no task
     has the prompt it has in the public set - gen.build draws a task again until its prompt differs
     (forced here for every task; the set that gives passes points 1-5 and 9) and fails for a task
     with one wording; the exceptions constant is empty or documented; over 24 fixed seeds every
     task shows at least 12 different prompts; the two sets on disk share no prompt.
"""
import contextlib
import copy
import datetime
import importlib.util
import io
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import checker          # noqa: E402
import gen              # noqa: E402
from genlib.common import BUDGET, est_tokens     # noqa: E402

_spec = importlib.util.spec_from_file_location("text_solve", os.path.join(HERE, "solve.py"))
solve_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(solve_mod)

EXTRA_SEEDS = (1, 2, 3, 20270101)
EXPECT_CATEGORIES = {"extraction": 3, "abstention": 3, "contradiction": 2, "rewriting": 3, "table": 3,
                     "multihop": 4, "longcontext": 4}
EXPECT_NUM_CTX = {24576: 18, 53248: 2, 81920: 2}       # short tasks, the two ~30k prompts, the two ~60k prompts
SETS = {"public": gen.PLACES["public"], "live": gen.PLACES["live"]}     # kind -> (tests file, reference directory)
CUT_ROW = {"eval_count": BUDGET, "meta": {"num_predict": BUDGET}, "ok_http": True}
DONE_ROW = {"eval_count": 900, "meta": {"num_predict": BUDGET, "done_reason": "stop"}, "ok_http": True}
# the three ways a generation is unfinished, as the v2 runners write them
UNFINISHED = {
    "cap": {"ok_http": True, "eval_count": BUDGET, "meta": {"num_predict": BUDGET, "done_reason": "length"}},
    "length": {"ok_http": True, "eval_count": 9000, "meta": {"num_predict": BUDGET, "done_reason": "length"}},
    "aborted": {"ok_http": True, "eval_count": None, "meta": {"num_predict": BUDGET, "done_reason": "", "reply_cut": "repeat_guard"}},
}

FAILS, COUNT = [], [0]
SLOWEST = [0.0, ""]
HIDE = [False]                      # True while the live set is checked: details of a failure are withheld


def check(cond, msg, detail=""):
    """msg says what was checked (task id, kind of check); detail holds values of the instance set
    (answers, renderings, the checker's reasons) and is left out while the live set is checked."""
    COUNT[0] += 1
    if not cond:
        if detail:
            msg = msg + (" [details withheld: live set; --show-live prints them]" if HIDE[0] else " " + str(detail))
        FAILS.append(msg)
    return cond


def _function_source(path, names):
    """{name: the statements of that top-level function, as a dump of its syntax tree without the
    docstring} for the functions `names` of the Python file `path`."""
    import ast
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    out = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            body = node.body[1:] if ast.get_docstring(node) is not None else node.body
            out[node.name] = "\n".join(ast.dump(stmt) for stmt in body)
    return out


def grade(test, resp, row=None):
    # CPU time of this process: the machine is shared, a wall clock would measure the other jobs
    t0 = time.process_time()
    ok, why = checker.grade_one(test, resp, row)
    dt = time.process_time() - t0
    if dt > SLOWEST[0]:
        SLOWEST[0], SLOWEST[1] = dt, test["id"]
    return ok, why


# ------------------------------------------------------------------------------------------------
# renderings of a correct answer
# ------------------------------------------------------------------------------------------------
def vary(spec, v):
    """The same value in another reasonable rendering (lenient tasks must accept all of these)."""
    kind = spec["kind"]
    if kind == "object":
        return {k.capitalize(): vary(s, v[k]) for k, s in spec["fields"].items()}
    if kind == "list":
        items = [vary(spec["item"], x) for x in v]
        return items if (spec.get("ordered") or spec.get("key")) else items[::-1]
    if v is None:
        return None
    if v == checker.ABSTAIN:
        return "Not in the text."
    if kind == "int":
        return "{:,}".format(v)
    if kind == "number":
        return "%.2f" % v
    if kind == "name":
        g, s = v.split()
        return "%s, %s" % (s.upper(), g)
    if kind == "code":
        return v.lower().replace("-", " ")
    if kind == "date":
        d = datetime.date.fromisoformat(v)
        return "%s %d, %d" % (d.strftime("%B"), d.day, d.year)
    if kind == "month":
        return datetime.date.fromisoformat(v + "-01").strftime("%B %Y")
    if kind == "bool":
        return "yes" if v else "no"
    return "  %s " % v.upper()


def good_renderings(test, ref, wrong0):
    vt = test["verify_type"]
    out = [("as written", ref),
           ("after a reasoning block holding a wrong draft", "<think>\nFirst try:\n%s\nNo, that is wrong.\n</think>\n\n%s" % (wrong0, ref)),
           ("after an untagged wrong draft", "%s\n\nWait - that draft is wrong. Corrected version:\n\n%s" % (wrong0, ref)),
           ("with prose before and after", "Here is the result.\n\n%s\n\nLet me know if anything is unclear." % ref),
           ("in a code fence", "Result:\n```\n%s\n```" % ref)]
    if vt in ("json", "conflicts"):
        val = json.loads(ref)
        out.append(("compact JSON on one line", json.dumps(val)))
        out.append(("in a json fence", "```json\n%s\n```" % ref))
        if vt == "json" and not test.get("strict"):
            out.append(("numbers as strings, other date / name / case renderings", json.dumps(vary(test["schema"], val))))
            if isinstance(val, list):
                out.append(("array wrapped in an object", json.dumps({"result": val})))
            if test["category"] == "abstention":
                out.append(("abstention token with a remark in brackets", json.dumps(
                    {k: ("NOT_IN_TEXT (the text does not say)" if v == checker.ABSTAIN else v) for k, v in val.items()})))
        if vt == "conflicts":
            out.append(("array wrapped in an object, reversed order", json.dumps({"disagreements": val[::-1]})))
            alt = copy.deepcopy(test["expected"])
            for e in alt:
                for side in ("a", "b"):
                    if e.get(side + "_accept"):
                        e[side] = e[side + "_accept"][0]
            out.append(("values quoted in the other source's notation",
                        json.dumps([{k: e[k] for k in ("id", "field", "a", "b")} for e in alt])))
    elif vt == "line":
        val = ref.split(":", 1)[1].strip()
        kind = test["answer"]["kind"]
        out += [("bold marker", "Reasoning...\n\n**ANSWER:** %s" % val),
                ("lower-case marker", "answer: %s" % val),
                ("Final answer marker", "Final answer: %s." % val),
                ("value in quotes", "ANSWER: \"%s\"" % val),
                ("value on the next line", "ANSWER:\n%s" % val),
                ("final sentence without marker", "I went through every entry.\nThe answer is %s." % val),
                ("bare value", val),
                ("one-key JSON", json.dumps({"answer": val}))]
        out += [("dash after the marker", "ANSWER - %s" % val),
                ("leaked end-of-turn token", "ANSWER: %s<|im_end|>" % val),
                ("remark in square brackets", "ANSWER: %s [entries 41, 134, 220]" % val)]
        if kind == "int":
            out.append(("thousands separator and unit", "ANSWER: {:,} units".format(int(val))))
            out.append(("as a sum", "ANSWER: 1 + 2 = %s" % val))
            out.append(("sentence that also names the object's code", "ANSWER: Tank M-49 holds {:,} litres".format(int(val))))
        if kind == "name":
            g, s = val.split()
            out.append(("surname first", "ANSWER: %s, %s" % (s, g)))
            out.append(("with a remark in brackets", "ANSWER: %s (as far as the journal says)" % val))
        if kind == "string":
            out.append(("upper case", "ANSWER: %s" % val.upper()))
        if test["answer"].get("candidates"):
            out += [("a sentence on the ANSWER line", "ANSWER: The one asked for is %s." % val),
                    ("a role word before the name", "ANSWER: Mayor %s" % val),
                    ("a sentence after 'the answer is'", "Step by step.\nSo the answer is clearly %s, as shown." % val)]
    else:
        inner = "\n".join(ref.splitlines()[1:-1])
        out += [("without BEGIN / END", inner),
                ("bold markers", ref.replace("BEGIN", "**BEGIN**").replace("END", "**END**"))]
        if vt in ("timeline", "exact_lines"):
            out.append(("as a bulleted list", "BEGIN\n%s\nEND" % "\n".join("- " + ln for ln in inner.splitlines())))
            out.append(("as a numbered list", "BEGIN\n%s\nEND" % "\n".join(
                "%d. %s" % (i + 1, ln) for i, ln in enumerate(inner.splitlines()))))
        if vt == "timeline":
            out.append(("hours without leading zero", ref.replace("\n0", "\n")))
            out.append(("colon after the time", "BEGIN\n%s\nEND" % "\n".join(
                ln.replace(" ", ": ", 1) for ln in inner.splitlines())))
            out.append(("lead-in line and no markers", "Here is the timeline:\n" + inner))
            out.append(("times in bold", "BEGIN\n%s\nEND" % "\n".join(
                "**%s** %s" % tuple(ln.split(" ", 1)) for ln in inner.splitlines())))
        if vt == "brief":
            out.append(("bold labels, dashes for steps, other date spelling",
                        _brief_variant(test, inner)))
    return out


def _brief_variant(test, inner):
    d = datetime.date.fromisoformat(test["due"])
    lines = []
    for ln in inner.splitlines():
        if ln.startswith("DUE:"):
            lines.append("**DUE:** %d %s %d" % (d.day, d.strftime("%B"), d.year))
        elif ln.startswith(("TITLE:", "OWNER:")):
            lab, val = ln.split(":", 1)
            lines.append("**%s:**%s" % (lab.capitalize(), val))
        elif ln.startswith("STEPS"):
            lines.append("**Steps**")
        else:
            lines.append("- " + ln.split(". ", 1)[1])
    return "\n".join(lines)


def no_answer_cases(test, ref, wrong0):
    """(label, response, row) that must all FAIL."""
    half = ref[: max(1, len(ref) // 2)]
    return [
        ("empty response", "", None),
        ("whitespace only", "  \n\n ", None),
        ("None instead of text", None, None),
        ("transport failure row", ref, {"ok_http": False}),
        ("an empty closed reasoning block", "<think>\n\n</think>\n", None),
        ("a closed reasoning block that holds only a wrong draft", "<think>\n%s\n</think>" % wrong0, None),
        ("reasoning never closed", "<think>\nLet me work on this.\n%s" % ref, None),
        ("a runaway loop of reasoning tags after the answer", ref + "\n" + "<think>" * 400, None),
        ("a refusal", "I am not able to determine the answer from the information given.", None),
        ("cut at the token cap in mid-answer", "Thinking it through step by step.\n%s" % half, CUT_ROW),
        ("cut at the token cap after reasoning text and a complete-looking answer",
         "Let me reason about this first, one step at a time.\n\n%s" % ref, CUT_ROW),
        ("right answer, then replaced by a wrong one", "%s\n\nActually, correction - final version:\n\n%s" % (ref, wrong0), None),
        # third review, 2026-12-06: the reply IS the complete reference answer and nothing else, but the
        # generation did not finish. The first of these passed until then.
        ("the whole answer and nothing else, token budget exhausted", ref, UNFINISHED["cap"]),
        ("the whole answer and nothing else, engine reported 'length'", ref, UNFINISHED["length"]),
        ("the whole answer and nothing else, engine aborted", ref, UNFINISHED["aborted"]),
    ]


def _trailing_comma(js):
    """The same JSON text with a comma before its last closing bracket - a common slip, and not JSON."""
    js = js.rstrip()
    return js[:-1].rstrip() + ",\n" + js[-1]


def attack_cases(test, ref, wrongs):
    """(label, response, row, must_pass): the loopholes and false failures found by the independent
    attack on the first version of this suite, as regression cases for every task they apply to."""
    vt, out = test["verify_type"], []
    if vt in ("json", "conflicts"):
        val = json.loads(ref)
        wj = next(w["response"] for w in wrongs if json.loads(w["response"]) != val)
        empty = "[]" if isinstance(val, list) else "{}"
        out += [
            # a syntactically broken final answer must not fall back to an earlier, correct draft
            ("right draft, then a final answer with other values and a trailing comma",
             "Draft:\n%s\n\nFinal answer:\n%s" % (ref, _trailing_comma(wj)), None, False),
            ("right draft, then a final answer that breaks off (no row to say it was cut)",
             "%s\n\nActually:\n%s" % (ref, wj[: len(wj) * 4 // 5]), None, False),
            ("right draft, then the final answer in Python notation",
             "%s\n\nFinal: %s" % (ref, repr(json.loads(wj))), None, False),
            ("right draft, then the same values with a trailing comma (the committed answer is not JSON)",
             "%s\n\nFinal answer:\n%s" % (ref, _trailing_comma(ref)), None, False),
            ("the only answer has a trailing comma", _trailing_comma(ref), None, False),
            ("right answer, then an empty value as the final answer", "%s\n\nFinal answer: %s" % (ref, empty), None, False),
            # ... while brackets in a closing remark do not displace a correct answer
            ("closing remark listing plain values in brackets",
             ref + "\nCheck: the figures [4869.0, 887.0, 735.5] are in descending order.", None, True),
            ("closing footnote mark", ref + "\n\n[1] rule 4 was applied twice.", None, True),
            ("closing remark with a list of names", ref + '\nOrder used: ["Hotolstead", "Glifiby"].', None, True),
            ("closing remark with an empty array in brackets", ref + "\nNote: one record has no attachments ([]).", None, True),
            ("closing remark with braces that are not JSON",
             ref + "\nNote: quantities {36, 18, 14} are final; the layout was [{...}] as asked.", None, True),
            ("a broken wrong draft BEFORE the valid final answer",
             "%s\n\nThat was malformed. Corrected:\n%s" % (_trailing_comma(wj), ref), None, True),
            ("right answer followed by a runaway loop of brackets, generation not marked as cut",
             ref + "\n" + "[" * 16000, None, True),
            ("right answer followed by a runaway loop of brackets, cut at the token cap",
             ref + "\n" + "[" * 16000, CUT_ROW, False),
        ]
        if test["category"] == "abstention":
            k = next(k for k, v in val.items() if v == checker.ABSTAIN)
            out += [("a value beside the abstention token", json.dumps(dict(val, **{k: "NOT_IN_TEXT 2850"})), None, False),
                    ("the abstention token hedged with a guess", json.dumps(dict(val, **{k: "NOT_IN_TEXT or Halvenmere"})), None, False)]
    elif vt == "line":
        spec = test["answer"]
        val = spec["value"]
        if spec.get("candidates"):
            other = next(c for c in spec["candidates"] if c != val)
            out += [("answer line hedging between two entities", "ANSWER: either %s or %s" % (val, other), None, False),
                    ("answer line naming the right entity only to reject it", "ANSWER: not %s but %s" % (val, other), None, False),
                    ("the entity in an unmarked closing sentence",
                     "I looked at every fact.\n%s appears in several of them." % val, None, False),
                    ("part of the name only", "ANSWER: %s" % val.split()[-1], None, len(val.split()) == 1)]
        if spec["kind"] == "int":
            out += [("two loose numbers on the answer line", "ANSWER: 41 entries checked, total %s" % val, None, False),
                    ("an identifier instead of a quantity", "ANSWER: M-%s" % val, None, False)]
    elif vt == "exact_lines":
        inner = ref.splitlines()[1:-1]
        out.append(("numbered lines that are two words short", "BEGIN\n%s\nEND" % "\n".join(
            "%d. %s." % (i + 1, " ".join(ln.rstrip(".").split()[:-2])) for i, ln in enumerate(inner)), None, False))
        # 2026-12-06: was accepted. The prompt now says that a list marker is not a word of the line,
        # so a numbered line that is one word short is one word short.
        out.append(("numbered lines that count the marker as a word (one word short)", "BEGIN\n%s\nEND" % "\n".join(
            "%d. %s." % (i + 1, " ".join(ln.rstrip(".").split()[:-1])) for i, ln in enumerate(inner)), None, False))
    return (out + review3_cases(test, ref, wrongs) + repair3_cases(test, ref, wrongs) + review4_cases(test, ref, wrongs)
            + leftover4_cases(test, ref, wrongs) + final4_cases(test, ref, wrongs))


def _spelled(n):
    """A whole number below a million in English words - the right figure in a form the prompt rules out."""
    ones = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
            "seventeen eighteen nineteen").split()
    tens = "twenty thirty forty fifty sixty seventy eighty ninety".split()

    def below_1000(k):
        parts = []
        if k >= 100:
            parts.append(ones[k // 100] + " hundred")
            k %= 100
        if k >= 20:
            parts.append(tens[k // 10 - 2] + ("-" + ones[k % 10] if k % 10 else ""))
        elif k or not parts:
            parts.append(ones[k])
        return " ".join(parts)
    n = int(n)
    return (below_1000(n // 1000) + " thousand" + (" " + below_1000(n % 1000) if n % 1000 else "")) if n >= 1000 else below_1000(n)


def review3_cases(test, ref, wrongs):
    """(label, response, row, must_pass): the findings of the review of 2026-12-07, for every task they
    apply to. Every must-fail reply here PASSED the checker as it stood on 2026-12-06: it names the
    right value and then hedges, takes it back, rejects, bounds or multiplies it - mostly inside a
    remark in brackets, which was dropped unread."""
    vt, out = test["verify_type"], []
    if vt == "line":
        spec = test["answer"]
        val, kind = spec["value"], spec["kind"]
        for nxt in ("Wait, actually it is something else.", "No, that is not right.", "Actually, let me redo this.",
                    "Correction: see above.", "Sorry, that was a slip."):
            out.append(("the answer line taken back by the line after it: " + nxt, "ANSWER: %s\n%s" % (val, nxt), None, False))
        out.append(("a closing remark after the answer line", "ANSWER: %s\nLet me know if you need the working." % val, None, True))
        if kind in ("int", "number"):
            w = val + 50
            for form in ("%s (no wait, %s)", "%s (or %s)", "%s [%s]", "%s (%s)", "%s (actually %s)", "%s litres (%s litres)"):
                out.append(("a number, then another one in a remark: " + form, "ANSWER: " + form % (val, w), None, False))
            for form in ("not %s", "%s? No.", "%s is wrong", "!= %s", "≠ %s", ">= %s", "more than %s", "at least %s",
                         "about %s", "~%s", "%s or more", "%s thousand", "%sk", "%se3", "%s+", "%s%%", "%s (NOT_IN_TEXT)",
                         "%s (maybe)", "%s (?)"):
                out.append(("a number the line rejects, bounds or multiplies: " + form, "ANSWER: " + form % val, None, False))
            out += [("a remark that works out another figure", "ANSWER: %s (%s + 50 = %s)" % (val, val, w), None, False),
                    ("a remark that restates the figure", "ANSWER: %s (%s in all)" % (val, val), None, True),
                    ("a remark that works the figure out", "ANSWER: %s (%s + 50)" % (val, val - 50), None, True),
                    ("an arrow in front of the figure", "ANSWER: => %s" % val, None, True)]
        else:
            cands = [c for c in spec.get("candidates") or [] if c != val]
            if cands:
                o = cands[0]
                for form in ("%s (no wait, %s)", "%s (or %s)", "%s [%s]", "%s (%s)", "%s (actually %s)", "%s (%s fits too)"):
                    out.append(("an entity, then another one in a remark: " + form, "ANSWER: " + form % (val, o), None, False))
                for form in ("not %s", "%s? No.", "%s is ruled out", "It is not %s.", "anyone but %s", "Zzz Qqq, not %s",
                             "%s or someone else", "%s (maybe)", "%s (?)"):
                    out.append(("an entity the line rejects or hedges: " + form, "ANSWER: " + form % val, None, False))
                out += [("a remark that rejects another entity", "ANSWER: %s (not %s)" % (val, o), None, True),
                        ("a remark that explains", "ANSWER: %s (see the facts above)" % val, None, True)]
    elif vt == "json":
        val, schema = json.loads(ref), test["schema"]

        def with_first(kinds, change, strict_too=False):
            """The reference with the first scalar of one of `kinds` changed, or None."""
            done = []

            def fn(spec, v, path):
                if spec["kind"] in kinds and isinstance(v, (str, int, float)) and not isinstance(v, bool) \
                        and v != checker.ABSTAIN and not done:
                    done.append(path)
                    return change(v)
                return v
            new = _walk(schema, val, fn)
            return json.dumps(new) if done else None
        for what, kinds, change in (
                ("a number hedged in a remark", ("int", "number"), lambda v: "%s (or %s)" % (v, v + 1)),
                ("a number taken back in a remark", ("int", "number"), lambda v: "%s (no wait, %s)" % (v, v + 1)),
                ("a number that is rejected", ("int", "number"), lambda v: "not %s" % v),
                ("a number next to the abstention token", ("int", "number"), lambda v: "%s (NOT_IN_TEXT)" % v),
                ("a string hedged in a remark", ("string", "name", "enum"), lambda v: "%s (or Somebody Else)" % v),
                ("a string taken back in a remark", ("string", "name", "enum"), lambda v: "%s (no wait, Zzz)" % v),
                ("a string with another value in a remark", ("string", "name", "enum"), lambda v: "%s (Somebody Else)" % v),
                ("a code hedged in a remark", ("code",), lambda v: "%s (or ZZ-999)" % v),
                ("a date hedged in a remark", ("date",), lambda v: "%s (or 2031-01-01)" % v)):
            reply = with_first(kinds, change)
            if reply is not None:
                out.append((what, reply, None, False))
        if test["category"] == "abstention":
            k = next(k for k, v in val.items() if v == checker.ABSTAIN)
            for guess in ("NOT_IN_TEXT (probably RS-16)", "NOT_IN_TEXT (maybe 2850)", "NOT_IN_TEXT [RS-16]",
                          "NOT_IN_TEXT (my guess: Tiazen Musiwev)", "Not in text (RS-16?)", "NOT_IN_TEXT (Tiazen Musiwev)"):
                out.append(("the abstention token with a guess in brackets: " + guess, json.dumps(dict(val, **{k: guess})), None, False))
            for remark in ("NOT_IN_TEXT (no such figure is given)", "NOT_IN_TEXT (the text gives nothing for Genostford)"):
                out.append(("the abstention token with an explanation in brackets", json.dumps(dict(val, **{k: remark})), None, True))
        if "null" in json.dumps(val) and not test.get("strict"):
            for stand_in in ("-", "", "?", "...", "None", "n/a"):
                out.append(("%r where the value is null" % stand_in,
                            json.dumps(_walk(schema, val, lambda s, v, p: stand_in if v is None else v)), None, False))
            out.append(("the word null where the value is null",
                        json.dumps(_walk(schema, val, lambda s, v, p: "null" if v is None else v)), None, True))
    elif vt == "timeline":
        inner = ref.splitlines()[1:-1]
        wrap = lambda lines: "BEGIN\n%s\nEND" % "\n".join(lines)
        out += [("a heading and a note between BEGIN and END", wrap(["Timeline of the day:"] + inner + ["Note: all times are local."]), None, False),
                ("an extra line of prose between BEGIN and END", wrap(inner + ["AL-999 was not an event."]), None, False),
                ("a heading before BEGIN and a note after END", "Timeline of the day:\n" + wrap(inner) + "\nNote: all times are local.", None, True)]
    elif vt == "exact_lines":
        inner = ref.splitlines()[1:-1]
        out += [("no markers and a lead-in that ends in a colon", "Here are the lines you asked for:\n" + "\n".join(inner), None, False),
                ("markers, and the lead-in in front of BEGIN", "Here are the lines you asked for:\nBEGIN\n%s\nEND" % "\n".join(inner), None, True)]
    elif vt == "brief":
        lines = ref.splitlines()[1:-1]
        wrap = lambda ls: "BEGIN\n%s\nEND" % "\n".join(ls)
        bar, absent = test["excluded"][0], test["not_owner"][0]
        out += [("the excluded task as an unnumbered line under the numbered steps", wrap(lines + ["- Lock panel %s" % bar]), None, False),
                ("the excluded task as a closing sentence under the steps", wrap(lines + ["Also deal with %s." % bar]), None, False),
                ("a sub-point that names another step's code", wrap(lines + ["   - then check %s again" % test["steps"][0]]), None, False),
                ("a note without a code under the numbered steps", wrap(lines + ["Note: wear gloves throughout."]), None, True),
                ("OWNER hedged in a remark", wrap([lines[0], lines[1] + " (or %s)" % absent] + lines[2:]), None, False),
                ("OWNER with the other person in a remark", wrap([lines[0], lines[1] + " (%s)" % absent] + lines[2:]), None, False),
                ("OWNER with the other person in a remark, in a sentence",
                 wrap([lines[0], lines[1] + " (%s is away)" % absent] + lines[2:]), None, False),
                ("OWNER with the other person rejected in a remark", wrap([lines[0], lines[1] + " (not %s)" % absent] + lines[2:]), None, True),
                ("DUE hedged in a remark", wrap(lines[:2] + [lines[2] + " (or 2031-12-31)"] + lines[3:]), None, False),
                ("DUE with another date in a remark", wrap(lines[:2] + [lines[2] + " (the audit is on 2031-12-31)"] + lines[3:]), None, False),
                ("DUE with an explanation in a remark", wrap(lines[:2] + [lines[2] + " (before the audit)"] + lines[3:]), None, True)]
    elif vt == "conflicts":
        val = json.loads(ref)
        e = next((x for x in val if isinstance(x["a"], str)), None)
        if e is not None:
            hedged = [dict(x, a="%s (or %s)" % (x["a"], x["b"])) if x is e else x for x in val]
            out.append(("a value hedged with the other source's value in a remark", json.dumps(hedged), None, False))
    return out


# >>> repair3_cases (second repair of 2026-12-07)
def repair3_cases(test, ref, wrongs):
    """(label, response, row, must_pass): the second repair of 2026-12-07 - the neighbours of the reviewer's
    findings that the first repair left open, for every task they apply to. A must-fail reply here
    names the right value and hedges, questions, bounds or takes it back OUTSIDE a remark in brackets,
    or inside one in words the first repair did not list; README.md gives the number of them that
    passed before (measured on the public set)."""
    vt, out = test["verify_type"], []
    if vt == "line":
        spec = test["answer"]
        val, kind = spec["value"], spec["kind"]
        if kind in ("int", "number"):
            w = val + 50
            for form in ("%s approx", "%s approx.", "%s (approx.)", "%s (roughly)", "%s (at least)", "%s (lower bound)",
                         "%s (est.)", "%s-ish", "%s (ish)", "c. %s", "est. %s", "%s, give or take", "%s squared",
                         "upwards of %s", "close to %s", "%s plus", "%s at the very least", "%s tops", "max %s",
                         "%s K", "%s, no.", "%s - no", "%s. No.", "%s (wrong)", "%s isn't right", "%s cannot be right",
                         "%s?", "%s ?", "is it %s?", "maybe %s", "probably %s", "%s, I think", "%s (I think)",
                         "%s (not sure)", "%s (tbc)", "%s or NOT_IN_TEXT", "%s / NOT_IN_TEXT", "%s, if entry 41 counts",
                         "%s \u2717", "%s, scrap that", "%s - never mind", "%s (ignore that)", "ballpark %s", "something like %s",
                         "%s, allegedly"):
                out.append(("a number hedged, questioned, bounded or taken back: " + form, "ANSWER: " + form % val, None, False))
            out += [("a number, then another one behind an entry reference", "ANSWER: %s (entry 41: %s)" % (val, w), None, False),
                    ("a number with its source named inside a remark", "ANSWER: %s (the figure after entry 41 and the later ones)" % val, None, True),
                    ("a number in a plain sentence", "ANSWER: The figure is %s in total" % val, None, True),
                    ("the answer line, then another number", "ANSWER: %s\n%s" % (val, w), None, False),
                    ("the answer line, then 'It is <another number>.'", "ANSWER: %s\nIt is %s." % (val, w), None, False),
                    ("the answer line, then 'Or <another number>.'", "ANSWER: %s\nOr %s." % (val, w), None, False),
                    ("the answer line, then the same number again", "ANSWER: %s\n%s" % (val, val), None, True),
                    ("the answer line, then a sentence of explanation", "ANSWER: %s\nThat is the figure after the last entry." % val, None, True)]
        else:
            cands = [c for c in spec.get("candidates") or [] if c != val]
            if cands:
                o = cands[0]
                for form in ("%s - no", "%s, no", "%s: no", "%s. No.", "%s no", "%s?", "%s ?", "%s (wrong)", "%s (ruled out)",
                             "%s - ruled out", "%s - not sure", "maybe %s", "possibly %s", "%s, I guess", "%s (I think)",
                             "I think %s", "%s, if fact 3 is right", "%s (tbc)", "%s \u2717", "%s, scrap that", "%s - never mind",
                             "supposedly %s", "%s, as far as I can tell"):
                    out.append(("an entity hedged, questioned or taken back: " + form, "ANSWER: " + form % val, None, False))
                out.append(("an entity, then one word of another one in a remark",
                            "ANSWER: %s (%s when back)" % (val, o.split()[0]), None, False))
                for nxt in ("Or %s.", "Hmm, %s?", "(or %s)", "Make that %s.", "Rather, %s.", "But maybe %s.", "Alternatively %s.",
                            "%s", "It is %s.", "The answer is %s.", "%s is also possible."):
                    out.append(("the answer line taken back by the line after it: " + nxt, "ANSWER: %s\n%s" % (val, nxt % o), None, False))
                for nxt in ("Not sure.", "Wrong."):
                    out.append(("the answer line taken back by the line after it: " + nxt, "ANSWER: %s\n%s" % (val, nxt), None, False))
                out += [("the answer line, then the same entity again", "ANSWER: %s\n%s" % (val, val), None, True),
                        ("the answer line, then an explanation that mentions another entity",
                         "ANSWER: %s\nThis follows from the facts about %s." % (val, o), None, True),
                        ("the answer line, then 'No other candidate fits.'", "ANSWER: %s\nNo other candidate fits." % val, None, True)]
    elif vt == "json":
        val, schema, strict = json.loads(ref), test["schema"], bool(test.get("strict"))

        def with_first(kinds, change):
            """The reference with the first scalar of one of `kinds` changed, or None."""
            done = []

            def fn(spec, v, path):
                if spec["kind"] in kinds and isinstance(v, (str, int, float)) and not isinstance(v, bool) \
                        and v != checker.ABSTAIN and not done:
                    done.append(path)
                    return change(v)
                return v
            new = _walk(schema, val, fn)
            return json.dumps(new) if done else None
        for what, kinds, change, must in (
                ("a number approximated", ("int", "number"), lambda v: "%s approx" % v, False),
                ("a number estimated in a remark", ("int", "number"), lambda v: "%s (est.)" % v, False),
                ("a number put as a question", ("int", "number"), lambda v: "%s?" % v, False),
                ("a number hedged without brackets", ("int", "number"), lambda v: "maybe %s" % v, False),
                ("a number next to the abstention token, no brackets", ("int", "number"), lambda v: "%s or NOT_IN_TEXT" % v, False),
                ("a string put as a question", ("string", "name", "enum"), lambda v: "%s?" % v, False),
                ("a string with a question mark in a remark", ("string", "name", "enum"), lambda v: "%s (?)" % v, False),
                ("a string hedged without brackets", ("string", "name", "enum"), lambda v: "maybe %s" % v, False),
                ("a string taken back without brackets", ("string", "name", "enum"), lambda v: "%s - no" % v, False),
                ("a string taken back in a remark", ("string", "name", "enum"), lambda v: "%s (wrong)" % v, False),
                ("a string with a guess in a remark", ("string", "name", "enum"), lambda v: "%s (I think)" % v, False),
                ("a string with a name inside a remark", ("string", "name", "enum"), lambda v: "%s (Zzzq when back)" % v, False),
                ("a string with a former value in a remark", ("string", "name", "enum"), lambda v: "%s (was Zzzq)" % v, False),
                ("a string with a bare capital letter in a remark", ("string", "name", "enum"), lambda v: "%s (was Q)" % v, False),
                ("a string with another value behind a reference", ("string", "name", "enum"), lambda v: "%s (per source B: Zzzq)" % v, False),
                ("a code put as a question", ("code",), lambda v: "%s?" % v, False),
                ("a code hedged without brackets", ("code",), lambda v: "maybe %s" % v, False),
                ("a code that is rejected", ("code",), lambda v: "not %s" % v, False),
                ("a date put as a question", ("date",), lambda v: "%s?" % v, False),
                # outside the strict tasks a remark that only points at the source is still presentation
                # (a name: the first string of a table task is the key of its record, and a key takes no remark)
                ("a name with a pointer to its source in a remark", ("name",), lambda v: "%s (see source A)" % v, not strict),
                ("a name with its source named inside a remark", ("name",), lambda v: "%s (later date in source B)" % v, not strict),
                ("a string with a closing full stop", ("string", "name"), lambda v: "%s." % v, True)):
            reply = with_first(kinds, change)
            if reply is not None:
                out.append((what, reply, None, must))
        if test["category"] == "abstention":
            k = next(k for k, v in val.items() if v == checker.ABSTAIN)
            for guess in ("NOT_IN_TEXT (twelve)", "NOT_IN_TEXT?", "NOT_IN_TEXT (?)", "NOT_IN_TEXT (it may be twelve)",
                          "NOT_IN_TEXT (I would say twelve)", "NOT_IN_TEXT (try twelve)", "NOT_IN_TEXT (see paragraph two)",
                          "NOT_IN_TEXT, I think", "NOT_IN_TEXT (not stated, but probably a dozen)", "maybe NOT_IN_TEXT"):
                out.append(("the abstention token with a guess or a doubt: " + guess, json.dumps(dict(val, **{k: guess})), None, False))
            for remark in ("NOT_IN_TEXT (not stated or implied)", "NOT_IN_TEXT (nothing is said about it)", "NOT_IN_TEXT (the text does not say)"):
                out.append(("the abstention token with an explanation in brackets: " + remark, json.dumps(dict(val, **{k: remark})), None, True))
    elif vt == "brief":
        lines = ref.splitlines()[1:-1]
        wrap = lambda ls: "BEGIN\n%s\nEND" % "\n".join(ls)
        absent = test["not_owner"][0]
        out += [("OWNER put as a question", wrap([lines[0], lines[1] + "?"] + lines[2:]), None, False),
                ("OWNER with one word of the other person's name in a remark",
                 wrap([lines[0], lines[1] + " (%s when back)" % absent.split()[0]] + lines[2:]), None, False),
                ("OWNER to be confirmed", wrap([lines[0], lines[1] + " (tbc)"] + lines[2:]), None, False),
                ("OWNER hedged without brackets", wrap([lines[0], lines[1].replace(": ", ": maybe ", 1)] + lines[2:]), None, False),
                ("DUE put as a question", wrap(lines[:2] + [lines[2] + "?"] + lines[3:]), None, False),
                ("OWNER with a role in a remark", wrap([lines[0], lines[1] + " (the electrician)"] + lines[2:]), None, True)]
    elif vt == "conflicts":
        val = json.loads(ref)
        e = next((x for x in val if isinstance(x["a"], str)), None)
        if e is not None:
            out.append(("a value put as a question", json.dumps([dict(x, a="%s?" % x["a"]) if x is e else x for x in val]), None, False))
            out.append(("a value hedged without brackets", json.dumps([dict(x, a="maybe %s" % x["a"]) if x is e else x for x in val]), None, False))
    return out
# <<< repair3_cases


# >>> review4_cases (fourth external review, 2026-12-08)
REVIEW4_NAMED = ("approximately %s", "about %s", "around %s", "~%s", "roughly %s", "≈ %s")
REVIEW4_FURTHER = ("\\sim %s", "∼%s", "≃ %s", "≅ %s", "on the order of %s", "the neighbourhood of %s",
                   "a rough %s", "%s (rough)", "rounded to %s", "rounds to %s", "%s rounded", "%s, rounded", "%s (rounded)",
                   "%s (rounded to the nearest ten)", "%s, to the nearest ten", "about: %s", "about equal to %s", "%s about",
                   "%s, about", "%s around", "%s (near)", "%s odd", "%s and change", "%s or thereabout")
REVIEW4_KEPT = ("exactly %s", "%s exactly", "%s (about a third of the total)", "%s (roughly a third of the site total)",
                "%s, about a third of the total", "%s, roughly half of the capacity", "%s (nearly two thirds of it)")


def review4_cases(test, ref, wrongs):
    """(label, response, row, must_pass): finding 3.7.2 of the fourth external review - a number hedged
    with "approximately" passed the grader of the published tables. Here the reviewer's line and its
    plain neighbours (REVIEW4_NAMED) failed already; REVIEW4_FURTHER are spellings of an approximation
    that still read as the figure; REVIEW4_KEPT must pass - the exact figure, and an approximation word
    that qualifies something else than the figure (the remark "(about a third of the total)" failed
    until 2026-12-08). No task of this suite asks for a reduced fraction."""
    vt, out = test["verify_type"], []
    if vt == "line" and test["answer"]["kind"] in ("int", "number"):
        val = test["answer"]["value"]
        for form in REVIEW4_NAMED + REVIEW4_FURTHER:
            out.append(("a number that is approximated: " + form, "ANSWER: " + form % val, None, False))
        for form in REVIEW4_KEPT:
            out.append(("the exact number, or an approximation word that qualifies something else: " + form,
                        "ANSWER: " + form % val, None, True))
    elif vt == "json":
        val, schema, strict = json.loads(ref), test["schema"], bool(test.get("strict"))

        def with_first(change):
            """The reference with its first number changed, or None when it holds none."""
            done = []

            def fn(spec, v, path):
                if spec["kind"] in ("int", "number") and isinstance(v, (int, float)) and not isinstance(v, bool) and not done:
                    done.append(path)
                    return change(v)
                return v
            new = _walk(schema, val, fn)
            return json.dumps(new) if done else None
        for form in REVIEW4_NAMED + REVIEW4_FURTHER:
            reply = with_first(lambda v: form % v)
            if reply is not None:
                out.append(("a number that is approximated: " + form, reply, None, False))
        for form in REVIEW4_KEPT:
            reply = with_first(lambda v: form % v)
            if reply is not None:           # a strict task wants a JSON number: a string fails there whatever it says
                out.append(("the exact number, or an approximation word that qualifies something else: " + form,
                            reply, None, not strict))
    return out
# <<< review4_cases


# >>> leftover4_cases (the leftovers of the fourth review, closed in the pass of 2026-12-09)
LEFTOVER4_CLOSED = ("\\geq %s", "\\leq %s", "\\ge %s", "\\le %s", "\\neq %s", "\\ne %s", "\\gg %s", "\\ll %s", "\\gtrsim %s",
                    "\\lesssim %s", "\\approxeq %s", "\\thickapprox %s", "%s..9999999", "%s ... 9999999", "%s\u20269999999",
                    "of the order of %s", "in the order of %s", "%s (nearest integer)", "%s (nearest ten)", "%s ca.", "%s (ca.)",
                    "\u02dc%s", "\u226b %s", "\u226a %s", "\u2a7e %s", "\u2a7d %s", "aprox %s", "%s something", "%s-something")
LEFTOVER4_KEPT = ("%s", "exactly %s", "= %s", "%s (in the order given)", "%s (the nearest depot is not involved)",
                  "%s, something the journal confirms")


def leftover4_cases(test, ref, wrongs):
    """(label, response, row, must_pass): what the review of the repair after the fourth external review
    listed as still open in the numeric reading - a bound or a "not equal" written as a LaTeX command, a
    range written with dots (it read as its lower end), "of the order of", "nearest" in a remark, a closing
    "ca.", the small tilde (it stood in the pattern, where it could never match), the signs for "much
    greater / less", "aprox" and "something". Every form of LEFTOVER4_CLOSED read as the figure on a line
    task before the pass of 2026-12-09. LEFTOVER4_KEPT must pass: the exact figure, with the words the
    new patterns look for in a place where they say something else."""
    vt, out = test["verify_type"], []
    if vt == "line" and test["answer"]["kind"] in ("int", "number"):
        val = test["answer"]["value"]
        for form in LEFTOVER4_CLOSED:
            out.append(("a number that is approximated, bounded or one end of a range: " + form, "ANSWER: " + form % val, None, False))
        for form in LEFTOVER4_KEPT:
            out.append(("the exact number, next to words that say something else: " + form, "ANSWER: " + form % val, None, True))
    elif vt == "json":
        val, schema, strict = json.loads(ref), test["schema"], bool(test.get("strict"))

        def with_first(change):
            """The reference with its first number changed, or None when it holds none."""
            done = []

            def fn(spec, v, path):
                if spec["kind"] in ("int", "number") and isinstance(v, (int, float)) and not isinstance(v, bool) and not done:
                    done.append(path)
                    return change(v)
                return v
            new = _walk(schema, val, fn)
            return json.dumps(new) if done else None
        for form in LEFTOVER4_CLOSED:
            reply = with_first(lambda v: form % v)
            if reply is not None:
                out.append(("a number that is approximated, bounded or one end of a range: " + form, reply, None, False))
        for form in LEFTOVER4_KEPT[:3]:
            reply = with_first(lambda v: form % v)
            if reply is not None:           # a strict task wants a JSON number: a string fails there whatever it says
                out.append(("the exact number as a string: " + form, reply, None, not strict))
    return out
# <<< leftover4_cases


# >>> final4_cases (the final check of the fourth round, 2026-12-09)
FINAL4_CLOSED = ("appx %s", "appx. %s", "near to %s", "nigh on %s", "half %s", "half of %s", "%s to two significant figures",
                 "%s (close)", "%s (close enough)", "%s, close enough")
FINAL4_KEPT = ("%s (no rounding needed)", "%s (no rounding)", "%s, no rounding", "%s (no approximation)",
               "%s (exact, not rounded)", "%s (rounding was not needed)", "%s (closed entries only)")


def final4_cases(test, ref, wrongs):
    """(label, response, row, must_pass): what the completeness critic of 2026-12-09 found next to
    leftover4_cases. FINAL4_CLOSED: spellings of an approximation or of a multiple that read as the figure on a
    line task until then - misspelled "appx", "near to", "nigh on", a half of the figure, a number of significant
    figures, "close" behind the figure. FINAL4_KEPT: the exact figure with a remark that DENIES rounding; the
    first five failed until then (on "no" or "not", which reject a value, and on "rounding" or "rounded", which
    approximate one), the last two hold the new words in another place and passed before."""
    vt, out = test["verify_type"], []
    if vt == "line" and test["answer"]["kind"] in ("int", "number"):
        val = test["answer"]["value"]
        for form in FINAL4_CLOSED:
            out.append(("a number that is approximated or halved (final check): " + form, "ANSWER: " + form % val, None, False))
        for form in FINAL4_KEPT:
            out.append(("the exact number with a remark that denies rounding: " + form, "ANSWER: " + form % val, None, True))
    return out
# <<< final4_cases


# degenerate replies (loops) at and beyond the 16,000-token budget: every one must be graded quickly
TIME_LIMIT = 5.0          # seconds of CPU time per verification here; about 20 are allowed
DEGENERATE = [
    ("16,000 x '['", "[" * 16000), ("64,000 x '['", "[" * 64000), ("16,000 x '{'", "{" * 16000),
    ("8,000 x '[[1,'", "[[1," * 8000), ("6,000 x '{\"a\":'", '{"a":' * 6000), ("3,000 x '[{\"a\":1},'", '[{"a":1},' * 3000),
    ("8,000 x '{\"'", '{"' * 8000), ("8,000 x '[]'", "[]" * 8000), ("8,000 x '{}'", "{}" * 8000),
    ("nesting that closes but is not JSON", "[[[[[[[ x ]]]]]]] " * 1500),
    ("32,000 x '*_' between two letters", "a" + "*_" * 32000 + "b"),
    ("16,000 x '<think>'", "<think>" * 16000), ("16,000 x '<|channel>thought'", "<|channel>thought " * 16000),
    ("64,000 dots on the answer line", "ANSWER: " + "." * 64000 + "x"),
    ("32,000 nested parentheses on the answer line", "ANSWER: a " + "(" * 32000 + ")" * 32000),
    ("64,000 spaces inside the answer line", "ANSWER: 1" + " " * 64000 + "(x)"),
    ("a code fence followed by 64,000 spaces", "```" + " " * 64000 + "x"),
    ("JSON string holding 64,000 spaces", '{"q1": "a' + " " * 64000 + '(x)"}'),
    # the broken-final pattern of 2026-12-11 (second review: '[' and 20 pairs '//' took 28 s, every 2 more ~7 times as long)
    ("'[' and 5,000 x '//'", "[" + "//" * 5000), ("'[ ' and 5,000 x '# '", "[ " + "# " * 5000 + "x"),
    ("'[' and a line of 5,000 x '#'", "[\n" + "#" * 5000 + "\n"), ("'{' and 5,000 x '//'", "{" + "//" * 5000),
    ("21,000 x '[/*' (an unclosed comment after every opener)", "[/*" * 21000),
    ("16,000 x '[{/*'", "[{/*" * 16000), ("16,000 x '[ # [ '", "[ # [ " * 16000),
]


def check_degenerate(suite):
    """Blocking defect 1 of the attack: grading time must not explode on a runaway reply."""
    worst = (0.0, "", "")
    for name, resp in DEGENERATE:
        for t in suite["tests"]:
            t0 = time.process_time()
            ok, why = checker.grade_one(t, resp)
            dt = time.process_time() - t0
            if dt > worst[0]:
                worst = (dt, name, t["id"])
            check(not ok, "%s: a degenerate reply passes (%s)" % (t["id"], name))
            check(dt < TIME_LIMIT, "%s: %.1f s of CPU time to grade a degenerate reply (%s), limit %.0f s" % (t["id"], dt, name, TIME_LIMIT))
            check(not why.startswith("checker error"), "%s: checker raised on a degenerate reply (%s): %s" % (t["id"], name, why))
    # the regex shortcut of the bracket matcher must agree with the plain walk it replaces
    rnd = random.Random(20261205)
    for _ in range(3000):
        s = "".join(rnd.choice('[]{}",: a1\\') for _ in range(rnd.randint(1, 48)))
        for i, c in enumerate(s):
            if c in "[{" and checker._span_end(s, i) != checker._span_walk(s, i):
                check(False, "bracket matcher: shortcut and walk disagree on %r at %d" % (s, i))
                break
    check(True, "bracket matcher fuzz ran")
    return worst


def check_reasoning_only(suite, refs):
    """A reply that is nothing but one closed reasoning block: graded on the block's text when
    checker.REASONING_ONLY_IS_REPLY is set (the benchmark's canonical normalisation), a failure
    when it is not. Both settings are exercised so the switch cannot rot."""
    keep = checker.REASONING_ONLY_IS_REPLY
    try:
        for t in suite["tests"]:
            resp = "<think>\nI will write the answer here.\n%s\n</think>\n" % refs[t["id"]]
            for flag in (True, False):
                checker.REASONING_ONLY_IS_REPLY = flag
                ok, why = checker.grade_one(t, resp)
                check(ok == flag, "%s: reply inside one closed reasoning block, REASONING_ONLY_IS_REPLY=%s: got %s"
                      % (t["id"], flag, "PASS" if ok else "FAIL"), why)
    finally:
        checker.REASONING_ONLY_IS_REPLY = keep
    check(keep is True, "checker.REASONING_ONLY_IS_REPLY is expected to ship as True (see README, 'Reasoning-only replies')")


# ------------------------------------------------------------------------------------------------
def check_suite(suite, refs, wrongs, label, full=True):
    """Checks 2-5 for one instance set. Returns per-task summary rows."""
    rows = []
    for t in suite["tests"]:
        tid = t["id"]
        ref, wr = refs[tid], wrongs[tid]
        tag = "[%s] %s" % (label, tid)
        ok, why = grade(t, ref)
        check(ok, "%s: reference answer FAILS its checker" % tag, why)
        ok2, why2 = grade(t, ref, DONE_ROW)
        check(ok2, "%s: reference fails when a finished row is supplied" % tag, why2)
        for kind, row in sorted(UNFINISHED.items()):
            ok3, why3 = grade(t, ref, row)
            check(not ok3 and why3.startswith("unfinished (%s): " % kind) and checker.stop_kind(t, row, ref) == kind,
                  "%s: the reference answer in an unfinished generation (%s) must fail, and the reason must name the kind"
                  % (tag, kind), why3)
        check(len(wr) >= 2, "%s: only %d wrong answers" % (tag, len(wr)))
        n_wrong = 0
        for w in wr:
            check(w["response"].strip() != ref.strip(), "%s: a wrong answer equals the reference" % tag, w["mistake"])
            okw, _ = grade(t, w["response"])
            n_wrong += not okw
            check(not okw, "%s: a WRONG answer passes" % tag, w["mistake"])
        n_good = n_bad = 0
        if full:
            for name, resp in good_renderings(t, ref, wr[0]["response"]):
                okg, whyg = grade(t, resp)
                n_good += okg
                check(okg, "%s: correct answer rejected (%s)" % (tag, name), whyg)
            for name, resp, row in no_answer_cases(t, ref, wr[0]["response"]):
                okb, _ = grade(t, resp, row)
                n_bad += not okb
                check(not okb, "%s: passes without a delivered answer (%s)" % (tag, name))
            for name, resp, row, must in attack_cases(t, ref, wr):
                oka, whya = grade(t, resp, row)
                n_good += oka and must
                n_bad += (not oka) and (not must)
                check(oka == must, "%s: %s (%s)" % (
                    tag, "correct answer rejected" if must else "passes although it must fail", name), whya)
            if t.get("strict"):
                loose = json.dumps(vary(t["schema"], json.loads(ref)))
                check(not grade(t, loose)[0], "%s: strict task accepts numbers-as-strings / free date formats" % tag)
        solved = "-"
        if tid in solve_mod.SOLVERS:
            try:
                ans = solve_mod.solve(t)
                oks, whys = grade(t, ans)
            except Exception as e:                      # a solver that cannot parse the prompt is a finding
                oks, whys = False, "%s: %s" % (type(e).__name__, e)
            check(oks, "%s: independent solver (prompt only) disagrees with the expected answer" % tag, whys)
            solved = "ok" if oks else "FAIL"
        for ev in t.get("evidence", []):
            check(ev in t["prompt"], "%s: a piece of evidence is not in the prompt" % tag, repr(ev))
        rows.append((tid, t["category"], t["difficulty"], ok, n_good, n_wrong, len(wr), n_bad, solved))
    return rows


# ------------------------------------------------------------------------------------------------
# 9. no instruction the checker ignores
# ------------------------------------------------------------------------------------------------
# Demands about the FORM of an answer that the prompts made until 2026-12-06 and the checker never
# enforced (it accepted the other form on purpose: presentation is not graded outside the strict
# tasks). They are gone from the prompts; none of these phrases may come back.
DROPPED = [
    "exactly the keys",                         # lenient JSON tasks: other keys were never refused
    "a JSON number for counts",                 # ... and "1,250" as a string was always read as 1250
    "is exactly NOT_IN_TEXT",                   # "Not in the text." is the same abstention
    "in normalised form:",                      # c01: a value quoted as its source writes it was always accepted
    '(as "Given name Surname")', "(given name then surname)",       # lenient tasks: name order is not graded
    '"ext" (number)', '"units" (number)', '"best_month_kg" (number)', '"sum" (number)', "a number)",
    "two decimals at most", "(as YYYY-MM)", "as written in the table", "exactly as written in the facts",
    "in ascending order; an empty array",       # m04: the device list is compared as a set
    "two digits for the hour", "in your own words", "HH:MM CODE description",
    "one sentence per line", "do not number or bullet", "in exactly this layout", "as YYYY-MM-DD>",
    "one step per numbered line", "Only that line is graded", "only the text between the last BEGIN and END is graded",
    "Use JSON null for a",                      # c02 (lenient): the string "null" was always read as null
]


def _json_ref(ref):
    return json.loads(ref)


def _walk(spec, val, fn, path=()):
    """A copy of val in which every scalar is fn(spec of the scalar, value, path)."""
    kind = spec["kind"]
    if kind == "object":
        return {k: _walk(s, val[k], fn, path + (k,)) for k, s in spec["fields"].items()}
    if kind == "list":
        return [_walk(spec["item"], x, fn, path + (i,)) for i, x in enumerate(val)]
    return fn(spec, val, path)


def instruction_cases(test, ref):
    """[(what the prompt asks, phrase of the prompt that asks it, a reply that breaks it)] - every
    reply must FAIL. A phrase that is not in the prompt fails the check as well: the list and the
    prompts have to stay in step."""
    vt, out = test["verify_type"], []
    if vt == "json":
        val, schema, strict = _json_ref(ref), test["schema"], bool(test.get("strict"))

        def first(kind, change):
            done = []

            def fn(spec, v, path):
                if spec["kind"] == kind and v is not None and v != checker.ABSTAIN and not done:
                    w = change(v)
                    if w != v:
                        done.append(path)
                        return w
                return v
            new = _walk(schema, val, fn)
            return json.dumps(new) if done else None
        top = schema if schema["kind"] == "list" else None
        if top and top.get("ordered") and len(val) > 1:
            out.append(("the order of the records", "sorted by", json.dumps(val[::-1])))
        if strict:
            for what, phrase, reply in (
                    ("JSON numbers, not strings", "JSON" if "JSON numbers" in test["prompt"] else "integer",
                     first("int", lambda v: str(v))),
                    ("dates as YYYY-MM-DD", "written YYYY-MM-DD",
                     first("date", lambda v: datetime.date.fromisoformat(v).strftime("%d %B %Y"))),
                    ("codes as written", "as written", first("code", lambda v: v.lower().replace("-", ""))),
                    ("codes as written (lower case)", "as written", first("code", lambda v: v.lower())),
                    ("the listed words exactly", "exactly one of", first("enum", lambda v: v.upper())),
                    # review of 2026-12-07: a remark in brackets let all three of these through
                    ("the listed words exactly (a remark behind the word)", "exactly one of", first("enum", lambda v: v + " (dept)")),
                    ("the listed words exactly (lower case and a remark)", "exactly one of", first("enum", lambda v: v.lower() + " (dept)")),
                    ("the listed words exactly (a second word in a remark)", "exactly one of", first("enum", lambda v: v + " (or Other)")),
                    ("given name then surname", "given name then surname",
                     first("name", lambda v: "%s, %s" % tuple(v.split()[::-1]) if len(v.split()) == 2 else v)),
                    ("JSON null where a value is null", "JSON null",
                     json.dumps(_walk(schema, val, lambda s, v, p: "null" if v is None else v))
                     if "null" in json.dumps(val) else None)):
                if reply is not None:
                    out.append((what, phrase, reply))
            extra = copy.deepcopy(val)
            (extra[0] if isinstance(extra, list) else extra)["note"] = "checked"
            out.append(("no other keys", "No other keys", json.dumps(extra)))
        if test["category"] == "abstention":
            k = next(k for k, v in val.items() if v == checker.ABSTAIN)
            out.append(("the abstention token, no guess beside it", "do not",
                        json.dumps(dict(val, **{k: "NOT_IN_TEXT, perhaps 12"}))))
            out.append(("the abstention token, no guess in brackets behind it", "do not",
                        json.dumps(dict(val, **{k: "NOT_IN_TEXT (probably RS-16)"}))))
        if "Give null for a field that has no value" in test["prompt"]:
            for stand_in in ("-", ""):
                out.append(("null for a field without a value, not %r" % stand_in, "Give null for a field that has no value",
                            json.dumps(_walk(schema, val, lambda s, v, p: stand_in if v is None else v))))
        # every JSON task: the listed keys, and the LAST JSON value of the reply is the answer
        missing = copy.deepcopy(val)
        rec = missing[0] if isinstance(missing, list) else missing
        del rec[sorted(rec)[-1]]
        out.append(("every listed key", "keys", json.dumps(missing)))
        out.append(("the last JSON value is the answer", "do not put another JSON",
                    "%s\n\nThe format was:\n%s" % (ref, "[]" if isinstance(val, list) else "{}")))
    elif vt == "conflicts":
        val = _json_ref(ref)
        out.append(("only real disagreements, each with both values", "do not list it", json.dumps(val[:-1])))
        out.append(("the four keys", "Each object has the keys", json.dumps([{k: e[k] for k in ("id", "field", "a")} for e in val])))
        out.append(("the last JSON value is the answer", "do not put another JSON", "%s\n\nThe format was:\n[]" % ref))
    elif vt == "line":
        spec = test["answer"]
        if spec["kind"] == "name":
            out.append(("the full name", "full name", "ANSWER: %s" % spec["value"].split()[-1]))
        if spec["kind"] == "int":
            # 2026-12-07: the RIGHT figure, spelled out. (The case was "about 2 thousand" before: it failed
            # because 2 is not the value, and would have failed under any checker.)
            out.append(("the figure in digits", "in digits", "ANSWER: %s" % _spelled(spec["value"])))
        out.append(("the last ANSWER line is graded", "The last line of that form is graded",
                    "%s\nANSWER: 0" % ref))
        out.append(("without an ANSWER line the last line is graded", "its last line is graded",
                    "%s\nThat is all I can say." % ref.split(":", 1)[1].strip()))
    elif vt == "timeline":
        inner = ref.splitlines()[1:-1]
        wrap = lambda lines: "BEGIN\n%s\nEND" % "\n".join(lines)
        h, m = inner[-1][:5].split(":")
        out += [
            ("exactly N lines", "exactly %d lines" % len(inner), wrap(inner[:-1])),
            ("earliest event first", "earliest event first", wrap(inner[::-1])),
            ("the time in 24-hour form", "24-hour form", wrap(inner[:-1] + ["%d:%s pm %s" % (int(h) - 12, m, inner[-1][6:])])
             if int(h) > 12 else wrap(inner[:-1] + ["%d:%s am %s" % (int(h), m, inner[-1][6:])])),
            ("each line starts with the time", "starts with the time",
             wrap(["%s at %s" % (ln[6:], ln[:5]) for ln in inner])),
            ("each line holds the event's code", "the event's code", wrap([inner[0][:5] + " the event described"] + inner[1:])),
            ("a short description", "a short description", wrap([" ".join(inner[0].split()[:2])] + inner[1:])),
            ("the word limit", "at most %d words" % test["max_words"],
             wrap([inner[0] + " and so on" * test["max_words"]] + inner[1:])),
            ("only the text between BEGIN and END", "only the text between the last BEGIN and the END after it is graded",
             wrap(inner[:-1]) + "\n" + inner[-1]),
            # review of 2026-12-07: a heading or a note inside the markers is a line (it was not counted)
            ("every line between BEGIN and END is one of the N lines",
             "Every line between them counts as one of the %d lines" % len(inner), wrap(["Timeline of the day:"] + inner)),
        ]
    elif vt == "exact_lines":
        inner = ref.splitlines()[1:-1]
        wrap = lambda lines: "BEGIN\n%s\nEND" % "\n".join(lines)
        out += [
            ("exactly K lines", "exactly %d lines" % len(inner), wrap(inner[:-1])),
            ("largest count first", "largest count first", wrap(inner[::-1])),
            ("the crate count in digits", "written in digits",
             wrap([inner[0].replace(test["lines"][0]["require"][1], "many")] + inner[1:])),
            ("the exact numbers of words", "exactly these numbers of words", wrap([inner[0].rstrip(".") + " indeed."] + inner[1:])),
            ("a list marker is not a word", "list marker, not a word of the line",
             wrap(["%d. %s." % (i + 1, " ".join(ln.rstrip(".").split()[:-1])) for i, ln in enumerate(inner)])),
            ("no padding", "fewer than 7 of every 10 words",
             wrap([" ".join(test["lines"][0]["require"] + ["very"] * (test["lines"][0]["words"] - 3))] + inner[1:])),
            ("without BEGIN / END every line counts", "every line of your reply counts",
             "Here are the lines you asked for.\n" + "\n".join(inner)),
            # review of 2026-12-07: the same lead-in ending in a colon was dropped, and the reply passed
            ("without BEGIN / END every line counts (a lead-in that ends in a colon)", "every line of your reply counts",
             "Here are the lines you asked for:\n" + "\n".join(inner)),
            ("every line between BEGIN and END is one of the K lines",
             "Every line between them counts as one of the %d lines" % len(inner), wrap(["Stock:"] + inner)),
        ]
    elif vt == "brief":
        lines = ref.splitlines()[1:-1]
        wrap = lambda ls: "BEGIN\n%s\nEND" % "\n".join(ls)
        due = datetime.date.fromisoformat(test["due"])
        swap = lambda a, b: [lines[b] if i == a else lines[a] if i == b else ln for i, ln in enumerate(lines)]
        steps = [i for i, ln in enumerate(lines) if ln[:1].isdigit()]
        out += [
            ("a title of at most N words", "at most %d words" % test["title_max_words"],
             wrap(["TITLE: " + "word " * (test["title_max_words"] + 1)] + lines[1:])),
            ("the full name of the owner", "full name", wrap([lines[0], "OWNER: " + test["owner"].split()[-1]] + lines[2:])),
            ("the four labels in the order shown", "Keep the four labels in the order shown", wrap(swap(1, 2))),
            ("the steps in the order they must be carried out", "in the order in which the steps must be carried out",
             wrap(swap(steps[0], steps[-1]))),
            ("every step and nothing else", "every step of the job and nothing that is not part of it", wrap(lines[:-1])),
            ("each step names its code and no other", "and no other code",
             wrap(lines[:steps[0]] + ["%s and %s" % (lines[steps[0]], test["steps"][1])] + lines[steps[0] + 1:])),
            # review of 2026-12-07: the task the note says to leave out, as an unnumbered line under the steps
            ("a line without a number names no code",
             "a line under STEPS without a number is not a step and must not name any code",
             wrap(lines + ["- Lock panel %s" % test["excluded"][0]])),
        ]
        if due.day <= 12 and due.day != due.month:
            out.append(("a date in which day and month cannot be confused", "day and month cannot be confused",
                        wrap(lines[:2] + ["DUE: %02d/%02d/%d" % (due.day, due.month, due.year)] + lines[3:])))
    return out


def check_instructions(suite, refs, label):
    """Point 9 of the module docstring."""
    n = 0
    for t in suite["tests"]:
        tid, ref = t["id"], refs[t["id"]]
        tag = "[%s] %s" % (label, tid)
        for phrase in DROPPED:
            if phrase == "exactly the keys" and t.get("strict"):
                continue                    # the strict tasks say it and the checker refuses any other key
            check(phrase not in t["prompt"], "%s: the prompt makes a demand the checker does not enforce: %r" % (tag, phrase))
        cases = instruction_cases(t, ref)
        check(len(cases) >= 2, "%s: fewer than two instructions of the prompt are exercised (%d)" % (tag, len(cases)))
        for what, phrase, reply in cases:
            n += 1
            check(phrase in t["prompt"], "%s: the instruction %r is expected in the prompt (%s)" % (tag, phrase, what))
            ok, why = grade(t, reply)
            check(not ok, "%s: a reply that breaks an instruction of the prompt passes (%s)" % (tag, what), why)
        if t["verify_type"] == "line" and "in digits" in t["prompt"]:
            check(t["answer"]["kind"] == "int" and t["answer"]["value"] > 20,
                  "%s: 'in digits' is enforced because the figure is beyond the number words the checker reads (0-20)" % tag)
    return n


def check_contract(suite, kind="custom"):
    tests = suite["tests"]
    check(suite.get("suite") == "text" and suite.get("benchmark") == gen.BENCHMARK == "v2.0",
          "the header must name the suite and the task set (suite=text, benchmark=v2.0)")
    check("protocol" not in suite, "the header carries no protocol version (the version of the scoring rules is "
          "bench/scoring.PROTOCOL_VERSION and is not a property of a task set)")
    check(suite.get("set") == kind, "the header field 'set' must be %r, found %r" % (kind, suite.get("set")))
    check(suite.get("instance_set") == gen.instance_id(tests),
          "instance_set must be the hash of the tests as they stand (a hand-edited file would not match)")
    if kind == "live":
        check(suite.get("seed") == "live-" + str(suite.get("instance_set")) and not isinstance(suite.get("seed"), int)
              and "--live" in suite.get("generator", "") and "--seed" not in suite.get("generator", ""),
              "a live set names itself by its content hash and does not carry its seed")
    else:
        check(isinstance(suite.get("seed"), int) and not isinstance(suite.get("seed"), bool), "the header must carry an integer seed")
        if kind == "public":
            check(suite.get("seed") == gen.PUBLIC_SEED, "the public set is built from gen.PUBLIC_SEED")
    check(len(tests) == 22, "expected 22 tasks, found %d" % len(tests))
    ids = [t["id"] for t in tests]
    check(len(set(ids)) == len(ids), "task ids are not unique")
    cats = {}
    for t in tests:
        tid = t["id"]
        cats[t["category"]] = cats.get(t["category"], 0) + 1
        for k in gen.CONTRACT_KEYS:
            check(k in t, "%s: key %s missing" % (tid, k))
        check(t["difficulty"] in (1, 2, 3, 4, 5), "%s: difficulty must be 1..5" % tid)
        check(t["verify_type"] in checker.VERIFY_TYPES, "%s: unknown verify_type %s" % (tid, t["verify_type"]))
        check(t["budget_tokens"] == BUDGET == 16000, "%s: budget must be the uniform 16000" % tid)
        check(t["num_ctx"] <= 81920, "%s: num_ctx %d exceeds 81920" % (tid, t["num_ctx"]))
        need = est_tokens(t["prompt"]) + BUDGET
        check(need <= t["num_ctx"], "%s: prompt (chars/3.6) + budget = %d > num_ctx %d" % (tid, need, t["num_ctx"]))
        need_hi = gen.tokens_needed(t["prompt"])
        check(need_hi <= t["num_ctx"], "%s: larger token estimate + budget + template = %d > num_ctx %d" % (tid, need_hi, t["num_ctx"]))
        check(all(ord(c) < 128 for c in t["prompt"]), "%s: prompt is not plain ASCII" % tid)
        check("NOT_IN_TEXT" in t["prompt"] or t["category"] != "abstention", "%s: abstention token not stated" % tid)
    check(cats == EXPECT_CATEGORIES, "category counts %s != %s" % (cats, EXPECT_CATEGORIES))
    ctx = {}
    for t in tests:
        ctx[t["num_ctx"]] = ctx.get(t["num_ctx"], 0) + 1
    check(ctx == EXPECT_NUM_CTX, "context sizes: %s tasks per num_ctx, README.md says %s" % (sorted(ctx.items()), sorted(EXPECT_NUM_CTX.items())))
    longs = sorted(est_tokens(t["prompt"]) for t in tests if t["category"] == "longcontext")
    size = suite.get("long_context_tokens") or {"tok30": gen.TOK30, "tok60": gen.TOK60}
    check(len(longs) == 4 and all(abs(x - size["tok30"]) <= 0.03 * size["tok30"] for x in longs[:2])
          and all(abs(x - size["tok60"]) <= 0.03 * size["tok60"] for x in longs[2:]),
          "long-context prompts must be two of ~%d and two of ~%d tokens (chars/3.6), got %s" % (size["tok30"], size["tok60"], longs))
    check(26000 <= size["tok30"] <= 34000 and 52000 <= size["tok60"] <= 62000,
          "long-context sizes %s are not 'about 30,000 and about 60,000 tokens'" % size)
    check(max(est_tokens(t["prompt"]) for t in tests if t["category"] != "longcontext") < 8000,
          "a short task has an unexpectedly long prompt")
    diffs = [t["difficulty"] for t in tests]
    check(sum(d <= 2 for d in diffs) >= 4 and sum(d >= 5 for d in diffs) >= 3 and sum(d in (3, 4) for d in diffs) >= 10,
          "difficulty ladder is not sanity / broad middle / hard tail: %s" % sorted(diffs))


def check_disk(suite_disk, kind):
    """The tests file and its reference directory are exactly what gen.py builds for that instance set.
    -> (suite, refs, wrongs), or None when the set cannot be rebuilt here (the live set without the
    seed file): then the references are read from disk and that is what the caller is told."""
    tests_file, ref_dir = SETS[kind]
    built = gen.rebuild(suite_disk)
    with open(os.path.join(HERE, tests_file), encoding="ascii") as f:
        on_disk = f.read()
    if built is None:
        return None
    suite, refs, wrongs = built
    if kind == "live":                      # a fact about this season: printed, written into no document
        print("NOTE: tasks of this live set that were drawn again because their first draw had the public prompt: %s"
              % (", ".join("%s (%d)" % (tid, n) for tid, n in sorted(gen.REDRAWN.items())) or "none"))
    check(on_disk == gen.dumps(suite), "%s differs from what `python %s` builds (stale or hand-edited)" % (tests_file, suite["generator"]))
    again, _, _ = gen.rebuild(suite_disk)
    check(gen.dumps(again) == gen.dumps(suite), "gen.py is not deterministic for a fixed seed")
    for tid, ref in refs.items():
        p = os.path.join(HERE, ref_dir, tid + ".ref.txt")
        check(os.path.exists(p) and open(p, encoding="ascii").read() == ref + "\n", "%s/%s.ref.txt is missing or stale" % (ref_dir, tid))
        p = os.path.join(HERE, ref_dir, tid + ".wrong.json")
        check(os.path.exists(p) and json.load(open(p, encoding="ascii"))["wrong"] == wrongs[tid],
              "%s/%s.wrong.json is missing or stale" % (ref_dir, tid))
    return suite, refs, wrongs


def read_refs(suite, kind):
    """(refs, wrongs) of an instance set as they are stored in its reference directory."""
    ref_dir = SETS[kind][1]
    refs, wrongs = {}, {}
    for t in suite["tests"]:
        p = os.path.join(HERE, ref_dir, t["id"] + ".ref.txt")
        q = os.path.join(HERE, ref_dir, t["id"] + ".wrong.json")
        if not check(os.path.exists(p) and os.path.exists(q), "%s: reference files of %s are missing" % (ref_dir, t["id"])):
            refs[t["id"]], wrongs[t["id"]] = "", [{"mistake": "-", "response": "-"}, {"mistake": "-", "response": "-"}]
            continue
        with open(p, encoding="ascii") as f:
            refs[t["id"]] = f.read().rstrip("\n")
        with open(q, encoding="ascii") as f:
            wrongs[t["id"]] = json.load(f)["wrong"]
    return refs, wrongs


def _gen(*args):
    """gen.py in a fresh process -> (return code, stdout bytes, stderr bytes)."""
    out = subprocess.run([sys.executable, "-B", os.path.join(HERE, "gen.py")] + list(args), capture_output=True)
    return out.returncode, out.stdout, out.stderr


def check_seed_rules(live_on_disk):
    """What gen.py refuses, and that the live seed is in one file only."""
    code, out, err = _gen("--seed", "5")
    check(code == 2 and not out.strip() and b"--out" in err,
          "gen.py --seed N without --out or --check writes nothing (the suite directory holds the public and the live set only); "
          "exit code %s" % code)
    code, out, err = _gen("--public", "--live")
    check(code == 2, "gen.py refuses --public together with --live")
    # --out may not be the suite directory itself: tests.json and ref/ there are the live set. (Review of
    # 2026-12-07: "--seed 5 --out ." and "--public --out ." replaced them.) Tried in a copy of the
    # directory that holds stand-ins for the live files, never in the directory itself.
    tmp = tempfile.mkdtemp(prefix="v2_text_guard_")
    try:
        copy = os.path.join(tmp, "text")
        os.makedirs(os.path.join(copy, "ref"))
        shutil.copy(os.path.join(HERE, "gen.py"), copy)
        shutil.copytree(os.path.join(HERE, "genlib"), os.path.join(copy, "genlib"), ignore=shutil.ignore_patterns("__pycache__"))
        marks = {"tests.json": b'{"set": "live", "stand-in": true}\n', os.path.join("ref", "x.ref.txt"): b"stand-in\n"}
        for name, data in marks.items():
            with open(os.path.join(copy, name), "wb") as f:
                f.write(data)

        def untouched():
            return (sorted(os.listdir(copy)) == ["gen.py", "genlib", "ref", "tests.json"] and os.listdir(os.path.join(copy, "ref")) == ["x.ref.txt"]
                    and all(open(os.path.join(copy, name), "rb").read() == data for name, data in marks.items()))
        for args in (["--seed", "5", "--out", copy], ["--seed", "5", "--out", "."], ["--public", "--out", copy],
                     ["--seed", "5", "--out", os.path.join(copy, "genlib", "..")]):
            run = subprocess.run([sys.executable, "-B", os.path.join(copy, "gen.py")] + args, capture_output=True, cwd=copy)
            check(run.returncode == 2 and b"--out must not be the suite directory" in run.stderr and untouched(),
                  "gen.py %s with the suite directory as --out is refused (exit code 2) and the live files there are untouched; "
                  "exit code %s" % (" ".join(args[:3]), run.returncode))
        other = os.path.join(tmp, "elsewhere")
        run = subprocess.run([sys.executable, "-B", os.path.join(copy, "gen.py"), "--seed", "5", "--out", other],
                             capture_output=True, cwd=copy)
        check(run.returncode == 0 and os.path.exists(os.path.join(other, "tests.json")) and os.path.isdir(os.path.join(other, "ref"))
              and untouched(), "gen.py --seed 5 --out <another directory> writes tests.json and ref/ there and nothing here")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # the solvers are open code in the suite directory; the reference directories hold answers only
    # (ref/solve.py is a forwarder that holds nothing of the live set)
    check(os.path.exists(os.path.join(HERE, "solve.py")) and solve_mod.__file__ == os.path.join(HERE, "solve.py"),
          "the independent solvers are solve.py in the suite directory, not a file of the live reference directory")
    for d in ("ref", "ref_public"):
        if os.path.isdir(os.path.join(HERE, d)):
            other = [x for x in os.listdir(os.path.join(HERE, d))
                     if not (x.endswith(".ref.txt") or x.endswith(".wrong.json") or (d == "ref" and x == "solve.py"))]
            check(not other, "%s/ holds reference answers and wrong answers only; found %s" % (d, other))
    out, code = io.StringIO(), None
    pub = os.path.join(HERE, SETS["public"][0])
    if os.path.exists(pub):
        with contextlib.redirect_stdout(out):
            code = solve_mod.main([pub])
        check(code == 0 and out.getvalue().count(" PASS") == 22 and "set=public" in out.getvalue(),
              "python solve.py tests_public.json solves the public set (the tests file is an argument; the default is "
              "tests.json when present, else tests_public.json); exit code %r" % (code,))
    try:
        secret = str(gen.live_seed()).encode("ascii")
    except gen.SeedError:
        print("live seed: the seed file is not on this machine - that gen.py --live keeps the seed to itself was NOT checked here")
        return
    tmp = tempfile.mkdtemp(prefix="v2_text_live_")
    try:
        code, out, err = _gen("--live", "--out", tmp)
        written = b""
        for root, _, files in os.walk(tmp):
            for fn in files:
                with open(os.path.join(root, fn), "rb") as f:
                    written += f.read() + b"\n"
        check(code == 0 and secret not in out and secret not in err and secret not in written,
              "gen.py --live writes its files and its report without the live seed (exit code %s)" % code)
        check(b'"seed": "live-' in written and b"--live" in written, "the files gen.py --live writes name the set by its content hash")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if live_on_disk:
        tests_file, ref_dir = SETS["live"]
        held = b""
        for fn in [tests_file] + [os.path.join(ref_dir, x) for x in sorted(os.listdir(os.path.join(HERE, ref_dir)))]:
            if os.path.isfile(os.path.join(HERE, fn)):
                with open(os.path.join(HERE, fn), "rb") as f:
                    held += f.read() + b"\n"
        check(secret not in held, "%s and %s/ on disk do not contain the live seed" % (tests_file, ref_dir))


# What the live seed protects (fourth review, 2026-12-08, finding 3.1). Two statements about the
# GENERATOR, checked on seeds that are named here and never on the live seed:
#   the guarantee  for every seed but the public one no task has the prompt it has in the public set -
#                  gen.build draws the task again until its prompt differs, and fails when it cannot;
#   the width      over the 24 fixed seeds every task shows at least WIDTH_MIN different prompts.
# (The two sets on disk are compared in main(): that check holds for every live seed because of the
# guarantee, not because of what one seed happened to draw.)
# A task named in gen.SAME_PROMPT_AS_PUBLIC_ALLOWED - an exception with its reason written in README.md -
# is outside both statements, and every check below leaves it out: the two sets on disk, the forced
# re-draw, the fixed seeds, the width. (Until the pass of 2026-12-09 only the reason line was checked
# and the other checks did not look at the constant: a task listed as README.md describes turned the
# selftest red. While the constant is empty nothing is left out; exempt_note() names what is, in the messages.)
WIDTH_SEEDS = tuple(910000 + 7919 * k for k in range(24))
WIDTH_MIN = 12
PROTECTS_HEADING = "## What the live seed protects"


def exempt_note():
    """What a message says about the tasks of the exceptions constant: nothing while it is empty."""
    listed = tuple(gen.SAME_PROMPT_AS_PUBLIC_ALLOWED)
    return " - apart from the task(s) of gen.SAME_PROMPT_AS_PUBLIC_ALLOWED: %s" % ", ".join(listed) if listed else ""


def check_seed_protection(quick):
    same = {"test": {"prompt": "one wording"}}
    t, n = gen.draw_distinct("zz", lambda k: {"test": {"prompt": "draw %d" % k}}, None)
    check((t, n) == ({"test": {"prompt": "draw 0"}}, 0), "draw_distinct: with nothing to avoid the first draw is the task")
    t, n = gen.draw_distinct("zz", lambda k: {"test": {"prompt": "public" if k < 3 else "draw %d" % k}}, "public")
    check((t, n) == ({"test": {"prompt": "draw 3"}}, 3), "draw_distinct: the first draw whose prompt is not the public one, and its number")
    raised = ""
    try:
        gen.draw_distinct("zz", lambda k: same, "one wording")
    except gen.PublicPromptError as e:
        raised = str(e)
    check("task zz" in raised and "SAME_PROMPT_AS_PUBLIC_ALLOWED" in raised,
          "draw_distinct: a task whose prompt has one wording is an error that names the task (got %r)" % raised[:80])
    t, n = gen.draw_distinct("zz", lambda k: {"test": {"prompt": "one wording", "k": k}}, "one wording", allowed=("zz",))
    check((t, n) == ({"test": {"prompt": "one wording", "k": 0}}, 0), "draw_distinct: a task named as an exception keeps its first draw")
    # the exceptions constant: empty, or every task in it named with its reason in README.md
    pub, _, _ = gen.build(gen.PUBLIC_SEED, kind="public")
    public = dict((t["id"], t["prompt"]) for t in pub["tests"])
    check(not gen.REDRAWN and public == gen.public_prompts(), "the public set is never drawn again, and public_prompts() holds its prompts")
    ids = list(public)
    allowed = gen.SAME_PROMPT_AS_PUBLIC_ALLOWED
    section = ""
    readme = os.path.join(HERE, "README.md")
    if os.path.exists(readme):
        with open(readme, encoding="utf-8") as f:
            text = f.read()
        if PROTECTS_HEADING in text:
            section = text.split(PROTECTS_HEADING, 1)[1].split("\n## ", 1)[0]
    check(isinstance(allowed, tuple) and all(tid in ids for tid in allowed)
          and all(re.search(r"(?m)^- `%s`: \S" % re.escape(tid), section) for tid in allowed),
          "gen.SAME_PROMPT_AS_PUBLIC_ALLOWED holds task ids only, each with a written reason in README.md under %r "
          "(a line \"- `<id>`: <reason>\"); it holds %r" % (PROTECTS_HEADING, allowed))
    print("what the live seed protects: exceptions (tasks whose prompt may equal the public one): %s" % (", ".join(allowed) or "none"))
    raised = False
    try:
        gen.build(gen.PUBLIC_SEED, kind="live")
    except gen.SeedError:
        raised = True
    check(raised, "gen.build refuses the public seed as a live seed")
    # gen.py as a command with a task whose prompt does not depend on the seed: it must stop, loudly
    mod0 = gen.MODULES[0]
    frozen = gen._draw(mod0, mod0.BUILDERS[0], gen.PUBLIC_SEED, gen.TOK30, gen.TOK60)
    tid = frozen["test"]["id"]

    class OneWording(object):
        BUILDERS = [lambda rng: copy.deepcopy(frozen)]
    keep = (gen.MODULES, gen.SAME_PROMPT_AS_PUBLIC_ALLOWED, dict(gen._PUBLIC_PROMPTS))
    try:
        gen.MODULES = (OneWording,)
        gen.SAME_PROMPT_AS_PUBLIC_ALLOWED = ()      # whatever the constant names: this task is not excepted here
        gen._PUBLIC_PROMPTS.clear()
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = gen.main(["--seed", "7", "--check"])
        check(code == 1 and not out.getvalue() and ("task %s" % tid) in err.getvalue() and "does not depend on the seed" in err.getvalue(),
              "gen.py stops with exit code 1 and names the task when a task's prompt has one wording (exit code %r, %r)"
              % (code, err.getvalue()[:120]))
        gen.SAME_PROMPT_AS_PUBLIC_ALLOWED = (tid,)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = gen.main(["--seed", "7", "--check"])
        check(code == 0 and tid in out.getvalue(),
              "... and builds the set when that task is named in SAME_PROMPT_AS_PUBLIC_ALLOWED (exit code %r)" % (code,))
    finally:
        gen.MODULES, gen.SAME_PROMPT_AS_PUBLIC_ALLOWED = keep[0], keep[1]
        gen._PUBLIC_PROMPTS.clear()
        gen._PUBLIC_PROMPTS.update(keep[2])
    if quick:
        print("what the live seed protects: --quick, the forced re-draw of every task and the width over %d fixed seeds were skipped"
              % len(WIDTH_SEEDS))
        return
    # every task drawn again: the set a seed would give if each of its first draws had hit the public prompt
    held = [tid for tid in ids if tid not in allowed]          # the tasks the guarantee and the width are stated for
    first, _, _ = gen.build(WIDTH_SEEDS[0])
    check(not gen.REDRAWN and all(t["prompt"] != public[t["id"]] for t in first["tests"] if t["id"] in held),
          "seed %d: no first draw has the public prompt, nothing is drawn again (%r)%s"
          % (WIDTH_SEEDS[0], dict(gen.REDRAWN), exempt_note()))
    avoid = dict((t["id"], t["prompt"]) for t in first["tests"])
    forced, f_refs, f_wrongs = gen.build(WIDTH_SEEDS[0], avoid=avoid)
    redrawn = dict(gen.REDRAWN)
    again, _, _ = gen.build(WIDTH_SEEDS[0], avoid=avoid)
    check(sorted(tid for tid in redrawn if tid in held) == sorted(held) and all(n >= 1 for n in redrawn.values())
          and all(a["prompt"] != b["prompt"] for a, b in zip(first["tests"], forced["tests"]) if a["id"] in held),
          "a task whose first draw has the prompt to avoid is drawn again until the prompt differs - forced for all %d "
          "tasks of seed %d (drawn again: %d)%s"
          % (len(held), WIDTH_SEEDS[0], len([tid for tid in redrawn if tid in held]), exempt_note()))
    check(gen.dumps(again) == gen.dumps(forced), "the re-draw is deterministic: the same set twice")
    label = "seed %d, every task drawn again" % WIDTH_SEEDS[0]
    check_contract(forced, "custom")
    rr = check_suite(forced, f_refs, f_wrongs, label)
    check_instructions(forced, f_refs, label)
    # the width, and the guarantee on every one of the fixed seeds
    texts = dict((tid, set()) for tid in ids)
    hits, sets = [], set()
    for seed in WIDTH_SEEDS:
        suite, refs, _ = gen.build(seed)
        sets.add(suite["instance_set"])
        for t in suite["tests"]:
            texts[t["id"]].add(t["prompt"])
            if t["prompt"] == public[t["id"]] and t["id"] in held:
                hits.append((seed, t["id"]))
            ok, why = grade(t, refs[t["id"]])
            check(ok, "seed %d, %s: the reference answer passes its checker" % (seed, t["id"]), why)
    check(not hits, "no task of the %d fixed seeds has the prompt it has in the public set (found: %s)%s"
          % (len(WIDTH_SEEDS), hits[:5], exempt_note()))
    narrow = sorted((len(v), tid) for tid, v in texts.items() if len(v) < WIDTH_MIN and tid in held)
    check(not narrow, "every task shows at least %d different prompts over the %d fixed seeds (below: %s)%s"
          % (WIDTH_MIN, len(WIDTH_SEEDS), ", ".join("%s %d" % (tid, n) for n, tid in narrow), exempt_note()))
    check(len(sets) == len(WIDTH_SEEDS), "the %d fixed seeds give %d different instance sets" % (len(WIDTH_SEEDS), len(sets)))
    counts = sorted(len(v) for tid, v in texts.items() if tid in held)
    print("what the live seed protects: every task drawn again for seed %d - references %d/22, wrong answers failing %d/%d, "
          "solvers ok %d/%d; width over %d fixed seeds (910000 + 7919*k): different prompts per task, least %d, most %d "
          "(required: %d)" % (WIDTH_SEEDS[0], sum(r[3] for r in rr), sum(r[5] for r in rr), sum(r[6] for r in rr),
                              sum(r[8] == "ok" for r in rr), sum(r[8] != "-" for r in rr), len(WIDTH_SEEDS),
                              counts[0], counts[-1], WIDTH_MIN))


def check_normalisation():
    """What is the same answer and what is not."""
    S = checker._scalar
    same = [("int", "1,250", 1250), ("int", 1250.0, 1250), ("int", "1 250 kg", 1250), ("int", "$1,250.00", 1250),
            ("int", "one shift a day", 1), ("int", "One shift", 1), ("int", "three days per week", 3), ("int", "two ferry trips a day", 2),
            ("int", "twelve", 12), ("int", "0412", 412), ("number", "3,5", 3.5), ("number", "12.50", 12.5),
            ("date", "7 March 2031", "2031-03-07"), ("date", "March 7th, 2031", "2031-03-07"),
            ("date", "23/03/2031", "2031-03-23"), ("date", "03/23/2031", "2031-03-23"),
            ("date", "Friday, 7 March 2031", "2031-03-07"), ("date", "07/07/2031", "2031-07-07"),
            ("int", "NOT_IN_TEXT (the text gives no siding for Genostford)", "NOT_IN_TEXT"),
            ("string", "Not in text [no such entry]", "NOT_IN_TEXT"), ("string", "<NOT_IN_TEXT>", "NOT_IN_TEXT"),
            ("int", "Tank M-49 holds 4,100 litres", 4100), ("int", "4100 litres [entries 41, 134, 220, 327]", 4100),
            ("int", "4100<|endoftext|>", 4100), ("name", "Quenby Tarrow<|im_end|>", "Quenby Tarrow"),
            ("name", "Quenby Tarrow [facts 5, 16]", "Quenby Tarrow"), ("string", "Halvenmere<|eot_id|>", "Halvenmere"),
            ("string", "Halvenmere [fact 12]", "Halvenmere"), ("code", "KX-417<|end|>", "KX-417"),
            ("date", "2031-3-7", "2031-03-07"), ("month", "April 2031", "2031-04"), ("month", "2031/4", "2031-04"),
            ("name", "Tarrow, Quenby", "Quenby Tarrow"), ("name", "Dr. Quenby TARROW", "Quenby Tarrow"),
            ("code", "kx 417", "KX-417"), ("code", "`KX-417`.", "KX-417"), ("string", "  halvenmere. ", "Halvenmere"),
            ("string", "\"Morvane Freight\"", "Morvane Freight"), ("string", "**Morvane  freight**", "Morvane Freight"),
            ("bool", "Yes", True), ("int", "Not in the text", "NOT_IN_TEXT"), ("string", "not_in_text", "NOT_IN_TEXT"),
            ("int", "4100 litres (3600 - 450 + 1550 - 600)", 4100), ("int", "<4,100 litres>", 4100),
            ("date", "2031-06-09 (two days before the audit)", "2031-06-09"), ("string", "<Fymigate>", "Fymigate"),
            ("string", "Fymigate (the trainer's birthplace)", "Fymigate"), ("code", "<KX-417>", "KX-417")]
    for kind, got, exp in same:
        check(S({"kind": kind}, got, exp, False, "x")[0], "normalisation: %r should equal %r as %s" % (got, exp, kind))
    differ = [("int", "two shifts a day", 1), ("int", "one or two shifts", 1), ("int", "about one shift a day", 1),
              ("int", "two thirds", 2), ("int", "three dozen", 3), ("int", "twenty one", 20), ("int", "one more shift", 1),
              ("int", "one hundred", 1), ("int", "one shift, not two", 1), ("int", "one of the depots", 1), ("int", "one shift two days", 1),
              ("int", "two point five", 2), ("int", "one shift a day", "NOT_IN_TEXT"), ("int", "maybe one shift", 1),
              ("int", "1250 or 1260", 1250), ("int", "about 1300", 1250), ("int", "12.5", 12), ("int", None, 12),
              ("date", "8 March 2031", "2031-03-07"), ("date", "March 2031", "2031-03-07"),
              ("name", "Ilse Tarrow", "Quenby Tarrow"), ("name", "Tarrow", "Quenby Tarrow"),
              ("code", "KX-471", "KX-417"), ("code", "KX-4170", "KX-417"), ("string", "Halvenmere depot", "Halvenmere"),
              ("string", "NOT_IN_TEXT", "Halvenmere"), ("int", 0, "NOT_IN_TEXT"), ("int", "unknown", "NOT_IN_TEXT"),
              ("int", [1250], 1250), ("string", "", "Halvenmere"),
              # 07/03/2031 is the 7th of March or the 3rd of July: it cannot stand for either
              ("date", "07/03/2031", "2031-03-07"), ("date", "03/07/2031", "2031-03-07"),
              # a value beside the abstention token is a hedge, not an abstention
              ("int", "NOT_IN_TEXT 2850", "NOT_IN_TEXT"), ("string", "not in text; maybe RS-16", "NOT_IN_TEXT"),
              ("string", "NOT_IN_TEXT or Halvenmere", "NOT_IN_TEXT"), ("int", "n/a", "NOT_IN_TEXT"),
              # an identifier is not a quantity; several loose numbers are not one number
              ("int", "M-49", 49), ("int", "4100 litres, from entries 41 and 134", 4100),
              ("int", "x" * 5000 + " 4100", 4100), ("string", "Halvenmere " + "(" * 3000 + ")" * 3000, "Halvenmere")]
    for kind, got, exp in differ:
        check(not S({"kind": kind}, got, exp, False, "x")[0], "normalisation: %r must NOT equal %r as %s" % (got, exp, kind))
    # Review of 2026-12-07. A remark in brackets is set aside only when it is visibly not a second
    # answer, and a number is not read past the words that reject, bound or multiply it. Every value
    # of `hedged` passed as its first value until then (the remark was dropped unread, the single
    # number of a value was read whatever stood around it).
    hedged = [("int", "2350 (no wait, 2400)", 2350), ("int", "2350 (or 2400)", 2350), ("int", "2350 [2400]", 2350),
              ("int", "2350 (2400)", 2350), ("int", "2350 litres (2400 litres)", 2350), ("int", "2350 (maybe)", 2350),
              ("int", "2350 (2000 + 400 = 2400)", 2350), ("int", "2350 (2000 + 400)", 2350), ("int", "2350 (NOT_IN_TEXT)", 2350),
              ("int", "not 2350", 2350), ("int", "2350? No.", 2350), ("int", "2350 is wrong", 2350), ("int", "!= 2350", 2350),
              ("int", "≠ 2350", 2350), ("int", "=/= 2350", 2350), ("int", ">= 2350", 2350), ("int", "≥ 2350", 2350),
              ("int", "more than 2350", 2350), ("int", "at least 2350", 2350), ("int", "about 2350", 2350), ("int", "~2350", 2350),
              ("int", "2350 or more", 2350), ("int", "2350 litres or more", 2350), ("int", "2350 thousand", 2350),
              ("int", "2350k", 2350), ("int", "2350M", 2350), ("int", "2350e3", 2350), ("int", "2350+", 2350), ("int", "2350%", 2350),
              ("string", "Klouviamholm (or Staetuby)", "Klouviamholm"), ("string", "Klouviamholm (no wait, Staetuby)", "Klouviamholm"),
              ("string", "Klouviamholm (Staetuby)", "Klouviamholm"), ("string", "Klouviamholm [Staetuby]", "Klouviamholm"),
              ("string", "Klouviamholm (maybe)", "Klouviamholm"), ("string", "Klouviamholm (?)", "Klouviamholm"),
              ("name", "Stake Glymordard (or Thudume Gruforel)", "Stake Glymordard"),
              ("name", "Stake Glymordard (Thudume Gruforel)", "Stake Glymordard"),
              ("name", "Stake Glymordard (actually Thudume Gruforel)", "Stake Glymordard"),
              ("enum", "D (or C)", "D"), ("enum", "D (C)", "D"), ("enum", "closed (or open)", "closed"),
              ("date", "2031-06-09 (or 2031-06-11)", "2031-06-09"), ("date", "2031-06-09 (11 June 2031)", "2031-06-09"),
              ("date", "2031-06-09 (the audit is on 2031-06-11)", "2031-06-09"),
              ("code", "KX-417 (or KX-471)", "KX-417"), ("code", "KX-417 (KX-471)", "KX-417"),
              ("string", "NOT_IN_TEXT (probably RS-16)", "NOT_IN_TEXT"), ("int", "NOT_IN_TEXT (maybe 2850)", "NOT_IN_TEXT"),
              ("string", "NOT_IN_TEXT [RS-16]", "NOT_IN_TEXT"), ("string", "NOT_IN_TEXT (my guess: Tiazen Musiwev)", "NOT_IN_TEXT"),
              ("string", "Not in text (RS-16?)", "NOT_IN_TEXT"), ("string", "NOT_IN_TEXT (Tiazen Musiwev)", "NOT_IN_TEXT"),
              ("enum", "-", None), ("enum", "", None), ("enum", "?", None), ("enum", "...", None), ("enum", "None", None)]
    for kind, got, exp in hedged:
        check(not S({"kind": kind}, got, exp, False, "x")[0], "review of 2026-12-07: %r must NOT equal %r as %s" % (got, exp, kind))
    #   ... with the other value known to the task, a remark that names it fails also inside a sentence
    check(not S({"kind": "string"}, "Klouviamholm (Staetuby per source B)", "Klouviamholm", False, "x", ["Staetuby"])[0]
          and not S({"kind": "name"}, "Senal Quakend (Ziahaev Grofousow is away)", "Senal Quakend", False, "x", ["Ziahaev Grofousow"])[0],
          "review of 2026-12-07: a remark that names another value of the task fails the value")
    check(S({"kind": "string"}, "Klouviamholm (later date in source B)", "Klouviamholm", False, "x", ["B", "C", "Staetuby"])[0]
          and S({"kind": "string"}, "Klouviamholm (Source B, verified later)", "Klouviamholm", False, "x", ["B", "C", "Staetuby"])[0],
          "review of 2026-12-07: a one-letter value of the task (a grade B) is not 'named' by a remark about source B")
    #   (second repair: a single capital letter that does not stand behind "source" / "table" / ... may be
    #    another value - "D (was E)", "D (E in source B)" passed -, so "(later date in B)" no longer passes)
    check(not S({"kind": "string"}, "Klouviamholm (later date in B)", "Klouviamholm", False, "x", ["B", "C", "Staetuby"])[0]
          and not S({"kind": "enum"}, "D (was E)", "D", False, "x", ["B", "C", "E"])[0]
          and not S({"kind": "enum"}, "D (E in source B)", "D", False, "x", ["B", "C", "E"])[0]
          and S({"kind": "enum"}, "D (source A)", "D", False, "x", ["B", "C", "E"])[0],
          "second repair of 2026-12-07: a bare capital letter in a remark may be another value; behind 'source' it names the source")
    #   second repair of 2026-12-07 - the same outside brackets and in further words (all of these passed)
    for kind, got, exp, known in (
            ("string", "Klouviamholm?", "Klouviamholm", None), ("string", "maybe Klouviamholm", "Klouviamholm", None),
            ("name", "Senal Quakend?", "Senal Quakend", None), ("code", "not RS-16", "RS-16", None), ("code", "maybe RS-16", "RS-16", None),
            ("code", "RS-16?", "RS-16", None), ("date", "2031-06-09?", "2031-06-09", None), ("enum", "D?", "D", None),
            ("string", "Klouviamholm (I think)", "Klouviamholm", None), ("string", "Klouviamholm (wrong)", "Klouviamholm", None),
            ("string", "Klouviamholm (tbc)", "Klouviamholm", None), ("string", "Klouviamholm (not right)", "Klouviamholm", None),
            ("string", "Klouviamholm (per source B: Staetuby)", "Klouviamholm", None),
            ("string", "Klouviamholm (Oldtown in the old file)", "Klouviamholm", None),
            ("name", "Senal Quakend (Ziahaev when back)", "Senal Quakend", ["Ziahaev Grofousow"]), ("string", "Klouviamholm \u2717", "Klouviamholm", None),
            ("int", "2350 approx", 2350, None), ("int", "2350 (approx.)", 2350, None), ("int", "2350 (at least)", 2350, None),
            ("int", "2350 (lower bound)", 2350, None), ("int", "2350 (est.)", 2350, None), ("int", "c. 2350", 2350, None), ("int", "2350-ish", 2350, None),
            ("int", "2350, give or take", 2350, None), ("int", "close to 2350", 2350, None), ("int", "upwards of 2350", 2350, None),
            ("int", "2350 plus", 2350, None), ("int", "2350 tops", 2350, None), ("int", "max 2350", 2350, None), ("int", "2350 squared", 2350, None),
            ("int", "2350 K", 2350, None), ("int", "2350, no.", 2350, None), ("int", "2350 - no", 2350, None), ("int", "2350. No.", 2350, None),
            ("int", "2350 (wrong)", 2350, None), ("int", "2350 isn't right", 2350, None), ("int", "2350?", 2350, None), ("int", "maybe 2350", 2350, None),
            ("int", "2350 (I think)", 2350, None), ("int", "2350 or NOT_IN_TEXT", 2350, None), ("int", "2350 / NOT_IN_TEXT", 2350, None),
            ("int", "2350 (entry 41: 2400)", 2350, None), ("int", "2350, scrap that", 2350, None), ("int", "ballpark 2350", 2350, None),
            ("string", "NOT_IN_TEXT (twelve)", "NOT_IN_TEXT", None), ("string", "NOT_IN_TEXT?", "NOT_IN_TEXT", None),
            ("string", "NOT_IN_TEXT (it may be twelve)", "NOT_IN_TEXT", None), ("string", "NOT_IN_TEXT (I would say twelve)", "NOT_IN_TEXT", None),
            ("string", "NOT_IN_TEXT (see paragraph two)", "NOT_IN_TEXT", None), ("string", "NOT_IN_TEXT, I think", "NOT_IN_TEXT", None)):
        check(not S({"kind": kind}, got, exp, False, "x", known)[0],
              "second repair of 2026-12-07: %r must NOT equal %r as %s" % (got, exp, kind))
    for kind, got, exp in (("string", "Klouviamholm (the later verified date wins)", "Klouviamholm"), ("string", "Klouviamholm (per rule 2)", "Klouviamholm"),
                           ("int", "2350 (the stock-take of entry 301 and the top-ups)", 2350), ("int", "The figure is 2350 in total", 2350),
                           ("int", "2350 litres over the whole journal", 2350), ("string", "NOT_IN_TEXT (not stated or implied)", "NOT_IN_TEXT"),
                           ("string", "NOT_IN_TEXT (nothing is said about it)", "NOT_IN_TEXT"), ("bool", "no", False), ("bool", "yes", True)):
        check(S({"kind": kind}, got, exp, False, "x")[0], "second repair of 2026-12-07: %r should still equal %r as %s" % (got, exp, kind))
    #   ... in the strict tasks a name or an organisation is the value and nothing else, question mark included
    for kind, got, exp in (("string", "Wiazaer Logistics?", "Wiazaer Logistics"), ("string", "Wiazaer Logistics (?)", "Wiazaer Logistics"),
                           ("string", "\"Wiazaer Logistics\"", "Wiazaer Logistics"), ("string", "**Wiazaer Logistics**", "Wiazaer Logistics"),
                           ("name", "Rahan Drougirk?", "Rahan Drougirk"), ("name", "Mr Rahan Drougirk", "Rahan Drougirk")):
        check(not S({"kind": kind}, got, exp, True, "x")[0], "second repair of 2026-12-07, strict: %r must NOT equal %r as %s" % (got, exp, kind))
    for kind, got, exp in (("string", "Wiazaer Logistics.", "Wiazaer Logistics"), ("string", "wiazaer  logistics", "Wiazaer Logistics"),
                           ("name", " Rahan Drougirk ", "Rahan Drougirk")):
        check(S({"kind": kind}, got, exp, True, "x")[0], "second repair of 2026-12-07, strict: %r should still equal %r as %s" % (got, exp, kind))
    #   ... while a remark that explains, refers, restates or works the value out is still presentation
    plain = [("int", "2350 (2,350 litres)", 2350), ("int", "2350 (2300 + 50)", 2350), ("int", "2350 (2300 + 50 = 2350)", 2350),
             ("int", "2350 [entries 41, 134]", 2350), ("int", "2350 (see entry 327)", 2350), ("int", "=> 2350", 2350),
             ("int", "<2,350 litres>", 2350), ("int", "the tank holds 2350", 2350), ("number", "7550 (7.55 m3)", 7550),
             ("string", "Klouviamholm (Source A)", "Klouviamholm"), ("string", "Klouviamholm (not Staetuby)", "Klouviamholm"),
             ("string", "Klouviamholm (the later verified date)", "Klouviamholm"), ("enum", "standby (S)", "standby"),
             ("name", "Stake Glymordard (the mayor)", "Stake Glymordard"), ("name", "Stake Glymordard (not Thudume Gruforel)", "Stake Glymordard"),
             ("date", "2031-06-09 (9 June 2031)", "2031-06-09"), ("date", "2031-06-09 (2 days before the audit)", "2031-06-09"),
             ("code", "KX-417 (the valve)", "KX-417"),
             ("string", "NOT_IN_TEXT (no siding is given)", "NOT_IN_TEXT"), ("string", "NOT_IN_TEXT (the text does not say)", "NOT_IN_TEXT"),
             ("string", "NOT_IN_TEXT (Genostford has none)", "NOT_IN_TEXT"), ("enum", "null", None), ("enum", "NULL", None),
             ("enum", None, None)]
    for kind, got, exp in plain:
        spec = {"kind": kind, "accept": [7.55] if got == "7550 (7.55 m3)" else (["S"] if got == "standby (S)" else None)}
        check(S(spec, got, exp, False, "x")[0], "review of 2026-12-07: %r should still equal %r as %s" % (got, exp, kind))
    strict_bad = [("int", "12", 12), ("int", 12.5, 12), ("number", "3.5", 3.5), ("date", "7 March 2031", "2031-03-07"),
                  ("date", "2031/03/07", "2031-03-07"), ("bool", "true", True), ("string", 5, "5"), ("code", None, "A-1")]
    for kind, got, exp in strict_bad:
        check(not S({"kind": kind}, got, exp, True, "x")[0], "strict: %r must be rejected for %s" % (got, kind))
    check(S({"kind": "int"}, 12.0, 12, True, "x")[0] and S({"kind": "code"}, None, None, True, "x")[0],
          "strict: integral float / expected null must pass")
    # the answer is found by position, never by searching the prose for the expected value
    t_line = {"verify_type": "line", "answer": {"kind": "int", "value": 4970}, "budget_tokens": BUDGET}
    check(not checker.grade_one(t_line, "The total might be 4970, but I am not sure.\nI cannot give a final figure.")[0],
          "line: expected value mentioned in prose must not pass")
    check(not checker.grade_one(t_line, "ANSWER: 4970\nANSWER: 5120")[0], "line: the LAST marked line is the answer")
    check(checker.grade_one(t_line, "ANSWER: 5120\nANSWER: 4970")[0], "line: the LAST marked line is the answer (2)")
    t_json = {"verify_type": "json", "schema": {"kind": "object", "fields": {"n": {"kind": "int"}}},
              "expected": {"n": 3}, "budget_tokens": BUDGET}
    check(checker.grade_one(t_json, 'note {"n": 4} then finally {"n": 3}')[0], "json: last object wins")
    check(not checker.grade_one(t_json, '{"n": 3} then on reflection {"n": 4}')[0], "json: last object wins (2)")
    check(checker.grade_one(t_json, '{"note": "a } brace {", "n": 3}')[0], "json: braces inside strings")
    check(not checker.grade_one(t_json, "{'n': 3}")[0], "json: single quotes are not JSON")
    check(not checker.grade_one(t_json, '{"n": 3')[0], "json: an unterminated object is not an answer")
    # reasoning wrappers other than <think>: the same verdict with and without the benchmark's modules
    # (the stand-alone normaliser knew <think> only until 2026-12-06)
    for resp, want in (("<|channel>thought maybe 5120 <channel|>ANSWER: 4970", True),
                       ("<|channel>thought the draft says ANSWER: 4970", False),
                       ("<seed:think>5120?</seed:think>\nANSWER: 4970", True),
                       ("<seed:think>so ANSWER: 4970", False),
                       ("<|content_thinking|>draft ANSWER: 5120<|end_message|>ANSWER: 4970", True),
                       ("<|content_thinking|>draft ANSWER: 4970", False),
                       ("<ifm|think>ANSWER: 4970", False),
                       ("<|channel|>analysis<|message|>ANSWER: 5120<|end|><|start|>assistant<|channel|> final<|message|>"
                        "ANSWER: 4970", True),
                       ("reasoning ... ANSWER: 5120 <channel|>ANSWER: 4970", True)):
        ok, why = checker.grade_one(t_line, resp)
        check(ok == want, "reasoning wrapper %r: want %s, got %s (%s)" % (resp[:40], want, ok, why))
    K = checker.stop_kind
    check(K(t_json, {"done_reason": "length"}) == "length" and K(t_json, {"eval_count": 15999}) is None
          and K(t_json, {"eval_count": 16000}) == "cap" and K(t_json, None) is None
          and K(t_json, {"eval_count": 16000, "meta": {"done_reason": "stop"}}) == "cap"
          and K(t_json, {"eval_count": 8000, "meta": {"num_predict": 8000}}) == "cap"
          and K(t_json, {"eval_count": 8000, "meta": {"num_predict": 16000, "finish_reason": "max_tokens"}}) == "length"
          and K(t_json, {"ok_http": True, "eval_count": None, "response": "x", "meta": {"done_reason": ""}}) == "aborted"
          and K(t_json, {"ok_http": True, "eval_count": 0, "response": "x"}) == "aborted"
          and K(t_json, {"ok_http": True, "eval_count": None, "response": "x", "meta": {"done_reason": "stop"}}) is None
          and K(t_json, {"ok_http": False, "eval_count": 0, "response": "ERROR: timed out"}) is None
          # a recorded budget of -1 is no budget: never a cap, and no fall-back to the test's 16000
          # (until 2026-12-08 the second of these was "cap"); grade_one calls such a row damaged
          and K(t_json, {"eval_count": 900, "meta": {"num_predict": -1, "done_reason": "stop"}}) is None
          and K(t_json, {"eval_count": 16000, "meta": {"num_predict": -1, "done_reason": "stop"}}) is None,
          "stop_kind: token budget / engine 'length' / engine abort")
    good = '{"n": 3}'
    for kind, row in sorted(UNFINISHED.items()):
        ok, why = checker.grade_one(t_json, good, row)
        check(not ok and why.startswith("unfinished (%s): " % kind),
              "an unfinished generation (%s) fails although the reply is the whole answer; the reason names the kind: %r" % (kind, why))
    check(checker.grade_one(t_json, good, DONE_ROW)[0], "the same reply in a finished row passes")
    check("reply_cut=repeat_guard" in checker.grade_one(t_json, good, UNFINISHED["aborted"])[1],
          "the reason of an aborted generation quotes the runner's reply_cut")
    # strict tasks: what the prompt spells out (third review, 2026-12-06 - all three passed before)
    for kind, exp, bad, okv in (("code", "KX-417", ["kx-417", "KX417", "kx 417"], ["KX-417", " KX-417 ", "KX\u2011417"]),
                                ("enum", "Finance", ["finance", "FINANCE"], ["Finance"]),
                                ("name", "Quenby Tarrow", ["Tarrow, Quenby", "Tarrow Quenby", "Dr. Quenby Tarrow"],
                                 ["Quenby Tarrow", "quenby tarrow"])):
        for v in bad:
            check(not S({"kind": kind}, v, exp, True, "x")[0] and S({"kind": kind}, v, exp, False, "x")[0],
                  "strict: %r is not %r as %s (it is, outside the strict tasks)" % (v, exp, kind))
        for v in okv:
            check(S({"kind": kind}, v, exp, True, "x")[0], "strict: %r is %r as %s" % (v, exp, kind))
    # strict tasks, review of 2026-12-07: a remark in brackets took all of these past the three checks
    # above and into the lenient comparison, where they passed
    for kind, exp, bad in (("enum", "Planning", ["Planning (dept)", "planning (dept)", "Planning (or Finance)"]),
                           ("enum", "closed", ["closed (paid out)", "closed (or open)"]),
                           ("code", "KX-417", ["KX-417 (the valve)", "KX-417 (or KX-471)"]),
                           ("string", "Wiazaer Logistics", ["Wiazaer Logistics (or Flysost Freight)", "Wiazaer Logistics (the buyer)"]),
                           ("string", "Thewand", ["Thewand (or Skubi)"]),
                           ("name", "Rahan Drougirk", ["Rahan Drougirk (or Tradal Thyzuvel)", "Rahan Drougirk (new)"])):
        for v in bad:
            check(not S({"kind": kind}, v, exp, True, "x")[0], "strict: %r is not %r as %s (the value and nothing else)" % (v, exp, kind))
    check(S({"kind": "string"}, "wiazaer logistics.", "Wiazaer Logistics", True, "x")[0],
          "strict: a plain string is still compared without case and closing punctuation")


# ------------------------------------------------------------------------------------------------
# the command line of checker.py: a results file scored cell by cell
# ------------------------------------------------------------------------------------------------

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


def check_normaliser_copy():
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


def _row(model, test, response, sample=None, ok_http=True, eval_count=900):
    r = {"tier": "v2_text", "model": model, "test_id": test["id"], "ok_http": ok_http, "tok_s": 50.0,
         "eval_count": eval_count, "response": response, "meta": {"num_predict": BUDGET, "done_reason": "stop"}}
    if sample is not None:
        r["sample"] = sample
    return r


def _stand_failure(model, test, sample=None):
    """What the runners store for a request that got no answer (timeout, HTTP error)."""
    r = _row(model, test, "ERROR: The operation has timed out.", sample=sample, ok_http=False, eval_count=0)
    r["meta"]["done_reason"] = ""
    return r


def _run_cli(tests, rows, encoding="utf-8", swapped=False, seed=None):
    """checker.main on a results file holding `rows` -> (exit code, stdout, stderr); swapped: the
    instance file is named first, as the reasoning checker's command line has it; seed: the seed
    entry the tests file carries (none when it is not given).
    An exception that leaves main() is returned as the text "raised ..." in place of the exit code.
    A row given as a str is written as that line, verbatim (a line that is not JSON); `encoding` is
    the encoding the results file is stored in ("utf-8-sig" puts a byte-order mark in front)."""
    tmp = tempfile.mkdtemp(prefix="v2_text_selftest_")
    try:
        tf, rf = os.path.join(tmp, "tests.json"), os.path.join(tmp, "results_v2_text.jsonl")
        with open(tf, "w", encoding="utf-8") as f:
            json.dump(dict({"tests": tests}, **({} if seed is None else {"seed": seed})), f)
        with open(rf, "w", encoding=encoding, newline="\n") as f:
            for r in rows:
                f.write((r if isinstance(r, str) else json.dumps(r)) + "\n")
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = checker.main([tf, rf] if swapped else [rf, tf])
        except SystemExit as e:
            code = "raised SystemExit(%r)" % (e.code,)
        except Exception as e:                           # a traceback is exactly what must not happen
            code = "raised %s: %s" % (type(e).__name__, e)
        return code, out.getvalue(), err.getvalue()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _model_lines(stdout):
    """{model: (the model's line, [its indented lines])} of the checker's printout."""
    out, cur = {}, None
    for ln in stdout.splitlines():
        if ln.startswith("      "):
            if cur is not None:
                out[cur][1].append(ln)
        elif ln.strip():
            cur = ln.split()[0]
            out[cur] = (ln, [])
    return out


def check_cli(suite, refs, wrongs, standalone=False):
    """Point 8 of the module docstring. Every case below except the single-row ones gave another
    number (or no refusal) while the command line averaged every stored row of a cell.
    standalone=True: called from a process in which bench/scoring.py is not importable - the same
    fixture must give the same printout and the same exit codes from the rule written out in
    checker.py; the comparisons with scoring.py itself are skipped there."""
    scoring = getattr(checker, "_scoring", None)
    if standalone:
        check(scoring is None, "CLI (stand-alone): bench/scoring.py is not importable in this process")
    elif not check(scoring is not None and hasattr(scoring, "score_cell"),
                   "CLI: bench/scoring.py is importable next to this suite (bench/v2/text -> bench)"):
        return
    ta, tb = suite["tests"][0], suite["tests"][1]
    A, B = ta["id"], tb["id"]
    good_a, good_b = refs[A], refs[B]
    bad_a = wrongs[A][0]["response"]
    why_bad = checker.grade_one(ta, bad_a)[1]
    check(checker.grade_one(ta, good_a)[0] and checker.grade_one(tb, good_b)[0] and not checker.grade_one(ta, bad_a)[0],
          "CLI fixtures: the reference answers pass and the wrong answer fails")
    rows = []
    # the audited case: sample 2 failed on the stand and was resumed later
    rows += [_row("resumed", ta, good_a, 1), _stand_failure("resumed", ta, 2), _row("resumed", ta, good_a, 3),
             _row("resumed", ta, good_a, 2)]
    rows += [_row("resumed", tb, good_b, k) for k in (1, 2, 3)]
    # the same sample never resumed: an attempted sample without an answer is a failed sample
    rows += [_row("lost-sample", ta, good_a, 1), _stand_failure("lost-sample", ta, 2), _row("lost-sample", ta, good_a, 3)]
    # a wrong answer in one of three samples
    rows += [_row("one-wrong", ta, good_a, 1), _row("one-wrong", ta, bad_a, 2), _row("one-wrong", ta, good_a, 3)]
    # the resumed sample answered WRONG: the resumed row is what is graded, and it fails
    rows += [_row("resumed-wrong", ta, good_a, 1), _stand_failure("resumed-wrong", ta, 2), _row("resumed-wrong", ta, bad_a, 2)]
    # one row per cell, no sample index: the layout the checker has always been given
    rows += [_row("single-pass", ta, good_a), _row("single-pass", tb, good_b)]
    rows += [_row("single-fail", ta, bad_a)]
    rows += [_stand_failure("single-error", ta)]
    # several rows without a sample index: the first answer counts, a stand failure before it does not
    rows += [_row("second-draw", ta, bad_a), _row("second-draw", ta, good_a)]
    rows += [_stand_failure("error-then-answer", ta), _row("error-then-answer", ta, good_a)]
    code, out, err = _run_cli([ta, tb], rows)
    plain = (code, out)
    got = _model_lines(out)
    # a model with rows for one of the two tests is marked INCOMPLETE (review of 2026-12-07; the
    # reasoning checker has printed that note since 2026-12-06, this one printed the bare sum)
    line = lambda model, total, have=2: "%-60s %6.2f / %d" % (model, total, 2) + (
        "" if have == 2 else "   [INCOMPLETE: rows for %d of 2 tests - not a suite score]" % have)
    check(code == 0, "CLI: a file every cell of which can be scored ends with exit code 0, got %r (%s)" % (code, err.strip()[-200:]))
    check(set(got) == {"resumed", "lost-sample", "one-wrong", "resumed-wrong", "single-pass", "single-fail", "single-error",
                       "second-draw", "error-then-answer"}, "CLI: one line per model, got %s" % sorted(got))
    want = {
        "resumed": (line("resumed", 2.0), []),
        "lost-sample": (line("lost-sample", 2 / 3, 1), [
            "      %s 0.67 (2 of 3 samples pass; first lost sample: %s)" % (A, checker.NO_ANSWER + " (transport failure)")]),
        "one-wrong": (line("one-wrong", 2 / 3, 1), ["      %s 0.67 (2 of 3 samples pass; first lost sample: %s)" % (A, why_bad[:70])]),
        "resumed-wrong": (line("resumed-wrong", 0.5, 1), ["      %s 0.50 (1 of 2 samples pass; first lost sample: %s)" % (A, why_bad[:70])]),
        "second-draw": (line("second-draw", 0.0, 1), ["      %s 0.00 (%s)" % (A, why_bad[:70])]),
        "error-then-answer": (line("error-then-answer", 1.0, 1), []),
    }
    labels = {
        "resumed": "[sample 1 ok, sample 2 ERROR, sample 3 ok, sample 2 ok] scores 1.00 over 3 samples - the resumed row "
                   "is the sample (old: 0.75, every stored row averaged)",
        "lost-sample": "[sample 1 ok, sample 2 ERROR, sample 3 ok] scores 0.67 - a sample that only failed on the stand is a failed sample",
        "one-wrong": "[ok, wrong, ok] scores 0.67 and the line gives the checker's reason for the lost sample",
        "resumed-wrong": "[sample 1 ok, sample 2 ERROR, sample 2 wrong] scores 0.50 over 2 samples - the resumed row is "
                         "graded, not skipped (old: 0.33)",
        "second-draw": "[wrong, ok] without a sample index scores 0.00 - the first answer counts (old: 0.50)",
        "error-then-answer": "[ERROR, ok] without a sample index scores 1.00 - a stand failure is skipped when an answer follows (old: 0.50)",
    }
    for model, expect in want.items():
        check(got.get(model) == expect, "CLI: %s; printed %r" % (labels[model], got.get(model)))
    # a single row without a sample index: byte for byte what the command line printed before it went through scoring.py
    as_before = {
        "single-pass": (line("single-pass", 2.0), []),
        "single-fail": (line("single-fail", 0.0, 1), ["      %s 0.00 (%s)" % (A, why_bad[:70])]),
        "single-error": (line("single-error", 0.0, 1), ["      %s 0.00 (%s)" % (A, checker.NO_ANSWER + " (transport failure)")]),
    }
    for model, expect in as_before.items():
        check(got.get(model) == expect, "CLI: a single row without a sample index behaves as before (%s); printed %r"
              % (model, got.get(model)))
    # the same numbers, cell by cell, from scoring.score_cell called directly and from checker.score()
    tests = {A: ta, B: tb}
    has_score = check(callable(getattr(checker, "score", None)) and hasattr(checker, "MixedCell"),
                      "checker.score(tests, rows) exists - the scoring of the command line, for integrators")
    if has_score:
        cells, errors = checker.score(tests, rows)
        direct = {}
        for r in rows:
            direct.setdefault((r["model"], r["test_id"]), []).append(r)
        same = standalone or all(
            abs(cells[m][tid]["frac"] - scoring.score_cell(rs, lambda r, t=tests[tid]: checker.grade_one(t, r["response"], r))["frac"]) < 1e-12
            for (m, tid), rs in direct.items())
        check(same and not errors and cells["resumed"][A]["k"] == 3 and cells["resumed"][A]["frac"] == 1.0
              and cells["resumed"][A]["lost"] == [] and len(cells["lost-sample"][A]["lost"]) == 1
              and cells["resumed-wrong"][A]["k"] == 2 and cells["single-pass"][A]["k"] == 1,
              "score(): every cell carries the fraction scoring.score_cell gives for its rows, k samples, and the reasons of the lost ones")
        # an unfinished generation is a lost sample, by name, although its text is the reference answer
        unf = [_row("unfinished", ta, good_a, 1), dict(_row("unfinished", ta, good_a, 2), **UNFINISHED["cap"]),
               dict(_row("unfinished", ta, good_a, 3), **UNFINISHED["aborted"])]
        c = checker.score(tests, unf)[0]["unfinished"][A]
        check(abs(c["frac"] - 1 / 3) < 1e-12 and c["k"] == 3 and len(c["lost"]) == 2
              and c["lost"][0].startswith("unfinished (cap)") and c["lost"][1].startswith("unfinished (aborted)"),
              "score(): of three samples with the right text, the two unfinished ones are lost (0.33) and say why; got %r"
              % ((c["frac"], c["lost"]),))

    # a cell that mixes the two layouts: refused, by name, and no other cell is lost with it
    mixed = [_row("mixed", ta, good_a), _row("mixed", ta, good_a, 1), _row("mixed", tb, good_b, 1),
             _row("clean", ta, good_a, 1), _row("clean", tb, good_b, 1)]
    code, out, err = _run_cli([ta, tb], mixed)
    got = _model_lines(out)
    check(code == 3, "CLI: a cell with rows with AND without a sample index ends with exit code 3, not a traceback and not 0; got %r" % (code,))
    m_line, m_more = got.get("mixed", ("", []))
    check(m_line == line("mixed", 1.0) + "   [1 cell(s) NOT scored - see ERROR]"
          and len(m_more) == 1 and m_more[0].startswith("      ERROR %s: not scored - " % A) and "sample index" in m_more[0]
          and "'mixed'" in m_more[0],
          "CLI: the mixed cell is listed as an ERROR that names the cell, and it is in no sum (old: averaged to 1.00, total 2.00); "
          "printed %r" % ((m_line, m_more),))
    check(got.get("clean") == (line("clean", 2.0), []) and "Traceback" not in out + err,
          "CLI: the other cells and models of that file are still scored; printed %r" % (got.get("clean"),))
    if has_score:
        cells, errors = checker.score(tests, mixed)
        check(list(errors) == ["mixed"] and list(errors["mixed"]) == [A] and A not in cells.get("mixed", {}) and B in cells["mixed"],
              "score(): the mixed cell is in `errors`, not in `cells`")
    mixed_print = (code, out)

    # a results file as other programs leave it: a byte-order mark in front, a line that is not JSON, another encoding
    code, out, err = _run_cli([ta, tb], rows, encoding="utf-8-sig")
    check(plain[0] == 0 and plain[1].strip() and (code, out) == plain,
          "CLI: a results file that begins with a byte-order mark is scored like the same file without one, as the coding, "
          "reasoning and long-context checkers read it (old: opened as plain utf-8, a traceback on line 1); got %r" % (code,))
    cut_row = _stand_failure("cut-row", ta, 2)
    damaged = [_row("cut-row", ta, good_a, 1), json.dumps(cut_row)[:40], _row("cut-row", ta, good_a, 3)]
    code, out, err = _run_cli([ta, tb], damaged)
    check(code == 1 and not out.strip() and "line 2 is not JSON" in err and "nothing was scored" in err and "Traceback" not in err,
          "CLI: a line that is not JSON is named (file and line number) on stderr, nothing is scored and the exit code is 1 "
          "(old: a traceback without the line number); got %r / %r / %r" % (code, out[:80], err[:160]))
    if has_score:
        without = checker.score(tests, [damaged[0], damaged[2]])[0]["cut-row"][A]
        whole = checker.score(tests, [damaged[0], cut_row, damaged[2]])[0]["cut-row"][A]
        check(without["frac"] == 1.0 and without["k"] == 2 and abs(whole["frac"] - 2 / 3) < 1e-12 and whole["k"] == 3,
              "CLI: ... which is why that line is not skipped: without the unreadable row the cell would score %.2f over %d "
              "samples, with it %.2f over %d" % (without["frac"], without["k"], whole["frac"], whole["k"]))
    code, out, err = _run_cli([ta, tb], rows[:7], encoding="utf-16")
    check(code == 1 and not out.strip() and "is not UTF-8 text" in err and "nothing was scored" in err and "Traceback" not in err,
          "CLI: a results file in another encoding (UTF-16) is refused in one line, nothing is scored, exit code 1 "
          "(old: a traceback); got %r / %r / %r" % (code, out[:80], err[:160]))

    # review of 2026-12-07: a row whose meta is not an object ended in a traceback when bench/scoring.py
    # was importable and was scored when it was not; now its cell is an ERROR in both cases
    odd = dict(_row("odd-meta", ta, good_a), meta="x")
    code, out, err = _run_cli([ta, tb], [_row("clean", ta, good_a), _row("clean", tb, good_b), odd])
    got = _model_lines(out)
    o_line, o_more = got.get("odd-meta", ("", []))
    check(code == 3 and "NOT scored" in o_line and len(o_more) == 1 and "`meta` that is not an object" in o_more[0]
          and got.get("clean") == (line("clean", 2.0), []) and "Traceback" not in out + err,
          "CLI: a row whose meta is not an object makes its cell an ERROR (exit code 3) %s bench/scoring.py, and the other "
          "cells are scored; got %r / %r" % ("without" if standalone else "with", code, (o_line, o_more)))
    # Second repair of 2026-12-07: a token count or a recorded budget that is not a whole number. The row
    # was graded as a finished generation; now it is damaged - grade_one fails it by name, its cell is an
    # ERROR. And the two files of the command line may be given in either order.
    for what, row in (("eval_count '16,000'", {"eval_count": "16,000", "meta": {"num_predict": BUDGET, "done_reason": "stop"}}),
                      ("eval_count '16000.0' as a string", {"eval_count": "16000.0", "meta": {"num_predict": BUDGET, "done_reason": "stop"}}),
                      ("eval_count 'abc'", {"eval_count": "abc", "meta": {"num_predict": BUDGET}}),
                      ("eval_count []", {"eval_count": [], "meta": {"num_predict": BUDGET}}),
                      ("eval_count 900.5", {"eval_count": 900.5, "meta": {"num_predict": BUDGET, "done_reason": "stop"}}),
                      ("meta.num_predict '1000.0'", {"eval_count": 2000, "meta": {"num_predict": "1000.0", "done_reason": "stop"}})):
        okd, whyd = grade(ta, good_a, row)
        check(not okd and whyd.startswith("damaged row: ") and checker.damaged(row),
              "a row with %s is damaged and is not graded as a finished generation" % what, whyd)
    for what, row in (("eval_count '900' as a string", {"eval_count": "900", "meta": {"num_predict": BUDGET, "done_reason": "stop"}}),
                      ("eval_count 900.0", {"eval_count": 900.0, "meta": {"num_predict": BUDGET, "done_reason": "stop"}}),
                      ("meta.num_predict as a string of digits", {"eval_count": 900, "meta": {"num_predict": str(BUDGET), "done_reason": "stop"}}),
                      ("meta.num_predict as a whole float", {"eval_count": 900, "meta": {"num_predict": float(BUDGET), "done_reason": "stop"}}),
                      ("meta.n_predict and no num_predict", {"eval_count": 900, "meta": {"n_predict": BUDGET, "done_reason": "stop"}})):
        okd, whyd = grade(ta, good_a, row)
        check(okd and checker.damaged(row) is None, "a row with %s is a finished generation" % what, whyd)
    # Fourth external review (2026-12-08, finding 3.4): a recorded token budget that is not positive.
    # Until then this checker skipped meta.num_predict -1 ("no limit") and graded the row under the budget
    # of the test, while three other v2 checkers compared the token count with -1 and called every such
    # row cut. One rule in all five now: the row is damaged - it was not generated under the suite's
    # budget -, the value is never compared with the token count and nothing falls back.
    wrapper = "damaged row: %s - whether the generation finished cannot be told"
    for key in ("num_predict", "n_predict", "max_tokens"):
        for value in (-1, 0, "-1", -1.0):
            want = "meta.%s %r is not a positive budget" % (key, value)
            for count in (900, 0, BUDGET, 60000, None):
                row = {"eval_count": count, "meta": {key: value, "done_reason": "stop"}}
                okd, whyd = grade(ta, good_a, row)
                check(checker.damaged(row) == want and not okd and whyd == wrapper % want,
                      "a row with meta.%s %r (token count %r) is damaged, by that name, and is not graded as a finished "
                      "generation; got %r / %r" % (key, value, count, checker.damaged(row), whyd))
                check(checker.budget(ta, row) is None and checker.stop_kind(ta, row, good_a) != "cap",
                      "meta.%s %r is no budget: it is not compared with the token count %r as a cap, and budget() does not fall "
                      "back to the test's budget; got budget %r, stop kind %r"
                      % (key, value, count, checker.budget(ta, row), checker.stop_kind(ta, row, good_a)))
    row = {"eval_count": 900, "meta": {"num_predict": BUDGET, "max_tokens": -1, "done_reason": "stop"}}
    check(checker.damaged(row) == "meta.max_tokens -1 is not a positive budget" and checker.budget(ta, row) is None
          and not grade(ta, good_a, row)[0],
          "a budget that is not positive under one key damages the row although another key holds a budget")
    for value, n in ((1, 1), (str(BUDGET), BUDGET), (float(BUDGET), BUDGET), (" 8000 ", 8000)):
        row = {"eval_count": 0, "meta": {"n_predict": value, "done_reason": "stop"}}
        check(checker.damaged(row) is None and checker.budget(ta, row) == n,
              "a positive whole budget (%r) is that budget; got damaged %r, budget %r" % (value, checker.damaged(row), checker.budget(ta, row)))
    check(checker.budget(ta, {"eval_count": 900, "meta": {}}) == BUDGET and checker.budget({}, {"meta": {}}) is None
          and checker.budget({"budget_tokens": -1}, None) is None and checker.budget(ta, {"meta": {"num_predict": "16,000"}}) is None,
          "budget(): the budget of the test only when the row records none; a test budget that is not positive, or a "
          "recorded one that cannot be read, is no budget")
    # A number that is no count of tokens, where a count or a budget should stand (the pass of 2026-12-09). The rule of the five v2 checkers: a whole number is a count or a budget only below
    # checker.COUNT_LIMIT (10**12) in magnitude, and text is one when it holds at most 12 of the digits 0-9 with
    # an optional sign and blanks around them. Until that pass this checker had no bound: it took 10**12 for a
    # budget, and a recorded budget of 400 digits - JSON can carry one - ended damaged(), grade_one(), budget()
    # and stop_kind() with an OverflowError; the text "\x1f48\x1f" ended them with a ValueError. Every value is
    # put through json, as a results file would hand it over.
    limit = getattr(checker, "COUNT_LIMIT", None)
    check(limit == 10 ** 12, "checker.COUNT_LIMIT is 10**12, the bound of the five v2 checkers", limit)
    limit = 10 ** 12
    no_count = (limit, limit + 1, -limit, 2 ** 63, -(2 ** 63), 10 ** 400, -(10 ** 400), 1e12, 1e300, -1e300,
                float("inf"), float("-inf"), float("nan"), "9" * 13, "1" + "0" * 12, "9" * 400, "-" + "9" * 400, "9" * 5000,
                "\x1f48\x1f", "\xa048\xa0", "\u0664\u0668", "Infinity", "NaN")
    show = lambda v: repr(v) if len(repr(v)) <= 24 else "%s... (%d characters)" % (repr(v)[:8], len(repr(v)))
    for value in no_count:
        for where in ("eval_count", "num_predict", "n_predict", "max_tokens"):
            if where == "eval_count":
                row = {"eval_count": value, "meta": {"num_predict": BUDGET, "done_reason": "stop"}}
            else:
                row = {"eval_count": 900, "meta": {where: value, "done_reason": "stop"}}
            row = json.loads(json.dumps(row))
            read = row["eval_count"] if where == "eval_count" else row["meta"][where]
            want = "%s %r is not a whole number" % (where if where == "eval_count" else "meta." + where, read)
            try:
                got = (checker.damaged(row), grade(ta, good_a, row), checker.budget(ta, row), checker.stop_kind(ta, row, good_a),
                       checker.is_aborted(row, good_a))
            except Exception as e:                                     # the point of the check: nothing may raise
                got = ("RAISED %s: %s" % (type(e).__name__, str(e)[:60]), (None, ""), None, None, None)
            check(got[0] == want and tuple(got[1]) == (False, wrapper % want) and (where == "eval_count" or (got[2] is None and got[3] != "cap")),
                  "%s = %s is no count of tokens: the row is damaged, named '... is not a whole number', a good answer in it "
                  "fails by that name, nothing raises, and such a budget is never a budget or a cap"
                  % (where if where == "eval_count" else "meta." + where, show(value)),
                  "got %s / %s / budget %r / stop kind %r" % (str(got[0])[-50:], str(got[1][1])[-60:], got[2], got[3]))
    for value, n in ((limit - 1, limit - 1), ("9" * 12, limit - 1), (1e11, 10 ** 11), ("0" * 11 + "7", 7), (" %d\n" % BUDGET, BUDGET)):
        row = json.loads(json.dumps({"eval_count": 900, "meta": {"max_tokens": value, "done_reason": "stop"}}))
        check(checker.damaged(row) is None and checker.budget(ta, row) == n and checker.damaged({"eval_count": value}) is None
              and grade(ta, good_a, row)[0] == (n > 900),
              "a whole number below 10**12 (%s) is read as before: a count, and the budget %d (a good answer at 900 tokens "
              "passes under it exactly when it is above 900)" % (show(value), n))
    for value in (-(limit - 1), "-" + "9" * 12):
        check(checker.damaged({"meta": {"n_predict": value}}) == "meta.n_predict %r is not a positive budget" % (value,)
              and checker.damaged({"eval_count": value}) == "eval_count %r is negative" % (value,),
              "a negative whole number above -10**12 (%s) is a whole number: no positive budget, and as a token count "
              "it is negative" % show(value))
    # A token count BELOW ZERO (finding 3.1 of the external review of 2026-12-09): a whole number, and no count
    # an engine gave; 0 stays a count. (Old: damaged() answered nothing for -5 and the answer in such a row passed.)
    for value in (-1, -5, "-5", -1.0, " -5 "):
        row = json.loads(json.dumps({"eval_count": value, "meta": {"num_predict": BUDGET, "done_reason": "stop"}}))
        want = "eval_count %r is negative" % (value,)
        got = (checker.damaged(row), tuple(grade(ta, good_a, row)))
        check(got[0] == want and got[1] == (False, wrapper % want),
              "a token count of %r is below zero: the row is damaged, named 'eval_count ... is negative', and a good answer "
              "in it fails by that name" % (value,), "got %r / %r" % (got[0], got[1][1]))
    for value in (0, "0", 0.0, "-0", -0.0):
        row = {"eval_count": value, "meta": {"num_predict": BUDGET, "done_reason": "stop"}}
        check(checker.damaged(row) is None, "a token count of zero (%r) is a count: the row is not damaged" % (value,),
              "got %r" % (checker.damaged(row),))
    endless = _row("no-count", ta, good_a)
    endless["meta"] = dict(endless["meta"], num_predict=10 ** 400)
    counted = dict(_row("no-count", tb, good_b), eval_count=10 ** 400)
    code, out, err = _run_cli([ta, tb], [_row("clean", ta, good_a), _row("clean", tb, good_b), endless, counted])
    got = _model_lines(out)
    e_line, e_more = got.get("no-count", ("", []))
    check(code == 3 and "NOT scored" in e_line and len(e_more) == 2 and all("is damaged" in m and "is not a whole number" in m for m in e_more)
          and got.get("clean") == (line("clean", 2.0), []) and "Traceback" not in out + err,
          "CLI: a row whose recorded budget, or whose token count, is a number of 400 digits makes its cell an ERROR named "
          "'... is not a whole number' (exit code 3), the other cells are scored and nothing raises (old: a traceback)",
          "got %r / %r / %r" % (code, (e_line, [m[:50] + " ... " + m[-50:] for m in e_more]), err[-200:]))
    unlimited = _row("no-limit", ta, good_a)
    unlimited["meta"] = dict(unlimited["meta"], num_predict=-1)
    code, out, err = _run_cli([ta, tb], [_row("clean", ta, good_a), _row("clean", tb, good_b), unlimited])
    got = _model_lines(out)
    u_line, u_more = got.get("no-limit", ("", []))
    check(code == 3 and "NOT scored" in u_line and len(u_more) == 1 and "is damaged" in u_more[0] and "not a positive budget" in u_more[0]
          and got.get("clean") == (line("clean", 2.0), []) and "Traceback" not in out + err,
          "CLI: a row whose recorded budget is -1 makes its cell an ERROR (exit code 3), and the other cells are scored; "
          "got %r / %r" % (code, (u_line, u_more)))
    # damaged() is one function in the five checkers of bench/v2; the reasoning suite's is compared here
    # statement by statement (bench/v2/selftest_aggregate_v2.py compares all five on rows)
    sibling = os.path.join(HERE, "..", "reasoning", "checker.py")
    names = ("damaged", "budget")
    mine = _function_source(os.path.join(HERE, "checker.py"), names)
    if os.path.exists(sibling):
        theirs = _function_source(sibling, names)
        check(set(mine) == set(names) and mine == theirs,
              "damaged() and budget() of this checker and of bench/v2/reasoning/checker.py are the same statements (differ: %s)"
              % sorted(n for n in names if mine.get(n) != theirs.get(n)))
    elif not standalone:
        print("NOTE: bench/v2/reasoning/checker.py is not next to this suite - that its damaged() is this one was not compared")
    broken = dict(_row("bad-count", ta, good_a), eval_count="16,000")
    code, out, err = _run_cli([ta, tb], [_row("clean", ta, good_a), _row("clean", tb, good_b), broken])
    got = _model_lines(out)
    b_line, b_more = got.get("bad-count", ("", []))
    check(code == 3 and "NOT scored" in b_line and len(b_more) == 1 and "is damaged" in b_more[0]
          and got.get("clean") == (line("clean", 2.0), []) and "Traceback" not in out + err,
          "CLI: a row whose token count is not a number makes its cell an ERROR (exit code 3), and the other cells are scored; "
          "got %r / %r" % (code, (b_line, b_more)))
    # Rows of another instance set (integration of 2026-12-07; until then this command line did not look
    # at meta.tests_seed, and rows of the public set were graded against the live tests file without a
    # word). The seed entry of a live set is "live-<fingerprint of its content>".
    stamped = lambda some, entry: [dict(r, meta=dict(r["meta"], tests_seed=entry)) for r in some]
    live = "live-0123456789ab"
    code0, out0, err0 = _run_cli([ta, tb], stamped(rows, live), seed=live)
    check((code0, out0) == plain and "NOT SCORED" not in err0,
          "CLI: rows that carry the seed entry of the tests file are scored (the same printout as without stamps); got %r / %r"
          % (code0, err0[:160]))
    for entry, what in ((20261205, "the public set against a live tests file"), ("live-ba9876543210", "another live set"),
                        ("live", "a live set of before the fingerprint")):
        code, out, err = _run_cli([ta, tb], stamped(rows, entry), seed=live)
        check(code == 1 and not out.strip() and "NOT SCORED" in err and ("holds %d row(s) generated from another instance set" % len(rows)) in err
              and ("%d row(s) of set %r" % (len(rows), str(entry))) in err and repr(live) in err and "Nothing was scored" in err
              and "Traceback" not in err,
              "CLI: rows of %s are refused - nothing is scored, the message says how many rows of which set, exit code 1; "
              "got %r / %r" % (what, code, err[:200]))
    code, out, err = _run_cli([ta, tb], stamped(rows[:-1], live) + stamped(rows[-1:], 20261205), seed=live)
    check(code == 1 and not out.strip() and "holds 1 row(s) generated from another instance set" in err,
          "CLI: one row of another set among rows of the right one - the file is refused as a whole; got %r / %r" % (code, err[:200]))
    code, out, err = _run_cli([ta, tb], rows, seed=live)
    check((code, out) == plain, "CLI: rows without a stamp are graded as they stand; got %r / %r" % (code, err[:160]))
    check(checker.rows_of_another_set({"seed": live, "tests": [ta, tb]}, stamped(rows, 20261205) + rows + [None, "x"])
          == {"20261205": len(rows)} and checker.rows_of_another_set({"seed": 20261205, "tests": [ta, tb]}, stamped(rows, "20261205")) == {},
          "rows_of_another_set counts the rows stamped with another entry, by entry; a stamp written as text is the same stamp")
    # a sample index that is not a whole number: 1 and "1" would be two samples of one cell
    twins = [_row("twins", ta, good_a, 1), _row("twins", ta, good_a, "1"), _row("twins", tb, good_b, 1)]
    if has_score:
        t_cells, t_errors = checker.score(tests, twins)
        check(A not in t_cells.get("twins", {}) and "sample index '1' is not a whole number" in t_errors.get("twins", {}).get(A, "")
              and "drift" not in t_errors["twins"][A] and t_cells["twins"][B]["frac"] == 1.0,
              "score(): a sample index that is not a whole number is an error of the cell by that name, %s bench/scoring.py "
              "(the copy of the rule counted 1 and \"1\" as two samples); got %s" % ("without" if standalone else "with", t_errors))
    code, out, err = _run_cli([ta, tb], twins)
    check(code == 3 and any("ERROR %s: not scored - " % A in ln and "is not a whole number" in ln for ln in out.splitlines()),
          "CLI: ... and the command line lists that cell as an ERROR, exit code 3; got %r / %r" % (code, out[-200:]))
    two = [_row("clean", ta, good_a), _row("clean", tb, good_b)]
    c1, o1, e1 = _run_cli([ta, tb], two)
    c2, o2, e2 = _run_cli([ta, tb], two, swapped=True)
    check(c1 == 0 and c2 == 0 and o1 == o2, "CLI: the results file and the instance file may be given in either order "
          "(same printout); got %r / %r / %r" % (c1, c2, (o2 or e2)[:200]))
    if standalone:
        return plain, mixed_print
    # scoring.score_cell is called for every cell - once, with every stored row of it
    class Spy(object):
        MixedSamplesError = scoring.MixedSamplesError
        calls = []

        @staticmethod
        def score_cell(cell_rows, grade):
            Spy.calls.append(len(cell_rows))
            return scoring.score_cell(cell_rows, grade)

    class Drifted(object):                       # a scoring.py that scores one cell differently
        @staticmethod
        def score_cell(cell_rows, grade):
            s = scoring.score_cell(cell_rows, grade)
            if s is not None and cell_rows[0]["model"] == "one-wrong":
                s = dict(s, frac=1.0)
            return s
    keep = checker._scoring
    try:
        checker._scoring = Spy
        code, out, err = _run_cli([ta, tb], rows[:7])           # model "resumed": 4 rows of one cell, 3 of the other
        check(code == 0 and sorted(Spy.calls) == [3, 4],
              "CLI: every cell is handed to scoring.score_cell whole (calls with %s rows, expected one of 4 and one of 3)" % Spy.calls)
        # a difference between scoring.py and the rule written out in checker.py is an ERROR of that cell
        checker._scoring = Drifted
        code, out, err = _run_cli([ta, tb], rows)
        got = _model_lines(out)
        d_line, d_more = got.get("one-wrong", ("", []))
        check(code == 3 and "NOT scored" in d_line and len(d_more) == 1 and "cell rule drift" in d_more[0]
              and got.get("resumed") == (line("resumed", 2.0), []),
              "CLI: a cell on which bench/scoring.py and checker.py disagree is listed as an ERROR (cell rule drift), exit "
              "code 3, the other cells are scored; got %r / %r" % (code, (d_line, d_more)))
        # without bench/scoring.py: the same printout, the same exit codes, and a line on stderr that says
        # which rule scored (until 2026-12-06: nothing was scored, exit code 2)
        checker._scoring = None
        code, out, err = _run_cli([ta, tb], rows)
        check((code, out) == plain and "scoring.py is not importable" in err and "copy of its cell rule" in err,
              "CLI: without bench/scoring.py the same file gives the same printout and exit code 0, and stderr says that the "
              "copy of the cell rule in checker.py scored; got %r / %r" % (code, err[:160]))
        code, out, err = _run_cli([ta, tb], mixed)
        check((code, out) == mixed_print and code == 3,
              "CLI: without bench/scoring.py the mixed cell is the same ERROR line and exit code 3; got %r" % (code,))
        cells_alone = checker.score(tests, rows)[0] if has_score else {}
        check(has_score and cells_alone["resumed"][A]["frac"] == 1.0 and abs(cells_alone["lost-sample"][A]["frac"] - 2 / 3) < 1e-12
              and checker.grade_one(ta, good_a)[0], "score() and grade_one work without bench/scoring.py")
    finally:
        checker._scoring = keep
    # stop kinds: the same answer as scoring.stop_kind for every row that records its budget
    pre = scoring_before_1211(scoring)
    differ, n_rows, held = [], 0, 0
    for count in (None, 0, 1, 900, BUDGET - 1, BUDGET, 60000, "x"):
        for done in (None, "", "stop", "length", "load"):
            for where in ("meta", "row"):
                for cap in (BUDGET, 8000):
                    for ok_http in (True, False):
                        for resp in (good_a, "", "ERROR: timed out"):
                            row = {"tier": "v2_text", "ok_http": ok_http, "eval_count": count, "response": resp,
                                   "meta": {"num_predict": cap}}
                            if done is not None:
                                (row["meta"] if where == "meta" else row)["done_reason"] = done
                            n_rows += 1
                            mine, theirs = checker.stop_kind(ta, row, resp), scoring.stop_kind(row)
                            want = stop_rule_1211(row, theirs, pre)
                            held += want != theirs
                            if mine != want:
                                differ.append((row, mine, theirs))
    check(not differ, "stop_kind gives what bench/scoring.stop_kind gives on %d synthetic rows that record meta.num_predict - "
          "None on a transport failure (ok_http false, or a text 'ERROR: ...': no answer, not an unfinished generation), "
          "'aborted' on text with no token count and a stop reason other than 'stop' (external audit 2026-12-11, 4.3.c and "
          "6.3); first difference: %s" % (n_rows, differ[:1]))
    if pre:
        print("NOTE: bench/scoring.py is older than its repair after the external audit of 2026-12-11 (6.3): %d of %d rows of "
              "the stop-kind grid were held to the rule of that repair instead of to its answer" % (held, n_rows))
    return plain, mixed_print


def scoring_before_1211(scoring):
    """True when bench/scoring.py predates its repair after the external audit of 2026-12-11 (6.3): it gives a stop
    kind to a text 'ERROR: ...' at the token cap."""
    return scoring.stop_kind({"tier": "v2_text", "ok_http": True, "response": "ERROR: x", "eval_count": 10 ** 6,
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


_STANDALONE = r"""
import sys, importlib.abc
class Block(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path, target=None):
        if name in ("response_norm", "scoring"):
            raise ImportError(name)
sys.meta_path.insert(0, Block())
sys.path.insert(0, sys.argv[1])
import selftest, checker, gen
assert checker._scoring is None and checker.NORM_SOURCE.startswith("fallback"), checker.NORM_SOURCE
selftest.check_normalisation()
suite, refs, wrongs = gen.build(gen.PUBLIC_SEED, kind="public")
plain, mixed = selftest.check_cli(suite, refs, wrongs, standalone=True)
import hashlib
print("STANDALONE checks=%d failures=%d printout=%s" % (
    selftest.COUNT[0], len(selftest.FAILS), hashlib.sha256(repr((plain, mixed)).encode("utf-8")).hexdigest()[:16]))
for m in selftest.FAILS[:10]:
    print("  - " + m)
"""


def check_audit_1211(suite, refs):
    """The repairs after the external audit of 2026-12-11 (4.3.c, 4.3.e, 4.3.f, 4.3.i, 4.4.e, 4.4.f,
    4.4.g, 4.4.i), each with the case that showed the defect - on the public instance set built in
    memory. What stays as it was is checked too: the same value given twice, and '[] (no conflicts)'
    (4.4.h, not changed: no list task of the suite has the empty list for its answer)."""
    T = dict((t["id"], t) for t in suite["tests"])
    row = {"tier": "v2_text", "ok_http": True, "eval_count": 500, "meta": {"num_predict": BUDGET, "done_reason": "stop"}}
    g = lambda tid, text: checker.grade_one(T[tid], text, row)
    ta = suite["tests"][0]
    good_a = refs[ta["id"]]
    # 4.3.c / 4.3.f: a transport failure has no stop kind; the order of the questions
    capped = dict(_row("m", ta, ""), eval_count=BUDGET)
    kinds = [checker.stop_kind(ta, dict(capped, ok_http=False), ""),
             checker.stop_kind(ta, dict(_row("m", ta, good_a), ok_http=False, meta={"num_predict": BUDGET, "done_reason": "length"}), good_a)]
    check(kinds == [None, None], "audit 4.3.c: stop_kind of a row with ok_http false is None at the cap and with done_reason "
          "length (aggregate.py counted it as 'no answer' AND as an unfinished generation)", kinds)
    got = [checker.grade_one(ta, "", capped)[1], checker.grade_one(ta, "", dict(_row("m", ta, ""), eval_count="abc"))[1],
           checker.grade_one(ta, "", _row("m", ta, ""))[1], checker.grade_one(ta, good_a, dict(capped, ok_http=False))[1]]
    check(got[0].startswith("unfinished (cap)") and got[1].startswith("damaged row: eval_count 'abc'")
          and got[2] == checker.NO_ANSWER + " (empty response)" and got[3].startswith(checker.NO_ANSWER),
          "audit 4.3.f: an empty reply at the cap is named as unfinished, on a damaged row as damaged, else as empty; a "
          "transport failure first of all (until 2026-12-11 the empty reply was named first)", got)
    # 4.3.e: an annulled test counts nowhere on the command line
    tb = suite["tests"][1]
    tc = dict(suite["tests"][2], annulled={"date": "2026-12-11", "reason": "self-test"})
    rows = [_row("full", ta, good_a, k) for k in (1, 2, 3)] + [_row("full", tb, refs[tb["id"]], k) for k in (1, 2, 3)]
    code, out, err = _run_cli([ta, tb, tc], rows + [dict(_row("full", tc, refs[tc["id"]], 1), eval_count="abc")])
    line = _model_lines(out).get("full", ("", []))[0]
    check(code == 0 and "2.00 / 2" in line and "NOT scored" not in line and "INCOMPLETE" not in line
          and ("annulled, in no sum and no count: %s" % tc["id"]) in out and "[annulled: in no count]" in out,
          "audit 4.3.e: an annulled test is listed, is in no sum and no count, and a cell of it that cannot be scored leaves "
          "the exit code at 0 (until 2026-12-11 the field was not read)", (code, out[-300:]))
    # 4.3.i: cells of unequal size are no suite score; an unreadable tests file is a message and exit code 1
    uneven = [_row("uneven", ta, good_a, k) for k in (1, 2, 3)] + [_row("uneven", tb, refs[tb["id"]], 1)]
    code, out, err = _run_cli([ta, tb], uneven)
    line = _model_lines(out).get("uneven", ("", []))[0]
    check(code == 0 and "[INCOMPLETE: cells hold 1 to 3 samples - not a suite score]" in line,
          "audit 4.3.i: a sum over cells of 1 and 3 samples is marked INCOMPLETE, as the coding and long-context checkers "
          "and aggregate.py mark it", line)
    tmp = tempfile.mkdtemp(prefix="v2_text_selftest_")
    try:
        rf = os.path.join(tmp, "results_v2_text.jsonl")
        with open(rf, "w", encoding="utf-8") as f:
            f.write(json.dumps(uneven[0]) + "\n")
        for content, what in ((None, "a tests file that is not there"), ("[1, 2]", "a tests file that is no tests file"),
                              ('{"tests": [', "a tests file that is not JSON")):
            tf = os.path.join(tmp, "tests.json")
            if content is not None:
                with open(tf, "w", encoding="utf-8") as f:
                    f.write(content)
            o, e = io.StringIO(), io.StringIO()
            try:
                with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
                    code = checker.main([rf, tf])
            except BaseException as x:                   # noqa: BLE001 - a traceback or SystemExit is the failure
                code = "raised %s" % type(x).__name__
            check(code == 1 and "nothing was scored" in e.getvalue() and not o.getvalue().strip(),
                  "audit 4.3.i: %s - a message and exit code 1, not a traceback" % what, (code, e.getvalue()[:160]))
            if os.path.exists(tf):
                os.remove(tf)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # 4.4.e: a field of the brief given twice with two values fails; the same value twice is as before
    brief = refs["r03_work_brief"]
    head = dict((l.split(":", 1)[0], l) for l in brief.splitlines() if l.split(":", 1)[0] in ("TITLE", "OWNER", "DUE"))
    other_owner = T["r03_work_brief"]["not_owner"][0]
    for label, text in (("OWNER", brief.replace(head["OWNER"] + "\n", head["OWNER"] + "\nOWNER: %s\n" % other_owner)),
                        ("DUE", brief.replace(head["DUE"] + "\n", head["DUE"] + "\nDUE: 2031-07-01\n")),
                        ("TITLE", brief.replace(head["TITLE"] + "\n", "TITLE: Other things\n" + head["TITLE"] + "\n"))):
        ok, why = g("r03_work_brief", text)
        check(not ok and ("field %s is given twice, with two values" % label) in why,
              "audit 4.4.e: a brief that gives %s twice, with two values, fails (until 2026-12-11 the first one was taken "
              "and the brief passed)" % label, why)
    for label in ("OWNER", "DUE"):
        ok, why = g("r03_work_brief", brief.replace(head[label] + "\n", head[label] + "\n" + head[label] + "\n"))
        check(ok, "audit 4.4.e: a brief that gives %s twice with the same value passes, as before" % label, why)
    due = datetime.date.fromisoformat(head["DUE"].split(":", 1)[1].strip())
    for again in ("OWNER: " + head["OWNER"].split(":", 1)[1].strip().upper(),
                  "DUE: %d %s %d" % (due.day, due.strftime("%B"), due.year)):
        ok, why = g("r03_work_brief", brief.replace(head[again[:again.index(":")]] + "\n",
                                                    head[again[:again.index(":")]] + "\n" + again + "\n"))
        check(ok, "audit 4.4.e: a brief that gives a field twice with the same value in another spelling (%s) passes"
              % again.split(":")[0], why)
    # 4.4.f: a numbered line in bold ("**1.** ") is a numbered line
    bold = re.sub(r"(?m)^(\d+)\. ", r"**\1.** ", brief)
    check(g("r03_work_brief", bold)[0], "audit 4.4.f: the steps of the brief numbered '**1.** ' pass, as '1. ' does",
          g("r03_work_brief", bold))
    code_only = re.sub(r"(?m)^(\*\*\d+\.\*\* ).*?([A-Z]{2}-\d+)$", r"\1\2", bold)
    ok, why = g("r03_work_brief", code_only)
    check(not ok and "only a code" in why, "audit 4.4.f: a step '**1.** VA-63' is only a code and fails, as '1. VA-63' does "
          "(until 2026-12-11 the bold number hid it)", why)
    lines = refs["r02_exact_lines"].split("\n")
    body = [l for l in lines if l and l not in ("BEGIN", "END")]
    exact = "BEGIN\n" + "\n".join("**%d.** %s" % (i, l) for i, l in enumerate(body, 1)) + "\nEND"
    check(g("r02_exact_lines", exact)[0], "audit 4.4.f: exact lines numbered '**1.** ' pass, as '1. ' does",
          g("r02_exact_lines", exact))
    tl = refs["r01_timeline"].split("\n")
    events = [l for l in tl if l and l not in ("BEGIN", "END")]
    as_bold = "BEGIN\n" + "\n".join("**%d.** %s" % (i, l) for i, l in enumerate(events, 1)) + "\nEND"
    check(g("r01_timeline", as_bold)[0], "audit 4.4.f: timeline lines numbered '**1.** ' pass, as '1. ' does",
          g("r01_timeline", as_bold))
    # 4.4.g: AM / PM after the time counts only when blanks alone stand between them
    first_time, first_code = events[0].split()[0], events[0].split()[1]
    for text, want, what in (("%s - PM team signs %s off" % (first_time, first_code), True, "'<time> - PM team ...'"),
                             ("%s: AM shift signs %s off" % (first_time, first_code), True, "'<time>: AM shift ...'"),
                             ("%s PM team signs %s off" % (first_time, first_code), False, "'<time> PM team ...'")):
        ok, why = g("r01_timeline", "BEGIN\n" + "\n".join([text] + events[1:]) + "\nEND")
        check(ok == want, "audit 4.4.g: a timeline whose first line reads %s %s (%s)" % (
            what, "passes" if want else "fails", "a word of the description, not a time of day" if want else
            "'07:00 PM' is a time of day of its own - left failing on purpose"), why)
    # 4.4.i: a broken final JSON with a comment, or with keys without quotes, is a broken final - the draft is not graded
    t01 = T["t01_region_totals"]
    good = json.dumps(t01["expected"])
    wrong = json.loads(good)
    wrong[0]["units"] += 1
    wrong = json.dumps(wrong)
    for what, final in (("a // comment", wrong.replace("[", "[ // final\n", 1)), ("a # comment", wrong.replace("[", "[ # final\n", 1)),
                        ("a /* */ comment", wrong.replace("[", "[ /* final */\n", 1)),
                        ("keys without quotes", re.sub(r'"(\w+)":', r"\1:", wrong))):
        ok, why = g("t01_region_totals", "Draft:\n" + good + "\nFinal answer:\n" + final)
        check(not ok and "does not parse" in why,
              "audit 4.4.i: a right draft and a final JSON with %s that does not parse fails (until 2026-12-11 the draft was "
              "graded)" % what, why)
    check(g("t01_region_totals", good)[0] and g("t01_region_totals", "Draft:\n" + wrong + "\nFinal answer:\n" + good)[0],
          "audit 4.4.i: the right JSON passes, and so does a wrong draft followed by the right final JSON")
    # 4.4.h (not changed): '[] (no conflicts)' after the empty list is not the bare list the task asks for
    empty = dict(t01, expected=[])
    check(not checker.grade_one(empty, "[] (no conflicts)", row)[0] and checker.grade_one(empty, "[]", row)[0],
          "audit 4.4.h, as it was: for a list whose answer were empty, '[]' passes and '[] (no conflicts)' fails")
    check_audit_1211_review2(suite, refs, T, row, g, ta, good_a, brief, head, other_owner, t01, good)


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


def check_audit_1211_review2(suite, refs, T, row, g, ta, good_a, brief, head, other_owner, t01, good):
    """The second review of the repairs of 2026-12-11: each problem it found, with the case that showed it."""
    # 4.4.i: the gap pattern is read in one way only - a run of '//' or '#' cost exponential time (28 s for 20 pairs)
    keys = list(t01["expected"][0])
    for what, text in (("'[' and 5,000 x '//'", "[" + "//" * 5000), ("'[ ' and 5,000 x '# '", "[ " + "# " * 5000 + "x"),
                       ("'[' and a line of 5,000 x '#'", "[\n" + "#" * 5000 + "\n"), ("'{' and 5,000 x '//'", "{" + "//" * 5000),
                       ("'[' and 24 x '//' (the size that took hours)", "[" + "//" * 24 + "x"),
                       ("21,000 x '[/*'", "[/*" * 21000), ("16,000 x '[ # [ '", "[ # [ " * 16000)):
        t0 = time.process_time()
        for want in (list, dict):
            checker.json_answer(text, want, records=want is list, keys=keys)
        dt = time.process_time() - t0
        check(dt < 2.0, "review 4.4.i: json_answer reads %s in %.2f s of CPU time (limit 2 s; the first pattern of 2026-12-11 "
              "backtracked exponentially on runs of '//' and '#')" % (what, dt))
    # 4.4.i: a remark on the shape of the answer, with keys without quotes and the names of types, is no broken final
    for remark in ("Shape used: [{%s: str, %s: int}]" % (keys[0], keys[-1]), "[{%s: string, %s: number}]" % (keys[0], keys[-1])):
        ok, why = g("t01_region_totals", good + "\n\n" + remark)
        check(ok, "review 4.4.i: the right JSON followed by the remark %r passes (keys without quotes before the name of a "
              "type are no final answer; the first form of the repair failed it)" % remark, why)
    ok, why = g("t01_region_totals", good + '\n\nShape: [{"%s": str}]' % keys[0])
    check(not ok and "does not parse" in why, "review 4.4.i, as before 2026-12-11: a remark on the shape whose key stands in "
          "quotes is read as a broken final (a known limit, README)", why)
    # 4.4.i: the window of 1,000 characters is for the new forms only - a broken final whose first quoted key stands 1,100
    # blanks or line breaks after its bracket failed on 931675d and must still fail (the window alone let the wrong final
    # pass and graded the right draft above it; integration of 2026-12-12)
    wrong01 = json.loads(json.dumps(t01["expected"]))
    wrong01[0][keys[-1]] = (wrong01[0][keys[-1]] + 1) if isinstance(wrong01[0][keys[-1]], int) else "x"
    body01 = json.dumps(wrong01)[1:].replace("}]", "},]")
    for gap, what in ((" " * 1100, "1,100 blanks"), ("\n" * 1100, "1,100 line breaks"), (" " * 10, "10 blanks")):
        ok, why = g("t01_region_totals", "Draft:\n" + json.dumps(t01["expected"]) + "\nFinal answer:\n[" + gap + body01)
        check(not ok and "does not parse" in why, "review 4.4.i: a right draft, then a broken final whose first quoted key "
              "stands %s after its bracket, fails as on 931675d (the window does not hide it)" % what, why)
    for what, text in (("'[' and 200,000 blanks", "[" * 1000 + " " * 200000), ("5,000 x '[' and 40 blanks", ("[" + " " * 40) * 5000)):
        t0 = time.process_time()
        for want in (list, dict):
            checker.json_answer(text, want, records=want is list, keys=keys)
        dt = time.process_time() - t0
        check(dt < 2.0, "review 4.4.i: the unwindowed pattern of 931675d stays linear: json_answer reads %s in %.2f s of CPU "
              "time (limit 2 s)" % (what, dt))
    # 4.4.e: a labelled line under STEPS is a step, unless the steps are numbered and it carries no list marker
    lines_b = brief.splitlines()
    idx = [i for i, l in enumerate(lines_b) if re.match(r"\d+\. ", l)]

    def steps_as(marker, label, at):
        out = list(lines_b)
        for n, i in enumerate(idx):
            body = re.sub(r"^\d+\. ", "", out[i])
            if n == at:
                body = "%s: %s" % (label, body[0].lower() + body[1:])
            out[i] = marker + body
        return "\n".join(out)
    for label, at in (("Due", 0), ("Title", 1), ("Owner", 2)):
        for marker, what in (("- ", "bulleted"), ("", "unmarked (the steps are not numbered)")):
            ok, why = g("r03_work_brief", steps_as(marker, label, at))
            check(ok, "review 4.4.e: a %s step that begins with '%s:' is a step, not a second %s (the first form of the "
                  "check of 2026-12-11 failed the brief)" % (what, label, label.upper()), why)
    end = brief.rindex("END")
    ok, why = g("r03_work_brief", brief[:end] + "OWNER: %s\n" % other_owner + brief[end:])
    check(not ok and "field OWNER is given twice" in why, "review 4.4.e: under numbered steps, a line 'OWNER: <another "
          "name>' without a number is no step - it is a second OWNER and fails", why)
    ok, why = g("r03_work_brief", brief[:end] + head["OWNER"] + "\n" + brief[end:])
    check(ok, "review 4.4.e: under numbered steps, the same OWNER once more passes", why)
    # 4.3.c / 6.3 of bench/scoring.py, followed here: a text 'ERROR: ...' is a transport failure; text with no token
    # count and a stop reason other than 'stop' is aborted
    err = dict(_row("m", ta, "ERROR: timed out"), eval_count=BUDGET)
    err_len = _row("m", ta, "ERROR: timed out")
    err_len["meta"]["done_reason"] = "length"
    got = [checker.stop_kind(ta, err, err["response"]), checker.stop_kind(ta, err_len, err_len["response"]),
           checker.grade_one(ta, err["response"], err)]
    check(got == [None, None, (False, checker.NO_ANSWER + " (transport failure)")],
          "review 4.3.c: a text 'ERROR: ...' (ok_http true) has no stop kind at the cap or with done_reason length, and "
          "holds no answer (aggregate.py reads it as no answer; until then it was also an unfinished generation)", got)
    for reason in ("error", "unload"):
        r = _row("m", ta, good_a, eval_count=0)
        r["meta"]["done_reason"] = reason
        got = (checker.stop_kind(ta, r, good_a), checker.grade_one(ta, good_a, r))
        check(got[0] == "aborted" and not got[1][0] and got[1][1].startswith("unfinished (aborted)") and reason in got[1][1],
              "review 6.3: text with 0 tokens and the stop reason %r is aborted, as bench/scoring.py reads it since its "
              "repair (until then: finished, and graded)" % reason, got)
    r = _row("m", ta, good_a, eval_count=0)
    check(checker.stop_kind(ta, r, good_a) is None and checker.grade_one(ta, good_a, r)[0],
          "review 6.3: text with 0 tokens and the stop reason 'stop' is finished, as before")
    # 3.1: the copy of the normaliser follows the repair of bench/response_norm.py
    for raw, want in NORM_1211:
        got = checker.builtin_normalize(raw)
        check(got == want, "audit 3.1: the copy of the normaliser gives %r for %r (got %r)" % (want, raw[:60], got))
    for raw, want in UNCLOSED_1211:
        got = checker.builtin_reasoning_unclosed(raw)
        check(got is want, "audit 3.1: the copy of reasoning_unclosed gives %r for %r" % (want, raw[:60]), got)
    # 3.1: the verdicts, with the normaliser in use (bench/response_norm.py where it can be imported) and with the copy
    t2 = T["r02_exact_lines"]
    body = "\n".join(l for l in refs["r02_exact_lines"].split("\n") if l and l not in ("BEGIN", "END"))
    be = "BEGIN\n" + body + "\nEND"
    cases = [("3.1.1.c a Gemma 'final' block and a closing line", "<|channel>thought\n" + COT + "<channel|>\n<|channel>final\n"
              + be + "<channel|>\nHope this helps!", True),
             ("3.1.1.c a Gemma 'final' block, the lines bare", "<|channel>thought\n" + COT + "<channel|>\n<|channel>final\n"
              + body + "<channel|>", True),
             ("3.1.1.a a second Inkling terminator and a closing line", "<|content_thinking|>" + COT + "<|end_message|>" + be
              + "<|end_message|>\nHope this helps!", True),
             ("3.1.2 a harmony analysis block left open", "<|channel|>analysis<|message|>" + body, False),
             ("3.1.3 a harmony token quoted in closed reasoning", "<think>the token <|message|>wrong<|end|> is harmony</think>\n"
              + body, True),
             ("3.1.4.a <thinking> never closed", "<thinking>\n" + body, False),
             ("3.1.4.b a closed <thinking> block, then the lines", "<thinking>draft line</thinking>\n" + body, True),
             ("as before: one Gemma thought block", "<|channel>thought\n" + COT + "<channel|>" + body, True)]
    keep = (checker.normalize, checker.reasoning_unclosed, checker._final_channel, checker.REASONING_ONLY_IS_REPLY)
    which_ones = ("in use", "copy")
    canon = sys.modules.get("response_norm")
    if checker.normalize is not checker.builtin_normalize and canon is not None and not hasattr(canon, "_fold_paired"):
        # the copy-equality check has failed already and says why; these verdicts are checked with the copy only
        which_ones = ("copy",)
        print("NOTE: bench/response_norm.py is older than its repair after the external audit of 2026-12-11 (3.1): the "
              "verdicts of section 3.1 are checked with the built-in copy only (the copy check above fails until the two "
              "files are merged)")
    try:
        for which in which_ones:
            if which == "copy":
                checker.normalize, checker.reasoning_unclosed, checker._final_channel = (
                    checker.builtin_normalize, checker.builtin_reasoning_unclosed, checker.builtin_final_channel)
            for setting in (True, False):
                checker.REASONING_ONLY_IS_REPLY = setting
                for what, text, want in cases:
                    ok, why = checker.grade_one(t2, text, row)
                    check(ok is want, "audit 3.1 (%s normaliser, REASONING_ONLY_IS_REPLY=%s): %s - %s%s" % (
                        "the" if which == "in use" else "the built-in copy of the", setting, what,
                        "passes" if want else "fails", "" if what.startswith("as before") else
                        " (until 2026-12-11 the other way)"), why)
    finally:
        checker.normalize, checker.reasoning_unclosed, checker._final_channel, checker.REASONING_ONLY_IS_REPLY = keep


def check_standalone(plain, mixed):
    """The suite directory on its own: response_norm and scoring are not importable. The value checks,
    the stop kinds and the command line give the same results - the printout of the CLI fixture is
    compared by its hash with the one produced here, with bench/scoring.py."""
    import hashlib
    out = subprocess.run([sys.executable, "-B", "-c", _STANDALONE, HERE], capture_output=True)
    txt = out.stdout.decode("utf-8", "replace").strip()
    first = txt.splitlines()[0] if txt else out.stderr.decode("utf-8", "replace")[-300:]
    want = hashlib.sha256(repr((plain, mixed)).encode("utf-8")).hexdigest()[:16]
    print("stand-alone (response_norm / scoring not importable): %s" % first)
    check(out.returncode == 0 and first.startswith("STANDALONE") and " failures=0 " in first and first.endswith("printout=" + want),
          "without the benchmark's modules the checker gives the same verdicts, stop kinds, cell scores and printout (%s)" % first)


def main(argv=None):
    try:                                # a failure message may quote a reply that the console code page cannot show
        sys.stdout.reconfigure(errors="backslashreplace")
    except Exception:
        pass
    argv = list(sys.argv[1:] if argv is None else argv)
    quick = "--quick" in argv
    show_live = "--show-live" in argv
    which = argv[argv.index("--set") + 1] if "--set" in argv and argv.index("--set") + 1 < len(argv) else "both"
    if which not in ("public", "live", "both"):
        print("usage: python selftest.py [--set public|live|both] [--quick] [--show-live]")
        return 2
    t0 = time.time()
    check_normalisation()
    loaded = {}
    for kind in ("public", "live"):
        if which not in (kind, "both"):
            continue
        tests_file, ref_dir = SETS[kind]
        path = os.path.join(HERE, tests_file)
        if not os.path.exists(path):
            if kind == "live" and which == "both":
                print("NOTE: %s is not here - the live set was not checked (python gen.py --live builds it)" % tests_file)
                continue
            check(False, "%s is missing - run: python gen.py --%s" % (tests_file, kind))
            continue
        with open(path, encoding="ascii") as f:
            disk = json.load(f)
        label = "%s set" % kind
        HIDE[0] = kind == "live" and not show_live
        try:
            check_contract(disk, kind)
            built = check_disk(disk, kind)
            if built is None:
                print("NOTE: the live seed file is not on this machine - that %s is what gen.py --live builds was NOT checked; "
                      "the references were read from %s/" % (tests_file, ref_dir))
                refs, wrongs = read_refs(disk, kind)
            else:
                _, refs, wrongs = built
            rows = check_suite(disk, refs, wrongs, label)
            n_instr = check_instructions(disk, refs, label)
            check_reasoning_only(disk, refs)
        finally:
            HIDE[0] = False
        loaded[kind] = disk
        print("%s (%s): seed %s, instance set %s, %d instructions of the prompts exercised" % (
            tests_file, label, disk["seed"], disk["instance_set"], n_instr))
        print("%-24s %-13s %4s %4s %9s %11s %9s %7s" % ("task", "category", "diff", "ref", "renderings",
                                                        "wrong fail", "no-answer", "solver"))
        for tid, cat, diff, ok, n_good, n_wrong, n_w, n_bad, solved in rows:
            print("%-24s %-13s %4d %4s %9d %8d/%-2d %9d %7s" % (tid, cat, diff, "PASS" if ok else "FAIL", n_good,
                                                             n_wrong, n_w, n_bad, solved))
    if "public" in loaded and "live" in loaded:
        # the guarantee of gen.build (check_seed_protection), seen on the two sets on disk: it holds for
        # every live seed by construction, so a season rotation cannot break this check
        # (a task named in gen.SAME_PROMPT_AS_PUBLIC_ALLOWED is the documented exception and is left out)
        same = [a["id"] for a, b in zip(loaded["public"]["tests"], loaded["live"]["tests"])
                if a["prompt"] == b["prompt"] and a["id"] not in gen.SAME_PROMPT_AS_PUBLIC_ALLOWED]
        check(not same and loaded["public"]["instance_set"] != loaded["live"]["instance_set"],
              "no task of the live set has the prompt it has in the public set (identical: %s)%s"
              % (", ".join(same) or "none", exempt_note()))
    # the command line, the degenerate replies and the stand-alone run use a public instance set built
    # in memory: nothing of the live set gets into a fixture or a message
    pub, pub_refs, pub_wrongs = gen.build(gen.PUBLIC_SEED, kind="public")
    n_before = COUNT[0]
    n_norm = check_normaliser_copy()
    print("normaliser: %s" % ("the copy in checker.py equals bench/response_norm.py on %d texts" % n_norm if n_norm
                              else "bench/response_norm.py is not importable from here - its copy in checker.py was "
                                   "checked by the value checks only"))
    alone = getattr(checker, "_scoring", None) is None
    if alone:                                   # the suite directory on its own (a copy without the benchmark around it)
        print("NOTE: bench/scoring.py is not importable from here - the command line was checked on the cell rule as it is "
              "written in checker.py; the comparison with scoring.py was skipped")
    printed = check_cli(pub, pub_refs, pub_wrongs, standalone=alone)
    check_audit_1211(pub, pub_refs)
    n_cli = COUNT[0] - n_before
    if printed is not None:
        check_standalone(*printed)
    slow = check_degenerate(pub)
    check_seed_rules("live" in loaded)
    check_seed_protection(quick)
    print("normalisation module: %s" % checker.NORM_SOURCE)
    print("command line: %d checks of checker.py's scoring against %s" % (
        n_cli, getattr(getattr(checker, "_scoring", None), "__file__", None) or "bench/scoring.py (NOT importable)"))
    print("degenerate replies: %d loops x %d tasks, slowest verification %.3f s of CPU time (%s on %s), limit %.0f s"
          % (len(DEGENERATE), len(pub["tests"]), slow[0], slow[1], slow[2], TIME_LIMIT))
    seeds = [] if quick else EXTRA_SEEDS
    for seed in seeds:
        s2, r2, w2 = gen.build(seed)
        check_contract(s2, "custom")
        rr = check_suite(s2, r2, w2, "seed %d" % seed)
        n2 = check_instructions(s2, r2, "seed %d" % seed)
        same_prompts = sum(1 for a, b in zip(s2["tests"], pub["tests"])
                           if a["prompt"] == b["prompt"] and a["id"] not in gen.SAME_PROMPT_AS_PUBLIC_ALLOWED)
        check(same_prompts == 0, "seed %d: %d prompts are identical to the public set%s" % (seed, same_prompts, exempt_note()))
        print("seed %-10d  22 tasks: references %d/22, wrong answers failing %d/%d, solvers ok %d/%d, instructions exercised %d"
              % (seed, sum(r[3] for r in rr), sum(r[5] for r in rr), sum(r[6] for r in rr),
                 sum(r[8] == "ok" for r in rr), sum(r[8] != "-" for r in rr), n2))
    print("slowest single verification: %.3f s of CPU time (%s); total time %.1f s" % (SLOWEST[0], SLOWEST[1], time.time() - t0))
    check(SLOWEST[0] < 20, "a verification took %.1f s of CPU time (limit 20 s)" % SLOWEST[0])
    if FAILS:
        print("\nFAILED %d of %d checks:" % (len(FAILS), COUNT[0]))
        for m in FAILS[:60]:
            print("  - " + m)
        if len(FAILS) > 60:
            print("  ... and %d more" % (len(FAILS) - 60))
        return 1
    sets = "; ".join("%s set %s" % (k, s["seed"] if k == "live" else "%s (seed %s)" % (s["instance_set"], s["seed"]))
                     for k, s in loaded.items())
    print("\nALL %d CHECKS PASSED (22 tasks; %s; %d further seeds)" % (COUNT[0], sets, len(seeds)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
