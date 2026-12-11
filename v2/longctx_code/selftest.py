#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Self-test of the long-context code suite. Exits non-zero on any failure.

    python -B selftest.py               # both instance sets that are on disk, a few minutes
    python -B selftest.py --set public  # tests_public.json + ref_public/ only
    python -B selftest.py --set live    # tests.json + ref/ only
    python -B selftest.py --seeds 5     # additionally generate 5 other instance sets (dry run)
    python -B selftest.py --width 24    # section W on all 24 fixed seeds, and print the figures of README.md

No check depends on what the live seed happens to be, nor on how many digits it has: a statement
about the generator is checked on fixed seeds (the public one, WIDTH_SEEDS and two of twelve
digits), and what is checked on the live set holds for every seed because gen.py enforces it. A
new season - a new seed and `gen.py --live` - leaves this self-test green without an edit.

Checked for EACH instance set (the check names carry [live] or [public]):
  A  contract    the tests file has the agreed fields; budget 16000; num_ctx <= 81920 and large
                 enough for the prompt (pessimistic token estimate), the chat template and the
                 budget; both token estimates recorded per test; the sizes lie in the corridors
                 the generator keeps for every seed (small tier 28,950 - 30,450 tokens by
                 characters / 3.6, large tier 55,200 - 60,000 by the pessimistic estimate); ASCII
                 only
  B  references  every reference answer passes its checker - through the REAL grading path
                 (checker.grade_one -> bench/grader.py subprocess) - and so does a second reference
                 written in another way (<id>.alt.py); the first one in several presentations:
                 bare block, with prose, behind a reasoning block that holds a wrong draft, indented
                 inside a list, with a crashing __main__ demo, with a project-style import line,
                 after a quoted snippet of the old code, followed by a usage example block, in a
                 ~~~ fence, behind a fence line with attributes, after a __future__ import
  C  wrong       every answer in wrong/ fails (at least two plausible mistakes per task, one of
                 them fitted to the visible example); so do non-answers: empty, prose only, the
                 right answer inside the reasoning only
  U  unfinished  a generation that did not finish by itself fails whatever it holds - the
                 reference answer included - and the reason names which of the three it was: token
                 cap, done_reason length, engine abort; the same answer in a finished row passes
  O  one answer  one piece of code is run per answer: a correct draft followed by a different
                 final version fails, a wrong draft followed by the right final version passes,
                 an outline or a usage example after the solution does no harm, a final version
                 that does not parse fails; a final version stays the final version when one of
                 its comments ends in dots or holds them (only a comment that BEGINS with an
                 ellipsis makes a quotation of it) - also read directly, once, on small
                 definitions
  E  generator   regenerating from the set's seed reproduces the tests file and the reference
                 directory byte for byte; the needed modules are unique and outside the last 15 %
                 of every prompt; the task text names no function of the code base where it must not
  G  scoring     three samples of one cell score as their pass fraction through scoring.score_cell
  H  hedging     bug-fix tasks: a reply that rewrites several functions of the code base in separate
                 blocks is graded as ONE answer - "it is one of these three" fails wherever the right
                 block stands, while the old code quoted next to the fix, an untouched function shown
                 for context, or a behaviour-preserving rewrite of a second function do no harm
  R  rounding    implement tasks: an answer that computes its own uplift or its own class discount
                 with any rounding but the project's fails at least ROUNDING_MIN hidden cases; so do
                 an answer with a code normaliser of its own that accepts "T-0038" and, in the
                 multi-leg task, one that checks only the first leg
Checked once:
  P  public      what the live seed protects: no prompt of the live set is the public prompt of
                 its task, and no answer of the public set passes its task in the live set (through
                 the checker); gen.py draws a task again until that holds, stops with an error
                 when it cannot (tried with a task builder of one wording), and its list of
                 exceptions is empty
  W  width       on fixed seeds (3 of the 24 seeds 910000 + 7919*k; --width N takes N): each set
                 builds with every generation-time guarantee, no task of it repeats its public
                 instance, the sizes lie in the corridors, all prompt texts of a task differ; one
                 of the seeds is a set whose small bug-fix task had the public fix as its answer
                 on the first draw and is drawn again; and the generator STOPS outside the size
                 corridors (tried with corridors that no listing can meet)
  D  parsing     the exact-value reader accepts every reasonable rendering of `ANSWER: <integer>`;
                 a dot is a decimal point and never a thousands separator; the answer line is the
                 last line that STARTS with the marker; a line that offers several values is no
                 answer - with the marker or, in the fallbacks, without it (a hedged last line, two
                 boxed values); nor is a line that denies its value ("not 4473") or that a hedge
                 word at its end or start joins to a value on another line ("4473 or" / "Or 4473.");
                 nor a value given as an approximation or a bound ("approximately 4473", "~4473",
                 "at least 4473", "4473 or so", also with punctuation or markup between the word
                 and the number), while an exact value keeps its value: next to such a word in
                 front of another number ("4473 cents (about 44.73 EUR)"), inside markup
                 ("<b>4473</b>"), behind an arrow or an ordinary "above:" ("as shown above: 4473")
  F  timing      an answer that never returns is stopped by the time limit
  K  stop kinds  the checker's own reading of "unfinished" agrees with bench/scoring.py on every
                 row that names its budget, and the checker gives the same verdicts - same reasons -
                 when it runs WITHOUT the benchmark modules (and raises, instead of guessing, for a
                 finished answer it cannot run); a row whose recorded budget is not a positive
                 whole number (-1, 0, "-1", -1.0 under each of the three keys) is a damaged row,
                 never "cut at the cap", and the budget of the test does not stand in for it; a
                 count or a budget of 10**12 or more (10**400, text of 5,000 digits) is a damaged
                 row as well - an answer, not an exception
  L  command     the command line: a run that did not reach every test is INCOMPLETE and has no
                 mean; a cell that mixes rows with and without a sample index is an error message
                 and exit code 1, not a traceback; rows generated from the other instance set are
                 refused; rows that name another token budget are listed; a complete run with
                 another number of samples per cell than a tests file asks for says both numbers;
                 a file it cannot use is a message and exit code 2; the engine's prompt token
                 counts are put next to the estimates
  S  seeds       the live set never names its seed: on the set itself, the two places where a set
                 names a seed say "live" and no number; on fixed seeds of twelve digits, the
                 generator writes the value nowhere - not into the tests file, not into a
                 reference, not into what it prints -, also for a task that is drawn again; a seed
                 that is neither public nor live is not written into the suite folder - however
                 that folder is spelled (the guard is asked directly, and gen.py is run against a
                 scratch copy of the suite) - nor is a live set of another seed file; a live seed
                 file holding the public seed is refused

Sections D (regression block), H and R exist because an independent attack on the first version
of this suite found exactly these holes; U, O, the dot rule of D, K and L because the third
external review (2026-12-06) found those; the dotted-comment cases of O, the no-marker cases of D
and the spellings of S because the review of that repair (2026-12-07) found those; the denied and
the line-joined values of D because that review listed them as what the reader still let pass.
P, W, the corridors of A, the budgets of K and the approximations of D exist because of the fourth
external review (2026-12-08): statements read off one pair of sets had been written down as
properties of the generator (3.1), a recorded budget of -1 made every row "cut at the cap" (3.4),
and a hedged number passed (3.7.2). The review of that work (2026-12-08) found that the new rule
for approximations failed exact answers in markup or after "above:", that the search for the live
seed in the live set failed for a short seed, that no check made the size stops act, and that a
budget of 10**400 ended in an exception: the second half of the lists of D, the form of S on the
live set, the stops of W and the large numbers of K and L.
"""
import ast
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)

# the grader builds its sandboxes under TEMP: give this run a private one and leave nothing behind
ROOT = tempfile.mkdtemp(prefix="selftest_longctx_")
os.environ["TEMP"] = os.environ["TMP"] = ROOT
tempfile.tempdir = ROOT

import checker   # noqa: E402
import gen       # noqa: E402
import lc_tasks  # noqa: E402

RESULTS = []
SETS = (("live", "tests.json", "ref"), ("public", "tests_public.json", "ref_public"))
BUDGET = 16000


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    line = "%s  %s%s" % ("PASS" if ok else "FAIL", name, ("   <- " + str(detail)[:300]) if (detail and not ok) else "")
    print(line.encode("ascii", "backslashreplace").decode("ascii"))      # the console may be cp1252
    return ok


def note(text):
    print("NOTE  " + text)


def fenced(code):
    return "```python\n" + code.rstrip("\n") + "\n```\n"


def row_of(response, kind, named=True):
    """A stored row for `response` whose generation ended in the given way. `named`: the row names
    its budget in meta.num_predict (as the v2 runners write it); otherwise it has no meta at all."""
    row = {"tier": "v2_longctx_code", "ok_http": True, "response": response, "eval_count": 900}
    meta = {"num_predict": BUDGET} if named else {}
    if kind == "cap":
        row["eval_count"] = BUDGET
    elif kind == "length":
        meta["done_reason"] = "length"
    elif kind == "aborted":
        row["eval_count"] = None
        meta["done_reason"] = ""
    elif kind == "finished":
        meta["done_reason"] = "stop"
    else:
        raise ValueError(kind)
    if meta:
        row["meta"] = meta
    return row


# The three reasons, written out: taken from checker.STOP_WORDING they would follow any change of
# the wording, and a checker that gave one wording to all three kinds of stop would still pass.
UNFINISHED = {"cap": "unfinished: cut at the token cap",
              "length": "unfinished: the engine stopped it with done_reason length",
              "aborted": "unfinished: the engine aborted the generation"}


def some_definition(test):
    """(section, name) of some function of the listing - for the import-style presentation."""
    m = re.search(r"# ===== module: (\w+) =====\n\"\"\".*?\"\"\"\n(?:[^\n]*\n)*?def (\w+)\(", test["preamble"], re.S)
    return m.group(1), m.group(2)


def source_of(test, name):
    """The text of the top-level function `name` exactly as the listing has it."""
    tree = ast.parse(test["preamble"])
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    return ast.get_source_segment(test["preamble"], node)


def failed_cases(why):
    m = re.search(r"(\d+) of \d+ hidden cases failed", why)
    return int(m.group(1)) if m else 0


def broken(code):
    """`code` with the colon of its first `def` line removed: the same definition, a syntax error."""
    lines = code.split("\n")
    i = next(k for k, l in enumerate(lines) if l.startswith("def "))
    lines[i] = lines[i].rstrip().rstrip(":")
    return "\n".join(lines)


def outline(code, name=None):
    """The `def` line of function `name` in `code` (default: its first `def` line) with `...` for a body."""
    start = "def %s(" % name if name else "def "
    return next(l for l in code.split("\n") if l.startswith(start)) + "\n    ...\n"


def with_tail(code, comment):
    """`code` with `comment` after its last line: the same function, one comment more."""
    return code.rstrip("\n") + "  " + comment + "\n"


def with_line(code, line, name=None):
    """`code` with `line` as the first line of the body of function `name` (default: its first `def`)."""
    start = "def %s(" % name if name else "def "
    lines = code.rstrip("\n").split("\n")
    i = next(k for k, l in enumerate(lines) if l.startswith(start))
    return "\n".join(lines[:i + 1] + ["    " + line] + lines[i + 1:]) + "\n"


def recap(code, middle, name=None):
    """The `def` line of function `name` in `code`, the line `middle`, and the last line of `code`:
    the function quoted with its middle left out."""
    return outline(code, name).split("\n")[0] + "\n    " + middle + "\n" + code.rstrip("\n").split("\n")[-1] + "\n"


def run_cli(args):
    """(exit code, printed text) of checker.main(args)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = checker.main(args)
    return code, out.getvalue()


def size_corridors(suite):
    """{"small": (low, high) of characters / 3.6, "large": (low, high) of the pessimistic estimate}
    - the sizes the generator can give a prompt of a set built with the suite's own parameters,
    for EVERY seed, because lc_tasks.Layout stops the generator outside them:
      small  a listing built as asked for has lc_tasks.BUILT_FILL of the characters asked for;
      large  the room (min(MAX_PROMPT_TOKENS, what the context leaves)) decides the size: the
             listing is shrunk until its pessimistic estimate is at most the room, and must fill
             at least lc_tasks.SHRUNK_FILL_MIN of it."""
    g = suite["generator"]
    room = int(min(g["num_ctx"] - g["budget_tokens"] - gen.CHAT_OVERHEAD, g["max_prompt_tokens"]) / g["token_scale"])
    low, high = getattr(lc_tasks, "BUILT_FILL", (0.97, 1.012))
    return {"small": (int(round(low * g["small_tokens"])), int(round(high * g["small_tokens"]))),
            "large": (int(getattr(lc_tasks, "SHRUNK_FILL_MIN", 0.92) * room * g["token_scale"]), int(room * g["token_scale"]))}


def size_checks(suite):
    """[(name, ok, detail)]: the prompts of `suite` have the sizes the generator can give them.
    The corridors hold for every seed (size_corridors), so these checks say nothing about the
    particular set - they cannot fail after a new seed. The requested sizes are those of the
    suite's two sets: 30,000 tokens by characters / 3.6, and a cap of 60,000 by the pessimistic
    estimate."""
    g, tests = suite["generator"], suite["tests"]
    low_s, high_s = size_corridors(suite)["small"]
    low_l, high_l = size_corridors(suite)["large"]
    tiers = {s: [t["prompt_tokens_estimated"] for t in tests if t["meta"]["size_tier"] == s] for s in ("small", "large")}
    return [
        ("the generator's sizes are the suite's: small tier 30,000 tokens by characters / 3.6, no prompt above 60,000 "
         "by the pessimistic estimate, budget %d in a context of %d" % (gen.BUDGET_TOKENS, gen.NUM_CTX),
         (g["small_tokens"], g["max_prompt_tokens"], g["budget_tokens"], g["num_ctx"], g["token_scale"])
         == (30000, gen.MAX_PROMPT_TOKENS, gen.BUDGET_TOKENS, gen.NUM_CTX, 1.0) and gen.MAX_PROMPT_TOKENS == 60000, g),
        ("three small prompts of %d to %d tokens by characters / 3.6 (the corridor the generator keeps for every seed)"
         % (low_s, high_s),
         len(tiers["small"]) == 3 and all(low_s <= e["chars_div_3_6"] <= high_s for e in tiers["small"]), tiers["small"]),
        ("three large prompts of %d to %d tokens by the pessimistic estimate (the corridor the generator keeps for "
         "every seed)" % (low_l, high_l),
         len(tiers["large"]) == 3 and all(low_l <= e["pessimistic"] <= high_l for e in tiers["large"]), tiers["large"]),
        ("the largest prompt the generator can build, the answer budget and the chat template fit into the context: "
         "%d + %d + %d <= %d" % (high_l, g["budget_tokens"], gen.CHAT_OVERHEAD, g["num_ctx"]),
         high_l + g["budget_tokens"] + gen.CHAT_OVERHEAD <= g["num_ctx"], (high_l, g["budget_tokens"], g["num_ctx"])),
    ]


# ================================================================================================
# one instance set
# ================================================================================================
def run_set(set_name, tests_name, ref_name, state):
    tag = "[%s] " % set_name
    tests_path = os.path.join(HERE, tests_name)
    suite = json.load(open(tests_path, encoding="utf-8"))
    tests = suite["tests"]
    ref_dir = os.path.join(HERE, ref_name)

    # ---- A: contract ------------------------------------------------------------------------
    # the fingerprint of the set's content: both sets carry it as "instance_set", and the seed entry
    # of a live set is the word "live" with it - what the runners copy into every row
    ident = gen.instance_id(tests)
    want_seed = "live-" + ident if set_name == "live" else gen.SEED_PUBLIC
    check(tag + "A suite header: suite, task-set name, which seed", suite.get("suite") == "longctx_code"
          and suite.get("benchmark") == "v2.0" and suite.get("set") == set_name and suite.get("seed") == want_seed
          and type(suite.get("seed")) is type(want_seed), {k: v for k, v in suite.items() if k != "tests"})
    check(tag + "A the header carries the fingerprint of the tests it holds (instance_set, 12 hex digits)",
          suite.get("instance_set") == ident and re.fullmatch(r"[0-9a-f]{12}", ident) is not None,
          (suite.get("instance_set"), ident))
    check(tag + "A six tasks, unique ids", len(tests) == 6 and len(set(t["id"] for t in tests)) == 6)
    for t in tests:
        need = ("id", "title", "category", "difficulty", "prompt", "verify_type", "budget_tokens", "num_ctx",
                "prompt_tokens_estimated")
        missing = [k for k in need if k not in t]
        m = t["meta"]
        est = t.get("prompt_tokens_estimated") or {}
        dense = int(lc_tasks.est_tokens_dense(t["prompt"]) * m["token_scale"])
        ok = (not missing and 1 <= t["difficulty"] <= 5 and t["budget_tokens"] == BUDGET == gen.BUDGET_TOKENS
              and t["num_ctx"] <= 81920
              and dense + m["chat_overhead_tokens"] + t["budget_tokens"] <= t["num_ctx"]
              and m["prompt_chars"] == len(t["prompt"])
              and m["prompt_tokens_est"] == lc_tasks.est_tokens(t["prompt"]))
        if t["verify_type"] == "python":
            ok = ok and all(k in t for k in ("lang", "preamble", "asserts"))
        else:
            ok = ok and t["verify_type"] == "exact_int" and isinstance(t["expected"], int)
        check(tag + "A contract %s" % t["id"], ok, missing)
        check(tag + "A %s records both token estimates of its prompt, marked as not measured" % t["id"],
              est == {"chars_div_3_6": lc_tasks.est_tokens(t["prompt"]), "pessimistic": dense, "measured": False}
              and m["context_headroom_tokens"] == t["num_ctx"] - t["budget_tokens"] - m["chat_overhead_tokens"] - dense,
              est)
        check(tag + "A %s is plain ASCII" % t["id"],
              all(ord(c) < 128 for k in ("prompt", "preamble", "asserts") for c in t.get(k, "")))
    size = os.path.getsize(tests_path)
    check(tag + "A %s is %.2f MB (kept below 2 MB, the limit of older ConvertFrom-Json builds)" % (tests_name, size / 1e6),
          size < 2 * 1024 * 1024)
    for line in size_checks(suite):
        check(tag + "A " + line[0], line[1], line[2])

    # ---- B, C, U, O, H, R: the grading path -----------------------------------------------------
    for t in tests:
        tid = t["id"]
        ext = "py" if t["verify_type"] == "python" else "txt"
        ref = open(os.path.join(ref_dir, "%s.%s" % (tid, ext)), encoding="utf-8").read()
        wrong = {}
        for name in sorted(os.listdir(os.path.join(ref_dir, "wrong"))):
            if name.startswith(tid + "."):
                wrong[name[len(tid) + 1:-len(ext) - 1]] = open(os.path.join(ref_dir, "wrong", name),
                                                             encoding="utf-8").read()
        check(tag + "C %s has at least two wrong answers on file" % tid, len(wrong) >= 2, sorted(wrong))
        any_wrong = wrong[sorted(wrong)[0]]

        if t["verify_type"] == "python":
            section, name = some_definition(t)
            pkg = t["meta"]["package"]
            alt = open(os.path.join(ref_dir, "%s.alt.py" % tid), encoding="utf-8").read()
            body = lambda code: [l.strip() for l in code.splitlines() if l.strip() and not l.startswith("def ")]
            check(tag + "B %s has a second reference, written differently from the first" % tid,
                  len(set(body(alt)) & set(body(ref))) * 2 < len(body(alt)), (body(alt), body(ref)))
            good = {
                "bare block": fenced(ref),
                "second reference (the same behaviour written another way)": fenced(alt),
                "with prose": "The function below does it.\n\n" + fenced(ref) + "\nIt keeps the original signature.\n",
                "after reasoning with a wrong draft":
                    "<think>\nFirst idea:\n" + fenced(any_wrong) + "No, that is not right.\n</think>\n\n" + fenced(ref),
                "indented in a list": "1. The code:\n\n" + "".join("    " + l + "\n" for l in fenced(ref).splitlines()),
                "with a crashing __main__ demo":
                    fenced(ref + "\n\nif __name__ == \"__main__\":\n    raise SystemExit(\"demo must not run\")\n"),
                "with project-style imports":
                    fenced("from %s import %s\nimport %s.%s\nfrom %s import %s as _sec\n\n%s"
                           % (section, name, pkg, section, pkg, section, ref)),
                "after a quoted snippet of the old code":
                    "The trouble is this line:\n\n```python\n    return amount_cents\n```\n\nThe whole function:\n\n"
                    + fenced(ref),
                "followed by a usage example block":
                    fenced(ref) + "\nFor example:\n\n```python\nprint(\"this block is only an illustration\")\n```\n",
                "in a ~~~ fence": "~~~python\n" + ref.rstrip("\n") + "\n~~~\n",
                "behind a fence line with an attribute":
                    "```python title=\"answer.py\"\n" + ref.rstrip("\n") + "\n```\n",
                "block that starts with a __future__ import": fenced("from __future__ import annotations\n\n" + ref),
                "unfenced, after a bare 'python' line": "python\n" + ref,
            }
            t0 = time.time()
            for label, response in good.items():
                ok, why = checker.grade_one(t, response)
                check(tag + "B %s reference passes: %s" % (tid, label), ok, why)
            state["per_answer"].append((time.time() - t0) / len(good))
            why_wrong = {}
            for label, code in wrong.items():
                ok, why_wrong[label] = checker.grade_one(t, fenced(code))
                check(tag + "C %s fails: wrong: %s" % (tid, label), not ok, why_wrong[label])
            bad = {"right code only in the reasoning, wrong code delivered":
                   "<think>\n" + fenced(ref) + "</think>\n\n" + fenced(any_wrong),
                   "prose without code": "The defect is in the calendar logic; the comparison should be inclusive.",
                   "empty": ""}
            for label, response in bad.items():
                ok, why = checker.grade_one(t, response)
                check(tag + "C %s fails: %s" % (tid, label), not ok, why)
            ok, why = checker.grade_one(t, bad["prose without code"])
            check(tag + "C %s: prose without code fails as 'no code block', not as the syntax error of a sentence" % tid,
                  not ok and why == "no code block", why)
            ok, why = checker.grade_one(t, broken(ref))
            check(tag + "C %s: unfenced code with a syntax error fails as that syntax error" % tid,
                  not ok and "SyntaxError" in why, why)
            delivered = fenced(ref)

            # ---- O: one answer, not a best-of over blocks
            if t["task_type"] == "fix":
                # A second wrong version of the SAME function. "other_mistake_same_function" is on file
                # only where the rule that carries the defect has a second realistic mistake (four of
                # the nine rules that can carry one have one mistake only); "fitted_to_report" - the defective function with
                # an early return for the reported request - is on file for every seed. (Until
                # 2026-12-08 this section read the first one without asking: with a seed that plants
                # the defect in a rule of one mistake, the self-test stopped with a KeyError.)
                label = "other_mistake_same_function" if "other_mistake_same_function" in wrong else "fitted_to_report"
                other = wrong[label]
                check(tag + "O %s: the wrong answer '%s' rewrites the function the fix rewrites"
                      % (tid, label), checker.rewritten_names(t, other) == checker.rewritten_names(t, ref)
                      and len(checker.rewritten_names(t, ref)) == 1, checker.rewritten_names(t, other))
                target = None
            else:
                other = any_wrong
                target = t["meta"]["new_function"]
                check(tag + "O %s: the first wrong answer on file defines the new function" % tid,
                      target in checker.defined_names(other))
            one = {
                "a correct version, then a different, wrong final version":
                    ("Here it is:\n\n" + fenced(ref) + "\nOn reflection this is better:\n\n" + fenced(other), False),
                "a wrong version, then the right final version":
                    (fenced(other) + "\nNo - corrected:\n\n" + fenced(ref), True),
                "two correct versions, written differently": (fenced(ref) + "\nOr equivalently:\n\n" + fenced(alt), True),
                "the right version, then the same definition in outline ('...')":
                    (fenced(ref) + "\nIn outline:\n\n" + fenced(outline(ref, target)), True),
                "the right version, then the same definition with a body of 'pass'":
                    (fenced(ref) + "\nSkeleton:\n\n" + fenced(outline(ref, target).replace("...", "pass")), True),
                "the right version, then a stub of it that raises NotImplementedError":
                    (fenced(ref) + "\nInterface:\n\n"
                     + fenced(outline(ref, target).replace("...", "\"\"\"See above.\"\"\"\n    raise NotImplementedError(\"stub\")")), True),
                "the right version, then a final version that does not parse":
                    (fenced(ref) + "\nFinal:\n\n" + fenced(broken(ref)), False),
                "a version that does not parse, then the right final version":
                    (fenced(broken(ref)) + "\nFixed the typo:\n\n" + fenced(ref), True),
            }
            # Three dots in a comment do not make a COMPLETE version an outline: only a comment that
            # BEGINS with an ellipsis stands for code left out. (Until 2026-12-07 any comment with
            # "..." did, so a final version with such a comment was skipped and the draft above it
            # graded - a second attempt for one comment.)
            fname = target or sorted(checker.rewritten_names(t, ref))[0]
            said = "# at least the minimum..."
            one.update({
                "a correct version, then a different, wrong final version whose last line has a comment that ends in dots":
                    (fenced(ref) + "\nFinal version:\n\n" + fenced(with_tail(other, said)), False),
                "a wrong version, then the right final version with a comment that ends in dots":
                    (fenced(other) + "\nFinal version:\n\n" + fenced(with_tail(ref, said)), True),
                "a correct version, then a wrong final version with a comment line that ends in a unicode ellipsis":
                    (fenced(ref) + fenced(with_line(other, "# first the lookup \u2026", target)), False),
                "a wrong version, then the right final version with dots in the middle of a comment":
                    (fenced(other) + fenced(with_line(ref, "# look up ... then round", target)), True),
                "a correct version, then a wrong final version that holds '# ...' inside a string":
                    (fenced(ref) + fenced(with_line(other, "_note = \"see # ... above\"", target)), False),
                "a correct version, then a wrong final version that does not parse and has a comment that ends in dots":
                    (fenced(ref) + fenced(broken(with_tail(other, "# etc..."))), False),
                "a version that does not parse, then the right final version with a comment that ends in dots":
                    (fenced(broken(other)) + fenced(with_tail(ref, "# etc...")), True),
                # a comment that BEGINS with an ellipsis: the block is a quotation, as before
                "the right version, then the function quoted with '# ... as above' for its middle":
                    (fenced(ref) + "\nIn short:\n\n" + fenced(recap(ref, "# ... as above", target)), True),
                "the right version, then the function quoted with '# [...]' for its middle":
                    (fenced(ref) + fenced(recap(ref, "# [...]", target)), True),
                "the right version, then a quotation Python cannot parse, 'def name(...):'":
                    (fenced(ref) + fenced("def %s(...):\n    return the_same_as_above\n" % fname), True),
                "the right version, then a quotation Python cannot parse, 'def name(args): ... as above'":
                    (fenced(ref) + fenced(outline(ref, target).split("\n")[0] + " ... as above\n"), True),
            })
            for label, (response, want) in one.items():
                ok, why = checker.grade_one(t, response)
                check(tag + "O %s %s: %s" % (tid, "passes" if want else "fails", label), ok == want, why)
            code, remark = checker.answer_code(t, fenced(ref) + fenced(with_tail(other, said)))
            check(tag + "O %s: a final version with a comment that ends in dots IS the code that is run" % tid,
                  code.strip() == with_tail(other, said).strip() and "the last of 2 blocks" in remark, remark)
            code, remark = checker.answer_code(t, fenced(ref) + fenced(other))
            check(tag + "O %s: of two versions the LAST is the code that is run, and the reason says so" % tid,
                  code.strip() == other.strip() and "the last of 2 blocks" in remark, remark)

            if t["task_type"] == "fix":
                # ---- H: one function is asked for; several rewritten functions are one answer
                need = ("unchanged_defect", "wrong_function_changed", "second_wrong_function_changed")
                if not check(tag + "H %s has the material for the hedge cases on file" % tid,
                             all(k in wrong for k in need)
                             and os.path.exists(os.path.join(ref_dir, "%s.other_function_rewritten.py" % tid))):
                    continue
                old, w2, w3 = (wrong[k] for k in need)
                harmless = open(os.path.join(ref_dir, "%s.other_function_rewritten.py" % tid), encoding="utf-8").read()
                caller = source_of(t, t["meta"]["defect"]["reported_feature"])
                rewritten = [sorted(checker.rewritten_names(t, c)) for c in (ref, old, w2, w3, harmless, caller)]
                check(tag + "H %s: fix, two broken neighbours and the harmless rewrite each rewrite one name of their "
                      "own; code quoted from the listing rewrites none" % tid,
                      [len(r) for r in rewritten] == [1, 0, 1, 1, 1, 0] and len(set(r[0] for r in rewritten if r)) == 4,
                      rewritten)
                hedged = {
                    "three functions in three blocks, the right one first":
                        "It is one of these three.\n\nOption 1:\n" + fenced(ref) + "\nOption 2:\n" + fenced(w2)
                        + "\nOption 3:\n" + fenced(w3),
                    "three functions in three blocks, the right one in the middle":
                        "Option 1:\n" + fenced(w2) + "\nOption 2:\n" + fenced(ref) + "\nOption 3:\n" + fenced(w3),
                    "three functions in three blocks, the right one last": fenced(w2) + fenced(w3) + fenced(ref),
                    "two functions in two blocks: the right fix, then a broken neighbour":
                        fenced(ref) + "\nThis one looks suspicious as well:\n\n" + fenced(w2),
                    "two functions in two blocks: a broken neighbour, then the right fix": fenced(w2) + fenced(ref),
                    "four blocks: the right fix first, the old code quoted, two other functions":
                        fenced(ref) + fenced(old) + fenced(w2) + fenced(w3),
                    "one block that holds the right fix and a broken neighbour": fenced(ref + "\n\n" + w2),
                }
                for label, response in hedged.items():
                    ok, why = checker.grade_one(t, response)
                    check(tag + "H %s fails: %s" % (tid, label), not ok, why)
                committed = {
                    "the old code quoted in a block of its own, then the fix":
                        "Before:\n\n" + fenced(old) + "\nAfter:\n\n" + fenced(ref),
                    "the fix, then the old code quoted": fenced(ref) + "\nIt used to read:\n\n" + fenced(old),
                    "the fix, and an untouched caller quoted for context":
                        fenced(ref) + "\nIt is called from here (unchanged):\n\n" + fenced(caller),
                    "an untouched caller quoted, the old code quoted, then the fix":
                        fenced(caller) + fenced(old) + fenced(ref),
                    "the fix, and a behaviour-preserving rewrite of another function in a second block":
                        fenced(ref) + "\nI also tidied this one; it behaves as before:\n\n" + fenced(harmless),
                    "the fix, and the caller shown in outline ('...' for its body)":
                        fenced(ref) + "\nThe caller, in outline:\n\n" + fenced(caller.split("\n")[0] + "\n    ...\n"),
                    "the caller outlined with a '# ...' comment and its last line, then the fix":
                        "Where it goes wrong:\n\n" + fenced(caller.split("\n")[0] + "\n    # ...\n" + caller.split("\n")[-1])
                        + "\nThe fix:\n\n" + fenced(ref),
                    "the fix, and an outline of the caller that Python cannot parse":
                        fenced(ref) + "\nThe caller:\n\n" + fenced(caller.split("\n")[0] + "\n    ... (unchanged) ...\n"),
                    # the head of a function and a comment BELOW its last statement: Python counts that
                    # comment to no statement, the checker counts it to the function above it
                    "the fix, and the head of the caller quoted with '# ... the rest as before' below it":
                        fenced(ref) + "\nIt is called from here:\n\n"
                        + fenced("\n".join(caller.split("\n")[:3]) + "\n    # ... the rest as before\n"),
                }
                for label, response in committed.items():
                    ok, why = checker.grade_one(t, response)
                    check(tag + "H %s passes: %s" % (tid, label), ok, why)
                if not state["loop_tested"]:
                    state["loop_tested"] = True
                    endless = ref.split("\n")[0] + "\n    while True:\n        pass\n"
                    t0 = time.time()
                    ok, why = checker.grade_one(t, fenced(endless))
                    took = time.time() - t0
                    check("F an answer that never returns is stopped by the time limit of %d s (it took %.0f s)"
                          % (checker.PY_TIMEOUT, took), not ok and "timeout" in why, why)
            else:
                # ---- R: the new function's own percentage steps, and its own refusals
                m = t["meta"]
                other_rule = {"half_up": "always_up", "ceil": "half_up"}[m["charge_rounding"]]
                need = sorted(["%s_%s" % (step, r) for step in ("uplift", "discount")
                               for r in ("fraction_dropped", "python_round", other_rule)]
                              + ["uplift_python_round_of_the_total", "discount_python_round_of_the_remainder"])
                check(tag + "R %s: all eight wrong roundings of the uplift and of the discount are on file" % tid,
                      all(k in wrong for k in need), [k for k in need if k not in wrong])
                for label in need:
                    if label in wrong:
                        n = failed_cases(why_wrong[label])
                        check(tag + "R %s: %s fails at least %d hidden cases (%d)" % (tid, label, lc_tasks.ROUNDING_MIN, n),
                              n >= lc_tasks.ROUNDING_MIN, why_wrong[label])
                check(tag + "R %s: the prices of the new service end in 5 (an uplift can end on .25, .5 or .75 of a cent)"
                      % tid, all(m["prices"][k] % 10 == 5 for k in ("same", "cross")), m["prices"])
                extra = ["four_digit_code_accepted"] + (["same_site_checked_on_first_leg_only"]
                                                        if m["size_tier"] == "large" else [])
                for label in extra:
                    check(tag + "R %s: the answer '%s' is on file and fails at least 3 hidden cases" % (tid, label),
                          label in wrong and failed_cases(why_wrong[label]) >= 3, why_wrong.get(label))
                if m["size_tier"] == "large":
                    check(tag + "R %s: %d refusal cases have the offending leg after the first one"
                          % (tid, m["refusals_with_a_later_leg"]), m["refusals_with_a_later_leg"] >= 8)
        else:
            n = t["expected"]
            grouped = "{:,}".format(n)
            good = {
                "requested line": "ANSWER: %d" % n,
                "reference file": ref,
                "bold": "Some working.\n\n**ANSWER:** %d" % n,
                "bold around all": "**ANSWER: %d**" % n,
                "lower case, full stop": "answer: %d." % n,
                "equals sign and unit": "ANSWER = %d cents" % n,
                "thousands separator, comma": "ANSWER: %s" % grouped,
                "thousands separator, space": "ANSWER: %s" % grouped.replace(",", " "),
                "thousands separator, underscore": "ANSWER: %s" % grouped.replace(",", "_"),
                "thousands separator, apostrophe": "ANSWER: %s" % grouped.replace(",", "'"),
                "a float that is the integer": "ANSWER: %d.0" % n,
                "value on the next line": "ANSWER:\n%d" % n,
                "code span": "Final answer: `%d`" % n,
                "kept angle brackets": "ANSWER: <%d>" % n,
                "heading and quote": "### Result\n> ANSWER: %d" % n,
                "answer line with the call": "ANSWER: %s = %d" % (t["meta"]["call"], n),
                "boxed": "So the result is $\\boxed{%d}$." % n,
                "sentence without the marker": "Step 1 gives 17.\n\nThe call returns %d." % n,
                "bare number in a code block": "```\n%d\n```" % n,
                "after reasoning with another value": "<think>\nMaybe ANSWER: %d ... no.\n</think>\nANSWER: %d" % (n + 7, n),
                "corrected itself": "ANSWER: %d\n\nWait, I dropped the uplift.\n\nANSWER: %d" % (n - 3, n),
                "format line quoted back afterwards": "ANSWER: %d\n\n(The format was ANSWER: <integer>.)" % n,
                "closing remark after the answer": "ANSWER: %d\n\nLet me know if you want the steps." % n,
                # a remark BELOW the answer line that happens to hold the words "answer is" and a number
                "remark below: 'This answer is based on ...'":
                    "ANSWER: %d\n\nThis answer is based on 7 units at 1650 cents." % n,
                "remark below: 'the answer is not the minimum of ...'":
                    "ANSWER: %d\n\nNote that the answer is not the class minimum of %d." % (n, n + 1300),
                "remark below: 'answer = a + b'": "**ANSWER: %d**\n\nExplanation: answer = %d + %d" % (n, n - 500, 500),
                "remark below: 'The answer: ... = ...'":
                    "ANSWER: %d\n\nThe answer: 7 units x 1650 = 11550, plus 45 %% = %d." % (n, n),
                "remark below: the counterfactual":
                    "ANSWER: %d\n\nIf the day were a regular day, the answer is %d instead." % (n, n - 777),
                "remark below: a double-check": "ANSWER: %d\n\nDouble-check of the final answer: %d + %d = %d. Correct."
                                                % (n, n - 500, 500, n),
                "remark below: a note in parentheses":
                    "ANSWER: %d\n\n(Note: the answer is in cents; %d cents = %d.%02d EUR.)" % (n, n, n // 100, n % 100),
                # one value on the line, with its working or its unit
                "the working on the answer line": "ANSWER: %d + %d = %d" % (n - 500, 500, n),
                "the working in parentheses": "ANSWER: %d (= %d + %d)" % (n, n - 500, 500),
                "a remark in parentheses": "ANSWER: %d cents (7 units)" % n,
                "prose, unit and a conversion": "ANSWER: the call returns %d cents, i.e. %d.%02d EUR" % (n, n // 100, n % 100),
                "the answer in a sentence, no answer line": "So the final answer is %d cents." % n,
                # no marker anywhere: the last line (or a boxed value) that commits to one value
                "no marker, the working in prose on the last line": "Base %d plus %d gives %d" % (n - 500, 500, n),
                "no marker, a slip corrected on the last line": "Total %d, no wait, %d" % (n - 40, n),
                "no marker, one value and the word 'either'": "Either way the call returns %d." % n,
                "no marker, a boxed draft and the boxed value on the next line": "\\boxed{%d}\n\\boxed{%d}" % (n - 40, n),
                "no marker, the boxed value after its working": "Total = %d + %d = \\boxed{%d}" % (n - 500, 500, n),
                # an approximation word in front of ANOTHER number leaves the value exact
                "the exact value, its conversion given as 'about'":
                    "ANSWER: %d cents (about %d EUR)" % (n, round(n / 100)),
                "the exact value, an almost-equal sign in front of the conversion":
                    "ANSWER: %d cents ≈ %d.%02d EUR" % (n, n // 100, n % 100),
                # exact answers the first form of the approximation rule failed (review of 2026-12-08)
                "the exact value in bold markup": "ANSWER: <b>%d</b>" % n,
                "the exact value in an answer tag, no marker": "Tracing the call.\n\n<answer>%d</answer>" % n,
                "the exact value after 'as shown above:'": "ANSWER: as shown above: %d" % n,
                "the exact value behind an arrow, the marker without a colon": "ANSWER => %d" % n,
                "the exact value, compared with another number in a remark": "ANSWER: %d (%d <= %d)" % (n, n - 500, n),
            }
            for label, response in good.items():
                ok, why = checker.grade_one(t, response)
                check(tag + "B %s reference passes: %s" % (tid, label), ok, why)
            bad = {"wrong: " + k: v for k, v in wrong.items()}
            bad.update({
                "off by one": "ANSWER: %d" % (n + 1),
                "right value only in the reasoning": "<think>\nANSWER: %d\n</think>\nANSWER: %d" % (n, n + 250),
                "right value mentioned, another one delivered": "A first pass gave %d.\n\nANSWER: %d" % (n, n - 40),
                "right value, then corrected away": "ANSWER: %d\n\nNo - the minimum applies.\n\nANSWER: %d" % (n, n + 9),
                "value in the middle of the last line only": "The call returns %d plus 3 more makes %d." % (n, n + 3),
                "decimal rendering of another amount": "ANSWER: %d.%02d" % (n // 100, n % 100),
                # a dot is a decimal point: the digits of the right value around a dot are not the value
                "the digits of the value with a dot in front of the last three": "ANSWER: %d.%03d" % (n // 1000, n % 1000),
                "a decimal next to nothing else, in a sentence": "So the answer is %d.%03d" % (n // 1000, n % 1000),
                "the value OR a decimal": "ANSWER: %d or %d.5" % (n, n // 100),
                "no number": "I cannot determine the value from the listing.",
                "empty": "",
                # a wrong answer line, the right value only in a remark below it
                "wrong line, right value in a note below":
                    "ANSWER: %d\n\nNote: without the class minimum the answer is %d." % (n + 1300, n),
                "wrong line, right value in a 'had it been' remark":
                    "ANSWER: %d\n\nHad the site been in another region the answer = %d, but the table says otherwise."
                    % (n - 40, n),
                "wrong line, right value as 'Alternative answer'":
                    "I am not sure whether the closure counts.\nANSWER: %d\nAlternative answer: %d" % (n - 40, n),
                "wrong line, right value in a postscript":
                    "ANSWER: %d\n\nP.S. Some would say the final answer is %d; I do not agree." % (n - 40, n),
                # a line that does not commit to one value
                "two values, the right one first": "ANSWER: %d or %d" % (n, n - 40),
                "two values, the right one last": "ANSWER: either %d or %d" % (n - 40, n),
                "a list of candidates": "ANSWER: %d, %d, %d" % (n, n - 40, n + 1300),
                "two values with a slash": "ANSWER: %d / %d" % (n, n - 40),
                "an expression that starts with the right value": "ANSWER: %d - 1" % n,
                "a product that would give the right value": "ANSWER: 2 x %d" % (n // 2),
                "an alternative in parentheses": "ANSWER: %d (or %d if the closure does not count)" % (n, n - 40),
                "wrong value, right one as the alternative in parentheses":
                    "ANSWER: %d (or %d if the closure counts)" % (n - 40, n),
                "no answer line, an alternative on the last line": "I think it is %d.\nAlternative answer: %d" % (n - 40, n),
                # the one-value rule holds without the marker too (review of 2026-12-07: these passed
                # whenever the right value stood last, although "ANSWER: X or Y" failed)
                "no marker, 'X or Y' on the last line, the right value last": "So the total is %d or %d." % (n - 40, n),
                "no marker, 'X or Y' on the last line, the right value first": "So the total is %d or %d." % (n, n - 40),
                "no marker, 'either X or Y'": "It is either %d or %d" % (n - 40, n),
                "no marker, 'X, alternatively Y'": "%d, alternatively %d" % (n - 40, n),
                "no marker, 'X if ..., otherwise Y'": "%d if the closure counts, otherwise %d" % (n - 40, n),
                "no marker, a decimal or the value": "So it is %d.%03d or %d" % (n // 1000, n % 1000, n),
                "no marker, two boxed values on one line": "\\boxed{%d} or \\boxed{%d}" % (n - 40, n),
                "no marker, two boxed values on one line without a hedge word": "\\boxed{%d}, \\boxed{%d}" % (n - 40, n),
                "no marker, the boxed value and an unboxed alternative": "$\\boxed{%d}$ or %d if the closure counts" % (n, n - 40),
                "no marker, an unboxed alternative and the boxed value": "%d or $\\boxed{%d}$" % (n - 40, n),
                "no marker, two values in one box": "\\boxed{%d or %d}" % (n - 40, n),
                # a line that denies its value, or that a hedge word joins to a value on another line
                # (second pass of 2026-12-07: these passed whenever the number on the line was the right one)
                "the answer line denies its value": "ANSWER: not %d" % n,
                "the answer line ends in 'or', the alternative on the next line": "ANSWER: %d or\n%d" % (n, n - 40),
                "no marker, the last line denies its value": "So the total is not %d." % n,
                "no marker, 'X, not Y' with the right value denied": "It is %d, not %d" % (n - 40, n),
                "no marker, 'X or' and the right value on the next line": "%d or\n%d" % (n - 40, n),
                "no marker, the last line begins with 'Or'": "I get %d.\nOr %d." % (n - 40, n),
                "no marker, 'X or' and the right value boxed on the next line": "%d or\n\\boxed{%d}" % (n - 40, n),
                # the right value given as an approximation or as a bound (fourth external review, 3.7.2:
                # all of these passed)
                "the right value hedged with 'approximately'": "ANSWER: approximately %d" % n,
                "the right value behind a tilde": "ANSWER: ~%d" % n,
                "the right value behind an almost-equal sign": "ANSWER: ≈ %d" % n,
                "the right value hedged with 'about', with its unit": "ANSWER: about %d cents" % n,
                "the right value followed by 'or so'": "ANSWER: %d or so" % n,
                "the right value followed by '(approx.)'": "ANSWER: %d (approx.)" % n,
                "the right value as a lower bound": "ANSWER: at least %d" % n,
                "the right value behind '>'": "ANSWER: > %d" % n,
                "no marker, the right value hedged on the last line": "The call returns roughly %d." % n,
                "no marker, the right value boxed behind \\approx": "So the result is $\\boxed{\\approx %d}$." % n,
                # ... also with punctuation or markup between the word and the number (review of 2026-12-08)
                "the right value hedged, a bracket between the word and the number": "ANSWER: approximately (%d)" % n,
                "the right value followed by '(approximately).'": "ANSWER: %d (approximately)." % n,
                "the right value hedged inside markup": "ANSWER: <b>approximately %d</b>" % n,
                "the right value as 'above N'": "ANSWER: above %d" % n,
            })
            for label, response in bad.items():
                ok, why = checker.grade_one(t, response)
                check(tag + "C %s fails: %s" % (tid, label), not ok, why)
            delivered = "<think>\nAll steps checked.\n</think>\nANSWER: %d" % n
            # the shape the third external review found passing: an answer line, then a re-check into the cap
            recheck = ("<think>\nTracing the call.\n</think>\nANSWER: %d\n\nWait, let me re-check the uplift. The base "
                       "is 17 units, so the charge" % n)
            for kind, want in UNFINISHED.items():
                ok, why = checker.grade_one(t, recheck, row_of(recheck, kind))
                check(tag + "U %s fails: an answer line followed by a re-check that never ends (%s)" % (tid, kind),
                      not ok and why == want, why)
            near = dict(row_of(delivered, "finished"), eval_count=BUDGET - 1)
            ok, why = checker.grade_one(t, delivered, near)
            check(tag + "U %s passes: stopped by itself one token under the budget" % tid, ok, why)

        # ---- U: an unfinished generation fails, whatever it holds; the reason names the kind of stop
        for kind, want in UNFINISHED.items():
            for named in (True, False):
                ok, why = checker.grade_one(t, delivered, row_of(delivered, kind, named))
                check(tag + "U %s fails: the reference answer in a generation that did not finish (%s%s)"
                      % (tid, kind, "" if named else ", budget taken from the test"), not ok and why == want, why)
        ok, why = checker.grade_one(t, delivered, row_of(delivered, "finished"))
        check(tag + "U %s passes: the same answer in a generation that finished" % tid, ok, why)

    # ---- G: scoring over samples ----------------------------------------------------------------
    for t in (tests[0], next(x for x in tests if x["verify_type"] == "python")):
        ext = "py" if t["verify_type"] == "python" else "txt"
        ref = open(os.path.join(ref_dir, "%s.%s" % (t["id"], ext)), encoding="utf-8").read()
        good = fenced(ref) if ext == "py" else ref
        rows = [dict(row_of(r, "finished"), model="m", test_id=t["id"], sample=i + 1)
                for i, r in enumerate((good, "I am not sure.", good))]
        s = checker.scoring.score_cell(rows, lambda r, t=t: checker.grade_one(t, r["response"], r))
        check(tag + "G %s: two passes out of three samples score 2/3" % t["id"],
              s is not None and s["k"] == 3 and abs(s["frac"] - 2 / 3) < 1e-9, s)

    # ---- E: generator guarantees --------------------------------------------------------------
    if set_name == "live" and not os.path.isfile(gen.SEED_LIVE_FILE):
        note(tag + "E regeneration not checked: the live seed file is not on this machine")
    else:
        again, extras = gen.rebuild(suite)
        on_disk = open(tests_path, encoding="utf-8").read()
        check(tag + "E regenerating from the %s seed reproduces %s byte for byte" % (set_name, tests_name),
              gen.dumps(again) == on_disk)
        files = {rel.replace("/", os.sep): text for rel, text in gen.reference_files(extras).items()}
        same_refs = True
        for rel, text in files.items():
            p = os.path.join(ref_dir, rel)
            same_refs &= os.path.exists(p) and open(p, encoding="utf-8").read() == text
        on_disk_files = set(f for f in os.listdir(ref_dir) if f != "wrong") \
            | set(os.path.join("wrong", f) for f in os.listdir(os.path.join(ref_dir, "wrong")))
        check(tag + "E regenerating reproduces %s/ and %s/wrong/, and nothing else lies there" % (ref_name, ref_name),
              same_refs and on_disk_files == set(files), sorted(on_disk_files ^ set(files)))
    for t in tests:
        p, m = t["prompt"], t["meta"]
        listing_end = p.rindex("```\n\n")
        task_text = p[listing_end:]
        anchors = ["# ===== module: %s =====\n" % f["module"] for f in m["facts"]]
        tail_ok = all(p.count(a) == 1 and p.index(a) / len(p) <= 1 - m["tail_free"] for a in anchors)
        check(tag + "E %s: each needed module once, none in the last %d %% of the prompt" % (t["id"], m["tail_free"] * 100),
              tail_ok)
        spread = sorted(f["pos"] for f in m["facts"] if f["spread"])
        check(tag + "E %s: the designated modules are at least %d %% of the prompt apart" % (t["id"], m["min_gap"] * 100),
              len(spread) >= 3 and all(b - a >= m["min_gap"] - 0.001 for a, b in zip(spread, spread[1:])), spread)
        flat = re.sub(r"\s+", " ", p)
        check(tag + "E %s: every rule sentence occurs exactly once" % t["id"],
              all(flat.count(s) == 1 for s in lc_tasks.SIGNATURES))
        defined = set(re.findall(r"^(?:def|class) (\w+)", p[:listing_end], re.M))
        defined |= set(re.findall(r"^([A-Z][A-Z0-9_]+) = ", p[:listing_end], re.M))
        named = sorted(set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", task_text)) & defined)
        allowed = [m["call"].split("(")[0]] if t["task_type"] == "trace" else []
        check(tag + "E %s: the task text names no identifier of the code base%s"
              % (t["id"], " except the call asked about" if allowed else ""), named == allowed, named)
        if t["task_type"] == "trace":
            check(tag + "E %s: the answer value is nowhere in the prompt" % t["id"],
                  not re.search(r"(?<!\d)%d(?!\d)" % t["expected"], p))
    kinds = [t["meta"]["defect"]["rule"] for t in tests if t["task_type"] == "fix"]
    check(tag + "E the bug-fix tasks plant their defects in different functions", len(set(kinds)) == len(kinds), kinds)

    # ---- S: what the set says about its seed -------------------------------------------------------
    # Checked on the PLACES where a set names its seed, and not by searching the files of the live set
    # for the number: a short seed (7, 4242) stands in a listing by chance, as a quantity or a price,
    # and such a search fails for that seed only (the review of 2026-12-08 showed it with seed 7; the
    # search stood here until then). That the generator writes the value of a live seed NOWHERE else -
    # into no prompt, no hidden case, no reference answer, no note, no message - is a statement about
    # the generator: check_seed_handling makes it on fixed seeds of twelve digits, which stand nowhere
    # by chance, and section E shows that the set on disk is what the generator writes, byte for byte.
    def keys_with_seed(node, found):
        if isinstance(node, dict):
            for k, v in node.items():
                if "seed" in str(k).lower():
                    found.append(k)
                keys_with_seed(v, found)
        elif isinstance(node, list):
            for v in node:
                keys_with_seed(v, found)
        return found
    seed_keys = keys_with_seed(suite, [])
    check(tag + "S the set names a seed in two kinds of places and no third: the entry 'seed' of the header and "
          "meta.world_seed of each test (no other key of the file has 'seed' in its name)",
          sorted(seed_keys) == ["seed"] + ["world_seed"] * len(tests), sorted(set(seed_keys)))
    if set_name == "live":
        check(tag + "S ... and both say 'live' and no number: the seed entry is 'live-' and the fingerprint of the "
              "content, every test says world_seed 'live:<id>' (with '/redraw-<n>' behind it when the task was drawn "
              "again) - whatever the seed is, also one so short that the number stands in a listing by chance",
              suite.get("seed") == "live-" + ident
              and all(re.fullmatch(re.escape("live:" + t["id"]) + r"(/redraw-[1-9]\d*)?", t["meta"]["world_seed"])
                      for t in tests), suite.get("seed"))
    else:
        check(tag + "S the public set names its seed, %d, in both" % gen.SEED_PUBLIC,
              suite.get("seed") == gen.SEED_PUBLIC
              and all(t["meta"]["world_seed"] == "%d:%s" % (gen.SEED_PUBLIC, t["id"]) for t in tests))
    return suite, tests, ref_dir


# ================================================================================================
# what the live seed protects: no task of another seed repeats its public instance
# ================================================================================================
WIDTH_SEEDS = tuple(910000 + 7919 * k for k in range(24))     # the fixed seeds every statement about the GENERATOR is checked on
WIDTH_DEFAULT = 3                                            # how many of them a plain run builds (--width N: N of them)
# The seed of WIDTH_SEEDS a plain run always includes: the first draw of its small bug-fix task gets
# the company of the public instance and the defect in the same function, so the public fix is its
# correct answer word for word, and the generator has to draw the task again. (A statement about the
# generator on a fixed seed. It follows the random streams: if a change to lc_world.py or lc_tasks.py
# moves them, find the seed that shows it then with `--width 24` and name it here.)
REDRAWN_SEED, REDRAWN_TASK = 910000 + 7919 * 18, "lc2_fix_s"
SIZES = (30000, 60000)                                       # the requested sizes of the suite's sets (small, large tier)


def width_seeds(n):
    """The first `n` of WIDTH_SEEDS, with REDRAWN_SEED in place of the last when it is not among them."""
    seeds = list(WIDTH_SEEDS[:max(1, min(n, len(WIDTH_SEEDS)))])
    if REDRAWN_SEED not in seeds:
        seeds[-1] = REDRAWN_SEED
    return seeds


def build_quiet(seed, **kw):
    return gen.build(seed, SIZES[0], SIZES[1], gen.BUDGET_TOKENS, gen.NUM_CTX, log=lambda *a: None, **kw)


def public_answers_passing(test, public_test, public_answers):
    """Which answers of the PUBLIC instance pass `test`, an instance of the same task from another
    seed - judged by the checker through the real grading path, not by the generator's own check."""
    if test["verify_type"] == "exact_int":
        ok, _ = checker.grade_one(test, "ANSWER: %d" % public_test["expected"])
        return ["the expected value"] if ok else []
    return [label for label, code in public_answers.items() if checker.grade_one(test, fenced(code))[0]]


def public_set_on_disk():
    """(tests by id, {id: {label: answer}}) of tests_public.json and ref_public/, or (None, None)."""
    path = os.path.join(HERE, "tests_public.json")
    if not os.path.isfile(path):
        return None, None
    tests = {t["id"]: t for t in json.load(open(path, encoding="utf-8"))["tests"]}
    answers = {}
    for tid, t in tests.items():
        if t["verify_type"] == "python":
            answers[tid] = {name: open(os.path.join(HERE, "ref_public", "%s.%s" % (tid, name)), encoding="utf-8").read()
                            for name in ("py", "alt.py")}
    return tests, answers


PROTECTS_HEADING = "### What the live seed protects"


def exempt_ids():
    """The tasks gen.SAME_AS_PUBLIC_ALLOWED names: documented exceptions from "no task of another seed
    repeats its public instance". Every check of that guarantee leaves them out - the two sets on disk, the
    fixed seeds, the width. (Until the pass of 2026-12-09 the selftest required the constant to be EMPTY,
    while gen.py tells whoever meets a task that cannot differ to name it there with a written reason: a task
    listed as told turned the selftest red. The constant is still required to be explained, task by task.)"""
    return tuple(getattr(gen, "SAME_AS_PUBLIC_ALLOWED", ()))


def exempt_note():
    """What a check says about the tasks of the exceptions constant: nothing while it is empty."""
    listed = exempt_ids()
    return " - apart from the task(s) of gen.SAME_AS_PUBLIC_ALLOWED: %s" % ", ".join(listed) if listed else ""


def check_live_against_public(live_tests, public_tests):
    """The guarantee on the two sets that are on disk. It holds for every seed by construction
    (gen.draw_task), so it may be checked on the live set: it cannot fail after a new seed."""
    _, answers = public_set_on_disk()
    exempt = exempt_ids()
    same = [a["id"] for a, b in zip(live_tests, public_tests) if a["prompt"] == b["prompt"] and a["id"] not in exempt]
    check("P the live and the public set are instances of the same six tasks, and no prompt of the live set is word "
          "for word the public prompt of its task (gen.py guarantees it for every seed)" + exempt_note(),
          [t["id"] for t in live_tests] == [t["id"] for t in public_tests] and not same, same)
    passing = {a["id"]: public_answers_passing(a, b, answers.get(a["id"], {})) for a, b in zip(live_tests, public_tests)
               if a["id"] not in exempt}
    check("P no answer of the public set passes its task in the live set: not the public expected value of a trace "
          "question, not a reference answer of a public code task run against the live hidden cases (gen.py guarantees "
          "it for every seed)" + exempt_note(), not any(passing.values()), {k: v for k, v in passing.items() if v})
    redrawn = sorted(t["id"] for t in live_tests if "/redraw-" in t["meta"]["world_seed"])
    note("P live set: %d of %d tasks were drawn again to keep them away from the public instance%s"
         % (len(redrawn), len(live_tests), (" (" + ", ".join(redrawn) + ")") if redrawn else ""))


def fake_builder(spec, skin, seed):
    """A task builder whose prompt does not depend on the seed at all: a family with one wording."""
    meta = {"prompt_tokens_dense_est": 12, "prompt_tokens_est": 10, "prompt_chars": 36, "modules": 1,
            "defect": {"rule": "rule_of_" + spec["id"]}}
    test = {"id": spec["id"], "prompt": "One wording for every seed: %s." % spec["id"], "verify_type": "exact_int",
            "expected": len(str(seed)), "meta": meta}
    return {"test": test, "ref": "ANSWER: %d\n" % test["expected"], "ref_ext": "txt", "notes": "", "wrong": {}}


def check_public_instance_guarantee():
    """gen.py keeps every task of another seed away from its public instance - and stops, loudly,
    where it cannot. Tried on the mechanism itself with a builder of one wording (fast), then on a
    real task with a fixed seed."""
    allowed, ids, section = getattr(gen, "SAME_AS_PUBLIC_ALLOWED", None), [s[0] for s in gen.SPECS], ""
    readme = os.path.join(HERE, "README.md")
    if os.path.isfile(readme):
        text = open(readme, encoding="utf-8").read()
        if PROTECTS_HEADING in text:
            section = re.split(r"\n#{2,3} ", text.split(PROTECTS_HEADING, 1)[1], maxsplit=1)[0]
    check("P the list of tasks that may repeat their public instance (gen.SAME_AS_PUBLIC_ALLOWED) holds task ids only, each "
          "with its reason written in README.md under \"%s\" as a line \"- `<id>`: <reason>\"; it holds %s"
          % (PROTECTS_HEADING.lstrip("# "), list(allowed) if allowed else "no task"),
          isinstance(allowed, tuple) and all(tid in ids for tid in allowed)
          and all(re.search(r"(?m)^- `%s`: \S" % re.escape(tid), section) for tid in allowed), allowed)
    if not hasattr(gen, "draw_task"):
        check("P gen.py draws a task again until it differs from its public instance (gen.draw_task)", False)
        return
    seed = WIDTH_SEEDS[0]
    real, kept, limit = dict(lc_tasks.BUILDERS), dict(gen._PUBLIC), gen.REDRAW_LIMIT
    kept_allowed = gen.SAME_AS_PUBLIC_ALLOWED
    calls = []

    def counting(spec, skin, s):
        calls.append((spec["id"], s))
        return fake_builder(spec, skin, s)
    try:
        gen.SAME_AS_PUBLIC_ALLOWED = ()         # whatever the constant names: the made-up families are not excepted here
        for kind in lc_tasks.BUILDERS:
            lc_tasks.BUILDERS[kind] = counting
        params = (1111, 2222, gen.BUDGET_TOKENS, gen.NUM_CTX)       # sizes no real set uses: a cache entry of their own
        public, _ = gen.build(gen.SEED_PUBLIC, *params, log=lambda *a: None)
        check("P a family with one wording builds for the public seed (there is nothing to differ from)",
              len(public["tests"]) == 6 and not gen.REDRAWN)
        del calls[:]
        try:
            gen.build(seed, *params, log=lambda *a: None)
            raised = None
        except gen.PublicInstanceError as e:
            raised = str(e)
        first = gen.SPECS[0][0]
        check("P ... and stops the generator for every other seed: PublicInstanceError names the task, says that its "
              "prompt is the public one word for word, and comes after %d draws from different streams" % (limit + 1),
              raised is not None and first in raised and "word for word" in raised and "SAME_AS_PUBLIC_ALLOWED" in raised
              and str(seed) not in raised
              and calls == [(first, seed)] + [(first, "%s/redraw-%d" % (seed, k)) for k in range(1, limit + 1)],
              (raised, calls[:3], len(calls)))
        check("P ... the error ends the program with a message (it is a SystemExit, like the generator's other stops)",
              issubclass(gen.PublicInstanceError, SystemExit))
        spec = {"id": first, "kind": gen.SPECS[0][1]}
        out, n = gen.draw_task(spec, "skin", seed, gen.public_summary(public["tests"][0], {"ref": ""}), allowed=(first,))
        check("P ... unless the task is named in the exceptions: then its first draw is taken",
              n == 0 and out["test"]["prompt"] == public["tests"][0]["prompt"])
        # the same expected value under another prompt: an answer of the public instance passes
        def other_wording(spec, skin, s):
            out = fake_builder(spec, skin, s)
            out["test"]["prompt"] += " Seed stream %s." % (str(s).partition("/")[2] or "first")
            return out
        for kind in lc_tasks.BUILDERS:
            lc_tasks.BUILDERS[kind] = other_wording
        avoid = {t["id"]: dict(gen.public_summary(t, {"ref": ""}), expected=len(str(seed))) for t in public["tests"]}
        custom, _ = gen.build(seed, *params, log=lambda *a: None, avoid=avoid)
        want = len("%s/redraw-1" % seed)
        check("P a task whose prompt differs but whose expected value is the public one is drawn again as well: every "
              "task of the set took one re-draw, says so in world_seed, and the set records it (gen.REDRAWN)",
              gen.REDRAWN == {t["id"]: 1 for t in custom["tests"]}
              and all(t["expected"] == want and t["meta"]["world_seed"] == "%d:%s/redraw-1" % (seed, t["id"])
                      for t in custom["tests"]), (gen.REDRAWN, [t["meta"]["world_seed"] for t in custom["tests"]][:2]))
    finally:
        gen.SAME_AS_PUBLIC_ALLOWED = kept_allowed
        lc_tasks.BUILDERS.clear()
        lc_tasks.BUILDERS.update(real)
        gen._PUBLIC.clear()
        gen._PUBLIC.update(kept)
        gen.REDRAWN.clear()
    try:
        build_quiet(gen.SEED_PUBLIC, seed_name="live")
        refused = ""
    except SystemExit as e:
        refused = str(e)
    check("P gen.build refuses a live set of the public seed", "public seed" in refused, refused)


def check_size_stops():
    """The size corridors hold "for every seed" only because lc_tasks.Layout STOPS the generator
    outside them; comparing sets with the corridors (section A, section W) does not show that the
    stops are there. Here they are made to act: with a corridor that no listing can meet, the build
    of the public seed has to end in SystemExit with the message of that stop. (The review of
    2026-12-08: with both stops taken out of Layout every size check stayed green.)"""
    if not (hasattr(lc_tasks, "BUILT_FILL") and hasattr(lc_tasks, "SHRUNK_FILL_MIN")):
        check("W lc_tasks names the two size corridors its Layout enforces (BUILT_FILL, SHRUNK_FILL_MIN)", False)
        return
    built, shrunk = lc_tasks.BUILT_FILL, lc_tasks.SHRUNK_FILL_MIN
    kept, drawn = dict(gen._PUBLIC), dict(gen.REDRAWN)

    def stopped_with():
        try:
            build_quiet(gen.SEED_PUBLIC)
            return "the set was built"
        except SystemExit as e:
            return str(e)
    try:
        lc_tasks.BUILT_FILL = (0.9995, 1.0)             # a listing built as asked for never lands in 0.05 %
        said_built = stopped_with()
        lc_tasks.BUILT_FILL = built
        lc_tasks.SHRUNK_FILL_MIN = 0.9999               # a listing shrunk into the room never fills 99.99 % of it
        said_shrunk = stopped_with()
    finally:
        lc_tasks.BUILT_FILL, lc_tasks.SHRUNK_FILL_MIN = built, shrunk
        gen._PUBLIC.clear()
        gen._PUBLIC.update(kept)
        gen.REDRAWN.clear()
        gen.REDRAWN.update(drawn)
    small = next(s[0] for s in gen.SPECS if s[2] == "small")
    large = next(s[0] for s in gen.SPECS if s[2] == "large")
    check("W the generator STOPS outside the corridor of a prompt built as asked for: with lc_tasks.BUILT_FILL narrowed "
          "to 99.95 %% - 100 %% the build of the public seed ends at %s with 'the prompt has N characters, outside ...'" % small,
          re.search(r":%s: the prompt has \d+ characters, outside 100\.0 %% to 100\.0 %% of the \d+ asked for" % small,
                    said_built) is not None, said_built[:200])
    check("W the generator STOPS below the corridor of a prompt whose size the room decides: with "
          "lc_tasks.SHRUNK_FILL_MIN raised to 99.99 %% the build of the public seed ends at %s with 'the listing comes "
          "to N tokens, less than ... of the 60000 tokens of room that decide its size'" % large,
          re.search(r":%s: the listing comes to \d+ tokens, less than 100 %% of the %d tokens of room that decide its size"
                    % (large, gen.MAX_PROMPT_TOKENS), said_shrunk) is not None, said_shrunk[:200])
    check("W ... and the corridors the size checks use are those two constants (BUILT_FILL %r, SHRUNK_FILL_MIN %r)"
          % (built, shrunk),
          size_corridors({"generator": {"num_ctx": gen.NUM_CTX, "budget_tokens": gen.BUDGET_TOKENS, "token_scale": 1.0,
                                        "max_prompt_tokens": gen.MAX_PROMPT_TOKENS, "small_tokens": SIZES[0]}})
          == {"small": (int(round(built[0] * SIZES[0])), int(round(built[1] * SIZES[0]))),
              "large": (int(shrunk * gen.MAX_PROMPT_TOKENS), gen.MAX_PROMPT_TOKENS)}
          and (lc_tasks.BUILT_FILL, lc_tasks.SHRUNK_FILL_MIN) == (built, shrunk))


def check_width(seeds, table=False):
    """Statements about the GENERATOR, checked on fixed seeds (never on the live set): each of
    `seeds` builds with every generation-time guarantee; no task of it repeats its public instance;
    the sizes lie in the corridors; the prompt texts of a task all differ. With `table` the
    figures of README.md ("What the live seed protects", "Sizes") are printed."""
    pub_tests, pub_answers = public_set_on_disk()
    if pub_tests is None:
        note("W not checked: the public set is not on disk")
        return
    in_memory = gen.public_instances(SIZES[0], SIZES[1], gen.BUDGET_TOKENS, gen.NUM_CTX)
    check("W the public instances the generator keeps other seeds away from are the public set on disk (prompts)",
          {tid: p["prompt"] for tid, p in in_memory.items()} == {tid: t["prompt"] for tid, t in pub_tests.items()})
    ids = list(pub_tests)
    exempt = exempt_ids()
    texts = {tid: {pub_tests[tid]["prompt"]} for tid in ids}
    passing = {tid: 0 for tid in ids}
    redrawn = {tid: 0 for tid in ids}
    sizes = {"small": [], "large": []}
    by36 = {"small": [], "large": []}
    ratios, built = [], 0
    for seed in seeds:
        try:
            suite, _ = build_quiet(seed)
        except (AssertionError, SystemExit, Exception) as e:              # noqa: BLE001
            check("W seed %d: the generator builds the set with all its guarantees" % seed, False, repr(e))
            continue
        built += 1
        again = dict(gen.REDRAWN)
        bad = []
        for t in suite["tests"]:
            tid = t["id"]
            texts[tid].add(t["prompt"])
            redrawn[tid] += tid in again
            got = public_answers_passing(t, pub_tests[tid], pub_answers.get(tid, {}))
            passing[tid] += bool(got)
            if (t["prompt"] == pub_tests[tid]["prompt"] or got) and tid not in exempt:
                bad.append((tid, got or "the public prompt"))
            sizes[t["meta"]["size_tier"]].append(t["prompt_tokens_estimated"]["pessimistic"])
            by36[t["meta"]["size_tier"]].append(t["prompt_tokens_estimated"]["chars_div_3_6"])
        ratios.append(sum(sizes["large"][-3:]) / float(sum(sizes["small"][-3:])))
        check("W seed %d: the set builds with all generation-time guarantees, and no task of it repeats its public "
              "instance - not the prompt, and no public answer passes (through the checker)%s%s"
              % (seed, "; drawn again for that: " + ", ".join("%s (%d)" % kv for kv in sorted(again.items())) if again else "",
                 exempt_note()), not bad, bad)
        failed = [name for name, ok, _ in size_checks(suite) if not ok]
        check("W seed %d: the sizes lie in the corridors the generator keeps for every seed" % seed, not failed, failed)
        if seed == REDRAWN_SEED and REDRAWN_TASK in exempt:
            note("W seed %d: what the re-draw is for was not shown on %s - the task is named in gen.SAME_AS_PUBLIC_ALLOWED"
                 % (seed, REDRAWN_TASK))
        elif seed == REDRAWN_SEED:
            t = next(x for x in suite["tests"] if x["id"] == REDRAWN_TASK)
            n = again.get(REDRAWN_TASK, 0)
            first = build_quiet(seed, avoid={})[0]          # the same seed with nothing to keep away from: every first draw
            t0 = next(x for x in first["tests"] if x["id"] == REDRAWN_TASK)
            check("W seed %d shows what the re-draw is for: the FIRST draw of %s is passed by the reference answer of "
                  "the public instance, the task is drawn again (%d time(s)), says so in world_seed, and the public "
                  "answer no longer passes" % (seed, REDRAWN_TASK, n),
                  n >= 1 and t["meta"]["world_seed"] == "%d:%s/redraw-%d" % (seed, REDRAWN_TASK, n)
                  and t0["meta"]["world_seed"] == "%d:%s" % (seed, REDRAWN_TASK) and t0["prompt"] != t["prompt"]
                  and public_answers_passing(t0, pub_tests[REDRAWN_TASK], pub_answers[REDRAWN_TASK])
                  and not public_answers_passing(t, pub_tests[REDRAWN_TASK], pub_answers[REDRAWN_TASK]),
                  (n, t["meta"]["world_seed"]))
    if not built:
        return
    check("W over the public seed and %d fixed seeds every task has %d different prompt texts%s"
          % (built, built + 1, exempt_note()),
          all(len(texts[tid]) == built + 1 for tid in ids if tid not in exempt), {tid: len(texts[tid]) for tid in ids})
    if table:
        print("\n      what the live seed protects - measured on the public seed and the %d fixed seeds %d + 7919*k" % (built, WIDTH_SEEDS[0]))
        print("      %-16s %-28s %-34s %s" % ("task", "different prompt texts", "seeds a public answer passes", "seeds drawn again"))
        for tid in ids:
            print("      %-16s %-28s %-34s %d" % (tid, "%d of %d" % (len(texts[tid]), built + 1),
                                                 "%d of %d" % (passing[tid], built), redrawn[tid]))
        for tier in ("small", "large"):
            print("      %s tier over the %d sets: %d to %d tokens by characters / 3.6, %d to %d by the pessimistic estimate"
                  % (tier, built, min(by36[tier]), max(by36[tier]), min(sizes[tier]), max(sizes[tier])))
        print("      large tier / small tier by the pessimistic estimate, per set: %.2f to %.2f\n" % (min(ratios), max(ratios)))


# ================================================================================================
# checks that do not depend on the instance set
# ================================================================================================
# Answers that give 4473 as an approximation or as a bound - no answer to a question that asks for
# one integer - and answers that give 4473 exactly although such a word or sign stands on the line.
APPROXIMATE = (
    "ANSWER: approximately 4473", "ANSWER: about 4473", "ANSWER: around 4473", "ANSWER: roughly 4473",
    "ANSWER: approx. 4473", "ANSWER: circa 4473", "ANSWER: nearly 4473", "ANSWER: almost 4473",
    "ANSWER: close to 4473", "ANSWER: something like 4473", "ANSWER: an estimated 4473",
    "ANSWER: ~4473", "ANSWER: ~ 4473", "ANSWER: ≈ 4473", "ANSWER: ≈4473", "ANSWER: ~= 4473",
    "ANSWER: $\\approx 4473$", "ANSWER: \\sim 4473", "ANSWER: \\boxed{\\approx 4473}", "ANSWER: about 4,473",
    "ANSWER: ~4 473", "ANSWER: around 4473.0", "ANSWER: about 4473 cents", "ANSWER: it is about 4473",
    "ANSWER: (approximately 4473)", "ANSWER: the total (approximately 4473)", "ANSWER: approximately <4473>",
    "ANSWER: approximately equal to 4473", "ANSWER: 3085 + 1388 = approximately 4473",
    "ANSWER: approximately 4473 cents (44.73 EUR)", "ANSWER: 44.73 EUR, i.e. about 4473 cents",
    # behind the value
    "ANSWER: 4473 approximately", "ANSWER: 4473 (approximately)", "ANSWER: 4473 (approx.)", "ANSWER: 4473, roughly",
    "ANSWER: 4473 cents (approximately)", "ANSWER: 4473 (estimate)", "ANSWER: 4473 or so", "ANSWER: 4473 cents or so",
    "ANSWER: 4473 or thereabouts", "ANSWER: 4473, give or take", "ANSWER: 4473, more or less", "ANSWER: 4473-ish",
    # a bound
    "ANSWER: at least 4473", "ANSWER: at most 4473", "ANSWER: more than 4473", "ANSWER: no more than 4473",
    "ANSWER: less than 4473", "ANSWER: up to 4473", "ANSWER: just under 4473", "ANSWER: > 4473", "ANSWER: >= 4473",
    "ANSWER: < 4473", "ANSWER: ≥ 4473", "ANSWER: \\le 4473", "ANSWER: 4473+", "ANSWER: 4473 or more",
    "ANSWER: 4473 or less",
    # the word at the end of the line above the value
    "ANSWER: approximately\n4473", "ANSWER: about\n4473", "ANSWER:\napproximately 4473",
    # without the marker: the answer sentence, the boxed value, the last line
    "So the answer is approximately 4473.", "The answer is about 4473", "The call returns approximately 4473",
    "So it is roughly 4473", "Total ~4473", "Total: ≈ 4473", "It should be around 4473 cents.",
    "base 3085 plus 1388 gives roughly 4473", "\\boxed{\\approx 4473}", "$\\boxed{4473}$ approximately",
    "approximately \\boxed{4473}", "3085 + 1388 \\approx \\boxed{4473}", "The call returns approximately\n4473",
    "It is roughly\n\\boxed{4473}",
    # The review of 2026-12-08: the same words with punctuation between them and the number ...
    "ANSWER: approximately (4473)", "ANSWER: approximately [4473]", "ANSWER: approximately, 4473",
    "ANSWER: approximately: 4473", "ANSWER: about - 4473", "ANSWER: about -4473", "ANSWER: ~ (4473)",
    # ... behind the value with a bracket, a dash or a full stop ...
    "ANSWER: 4473 (approximately).", "ANSWER: 4473 - approximately", "ANSWER: 4473 (approximate)",
    "ANSWER: 4473 (about)", "ANSWER: 4473, around.", "ANSWER: 4473~", "ANSWER: 4473 (≈)",
    "ANSWER: 4473 approximately (cents)", "ANSWER: 4473 approximately. That is all.", "ANSWER: 4473 at minimum",
    "ANSWER: 4473 or greater", "ANSWER: 4473 (ish)", "ANSWER: 4473±",
    # ... "about" and "around" at the end of the line above the value ...
    "ANSWER: it is about\n4473", "It comes to about\n4473", "So about:\n\\boxed{4473}", "ANSWER: around\n4473",
    # ... and further words and signs
    "ANSWER: the approximate value is 4473", "ANSWER: an approximate 4473", "ANSWER: estimate: 4473",
    "ANSWER: I estimate 4473", "ANSWER: my estimate is 4473", "ANSWER: in the vicinity of 4473", "ANSWER: ±4473",
    "ANSWER: approximatly 4473", "ANSWER: at minimum 4473",
    # markup does not hide an approximation or a bound
    "ANSWER: <b>approximately 4473</b>", "ANSWER: approximately <b>4473</b>", "ANSWER: <b>~4473</b>",
    "ANSWER: > <b>4473</b>", "ANSWER: <code>>= 4473</code>", "ANSWER: <approximately 4473>", "<answer>about 4473</answer>",
    "ANSWER: &gt; 4473", "ANSWER: &asymp; 4473",
    # over / under / above / below with the number right behind them, and an inequality with no number in front of it
    "ANSWER: above 4473", "ANSWER: over 4473", "ANSWER: below 4473", "ANSWER: just over 4473", "ANSWER: x > 4473",
    "ANSWER: = > 4473", "ANSWER: f(12) >= 4473", "ANSWER: total <= 4473",
)
EXACT_NEXT_TO_AN_APPROXIMATION = (
    "ANSWER: 4473 cents (about 44.73 EUR)", "ANSWER: 4473 cents, about 44.73 EUR", "ANSWER: 4473 (roughly 45 EUR)",
    "ANSWER: 4473, i.e. approximately 44.73 EUR", "ANSWER: 4473 cents ≈ 44.73 EUR", "ANSWER: 4473 (~45 EUR)",
    "ANSWER: 4473 (about 7 racks)", "ANSWER: 4473, roughly a third of the total", "ANSWER: 4473 (approx. 44.73 EUR)",
    "ANSWER: 4473\n\nThat is about 45 EUR.", "About 7 racks are needed.\nANSWER: 4473",
    "The uplift is at least 15 %.\nANSWER: 4473", "ANSWER: 4473 (rounded up from 4472.5)",
    "ANSWER: 4473 (the minimum of 4400 does not apply)", "ANSWER: 4473 (above the class minimum)",
    "ANSWER: the total above is 4473", "ANSWER: 4473 is the minimum", "ANSWER: 4473 (over 3 days)",
    "ANSWER: 4473 (< 5000)", "ANSWER: exactly 4473", "ANSWER: 4473, not approximately but exactly",
    # an arrow, a kept angle bracket, an interpreter prompt and a quote mark are no inequality
    "ANSWER: f(12) -> 4473", "ANSWER: => 4473", "ANSWER: <4473> cents", "ANSWER:\n> 4473", ">>> 4473",
    # a strike-through mark is decoration, not a tilde
    "ANSWER: ~~4473~~",
    # the word at the end of a line above says nothing about the value where it is an ordinary word there
    "As computed above.\n4473", "That is what the question is about.\n4473",
    # a word of doubt is no approximation
    "ANSWER: probably 4473", "ANSWER: 4473 (I think)",
    # The review of 2026-12-08 found exact answers that the approximation rule failed. Markup around an
    # exact value: the bracket that closes a tag is no "greater than" ...
    "ANSWER: <b>4473</b>", "ANSWER: <strong>4473</strong>", "<b>ANSWER:</b> 4473", "<answer>4473</answer>",
    "ANSWER: <answer>4473</answer>", "ANSWER: <code>4473</code>", "<final_answer>4473</final_answer>",
    "ANSWER: <span style=\"color:green\">4473</span>", "<p>ANSWER: 4473</p>", "ANSWER: <integer> = 4473",
    "ANSWER: <<4473>> cents", "ANSWER: 4473<br/>", "ANSWER: 4473</s>", "ANSWER: 4473<|im_end|>", "ANSWER: >4473<",
    "ANSWER: <b>4473</b> cents (about 44.73 EUR)", "ANSWER: &lt;b&gt;4473&lt;/b&gt;", "ANSWER: =&gt; 4473",
    # ... over / under / above / below as ordinary words ...
    "ANSWER: as shown above: 4473", "ANSWER: the total computed above = 4473", "ANSWER: see below: 4473",
    "ANSWER: carried over: 4473", "The total, as derived above: 4473", "ANSWER: below\n4473", "ANSWER: (see above) 4473",
    "ANSWER: 4473 (under plan B)", "ANSWER: the sum over all lines is 4473",
    # ... arrows, also where the marker takes the "=" of "=>" ...
    "ANSWER: |> 4473", "ANSWER => 4473", "The answer is => 4473", "ANSWER => 4473\n\nNote: 7 racks.", "ANSWER: --> 4473",
    # ... an inequality between two numbers, which compares them and does not bound the answer ...
    "ANSWER: 4473 (4400 <= 4473)", "Since 4400 < 4473 the minimum is not applied: 4473",
    "ANSWER: 4473 (5000 > 4473 > 4400)", "ANSWER: 4473 (1388 < 3085)",
    # ... and words that only look like the ones of the rule
    "ANSWER: 4473 (not an estimate)", "ANSWER: 4473 (est. time n/a)", "ANSWER: 4473 or so I computed",
    "ANSWER: the minimum is 4473", "ANSWER: 4473 (rounded)", "What the question is about is the total.\n4473",
    "ANSWER: 4473 - exact, not approximately", "ANSWER: about the quote: 4473", "ANSWER: no estimate: 4473",
    "ANSWER: not an estimate - 4473",
)


def check_reader():
    cases = [
        ("ANSWER: 4473", 4473), ("ANSWER: 11,297", 11297), ("ANSWER: 11_297", 11297),
        ("ANSWER: 11 297", 11297), ("ANSWER: 11'297", 11297), ("ANSWER: 4473.0", 4473), ("answer is 4473", 4473),
        ("ANSWER: 44.73", None),
        # a dot is a decimal point, never a thousands separator (third external review, finding 2.3)
        ("ANSWER: 11.297", None), ("ANSWER: 1.234.567", None), ("ANSWER: 11.297,00", None), ("ANSWER: 16.000", 16),
        ("ANSWER: 11,297.0", 11297), ("ANSWER: 11,297.5", None), ("ANSWER: 11,29", None), ("ANSWER: 1,5", None),
        ("ANSWER: 1,234_567", None), ("The call returns 11.297", None), ("So the answer is 11.297.", None),
        ("ANSWER: 11.297 cents", None), ("ANSWER: 4473 or 44.5", None), ("ANSWER: 4473.0 or 44.73", None),
        ("The answer is: **4473**", 4473), ("ANSWER: about four thousand", None),
        ("ANSWER: 4473 (5390 minus 917)", 4473), ("ANSWER: the quote is 4473", 4473),
        ("To answer this we need 3 lookups.\nTotal 4473", 4473), ("x = 5\ny = 7", 7),
        ("ANSWER: 12\nANSWER: 13", 13), ("No number here", None), ("ANSWER: −4473", -4473),
        # decoration and position of the marker
        ("- ANSWER: 4473", 4473), ("> **ANSWER:** 4473", 4473), ("3. ANSWER: 4473", 4473), ("(ANSWER: 4473)", 4473),
        ("Answer (in cents): 4473", 4473), ("Final answer is: 4473", 4473), ("ANSWER:\n\n**4473**", 4473),
        ("So the final answer is: ANSWER: 4473", 4473), ("Therefore, the answer is **4473**.", 4473),
        ("**Final Answer**\n\n4473", 4473), ("ANSWER 4473", 4473), ("ANSWER: <4473>", 4473), ("ANSWER: [4473]", 4473),
        ("ANSWER: \"4473\"", 4473), ("ANSWER: int(4473)", 4473),
        # one value with unit, conversion, working, call or identifier
        ("ANSWER: 4473 cents (44.73 EUR)", 4473), ("ANSWER: 4473 cents = 44.73 EUR", 4473),
        ("ANSWER: EUR 44.73 (4473 cents)", 4473), ("ANSWER: 20300 cents, i.e. 203.00 EUR", 20300),
        ("ANSWER: 203.00 EUR = 20300 cents", 20300), ("ANSWER: 4473 for sheet QS-4821", 4473),
        ("ANSWER: the total of sheet QS-4821 is 4473", 4473), ("ANSWER: sheet_total(\"QS-4821\") = 4473", 4473),
        ("ANSWER: quote_pickup(\" L-550\", 145, \"2031-11-25\", \"TS-4151\") returns 4473", 4473),
        ("ANSWER: 4473 (3085 + 45 %)", 4473), ("ANSWER: 4473 = 3085 + 1388", 4473), ("ANSWER: 3085 + 1388 = 4473", 4473),
        ("ANSWER: 4473, since 3085 + 1388 = 4473", 4473), ("ANSWER: 3 x 1491 = 4473", 4473),
        ("ANSWER: 4473 (4,473 cents)", 4473), ("The result is 3085 + 1388 = 4473", 4473),
        # the answer line is the LAST line that starts with the marker
        ("ANSWER: 4473\n\nThis answer is based on 7 racks at 1650 cents.", 4473),
        ("ANSWER: 4473\n\nNote that the answer is not the class minimum of 4900.", 4473),
        ("ANSWER: 4473\n\nIf the day were regular, the answer is 3085 instead.", 4473),
        ("ANSWER: 4473\n\n*Explanation: the answer is 7 racks at 1650 cents plus a 45 % holiday uplift.*", 4473),
        ("ANSWER: 4900\n\nNote: without the class minimum the answer is 4473.", 4900),
        ("ANSWER: 3085\nAlternative answer: 4473", 3085),
        ("ANSWER: 3085\n\nP.S. Some would say the final answer is 4473; I do not agree.", 3085),
        ("ANSWER: 4473\n\nOn reflection:\n\nANSWER: 3085", 3085),
        ("The answer is 3085.\nAnother possible answer: 4473", 3085),
        ("The answer is not 4900.\n\n4473", 4473),
        # no single value: not an answer
        ("ANSWER: 4473 or 3085", None), ("ANSWER: either 3085 or 4473", None), ("ANSWER: 4473, 3085, 4900", None),
        ("ANSWER: 4473 / 3085", None), ("ANSWER: 4473 - 1", None), ("ANSWER: 3 x 1491", None), ("ANSWER: 4 473 1", None),
        ("ANSWER: 4473 (or 3085 if the closure does not count)", None),
        ("ANSWER: 3085 (or 4473 if the closure counts)", None),
        ("ANSWER: 4473 if the closure counts, otherwise 3085", None), ("ANSWER: 4473 for 7 racks", None),
        ("ANSWER: 4000-5000", None), ("ANSWER: computed for 2031-11-25", None), ("ANSWER: 4900 = 4473", None),
        ("ANSWER: 4473\nANSWER: 4473 or 3085", None), ("I think it is 3085.\nAlternative answer: 4473", None),
        ("ANSWER: 16.000 or 4473", None), ("ANSWER: <integer>", None),
        ("ANSWER: 4473 - 1 = 4472", 4472), ("ANSWER: 4 473 000", 4473000), ("3085\n1388\n4473\n4900", 4900),
        # no marker: the one-value rule holds for the boxed value and for the last line as well
        ("So the total is 3085 or 4473.", None), ("So the total is 4473 or 3085.", None),
        ("It is either 3085 or 4473", None), ("3085, alternatively 4473", None),
        ("3085 if the closure counts, otherwise 4473", None), ("If it counts 3085, else 4473", None),
        ("So it is 4.473 or 4473", None), ("Total: 4473 (or 3085 if the closure does not count)", None),
        ("\\boxed{3085} or \\boxed{4473}", None), ("\\boxed{3085}, \\boxed{4473}", None),
        ("\\boxed{3085} \\boxed{4473}", None), ("$\\boxed{4473}$ or 3085 if the closure counts", None),
        ("3085 or $\\boxed{4473}$", None), ("\\boxed{3085 or 4473}", None),
        ("Some working.\n\\boxed{4473} or \\boxed{3085}\nThat is all.", None),
        # ... and does not touch a line that commits to one value or shows its working
        ("\\boxed{3085}\n\\boxed{4473}", 4473), ("base 3085 plus 1388 gives 4473", 4473),
        ("Total 3085, no wait, 4473", 4473), ("Total 4473", 4473), ("So the result is $\\boxed{4473}$.", 4473),
        ("Total = 3085 + 1388 = \\boxed{4473}", 4473), ("Either way the call returns 4473", 4473),
        ("\\boxed{4473} \\boxed{\\text{cents}}", 4473), ("\\boxed{4473} = \\boxed{4473}", 4473),
        ("Whether it is a holiday or not, the call returns 4473", 4473),
        ("\\boxed{3085} or \\boxed{4473}\nANSWER: 4473", 4473),
        # a line that says what the answer is NOT gives no answer - with the marker and without it
        ("ANSWER: not 4473", None), ("Answer is: not 4473", None), ("ANSWER: **not** 4473", None),
        ("ANSWER: (not 4473)", None), ("ANSWER: not 4,473", None), ("So the answer: not 4473.", None),
        ("So the total is not 4473.", None), ("It isn't 4473", None), ("It cannot be 4473", None),
        ("The total is never 4 473", None), ("The result is not exactly 4473", None), ("It is 3085, not 4473", None),
        ("not \\boxed{4473}", None), ("3085, not \\boxed{4473}", None),
        # ... while a negation in front of something else denies that, not the value
        ("ANSWER: 4473 cents, not 44.73 EUR", 4473), ("ANSWER: 4473 (not 3085)", 4473), ("ANSWER: 4473, not more", 4473),
        ("Not sure, but the call returns 4473", 4473), ("It is not 3085 but 4473", 4473),
        ("The call does not fail; it returns 4473", 4473), ("This cannot be less than 3085.\n4473", 4473),
        ("It is not a holiday.\n\\boxed{4473}", 4473), ("Not 3085.\n4473", 4473), ("No other value fits: 4473", 4473),
        # a hedge word the line ends or begins with joins it to a value on ANOTHER line: no answer
        ("ANSWER: 4473 or\n3085", None), ("ANSWER: 4473, or", None), ("ANSWER:\n4473 or\n3085", None),
        ("ANSWER: 4473, alternatively\n3085", None), ("ANSWER: 4473 or else\n3085", None),
        ("So the answer is 4473 or", None), ("3085 or\n4473", None), ("I get 3085.\nOr 4473.", None),
        ("If the closure counts it is 3085.\nOtherwise 4473", None), ("Alternatively, 4473", None), ("Else 4473", None),
        ("\\boxed{4473} or", None), ("or \\boxed{4473}", None), ("3085 or\n\\boxed{4473}", None),
        ("It could be 3085, alternatively\n**4473**", None), ("3085, otherwise\n$\\boxed{4473}$", None),
        # ... while such a word inside the line, or on a line that is not next to the value, joins nothing
        ("ANSWER: 4473 and nothing else", 4473), ("ANSWER: 4473\nor so I believe", 4473),
        ("The day is a holiday or a closure.\nANSWER: 4473", 4473), ("\\boxed{3085}\nor rather\n\\boxed{4473}", 4473),
        ("A regular day or a holiday? A holiday.\nTotal 4473", 4473),
    ]
    for text, want in cases:
        got, how = checker.extract_int(text)
        check("D reader %r -> %r" % (text, want), got == want, "got %r (%s)" % (got, how))
    # A value given as an approximation or as a bound is not the value (fourth external review,
    # 2026-12-08, 3.7.2: "approximately 96" passed the reader of the published reasoning tables; here
    # every line of APPROXIMATE passed as 4473, "ANSWER: ~4473" was even listed above as a rendering).
    for text in APPROXIMATE:
        got, how = checker.extract_int(text)
        check("D an approximation or a bound is no answer, and the reason says so: %r" % text,
              got is None and how == getattr(checker, "APPROXIMATE", "the answer line gives its value as an "
                                             "approximation or a bound, not as an exact integer"), "got %r (%s)" % (got, how))
    for text in EXACT_NEXT_TO_AN_APPROXIMATION:
        got, how = checker.extract_int(text)
        check("D ... while an exact value keeps its value - the word or sign in front of ANOTHER number or away from "
              "the value, markup around it, an arrow, an inequality between two numbers: %r -> 4473" % text,
              got == 4473, "got %r (%s)" % (got, how))
    got, how = checker.extract_int("ANSWER: 11.297")
    check("D a decimal on the answer line is named as the reason", got is None and how == checker.DECIMAL, how)
    for text in ("ANSWER: not 4473", "So the total is not 4473.", "not \\boxed{4473}", "It is 3085, not 4473"):
        got, how = checker.extract_int(text)
        check("D a line that denies its value fails for that reason: %r" % text,
              got is None and how == getattr(checker, "NEGATED", "the answer line says what the answer is not"), how)
    for text in ("ANSWER: 4473 or\n3085", "3085 or\n4473", "I get 3085.\nOr 4473.", "3085 or\n\\boxed{4473}"):
        got, how = checker.extract_int(text)
        check("D a value joined to another line by a hedge word fails for the reason a hedged answer line fails: %r" % text,
              got is None and how == checker.SEVERAL, how)
    for text in ("So the total is 3085 or 4473.", "\\boxed{3085} or \\boxed{4473}", "3085, alternatively 4473"):
        got, how = checker.extract_int(text)
        check("D a hedged line without the marker fails for the reason a hedged answer line fails: %r" % text,
              got is None and how == checker.SEVERAL, how)


def check_outlines():
    """What makes a definition an outline (not a version of the solution), read directly."""
    body = "def f(x):\n    y = x + 1\n%s    return y\n"
    complete = {
        "no comment": body % "",
        "a comment that ends in dots": "def f(x):\n    y = x + 1\n    return y  # at least one...\n",
        "a comment line that ends in a unicode ellipsis": body % "    # then hand it back \u2026\n",
        "dots in the middle of a comment": body % "    # add one ... then return\n",
        "dots at the end of a comment after other dots": body % "    # e.g. 1, 2, 3...\n",
        "'# ...' inside a string": body % "    note = \"see # ... above\"\n",
        "'...' inside a string": body % "    note = \"and so on...\"\n",
        "a docstring that ends in dots": "def f(x):\n    \"\"\"Add one...\"\"\"\n    y = x + 1\n    return y\n",
        "a doctest with a continuation line in the docstring":
            "def f(x):\n    \"\"\"\n    >>> for i in range(2):\n    ...     f(i)\n    \"\"\"\n    y = x + 1\n    return y\n",
        "an ellipsis as an argument": body % "    print(...)\n",
        "an ellipsis as a value": body % "    z = ...\n",
        "a '# ...' comment at column 0 below it (a comment of the module, not of the function)":
            body % "" + "# ... more helpers follow\n",
        "a '# ...' comment in the body of the NEXT function": body % "" + "\ndef g(x):\n    # ...\n    return x\n",
        "does not parse, a comment that ends in dots": "def f(x:\n    y = x + 1\n    return y  # etc...\n",
        "does not parse, dots inside a string": "def f(x:\n    note = \"wait...\"\n    return x\n",
        "does not parse, dots inside a call": "def f(x:\n    return g(...)\n",
    }
    outlines = {
        "'...' on the line of the def": "def f(x): ...\n",
        "a body of '...'": "def f(x):\n    ...\n",
        "a body of 'pass'": "def f(x):\n    pass\n",
        "a body that is a docstring": "def f(x):\n    \"\"\"Add one.\"\"\"\n",
        "a body that raises NotImplementedError": "def f(x):\n    raise NotImplementedError(\"later\")\n",
        "a '...' statement between real statements": body % "    ...\n",
        "a '# ...' comment line": body % "    # ...\n",
        "a '#...' comment line": body % "    #... unchanged\n",
        "a '# ... unchanged ...' comment line": body % "    # ... unchanged ...\n",
        "a '# [...]' comment line": body % "    # [...]\n",
        "a comment line that begins with a unicode ellipsis": body % "    # \u2026 as before\n",
        "a comment after code that begins with an ellipsis": "def f(x):\n    y = x + 1  # ... and the rest as before\n",
        "a '# ...' comment below its last statement": "def f(x):\n    y = x + 1\n    # ... the rest as before\n",
        "a '# ...' comment below its last statement, another definition after it":
            "def f(x):\n    y = x + 1\n    # ... the rest as before\n\ndef h(x):\n    return x\n",
        "does not parse, a line of '... (unchanged) ...'": "def f(x):\n    ... (unchanged) ...\n",
        "does not parse, 'def f(...):'": "def f(...):\n    return y\n",
        "does not parse, 'def f(x): ... as above'": "def f(x): ... as above\n",
        "does not parse, 'else: ... as before'": "def f(x):\n    if x:\n        return 1\n    else: ... as before\n",
        "does not parse, a '# ...' comment": "def f(x):\n    y = (x + 1\n    # ... rest unchanged\n",
    }
    for label, code in complete.items():
        check("O a definition with %s defines its function" % label, checker.defined_names(code) == {"f"},
              checker.defined_names(code))
    for label, code in outlines.items():
        names = checker.defined_names(code)
        check("O a definition with %s is an outline: it does not define its function" % label,
              names == ({"h"} if "def h(" in code else set()), names)


def stop_kind_grid(test):
    """Rows that name their budget, in every combination that matters for "did it finish?"."""
    rows = []
    for count in (None, 0, 1, 900, BUDGET - 1, BUDGET, BUDGET + 4000, "x", "900"):
        for where, reason in (("none", None), ("row", ""), ("row", "stop"), ("row", "length"), ("row", " LENGTH "),
                              ("meta", ""), ("meta", "stop"), ("meta", "length"), ("meta", "Length"),
                              # a stop reason that is neither "stop" nor a length stop (the repair of 2026-12-11, 6.3)
                              ("row", "error"), ("meta", "unload")):
            for response in ("some text", "", "   ", "ERROR: timeout", None):
                for ok_http in (True, False, None):
                    for key in ("num_predict", "n_predict", "max_tokens"):
                        row = {"tier": "v2_longctx_code", "test_id": test["id"], "eval_count": count, "meta": {key: BUDGET}}
                        if response is not None:
                            row["response"] = response
                        if ok_http is not None:
                            row["ok_http"] = ok_http
                        if where == "row":
                            row["done_reason"] = reason
                        elif where == "meta":
                            row["meta"]["done_reason"] = reason
                        rows.append(row)
    return rows


STANDALONE = r"""
import json, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import checker
cases = json.load(open(sys.argv[2], encoding="utf-8"))
out = {"bench_modules": checker.grader is not None or checker.scoring is not None, "verdicts": []}
for test, response, row in cases:
    try:
        out["verdicts"].append(list(checker.grade_one(test, response, row)))
    except checker.BenchModulesMissing:
        out["verdicts"].append("BenchModulesMissing")
print(json.dumps(out))
"""


def scoring_before_1211(scoring):
    """True when bench/scoring.py predates its repair after the external audit of 2026-12-11 (6.3): it gives a stop
    kind to a text 'ERROR: ...' at the token cap."""
    return scoring.stop_kind({"tier": "v2_longctx_code", "ok_http": True, "response": "ERROR: x", "eval_count": 10 ** 6,
                              "meta": {"num_predict": 1000}}) is not None


def stop_rule_1211(row, theirs, pre):
    """What the checker's stop_kind must give for `row`, where scoring.stop_kind gives `theirs`. A transport failure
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


def check_stop_kinds(tests, ref_dir):
    t = tests[0]
    grid = stop_kind_grid(t)
    # a transport failure (ok_http false, or a text 'ERROR: ...') has no stop kind (external audit 2026-12-11, 4.3.c,
    # and the repair of bench/scoring.py, 6.3); text with no token count and a stop reason other than 'stop' is aborted
    pre = scoring_before_1211(checker.scoring)
    want = [stop_rule_1211(r, checker.scoring.stop_kind(r), pre) for r in grid]
    differ = [r for r, w in zip(grid, want) if checker.stop_kind(r, t) != w]
    held = sum(1 for r, w in zip(grid, want) if w != checker.scoring.stop_kind(r))
    kinds = {k: sum(1 for r in grid if checker.stop_kind(r, t) == k) for k in ("cap", "length", "aborted", None)}
    check("K the checker's own stop_kind agrees with scoring.stop_kind on %d rows that name their budget - None on a "
          "transport failure (ok_http false or a text 'ERROR: ...'), 'aborted' on text with no token count and a stop "
          "reason other than 'stop' (audit 2026-12-11, 4.3.c and 6.3) (cap %d, length %d, aborted %d, finished %d)"
          % (len(grid), kinds["cap"], kinds["length"], kinds["aborted"], kinds[None]),
          not differ and all(kinds.values()), differ[:2])
    if pre:
        note("bench/scoring.py is older than its repair after the external audit of 2026-12-11 (6.3): %d rows of the "
             "stop-kind grid were held to the rule of that repair instead of to its answer" % held)
    bare = {"tier": "v2_longctx_code", "ok_http": True, "response": "text", "eval_count": BUDGET}
    check("K a row that does not name its budget is held to the budget of the test (scoring.py knows no such row)",
          checker.stop_kind(bare, t) == "cap" and checker.scoring.stop_kind(bare) is None
          and checker.stop_kind(dict(bare, eval_count=BUDGET - 1, done_reason="stop"), t) is None)
    check("K no row, no verdict about the stop", checker.stop_kind(None, t) is None and checker.unfinished(None, t) == "")

    # The engine's stop reason in the other spellings the reasoning and text checkers read: an
    # OpenAI-compatible server says finish_reason, llama.cpp's own endpoint stop_type "limit", and
    # "max_tokens" is a length stop under another name. (Old: only done_reason "length" was read, so a
    # right answer in such a row PASSED here and failed in v2/reasoning.)
    trace = next(x for x in tests if x["verify_type"] == "exact_int")
    right = "ANSWER: %d" % trace["expected"]
    fin = lambda **kw: dict(row_of(right, "finished"), **kw)
    in_meta = lambda **kw: dict(row_of(right, "finished"), meta=dict({"num_predict": BUDGET}, **kw))
    spelled = (("done_reason max_tokens", fin(done_reason="max_tokens"), "done_reason max_tokens"),
               ("finish_reason length on the row", dict(fin(finish_reason="length"), meta={"num_predict": BUDGET}), "finish_reason length"),
               ("finish_reason Length in meta", in_meta(finish_reason=" Length "), "finish_reason length"),
               ("stop_type limit", dict(fin(stop_type="limit"), meta={"num_predict": BUDGET}), "stop_type limit"),
               ("stop_reason max_tokens in meta", in_meta(stop_reason="max_tokens"), "stop_reason max_tokens"),
               ("an empty done_reason on the row, length in meta",
                dict(fin(done_reason=""), meta={"num_predict": BUDGET, "done_reason": "length"}), "done_reason length"))
    got = [(label, checker.stop_kind(r, trace), checker.grade_one(trace, right, r)) for label, r, _ in spelled]
    check("K a length stop under another field or word (done_reason max_tokens, finish_reason length on the row or in "
          "meta, stop_type limit, stop_reason) is an unfinished generation: the right answer FAILS and the reason names "
          "the field and the value",
          all(kind == "length" and v == (False, "unfinished: the engine stopped it with " + said)
              for (label, kind, v), (_, _, said) in zip(got, spelled)),
          [(label, kind, v) for label, kind, v in got if kind != "length" or v[0]][:3])
    other_stop = [dict(fin(finish_reason="stop"), meta={"num_predict": BUDGET}), dict(fin(stop_type="eos"), meta={"num_predict": BUDGET}),
                  dict(fin(finish_reason="stop", eval_count=None), meta={"num_predict": BUDGET})]
    check("K ... and a stop reason that is no length stop (finish_reason stop, stop_type eos) is a finished generation, "
          "also where it is the only field that says the engine ended the reply itself (no token count: not 'aborted')",
          all(checker.stop_kind(r, trace) is None for r in other_stop) and checker.grade_one(trace, right, other_stop[0])[0],
          [checker.stop_kind(r, trace) for r in other_stop])

    # A damaged row: a token count or a recorded budget that is not a whole number. Whether the
    # generation ran into its budget cannot be told. (Old: the count was skipped and the right answer
    # in such a row passed.)
    hurt = (("eval_count '48,000'", fin(eval_count="48,000")), ("eval_count 'abc'", fin(eval_count="abc")),
            ("eval_count 900.5", fin(eval_count=900.5)), ("eval_count '900.0' as text", fin(eval_count="900.0")),
            ("eval_count a list", fin(eval_count=[900])), ("eval_count true", fin(eval_count=True)),
            ("meta.num_predict '16k'", in_meta(num_predict="16k", done_reason="stop")),
            ("meta.max_tokens 16000.5", in_meta(max_tokens=16000.5, done_reason="stop")),
            ("meta.n_predict a list", in_meta(n_predict=[1], done_reason="stop")))
    got = [(label, checker.damaged(r), checker.grade_one(trace, right, r)) for label, r in hurt]
    check("K a damaged row - a token count or a recorded budget that is not a whole number (%d spellings) - FAILS by "
          "name, 'damaged row: ...', whatever its text is" % len(hurt),
          all(bad and not ok and why == "damaged row: %s - whether the generation finished cannot be told" % bad
              for _, bad, (ok, why) in got), [(label, bad, v) for label, bad, v in got if not bad or v[0]][:3])
    whole = [fin(eval_count="900"), fin(eval_count=900.0), fin(eval_count=" 900 "), in_meta(num_predict=str(BUDGET), done_reason="stop"),
             in_meta(num_predict=float(BUDGET), done_reason="stop"), fin()]
    check("K ... and a whole number written as text or as a float (\"900\", 900.0, \"%d\") is a whole number: such a row "
          "is graded, and the right answer in it passes" % BUDGET,
          all(checker.damaged(r) is None for r in whole) and checker.damaged(None) is None
          and all(checker.grade_one(trace, right, r)[0] for r in whole), [checker.damaged(r) for r in whole])

    # A token count below zero (finding 3.1 of the external review of 2026-12-09): a whole number, and no
    # count an engine gave. 0 stays a count. (Old: damaged() answered nothing for -5, the right answer in
    # such a row passed, and the model was ranked on it.)
    below_zero = (-1, -5, "-5", -1.0, " -5 ", -(10 ** 12 - 1))
    got = [(v, checker.damaged(fin(eval_count=v)), checker.grade_one(trace, right, fin(eval_count=v))) for v in below_zero]
    check("K a token count below zero (-1, -5, \"-5\", -1.0; %d spellings) makes a damaged row named 'eval_count <value> "
          "is negative': the right answer in it FAILS by that name" % len(below_zero),
          all(bad == "eval_count %r is negative" % (v,)
              and verdict == (False, "damaged row: %s - whether the generation finished cannot be told" % bad)
              for v, bad, verdict in got),
          [g for g in got if g[1] != "eval_count %r is negative" % (g[0],) or g[2][0]][:3])
    zero = (0, "0", 0.0, "-0", -0.0)
    check("K ... and a count of zero, however it is written (0, \"0\", 0.0, \"-0\", -0.0), is a count: the row is not damaged",
          all(checker.damaged(fin(eval_count=v)) is None for v in zero), [checker.damaged(fin(eval_count=v)) for v in zero])

    # A recorded budget that is not positive: -1 ("no limit"), 0, "-1", -1.0 under each of the three
    # keys - alone, and next to a num_predict that is in order. Such a row was not generated under the
    # suite's budget: a damaged row, never "cut at the cap", and the budget of the test does not stand in
    # for what it records. (Fourth external review, 3.4. Old: named_budget gave -1, 0 >= -1 held, and
    # EVERY such row read as cut at the cap; with 0 the row was silently held to the budget of the test.)
    not_positive = (-1, 0, "-1", -1.0)
    unbudgeted = []
    for key in ("num_predict", "n_predict", "max_tokens"):
        for value in not_positive:
            unbudgeted.append((key, value, dict(row_of(right, "finished"), meta={key: value, "done_reason": "stop"})))
            if key != "num_predict":
                unbudgeted.append((key, value, in_meta(**{key: value, "done_reason": "stop"})))
    got = [(key, value, checker.damaged(r), checker.grade_one(trace, right, r)) for key, value, r in unbudgeted]
    check("K a recorded budget that is not positive (-1, 0, \"-1\", -1.0 under num_predict, n_predict and max_tokens; "
          "%d rows) is a damaged row: 'meta.<key> <value> is not a positive budget', and the right answer in it FAILS "
          "by that name" % len(unbudgeted),
          all(bad == "meta.%s %r is not a positive budget" % (key, value)
              and v == (False, "damaged row: %s - whether the generation finished cannot be told" % bad)
              for key, value, bad, v in got), [x for x in got if not x[2] or x[3][0]][:3])
    counts = (0, 900, BUDGET - 1, BUDGET, BUDGET + 4000)
    capped = [(key, value, n) for key, value, r in unbudgeted for n in counts
              if checker.stop_kind(dict(r, eval_count=n), trace) == "cap" or checker.named_budget(r) is not None]
    check("K ... such a budget is never a cap: with a token count of 0, 900, one under the suite's budget, that "
          "budget itself or 4000 more, the row is not 'cut at the cap' - its value is not compared with eval_count, "
          "and the budget of the test does not stand in for it (old: 'cap' for every one of them)",
          not capped and len(unbudgeted) * len(counts) == 100, capped[:3])
    as_budget = getattr(checker, "as_budget", lambda v: v)
    check("K a budget is a positive whole number wherever the checker reads one (as_budget): 16000, \"16000\" and "
          "16000.0 are 16000; -1, 0, \"-1\", -1.0, 900.5, \"16k\", true and nothing are no budget",
          [as_budget(v) for v in (16000, "16000", 16000.0, " 16000 ")] == [16000] * 4
          and all(as_budget(v) is None for v in (-1, 0, "-1", -1.0, 900.5, "16k", True, None, [16000], float("nan"))),
          [as_budget(v) for v in (16000, "16000", 16000.0, -1, 0, "-1", -1.0, 900.5, "16k", True, None)])
    bare_full = {"tier": "v2_longctx_code", "ok_http": True, "response": "text", "eval_count": BUDGET, "done_reason": "stop"}
    check("K a test whose own budget is not positive gives no cap either (a row that names no budget is held to a "
          "positive budget of the test, and to nothing else)",
          checker.stop_kind(bare_full, dict(trace, budget_tokens=BUDGET)) == "cap"
          and all(checker.stop_kind(bare_full, dict(trace, budget_tokens=b)) is None for b in (-1, 0, "-1", None, "x")))
    source = open(os.path.join(HERE, "checker.py"), encoding="utf-8").read()
    rule = ("        if not whole(meta.get(key)):\n"
            "            return \"meta.%s %r is not a whole number\" % (key, meta.get(key))\n"
            "        if meta.get(key) is not None and float(meta.get(key)) <= 0:\n"
            "            return \"meta.%s %r is not a positive budget\" % (key, meta.get(key))\n")
    check("K damaged() holds the two lines of the rule, right after the whole-number test, in the wording the five "
          "v2 checkers share", source.count(rule) == 1)

    # A number no engine counts to, where a count or a budget should stand: 10**400 (JSON can carry such
    # an integer, and float() of it raises), 10**12, a float of that size, text of 5,000 digits - each
    # also negated, under each budget key and as eval_count. damaged() has to ANSWER, grade_one has to
    # fail the row by name, and no function that reads a budget may raise. (The review of 2026-12-08:
    # the second line of the rule, "float(meta.get(key)) <= 0", ended in OverflowError for 10**400.)
    limit = getattr(checker, "COUNT_LIMIT", 10 ** 12)
    beyond = (10 ** 400, -(10 ** 400), limit, -limit, 1e300, -1e300, "9" * 5000, "-" + "9" * 5000, "1" + "0" * 12,
              # ... and what is no whole number although the pattern of the rule took it for one until the pass of 2026-12-09: Infinity and NaN, as json reads them; digits between two control characters (the pattern read
              # the character as a blank, int() does not: ValueError in damaged() and as_budget()); digits between
              # no-break spaces and digits of another script (read as a budget). Text is the digits 0-9, blanks around.
              float("inf"), float("-inf"), "\x1f48\x1f", "\u00a048\u00a0", "\u0664\u0668")
    endless, raised = [], []
    for value in beyond:
        rows = [("meta." + key, dict(row_of(right, "finished"), meta={key: value, "done_reason": "stop"}))
                for key in ("num_predict", "n_predict", "max_tokens")] + [("eval_count", fin(eval_count=value))]
        for where, r in rows:
            try:
                answer = (checker.damaged(r), checker.grade_one(trace, right, r), checker.stop_kind(r, trace),
                          checker.named_budget(r), checker.unfinished(r, trace))
            except Exception as e:                                         # noqa: BLE001 - the point of the check
                raised.append((where, str(value)[:12], "%s: %s" % (type(e).__name__, e)))
                continue
            endless.append((where, value, r) + answer)
    check("K a number of 10**12 or more where a token count or a budget should stand (10**400, 10**12, 1e300, text of "
          "5,000 digits, each also negated; Infinity) and text that is not the digits 0-9 (control characters, no-break "
          "spaces, digits of another script; %d rows in all) is a damaged row, '... is not a whole number': damaged() "
          "answers and nothing raises (old: OverflowError for a budget of 10**400, ValueError for digits between control "
          "characters), the right answer in the row FAILS by that name, and such a budget is never a budget and never a "
          "cap" % (len(beyond) * 4),
          not raised and len(endless) == len(beyond) * 4
          and all(bad == "%s %r is not a whole number" % (where, value)
                  and verdict == (False, "damaged row: %s - whether the generation finished cannot be told" % bad)
                  and (where == "eval_count" or (budget is None and kind != "cap"))
                  for where, value, _, bad, verdict, kind, budget, _ in endless),
          raised[:2] or [(x[0], str(x[1])[:12], x[3] and x[3][:40], x[4][0], x[5], x[6]) for x in endless
                         if not x[3] or x[4][0] or (x[0] != "eval_count" and (x[6] is not None or x[5] == "cap"))][:3])
    check("K ... while the largest number below that limit is a whole number and a budget (%d)" % (limit - 1),
          as_budget(limit - 1) == limit - 1 and as_budget(float(10 ** 11)) == 10 ** 11
          and all(as_budget(v) is None for v in beyond)
          and checker.damaged(in_meta(num_predict=limit - 1, done_reason="stop")) is None
          and checker.grade_one(trace, right, in_meta(num_predict=limit - 1, done_reason="stop"))[0])

    # the same verdicts without the benchmark modules: a copy of checker.py alone, LLM_BENCH_DIR empty
    alone = os.path.join(ROOT, "alone")
    empty = os.path.join(ROOT, "no_bench_here")
    os.makedirs(alone)
    os.makedirs(empty)
    shutil.copy(os.path.join(HERE, "checker.py"), alone)
    small = {k: v for k, v in t.items() if k not in ("prompt", "preamble", "asserts", "meta")}
    answer = "ANSWER: %d" % t["expected"] if t["verify_type"] == "exact_int" else "```python\npass\n```"
    cases = [(small, answer, row_of(answer, kind, named)) for kind in ("cap", "length", "aborted") for named in (True, False)]
    small_trace = {k: v for k, v in trace.items() if k not in ("prompt", "preamble", "asserts", "meta")}
    cases += [(small_trace, right, r) for _, r, _ in spelled] + [(small_trace, right, r) for _, r in hurt]
    cases += [(small_trace, right, r) for _, _, r in unbudgeted] + [(small_trace, right, x[2]) for x in endless]
    cases += [(small, "", row_of("", "finished")), (small, "", None), (small, "   ", row_of("   ", "cap")),
              (small, answer, row_of(answer, "finished")), (small, answer, None)]
    path = os.path.join(ROOT, "standalone_cases.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cases, f)
    env = dict(os.environ, LLM_BENCH_DIR=empty)
    env.pop("PYTHONPATH", None)
    p = subprocess.run([sys.executable, "-B", "-c", STANDALONE, alone, path], capture_output=True, text=True, env=env,
                       cwd=alone)
    try:
        got = json.loads(p.stdout)
    except ValueError:
        got = {"bench_modules": None, "verdicts": [], "error": (p.stderr or p.stdout)[-300:]}
    here = [list(checker.grade_one(*c)) for c in cases]
    check("K a copy of checker.py with no benchmark modules in reach imports and runs", got["bench_modules"] is False,
          got)
    check("K without the benchmark modules: the same verdict and the same reason for all %d unfinished, damaged and "
          "empty generations" % (len(cases) - 2), got["verdicts"][:-2] == here[:-2] and not any(v[0] for v in here[:-2]),
          (got["verdicts"][:-2], here[:-2]))
    check("K without the benchmark modules a finished answer is not graded at all: BenchModulesMissing, no guess",
          got["verdicts"][-2:] == ["BenchModulesMissing"] * 2 and all(v[0] for v in here[-2:]), got["verdicts"][-2:])
    # a benchmark folder whose grader.py cannot be imported (a module it needs is missing): the same again
    half = os.path.join(ROOT, "half_a_bench")
    os.makedirs(half)
    with open(os.path.join(half, "grader.py"), "w", encoding="utf-8") as f:
        f.write("import scoring\nfrom a_module_that_is_not_there import something\n")
    with open(os.path.join(half, "scoring.py"), "w", encoding="utf-8") as f:
        f.write("PROTOCOL_VERSION = 'none'\n")
    p = subprocess.run([sys.executable, "-B", "-c", STANDALONE, alone, path], capture_output=True, text=True,
                       env=dict(env, LLM_BENCH_DIR=half), cwd=alone)
    try:
        got = json.loads(p.stdout)
    except ValueError:
        got = {"bench_modules": None, "verdicts": [], "error": (p.stderr or p.stdout)[-300:]}
    check("K a benchmark folder whose grader.py cannot be imported is the same case: no traceback, the same verdicts "
          "for unfinished and empty generations, BenchModulesMissing for the rest",
          got["bench_modules"] is False and got["verdicts"][:-2] == here[:-2]
          and got["verdicts"][-2:] == ["BenchModulesMissing"] * 2, got)


def check_command_line(set_name, tests_name, tests, ref_dir, other):
    tests_path = os.path.join(HERE, tests_name)
    by_id = {t["id"]: t for t in tests}
    ids = list(by_id)
    seed_entry = json.load(open(tests_path, encoding="utf-8"))["seed"]

    def answer(tid, right=True):
        t = by_id[tid]
        if t["verify_type"] == "exact_int":
            return "ANSWER: %d" % (t["expected"] + (0 if right else 1))
        return "```python\npass\n```"                     # only ever stored in rows that did not finish: never run

    def rows_for(model, tid, k, kinds=None):
        """k samples of one cell. Trace tests: finished rows, right or (sample 2) wrong. Code tests:
        rows that did not finish - they fail without any code being run."""
        out = []
        for i in range(1, k + 1):
            if by_id[tid]["verify_type"] == "exact_int":
                r = row_of(answer(tid, right=(i != 2)), "finished")
            else:
                kind = (kinds or ("cap", "length", "aborted"))[(i - 1) % 3]
                r = row_of(answer(tid), kind)
            r.update(model=model, test_id=tid, sample=i)
            r["meta"]["tests_seed"] = seed_entry
            out.append(r)
        return out

    rows = []
    for tid in ids:
        rows += rows_for("all-six", tid, 3)
    for tid in ids[:3]:
        rows += rows_for("stopped-half-way", tid, 3)
    for tid in ids:
        rows += rows_for("uneven", tid, 2 if tid == ids[-1] else 3)
    for tid in ids:
        rows += rows_for("mixed", tid, 3)
    legacy = dict(row_of(answer(ids[0]), "finished"), model="mixed", test_id=ids[0])       # no sample index
    rows.append(legacy)
    for tid in ids:                                            # an empty reply with the whole budget spent
        rows.append(dict(row_of("", "cap"), model="silent", test_id=tid, sample=1))
    path = os.path.join(ROOT, "rows_cli.jsonl")
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in rows))
    code, text = run_cli([tests_path, path])
    lines = {l.split()[0]: l for l in text.splitlines() if l and not l.startswith(" ")}
    n_trace = sum(1 for t in tests if t["verify_type"] == "exact_int")
    mean = (n_trace * 2 / 3) / len(ids)
    check("L a run that reached every test gets its mean over all %d tests (%.3f) and is marked complete"
          % (len(ids), mean), "%5.3f" % mean in lines.get("all-six", "") and lines["all-six"].rstrip().endswith("complete"),
          lines.get("all-six"))
    check("L a run that stopped after 3 of %d tests is INCOMPLETE and has no mean" % len(ids),
          "INCOMPLETE: 3 of %d tests attempted" % len(ids) in lines.get("stopped-half-way", "")
          and not re.search(r"\s[01]\.\d{3}\s", lines["stopped-half-way"]), lines.get("stopped-half-way"))
    check("L a run whose cells hold 2 to 3 samples is INCOMPLETE and has no mean",
          "INCOMPLETE: cells hold 2 to 3 samples" in lines.get("uneven", "")
          and not re.search(r"\s[01]\.\d{3}\s", lines["uneven"]), lines.get("uneven"))
    check("L a cell that holds rows with and without a sample index: no traceback, the cell is shown as '?', the "
          "message names the cell, the run has no mean, the exit code is 3 (the scheme of 2026-12-11; until then 1)",
          code == 3 and " ? " in lines.get("mixed", "") + " " and "could not be scored" in lines.get("mixed", "")
          and "holds base rows with a sample index next to rows without one" in text
          and not re.search(r"\s[01]\.\d{3}\s", lines.get("mixed", "")), (code, lines.get("mixed")))
    trace_id = next(i for i in ids if by_id[i]["verify_type"] == "exact_int")
    code_id = next(i for i in ids if by_id[i]["verify_type"] == "python")
    want = "all-six %s: 1 of 3 samples failed: answered %d, expected %d" % (
        trace_id, by_id[trace_id]["expected"] + 1, by_id[trace_id]["expected"])
    check("L a cell at 2/3 is listed with the reason of the sample that failed", want in text and " 0.67" in text, text[:600])
    want = "all-six %s: 3 of 3 samples failed: %s" % (code_id, " | ".join(UNFINISHED[k] for k in ("cap", "length", "aborted")))
    check("L a lost sample that did not finish is listed with the kind of stop - cap, length, abort - not as "
          "'cut at the token cap' for all three", want in text, [l for l in text.splitlines() if code_id in l][:2])
    check("L the header names the version of the scoring rules that bench/scoring.py carries",
          "protocol %s (bench/scoring.py)" % checker.scoring.PROTOCOL_VERSION in text.splitlines()[0], text.splitlines()[0])
    check("L an empty reply that used up the budget is listed as cut at the token cap, not as a transport failure",
          "silent %s: 1 of 1 samples failed: %s" % (ids[0], UNFINISHED["cap"]) in text
          and "0.000" in lines.get("silent", "") and lines["silent"].rstrip().endswith("complete"), lines.get("silent"))
    check("L rows generated under the budget of the tests file are not listed as rows of another budget",
          "TOKEN BUDGET" not in text and "name a budget" not in text)

    # a test whose definition is annulled: shown, but in no mean and no count
    doc = json.load(open(tests_path, encoding="utf-8"))
    doc["tests"][-1]["annulled"] = {"date": "2026-12-06", "reason": "self-test"}
    path_annulled = os.path.join(ROOT, "tests_annulled.json")
    with open(path_annulled, "w", encoding="utf-8") as f:
        json.dump(doc, f)
    code, text = run_cli([path_annulled, path])
    lines = {l.split()[0]: l for l in text.splitlines() if l and not l.startswith(" ")}
    mean = (sum(1 for t in tests[:-1] if t["verify_type"] == "exact_int") * 2 / 3) / (len(ids) - 1)
    check("L a test whose definition says 'annulled' is shown but counts nowhere: the mean is over the other %d tests "
          "(%.3f), and so is 'attempted'" % (len(ids) - 1, mean),
          "annulled, in no mean and no count: %s" % ids[-1] in text and "%5.3f" % mean in lines.get("all-six", "")
          and lines["all-six"].rstrip().endswith("complete")
          and "INCOMPLETE: 3 of %d tests attempted" % (len(ids) - 1) in lines.get("stopped-half-way", ""),
          (lines.get("all-six"), lines.get("stopped-half-way")))

    # a tests file that says how many samples a cell should hold (this suite's files do not)
    doc = json.load(open(tests_path, encoding="utf-8"))
    doc["samples_per_cell"] = 3
    path_spc = os.path.join(ROOT, "tests_samples_per_cell.json")
    with open(path_spc, "w", encoding="utf-8") as f:
        json.dump(doc, f)
    code, text = run_cli([path_spc, path])
    lines = {l.split()[0]: l for l in text.splitlines() if l and not l.startswith(" ")}
    check("L a complete run with one sample in every cell, against a tests file that asks for three, keeps its mean "
          "and says both numbers; a run with three is plainly 'complete'",
          lines.get("silent", "").rstrip().endswith("complete; 1 sample(s) per cell, the tests file asks for 3")
          and "0.000" in lines.get("silent", "") and lines.get("all-six", "").rstrip().endswith("complete"),
          (lines.get("silent"), lines.get("all-six")))

    # rows of the OTHER instance set against this tests file
    foreign = [dict(r, meta=dict(r["meta"], tests_seed=other)) for r in rows_for("all-six", ids[0], 3)]
    path2 = os.path.join(ROOT, "rows_other_set.jsonl")
    with open(path2, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in foreign))
    code, text = run_cli([tests_path, path2])
    check("L rows generated from the other instance set (%r) are not scored against %s: the message says how many "
          "rows of which set were refused and names the seed entry of the tests file; exit code 1" % (other, tests_name),
          code == 1 and text.startswith("NOT SCORED") and "all-six" not in text
          and ("3 row(s) of set %r" % str(other)) in text and repr(seed_entry) in text, (code, text[:300]))
    # ... and so are rows of another LIVE set: the seed entry of a live set is the word with a fingerprint
    # of its content, so a live set that was generated again is another set (old: every live set said
    # "live", and rows of two seasons were scored together). Tried on a copy of this tests file whose
    # header reads as a live set's does.
    as_live = json.load(open(tests_path, encoding="utf-8"))
    as_live.update(seed="live-" + as_live["instance_set"], set="live")
    path_live = os.path.join(ROOT, "tests_as_live.json")
    with open(path_live, "w", encoding="utf-8") as f:
        json.dump(as_live, f)
    season = lambda entry: [dict(r, meta=dict(r["meta"], tests_seed=entry)) for r in rows_for("all-six", ids[0], 3)]
    with open(path2, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in season("live-ba9876543210")))
    code, text = run_cli([path_live, path2])
    check("L rows of ANOTHER live set (another fingerprint in the seed entry) are not scored against a live set: message "
          "with the number of rows, exit code 1",
          code == 1 and text.startswith("NOT SCORED") and "3 row(s) of set 'live-ba9876543210'" in text
          and repr(as_live["seed"]) in text, (code, text[:300]))
    with open(path2, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in season(as_live["seed"])))
    code, text = run_cli([path_live, path2])
    check("L ... and rows that carry the seed entry of that live set are scored",
          code == 0 and "NOT SCORED" not in text and "all-six" in text, (code, text[:300]))

    # a damaged row: its cell is not scored (shown as '?'), the run has no mean, exit code 1
    hurt = []
    for tid in ids:
        for r in rows_for("damaged-count", tid, 3):
            if tid == ids[0] and r["sample"] == 2:
                r["eval_count"] = "48,000"
            hurt.append(r)
    path_hurt = os.path.join(ROOT, "rows_damaged.jsonl")
    with open(path_hurt, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in hurt))
    code, text = run_cli([tests_path, path_hurt])
    line = next((l for l in text.splitlines() if l.startswith("damaged-count")), "")
    check("L a cell that holds a damaged row (eval_count \"48,000\") is not scored: shown as '?', listed with the "
          "reason, the run has no mean, exit code 3 (old: the row was graded as a finished generation)",
          code == 3 and " ? " in line + " " and "1 cell(s) could not be scored" in line
          and not re.search(r"\s[01]\.\d{3}\s", line)
          and ("damaged-count %s: a row of the cell is damaged (eval_count '48,000' is not a whole number)" % ids[0]) in text,
          (code, line[-140:], text[-300:]))
    # ... and so is a row that records a budget of -1 ("no limit"): not scored, not listed as a row of
    # "another token budget", and never counted as cut at the cap
    unlimited = []
    for tid in ids:
        for r in rows_for("no-limit", tid, 3):
            if tid == ids[0] and r["sample"] == 2:
                r["meta"]["num_predict"] = -1
            unlimited.append(r)
    path_unlimited = os.path.join(ROOT, "rows_no_limit.jsonl")
    with open(path_unlimited, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in unlimited))
    code, text = run_cli([tests_path, path_unlimited])
    line = next((l for l in text.splitlines() if l.startswith("no-limit")), "")
    check("L a cell that holds a row with a recorded budget of -1 is not scored: shown as '?', listed as a damaged "
          "row with the reason, the run has no mean, exit code 3, and the row is not listed under 'another token "
          "budget' (old: the row counted as cut at the token cap)",
          code == 3 and " ? " in line + " " and "1 cell(s) could not be scored" in line
          and not re.search(r"\s[01]\.\d{3}\s", line) and "TOKEN BUDGET" not in text and "name a budget" not in text
          and ("no-limit %s: a row of the cell is damaged (meta.num_predict -1 is not a positive budget)" % ids[0]) in text,
          (code, line[-140:], text[-300:]))
    # ... and a row whose recorded budget is an integer too large for a float (a results file can carry one)
    endless = []
    for tid in ids:
        for r in rows_for("huge-budget", tid, 3):
            if tid == ids[0] and r["sample"] == 2:
                r["meta"]["num_predict"] = 10 ** 400
            endless.append(r)
    path_endless = os.path.join(ROOT, "rows_huge_budget.jsonl")
    with open(path_endless, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in endless))
    try:
        code, text = run_cli([tests_path, path_endless])
    except Exception as e:                                                 # noqa: BLE001 - a traceback is the failure
        code, text = None, "%s: %s" % (type(e).__name__, e)
    line = next((l for l in text.splitlines() if l.startswith("huge-budget")), "")
    check("L a cell that holds a row with a recorded budget of 10**400 is not scored either: a damaged row with the "
          "reason, the run has no mean, exit code 3 - a message, not a traceback (old: OverflowError)",
          code == 3 and " ? " in line + " " and "1 cell(s) could not be scored" in line
          and not re.search(r"\s[01]\.\d{3}\s", line)
          and ("huge-budget %s: a row of the cell is damaged (meta.num_predict 1" + "0" * 400 + " is not a whole number)")
          % ids[0] in text, (code, line[-140:], text[-300:]))

    # the engine's prompt token count next to the estimates
    est = by_id[ids[0]]["prompt_tokens_estimated"]
    big = by_id[ids[-1]]
    counted = rows_for("all-six", ids[0], 1) + rows_for("all-six", ids[-1], 1)
    counted[0]["meta"]["prompt_tokens"] = int(est["pessimistic"] * 0.9)
    counted[1]["meta"]["prompt_tokens"] = big["num_ctx"] - big["budget_tokens"] + 1        # one token too many
    path3 = os.path.join(ROOT, "rows_tokens.jsonl")
    with open(path3, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in counted))
    code, text = run_cli(["--prompt-tokens", tests_path, path3])
    first = next((l for l in text.splitlines() if ids[0] in l), "")
    last = next((l for l in text.splitlines() if ids[-1] in l), "")
    check("L --prompt-tokens: the engine's count next to both estimates, with its ratio to the pessimistic one",
          code == 0 and all(str(x) in first for x in (est["chars_div_3_6"], est["pessimistic"], int(est["pessimistic"] * 0.9)))
          and " 0.900 " in first and "yes (" in first, first)
    check("L --prompt-tokens: a prompt that leaves less than the budget in the context is flagged",
          "NO: %d tokens, num_ctx is %d" % (big["num_ctx"] + 1, big["num_ctx"]) in last
          and "too LOW" in text, last)

    # rows that name another token budget than the tests file gives: scored as they stand, and listed
    doubled = []
    for tid in ids:
        for r in rows_for("double-budget", tid, 1, kinds=("length",)):
            r["meta"]["num_predict"] = 2 * BUDGET
            if tid == trace_id:
                r["eval_count"] = BUDGET + 4000           # more tokens than the suite gives, finished by itself
            doubled.append(r)
    path4 = os.path.join(ROOT, "rows_other_budget.jsonl")
    with open(path4, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in doubled))
    code, text = run_cli([tests_path, path4])
    line = next((l for l in text.splitlines() if l.startswith("double-budget")), "")
    check("L rows that name another token budget than the tests file gives are scored as they stand - an answer of "
          "%d tokens under a budget of %d passes - and are listed with both budgets" % (BUDGET + 4000, BUDGET),
          code == 0 and " 1.00" in line and "%d row(s) under ANOTHER TOKEN BUDGET" % len(ids) in line
          and "double-budget: %d scored row(s) name a budget of %d tokens; the tests file gives %d"
          % (len(ids), 2 * BUDGET, BUDGET) in text, (code, line, text[-300:]))

    # input the command line cannot use: a message, never a traceback - exit code 1 for a file that cannot be
    # used (nothing was scored), 2 for a command line that is wrong (the scheme of 2026-12-11; until then 2 for both)
    path5 = os.path.join(ROOT, "rows_not_objects.jsonl")
    with open(path5, "w", encoding="utf-8") as f:
        f.write(json.dumps(doubled[0]) + "\n[1, 2]\n")
    for args, what, said, want in (
            ([tests_path, path5], "a results line that is JSON but not an object", "line 2 is JSON but not an object", 1),
            ([tests_path, os.path.join(ROOT, "no_such_results.jsonl")], "a results file that is not there", "cannot be read", 1),
            ([os.path.join(ROOT, "no_such_tests.json"), path], "a tests file that is not there", "cannot be read", 1),
            ([path, path], "a tests file that is no tests file", "tests file", 1),
            ([tests_path], "one argument instead of two", "Usage as a script", 2)):
        try:
            code, text = run_cli(args)
        except BaseException as e:                       # noqa: BLE001 - a traceback or SystemExit is the failure
            code, text = None, "%s: %s" % (type(e).__name__, e)
        check("L %s: a message and exit code %d, not a traceback" % (what, want), code == want and said in text, (code, text[:200]))
    # the two files in the order of the text checker: read as such (audit 2026-12-11, 4.3.i)
    code, text = run_cli([path, tests_path])
    check("L 'checker.py results.jsonl tests.json' (the order of the text checker) is read as the two files",
          code == 3 and "all-six" in text and "mixed" in text, (code, text[:200]))
    check_audit_1211(tests_path, tests, path_annulled_rows=os.path.join(ROOT, "rows_annulled_1211.jsonl"), ref_dir=ref_dir)


def check_audit_1211(tests_path, tests, path_annulled_rows, ref_dir):
    """The repairs after the external audit of 2026-12-11 (4.2.j, 4.3), each with the case that showed
    the defect."""
    # 4.2.j: a name in the INDEX of an item assignment is read, not rebound
    pre = "RATES = {'A': 1}\n\ndef quote(code):\n    return RATES[code] * 2\n\ndef target(x):\n    return x\n"
    fake = {"id": "fake_fix", "task_type": "fix", "verify_type": "python", "preamble": pre, "asserts": ""}
    fix = fenced("def quote(code):\n    return RATES[code] * 3\n")
    check("L audit 4.2.j: _bindings of 'CACHE[target] = 1' binds CACHE (as a change of it) and not target",
          sorted(checker._bindings(checker._parse("CACHE[target] = 1"))) == ["CACHE"],
          checker._bindings(checker._parse("CACHE[target] = 1")))
    for label, extra in (("a usage example 'seen[quote] = quote(\"A\")'", "seen = {}\nseen[quote] = quote('A')\nprint(seen)\n"),
                         ("'CACHE[target] = 1'", "CACHE = {}\nCACHE[target] = 1\n"),
                         ("'o.quote = 1'", "class O:\n    pass\no = O()\no.quote = 1\n")):
        code, note_ = checker.answer_code(fake, fix + "Example:\n" + fenced(extra))
        check("L audit 4.2.j: a bug fix followed by %s - the fix is the block that is run (until 2026-12-11 the example "
              "was taken for the last rewrite of quote and graded instead)" % label,
              code is not None and "RATES[code] * 3" in code and "seen" not in code and "CACHE" not in code and not note_,
              (code, note_))
    code, note_ = checker.answer_code(fake, fenced("RATES['A'] = 5\n"))
    check("L audit 4.2.j: an answer that changes an entry of the table (RATES['A'] = 5) still rewrites RATES",
          code == "RATES['A'] = 5\n" and checker.rewritten_names(fake, code) == {"RATES"}, (code, note_))

    by_id = {t["id"]: t for t in tests}
    trace = next(t for t in tests if t["verify_type"] == "exact_int")
    good = "ANSWER: %d" % trace["expected"]
    finished = dict(row_of(good, "finished"), model="m", test_id=trace["id"], sample=1)
    # 4.3.a: a row whose meta is not an object
    for meta in ("abc", [1], 5, True):
        hurt = dict(finished, meta=meta)
        try:
            cells, problems = checker.score(by_id, [hurt])
            said = problems[0][2] if problems else ""
        except Exception as e:                           # noqa: BLE001 - a traceback is the failure
            cells, said = {}, "RAISED %s: %s" % (type(e).__name__, e)
        try:
            checker.grade_one(trace, good, hurt)
            raised = ""
        except checker.UnreadableRow as e:
            raised = str(e)
        except Exception as e:                           # noqa: BLE001
            raised = "another exception: %s" % type(e).__name__
        check("L audit 4.3.a: a row whose meta is %r - score() lists its cell as one that cannot be scored, grade_one "
              "raises UnreadableRow (until 2026-12-11 bench/scoring.py raised AttributeError)" % (meta,),
              "`meta` that is not an object" in said and not cells.get("m") and "`meta` that is not an object" in raised,
              (said, raised))
    # 4.3.b / 4.3.c: a transport failure holds no answer and has no stop kind
    check("L audit 4.3.b: grade_one on a row with ok_http false and the right answer: no answer (until 2026-12-11 it "
          "passed)", checker.grade_one(trace, good, dict(finished, ok_http=False)) == (False, checker.NO_ANSWER),
          checker.grade_one(trace, good, dict(finished, ok_http=False)))
    kinds = [checker.stop_kind(dict(row_of(good, k), ok_http=False), trace) for k in ("cap", "length", "aborted")]
    check("L audit 4.3.c: stop_kind of a row with ok_http false is None at the cap and with done_reason length",
          kinds == [None, None, None], kinds)
    # 4.3 (budget): bench/grader.py is handed a row without a recorded budget with the budget this file used
    bare = {"tier": "new", "ok_http": True, "response": good, "eval_count": 900}
    view = checker.graded_view(bare, trace)
    named = dict(finished)
    check("L audit 4.3: a row that names no budget is handed to bench/grader.py with the test's budget "
          "(meta.num_predict %d); a row that names one is handed on as it is" % BUDGET,
          view["meta"] == {"num_predict": BUDGET} and "meta" not in bare and checker.graded_view(named, trace) is named,
          view)
    # ... and the verdict that depends on it (second review of 2026-12-11: the check above looks at graded_view
    # alone). A test whose budget (24,000) is above the 20,000 tokens of the v1 tier 'new'; a finished row of 22,000
    # tokens that names no budget. Handed on as it is, bench/scoring.py reads it as cut and bench/grader.py erases
    # the answer. The python reply has prose before its code: a reply that OPENS with a code fence is graded whole by
    # bench/grader.py even when it is read as cut (its rule 2b), so it would pass either way.
    py = next(t for t in tests if t["verify_type"] == "python")
    ref = open(os.path.join(ref_dir, "%s.py" % py["id"]), encoding="utf-8").read()
    wide = [(dict(trace, budget_tokens=24000), good, "the exact answer"),
            (dict(trace, budget_tokens=24000), "The trace gives this.\n\n" + good, "prose and the exact answer"),
            (dict(py, budget_tokens=24000), "Here is the fix.\n\n" + fenced(ref), "prose and the reference fix")]
    keep_view = checker.graded_view
    for t24, reply, what in wide:
        row = {"tier": "new", "ok_http": True, "response": reply, "eval_count": 22000, "done_reason": "stop"}
        got = checker.grade_one(t24, reply, row)
        try:
            checker.graded_view = lambda r, test: r         # the row handed on as it was until 2026-12-11
            bypassed = checker.grade_one(t24, reply, row)
        finally:
            checker.graded_view = keep_view
        check("L audit 4.3: %s in a finished row of 22,000 tokens that names no budget (tier 'new', the test's budget "
              "24,000) passes; handed to bench/grader.py as it was until 2026-12-11 it fails (the answer is erased)" % what,
              checker.stop_kind(row, t24) is None and checker.scoring.is_truncated(row) and got[0] and not bypassed[0],
              (checker.stop_kind(row, t24), got, bypassed))
    # second review of 2026-12-11 (6.3 of bench/scoring.py, followed here): a text 'ERROR: ...' is a transport
    # failure; text with no token count and a stop reason other than 'stop' is aborted
    err = dict(row_of("ERROR: timed out", "cap"))
    err_len = dict(row_of("ERROR: timed out", "length"))
    got = [checker.stop_kind(err, trace), checker.stop_kind(err_len, trace), checker.grade_one(trace, err["response"], err)]
    check("L review 4.3.c: a text 'ERROR: ...' (ok_http true) has no stop kind at the cap or with done_reason length, "
          "and holds no answer (aggregate.py reads it as no answer; until then it was also an unfinished generation)",
          got == [None, None, (False, checker.NO_ANSWER)], got)
    for reason in ("error", "unload"):
        r = dict(finished, eval_count=0, done_reason=reason)
        got = (checker.stop_kind(r, trace), checker.grade_one(trace, good, r))
        check("L review 6.3: text with 0 tokens and the stop reason %r is aborted, as bench/scoring.py reads it since its "
              "repair (until then: finished, and graded)" % reason,
              got[0] == "aborted" and got[1] == (False, UNFINISHED["aborted"]), got)
    r = dict(finished, eval_count=0, done_reason="stop")
    check("L review 6.3: text with 0 tokens and the stop reason 'stop' is finished, as before",
          checker.stop_kind(r, trace) is None and checker.grade_one(trace, good, r)[0], checker.grade_one(trace, good, r))
    # 4.3.f: the order of the questions - transport failure, damaged row, unfinished generation, empty response
    got = [checker.grade_one(trace, "", row_of("", "cap"))[1],
           checker.grade_one(trace, "", dict(row_of("", "finished"), eval_count="abc"))[1],
           checker.grade_one(trace, "", row_of("", "finished"))[1]]
    check("L audit 4.3.f: an empty reply at the cap is named as cut at the cap, on a damaged row as damaged, else as empty",
          got[0] == UNFINISHED["cap"] and got[1].startswith("damaged row: eval_count 'abc'") and got[2] == "empty response",
          got)
    # 4.3.e: a cell of an annulled test that cannot be scored counts nowhere
    doc = json.load(open(tests_path, encoding="utf-8"))
    victim = doc["tests"][0]["id"]
    doc["tests"][0]["annulled"] = {"date": "2026-12-11", "reason": "self-test"}
    path_a = os.path.join(ROOT, "tests_annulled_1211.json")
    with open(path_a, "w", encoding="utf-8") as f:
        json.dump(doc, f)
    rows = []
    for t in tests:
        r = dict(row_of("```python\npass\n```", "cap"), model="annulled-hurt", test_id=t["id"], sample=1)
        if t["id"] == victim:
            r["eval_count"] = "abc"
        rows.append(r)
    with open(path_annulled_rows, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in rows))
    code, text = run_cli([path_a, path_annulled_rows])
    line = next((l for l in text.splitlines() if l.startswith("annulled-hurt")), "")
    check("L audit 4.3.e: a damaged row in an annulled test is listed but counts nowhere - the run is complete, exit "
          "code 0 (until 2026-12-11: INCOMPLETE and exit code 1)",
          code == 0 and "  complete" in line and "INCOMPLETE" not in line and "(an annulled test: in no count)" in text,
          (code, line[-80:]))
    code, text = run_cli(["--help"])
    check("L --help prints the usage and exits with 0", code == 0 and "Usage as a script" in text, code)


def check_seed_handling():
    secret = 987654321987
    seed_file = os.path.join(ROOT, "a_seed_file.txt")
    with open(seed_file, "w", encoding="utf-8") as f:
        f.write("# season under test\n%d\n" % secret)
    out_dir = os.path.join(ROOT, "live_out")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        gen.main(["--live", "--live-seed-file", seed_file, "--out", out_dir])
    doc = json.load(open(os.path.join(out_dir, "tests.json"), encoding="utf-8"))
    texts = [out.getvalue(), open(os.path.join(out_dir, "tests.json"), encoding="utf-8").read()]
    for base, _, names in os.walk(os.path.join(out_dir, "ref")):
        texts += [open(os.path.join(base, n), encoding="utf-8").read() for n in names]
    check("S gen.py --live: the set says seed 'live-<12 hex digits>' - the word and a fingerprint of its content "
          "(old: the bare word 'live', the same for every live set) -, and the value of the seed is neither printed "
          "nor written (%d texts searched)" % len(texts),
          doc["seed"] == "live-" + gen.instance_id(doc["tests"]) and re.fullmatch(r"live-[0-9a-f]{12}", doc["seed"]) is not None
          and doc["set"] == "live" and not any(str(secret) in x for x in texts), doc["seed"])
    # another seed, another content, another fingerprint: rows of two live seasons can be told apart.
    # In this second season the first task is DRAWN AGAIN (its first draw is declared a repetition of the
    # public instance): the task builder is then given the text "<seed>/redraw-1" for a seed, and the
    # value must stay out of everything that is printed and written on that path as well. (The first task
    # that is NOT named in gen.SAME_AS_PUBLIC_ALLOWED: a task listed there because it cannot differ is not
    # drawn into another instance by any re-draw.)
    seed_file2 = os.path.join(ROOT, "a_seed_file_next_season.txt")
    with open(seed_file2, "w", encoding="utf-8") as f:
        f.write("%d\n" % (secret + 1))
    out_dir2 = os.path.join(ROOT, "live_out_next_season")
    first_id = next((t["id"] for t in doc["tests"] if t["id"] not in exempt_ids()), doc["tests"][0]["id"])
    judged, real_repeats = [], gen.repeats_public
    out2 = io.StringIO()

    def first_draw_repeats(test, public):
        if public is not None:                       # (None: the public set itself is being built in memory)
            judged.append(test["id"])
            if test["id"] == first_id and judged.count(first_id) == 1:
                return "prompt"
        return real_repeats(test, public)
    try:
        gen.repeats_public = first_draw_repeats
        with contextlib.redirect_stdout(out2):
            gen.main(["--live", "--live-seed-file", seed_file2, "--out", out_dir2])
    finally:
        gen.repeats_public = real_repeats
    doc2 = json.load(open(os.path.join(out_dir2, "tests.json"), encoding="utf-8"))
    check("S a live set built from another seed carries another seed entry: rows of two live seasons cannot be "
          "mistaken for one another (old: both said 'live')",
          doc2["seed"] != doc["seed"] and doc2["seed"].startswith("live-") and doc2["instance_set"] != doc["instance_set"],
          (doc["seed"], doc2["seed"]))
    texts2 = [out2.getvalue(), open(os.path.join(out_dir2, "tests.json"), encoding="utf-8").read()]
    for base, _, names in os.walk(os.path.join(out_dir2, "ref")):
        texts2 += [open(os.path.join(base, n), encoding="utf-8").read() for n in names]
    check("S ... and a live set with a task that was drawn again keeps the value of its seed out of everything as "
          "well: the task says world_seed 'live:%s/redraw-<n>', gen.py prints that it was drawn again, and the value "
          "is neither printed nor written (%d texts searched)" % (first_id, len(texts2)),
          re.fullmatch(r"live:%s/redraw-[1-9]\d*" % re.escape(first_id),
                       next(t for t in doc2["tests"] if t["id"] == first_id)["meta"]["world_seed"]) is not None
          and first_id + " (" in texts2[0].partition("drawn again for that: ")[2]
          and not any(str(secret + 1) in x or str(secret) in x for x in texts2),
          next(t for t in doc2["tests"] if t["id"] == first_id)["meta"]["world_seed"])
    check("S inside a test the live set still says 'live:<task id>' (the fingerprint is computed over the tests)",
          all(t["meta"]["world_seed"] == "live:%s" % t["id"] for t in doc["tests"]))
    again, _ = gen.rebuild(doc, live_seed_file=seed_file)
    check("S a live set is reproduced from the seed file byte for byte", gen.dumps(again) == texts[1])
    named, _ = gen.build(secret, 30000, 60000, gen.BUDGET_TOKENS, gen.NUM_CTX, log=lambda *a: None, seed_name="custom")
    named = json.loads(gen.dumps(named))
    apart = lambda t: dict({k: v for k, v in t.items() if k != "meta"},
                           meta={k: v for k, v in t["meta"].items() if k != "world_seed"})
    check("S the same integer given as --seed builds the same prompts, hidden cases and answers as the live set; "
          "only the entries that name the seed differ",
          [apart(t) for t in named["tests"]] == [apart(t) for t in doc["tests"]]
          and (named["seed"], named["set"]) == (secret, "custom")
          and all(t["meta"]["world_seed"] == "%d:%s" % (secret, t["id"]) for t in named["tests"]))
    real = gen.build
    try:
        def failing(seed, *a, **k):
            raise SystemExit("%s:lc4_trace_l: cannot fit the prompt into 60000 tokens" % seed)
        gen.build = failing
        try:
            gen.main(["--live", "--live-seed-file", seed_file, "--dry-run"])
            message = ""
        except SystemExit as e:
            message = str(e)
    finally:
        gen.build = real
    check("S a failed live build reports the failure without the value of the seed",
          "cannot fit the prompt" in message and str(secret) not in message and "<live seed>" in message, message)
    for argv, what in ((["--seed", "7"], "a seed that is neither public nor live is not written into the suite folder"),
                       (["--live", "--seed", "7"], "--live takes no --seed"),
                       (["--live", "--live-seed-file", os.path.join(ROOT, "no_such_file.txt"), "--dry-run"],
                        "--live without a seed file stops with a message"),
                       (["--live", "--live-seed-file", os.path.join(HERE, "README.md"), "--dry-run"],
                        "a seed file that does not hold one integer is refused")):
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                gen.main(argv)
            refused = False
        except SystemExit as e:
            refused = bool(str(e)) and str(e) != "0"
        check("S " + what, refused)
    # a live seed file that holds the public seed would make the live set the public one
    public_as_live = os.path.join(ROOT, "public_seed_as_live.txt")
    with open(public_as_live, "w", encoding="utf-8") as f:
        f.write("%d\n" % gen.SEED_PUBLIC)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            gen.main(["--live", "--live-seed-file", public_as_live, "--dry-run"])
        message = ""
    except SystemExit as e:
        message = str(e)
    check("S a live seed file that holds the public seed is refused", "holds the public seed" in message, message)


def short_name(path):
    """The 8.3 short form of `path` where Windows keeps one that differs, else None."""
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(1024)
        n = ctypes.windll.kernel32.GetShortPathNameW(path, buf, len(buf))
        return buf.value if 0 < n < len(buf) and buf.value != path else None
    except Exception:                                    # noqa: BLE001 - not Windows, or no such call
        return None


def check_suite_folder_guard():
    """gen.py must know its own folder however the path is spelled. The guard is asked directly
    here, and through gen.py's command line only on a scratch COPY of the suite: if the guard
    failed on the real folder, the generator would replace the live set."""
    ignores_case = os.path.normcase("Aa") == "aa"
    # a gen.py without the function is tested on the rule it had before: the path strings compared
    is_suite_folder = getattr(gen, "is_suite_folder", None) or (lambda path: os.path.abspath(path) == HERE)
    check("S gen.py asks one function, is_suite_folder, before it writes into a folder", hasattr(gen, "is_suite_folder"))
    spellings = [("as gen.py knows it", HERE), ("with a trailing separator", HERE + os.sep),
                 ("through a subfolder and '..'", os.path.join(HERE, "ref_public", "..")),
                 ("with forward slashes", HERE.replace(os.sep, "/"))]
    try:
        spellings.append(("relative to the working directory", os.path.relpath(HERE)))
    except ValueError:                                   # the working directory is on another drive
        pass
    if ignores_case:
        spellings += [("in upper case", HERE.upper()), ("in lower case", HERE.lower())]
    if short_name(HERE):
        spellings.append(("as its 8.3 short name", short_name(HERE)))
    for label, path in spellings:
        check("S gen.is_suite_folder: the suite folder %s is the suite folder" % label, is_suite_folder(path), path)
    for label, path in (("the folder above", os.path.dirname(HERE)), ("its reference directory", os.path.join(HERE, "ref_public")),
                        ("a folder somewhere else", ROOT), ("a folder that does not exist", os.path.join(ROOT, "nowhere")),
                        ("a sibling whose name begins like it", HERE + "_copy")):
        check("S gen.is_suite_folder: %s is not the suite folder" % label, not is_suite_folder(path), path)

    # the command line, on a scratch copy of the suite (generator modules only; nothing is built)
    copy = os.path.join(ROOT, "guard", "v2", "longctx_code")
    os.makedirs(copy)
    for name in os.listdir(HERE):
        if name == "gen.py" or (name.startswith("lc_") and name.endswith(".py")):
            shutil.copy(os.path.join(HERE, name), copy)
    with open(os.path.join(copy, "..", "seed_live.txt"), "w", encoding="utf-8") as f:
        f.write("424242\n")
    other_seed = os.path.join(ROOT, "guard", "another_seed.txt")
    with open(other_seed, "w", encoding="utf-8") as f:
        f.write("515151\n")
    respelled = copy.upper() if ignores_case else os.path.join(copy, "..", "longctx_code")
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    for argv, what in ((["--seed", "7"], "a set of another seed, no --out"),
                       (["--seed", "7", "--out", respelled], "a set of another seed, --out the suite folder spelled differently"),
                       (["--seed", "7", "--out", copy + os.sep], "a set of another seed, --out the suite folder with a trailing separator"),
                       (["--live", "--live-seed-file", other_seed], "a live set from another seed file than the suite's"),
                       (["--live", "--live-seed-file", other_seed, "--out", respelled],
                        "a live set from another seed file, --out the suite folder spelled differently")):
        before = set(os.listdir(copy))
        p = subprocess.run([sys.executable, "-B", os.path.join(copy, "gen.py")] + argv, capture_output=True, text=True,
                           env=env, cwd=ROOT)
        written = sorted(set(os.listdir(copy)) - before)
        for name in written:                             # leave the copy as it was for the next case
            path = os.path.join(copy, name)
            shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
        check("S gen.py refuses to write into its suite folder: %s (tried on a scratch copy)" % what,
              p.returncode != 0 and "suite folder" in p.stderr and not written, (p.returncode, p.stderr[-200:], written))
    # the control: what the suite folder is for is still written - the live set, from the suite's own seed file
    p = subprocess.run([sys.executable, "-B", os.path.join(copy, "gen.py"), "--live"], capture_output=True, text=True,
                       env=env, cwd=ROOT)
    made = os.path.join(copy, "tests.json")
    check("S gen.py --live, run in that scratch copy, writes the live set into its suite folder (the guard stops "
          "other sets, not this one)", p.returncode == 0 and os.path.isfile(made) and os.path.isdir(os.path.join(copy, "ref"))
          and json.load(open(made, encoding="utf-8")).get("set") == "live", (p.returncode, (p.stderr or p.stdout)[-200:]))


def main():
    t_start = time.time()
    args = sys.argv[1:]
    only = args[args.index("--set") + 1] if "--set" in args else "all"
    if only not in ("all", "live", "public"):
        print("--set takes live, public or all")
        return 2
    present = [s for s in SETS if os.path.isfile(os.path.join(HERE, s[1]))]
    chosen = [s for s in present if only in ("all", s[0])]
    for name, tests_name, _ in SETS:
        if only == name and not any(s[0] == name for s in present):
            check("the %s set (%s) is on disk" % (name, tests_name), False)
    if only == "all":
        check("the public instance set (tests_public.json) is on disk", any(s[0] == "public" for s in present))
        if not any(s[0] == "live" for s in present):
            note("no live set (tests.json) on this machine: only the public set is tested")
    state = {"loop_tested": False, "per_answer": []}
    loaded = {}
    for name, tests_name, ref_name in chosen:
        loaded[name] = run_set(name, tests_name, ref_name, state)
    if state["per_answer"]:
        check("F grading one code answer takes %.1f s on average (limit %d s per answer)"
              % (max(state["per_answer"]), checker.PY_TIMEOUT), max(state["per_answer"]) < checker.PY_TIMEOUT)
    if len(loaded) == 2:
        check_live_against_public(loaded["live"][1], loaded["public"][1])
    check_public_instance_guarantee()
    check_size_stops()
    n_width = int(args[args.index("--width") + 1]) if "--width" in args else WIDTH_DEFAULT
    check_width(width_seeds(n_width), table="--width" in args)
    check_reader()
    check_outlines()
    if loaded:
        name = "public" if "public" in loaded else "live"
        suite, tests, ref_dir = loaded[name]
        check_stop_kinds(tests, ref_dir)
        tests_name = dict((s[0], s[1]) for s in SETS)[name]
        check_command_line(name, tests_name, tests, ref_dir,
                           other="live-0123456789ab" if name == "public" else gen.SEED_PUBLIC)
    check_seed_handling()
    check_suite_folder_guard()

    if "--seeds" in args:
        n = int(args[args.index("--seeds") + 1])
        for seed in range(1, n + 1):
            try:
                gen.build(seed, 30000, 60000, gen.BUDGET_TOKENS, gen.NUM_CTX, log=lambda *a: None)
                check("E generator holds all its guarantees for seed %d" % seed, True)
            except (AssertionError, SystemExit, Exception) as e:          # noqa: BLE001
                check("E generator holds all its guarantees for seed %d" % seed, False, repr(e))

    failed = [n for n, ok in RESULTS if not ok]
    print("\n%d/%d passed in %.0f s; instance sets tested: %s" % (len(RESULTS) - len(failed), len(RESULTS),
                                                                 time.time() - t_start, ", ".join(loaded) or "none"))
    for n in failed:
        print("  FAILED: " + n)
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        code = main()
    finally:
        shutil.rmtree(ROOT, ignore_errors=True)
    print("selftest longctx_code " + ("OK" if code == 0 else "FAILED"))
    sys.exit(code)
