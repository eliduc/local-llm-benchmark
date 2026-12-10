"""Regression tests for the coding TEST DEFINITIONS - tests.json .. tests5.json, tests_longctx.json,
tests_all.json, gen_tests_all.py, gen_longctx.py (audit 2026-12-05, #12).

Run:  python -B selftest_coding_tests.py           everything; several minutes: seven fixtures each have
                                                   to burn 180 s of CPU without finishing (side by side)
      python -B selftest_coding_tests.py --fast    skip those seven
      python -B selftest_coding_tests.py --dir D   check the definitions in directory D instead
                                                   (--dir _backup_pre_audit_20261205 shows this file
                                                   FAILING on the pre-audit definitions)
Exits non-zero on any failure.

What is tested
  A  prompts are frozen: every prompt is byte-identical to the pre-audit one (sha256 manifest below;
     compared with the backup directory too while it exists)
  B  build products are in sync: tests_all.json == the split files, tests_longctx.json == gen_longctx.py;
     both generators refuse to change a prompt - whatever state the generated file is in (missing,
     truncated) - and say what is out of date
  C  each strengthened test, through grader.grade_one: reference-correct solutions PASS, and solutions
     with exactly the defect the old definition let through FAIL. On the pre-audit definitions the
     defective ones pass - that is the regression these tests guard against.
  D  quick_grade.py: grades with the split files (not the hand-kept tests_all.json copy that had
     drifted on t12), scores a cell by protocol v2, keeps models apart, and reads the same result
     files as master_table.py when none is named

The solutions below were written for this file (they are fixtures, not model output). Verdicts come
from grader.grade_one, i.e. the grader's subprocess sandbox.

TIME IS CPU TIME (2026-12-06). The grader's limit is 60 s of wall clock and the grading host is shared.
"The O(n^2) solution times out", asked of the grader on a busy host, is also true of a solution that
would pass on an idle one - so it proves nothing about the size of the hidden input. The complexity
claims of t01, t02 and t13 are therefore measured with wtf_tools/cpu_child.py, outside the grader:
a violator must still be running after 3 x 60 s of CPU, and a correct solution must need less than a
sixth of the limit.

Why 3 x and not "a little more than the limit" (review note 2026-12-06; until then it was 1.25 x).
CPU time is not a constant of the program: under load the same work costs more CPU seconds. One
fixture was measured at 1.8 s, 2.5-3.9 s and 4.4 s of CPU on this host in different runs of that day -
2.4x apart. "Still running after 75 s of CPU on a busy host" is therefore also true of a program
that needs 31-60 s on a quiet one, i.e. of a program that PASSES there. Asking for three times the
limit certifies such a program only if the load stretches its CPU time threefold or more.

What the margin leaves, measured on 2026-12-06 with the host busy: the weakest of the seven
violators, the LFU with list buckets, runs to its end in 252 s of CPU when it shares the cores at
normal priority and in 243 s with a core to itself at raised priority (4.0-4.2 x the limit; long
runs are steady, the 2.4x spread was seen on runs of a few seconds); the LRU with list.remove needs
364 s; the others more. So 3 x is passed with a third to spare. If a violator ever ENDS between
the limit and 3 x the limit - on a faster or a quieter machine - this file says NOT PROVEN and
fails: the remedy is then a larger hidden input in the test, not a smaller factor here.
"""
import sys, os, io, json, hashlib, inspect, time, shutil, tempfile, threading, contextlib
import concurrent.futures as cf

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]
FAST = "--fast" in ARGS
DEFS = os.path.abspath(ARGS[ARGS.index("--dir") + 1]) if "--dir" in ARGS else HERE
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import grader                      # the grader always comes from this directory
from wtf_tools.cpu_child import run_metered

TIMEOUT = 60                       # grader.run_python: seconds of wall clock per candidate block (checked in C)
CPU_PROOF_FACTOR = 3               # see the module docstring: CPU time stretches under load (2.4x was measured)
CPU_PROOF = CPU_PROOF_FACTOR * TIMEOUT   # still running after this much CPU = needs more than the limit on a quiet host too
CPU_EASY = TIMEOUT / 6.0           # a correct solution is expected to stay under this

BACKUP = os.path.join(HERE, "_backup_pre_audit_20261205")
SPLIT_FILES = ["tests.json", "tests2.json", "tests3.json", "tests4.json", "tests5.json"]
ALL_FILES = SPLIT_FILES + ["tests_longctx.json"]

# sha256 of every prompt as it was before the audit work (computed from _backup_pre_audit_20261205).
# Prompts are frozen: 220 models were generated against them and cannot be re-run.
PROMPT_SHA256 = {
    "t01_lis": "5ee235a0cb36e201f37905f3963cf8c0c7147689276128a533c10172fb4014df",
    "t02_lru": "5b386a2986d5d5d72505227c1b87b59c26f2bc276f559cd6d2ebedf6b2d2b766",
    "t03_fix_bsearch": "48c6d32395e6d2fdcc1743ed5c8796159607ba24aa4192d61d75691ae2aba24d",
    "t04_roman": "5040cfc3eb538db8288f42a3821a0fffa2c9f1c1edaff5331d42ae6897f2a635",
    "t05_parse_logs": "e22ef77f0833862ce8b65f024185ac453fbc1f1fbbde4066b28a6afd2d0ddb5b",
    "t06_sql_nth_salary": "0cba55aa55a1dc93d98d470a01208dc5433ad0a8b9289ecc2dd90f14ef2495fc",
    "t07_rate_limiter": "25e8a5c785fa15de89f598f3908b63652e7b7b6dbdcbb49249c49bc53bf3ad01",
    "t08_refactor": "42a0a1a91b1799b44f7b7cf693f584d33f5e1f18ca6ba2dde43490de02d9f13c",
    "t09_fix_failing_test": "d7a2d2b158753009b342ec0816426386bd46042d4004aa3681cdd3ed803b8b77",
    "t10_html_clock": "cf4d895860c7f285d04a6b0f9e36fcf61644b0434b5f9831bb3cf61debd90445",
    "t11_regex_match": "c4e1baf788ef0732e1c4f3c9657532b5ea616289887988b070442d776c654547",
    "t12_expr_eval": "3433fd2203e7712d45958b6f9ea97c343a6a4186434825eae980015bfca4f7ef",
    "t13_lfu_cache": "9e1b6f4b3f678117526da5f8d9bf8a581d2cec3c60b6f3945d349ef83c496db6",
    "t14_median_sorted": "d505722ced0029bd610aeb124bbf16864a4fe98b35e3dc83e22f0776d157e0b4",
    "t15_sql_streak": "699cee57f1fb6b07475cd1a52236e69b95f14380c346dc64d1ead8552140b6e3",
    "t16_min_window": "c059a361d60ee7425740049825c66a3f0abe0569481c84d3c41aab2d6ffa51a8",
    "t17_dijkstra": "b3aa379cac674a722364f44e84d04a32c2397c4baacbe00ed23771192528a6da",
    "t18_longest_inc_path": "9bf86d9c8cbf4bd35805b4b3089c8c93781751d95f5a690373e30a1859d49c81",
    "t19_decode_ways": "8d8490e66177451ca3a9e14009bfe909e217ee70a19b2c5e8a1607934444a2d1",
    "t20_sql_hierarchy": "d13581ea7773c1846cca91b50422deec8685e6db4b0c7299a5d05c0565437b0a",
    "t21_pricing": "bb7f28bf1f5fcb9fbce0ab0b28d90f2d1ebd62f1ead50efbc1e0de28816a8e46",
    "t22_graph": "1700c47790ff0edfcfc1268503724d07039ceb477aac5515087268e4a53a946e",
    "t23_leap": "a9a98f23895bf3e0112b33adb90246ac2894078f34e0178d8a17de408de39927",
    "t24_tokenizer": "63675f177cbb0d131a6be68009aba82a4c3f152e76d452866c90faadc9b699af",
    "t25_memoize": "44538feab892f584e15ae4fbd4c1c665b1990fa2f6c1b1b303b8e06193a11996",
    "t26_sudoku": "a6b28e3171d92821b82ef250834d8fffa99aab96b0c42e45f8761c05d4476d7a",
    "t27_skyline": "537c24ba76ad8a9ed838ba33a461fd0a4ff7d630cf160c4eb8c7992dd2f838f5",
    "t28_text_justify": "d0835217a6252c390e0f73bf038eb5294eb5620b49ab4dc5b0b3e9616af00724",
    "t29_max_flow": "144fd8059c78edb9052b3a2520e1147d6ac393d536090c3617a1b9ddacc0a875",
    "t30_word_break2": "51221ba4438add0a6fa044f775e9766f684fca4072c0800497bf9b97021d471e",
    "t_longctx_early": "39a2a66e44d2bf62e90d42324ef94cd282818312a169fb1cb88cd818aa82f31f",
    "t_longctx_late": "57bbd0e90c6b7d63278e90111dbc72a453d563c5723b845c4b98194b711a03e4",
}

_failures = []
_lock = threading.Lock()


def check(cond, what):
    with _lock:
        print(("  ok    " if cond else "  FAIL  ") + what, flush=True)
        if not cond:
            _failures.append(what)
    return bool(cond)


def load(root, name):
    with open(os.path.join(root, name), encoding="utf-8") as f:
        return json.load(f)


def tests_of(root):
    out = {}
    for name in ALL_FILES:
        for t in load(root, name)["tests"]:
            out[t["id"]] = t
    return out


T = tests_of(DEFS)
OLD = tests_of(BACKUP) if os.path.isdir(BACKUP) else None      # pre-audit definitions, while still on disk
SHOW_OLD = OLD is not None and DEFS == HERE


def py(code):
    return "```python\n" + code.strip("\n") + "\n```"


def grade(tid, response, defs=None):
    return grader.grade_one((defs or T)[tid], response)


def expect_pass(tid, name, response):
    t0 = time.time()
    ok, why = grade(tid, response)
    check(ok, "%s  PASS expected: %s  [%s, %.1fs]" % (tid, name, str(why)[:80], time.time() - t0))


def expect_fail(tid, name, response, reason_has=None):
    """The defective solution must FAIL (optionally: for the stated reason)."""
    t0 = time.time()
    ok, why = grade(tid, response)
    good = (not ok) and (reason_has is None or reason_has in str(why))
    check(good, "%s  FAIL expected: %s  [%s, %.1fs]" % (tid, name, str(why)[:90], time.time() - t0))


def old_passes(tid, name, response):
    """Where the pre-audit definition is still on disk: show that it let this solution through,
    i.e. that the expect_fail next to this call does not hold on the old definitions."""
    if SHOW_OLD:
        ok, _ = grade(tid, response, OLD)
        check(ok, "%s  (the pre-audit definition let it through: %s)" % (tid, name))


def metered(tid, code, cpu_limit):
    """The fixture `code` against the hidden asserts of `tid`, outside the grader, with the CPU clock
    running: -> wtf_tools.cpu_child.Result. The script is what grader.run_python executes (model code,
    then the asserts, then OK_VERIFIED)."""
    t = T[tid]
    pre = (t["preamble"] + "\n\n") if t.get("preamble") else ""
    return run_metered(pre + code.strip("\n") + "\n\n# ---- verification ----\n" + t["asserts"] + "\nprint('OK_VERIFIED')\n",
                       cpu_limit=cpu_limit)


def expect_cheap(tid, name, code, bound=CPU_EASY):
    """A correct solution: passes through the grader, and needs under `bound` seconds of CPU."""
    ok, why = grade(tid, py(code))
    r = metered(tid, code, TIMEOUT)
    right = r.status == "exit" and r.returncode == 0 and "OK_VERIFIED" in r.stdout
    if right and r.cpu < bound and not ok and "timeout" in str(why):
        # the program is right and cheap by the CPU clock, yet the grader's WALL clock ran out: that is the host
        return check(False, "%s  HOST TOO BUSY - the grader's %d s wall-clock limit expired on a solution that needs %.1f s "
                            "of CPU; re-run when it is quieter, this is not a verdict: %s" % (tid, TIMEOUT, r.cpu, name))
    good = ok and right and r.cpu < bound
    note = "" if good or not right or r.cpu < bound else \
        "  (CPU time stretches under load: re-run on a quieter host before concluding anything about the hidden input)"
    check(good, "%s  PASS expected on under %.0f s of CPU (the limit is %d s): %s  [%s; %s, %.1f s CPU]%s"
          % (tid, bound, TIMEOUT, name, str(why)[:50], r.status, r.cpu, note))


def expect_too_slow(tid, name, code):
    """A solution that breaks the hard complexity requirement: still running after CPU_PROOF seconds
    of CPU - three times the grader's limit, because CPU time itself stretches under load (module
    docstring). Ending between the limit and CPU_PROOF is "not proven", and reported as such: the
    program did not fit the limit on this host now, but a quiet or faster host is not ruled out."""
    r = metered(tid, code, CPU_PROOF)
    verdict = slow_verdict(r)
    if verdict == "busy":
        return check(False, "%s  the host is too busy to measure (%r) - re-run when it is quieter: %s" % (tid, r, name))
    if verdict == "proven":
        return check(True, "%s  needs more than %d x the %d s limit in CPU: %s  [still running after %.1f s CPU]"
                     % (tid, CPU_PROOF_FACTOR, TIMEOUT, name, r.cpu))
    if verdict == "not proven":
        return check(False, "%s  NOT PROVEN: %s ENDED after %.1f s of CPU - over the %d s limit here and now, but under "
                            "%d x: the hidden input leaves too thin a margin for a quiet or a faster host"
                     % (tid, name, r.cpu, TIMEOUT, CPU_PROOF_FACTOR))
    check(False, "%s  needs more CPU than the %d s limit: %s  [ENDED after %.1f s CPU, %s]"
          % (tid, TIMEOUT, name, r.cpu, r.last_error()[:60]))


def slow_verdict(r):
    """What a metered run (wtf_tools.cpu_child.Result) of a complexity violator establishes:
      "proven"      still running after CPU_PROOF seconds of CPU
      "not proven"  it ended correctly having used more CPU than the limit but less than CPU_PROOF:
                    too slow here and now, yet load alone can stretch CPU time that much
      "fits"        it ended inside the limit, or crashed: the hidden input does not stop it
      "busy"        the host gave the child too little CPU to tell - never a verdict
    """
    if r.status == "wall-limit":
        return "busy"
    if r.status == "cpu-limit" and r.cpu >= CPU_PROOF:
        return "proven"
    if r.status == "exit" and r.returncode == 0 and r.cpu > TIMEOUT:
        return "not proven"
    return "fits"


def e_time_is_cpu_time():
    """The rules of this file's own time measurements (review note 2026-12-06), on made-up results -
    nothing is run. Fails on the earlier version of this file, whose proof was 1.25 x the limit."""
    print("E. time is CPU time, with a margin for load")
    from wtf_tools.cpu_child import Result
    limit = inspect.signature(grader.run_python).parameters["timeout"].default
    check(TIMEOUT == limit and CPU_PROOF >= 3 * limit,
          "a violator counts as proven only after %.0f s of CPU = %.2f x the grader's %d s limit (at least 3 x: CPU time "
          "itself was seen to stretch 2.4x and more under load)" % (CPU_PROOF, CPU_PROOF / float(limit), limit))
    made_up = ((Result("cpu-limit", None, CPU_PROOF + 0.1, 400.0, "", ""), "proven"),
               (Result("exit", 0, 1.25 * TIMEOUT, 300.0, "OK_VERIFIED", ""), "not proven"),     # the old proof threshold
               (Result("exit", 0, 2.4 * TIMEOUT, 300.0, "OK_VERIFIED", ""), "not proven"),      # a 60 s program, stretched 2.4x
               (Result("exit", 0, 0.5 * TIMEOUT, 40.0, "OK_VERIFIED", ""), "fits"),
               (Result("exit", 1, 2 * TIMEOUT, 200.0, "", "AssertionError"), "fits"),
               (Result("wall-limit", None, 3.0, 9000.0, "", ""), "busy"))
    for r, want in made_up:
        check(slow_verdict(r) == want, "%r is read as '%s'" % (r, want))


# ================================================================================================ A
def a_frozen_prompts():
    print("A. prompts are frozen")
    check(sorted(T) == sorted(PROMPT_SHA256), "the 32 standard test ids are unchanged")
    bad = [i for i, t in T.items() if hashlib.sha256(t["prompt"].encode("utf-8")).hexdigest() != PROMPT_SHA256.get(i)]
    check(not bad, "every prompt in the split files matches its pre-audit sha256" + (" - CHANGED: %s" % bad if bad else ""))
    allp = {t["id"]: t["prompt"] for t in load(DEFS, "tests_all.json")["tests"]}
    bad = [i for i, p in allp.items() if hashlib.sha256(p.encode("utf-8")).hexdigest() != PROMPT_SHA256.get(i)]
    check(not bad and len(allp) == 30, "every prompt in tests_all.json (what the runners send) matches its pre-audit sha256")
    for name in ALL_FILES + ["tests_all.json"]:
        with open(os.path.join(DEFS, name), "rb") as f:
            raw = f.read()
        # the PowerShell 5.1 runners decode a BOM-less file as ANSI: one non-ASCII byte = mojibake in a prompt
        check(all(b < 128 for b in raw), "%s is pure ASCII" % name)
    if OLD is None:
        print("  note  backup directory not found - compared with the embedded manifest only")
        return
    check(all(hashlib.sha256(t["prompt"].encode("utf-8")).hexdigest() == PROMPT_SHA256[i] for i, t in OLD.items()),
          "the manifest is the backup's: all 32 backup prompts hash to it")
    for name in ALL_FILES:
        new, old = load(DEFS, name)["tests"], load(BACKUP, name)["tests"]
        same = [a["id"] for a in new] == [b["id"] for b in old] and \
            all(a["prompt"].encode("utf-8") == b["prompt"].encode("utf-8") for a, b in zip(new, old))
        check(same, "%s: ids, order and prompt bytes identical to the backup" % name)
    hidden = {"asserts", "more_cases", "must_contain", "must_contain_any", "_comment"}
    touched = {}
    for i, t in T.items():
        diff = {k for k in set(t) | set(OLD[i]) if t.get(k) != OLD[i].get(k)}
        if diff:
            touched[i] = diff
    check(all(d <= hidden for d in touched.values()),
          "only hidden-verification fields differ from the backup (%d tests touched)" % len(touched))


# ================================================================================================ B
def quiet(fn, *args, **kw):
    """Call a generator's main() without its console output: run on a scratch copy it prints
    things like "tests_all.json is OUT OF DATE", which reads like a finding about the real files."""
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*args, **kw)


def b_build_products():
    print("B. build products")
    # Look before importing: the pre-audit gen_longctx.py has no main guard - importing it rewrites
    # tests_longctx.json in the current directory. Only a generator with build_all() is import-safe.
    if not check(os.path.isfile(os.path.join(DEFS, "gen_tests_all.py")),
                 "gen_tests_all.py exists (tests_all.json is generated, not hand-maintained)"):
        return
    with open(os.path.join(DEFS, "gen_longctx.py"), encoding="utf-8") as f:
        if not check("def build_all(" in f.read(),
                     "gen_longctx.py generates hidden asserts on inputs the prompt does not show"):
            return
    sys.path.insert(0, DEFS)
    import gen_tests_all, gen_longctx
    split = gen_tests_all.load_split(DEFS)
    check(load(DEFS, "tests_all.json")["tests"] == split,
          "tests_all.json holds exactly the tests of the split files (run gen_tests_all.py if not)")
    with open(os.path.join(DEFS, "tests_all.json"), encoding="ascii") as f:
        check(f.read() == gen_tests_all.render(split), "tests_all.json is byte-for-byte what gen_tests_all.py writes")
    check(load(DEFS, "tests_longctx.json") == {"tests": gen_longctx.build_all()},
          "tests_longctx.json is exactly what gen_longctx.py generates")

    # hidden long-context values come from the generating formula, on inputs the prompt never shows
    for tid, bug in (("t_longctx_early", 40), ("t_longctx_late", 860)):
        t = T[tid]
        shown = t["prompt"].rsplit("Failing test:\n```python\n", 1)[1].split("\n```")[0]
        check(t["asserts"].startswith(shown + "\n") and len(shown.splitlines()) == 8,
              "%s: the hidden asserts start with the eight lines the prompt shows" % tid)
        extra = t["asserts"][len(shown) + 1:].splitlines()
        want = ["assert f%d(%d) == %d, 'f%d wrong at n=%d'" % (i, n, n * ((i % 9) + 2) + ((i * 7) % 50 + 1), i, n)
                for i in gen_longctx.picks_for(900, bug) for n in gen_longctx.HIDDEN_NS]
        check(extra == want and len(extra) >= 16 and gen_longctx.VISIBLE_N not in gen_longctx.HIDDEN_NS,
              "%s: %d further asserts, on inputs other than the shown one, values = n*C(i)+D(i)" % (tid, len(extra)))

    # both generators refuse to alter a prompt
    tmp = tempfile.mkdtemp(prefix="selftest_tests_")
    try:
        for name in SPLIT_FILES + ["tests_all.json", "tests_longctx.json"]:
            shutil.copyfile(os.path.join(DEFS, name), os.path.join(tmp, name))
        check(quiet(gen_tests_all.main, ["--check"], root=tmp) == 0, "gen_tests_all --check accepts an in-sync copy")
        d = load(tmp, "tests3.json")
        d["tests"][0]["asserts"] += "\nassert True"
        with open(os.path.join(tmp, "tests3.json"), "w", encoding="utf-8") as f:
            json.dump(d, f)
        check(quiet(gen_tests_all.main, ["--check"], root=tmp) == 1, "gen_tests_all --check reports a split file that changed")
        check(quiet(gen_tests_all.main, [], root=tmp) == 0 and quiet(gen_tests_all.main, ["--check"], root=tmp) == 0,
              "gen_tests_all regenerates tests_all.json from the split files")
        d["tests"][0]["prompt"] += " "
        with open(os.path.join(tmp, "tests3.json"), "w", encoding="utf-8") as f:
            json.dump(d, f)
        try:
            quiet(gen_tests_all.main, [], root=tmp)
            refused = False
        except SystemExit as e:
            refused = "REFUSING" in str(e)
        check(refused, "gen_tests_all refuses to write a tests_all.json with a changed prompt")
        d = load(tmp, "tests_longctx.json")
        d["tests"][1]["prompt"] = d["tests"][1]["prompt"].replace("900 functions", "900 small functions")
        with open(os.path.join(tmp, "tests_longctx.json"), "w", encoding="utf-8") as f:
            json.dump(d, f)
        try:
            quiet(gen_longctx.main, out=os.path.join(tmp, "tests_longctx.json"))
            refused = False
        except SystemExit as e:
            refused = "REFUSING" in str(e)
        check(refused, "gen_longctx refuses to overwrite a file whose prompt it would change")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    b_guards_do_not_depend_on_the_generated_file(gen_tests_all, gen_longctx)
    b_gen_longctx_check_mode(gen_longctx)


def b_gen_longctx_check_mode(gen_longctx):
    """`python gen_longctx.py --check` (2026-12-06). The script ignored its arguments: asked to check -
    the option its sibling gen_tests_all.py has - it REWROTE tests_longctx.json and printed two lines
    that read like a report, with a token estimate (characters / 4 = 46K) that contradicted the
    53-54K the engines counted."""
    tmp = tempfile.mkdtemp(prefix="selftest_tests_")
    try:
        out = os.path.join(tmp, "tests_longctx.json")
        shutil.copyfile(os.path.join(DEFS, "tests_longctx.json"), out)

        def state():
            if not os.path.exists(out):
                return None
            with open(out, "rb") as f:
                return f.read(), os.stat(out).st_mtime_ns

        def run(*argv):
            """(what main returned, or the text of its SystemExit; True if the file was left alone)"""
            before = state()
            try:
                got = quiet(gen_longctx.main, out=out, argv=tuple(argv))
            except TypeError:           # the earlier script: main() knows no arguments and always writes
                got = "main() takes no arguments - they are ignored and the file is rewritten"
            except SystemExit as e:
                got = str(e)
            return got, state() == before
        got, untouched = run("--check")
        check(got == 0 and untouched, "gen_longctx --check accepts the generated file and does not rewrite it  [%s]" % (got,))
        with open(out, "ab") as f:
            f.write(b"\n")
        got, untouched = run("--check")
        check(got == 1 and untouched, "gen_longctx --check reports a file that is not byte for byte the generator's, "
                                      "and leaves it alone  [%s]" % (got,))
        got, untouched = run("--chek")
        check(isinstance(got, str) and "unknown argument" in got and untouched,
              "gen_longctx refuses an argument it does not know instead of rewriting the file  [%s]" % str(got)[:70])
        os.remove(out)
        got, untouched = run("--check")
        check(got == 1 and untouched, "gen_longctx --check reports a missing file and does not create it  [%s]" % (got,))
        got, _ = run()
        with open(os.path.join(DEFS, "tests_longctx.json"), "rb") as f:
            good = f.read()
        check(got == 0 and state() is not None and state()[0] == good,
              "gen_longctx without arguments writes the file, byte for byte the one in the benchmark directory")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                gen_longctx.main(out=out)
            except Exception as e:      # reported by the checks above
                buf.write(str(e))
        check("tokens" not in buf.getvalue(), "gen_longctx prints no token estimate (it printed characters / 4 = 46K; "
                                              "the engines counted 53-54K)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def b_guards_do_not_depend_on_the_generated_file(gen_tests_all, gen_longctx):
    """Review notes of 2026-12-05. The prompt guard of both generators compared with the generated
    file on disk: a truncated tests_all.json made gen_tests_all.py die with a JSONDecodeError (write
    mode and --check alike), and once the file had been deleted to get going again the guard was gone -
    a changed prompt was written without a word. The guard is now a sha256 manifest in the generator."""
    def raises(fn, *a, **kw):
        """'' when fn returns, else the exception as text (SystemExit included)."""
        try:
            quiet(fn, *a, **kw)
            return ""
        except BaseException as e:          # SystemExit is the generators' way of refusing
            return "%s: %s" % (type(e).__name__, e)

    def said(fn, *a, **kw):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = fn(*a, **kw)
        return rc, buf.getvalue()

    frozen_all = getattr(gen_tests_all, "FROZEN_PROMPT_SHA256", None)
    frozen_long = getattr(gen_longctx, "FROZEN_PROMPT_SHA256", None)
    if not check(frozen_all is not None and frozen_long is not None,
                 "both generators carry their own sha256 manifest of the frozen prompts"):
        return
    merged = dict(frozen_all, **frozen_long)
    check(merged == PROMPT_SHA256 and len(frozen_all) == 30 and len(frozen_long) == 2,
          "the generators' manifests are the manifest of this file (30 + 2 prompts)")
    tmp = tempfile.mkdtemp(prefix="selftest_tests_")
    try:
        def fresh():
            for name in SPLIT_FILES + ["tests_all.json", "tests_longctx.json"]:
                shutil.copyfile(os.path.join(DEFS, name), os.path.join(tmp, name))
        out = os.path.join(tmp, "tests_all.json")
        with open(os.path.join(DEFS, "tests_all.json"), "rb") as f:
            good = f.read()

        # 1. an unreadable tests_all.json: reported, then simply regenerated
        for label, content in (("truncated", good[:len(good) // 2]), ("empty", b"")):
            fresh()
            with open(out, "wb") as f:
                f.write(content)
            why = raises(gen_tests_all.main, ["--check"], root=tmp)
            rc = quiet(gen_tests_all.main, ["--check"], root=tmp) if not why else None
            check(rc == 1, "gen_tests_all --check reports a %s tests_all.json instead of crashing%s"
                  % (label, " [%s]" % why[:60] if why else ""))
            why = raises(gen_tests_all.main, [], root=tmp)
            with open(out, "rb") as f:
                check(not why and f.read() == good, "gen_tests_all regenerates a %s tests_all.json byte for byte%s"
                      % (label, " [%s]" % why[:60] if why else ""))

        # 2. no tests_all.json at all + a changed prompt in a split file: still refused
        fresh()
        os.remove(out)
        d = load(tmp, "tests3.json")
        d["tests"][0]["prompt"] += " "
        with open(os.path.join(tmp, "tests3.json"), "w", encoding="utf-8") as f:
            json.dump(d, f)
        why = raises(gen_tests_all.main, [], root=tmp)
        check("REFUSING" in why and not os.path.exists(out),
              "gen_tests_all refuses a changed prompt even when there is no tests_all.json to compare with")
        check(quiet(gen_tests_all.main, ["--check"], root=tmp) == 1, "... and --check reports it")

        # 3. a frozen test cannot silently disappear from the file the runners read
        fresh()
        d = load(tmp, "tests5.json")
        gone = d["tests"].pop()["id"]
        with open(os.path.join(tmp, "tests5.json"), "w", encoding="utf-8") as f:
            json.dump(d, f)
        why = raises(gen_tests_all.main, [], root=tmp)
        with open(out, "rb") as f:
            check("REFUSING" in why and gone in why and f.read() == good,
                  "gen_tests_all refuses to drop the frozen test %s from tests_all.json" % gone)

        # 4. --check says WHAT is out of date (it printed an empty 'differs for:' list for these two)
        fresh()
        d = load(tmp, "tests_all.json")
        d["tests"].reverse()
        with open(out, "w", encoding="ascii") as f:
            f.write(gen_tests_all.render(d["tests"]))
        rc, text = said(gen_tests_all.main, ["--check"], root=tmp)
        check(rc == 1 and "different order" in text, "gen_tests_all --check names a changed ORDER of tests")
        fresh()
        d = load(tmp, "tests_all.json")
        dropped = d["tests"].pop(3)["id"]
        with open(out, "w", encoding="ascii") as f:
            f.write(gen_tests_all.render(d["tests"]))
        rc, text = said(gen_tests_all.main, ["--check"], root=tmp)
        check(rc == 1 and "missing from tests_all.json: " + dropped in text,
              "gen_tests_all --check names a test that is MISSING from tests_all.json (%s)" % dropped)
        fresh()
        with open(out, "w", encoding="ascii") as f:
            json.dump(load(DEFS, "tests_all.json"), f, indent=1)
        rc, text = said(gen_tests_all.main, ["--check"], root=tmp)
        check(rc == 1 and "byte-for-byte" in text, "gen_tests_all --check notices a re-formatted file with the same tests")

        # 5. gen_longctx: an edit to the generator that changes a prompt is refused with NO file on disk
        fresh()
        lout = os.path.join(tmp, "tests_longctx.json")
        os.remove(lout)
        keep = gen_longctx.VISIBLE_N
        try:
            gen_longctx.VISIBLE_N = 8                      # "the failing test now shows f(8)": another prompt
            why = raises(gen_longctx.main, out=lout)
        finally:
            gen_longctx.VISIBLE_N = keep
        check("REFUSING" in why and not os.path.exists(lout),
              "gen_longctx refuses a prompt-changing generator edit even when there is no tests_longctx.json")
        # 6. ... and a truncated tests_longctx.json is regenerated instead of crashing the generator
        with open(os.path.join(DEFS, "tests_longctx.json"), "rb") as f:
            lgood = f.read()
        with open(lout, "wb") as f:
            f.write(lgood[:1000])
        why = raises(gen_longctx.main, out=lout)
        with open(lout, "rb") as f:
            check(not why and f.read() == lgood, "gen_longctx regenerates a truncated tests_longctx.json byte for byte%s"
                  % (" [%s]" % why[:60] if why else ""))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ================================================================================================ C: fixtures
# ---- t01 ---------------------------------------------------------------------------------------
LIS_BISECT = '''
import bisect
def lis(nums):
    tails = []
    for x in nums:
        i = bisect.bisect_left(tails, x)
        if i == len(tails): tails.append(x)
        else: tails[i] = x
    return len(tails)
'''
LIS_FENWICK = '''
def lis(nums):
    if not nums: return 0
    vals = sorted(set(nums)); rank = {v: i + 1 for i, v in enumerate(vals)}
    n = len(vals); tree = [0] * (n + 1); best = 0
    for x in nums:
        r = rank[x]; i = r - 1; m = 0
        while i > 0:
            if tree[i] > m: m = tree[i]
            i -= i & -i
        m += 1
        if m > best: best = m
        i = r
        while i <= n:
            if tree[i] < m: tree[i] = m
            i += i & -i
    return best
'''
LIS_QUADRATIC_DP = '''
def lis(nums):
    n = len(nums)
    if n == 0: return 0
    dp = [1] * n
    for i in range(n):
        x = nums[i]; best = 0
        for j in range(i):
            if nums[j] < x and dp[j] > best: best = dp[j]
        dp[i] = best + 1
    return max(dp)
'''
LIS_TAILS_LINEAR_SCAN = '''
def lis(nums):
    tails = []
    for x in nums:
        i = len(tails)
        while i > 0 and tails[i - 1] >= x:      # linear search from the end instead of a binary search
            i -= 1
        if i == len(tails): tails.append(x)
        else: tails[i] = x
    return len(tails)
'''
# ---- t02 ---------------------------------------------------------------------------------------
LRU_ORDEREDDICT = '''
from collections import OrderedDict
class LRUCache:
    def __init__(self, capacity):
        self.cap = capacity; self.d = OrderedDict()
    def get(self, key):
        if key not in self.d: return -1
        self.d.move_to_end(key); return self.d[key]
    def put(self, key, value):
        if key in self.d: self.d.move_to_end(key)
        self.d[key] = value
        if len(self.d) > self.cap: self.d.popitem(last=False)
'''
LRU_LINKED_LIST = '''
class _Node:
    __slots__ = ("k", "v", "p", "n")
    def __init__(self, k=0, v=0): self.k = k; self.v = v; self.p = None; self.n = None
class LRUCache:
    def __init__(self, capacity):
        self.cap = capacity; self.m = {}
        self.h = _Node(); self.t = _Node(); self.h.n = self.t; self.t.p = self.h
    def _rm(self, x): x.p.n = x.n; x.n.p = x.p
    def _add(self, x):
        x.p = self.t.p; x.n = self.t; self.t.p.n = x; self.t.p = x
    def get(self, key):
        x = self.m.get(key)
        if x is None: return -1
        self._rm(x); self._add(x); return x.v
    def put(self, key, value):
        x = self.m.get(key)
        if x is not None:
            x.v = value; self._rm(x); self._add(x); return
        if len(self.m) >= self.cap:
            l = self.h.n; self._rm(l); del self.m[l.k]
        x = _Node(key, value); self.m[key] = x; self._add(x)
'''
LRU_PLAIN_DICT = '''
class LRUCache:
    def __init__(self, capacity):
        self.cap = capacity; self.d = {}
    def get(self, key):
        if key not in self.d: return -1
        v = self.d.pop(key); self.d[key] = v; return v
    def put(self, key, value):
        if key in self.d: self.d.pop(key)
        elif len(self.d) >= self.cap: del self.d[next(iter(self.d))]
        self.d[key] = value
'''
LRU_LIST_REMOVE = '''
class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity; self.cache = {}; self.order = []
    def get(self, key):
        if key not in self.cache: return -1
        self.order.remove(key); self.order.append(key)        # O(n) on every access
        return self.cache[key]
    def put(self, key, value):
        if key in self.cache:
            self.order.remove(key)
        elif len(self.cache) >= self.capacity:
            oldest = self.order.pop(0); del self.cache[oldest]
        self.cache[key] = value; self.order.append(key)
'''
LRU_MIN_SCAN = '''
class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity; self.cache = {}; self.used = {}; self.tick = 0
    def get(self, key):
        if key not in self.cache: return -1
        self.tick += 1; self.used[key] = self.tick
        return self.cache[key]
    def put(self, key, value):
        self.tick += 1
        if key not in self.cache and len(self.cache) >= self.capacity:
            lru = min(self.used, key=self.used.get)                # O(n) on every eviction
            del self.cache[lru]; del self.used[lru]
        self.cache[key] = value; self.used[key] = self.tick
'''
LRU_CRASH_ON_NEWEST = '''
class _Node:
    def __init__(self, k, v): self.k = k; self.v = v; self.prev = None; self.next = None
class LRUCache:
    def __init__(self, capacity):
        self.cap = capacity; self.map = {}; self.head = None; self.tail = None     # head = least recent
    def _unlink(self, x):
        x.next.prev = x.prev                      # BUG: the most recently used node has no successor
        if x.prev: x.prev.next = x.next
        else: self.head = x.next
    def _append(self, x):
        x.prev = self.tail; x.next = None
        if self.tail: self.tail.next = x
        else: self.head = x
        self.tail = x
    def get(self, key):
        x = self.map.get(key)
        if x is None: return -1
        self._unlink(x); self._append(x)
        return x.v
    def put(self, key, value):
        x = self.map.get(key)
        if x is not None:
            x.v = value; self._unlink(x); self._append(x); return
        if len(self.map) >= self.cap:
            lru = self.head; self._unlink(lru); del self.map[lru.k]
        x = _Node(key, value); self.map[key] = x; self._append(x)
'''
# ---- t13 ---------------------------------------------------------------------------------------
LFU_BUCKETS = '''
from collections import defaultdict, OrderedDict
class LFUCache:
    def __init__(self, capacity):
        self.cap = capacity; self.val = {}; self.freq = {}
        self.buckets = defaultdict(OrderedDict); self.minf = 0
    def _touch(self, key):
        f = self.freq[key]; del self.buckets[f][key]
        if not self.buckets[f]:
            del self.buckets[f]
            if self.minf == f: self.minf = f + 1
        self.freq[key] = f + 1; self.buckets[f + 1][key] = None
    def get(self, key):
        if key not in self.val: return -1
        self._touch(key); return self.val[key]
    def put(self, key, value):
        if self.cap <= 0: return
        if key in self.val:
            self.val[key] = value; self._touch(key); return
        if len(self.val) >= self.cap:
            k, _ = self.buckets[self.minf].popitem(last=False)
            if not self.buckets[self.minf]: del self.buckets[self.minf]
            del self.val[k]; del self.freq[k]
        self.val[key] = value; self.freq[key] = 1; self.buckets[1][key] = None; self.minf = 1
'''
# The same design with plain dicts: the oldest key of a bucket is next(iter(bucket)). Correct - a dict
# keeps insertion order - but CPython's iterator walks the slots of the keys deleted before it, so the
# eviction phase costs more than O(1) per key. The legitimate design nearest to the time limit.
LFU_DICT_BUCKETS_ITER = LFU_BUCKETS.replace("defaultdict(OrderedDict)", "defaultdict(dict)").replace(
    "k, _ = self.buckets[self.minf].popitem(last=False)", "k = next(iter(self.buckets[self.minf])); del self.buckets[self.minf][k]")
assert "next(iter(" in LFU_DICT_BUCKETS_ITER and "defaultdict(dict)" in LFU_DICT_BUCKETS_ITER
LFU_LINKED_LISTS = '''
class _Node:
    __slots__ = ("k", "v", "f", "p", "n")
    def __init__(self, k=None, v=None): self.k = k; self.v = v; self.f = 1; self.p = None; self.n = None
class _DL:
    def __init__(self):
        self.h = _Node(); self.t = _Node(); self.h.n = self.t; self.t.p = self.h; self.size = 0
    def add(self, x):
        x.p = self.t.p; x.n = self.t; self.t.p.n = x; self.t.p = x; self.size += 1
    def rm(self, x):
        x.p.n = x.n; x.n.p = x.p; self.size -= 1
    def popfirst(self):
        x = self.h.n; self.rm(x); return x
class LFUCache:
    def __init__(self, capacity):
        self.cap = capacity; self.nodes = {}; self.lists = {}; self.minf = 0
    def _bump(self, x):
        l = self.lists[x.f]; l.rm(x)
        if l.size == 0:
            del self.lists[x.f]
            if self.minf == x.f: self.minf += 1
        x.f += 1
        self.lists.setdefault(x.f, _DL()).add(x)
    def get(self, key):
        x = self.nodes.get(key)
        if x is None: return -1
        self._bump(x); return x.v
    def put(self, key, value):
        if self.cap <= 0: return
        x = self.nodes.get(key)
        if x is not None:
            x.v = value; self._bump(x); return
        if len(self.nodes) >= self.cap:
            l = self.lists[self.minf]; y = l.popfirst()
            if l.size == 0: del self.lists[self.minf]
            del self.nodes[y.k]
        x = _Node(key, value); self.nodes[key] = x
        self.lists.setdefault(1, _DL()).add(x); self.minf = 1
'''
LFU_MIN_SCAN = '''
class LFUCache:
    def __init__(self, capacity):
        self.cap = capacity; self.val = {}; self.freq = {}; self.used = {}; self.tick = 0
    def get(self, key):
        if key not in self.val: return -1
        self.tick += 1; self.freq[key] += 1; self.used[key] = self.tick
        return self.val[key]
    def put(self, key, value):
        if self.cap <= 0: return
        self.tick += 1
        if key in self.val:
            self.val[key] = value; self.freq[key] += 1; self.used[key] = self.tick; return
        if len(self.val) >= self.cap:
            victim = min(self.val, key=lambda k: (self.freq[k], self.used[k]))      # O(n) on every eviction
            del self.val[victim]; del self.freq[victim]; del self.used[victim]
        self.val[key] = value; self.freq[key] = 1; self.used[key] = self.tick
'''
LFU_KEYS_COPY = '''
from collections import OrderedDict
class LFUCache:
    def __init__(self, capacity):
        self.cap = capacity; self.val = {}; self.freq = {}; self.buckets = {}; self.minf = 0
    def _touch(self, key):
        f = self.freq[key]; del self.buckets[f][key]
        if not self.buckets[f]:
            del self.buckets[f]
            if self.minf == f: self.minf = f + 1
        self.freq[key] = f + 1; self.buckets.setdefault(f + 1, OrderedDict())[key] = None
    def get(self, key):
        if key not in self.val: return -1
        self._touch(key); return self.val[key]
    def put(self, key, value):
        if self.cap <= 0: return
        if key in self.val:
            self.val[key] = value; self._touch(key); return
        if len(self.val) >= self.cap:
            k = list(self.buckets[self.minf].keys())[0]            # copies every key of the bucket per eviction
            del self.buckets[self.minf][k]
            if not self.buckets[self.minf]: del self.buckets[self.minf]
            del self.val[k]; del self.freq[k]
        self.val[key] = value; self.freq[key] = 1; self.buckets.setdefault(1, OrderedDict())[key] = None; self.minf = 1
'''
_TOUCH_OK = "f = self.freq[key]; del self.buckets[f][key]"
LFU_STALE_BUCKET = LFU_BUCKETS.replace(
    _TOUCH_OK, "f = self.freq[key]; self.buckets[f].move_to_end(key)      # BUG: the key also stays in its old bucket")
assert LFU_STALE_BUCKET != LFU_BUCKETS
LFU_POPS_BUCKET_HEAD = LFU_BUCKETS.replace(
    _TOUCH_OK, "f = self.freq[key]; self.buckets[f].popitem(last=False)      # BUG: drops the bucket's OLDEST key, not `key`")
assert LFU_POPS_BUCKET_HEAD != LFU_BUCKETS
LFU_LIST_BUCKETS = '''
class LFUCache:
    def __init__(self, capacity):
        self.cap = capacity; self.val = {}; self.freq = {}; self.buckets = {}; self.minf = 0
    def _touch(self, key):
        f = self.freq[key]; self.buckets[f].remove(key)            # searches the whole bucket on every use
        if not self.buckets[f]:
            del self.buckets[f]
            if self.minf == f: self.minf = f + 1
        self.freq[key] = f + 1; self.buckets.setdefault(f + 1, []).append(key)
    def get(self, key):
        if key not in self.val: return -1
        self._touch(key); return self.val[key]
    def put(self, key, value):
        if self.cap <= 0: return
        if key in self.val:
            self.val[key] = value; self._touch(key); return
        if len(self.val) >= self.cap:
            k = self.buckets[self.minf].pop(0)
            if not self.buckets[self.minf]: del self.buckets[self.minf]
            del self.val[k]; del self.freq[k]
        self.val[key] = value; self.freq[key] = 1; self.buckets.setdefault(1, []).append(key); self.minf = 1
'''
# ---- t07 ---------------------------------------------------------------------------------------
RL_HEAD = '''
import threading, time
class RateLimiter:
    def __init__(self, rate, capacity):
        self.rate = rate; self.capacity = capacity
        self.tokens = capacity; self.last = time.monotonic(); self.lock = threading.Lock()
    def allow(self, tokens=1):
        with self.lock:
            now = time.monotonic()
'''
RL_TAIL = '''
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False
'''


def _rl(refill, tail=RL_TAIL):
    return RL_HEAD + "\n".join("            " + line for line in refill) + tail


RL_EXACT = _rl(["self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)", "self.last = now"])
# integer bucket: drops the fraction of a token when it refills - below the stated rate, above half of it
RL_WHOLE_TOKENS = _rl(["new = int((now - self.last) * self.rate)",
                       "if new > 0:",
                       "    self.tokens = min(self.capacity, self.tokens + new)",
                       "    self.last = now"])
RL_STALE_CLOCK = _rl(["self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)"])   # self.last never advances
RL_NO_REFILL = _rl(["pass"])
RL_FRACTION_LOST = _rl(["self.tokens = min(self.capacity, self.tokens + int((now - self.last) * self.rate))", "self.last = now"])
RL_DOUBLE_COUNT = RL_HEAD + '''
            self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
            if self.tokens >= tokens:
                self.tokens -= tokens
                self.last = now                 # BUG: the clock advances only on success
                return True
            return False
'''
RL_NO_CEILING = _rl(["self.tokens = self.tokens + (now - self.last) * self.rate", "self.last = now"])
RL_IGNORES_TOKENS = _rl(["self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)", "self.last = now"],
                        tail='''
            if self.tokens >= 1:
                self.tokens -= 1                # BUG: `tokens` is ignored
                return True
            return False
''')
# ---- t12 ---------------------------------------------------------------------------------------
EVAL_TEMPLATE = '''
def evaluate(expr):
    s = expr.replace(" ", ""); pos = 0
    def div(a, b):
        @@DIV@@
    def atom():
        nonlocal pos
        if s[pos] == "(":
            pos += 1; v = add(); pos += 1; return v
        j = pos
        while pos < len(s) and s[pos].isdigit(): pos += 1
        return int(s[j:pos])
    def mul():
        nonlocal pos
        v = atom()
        while pos < len(s) and s[pos] in "*/":
            op = s[pos]; pos += 1; w = atom()
            v = v * w if op == "*" else div(v, w)
        return v
    def add():
        nonlocal pos
        v = mul()
        while pos < len(s) and s[pos] in "+-":
            op = s[pos]; pos += 1; w = mul()
            v = v + w if op == "+" else v - w
        return v
    return add()
'''
EVAL_TRUNC = EVAL_TEMPLATE.replace("@@DIV@@", "q = abs(a) // abs(b); return q if (a < 0) == (b < 0) else -q")
EVAL_INT_OF_TRUE_DIV = EVAL_TEMPLATE.replace("@@DIV@@", "return int(a / b)")
EVAL_FLOOR = EVAL_TEMPLATE.replace("@@DIV@@", "return a // b")
EVAL_SIGN_OF_NUMERATOR_ONLY = EVAL_TEMPLATE.replace("@@DIV@@", "return -((-a) // b) if a < 0 else a // b")
# ---- t29 ---------------------------------------------------------------------------------------
FLOW_TEMPLATE = '''
from collections import deque
def max_flow(n, edges, s, t):
    cap = [[0] * n for _ in range(n)]
    for u, v, c in edges:
        @@ADD@@
    flow = 0
    while True:
        par = [-1] * n; par[s] = s; q = deque([s])
        while q and par[t] == -1:
            u = q.popleft()
            for v in range(n):
                if par[v] == -1 and cap[u][v] > 0:
                    par[v] = u; q.append(v)
        if par[t] == -1: return flow
        b = float("inf"); v = t
        while v != s: b = min(b, cap[par[v]][v]); v = par[v]
        v = t
        while v != s: cap[par[v]][v] -= b; cap[v][par[v]] += b; v = par[v]
        flow += b
'''
FLOW_SUM = FLOW_TEMPLATE.replace("@@ADD@@", "cap[u][v] += c")
FLOW_OVERWRITE = FLOW_TEMPLATE.replace("@@ADD@@", "cap[u][v] = c                # BUG: a second edge u->v replaces the first")
FLOW_EDGE_LIST = '''
from collections import deque
def max_flow(n, edges, s, t):
    g = [[] for _ in range(n)]; to = []; cap = []
    for u, v, c in edges:                       # every edge is its own arc: parallel edges need no special case
        g[u].append(len(to)); to.append(v); cap.append(c)
        g[v].append(len(to)); to.append(u); cap.append(0)
    flow = 0
    while True:
        prev = [-1] * n; prev[s] = -2; q = deque([s])
        while q and prev[t] == -1:
            u = q.popleft()
            for e in g[u]:
                if cap[e] > 0 and prev[to[e]] == -1:
                    prev[to[e]] = e; q.append(to[e])
        if prev[t] == -1: return flow
        b = float("inf"); v = t
        while v != s:
            e = prev[v]; b = min(b, cap[e]); v = to[e ^ 1]
        v = t
        while v != s:
            e = prev[v]; cap[e] -= b; cap[e ^ 1] += b; v = to[e ^ 1]
        flow += b
'''


# ---- t06 ---------------------------------------------------------------------------------------
def sql(q):
    return "```sql\n" + q + "\n```"


SQL_SUBQUERY = "SELECT (SELECT DISTINCT salary FROM Employee ORDER BY salary DESC LIMIT 1 OFFSET 1) AS res;"
SQL_MAX_BELOW_MAX = "SELECT MAX(salary) AS res FROM Employee WHERE salary < (SELECT MAX(salary) FROM Employee);"
SQL_DENSE_RANK = ("SELECT (SELECT salary FROM (SELECT salary, DENSE_RANK() OVER (ORDER BY salary DESC) AS r FROM Employee) "
                  "WHERE r = 2 LIMIT 1) AS res;")
SQL_BARE_OFFSET = "SELECT DISTINCT salary AS res FROM Employee ORDER BY salary DESC LIMIT 1 OFFSET 1;"      # no row instead of NULL
SQL_NOT_DISTINCT = "SELECT (SELECT salary FROM Employee ORDER BY salary DESC LIMIT 1 OFFSET 1) AS res;"     # NULL-safe, ignores DISTINCT
# NULL-safe by counting distinct values, but then skips one ROW, not one distinct value
SQL_SKIPS_ROW_NOT_VALUE = ("SELECT CASE WHEN COUNT(DISTINCT salary) < 2 THEN NULL ELSE "
                           "(SELECT salary FROM Employee ORDER BY salary DESC LIMIT 1 OFFSET 1) END AS res FROM Employee;")
SQL_COALESCE_TOP = ("SELECT COALESCE((SELECT DISTINCT salary FROM Employee ORDER BY salary DESC LIMIT 1 OFFSET 1), "
                    "(SELECT MAX(salary) FROM Employee)) AS res;")                                           # falls back to the top salary


# ---- t10 ---------------------------------------------------------------------------------------
def page(script, style="<style>#clock{font:48px monospace}</style>"):
    return ("```html\n<!DOCTYPE html><html><head>" + style + "</head><body><div id=\"clock\">00:00:00</div>\n<script>\n"
            + script + "\n</script></body></html>\n```")


JS_FMT = ("function show(){var d=new Date();var p=function(n){return String(n).padStart(2,'0')};"
          "document.getElementById('clock').textContent=p(d.@@H@@())+':'+p(d.@@M@@())+':'+p(d.@@S@@());}\n")
JS_LOCAL = JS_FMT.replace("@@H@@", "getHours").replace("@@M@@", "getMinutes").replace("@@S@@", "getSeconds")
JS_UTC = JS_FMT.replace("@@H@@", "getUTCHours").replace("@@M@@", "getUTCMinutes").replace("@@S@@", "getUTCSeconds")
HTML_SETINTERVAL = page(JS_LOCAL + "show(); setInterval(show, 1000);")
HTML_SETTIMEOUT_LOOP = page(JS_LOCAL + "function tick(){show(); setTimeout(tick, 1000 - Date.now() % 1000);} tick();")
HTML_RAF_LOOP = page(JS_LOCAL + "var last=-1;function loop(){var s=new Date().getSeconds();if(s!==last){last=s;show();}"
                     "requestAnimationFrame(loop);} loop();")
HTML_UTC = page(JS_UTC + "show(); setInterval(show, 1000);")
# CSS in style="..." attributes only - the most literal reading of "all CSS must be inline"
HTML_STYLE_ATTRIBUTES = page(JS_LOCAL + "show(); setInterval(show, 1000);", style="").replace(
    '<div id="clock">', '<div id="clock" style="font: 48px monospace; text-align: center">')
assert "<style" not in HTML_STYLE_ATTRIBUTES and "style=" in HTML_STYLE_ATTRIBUTES
HTML_NO_CSS = page(JS_LOCAL + "show(); setInterval(show, 1000);", style="")           # no CSS at all
assert "style" not in HTML_NO_CSS
HTML_STATIC = page(JS_LOCAL + "show();")                                              # no timer: not a live clock
HTML_NO_TIME_SOURCE = page("function tick(){var e=document.getElementById('clock');e.textContent=e.textContent;"
                           "setTimeout(tick,1000);} tick();")                        # re-arms a timer, never reads the time
HTML_LOCALE_STRING = page("setInterval(function(){document.getElementById('clock').textContent="
                          "new Date().toLocaleTimeString();},1000);")                # format = browser locale
# the shape of the second stored toLocaleTimeString clock (GigaChat3.1-10B): 2-digit options, then every
# colon replaced by ' : ' - "01 : 05 : 09 PM" under en-US
HTML_LOCALE_STRING_OPTIONS = page(
    "function tick(){var s=new Date().toLocaleTimeString([], {hour:'2-digit', minute:'2-digit', second:'2-digit'});"
    "document.getElementById('clock').textContent=s.replace(/:/g, ' : ');}\nsetInterval(tick,1000); tick();")
# a working clock delivered the way nl2sh-1.5b delivered it: no fence, no CSS, one line
HTML_BARE_NO_CSS = ('<!DOCTYPE html><html><head></head><body> <div id="clock"></div> <script type="text/javascript">'
                    "function tick(){var now=new Date();var h=now.getHours(),m=now.getMinutes(),s=now.getSeconds();"
                    "h=(h<10?'0'+h:h);m=(m<10?'0'+m:m);s=(s<10?'0'+s:s);document.getElementById('clock').innerHTML=h+':'+m+':'+s}"
                    "setInterval(tick,1000)</script> </body></html>")
# ---- long context ------------------------------------------------------------------------------
# test id -> (function, its true body, a line through the single visible point, the visible value)
LONG_FIX = {"t_longctx_early": ("f40", "n * 6 + 31", "n * 10 + 3", 73), "t_longctx_late": ("f860", "n * 7 + 21", "n * 10", 70)}


def c_fixtures():
    print("C. strengthened tests: correct solutions pass, the old loopholes fail")
    # --- t06: the NULL branch
    tid = "t06_sql_nth_salary"
    for name, q in (("scalar subquery", SQL_SUBQUERY), ("MAX below MAX", SQL_MAX_BELOW_MAX), ("DENSE_RANK", SQL_DENSE_RANK)):
        expect_pass(tid, name, sql(q))
    for name, q, has in (("bare LIMIT/OFFSET returns no row", SQL_BARE_OFFSET, "got []"),
                         ("ignores DISTINCT", SQL_NOT_DISTINCT, "want [[None]]"),
                         ("falls back to the top salary", SQL_COALESCE_TOP, "want [[None]]"),
                         ("NULL-safe, but skips a row instead of a distinct value", SQL_SKIPS_ROW_NOT_VALUE, "got [[300]]")):
        expect_fail(tid, name, sql(q), has)
        old_passes(tid, name, sql(q))
    mc = T[tid].get("more_cases", [])
    check(sum(1 for c in mc if c["expected"] == [[None]]) >= 3 and any(c["expected"] == [[200]] for c in mc),
          "%s  more_cases: three NULL cases (one salary, empty, all equal) and one with the top salary repeated" % tid)

    # --- t07: real behaviour instead of a tautology
    tid = "t07_rate_limiter"
    check("in (False, True)  #" not in T[tid]["asserts"] and "time.sleep" not in T[tid]["asserts"],
          "%s  the tautology is gone, and no verdict depends on how long a sleep() really takes" % tid)
    for name, code in (("exact float bucket", RL_EXACT), ("integer bucket (whole tokens)", RL_WHOLE_TOKENS)):
        expect_pass(tid, name, py(code))
    for name, code, has in (("clock never advances: the bucket refills to capacity on every call", RL_STALE_CLOCK, "granted"),
                            ("no refill at all", RL_NO_REFILL, "granted only"),
                            ("fraction of a token lost on every call: never refills while polled", RL_FRACTION_LOST, "granted only"),
                            ("elapsed time counted twice after a refusal", RL_DOUBLE_COUNT, "granted"),
                            ("no ceiling: idle time is banked beyond capacity", RL_NO_CEILING, "capacity 3"),
                            ("allow(tokens) ignores its argument", RL_IGNORES_TOKENS, "allow(3)")):
        expect_fail(tid, name, py(code), has)
        old_passes(tid, name, py(code))

    # --- t10: any per-second scheduling, either hour getter
    tid = "t10_html_clock"
    # No CSS requirement (2026-12-06): the prompt says where CSS must live ("All CSS and JS must be inline
    # in the one file"), not that there must be any. Until then a group demanded '<style' or 'style=' and
    # failed an unstyled working clock (one stored answer, nl2sh-1.5b).
    relaxed = (("self-rescheduling setTimeout", HTML_SETTIMEOUT_LOOP), ("requestAnimationFrame loop", HTML_RAF_LOOP),
               ("getUTCHours", HTML_UTC), ("CSS in style= attributes", HTML_STYLE_ATTRIBUTES),
               ("a working clock with no CSS at all", HTML_NO_CSS),
               ("no CSS, no code fence, one line (the stored nl2sh-1.5b answer)", HTML_BARE_NO_CSS))
    for name, html in (("setInterval + getHours", HTML_SETINTERVAL),) + relaxed:
        expect_pass(tid, name, html)
    # the relaxation must not let a page through that lacks one of the required parts
    for name, html, has in (("no timer at all", HTML_STATIC, "setinterval"), ("a timer but no time source", HTML_NO_TIME_SOURCE, "gethours"),
                            ("toLocaleTimeString (format is the browser locale's: '1:05:09 PM' under en-US)", HTML_LOCALE_STRING, "gethours"),
                            ("toLocaleTimeString with 2-digit options ('01 : 05 : 09 PM' under en-US)", HTML_LOCALE_STRING_OPTIONS, "gethours"),
                            ("styled, but no script at all", "```html\n<html><head><style>#clock{color:red}</style></head>"
                             "<body><div id=\"clock\">12:00:00</div></body></html>\n```", "<script")):
        expect_fail(tid, name, html, has)
    groups = T[tid].get("must_contain_any") or []
    flat = [s for g in groups for s in g] + list(T[tid].get("must_contain") or [])
    check(len(groups) == 2 and not any("style" in s for s in flat),
          "%s  two alternative groups (scheduler, time source) and nothing that demands CSS" % tid)
    check(not any(s in flat for s in ("tolocaletimestring", "totimestring", "toisostring", "datetimeformat")),
          "%s  no locale-dependent string shortcut is accepted as the time source" % tid)
    if SHOW_OLD:
        for name, html in relaxed:
            check(not grade(tid, html, OLD)[0], "%s  (the pre-audit definition failed this correct clock: %s)" % (tid, name))

    # --- t12: truncation toward zero with a negative intermediate
    tid = "t12_expr_eval"
    for name, code in (("sign-aware integer division", EVAL_TRUNC), ("int(a / b)", EVAL_INT_OF_TRUE_DIV)):
        expect_pass(tid, name, py(code))
    for name, code in (("floor division a // b", EVAL_FLOOR), ("sign fixed for a negative numerator only", EVAL_SIGN_OF_NUMERATOR_ONLY)):
        expect_fail(tid, name, py(code))
        old_passes(tid, name, py(code))

    # --- t29: parallel edges
    tid = "t29_max_flow"
    for name, code in (("capacity matrix, capacities added", FLOW_SUM), ("edge list, one arc per edge", FLOW_EDGE_LIST)):
        expect_pass(tid, name, py(code))
    expect_fail(tid, "a parallel edge overwrites the capacity", py(FLOW_OVERWRITE))
    old_passes(tid, "a parallel edge overwrites the capacity", py(FLOW_OVERWRITE))

    # --- long context: more than the one visible input
    for tid, (fn, right, fitted, shown) in LONG_FIX.items():
        expect_pass(tid, "the function body from the context", py("def %s(n):\n    return %s" % (fn, right)))
        resp = py("def %s(n):\n    return %s" % (fn, fitted))
        expect_fail(tid, "a line fitted to the single visible assert (%s)" % fitted, resp, "wrong at n=")
        old_passes(tid, "a line fitted to the single visible assert", resp)
        resp = py("def %s(n):\n    return %d" % (fn, shown))
        expect_fail(tid, "a constant", resp, "wrong at n=")
        old_passes(tid, "a constant", resp)

    # --- t01 / t02 / t13: correct solutions are fast on the large input ...
    for tid, name, code in (("t01_lis", "bisect", LIS_BISECT), ("t01_lis", "Fenwick tree", LIS_FENWICK),
                            ("t02_lru", "OrderedDict", LRU_ORDEREDDICT), ("t02_lru", "hash map + linked list", LRU_LINKED_LIST),
                            ("t02_lru", "plain dict (pop and re-insert)", LRU_PLAIN_DICT),
                            ("t13_lfu_cache", "frequency buckets (OrderedDict)", LFU_BUCKETS),
                            ("t13_lfu_cache", "frequency buckets (linked lists)", LFU_LINKED_LISTS)):
        expect_cheap(tid, name, code)
    # the legitimate design nearest to the limit (review note): plain-dict buckets emptied with
    # next(iter(bucket)) - CPython walks the deleted slots of the dict, so the eviction phase is not
    # O(1) per key, yet it is a real LFU and must stay well inside the limit: under a third of it.
    # Measured on 2026-12-06 on the busy grading host: 2.7 s, 5.1-5.9 s and 8.3 s of CPU sharing the cores,
    # 7.4 s with a core to itself - one program, a threefold spread that load alone does not explain. That is
    # why the bound is a third of the limit and not "about 5 s".
    expect_cheap("t13_lfu_cache", "dict buckets with next(iter(bucket)) - the legitimate design nearest to the limit",
                 LFU_DICT_BUCKETS_ITER, bound=TIMEOUT / 3.0)
    check(inspect.signature(grader.run_python).parameters["timeout"].default == TIMEOUT,
          "the grader's limit for a python test is still %d s (the CPU bounds above and below are fractions of it)" % TIMEOUT)
    # t07 compares a limiter with time.monotonic. Up to Python 3.12 on Windows that clock moves in
    # 15.6 ms steps; a limiter that refills in whole-second steps on ANOTHER coarse clock could then
    # miss the lower bound by one step (review note). Not a defect of any stored answer - a property
    # of the interpreter the grading runs on, so it is checked here instead of being left silent.
    res = time.get_clock_info("monotonic").resolution
    check(res <= 0.001, "this interpreter's time.monotonic resolves %.4f s: fine for t07 (grade on Python 3.13+ "
                        "on Windows; with a 15.6 ms clock t07's lower bound can misfire)" % res)
    # ... wrong results on it are caught without waiting for a timeout ...
    expect_fail("t02_lru", "crashes when the newest key is read", py(LRU_CRASH_ON_NEWEST))
    old_passes("t02_lru", "crashes when the newest key is read", py(LRU_CRASH_ON_NEWEST))
    expect_fail("t13_lfu_cache", "a promoted key stays in its old bucket, so a twice-used key gets evicted",
                py(LFU_STALE_BUCKET), "used twice")
    old_passes("t13_lfu_cache", "a promoted key stays in its old bucket", py(LFU_STALE_BUCKET))
    expect_fail("t13_lfu_cache", "promotion drops the bucket's oldest key instead of the key that was used",
                py(LFU_POPS_BUCKET_HEAD), "Error")
    old_passes("t13_lfu_cache", "promotion drops the bucket's oldest key", py(LFU_POPS_BUCKET_HEAD))
    # ... and solutions that break the HARD complexity requirement cannot finish inside the grader timeout
    slow = (("t01_lis", "O(n^2) dynamic programming", LIS_QUADRATIC_DP),
            ("t01_lis", "linear scan of the tails array", LIS_TAILS_LINEAR_SCAN),
            ("t02_lru", "list.remove on every access", LRU_LIST_REMOVE),
            ("t02_lru", "scan of all keys on every eviction", LRU_MIN_SCAN),
            ("t13_lfu_cache", "copy of the bucket's keys on every eviction", LFU_KEYS_COPY),
            ("t13_lfu_cache", "scan of all keys on every eviction", LFU_MIN_SCAN),
            ("t13_lfu_cache", "list buckets: list.remove on every use", LFU_LIST_BUCKETS))
    for tid, name, code in slow:
        old_passes(tid, name, py(code))
    if FAST:
        print("  skip  --fast: %d complexity fixtures that have to burn %.0f s of CPU each" % (len(slow), CPU_PROOF))
        return
    print("  ....  %d complexity fixtures running side by side; each has to burn %.0f s of CPU without finishing "
          "(the grader allows %d s of wall clock)" % (len(slow), CPU_PROOF, TIMEOUT), flush=True)
    with cf.ThreadPoolExecutor(len(slow) + 1) as ex:
        # ... and one of them through the grader itself, so that the verdict a model would get is
        # seen end to end. The CPU measurement next to it is the evidence that the timeout is the
        # program's and not the host's.
        judged = ex.submit(grade, slow[2][0], py(slow[2][2]))
        list(ex.map(lambda j: expect_too_slow(j[0], "breaks the hard complexity requirement: " + j[1], j[2]), slow))
        ok, why = judged.result()
        check(not ok and "timeout" in str(why), "%s  FAIL expected from the grader, as a timeout: %s  [%s]"
              % (slow[2][0], slow[2][1], str(why)[:60]))


# ================================================================================================ D
def d_quick_grade():
    print("D. quick_grade.py")
    with open(os.path.join(DEFS, "quick_grade.py"), encoding="utf-8") as f:
        src = f.read()
    # Look before importing: the pre-audit quick_grade.py is a script without main() - importing it
    # would run it against sys.argv.
    if not check("def main(" in src and "score_cell" in src,
                 "quick_grade.py has a main() and scores cells through scoring.score_cell"):
        return
    if DEFS not in sys.path:
        sys.path.insert(0, DEFS)
    import quick_grade
    check("tests_all.json" not in quick_grade.TEST_FILES and quick_grade.TEST_FILES[:5] == SPLIT_FILES,
          "quick_grade grades with the split files, the same ones master_table.py uses")
    # An answer that only MENTIONS eval( in a comment: fine by forbid_calls (tests2.json), a FAIL by the
    # source-text check the hand-kept tests_all.json still carried - the drift the audit found.
    head = "def evaluate(expr):\n"
    mention = py(EVAL_TRUNC.replace(head, head + "    # no eval(...) or exec(...) here: a hand-written recursive-descent parser\n"))
    assert mention != py(EVAL_TRUNC)
    if OLD is not None:
        old_all = {t["id"]: t for t in load(BACKUP, "tests_all.json")["tests"]}
        check(not grader.grade_one(old_all["t12_expr_eval"], mention)[0] and grader.grade_one(OLD["t12_expr_eval"], mention)[0],
              "(the drift: pre-audit tests_all.json failed a t12 answer that pre-audit tests2.json passed)")

    def row(model, tid, tier, response):
        return {"model": model, "test_id": tid, "tier": tier, "response": response, "ok_http": True,
                "eval_count": 300, "tok_s": 50.0, "meta": {"num_predict": 60000 if tier.endswith("_big") else 20000}}
    a, b = "selftest/quick-a", "selftest/quick-b"
    rows = [row(a, "t06_sql_nth_salary", "new", sql(SQL_BARE_OFFSET)),        # base attempt: wrong
            row(a, "t06_sql_nth_salary", "new_big", sql(SQL_SUBQUERY)),       # larger-budget retry: right - must not count
            row(a, "t10_html_clock", "new", HTML_SETTIMEOUT_LOOP),
            row(a, "t12_expr_eval", "new", mention),
            row(b, "t06_sql_nth_salary", "new", sql(SQL_SUBQUERY))]
    tmp = tempfile.mkdtemp(prefix="selftest_tests_")
    try:
        res = os.path.join(tmp, "results.jsonl")
        with open(res, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = quick_grade.main(["selftest/quick", res])
        out = buf.getvalue()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    lines = out.splitlines()
    check(rc == 0 and sum(1 for l in lines if l.startswith("selftest/quick-")) == 2,
          "a filter that matches two models scores each one separately (it used to merge them into one score)")
    check(any(l.startswith(a + ": 2/32  (3 present)") for l in lines),
          "model a: t10 and t12 pass, t06 fails on its base attempt -> 2/32  [%s]" % (lines[0][:60] if lines else "no output"))
    check(any("FAIL t06_sql_nth_salary" in l and "not counted" in l for l in lines),
          "the passing larger-budget retry is reported but not counted (protocol v2; last-row-wins counted it)")
    check(any(l.startswith(b + ": 1/32  (1 present)") for l in lines), "model b: 1/32")
    check(not any("t12_expr_eval" in l for l in lines), "t12 is graded with forbid_calls: a comment that mentions eval( does not fail")

    # With no results file named, the corpus is read the way master_table.py reads it: every standard
    # result file, from the script's own directory. The default used to be the single file
    # "results_new.jsonl" relative to the CURRENT directory: a model whose rows are in a legacy file
    # (gemma4:12b) came back as "no rows", and so did everything when started from another directory.
    import master_table
    check(getattr(quick_grade, "RESULT_FILES", None) == master_table.RESFILES,
          "quick_grade's default result files are the ones master_table.py reads, in the same order")
    tmp = tempfile.mkdtemp(prefix="selftest_tests_")
    try:
        with open(os.path.join(tmp, "results.jsonl"), "w", encoding="utf-8") as f:          # a legacy file
            f.write(json.dumps(rows[4]) + "\n")
        with open(os.path.join(tmp, "results_new.jsonl"), "w", encoding="utf-8") as f:
            for r in rows[:4]:
                f.write(json.dumps(r) + "\n")
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc = quick_grade.main(["selftest/quick"], root=tmp)
        except TypeError:                   # the old main() took no directory and read the cwd
            rc = None
        lines = buf.getvalue().splitlines()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    check(rc == 0 and any(l.startswith(a + ": 2/32") for l in lines) and any(l.startswith(b + ": 1/32") for l in lines),
          "no results file named: rows are found in the legacy file and in results_new.jsonl alike")


def main():
    print("definitions: %s   grader: %s" % (DEFS, os.path.abspath(grader.__file__)))
    t0 = time.time()
    a_frozen_prompts()
    b_build_products()
    d_quick_grade()
    e_time_is_cpu_time()
    c_fixtures()
    print()
    if _failures:
        print("selftest_coding_tests: %d FAILURE(S) in %.0fs" % (len(_failures), time.time() - t0))
        for f in _failures:
            print("   - " + f)
        return 1
    print("selftest_coding_tests: ALL OK (%.0fs)%s" % (time.time() - t0, "  [--fast: timeout fixtures skipped]" if FAST else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
