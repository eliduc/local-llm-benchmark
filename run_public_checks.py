# -*- coding: utf-8 -*-
"""run_public_checks.py - one command for a reader of the repository. Standard library only.

It runs, one after the other, the checks that pass in a clean clone - a folder that holds the files of the
repository and nothing else - and prints one line per check and a total.

    python -B run_public_checks.py                  every check (17; half an hour to more than an hour)
    python -B run_public_checks.py --quick          without the checks marked "long" below (10 checks; two
                                                    to six minutes)
    python -B run_public_checks.py --needs-windows  only the checks that are bound to Windows (see below)
    python -B run_public_checks.py --list           print the commands and run nothing
    python -B run_public_checks.py --only TEXT      only the checks whose command holds TEXT

Exit code: 0 when every check that was run passed; 1 when one failed or ran out of time; 2 when the
command line was not understood or no check was left to run.

WINDOWS. The benchmark is graded on Windows, and four checks of the list are bound to it. They run answers
of the wrong-answer sets, or other programs, under a limit on memory and on the number of processes that
is a Windows Job Object (in the sandbox of the grader and in the harness of the agentic suite). On another
system there is no such limit.
  * v2/coding/selftest.py runs wrong answers that take memory without end. On Linux it used up all
    memory of the test machine (measured on 2026-12-09), so it must NOT be run there.
  * selftest_coding.py passes 93 of its 94 checks on Linux; one check counts the variables a graded
    program sees, and on Linux the Python interpreter adds one of its own (LC_CTYPE).
  * v2/longctx_code/selftest.py and v2/agentic/selftest.py run programs under the same kind of limit
    and were not tried on another system.
On a system other than Windows this command does not start these four: their lines say SKIP and why,
and the exit code is that of the other 13. The other 13 also passed on Linux (Python 3.12).

What is NOT in the list, and why: the selftests that need material which is not in the repository - the
corpus of model answers, the live sets of Benchmark v2.0, files that are held back (README.md, "Running
the selftests", names each of them). They fail in a clone, and that is not a defect of the clone. The
PowerShell selftests are among them, so this command needs Python only.

Two selftests of the list - selftest_descriptions.py and selftest_wtf.py - skip the checks that need the
WTF task set, which is third-party material and is not published. They say so ("SKIP: the optional
external set is not here"), and the line of the check carries a note.

A check is a command that ends with exit code 0. Its output is not shown unless it fails; then the last
lines are printed. The checks run one at a time on purpose: several of them measure time, and a busy
machine makes such a check report "host too busy" in place of a result.
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ON_WINDOWS = os.name == "nt"
TIMEOUT = 3600            # seconds for one check; the longest took 1,258 s when it was last measured (README.md)
TAIL = 15                 # lines of output shown for a failed check

# why a check is bound to Windows
NO_MEMORY_LIMIT = ("needs Windows: it runs wrong answers that take memory without end, and the grader limits "
                   "memory on Windows only. On Linux it used up all memory of the test machine")
ONE_CHECK_FAILS = ("needs Windows: on Linux one of its 94 checks fails (the interpreter of a graded program adds "
                   "the variable LC_CTYPE to the environment that the check counts)")
NOT_TRIED = ("needs Windows: it runs programs under a memory limit that exists on Windows only (a Job Object), "
             "and it was not tried on another system")

# (command after "python -B", long, what it checks, why it is bound to Windows or None).
# "long": the check took more than a minute when the list was measured (2026-12-09, Python 3.14, the grading
# workstation, busy with other jobs; README.md gives the times). The checks without a reason in the last
# field also passed on Linux (2026-12-09, Python 3.12).
CHECKS = [
    (["repo_guard.py", "--self-test"], False, "the rules of the repository's guard, tried on made-up cases", None),
    (["repo_guard.py"], False, "no file of the repository holds private or live material", None),
    (["scoring.py"], False, "the scoring rules of the published tables", None),
    (["selftest_norm.py"], False, "how a stored answer is normalised before grading", None),
    (["selftest_normalize_guard.py"], False, "the normalisation tools refuse the files they must not touch", None),
    (["selftest_reason_audit.py"], True, "the reasoning grader, on the cases of the audits", None),
    (["selftest_reason.py"], True, "the reasoning grader", None),
    (["selftest_coding.py"], True, "the coding grader and the sandbox it runs answers in", ONE_CHECK_FAILS),
    (["selftest_coding_tests.py"], True, "the coding task files", None),
    (["selftest_descriptions.py"], False, "the published task descriptions say what the tests check", None),
    (["selftest_wtf.py"], False, "the descriptions of the WTF tasks (the task set itself is not published)", None),
    (["gen_longctx.py", "--check"], False, "the long-context task file is what its generator writes", None),
    ([os.path.join("v2", "coding", "selftest.py")], True, "Benchmark v2.0, coding suite (public set)", NO_MEMORY_LIMIT),
    ([os.path.join("v2", "reasoning", "selftest.py")], False, "Benchmark v2.0, reasoning suite (public set)", None),
    ([os.path.join("v2", "text", "selftest.py")], False, "Benchmark v2.0, text suite (public set)", None),
    ([os.path.join("v2", "longctx_code", "selftest.py")], True, "Benchmark v2.0, long-context code suite (public set)",
     NOT_TRIED),
    ([os.path.join("v2", "agentic", "selftest.py")], True, "Benchmark v2.0, agentic suite (public set)", NOT_TRIED),
]


def out(msg=""):
    sys.stdout.write(msg + "\n")
    sys.stdout.flush()


def shown(cmd):
    return "python -B " + " ".join(cmd).replace("\\", "/")


def run_check(cmd, needs_windows):
    """-> (state, seconds, note, tail). state: "PASS", "FAIL", "TIME" or "SKIP"."""
    if needs_windows and not ON_WINDOWS:
        return "SKIP", 0.0, needs_windows, []                # not started: see WINDOWS in the head of this file
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    t0 = time.time()
    try:
        p = subprocess.run([sys.executable, "-B"] + cmd, cwd=HERE, env=env, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=TIMEOUT)
    except subprocess.TimeoutExpired as e:
        text = (e.stdout or b"").decode("utf-8", "replace")
        return "TIME", time.time() - t0, "no result after %d s" % TIMEOUT, text.splitlines()[-TAIL:]
    secs = time.time() - t0
    lines = p.stdout.decode("utf-8", "replace").splitlines()
    if cmd == ["repo_guard.py"] and p.returncode == 2 and not os.path.exists(os.path.join(HERE, ".git")):
        return "SKIP", secs, "this folder is not a git repository (an unpacked archive?): the guard reads the " \
                             "files from git, so they were not checked", []
    if p.returncode != 0:
        return "FAIL", secs, "exit code %d" % p.returncode, lines[-TAIL:]
    # a selftest prints one line "SKIP  <name of the check>: <why>" for each check it did not run
    skipped = [ln for ln in lines if ln.startswith("SKIP ")]
    note = ""
    if skipped:
        external = any("optional external set is not here" in ln for ln in skipped)
        note = "%d of its checks were skipped%s" % (len(skipped), ": the optional external set is not here"
                                                    if external else " (its output says why)")
    return "PASS", secs, note, []


def main(argv):
    quick = False
    only = None
    listing = False
    windows_only = False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--quick":
            quick = True
        elif a == "--needs-windows":
            windows_only = True
        elif a == "--list":
            listing = True
        elif a == "--only" and i + 1 < len(argv):
            i += 1
            only = argv[i]
        else:
            out(__doc__)
            return 2
        i += 1
    checks = [c for c in CHECKS if not (quick and c[1]) and (only is None or only in shown(c[0]))
              and (c[3] is not None or not windows_only)]
    if not checks:
        out("run_public_checks: no check matches")
        return 2
    if listing:
        for cmd, long, what, needs_windows in checks:
            out("%-46s %-5s %-8s %s" % (shown(cmd), "long" if long else "", "Windows" if needs_windows else "", what))
        return 0
    try:
        sys.stdout.reconfigure(errors="backslashreplace")
    except Exception:
        pass
    out("run_public_checks: %d check(s), one at a time, with Python %s on %s"
        % (len(checks), sys.version.split()[0], "Windows" if ON_WINDOWS else sys.platform))
    counts = {"PASS": 0, "FAIL": 0, "TIME": 0, "SKIP": 0}
    t0 = time.time()
    for cmd, _long, _what, needs_windows in checks:
        state, secs, note, tail = run_check(cmd, needs_windows)
        counts[state] += 1
        out("%-4s  %-46s %7.1f s%s" % (state, shown(cmd), secs, ("   " + note) if note else ""))
        for ln in tail:
            out("        | " + ln[:300])
    failed = counts["FAIL"] + counts["TIME"]
    left_out = len(CHECKS) - len(checks)
    out("run_public_checks: %d passed, %d failed, %d skipped, of %d check(s) in %.0f s%s"
        % (counts["PASS"], failed, counts["SKIP"], len(checks), time.time() - t0,
           (" (%d check(s) of the full list were left out)" % left_out) if left_out else ""))
    if failed:
        out("run_public_checks: FAILED")
        return 1
    if not counts["PASS"]:
        out("run_public_checks: no check could run here")
        return 2
    out("run_public_checks: OK%s" % (" - the skipped checks were not made" if counts["SKIP"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
