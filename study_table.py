"""The sampling study of 2026-12-05, recomputed from its stored rows.

    python -B study_table.py                       # the figures, one block per suite
    python -B study_table.py --markdown            # the table METHODOLOGY.md section 2.13 prints
    python -B study_table.py --check-doc [FILE]    # compare that table (and the speed sentence of
                                                   # section 2.11) with FILE, default METHODOLOGY.md;
                                                   # exit code 1 on any difference
    python -B study_table.py --json                # the same figures, machine-readable

What the study is. Two models were run through the three suites three times per cell under two
sampler settings, named in the rows' `sampling` field:
  "protocol"  temperature 0.2 sent by the runner, as in the whole corpus;
  "vendor"    no sampler fields sent. What then applies depends on the model PACKAGE, and the two
              cases are named apart everywhere this script prints them:
                package-declared  the package declares sampler values (Qwen4: temperature 1,
                                  top-p 0.95, top-k 20), and those apply;
                engine defaults   the package declares none (Inkling-2-Mini), so the engine's own
                                  defaults apply - Ollama's here. They are not a property of the
                                  model: llama.cpp's defaults differ (min-p, for one).
              Which case a model is in is read from the rows (meta.declared_parameters, the
              PARAMETER lines of the package as the runner recorded them), not from a list here.
              Rows that say it themselves are read as well: `sampling` = "vendor_declared" or
              "engine_default" (the labels of the v2 runners; "unpinned" is their name for the
              arm). The study rows on disk were written before those labels and say "vendor".
              A third label of the same arm, since 2026-12-07: "vendor_card". The package
              declares no sampler value, bench\\vendor_cards.json has an entry for the model, and
              the runner SENT the values of that entry. What an entry may hold is one strict rule
              (METHODOLOGY.md 2.13, agreed with the external auditor on 2026-12-09): values the
              author states as a recommendation in the README - the model card - of the author's
              own repository; values of that repository's generation_config.json only when the
              README does not mention sampling parameters at all; nothing when the README gives
              only ranges or the conditions of the author's own evaluations. Such a row is a row of this
              arm - the settings the author published - and not an arm of its own; it is never
              printed as "no sampler fields sent", because fields were sent. No stored row
              carries the label.
              The labels are not merged: this script prints one row per model and label. A
              file in which one model had "vendor" rows next to rows of a later label (the one
              mix the v2 runners allow, repro_meta.ps1 Get-BenchLabelCheck) would show that
              model twice, each row with a mean of its own. The study files hold no such
              model (METHODOLOGY.md 2.13; selftest_aggregate.py, section P6, pins both).
The rows are in results_study_new.jsonl, results_study_text.jsonl and results_study_reason3.jsonl.
They hold two settings under ONE model name, so they are not corpus data: master_table.load_rows
refuses them and no published table reads them. This script is the only reader.

How it is scored. Every (model, setting, sample number) is treated as one run of the suite and
scored like a model of the table: each cell through scoring.score_cell with the stored row passed
to the grader, coding verdicts through master_table.grade_rows (the same process pool, private
working directories and second measurement of slow fails as the published coding run). The figure
quoted for a (model, setting) is the mean of its runs. An unfinished generation is counted by
scoring.stop_kind of the scored row. A test whose definition is annulled is left out of every
run's count, as in the published tables (the study ran the 32 base coding tasks, the text and
the reasoning suite; none of those tasks is annulled).

Which generations the figures come from: ALL scored generations - the base attempt of every
(model, setting, sample, task). Nothing is read from one chosen sample. Speed in particular: the
speed of a cell (model, setting, task, GPU placement) is the MEDIAN tok/s over its scored samples
on that placement, and the figure of a model on a placement is the mean of those cell medians -
never the speed of the first sample that passed. The study prints scores and counts only: no tie
groups and no intervals, so none of them rests on a subset of the samples.

Why the script exists. METHODOLOGY.md quotes these figures as the reason for the sampling policy.
On 2026-12-06 a review found two of them (the Qwen4 coding means) printed as 30.0 and 29.3 where
the stored rows give 30.33 and 30.00 under every grader version in the tree: they had been copied,
not derived. --check-doc makes the document's table a derived thing: selftest_aggregate.py runs
it, so a figure that the stored rows and the current graders do not give is a red test.

Nothing is written unless --cache names a file (verdict cache, same format as master_table's).
"""
import argparse
import json
import os
import re
import sys

BENCH = os.path.dirname(os.path.abspath(__file__))
if BENCH not in sys.path:
    sys.path.insert(0, BENCH)
import scoring                      # noqa: E402
import master_table as MT           # noqa: E402

# suite -> (study results file, tests file(s), grader module)
SUITES = (("coding", "results_study_new.jsonl", None, "grader"),
          ("text", "results_study_text.jsonl", "tests_text.json", "grader_text"),
          ("reason", "results_study_reason3.jsonl", "tests_reason3.json", "grader_reason"))
SUITE_NAME = {"coding": "Coding", "text": "Text", "reason": "Reasoning"}
ARMS = ("protocol", "vendor", "unpinned", "vendor_declared", "engine_default", "vendor_card")      # display order
ARM_TEXT = {"protocol": "temperature 0.2 sent"}
NO_FIELDS = "no sampler fields sent"
# what is printed for a row labelled vendor_card: its request DID carry sampler fields - the card's
CARD_SENT = "vendor card: the values the model's author published were sent"
# `sampling` values of rows of the no-sampler arm: "vendor" (the study of 2026-12-05) and the names of
# the v2 runners - the arm "unpinned", and the three labels that say what applied. "vendor_card" is the
# third label of that ONE arm (repro_meta.ps1, "sampling arms and row labels"): the package declares
# nothing, bench\vendor_cards.json holds what the author published in the author's own repository - as
# the strict rule of METHODOLOGY.md 2.13 admits it: a recommendation in the README, or
# generation_config.json only when the README names no sampling value - and those values were sent.
UNPINNED = {"vendor": None, "unpinned": None, "vendor_declared": "package-declared", "engine_default": "engine defaults",
            "vendor_card": "vendor card"}
# PARAMETER names of a model package that set the sampler (as opposed to draft_num_predict, num_ctx,
# stop ...). A package that declares at least one of them is "package-declared" in the vendor arm.
SAMPLER_PARAMS = ("temperature", "top_p", "top_k", "min_p", "typical_p", "tfs_z", "repeat_penalty", "repeat_last_n",
                  "presence_penalty", "frequency_penalty", "mirostat", "mirostat_tau", "mirostat_eta")
SHOWN_PARAMS = (("temperature", "temperature"), ("top_p", "top-p"), ("top_k", "top-k"))   # the three the text names
# display names of the two study models (models_meta.json labels the corpus runs, not these tags)
LABELS = {"inkling-2-mini:latest": "Inkling-2-Mini", "qwen4:latest": "Qwen4"}

DOC_HEAD = ("| Model | Sampler setting | Coding and text generations that ran to the token cap "
            "| Coding, each run (of %d) | Coding, mean | Text, mean (of %d) | Reasoning, mean (of %d) "
            "| Reasoning generations at the token cap |")
DOC_RULE = "|---|---|---|---|---|---|---|---|"
SPEED_RE = re.compile(r"about (\d+) tokens per second on one card and about (\d+) split\s+across two")


class StudyError(Exception):
    pass


def label(model):
    return LABELS.get(model, model)


def declared_sampler(rows):
    """What the model packages declare about sampling, as the rows record it.
    -> {model: None | {parameter: value}}: None when no row of the model records the package's
    PARAMETER lines (meta.declared_parameters); {} when they are recorded and none of them is a
    sampler value; else the sampler values declared. The record is one string per row,
    "name   value; name   value; ...", written by the study's runner from the model package."""
    out = {}
    for r in rows:
        meta = r.get("meta") if isinstance(r.get("meta"), dict) else {}
        dp = meta.get("declared_parameters")
        if not isinstance(dp, str):
            out.setdefault(r["model"], None)
            continue
        d = out.get(r["model"]) or {}
        for part in dp.split(";"):
            bits = part.split()
            if len(bits) >= 2 and bits[0] in SAMPLER_PARAMS:
                d[bits[0]] = " ".join(bits[1:])
        out[r["model"]] = d
    return out


def arm_text(arm, declared):
    """The sampler setting of one (model, arm) in words. `declared` = declared_sampler()[model].
    The arm itself is "no sampler fields sent"; what applied then is either package-declared values
    or engine defaults - two different things, never called "the model's own settings". A row
    labelled vendor_card belongs to the same arm and is the one case in which fields WERE sent:
    the values of the model's entry in vendor_cards.json, which holds what the author published in
    the author's own repository under the rule of METHODOLOGY.md 2.13 (CARD_SENT)."""
    if arm not in UNPINNED:
        return ARM_TEXT.get(arm, arm)
    kind = UNPINNED[arm]                             # the row's own label, where it carries one
    if kind == "vendor card":
        return CARD_SENT
    if kind is None and declared is not None:
        kind = "package-declared" if declared else "engine defaults"
    if kind is None:
        return NO_FIELDS
    if kind == "engine defaults":
        return NO_FIELDS + ": engine defaults"
    shown = ", ".join("%s %s" % (name, declared[k]) for k, name in SHOWN_PARAMS if k in (declared or {}))
    return NO_FIELDS + ": package-declared" + (" (%s)" % shown if shown else "")


def read_rows(path, warn):
    rows = []
    with open(path, encoding="utf-8-sig") as fh:
        for no, ln in enumerate(fh, 1):
            ln = ln.strip()
            if not ln:
                continue
            try:
                r = json.loads(ln)
            except ValueError:
                warn("WARN: %s line %d is not valid JSON - row skipped" % (os.path.basename(path), no))
                continue
            if isinstance(r, dict) and isinstance(r.get("model"), str) and isinstance(r.get("test_id"), str):
                if r.get("meta") is not None and not isinstance(r.get("meta"), dict):
                    # refused as master_table.load_rows refuses it; until 2026-12-11 such a row ended the program
                    # with an AttributeError deep in the scoring (external audit, 1.7)
                    raise StudyError("%s line %d (model %r, test %r): its `meta` field is a %s, not an object - a row whose "
                                     "meta cannot be read cannot be scored; no runner writes one: repair it or remove it"
                                     % (os.path.basename(path), no, r["model"], r["test_id"], type(r.get("meta")).__name__))
                rows.append(r)
            else:
                warn("WARN: %s line %d has no model name or no test id - row skipped" % (os.path.basename(path), no))
    return rows


def split_runs(rows, tests):
    """-> {(model, arm): {sample: {test_id: [row, ...]}}}, rows in file order."""
    out = {}
    for r in rows:
        if r["test_id"] not in tests:
            continue
        s = r.get("sample")
        if isinstance(s, bool) or not isinstance(s, int):
            raise StudyError("a study row of %r / %r carries no sample number: this is not a file of the study"
                             % (r["model"], r["test_id"]))
        out.setdefault((r["model"], MT.sampling_arm(r)), {}).setdefault(s, {}).setdefault(r["test_id"], []).append(r)
    return out


def score_runs(runs, tests, order, grade):
    """One (model, arm) entry per key of `runs`:
         runs        [passes of sample 1, of sample 2, ...] over the tests in `order`
         n           len(order)            attempted  cells with a base row, per run
         generations scored rows           unfinished {stop kind: count} over the scored rows
         unfinished_passed  how many of the unfinished scored rows the grader passes
         unfinished_passed_by_kind  the same, {stop kind: count} - doc_table prints the passes among
                     the rows cut at the token cap next to the count of those rows, and until
                     2026-12-11 printed the passes of every kind there (external audit, 1.7)
    A run (one sample of a model and setting) that has a scored row for fewer than all tests of
    `order` is refused (StudyError): its figure would count every test it does not hold as a
    failed one. Until 2026-12-11 it was averaged that way (external audit, 1.7); the study's runs
    are all complete."""
    out = {}
    for key, by_sample in runs.items():
        e = {"runs": [], "attempted": [], "n": len(order), "generations": 0, "unfinished": {}, "unfinished_passed": 0,
             "unfinished_passed_by_kind": {}}
        for s in sorted(by_sample):
            passes, attempted = 0.0, 0
            for tid in order:
                rows = by_sample[s].get(tid)
                if not rows:
                    continue
                passed = set()

                def g(r, _t=tests[tid], _p=passed):
                    v = grade(_t, r)
                    if v[0]:
                        _p.add(id(r))
                    return v
                c = scoring.score_cell(rows, g)
                if c is None:
                    continue
                attempted += 1
                passes += c["frac"]
                for r in scoring.scored_rows(rows):
                    e["generations"] += 1
                    k = scoring.stop_kind(r)
                    if k:
                        e["unfinished"][k] = e["unfinished"].get(k, 0) + 1
                        if id(r) in passed:
                            e["unfinished_passed"] += 1
                            e["unfinished_passed_by_kind"][k] = e["unfinished_passed_by_kind"].get(k, 0) + 1
            if attempted < len(order):
                raise StudyError("%s / %s, sample %s: %d of the %d tests have a scored row - a run with tests missing would "
                                 "count them as failed; the study's runs are complete" % (key[0], key[1], s, attempted, len(order)))
            e["runs"].append(passes)
            e["attempted"].append(attempted)
        e["mean"] = (sum(e["runs"]) / len(e["runs"])) if e["runs"] else None
        out[key] = e
    return out


def speed_samples(suite, runs, order, acc):
    """Collect tok/s of the SCORED generations of one suite into
    acc[(model, placement)][(suite, arm, task)] = [tok/s of each scored sample on that placement]."""
    for (m, arm), by_sample in runs.items():
        for s in sorted(by_sample):
            for tid in order:
                for r in MT.scored_rows(by_sample[s].get(tid) or []):
                    t = r.get("tok_s")
                    if isinstance(t, (int, float)) and not isinstance(t, bool) and t:
                        acc.setdefault((m, MT.devices_of(r) or "?"), {}).setdefault((suite, arm, tid), []).append(t)


def speeds(acc):
    """Speed per model and GPU placement (meta.devices), from speed_samples().
    The speed of a cell is the median over ALL of its scored samples on that placement; the figure
    of the model is the mean of the cell medians. tok_s = that mean, cells = how many cells it is
    over, n = how many scored generations they hold."""
    out = {}
    for (m, d), cells in sorted(acc.items()):
        med = [MT._mid(v) for v in cells.values()]
        out.setdefault(m, {})[d] = {"tok_s": sum(med) / len(med), "cells": len(med), "n": sum(len(v) for v in cells.values())}
    return out


def compute(data_dir=BENCH, code_dir=None, jobs=None, cache_path=None, log=None):
    """Grade and score the study. -> {"suites": {suite: {"model|arm": entry}}, "speed": ..., "crashed": [...]}"""
    log = log or (lambda s: None)
    src_dirs = MT.code_dirs(code_dir)
    tests_dir = os.path.abspath(code_dir) if code_dir else data_dir
    for d in reversed(src_dirs):                     # graders: --code-dir first, then this directory
        if d in sys.path:
            sys.path.remove(d)
        sys.path.insert(0, d)
    result = {"suites": {}, "crashed": [], "graders": {}}
    all_rows, speed_acc = [], {}
    for _, resfile, _, _ in SUITES:                  # before any grading: a table over two suites is not the study
        if not os.path.exists(os.path.join(data_dir, resfile)):
            raise StudyError("%s not found: the study rows are not in %s" % (resfile, data_dir))
    for suite, resfile, testsfile, grader_mod in SUITES:
        path = os.path.join(data_dir, resfile)
        rows = read_rows(path, log)
        all_rows += rows
        if suite == "coding":
            tests, order = MT.load_tests(MT.TESTFILES, tests_dir)
            order = [t for t in order if not MT.is_wtf(t)]
        else:
            with open(os.path.join(tests_dir, testsfile), encoding="utf-8") as fh:
                tests = {t["id"]: t for t in json.load(fh)["tests"]}
            order = list(tests)
        # an annulled test counts nowhere (METHODOLOGY 2.2), in the study as in the tables
        order = [t for t in order if MT.annulment(tests[t]) is None]
        runs = split_runs(rows, tests)
        if suite == "coding":
            # one pseudo-model per run, so that the pool grades exactly the rows the scoring will ask about
            cells, hashes = {}, {}
            for (m, arm), by_sample in runs.items():
                for s, by_tid in by_sample.items():
                    for tid, rr in by_tid.items():
                        cells[("%s|%s|s%s" % (m, arm, s), tid)] = rr
                        for r in rr:
                            hashes[id(r)] = MT.row_hash(r)
            fp = MT.grader_fingerprint("grader", src_dirs)
            cache = MT.VerdictCache(cache_path, fp) if cache_path else None
            verdicts, stats = MT.grade_rows(tests, cells, hashes, src_dirs, MT.TESTFILES, jobs, cache, True, log, tests_dir)
            result["crashed"] += stats["crashed"]
            result["graders"][suite] = fp
            grade = lambda t, r, _v=verdicts: _v[id(r)]
        else:
            mod = __import__(grader_mod)
            result["graders"][suite] = MT.grader_fingerprint(grader_mod, src_dirs)
            raw = MT.make_grade(mod.grade_one)

            def grade(t, r, _raw=raw, _suite=suite):
                try:
                    return _raw(t, r)
                except Exception as e:           # a grader bug is reported, never counted silently
                    result["crashed"].append([r.get("model"), r.get("test_id"), "%s: %s" % (type(e).__name__, e)])
                    return False, "grader-crash"
        scored = score_runs(runs, tests, order, grade)
        result["suites"][suite] = {"%s|%s" % k: v for k, v in sorted(scored.items())}
        speed_samples(suite, runs, order, speed_acc)
    result["speed"] = speeds(speed_acc)
    result["declared"] = declared_sampler(all_rows)
    return result


def _pairs(result):
    keys = sorted({k for s in result["suites"].values() for k in s},
                  key=lambda k: (label(k.split("|")[0]).lower(), ARMS.index(k.split("|")[1]) if k.split("|")[1] in ARMS else 9))
    return [tuple(k.split("|", 1)) for k in keys]


def _n_of(e, kind="cap"):
    return (e or {}).get("unfinished", {}).get(kind, 0), (e or {}).get("generations", 0)


def doc_table(result):
    """The markdown table of METHODOLOGY.md section 2.13, derived from the result."""
    S = result["suites"]
    n_of = lambda suite: max([e["n"] for e in S[suite].values()] or [0])
    lines = [DOC_HEAD % (n_of("coding"), n_of("text"), n_of("reason")), DOC_RULE]
    mean = lambda e: ("%.1f" % e["mean"]) if e and e.get("mean") is not None else "-"
    for m, arm in _pairs(result):
        k = "%s|%s" % (m, arm)
        c, t, r = S["coding"].get(k), S["text"].get(k), S["reason"].get(k)
        cc, cn = _n_of(c)
        tc, tn = _n_of(t)
        rc, rn = _n_of(r)
        # the passes among the rows CUT AT THE CAP, the rows the column counts (not the passes of every kind)
        cap_passed = lambda e: ((e or {}).get("unfinished_passed_by_kind") or {}).get("cap", 0)
        passed = cap_passed(c) + cap_passed(t)
        cap = "%d of %d" % (cc + tc, cn + tn)
        if cc + tc:
            cap += " (%d of %d coding, %d of %d text; %s)" % (
                cc, cn, tc, tn, "every one a fail" if not passed else "%d of them graded as a pass" % passed)
        rcap = "%d of %d" % (rc, rn)
        if rc and cap_passed(r):
            rcap += " (%d of them graded as a pass)" % cap_passed(r)
        lines.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            label(m), arm_text(arm, result.get("declared", {}).get(m)), cap,
            ", ".join(MT.fmt_num(x) for x in (c or {}).get("runs", [])) or "-",
            mean(c), mean(t), mean(r), rcap))
    return lines


def render(result):
    out = []
    for suite, _, _, _ in SUITES:
        out.append("%s" % SUITE_NAME[suite])
        for m, arm in _pairs(result):
            e = result["suites"][suite].get("%s|%s" % (m, arm))
            if not e:
                continue
            unf = ", ".join("%s %d" % kv for kv in sorted(e["unfinished"].items())) or "none"
            out.append("  %-16s %-70s runs %-14s mean %5.2f of %d   generations %3d   unfinished: %s%s" % (
                label(m), arm_text(arm, result.get("declared", {}).get(m)), " ".join(MT.fmt_num(x) for x in e["runs"]), e["mean"], e["n"],
                e["generations"], unf, (" (%d of them pass)" % e["unfinished_passed"]) if e["unfinished"] else ""))
    out.append("Speed by GPU placement (a cell = the median tok/s over all of its scored samples on that placement; "
               "the figure = the mean of the cell medians)")
    for m, by in result["speed"].items():
        for d, v in by.items():
            n = MT.n_devices(d)
            out.append("  %-16s %-22s %6.1f tok/s over %d cells (%d scored generations)" % (
                label(m), "placement not recorded" if n is None else ("one card (%s)" % d if n == 1 else "%d cards (%s)" % (n, d)),
                v["tok_s"], v["cells"], v["n"]))
    total = sum(e["generations"] for s in result["suites"].values() for e in s.values())
    out.append("Every figure is computed from all %d scored generations of the study (the base attempt of each model, "
               "setting, sample and task); none is taken from one chosen sample. No tie groups and no intervals are "
               "printed for the study." % total)
    return out


def _norm(line):
    return re.sub(r"\s+", " ", line.strip())


def check_doc(result, doc_path):
    """-> list of problems; [] when the document prints what the rows give."""
    with open(doc_path, encoding="utf-8") as fh:
        doc = fh.read()
    want = [_norm(x) for x in doc_table(result)]
    lines = [_norm(x) for x in doc.splitlines()]
    problems = []
    if want[0] not in lines:
        return ["the document holds no table of the sampling study (its header row was not found). Expected:\n    %s"
                % "\n    ".join(doc_table(result))]
    i = lines.index(want[0])
    got = []
    for ln in lines[i:]:
        if not ln.startswith("|"):
            break
        got.append(ln)
    if got != want:
        for a, b in zip(got[2:], want[2:]):
            if a != b:
                problems.append("the document prints\n    %s\n  the stored rows give\n    %s" % (a, b))
        if len(got) != len(want):
            problems.append("the document's table has %d row(s), the study has %d" % (len(got) - 2, len(want) - 2))
    # the one study figure quoted outside the table: Qwen4's speed on one card and on two (section 2.11)
    m = SPEED_RE.search(doc)
    by = {MT.n_devices(d): v["tok_s"] for d, v in result["speed"].get("qwen4:latest", {}).items() if MT.n_devices(d)}
    if m and 1 in by and 2 in by:
        for said, real, what in ((int(m.group(1)), by[1], "one card"), (int(m.group(2)), by[2], "two cards")):
            if abs(said - real) > 5:
                problems.append("the document says about %d tokens per second on %s, the stored rows give %.1f" % (said, what, real))
    elif m:
        problems.append("the document quotes Qwen4's speed on one card and on two, but the study rows do not record both placements")
    return problems


def main(argv=None):
    MT._safe_streams()             # a label the console cannot encode must not stop the run
    ap = argparse.ArgumentParser(description="The 2026-12-05 sampling study, recomputed from its stored rows.")
    ap.add_argument("--data-dir", default=BENCH, help="where results_study_*.jsonl are (and tests*.json unless --code-dir is given)")
    ap.add_argument("--code-dir", default=None, help="take the graders and tests*.json from this directory instead")
    ap.add_argument("--jobs", type=int, default=None, help="grading processes for the coding rows (default: as master_table.py)")
    ap.add_argument("--cache", default=None, help="verdict cache file for the coding rows (default: none, nothing is written)")
    ap.add_argument("--json", action="store_true", help="print the figures as JSON")
    ap.add_argument("--markdown", action="store_true", help="print the table of METHODOLOGY.md section 2.13")
    ap.add_argument("--check-doc", nargs="?", const=os.path.join(BENCH, "METHODOLOGY.md"), default=None, metavar="FILE",
                    help="compare the table in FILE (default: METHODOLOGY.md) with the stored rows; exit code 1 if they differ")
    a = ap.parse_args(argv)

    def log(s):
        print(s, file=sys.stderr, flush=True)

    try:
        result = compute(os.path.abspath(a.data_dir), a.code_dir, a.jobs, a.cache, log)
    except (StudyError, MT.DefinitionError) as e:     # DefinitionError: an "annulled" record nobody documented
        print("FAILED: %s" % e, file=sys.stderr)
        return 1
    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
    elif a.markdown:
        print("\n".join(doc_table(result)))
    else:
        print("\n".join(render(result)))
    if result["crashed"]:
        print("!!! a grader CRASHED on %d study row(s); the figures above count them as fails and are not to be quoted:"
              % len(result["crashed"]), file=sys.stderr)
        for m, tid, why in result["crashed"][:20]:
            print("    %s  %s  %s" % (m, tid, why), file=sys.stderr)
        return 2
    if a.check_doc:
        problems = check_doc(result, a.check_doc)
        if problems:
            print("STUDY FIGURES DIFFER: %s does not print what the stored study rows give under the current graders:"
                  % a.check_doc, file=sys.stderr)
            for p in problems:
                print("  " + p, file=sys.stderr)
            print("Re-derive the table with  python -B study_table.py --markdown  and replace it in the document.", file=sys.stderr)
            return 1
        print("study figures OK: %s prints what the stored rows give" % os.path.basename(a.check_doc), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
