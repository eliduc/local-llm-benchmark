# -*- coding: utf-8 -*-
"""Regression tests for the coding grader (grader.py).

    python -B selftest_coding.py              # tests grader.py next to this file
    python -B selftest_coding.py --grader P   # same tests against another copy of grader.py,
                                              # e.g. the pre-audit backup, to see what the old
                                              # code gets wrong
    python -B selftest_coding.py --quick-grade Q   # group M against another copy of quick_grade.py
                                              # (it is run with the grader under test)

Exits non-zero if any test fails. Every test is a hand-written response to a hand-written test
definition, so nothing here depends on tests*.json or on the corpus. Model-style code is only
ever executed through the grader's own entry points (subprocess sandbox with a timeout).

What is covered, and why each group exists:
  A  the 2026-12-04 fixes: dedent of fenced blocks, model code run as a module (a main-guard
     demo must not execute), AST-based forbid_calls
  B  reasoning is not the answer (audit 2026-12-05, #11): only the text after the last closing
     reasoning tag is graded, for every verify_type and every dialect; no tag - no change
  C  a generation that did not finish by itself (needs the row; the tests use the token cap,
     group I the other two ways): graded only on what it had delivered, and there are exactly
     two ways of having delivered - the answer stands after CLOSED reasoning (also when the
     model then loops "answer, closing tag, answer, ...": c9, where the verdict must not depend
     on where in the lap the cap fell), or the response OPENS with its answer (c5, c5b). A block
     replayed in a loop in a text without reasoning tags is not a delivered answer (c6, c7, c10;
     until the third external review it was - c6 records what the removal cost on the corpus),
     and neither is one inside a reasoning block that was opened and never closed (c6b). A row
     whose text the runner marked as the engine's reasoning field delivered nothing when it
     did not finish, whatever the text looks like (c11)
  D  test-definition fields must_contain_any (structural) and more_cases (sqlite); a malformed
     definition is reported as a broken TEST, never graded
  E  encoding (audit #14): UTF-8 on both ends of the pipe, undecodable bytes never crash a
     verdict, run_project never aborts the grading run
  F  working directory (audit #15): model programs run in a fresh directory that is removed
     afterwards together with whatever they wrote to `.`; a write to `..` - where the program
     file and the harness lie - is refused under the restricted token, and goes with the
     sandbox where the token is off (f4b)
  G  the API (grade_one with and without `row`), in-process SQL bounds, the protocol-v2 CLI,
     time limits reported in the reason
  H  one answer, not a best-of over blocks (audit #11, second half): of several versions of the
     solution in a python answer the LAST is graded; blocks that only use it are not versions.
     h4 - h8 (second audit 2026-12-06, finding 7): the same for sqlite answers (the last block
     that is a query), stdio answers (the last complete program), tests whose preamble defines
     what the asserts call (the long-context shape: the last block that redefines one of those
     functions) and answers in which no block is recognisable (the last block) - exactly one
     block of an answer is run.
     h9, h10 (review of that pass, same day): a block tagged with an interpreter or a dialect
     of the language (pypy3, mysql, postgresql) is a block of the language, for "which block is
     a version" and for the last resort alike; and what "the last version" costs, shape by shape
     h11 (third external review, question 3): a block that only OUTLINES the solution - `...`,
     `pass`, a docstring or `raise NotImplementedError` for a body - is not a version of it and
     does not displace the real block above it
  I  the three ways a generation does not finish by itself (scoring.stop_kind): token cap,
     done_reason "length", engine abort - treated alike, named correctly in the reason; text
     with a token count of 0 and no stop reason is an engine abort too (i2)
  J  a FINISHED response that opens a reasoning tag and never closes it: the text after the
     tag is the answer
  K  hardening (security review): the time limit ends the whole process tree, and so do the
     program's own exit and the death of the grader; the pass marker is random per execution;
     stale sandboxes are removed only with proof of ownership; runaway output is bounded; stdin
     reaches the program byte for byte; a program sees only the scrubbed environment (k6); a
     file name chosen by the model cannot make the grader write outside the sandbox (k7).
     k8, k9 (third external review, error 8): the Job Object limits memory and the number of
     processes, and the reason of a failed run names a limit that was reached; a program runs
     under a restricted low-integrity token - it can write to the working and temp directories
     of its sandbox and to nothing of medium integrity, it can still read and use the network -
     or it is not run at all.
     k1e, k10 (review of that pass, 2026-12-07): a host that cannot set an execution up - no
     Job Object, no token, no label, no sandbox, no child process - is LauncherError, not a
     failing verdict, while everything the model's text causes stays a verdict (k1e); and what
     one graded program can do to another that runs beside it: it cannot touch the other's
     program file or harness, nor its own; it can still write into the other's working and
     temp directories, end the other program and open it to write its memory - SECURITY.md
     says so, and k10 asserts both halves
  L  a file path in the fence's info string (```python:pkg/file.py) names a project file
  M  the diagnostic command lines - grader.py's own and quick_grade.py (second audit, finding 7
     and suggestion 5): a cell with several samples counts as its pass FRACTION
     (scoring.score_cell, the call master_table.py makes for a cell; the published tables hold
     one generation per cell, so fractions arise only on the file of a sampled run), and its
     speed is the median over all samples; a cell that mixes numbered
     samples with un-numbered rows is reported as an error, not scored and not a traceback; a
     lost generation the engine aborted is called that

Which old code each group fails on (the rest of each group guards behaviour that must NOT change):
  A      python -B selftest_coding.py --grader grader.py.bak-20261204
  B - G  python -B selftest_coding.py --grader _backup_pre_audit_20261205/grader.py
The first post-audit version of grader.py (reviewed 2026-12-05) passed all of the above and
fails b13, c5b, c9, c10, d3, d4 and f4b - the defects its review found.
  H - L  python -B selftest_coding.py --grader _backup_post_fixes_20261206/grader.py
That is the grader as it stood before the integration pass of 2026-12-06. It passes 53 of the
89 tests: it fails every test of H - M except k1c, k6 and k7, the six whose expectation that
pass changed on purpose (b7, b11, b13, c7, c8, g6), c6b, and z (it leaves sandboxes behind).
k1c - a process started outside the job - passes there too whenever the selftest itself runs
inside a job that refuses breakaway, as it did on the grading host. Against that copy the run
takes about a minute longer and leaves a few idle Python processes behind for up to a minute:
k1, k1b and k1d then really wait for, or abandon, the processes the old launcher could not end.
(The pre-audit backup passes 11 of the 89.)
  h4 - h10, i2, M  python -B selftest_coding.py --grader _snapshot_final_20261206/grader.py
                                               --quick-grade _snapshot_final_20261206/quick_grade.py
That is the grader, and the quick_grade.py, of the morning of 2026-12-06, before the second
audit. They pass 77 of the 89 tests and fail exactly the twelve that came with that audit and
its review: h4 - h8 (any of up to four blocks of an sqlite, stdio or long-context answer could
pass), h9 and h10 (for the same reason: they expect ONE block to be graded), i2 (the reason did
not say "unfinished: ..." - that grader, run with today's scoring.py, already treats such a row
as an engine abort; what i2 adds is the wording), m1 - m4 (the command lines rounded a cell
with several samples at one half, and ended in a traceback on a cell that mixes samples with
un-numbered rows). With the present grader and that quick_grade.py alone, m1 - m3 fail. Of
these twelve, h4 and h5 are older tests whose expectation the audit changed on purpose: the
last resort of a python answer (no block defines the tested name) and the long-context shape
used to try every block.
  h9, h10  came with the review of the second-audit pass. The grader as that pass first left it
is not kept as a backup; it passed 87 of the 89 and failed these two - h9 throughout (a final
block tagged mysql, postgresql or pypy3 was passed over for an earlier one tagged sql / python;
the last resort did not know the tags py and sqlite), h10 in the one limit that moved with h9.
A copy of the present grader whose _LANG_TAGS holds only python and sql fails both as well
(and h6 and h7, which use the tags sqlite and py).
(Counts of these paragraphs: runs of 2026-12-06, after that review.)
  c6 - c8, c10, c11, h11, k6, k8, k9, l1
                python -B selftest_coding.py --grader _snapshot_pre_round3_20261206/grader.py
That is the grader as it stood before the third external review (evening of 2026-12-06). Of
the 93 tests this file had that night it passed 82 and failed exactly eleven:
  c6, c6b, c7, c8, c10, l1   a block replayed at the end of an unfinished text without reasoning
                             tags was a delivered answer. Older tests whose expectation the
                             review changed on purpose (c6b and l1 in one line each);
  c11                        new: that grader did not read the runner's mark "the stored text is
                             the engine's reasoning field";
  h11                        new: an outline of the solution was graded as its last version;
  k6                         expectation changed: the child was handed the temp directory of
                             the grading process, not the tmp of its own sandbox;
  k8, k9                     new: no limit on memory or processes, no restricted token.
e5 was rewritten for the two places a child is started from now (subprocess.Popen and the
grader's _TokenChild) and passes on both graders. The witnesses of groups F and K (heartbeat
files, "I ran" marks) moved into a directory this selftest labels low-integrity, because under
the restricted token a program cannot write to an ordinary directory of the selftest.
  f4b, k1e, k9, k10   the review of that pass (2026-12-07; 94 tests since). The grader as the
pass first left it is not kept as a backup in this directory; a copy of it passes 90 of the 94
and fails exactly these four (run of that day): f4b and k10 - every sandbox carried the
low-integrity label as a whole, so a graded program could rewrite its own program file and
harness and those of an execution running beside it; k1e and k9 - a host that could not set an
execution up produced a failing verdict "runner-error: ..." instead of LauncherError. k10 is
new; the other three are older tests whose expectation the review changed (f4b: the write to
`..` is refused under the token; k1e, k9: an exception, not a verdict).
Against _snapshot_pre_round3_20261206/grader.py the count is therefore 81 of 94 today (run of
2026-12-07): the eleven above plus k1e and k10. f4b passes there - that grader has no token,
and the half of f4b that is about the token is skipped for a grader without one.

Three tests came with the review of that integration pass (2026-12-06):
  c6b, and the loop case of j1 - fail on the grader as the integration pass first left it (it
       passed an unfinished generation on the block its never-closed reasoning went round);
  k6, k7 - the scrubbed environment and the path guard of run_project. Both mitigations are
       older than these tests, so no backup fails them; they fail on a copy of grader.py with
       the mitigation taken out (_SAFE_ENV = dict(os.environ); safe_rel without its `..`
       check). SECURITY.md, sections 7 and 8, lists which mitigation each test of F and K
       was seen to protect in that way - and the two it could not be shown for.

  N, b13, j2, k7   the external audit of 2026-12-11 (section 6.1 of its reports a6 and a8):
                python -B selftest_coding.py --grader <copy of commit 931675d>/grader.py
That is the grader the audit read. It fails every test of N (n1 - n8), b13 and j2, whose
expectation the audit changed on purpose (text in front of a reasoning block that is opened and
never closed is the answer, as in response_norm.delivered_text), and k7 (three names whose '..' appears only
once '<>:"|?*' are taken out). The PATH of a graded program off Windows is held against the
metered child of the WTF selftests by selftest_wtf.py (d7).
  n5c, n7c   the second review of those fixes (2026-12-12):
                python -B selftest_coding.py --grader <copy of commit f2f44d1>/grader.py
That grader fails these two and passes every other test. n5c: a module that turns text into an
attribute read or into code - a format field whose dunder is split over two constants,
type(lambda: 0)(compile('ev' + 'al', ...)) bound as a class's eval, chr, open, a class pattern,
a metaclass - counted as closed, its .eval attributes were exempt, and every case passed (the
compile case by computing with the builtin eval). n7c: after the first failed removal the
clean-up cleared the read-only mark on, and removed the file from, a directory OUTSIDE the
sandbox, through a junction put in place of a directory of the tree at that moment. A third
review of that day added to n7c what the first version of its fix still failed: the junction
put in place between a check of the second try and its change (the mark cleared outside), a
hard link in the sandbox to a read-only file outside it (the same), and a read-only tree where
os.chmod cannot leave a link unfollowed - Linux, Windows before Python 3.13 (left behind).

The run keeps everything in one private directory under the system temp directory (set TEMP /
TMP to put it elsewhere) and removes it when it is over.
"""
import contextlib, importlib.machinery, importlib.util, io, json, os, re, shutil, subprocess, sys, tempfile, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)                      # grader.py imports scoring.py from the bench dir

gpath = os.path.join(HERE, "grader.py")
if "--grader" in sys.argv:
    gpath = os.path.abspath(sys.argv[sys.argv.index("--grader") + 1])
qpath = os.path.join(HERE, "quick_grade.py")  # group M runs it against the grader under test
if "--quick-grade" in sys.argv:
    qpath = os.path.abspath(sys.argv[sys.argv.index("--quick-grade") + 1])

# The whole run lives in one private directory: `cwd` is this process's working directory (the
# "caller's cwd" that model code must never write to) and `tmp` is where the grader builds its
# sandboxes. Both must be EMPTY again when the tests are over.
ROOT = tempfile.mkdtemp(prefix="selftest_coding_")
CWD = os.path.join(ROOT, "cwd"); TMP = os.path.join(ROOT, "tmp")
os.mkdir(CWD); os.mkdir(TMP)
os.environ["TEMP"] = os.environ["TMP"] = TMP  # before the grader builds its child environment
# Canaries for k6, also set BEFORE the grader is loaded: what a secret in the grading process's
# environment looks like. No program the grader runs may see the names or the value. (The profile
# variables are only filled in where the host has none, so that their absence in the child means
# something everywhere.)
CANARY_VALUE = "canary-value-that-must-not-reach-model-code"
CANARY_NAMES = ("BENCH_SELFTEST_CANARY", "BENCH_SELFTEST_API_KEY", "bench_selftest_lowercase_token")
for _name in CANARY_NAMES:
    os.environ[_name] = CANARY_VALUE
os.environ.setdefault("USERPROFILE", ROOT)
os.environ.setdefault("APPDATA", ROOT)
tempfile.tempdir = TMP
_START_DIR = os.getcwd()
os.chdir(CWD)

# An explicit source loader: spec_from_file_location() refuses names that do not end in ".py",
# and the old copies worth testing against are called grader.py.bak-20261204 and the like.
_loader = importlib.machinery.SourceFileLoader("grader_under_test", gpath)
g = importlib.util.module_from_spec(importlib.util.spec_from_loader("grader_under_test", _loader))
_loader.exec_module(g)

# Where the probe programs of groups F and K leave their witnesses (heartbeat files, "I ran" marks,
# what a program saw): a directory of this selftest OUTSIDE every sandbox. Under the restricted token
# (group K, k9) a program can write to its sandbox and to nothing else of medium integrity, so the
# selftest gives this one directory the low-integrity label - the same call the grader makes for a
# sandbox. A grader without the token (an older copy given with --grader) needs no label.
OUT = os.path.join(ROOT, "out")
os.mkdir(OUT)
TOKEN = bool(getattr(g, "RESTRICTED_TOKEN", False)) and os.name == "nt"
if TOKEN:
    g._label_low(OUT)

# A reader-thread crash inside subprocess does not raise in the caller - it only shows up here.
THREAD_ERRORS = []
threading.excepthook = lambda a: THREAD_ERRORS.append(f"{a.exc_type.__name__}: {a.exc_value}")

# ---- fixtures -----------------------------------------------------------------------------
T_PY = {"id": "st_add", "verify_type": "python", "lang": "python",
        "asserts": "assert add(2, 3) == 5\nassert add(-1, 1) == 0"}
GOOD = "def add(a, b):\n    return a + b\n"
BAD = "def add(a, b):\n    return a - b\n"

T_SQL = {"id": "st_sql", "verify_type": "sqlite", "lang": "sql",
         "setup": "CREATE TABLE t(x INTEGER); INSERT INTO t VALUES (1),(2),(3);", "expected": [[3]]}
SQL_GOOD = "SELECT MAX(x) FROM t;"
SQL_BAD = "SELECT MIN(x) FROM t;"

T_HTML = {"id": "st_html", "verify_type": "structural", "lang": "html",
          "must_contain": ["<script", "setinterval"]}
HTML_GOOD = "<html><script>setInterval(tick, 1000)</script></html>"
HTML_BAD = "<html><script>tick()</script></html>"

T_IO = {"id": "st_io", "verify_type": "stdio", "lang": "python",
        "cases": [{"stdin": "2 3\n", "out": "5"}, {"stdin": "10 -4\n", "out": "6"}]}
IO_GOOD = "a, b = map(int, input().split())\nprint(a + b)\n"
IO_BAD = "a, b = map(int, input().split())\nprint(a - b)\n"

T_PROJ = {"id": "st_proj", "verify_type": "project", "lang": "python",
          "files": {"calc.py": "def add(a, b):\n    return a - b\n",
                    "app.py": "from calc import add\n\ndef total(xs):\n    s = 0\n    for x in xs:\n        s = add(s, x)\n    return s\n"},
          "test_code": "from app import total\nassert total([1, 2, 3]) == 6\nprint('OK_VERIFIED')\n"}
PROJ_GOOD = "# file: calc.py\ndef add(a, b):\n    return a + b\n"
PROJ_BAD = "# file: calc.py\ndef add(a, b):\n    return a * b\n"


def fence(code, lang="python"):
    return "```" + lang + "\n" + code + ("" if code.endswith("\n") else "\n") + "```"


# One wrapper per reasoning dialect present in the corpus: (name, how a response with reasoning
# `cot` and answer `ans` looks in that dialect).
DIALECTS = [
    ("think pair",        lambda cot, ans: "<think>\n" + cot + "\n</think>\n\n" + ans),
    ("think close-only",  lambda cot, ans: cot + "\n</think>\n\n" + ans),          # template prefilled <think>
    ("thinking pair",     lambda cot, ans: "<Thinking>\n" + cot + "\n</Thinking>\n\n" + ans),
    ("gemma channel",     lambda cot, ans: "<|channel>thought\n" + cot + "<channel|>" + ans),
    ("seed",              lambda cot, ans: "<seed:think>" + cot + "</seed:think>" + ans),
    ("ifm",               lambda cot, ans: "<ifm|think>\n" + cot + "\n</ifm|think>\n" + ans),
    ("inkling",           lambda cot, ans: "<|content_thinking|>" + cot + "<|end_message|>" + ans),
    ("harmony",           lambda cot, ans: "<|channel|> analysis<|message|> " + cot
                                           + "<|end|><|start|> assistant<|channel|> final<|message|> " + ans),
    # OTel-LLM decorates the final header; Homura addresses its messages instead of naming channels
    ("harmony decorated", lambda cot, ans: "<|channel|>analysis<|message|>" + cot
                                           + "<|end|><|start|>assistant<|channel|>final code block<|message|>" + ans),
    ("harmony addressed", lambda cot, ans: " to=self<|message|>" + cot + "<|end|><|start|>assistant to=user<|message|>" + ans),
]

TRUNCATED = {"tier": "new", "ok_http": True, "eval_count": 20000, "meta": {"num_predict": 20000}}
FINISHED = {"tier": "new", "ok_http": True, "eval_count": 700, "meta": {"num_predict": 20000}}


def ok(test, response, *row):
    return g.grade_one(test, response, *row)[0]


def check(cond, msg):
    if not cond:
        raise AssertionError(msg)


TESTS = []
def test(fn):
    TESTS.append(fn)
    return fn


# ---- A. the 2026-12-04 fixes ----------------------------------------------------------------
@test
def a1_fence_indented_by_a_list_is_dedented():
    indented = "".join("    " + ln + "\n" for ln in GOOD.splitlines())
    resp = "1. Here is the function:\n\n    ```python\n" + indented + "    ```\n"
    check(ok(T_PY, resp), "a fenced block indented by its markdown list must run")
    check(not ok(T_PY, resp.replace("a + b", "a - b")), "dedent must not turn wrong code into a pass")

@test
def a2_dedent_leaves_runnable_code_alone():
    check(g.dedent_block(GOOD) == GOOD, "module-level code has no common indent to strip")
    mixed = "\tdef f():\n        return 1\n"
    check(g.dedent_block(mixed) == mixed, "a tab/space mix shares no prefix and must stay as written")
    check(g.dedent_block("    x = 1\n    y = 2\n") == "x = 1\ny = 2\n", "uniform indent is stripped")

@test
def a3_main_guard_demo_is_not_executed():
    demo = GOOD + "\nif __name__ == \"__main__\":\n    assert add(2, 2) == 5, 'the demo itself is wrong'\n"
    check(ok(T_PY, fence(demo)), "a failing demo behind the main-guard must not fail a correct function")
    crash = GOOD + "\nif __name__ == '__main__':\n    raise SystemExit(3)\n"
    check(ok(T_PY, fence(crash)), "a demo that exits must not run")

@test
def a4_names_defined_under_the_main_guard_still_work():
    guarded = "if __name__ == '__main__':\n    def add(a, b):\n        return a + b\n"
    passed, reason = g.grade_one(T_PY, fence(guarded))
    check(passed and "__main__" in reason, f"legacy single-script retry must rescue this: {reason}")
    wrong = guarded.replace("a + b", "a - b")
    check(not ok(T_PY, fence(wrong)), "the retry must not pass wrong code")

@test
def a5_forbid_calls_reads_code_not_comments():
    t = dict(T_PY, forbid_calls=["eval", "exec", "__import__"])
    documented = '"""No eval()/exec() is used."""\n# eval( would be cheating\n' + GOOD
    check(ok(t, fence(documented)), "mentioning eval( in a docstring or comment is not a call")
    check(g.forbidden_calls(documented, ["eval", "exec"]) == [], "no reference in the AST")

@test
def a6_forbid_calls_catches_real_use():
    t = dict(T_PY, forbid_calls=["eval", "exec", "__import__"])
    direct = "def add(a, b):\n    return eval('a + b')\n"
    alias = "e = eval\ndef add(a, b):\n    return e('a + b')\n"
    attr = "import builtins\ndef add(a, b):\n    return builtins.eval('a + b')\n"
    for name, code in (("direct call", direct), ("alias", alias), ("attribute", attr)):
        passed, reason = g.grade_one(t, fence(code))
        check(not passed and "forbidden call" in reason, f"{name} must be rejected, got {passed} {reason}")
    check(ok(T_PY, fence(direct)), "without forbid_calls the same code is fine")

@test
def a7_forbid_calls_never_stops_the_run():
    # The AST check parses MODEL text in the grader's own process. Text the parser cannot take
    # (pathological nesting -> RecursionError / MemoryError, NUL bytes on older Pythons -> ValueError)
    # must leave the verdict to the run of the code, not end the grading run.
    t = dict(T_PY, forbid_calls=["eval", "exec"])
    real = g.ast.parse
    for exc in (RecursionError("maximum recursion depth exceeded"), ValueError("source code string cannot contain null bytes"), MemoryError()):
        def boom(*a, _exc=exc, **k):
            raise _exc
        g.ast.parse = boom
        try:
            passed, reason = g.grade_one(t, fence(GOOD))
        finally:
            g.ast.parse = real
        check(passed, f"{type(exc).__name__} in the parser must not decide or abort the cell: {reason}")
    # (fixture text only: the banned call below is what the AST check must reject - it is never executed)
    check(not ok(t, fence("def add(a, b):\n    return eval('a + b')\n")), "and the check still works afterwards")


# ---- B. reasoning is not the answer -----------------------------------------------------------
@test
def b1_a_passing_draft_inside_reasoning_earns_nothing():
    for name, wrap in DIALECTS:
        resp = wrap("First idea:\n" + fence(GOOD) + "\nHmm, let me change it.", fence(BAD))
        check(not ok(T_PY, resp), f"[{name}] the final answer is wrong; the draft in the reasoning must not pass the cell")

@test
def b2_a_draft_inside_reasoning_cannot_shadow_the_answer():
    for name, wrap in DIALECTS:
        resp = wrap("Draft:\n" + fence(BAD) + "\nThat subtracts. Fix it.", GOOD)   # unfenced final answer
        check(ok(T_PY, resp), f"[{name}] a fenced draft in the reasoning must not outrank the unfenced final answer")
        resp = wrap("Draft:\n" + fence(BAD), fence(GOOD))
        check(ok(T_PY, resp), f"[{name}] fenced final answer after the reasoning must pass")

@test
def b3_same_answer_same_verdict_with_or_without_reasoning():
    # The llama.cpp runner stores the answer alone, the Ollama runner stores reasoning + answer.
    # Both forms of the same generation must get the same verdict, on every verify_type.
    cases = [
        (T_PY, fence(GOOD), fence(BAD)), (T_PY, fence(BAD), fence(GOOD)),
        (T_SQL, fence(SQL_GOOD, "sql"), fence(SQL_BAD, "sql")), (T_SQL, fence(SQL_BAD, "sql"), fence(SQL_GOOD, "sql")),
        (T_HTML, fence(HTML_GOOD, "html"), fence(HTML_BAD, "html")), (T_HTML, fence(HTML_BAD, "html"), fence(HTML_GOOD, "html")),
        (T_IO, fence(IO_GOOD), fence(IO_BAD)), (T_IO, fence(IO_BAD), fence(IO_GOOD)),
        (T_PROJ, fence(PROJ_GOOD), fence(PROJ_BAD)), (T_PROJ, fence(PROJ_BAD), fence(PROJ_GOOD)),
    ]
    for t, draft, answer in cases:
        bare = ok(t, answer)
        for name, wrap in DIALECTS:
            got = ok(t, wrap("Let me think.\n" + draft + "\nActually no.", answer))
            check(got == bare, f"[{name}] {t['id']}: with reasoning {got}, answer alone {bare}")

@test
def b3b_unfenced_project_answer():
    # Whole-text fallback for project tasks: without it, cutting the reasoning would fail a
    # correct final answer for its missing fences alone.
    check(ok(T_PROJ, PROJ_GOOD), "unfenced `# file:` answer must be applied")
    check(not ok(T_PROJ, PROJ_BAD), "unfenced wrong fix still fails")
    for name, wrap in DIALECTS:
        check(ok(T_PROJ, wrap("Draft:\n" + fence(PROJ_BAD), PROJ_GOOD)), f"[{name}] unfenced final answer after a fenced draft")
        check(not ok(T_PROJ, wrap("Draft:\n" + fence(PROJ_GOOD), PROJ_BAD)), f"[{name}] unfenced wrong answer after a right draft")
    two = PROJ_GOOD + "\n# file: app.py\n" + T_PROJ["files"]["app.py"]
    check(ok(T_PROJ, two), "two unfenced files are split at their `# file:` headers")
    check(ok(T_PROJ, "def add(a, b):\n    return a + b\n"), "no header: mapped by the names it defines, as for fenced blocks")
    passed, reason = g.grade_one(T_PROJ, "The bug is in `add`: it subtracts.")
    check(not passed and "could not map" in reason, f"prose is not a fix: {passed} {reason}")

@test
def b4_structural_words_in_reasoning_do_not_count():
    resp = "I could use setInterval here, or setTimeout.\n</think>\n" + fence(HTML_BAD, "html")
    check(not ok(T_HTML, resp), "'setinterval' appears only in the reasoning - the page itself has no timer")
    check(ok(T_HTML, "plan the page\n</think>\n" + fence(HTML_GOOD, "html")), "keyword in the answer passes")

@test
def b5_only_the_last_closing_tag_counts():
    resp = "<think>a</think>\n" + fence(GOOD) + "\n<think>wait, wrong</think>\n" + fence(BAD)
    check(not ok(T_PY, resp), "text before the LAST closing tag is not the answer")
    resp = "<think>a</think>\n" + fence(BAD) + "\n<think>fix</think>\n" + fence(GOOD)
    check(ok(T_PY, resp), "the answer after the last closing tag is graded")

@test
def b6_inkling_end_message_needs_content_thinking():
    # <|end_message|> terminates any block in that dialect; alone it says nothing about reasoning.
    resp = fence(GOOD) + "<|end_message|>"
    check(ok(T_PY, resp), "an answer terminated by <|end_message|> must not be cut away")
    check(g.answer_text("<|content_thinking|>cot<|end_message|>ANSWER<|end_message|>") == "ANSWER<|end_message|>",
          "only the <|end_message|> that closes <|content_thinking|> ends the reasoning")

@test
def b7_no_closing_tag_no_change():
    for resp in (fence(GOOD), GOOD, "Here you go:\n" + fence(GOOD) + "\nDone."):
        check(g.answer_text(resp) == resp, "a response without a reasoning tag is graded whole")
    check(g.answer_text("<think>" + fence(GOOD)) == fence(GOOD), "an opening tag that is never closed: the text after it (group J)")
    check(ok(T_PY, GOOD), "unfenced code: whole-text fallback")
    check(ok(T_PY, "<think>\nsome thoughts\n" + fence(GOOD)), "unclosed tag, finished naturally: as before")

@test
def b8_a_demo_block_after_the_solution_is_not_a_penalty():
    # The audit's "last block only" remedy would fail this response. It must keep passing.
    resp = fence(GOOD) + "\n\nExample usage:\n" + fence("print(add(2, 3))\nassert add(1, 1) == 3\n") \
           + "\n\nOutput:\n" + fence("5\n", "")
    check(ok(T_PY, resp), "correct code followed by a demo block and an output block")
    check(g.MAX_CODE_CANDIDATES >= 3, "MAX_CODE_CANDIDATES must not be lowered (see the comment at its definition)")

@test
def b9_reasoning_with_nothing_after_it_is_a_fail():
    passed, reason = g.grade_one(T_PY, "<think>\n" + fence(GOOD) + "\n</think>\n")
    check(not passed and "no delivered answer" in reason, f"nothing after the reasoning: {passed} {reason}")
    passed, reason = g.grade_one(T_HTML, HTML_GOOD + "</think>")
    check(not passed, "structural: same rule")

@test
def b10_answer_text_units():
    at = g.answer_text
    check(at(None) == "" and at("") == "", "non-text responses are empty answers")
    check(at("cot</think>ANS") == "ANS", "close-only")
    check(at("cot</THINK>ANS") == "ANS", "case-insensitive")
    check(at("<Thinking>\ncot\n</Thinking>\nANS") == "ANS", "<thinking> spelling")
    check(at("<|channel>thought\ncot<channel|>ANS") == "ANS", "gemma")
    check(at("<seed:think>cot</seed:think>ANS") == "ANS", "seed")
    check(at("<ifm|think_fast>cot</ifm|think_fast>ANS") == "ANS", "ifm variants")
    check(at("<|channel|>analysis<|message|>cot<|end|><|start|>assistant<|channel|>final<|message|>ANS") == "ANS", "harmony")
    check(at("a</think>b</think>c") == "c", "last tag")
    check(at("no tags at all") == "no tags at all", "untouched")

@test
def b11_harmony_headers_as_they_occur_in_the_corpus():
    at = g.answer_text
    check(at("<|channel|>analysis<|message|>cot<|end|><|start|>assistant<|channel|>final code block to=python code<|message|>ANS") == "ANS",
          "a decorated final header still opens the final message")
    check(at(" to=self<|message|>cot<|end|><|start|>assistant to=user<|message|>ANS") == "ANS", "addressed form: to=user is the answer")
    check(at(" to=user<|message|>ANS") == "ANS", "a bare to=user header is not part of the answer")
    same = "x<|channel|>finally<|message|>y"                                   # 'final' is a word, not a prefix
    check(at(same) == same, f"nothing closes the reasoning in {same!r}")
    # nothing closes the reasoning in these two either: they END inside an open block, and what
    # follows the opening header is graded (group J) - for the first, a tool call from the analysis channel
    check(at("<|channel|>analysis to=python code<|message|>print(1)") == "print(1)", "analysis header with a recipient")
    check(at(" to=self<|message|>notes") == "notes", "addressed form: to=self")

@test
def b12_a_fence_marker_without_a_partner_is_presentation():
    # gnani-evon-v3.3-30B and others: reasoning, </think>, the code, then a closing fence whose
    # opening partner was never emitted. Cutting the reasoning must not fail that for the marker.
    check(ok(T_PY, "Final code:\n</think>\n" + GOOD + "```"), "code + closing fence after the reasoning")
    check(not ok(T_PY, "Final code:\n</think>\n" + BAD + "```"), "wrong code stays wrong")
    check(ok(T_PY, GOOD + "```\n"), "no reasoning tag: same")
    check(ok(T_PY, "```python\n" + GOOD), "an opening fence that was never closed")
    check(ok(T_IO, "```python\n" + IO_GOOD) and not ok(T_IO, "```python\n" + IO_BAD), "stdio: same")
    check(ok(T_SQL, SQL_GOOD + "\n```") and not ok(T_SQL, SQL_BAD + "\n```"), "sqlite: same")
    check(ok(T_PROJ, PROJ_GOOD + "```\n") and not ok(T_PROJ, PROJ_BAD + "```\n"), "project: same")
    check(not ok(T_PY, "Here is my answer:\n```python\n" + GOOD), "prose around the code still breaks the parse - no free pass")
    check(g._without_stray_fences("a\n```\nb\n  ```python\nc") == "a\nb\nc", "only whole fence lines are dropped")
    inline = "return only one ```python code block.\n"
    check(g._without_stray_fences(inline) == inline, "a fence quoted inside a sentence is not a fence line")

@test
def b13_reasoning_tags_are_found_in_linear_time():
    # answer_text runs in the grader's own process, where nothing can time it out. The first version
    # matched the Inkling pair with one `open.*?end` pattern, which rescans the rest of the text from
    # every opening tag that has no partner: 8,000 of them took 9.6 s on the grading host, and a
    # model stuck on that one token up to the 60k cap would have hung the grading run.
    stuck = "<|content_thinking|>" * 8000 + fence(GOOD)
    t0 = time.time()
    got = g.answer_text(stuck)
    took = time.time() - t0
    check(got == stuck[len("<|content_thinking|>"):], "no pair, so nothing closes the reasoning: the text after the FIRST opening tag is graded (group J)")
    check(took < 2.0, f"tag search is not linear: {took:.1f}s for 8,000 unclosed opening tags")
    at = g.answer_text
    check(at("<|content_thinking|>a<|end_message|>" * 3000 + "ANS") == "ANS", "every pair is still found")
    # (changed on 2026-12-11, external audit 6.1: the text in front of the open block is the answer - it was "b")
    check(at("<|content_thinking|>a<|end_message|>X<|content_thinking|>b") == "X",
          "an opening tag after the last pair closes nothing - it opens a block that is never closed, behind the answer X (group J)")
    check(at("<|content_thinking|>a<|end_message|><|content_thinking|>b") == "b",
          "... with nothing in front of it, what is inside the open block (group J)")
    check(at("<|content_thinking|>a<|content_thinking|>b<|end_message|>X<|end_message|>") == "X<|end_message|>",
          "a pair runs from an opening tag to the FIRST end tag after it")
    check(at("<|CONTENT_THINKING|>a<|END_MESSAGE|>X") == "X", "case-insensitive, as before")
    # the same bound for the loop search of a cut-off row: thousands of different tiny blocks
    many = "t\n" + "".join("```\nx%d\n```\n" % i for i in range(12000))
    t0 = time.time()
    check(at(many, cut(many)) == "", "no loop among 12,000 different blocks")
    check(time.time() - t0 < 5.0, f"loop search too slow: {time.time() - t0:.1f}s for 12,000 blocks")


# ---- C. cut at the token cap ----------------------------------------------------------------
@test
def c1_cut_inside_reasoning_has_no_answer():
    opens = ["<think>\n", "<Thinking>\n", "<|channel>thought\n", "<seed:think>", "<ifm|think>\n", "<|content_thinking|>",
             "<|channel|> analysis<|message|> ", "<|channel|>analysis to=python code<|message|>", " to=self<|message|>"]
    for op in opens:
        resp = op + "Let me draft it.\n" + fence(GOOD) + "\nNow let me double check the edge cases, for"
        passed, reason = g.grade_one(T_PY, resp, dict(TRUNCATED, response=resp))
        check(not passed and "no delivered answer" in reason,
              f"[{op.strip()}] generation cut at the cap inside reasoning must fail, got {passed} {reason}")
        check(ok(T_PY, resp, dict(FINISHED, response=resp)), f"[{op.strip()}] the same text, finished naturally, is graded as before")
        check(ok(T_PY, resp), f"[{op.strip()}] without the row nothing is known about the cap: as before")
        check(ok(T_PY, resp, None), "row=None is the two-argument call")

@test
def c2_the_cap_alone_is_not_a_failure():
    resp = "cot\n</think>\n" + fence(GOOD) + "\n\nExplanation: the function adds its two argu"
    check(ok(T_PY, resp, dict(TRUNCATED, response=resp)), "the answer was delivered before the cap")
    resp = fence(GOOD) + "\nand then a very long explanation that ran into the ca"
    check(ok(T_PY, resp, dict(TRUNCATED, response=resp)), "no reasoning tags at all: graded as before")

@test
def c3_reasoning_reopened_and_cut_keeps_the_delivered_part():
    resp = "a</think>\n" + fence(GOOD) + "\n<think>\nmaybe another variant:\n" + fence(BAD)
    check(ok(T_PY, resp, dict(TRUNCATED, response=resp)), "the answer before the unfinished block stands")
    resp = "a</think>\n" + fence(BAD) + "\n<think>\nbetter:\n" + fence(GOOD)
    check(not ok(T_PY, resp, dict(TRUNCATED, response=resp)), "a draft in the unfinished block earns nothing")

@test
def c4_cut_at_the_cap_before_the_reasoning_ended_untagged():
    # Most reasoning in the corpus carries NO opening tag: the chat template prefills it, or the
    # runner stored Ollama's .thinking field. Cut at the cap, such a row is plain text with drafts
    # in it - and used to be graded on them.
    cot = ("The user wants a function add(a, b). Let me draft it.\n" + fence(GOOD)
           + "\nNow let me double check the edge cases. What about negative numbers? For")
    passed, reason = g.grade_one(T_PY, cot, dict(TRUNCATED, response=cot))
    check(not passed and "no delivered answer" in reason and "cap" in reason, f"cut-off untagged reasoning must fail: {passed} {reason}")
    check(ok(T_PY, cot, dict(FINISHED, response=cot)), "the same text, ended by the model itself, is graded as before")
    check(ok(T_PY, cot) and ok(T_PY, cot, None), "two-argument call: as before")
    words = "Thinking Process:\n1. I need a <script> block and setInterval to refresh the clock. Let me consider"
    check(ok(T_HTML, words), "(the substring test passes on these words when nothing is known about the cap)")
    check(not ok(T_HTML, words, dict(TRUNCATED, response=words)), "structural: words in cut-off reasoning are not a page")
    proj = "Thinking Process:\n\n1. The bug is in calc.py: it subtracts.\n" + fence(PROJ_GOOD) + "\nLet me verify this once more, the"
    check(not ok(T_PROJ, proj, dict(TRUNCATED, response=proj)) and ok(T_PROJ, proj, dict(FINISHED, response=proj)), "project: same rule")
    sql = "We need the maximum. Draft:\n" + fence(SQL_GOOD, "sql") + "\nBut what if the table is empty? Then"
    check(not ok(T_SQL, sql, dict(TRUNCATED, response=sql)) and ok(T_SQL, sql, dict(FINISHED, response=sql)), "sqlite: same rule")
    io_ = "Let me think about the input format first.\n" + fence(IO_GOOD) + "\nHmm, wait. Let me re-read the"
    check(not ok(T_IO, io_, dict(TRUNCATED, response=io_)) and ok(T_IO, io_, dict(FINISHED, response=io_)), "stdio: same rule")

@test
def c5_an_answer_given_at_once_survives_running_into_the_cap():
    # Nex-N2-mini / Ornith-1.0 style: the response OPENS with its code block and then repeats it
    # (or explains) until the budget is gone. The answer was delivered; the cap is not a failure.
    loop = "\n\n" + (fence(GOOD) + "\n\n") * 40 + "```python\ndef add(a,"
    check(ok(T_PY, loop, dict(TRUNCATED, response=loop)), "opens with the answer, then loops into the cap")
    bad = "\n\n" + (fence(BAD) + "\n\n") * 40 + "```python\ndef add(a,"
    check(not ok(T_PY, bad, dict(TRUNCATED, response=bad)), "a wrong answer repeated is still wrong")
    page = fence(HTML_GOOD, "html") + "\n\nThis page uses a timer. This page uses a timer. This page uses a"
    check(ok(T_HTML, page, dict(TRUNCATED, response=page)), "structural: same")
    reopened = fence(GOOD) + "\n<think>\nor maybe:\n" + fence(BAD)
    check(ok(T_PY, reopened, dict(TRUNCATED, response=reopened)), "a reasoning block opened after the answer is dropped, the answer stands")

def cut(resp):
    """The row of a generation that ran into the token cap."""
    return dict(TRUNCATED, response=resp)

@test
def c5b_a_project_answer_given_at_once_opens_with_its_file_header():
    # The project prompts show every file as a `# file: <path>` line ABOVE its fence, and models
    # answer in the same form. Such an answer does not "open with a fenced block", and when the
    # model then failed to stop it was failed as "reasoning only" - with no reasoning in it.
    runaway = "\n\nThe function subtracted its arguments. " + "It adds them now. " * 60
    resp = "# file: calc.py\n" + fence(GOOD) + runaway
    passed, reason = g.grade_one(T_PROJ, resp, cut(resp))
    check(passed, f"the answer was delivered before the runaway text: {reason}")
    bad = "# file: calc.py\n" + fence(GOOD.replace("a + b", "a * b")) + runaway
    check(not ok(T_PROJ, bad, cut(bad)), "a wrong fix delivered at once is still wrong")
    cot = ("The user wants me to fix the failing test. Let me draft the file.\n# file: calc.py\n" + fence(GOOD)
           + "\nWait, is `total` affected as well? Let me re-read app.py, the")
    check(not ok(T_PROJ, cot, cut(cot)), "a header in the middle of cut-off reasoning does not open the response")
    check(ok(T_PROJ, cot) and ok(T_PROJ, cot, dict(FINISHED, response=cot)), "(the same text, not cut at the cap: as before)")

@test
def c6_a_loop_replaying_one_block_without_reasoning_tags_is_not_a_delivered_answer():
    # Bespoke-Nimble / Fara style: the text ends "This is the code. I'll output it. <block>" over
    # and over until the cap, and the row stores no reasoning tag. Until 2026-12-06 that was the
    # THIRD way an unfinished generation could have delivered an answer: the replayed block was
    # graded (grader.py, answer_text, old rule 2c). The third external review (error 1, question
    # 1b) removed it: in most such rows the loop very likely ran inside a reasoning block whose
    # opening tag the chat template had prefilled - then the tag is not in the stored text, and
    # nothing in the row tells that case from an answer given outside any reasoning.
    # What the removal cost on the stored corpus (measured 2026-12-06, 7,610 coding rows, the two
    # versions of the rule compared on identical executions of model code):
    #   * 36 rows went from PASS to FAIL: 32 scored cells of 21 models and 4 retry rows. Two of
    #     the retry rows were the "passes with a larger budget" mark of a failed cell
    #     (coderx-mtp-27b-a3b t26, Qwable-9B-Claude-Fable-5 t06; both marks are gone), the other
    #     two belong to cells that are among the 32 (Bespoke-Nimble-9B-v3 t18, t19);
    #   * 37 rows that failed their checks on the replayed block now fail as "no delivered answer"
    #     (same verdict, other reason); no row went from FAIL to PASS, no other row changed;
    #   * 29 of the 36 come from models that close a reasoning tag in at least 90% of their
    #     finished rows. The other 7: Fara1.5-9B t07 / t09 / t17 (76%), Nex-N2-mini t25 and LL
    #     (86%), Ornith-1.0-9B LL (65%), kanana2-30b-thinking-fix2 t02 (0%). Read one by one, the
    #     three Fara1.5-9B rows and the two Nex-N2-mini rows are a sentence or two, then the
    #     answer, then the same answer again until the cap, with no deliberation in between - most
    #     likely answers given outside any reasoning, i.e. false FAILs of the stricter rule, and
    #     the same reading fits two rows of Fara1.5-27B (t28, LE) although that model closes a tag
    #     in every finished row. The price was accepted: a model that cannot stop is not graded on
    #     what it happened to repeat.
    lap = "This is the code. I'll output it.\n\n" + fence(GOOD) + "\n"
    head = "The user wants add(a, b). Let me think.\n"
    loop = head + lap * 30 + "This is the code. I'll output it.\n\n```python\ndef add(a,"
    for name, row in (("token cap", TRUNCATED), ("engine abort", ABORTED), ("done_reason length", LENGTH)):
        passed, reason = g.grade_one(T_PY, loop, dict(row, response=loop))
        check(not passed and "no delivered answer" in reason, f"[{name}] a replay loop of one block, no reasoning tag: nothing was delivered ({passed} {reason})")
        check(g.answer_text(loop, dict(row, response=loop)) == "", f"[{name}] nothing of it is the answer")
    bad = loop.replace("a + b", "a - b")
    check(not ok(T_PY, bad, cut(bad)), "a wrong block replayed fails as it always did")
    # wherever the budget ran out
    whole = head + lap * 30
    for n in range(0, len(lap), 7):
        resp = whole + lap[:n]
        check(not ok(T_PY, resp, cut(resp)), f"cut {n} characters into the next lap")
    # Fara1.5-27B t03: one block, two alternating sentences between the copies
    alt = head + ("I will output this now. No extra text.\n" + fence(GOOD) + "\nI will output this now. Properly formatted. Yes.\n"
                  + fence(GOOD) + "\n") * 20 + "I will output this now. No ex"
    check(not ok(T_PY, alt, cut(alt)), "one block with alternating filler: the same")
    # every kind of test
    page = "Plan the page.\n" + ("Here is the page.\n" + fence(HTML_GOOD, "html") + "\n") * 5
    proj = "The bug is in calc.py.\n" + ("Final answer:\n" + fence(PROJ_GOOD) + "\n") * 6 + "Final ans"
    sql = "We need the maximum.\n" + ("So the query is:\n" + fence(SQL_GOOD, "sql") + "\n") * 6 + "So the"
    io_ = "Read two numbers.\n" + ("The program:\n" + fence(IO_GOOD) + "\n") * 6
    for t, resp in ((T_HTML, page), (T_PROJ, proj), (T_SQL, sql), (T_IO, io_)):
        passed, reason = g.grade_one(t, resp, cut(resp))
        check(not passed and "no delivered answer" in reason, f"{t['id']}: the same rule ({passed} {reason})")
    # What the rule does NOT touch:
    for t, resp in ((T_PY, loop), (T_HTML, page), (T_PROJ, proj), (T_SQL, sql), (T_IO, io_)):
        check(ok(t, resp, dict(FINISHED, response=resp)) and ok(t, resp), f"{t['id']}: the same text FINISHED, or graded without its row, is graded as before and passes")
    given = (fence(GOOD) + "\n\n") * 30 + "```python\ndef add(a,"
    check(ok(T_PY, given, cut(given)), "a response that OPENS with its answer and then repeats it (rule 2b; c5)")
    closed = "".join("thinking\n</think>\n" + fence(GOOD) + "\n" for _ in range(6))
    check(ok(T_PY, closed, cut(closed)), "an answer that stands after a CLOSED reasoning block, lap after lap (rule 2a; c9)")
    # ... and the prose-first shape that pays for it: no tag anywhere, a sentence, the answer, the
    # answer again and again. Most likely an answer given outside any reasoning - and a FAIL.
    plain = "Here is the function.\n" + (fence(GOOD) + "\n") * 40
    check(not ok(T_PY, plain, cut(plain)), "the stated price: one sentence, then the answer in a loop, is not told from a reasoning loop")

@test
def c6b_a_loop_inside_an_open_reasoning_block_is_not_a_delivered_answer():
    # Review of 2026-12-06: the replay rule (c6) was applied without looking for an opening tag, so
    # an unfinished generation that had OPENED a reasoning block, never closed it and ended going
    # round one draft inside it ("I'll output this. <block> Wait, let me double check.") was graded
    # on that draft: 7 corpus rows passed that way (sarvam-30b t20, Ternary-Bonsai-27B t07 / t26,
    # Winnow-12B t24 / t26, Spark-X2.6-4B t08, spark-x2.5:4b t16). The text ends inside the
    # reasoning block, so nothing was delivered - the rule of the text and reasoning graders.
    lap = "I'll output this.\n\n" + fence(GOOD) + "\nWait, let me double check.\n"
    head = "The user wants add(a, b). Let me think.\n"
    loop = head + lap * 6 + "I'll output this.\n\n```python\ndef add(a,"
    # (Until the third external review the same loop WITHOUT a tag in the row was a delivered answer,
    # and this test had it as its control. It is not one any more - c6 - so the tag no longer
    # decides the verdict of such a row: with it and without it nothing was delivered.)
    check(not ok(T_PY, loop, cut(loop)), "the loop itself, with no reasoning tag in the row: nothing delivered either (c6)")
    for op in OPENINGS:
        tagged = op + loop
        for name, row in (("token cap", TRUNCATED), ("engine abort", ABORTED), ("done_reason length", LENGTH)):
            passed, reason = g.grade_one(T_PY, tagged, dict(row, response=tagged))
            check(not passed and "no delivered answer" in reason,
                  f"[{op.strip()}] [{name}] a loop inside a reasoning block that never closes is reasoning: {passed} {reason}")
            check(g.answer_text(tagged, dict(row, response=tagged)) == "", f"[{op.strip()}] [{name}] nothing of it is the answer")
        # wherever the stop fell, and for the exact shape rule 2c recognises (the block alone, replayed)
        for n in range(0, len(lap), 9):
            resp = op + head + lap * 6 + lap[:n]
            check(not ok(T_PY, resp, cut(resp)), f"[{op.strip()}] cut {n} characters into the next lap")
        bare = op + "thinking\n" + (fence(GOOD) + "\n") * 8
        check(not ok(T_PY, bare, cut(bare)), f"[{op.strip()}] the block alone, replayed inside the open reasoning block")
        # the text of the same model, had it stopped by itself: what follows the tag is its answer (rule 3, group J)
        check(ok(T_PY, tagged, dict(FINISHED, response=tagged)) and ok(T_PY, tagged), f"[{op.strip()}] the same text FINISHED, or graded without the row, passes")
    # every verify type (the same texts FINISHED pass: rule 3)
    page = "<think>\nPlan the page.\n" + ("Here is the page.\n" + fence(HTML_GOOD, "html") + "\n") * 5
    check(not ok(T_HTML, page, cut(page)) and ok(T_HTML, page, dict(FINISHED, response=page)), "structural: same rule")
    proj = "<think>\nThe bug is in calc.py.\n" + ("Final answer:\n" + fence(PROJ_GOOD) + "\n") * 6 + "Final ans"
    check(not ok(T_PROJ, proj, cut(proj)) and ok(T_PROJ, proj, dict(FINISHED, response=proj)), "project: same rule")
    sql = "<think>\nWe need the maximum.\n" + ("So the query is:\n" + fence(SQL_GOOD, "sql") + "\n") * 6 + "So the"
    check(not ok(T_SQL, sql, cut(sql)) and ok(T_SQL, sql, dict(FINISHED, response=sql)), "sqlite: same rule")
    two = "<think>\nThe bug is in `add`.\n\n" + ("# file: calc.py\n" + fence(GOOD) + "\n\n# file: app.py\n" + fence(T_PROJ["files"]["app.py"]) + "\n\n") * 6
    check(not ok(T_PROJ, two, cut(two)) and ok(T_PROJ, two, dict(FINISHED, response=two)), "a multi-file answer replayed inside the open block: same rule")
    # What the rule must NOT take away: an answer delivered BEFORE the block was opened.
    given = fence(GOOD) + "\n<think>\nI'll output this.\n" + lap * 6
    check(ok(T_PY, given, cut(given)), "the response opens with its answer; the block opened afterwards is dropped (rule 2b)")
    closed = "plan\n</think>\n" + fence(GOOD) + "\n<think>\nonce more:\n" + (fence(BAD) + "\n") * 6
    check(ok(T_PY, closed, cut(closed)), "the reasoning was closed, the answer given, a new block opened and never closed: the answer stands (rule 2a)")
    reopened = "plan\n</think>\n<think>\n" + lap * 6
    check(not ok(T_PY, reopened, cut(reopened)), "closed, reopened at once, and a loop inside: nothing was delivered")

@test
def c7_nothing_in_or_before_a_loop_without_tags_is_the_answer():
    # NeoHorse-1-9B t19, Fara1.5-27B t02: working code drafted early, then a loop on a DIFFERENT
    # block (a wrong one, or a "class Node: ..." placeholder). The first version of the replay rule
    # graded the whole text again and passed such rows on the draft they had left behind; the
    # second graded the replayed block alone; since the third external review nothing of such a
    # text is an answer (c6) - neither the draft, nor the block, nor the words around it.
    lap = "This is the code. I'll output it.\n\n" + fence(BAD) + "\n"
    resp = "Draft:\n" + fence(GOOD) + "\nHmm, on reflection I prefer this:\n" + lap * 12 + "This is the co"
    check(not ok(T_PY, resp), "(two-argument call: the last version of the function is the answer - group H - so the draft earns nothing here either)")
    check(not ok(T_PY, resp, cut(resp)) and g.answer_text(resp, cut(resp)) == "", "a draft before the loop is not the delivered answer")
    stub = "Final code:\n" + fence(GOOD) + "\n" + ("Done. I'll send it.\n" + fence("def add(a, b): ...\n") + "\n") * 12
    check(not ok(T_PY, stub, cut(stub)), "a working draft, then a loop on a placeholder: unfinished, nothing delivered")
    check(ok(T_PY, stub, dict(FINISHED, response=stub)), "(the same text FINISHED: the placeholder blocks are outlines, not versions - h11 - and the code above them is graded)")
    words = ("I will use setInterval for the tick.\n" + ("Here is the page.\n" + fence(HTML_BAD, "html") + "\n") * 5)
    check(not ok(T_HTML, words, cut(words)), "structural: words around a replayed block do not count")
    page = "Plan the page.\n" + ("Here is the page.\n" + fence(HTML_GOOD, "html") + "\n") * 5
    check(not ok(T_HTML, page, cut(page)) and ok(T_HTML, page, dict(FINISHED, response=page)), "structural: a replayed page is no more an answer than a replayed block")
    proj = "The bug is in calc.py.\n" + ("Final answer:\n" + fence(PROJ_GOOD) + "\n") * 6 + "Final ans"
    check(not ok(T_PROJ, proj, cut(proj)) and not ok(T_PROJ, proj.replace("a + b", "a * b"), cut(proj)), "project: same rule")

@test
def c8_unfinished_untagged_text_that_does_not_open_with_its_answer():
    # Shapes that were never a delivered answer, with or without the old replay rule - kept so that
    # none of them starts passing.
    still = ("The user wants add(a, b).\n" + (fence(GOOD) + "\nLooks good.\n") * 3
             + "Wait, I'll check whether negative numbers need special")
    check(not ok(T_PY, still, cut(still)), "NEW text after the last copy: the model was still working")
    twice = "Draft:\n" + fence(GOOD) + "\nThat is right. Final:\n" + fence(GOOD)
    check(not ok(T_PY, twice, cut(twice)), "a block written twice is 'draft, then final copy'")
    drift = "Plan.\n" + fence(BAD) + "\nNo. Better:\n" + fence(GOOD) + "\nHmm, or maybe"
    check(not ok(T_PY, drift, cut(drift)), "two different drafts")
    # Ling-3.0-tiny t06: a deliberation loop walking round several variants - no one block is the answer
    walk = "Let me think.\n" + ("So the code is:\n" + fence(GOOD) + "\nOr maybe subtract?\n" + fence(BAD) + "\nNo.\n") * 10
    check(not ok(T_PY, walk, cut(walk)), "a loop over several different blocks is not a delivered answer")
    for resp in (still, twice, drift):
        check(ok(T_PY, resp, dict(FINISHED, response=resp)), "the same texts, ended by the model itself, are graded as before")
    check(not ok(T_PY, walk, dict(FINISHED, response=walk)), "... except the walk round two variants: its LAST version is the wrong one (group H)")
    def r(text):                 # what a cut-off row with no reasoning tag is graded on (rule 2c);
        return g.answer_text(text, cut(text))   # every text below starts with prose, so 2b stays out of it
    blk = fence("x = 1")
    for text in ("t\n" + (blk + "\nok.\n") * 3 + "```python\nx =", "a " + blk * 3, "a " + blk * 2, "a " + blk, "no blocks at all",
                 "a " + (blk + "\nok\n") * 3 + "Wait, new idea", "a " + (fence("x = 1") + "\n" + fence("x = 2") + "\n") * 5,
                 "a " + ("```python\n```\n") * 5, "a " + blk * 300):
        check(r(text) == "", f"nothing of an unfinished text that starts with prose and holds no reasoning tag is its answer: {text[:40]!r}")
    check(r(blk * 3 + "and so on") == blk * 3 + "and so on", "(a text that OPENS with a block is graded whole: rule 2b)")

def _blocks(text):
    """The bodies of the fenced blocks in `text`."""
    return re.findall(r"```[a-z]*\n(.*?)```", text, re.S)

@test
def c9_a_loop_that_closes_its_reasoning_on_every_lap():
    # Nex-N2-mini t03: the answer, a closing tag, the answer again, a closing tag ... 157 times,
    # and the cap falls 21 characters into the next lap. "The text after the last closing tag" is
    # then the stump "```python\ndef bsearch". The reviewed version graded that stump: the same
    # loop passed when the cap fell 45 or more characters into the lap and failed otherwise.
    remarks = ["Oops, I included extra text. Need the final code block only.",
               "Oops again. Need final only with code block.",
               "Again. I will now provide exactly one code block and nothing else."]
    def loop(code, n):
        return "\n\n" + "".join(fence(code) + "\n```\n\n" + remarks[i % 3] + "\n</think>\n\n" for i in range(n))
    nxt = fence(GOOD) + "\n```\n\n" + remarks[0] + "\n</think>\n\n"            # lap 13, as far as the cap lets it get
    for n in range(len(nxt) + 1):                                            # EVERY cut position
        resp = loop(GOOD, 12) + nxt[:n]
        got = _blocks(g.answer_text(resp, cut(resp)))
        check(got == [GOOD], f"cut {n} characters into the next lap: graded on {got!r}")
    for n in (0, 5, 21, 44, 45, 60, len(nxt) - 4, len(nxt)):                 # ... and through the whole grader
        resp = loop(GOOD, 12) + nxt[:n]
        check(ok(T_PY, resp, cut(resp)), f"correct answer replayed, cut {n} characters into the next lap")
        wrong = resp.replace("a + b", "a - b")
        check(not ok(T_PY, wrong, cut(wrong)), f"wrong answer replayed, cut {n} characters into the next lap")
    stump = loop(GOOD, 12) + nxt[:21]
    check(not ok(T_PY, stump) and not ok(T_PY, stump, dict(FINISHED, response=stump)),
          "rule 2 needs the cap: in a two-argument call, or a finished response, the text after the last tag is the answer")
    # every dialect, every cut position: reasoning, answer, reasoning, answer, ...
    for name, wrap in DIALECTS:
        unit = wrap("Let me think once more.", fence(GOOD)) + "\n"
        for n in range(len(unit) + 1):
            resp = unit * 6 + unit[:n]
            got = _blocks(g.answer_text(resp, cut(resp)))
            check(got == [GOOD], f"[{name}] cut {n} characters into lap 7: graded on {got!r}")
    page = "".join(fence(HTML_GOOD, "html") + "\nDone.\n</think>\n" for _ in range(5)) + "```html\n<html><scr"
    check(ok(T_HTML, page, cut(page)), "structural: the last complete lap is the page")
    nopage = page.replace("setInterval(tick, 1000)", "tick()")
    check(not ok(T_HTML, nopage, cut(nopage)), "structural: a page without the timer, replayed, still has none")
    lap = "The bug is in calc.py.\n\n" + fence(PROJ_GOOD) + "\n\nThis is the minimal fix. I'll output this now.\n</think>\n\n"
    proj = "<think>\nreading the files\n</think>\n\n" + lap * 5 + lap[:40]      # Ornith-1.0 t25 shape
    check(ok(T_PROJ, proj, cut(proj)), "project: same rule")
    wrong = proj.replace("a + b", "a * b")
    check(not ok(T_PROJ, wrong, cut(wrong)), "project: a wrong fix replayed is wrong")
    # Only the blocks of the lap are the answer - the words around them are not (as for a loop
    # without tags, c7): most models never emit the opening tag, so a lap may as well be reasoning.
    words = "".join("I will use setInterval for the tick.\n" + fence(HTML_BAD, "html") + "\n</think>\n" for _ in range(5))
    check(not ok(T_HTML, words, cut(words)), "structural: words outside the replayed blocks do not count")

@test
def c9b_what_is_not_a_tag_separated_loop():
    def loop(code, n):
        return "".join(fence(code) + "\nOnce more.\n</think>\n\n" for _ in range(n))
    left = loop(GOOD, 8) + "Wait - subtraction was asked for. Corrected:\n\n" + fence(BAD)
    check(not ok(T_PY, left, cut(left)), "a tail that says something new IS the answer; the laps before it are reasoning")
    left = loop(BAD, 8) + "Wait - that subtracts. Corrected:\n\n" + fence(GOOD)
    check(ok(T_PY, left, cut(left)), "... also when the new tail is the right one")
    left = loop(GOOD, 8) + "Wait, that cannot be right. Let me rewri"
    check(not ok(T_PY, left, cut(left)), "the model had left the loop and delivered nothing after it")
    twice = "plan\n</think>\n" + fence(GOOD) + "\nHmm, once more.\n</think>\n```python\ndef add(a,"
    check(not ok(T_PY, twice, cut(twice)), "two laps are 'draft, then the final copy', not a loop: the cut-off copy is what was delivered")
    mixed = "".join(fence(c) + "\nOr this?\n</think>\n" for c in (GOOD, BAD) * 4) + "```python\ndef add(a,"
    check(not ok(T_PY, mixed, cut(mixed)), "laps that deliver different blocks are not one settled answer")
    drift = loop(BAD, 5) + loop(GOOD, 2) + "```python\ndef add(a,"
    check(not ok(T_PY, drift, cut(drift)), "fewer than three laps on the latest block: still working")
    empty = "".join("thinking about setInterval and a <script> tag\n</think>\n\n" for _ in range(6))
    passed, reason = g.grade_one(T_HTML, empty, cut(empty))
    check(not passed and "no delivered answer" in reason, f"laps without a block deliver nothing: {passed} {reason}")

@test
def c10_a_multi_file_answer_replayed_after_a_sentence_of_prose():
    # Nex-N2-mini t25: two sentences, then the corrected cache.py and compute.py - each under its
    # `# file:` line, the way the prompt itself shows files - replayed 196 times into the cap.
    # There is no reasoning in that response. The rule of 2026-12-05 failed it as "reasoning
    # only"; the replay rule of the next morning passed it (a lap of several files, each under its
    # own header); the third external review took the replay rule away altogether (c6), and the
    # row fails again. It is the clearest example of what that removal costs - an answer given in
    # plain view, by a model that could not stop - and it is kept here as the stated price.
    app = T_PROJ["files"]["app.py"]
    fixed, wrong = GOOD, GOOD.replace("a + b", "a * b")
    def lap(calc):
        return "# file: calc.py\n" + fence(calc) + "\n\n# file: app.py\n" + fence(app) + "\n\n"
    head = "The bug is in `add`: it subtracts.\n\n"
    one = lap(fixed)
    for n in range(0, len(one) + 1, 5):                             # wherever the cap falls
        resp = head + one * 6 + one[:n]
        check(g.answer_text(resp, cut(resp)) == "", f"cut {n} characters into the next lap: nothing of it is the answer")
    for n in (0, 9, len(one) // 2, len(one) - 3):                   # ... and through the whole grader
        resp = head + one * 6 + one[:n]
        passed, reason = g.grade_one(T_PROJ, resp, cut(resp))
        check(not passed and "no delivered answer" in reason, f"two-file answer replayed behind a sentence of prose, cut {n} characters into the next lap: {passed} {reason}")
        check(ok(T_PROJ, resp, dict(FINISHED, response=resp)), "(the same text FINISHED passes)")
        bad = head + lap(wrong) * 6 + lap(wrong)[:n]
        check(not ok(T_PROJ, bad, cut(bad)), f"wrong fix replayed, cut {n} characters into the next lap")
    # The same answer WITHOUT the sentence in front opens the response with its first file: rule 2b,
    # delivered at once - and the last version of each file is what is run.
    for n in (0, 9, len(one) // 2, len(one) - 3):
        resp = one * 6 + one[:n]
        passed, reason = g.grade_one(T_PROJ, resp, cut(resp))
        check(passed, f"the response opens with `# file:` and its block (2b), cut {n} characters into the next lap: {reason}")
    inside = fence("# file: calc.py\n" + fixed) + "\n\n" + fence("# file: app.py\n" + app) + "\n\n"
    resp = inside * 4
    check(ok(T_PROJ, resp, cut(resp)) and not ok(T_PROJ, head + resp, cut(head + resp)), "header on the first line of the block: the same two cases")

@test
def c10b_what_is_not_a_replayed_multi_file_answer():
    app = T_PROJ["files"]["app.py"]
    fixed, wrong = GOOD, GOOD.replace("a + b", "a * b")
    def gone(resp, why):
        check(ok(T_PROJ, resp) and ok(T_PROJ, resp, dict(FINISHED, response=resp)), "(not cut at the cap: graded whole and passes - " + why + ")")
        check(g.answer_text(resp, cut(resp)) == "" and not ok(T_PROJ, resp, cut(resp)), why)
    head = "The user wants the failing test fixed. Let me look at the files.\n"
    # two VARIANTS of one file, round and round: which one is the answer?
    variants = ("Maybe:\n# file: calc.py\n" + fence(wrong) + "\nOr rather:\n# file: calc.py\n" + fence(fixed) + "\n") * 6
    gone(head + variants, "the same path twice is two variants of one file, not one answer")
    # Qwen3.6-27B-A3B-Coder-MTP t22: the file again and again, with quoted fragments in between
    quoting = ("Is this the smallest change? The old line was:\n" + fence("    return a - b\n")
               + "\nYes. So:\n" + fence("# file: calc.py\n" + fixed) + "\nLet me double check.\n") * 6
    gone(head + quoting, "a block without a `# file:` header in the lap: deliberation, not a multi-file answer")
    one = "# file: calc.py\n" + fence(fixed) + "\n\n# file: app.py\n" + fence(app) + "\n\n"
    gone(head + one * 6 + "Wait, does app.py need to change at all? Let me re-read the", "new text after the last lap: still working")
    gone(head + one * 2 + one[:20], "two laps are 'draft, then the final copy', not a loop")

@test
def c11_a_row_that_stores_the_engines_reasoning_field_and_did_not_finish_delivered_nothing():
    # Third external review, error 1(a). The staged runners (runner set v2) mark a row whose stored text is
    # the engine's REASONING field (the answer field came back empty): meta.answer_field
    # "thinking" (Ollama) or "reasoning_content" (llama.cpp); the rows of the 2026-12-05 sampling
    # study carry fallback_thinking true. grader_text.py and grader_reason.py read the mark
    # (response_norm.reasoning_field_only); this grader did not, so the same unfinished reasoning
    # failed when the engine had left its opening tag inline and could pass when the engine had
    # split it off. No tag in such a text says that it is reasoning - the row does.
    # No row of the coding corpus carries the mark (2026-12-06); 9 of the 384 coding rows of the
    # sampling study do, all cut at the cap, all failing before and after.
    marks = [("Ollama, v2 runners", {"meta": {"num_predict": 20000, "answer_field": "thinking"}}),
             ("llama.cpp, v2 runners", {"meta": {"num_predict": 20000, "answer_field": "reasoning_content"}}),
             ("sampling-study rows", {"fallback_thinking": True, "meta": {"num_predict": 20000}})]
    # shapes that an UNMARKED unfinished row passes on: the mark must overrule every one of them
    opens = fence(GOOD) + "\nNow let me double check the edge cases, for"                      # rule 2b
    closed = "Draft, then the final code.\n</think>\n" + fence(GOOD) + "\nHmm, is that"        # rule 2a
    laps = "".join("thinking\n</think>\n" + fence(GOOD) + "\n" for _ in range(6))             # rule 2a, a loop
    for shape, text in (("opens with a block", opens), ("a block after a closing tag", closed), ("laps that close a tag", laps)):
        for how, stop in (("token cap", {"eval_count": 20000}), ("done_reason length", {"eval_count": 9000, "done_reason": "length"}), ("engine abort", {})):
            plain = dict({"tier": "new", "ok_http": True, "meta": {"num_predict": 20000}}, response=text, **stop)
            check(ok(T_PY, text, plain), f"(control) [{shape}] [{how}] the same unfinished text WITHOUT the mark is a delivered answer")
            for name, mark in marks:
                row = dict({"tier": "new", "ok_http": True}, response=text, **stop)
                row.update(mark)
                check(g.scoring.stop_kind(row) is not None, f"({name}, {how}: the fixture row must count as unfinished)")
                passed, reason = g.grade_one(T_PY, text, row)
                check(not passed and "no delivered answer: the engine returned reasoning only" in reason and "unfinished" in reason,
                      f"[{name}] [{shape}] [{how}] reasoning field + unfinished = nothing delivered: {passed} {reason}")
                check(g.answer_text(text, row) == "", f"[{name}] [{shape}] [{how}] nothing of it is the answer")
    # every kind of test
    for t, right in ((T_SQL, fence(SQL_GOOD, "sql")), (T_IO, fence(IO_GOOD)), (T_PROJ, fence(PROJ_GOOD)), (T_HTML, fence(HTML_GOOD, "html"))):
        text = right + "\nBut wait, let me re-check the"
        row = dict(TRUNCATED, response=text, meta={"num_predict": 20000, "answer_field": "thinking"})
        check(ok(t, text, dict(TRUNCATED, response=text)) and not ok(t, text, row), f"{t['id']}: the same rule")
    # A FINISHED row with the mark: the model ended there, so the text is what it delivered - graded
    # like any other finished text, as the text and reasoning graders do.
    for name, mark in marks:
        for text in (fence(GOOD), "The function:\n" + fence(GOOD), GOOD, "plan\n</think>\n" + fence(GOOD)):
            row = dict(FINISHED, response=text)
            row.update(mark)
            row["meta"] = dict(row["meta"], num_predict=20000)
            check(g.scoring.stop_kind(row) is None and ok(T_PY, text, row), f"[{name}] finished: graded like any text ({text[:20]!r})")
            check(not ok(T_PY, text.replace("a + b", "a - b"), row), f"[{name}] finished and wrong: still wrong")
    # what is NOT the mark
    both = dict(TRUNCATED, response=opens, meta={"num_predict": 20000, "answer_field": "reasoning_content+content"})
    check(ok(T_PY, opens, both), "reasoning stored IN FRONT of an answer (reasoning_content+content): an answer was returned, the usual rules apply")
    check(ok(T_PY, opens, dict(TRUNCATED, response=opens, fallback_thinking=False)), "fallback_thinking false is no mark")
    check(ok(T_PY, opens, dict(TRUNCATED, response=opens, meta={"num_predict": 20000, "answer_field": "response"})), "the answer field itself is no mark")


# ---- D. must_contain_any / more_cases -------------------------------------------------------
@test
def d1_must_contain_any():
    t = {"id": "st_clock", "verify_type": "structural", "must_contain": ["<script", 'id="clock"'],
         "must_contain_any": [["setinterval", "settimeout", "requestanimationframe"], ["gethours", "tolocaletimestring"]]}
    page = '<div id="clock"></div><script>function tick(){ new Date().getHours(); %s }</script>'
    check(ok(t, page % "setInterval(tick, 1000)"), "first alternative")
    check(ok(t, page % "setTimeout(tick, 1000)"), "second alternative")
    check(ok(t, page % "requestAnimationFrame(tick)"), "third alternative, case-insensitive")
    passed, reason = g.grade_one(t, page % "tick()")
    check(not passed and "settimeout" in reason, f"no alternative of the group present: {passed} {reason}")
    check(not ok(t, (page % "setTimeout(tick, 1000)").replace('id="clock"', 'id="time"')), "must_contain is still ALL required")
    check(not ok(t, (page % "setTimeout(tick, 1000)").replace("getHours", "getMinutes")), "EVERY group needs a hit")
    check(g.run_structural("<script", ["<script"])[0], "two-argument run_structural still works")
    only_any = {"id": "st_any", "verify_type": "structural", "must_contain_any": [["settimeout", "setinterval"]]}
    check(ok(only_any, "<script>setTimeout(f)</script>") and not ok(only_any, "<script>f()</script>"),
          "a test may consist of must_contain_any alone")
    try:
        g.grade_one({"id": "st_none", "verify_type": "structural"}, "anything at all")
    except RuntimeError as e:
        check("requires nothing" in str(e), f"message should say what is wrong with the test: {e}")
    else:
        raise AssertionError("a structural test that requires nothing is a broken test, not a free pass")

@test
def d2_more_cases():
    t = dict(T_SQL, more_cases=[{"setup": "CREATE TABLE t(x INTEGER);", "expected": [[None]]},
                                {"setup": "CREATE TABLE t(x INTEGER); INSERT INTO t VALUES (7),(7);", "expected": [[7]]}])
    check(ok(t, fence(SQL_GOOD, "sql")), "MAX() is right on every fixture")
    only_primary = "SELECT x FROM t ORDER BY x DESC LIMIT 1;"       # no row at all on the empty table
    check(ok(T_SQL, fence(only_primary, "sql")), "passes the single primary fixture")
    passed, reason = g.grade_one(t, fence(only_primary, "sql"))
    check(not passed and "case 2 of 3" in reason, f"must fail on the extra fixture and say which: {passed} {reason}")
    check(not ok(t, fence(SQL_BAD, "sql")), "wrong on the primary fixture")
    check(g.run_sqlite(SQL_GOOD, T_SQL["setup"], T_SQL["expected"])[0], "three-argument run_sqlite still works")

def broken_test(t, response, what):
    """grade_one must refuse to grade with definition `t` and say so as a TestDefinitionError."""
    try:
        got = g.grade_one(t, response)
    except Exception as e:
        check(type(e).__name__ == "TestDefinitionError",
              f"{what}: a broken test must be reported as TestDefinitionError, got {type(e).__name__}: {e}")
        return str(e)
    raise AssertionError(f"{what}: graded {got} instead of being reported as a broken test")

@test
def d3_a_malformed_structural_requirement_is_a_broken_test():
    # must_contain_any is a list of GROUPS. Written as a flat list of strings, each string was
    # iterated character by character, so the "group" was satisfied by any page containing one
    # of its LETTERS: the test silently passed nearly everything.
    page = "<script>tick()</script>"                       # no timer at all
    flat = {"id": "st_flat", "verify_type": "structural", "must_contain_any": ["setinterval", "settimeout"]}
    msg = broken_test(flat, page, "flat must_contain_any")
    check("must_contain_any" in msg and "group" in msg.lower(), f"the message should say what is wrong: {msg}")
    for name, bad_any in (("a bare string", "settimeout"), ("a string among the groups", [["setinterval"], "settimeout"]),
                          ("a non-string member", [["settimeout", 5]]), ("an empty group", [[]]), ("a mapping", {"a": ["b"]})):
        broken_test({"id": "st_x", "verify_type": "structural", "must_contain": ["<script"], "must_contain_any": bad_any}, page, name)
    # the same trap in must_contain: a string instead of a list of strings
    broken_test({"id": "st_s", "verify_type": "structural", "must_contain": "setinterval"}, page, "must_contain as a bare string")
    broken_test({"id": "st_n", "verify_type": "structural", "must_contain": ["<script", None]}, page, "a non-string in must_contain")
    good = {"id": "st_ok", "verify_type": "structural", "must_contain": ("<script",), "must_contain_any": (("settimeout", "tick("),)}
    check(ok(good, page), "tuples are as good as lists")

@test
def d4_a_malformed_sqlite_case_is_a_broken_test():
    q = fence(SQL_GOOD, "sql")
    for name, more in (("an entry without 'expected'", [{"setup": "CREATE TABLE t(x INTEGER);"}]),
                       ("an entry without 'setup'", [{"expected": [[3]]}]),
                       ("an entry that is not a mapping", ["CREATE TABLE t(x INTEGER);"]),
                       ("more_cases as text", "CREATE TABLE t(x INTEGER);"),
                       ("more_cases as one mapping", {"setup": "CREATE TABLE t(x INTEGER);", "expected": [[None]]}),
                       ("expected that is not a list of rows", [{"setup": "CREATE TABLE t(x INTEGER);", "expected": "3"}]),
                       ("setup that is not SQL text", [{"setup": None, "expected": [[3]]}])):
        msg = broken_test(dict(T_SQL, more_cases=more), q, name)
        check("more_cases" in msg or "case" in msg, f"{name}: the message should point at the case: {msg}")
    broken_test(dict(T_SQL, expected=3), q, "primary expected that is not a list of rows")
    for fine in (None, [], ()):
        check(ok(dict(T_SQL, more_cases=fine), q), f"more_cases={fine!r} means: no extra cases")


# ---- E. encoding ----------------------------------------------------------------------------
@test
def e1_child_can_print_any_character():
    code = "print('\\u2713 ready \\u00e9 \\u4e2d')\n" + GOOD
    passed, reason = g.grade_one(T_PY, fence(code))
    check(passed, f"a correct solution that prints non-cp1252 text at import must pass: {reason}")
    check(ok(T_IO, fence("print('\\u2713', file=__import__('sys').stderr)\n" + IO_GOOD)), "stdio: same")

@test
def e2_child_really_runs_in_utf8():
    code = ("import sys\nassert sys.stdout.encoding.lower().replace('-', '') == 'utf8', sys.stdout.encoding\n"
            "assert sys.flags.utf8_mode == 1\n" + GOOD)
    passed, reason = g.grade_one(T_PY, fence(code))
    check(passed, f"child must have PYTHONIOENCODING=utf-8 and PYTHONUTF8=1: {reason}")

@test
def e3_undecodable_bytes_do_not_change_the_verdict():
    junk = "import sys\nsys.stdout.buffer.write(bytes([0x81, 0x8d, 0x8f, 0x90, 0x9d, 0xff, 10]))\nsys.stdout.flush()\n"
    junk_err = junk.replace("stdout", "stderr")
    before = len(THREAD_ERRORS)
    passed, reason = g.grade_one(T_PY, fence(junk + GOOD))
    check(passed, f"python: correct code + undecodable stdout must pass: {reason}")
    check(not ok(T_PY, fence(junk_err + BAD)), "python: wrong code + undecodable stderr must fail")
    check(ok(T_IO, fence(junk_err + IO_GOOD)), "stdio: correct program + undecodable stderr must pass")
    check(len(THREAD_ERRORS) == before, f"subprocess reader thread crashed: {THREAD_ERRORS[before:]}")

@test
def e4_project_never_raises_on_undecodable_output():
    junk = "import sys\nsys.stdout.buffer.write(bytes([0x81, 0xff, 10]))\nsys.stdout.flush()\n"
    good = "# file: calc.py\n" + junk + "def add(a, b):\n    return a + b\n"
    bad = "# file: calc.py\n" + junk.replace("stdout", "stderr") + "def add(a, b):\n    return a * b\n"
    before = len(THREAD_ERRORS)
    passed, reason = g.grade_one(T_PROJ, fence(good))            # old code: TypeError out of grade_one
    check(passed, f"correct fix + undecodable stdout: {reason}")
    passed, reason = g.grade_one(T_PROJ, fence(bad))             # old code: AttributeError
    check(not passed, "wrong fix + undecodable stderr must be a FAIL verdict")
    check(len(THREAD_ERRORS) == before, f"subprocess reader thread crashed: {THREAD_ERRORS[before:]}")

@test
def e5_project_turns_any_exception_into_a_verdict():
    # Every launcher starts its child in one of two places: subprocess.Popen (all of them until the
    # third external review, and the present one with RESTRICTED_TOKEN off) or the grader's own
    # _TokenChild (CreateProcessAsUser under the restricted token). Both blow up here.
    class Boom:
        def __init__(self, *a, **k):
            raise RuntimeError("boom")
    real, real_child = subprocess.Popen, getattr(g, "_TokenChild", None)
    subprocess.Popen = Boom
    if real_child is not None:
        g._TokenChild = Boom
    try:
        passed, reason = g.grade_one(T_PROJ, fence(PROJ_GOOD))   # old code: RuntimeError escapes
    finally:
        subprocess.Popen = real
        if real_child is not None:
            g._TokenChild = real_child
    check(not passed and "boom" in reason, f"unexpected exception must become a failing verdict: {passed} {reason}")
    check(ok(T_PROJ, fence(PROJ_GOOD)) and not ok(T_PROJ, fence(PROJ_BAD)), "and the path still grades normally")


# ---- F. working directory -------------------------------------------------------------------
def _cwd_probe(tag, must_be_empty=True):
    """Model-style code: check where it runs, then drop a file by RELATIVE path."""
    return ("import os\n"
            f"assert os.path.realpath(os.getcwd()) != {os.path.realpath(CWD)!r}, 'running in the caller cwd'\n"
            + ("assert os.listdir('.') == [], 'cwd is not empty: %r' % os.listdir('.')\n" if must_be_empty else "")
            + f"open('leak_{tag}.txt', 'w').write('x')\n"
            f"assert os.path.exists('leak_{tag}.txt')\n")

def _caller_cwd_clean(what):
    left = os.listdir(CWD)
    for f in left:                                   # keep the next test independent
        os.remove(os.path.join(CWD, f))
    check(not left, f"{what}: model code wrote into the caller's working directory: {left}")

@test
def f1_python_module_path_runs_in_a_fresh_dir():
    passed, reason = g.grade_one(T_PY, fence(_cwd_probe("module") + GOOD))
    _caller_cwd_clean("python (module)")
    check(passed, f"probe must pass in its own empty cwd: {reason}")

@test
def f2_python_main_guard_path_runs_in_a_fresh_dir():
    body = "".join("    " + ln + "\n" for ln in (_cwd_probe("inline") + GOOD).splitlines())
    passed, reason = g.grade_one(T_PY, fence("if __name__ == '__main__':\n" + body))
    _caller_cwd_clean("python (as __main__)")
    check(passed and "__main__" in reason, f"probe must pass through the single-script path: {reason}")

@test
def f3_stdio_path_runs_each_case_in_a_fresh_dir():
    passed, reason = g.grade_one(T_IO, fence(_cwd_probe("stdio") + IO_GOOD))     # two cases: second cwd empty too
    _caller_cwd_clean("stdio")
    check(passed, f"probe must pass for every case: {reason}")

@test
def f4_project_path_runs_in_the_rebuilt_project():
    resp = fence("# file: calc.py\n" + _cwd_probe("project", must_be_empty=False) + "def add(a, b):\n    return a + b\n")
    passed, reason = g.grade_one(T_PROJ, resp)
    _caller_cwd_clean("project")
    check(passed, f"probe must pass inside the temp project: {reason}")

@test
def f4b_a_write_to_the_parent_directory_does_not_outlive_the_run_and_cannot_touch_the_harness():
    # The project used to be rebuilt directly under the temp directory, so a model's relative
    # write to `..` landed in the SHARED temp directory and stayed there after the run. Every
    # path now runs one level below a private root that is removed afterwards.
    # That parent directory is where the program's own file and the harness lie (mut.py, drv.py,
    # prog.py, the ownership marker). Under the restricted token it is not writable for a graded
    # program - until the review of the third-audit pass (2026-12-07) the whole sandbox carried
    # the low-integrity label, so a program could rewrite the files next to it, and so could a
    # program of ANOTHER execution (k10). With the switch off the write lands there, as before,
    # and goes with the sandbox.
    up = "open('../leak_up.txt', 'w').write('x')\n"
    refused = ("try:\n    open('../leak_up.txt', 'w').write('x')\nexcept PermissionError:\n    pass\n"
               "else:\n    raise AssertionError('wrote a file into the directory that holds the harness')\n")

    def one_round(probe, what):
        runs = [("project", T_PROJ, fence("# file: calc.py\n" + probe + GOOD)),
                ("python", T_PY, fence(probe + GOOD)),
                ("stdio", T_IO, fence(probe + IO_GOOD))]
        for name, t, resp in runs:
            passed, reason = g.grade_one(t, resp)
            left = os.listdir(TMP)
            for f in left:                           # keep the next test independent
                p = os.path.join(TMP, f)
                shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)
            check(passed, f"{name} [{what}]: the probe itself must pass: {reason}")
            check(not left, f"{name} [{what}]: a relative write to `..` survived the run in the temp directory: {left}")
    if not TOKEN:
        one_round(up, "no restricted token")
        return
    one_round(refused, "restricted token: the write to `..` must be refused")
    g.RESTRICTED_TOKEN = False
    try:
        one_round(up, "RESTRICTED_TOKEN = False: the write lands in the sandbox and goes with it")
    finally:
        g.RESTRICTED_TOKEN = True

@test
def f5_sql_cannot_reach_the_filesystem():
    for q in ("ATTACH DATABASE 'leak_sql.db' AS leak;", "VACUUM INTO 'leak_vacuum.db';"):
        check(not ok(T_SQL, fence(q, "sql")), f"{q} is not an answer")
    _caller_cwd_clean("sqlite")


# ---- G. API, SQL bounds, CLI ----------------------------------------------------------------
@test
def g1_grade_one_signature():
    resp = fence(GOOD)
    check(g.grade_one(T_PY, resp) == (True, "ok"), "two positional arguments")
    check(g.grade_one(T_PY, resp, None)[0] and g.grade_one(T_PY, resp, row=None)[0], "row=None")
    check(g.grade_one(T_PY, resp, dict(FINISHED, response=resp))[0], "row as a record")
    check(g.grade_one(T_PY, resp, row={})[0], "a row with no fields is not 'truncated'")
    for empty in ("", None, "   \n"):
        passed, reason = g.grade_one(T_PY, empty)
        check(passed is False and isinstance(reason, str), f"empty response {empty!r} is a plain FAIL")
    for t in (T_SQL, T_HTML, T_IO, T_PROJ):
        check(not g.grade_one(t, "")[0] and not g.grade_one(t, None)[0], f"{t['id']}: empty response fails without raising")

@test
def g2_runaway_sql_is_bounded():
    old = g.SQL_TIMEOUT_S
    g.SQL_TIMEOUT_S = 1
    try:
        t0 = time.time()
        loop = "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c) SELECT COUNT(*) FROM c;"
        passed, reason = g.grade_one(T_SQL, fence(loop, "sql"))
        check(not passed and time.time() - t0 < 15, f"an endless query must be interrupted: {reason}")
        t0 = time.time()
        flood = "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c) SELECT x FROM c;"
        check(not ok(T_SQL, fence(flood, "sql")) and time.time() - t0 < 15, "an endless RESULT must not be collected")
    finally:
        g.SQL_TIMEOUT_S = old

@test
def g3_broken_fixture_is_loud():
    t = dict(T_SQL, more_cases=[{"setup": "CREATE TABLE t(x INTEGER); INSERT INTO nope VALUES (1);", "expected": [[1]]}])
    try:
        g.grade_one(t, fence(SQL_GOOD, "sql"))
    except RuntimeError as e:
        check("fixture" in str(e), f"message should name the fixture: {e}")
    else:
        raise AssertionError("a fixture that does not load must stop the run, not fail every model silently")

@test
def g3b_model_sql_can_never_stop_the_run():
    # The query is model text executed in the grader's own process. Whatever it raises - not only
    # sqlite3.Error (a lone surrogate, which a JSON \ud800 escape yields, raises UnicodeEncodeError)
    # - is that cell's failure. Only a broken FIXTURE may stop the run (g3).
    for q in ("SELECT MAX(x) /* \ud800 */ FROM t", "SELECT 1; SELECT 2", "SELECT 1\x00", "SELECT load_extension('x')",
              "SELECT zeroblob(2000000000)", "PRAGMA no_such_pragma_xyz", "CREATE TABLE u(y); DROP TABLE t"):
        try:
            passed, reason = g.grade_one(T_SQL, fence(q, "sql"))
        except Exception as e:
            raise AssertionError(f"{q!r} raised {type(e).__name__} out of grade_one: {e}")
        check(passed is False and isinstance(reason, str), f"{q!r} must be a failing verdict, got {passed} {reason}")
    check(ok(T_SQL, fence(SQL_GOOD, "sql")), "and the path still grades normally afterwards")

@test
def g4_model_code_gets_no_console():
    # Give THIS process a stdin that never reaches EOF - what an operator's idle console is - so
    # the test means the same however the selftest was launched. Old code let the child inherit it:
    # model code that reads stdin then sat there until the time limit, i.e. the verdict depended
    # on how the grading run had been started.
    r, w = os.pipe()
    try:
        saved = os.dup(0)
    except OSError:
        saved = None                                   # launched without any stdin
    os.dup2(r, 0)
    try:
        code = "import sys\n_ = sys.stdin.read()\n" + GOOD
        t0 = time.time()
        passed, reason = g.run_python(code, T_PY["asserts"], timeout=8)
        took = time.time() - t0
    finally:
        if saved is None:
            os.close(0)
        else:
            os.dup2(saved, 0)
            os.close(saved)
        os.close(r)
        os.close(w)
    check(passed and took < 7, f"reading stdin must return EOF at once, not wait for a keyboard: {reason} after {took:.1f}s")

@test
def g5_cli_scores_the_base_attempt():
    tests_p = os.path.join(TMP, "cli_tests.json"); res_p = os.path.join(TMP, "cli_results.jsonl"); out_p = os.path.join(TMP, "cli_out.csv")
    base = {"model": "m1", "test_id": "st_add", "tier": "new", "ok_http": True, "eval_count": 50, "tok_s": 10.0, "response": fence(BAD)}
    retry = dict(base, tier="new_big", response=fence(GOOD))
    other = {"model": "m2", "test_id": "st_add", "tier": "new", "ok_http": True, "eval_count": 50, "tok_s": 20.0, "response": fence(GOOD)}
    try:
        with open(tests_p, "w", encoding="utf-8") as f:
            json.dump({"tests": [T_PY]}, f)
        with open(res_p, "w", encoding="utf-8") as f:
            f.write("\n".join(json.dumps(r) for r in (base, retry, other)) + "\n")
        argv = sys.argv
        sys.argv = ["grader.py", tests_p, res_p, out_p]
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                g.main()
        finally:
            sys.argv = argv
        rows = [ln.split(",") for ln in open(out_p, encoding="utf-8").read().splitlines()]
        cell = {r[0]: r[2] for r in rows[1:]}
        check(cell == {"m1": "0", "m2": "1"},
              f"the scoring contract: the base attempt decides, a larger-budget retry is not folded in; got {cell}")
    finally:
        for p in (tests_p, res_p, out_p):
            if os.path.exists(p):
                os.remove(p)

@test
def g6_a_timeout_is_not_hidden_by_a_later_block():
    # The reason of a failing cell is the reason of the FIRST block tried - the block the model put
    # last, the one a reader takes for the answer (it used to be the reason of the last block tried,
    # i.e. of the least likely one). A time limit hit by ANY block (possibly only because the host
    # was busy) must show in it.
    def graded(*verdicts):
        it = iter(verdicts)
        return g._first_passing(["block"] * len(verdicts), lambda code: next(it))
    check(graded((False, "NameError: x"), (False, "AssertionError")) == (False, "NameError: x"), "the reason of the first block tried; nothing is added when no block timed out")
    check(graded((False, "timeout>60s"), (False, "AssertionError")) == (False, "timeout>60s"), "a timeout in the first block already is the reason")
    passed, reason = graded((False, "AssertionError"), (False, "NameError: x"), (False, "timeout>60s"))
    check(not passed and reason.startswith("AssertionError") and "timeout in block 3 of 3" in reason, f"a timeout in a later block is added: {reason!r}")
    check(graded((False, "timeout>60s"), (True, "ok")) == (True, "ok (block 2 of 2)"), "a pass is a pass")
    check(g._first_passing([], None) == (False, "no code block"), "no candidates")

# ---- H. one answer, not a best-of over blocks (audit #11, second half) ------------------------
T_TWO = {"id": "st_two", "verify_type": "python", "lang": "python",
         "asserts": "assert inc(1) == 2\nassert dec(1) == 0"}
INC = "def inc(x):\n    return x + 1\n"
DEC = "def dec(x):\n    return x - 1\n"

@test
def h1_the_last_version_is_the_answer():
    # Until 2026-12-06 a cell passed if ANY of up to four blocks verified: a model that wrote two
    # versions of the solution got two attempts, and a correct draft rescued a wrong final answer.
    hedge = "Here is the function:\n" + fence(GOOD) + "\n\nOn reflection, the corrected final version:\n" + fence(BAD)
    passed, reason = g.grade_one(T_PY, hedge)
    check(not passed, "a correct draft followed by a different, wrong final version must FAIL")
    check("last of 2 blocks" in reason and "add" in reason, f"the reason should say which block was graded: {reason}")
    check(not ok(T_PY, hedge, dict(FINISHED, response=hedge)), "same with the row")
    fixed = "First attempt:\n" + fence(BAD) + "\n\nThat subtracts. Corrected:\n" + fence(GOOD)
    check(g.grade_one(T_PY, fixed) == (True, "ok"), "a wrong draft followed by the right final version passes, as before")
    three = fence(GOOD) + "\nVariant with a loop:\n" + fence(BAD) + "\nOr simply:\n" + fence(BAD.replace("a - b", "b - a"))
    check(not ok(T_PY, three), "three versions: the last one decides")
    broken = fence(GOOD) + "\n\nFinal, cleaned up:\n" + fence("def add(a, b):\n    return a +\n")
    check(not ok(T_PY, broken), "a final rewrite with a syntax error is still the final version")
    same = fence(GOOD) + "\n\nAgain, the final code:\n" + fence(GOOD)
    check(ok(T_PY, same), "the same block twice is one answer")

@test
def h2_blocks_that_only_use_the_solution_are_not_versions_of_it():
    # Why the rule is not "the last block" (which the audit proposed): measured on the corpus that
    # fails dozens of correct answers whose last block is a demo. None of these may fail.
    usage = fence("print(add(2, 3))\nassert add(1, 1) == 3   # the demo's own expectation is wrong\n")
    tests_blk = fence("from solution import add\n\ndef test_add():\n    assert add(2, 2) == 4\n")
    output = fence("5\n", "")
    for name, tail in (("usage block", usage), ("test block that imports the solution", tests_blk), ("output block", output),
                       ("usage + tests + output", usage + "\n" + tests_blk + "\n" + output),
                       ("a shell block", fence("python solution.py\n", "bash"))):
        resp = fence(GOOD) + "\n\nExample:\n" + tail
        check(ok(T_PY, resp), f"correct solution followed by {name}")
        check(not ok(T_PY, resp.replace("a + b", "a - b")), f"wrong solution followed by {name}")
    # more demo blocks than MAX_CODE_CANDIDATES, after a wrong first draft: the old candidate list
    # was "the last three blocks + the first one" and never reached the solution
    many = fence(BAD) + "\nNo - that subtracts. The solution:\n" + fence(GOOD) + "".join("\nDemo %d:\n" % i + fence("print(add(%d, 1))\n" % i) for i in range(4))
    check(ok(T_PY, many), "the solution is graded however many usage blocks follow it")
    helper = fence(GOOD) + "\nA helper you may also like:\n" + fence("def mul(a, b):\n    return a * b\n")
    check(ok(T_PY, helper), "a later block that defines something ELSE is not a version of the solution")

@test
def h3_what_counts_as_defining_the_symbol():
    d = g._defined_names
    check(d(GOOD) == {"add"}, "def")
    check(d("class LRUCache:\n    def get(self, k):\n        return 1\n") == {"LRUCache"}, "class; its methods are not module-level names")
    check(d("add = lambda a, b: a + b\n") == {"add"}, "assignment")
    check(d("import operator\nadd = operator.add\nx: int\n") == {"add"}, "an annotation without a value binds nothing")
    check(d("from solution import add\nprint(add(1, 2))\n") == set(), "an import is not a definition")
    check(d("def outer():\n    def add(a, b):\n        return a + b\n    return add\n") == {"outer"}, "a nested def is not a module-level name")
    check(d("if __name__ == '__main__':\n    def add(a, b):\n        return a + b\n") == {"add"}, "definitions under the main-guard count")
    check(d("try:\n    add = 1\nexcept Exception:\n    sub = 2\nfinally:\n    z = 3\n") == {"add", "sub", "z"}, "try / except / finally bodies")
    check(d("LRUCache.capacity = 2\ncache[1] = add\n") == set(), "setting an attribute or an item binds no name")
    check(d("lo, hi = 0, 1\n[a, (b, c)] = [1, (2, 3)]\n") == {"lo", "hi", "a", "b", "c"}, "tuple targets")
    check(d("def add(a, b):\n    return a +\n") == {"add"}, "unparseable text: def at column 0")
    check(d("Here is how def add works: it adds.\n") == set(), "unparseable prose defines nothing")
    check(g.required_names(T_PY) == ("add",) and g.required_names(T_TWO) == ("inc", "dec"), "the names the asserts need")
    helper = dict(T_PY, asserts="import math\ndef close(x, y):\n    return math.isclose(x, y)\nfor p, q in [(1, 2)]:\n    assert close(add(p, q), 3)\n")
    check(g.required_names(helper) == ("add",), "what the asserts define or import themselves is not required of the answer")
    check(g.required_names(dict(T_PY, preamble="def add(a, b):\n    return a - b\n")) == (), "a name the preamble provides is not required")
    check(g.required_names(dict(T_PY, asserts="assert add(1, 2 ==")) == (), "asserts that do not parse: nothing can be told")

@test
def h4_when_no_block_is_a_version_the_last_block_is_the_answer():
    # two symbols, delivered in two blocks: no block defines both, so no block is a version
    split = fence(INC) + "\n" + fence(DEC)
    check(not ok(T_TWO, split), "(each block alone lacks the other function - fails as it always did)")
    both = fence(INC + "\n" + DEC)
    check(ok(T_TWO, both), "one block with both symbols")
    check(ok(T_TWO, both + "\nA faster dec, if you prefer:\n" + fence("def dec(x):\n    return x + 1\n")),
          "a later block with ONE of the two symbols is not a full version; the block that defines both is graded")
    check(not ok(T_TWO, fence(INC + "\n" + DEC) + "\nFinal:\n" + fence(INC + "\n" + DEC.replace("x - 1", "x - 2"))), "two full versions: the last decides")
    check(ok(T_PY, GOOD) and not ok(T_PY, BAD), "no fences at all: the whole text is the code, as before")
    renamed = fence("def plus(a, b):\n    return a + b\n") + "\n" + fence("def plus(a, b):\n    return a - b\n")
    check(not ok(T_PY, renamed), "a model that renamed the function fails")
    # Blocks that bind the name in a way no parser sees as a definition: no block "defines add".
    # Until the second audit (2026-12-06) every one of up to four such blocks was tried and any
    # could pass. Now the answer is ONE block there too - the last one.
    unseen_good = "def _impl(a, b):\n    return a + b\nglobals()['add'] = _impl\n"
    unseen_bad = "globals()['add'] = lambda a, b: a - b\n"
    check(ok(T_PY, fence(unseen_good)) and not ok(T_PY, fence(unseen_bad)), "(one such block is graded as it stands)")
    check(ok(T_PY, fence(unseen_bad) + "\nFixed:\n" + fence(unseen_good)), "wrong, then right: the last block is right")
    passed, reason = g.grade_one(T_PY, fence(unseen_good) + "\nOr:\n" + fence(unseen_bad))
    check(not passed, "right, then a different wrong block, neither recognisable as a definition: the LAST block is the answer")
    check("last block" in reason and "define add" in reason, f"the reason says which block was graded and why: {reason}")
    cands, note = g.answer_candidates(T_PY, fence(unseen_good) + "\nOr:\n" + fence(unseen_bad))
    check(cands == [unseen_bad], f"exactly one block is run ({len(cands)})")
    # ... of the test's language: an untagged block after it does not displace it
    check(ok(T_PY, fence(unseen_good) + "\nOutput:\n" + fence("5\n", "")), "the last block TAGGED with the language outranks a later untagged one")
    # The price, stated: a usage block in the test's language after a solution that no parser
    # recognises is then the last block. No corpus answer has the shape (4 python rows reach this
    # path with more than one block; all four fail on every block).
    check(not ok(T_PY, fence(unseen_good) + "\nExample:\n" + fence("print(add(2, 3))\n")), "(known limit of the last resort)")

@test
def h5_the_rule_is_one_switch():
    hedge = fence(GOOD) + "\n\nFinal version:\n" + fence(BAD)
    sql_hedge = fence(SQL_GOOD, "sql") + "\nor:\n" + fence(SQL_BAD, "sql")
    io_hedge = fence(IO_GOOD) + "\nor:\n" + fence(IO_BAD)
    pre = dict(T_PY, preamble="def add(a, b):\n    return a - b\n")       # the long-context shape: the answer replaces a function
    check(g.ANSWER_BLOCK_RULE == "one-answer", "the shipped setting")
    for t, resp in ((T_PY, hedge), (T_SQL, sql_hedge), (T_IO, io_hedge), (pre, hedge)):
        cands, note = g.answer_candidates(t, resp)
        check(len(cands) == 1 and "last of 2" in note, f"{t['id']}: exactly one block is run, the last version ({len(cands)}, {note!r})")
        check(not ok(t, resp), f"{t['id']}: a right block followed by a different wrong one fails")
    g.ANSWER_BLOCK_RULE = "last-definition"
    try:
        check(not ok(T_PY, hedge), "'last-definition', the rule of the morning of 2026-12-06: a python test with its own symbol is graded on the last version")
        check(ok(T_SQL, sql_hedge) and ok(T_IO, io_hedge) and ok(pre, hedge),
              "'last-definition': sqlite, stdio and python tests without a symbol of their own still pass on any block")
        check(g.answer_candidates(T_SQL, sql_hedge) == (g.extract_code_candidates(sql_hedge, "sql"), ""), "... the candidates are the old list")
        g.ANSWER_BLOCK_RULE = "any-block"
        passed, reason = g.grade_one(T_PY, hedge)
        check(passed and "block 2 of 2" in reason, f"'any-block' is the rule until 2026-12-06: any block may pass ({reason})")
        cands, note = g.answer_candidates(T_PY, hedge)
        check(cands == g.extract_code_candidates(hedge, "python") and note == "", "and the candidates are the old list")
        g.ANSWER_BLOCK_RULE = "one-anwser"                      # a misspelt setting must not quietly mean another rule
        for t, resp in ((T_PY, hedge), (T_SQL, sql_hedge), (T_IO, io_hedge)):
            try:
                g.grade_one(t, resp)
            except ValueError as e:
                check("ANSWER_BLOCK_RULE" in str(e), f"the message should name the setting: {e}")
            else:
                raise AssertionError(f"{t['id']}: an unknown ANSWER_BLOCK_RULE was accepted")
    finally:
        g.ANSWER_BLOCK_RULE = "one-answer"
    cands, note = g.answer_candidates(T_PY, hedge)
    check(cands == [BAD] and "last of 2" in note, f"one-answer: exactly one candidate, the last version ({cands!r}, {note!r})")
    check(g.extract_code_candidates(hedge, "python") == [BAD, GOOD], "extract_code_candidates itself is unchanged (other checkers call it)")


# One answer for sqlite, stdio and the long-context tests (second audit 2026-12-06, finding 7): the
# grader "still tries up to 4 code blocks per answer and passes on any". h6 - h8 fail on the grader
# of that morning (_snapshot_final_20261206/grader.py) in their first check.
SQL_SCHEMA = "CREATE TABLE t(x INTEGER);\nINSERT INTO t VALUES (1),(2),(3);\n"
SQL_RESULT = "MAX(x)\n------\n3\n"

@test
def h6_sqlite_the_last_query_is_the_answer():
    q, bad = fence(SQL_GOOD, "sql"), fence(SQL_BAD, "sql")
    passed, reason = g.grade_one(T_SQL, q + "\n\nOr, alternatively:\n" + bad)
    check(not passed, "a correct query followed by a different, wrong one must FAIL (any of up to four blocks used to pass)")
    check("last of 2 blocks" in reason and "query" in reason, f"the reason should say which block was graded: {reason}")
    check(g.grade_one(T_SQL, bad + "\n\nCorrected:\n" + q) == (True, "ok"), "a wrong query followed by the right one passes, as before")
    check(not ok(T_SQL, q + "\nor\n" + bad + "\nor\n" + fence("SELECT 0;", "sql")), "three queries: the last one decides")
    check(not ok(T_SQL, q + "\n\nFinal:\n" + fence("SELECT MAX(x FROM t;", "sql")), "a final query with a syntax error is still the final query")
    check(ok(T_SQL, q + "\n\nAgain, the final query:\n" + q), "the same query twice is one answer")
    check(not ok(T_SQL, q + "\n\nOr without the tag:\n" + fence(SQL_BAD, "")), "an untagged block that is a query is a version too")
    # blocks that are not a query are not versions of the answer
    for name, tail in (("the schema and sample data", fence(SQL_SCHEMA, "sql")),
                       ("the printed result", fence(SQL_RESULT, "")),
                       ("a result table tagged text", fence("| MAX(x) |\n|--------|\n| 3      |\n", "text")),
                       ("a shell command that runs another query", fence('sqlite3 test.db "SELECT MIN(x) FROM t;"\n', "bash")),
                       ("a Python snippet that runs another query", fence('import sqlite3\ncur = sqlite3.connect(":memory:").execute("SELECT MIN(x) FROM t")\n')),
                       ("a query tagged as another language", fence(SQL_BAD, "text")),
                       ("schema + result", fence(SQL_SCHEMA, "sql") + "\n" + fence(SQL_RESULT, ""))):
        check(ok(T_SQL, q + "\n\nExample:\n" + tail), f"correct query followed by {name}")
        check(not ok(T_SQL, bad + "\n\nExample:\n" + tail), f"wrong query followed by {name}")
    # more trailing blocks than MAX_CODE_CANDIDATES, after a wrong first draft: the old list was
    # "the last three blocks + the first one" and never reached the query
    many = bad + "\nNo. The query:\n" + q + "".join("\nRun %d:\n" % i + fence(SQL_RESULT, "") for i in range(4))
    check(ok(T_SQL, many), "the query is graded however many result blocks follow it")
    is_q = g._is_query
    check(is_q("sql", "SELECT 1") and is_q("", "select 1") and is_q("sqlite", "WITH c(x) AS (SELECT 1) SELECT x FROM c") and is_q("sql", "VALUES (1)"),
          "SELECT / WITH / VALUES, any case, tagged sql or untagged")
    check(is_q("sql", "-- the 2nd highest salary\n/* a note; SELECT is not the point */\n  SELECT 1"), "comments in front of the query")
    check(not is_q("sql", "CREATE TABLE t(x);\nSELECT 1") and not is_q("sql", "INSERT INTO t SELECT 1") and not is_q("sql", "-- SELECT 1\nDROP TABLE t"),
          "a block whose first statement is not a query is schema or data")
    check(not is_q("", "3\n") and not is_q("", "| x |\n| 3 |") and not is_q("sql", "SELECTED rows: 3") and not is_q("", "Within t, the largest x"),
          "output and prose are not a query")
    check(not is_q("python", "SELECT 1") and not is_q("text", "SELECT 1"), "a block tagged with another language is not the SQL answer")
    check(is_q("sql", ";\n(SELECT 1)") and not is_q("sql", "/* never closed\nSELECT 1") and not is_q("sql", "") and not is_q("sql", "-- only a comment"),
          "leading semicolons and parentheses are skipped; an unclosed comment swallows the rest")
    t0 = time.time()                    # model text, scanned in the grader's own process: linear, like b13
    check(not is_q("sql", "/* " * 20000 + "SELECT 1") and is_q("sql", "-- note\n" * 20000 + "SELECT 1") and time.time() - t0 < 1.0,
          f"comments in front of a query are skipped in one pass ({time.time() - t0:.1f}s for 20,000 of them)")
    # no block is a query: one block is still the answer - the last one tagged sql, else the last
    odd = fence("Query:\n" + SQL_GOOD, "sql")
    passed, reason = g.grade_one(T_SQL, odd + "\n\nResult:\n" + fence(SQL_RESULT, ""))
    check(not passed and "sql-error" in reason and "no blocks that are a query" in reason, f"(a fence that opens with prose never ran) {reason}")
    check(g.answer_candidates(T_SQL, odd + "\n" + fence(SQL_RESULT, ""))[0] == ["Query:\n" + SQL_GOOD + "\n"], "the last sql-tagged block, alone")
    check(ok(T_SQL, SQL_GOOD) and not ok(T_SQL, SQL_BAD), "no fences at all: the whole text is the query, as before")

T_NOIN = {"id": "st_noin", "verify_type": "stdio", "lang": "python", "cases": [{"stdin": "", "out": "42"}]}

@test
def h7_stdio_the_last_complete_program_is_the_answer():
    p, bad = fence(IO_GOOD), fence(IO_BAD)
    passed, reason = g.grade_one(T_IO, p + "\n\nOr, shorter:\n" + bad)
    check(not passed, "a correct program followed by a different, wrong one must FAIL (any of up to four blocks used to pass)")
    check("last of 2 blocks" in reason and "program" in reason, f"the reason should say which block was graded: {reason}")
    check(g.grade_one(T_IO, bad + "\n\nFixed:\n" + p) == (True, "ok"), "a wrong program followed by the right one passes, as before")
    check(not ok(T_IO, p + "\n\nFinal:\n" + fence("a, b = map(int, input().split()\nprint(a + b)\n")), "a final program with a syntax error is still the final program")
    check(ok(T_IO, p + "\n\nAgain:\n" + p), "the same program twice is one answer")
    check(not ok(T_IO, p + "\n\nOr:\n" + fence(IO_BAD, "")), "an untagged block that is a complete program is a version too")
    check(g.run_stdio(T_IO, p)[0] and not g.run_stdio(T_IO, p + "\nor\n" + bad)[0], "run_stdio called directly (selftest_wtf.py does) follows the same rule")
    # blocks that are not a complete program are not versions of the answer
    for name, tail in (("an example input", fence("2 3\n", "")),
                       ("the expected output", fence("5\n", "")),
                       ("input and output tagged text", fence("Input:\n2 3\nOutput:\n5\n", "text")),
                       ("a shell command", fence("echo '2 3' | python main.py\n", "bash")),
                       ("a fragment of the program quoted in the explanation", fence("a, b = map(int, line.split())\n")),
                       ("a demo that reads nothing", fence("def add(a, b):\n    return a + b\nprint(add(2, 3))\n")),
                       ("untagged pseudo-code", fence("read input a, b\nprint a - b\n", "")),
                       ("the same thing in C++", fence("#include <iostream>\nint main() { int a, b; std::cin >> a >> b; std::cout << a - b; }\n", "cpp")),
                       ("input + output", fence("2 3\n", "") + "\n" + fence("5\n", ""))):
        check(ok(T_IO, p + "\n\nExample:\n" + tail), f"correct program followed by {name}")
        check(not ok(T_IO, bad + "\n\nExample:\n" + tail), f"wrong program followed by {name}")
    many = bad + "\nNo. The program:\n" + p + "".join("\nSample %d:\n" % i + fence("%d 1\n" % i, "") for i in range(4))
    check(ok(T_IO, many), "the program is graded however many example blocks follow it")
    is_p = g._is_program
    for code in ("import sys\ndata = sys.stdin.read().split()\nsys.stdout.write(str(len(data)))\n",
                 "for line in open(0):\n    print(line)\n",
                 "import fileinput, os\nfor line in fileinput.input():\n    os.write(1, line.encode())\n",
                 "import os\nprint(os.read(0, 100))\n",
                 "from sys import stdin, stdout\nstdout.write(stdin.readline())\n"):
        check(is_p("python", code, True) and is_p("", code, True) and is_p("py", code, True), f"reads and writes: {code!r}")
    check(not is_p("python", "# read the input, print the answer\nx = 1\n", True) and not is_p("python", "s = 'input() and print()'\n", True),
          "the words in a comment or a string are not reading and writing")
    check(not is_p("python", "print(42)\n", True) and is_p("python", "print(42)\n", False), "a program has to read only when the test's cases have input")
    check(not ok(T_NOIN, fence("print(42)\n") + "\nor\n" + fence("print(41)\n")) and ok(T_NOIN, fence("print(41)\n") + "\nor\n" + fence("print(42)\n")),
          "a test without input: the last block that prints is the answer")
    check(not is_p("bash", IO_GOOD, True) and not is_p("cpp", IO_GOOD, True), "another language tag")
    # The price of "a final program with a syntax error is still the final program", stated: a block
    # TAGGED as Python that Python cannot parse counts when it speaks of input and print.
    check(is_p("python", "read input a, b\nprint a - b\n", True) and not is_p("", "read input a, b\nprint a - b\n", True), "(tagged: counts; untagged: does not)")
    # no block is a complete program: one block is still the answer - the last python-tagged one
    helper = fence("def solve(a, b):\n    return a + b\n")
    cands, note = g.answer_candidates(T_IO, helper + "\n" + fence("2 3\n", ""))
    check(cands == ["def solve(a, b):\n    return a + b\n"] and "no blocks that are a complete program" in note, f"the last python block, alone ({cands!r}, {note!r})")
    check(ok(T_IO, IO_GOOD) and not ok(T_IO, IO_BAD), "no fences at all: the whole text is the program, as before")

# The long-context shape: the test ships a whole module as its preamble, the asserts call some of its
# functions, one of them is wrong and the answer is its corrected definition.
T_MOD = {"id": "st_module", "verify_type": "python", "lang": "python",
         "preamble": "def f1(n):\n    return n * 2 + 1\n\ndef f2(n):\n    return n * 3 + 5\n\ndef f3(n):\n    return n * 4 + 2\n",
         "asserts": "assert f1(7) == 15, 'f1 wrong'\nassert f2(7) == 23, 'f2 wrong'\nassert f2(0) == 2, 'f2 wrong at n=0'\n"}
F2_FIX = "def f2(n):\n    return n * 3 + 2\n"
F2_BUG = "def f2(n):\n    return n * 3 + 5\n"
F2_WRONG = "def f2(n):\n    return n * 3 + 9\n"

@test
def h8_a_test_whose_preamble_defines_the_tested_names_is_graded_on_the_last_replacement():
    fix, wrong, bug = fence(F2_FIX), fence(F2_WRONG), fence(F2_BUG)
    check(ok(T_MOD, fix) and not ok(T_MOD, wrong) and not ok(T_MOD, bug), "(the fixture: only the fix passes)")
    passed, reason = g.grade_one(T_MOD, fix + "\n\nOr perhaps:\n" + wrong)
    check(not passed, "the right fix followed by a different, wrong one must FAIL (any of up to four blocks used to pass)")
    check("last of 2 blocks" in reason and "f2 wrong" in reason, f"the reason should say which block was graded: {reason}")
    check(g.required_names(T_MOD) == () and g.replaced_names(T_MOD) == ("f1", "f2"), "the asserts call f1 and f2, both from the preamble; f3 is not called")
    check(g.replaced_names(T_PY) == () and g.replaced_names(dict(T_MOD, asserts="assert f1(7 ==")) == (), "no preamble / asserts that do not parse: nothing")
    check(ok(T_MOD, wrong + "\n\nCorrected:\n" + fix), "a wrong fix followed by the right one passes, as before")
    check(ok(T_MOD, bug + "\nThe constant is wrong. Corrected:\n" + fix), "the buggy function quoted, then its fix: the usual shape of a passing corpus answer")
    check(not ok(T_MOD, fix + "\n\nOr is it f1?\n" + fence("def f1(n):\n    return n * 2 + 8\n")), "a second guess at ANOTHER function the test calls is a version too")
    # blocks that define none of the functions the test calls are not versions of the answer
    for name, tail in (("the failing asserts quoted back", fence("assert f1(7) == 15, 'f1 wrong'\nassert f2(7) == 23, 'f2 wrong'\n")),
                       ("a calculation", fence("7 * 3 + 2 = 23\n", "")),
                       ("a call", fence("print(f2(7))\n")),
                       ("a function the test does not call", fence("def f3(n):\n    return n * 4 + 3\n")),
                       ("asserts + output", fence("assert f2(7) == 23\n") + "\n" + fence("23\n", ""))):
        check(ok(T_MOD, fix + "\n\nCheck:\n" + tail), f"correct fix followed by {name}")
        check(not ok(T_MOD, wrong + "\n\nCheck:\n" + tail), f"wrong fix followed by {name}")
    many = wrong + "\nNo. The fix:\n" + fix + "".join("\nCheck %d:\n" % i + fence("assert f2(%d) == %d\n" % (i, 3 * i + 2)) for i in range(4))
    check(ok(T_MOD, many), "the fix is graded however many assert blocks follow it")
    whole = fence(T_MOD["preamble"].replace("n * 3 + 5", "n * 3 + 2"))
    check(ok(T_MOD, whole), "the whole module returned with the fix in it")
    # no block defines a function the test calls: one block is still the answer - the last one
    cands, note = g.answer_candidates(T_MOD, fence("def f3(n):\n    return n * 4 + 3\n") + "\n" + fence("assert f2(7) == 23\n"))
    check(cands == ["assert f2(7) == 23\n"] and "no blocks that define a function the test calls" in note, f"the last block, alone ({cands!r}, {note!r})")
    check(ok(T_MOD, F2_FIX) and not ok(T_MOD, F2_WRONG), "no fences at all: the whole text is the code, as before")
    # The price, stated: the fix followed by a quote of the ORIGINAL definition is graded on the
    # quote - it is the last definition of the function in the answer. No passing corpus answer
    # has the shape (measured 2026-12-06: all 236 passing long-context rows pass on their LAST
    # block of this kind).
    check(not ok(T_MOD, fix + "\n\nFor reference, the original was:\n" + bug), "(known limit, same as for python tests with a symbol of their own)")


# Review of the second-audit pass, 2026-12-06. h9 fails on the grader as that pass left it (the copy the
# review read); h10 states what the rule costs and fails only where a limit moved.
@test
def h9_a_dialect_or_an_interpreter_of_the_language_is_the_language():
    # A final version in a block tagged mysql, postgresql or pypy3 was "a block in another language":
    # not a version, so an EARLIER block tagged sql / python was graded in its place. That kept "a
    # correct draft rescues a wrong final version" alive for such answers, and lost the answer the
    # other way round. No corpus answer carries such a tag (measured 2026-12-06).
    q, bad = fence(SQL_GOOD, "sql"), fence(SQL_BAD, "sql")
    for tag in ("mysql", "postgresql", "MySQL", "tsql", "sqlite3"):
        check(not ok(T_SQL, q + "\n\nFinal:\n" + fence(SQL_BAD, tag)), f"a right query, then a different wrong one tagged {tag}: the last query is the answer")
        check(ok(T_SQL, bad + "\n\nFinal:\n" + fence(SQL_GOOD, tag)), f"a wrong query, then the right one tagged {tag}: the last query is the answer")
    p, pbad = fence(IO_GOOD), fence(IO_BAD)
    for tag in ("pypy3", "pypy", "PyPy3", "py", "python3"):
        check(not ok(T_IO, p + "\n\nFinal:\n" + fence(IO_BAD, tag)), f"a right program, then a different wrong one tagged {tag}: the last program is the answer")
        check(ok(T_IO, pbad + "\n\nFinal:\n" + fence(IO_GOOD, tag)), f"a wrong program, then the right one tagged {tag}: the last program is the answer")
    is_q, is_p = g._is_query, g._is_program
    check(is_q("mysql", "SELECT 1") and is_q("postgresql", "WITH c(x) AS (SELECT 1) SELECT x FROM c") and is_q("mariadb", "VALUES (1)"), "a query under a dialect's tag")
    check(is_p("pypy3", IO_GOOD, True) and is_p("pypy", IO_GOOD, True), "a program under an interpreter's tag")
    check(not is_q("python", "SELECT 1") and not is_q("text", "SELECT 1") and not is_q("bash", "SELECT 1")
          and not is_p("cpp", IO_GOOD, True) and not is_p("sql", IO_GOOD, True) and not is_p("text", IO_GOOD, True),
          "another language is still another language")
    check(not is_q("mysql", "SHOW TABLES") and not is_q("postgresql", "CREATE TABLE t(x int);\nSELECT 1"), "a dialect tag does not make a query of a block that is none")
    # The last resort - no block is a version - is "the last block TAGGED WITH THE LANGUAGE, else the
    # last block". It knew the exact tags sql / python only, the versions above py, python3, sqlite, ...:
    # one half of the rule took a block for the language, the other half did not.
    odd = "Query:\n" + SQL_GOOD + "\n"                              # a fence that opens with prose: not a query
    for tag in ("sql", "sqlite", "sqlite3", "postgresql", "SQL"):
        cands, note = g.answer_candidates(T_SQL, fence(odd, tag) + "\n\nResult:\n" + fence(SQL_RESULT, ""))
        check(cands == [odd] and "no blocks that are a query" in note, f"sqlite, no query block: the last block tagged {tag} outranks the later untagged one ({cands!r})")
    helper = "def solve(a, b):\n    return a + b\n"                # no complete program in the answer
    unseen = "def _impl(a, b):\n    return a + b\nglobals()['add'] = _impl\n"     # no block "defines add"
    for tag in ("python", "py", "python3", "pypy3", "Python"):
        cands, note = g.answer_candidates(T_IO, fence(helper, tag) + "\n\nInput:\n" + fence("2 3\n", ""))
        check(cands == [helper] and "no blocks that are a complete program" in note, f"stdio, no program: the last block tagged {tag} outranks the later untagged one ({cands!r})")
        check(ok(T_PY, fence(unseen, tag) + "\nOutput:\n" + fence("5\n", "")), f"python, no defining block: the last block tagged {tag} is graded, not the output block after it")
    check(g.answer_candidates(T_SQL, fence(odd, "") + "\n" + fence(SQL_RESULT, ""))[0] == [SQL_RESULT], "nothing tagged with the language: the last block, as before")
    check(g.answer_candidates(T_SQL, fence(odd, "sql") + "\n" + fence(SQL_RESULT, "text"))[0] == [odd], "a block tagged with another language does not displace it")
    check(g.answer_candidates(T_IO, fence("2 3\n", "text"))[0] == ["2 3\n"] and g.answer_candidates(T_IO, "no fence at all")[0] == ["no fence at all"],
          "one block of whatever kind / no block: graded as it stands, as before")
    # one stray marker (an opening fence glued to the end of a block): still one block, and the same one
    glued = "```\n5\n```python\n" + helper + "```"
    check(g.answer_candidates(T_IO, glued)[0] == [helper], "a tagged block found only by the scan for the language's tag is the last block of the language")
    # extract_code_candidates must not change with any of this: answer_candidates calls it under every
    # setting of ANSWER_BLOCK_RULE. (v2/longctx_code/checker.py called it too until the third report of
    # the auditor; it now calls answer_text, answer_candidates, dedent_block and run_python.)
    check(g.extract_code_candidates(fence(helper, "py") + "\n" + fence("2 3\n", ""), "python") == ["2 3\n", helper],
          "extract_code_candidates itself is unchanged: it knows the exact tag only")


T_HELPER = {"id": "st_helper", "verify_type": "python", "lang": "python",
            "preamble": "def helper(n):\n    return n + 5\n\ndef f1(n):\n    return n * 2 + 1\n\ndef f2(n):\n    return helper(n * 3)\n",
            "asserts": "assert f1(7) == 15\nassert f2(7) == 23\nassert f2(0) == 2\n"}

@test
def h10_what_the_last_version_costs_stated():
    # The limits of "the last block that is a version of the answer", beyond those stated in h4, h7
    # and h8. Found by the review of 2026-12-06 with synthetic answers. The corpus holds no instance
    # of any of them (that day: every sqlite answer with more than one query block, every stdio
    # answer and every long-context answer with more than one defining block was read), and each one
    # is either a FAIL where the rule before passed on an earlier block, or a PASS that the rule
    # before gave as well - none is a new PASS. A change in any of these verdicts is a change of the
    # rule and has to be measured on the corpus like one.
    q = fence(SQL_GOOD, "sql")
    # sqlite: a later block that is A query, or looks like one, but is not THE query
    check(not ok(T_SQL, q + "\n\nThe inner part of it:\n" + fence("SELECT x FROM t ORDER BY x DESC", "sql")),
          "(limit) a part of the query quoted again in the explanation is the last query block")
    check(not ok(T_SQL, q + "\n\n" + fence("With this query the largest x is returned.", "")), "(limit) an untagged block of prose that begins with the word With")
    check(not ok(T_SQL, q + "\n\n" + fence("Values: 3", "")), "(limit) an untagged block of output that begins with the word Values")
    check(not ok(T_SQL, q + "\n\nOn MySQL, lock the rows as well:\n" + fence("SELECT MAX(x) FROM t FOR UPDATE;", "mysql")),
          "(limit, the price of h9) the SQLite query followed by a variant for another database is graded on the variant")
    # sqlite: a final version that does not BEGIN as a query is not seen as one - the query above it is
    # graded. What is left of "a correct draft rescues a wrong final version".
    for name, final in (("an EXPLAIN of it", "EXPLAIN " + SQL_BAD),
                        ("a view and a query on the view", "CREATE VIEW v AS SELECT MIN(x) AS m FROM t;\nSELECT m FROM v;"),
                        ("a line of a shell session", "sqlite> " + SQL_BAD)):
        check(ok(T_SQL, q + "\n\nFinal:\n" + fence(final, "sql")), f"(limit) a right query, then a wrong final version written as {name}: the earlier query is graded")
    # stdio: a later block that is A complete program, but not the answer
    p = fence(IO_GOOD)
    check(not ok(T_IO, p + "\n\nA brute force to test it against:\n" + fence(IO_BAD)), "(limit) an auxiliary program after the answer is the last complete program")
    check(not ok(T_IO, p + "\n\nUsage:\n" + fence("# echo the input\nprint(input())\n")), "(limit) so is any later snippet that reads and prints")
    # the long-context shape: a later block that defines ANOTHER function the test calls
    fix = fence(F2_FIX)
    check(not ok(T_MOD, fix + "\n\nf1 stays as it is:\n" + fence("def f1(n):\n    return n * 2 + 1\n")),
          "(limit) the fix, then another called function restated - correctly - is graded on the restated function alone")
    check(not ok(T_MOD, fix + "\n\n" + fence("def f1(n):\n    return n * 2 + 1\n") + "\n\n" + fence("assert f2(7) == 23\n")), "(the same, with the test quoted after it)")
    # a module whose tested function delegates to a helper: the fix is in a function the asserts do not
    # call. (Neither long-context module has the shape: none of their 900 functions calls anything -
    # selftest_descriptions.py b9 checks that.)
    hfix = fence("def helper(n):\n    return n + 2\n")
    check(g.replaced_names(T_HELPER) == ("f1", "f2"), "(the fixture: the asserts call f1 and f2, the bug is in helper)")
    check(ok(T_HELPER, hfix), "the fix of the helper, alone: one block, graded as it stands")
    check(not ok(T_HELPER, hfix + "\n\nThe test:\n" + fence("assert f2(7) == 23\n")),
          "(limit) the fix of the helper, then the asserts quoted back: no block defines a called function, so the LAST block is graded")
    check(not ok(T_HELPER, fence("def f1(n):\n    return n * 2 + 9\n") + "\nNo - the bug is in helper:\n" + hfix),
          "(limit) a wrong guess at a called function, then the right fix of the helper: the block that defines a called function is graded")


@test
def h11_a_block_that_only_outlines_the_solution_is_not_a_version_of_it():
    # Third external review, question 3. Under the one-answer rule the LAST block that defines the
    # tested names is graded - and an interface summary written after the solution
    # ("def add(a, b): ...") defines them. It displaced the real version and the cell failed on a
    # block that implements nothing. Such an outline is not a version of the solution.
    # Measured on the corpus, 2026-12-06 (4,557 python answers with a delivered text): 4 hold a
    # block that only outlines the solution; in none of them does the outline stand after a real
    # version, so no stored verdict changes (one row is graded on another block and fails on both:
    # antares-1b t04, whose only blocks that name both functions are two copies of an outline).
    outlines = [("an ellipsis", "def add(a, b): ...\n"),
                ("pass", "def add(a, b):\n    pass\n"),
                ("a docstring", 'def add(a, b):\n    """Return the sum of a and b."""\n'),
                ("a docstring and an ellipsis", 'def add(a: int, b: int) -> int:\n    """Return the sum."""\n    ...\n'),
                ("raise NotImplementedError", "def add(a, b):\n    raise NotImplementedError\n"),
                ("raise NotImplementedError(...)", "def add(a, b):\n    raise NotImplementedError('left as an exercise')\n"),
                ("an outline next to other code", "import math\n\ndef add(a, b): ...\n\nprint('see above for the body')\n")]
    for name, outline in outlines:
        resp = fence(GOOD) + "\n\nIts interface, for reference:\n" + fence(outline)
        passed, reason = g.grade_one(T_PY, resp)
        check(passed, f"[{name}] the solution, then an outline of it: the solution is the answer ({reason})")
        check("not counted: 1 later block that only outlines the solution" in reason, f"[{name}] the reason says that the graded block is not the last one: {reason}")
        wrong = resp.replace("a + b", "a - b")
        passed, reason = g.grade_one(T_PY, wrong)
        check(not passed and "not counted: 1 later block" in reason, f"[{name}] a WRONG solution, then an outline: fails on the solution, and says so ({passed} {reason})")
        check(g.answer_candidates(T_PY, resp)[0] == [GOOD], f"[{name}] exactly one block is run: the real version")
        check(ok(T_PY, fence(outline) + "\nThe implementation:\n" + fence(GOOD)), f"[{name}] outline first, then the solution: passes, as before")
        check(not ok(T_PY, fence(outline)), f"[{name}] an answer that holds nothing but the outline fails")
        check(not ok(T_PY, fence(BAD) + "\nSkeleton:\n" + fence(outline) + "\nSkeleton again:\n" + fence(outline)), f"[{name}] two outlines after a wrong version")
    two = fence(GOOD) + "\n" + fence("def add(a, b): ...\n") + "\n" + fence("def add(a, b):\n    pass\n")
    check("not counted: 2 later blocks that only outline the solution" in g.grade_one(T_PY, two)[1], "the remark counts the outlines")
    # a class: an outline when every method is one
    t_cls = {"id": "st_cls", "verify_type": "python", "lang": "python", "asserts": "c = Counter()\nc.bump()\nassert c.n == 1"}
    real = "class Counter:\n    def __init__(self):\n        self.n = 0\n    def bump(self):\n        self.n += 1\n"
    for name, outline in (("methods with an ellipsis", "class Counter:\n    def __init__(self): ...\n    def bump(self): ...\n"),
                          ("class body is an ellipsis", "class Counter: ...\n"),
                          ("annotations and docstrings", 'class Counter:\n    """Counts."""\n    n: int\n    def bump(self) -> None:\n        """Add one."""\n')):
        check(ok(t_cls, fence(real) + "\nInterface:\n" + fence(outline)), f"[{name}] a class outline after the class does not displace it")
        check(not ok(t_cls, fence(real.replace("+= 1", "+= 2")) + "\nInterface:\n" + fence(outline)), f"[{name}] ... and does not rescue a wrong class")
    # What is NOT an outline - narrow on purpose: whatever might still be an implementation stays a
    # version, is graded as the last one, and fails as it did before.
    still_versions = [("a body that returns", "def add(a, b):\n    return None\n"),
                      ("a decorated definition (the decorator may supply the behaviour)", "import functools\n@functools.lru_cache\ndef add(a, b): ...\n"),
                      ("a syntax error: no tree, no way to tell a body from a placeholder", "def add(a, b): ...\n    return a +\n"),
                      ("an assignment", "add = None\n"),
                      ("a body with a statement besides the placeholder", "def add(a, b):\n    print('todo')\n    ...\n")]
    for name, block in still_versions:
        passed, reason = g.grade_one(T_PY, fence(GOOD) + "\nFinal:\n" + fence(block))
        check(not passed and "not counted" not in reason, f"[{name}] is still the final version of the solution: {passed} {reason}")
    base = "class Base:\n    def __init__(self):\n        self.n = 0\n    def bump(self):\n        self.n += 2\n\nclass Counter(Base):\n    pass\n"
    check(not ok(t_cls, fence(real) + "\nFinal, restructured:\n" + fence(base)), "a class that inherits its behaviour is not an outline: it is the final (here wrong) version")
    check(ok(t_cls, fence(real.replace("+= 1", "+= 2")) + "\nFinal:\n" + fence(base.replace("+= 2", "+= 1"))), "... and when it is right, it passes")
    # two tested names: an outline is a block in which EVERY one of them is a placeholder
    both = fence(INC + "\n" + DEC)
    check(ok(T_TWO, both + "\nSignatures:\n" + fence("def inc(x): ...\n\ndef dec(x): ...\n")), "both names outlined: not a version")
    mixed = "def inc(x):\n    return x + 1\n\ndef dec(x): ...\n"
    passed, reason = g.grade_one(T_TWO, both + "\nA variant of inc (dec as above):\n" + fence(mixed))
    check(not passed and "last of 2 blocks" in reason, f"one name implemented, the other outlined: still the last version, and it fails on the outline ({passed} {reason})")
    # the long-context shape: the answer replaces a function of the module the test ships
    pre = dict(T_PY, preamble="def add(a, b):\n    return a - b\n\ndef other(x):\n    return x\n")
    check(ok(pre, fence(GOOD) + "\nThe signature stays:\n" + fence("def add(a, b): ...\n")), "long-context shape: an outline of the fixed function does not displace the fix")
    check(not ok(pre, fence("def add(a, b): ...\n")), "long-context shape: the outline alone fails")
    # helpers
    o = g._outlined_names
    check(o("def f(): ...\ndef g():\n    return 1\nclass A: pass\n") == {"f", "A"}, "per name")
    check(o("def f(): ...\ndef f():\n    return 1\n") == set() and o("def f():\n    return 1\ndef f(): ...\n") == {"f"}, "the LAST definition of a name in the block decides")
    check(o("def f(): ...\nf = make()\n") == set(), "an assignment after the outline binds the name to something else")
    check(o("if True:\n    def f(): ...\n") == {"f"} and o("def outer():\n    def f(): ...\n    return f\n") == set(), "module level, as for _defined_names")
    # the older settings of the rule do not know outlines: they keep reproducing the old rules
    g.ANSWER_BLOCK_RULE = "last-definition"
    try:
        check(not ok(T_PY, fence(GOOD) + "\nInterface:\n" + fence("def add(a, b): ...\n")), "'last-definition': the outline is graded as the last definition, as it was")
    finally:
        g.ANSWER_BLOCK_RULE = "one-answer"


# ---- I. why a generation did not finish (scoring.stop_kind) -----------------------------------
ABORTED = {"tier": "new", "ok_http": True}                                    # text, no token statistics, no done_reason
LENGTH = {"tier": "new", "ok_http": True, "eval_count": 9000, "done_reason": "length", "meta": {"num_predict": 20000}}

@test
def i1_an_engine_abort_is_unfinished_and_says_so():
    # 21 coding rows: the engine aborted mid-generation (Ollama's repeat guard, a dead runner). They
    # carry no eval_count, so "eval_count >= budget" never saw them; two passed on a draft in their
    # reasoning. scoring.is_truncated now covers them - and the reason must not call it a token cap.
    cot = ("The user wants add(a, b). Draft:\n" + fence(GOOD) + "\nNow let me check s = '" + "1" * 400)
    passed, reason = g.grade_one(T_PY, cot, dict(ABORTED, response=cot))
    check(not passed and "no delivered answer" in reason, f"an aborted generation that was still reasoning delivered nothing: {passed} {reason}")
    check("abort" in reason and "token cap" not in reason, f"the reason must name the engine abort, not the token cap: {reason}")
    passed, reason = g.grade_one(T_PY, cot, dict(LENGTH, response=cot))
    check(not passed and "length" in reason and "token cap" not in reason, f"done_reason length: {reason}")
    passed, reason = g.grade_one(T_PY, cot, dict(TRUNCATED, response=cot))
    check(not passed and "token cap" in reason, f"the token cap: {reason}")
    check(ok(T_PY, cot, dict(FINISHED, response=cot)), "the same text, finished by the model, is graded as before")
    for row in (ABORTED, LENGTH):
        done = "plan\n</think>\n" + fence(GOOD) + "\n\nExplanation: it adds the two argu"
        check(ok(T_PY, done, dict(row, response=done)), "an answer delivered before the stop stands, whatever stopped the generation")
        tagged = "<think>\nDraft:\n" + fence(GOOD) + "\nHmm, let me re-check the"
        passed, reason = g.grade_one(T_PY, tagged, dict(row, response=tagged))
        check(not passed and "no delivered answer" in reason, f"unfinished inside an open reasoning block: nothing delivered ({reason})")

@test
def i2_text_with_a_zero_token_count_is_an_engine_abort():
    # Second audit, 2026-12-06 (finding 7): a runner that writes eval_count 0 instead of null for a
    # generation the engine aborted. scoring.py used to call such a row unusable - a stand failure,
    # skipped in favour of a later row; it is now an answer attempt that did not finish
    # (scoring.is_aborted). The grader reads the stop from scoring.stop_kind, so it follows; the
    # reason has to name it. (No corpus row has the shape; the rule is there so that none slips by.)
    zero = dict(ABORTED, eval_count=0)
    check(g.scoring.stop_kind(dict(zero, response="x")) == "aborted" and g.scoring.is_usable(dict(zero, response="x")),
          "(the scoring.py next to the grader must be the version of 2026-12-06 or later)")
    cot = "The user wants add(a, b). Draft:\n" + fence(GOOD) + "\nNow let me check s = '" + "1" * 400
    passed, reason = g.grade_one(T_PY, cot, dict(zero, response=cot))
    check(not passed and "no delivered answer" in reason, f"text + eval_count 0, still reasoning: nothing was delivered ({passed} {reason})")
    check("unfinished: the engine aborted the generation" in reason, f"the reason names the abort: {reason}")
    for row, wording in ((ABORTED, "unfinished: the engine aborted the generation"), (LENGTH, "unfinished: the engine stopped it with done_reason length"),
                         (TRUNCATED, "unfinished: cut at the token cap")):
        check(wording in g.grade_one(T_PY, cot, dict(row, response=cot))[1], f"the three ways of not finishing are worded alike: {wording}")
    done = "plan\n</think>\n" + fence(GOOD) + "\n\nExplanation: it adds the two argu"
    check(ok(T_PY, done, dict(zero, response=done)), "an answer delivered before the abort stands")
    check(not ok(T_PY, done.replace("a + b", "a - b"), dict(zero, response=done)), "... and a wrong one stays wrong")
    check(ok(T_PY, cot, dict(zero, done_reason="stop", response=cot)), "a zero count WITH a stop reason is a generation the engine ended: graded as finished")
    for t, right in ((T_SQL, fence(SQL_GOOD, "sql")), (T_IO, fence(IO_GOOD)), (T_PROJ, fence(PROJ_GOOD)), (T_HTML, fence(HTML_GOOD, "html"))):
        draft = "Thinking about it.\n" + right + "\nBut wait, let me re-check the"
        passed, reason = g.grade_one(t, draft, dict(zero, response=draft))
        check(not passed and "aborted" in reason, f"{t['id']}: the same rule for every kind of test ({passed} {reason})")


# ---- J. a finished response that never closes its reasoning tag -------------------------------
OPENINGS = ["<think>\n", "<Thinking>\n", "<|channel>thought\n", "<seed:think>", "<ifm|think>\n", "<|content_thinking|>",
            "<|channel|> analysis<|message|> ", " to=self<|message|>"]

@test
def j1_finished_with_an_unclosed_tag_the_text_after_it_is_the_answer():
    # TwIL-LM3 opens every response with <think> and never closes it; the model stopped by itself,
    # so what follows the tag is what it delivered. The tag used to stay in the graded text, where
    # it broke unfenced code ("<think>" is not Python) - a penalty for a missing closing tag.
    for op in OPENINGS:
        resp = op + GOOD
        passed, reason = g.grade_one(T_PY, resp, dict(FINISHED, response=resp))
        check(passed, f"[{op.strip()}] unfenced code after an unclosed opening tag, finished: {reason}")
        check(ok(T_PY, resp), f"[{op.strip()}] two-argument call: nothing is known about the stop, same rule")
        check(not ok(T_PY, op + BAD, dict(FINISHED, response=op + BAD)), f"[{op.strip()}] wrong code stays wrong")
        check(g.answer_text(op + "ANSWER") == "ANSWER", f"[{op.strip()}] the tag (and Gemma's channel name) is not answer text")
        fenced = op + "Here it is:\n" + fence(GOOD)
        check(ok(T_PY, fenced, dict(FINISHED, response=fenced)) and not ok(T_PY, fenced.replace("a + b", "a - b")), f"[{op.strip()}] fenced answer after the tag")
        looping = op + "Let me think.\n" + ("I'll output this.\n" + fence(GOOD) + "\nWait, let me double check.\n") * 6
        check(ok(T_PY, looping, dict(FINISHED, response=looping)), f"[{op.strip()}] finished after going round one block: still its answer")
        for row in (TRUNCATED, ABORTED, LENGTH):
            passed, reason = g.grade_one(T_PY, fenced, dict(row, response=fenced))
            check(not passed and "no delivered answer" in reason, f"[{op.strip()}] the same text UNFINISHED: no delivered answer ({reason})")
            passed, reason = g.grade_one(T_PY, looping, dict(row, response=looping))
            check(not passed and "no delivered answer" in reason,
                  f"[{op.strip()}] UNFINISHED inside the open block, whatever it ends replaying (c6b): no delivered answer ({passed} {reason})")
    check(ok(T_PROJ, "<think>\n" + PROJ_GOOD) and ok(T_SQL, "<think>\n" + SQL_GOOD) and ok(T_IO, "<think>\n" + IO_GOOD), "project, sqlite, stdio: same rule")

@test
def j2_where_the_open_block_begins_and_what_is_in_front_of_it():
    # The same rule as response_norm.delivered_text(), which the text and reasoning graders call.
    at = g.answer_text
    check(at("<think>a<think>b") == "a<think>b", "the block opens at the FIRST opening tag; a later one is text inside it")
    # (changed on 2026-12-11, external audit 6.1: text in front of the open block is the answer - it was "Y")
    check(at("cot</think>X<think>Y") == "X", "after the last closing tag, text and then an opening tag that is never closed: the text")
    check(at("cot</think><think>Y") == "Y", "... with nothing in front of the open block: what is inside it")
    check(at("X<think>") == "X" and at("X<|channel>thought\n") == "X", "nothing after the tag: the tag is stray markup, the text in front of it is the answer")
    check(ok(T_PY, fence(GOOD) + "\n<think>") and not ok(T_PY, fence(BAD) + "\n<think>\n"), "... graded as such")
    # Until the external audit of 2026-12-11 (6.1) the open block won: the two checks below were
    # "not ok" - a second thought after the answer replaced it, unlike response_norm.delivered_text.
    resp = fence(GOOD) + "\n<think>\nor maybe this instead:\n" + fence(BAD)
    check(ok(T_PY, resp, dict(FINISHED, response=resp)), "finished inside a re-opened block: the answer in front of it stands")
    check(ok(T_PY, resp, dict(TRUNCATED, response=resp)), "(unfinished, rule 2: the open block is dropped and the delivered answer stands)")
    check(not ok(T_PY, fence(BAD) + "\n<think>\nor maybe this instead:\n" + fence(GOOD)), "... and a wrong answer is not rescued by the block behind it")
    musing = fence(GOOD) + "\n<think>\nHmm, should negative numbers be rejected? No."
    check(ok(T_PY, musing, dict(FINISHED, response=musing)), "an open block with text in it does not replace what stands in front of it")
    for same in (fence(GOOD), GOOD, "Here you go:\n" + fence(GOOD) + "\nDone.", "x<|channel|>finally<|message|>y"):
        check(at(same) == same, "no reasoning tag at all: the response is graded whole")


# ---- K. hardening: process tree, pass marker, sandbox clean-up, output, stdin -----------------
def _heartbeat_code(beat, seconds, how):
    """Model-style code that starts a process which appends to `beat` every 0.1 s for `seconds`."""
    child = ("import time\nt = time.time()\n"
             f"while time.time() - t < {seconds}:\n"
             f"    open({beat!r}, 'a').write('x')\n    time.sleep(0.1)\n")
    start = {"inherits the output pipe": "subprocess.Popen([sys.executable, '-c', CHILD])",
             "detached, own streams": "subprocess.Popen([sys.executable, '-c', CHILD], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, "
                                      "stderr=subprocess.DEVNULL, creationflags=0x00000008 | 0x00000200 if os.name == 'nt' else 0)"}[how]
    return (f"import os, subprocess, sys, time\nCHILD = {child!r}\n{start}\n"
            f"while not os.path.exists({beat!r}):\n    time.sleep(0.05)\n")

def _beats(beat):
    return os.path.getsize(beat) if os.path.exists(beat) else 0

def _stopped(beat):
    """The heartbeat file has stopped growing (the process that writes it is dead)."""
    a = _beats(beat); time.sleep(1.0); b = _beats(beat); time.sleep(0.5)
    return a > 0 and a == b == _beats(beat)

@test
def k1_the_time_limit_ends_the_whole_process_tree():
    # Security review 2026-12-05: the limit killed only the direct child. A process it had started
    # lived on, and if it had inherited the output pipe the grader waited for IT (8.2 s under a
    # 3 s limit; for ever, for a descendant that never exits). LIFE is how long the grandchild
    # would live and hold the pipe; the bounds below are far from both ends so that a busy host
    # cannot blur them (limit 4 s, return required within 25 s, grandchild alive for 60 s).
    LIFE = 60
    for how in ("inherits the output pipe", "detached, own streams"):
        beat = os.path.join(OUT, "beat_timeout_%d.txt" % len(how))
        code = _heartbeat_code(beat, LIFE, how) + "while True:\n    time.sleep(0.1)\n" + GOOD
        t0 = time.time()
        passed, reason = g.run_python(code, T_PY["asserts"], timeout=4)
        took = time.time() - t0
        check(not passed and reason.startswith("timeout"), f"[{how}] the program never ends: {passed} {reason}")
        check(took < 25, f"[{how}] the time limit must bound the wait: returned after {took:.1f}s under a 4 s limit")
        check(_stopped(beat), f"[{how}] a process started by the program survived the time limit")
        os.remove(beat)

@test
def k1b_a_process_left_behind_does_not_outlive_the_program():
    LIFE = 60
    for how in ("inherits the output pipe", "detached, own streams"):
        beat = os.path.join(OUT, "beat_exit_%d.txt" % len(how))
        t0 = time.time()
        passed, reason = g.run_python(_heartbeat_code(beat, LIFE, how) + GOOD, T_PY["asserts"], timeout=40)
        took = time.time() - t0
        check(passed, f"[{how}] the program itself is correct and exits: {reason}")
        check(took < 25, f"[{how}] the grader waited {took:.1f}s for a process the program left behind")
        check(_stopped(beat), f"[{how}] a process the program left behind is still running")
        os.remove(beat)
    beat = os.path.join(OUT, "beat_stdio.txt")
    prog = _heartbeat_code(beat, LIFE, "inherits the output pipe") + IO_GOOD
    t0 = time.time()
    passed, reason = g.grade_one(T_IO, fence(prog))
    check(passed and time.time() - t0 < 40 and _stopped(beat), f"stdio: same ({passed} {reason}, {time.time() - t0:.1f}s)")
    os.remove(beat)

@test
def k1c_the_job_cannot_be_left():
    if os.name != "nt":
        return
    # CREATE_BREAKAWAY_FROM_JOB (0x01000000) asks Windows to start a process OUTSIDE the job.
    # The job does not allow it: the call is refused inside the model's program. (Where the
    # selftest itself already runs inside a job that refuses breakaway - an IDE, a CI agent - the
    # call is refused under any grader; the check then guards, but does not discriminate.)
    beat = os.path.join(OUT, "beat_breakaway.txt")
    child = "open(%r, 'a').write('x')" % beat
    code = ("import subprocess, sys\n"
            f"CHILD = {child!r}\n"
            "try:\n"
            "    subprocess.Popen([sys.executable, '-c', CHILD], creationflags=0x01000000).wait()\n"
            "    escaped = True\n"
            "except OSError:\n"
            "    escaped = False\n"
            "assert not escaped, 'a process was started outside the job'\n" + GOOD)
    passed, reason = g.grade_one(T_PY, fence(code))
    time.sleep(0.5)
    check(passed and not os.path.exists(beat), f"breakaway from the job must be refused: {passed} {reason}")

@test
def k1d_the_tree_dies_with_the_grader():
    # KILL_ON_JOB_CLOSE: when the grading process itself is killed (a crashed worker, a closed
    # console), the last handle to the job closes and Windows ends every program it was running.
    # Here a second Python process plays the grader and is killed in the middle of an execution.
    if os.name != "nt":
        return
    beat = os.path.join(OUT, "beat_orphan.txt")
    code = (_heartbeat_code(beat, 60, "inherits the output pipe")
            + "t0 = time.time()\nwhile time.time() - t0 < 60:\n    time.sleep(0.1)\n")
    helper = ("import importlib.machinery, importlib.util, sys\n"
              f"sys.path.insert(0, {HERE!r})\n"
              f"ldr = importlib.machinery.SourceFileLoader('grader_killed', {gpath!r})\n"
              "g = importlib.util.module_from_spec(importlib.util.spec_from_loader('grader_killed', ldr))\n"
              "ldr.exec_module(g)\n"
              f"g.run_python({code!r}, 'assert True', timeout=120)\n")
    p = subprocess.Popen([sys.executable, "-B", "-c", helper], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        t0 = time.time()
        while not os.path.exists(beat) and time.time() - t0 < 60 and p.poll() is None:
            time.sleep(0.1)
        check(os.path.exists(beat), "the program under the helper grader never started")
    finally:
        p.kill()
        p.wait()
    stopped = _stopped(beat)
    for name in os.listdir(TMP):                    # the killed grader could not remove its sandbox
        if name.startswith("bench_grade_"):
            for _ in range(20):
                shutil.rmtree(os.path.join(TMP, name), ignore_errors=True)
                if not os.path.exists(os.path.join(TMP, name)):
                    break
                time.sleep(0.25)
    os.remove(beat)
    check(stopped, "programs started by a grader that was killed are still running")

def _host_failure(t, resp):
    """What grade_one does when the HOST cannot set the execution up: ("raised", message) for a
    LauncherError - the only acceptable outcome -, else ("verdict", passed, reason)."""
    try:
        return ("verdict",) + tuple(g.grade_one(t, resp))
    except getattr(g, "LauncherError", ()) as e:
        return ("raised", str(e))


def _three_paths(mark):
    return [("python", T_PY, fence(mark + GOOD)), ("stdio", T_IO, fence(mark + IO_GOOD)),
            ("project", T_PROJ, fence("# file: calc.py\n" + mark + GOOD))]


@test
def k1e_a_host_that_cannot_set_an_execution_up_is_not_a_verdict():
    # No silent fallback to the old, weaker limit: if the Job Object cannot be set up, the program
    # is not started.
    # And that is not a verdict about the model (review of the third-audit pass, 2026-12-07): until
    # then the cell FAILED with a reason "runner-error: ...", which master_table.py cached and
    # published like any failing answer - on a host where the launcher cannot work at all, a table
    # of zeros. grade_one now raises LauncherError; master_table.py records an exception of the
    # grader as a crash of that row: reported, not cached, and its report builders refuse a table
    # that holds one.
    if os.name != "nt":
        return
    witness = os.path.join(OUT, "ran_without_a_job.txt")
    mark = "open(%r, 'w').write('x')\n" % witness
    saved = g._WIN
    g._WIN = False                                  # as if the Job Object calls could not be loaded
    try:
        outcomes = [(name, _host_failure(t, resp)) for name, t, resp in _three_paths(mark)]
    finally:
        g._WIN = saved
    for name, out in outcomes:
        check(out[0] == "raised" and "Job Object" in out[1], f"[{name}] no Job Object: LauncherError that names the cause, not a verdict: {out}")
    check(not os.path.exists(witness), "the program was started although it could not be confined")
    check(os.listdir(TMP) == [], f"a sandbox was left behind: {os.listdir(TMP)}")
    # the other ways a host can fail before the program runs: no sandbox directory, no child process
    def no_temp(*a, **k):
        raise OSError(28, "No space left on device (simulated)")
    real = tempfile.mkdtemp
    tempfile.mkdtemp = no_temp
    try:
        outcomes = [(name, _host_failure(t, resp)) for name, t, resp in _three_paths(mark)]
    finally:
        tempfile.mkdtemp = real
    for name, out in outcomes:
        check(out[0] == "raised" and "sandbox" in out[1] and "simulated" in out[1], f"[{name}] no sandbox directory: LauncherError, not a verdict: {out}")

    class NoProcess:
        def __init__(self, *a, **k):
            raise OSError(1455, "The paging file is too small (simulated)")
    real_popen, real_child = subprocess.Popen, getattr(g, "_TokenChild", None)
    subprocess.Popen = NoProcess
    if real_child is not None:
        g._TokenChild = NoProcess
    try:
        outcomes = [(name, _host_failure(t, resp)) for name, t, resp in _three_paths(mark)]
    finally:
        subprocess.Popen = real_popen
        if real_child is not None:
            g._TokenChild = real_child
    for name, out in outcomes:
        check(out[0] == "raised" and "cannot start the grading child" in out[1] and "simulated" in out[1],
              f"[{name}] the system refuses the child process: LauncherError, not a verdict: {out}")
    check(not os.path.exists(witness) and os.listdir(TMP) == [], f"... and nothing ran, nothing is left: {os.listdir(TMP)}")
    # ... and a file system that refuses the program file of a python or stdio test (a full disk)
    def full_disk(path, *a, **k):
        if os.path.basename(str(path)) in ("mut.py", "prog.py"):
            raise OSError(28, "No space left on device (simulated)")
        return open(path, *a, **k)
    g.open = full_disk                              # the module's own name `open`: shadows the builtin inside grader.py only
    try:
        outcomes = [(name, _host_failure(t, resp)) for name, t, resp in _three_paths(mark)[:2]]
    finally:
        del g.open
    for name, out in outcomes:
        check(out[0] == "raised" and "cannot write" in out[1] and "simulated" in out[1], f"[{name}] the program file cannot be written: LauncherError, not a verdict: {out}")
    check(not os.path.exists(witness) and os.listdir(TMP) == [], f"... and nothing ran, nothing is left: {os.listdir(TMP)}")
    # What the MODEL's text causes stays a verdict and never raises: code that cannot be encoded for
    # the file it is written to (a lone surrogate), and a project file named like the test runner's
    # own file but as a directory, so that the runner cannot be written.
    for name, t, resp in (("python", T_PY, fence("x = '\udc80'\n" + GOOD)), ("stdio", T_IO, fence("x = '\udc80'\n" + IO_GOOD)),
                          ("project", T_PROJ, fence("# file: calc.py\nx = '\udc80'\n" + GOOD)),
                          ("project, runner name taken", T_PROJ, fence("# file: _runtest.py/x.py\nX = 1\n") + "\n\n" + fence(PROJ_GOOD))):
        out = _host_failure(t, resp)
        check(out[0] == "verdict" and out[1] is False, f"[{name}] text the launcher cannot put to work is the model's failure - a failing verdict, no exception: {out}")
    check(ok(T_PY, fence(mark + GOOD)) and os.path.exists(witness), "(with the job available the same program runs and passes)")
    os.remove(witness)

@test
def k2_the_pass_marker_cannot_be_printed_blind():
    # The marker was the fixed string OK_VERIFIED: a program that printed it and exited 0 passed
    # asserts that cannot pass. It is random per execution now. (A program that READS its harness
    # can still find it - same interpreter; SECURITY.md says so. This stops the blind forgery.)
    forged = "import os, sys\nprint('OK_VERIFIED')\nsys.stdout.flush()\nos._exit(0)\n"
    check(not ok(T_PY, fence(forged + BAD)), "python: printing the fixed marker and exiting is not a pass")
    guarded = "if __name__ == '__main__':\n" + "".join("    " + ln + "\n" for ln in forged.splitlines())
    check(not ok(T_PY, fence(guarded + BAD)), "python (single-script retry): same")
    check(not ok(T_PROJ, fence("# file: calc.py\n" + forged + "def add(a, b):\n    return a * b\n")), "project: same")
    check(not ok(T_PY, fence("print('OK_VERIFIED')\n" + BAD)), "the marker on stdout does not outweigh a failing assert")
    check(ok(T_PY, fence("print('OK_VERIFIED')\n" + GOOD)) and ok(T_PROJ, fence(PROJ_GOOD)), "correct answers still pass")
    marks = {g._new_marker() for _ in range(200)}
    check(len(marks) == 200 and all(len(m) >= 32 + len("OK_VERIFIED") for m in marks), "a fresh, long random marker per execution")
    quiet = dict(T_PROJ, test_code="from app import total\nassert total([1, 2, 3]) == 6\nprint('OK_' + 'VERIFIED')\n")
    check(ok(quiet, fence(PROJ_GOOD)) and not ok(quiet, fence(PROJ_BAD)), "a project test that does not spell the marker literally keeps working (fixed marker)")
    noisy = "import sys\nsys.stdout.write('progress...')\n" + GOOD
    check(ok(T_PY, fence(noisy)), "output without a newline before the marker does not hide it")

@test
def k3_stale_sandboxes_are_removed_only_with_proof_of_ownership():
    def make(name, marker=None, age_days=0.0, as_file=False, base=None):
        p = os.path.join(base or TMP, name)
        if as_file:
            open(p, "w").write("x")
        else:
            os.makedirs(os.path.join(p, "cwd"))
            open(os.path.join(p, "cwd", "leftover.txt"), "w").write("x")
            if marker is not None:
                mp = os.path.join(p, g._SANDBOX_MARKER)
                if marker == "<dir>":
                    os.mkdir(mp)
                else:
                    with open(mp, "w", encoding="utf-8") as f:
                        f.write(marker)
                old = time.time() - age_days * 86400
                os.utime(mp, (old, old))
        old = time.time() - age_days * 86400
        os.utime(p, (old, old))
        return p
    text = g._SANDBOX_MARKER_TEXT
    ours_old = make("bench_grade_ours_old", text, 2)
    keep = [make("bench_grade_ours_fresh", text, 0),                      # may belong to a run in progress
            make("bench_grade_ours_23h", text, 23 / 24),
            make("bench_grade_no_marker_old", None, 30),                  # e.g. made by an older grader - or by anybody else
            make("bench_grade_other_text_old", "something else\n", 30),
            make("bench_grade_marker_is_a_dir", "<dir>", 30),
            make("selftest_other_prefix_old", text, 30),
            make("bench_grade_a_file", as_file=True)]
    # A junction with a sandbox name that points at a marked, day-old directory ELSEWHERE: the
    # sweep must not delete through it. (Two things stand in the way: the sweep skips links, and
    # shutil.rmtree refuses them. This guards the outcome; it cannot tell which of the two held.)
    elsewhere = make("junction_target", text, 30, base=ROOT)
    junction = os.path.join(TMP, "bench_grade_a_junction")
    try:
        import _winapi
        _winapi.CreateJunction(elsewhere, junction)
    except (ImportError, AttributeError, OSError):
        junction = None                              # not Windows, or junctions are not available
    try:
        removed = g._sweep_stale_sandboxes()
        check(removed == ["bench_grade_ours_old"] and not os.path.exists(ours_old), f"only the marked, day-old sandbox goes: removed {removed}")
        for p in keep:
            check(os.path.exists(p), f"{os.path.basename(p)} must never be deleted")
        check(os.path.exists(os.path.join(elsewhere, "cwd", "leftover.txt")) and os.path.exists(os.path.join(elsewhere, g._SANDBOX_MARKER)),
              "the sweep deleted a directory outside the temp directory through a junction")
        check(junction is None or os.path.lexists(junction), "the junction itself is not the sweep's to remove")
        # ... and the sweep runs by itself, once, before a process makes its first sandbox
        ours_old = make("bench_grade_ours_old2", text, 2)
        g._swept = False
        root, cwd = g._new_sandbox()
        check(not os.path.exists(ours_old) and g._swept, "the first sandbox of a process triggers the sweep")
        with open(os.path.join(root, g._SANDBOX_MARKER), encoding="utf-8") as f:
            check(f.read() == text, "every sandbox carries the marker")
        check(os.listdir(cwd) == [] and os.path.dirname(cwd) == root, "the marker is not in the program's working directory")
        g._remove_sandbox(root)
        check(not os.path.exists(root), "a sandbox is removed with its marker")
    finally:
        if junction and os.path.lexists(junction):
            os.rmdir(junction)                       # removes the junction, not what it points at
        for p in keep + [ours_old, elsewhere]:
            if os.path.isdir(p):
                shutil.rmtree(p, ignore_errors=True)
            elif os.path.exists(p):
                os.remove(p)

@test
def k4_runaway_output_is_bounded():
    # A program that prints without end used to grow the grader's own memory until the time limit.
    old = g.OUTPUT_LIMIT_BYTES
    g.OUTPUT_LIMIT_BYTES = 1024 * 1024
    try:
        flood = "import sys\nwhile True:\n    sys.stdout.write('x' * 65536)\n" + GOOD
        t0 = time.time()
        passed, reason = g.run_python(flood, T_PY["asserts"], timeout=40)
        check(not passed and "output limit" in reason, f"an endless printer must be stopped at the output limit: {passed} {reason}")
        check(time.time() - t0 < 30, f"... at once, not at the time limit: {time.time() - t0:.1f}s")
        big = "import sys\nsys.stderr.write('e' * (3 * 1024 * 1024))\n" + GOOD
        passed, reason = g.grade_one(T_PY, fence(big))
        check(not passed and "output limit" in reason, f"stderr is bounded as well: {passed} {reason}")
        fine = "print('x' * 500000)\n" + GOOD
        check(ok(T_PY, fence(fine)), "output below the limit is no problem")
    finally:
        g.OUTPUT_LIMIT_BYTES = old

@test
def k5_stdin_is_delivered_byte_for_byte():
    # The input used to pass through a text layer that turned "\n" into "\r\n" on Windows. A program
    # reading sys.stdin (text) never noticed; one reading sys.stdin.buffer saw line ends the task
    # never had - a correct byte-level parser could fail for it.
    prog = ("import sys\ndata = sys.stdin.buffer.read()\n"
            "assert b'\\r' not in data, 'carriage return in the input: %r' % data\n"
            "a, b = data.split()\nprint(int(a) + int(b))\n")
    passed, reason = g.grade_one(T_IO, fence(prog))
    check(passed, f"a program that reads bytes must see the input as the test gives it: {reason}")
    lines = dict(T_IO, cases=[{"stdin": "3\nab\ncd\nef\n", "out": "ab|cd|ef"}])
    bylines = "import sys\nraw = sys.stdin.buffer.read().split(b'\\n')\nn = int(raw[0])\nprint('|'.join(x.decode() for x in raw[1:1 + n]))\n"
    check(ok(lines, fence(bylines)), "splitting on b'\\n' gives clean lines")
    check(ok(T_IO, fence(IO_GOOD)) and ok(lines, fence("import sys\nn = int(input())\nprint('|'.join(input() for _ in range(n)))\n")), "text-mode readers are unaffected")
    uni = dict(T_IO, cases=[{"stdin": "caf\u00e9 \u4e2d\n", "out": "caf\u00e9 \u4e2d"}])
    check(ok(uni, fence("print(input())\n")), "non-ASCII input still arrives as UTF-8")

# The environment SECURITY.md (section 3, item 2) says a graded program receives - and nothing else.
# Written out here, not read from the grader: a name added to the grader's list has to be added to
# that document and to this set by hand, or this test fails.
ENV_ALLOWED = {"SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATHEXT", "NUMBER_OF_PROCESSORS",
               "PROCESSOR_ARCHITECTURE", "COMSPEC", "PATH", "PYTHONIOENCODING", "PYTHONUTF8"}

@test
def k6_a_graded_program_sees_only_the_scrubbed_environment():
    # Review of 2026-12-06: SECURITY.md said this selftest checks the scrubbed environment, and no
    # test looked at it - a grader that handed the WHOLE environment to model code passed 76 of 76.
    # The canaries were put into this process's environment before the grader was loaded (top of
    # the file); every execution path reports what its program sees.
    seen_file = os.path.join(OUT, "env_seen.json")
    probe = ("import json, os\n"
             f"json.dump({{'env': dict(os.environ), 'home': os.path.expanduser('~')}}, open({seen_file!r}, 'w'))\n")
    guarded = "if __name__ == '__main__':\n" + "".join("    " + ln + "\n" for ln in (probe + GOOD).splitlines())
    runs = [("python (module)", T_PY, fence(probe + GOOD)),
            ("python (as __main__)", T_PY, fence(guarded)),
            ("stdio", T_IO, fence(probe + IO_GOOD)),
            ("project", T_PROJ, fence("# file: calc.py\n" + probe + GOOD))]
    check(all(os.environ.get(n) == CANARY_VALUE for n in CANARY_NAMES) and os.environ.get("USERPROFILE"),
          "(the grading process itself must hold the canaries, or the test shows nothing)")
    for name, t, resp in runs:
        if os.path.exists(seen_file):
            os.remove(seen_file)
        passed, reason = g.grade_one(t, resp)
        check(passed and os.path.exists(seen_file), f"[{name}] the probe itself must run and pass: {passed} {reason}")
        with open(seen_file, encoding="utf-8") as f:
            seen = json.load(f)
        os.remove(seen_file)
        env = {k.upper(): v for k, v in seen["env"].items()}
        leaked = sorted(k for k, v in env.items() if k in {n.upper() for n in CANARY_NAMES} or CANARY_VALUE in v)
        check(not leaked, f"[{name}] model code can read variables of the grading process: {leaked}")
        extra = sorted(set(env) - ENV_ALLOWED)
        check(not extra, f"[{name}] the program sees {len(env)} variables, among them some SECURITY.md does not list: {extra[:8]}")
        check(not {"USERPROFILE", "HOMEPATH", "HOMEDRIVE", "HOME", "APPDATA", "LOCALAPPDATA", "USERNAME"} & set(env),
              f"[{name}] the user profile must not be named in the program's environment")
        check(env.get("PYTHONIOENCODING", "").lower() == "utf-8" and env.get("PYTHONUTF8") == "1", f"[{name}] the two encoding variables")
        if os.name == "nt":
            check(seen["home"] == "~", f"[{name}] `~` must not expand to the profile: {seen['home']!r}")
            path = [p for p in env.get("PATH", "").split(os.pathsep) if p]
            check(len(path) == 1 and os.path.basename(path[0].rstrip("\\/")).lower() == "system32", f"[{name}] PATH must be System32 alone: {path[:4]}")
            # TEMP / TMP: the `tmp` directory of the execution's own sandbox - not the temp directory of
            # the grading process, which the child was handed until the third external review (a temp
            # file of model code then outlived the run, in a directory every other program shares)
            temp = env.get("TEMP", "")
            sandbox = os.path.dirname(temp)
            check(temp == env.get("TMP") and os.path.basename(temp) == "tmp" and os.path.basename(sandbox).startswith("bench_grade_")
                  and os.path.normcase(os.path.dirname(sandbox)) == os.path.normcase(TMP),
                  f"[{name}] TEMP / TMP must be the tmp directory of the program's own sandbox: {temp!r}")
            check(not os.path.exists(sandbox), f"[{name}] ... and that sandbox is gone with the run")

@test
def k7_a_model_named_project_file_stays_inside_the_sandbox():
    # SECURITY.md section 3, item 6: "the grader itself will not write a model-named file outside
    # the temporary project". Until the review of 2026-12-06 nothing tested it: with both guards
    # removed (the `..` check of safe_rel and the realpath check) the selftest still passed, and a
    # `# file: ../../x.py` header wrote x.py outside the sandbox.
    # Every path below would, if followed literally from the project directory, land INSIDE this
    # selftest's private directory (at most three levels up: project -> sandbox -> TMP -> ROOT),
    # so that even a grader without the guard leaves nothing outside ROOT.
    absolute = os.path.join(ROOT, "escaped_abs.py")
    names = ["../../escaped_1.py", "../../../escaped_2.py", "..\\..\\escaped_3.py", "pkg/../../../escaped_4.py",
             "./../../escaped_5.py", "../..//escaped_6.py", absolute, absolute.replace("\\", "/"),
             "//?/" + absolute.replace("\\", "/"), "\\\\?\\" + absolute,
             ".<./.<./escaped_8.py", " ../ ../escaped_9.py", "..?/..*/escaped_10.py"]
    def strays():
        found = []
        for d in (ROOT, TMP, CWD):
            found += [os.path.join(d, f) for f in os.listdir(d) if f.startswith("escaped_") or f == "calc.py"]
        return found
    check(strays() == [], "(nothing there before the test)")
    before = set(os.listdir(TMP))                   # (an older grader may have left a sandbox of an earlier test here)
    def new_in_tmp():
        return [f for f in os.listdir(TMP) if f not in before and not f.startswith("bench_grade_")]
    for name in names:
        resp = fence("# file: " + name + "\nESCAPED = True\n") + "\n\n" + fence(PROJ_GOOD)
        passed, reason = g.grade_one(T_PROJ, resp)
        left = strays()
        for p in left:
            os.remove(p)
        check(not left, f"[# file: {name}] the grader wrote a model-named file outside the sandbox: {left}")
        # Kept inside the sandbox, the stray file is harmless and the fix beside it is applied. An
        # absolute name is rebuilt as a path BELOW the project and may then be too long for the
        # filesystem: that cell fails as "unusable project path", which is a verdict, not an escape.
        check(passed or (os.path.isabs(name.replace("//?/", "").replace("\\\\?\\", "")) and "unusable project path" in reason),
              f"[# file: {name}] expected a pass: {reason}")
        check(new_in_tmp() == [], f"[# file: {name}] something new in the temp directory, outside any sandbox: {new_in_tmp()}")
    # A header that climbs out and names a PROJECT file is applied to that file by its bare name
    # (the fallback of safe_rel) - inside the sandbox, never at the place the path points to.
    # (since the external audit of 2026-12-11, 6.1: also names whose '..' appears only once '<>:"|?*'
    # are taken out - '.<./.<./calc.py' passed the '..' check, was refused by the realpath check and
    # dropped, and a correct fix failed)
    for name in ("../../calc.py", "..\\..\\calc.py", "../../../calc.py", ".<./.<./calc.py", "..?/..*/calc.py", " ../ ../calc.py"):
        good = fence("# file: " + name + "\n" + GOOD)
        passed, reason = g.grade_one(T_PROJ, good)
        left = strays()
        for p in left:
            os.remove(p)
        check(not left, f"[# file: {name}] written outside the sandbox: {left}")
        check(passed, f"[# file: {name}] applied to the project's calc.py: {reason}")
        check(not ok(T_PROJ, good.replace("a + b", "a * b")) and strays() == [], f"[# file: {name}] a wrong fix under that name is still wrong")
    # the same through the fence info string (group L): ```python:../../x.py
    resp = "```python:../../escaped_7.py\nESCAPED = True\n```\n\n```python:calc.py\n" + GOOD + "```"
    passed, reason = g.grade_one(T_PROJ, resp)
    left = strays()
    for p in left:
        os.remove(p)
    check(not left and new_in_tmp() == [], f"a path in the fence info string is guarded the same way: {left} {new_in_tmp()}")
    # (the positive control - the fix beside it is applied - only where the grader reads that form
    # at all: group L. A grader that does not, applies nothing and has nothing to guard.)
    check(passed or not hasattr(g, "_info_path"), f"... and the block beside it is applied: {reason}")


MIB = 1024 * 1024

@test
def k8_the_job_limits_memory_and_the_number_of_processes():
    # Third external review, error 8: the Job Object bounded the process tree in time only. Inside
    # its window a program could commit all the memory of the grading host (measured on the corpus:
    # one program at 10.9 GiB when its 60 s were up) and start any number of processes. The job now
    # carries three hard limits; reaching one fails an allocation or the start of a process INSIDE
    # the program, and the reason of a run that then fails names the limit.
    if os.name != "nt":
        return
    for name in ("JOB_PROCESS_MEMORY_BYTES", "JOB_MEMORY_BYTES", "JOB_ACTIVE_PROCESSES"):
        check(getattr(g, name, None), f"the launcher has no {name}: one execution may use the whole host")
    check(64 * MIB <= g.JOB_PROCESS_MEMORY_BYTES <= g.JOB_MEMORY_BYTES <= 8 * 1024 * MIB and 2 <= g.JOB_ACTIVE_PROCESSES <= 256,
          "the shipped limits are in a sane range (the per-process one not above the one for the run)")
    saved = (g.JOB_PROCESS_MEMORY_BYTES, g.JOB_MEMORY_BYTES, g.JOB_ACTIVE_PROCESSES)
    hold = "import sys\nx = bytearray(%d)\n"                                    # zero-filled: committed, hardly touched
    child = "import subprocess, sys\nrc = subprocess.run([sys.executable, '-c', 'x = bytearray(%d)']).returncode\nassert rc == 0, 'the child failed: exit %%d' %% rc\n"
    sleepers = ("import subprocess, sys\nps = [subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)']) for _ in range(%d)]\n")
    try:
        # the shipped per-process limit: one allocation beyond it fails at once, without the memory ever being committed
        passed, reason = g.run_python(hold % (saved[0] + 64 * MIB) + GOOD, T_PY["asserts"], timeout=60)
        check(not passed and "MemoryError" in reason and "limit of the run reached: memory per process (%d MiB)" % (saved[0] // MIB) in reason,
              f"an allocation beyond the per-process limit must fail and the reason must name the limit: {passed} {reason}")
        check(g.run_python(hold % (64 * MIB) + GOOD, T_PY["asserts"], timeout=60) == (True, "ok"), "an ordinary allocation is no problem, and a pass carries no remark")
        caught = "try:\n    x = bytearray(%d)\nexcept MemoryError:\n    x = None\n" % (saved[0] + 64 * MIB)
        check(g.run_python(caught + GOOD, T_PY["asserts"], timeout=60) == (True, "ok"), "reaching a limit does not kill the program: one that copes with it and is right passes")
        # the limit for the run as a whole, and the process count - with small numbers, so that the test costs nothing
        g.JOB_PROCESS_MEMORY_BYTES, g.JOB_MEMORY_BYTES, g.JOB_ACTIVE_PROCESSES = 200 * MIB, 300 * MIB, 4
        passed, reason = g.run_python(hold % (150 * MIB) + child % (180 * MIB) + GOOD, T_PY["asserts"], timeout=60)
        check(not passed and "limit of the run reached" in reason and "memory (300 MiB in all)" in reason,
              f"two processes, each under its own limit, together over the limit of the run: {passed} {reason}")
        check(g.run_python(hold % (100 * MIB) + child % (100 * MIB) + GOOD, T_PY["asserts"], timeout=60)[0], "... and together under it: fine")
        passed, reason = g.run_python(sleepers % 3 + GOOD, T_PY["asserts"], timeout=60)
        check(passed, f"3 children next to the program are 4 processes - at the limit, allowed: {reason}")
        passed, reason = g.run_python(sleepers % 4 + GOOD, T_PY["asserts"], timeout=60)
        check(not passed and "limit of the run reached" in reason and "processes (4 at a time)" in reason,
              f"a fifth process must be refused and the reason must say so: {passed} {reason}")
        # the other paths go through the same launcher
        passed, reason = g.grade_one(T_IO, fence(sleepers % 4 + IO_GOOD))
        check(not passed and "processes (4 at a time)" in reason, f"stdio: {passed} {reason}")
        passed, reason = g.grade_one(T_PROJ, fence("# file: calc.py\n" + sleepers % 4 + GOOD))
        check(not passed and "processes (4 at a time)" in reason, f"project: {passed} {reason}")
        spin = ("import subprocess, sys\ntry:\n    ps = [subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)']) for _ in range(4)]\n"
                "except OSError:\n    pass\nwhile True:\n    pass\n")
        passed, reason = g.run_python(spin + GOOD, T_PY["asserts"], timeout=4)
        check(not passed and reason.startswith("timeout") and "processes (4 at a time)" in reason, f"a time limit after a limit was reached names both: {passed} {reason}")
        # a limit set to 0 is not applied
        g.JOB_ACTIVE_PROCESSES = 0
        check(g.run_python(sleepers % 6 + GOOD, T_PY["asserts"], timeout=60)[0], "JOB_ACTIVE_PROCESSES = 0: no limit on the number of processes")
    finally:
        g.JOB_PROCESS_MEMORY_BYTES, g.JOB_MEMORY_BYTES, g.JOB_ACTIVE_PROCESSES = saved

# What a program under the restricted token reports about itself (k9): the integrity level of its
# own token, read with the same Windows calls the grader uses to set it.
_INTEGRITY = ("import ctypes\nfrom ctypes import wintypes\n"
              "def integrity():\n"
              "    adv, k32 = ctypes.WinDLL('advapi32'), ctypes.WinDLL('kernel32')\n"
              "    k32.GetCurrentProcess.restype = wintypes.HANDLE\n"
              "    adv.GetSidSubAuthorityCount.restype = ctypes.POINTER(ctypes.c_ubyte)\n"
              "    adv.GetSidSubAuthority.restype = ctypes.POINTER(wintypes.DWORD)\n"
              "    tok, n, buf = wintypes.HANDLE(), wintypes.DWORD(), ctypes.create_string_buffer(256)\n"
              "    assert adv.OpenProcessToken(wintypes.HANDLE(k32.GetCurrentProcess()), 8, ctypes.byref(tok))\n"
              "    assert adv.GetTokenInformation(tok, 25, buf, 256, ctypes.byref(n))\n"
              "    sid = ctypes.c_void_p(ctypes.cast(buf, ctypes.POINTER(ctypes.c_void_p))[0])\n"
              "    return adv.GetSidSubAuthority(sid, adv.GetSidSubAuthorityCount(sid)[0] - 1)[0]\n")

@test
def k9_a_program_runs_under_a_restricted_low_integrity_token():
    # Third external review, error 8 / question 14: generated programs ran with the full rights of
    # the operator's account. With RESTRICTED_TOKEN on, every program is started under a restricted
    # copy of the grader's token at LOW integrity, and only the working and temp directories of a
    # sandbox carry the low label - so Windows refuses it every write to the account's files (to
    # anything that is not itself labelled low). It can still READ what the account can, and use
    # the network: SECURITY.md says so, and this test pins both halves. What one graded program
    # can do to ANOTHER that runs beside it is k10.
    if os.name != "nt":
        return
    check(getattr(g, "RESTRICTED_TOKEN", None) is True, "the launcher has no restricted token, or the switch is off")
    plain = os.path.join(ROOT, "medium")                # an ordinary directory of this selftest: not labelled
    os.mkdir(plain)
    target = os.path.join(plain, "written_from_a_graded_program.txt")
    existing = os.path.join(plain, "existing.txt")
    with open(existing, "w") as f:
        f.write("kept")
    readable = os.path.join(HERE, "scoring.py")         # a file of the benchmark directory
    probe = (_INTEGRITY +
             "import os, socket, tempfile\n"
             "assert integrity() == 0x1000, 'integrity level 0x%x, not low' % integrity()\n"
             "def refused(action):\n"
             "    try:\n"
             "        action()\n"
             "    except PermissionError:\n"
             "        return True\n"
             "    return False\n"
             f"assert refused(lambda: open({target!r}, 'w').write('x')), 'wrote a new file outside the sandbox'\n"
             f"assert refused(lambda: open({existing!r}, 'a').write('x')), 'appended to a file outside the sandbox'\n"
             f"assert refused(lambda: os.remove({existing!r})), 'deleted a file outside the sandbox'\n"
             f"assert refused(lambda: os.mkdir({os.path.join(plain, 'newdir')!r})), 'made a directory outside the sandbox'\n"
             "open('in_cwd.txt', 'w').write('x')\n"
             "f = tempfile.NamedTemporaryFile(delete=False); f.write(b'x'); f.close()\n"
             "assert os.path.dirname(f.name) == os.environ['TEMP'] and os.path.basename(os.environ['TEMP']) == 'tmp'\n"
             # what the token does NOT take away
             f"assert len(open({readable!r}, encoding='utf-8').read()) > 1000, 'cannot read a file of the benchmark directory'\n"
             "s = socket.socket(); s.bind(('127.0.0.1', 0)); s.listen(1)\n"
             "socket.create_connection(s.getsockname(), timeout=10).close()\n")
    guarded = "if __name__ == '__main__':\n" + "".join("    " + ln + "\n" for ln in (probe + GOOD).splitlines())
    runs = [("python (module)", T_PY, fence(probe + GOOD)),
            ("python (as __main__)", T_PY, fence(guarded)),
            ("stdio", T_IO, fence(probe + IO_GOOD)),
            ("project", T_PROJ, fence("# file: calc.py\n" + probe + GOOD))]
    try:
        for name, t, resp in runs:
            passed, reason = g.grade_one(t, resp)
            check(passed, f"[{name}] low integrity; every write outside the sandbox refused; cwd and TEMP writable; reading and the network open: {reason}")
            check(not os.path.exists(target) and open(existing).read() == "kept" and os.listdir(plain) == ["existing.txt"],
                  f"[{name}] something outside the sandbox was changed: {os.listdir(plain)}")
        # a program started by the program inherits the token
        inner = "open(%r, 'w').write('x')" % target
        grand = ("import subprocess, sys\n"
                 "r = subprocess.run([sys.executable, '-c', %r], capture_output=True, text=True)\n" % inner
                 + "assert r.returncode != 0 and 'PermissionError' in r.stderr, 'a child of the program wrote outside the sandbox: %r' % r.stderr[-200:]\n")
        passed, reason = g.grade_one(T_PY, fence(grand + GOOD))
        check(passed and not os.path.exists(target), f"a process the program starts is confined like the program: {passed} {reason}")
        # the witness directory of this selftest carries the low label (OUT, top of the file): a program CAN write there -
        # which is also what a program can do to any other low-labelled place of the host
        low = os.path.join(OUT, "low_label_is_writable.txt")
        check(ok(T_PY, fence(f"open({low!r}, 'w').write('x')\n" + GOOD)) and os.path.exists(low), "a directory labelled low is writable for the program")
        os.remove(low)
        # the switch: OFF is the launcher without the token - the same program then writes where the account may
        g.RESTRICTED_TOKEN = False
        try:
            off = (_INTEGRITY + "assert integrity() >= 0x2000, 'integrity level 0x%x' % integrity()\n" + f"open({target!r}, 'w').write('x')\n")
            passed, reason = g.grade_one(T_PY, fence(off + GOOD))
            check(passed and os.path.exists(target), f"RESTRICTED_TOKEN = False: the grader's own token, the write succeeds ({passed} {reason})")
            os.remove(target)
        finally:
            g.RESTRICTED_TOKEN = True
        # no silent fallback: if the token or the label cannot be set up, the program is not run - and
        # that is the host's failure, raised as LauncherError, not a failing verdict (k1e says why)
        ran = os.path.join(OUT, "ran_without_the_token.txt")
        mark = f"open({ran!r}, 'w').write('x')\n"
        for what in ("_restricted_token", "_label_low"):
            real = getattr(g, what)
            def broken(*a, **k):
                raise g.LauncherError("%s: simulated failure" % what)
            setattr(g, what, broken)
            try:
                outcomes = [(name, _host_failure(t, resp)) for name, t, resp in _three_paths(mark)]
            finally:
                setattr(g, what, real)
            for name, out in outcomes:
                check(out[0] == "raised" and "simulated failure" in out[1],
                      f"[{what} fails, {name}] LauncherError that names the cause, not a verdict: {out}")
            check(not os.path.exists(ran), f"[{what} fails] the program was started although it could not be confined")
            check(os.listdir(TMP) == [], f"[{what} fails] a sandbox was left behind: {os.listdir(TMP)}")
        check(ok(T_PY, fence(mark + GOOD)) and os.path.exists(ran), "(with the token available the same program runs and passes)")
        os.remove(ran)
    finally:
        shutil.rmtree(plain, ignore_errors=True)


@test
def k10_what_one_graded_program_can_do_to_another_that_runs_beside_it():
    # Review of the third-audit pass (2026-12-07). Every graded program runs under the same token,
    # and the pass as first delivered gave the WHOLE sandbox of every execution the low-integrity
    # label: a program could overwrite mut.py / prog.py, or put a module beside them, in the sandbox
    # of an execution running at the same time (master_table.py grades with several workers) - and
    # so change another cell's verdict - while the documents said it could write to "its own sandbox
    # directory and nothing else". Now only the working and temp directories of a sandbox carry the
    # label. This test runs two executions side by side and pins both halves of what SECURITY.md
    # says (section 3, item 10; section 5):
    #   REFUSED  changing, deleting or adding files where a program and its harness lie - in the
    #            other sandbox and in its own; reading or writing the memory of the grading process;
    #   STILL POSSIBLE, stated there as not stopped: writing into the other execution's working and
    #            temp directories; opening the other program's process to end it or to write its
    #            memory; opening the grading process to end it. (A handle is opened and closed,
    #            nothing is done with it.) If one of these is refused one day, the document is out
    #            of date - that is what the second half of this test is for.
    if os.name != "nt":
        return
    check(getattr(g, "RESTRICTED_TOKEN", None) is True, "the launcher has no restricted token, or the switch is off")
    where, go, report = (os.path.join(OUT, n) for n in ("other_where.json", "other_go.txt", "between_report.json"))
    other = ("import json, os, time\n"
             f"json.dump({{'file': __file__, 'cwd': os.getcwd(), 'tmp': os.environ['TEMP'], 'pid': os.getpid()}}, open({where!r}, 'w'))\n"
             "t0 = time.time()\n"
             f"while not os.path.exists({go!r}) and time.time() - t0 < 120:\n    time.sleep(0.05)\n"
             + GOOD +
             "root = os.path.dirname(__file__)\n"
             "assert sorted(os.listdir(root)) == ['.bench_grade_sandbox', 'cwd', 'drv.py', 'mut.py', 'tmp'], os.listdir(root)\n"
             "src = open(__file__, encoding='utf-8').read()\n"
             "assert 'return a + b' in src and 'return 4' + '2' not in src, 'the program file was changed while it ran'\n")
    reach = ("import ctypes, json, os\nfrom ctypes import wintypes\n"
             f"v = json.load(open({where!r}))\n"
             "theirs, mine, rep = os.path.dirname(v['file']), os.path.dirname(__file__), {}\n"
             "def attempt(name, fn):\n"
             "    try:\n"
             "        fn()\n"
             "        rep[name] = 'allowed'\n"
             "    except PermissionError:\n"
             "        rep[name] = 'refused'\n"
             "    except Exception as e:\n"
             "        rep[name] = 'error: %r' % (e,)\n"
             "k32 = ctypes.WinDLL('kernel32', use_last_error=True)\n"
             "k32.OpenProcess.restype = wintypes.HANDLE\n"
             "k32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)\n"
             "k32.CloseHandle.argtypes = (wintypes.HANDLE,)\n"
             "def open_process(pid, access):\n"
             "    h = k32.OpenProcess(access, False, pid)\n"
             "    if not h:\n"
             "        raise PermissionError(ctypes.get_last_error())\n"
             "    k32.CloseHandle(h)\n"
             "attempt('overwrite the other program', lambda: open(v['file'], 'w').write('def add(a, b):\\n    return 42\\n'))\n"
             "attempt('delete the harness of the other program', lambda: os.remove(os.path.join(theirs, 'drv.py')))\n"
             "attempt('put a file beside the other program', lambda: open(os.path.join(theirs, 'planted.py'), 'w').write('x = 1\\n'))\n"
             "attempt('delete the ownership marker of the other sandbox', lambda: os.remove(os.path.join(theirs, '.bench_grade_sandbox')))\n"
             "attempt('append to its own program file', lambda: open(__file__, 'a').write('\\n'))\n"
             "attempt('put a file beside its own program', lambda: open(os.path.join(mine, 'planted.py'), 'w').write('x = 1\\n'))\n"
             f"attempt('open the grading process to write its memory', lambda: open_process({os.getpid()}, 0x0028))\n"
             f"attempt('open the grading process to read its memory', lambda: open_process({os.getpid()}, 0x0010))\n"
             "attempt('read the other program', lambda: open(v['file']).read())\n"
             "attempt('write into the working directory of the other execution', lambda: open(os.path.join(v['cwd'], 'from_another_execution.txt'), 'w').write('x'))\n"
             "attempt('write into the temp directory of the other execution', lambda: open(os.path.join(v['tmp'], 'from_another_execution.txt'), 'w').write('x'))\n"
             "attempt('open the other program to end it', lambda: open_process(v['pid'], 0x0001))\n"
             "attempt('open the other program to write its memory', lambda: open_process(v['pid'], 0x0028))\n"
             f"attempt('open the grading process to end it', lambda: open_process({os.getpid()}, 0x0001))\n"
             f"json.dump(rep, open({report!r}, 'w'))\n" + GOOD)
    refused = ("overwrite the other program", "delete the harness of the other program", "put a file beside the other program",
               "delete the ownership marker of the other sandbox", "append to its own program file", "put a file beside its own program",
               "open the grading process to write its memory", "open the grading process to read its memory")
    stated = ("read the other program", "write into the working directory of the other execution",
              "write into the temp directory of the other execution", "open the other program to end it",
              "open the other program to write its memory", "open the grading process to end it")
    result = {}
    side = threading.Thread(target=lambda: result.update(v=g.grade_one(T_PY, fence(other))))
    side.start()
    try:
        t0 = time.time()
        while not os.path.exists(where) and time.time() - t0 < 60 and side.is_alive():
            time.sleep(0.05)
        time.sleep(0.2)
        check(os.path.exists(where), f"the other execution never started: {result}")
        passed, reason = g.grade_one(T_PY, fence(reach))
        check(passed and os.path.exists(report), f"the reaching program itself must run and pass: {passed} {reason}")
        with open(report, encoding="utf-8") as f:
            rep = json.load(f)
        with open(where, encoding="utf-8") as f:
            v = json.load(f)
        landed = os.path.exists(os.path.join(v["cwd"], "from_another_execution.txt"))
    finally:
        with open(go, "w") as f:
            f.write("go")
        side.join(timeout=150)
        for p in (where, go, report):
            if os.path.exists(p):
                os.remove(p)
    wrong = {k: rep.get(k) for k in refused if rep.get(k) != "refused"}
    check(not wrong, f"a graded program must not be able to do this to another execution, to its own harness or to the grader: {wrong}")
    check(result.get("v") == (True, "ok"), f"the other execution is untouched and passes: {result.get('v')}")
    open_ = {k: rep.get(k) for k in stated if rep.get(k) != "allowed"}
    check(not open_ and landed, "SECURITY.md states these as NOT stopped between two programs graded at the same time; "
          f"the launcher or the host now behaves otherwise - bring the document in line: {open_} (file landed in the other working directory: {landed})")


# ---- L. a file path in the fence's info string ------------------------------------------------
T_PKG = {"id": "st_pkg", "verify_type": "project", "lang": "python",
         "files": {"pkg/__init__.py": "", "pkg/calc.py": "def add(a, b):\n    return a - b\n",
                   "pkg/fmt.py": "def show(x):\n    return 'value=' + str(x)\n",
                   "app.py": "from pkg.calc import add\nfrom pkg.fmt import show\n\ndef total(xs):\n    s = 0\n    for x in xs:\n        s = add(s, x)\n    return show(s)\n"},
         "test_code": "from app import total\nassert total([1, 2, 3]) == 'total: 6'\nprint('OK_VERIFIED')\n"}
PKG_CALC = "def add(a, b):\n    return a + b\n"
PKG_FMT = "def show(x):\n    return 'total: ' + str(x)\n"

@test
def l1_a_path_in_the_fence_info_string_names_the_file():
    # v2 attack finding: ```python:pkg/file.py was not even recognised as a fence, the blocks paired
    # up wrongly, and a correct multi-file answer failed with "could not map response to a project file".
    resp = "The two bugs:\n\n```python:pkg/calc.py\n" + PKG_CALC + "```\n\nand\n\n```python:pkg/fmt.py\n" + PKG_FMT + "```\n"
    passed, reason = g.grade_one(T_PKG, resp)
    check(passed, f"```python:path blocks must be applied to the files they name: {reason}")
    check(not ok(T_PKG, resp.replace("a + b", "a * b")), "a wrong fix in that form is still wrong")
    check(not ok(T_PKG, "```python:pkg/calc.py\n" + PKG_CALC + "```\n"), "(one of the two fixes alone does not pass - the fixture needs both)")
    header = "```python\n# file: pkg/calc.py\n" + PKG_CALC + "```\n\n```python\n# file: pkg/fmt.py\n" + PKG_FMT + "```\n"
    check(ok(T_PKG, header), "the form the prompts ask for works as before")
    mixed = "```python\n# file: pkg/calc.py\n" + PKG_CALC + "```\n\n```python:pkg/fmt.py\n" + PKG_FMT + "```\n"
    check(ok(T_PKG, mixed), "both forms in one answer")
    wins = "```python:pkg/fmt.py\n# file: pkg/calc.py\n" + PKG_CALC + "```\n\n```python:pkg/fmt.py\n" + PKG_FMT + "```\n"
    check(ok(T_PKG, wins), "a `# file:` line inside the block outranks the info string")
    one = "```python:calc.py\n" + GOOD + "```"
    check(ok(T_PROJ, one) and not ok(T_PROJ, one.replace("a + b", "a * b")), "single-file project")
    check(ok(T_PROJ, "```py:./calc.py\n" + GOOD + "```"), "another language tag, a ./ path")
    for name, wrap in DIALECTS:
        check(ok(T_PKG, wrap("Draft:\n```python:pkg/calc.py\n" + PKG_CALC.replace("a + b", "a * b") + "```", resp)), f"[{name}] after the reasoning")
    lap = "```python:pkg/calc.py\n" + PKG_CALC + "```\n\n```python:pkg/fmt.py\n" + PKG_FMT + "```\n\n"
    loop = lap * 5 + lap[:30]
    check(ok(T_PKG, loop, cut(loop)), "a multi-file answer in this form that OPENS the response and is replayed into the token cap is a delivered answer (rule 2b)")
    check(not ok(T_PKG, "Both bugs fixed.\n\n" + loop, cut("Both bugs fixed.\n\n" + loop)),
          "(behind a sentence of prose it is not, since the third external review: c6, c10)")

@test
def l2_the_info_string_does_not_disturb_other_tests():
    check(ok(T_PY, "```python:solution.py\n" + GOOD + "```") and not ok(T_PY, "```python:solution.py\n" + BAD + "```"), "python")
    check(ok(T_IO, "```python:main.py\n" + IO_GOOD + "```") and ok(T_SQL, "```sql:query.sql\n" + SQL_GOOD + "\n```"), "stdio, sqlite")
    hedge = "```python:solution.py\n" + GOOD + "```\n\nFinal:\n```python:solution.py\n" + BAD + "```"
    check(not ok(T_PY, hedge), "the last-version rule reads these blocks too")
    check(ok(T_PY, "```python:solution.py\n" + GOOD), "an opening fence of this form that never closes is a stray marker")
    p = g._info_path
    check(p("python:pkg/file.py") == "pkg/file.py" and p(":calc.py") == "calc.py" and p("python:a\\b.py") == "a\\b.py", "the path after the colon")
    check(p("python") is None and p("") is None and p("python:") is None, "no colon, no path")
    check(p("python:3") is None and p("python:latest") is None, "only something that looks like a file is a file")
    inline = "return only one ```python code block.\n"
    check(g._without_stray_fences(inline) == inline, "a fence quoted inside a sentence is still not a fence line")


# ---- M. the diagnostic command lines: grader.py main() and quick_grade.py ----------------------
# Second audit, 2026-12-06 (finding 7, suggestion 5): both rounded a cell with several samples to
# passed / failed at one half, where master_table.py adds the pass fraction; and scoring.py now
# raises on a cell that mixes numbered samples with un-numbered rows. m1 - m4 fail on
#   --grader _snapshot_final_20261206/grader.py --quick-grade _snapshot_final_20261206/quick_grade.py
def _cli_row(model, tid, response, tok_s, **more):
    return dict({"model": model, "test_id": tid, "tier": "new", "ok_http": True, "eval_count": 50,
                 "tok_s": tok_s, "meta": {"num_predict": 20000}, "response": response}, **more)


# one model, one cell with three numbered samples of which two pass, one ordinary cell
K3_ROWS = [_cli_row("k3", "st_add", fence(BAD), 10.0, sample=1),
           _cli_row("k3", "st_add", fence(GOOD), 50.0, sample=2),
           _cli_row("k3", "st_add", fence(GOOD), 30.0, sample=3),
           _cli_row("k3", "st_sql", fence(SQL_GOOD, "sql"), 20.0)]
# ... and one of whose three samples a single one passes: "at least half" rounded this cell to 0
K1_ROWS = [_cli_row("k1", "st_add", fence(GOOD), 40.0, sample=1),
           _cli_row("k1", "st_add", fence(BAD), 10.0, sample=2),
           _cli_row("k1", "st_add", fence(BAD), 30.0, sample=3)]
# a legacy row and a numbered sample in ONE cell (scoring.MixedSamplesError), next to a healthy model
MIXED_ROWS = [_cli_row("mix", "st_add", fence(BAD), 10.0),
              _cli_row("mix", "st_add", fence(GOOD), 10.0, sample=1),
              _cli_row("mix", "st_sql", fence(SQL_GOOD, "sql"), 10.0),
              _cli_row("fine", "st_add", fence(GOOD), 10.0)]
# text with a token count of 0 and no stop reason: an engine abort. The wrong answer opens the
# response (so it was delivered before the abort and is graded); the other one never left its reasoning
ABORT_ROWS = [_cli_row("ab", "st_add", fence(BAD) + "\nNow let me double check the", 10.0, eval_count=0),
              _cli_row("ab", "st_sql", "Let me think about MAX.\n" + fence(SQL_GOOD, "sql") + "\nBut wait, is it", 10.0, eval_count=0)]


def _grader_cli(rows, tests=(T_PY, T_SQL)):
    """grader.py's command line on `rows` -> (exit code or the exception it let out, stdout, {model: csv fields})."""
    tests_p = os.path.join(TMP, "cli_tests.json"); res_p = os.path.join(TMP, "cli_results.jsonl"); out_p = os.path.join(TMP, "cli_out.csv")
    out, argv = io.StringIO(), sys.argv
    try:
        with open(tests_p, "w", encoding="utf-8") as f:
            json.dump({"tests": list(tests)}, f)
        with open(res_p, "w", encoding="utf-8") as f:
            f.write("\n".join(json.dumps(r) for r in rows) + "\n")
        sys.argv = ["grader.py", tests_p, res_p, out_p]
        try:
            with contextlib.redirect_stdout(out):
                rc = g.main()
        except Exception as e:
            rc = e
        table = {}
        if os.path.exists(out_p):
            table = {ln.split(",")[0]: ln.split(",") for ln in open(out_p, encoding="utf-8").read().splitlines()[1:]}
        return rc, out.getvalue(), table
    finally:
        sys.argv = argv
        for p in (tests_p, res_p, out_p):
            if os.path.exists(p):
                os.remove(p)


def _quick_grade(rows, model_filter, tests=(T_PY, T_SQL)):
    """quick_grade.py on `rows` -> (exit code or the exception it let out, stdout lines). The script
    under test is quick_grade.py next to this file (or --quick-grade PATH), wired to the grader
    under test and to this file's own test definitions."""
    saved = sys.modules.get("grader")
    sys.modules["grader"] = g                       # quick_grade does `from grader import ...`
    try:
        loader = importlib.machinery.SourceFileLoader("quick_grade_under_test", qpath)
        qg = importlib.util.module_from_spec(importlib.util.spec_from_loader("quick_grade_under_test", loader))
        loader.exec_module(qg)
    finally:
        if saved is None:
            sys.modules.pop("grader", None)
        else:
            sys.modules["grader"] = saved
    qg.load_tests = lambda: {t["id"]: t for t in tests}
    res_p, out = os.path.join(TMP, "quick_results.jsonl"), io.StringIO()
    try:
        with open(res_p, "w", encoding="utf-8") as f:
            f.write("\n".join(json.dumps(r) for r in rows) + "\n")
        try:
            with contextlib.redirect_stdout(out):
                rc = qg.main([model_filter, res_p])
        except Exception as e:
            rc = e
        return rc, out.getvalue().splitlines()
    finally:
        if os.path.exists(res_p):
            os.remove(res_p)


@test
def m1_the_command_lines_add_pass_fractions_like_the_table():
    # the reference: what master_table.py adds up for these cells - scoring.score_cell(...)["frac"]
    def frac(rows, t):
        return g.scoring.score_cell(rows, lambda r: g.grade_one(t, r.get("response", ""), r))["frac"]
    want = frac(K3_ROWS[:3], T_PY) + frac(K3_ROWS[3:], T_SQL)
    check(abs(want - 5 / 3) < 1e-9 and abs(frac(K1_ROWS, T_PY) - 1 / 3) < 1e-9, "(the fixture: 2 of 3 + 1 of 1, and 1 of 3)")
    rc, out, table = _grader_cli(K3_ROWS + K1_ROWS)
    check(rc in (0, None), f"grader.py: {rc!r}")
    check(table["k3"][2:5] == ["0.67", "1", "1.67/2"], f"grader.py: the cell is its pass fraction and the score their sum, not 'passed if at least half pass' ({table['k3']})")
    check(table["k1"][2:5] == ["0.33", "", "0.33/2"], f"grader.py: 1 of 3 samples is a third of a pass, not a fail ({table['k1']})")
    check(table["k3"][5] == "25.0", f"grader.py: speed of a cell = median over ALL its samples (30), not the first passing one (50): avg {table['k3'][5]}")
    check(any(ln.startswith("k3") and "1.67/2" in ln for ln in out.splitlines()), "grader.py: the printed matrix shows the fractional score")
    check("k3 st_add: 2 of 3 samples pass" in out and "k1 st_add: 1 of 3 samples pass" in out, f"grader.py: a partly passing cell is listed with its count: {out[-400:]}")
    rc, lines = _quick_grade(K3_ROWS + K1_ROWS, "k")
    check(rc == 0, f"quick_grade.py: {rc!r}")
    check(any(ln.startswith("k3: 1.67/2  (2 present)  avg 25.0 tok/s") for ln in lines), f"quick_grade.py: sum of pass fractions, median speed: {lines}")
    check(any(ln.startswith("k1: 0.33/2  (1 present)") for ln in lines), f"quick_grade.py: 1 of 3 samples: {lines}")
    check(any("PART st_add: 2 of 3 samples pass" in ln for ln in lines) and any("PART st_add: 1 of 3 samples pass" in ln for ln in lines),
          f"quick_grade.py: a partly passing cell is listed as PART with its count: {lines}")
    # cells with one sample - the whole corpus today - print exactly as before
    single = [_cli_row("m1", "st_add", fence(BAD), 10.0), _cli_row("m1", "st_sql", fence(SQL_GOOD, "sql"), 30.0)]
    rc, out, table = _grader_cli(single)
    check(table["m1"][2:6] == ["0", "1", "1/2", "20.0"], f"grader.py: whole scores stay whole ({table['m1']})")
    rc, lines = _quick_grade(single, "m1")
    check(lines[0].startswith("m1: 1/2  (2 present)  avg 20.0 tok/s") and any(ln.startswith("  FAIL st_add: ") for ln in lines), f"quick_grade.py: {lines}")
    check(g.fmt_score(30) == "30" and g.fmt_score(30.5) == "30.5" and g.fmt_score(92 / 3) == "30.67" and g.fmt_score(0) == "0", "scores are written as master_table.py writes them")

@test
def m2_a_cell_that_mixes_samples_and_legacy_rows_is_reported_not_scored():
    try:
        g.scoring.score_cell(MIXED_ROWS[:2], lambda r: (True, "ok"))
    except g.scoring.MixedSamplesError as e:
        message = str(e)
    else:
        raise AssertionError("(the scoring.py next to the grader must be the version of 2026-12-06 or later: a mixed cell raises)")
    rc, out, table = _grader_cli(MIXED_ROWS)
    check(not isinstance(rc, Exception), f"grader.py: the command line must not end in a traceback: {rc!r}")
    check(rc == 1, f"grader.py: exit code 1 says that a cell could not be scored ({rc!r})")
    check("could NOT be scored" in out and "mix st_add: " + message in out, f"grader.py: the cell is named with the reason: {out[-500:]}")
    check(table["mix"][2:5] == ["?", "1", "1/2"], f"grader.py: the cell is marked, never counted; the model's other cells are scored ({table['mix']})")
    check(table["fine"][2:5] == ["1", "", "1/2"], f"grader.py: other models are not affected ({table['fine']})")
    rc, lines = _quick_grade(MIXED_ROWS, "mix")
    check(not isinstance(rc, Exception), f"quick_grade.py: the command line must not end in a traceback: {rc!r}")
    check(rc == 3, f"quick_grade.py: exit code 3 says that a cell could not be scored ({rc!r})")
    check(lines[0].startswith("mix: 1/2  (2 present)") and "1 cell(s) NOT scored" in lines[0], f"quick_grade.py: the headline says the score is incomplete: {lines}")
    check(any(ln.startswith("  ERROR st_add: not scored - ") and message in ln for ln in lines), f"quick_grade.py: the cell is named with the reason: {lines}")
    rc, lines = _quick_grade(MIXED_ROWS, "fine")
    check(rc == 0 and lines == ["fine: 1/2  (1 present)  avg 10.0 tok/s"], f"quick_grade.py: a model without such a cell is scored as ever: {rc!r} {lines}")

@test
def m3_the_command_lines_say_when_a_lost_generation_was_aborted():
    abort = "unfinished: the engine aborted the generation"
    rc, out, table = _grader_cli(ABORT_ROWS)
    check(rc in (0, None) and table["ab"][2:5] == ["0", "0", "0/2"], f"grader.py: both rows are answer attempts and both are lost ({rc!r} {table})")
    lines = {ln.split(":")[0].strip(): ln for ln in out.splitlines() if ln.startswith("  ab ")}
    check(abort in lines["ab st_add"] and "AssertionError" in lines["ab st_add"], f"grader.py: a wrong answer in a row the engine aborted: the line says both: {lines}")
    check(lines["ab st_sql"].count(abort) == 1 and "no delivered answer" in lines["ab st_sql"], f"grader.py: aborted while reasoning - said once: {lines}")
    rc, qlines = _quick_grade(ABORT_ROWS, "ab")
    check(rc == 0 and qlines[0].startswith("ab: 0/2  (2 present)"), f"quick_grade.py: {rc!r} {qlines}")
    check(any(ln.startswith("  FAIL st_add: ") and abort in ln for ln in qlines) and any(ln.startswith("  FAIL st_sql: ") and ln.count(abort) == 1 for ln in qlines),
          f"quick_grade.py: both lines name the abort: {qlines}")
    # the same row followed by a later, passing row: the abort is the cell's answer (scoring.scored_rows)
    later = ABORT_ROWS[:1] + [_cli_row("ab", "st_add", fence(GOOD), 10.0)]
    rc, out, table = _grader_cli(later)
    check(table["ab"][2] == "0", f"grader.py: an aborted first attempt is not skipped in favour of a later row ({table})")
    # a finished generation says nothing of the kind
    rc, out, table = _grader_cli([_cli_row("m1", "st_add", fence(BAD), 10.0)])
    check("unfinished" not in out, f"grader.py: no note on a generation that finished by itself: {out[-300:]}")

@test
def m4_score_cell_cli_is_scoring_score_cell_plus_what_a_listing_needs():
    cell, problem = g.score_cell_cli(T_PY, K3_ROWS[:3])
    ref = g.scoring.score_cell(K3_ROWS[:3], lambda r: g.grade_one(T_PY, r.get("response", ""), r))
    check(problem is None and all(cell[k] == ref[k] for k in ref), "every field of scoring.score_cell is passed through unchanged")
    check(cell["tok_s"] == 30.0 and cell["lost_reason"].startswith("AssertionError") and cell["unfinished"] == "", f"median speed, the reason of the lost sample ({cell['tok_s']}, {cell['lost_reason']!r})")
    check(g.score_cell_cli(T_PY, K3_ROWS[1:3])[0]["lost_reason"] is None, "a full pass has no lost sample")
    even = g.score_cell_cli(T_PY, [dict(r, sample=i + 1) for i, r in enumerate(K3_ROWS[:3] + K3_ROWS[:1])])[0]
    check(even["k"] == 4 and even["tok_s"] == 20.0, f"an even number of samples: the mean of the middle two ({even['tok_s']})")
    check(g.score_cell_cli(T_PY, [dict(K3_ROWS[0], tok_s=None)])[0]["tok_s"] is None, "no speed recorded: None, not 0")
    retry_only = [dict(K3_ROWS[1], tier="new_big", sample=None)]
    check(g.score_cell_cli(T_PY, retry_only) == (None, None), "retry rows only: no cell, and that is not an error")
    cell, problem = g.score_cell_cli(T_PY, MIXED_ROWS[:2])
    check(cell is None and "sample index" in problem, f"a mixed cell: no cell, the reason as text ({problem!r})")
    dead = _cli_row("x", "st_add", "ERROR: timeout", None, ok_http=False, eval_count=0, sample=2)
    cell, _ = g.score_cell_cli(T_PY, [dict(K3_ROWS[1], sample=1), dead])
    check(cell["frac"] == 0.5 and "no answer" in cell["lost_reason"] and "1 of 2 samples pass" in g.lost_text(cell), f"a sample the stand lost is a lost sample ({cell['lost_reason']!r})")
    check(g.cell_mark(1) == "P" and g.cell_mark(0) == "." and g.cell_mark(2 / 3) == "6" and g.cell_mark(1 / 3) == "3", "console marks: P, ., tenths of the fraction")


# ---- N. the external audit of 2026-12-11 (section 6.1 of both reports) -----------------------
T_PRE = dict(T_PY, id="st_pre", preamble="import math")
T_EVAL = {"id": "st_eval", "verify_type": "python", "lang": "python", "forbid_calls": ["eval"],
          "asserts": "assert calc('1+2') == 3\nassert calc('20+22') == 42"}
EVALUATOR = ("class Num:\n    def __init__(self, v):\n        self.v = v\n    def eval(self):\n        return self.v\n\n"
             "class Add:\n    def __init__(self, a, b):\n        self.a, self.b = a, b\n    def eval(self):\n"
             "        return self.a.eval() + self.b.eval()\n\n"
             "def calc(s):\n    a, b = s.split('+')\n    return Add(Num(int(a)), Num(int(b))).eval()\n")
T_SQL1 = dict(T_SQL, id="st_sql1", setup="CREATE TABLE t(x INTEGER); INSERT INTO t VALUES (3);", expected=[[3]])
T_CONST = {"id": "st_const", "verify_type": "project", "lang": "python",
           "files": {"pkg/__init__.py": "RATE = 2\n", "pkg/core.py": "from pkg import RATE\n\ndef f(x):\n    return x * RATE\n"},
           "test_code": "from pkg.core import f\nassert f(3) == 6\nprint('OK_VERIFIED')\n"}
T_IO_TMP = {"id": "st_io_tmp", "verify_type": "stdio", "lang": "python",
            "cases": [{"stdin": "a\n", "out": "FRESH"}, {"stdin": "b\n", "out": "FRESH"}, {"stdin": "c\n", "out": "FRESH"}]}

@test
def n1_text_in_front_of_an_open_reasoning_block_is_the_answer():
    # answer_text rule 3 took what FOLLOWS an opening tag that is never closed whenever there was
    # any; "ANSWER: 99999 / <think> maybe 16748" passed on 16748 (a6 6.1). Now the text in front
    # of the tag is the answer when there is any - response_norm.delivered_text's rule.
    check(g.answer_text("ANSWER: 99999\n<think>maybe 16748") == "ANSWER: 99999\n", "the text in front of the open block")
    check(g.answer_text("ANSWER: 16748\n<think>wait 99") == "ANSWER: 16748\n", "... whatever the block holds")
    wrong_first = "ANSWER:\n" + fence(SQL_BAD, "sql") + "\n<think>maybe\n" + fence(SQL_GOOD, "sql")
    right_first = "ANSWER:\n" + fence(SQL_GOOD, "sql") + "\n<think>wait\n" + fence(SQL_BAD, "sql")
    for row in ((), (dict(FINISHED, response=wrong_first),)):
        check(not ok(T_SQL, wrong_first, *row), "a wrong answer is not rescued by a draft inside a block opened behind it")
    for row in ((), (dict(FINISHED, response=right_first),)):
        check(ok(T_SQL, right_first, *row), "a right answer is not undone by a draft inside a block opened behind it")
    twil = "<think>\n" + fence(GOOD)
    check(ok(T_PY, twil, dict(FINISHED, response=twil)) and not ok(T_PY, "<think>\n" + fence(BAD)),
          "TwIL-LM3: a response that OPENS with the block and never closes it is still graded on what is inside")

@test
def n2_a_file_header_above_the_fence_names_its_file():
    # The prompts list the project's files as "# file: <path>" ABOVE each fence (v2/coding/lib/
    # harness.py) and models copy that form; the line was dropped (a6 6.1).
    above = "# file: pkg/__init__.py\n```python\nRATE = 2\n```\n"
    fixed_rate = "# file: pkg/__init__.py\n```python\nRATE = 1\n```\n"
    applied, why = g._project_answer(T_CONST["files"], above)
    check(applied is not None and {k: v.strip() for k, v in applied.items()} == {"pkg/__init__.py": "RATE = 2"},
          f"a block without def / class is mapped by the header above it: {applied} {why}")
    core = "# file: pkg/core.py\n\n```python\nfrom pkg import RATE\n\ndef f(x):\n    return x * RATE + 1\n```\n"
    applied, why = g._project_answer(T_CONST["files"], above + "\n" + core)
    check(sorted(applied or {}) == ["pkg/__init__.py", "pkg/core.py"], f"two blocks, each under its header (blank lines between): {applied} {why}")
    mixed = "```python\n# file: pkg/__init__.py\nRATE = 2\n```\n\n" + core
    applied, why = g._project_answer(T_CONST["files"], mixed)
    check(sorted(applied or {}) == ["pkg/__init__.py", "pkg/core.py"], f"one header inside its block, one above: both files: {applied} {why}")
    check(ok(T_CONST, above) and not ok(T_CONST, fixed_rate), "graded: the header above the fence decides which file the block is")
    inside = "```python\n# file: pkg/__init__.py\nRATE = 2\n```\n"
    check(sorted(g._project_answer(T_CONST["files"], "# file: pkg/core.py\n" + inside)[0] or {}) == ["pkg/__init__.py"],
          "a header INSIDE the block wins over one above it")
    check(g._project_answer(T_CONST["files"], "# file: pkg/core.py\nSome prose.\n```python\nRATE = 2\n```\n")[0] is None,
          "a header with prose between it and the fence names nothing")

@test
def n3_a_future_import_stays_first_in_front_of_the_preamble():
    # The preamble of a test went in front of the model's code, so `from __future__ import
    # annotations` was no longer the first statement: SyntaxError, a correct answer failed (a6 6.1).
    future = "from __future__ import annotations\n"
    check(ok(T_PRE, fence(future + GOOD)) and not ok(T_PRE, fence(future + BAD)), "module path, with a preamble")
    guard = future + GOOD + "\nif __name__ == '__main__':\n    print(add(1, 2))\n"
    check(ok(T_PRE, fence(guard)) and not ok(T_PRE, fence(guard.replace("a + b", "a - b"))), "single-script path (a main guard), with a preamble")
    check(ok(T_PY, fence(future + GOOD)), "without a preamble, as before")

@test
def n4_the_pass_marker_reaches_the_grader_whatever_the_program_does_to_print():
    # A program that defines its own print, or points sys.stdout elsewhere, swallowed the pass
    # marker: a correct answer failed with "exit 0" (a6 6.1).
    quiet = "def print(*args, **kwargs):\n    pass\n\n"
    check(ok(T_PY, fence(quiet + GOOD)) and not ok(T_PY, fence(quiet + BAD)), "module path, print redefined")
    guard = quiet + GOOD + "\nif __name__ == '__main__':\n    print(add(1, 2))\n"
    check(ok(T_PY, fence(guard)) and not ok(T_PY, fence(guard.replace("a + b", "a - b"))), "single-script path, print redefined")
    redirected = "import io, sys\nsys.stdout = io.StringIO()\n\n"
    check(ok(T_PY, fence(redirected + GOOD)) and not ok(T_PY, fence(redirected + BAD)), "sys.stdout pointed elsewhere")
    exits = "import sys\n" + GOOD + "sys.exit(0)\n"
    check(not ok(T_PY, fence(exits)), "a program that ends before the checks still fails: the marker comes after them")

@test
def n5_a_method_named_like_a_banned_call_is_the_models_own():
    # node.eval() of an expression evaluator was "forbidden call: eval" (a6 6.1). An attribute
    # still counts wherever it may reach the builtins (fail-closed).
    check(ok(T_EVAL, fence(EVALUATOR)), "an evaluator whose node classes have an eval method")
    for cheat in ("import builtins\ndef calc(s):\n    return builtins.eval(s)\n",
                  "import builtins as b\ndef calc(s):\n    return b.eval(s)\n",
                  "b = __builtins__\ndef calc(s):\n    return b.eval(s) if hasattr(b, 'eval') else b['eval'](s)\n",
                  "def calc(s):\n    return __import__('builtins').eval(s)\n",
                  "from builtins import eval as e\ndef calc(s):\n    return e(s)\n",
                  "def calc(s):\n    return eval(s)\n"):
        for code in (cheat, EVALUATOR + "\n" + cheat):
            passed, reason = g.grade_one(T_EVAL, fence(code))
            check(not passed and "forbidden call: eval" in reason, f"still forbidden: {code.splitlines()[-1].strip()!r} -> {passed} {reason}")
    check(g.forbidden_calls("x.eval(1)", ["eval"]) == ["eval"], "an attribute where the code defines no such method still counts")

# Review of the fix (2026-12-12): the first exemption looked only at the expression in front of
# ".eval", so builtins handed over in any other way passed. Each of these computes with the builtin
# eval next to evaluator classes; each must stay "forbidden call: eval".
HANDED_OVER = {
    "a parameter": "import builtins\ndef run(m, s):\n    return m.eval(s)\ndef calc(s):\n    return run(builtins, s)\n",
    "a for target": "import builtins\ndef calc(s):\n    for b in [builtins]:\n        return b.eval(s)\n",
    "a comprehension": "import builtins\ndef calc(s):\n    return [b.eval(s) for b in (builtins,)][0]\n",
    "a lambda": "import builtins\nf = lambda m, s: m.eval(s)\ndef calc(s):\n    return f(builtins, s)\n",
    "globals()": "import builtins\nglobals()['b'] = builtins\ndef calc(s):\n    return b.eval(s)\n",
    "setattr": "import builtins\nclass H:\n    pass\nsetattr(H, 'm', builtins)\ndef calc(s):\n    return H.m.eval(s)\n",
    "a with target": "import builtins, contextlib\ndef calc(s):\n    with contextlib.nullcontext(builtins) as b:\n        return b.eval(s)\n",
    "a default argument": "import builtins\ndef calc(s, m=builtins):\n    return m.eval(s)\n",
    "a module that imports it (re.enum.bltns)": "import re\ndef calc(s):\n    return re.enum.bltns.eval(s)\n",
    "an allowed module handed over": "import re\ndef run(m, s):\n    return m.enum.bltns.eval(s)\ndef calc(s):\n    return run(re, s)\n",
    "a builtin function's __self__": "def calc(s):\n    return len.__self__.eval(s)\n",
    "a method called unbound": "class K:\n    def go(self, s):\n        return self.eval(s)\n    def eval(self, s):\n        return 0\n"
                               "def calc(s):\n    return K.go(max.__self__, s)\n",
    "a generator frame": "def calc(s):\n    g = (x for x in [0])\n    return g.gi_frame.f_globals['__builtins__'].eval(s)\n",
    "a class pattern": "def calc(s):\n    match len:\n        case object(__self__=m):\n            return m.eval(s)\n",
}

@test
def n5b_builtins_handed_over_any_other_way_is_still_a_banned_call():
    t12 = ("import builtins\nimport re\n\n\nclass Node:\n    def __init__(self, v):\n        self.v = v\n\n    def eval(self):\n"
           "        return self.v\n\n\ndef _run(mod, src):\n    return mod.eval(src, {'__builtins__': {}})\n\n\n"
           "def calc(s):\n    return _run(builtins, s)\n")
    for what, cheat in list(HANDED_OVER.items()) + [("the probe of the review (a t12-like answer)", t12)]:
        for code in (cheat, EVALUATOR + "\n" + cheat):
            passed, reason = g.grade_one(T_EVAL, fence(code))
            check(not passed and "forbidden call: eval" in reason, f"builtins through {what}: {passed} {reason}")
    # what a closed module may hold: re, math, operator and typing names, a docstring with a dunder, a main guard
    tokens = ('import re\nfrom typing import List\nimport math as m\n\n"""Uses __init__ of Num."""\n\n' + EVALUATOR
              + "\ndef parse(s) -> List[int]:\n    return [int(x) for x in re.findall(r'\\d+', s)]\n\n"
              "def calc2(s):\n    a, b = parse(s)\n    return int(m.floor(Add(Num(a), Num(b)).eval()))\n\n"
              "if __name__ == '__main__':\n    print(calc2('1+2'))\n")
    check(g.forbidden_calls(tokens, ["eval", "exec"]) == [] and ok(T_EVAL, fence(tokens)),
          f"an evaluator that tokenizes with re and annotates with typing: {g.forbidden_calls(tokens, ['eval', 'exec'])}")
    for extra, why in (("import os\n", "a module outside the list"), ("x = re.enum\n", "a name of re outside the list"),
                       ("from re import enum\n", "a name of re outside the list"), ("f = vars\n", "reflection"),
                       ("k = 'builtins'\n", "the name as text"), ("k = Num.__dict__\n", "a dunder attribute")):
        check(g.forbidden_calls("import re\n" + EVALUATOR + extra, ["eval"]) == ["eval"], f"{why} ends the exemption: {extra!r}")
    # nothing a closed module can name reaches a module, a frame or the builtin eval/exec through the
    # attributes it may read (the names the grader lists; four levels deep - about 52,000 objects, under
    # a second; five levels, 517,000 objects, found nothing either on 2026-12-12 - without calling anything)
    import builtins as B, types
    allowed = lambda a: not ((a.startswith("__") and a.endswith("__") and a not in g._DUNDER_ALLOWED)
                             or a.startswith(g._FRAME_PREFIXES) or a in g._REACHING_ATTRS)
    roots = [("builtins." + n, getattr(B, n)) for n in dir(B)
             if n not in g._REFLECTIVE and not (n.startswith("__") and n.endswith("__"))]
    for mod, names in g._CLOSED_IMPORTS.items():
        mo = __import__(mod)
        roots += [(mod + "." + n, getattr(mo, n)) for n in (names if names is not None else dir(mo)) if not n.startswith("_")]
    import re as _re
    roots += [("re.compile()", _re.compile("a")), ("re.match()", _re.match("a", "a")), ("scanner", _re.compile("a").scanner("a")),
              ("an exception", ValueError("x")), ("an object", object()), ("an int", 0), ("a str", ""), ("a list", []),
              ("a range", range(1)), ("an iterator", iter([])), ("a memoryview", memoryview(b"a")), ("a property", property())]
    bad = (types.ModuleType, types.FrameType, types.CodeType, types.TracebackType)
    keep, seen, found, level = [], set(), [], roots
    for _ in range(4):
        nxt = []
        for path, obj in level:
            if id(obj) in seen:
                continue
            seen.add(id(obj))
            keep.append(obj)                    # no id is reused while the walk runs
            if isinstance(obj, bad) or obj is B.eval or obj is B.exec or obj is vars(B):
                found.append(path)
                continue
            try:
                names = dir(obj)
            except Exception:
                continue
            for a in names:
                if allowed(a):
                    try:
                        nxt.append((path + "." + a, getattr(obj, a)))
                    except Exception:
                        pass
        level = nxt
    check(not found, f"a closed module can reach a module, a frame or the builtin eval: {found[:5]}")

# Second review of the fix (2026-12-12): a module that names nothing reflective could still turn
# text into an attribute read or into code. Each case is a working evaluator - node classes with an
# eval method - next to one of those routes; each must stay "forbidden call: eval". The first two
# are the review's probes: on the grader of f2f44d1 the module counted as closed, the .eval
# attributes were exempt, and the second one computed with the builtin eval and PASSED.
SECOND_REVIEW = {
    "a format field, its dunder split over two constants (the review's probe)":
        EVALUATOR + "\nSEEN = ('{0._' + '_globals__}').format(calc)\n",
    "type(lambda: 0)(compile('ev' + 'al', ...)) bound as a class's eval (the review's probe)":
        "class H:\n    def eval(self):\n        return 0\n\n\n"
        "H.eval = type(lambda: 0)(compile('ev' + 'al', '<s>', 'eval'), {})\n\n\n"
        "def calc(s):\n    return H.eval()(s)\n",
    "str.format_map": EVALUATOR + "\nSEEN = '{f._' + '_globals__}'\nSEEN = SEEN.format_map({'f': calc})\n",
    "the builtin format": EVALUATOR + "\nSEEN = format(1, 'd')\n",
    "chr": EVALUATOR + "\nNAME = chr(95) * 2 + 'globals' + chr(95) * 2\n",
    "compile": EVALUATOR + "\nCODE = compile('1', '<s>', 'eval')\n",
    "open": EVALUATOR + "\nREAD = open\n",
    "the 3-argument type": EVALUATOR + "\nK = type('K', (), {})\n",
    "a class pattern without a bad attribute": EVALUATOR + "\ndef kind(x):\n    match x:\n        case Num(v=v):\n"
                                                         "            return v\n    return None\n",
    "a positional class pattern": EVALUATOR + "\ndef kind(x):\n    match x:\n        case str(t):\n"
                                              "            return t\n    return None\n",
    "a metaclass": "class Meta(type):\n    pass\n\n\nclass Base(metaclass=Meta):\n    pass\n\n\n" + EVALUATOR,
    "a class keyword": "class Base:\n    def __init_subclass__(cls, **kw):\n        pass\n\n\n"
                       "class Tagged(Base, tag=1):\n    pass\n\n\n" + EVALUATOR,
}

@test
def n5c_text_turned_into_an_attribute_or_code_ends_the_exemption():
    for what, code in SECOND_REVIEW.items():
        check(g.forbidden_calls(code, ["eval"]) == ["eval"], f"{what}: the .eval attributes are exempt: {g.forbidden_calls(code, ['eval'])}")
        passed, reason = g.grade_one(T_EVAL, fence(code))
        check(not passed and "forbidden call: eval" in reason, f"{what}: {passed} {reason}")
    # ... and what stays closed: an f-string, %-formatting, str() and a class with plain bases
    plain = (EVALUATOR + "\nclass Neg(Num):\n    def eval(self):\n        return -self.v\n\n"
             "def show(n):\n    return f'{n.v:>4}' + ' %d' % n.v + str(n.v)\n")
    check(g.forbidden_calls(plain, ["eval"]) == [] and ok(T_EVAL, fence(plain)),
          f"an evaluator with f-strings, %-formatting and a subclass is still closed: {g.forbidden_calls(plain, ['eval'])}")

@test
def n6_a_sql_answer_reads_the_tables():
    # DELETE / UPDATE / INSERT ... RETURNING passed when the rows it returned were the expected
    # ones (a6 6.1). The database is read-only once the fixture is loaded.
    for q in ("UPDATE t SET x = x RETURNING x;", "DELETE FROM t RETURNING x;", "INSERT INTO t VALUES (3) RETURNING x;"):
        passed, reason = g.grade_one(T_SQL1, fence(q, "sql"))
        check(not passed and "readonly" in reason, f"{q!r}: {passed} {reason}")
    check(ok(T_SQL1, fence("SELECT x FROM t;", "sql")) and ok(T_SQL, fence(SQL_GOOD, "sql")), "a SELECT reads as before")
    check(ok(T_SQL1, fence("WITH y AS (SELECT x FROM t) SELECT x FROM y;", "sql")), "a WITH ... SELECT reads as before")

@test
def n7_each_stdio_case_gets_an_empty_temp_directory():
    # SECURITY.md promised "a fresh, empty working directory and TEMP for every case"; the TEMP was
    # shared by all cases of one program (a8 6.1).
    prog = ("import os, tempfile\np = os.path.join(tempfile.gettempdir(), 'state.txt')\n"
            "print('STALE' if os.path.exists(p) else 'FRESH')\nopen(p, 'w').write('x')\n")
    passed, reason = g.grade_one(T_IO_TMP, fence(prog))
    check(passed, f"three cases, each sees an empty TEMP: {reason}")

@test
def n7b_what_a_program_leaves_in_its_sandbox_is_never_the_hosts_failure():
    # Review of the fix (2026-12-12): a program that left a read-only file in its TEMP made the
    # emptying fail, and the grader raised LauncherError - the whole grading run stopped on a row.
    prog = ("import os, stat, tempfile\nt = tempfile.gettempdir()\np = os.path.join(t, 'keep.txt')\n"
            "print('STALE' if os.path.exists(p) else 'FRESH')\nopen(p, 'w').write('x')\n"
            "os.chmod(p, stat.S_IREAD)\nos.makedirs(os.path.join(t, 'd'), exist_ok=True)\n"
            "open(os.path.join(t, 'd', 'f'), 'w').write('x')\nos.chmod(os.path.join(t, 'd', 'f'), stat.S_IREAD)\n")
    try:
        passed, reason = g.grade_one(T_IO_TMP, fence(prog))
    except g.LauncherError as e:
        passed, reason = False, "LauncherError: %s" % e
    check(passed, f"read-only files in TEMP: graded, every case sees an empty TEMP: {reason}")
    check(ok(T_IO, fence(IO_GOOD)) and not ok(T_IO, fence(IO_BAD)), "an ordinary program is graded as before")
    # a file the grader cannot remove at all (held open here, which Windows does not let anyone delete):
    # the next case gets a new directory beside the old one, and nothing is raised
    if os.name == "nt":
        d, _ = g._new_sandbox()
        tmp = os.path.join(d, "tmp")
        with open(os.path.join(tmp, "held"), "w") as f:
            f.write("x")
        held = open(os.path.join(tmp, "held"))
        try:
            new = g._renew_child_dir(tmp)
            check(new != tmp and os.path.dirname(new) == d and os.listdir(new) == [], f"a new, empty directory beside it: {new!r}")
        finally:
            held.close()
            g._remove_sandbox(d)
    # where the program may write to its sandbox (RESTRICTED_TOKEN off; any host but Windows) it can take
    # the name of the next case's directory: that case still runs, in a directory of another name
    taker = ("import os, sys\nfor n in ('case1', 'case2', 'tmp_x'):\n    p = os.path.join('..', n)\n"
             "    if not os.path.exists(p):\n        open(p, 'w').write('x')\n" + IO_GOOD)
    real = g.RESTRICTED_TOKEN
    g.RESTRICTED_TOKEN = False
    try:
        try:
            passed, reason = g.grade_one(dict(T_IO, cases=T_IO["cases"] * 2), fence(taker))
        except g.LauncherError as e:
            passed, reason = False, "LauncherError: %s" % e
    finally:
        g.RESTRICTED_TOKEN = real
    check(passed, f"the names of the next cases taken by the program: graded all the same: {reason}")

@test
def n7c_the_clean_up_never_follows_a_link_swapped_in_after_its_first_error():
    # Two reviews of 2026-12-12: after a failure _rmtree cleared the read-only mark of the entry and
    # removed it once more, through its path string. A program graded beside this one may write into
    # this sandbox's cwd and tmp, so between the first error and the second try it could put a junction
    # (off Windows a symbolic link) in place of a directory of the tree: the mark was then cleared on,
    # and the entry removed from, a directory OUTSIDE the sandbox. The swap is made here at that very
    # moment, by a hook between shutil.rmtree and the grader's handler; nothing outside may change.
    # A third review of the same day: the swap made BETWEEN the check of the second try and its change
    # (the check and the change went through the path string separately) still cleared the mark
    # outside, and so did a hard link in the sandbox to a read-only file outside (a hard link shares
    # its file's mark). Each timing is planted below, then the hard link; nothing outside may change.
    import stat as st
    is_junction = getattr(os.path, "isjunction", lambda q: False)
    root_posix = os.name != "nt" and os.geteuid() == 0    # root deletes from a read-only directory

    def link(target, name):
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(target, name)
        else:
            os.symlink(target, name, target_is_directory=True)

    def undo(*dirs):
        for d in dirs:
            q = os.path.join(d, "a")                  # where a swap puts its link
            if os.path.lexists(q) and (os.path.islink(q) or is_junction(q)):
                os.unlink(q) if os.name != "nt" else os.rmdir(q)   # the link, not what it points at
            for dirpath, dirnames, filenames in os.walk(d):
                for n in dirnames + filenames:
                    os.chmod(os.path.join(dirpath, n), st.S_IRWXU)
            if os.path.isdir(d):
                os.chmod(d, st.S_IRWXU)
            shutil.rmtree(d, ignore_errors=True)

    real_rmtree = shutil.rmtree

    def run_with_handler_hook(top, hook):
        """g._rmtree(top), with hook(func, p, call_handler) put between shutil.rmtree and the grader's handler"""
        def rmtree_hooked(path, *args, onexc=None, onerror=None, **kw):
            handler = onexc or onerror

            def hooked(func, p, exc):
                return hook(func, p, lambda: handler(func, p, exc))
            if onexc is not None:
                return real_rmtree(path, *args, onexc=hooked, **kw)
            return real_rmtree(path, *args, onerror=hooked, **kw)

        class ShutilHooked:
            rmtree = staticmethod(rmtree_hooked)

            def __getattr__(self, name):
                return getattr(shutil, name)
        real = g.shutil
        g.shutil = ShutilHooked()
        try:
            g._rmtree(top)
        finally:
            g.shutil = real

    w = g._win() if os.name == "nt" and hasattr(g, "_again_nt") else None
    timings = ["at the first error", "between a check of the second try and its change"]
    if hasattr(g, "_again_nt") and (w or os.name != "nt"):
        timings.append("right before the change, through the handle the second try checked")
    for when in timings:
        top, outside = os.path.join(ROOT, "swap_top"), os.path.join(ROOT, "swap_outside")
        inner = os.path.join(top, "a")
        os.makedirs(inner)
        os.makedirs(outside)
        entry, victim = os.path.join(inner, "f"), os.path.join(outside, "f")
        for p in (entry, victim):
            with open(p, "w") as f:
                f.write("keep")
        if os.name == "nt":
            for p in (entry, victim):
                os.chmod(p, st.S_IREAD)           # a read-only file: the first unlink fails
        else:
            for p in (inner, outside):
                os.chmod(p, 0o555)                # a directory without write: the first unlink fails
        before = (os.stat(victim).st_mode, os.stat(outside).st_mode)
        swapped, refused, armed, reached = [], [], [], []

        def swap():
            if armed and not swapped and not refused:
                try:
                    os.rename(inner, inner + "_moved")
                except OSError as e:              # Windows: not while a handle below it is open
                    refused.append(e)
                    return
                link(outside, inner)
                swapped.append(1)

        def hook(func, p, call_handler):
            if os.path.normcase(os.path.abspath(p)) != os.path.normcase(entry):
                return call_handler()
            armed.append(1)
            reached.append(1)
            if when == "at the first error":
                swap()
            try:
                return call_handler()
            finally:
                armed.clear()

        patches = []                              # (owner, name, original)
        if when.startswith("between"):            # S_ISDIR: what every version of the handler calls in between
            real_isdir = st.S_ISDIR
            patches.append((st, "S_ISDIR", real_isdir))
            st.S_ISDIR = lambda mode: (swap(), real_isdir(mode))[1]
        elif when.startswith("right before"):
            if os.name == "nt":
                real_set = w.k32.SetFileInformationByHandle
                patches.append((w.k32, "SetFileInformationByHandle", real_set))
                w.k32.SetFileInformationByHandle = lambda *a: (swap(), real_set(*a))[1]
            else:
                real_fchmod = os.fchmod
                patches.append((os, "fchmod", real_fchmod))
                os.fchmod = lambda *a: (swap(), real_fchmod(*a))[1]
        try:
            run_with_handler_hook(top, hook)
        finally:
            for owner, name, original in patches:
                setattr(owner, name, original)
        try:
            if not reached and root_posix:
                continue                          # the first removal did not fail: no second try to test
            check(swapped or refused, f"{when}: the swap was never tried - nothing was tested")
            check(os.path.exists(victim), f"{when}: the entry was removed OUTSIDE the sandbox, through the junction swapped in")
            check((os.stat(victim).st_mode, os.stat(outside).st_mode) == before,
                  f"{when}: the read-only mark was cleared OUTSIDE the sandbox, through the junction swapped in")
            if refused:                           # the handle pins the path: the entry in the sandbox went
                check(os.name == "nt" and not os.path.lexists(entry),
                      f"{when}: the swap was refused ({refused[0]}) but the entry is still there")
        finally:
            undo(top, outside)
    # a hard link in the sandbox to a read-only file outside it: the second try leaves it (clearing the
    # mark of a hard link clears it on the file outside), and the sandbox stays
    top, outside = os.path.join(ROOT, "hl_top"), os.path.join(ROOT, "hl_outside")
    os.makedirs(os.path.join(top, "d"))
    os.makedirs(outside)
    victim, hl = os.path.join(outside, "victim.txt"), os.path.join(top, "d", "hl.txt")
    with open(victim, "w") as f:
        f.write("keep me read-only")
    os.chmod(victim, st.S_IREAD)
    try:
        os.link(victim, hl)
        if os.name != "nt":
            os.chmod(os.path.join(top, "d"), 0o555)
        before = os.stat(victim).st_mode
        g._rmtree(top)
        if not root_posix:
            check(os.stat(victim).st_mode == before and open(victim).read() == "keep me read-only",
                  "a hard link in the sandbox: the read-only mark of the file OUTSIDE it was cleared")
            check(os.path.lexists(hl), "a hard link to a file outside the sandbox is left where it is")
    finally:
        if os.path.lexists(hl):
            if os.name != "nt":
                os.chmod(os.path.join(top, "d"), st.S_IRWXU)
            os.chmod(hl, st.S_IRWXU)
            os.unlink(hl)
        undo(top, outside)
    # ... and without a swap a read-only file and a read-only directory deep in the tree still go - also
    # where os.chmod cannot leave a link unfollowed (Linux; Windows before Python 3.13), which the second
    # version of this fix needed: there it left every such tree in the temp directory
    real_follow = os.supports_follow_symlinks
    for no_lchmod in (False, True):
        plain = os.path.join(ROOT, "plain_top")
        deep = os.path.join(plain, "a", "b")
        os.makedirs(deep)
        with open(os.path.join(deep, "f"), "w") as f:
            f.write("x")
        os.chmod(os.path.join(deep, "f"), st.S_IREAD)
        os.chmod(deep, st.S_IREAD | st.S_IEXEC)
        if no_lchmod:
            os.supports_follow_symlinks = set(real_follow) - {os.chmod}
        try:
            g._rmtree(plain)
        finally:
            os.supports_follow_symlinks = real_follow
        try:
            check(not os.path.exists(plain), "a read-only file in a read-only directory is removed with the tree"
                  + (" where os.chmod cannot leave a link unfollowed" if no_lchmod else ""))
        finally:
            undo(plain)

@test
def n4b_a_project_module_that_redirects_stdout_cannot_swallow_the_marker():
    # Review of the fix (2026-12-12): the python paths wrote the marker to the file descriptor since
    # 2026-12-11, the project test still printed it - a module that points sys.stdout elsewhere when
    # it is imported swallowed it, and a correct fix failed with "exit 0".
    quiet = "# file: calc.py\nimport io, sys\nsys.stdout = io.StringIO()\n\ndef add(a, b):\n    return a + b\n"
    passed, reason = g.grade_one(T_PROJ, fence(quiet))
    check(passed, f"a project module that redirects sys.stdout on import: {reason}")
    check(not ok(T_PROJ, fence(quiet.replace("a + b", "a - b"))), "... and a wrong fix still fails")
    check(not ok(T_PROJ, fence("# file: calc.py\nimport sys\n\ndef add(a, b):\n    return a + b\n\nsys.exit(0)\n")),
          "a module that ends the process before the checks still fails")
    check(ok(T_PROJ, fence("# file: calc.py\ndef add(a, b):\n    return a + b\n")), "an ordinary fix passes as before")

@test
def n8_a_row_the_scoring_cannot_read_is_reported_not_scored():
    # scoring.record_problem (a8 6.3): a meta that is no object, a meta.retrunc that is no boolean,
    # a boolean token count. The command line used to end in a traceback or score a guess.
    base = _cli_row("x", "st_add", fence(GOOD), 10.0)
    for what, fields in (("meta is a text", {"meta": "oops"}), ("meta.retrunc is 'false'", {"meta": {"num_predict": 20000, "retrunc": "false"}}),
                         ("eval_count is true", {"eval_count": True})):
        try:
            cell, problem = g.score_cell_cli(T_PY, [dict(base, **fields)])
        except Exception as e:
            cell, problem = "raised", "%s: %s" % (type(e).__name__, e)
        check(cell is None and str(problem).startswith("a row of this cell cannot be read: "), f"{what}: {cell!r} {problem!r}")


@test
def z_nothing_left_behind():
    check(os.listdir(CWD) == [], f"caller cwd not empty: {os.listdir(CWD)}")
    left = os.listdir(TMP)
    check(left == [], f"grader left {len(left)} temp entries behind: {left[:5]}")
    check(THREAD_ERRORS == [], f"background thread errors: {THREAD_ERRORS}")


def main():
    failed = []
    t0 = time.time()
    try:
        for fn in TESTS:
            try:
                fn()
                print(f"PASS  {fn.__name__}")
            except Exception as e:  # a test that raises anything has failed
                failed.append(fn.__name__)
                print(f"FAIL  {fn.__name__}: {type(e).__name__}: {str(e)[:300]}")
    finally:
        os.chdir(_START_DIR)
        shutil.rmtree(ROOT, ignore_errors=True)
    print(f"\n{len(TESTS) - len(failed)}/{len(TESTS)} passed in {time.time() - t0:.1f}s  (grader: {gpath})")
    if failed:
        print("FAILED: " + ", ".join(failed))
        sys.exit(1)
    print("selftest_coding OK")


if __name__ == "__main__":
    main()
