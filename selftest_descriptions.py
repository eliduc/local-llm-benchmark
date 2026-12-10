# -*- coding: utf-8 -*-
"""Does test_descriptions.py say what the tests really check?

    python -B selftest_descriptions.py                       well under a minute; the only code that is run
                                                             is this file's own probe answers (b8b and b9: a
                                                             few dozen tiny programs through the grader's
                                                             sandbox) and, in b8b, the WTF-E oracle of
                                                             wtf_oracles/ on the first case of that task
    python -B selftest_descriptions.py --descriptions PATH   the same checks against another copy
                                                             (e.g. _backup_post_fixes_20261206\\test_descriptions.py,
                                                             where the stale entries make it fail)
    python -B selftest_descriptions.py --block-rule RULE     the same checks with grader.ANSWER_BLOCK_RULE set
                                                             to RULE. With a rule other than the shipped one
                                                             the run must FAIL (b9): the proof that the
                                                             descriptions state the rule the grader applies
    python -B selftest_descriptions.py --wtf-tests PATH      the same checks with another copy of tests_wtf.json,
                                                             e.g. one whose prompts DO print a sample: the run
                                                             must then FAIL (b8, b8b) - the descriptions say the
                                                             model is given none
    python -B selftest_descriptions.py --grader PATH         the same checks against another copy of grader.py
                                                             (it imports scoring.py from this directory), e.g.
                                                             an older one: b9 must then FAIL wherever that copy
                                                             picks another block than the descriptions say
Exits non-zero if any check fails.

In a folder that has neither tests_wtf.json nor wtf_oracles/ (a clone of the public repository: both are
third-party material and are not published) the three checks that need the file - b8, b8b, b8c - print
"SKIP ... the optional external set is not here", the five WTF entries of the descriptions are compared
with nothing, every other check runs, and the exit code is 0 when those pass. With the set in place
nothing is skipped and nothing else is different.

Why this file exists. test_descriptions.py is what the public dashboard and the PDF print about
every test: the task, the right answer and HOW AN ANSWER IS CHECKED. The audit fixes of 2026-12-05
changed many hidden checks, and the descriptions kept saying the old thing: coding t10 still listed
setinterval, gethours and style as required substrings; t01 said "7 assert"; text t04 still banned
"oled"; text t05 said "by substring"; the reasoning entries described the pre-audit search through
the whole response. Nothing noticed, because nothing compared the two.

This file compares them, three ways:

  1. NUMBERS AND LISTS the description quotes are recomputed from the test files: how many asserts,
     fixtures and cases; the required substrings and the groups of alternatives; banned terms;
     word limits; entities; expected answers; sizes of the large hidden inputs.
  2. LIMITS the shared blurbs quote (60 s, 15 s; a number of candidate blocks, where a blurb
     still quotes one) are read from grader.py.
  3. RULES the description states in words are probed: a tiny answer that the description says
     passes (or fails) is put through the real grade_one of the suite, and the verdict has to be
     the one the description promises. E.g. the t06 entry says the column alias is not checked,
     so an unaliased correct query must pass; the day a grader starts checking it, this file
     fails until the description is rewritten.

     The shared blurbs are probed the same way, and that is the part that was missing until the
     review of 2026-12-06: G_PY went on saying "up to 3 blocks are tried, any may pass" after
     grader.py had switched python tests to "the last block that defines the tested names", and
     this file stayed green because it pinned the NUMBERS 3 and 60 and not the rule. Now b9
     grades "right block, then a different wrong block" (and its mirror image, and "solution,
     then a usage-only block") for every kind of coding test and requires each blurb to state
     the outcome; b10 does the same for what counts as the delivered answer (reasoning tags,
     generations that did not finish); c9/d2 for the text and reasoning suites.

     Second audit, 2026-12-06 (finding 7). The grader now runs ONE block of an answer for every
     kind of test, and b9 probes each clause of the three blurbs that say which one - in both
     directions: the descriptions of that morning fail against the present grader (--descriptions
     with the copy in _snapshot_final_20261206), and the present descriptions fail against the
     grader's rule of that morning (--block-rule last-definition) and against the rule before it
     (--block-rule any-block). The same finding: the blurbs called every check "hidden", although
     the prompts of t09, t21-t25, LE and LL show part of the asserts. b1c counts, per test, the
     assert statements that stand in the prompt; b2 and b8 do the same for the SQL fixtures and
     the WTF samples (none of which is in a prompt).

     Review of that pass, same day. One clause of G_WTF said the prompts hold no sample, and b8
     pinned that clause - while twelve other places went on calling the non-hidden WTF cases
     "примеры из условия" (everywhere else in the descriptions "условие" IS the prompt), and the
     WTF-E entry said its one-piece-per-cell rule "is settled by the sample", a sample the model
     never sees. b8b now holds every such sentence against the prompts, the cases, the oracle and
     the judge: the label has to be defined as a label exactly when no prompt prints a sample;
     each entry has to say "модели не показан" exactly when its prompt shows none; WTF-E has to
     say that the model is given neither the rule nor the sample exactly when that is so, with
     the two sets of answers the oracle computes and the dated counts of the published table.

     Third external review, 2026-12-06 - four things the descriptions say since then, each held to
     the code both ways (the run fails with the descriptions of before against the present grader
     and test file, and with the present descriptions against the grader or the test file of
     before: --descriptions / --grader / --wtf-tests with the copies in
     _snapshot_pre_round3_20261206):
       * a4   the memory limit of a run quoted in the blurbs of executed tests is the grader's
              (JOB_PROCESS_MEMORY_BYTES), and the blurbs no longer call the child "isolated";
       * b8c  WTF task E is annulled: the blurb names the four tasks that count and the annulled
              one with the date of its record in tests_wtf.json, the entry says it in its own
              words, and the judge still grades the task;
       * b9   an outline of the solution after the solution is not graded in its place (each of
              the four placeholders the blurb lists);
       * b10  an unfinished generation counts in two cases only; a block repeated at the end of a
              text without reasoning tags, and a text the runner marked as the engine's reasoning
              field, do not count.

     Integration pass after that review, 2026-12-07 - what the text and reasoning graders do since
     the third report and the descriptions did not say yet. The text and reasoning graders always
     come from this directory, so the proof runs one way: with the descriptions of before
     (--descriptions with the copy in _snapshot_pre_round3_20261206, or any copy older than this
     pass) each of the three checks fails against the present graders:
       * c2b  text t04: a first word on the test's closed list of non-verbs fails (the classes the
              entry names and every word it quotes are the list of tests_text.json), any other
              capitalised first word passes; "may" as a modal verb is no banned term, by the
              three lists of the test definition, and the month still is;
       * d5   reasoning, all ten tests (the paragraph G_RSN_ONE): one value or label on the
              committed line; what is no second answer; labels said of somebody else; a
              self-correction; when the line below the final line is read. Every example the
              paragraph prints in «...» is in a table here with the verdict it promises;
       * d6   reasoning t05: the value is compared, so an unreduced fraction, a decimal and a
              percentage pass - and a decimal comma, a missing leading zero or a percentage
              without its sign do not.
              (Fourth review, 2026-12-08: the three texts changed with the rules. c2b - the list
              of non-verbs is what the stored answers hold plus the product nouns, a second list
              names the verbs, and the entry says what the check cannot know about a word of
              neither list; d5 - a last sentence, a value given only approximately is no answer;
              d6 - t05 takes the fraction in lowest terms only, the unreduced fraction, the
              decimal and the percentage fail. The review of that work, the same day, c2b: the
              examples of a word of neither list are invented words, a clause says what putting
              such a word on either list by hand means - probed with copies of the test that
              carry the word on one list or on the other - and "display" is on the verb list.)

     Review of the integration pass, same day. Those three checks looked for the TOPIC words of a
     clause and probed the grader, so a description turned into its opposite stayed green: of 25
     altered copies of test_descriptions.py the reviewer made, 9 passed ("... лишает ответ
     зачёта" -> "не лишает", "не считаются" -> "считаются", "проходят" -> "не проходят"). Since
     then these texts are held WORD FOR WORD (held_text):
       * the 'grading' text of every reasoning test - the common rule G_RSN in front of its
         paragraph G_RSN_ONE (d4), that paragraph (d5), and what each entry adds: the plain
         numeric tests, the label tests and t10 (d1), t05 (d6), t07 (d3);
       * the 'grading' text of text t04: its own sentences (c2b) and the common rule G_TXT
         behind them, which ends all ten text entries (c9).
     held_text() builds the text from clauses, each with its verdict words and next to the probes
     that put it through the grader, keeps the clauses whose probes hold, and requires the
     description to equal the result. A "не" put in or taken out, a word dropped, a sentence
     added, two clauses swapped - each is a failed check, and so is a clause the grader no longer
     honours. An honest rewording therefore has to be made here as well. Dated history inside
     those texts ("До 05.12.2026 ...", "замер 07.12.2026") is held as text and by what can still
     be seen today; it is not measured again. d3 looks for a version of the scoring protocol
     named in words in more spellings than "протокол v2": a version word or a number within 40
     characters of "протокол..." / "protocol" ("протокол версии 2", "версия 3 протокола", "v3.0
     протокола"); a spelling that keeps the two further apart is not seen.

What is NOT held word for word: every other 'grading' text (the coding suite, and what the other
nine text tests say in front of G_TXT) and the fields 'brief', 'full' and 'answer' of all
entries. They are held by the checks listed above - numbers, lists, limits and probed rules -
and a sentence of theirs that none of those checks looks at can still be wrong, or be turned
round, without a red test. Not pinned, and
known: "~54K tokens" of the long-context prompts (a property of the tokenizer, not of the test
file) and the dated history figures of reasoning t07 (they describe a past state of the corpus).

Probes that start a subprocess go through graded(): the grader's limits are wall clock, so on a
saturated host a three-line program can "time out". That is reported as the host being busy and
never as a disagreement between a description and its test.

The WTF entries are also checked by selftest_wtf.py (sizes of every hidden case, with the oracles'
parsers); here their case counts are compared with tests_wtf.json (b8), and what they say the
model is given - no sample, and for WTF-E not the one-piece-per-cell rule either - with the
prompts, the oracle and the judge (b8b).
"""
import ast, importlib.util, inspect, io, json, os, re, sys

BENCH = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, BENCH)


def _arg(name, default):
    return os.path.abspath(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


DESC_PATH = _arg("--descriptions", os.path.join(BENCH, "test_descriptions.py"))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TD = _load("descriptions_under_test", DESC_PATH)
if "--grader" in sys.argv:                      # another copy of the coding grader (see the module docstring)
    grader = sys.modules["grader"] = _load("grader", _arg("--grader", ""))
else:
    import grader                               # noqa: E402
import grader_text, grader_reason               # noqa: E402  these two always come from this directory
if "--block-rule" in sys.argv:                 # see the module docstring: with another rule this run must fail
    grader.ANSWER_BLOCK_RULE = sys.argv[sys.argv.index("--block-rule") + 1]


def _tests(name):
    with io.open(os.path.join(BENCH, name), encoding="utf-8") as f:
        d = json.load(f)
    return d["tests"] if isinstance(d, dict) else d


SPLIT = ["tests.json", "tests2.json", "tests3.json", "tests4.json", "tests5.json"]
STD = [t for name in SPLIT + ["tests_longctx.json"] for t in _tests(name)]       # the 32 standard coding tests
WTF_PATH = _arg("--wtf-tests", os.path.join(BENCH, "tests_wtf.json"))      # os.path.join keeps an absolute path as it is
# The WTF set - tests_wtf.json and the folder wtf_oracles/ - is third-party material and is not in the
# public repository (README.md). A folder that has neither of the two is a clone: there the checks that
# need the file are skipped by name (WTF_CHECKS, main()) and the WTF entries of the descriptions are left
# out of the comparisons of the other checks. A folder that has one of the two and not the other is
# broken, and a path given with --wtf-tests is always read: in both cases a missing file is an error, as
# before.
WTF_ABSENT = ("--wtf-tests" not in sys.argv and not os.path.isfile(WTF_PATH)
              and not os.path.isdir(os.path.join(BENCH, "wtf_oracles")))
WTF = [] if WTF_ABSENT else _tests(WTF_PATH)
WTF_CHECKS = ("b8_wtf_case_counts", "b8b_wtf_examples_and_what_the_model_is_given", "b8c_annulled_wtf_tasks")
WTF_ENTRIES_LEFT_OUT = [tid for tid in TD.CODING if tid.startswith("wtf_")] if WTF_ABSENT else []
for _tid in WTF_ENTRIES_LEFT_OUT:
    del TD.CODING[_tid]
CODE = {t["id"]: t for t in STD + WTF}
TEXT = {t["id"]: t for t in _tests("tests_text.json")}
REASON = {t["id"]: t for t in _tests("tests_reason3.json")}                      # the suite the report shows
BLURB = {"python": "G_PY", "sqlite": "G_SQL", "structural": "G_STR", "project": "G_PROJ", "stdio": "G_WTF"}


def check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def const(name):
    """A blurb constant of the description file ('' when the file has none of that name)."""
    v = getattr(TD, name, "")
    return v if isinstance(v, str) else ""


def digits(text):
    """'240 000' / '240 000' -> '240000', so numbers can be compared as written in the tests."""
    return re.sub(r"(?<=\d)[   ](?=\d{3}(?!\d))", "", text)


def own(tid, e):
    """The per-test part of a coding 'grading': the text after the shared blurb."""
    blurb = const(BLURB[CODE[tid]["verify_type"]])
    return e["grading"][len(blurb):] if blurb and e["grading"].startswith(blurb) else e["grading"]


def n_asserts(code):
    return sum(isinstance(n, ast.Assert) for n in ast.walk(ast.parse(code)))


def default_of(fn, name):
    return inspect.signature(fn).parameters[name].default


class HostBusy(AssertionError):
    """The measurement could not be made on this host right now - not a verdict about anything."""


def graded(test, response, row=None):
    """grader.grade_one(...)[0:2] for a probe that makes the grader start a subprocess. Every probe
    of this file is a few lines of Python that end at once, so a 'timeout' reason can only mean
    that the host is saturated (the grader's limits are wall clock)."""
    ok, why = grader.grade_one(test, response, row) if row is not None else grader.grade_one(test, response)
    if not ok and "timeout" in str(why):
        raise HostBusy("HOST TOO BUSY - the grader's wall-clock limit expired on a trivial probe of %s (%s). Re-run "
                       "when the host is quieter; this is not a disagreement between a description and its test."
                       % (test.get("id"), why))
    return bool(ok), str(why)


def fence(code, info="python"):
    return "```%s\n%s\n```\n" % (info, code.strip("\n"))


def held_text(name, got, pieces):
    """`got` - a text of the description file - has to be EXACTLY the pieces whose probes hold, in this order.

    pieces = [(text, holds, what)]: a clause of the description TOGETHER WITH ITS VERDICT WORDS; what the
    grader (or the test file) did a moment ago on the probes of that clause; and the probes in a few words,
    for the message. A clause the grader no longer honours fails here until the description drops it, and so
    does every other change of the text - a "не" put in or taken out, a word dropped, a sentence added, two
    clauses swapped: inside such a text no wording is left that this file does not hold.

    Why so strict. Until the review of 2026-12-07 the checks of the newest sentences looked for the TOPIC
    words of a clause and probed the grader: "... проходят" could become "... не проходят", "не считаются"
    could become "считаются", and the run stayed green (9 of the reviewer's 25 altered descriptions passed).
    The price is meant: an honest rewording has to be made here as well, next to the probes that hold it."""
    want = "".join(text for text, holds, _ in pieces if holds)
    if got == want:
        return
    gone = [what for _, holds, what in pieces if not holds]
    i = next((k for k, (a, b) in enumerate(zip(got, want)) if a != b), min(len(got), len(want)))
    raise AssertionError(
        "%s is not the text the probes support. First difference at character %d - the description reads %r; the probes "
        "support %r. %s" % (name, i, got[max(0, i - 50):i + 90], want[max(0, i - 50):i + 90],
                            ("Probes that do NOT hold on the present grader / test file: " + "; ".join(gone)) if gone else
                            "Every probe holds on the present grader, so the description was reworded: a reworded clause has to "
                            "be changed in this file too, next to the probes that hold it."))


def _wrong(named):
    """The names of the probes of {name: went as the description says} that did not."""
    return ", ".join(k for k, ok in named.items() if not ok) or "none"


# rows as the runners store them: one that finished by itself, and the three ways of not finishing
# (scoring.stop_kind: "cap", "length", "aborted")
def rows_for(tier, budget):
    finished = {"tier": tier, "ok_http": True, "response": "x", "eval_count": 900, "meta": {"num_predict": budget}}
    unfinished = {"cut at the token cap": dict(finished, eval_count=budget),
                  "stopped by the engine (done_reason length)": dict(finished, done_reason="length"),
                  "aborted by the engine": {"tier": tier, "ok_http": True, "response": "x"}}
    return finished, unfinished


# ================================================================================ A. structure
def a1_structure_the_report_builders_rely_on():
    d = TD.DESCRIPTIONS
    check(set(d) == {"coding", "text", "reason"}, "DESCRIPTIONS keys: %s" % sorted(d))
    check(d["coding"] is TD.CODING and d["text"] is TD.TEXT and d["reason"] is TD.REASON, "suite dicts")
    for suite, entries in d.items():
        for tid, e in entries.items():
            check(set(e) == {"title", "brief", "full", "answer", "grading"}, "%s/%s: fields %s" % (suite, tid, sorted(e)))
            check(all(isinstance(v, str) and v.strip() for v in e.values()), "%s/%s: empty field" % (suite, tid))


def a2_one_entry_per_test_in_file_order():
    check(list(TD.CODING) == list(CODE), "coding ids differ from tests.json..tests5.json + tests_longctx.json + tests_wtf.json: "
          "%s" % sorted(set(TD.CODING) ^ set(CODE)))
    check(list(TD.TEXT) == list(TEXT), "text ids differ from tests_text.json: %s" % sorted(set(TD.TEXT) ^ set(TEXT)))
    check(list(TD.REASON) == list(REASON), "reasoning ids differ from tests_reason3.json: %s" % sorted(set(TD.REASON) ^ set(REASON)))


def a3_every_coding_entry_uses_the_blurb_of_its_verify_type():
    for tid, e in TD.CODING.items():
        name = BLURB[CODE[tid]["verify_type"]]
        check(const(name) and e["grading"].startswith(const(name)),
              "%s is a %s test but its grading does not start with %s" % (tid, CODE[tid]["verify_type"], name))


def a4_limits_quoted_in_the_blurbs_are_the_graders():
    """60 s and 15 s are grader.py's numbers, not the description's (and so is a number of candidate
    blocks, should a blurb quote one again)."""
    def quoted(text, pattern, what):
        m = re.search(pattern, text)
        check(m, "the blurb does not state %s" % what)
        return int(m.group(1))
    py_limit = default_of(grader.run_python, "timeout")
    check(quoted(const("G_PY"), r"лимит (\d+) с", "the time limit of a python test") == py_limit,
          "G_PY quotes another limit than grader.run_python's %s s" % py_limit)
    check(quoted(const("G_PROJ"), r"лимит (\d+) с", "the time limit of a project test") == default_of(grader.run_project, "timeout"),
          "G_PROJ quotes another limit than grader.run_project's")
    check(quoted(const("G_WTF"), r"лимит (\d+) с на каждый кейс", "the time limit per WTF case") == default_of(grader.run_stdio, "timeout"),
          "G_WTF quotes another limit than grader.run_stdio's")
    # WHETHER several blocks of an answer are tried, and which one is graded, is a rule and not a number:
    # b9 decides it by putting answers through the grader. Here only: wherever a blurb does quote a number
    # of candidate blocks, it is the grader's.
    for name in ("G_PY", "G_SQL", "G_WTF"):
        for n in re.findall(r"до (\d+) блоков", const(name)):
            check(int(n) == grader.MAX_CODE_CANDIDATES,
                  "%s quotes %s candidate blocks, grader.MAX_CODE_CANDIDATES is %s" % (name, n, grader.MAX_CODE_CANDIDATES))
    # The memory one process of a run may commit (third external review, error 8): the number the three
    # blurbs of executed tests quote is grader.JOB_PROCESS_MEMORY_BYTES, and a grader without that limit
    # (an older copy given with --grader) must not be described as having one.
    limit = getattr(grader, "JOB_PROCESS_MEMORY_BYTES", None)
    for name in ("G_PY", "G_PROJ", "G_WTF"):
        m = re.search(r"(\d+) ГБ памяти на процесс", const(name))
        if limit:
            check(m, "%s does not state the memory limit of a run (grader.JOB_PROCESS_MEMORY_BYTES = %d)" % (name, limit))
            check(int(m.group(1)) * 1024 ** 3 == limit, "%s quotes %s GB per process, the grader's limit is %d bytes" % (name, m.group(1), limit))
        else:
            check(not m, "%s quotes a memory limit of %s GB per process; this grader sets none" % (name, m.group(1) if m else ""))
    for name in ("G_PY", "G_PROJ"):
        check("изолированн" not in const(name), "%s calls the child process isolated; it is a process of its own under limits, "
              "not an isolation (SECURITY.md)" % name)
    check("рассуждения модели не учитываются" in const("G_PY"), "G_PY does not say that reasoning is not graded")
    check("КАЖДОМ" in const("G_SQL") and "имена столбцов не сравниваются" in const("G_SQL"),
          "G_SQL must say: every fixture, rows only (column names are not compared)")
    check("НЕ исполняется" in const("G_STR") and "группы альтернатив" in const("G_STR"),
          "G_STR must say: substrings only, the page is not executed, groups of alternatives")


def a5_generated_test_files_are_what_their_generators_write():
    """The descriptions are compared with tests_text.json and the split coding files. Those in turn
    have generators (build_tests_text.py) or generated copies (tests_all.json, read by the runners):
    if a generator and its file disagree, 'the test' is two different things."""
    import contextlib, shutil, subprocess, tempfile
    tmp = tempfile.mkdtemp(prefix="selftest_desc_")
    try:
        shutil.copyfile(os.path.join(BENCH, "build_tests_text.py"), os.path.join(tmp, "build_tests_text.py"))
        try:        # the generator needs well under a second of CPU; the wall-clock guard is only there to end a hang
            p = subprocess.run([sys.executable, "-B", "build_tests_text.py"], cwd=tmp, capture_output=True, text=True, timeout=900)
        except subprocess.TimeoutExpired:
            raise HostBusy("HOST TOO BUSY - build_tests_text.py did not end within 900 s of wall clock. Re-run when the "
                           "host is quieter; this says nothing about tests_text.json.")
        check(p.returncode == 0, "build_tests_text.py fails: %s" % (p.stderr.strip().splitlines() or ["?"])[-1])
        with open(os.path.join(tmp, "tests_text.json"), "rb") as f, open(os.path.join(BENCH, "tests_text.json"), "rb") as g:
            made, stored = f.read(), g.read()
        if os.linesep != "\r\n":
            # The generator writes the line ends of the machine it runs on, and the stored file was written on
            # Windows. On Windows the two are compared byte for byte, as before. On another system (a Linux
            # runner) the line ends of the stored file are made those of that system first.
            stored = stored.replace(b"\r\n", os.linesep.encode("ascii"))
        check(made == stored, "tests_text.json is not what build_tests_text.py writes - edit the generator, then regenerate")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    import gen_tests_all
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = gen_tests_all.main(["--check"])
    check(rc == 0, "tests_all.json is not what gen_tests_all.py writes from the split files: %s" % buf.getvalue().strip()[:200])
    import gen_longctx
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = gen_longctx.main(argv=("--check",))        # compares only; nothing is written
    check(rc == 0, "tests_longctx.json is not what gen_longctx.py writes: %s" % buf.getvalue().strip()[:200])


# ================================================================================ B. coding
def b1_number_of_asserts():
    """'(N assert' in the description = assert statements in the test (a loop body counts once)."""
    for t in STD:
        if t["verify_type"] not in ("python", "project"):
            continue
        tid = t["id"]
        m = re.match(r" \((\d+) assert", own(tid, TD.CODING[tid]))
        check(m, "%s: the description does not state how many asserts are run ('... (N assert ...')" % tid)
        have = n_asserts(t.get("asserts") or t["test_code"])
        check(int(m.group(1)) == have, "%s: the description says %s assert, the test has %d" % (tid, m.group(1), have))


def squeeze(text):
    return re.sub(r"\s+", "", text)


def shown_asserts(t):
    """(shown, total): how many of the test's assert statements stand in its PROMPT (white space aside;
    t09 shows them as comment lines), and how many it has."""
    code = t.get("asserts") or t["test_code"]
    prompt = squeeze(t["prompt"])
    stmts = [ast.get_source_segment(code, n) for n in ast.walk(ast.parse(code)) if isinstance(n, ast.Assert)]
    return sum(1 for st in stmts if squeeze(st) in prompt), len(stmts)


def b1c_which_checks_the_prompt_shows():
    """Second audit 2026-12-06, finding 7: the descriptions called the checks of every coding test
    "hidden asserts", although the prompts of t09, t21-t25, LE and LL show part of them as "the failing
    test". What a prompt shows is counted here, in the prompt; the description has to state that count
    for every test that shows any, and must not claim a shown assert for a test that shows none."""
    py, proj = const("G_PY"), const("G_PROJ")
    check("скрытым набором" not in py, "G_PY calls the asserts of every python test hidden; t09, LE and LL show part of theirs")
    check("скрытый тест" not in proj, "G_PROJ calls the project test hidden; every project prompt shows part of it")
    counts = {t["id"]: shown_asserts(t) for t in STD if t["verify_type"] in ("python", "project")}
    unseen = [tid for tid, (k, n) in counts.items() if k == 0 and CODE[tid]["verify_type"] == "python"]
    says_default = "в условии этих проверок нет, если ниже не сказано иное" in py
    check(says_default == bool(unseen), "G_PY %s that the asserts are not in the prompt unless an entry says otherwise; "
          "%d python tests show none of their asserts" % ("says" if says_default else "does not say", len(unseen)))
    for tid, (k, n) in counts.items():
        g = own(tid, TD.CODING[tid])
        m, h = re.search(r"(\d+) показан\w* в (?:условии|промпте)", g), re.search(r"(\d+) скрыт", g)
        if k == 0:
            check(not m, "%s: the description says %s assert(s) are shown; none of its %d asserts is in the prompt"
                  % (tid, m.group(1) if m else "?", n))
        else:
            check(m and h and (int(m.group(1)), int(h.group(1))) == (k, n - k),
                  "%s: the prompt shows %d of the %d asserts (%d are not in it); the description says %s shown, %s hidden"
                  % (tid, k, n, n - k, m.group(1) if m else "nothing about", h.group(1) if h else "nothing about"))
    projects = [tid for tid in counts if CODE[tid]["verify_type"] == "project"]
    partly = [tid for tid in projects if 0 < counts[tid][0] < counts[tid][1]]
    says_partly = "часть его проверок показана в условии как падающий тест, остальные скрыты" in proj
    check(says_partly == (partly == projects), "G_PROJ %s that part of the project test is shown and the rest hidden; that "
          "holds for %d of the %d project tests" % ("says" if says_partly else "does not say", len(partly), len(projects)))


def asserts_around_first_comment(code):
    """(before, after): assert statements above / below the first comment line of the asserts. In the tests
    strengthened by the audit that comment introduces the added part (the large input, the new cases)."""
    lines = code.splitlines()
    first = next((i + 1 for i, ln in enumerate(lines) if ln.lstrip().startswith("#")), len(lines) + 1)
    at = [n.lineno for n in ast.walk(ast.parse(code)) if isinstance(n, ast.Assert)]
    return sum(1 for ln in at if ln < first), sum(1 for ln in at if ln > first)


# test -> (how the description words the split of its asserts, the numbers that wording must hold)
BREAKDOWN = {
    "t01_lis": (r"(\d+) малых случаев, включая монотонные, и один большой вход", lambda before, after: (before,) if after == 1 else None),
    "t02_lru": (r"(\d+) на кэше ёмкости 2 и (\d+) на большом сценарии", lambda before, after: (before, after)),
    "t12_expr_eval": (r"из них (\d+) — на усечение к нулю", lambda before, after: (after,)),
    # the capacity-0 cache is one assert of its own, the last one above the comment
    "t13_lfu_cache": (r"(\d+) на кэше ёмкости 2, один на кэше ёмкости 0 и (\d+) на большом сценарии", lambda before, after: (before - 1, after)),
    "t29_max_flow": (r"(\d+) базовые сети и (\d+) сети с кратными рёбрами", lambda before, after: (before, after)),
}


def b1b_breakdown_of_the_asserts():
    """'9 assert: 5 on the small cache and 4 on the large scenario' - the parts, not only the total (a
    description that said '6 and 3' used to pass). Loop sizes quoted in words are the loops of the test."""
    for tid, (pattern, want) in BREAKDOWN.items():
        g = own(tid, TD.CODING[tid])
        m = re.search(pattern, g)
        check(m, "%s: the description no longer says how its asserts split (expected wording: %s)" % (tid, pattern))
        before, after = asserts_around_first_comment(CODE[tid]["asserts"])
        check(tuple(int(x) for x in m.groups()) == want(before, after),
              "%s: the description splits the asserts as %s, the test has %d above and %d below its first comment"
              % (tid, "+".join(m.groups()), before, after))
    code = CODE["t14_median_sorted"]["asserts"].replace(" ", "")
    m = re.search(r"в цикле из (\d+) случайных", own("t14_median_sorted", TD.CODING["t14_median_sorted"]))
    check(m and "inrange(%s):" % m.group(1) in code, "t14: the description quotes a loop of %s random checks, the test's loop is another"
          % (m.group(1) if m else "?"))
    code = CODE["t04_roman"]["asserts"].replace(" ", "")
    m = re.search(r"в цикле по всем n от (\d+) до (\d+)", own("t04_roman", TD.CODING["t04_roman"]))
    check(m and "inrange(%d,%d):" % (int(m.group(1)), int(m.group(2)) + 1) in code,
          "t04: the description quotes a loop over n = %s, the test's loop is another" % ("..".join(m.groups()) if m else "?"))


def b2_number_of_sql_fixtures():
    for t in STD:
        if t["verify_type"] != "sqlite":
            continue
        tid = t["id"]
        m = re.match(r" \((\d+) наполнени", own(tid, TD.CODING[tid]))
        check(m, "%s: the description does not state how many fixtures the query runs on ('... (N наполнений ...')" % tid)
        have = 1 + len(t.get("more_cases") or [])
        check(int(m.group(1)) == have, "%s: the description says %s fixture(s), the test has %d" % (tid, m.group(1), have))
        # the expected value of every fixture that returns a number is quoted in 'answer'
        for want in [t["expected"]] + [c["expected"] for c in t.get("more_cases") or []]:
            if len(want) == 1 and len(want[0]) == 1:
                shown = "NULL" if want[0][0] is None else str(want[0][0])
                check(shown in TD.CODING[tid]["answer"], "%s: expected result %s is not in 'answer'" % (tid, shown))
    # is any fixture part of what the model is given? (G_SQL says none is)
    in_prompt = [t["id"] for t in STD if t["verify_type"] == "sqlite"
                 and ("INSERT" in t["prompt"].upper() or any(squeeze(f) in squeeze(t["prompt"]) for f in
                                                              [t["setup"]] + [c["setup"] for c in t.get("more_cases") or []]))]
    says_none = "в условии задачи наполнений нет" in const("G_SQL")
    check(says_none == (not in_prompt), "G_SQL %s that no fixture is in the prompt; prompts that hold table data: %s"
          % ("says" if says_none else "does not say", in_prompt or "none"))


def b3_required_substrings_and_groups():
    """Structural tests: the two lists in the description are exactly must_contain and must_contain_any -
    no required substring that the test does not require, no alternative left out."""
    for t in STD:
        if t["verify_type"] != "structural":
            continue
        tid, g = t["id"], own(t["id"], TD.CODING[t["id"]])
        m = re.search(r"Обязательные подстроки: (.*?)\. ", g)
        check(m, "%s: no 'Обязательные подстроки: «...», «...».' list in the description" % tid)
        listed = re.findall(r"«(.*?)»", m.group(1))
        # "<script" is written «script» (начало тега, вместе с угловой скобкой): the knowledge bundle
        # prints descriptions as Markdown, where a raw "<script" would open an HTML element.
        need = list(t.get("must_contain") or [])
        check(listed == [s.lstrip("<") for s in need],
              "%s: the description lists %s as required, the test requires %s" % (tid, listed, need))
        check(("угловой скобкой" in m.group(1)) == any(s.startswith("<") for s in need),
              "%s: a required substring that starts with '<' must be described as the start of a tag" % tid)
        for raw in ("<script", "<style", "<link"):
            check(raw not in " ".join(TD.CODING[tid].values()).lower(),
                  "%s: a raw '%s' in a description breaks the Markdown rendering of the knowledge bundle "
                  "(write: начало тега %s)" % (tid, raw, raw[1:]))
        groups = t.get("must_contain_any") or []
        m = re.search(r"Группы альтернатив: (.*?)\. ", g)
        check(bool(m) == bool(groups), "%s: 'Группы альтернатив:' in the description <-> must_contain_any in the test" % tid)
        if groups:
            listed = [re.findall(r"«(.*?)»", part) for part in m.group(1).split(";")]
            check(listed == [list(x) for x in groups],
                  "%s: the description lists the groups %s, the test has %s" % (tid, listed, groups))


def b4_sizes_of_large_inputs_are_the_tests():
    """Every number of four or more digits in a description (dates aside) occurs in the test itself."""
    for t in STD:
        tid, e = t["id"], TD.CODING[t["id"]]
        text = digits(re.sub(r"\d{2}\.\d{2}\.\d{4}", " ", e["answer"] + " " + own(tid, e)))
        hay = json.dumps(t, ensure_ascii=False)
        code = (t.get("asserts") or "") + "\n" + (t.get("test_code") or "")
        # "240,000 numbers" in a comment of the asserts is the same number as "240 000" here
        hay += " " + " ".join(re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", ln) for ln in code.splitlines() if ln.lstrip().startswith("#"))
        for num in re.findall(r"(?<![\d.,])\d{4,}(?![\d])", text):
            check(num in hay, "%s: the description quotes %s, which is nowhere in the test" % (tid, num))


def b5_long_context_entries():
    for tid in ("t_longctx_early", "t_longctx_late"):
        t, e = CODE[tid], TD.CODING[tid]
        text = e["brief"] + " " + e["full"] + " " + e["answer"] + " " + own(tid, e)
        n_funcs = len(re.findall(r"(?m)^def f\d+\(n\):", t["prompt"]))
        check(re.search(r"%d (?:[а-яё]+ )?функци" % n_funcs, text),
              "%s: the module has %d functions, the description says otherwise" % (tid, n_funcs))
        m = re.search(r"около (\d+) тыс\. символов", text)
        check(m and int(m.group(1)) == round(len(t["prompt"]) / 1000.0),
              "%s: the prompt is %d characters, the description says %s" % (tid, len(t["prompt"]), m.group(0) if m else "nothing"))
        shown = t["prompt"].rsplit("Failing test:", 1)[1].count("assert ")
        total = n_asserts(t["asserts"])
        check("%d показанных" % shown in text and "%d скрытых" % (total - shown) in text,
              "%s: %d shown + %d hidden asserts are not what the description says" % (tid, shown, total - shown))
        points = sorted({int(n) for n in re.findall(r"assert f\d+\((\d+)\) ==", t["asserts"])})
        hidden_points = [p for p in points if ("(%d) ==" % p) not in t["prompt"].rsplit("Failing test:", 1)[1]]
        check("n=" + ", ".join(map(str, hidden_points[:-1])) + " и %d" % hidden_points[-1] in text,
              "%s: hidden inputs %s are not named in the description" % (tid, hidden_points))
        # the fix quoted in 'answer' is the function the hidden asserts describe
        bug = re.search(r"f(\d+)", e["answer"])
        check(bug, "%s: 'answer' does not name the function to fix" % tid)
        f = bug.group(1)
        v = {int(n): int(val) for n, val in re.findall(r"assert f%s\((\d+)\) == (\d+)" % f, t["asserts"])}
        check(0 in v and 1 in v, "%s: f%s is not one of the functions the asserts check" % (tid, f))
        check("n * %d + %d" % (v[1] - v[0], v[0]) in e["answer"],
              "%s: the asserts describe f%s(n) = n * %d + %d, 'answer' says otherwise" % (tid, f, v[1] - v[0], v[0]))
        # ... and the planted bug quoted next to it is the line the prompt really contains
        m = re.search(r"\(в модуле стоит \+ (\d+)\)", e["answer"])
        body = re.search(r"(?ms)^def f%s\(n\):\n.*?^    return (n \* \d+ \+ \d+)$" % f, t["prompt"])
        check(m and body and body.group(1) == "n * %d + %s" % (v[1] - v[0], m.group(1)),
              "%s: the module's f%s returns '%s', the description says the planted constant is + %s"
              % (tid, f, body.group(1) if body else "?", m.group(1) if m else "?"))
        check(int(m.group(1)) != v[0], "%s: the 'planted' constant quoted is the correct one" % tid)


def b6_forbidden_calls():
    for t in STD:
        tid, g = t["id"], own(t["id"], TD.CODING[t["id"]])
        for name in t.get("forbid_calls") or ():
            check(name in g, "%s: forbid_calls has %s, the description does not mention it" % (tid, name))
        if t.get("forbid_calls"):
            check("комментари" in g, "%s: the description must say that a mention in a comment is not a call" % tid)
            code = "```python\ndef evaluate(expr):\n    # no eval()/exec() here\n    return 0\n```"
            check(not grader.grade_one(t, code)[1].startswith("forbidden call"),
                  "%s: the grader now fails a mere MENTION of a forbidden name - the description says it does not" % tid)


def b7_rules_stated_in_words_hold_in_the_grader():
    """Probes: no subprocess is started (sqlite runs in-process, structural is a substring test)."""
    # --- t06: is the alias `res` checked?
    t, g = CODE["t06_sql_nth_salary"], own("t06_sql_nth_salary", TD.CODING["t06_sql_nth_salary"])
    unaliased = "```sql\nSELECT (SELECT DISTINCT salary FROM Employee ORDER BY salary DESC LIMIT 1 OFFSET 1);\n```"
    aliased = unaliased.replace(");", ") AS res;")
    check(grader.grade_one(t, aliased)[0], "t06: the reference query no longer passes")
    says_unchecked = "Псевдоним столбца res" in g and "НЕ проверяется" in g
    check(says_unchecked == grader.grade_one(t, unaliased)[0],
          "t06: the description says the alias res is %schecked, but a correct query WITHOUT the alias %s"
          % ("not " if says_unchecked else "", "fails" if says_unchecked else "passes"))
    no_row = "```sql\nSELECT DISTINCT salary AS res FROM Employee ORDER BY salary DESC LIMIT 1 OFFSET 1;\n```"
    check("NULL" in TD.CODING["t06_sql_nth_salary"]["answer"] and not grader.grade_one(t, no_row)[0],
          "t06: 'one row holding NULL' - a query that returns no row must fail, and the description must say NULL")
    # --- t10: what the description says about CSS and about toLocaleTimeString
    t, e = CODE["t10_html_clock"], TD.CODING["t10_html_clock"]
    g = own("t10_html_clock", e)
    clock = ("<html><body><div id=\"clock\"></div><script>function p(n){return String(n).padStart(2,'0')}"
             "function tick(){var d=new Date();document.getElementById('clock').textContent="
             "p(d.getHours())+':'+p(d.getMinutes())+':'+p(d.getSeconds())}setInterval(tick,1000);tick()</script></body></html>")
    assert "style" not in clock
    # stated twice - in 'answer' and in 'grading' - and each statement has to be the grader's (a check
    # of the two fields joined together let a contradiction in one of them through)
    for field, text in (("answer", e["answer"]), ("grading", g)):
        says_no_css_needed = "CSS не требуется" in text
        check(says_no_css_needed == grader.grade_one(t, clock)[0],
              "t10: '%s' says CSS is %srequired, but a working clock without any CSS %s"
              % (field, "not " if says_no_css_needed else "", "fails" if says_no_css_needed else "passes"))
    locale = clock.replace("p(d.getHours())+':'+p(d.getMinutes())+':'+p(d.getSeconds())", "d.toLocaleTimeString()")
    says_rejected = "toLocaleTimeString" in g and "не считаются" in g
    check(says_rejected == (not grader.grade_one(t, locale)[0]),
          "t10: description and grader disagree on a clock that prints toLocaleTimeString()")
    check("Не проверяется" in g and "НЕ исполняется" in e["grading"], "t10: the limits of a substring test are not stated")
    # "the page is NOT executed": a page whose script cannot even be parsed passes, as long as the substrings
    # are there (second audit 2026-12-06, finding 7: t10 is checked by required substrings and groups of
    # alternatives and is never run - a description must not put it among the tests checked by asserts)
    broken = clock.replace("function tick(){", "function tick({{{")
    check(broken != clock and t["verify_type"] == "structural" and "assert" not in " ".join(e.values()).lower(),
          "t10 is a structural test: its description must not speak of asserts")
    says_not_run = "НЕ исполняется" in e["grading"] and "по подстрокам" in e["grading"] and "группы альтернатив" in e["grading"]
    check(says_not_run == grader.grade_one(t, broken)[0],
          "t10: the description %s 'checked by substrings and groups of alternatives, the page is not executed'; a page "
          "whose script is a syntax error %s" % ("says" if says_not_run else "does not say", "passes" if grader.grade_one(t, broken)[0] else "fails"))
    # what a toLocaleTimeString() clock shows depends on the browser locale: a claim about the format of
    # the stored answers must name the locale it was observed under (review note 2026-12-06)
    check("en-US" in g and "ru-RU" in g, "t10: the toLocaleTimeString sentence must name the locales (en-US: 1:05:09 PM; ru-RU: 13:05:09)")


def flat(text):
    return " ".join(str(text).split())


def wtf_shown(t):
    """The non-hidden cases of WTF task `t` whose input is printed in the task's PROMPT (white space aside)."""
    return [c for c in t["cases"] if not c.get("hidden") and flat(c["stdin"]) and flat(c["stdin"]) in flat(t["prompt"])]


def b8_wtf_case_counts():
    for t in WTF:
        tid, g = t["id"], TD.CODING[t["id"]]["grading"]
        m = re.search(r"Кейсы: (\d+) пример\w* из условия.*? \+ (\d+) скрыт", g)
        check(m, "%s: the description does not state how many cases are run" % tid)
        pub = sum(1 for c in t["cases"] if not c.get("hidden"))
        hid = sum(1 for c in t["cases"] if c.get("hidden"))
        check((int(m.group(1)), int(m.group(2))) == (pub, hid),
              "%s: the description says %s+%s cases, the file has %d+%d" % (tid, m.group(1), m.group(2), pub, hid))
        check(hid > 0, "%s: tests_wtf.json has NO hidden cases - was it overwritten by a copy without them?" % tid)
        text = " ".join(TD.CODING[tid].values())
        check("скрытых тестах финала" not in text.replace("«скрытыми тестами финала»", ""), "%s: claims the final's hidden tests" % tid)
    # "примеры из условия": are those samples part of what the model is given? Looked up in the prompts.
    seen = [t["id"] for t in WTF if wtf_shown(t)]
    says_unseen = bool(re.search(r"промпте[^.;]*нет ни одного примера ввода и вывода", const("G_WTF")))
    check(says_unseen == (not seen), "G_WTF %s that the prompt the model receives holds no sample; tasks whose prompt holds the "
          "input of a non-hidden case: %s" % ("says" if says_unseen else "does not say", seen or "none"))


# Words with which a prompt would tell the model whether two pieces may stand in one cell (WTF-E).
CELL_RULE_WORDS = re.compile(r"at most one|more than one|empty cell|unoccupied|occupied|share|same cell|stack|overlap|distinct cell", re.I)


def published_cells(tid, iso_date):
    """The cells of test `tid` in the published table data (master_cells.json of this directory), or None
    when that file is absent or was generated on another day than `iso_date`: a dated figure in a
    description is a statement about the table of that date and is compared with nothing else."""
    path = os.path.join(BENCH, "master_cells.json")
    if not os.path.isfile(path):
        return None
    with io.open(path, encoding="utf-8") as f:
        blob = json.load(f)
    if not str(blob.get("generated", "")).startswith(iso_date):
        return None
    return [m["cells"][tid] for m in blob["models"].values() if tid in m.get("cells", {})]


def b8b_wtf_examples_and_what_the_model_is_given():
    """Review 2026-12-06 (blocking). In the descriptions "условие" is the prompt - and the WTF texts called
    the non-hidden cases "примеры из условия", although no WTF prompt prints a sample; the WTF-E entry
    said its one-piece-per-cell rule is settled by that sample. A reader concluded that the model had
    been shown the sample, and with it the rule. It has been shown neither.
    Every sentence the descriptions now make about this is held against the facts, both ways - stated
    without the fact is a false statement, the fact without the statement an undisclosed limit:
      * the label is defined as a label, and "модели не показан" stands next to each count, exactly when
        the prompts print none of those cases (looked up in the prompts);
      * "the first cases, without the hidden mark" / "there were no other cases until 05.12.2026" /
        "run in order, up to the first error": the test file, the pre-audit copy, the judge;
      * WTF-E: "the prompt does not name the rule" (words looked for in the prompt); "the model does not
        see the sample"; the answers under either reading (computed by the oracle, with and without two
        pieces in one cell); "a program of the other reading fails the first case" (through the judge);
        the dated counts (the published table data of that date, when it is in this directory)."""
    problems = []

    def note(cond, msg):                    # like check(), but the run goes on: one run names EVERY stale sentence
        if not cond:
            problems.append(msg)
    blurb = const("G_WTF")
    seen = {t["id"]: bool(wtf_shown(t)) for t in WTF}
    none_seen = not any(seen.values())
    # ---- the label
    labelled = [t["id"] for t in WTF if re.search(r"пример\w* из условия", own(t["id"], TD.CODING[t["id"]]))]
    defined = ("«Примеры из условия» — историческое название, а не утверждение о промпте" in blurb
               and "так названы первые кейсы tests_wtf.json, без пометки hidden" in blurb)
    note(defined == (bool(labelled) and none_seen),
          "the WTF entries %s call their non-hidden cases 'примеры из условия'; the prompts print %s; G_WTF %s that this is a "
          "name for the first cases of tests_wtf.json and not a statement about the prompt"
          % (labelled or "do not", "none of them" if none_seen else "some: %s" % [k for k, v in seen.items() if v],
             "says" if defined else "does not say"))
    says_not_given = "В условие, которое получает модель, они НЕ входят" in blurb and "модель не видит ни этих примеров, ни скрытых кейсов" in blurb
    note(says_not_given == none_seen, "G_WTF %s that the model is given neither those cases nor the hidden ones; prompts that "
          "print a non-hidden case: %s" % ("says" if says_not_given else "does not say", [k for k, v in seen.items() if v] or "none"))
    for t in WTF:
        tid, g = t["id"], own(t["id"], TD.CODING[t["id"]])
        marked = bool(re.search(r"Кейсы: \d+ пример\w* из условия \(модели не показан\w*; ", g))
        note(marked == (not seen[tid]), "%s: the description %s 'модели не показан' next to the count of its non-hidden cases; "
              "its prompt %s" % (tid, "says" if marked else "does not say", "prints one" if seen[tid] else "prints none"))
    # ---- "the first cases, without the hidden mark"; "no other cases until 05.12.2026"
    first = all([bool(c.get("hidden")) for c in t["cases"]] == sorted(bool(c.get("hidden")) for c in t["cases"])
                and not t["cases"][0].get("hidden") for t in WTF)
    note(not defined or first, "G_WTF calls the non-hidden cases the FIRST cases of tests_wtf.json; in the file a hidden case "
          "stands before a non-hidden one, or a task has no non-hidden case")
    old_path = os.path.join(BENCH, "_backup_pre_audit_20261205", "tests_wtf.json")
    if os.path.isfile(old_path):                    # the dated half of the sentence, where the copy of that date exists
        old = {t["id"]: [(c["stdin"], c["out"]) for c in t["cases"]] for t in _tests(old_path)}
        now = {t["id"]: [(c["stdin"], c["out"]) for c in t["cases"] if not c.get("hidden")] for t in WTF}
        says_only = "до 05.12.2026 других кейсов не было" in blurb
        note(says_only == (old == now), "G_WTF %s that the non-hidden cases were the only cases until 05.12.2026; the pre-audit "
              "tests_wtf.json %s exactly those cases" % ("says" if says_only else "does not say", "holds" if old == now else "does not hold"))
    # ---- "run in order, up to the first error" - through the judge
    two = dict(STDIO_PROBE, cases=[{"stdin": "2 3\n", "out": "5"}, {"stdin": "1 1\n", "out": "2"}])
    wrong_on_both = graded(two, fence(IO_WRONG))[1]
    wrong_on_second = graded(two, fence("a, b = map(int, input().split())\nprint(5)"))[1]
    in_order = "case 0" in wrong_on_both and "case 1" not in wrong_on_both and "case 1" in wrong_on_second
    says_order = "по порядку, до первой ошибки" in blurb
    note(says_order == in_order, "G_WTF %s that the cases are run in order up to the first error; the judge reports %r for a "
          "program wrong on both cases and %r for one wrong on the second only" % ("says" if says_order else "does not say", wrong_on_both, wrong_on_second))
    # ---- WTF-E: a rule the model is not given
    tid = "wtf_e_evenrows"
    t, e = next(x for x in WTF if x["id"] == tid), TD.CODING[tid]
    g = own(tid, e)
    named = bool(CELL_RULE_WORDS.search(t["prompt"]))
    in_full = "В условии, которое получает модель, не сказано, могут ли две фишки стоять в одной клетке" in e["full"]
    in_grading = "правило «в клетке не более одной фишки» в промпте не названо" in g
    note(in_full == in_grading == (not named), "wtf_e: 'Задача' %s and 'Проверка' %s that the prompt does not say whether two pieces "
          "may share a cell; the prompt %s" % ("says" if in_full else "does not say", "says" if in_grading else "does not say",
                                               "has words about it: %r" % CELL_RULE_WORDS.findall(t["prompt"]) if named else "has no word about it"))
    in_full = "нет ни одного примера, по которому это можно было бы понять" in e["full"]
    in_grading = "Оно взято из «примера из условия», которого модель не видит" in g
    note(in_full == in_grading == (not seen[tid]), "wtf_e: 'Задача' %s and 'Проверка' %s that the model does not see the sample "
          "the rule was taken from; the prompt %s it" % ("says" if in_full else "does not say", "says" if in_grading else "does not say",
                                                         "prints" if seen[tid] else "does not print"))
    undisclosed = "задача E проверяется по правилу, которого модели не дали" in g
    note(undisclosed == (not named and not seen[tid]), "wtf_e: the description %s that the task is graded by a rule the model was "
          "not given; the prompt names the rule: %s, prints the sample: %s" % ("says" if undisclosed else "does not say", named, seen[tid]))
    # the answers under either reading, computed here by the oracle of wtf_oracles/
    oracles = os.path.join(BENCH, "wtf_oracles")
    if oracles not in sys.path:
        sys.path.insert(0, oracles)
    import wtf_e_oracle as E

    def stacking(rows):         # an odd number of pieces is impossible under either reading; without this the search takes 30 s
        return 0 if sum(r.count("O") for r in rows) % 2 else E.f_bfs_tuples(rows, True)
    sample = t["cases"][0]
    check(not sample.get("hidden"), "wtf_e: the first case is a hidden one")
    exclusive, stacked = E.solve(sample["stdin"], E.f_bfs_tuples).split(), E.solve(sample["stdin"], stacking).split()
    note(str(sample["out"]).split() == exclusive, "wtf_e: the expected output of the first case, %s, is not what the oracle gives "
          "with one piece per cell (%s)" % (str(sample["out"]).split(), exclusive))
    m = re.search(r"по этому правилу ответы примера — ([\d, ]+), а при разрешённом совмещении фишек были бы ([\d, ]+)\.", g)
    note(m, "wtf_e: the description does not quote the answers of the first case under either reading ('по этому правилу "
         "ответы примера — A, B, C, а при разрешённом совмещении фишек были бы X, Y, Z.'); the oracle gives %s and %s" % (exclusive, stacked))
    if m:
        note([x.split(", ") for x in m.groups()] == [exclusive, stacked], "wtf_e: the description quotes %s (one piece per cell) and %s "
             "(pieces may share a cell); the oracle gives %s and %s" % (m.group(1), m.group(2), exclusive, stacked))
    # "a program of the other reading fails the first case": two programs that print those answers, through the judge
    one = dict(t, cases=t["cases"][:1])

    def prints(values):
        return fence("import sys\nsys.stdin.read()\nprint(%r)" % "\n".join(values))
    check(graded(one, prints(exclusive))[0], "wtf_e: the probe program that prints the expected answers of the first case fails")
    other_fails = not graded(one, prints(stacked))[0]
    says_fails = "не проходит уже первый кейс" in g
    note(says_fails == other_fails, "wtf_e: the description %s that a program of the reading 'pieces may share a cell' fails the "
          "first case; through the judge its answers %s %s" % ("says" if says_fails else "does not say", stacked, "fail" if other_fails else "pass"))
    # the dated counts: the published table of that date
    m = re.search(r"В таблице на (\d\d)\.(\d\d)\.(\d{4}) задачу E не прошла ни одна из (\d+) моделей, которым она давалась; "
                  r"(\d+) из них на первом кейсе печатают именно ([\d, ]+) \(", g)
    note(m, "wtf_e: the description must say, with the date, how many of the models that were given the task passed it and how "
         "many print the answers of the other reading on the first case ('В таблице на ДД.ММ.ГГГГ задачу E не прошла ни одна из N "
         "моделей, которым она давалась; K из них на первом кейсе печатают именно X, Y, Z (...')")
    if m:
        note(m.group(6).split(", ") == stacked, "wtf_e: the answers quoted with the dated counts are %s; the other reading gives %s" % (m.group(6), stacked))
        cells = published_cells(tid, "%s-%s-%s" % (m.group(3), m.group(2), m.group(1)))
        if cells is None:
            print("....  b8b: no master_cells.json generated on %s.%s.%s in this directory - the dated WTF-E counts (history) were not compared"
                  % m.group(1, 2, 3))
        else:
            have = (len(cells), sum(1 for c in cells if c.get("f", 0) >= 1), sum(1 for c in cells if "(case 0): got %r" % stacked in str(c.get("why"))))
            note(have == (int(m.group(4)), 0, int(m.group(5))), "wtf_e: the description says 0 of %s models passed and %s print %s on the "
                 "first case; the published table of that date has %d cells, %d passing, %d with that output" % ((m.group(4), m.group(5), stacked) + have))
    check(not problems, "%d sentence(s) about what the model is given in the WTF tasks disagree with the prompts, the cases, the oracle "
          "or the table:  %s" % (len(problems), "  ||  ".join(problems)))


def annulled(t):
    """The annulment record of a test definition ({"date", "reason"}), or None: the field "annulled" of
    tests_wtf.json, read here the way master_table.annulment reads it for the tables."""
    a = t.get("annulled")
    return a if isinstance(a, dict) else None


def b8c_annulled_wtf_tasks():
    """Third external review 2026-12-06, question 17: WTF task E is annulled, because it is graded by a rule
    its prompt does not state (b8b holds that against the prompt). The mark is the "annulled" record of the
    test definition; the aggregation counts such a task nowhere. The descriptions have to say it wherever a
    reader meets the task - in the blurb printed under every WTF task and in the task's own entry - and must
    not say it of a task that counts. Both directions, against the test file:
      * G_WTF names the tasks that count ("четыре задачи, A–D") exactly when those are the tasks without the
        record, and names each annulled task with the date of its record;
      * an entry says "аннулирована" with that date, in 'full' and in its own part of 'grading', exactly when
        its test carries the record;
      * the judge still grades an annulled task (an answer that prints the expected output of its first case
        passes that case, another one fails it) - "по-прежнему проверяются" is a statement about the grader."""
    blurb = const("G_WTF")
    letters = {t["id"]: t["id"].split("_")[1].upper() for t in WTF}                # wtf_e_evenrows -> E
    ann = {t["id"]: annulled(t) for t in WTF if annulled(t)}
    counted = [letters[t["id"]] for t in WTF if t["id"] not in ann]
    problems = []

    def note(cond, msg):
        if not cond:
            problems.append(msg)
    words = {1: "одна задача", 2: "две задачи", 3: "три задачи", 4: "четыре задачи", 5: "пять задач"}
    m = re.search(r"В счёт WTF идут (\S+ задач\w*), ([A-E])–([A-E])", blurb)
    if ann:
        note(m, "G_WTF does not say which WTF tasks count ('В счёт WTF идут ... задачи, X–Y'); in tests_wtf.json %s count and %s "
             "are annulled" % (counted, sorted(letters[k] for k in ann)))
        if m:
            span = [chr(c) for c in range(ord(m.group(2)), ord(m.group(3)) + 1)]
            note(span == counted and m.group(1) == words.get(len(counted)),
                 "G_WTF says %r, tasks %s; the tasks without an annulment record are %s" % (m.group(1), span, counted))
    else:
        note(not m and "аннулирован" not in blurb, "G_WTF speaks of counted and annulled WTF tasks; no task of tests_wtf.json is annulled")
    for t in WTF:
        tid, e = t["id"], TD.CODING[t["id"]]
        a = ann.get(tid)
        own_text = e["full"] + " " + own(tid, e)
        says_own = bool(re.search(r"задача(?: %s)? аннулирована" % letters[tid], own_text))
        note(says_own == bool(a), "%s: its entry %s that the task is annulled; its definition in tests_wtf.json %s"
             % (tid, "says" if says_own else "does not say", "carries an annulment record" if a else "carries no annulment record"))
        in_blurb = bool(re.search(r"задача %s аннулирована" % letters[tid], blurb))
        note(in_blurb == bool(a), "G_WTF %s task %s as annulled; tests_wtf.json %s"
             % ("names" if in_blurb else "does not name", letters[tid], "annuls it" if a else "does not"))
        if a:
            y, mth, d = str(a.get("date", "")).split("-") if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(a.get("date", ""))) else ("", "", "")
            date = "%s.%s.%s" % (d, mth, y)
            note(y and ("аннулирована " + date) in blurb, "G_WTF does not give the date of the annulment of task %s as the test file "
                 "records it (%r)" % (letters[tid], a.get("date")))
            note(y and ("аннулирована " + date) in e["full"] and ("аннулирована " + date) in own(tid, e),
                 "%s: 'Задача' and 'Проверка' must both say 'аннулирована %s' (the date of the record)" % (tid, date))
            note(isinstance(a.get("reason"), str) and a["reason"].strip(), "%s: the annulment record gives no reason" % tid)
            says_graded = "по-прежнему проверяются" in own(tid, e) and "по-прежнему проверяются" in blurb
            one = dict(t, cases=t["cases"][:1])
            right = fence("import sys\nsys.stdin.read()\nprint(%r)" % str(t["cases"][0]["out"]))
            graded_still = graded(one, right)[0] and not graded(one, fence("import sys\nsys.stdin.read()\nprint('none')"))[0]
            note(says_graded == graded_still, "%s: the descriptions %s that answers to the annulled task are still graded; the judge %s"
                 % (tid, "say" if says_graded else "do not say", "grades them" if graded_still else "does not tell a right answer from a wrong one"))
    check(not problems, "%d sentence(s) about annulled WTF tasks disagree with tests_wtf.json or the judge:  %s"
          % (len(problems), "  ||  ".join(problems)))


# ---- probe answers for b9 / b10: written for this file (trusted fixtures of a few lines each) ----
MERGE_GOOD = ("def merge_intervals(intervals):\n"
              "    out = []\n"
              "    for s, e in sorted(intervals):\n"
              "        if out and s <= out[-1][1]:\n"
              "            out[-1][1] = max(out[-1][1], e)\n"
              "        else:\n"
              "            out.append([s, e])\n"
              "    return out")
MERGE_BAD = MERGE_GOOD.replace("max(out[-1][1], e)", "e")           # the very bug t09 asks to fix
MERGE_USE = "print(merge_intervals([[1, 4], [2, 3]]))"             # uses the solution, defines nothing
# the same two versions bound in a way no parser sees as a definition: no block "defines merge_intervals"
MERGE_GOOD_UNSEEN = MERGE_GOOD.replace("def merge_intervals(", "def _impl(") + "\nglobals()['merge_intervals'] = _impl"
MERGE_BAD_UNSEEN = "globals()['merge_intervals'] = lambda intervals: intervals"
SQL_GOOD = "SELECT (SELECT DISTINCT salary FROM Employee ORDER BY salary DESC LIMIT 1 OFFSET 1) AS res;"
SQL_WRONG = "SELECT MAX(salary) AS res FROM Employee;"
ANY_BLOCK = "зачёт по любому из них"                               # how a blurb words "any candidate block may pass"
ONE_BLOCK = "ОДИН — ПОСЛЕДНИЙ блок"                                # ... and "one block is run: the last one that ..."
LAST_RESORT = "берётся последний %s-блок ответа, а без такого — последний блок кода"
# a two-line stdio task of this file: the WTF cases themselves take minutes
STDIO_PROBE = {"id": "wtf_selftest_probe", "title": "probe", "category": "probe", "lang": "python", "verify_type": "stdio",
               "prompt": "", "cases": [{"stdin": "2 3\n", "out": "5"}]}
IO_RIGHT = "a, b = map(int, input().split())\nprint(a + b)"
IO_WRONG = "a, b = map(int, input().split())\nprint(a - b)"         # a complete program too, and wrong


DISAGREE = []          # what says() found, reported together at the end of b9


def says(blurb, clause, holds, what):
    """A clause of a blurb and the behaviour it describes have to come together: the clause without the
    behaviour is a false statement, the behaviour without the clause an undocumented rule. A mismatch is
    noted, not raised, so that one run of b9 names EVERY clause that disagrees with the grader."""
    stated = clause in blurb
    if stated != bool(holds):
        DISAGREE.append("%s «%s», but the grader %s: %s" % ("the description states" if stated else "the description does NOT state",
                                                            clause, "does that" if holds else "does not do that", what))


def b9_which_block_of_an_answer_is_graded():
    """The blurbs state WHICH block of an answer with several blocks is graded, and that is a rule of
    grader.py, not a number in it (the check that was missing until the review of 2026-12-06). For every
    kind of coding test an answer holding a right and a different wrong version is graded, in both
    orders, together with the shapes each clause of the blurb is about (a block that only uses the
    solution, the schema after a query, an example input after a program, the failing test quoted after
    a fix, an answer in which no block is recognisable). Every clause has to be stated if and only if
    the grader behaves that way (says() above) - so this check fails when the grader's rule changes
    under an unchanged description AND when a description claims a rule the grader does not apply.
    Three rules have existed (grader.ANSWER_BLOCK_RULE); for each there is exactly one wording that
    passes."""
    py, sql, wtf, proj = const("G_PY"), const("G_SQL"), const("G_WTF"), const("G_PROJ")
    required = getattr(grader, "required_names", lambda test: ())
    candidates = getattr(grader, "answer_candidates", None)
    del DISAGREE[:]

    def note(cond, msg):                    # like check(), but the run goes on: every disagreement is reported
        if not cond:
            DISAGREE.append(msg)
    n = grader.MAX_CODE_CANDIDATES

    def cands(test, text):                  # the blocks the grader would run, or None with a grader that cannot say
        try:
            return list(candidates(test, text)[0]) if candidates else None
        except Exception:
            return None

    # ------------------------------------------------------------ python, a test with a name of its own
    t = CODE["t09_fix_failing_test"]
    good, bad = fence(MERGE_GOOD), fence(MERGE_BAD)
    check(graded(t, good)[0] and not graded(t, bad)[0], "t09: the probe solutions are broken (the right one fails or the wrong one passes)")
    right_then_wrong = graded(t, good + "Or, more simply:\n" + bad)[0]
    note(graded(t, bad + "Corrected:\n" + good)[0], "t09: 'a wrong version, then the right one' FAILS - no rule the descriptions ever stated says that")
    note(graded(t, good + "Example:\n" + fence(MERGE_USE))[0], "t09: a solution followed by a block that only USES it fails - no description says that")
    says(py, "ПОСЛЕДНИЙ блок, в котором определены все имена", not right_then_wrong,
         "t09, a right block followed by a DIFFERENT wrong block %s" % ("passes" if right_then_wrong else "fails"))
    if not right_then_wrong:
        note("лишь используют решение" in py and "не считаются" in py,
              "G_PY states the last-definition rule without saying that blocks which only use the solution are not "
              "versions of it - a reader would take the rule for 'the last block'")
    # ... an OUTLINE of the solution after the solution (third external review, question 3): each of the four
    # placeholders the blurb lists, behind a right and behind a wrong version
    stubs = {"«...»": "def merge_intervals(intervals): ...",
             "pass": "def merge_intervals(intervals):\n    pass",
             "строка документации": 'def merge_intervals(intervals):\n    """Merge overlapping intervals; return them sorted by start."""',
             "raise NotImplementedError": "def merge_intervals(intervals):\n    raise NotImplementedError"}
    kept = {word: graded(t, good + "Its interface:\n" + fence(stub))[0] and not graded(t, bad + "Its interface:\n" + fence(stub))[0]
            for word, stub in stubs.items()}
    says(py, "блок-заготовка, где вместо тела каждой такой функции стоит «...», pass, строка документации или raise NotImplementedError",
         all(kept.values()), "t09, a version of the solution followed by an outline of it: the version above the outline is graded "
                             "(right one passes, wrong one fails) - %s" % ", ".join("%s: %s" % kv for kv in kept.items()))
    note(all(kept.values()) or not any(kept.values()), "t09: the grader skips some placeholders after a solution and not others (%s); "
         "G_PY cannot state that in one clause" % kept)
    # the clause says "каждой": a block that implements the function is the last version whatever else it outlines
    helper_stub = fence(MERGE_BAD + "\n\ndef helper(x): ...")
    note(not graded(t, good + "Or:\n" + helper_stub)[0], "t09: a later WRONG version that also outlines a helper is passed over as an outline")
    # ... no block defines the name: the last resort
    unseen_rw = graded(t, fence(MERGE_GOOD_UNSEEN) + fence(MERGE_BAD_UNSEEN))[0]             # right first, wrong last
    note(graded(t, fence(MERGE_BAD_UNSEEN) + fence(MERGE_GOOD_UNSEEN))[0],
          "t09: 'wrong, then right' fails when no block defines the name - no description says that")
    # a python block, then an untagged one. "python-блок" is a block under any tag that names Python (review 2026-12-06:
    # the last resort knew the exact tag `python` only, the rest of the rule also py and python3)
    tagged_first = all(graded(t, fence(MERGE_GOOD_UNSEEN, tag) + "Output:\n" + fence("[[1, 4]]", ""))[0] for tag in ("python", "py", "python3"))
    untagged_last = not graded(t, fence(MERGE_GOOD_UNSEEN, "") + fence(MERGE_BAD_UNSEEN, ""))[0]   # no python block at all: the last block
    says(py, "если подходящего блока нет, " + LAST_RESORT % "python", not unseen_rw and tagged_first and untagged_last,
         "t09, no block defines the name: right-then-wrong %s; python block then untagged block %s; two untagged blocks, "
         "right then wrong, %s" % ("passes" if unseen_rw else "fails", "passes" if tagged_first else "fails",
                                   "fails" if untagged_last else "passes"))
    # ------------------------------------------------------------ python, LE / LL: no name of their own
    nameless = [tid for tid, x in CODE.items() if x["verify_type"] == "python" and not required(x)]
    le, e = CODE["t_longctx_early"], TD.CODING["t_longctx_early"]
    m = re.search(r"исправленная (f\d+): return (n \* \d+ \+ \d+)", e["answer"])
    check(m, "LE: 'answer' does not quote the fix as 'исправленная fN: return n * A + B'")
    fix = "def %s(n):\n    return %s" % m.groups()
    wrong = fix + " + 1"
    check(graded(le, fence(fix))[0] and not graded(le, fence(wrong))[0],
          "LE: the fix quoted in 'answer' does not pass, or a wrong constant does")
    le_rw = graded(le, fence(fix) + "Or:\n" + fence(wrong))[0]
    note(graded(le, fence(wrong) + "Corrected:\n" + fence(fix))[0], "LE: 'a wrong fix, then the right one' FAILS - no description says that")
    shown = re.search(r"```python\n(.*?)```", le["prompt"].rsplit("Failing test:", 1)[1], re.S).group(1)
    note(graded(le, fence(fix) + "The test now passes:\n" + fence(shown))[0],
          "LE: the fix followed by the failing test quoted back fails - no description says that")
    says(py, "в задачах LE и LL, где проверки вызывают функции самого модуля из условия, — последний блок, в котором "
             "определена хотя бы одна из этих функций", not le_rw,
         "LE, the right fix followed by a different wrong one %s" % ("passes" if le_rw else "fails"))
    # "the last block that defines one of the functions the checks call" finds the fix only if the fix IS in such a
    # function: true while no function of the module calls another one (then the bug the asserts see sits in a
    # function they call). selftest_coding.py h10 shows what the rule does to a module where that is not so.
    calling = [x["id"] for x in (le, CODE["t_longctx_late"])
               if any(isinstance(node, ast.Call) for node in ast.walk(ast.parse(x["preamble"])))]
    note(not calling, "%s: a function of the module the prompt ships calls another one - the fix may then be in a function the "
         "checks do not call, and 'the last block that defines one of the called functions' passes it over; no description "
         "says that" % calling)
    note(nameless == ["t_longctx_early", "t_longctx_late"],
          "the descriptions name LE and LL as the tests whose asserts call only what the prompt's module defines; by "
          "grader.required_names they are %s" % nameless)
    says(py, ANY_BLOCK, right_then_wrong or unseen_rw or le_rw,
         "python answers: right-then-wrong passes with a name of its own - %s, when no block defines it - %s, for LE - %s"
         % (right_then_wrong, unseen_rw, le_rw))
    says(py, ONE_BLOCK, not (right_then_wrong or unseen_rw or le_rw), "python answers: in no case does a second block get a try")

    # ------------------------------------------------------------ sqlite (in-process, nothing is executed outside sqlite)
    t = CODE["t06_sql_nth_salary"]
    q, wrong_q = fence(SQL_GOOD, "sql"), fence(SQL_WRONG, "sql")

    def sql_ok(text):
        return bool(grader.grade_one(t, text)[0])
    check(sql_ok(q) and not sql_ok(wrong_q), "t06: the probe queries are broken")
    sql_rw = sql_ok(q + "Or:\n" + wrong_q)
    note(sql_ok(wrong_q + "Corrected:\n" + q), "t06: 'a wrong query, then the right one' FAILS - no description says that")
    schema, result = fence(t["setup"].replace("; ", ";\n"), "sql"), fence("res\n---\n200", "")
    runner = fence("import sqlite3\nprint(sqlite3.connect('x.db').execute('SELECT 1').fetchall())", "python")
    note(sql_ok(q + "Schema:\n" + schema) and sql_ok(q + "Result:\n" + result) and sql_ok(q + "To run it:\n" + runner),
          "t06: a query followed by the schema, by its printed result or by a block in another language fails - no description says that")
    says(sql, "ПОСЛЕДНИЙ блок, который является запросом, то есть начинается с SELECT, WITH или VALUES", not sql_rw,
         "t06, a right query followed by a DIFFERENT wrong query %s" % ("passes" if sql_rw else "fails"))
    if not sql_rw:
        note("блоки со схемой и данными таблиц, с напечатанным результатом и блоки на другом языке версиями ответа не считаются" in sql,
              "G_SQL states the last-query rule without saying which blocks are not versions of the answer")
        for start in ("WITH", "VALUES"):        # the other two ways a query may begin, as the blurb lists them
            later = fence("WITH x(res) AS (SELECT 1) SELECT res FROM x;" if start == "WITH" else "VALUES (1);", "sql")
            note(not sql_ok(q + "Or:\n" + later), "t06: a later block that begins with %s is not graded as the answer; G_SQL says it is a query" % start)
        # "блоки на другом языке": a dialect of SQL is not another language (review 2026-12-06)
        for tag in ("sqlite", "mysql", "postgresql"):
            note(not sql_ok(q + "Final:\n" + fence(SQL_WRONG, tag)) and sql_ok(wrong_q + "Final:\n" + fence(SQL_GOOD, tag)),
                 "t06: a later query in a block tagged %s is not graded as the answer; G_SQL excludes only blocks in another LANGUAGE" % tag)

    def queries(right_at, total):       # `total` different queries, the right one at 1-based position `right_at`
        return "".join(fence(SQL_GOOD if i == right_at else "SELECT %d AS res;" % i, "sql") for i in range(1, total + 1))
    total = n + 2
    last, nth_from_end, first, beyond = (sql_ok(queries(pos, total)) for pos in (total, total - n + 1, 1, 2))
    stated = ANY_BLOCK in sql and ("до %d блоков с конца ответа и первый блок" % n) in sql
    note(stated == (last and nth_from_end and first and not beyond),
          "G_SQL %s 'up to %d blocks from the end and the first block are tried, any may pass'; of %d blocks with ONE right "
          "query the grader passes: right one last - %s, %d-th from the end - %s, first - %s, %d-th from the end - %s"
          % ("says" if stated else "does not say", n, total, last, n, nth_from_end, first, n + 1, beyond))
    says(sql, ANY_BLOCK, sql_rw, "t06, right-then-wrong %s" % ("passes" if sql_rw else "fails"))
    says(sql, ONE_BLOCK, not sql_rw, "t06, right-then-wrong %s" % ("passes" if sql_rw else "fails"))
    # no block is a query. Such a block cannot pass, so the clause is read off the block the grader would run.
    not_a_query, printed = "Query:\n" + SQL_GOOD, "res\n200"
    resort = (all(cands(t, fence(not_a_query, tag) + fence(printed, "")) == [not_a_query + "\n"] for tag in ("sql", "sqlite", "postgresql"))
              and cands(t, fence(not_a_query, "") + fence(printed, "")) == [printed + "\n"])     # "sql-блок": any tag that names SQL
    says(sql, "если запроса нет ни в одном блоке, " + LAST_RESORT % "sql", resort,
         "t06, an answer without a query block: the blocks that would be run are %r (sql block, then untagged) and %r (two "
         "untagged)" % (cands(t, fence(not_a_query, "sql") + fence(printed, "")), cands(t, fence(not_a_query, "") + fence(printed, ""))))

    # ------------------------------------------------------------ stdio (the WTF judge)
    st = STDIO_PROBE
    right, wrong_p = fence(IO_RIGHT), fence(IO_WRONG)
    check(graded(st, right)[0] and not graded(st, wrong_p)[0], "stdio: the probe programs are broken")
    stdio_rw = graded(st, right + "Or:\n" + wrong_p)[0]
    note(graded(st, wrong_p + "Fixed:\n" + right)[0], "stdio: 'a wrong program, then the right one' FAILS - no description says that")
    extras = (fence("2 3", ""), fence("5", ""), fence("total = a + b", "python"), fence("echo '2 3' | python main.py", "bash"))
    note(all(graded(st, right + "Example:\n" + x)[0] for x in extras),
          "stdio: a program followed by an example input, the expected output, a fragment or a shell block fails - no description says that")
    says(wtf, "ПОСЛЕДНИЙ блок, который является полной программой, то есть читает ввод и печатает вывод", not stdio_rw,
         "a right program followed by a DIFFERENT wrong program %s" % ("passes" if stdio_rw else "fails"))
    if not stdio_rw:
        note("блоки с примером ввода, с ожидаемым выводом, с фрагментом кода и блоки на другом языке версиями ответа не считаются" in wtf,
              "G_WTF states the last-program rule without saying which blocks are not versions of the answer")
        # "reads the input AND prints": a later python block that only prints is not a program, one that only reads neither
        note(graded(st, right + "Quick check:\n" + fence("print(0)"))[0] and graded(st, right + "Parsing:\n" + fence("a, b = map(int, input().split())"))[0],
              "stdio: a later block that only prints, or only reads, is graded as the answer; G_WTF says a program does both")
        # "блоки на другом языке": an interpreter of Python is not another language (review 2026-12-06)
        for tag in ("py", "pypy3"):
            note(not graded(st, right + "Final:\n" + fence(IO_WRONG, tag))[0] and graded(st, wrong_p + "Final:\n" + fence(IO_RIGHT, tag))[0],
                 "stdio: a later complete program in a block tagged %s is not graded as the answer; G_WTF excludes only blocks in "
                 "another LANGUAGE" % tag)
    says(wtf, ANY_BLOCK, stdio_rw, "right-then-wrong %s" % ("passes" if stdio_rw else "fails"))
    says(wtf, ONE_BLOCK, not stdio_rw, "right-then-wrong %s" % ("passes" if stdio_rw else "fails"))
    helper, sample = "def solve(a, b):\n    return a + b", "2 3"
    resort = (all(cands(st, fence(helper, tag) + fence(sample, "")) == [helper + "\n"] for tag in ("python", "py", "pypy3"))
              and cands(st, fence(helper, "") + fence(sample, "")) == [sample + "\n"])           # "python-блок": any tag that names Python
    says(wtf, "если такой программы нет ни в одном блоке, " + LAST_RESORT % "python", resort,
         "an answer without a complete program: the blocks that would be run are %r (python block, then untagged) and %r "
         "(two untagged)" % (cands(st, fence(helper) + fence(sample, "")), cands(st, fence(helper, "") + fence(sample, ""))))

    # ------------------------------------------------------------ project: blocks are files
    t = CODE["t21_pricing"]
    head = "# file: pricing.py\n"
    fixed = "def line_total(price, qty, discount_pct):\n    return price * (1 - discount_pct / 100) * qty"
    broken = t["files"]["pricing.py"]
    check(graded(t, fence(head + fixed))[0] and not graded(t, fence(head + broken))[0], "t21: the probe files are broken")
    new_then_old = graded(t, fence(head + fixed) + fence(head + broken))[0]
    old_then_new = graded(t, fence(head + broken) + fence(head + fixed))[0]
    stated = "берётся его последняя версия" in proj
    note(stated == (old_then_new and not new_then_old),
          "G_PROJ %s that the last version of a file given twice is the one used; the grader gives: fixed-then-broken %s, "
          "broken-then-fixed %s" % ("says" if stated else "does not say", new_then_old, old_then_new))
    # how a block is matched to a file. `pricing` has no def or class, so the last resort (shared names) cannot place it
    helper = "def discounted_total(price, qty, pct):\n    return price * (1 - pct / 100) * qty"
    pricing = "from helper import discounted_total as line_total"
    by_header = graded(t, fence(head + pricing) + fence("# file: helper.py\n" + helper))[0]
    by_fence = graded(t, fence(pricing, "python:pricing.py") + fence(helper, "python:helper.py"))[0]
    unnamed = graded(t, fence(pricing) + fence(helper))[0]
    by_names = graded(t, fence(fixed))[0]
    for stated, does, what in ((("'# file: путь'" in proj), by_header, "by a '# file: <path>' line"),
                               (("python:путь" in proj), by_fence, "by the path in the fence (python:<path>)"),
                               (("совпадение имён" in proj), by_names and not unnamed, "by shared def/class names when no block names its file")):
        note(stated == does, "G_PROJ %s that a block is matched to its file %s; the grader %s" % ("says" if stated else "does not say", what, "does" if does else "does not"))
    check(not DISAGREE, "%d clause(s) about WHICH BLOCK is graded disagree with the grader (grader.ANSWER_BLOCK_RULE = %r):  %s"
          % (len(DISAGREE), getattr(grader, "ANSWER_BLOCK_RULE", "(absent: any-block)"),
             "  ".join("[%d] %s" % (i + 1, d) for i, d in enumerate(DISAGREE))))


def b10_what_counts_as_the_delivered_answer():
    """G_ANS - the tail of every coding 'grading' - against grader.answer_text, through grade_one, with
    rows that finished and rows that did not. The probes are sqlite and structural answers: nothing is
    executed. (The answer is cut out before grade_one looks at the kind of test, so these two stand for
    all five.)"""
    import scoring
    tail = const("G_ANS")
    check(tail, "no G_ANS blurb: the coding descriptions do not say what 'the delivered answer' is")
    for tid, e in TD.CODING.items():
        check(e["grading"].endswith(tail), "%s: grading does not end with the definition of the delivered answer (G_ANS)" % tid)
    t = CODE["t06_sql_nth_salary"]
    right, wrong = fence(SQL_GOOD, "sql"), fence(SQL_WRONG, "sql")

    def go(response, row=None):
        return bool(grader.grade_one(t, response, row)[0] if row is not None else grader.grade_one(t, response)[0])
    check(go(right) and not go(wrong), "t06: the probe queries are broken")
    finished, unfinished = rows_for("new", 20000)
    check(scoring.stop_kind(finished) is None and sorted(scoring.stop_kind(r) for r in unfinished.values()) == ["aborted", "cap", "length"],
          "the probe rows are not what scoring.stop_kind takes for finished / cap / length / aborted any more")
    # reasoning is cut away: a draft inside it earns nothing, and a wrong draft costs nothing
    says = "Итоговый ответ — текст после рассуждений модели" in tail
    cut = (not go("<think>\nA draft:\n" + right + "</think>\n" + wrong) and go("<think>\nA draft:\n" + wrong + "</think>\n" + right)
           and go("A draft:\n" + wrong + "</think>\n" + right))            # most stored reasoning has no opening tag
    check(says == cut, "G_ANS %s that the text after the model's reasoning is what is graded; the grader %s"
          % ("says" if says else "does not say", "does that" if cut else "does not do that"))
    # a reasoning block opened and never closed, in a response the model ended itself
    opened = "<think>\nLet me think.\n" + right
    says = "открыт и не закрыт, а генерацию модель завершила сама, — текст после открывающего тега" in tail
    check(says == (go(opened) and go(opened, finished)),
          "G_ANS %s that a finished response with an unclosed reasoning block is graded on the text after the opening tag; "
          "the grader %s such an answer" % ("says" if says else "does not say", "passes" if go(opened) else "fails"))
    # generations that did not finish by themselves. Third external review, 2026-12-06 (error 1): the grader
    # accepts exactly two shapes, and G_ANS names them - and names the two it does NOT accept although a reader
    # might expect it to: a block repeated at the end of a text without reasoning tags (a pass until that day),
    # and a text the runner marked as the engine's reasoning field. Each clause is stated if and only if the
    # grader behaves that way, for each of the three ways of not finishing.
    two_cases = ("не завершилась сама (оборвана на лимите токенов или прервана движком), засчитывается только в двух случаях: "
                 "ответ стоит после закрытого блока рассуждений либо текст открывается самим ответом — блоком кода")
    no_replay = "текст без тегов рассуждений, который заканчивается повторением одного и того же блока"
    no_field = "текст, который раннер пометил как поле рассуждений движка"
    older = "засчитывается, только если ответ был выдан до обрыва"            # the wording until the third review
    check(older not in tail, "G_ANS still says only that an unfinished generation counts 'if the answer was delivered before the "
          "stop' - it does not tell a reader which shapes the grader takes for a delivered answer")
    closed_then_answer, answer_first = "<think>\nhm\n</think>\n" + right, right + "\nAnd so on, and so"
    replay = "Thinking...\n" + (right + "\n") * 6
    for how, row in unfinished.items():
        not_delivered = (not go(opened, row)                                        # stopped inside its reasoning block
                         and not go("First I should think about it.\n" + right, row))   # plain-text reasoning with a draft in it
        delivered = (go(closed_then_answer, row)                                    # the answer follows closed reasoning
                     and go(answer_first, row))                                     # the response opens with its code block
        check(not_delivered or two_cases not in tail, "a generation %s PASSES on a draft inside unfinished reasoning - G_ANS says an "
                                                      "unfinished generation counts in two cases only" % how)
        check((two_cases in tail) == (not_delivered and delivered),
              "a generation %s: G_ANS %s 'counts in two cases only: after closed reasoning, or the text opens with its code "
              "block'; the grader gives - drafts in unfinished reasoning fail: %s; an answer after closed reasoning and an "
              "answer that opens the text pass: %s" % (how, "says" if two_cases in tail else "does not say", not_delivered, delivered))
        replay_fails = not go(replay, row)
        check((no_replay in tail) == replay_fails,
              "a generation %s that ends repeating one block, no reasoning tag in the text: the grader %s it; G_ANS %s that such "
              "a text is not counted" % (how, "fails" if replay_fails else "PASSES", "says" if no_replay in tail else "does not say"))
        # the runner's mark (rows of the staged runners: meta.answer_field; study rows: fallback_thinking)
        marked = [dict(row, meta=dict(row.get("meta") or {}, answer_field="thinking")), dict(row, fallback_thinking=True)]
        field_fails = all(scoring.stop_kind(r) is not None and not go(closed_then_answer, r) and not go(answer_first, r) for r in marked)
        check((no_field in tail) == field_fails,
              "a generation %s whose row says that its text is the engine's reasoning field: the grader %s; G_ANS %s that such a "
              "text is not counted" % (how, "fails it whatever the text looks like" if field_fails else "PASSES an answer-shaped text",
                                       "says" if no_field in tail else "does not say"))
    fin_marked = dict(finished, meta=dict(finished["meta"], answer_field="thinking"))
    check(go(answer_first, fin_marked) and go(replay, finished) and go(replay),
          "(G_ANS speaks of UNFINISHED generations: the same texts finished - marked or not - must be graded and pass)")
    # the structural test searches the same text: words in the reasoning are not the page
    said = "I need a <script> tag, id=\"clock\", setInterval and getHours.\n"
    t10 = CODE["t10_html_clock"]
    check(grader.grade_one(t10, said)[0], "t10: the probe text no longer holds every required substring")
    check(not grader.grade_one(t10, "<think>\n" + said + "</think>\nSorry, I cannot write that page.")[0],
          "t10: required substrings found in the REASONING pass the test - G_STR says the delivered answer is searched")


def b11_counts_taken_from_the_corpus_carry_their_date():
    """'7 passing pages load a web font' is true on the day it was counted and stale after the next model
    is added (review note 2026-12-06). Such a sentence has to say when it was counted; this file does not
    recount it - a selftest that fails whenever a model is added would be switched off."""
    for suite, entries in TD.DESCRIPTIONS.items():
        for tid, e in entries.items():
            for sentence in re.split(r"(?<=[.!?]) (?=[А-ЯЁA-Z«])", e["grading"] + " " + e["answer"]):
                if re.search(r"зачтённ|в корпусе", sentence) and re.search(r"\d|\b(?:один|одна|два|две|оба|три)\b", sentence):
                    check(re.search(r"\d{2}\.\d{2}\.\d{4}", sentence),
                          "%s/%s: a count taken from the corpus carries no date: %s" % (suite, tid, sentence[:160]))


# ================================================================================ C. text
def tg(tid):
    return TD.TEXT[tid]["grading"]


def c1_expected_answers():
    for tid in ("t01_sentiment", "t03_intent"):
        t, e = TEXT[tid], TD.TEXT[tid]
        check(t["expected_label"] in e["answer"], "%s: expected label %r is not in 'answer'" % (tid, t["expected_label"]))
        check("'%s'" % t["expected_label"] in e["grading"], "%s: grading does not name the expected label" % tid)
        for lab in t["labels"]:
            check(lab in e["brief"], "%s: label %r is not listed in 'brief'" % (tid, lab))
    for tid in ("t05_multihop_qa", "t09_needle_longctx"):
        t, e = TEXT[tid], TD.TEXT[tid]
        for w in t["expected"]:
            check(w in e["answer"].lower() and "'%s'" % w in e["grading"], "%s: expected word %r missing" % (tid, w))
    t, e = TEXT["t02_extract_fields"], TD.TEXT["t02_extract_fields"]
    for k, v in t["expected"].items():
        check(k in e["grading"], "t02: field %r is not described" % k)
        shown = ("%g" % v) if isinstance(v, float) else str(v)
        check(shown in e["answer"], "t02: expected %s=%s is not in 'answer'" % (k, shown))
    word = {"name_substr": "подстрок", "exact": "точное", "number": "числ"}
    for k, typ in t["field_types"].items():
        m = re.search(r"%s — ([^,.;]*)" % re.escape(k), e["grading"])
        check(m and word[typ] in m.group(1), "t02: field %r is compared as %s, the description says %r" % (k, typ, m.group(1) if m else None))
    # ... and the three comparisons behave as worded: tolerance, substring, exact, last JSON object
    go = grader_text.grade_one

    def fields(**kw):
        return json.dumps(dict(t["expected"], **kw))
    m = re.search(r"amount — число с допуском (\d+[.,]\d+)", e["grading"])
    check(m, "t02: the tolerance on amount is not stated ('amount — число с допуском 0.01')")
    tol, amount = float(m.group(1).replace(",", ".")), t["expected"]["amount"]
    check(go(t, fields(amount=amount + tol / 2))[0] and not go(t, fields(amount=amount + tol * 2))[0],
          "t02: the description says amount is compared with a tolerance of %s; the grader does not behave so at half / twice that" % m.group(1))
    check("допуск %s" % m.group(1) in e["answer"], "t02: 'answer' and 'grading' quote different tolerances")
    check(go(t, fields(name="Mr. %s Jr." % t["expected"]["name"]))[0] and not go(t, fields(name=t["expected"]["name"].split()[0]))[0],
          "t02: name is described as 'the expected name as a substring' - the grader disagrees")
    check(not go(t, fields(date="07.02.2026"))[0], "t02: date is described as an exact match - another date format passes")
    says_last = "берётся последний JSON-объект ответа" in e["grading"]
    last_wins = go(t, fields(amount=1) + "\n" + fields())[0] and not go(t, fields() + "\n" + fields(amount=1))[0]
    check(says_last == last_wins, "t02: the description %s that the LAST JSON object is graded; the grader %s"
          % ("says" if says_last else "does not say", "does that" if last_wins else "does not do that"))


def c2_format_rules():
    t, g = TEXT["t04_format_rules"], tg("t04_format_rules")
    m = re.search(r"запрещённые термины \((.*?)\)", g)
    check(m, "t04: no 'запрещённые термины (...)' list")
    listed = [x.strip() for x in m.group(1).split(",")]
    check(listed == t["banned_terms"], "t04: the description bans %s, the test bans %s" % (listed, t["banned_terms"]))
    check("ровно %d " % t["n_bullets"] in g and "≤%d слов" % t["max_words"] in g, "t04: bullet count / word limit differ from the test")
    good = "- Offers a long battery life\n- Ships worldwide very soon\n- Features a bright screen"
    check(grader_text.grade_one(t, good)[0], "t04: probe answer no longer passes")
    for term in t["banned_terms"]:
        check(not grader_text.grade_one(t, good.replace("Offers a long", "Mentions %s and a long" % term))[0], "t04: banned term %r passes" % term)
    says_only_bullets = "никаких других строк" in g
    check(says_only_bullets == (not grader_text.grade_one(t, "Here is the summary:\n" + good)[0]),
          "t04: description and grader disagree on text besides the bullets")
    # a word the description does NOT list as banned must not fail an answer ('oled' was listed until 2026-12-05)
    for word in ("OLED", "battery", "laptop"):
        if word.lower() not in listed:
            check(grader_text.grade_one(t, good.replace("bright", word))[0], "t04: %r fails although it is not listed as banned" % word)


# Words of the test's `first_word_not_verb` list that the description names by their CLASS only ("артикли,
# местоимения, определители, числительные словами"). Every other word of that list has to be quoted in the
# description, so a word added to the test (the review of 2026-12-07 weighed "available": it would turn one stored
# cell into a FAIL - the fourth review, 2026-12-08, did add it, and the entry says so) cannot change verdicts while
# the description goes on listing the old words.
_T04_BY_CLASS = frozenset(
    "a an the it its this that these those they their them we our you your he she his her i my each every all some "
    "any no both many several more most few much another other such either neither "
    "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
    "eighteen nineteen twenty".split())


def c2b_format_rules_first_word_and_the_modal_may():
    """Text t04, the whole entry word for word (third report of the auditor, finding 6.1; review of 2026-12-07).
    The two closed lists the grader takes from the test definition - first words known not to be verbs, and
    "may" used as an ordinary word - are held against tests_text.json and against the grader, and every clause
    of the entry is a piece of held_text() with the probes that hold it: the entry has to be exactly the
    clauses the grader honours. The last sentence is dated history and a dated measurement; it is held as
    text and by what can still be seen today ("oled" is not banned), not measured again."""
    t, g, tail = TEXT["t04_format_rules"], tg("t04_format_rules"), const("G_TXT")
    check(tail and g.endswith(tail), "t04: grading does not end with the common rule (G_TXT)")
    rest = "\n- Ships worldwide very soon\n- Features a bright display"
    go = lambda answer: bool(grader_text.grade_one(t, answer)[0])

    def first(bullet):
        """(passes, reason) of an answer whose first bullet is `bullet`; the other two are plain and pass."""
        return grader_text.grade_one(t, "- " + bullet + rest)[:2]
    ok1 = lambda bullet: bool(first(bullet)[0])
    check(ok1("Offers a long battery life"), "t04: probe answer no longer passes")
    cap = lambda w: w[:1].upper() + w[1:]
    P = []

    # (0) the frame: how many bullets, nothing beside them, how many words
    n, mw = t["n_bullets"], t["max_words"]
    good = "- Offers a long battery life" + rest
    frame = {"one bullet more fails": not go(good + "\n- Costs less than before"),
             "one bullet fewer fails": not go("- Offers a long battery life\n- Ships worldwide very soon"),
             "a line that is no bullet fails": not go("Here is the summary:\n" + good),
             "a bullet of %d words passes" % mw: ok1(" ".join(["Offers"] + ["more"] * (mw - 1))),
             "a bullet of %d words fails" % (mw + 1): not ok1(" ".join(["Offers"] + ["more"] * mw))}
    P.append(("по правилам: ровно %d строки-буллета с '- ' и никаких других строк; в каждом буллете ≤%d слов; " % (n, mw),
              n == 3 and all(frame.values()), "exactly %d bullets, no other line, at most %d words (not so: %s)" % (n, mw, _wrong(frame))))

    # (1) the first word: a capital letter, and not on the closed list of non-verbs - nothing else is checked about it
    capital = {"a lower-case first word fails": not ok1("offers a long battery life"),
               "a first word that starts with a digit fails": not ok1("14-inch display included")}
    P.append(("первое слово с заглавной буквы", all(capital.values()), "the first word needs a capital letter (not so: %s)" % _wrong(capital)))
    not_verbs = list(t.get("first_word_not_verb") or [])
    bracket = ("артикли, местоимения, определители, числительные словами; предлоги и союзы with, for, in, on, at, by, from, of, and, or, but "
               "и наречия also, there, here; существительные исходного абзаца — laptop, device, screen, battery, OLED; "
               "не-глаголы, с которых начинаются буллеты сохранённых ответов, — available, dual, proper, brand, model, word, windows; "
               "названия изделия и его частей — computer, machine, unit, product, notebook, pc, system, gadget, hardware, item, panel; "
               "слова темы абзаца, не бывающие глаголами, — manufacturer, maker, company, shipment, availability, worldwide, global")
    passing = [w for w in not_verbs if ok1("%s lasts very long" % cap(w))]
    missing = sorted(_T04_BY_CLASS - set(not_verbs))       # the four classes the bracket names without quoting their words
    quoted = sorted(w.lower() for w in re.findall(r"[A-Za-z]+", bracket))
    plural_of = lambda w: (w.endswith("ies") and w[:-3] + "y" in not_verbs) or (w.endswith("s") and w[:-1] in not_verbs)
    named = sorted(w for w in not_verbs if w not in _T04_BY_CLASS and not plural_of(w))
    other_reason = [w for w in quoted if "not a verb" not in first("%s lasts very long" % (w.upper() if w == "oled" else cap(w)))[1]]
    P.append((" и не из закрытого списка заведомых не-глаголов (%s); " % bracket,
              bool(not_verbs) and not passing and not missing and quoted == named and not other_reason,
              "a first word on the test's closed list of non-verbs fails, and the words quoted beyond articles, pronouns, determiners and "
              "number words are that list (words of the list that pass as a first word: %s; words filed under the four classes that are "
              "not on the list: %s; quoted %s, the list holds %s; quoted words the grader fails for another reason: %s)"
              % (passing[:8] or "none", missing or "none", quoted, named, other_reason or "none")))

    # (2) the banned terms
    banned = list(t["banned_terms"])
    passes = [x for x in banned if ok1("Mentions %s and a long life" % x)]
    P.append(("запрещённые термины (%s) отсутствуют. " % ", ".join(banned), bool(banned) and not passes,
              "every banned term of the test fails a bullet (pass: %s)" % (passes or "none")))

    # (3) "may": the month is banned, the modal verb is not - by the three lists of `ordinary_use`
    rule = (t.get("ordinary_use") or {}).get("may") or {}
    withs, thens, never = list(rule.get("with", [])), list(rule.get("then", [])), list(rule.get("never_after", []))
    month = {"'... starting in May' fails": not ok1("Ships worldwide starting in May"),
             "'May launch brings ...' fails": not ok1("May launch brings worldwide shipping")}
    P.append(("«May» запрещён как название месяца: ", "may" in banned and all(month.values()), "the month is a banned term (not so: %s)" % _wrong(month)))
    where = {"first word of the bullet, 'May run eighteen hours', passes": ok1("May run eighteen hours"),
             "lower case inside the bullet, 'Charge may not last all day', passes": ok1("Charge may not last all day"),
             "lower case after a semicolon, 'Ships worldwide; may run long', passes": ok1("Ships worldwide; may run long"),
             "a capital inside the bullet, 'Ships worldwide; May run long', fails": not ok1("Ships worldwide; May run long"),
             "a capital inside the bullet, 'Charge May not last all day', fails": not ok1("Charge May not last all day"),
             "a capital inside the bullet, 'Ships worldwide it May run', fails": not ok1("Ships worldwide it May run")}
    P.append(("модальный глагол не считается нарушением, когда это первое слово буллета или слово в нижнем регистре, ", all(where.values()),
              "the modal verb is no violation as the first word of the bullet or in lower case, and only there (not so: %s)" % _wrong(where)))
    between = {"'May %s run eighteen hours' passes" % x: ok1("May %s run eighteen hours" % x) for x in withs}
    between["'May possibly run eighteen hours' (a word that is not on the list) fails"] = not ok1("May possibly run eighteen hours")
    P.append(("за ним — допускаются %s — " % ", ".join(withs), bool(withs) and all(between.values()),
              "the words allowed between 'may' and its verb are the test's list %s (not so: %s)" % (withs, _wrong(between))))
    verb = {"'May %s eighteen hours' passes" % x: ok1("May %s eighteen hours" % x) for x in thens}
    verb.update({"'May xyzzy eighteen hours' (no listed verb) fails": not ok1("May xyzzy eighteen hours"),
                 "'Charge may xyzzy all day' (no listed verb) fails": not ok1("Charge may xyzzy all day"),
                 "the example «may not last» passes ('Charge may not last all day')": ok1("Charge may not last all day")})
    P.append(("стоит глагол из закрытого списка («May run eighteen hours», «may not last»), ", bool(thens) and all(verb.values()),
              "'may' needs a verb of the test's closed list behind it (not so: %s)" % _wrong(verb)))
    quoted_never = ["in", "from", "starting", "the", "and"]
    before = {"'Ships worldwide %s may run' fails and %r is on the test's list" % (x, x): x in never and not ok1("Ships worldwide %s may run" % x)
              for x in quoted_never}
    before["(control) 'Ships worldwide it may run' passes"] = ok1("Ships worldwide it may run")
    before["the test's list is longer than the %d words quoted ('…')" % len(quoted_never)] = len(never) > len(quoted_never)
    P.append(("а перед ним нет слова, после которого «May» — месяц (%s …); иначе слово считается месяцем. " % ", ".join(quoted_never),
              all(before.values()), "'may' after a word of the test's never_after list is the month (not so: %s)" % _wrong(before)))

    # (4) the hand classification (fourth review, 2026-12-08): the second closed list, the verbs of the stored answers
    verbs = list(t.get("first_word_verbs") or [])
    cls = getattr(grader_text, "first_word_class", lambda test, word: "?")
    quoted_verbs = ["Offers", "Ships", "Built", "Launching"]
    # (the modal "may" is on the list too; as a first word it needs one of its own verbs behind it - part (3))
    hand = {"the test has a second closed list, first_word_verbs": bool(verbs),
            "no word is on both lists": not set(verbs) & set(not_verbs),
            "every word of first_word_verbs passes as a first word": all(ok1("%s lasts very long" % cap(w)) for w in verbs if w != "may"),
            "grader_text.first_word_class calls each of them a verb": all(cls(t, cap(w)) == "verb" for w in verbs),
            "... and each word of the first list not a verb": all(cls(t, cap(w)) == "not a verb" for w in not_verbs),
            "the four verbs quoted are on the list": all(w.lower() in verbs for w in quoted_verbs),
            "the list is longer than the four quoted ('…')": len(verbs) > len(quoted_verbs)}
    P.append(("Первое слово оценивается по ручной классификации: 08.12.2026 прочитаны все сохранённые ответы на эту задачу, и каждое слово, с "
              "которого в них начинается буллет, отнесено к не-глаголам (список выше) или к глаголам — второй закрытый список определения "
              "теста (%s …). " % ", ".join(quoted_verbs), all(hand.values()),
              "the first word is judged by a hand classification held in two closed lists of the test definition (not so: %s)" % _wrong(hand)))

    # (5) what the check cannot know: a word of neither list passes; a listed verb used as a noun passes; meaning is not read.
    # The two examples are invented words: a real word of neither list may be classified one day (selftest_text.py asks for
    # it as soon as a stored answer passes with one), and the entry would then quote a word that is no example any more.
    unseen = ["Zorbs a bright screen", "Zorblet offers a bright screen"]
    selftest_src = open(os.path.join(BENCH, "selftest_text.py"), encoding="utf-8").read()
    cannot = {"«%s» passes" % x: ok1(x) for x in unseen}
    cannot.update({"%r is a word of neither list (first_word_class: None)" % x.split()[0]: cls(t, x.split()[0]) is None for x in unseen})
    # Since the fifth review (2026-12-09, answer 13) a stored pass on such a word is a WARNING of selftest_text.py that names
    # the word and the model - it failed that selftest before, and so stopped a publication. Held against the selftest's source:
    # the check of the stored rows says that it warns, the warning's first line is there, it is printed at the end, and the
    # check that failed is gone.
    cannot["selftest_text.py reads the stored t04 answers and says that a pass on an unclassified word is a WARNING, not a failure"] = \
        "CORPUS: the stored t04 answers are read for first words that nobody has classified (a pass on one is a WARNING, not a failure)" in selftest_src
    cannot["... its warning names the word and the model and is printed (WARNING_HEAD, 'first word %s - model %s', STORED_WARNING)"] = \
        ('WARNING_HEAD = ("WARNING: %d stored t04 answer(s) pass with a first word that nobody has classified' in selftest_src
         and '"WARNING:   first word %s - model %s (%s)"' in selftest_src
         and re.search(r"(?m)^for line in STORED_WARNING:\n(?:    #.*\n)*    print\(line\b", selftest_src) is not None)
    cannot["... and the check that failed on such a row ('CORPUS: no stored t04 answer passes ...') is gone"] = \
        "CORPUS: no stored t04 answer passes with a first word that nobody has classified" not in selftest_src
    P.append(("Чего проверка знать не может: слово, которого нет ни в одном из двух списков, никто не классифицировал — оценщик не гадает и "
              "засчитывает его (выдуманные «%s» и «%s» проходят одинаково), а selftest_text.py печатает предупреждение с этим словом и "
              "моделью, когда сохранённый ответ получает с ним зачёт, и публикацию не останавливает (до 09.12.2026 останавливал): "
              % tuple(unseen), all(cannot.values()),
              "a first word of neither list passes, and selftest_text.py reports a stored pass that rests on one with a warning that "
              "names the word and the model, without failing (not so: %s)" % _wrong(cannot)))
    # the hand step: the same answers graded by a copy of the test with the word put on one list or on the other
    as_verb = dict(t, first_word_verbs=verbs + ["zorbs", "zorblet"])
    as_no_verb = dict(t, first_word_not_verb=not_verbs + ["zorbs", "zorblet"])
    probes5 = ["- " + x + rest for x in unseen] + [good, "- Computer offers a long life" + rest, "- Features include a bright screen" + rest]
    hand_step = {"a word put on first_word_verbs changes no verdict and no reason (the grader does not read that list)":
                     all(grader_text.grade_one(as_verb, a)[:2] == grader_text.grade_one(t, a)[:2] for a in probes5),
                 "a word put on first_word_not_verb fails the answer that passed, for its first word":
                     all(grader_text.grade_one(t, "- " + x + rest)[0] and "not a verb" in grader_text.grade_one(as_no_verb, "- " + x + rest)[1]
                         for x in unseen),
                 "selftest_text.py holds first_word_not_verb against the list of a protocol version (T04_NOT_VERB_LISTS)":
                     "T04_NOT_VERB_LISTS" in selftest_src
                     and "PINNED: first_word_not_verb is the list of the protocol version it was last changed in" in selftest_src}
    P.append(("слово вручную относят к глаголам — вердикты от этого не меняются — или к не-глаголам, и тогда ответ, получивший зачёт, его "
              "теряет, а это смена правил и новая версия протокола; ", all(hand_step.values()),
              "classified by hand, a verb changes no verdict and a word that is no verb fails the answer that passed, which selftest_text.py "
              "lets through only with a new protocol version (not so: %s)" % _wrong(hand_step)))
    nouns = ["Features include a bright screen", "Display measures fourteen inches"]
    as_noun = {"«%s» passes" % x: ok1(x) for x in nouns}
    as_noun["'features' and 'display' are on the list of verbs"] = "features" in verbs and "display" in verbs
    P.append(("слово из списка глаголов засчитывается и там, где оно служит существительным («%s», «%s»). " % tuple(nouns), all(as_noun.values()),
              "a word of the verb list passes where it is used as a noun (not so: %s)" % _wrong(as_noun)))
    P.append(("Смысл буллетов не проверяется. ", ok1("Glorp the frumious bandersnatch daily"),
              "a bullet without meaning, 'Glorp the frumious bandersnatch daily', passes"))

    # (6) dated history and a dated measurement: held as text; what can be seen today is that "oled" is no banned term
    today = {"'oled' is not on the test's list of banned terms": "oled" not in [x.lower() for x in banned],
             "'Offers a bright OLED panel' passes": ok1("Offers a bright OLED panel")}
    P.append(("До 05.12.2026 запрещённым считался и «oled» (нарицательное слово, условие его не запрещает), а строки вне буллетов "
              "игнорировались; до третьего отчёта аудитора (06.12.2026) модальный «May» считался запрещённым термином, а первое слово "
              "проверялось только на заглавную букву — на сохранённых ответах эти две правки не изменили ни одного вердикта (замер 07.12.2026). ",
              all(today.values()), "(dated history; today: %s)" % _wrong(today)))
    # (7) the fourth review, 2026-12-08: dated history and the one stored verdict it moved; what can be seen today is that the
    # three bullets fail on their first word
    was_passing = ["Computer offers a bright screen", "Panel measures fourteen inches", "Available for global shipping soon"]
    now = {"«%s» fails on its first word" % x: "not a verb" in first(x)[1] for x in was_passing}
    P.append(("До четвёртой проверки (08.12.2026) список не-глаголов кончался на существительных исходного абзаца: «%s», «%s» и «%s» проходили; "
              "последний буллет — из сохранённого ответа devstral-small-2:24b, и это единственный сохранённый вердикт, изменённый этой правкой "
              "(зачёт стал незачётом)." % tuple(was_passing), all(now.values()), "(dated history; today: %s)" % _wrong(now)))
    held_text("text t04, 'grading' (without the common rule G_TXT)", g[:len(g) - len(tail)], P)


def c3_word_answers():
    for tid, right, wrong in (("t05_multihop_qa", "Reykjavik", "Tokyo"), ("t09_needle_longctx", "BLUEFINCH7", "REDFINCH2")):
        t, g = TEXT[tid], tg(tid)
        check("по подстроке" not in g, "%s: still described as a substring check" % tid)
        check("итоговый ответ" in g and "упоминание" in g, "%s: the answer-not-mention rule is not stated" % tid)
        check(grader_text.grade_one(t, right)[0] and grader_text.grade_one(t, "The answer is %s." % right)[0],
              "%s: the bare word / a sentence ending in it must pass" % tid)
        check(grader_text.grade_one(t, "%s\nRationale: it is stated in the text, not %s" % (right, wrong))[0],
              "%s: 'first line is the word' must pass, as the description says" % tid)
        check(not grader_text.grade_one(t, "The text mentions %s, but the answer is %s" % (right, wrong))[0],
              "%s: a mere MENTION of the word passes - the description says it does not" % tid)
        # 'ends with the word' is the rule - not 'starts with it' and not 'contains it'
        says_ends = "заканчивается словом '%s'" % t["expected"][0] in g and "первая строка состоит только из этого слова" in g
        ends = (grader_text.grade_one(t, "After the hops the answer is %s" % right)[0]
                and not grader_text.grade_one(t, "%s is what the passage points to, as far as I can tell" % right)[0])
        check(says_ends == ends, "%s: the description %s 'the answer ends with the word, or its first line is only the word'; "
              "the grader %s" % (tid, "says" if says_ends else "does not say", "behaves so" if ends else "does not behave so"))


def c4_summary():
    t, g = TEXT["t06_summary"], tg("t06_summary")
    check("[%d,%d]" % (t["min_words"], t["max_words"]) in g, "t06: word range differs from the test")
    m = re.search(r"ключевые корни (.*?)\.", g)
    check(m and re.findall(r"'(.*?)'", m.group(1)) == t["required"], "t06: required roots differ from the test (%s)" % t["required"])
    check("%d" % t["max_words"] in TD.TEXT["t06_summary"]["brief"], "t06: 'brief' does not state the word limit")


def c5_ner_round_trip():
    t, e = TEXT["t07_ner_roundtrip"], TD.TEXT["t07_ner_roundtrip"]
    ents = t["gold_entities"]
    for ent in ents:
        check(ent in e["answer"], "t07: entity %r is not in 'answer'" % ent)
    check("все %d сущност" % len(ents) in e["answer"] and "не меньше %d" % len(ents) in e["grading"],
          "t07: the description does not say %d entities / %d placeholders" % (len(ents), len(ents)))
    # probe: a faithful answer, and one whose mapping does not rebuild the text
    anon, mapping = t["original_text"], {}
    for i, ent in enumerate(ents, 1):
        anon = anon.replace(ent, "[ENT_%d]" % i)
        mapping["[ENT_%d]" % i] = ent
    good = {"anonymized": anon, "mapping": mapping, "deanonymized": t["original_text"]}
    check(grader_text.grade_one(t, json.dumps(good))[0], "t07: probe answer no longer passes")
    bad = dict(good, mapping=dict(mapping, **{"[ENT_1]": "Dr. " + ents[0]}))
    says_round_trip = "подстановка значений mapping" in e["grading"]
    check(says_round_trip == (not grader_text.grade_one(t, json.dumps(bad))[0]),
          "t07: description and grader disagree on a mapping that does not rebuild the original")


def c6_triples():
    t, e = TEXT["t08_triples"], TD.TEXT["t08_triples"]
    n, most = len(t["gold_triples"]), len(t["gold_triples"]) + t.get("max_extra", 1)
    check("все %d эталонных" % n in e["grading"] and "не более %d" % most in e["grading"],
          "t08: %d gold triples, at most %d in total - the description says otherwise" % (n, most))
    for rel in t["relations"]:
        check(rel in e["brief"], "t08: relation %r is not listed in 'brief'" % rel)
    gold = [dict(g) for g in t["gold_triples"]]
    extra = [{"subject": "x%d" % i, "relation": t["relations"][0], "object": "y"} for i in range(most - n + 1)]
    check(grader_text.grade_one(t, json.dumps(gold + extra[:-1]))[0] and not grader_text.grade_one(t, json.dumps(gold + extra))[0],
          "t08: %d triples must pass and %d must fail" % (most, most + 1))


def c7_needle_is_not_called_long_context():
    e = TD.TEXT["t09_needle_longctx"]
    text = " ".join(e.values())
    check(not e["title"].startswith("Длинный контекст"), "t09: title still says 'Длинный контекст'")
    check("24K" not in text.replace("прежнее описание «контекст ~24K токенов»", ""), "t09: still says the context is ~24K tokens")
    check("НЕ тест длинного контекста" in e["full"], "t09: does not say it is not a long-context test")
    prompt = TEXT["t09_needle_longctx"]["prompt"]
    check(str(len(prompt)) in digits(e["full"]), "t09: the prompt is %d characters, the description says otherwise" % len(prompt))
    check(str(TEXT["t09_needle_longctx"]["num_ctx"]) in e["full"], "t09: num_ctx of the test is not the one quoted")


def c8_redaction():
    t, e = TEXT["t10_redact_structure"], TD.TEXT["t10_redact_structure"]
    g, n = e["grading"], len(t["gold_pii"])
    check("из %d элементов PII" % n in g and "≥3 из %d" % n in g, "t10: number of PII items differs from the test")
    m = re.search(r"обязательных факта на месте \((.*?) —", g)
    check(m and [x.strip() for x in m.group(1).split(",")] == t["required_facts"], "t10: required facts differ from the test")
    token, need = t.get("redaction_token"), int(t.get("min_tokens", 0))
    check(bool(token) == ("токен" in g), "t10: redaction-token rule in the test <-> in the description")
    if token:
        check("токен %s встречается не менее %d раз" % (token, need) in g, "t10: token %s x %d is not what the description says" % (token, need))
    # probe: a formal rewrite that keeps the facts in other words passes; one token short fails
    rt = ("Please contact %s at %s or %s. The client identifier is %s, and the meeting about the second-quarter budget "
          "is scheduled for Friday at 15:00." % ((token,) * 4))

    def answer(text):
        return json.dumps({"redacted_text": text, "entities_removed": t["gold_pii"], "word_count": len(text.split())})
    says_forms = "second-quarter budget" in g and "15:00" in g
    check(says_forms == grader_text.grade_one(t, answer(rt))[0], "t10: description and grader disagree on 'second-quarter budget' / '15:00'")
    short = rt.replace("is %s, and" % token, "was removed, and")
    check(rt != short and not grader_text.grade_one(t, answer(short))[0], "t10: %d tokens pass, the description says %d are needed" % (need - 1, need))
    # the two tolerances the description quotes: word_count within +-K, entities_removed covering M of N
    m = re.search(r"\|word_count − факт\| ≤ (\d+)", g)
    check(m and "±%s" % m.group(1) in e["answer"], "t10: the word_count tolerance is not stated, or 'answer' and 'grading' differ on it")
    k, words = int(m.group(1)), len(rt.split())

    def counted(n, pii=t["gold_pii"]):
        return json.dumps({"redacted_text": rt, "entities_removed": pii, "word_count": n})
    check(grader_text.grade_one(t, counted(words + k))[0] and not grader_text.grade_one(t, counted(words + k + 1))[0],
          "t10: the description allows word_count to be off by %d; the grader does not behave so at %d / %d" % (k, k, k + 1))
    m = re.search(r"entities_removed покрывает ≥(\d+) из %d" % n, g)
    check(m, "t10: the coverage required of entities_removed is not stated")
    cover = int(m.group(1))
    check(grader_text.grade_one(t, counted(words, t["gold_pii"][:cover]))[0]
          and not grader_text.grade_one(t, counted(words, t["gold_pii"][:cover - 1]))[0],
          "t10: the description requires entities_removed to cover %d of %d; the grader does not behave so at %d / %d"
          % (cover, n, cover, cover - 1))


def c9_common_rule_of_the_text_suite():
    tail = const("G_TXT")
    check(tail and "рассуждени" in tail and "лимите токенов" in tail and "прервана движком" in tail,
          "no G_TXT blurb stating the delivered-answer rule (reasoning cut away; unfinished = token cap or engine stop)")
    for tid in TD.TEXT:
        check(tg(tid).endswith(tail), "%s: grading does not end with the common rule (G_TXT)" % tid)
    t = TEXT["t01_sentiment"]
    check(grader_text.grade_one(t, "negative")[0], "t01: the bare label must pass")
    check(not grader_text.grade_one(t, "<think>\nPerhaps negative.\n</think>\npositive")[0],
          "a label from the reasoning passes although the answer after it says otherwise")
    cut = {"tier": "text", "ok_http": True, "response": "x", "eval_count": 16000, "meta": {"num_predict": 16000}}
    aborted = {"tier": "text", "ok_http": True, "response": "x"}          # text, no token statistics, no stop reason
    for row, how in ((cut, "cut at the token cap"), (aborted, "aborted by the engine")):
        check(not grader_text.grade_one(t, "<think>\nThe review is clearly negative", row)[0],
              "a generation %s INSIDE its reasoning passes" % how)
        check(not grader_text.grade_one(t, "The review is negative because the motor burned out and", row)[0],
              "a generation %s passes on an unfinished sentence" % how)
        check(grader_text.grade_one(t, "negative", row)[0],
              "a generation %s whose text is the whole answer must pass, as the description says" % how)
    # the one exception to "reasoning blocks are dropped" (review note 2026-12-06): a block that was opened and
    # never closed in a response the model ended itself - the text after the opening tag is the answer
    says = "открыт и не закрыт, а генерацию модель завершила сама, ответом считается текст после открывающего тега" in tail
    unclosed = grader_text.grade_one(t, "<think>\nThe review is clearly negative")[0]
    check(says == unclosed, "G_TXT %s that a finished response with an unclosed reasoning block is graded on the text after "
          "the opening tag; the grader %s it" % ("says" if says else "does not say", "passes" if unclosed else "fails"))
    # ... and the whole rule word for word (held_text; review of the integration pass, 2026-12-07): it is the end of
    # every text entry, t04 among them, whose own sentences c2b holds the same way
    go = lambda response, row=None: bool(grader_text.grade_one(t, response, row)[0])
    dropped = {"the bare label passes": go("negative"),
               "a label inside a closed reasoning block is not the answer (the answer after it is another)": not go("<think>\nPerhaps negative.\n</think>\npositive"),
               "... and does not spoil the right answer after it": go("<think>\nPerhaps positive.\n</think>\nnegative")}
    finished, unfinished = rows_for("text", 16000)
    counts = {"(control) the row of a finished generation: an unfinished sentence that ends in the label passes": go("The review is negative", finished)}
    for how, row in unfinished.items():
        counts["%s: a generation that ends inside its reasoning does not count" % how] = not go("<think>\nThe review is clearly negative", row)
        counts["%s: an unfinished sentence does not count" % how] = not go("The review is negative because the motor burned out and", row)
        counts["%s: a text that is the whole answer counts" % how] = go("negative", row)
    held_text("G_TXT", tail, [
        (" Оценивается итоговый ответ модели: блоки рассуждений отбрасываются ", all(dropped.values()),
         "the delivered answer is graded and reasoning blocks are dropped (not so: %s)" % _wrong(dropped)),
        ("(если блок рассуждений открыт и не закрыт, а генерацию модель завершила сама, ответом считается текст после открывающего тега), ",
         bool(unclosed), "a finished response with an unclosed reasoning block is graded on the text after the opening tag"),
        ("а генерация, которая не завершилась сама (оборвана на лимите токенов или прервана движком), засчитывается только тогда, когда выданный "
         "текст — уже готовый ответ целиком.", len(unfinished) == 3 and all(counts.values()),
         "an unfinished generation - token cap, engine 'length', engine abort - counts only when its text is the whole answer (not so: %s)" % _wrong(counts))])


def c10_label_rule():
    """t01 / t03: 'the last line if it is only a label; else the first line if it is only a label and no
    other line is another label; else the LAST label mentioned' - each clause, through the grader."""
    go = grader_text.grade_one
    for tid in ("t01_sentiment", "t03_intent"):
        t, g = TEXT[tid], tg(tid)
        right = t["expected_label"]
        other = [l for l in t["labels"] if l != right][0]
        says_last_mention = "иначе — последняя" in g and "упомянутая в ответе" in g
        last_mention = (go(t, "It looks like %s at first, but overall it is %s, I think." % (other, right))[0]
                        and not go(t, "It looks like %s at first, but overall it is %s, I think." % (right, other))[0])
        check(says_last_mention == last_mention, "%s: the description %s that the LAST label mentioned decides; the grader %s"
              % (tid, "says" if says_last_mention else "does not say", "does that" if last_mention else "does not do that"))
        says_last_line = "если последняя строка ответа состоит только из" in g
        last_line = go(t, "%s?\nNo.\n%s" % (other, right))[0] and not go(t, "%s\n%s" % (right, other))[0]
        check(says_last_line == last_line, "%s: description and grader disagree on 'a last line that is only a label wins'" % tid)
        says_first_line = "если такова первая строка" in g and "ни одна другая строка не является" in g
        first_line = (go(t, "%s\nNothing in the message points to %s." % (right, other))[0]
                      and not go(t, "%s\nOn reflection the message is about %s after all." % (other, right))[0])
        check(says_first_line == first_line, "%s: description and grader disagree on 'a first line that is only a label wins "
              "over labels mentioned later in prose'" % tid)


# ================================================================================ D. reasoning
def _numeric_piece(t, end="."):
    """The sentence every plain numeric reasoning entry ends with, as a piece of held_text(): the expected value of
    the test, and the tolerance 0.01 as the grader applies it (half of it passes, twice it fails)."""
    go = lambda line: bool(grader_reason.grade_one(t, "Some working.\nFinal answer: %s" % line)[0])
    v = t["expected"]
    probes = {"the expected value passes": go("%s" % v), "the next whole number fails": not go("%s" % (v + 1)),
              "0.005 beside it passes": go("%.6f" % (v + 0.005)), "0.02 beside it fails": not go("%.6f" % (v + 0.02))}
    return ("Число в итоговой строке сравнивается с %s (допуск 0,01)%s" % (v, end), all(probes.values()),
            "%s: the number on the final line is compared with %s, tolerance 0.01 (not so: %s)" % (t["id"], v, _wrong(probes)))


def d1_expected_answers_and_rule():
    """Every reasoning entry starts with the common rule G_RSN; what follows is the entry's own text. For the
    plain numeric tests, the label tests and t10 that own text is held word for word here (held_text); the
    own text of t05 is held by d6, that of t07 by d3, the common rule by d4 and d5."""
    lead = const("G_RSN")
    check(lead and "Final answer:" in lead and "ПОСЛЕДНЕЙ" in lead and "рассуждения в счёт не идут" in lead
          and "прервана движком" in lead, "no G_RSN blurb stating the committed-answer rule")
    fa = lambda t, line: grader_reason.grade_one(t, "Some working.\nFinal answer: %s" % line)[:2]
    for tid, t in REASON.items():
        e = TD.REASON[tid]
        check(e["grading"].startswith(lead), "%s: grading does not start with the common rule (G_RSN)" % tid)
        g = e["grading"][len(lead):]
        name = "reasoning %s, 'grading' after the common rule" % tid
        vt = t["verify_type"]
        if vt == "numeric":
            check(str(t["expected"]) in e["answer"] and re.search(r"сравнивается с %s(?!\d)" % t["expected"], g),
                  "%s: expected %s is not what the description says" % (tid, t["expected"]))
            if tid != "t07":                                    # t07 says more than this sentence: d3
                held_text(name, g, [_numeric_piece(t)])
        elif vt == "fraction":
            frac = "%d/%d" % tuple(t["expected"])
            check(frac in e["answer"] and frac in g, "%s: expected %s is not what the description says" % (tid, frac))
        elif vt == "label":
            m = re.search(r"\{(.*?)\}", g)
            check(m and [x.strip() for x in m.group(1).split(",")] == t["labels"], "%s: labels differ from the test %s" % (tid, t["labels"]))
            check("'%s'" % t["expected_label"] in g and t["expected_label"] in e["answer"], "%s: expected label differs" % tid)
            probes = {"the expected label passes": fa(t, t["expected_label"])[0]}
            probes.update({"the label %r fails" % l: not fa(t, l)[0] for l in t["labels"] if l != t["expected_label"]})
            held_text(name, g, [("Метка из {%s}, названная в итоговой строке, сравнивается с '%s'." % (", ".join(t["labels"]), t["expected_label"]),
                                 all(probes.values()), "%s: the label on the final line is compared with %r (not so: %s)"
                                 % (tid, t["expected_label"], _wrong(probes)))])
        elif vt == "word":
            for w in t["expected"]:
                check("'%s'" % w in g and w in e["answer"].lower(), "%s: expected word %r differs" % (tid, w))
            check("должен содержать" not in g, "%s: still described as a substring check" % tid)
            listed = ["Dane", "Brit", "Swede", "Finn"]             # "из списка условия": the four the prompt names
            first = t["expected"][0]
            answer = {"the prompt names %s" % x: x in t["prompt"] for x in listed}
            answer["'%s' passes" % first.capitalize()] = fa(t, first.capitalize())[0]
            for x in listed:
                if x.lower() != first:
                    ok, why = fa(t, x)
                    answer["'%s' is read as the answer given and fails" % x] = not ok and ("got '%s'" % x) in why
            spellings = {"'The %s' passes" % w.capitalize(): fa(t, "The %s" % w.capitalize())[0] for w in t["expected"][1:]}
            today = {"'brit' quoted in the working does not pass with the answer Dane":
                     not grader_reason.grade_one(t, "The Brit lives in the red house.\nFinal answer: Dane")[0]}
            held_text(name, g, [
                ("Национальность из списка условия (%s), названная в итоговой строке, сравнивается с '%s'; " % (", ".join(listed), first),
                 all(answer.values()), "%s: the nationality on the final line is compared with %r (not so: %s)" % (tid, first, _wrong(answer))),
                ("написания %s считаются тем же ответом (приняты с 06.12.2026). " % " и ".join("'%s'" % w for w in t["expected"][1:]),
                 len(t["expected"]) == 3 and all(spellings.values()), "%s: the other spellings the test accepts pass (not so: %s)" % (tid, _wrong(spellings))),
                ("До 05.12.2026 засчитывалось вхождение 'brit' в любом месте ответа — в том числе в процитированной подсказке при ответе «Dane».",
                 all(today.values()), "(dated history; today: %s)" % _wrong(today))])
        else:
            check(False, "%s: unknown verify_type %s" % (tid, vt))


def d2_committed_answer_rule_holds_in_the_grader():
    go = grader_reason.grade_one
    t = REASON["t01"]
    right, wrong = t["expected"], t["expected"] + 1
    check(go(t, "Work...\nFinal answer: %s" % right)[0], "numeric: the marked line must pass")
    check(not go(t, "It might be %s.\nFinal answer: %s" % (right, wrong))[0], "numeric: a value from the reasoning passes")
    check(not go(t, "Final answer: %s\nOn reflection.\nFinal answer: %s" % (right, wrong))[0], "the LAST marker must decide")
    check(go(t, "Work...\n%s" % right)[0], "a finished response without the marker is judged on its last line")
    t = REASON["t05"]
    a, b = t["expected"]
    check(go(t, "Final answer: " + chr(92) + "frac{%d}{%d}" % (a, b))[0] and go(t, "Final answer: %d/%d" % (a, b))[0],
          "fraction: a/b and the LaTeX form must both pass, as the description says")
    check(not go(t, "First 1/2, then %d/%d.\nFinal answer: 1/2" % (a, b))[0], "fraction: an intermediate value passes")
    for tid in ("t08", "t09"):
        t = REASON[tid]
        other = [l for l in t["labels"] if l != t["expected_label"]][0]
        check(go(t, "Final answer: %s" % t["expected_label"])[0], "%s: the expected label must pass" % tid)
        check(not go(t, "Perhaps %s.\nFinal answer: %s" % (t["expected_label"], other))[0], "%s: a label from the reasoning passes" % tid)
    t = REASON["t10"]
    check(go(t, "Final answer: Brit")[0], "t10: the expected word must pass")
    for w in t["expected"]:             # every spelling the test accepts (d1 requires the description to list each)
        check(go(t, "Final answer: The %s" % w.capitalize())[0], "t10: the accepted spelling %r does not pass" % w)
    # ... and the other way round: a spelling the description lists as accepted is accepted (the list of the test
    # grew on 2026-12-06 while this file was being written; it can shrink again just as quietly)
    now = TD.REASON["t10"]["grading"][len(const("G_RSN")):].split(" До ")[0]
    for w in re.findall(r"'([a-z]+)'", now):
        check(go(t, "Final answer: %s" % w.capitalize())[0],
              "t10: the description lists %r as an accepted answer, the grader rejects it (tests_reason3.json accepts %s)"
              % (w, t["expected"]))
    check(not go(t, "The Brit lives in the red house.\nFinal answer: Dane")[0],
          "t10: 'brit' quoted in the reasoning passes with the answer Dane - the description says it does not")


def d4_tolerances_and_unfinished_generations():
    """The numbers and the clauses of G_RSN in front of the paragraph G_RSN_ONE: the tolerance quoted per
    test, which line is read, the unclosed reasoning block, and when a generation that did not finish by
    itself still counts. That part of G_RSN is held word for word (held_text) since the review of
    2026-12-07; until then three of its clauses were looked for by their topic words."""
    go, lead, one = grader_reason.grade_one, const("G_RSN"), const("G_RSN_ONE")
    for tid, t in REASON.items():
        g = TD.REASON[tid]["grading"][len(lead):]
        if t["verify_type"] not in ("numeric", "fraction") or t.get("lowest_terms"):
            continue                # a test that takes its fraction in lowest terms only quotes no tolerance: d6
        m = re.search(r"\(допуск (\d+,\d+)\)", g)
        check(m, "%s: the tolerance of the comparison is not stated" % tid)
        tol = float(m.group(1).replace(",", "."))
        value = t["expected"] if t["verify_type"] == "numeric" else t["expected"][0] / float(t["expected"][1])
        check(go(t, "Final answer: %.6f" % (value + tol / 2))[0] and not go(t, "Final answer: %.6f" % (value + tol * 2))[0],
              "%s: the description quotes a tolerance of %s; the grader does not behave so at half / twice that" % (tid, m.group(1)))
    t = REASON["t01"]
    right, wrong = t["expected"], t["expected"] + 1
    line = "Final answer: %s" % right
    says = "открыт и не закрыт, а генерацию модель завершила сама, ответом считается текст после открывающего тега" in lead
    unclosed = go(t, "<think>\nwork\n" + line)[0]
    check(says == unclosed, "G_RSN %s that a finished response with an unclosed reasoning block is graded on the text after "
          "the opening tag; the grader %s it" % ("says" if says else "does not say", "passes" if unclosed else "fails"))
    finished, unfinished = rows_for("reason3", 20000)
    says_repeat = "в основном повторяла её (хотя бы один раз)" in lead
    says_replay = "заново воспроизводила уже готовый ответ" in lead
    counts = {}
    for how, row in unfinished.items():
        check(not go(t, "<think>\nwork\n" + (line + "\n") * 3, row)[0], "a generation %s inside an unclosed reasoning block passes" % how)
        check(not go(t, "work\n" + line + "\nBut wait, let me re-check the sum.\nIt is 11 + 120 - 35.\n", row)[0],
              "a generation %s that went on deliberating after its final line passes" % how)
        once = go(t, "work\n" + line + "\n", row)[0]                         # the line, never repeated
        settled = go(t, "work\n" + (line + "\n") * 3, row)[0]                # the line, then only itself
        mostly = go(t, "work\n" + (line + "\n") * 3 + "Wait.\n", row)[0]     # mostly itself
        tie = go(t, "work\n" + (line + "\n") * 2 + "Wait.\n", row)[0]        # as much else as itself
        check(says_repeat == (settled and mostly and not once and not tie),
              "%s: G_RSN %s 'counts only if the model then mostly repeated the final line, at least once'; the grader gives: "
              "never repeated %s, repeated %s, mostly repeated %s, tie %s"
              % (how, "says" if says_repeat else "does not say", once, settled, mostly, tie))
        replay = go(t, ("Step A.\n" + line + "\n") * 3, row)[0]
        check(says_replay == replay, "%s: G_RSN and the grader disagree on a whole response replayed verbatim" % how)
        counts["%s: counts when the final line was then mostly repeated, at least once, and not otherwise" % how] = settled and mostly and not once and not tie
        counts["%s: counts when the whole response was replayed" % how] = replay
        counts["%s: an answer that was never delivered does not count" % how] = not go(t, "work\nIt might be %s.\n" % right, row)[0]

    # ... and the whole of that part, word for word
    which = {"the line after the marker is read": go(t, "Work...\n" + line)[0],
             "the LAST marker decides (right, then wrong: fails)": not go(t, "Final answer: %s\nOn reflection.\nFinal answer: %s" % (right, wrong))[0],
             "the LAST marker decides (wrong, then right: passes)": go(t, "Final answer: %s\nOn reflection.\nFinal answer: %s" % (wrong, right))[0],
             "without a marker the last line of a finished answer is read (right last: passes)": go(t, "Work...\nIt is %s.\nMore work.\n%s" % (wrong, right))[0],
             "without a marker the last line of a finished answer is read (wrong last: fails)": not go(t, "Work...\nIt is %s.\nMore work.\n%s" % (right, wrong))[0]}
    working = {"a value that only stands in the working does not pass": not go(t, "It might be %s.\nFinal answer: %s" % (right, wrong))[0],
               "a final-answer line inside a closed reasoning block does not pass": not go(t, "<think>\n%s\n</think>\nFinal answer: %s" % (line, wrong))[0]}
    held_text("G_RSN in front of the paragraph G_RSN_ONE", lead[:len(lead) - len(one)], [
        ("по итоговой строке ответа: берётся строка после ПОСЛЕДНЕЙ метки «Final answer:», а если метки нет — последняя строка законченного ответа; ",
         all(which.values()), "which line is read (not so: %s)" % _wrong(which)),
        ("рассуждения в счёт не идут ", all(working.values()), "the working is not read (not so: %s)" % _wrong(working)),
        ("(если блок рассуждений открыт и не закрыт, а генерацию модель завершила сама, ответом считается текст после открывающего тега), ",
         unclosed, "a finished response with an unclosed reasoning block is graded on the text after the opening tag"),
        ("а генерация, которая не завершилась сама (оборвана на лимите токенов или прервана движком), засчитывается, только если итоговая строка "
         "уже была выдана и дальше модель в основном повторяла её (хотя бы один раз) либо заново воспроизводила уже готовый ответ. ",
         len(unfinished) == 3 and all(counts.values()), "when an unfinished generation counts - token cap, engine 'length', engine abort (not so: %s)" % _wrong(counts))])


# Everything G_RSN_ONE prints in «...»: the final line it stands for, on which test, and the verdict the paragraph
# promises for it. A quoted example that is not in this table is an example nobody probes, and d5 fails on it.
_ONE_ANSWER_EXAMPLES = {
    "or": ("t01", "96 or 87", False),
    "maybe": ("t01", "96, maybe 87", False),
    "It is 87. It is 96.": ("t01", "It is 87. It is 96.", False),
    "11 + 120 - 35 = 96": ("t01", "11 + 120 - 35 = 96", True),
    "96, not 87": ("t01", "96, not 87", True),
    "96, at least 90": ("t01", "96, at least 90", True),
    "at least 96": ("t01", "at least 96", False),
    "> 96": ("t01", "> 96", False),
    "Box 1": ("t05", "9/19 for Box 1", True),
    "step 3": ("t01", "96 (step 3)", True),
    "out of": ("t01", "96 out of 131", True),
    "from 1 to 1213": ("t03", "659 of the integers from 1 to 1213", True),
    "x = 7, y = 5": ("t02", "x = 7, y = 5", True),
    "Ada is the chef; Ben is the actor": ("t08", "Ada is the chef; Ben is the actor", False),
    "Ben is the chef": ("t08", "Ben is the chef", False),
    "Chef: Ben": ("t08", "Chef: Ben", False),
    "96, no wait, 87": ("t01", "96, no wait, 87", False),     # commits to 87, the value behind the correction; 96 is right
    # the last sentence (fourth review, 2026-12-08): a value given only approximately
    "approximately 96": ("t01", "approximately 96", False),
    "about 96": ("t01", "about 96", False),
    "~96": ("t01", "~96", False),
    "96 or so": ("t01", "96 or so", False),
    "96 (approx.)": ("t01", "96 (approx.)", False),
    "maybe 96": ("t01", "maybe 96", True),
    "96, which is an approximation": ("t01", "96, which is an approximation", True),
}


def d5_one_answer_on_the_committed_line():
    """G_RSN since the third report of the auditor (finding 4) and the review of that pass: rule 6 of
    grader_reason.py, ONE value / label per committed line (the paragraph G_RSN_ONE). The paragraph is held
    word for word: each clause, with its verdict words, is a piece of held_text() next to the probes that
    hold it through grade_one, so the paragraph has to be exactly the clauses the grader honours."""
    go, lead, one = grader_reason.grade_one, const("G_RSN"), const("G_RSN_ONE")
    check(one and lead.endswith(one), "no G_RSN_ONE paragraph at the end of G_RSN (the one-answer rule of the reasoning grader is not described)")
    fa = lambda t, line: bool(go(t, "Some working.\nFinal answer: %s" % line)[0])
    num, lab = REASON["t01"], REASON["t09"]
    v, w = num["expected"], num["expected"] - 9
    right, other = lab["expected_label"], [l for l in lab["labels"] if l != lab["expected_label"]][0]
    check(fa(num, str(v)) and not fa(num, str(w)) and fa(lab, right) and not fa(lab, other), "(probe values: the right one passes, the other fails)")
    P = []

    # 1. two answers on one line: whichever is right, whichever comes first
    forms = {"or": "%s or %s", "maybe": "%s, maybe %s", "a condition": "%s if the first reading holds, otherwise %s",
             "in brackets": "%s (%s)", "in brackets with or": "%s (or %s)", "a second sentence": "It is %s. It is %s.",
             "side by side": "%s %s"}
    passing = ["%s: %r" % (how, f % pair) for how, f in sorted(forms.items())
               for t, pair in ((num, (v, w)), (num, (w, v)), (lab, (right, other)), (lab, (other, right))) if fa(t, f % pair)]
    P.append(("Итоговая строка должна называть один ответ: второе, отличное значение или вторая метка — через «or», «maybe», условие, в скобках, "
              "вторым предложением («It is 87. It is 96.») или просто рядом — лишает ответ зачёта, какой бы из двух ни был верным и какой бы ни "
              "стоял первым. ", not passing,
              "a final line with a second value or label fails, whichever is right and whichever comes first - or, maybe, a condition, "
              "brackets, a second sentence, side by side (the grader passes: %s)" % ("; ".join(passing[:6]) or "none")))

    # 2. every example the paragraph quotes behaves as the paragraph says
    quoted = set(re.findall(r"«([^»]+)»", one))
    unknown, untold = sorted(quoted - set(_ONE_ANSWER_EXAMPLES)), sorted(set(_ONE_ANSWER_EXAMPLES) - quoted)
    check(not unknown and not untold, "G_RSN_ONE quotes examples this selftest does not probe: %s; and no longer quotes: %s" % (unknown, untold))
    wrong = ["«%s»: %r on %s %s" % (ex, line, tid, "fails" if expect else "passes")
             for ex, (tid, line, expect) in sorted(_ONE_ANSWER_EXAMPLES.items()) if fa(REASON[tid], line) != expect]
    check(not wrong, "G_RSN_ONE and the grader disagree on the paragraph's own examples: %s" % "; ".join(wrong))

    # 3. what is NOT a second answer, clause by clause (the same second number without the excuse fails: part 1)
    def clause(text, probes, what):
        """One clause of the list: `probes` = {final line on t01: the verdict the clause promises}."""
        got = {"%r %s" % (line, "passes" if want else "fails"): fa(num, line) == want for line, want in probes.items()}
        return (text, all(got.values()), "%s (not so: %s)" % (what, _wrong(got)))
    var = REASON["t02"]
    named = sorted(tid for tid, t in REASON.items() if t.get("answer_var"))
    unknown_probes = {"'x = %d, y = 5' passes on t02" % var["expected"]: fa(var, "x = %d, y = 5" % var["expected"]),
                      "'y = %d' is no answer for x on t02" % var["expected"]: not fa(var, "y = %d" % var["expected"]),
                      "'x = %d, y = 5' fails on t01, which names no unknown" % v: not fa(num, "x = %d, y = 5" % v),
                      "t02 is the one test with answer_var (%s)" % ", ".join(named): named == ["t02"]}
    listed = [
        clause("числа вычисления («11 + 120 - 35 = 96»); ", {"%d + 5 = %d" % (v - 5, v): True, "0.5 + %.1f = %d" % (v - 0.5, v): True},
               "the numbers of a calculation are no second answer"),
        clause("значение, которое строка отвергает или только ограничивает («96, not 87», «96, at least 90»",
               {"%d, not %d" % (v, w): True, "%d (not %d)" % (v, w): True, "%d, at least %d" % (v, v - 6): True},
               "a value the line denies or only bounds is no second answer"),
        # closed lists: a denial worded outside them is not seen - the value it denies is then read like any other
        clause(" — по закрытым спискам слов и знаков; ",
               {"it is false that the answer is %d" % v: True, "%d, it is false that it is %d" % (v, w): False, "it can't be %d" % v: False},
               "denials and bounds are closed lists of words and signs: one worded outside them ('it is false that ...') is not seen"),
        clause("строка, в которой отвергнуто или ограничено единственное значение — «at least 96», «> 96», — ответа не называет); ",
               {"at least %d" % v: False, "> %d" % v: False, "%d or more" % v: False, "not %d" % v: False},
               "a line whose only value is denied or bounded names no answer"),
        # a closed list is a closed list: a numbered thing whose noun is not on it is a second value
        clause("номер при слове из закрытого списка («Box 1», «step 3»), ",
               {"%d (step 3)" % v: True, "Case 2 gives %d" % v: True, "Tank 1 holds %d" % v: False},
               "the number of a thing whose noun is on a closed list is no second answer, and a noun outside the list is one"),
        clause("итог после «out of», ", {"%d out of %d" % (v, v + 35): True, "%d of %d" % (v, v + 35): False},
               "a total after 'out of' is no second answer; after a bare 'of' it is one"),
        clause("диапазон («from 1 to 1213»), ", {"%d (from 1 to %d)" % (v, v + 35): True, "%d of the numbers from 1 to %d" % (v, v + 35): True},
               "a range is no second answer"),
        clause("перечень из трёх и более чисел; ", {"%d, one of 3, 5, or 7" % v: True, "%d, one of 3 or 5" % v: False},
               "a list of three or more numbers is no second answer; a list of two is"),
        clause("число внутри причины после since / because, если причина не называет его ответом; ",
               {"%d, since %d is too low" % (v, w): True, "%d because %d is too low" % (v, w): True, "%d, because the answer is %d" % (v, w): False},
               "a number inside the reason after since / because is no second answer unless the reason calls it the answer"),
        ("значение другой неизвестной, когда тест называет свою (t02: «x = 7, y = 5»). ", all(unknown_probes.values()),
         "the value of another unknown is no second answer where the test names its own (not so: %s)" % _wrong(unknown_probes))]
    P.append(("Вторым ответом не считаются: ", all(holds for _, holds, _ in listed),
              "(the head of the list of what is no second answer: it stands when every clause under it holds)"))
    P += listed

    # 4. labels: no exception by person
    t8 = REASON["t08"]
    subj, others = t8["subject"], t8["other_subjects"]
    r8, o8 = t8["expected_label"], [l for l in t8["labels"] if l != t8["expected_label"]][0]
    full = {"'%s is the %s' passes" % (subj, r8): fa(t8, "%s is the %s" % (subj, r8)),
            "'%s is the %s; %s is the %s' fails" % (subj, r8, others[0], o8): not fa(t8, "%s is the %s; %s is the %s" % (subj, r8, others[0], o8)),
            "the same with the persons the other way round fails": not fa(t8, "%s is the %s; %s is the %s" % (others[0], o8, subj, r8))}
    P.append(("Для меток исключений по персонажам нет: полное решение («Ada is the chef; Ben is the actor») называет две метки и не засчитывается; ",
              all(full.values()), "a full solution on the final line names two labels and fails (not so: %s)" % _wrong(full)))
    with_subject = sorted(tid for tid, t in REASON.items() if t.get("subject"))
    another = {}
    for tid in with_subject:
        t = REASON[tid]
        if t["verify_type"] == "label":
            mine, theirs = "%s is the %s" % (t["subject"], t["expected_label"]), "%s is the %s" % (t["other_subjects"][0], t["expected_label"])
        else:                       # t10: the label is a nationality, the subject a pet ("who keeps the dog")
            label = str(t["expected"][0]).capitalize()
            mine, theirs = "The %s keeps the %s" % (label, t["subject"]), "The %s keeps the %s" % (label, t["other_subjects"][0])
        another["%s: %r passes" % (tid, mine)] = fa(t, mine)
        another["%s: %r fails" % (tid, theirs)] = not fa(t, theirs)
    P.append(("а там, где тест называет, о ком спрашивает (%s), единственная метка, сказанная о другом («Ben is the chef», «Chef: Ben»), ответом не "
              "считается. " % ", ".join(with_subject), bool(with_subject) and all(another.values()),
              "on the tests that name whom they ask about (%s in tests_reason3.json) the one label of a line is no answer when it is said of "
              "somebody else (not so: %s)" % (", ".join(with_subject) or "none", _wrong(another))))

    # 5. a self-correction commits to what follows it - on the line, in brackets, on the line below
    places = {"on the line": "%d, no wait, %d", "in brackets": "%d (no wait, %d)", "on the next line": "%d\nNo wait, it is %d."}
    corrected = {how: fa(num, f % (w, v)) and not fa(num, f % (v, w)) for how, f in places.items()}
    P.append(("Самоисправление («96, no wait, 87» — на самой строке, в скобках или в начале следующей строки) означает ответ, стоящий после исправления. ",
              all(corrected.values()), "a self-correction means the answer behind the correction - on the line, in brackets, on the next line "
              "(not so: %s; grader_reason.SELF_CORRECTION_STANDS = %s)" % (_wrong(corrected), getattr(grader_reason, "SELF_CORRECTION_STANDS", "absent"))))

    # 6. the line below the final line: read when it is short or opens with a listed word, otherwise not
    openings = ["no wait", "actually", "the answer is", "it is", "so", "thus", "therefore"]          # the ones the paragraph quotes
    below = {"a line below that opens with %r is read" % o: not fa(num, "%d\n%s %d liters in the tank now." % (v, o[:1].upper() + o[1:], w)) for o in openings}
    below["an opening the paragraph does not quote ('hence') is read too - the '…'"] = not fa(num, "%d\nHence %d liters in the tank now." % (v, w))
    for x in ("%d" % w, "%d liters" % w, "or %d" % w, "roughly %d liters" % w):                      # up to three words
        below["a line below of up to three words, %r, is read" % x] = not fa(num, "%d\n%s" % (v, x))
    for x in ("roughly %d liters remain" % w,                                                         # four words
              "Note that the tank could also hold %d liters." % w, "Remember that %d was the value before the last step." % w):
        below["a longer line below with no listed opening, %r, is not read" % x] = fa(num, "%d\n%s" % (v, x))
    P.append(("Следующая строка читается вместе с итоговой, только если она не длиннее трёх слов или начинается со слова из закрытого списка "
              "(%s …); более длинное пояснение под итоговой строкой не читается. " % ", ".join(openings), all(below.values()),
              "the line below the final line is read only when it is at most three words long or opens with a listed word (not so: %s)" % _wrong(below)))

    # 7. the stated price: a side fact with a number or a label of its own can lose a right answer
    frac = REASON["t05"]
    a, b = frac["expected"]
    lost = {"'%d/%d; for Box 2 it is %d/%d' fails on t05" % (a, b, b - a, b): not fa(frac, "%d/%d; for Box 2 it is %d/%d" % (a, b, b - a, b)),
            "'%s. Bo is a %s.' fails on t09" % (right, other): not fa(lab, "%s. Bo is a %s." % (right, other))}
    P.append(("Пояснение с собственными числами или метками на итоговой строке может стоить зачёта при верном ответе. ", all(lost.values()),
              "a remark with numbers or labels of its own on the final line can cost a right answer (not so: %s)" % _wrong(lost)))

    # 8. a value given only approximately is no answer (fourth review, 2026-12-08: rule 7 of grader_reason.py)
    marks = ["approximately", "roughly", "about", "around", "nearly", "almost", "~", "≈", "or so"]      # the ones the paragraph quotes
    line_of = lambda m: "%d %s" % (v, m) if m == "or so" else "%s %d" % (m, v)
    approx = {"%r fails" % line_of(m): not fa(num, line_of(m)) for m in marks}
    approx.update({"a mark the paragraph does not quote ('circa %d') fails too - the '…'" % v: not fa(num, "circa %d" % v),
                   "in brackets behind the value, '%d (approx.)', fails" % v: not fa(num, "%d (approx.)" % v),
                   "(control) 'exactly %d' passes" % v: fa(num, "exactly %d" % v),
                   "(control) a mark on another number, '%d liters after about 5 minutes', passes" % v: fa(num, "%d liters after about 5 minutes" % v),
                   "(control) on a fraction test the exact fraction with its rounding, '9/19 ≈ 0.4737', passes on t05": fa(frac, "%d/%d ≈ %.4f" % (a, b, a / float(b))),
                   "... and the fraction itself marked, '≈ 9/19', fails": not fa(frac, "≈ %d/%d" % (a, b))})
    P.append(("Значение, названное лишь приблизительно, ответом не считается: «approximately 96», «about 96», «~96», «96 or so», «96 (approx.)» не "
              "засчитываются — по закрытым спискам слов и знаков, стоящих вплотную к значению (%s …); " % ", ".join(marks), all(approx.values()),
              "a value that carries a word or sign of approximation right next to it is no answer (not so: %s)" % _wrong(approx)))
    unsure = {"'maybe %d' passes" % v: fa(num, "maybe %d" % v), "'probably %d' passes" % v: fa(num, "probably %d" % v)}
    P.append(("слово неуверенности («maybe 96») зачёта не лишает, ", all(unsure.values()),
              "a word of uncertainty next to the one value does not fail the line (not so: %s)" % _wrong(unsure)))
    far = {"'%d, which is an approximation' passes" % v: fa(num, "%d, which is an approximation" % v),
           "'Roughly speaking the tank holds %d liters' passes" % v: fa(num, "Roughly speaking the tank holds %d liters" % v)}
    P.append(("а приближение, названное иначе («96, which is an approximation»), не распознаётся. ", all(far.values()),
              "an approximation worded outside the closed lists, or far from the value, is not seen (not so: %s)" % _wrong(far)))
    held_text("G_RSN_ONE", one, P)


def d6_fraction_value_and_form():
    """t05 (third report, finding 4; fourth review, 2026-12-08, finding 3.7.2): the prompt asks for a reduced
    fraction, and since the fourth review the grader takes the value as a fraction in lowest terms only (the
    test definition carries `lowest_terms`). The entry says which notations pass and which do not; its own
    text is held word for word, every notation computed here from the test's own answer. (Until that review
    this check was d6_fraction_is_compared_by_value: the value alone was graded.)"""
    t = REASON["t05"]
    a, b = t["expected"]
    lead = const("G_RSN")
    g = TD.REASON["t05"]["grading"]
    check(lead and g.startswith(lead), "t05: grading does not start with the common rule (G_RSN)")
    go = lambda line: grader_reason.grade_one(t, "Some working.\nFinal answer: %s" % line)[:2]
    frac, value = "%d/%d" % (a, b), a / float(b)
    unreduced, dec, pct = "%d/%d" % (2 * a, 2 * b), "%.4f" % value, "%.1f %%" % (100.0 * value)
    asked = {"the prompt says 'reduced fraction'": "reduced fraction" in t["prompt"], "the test carries lowest_terms": t.get("lowest_terms") is True}
    form = {"%s passes" % frac: go(frac)[0], "1/2 (another value) fails": not go("1/2")[0],
            "a fraction of two whole numbers WITH a common factor, %d/%d, fails" % (3 * a, 3 * b): not go("%d/%d" % (3 * a, 3 * b))[0],
            "a quotient that is not two whole numbers, %.1f/%.1f, fails" % (a / 2.0, b / 2.0): not go("%.1f/%.1f" % (a / 2.0, b / 2.0))[0]}
    other = {}
    for x in (unreduced, dec, pct):
        ok_x, why_x = go(x)
        other["%s fails, for its form ('in lowest terms' in the reason)" % x] = not ok_x and "in lowest terms" in why_x
    beside = ["%s = %s" % (unreduced, frac), "%s = %s" % (frac, dec)]
    next_to = {"«%s» passes" % x: go(x)[0] for x in beside}
    latex = chr(92) + "frac{%d}{%d}" % (a, b)
    tex = {"the LaTeX form passes": go(latex)[0],
           "... also behind a derivation with an intermediate fraction": bool(grader_reason.grade_one(t, "First 1/2, then %s.\nFinal answer: %s" % (frac, latex))[0]),
           "the LaTeX form of the unreduced fraction fails": not go(chr(92) + "frac{%d}{%d}" % (2 * a, 2 * b))[0]}
    bare = dict(t)
    bare.pop("lowest_terms", None)                          # the same test without the field: the value alone, as it was graded until 2026-12-08
    was = {"%s passes on the test without `lowest_terms`" % x: grader_reason.grade_one(bare, "Final answer: %s" % x)[0] for x in (unreduced, dec, pct)}
    held_text("reasoning t05, 'grading' after the common rule", g[len(lead):], [
        ("Сравнивается значение и — потому что условие просит несократимую дробь — запись: ", all(asked.values()),
         "the prompt asks for a reduced fraction and the test definition says so (not so: %s)" % _wrong(asked)),
        ("итоговая строка должна записать ответ дробью %s, двумя целыми числами без общего множителя. " % frac, all(form.values()),
         "the final line has to write the answer as %s, two whole numbers without a common factor (not so: %s)" % (frac, _wrong(form))),
        ("Несокращённая дробь (%s), десятичная запись (%s) и процент (%s) называют то же значение в другой записи и не засчитываются; "
         % (unreduced, dec, pct), all(other.values()), "an unreduced fraction, a decimal and a percentage fail for their form (not so: %s)" % _wrong(other)),
        ("рядом с %s они не мешают («%s», «%s»). " % ((frac,) + tuple(beside)), all(next_to.values()),
         "next to the reduced fraction another notation does no harm (not so: %s)" % _wrong(next_to)),
        ("LaTeX-запись дроби принимается наравне с %s. " % frac, all(tex.values()), "the LaTeX form of the fraction passes (not so: %s)" % _wrong(tex)),
        ("До 05.12.2026 такая запись не распознавалась, и вместо ответа оценивалась первая промежуточная дробь вывода; ", all(tex.values()),
         "(dated history; today the LaTeX form is read and an intermediate fraction is not graded in its place)"),
        ("с 06.12.2026 до четвёртой проверки (08.12.2026) сравнивалось только значение, и %s, %s и %s засчитывались — ни один сохранённый ответ "
         "так записан не был, и вердикты не изменились." % (unreduced, dec, pct), all(was.values()),
         "(dated history and a dated measurement; what can be seen today: without the field the three notations pass - not so: %s)" % _wrong(was))])


def d3_t07_does_not_claim_budget_robustness():
    import scoring
    e = TD.REASON["t07"]
    check("не решена ни одной из протестированных моделей и устойчива к росту бюджета токенов" not in e["full"],
          "t07: still claims 'unsolved and robust to the token budget'")
    check("повтор" in e["full"] and re.search(r"45[\s ]?000", e["full"]), "t07: the 45K-token retry is not mentioned")
    check("базов" in e["grading"], "t07: grading does not say that only the base attempt is scored")
    # The entry's own 'grading' text, word for word: the base attempt alone is scored (scoring.score_cell), with the
    # two budgets as scoring.py holds them.
    t, lead = REASON["t07"], const("G_RSN")
    grade = lambda r: grader_reason.grade_one(t, r["response"], r)
    done = {"ok_http": True, "eval_count": 50, "done_reason": "stop"}
    base_fail = dict(done, tier="reason3", response="Final answer: %s" % (t["expected"] + 1))
    base_pass = dict(done, tier="reason3", response="Final answer: %s" % t["expected"])
    retry_fail = dict(done, tier="reason3_big", response="Final answer: %s" % (t["expected"] + 1))
    retry_pass = dict(done, tier="reason3_big", response="Final answer: %s" % t["expected"])
    lost, kept = scoring.score_cell([base_fail, retry_pass], grade), scoring.score_cell([base_pass, retry_fail], grade)
    base_only = {"a failed base attempt with a passing retry scores 0": lost["frac"] == 0.0 and not lost["passed"],
                 "a passed base attempt with a failing retry scores 1": kept["frac"] == 1.0 and kept["passed"]}
    shown = {"the passing retry is reported beside the score (retry = True)": lost["retry"] is True,
             "the failing retry is reported beside the score (retry = False)": kept["retry"] is False}
    spaced = lambda n: "{:,}".format(n).replace(",", " ")
    b_base, b_retry = scoring.budget({"tier": "reason3"}), scoring.budget({"tier": "reason3_big"})
    held_text("reasoning t07, 'grading' after the common rule", e["grading"][len(lead):] if lead and e["grading"].startswith(lead) else e["grading"], [
        _numeric_piece(t, ". "),
        ("В балл идёт только базовая попытка (%s токенов); " % spaced(b_base or 0), bool(b_base) and all(base_only.values()),
         "only the base attempt is scored, budget %s (not so: %s)" % (b_base, _wrong(base_only))),
        ("результат повтора с бюджетом ~%s токенов показывается отдельно и в балл не входит " % spaced(int(round((b_retry or 0) / 1000.0)) * 1000),
         bool(b_retry) and all(shown.values()) and all(base_only.values()),
         "the retry, budget %s, is reported apart and does not enter the score (not so: %s)" % (b_retry, _wrong(shown))),
        ("(правило базовой попытки, scoring.py).", callable(getattr(scoring, "score_cell", None)), "the rule is scoring.score_cell")])
    # The page prints the version of the scoring rules from scoring.PROTOCOL_VERSION above the tables. Until
    # 2026-12-07 this entry printed "(протокол v2, scoring.py)" next to it, two versions after v2. A version in
    # words is looked for as a version word or a number within 40 characters of "протокол..." / "protocol":
    # "протокол v2", "протокол версии 2", "версия 3 протокола", "v3.0 протокола", "protocol version 2" (until the
    # review of that day only the first form was looked for). The spellings below pin what the pattern reads.
    word = r"(?:[Пп]ротокол\w*|[Pp]rotocol\w*)"
    version = r"(?i)(?<![\w.])v\.?\s?\d|верси\w*\s+\d|version\s+\d"

    def names_a_version(text):
        for m in re.finditer(word, text):
            around = text[max(0, m.start() - 40):m.end() + 40]
            if re.search(version, around) or re.match(r"\s+\d", text[m.end():]):
                return True
        return False
    for said, expect in (("(протокол v2, scoring.py)", True), ("(правило базовой попытки, протокол версии 2, scoring.py)", True),
                         ("версия 3 протокола", True), ("v3.0 протокола", True), ("scoring protocol version 3", True), ("Protocol v3.0", True),
                         ("протокол 3", True), ("(правило базовой попытки, scoring.py)", False), ("по протоколу подсчёта (scoring.py)", False)):
        check(names_a_version(said) == expect, "(the pattern of this check) %r should %sbe read as a protocol version in words" % (said, "" if expect else "not "))
    named = sorted("%s/%s" % (suite, tid) for suite, d in TD.DESCRIPTIONS.items() for tid, x in d.items() for text in x.values()
                   if isinstance(text, str) and names_a_version(text))
    check(not named, "a description names a version of the scoring protocol in words (the page takes it from scoring.py): %s" % ", ".join(named))


# ================================================================================ E. known stale claims
def e1_claims_that_were_true_before_the_audit():
    """Each line is a sentence the descriptions carried after the tests had changed (found by the
    reviews of 2026-12-05). They are covered by the checks above too; listed here by name so that a
    reader sees what 'stale' looked like."""
    stale = (("coding", "t01_lis", "(7 assert"),
             ("coding", "t10_html_clock", "(script, setinterval, id=\"clock\", gethours, style)"),
             ("coding", "t10_html_clock", "блок style"),
             ("coding", "t12_expr_eval", "на отсутствие eval(/exec(/__import__"),
             ("text", "t04_format_rules", "may, oled)"),
             ("text", "t05_multihop_qa", "по подстроке"),
             ("text", "t07_ner_roundtrip", "все 5 сущностей"),
             ("reason", "t08", "последняя из {nurse,pilot,chef,actor} в ответе"),
             ("reason", "t09", "последнее из {knight,knave}"),
             ("reason", "t10", "ответ должен содержать 'brit'"))
    for suite, tid, phrase in stale:
        text = " ".join(TD.DESCRIPTIONS[suite][tid].values())
        check(phrase not in text, "%s/%s still says: %s" % (suite, tid, phrase))


def _in_order(name):                    # a1, a2, ..., b1, b1b, b2, ..., b9, b10, b11, c1, ...
    m = re.match(r"([a-e])(\d+)([a-z]?)_", name)
    return m.group(1), int(m.group(2)), m.group(3)


ALL = [globals()[k] for k in sorted((k for k, v in globals().items() if re.match(r"[a-e]\d+[a-z]?_", k) and callable(v)),
                                    key=_in_order)]


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    failed, busy, skipped = [], [], []
    for fn in ALL:
        if WTF_ABSENT and fn.__name__ in WTF_CHECKS:
            skipped.append(fn.__name__)
            print("SKIP  %s: the optional external set is not here (tests_wtf.json)" % fn.__name__)
            continue
        try:
            fn()
            print("PASS  %s" % fn.__name__)
        except HostBusy as e:   # nothing was measured: reported apart, and the run still does not count as passed
            busy.append(fn.__name__)
            print("BUSY  %s: %s" % (fn.__name__, str(e)[:400]))
        except Exception as e:  # a check that raises anything has failed
            failed.append(fn.__name__)
            print("FAIL  %s: %s: %s" % (fn.__name__, type(e).__name__, str(e)[:4000]))
        sys.stdout.flush()
    print("\n%d/%d passed  (descriptions: %s)" % (len(ALL) - len(failed) - len(busy) - len(skipped), len(ALL), DESC_PATH))
    print("graders: grader.py ANSWER_BLOCK_RULE=%r MAX_CODE_CANDIDATES=%r"
          % (getattr(grader, "ANSWER_BLOCK_RULE", "(absent: any-block)"), grader.MAX_CODE_CANDIDATES))
    if skipped:
        print("SKIP: the optional external set is not here (tests_wtf.json: third-party material that is not in the "
              "public repository). %d check(s) were not run: %s. The %d WTF entries of the descriptions (%s) were "
              "compared with nothing." % (len(skipped), ", ".join(skipped), len(WTF_ENTRIES_LEFT_OUT),
                                          ", ".join(WTF_ENTRIES_LEFT_OUT)))
    if busy:
        print("NOT MEASURED - host too busy: " + ", ".join(busy) + "  (re-run; this is not a verdict)")
    if failed:
        print("FAILED: " + ", ".join(failed))
    if failed or busy:
        return 1
    print("selftest_descriptions OK" + (" - every check that can run without the external set passed" if skipped else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
