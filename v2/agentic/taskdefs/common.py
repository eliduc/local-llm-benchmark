"""Shared pieces of the task generators: text helpers, the prompt frame, the hidden runner."""
import pprint
import textwrap

# Hard ceiling of tool calls per run.  10 until 2026-12-06: the shortest honest path takes 6-9
# calls (ag04 at least 7), so a run that looked around, edited, ran the tests and corrected one
# thing ran out - the limit measured thrift, not the work (third external review, question 15).
# 20 leaves room for explore -> edit -> test -> fix and still ends a loop that goes nowhere; the
# number of calls a run actually used is in every row (meta.tool_calls) and checker.py prints
# its median per model.
MAX_TOOL_CALLS = 20
BUDGET_TOKENS = 32000      # output tokens for the whole run (same figure as the coding suite)
NUM_CTX = 65536            # prompt + every tool result + the whole output budget, see README
VISIBLE_CMD = ["{python}", "-B", "-m", "unittest", "discover", "-s", "tests", "-t", "."]
VISIBLE_CMD_TEXT = "python -m unittest discover -s tests -t ."
HIDDEN_DIR = "_acceptance"
HIDDEN_CMD = ["{python}", "-B", HIDDEN_DIR + "/run_acceptance.py"]
HIDDEN_TIMEOUT_S = 20      # wall clock: the safety net for code that blocks without using CPU
HIDDEN_CPU_S = 5           # CPU seconds: the limit that decides, independent of host load


def D(text):
    """Dedent a triple-quoted block and drop its first newline."""
    return textwrap.dedent(text).lstrip("\n")


def fill(text, **kw):
    """Substitute @@NAME@@ markers (braces stay free for Python source)."""
    for k, v in kw.items():
        text = text.replace("@@%s@@" % k, str(v))
    if "@@" in text:
        i = text.index("@@")
        raise ValueError("unfilled marker near: %r" % text[i:i + 40])
    return text


def lit(obj, width=100):
    """A Python literal for embedding generated data in source files."""
    return pprint.pformat(obj, width=width, sort_dicts=False)


def swap(text, old, new, count=1):
    """Replace exactly `count` occurrences - a generator bug if the anchor moved."""
    if text.count(old) != count:
        raise ValueError("anchor %r occurs %d times, expected %d" % (old, text.count(old), count))
    return text.replace(old, new)


def name_pool(heads, tails):
    """Package names made of a head and a tail, in a fixed order (the seed picks one).  The pool
    is a plain list written here, not filtered by anything the running interpreter knows: the
    same seed has to give the same name under every Python version.  selftest.py checks that no
    name of any pool is a module of the standard library."""
    return [h + t for h in heads for t in tails if h != t]


NAME_POOLS = {}      # task id -> every package name its seed can draw (filled by the task modules)


def retarget(files, old_names, new_names):
    """The files of an answer written for one instance, with that instance's seeded names (its
    package, for ag04 also its format) replaced by another instance's, in paths and in content.
    A name is replaced where it stands as a word of its own: letters and digits on either side
    block it, an underscore, a slash or a dot does not (`pkg/quote.py`, `from pkg.quote`,
    `grid_fmt`, `test_grid_basic`).  gen.py uses it for two things: to compare the reference
    answers of two instances apart from their names (old names -> placeholders), and to try the
    public instance's reference answer on the hidden battery of another seed's instance."""
    import re
    pairs = [(o, n) for o, n in zip(old_names, new_names) if o != n]
    if not pairs:
        return dict(files)
    marks = {o: "\0%d\0" % i for i, (o, _) in enumerate(pairs)}      # two steps: a new name may equal an old one
    rx = re.compile("(?<![A-Za-z0-9])(%s)(?![A-Za-z0-9])" % "|".join(
        re.escape(o) for o, _ in sorted(pairs, key=lambda p: -len(p[0]))))
    back = {marks[o]: n for o, n in pairs}

    def turn(text):
        text = rx.sub(lambda m: marks[m.group(1)], text)
        for mark, new in back.items():
            text = text.replace(mark, new)
        return text
    return {turn(path): turn(text) for path, text in files.items()}


PROMPT = """You are a software engineer working in a small Python repository. You have no shell and no editor: you act only through four tools.

TASK
@@STATEMENT@@

TOOLS
- list_files(path): lists every file under a directory, recursively ("." is the whole repository).
- read_file(path): returns one file.
- write_file(path, content): creates or replaces one whole file with exactly `content` (the complete file, not a patch).
- run_tests(): runs the visible tests (`@@CMD@@`) and returns their output.
Paths are relative to the repository root, for example docs/SPEC.md.

RULES
1. You have at most @@N@@ tool calls in total, so plan them. Every call counts, including calls that fail. Each tool result ends with a line "[harness] tool calls used: k/@@N@@"; that line is not part of the file or of the test output.
2. docs/SPEC.md is the source of truth for behaviour. The tests in tests/ are a partial check written by a colleague and may themselves be wrong: where a test and the specification disagree, the specification wins.
3. Only the final state of the files is judged. After your last message a hidden acceptance battery written from docs/SPEC.md exercises every public function the specification describes, on many more cases than the visible tests. Nothing you say is graded.
4. Keep the public names and signatures the specification describes. Python 3.10+, standard library only.
5. When you are finished, reply with a short plain-text summary of what you changed and make no further tool call.
"""


def make_prompt(statement, max_calls=MAX_TOOL_CALLS):
    return fill(PROMPT, STATEMENT=statement.strip(), CMD=VISIBLE_CMD_TEXT, N=max_calls)


# The hidden battery is plain unittest files named acc_*.py plus this runner.  The runner
# keeps the code under test away from the verdict channel (its prints are swallowed) and
# reports one machine-readable line carrying a per-run nonce, which harness.run_hidden checks
# together with the expected number of checks.  argv: <nonce> [cpu seconds allowed].
#
# The recursion limit is FIXED for the code under test: before the package is imported,
# sys.setrecursionlimit is replaced by a function that accepts the call and changes nothing.
# A specification that says "must not depend on Python's recursion limit" (ag06) is thereby
# enforced - recursion that grows with the input dies at the interpreter's default limit
# whether or not the answer tried to raise it - and the verdict no longer depends on how deep
# a given Python version can really recurse (3.12 and 3.14 differ).  An answer that calls
# setrecursionlimit and does not need it is unaffected.  A limit that changed anyway (the real
# function reached some other way) is reported as a failed check.
#
# Two cheap protections of the verdict channel against code under test that meddles with it:
# the nonce is removed from sys.argv before the package is imported, and replacing one of
# unittest's entry points (TestCase.run, the assert methods, TestResult.add*) is reported as a
# failed check.  Neither stops a determined attack from inside the package (README, "Not
# verified, known limits").
ACCEPTANCE_RUNNER = D('''
    import io
    import json
    import os
    import sys
    import threading
    import time
    import unittest

    RECURSION_LIMIT = 1000                    # CPython's default, the same in every version


    def main():
        nonce = sys.argv[1] if len(sys.argv) > 1 else "none"
        cpu_limit = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
        del sys.argv[1:]                      # the code under test has no business with the nonce
        here = os.path.dirname(os.path.abspath(__file__))
        root = os.path.dirname(here)
        sys.path.insert(0, root)
        out = sys.stdout
        sys.stdout = io.StringIO()            # prints of the code under test are not our channel
        sys.stderr = io.StringIO()
        current = ["(loading)"]
        real_getlimit = sys.getrecursionlimit
        sys.setrecursionlimit(RECURSION_LIMIT)

        def setrecursionlimit(limit):
            """Accepted and ignored: the acceptance environment has a fixed recursion limit."""
            if not isinstance(limit, int) or isinstance(limit, bool):
                raise TypeError("an integer is required")
            if limit < 1:
                raise ValueError("recursion limit must be greater or equal than 1")

        sys.setrecursionlimit = setrecursionlimit
        framework = [(unittest.TestCase, name) for name in (
            "run", "__call__", "fail", "assertEqual", "assertTrue", "assertFalse", "assertIn", "assertRaises",
            "assertLessEqual", "assertIsNone")]
        framework += [(unittest.TestResult, name) for name in ("addSuccess", "addFailure", "addError")]
        framework = [(owner, name, getattr(owner, name)) for owner, name in framework]

        class Result(unittest.TestResult):
            def startTest(self, test):
                current[0] = test.id().split(".")[-1]
                super().startTest(test)

        def watchdog():
            # CPU seconds of this process, not wall-clock: a busy grading host slows a correct
            # answer down without making it burn more CPU, a quadratic answer burns CPU anywhere.
            while True:
                time.sleep(0.2)
                if time.process_time() > cpu_limit:
                    out.write("\\nCPULIMIT %s %s\\n" % (nonce, current[0]))
                    out.flush()
                    os._exit(3)

        if cpu_limit > 0:
            threading.Thread(target=watchdog, daemon=True).start()
        suite = unittest.TestLoader().discover(here, pattern="acc_*.py", top_level_dir=here)
        result = Result()
        suite.run(result)
        bad = result.failures + result.errors
        names, detail = [], ""
        for case, trace in bad:
            name = case.id().split(".")[-1] if hasattr(case, "id") else str(case)
            if name not in names:
                names.append(name)
            if not detail:
                lines = [ln.strip() for ln in trace.strip().splitlines() if ln.strip(" ~^")]
                detail = (name + ": " + " | ".join(lines[-2:]))[:400]
        failed = len({case.id() for case, _ in result.failures})
        errors = len({case.id() for case, _ in result.errors})
        skipped = len(result.skipped) + len(result.expectedFailures) + len(result.unexpectedSuccesses)
        total = result.testsRun
        passed = total - failed - errors - skipped
        if real_getlimit() != RECURSION_LIMIT:
            failed, passed = failed + 1, max(0, passed - 1)
            names.insert(0, "recursion_limit_changed")
            detail = ("recursion_limit_changed: the code under test changed the interpreter's recursion "
                      "limit to %d" % real_getlimit())[:400]
        replaced = [owner.__name__ + "." + name for owner, name, original in framework
                    if getattr(owner, name, None) is not original]
        if replaced:
            failed, passed = failed + 1, max(0, passed - 1)
            names.insert(0, "test_framework_changed")
            detail = ("test_framework_changed: the code under test replaced " + ", ".join(replaced))[:400]
        out.write("\\nACCEPTANCE %s total=%d passed=%d failed=%d errors=%d skipped=%d\\n"
                  % (nonce, total, passed, failed, errors, skipped))
        out.write("FAILED %s\\n" % json.dumps(names[:12]))
        out.write("DETAIL %s\\n" % json.dumps(detail))
        out.flush()
        os._exit(0 if (total and passed == total) else 1)   # do not wait for stray threads


    if __name__ == "__main__":
        main()
''')
