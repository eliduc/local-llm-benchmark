"""Regression tests for the aggregation layer: master_table.py, build_combined.py, build_report.py.

    python -B selftest_aggregate.py

Everything runs on a synthetic corpus in a temp directory with a FAKE grader (the verdict is
spelled out in the response text), so the tests do not depend on the real graders or the real
corpus and never touch the published files. Each test pins one finding of the 2026-12-05 audit;
where the old rule is cheap to restate, the test also asserts that the fixture really tells the
old rule from the new one (a fixture both rules agree on would prove nothing).

  A  scoring protocol v2      base attempt only; retries reported, never counted        (#4)
  B  coding vs WTF            score = the 32 base tasks; WTF separate                   (#6.1)
  C  unfinished marker        exact token cap on the SCORED row, not 98% of the longest (#4d)
  D  tie groups / Wilson      "54-58", label order, no tok/s; 95% interval              (#6, #7)
  E  cache + pool             key = test x row x grader; crash isolation; timeouts      (#17, #14)
  F  --out-dir                a trial run does not overwrite the published matrix       (#17)
  G  page build               unregistered model fails the build; no suite = unranked   (#6.4)
  H  page JS (needs node)     I = mean pass fraction; ties; family collapse in the      (#6, #6.2)
                              integral table and in the matrices
  I  legacy PDF               build_report.py reads the same protocol-v2 cells
  J  models_meta.json         the real registry: six late registrations, the family map  (#6.4, #6.2)
  K  gen_okf.py               reads the page's scores row by row, checked against the page data
                              (until the second review this section followed a 3-sample cell
                              through CSV, cells, page and PDFs; such rows now stop every builder)

Integration pass 2026-12-06 (what the first round left open across file ownership):
  C2 stop kinds               a lost cell says cap / length / aborted (scoring.stop_kind); "hit the
                              token limit" is never printed on anything else
  D2 speed conditions         tok/s is shown with the GPU placement it was measured on, where recorded
  M  study guard              results_study_*.jsonl, study-stamped rows and mixed sampling arms can
                              never enter the aggregation
  N  cache rule               a slow / timed-out FAIL is cached only after it was re-measured
  L  consumers                score_tags.py and per_cell.py score through scoring.score_cell; the
                              dead June builders exit instead of printing best-of numbers;
                              gen_okf.py reads fractional scores and checks them against the page

Repair after the review of 2026-12-06:
  M  one table, one sampler setting   every row generated under another sampler setting than the
                              tables' is refused - also a model re-run completely under it (the
                              first guard accepted that, and the row stood unmarked among the rest)
  G  the sampling sentence    the page says how many generations a cell is from the data, and names
                              the rows registered as measured under other conditions
  S  study figures            study_table.py recomputes the 2026-12-05 study from its stored rows;
                              the table METHODOLOGY.md prints must be what it gives. The last check
                              of S uses the REAL study rows and the REAL graders (about a minute);
                              it is skipped with a visible note where the study files are absent
  P  the document             METHODOLOGY.md against the code it describes

Second review, 2026-12-06 (the auditor's second list):
  D3 interval of I            the 95% interval is an interval for the weighted score itself
                              (MT.integral_interval, the page's integralCI): contains I at every
                              weight setting, moves with the weights, equals the suite's Wilson
                              interval when one suite has weight 1 (finding 1)
  M2 sampler guard            a row filed as the tables' setting that RECORDS another temperature
                              (meta.temp) stops the load; run_conditions models are exempt (finding 3)
  M3 one generation per cell  a corpus row with a sample index stops the load, the coding build and
                              the page build; a cell mixing the two layouts is a message, never a
                              traceback (finding 4)
  K2 multi-sample cells       ... are scored by the tools that own them: the fraction, and speed /
                              tokens as the MEDIAN over all scored samples, not the first that passed
  H2 family switch            with "collapse families" on, the matrices count every family once,
                              like the integral table (suggestion 5)
  T  summary_table.py         METHODOLOGY.md 4.5 is derived from the data and checked against it
                              (finding 5); the last check uses the REAL published data

Repair after the review of that pass, 2026-12-06:
  P2 v2 checkers              METHODOLOGY 2.1 names the v2 checkers that score through
                              scoring.score_cell - all five since the text checker joined them
                              (it averaged every stored row until 2026-12-06) - and what it says
                              of the text checker's command line is run against that command line;
                              2.13 says where the v2 runners write the label of the no-sampler arm
                              (agentic: meta.sampling, if the harness reads the labels as its arm;
                              on its own it writes `vendor` in meta.sampling, no meta.sampling_label)
                              and that sampled / no-sampler runs go to results_study_* by themselves
  G2 placement tag            neither the page nor the PDF says the runner records the GPU placement
                              "since protocol v2": they say who writes meta.devices and how many
                              rows of THIS build carry it (finding 2 outside the document)
  T2 what fails the 4.5 check a changed text / reasoning grader does; a changed coding grader alone
                              is a note until master_table.py is re-run - as the document now says
  P3 protocol version         section 7 and section 3.1 state one rule for when the version changes
  M4 sampler guard, hardened  a `sampling` value that is not a text, two sampling fields that
                              disagree, a temperature recorded under meta.sampler_temperature (or
                              a name no runner writes), a `meta` that is not an object: each stops
                              the load with a message
  H3 family switch            the line next to the switch says when the matrices and the integral
                              table can print different places (GPU-memory slider lowered)
  R  runner copies            the runner scripts in the benchmark directory are the files listed in
                              _staging_runners_v2\\SHA256SUMS.txt (second list, suggestion 2)

Integration pass after the third report, 2026-12-07 (what crossed file ownership in that round):
  L  version in words         the help text of score_tags.py and the usage text of per_cell.py name
                              scoring.PROTOCOL_VERSION; neither file spells a version out
  S  vendor_card              study_table.py reads the third label of the no-sampler arm as that arm
  P2b one arm                 the words the document says the agentic harness reads as one arm are the
                              words the harness lists (asked of the harness, no longer typed here)
  P6 the document             what that pass added to METHODOLOGY.md, against the code: a sample number
                              that is not whole; the vendor card and the one-setting rule (MIXED_LABELS);
                              the stamp of a row (meta.runner_set / runner_lib); the reasoning grader's
                              added rules and the table of its deliberate differences from the v2.0
                              reasoning checker (both are asked); the closed list of t04; LauncherError
                              and --jobs 1; the four facts of section 8 (read from the instance sets and
                              the agentic harness); the order of the two commands that regenerate 4.5
     review of that pass      four sentences of the document were wrong and no check saw it; each is now
                              tied to what it is about: where the published reasoning grader and the
                              v2.0 checker differ, in BOTH directions (the document counted "three
                              places"; in three shapes the published grader is the stricter one); what
                              scoring.py does with a count or a budget that is not a whole number (three
                              things, not "reads the row as finished"); the defects of 3.3 as the review
                              measured them (a case split passed for its FIRST value); and what
                              selftest_descriptions.py holds - six altered descriptions are put through
                              it and each has to fail. Also new: the WTF runners and an annulled task
                              (2.2), study_table.py keeping the labels of one arm apart (2.13), the
                              number of grading processes without --jobs, two decimal places and the
                              percent sign next to a fraction (2.9)

Documents pass after the fourth external review, 2026-12-08 (review 3.1: statements read off ONE pair of
instance sets had been written down, and checked here, as properties of the generators; the next live seed
made them false):
  P6 section 8, the seed      no task of a live set has the prompt of its public instance, in any of the five
                              suites, and the constants that would exempt a task family are empty in the five
                              generators - both hold for every live seed by construction. (Before: a list of
                              nine coding prompts, compared with the two files.)
     section 8, sizes         a large long-context prompt lies in the corridor its generator enforces (from the
                              generator's constants); the ranges the document quotes as measured are held
                              against the PUBLIC set only. (Before: 58,900 to 59,900 over the two sets on file.)
     section 8, the rest      the container flags of the agentic harness; a recorded budget that is not positive
                              is a damaged row in the five checkers (what scoring.py does with one: next block)
  P  2.13, the runner set     the document names no state of the set on the GPU machine any more: it points to the
                              receipt DEPLOYED_gpu_host.json and to the RECEIPT line of selftest_runner_deploy.py
     2.13, vendor cards       entries for real models exist: the document says that the file is the list, and
                              that no row labelled vendor_card exists, exactly while both are so
A season rotation (a new live seed, gen.py --live in the five suites) changes none of the files these checks
compare the document with in a way a check depends on: no check and no sentence is true of one live seed only.

The token budget a row records, 2026-12-08 (finding 3.4 of the fourth review: three v2.0 checkers took a recorded -1 for
the budget and called every such row "cut at the cap"; scoring.py read the rows of the published tables the same way):
  C3 what a budget is         a positive whole number below 10**12. scoring.budget never returns a recorded -1, 0, "-1",
                              -1.0, 10**12, 10**400 or "abc", nothing stands in for it, and such a row is never "cap"
  M6 load_rows                refuses such a row by name - under any of the three fields, a retry too, a registered
                              run_conditions model too; a budget of 1e400 in the file is a message, not an OverflowError
  G / T                       the page build and the summary stop on such a row in a text or a reasoning file
  P6 section 8, 2.6, 5        the document states the rule where the reading of rows is described, says what is still
                              read differently (a damaged token COUNT), and counts where the corpus rows get their budget
  P3 section 3                one subsection for every version of scoring.PROTOCOL_HISTORY after the first; 3.5 files
                              this step as the minor version v4.1
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

# Check names hold Russian words and typographic dashes. With stdout redirected to a file or a pipe
# on a cp1252 console (Git Bash without PYTHONUTF8) print() raised UnicodeEncodeError part-way
# through the run, so the documented command did not finish there.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

BENCH = os.path.dirname(os.path.abspath(__file__))
if BENCH not in sys.path:
    sys.path.insert(0, BENCH)
import scoring                     # noqa: E402
import master_table as MT          # noqa: E402

PY = sys.executable
FAILED = []


def check(cond, name):
    print(("  ok    " if cond else "  FAIL  ") + name)
    if not cond:
        FAILED.append(name)
    return cond


# The fake grader. Same file serves as grader.py, grader_text.py and grader_reason.py.
FAKE_GRADER = r'''
import os, time
def grade_one(test, response, row=None):
    if "CRASH" in response:
        raise RuntimeError("boom")
    if row is None:
        return False, "row was not passed"
    if "MASKED" in response:
        # grader.py reports the reason of the LAST code block it tried: a block that hit the time
        # limit under load can hide behind another block's "AssertionError". Only the time shows it.
        mark = os.path.join(test["flaky_dir"], "masked_" + str(row.get("model")))
        if not os.path.exists(mark):
            open(mark, "w").close()
            time.sleep(1.5)
            return False, "AssertionError"
        return True, "ok"
    if "FLAKY" in response:
        # first call = the pool is busy: report the time limit; the quiet re-run passes
        mark = os.path.join(test["flaky_dir"], "seen_" + str(row.get("model")))
        if not os.path.exists(mark):
            open(mark, "w").close()
            return False, "timeout>60s"
        return True, "ok"
    if "HANG" in response:
        return False, "timeout>60s"
    return ("PASS" in response), "cwd=" + os.getcwd()
'''


# The real test ids (build_report.py groups its columns by them); the definitions are fake.
BASE_IDS = ["t01_lis", "t02_lru", "t03_fix_bsearch", "t04_roman", "t05_parse_logs", "t06_sql_nth_salary",
            "t07_rate_limiter", "t08_refactor", "t09_fix_failing_test", "t10_html_clock", "t11_regex_match",
            "t12_expr_eval", "t13_lfu_cache", "t14_median_sorted", "t15_sql_streak", "t16_min_window",
            "t17_dijkstra", "t18_longest_inc_path", "t19_decode_ways", "t20_sql_hierarchy", "t21_pricing",
            "t22_graph", "t23_leap", "t24_tokenizer", "t25_memoize", "t26_sudoku", "t27_skyline",
            "t28_text_justify", "t29_max_flow", "t30_word_break2", "t_longctx_early", "t_longctx_late"]
WTF_IDS = ["wtf_a_mincut", "wtf_b_window", "wtf_c_descents", "wtf_d_adjswap", "wtf_e_evenrows"]


def row(model, tid, resp, tier="new", ev=100, budget=20000, **kw):
    r = {"tier": tier, "model": model, "test_id": tid, "ok_http": True, "tok_s": kw.pop("tok", 50.0),
         "eval_count": ev, "total_s": 1.0, "response": resp, "meta": {"num_predict": budget}}
    r.update(kw)
    return r


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def make_fixture(root):
    """A complete miniature benchmark: 32 base coding tasks + 5 WTF, 2 text tests, 2 reasoning tests."""
    data, code = os.path.join(root, "data"), os.path.join(root, "code")
    os.makedirs(data)
    os.makedirs(code)
    flaky = os.path.join(root, "flaky")
    os.makedirs(flaky)
    for name in ("grader.py", "grader_text.py", "grader_reason.py"):
        with open(os.path.join(code, name), "w", encoding="utf-8") as fh:
            fh.write(FAKE_GRADER)
    base, wtf = list(BASE_IDS), list(WTF_IDS)            # only the ids are borrowed from the real suite
    for i, f in enumerate(MT.TESTFILES):
        ids = base if i == 0 else (wtf if f == "tests_wtf.json" else [])
        with open(os.path.join(code, f), "w", encoding="utf-8") as fh:
            json.dump({"tests": [{"id": t, "flaky_dir": flaky} for t in ids]}, fh)
    for f, ids in (("tests_text.json", ["x1", "x2"]), ("tests_reason3.json", ["r1", "r2"])):
        with open(os.path.join(code, f), "w", encoding="utf-8") as fh:
            json.dump({"tests": [{"id": t} for t in ids]}, fh)

    rows = []

    def all_base(model, fail=(), skip=()):
        for t in base:
            if t not in skip:
                rows.append(row(model, t, "FAIL" if t in fail else "PASS"))

    t1, t2, t3 = base[0], base[1], base[2]
    # alpha: perfect base, 1 of 5 WTF
    all_base("alpha")
    for i, t in enumerate(wtf):
        rows.append(row("alpha", t, "PASS" if i == 0 else "FAIL", budget=150000))
    # beta: t1 lost AT the cap, then rescued by a larger-budget retry -> must stay 31/32
    all_base("beta", skip=(t1,))
    rows.append(row("beta", t1, "FAIL", ev=20000))
    rows.append(row("beta", t1, "PASS", tier="new_big", ev=3000, budget=60000))
    for t in wtf[:2]:                                    # ... and was given 2 of the 5 WTF tasks
        rows.append(row("beta", t, "FAIL", budget=150000))
    # gamma: t2 a finished wrong answer 6 tokens under the cap (Qwen-4 t27: 19994 of 20000);
    #        t3 plainly wrong in 500 tokens, and its RETRY ran to the 60000 cap
    all_base("gamma", skip=(t2, t3))
    rows.append(row("gamma", t2, "FAIL", ev=19994))
    rows.append(row("gamma", t3, "FAIL", ev=500))
    rows.append(row("gamma", t3, "FAIL", tier="new_big", ev=60000, budget=60000))
    # delta: the model was benchmarked twice (two base rows, no sample index): the first draw counts
    all_base("delta", skip=(t1,))
    rows.append(row("delta", t1, "FAIL"))
    rows.append(row("delta", t1, "PASS"))
    # eps: the stand failed first (no answer), then a real answer arrived -> that one is the base attempt
    all_base("eps", skip=(t1,))
    rows.append(row("eps", t1, "ERROR: timeout", ev=0, ok_http=False))
    rows.append(row("eps", t1, "PASS"))
    # flaky / hang / crash: grader-side effects
    all_base("flaky", skip=(t1,))
    rows.append(row("flaky", t1, "FLAKY PASS"))
    all_base("hang", skip=(t1,))
    rows.append(row("hang", t1, "HANG"))
    all_base("crash", skip=(t1,))
    rows.append(row("crash", t1, "CRASH"))
    all_base("masked", skip=(t1,))
    rows.append(row("masked", t1, "MASKED PASS"))
    # partial: only 20 of the 32 base tasks (a run in progress)
    all_base("partial", skip=tuple(base[20:]))
    # codeonly: never ran text or reasoning
    all_base("codeonly", fail=(t1, t2))
    # a model family: base row + derivative
    all_base("fam-base")
    all_base("fam-deriv", fail=(t1,))
    # zeta / eta: same score as beta (31/32) - a three-way tie; eta is much faster
    all_base("zeta", fail=(t3,))
    for t in base:
        rows.append(row("Eta", t, "FAIL" if t == t3 else "PASS", tok=900.0))
    # --- 2026-12-06: the other two ways a generation can stay unfinished (beta is the token cap)
    # abort: the engine gave up mid-generation - text came back, but no token statistics and no
    #        stop reason (29 corpus rows; each ends in a run of one repeated character)
    all_base("abort", skip=(t1,))
    rows.append(row("abort", t1, "FAIL FAIL aaaaaaaaaaaaaaaaaaaaaaaa", ev=None))
    # lengthy: the engine itself reported done_reason "length", below the recorded budget
    all_base("lengthy", skip=(t1,))
    rows.append(row("lengthy", t1, "FAIL", ev=9000, done_reason="length"))
    # --- runs that record their GPU placement (meta.devices, written by the v2 runners)
    for t in base:      # one card; the first cell records no speed at all
        rows.append(row("devone", t, "PASS", tok=(None if t == t1 else 80.0), meta={"num_predict": 20000, "devices": "1"}))
    for t in base:      # both cards
        rows.append(row("devtwo", t, "PASS", tok=40.0, meta={"num_predict": 20000, "devices": "0,1"}))
    for i, t in enumerate(base):   # half the cells on one card, half on two: one mean would mix two conditions
        rows.append(row("devmix", t, "PASS", tok=(80.0 if i % 2 else 40.0),
                        meta={"num_predict": 20000, "devices": "1" if i % 2 else "0,1"}))
    write_jsonl(os.path.join(data, "results_new.jsonl"), rows)

    full = ["alpha", "beta", "gamma", "delta", "eps", "flaky", "hang", "crash", "masked", "partial",
            "fam-base", "fam-deriv", "zeta", "Eta", "abort", "lengthy", "devone", "devtwo", "devmix"]
    trows, rrows = [], []
    for m in full:
        trows += [row(m, "x1", "PASS", tier="text", budget=16000), row(m, "x2", "PASS", tier="text", budget=16000)]
        rrows += [row(m, "r1", "PASS", tier="reason3"), row(m, "r2", "PASS", tier="reason3")]
    # reasoning: beta loses r2 at the cap and passes it on the 45k retry (the t07 pattern)
    rrows = [r for r in rrows if not (r["model"] == "beta" and r["test_id"] == "r2")]
    rrows.append(row("beta", "r2", "FAIL", tier="reason3", ev=20000))
    rrows.append(row("beta", "r2", "PASS", tier="reason3_big", ev=30000, budget=45056))
    write_jsonl(os.path.join(data, "results_text.jsonl"), trows)
    write_jsonl(os.path.join(data, "results_reason3.jsonl"), rrows)

    models = full + ["codeonly"]
    meta = {"canon": {m: m.lower() for m in models},
            "label": {m.lower(): m for m in models},
            "vram": {m.lower(): 10 + i for i, m in enumerate(models)},
            "family": {"_about": "note", "fam": {"label": "Fam", "base": ["fam-base"], "derivatives": ["fam-deriv"]}}}
    meta["vram"]["devone"] = 10.5      # a fractional VRAM value must read the same in the matrices and in the page data
    with open(os.path.join(data, "models_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh)
    return data, code, base, wtf, meta


def run(args, **kw):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run([PY, "-B"] + args, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=env, **kw)


# ============================================================================== A B C D (pure)

def test_pure():
    print("A  the scoring protocol, %s (scoring.score_cell through MT.score_rows)" % scoring.PROTOCOL_VERSION)
    tests = {"t": {"id": "t"}}

    def grade(test, r):
        return ("PASS" in r["response"]), "x"

    def one(rows):
        return MT.score_rows(tests, {("m", "t"): rows}, grade).get("m", {}).get("t")

    rescued = [row("m", "t", "FAIL", ev=20000), row("m", "t", "PASS", tier="new_big", ev=3000, budget=60000)]
    c = one(rescued)
    best_of = any(grade(None, r)[0] for r in rescued)                 # the pre-audit rule
    check(best_of is True and c["f"] == 0, "retry pass does not raise the score (old best-of said PASS)")
    check(c["rt"] is True and c["tr"] is True, "retry pass is reported on the cell (rt) and the base cut-off too (tr)")
    c = one([row("m", "t", "PASS"), row("m", "t", "FAIL", tier="new_big", budget=60000)])
    check(c["f"] == 1 and c["rt"] is False, "a failed retry does not lower a passing base attempt")
    c = one([row("m", "t", "FAIL"), row("m", "t", "PASS")])
    check(c["f"] == 0, "second un-indexed base row is a duplicate draw, not a second chance")
    c = one([row("m", "t", "FAIL", sample=1), row("m", "t", "PASS", sample=2), row("m", "t", "PASS", sample=3)])
    check(abs(c["f"] - 2 / 3) < 1e-9 and c["k"] == 3, "indexed samples give a pass FRACTION (2/3), not a best-of")
    check(one([row("m", "t", "PASS", tier="new_big", budget=60000)]) is None,
          "a cell with retry rows only is not a cell (the base test was never run)")
    c = one([row("m", "t", "ERROR: timeout", ev=0, ok_http=False), row("m", "t", "PASS")])
    check(c["f"] == 1, "stand failure followed by a real answer: the answer is the base attempt")
    c = one([row("m", "t", "ERROR: timeout", ev=0, ok_http=False)])
    check(c is not None and c["f"] == 0, "attempted-but-empty cell is a failed cell, not a missing one")
    old_two_arg = MT.make_grade(lambda test, resp: ("PASS" in resp, "two-arg"))
    new_row_arg = MT.make_grade(lambda test, resp, row=None: (row is not None, "row"))
    check(old_two_arg({}, row("m", "t", "PASS"))[0] and not old_two_arg.takes_row, "make_grade still drives a two-argument grader")
    check(new_row_arg({}, row("m", "t", "x"))[0] and new_row_arg.takes_row, "make_grade passes row= to a contract-2 grader")

    print("B  coding score = base tasks; WTF separate")
    base = ["b%d" % i for i in range(32)]
    wtf = ["wtf_a", "wtf_b", "wtf_c", "wtf_d", "wtf_e"]
    check(all(MT.is_wtf(t) for t in wtf) and not any(MT.is_wtf(t) for t in base), "is_wtf splits the two sets")
    def cell(f, sk=None, rt=None, tr=None, dev=None, tok=10.0):
        return {"f": f, "k": 1, "tr": bool(sk) if tr is None else tr, "sk": sk, "rt": rt, "tok": tok, "ev": 100,
                "dev": dev, "n": 1, "why": ""}
    with_wtf = {t: cell(1) for t in base}
    with_wtf.update({"wtf_a": cell(1), "wtf_b": cell(0), "wtf_c": cell(0)})
    without = {t: cell(1) for t in base}
    a, b = MT.summarize(with_wtf, base), MT.summarize(without, base)
    w = MT.summarize(with_wtf, wtf)
    old_a, old_b = sum(c["f"] for c in with_wtf.values()), sum(c["f"] for c in without.values())
    check(old_a == 33 and old_b == 32 and a["passes"] == b["passes"] == 32,
          "a WTF pass does not lift the coding score (old raw count: 33 vs 32)")
    check((w["passes"], w["attempted"], w["n"]) == (1, 3, 5), "WTF is its own number: 1 passed, 3 attempted, of 5")
    part = MT.summarize({t: cell(1) for t in base[:20]}, base)
    check(part["complete"] is False and part["attempted"] == 20, "20 of 32 tasks is an incomplete suite (unranked), not 20/20")

    print("C  unfinished = exact cap on the scored row")
    near = row("m", "t", "FAIL", ev=19994)
    check(19994 >= 20000 * 0.98 and not scoring.is_truncated(near),
          "19994 of 20000 is a natural stop (the old 98% rule called it unfinished)")
    c = one([near])
    check(c["tr"] is False, "... and the cell carries no cut-off marker")
    rows = [row("m", "t", "FAIL", ev=500), row("m", "t", "FAIL", tier="new_big", ev=60000, budget=60000)]
    longest = max(rows, key=lambda r: r["eval_count"])                # the old rule looked at the LONGEST attempt
    check(longest["eval_count"] >= 0.98 * longest["meta"]["num_predict"] and one(rows)["tr"] is False,
          "a retry that hit its cap does not make a quick wrong base answer 'unfinished'")
    s = MT.summarize({"a": cell(0, "cap"), "b": cell(0), "c": cell(1, tr=True), "d": cell(0, "aborted", rt=True),
                      "e": cell(0, "cap+length")}, ["a", "b", "c", "d", "e"])
    check(s["unfin"] == 3 and s["rescued"] == 1, "unfin counts LOST unfinished cells only; rescued counts lost cells a retry passes")
    check(s["unfin_kinds"] == {"cap": 2, "length": 1, "aborted": 1},
          "... and says how many of each kind (a two-kind multi-sample cell is counted under both)")
    # a multi-sample cell that is partly lost: its PASSING sample ran on to the cap (tr), the lost one finished by itself.
    # Counting "unfinished" from the tr flag would print *1 after the score of a model whose lost answer was simply wrong.
    part_tr = MT.score_rows({"t": {}}, {("m", "t"): [row("m", "t", "PASS", ev=20000, sample=1), row("m", "t", "FAIL", ev=500, sample=2)]},
                            lambda t, r: ("PASS" in r["response"], ""))["m"]["t"]
    s2 = MT.summarize({"a": cell(0, "cap"), "f": part_tr}, ["a", "f"])
    check(part_tr["tr"] is True and part_tr["f"] == 0.5 and s2["unfin"] == 1 and s2["unfin_kinds"] == {"cap": 1},
          "unfin follows the stop kind of the LOST samples, not the tr flag: a half-passed cell whose lost sample finished is not counted")

    print("C2 why a lost generation is unfinished: scoring.stop_kind of the scored attempt")
    cap = row("m", "t", "FAIL", ev=20000)
    ab = row("m", "t", "FAIL aaaaaaaaaaaaaaaa", ev=None)              # text, no token statistics, no stop reason
    ln = row("m", "t", "FAIL", ev=9000, done_reason="length")
    check(scoring.stop_kind(cap) == "cap" and scoring.stop_kind(ab) == "aborted" and scoring.stop_kind(ln) == "length",
          "(fixture: scoring.stop_kind tells the three kinds apart)")
    check(one([cap]).get("sk") == "cap" and one([ab]).get("sk") == "aborted" and one([ln]).get("sk") == "length",
          "a lost cell carries its kind: token cap / engine abort / engine 'length'")
    check(one([ab])["tr"] is True and one([ln])["tr"] is True,
          "... both of the new kinds ARE unfinished (tr) - with one label for tr the page called them 'cut at the token limit'")
    check(one([row("m", "t", "FAIL", ev=500)]).get("sk", "?") is None and one([near]).get("sk", "?") is None,
          "a finished wrong answer has no stop kind - also 6 tokens under its cap")
    c = one([row("m", "t", "PASS", ev=20000)])
    check(c["f"] == 1 and c["tr"] is True and c.get("sk", "?") is None,
          "a PASSED cell that ran on to its cap is not 'lost and unfinished'")
    c = one([row("m", "t", "PASS", ev=20000, sample=1), row("m", "t", "FAIL", ev=500, sample=2)])
    check(c["f"] == 0.5 and c["tr"] is True and c.get("sk", "?") is None,
          "multi-sample: the kind comes from the LOST samples (here the lost one finished; tr alone would mark it as cut)")
    c = one([row("m", "t", "FAIL", ev=20000, sample=1), row("m", "t", "FAIL aaaaaaaa", ev=None, sample=2), row("m", "t", "PASS", sample=3)])
    check(c.get("sk") == "cap+aborted", "multi-sample: two lost samples of different kinds are both named")
    c = one([row("m", "t", "", ev=20000)])
    check(c["f"] == 0 and c.get("sk") == "cap", "an EMPTY answer after the whole budget went into reasoning is 'cap', not an unexplained fail")
    c = one([row("m", "t", "ERROR: timeout", ev=0, ok_http=False)])
    check(c["f"] == 0 and c.get("sk", "?") is None, "a failure of the test stand is not an unfinished generation")
    marks = [MT._mark(one([r])) for r in (cap, ln, ab, row("m", "t", "FAIL"), row("m", "t", "PASS"))]
    check(marks == ["~", "|", "!", ".", "P"], "console table: ~ token cap, | engine length, ! engine abort, . finished and wrong")

    # ---- C3: what a recorded budget is (fourth review, 2026-12-08). Three v2.0 checkers had taken a recorded
    # meta.num_predict of -1 for the budget, so that every such row was "cut at the cap" (0 >= -1); scoring.budget
    # had the same pattern. A recorded value that is no positive whole number below 10**12 is not a budget.
    print("C3 a token budget is a positive whole number below 10**12; anything else a row records is not compared with as a cap")
    NOT_BUDGETS = (-1, 0, "-1", -1.0, 10 ** 12, 10 ** 400, "abc")
    BKEYS = ("num_predict", "n_predict", "max_tokens")
    odd = lambda bad, ev=50, resp="FAIL", key="num_predict": dict(row("m", "t", resp, ev=ev), meta={key: bad})

    def old_budget(r):                       # scoring.budget as it stood until 2026-12-08 (for a row that is no retry)
        for key in BKEYS:
            v = r["meta"].get(key)
            if v:
                try:
                    return int(v)
                except (TypeError, ValueError):
                    pass
        return {"new": 20000, "text": 16000, "reason3": 20000}.get(r["tier"])
    check(old_budget(odd(-1)) == old_budget(odd("-1")) == old_budget(odd(-1.0)) == -1 and 0 >= old_budget(odd(-1))
          and old_budget(odd(0)) == old_budget(odd("abc")) == 20000 and old_budget(odd(10 ** 400)) == 10 ** 400,
          "(the old reading: a recorded -1 WAS the budget, so a row of 0 tokens had 'reached its cap'; 0 and a text were passed over "
          "and the 20,000 of the tier stood in; 10**400 was a budget)")
    check(all(scoring.as_budget(b) is None and scoring.budget(odd(b, key=k)) is None for b in NOT_BUDGETS for k in BKEYS),
          "scoring.budget never returns a recorded -1, 0, '-1', -1.0, 10**12, 10**400 or 'abc' (under num_predict, n_predict or "
          "max_tokens) - and not the default of the row's tier in its place: such a row has no budget")
    check(all(scoring.stop_kind(odd(b, ev, key=k)) is None and not scoring.is_truncated(odd(b, ev, key=k))
              for b in NOT_BUDGETS for k in BKEYS for ev in (1, 50, 20000, 10 ** 9))
          and all(scoring.stop_kind(odd(b, 0)) == "aborted" and scoring.stop_kind(dict(odd(b), done_reason="length")) == "length" for b in NOT_BUDGETS),
          "... so nothing is compared with it as a cap: such a row is never 'cap', whatever its token count; it is still 'aborted' "
          "(text, zero tokens, no stop reason) or 'length' when the row says so")
    c, c_pass = one([odd(-1)]), one([odd(-1, resp="PASS")])
    check(c["f"] == 0 and c["tr"] is False and c.get("sk", "?") is None and MT._mark(c) == "." and c_pass["f"] == 1 and c_pass["tr"] is False,
          "a cell scored on such a row carries no cut-off marker (old: every one of them, a 50-token answer too, was 'cut at the token cap')")
    check(scoring.budget(dict(odd(20000), meta={"num_predict": 20000, "max_tokens": -1})) is None
          and scoring.budget(dict(odd(20000), meta={"num_predict": "abc", "max_tokens": 20000})) is None
          and "meta.max_tokens = -1" in (scoring.budget_problem(dict(odd(20000), meta={"num_predict": 20000, "max_tokens": -1})) or ""),
          "one recorded value that is no budget is enough: a readable number in another of the three fields does not stand in either")
    check(all(scoring.budget(odd(b)) == 20000 and scoring.budget_problem(odd(b)) is None and scoring.stop_kind(odd(b, 20000)) == "cap"
              and scoring.stop_kind(odd(b, 19999)) is None for b in (20000, 20000.0, "20000"))
          and scoring.budget(odd(None)) == 20000 and scoring.budget_problem(odd(None)) is None
          and scoring.budget_problem({"tier": "new"}) is None and scoring.budget_problem({"tier": "new", "meta": None}) is None,
          "a budget written as an int, as a float without a fraction or as digits in a text is read as before; a row that records "
          "none (null, or no meta at all) has no problem and gets the budget of its tier")

    print("D2 speed is shown with its conditions (meta.devices where the runner recorded it)")
    check(MT.devices_of({"meta": {"devices": "0, 1"}}) == "0,1" and MT.devices_of({"meta": {"devices": "1"}}) == "1"
          and MT.devices_of({"meta": {"gpus": "RTX 5080 + RTX 5090"}}) is None and MT.devices_of({}) is None,
          "placement is read from meta.devices only; the old hard-coded meta.gpus label is not a placement")
    check(one([row("m", "t", "PASS", meta={"num_predict": 20000, "devices": "1"})]).get("dev") == "1"
          and one([row("m", "t", "PASS")]).get("dev", "?") is None, "the cell carries the placement of its scored attempt, None when not recorded")
    s = MT.summarize({"a": cell(1, dev="1", tok=80.0), "b": cell(1, dev="0,1", tok=40.0), "c": cell(1, tok=20.0),
                      "d": cell(1, dev="1", tok=None)}, ["a", "b", "c", "d"])
    check(s["devs"] == ["0,1", "1", "?"] and s["by_dev"] == {"0,1": 40.0, "1": 80.0, "?": 20.0},
          "a model's speed is kept per placement: one card 80, two cards 40, unrecorded 20 - not only one mean")
    check(MT.n_devices("1") == 1 and MT.n_devices("0,1") == 2 and MT.n_devices("?") is None and MT.n_devices(None) is None,
          "n_devices: one card, two cards, unknown")

    print("D  tie groups and Wilson interval")
    rs = [{"l": "zed", "s": 0.9, "tok": 999}, {"l": "Alpha", "s": 0.9, "tok": 1}, {"l": "mid", "s": 0.9, "tok": 500},
          {"l": "top", "s": 1.0, "tok": 5}, {"l": "low", "s": 0.5, "tok": 5}]
    out = MT.rank_groups(rs, lambda r: r["s"], lambda r: r["l"])
    check([r["l"] for r in out] == ["top", "Alpha", "mid", "zed", "low"], "a tie is ordered by label, not by tok/s")
    check([MT.fmt_pos(r["pos"]) for r in out] == ["1", "2-4", "2-4", "2-4", "5"], "tied rows share one position group (2-4)")
    out = MT.rank_groups([{"l": "a", "s": (0.9 + 1.0 + 0.9) / 3}, {"l": "b", "s": (1.0 + 0.9 + 0.9) / 3}],
                         lambda r: r["s"], lambda r: r["l"])
    check(out[0]["pos"] == (1, 2) == out[1]["pos"], "scores equal up to float summation order are one group")
    lo, hi = MT.wilson(30, 32)
    check(abs(lo - 0.7985) < 5e-4 and abs(hi - 0.9827) < 5e-4, "Wilson 30/32 = [79.85%, 98.27%] (the audit's figure)")
    lo, hi = MT.wilson(48, 52)
    check(abs(lo - 0.818) < 1e-3 and abs(hi - 0.970) < 1e-3, "Wilson 48/52 = [81.8%, 97.0%]")
    lo, hi = MT.wilson(10, 10)
    check(abs(lo - 0.722) < 1e-3 and abs(hi - 1.0) < 1e-12 and hi <= 1.0, "Wilson 10/10 = [72.2%, 100%]")
    check(MT.wilson(0, 0) == (0.0, 1.0), "Wilson with no cells is the whole range, not a crash")

    print("D3 the 95% interval is an interval for the weighted score I itself (second review, finding 1)")
    third = 1 / 3

    def ii(c, t, r, kc=third, kt=third, kr=third):
        return MT.integral_interval([(kc, c, 32), (kt, t, 10), (kr, r, 10)])

    # the audit's example, Spark-X2.6-4B on the page of 2026-12-06: 13/32, 9/10, 9/10
    I, lo, hi = ii(13, 9, 9)
    old_lo, old_hi = MT.wilson(13 + 9 + 9, 52)                        # what the page printed next to I
    check(abs(I - 0.7354) < 1e-4 and not (old_lo <= I <= old_hi) and abs(old_hi - 0.718) < 1e-3,
          "(the defect: I = 0.735 lies OUTSIDE the pooled Wilson interval 46-72% of 31/52 that was printed next to it)")
    check(lo <= I <= hi and abs(lo - 0.583) < 1e-3 and abs(hi - 0.804) < 1e-3,
          "equal weights: the interval of I is [0.583, 0.804] and contains I = 0.735")
    I2, lo2, hi2 = ii(13, 9, 9, 0.9, 0.05, 0.05)
    check(lo2 <= I2 <= hi2 and abs(I2 - 0.4556) < 1e-4 and abs(lo2 - lo) > 0.1 and old_lo == MT.wilson(31, 52)[0],
          "weights 90/5/5: I moves to 0.456 and the interval moves with it (the pooled one did not move at all)")
    I3, lo3, hi3 = ii(13, 9, 9, 1.0, 0.0, 0.0)
    wl, wu = MT.wilson(13, 32)
    check(abs(I3 - 13 / 32) < 1e-12 and abs(lo3 - wl) < 1e-12 and abs(hi3 - wu) < 1e-12,
          "weights 100/0/0: the interval IS the coding suite's own Wilson interval; the suites at weight 0 contribute nothing")
    check(ii(13, 9, 9, 1.0, 0.0, 0.0) == ii(13, 0, 10, 1.0, 0.0, 0.0),
          "... whatever the model scored in them")
    I4, lo4, hi4 = ii(32, 10, 10)                                     # a perfect model: nothing above 1
    check(I4 == 1.0 and hi4 == 1.0 and 0.8 < lo4 < 1.0, "a model with every suite perfect: [%.3f, 1.000], the upper bound is I itself" % lo4)
    I5, lo5, hi5 = ii(0, 10, 9)                                       # a zero suite next to a perfect one
    check(lo5 <= I5 <= hi5 and 0 <= lo5 and hi5 <= 1 and abs(I5 - (0 + 1 + 0.9) / 3) < 1e-12,
          "a model with a zero suite and a perfect suite: I = %.3f inside [%.3f, %.3f]" % (I5, lo5, hi5))
    I6, lo6, hi6 = ii(0, 0, 0)
    check(I6 == 0.0 and lo6 == 0.0 and 0 < hi6 < 0.2, "a model with nothing passed: [0, %.3f], the lower bound is I itself" % hi6)
    grid = [(c, t, r, w) for c in (0, 1, 13, 16, 30.5, 31, 32) for t in (0, 5, 9, 10) for r in (0, 5, 9, 10)
            for w in ((third, third, third), (0.9, 0.05, 0.05), (0.05, 0.9, 0.05), (0.5, 0.5, 0.0), (0.0, 0.0, 1.0), (0.01, 0.0, 0.99))]
    bad = [g for g in grid for I, lo, hi in [ii(g[0], g[1], g[2], *g[3])] if not (0.0 <= lo <= I <= hi <= 1.0)]
    check(not bad, "0 <= lo <= I <= hi <= 1 for %d combinations of scores and weights (a fractional score included)" % len(grid))
    pooled_out = sum(1 for g in grid if g[3][0] == third and g[3][2] == third
                     for I in [ii(g[0], g[1], g[2])[0]] for a, b in [MT.wilson(g[0] + g[1] + g[2], 52)] if not (a <= I <= b))
    check(pooled_out > 0, "(the same grid under the old pooled interval: I outside it in %d cases at equal weights alone)" % pooled_out)
    check(abs(MT.effective_n([(third, 32), (third, 10), (third, 10)]) - 38.92) < 0.01 and MT.effective_n([(1, 32), (0, 10), (0, 10)]) == 32,
          "the effective number of cells behind I at equal weights is 38.9, not 52; with one suite at weight 1 it is that suite's size")

    print("K2 speed and tokens of a multi-sample cell: the median over all scored samples")
    s3 = [row("m", "t", "PASS", sample=1, tok=200.0, ev=100), row("m", "t", "FAIL", sample=2, tok=50.0, ev=9000),
          row("m", "t", "FAIL", sample=3, tok=60.0, ev=8000)]
    c = one(s3)
    first_pass = next(r for r in s3 if "PASS" in r["response"])        # what the cell reported until 2026-12-06
    check(first_pass["tok_s"] == 200.0 and c["tok"] == 60.0 and c["ev"] == 8000 and abs(c["f"] - 1 / 3) < 1e-9,
          "one fast passing sample and two slow lost ones: the cell reports 60 tok/s and 8000 tokens (median of all three), "
          "not the 200 tok/s / 100 tokens of the sample that happened to pass")
    c = one([row("m", "t", "PASS", sample=1, tok=100.0, ev=10), row("m", "t", "PASS", sample=2, tok=None, ev=30)])
    check(c["tok"] == 100.0 and c["ev"] == 20, "a sample without a recorded speed is left out of the median; an even count takes the middle")
    c = one([row("m", "t", "PASS", sample=1, meta={"num_predict": 20000, "devices": "1"}),
             row("m", "t", "PASS", sample=2, meta={"num_predict": 20000, "devices": "0,1"})])
    c1 = one([row("m", "t", "PASS", sample=1, meta={"num_predict": 20000, "devices": "1"}),
              row("m", "t", "PASS", sample=2, meta={"num_predict": 20000, "devices": "1"})])
    check(c.get("dev", "?") is None and c1.get("dev") == "1",
          "samples of one cell on two GPU placements carry no placement tag (one median over two conditions); on one placement they do")
    c = one([row("m", "t", "PASS", tok=77.0, ev=123)])
    check(c["tok"] == 77.0 and c["ev"] == 123 and c["k"] == 1, "a single-sample cell (every cell of the published tables) reports its own row, as before")

    # ---------------------------------------------------------------- third report of the auditor, 2026-12-06
    print("V  protocol version: two components, taken from scoring.py everywhere (third report, error 3)")
    hist = scoring.PROTOCOL_HISTORY
    check(re.match(r"^v\d+\.\d+$", scoring.PROTOCOL_VERSION) is not None and hist[-1][0] == scoring.PROTOCOL_VERSION
          and all(re.match(r"^v\d+\.\d+$", v) and re.match(r"^\d{4}-\d{2}-\d{2}$", d) and len(w) > 20 for v, d, w in hist)
          and [v for v, _, _ in hist] == sorted({v for v, _, _ in hist}, key=lambda v: [int(x) for x in v[1:].split(".")]),
          "scoring.PROTOCOL_VERSION is 'v<major>.<minor>' and is the last entry of scoring.PROTOCOL_HISTORY; the history is in "
          "ascending order, each entry with a date and a reason (old: the one word 'v2' for every rule set since 2026-12-05)")
    check(MT.protocol_date() == hist[-1][1] and MT.protocol_date(hist[0][0]) == hist[0][1] and MT.protocol_date("v0.0") == ""
          and MT.protocol_major("v3.0") == "v3" and MT.protocol_major("v2.1") == MT.protocol_major("v2.0"),
          "master_table reads the date of a version from that history, and tells the major component (stored verdicts moved) from the minor")

    print("X  an annulled test is graded, shown, and counted nowhere (third report, question 17)")
    ann = MT.annulment
    check(ann({"id": "t", "annulled": {"date": "2026-12-06", "reason": "the prompt omits a rule"}}) == {"date": "2026-12-06", "reason": "the prompt omits a rule"}
          and ann({"id": "t", "annulled": {"reason": " defect "}}) == {"date": "", "reason": "defect"},
          "annulment(): the record {date, reason}; the date may be absent, the reason may not")
    check(all(ann(t) is None for t in ({}, {"annulled": None}, {"annulled": False}, None)),
          "... null, false or no field: not annulled (every test of the corpus until the flag is written)")

    def ann_refused(v):
        try:
            ann({"id": "tX", "annulled": v})
        except MT.DefinitionError as e:
            return "'tX'" in str(e) and '"reason"' in str(e)
        return False
    odd = [True, "false", "no", " defect ", "", "  ", {}, {"date": "2026-12-06"}, {"reason": ""}, {"reason": "  "}, {"reason": 7},
           {"date": 20261206, "reason": "r"}, 1, 0, ["r"]]
    not_refused = [v for v in odd if not ann_refused(v)]
    check(not not_refused and issubclass(MT.DefinitionError, MT.StudyDataError),
          "... and nothing else is read as either (repair after the review of 2026-12-07): true, a text - \"false\" and \"no\" too -, an "
          "empty object, an object without a reason, a reason or a date that is not a text, a number, a list each stop the build with "
          "MT.DefinitionError, which names the test and the documented form (old: true, any non-empty text and {} annulled the test "
          "without a word)%s" % ("".join("\n      NOT refused: %r" % (v,) for v in not_refused)))
    tdefs = {"a": {"id": "a"}, "b": {"id": "b", "annulled": {"date": "d", "reason": "r"}}, "c": {"id": "c", "annulled": {"reason": "x"}}}
    check(MT.annulled_tests(tdefs) == {"b": {"date": "d", "reason": "r"}, "c": {"date": "", "reason": "x"}} and list(MT.annulled_tests(tdefs, ["c", "a", "b"])) == ["c", "b"],
          "annulled_tests(): the annulled ones of a suite, in the order asked for")
    plain, flagged = {"id": "t", "prompt": "p", "cases": [1, 2]}, {"id": "t", "prompt": "p", "cases": [1, 2], "annulled": {"date": "d", "reason": "r"}}
    check(MT.test_hash(plain) == MT.test_hash(flagged) and MT.test_hash(plain) != MT.test_hash(dict(plain, prompt="q")),
          "annulling a test does not change its identity in the verdict cache (the graders grade it as before, so no row is sent "
          "through the sandbox again); a changed prompt still does")

    print("O  a generation that used more tokens than the table allows a task is marked (third report, error 5)")
    ob = MT.over_budget
    check(ob([row("m", "t", "PASS", ev=23492)], 20000) is True and ob([row("m", "t", "PASS", ev=20000)], 20000) is False
          and ob([row("m", "t", "PASS", ev=19999)], 20000) is False and ob([row("m", "t", "PASS", ev=None)], 20000) is False
          and ob([row("m", "t", "PASS", ev=999999)], None) is False,
          "over_budget(): 23,492 tokens against a table budget of 20,000 is over; exactly the budget, fewer, no count, or no table budget is not")
    june = {"tier": "llamacpp_Q6K_128K_Q8KV", "model": "m", "test_id": "t", "ok_http": True, "tok_s": 44.0, "eval_count": 23492, "response": "PASS"}
    c = MT.score_rows(tests, {("m", "t"): [june]}, grade, table_budget=20000)["m"]["t"]
    c_cb = MT.score_rows(tests, {("m", "t"): [june]}, grade, table_budget=lambda tid: None)["m"]["t"]
    check(scoring.budget(june) is None and scoring.stop_kind(june) is None and c["f"] == 1 and c.get("ob") is True and c.get("sk") is None,
          "(the June row: no meta block, no recorded budget, 23,492 tokens, passed) -> the cell carries ob = True next to its verdict "
          "(old: nothing in the cell said that the generation needed more tokens than the table's budget)")
    check(c_cb.get("ob") is False and one([row("m", "t", "PASS", ev=23492)]).get("ob") is False,
          "... and only where the caller names a table budget: a callable that returns None (WTF), or no budget at all, marks nothing")
    check(MT.TABLE_BUDGET == {"coding": scoring._DEFAULT_BUDGET["new"], "text": scoring._DEFAULT_BUDGET["text"], "reason": scoring._DEFAULT_BUDGET["reason3"]},
          "the table budgets (20,000 / 16,000 / 20,000) are the default budgets scoring.py assumes for the three suites")
    s = MT.summarize({"a": dict(c), "b": cell(0), "c": dict(cell(0), ob=True)}, ["a", "b", "c"])
    check(s.get("over") == 2 and s.get("over_passed") == 1, "summarize() counts the cells over the table budget, and how many of them passed")
    check(MT._mark(c) == "+" and MT._mark(dict(c, ob=False)) == "P", "console table: + = passed with more tokens than the table's budget allows")

    print("U  run_conditions: a registered exception may be UNRANKED (third report, error 5)")
    rrc = MT.read_run_conditions
    got = rrc({"run_conditions": {"_about": "note", "old": " a text note ", "new": {"note": "what differed", "unranked": True},
                                  "plain": {"note": "listed, ranked"}, "empty": "", "nonote": {"unranked": True}, "bad": 7,
                                  "falsy": {"note": "x y z", "unranked": False}, "null": {"note": "n", "unranked": None}}})
    check(got == {"old": {"note": "a text note", "unranked": False}, "new": {"note": "what differed", "unranked": True},
                  "plain": {"note": "listed, ranked", "unranked": False}, "falsy": {"note": "x y z", "unranked": False},
                  "null": {"note": "n", "unranked": False}},
          "read_run_conditions(): an entry is the note alone or {note, unranked}; only `unranked: true` unranks; an entry without a "
          "note registers nothing; keys starting with '_' are comments")

    def rrc_refused(v):
        try:
            rrc({"run_conditions": {"k9": {"note": "what differed", "unranked": v}}})
        except MT.DefinitionError as e:
            return "'k9'" in str(e) and "must be true or false" in str(e)
        return False
    not_refused = [v for v in ("true", "yes", "false", 1, 0, [True], {}) if not rrc_refused(v)]
    check(not not_refused,
          "... and `unranked` written as anything but true / false stops the build (repair after the review of 2026-12-07): \"true\" as a "
          "text, \"yes\", 1, a list - MT.DefinitionError names the entry (old: read as NOT unranked without a word, so a row the registry "
          "meant to take out of the ranking kept its place)%s" % ("".join("\n      NOT refused: %r" % (v,) for v in not_refused)))
    check(rrc({}) == {} and rrc({"run_conditions": []}) == {} and rrc(None) == {}, "... and a registry without the section, or with a damaged one, registers nobody")

    print("M5 sampler guard: a SENT top-p / top-k other than what the engine's runner sends (third report, error 7.1)")
    sp = MT.sent_problem
    oll = lambda **m: {"meta": dict({"ollama": "0.40.21", "temp": 0.2}, **m)}
    lcp = lambda **m: {"meta": dict({"engine": "llama.cpp", "temp": 0.2}, **m)}
    probe = {"meta": {"temp": 0.2, "top_p": 0.95}}                                   # the auditor's probe: no engine, no `sampling` field
    check(MT.sampling_arm(probe) == "protocol" and MT.temp_problem(probe) == (False, None),
          "(the hole: a row recording temperature 0.2 next to top-p 0.95 is filed as the tables' setting and passes the temperature check)")
    check(bool(sp(probe)) and "top-p of 0.95" in sp(probe) and "meta.top_p" in sp(probe) and "no engine" in sp(probe),
          "sent_problem(): that row records a sent top-p no runner sends (old: accepted)")
    check(MT.TABLE_SENT == {"ollama": {"top_p": None, "top_k": None}, "llama.cpp": {"top_p": 0.9, "top_k": 40}},
          "the tables' setting, per engine: Ollama sends neither top-p nor top-k; llama.cpp sends top-p 0.9 and top-k 40")
    check(MT.row_engine(oll()) == "ollama" and MT.row_engine(lcp()) == "llama.cpp" and MT.row_engine({"meta": {"engine": "Ollama"}}) == "ollama"
          and MT.row_engine({}) is None and MT.row_engine({"meta": {"temp": 0.2}}) is None,
          "row_engine(): meta.engine, or meta.ollama (the version string of the 8,959 Ollama rows of the corpus); nothing else names an engine")
    ok_rows = [{}, {"meta": None}, oll(), lcp(), oll(top_p="not sent", top_k="not sent"), oll(top_p="model default", top_k="model default"),
               oll(top_p="engine default", top_k=" Not Sent "), oll(top_p="", top_k="  "),
               oll(top_p=None), lcp(top_p=0.9, top_k=40), lcp(top_p="0.9", top_k="40"), lcp(top_p=0.9, top_k=40.0),
               lcp(top_p=0.9, top_k=40, options={"top_p": 0.9, "top_k": 40, "temperature": 0.2}), {"meta": {"engine": "vllm", "temp": 0.2}},
               lcp(top_p=0.9, top_k=40, sampler_top_p=0.9, sampler_top_p_source="sent", sampler_top_k=40, sampler_top_k_source="sent"),
               oll(top_p="not sent", sampler_top_p=0.95, sampler_top_p_source="package", sampler_top_k=20, sampler_top_k_source="package"),
               oll(top_p="not sent", sampler_top_p=0.9, sampler_top_p_source="engine-documented"),
               {"meta": {"temp": 0.2, "top_p": "not sent", "top_k": "not sent"}}, {"meta": {"temp": 0.2, "top_p": 0.9, "top_k": 40}}]
    check(all(sp(r) is None for r in ok_rows),
          "passes: no record at all (every corpus row); 'not sent' / 'engine default' / 'model default' on Ollama (case and blanks "
          "ignored; an empty text records nothing); 0.9 and 40 on llama.cpp, as numbers or numeric texts, also repeated in a nested "
          "record; a value in force that came from the package or the engine's defaults - whatever it is; an engine-less row that "
          "records what one of the two runners sends; a row of an unknown engine that records nothing about top-p / top-k")
    bad = [(oll(top_p=0.9), "the ollama runner sends no top-p"), (oll(top_k=40), "the ollama runner sends no top-k"),
           (oll(top_p="0.95"), "top-p of 0.95"), (lcp(top_p=0.95, top_k=40), "the llama.cpp runner sends top-p 0.9"),
           (lcp(top_p=0.9, top_k=20), "the llama.cpp runner sends top-k 40"), (lcp(top_p="not sent"), "that no top-p was sent"),
           (lcp(top_k="model default"), "that no top-k was sent"),
           (oll(top_p="not sent", sampler_top_p=0.8, sampler_top_p_source="sent"), "meta.sampler_top_p"),
           ({"top_p": 0.95}, "(top_p)"), ({"meta": {"top_k": 20}}, "top-k of 20"),
           ({"meta": {"top_p": 0.9, "top_k": "not sent"}}, "neither runner sends that combination"),
           (oll(top_p=True), "cannot be read"), (lcp(top_k=[40]), "cannot be read"), (oll(top_p={"v": 0.9}), "cannot be read"),
           (lcp(top_p=float("nan"), top_k=40), "top-p of nan")]
    wrong = [(r, need, sp(r)) for r, need in bad if not (sp(r) and need in sp(r))]
    check(not wrong, "refused, each with what the engine's runner sends: any sent top-p / top-k on Ollama; another number, or 'not sent', on "
                     "llama.cpp; a number no runner sends, or a mix of the two instructions, on a row without an engine; a value the "
                     "v2 runners mark as sent (meta.sampler_top_p with source 'sent'); a boolean, a list, an object, NaN%s"
          % ("".join("\n      NOT refused as expected: %r -> %r (wanted %r)" % w for w in wrong[:5])))
    # ---- repair after the review of 2026-12-07: a text float() cannot parse was filed under "the field was not sent"
    texts = ["0,95", "0.95 (sent)", "sent: 0.95", ".95f", "twenty", "0.9 0.95", "default", "none", "n/a", "not sent!"]
    open_texts = [(t, e) for t in texts for e, mk_ in (("ollama", oll), ("llama.cpp", lcp), ("no engine", lambda **m: {"meta": dict({"temp": 0.2}, **m)}))
                  for f in ("top_p", "top_k") if not (sp(mk_(**{f: t})) and "cannot be read" in sp(mk_(**{f: t})) and repr(t)[1:-1] in sp(mk_(**{f: t})))]
    check(not open_texts and MT.NOT_SENT_TEXTS == ("not sent", "engine default", "model default"),
          "a text that is neither a number nor one of the three markers the runners write for a field they did not send is UNREADABLE "
          "and refuses the row on either engine and without one: '0,95' (a decimal comma), '0.95 (sent)', 'sent: 0.95', '.95f', "
          "'twenty' (old: each was read as 'not sent', so the row passed on Ollama and without an engine)%s"
          % ("".join("\n      NOT refused: %r on %s" % x for x in open_texts[:6])))
    nested = [(oll(sent={"top_p": 0.95}), "meta.sent.top_p"), (oll(options={"top_k": 40}), "meta.options.top_k"),
              ({"options": {"top_p": 0.9}, "meta": {"ollama": "0.40.21"}}, "(options.top_p)"), ({"sent": {"top_k": 20}, "meta": {"temp": 0.2}}, "(sent.top_k)"),
              (lcp(top_p=0.9, top_k=40, sent={"top_p": 0.8}), "meta.sent.top_p"), (oll(topP=0.9), "meta.topP"), (oll(**{"top-k": 40}), "meta.top-k"),
              (oll(**{"Top K": "0,4"}), "cannot be read")]
    wrong = [(r, need, sp(r)) for r, need in nested if not (sp(r) and need in sp(r))]
    check(not wrong and MT.SENT_CONTAINERS == ("sent", "options")
          and all(MT._sent_field(k) == f for k, f in (("top_p", "top_p"), ("topP", "top_p"), ("TOP-K", "top_k"), ("Top K", "top_k")))
          and all(MT._sent_field(k) is None for k in ("sampler_top_p", "top", "topper", "min_p", "temperature", None, 7)),
          "the record is also read one level down (meta.sent.top_p, meta.options.top_k, a top-level options / sent object) and under "
          "other spellings of the name (topP, top-k); meta.sampler_top_p is not such a name - it is the value in force (old: neither was "
          "looked at)%s" % ("".join("\n      NOT refused as expected: %r -> %r (wanted %r)" % w for w in wrong[:5])))
    other = [{"meta": {"engine": "vllm", "temp": 0.2, "top_p": 0.9, "top_k": 40}}, {"meta": {"engine": "vllm", "top_p": "not sent"}},
             {"meta": {"engine": "MLX", "top_k": 40}}]
    check(all(sp(r) and "names the engine" in sp(r) and "two engines only" in sp(r) for r in other),
          "a row that names an engine the tables have no runner for and records anything about a sent top-p / top-k is refused: there is "
          "no instruction to hold the record against (old: read as a row without an engine, so 'vllm' with 0.9 and 40 passed as llama.cpp)")
    # ---- second repair after the review of 2026-12-07: the marker next to a value in force (meta.sampler_<field>_source).
    #      Only "sent" was read; "card" - a vendor-card value the runner PUT INTO THE REQUEST - and a marker worded any
    #      other way were taken for a value that had not been sent: the fail-open reading again, one field further on.
    src = lambda mk_, f, v, s, **m: mk_(**dict({"sampler_" + f: v, "sampler_%s_source" % f: s}, **m))
    card = [(src(oll, "top_p", 0.95, "card"), "top-p of 0.95"), (src(oll, "top_k", 20, " Card "), "top-k of 20"),
            (src(lcp, "top_p", 0.8, "card", top_p=0.9, top_k=40), "the llama.cpp runner sends top-p 0.9"),
            (src(oll, "top_p", None, "card"), "cannot be read"), (src(oll, "top_p", "not sent", "sent"), "cannot be read")]
    wrong = [(r, need, sp(r)) for r, need in card if not (sp(r) and need in sp(r) and "meta.sampler_top_" in sp(r))]
    check(not wrong and MT.SOURCE_SENT == ("sent", "card"),
          "a value in force marked 'card' was put into the request by the runner (a vendor-card value) and is a SENT value like one "
          "marked 'sent': refused on Ollama, and on llama.cpp when it is not 0.9 / 40; a marker that says 'sent' next to no number "
          "cannot be read (old: 'card' was not looked at, so top-p 0.95 from a card passed on Ollama)%s"
          % ("".join("\n      NOT refused as expected: %r -> %r (wanted %r)" % w for w in wrong[:5])))
    odd = ["request", "Sent by runner", "sent!", "yes", "0.95", "vendor_declared", True, 1, ["sent"], {"v": "sent"}]
    not_refused = [(s, e) for s in odd for e, mk_ in (("ollama", oll), ("llama.cpp", lcp), ("no engine", lambda **m: {"meta": dict({"temp": 0.2}, **m)}))
                   for f in ("top_p", "top_k")
                   if not (sp(src(mk_, f, 0.95, s)) and "cannot be read" in sp(src(mk_, f, 0.95, s)) and "meta.sampler_%s_source" % f in sp(src(mk_, f, 0.95, s)))]
    inherited = [src(oll, "top_p", 0.95, s) for s in ("package", "engine", "engine-documented", "unknown", " Package ", "ENGINE-DOCUMENTED")]
    no_marker = [oll(sampler_top_p=0.95), oll(sampler_top_p=0.95, sampler_top_p_source=None), oll(sampler_top_k=20, sampler_top_k_source="  ")]
    check(not not_refused and all(sp(r) is None for r in inherited + no_marker)
          and MT.SOURCE_INHERITED == ("package", "engine", "engine-documented", "unknown"),
          "a source marker that is none of the six the runners write - 'request', 'Sent by runner', 'yes', a boolean, a list - cannot be "
          "read and refuses the row, naming the marker; the four markers of an inherited value pass whatever the value is, and so does "
          "a value in force with no marker at all (old: every marker but 'sent' was read as 'not sent')%s"
          % ("".join("\n      NOT refused: source %r on %s" % x for x in not_refused[:6])))
    # the six markers are the ones repro_meta.ps1 documents - read from the script, so that a seventh cannot be added there unnoticed
    rm_path = os.path.join(BENCH, "repro_meta.ps1")
    if os.path.exists(rm_path):
        rm_src = open(rm_path, encoding="utf-8-sig", errors="replace").read()
        blk = re.search(r"#\s+meta\.sampler_<name>_source\s+(.*?)\n# presence_penalty", rm_src, re.S)
        documented = sorted(set(re.findall(r'^#\s+(?:meta\.sampler_<name>_source\s+)?"([a-z-]+)"\s', "#   meta.sampler_<name>_source   " + blk.group(1), re.M))) if blk else []
        check(documented == sorted(MT.SOURCE_SENT + MT.SOURCE_INHERITED),
              "the markers master_table reads are the ones repro_meta.ps1 documents for meta.sampler_<name>_source: %s (the script lists: %s)"
              % (", ".join(sorted(MT.SOURCE_SENT + MT.SOURCE_INHERITED)), ", ".join(documented) or "nothing found"))
    else:
        print("  SKIP  repro_meta.ps1 is not next to this script - the source markers were not compared with it")


# ============================================================================== E F (cache, pool, out-dir)

def test_build(root, data, code, base, wtf):
    print("E  master_table.build: pool, cache, crash isolation, timeout confirmation")
    cache = os.path.join(root, "cache.json")
    kw = dict(bench=data, code_dir=code, jobs=2, cache_path=cache, slow_fail_s=1.0)
    try:
        res = MT.build(**kw)
    except Exception as e:      # the fixture holds a row on which the grader raises (audit #14)
        check(False, "a grader that raises on ONE row does not abort the run (MT.build raised %s: %s)" % (type(e).__name__, e))
        return None
    M = {m: rec["cells"] for m, rec in res["models"].items()}
    st = res["stats"]
    sm = lambda m: MT.summarize(M[m], base)
    t1, t2, t3 = base[0], base[1], base[2]
    check(res["protocol"] == scoring.PROTOCOL_VERSION and res["base"] == base and res["wtf"] == wtf and res.get("annulled") == {},
          "result carries the protocol version of scoring.py (%s) and the base / WTF split; nothing is annulled in this fixture" % scoring.PROTOCOL_VERSION)
    check(sm("alpha")["passes"] == 32 and MT.summarize(M["alpha"], wtf)["passes"] == 1, "alpha: 32/32 base, WTF 1/5 kept apart")
    check(sm("beta")["passes"] == 31 and M["beta"][t1]["rt"] is True and M["beta"][t1]["tr"] is True,
          "beta: retry-rescued cell stays lost (31/32), marked rt + tr")
    check(sm("gamma")["passes"] == 30 and sm("gamma")["unfin"] == 0, "gamma: 19994/20000 and a capped RETRY are not 'unfinished'")
    check(sm("delta")["passes"] == 31, "delta: duplicate base row does not rescue the cell")
    check(sm("eps")["passes"] == 32, "eps: transport error then answer -> pass")
    check(sm("partial")["complete"] is False, "partial: incomplete suite")
    check(M["alpha"][t1]["why"].startswith("cwd=") and os.path.normcase(M["alpha"][t1]["why"][4:]) not in
          (os.path.normcase(os.getcwd()), os.path.normcase(BENCH), os.path.normcase(data)),
          "graders run in a private working directory, not in the corpus directory")
    check("row was not passed" not in json.dumps(M), "every grade_one call received row= (contract 2)")
    check(M["crash"][t1]["f"] == 0 and len(st["crashed"]) == 1 and st["crashed"][0][:2] == ["crash", t1],
          "a grader crash fails ONE cell and is reported; the other %d rows are graded" % (st["rows"] - 1))
    check(M["flaky"][t1]["f"] == 1 and M["hang"][t1]["f"] == 0,
          "a timeout seen under load is re-run quietly: flaky passes, a real timeout stays failed")
    check(M["masked"][t1]["f"] == 1,
          "a SLOW fail is re-run too (a timed-out code block hidden behind a later block's reason)")
    check(st["rechecked"] == 3 and st["overturned"] == 2, "exactly the 3 suspect verdicts were re-checked, 2 overturned")
    check(MT.is_suspect((0, False, "timeout>60s", 0.1, False)) and MT.is_suspect((0, False, "AssertionError", MT.SLOW_FAIL_S, False))
          and not MT.is_suspect((0, False, "AssertionError", 1.0, False)) and not MT.is_suspect((0, True, "ok", 99.0, False))
          and not MT.is_suspect((0, False, "grader-crash: timeout", 99.0, True)),
          "suspect = a FAIL with a time limit in its reason or a long run; never a pass, never a crash")
    check(not MT.is_suspect((0, False, "missing ['one of setinterval|settimeout|requestanimationframe']", 0.1, False))
          and MT.is_suspect((0, False, "AssertionError [timeout in block 2 of 4]", 0.1, False)),
          "'settimeout' quoted in t10's structural reason is not a time limit; '[timeout in block 2 of 4]' is")
    check(st["graded"] == st["rows"] and st["cached"] == 0, "cold run grades every needed row")
    n_dup = 1   # delta's second base row is never graded: the protocol does not look at it
    n_rows = sum(1 for _ in open(os.path.join(data, "results_new.jsonl"), encoding="utf-8"))
    check(st["rows"] == n_rows - n_dup - 1, "surplus duplicate rows and unusable rows are not executed")

    res2 = MT.build(**kw)
    st2 = res2["stats"]
    check(st2["graded"] == 1 and st2["cached"] == st["rows"] - 1 and len(st2["crashed"]) == 1,
          "warm run: everything from the cache except the crashed row, which is tried again")
    check({m: r["cells"] for m, r in res2["models"].items()} == M, "cached verdicts reproduce the cold result exactly")

    # the key is (test definition, stored row, grader source) - change each one in turn
    tf = os.path.join(code, MT.TESTFILES[0])
    blob = json.load(open(tf, encoding="utf-8"))
    blob["tests"][5]["changed"] = True
    json.dump(blob, open(tf, "w", encoding="utf-8"))
    st3 = MT.build(**kw)["stats"]
    n_models_full = sum(1 for m in M if base[5] in M[m])
    check(st3["graded"] == n_models_full + 1, "editing ONE test definition regrades exactly that test's rows")
    rf = os.path.join(data, "results_new.jsonl")
    lines = open(rf, encoding="utf-8").read().splitlines()
    r0 = json.loads(lines[0])
    r0["eval_count"] = 20000          # same response text, different row: now cut at the cap
    lines[0] = json.dumps(r0, ensure_ascii=False)
    open(rf, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    st4 = MT.build(**kw)["stats"]
    check(st4["graded"] == 2, "same response text in a changed row is regraded (the key is the row, not the text)")
    gp = os.path.join(code, "grader.py")
    original = open(gp, encoding="utf-8").read()
    with open(gp, "a", encoding="utf-8") as fh:
        fh.write("\n# edited\n")
    st5 = MT.build(**kw)["stats"]
    check(st5["cached"] == 0 and st5["graded"] == st["rows"], "editing the grader source: nothing of the old generation is reused")
    with open(gp, "w", encoding="utf-8") as fh:
        fh.write(original)
    st6 = MT.build(**kw)["stats"]
    check(st6["graded"] == 1 and st6["cached"] == st["rows"] - 1,
          "going back to the previous grader finds its verdicts again (generations are kept side by side)")

    import time
    cp = os.path.join(root, "gen.json")
    for fp in ("A", "B", "C", "D", "E")[:MT.MAX_GENERATIONS + 1]:
        c = MT.VerdictCache(cp, fp)
        c.put("k", fp != "A", "from " + fp)
        c.save()
        time.sleep(0.05)                      # generations are ordered by the time they were last saved
    gens = json.load(open(cp, encoding="utf-8"))["generations"]
    check(len(gens) == MT.MAX_GENERATIONS and "A" not in gens, "the cache keeps the %d newest grader generations and drops the oldest" % MT.MAX_GENERATIONS)
    check(MT.VerdictCache(cp, "B").get("k") == (True, "from B") and MT.VerdictCache(cp, "A").get("k") is None,
          "... a kept generation answers, a dropped one does not")
    c1, c2 = MT.VerdictCache(cp, "B"), MT.VerdictCache(cp, "B")
    c1.put("k1", True, "one"); c1.save()
    c2.put("k2", False, "two"); c2.save()
    c3 = MT.VerdictCache(cp, "B")
    check(c3.get("k1") == (True, "one") and c3.get("k2") == (False, "two"), "two runs saving into one cache file do not erase each other")
    open(cp, "w", encoding="utf-8").write("{ not json")
    check(MT.VerdictCache(cp, "B").get("k") is None, "a damaged cache file is ignored (cold run), not a crash")

    d = tempfile.mkdtemp(dir=root)
    open(os.path.join(d, "grader.py"), "w").write("import helper\n")
    open(os.path.join(d, "helper.py"), "w").write("X = 1\n")
    f1 = MT.grader_fingerprint("grader", [d])
    open(os.path.join(d, "helper.py"), "w").write("X = 2\n")
    f2 = MT.grader_fingerprint("grader", [d])
    open(os.path.join(d, "unrelated.py"), "w").write("Y = 1\n")
    check(f1 != f2, "the fingerprint follows modules the grader imports")
    check(f2 == MT.grader_fingerprint("grader", [d]), "... and ignores files it does not import")

    d = tempfile.mkdtemp(dir=root)
    with open(os.path.join(d, "r.jsonl"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(row("m", "t", "PASS")) + "\n")
        fh.write('{"model": "m", "test_id": "t", "respon' + "\n")          # a runner was still writing this line
        fh.write("[1, 2]\n")
        fh.write(json.dumps(row("m", "u", "PASS")) + "\n")
    warned = []
    got, names, _ = MT.load_rows(["r.jsonl", "absent.jsonl"], d, None, warn=warned.append)
    check(sorted(got) == [("m", "t"), ("m", "u")] and names == ["m"] and len(warned) == 2
          and "r.jsonl line 2" in warned[0] and "r.jsonl line 3" in warned[1],
          "a damaged JSONL line is skipped WITH a warning that names file and line; the other rows are read")

    print("F  --out-dir / --data-dir (CLI)")
    out = os.path.join(root, "out")
    before = {f: os.stat(os.path.join(BENCH, f)).st_mtime_ns for f in (MT.MATRIX_NAME, MT.CELLS_NAME)
              if os.path.exists(os.path.join(BENCH, f))}
    p = run([os.path.join(BENCH, "master_table.py"), "--data-dir", data, "--code-dir", code, "--out-dir", out,
             "--cache", cache, "--jobs", "2"])
    check(p.returncode == 2 and "CRASHED on 1 row" in p.stdout, "exit code 2 and a loud line when the grader crashed on a row")
    check(os.path.exists(os.path.join(out, MT.MATRIX_NAME)) and os.path.exists(os.path.join(out, MT.CELLS_NAME)),
          "outputs land in --out-dir")
    check(not os.path.exists(os.path.join(data, MT.MATRIX_NAME)), "... and not in the data directory")
    after = {f: os.stat(os.path.join(BENCH, f)).st_mtime_ns for f in before}
    check(before == after, "... and the published matrix in the benchmark directory is untouched")
    import csv
    rows = {r["model"]: r for r in csv.DictReader(open(os.path.join(out, MT.MATRIX_NAME), encoding="utf-8"))}
    hdr = open(os.path.join(out, MT.MATRIX_NAME), encoding="utf-8").readline().strip().split(",")
    check(hdr[0] == "model" and hdr[-2:] == ["score", "avg_tok_s"] and hdr[1:-2] == base + wtf,
          "CSV keeps the legacy layout (model, tests..., score, avg_tok_s)")
    check(rows["alpha"]["score"] == "32/32" and rows["beta"]["score"] == "31/32" and rows["beta"][base[0]] == "0",
          "CSV score is base-only under v2 (alpha with a WTF pass is 32/32, not 33/37)")
    return out


# ============================================================================== M N (guards, cache rule)

def test_study_guard(root, code):
    print("M  rows of the sampling study never enter the aggregation")
    t1, t2 = BASE_IDS[0], BASE_IDS[1]

    def mk(name, rows, study=None):
        d = os.path.join(root, name)
        os.makedirs(d)
        write_jsonl(os.path.join(d, "results_new.jsonl"), rows)
        if study:
            write_jsonl(os.path.join(d, "results_study_new.jsonl"), study)
        return d

    def refused(call, *needles):
        try:
            call()
        except MT.StudyDataError as e:
            return all(n in str(e) for n in needles)
        return False

    def loaded(d):
        """The cells of d's results_new.jsonl, or {} when the load is refused (so a check FAILS instead of raising)."""
        try:
            return MT.load_rows(["results_new.jsonl"], d)[0]
        except MT.StudyDataError as e:
            print("   refused: %s" % str(e).splitlines()[0])
            return {}

    corpus = [row("alpha", t1, "PASS"), row("alpha", t2, "PASS")]
    # the study as it is on disk: one model tag, two sampling arms, three samples each, a protocol stamp
    study = [row("alpha", t1, "FAIL", sample=i, sampling=arm,
                 meta={"num_predict": 20000, "devices": "1", "protocol_version": "v2-study"})
             for arm in ("protocol", "vendor") for i in (1, 2, 3)]
    d = mk("study", corpus, study)
    check(not any(MT.is_study_file(f) for f in MT.RESFILES) and MT.is_study_file("results_study_new.jsonl")
          and MT.is_study_file(os.path.join("x", "RESULTS_STUDY_text.jsonl")) and not MT.is_study_file("results_new.jsonl"),
          "no corpus file name is a study file name; results_study_* is recognised in any spelling")
    res = MT.build(bench=d, code_dir=code, jobs=0, use_cache=False)
    c = res["models"]["alpha"]["cells"][t1]
    check(c["f"] == 1 and c["k"] == 1 and c["n"] == 1, "a study file lying next to the corpus is not read: the cell is its one corpus row")
    naive = scoring.score_cell(study, lambda r: ("PASS" in r["response"], ""))
    check(naive["k"] == 3 and naive["frac"] == 0 and scoring.has_mixed_samples(corpus[:1] + study),
          "(why it matters: the study rows of one cell score as 3 samples of whichever arm was written first, and next to the "
          "corpus row they are a cell that mixes two layouts)")
    check(refused(lambda: MT.load_rows(["results_new.jsonl", "results_study_new.jsonl"], d), "results_study_new.jsonl"),
          "load_rows refuses a results_study_* file by name")
    check(refused(lambda: MT.build(bench=d, code_dir=code, jobs=0, use_cache=False,
                                   resfiles=list(MT.RESFILES) + ["results_study_new.jsonl"]), "results_study_new.jsonl"),
          "... and so does the coding build when someone adds the file to its list")
    d2 = mk("study_copied", corpus + study[:1])
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d2), "results_new.jsonl line 3", "sampling study"),
          "a study row copied into a corpus file stops the load, naming file and line")
    out = os.path.join(root, "study_out")
    p = run([os.path.join(BENCH, "master_table.py"), "--data-dir", d2, "--code-dir", code, "--out-dir", out, "--no-cache", "--jobs", "1"])
    check(p.returncode == 1 and "BUILD FAILED" in p.stderr and "sampling study" in p.stderr
          and not os.path.exists(os.path.join(out, MT.CELLS_NAME)) and not os.path.exists(os.path.join(out, MT.MATRIX_NAME)),
          "master_table.py: exit code 1 with the reason, and neither the matrix nor the cells file is written")
    # ---- one table, one sampler setting (repair of 2026-12-06). The first guard asked for one setting per
    # MODEL: a model re-run completely without sampler fields was accepted and stood, unmarked, at 31.33/32
    # among rows measured at temperature 0.2, under a page that said every cell was generated at 0.2.
    check(getattr(MT, "TABLE_SAMPLING", None) == "protocol" and MT.sampling_arm({}) == "protocol" and MT.sampling_arm({"sampling": " Vendor "}) == "vendor"
          and MT.sampling_arm({"sampling": "Protocol"}) == "protocol",
          "the tables' sampler setting is 'protocol' (temperature 0.2 sent by the runner); a row without the field is that setting")
    d3 = mk("two_arms", [row("alpha", t1, "PASS"), row("alpha", t2, "PASS", sampling="vendor"), row("beta", t1, "PASS")])
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d3), "results_new.jsonl line 2", "'alpha'", "sampler setting 'vendor'", "study_table.py") and
          not refused(lambda: MT.load_rows(["results_new.jsonl"], d3), "beta"),
          "a row generated without sampler fields stops the load even without the study stamp; file, line, model and setting are named")
    nostamp = [dict(r, meta={"num_predict": 20000}) for r in study]
    d3b = mk("two_arms_one_cell", corpus + nostamp)
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d3b), "results_new.jsonl line 3", "'alpha'", "sample index"),
          "... so does one CELL whose numbered samples come from two settings (the study's shape without its stamp): "
          "its first row is refused for the sample index it carries")
    d3b2 = mk("two_arms_one_cell_vendor_first", corpus + nostamp[3:] + nostamp[:3])
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d3b2), "sampler setting 'vendor'", "'alpha'"),
          "... and for the sampler setting when the rows of the other setting come first")
    # a complete re-run under the other setting, with numbered samples - the case the first guard let through
    rerun = [row("alpha", t, v, sample=i, sampling="vendor") for t in (t1, t2) for i, v in enumerate(("PASS", "FAIL", "PASS"), 1)]
    d3c = mk("full_rerun", corpus + rerun)
    naive = MT.score_rows({t1: {}, t2: {}}, {("alpha", t): [r for r in rerun if r["test_id"] == t] for t in (t1, t2)},
                          lambda t, r: ("PASS" in r["response"], "")).get("alpha", {}).get(t1, {})
    check(naive.get("k") == 3 and abs(naive.get("f", 0) - 2 / 3) < 1e-9,
          "(why it matters: scored, those rows give the model 3 samples and 0.67 - and nothing on the page says under which setting)")
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d3c), "sampler setting 'vendor'", "one sampler setting", "'alpha'"),
          "a model re-run COMPLETELY without sampler fields is refused too: it would stand unmarked among rows measured at temperature 0.2 "
          "(old: accepted, 'one arm per model')")
    d3d = mk("partial_rerun", corpus + rerun[:3])
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d3d), "sampler setting 'vendor'"),
          "a re-run that covers only part of the suite is refused as before")
    d3e = mk("retry_other_arm", corpus + [row("alpha", t1, "PASS", tier="new_big", budget=60000, sampling="vendor")])
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d3e), "results_new.jsonl line 3", "sampler setting 'vendor'"),
          "a RETRY generated under another setting is refused as well: the arrow on a cell must describe the cell's own setting (old: accepted)")
    d4 = mk("one_arm", [row("gamma", t1, "PASS", sampling="vendor"), row("gamma", t2, "PASS", sampling="Vendor "),
                        row("alpha", t1, "PASS"), row("alpha", t2, "PASS", sampling="protocol")])
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d4), "results_new.jsonl line 1", "'gamma'"),
          "a model that has ONLY such rows is refused: the rule is one setting per table, not per model (old: accepted)")
    d4b = mk("unknown_test", [row("alpha", t1, "PASS"), row("alpha", "not_a_test", "PASS", sampling="vendor")])
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d4b, {t1: {}}), "line 2", "sampler setting 'vendor'"),
          "... whichever test the row belongs to: a corpus file holds rows of the tables' setting only")
    # ---- M3: one generation per cell (second review, finding 4). Until 2026-12-06 a re-run with numbered samples
    # under the tables' OWN setting was accepted, and scoring.scored_rows then dropped the row already stored: a
    # one-sample top-up silently replaced a published answer, and a k = 3 model stood at 31.33/32 between the tiers
    # of 220 models measured on one generation.
    print("M3 one generation per cell: sampled rows never enter the published tables")
    same = [row("alpha", t, v, sample=i) for t in (t1, t2) for i, v in enumerate(("PASS", "FAIL", "PASS"), 1)]
    d4c = mk("same_setting_samples", corpus + same + [row("beta", t1, "PASS")])
    old_view = scoring.score_cell([r for r in same if r["test_id"] == t1], lambda r: ("PASS" in r["response"], ""))
    check(old_view["k"] == 3 and abs(old_view["frac"] - 2 / 3) < 1e-9 and corpus[0]["response"] == "PASS",
          "(the old reading: the three samples score 0.67 and the stored PASS of the same cell is not looked at)")
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d4c), "results_new.jsonl line 3", "'alpha'", "sample index (sample = 1)",
                  "already holds a row without one", "results_new.jsonl line 1", "results_v2_"),
          "a re-run with numbered samples under the tables' own setting is refused; the message names file, line, model, the "
          "sample number and the stored row it would have replaced (old: accepted, the stored answer dropped)")
    d4d = mk("one_sample_topup", corpus + [row("alpha", t1, "FAIL", sample=1)])
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d4d), "line 3", "sample index", "already holds a row without one"),
          "a ONE-sample top-up of a stored cell is refused (it would have turned alpha's PASS into a FAIL without a word)")
    d4e = mk("sampled_only_model", corpus + [row("gamma", t, "PASS", sample=i) for t in (t1, t2) for i in (1, 2, 3)])
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d4e), "line 3", "'gamma'", "sample index", "one generation per cell")
          and not refused(lambda: MT.load_rows(["results_new.jsonl"], d4e), "already holds a row without one"),
          "a model that has ONLY sampled rows is refused as well: the tables are one generation per cell, for every model")
    d4f = mk("sampled_retry", corpus + [row("alpha", t1, "PASS", tier="new_big", budget=60000, sample=1)])
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d4f), "line 3", "sample index"),
          "... also when the sampled row is a retry")
    out = os.path.join(root, "sampled_out")
    p = run([os.path.join(BENCH, "master_table.py"), "--data-dir", d4c, "--code-dir", code, "--out-dir", out, "--no-cache", "--jobs", "1"])
    check(p.returncode == 1 and "BUILD FAILED" in p.stderr and "sample index" in p.stderr and "Traceback" not in p.stderr
          and not os.path.exists(os.path.join(out, MT.CELLS_NAME)) and not os.path.exists(os.path.join(out, MT.MATRIX_NAME)),
          "master_table.py on such a corpus: exit code 1 with the reason, no traceback, nothing written")
    # a caller that loads a sampled file ON PURPOSE (no published table does) gets the fraction - and still no mixed cell
    got = MT.load_rows(["results_new.jsonl"], d4e, allow_samples=True)[0]
    c = MT.score_rows({t1: {}, t2: {}}, got, lambda t, r: ("PASS" in r["response"], "")).get("gamma", {}).get(t1, {})
    check(c.get("k") == 3 and c.get("f") == 1.0 and ("alpha", t1) in got,
          "allow_samples=True reads a fully sampled cell (3 samples) next to single-generation cells")
    try:
        MT.load_rows(["results_new.jsonl"], d4c, allow_samples=True)
        mixed_msg = None
    except MT.StudyDataError as e:
        mixed_msg = str(e)
    except scoring.MixedSamplesError as e:                # must never reach a caller
        mixed_msg = "MixedSamplesError: %s" % e
    check(mixed_msg is not None and not mixed_msg.startswith("MixedSamplesError") and "'alpha'" in mixed_msg
          and "next to rows without" in mixed_msg and "results_new.jsonl line 1" in mixed_msg,
          "... but a cell that mixes rows with and without a sample index is refused there too (scoring.has_mixed_samples), with a message")
    mixed_cell = {("alpha", t1): [corpus[0]] + [r for r in same if r["test_id"] == t1]}
    kinds = []
    for call in (lambda: MT.score_rows({t1: {}}, mixed_cell, lambda t, r: (True, "")),
                 lambda: MT.grade_rows({t1: {"id": t1}}, mixed_cell, {}, jobs=0)):
        try:
            call()
            kinds.append("no error")
        except MT.StudyDataError:
            kinds.append("StudyDataError")
        except Exception as e:
            kinds.append(type(e).__name__)
    check(kinds == ["StudyDataError", "StudyDataError"],
          "a mixed cell handed straight to score_rows / grade_rows raises StudyDataError, which every command line catches "
          "(scoring.MixedSamplesError does not surface as a traceback); got %s" % kinds)

    # ---- M2: the temperature the row RECORDS (second review, finding 3.1). sampling_arm() looked at the `sampling`
    # field only: a row written without that field at temperature 0.6 or 1.0 was filed as the tables' setting.
    print("M2 sampler guard: a row filed as the tables' setting must not record another temperature")
    tp = MT.temp_problem
    mrow = lambda temp: {"meta": {"temp": temp}}
    check(tp(mrow(0.2)) == (False, None) and tp(mrow("0.2")) == (False, None) and tp(mrow(" 0.20 ")) == (False, None)
          and tp({}) == (False, None) and tp({"meta": {}}) == (False, None) and tp(mrow(None)) == (False, None)
          and tp({"meta": "x"}) == (False, None),
          "temperature 0.2 as a number or a numeric string, or no record at all, is the tables' setting")
    check(tp(mrow(0.6)) == (True, 0.6) and tp(mrow(1.0)) == (True, 1.0) and tp(mrow("0.6")) == (True, "0.6")
          and tp(mrow("model default")) == (True, "model default") and tp(mrow("engine default")) == (True, "engine default")
          and tp(mrow("")) == (True, "") and tp(mrow(True)) == (True, True) and tp(mrow(0)) == (True, 0),
          "0.6, 1.0, '0.6', 'model default', 'engine default', an empty string, a boolean, 0: none of them is temperature 0.2")
    check(all(MT.sampling_arm(r) == "protocol" for r in (mrow(0.6), mrow(1.0), mrow("model default"))),
          "(the hole: sampling_arm() files every one of those rows as 'protocol' - they carry no `sampling` field)")
    t_rows = lambda temp, **kw: [row("alpha", t1, "PASS"), row("hot", t1, "PASS", meta={"num_predict": 20000, "temp": temp}, **kw)]
    for temp, shown in ((0.6, "0.6"), (1.0, "1.0"), ("model default", "'model default'")):
        d = mk("temp_%s" % str(temp).replace(".", "_").replace(" ", "_"), t_rows(temp))
        check(refused(lambda: MT.load_rows(["results_new.jsonl"], d), "results_new.jsonl line 2", "'hot'", "temperature " + shown, "meta.temp",
                      "run_conditions"),
              "a row recording temperature %s stops the load: file, line, model and the value are named (old: read as a temperature-0.2 row)" % shown)
    for temp in (0.2, "0.2", None):
        d = mk("temp_ok_%s" % type(temp).__name__, t_rows(temp))
        check(sorted(m for m, _ in loaded(d)) == ["alpha", "hot"], "a row recording temperature %r is read" % (temp,))
    d = mk("temp_absent", [row("alpha", t1, "PASS"), dict(row("hot", t1, "PASS"), meta=None), {k: v for k, v in row("old", t1, "PASS").items() if k != "meta"}])
    check(sorted(m for m, _ in loaded(d)) == ["alpha", "hot", "old"],
          "a row with no meta block at all (2,356 corpus rows) is read: nothing is recorded, the runner scripts of the time vouch for it")
    d = mk("temp_retry", [row("alpha", t1, "FAIL", ev=20000), row("alpha", t1, "PASS", tier="new_big", meta={"num_predict": 60000, "temp": 0.6})])
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d), "line 2", "temperature 0.6"),
          "a RETRY recording another temperature is refused too (a retry arrow must describe the cell's own setting)")
    # the one registered exception: a model listed in models_meta.json -> run_conditions is named on the page instead
    d = mk("temp_exempt", t_rows(0.6))
    with open(os.path.join(d, "models_meta.json"), "w", encoding="utf-8") as fh:
        json.dump({"canon": {"hot": "hot-key"}, "run_conditions": {"_about": "note", "hot-key": "temperature 0.6"}}, fh)
    check(sorted(m for m, _ in loaded(d)) == ["alpha", "hot"],
          "a model registered in models_meta.json -> run_conditions is exempt from the temperature check (the June run made at 0.6)")
    with open(os.path.join(d, "models_meta.json"), "w", encoding="utf-8") as fh:
        json.dump({"canon": {"hot": "hot-key"}, "run_conditions": {"_about": "note", "other-key": "x", "hot-key": ""}}, fh)
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d), "'hot'", "temperature 0.6"),
          "... and only such a model: another key, or an empty note, exempts nobody")
    d = mk("temp_exempt_other_arm", [row("hot", t1, "PASS", sampling="vendor", meta={"num_predict": 20000, "temp": "model default"})])
    with open(os.path.join(d, "models_meta.json"), "w", encoding="utf-8") as fh:
        json.dump({"canon": {"hot": "hot-key"}, "run_conditions": {"hot-key": "temperature 0.6"}}, fh)
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d), "sampler setting 'vendor'"),
          "the exemption covers the recorded temperature only: a row of another sampling arm is refused whoever it belongs to")
    d = mk("meta_sampling", [row("alpha", t1, "PASS"), row("v2", t1, "PASS", meta={"num_predict": 20000, "sampling": "vendor"})])
    check(MT.sampling_arm({"meta": {"sampling": " Vendor"}}) == "vendor" and MT.sampling_arm({"sampling": "protocol", "meta": {"sampling": "vendor"}}) == "protocol"
          and refused(lambda: MT.load_rows(["results_new.jsonl"], d), "line 2", "'v2'", "sampler setting 'vendor'"),
          "the sampling arm is also read from meta.sampling, where bench_v2.ps1 writes it (old: such a row was a 'protocol' row)")

    # ---- M4: the guard hardened (repair after the review of this pass). None of these shapes is written by a
    # runner; each was read as "the tables' setting" or ended in a traceback, and a hand-made row can have them.
    print("M4 sampler guard, hardened: unreadable or contradictory sampler records, other temperature fields, a meta that is not an object")
    sp = getattr(MT, "sampling_problem", lambda r: None)
    odd = ([" vendor "], {"arm": "vendor"}, 3, False, 0)
    check(all(MT.sampling_arm({"sampling": v}) == "protocol" for v in odd)
          and MT.sampling_arm({"sampling": "protocol", "meta": {"sampling": "vendor"}}) == "protocol",
          "(the holes: sampling_arm() reads a list, an object, a number or false as 'no record', and lets `sampling` = protocol "
          "win over meta.sampling = vendor - every such row is filed as 'protocol')")
    check(all(sp({"sampling": v}) and "not a text" in sp({"sampling": v}) for v in odd)
          and all(sp({"meta": {"sampling": v}}) and "meta.sampling" in sp({"meta": {"sampling": v}}) for v in odd),
          "sampling_problem: a `sampling` or meta.sampling value that is not a text cannot be read")
    two = sp({"sampling": "protocol", "meta": {"sampling": " Vendor"}})
    check(bool(two) and "two sampler settings" in two and "'protocol'" in two and "'vendor'" in two
          and bool(sp({"sampling": "vendor_declared", "meta": {"sampling": "unpinned"}})),
          "sampling_problem: the two fields naming different settings is a contradiction, whichever of them says 'protocol'")
    check(all(sp(r) is None for r in ({}, {"sampling": None}, {"sampling": ""}, {"sampling": "  "}, {"meta": None}, {"meta": {}},
                                      {"sampling": "protocol"}, {"meta": {"sampling": "Protocol "}},
                                      {"sampling": "protocol", "meta": {"sampling": "PROTOCOL"}},
                                      {"sampling": "vendor_declared", "meta": {"sampling": "vendor_declared"}})),
          "sampling_problem: no record, an empty text, or two fields that agree (as the staged runners write them) is no problem")
    for i, (bad_row, needles) in enumerate((
            (row("odd", t1, "PASS", sampling=["vendor"]), ("`sampling` field is ['vendor']", "not a text")),
            (row("odd", t1, "PASS", sampling=False), ("`sampling` field is False", "not a text")),
            (row("odd", t1, "PASS", meta={"num_predict": 20000, "sampling": {"arm": "vendor"}}), ("`meta.sampling` field is", "not a text")),
            (row("odd", t1, "PASS", sampling="protocol", meta={"num_predict": 20000, "sampling": "vendor"}),
             ("two sampler settings", "sampling = 'protocol'", "meta.sampling = 'vendor'")))):
        d = mk("sampling_odd_%d" % i, [row("alpha", t1, "PASS"), bad_row])
        check(refused(lambda: MT.load_rows(["results_new.jsonl"], d), "results_new.jsonl line 2", "'odd'", *needles),
              "load_rows refuses such a row, naming file, line, model and what is wrong: %s (old: read as a row of the tables' setting)" % needles[0])
    def tpf(r):
        try:
            return MT.temp_problem(r, with_field=True)
        except TypeError:                     # the code before this repair: meta.temp only, no field name
            return MT.temp_problem(r) + (None,)
    check(tpf({"meta": {"sampler_temperature": 0.6}}) == (True, 0.6, "meta.sampler_temperature")
          and tpf({"meta": {"temperature": 1.0}}) == (True, 1.0, "meta.temperature")
          and tpf({"temp": 0.6}) == (True, 0.6, "temp") and tpf({"temperature": "0.7"}) == (True, "0.7", "temperature")
          and tpf({"meta": {"temp": 0.2, "sampler_temperature": 0.8}}) == (True, 0.8, "meta.sampler_temperature")
          and tpf(mrow(0.6)) == (True, 0.6, "meta.temp"),
          "temp_problem also reads meta.sampler_temperature (the value in force, written by the staged runners), meta.temperature and a "
          "top-level temp / temperature, and names the field (old: only meta.temp was looked at)")
    check(tpf({"meta": {"temp": 0.2, "sampler_temperature": 0.2}}) == (False, None, None)
          and tpf({"meta": {"temp": "0.2", "sampler_temperature": None, "sampler_temperature_source": "sent"}}) == (False, None, None)
          and tpf({"temp": 0.2, "temperature": " 0.20 "}) == (False, None, None)
          and tp({"meta": {"temp": float("nan")}})[0] is True and tp(mrow([0.2])) == (True, [0.2])
          and tp(mrow("0,2")) == (True, "0,2"),
          "... every record at 0.2 (number or numeric string) or null passes; NaN, a list and '0,2' do not")
    for i, (meta_or_top, field, shown) in enumerate((({"meta": {"num_predict": 20000, "sampler_temperature": 0.8, "sampler_temperature_source": "engine-documented"}},
                                                      "meta.sampler_temperature", "0.8"),
                                                     ({"meta": {"num_predict": 20000, "temperature": 1.0}}, "meta.temperature", "1.0"),
                                                     ({"temperature": 0.6}, "temperature", "0.6"))):
        d = mk("temp_field_%d" % i, [row("alpha", t1, "PASS"), row("hot", t1, "PASS", **meta_or_top)])
        check(refused(lambda: MT.load_rows(["results_new.jsonl"], d), "results_new.jsonl line 2", "'hot'", "temperature " + shown, "(%s)" % field),
              "a row that records temperature %s under %s stops the load, and the message names the field (old: read as a temperature-0.2 row)" % (shown, field))
    d = mk("temp_staged_protocol", [row("alpha", t1, "PASS"),
                                    row("new", t1, "PASS", meta={"num_predict": 20000, "temp": 0.2, "top_p": "not sent", "top_k": "not sent", "sampling": "protocol",
                                                                 "sampler_temperature": 0.2, "sampler_temperature_source": "sent",
                                                                 "sampler_top_p": 0.9, "sampler_top_p_source": "engine-documented"})])
    check(sorted(m for m, _ in loaded(d)) == ["alpha", "new"],
          "a protocol-arm row as the staged runners write it (meta.sampling protocol, meta.temp 0.2, sampler_temperature 0.2 'sent') is read")
    # a meta that is not an object: scoring.is_retry() calls .get on it - the build used to die in a traceback
    for i, bad_meta in enumerate(("temp=0.2", ["temp", 0.2], 7)):
        d = mk("meta_odd_%d" % i, [row("alpha", t1, "PASS"), dict(row("strmeta", t1, "PASS"), meta=bad_meta)])
        try:
            MT.load_rows(["results_new.jsonl"], d)
            how = "accepted"
        except MT.StudyDataError as e:
            how = "refused: " + str(e)
        except Exception as e:
            how = "%s: %s" % (type(e).__name__, e)
        check(how.startswith("refused") and "results_new.jsonl line 2" in how and "'strmeta'" in how and "`meta` field is" in how and "not an object" in how,
              "a row whose meta is %s stops the load with a message that names file, line and model (old: accepted here, then an "
              "AttributeError from scoring.is_retry when the cell is scored)" % type(bad_meta).__name__)
    # the other forms scoring.record_problem names stop the load too (integration of the fixes of 2026-12-12, external
    # audit 6.3.a / 6.3.e: the graders' command lines refused them, load_rows read "false" as a set retry flag and true
    # as one token); a JSON boolean retrunc and a number eval_count are read as before
    said = []
    for i, (label, odd_row) in enumerate((("retrunc 'false'", row("oddrow", t1, "PASS", meta={"num_predict": 20000, "retrunc": "false"})),
                                           ("eval_count true", dict(row("oddrow", t1, "PASS"), eval_count=True)))):
        d = mk("record_problem_%d" % i, [row("alpha", t1, "PASS"), odd_row])
        try:
            MT.load_rows(["results_new.jsonl"], d)
            said.append((label, "accepted"))
        except MT.StudyDataError as e:
            said.append((label, "results_new.jsonl line 2" in str(e) and "'oddrow'" in str(e)
                         and ("retrunc" in str(e) if "retrunc" in label else "boolean" in str(e))))
    d = mk("record_problem_fine", [row("alpha", t1, "PASS"), row("fine", t1, "PASS", meta={"num_predict": 20000, "retrunc": False})])
    check(said == [("retrunc 'false'", True), ("eval_count true", True)] and sorted(m for m, _ in loaded(d)) == ["alpha", "fine"],
          "a row with meta.retrunc 'false' or eval_count true stops the load with file, line and model named (scoring.record_problem); "
          "a JSON boolean retrunc is read (until 2026-12-12 load_rows read both forms): %s" % (said,))
    try:
        scoring.is_retry({"tier": "new", "meta": "temp=0.2"})
        died = False
    except AttributeError:
        died = True
    check(died, "(why it matters: scoring.is_retry raises AttributeError on a meta that is a text - the row must not reach it)")
    out = os.path.join(root, "meta_out")
    p = run([os.path.join(BENCH, "master_table.py"), "--data-dir", mk("meta_cli", [row("alpha", t1, "PASS"), dict(row("strmeta", t1, "PASS"), meta="temp=0.2")]),
             "--code-dir", code, "--out-dir", out, "--no-cache", "--jobs", "1"])
    check(p.returncode == 1 and "BUILD FAILED" in p.stderr and "not an object" in p.stderr and "Traceback" not in p.stderr
          and not os.path.exists(os.path.join(out, MT.CELLS_NAME)),
          "master_table.py on a corpus with such a row: exit code 1 with the reason, no traceback, nothing written")
    out = os.path.join(root, "temp_out")
    p = run([os.path.join(BENCH, "master_table.py"), "--data-dir", mk("temp_cli", t_rows(1.0)), "--code-dir", code, "--out-dir", out,
             "--no-cache", "--jobs", "1"])
    check(p.returncode == 1 and "BUILD FAILED" in p.stderr and "temperature 1.0" in p.stderr and "Traceback" not in p.stderr
          and not os.path.exists(os.path.join(out, MT.CELLS_NAME)),
          "master_table.py on a corpus with a temperature-1.0 row: exit code 1 with the reason, nothing written")
    # ---- M5 through load_rows: a sent top-p / top-k that the runner of the row's engine does not send (third report, error 7.1)
    print("M5 load_rows refuses a row of the tables' setting that records another SENT top-p / top-k")
    om = lambda **m: dict({"num_predict": 20000, "temp": 0.2, "ollama": "0.40.21"}, **m)
    lm = lambda **m: dict({"num_predict": 20000, "temp": 0.2, "engine": "llama.cpp"}, **m)
    for i, (meta_block, needles) in enumerate((
            ({"num_predict": 20000, "temp": 0.2, "top_p": 0.95}, ("top-p of 0.95", "meta.top_p", "no engine")),          # the auditor's probe
            (om(top_p=0.9), ("top-p of 0.9", "the ollama runner sends no top-p")),
            (om(top_k=40, top_p="not sent"), ("top-k of 40", "the ollama runner sends no top-k")),
            (lm(top_p=0.95, top_k=20), ("top-p of 0.95", "the llama.cpp runner sends top-p 0.9")),
            (lm(top_p="not sent", top_k="not sent"), ("that no top-p was sent", "the llama.cpp runner sends top-p 0.9")),
            (om(top_p="not sent", top_k="not sent", sampler_top_k=20, sampler_top_k_source="sent"), ("top-k of 20", "meta.sampler_top_k")),
            # repair after the review of 2026-12-07: texts that are not numbers, nested records, an engine without a runner
            (om(top_p="0,95"), ("cannot be read", 'meta.top_p = "0,95"')),
            (om(top_p="0.95 (sent)"), ("cannot be read", 'meta.top_p = "0.95 (sent)"')),
            ({"num_predict": 20000, "temp": 0.2, "top_p": "0,95"}, ("cannot be read", "meta.top_p")),
            (om(options={"top_p": 0.95}), ("top-p of 0.95", "meta.options.top_p")),
            ({"num_predict": 20000, "temp": 0.2, "engine": "vllm", "top_p": 0.9, "top_k": 40}, ("names the engine 'vllm'", "two engines only")),
            # second repair: the source marker next to a value in force - "card" is a sent value, an unknown marker cannot be read
            (om(sampler_top_p=0.95, sampler_top_p_source="card"), ("top-p of 0.95", "meta.sampler_top_p", "the ollama runner sends no top-p")),
            (om(sampler_top_k=20, sampler_top_k_source="request"), ("cannot be read", 'meta.sampler_top_k_source = "request"')))):
        d = mk("sent_bad_%d" % i, [row("alpha", t1, "PASS"), row("hot", t1, "PASS", meta=meta_block)])
        check(refused(lambda: MT.load_rows(["results_new.jsonl"], d), "results_new.jsonl line 2", "'hot'", "run_conditions", *needles),
              "a row recording %s stops the load: file, line, model, the field and what the engine's runner sends are named "
              "(old: read as a row of the tables' setting)" % (needles[1] + ", which cannot be read," if needles[0] == "cannot be read" else needles[0]))
    good = [row("alpha", t1, "PASS"),
            row("o1", t1, "PASS", meta=om()),                                                    # an Ollama row of the corpus: nothing about top-p / top-k
            row("l1", t1, "PASS", meta=lm()),                                                    # a llama.cpp row of the corpus: the same
            row("o2", t1, "PASS", meta=om(top_p="not sent", top_k="not sent", sampling="protocol", engine="ollama",
                                           sampler_top_p=0.95, sampler_top_p_source="package", sampler_top_k=40, sampler_top_k_source="engine-documented")),
            row("l2", t1, "PASS", meta=lm(top_p=0.9, top_k=40, sampling="protocol", sampler_top_p=0.9, sampler_top_p_source="sent",
                                           sampler_top_k=40, sampler_top_k_source="sent"))]
    d = mk("sent_good", good)
    check(sorted(m for m, _ in loaded(d)) == ["alpha", "l1", "l2", "o1", "o2"],
          "rows as the corpus has them (no record of top-p / top-k) and as the v2 runners write the tables' setting on either engine "
          "(Ollama: 'not sent', whatever the package declares; llama.cpp: 0.9 and 40 sent) are read")
    d = mk("sent_exempt", [row("alpha", t1, "PASS"), row("hot", t1, "PASS", meta={"num_predict": 40960, "temp": 0.6, "top_p": 0.95, "top_k": 20, "engine": "llama.cpp"})])
    with open(os.path.join(d, "models_meta.json"), "w", encoding="utf-8") as fh:
        json.dump({"canon": {"hot": "hot-key"}, "run_conditions": {"hot-key": {"note": "temperature 0.6, top-p 0.95, top-k 20", "unranked": True}}}, fh)
    check(sorted(m for m, _ in loaded(d)) == ["alpha", "hot"],
          "the registered exception: a model listed in models_meta.json -> run_conditions (also in the {note, unranked} shape) may "
          "record another temperature and another sent top-p / top-k")
    with open(os.path.join(d, "models_meta.json"), "w", encoding="utf-8") as fh:
        json.dump({"canon": {"hot": "hot-key"}, "run_conditions": {"hot-key": {"unranked": True}}}, fh)
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d), "'hot'"),
          "... an entry without a note exempts nobody: an exception has to say what differed")
    d = mk("sent_retry", [row("alpha", t1, "FAIL", ev=20000, meta=om()), row("alpha", t1, "PASS", tier="new_big", meta=om(num_predict=60000, top_p=0.95))])
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d), "line 2", "top-p of 0.95"),
          "a RETRY that records another sent top-p is refused too")
    out = os.path.join(root, "sent_out")
    p = run([os.path.join(BENCH, "master_table.py"), "--data-dir", mk("sent_cli", [row("alpha", t1, "PASS"), row("hot", t1, "PASS", meta={"num_predict": 20000, "temp": 0.2, "top_p": 0.95})]),
             "--code-dir", code, "--out-dir", out, "--no-cache", "--jobs", "1"])
    check(p.returncode == 1 and "BUILD FAILED" in p.stderr and "top-p of 0.95" in p.stderr and "Traceback" not in p.stderr
          and not os.path.exists(os.path.join(out, MT.CELLS_NAME)),
          "master_table.py on a corpus with the auditor's probe row (temp 0.2, top_p 0.95): exit code 1 with the reason, nothing written")
    # ---- M6: the token budget a row records (fourth review, 2026-12-08). A row that records -1 (an engine's "no
    # limit"), 0, a text or a number of 400 digits as its budget was generated under other limits than the tables'.
    # scoring.py used to read it all the same - "cut at the cap" for -1, the tier's default for 0 and a text - and the
    # row reached a verdict without a word. It is refused by name, like the other rows whose record cannot be read.
    print("M6 load_rows refuses a row whose recorded token budget is not a positive whole number below 10**12")
    bad_budgets = ((-1, "meta.num_predict = -1"), (0, "meta.num_predict = 0"), ("-1", 'meta.num_predict = "-1"'), (-1.0, "meta.num_predict = -1.0"),
                   (10 ** 12, "meta.num_predict = 1000000000000"), (10 ** 400, "(401 characters)"), ("abc", 'meta.num_predict = "abc"'))
    for i, (bad, shown) in enumerate(bad_budgets):
        d = mk("budget_bad_%d" % i, [row("alpha", t1, "PASS"), row("odd", t1, "PASS", budget=bad)])
        check(refused(lambda: MT.load_rows(["results_new.jsonl"], d), "results_new.jsonl line 2", "'odd'", "recorded token budget", shown,
                      "not a positive whole number below 10**12", "other limits than the tables'"),
              "a row that records the budget %s stops the load: file, line, model, the field and the value are named (old: read - %s)"
              % (repr(bad)[:14] + ("..." if len(repr(bad)) > 14 else ""),
                 "as a row cut at its cap, whatever its token count" if bad in (-1, "-1", -1.0)
                 else "under the 20,000 of its tier" if bad in (0, "abc") else "as a row with that budget"))
    for i, key in enumerate(("n_predict", "max_tokens")):
        d = mk("budget_key_%d" % i, [row("alpha", t1, "PASS"), row("odd", t1, "PASS", meta={"num_predict": 20000, key: -1})])
        check(refused(lambda: MT.load_rows(["results_new.jsonl"], d), "line 2", "'odd'", "meta.%s = -1" % key),
              "... under meta.%s as well, also next to a readable meta.num_predict: one record that is no budget is enough" % key)
    d = mk("budget_retry", [row("alpha", t1, "FAIL", ev=20000), row("alpha", t1, "PASS", tier="new_big", budget=-1)])
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d), "line 2", "meta.num_predict = -1"),
          "a RETRY that records such a budget is refused too: every row of a corpus file is held to the rule")
    d = mk("budget_unknown_test", [row("alpha", t1, "PASS"), row("alpha", "not_a_test", "PASS", budget=0)])
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d, {t1: {}}), "line 2", "meta.num_predict = 0"),
          "... whichever test the row belongs to")
    d = mk("budget_not_exempt", [row("alpha", t1, "PASS"), row("hot", t1, "PASS", meta={"num_predict": -1, "temp": 0.6})])
    with open(os.path.join(d, "models_meta.json"), "w", encoding="utf-8") as fh:
        json.dump({"canon": {"hot": "hot-key"}, "run_conditions": {"hot-key": {"note": "temperature 0.6, no token limit", "unranked": True}}}, fh)
    check(refused(lambda: MT.load_rows(["results_new.jsonl"], d), "line 2", "'hot'", "meta.num_predict = -1"),
          "a model registered in models_meta.json -> run_conditions is not exempt: the registry names a run measured under other "
          "conditions, it does not make a record readable")
    good = [row("alpha", t1, "PASS"), row("b_int", t1, "PASS", budget=20000), row("b_float", t1, "PASS", budget=20000.0),
            row("b_text", t1, "PASS", budget="20000"), row("b_null", t1, "PASS", budget=None),
            dict(row("b_nometa", t1, "PASS"), meta=None), {k: v for k, v in row("b_june", t1, "PASS").items() if k != "meta"},
            row("b_wtf", "wtf_a_mincut", "PASS", budget=150000), row("b_retry", t1, "PASS", tier="new_big", budget=60000)]
    d = mk("budget_good", good)
    check(sorted(m for m, _ in loaded(d)) == sorted(r["model"] for r in good),
          "rows as the corpus has them are read: a budget as a JSON integer (10,444 stored rows), no meta block or no budget in it "
          "(2,888 stored rows) - and a budget written as a float without a fraction or as digits in a text")
    out = os.path.join(root, "budget_out")
    p = run([os.path.join(BENCH, "master_table.py"), "--data-dir", mk("budget_cli", [row("alpha", t1, "PASS"), row("odd", t1, "PASS", budget=-1)]),
             "--code-dir", code, "--out-dir", out, "--no-cache", "--jobs", "1"])
    check(p.returncode == 1 and "BUILD FAILED" in p.stderr and "meta.num_predict = -1" in p.stderr and "Traceback" not in p.stderr
          and not os.path.exists(os.path.join(out, MT.CELLS_NAME)) and not os.path.exists(os.path.join(out, MT.MATRIX_NAME)),
          "master_table.py on a corpus with a row that records the budget -1: exit code 1 with the reason, no traceback, nothing written")
    huge = os.path.join(mk("budget_huge", []), "results_new.jsonl")
    with open(huge, "w", encoding="utf-8") as fh:              # written as text: 1e400 is what a JSON reader turns into infinity
        fh.write(json.dumps(row("alpha", t1, "PASS")) + "\n")
        fh.write(json.dumps(row("odd", t1, "PASS")).replace('"num_predict": 20000', '"num_predict": 1e400') + "\n")
    out = os.path.join(root, "budget_huge_out")
    p = run([os.path.join(BENCH, "master_table.py"), "--data-dir", os.path.dirname(huge), "--code-dir", code, "--out-dir", out, "--no-cache", "--jobs", "1"])
    check(p.returncode == 1 and "BUILD FAILED" in p.stderr and "meta.num_predict = Infinity" in p.stderr and "Traceback" not in p.stderr
          and not os.path.exists(os.path.join(out, MT.CELLS_NAME)),
          "... and with a budget of 1e400 in the file (read as infinity): the same exit, a message and no OverflowError")
    # a row that names no model cannot belong to a cell
    d5 = mk("nomodel",[row("alpha", t1, "PASS"), dict(row("x", t1, "PASS"), model=None), dict(row("x", t2, "PASS"), test_id=None)])
    warned = []
    try:
        res = MT.build(bench=d5, code_dir=code, jobs=0, use_cache=False, log=warned.append)
        lines, _ = MT.render(res)
        ok = list(res["models"]) == ["alpha"] and sum("no model name or no test id" in w for w in warned) == 2
    except Exception as e:      # the pre-fix code died in render(): sorted() over None and str
        ok = False
        print("   raised %s: %s" % (type(e).__name__, e))
    check(ok, "a row without a model name (or test id) is skipped with a warning; the table is still rendered")


def test_cache_rule(root, code):
    print("N  a slow or timed-out FAIL is cached only after it was re-measured")
    t1, t2 = BASE_IDS[0], BASE_IDS[1]

    def mk(name, model):
        d = os.path.join(root, name)
        os.makedirs(d)
        # FLAKY: the fake grader reports a time limit on its first call for this model and passes on the second
        write_jsonl(os.path.join(d, "results_new.jsonl"), [row(model, t1, "FLAKY PASS"), row(model, t2, "PASS")])
        return d, os.path.join(d, "cache.json")

    d, cache = mk("n_jobs1", "flaky-j1")
    res = MT.build(bench=d, code_dir=code, jobs=1, cache_path=cache, slow_fail_s=1.0)
    c = res["models"]["flaky-j1"]["cells"][t1]
    check(res["stats"]["rechecked"] == 1 and res["stats"]["overturned"] == 1 and c["f"] == 1,
          "--jobs 1 (the default on a 2-3 CPU host): a time limit is re-measured before it is believed (old: cached as a FAIL at once)")
    d, cache = mk("n_noconfirm", "flaky-nc")
    res = MT.build(bench=d, code_dir=code, jobs=2, cache_path=cache, confirm_timeouts=False, slow_fail_s=1.0)
    st = res["stats"]
    check(res["models"]["flaky-nc"]["cells"][t1]["f"] == 0 and st["rechecked"] == 0 and st.get("unconfirmed") == 1,
          "--no-confirm-timeouts: the unconfirmed FAIL stands for THIS run and is reported as unconfirmed")
    keys = [k for g in json.load(open(cache, encoding="utf-8"))["generations"].values() for k in g["verdicts"]]
    check(len(keys) == 1, "... and is not written to the cache (only the ordinary verdict is)")
    res2 = MT.build(bench=d, code_dir=code, jobs=2, cache_path=cache, slow_fail_s=1.0)
    st2 = res2["stats"]
    check(st2["cached"] == 1 and st2["graded"] == 1 and res2["models"]["flaky-nc"]["cells"][t1]["f"] == 1,
          "the next default run measures that row again and it passes (old: 2 rows from cache, the false FAIL kept for ever)")
    res3 = MT.build(bench=d, code_dir=code, jobs=2, cache_path=cache, slow_fail_s=1.0)
    check(res3["stats"]["graded"] == 0 and res3["models"]["flaky-nc"]["cells"][t1]["f"] == 1, "a verdict that was re-measured is cached as before")
    p = run([os.path.join(BENCH, "master_table.py"), "--data-dir", mk("n_cli", "flaky-cli")[0], "--code-dir", code,
             "--out-dir", os.path.join(root, "n_cli_out"), "--no-confirm-timeouts", "--jobs", "2", "--cache", os.path.join(root, "n_cli_cache.json")])
    check(p.returncode == 0 and "NOT re-measured" in p.stdout, "master_table.py says so on its last lines")


# ============================================================================== L (consumers of verdicts)

RETIRED = ["build_dashboard_reason.py", "build_pdf_reason.py", "build_dashboard_text.py", "build_pdf_text.py",
           "make_pdf.py", "gen_fillplan.py"]


def test_consumers(root):
    """Every script that turns rows into numbers follows protocol v2, or no longer prints numbers."""
    print("L  consumers of verdicts: score_tags.py, per_cell.py, the retired June scripts")
    r2 = os.path.join(root, "consumers")
    os.makedirs(r2)
    data, code, base, wtf, meta = make_fixture(r2)
    out = os.path.join(r2, "out")
    mt = [os.path.join(BENCH, "master_table.py"), "--data-dir", data, "--code-dir", code, "--out-dir", out, "--no-cache", "--jobs", "2"]
    st = [os.path.join(BENCH, "score_tags.py"), "--data-dir", data, "--code-dir", code, "--cells", os.path.join(out, MT.CELLS_NAME)]
    line = lambda p, tag: next((ln for ln in p.stdout.splitlines() if ln.startswith(tag + " ")), "")

    p = run(mt)
    check(p.returncode == 2, "(fixture graded; its grader crashes on one row, so the cells file is crash-marked)")
    p = run(st + ["beta", "alpha"])
    lb = line(p, "beta")
    check(p.returncode == 2 and "| c n/a |" in lb and "CRASHED" in p.stderr,
          "score_tags.py: a crash-marked cells file gives 'n/a' for coding and exit code 2, not a score (old: read the CSV, noticed nothing)")
    check("| t 2/2 |" in lb and "| r 1/2 *1(cap 1: r2) ^1" in lb,
          "score_tags.py reasoning: the retry-rescued cell is NOT counted - 1/2, marked unfinished at the cap, retry shown (old best-of: 2/2)")
    rows = [json.loads(ln) for ln in open(os.path.join(data, "results_reason3.jsonl"), encoding="utf-8")]
    best_of = sum(1 for t in ("r1", "r2") if any("PASS" in r["response"] for r in rows if r["model"] == "beta" and r["test_id"] == t))
    check(best_of == 2, "(fixture: the old any-row rule does give beta 2/2 in reasoning)")
    rf = os.path.join(data, "results_new.jsonl")
    lines = [ln.replace('"CRASH"', '"FAIL"') for ln in open(rf, encoding="utf-8").read().splitlines()]
    open(rf, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    p = run(mt)
    check(p.returncode == 0, "(fixture regraded without the crash)")
    p = run(st + ["beta", "alpha", "abort", "lengthy", "partial", "nosuch", "devone"])
    check(p.returncode == 0 and "| c 31/32 *1(cap 1) ^1 tok/s 50 |" in line(p, "beta"),
          "score_tags.py coding: from master_cells.json, base attempt - 31/32, 1 unfinished at the cap, 1 passes on a retry")
    check("| c 32/32 tok/s 50 | t 2/2 | r 2/2" in line(p, "alpha"), "score_tags.py: alpha with a WTF pass is 32/32, not 33/37")
    check("*1(aborted 1)" in line(p, "abort") and "*1(length 1)" in line(p, "lengthy") and "cap" not in line(p, "abort"),
          "score_tags.py names the kind of an unfinished generation; an engine abort is not called 'cap'")
    check("| c 20/20 (of 32) " in line(p, "partial") and "| c - | t - | r -" in line(p, "nosuch"),
          "score_tags.py: a suite run in part shows what was attempted; an unknown tag shows dashes")
    with open(os.path.join(data, "results_text.jsonl"), "a", encoding="utf-8") as fh:      # one cell at the old 19,900 threshold
        fh.write(json.dumps(row("devone", "x1", "FAIL", tier="text", ev=19994)) + "\n")
    lines = open(os.path.join(data, "results_text.jsonl"), encoding="utf-8").read().splitlines()
    lines = [ln for ln in lines[:-1] if not ('"devone"' in ln and '"x1"' in ln)] + lines[-1:]
    open(os.path.join(data, "results_text.jsonl"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    p = run(st + ["devone"])
    check("| t 1/2 |" in line(p, "devone") and "*" not in line(p, "devone").split("| t ")[1].split("|")[0],
          "score_tags.py: a wrong answer that stopped by itself at 19,994 of 20,000 is not 'capped' (the old >= 19,900 rule said it was)")

    pc = [os.path.join(BENCH, "per_cell.py"), os.path.join(code, "tests_reason3.json"), os.path.join(data, "results_reason3.jsonl")]
    p = run(pc + ["--code-dir", code])
    lb = line(p, "beta")
    check(p.returncode == 0 and re.search(r"^beta\s+1/2\s+r1:P\(50\) r2:F~\^\(50\)$", lb) is not None,
          "per_cell.py: base attempt only - beta 1/2, r2 lost at the cap (~) with a passing retry shown (^) (old best-of: 2/2 and r2:P)")
    p2 = run(pc + ["alp", "--code-dir", code])
    check(line(p2, "alpha") and not line(p2, "beta"), "per_cell.py still filters by a model substring")
    # the three kinds of an unfinished generation have three marks; printing all of them as "~" (token cap) is the old one-label defect
    kf = os.path.join(r2, "results_kinds.jsonl")
    write_jsonl(kf, [row("k-cap", "r1", "FAIL", tier="reason3", ev=20000), row("k-cap", "r2", "PASS", tier="reason3"),
                     row("k-abort", "r1", "FAIL aaaaaaaaaaaaaaaaaaaaaaaa", tier="reason3", ev=None), row("k-abort", "r2", "PASS", tier="reason3"),
                     row("k-len", "r1", "FAIL", tier="reason3", ev=9000, done_reason="length"), row("k-len", "r2", "PASS", tier="reason3"),
                     row("k-wrong", "r1", "FAIL", tier="reason3", ev=19994), row("k-wrong", "r2", "PASS", tier="reason3")])
    pk = run(pc[:2] + [kf, "--code-dir", code])
    marks = {m: (re.search(r"r1:(\S+?)\(", line(pk, m)) or [None, None])[1] for m in ("k-cap", "k-abort", "k-len", "k-wrong")}
    check(pk.returncode == 0 and marks == {"k-cap": "F~", "k-abort": "F!", "k-len": "F|", "k-wrong": "F"},
          "per_cell.py: F~ token cap, F! engine abort, F| engine length, plain F for a finished wrong answer (got %s)" % marks)
    sd = os.path.join(r2, "results_study_reason3.jsonl")
    write_jsonl(sd, [row("alpha", "r1", "PASS", tier="reason3")])
    p3 = run(pc[:2] + [sd, "--code-dir", code])
    check(p3.returncode != 0 and "sampling study" in p3.stderr and "alpha" not in p3.stdout,
          "per_cell.py refuses a results_study_* file (two sampling arms under one tag)")

    ok = True
    for name in RETIRED:
        p = run([os.path.join(BENCH, name)], cwd=r2)
        src = open(os.path.join(BENCH, name), encoding="utf-8").read()
        good = (p.returncode != 0 and "RETIRED" in p.stderr and "master_table.py" in p.stderr and not p.stdout.strip()
                and src.startswith("# RETIRED") and not os.listdir(r2) == [])
        if not good:
            print("   %s: exit %s, stdout %r, stderr %r" % (name, p.returncode, p.stdout[:80], p.stderr[:160]))
        ok = ok and good
    left = sorted(f for f in os.listdir(r2) if f not in ("data", "code", "flaky", "out", "results_study_reason3.jsonl", "results_kinds.jsonl"))
    check(ok and not left, "the %d dead June scripts exit with a message that names the replacement; they print and write nothing" % len(RETIRED))
    # no other top-level script grades rows on its own: grade_one may be called by graders, selftests and the scripts known here
    known = {"master_table.py", "build_combined.py", "score_tags.py", "per_cell.py", "quick_grade.py",
             "grader.py", "grader_text.py", "grader_reason.py",
             "scoring.py"} | set(RETIRED)          # scoring.py only states the contract in its docstring
    rogue = []
    for f in sorted(os.listdir(BENCH)):
        if not f.endswith(".py") or f in known or f.startswith("selftest_"):
            continue
        try:
            src = open(os.path.join(BENCH, f), encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        if re.search(r"\bgrade_one\s*\(", src) or re.search(r"import\s+grade_one|grade_one\s+as\s", src):
            rogue.append(f)
    check(not rogue, "no other script in the benchmark directory calls a grade_one on its own%s" % (": " + ", ".join(rogue) if rogue else ""))
    for f in ("score_tags.py", "per_cell.py"):
        src = open(os.path.join(BENCH, f), encoding="utf-8").read()
        code_only = re.sub(r'""".*?"""', "", src, flags=re.S)
        check("MT.score_rows(" in code_only and "MT.make_grade(" in code_only and "any(" not in code_only and "19900" not in code_only,
              "%s scores through master_table.score_rows (scoring.score_cell, row passed to the grader); no any(), no 19900" % f)
    # Integration pass 2026-12-07: what these two scripts PRINT about the version of the scoring rules is the version
    # scoring.py carries. Until then the help text of score_tags.py and the usage text of per_cell.py (its docstring,
    # printed when the arguments are missing) named the first version in words - under v3.0.
    named_in = lambda text: sorted(set(re.findall(r"[Pp]rotocol(?: in force:)? (v\d+(?:\.\d+)*)", text)))
    p_help = run([os.path.join(BENCH, "score_tags.py"), "--help"])
    p_usage = run([os.path.join(BENCH, "per_cell.py")])
    in_words = [f for f in ("score_tags.py", "per_cell.py")
                if re.search(r"[Pp]rotocol[ -]v\d", open(os.path.join(BENCH, f), encoding="utf-8").read())]
    check(p_help.returncode == 0 and named_in(p_help.stdout) == [scoring.PROTOCOL_VERSION]
          and p_usage.returncode != 0 and not p_usage.stdout.strip() and named_in(p_usage.stderr) == [scoring.PROTOCOL_VERSION]
          and not in_words,
          "the help text of score_tags.py and the usage text of per_cell.py name the version of the scoring rules that scoring.py "
          "carries (%s) and no other; neither file spells a version out in words (score_tags.py --help names %s, per_cell.py %s%s)"
          % (scoring.PROTOCOL_VERSION, named_in(p_help.stdout) or "none", named_in(p_usage.stderr) or "none",
             "; a version in words in: " + ", ".join(in_words) if in_words else ""))


# ============================================================================== S (study figures), P (the document)

STUDY_FILES = ("results_study_new.jsonl", "results_study_text.jsonl", "results_study_reason3.jsonl")
DOC = os.path.join(BENCH, "METHODOLOGY.md")


def test_study_table(root):
    """study_table.py: the figures METHODOLOGY.md quotes from the 2026-12-05 sampling study are DERIVED.

    The review of 2026-12-06 found the two Qwen4 coding means printed as 30.0 and 29.3 where the
    stored rows give 30.33 and 30.00 under every grader version in the tree. The fixture below has
    the study's shape and the same per-run scores, so the first half pins the arithmetic and the
    document check on synthetic rows; the last check runs the real thing.
    """
    print("S  study_table.py: the sampling study recomputed from its stored rows; the document's table is checked against it")
    r3 = os.path.join(root, "studytab")
    os.makedirs(r3)
    data, code, base, wtf, meta = make_fixture(r3)       # fake graders and the tests; its corpus rows are not read here
    INK, QW = "inkling-2-mini:latest", "qwen4:latest"
    st = os.path.join(BENCH, "study_table.py")

    # what the two model packages declare, as the study's runner recorded it (meta.declared_parameters):
    # Inkling-2-Mini declares no sampler value, Qwen4 declares temperature, top-p and top-k (and three more)
    DECL = {INK: "draft_num_predict              4",
            QW: "draft_num_predict              4; min_p                          0; presence_penalty               0; "
                "repeat_penalty                 1; temperature                    1; top_k                          20; top_p                          0.95"}

    def srow(model, tid, resp, arm, sample, tier="new", ev=100, budget=20000, dev="1", tok=100.0, **kw):
        return row(model, tid, resp, tier=tier, ev=ev, budget=budget, sample=sample, sampling=arm, tok=tok,
                   meta={"num_predict": budget, "devices": dev, "protocol_version": "v2-study",
                         "temp": 0.2 if arm == "protocol" else "model default", "declared_parameters": DECL[model]}, **kw)

    def coding_run(model, arm, sample, lost=0, capped=0, dev="1", tok=100.0):
        """One run of the 32 tasks: `capped` cells lost AT the token cap, `lost` - capped more that finished and are wrong."""
        return [srow(model, t, "FAIL" if i < lost else "PASS", arm, sample, ev=20000 if i < capped else 100, dev=dev, tok=tok)
                for i, t in enumerate(base)]

    new = []
    for s, (lost, capped) in enumerate(((4, 3), (3, 3), (3, 3)), 1):          # 28, 29, 29 - nine generations at the cap
        new += coding_run(INK, "protocol", s, lost, capped, tok=180.0)
    for s, lost in enumerate((2, 0, 0), 1):                                   # 30, 32, 32
        new += coding_run(INK, "vendor", s, lost, tok=180.0)
    for s, lost in enumerate((1, 1, 3), 1):                                   # 31, 31, 29 - on one card, 120 tok/s
        new += coding_run(QW, "protocol", s, lost, tok=120.0)
    for s in (1, 2, 3):                                                       # 30, 30, 30 - split across two cards, 100 tok/s
        new += coding_run(QW, "vendor", s, 2, dev="0,1", tok=100.0)
    # things the protocol must not count: a larger-budget retry that passes, and a stand failure before the answer
    new.append(srow(INK, base[0], "PASS", "protocol", 1, tier="new_big", budget=60000))
    new.insert(0, srow(INK, base[31], "ERROR: timeout", "vendor", 2, ev=0, ok_http=False))
    # ... and one generation that ran to its cap and PASSES: "every one a fail" must be a finding, not a fixed phrase
    qv = next(r for r in new if r["model"] == QW and r["sampling"] == "vendor" and r["sample"] == 1 and r["test_id"] == base[31])
    qv["eval_count"] = 20000
    # ... and one cell whose three samples differ in speed: 1000 tok/s on the first, 120 on the other two. The speed of
    # that cell is its median, 120; a mean over rows (or the first sample alone) would let the outlier through.
    qs = next(r for r in new if r["model"] == QW and r["sampling"] == "protocol" and r["sample"] == 1 and r["test_id"] == base[5])
    qs["tok_s"] = 1000.0
    text = [srow(m, t, "FAIL" if (m, arm, s, t) == (INK, "protocol", 2, "x2") else "PASS", arm, s, tier="text",
                 ev=16000 if (m, arm, s, t) == (INK, "protocol", 2, "x2") else 100, budget=16000, tok=0)
            for m in (INK, QW) for arm in ("protocol", "vendor") for s in (1, 2, 3) for t in ("x1", "x2")]
    reason = [srow(m, t, "FAIL" if t == "r2" else "PASS", arm, s, tier="reason3", ev=20000 if t == "r2" else 100, tok=0)
              for m in (INK, QW) for arm in ("protocol", "vendor") for s in (1, 2, 3) for t in ("r1", "r2")]
    for f, rows in zip(STUDY_FILES, (new, text, reason)):
        write_jsonl(os.path.join(data, f), rows)
    args = [st, "--data-dir", data, "--code-dir", code, "--jobs", "2"]

    p = run(args + ["--json"])
    try:
        res = json.loads(p.stdout)
    except ValueError:
        res = {"suites": {"coding": {}, "text": {}, "reason": {}}, "speed": {}}
        print("   study_table.py --json: exit %s, stderr %r" % (p.returncode, p.stderr[-600:]))
    C, T, R = res["suites"]["coding"], res["suites"]["text"], res["suites"]["reason"]
    runs = {k: v.get("runs") for k, v in C.items()}
    check(p.returncode == 0 and runs == {INK + "|protocol": [28, 29, 29], INK + "|vendor": [30, 32, 32],
                                         QW + "|protocol": [31, 31, 29], QW + "|vendor": [30, 30, 30]},
          "every (model, setting, sample) is scored as one run of the suite: 28 29 29 / 30 32 32 / 31 31 29 / 30 30 30")
    means = {k: round(v.get("mean", 0), 2) for k, v in C.items()}
    check(means == {INK + "|protocol": 28.67, INK + "|vendor": 31.33, QW + "|protocol": 30.33, QW + "|vendor": 30.0},
          "the figure of a (model, setting) is the mean of its runs: 28.67, 31.33, 30.33, 30.00")
    best_of = sum(1 for t in base if any("PASS" in r["response"] for r in new
                                         if r["model"] == INK and r["sampling"] == "protocol" and r["sample"] == 1 and r["test_id"] == t))
    check(best_of == 29 and C.get(INK + "|protocol", {}).get("runs", [0])[0] == 28,
          "the protocol applies inside a run: a larger-budget retry that passes is not counted (any-row would give 29, not 28)")
    check(C.get(INK + "|vendor", {}).get("runs", [0, 0])[1] == 32 and C.get(INK + "|vendor", {}).get("generations") == 96,
          "... and a stand failure before the answer is skipped: the answer is the base attempt, 96 generations are counted")
    e, v = C.get(INK + "|protocol", {}), C.get(QW + "|vendor", {})
    check(e.get("unfinished") == {"cap": 9} and e.get("unfinished_passed") == 0 and v.get("unfinished") == {"cap": 1}
          and v.get("unfinished_passed") == 1 and T.get(INK + "|protocol", {}).get("unfinished") == {"cap": 1}
          and all(x.get("unfinished") == {"cap": 3} for x in R.values()) and len(R) == 4,
          "unfinished generations are counted by scoring.stop_kind of the scored row, and how many of them pass is counted too")
    sp = res.get("speed", {}).get(QW, {})
    check(round(sp.get("1", {}).get("tok_s", 0)) == 120 and round(sp.get("0,1", {}).get("tok_s", 0)) == 100,
          "speed is reported per GPU placement (meta.devices): 120 tok/s on one card, 100 on two")
    rows_1 = [r["tok_s"] for r in new if r["model"] == QW and r["meta"]["devices"] == "1" and r["tok_s"]]
    check(round(sum(rows_1) / len(rows_1)) == 129 and abs(sp.get("1", {}).get("tok_s", 0) - 120.0) < 1e-9
          and sp.get("1", {}).get("cells") == 32 and sp.get("1", {}).get("n") == 96,
          "the speed of a cell is the MEDIAN over all its scored samples and the figure is the mean of the cell medians: exactly 120 "
          "over 32 cells and 96 generations (the old mean over rows gave 129 - one 1000 tok/s sample moved it)")
    D = res.get("declared", {})
    check(D.get(INK) == {} and D.get(QW, {}).get("temperature") == "1" and D.get(QW, {}).get("top_p") == "0.95"
          and D.get(QW, {}).get("top_k") == "20" and "draft_num_predict" not in D.get(QW, {}),
          "what each model package declares about sampling is read from the rows (meta.declared_parameters): nothing for one model, "
          "temperature / top-p / top-k for the other")

    p = run(args + ["--markdown"])
    table = [ln for ln in p.stdout.splitlines() if ln.startswith("|")]
    want = ["| Inkling-2-Mini | temperature 0.2 sent | 10 of 102 (9 of 96 coding, 1 of 6 text; every one a fail) | 28, 29, 29 | 28.7 | 1.7 | 1.0 | 3 of 6 |",
            "| Inkling-2-Mini | no sampler fields sent: engine defaults | 0 of 102 | 30, 32, 32 | 31.3 | 2.0 | 1.0 | 3 of 6 |",
            "| Qwen4 | temperature 0.2 sent | 0 of 102 | 31, 31, 29 | 30.3 | 2.0 | 1.0 | 3 of 6 |",
            "| Qwen4 | no sampler fields sent: package-declared (temperature 1, top-p 0.95, top-k 20) | 1 of 102 (1 of 96 coding, 0 of 6 text; 1 of them graded as a pass) "
            "| 30, 30, 30 | 30.0 | 2.0 | 1.0 | 3 of 6 |"]
    if not check(table[2:] == want and len(table) == 6, "--markdown prints the table of METHODOLOGY.md 2.13, one row per model and setting"):
        print("   got:\n   " + "\n   ".join(table))
    check("its own settings" not in p.stdout and "vendor" not in p.stdout,
          "the arm without sampler fields is named for what applied: 'engine defaults' where the package declares no sampler value, "
          "'package-declared' with the values where it does (old: 'its own settings' for both)")
    import study_table as STT
    check(STT.arm_text("vendor", None) == "no sampler fields sent" and STT.arm_text("vendor", {}) == "no sampler fields sent: engine defaults"
          and STT.arm_text("vendor", {"min_p": "0"}) == "no sampler fields sent: package-declared"
          and STT.arm_text("protocol", {"temperature": "1"}) == "temperature 0.2 sent",
          "rows that do not record the package's parameters get the bare 'no sampler fields sent'; the arm with temperature 0.2 is 'temperature 0.2 sent'")
    check(STT.arm_text("engine_default", None) == "no sampler fields sent: engine defaults"
          and STT.arm_text("vendor_declared", {"temperature": "0.7"}) == "no sampler fields sent: package-declared (temperature 0.7)"
          and STT.arm_text("unpinned", {}) == "no sampler fields sent: engine defaults",
          "rows labelled by the staged v2 runners (vendor_declared / engine_default, arm 'unpinned') are named the same way")
    # Integration pass 2026-12-07 (decision 2 of the coordinator): vendor_card is the third LABEL of the no-sampler
    # arm - the package declares nothing and the runner sent the values of the author's model card. Until then the
    # word was unknown here: such a row was an arm of its own, printed under the bare word and sorted last.
    card_text = "vendor card: the values the model's author published were sent"
    check(getattr(STT, "CARD_SENT", None) == card_text and "vendor_card" in STT.UNPINNED and "vendor_card" in STT.ARMS
          and STT.arm_text("vendor_card", None) == card_text and STT.arm_text("vendor_card", {"temperature": "1"}) == card_text
          and "no sampler fields" not in card_text,
          "a row labelled vendor_card is a row of the no-sampler arm, named for what applied - the values of the author's model "
          "card were SENT - and never 'no sampler fields sent' (old: an arm of its own under the bare word 'vendor_card')")
    card_dir = os.path.join(r3, "card")
    os.makedirs(card_dir)
    for f in STUDY_FILES:
        relabelled = [json.loads(ln) for ln in open(os.path.join(data, f), encoding="utf-8")]
        for r_ in relabelled:
            if r_["model"] == INK and r_.get("sampling") == "vendor":
                r_["sampling"] = "vendor_card"
        write_jsonl(os.path.join(card_dir, f), relabelled)
    pc_ = run([st, "--data-dir", card_dir, "--code-dir", code, "--jobs", "2", "--markdown"])
    tab_ = [ln for ln in pc_.stdout.splitlines() if ln.startswith("|")]
    if not check(pc_.returncode == 0 and len(tab_) == 6 and tab_[2] == want[0] and tab_[4:] == want[2:]
                 and tab_[3] == want[1].replace("no sampler fields sent: engine defaults", card_text) and "vendor_card" not in pc_.stdout,
                 "... and a study file in which a model's no-sampler rows carry that label is tabled like the arm it is: the row "
                 "stands where the model's no-sampler row stood, with the same figures, under the card's wording"):
        print("   exit %s\n   got:\n   %s\n   %s" % (pc_.returncode, "\n   ".join(tab_), pc_.stderr.strip()[-400:]))
    p0 = run(args)
    check(p0.returncode == 0 and "computed from all 432 scored generations" in p0.stdout and "No tie groups and no intervals" in p0.stdout
          and "median tok/s over all of its scored samples" in p0.stdout,
          "the plain output says which generations its figures come from: all 432 scored generations of this fixture (384 coding, "
          "24 text, 24 reasoning), none from one chosen sample")
    speed_ok = "Qwen4 generated about 120 tokens per second on one card and about 100 split\nacross two."
    doc = os.path.join(r3, "doc.md")

    def checked(text):
        open(doc, "w", encoding="utf-8").write(text)
        return run(args + ["--check-doc", doc])

    p = checked("## 2.13\n\n" + "\n".join(table) + "\n\nProse. " + speed_ok + "\n")
    check(p.returncode == 0 and "study figures OK" in p.stderr, "--check-doc: a document that prints this table passes")
    # the defect the review found: the Qwen4 means as they stood in the document (30.0 and 29.3), not as the rows give them
    stale = "\n".join(table).replace("| 31, 31, 29 | 30.3 |", "| 31, 31, 29 | 30.0 |").replace("| 30, 30, 30 | 30.0 |", "| 30, 30, 30 | 29.3 |")
    p = checked("## 2.13\n\n" + stale + "\n\n" + speed_ok + "\n")
    check(p.returncode == 1 and "STUDY FIGURES DIFFER" in p.stderr and p.stderr.count("the stored rows give") == 2
          and "| 30.3 |" in p.stderr and "study figures OK" not in p.stderr,
          "--check-doc: a mean the rows do not give (30.0 / 29.3 printed for 30.33 / 30.00) is exit code 1, both rows shown with what the rows give")
    p = checked("## 2.13\n\nno table here\n")
    check(p.returncode == 1 and "holds no table" in p.stderr, "--check-doc: a document without the table fails (a deleted table is not a passed check)")
    p = checked("\n".join(table) + "\n\n" + speed_ok.replace("about 120", "about 150") + "\n")
    check(p.returncode == 1 and "about 150 tokens per second on one card" in p.stderr and "120.0" in p.stderr,
          "--check-doc: the speed sentence of section 2.11 is checked against the stored rows as well")
    # a grader crash on a study row: the figures are printed for diagnosis but may not be quoted
    crash = os.path.join(r3, "crash")
    shutil.copytree(data, crash)
    rows = [json.loads(ln) for ln in open(os.path.join(crash, STUDY_FILES[0]), encoding="utf-8")]
    rows[5]["response"] = "CRASH"
    write_jsonl(os.path.join(crash, STUDY_FILES[0]), rows)
    p = run([st, "--data-dir", crash, "--code-dir", code, "--jobs", "2", "--check-doc", doc])
    check(p.returncode == 2 and "CRASHED" in p.stderr and "not to be quoted" in p.stderr and "study figures OK" not in p.stderr,
          "a grader crash on a study row is exit code 2 and the document is not declared checked")
    os.remove(os.path.join(crash, STUDY_FILES[1]))
    p = run([st, "--data-dir", crash, "--code-dir", code, "--jobs", "2"])
    check(p.returncode == 1 and "results_study_text.jsonl not found" in p.stderr and not p.stdout.strip(),
          "a missing study file is an error, not a table computed from two suites")
    left = sorted(set(os.listdir(data)) - set(STUDY_FILES) - {"results_new.jsonl", "results_text.jsonl", "results_reason3.jsonl", "models_meta.json"})
    check(not left, "study_table.py writes nothing next to the rows (no cache unless --cache is given)%s" % (": " + ", ".join(left) if left else ""))
    src = re.sub(r'""".*?"""', "", open(st, encoding="utf-8").read(), flags=re.S)
    check("scoring.score_cell(" in src and "MT.grade_rows(" in src and "MT.make_grade(" in src and "any(" not in src,
          "study_table.py scores through scoring.score_cell with the row passed to the grader; coding verdicts come from master_table.grade_rows")

    # ---- the real thing: the table printed in METHODOLOGY.md against the real study rows and the real graders
    if not os.path.exists(DOC):
        print("  SKIP  METHODOLOGY.md is not next to this script (a code-only copy) - its study table was not checked")
    elif not all(os.path.exists(os.path.join(BENCH, f)) for f in STUDY_FILES):
        print("  SKIP  the study rows (results_study_*.jsonl) are not next to this script - METHODOLOGY.md's study table was not checked against them")
    else:
        p = run([st, "--check-doc", DOC])
        if not check(p.returncode == 0 and "study figures OK" in p.stderr,
                     "METHODOLOGY.md 2.13 prints what the stored study rows give under the current graders (real rows, real graders)"):
            print("   exit %s\n   %s" % (p.returncode, p.stderr.strip()[-3000:].replace("\n", "\n   ")))


def test_document():
    """METHODOLOGY.md against the code it describes. Only statements that can be checked mechanically."""
    print("P  METHODOLOGY.md against the code")
    if not os.path.exists(DOC):
        print("  SKIP  METHODOLOGY.md is not next to this script (a code-only copy)")
        return
    doc = open(DOC, encoding="utf-8").read()
    flat = re.sub(r"\s+", " ", doc)
    named = sorted(set(re.findall(r"python(?: -B)? ([a-z_0-9]+\.py)", doc)) | set(re.findall(r"`([a-z_0-9]+\.py)`", doc)))
    gone = [f for f in named if not os.path.exists(os.path.join(BENCH, f))]
    check(len(named) >= 10 and not gone, "every script the document names exists (%d names)%s" % (len(named), ": missing " + ", ".join(gone) if gone else ""))
    m = re.search(r"Retired on [^\n]*?:(.*?)\. They were", flat)
    listed = sorted(re.findall(r"`([a-z_0-9]+\.py)`", m.group(1))) if m else []
    check(listed == sorted(RETIRED), "the retired scripts it lists are the ones that do exit with a message")
    check(("currently `%s`" % scoring.PROTOCOL_VERSION) in doc and ("longer than %d seconds" % MT.SLOW_FAIL_S) in flat,
          "protocol version and the slow-fail threshold in the text are the values in the code")
    # one table, one sampler setting: what the document says must be what load_rows does (section M)
    accepted_clause = re.search(r"re-run\s+completely under [^.]{0,80} is accepted", flat)
    check(accepted_clause is None and "one sampler setting" in flat and "results_study_" in doc and "study_table.py" in doc
          and getattr(MT, "TABLE_SAMPLING", None) == "protocol" and "temperature 0.2" in doc,
          "the document states the rule the code enforces - one sampler setting per table, other settings are studies - "
          "and no longer says a re-run under another setting is accepted")
    check(re.search(r"primary arm sends \*?no\*? sampler fields", flat) is not None and "bench_v2.ps1" in doc
          and re.search(r"at\s+least 3", flat) is not None,
          "the no-sampler, three-sample policy is stated together with the runner it applies to (bench_v2.ps1)")
    stale = [s for s in ("| 30.0 |\n| Qwen4 | its own settings | 0 of 126 | 29.3 |", "rose by 2.7 tasks") if s in doc]
    check(not stale, "the two Qwen4 means the review found wrong (30.0 / 29.3) are gone")

    # ---- second review of 2026-12-06: the statements it found untrue, against the code and the data
    quoted = lambda phrase: flat.count(phrase) == flat.count('"' + phrase)        # only as a quotation of the old text
    check(quoted("temperature 0.2 and nothing else") and "also pinned top-p 0.9 and top-k 40" in flat
          and re.search(r"not (run )?one identical sampler", flat) is not None,
          "the short form 'temperature 0.2 and nothing else' is gone (except where the old text is quoted): the document says what "
          "each engine's runner sent and that this is not one identical sampler")
    check(quoted("its own settings") and "package-declared" in doc and "engine defaults" in doc and "no sampler fields sent" in doc,
          "'its own settings' is gone (except as a quotation): the arm is 'no sampler fields sent', and what applied is either "
          "'package-declared' or 'engine defaults'")
    check("hidden asserts" not in doc and "amber cell" not in doc, "the coding checks are no longer summed up as 'hidden asserts'; no marker is documented that the page cannot show")
    try:
        tests, order = MT.load_tests()
    except OSError:
        tests, order = {}, []
    if not tests:
        print("  SKIP  the test definitions are not next to this script - section 1's list of coding checks was not compared with them")
    else:
        base = [t for t in order if not MT.is_wtf(t)]
        shown = sorted(t for t in base if tests[t].get("verify_type") in ("python", "project") and "assert " in tests[t].get("prompt", ""))
        not_run = sorted(t for t in base if tests[t].get("verify_type") == "structural")
        sql = sorted(t for t in base if tests[t].get("verify_type") == "sqlite")
        hidden = [t for t in base if tests[t].get("verify_type") == "python" and t not in shown]
        check([t.split("_")[0] for t in shown] == ["t09", "t21", "t22", "t23", "t24", "t25", "t", "t"] and [t.split("_")[0] for t in not_run] == ["t10"]
              and [t.split("_")[0] for t in sql] == ["t06", "t15", "t20"] and len(hidden) == 20
              and all(x in flat for x in ("20 Python tasks", "t09, the five two-file bug-fix tasks t21-t25 and the two long-context tasks",
                                          "3 SQL tasks (t06, t15, t20)", "t10 (an HTML clock) is not executed at all")),
              "section 1 describes the coding checks as the test definitions have them: 20 tasks with asserts the prompt does not show; "
              "t09, t21-t25 and the long-context tasks with the failing test in the prompt; 3 SQL tasks; t10 not executed")
        more = all(len([ln for ln in (tests[t].get("asserts") or tests[t].get("test_code") or "").splitlines() if ln.strip().startswith("assert")])
                   > len([ln for ln in tests[t]["prompt"].splitlines() if "assert " in ln]) for t in shown)
        check(more and "together with further asserts" in flat, "... and where the prompt shows the failing test, the grader does run more asserts than it shows")
    third = 1 / 3
    check("38.9" in doc and abs(MT.effective_n([(third, 32), (third, 10), (third, 10)]) - 38.9) < 0.05 and "sqrt(" in doc
          and "K^2 * (F - l)^2" in doc and "K^2 * (u - F)^2" in doc and "pooled count" in flat,
          "section 2.5 gives the interval of I itself (the square-and-add formula) and the effective sample size at equal weights, 38.9")
    I, lo, hi = MT.integral_interval([(third, 30, 32), (third, 10, 10), (third, 9, 10)])
    wl, wu = MT.wilson(30, 32)
    check(("`I` is %.3f and the interval is %.3f to %.3f" % (I, lo, hi)) in flat and ("coding 30/32: %.3f to %.3f" % (wl, wu)) in flat,
          "... and its worked example is what the code gives (30/32, 10/10, 9/10: I = %.3f, %.3f to %.3f)" % (I, lo, hi))
    check("run-to-run" in flat or "between two runs of the same model" in flat, "... and says that the interval does not cover the variation between runs")
    check("are accepted: that is a pass fraction" not in flat and "one generation per cell" in flat.lower() and "results_v2_" in doc
          and "median over all of its scored samples" in flat,
          "the document no longer invites several generations per cell into the published tables; it says where such data lives "
          "and that its speed and tokens are medians over all scored samples")
    # Where the v2 runner set is installed. The workstation cannot see the GPU machine. Until 2026-12-08 the document said
    # in its own words which state of the set that machine holds, and this check held the sentence against the deployment
    # receipt in three states (copied and current / an earlier state copied / not deployed). The sentence went out of date
    # twice all the same, because every copy and every change of the staged set asked for an edit of the document. Since
    # the pass after the fourth external review the document states only what does not change with a copy and points to
    # the receipt. Checked here: it points there and no longer names a state; the receipt and the program it names exist,
    # and that program prints the line the document quotes; and the one statement that IS tied to the receipt - no model
    # has been run with any state of the set - is in the document exactly while every receipt of the chain records 0 runs
    # and no v2 results file exists.
    import hashlib as _hl                                    # used further down as well (the pinned list of text t04)
    _rc_dir = os.path.join(BENCH, "_staging_runners_v2")
    _runs, _chain = 0, 0
    try:
        _rc = json.load(open(os.path.join(_rc_dir, "DEPLOYED_gpu_host.json"), encoding="utf-8"))
        while isinstance(_rc, dict):
            _chain += 1
            _n = _rc.get("model_runs_with_this_set")
            _runs = None if (_runs is None or isinstance(_n, bool) or not isinstance(_n, int)) else _runs + _n
            _rc = _rc.get("previous_receipt")
    except (OSError, ValueError):
        _runs, _chain = None, 0
    try:
        import io as _io
        import selftest_runner_deploy as _RD
        _buf = _io.StringIO()
        _RD.print_receipts(_rc_dir, _buf)
        _line = _buf.getvalue()
    except Exception as _e:                                  # the program is not there, or no longer has that function
        _line = "%s: %s" % (type(_e).__name__, _e)
    _state_words = [w for w in ("the set was also copied to the GPU machine", "has not been copied to the GPU machine again",
                                "that machine holds the set of", "has not been deployed to the GPU machine",
                                "No model has been run with the set yet", "No model has been run with either state of the set",
                                "is installed on the GPU machine") if w in flat]
    _points = ("Which state of the set the GPU machine holds is not written in this document" in flat
               and "`_staging_runners_v2\\DEPLOYED_gpu_host.json`" in doc and "`RECEIPT gpu-host:`" in doc
               and "`python -B selftest_runner_deploy.py` prints a line that begins" in flat
               and "`_staging_runners_v2\\DEPLOY.md`, section 0" in flat and os.path.isfile(os.path.join(_rc_dir, "DEPLOY.md")))
    # Since 2026-12-09 the GPU machine runs Benchmark v2.0 with the set (pilot and main run; their rows are kept apart
    # from this directory and the receipts were not updated for runs), so the sentence "No model has been run with any
    # state of the set" became false while the receipts still recorded 0 runs. Since R3 the document says instead that
    # no row of the CORPUS was made with the set and that the rows it made are rows of Benchmark v2.0. It also says that
    # the receipt does not count those runs; that sentence stands exactly while every receipt of the chain records 0 runs.
    _no_run_said = "No model has been run with any state of the set" in flat
    _v2_rows_said = ("No row of the corpus was made with any state of the set" in flat
                     and "The rows the set has made are rows of Benchmark v2.0" in flat)
    _receipt_said = "The receipt does not count the runs of Benchmark v2.0" in flat
    check(quoted("Every new row stores") and "very new row stores" not in flat.replace('"Every new row stores', "")
          and "_staging_runners_v2" in doc and _points and not _state_words and _chain >= 1 and "RECEIPT gpu-host:" in _line
          and not _no_run_said and _v2_rows_said and _receipt_said == (_runs == 0),
          "the document does not say that new rows are being written with the new fields; about the GPU machine it names no state "
          "of the runner set (state sentences found: %s) and points to the receipt DEPLOYED_gpu_host.json and to the RECEIPT line of "
          "selftest_runner_deploy.py (%s; the program prints: %s); and it says that no row of the corpus was made with the set and "
          "that the rows the set made are rows of Benchmark v2.0 (%s), not that no model has been run with it (%s; %d receipt(s) "
          "in the chain, they record %s run(s)); that the receipt does not count the runs of Benchmark v2.0 is said exactly "
          "while the receipts record 0 runs (%s)"
          % (_state_words or "none", "it does" if _points else "it does NOT", _line.strip()[:60] or "nothing",
             "said" if _v2_rows_said else "not said", "said" if _no_run_said else "not said", _chain, _runs,
             "said" if _receipt_said else "not said"))
    check("counts a family once" in flat and "always counts every row" not in flat,
          "section 2.10 says that every table counts a family once while the switch is on")
    check("summary_table.py --update-doc" in doc and "summary_table.py --check-doc" in doc and "### 4.5" in doc
          and "(pre-audit graders" in doc and "No score, pass count or place in this subsection is the published one" in flat,
          "section 4.1 is labelled as pre-audit throughout, and 4.5 names the two commands that check and regenerate it")

    # ---- repair after the review of the second pass: statements the reviewer found untrue or self-contradictory
    print("P2 METHODOLOGY 2.1 and section 8 against the Benchmark v2.0 checkers")
    v2 = os.path.join(BENCH, "v2")
    names = {"coding": "coding", "reasoning": "reasoning", "longctx_code": "long-context code", "agentic": "agentic", "text": "text"}
    if not all(os.path.exists(os.path.join(v2, s, "checker.py")) for s in names):
        print("  SKIP  the v2 checkers (v2\\<suite>\\checker.py) are not next to this script - sections 2.1 and 8 were not compared with them")
    else:
        strip = lambda s: re.sub(r"#.*", "", re.sub(r'"""[\s\S]*?"""', "", s))        # code only: no docstrings, no comments
        csrc = {s: open(os.path.join(v2, s, "checker.py"), encoding="utf-8").read() for s in names}
        calls = {s: "score_cell(" in strip(csrc[s]) for s in names}
        listed = ", ".join(names[s] for s in ("coding", "reasoning", "text", "longctx_code", "agentic"))    # the order the document uses
        check(all(calls.values()) and ("the five checkers of Benchmark v2.0 (%s) apply the same cell rule" % listed) in flat
              and "does not go through `scoring.score_cell`" not in flat and "falls back to plain averaging" not in flat
              and "it scores nothing when it cannot import" not in flat,
              "section 2.1 says that the five v2 checkers apply the cell rule of scoring.score_cell, and each of them does use it "
              "(%s); what the document used to say of single checkers - the text checker's exit codes, the reasoning checker's "
              "fallback - is gone with the code it described" % ", ".join("%s: %s" % (names[s], "yes" if calls[s] else "NO") for s in names))
        v2_results = v2_result_files(BENCH)
        check(("No v2 results file is in the benchmark directory" in flat) == (not v2_results)
              and ("while the benchmark directory holds no `results_v2_*.jsonl` file" in flat),
              "... and its remark that no v2 results file is in the benchmark directory is true of this directory (%s)"
              % (", ".join(v2_results) if v2_results else "none found"))
        kinds = {s: all(w in csrc[s] for w in ("cap", "length", "aborted")) and "unfinished" in csrc[s] for s in names}
        check(all(kinds.values())
              and 'any unfinished generation - token budget, engine "length", engine abort - is a fail without exception' in flat
              and "A checker gives the same verdict when it runs on its own, without the benchmark's modules" in flat,
              "section 8 states the rule Benchmark v2.0 does NOT share with the published tables - an unfinished generation always "
              "fails, and the reason names which of the three kinds it was - and every checker names the three kinds (%s)"
              % ", ".join("%s: %s" % (names[s], "yes" if kinds[s] else "NO") for s in names))
        # ... and the same sentence against what the checkers DO (the check above only finds the words in their source).
        # Each checker is asked in a process of its own - the five modules share one name - to grade a row of each
        # unfinished kind. Where a test of the suite passes on a plain "Final answer: <expected>" when the generation
        # finished, that same answer is used, so that "without exception" is shown and not only asserted; the agentic
        # rows say that the files passed the hidden tests. Nothing here runs model code: an unfinished row is refused
        # before anything is executed, and a suite whose tests carry no plain expected value is not searched.
        probe = r'''
import json, os, sys
sys.dont_write_bytecode = True
d = os.path.join(sys.argv[1], sys.argv[2])
sys.path.insert(0, d)
out = {}
try:
    import checker
    blob = json.load(open(os.path.join(d, "tests.json"), encoding="utf-8"))
    tests = blob["tests"] if isinstance(blob, dict) else blob
    def rows(t, text):
        b = int(t.get("budget_tokens") or 32000)
        base = {"model": "probe", "test_id": t["id"], "ok_http": True, "response": text}
        m = {"num_predict": b, "max_tokens": b}
        return {"finished": dict(base, eval_count=50, done_reason="stop", meta=dict(m)),
                "cap": dict(base, eval_count=b, done_reason="stop", meta=dict(m)),
                "length": dict(base, eval_count=50, done_reason="length", meta=dict(m)),
                "aborted": dict(base, meta=dict(m))}
    if sys.argv[2] == "agentic":
        import harness
        t = tests[0]
        for ended in ("token_budget", "length_cut", "engine_abort", "wall_clock_cut"):
            row = {"model": "probe", "test_id": t["id"], "ok_http": True, "response": "",
                   "meta": {"ended_by": ended, "tool_calls": 3, "max_tokens": int(t.get("budget_tokens") or 32000),
                            "hidden": {"ok": True, "reason": "all hidden tests pass"}}}
            ok, why = checker.grade_one(t, "", row=row, replay=False)
            out[ended] = [harness.stop_kind(row), bool(ok), str(why)[:240]]
    else:
        pick, text = None, None
        for t in tests[:12]:
            if isinstance(t.get("expected"), bool) or not isinstance(t.get("expected"), (str, int, float)):
                continue
            cand = "Final answer: %s" % (t["expected"],)
            try:
                ok = checker.grade_one(t, cand, row=rows(t, cand)["finished"])[0]
            except Exception:
                ok = False
            if ok:
                pick, text = t, cand
                break
        out["passing_answer"] = pick is not None
        t, text = (pick, text) if pick is not None else (tests[0], "x = 1")
        for name, row in rows(t, text).items():
            if name == "finished" and pick is None:
                continue
            ok, why = checker.grade_one(t, text, row=row)
            out[name] = [bool(ok), str(why)[:240]]
except Exception as e:
    out = {"error": "%s: %s" % (type(e).__name__, e)}
print(json.dumps(out))
'''
        got = {}
        for s in names:
            p = subprocess.run([PY, "-B", "-c", probe, v2, s], capture_output=True, text=True,
                               env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1"))
            try:
                got[s] = json.loads(p.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                got[s] = {"error": "exit code %s: %s" % (p.returncode, (p.stderr or p.stdout).strip()[-200:])}
        word = {"cap": ("cap", "token budget"), "length": ("length",), "aborted": ("abort",)}
        single = [s for s in names if s != "agentic"]

        def refuses(s):
            g = got[s]
            return ("error" not in g and all(k in g and g[k][0] is False and "unfinished" in g[k][1].lower()
                                             and any(w in g[k][1].lower() for w in word[k]) for k in word)
                    and len({g[k][1] for k in word}) == 3 and (not g.get("passing_answer") or g.get("finished", [None])[0] is True))
        shown = [s for s in single if "error" not in got[s] and got[s].get("passing_answer")]
        ag = got["agentic"]
        ag_kinds = {e: (ag.get(e) or [None, None, ""]) for e in ("token_budget", "length_cut", "engine_abort", "wall_clock_cut")}
        ag_ok = ("error" not in ag and [ag_kinds[e][0] for e in ("token_budget", "length_cut", "engine_abort")] == ["cap", "length", "aborted"]
                 and all(v[1] is False and "unfinished generation" in v[2] for v in ag_kinds.values()))
        fourth = ag_kinds["wall_clock_cut"][0] == "wall_clock"
        says_fourth = ("has a fourth kind of its own" in flat and "(`wall_clock`)" in doc
                       and "also when the files the run left behind pass the hidden tests" in flat)
        check(all(refuses(s) for s in single) and ag_ok and fourth == says_fourth,
              "... and that is what each checker does with a row of each kind: a token-cap row, an engine-'length' row and an "
              "engine-abort row are fails whose reasons name the kind, in %s; a finished answer that passes fails as soon as the "
              "same row is unfinished (shown on: %s); the agentic checker fails an unfinished run whose files passed the hidden "
              "tests, and its fourth kind - the run's time limit cut a generation (`wall_clock`) - %s and the document %s%s"
              % (", ".join("%s: %s" % (names[s], "yes" if refuses(s) else "NO") for s in single),
                 ", ".join(names[s] for s in shown) or "no suite - none passes a plain 'Final answer: <expected>'",
                 "exists" if fourth else "does not exist", "says so" if says_fourth else "does not say so",
                 "".join("; %s: %s" % (names[s], got[s]["error"]) for s in names if "error" in got[s])))
        if not shown:
            print("  NOTE  no single-turn v2 suite passes a plain 'Final answer: <expected>' on one of its first tests, so 'without "
                  "exception' was checked on unfinished rows only (each suite's own selftest holds the full cases)")
        missing = [f for f in ("README.md", "RUN_PLAN.md") if not os.path.exists(os.path.join(v2, f))]
        readmes = [s for s in names if not os.path.exists(os.path.join(v2, s, "README.md"))]
        check(not missing and not readmes and "`bench\\v2\\README.md`" in doc and "`bench\\v2\\RUN_PLAN.md`" in doc,
              "section 8 points to bench\\v2\\README.md and bench\\v2\\RUN_PLAN.md for the rules and the run plan of Benchmark v2.0, "
              "and to the README of each suite: the files exist%s"
              % ((" - MISSING: " + ", ".join(missing + ["%s\\README.md" % s for s in readmes])) if missing or readmes else ""))
        # ... and the four rules section 8 says were changed on 2026-12-08 stand where it says they stand (the pass after
        # the fourth external review; what the rules DO is checked by v2\selftest_aggregate_v2.py and selftest_runners.ps1)
        if not missing:
            v2_readme, v2_plan = (re.sub(r"\s+", " ", open(os.path.join(v2, f), encoding="utf-8").read()) for f in ("README.md", "RUN_PLAN.md"))
            speed_p = os.path.join(BENCH, "bench_speed.ps1")
            speed_src = open(speed_p, encoding="utf-8-sig").read() if os.path.exists(speed_p) else ""
            where = {"the weights of the score (README.md and RUN_PLAN.md)": "They were fixed on 2026-12-08" in v2_readme and "They were fixed on 2026-12-08" in v2_plan,
                     "the league rule (both)": "only when BOTH hold" in v2_readme and "only when BOTH hold" in v2_plan,
                     "the samples of the pilot (RUN_PLAN.md)": "-Suite agentic" in v2_plan and "-Samples 3" in v2_plan and "DECIDED on 2026-12-08 - three samples from the start" in v2_plan,
                     "the speed definition (bench_speed.ps1)": re.search(r'(?m)^\$SpeedSet\s*=\s*"speed-2"', speed_src) is not None}
            check("Four things were changed there on 2026-12-08, after the fourth external review and before any row existed" in flat
                  and "(the definition `speed-2`, at the head of `bench_speed.ps1`)" in flat and all(where.values()),
                  "section 8 names four rules of Benchmark v2.0 that were changed on 2026-12-08 and where each is written down; "
                  "each is there (%s)" % ", ".join("%s: %s" % (k, "yes" if v_ else "NO") for k, v_ in where.items()))
            # ... and the numbers section 8 quotes for the sets of 24 FIXED seeds are those of bench\v2\README.md, which
            # v2\selftest_aggregate_v2.py holds against the tables in the READMEs of the suites. (They are measurements on
            # named seeds and do not move with the live seed.)
            w_cod = re.search(r"at least (\d+) for every coding task", v2_readme)
            w_agn = re.search(r"(\d+) to \d+ opening messages for the six agentic tasks", v2_readme)
            w_doc = re.search(r"every task of every suite shows at least (\d+) different prompt texts", flat)
            in_reasoning = "passes on 30 of the 672 task-seeds, 16 of them on the four tasks whose answer is one of a few labels"
            check(w_cod is not None and w_agn is not None and w_doc is not None
                  and int(w_doc.group(1)) == min(int(w_cod.group(1)), int(w_agn.group(1)))
                  and "24 for every task of reasoning, text and long-context code" in v2_readme
                  and in_reasoning in flat and in_reasoning in v2_readme
                  and "none, for every task of coding, text, long-context code and agentic" in v2_readme
                  and "passes none of the 24 sets for any task of coding, text, long-context code and agentic" in flat,
                  "section 8, the seed: what the document quotes as measured on 24 fixed seeds - the fewest prompt texts of a task, "
                  "where the public reference answer passes - is what bench\\v2\\README.md says (fewest texts there: coding %s, "
                  "agentic %s; here: %s)" % tuple(m_.group(1) if m_ else "not found" for m_ in (w_cod, w_agn, w_doc)))

    # ---- METHODOLOGY 2.13: where the label of the no-sampler arm is written, and where study rows go (second review,
    #      finding 6 / suggestion 3 and finding 4 - the parts that waited for the agentic harness and for the runners)
    print("P2b METHODOLOGY 2.13 against the v2 runners and the agentic harness")
    h_dir = os.path.join(v2, "agentic")
    src_of = {}
    for f in ("bench_v2.ps1", "repro_meta.ps1", "bench_new_model.ps1", "bench_new_text.ps1", "bench_new_reason.ps1", "bench_lcpp_suite.ps1"):
        if os.path.exists(os.path.join(BENCH, f)):
            with open(os.path.join(BENCH, f), encoding="utf-8-sig") as fh:
                src_of[f] = fh.read()
    if len(src_of) < 6 or not os.path.exists(os.path.join(h_dir, "harness.py")):
        print("  SKIP  the v2 runner scripts or v2\\agentic\\harness.py are not next to this script - section 2.13 was not compared with them")
    else:
        # The label. The single-turn runners write it into `sampling` and meta.sampling themselves. For the agentic suite
        # bench_v2.ps1 hands it to the harness as meta.sampling only if the harness answers the wrapper's question with yes.
        runners = ("bench_new_model.ps1", "bench_new_text.ps1", "bench_new_reason.ps1", "bench_lcpp_suite.ps1")
        lib = src_of["repro_meta.ps1"]
        top_level = all('$rec["sampling"] = $meta["sampling"]' in src_of[f] for f in runners)
        in_meta = ('$meta["sampling"] = (Get-BenchRowLabel ' in lib and '$m["sampling"] = (Get-BenchRowLabel ' in lib
                   and '$script:BenchLabelDeclared = "vendor_declared"' in lib and '$script:BenchLabelEngine   = "engine_default"' in lib)
        wsrc = src_of["bench_v2.ps1"]
        asks = re.search(r'function Test-HarnessReadsLabels \{\s*\$code = "([^"\n$`]*)"', wsrc)
        hands = ('$pairs["sampling_label"] = [string]$m["sampling"]' in wsrc
                 and 'if ($labelsRead -and (@($script:BenchLabelDeclared, $script:BenchLabelEngine) -contains [string]$m["sampling"])) '
                     '{ $pairs["sampling"] = [string]$m["sampling"] }' in wsrc)
        answer = "nothing: the question was not found in bench_v2.ps1"
        if asks:
            p = subprocess.run([PY, "-B", "-c", asks.group(1), h_dir], capture_output=True, text=True)
            answer = p.stdout.strip() if p.returncode == 0 else "exit code %s" % p.returncode
        reads = answer == "LABELS-READ"
        says_five = ("This holds for all five suites" in flat
                     and "The four single-turn suites carry it in the row's `sampling` field and in `meta.sampling`" in flat
                     and "the row carries it in `meta.sampling` and `meta.sampling_label`" in flat)
        check(top_level and in_meta and hands and asks is not None and reads == says_five,
              "section 2.13 says where the v2 runners write the label vendor_declared / engine_default, as the code has it: the "
              "single-turn runners in `sampling` and meta.sampling; bench_v2.ps1 hands it to the agentic harness as meta.sampling "
              "when the harness reads the labels as its no-sampler arm - asked with bench_v2.ps1's own one-liner, "
              "v2\\agentic\\harness.py answers %s, and the document %s that all five suites carry the label"
              % (answer, "says" if says_five else "does not say"))
        # what the harness itself calls a request without sampler fields - the word it writes into meta.sampling on its own
        p = subprocess.run([PY, "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import harness; print(harness.sampling_arm({}))", h_dir],
                           capture_output=True, text=True)
        own_word = p.stdout.strip() if p.returncode == 0 else "exit code %s" % p.returncode
        # ... and the field it does NOT write on its own. meta.sampling_label exists in a row only because bench_v2.ps1
        # hands it over (`hands` above); harness.py has no such field, so its source does not hold the name at all. Until
        # the review of 2026-12-06 the sentence said the harness writes `vendor` "there" - in both fields - and this
        # check, which looked at the word alone, passed on it.
        with open(os.path.join(h_dir, "harness.py"), encoding="utf-8-sig") as fh:
            no_label_field = "sampling_label" not in fh.read()
        says_own_word = ("Started without the wrapper, the harness writes `%s` in `meta.sampling`, its own word for the arm" % own_word) in flat
        says_no_label = "its own word for the arm, and no `meta.sampling_label`;" in flat
        # Which words the harness reads as that one arm is asked of the harness (integration pass 2026-12-07: until
        # then this check held the sentence against three words typed here, and the third label of the arm,
        # vendor_card, could be in the document or in the harness without the other).
        p = subprocess.run([PY, "-B", "-c", "import sys, json; sys.path.insert(0, sys.argv[1]); import harness; "
                            "print(json.dumps([harness.NO_SAMPLER_ARM] + list(harness.NO_SAMPLER_LABELS)))", h_dir],
                           capture_output=True, text=True)
        try:
            arm_words = [str(w) for w in json.loads(p.stdout.strip().splitlines()[-1])] if p.returncode == 0 else []
        except (ValueError, IndexError):
            arm_words = []
        listed_words = (", ".join("`%s`" % w for w in arm_words[:-1]) + " and `%s`" % arm_words[-1]) if len(arm_words) > 1 else "(nothing)"
        check(says_own_word and says_no_label == no_label_field and "the harness writes `vendor` there" not in flat
              and (("read %s as one arm" % listed_words) in flat) == reads and len(re.findall(r"read `vendor`, [^.;]{0,120} as one arm", flat)) == 1,
              "... and what it says of the harness on its own - it writes `vendor` in meta.sampling and no meta.sampling_label, and "
              "reads %s as one arm - is what harness.py does (its word for a request without sampler fields: %s; the "
              "name sampling_label %s in harness.py, and the document %s that the harness writes no such field; reads the labels: %s)"
              % (listed_words, own_word, "does not occur" if no_label_field else "occurs", "says" if says_no_label else "does not say",
                 "yes" if reads else "no"))
        # Where a sampled or no-sampler run of the corpus suites goes: the runners route it themselves and refuse a corpus file.
        routes = ('return (Join-Path $BenchDir ("results_study_" + ($MainName -replace \'^results_\', \'\')))' in lib
                  and "if ($Sampled -or ((Get-BenchArm $Sampling) -eq $script:BenchArmUnpinned))" in lib)
        mains = sorted(set(re.findall(r'Get-BenchResultsFile \$bench "(results_[a-z0-9]+\.jsonl)"', "".join(src_of[f] for f in runners[:3]))
                           + re.findall(r'\$resN="(results_[a-z0-9]+\.jsonl)"', src_of["bench_lcpp_suite.ps1"])))
        study = sorted("results_study_" + m[len("results_"):] for m in mains)
        uses = all("Get-BenchResultsFile $bench " in src_of[f] for f in runners)
        refuses = ("function Get-BenchResultsFileProblem" in lib and "is a corpus file" in lib
                   and all("Get-BenchResultsFileProblem $ResultsFile $custom $sampled $Sampling" in src_of[f]
                           for f in ("bench_new_model.ps1", "bench_lcpp_suite.ps1"))
                   and not any("$ResultsFile" in src_of[f] for f in ("bench_new_text.ps1", "bench_new_reason.ps1")))
        said = ("The v2 runners keep them out by themselves" in flat and "the runner writes its rows to `results_study_<suffix>.jsonl`" in flat
                and all(("`%s`" % f) in flat for f in study)
                and "it refuses to start when a corpus file is named as the results file of such a run" in flat)
        check(routes and uses and refuses and study == sorted(STUDY_FILES) and said and "has a results file of its own" not in flat,
              "section 2.13 says that the v2 runners send a sampled or no-sampler run of the corpus suites to results_study_<suffix>.jsonl "
              "by themselves and refuse a corpus file for it, as the runner scripts have it (%s - the files study_table.py reads)"
              % ", ".join(study))

    print("P3 the protocol version: two components, one rule (section 7), a generated history (section 3.1); small statements")
    sec7 = flat[flat.index("## 7. Changing the protocol"):] if "## 7. Changing the protocol" in flat else ""
    cut = lambda a, b: flat[flat.index(a):flat.index(b)] if a in flat and b in flat and flat.index(a) < flat.index(b) else ""
    sec31 = cut("### 3.2", "## 4. Measured effect")              # the second-review corrections (v2.1); section 3.1 is now the history
    hist = scoring.PROTOCOL_HISTORY
    minor = next((v for v, _, _ in hist if v.endswith(".1")), None)
    check("moves a score or a place of the default view on the stored corpus is a new protocol version" not in flat
          and "the protocol version therefore stays" not in flat
          and "Raised when a change moves a stored verdict, a score or a place" in sec7
          and "Raised when the contract, a guard, an interval or the reading of an edge-case row changes without moving any stored verdict" in sec7
          and "The version is not tied to what today's corpus happens to contain in any other way" in sec7
          and "What a grader checks (2.9) is not part of the protocol version" not in flat
          and minor is not None and ("By the rule of section 7 that is a new minor version: %s." % minor) in sec31,
          "section 7 states the two-component rule - major when a stored verdict, score or place moves, minor when the contract, a guard, "
          "an interval or the reading of an edge-case row changes without that - and section 3.2 files the second-review corrections "
          "as the minor version %s (old: 'moves no score and no place of the default view keeps the version', which tied the version "
          "to the content of the corpus and left two rule sets under one label)" % minor)
    # Section 7: "every change of the version adds ... a subsection to section 3 with the measurement". Held here for every
    # version of the history after the first, so that a new entry in scoring.py without its subsection fails (v4.1, the
    # reading of a recorded token budget, was the first version added after this check existed).
    heads = {v: [ln for ln in doc.split("\n") if ln.startswith("### 3.") and ("Version %s:" % v) in ln] for v, _, _ in hist[1:]}
    minors = [v for v, _, _ in hist[1:] if not v.endswith(".0")]
    no_head = [v for v, h in heads.items() if len(h) != 1]
    not_filed = [v for v in minors if ("By the rule of section 7 that is a new minor version: %s." % v) not in sec31]
    check(not no_head and not not_filed,
          "section 3 has one subsection for each version after %s (%s; without one: %s), and each minor version is filed there 'by the "
          "rule of section 7' as a new minor version (%s; not filed: %s)"
          % (hist[0][0], ", ".join(heads), ", ".join(no_head) or "none", ", ".join(minors), ", ".join(not_filed) or "none"))
    sec35 = cut("### 3.5", "## 4. Measured effect")
    said35 = ["### 3.5 Version v4.1: what is read as the token budget a row records (2026-12-08)",
              "moves no stored verdict, no score and no place",
              "By the rule of section 7 that is a new minor version: v4.1."]
    check(all(s_ in sec35 for s_ in said35) and "(3.5)" in flat[:flat.index("## 1. Terms and what is measured")],
          "section 3.5 files the reading of a recorded token budget as the minor version v4.1 - no stored verdict, score or place moved - "
          "and the head of the document names that step next to the three grader rules of the same review (missing: %s)"
          % ([s_ for s_ in said35 if s_ not in sec35] or "nothing"))
    import summary_table as ST
    problems = ST.check_history(DOC)
    check(not problems and ST.HIST_BEGIN in doc and all(("| `%s`" % v) in doc and d in doc for v, d, _ in hist)
          and ("| `%s` (current) |" % scoring.PROTOCOL_VERSION) in doc,
          "section 3.1: the history of the protocol version in the document IS scoring.PROTOCOL_HISTORY - %d versions, %s marked as "
          "current%s" % (len(hist), scoring.PROTOCOL_VERSION, ("; " + problems[0][:300]) if problems else ""))
    tmpdoc = os.path.join(tempfile.mkdtemp(prefix="selftest_hist_"), "doc.md")
    try:
        for what, text in (("another current version", doc.replace("| `%s` (current) |" % scoring.PROTOCOL_VERSION, "| `v9.9` (current) |")),
                           ("a reworded reason", doc.replace("| %s | %s" % (hist[-1][1], hist[-1][2][:1].upper() + hist[-1][2][1:30]),
                                                             "| %s | Something else entirely: %s" % (hist[-1][1], hist[-1][2][:30]))),
                           ("a dropped version", "\n".join(ln for ln in doc.split("\n") if not ln.startswith("| `%s` |" % hist[0][0]))),
                           ("no block at all", doc.replace(ST.HIST_BEGIN, ""))):
            open(tmpdoc, "w", encoding="utf-8").write(text)
            p = run([os.path.join(BENCH, "summary_table.py"), "--check-history", tmpdoc])
            check(text != doc and p.returncode == 1 and "PROTOCOL HISTORY DIFFERS" in p.stderr and bool(ST.check_history(tmpdoc)),
                  "... a copy of the document with %s fails summary_table.py --check-history (exit code 1): the document and the code cannot differ unnoticed" % what)
        open(tmpdoc, "w", encoding="utf-8").write(doc.replace("| `%s` (current) |" % scoring.PROTOCOL_VERSION, "| `v9.9` (current) |"))
        p = run([os.path.join(BENCH, "summary_table.py"), "--update-history", tmpdoc])
        check(p.returncode == 0 and open(tmpdoc, encoding="utf-8").read() == doc,
              "... and --update-history writes the block back from the code, touching nothing else in the document")
    finally:
        shutil.rmtree(os.path.dirname(tmpdoc), ignore_errors=True)
    cells_file = os.path.join(BENCH, MT.CELLS_NAME)
    corpus = [f for f in list(MT.RESFILES) + ["results_text.jsonl", "results_reason3.jsonl"] if os.path.exists(os.path.join(BENCH, f))]
    said_cells = re.search(r"in all ([\d,]+) cells", sec31)
    if not os.path.exists(cells_file) or len(corpus) < 3:
        print("  SKIP  the published data is not next to this script - the measurement section 3.2 quotes was not repeated")
    else:
        n_cells = sum(len(rec["cells"]) for rec in json.load(open(cells_file, encoding="utf-8"))["models"].values())
        zero_text = refused_rows = n_rows = 0
        for f in dict.fromkeys(corpus):
            for ln in open(os.path.join(BENCH, f), encoding="utf-8-sig"):
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if not isinstance(r, dict):
                    continue
                n_rows += 1
                resp = r.get("response")
                zero_text += (isinstance(resp, str) and bool(resp.strip()) and not resp.startswith("ERROR:") and r.get("ok_http") is not False
                              and r.get("eval_count") is not None and not r.get("eval_count"))
        try:
            MT.load_rows(corpus, BENCH, warn=lambda s: None)
        except MT.StudyDataError as e:
            refused_rows = 1
            print("   refused: %s" % str(e)[:300])
        check(said_cells is not None and int(said_cells.group(1).replace(",", "")) == n_cells and zero_text == 0 and refused_rows == 0
              and "no row that the new refusals stop or that the new reading of a zero token count applies to" in sec31,
              "... and the measurement 3.2 rests on holds on the real corpus: %d coding cells, 0 of %d rows refused by the guards "
              "(the check of a sent top-p / top-k included), 0 rows with text and a zero token count" % (n_cells, n_rows))
        n_sent = 0
        for f in dict.fromkeys(corpus):
            for ln in open(os.path.join(BENCH, f), encoding="utf-8-sig"):
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(r, dict) and MT.sent_records(r):
                    n_sent += 1
        check(n_sent == 0 and ("neither field occurs in any of the %s rows" % "{:,}".format(n_rows)) in flat
              and ("no corpus row records them (0 of %s)" % "{:,}".format(n_rows)) in flat,
              "sections 2.13 and 5: no row of the corpus records a sent top-p or top-k (%d of %d), as the document says - "
              "so the new check refuses no stored row" % (n_sent, n_rows))
    widths = {}
    for c in range(33):
        for x in range(11):
            for r in range(11):
                _, lo, hi = MT.integral_interval([(third, c, 32), (third, x, 10), (third, r, 10)])
                widths[(c, x, r)] = hi - lo
    w_min = min(widths.values())
    narrowest = sorted(k for k, v in widths.items() if v - w_min < 1e-12)
    check(narrowest == [(0, 0, 0), (32, 10, 10)] and 0.13 <= w_min < 0.14
          and "at least 13 points wide for any row: that is its width for a row with every task passed or every task failed, and every other row has a wider one" in flat,
          "section 6.2: at equal weights the interval of I is narrowest (%.3f) for a row with every task passed AND for one with every task "
          "failed; every other row has a wider one (old: 'wider for every other' than the all-passed row)" % w_min)
    check("(the study and the v2 task sets, never the published tables), its speed is the median" not in flat
          and "the tools that print a speed for it take the median over all of its scored samples: `study_table.py`, `quick_grade.py` and the command line of `grader.py`" in flat
          and "The checkers of the v2 task sets print no speed" in flat,
          "section 2.11 names the tools that take a median speed over samples and says that the v2 checkers print no speed "
          "(old: 'the study and the v2 task sets ... its speed is the median')")
    gpath = os.path.join(BENCH, "grader.py")
    gsrc = open(gpath, encoding="utf-8").read() if os.path.exists(gpath) else ""
    rule = re.search(r'^ANSWER_BLOCK_RULE = "([^"]+)"', gsrc, re.M)
    cap = re.search(r"^MAX_CODE_CANDIDATES = (\d+)", gsrc, re.M)
    if not (rule and cap):
        print("  SKIP  grader.py (ANSWER_BLOCK_RULE, MAX_CODE_CANDIDATES) is not next to this script - section 2.9 was not compared with it")
    else:
        check(rule.group(1) == "one-answer" and "exactly one version of the solution is run" in flat
              and int(cap.group(1)) + 1 == 4 and "on up to four blocks" in flat
              and ('What "the last version" costs' in gsrc) == ("How a version is recognised, and where that ends" in flat),
              "section 2.9 describes the block rule grader.py ships (ANSWER_BLOCK_RULE = %r: one block per answer; before it up to "
              "%d blocks), and states the limits of recognising a version exactly when grader.py lists them"
              % (rule.group(1), int(cap.group(1)) + 1))
    check("every row keeps its place among all rows" in flat and "With the slider lowered they can differ" in flat
          and "while some rows do not fit the memory setting it says this as well" in flat,
          "sections 2.4 and 2.10 say that the matrices keep their places when the GPU-memory slider is lowered, that the integral table "
          "then differs, and that the page says so next to the family switch")

    # ---- P4: what the document says about the changes of the third report, against the code and the data
    print("P4 METHODOLOGY against the third-report changes: annulled task, unranked row, sent top-p / top-k, the publish wrapper")
    try:
        tests_all, order_all = MT.load_tests()
    except OSError:
        tests_all, order_all = {}, []
    if not tests_all:
        print("  SKIP  the test definitions are not next to this script - what the document says of the annulled task was not compared with them")
    else:
        ann = MT.annulled_tests(tests_all, order_all)
        says_e = ("WTF task E (`wtf_e_evenrows`) is annulled" in flat and "counted over the four tasks A to D" in flat
                  and "4 of them count, task E is annulled (2.2)" in flat)
        check((list(ann) == ["wtf_e_evenrows"]) == says_e and (says_e or "is annulled:" not in flat)
              and "leaves it out of every score, count and denominator" in flat and "sends no stored answer through the graders again" in flat,
              "sections 1 and 2.2 say that WTF task E is annulled and WTF is counted over four tasks exactly when the test definitions "
              "carry the flag (annulled in tests_wtf.json now: %s; the document %s so)" % (", ".join(ann) or "nothing", "says" if says_e else "does NOT say"))
    try:
        reg = json.load(open(os.path.join(BENCH, "models_meta.json"), encoding="utf-8"))
    except (OSError, ValueError):
        reg = {}
    out_of = sorted(k for k, v in MT.read_run_conditions(reg).items() if v["unranked"])
    check(out_of == ["qwen3.6-27b-q6"] and "**The row is unranked.**" in doc and "Its registration carries `\"unranked\": true`" in flat
          and "it has no place, it is counted in no tie group" in flat and "A row registered as unranked (2.13) has no place and belongs to no tier" in flat,
          "sections 2.4 and 2.13 say that the June llama.cpp row is unranked - no place, in no tie group - and the registry marks exactly that row (%s)"
          % (", ".join(out_of) or "none"))
    pub_cells = os.path.join(BENCH, MT.CELLS_NAME)
    try:
        pub = json.load(open(pub_cells, encoding="utf-8")) if os.path.exists(pub_cells) else None
    except ValueError:
        pub = None
    if pub is None or pub.get("protocol") != "v2":
        print("  NOTE  the coding cells next to this script are not those of the table published before the third report (protocol 'v2'): "
              "the historical figures of 2.13 - the tier of 31/32 with and without the unranked row - were not re-derived")
    else:
        canon_map = reg.get("canon", {})
        scores = {MT.canon_key(m, canon_map): MT.summarize(rec["cells"], pub["base"]) for m, rec in pub["models"].items()}
        rows = [{"k": k, "f": s["passes"]} for k, s in scores.items() if s["complete"]]
        def tier(rs, passes):
            MT.rank_groups(rs, lambda r: r["f"], lambda r: r["k"])
            grp = [r for r in rs if r["f"] == passes]
            return len(grp), MT.fmt_pos(grp[0]["pos"]) if grp else "-"
        with_row = tier([dict(r) for r in rows], 31)
        without = tier([dict(r) for r in rows if r["k"] not in out_of], 31)
        below = tier([dict(r) for r in rows if r["k"] not in out_of], 30)
        check(("which held %d rows (places %s)" % with_row) in flat and ("that tier holds %d rows (places %s)" % without) in flat
              and ("30/32: %s instead of" % below[1]) in flat and with_row[0] == without[0] + 1,
              "section 2.13's figures for the table published before the third report hold on its cells: the tier of 31/32 was %d rows "
              "(%s) with the row ranked and is %d rows (%s) without it" % (with_row + without))
    if corpus:
        try:
            ctests, _ = MT.load_tests()
            ccells, _, _ = MT.load_rows([f for f in MT.RESFILES if f in corpus], BENCH, ctests, warn=lambda s: None)
        except (OSError, MT.StudyDataError):
            ccells = {}
        over = sorted((m, t) for (m, t), rr in ccells.items() if not MT.is_wtf(t)
                      and MT.over_budget(MT.scored_rows(rr), MT.TABLE_BUDGET["coding"]))
        check(len(over) == 4 and len({m for m, _ in over}) == 2 and ("qwen3.6:27b-Q6_K(llama.cpp)", "t11_regex_match") in over
              and "In the corpus that is four coding cells of two June 2026 runs, one of them a pass" in flat,
              "section 1: the scored coding answers above the table budget of %d tokens are %d cells of %d models, as the document says "
              "(%s)" % (MT.TABLE_BUDGET["coding"], len(over), len({m for m, _ in over}), "; ".join("%s %s" % x for x in over)))
        # Repair after the review of 2026-12-07: the document said every other model "was allowed 20,000". Seven June
        # files were written under another budget; what 6.2 says of them is tied to the scripts and to the rows here.
        sent_by = {}                      # corpus file -> the budget its June script sent (the literal in the script)
        for script, resfile in (("runbench.ps1", "results.jsonl"), ("runbench2.ps1", "results2.jsonl"), ("runbench3.ps1", "results3.jsonl"),
                                ("runbench4.ps1", "results4.jsonl"), ("runbench5.ps1", "results4.jsonl"), ("runbench6.ps1", "results5.jsonl"),
                                ("runbench_fill.ps1", "results_fill.jsonl"), ("runbench_long.ps1", "results_long.jsonl"),
                                ("runbench_lcpp.ps1", "results_lcpp.jsonl"), ("runbench_lcpp_long.ps1", "results_lcpp_long.jsonl")):
            sp_ = os.path.join(BENCH, script)
            if not os.path.exists(sp_):
                continue
            src_ = open(sp_, encoding="utf-8-sig", errors="replace").read()
            names_file = re.search(r'Join-Path \$bench "%s"' % re.escape(resfile), src_) is not None
            lit = re.findall(r"num_predict\s*=\s*(-?\d+)|max_tokens\s*=\s*(\d+)", re.sub(r"(?m)^\s*#.*$", "", src_))
            vals = {int(a or b) for a, b in lit}
            if names_file and len(vals) == 1:
                sent_by.setdefault(resfile, set()).update(vals)
        if len(sent_by) < 9 or not ccells:
            print("  SKIP  the June runner scripts (runbench*.ps1) are not next to this script - section 6.2's list of budgets was not compared with them")
        else:
            # which of those (small) files a scored row comes from: rows are matched by their content
            file_of, per = {}, {}
            for f in sorted(sent_by):
                if f not in corpus:
                    continue
                fc, _, _ = MT.load_rows([f], BENCH, ctests, warn=lambda s: None)
                for rr in fc.values():
                    for r in rr:
                        file_of.setdefault(MT.row_hash(r), f)
            for (m, t), rr in ccells.items():
                if MT.is_wtf(t):
                    continue
                for r in MT.scored_rows(rr):
                    f = file_of.get(MT.row_hash(r))
                    if f:
                        per.setdefault(f, []).append((m, t, r.get("eval_count") or 0, len(r.get("response") or "")))
            def cells_of(*files):
                rows_ = [x for f in files for x in per.get(f, [])]
                return len(rows_), len({m for m, _, _, _ in rows_}), rows_
            n16, m16, r16 = cells_of("results2.jsonl", "results3.jsonl", "results4.jsonl")
            n5, m5, r5 = cells_of("results5.jsonl")
            nl_, ml_, rl_ = cells_of("results_long.jsonl")
            at16 = sorted((m, t, ln_) for m, t, ev, ln_ in r16 if ev == 16000)
            over5 = sorted((m, t, ev) for m, t, ev, _ in r5 if ev > 20000)
            long_full = sorted((m, ev, ln_) for m, _, ev, ln_ in rl_ if ev >= 24000)
            budgets_ok = (sent_by.get("results2.jsonl") == {16000} and sent_by.get("results3.jsonl") == {16000} and sent_by.get("results4.jsonl") == {16000}
                          and sent_by.get("results5.jsonl") == {-1} and sent_by.get("results_long.jsonl") == {24000}
                          and sent_by.get("results_lcpp.jsonl") == {40960} and sent_by.get("results_lcpp_long.jsonl") == {24000}
                          and sent_by.get("results.jsonl") == {20000} and sent_by.get("results_fill.jsonl") == {20000})
            check(budgets_ok
                  and ("16,000 tokens instead of 20,000, for %d scored coding cells of %d models" % (n16, m16)) in flat
                  and at16 == [("gemma4:12b", "t24_tokenizer", 0)] and "a lost cell of gemma4:12b (t24) with an empty answer" in flat
                  and ("no limit, for %d scored cells of %d models" % (n5, m5)) in flat
                  and over5 == [("gemma4:12b", "t27_skyline", 20375)] and "a lost cell of gemma4:12b (t27), ran to 20,375 tokens, and no other exceeds 20,000" in flat
                  and ("24,000 for the two long-context tasks, %d scored cells of %d models" % (nl_, ml_)) in flat
                  and long_full == [("gemma4:12b", 24000, 0), ("gemma4:12b", 24000, 0)] and "the two cells of gemma4:12b used all 24,000 and returned nothing" in flat
                  and "except seven small files of June 2026 that were written under other budgets and record none" in flat
                  and "more than any other model was allowed" not in flat and "every other model was allowed" not in flat,
                  "sections 1 and 6.2: the June files written under another token budget, as the scripts next to the data send it and "
                  "as the rows show it - results2/3/4: 16,000 (%d scored cells of %d models; stopped at 16,000: %s); results5: no limit "
                  "(%d cells of %d models; above 20,000: %s); results_long: 24,000 (%d cells of %d models); results_lcpp / "
                  "results_lcpp_long: 40,960 / 24,000 (old: 'more tokens than any other model was allowed', 'every other model was "
                  "allowed 20,000')" % (n16, m16, "; ".join("%s %s" % (m, t) for m, t, _ in at16) or "none", n5, m5,
                                        "; ".join("%s %s %d" % x for x in over5) or "none", nl_, ml_))
            gem_over = sorted(t for m, t in over if m == "gemma4:12b")
            pub_now = None
            try:
                pub_now = json.load(open(os.path.join(BENCH, MT.CELLS_NAME), encoding="utf-8"))
            except (OSError, ValueError):
                pass
            gem_cells = ((pub_now or {}).get("models", {}).get("gemma4:12b") or {}).get("cells", {})
            if not gem_cells:
                print("  SKIP  no coding cells of gemma4:12b next to this script - that its three over-budget cells are lost was not checked")
            else:
                check(len(gem_over) == 3 and all(gem_cells.get(t, {}).get("f") == 0 for t in gem_over)
                      and "three lost cells of gemma4:12b" in flat and "none of its passes needed more than the table's budget" in flat,
                      "sections 2.13 and 6.2: the mark also stands on three cells of gemma4:12b (%s), each of them lost in the coding "
                      "cells next to this script - so no pass of that row rests on a larger budget, as the document says" % ", ".join(gem_over))
    sc_path = os.path.join(BENCH, "selftest_coding.py")
    if os.path.exists(sc_path):
        sc_flat = re.sub(r"\s+", " ", re.sub(r"(?m)^\s*#", "", open(sc_path, encoding="utf-8").read()))
        check("36 rows went from PASS to FAIL: 32 scored cells of 21 models and 4 retry rows" in sc_flat
              and "The figures are recorded in `selftest_coding.py`" in flat and "that selftest does not repeat the measurement when it runs" in flat
              and "by the regression tests of the coding grader (`selftest_coding.py`), with both versions" not in flat,
              "section 2.9 says where the figure '36 rows from pass to fail' comes from: it is RECORDED in selftest_coding.py (a comment "
              "there holds it), not re-derived when that selftest runs (old: 'measured ... by the regression tests of the coding grader')")
    lib = os.path.join(BENCH, "repro_meta.ps1")
    if not os.path.exists(lib):
        print("  SKIP  repro_meta.ps1 is not next to this script - what each engine's runner sends was not compared with master_table.TABLE_SENT")
    else:
        lsrc = open(lib, encoding="utf-8-sig").read()
        body = lambda name: (re.search(r"(?ms)^function %s \{.*?^\}" % name, lsrc) or [""])[0]
        ob, lb = body("New-OllamaBody"), body("New-LcppBody")
        check('$opt["temperature"] = 0.2' in ob and "top_p" not in ob and "top_k" not in ob
              and '$b["temperature"] = 0.2; $b["top_p"] = 0.9; $b["top_k"] = 40' in lb
              and MT.TABLE_SENT == {"ollama": {"top_p": None, "top_k": None}, "llama.cpp": {"top_p": 0.9, "top_k": 40}}
              and MT.TABLE_TEMP == 0.2 and '("not sent" on Ollama, 0.9 and 40 on llama.cpp)' in flat,
              "master_table.TABLE_SENT is what the request bodies of the runner library send under the tables' setting (repro_meta.ps1: "
              "New-OllamaBody carries temperature 0.2 and neither top-p nor top-k; New-LcppBody 0.2, top-p 0.9, top-k 40), as 2.13 says")
        # the three texts that mean "the request did not carry the field": each is what some writer of rows really writes
        hsrc_p = os.path.join(BENCH, "v2", "agentic", "harness.py")
        hsrc = open(hsrc_p, encoding="utf-8-sig").read() if os.path.exists(hsrc_p) else ""
        study_p = os.path.join(BENCH, "results_study_new.jsonl")
        study_head = open(study_p, encoding="utf-8-sig").readline() if os.path.exists(study_p) else ""
        check(MT.NOT_SENT_TEXTS == ("not sent", "engine default", "model default")
              and re.search(r'\$script:BenchNotSent\s*=\s*"not sent"', lsrc) is not None
              and (not hsrc or '"engine default"' in hsrc) and (not study_head or '"model default"' in study_head)
              and '"Not sent" in words is one of three texts and no other: `not sent` (the v2 runners), `engine default`' in flat
              and "and `model default` (the driver of the 2026-12-05 study)" in flat
              and 'and any other text, such as "0,95" or "0.95 (sent)"' in flat
              and "the same one level down in a record named `sent` or `options`" in flat
              and "a row that names any other engine and records anything about a sent top-p or top-k is refused" in flat
              and "Other sampler fields a request can carry (min-p, a repetition penalty, mirostat) are not looked at either" in flat
              and MT.SOURCE_SENT == ("sent", "card") and MT.SOURCE_INHERITED == ("package", "engine", "engine-documented", "unknown")
              and "its `..._source` is `sent`, or `card` for a value taken from the vendor card" in flat
              and "(`package`, `engine`, `engine-documented`, `unknown`) stand for a value that was in force without being sent" in flat
              and "A marker that is none of the six cannot be read, and the row is refused." in flat,
              "section 5 describes the check of a sent top-p / top-k as master_table.py makes it: the three texts that mean 'not "
              "sent' are the ones the runner library (%s), the agentic harness (%s) and the study driver (%s) write; every other "
              "text is unreadable; nested records and an engine without a runner are covered; a value in force counts as sent under "
              "the markers 'sent' and 'card', not under the four markers of an inherited value, and any other marker is unreadable; "
              "min-p and the like are not looked at"
              % ("'not sent'", "'engine default'" if hsrc else "not here", "'model default'" if study_head else "not here"))
    check(all(hasattr(MT, n) for n in ("TABLE_SAMPLING", "TABLE_TEMP", "TABLE_SENT", "TABLE_BUDGET"))
          and all(("`master_table.%s`" % n) in doc for n in ("TABLE_SAMPLING", "TABLE_TEMP", "TABLE_SENT", "TABLE_BUDGET")),
          "section 7 names the constants that fix the tables' conditions, and each exists in master_table.py")
    pub_ps = os.path.join(BENCH, "publish.ps1")
    if not os.path.exists(pub_ps):
        check("publish.ps1" not in doc, "METHODOLOGY section 5 describes publish.ps1 - but the script is not next to this one")
    else:
        psrc = open(pub_ps, encoding="utf-8").read()
        m = re.search(r"(?ms)^\$SelftestSet = @\((.*?)^\)", psrc)
        entries = re.findall(r'@\("(python|powershell)",\s+"([^"]+)"\)', m.group(1) if m else "")
        py = [p_ for k, p_ in entries if k == "python" and not p_.startswith("v2\\")]
        v2s = [p_ for k, p_ in entries if k == "python" and p_.startswith("v2\\")]
        ps = [p_ for k, p_ in entries if k == "powershell"]
        mx = re.search(r"(?ms)^\$NotInSet = @\((.*?)^\)", psrc)
        excluded = [a for a, _ in re.findall(r'@\("([^"]+)",\s+"([^"]+)"\)', mx.group(1) if mx else "")]
        # Every selftest file under this directory, found here WITHOUT publish.ps1 (repair after the review of 2026-12-07:
        # the old check listed this directory only, as the script did, and so could not see v2\selftest_aggregate_v2.py).
        on_disk = []
        for dp, dn, fn in os.walk(BENCH):
            dn[:] = [d for d in dn if not re.match(r"(_backup|_snapshot|_bak)", d) and d != "__pycache__"]
            on_disk += [os.path.relpath(os.path.join(dp, f), BENCH) for f in fn if re.match(r"selftest.*\.(py|ps1)$", f)]
        listed = [p_ for _, p_ in entries]
        unaccounted = sorted(f for f in on_disk if f.lower() not in {x.lower() for x in listed + excluded})
        check(len(py) == 12 and len(v2s) == 6 and "v2\\selftest_aggregate_v2.py" in v2s and len(ps) == 2 and "scoring.py" in py
              and not unaccounted and all(os.path.exists(os.path.join(BENCH, p_)) for p_ in listed + excluded)
              and sorted(excluded) == sorted(["selftest_publish.ps1", "_staging_runners_v2\\selftest_runners.ps1",
                                              "_staging_runners_v2\\selftest_aux_runners.ps1", "wtf_oracles\\selftest_wtf.py"])
              and "12 Python scripts in the benchmark directory (`scoring.py` and the eleven `selftest_*.py`)" in flat
              and "the six selftests of Benchmark v2.0 (`v2\\<suite>\\selftest.py` for the five task sets and `v2\\selftest_aggregate_v2.py` for their aggregation)" in flat
              and "(`selftest_runners.ps1`, `selftest_aux_runners.ps1`)" in flat
              and "anywhere under the benchmark directory that the list does not name" in flat
              and "Four such files are deliberately not run" in flat and "`wtf_oracles\\selftest_wtf.py`, which `selftest_wtf.py` replaced" in flat,
              "section 5 describes the selftest set of publish.ps1 as the script lists it: %d Python scripts in this directory, %d v2 "
              "selftests (the one of the v2 aggregation among them), %d runner selftests - and of the %d selftest files found under "
              "this directory every one is in the set or among the %d the script names as deliberately not run%s"
              % (len(py), len(v2s), len(ps), len(on_disk), len(excluded), (" - UNACCOUNTED: " + ", ".join(unaccounted)) if unaccounted else ""))
        codes = sorted(set(int(c) for c in re.findall(r"Stop-Run (\d+) ", psrc)))
        # exit code 17 since 2026-12-12: the public address does not show the access gate (Cloudflare Access)
        check(codes == [2, 10, 11, 12, 13, 14, 15, 16, 17] and all(("exit code %d" % c) in flat for c in codes)
              and "Only with `-Publish`" in flat and "With `-WhatIf` nothing that is published changes" in flat
              and all(n in psrc for n in ('"index.html"', '"benchmark_combined_report.pdf"', '"knowledge.html"'))
              and "(the page as `index.html`, `benchmark_combined_report.pdf`, `knowledge.html`" in flat,
              "... and its steps: the exit codes the document gives (%s) are the ones the script stops with, the copy is behind -Publish, "
              "and the three published files are named as the script names them" % ", ".join(str(c) for c in codes))
        # The gate (2026-12-09): no file is copied before publish_gate.py has read it, and the knowledge page that is
        # published is the public product of gen_okf.py - not a file of the local bundle, which holds private notes.
        m_pf = re.search(r"(?ms)^\$PublishedFiles = @\((.*?)^\)", psrc)
        published = re.findall(r'@\("([^"]+)",\s*"([^"]+)"\)', m_pf.group(1) if m_pf else "")
        gate_p = os.path.join(BENCH, "publish_gate.py")
        gate_src = open(gate_p, encoding="utf-8").read() if os.path.exists(gate_p) else ""
        check(published == [("benchmark_combined.html", "index.html"), ("benchmark_combined_report.pdf", "benchmark_combined_report.pdf"),
                            ("knowledge_public\\knowledge.html", "knowledge.html")]
              and "`knowledge_public\\knowledge.html`" in flat and "the local bundle (`knowledge\\`" in flat
              and psrc.count('"publish_gate"') == 1 and psrc.index('"publish_gate"') < psrc.index("Copy-ToSite $c[0] $c[1] $k")
              and "The gate, `publish_gate.py` (exit code 16" in flat and "never a value in full" in flat
              and "`python -B publish_gate.py --list` prints them" in flat
              and all(s in gate_src for s in ("RULES = (", "ALLOW = (", "def private_list_words(", "def self_check():")),
              "... and the gate: the script starts publish_gate.py in one place, in front of the copy loop; the file it publishes as "
              "knowledge.html is knowledge_public\\knowledge.html, the public product of gen_okf.py, and no file of the local bundle "
              "knowledge\\ is among the %d published files; the document describes the gate (exit code 16) and where its one list stands"
              % len(published))
        # The gate holds no private name (review of 2026-12-09: six names were found from the digests its first version
        # held), and the step fails closed: the private word list is required, exit code 0 alone is not enough, the gate
        # has a time limit, and what is copied is what the gate read.
        check("PRIVATE_WORDS" not in gate_src and "hashlib" not in gate_src and re.search(r"(?<![0-9A-Fa-f])[0-9a-f]{64}(?![0-9A-Fa-f])", re.sub(
                  r"(?m)^SAMPLES_CLEAN = \(.*?^\)", "", gate_src, flags=re.S)) is None
              and "'-B \"{0}\" --require-private-list'" in psrc and "`--require-private-list`" in flat
              and "No private name is written in `publish_gate.py`, in any form" in flat
              and "publish gate: PASSED - no private item in {0} file(s)." in psrc and "prints its line `publish gate: PASSED`" in flat
              and re.search(r"\[double\]\$GateTimeoutMin = 30\b", psrc) is not None and "has not ended after 30 minutes (`-GateTimeoutMin`)" in flat
              and psrc.count("Test-Gated $") == 2 and psrc.index("Test-Gated $_[0]") < psrc.index("Test-Gated $c[0]") < psrc.index("Copy-ToSite $c[0] $c[1] $k")
              and "the file the gate read (SHA-256, taken before the gate is started" in flat,
              "... and the gate step fails closed, as the document says: publish_gate.py holds no table of digests and no hash of a name, "
              "the script starts it with --require-private-list and a time limit of 30 minutes, goes on only after the gate's PASSED line, "
              "and compares each file with what the gate read before the copy step and in front of each copy")
        check(os.path.exists(os.path.join(BENCH, "selftest_publish.ps1")) and "`selftest_publish.ps1` tests the wrapper" in flat
              and "selftest_publish.ps1" not in (m.group(1) if m else "x") and "selftest_publish.ps1" in excluded,
              "... and selftest_publish.ps1 exists, tests the wrapper with stubs and is deliberately not part of the set, as the document says")
        nothing = 'Say "Nothing was copied to the site."'
        check(psrc.count(nothing) == 1 and re.search(r'(?s)if \(\$null -eq \$st\) \{\s*' + re.escape(nothing), psrc) is not None
              and 'A stop with exit code 14 names the files copied before the failure' in flat
              and "A stop with exit code 15 or 17 says that all three files were copied" in flat
              and re.search(r"\[double\]\$SelftestTimeoutMin = 180\b", psrc) is not None and "has not ended after 180 minutes (`-SelftestTimeoutMin`)" in flat
              and all(('"%s"' % g) in psrc for g in ("wtf_tools", "wtf_oracles", "tools")) and "`wtf_tools`, `wtf_oracles`, `tools`" in flat
              and "The same check is made once more after the build" in flat and psrc.count("Compare-FileState $before") == 2,
              "... and what a stop says about the site, the time limit of a selftest and the files whose state is tracked are in the "
              "document as the script has them: 'Nothing was copied' only before the copy step, 180 minutes, the three helper "
              "folders of the coding grader, the state checked again after the build")
    # The page and the PDF print the test descriptions as they are. A description that names a protocol version
    # in words puts a second, hard-coded version next to the one the page takes from scoring.py.
    try:
        from test_descriptions import DESCRIPTIONS as _TD
    except ImportError:
        _TD = None
    if _TD is None:
        print("  SKIP  test_descriptions.py is not next to this script - its texts were not searched for a hard-coded protocol version")
    else:
        named = sorted({"%s/%s" % (suite, tid) for suite, d in _TD.items() for tid, x in d.items() for v in x.values()
                        if isinstance(v, str) and re.search(r"[Пп]ротокол\w*\s+v\d|[Pp]rotocol\s+v\d", v)})
        check(not named, "no test description printed on the page names a protocol version of its own (the page states the version of "
                         "scoring.py above the tables)%s" % (": " + ", ".join(named) + " - test_descriptions.py says e.g. '(протокол v2, scoring.py)'" if named else ""))
    bsrc = open(os.path.join(BENCH, "build_combined.py"), encoding="utf-8").read()
    check(all(w in bsrc for w in ("условия не унифицированы", "Что это за таблицы", "вне зачёта", "Показать все строки (", 'id="fam" checked'))
          and all(w in doc for w in ("условия не унифицированы", "Что это за таблицы", "вне зачёта", "Показать все строки ("))
          and "**Collapsed by default.** The page opens with the families collapsed" in flat
          and "its author or its model card names the base model, and its architecture and tokenizer match the base" in flat
          and "A model for which this is not confirmed is not put in a family; it stays a row of its own" in flat
          and "a difference of one to three tasks between a base model and a derivative is noise" in flat,
          "sections 2.10 to 2.12 describe the page as build_combined.py writes it: families collapsed by default with a button that shows "
          "every row, the criterion for registering a family, the speed-column mark, the banner, the 'вне зачёта' badge")

    # ---- P5: sections 2.6 and 2.9 on the graders' rules that changed with the third report. The graders have their own
    #      regression tests; these checks only tie the SENTENCES of the document to what the graders do, so that a later
    #      change to a grader makes the document's statement a red test instead of a stale paragraph.
    print("P5 METHODOLOGY 2.6 / 2.9 against the graders: unfinished coding answers, outlines, limits, one value per line, t04")
    try:
        # loaded by path under names of their own: earlier sections of this selftest import the FAKE grader of the
        # fixture in-process, and `import grader` would hand that one back
        import importlib.util as _ilu

        def _real(name):
            spec = _ilu.spec_from_file_location("real_%s_for_selftest" % name, os.path.join(BENCH, name + ".py"))
            mod = _ilu.module_from_spec(spec)
            sys.modules[spec.name] = mod
            spec.loader.exec_module(mod)
            return mod
        GC, GR, GT = _real("grader"), _real("grader_reason"), _real("grader_text")
        t_code, _ = MT.load_tests()
        t_reason = {t["id"]: t for t in json.load(open(os.path.join(BENCH, "tests_reason3.json"), encoding="utf-8"))["tests"]}
        t_text = {t["id"]: t for t in json.load(open(os.path.join(BENCH, "tests_text.json"), encoding="utf-8"))["tests"]}
    except (ImportError, OSError, ValueError) as e:
        GC = None
        print("  SKIP  the graders or the test definitions are not next to this script (%s) - sections 2.6 and 2.9 were not compared with them" % e)
    if GC is not None:
        fence = lambda code: "```python\n" + code + "\n```"
        cut = lambda text: {"tier": "new", "ok_http": True, "response": text, "eval_count": 20000, "meta": {"num_predict": 20000}}
        fin = lambda text: {"tier": "new", "ok_http": True, "response": text, "eval_count": 900, "meta": {"num_predict": 20000}}
        block = fence("def lis(nums):\n    return 0")
        loop = "The user wants lis. Let me think.\n" + ("This is the code. I'll output it.\n\n" + block + "\n") * 12 + "This is the code. I'll out"
        after_tag = "thinking about it</think>\n" + block
        opens = block + "\nThat is the function." + " More words." * 50
        got = {"loop": GC.answer_text(loop, cut(loop)), "after": GC.answer_text(after_tag, cut(after_tag)), "opens": GC.answer_text(opens, cut(opens))}
        check(got["loop"] == "" and "def lis" in got["after"] and "def lis" in got["opens"]
              and "In coding it is two cases and no third: the answer stands after a closed reasoning block, or the response opens with its answer" in flat
              and "Until the third report there was a third case" in flat,
              "2.6 / 2.9, unfinished coding answer: it counts after a closed reasoning block and when the response opens with it; a text "
              "without reasoning tags that ends repeating one block delivers nothing (the third case is gone) - grader.answer_text agrees")
        field = dict(cut(after_tag), meta={"num_predict": 20000, "answer_field": "thinking"})
        t1 = t_code.get("t01_lis", {})
        v_cut = GC.grade_one(t1, after_tag, row=field)
        check(v_cut[0] is False and "reasoning" in v_cut[1] and GC.answer_text(after_tag, dict(fin(after_tag), meta={"num_predict": 20000, "answer_field": "thinking"})) != ""
              and "Such a row, when its generation is unfinished, has delivered nothing - in all three graders" in flat
              and "A finished row with that mark is graded like any other finished text" in flat,
              "2.6, the reasoning field: an unfinished row marked meta.answer_field = thinking has delivered nothing in the coding grader "
              "(%r), a finished one is graded as usual" % (v_cut[1][:70],))
        real = fence("def lis(nums):\n    return 0")
        outline = fence("def lis(nums):\n    ...")
        cands, note = GC.answer_candidates(t1, real + "\n\nInterface summary:\n" + outline)
        cands2, _ = GC.answer_candidates(t1, outline + "\n\nImplementation:\n" + real)
        check(len(cands) == 1 and "return 0" in cands[0] and "outline" in note and len(cands2) == 1 and "return 0" in cands2[0]
              and "*An outline is not a version.*" in doc and "`...`, `pass`, a docstring, `raise NotImplementedError`" in flat,
              "2.9, outlines: a block whose body is `...` is passed over for the implementation before it, and the reason says so - "
              "grader.answer_candidates agrees")
        check((GC.JOB_PROCESS_MEMORY_BYTES, GC.JOB_MEMORY_BYTES, GC.JOB_ACTIVE_PROCESSES, GC.RESTRICTED_TOKEN) == (1024 ** 3, 2 * 1024 ** 3, 32, True)
              and "1 GiB of committed memory per process, 2 GiB for all processes of one execution together, 32 processes alive at a time" in flat
              and "under a restricted, low-integrity copy of the grader's token" in flat and "This is not a sandbox" in flat,
              "2.9, limits on model code: 1 GiB per process, 2 GiB per execution, 32 processes, a restricted low-integrity token - the "
              "constants grader.py ships")
        num = next((t for t in t_reason.values() if t.get("verify_type") == "numeric" and isinstance(t.get("expected"), int)
                    and not isinstance(t.get("expected"), bool) and "answer_var" not in t), None)
        if num is None:
            check(False, "a reasoning test with a whole-number answer exists to check the one-value rule against (none found in tests_reason3.json)")
        else:
            v = int(num["expected"])
            g = lambda line: GR.grade_one(num, "Some working.\nFinal answer: %s" % line, row=fin(line))[0]
            hedged = [g("%d or %d" % (v, v + 765)), g("%d or %d" % (v + 765, v)), g("either %d or %d" % (v, v + 1)), g("%d, maybe %d" % (v, v + 9))]
            corrected, taken_back = g("%d, no wait, %d" % (v + 9, v)), g("%d, no wait, %d" % (v, v + 9))
            check(g(str(v)) is True and not any(hedged) and taken_back is False and corrected is GR.SELF_CORRECTION_STANDS
                  and "*One value on the committed line.*" in doc and '"96 or 861", "either 96 or 87"' in flat
                  and (("commits to what follows the correction" in flat) == (GR.SELF_CORRECTION_STANDS is True))
                  and (("A self-corrected line does not fail as such; it is read as its corrected value" in flat) == (GR.SELF_CORRECTION_STANDS is True)),
                  "2.9 and the note under the history table of 3.1, reasoning: a final line that hedges between two values fails "
                  "whichever comes first; a self-correction commits to the corrected value (SELF_CORRECTION_STANDS = %s) and never to "
                  "the value taken back - grader_reason.grade_one agrees on test %s" % (GR.SELF_CORRECTION_STANDS, num["id"]))
            # Review of 2026-12-07: section 3.1 is generated from scoring.PROTOCOL_HISTORY, and its row for the current version
            # said "hedged and self-corrected final lines in reasoning fail" while the grader PASSES a self-corrected line on
            # its corrected value. scoring.py is not this area's file: the check is red until that entry is reworded there
            # and the block regenerated (python -B summary_table.py --update-history).
            now = " ".join(str(scoring.PROTOCOL_HISTORY[-1][2]).split())
            says_fails = re.search(r"self-corrected[^,;.]*\bfails?\b", now) is not None
            check(not (corrected is True and says_fails) and not (corrected is False and "self-corrected" in now and not says_fails),
                  "3.1 (generated from scoring.PROTOCOL_HISTORY): what the entry of %s says about a self-corrected final line is what "
                  "the reasoning grader does with one (the grader %s 'x, no wait, y' on y; the entry %s) - the entry is "
                  "reworded in scoring.py, then: python -B summary_table.py --update-history"
                  % (scoring.PROTOCOL_VERSION, "PASSES" if corrected else "fails",
                     "says such lines fail" if says_fails else "does not say that such lines fail"))
        frac = next((t for t in t_reason.values() if t.get("verify_type") == "fraction" and isinstance(t.get("expected"), list)
                     and len(t["expected"]) == 2), None)
        if frac is not None:
            a_, b_ = (int(x) for x in frac["expected"])
            line = "%d/%d" % (2 * a_, 2 * b_)
            ok_unreduced = GR.grade_one(frac, "Working.\nFinal answer: %s" % line, row=fin(line))[0]
            # fourth review, 2026-12-08: the test that asks for a reduced fraction takes it in lowest terms only; the document
            # says "fail" where it said "passes"
            says_fails = '"18/38", "0.4737" and "47.4 %" fail' in flat
            check(ok_unreduced == ('"18/38" passes for 9/19' in flat) and ok_unreduced != says_fails,
                  "2.9, reasoning: the document says that an unreduced fraction passes exactly when the grader passes it, and that it "
                  "fails exactly when the grader fails it (%s for %s on %s: %s; the document %s)"
                  % (line, "%d/%d" % (a_, b_), frac["id"], "passes" if ok_unreduced else "fails",
                     "says it fails" if says_fails else "does not say that it fails"))
        t04 = t_text.get("t04_format_rules")
        if t04 is None:
            check(False, "the text test t04_format_rules exists (the document describes what it enforces)")
        else:
            gt = lambda text: GT.grade_one(t04, text, row=dict(fin(text), tier="text", meta={"num_predict": 16000}))
            nouns = "- Laptop features a bright fourteen-inch screen\n- Battery lasts eighteen hours per charge\n- Shipping starts worldwide soon"
            modal = "- Offers a bright fourteen-inch screen\n- May run eighteen hours on battery\n- Ships worldwide soon"
            lower = "- offers a bright screen\n- Runs eighteen hours\n- Ships worldwide soon"
            four = nouns + "\n- Costs less than rivals"
            r_n, r_m, r_l, r_4 = gt(nouns), gt(modal), gt(lower), gt(four)
            month = "- Offers a bright fourteen-inch screen\n- Runs eighteen hours on battery\n- Ships worldwide starting in May"
            r_month = gt(month)
            # the document says one of two things about each point, and must say the one the grader does
            noun_fails = ("rejects a first word only when it is on a closed list in the test definition" in flat and '"Laptop features ..." fails' in flat)
            noun_passes = "a bullet that opens with a capitalised noun passes -" in flat
            modal_ok = 'is allowed where the bullet uses it as an ordinary word (the modal verb)' in flat
            modal_fails = 'it fails a bullet that uses "may" as a modal verb' in flat
            check(((r_n[0] is False and noun_fails and not noun_passes) or (r_n[0] is True and noun_passes and not noun_fails))
                  and ((r_m[0] is True and modal_ok and not modal_fails) or (r_m[0] is False and modal_fails and not modal_ok))
                  and r_month[0] is False and r_l[0] is False and r_4[0] is False and "*What t04 enforces.*" in doc
                  and sorted(t04.get("banned_terms", [])) == ["aurora", "helios", "may", "taiwan", "x2"] and "`helios`, `aurora`, `taiwan`, `x2`, `may`" in flat,
                  "2.9, text t04: what the document says the check enforces is what grader_text does - three bullets, a capital first "
                  "letter, the five listed words (the month 'May' fails); a capitalised NOUN in first place %s, the modal verb 'may' %s"
                  % ("passes" if r_n[0] else "fails (%s)" % r_n[1], "fails" if not r_m[0] else "passes"))

    # ---- P6: integration pass of 2026-12-07. The sentences that pass added to the document, each held to the code or
    #      the files it is about. Nothing here reads the live instance sets' prompts into the output, and no seed.
    print("P6 METHODOLOGY against the integration pass of 2026-12-07: sample numbers, the vendor card and the one-setting rule, "
          "the stamp of a row, the reasoning grader next to the v2.0 checker, t04, the facts of section 8, the commands of 4.5")
    odd_index = []
    for bad_index in ("1", 1.0, True):
        try:
            scoring.scored_rows([{"tier": "new", "ok_http": True, "response": "a", "sample": 1},
                                 {"tier": "new", "ok_http": True, "response": "b", "sample": bad_index}])
            odd_index.append(repr(bad_index))
        except scoring.MixedSamplesError:
            pass
    check(("so is a sample number that is not a whole number" in flat) == (not odd_index),
          "2.1: the document says that a sample number that is not a whole number is an error exactly when scoring.scored_rows "
          "raises MixedSamplesError for one (accepted as a sample number: %s)" % (", ".join(odd_index) or "none"))
    # 2.2: the WTF runners do not send an annulled task (decision 8 of the coordinator; the runners changed on 2026-12-07).
    # Read from the scripts in this directory, comment lines left out; what they DO is the runner selftests' subject.
    wtf_ps = [os.path.join(BENCH, f) for f in ("bench_wtf.ps1", "bench_lcpp_wtf.ps1")]
    lib_ps = os.path.join(BENCH, "repro_meta.ps1")
    if not all(os.path.exists(x) for x in wtf_ps + [lib_ps]):
        print("  SKIP  bench_wtf.ps1, bench_lcpp_wtf.ps1 or repro_meta.ps1 is not next to this script - what section 2.2 says about the "
              "WTF runners and an annulled task was not compared with them")
    else:
        code_of = lambda path: re.sub(r"(?m)^\s*#.*$", "", open(path, encoding="utf-8-sig").read())
        not_sent = {os.path.basename(x): all(s_ in code_of(x) for s_ in ("Split-BenchAnnulled", "TESTS_BAD_ANNULLED", "Format-BenchAnnulled"))
                    and re.search(r"\$order\s*=\s*@\(\$ann\.send\)", code_of(x)) is not None for x in wtf_ps}
        lib_code = code_of(lib_ps)
        lib_reads = all(s_ in lib_code for s_ in ("function Get-BenchAnnulment", "function Split-BenchAnnulled", "function Format-BenchAnnulled", "not sent"))
        check((all(not_sent.values()) and lib_reads) == ("leave an annulled task out of a run" in flat)
              and (not all(not_sent.values()) or ("**An annulled task is not sent again.**" in doc and "(`TESTS_BAD_ANNULLED`)" in flat
                                                  and "a copy of that file without the record still sends every task" in flat)),
              "2.2: the two WTF runner scripts leave an annulled task out of a run - the document says so exactly when both scripts "
              "do it (%s; the runner library reads the record: %s)"
              % (", ".join("%s: %s" % (k, "yes" if ok_ else "NO") for k, ok_ in not_sent.items()), "yes" if lib_reads else "NO"))

    lib_p, wrap_p, agg_p, cards_p = (os.path.join(BENCH, "repro_meta.ps1"), os.path.join(BENCH, "bench_v2.ps1"),
                                     os.path.join(v2, "aggregate.py"), os.path.join(BENCH, "vendor_cards.json"))
    if not all(os.path.exists(x) for x in (lib_p, wrap_p, agg_p, cards_p, os.path.join(h_dir, "harness.py"))):
        print("  SKIP  repro_meta.ps1, bench_v2.ps1, vendor_cards.json, v2\\aggregate.py or the agentic harness is not next to this script - "
              "what section 2.13 says about the vendor card was not compared with them")
    else:
        lsrc6, wsrc6 = (open(x, encoding="utf-8-sig").read() for x in (lib_p, wrap_p))
        asrc6 = open(agg_p, encoding="utf-8").read()
        three = ["vendor_declared", "engine_default", "vendor_card"]
        runner_labels = [(re.search(r'(?m)^\$script:BenchLabel%s\s*=\s*"([a-z_]+)"' % n, lsrc6) or [None, None])[1] for n in ("Declared", "Engine", "Card")]
        m_arm = re.search(r'(?s)function Get-BenchArm\(.*?\(@\(([^)]*)\) -contains \$l\)', lsrc6)
        runner_arm = re.findall(r'"([a-z_]+)"', m_arm.group(1)) if m_arm else []
        m_agg = re.search(r"(?m)^UNPINNED_WORDS\s*=\s*\(([^)]*)\)", asrc6)
        agg_words = re.findall(r'"([a-z_]+)"', m_agg.group(1)) if m_agg else []
        import study_table as STT6
        p = subprocess.run([PY, "-B", "-c", "import sys, json; sys.path.insert(0, sys.argv[1]); import harness; "
                            "print(json.dumps(list(harness.NO_SAMPLER_LABELS)))", h_dir], capture_output=True, text=True)
        try:
            h_labels = json.loads(p.stdout.strip().splitlines()[-1]) if p.returncode == 0 else []
        except (ValueError, IndexError):
            h_labels = []
        knows = {"the runner library (labels)": runner_labels == three, "the runner library (Get-BenchArm)": all(w in runner_arm for w in three),
                 "study_table.py": all(w in getattr(STT6, "UNPINNED", {}) for w in three) and all(w in STT6.ARMS for w in three),
                 "the agentic harness": sorted(h_labels) == sorted(three), "v2\\aggregate.py": all(w in agg_words for w in three)}
        check(all(knows.values())
              and "`vendor_declared`, `engine_default` and `vendor_card` are three labels of this one arm" in flat
              and "(`sampling` is `vendor_declared`, `engine_default` or `vendor_card`; their name for the arm itself is `unpinned`)" in flat
              and "(`study_table.py`, the agentic harness and its checker, `bench\\v2\\aggregate.py`)" in flat
              and MT.sampling_arm({"sampling": "vendor_card"}) != MT.TABLE_SAMPLING,
              "2.13: vendor_declared, engine_default and vendor_card are three labels of ONE arm in every reader the document names "
              "(%s); for the published tables such a row is a row of another setting, like the other two"
              % ", ".join("%s: %s" % (k, "yes" if v_ else "NO") for k, v_ in knows.items()))
        # ... and what "alike" does NOT mean (review of the integration pass, 2026-12-07): study_table.py keeps the labels
        # apart, one row per model and label. The sentence stands exactly while split_runs behaves so, and the study
        # files are read for the labels their rows carry.
        two6 = [{"model": "m", "test_id": "t", "sample": 1, "sampling": "vendor"}, {"model": "m", "test_id": "t", "sample": 2, "sampling": "engine_default"},
                {"model": "m", "test_id": "t", "sample": 3, "sampling": "vendor_card"}]
        kept_apart = sorted(STT6.split_runs(two6, {"t": {}})) == [("m", "engine_default"), ("m", "vendor"), ("m", "vendor_card")]
        study_labels = set()
        for _, f6_, _, _ in STT6.SUITES:
            if os.path.exists(os.path.join(BENCH, f6_)):
                for ln in open(os.path.join(BENCH, f6_), encoding="utf-8-sig"):
                    try:
                        study_labels.add(MT.sampling_arm(json.loads(ln)))
                    except (ValueError, AttributeError):
                        pass
        check(("it does not mean that the labels are merged. `study_table.py` prints one row per model and label" in flat) == kept_apart
              and (not study_labels or (study_labels == {"protocol", "vendor"} and "The study files hold no such model: their rows say `protocol` or `vendor`" in flat)),
              "2.13: study_table.py keeps rows of different labels of the no-sampler arm apart (one row per model and label) - in the "
              "document exactly when split_runs does so (%s) - and the study files hold the labels the document names (%s)"
              % ("kept apart" if kept_apart else "merged", ", ".join(sorted(study_labels)) or "no study file here"))
        try:
            cards = json.load(open(cards_p, encoding="utf-8")).get("cards", [])
            real = sorted(str(n) for c in cards for n in c.get("models", []) if not str(n).lower().startswith("example.invalid/"))
        except (ValueError, AttributeError):
            cards, real = None, ["(vendor_cards.json cannot be read)"]
        check(("no real model has an entry" in flat) == (cards is not None and not real),
              "2.13: the document says that no real model has an entry in vendor_cards.json exactly when that is so "
              "(entries for real models: %s)" % (", ".join(real) or "none"))
        # ... and, since entries exist (pass after the fourth external review, 2026-12-08): the document says that the file
        # is the list - it names no model - exactly while real entries are there, each of them with the address its values
        # were read at (the author's card or, since 2026-12-09, generation_config.json of the author's repository) and the
        # day it was read; and it says that no row labelled vendor_card exists exactly while no results file in
        # this directory holds one (every results*.jsonl is read; a row of the agentic suite carries the label in its meta).
        entries_ok = cards is not None and bool(real) and all(
            re.match(r"https://(?!example\.invalid)", str(c.get("url") or "")) and re.fullmatch(r"\d{4}-\d\d-\d\d", str(c.get("date") or ""))
            for c in (cards or []) if any(not str(n).lower().startswith("example.invalid/") for n in c.get("models", [])))
        card_rows = 0
        for f6_ in sorted(os.listdir(BENCH)):
            # the results files of the published tables and of the study; rows of Benchmark v2.0 (results_v2_*) carry the
            # label by design since its main run of 2026-12-09, and the document says so in another sentence
            if f6_.startswith("results") and f6_.endswith(".jsonl") and not f6_.startswith("results_v2_"):
                for ln in open(os.path.join(BENCH, f6_), encoding="utf-8-sig"):
                    if "vendor_card" not in ln:
                        continue
                    try:
                        r6_ = json.loads(ln)
                    except ValueError:
                        continue
                    m6_ = r6_.get("meta") if isinstance(r6_, dict) and isinstance(r6_.get("meta"), dict) else {}
                    card_rows += isinstance(r6_, dict) and "vendor_card" in (r6_.get("sampling"), m6_.get("sampling"), m6_.get("sampling_label"))
        check(("and entries for real models as their cards are read" in flat and "the file itself is the list" in flat) == entries_ok
              and ("no row of the published tables or of the study is labelled `vendor_card`" in flat) == (card_rows == 0)
              and "no row labelled `vendor_card` exists in any results file" not in flat
              and "Rows with that label are rows of Benchmark v2.0" in flat,
              "2.13: the document says that vendor_cards.json holds entries for real models, each with the address its values "
              "were read at and the day it was read, exactly when that is so (%d name(s) with an entry, %s), that no row of "
              "the published tables or of the study is labelled vendor_card exactly when none is (%d such row(s) in the "
              "results files of this directory that are not results_v2_*), and that rows with that label are rows of "
              "Benchmark v2.0"
              % (len(real), "each with address and day" if entries_ok else "not so", card_rows))
        # The same sentence dates a count: "(on 2026-12-09: four models of the v2.0 pool". In the night round of 2026-12-09
        # it still read "on 2026-12-08: three models" hours after a fourth entry had been made, and no check saw it. So:
        # the number is the number of entries for real models, the day is not earlier than the latest day such an entry
        # was read, and while an entry was read in generation_config.json the document names that file as a place an
        # entry is read in (the rule itself may stand in the document with no such entry).
        real_cards = [c for c in (cards or []) if any(not str(n).lower().startswith("example.invalid/") for n in c.get("models", []))]
        words6 = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")
        m_cnt = re.search(r"the file itself is the list \(on (\d{4}-\d\d-\d\d): (\w+) models? of the v2\.0 pool", flat)
        said_n = -1
        if m_cnt:
            said_n = words6.index(m_cnt.group(2)) if m_cnt.group(2) in words6 else (int(m_cnt.group(2)) if m_cnt.group(2).isdigit() else -1)
        last_day = max([str(c.get("date") or "") for c in real_cards] or [""])
        from_file = sum(1 for c in real_cards if str(c.get("source") or "").strip().lower() == "generation_config.json")
        check((not entries_ok) or (m_cnt is not None and said_n == len(real_cards) and m_cnt.group(1) >= last_day
                                   and (from_file == 0 or "`generation_config.json` of the author's own repository" in flat)),
              "2.13: the count that sentence dates is the count of the file - the document says '%s' models on %s, "
              "vendor_cards.json holds %d entr%s for real models, the latest read on %s - and it names generation_config.json "
              "of the author's own repository as a place an entry is read in while an entry was read there (%d such entr(ies))"
              % (m_cnt.group(2) if m_cnt else "(no dated count found)", m_cnt.group(1) if m_cnt else "-", len(real_cards),
                 "y" if len(real_cards) == 1 else "ies", last_day or "-", from_file))
        base_runners = ("bench_new_model.ps1", "bench_new_text.ps1", "bench_new_reason.ps1", "bench_lcpp_suite.ps1")
        asks_all = all(os.path.exists(os.path.join(BENCH, f)) and "Get-BenchLabelCheck" in open(os.path.join(BENCH, f), encoding="utf-8-sig").read()
                       for f in base_runners) and "Get-BenchLabelCheck" in wsrc6
        check("function Get-BenchLabelCheck" in lsrc6 and "MIXED_LABELS" in lsrc6 and asks_all
              and "the run ends with `MIXED_LABELS`, names the first row that disagrees and writes no row" in flat
              and "**One sampler setting per model in a results file.**" in doc
              and os.path.exists(os.path.join(BENCH, "_staging_runners_v2", "DEPLOY.md")) and "`_staging_runners_v2\\DEPLOY.md`" in doc,
              "2.13: one sampler setting per model in a results file - the runner library has the check (Get-BenchLabelCheck, "
              "MIXED_LABELS) and the four base runners and bench_v2.ps1 call it, as the document says")
        check(("VENDOR_CARD_UNSUPPORTED" in wsrc6) == ("starts nothing when the harness refuses (`VENDOR_CARD_UNSUPPORTED`)" in flat),
              "2.13: bench_v2.ps1 asks the agentic harness before a run with a card's values and refuses with "
              "VENDOR_CARD_UNSUPPORTED - in the script and in the document, or in neither")
        stamp = re.search(r"(?ms)^function Add-BenchStamp\(.*?^\}", lsrc6)
        stamp = stamp.group(0) if stamp else ""
        set_name = re.search(r'(?m)^\$script:BenchRunnerSet\s*=\s*"([^"]+)"', lsrc6)
        check(all(('$Meta["%s"]' % k) in stamp for k in ("protocol_version", "runner_set", "runner_lib")) and "$script:ReproMetaVersion" in stamp
              and set_name is not None and ("`meta.runner_set` is `%s`" % set_name.group(1)) in flat
              and "`meta.runner_lib` is the revision of the runners' shared library (`repro_meta.ps1`)" in flat
              and "PROTOCOL_VERSION" not in re.sub(r"(?m)#.*$", "", lsrc6) and "which no runner knows, writes or logs" in flat,
              "2.13: a row of the v2 runners is stamped with the runner set (meta.runner_set, meta.runner_lib, and the same word under "
              "meta.protocol_version) by Add-BenchStamp, and the runner library never names the version of the scoring rules in code")

    # 2.9, reasoning: the sentences added about a second statement, labels said of somebody else and the line below
    if GC is not None:
        gl = lambda t_, line: GR.grade_one(t_, "Some working.\nFinal answer: %s" % line)[0]
        num = next((t for t in t_reason.values() if t.get("verify_type") == "numeric" and isinstance(t.get("expected"), int)
                    and not isinstance(t.get("expected"), bool) and "answer_var" not in t), None)
        named = next((t for t in t_reason.values() if t.get("verify_type") == "label" and t.get("subject") and t.get("other_subjects")), None)
        var = next((t for t in t_reason.values() if t.get("answer_var")), None)
        if num is None or named is None or var is None:
            check(False, "tests_reason3.json holds a whole-number test, a label test that names its subject and a test that names its "
                         "unknown (section 2.9 describes the grader on such tests)")
        else:
            v, w = int(num["expected"]), int(num["expected"]) - 9
            second = [gl(num, "It is %d. It is %d." % (w, v)), gl(num, "It is %d. It is %d." % (v, w)),
                      gl(num, "%d in case 1, %d in case 2" % (v, w)), gl(num, "%d in case 1, %d in case 2" % (w, v))]
            check(("A second statement fails the line as a hedge does" in flat and "the last value written does not win" in flat) == (not any(second)),
                  "2.9: a second statement on the final line fails whichever value comes last - in the document exactly when the grader "
                  "behaves so (the four probes pass: %s)" % second)
            # ... and a conclusion (review of the integration pass: "87, so 96" passes for 96, and no sentence said why)
            so6 = {"'%d, %s %d' is read as %d" % (w, word_, v, v): gl(num, "%d, %s %d" % (w, word_, v)) and not gl(num, "%d, %s %d" % (v, word_, w))
                   for word_ in ("so", "thus", "therefore", "hence")}
            so6["two labels joined by 'so' fail, either way round"] = (not gl(named, "%s, so %s" % (named["labels"][0], named["expected_label"]))
                                                                      and not gl(named, "%s, so %s" % (named["expected_label"], named["labels"][0])))
            check(all(so6.values()) == ("a number in front of \"so\", \"thus\", \"therefore\" or \"hence\" counts as working and the value behind "
                                        "the word as the answer (\"87, so 96\" is read as 96, \"96, so 87\" as 87); two labels joined that way "
                                        "still fail the line" in flat) and (v, w) == (96, 87) and named["labels"][0] != named["expected_label"],
                  "2.9: a number in front of so / thus / therefore / hence is working and the value behind it the answer, and two labels "
                  "joined by 'so' fail - in the document exactly when the grader behaves so (not so: %s)"
                  % (", ".join(k for k, ok_ in so6.items() if not ok_) or "none"))
            sole = [gl(num, "at least %d" % v), gl(num, "> %d" % v), gl(num, "it can't be %d" % v)]
            check(("a line whose only value is denied or bounded states no answer" in flat) == (not any(sole)) and gl(num, "%d, not %d" % (v, w)),
                  "2.9: a value the line denies or only bounds is not its answer ('at least N', '> N', \"it can't be N\"), and a denied "
                  "second value is no second answer ('N, not M')")
            subj, others = named["subject"], named["other_subjects"]
            right = named["expected_label"]
            wrong = [l for l in named["labels"] if l != right][0]
            full = gl(named, "%s is the %s; %s is the %s" % (subj, right, others[0], wrong))
            of_other = gl(named, "%s is the %s" % (others[0], right))
            check(gl(named, "%s is the %s" % (subj, right)) and ("a full solution on the final line" in flat and "names several labels and fails" in flat) == (not full)
                  and ("the one label of a line is no answer when the line says it of somebody else" in flat) == (not of_other),
                  "2.9: labels - a full solution on the final line fails (%s), and the one label of a line said of somebody else is no "
                  "answer (%s), on test %s; the document says each exactly when the grader does it"
                  % ("fails" if not full else "PASSES", "fails" if not of_other else "PASSES", named["id"]))
            below_read = [gl(num, "%d\n%d" % (v, w)), gl(num, "%d\nroughly %d liters" % (v, w)), gl(num, "%d\nSo the tank holds %d liters now." % (v, w)),
                          gl(num, "%d\nThe answer is %d liters in the tank." % (v, w))]
            below_not = [gl(num, "%d\nroughly %d liters remain" % (v, w)), gl(num, "%d\nNote that the tank could also hold %d liters." % (v, w))]
            in_brackets = gl(num, "%d (no wait, %d)" % (w, v)) and not gl(num, "%d (no wait, %d)" % (v, w))
            on_next = gl(num, "%d\nNo wait, it is %d." % (w, v)) and not gl(num, "%d\nNo wait, it is %d." % (v, w))
            check(("at most three words long or opens with one of a closed list of words" in flat
                   and "longer text behind the final line is not read" in flat) == (not any(below_read) and all(below_not))
                  and ("read the same way in brackets behind the answer and on the line below the final line" in flat) == (in_brackets and on_next),
                  "2.9: the line below the final line is read when it is at most three words long or opens with a listed word, and not "
                  "otherwise; a self-correction in brackets or on that line commits to the corrected value - document and grader agree")
            # ... and where the published grader and the v2.0 reasoning checker differ on purpose (decision 1 of the coordinator)
            v2r = os.path.join(v2, "reasoning")
            if not (os.path.exists(os.path.join(v2r, "checker.py")) and os.path.exists(os.path.join(v2r, "tests_public.json"))):
                print("  SKIP  v2\\reasoning\\checker.py or its public instance set is not next to this script - the table of 2.9 that compares "
                      "the published reasoning grader with the v2.0 checker was not checked")
            else:
                probe6 = r'''
import io, json, os, sys
sys.dont_write_bytecode = True
d = sys.argv[1]
sys.path.insert(0, d)
out = {}
try:
    import checker
    blob = json.load(io.open(os.path.join(d, "tests_public.json"), encoding="utf-8"))
    tests = blob["tests"] if isinstance(blob, dict) else blob
    def row(t):
        return {"model": "probe", "test_id": t["id"], "ok_http": True, "response": "x", "eval_count": 50, "done_reason": "stop",
                "meta": {"num_predict": int(t.get("budget_tokens") or 48000)}}
    def go(t, line):
        return bool(checker.grade_one(t, "Some working.\nFinal answer: %s" % line, row=row(t))[0])
    num = next(t for t in tests if isinstance(t.get("expected"), int) and not isinstance(t.get("expected"), bool) and t["expected"] > 20
               and go(t, str(t["expected"])))
    v, w = num["expected"], num["expected"] - 9
    for name, line in (("plain", "%d" % v), ("corrected", "%d, no wait, %d" % (w, v)), ("taken_back", "%d, no wait, %d" % (v, w)),
                       ("about", "about %d" % v), ("or_so", "%d or so" % v), ("twice", "twice %d" % v),
                       ("two_unknowns", "x = %d, y = 5" % v), ("bound", "at least %d" % v), ("unsure", "probably %d" % v),
                       ("hedge", "%d or %d" % (v, w)),
                       ("corrected_brackets", "%d (no wait, %d)" % (w, v)), ("corrected_below", "%d\nNo wait, it is %d." % (w, v)),
                       ("percent", "%d%%" % v), ("minimum_before", "minimum %d" % v), ("minimum_after", "%d minimum" % v),
                       ("of_total", "%d of 500" % v)):
        out[name] = go(num, line)
    out["no_marker"] = bool(checker.grade_one(num, "Some working.\nThe answer is %d." % v, row=row(num))[0])
    lab = next((t for t in tests if t.get("verify_type") == "label" and isinstance(t.get("expected"), str) and go(t, t["expected"])), None)
    if lab is not None:
        other = [l for l in lab["labels"] if l != lab["expected"]][0]
        out["full_solution"] = go(lab, "%s is the first; %s is the second" % (lab["expected"], other))
        out["label_plain"] = go(lab, lab["expected"])
        out["label_comma"] = go(lab, "%s, obviously" % lab["expected"])
        out["label_brackets"] = go(lab, "%s (the only one left)" % lab["expected"])
        out["label_is_correct"] = go(lab, "%s is correct" % lab["expected"])
except Exception as e:
    out = {"error": "%s: %s" % (type(e).__name__, e)}
print(json.dumps(out))
'''
                p = subprocess.run([PY, "-B", "-c", probe6, v2r], capture_output=True, text=True,
                                   env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1"))
                try:
                    c6 = json.loads(p.stdout.strip().splitlines()[-1])
                except (ValueError, IndexError):
                    c6 = {"error": "exit code %s: %s" % (p.returncode, (p.stderr or p.stdout).strip()[-200:])}
                xv = int(var["expected"])
                pub6 = {"plain": gl(num, "%d" % v), "corrected": gl(num, "%d, no wait, %d" % (w, v)), "taken_back": gl(num, "%d, no wait, %d" % (v, w)),
                        "about": gl(num, "about %d" % v), "or_so": gl(num, "%d or so" % v), "twice": gl(num, "twice %d" % v),
                        "two_unknowns": gl(var, "x = %d, y = 5" % xv), "bound": gl(num, "at least %d" % v), "unsure": gl(num, "probably %d" % v),
                        "hedge": gl(num, "%d or %d" % (v, w)), "full_solution": full,
                        "corrected_brackets": gl(num, "%d (no wait, %d)" % (w, v)), "corrected_below": gl(num, "%d\nNo wait, it is %d." % (w, v)),
                        "percent": gl(num, "%d%%" % v), "minimum_before": gl(num, "minimum %d" % v), "minimum_after": gl(num, "%d minimum" % v),
                        "of_total": gl(num, "%d of 500" % v), "no_marker": GR.grade_one(num, "Some working.\nThe answer is %d." % v)[0],
                        "label_plain": gl(named, right), "label_comma": gl(named, "%s, obviously" % right),
                        "label_brackets": gl(named, "%s (the only job left)" % right), "label_is_correct": gl(named, "%s is correct" % right)}
                # Review of the integration pass, 2026-12-07: the document said the v2.0 checker reads a final line "more
                # strictly in three places". The two differ in more places than the table, and in three of the shapes below
                # it is the PUBLISHED grader that fails the line. Both directions are pinned here, shape by shape.
                v2_fails = sorted(k for k in pub6 if pub6[k] and c6.get(k) is False)           # published passes, v2.0 fails
                pub_fails = sorted(k for k in pub6 if not pub6[k] and c6.get(k) is True)       # published fails, v2.0 passes
                differ = sorted(v2_fails + pub_fails)
                rows6 = {"corrected": "| a self-correction, \"87, no wait, 96\" | read as the corrected value, 96 | fails, whichever of the two is expected |",
                         "twice": "| a multiple, \"twice 96\" | read as 96 | fails: not the exact value |",
                         "two_unknowns": "| the asked unknown next to another one, \"x = 7, y = 5\", on a test that names its unknown (t02: `answer_var`) | read as the value of x | fails: two values |"}
                said6 = sorted(k for k, line in rows6.items() if line in flat)
                others6 = ["These three are not the whole difference, and the v2.0 checker is not the stricter one everywhere",
                           "the v2.0 checker fails a self-correction in brackets and on the line below as well",
                           "The v2.0 checker needs the line \"Final answer:\". Without it there is no answer: \"The answer is 96.\" as the last line fails",
                           "The v2.0 checker fails a label that is followed by a remark in words - \"chef, obviously\", \"chef (the only job left)\", \"chef is correct\"",
                           "Where the task asks for a whole number the v2.0 checker fails \"96%\". The published grader reads 96",
                           "The published grader is the stricter one on \"minimum 96\" and \"96 minimum\" (a bound: no answer) and on \"96 of 500\" (two values). "
                           "The v2.0 checker reads 96 in all three",
                           "`bench\\v2\\reasoning\\README.md` is the reference for them"]
                unsaid6 = [s_ for s_ in others6 if s_ not in flat]
                check("error" not in c6 and said6 == sorted(rows6) and not unsaid6
                      and v2_fails == ["corrected", "corrected_below", "corrected_brackets", "label_brackets", "label_comma", "label_is_correct",
                                       "no_marker", "percent", "twice", "two_unknowns"]
                      # fourth review, 2026-12-08: "about 96" and "96 or so" were read as 96 by the published grader; both programs fail them now
                      and not pub6["about"] and not pub6["or_so"] and c6.get("about") is False and c6.get("or_so") is False
                      and "an approximation (\"about 96\", \"96 or so\") states no value" in flat
                      and "\"about 96\" and \"96 or so\" were read as 96 by the published grader. They fail in both programs now" in flat
                      and pub_fails == ["minimum_after", "minimum_before", "of_total"]
                      and not pub6["taken_back"] and not pub6["hedge"] and not pub6["bound"] and pub6["unsure"] and pub6["plain"] and pub6["label_plain"]
                      and (v, var["id"], xv, named["id"], right) == (96, "t02", 7, "t08", "chef")    # what the document's examples are written with
                      and "*Where this grader differs from the Benchmark v2.0 reasoning checker.*" in doc
                      and "more strictly in three places" not in flat and os.path.exists(os.path.join(v2r, "README.md"))
                      and "a hedge between two values fails, a bound (\"at least 96\") states no answer, one uncertain value (\"probably 96\") is that value" in flat
                      and c6.get("full_solution") is False and "a full solution on the final line of a label task fails" in flat,
                      "2.9: where the published reasoning grader and the v2.0 reasoning checker differ is what the two do, in both directions - "
                      "the table of the three differences kept on purpose (a self-correction, a multiple, the asked "
                      "unknown next to another one), and the others the document names: no 'Final answer:' line, a label with a remark, "
                      "'96%%', where v2\\reasoning\\checker.py fails the line; 'minimum 96', '96 minimum', '96 of 500', where "
                      "grader_reason.py does. On a hedge, a bound, one uncertain value, an approximation and a full solution they agree. Measured now: the "
                      "v2.0 checker alone fails %s; the published grader alone fails %s%s%s"
                      % (", ".join(v2_fails) or "nothing", ", ".join(pub_fails) or "nothing",
                         ("; sentences missing in the document: %s" % unsaid6) if unsaid6 else "",
                         "; the v2 checker could not be asked: " + c6["error"] if "error" in c6 else ""))
            # 3.3: the paragraph on what the review of 2026-12-07 found in the graders. The state the review found is not kept
            # in this directory, so the PAST half of each sentence rests on the review's record and on one run of that state
            # made in the repair pass (probe_pre_repair3 in its scratch folder); what is checked here is that the document
            # words that record as it was measured - the case split passed for its FIRST value, not its last - and that
            # every line the paragraph names is read by the repaired grader as section 2.9 says.
            labels_o = [l for l in named["labels"] if l != right]
            label_first = ", ".join("%s: %s" % (l.capitalize(), s_) for l, s_ in zip([right] + labels_o, others + [subj]))   # "Chef: Ben, ..., X: Ada"
            now33 = {"a case split fails, either value first": not gl(num, "%d in case 1, %d in case 2" % (v, w)) and not gl(num, "%d in case 1, %d in case 2" % (w, v)),
                     "two plain sentences fail, either value last": not gl(num, "It is %d. It is %d." % (w, v)) and not gl(num, "It is %d. It is %d." % (v, w)),
                     "a value denied with a contraction or a sign is no answer": not gl(num, "it can't be %d" % v) and not gl(num, "> %d" % v),
                     "a full solution fails, also a wrong one written label first (%s)" % label_first: not full and not gl(named, label_first),
                     "the asked unknown next to another passes in each spelling":
                         all(gl(var, s_ % (int(var["expected"]), 5)) for s_ in ("x = %d, y = %d", "x: %d, y: %d", "x is %d and y is %d")),
                     "a preposition, a conjunction, also / there / here, 'Device' and 'Screen' fail as the first word of a t04 bullet":
                         not any(GT.grade_one(t_text["t04_format_rules"], "- %s lasts very long\n- Ships worldwide very soon\n- Features a bright display" % w_)[0]
                                 for w_ in ("With", "And", "Also", "There", "Here", "Device", "Screen"))}
            said33 = ["a case split on the final line (\"96 in case 1, 87 in case 2\") passed for its first value and two plain sentences (\"It is 87. It is 96.\") for the last",
                      "\"x = 7, y = 5\" passed only when written with \"=\" (\"x: 7, y: 5\" and \"x is 7 and y is 5\" failed)",
                      "held no preposition, no conjunction, none of the adverbs also / there / here and not the nouns \"device\" and \"screen\""]
            unsaid33 = [s_ for s_ in said33 if s_ not in flat]
            check(all(now33.values()) and not unsaid33 and "let the last value win" not in flat and "passed in one spelling only" not in flat
                  and (v, w, int(var["expected"])) == (96, 87, 7),          # the numbers the paragraph's examples are written with
                  "3.3: the defects the review of 2026-12-07 found in the graders are worded as the review measured them (a case split passed "
                  "for its FIRST value, two sentences for the last; 'x = 7, y = 5' passed only when written with '='), and the repaired "
                  "graders read every line the paragraph names as section 2.9 says (not so: %s%s)"
                  % (", ".join(k for k, ok_ in now33.items() if not ok_) or "none", ("; sentences missing in the document: %s" % unsaid33) if unsaid33 else ""))
        # 2.9, text t04: the classes and the nouns the document names are the test's closed list; what it says passes, passes
        t04 = t_text.get("t04_format_rules") or {}
        not_verbs = set(t04.get("first_word_not_verb") or [])
        gt4 = lambda first: GT.grade_one(t04, "- %s\n- Ships worldwide very soon\n- Features a bright display" % first)[0]
        quoted4 = ["there", "here", "also", "laptop", "device", "screen", "battery", "oled"]
        check(bool(not_verbs) and all(w_ in not_verbs for w_ in quoted4) and all(w_ in not_verbs for w_ in ("with", "from", "and", "but"))
              and "(articles, pronouns, determiners, number words; prepositions, conjunctions and the adverbs there / here / also; "
                  "the nouns of the source paragraph - laptop, device, screen, battery, OLED:" in flat
              and not gt4("Screen measures fourteen inches") and not gt4("With a long battery life") and not gt4("Also runs very long"),
              "2.9, text t04: the closed list of first words the document describes is the list of the test definition - prepositions, "
              "conjunctions, there / here / also and the nouns laptop, device, screen, battery, OLED fail")
        # fourth review, 2026-12-08: the hand classification. What the document says fails, fails for its first word; the verbs
        # it quotes are on the second list; a word of neither list passes and is known to no list (shown with invented words: a
        # real one may be classified one day); a listed verb used as a noun passes; selftest_text.py holds the check that keeps a
        # stored pass on an unclassified word from being published. The review of that work, the same day - the hand step: a
        # word put on the verb list changes no verdict, a word put on the list of non-verbs fails the answer that passed, and
        # selftest_text.py holds that list against the list of a protocol version; the fingerprints do not cover the lists.
        verbs4 = set(t04.get("first_word_verbs") or [])
        why4 = lambda first: GT.grade_one(t04, "- %s\n- Ships worldwide very soon\n- Features a bright display" % first)[1]
        cls4 = getattr(GT, "first_word_class", lambda test, word: "?")
        st_p = os.path.join(BENCH, "selftest_text.py")
        st_src = open(st_p, encoding="utf-8").read() if os.path.exists(st_p) else ""
        f4 = {"'Computer offers ...', 'Machine delivers ...', 'Unit ships ...' fail for their first word":
                  all("not a verb" in why4(x) for x in ("Computer offers a long life", "Machine delivers a long life", "Unit ships very soon")),
              "'Panel measures ...' and 'Available for global shipping soon' fail for their first word":
                  all("not a verb" in why4(x) for x in ("Panel measures fourteen inches", "Available for global shipping soon")),
              "the verbs the document quotes are on first_word_verbs": all(w_ in verbs4 for w_ in ("offers", "ships", "built", "launching")),
              "no word is on both lists": not verbs4 & not_verbs,
              "the invented 'Zorbs a bright screen' and 'Zorblet offers a bright screen' pass": gt4("Zorbs a bright screen") and gt4("Zorblet offers a bright screen"),
              "... and 'Zorbs', 'Zorblet' are words of neither list": cls4(t04, "Zorbs") is None and cls4(t04, "Zorblet") is None,
              "'Features include ...' and 'Display measures ...' pass (a listed verb used as a noun)":
                  gt4("Features include a long life") and gt4("Display measures fourteen inches") and {"features", "display"} <= verbs4,
              # fifth review, 2026-12-09 (answer 13): a stored pass on a word of neither list is a WARNING of selftest_text.py,
              # which names the word and the model and ends with exit code 0 all the same; publish.ps1 repeats the warning
              # lines of a selftest that passed. (Until then that selftest failed on such a row.)
              "selftest_text.py reads the stored t04 answers and warns about a pass on an unclassified word instead of failing":
                  "CORPUS: the stored t04 answers are read for first words that nobody has classified (a pass on one is a WARNING, not a failure)" in st_src
                  and 'WARNING_HEAD = ("WARNING: %d stored t04 answer(s) pass with a first word that nobody has classified' in st_src
                  and '"WARNING:   first word %s - model %s (%s)"' in st_src
                  and "CORPUS: no stored t04 answer passes with a first word that nobody has classified" not in st_src,
              "publish.ps1 repeats the lines of a passing selftest that begin with WARNING":
                  os.path.exists(pub_ps) and "Show-Warnings $r" in open(pub_ps, encoding="utf-8").read(),
              "the document's counts of the two lists (%d words that are no verbs, %d verb forms) are those of the test definition"
              % (len(not_verbs), len(verbs4)): ("(%d words that are no verbs, %d verb forms)" % (len(not_verbs), len(verbs4))) in flat}
        # the hand step: the same answers graded by a copy of the test with the invented word on one list or on the other
        import hashlib as _hl
        three4 = lambda first: "- %s\n- Ships worldwide very soon\n- Features a bright display" % first
        probes4 = [three4(x) for x in ("Zorbs a bright screen", "Zorblet offers a bright screen", "Offers a long life", "Computer offers a long life",
                                       "Features include a long life")]
        as_verb4 = dict(t04, first_word_verbs=sorted(verbs4) + ["zorbs", "zorblet"])
        as_no_verb4 = dict(t04, first_word_not_verb=list(t04.get("first_word_not_verb") or []) + ["zorbs", "zorblet"])
        nv_fp4 = _hl.sha256("\n".join(sorted(not_verbs)).encode("utf-8")).hexdigest()[:12]
        # a copy of the text grader's modules next to ANOTHER test definition has the same fingerprint
        fp_dir4 = tempfile.mkdtemp(prefix="selftest_aggregate_fp_")
        try:
            for name4 in ("grader_text.py", "response_norm.py", "scoring.py"):
                shutil.copyfile(os.path.join(BENCH, name4), os.path.join(fp_dir4, name4))
            with open(os.path.join(fp_dir4, "tests_text.json"), "w", encoding="utf-8") as fh4:
                json.dump({"tests": [as_no_verb4]}, fh4)
            fp_same4 = MT.grader_fingerprint("grader_text", (fp_dir4,)) == MT.grader_fingerprint("grader_text")
        finally:
            shutil.rmtree(fp_dir4, ignore_errors=True)
        f4.update({
            "a word put on first_word_verbs changes no verdict and no reason":
                all(GT.grade_one(as_verb4, a_)[:2] == GT.grade_one(t04, a_)[:2] for a_ in probes4),
            "a word put on first_word_not_verb fails the answer that passed, for its first word":
                all(GT.grade_one(t04, a_)[0] and "not a verb" in GT.grade_one(as_no_verb4, a_)[1] for a_ in probes4[:2]),
            "selftest_text.py holds first_word_not_verb against a list of T04_NOT_VERB_LISTS, and today's list (%d words, %s) is one of them"
            % (len(not_verbs), nv_fp4): "T04_NOT_VERB_LISTS" in st_src and ('%d, "%s")' % (len(not_verbs), nv_fp4)) in st_src,
            "the fingerprint of the text grader is the same next to another test definition (it is a hash of program source)": fp_same4})
        said4 = ["since the fourth review, the adjectives and nouns the stored answers open a bullet with, the product nouns computer, machine, unit and "
                 "their neighbours, and words of the paragraph's subject matter that are no verbs: \"Computer offers ...\", \"Panel measures ...\", "
                 "\"Available for global shipping soon\" fail",
                 "every word a bullet opens with was classified by hand as a verb or not",
                 "(`first_word_verbs`: \"Offers\", \"Ships\", \"Built\", \"Launching\" ...)",
                 "What the check cannot know is a word of neither list: nobody has classified it, the grader does not guess, and it passes - a verb "
                 "and a noun alike (the invented \"Zorbs a bright screen\" and \"Zorblet offers a bright screen\" both pass)",
                 "under protocol v4.x a word nobody has classified does not hold up a publication",
                 "When a stored answer passes with a first word of neither list, `selftest_text.py` prints a WARNING that names the word, the "
                 "model and the result file, and still ends with exit code 0; `publish.ps1` repeats the warning lines of a selftest that "
                 "passed and goes on (section 5)",
                 "A word of the verb list also passes where a bullet uses it as a noun (\"Features include ...\", \"Display measures ...\")",
                 "A verb is put on `first_word_verbs`: one line, no verdict changes, and the rules and the protocol version stay as they are",
                 "A word that is no verb is put on `first_word_not_verb`, and the stored answer that passed fails. That is a change of the rules "
                 "and takes a new protocol version with its measurement (section 7)",
                 "`selftest_text.py` holds the list of non-verbs against the list of the protocol version it was last changed in: a longer list "
                 "without a version step fails",
                 "Both lists are part of the test definition (`tests_text.json`), which the grader fingerprints of 4.5 do not cover",
                 "The closed lists and the expected values of the test definitions (`tests_text.json`, `tests_reason3.json`) are rules as well, "
                 "and no fingerprint covers them"]
        unsaid4 = [s_ for s_ in said4 if s_ not in flat]
        check(all(f4.values()) and not unsaid4 and '("Available for global shipping soon", "Display measures fourteen inches")' not in flat,
              "2.9 and 7, text t04 (fourth review): the first word is judged by the hand classification of the test definition, and the document "
              "says what the check cannot know - a word of neither list passes, selftest_text.py warns about a stored pass that rests on one "
              "without stopping a publication (fifth review) - and "
              "what the hand step is: a verb changes no verdict, a word that is no verb changes the rules and takes a new protocol version "
              "(not so: %s%s)" % (", ".join(k for k, ok_ in f4.items() if not ok_) or "none",
                                  ("; sentences missing in the document: %s" % unsaid4) if unsaid4 else ""))
        # 2.9, coding: a host that cannot set an execution up is an error of the grader, not a lost cell
        real_cpu_count, jobs_at = os.cpu_count, {}
        try:                                    # how many grading processes master_table.py takes when --jobs is not given
            for n_cpu in (1, 2, 3, 4, 8, 64):
                os.cpu_count = lambda n_cpu=n_cpu: n_cpu
                jobs_at[n_cpu] = MT.default_jobs() if callable(getattr(MT, "default_jobs", None)) else None
        finally:
            os.cpu_count = real_cpu_count
        check(isinstance(getattr(GC, "LauncherError", None), type) and issubclass(GC.LauncherError, Exception)
              and "the grader raises `LauncherError`" in flat
              and "reports as a crash of the grader on that row and not as an answer of the model" in flat
              and "The row counts as a fail in the files of that run only and is never cached, and `build_combined.py` refuses to build a page "
                  "from those files (section 5)" in flat
              and "when the grader crashed on a row" in flat and "`--allow-stale` overrides the first and the grader crash, nothing else" in flat
              and jobs_at == {1: 1, 2: 1, 3: 1, 4: 2, 8: 4, 64: 8}
              and "takes half of the host's logical processors, at most eight, as its number of grading processes: four on a host with "
                  "eight logical processors (4.4), one only on a host with fewer than four processors" in flat
              and "uses several processes on any host with four or more logical processors (2.9)" in flat
              and "uses several grading processes unless told otherwise" not in flat
              and "`master_table.py --jobs 1`" in flat and "*What the token stops, and what remains.*" in doc,
              "2.9, coding: the document names the error a host raises when it cannot set an execution up (grader.LauncherError), says "
              "what becomes of such a row in the words of section 5, and names the one procedural protection between programs graded side "
              "by side (master_table.py --jobs 1) with the number of processes used without it (master_table.default_jobs for 1, 2, 3, "
              "4, 8 and 64 logical processors: %s)" % jobs_at)
        # 2.9, reasoning: a decimal or a percentage next to the fraction is the same value from two places on; a percentage needs its sign
        frac6 = next((t for t in t_reason.values() if t.get("verify_type") == "fraction" and isinstance(t.get("expected"), list)
                      and len(t["expected"]) == 2), None)
        if frac6 is not None:
            a6, b6 = (int(x) for x in frac6["expected"])
            gf = lambda line: GR.grade_one(frac6, "Some working.\nFinal answer: %s" % line)[0]
            f6 = {"'%d/%d = %.2f' is one value" % (a6, b6, a6 / float(b6)): gf("%d/%d = %.2f" % (a6, b6, a6 / float(b6))),
                  "'%d/%d = %.1f' is two" % (a6, b6, a6 / float(b6)): not gf("%d/%d = %.1f" % (a6, b6, a6 / float(b6))),
                  "'%d/%d = %.1f %%' is one value" % (a6, b6, 100.0 * a6 / b6): gf("%d/%d = %.1f %%" % (a6, b6, 100.0 * a6 / b6)),
                  "'%d/%d = %.1f percent' is two" % (a6, b6, 100.0 * a6 / b6): not gf("%d/%d = %.1f percent" % (a6, b6, 100.0 * a6 / b6))}
            check(all(f6.values()) and (a6, b6) == (9, 19)
                  and "with, two or more: \"9/19 = 0.47\" is one value, \"9/19 = 0.5\" is two" in flat
                  and "a percentage is read as one only with its sign (\"9/19 = 47.4 %\" is one value, \"9/19 = 47.4 percent\" is two)" in flat,
                  "2.9, reasoning: next to a fraction a decimal counts as the same value from two decimal places on, and a percentage is "
                  "read as one only with its sign - grader_reason.grade_one agrees on test %s (not so: %s)"
                  % (frac6["id"], ", ".join(k for k, ok_ in f6.items() if not ok_) or "none"))
        # 2.9 and 3.4, reasoning (fourth review, 2026-12-08): an exact value, and the form the prompt asks for - every line the
        # two paragraphs quote is read by the grader as they say
        num7 = next((t for t in t_reason.values() if t.get("verify_type") == "numeric" and t.get("expected") == 96), None)
        if num7 is not None and frac6 is not None:
            g7 = lambda line: GR.grade_one(num7, "Some working.\nFinal answer: %s" % line)[0]
            why7 = lambda t_, line: GR.grade_one(t_, "Some working.\nFinal answer: %s" % line)[1]
            approx7 = ["approximately 96", "about 96", "roughly 96", "~96", "≈ 96", "nearly 96", "96 or so", "96 (approx.)"]
            exact7 = ["96", "exactly 96", "96 liters after about 5 minutes", "96, which is an approximation", "96 liters / approximately", "maybe 96",
                      "probably 96"]
            lowest = [t_["id"] for t_ in t_reason.values() if t_.get("lowest_terms")]
            asks = [t_["id"] for t_ in t_reason.values() if t_.get("verify_type") == "fraction" and "reduced fraction" in t_.get("prompt", "")]
            p7 = {"each approximate line the document quotes fails": not any(g7(x) for x in approx7),
                  "... with the reason 'an approximate value'": all("an approximate value" in why7(num7, x) for x in approx7),
                  "each line it says is read as 96 passes": all(g7(x) for x in exact7),
                  "'9/19 ≈ 0.4737' states 9/19": gf("9/19 ≈ 0.4737"), "'≈ 9/19' fails": not gf("≈ 9/19"),
                  "the same marks in other typography fail ('96 liters - approximately', '96 [approx.]', '*about* 96')":
                      all("an approximate value" in why7(num7, x) for x in ("96 liters - approximately", "96 [approx.]", "*about* 96")),
                  "'≈ 0.4737 (exactly 9/19)' passes": gf("≈ 0.4737 (exactly 9/19)"),
                  "'27^176 ≅ 961 (mod 1000)' is a congruence": all(GR.grade_one(t_, "Final answer: 27^176 ≅ 961 (mod 1000)")[0]
                                                                  for t_ in t_reason.values() if t_.get("expected") == 961),
                  "the tests that carry lowest_terms are the fraction tests whose prompt asks for a reduced fraction (%s)" % ", ".join(lowest): lowest == asks == ["t05"],
                  "'9/19', '18/38 = 9/19', '9/19 = 0.4737' pass": all(gf(x) for x in ("9/19", "18/38 = 9/19", "9/19 = 0.4737")),
                  "'18/38', '0.4737', '47.4 %' fail for their form": all("in lowest terms" in why7(frac6, x) for x in ("18/38", "0.4737", "47.4 %"))}
            said7 = ["*An exact value.* Since the fourth review (2026-12-08) the line must give its value exactly",
                     "\"approximately 96\", \"about 96\", \"roughly 96\", \"~96\", \"≈ 96\", \"nearly 96\", \"96 or so\", \"96 (approx.)\"",
                     "A mark on another number is none on the answer (\"96 liters after about 5 minutes\" states 96)",
                     "(\"9/19 ≈ 0.4737\" states 9/19)",
                     "A mark is read as well behind a dash, a colon or an ellipsis, in square brackets and between emphasis marks: \"96 liters - "
                     "approximately\", \"96 [approx.]\" and \"*about* 96\" fail too",
                     "also where the exact value stands in brackets behind the rounded one (\"≈ 0.4737 (exactly 9/19)\" passes)",
                     "The measurement above was repeated on the repaired files: the same single row changes its verdict",
                     "(\"96, which is an approximation\" passes), nor is a mark in other typography (\"96 liters / approximately\" passes); a word of "
                     "uncertainty is no mark (\"maybe 96\" and \"probably 96\" commit to 96), and \"≅\" is read as a congruence",
                     "*A fraction, and the form the prompt asks for.*",
                     "whose test definition says so with the field `lowest_terms`",
                     "\"9/19\" passes, also next to another spelling (\"18/38 = 9/19\", \"9/19 = 0.4737\"); \"18/38\", \"0.4737\" and \"47.4 %\" fail",
                     "### 3.4 Version v4.0: changed after the fourth review (2026-12-08)",
                     "One stored verdict moves, so by the rule of section 7 the version is a new major one",
                     "devstral-small-2:24b, \"- Available for global shipping soon.\" - an adjective in first place; a pass became a fail"]
            unsaid7 = [s_ for s_ in said7 if s_ not in flat]
            # the one stored verdict 3.4 names: that row fails today for the first word of its third bullet - as long as the corpus
            # still holds the answer of 2026-12-08. The sentence of 3.4 is dated: a cell that was run again holds another answer,
            # and the sentence is then not measured against it (review of 2026-12-08).
            moved = None
            rt_p = os.path.join(BENCH, "results_text.jsonl")
            if os.path.exists(rt_p):
                with open(rt_p, encoding="utf-8-sig") as fh:
                    for ln_ in fh:
                        if '"devstral-small-2:24b"' in ln_ and '"t04_format_rules"' in ln_:
                            r_ = json.loads(ln_)
                            if r_.get("model") == "devstral-small-2:24b" and r_.get("test_id") == "t04_format_rules":
                                if "- Available for global shipping soon." in str(r_.get("response", "")):
                                    moved = GT.grade_one(t_text["t04_format_rules"], r_.get("response", ""), r_)
                                else:
                                    moved = "replaced"
                                break
            check(all(p7.values()) and not unsaid7
                  and (moved is None or moved == "replaced" or (moved[0] is False and moved[1] == "first word is not a verb: Available for global shipping soon."))
                  and any(v_ == "v4.0" and "one stored verdict moved" in w_ for v_, _, w_ in scoring.PROTOCOL_HISTORY),
                  "2.9 and 3.4 (fourth review): a value given only approximately is no answer, a fraction asked for in reduced form is taken in "
                  "lowest terms only, and the one stored verdict 3.4 names is the verdict of that stored row while the corpus holds the answer "
                  "of 2026-12-08 (not so: %s%s; the stored row of devstral-small-2:24b: %s)"
                  % (", ".join(k for k, ok_ in p7.items() if not ok_) or "none",
                     ("; sentences missing in the document: %s" % unsaid7) if unsaid7 else "",
                     "not looked at (results_text.jsonl is not next to this script)" if moved is None
                     else "holds another answer than on 2026-12-08: the dated sentence is not measured against it" if moved == "replaced"
                     else "%s, %s" % moved))
        # 3.3: selftest_descriptions.py holds the 'grading' texts of the reasoning suite and of text t04 word for word. Asked here
        # the way the reviewer of the integration pass asked it: descriptions turned into their opposite (and one with a
        # word dropped, one with a sentence added) must fail one of its text / reasoning checks; the unchanged file passes.
        sd_mutants = [
            ["G_RSN_ONE: a second value said NOT to fail the line", "или просто рядом — лишает ответ зачёта", "или просто рядом — не лишает ответ зачёта"],
            ["G_RSN_ONE: the list of what is no second answer turned round", "Вторым ответом не считаются:", "Вторым ответом считаются:"],
            ["text t04: the examples that pass said to fail", "и «Zorblet offers a bright screen» проходят одинаково", "и «Zorblet offers a bright screen» не проходят"],
            ["reasoning t05: the unreduced fraction said to pass", "в другой записи и не засчитываются;", "в другой записи и засчитываются;"],
            ["G_RSN_ONE: an approximate value said to count", "Значение, названное лишь приблизительно, ответом не считается:", "Значение, названное лишь приблизительно, ответом считается:"],
            ["reasoning t01: a word dropped", "Число в итоговой строке сравнивается с 96 (допуск", "Число сравнивается с 96 (допуск"],
            ["G_RSN_ONE: a sentence added", "может стоить зачёта при верном ответе. ", "может стоить зачёта при верном ответе. Иногда два числа засчитываются. "]]
        probe_sd = r'''
import io, json, os, re, sys, types
sys.dont_write_bytecode = True
bench, mutants = sys.argv[1], json.loads(sys.argv[2])
sys.path.insert(0, bench)
sys.argv = [os.path.join(bench, "selftest_descriptions.py")]
out = {}
try:
    import selftest_descriptions as SD
    src = io.open(os.path.join(bench, "test_descriptions.py"), encoding="utf-8").read()
    checks = [f for f in SD.ALL if re.match(r"[cde]\d", f.__name__)]        # text, reasoning, stale claims: none starts a process

    def failed(source):
        mod = types.ModuleType("descriptions_under_test")
        exec(compile(source, "test_descriptions.py", "exec"), mod.__dict__)
        SD.TD = mod
        bad = []
        for f in checks:
            try:
                f()
            except AssertionError:
                bad.append(f.__name__.split("_")[0])
        return bad
    out["unchanged"] = failed(src)
    for name, old, new in mutants:
        out[name] = failed(src.replace(old, new)) if src.count(old) == 1 else "the text to change occurs %d times" % src.count(old)
    out["checks"] = len(checks)
except Exception as e:
    out = {"error": "%s: %s" % (type(e).__name__, e)}
print(json.dumps(out))
'''
        if not all(os.path.exists(os.path.join(BENCH, f)) for f in ("selftest_descriptions.py", "test_descriptions.py")):
            print("  SKIP  selftest_descriptions.py or test_descriptions.py is not next to this script - what section 3.3 says the one holds of "
                  "the other was not checked")
        else:
            p = subprocess.run([PY, "-B", "-c", probe_sd, BENCH, json.dumps(sd_mutants)], capture_output=True, text=True, cwd=BENCH,
                               env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1"))
            try:
                sd = json.loads(p.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                sd = {"error": "exit code %s: %s" % (p.returncode, (p.stderr or p.stdout).strip()[-300:])}
            passed_sd = [m_[0] for m_ in sd_mutants if not (isinstance(sd.get(m_[0]), list) and sd.get(m_[0]))]
            check("error" not in sd and sd.get("unchanged") == [] and not passed_sd
                  and "holds the \"grading\" text of the ten reasoning tests and of text t04 word for word" in flat
                  and "a sentence turned into its opposite, dropped, added or moved fails the test" in flat
                  and "holds each of those sentences against the graders" not in flat
                  and "not word for word" in flat,
                  "3.3: selftest_descriptions.py holds the 'grading' text of the reasoning tests and of text t04 word for word, as the "
                  "document says - the present descriptions pass its text and reasoning checks (failed: %s), and each of %d altered "
                  "copies fails one (altered copies that PASS or could not be made: %s%s)"
                  % (sd.get("unchanged"), len(sd_mutants), "; ".join("%s -> %s" % (n_, sd.get(n_)) for n_ in passed_sd) or "none",
                     "; the selftest could not be asked: " + sd["error"] if "error" in sd else ""))
        sec_p = os.path.join(BENCH, "SECURITY.md")
        if os.path.exists(sec_p):
            sec_flat = re.sub(r"\s+", " ", open(sec_p, encoding="utf-8").read())
            check("a graded program can end any process of the account" in sec_flat and "grade it with `--jobs 1` and nothing else grading beside it" in sec_flat
                  and "It can end any process of the account" in flat and "can write into the working and temp directories of every execution" in flat,
                  "2.9 and SECURITY.md say the same about what the restricted token does not stop: a graded program can end any "
                  "process of the account and write into the working directories of other executions; --jobs 1 is the way around it")

    # section 8: four facts about the Benchmark v2.0 task sets. The first two are stated of the GENERATORS, for every seed.
    # (Fourth external review, 3.1: until 2026-12-08 the document and this check held a list of nine coding prompts "that do
    # not depend on the seed" and a token range "58,900 to 59,900"; both had been read off one pair of sets, and the next
    # live seed made them false.) What is compared with the live sets here holds for EVERY live seed by construction, so a
    # season rotation leaves these checks as they are: no task of a live set has the prompt of its public instance; the
    # constants that would exempt a task family are empty in the five generators; a large long-context prompt lies in the
    # corridor its generator enforces. What the document quotes as MEASURED on fixed seeds is held against the PUBLIC set
    # only - it is one of the measured sets and does not change with a rotation - and never against the live one.
    def _tests_of(suite, name):
        with open(os.path.join(v2, suite, name), encoding="utf-8") as fh:
            blob = json.load(fh)
        return blob["tests"] if isinstance(blob, dict) else blob
    v2_suites = ("coding", "reasoning", "text", "longctx_code", "agentic")
    exempt_names = {"coding": ("SAME_PROMPT_EXCEPTIONS", "SAME_ANSWER_EXCEPTIONS"), "reasoning": ("SAME_PROMPT_AS_PUBLIC_ALLOWED",),
                    "text": ("SAME_PROMPT_AS_PUBLIC_ALLOWED",), "longctx_code": ("SAME_AS_PUBLIC_ALLOWED",),
                    "agentic": ("PROMPT_MAY_EQUAL_PUBLIC",)}
    try:
        v2_sets = {s: (_tests_of(s, "tests.json"), _tests_of(s, "tests_public.json")) for s in v2_suites}
        v2_gens = {s: open(os.path.join(v2, s, "gen.py"), encoding="utf-8").read() for s in v2_suites}
        lc_src = open(os.path.join(v2, "longctx_code", "lc_tasks.py"), encoding="utf-8").read()
        c_live, a_live = v2_sets["coding"][0], v2_sets["agentic"][0]
        l_live, l_pub = v2_sets["longctx_code"]
    except (OSError, ValueError, KeyError) as e:
        c_live = None
        print("  SKIP  the instance sets or the generators of the v2.0 suites are not next to this script (%s) - the facts of section 8 "
              "were not compared with them" % e)
    if c_live is not None:
        import ast as _ast

        def _constant(source, name):
            """The value a module assigns to `name` at its top level (a literal), "?" when it is no literal, None when
            the module does not assign it. Read from the source: the five gen.py share their module name."""
            for node in _ast.parse(source).body:
                if isinstance(node, _ast.Assign) and any(isinstance(t_, _ast.Name) and t_.id == name for t_ in node.targets):
                    try:
                        return _ast.literal_eval(node.value)
                    except ValueError:
                        return "?"
            return None
        same, ids_differ = {}, []
        for s in v2_suites:
            live_, pub_ = v2_sets[s]
            pub_prompt = {t["id"]: t.get("prompt") for t in pub_}
            if sorted(t["id"] for t in live_) != sorted(pub_prompt):
                ids_differ.append(s)
            same[s] = sorted(t["id"].split("_")[0] for t in live_ if pub_prompt.get(t["id"]) == t.get("prompt"))
        exempt = {"%s: gen.%s" % (s, c): _constant(v2_gens[s], c) for s in v2_suites for c in exempt_names[s]}
        # A family a generator's constant NAMES is exempt on purpose: its generator builds it only with that entry, the
        # selftest of its suite requires the reason in the suite's README, and selftest_aggregate_v2.py requires its name
        # in bench/v2/README.md. Until the final check of 2026-12-09 this check - part of the publication gate - asked
        # for empty constants and for the sentence "No task family is exempt ...", so that a family listed by the rules
        # kept the gate red and no truthful sentence in the document could turn it green. Now a family that the PROMPT
        # constant of its suite names (the first constant of exempt_names) is left out of the comparison of the two
        # sets, and the document says one of two things: that no family is exempt - exactly while all constants are
        # empty -, or, in the same item of section 8, the name of every listed family.
        unread = sorted(k for k, v in exempt.items() if not isinstance(v, (tuple, list)))
        listed = sorted((k, str(x)) for k, v in exempt.items() if isinstance(v, (tuple, list)) for x in v)
        prompt_listed = {s: set(str(x).split("_")[0] for x in (exempt["%s: gen.%s" % (s, exempt_names[s][0])] or ())
                                if isinstance(exempt["%s: gen.%s" % (s, exempt_names[s][0])], (tuple, list)))
                         for s in v2_suites}
        repeated = {s: [i for i in same[s] if i not in prompt_listed[s]] for s in v2_suites}
        said_guarantee = ["*No task of a live set has the prompt it has in the public set.*",
                          "each of the five generators draws a task again until its prompt is not, word for word, the prompt of the "
                          "public instance, and stops when it cannot",
                          "every task of every suite shows at least 19 different prompt texts",
                          "a set is kept apart from the public set only, not from the set of another season"]
        none_exempt = "No task family is exempt: the constants that would name one are empty in all five generators"
        i8 = flat.find("*No task of a live set has the prompt it has in the public set.*")
        j8 = flat.find("*Long-context code: the size is an estimate.*", i8)
        item8 = flat[i8:j8] if 0 <= i8 < j8 else ""
        unnamed = sorted(x for _, x in listed if ("`%s`" % x.split("_")[0]) not in item8 and ("`%s`" % x) not in item8)
        gone = [w for w in ("nine of the thirty prompts do not depend on the seed", "For 21 tasks the prompt itself changes with the seed",
                            "over the two sets on file") if w in flat]
        check(len(c_live) == 30 and not ids_differ and not any(repeated.values()) and not unread
              and ((none_exempt in flat) == (not listed)) and not unnamed
              and not [w for w in said_guarantee if w not in flat] and not gone,
              "section 8, the seed: no task of a live set has the prompt it has in the public set - in none of the five suites, a "
              "family that the constant of its generator names apart (same text: %s) -, and the document says that no task family is "
              "exempt exactly while the constants of the five generators are empty, and otherwise names every family one of them "
              "holds, in that item of section 8 (the generators have: %s%s%s)%s%s"
              % (", ".join("%s %s" % (names[s], "/".join(repeated[s])) for s in v2_suites if repeated[s]) or "none",
                 ", ".join("%s holds %s" % kv for kv in listed) or "all empty",
                 "; not a tuple its source assigns: %s" % unread if unread else "",
                 "; listed and not named in the document: %s" % unnamed if unnamed else "",
                 "; sentences missing in the document: %s" % [w for w in said_guarantee if w not in flat] if [w for w in said_guarantee if w not in flat] else "",
                 "; sentences read off one season are back: %s" % gone if gone else ""))
        l_sets = [l_live, l_pub]
        large = [t for tt in l_sets for t in tt if t["id"].endswith("_l")]          # lc4_trace_l ...: the large tier
        small = [t for tt in l_sets for t in tt if t["id"].endswith("_s")]
        pes = lambda t: int(t["prompt_tokens_estimated"]["pessimistic"])
        by36 = lambda t: int(t["prompt_tokens_estimated"]["chars_div_3_6"])
        budgets = sorted({int(t["budget_tokens"]) for tt in l_sets for t in tt})
        ctxs = sorted({int(t["num_ctx"]) for tt in l_sets for t in tt})
        # the corridor of a large prompt, from the constants of the generator: at most the cap, and at least the share
        # of it below which lc_tasks.Layout stops the build
        m_cap = re.search(r"(?m)^MAX_PROMPT_TOKENS = (\d+)\b", v2_gens["longctx_code"])
        m_over = re.search(r"(?m)^CHAT_OVERHEAD = (\d+)\b", v2_gens["longctx_code"])
        m_fill = re.search(r"(?m)^SHRUNK_FILL_MIN = (0?\.\d+)\b", lc_src)
        stops = "raise SystemExit" in lc_src and "SHRUNK_FILL_MIN * spec[\"room\"]" in lc_src
        if m_cap and m_over and m_fill and budgets == [16000] and ctxs == [81920]:
            room = min(int(m_cap.group(1)), ctxs[0] - budgets[0] - int(m_over.group(1)))
            corridor = (int(float(m_fill.group(1)) * room), room)
        else:
            corridor = None
        pub_large = [t for t in l_pub if t["id"].endswith("_l")]
        pub_small = [t for t in l_pub if t["id"].endswith("_s")]
        pub_ratio = sum(pes(t) for t in pub_large) / float(sum(pes(t) for t in pub_small) or 1)
        lc_readme_p = os.path.join(v2, "longctx_code", "README.md")
        lc_readme = re.sub(r"\s+", " ", open(lc_readme_p, encoding="utf-8").read()) if os.path.exists(lc_readme_p) else ""
        if not check(len(large) == 6 and len(small) == 6 and corridor == (55200, 60000) and stops
                     and all(corridor[0] <= pes(t) <= corridor[1] for t in large)
                     and "a large prompt has between 55,200 and 60,000 tokens for every seed" in flat
                     and "stops if it then fills less than 92% of that" in flat and abs(float(m_fill.group(1)) - 0.92) < 1e-9
                     # the measurement of 2026-12-08 over the public set and 24 fixed seeds: the public set lies inside it
                     and "the large prompts came to 58,424 to 60,000 tokens (48,332 to 50,011 by characters / 3.6), 1.62 to 1.66 times the "
                         "small tier of the same set" in flat
                     and all(58424 <= pes(t) <= 60000 and 48332 <= by36(t) <= 50011 for t in pub_large) and 1.615 <= pub_ratio < 1.665
                     # ... and they are the ranges the README of the suite gives for those 25 sets
                     and "| 48,332 to 50,011 | 58,424 to 60,000 |" in lc_readme and "is 1.62 to 1.66 times its small tier" in lc_readme
                     and "28,950 to 30,450" in lc_readme and "55,200 to 60,000" in lc_readme
                     and not any(t["prompt_tokens_estimated"].get("measured") for tt in l_sets for t in tt)
                     and "The answer budget is 16,000 tokens (32,000 until 2026-12-06) in a context of 81,920" in flat
                     and "No tokenizer of a benchmarked model has counted them" in flat,
                     "section 8, long-context code: budget 16,000 in a context of 81,920; a large prompt has 55,200 to 60,000 tokens by "
                     "the pessimistic estimate for every seed - the corridor the generator enforces (its constants give %s), and the six "
                     "large prompts on file lie inside it; the public set lies inside the ranges the document quotes as measured on "
                     "2026-12-08; none is measured by a tokenizer" % (corridor,)):
            print("   large tier, pessimistic: public %s, the live set %s the corridor; public by chars / 3.6: %s; public large / small: "
                  "%.3f; budgets %s; contexts %s"
                  % (sorted(pes(t) for t in pub_large),
                     "inside" if corridor and all(corridor[0] <= pes(t) <= corridor[1] for t in l_live if t["id"].endswith("_l")) else "OUTSIDE",
                     sorted(by36(t) for t in pub_large), pub_ratio, budgets, ctxs))
        p = subprocess.run([PY, "-B", "-c", "import sys, json; sys.path.insert(0, sys.argv[1]); import harness; "
                            "print(json.dumps([harness.DEFAULT_MAX_TOOL_CALLS, list(harness.ISOLATION_MODES), harness.HARNESS_VERSION, "
                            "list(harness.DOCKER_LIMITS)]))", h_dir],
                           capture_output=True, text=True)
        try:
            h_calls, h_modes, h_version, h_limits = json.loads(p.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            h_calls, h_modes, h_version, h_limits = None, [], "?", []
        h_flags = " ".join(str(x) for x in h_limits)
        # the harness is started WITHOUT an isolation mode, as its README says a reader may: it has to end before it
        # sends a request or writes a file (the address is a closed port, the output folder must stay empty)
        gate_dir = tempfile.mkdtemp(prefix="selftest_gate_")
        try:
            p_gate = subprocess.run([PY, "-B", os.path.join(h_dir, "harness.py"), "--base-url", "http://127.0.0.1:9/v1", "--model", "probe",
                                     "--out", os.path.join(gate_dir, "x.jsonl")],
                                    capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=gate_dir)
            gate_wrote = sorted(os.listdir(gate_dir))
        finally:
            shutil.rmtree(gate_dir, ignore_errors=True)
        check(h_calls == 20 and sorted({t.get("max_tool_calls") for t in a_live}, key=str) == [20] and "*Agentic: 20 tool calls per run* (10 until 2026-12-06)" in doc
              and h_modes == ["docker", "none"] and p_gate.returncode == 2 and "--isolation" in (p_gate.stdout + p_gate.stderr) and not gate_wrote
              and "*Agentic: no run without an isolation mode.*" in doc and "`--isolation docker`, in a container without network" in flat
              and "`--isolation none` together with a written acceptance that is stored in every row" in flat
              and "the owner decided on 2026-12-07 that the suite runs there in a container only" in flat
              and "Nothing in the harness enforces that decision" in flat and "has not started a real container yet" not in flat
              and "By 2026-12-08 the container mode had been exercised against a stand-in for the docker program only" in flat
              and "The agentic rows of the pilot of 2026-12-09 were made in containers on the GPU machine" in flat,
              "section 8, agentic: 20 tool calls per run (harness %s and every task of the live set), and a harness that ends with exit code 2 "
              "before anything is sent when no isolation mode is given (asked: exit code %s); the owner's decision of 2026-12-07 for the GPU "
              "machine is stated as a decision, with the remark that nothing in the harness enforces it" % (h_version, p_gate.returncode))
        # ... and what the container is, in the document's words, against the flags the harness starts every container with
        # (fourth external review, 3.7.3; the harness got three of them on 2026-12-08)
        said_flags = {"without network": "--network none", "without Linux capabilities": "--cap-drop ALL",
                      "unable to gain privileges": "--security-opt no-new-privileges", "with a read-only root file system": "--read-only",
                      "a `/tmp` of 256 MB": "--tmpfs /tmp:size=256m"}
        check("`--isolation docker`, in a container without network, without Linux capabilities, unable to gain privileges, with a "
              "read-only root file system and a `/tmp` of 256 MB, or `--isolation none`" in flat
              and all(flag in h_flags for flag in said_flags.values()),
              "section 8, agentic: the container the document describes is the one the harness starts (DOCKER_LIMITS: %s; not "
              "found there: %s)" % (h_flags or "not read", ", ".join(w for w, f_ in said_flags.items() if f_ not in h_flags) or "nothing"))
        # Until R3 (2026-12-10) this pinned "No model has been run on any of the five suites"; the pilot of 2026-12-09 and the
        # main run made that false while their rows were kept out of this directory. The document now states the runs.
        # The number of rows it states is held against the pilot's folder where that folder is (the workstation; it is
        # not in the repository): the non-empty lines of its five suite files.
        _pilot_dir = os.path.join(BENCH, "_pilot_20261209")
        _pilot_rows = None
        if os.path.isdir(_pilot_dir):
            _pilot_rows = 0
            for _s in ("coding", "reasoning", "text", "longctx_code", "agentic"):
                try:
                    with open(os.path.join(_pilot_dir, "results_v2_%s.jsonl" % _s), encoding="utf-8") as _fh:
                        _pilot_rows += sum(1 for _ln in _fh if _ln.strip())
                except OSError:
                    _pilot_rows = -1
                    break
        check("No model has been run on any of the five suites" not in flat and "No model has been run on them" not in flat
              and "A pilot ran on 2026-12-09: three models, the five suites, 347 result rows" in flat
              and "The pilot of 2026-12-09 measured them on three models only" in flat
              and _pilot_rows in (None, 347),
              "section 8: the document no longer says that no model has been run on a v2.0 suite, and it states the pilot of "
              "2026-12-09 with its 347 rows (the pilot's five suite files: %s; results_v2_* files with a row in this directory: %d)"
              % ("not here" if _pilot_rows is None else ("a file is missing" if _pilot_rows < 0 else "%d rows" % _pilot_rows),
                 len(v2_result_files(BENCH))))
        # ... and the third rule section 8 states: a damaged row (decision 3 of the coordinator). Each of the five
        # checkers is asked, in a process of its own, about a row of its PUBLIC set whose token count is not a whole
        # number; scoring.py is asked about the same row; the corpus is counted.
        probe7 = r'''
import io, json, os, sys
sys.dont_write_bytecode = True
d = os.path.join(sys.argv[1], sys.argv[2])
sys.path.insert(0, d)
out = {}
try:
    import checker
    blob = json.load(io.open(os.path.join(d, "tests_public.json"), encoding="utf-8"))
    tests = blob["tests"] if isinstance(blob, dict) else blob
    t = tests[0]
    b = int(t.get("budget_tokens") or 32000)
    meta = {"num_predict": b, "max_tokens": b, "tests_seed": blob.get("seed") if isinstance(blob, dict) else None}
    row = {"model": "probe", "test_id": t["id"], "ok_http": True, "response": "x = 1", "done_reason": "stop", "meta": meta}
    if sys.argv[2] == "agentic":
        meta.update({"ended_by": "final_answer", "tool_calls": 3, "hidden": {"ok": True, "reason": "all hidden tests pass"}})
    for name, r in (("comma", dict(row, eval_count="48,000")), ("fraction", dict(row, eval_count=50.5)),
                    ("budget", dict(row, eval_count=50, meta=dict(meta, num_predict="48,000", max_tokens="48,000"))),
                    ("no limit", dict(row, eval_count=50, meta=dict(meta, num_predict=-1, max_tokens=-1))),
                    ("zero", dict(row, eval_count=b, meta=dict(meta, num_predict=0, max_tokens=0)))):
        ok, why = (checker.grade_one(t, "x = 1", row=r, replay=False) if sys.argv[2] == "agentic" else checker.grade_one(t, "x = 1", row=r))[:2]
        out[name] = [bool(ok), str(why)[:120]]
except Exception as e:
    out = {"error": "%s: %s" % (type(e).__name__, e)}
print(json.dumps(out))
'''
        dmg = {}
        for s in names:
            p = subprocess.run([PY, "-B", "-c", probe7, v2, s], capture_output=True, text=True,
                               env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1"))
            try:
                dmg[s] = json.loads(p.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                dmg[s] = {"error": "exit code %s: %s" % (p.returncode, (p.stderr or p.stdout).strip()[-200:])}
        by_name = {s: "error" not in g and all(k in g and g[k][0] is False and g[k][1].startswith("damaged row") for k in ("comma", "fraction", "budget"))
                      and all(k in g and g[k][0] is False and g[k][1].startswith("damaged row") and "is not a positive budget" in g[k][1]
                              for k in ("no limit", "zero"))
                   for s, g in dmg.items()}

        def _whole(x):                      # a token COUNT that reads as a whole number (the reading of the v2.0 checkers)
            if x is None or isinstance(x, bool):
                return x is None
            if isinstance(x, int):
                return abs(x) < 10 ** 12
            if isinstance(x, float):
                return x == x and abs(x) < 10 ** 12 and x == int(x)
            return isinstance(x, str) and re.fullmatch(r"\s*[-+]?[0-9]{1,12}\s*", x, re.ASCII) is not None
        # The corpus, row by row: a damaged count or a recorded budget that is no budget (scoring.as_budget), and where
        # each row's budget comes from - what it records, its context size (a retry row), its tier, or nowhere.
        n_all = n_damaged = n_not_int = 0
        how = {"recorded": 0, "context": 0, "tier": 0, "none": 0}
        for f in dict.fromkeys(corpus):
            for ln in open(os.path.join(BENCH, f), encoding="utf-8-sig"):
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if not isinstance(r, dict):
                    continue
                n_all += 1
                m_ = r.get("meta") if isinstance(r.get("meta"), dict) else {}
                named = [m_.get(k) for k in scoring.BUDGET_KEYS if m_.get(k) is not None]
                n_damaged += not (_whole(r.get("eval_count")) and all(scoring.as_budget(v) is not None for v in named))
                n_not_int += any(isinstance(v, bool) or not isinstance(v, int) for v in named)
                b_ = scoring.budget(dict(r, meta=m_))
                ctx_ = scoring.as_budget(r.get("num_ctx")) if scoring.is_retry(dict(r, meta=m_)) else None
                how["recorded" if named else "context" if (ctx_ is not None and b_ == ctx_ - 4096) else "tier" if b_ is not None else "none"] += 1
        # What scoring.py does with such a row. The recorded budget: since v4.1 the rule of the v2.0 checkers (no budget, no
        # cap, no stand-in), and the aggregation refuses the row. The token count: three different things, as before (review
        # of the integration pass, 2026-12-07: the document said "skips such a count and reads the row as finished", which
        # holds for a count that is TEXT only).
        sk = lambda count, budget=16000, **more: scoring.stop_kind(dict({"tier": "text", "ok_http": True, "response": "x", "eval_count": count,
                                                                         "meta": {"num_predict": budget}}, **more))
        bd = lambda budget: scoring.budget({"tier": "text", "meta": {"num_predict": budget}})
        no_budget = (-1, 0, "-1", -1.0, 10 ** 12, 10 ** 400, "abc", "48,000", "64k", 16000.5)

        def old_cut(count, budget):         # the reading until 2026-12-08, restated: was a text row of `count` tokens "cut at the cap"?
            if budget:
                try:
                    return count >= int(budget)
                except (TypeError, ValueError):
                    pass
            return count >= 16000           # the default of the text tier stood in
        _bd_dir = tempfile.mkdtemp(prefix="selftest_budget_")
        try:
            write_jsonl(os.path.join(_bd_dir, "results_text.jsonl"),
                        [row("alpha", "x1", "PASS", tier="text", budget=16000), row("odd", "x1", "PASS", tier="text", ev=50, budget=-1)])
            try:
                MT.load_rows(["results_text.jsonl"], _bd_dir)
                refusal = "read"
            except MT.StudyDataError as e:
                refusal = str(e)
        finally:
            shutil.rmtree(_bd_dir, ignore_errors=True)
        sc = {"a count that is text is skipped: the row reads as finished": sk("48,000") is None,
              "... unless the engine's stop reason says 'length'": sk("48,000", done_reason="length") == "length",
              "a fractional count is cut to its whole part: 16000.5 of 16,000 is 'cap'": sk(16000.5) == "cap",
              "... and 50.5 is a finished row": sk(50.5) is None,
              "a recorded budget that is no positive whole number below 10**12 names no budget (-1, 0, '-1', -1.0, 10**12, 10**400, 'abc', "
              "'48,000', '64k', 16000.5)": all(bd(b) is None for b in no_budget),
              "... the token count is compared with nothing as a cap: 50, 16,000 and 30,000 tokens under such a record are finished rows":
                  all(sk(c, b) is None for b in no_budget for c in (50, 16000, 30000)),
              "... no default stands in: the text tier's 16,000 applies to a row that records nothing, not to one that records '48,000'":
                  bd(None) == 16000 and sk(30000, None) == "cap" and sk(30000, "48,000") is None,
              "... the same count under a readable budget of 48,000 is a finished row, and 48,000 tokens are 'cap'": sk(30000, 48000) is None and sk(48000, 48000) == "cap",
              "... a row of 0 tokens under -1 is an aborted row, or a finished one when the engine says 'stop' - not 'cap'":
                  sk(0, -1) == "aborted" and sk(0, -1, done_reason="stop") is None,
              "the aggregation refuses such a row by name (a text file here: the three suites are read by one function)":
                  all(x in refusal for x in ("results_text.jsonl line 2", "'odd'", "meta.num_predict = -1", "not a positive whole number below 10**12")),
              "(until then, restated: 30,000 tokens under '48,000' were cut at 16,000; 0 was passed over; under -1 every row was cut, one of 0 tokens too)":
                  old_cut(30000, "48,000") and old_cut(16000, 0) and not old_cut(50, 0) and old_cut(50, -1) and old_cut(0, -1),
              "the four diagnostic command lines read a results file as it stands: none of them calls load_rows":
                  all("load_rows(" not in open(os.path.join(BENCH, f_), encoding="utf-8").read()
                      for f_ in ("quick_grade.py", "grader.py", "grader_text.py", "grader_reason.py"))}
        said8 = ["or whose recorded budget is there and is not a positive whole number (\"64k\"; -1, an engine's \"no limit\"; 0)",
                 "its verdict is a fail that names it (\"damaged row\")",
                 "the value is never compared with the token count as a cap, and the budget of the test does not stand in for it",
                 "*The recorded budget* is read by the same rule since protocol `v4.1` (2.6, 3.5): for such a row `scoring.py` names no budget, "
                 "compares the token count with nothing as a cap and lets no default stand in, and the aggregation refuses the row by name "
                 "(section 5), so it never reaches a verdict",
                 # 3.5: how such a value was read before (old_cut above restates it)
                 "Taken for the budget, so that every such row read as cut at the cap, one of 0 tokens too (0 >= -1)",
                 "Passed over; the budget of the row's tier stood in for it (30,000 tokens under the budget \"48,000\" of a text row read "
                 "as cut at 16,000)",
                 "*The token count* is not held to it: `scoring.py` has no notion of a damaged count and reads the row all the same",
                 "A count it cannot convert is skipped, and the row then reads as finished unless the engine's stop reason says \"length\"",
                 "a fractional count is cut to its whole part (16000.5 under a budget of 16,000 is a row cut at the cap, 50.5 a finished one)",
                 # 2.6, section 1 and section 5: the rule where the reading of rows is described
                 "A budget is a positive whole number below 10^12, written as an integer, as a number without a fraction or as digits in a text",
                 "For such a row `scoring.budget` names no budget",
                 "The value is never compared with the token count as a cap, and nothing stands in for it: not another of the three fields, "
                 "not the budget of the row's tier",
                 "so the aggregation refuses it by name, in every corpus file and for every model (section 5), and it reaches no verdict",
                 "A budget is a positive whole number. A row that records anything else as its budget was not generated under a budget of "
                 "the tables and is refused by the aggregation (2.6, section 5)",
                 "a row whose recorded token budget is not a budget (2.6): `meta.num_predict`, `meta.n_predict` or `meta.max_tokens` is there "
                 "and is not a positive whole number below 10^12",
                 "a model registered in `run_conditions` is not exempt",
                 "These four read a results file as it stands, without the refusals of the aggregation listed above: a row the aggregation "
                 "would refuse is graded there, and one whose recorded budget is not a budget is graded as a row without a budget, never as "
                 "one cut at the cap (2.6)"]
        unsaid8 = [s_ for s_ in said8 if s_ not in flat]
        fmt_ = "{:,}".format
        counted = {"Of the %s corpus rows %s record one, each as a positive integer" % (fmt_(n_all), fmt_(how["recorded"])): n_not_int == 0,
                   "for the %s retry rows that record only their context size" % fmt_(how["context"]): True,
                   "for %s rows written before the runners recorded it" % fmt_(how["tier"]): True,
                   "The other %s rows have no budget that can be named" % fmt_(how["none"]): True,
                   "A row that records no budget at all passes: %s corpus rows are of that kind (2.6)" % fmt_(n_all - how["recorded"]): True,
                   "No row of the corpus records such a value (0 of %s)" % fmt_(n_all): n_damaged == 0,
                   "No row of the published corpus is of either kind (0 of %s)" % fmt_(n_all): n_damaged == 0}
        miscounted = [s_ for s_, ok_ in counted.items() if not (ok_ and s_ in flat)] if corpus else []
        check(all(by_name.values()) and len(by_name) == 5 and all(sc.values()) and not unsaid8 and not miscounted
              and "**A damaged row is an error, not an answer.**" in doc and "`scoring.py` skips such a count and reads the row as finished" not in flat
              and "one of -1 is taken for the budget" not in flat and "Until then a recorded budget" not in flat
              and any(v_ == "v4.1" and "no stored verdict moved" in w_ for v_, _, w_ in scoring.PROTOCOL_HISTORY),
              "section 8, 2.6 and section 5: a row whose token count is not a whole number, or whose recorded budget is not a positive whole "
              "number (-1, 0), is failed by name ('damaged row') by each of the five v2.0 checkers (%s); for the recorded budget scoring.py "
              "follows the same rule since v4.1 - no budget, no cap, no stand-in - and the aggregation refuses the row, while a damaged token "
              "count is still read in three different ways, each as the document says (not so: %s%s); the corpus holds %d such row(s) of %d "
              "and its rows get their budget as 2.6 counts them - %d recorded, %d from the context size, %d from the tier, %d without one%s"
              % (", ".join("%s: %s" % (names[s], "yes" if by_name[s] else "NO - " + str(dmg[s])[:160]) for s in names),
                 ", ".join(k for k, ok_ in sc.items() if not ok_) or "none", ("; sentences missing in the document: %s" % unsaid8) if unsaid8 else "",
                 n_damaged, n_all, how["recorded"], how["context"], how["tier"], how["none"],
                 ("; counts the document does not state: %s" % miscounted) if miscounted else ""))

    # section 5 / 4.5: the two commands that regenerate the summary are given in one order wherever a command block lists them
    code_lines = [ln.strip() for ln in doc.split("\n") if ln.startswith("    ") and ln.strip().startswith(("python", "powershell"))]
    upd = [i for i, ln in enumerate(code_lines) if re.match(r"python -B summary_table\.py --update-doc(\s|$)", ln)]
    st_src = open(os.path.join(BENCH, "summary_table.py"), encoding="utf-8").read()
    check(len(upd) == 2 and all(i > 0 and re.match(r"python -B master_table\.py(\s|$)", code_lines[i - 1]) for i in upd)
          and '"--update-doc"' in st_src and '"--update-history"' in st_src
          and not any(re.match(r"python -B build_combined\.py(\s|$)", ln) for ln in code_lines)
          and "The first two lines are the two commands of section 4.5, in the order that section fixes" in flat,
          "sections 4.5 and 5: the summary of 4.5 is regenerated by two commands in one fixed order - python -B master_table.py, then "
          "python -B summary_table.py --update-doc - and every command block that lists them has that order (%d blocks; no block "
          "starts a bare build_combined.py, which would overwrite the built page: the page is built by publish.ps1)" % len(upd))

    # ---- R: the runner scripts in the benchmark directory (second list, suggestion 2, second bullet)
    print("R  the runner scripts in this directory are the files listed in _staging_runners_v2\\SHA256SUMS.txt")
    staging = os.path.join(BENCH, "_staging_runners_v2")
    sums = os.path.join(staging, "SHA256SUMS.txt")
    try:
        import selftest_runner_deploy as RD
    except ImportError:
        RD = None
    if RD is None or not os.path.isfile(sums):
        check("_staging_runners_v2" not in doc,
              "METHODOLOGY 2.13 says the v2 runner set is staged in _staging_runners_v2 with SHA256SUMS.txt and compared by "
              "selftest_runner_deploy.py - but %s is not here" % ("selftest_runner_deploy.py" if RD is None else sums))
    else:
        class _Sink(object):
            def write(self, _):
                pass
        try:
            listed = [rel for rel, _ in RD.read_sums(sums)]
        except (ValueError, OSError):
            listed = []                              # RD.check() below reports what is wrong with the list
        problems = RD.check(BENCH, None, _Sink(), sums)
        if not check(not problems and "bench_v2.ps1" in listed and len(listed) >= 10
                     and "a copy of every file of the set is in the benchmark directory" in flat and "selftest_runner_deploy.py" in doc,
                     "every file of the list is in the benchmark directory with the listed SHA-256 (%d files, bench_v2.ps1 among them), "
                     "as METHODOLOGY 2.13 says of this workstation" % len(listed)):
            for x in problems[:25]:
                print("   " + x)
        stale = RD.check(BENCH, staging, _Sink())
        ahead = [x for x in stale if x not in problems]
        if ahead:
            print("  NOTE  %d file(s) in _staging_runners_v2 differ from its own SHA256SUMS.txt or are not listed: the staged set was edited "
                  "after the list was written. That is not this check (the copies above are compared with the LIST);  "
                  "python -B selftest_runner_deploy.py  is the full check and fails until the list and the copies are renewed." % len(ahead))


# ============================================================================== G I (page, legacy pdf)

def pdf_text(path):
    """All text of a PDF, or None when PyMuPDF is not installed (the PDF checks are then skipped
    with a visible note: reportlab can write PDFs but not read them back)."""
    try:
        import fitz
    except ImportError:
        return None
    with fitz.open(path) as doc:
        return "\n".join(page.get_text() for page in doc)


def mdata_of(html):
    m = re.search(r'<script id="mdata" type="application/json">(.*?)</script>', html, re.S)
    return json.loads(m.group(1).replace("<\\/", "</"))


def test_page(root, data, code, out, meta):
    print("G  build_combined.py on the fixture")
    bc = os.path.join(BENCH, "build_combined.py")
    args = [bc, "--data-dir", data, "--code-dir", code, "--out-dir", out, "--cells", os.path.join(out, MT.CELLS_NAME), "--no-pdf"]
    page = os.path.join(out, "benchmark_combined.html")
    published = ("benchmark_combined.html", "benchmark_combined_report.pdf", "benchmark_report.pdf", MT.MATRIX_NAME, MT.CELLS_NAME)
    stamp = lambda: {f: os.stat(os.path.join(BENCH, f)).st_mtime_ns for f in published if os.path.exists(os.path.join(BENCH, f))}
    before = stamp()
    published_changed = lambda: stamp() != before

    # edit the grader AFTER the cells were written: the coding cells no longer describe this grader
    with open(os.path.join(code, "grader.py"), "a", encoding="utf-8") as fh:
        fh.write("# edited after master_table.py ran" + chr(10))
    p = run(args)
    check(p.returncode == 1 and "STALE" in p.stderr and "grader.py" in p.stderr and not os.path.exists(page),
          "stale master_cells.json (grader changed) stops the build with a clear message")
    check("every row is graded again" in p.stderr and "so it is quick" not in p.stderr,
          "... which does not promise a quick re-run: a changed grader empties the verdict cache")
    with open(os.path.join(data, "results_new.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(chr(10))
    p = run(args)
    check(p.returncode == 1 and "results_new.jsonl changed" in p.stderr, "... and so does a corpus file that changed")
    p = run(args + ["--allow-stale"])
    check(p.returncode == 0 and "WARN" in p.stdout and os.path.exists(page), "--allow-stale builds anyway, with a warning")
    os.remove(page)
    mt_args = [os.path.join(BENCH, "master_table.py"), "--data-dir", data, "--code-dir", code, "--out-dir", out,
               "--no-cache", "--jobs", "2"]
    p = run(mt_args)
    check(p.returncode == 2, "(fixture regraded; the grader still crashes on one row)")
    p = run(args)
    check(p.returncode == 1 and "CRASHED" in p.stderr and "crash / " in p.stderr and not os.path.exists(page),
          "cells that record a grader crash stop the page build (a crash is not a verdict)")
    # repair the fixture: the row that crashed the grader becomes an ordinary wrong answer
    rf = os.path.join(data, "results_new.jsonl")
    lines = [ln.replace('"CRASH"', '"FAIL"') for ln in open(rf, encoding="utf-8").read().splitlines()]
    open(rf, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    p = run(mt_args)
    check(p.returncode == 0, "(fixture regraded without the crash: exit code 0)")
    # only the corpus changed: THAT re-run is quick, and the message may say so. The file is put back
    # exactly (bytes and mtime), so the cells written above stay valid for the rest of this section.
    keep, stt = open(rf, "rb").read(), os.stat(rf)
    with open(rf, "ab") as fh:
        fh.write(b"\n")
    p = run(args)
    open(rf, "wb").write(keep)
    os.utime(rf, ns=(stt.st_atime_ns, stt.st_mtime_ns))
    check(p.returncode == 1 and "results_new.jsonl changed" in p.stderr and "so it is quick" in p.stderr
          and "every row is graded again" not in p.stderr,
          "stale because the corpus changed (grader untouched): the hint says the re-run is quick, as it is")
    # a cells file from before 2026-12-06 has no stop kinds: every unfinished cell would have to be called 'cut at the token limit'
    blob = json.load(open(os.path.join(out, MT.CELLS_NAME), encoding="utf-8"))
    del blob["cells_schema"]
    for rec in blob["models"].values():
        for c in rec["cells"].values():
            c.pop("sk", None)
            c.pop("dev", None)
    oldcells = os.path.join(out, "cells_layout1.json")
    json.dump(blob, open(oldcells, "w", encoding="utf-8"))
    p = run([bc, "--data-dir", data, "--code-dir", code, "--out-dir", out, "--cells", oldcells, "--no-pdf", "--allow-stale"])
    check(p.returncode == 1 and "cell layout" in p.stderr and "Traceback" not in p.stderr and not os.path.exists(page),
          "a cells file written before the stop kinds existed is refused with a message (not a KeyError, not a page of wrong labels)")

    # 1. unregistered model: remove one registration
    broken = json.loads(json.dumps(meta))
    del broken["vram"]["zeta"]
    json.dump(broken, open(os.path.join(data, "models_meta.json"), "w", encoding="utf-8"))
    p = run(args)
    check(p.returncode == 1 and "not registered" in p.stderr and "zeta" in p.stderr and not os.path.exists(page),
          "unregistered model (no VRAM entry) FAILS the build and is named")
    # 1b. registered with a VRAM that is not a positive number
    broken = json.loads(json.dumps(meta))
    broken["vram"]["zeta"] = 0
    json.dump(broken, open(os.path.join(data, "models_meta.json"), "w", encoding="utf-8"))
    p = run(args)
    check(p.returncode == 1 and "not registered" in p.stderr and "zeta" in p.stderr and not os.path.exists(page),
          "VRAM = 0 counts as unregistered (it is what let a 33B model through the 6 GB filter)")
    # 2. key collision
    broken = json.loads(json.dumps(meta))
    broken["canon"]["zeta"] = "eta"
    json.dump(broken, open(os.path.join(data, "models_meta.json"), "w", encoding="utf-8"))
    p = run(args)
    check(p.returncode == 1 and "collision" in p.stderr and not os.path.exists(page), "canonical key collision FAILS the build")
    # 3. the good build
    json.dump(meta, open(os.path.join(data, "models_meta.json"), "w", encoding="utf-8"))
    p = run(args)
    if not check(p.returncode == 0 and os.path.exists(page), "registered fixture builds"):
        print(p.stdout[-2000:], p.stderr[-4000:])
        return None
    html = open(page, encoding="utf-8").read()
    MD = mdata_of(html)
    check(not published_changed(), "... into --out-dir: the published page and PDF in the benchmark directory are untouched")
    # any __NAME__ the template may hold (a fixed list missed the placeholders added later) and any @@string@@
    left_ph = sorted(set(re.findall(r"__[A-Z][A-Z0-9_]*__", html)))
    check(("Протокол подсчёта %s " % scoring.PROTOCOL_VERSION) in html and not left_ph and "@@" not in html,
          "the page footer states the protocol version; no template placeholder is left in the page%s"
          % (" (left: %s)" % ", ".join(left_ph[:5]) if left_ph else ""))
    # how many generations a cell is, and under which sampler setting: said from the data (see also section K)
    check("Каждая ячейка — единственная генерация." in html and "отправлял температуру 0.2" in html and "Исключение" not in html
          and "по нескольку раз" not in html,
          "the page says 'one generation per cell, temperature 0.2 sent by the runner' when that is what the corpus holds")
    check("больше ничего о семплинге" not in html and "Моделям на Ollama — только её" in html
          and "Моделям на llama.cpp раннер задавал ещё top-p 0.9 и top-k 40" in html and "не одна и та же" in html,
          "... and says what was sent per engine: temperature 0.2 alone on Ollama, top-p 0.9 and top-k 40 as well on llama.cpp - "
          "not one identical sampler (old: 'temperature 0.2 and nothing else' with the llama.cpp part in brackets)")
    check("95% ДИ для I</th>" in html and "Ячейки · 95% ДИ" not in html and "интервал для самой оценки I" in html
          and "32+10+10 = 52" not in html and "MOVER" in html,
          "the integral table's interval column is headed '95% ДИ для I' and described as an interval for I itself "
          "(old: 'cells passed and the Wilson interval of that rate', an interval for the pooled count out of 52)")
    check("каждое семейство считается один раз" in html and "остаются посчитанными по всем строкам" not in html,
          "the family switch says that places are recounted in every table (old: 'the matrices keep places among all rows')")
    # "each family counts once, by its best row" has one exception, and every text that states the rule names it: the
    # row that stands for a family whose best row a filter hides is marked «своё место» and placed as the family's only
    # row (repair after the review: the place tip, the family tip, the family line and the method said the rule bare)
    import page_strings as PS_
    en_rule = [PS_.EN_OF["tip_th_pos"], PS_.EN_OF["fam_tip"], PS_.STRINGS["k_fam"][1], " ".join(map(str, PS_.METH_EN))]
    # the method says when the mark appears, as the page script decides it: only when the stand-in's place differs from the
    # place of the family's best row (fifth review: it said every stand-in carries the mark)
    check(html.count("Особый случай — строка с пометкой «своё место»") >= 2
          and "её место посчитано так, будто в семействе она одна. Если это место отличается от места лучшей строки, у строки "
              "пометка «своё место»" in html
          and "if that place differs from the best row's, the row carries the mark “own place”" in " ".join(map(str, PS_.METH_EN))
          and '"fam_mark": "семейство: своё место"' in html and '"fam_mark": "family: own place"' in html
          and all("own place" in x for x in en_rule),
          "the rule 'each family counts once, by its best row' is stated with its exception - the row marked «своё место» / "
          "'own place' - in the place tip, the family tip, the key and the method, in Russian and in English")
    # ---- G2: where the 1к / 2к tag comes from (repair after the review: finding 2 outside METHODOLOGY.md)
    mats = re.findall(r"<h3>(?:Кодинг|Текст|Ризонинг)</h3>.*?</section>", html, re.S)
    n_rows = sum(len(re.findall(r'<tr data-v="', sec)) for sec in mats)
    n_tag = sum(len(re.findall(r'<tr data-v="[^>]*>(?:(?!</tr>).)*?<span class="dv"', sec, re.S)) for sec in mats)
    said = "В этих таблицах размещение записано у %d из %d строк" % (n_tag, n_rows)
    # counted in the markup: the i18n block of a redesigned page holds each Russian tooltip once more, as the key of its English twin
    mk = re.sub(r'(?s)<script id="i18n" type="application/json">.*?</script>', "", html)
    check("с протокола v2" not in html and len(mats) == 3 and n_tag == 3 and mk.count(said) == 3
          and mk.count("размещение записывают в строку результата новые раннеры (meta.devices); раннеры, которыми собран корпус, его не записывали") == 3,
          "the tok/s header of each matrix says who writes the GPU placement and how many rows of THIS page carry it (%d of %d) - "
          "not 'the runner records it since protocol v2' (old: that phrase, on a page whose corpus rows record none)" % (n_tag, n_rows))
    check("с протокола v2" not in open(bc, encoding="utf-8").read(),
          "build_combined.py no longer holds the phrase 'с протокола v2' (it dated a recorded field to the protocol version)")
    # the same page with no placement recorded in any cell - what the published corpus looks like
    blob = json.load(open(os.path.join(out, MT.CELLS_NAME), encoding="utf-8"))
    for rec in blob["models"].values():
        for c in rec["cells"].values():
            c["dev"] = None
    nodev = os.path.join(out, "cells_nodev.json")
    json.dump(blob, open(nodev, "w", encoding="utf-8"))
    out_nd = os.path.join(out, "nodev")
    p = run([bc, "--data-dir", data, "--code-dir", code, "--out-dir", out_nd, "--cells", nodev, "--no-pdf"])
    hnd = open(os.path.join(out_nd, "benchmark_combined.html"), encoding="utf-8").read() if p.returncode == 0 else ""
    nd_mats = "".join(re.findall(r"<h3>(?:Кодинг|Текст|Ризонинг)</h3>.*?</section>", hnd, re.S))
    mk_nd = re.sub(r'(?s)<script id="i18n" type="application/json">.*?</script>', "", hnd)
    check(hnd and '<span class="dv"' not in nd_mats and mk_nd.count("В этих таблицах строк с записанным размещением нет") == 3
          and "размещение записано у" not in hnd and "с протокола v2" not in hnd,
          "with no placement recorded in any row (the corpus as it is) the header says so: 'В этих таблицах строк с записанным размещением нет'")
    cond = json.loads(json.dumps(meta))
    cond["run_conditions"] = {"_about": "note", "eta": "температура 0.6 и бюджет 40 960 токенов.", "not-on-the-page": "x", "zeta": ""}
    cond["vram_source"] = {"_about": "how each value was derived", "alpha": "оценка: размер файла весов плюс кэш на 32k токенов"}
    json.dump(cond, open(os.path.join(data, "models_meta.json"), "w", encoding="utf-8"))
    out_c = os.path.join(out, "cond")
    p = run([bc, "--data-dir", data, "--code-dir", code, "--out-dir", out_c, "--cells", os.path.join(out, MT.CELLS_NAME), "--no-pdf"])
    json.dump(meta, open(os.path.join(data, "models_meta.json"), "w", encoding="utf-8"))
    hc = open(os.path.join(out_c, "benchmark_combined.html"), encoding="utf-8").read() if p.returncode == 0 else ""
    # (the thousands of a number in the page's text are set off by a no-break space - read here as a space)
    check("Исключение — <b>Eta</b>: температура 0.6 и бюджет 40 960 токенов. Разница" in hc.replace("\u00a0", " ")
          and "not-on-the-page" not in hc and "<b>zeta</b>" not in hc and hc
          and {k: {f: v for f, v in m.items() if f != "vs"} for k, m in mdata_of(hc).items()} == MD,
          "a row registered in models_meta.json -> run_conditions is named as the exception to that sentence, with what differed; "
          "nothing else on the page changes (old: 'every cell at temperature 0.2', also for the June run made at 0.6)")
    # A number with thousands does not break across lines (live check of 2026-12-11: «40 / 960» in the method, «20 / 000» in
    # the key): in the text of the page the space between its digit groups is a no-break space; titles keep theirs
    hc_text = re.sub(r"(?s)<script\b.*?</script>|<style>.*?</style>|<[^>]*>", "\n", hc)
    hc_i18n = json.loads(re.search(r'<script id="i18n" type="application/json">(.*?)</script>', hc, re.S).group(1).replace("<\\/", "</")) if hc else {}
    plain_k = re.findall(r"(?<![\w.,\u00a0])\d{1,3}(?: \d{3})+(?!\w)", hc_text + "\n" + "\n".join(
        re.sub(r"<[^>]*>", "\n", v) for d in ("ru", "ui") for v in hc_i18n.get(d, {}).values()))
    check(hc and "бюджет 40\u00a0960 токенов" in hc and not plain_k
          and "e.textContent=l==='en'?t.replace(/(\\d)[ \\u00a0](?=\\d{3}(?!\\d))/g,'$1,'):t;" in hc,
          "a number with thousands keeps them on one line: in the text of the page (the method, the tokens per task) and in the "
          "texts of the language switch the space between its digit groups is a no-break space, which the English page turns "
          "into a comma in the tokens per task (%s)"
          % (("left with a plain space: " + ", ".join(plain_k[:4])) if plain_k else "none left with a plain space"))
    hcm = mdata_of(hc) if hc else {}
    check(sorted(k for k, m in hcm.items() if m.get("vs")) == ["alpha"] and not any(m.get("vs") for m in MD.values())
          and re.search(r'<tr data-v="[^"]*" data-m="alpha"[^>]*><td class="pos">[^<]*</td><th[^>]*>.*?</th><td class="num est">', hc) is not None,
          "a model registered in models_meta.json -> vram_source (its memory is an estimate) carries `vs` in the page data and '≈' "
          "before its memory in the matrices; no other model does")
    check(not re.search(r"<script[^>]+src=|<link\b|@import|fetch\(|XMLHttpRequest|\bimport\(", html),
          "the page is one self-contained file: no external script or style, no request (it is published as a static file)")
    check(MD["alpha"]["c"] == [32, 32] and MD["alpha"]["w"] == [1, 5, 5], "page data: coding = base tasks [32, 32]; WTF separate [1 of 5]")
    check(MD["beta"]["c"] == [31, 32] and MD["beta"]["r"] == [1, 2], "page data: retry-rescued cells are not counted (coding 31/32, reasoning 1/2)")
    check(MD["beta"]["w"] == [0, 2, 5] and "w" not in MD["gamma"],
          "page data: WTF = [passed, attempted, of 5]; a model that never got WTF has no WTF entry")
    check("t" not in MD["codeonly"] and "r" not in MD["codeonly"] and MD["codeonly"]["c"] == [30, 32],
          "a model that did not run a suite has NO entry for it (the old page gave it M = 0)")
    check("c" not in MD["partial"] and "t" in MD["partial"], "an incomplete suite is not exported as a score")
    check(MD["fam-base"].get("fam") == "fam" and MD["fam-deriv"].get("fam") == "fam" and "fam" not in MD["alpha"],
          "family map reaches the page")
    check(MD["fam-base"].get("fbase") == 1 and "fbase" not in MD["fam-deriv"]
          and re.search(r'data-m="fam-base" data-f="fam" data-b="1"', html) and not re.search(r'data-m="fam-deriv"[^>]*data-b', html),
          "... and so does which member is the family's base model")
    check(all("vram" in m and m["vram"] > 0 for m in MD.values()), "no model reaches the page with VRAM 0")
    sec = re.search(r"<h3>Кодинг</h3>.*?</section>", html, re.S).group(0)
    got = dict(re.findall(r'data-m="([^"]+)".*?<span class="scn">(\d+/\d+)</span>', sec, re.S))
    check(got.get("alpha") == "32/32" and got.get("beta") == "31/32" and got.get("partial") == "20/20",
          "gen_okf.py's scrape (data-m ... span.scn N/M) still finds the suite score first")
    wsc = dict(re.findall(r'data-m="([^"]+)".*?<td class="wsc">(.*?)</td>', sec, re.S))
    check(wsc.get("alpha") == "1/5" and wsc.get("beta") == "0/5 (2)" and wsc.get("gamma") == "&middot;",
          "WTF column: passed/5, the number attempted in brackets when it is not 5, a dot when never given")
    brow = re.search(r'<tr data-v="\d+" data-m="beta".*?</tr>', sec, re.S).group(0)
    check(re.search(r'class="ctr r tr tc rp" title="[^"]*дошла до лимита токенов', brow) is not None,
          "cell markers: lost + ran to the token cap + passes on retry")
    # the other two kinds of an unfinished generation: labelled as what they are, never as "the token limit"
    arow = re.search(r'<tr data-v="\d+" data-m="abort".*?</tr>', sec, re.S).group(0)
    lrow = re.search(r'<tr data-v="\d+" data-m="lengthy".*?</tr>', sec, re.S).group(0)
    check(re.search(r'class="ctr r tr ta" title="[^"]*прервана движком', arow) is not None and "лимит" not in arow,
          "an ABORTED generation (text, no token statistics) is marked 'aborted by the engine' - the words 'token limit' do not appear in its row")
    check(re.search(r'class="ctr r tr tl" title="[^"]*остановлена движком по длине', lrow) is not None and "лимит" not in lrow,
          "a generation the engine stopped for LENGTH is marked so, not as the token limit")
    # (since the live check of 2026-12-11 the tip leads with its number: «1 задача не закончилась сама (на лимите токенов)»;
    # several kinds are listed with their counts - unfin_title() is checked for every form in section R)
    check(re.search(r'<span class="unf" title="1 задача не закончилась сама \(на лимите токенов\)[^"]*">\*1</span>', brow) is not None
          and re.search(r'<span class="unf" title="1 задача не закончилась сама \(прервана движком\)[^"]*">\*1</span>', arow) is not None,
          "the *N after a score counts all unfinished tasks and its tooltip splits them by kind")
    check('<i class="f tl">' in html and '<i class="f ta">' in html and "td.ctr.tl" in html and "td.ctr.ta" in html,
          "the legend explains the dashed (length) and dotted (aborted) bars, and the page styles them differently from the solid one")
    # speed with its conditions
    row_of = lambda k: re.search(r'<tr data-v="[^"]+" data-m="%s".*?</tr>' % k, sec, re.S).group(0)
    d1, d2, dm = row_of("devone"), row_of("devtwo"), row_of("devmix")
    check(re.search(r'<td class="etk">80<span class="dv" title="[^"]*одна карта[^"]*">1к</span></td>', d1) is not None
          and re.search(r'<td class="etk">40<span class="dv" title="[^"]*2 карты[^"]*">2к</span></td>', d2) is not None,
          "tok/s carries the GPU placement where the runner recorded it: one card '1к', two cards '2к'")
    check(re.search(r'<span class="dv" title="[^"]*одна карта[^"]*80 ток/с[^"]*2 карты[^"]*40 ток/с[^"]*">1–2к</span>', dm) is not None,
          "a run measured on two placements says so (1–2к) and gives the speed of each, not only one mean")
    check('class="dv"' not in row_of("alpha") and "dv" not in MD["alpha"] and MD["devone"].get("dv", [""])[0] == "1к"
          and MD["devmix"].get("dv", [""])[0] == "1–2к",
          "a row with no recorded placement carries no tag (every corpus row so far); the integral table gets the same tags")
    pos = dict(re.findall(r'data-m="([^"]+)"[^>]*><td class="pos">([^<]*)</td>', sec))
    check(pos["devone"] == pos["devtwo"] == pos["devmix"] == pos["alpha"] and "–" in pos["alpha"],
          "80 tok/s on one card and 40 on two are the same tier: speed and placement decide no position")
    check('data-v="10.5"' in d1 and '<td class="num">10.5</td>' in d1 and MD["devone"]["vram"] == 10.5,
          "a fractional VRAM value is the same number in the matrix rows and in the page data (old: %d cut it to 10 in the rows only)")
    check(('<td class="ctr g"></td>' in d1 and not re.search(r'<td class="ctr[^"]*"[^>]*>[^<]+</td>', d1))
          or ('<td class="ctr g">–</td>' in d1 and not re.search(r'<td class="ctr g"[^>]*>0</td>', d1)),
          "a task cell holds no number: the page draws its mark (a page of the old builder: a dash, not '0' tok/s, where no speed is recorded)")
    grow = re.search(r'<tr data-v="\d+" data-m="gamma".*?</tr>', sec, re.S).group(0)
    check('class="ctr r tr' not in grow and 'class="unf"' not in grow and "не закончилась" not in grow,
          "gamma (a finished wrong answer 6 tokens under the cap; a capped RETRY) has no unfinished marker anywhere")
    pos = dict(re.findall(r'data-m="([^"]+)"[^>]*><td class="pos">([^<]*)</td>', sec))
    tied = sorted(k for k, v in pos.items() if v == pos["beta"])
    check(len(tied) > 1 and "–" in pos["beta"] and pos["eta"] == pos["beta"],
          "coding positions are tie groups (%s shared by %s); the fast model gets no better place" % (pos["beta"], ", ".join(tied)))
    order = re.findall(r'data-m="([^"]+)"', sec)
    grp = [k for k in order if k in tied]
    check(grp == sorted(grp, key=lambda k: (meta["label"][k].lower(), meta["label"][k])), "inside the tie the order is by label")
    check(pos["partial"] == "—", "the incomplete suite is listed without a position")

    # the same build WITH the PDF (every other build here passes --no-pdf to stay quick)
    out_pdf = os.path.join(out, "with_pdf")
    p = run([bc, "--data-dir", data, "--code-dir", code, "--out-dir", out_pdf, "--cells", os.path.join(out, MT.CELLS_NAME)])
    pdf = os.path.join(out_pdf, "benchmark_combined_report.pdf")
    check(p.returncode == 0 and os.path.exists(pdf) and os.path.getsize(pdf) > 5000
          and open(pdf, "rb").read(5) == b"%PDF-" and os.path.exists(os.path.join(out_pdf, "benchmark_combined.html")),
          "the PDF report is built too, into --out-dir (tie groups, WTF block and markers go through reportlab)")
    if p.returncode != 0:
        print(p.stdout[-1500:], p.stderr[-3000:])
    # a PDF held open by a viewer (external audit 5.1, 2026-12-11): the build used to print a WARN, keep the PDF of the
    # earlier build and exit 0 - and publish.ps1 copied that old PDF next to the new page. Now it stops, the old PDF is
    # left as it was, and no part file is left behind.
    if os.name == "nt" and os.path.exists(pdf):
        import ctypes
        from ctypes import wintypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateFileW.restype = wintypes.HANDLE
        k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
                                    wintypes.DWORD, wintypes.HANDLE]
        pdf_before = open(pdf, "rb").read()
        # GENERIC_READ, FILE_SHARE_READ only (as a viewer that holds the file), OPEN_EXISTING
        h = k32.CreateFileW(pdf, 0x80000000, 0x1, None, 3, 0x80, None)
        if h in (None, wintypes.HANDLE(-1).value):
            print("  SKIP  could not hold the PDF open (error %d) - the locked-PDF build was not tried" % ctypes.get_last_error())
        else:
            try:
                p = run([bc, "--data-dir", data, "--code-dir", code, "--out-dir", out_pdf, "--cells", os.path.join(out, MT.CELLS_NAME)])
            finally:
                k32.CloseHandle(h)
            check(p.returncode == 1 and "BUILD FAILED" in p.stderr and "LOCKED" in p.stderr and "NOT written" in p.stderr
                  and open(pdf, "rb").read() == pdf_before and not os.path.exists(pdf + ".part") and "WARN" not in p.stdout,
                  "a PDF held open by a viewer stops the build (exit 1, BUILD FAILED ... LOCKED ... NOT written), the PDF of the "
                  "earlier build is left byte for byte, and no part file stays behind (old: WARN, exit 0, the old PDF kept "
                  "next to the new page)")
    txt = pdf_text(pdf) if os.path.exists(pdf) else None
    if txt is None:
        print("  SKIP  PyMuPDF (fitz) is not installed - the TEXT of the PDFs was not checked")
    else:
        cells = set(txt.split())
        check("50!" in cells and "50~" in cells and "50^" in cells and "50*" not in cells,
              "PDF: an aborted generation is marked '!', one stopped for length '~', a retry pass '^' - none of them '*' (token cap)")
        check("80 1к" in txt and "40 2к" in txt and "60 1–2к" in txt,
              "PDF: tok/s is printed with its GPU placement where one was recorded")
        check(re.search(r"\b\d+–\d+\b", txt) is not None and "прервана движком" in txt and "по длине" in txt,
              "PDF: tied models share a place range, and the legend names the three kinds of unfinished generation")
        flat_pdf = re.sub(r"\s+", " ", txt)
        check("с протокола v2" not in flat_pdf and "размещение записывают в строку результата новые раннеры" in flat_pdf
              and ("размещение записано у %d из %d строк" % (n_tag, n_rows)) in flat_pdf,
              "PDF: the legend says who writes the GPU placement and how many rows carry it, not 'since protocol v2' "
              "(old: 'если раннер это записал (с протокола v2)')")
        # a speed at or above MT.SPEED_CAP is a sentinel (external audit 5.4.j, 2026-12-11: the published PDF printed
        # 1000000 in two cells): the cell prints a dash, keeps its colour and mark, and the legend says what the dash is
        blob_s = json.load(open(os.path.join(out, MT.CELLS_NAME), encoding="utf-8"))
        blob_s["models"]["alpha"]["cells"][BASE_IDS[0]]["tok"] = float(MT.SPEED_CAP * 10)
        cs = os.path.join(out, "cells_sentinel.json")
        json.dump(blob_s, open(cs, "w", encoding="utf-8"))
        out_s = os.path.join(out, "with_pdf_sentinel")
        p = run([bc, "--data-dir", data, "--code-dir", code, "--out-dir", out_s, "--cells", cs])
        txs = pdf_text(os.path.join(out_s, "benchmark_combined_report.pdf")) if p.returncode == 0 else ""
        if p.returncode != 0:
            print(p.stdout[-800:], p.stderr[-1500:])
        flat_s = re.sub(r"\s+", " ", txs or "")
        check(p.returncode == 0 and txs and not re.search(r"(?<!\d)%d(?!\d)" % int(MT.SPEED_CAP * 10), txs)
              and "вместо числа в ячейке" in flat_s and "сбой замера" in flat_s,
              "PDF: a cell whose speed is %s tok/s (at or above the sentinel %s) prints a dash, and the legend says what the dash "
              "means (old: the number itself)" % (int(MT.SPEED_CAP * 10), MT.SPEED_CAP))
    # cells written under another protocol version must not be mixed into a v2 page
    blob = json.load(open(os.path.join(out, MT.CELLS_NAME), encoding="utf-8"))
    blob["protocol"] = "v1"
    v1cells = os.path.join(out, "cells_v1.json")
    json.dump(blob, open(v1cells, "w", encoding="utf-8"))
    os.remove(page)
    p = run([bc, "--data-dir", data, "--code-dir", code, "--out-dir", out, "--cells", v1cells, "--no-pdf", "--allow-stale"])
    check(p.returncode == 1 and "protocol" in p.stderr and not os.path.exists(page),
          "cells written under another protocol version stop the build, even with --allow-stale")
    # a damaged line in a text / reasoning file: warned about, the build goes on with the rows that are whole
    with open(os.path.join(data, "results_text.jsonl"), "a", encoding="utf-8") as fh:
        fh.write('{"model": "alpha", "test_id": "x1", "respon' + chr(10))
    p = run(args)
    check(p.returncode == 0 and "results_text.jsonl line" in p.stdout and "not valid JSON" in p.stdout
          and mdata_of(open(page, encoding="utf-8").read()) == MD,
          "a damaged line in results_text.jsonl is reported and skipped; the page data is unchanged")
    # a row of the sampling study appended to a text file: the page build stops
    tf = os.path.join(data, "results_text.jsonl")
    keep = open(tf, "rb").read()
    with open(tf, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row("alpha", "x1", "FAIL", tier="text", sample=1, sampling="vendor",
                                meta={"num_predict": 16000, "protocol_version": "v2-study"})) + chr(10))
    os.remove(page)
    p = run(args)
    open(tf, "wb").write(keep)
    check(p.returncode == 1 and "BUILD FAILED" in p.stderr and "sampling study" in p.stderr and not os.path.exists(page),
          "a study row in results_text.jsonl stops the page build (it would have replaced alpha's corpus answer)")
    # the same rows WITHOUT the study stamp, for every text test of the model: a complete re-run without sampler fields
    # in ONE suite. The first guard accepted it - alpha would have had its text score under one sampler setting and its
    # coding and reasoning scores under another, added up into one integral score.
    with open(tf, "a", encoding="utf-8") as fh:
        for t in ("x1", "x2"):
            for i in (1, 2, 3):
                fh.write(json.dumps(row("alpha", t, "PASS", tier="text", sample=i, sampling="vendor", budget=16000)) + chr(10))
    p = run(args)
    open(tf, "wb").write(keep)
    check(p.returncode == 1 and "BUILD FAILED" in p.stderr and "sampler setting 'vendor'" in p.stderr and "results_text.jsonl line" in p.stderr
          and not os.path.exists(page),
          "a model re-run completely without sampler fields in ONE suite stops the page build (old: built, one integral score over two settings)")
    # numbered samples under the tables' OWN setting (no `sampling` field at all): one generation per cell - refused
    with open(tf, "a", encoding="utf-8") as fh:
        for i in (1, 2, 3):
            fh.write(json.dumps(row("alpha", "x1", "PASS", tier="text", sample=i, budget=16000)) + chr(10))
    p = run(args)
    open(tf, "wb").write(keep)
    check(p.returncode == 1 and "BUILD FAILED" in p.stderr and "sample index" in p.stderr and "results_text.jsonl line" in p.stderr
          and "Traceback" not in p.stderr and not os.path.exists(page),
          "numbered samples of the tables' own setting in results_text.jsonl stop the page build: one generation per cell "
          "(old: built - alpha's text score became a pass fraction over samples and its stored answer was dropped)")
    # a row that records another temperature and carries no `sampling` field
    with open(tf, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row("alpha", "x2", "PASS", tier="text", meta={"num_predict": 16000, "temp": 0.6})) + chr(10))
    p = run(args)
    open(tf, "wb").write(keep)
    check(p.returncode == 1 and "BUILD FAILED" in p.stderr and "temperature 0.6" in p.stderr and "'alpha'" in p.stderr
          and "Traceback" not in p.stderr and not os.path.exists(page),
          "a text row that records temperature 0.6 stops the page build (old: built as a temperature-0.2 row)")
    # a row whose recorded token budget is no budget (fourth review, 2026-12-08): -1 in a text row, 0 in a reasoning row
    for resfile, tid, tier_, bad in (("results_text.jsonl", "x2", "text", -1), ("results_reason3.jsonl", "r1", "reason3", 0)):
        rf = os.path.join(data, resfile)
        keep_rf = open(rf, "rb").read()
        with open(rf, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row("alpha", tid, "PASS", tier=tier_, ev=50, budget=bad)) + chr(10))
        p = run(args)
        open(rf, "wb").write(keep_rf)
        check(p.returncode == 1 and "BUILD FAILED" in p.stderr and ("meta.num_predict = %d" % bad) in p.stderr and ("%s line" % resfile) in p.stderr
              and "'alpha'" in p.stderr and "Traceback" not in p.stderr and not os.path.exists(page),
              "a row of %s that records the token budget %d stops the page build, with the file, the line, the model and the value "
              "(old: built - the row read as %s)" % (resfile, bad, "cut at the cap, whatever it had generated" if bad == -1 else "a row under the budget of its tier"))
    # the coding cells come from a file: a cell that holds several samples is refused there as well
    blob = json.load(open(os.path.join(out, MT.CELLS_NAME), encoding="utf-8"))
    blob["models"]["alpha"]["cells"][BASE_IDS[0]].update({"k": 3, "f": 2 / 3})
    kcells = os.path.join(out, "cells_k3.json")
    json.dump(blob, open(kcells, "w", encoding="utf-8"))
    p = run([bc, "--data-dir", data, "--code-dir", code, "--out-dir", out, "--cells", kcells, "--no-pdf"])
    check(p.returncode == 1 and "BUILD FAILED" in p.stderr and "several samples" in p.stderr and "alpha" in p.stderr
          and "Traceback" not in p.stderr and not os.path.exists(page),
          "a coding cells file with a 3-sample cell stops the page build: the published tables are one generation per cell "
          "(old: built, with a fractional score 31.67/32 in a tier of its own)")
    p = run(args)
    check(p.returncode == 0 and mdata_of(open(page, encoding="utf-8").read()) == MD, "(file restored: the page builds again, unchanged)")
    check(not published_changed(), "none of these builds touched the published files")

    print("I  build_report.py (legacy PDF) on the fixture")
    p = run([os.path.join(BENCH, "build_report.py"), "--data-dir", data, "--out-dir", out, "--cells", os.path.join(out, "nope.json")])
    check(p.returncode != 0 and "not found" in (p.stderr + p.stdout), "missing master_cells.json stops the legacy report")
    pdf = os.path.join(out, "benchmark_report.pdf")
    p = run([os.path.join(BENCH, "build_report.py"), "--data-dir", data, "--code-dir", code, "--out-dir", out,
             "--cells", os.path.join(out, MT.CELLS_NAME)])
    check(p.returncode == 0 and os.path.exists(pdf) and os.path.getsize(pdf) > 2000,
          "legacy report is built from master_cells.json into --out-dir (no grading of its own)")
    txt = pdf_text(pdf) if os.path.exists(pdf) else None
    if txt is None:
        print("  SKIP  PyMuPDF (fitz) is not installed - the TEXT of the legacy PDF was not checked")
    else:
        cells = txt.split()
        check("50!" in cells and "50~" in cells and "50^" in cells and "50*" not in cells,
              "legacy PDF: the same three markers - aborted '!', length '~', retry pass '^'; the token-cap '*' only on a token cap")
        check("0" not in cells and "-" in cells,
              "legacy PDF: a model outside its June table shows a dash for weight and VRAM, not '0' GB")
        # beta, Eta and zeta tie at 31/32; Eta is by far the fastest (900 tok/s against 50). A tie ordered by speed puts it first.
        first = {m: min((i for i, c in enumerate(cells) if c == m), default=-1) for m in ("beta", "Eta", "zeta")}
        check(0 <= first["beta"] < first["Eta"] < first["zeta"],
              "legacy PDF: tied models are listed alphabetically - the 900 tok/s model is not moved ahead of its tie (positions in the text: %s)" % first)
        # external audit 5.4, 2026-12-11: a model that did not run every base task is not ranked with the complete ones
        blob_i = json.load(open(os.path.join(out, MT.CELLS_NAME), encoding="utf-8"))
        base_i = [t for t in blob_i["base"]]
        nr_i = {cells[i - 1] for i, c in enumerate(cells) if c == "‡" and i}      # unranked rows stand after both
        complete = [m for m, rec in blob_i["models"].items() if all(t in rec["cells"] for t in base_i) and m not in nr_i]
        at = lambda m: min((i for i, c in enumerate(cells) if c == m), default=-1)
        check("partial" not in complete and at("partial") > max(at(m) for m in complete) >= 0
              and "†" in txt and "оценено 20 из %d базовых задач" % len(base_i) in re.sub(r"\s+", " ", txt),
              "legacy PDF: the model that ran 20 of %d base tasks is listed after every complete model, marked †, with what it ran "
              "(old: ranked among them, its missing tasks counted as lost)" % len(base_i))
    # the group row is made from the base tasks of the cells file (external audit 5.4, 2026-12-11): with t05 out of the
    # base, the headings Р5 and Р7 stay over their own columns; a base task of no group stops the build
    blob_i = json.load(open(os.path.join(out, MT.CELLS_NAME), encoding="utf-8"))
    blob_i["base"] = [t for t in blob_i["base"] if t != "t05_parse_logs"]
    for rec in blob_i["models"].values():                  # and one sentinel speed (external audit 5.4.j)
        if BASE_IDS[0] in rec["cells"]:
            rec["cells"][BASE_IDS[0]]["tok"] = float(MT.SPEED_CAP * 10)
            break
    c31 = os.path.join(out, "cells_31.json")
    json.dump(blob_i, open(c31, "w", encoding="utf-8"))
    out31 = os.path.join(out, "legacy31")
    os.makedirs(out31, exist_ok=True)
    p = run([os.path.join(BENCH, "build_report.py"), "--data-dir", data, "--code-dir", code, "--out-dir", out31, "--cells", c31])
    pdf31 = os.path.join(out31, "benchmark_report.pdf")
    check(p.returncode == 0 and os.path.exists(pdf31), "legacy report builds from a cells file whose base holds 31 tasks")
    try:
        import fitz
    except ImportError:
        fitz = None
    if fitz is None or not os.path.exists(pdf31):
        print("  SKIP  PyMuPDF (fitz) is not installed - the group row of the legacy PDF was not checked")
    else:
        with fitz.open(pdf31) as d:
            words = d[0].get_text("words")
            txt31 = "\n".join(pg.get_text() for pg in d)
        def xc(ws):
            return (min(w[0] for w in ws) + max(w[2] for w in ws)) / 2 if ws else None
        def head(code_):
            return [w for w in words if w[4] == code_]
        def label(first):
            # the heading's words: from its first word on, while the next word on the line follows without a gap
            w0 = [w for w in words if w[4] == first]
            if not w0:
                return []
            line = sorted((w for w in words if abs(w[1] - w0[0][1]) < 1 and w[0] >= w0[0][0] - 1), key=lambda w: w[0])
            got = [line[0]]
            for w in line[1:]:
                if w[0] - got[-1][2] > 4:
                    break
                got.append(w)
            return got
        le, ll, h26, h30 = head("LE"), head("LL"), head("26"), head("30")
        r7, r5 = label("Р7"), label("Р5")
        ok7 = le and ll and r7 and abs(xc(r7) - xc(le[:1] + ll[:1])) < 6
        ok5 = h26 and h30 and r5 and abs(xc(r5) - xc(h26[:1] + h30[:1])) < 6
        check(bool(ok7 and ok5) and "05" not in [w[4] for w in words if le and abs(w[1] - le[0][1]) < 1],
              "legacy PDF with t05 out of the base: the heading Р7 stands centred over LE and LL, Р5 over 26-30, and no column 05 "
              "(old: GROUPS laid 32 ids over 31 columns - the headings slid one column right and a phantom column was added)")
        check(not re.search(r"(?<!\d)%d(?!\d)" % int(MT.SPEED_CAP * 10), txt31) and "сбой замера" in re.sub(r"\s+", " ", txt31),
              "legacy PDF: a speed at or above the sentinel %s tok/s is printed as a dash, and the legend says so (old: 1000000 in "
              "the cell)" % MT.SPEED_CAP)
    blob_x = json.load(open(os.path.join(out, MT.CELLS_NAME), encoding="utf-8"))
    blob_x["base"] = blob_x["base"] + ["t99_unknown_task"]
    cx = os.path.join(out, "cells_unknown.json")
    json.dump(blob_x, open(cx, "w", encoding="utf-8"))
    p = run([os.path.join(BENCH, "build_report.py"), "--data-dir", data, "--code-dir", code, "--out-dir", out31, "--cells", cx])
    check(p.returncode != 0 and "BUILD FAILED" in (p.stderr + p.stdout) and "t99_unknown_task" in (p.stderr + p.stdout),
          "legacy report: a base task that is in no group of the report stops the build and names the task (old: built, the "
          "group row laid over the wrong columns)")
    src = open(os.path.join(BENCH, "build_report.py"), encoding="utf-8").read()
    check("grade_one" not in src and "import grader" not in src, "build_report.py no longer grades rows itself")
    check("MT.rank_groups(" in src and not re.search(r"\.sort\(|sorted\(", re.sub(r"#.*", "", src)),
          "build_report.py takes its row order from MT.rank_groups (the page's own function) and sorts nothing itself")
    return html


# ============================================================================== K (gen_okf.py reads the page)

def test_okf(root, html):
    """gen_okf.py takes the suite scores from the built page, row by row, and checks them against the
    page's own data block.

    Until the second review of 2026-12-06 this section built a page with a 3-sample cell (31.67/32)
    and followed the fraction through CSV, cells file, page and both PDFs. The published tables are
    one generation per cell now - sections M3 and G show that such rows stop every builder - so the
    fractional score is written into a copy of the page by hand here: the reader of the page must
    still not mistake a score it cannot parse for its neighbour's.
    """
    print("K  gen_okf.py reads the page's scores row by row and checks them against the page data")
    d = os.path.join(root, "okf")
    os.makedirs(d)
    page = os.path.join(d, "benchmark_combined.html")
    open(page, "w", encoding="utf-8").write(html)
    okf = [os.path.join(BENCH, "gen_okf.py"), "--check-scores"]
    p = run(okf + [page])
    try:
        got = json.loads(p.stdout)
    except ValueError:
        got = {}
    check(p.returncode == 0 and got.get("beta") == {"coding": "31/32", "text": "2/2", "reason": "1/2"} and "partial" in got
          and "scores OK" in p.stderr,
          "gen_okf.py --check-scores reads every row's own score and verifies it against the page data; it writes nothing in this mode")
    # a fractional score, as a multi-sample page of an earlier build could hold: in the matrix AND in the data block
    sec = re.search(r"<h3>Кодинг</h3>.*?</section>", html, re.S).group(0)
    brow = re.search(r'<tr data-v="\d+" data-m="beta".*?</tr>', sec, re.S).group(0)
    MD = mdata_of(html)
    MD["beta"]["c"] = [30.67, 32]
    raw = re.search(r'<script id="mdata" type="application/json">(.*?)</script>', html, re.S).group(1)
    frac = html.replace(raw, json.dumps(MD, ensure_ascii=False).replace("</", "<\\/"), 1) \
               .replace(brow, brow.replace('<span class="scn">31/32</span>', '<span class="scn">30.67/32</span>'), 1)
    sec2 = re.search(r"<h3>Кодинг</h3>.*?</section>", frac, re.S).group(0)
    old = dict(re.findall(r'data-m="([^"]+)".*?<span class="scn">(\d+/\d+)</span>', sec2, re.S))
    nxt = re.findall(r'data-m="([^"]+)"', sec2)
    nxt = nxt[nxt.index("beta") + 1]
    check('<span class="scn">31/32</span>' in brow and old.get("beta") not in (None, "30.67/32") and nxt not in old,
          "(fixture: the old one-regex scrape gives 'beta' the score of the next row, %s, and loses that row)" % nxt)
    bad = os.path.join(d, "tampered.html")
    open(bad, "w", encoding="utf-8").write(frac)
    p = run(okf + [bad])
    try:
        got = json.loads(p.stdout)
    except ValueError:
        got = {}
    check(p.returncode == 0 and got.get("beta", {}).get("coding") == "30.67/32" and nxt in got,
          "a fractional score is read as that row's score; every row keeps its own")
    open(bad, "w", encoding="utf-8").write(frac.replace('<span class="scn">30.67/32</span>', '<span class="scn">30,67/32</span>', 1))
    p = run(okf + [bad])
    check(p.returncode != 0 and "do not check out" in p.stderr and "beta" in p.stderr and not p.stdout.strip(),
          "a score the scrape cannot read is an error that names the model (old: silently the neighbour's score)")
    prow = re.search(r'<tr data-v="\d+" data-m="partial".*?</tr>', sec, re.S).group(0)
    open(bad, "w", encoding="utf-8").write(html.replace(prow, prow.replace('<span class="scn">20/20</span>', '<span class="scn">20 of 20</span>'), 1))
    p = run(okf + [bad])
    check('<span class="scn">20/20</span>' in prow and p.returncode != 0 and "the score of partial is '20 of 20'" in p.stderr,
          "... also for a suite run in part, which the page data does not list and so cannot vouch for")
    open(bad, "w", encoding="utf-8").write(html.replace(brow, brow.replace('<span class="scn">31/32</span>', '<span class="scn">30/32</span>'), 1))
    p = run(okf + [bad])
    check(p.returncode != 0 and "beta is 31/32 in the page data but 30/32 in the matrix" in p.stderr,
          "a matrix score that disagrees with the page's own data block is an error too (the scrape has an independent witness)")
    check(sorted(os.listdir(d)) == ["benchmark_combined.html", "tampered.html"], "gen_okf.py --check-scores wrote nothing next to the page")


# ============================================================================== H (page JS under node)

def ref_integral(MD, keys, w, collapse):
    """Independent Python statement of what the page must compute."""
    s = w["c"] + w["t"] + w["r"]
    K = {x: (w[x] / s if s > 0 else 1 / 3) for x in "ctr"}
    need = [x for x in "ctr" if K[x] > 0]
    rows = []
    for k in keys:
        m = MD[k]
        r = {"k": k, "label": m["label"], "fam": m.get("fam"), "base": bool(m.get("fbase")),
             "ranked": all(x in m for x in need), "hidden": 0}
        if r["ranked"]:
            # I and the interval of I itself (square-and-add over the per-suite Wilson intervals)
            r["I"], r["lo"], r["hi"] = MT.integral_interval([(K[x], m[x][0], m[x][1]) for x in need])
        rows.append(r)
    ranked = MT.rank_groups([r for r in rows if r["ranked"]], lambda r: r["I"], lambda r: r["label"])
    rest = sorted((r for r in rows if not r["ranked"]), key=lambda r: (r["label"].lower(), r["label"]))
    rows = ranked + rest
    if collapse:
        # one row per family: the best one; among equally scored rows the family's base model
        fams = {}
        for r in rows:
            if r["fam"]:
                fams.setdefault(r["fam"], []).append(r)
        keep = {}
        for f, members in fams.items():
            best = members[0]                                   # rows are already best-first
            if best["ranked"]:
                equal = [r for r in members if r["ranked"] and round(r["I"], 9) == round(best["I"], 9)]
                best = next((r for r in equal if r["base"]), best)
            best["hidden"] = len(members) - 1
            keep[f] = best
        rows = [r for r in rows if not r["fam"] or keep[r["fam"]] is r]
        MT.rank_groups([r for r in rows if r["ranked"]], lambda r: r["I"], lambda r: r["label"])
    return rows


def ref_collapsed_pos(sc, fam):
    """Independent Python statement of the places in one matrix with families collapsed.
    sc {key: pass fraction}, fam {key: family}. Every family counts once, by its best row; a row of
    a family is placed as the one row standing for its family. -> {key: (first, last)}"""
    best = {}
    for k, f in fam.items():
        if k in sc:
            best[f] = max(best.get(f, -1.0), round(sc[k], 9))
    out = {}
    for k, v in sc.items():
        v = round(v, 9)
        others = [round(sc[x], 9) for x in sc if x not in fam and x != k] + [b for f, b in best.items() if f != fam.get(k)]
        gt, eq = sum(1 for o in others if o > v), sum(1 for o in others if o == v)
        out[k] = (gt + 1, gt + 1 + eq)
    return out


def matrix_rows(html):
    """The three matrices of a built page as the script sees them: {suite letter: [row, ...]}, each row
    {v, m, f, b, pos, xr} - VRAM, model key, family, is-base flag, the place printed, the superscript places."""
    letters = {"Кодинг": "c", "Текст": "t", "Ризонинг": "r"}
    out = {}
    for sec in re.finditer(r"<h3>(Кодинг|Текст|Ризонинг)</h3>.*?</section>", html, re.S):
        rows = []
        for tr in re.finditer(r'<tr data-v="([^"]+)" data-m="([^"]+)"([^>]*)><td class="pos">([^<]*)</td>(.*?)</tr>', sec.group(0), re.S):
            f = re.search(r'data-f="([^"]+)"', tr.group(3))
            xr = re.search(r'<span class="xr">([^<]*)</span>', tr.group(5))
            rows.append({"v": float(tr.group(1)), "m": tr.group(2), "f": f.group(1) if f else None, "b": 'data-b="1"' in tr.group(3),
                         "nr": 'data-nr="1"' in tr.group(3), "pos": tr.group(4), "xr": xr.group(1) if xr else None})
        out[letters[sec.group(1)]] = rows
    return out


def pos_text(p):
    return "%d" % p[0] if p[0] == p[1] else "%d–%d" % tuple(p)


def test_js(root, html):
    print("H  page JS under node")
    node = shutil.which("node")
    if not node:
        print("  SKIP  node not found - the page's ranking code was NOT tested")
        FAILED.append("node not available: page JS untested")
        return
    script = re.findall(r"<script>(.*?)</script>", html, re.S)[-1]
    f = os.path.join(root, "page.js")
    open(f, "w", encoding="utf-8").write(script)
    p = subprocess.run([node, "--check", f], capture_output=True, text=True)
    check(p.returncode == 0, "the page's inline script parses (a syntax error would kill slider, search and table)")
    a, b = script.index("function wilson(p,n){"), script.index("const WC=document.getElementById('wc')")
    pure = script[a:b]
    check("document" not in pure and "window" not in pure, "computeIntegral is pure (no DOM), so this test runs the real code")
    harness = pure + """
const fs=require('fs');const q=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const out=q.cases.map(c=>computeIntegral(q.MD,c.keys,c.w,c.collapse,c.q?(s=>s.toLowerCase().indexOf(c.q)>=0):null).rows);
console.log(JSON.stringify({rows:out,wil:q.wil.map(x=>wilson(x[0],x[1])),fam:q.fam.map(r=>famReps(r)),famAll:q.fam.map(r=>famReps(r,true)),
  ci:q.ci.map(x=>integralCI(x[0],x[1])),cpos:q.cpos.map(x=>collapsedPos(x[0],x[1])),
  fnote:(typeof famNote==='function')?[famNote(false,true),famNote(false,false),famNote(true,true),famNote(true,false)]:null}));
"""
    hf = os.path.join(root, "harness.js")
    open(hf, "w", encoding="utf-8").write(harness)

    def M(label, c=None, t=None, r=None, **kw):
        m = {"label": label, "vram": 10, "spd": kw.pop("spd", 50)}
        if c is not None:
            m["c"] = [c, 32]
        if t is not None:
            m["t"] = [t, 10]
        if r is not None:
            m["r"] = [r, 10]
        m.update(kw)
        return m
    MD = {
        "top": M("Top", 32, 10, 10),
        "a": M("beta", 30, 9, 9, spd=5), "b": M("Alpha", 30, 9, 9, spd=900), "c": M("delta", 30, 9, 9, spd=100),
        "swap1": M("swap1", 32, 9, 10), "swap2": M("swap2", 32, 10, 9),
        "wtf": M("WithWTF", 30, 9, 9, w=[5, 5, 5]),
        "codeonly": M("CodeOnly", 32),
        "notext": M("NoText", 31, None, 10),
        "f1": M("FamBase", 31, 10, 9, fam="F", fbase=1), "f2": M("FamBest", 32, 10, 10, fam="F"), "f3": M("FamLow", 20, 5, 5, fam="F"),
        "g1": M("Aaa-Derivative", 29, 9, 9, fam="G"), "g2": M("Zzz-Base", 29, 9, 9, fam="G", fbase=1),
        "low": M("Low", 10, 9, 9), "onept": M("OnePt", 31, 9, 8),
    }
    keys = list(MD)
    eq = {"c": 33, "t": 33, "r": 33}
    cases = [
        {"keys": keys, "w": eq, "collapse": False},
        {"keys": keys, "w": eq, "collapse": True},
        {"keys": keys, "w": {"c": 100, "t": 0, "r": 0}, "collapse": False},
        {"keys": [k for k in keys if k not in ("top", "f1", "f2", "f3", "g1", "g2", "low")], "w": eq, "collapse": False},
        {"keys": keys, "w": {"c": 0, "t": 0, "r": 0}, "collapse": False},
        {"keys": keys, "w": {"c": 70, "t": 20, "r": 10}, "collapse": True},
        # 6-8: the name search. It must only hide rows.
        {"keys": keys, "w": eq, "collapse": False, "q": "delta"},
        {"keys": keys, "w": eq, "collapse": True, "q": "famlow"},
        {"keys": ["c"], "w": eq, "collapse": False},          # what the old page did: rank only the rows the search left
        # 9-11: one suite at weight 1 with families collapsed - must agree with that suite's matrix (section H2)
        {"keys": keys, "w": {"c": 100, "t": 0, "r": 0}, "collapse": True},
        {"keys": keys, "w": {"c": 0, "t": 7, "r": 0}, "collapse": True},
        {"keys": keys, "w": {"c": 0, "t": 0, "r": 1}, "collapse": True},
        # 12: the weights of the second review's example
        {"keys": keys, "w": {"c": 90, "t": 5, "r": 5}, "collapse": False},
    ]
    third = 1 / 3
    ci_cases = [[13 / 32 * third + 0.6, [[third, 13, 32], [third, 9, 10], [third, 9, 10]]],     # the audit's example
                [0.9 * 13 / 32 + 0.09, [[0.9, 13, 32], [0.05, 9, 10], [0.05, 9, 10]]],
                [13 / 32, [[1, 13, 32]]], [1.0, [[third, 32, 32], [third, 10, 10], [third, 10, 10]]],
                [1.9 / 3, [[third, 0, 32], [third, 10, 10], [third, 9, 10]]], [0.0, [[0.5, 0, 32], [0.5, 0, 10]]]]
    FAM = {k: m["fam"] for k, m in MD.items() if m.get("fam")}
    SC = {x: {k: m[x][0] / m[x][1] for k, m in MD.items() if x in m} for x in "ctr"}
    cpos_cases = [[SC[x], {}] for x in "ctr"] + [[SC[x], FAM] for x in "ctr"]
    wil = [[30, 32], [48, 52], [10, 10], [0, 10], [30.5, 32]]

    def fr(f, okV, pos, base=False, okQ=True):
        return {"f": f, "okV": okV, "okQ": okQ, "pos": pos, "base": base}
    # matrix rows as render() hands them to famReps(): best-first, position text as printed
    fam_cases = [
        [fr("F", False, "1"), fr("F", True, "2–4"), fr("", True, "2–4"), fr("F", True, "2–4", base=True),
         fr("F", True, "9", okQ=False)],
        [fr("F", False, "3"), fr("F", False, "7", base=True)],
        [fr("F", True, "—"), fr("F", True, "—", base=True), fr("G", True, "—")],
        # the best row is found by no search; of the two tied rows behind it, the base model does not fit
        [fr("F", False, "3", okQ=False), fr("F", True, "7"), fr("F", False, "7", base=True)],
    ]
    qf = os.path.join(root, "q.json")
    json.dump({"MD": MD, "cases": cases, "wil": wil, "fam": fam_cases, "ci": ci_cases, "cpos": cpos_cases}, open(qf, "w", encoding="utf-8"))
    p = subprocess.run([node, hf, qf], capture_output=True, text=True, encoding="utf-8")
    if not check(p.returncode == 0, "harness runs"):
        print(p.stderr[-3000:])
        return
    got = json.loads(p.stdout)
    ok = True
    for ci, c in enumerate(cases):
        if c.get("q") and c["collapse"]:
            continue        # a search with families collapsed can put a matching member in its family's place: checked below
        ref = ref_integral(MD, c["keys"], c["w"], c["collapse"])
        js = got["rows"][ci]
        same = [r["k"] for r in ref] == [r["k"] for r in js]
        for r, j in zip(ref, js):
            same = same and r["ranked"] == j["ranked"] and r["hidden"] == j["hidden"]
            if r["ranked"]:
                # the page lays the interval out from I rounded to 1e-9, so the bounds agree to that precision
                same = same and abs(r["I"] - j["I"]) < 1e-9 and (j["pos1"], j["pos2"]) == r["pos"] \
                    and abs(r["lo"] - j["lo"]) < 2e-9 and abs(r["hi"] - j["hi"]) < 2e-9
        ok = ok and same
        if not same:
            print("   case %d differs:\n     py %s\n     js %s" % (ci, [(r["k"], r.get("pos")) for r in ref], [(j["k"], j["pos1"], j["pos2"]) for j in js]))
    check(ok, "order, tie groups, I and the bounds of its interval equal the Python reference in all %d scenarios without "
              "a search over collapsed families" % sum(1 for c in cases if not (c.get("q") and c["collapse"])))
    check(all(abs(a - b) < 1e-12 for x, y in zip(got["wil"], (MT.wilson(*w) for w in wil)) for a, b in zip(x, y)),
          "JS wilson() == Python wilson()")
    # ---- D3 on the page: the interval next to I is an interval for I
    print("D3 the page's interval of I (integralCI) - second review, finding 1")
    allrows = [(ci, j) for ci, rows in enumerate(got["rows"]) for j in rows if j["ranked"]]
    out_of = [(ci, j["k"]) for ci, j in allrows if not (0 <= j["lo"] <= j["I"] <= j["hi"] <= 1)]
    check(len(allrows) > 100 and not out_of,
          "0 <= lo <= I <= hi <= 1 for every ranked row of every scenario (%d rows)%s" % (len(allrows), ": NOT for %s" % out_of[:5] if out_of else ""))
    pooled = lambda m, need: MT.wilson(sum(m[x][0] for x in need), sum(m[x][1] for x in need))
    old_out = [j["k"] for j in got["rows"][12] if j["ranked"] for a, b in [pooled(MD[j["k"]], "ctr")] if not (a <= j["I"] <= b)]
    check(len(old_out) > 0, "(the defect on this fixture: at weights 90/5/5 the pooled Wilson interval of p/52 does not contain I for %d models: %s)"
          % (len(old_out), ", ".join(old_out[:4])))
    check(all(abs(a - b) < 1e-12 for x, y in zip(got["ci"], (MT.integral_interval([tuple(q) for q in parts])[1:] for _, parts in ci_cases)) for a, b in zip(x, y)),
          "JS integralCI() == Python integral_interval() (equal weights, 90/5/5, one suite, a perfect model, a zero suite, nothing passed)")
    ex, ex90 = got["ci"][0], got["ci"][1]
    check(ex[0] <= ci_cases[0][0] <= ex[1] and ex90[0] <= ci_cases[1][0] <= ex90[1] and abs(ex[0] - 0.583) < 1e-3 and abs(ex[1] - 0.804) < 1e-3
          and abs(ex90[0] - ex[0]) > 0.1,
          "the audit's example (13/32, 9/10, 9/10): [0.583, 0.804] around I = 0.735 at equal weights, and another interval at 90/5/5")
    one = {j["k"]: j for j in got["rows"][2]}                          # weights 100/0/0
    check(all(abs(j["lo"] - MT.wilson(*MD[k]["c"])[0]) < 2e-9 and abs(j["hi"] - MT.wilson(*MD[k]["c"])[1]) < 2e-9 for k, j in one.items() if j["ranked"])
          and one["codeonly"]["ranked"],
          "with coding at weight 1 the interval of every model is the coding suite's own Wilson interval (text and reasoning do not enter)")
    R0, R12 = ({j["k"]: j for j in got["rows"][i]} for i in (0, 12))
    check(all(abs(R0[k]["lo"] - R12[k]["lo"]) > 1e-6 or abs(R0[k]["hi"] - R12[k]["hi"]) > 1e-6 for k in R0 if R0[k]["ranked"] and k != "top"),
          "moving the sliders moves the interval of every model (the pooled one stayed where it was while all three weights were > 0)")
    check(abs(R0["top"]["hi"] - 1.0) < 1e-12 and R0["top"]["I"] == 1 and 0.8 < R0["top"]["lo"] < 1,
          "a model with every suite perfect: the upper bound is I = 1 itself, the lower bound is below it")
    check("r.lo.toFixed(3)+'–'+r.hi.toFixed(3)" in script and "r.I.toFixed(3)" in script and "wilson(r.p,r.n)" not in script
          and "Math.round(100*r.lo)" not in script,
          "the table prints I and both bounds with the same rounding (three decimals), so the printed I lies inside the printed interval; "
          "the pooled count is no longer printed as if the interval were its own")

    # ---- the same properties on the data of the PUBLISHED page: real models, real scores, this page code
    pub = os.path.join(BENCH, "benchmark_combined.html")
    if not os.path.exists(pub):
        print("  SKIP  the published page (benchmark_combined.html) is not next to this script - the interval was not checked on its data")
    else:
        real = mdata_of(open(pub, encoding="utf-8").read())
        settings = [[33, 33, 33], [90, 5, 5], [5, 90, 5], [5, 5, 90], [100, 0, 0], [0, 100, 0], [0, 0, 100], [50, 50, 0], [0, 50, 50],
                    [70, 20, 10], [1, 0, 99], [100, 1, 1]]
        rh = pure + """
const fs=require('fs');const q=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));const MD=q.MD,keys=Object.keys(MD);
let rows=0,bad=0,shown=0,maxd=0;const old={};
q.settings.forEach(w=>{ let o=0;
  computeIntegral(MD,keys,{c:w[0],t:w[1],r:w[2]},false,null).rows.forEach(r=>{ if(!r.ranked) return; rows++;
    if(!(0<=r.lo&&r.lo<=r.I&&r.I<=r.hi&&r.hi<=1)) bad++;
    if(+r.I.toFixed(3)<+r.lo.toFixed(3)||+r.I.toFixed(3)>+r.hi.toFixed(3)) shown++;
    const m=MD[r.k];let p=0,n=0;['c','t','r'].forEach(x=>{ if(w['ctr'.indexOf(x)]>0){ p+=m[x][0]; n+=m[x][1]; } });
    const ci=wilson(p,n); if(!(ci[0]<=r.I&&r.I<=ci[1])) o++; });
  old[w.join('/')]=o; });
['c','t','r'].forEach(x=>{ const w={c:0,t:0,r:0}; w[x]=1;
  computeIntegral(MD,keys,w,false,null).rows.forEach(r=>{ if(!r.ranked) return; const ci=wilson(MD[r.k][x][0],MD[r.k][x][1]);
    maxd=Math.max(maxd,Math.abs(ci[0]-r.lo),Math.abs(ci[1]-r.hi)); }); });
console.log(JSON.stringify({models:keys.length,rows:rows,bad:bad,shown:shown,maxd:maxd,old:old}));
"""
        rhf, rqf = os.path.join(root, "real_harness.js"), os.path.join(root, "real_q.json")
        open(rhf, "w", encoding="utf-8").write(rh)
        json.dump({"MD": real, "settings": settings}, open(rqf, "w", encoding="utf-8"))
        p = subprocess.run([node, rhf, rqf], capture_output=True, text=True, encoding="utf-8")
        try:
            rr = json.loads(p.stdout)
        except ValueError:
            rr = {"models": 0, "rows": 0, "bad": -1, "shown": -1, "maxd": 1, "old": {}}
            print(p.stderr[-1500:])
        check(rr["models"] > 100 and rr["rows"] > 1000 and rr["bad"] == 0 and rr["shown"] == 0,
              "published page data (%d models): at %d weight settings no ranked model has I outside its interval, in value or as printed "
              "(%d rows checked)" % (rr["models"], len(settings), rr["rows"]))
        check(rr["maxd"] < 1e-9, "published page data: with one suite at weight 1 every model's interval is that suite's Wilson interval")
        print("        (the pooled Wilson interval this replaced, on the same data: I outside it for %s models at equal weights, "
              "%s at 90/5/5, %s at 5/90/5)" % (rr["old"].get("33/33/33"), rr["old"].get("90/5/5"), rr["old"].get("5/90/5")))

    # ---- H2: places in the matrices when families are collapsed
    print("H2 family switch: the matrices count every family once, like the integral table - second review, suggestion 5")
    plain = {x: {k: tuple(v) for k, v in got["cpos"][i].items()} for i, x in enumerate("ctr")}
    coll = {x: {k: tuple(v) for k, v in got["cpos"][3 + i].items()} for i, x in enumerate("ctr")}
    srv = {x: {r["k"]: r["pos"] for r in MT.rank_groups([{"k": k, "s": v} for k, v in SC[x].items()], lambda r: r["s"], lambda r: MD[r["k"]]["label"])}
           for x in "ctr"}
    check(plain == srv, "collapsedPos() without families is the tie-group ranking the server prints (master_table.rank_groups)")
    check(coll == {x: ref_collapsed_pos(SC[x], FAM) for x in "ctr"}, "collapsedPos() with families equals the Python reference in all three suites")
    cc, pc = coll["c"], plain["c"]
    check(pc["low"] == (16, 16) and cc["low"] == (13, 13),
          "coding: 'Low' is 16th among all rows and 13th with families collapsed - three hidden family rows stood above it (old: the matrix kept 16, the integral table recounted)")
    check(pc["top"] == (1, 5) == cc["top"] == cc["f2"] and pc["f1"] == (6, 8) and cc["f1"] == (5, 7) and pc["notext"] == (6, 8) and cc["notext"] == (6, 7),
          "a family is counted ONCE, by its best row: the family's best row shares 1-5 with the rows outside families; a weaker member "
          "is placed as the row standing for its family (5-7), and a row outside the family no longer counts that member (6-8 -> 6-7)")
    check(cc["g1"] == cc["g2"] == (12, 12) and pc["g1"] == pc["g2"] == (13, 14),
          "two tied members of one family do not make a tie group of two: each would be the family's one row (12)")
    agree = True
    for ci, x in ((9, "c"), (10, "t"), (11, "r")):
        for j in got["rows"][ci]:
            if j["ranked"] and (j["pos1"], j["pos2"]) != coll[x].get(j["k"]):
                agree = False
                print("   suite %s: %s is %s in the integral table and %s in the matrix" % (x, j["k"], (j["pos1"], j["pos2"]), coll[x].get(j["k"])))
    check(agree, "with one suite at weight 1 and families collapsed, the integral table and that suite's matrix give every shown row the SAME place "
                 "(old: the matrices kept the places among all rows, so the two tables of one page disagreed)")
    check(any((j["pos1"], j["pos2"]) != plain["c"].get(j["k"]) for j in got["rows"][9] if j["ranked"]),
          "(fixture: against the places among all rows, the collapsed integral table does differ)")

    R = {r["k"]: r for r in got["rows"][0]}
    check(R["a"]["pos1"] == R["b"]["pos1"] == R["c"]["pos1"] == R["wtf"]["pos1"] and R["a"]["pos2"] - R["a"]["pos1"] == 3,
          "four models with the same (30, 9, 9) are ONE group - 900 tok/s vs 5 tok/s changes nothing")
    grp = [r["label"] for r in got["rows"][0] if r["ranked"] and r["pos1"] == R["a"]["pos1"]]
    check(grp == ["Alpha", "beta", "delta", "WithWTF"], "inside the group: alphabetical, case-insensitive")
    check(R["wtf"]["I"] == R["a"]["I"], "5/5 on WTF does not move I")
    check(R["swap1"]["I"] == R["swap2"]["I"] and R["swap1"]["pos1"] == R["swap2"]["pos1"],
          "(32, 9, 10) and (32, 10, 9) tie exactly despite different float summation order")
    check(not R["codeonly"]["ranked"] and R["codeonly"]["I"] is None and not R["notext"]["ranked"],
          "a model without a weighted suite is unranked with no I (the old page: M = 0 and a place)")
    C = {r["k"]: r for r in got["rows"][2]}
    check(C["codeonly"]["ranked"] and C["codeonly"]["pos1"] == 1 and C["notext"]["ranked"],
          "... and becomes ranked when the missing suites carry zero weight")
    S = {r["k"]: r for r in got["rows"][3]}
    check(all(abs(S[k]["I"] - R[k]["I"]) < 1e-12 for k in S if S[k]["ranked"]),
          "removing other rows leaves every remaining I unchanged (the old percentile M moved)")
    drop = R["a"]["I"] - R["onept"]["I"]
    check(abs(drop - (1 / 3) * (0.1 - 1 / 32)) < 1e-9,
          "one reasoning point costs 1/30 of I, one coding point 1/96 - no cliff from where the crowd sits")
    F = {r["k"]: r for r in got["rows"][1]}
    check("f2" in F and "f1" not in F and "f3" not in F and F["f2"]["hidden"] == 2,
          "family collapse keeps the best row and says how many it hides (a better derivative beats the base)")
    check("g2" in F and "g1" not in F and F["g2"]["hidden"] == 1 and R["g1"]["pos1"] == R["g2"]["pos1"],
          "among equally scored rows the family's BASE model represents it, not whichever name sorts first")
    check("fam" in MD["f1"] and all(k in R for k in ("f1", "f2", "f3")), "default (no collapse) lists every family member")
    check(F["low"]["pos1"] == R["low"]["pos1"] - 2 and abs(F["low"]["I"] - R["low"]["I"]) < 1e-12,
          "collapsing moves the rows below a hidden row up; nobody's I changes")
    G, GA = got["fam"], got.get("famAll") or []
    check("famReps(st,uiMxAll)" in script, "the matrices' family collapse goes through famReps() (the function tested here), told whether the "
                                           "rows that do not fit are shown")
    check(len(G) == 4 and G[3] == {"rep": {"F": 1}, "cnt": {"F": 2}} and len(GA) == 4 and GA[0] == {"rep": {"F": 0}, "cnt": {"F": 3}}
          and GA[3] == {"rep": {"F": 2}, "cnt": {"F": 2}} and GA[1] == G[1] and GA[2] == G[2],
          "matrix collapse with the rows that do not fit shown (\"Показать и не помещающиеся\"): the family's best row stands for it even "
          "when it does not fit, and inside a tie the base model, whether it fits or not (old: a weaker row that fits stood in for "
          "the family while its best row was missing from the 'show all' table)")
    check(G[0] == {"rep": {"F": 3}, "cnt": {"F": 3}},
          "matrix collapse: best row that FITS the GPU budget, the base model inside a tie; a search miss is not counted")
    check(G[1] == {"rep": {"F": 0}, "cnt": {"F": 2}},
          "matrix collapse: nothing fits -> the best row; a base model in a WORSE position does not take over")
    check(G[2] == {"rep": {"F": 0, "G": 2}, "cnt": {"F": 2, "G": 1}},
          "matrix collapse: unranked rows are not a tie; families are collapsed separately")
    Q, QF, OLD = ({r["k"]: r for r in got["rows"][i]} for i in (6, 7, 8))
    check(OLD["c"]["pos1"] == 1 and R["c"]["pos1"] > 1, "(fixture: ranking only the rows a search leaves would print 'delta' as number 1)")
    check([k for k, r in Q.items() if r.get("shown")] == ["c"] and all((Q[k]["pos1"], Q[k]["pos2"]) == (R[k]["pos1"], R[k]["pos2"]) for k in R),
          "a name search only hides rows: the found model keeps the place it holds in the table (%d-%d, not 1)" % (R["c"]["pos1"], R["c"]["pos2"]))
    check(all(r.get("shown") is True for r in R.values()), "without a search every row is shown")
    # external audit 5.4, 2026-12-11: the overall table showed the family's best row (FamBest), which the search does not
    # match; now the family is shown by its best row the search matches (FamLow), at the place it would hold as the
    # family's only row, marked as such - and no other row moves
    gt = sum(1 for k, r in F.items() if k != "f2" and r["ranked"] and r["I"] > R["f3"]["I"])
    eq = sum(1 for k, r in F.items() if k != "f2" and r["ranked"] and r["I"] == R["f3"]["I"])
    check([k for k, r in QF.items() if r.get("shown")] == ["f3"] and "f2" not in QF and (QF["f3"]["pos1"], QF["f3"]["pos2"]) == (gt + 1, gt + 1 + eq)
          and QF["f3"].get("own") is True and QF["f3"]["hidden"] == 2 and sorted(QF["f3"]["members"]) == ["FamBase", "FamBest"]
          and all((QF[k]["pos1"], QF[k]["pos2"]) == (F[k]["pos1"], F[k]["pos2"]) for k in F if k != "f2"),
          "with families collapsed, a search that matches only a weaker member (FamLow) shows THAT member in the overall table, "
          "at its own place %d-%d (as the family's only row), marked own place, '+2'; every other row keeps its place (old: the "
          "family's best row FamBest, which the search does not match)" % (gt + 1, gt + 1 + eq))
    check("Object.keys(MD).filter(k=>MD[k].vram<=b);" in script and "res.rows.filter(r=>r.shown)" in script,
          "the page ranks the rows that fit the GPU budget and passes the search to computeIntegral only as a display filter")
    Z = {r["k"]: r for r in got["rows"][4]}
    check(abs(Z["top"]["I"] - 1.0) < 1e-9 and Z["codeonly"]["ranked"] is False, "all sliders at zero = equal weights")

    # The WHOLE inline script, run against a stub DOM with the fixture page's own data: this executes
    # buildIntegral() itself (the code that turns computeIntegral's rows into the table), which the
    # pure-function harness above cannot reach.
    stub = r"""
const els={};
function mk(id){return {id:id,value:'',checked:false,textContent:'',innerHTML:'',dataset:{},style:{},cells:[],
  classList:{toggle(){},add(){},remove(){},contains(){return false}},addEventListener(t,f){(this._h=this._h||{})[t]=f;},setAttribute(){},
  getAttribute(){return null},hasAttribute(){return false},querySelector(){return null},querySelectorAll(){return []},
  getBoundingClientRect(){return {height:0}},focus(){},scrollIntoView(){}};}
function el(id){return els[id]||(els[id]=mk(id));}
const fs=require('fs');const inp=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
// the three matrices as the script meets them: rows with data-v / data-m / data-f / data-b, the place in the
// first cell, the superscript places in span.xr, the family badge in span.fb, a class list
function mkRow(o){ const cl=new Set(),xr=o.xr===null?null:{textContent:o.xr},fb={textContent:'',title:''},ds={v:String(o.v),m:o.m};
  if(o.f) ds.f=o.f; if(o.b) ds.b='1'; if(o.nr) ds.nr='1';
  return {dataset:ds,cells:[{textContent:o.pos}],_cl:cl,_xr:xr,
    classList:{toggle(c,on){ if(on) cl.add(c); else cl.delete(c); },contains(c){return cl.has(c);}},
    querySelector(sel){ return sel==='.xr'?xr:(sel==='.fb'&&o.f)?fb:null; }}; }
const TABLES=Object.keys(inp.tables).map(sx=>{ const rows=inp.tables[sx].map(mkRow); return {dataset:{suite:sx},rows:rows,querySelectorAll(){return rows;}}; });
function snap(){ const o={}; TABLES.forEach(t=>{ o[t.dataset.suite]=t.rows.map(r=>[r.dataset.m,r.cells[0].textContent,r._xr?r._xr.textContent:null,r._cl.has('hid')]); }); return o; }
global.document={documentElement:mk('root'),getElementById:el,querySelectorAll(sel){return sel==='table[data-suite]'?TABLES:[];},querySelector(){return mk('q')},activeElement:null};
global.matchMedia=()=>({matches:false});global.addEventListener=()=>{};global.location={hash:''};global.requestAnimationFrame=f=>f();
el('mdata').textContent=inp.mdata;el('fdata').textContent=inp.fdata;
el('gb').value='48';el('wc').value='33';el('wt').value='33';el('wr').value='33';
// the family switch starts as the page's markup sets it (<input id="fam" checked>): collapsed by default
el('fam').checked=!!inp.famDefault;
"""
    tail = r"""
// the state the page opens in
const famDef=els.fam.checked, mDef=snap(), noteDef=els.famnote.textContent, btnDef=els.famall.textContent, integDef=els.ibody.innerHTML, cDef=els.icount.textContent;
els.fam.checked=false;render();
const all=els.ibody.innerHTML, c0=els.icount.textContent;
const m0=snap(), note0=els.famnote.textContent, btn0=els.famall.textContent;
els.fam.checked=true;render();
const m1=snap(), note1=els.famnote.textContent, integ1=els.ibody.innerHTML;
// H3: families collapsed, coding at weight 1 - first with every row fitting, then with the GPU-memory slider lowered
els.wc.value='100';els.wt.value='0';els.wr.value='0';render();
const cod48={integ:els.ibody.innerHTML,mat:snap().c,note:els.famnote.textContent};
els.gb.value='12';render();
const cod12={integ:els.ibody.innerHTML,mat:snap().c,note:els.famnote.textContent};
els.gb.value='48';els.wc.value='33';els.wt.value='33';els.wr.value='33';render();
const noteBack=els.famnote.textContent;
els.fam.checked=false;render();
const m2=snap(), note2=els.famnote.textContent;
els.gb.value='12';render();
const noteOff12=els.famnote.textContent;
els.gb.value='48';render();
els.q.value='zeta';render();
const one=els.ibody.innerHTML, c1=els.icount.textContent;
els.q.value='no-such-model';render();
const none=els.ibody.innerHTML;
// the search counter (live check of 2026-12-11): what the tables show, then what else matches and why no table shows it
const vis=()=>{ const o=new Set(); TABLES.forEach(t=>t.rows.forEach(r=>{ if(!r._cl.has('hid')&&!r._cl.has('hv')) o.add(r.dataset.m); })); return Array.from(o); };
const scs=[];
[['fam',false,'48'],['fam',true,'48'],['fam',true,'12'],['fam',false,'20'],['a',false,'12'],['a',true,'12'],['a',true,'48'],['a',false,'48']].forEach(c=>{
  els.q.value=c[0]; els.fam.checked=c[1]; els.gb.value=c[2]; render();
  scs.push({q:c[0],fam:c[1],gb:+c[2],text:els.scount.textContent,vis:vis(),integ:els.ibody.innerHTML}); });
uiLang='en'; els.q.value='fam'; els.fam.checked=true; els.gb.value='48'; render(); const scEn=els.scount.textContent; uiLang='ru';
els.q.value=''; render(); const scNone=els.scount.textContent;
els.fam.checked=false; els.gb.value='48';
// the visible button: one click shows every row, the next collapses again (its handler is what the page registered)
els.q.value='';els.fam.checked=true;render();
const hidden=()=>snap().c.filter(r=>r[3]).length;
const clicks=[[els.fam.checked,els.famall.textContent,hidden()]];
[0,1].forEach(()=>{ els.famall._h.click(); clicks.push([els.fam.checked,els.famall.textContent,hidden()]); });
console.log(JSON.stringify({all:all,one:one,none:none,c0:c0,c1:c1,m0:m0,m1:m1,m2:m2,note0:note0,note1:note1,note2:note2,integ1:integ1,
  cod48:cod48,cod12:cod12,noteBack:noteBack,noteOff12:noteOff12,
  famDef:famDef,mDef:mDef,noteDef:noteDef,btnDef:btnDef,btn0:btn0,integDef:integDef,cDef:cDef,clicks:clicks,
  scs:scs,scEn:scEn,scNone:scNone}));
"""
    sf = os.path.join(root, "page_stub.js")
    open(sf, "w", encoding="utf-8").write(stub + script + tail)
    mdata = re.search(r'<script id="mdata" type="application/json">(.*?)</script>', html, re.S).group(1)
    fdata = re.search(r'<script id="fdata" type="application/json">(.*?)</script>', html, re.S).group(1)
    inp = os.path.join(root, "page_stub.json")
    tables = matrix_rows(html)
    fam_default = re.search(r'<input type="checkbox" id="fam"( checked)?\s*/>', html)
    json.dump({"mdata": mdata, "fdata": fdata, "tables": tables, "famDefault": bool(fam_default and fam_default.group(1))},
              open(inp, "w", encoding="utf-8"))
    p = subprocess.run([node, sf, inp], capture_output=True, text=True, encoding="utf-8")
    if not check(p.returncode == 0, "the whole inline script runs against a stub DOM (render, buildIntegral) without throwing"):
        print(p.stderr[-2500:])
        return
    pg = json.loads(p.stdout)
    rowre = re.compile(r'<tr data-v="[^"]*" data-m="([^"]+)"[^>]*><td class="pos">([^<]*)</td>')
    full, one = dict(rowre.findall(pg["all"])), dict(rowre.findall(pg["one"]))
    nmod = len(mdata_of(html))
    check(len(full) == nmod and "–" in full.get("zeta", ""), "the integral table lists every model of the page (%d); zeta sits in a tie group (%s)" % (nmod, full.get("zeta")))
    check(list(one) == ["zeta"] and one["zeta"] == full["zeta"],
          "searching for 'zeta' leaves its row only, with the SAME place (%s) - the old page renumbered it to 1" % full.get("zeta"))
    check(pg["c1"].startswith(pg["c0"]) and "показано 1" in pg["c1"] and "Ничего не найдено" in pg["none"],
          "the counter keeps the size of the table and adds how many rows the search shows; no match gives the 'nothing found' line")
    # The search counter of the toolbar (live check of 2026-12-11: «найдено: 52» counted every match while the tables showed
    # 2 rows). The family 'Fam' is fam-base (20 GB) and fam-deriv (21 GB), and fam-base is its best row in every table.
    scs = pg.get("scs") or []
    by = {(s["q"], s["fam"], s["gb"]): s["text"] for s in scs}
    check(by.get(("fam", False, 48)) == "найдено: 2" and by.get(("fam", True, 48)) == "найдено: 1 (ещё 1 — в свёрнутых семействах)"
          and by.get(("fam", True, 12)) == "найдено: 0 (ещё 2 скрыты фильтром памяти)"
          and by.get(("fam", False, 20)) == "найдено: 1 (ещё 1 скрыта фильтром памяти)"
          and pg.get("scEn") == "found: 1 (1 more folded into families)" and pg.get("scNone") == "",
          "the search counter counts the models the tables show, and says apart how many more match but are hidden by the memory "
          "filter or folded into a family; in English too; empty without a search (old: every match, «найдено: 2» over one row): %s"
          % ([by.get(k) for k in (("fam", False, 48), ("fam", True, 48), ("fam", True, 12), ("fam", False, 20))] + [pg.get("scEn")],))
    pmd = mdata_of(html)
    sc_bad = []
    for s in scs:
        q = s["q"].lower()
        match = {r["m"] for t in tables.values() for r in t if q in pmd[r["m"]]["label"].lower()}
        own = {k for k in re.findall(r'<tr data-v="[^"]*" data-m="([^"]+)"', s["integ"]) if q in pmd[k]["label"].lower()}
        shown = set(s["vis"]) | own
        hid = match - shown
        mem = sum(1 for k in hid if pmd[k]["vram"] > s["gb"])
        want = "найдено: %d" % len(shown)
        hw = "скрыта" if mem % 10 == 1 and mem % 100 != 11 else "скрыты"
        parts = (["%d %s фильтром памяти" % (mem, hw)] if mem else []) + \
                (["%d — в свёрнутых семействах" % (len(hid) - mem)] if len(hid) - mem else [])
        want += (" (ещё %s)" % ", ".join(parts)) if parts else ""
        if not (shown <= match and s["text"] == want):
            sc_bad.append((s["q"], s["fam"], s["gb"], s["text"], want))
    check(len(scs) == 8 and not sc_bad and any("фильтром памяти" in s["text"] for s in scs if s["q"] == "a"),
          "... and in every setting tried (two searches, families collapsed and not, 12, 20 and 48 GB) its numbers are the rows the "
          "tables show (matrices, and the overall table by a model's own name), the matches that do not fit, and the rest%s"
          % ((": " + str(sc_bad[:2])) if sc_bad else ""))
    # ---- H2 through render(): the matrices of the fixture page with the family switch off, on, and off again
    PMD = mdata_of(html)
    pfam = {k: m["fam"] for k, m in PMD.items() if m.get("fam")}
    psc = {x: {k: m[x][0] / m[x][1] for k, m in PMD.items() if x in m} for x in "ctr"}
    want = {x: {k: pos_text(v) for k, v in ref_collapsed_pos(psc[x], pfam).items()} for x in "ctr"}
    printed = {x: {r["m"]: r["pos"] for r in tables[x]} for x in "ctr"}
    check(sorted(tables) == ["c", "r", "t"] and all(len(tables[x]) >= 19 for x in "ctr") and pfam,
          "(fixture: the stub page holds the three matrices of the built page, %d rows, and one family)" % sum(len(v) for v in tables.values()))
    check(pg["m0"] == {x: [[r["m"], r["pos"], r["xr"], False] for r in tables[x]] for x in "ctr"} and pg["note0"] == "",
          "switch off: every matrix row shows the place and the superscript places the server printed; no row is hidden")
    ok_pos = ok_xr = True
    moved = 0
    for x in "ctr":
        for (m, pos, xr, hid), r in zip(pg["m1"][x], tables[x]):
            exp = want[x].get(m, r["pos"])                           # a suite run in part keeps its dash
            ok_pos = ok_pos and pos == exp
            moved += pos != r["pos"]
            if r["xr"] is not None:
                exp_xr = ", ".join("%s:%s" % (l, want[l][m]) for l in "ctr" if l != x and m in want[l])
                ok_xr = ok_xr and xr == exp_xr
    check(ok_pos and moved > 0,
          "switch ON: the № column of all three matrices shows the places with every family counted once (%d rows changed) - "
          "old: the matrices kept the places among all rows while the integral table recounted" % moved)
    check(ok_xr, "... and so do the superscript places of the other suites next to every model name")
    hid = {x: [m for m, _, _, h in pg["m1"][x] if h] for x in "ctr"}
    check(all(hid[x] == ["fam-deriv"] for x in "ctr") and "семейства свёрнуты" in pg["note1"],
          "... the family's other row is hidden in each matrix, and a line on the page says that the families are collapsed")
    irow = dict(rowre.findall(pg["integ1"]))
    lone = [m for m in irow if m not in pfam and all(m in want[x] for x in "ctr")]
    check("fam-deriv" not in irow and "fam-base" in irow and len(lone) > 5, "(the integral table collapses the same family)")
    check(pg["m2"] == pg["m0"] and pg["note2"] == "", "switch off again: the places among all rows are back, exactly as printed")
    # ---- the page OPENS with the families collapsed (third report, question 12)
    check(fam_default is not None and fam_default.group(1) is not None and pg.get("famDef") is True,
          "the family switch is ON in the page's markup (<input id='fam' checked>): the page opens with families collapsed "
          "(old: off by default - 27 rows of one model family stood in every table until the reader found the checkbox)")
    check(pg.get("mDef") == pg["m1"] and pg.get("noteDef") == pg["note1"] and pg.get("integDef") == pg["integ1"] and pg.get("mDef") != pg["m0"],
          "... and that opening state IS the collapsed state: the same places in the three matrices, the same integral table, the same line "
          "next to the switch as after switching it on by hand")
    n_hid = len(pfam) - len(set(pfam.values()))
    # "family rows", not "derivatives": a family can hold its upstream model twice (run on two engines)
    check(pg.get("btnDef") == "Показать все строки (%d), включая свёрнутые строки семейств (%d)" % (len(PMD), n_hid)
          and pg.get("btn0") == "Свернуть семейства: скрыть строки семейств (%d)" % n_hid and 'id="famall"' in html,
          "a visible button next to the switch says what a click does, with the numbers of this page: 'show all %d rows, including the "
          "%d folded family rows' while collapsed, 'collapse' while every row is shown" % (len(PMD), n_hid))
    ck = pg.get("clicks") or [[None, "", -1]] * 3
    check([c[0] for c in ck] == [True, False, True] and ck[0][2] == n_hid and ck[1][2] == 0 and ck[2][2] == n_hid and ck[1][1] == pg.get("btn0") and ck[2][1] == pg.get("btnDef"),
          "clicking the button shows every row (no row hidden), clicking again collapses the families (%d hidden): one switch, two handles" % n_hid)
    check(printed["c"]["partial"] == "—" and dict((m, p) for m, p, _, _ in pg["m1"]["c"])["partial"] == "—",
          "a suite run in part has no place with the switch on either")
    # ---- H3: what the line next to the switch says when the GPU-memory slider is lowered (repair after the review)
    print("H3 family switch and the GPU-memory slider: the page says when the matrices and the integral table can differ")
    fnote = got.get("fnote")
    base_note = "семейства свёрнуты: места во всех таблицах считают каждое семейство один раз"
    check(isinstance(fnote, list) and fnote[0] == "" and fnote[1] == "" and fnote[2] == base_note and fnote[3].startswith(base_note + ". ")
          and "даже если она не помещается в выбранную память" in fnote[3]
          and "интегральная таблица считает места только среди помещающихся строк" in fnote[3] and "могут различаться" in fnote[3],
          "famNote(): nothing with the switch off; 'families collapsed' with it on; and, while some rows do not fit the memory setting, "
          "also that a family stands by its best row in the matrices although the integral table counts only rows that fit "
          "(old: one fixed sentence, 'places in all tables count each family once')")
    c48, c12 = pg.get("cod48") or {}, pg.get("cod12") or {}
    i48, i12 = dict(rowre.findall(c48.get("integ", ""))), dict(rowre.findall(c12.get("integ", "")))
    mat48, mat12 = ({m: p for m, p, _, _ in (c.get("mat") or [])} for c in (c48, c12))
    check(len(i48) > 10 and all(i48[m] == mat48.get(m) for m in i48 if i48[m] != "—") and c48.get("note") == base_note and pg.get("note1") == base_note,
          "every row fits (48 GB), families collapsed, coding at weight 1: the integral table and the coding matrix print the same place "
          "for all %d rows, and the line says only that families are collapsed" % len(i48))
    differ = sorted(m for m in i12 if i12[m] != "—" and i12[m] != mat12.get(m))
    check(0 < len(i12) < len(i48) and differ and mat12 == mat48,
          "slider at 12 GB: the integral table ranks only the %d rows that fit, the matrix keeps the places counted over every row and "
          "family - %d of those rows now carry two different places on one page (%s: %s in the integral table, %s in the matrix)"
          % (len(i12), len(differ), differ[0] if differ else "-", i12.get(differ[0]) if differ else "-", mat12.get(differ[0]) if differ else "-"))
    check(fnote is not None and c12.get("note") == fnote[3] and pg.get("noteBack") == base_note and pg.get("noteOff12") == "",
          "... and exactly then the line next to the switch says so; back at 48 GB it is the short line again, and with the switch off there is none "
          "(old: the page said 'places in all tables count each family once' while the two tables disagreed)")
    dv = dict(re.findall(r'data-m="([^"]+)".*?<td class="etk">(.*?)</td></tr>', pg["all"]))
    check('<span class="dv"' in dv.get("devone", "") and ">1к<" in dv.get("devone", "") and ">1–2к<" in dv.get("devmix", "")
          and '<span class="dv"' not in dv.get("alpha", "x"),
          "the integral table shows the same placement tags next to tok/s (1к, 1–2к; none where nothing was recorded)")

    # ---- H4: the row that stands for a collapsed family, its place and its tip agree in every mode (fifth review): the
    # published page at 16 GB with "Показать и не помещающиеся" hid the family's best row (17 GB) and showed a weaker row
    # (29/32) in its place, under the tip "показана лучшая". The whole page script again, on the fixture page with its
    # family's best row moved above the memory setting, and the toolbar button pressed through the page's own click handler.
    print("H4 a collapsed family in 'show those that do not fit' and 'only those that fit', families collapsed and open")
    md4 = json.loads(mdata)
    cut = max(m["vram"] for m in md4.values())
    md4["fam-base"]["vram"] = cut + 1                     # the best row of the family no longer fits; its weaker row does
    tables4 = {x: [dict(r, v=(cut + 1) if r["m"] == "fam-base" else r["v"]) for r in rows] for x, rows in tables.items()}
    tail4 = r"""
function snapF(){ const o={}; TABLES.forEach(t=>{ o[t.dataset.suite]=t.rows.filter(r=>r.dataset.f).map(r=>{ const fb=r.querySelector('.fb');
  return {m:r.dataset.m,pos:r.cells[0].textContent,hid:r._cl.has('hid'),hv:r._cl.has('hv'),dim:r._cl.has('dim'),mark:fb?fb.textContent:'',tip:fb?fb.title:''}; }); }); return o; }
const mxall={target:{closest:s=>s==='#mxall'?{}:null}};
els.q.value='';els.fam.checked=true;els.gb.value=String(inp.cut);render();
const fit=snapF(),stFit=els.mxstat.textContent;
els['tab-results']._h.click(mxall);
const all=snapF(),stAll=els.mxstat.textContent;
els.fam.checked=false;render();
const allOpen=snapF(),stAllOpen=els.mxstat.textContent;
els['tab-results']._h.click(mxall);
const fitOpen=snapF();
console.log(JSON.stringify({fit:fit,all:all,allOpen:allOpen,fitOpen:fitOpen,stFit:stFit,stAll:stAll,stAllOpen:stAllOpen}));
"""
    sf4, inp4 = os.path.join(root, "page_stub4.js"), os.path.join(root, "page_stub4.json")
    open(sf4, "w", encoding="utf-8").write(stub + script + tail4)
    json.dump({"mdata": json.dumps(md4), "fdata": fdata, "tables": tables4, "famDefault": True, "cut": cut},
              open(inp4, "w", encoding="utf-8"))
    p = subprocess.run([node, sf4, inp4], capture_output=True, text=True, encoding="utf-8")
    if not check(p.returncode == 0, "the page script runs the four states of the family case against the stub DOM"):
        print(p.stderr[-2500:])
        return
    h4 = json.loads(p.stdout)
    by = lambda st, x: {r["m"]: r for r in h4[st][x]}
    server = {x: {r["m"]: r["pos"] for r in tables[x]} for x in "ctr"}
    fc, ac = by("fit", "c"), by("all", "c")
    check(want["c"]["fam-base"] != want["c"]["fam-deriv"] and ac["fam-base"]["dim"] and not ac["fam-base"]["hid"] and not ac["fam-base"]["hv"]
          and ac["fam-base"]["pos"] == want["c"]["fam-base"] and ac["fam-deriv"]["hid"] and ac["fam-base"]["mark"] == "+1"
          and "показана лучшая" in ac["fam-base"]["tip"] and "ещё 1 строка свёрнута" in ac["fam-base"]["tip"],
          "'show those that do not fit', families collapsed: the family's best row (%s, grey: it does not fit) stands for the family at "
          "the family's place %s, with '+1' and the tip «%s»; the weaker row is folded (old: the weaker row stood there under the "
          "tip «показана лучшая»)" % ("fam-base", want["c"]["fam-base"], ac["fam-base"]["tip"]))
    check(fc["fam-base"]["hv"] and not fc["fam-deriv"]["hid"] and not fc["fam-deriv"]["hv"] and fc["fam-deriv"]["pos"] == want["c"]["fam-deriv"]
          and fc["fam-deriv"]["mark"] == "семейство: своё место" and "скрыта фильтром" in fc["fam-deriv"]["tip"]
          and "показана лучшая" not in fc["fam-deriv"]["tip"],
          "'only those that fit', families collapsed: the weaker row that fits stands in at its own place %s, marked «семейство: своё "
          "место», and its tip says the best row is hidden by a filter" % want["c"]["fam-deriv"])
    ok_inv, why = True, []
    for st in ("fit", "all", "allOpen", "fitOpen"):
        for x in "ctr":
            rows = h4[st][x]
            best = rows[0]
            for r in rows:
                if r["hid"] or r["hv"]:
                    continue
                if st.endswith("Open"):
                    good = r["pos"] == server[x][r["m"]] and not r["mark"] and not r["tip"]
                else:
                    at_best = server[x][r["m"]] == server[x][best["m"]]
                    good = (r["pos"] == want[x][r["m"]]
                            and (at_best or "своё место" in r["mark"]) and not (at_best and "своё место" in r["mark"])
                            and not ("показана лучшая" in r["tip"] and not at_best))
                if not good:
                    ok_inv = False
                    why.append((st, x, r["m"], r["pos"], r["mark"]))
            shown = [r for r in rows if not r["hid"] and not r["hv"]]
            if st in ("fit", "all") and len(shown) > 1:
                ok_inv = False
                why.append((st, x, "two rows of one collapsed family"))
            if st == "all" and not (shown and server[x][shown[0]["m"]] == server[x][best["m"]]):
                ok_inv = False
                why.append((st, x, "the family's best row (or a tie of it) is not the row shown"))
    check(ok_inv, "in every state (fit / show all, families collapsed / open) and every matrix the shown row, its place and its tip "
                  "agree: a row at the best row's place carries no «своё место», a row elsewhere carries it, only a row at the best "
                  "row's place says «показана лучшая», with families open no mark and the server's places%s" % (": NOT %s" % why[:4] if why else ""))
    check("каждое семейство — один раз" in h4["stAll"] and "каждое семейство" not in h4["stAllOpen"]
          and h4["stAll"].startswith("Показаны все ") and h4["stFit"].startswith("Показаны помещающиеся"),
          "the status line of 'show all' says that each family counts once while families are collapsed, and not when they are open: «%s»"
          % h4["stAll"])
    # external audit 5.4.a, 2026-12-11: the line above the overall table said "places among all models of the table, including
    # those that do not fit" and "showing all N models" - neither is true of the overall table, which ranks only rows that fit
    check("В трёх матрицах места — среди всех моделей таблицы" in h4["stFit"] and "общий балл ранжирует только помещающиеся" in h4["stFit"]
          and "Это — в трёх матрицах: общий балл и сейчас ранжирует и показывает только помещающиеся" in h4["stAll"]
          and "Места — среди всех" not in h4["stFit"],
          "the status line says what it is about: places among all models in the THREE MATRICES, while the overall score ranks only "
          "the models that fit - with the button pressed too (old: «Места — среди всех моделей таблицы» right above the overall "
          "table, which never counts a model that does not fit)")
    test_audit_page(root, script, pure, stub, node, html)


def test_audit_page(root, script, pure, stub, node, html):
    """External audit 5.4 (2026-12-11): the page's toolbar, the overall table under a search, the weights, the family
    mark of a row without a place, and the score below the axis of the first screen."""
    print("H5 external audit 5.4: words of the toolbar, the overall table under a search, the weights, marks")
    import page_strings as PSTR
    # 5.4.c: every word the page script is given is used by it (old: mxall_on was given and never used)
    dyn = set(re.findall(r"'(\w+_)'\+", script))
    unused = [k for k in PSTR.JS_KEYS if ("'%s'" % k) not in script and not any(k.startswith(d) for d in dyn)]
    check(not unused and "mxall_on" not in PSTR.STRINGS,
          "every key the page script is given (page_strings.JS_KEYS) is named in the script, literally or by a prefix the "
          "script completes ('sfx_'+mode ...); the dead label mxall_on is gone - the button keeps one label and says its state "
          "by aria-pressed (unused: %s)" % unused)
    # 5.4.d, 5.4.g: pure functions under node
    hf = os.path.join(root, "audit54.js")
    open(hf, "w", encoding="utf-8").write(pure + """
console.log(JSON.stringify({
  weak:[famWeaker({pos:'7'},{pos:'3'}),famWeaker({pos:'—'},{pos:'3'}),famWeaker({pos:'3'},{pos:'3'}),famWeaker(null,{pos:'3'})],
  wk:[whisker({lo:0.5,hi:0.7,I:0.55}),whisker({lo:0.55,hi:0.8,I:0.7}),whisker({lo:0.7,hi:0.9,I:0.8})]}));
""")
    p = subprocess.run([node, hf], capture_output=True, text=True, encoding="utf-8")
    a5 = json.loads(p.stdout) if p.returncode == 0 else {}
    if p.returncode != 0:
        print(p.stderr[-1500:])
    check(a5.get("weak") == [True, False, False, False] and "weaker=mine&&famWeaker(s,bs)" in script,
          "a family's row in a matrix is marked «своё место» only when it HAS a place that differs from the best row's: a row "
          "without a place ('—') is never marked (old: '—' differs from any place, and was marked)")
    wk = a5.get("wk") or ["", "", ""]
    check('<span class="dt clip" style' in wk[0] and '<span class="wk clip"' in wk[0] and '<span class="dt" style' in wk[1]
          and '<span class="wk clip"' in wk[1] and "clip" not in wk[2] and ".trk .dt.clip{" in html,
          "the first screen's interval: a score below the axis' 0.6, drawn at its edge, is marked (a hollow dot, class clip) as "
          "the whisker below 0.6 is (old: the dot sat at 0.600 unmarked); a score above 0.6 is not")
    # 5.4.b, 5.4.e, 5.4.f: the whole script against the stub DOM, on the fixture page
    tail = r"""
const out={};
els.fam.checked=true;els.gb.value='12';els.q.value='fam';render();
els['tab-results']._h.click({target:{closest:s=>s==='#mxall'?{}:null}});
out.memOnly=els.ibody.innerHTML; out.memCount=els.scount.textContent;
els['tab-results']._h.click({target:{closest:s=>s==='#mxall'?{}:null}});
els.q.value='no-such-model';render(); out.none=els.ibody.innerHTML;
els.gb.value='48';els.q.value='';render(); out.plain=els.ibody.innerHTML;
els.q.value='fam-deriv';render(); out.deriv=els.ibody.innerHTML; out.derivCount=els.scount.textContent;
els.q.value='fam';render();
els.scount.textContent='STALE'; els.wc.value='90'; els.wc._h.input(); out.afterW=els.scount.textContent; out.integW=els.ibody.innerHTML;
render(); out.afterR=els.scount.textContent;
console.log(JSON.stringify(out));
"""
    sf, inp = os.path.join(root, "page_stub5.js"), os.path.join(root, "page_stub5.json")
    open(sf, "w", encoding="utf-8").write(stub + script + tail)
    mdata = re.search(r'<script id="mdata" type="application/json">(.*?)</script>', html, re.S).group(1)
    fdata = re.search(r'<script id="fdata" type="application/json">(.*?)</script>', html, re.S).group(1)
    json.dump({"mdata": mdata, "fdata": fdata, "tables": matrix_rows(html), "famDefault": True}, open(inp, "w", encoding="utf-8"))
    p = subprocess.run([node, sf, inp], capture_output=True, text=True, encoding="utf-8")
    if not check(p.returncode == 0, "the page script runs the audit's cases against the stub DOM"):
        print(p.stderr[-2500:])
        return
    o = json.loads(p.stdout)
    check("Поиск находит только модели, которые не помещаются в 12" in o["memOnly"] and "Ничего не найдено" not in o["memOnly"]
          and "Ничего не найдено под текущие фильтры" in o["none"],
          "a search that matches only models that do not fit (fam, 12 GB, 'show those that do not fit' pressed): the empty overall "
          "table says the models do not fit and that the overall score ranks only those that fit, next to «%s» (old: «Ничего не "
          "найдено» under a counter that found them); a search that matches nothing still says «Ничего не найдено»" % o["memCount"])
    rowre = re.compile(r'<tr data-v="[^"]*" data-m="([^"]+)"[^>]*><td class="pos">([^<]*)</td><th scope="row" class="ml">(.*?)</th>')
    plain = {m: (pos, th) for m, pos, th in rowre.findall(o["plain"])}
    deriv = {m: (pos, th) for m, pos, th in rowre.findall(o["deriv"])}
    d_own = "fam-deriv" in deriv and plain.get("fam-base", ("",))[0] != deriv["fam-deriv"][0]
    check(list(deriv) == ["fam-deriv"] and "fam-base" in plain and "fam-deriv" not in plain and "+1" in deriv["fam-deriv"][1]
          and (("своё место" in deriv["fam-deriv"][1]) == d_own) and o["derivCount"] == "найдено: 1",
          "families collapsed, a search for the family's weaker row: the overall table shows that row (%s), with '+1'%s - not the "
          "family's best row, which the search does not match; the counter says 1" % (deriv.get("fam-deriv", ("-",))[0],
                                                                                    " and «своё место»" if d_own else ""))
    check(o["afterW"] != "STALE" and o["afterW"] == o["afterR"] and o["afterW"].startswith("найдено: "),
          "moving a weight re-runs the page's render(): the search counter is written again with the overall table, and reads as "
          "after a full render (old: the handler rebuilt the overall table only; the counter kept what it said)")


# ============================================================================== T (the summary of METHODOLOGY 4.5)

def test_summary(root, data, code, out, html):
    """summary_table.py: the post-fix summary of the published tables is DERIVED and checked.

    Second review, finding 5: section 4.1 of the document measures the protocol with the pre-audit
    graders, and its figures (WTF 10 passes, Qwen4 9/10 in text, tier 48-53) stood uncorrected next
    to a published table that says otherwise. Section 4.5 is now a block this script writes; the
    first half pins the script on the fixture, the last check compares the real document with the
    real published data.
    """
    print("T  summary_table.py: METHODOLOGY.md 4.5 is derived from the data and checked against it")
    st = os.path.join(BENCH, "summary_table.py")
    cells = os.path.join(out, MT.CELLS_NAME)
    args = [st, "--data-dir", data, "--code-dir", code, "--cells", cells, "--controls", "alpha,beta,nosuch"]
    p = run(args + ["--json"])
    try:
        res = json.loads(p.stdout)
    except ValueError:
        res = {}
        print("   summary_table.py --json: exit %s, stderr %r" % (p.returncode, p.stderr[-800:]))
    MD = mdata_of(html)
    page = {k: {x: v[x] for x in "ctr" if x in v} for k, v in MD.items()}
    check(p.returncode == 0 and res.get("models") == page and len(page) >= 20,
          "every model's suite scores are the ones in the page's own data block (%d models): one set of functions, two readers" % len(page))
    S = res.get("suites", {})
    n_c = sum(1 for v in MD.values() if "c" in v)
    check(S.get("c", {}).get("models") == n_c + 1 and S.get("c", {}).get("ranked") == n_c and S.get("c", {}).get("tasks") == 32
          and S.get("t", {}).get("tasks") == 2 and S.get("r", {}).get("groups", [[0, 0]])[0][0] == 2,
          "per suite: models with a row (the half-run 'partial' included), models ranked, the score groups from the top")
    passed_c = sum(v["c"][0] for v in MD.values() if "c" in v) + 20
    check(abs(S.get("c", {}).get("passed", 0) - passed_c) < 1e-9 and S.get("c", {}).get("attempted") == 32 * n_c + 20,
          "passed cells are counted over every row of the suite, a suite run in part included (%d of %d)" % (passed_c, 32 * n_c + 20))
    w = res.get("wtf", {})
    check(w.get("models") == 2 and w.get("passes") == 1 and w.get("passers") == [["alpha", 1, 5]] and w.get("by_attempted") == [[5, 1], [2, 1]],
          "WTF: two models were given it (one all five tasks, one two), one pass - its own count")
    I = res.get("integral", {})
    ranked = [k for k, v in MD.items() if all(x in v for x in "ctr")]
    check(I.get("rows") == len(MD) and I.get("ranked") == len(ranked) and I.get("unranked") == len(MD) - len(ranked)
          and abs((I.get("top") or {}).get("I", 0) - 1.0) < 1e-12,
          "the integral table at equal weights: rows, ranked rows, rows without a place, the best I")
    C = {c["k"]: c for c in res.get("controls", [])}
    b = C.get("beta", {})
    ref = MT.integral_interval([(1 / 3, 31, 32), (1 / 3, 2, 2), (1 / 3, 1, 2)])
    check(list(C) == ["alpha", "beta", "nosuch"] and C.get("nosuch", {}).get("missing") is True
          and (b.get("c") or {}).get("passes") == 31 and (b.get("r") or {}).get("passes") == 1 and (b.get("r") or {}).get("n") == 2
          and b.get("I") is not None and all(abs(x - y) < 1e-12 for x, y in zip((b["I"], b["lo"], b["hi"]), ref)),
          "control models: score and tie group per suite, I with the interval of I itself (master_table.integral_interval); "
          "a control that is not in the tables is listed as such")
    p = run(args + ["--markdown"])
    blk = p.stdout.strip().splitlines()
    check(p.returncode == 0 and len(blk) > 10 and blk[0].startswith("<!-- summary_table.py: begin") and blk[-1] == "<!-- summary_table.py: end -->"
          and any(ln.startswith("| Coding (32 tasks) | %d | %d |" % (n_c + 1, n_c)) for ln in blk)
          and any("| alpha | 32/32 (" in ln for ln in blk) and any(ln.startswith("| nosuch | not in the tables") for ln in blk)
          and any(ln.startswith("WTF (5 tasks counted; never part of a score): 2 models were given it") and "1 pass in total (alpha 1/5)" in ln for ln in blk),
          "--markdown prints the block of METHODOLOGY.md 4.5 between its two marker lines")
    stamp = json.load(open(cells, encoding="utf-8"))
    check(any(("written %s under" % stamp["generated"][:10]) in ln for ln in blk)
          and not any(stamp["generated"][10:] in ln for ln in blk)
          and any(("`%s`" % stamp["grader"][:12]) in ln for ln in blk),
          "the block says which grading run it describes: the day (no time of day) and grader fingerprint of the cells file")
    doc = os.path.join(root, "summary_doc.md")
    body = "# doc\n\nbefore\n\n### 4.5\n\n" + "\n".join(blk) + "\n\nafter\n"

    def checked(text, extra=()):
        open(doc, "w", encoding="utf-8").write(text)
        return run(args + ["--check-doc", doc] + list(extra))

    p = checked(body)
    check(p.returncode == 0 and "summary OK" in p.stderr and not p.stdout.strip(), "--check-doc: a document that prints this block passes")
    row_c = next(ln for ln in blk if ln.startswith("| Coding (32 tasks) |"))
    p = checked(body.replace(row_c, row_c.replace("| %d | %d |" % (n_c + 1, n_c), "| %d | %d |" % (n_c + 2, n_c))))
    check(p.returncode == 1 and "SUMMARY DIFFERS" in p.stderr and "the data gives" in p.stderr and row_c in p.stderr and "summary OK" not in p.stderr,
          "--check-doc: one stale number is exit code 1, with the line the document prints and the line the data gives")
    p = checked(body.replace("1 pass in total (alpha 1/5)", "10 passes in total"))
    check(p.returncode == 1 and "10 passes in total" in p.stderr, "... also in a sentence (the pre-audit 'WTF: 10 passes' kind of figure)")
    p = checked("# doc\n\nno block here\n")
    check(p.returncode == 1 and "holds no summary block" in p.stderr, "--check-doc: a document without the block fails (a deleted block is not a passed check)")
    # ---- repair after the review of 2026-12-07: the options of the two derived blocks in ONE command. A history option
    #      made main() return before the summary was looked at: `--check-doc --check-history` ended with 0 on a stale 4.5.
    import summary_table as ST
    ver = scoring.PROTOCOL_VERSION
    both = body + "\n### 3.1\n\n" + "\n".join(ST.history_block()) + "\n"
    stale_sum = both.replace(row_c, row_c.replace("| %d | %d |" % (n_c + 1, n_c), "| %d | %d |" % (n_c + 2, n_c)))
    stale_hist = both.replace("| `%s` (current) |" % ver, "| `v9.9` (current) |")
    open(doc, "w", encoding="utf-8").write(stale_sum)
    p1 = run(args + ["--check-doc", doc, "--check-history", doc])
    p2 = run(args + ["--check-history", doc, "--check-doc", doc])
    check(stale_sum != both and all(p.returncode == 1 and "SUMMARY DIFFERS" in p.stderr and "protocol history OK" in p.stderr
                                    and "summary OK" not in p.stderr for p in (p1, p2)),
          "--check-doc together with --check-history, in either order, on a document whose 4.5 block is stale and whose history is "
          "right: exit code 1, the summary is reported as different (old: only 'protocol history OK' and exit code 0 - the summary "
          "was never compared; exit codes now %s and %s)" % (p1.returncode, p2.returncode))
    open(doc, "w", encoding="utf-8").write(stale_hist)
    p = run(args + ["--check-doc", doc, "--check-history", doc])
    check(stale_hist != both and p.returncode == 1 and "PROTOCOL HISTORY DIFFERS" in p.stderr and "summary OK" in p.stderr,
          "... the other way round - the history stale, the summary right - is exit code 1 as well, and each block is reported")
    open(doc, "w", encoding="utf-8").write(both)
    p = run(args + ["--check-doc", doc, "--check-history", doc])
    check(p.returncode == 0 and "protocol history OK" in p.stderr and "summary OK" in p.stderr and not p.stdout.strip(),
          "... and with both blocks right the one command ends with 0 and says so of each")
    open(doc, "w", encoding="utf-8").write(stale_sum.replace("| `%s` (current) |" % ver, "| `v9.9` (current) |"))
    p = run(args + ["--update-doc", doc, "--update-history", doc])
    check(p.returncode == 0 and open(doc, encoding="utf-8").read() == both,
          "--update-doc together with --update-history rewrites both blocks (old: the history only)")
    p = run([st, "--data-dir", os.path.join(root, "no_such_directory"), "--check-history", doc])
    check(p.returncode == 0 and "protocol history OK" in p.stderr,
          "a history option on its own still reads no data: it works with a data directory that does not exist")
    stale_doc = body.replace(row_c, row_c.replace("| %d | %d |" % (n_c + 1, n_c), "| 999 | 999 |"))
    open(doc, "w", encoding="utf-8").write(stale_doc)
    p = run(args + ["--update-doc", doc])
    after = open(doc, encoding="utf-8").read()
    check(p.returncode == 0 and "replaced" in p.stderr and after == body,
          "--update-doc puts the current block into the document in one command and touches nothing outside the two marker lines")
    p = run(args + ["--update-doc", doc])
    check(p.returncode == 0 and "already current" in p.stderr and open(doc, encoding="utf-8").read() == body, "... and is a no-op on a current document")
    open(doc, "w", encoding="utf-8").write("# doc\n\nno block here\n")
    p = run(args + ["--update-doc", doc])
    check(p.returncode == 2 and "holds no summary block" in p.stderr and open(doc, encoding="utf-8").read() == "# doc\n\nno block here\n",
          "--update-doc on a document without the marker lines changes nothing and says where they belong")
    # a cells file that no longer matches the corpus: still summarised (it is what the page was built from), with a note
    rf = os.path.join(data, "results_new.jsonl")
    keep, stt = open(rf, "rb").read(), os.stat(rf)
    with open(rf, "ab") as fh:
        fh.write(b"\n")
    p = checked(body)
    open(rf, "wb").write(keep)
    os.utime(rf, ns=(stt.st_atime_ns, stt.st_mtime_ns))
    check(p.returncode == 0 and "NOTE" in p.stderr and "STALE" in p.stderr and "summary OK" in p.stderr,
          "a cells file that is stale against the corpus is summarised with a NOTE on stderr: the block describes the published table")
    # ---- T2: which grader change fails the check (repair after the review: the document said "a change to a grader")
    def edited(name):
        """--check-doc with one grader of the fixture changed by a comment line; the file is put back."""
        gp = os.path.join(code, name)
        keep_g, st_g = open(gp, "rb").read(), os.stat(gp)
        with open(gp, "ab") as fh:
            fh.write(b"# a comment added after the block was written\n")
        try:
            return checked(body)
        finally:
            open(gp, "wb").write(keep_g)
            os.utime(gp, ns=(st_g.st_atime_ns, st_g.st_mtime_ns))
    p = edited("grader.py")
    check(p.returncode == 0 and "summary OK" in p.stderr and "NOTE" in p.stderr and "STALE" in p.stderr and "SUMMARY DIFFERS" not in p.stderr,
          "a change to the CODING grader alone does not fail --check-doc: the block's coding fingerprint is the one stored in the cells "
          "file, and the cells are reported as stale in a NOTE until master_table.py is run again")
    for name, word in (("grader_text.py", "text"), ("grader_reason.py", "reasoning")):
        p = edited(name)
        check(p.returncode == 1 and "SUMMARY DIFFERS" in p.stderr and "graded by the graders of fingerprint" in p.stderr and "summary OK" not in p.stderr,
              "a change to the %s grader does fail it (exit code 1): its fingerprint in the block is computed from the current source" % word)
    p = checked(body)
    check(p.returncode == 0 and "summary OK" in p.stderr and "NOTE" not in p.stderr, "(graders restored: the check passes again, without a note)")
    if os.path.exists(DOC):
        flat_doc = re.sub(r"\s+", " ", open(DOC, encoding="utf-8").read())
        check("or a change to a grader the check fails" not in flat_doc
              and "or a change to the text or reasoning grader or to a module they import, the check fails until the block is regenerated" in flat_doc
              and "A change to the coding grader alone does not fail it" in flat_doc,
              "METHODOLOGY.md 4.5 says the same: a new grading run or a changed text / reasoning grader fails the check, a changed coding "
              "grader alone is a note (old: 'a change to a grader' fails it - not true of the coding grader)")
    blob = json.load(open(cells, encoding="utf-8"))
    blob["stats"]["crashed"] = [["alpha", BASE_IDS[0], "boom"]]
    ccells = os.path.join(root, "summary_crashed.json")
    json.dump(blob, open(ccells, "w", encoding="utf-8"))
    p = run([st, "--data-dir", data, "--code-dir", code, "--cells", ccells, "--markdown"])
    check(p.returncode == 2 and "crashed" in p.stderr and not p.stdout.strip(), "cells that record a grader crash are not summarised (exit code 2)")
    tf = os.path.join(data, "results_text.jsonl")
    keep = open(tf, "rb").read()
    with open(tf, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row("alpha", "x1", "PASS", tier="text", sample=1, budget=16000)) + chr(10))
    p = run(args + ["--markdown"])
    open(tf, "wb").write(keep)
    check(p.returncode == 2 and "sample index" in p.stderr and "Traceback" not in p.stderr and not p.stdout.strip(),
          "a text row with a sample index stops the summary as it stops the page build (exit code 2, a message, no traceback)")
    with open(tf, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row("alpha", "x1", "PASS", tier="text", ev=50, budget=-1)) + chr(10))
    p = run(args + ["--markdown"])
    open(tf, "wb").write(keep)
    check(p.returncode == 2 and "meta.num_predict = -1" in p.stderr and "Traceback" not in p.stderr and not p.stdout.strip(),
          "... and so does a text row that records the token budget -1 (fourth review, 2026-12-08: exit code 2, the field and the value named)")
    src = re.sub(r'""".*?"""', "", open(st, encoding="utf-8").read(), flags=re.S)
    check(all(f in src for f in ("MT.load_cells(", "MT.load_rows(", "MT.score_rows(", "MT.summarize(", "MT.rank_groups(", "MT.integral_interval(",
                                 "MT.canon_key(", "MT.make_grade("))
          and "benchmark_combined" not in src,
          "summary_table.py computes through the functions the page is built with and reads nothing from the built page")

    # ---- the real thing: METHODOLOGY.md 4.5 against the published data
    if not os.path.exists(DOC):
        print("  SKIP  METHODOLOGY.md is not next to this script (a code-only copy) - section 4.5 was not checked")
    elif not os.path.exists(os.path.join(BENCH, MT.CELLS_NAME)) or not os.path.exists(os.path.join(BENCH, "results_text.jsonl")):
        print("  SKIP  the published data (master_cells.json, results_*.jsonl) is not next to this script - METHODOLOGY.md 4.5 was not checked against it")
    else:
        p = run([st, "--check-doc", DOC])
        if not check(p.returncode == 0 and "summary OK" in p.stderr,
                     "METHODOLOGY.md 4.5 prints what the published data gives (real cells, real rows, real graders)"):
            print("   exit %s\n   %s" % (p.returncode, p.stderr.strip()[-3000:].replace("\n", "\n   ")))
        if "NOTE" in p.stderr:
            print("  NOTE  master_cells.json is STALE against the current coding grader: section 4.5 describes the table as published. "
                  "After  python -B master_table.py  run  python -B summary_table.py --update-doc")


# ============================================================================== third report: page, cells, summary

def pure_js(html):
    """The DOM-free part of the page script (wilson ... famButton), as test_js extracts it."""
    script = re.findall(r"<script>(.*?)</script>", html, re.S)[-1]
    return script[script.index("function wilson(p,n){"):script.index("const WC=document.getElementById('wc')")]


def v2_result_files(directory):
    """The result files of Benchmark v2.0 in a directory, by the rule METHODOLOGY 2.12 states - written here a second
    time, independently of build_combined.py: named results_v2_<suite>.jsonl (so the error log ...jsonl.errors.jsonl is
    not one) and holding at least one row, i.e. a JSON object that names a model and a test."""
    out = []
    for f in sorted(os.listdir(directory)):
        if not re.match(r"results_v2_[a-z0-9_]+\.jsonl$", f.lower()):
            continue
        try:
            with open(os.path.join(directory, f), encoding="utf-8-sig") as fh:
                for ln in fh:
                    try:
                        r = json.loads(ln)
                    except ValueError:
                        continue
                    if isinstance(r, dict) and r.get("model") and r.get("test_id"):
                        out.append(f)
                        break
        except OSError:
            pass
    return out


def banner_of(html):
    """The banner of a built page -> (its text, {suite letter: {"n", "nfam", "score"}}, number of v2 result files it saw)."""
    m = re.search(r'<section class="banner"[^>]*data-v2runs="(\d+)"[^>]*>(.*?)</section>', html, re.S)
    if not m:
        return "", {}, None
    tops = {l: {"n": int(n), "nfam": int(nf), "score": sc} for l, n, nf, sc in
            re.findall(r'data-top="([ctr])" data-n="(\d+)" data-nfam="(\d+)" data-score="([^"]+)"', m.group(2))}
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m.group(2))), tops, int(m.group(1))


def banner_said(stdout):
    """The three statements of the banner as the build prints them ("banner (PDF): (1) ... (2) ... (3) ..."). The page
    shows a status line in their place; the statements stand in the PDF. A build of the old builder printed none: ""."""
    m = re.search(r"^banner \(PDF\): (.*)$", stdout or "", re.M)
    return m.group(1) if m else ""


def top_groups_of(MD):
    """What the banner must say, computed from the page's own data block and from nothing else:
    {suite: {"n": models in the best score group, "nfam": the same with every family counted once, "score": "p/n"}}.
    A row registered as unranked (nr) is in no group."""
    out = {}
    for s in "ctr":
        fr = {k: m[s] for k, m in MD.items() if s in m and not m.get("nr")}
        if not fr:
            continue
        best = max(round(v[0] / v[1], 9) for v in fr.values())
        top = [k for k, v in fr.items() if round(v[0] / v[1], 9) == best]
        out[s] = {"n": len(top), "nfam": len({MD[k].get("fam") or ("\0" + k) for k in top}),
                  "score": "%s/%d" % (MT.fmt_num(fr[top[0]][0]), fr[top[0]][1])}
    return out


def test_round3(root, data, code, html0):
    """Third report of the auditor (2026-12-06): the unranked row, the cell over the table budget, the annulled
    task, the banner, the speed-column mark, the protocol version on everything that is published.

    A second fixture is derived from the first: the same corpus plus one model, "June", generated the way the
    June 2026 llama.cpp run was (rows without a meta block, a larger budget, one answer of 23,492 tokens), which
    the registry lists under run_conditions as unranked; and WTF task E annulled in the test definitions.
    html0 is the page of the FIRST fixture: nothing annulled, nobody unranked - the code must work on both."""
    print("W  the unranked row, the over-budget cell, the annulled task: cells, page, PDF, summary (third report, errors 3 and 5, questions 9-12 and 17)")
    d3, c3, o3 = os.path.join(root, "r3_data"), os.path.join(root, "r3_code"), os.path.join(root, "r3_out")
    shutil.copytree(data, d3)
    shutil.copytree(code, c3)
    os.makedirs(o3)
    t1, t3, t11 = BASE_IDS[0], BASE_IDS[2], BASE_IDS[10]
    reason = "условие не называет правило, которое проверяют скрытые тесты"

    def june(tid, resp, ev, tier):
        # as the June rows are: no meta block at all, a tier of their own, nothing recorded about the budget
        return {"tier": tier, "model": "June", "test_id": tid, "ok_http": True, "tok_s": 50.0, "eval_count": ev, "total_s": 1.0, "response": resp}
    extra = [june(t, "FAIL" if t == t3 else "PASS", 23492 if t == t11 else 24000 if t == t3 else 900, "llamacpp_Q6K_128K_Q8KV") for t in BASE_IDS]
    extra.append(row("gamma", WTF_IDS[4], "FAIL", budget=150000))            # gamma was given the annulled task only
    with open(os.path.join(d3, "results_new.jsonl"), "a", encoding="utf-8") as fh:
        for r in extra:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    for f, ids, tier in (("results_text.jsonl", ("x1", "x2"), "text"), ("results_reason3.jsonl", ("r1", "r2"), "reason3")):
        with open(os.path.join(d3, f), "a", encoding="utf-8") as fh:
            for t in ids:
                fh.write(json.dumps(june(t, "PASS", 500, tier), ensure_ascii=False) + "\n")
    meta3 = json.load(open(os.path.join(d3, "models_meta.json"), encoding="utf-8"))
    meta3["canon"]["June"], meta3["label"]["june"], meta3["vram"]["june"] = "june", "June", 30
    note = "температура 0.6 и бюджет 40 960 токенов на задачу вместо 20 000"
    meta3["run_conditions"] = {"_about": "note", "june": {"note": note, "unranked": True}}
    json.dump(meta3, open(os.path.join(d3, "models_meta.json"), "w", encoding="utf-8"), ensure_ascii=False)
    # the same fixture with June registered the OLD way: a note, no "unranked" - June is then an ordinary ranked row
    d3r = os.path.join(root, "r3_data_ranked")
    shutil.copytree(d3, d3r)
    meta3r = json.loads(json.dumps(meta3))
    meta3r["run_conditions"]["june"] = note
    json.dump(meta3r, open(os.path.join(d3r, "models_meta.json"), "w", encoding="utf-8"), ensure_ascii=False)

    # ---- X: annulling a test regrades nothing and takes it out of every list that is counted over
    cp = os.path.join(root, "r3_cache.json")
    before = MT.build(bench=d3, code_dir=code, jobs=2, cache_path=cp, slow_fail_s=1.0)
    wf = os.path.join(c3, "tests_wtf.json")
    blob = json.load(open(wf, encoding="utf-8"))
    for t in blob["tests"]:
        if t["id"] == WTF_IDS[4]:
            t["annulled"] = {"date": "2026-12-06", "reason": reason}
    json.dump(blob, open(wf, "w", encoding="utf-8"), ensure_ascii=False)
    after = MT.build(bench=d3, code_dir=c3, jobs=2, cache_path=cp, slow_fail_s=1.0)
    we = WTF_IDS[4]
    check(before["stats"]["graded"] > 0 and after["stats"]["graded"] == 0 and after["stats"]["cached"] == before["stats"]["rows"],
          "annulling a test regrades nothing: all %d verdicts come from the cache (the cache key leaves the annulment out)" % before["stats"]["rows"])
    check(before["wtf"] == WTF_IDS and before.get("annulled") == {} and after["wtf"] == WTF_IDS[:4] and we in after["order"]
          and after.get("annulled") == {we: {"date": "2026-12-06", "reason": reason}} and after["base"] == before["base"],
          "the cells file: the annulled task is in `order` (it keeps its column) and under `annulled` with date and reason, and it is NOT "
          "in `wtf`, the list every reader counts over (old: no such notion - WTF was 5 tasks whatever their state)")
    a_cells, b_cells = after["models"]["alpha"]["cells"], before["models"]["alpha"]["cells"]
    check(we in a_cells and a_cells[we] == b_cells[we] and MT.summarize(a_cells, after["wtf"])["n"] == 4
          and MT.summarize(b_cells, before["wtf"])["n"] == 5 and MT.summarize(a_cells, after["wtf"])["passes"] == 1,
          "its cell is still graded and stored, unchanged; the WTF count of a model is over the 4 tasks that count (5 before the annulment)")
    lines, csv_text = MT.render(after)
    alpha_line = next(ln for ln in lines if ln.startswith("alpha "))
    check(any(ln.startswith("annulled: WE (%s) on 2026-12-06" % we) and reason in ln for ln in lines) and "WTF = the 4 AtCoder finals" in "\n".join(lines)
          and " 1/4 " in alpha_line and csv_text.splitlines()[0].split(",")[1:-2] == BASE_IDS + WTF_IDS,
          "master_table.py's table says so: alpha's WTF is 1/4, a line names the annulled task with its reason, the CSV keeps its column layout")
    lines0, _ = MT.render(before)
    check(not any(ln.startswith("annulled:") for ln in lines0) and "WTF = the 5 AtCoder finals" in "\n".join(lines0),
          "... and without the flag in the definitions nothing changes: 5 tasks, no annulment line (the code works either way)")

    # ---- the cells file written by the command line
    mt = [os.path.join(BENCH, "master_table.py"), "--data-dir", d3, "--code-dir", c3, "--out-dir", o3, "--cache", cp, "--jobs", "2"]
    p = run(mt)
    cells_path = os.path.join(o3, MT.CELLS_NAME)
    if not check(p.returncode == 0 and os.path.exists(cells_path), "(the second fixture is graded: exit code 0)"):
        print(p.stdout[-1500:], p.stderr[-3000:])
        return
    # The reason of the annulment is Russian text, and master_table.py prints it. With stdout redirected on a cp1252
    # console (how the regrade script runs it) print() raised UnicodeEncodeError - BEFORE the cells file was written.
    # run() above sets PYTHONIOENCODING=utf-8 and so could never see that; this run does not.
    o3c = os.path.join(root, "r3_out_cp1252")
    pc = subprocess.run([PY, "-B", mt[0]] + mt[1:5] + ["--out-dir", o3c, "--cache", cp, "--jobs", "2"],
                        capture_output=True, env=dict(os.environ, PYTHONIOENCODING="cp1252", PYTHONUTF8="0"))
    check(pc.returncode == 0 and os.path.exists(os.path.join(o3c, MT.CELLS_NAME)) and b"UnicodeEncodeError" not in pc.stderr
          and b"annulled: WE (" in pc.stdout,
          "master_table.py prints an annulment reason the console's code page cannot encode without stopping: exit code 0 and the "
          "cells file is written with stdout as cp1252 (old: UnicodeEncodeError before anything was written; exit %s)" % pc.returncode)
    ps = subprocess.run([PY, "-B", os.path.join(BENCH, "summary_table.py"), "--data-dir", d3, "--code-dir", c3, "--cells", cells_path, "--json"],
                        capture_output=True, env=dict(os.environ, PYTHONIOENCODING="cp1252", PYTHONUTF8="0"))
    check(ps.returncode == 0 and b"UnicodeEncodeError" not in ps.stderr,
          "... and so does summary_table.py --json, whose output carries that reason (exit %s)" % ps.returncode)
    cells = json.load(open(cells_path, encoding="utf-8"))
    jc = cells["models"]["June"]["cells"]
    check(cells.get("protocol") == scoring.PROTOCOL_VERSION and cells.get("protocol_date") == scoring.PROTOCOL_HISTORY[-1][1]
          and cells.get("cells_schema") == MT.CELLS_SCHEMA and ("protocol %s:" % scoring.PROTOCOL_VERSION) in p.stdout,
          "V: the cells file carries the full protocol version (%s) and its date, and master_table.py prints the same version "
          "(old: the one word 'v2' for the rules of 2026-12-05 and of 2026-12-06 alike)" % scoring.PROTOCOL_VERSION)
    check(jc[t11]["f"] == 1 and jc[t11].get("ob") is True and jc[t3]["f"] == 0 and jc[t3].get("ob") is True and jc[t1].get("ob") is False
          and not any(c.get("ob") for m, rec in cells["models"].items() if m != "June" for c in rec["cells"].values())
          and jc[t3].get("sk", "?") is None,
          "O: June's two answers above 20,000 tokens (23,492 passed, 24,000 lost) carry ob = True; no other cell of the corpus does - "
          "beta's cell at exactly 20,000 tokens is at the cap, not over it")
    for other, why in (("v2.9", "scores are comparable"), ("v9.0", "not comparable"), ("v2", "not comparable")):
        if other == scoring.PROTOCOL_VERSION:
            continue
        bad = dict(cells, protocol=other)
        bp = os.path.join(o3, "cells_%s.json" % other.replace(".", "_"))
        json.dump(bad, open(bp, "w", encoding="utf-8"))
        try:
            MT.load_cells(bp, d3, c3, allow_stale=True, warn=lambda s: None)
            msg = "accepted"
        except MT.CellsError as e:
            msg = str(e)
        same_major = MT.protocol_major(other) == MT.protocol_major(scoring.PROTOCOL_VERSION)
        check(repr(other) in msg and repr(scoring.PROTOCOL_VERSION) in msg and (("are comparable" in msg) if same_major else ("not comparable" in msg)),
              "V: cells written under %s are refused by a build of %s, even with --allow-stale; the message names both versions and says "
              "whether the major component differs (%s)" % (other, scoring.PROTOCOL_VERSION, "it does not" if same_major else "it does"))

    # ---- the page
    bc = os.path.join(BENCH, "build_combined.py")
    p = run([bc, "--data-dir", d3, "--code-dir", c3, "--out-dir", o3, "--cells", cells_path])
    page = os.path.join(o3, "benchmark_combined.html")
    b3 = banner_said(p.stdout)
    if not check(p.returncode == 0 and os.path.exists(page), "(the second fixture builds: page and PDF)"):
        print(p.stdout[-1500:], p.stderr[-4000:])
        return
    html = open(page, encoding="utf-8").read()
    MD, MD0 = mdata_of(html), mdata_of(html0)
    sec = re.search(r"<h3>Кодинг</h3>.*?</section>", html, re.S).group(0)
    sec0 = re.search(r"<h3>Кодинг</h3>.*?</section>", html0, re.S).group(0)
    row_of = lambda k, s=sec: re.search(r'<tr data-v="[^"]+" data-m="%s".*?</tr>' % re.escape(k), s, re.S).group(0)
    posre = r'data-m="([^"]+)"[^>]*><td class="pos">([^<]*)</td>'
    pos, pos0 = dict(re.findall(posre, sec)), dict(re.findall(posre, sec0))
    ver, since = scoring.PROTOCOL_VERSION, ".".join(reversed(scoring.PROTOCOL_HISTORY[-1][1].split("-")))

    print("V  the published files state the protocol version of scoring.py")
    stamp = re.search(r'<meta name="bench-build" content="([^"]*)"', html)
    check(("Как считается балл — протокол подсчёта %s (с %s)" % (ver, since)) in html and ("Протокол подсчёта %s " % ver) in html
          and stamp is not None and stamp.group(1).startswith("protocol=%s; cells=%s; coding=%s; " % (ver, cells["generated"], cells["grader"][:12])),
          "the page says 'протокол подсчёта %s (с %s)' above the tables and in the footer, and carries a build stamp with the version, "
          "the grading run of the cells and the grader fingerprints (old: a hard-coded 'протокол v2 (с 05.12.2026)')" % (ver, since))
    hard = [w for w in ("протокол v2", "Протокол v2", "protocol v2", "протоколу v2") if w in html or w in html0]
    check(not hard, "no page prints a hard-coded 'v2' as the protocol version%s" % (": " + ", ".join(hard) if hard else ""))
    srcs = {f: open(os.path.join(BENCH, f), encoding="utf-8").read() for f in ("build_combined.py", "build_report.py", "master_table.py", "summary_table.py")}
    lit = [f for f, s in srcs.items() if re.search(r"""["'][^"'\n]*([Пп]ротокол\w* v\d|[Pp]rotocol v\d)[^"'\n]*["']\s*[,)%+]""", s)]
    check(not lit and all("scoring.PROTOCOL_VERSION" in s or "MT.scoring.PROTOCOL_VERSION" in s or "res.get(\"protocol\")" in s for s in srcs.values()),
          "none of the four scripts that print the version holds it as a text of its own: each takes it from scoring.py%s"
          % (" - a literal is left in " + ", ".join(lit) if lit else ""))

    print("U  the unranked row: shown with its score and conditions, without a place, in no tie group")
    jrow = row_of("june")
    check(pos.get("june") == "—" and ' data-nr="1"' in jrow and '<span class="scn">31/32</span>' in jrow
          and re.search(r'<span class="nrb" title="вне зачёта[^"]*%s">вне зачёта</span>' % re.escape(note), jrow) is not None,
          "coding matrix: June is listed with its score 31/32, a visible 'вне зачёта' badge whose tooltip gives the conditions, and no place")
    tied31 = sorted(k for k, v in pos.items() if v == pos["beta"])
    check(pos["beta"] == pos0["beta"] and tied31 == sorted(k for k, v in pos0.items() if v == pos0["beta"]) and "june" not in tied31
          and all(pos[k] == pos0[k] for k in pos0),
          "... and no tie group counts it: beta's group of 31/32 is %s with or without June in the corpus, and every other row keeps the "
          "place it has on the page of the first fixture" % pos["beta"])
    order = re.findall(r'<tr data-v="[^"]+" data-m="([^"]+)"', sec)
    ranked_rows = [k for k in order if pos[k] != "—"]
    check(order.index("june") > max(order.index(k) for k in ranked_rows), "it is listed after the ranked rows, with the rows that have no place")
    # the same corpus with June registered the old way (a note only): the row takes a place and the group grows by one
    o3r = os.path.join(root, "r3_out_ranked")
    p = run([bc, "--data-dir", d3r, "--code-dir", c3, "--out-dir", o3r, "--cells", cells_path, "--no-pdf", "--allow-stale"])
    hr = open(os.path.join(o3r, "benchmark_combined.html"), encoding="utf-8").read() if p.returncode == 0 else ""
    posr = dict(re.findall(posre, re.search(r"<h3>Кодинг</h3>.*?</section>", hr, re.S).group(0))) if hr else {}
    lo0, hi0 = (int(x) for x in pos["beta"].split("–"))
    check(posr.get("june") == "%d–%d" % (lo0, hi0 + 1) == posr.get("beta") and "nr" not in mdata_of(hr).get("june", {"nr": 1}),
          "(the old registration - a note without `unranked` - on the same data: June stands in the tie group, which is %s instead of %s; "
          "this is the row the auditor found in group 11-33)" % (posr.get("beta"), pos["beta"]))
    check(MD["june"].get("c") == [31, 32] and MD["june"].get("nr", [0])[0] == 1 and note in MD["june"]["nr"][1] and "nr" not in MD["alpha"]
          and all("nr" not in m for m in MD0.values()),
          "page data: June keeps its suite scores for display and carries the mark `nr` with the reason; nobody else does")
    check("Исключение — <b>June</b>: %s. Эта строка показана вне зачёта: без места и вне групп равных." % note in html.replace("\u00a0", " ")
          and "1 строка измерена в других условиях и показана вне зачёта" in b3,
          "the page names June as the exception to its sentence about sampling and says that the row is shown without a place; the banner says so too")
    node = shutil.which("node")
    if not node:
        print("  SKIP  node not found - the page script was not run on the unranked row")
    else:
        hf, qf = os.path.join(root, "r3_harness.js"), os.path.join(root, "r3_q.json")
        open(hf, "w", encoding="utf-8").write(pure_js(html) + """
const fs=require('fs');const q=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const SC={c:{},t:{},r:{}},FAMK={};
Object.keys(q.MD).forEach(k=>{ const m=q.MD[k]; if(m.fam) FAMK[k]=m.fam; ['c','t','r'].forEach(s=>{ if(m[s]&&!m.nr) SC[s][k]=m[s][0]/m[s][1]; }); });
console.log(JSON.stringify({rows:q.cases.map(c=>computeIntegral(q.MD,Object.keys(q.MD),c.w,c.collapse,null).rows),
  cpos:{c:collapsedPos(SC.c,FAMK),t:collapsedPos(SC.t,FAMK),r:collapsedPos(SC.r,FAMK)}}));
""")
        cases = [{"w": w, "collapse": col} for w in ({"c": 33, "t": 33, "r": 33}, {"c": 100, "t": 0, "r": 0}, {"c": 0, "t": 100, "r": 0}, {"c": 0, "t": 0, "r": 0})
                 for col in (False, True)]
        json.dump({"MD": MD, "cases": cases}, open(qf, "w", encoding="utf-8"))
        pj = subprocess.run([node, hf, qf], capture_output=True, text=True, encoding="utf-8")
        got = json.loads(pj.stdout) if pj.returncode == 0 else {"rows": [], "cpos": {}}
        if pj.returncode != 0:
            print(pj.stderr[-2000:])
        MD_wo = {k: v for k, v in MD.items() if k != "june"}
        ok = bool(got["rows"])
        for c, js in zip(cases, got["rows"]):
            J = {r["k"]: r for r in js}
            ref = {r["k"]: r for r in ref_integral(MD_wo, list(MD_wo), c["w"], c["collapse"])}
            ok = ok and J["june"]["ranked"] is False and J["june"]["I"] is None and J["june"].get("nr") is True
            ok = ok and all((J[k]["pos1"], J[k]["pos2"]) == ref[k]["pos"] for k in ref if ref[k]["ranked"]) and set(J) - {"june"} == set(ref)
        check(ok, "page script: June is unranked at every weight setting - equal weights, coding alone, text alone, all zero - with the "
                  "families shown and collapsed, although it ran all three suites; every other row has exactly the place it has in a "
                  "table computed without June (%d scenarios)" % len(cases))
        fam3 = {k: m["fam"] for k, m in MD.items() if m.get("fam")}
        want = {s: ref_collapsed_pos({k: m[s][0] / m[s][1] for k, m in MD_wo.items() if s in m}, fam3) for s in "ctr"}
        check(all("june" not in got["cpos"].get(s, {"june": 1}) for s in "ctr")
              and all({k: tuple(v) for k, v in got["cpos"][s].items()} == want[s] for s in "ctr"),
              "... and the places the matrices show while families are collapsed are those of a page without June: it is in no suite's ranking")

    print("O  the over-budget cell on the page and in the PDF")
    c11 = re.search(r'<td class="ctr g ob" title="([^"]*)">(?:50)?</td>', jrow)
    c3_ = re.search(r'<td class="ctr r ob" title="([^"]*)">(?:50)?</td>', jrow)
    check(c11 is not None and "23 492" in c11.group(1) and "20 000" in c11.group(1) and c3_ is not None and "24 000" in c3_.group(1)
          and ' ob"' not in row_of("beta") and ' ob"' not in sec0,
          "June's two cells above the table budget carry the mark and a tooltip with the token count and the budget (23 492 > 20 000); "
          "a cell AT its cap (beta) does not, and the page of the first fixture has no such cell")
    check('<span class="obm">+</span> в углу ячейки' in html and "На этой странице таких ячеек 2 (June, задача 3 — не зачтена; June, задача 11 — зачтена)" in html
          and '<span class="obm">' not in html0 and "Бюджет токенов." not in html0,
          "the legend and 'Как считается балл' explain the mark and list the cells - only on a page that has one")

    print("X  the annulled task on the page")
    thead = re.search(r"<thead>.*?</thead>", sec, re.S).group(0)
    we_th = re.search(r'<th scope="col" class="wtfh annh"[^>]*>(?:<a [^>]*title="([^"]*)"[^>]*>)?WE', thead)
    we_th_title = we_th.group(1) if we_th and we_th.group(1) else (re.search(r'<th scope="col" class="wtfh annh" title="([^"]*)">WE', thead) or [None, ""])[1]
    check(we_th is not None and "Задача аннулирована 06.12.2026" in we_th_title and reason in we_th_title
          and len(re.findall(r'class="wtfh annh"', thead)) == 1 and 'annh' not in sec0,
          "the column of the annulled task keeps its place with a struck-through header whose tooltip gives the date and the reason")
    wsc = dict(re.findall(r'data-m="([^"]+)".*?<td class="wsc">(.*?)</td>', sec, re.S))
    arow = row_of("alpha")
    check(wsc.get("alpha") == "1/4" and wsc.get("beta") == "0/4 (2)" and wsc.get("gamma") == "&middot;"
          and re.search(r'<td class="ctr an" title="задача аннулирована — ячейка не засчитывается">(?:50)?</td>', arow) and arow.count('class="ctr an"') == 1,
          "WTF is 'x of 4': alpha 1/4, beta 0/4 (2 attempted); gamma, which was given only the annulled task, has no WTF entry; "
          "the annulled cell is shown neutral, neither passed nor lost (old: alpha 1/5, beta 0/5 (2))")
    check(MD["alpha"]["w"] == [1, 4, 4] and MD["beta"]["w"] == [0, 2, 4] and "w" not in MD["gamma"] and MD0["alpha"]["w"] == [1, 5, 5],
          "page data: WTF = [passed, attempted, of 4]; on the page of the first fixture, where nothing is annulled, it is of 5")
    # (html0 is built with the REAL test descriptions, whose text may itself mention the annulment of task E; what must
    #  be absent from a page whose test DEFINITIONS annul nothing is the markup and the sentences this builder adds)
    none0 = not any(w in html0 for w in ('class="brief annp"', ' annh"', 'class="ctr an"', "Аннулированная задача не считается", "зачёркнутый столбец"))
    check(("WE аннулирована 06.12.2026: %s" % reason) in html and "(пройдено/4)" in html and "(пройдено/5)" in html0 and none0
          and "<b>Аннулированная задача не считается.</b>" in html and "зачёркнутый столбец и серые ячейки" in html
          and re.search(r'id="d-coding-%s">.*?<p class="brief annp"><b>Задача аннулирована 06\.12\.2026 и не засчитывается ни в один счёт: %s\.</b>'
                        % (we, re.escape(reason)), html, re.S) is not None,
          "the legend, 'Как считается балл' and the card of the task under 'Описание тестов' say that WE is annulled and why; "
          "a page without an annulled task says nothing of the kind")
    check(all(pos[k] == pos0[k] for k in pos0) and all(MD[k].get(s) == MD0[k].get(s) for k in MD0 for s in "ctr"),
          "the annulment moves no coding score and no place: WTF was never part of either")

    print("B  the banner: its numbers are the data (third report, question 10)")
    btxt, btops, bruns = banner_of(html)
    btxt0, btops0, _ = banner_of(html0)
    check(btops == top_groups_of(MD) and btops0 == top_groups_of(MD0) and set(btops) == set("ctr"),
          "the number of models in the top group of each suite is the one the page's own data gives - on both fixtures "
          "(coding %s, text %s, reasoning %s here); the unranked row is in none of them"
          % tuple("%d at %s" % (btops.get(s, {}).get("n", -1), btops.get(s, {}).get("score")) for s in "ctr"))
    g = btops.get("c", {"n": 0, "nfam": 0, "score": ""})
    check("Одна генерация на ячейку, раннер отправлял температуру 0.2" in b3 and ("кодинг — %d модел" % g["n"]) in b3 and ("с %s" % g["score"]) in b3
          and (g["n"] == g["nfam"] or ("(%d, если считать каждое семейство один раз)" % g["nfam"]) in b3)
          and ("кодинг — %d модел" % g["nfam"]) in btxt and ("с %s" % g["score"]) in btxt and "каждое семейство считается один раз" in btxt
          and html.index('<section class="banner"') < html.index('<section class="control"'),
          "the status line stands above the folds and says how many models share the top group, each family counted once; the three "
          "statements of the old banner (one generation per cell at temperature 0.2; the top groups; Benchmark v2.0) are printed by the "
          "build and stand in the PDF")
    check(bruns == 0 and "Benchmark 26.12 — новые задачи, не менее 3 генераций на ячейку — подготовлен и ещё не запускался" in b3,
          "... and that Benchmark v2.0 is prepared and has not been run - while the data directory holds no results_v2_* file")
    d3v = os.path.join(root, "r3_data_v2run")
    shutil.copytree(d3, d3v)
    write_jsonl(os.path.join(d3v, "results_v2_coding.jsonl"), [row("alpha", "v2c_01", "PASS", tier="v2_coding", sample=1)])
    o3v = os.path.join(root, "r3_out_v2run")
    p = run([bc, "--data-dir", d3v, "--code-dir", c3, "--out-dir", o3v, "--cells", cells_path, "--no-pdf", "--allow-stale"])
    bv = banner_of(open(os.path.join(o3v, "benchmark_combined.html"), encoding="utf-8").read()) if p.returncode == 0 else ("", {}, None)
    bv = (banner_said(p.stdout),) + tuple(bv[1:])
    check(bv[2] == 1 and "ещё не запускался" not in bv[0] and "первые прогоны сделаны (1 файл результатов); в эти таблицы они не входят" in bv[0]
          and bv[1] == btops,
          "... once a results_v2_* file exists the sentence changes by itself (it is read from the data directory, not typed), and the "
          "v2 rows enter no table: the numbers of the banner are unchanged")
    # repair after the review of 2026-12-07: every name results_v2_*.jsonl counted, rows or not - the error log of the
    # agentic suite and an empty file left by a stopped run turned the sentence to "первые прогоны сделаны"
    d3e, o3e = os.path.join(root, "r3_data_v2empty"), os.path.join(root, "r3_out_v2empty")
    shutil.copytree(d3, d3e)
    open(os.path.join(d3e, "results_v2_coding.jsonl"), "w").close()
    write_jsonl(os.path.join(d3e, "results_v2_agentic.jsonl.errors.jsonl"), [{"model": "alpha", "test_id": "v2a_01", "error": "timeout"}])
    with open(os.path.join(d3e, "results_v2_text.jsonl"), "w", encoding="utf-8") as fh:
        fh.write("\n   \nnot json\n[1, 2]\n" + json.dumps({"note": "names no model and no test"}) + "\n")
    build_e = [bc, "--data-dir", d3e, "--code-dir", c3, "--out-dir", o3e, "--cells", cells_path, "--no-pdf", "--allow-stale"]
    p = run(build_e)
    be = banner_of(open(os.path.join(o3e, "benchmark_combined.html"), encoding="utf-8").read()) if p.returncode == 0 else ("", {}, None)
    be = (banner_said(p.stdout),) + tuple(be[1:])
    check(be[2] == 0 and "подготовлен и ещё не запускался" in be[0] and v2_result_files(d3e) == [],
          "an empty results_v2_* file, one without a single row, and the error log of the agentic suite "
          "(results_v2_agentic.jsonl.errors.jsonl) are not a run: the banner still says that Benchmark v2.0 has not been run "
          "(old: 3 'файла результатов', 'первые прогоны сделаны')")
    write_jsonl(os.path.join(d3e, "results_v2_text.jsonl"), [row("alpha", "v2t_01", "PASS", tier="v2_text", sample=1)])
    write_jsonl(os.path.join(d3e, "results_v2_text_protocol.jsonl"), [row("alpha", "v2t_01", "PASS", tier="v2_text", sample=1)])
    p = run(build_e)
    be = banner_of(open(os.path.join(o3e, "benchmark_combined.html"), encoding="utf-8").read()) if p.returncode == 0 else ("", {}, None)
    be = (banner_said(p.stdout),) + tuple(be[1:])
    check(be[2] == 2 and v2_result_files(d3e) == ["results_v2_text.jsonl", "results_v2_text_protocol.jsonl"] and be[1] == btops
          and "первые прогоны сделаны (2 файла результатов, из них 1 — сравнительный режим с температурой 0.2); в эти таблицы они не входят" in be[0],
          "with a row in results_v2_text.jsonl and in results_v2_text_protocol.jsonl the banner counts two result files and says "
          "that one of them is the comparison arm; the two files without a row still do not count")

    print("D2 a hand-written flag in a form nobody documented stops every builder (repair after the review of 2026-12-07)")
    d3u = os.path.join(root, "r3_data_unranked_text")
    shutil.copytree(d3, d3u)
    meta_u = json.loads(json.dumps(meta3))
    meta_u["run_conditions"]["june"] = {"note": note, "unranked": "true"}
    json.dump(meta_u, open(os.path.join(d3u, "models_meta.json"), "w", encoding="utf-8"), ensure_ascii=False)
    o3u = os.path.join(root, "r3_out_unranked_text")
    pb = run([bc, "--data-dir", d3u, "--code-dir", c3, "--out-dir", o3u, "--cells", cells_path, "--no-pdf", "--allow-stale"])
    pm = run([os.path.join(BENCH, "master_table.py"), "--data-dir", d3u, "--code-dir", c3, "--out-dir", o3u, "--cache", cp, "--jobs", "1"])
    psu = run([os.path.join(BENCH, "summary_table.py"), "--data-dir", d3u, "--code-dir", c3, "--cells", cells_path, "--json"])
    said = lambda p: "must be true or false" in (p.stderr + p.stdout) and "'june'" in (p.stderr + p.stdout) and "Traceback" not in p.stderr
    check(pb.returncode != 0 and said(pb) and not os.path.exists(os.path.join(o3u, "benchmark_combined.html"))
          and pm.returncode == 1 and said(pm) and not os.path.exists(os.path.join(o3u, MT.CELLS_NAME))
          and psu.returncode == 2 and said(psu) and not psu.stdout.strip(),
          "\"unranked\": \"true\" (a text) in the registry: build_combined.py, master_table.py and summary_table.py each stop with a "
          "message that names the entry, and write nothing (old: read as 'ranked' - June got a place; exit codes %s / %s / %s)"
          % (pb.returncode, pm.returncode, psu.returncode))
    c3a = os.path.join(root, "r3_code_annulled_true")
    shutil.copytree(c3, c3a)
    for fname, tid in (("tests_wtf.json", WTF_IDS[4]), ("tests_text.json", "x1")):
        blob_a = json.load(open(os.path.join(c3, fname), encoding="utf-8"))
        for t in blob_a["tests"]:
            if t["id"] == tid:
                t["annulled"] = True
        json.dump(blob_a, open(os.path.join(c3a, fname), "w", encoding="utf-8"), ensure_ascii=False)
    o3a = os.path.join(root, "r3_out_annulled_true")
    pm = run([os.path.join(BENCH, "master_table.py"), "--data-dir", d3, "--code-dir", c3a, "--out-dir", o3a, "--cache", cp, "--jobs", "1"])
    pb = run([bc, "--data-dir", d3, "--code-dir", c3a, "--out-dir", o3a, "--cells", cells_path, "--no-pdf", "--allow-stale"])
    psu = run([os.path.join(BENCH, "summary_table.py"), "--data-dir", d3, "--code-dir", c3a, "--cells", cells_path, "--json"])
    said = lambda p, tid: '"annulled" field is true' in (p.stderr + p.stdout) and repr(tid) in (p.stderr + p.stdout) and "Traceback" not in p.stderr
    check(pm.returncode == 1 and said(pm, WTF_IDS[4]) and not os.path.exists(os.path.join(o3a, MT.CELLS_NAME))
          and pb.returncode != 0 and said(pb, "x1") and not os.path.exists(os.path.join(o3a, "benchmark_combined.html"))
          and psu.returncode == 2 and said(psu, "x1"),
          "\"annulled\": true (no date, no reason) on a test definition: master_table.py stops on the WTF task, build_combined.py and "
          "summary_table.py on the text task - a message that names the test, nothing written (old: the task was annulled without a "
          "reason; exit codes %s / %s / %s)" % (pm.returncode, pb.returncode, psu.returncode))

    print("S  the speed column says in its header that the conditions are not unified (third report, question 9)")
    mats = re.findall(r"<h3>(?:Кодинг|Текст|Ризонинг)</h3>.*?</section>", html, re.S)
    integ = re.search(r'<section class="mx" id="integral">.*?</section>', html, re.S).group(0)
    head = 'ток/с<span class="star">*</span><span class="cav">условия не унифицированы</span></th>'
    foot = '<p class="foot"><span class="star">*</span> <b>ток/с — условия не унифицированы</b>: скорость измерялась в разных условиях'
    check(len(mats) == 3 and all(m.count(head) == 1 and m.count(foot) == 1 for m in mats) and integ.count(head) == 1 and integ.count(foot) == 1,
          "every matrix and the integral table print 'условия не унифицированы' IN the header of the speed column, with a footnote under "
          "the table that says what differed (old: a tooltip only)")

    print("F  families: collapsed by default, a visible switch, what the tooltip and the line next to it say (third report, question 12)")
    tip = re.search(r'<label class="famsw" title="([^"]*)"><input type="checkbox" id="fam" checked/>', html)
    check(tip is not None and "Сворачиваются только семейства, у которых база подтверждена в реестре" in tip.group(1)
          and "остаётся отдельной строкой" in tip.group(1) and '<button type="button" class="fambtn" id="famall"' in html,
          "the switch is on in the markup, has a button next to it, and its tooltip says that only families with a base confirmed in "
          "the registry are collapsed")
    check("При одной генерации на ячейку разница в 1–3 задачи между базовой моделью и её производной — шум: "
          "вывода о пользе или вреде дообучения из неё не следует." in re.sub(r"<[^>]+>", "", html),
          "the page says, next to the switch, that at one generation per cell a difference of one to three tasks between a base model "
          "and a derivative is noise and no conclusion about a fine-tune follows")

    famline_css = re.search(r"\.famline\{([^}]*)\}", html)
    check('<span class="famline" id="famnote"></span>' in html and famline_css is not None and "nowrap" not in famline_css.group(1)
          and 'class="scount" id="famnote"' not in html,
          "the line 'семейства свёрнуты: ...' is shown from the first paint now, so it may wrap: it no longer carries the no-wrap class "
          "of the counters (on a 375 px screen the unbroken line made the whole page scroll sideways)")

    print("W  the PDFs, the summary and the knowledge bundle on the second fixture")
    txt = pdf_text(os.path.join(o3, "benchmark_combined_report.pdf"))
    if txt is None:
        print("  SKIP  PyMuPDF (fitz) is not installed - the TEXT of the PDFs was not checked")
    else:
        flat = re.sub(r"\s+", " ", txt)
        check(("Протокол подсчёта %s (с %s)." % (ver, since)) in flat and "Протокол v2" not in flat and "Что это за таблицы." in flat
              and ("кодинг — %d модел" % g["n"]) in flat,
              "PDF: the legend names the protocol version of scoring.py, and the three statements of the banner stand above the tables")
        check("50+" in txt.split() and "(WE)" in flat and "вне зачёта‡" in flat and ("‡ Вне зачёта — June: %s." % note) in flat
              and "ток/с*" in flat and "условия не унифицированы" in flat and "аннулированная задача" in flat,
              "PDF: June is marked 'вне зачёта' with its conditions, its over-budget cells carry '+', the annulled column stands in "
              "brackets, the speed column is 'ток/с*' with the footnote")
    st = os.path.join(BENCH, "summary_table.py")
    p = run([st, "--data-dir", d3, "--code-dir", c3, "--cells", cells_path, "--controls", "alpha,june", "--json"])
    res = json.loads(p.stdout) if p.returncode == 0 else {}
    p0 = run([st, "--data-dir", d3r, "--code-dir", c3, "--cells", cells_path, "--controls", "alpha,june", "--json"])
    res_r = json.loads(p0.stdout) if p0.returncode == 0 else {}
    grp = lambda r: dict((int(a), b) for a, b in r.get("suites", {}).get("c", {}).get("groups", []))
    C = {c["k"]: c for c in res.get("controls", [])}
    check(grp(res).get(31) == len(tied31) and grp(res_r).get(31) == len(tied31) + 1
          and res.get("suites", {}).get("c", {}).get("unranked") == ["June"] and res.get("suites", {}).get("c", {}).get("ranked") + 1 == res_r.get("suites", {}).get("c", {}).get("ranked")
          and C.get("june", {}).get("unranked") is True and C["june"]["c"]["pos"] is None and C["june"]["I"] is None
          and res.get("integral", {}).get("ranked") + 1 == res_r.get("integral", {}).get("ranked"),
          "summary_table.py: the group of 31/32 holds %d models, June not among them (%d under the old registration); June is listed "
          "as unranked, has no place and no I - although it ran all three suites" % (len(tied31), len(tied31) + 1))
    check(res.get("protocol") == ver and res.get("wtf", {}).get("tasks") == 4 and res["wtf"].get("annulled") == [["WE", we, "2026-12-06", reason]]
          and res["wtf"].get("by_attempted") == [[4, 1], [2, 1]] and res["wtf"].get("passers") == [["alpha", 1, 4]],
          "summary_table.py: WTF is counted over the 4 tasks that count - one model attempted all 4, one 2 - and names the annulled task")
    p = run([st, "--data-dir", d3, "--code-dir", c3, "--cells", cells_path, "--controls", "alpha,june", "--markdown"])
    blk = p.stdout
    check(("under scoring protocol `%s`" % ver) in blk and "Shown without a place and counted in no score group above (registered as unranked, 2.13): June." in blk
          and ("WTF (4 tasks counted; task E (`%s`) is annulled since 2026-12-06 and counted nowhere; never part of a score): 2 models" % we) in blk
          and "| June (the registered exception of 2.13, unranked) | 31/32 (unranked: no place) | 2/2 (unranked: no place) | 2/2 (unranked: no place) | - | - | no place |" in blk,
          "... and the block it writes for METHODOLOGY.md 4.5 says all of it: the protocol version of the cells, the unranked row, WTF of 4")
    p = run([os.path.join(BENCH, "build_report.py"), "--data-dir", d3, "--code-dir", c3, "--out-dir", o3, "--cells", cells_path])
    txt = pdf_text(os.path.join(o3, "benchmark_report.pdf")) if p.returncode == 0 else None
    if p.returncode != 0:
        check(False, "build_report.py builds the legacy PDF of the second fixture (exit %s: %s)" % (p.returncode, p.stderr[-400:]))
    elif txt is not None:
        flat = re.sub(r"\s+", " ", txt)
        names = [c for c in txt.split("\n") if c.strip() in ("June ‡", "beta", "zeta", "Eta", "alpha")]
        check(("по протоколу подсчёта %s (с %s)" % (ver, since)) in flat and "протоколу v2" not in flat and names and names[-1].strip() == "June ‡"
              and ("‡ June — вне зачёта: %s." % note) in flat and "50+" in txt.split(),
              "legacy PDF: the protocol version of scoring.py; June is listed after the ranked rows, marked ‡, with its conditions; "
              "its over-budget cells carry '+'")
    p = run([os.path.join(BENCH, "gen_okf.py"), "--check-scores", page])
    check(p.returncode == 0 and '"june": {"coding": "31/32"' in p.stdout and "scores OK" in p.stderr,
          "gen_okf.py reads the scores of this page, the unranked row's included, and they agree with the page data")
    # ---- the same on the PUBLISHED page, once it has been built by this version of the builder
    pub = os.path.join(BENCH, "benchmark_combined.html")
    pub_html = open(pub, encoding="utf-8").read() if os.path.exists(pub) else ""
    if '<section class="banner"' not in pub_html:
        print("  NOTE  the published page next to this script (benchmark_combined.html) %s - its banner was not compared with its data; "
              "the check runs by itself once the page is rebuilt" % ("was built before the banner existed" if pub_html else "is not there"))
    else:
        ptxt, ptops, pruns = banner_of(pub_html)
        PMD = mdata_of(pub_html)
        v2_files = v2_result_files(BENCH)
        check(ptops == top_groups_of(PMD) and set(ptops) == set("ctr") and pruns == len(v2_files)
              # a page of the old builder says it in its banner; a page of this one in the PDF and on the build's console
              and ((("ещё не запускался" in ptxt) == (not v2_files)) if "<ol>" in pub_html.split('<section class="banner"', 1)[1][:400] else True),
              "published page: the banner's numbers are its data - top groups: coding %s, text %s, reasoning %s; Benchmark v2.0 result "
              "files in this directory: %d" % tuple(["%d at %s" % (ptops.get(s, {}).get("n", -1), ptops.get(s, {}).get("score")) for s in "ctr"] + [len(v2_files)]))
        unr = sorted(k for k, m in PMD.items() if m.get("nr"))
        psec = re.search(r"<h3>Кодинг</h3>.*?</section>", pub_html, re.S).group(0)
        ppos = dict(re.findall(posre, psec))
        check(all(ppos.get(k) == "—" for k in unr if k in ppos) and ("Протокол подсчёта %s " % ver) in pub_html,
              "published page: it was built under protocol %s, and its unranked row(s) have no place (%s)" % (ver, ", ".join(unr) or "none"))
    return html


# ============================================================================== J (the real registry)

SIX = ["nemotron-3.5-bolt-e4b", "lfm2.5-24b-a2b", "sage-a1.5", "nanbeige4.3-33b", "diplodocus-preview", "spark-x2.6-4b"]


def test_registry():
    print("J  models_meta.json (the real file next to this script)")
    with open(os.path.join(BENCH, "models_meta.json"), encoding="utf-8") as fh:
        meta = json.load(fh)
    canon, label, vram = meta["canon"], meta["label"], meta["vram"]
    pos = lambda k: isinstance(vram.get(k), (int, float)) and not isinstance(vram.get(k), bool) and vram[k] > 0
    targets = set(canon.values())
    check(all(pos(k) and k in label for k in targets),
          "every canonical key has a label and a positive VRAM value")
    check(all(pos(k) and k in label for k in SIX) and all(k in targets for k in SIX),
          "the six models that had slipped through with VRAM 0 are registered")
    src = meta.get("vram_source", {})
    check(all(isinstance(src.get(k), str) and len(src[k]) > 20 for k in SIX) and "_about" in src,
          "... and each one says how its VRAM value was derived")
    fams = {k: v for k, v in meta.get("family", {}).items() if isinstance(v, dict)}
    q = fams.get("qwen3.8-27b", {})
    members = list(q.get("base", [])) + list(q.get("derivatives", []))
    check(len(q.get("derivatives", [])) == 25 and len(q.get("base", [])) == 2 and len(set(members)) == 27,
          "family qwen3.8-27b: 25 derivatives + the base model on both engines, no duplicates")
    check(all(k in vram and k in label for f in fams.values() for k in list(f.get("base", [])) + list(f.get("derivatives", []))),
          "every family member is a registered model (a typo here would silently drop it from the collapse)")
    seen, twice = set(), []
    for f in fams.values():
        for k in list(f.get("base", [])) + list(f.get("derivatives", [])):
            if k in seen:
                twice.append(k)
            seen.add(k)
    check(not twice, "no model is listed in two families")
    rc = {k: v for k, v in meta.get("run_conditions", {}).items() if not k.startswith("_")}
    cond = MT.read_run_conditions(meta)
    june = cond.get("qwen3.6-27b-q6", {})
    check("_about" in meta.get("run_conditions", {}) and sorted(cond) == sorted(rc) and all(k in targets and len(v["note"]) > 20 for k, v in cond.items())
          and "0.6" in june.get("note", "") and "40 960" in june.get("note", ""),
          "run_conditions: the June llama.cpp run made at temperature 0.6 with a 40,960-token budget is registered; "
          "every key is a registered model and every entry has a note (a typo would silently drop the note from the page)")
    check(june.get("unranked") is True and isinstance(rc.get("qwen3.6-27b-q6"), dict),
          "... and that run is registered as UNRANKED: shown with its score and conditions, without a place "
          "(third report, error 5; old: a note only, and the row stood in tie group 11-33 of coding)")


def test_strings():
    print("Y  the words of the page: page_strings.py (RU + EN), the English test titles, the English twins of notes")
    import page_strings as PSTR
    check(PSTR.problems() == [], "page_strings.py: every key is [a-z0-9_] with none of the privacy gate's words, has a Russian and an "
                                 "English text, and every key the page script names exists%s" % (": " + "; ".join(PSTR.problems()[:3]) if PSTR.problems() else ""))
    from test_descriptions import DESCRIPTIONS
    try:
        import test_descriptions_en as TDE
        en = getattr(TDE, "DESCRIPTIONS_EN", {})
    except ImportError:
        en = {}
    ids = {t for v in DESCRIPTIONS.values() for t in v}
    cyr = re.compile("[Ѐ-ӿ]")
    flat = {t: e for t, e in en.items() if isinstance(e, dict)}
    check(set(flat) == ids and all(isinstance(e.get("title"), str) and e["title"].strip() and isinstance(e.get("summary"), str)
                                   and e["summary"].strip() and not cyr.search(e["title"] + e["summary"]) for e in flat.values()),
          "test_descriptions_en.py: an English title and summary for each of the %d tests of test_descriptions.py, no Cyrillic in "
          "them, no id of its own (missing: %s; extra: %s)" % (len(ids), sorted(ids - set(flat))[:4], sorted(set(flat) - ids)[:4]))
    with open(os.path.join(BENCH, "models_meta.json"), encoding="utf-8") as fh:
        cond = MT.read_run_conditions(json.load(fh))
    unr = sorted(k for k, v in cond.items() if v.get("unranked"))
    check(all(k in PSTR.NR_EN and PSTR.NR_SRC.get(k, "").rstrip(".") == cond[k]["note"].rstrip(".") for k in unr)
          and set(PSTR.NR_EN) == set(PSTR.NR_SRC),
          "every row registered as unranked (%s) has an English twin of its note, made from the note the registry holds now "
          "(a changed note makes the twin stale and the build says so)" % ", ".join(unr))
    # a speed no runner can measure is a sentinel: the cell keeps its verdict and enters no mean
    cells = {"a": {"f": 1, "tok": 40.0, "rt": False, "ev": 100, "dev": "1"}, "b": {"f": 0, "tok": 250000.0, "rt": False, "ev": 90, "dev": "1"},
             "c": {"f": 1, "tok": 60.0, "rt": False, "ev": 80, "dev": None}}
    s = MT.summarize(cells, ["a", "b", "c"])
    check(MT.SPEED_CAP == 100000 and s["avg"] == 50.0 and s["by_dev"] == {"1": 40.0, "?": 60.0} and s["passes"] == 2 and s["attempted"] == 3,
          "MT.summarize leaves a speed at or above %s tok/s out of the mean and out of the per-placement means; the cell still counts "
          "(old: one cell at 1 000 000 tok/s turned a mean of 202 into 31 446)" % MT.SPEED_CAP)
    real = os.path.join(BENCH, MT.CELLS_NAME)
    if os.path.exists(real):
        blob = json.load(open(real, encoding="utf-8"))
        hit = [(m, t) for m, rec in blob.get("models", {}).items() for t, c in rec.get("cells", {}).items() if (c.get("tok") or 0) >= MT.SPEED_CAP]
        check(all(MT.summarize(blob["models"][m]["cells"], list(blob["models"][m]["cells"]))["avg"] < MT.SPEED_CAP for m, _ in hit),
              "the real cells file: %d cell(s) hold a sentinel speed, and no model's mean speed reaches it" % len(hit))
    else:
        print("  NOTE  %s is not next to this script - the sentinel speeds of the real corpus were not looked at" % MT.CELLS_NAME)


def _py_answer(bc, STR):
    """The Python port of the answer (build_combined.py: answer_model_py ... nr_line_py) with the page's own strings."""
    from decimal import Decimal, ROUND_HALF_UP
    from functools import cmp_to_key
    import math
    src = open(bc, encoding="utf-8").read()
    cut = lambda a, b: src[src.index(a):src.index(b, src.index(a))]
    ns = {"re": re, "math": math, "Decimal": Decimal, "ROUND_HALF_UP": ROUND_HALF_UP, "cmp_to_key": cmp_to_key}
    exec(cut("def jsnum(v):", "def en_date(") + cut("def tr(l, k):", "CELLS_DATE =")
         + cut("def _wilson(p, n):", "# ============================ the matrices"), ns)
    ns["STR"] = STR
    return ns


def test_redesign(root, html):
    print("R  the first screen: the answer for a memory size, the language switch, the data the page script reads")
    if '<section class="answer"' not in html:
        print("  NOTE  the page has no answer section (a page of the builder before the redesign) - section R skipped")
        return
    ans = re.search(r'<section class="answer".*?</section>', html, re.S).group(0)
    check("scn" not in ans and "data-m=" not in ans and "<h3>" not in ans and 'class="pos"' not in ans and 'data-v="' not in ans,
          "the answer at the top holds none of what gen_okf.py and the matrix checks read (span.scn, data-m, a bare h3, td.pos, data-v): "
          "the three matrices stay the only source of places and scores")
    long = [i for i, ln in enumerate(html.split("\n")) if len(ln) > 20000 and not ln.lstrip().startswith("<script id=")]
    check(not long, "no line of the page outside its three data blocks is longer than 20 000 characters (lines %s)" % long[:5])
    i18n = json.loads(re.search(r'<script id="i18n" type="application/json">(.*?)</script>', html, re.S).group(1).replace("<\\/", "</"))
    keys = set(re.findall(r'data-i18n(?:-html|-ph|-label|-title)?="([a-z0-9_]+)"', html))
    check(keys and all(k in i18n.get("ui", {}) and k in i18n.get("ru", {}) for k in keys)
          and all(i18n["ui"][k].strip() and i18n["ru"][k].strip() for k in keys),
          "every text the language switch replaces (%d keys) has its English and its Russian in the page's i18n block" % len(keys))
    from html import unescape
    import struct
    cyr = re.compile("[%s-%s]" % (chr(0x400), chr(0x52F)))
    # The twins are packed (build_combined.py tip_pack; the page script's uiTwin): tipx {h(title): English}, tips
    # {h(title with its numbers as '#'): English with {i} for the i-th number}, and the column head of a task made
    # from its test id and English summary. Found here a second time, as the page script finds them.
    tips, tipx, te_all, an_all = (i18n.get("tips") or {}), (i18n.get("tipx") or {}), (i18n.get("tests") or {}), (i18n.get("annc") or {})
    def h32(x):
        h = 0x811C9DC5
        for (u,) in struct.iter_unpack("<H", x.encode("utf-16-le")):
            h = ((h ^ u) * 0x01000193) & 0xFFFFFFFF
        d = ""
        while True:
            h, r = divmod(h, 36)
            d = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + d
            if not h:
                return d
    def twin(ru, head):
        if h32(ru) in tipx:
            return tipx[h32(ru)]
        k = h32(re.sub(r"[0-9]+", "#", ru))
        if k in tips:
            nums = re.findall(r"[0-9]+", ru)
            return re.sub(r"\{(\d+)\}", lambda m: nums[int(m.group(1))] if int(m.group(1)) < len(nums) else m.group(0), tips[k])
        if head:
            key, tid, ann = head
            te = te_all.get(key, {}).get(tid)
            if te and (tid + " · ") in ru and not (ann and (tid not in an_all or cyr.search(an_all[tid]))):
                return ((an_all[tid] + " ") if ann else "") + tid + " · " + te["b"]
        return None
    nohtml = re.sub(r"(?s)<script\b.*?</script>", "", html)
    tags = re.findall(r'(<[a-zA-Z][^>]*\stitle="([^"]*)"[^>]*>)', nohtml)
    heads = {unescape(t): (k, tid, "annh" in (c or "")) for c, k, tid, t in
             re.findall(r'<th scope="col"(?: class="([^"]*)")?><a class="hl" href="#d-(\w+?)-([^"]+)" title="([^"]*)">', nohtml)}
    got = {}
    for tag, t in tags:
        t = unescape(t)
        if cyr.search(t) and "data-i18n-title=" not in tag:
            got[t] = twin(t, heads.get(t) if tag.startswith('<a class="hl"') else None)
    dv_tips = {unescape(t) for tag, t in tags if 'class="dv"' in tag}
    miss = sorted(t for t, e in got.items() if e is None)
    check(got and not miss and dv_tips and all(got.get(t) for t in dv_tips) and not any(cyr.search(e) for e in got.values() if e)
          and len(heads) > 5 and all(got.get(t) for t in heads),
          "every Russian tooltip of the page (%d distinct: cells, the marks next to a score, the 1к / 2к marks, column heads) has an "
          "English twin in the i18n block, packed, with no Cyrillic in it, so the language switch swaps them all (old: they stayed "
          "Russian on the English page)%s" % (len(got), (": missing " + "; ".join(t[:40] for t in miss[:3])) if miss else ""))
    # the tip of ↑N agrees with its number (fifth review: «ещё 1 потерянных задач проходит»)
    check("ещё 1 потерянная задача проходит при повторе" in html and "потерянных задач проходит" not in html,
          "the tip of ↑N agrees with its number: «ещё 1 потерянная задача проходит», «ещё 2 потерянные задачи проходят», "
          "«ещё 5 потерянных задач проходят»")
    # the tip of *N leads with its number and agrees with it (live check of 2026-12-11: «не закончилось само задач: 5 (на лимите
    # токенов: 5)»); the fixture's lost cells that did not finish are one per row (beta: token cap, abort, lengthy)
    unf_t = [unescape(t) for t in re.findall(r'<span class="unf" title="([^"]*)">\*\d+</span>', html)]
    check(unf_t and "не закончилось само задач" not in html
          and all(re.match(r"\d+ (задача не закончилась сама|задачи не закончились сами|задач не закончились сами) \(", t) for t in unf_t)
          and "1 задача не закончилась сама (на лимите токенов). Это не то же, что неверный ответ: модель не остановилась сама" in unf_t,
          "the tip of *N reads «1 задача не закончилась сама (на лимите токенов)», «5 задач не закончились сами (все 5 — на лимите "
          "токенов)»: the number first, its words agreeing with it (%s)" % (unf_t[:2],))
    src = open(os.path.join(BENCH, "build_combined.py"), encoding="utf-8").read()
    cut = lambda a, b: src[src.index(a):src.index(b, src.index(a))]
    ns = {}
    exec(cut("def ru_n(", "\n\n") + "\n" + cut("KIND_SHORT = ", "\n") + "\n" + cut("KIND_ALL = ", "def dev_tag("), ns)
    ut = {(n, tuple(k.items())): ns["unfin_title"]({"unfin": n, "unfin_kinds": k}).split(". Это")[0] for n, k in
          ((1, {"cap": 1}), (2, {"cap": 2}), (5, {"cap": 5}), (21, {"length": 21}), (3, {"aborted": 3}), (13, {"cap": 12, "aborted": 1}))}
    check(list(ut.values()) == ["1 задача не закончилась сама (на лимите токенов)", "2 задачи не закончились сами (обе — на лимите токенов)",
                                "5 задач не закончились сами (все 5 — на лимите токенов)",
                                "21 задача не закончилась сама (все 21 — остановлены движком по длине)",
                                "3 задачи не закончились сами (все 3 — прерваны движком)",
                                "13 задач не закончились сами (на лимите токенов: 12; прервано движком: 1)"],
          "... for one task, two, five, 21, every kind of stop, and several kinds at once: %s" % (list(ut.values()),))
    # the fold line of a long tie group in a matrix: opening it moves the focus to the first row it revealed and says so
    # politely (live check of 2026-12-11: render() removed the line and the focus fell to the page)
    check("function uiTieFocus(prev,n,p){" in html and "render(); uiTieFocus(prev,n,p); return;" in html
          and "c.focus({preventScroll:true})" in html and '<span class="sr" id="mxlive" aria-live="polite"></span>' in html
          and "data-n=\"'+(n-5)+'\" data-p=\"'+escH(g.p)+'\"" in html,
          "opening a long tie group of a matrix moves the keyboard focus to the first row it revealed and a polite live region "
          "says what was opened (old: the fold line was removed and the focus fell to the page)")
    check("!/^-?\\d+$/.test(String(g).trim())" in html,
          "?gb=-3 is clamped to the smallest memory like any integer out of range (old: ignored)")
    pres = re.findall(r'<button type="button" data-gb="(\d+)" aria-pressed="(?:true|false)">\1</button>', html)
    check(pres == ["4", "8", "12", "16", "24", "32", "48"]
          and '<input type="range" id="gb" min="4" max="48" step="1" value="16"' in html
          and "return Math.max(4,Math.min(48,parseInt(g,10)));" in html,
          "the memory can be chosen from 4 GB: the presets are 4, 8, 12, 16, 24, 32 and 48, the slider and a value from "
          "the address or the browser's memory go down to 4 (old: presets from 8, slider from 6): %s" % (pres,))
    check("@media (hover:hover) and (pointer:fine){.ans tr.r:hover>*{background:var(--mist)}.fam:hover{background:var(--mist)}}" in html
          and html.count(".ans tr.r:hover") == 1 and html.count(".fam:hover") == 1,
          "the answer list's hover colours apply only where there is a mouse (old: a tapped row stayed grey on a phone)")
    check(".mx :is([tabindex=\"0\"],button,a[href]){scroll-margin-block:8px}" in html
          and "scroll-margin-block:8px}" in re.search(r"\.folds summary\{[^}]*\}", html).group(0)
          and "white-space:nowrap}" in re.search(r"\.tabs button\{[^}]*\}", html).group(0)
          and ".folds{padding:0 8px}" not in html
          and "@media (min-width:1100px){\n.mx th.ml{min-width:240px;max-width:240px}\n}" in html
          and "@media (min-width:1355px){\n.mx table[data-suite=c] th.ml{min-width:clamp(160px,100vw - 1230px,240px);" in html
          and html.count("clamp(160px,100vw - 1230px,240px)") == 2
          and "@media (min-width:720px) and (max-width:819px){.hbar{column-gap:12px}h1{font-size:18px}}" in html,
          "the focus ring of a mark and of a fold's heading keeps 8px clear of the edge; a tab's name stays on one line; the folds "
          "keep 16px at the sides on a phone, as the rest of the page; from 1100px the name column is 240px, the coding matrix's "
          "too where it scrolls sideways anyway, and from 1355px the coding matrix's takes as much as still fits the screen "
          "(follow-up check of 9c6257d: 160px at 1100-1354px bought nothing but broken names), with room for the page's scrollbar "
          "and the wider columns at 24/48 GB (second follow-up check: 1,203px overflowed at 1366-1459px); at 728-819px the header "
          "keeps the Russian title on two lines (at 720-727px three, as before)")
    # the family mark is one box that moves to a line of its own when it does not fit beside the name (follow-up check of
    # 9c6257d: held on one line by a nowrap, it ran out of the coding matrix's 160px name column over the GB number)
    css = "".join(re.findall(r"(?s)<style>(.*?)</style>", html))
    check(".fb:not(:empty){display:inline-block;" in css and not re.search(r"\.fb(?![\w-])[^{}]*\{[^}]*white-space:nowrap", css),
          "the family mark next to a name is one inline box that moves whole to its own line, and nothing holds it on one line "
          "past the name column's edge")
    # a row of a matrix is shaded under a mouse only (follow-up check of 9c6257d: a row a finger tapped stayed grey)
    check(html.count(".mx tbody tr:hover") == 2 and "@media (hover:hover) and (pointer:fine){.mx tbody tr:hover>*{background-color:"
          "var(--mist)}.mx tbody tr:hover>td.ctr.r{background-color:var(--failbg)}}" in html,
          "the matrices' row hover shading (and the failed cells' red under it) applies only where there is a mouse")
    # a touch must not change the layout before its click (fifth review): the places in the other tables grew the touched row
    check(html.count(".mx tr:hover .xr") == 1 and "@media (hover:hover) and (pointer:fine){.mx tr:hover .xr{display:inline}}" in html
          and "focus-within .xr" not in html,
          "the places in the other tables appear inline on mouse hover and keyboard focus only, not under a finger (the touched row "
          "grew before the click, and the click landed a row lower)")
    # a focused element of a matrix is not hidden under the table's sticky head (fifth review, WCAG 2.4.11)
    check(".mx tbody :is([tabindex=\"0\"],button,a[href]){scroll-margin-top:calc(var(--thh,52px) + 8px)}" in html
          and "function uiThh()" in html and "setProperty('--thh'" in html,
          "a focused element of a matrix body keeps the height of its table's sticky head (measured by the script) clear above it")
    # ... nor under its sticky place and name columns when the table scrolls sideways (sixth review: at 1050-1100px Tab
    # left 137 of 180 marks hidden under the name column; a scroll-margin on the marks did nothing, because the browser
    # does not scroll an element that lies inside the box, and only the box's scroll-padding counts for that)
    check(".mx .tw{scroll-padding-left:calc(var(--stw,224px) + 32px);scroll-padding-right:32px}" in html
          and ".mx .tw{scroll-padding-left:calc(var(--stw,180px) + 32px)}" in html
          and "scroll-margin-left" not in html and "setProperty('--stw'" in html,
          "a focused element of a table that scrolls sideways (a mark, a column head's link) shows in full, right of the sticky place "
          "and name columns and left of the box's edge: the box's scroll-padding is their width (measured by the script) plus 32px, "
          "and 32px on the right")
    # the name column sticks where the place column really ends (sixth review: the empty first cell of a tie group's fold
    # line widened the place column to 78px, the name column stuck at 64px and cut the places: "9–22" read "9–2")
    check(".mx tr.tiemore td:first-child{padding:0}" in html and "left:var(--posw,64px)" in html and "left:var(--posw,56px)" in html
          and "setProperty('--posw'" in html and "left:64px" not in html,
          "the name column sticks at the measured width of the place column, and the fold line of a tie group does not widen "
          "the place column: no place is cut when a table is scrolled sideways")
    # a keyboard focus in a box leaves the box's top (where its head sticks) below the header and the toolbar (sixth review)
    check("addEventListener('focusin'," in html and "t.matches(':focus-visible')" in html and "scrollBy(0,y-lim)" in html,
          "after a keyboard focus in a table's box the page keeps the box's top, and the head that sticks to it, below the header "
          "and the toolbar")
    plain = sum(len(json.dumps(k, ensure_ascii=False)) + len(json.dumps(v, ensure_ascii=False)) for k, v in got.items() if v)
    packed = len(json.dumps(tips, ensure_ascii=False)) + len(json.dumps(tipx, ensure_ascii=False))
    check(packed < plain, "... and packed they take less room than the plain pairs (%d against %d characters)" % (packed, plain))
    MD = mdata_of(html)
    check(all(m.get("spd", 0) < MT.SPEED_CAP for m in MD.values())
          and not any(int(re.sub(r"[ \u00a0]", "", x)) >= MT.SPEED_CAP for x in re.findall(r'<td class="etk">([\d \u00a0]+)<', html)),
          "no speed on the page reaches the sentinel of %s tok/s, in the page data or in a matrix" % MT.SPEED_CAP)
    node = shutil.which("node")
    if not node:
        print("  SKIP  node not found - the answer of the page script was not compared with the builder's")
        return
    script = re.findall(r"<script>(.*?)</script>", html, re.S)[-1]
    STR = json.loads(re.search(r"const STR=(.*?);\nfunction tr\(", script, re.S).group(1).replace("<\\/", "</"))
    ns = _py_answer(os.path.join(BENCH, "build_combined.py"), STR)
    cases = [(g, mo, l) for g in (4, 8, 12, 16, 24, 48) for mo in ("I", "c", "t", "r") for l in ("ru", "en")]
    py = []
    for g, mo, l in cases:
        A = ns["answer_model_py"](MD, g, mo)
        py.append([ns["lead_text_py"](A, MD, l), ns["answer_html_py"](A, MD, l), ns["nr_line_py"](A, MD, l, i18n.get("nr", {})), A["K"]])
    hf, qf = os.path.join(root, "answer_harness.js"), os.path.join(root, "answer_q.json")
    open(hf, "w", encoding="utf-8").write(pure_js(html) + """
const fs=require('fs');const q=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
console.log(JSON.stringify(q.cases.map(c=>{ const A=answerModel(q.MD,c[0],c[1]);
  return [leadText(A,q.MD,c[2]),answerHTML(A,q.MD,c[2]),nrLine(A,q.MD,c[2],q.nr),A.K]; })));
""")
    json.dump({"MD": MD, "cases": cases, "nr": i18n.get("nr", {})}, open(qf, "w", encoding="utf-8"), ensure_ascii=False)
    p = subprocess.run([node, hf, qf], capture_output=True, text=True, encoding="utf-8")
    js = json.loads(p.stdout) if p.returncode == 0 else []
    if p.returncode != 0:
        print(p.stderr[-2000:])
    bad = [c for c, a, b in zip(cases, py, js) if a != b]
    check(len(js) == len(cases) and not bad,
          "the answer the page script writes (answerModel, leadText, answerHTML, nrLine) is byte for byte the builder's Python port, "
          "for %d settings of memory, ranking and language%s" % (len(cases), (" - differs at " + str(bad[:3])) if bad else ""))
    # the answer list folds a tie group only from 7 rows on: 6 rows are all shown; of 7, the first 5 and a line for the
    # other 2 (old: from 6 rows on, a line that opened one hidden row) - the builder's port and the page script alike
    def _rows(a, n):
        return [{"k": "m%d" % (a + i), "label": "M%d" % (a + i), "mem": [], "vram": 8, "I": 0.9, "lo": 0.8, "hi": 0.95} for i in range(n)]
    A67 = {"mode": "I", "gb": 16, "K": 13, "groups": [{"p1": 1, "p2": 6, "rows": _rows(0, 6)}, {"p1": 7, "p2": 13, "rows": _rows(6, 7)}]}
    MD67 = {"m%d" % i: {"c": [1, 2], "t": [1, 2], "r": [1, 2]} for i in range(13)}
    hp = ns["answer_html_py"](A67, MD67, "ru")
    ff = os.path.join(root, "fold_harness.js")
    open(ff, "w", encoding="utf-8").write(pure_js(html) + "\nconsole.log(JSON.stringify(answerHTML(%s,%s,'ru')));\n"
                                          % (json.dumps(A67), json.dumps(MD67)))
    p = subprocess.run([node, ff], capture_output=True, text=True, encoding="utf-8")
    hj = json.loads(p.stdout) if p.returncode == 0 else None
    bodies = re.findall(r"<tbody.*?</tbody>", hp, re.S)
    check(len(bodies) == 2 and ' tx"' not in bodies[0] and "data-more=" not in bodies[0]
          and bodies[1].count('<tr class="r tx"') == 2 and bodies[1].count("data-more=") == 1 and 'data-n="2"' in bodies[1] and hj == hp,
          "the answer list folds a tie group from 7 rows on: a group of 6 shows every row, a group of 7 shows 5 and a line "
          "for the other 2, in the builder's port and in the page script (old: from 6 rows on)")
    # the groups of a matrix as drawn (mxRuns): a family's weaker representative, whose place is one off its
    # neighbours', stays inside their group instead of splitting it in three (41-58 | 40-58 | 41-58 at 16 GB)
    runs_in = [[{"p": "41–58", "s": "29/32", "w": False}, {"p": "40–58", "s": "29/32", "w": True}, {"p": "41–58", "s": "29/32", "w": False},
                {"p": "59", "s": "28/32", "w": False}, {"p": "—", "s": "28/32", "w": False}],
               [{"p": "40–58", "s": "29/32", "w": True}, {"p": "41–58", "s": "29/32", "w": False}], []]
    rf = os.path.join(root, "runs_harness.js")
    open(rf, "w", encoding="utf-8").write(pure_js(html) + "\nconsole.log(JSON.stringify(%s.map(mxRuns)));\n" % json.dumps(runs_in, ensure_ascii=False))
    p = subprocess.run([node, rf], capture_output=True, text=True, encoding="utf-8")
    runs = json.loads(p.stdout) if p.returncode == 0 else None
    check(runs == [[{"i": 0, "j": 2, "p": "41–58"}, {"i": 3, "j": 3, "p": "59"}, {"i": 4, "j": 4, "p": "—"}], [{"i": 0, "j": 1, "p": "41–58"}], []],
          "a matrix draws one group per score: a family's weaker representative stays inside its group, and the group's place "
          "is that of its other rows (old: the group was split, its place printed twice): %s" % (runs,))
    # the interval of a score below the axis (external audit 5.4.g, 2026-12-11): the builder's port draws it as the script does
    wcases = [{"lo": 0.5, "hi": 0.7, "I": 0.55}, {"lo": 0.55, "hi": 0.8, "I": 0.7}, {"lo": 0.7, "hi": 0.9, "I": 0.8}]
    wf = os.path.join(root, "whisker_harness.js")
    open(wf, "w", encoding="utf-8").write(pure_js(html) + "\nconsole.log(JSON.stringify(%s.map(whisker)));\n" % json.dumps(wcases))
    p = subprocess.run([node, wf], capture_output=True, text=True, encoding="utf-8")
    wj = json.loads(p.stdout) if p.returncode == 0 else None
    check(wj == [ns["_whisker"](w) for w in wcases] and 'class="dt clip"' in wj[0],
          "the interval of a score below 0.6 (a hollow dot at the axis' edge) is the same in the builder's port and in the page script")
    k16 = cases.index((16, "I", "ru"))
    lead = re.search(r'<p id="lead">(.*?)</p>\n', html, re.S)
    alist = re.search(r'<div id="alist">(.*?)</div>\n<p class="nrline"', html, re.S)
    check(bool(js) and lead is not None and alist is not None and lead.group(1) == js[k16][0] and alist.group(1) == js[k16][1],
          "the answer printed into the page (16 GB, overall score, Russian) is what the script prints when it starts")


def test_v2tab(root, data, code, out, html):
    """The two benchmarks of the page (since 2026-12-13): Benchmark 26.12 = the table of Benchmark v2.0 that
    v2/aggregate.py wrote, Benchmark 26.09 = everything the page showed before."""
    print("V  the tabs Benchmark 26.12 and Benchmark 26.09")
    import hashlib
    bc = os.path.join(BENCH, "build_combined.py")
    pool = json.load(open(os.path.join(BENCH, "v2", "pool.json"), encoding="utf-8"))["pool"]
    i_12, i_09 = html.find('<section id="tab-b2612"'), html.find('<section id="tab-b2609"')
    i_res, i_tests, i_end = html.find('<section id="tab-results"'), html.find('<section id="tab-tests"'), html.find("<!-- /tab-b2609 -->")
    check(0 < i_12 < i_09 < i_res < i_tests < i_end and '<section id="tab-b2612" class="panel active"' in html
          and '<section id="tab-b2609" class="panel"' in html
          and re.search(r'data-btab="b2612" aria-selected="true"[^>]*>Benchmark 26\.12<', html)
          and re.search(r'data-btab="b2609" aria-selected="false"[^>]*>Benchmark 26\.09<', html),
          "the header holds two benchmarks: Benchmark 26.12 opens first, Benchmark 26.09 holds the results and the test "
          "descriptions the page showed before, in their old order")
    panel = html[i_12:html.find("<!-- /tab-b2612 -->")]
    check('data-i18n="v2_none"' in panel and "<table" not in panel
          and re.search(r'<meta name="bench-build" content="[^"]*; v2=none"', html),
          "without v2_table.json the tab says that no table has been built, holds no table, and the build stamp says v2=none")
    sc = re.search(r"<script>(.*?)</script>\s*</body>", html, re.S)
    js = sc.group(1) if sc else ""
    check("showBTab('b2612',true)" in js and "h==='b2609'||h==='b2612'" in js and "/^d-/.test(h)" in js
          and "showBTab('b2609',true)" in js and "document.querySelectorAll('.stabs button')" in js,
          "the page script opens Benchmark 26.12 unless the address names #b2609, a test card (#d-...) or a shared view of "
          "the old tables; the two parts of Benchmark 26.09 keep their own tab bar")

    # a table: three ranked models (two of them with an I equal to three decimals), one with five suites but
    # without a place, one with two suites, one model that is not in the plan; the other ten are not started
    def ent(tag, I=None, league=None, ready=5, k=3, why=None):
        su = {}
        for n, s in enumerate(("coding", "reasoning", "text", "longctx_code", "agentic")):
            done = n >= 5 - ready
            su[s] = {"status": "complete" if done else "partial", "mean": 0.9 if done else 0.5, "n": 4, "attempted": 4,
                     "k_min": k if done else 1, "k_max": k, "tokens_median": 1234.0, "seconds_median": 21.0,
                     "calls_median": 6.0 if s == "agentic" else None}
        return {"model": tag, "ranked": I is not None, "I": I, "interval": [I - 0.04, min(1.0, I + 0.03)] if I else None,
                "league": league, "k": str(k), "k_min": k, "k_max": k, "flags": [], "why_unranked": why or [],
                "suites": su, "vs_leader": {"is_leader": league == 1, "leader": pool[0]["tag"], "co_leaders": []},
                "vs_top": None if league in (None, 1) else {"diff": 0.05, "lo": 0.01, "hi": 0.09, "p": 0.004}}
    tab = {"scoring_rules": scoring.PROTOCOL_VERSION, "default_weights": True, "min_k": 3, "split_arms": False, "arm": None,
           "suites_left_out": [], "rules": {"stage_one_k": 3, "stage_two_k": 5, "stage_two_margin": 0.05},
           "weights": {"coding": 0.25, "reasoning": 0.25, "text": 0.2, "longctx_code": 0.15, "agentic": 0.15},
           # a made-up head of each suite's set (keyword arguments, and a seed that is no fingerprint: this is
           # no live set, and repo_guard.py would rightly refuse a line that looks like the head of one)
           "suites": [{"name": s, "tests": dict(set="live", seed="fixture-%s" % s,
                                                how="the verdicts the harness recorded, nothing executed" if s == "agentic" else "checked")}
                      for s in ("coding", "reasoning", "text", "longctx_code", "agentic")],
           "stage_two": {"needs_k": [pool[0]["tag"]]},
           "models": [ent(pool[0]["tag"], 0.9, 1), ent(pool[2]["tag"], 0.8001, 2), ent(pool[1]["tag"], 0.7998, 2),
                      ent(pool[3]["tag"], ready=5, why=["the stand of the run changed"]), ent(pool[4]["tag"], ready=2),
                      ent("other:model", ready=1)]}
    tdir = os.path.join(root, "v2tab")
    os.makedirs(tdir, exist_ok=True)
    tfile = os.path.join(tdir, "v2_table.json")
    json.dump(tab, open(tfile, "w", encoding="utf-8"))
    vout = os.path.join(root, "v2tab_out")
    os.makedirs(vout, exist_ok=True)
    args = [bc, "--data-dir", data, "--code-dir", code, "--out-dir", vout, "--cells", os.path.join(out, MT.CELLS_NAME), "--no-pdf",
            "--v2-table", tfile]
    p = run(args)
    page = os.path.join(vout, "benchmark_combined.html")
    if not check(p.returncode == 0 and os.path.exists(page), "a page builds with a table of Benchmark v2.0 (--v2-table)"):
        print(p.stdout[-1500:], p.stderr[-3000:])
        return
    h2 = open(page, encoding="utf-8").read()
    panel = h2[h2.find('<section id="tab-b2612"'):h2.find("<!-- /tab-b2612 -->")]
    rows = re.findall(r'<tr data-v2lg="(\d)" data-v2o="\d+">\n<td class="v2p">([^<]*)</td>\n<th scope="row" class="v2m" title="([^"]*)">([^<]*)</th>\n'
                      r'<td class="v2i"><b>([^<]*)</b>', panel)
    tied = sorted((pool[1], pool[2]), key=lambda x: x["name"].lower())
    want = [("1", "1", pool[0]["tag"], "0.900"), ("2", "2–3", tied[0]["tag"], "0.800"), ("2", "2–3", tied[1]["tag"], "0.800")]
    check([(lg, pos, tag, i) for lg, pos, tag, _n, i in rows] == want,
          "the ranked models stand by I; two whose I reads 0.800 share the places 2–3 and stand by name (rows: %s)" % rows)
    # (2026-12-13) the table can be ordered by a column: place, I and the five suites have a button in their header;
    # the rows carry their order by I (data-v2o 0, 1, 2 ...), to which the place column returns; the formula of I
    # stands as a line of its own, in both languages
    cols = re.findall(r'<button type="button" class="v2sb" data-v2c="(\d+)">', panel)
    sorts = re.findall(r'<th scope="col"(?: class="[^"]*")? aria-sort="(ascending|none)"', panel)
    check(cols == ["0", "2", "5", "6", "7", "8", "9"] and sorts == ["ascending"] + ["none"] * 6
          and re.findall(r'data-v2o="(\d+)"', panel) == ["0", "1", "2"] and 'data-i18n="v2_sort_hint"' in panel
          and "sortV2(" in h2 and 'class="v2sb"' not in h2.replace(panel, ""),
          "the place, I and the five suites can order the table (a button in each header, aria-sort, the rows keep "
          "their order by I in data-v2o) and a hint says so")
    # (2026-12-30) the last column: the level of reasoning effort of v2/pool.json, an arrow where a higher one exists
    by = {x["tag"]: x for x in pool}
    ef = re.findall(r'<tr data-v2lg="\d+" data-v2o="\d+">.*?title="([^"]*)".*?<td class="v2ef"[^>]*>([^<]*)(<sup[^>]*>↑</sup>)?</td>\s*</tr>', panel, re.S)
    leg = (re.findall(r'<p class="v2legend" data-i18n-html="v2_ef_legend_f">(.*?)</p>', panel, re.S) + [""])[0]
    check([t for t, _e, _u in ef] == [w[2] for w in want]
          and all(e == (by[t]["effort"] if by[t]["effort"] != "on" else "вкл.") and bool(u) == ("effort_top" in by[t]) for t, e, u in ef)
          and all(x["effort"] != x.get("effort_top") for x in pool)
          and all(by[t]["name"] in leg and by[t]["effort_top"] in leg for t, _e, u in ef if u)
          and '"v2_ef_legend_f"' in h2,
          "every ranked model shows the effort level it ran at (v2/pool.json); an arrow marks a model that offers a higher one, "
          "and the line under the table names it (cells: %s)" % ef)
    check("I = 0,25 × кодинг + 0,25 × ризонинг + 0,2 × текст + 0,15 × длинный контекст + 0,15 × агентные" in panel
          and "I = 0.25 × coding + 0.25 × reasoning + 0.2 × text + 0.15 × long context + 0.15 × agentic" in h2,
          "the formula of I stands above the table in full, in Russian and in English")
    waits = re.findall(r'<li><span class="v2wn" title="([^"]*)">[^<]*</span> — <span data-i18n-html="v2w_\d+">([^<]*)</span></li>', panel)
    wt = dict(waits)
    check(len(waits) == len(pool) - 3 + 1 and "готовы все 5 наборов, вне зачёта: the stand of the run changed" in wt.get(pool[3]["tag"], "")
          and wt.get(pool[4]["tag"], "") == "готово 2 из 5 наборов (длинный контекст, агентные)"
          and wt.get("other:model", "") == "готово 1 из 5 наборов (агентные)" and wt.get(pool[5]["tag"]) == "ещё не начата"
          and [t for t, _ in waits][:2] == [pool[3]["tag"], pool[4]["tag"]] and waits[-1][0] == "other:model",
          "the models without a place stand under the table in the plan's order, each with how many of the 5 suites are "
          "ready, no score; one not started says so; a model outside the plan comes last")
    check("Прогон идёт: готово <b>3</b> из %d моделей" % len(pool) in panel
          and "The run is in progress: <b>3<\\/b> of %d models done" % len(pool) in h2,
          "the line of the run: done 3 of %d models, in Russian and in English" % len(pool))
    check("Второй этап: ещё по 2 генерации получат %s" % pool[0]["name"] in panel and "меньше чем на 0,05" in panel
          and "less than 0.05 behind" in h2, "stage two names the models that get two more generations")
    sha = hashlib.sha256(open(tfile, "rb").read()).hexdigest()[:12]
    check(re.search(r'<meta name="bench-build" content="[^"]*; v2=%s"' % sha, h2)
          and ("идёт прогон, готово 3 из %d моделей" % len(pool)) in p.stdout and "на вкладке «Benchmark 26.12»" in p.stdout
          and "ещё не запускался" not in p.stdout,
          "the build stamp names the table (v2=<first 12 of its sha256>), and the third statement of the banner points to the "
          "tab Benchmark 26.12 with the count of done models")
    check("v2_n_ag_rec" in panel and "v2_n_rule" in panel and "v2_n_private" in panel and "не публикуются до" in panel
          and "Это не замер скорости" in panel,
          "the notes say: provisional scores under the current checkers, the recorded agentic verdicts, what is not "
          "published, and that tokens and seconds are not a speed measurement")
    # a table in which no model has all five suites yet (the state of the first days of the run)
    t0 = json.loads(json.dumps(tab))
    for m in t0["models"]:
        m.update(ranked=False, I=None, interval=None, league=None)
    json.dump(t0, open(tfile, "w", encoding="utf-8"))
    p = run(args)
    h0 = open(page, encoding="utf-8").read() if p.returncode == 0 else ""
    p0 = h0[h0.find('<section id="tab-b2612"'):h0.find("<!-- /tab-b2612 -->")]
    check(p.returncode == 0 and 'data-i18n="v2_noranked"' in p0 and "<tr data-v2lg" not in p0 and 'class="v2sb"' not in p0
          and 'data-i18n="v2_sort_hint"' not in p0
          and "Прогон идёт: готово <b>0</b> из %d моделей" % len(pool) in p0 and p0.count("<li><span class=\"v2wn\"") == len(pool) + 1
          and "v2_cost_h" not in p0,
          "a table without a ranked model: the table says that no model has all five suites yet, 0 of %d are done, every "
          "model stands in the list, and there is no fold of tokens and seconds" % len(pool))
    for what, change in (("k = 1", {"min_k": 1}), ("other rules", {"scoring_rules": "v0"}),
                         ("a suite left out", {"suites_left_out": ["agentic"]}), ("a public set", "public"),
                         ("a ranked model without I", "noI"), ("agentic replayed without isolation", "noiso")):
        t2 = json.loads(json.dumps(tab))
        if change == "public":
            t2["suites"][1]["tests"]["set"] = "public"
        elif change == "noI":
            t2["models"][0]["I"] = None
        elif change == "noiso":
            t2["suites"][4]["tests"]["how"] = "hidden tests replayed; isolation: none (accepted by someone)"
        else:
            t2.update(change)
        json.dump(t2, open(tfile, "w", encoding="utf-8"))
        if os.path.exists(page):
            os.remove(page)
        p = run(args)
        check(p.returncode == 1 and "is not the table of the rules" in p.stderr and not os.path.exists(page),
              "a table that is not the one of the rules stops the build: %s" % what)


def main():
    root = tempfile.mkdtemp(prefix="selftest_aggregate_")
    try:
        test_pure()
        test_registry()
        test_strings()
        data, code, base, wtf, meta = make_fixture(root)
        out = test_build(root, data, code, base, wtf)
        test_study_guard(root, code)
        test_cache_rule(root, code)
        html = test_page(root, data, code, out, meta) if out else None
        if html:
            test_js(root, html)
            test_redesign(root, html)
            test_v2tab(root, data, code, out, html)
            test_okf(root, html)
            test_summary(root, data, code, out, html)
            test_round3(root, data, code, html)
        test_consumers(root)
        test_document()
        test_study_table(root)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print()
    if FAILED:
        print("SELFTEST FAILED (%d):" % len(FAILED))
        for n in FAILED:
            print("  - " + n)
        return 1
    print("selftest_aggregate OK (protocol %s)" % scoring.PROTOCOL_VERSION)
    return 0


if __name__ == "__main__":
    sys.exit(main())
