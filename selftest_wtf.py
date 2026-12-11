# -*- coding: utf-8 -*-
"""Regression tests for the WTF-2026 hidden cases (tests_wtf.json) and the WTF descriptions.

    python -B selftest_wtf.py            everything; about 3 minutes on an idle host (five programs
                                         each have to burn 45 s of CPU, they run side by side)
    python -B selftest_wtf.py --quick    skip those five and the regeneration check, about 1 minute
    python -B selftest_wtf.py --tests P --descriptions Q
                                         the same tests against other copies, e.g. the pre-audit
                                         backup, to see what the old files get wrong
    python -B selftest_wtf.py --gen-cases P
                                         with another copy of wtf_oracles/gen_cases.py (it still
                                         takes the oracles and case builders from wtf_oracles/)

Exits non-zero if any test fails.

This file lives in the benchmark directory (a `selftest_*.py` glob finds it) and needs nothing
outside it: the case generators and oracles are in wtf_oracles/, the CPU-metering runner in
wtf_tools/. It replaces wtf_oracles/selftest_wtf.py, from which it differs in three ways:

  * TIME IS CPU TIME. The judge's limit is 15 s of wall clock per case, and the grading host is
    shared (a CPU-bound child was measured at 0.12 of a core during the audit fix). "This program
    times out", asked of the judge on a busy host, is true of programs that would pass on an idle
    one - the old selftest would then certify a hidden case that separates nothing. Here every
    claim of the form "cannot finish inside the limit" is proved by letting the program burn
    CPU_PROOF = 3 x LIMIT seconds of CPU without finishing, and every claim "fits the limit
    comfortably" is a bound on the CPU seconds it used. A host too busy to measure fails the
    test with a message saying so; it never turns into a verdict.
    Why 3 x (review note 2026-12-06; it was 2 x): CPU time is not a constant of the program -
    the same work costs more CPU seconds on a loaded host. The quadratic wtf_a fixture used
    1.8 s, 2.5-3.9 s and 4.4 s of CPU in different runs of that day, 2.4x apart. A program
    still running after 3 x LIMIT is certified wrongly only if the load stretches its CPU time
    more than threefold. (The five programs proved this way need hours, not minutes.)
    The runs THROUGH THE JUDGE keep the judge's own 15 s wall clock - that is the path a model's
    answer takes. Where such a run reports a timeout for a program this file expects to end
    quickly, grade() asks again without the clock: if the program then ends in time by its
    answers, the verdict used is that one and the run is marked "host busy" in the output; the
    wall-clock expiry is never read as a property of the program.
  * wtf_d has a "state search times out" fixture like b, c and e (review note).
  * the checks of test_descriptions.py that are not about WTF (text t09, reasoning t07, the
    overall structure) moved to selftest_descriptions.py.

Why the hidden cases exist (audit 2026-12-05, Error #1). The five WTF tasks were graded on the
samples printed in their statements and nothing else, while the published report said "hidden
tests of the final". 9 of the 10 counted WTF passes were programs that reproduce the samples. On
wtf_a: four print the cheaper of the two single-vertex cuts (3045, 157, 3456 on the audit's trees
instead of 1299, 115, 2448), two print values BELOW the true ones (1263, 103, 2304), one considers
only single-vertex and single-edge cuts, one takes a minimum over the wrong set of clusters. On
wtf_c: a declared "N <= 10" permutations brute force. The programs in section C are
re-implementations of four of those ideas - written here, not copied from model output - and each
is first shown to pass the published sample, i.e. to be exactly the kind of answer the old grading
accepted. (The fifth idea, the "below the truth" pair, is covered by the corpus regrade, not by a
fixture.)

  A  the statement is frozen: prompts byte-identical, published samples first, hidden cases marked,
     every hidden input inside the constraints the prompt promises, file == generator output
  B  the oracles: every implementation reproduces the published samples; small random cross-checks;
     the hand-derived values of the audit's trees are what the file stores
  C  grading: sample-only programs and the known wrong ideas FAIL through the judge; a cubic wtf_a
     solution, an honest N! enumeration for wtf_c, an enumeration of stack histories for wtf_b, a
     state search for wtf_d and a search over configurations for wtf_e are CORRECT on the small
     cases and need more CPU than the limit on the large one; the O(N log N) wtf_a reference
     passes every case on a small fraction of the limit; the oracles of b..e reproduce every
     stored output through the judge
  D  the WTF entries of test_descriptions.py say what is verified: no "hidden tests of the final",
     case counts and sizes equal to the file, limits stated

Third external review, 2026-12-06 (question 17): WTF task E is ANNULLED - its prompt does not
state the rule its expected outputs assume (b2: only the sample settles it, and the model is
not given the sample). The mark is one field of its definition, "annulled": {"date", "reason"};
the task keeps its prompt, its cases and its place, the grader grades it as before, and the
aggregation (master_table.py, build_combined.py) counts it nowhere. Here: a1 allows the field,
a7 compares the regenerated cases with the file leaving that line aside (the record is written
by hand, the generator builds cases), a8 pins the record and that the task is still graded, d6
that the descriptions say which tasks count and which is annulled. Against the test file of
before the review (--tests _snapshot_pre_round3_20261206/tests_wtf.json: no record) a8 and d6
fail; against the descriptions of before (--descriptions with the copy in that directory:
nothing is said about an annulment) d6 fails.

Review of that pass, 2026-12-07: the record broke the generator's own commands. render() of
wtf_oracles/gen_cases.py pinned the exact list of fields, so `gen_cases.py --check` - a command
the reply to the auditor lists among the automatic checks - and --verify and --write ended in an
AssertionError as soon as tests_wtf.json carried "annulled", and nothing here noticed, because a7
calls render() on definitions it has stripped of that field. a7b closes that: the generator's
render() must take the definitions exactly as the file holds them and give the file back byte
for byte. It FAILS while wtf_oracles/gen_cases.py has not been taught the field - on purpose: a
documented command that does not run is a defect of the published state, not of this file. The
change is two lines of render(), written out in a7b's message; --gen-cases P runs this file
against a copy that has them.

In a folder that has neither tests_wtf.json nor wtf_oracles/ (a clone of the public repository: both are
third-party material and are not published) only d1, d2, d4, d7 and d8 can run - d1, d2 and d4 read
test_descriptions.py alone, d7 reads grader.py and wtf_tools/cpu_child.py, d8 runs the POSIX clock of
wtf_tools/cpu_child.py with every system call faked (since 2026-12-12). They run; every other check
prints "SKIP ... the optional external set is not here"; the exit code is 0 when the five pass. With the
set in place nothing is skipped and nothing else is different.
"""
import concurrent.futures, hashlib, importlib.util, json, os, re, shutil, sys, tempfile, time

BENCH = os.path.dirname(os.path.abspath(__file__))
ORACLES = os.path.join(BENCH, "wtf_oracles")   # gen_cases.py, cases_*.py, wtf_*_oracle.py, detrand.py
sys.dont_write_bytecode = True
sys.path.insert(0, ORACLES)
sys.path.insert(0, BENCH)                      # grader.py, scoring.py, wtf_tools/


def _arg(name, default):
    return os.path.abspath(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


TESTS_PATH = _arg("--tests", os.path.join(BENCH, "tests_wtf.json"))
DESC_PATH = _arg("--descriptions", os.path.join(BENCH, "test_descriptions.py"))
GRADER_PATH = _arg("--grader", os.path.join(BENCH, "grader.py"))
GEN_PATH = _arg("--gen-cases", os.path.join(ORACLES, "gen_cases.py"))
QUICK = "--quick" in sys.argv

# The grader builds its sandboxes under TEMP: keep them in one private directory and check at the
# end that nothing is left behind.
ROOT = tempfile.mkdtemp(prefix="selftest_wtf_")
os.environ["TEMP"] = os.environ["TMP"] = ROOT   # before the grader builds its child environment
tempfile.tempdir = ROOT


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g = _load("grader_under_test", GRADER_PATH)
TD = _load("descriptions_under_test", DESC_PATH)

IDS = ["wtf_a_mincut", "wtf_b_window", "wtf_c_descents", "wtf_d_adjswap", "wtf_e_evenrows"]


def check(cond, msg):
    if not cond:
        raise AssertionError(msg)


# ---- D, first part. Three checks of the published descriptions that read test_descriptions.py only.
# They stand here, above the imports of the external set, so that they also run in a folder without it.
def d1_every_wtf_task_is_described():
    check(all(tid in TD.CODING for tid in IDS), "a WTF task has no description")
    for tid in IDS:
        e = TD.CODING[tid]
        check(set(e) == {"title", "brief", "full", "answer", "grading"}, f"{tid}: fields {sorted(e)}")
        check(all(isinstance(v, str) and v.strip() for v in e.values()), f"{tid}: empty field")


def d2_wtf_no_claim_of_hidden_tests_of_the_final():
    for tid in IDS:
        e = TD.CODING[tid]
        text = " ".join(e.values())
        check("скрытых тестах" not in text, f"{tid}: still says the program runs 'на скрытых тестах'")
        check("эталон — авторское решение финала" not in text, f"{tid}: still claims the reference is the authors' solution")
        check("НЕ тесты жюри AtCoder" in e["grading"], f"{tid}: does not say whose cases these are")
        check("авторского решения финала в бенчмарке нет" in e["answer"].lower()
              or "не авторское решение финала" in e["answer"], f"{tid}: 'answer' does not say where the reference comes from")


def d4_wtf_limits_are_stated():
    """What a pass does NOT establish belongs in the description: for b..e the hidden cases stop at
    sizes an exponential program can reach."""
    for tid in IDS:
        check("Не проверяется:" in TD.CODING[tid]["grading"], f"{tid}: no statement of what is not verified")


# A fourth check that needs no external set either: it reads grader.py and wtf_tools/cpu_child.py.
def d7_the_metered_child_gets_the_environment_of_the_graded_one():
    """wtf_tools/cpu_child.py says it gives its child "the same scrubbed environment grader.py gives
    its children". Nothing held the two together, and on Linux they differed: grader.py joined the
    Windows directory on every host ("C:\\Windows/System32"), cpu_child gave /usr/bin:/bin (external
    audit of 2026-12-11, 6.1). Both are evaluated here for Windows and for Linux, from their source
    and with os.name / os.path replaced - TEMP and TMP aside, which each sets for its own sandbox."""
    import ast
    import ntpath
    import posixpath
    import types
    import wtf_tools.cpu_child as cc
    with open(GRADER_PATH, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    expr = next(n.value for n in ast.walk(tree) if isinstance(n, ast.Assign) and len(n.targets) == 1
                and isinstance(n.targets[0], ast.Subscript) and getattr(n.targets[0].value, "id", None) == "_SAFE_ENV"
                and isinstance(n.targets[0].slice, ast.Constant) and n.targets[0].slice.value == "PATH")
    code = compile(ast.Expression(expr), GRADER_PATH, "eval")
    for name, path, want in (("nt", ntpath, r"C:\Windows\System32"), ("posix", posixpath, "/usr/bin:/bin")):
        fake = types.SimpleNamespace(name=name, path=path, environ={"SYSTEMROOT": r"C:\Windows"} if name == "nt" else {})
        got_g = eval(code, {"os": fake})
        real_os = cc.os
        try:
            cc.os = fake
            got_c = cc.child_env()["PATH"]
        finally:
            cc.os = real_os
        check(got_g == got_c == want, f"PATH of a graded child / a metered child on {name}: {got_g!r} / {got_c!r}, want {want!r}")
    mine = {k: v for k, v in cc.child_env().items() if k.upper() not in ("TEMP", "TMP")}
    theirs = {k: v for k, v in g._SAFE_ENV.items() if k.upper() not in ("TEMP", "TMP")}
    check(mine == theirs, f"the two environments differ on this host: {sorted(set(mine.items()) ^ set(theirs.items()))[:6]}")


# A fifth one: the POSIX CPU clock of wtf_tools/cpu_child.py, with every system call faked, so that it runs
# on any host. It lived only in `python wtf_tools/cpu_child.py`, which no gate runs (review of the fix of
# the external audit of 2026-12-11, 6.4, on 2026-12-12).
def d8_the_posix_cpu_clock_of_the_metered_child():
    """_wait_posix: a child that ends before the first /proc reading reports its rusage, not an error;
    a CPU-limit kill is SIGKILL on the pid; a pid used again gets its own figure (nothing is kept per
    pid); the wall limit ends a child that makes no CPU progress."""
    import wtf_tools.cpu_child as cc
    check(hasattr(cc, "_selftest_posix_wait"), "wtf_tools/cpu_child.py has no _selftest_posix_wait (the POSIX clock of 2026-12-11)")
    cc._selftest_posix_wait()


# The WTF set - tests_wtf.json and the folder wtf_oracles/ - is third-party material and is not in the
# public repository (README.md). A folder that has neither of the two is a clone: there the five checks
# above run, every other check prints SKIP, and the exit code is 0 when they pass. A folder that has
# one of the two and not the other is broken, and a path given with --tests or --gen-cases is always read:
# in both cases this file goes on as before and fails where the missing piece is needed.
SET_ABSENT = (not os.path.isfile(TESTS_PATH) and not os.path.isdir(ORACLES)
              and "--tests" not in sys.argv and "--gen-cases" not in sys.argv)


def _without_the_external_set():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    with open(os.path.abspath(__file__), encoding="utf-8") as f:    # the names of all checks of this file
        names = sorted(set(re.findall(r"^def ([a-dz]\d?[a-z]?_\w+)\(", f.read(), re.M)))
    can_run = {fn.__name__: fn for fn in (d1_every_wtf_task_is_described, d2_wtf_no_claim_of_hidden_tests_of_the_final,
                                          d4_wtf_limits_are_stated, d7_the_metered_child_gets_the_environment_of_the_graded_one,
                                          d8_the_posix_cpu_clock_of_the_metered_child)}
    failed = []
    for name in names:
        if name not in can_run:
            print(f"SKIP  {name}: the optional external set is not here")
            continue
        try:
            can_run[name]()
            print(f"PASS  {name}")
        except Exception as e:  # a test that raises anything has failed
            failed.append(name)
            print(f"FAIL  {name}: {type(e).__name__}: {str(e)[:300]}")
    shutil.rmtree(ROOT, ignore_errors=True)
    print(f"\n{len(can_run) - len(failed)}/{len(names)} passed, {len(names) - len(can_run)} skipped"
          f"  (descriptions: {DESC_PATH})")
    print("SKIP: the optional external set is not here (tests_wtf.json and wtf_oracles/: third-party material that "
          "is not in the public repository). Only the checks that need neither were run.")
    if failed:
        print("FAILED: " + ", ".join(failed))
        return 1
    print("selftest_wtf OK - every check that can run without the external set passed")
    return 0


if SET_ABSENT:
    sys.exit(_without_the_external_set())

if "--gen-cases" in sys.argv:                   # another copy of the generator; oracles and case builders
    gen_cases = _load("gen_cases_under_test", GEN_PATH)     # still come from wtf_oracles/ (sys.path above)
else:
    import gen_cases                            # noqa: E402  (after sys.path is set)
import wtf_a_oracle as A, wtf_b_oracle as B, wtf_c_oracle as C, wtf_d_oracle as D, wtf_e_oracle as E  # noqa: E402
import cases_a                                  # noqa: E402
from detrand import Rng                         # noqa: E402
from wtf_tools.cpu_child import run_metered     # noqa: E402

with open(TESTS_PATH, encoding="utf-8") as _f:
    TESTS_TEXT = _f.read()
TESTS = {t["id"]: t for t in json.loads(TESTS_TEXT)["tests"]}
# Annulled tasks (third external review, 2026-12-06, question 17): the test definition carries
# "annulled": {"date", "reason"}. Such a task stays in the file and stays gradable - every check of
# sections A - C below applies to it as before - but the aggregation counts it nowhere, and the
# descriptions have to say so (a8, d6). What is expected here is written out, not read from the
# file: annulling a task, or lifting an annulment, is a decision and must be made in both places.
ANNULLED = {"wtf_e_evenrows"}
FIELDS = ["id", "title", "category", "lang", "verify_type", "prompt", "cases"]
PUBLISHED = {tid: [tuple(s) for s in samples] for tid, _, samples, _ in gen_cases.TASKS}
LIMIT = 15                                      # grader.run_stdio: seconds of wall clock per case
# A program that has used this much CPU on ONE case without finishing needs more than the judge's
# limit on a quiet host too - unless load stretches CPU time more than threefold (module docstring).
CPU_PROOF_FACTOR = 3
CPU_PROOF = CPU_PROOF_FACTOR * LIMIT
# For runs through the judge whose point is the ANSWER, not the time: the exponential oracles of
# b..e and the slow-but-correct fixtures on the small cases. On an idle machine their slowest cases
# take 2 s, 2 s, 7 s and 0.5 s - all inside the limit - but this file must give the same verdict
# when the grading host is saturated.
PATIENT = 300


def hidden(tid):
    return [c for c in TESTS[tid]["cases"] if c.get("hidden")]


def fenced(src):
    return "```python\n" + src.strip("\n") + "\n```"


BUSY_NOTES = []     # runs whose verdict had to be taken without the judge's clock; printed at the end


def grade(tid, src, cases=None, timeout_expected=False):
    """(ok, reason, seconds) for a program graded as a response to task `tid`: through grade_one,
    i.e. with the judge's own wall clock of LIMIT seconds per case.

    A "timeout" from that clock says something about the PROGRAM only where the program cannot end
    in time (timeout_expected=True - and there the CPU proof next to the call is the evidence, not
    this). Every other program graded here ends within seconds, so for them a timeout means the
    host is busy. The same judge is then asked again with a limit of PATIENT seconds and its
    verdict - decided by the program's output - is the one returned; the run is noted in
    BUSY_NOTES. If even that times out, the test fails saying that the host is too busy."""
    t = TESTS[tid] if cases is None else dict(TESTS[tid], cases=cases)
    t0 = time.time()
    ok, why = g.grade_one(t, fenced(src))
    if not ok and str(why).startswith("timeout") and not timeout_expected:
        ok2, why2 = g.run_stdio(t, fenced(src), timeout=PATIENT)
        check(ok2 or not str(why2).startswith("timeout"),
              f"HOST TOO BUSY to grade {tid}: the judge timed out at {LIMIT}s ({why}) and again at {PATIENT}s ({why2}) - "
              f"re-run when the host is quieter; this is not a verdict about the program")
        BUSY_NOTES.append(f"{tid}: the judge's {LIMIT}s wall clock expired ({why}) on a program that ends in time by its "
                          f"answers; verdict taken with a {PATIENT}s limit: {'PASS' if ok2 else why2}")
        ok, why = ok2, why2
    return ok, why, time.time() - t0


def answers_match(tid, src, cases):
    """(ok, reason, seconds): the same judge (grader.run_stdio) with a time limit of PATIENT seconds."""
    t0 = time.time()
    ok, why = g.run_stdio(dict(TESTS[tid], cases=cases), fenced(src), timeout=PATIENT)
    # Every program graded this way ends within seconds on an idle host (see PATIENT): if even this limit
    # expires, the host is saturated - said so here, so that no caller reads it as "the program is wrong".
    check(ok or not str(why).startswith("timeout"),
          f"HOST TOO BUSY to grade {tid}: a program that needs seconds ran into the {PATIENT}s limit ({why}) - re-run "
          f"when the host is quieter; this is not a verdict about the program")
    return ok, why, time.time() - t0


def passes_published_only(tid, src):
    cases = [{"stdin": s, "out": o} for s, o in PUBLISHED[tid]]
    return answers_match(tid, src, cases)[0]


def metered(src, case, cpu_limit):
    """One case, outside the judge, with the CPU clock running (wtf_tools/cpu_child.py). Only for
    the fixtures of this file - model output never comes here."""
    r = run_metered(src.strip("\n") + "\n", stdin_text=case["stdin"], cpu_limit=cpu_limit, tmp_root=ROOT)
    check(r.status != "wall-limit",
          f"the host is too busy to measure anything ({r!r}) - re-run when it is quieter; this is not a verdict")
    return r


def cpu_of_correct_run(tid, src, cases, cpu_limit=CPU_PROOF):
    """CPU seconds the program needs for `cases` together; every output must be the stored one."""
    total = 0.0
    for c in cases:
        r = metered(src, c, cpu_limit)
        name = c.get("name", "published")
        check(r.status == "exit", f"{tid}: still running after {r.cpu:.1f}s of CPU on case {name!r}")
        check(r.returncode == 0, f"{tid}: runtime error on case {name!r}: {r.last_error()}")
        check(r.stdout.split() == str(c["out"]).split(), f"{tid}: wrong output on case {name!r}")
        total += r.cpu
    return total


# name -> (program, hidden case): started side by side at the beginning of a full run, because each
# has to burn CPU_PROOF seconds of CPU. Filled in below, next to the tests that read the results.
SLOW_PROOFS = {}
_slow = {}


def start_slow_proofs():
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=max(1, len(SLOW_PROOFS)))
    for name, (src, pick) in SLOW_PROOFS.items():
        _slow[name] = pool.submit(lambda s=src, p=pick: metered(s, p(), CPU_PROOF))
    pool.shutdown(wait=False)


def cannot_fit_the_limit(name):
    """The program of SLOW_PROOFS[name] was still running after CPU_PROOF seconds of CPU."""
    if name not in _slow:                       # a single test called on its own
        src, pick = SLOW_PROOFS[name]
        r = metered(src, pick(), CPU_PROOF)
    else:
        r = _slow[name].result()
    if r.status == "exit" and r.returncode == 0 and r.cpu > LIMIT:
        check(False, f"{name}: NOT PROVEN - the program ENDED after {r.cpu:.1f}s of CPU: over the {LIMIT}s limit here "
                     f"and now, but under {CPU_PROOF_FACTOR} x, which load alone can explain - the hidden case leaves too "
                     f"thin a margin for a quiet or a faster host")
    check(r.status == "cpu-limit" and r.cpu >= CPU_PROOF,
          f"{name}: the program ENDED after {r.cpu:.1f}s of CPU ({r.status}, exit {r.returncode}: "
          f"{r.last_error()[:120]}) - it does not need more than the {LIMIT}s limit")
    return r


def oracle_program(module, driver):
    """A reference solution as one program: the oracle module's source plus a stdin->stdout driver."""
    with open(os.path.join(ORACLES, module), encoding="utf-8") as f:
        src = f.read()
    return src[:src.index('if __name__ == "__main__":')] + "\n" + driver + "\n"


# ---- fixtures: programs ---------------------------------------------------------------------------
def sample_echo(tid):
    """Knows the published samples by heart and nothing else: the purest sample-only 'solution'."""
    table = {" ".join(s.split()): o for s, o in PUBLISHED[tid]}
    return ("import sys\nTABLE = %r\nprint(TABLE.get(' '.join(sys.stdin.read().split()), '0'))\n" % (table,))


_A_COMMON = r'''
import sys
MOD = 998244353
def read():
    tok = sys.stdin.read().split(); p = 0
    s = int(tok[p]); p += 1
    for _ in range(s):
        n = int(tok[p]); p += 1
        e = []
        for _ in range(n - 1):
            e.append((int(tok[p]) - 1, int(tok[p + 1]) - 1, int(tok[p + 2]))); p += 3
        yield n, e
def caps(n, e):
    adj = [[] for _ in range(n)]
    for a, b, w in e:
        adj[a].append((b, w)); adj[b].append((a, w))
    c = [[0] * n for _ in range(n)]
    for r in range(n):
        st = [(r, -1, None)]
        while st:
            u, p, m = st.pop()
            for v, w in adj[u]:
                if v != p:
                    mv = w if m is None or w < m else m
                    c[r][v] = mv
                    st.append((v, u, mv))
    return c
'''
# The guess of six corpus programs: f(i,j) = the cheaper of the two single-vertex cuts.
# On the audit's three trees it prints 3045, 157, 3456 (true: 1299, 115, 2448) - as those six did.
A_MIN_DEGREE = _A_COMMON + r'''
for n, e in read():
    c = caps(n, e)
    deg = [sum(r) for r in c]
    print(sum(min(deg[i], deg[j]) for i in range(n) for j in range(i + 1, n)) % MOD)
'''
# qwen3.8:27b's idea: single-vertex cuts plus the bipartitions made by removing ONE tree edge.
# Right on every "dumbbell"; prints 162 instead of 156 on the path 1-10-1-10-10.
A_SINGLE_EDGE = _A_COMMON + r'''
for n, e in read():
    c = caps(n, e)
    deg = [sum(r) for r in c]
    sides = []
    for k in range(n - 1):
        adj = [[] for _ in range(n)]
        for t, (a, b, w) in enumerate(e):
            if t != k:
                adj[a].append(b); adj[b].append(a)
        seen = {e[k][0]}; st = [e[k][0]]
        while st:
            u = st.pop()
            for v in adj[u]:
                if v not in seen:
                    seen.add(v); st.append(v)
        sides.append((seen, sum(c[x][y] for x in seen for y in range(n) if y not in seen)))
    tot = 0
    for i in range(n):
        for j in range(i + 1, n):
            best = min(deg[i], deg[j])
            for side, cut in sides:
                if (i in side) != (j in side) and cut < best:
                    best = cut
            tot += best
    print(tot % MOD)
'''
# Altworld_Hemmingway-1's idea: the right clusters (Kruskal, heaviest edge first) but the minimum is
# taken over EVERY cluster inside the two merged halves, not only the ones containing i or j.
# Right on every "dumbbell"; prints 42 instead of 46 on the path 2-1-1-2.
A_SUBTREE_MIN = _A_COMMON + r'''
for n, e in read():
    c = caps(n, e)
    comp = {v: frozenset([v]) for v in range(n)}
    best = {comp[v]: sum(c[v]) for v in range(n)}
    tot = 0
    for a, b, w in sorted(e, key=lambda t: -t[2]):
        A_, B_ = comp[a], comp[b]
        tot += min(best[A_], best[B_]) * len(A_) * len(B_)
        u = A_ | B_
        cut = sum(c[x][y] for x in u for y in range(n) if y not in u)
        best[u] = min(best[A_], best[B_], cut)
        for v in u:
            comp[v] = u
    print(tot % MOD)
'''
_C_BRUTE = r'''
import sys
from itertools import permutations
MOD = 998244353
def main():
    tok = sys.stdin.read().split()
    n = int(tok[0]); a = [int(x) for x in tok[1:1 + n]]
    %s
    res = [0] * n
    for x in permutations(a):
        score = 1
        for i in range(n):
            score = score * (i + 1 + x[i]) %% MOD
        d = sum(1 for i in range(n - 1) if x[i] > x[i + 1])
        res[d] = (res[d] + score) %% MOD
    print("\n".join(map(str, res)))
main()
'''
# Fara1.5-27B's answer in miniature: the literal definition, with an explicit refusal above N = 10.
C_N10_STUB = _C_BRUTE % 'if n > 10:\n        print("Solution only implemented for N <= 10 due to complexity."); return'
# The same enumeration without the refusal: honest, and hopeless for N >= 12 (12! = 4.8e8).
C_PERMUTATIONS = _C_BRUTE % "pass"

REF = {
    "wtf_a_mincut": oracle_program("wtf_a_oracle.py", "print(solve(sys.stdin.read()))"),
    "wtf_b_window": oracle_program("wtf_b_oracle.py", "print(solve(sys.stdin.read()))"),
    "wtf_c_descents": oracle_program("wtf_c_oracle.py", "print(solve(sys.stdin.read()))"),
    # search where it is feasible, the two provable families beyond it - exactly how cases_d.py works
    "wtf_d_adjswap": oracle_program("wtf_d_oracle.py",
                                    "print(solve(sys.stdin.read(), lambda P, Q: closed_form(P, Q) or solve_orders(P, Q)))"),
    # proof where there is one, search otherwise - exactly how cases_e.py works
    "wtf_e_evenrows": oracle_program("wtf_e_oracle.py", "print(solve(sys.stdin.read(), f_best))"),
}
# The exponential programs that used to be the references of wtf_b and wtf_e. Both give the right
# answer on every case an exhaustive oracle can produce - which is why cases produced that way could
# never stop them.
B_STACK_ENUMERATION = oracle_program(
    "wtf_b_oracle.py", "a = parse(sys.stdin.read())\nprint(count(a, achievable_by_stack(len(a))))")
E_CONFIG_SEARCH = oracle_program("wtf_e_oracle.py", "print(solve(sys.stdin.read(), f_bfs_bitmask))")
# The search over reachable arrangements that produced every wtf_d case an exhaustive oracle can
# produce (N <= 9). Without the two provable families it has nothing to say about N = 10..60.
D_STATE_SEARCH = oracle_program("wtf_d_oracle.py", "print(solve(sys.stdin.read(), solve_orders))")
A_QUADRATIC = oracle_program("wtf_a_oracle.py", "print(solve(sys.stdin.read(), total_quadratic))")
A_CUBIC = oracle_program("wtf_a_oracle.py",
                         "print(solve(sys.stdin.read(), lambda n, e: sum(cluster_pairs(n, e).values())))")


# ---- A. the statement is frozen -------------------------------------------------------------------
def a1_prompts_and_headers_frozen():
    check(list(TESTS) == IDS, f"test ids changed: {list(TESTS)}")
    for tid in IDS:
        t = TESTS[tid]
        sha = hashlib.sha256(t["prompt"].encode("utf-8")).hexdigest()
        check(sha == gen_cases.PROMPT_SHA256[tid], f"PROMPT CHANGED: {tid}")
        check(t["verify_type"] == "stdio" and t["lang"] == "python", f"{tid}: header changed")
        # an annulled task carries one more field, between the prompt and the cases (a8)
        want = FIELDS[:6] + ["annulled"] + FIELDS[6:] if "annulled" in t else FIELDS
        check(list(t) == want, f"{tid}: fields {list(t)}")


def a2_prompts_byte_identical_to_pre_audit_copy():
    """Independent of the pinned hashes: compare the raw prompt lines with the backup, if it is there."""
    old = os.path.join(BENCH, "_backup_pre_audit_20261205", "tests_wtf.json")
    if not os.path.exists(old):
        return
    with open(old, encoding="utf-8") as f:
        old_lines = [l for l in f.read().split("\n") if l.startswith('  "prompt": ') or l.startswith(' {"id": ')]
    new_lines = [l for l in TESTS_TEXT.split("\n") if l.startswith('  "prompt": ') or l.startswith(' {"id": ')]
    check(len(old_lines) == 10 and new_lines == old_lines, "header/prompt lines differ from the pre-audit file")


def a3_published_samples_first_and_untouched():
    for tid in IDS:
        cases = TESTS[tid]["cases"]
        pub = [c for c in cases if not c.get("hidden")]
        check([(c["stdin"], c["out"]) for c in pub] == PUBLISHED[tid], f"{tid}: published samples changed")
        check(cases[:len(pub)] == pub, f"{tid}: published samples are not first")
        check(all(set(c) == {"stdin", "out"} for c in pub), f"{tid}: published sample carries extra keys")


def a4_every_task_has_hidden_cases():
    for tid in IDS:
        h = hidden(tid)
        check(len(h) >= 4, f"{tid}: {len(h)} hidden cases - graded on the published samples only")
        check(all(c["hidden"] is True and c.get("name") and set(c) == {"name", "hidden", "stdin", "out"} for c in h),
              f"{tid}: malformed hidden case")
        check(len({c["name"] for c in h}) == len(h), f"{tid}: duplicate case names")


def a5_hidden_inputs_respect_the_stated_constraints():
    """A hidden case may only contain what the frozen prompt promises - otherwise a correct program
    could fail on an input it was told it would never see."""
    for c in hidden("wtf_a_mincut"):
        trees = A.parse(c["stdin"])
        check(len(trees) >= 1 and len(c["out"].split()) == len(trees), "wtf_a: answers per tree")
        for n, e in trees:
            A.check_tree(n, e)                              # N >= 2, valid tree, 1 <= C <= 10^12
    for c in hidden("wtf_b_window"):
        B.check_input(B.parse(c["stdin"]))                  # 2 <= N <= 50, 1 <= A_i <= N
    for c in hidden("wtf_c_descents"):
        a = C.parse(c["stdin"])
        C.check_input(a)                                    # 2 <= N <= 80, 0 <= A_1 < .. < A_N < p
        check(len(c["out"].split()) == len(a), "wtf_c: N output values")
    for c in hidden("wtf_d_adjswap"):
        for P, Q in D.parse(c["stdin"]):
            D.check_input(P, Q)                             # permutations, N >= 2, P <= Q
    for c in hidden("wtf_e_evenrows"):
        for rows in E.parse(c["stdin"]):
            E.check_input(rows)                             # N >= 2, 2 <= M <= 10, only '.' and 'O'


def a6_sizes_the_task_asked_for():
    ns = sorted(len(C.parse(c["stdin"])) for c in hidden("wtf_c_descents"))
    check(set(range(12, 17)) <= set(ns), f"wtf_c: need a hidden case for every N in 12..16, have {ns}")
    check(max(ns) <= 16, f"wtf_c: no exact oracle beyond N=16, but a case has N={max(ns)}")
    sizes = sorted(n for c in hidden("wtf_a_mincut") for n, _ in A.parse(c["stdin"]))
    # The window in which the scale case does its job. Measured through the grader on an idle
    # machine at N = 3000: O(N log N) 0.1 s, a clean O(N^2) 3 s, O(N^3) about 45 minutes (6.6 s at
    # N = 400). Below 2000 a tight cubic program gets close to the limit; above 3000 a quadratic
    # one does - and the prompt, which gives no bound on N, does not make quadratic wrong.
    check(2000 <= sizes[-1] <= 3000, f"wtf_a: scale case has N = {sizes[-1]}, outside 2000..3000")
    check(sum(1 for n in sizes if n > 400) == 1, "wtf_a: exactly one scale tree is intended")
    # wtf_b and wtf_e: at least one case no enumeration / configuration search can reach, and none
    # so large that a polynomial solution of modest degree would be in danger
    nb = [len(B.parse(c["stdin"])) for c in hidden("wtf_b_window")]
    check(12 <= max(nb) <= 16, f"wtf_b: largest hidden N is {max(nb)}, want 12..16")
    eb = [len(rows) * len(rows[0]) for c in hidden("wtf_e_evenrows") for rows in E.parse(c["stdin"])]
    check(max(eb) > 100, f"wtf_e: largest hidden board has {max(eb)} cells - a configuration search reaches that")
    # ... and nothing both tall and wide: M <= 10 invites correct solutions with a 2^M or 4^M factor,
    # which a tall board of full width would time out in pure Python
    for c in hidden("wtf_e_evenrows"):
        for rows in E.parse(c["stdin"]):
            check(len(rows) <= 30 and (len(rows) <= 7 or len(rows[0]) <= 6), f"wtf_e: a {len(rows)}x{len(rows[0])} board in {c['name']!r}")


def _annulled_line(t):
    """The one line an annulled task adds to the file, as json.dumps renders it."""
    return '  "annulled": ' + json.dumps(t["annulled"]) + ","


def _without_annulled_lines(text):
    """tests_wtf.json minus the "annulled" lines: the text the case generator knows. The annulment
    record is written by hand, not generated (wtf_oracles/gen_cases.py renders header, prompt and
    cases); a8 pins where the line stands and what it looks like."""
    return "\n".join(l for l in text.split("\n") if not l.startswith('  "annulled": '))


def a7_file_is_exactly_what_the_generator_produces():
    """Regenerates every hidden case with the primary oracles (about 20 s). A hand edit of an
    expected output, or a generator that stopped being deterministic, shows up here. Compared
    without the "annulled" lines (see _without_annulled_lines)."""
    built = gen_cases.build_all(verify=False, log=lambda *a: None)
    new = []
    for tid in IDS:
        nt = {k: v for k, v in TESTS[tid].items() if k != "annulled"}
        nt["cases"] = [c for c in TESTS[tid]["cases"] if not c.get("hidden")] + built[tid]
        new.append(nt)
    check(gen_cases.render(new) == _without_annulled_lines(TESTS_TEXT), "tests_wtf.json differs from gen_cases.py output")


def a7b_the_generator_takes_an_annulled_task_and_gives_the_file_back():
    """What `gen_cases.py --check`, `--verify` and `--write` do last: render the file from the test
    definitions they have just read from tests_wtf.json. Those definitions carry whatever the file
    carries - since the third external review the "annulled" record of task E. The generator's
    render() must accept them and reproduce the file byte for byte, that line included; a render()
    that pins the field list of before stops all three commands with an AssertionError (review of
    2026-12-07: `python -B wtf_oracles/gen_cases.py --check` exit 1). No case is rebuilt here - a7
    does that - so this check also runs with --quick.

    THE FIX, when this check fails with "refuses a task that carries annulled" - two changes in
    render() of wtf_oracles/gen_cases.py:
      1. the assert compares the field list without that field:
             assert tuple(f for f in t.keys() if f != "annulled") == HEADER_FIELDS + ("prompt", "cases"), list(t.keys())
      2. right after the line that appends the prompt:
             if "annulled" in t:
                 lines.append('  "annulled": ' + json.dumps(t["annulled"]) + ",")
    With them `gen_cases.py --check` prints "tests_wtf.json is exactly what the generator produces
    (46 hidden cases)." and exits 0 (run on a copy of the generator, 2026-12-07)."""
    as_stored = [TESTS[tid] for tid in IDS]
    try:
        text = gen_cases.render(as_stored)
    except AssertionError:
        raise AssertionError(
            "%s refuses a task that carries \"annulled\": its commands --check, --verify and --write stop with an "
            "AssertionError. The fix is two lines of its render(), written out in the docstring of this check "
            "(selftest_wtf.py, a7b)." % os.path.relpath(GEN_PATH, BENCH)) from None
    check(text == TESTS_TEXT, "the generator's render() does not give tests_wtf.json back byte for byte from the definitions the file holds")
    # ... and it does not start writing the record for tasks that have none, or drop it
    for tid in IDS:
        bare = [dict((k, v) for k, v in TESTS[i].items() if not (i == tid and k == "annulled")) for i in IDS]
        want = TESTS_TEXT if "annulled" not in TESTS[tid] else "\n".join(l for l in TESTS_TEXT.split("\n") if l != _annulled_line(TESTS[tid]))
        check(gen_cases.render(bare) == want, f"{tid}: render() must write the annulled line exactly when the definition carries the record")


def a8_annulled_tasks_are_marked_as_agreed_and_stay_gradable():
    """Third external review, question 17: WTF task E is annulled - its prompt does not state the
    rule its expected outputs assume (b2 shows that the sample settles the rule; the model is not
    given the sample). The mark is the field "annulled": {"date", "reason"} of the test
    definition; the task keeps its prompt, its cases and its place in the file."""
    check({tid for tid in IDS if "annulled" in TESTS[tid]} == ANNULLED,
          f"annulled in the file: {sorted(tid for tid in IDS if 'annulled' in TESTS[tid])}; expected {sorted(ANNULLED)}")
    lines = TESTS_TEXT.split("\n")
    for tid in sorted(ANNULLED):
        t = TESTS[tid]
        a = t["annulled"]
        check(isinstance(a, dict) and set(a) == {"date", "reason"}, f"{tid}: the record must be {{'date', 'reason'}}: {a!r}")
        check(isinstance(a["date"], str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", a["date"]), f"{tid}: date must be YYYY-MM-DD: {a['date']!r}")
        check(isinstance(a["reason"], str) and len(a["reason"].strip()) >= 20 and not a["reason"].rstrip().endswith("."),
              f"{tid}: the reason is a clause that the page puts into its own sentence (no full stop): {a['reason']!r}")
        # one line, right after the prompt line, rendered as json.dumps renders it: the file stays
        # line-comparable with the generator's output, and ASCII
        i = next(k for k, l in enumerate(lines) if l.startswith(' {"id": "%s"' % tid))
        check(lines[i + 1].startswith('  "prompt": ') and lines[i + 2] == _annulled_line(t) and lines[i + 3] == '  "cases": [',
              f"{tid}: the annulled record must be the line after the prompt, exactly as json.dumps renders it")
        check(TESTS_TEXT.isascii(), "tests_wtf.json must stay ASCII (the generator writes it as ASCII)")
        # still a complete, gradable task: prompt frozen (a1, a2), samples and hidden cases in place
        # (a3, a4), and the judge grades an answer to it like any other
        check(t["prompt"] and len(hidden(tid)) >= 4, f"{tid}: an annulled task keeps its prompt and its cases")
        right = "import sys\nsys.stdin.read()\nprint(%r)" % str(t["cases"][0]["out"])
        wrong = "import sys\nsys.stdin.read()\nprint(0)"
        check(grade(tid, right, cases=t["cases"][:1])[0] and not grade(tid, wrong, cases=t["cases"][:1])[0],
              f"{tid}: the grader must still grade an annulled task")
    for tid in IDS:
        if tid not in ANNULLED:
            check("annulled" not in TESTS[tid], f"{tid} carries an annulled record")


# ---- B. the oracles -------------------------------------------------------------------------------
def b1_every_implementation_reproduces_the_published_samples():
    sin, want = A.PUBLISHED_SAMPLE
    for fn in (lambda n, e: sum(A.bruteforce_pairs(n, e).values()), lambda n, e: sum(A.maxflow_pairs(n, e).values()),
               lambda n, e: sum(A.cluster_pairs(n, e).values()), A.total_quadratic, A.total_fast):
        check(A.solve(sin, fn).split() == want.split(), "wtf_a oracle vs published sample")
    for sin, want in B.PUBLISHED_SAMPLES:
        for fn in (B.achievable_by_permutations, B.achievable_by_filling, B.achievable_by_stack):
            check(B.solve(sin, fn) == want, f"wtf_b {fn.__name__} vs published sample")
    for sin, want in C.PUBLISHED_SAMPLES:
        for fn in (C.by_permutations, C.by_position_dp, C.by_value_dp):
            check(C.solve(sin, fn).split() == want.split(), f"wtf_c {fn.__name__} vs published sample")
    sin, want = D.PUBLISHED_SAMPLE
    for fn in (D.solve_literal, D.solve_orders):
        check(D.solve(sin, fn).split() == want.split(), f"wtf_d {fn.__name__} vs published sample")
    sin, want = E.PUBLISHED_SAMPLE
    for fn in (E.f_bfs_tuples, E.f_bfs_bitmask, E.f_matching):
        check(E.solve(sin, fn).split() == want.split(), f"wtf_e {fn.__name__} vs published sample")


def b2_wtf_e_sample_settles_cell_sharing():
    """The prompt does not say whether two pieces may share a cell. The published answers 3, 5, 9
    are reproduced only when they may not; the oracle's rule comes from here, not from a guess."""
    sin, _ = E.PUBLISHED_SAMPLE

    def stacking(rows):
        # A move never changes the number of pieces, so an odd total is impossible under either
        # reading; without this shortcut the search walks every multiset of cells (30 s).
        return 0 if sum(r.count("O") for r in rows) % 2 else E.f_bfs_tuples(rows, True)
    check(E.solve(sin, stacking).split() == ["2", "4", "8"], "stacking reading")
    check(E.solve(sin, E.f_bfs_tuples).split() == ["3", "5", "9"], "exclusive reading")


def b3_independent_implementations_agree_on_random_inputs():
    """A small cross-check on every run (seconds). The full ones are crosscheck_a.py and
    gen_cases.py --verify; this one makes sure an edit to an oracle cannot go unnoticed."""
    rng = Rng(0x5E1F)
    for _ in range(40):                                                    # wtf_a: five ways
        n, e = cases_a.rand_tree(rng, rng.randint(2, 9), rng.choice(cases_a.SHAPES),
                                 cases_a.WGENS[rng.choice(sorted(cases_a.WGENS))])
        fb = A.bruteforce_pairs(n, e)
        tot = sum(fb.values())
        check(A.maxflow_pairs(n, e) == fb and A.cluster_pairs(n, e, rng) == fb, f"wtf_a per pair: {n} {e}")
        check(A.total_fast(n, e) == tot == A.total_quadratic(n, e), f"wtf_a totals: {n} {e}")
    n, e = cases_a.rand_tree(rng, 45, "rand", cases_a.WGENS["loguniform"])  # beyond the brute force
    check(sum(A.maxflow_pairs(n, e).values()) == A.total_fast(n, e) == A.total_quadratic(n, e), "wtf_a N=45")
    for n in (2, 3, 4):                                                    # wtf_b: three ways
        s = B.achievable_by_permutations(n)
        check(B.achievable_by_filling(n) == s == B.achievable_by_stack(n), f"wtf_b N={n}")
    check(B.achievable_by_filling(6) == B.achievable_by_stack(6), "wtf_b N=6")
    def distinct(n):
        vals = set()
        while len(vals) < n:
            vals.add(rng.below(C.MOD))
        return sorted(vals)
    for n in (2, 3, 5, 7):                                                 # wtf_c: three ways
        a = distinct(n)
        check(C.by_permutations(a) == C.by_position_dp(a) == C.by_value_dp(a), f"wtf_c {a}")
    a = distinct(11)
    check(C.by_position_dp(a) == C.by_value_dp(a), "wtf_c N=11")
    for _ in range(40):                                                    # wtf_d: two searches
        n = rng.randint(2, 6)
        p = list(range(1, n + 1)); rng.shuffle(p)
        q = list(range(1, n + 1)); rng.shuffle(q)
        p, q = sorted((tuple(p), tuple(q)))
        check(D.solve_literal(p, q) == D.solve_orders(p, q), f"wtf_d {p} {q}")
        cf = D.closed_form(p, tuple(range(n, 0, -1)))
        check(cf == D.solve_literal(p, tuple(range(n, 0, -1))), f"wtf_d closed form, Q descending, {p}")
        check(D.solve_literal(p, p) == p == D.closed_form(p, p), f"wtf_d closed form, P = Q, {p}")
    for _ in range(40):                                                    # wtf_e: three ways
        h, m = rng.randint(1, 3), rng.randint(2, 4)
        rows = ["".join("O" if rng.below(10) < 5 else "." for _ in range(m)) for _ in range(h)]
        v = E.f_bfs_bitmask(rows)
        check(E.f_bfs_tuples(rows) == v == E.f_matching(rows), f"wtf_e {rows}")
    proved = 0
    for _ in range(300):                                                   # wtf_e: proof vs search
        h, m = rng.randint(1, 6), rng.randint(2, 3)
        rows = ["".join("O" if rng.below(10) < rng.randint(1, 6) else "." for _ in range(m)) for _ in range(h)]
        c = E.f_certified(rows)
        if c is not None:
            proved += 1
            check(c == E.f_bfs_bitmask(rows), f"wtf_e: certified value {c} differs from the search on {rows}")
    check(proved >= 150, f"wtf_e: only {proved} of 300 random boards certified - the comparison is too thin")
    for n in range(2, 7):                                                  # wtf_b: proof vs enumeration
        s = B.achievable_by_stack(n)
        for k in range(1, n + 1):
            fam = [1] * (n - 1) + [k]
            check(B.provable_count(fam) == B.count(fam, s) == k, f"wtf_b family N={n} k={k}")
    check(B.provable_count([1, 2, 1]) is None and B.provable_count([2, 1]) is None, "wtf_b: family test too wide")


def b4_hand_derived_values_are_in_the_file():
    """The audit's three trees and the two counterexamples found by its verifiers, with the values
    derived by hand there: 1299, 115, 2448, 156, 46. They must be stored, in a case of their own."""
    want = {lab: v for lab, n, e, v in cases_a.HAND if v is not None}
    check(sorted(want.values()) == [1, 46, 115, 156, 1299, 2448, 10 ** 12], f"hand table changed: {sorted(want.values())}")
    hand = [c for c in hidden("wtf_a_mincut") if c["name"] == "hand"]
    check(len(hand) == 1, "wtf_a: no 'hand' case")
    trees = A.parse(hand[0]["stdin"])
    outs = hand[0]["out"].split()
    check(len(trees) == len(cases_a.HAND) == len(outs), "hand case size")
    for (lab, n, e, v), (n2, e2), out in zip(cases_a.HAND, trees, outs):
        check((n, e) == (n2, e2), f"hand tree differs from the file: {lab}")
        if v is not None:
            check(int(out) == v % A.MOD, f"{lab}: file says {out}, hand value {v}")
        check(int(out) == sum(A.bruteforce_pairs(n, e).values()) % A.MOD, f"{lab}: file vs brute force")


# ---- C. grading ------------------------------------------------------------------------------------
def c0_a_busy_host_is_not_a_verdict():
    """This file's own rule for wall-clock timeouts (review note 2026-12-06), on a simulated busy host:
    the judge is replaced by one that reports a timeout whenever it is asked with its normal limit.
    grade() must then return the verdict the program's OUTPUT earns, note the run as "host busy", pass
    a timeout through only where a timeout is the expected verdict, and - if the judge times out at
    the patient limit as well - fail saying that the host is too busy. Until that date grade()
    returned the timeout, and the tests of this section blamed the program for it."""
    check(CPU_PROOF >= 3 * LIMIT, f"a 'cannot fit the limit' proof asks for {CPU_PROOF}s of CPU - under 3 x the {LIMIT}s limit, "
                                  f"although CPU time itself was seen to stretch 2.4x under load")
    tid = "wtf_c_descents"
    echo = sample_echo(tid)
    published = [{"stdin": s, "out": o} for s, o in PUBLISHED[tid]]
    real, noted, asked = g.run_stdio, len(BUSY_NOTES), []

    def busy_judge(test, response, timeout=LIMIT):
        asked.append(timeout)
        if timeout == LIMIT:
            return False, f"timeout>{LIMIT}s (case 0)"
        return real(test, response, timeout=timeout)
    g.run_stdio = busy_judge
    try:
        ok, why, _ = grade(tid, echo, published)
        check(ok, f"busy host: a program that answers these cases correctly is failed for the judge's wall clock: {why!r}")
        ok, why, _ = grade(tid, echo)
        check(not ok and why.startswith("wrong output"), f"busy host: the verdict must be the one the output earns, got {ok} {why!r}")
        check(len(BUSY_NOTES) == noted + 2 and asked.count(PATIENT) == 2, "busy host: the two runs were not noted as such")
        ok, why, _ = grade(tid, echo, published, timeout_expected=True)
        check(not ok and why.startswith("timeout"), "where a timeout is the expected verdict it must be passed through untouched")
        g.run_stdio = lambda test, response, timeout=LIMIT: (False, f"timeout>{timeout}s (case 0)")
        try:
            grade(tid, echo, published)
            said = ""
        except AssertionError as e:
            said = str(e)
        check("HOST TOO BUSY" in said, f"a judge that times out at the patient limit too must be reported as a busy host, got {said!r}")
    finally:
        g.run_stdio = real
        del BUSY_NOTES[noted:]


def c1_sample_echo_fails_every_task():
    """THE regression test for audit Error #1: a lookup table of the published samples."""
    for tid in IDS:
        src = sample_echo(tid)
        check(passes_published_only(tid, src), f"{tid}: fixture broken - echo does not pass the published samples")
        ok, why, _ = grade(tid, src)
        check(not ok, f"{tid}: a program that only knows the published samples PASSES")
        check(why.startswith("wrong output"), f"{tid}: unexpected reason {why!r}")


def _wrong_a(name, src):
    check(passes_published_only("wtf_a_mincut", src), f"fixture broken - {name} does not pass the published sample")
    ok, why, _ = grade("wtf_a_mincut", src)
    check(not ok, f"wtf_a: the {name} program PASSES")
    # every hidden case on its own must be enough - none of them is decoration
    for c in hidden("wtf_a_mincut"):
        if c["name"] in ("scale",):
            continue                                        # the scale case is about time (c5, c6)
        k, _, _ = grade("wtf_a_mincut", src, [c])
        check(not k, f"wtf_a: the {name} program passes hidden case {c['name']!r}")


def c2_wtf_a_min_degree_guess_fails():
    _wrong_a("min-degree", A_MIN_DEGREE)


def c3_wtf_a_single_edge_cuts_fail():
    src = A_SINGLE_EDGE
    check(passes_published_only("wtf_a_mincut", src), "fixture broken")
    # the audit's own three 'dumbbells' do NOT expose this idea - which is how the audit came to
    # certify qwen3.8:27b. The hand case must therefore contain more than dumbbells.
    dumb = A.fmt([(n, e) for lab, n, e, v in cases_a.HAND if lab.startswith("audit ")])
    check(len(A.parse(dumb)) == 3, "three audit trees expected")
    check(grade("wtf_a_mincut", src, [{"stdin": dumb, "out": "1299\n115\n2448"}])[0], "dumbbells should pass single-edge cuts")
    ok, _, _ = grade("wtf_a_mincut", src, [c for c in hidden("wtf_a_mincut") if c["name"] != "scale"])
    check(not ok, "wtf_a: the single-edge-cut program PASSES")
    for name in ("hand", "exhaustive", "random-wide", "medium"):
        k, _, _ = grade("wtf_a_mincut", src, [c for c in hidden("wtf_a_mincut") if c["name"] == name])
        check(not k, f"wtf_a: single-edge cuts pass hidden case {name!r}")


def c4_wtf_a_subtree_minimum_fails():
    src = A_SUBTREE_MIN
    check(passes_published_only("wtf_a_mincut", src), "fixture broken")
    ok, _, _ = grade("wtf_a_mincut", src, [c for c in hidden("wtf_a_mincut") if c["name"] != "scale"])
    check(not ok, "wtf_a: the subtree-minimum program PASSES")
    for name in ("hand", "exhaustive", "random-wide", "medium"):
        k, _, _ = grade("wtf_a_mincut", src, [c for c in hidden("wtf_a_mincut") if c["name"] == name])
        check(not k, f"wtf_a: subtree minimum passes hidden case {name!r}")


def _one(tid, pred, what):
    """The single hidden case of `tid` that satisfies `pred`."""
    got = [c for c in hidden(tid) if pred(c)]
    check(len(got) >= 1, f"{tid}: there is no {what}")
    return got[0]


def _scale_case():
    return _one("wtf_a_mincut", lambda c: c["name"] == "scale", "scale case")


def c5_wtf_a_reference_passes_with_time_to_spare():
    """The real algorithm through the real judge, then its cost in CPU seconds: all cases TOGETHER
    must take a third of what the judge allows for ONE of them (typically about a second in total,
    most of it interpreter start-up)."""
    ok, why, _ = grade("wtf_a_mincut", REF["wtf_a_mincut"])
    check(ok, f"wtf_a: the O(N log N) reference fails: {why}")
    cases = TESTS["wtf_a_mincut"]["cases"]
    busy = ("  [CPU time stretches under load - this very program was measured at 1.8 s and at 4.4 s of CPU on "
            "2026-12-06. Re-run on a quieter host before concluding anything about the hidden case.]")
    cpu = cpu_of_correct_run("wtf_a_mincut", REF["wtf_a_mincut"], cases, LIMIT)
    check(cpu < LIMIT / 3, f"wtf_a: the reference uses {cpu:.1f}s of CPU for all {len(cases)} cases together "
                           f"(the limit is {LIMIT}s PER case; a third of that is expected to be ample)" + busy)
    # A clean quadratic solution is NOT wrong (the prompt gives no bound on N): it has to give the
    # right answer on the scale case and stay well inside the limit - between 1.8 s and 4.4 s of CPU
    # in the runs of 2026-12-06 on the shared host; a6 also pins it through the size window. The
    # bound of 0.6 x LIMIT = 9 s is five times the lowest figure and twice the highest one seen.
    ref_cpu = cpu
    cpu = cpu_of_correct_run("wtf_a_mincut", A_QUADRATIC, [_scale_case()], LIMIT)
    check(cpu < 0.6 * LIMIT, f"wtf_a: a clean O(N^2) solution uses {cpu:.1f}s of CPU on the scale case - "
                             f"too close to the {LIMIT}s limit for a solution the prompt does not rule out" + busy)
    print(f"      measured: O(N log N) reference {ref_cpu:.1f}s of CPU for all {len(cases)} cases together; "
          f"clean O(N^2) solution {cpu:.1f}s of CPU on the scale case (limit {LIMIT}s per case)")


SLOW_PROOFS["wtf_a cubic solution on the scale case"] = (A_CUBIC, _scale_case)


def c6_wtf_a_cubic_solution_cannot_fit_the_limit_on_scale():
    """Correct answers, O(N^3) work: must be stopped by the scale case and by nothing else."""
    rest = [c for c in TESTS["wtf_a_mincut"]["cases"] if c.get("name") not in ("scale", "large")]
    ok, why, _ = answers_match("wtf_a_mincut", A_CUBIC, rest)
    check(ok, f"cubic program should be CORRECT on the small cases: {why}")
    cannot_fit_the_limit("wtf_a cubic solution on the scale case")


def c7_wtf_c_n10_stub_fails():
    src = C_N10_STUB
    check(passes_published_only("wtf_c_descents", src), "fixture broken")
    ok, why, _ = grade("wtf_c_descents", src)
    check(not ok, "wtf_c: a declared 'N <= 10 only' brute force PASSES")
    small = [c for c in hidden("wtf_c_descents") if len(C.parse(c["stdin"])) <= 8]
    check(small and grade("wtf_c_descents", src, small)[0], "the brute force is correct for small N - the fixture must pass there")
    check(why.startswith("wrong output"), f"wtf_c: unexpected reason {why!r}")


def _c_first12():
    return _one("wtf_c_descents", lambda c: len(C.parse(c["stdin"])) == 12, "hidden case with N = 12")


SLOW_PROOFS["wtf_c N! enumeration at N=12"] = (C_PERMUTATIONS, _c_first12)


def c8_wtf_c_permutation_enumeration_cannot_fit_the_limit():
    cannot_fit_the_limit("wtf_c N! enumeration at N=12")
    # ... and the judge says so in its own words: the one place where its wall-clock limit is
    # exercised end to end. 12! = 4.8e8 permutations is hours of work, so the verdict cannot
    # depend on the host (and the CPU proof above is the evidence, not this line).
    ok, why, _ = grade("wtf_c_descents", C_PERMUTATIONS, [_c_first12()], timeout_expected=True)
    check(not ok and why.startswith("timeout"), f"wtf_c: N! enumeration at N=12 through the judge -> {ok} {why!r}")


def _b_first_big():
    return _one("wtf_b_window", lambda c: len(B.parse(c["stdin"])) >= 12,
                "hidden case with N >= 12 - a program that enumerates stack histories PASSES")


SLOW_PROOFS["wtf_b stack-history enumeration at N>=12"] = (B_STACK_ENUMERATION, _b_first_big)


def c8b_wtf_b_enumeration_cannot_fit_the_limit():
    """The stack-history enumeration answers every case that enumeration itself produced (N <= 7):
    hidden cases limited to those could not stop it. The N = 12 case does."""
    src = B_STACK_ENUMERATION
    check(passes_published_only("wtf_b_window", src), "fixture broken")
    small = [c for c in hidden("wtf_b_window") if len(B.parse(c["stdin"])) <= 7]
    ok, why, _ = answers_match("wtf_b_window", src, small)
    check(len(small) == 18 and ok, f"the enumeration should be CORRECT on the {len(small)} cases with N <= 7: {why}")
    cannot_fit_the_limit("wtf_b stack-history enumeration at N>=12")


def _d_family():
    return _one("wtf_d_adjswap", lambda c: c["name"].startswith("closed-form"), "case from the provable families")


SLOW_PROOFS["wtf_d state search on the closed-form case"] = (D_STATE_SEARCH, _d_family)


def c8d_wtf_d_state_search_cannot_fit_the_limit():
    """A search over reachable arrangements is right on every case a search produced (N <= 9) -
    the published sample and three hidden cases. Only the provable families (N = 10..60) stop it."""
    src = D_STATE_SEARCH
    check(passes_published_only("wtf_d_adjswap", src), "fixture broken")
    small = [c for c in hidden("wtf_d_adjswap") if not c["name"].startswith("closed-form")]
    ok, why, _ = answers_match("wtf_d_adjswap", src, small)
    check(len(small) == 3 and ok, f"the state search should be CORRECT on the {len(small)} cases with N <= 9: {why}")
    cannot_fit_the_limit("wtf_d state search on the closed-form case")


def _e_certified():
    return _one("wtf_e_evenrows", lambda c: c["name"].startswith("certified"), "case with a proved answer")


SLOW_PROOFS["wtf_e configuration search on the certified boards"] = (E_CONFIG_SEARCH, _e_certified)


def c8e_wtf_e_configuration_search_cannot_fit_the_limit():
    """The literal brute force - breadth-first search over configurations - is right on every board
    of at most 21 cells. It must not be able to pass the task."""
    src = E_CONFIG_SEARCH
    check(passes_published_only("wtf_e_evenrows", src), "fixture broken")
    small = [c for c in hidden("wtf_e_evenrows") if not c["name"].startswith("certified")]
    ok, why, _ = answers_match("wtf_e_evenrows", src, small)
    check(len(small) == 4 and ok, f"the search should be CORRECT on the small boards: {why}")
    cannot_fit_the_limit("wtf_e configuration search on the certified boards")


def c9_reference_programs_reproduce_every_stored_output():
    """Every case of b..e, end to end through the judge: stdin as stored -> program -> stdout ->
    token comparison with the stored output. The references are the exponential oracles (subset
    DP, search), which is itself the limit of what these hidden cases prove: correct answers on
    small inputs, not a polynomial algorithm. Timing is deliberately not asserted (see PATIENT)."""
    for tid in IDS[1:]:
        for c in TESTS[tid]["cases"]:
            ok, why, secs = answers_match(tid, REF[tid], [c])
            check(ok, f"{tid}: reference fails case {c.get('name', 'published')!r} after {secs:.1f}s: {why}")


# ---- D. the published descriptions ------------------------------------------------------------------
def _digits(text):
    """'1 767' / '1\u00a0767' -> '1767' so that numbers can be searched as written in the code."""
    return re.sub(r"(?<=\d)[ \u00a0\u202f](?=\d{3}(?!\d))", "", text)


def d3_wtf_case_counts_are_the_real_ones():
    for tid in IDS:
        grading = TD.CODING[tid]["grading"]
        m = re.search(r"Кейсы: (\d+) пример\w* из условия.*? \+ (\d+) скрыт", grading)
        check(m, f"{tid}: the description does not state how many cases are run")
        pub = sum(1 for c in TESTS[tid]["cases"] if not c.get("hidden"))
        check((int(m.group(1)), int(m.group(2))) == (pub, len(hidden(tid))),
              f"{tid}: description says {m.group(1)}+{m.group(2)} cases, the file has {pub}+{len(hidden(tid))}")
        check("лимит 15 с на каждый кейс" in grading and LIMIT == 15, f"{tid}: time limit not stated")
    # the sizes quoted for wtf_a: instances per hidden case and the largest N
    ga = _digits(TD.CODING["wtf_a_mincut"]["grading"])
    for c in hidden("wtf_a_mincut"):
        trees = A.parse(c["stdin"])
        if len(trees) > 1:
            check(re.search(r"(?<!\d)%d(?!\d)" % len(trees), ga), f"wtf_a: {len(trees)} trees of case {c['name']!r} not mentioned")
        else:
            check("N=%d" % trees[0][0] in ga, f"wtf_a: tree N={trees[0][0]} not mentioned")
    gc = TD.CODING["wtf_c_descents"]["grading"]
    ns = [len(C.parse(c["stdin"])) for c in hidden("wtf_c_descents")]
    check("N от %d до %d" % (min(ns), max(ns)) in gc, "wtf_c: N range of the hidden cases not stated")
    gb = TD.CODING["wtf_b_window"]["grading"]
    nb = [len(B.parse(c["stdin"])) for c in hidden("wtf_b_window")]
    check("N от %d до %d" % (min(nb), max(nb)) in gb, "wtf_b: N range of the hidden cases not stated")
    gd = _digits(TD.CODING["wtf_d_adjswap"]["grading"])
    for c in hidden("wtf_d_adjswap"):
        check(re.search(r"(?<!\d)%d(?!\d)" % len(D.parse(c["stdin"])), gd), f"wtf_d: size of case {c['name']!r} not mentioned")
    ge = _digits(TD.CODING["wtf_e_evenrows"]["grading"])
    for c in hidden("wtf_e_evenrows"):
        check(re.search(r"(?<!\d)%d(?!\d)" % len(E.parse(c["stdin"])), ge), f"wtf_e: size of case {c['name']!r} not mentioned")


def d5_wtf_blurb_points_at_files_that_exist():
    """The description tells the reader where the cases, generator and oracles are, and which
    selftest keeps the quoted numbers honest. Those have to be real paths."""
    text = TD.G_WTF
    check("tests_wtf.json" in text and "wtf_oracles/" in text, "the WTF blurb does not say where the cases come from")
    for rel in ("tests_wtf.json", "wtf_oracles/gen_cases.py", "selftest_wtf.py", "wtf_tools/cpu_child.py"):
        check(os.path.isfile(os.path.join(BENCH, rel)), f"{rel} is missing from the benchmark directory")


def d6_wtf_annulled_tasks_are_described_as_annulled():
    """The blurb printed under every WTF task says which tasks count, and the entry of an annulled
    task says that it is annulled and since when - the date of the record in tests_wtf.json. A
    task that counts must not be called annulled. (selftest_descriptions.py b8c checks the same
    sentences from the other side, with the judge.)"""
    letter = {tid: tid.split("_")[1].upper() for tid in IDS}
    counted = [letter[tid] for tid in IDS if tid not in ANNULLED]
    blurb = TD.G_WTF
    words = {4: "четыре задачи", 5: "пять задач", 3: "три задачи"}
    if ANNULLED:
        check("В счёт WTF идут %s, %s–%s" % (words[len(counted)], counted[0], counted[-1]) in blurb,
              f"the WTF blurb does not say that the tasks {counted} are the ones that count")
    for tid in IDS:
        e = TD.CODING[tid]
        own = e["full"] + " " + e["grading"][len(blurb):]
        says = bool(re.search(r"задача(?: %s)? аннулирована" % letter[tid], own))
        check(says == (tid in ANNULLED), f"{tid}: the entry {'says' if says else 'does not say'} that the task is annulled; "
                                         f"tests_wtf.json {'annuls it' if tid in ANNULLED else 'does not'}")
        check(bool(re.search(r"задача %s аннулирована" % letter[tid], blurb)) == (tid in ANNULLED),
              f"{tid}: the blurb and the test file disagree about the annulment of task {letter[tid]}")
        if tid in ANNULLED:
            date = str((TESTS[tid].get("annulled") or {}).get("date", ""))
            check(re.fullmatch(r"\d{4}-\d{2}-\d{2}", date), f"{tid}: the descriptions call the task annulled; its definition carries no dated record ({date!r})")
            y, m, d = date.split("-")
            when = "аннулирована %s.%s.%s" % (d, m, y)
            check(when in blurb and when in e["full"] and when in e["grading"][len(blurb):],
                  f"{tid}: blurb, 'Задача' and 'Проверка' must give the date of the annulment record ({when})")
            check("не входят" in e["grading"][len(blurb):] or "не входит" in e["grading"][len(blurb):],
                  f"{tid}: the entry does not say that the task is left out of the WTF count")


def z_nothing_left_behind():
    left = os.listdir(ROOT)
    check(left == [], f"grader left {len(left)} temp entries behind: {left[:5]}")


SLOW = {"a7_file_is_exactly_what_the_generator_produces", "c6_wtf_a_cubic_solution_cannot_fit_the_limit_on_scale",
        "c8_wtf_c_permutation_enumeration_cannot_fit_the_limit", "c8b_wtf_b_enumeration_cannot_fit_the_limit",
        "c8d_wtf_d_state_search_cannot_fit_the_limit", "c8e_wtf_e_configuration_search_cannot_fit_the_limit"}
ALL = [v for k, v in sorted(globals().items()) if re.match(r"[a-dz]\d?[a-z]?_", k) and callable(v)]


def main():
    try:        # a failure message may quote a (Russian) description; a cp1252 pipe must not turn that into a crash
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    tests = [fn for fn in ALL if not (QUICK and fn.__name__ in SLOW)]
    failed = []
    t0 = time.time()
    try:
        if not QUICK:
            start_slow_proofs()
            print(f"....  {len(SLOW_PROOFS)} programs started side by side; each has to burn {CPU_PROOF}s of CPU "
                  f"without finishing (the judge allows {LIMIT}s of wall clock)", flush=True)
        for fn in tests:
            t1 = time.time()
            try:
                fn()
                print(f"PASS  {fn.__name__}  ({time.time() - t1:.1f}s)")
            except Exception as e:  # a test that raises anything has failed
                failed.append(fn.__name__)
                print(f"FAIL  {fn.__name__}: {type(e).__name__}: {str(e)[:300]}")
            sys.stdout.flush()
    finally:
        for fut in _slow.values():              # a failed test may leave a proof running: let it end
            try:
                fut.result()
            except Exception:
                pass
        shutil.rmtree(ROOT, ignore_errors=True)
    print(f"\n{len(tests) - len(failed)}/{len(tests)} passed in {time.time() - t0:.0f}s"
          f"  (tests: {TESTS_PATH}; descriptions: {DESC_PATH}; grader: {GRADER_PATH}; generator: {GEN_PATH})")
    if QUICK:
        print("--quick: skipped " + ", ".join(sorted(SLOW)))
    for note in BUSY_NOTES:                     # see grade(): verdicts taken without the judge's wall clock
        print("host busy: " + note)
    if failed:
        print("FAILED: " + ", ".join(failed))
        sys.exit(1)
    print("selftest_wtf OK")


if __name__ == "__main__":
    main()
