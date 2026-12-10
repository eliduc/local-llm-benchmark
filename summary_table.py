"""The published tables after all fixes, recomputed from the current data (METHODOLOGY.md 4.5).

    python -B summary_table.py                      # the block, as it would be printed in the document
    python -B summary_table.py --markdown           # the same (the section of METHODOLOGY.md 4.5)
    python -B summary_table.py --check-doc [FILE]   # compare the block in FILE (default: METHODOLOGY.md)
                                                    # with the data; exit code 1 on any difference
    python -B summary_table.py --update-doc [FILE]  # replace the block in FILE with the current one
    python -B summary_table.py --json               # the figures, machine-readable

    python -B summary_table.py --history            # the history of the protocol version, as METHODOLOGY.md 3.1 prints it
    python -B summary_table.py --check-history [FILE]   # compare that block in FILE with scoring.PROTOCOL_HISTORY
    python -B summary_table.py --update-history [FILE]  # replace that block in FILE

Why it exists. METHODOLOGY.md section 4.1 measures the effect of the protocol with the PRE-audit
graders, and for a while it was the only place in the document that printed scores: WTF "10
passes", Qwen4 "9/10" in text, "tier 48-53" - while the published table, graded after every fix,
had 1 WTF pass and Qwen4 at 10/10 (second review of 2026-12-06, finding 5). This script derives
the summary of the PUBLISHED tables, and --check-doc makes the block in the document a derived
thing: selftest_aggregate.py runs it, so a figure the data no longer gives is a red test.

What it reads, and through which functions - the same ones build_combined.py builds the page with:
  * coding      master_cells.json (written by master_table.py), through master_table.load_cells;
  * text,       results_text.jsonl / results_reason3.jsonl through master_table.load_rows and
    reasoning   master_table.score_rows, graded by grader_text / grader_reason with the row passed;
  * registry    models_meta.json: canonical keys (master_table.canon_key), labels, run_conditions.
Scores are master_table.summarize, places master_table.rank_groups, the integral score and its
interval master_table.integral_interval at equal weights. Nothing is taken from the built page.

The block is a function of that data alone: it carries the day and grader fingerprint of the
cells file (the day only: a document holds no time of day) and the fingerprints of the two
other graders, and no "today". A cells file that
no longer matches the current coding grader (master_table.load_cells calls it stale) is still
summarised - it IS what the published page was built from - and a note says so on stderr; after
`python -B master_table.py` the block changes and has to be regenerated (--update-doc).

A second derived block (third report of the auditor, error 3): the history of the protocol version in
section 3.1 is generated from scoring.PROTOCOL_HISTORY, so the document cannot name a version, a date
or a reason the code does not carry. It needs no data: --history / --check-history / --update-history
read nothing but scoring.py and the document.

The options of the two blocks can be given together (--check-doc --check-history is one command
that checks both derived blocks; --update-doc --update-history rewrites both). The history is
handled first, then the summary, and the exit code is the worse of the two. Until the review of
2026-12-07 a history option made the command return before the summary was looked at, so
`--check-doc --check-history` printed "protocol history OK" and ended with 0 on a document whose
4.5 block had never been compared with the data.

Third report, errors 5 and 17: a model registered as unranked (models_meta.json -> run_conditions,
master_table.read_run_conditions) is counted in no score group and has no place; WTF is counted over
the tasks that are not annulled (the cells file lists the annulled ones with the reason).

It writes nothing, except the document with --update-doc / --update-history.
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

# suite letter -> (name in the block, results file, tests file, grader module); coding has no files here
SUITES = (("c", "Coding", None, None, "grader"),
          ("t", "Text", "results_text.jsonl", "tests_text.json", "grader_text"),
          ("r", "Reasoning", "results_reason3.jsonl", "tests_reason3.json", "grader_reason"))
# The control models of the audit: both Qwen4 rows and the three Inkling-2-Mini rows (canonical
# keys of models_meta.json). Models registered under run_conditions are added to the list.
CONTROLS = ("qwen4-ollama", "qwen4-35b-a3b", "inkling-2-mini", "inkling-2-mini-lcpp", "inkling-2-mini-nvfp4")
# rows of the control table that are compared cell by cell: "the same weights, run twice"
PAIRS = (("the two Qwen4 rows", ("qwen4-ollama", "qwen4-35b-a3b")),
         ("the three Inkling-2-Mini rows", ("inkling-2-mini", "inkling-2-mini-lcpp", "inkling-2-mini-nvfp4")))
TOP_GROUPS = 4
BEGIN = "<!-- summary_table.py: begin (derived - regenerate with: python -B summary_table.py --update-doc) -->"
END = "<!-- summary_table.py: end -->"
HIST_BEGIN = "<!-- protocol history: begin (derived from scoring.PROTOCOL_HISTORY - regenerate with: python -B summary_table.py --update-history) -->"
HIST_END = "<!-- protocol history: end -->"
EQUAL = {"c": 1 / 3, "t": 1 / 3, "r": 1 / 3}


class SummaryError(Exception):
    pass


def _thousands(n):
    return "{:,}".format(int(round(n))) if abs(n - round(n)) < 1e-9 else "{:,.2f}".format(n)


def _suite_rows(scored, ids, canon_map, label, unranked=()):
    """{raw model: {test: cell}} -> one row per model, as build_combined._model_row makes them.
    A model whose canonical key is in `unranked` keeps its score and gets no place: the tie groups
    are formed from the other rows."""
    rows = []
    for raw, cells in scored.items():
        s = MT.summarize(cells, ids)
        if not s["attempted"]:
            continue
        k = MT.canon_key(raw, canon_map)
        s.update({"k": k, "raw": raw, "label": label.get(k, raw), "cells": cells,
                  "frac": (s["passes"] / s["n"]) if s["complete"] else None, "pos": None, "nr": k in unranked})
        rows.append(s)
    MT.rank_groups([r for r in rows if r["complete"] and not r["nr"]], lambda r: r["frac"], lambda r: r["label"])
    seen = {}
    for r in rows:
        if r["k"] in seen:
            raise SummaryError("two runs share the canonical key %r (%r and %r): fix models_meta.json -> \"canon\""
                               % (r["k"], seen[r["k"]], r["raw"]))
        seen[r["k"]] = r["raw"]
    return rows


def compute(data_dir=BENCH, code_dir=None, cells_path=None, controls=CONTROLS, log=None):
    """-> the figures of the block, as one JSON-friendly dict. Raises SummaryError / MT.CellsError /
    MT.StudyDataError when the data cannot be summarised."""
    log = log or (lambda s: None)
    src_dirs = MT.code_dirs(code_dir)
    tests_dir = os.path.abspath(code_dir) if code_dir else data_dir
    for d in reversed(src_dirs):                     # graders: --code-dir first, then this directory
        if d in sys.path:
            sys.path.remove(d)
        sys.path.insert(0, d)
    with open(os.path.join(data_dir, "models_meta.json"), encoding="utf-8") as fh:
        meta = json.load(fh)
    canon_map, label = meta.get("canon", {}), meta.get("label", {})
    conditions = MT.read_run_conditions(meta)
    run_cond = list(conditions)
    unranked = {k for k, v in conditions.items() if v["unranked"]}

    notes = []
    blob = MT.load_cells(cells_path, data_dir, code_dir, allow_stale=True, warn=notes.append)
    crashed = (blob.get("stats") or {}).get("crashed", [])
    if crashed:
        raise SummaryError("the cells file records %d row(s) on which the coding grader crashed; a crash is not a "
                           "verdict. Fix the grader and re-run  python -B master_table.py ." % len(crashed))
    out = {"protocol": blob.get("protocol"),
           "cells": {"generated": blob.get("generated"), "grader": blob.get("grader"),
                     "stale": [n for n in notes if "STALE" in n]},
           "graders": {"c": blob.get("grader")}, "suites": {}, "crashed": []}
    base, wtf = blob["base"], blob["wtf"]
    annulled = blob.get("annulled") or {}
    rows = {"c": _suite_rows({m: rec["cells"] for m, rec in blob["models"].items()}, base, canon_map, label, unranked)}
    ids = {"c": base}

    for letter, _, resfile, testsfile, grader_mod in SUITES[1:]:
        with open(os.path.join(tests_dir, testsfile), encoding="utf-8") as fh:
            tests = {t["id"]: t for t in json.load(fh)["tests"]}
        ann = MT.annulled_tests(tests)
        scored_ids = [t for t in tests if t not in ann]
        cells, _, _ = MT.load_rows([resfile], data_dir, tests, warn=log)
        mod = __import__(grader_mod)
        out["graders"][letter] = MT.grader_fingerprint(grader_mod, src_dirs)
        raw_grade = MT.make_grade(mod.grade_one)

        def grade(t, r, _raw=raw_grade):
            try:
                return _raw(t, r)
            except Exception as e:               # a grader bug is reported, never counted silently
                out["crashed"].append([r.get("model"), r.get("test_id"), "%s: %s" % (type(e).__name__, e)])
                return False, "grader-crash"
        rows[letter] = _suite_rows(MT.score_rows(tests, cells, grade), scored_ids, canon_map, label, unranked)
        ids[letter] = scored_ids

    # ---- per suite
    for letter, name, _, _, _ in SUITES:
        lst = rows[letter]
        ranked = [r for r in lst if r["complete"] and not r["nr"]]
        groups = {}
        for r in ranked:
            groups[round(r["passes"], 9)] = groups.get(round(r["passes"], 9), 0) + 1
        out["suites"][letter] = {
            "name": name, "tasks": len(ids[letter]), "models": len(lst), "ranked": len(ranked),
            "unranked": sorted(r["label"] for r in lst if r["complete"] and r["nr"]),
            "passed": sum(r["passes"] for r in lst), "attempted": sum(r["attempted"] for r in lst),
            "groups": [[p, groups[p]] for p in sorted(groups, reverse=True)]}

    # ---- WTF: its own count, never part of a score
    w = []
    for r in rows["c"]:
        s = MT.summarize(r["cells"], wtf)
        if s["attempted"]:
            w.append({"label": r["label"], "passes": s["passes"], "attempted": s["attempted"]})
    by_att = {}
    for x in w:
        by_att[x["attempted"]] = by_att.get(x["attempted"], 0) + 1
    out["wtf"] = {"tasks": len(wtf), "models": len(w), "by_attempted": sorted(by_att.items(), reverse=True),
                  "annulled": [[MT.code(t), t, a.get("date") or "", a.get("reason") or ""] for t, a in annulled.items() if MT.is_wtf(t)],
                  "passes": sum(x["passes"] for x in w),
                  "passers": sorted(([x["label"], x["passes"], x["attempted"]] for x in w if x["passes"]),
                                    key=lambda x: (x[0].lower(), x[0]))}

    # ---- the integral table at equal weights (the page's default view at 48 GB)
    by_key = {}
    for letter in "ctr":
        for r in rows[letter]:
            e = by_key.setdefault(r["k"], {"k": r["k"], "label": r["label"]})
            e[letter] = r
    integ = []
    for e in by_key.values():
        if all(x in e and e[x]["complete"] for x in "ctr") and e["k"] not in unranked:
            I, lo, hi = MT.integral_interval([(EQUAL[x], e[x]["passes"], e[x]["n"]) for x in "ctr"])
            e.update({"I": I, "lo": lo, "hi": hi})
            integ.append(e)
    MT.rank_groups(integ, lambda r: r["I"], lambda r: r["label"])
    # every model's complete suites as [passes, tasks] - the same shape as the page's own data block,
    # so that the two can be compared (selftest_aggregate.py does)
    out["models"] = {k: {x: [e[x]["passes"], e[x]["n"]] for x in "ctr" if x in e and e[x]["complete"]}
                     for k, e in sorted(by_key.items())}
    values = sorted({round(r["I"], 9) for r in integ}, reverse=True)
    top = [r for r in integ if round(r["I"], 9) == values[0]] if values else []
    out["integral"] = {"rows": len(by_key), "ranked": len(integ), "unranked": len(by_key) - len(integ),
                       "distinct": len(values), "shared": sum(1 for r in integ if r["pos"][0] != r["pos"][1]),
                       "top": {"I": top[0]["I"], "lo": top[0]["lo"], "hi": top[0]["hi"], "models": len(top)} if top else None}

    # ---- control models
    def suite_of(e, letter):
        r = e.get(letter)
        if not r:
            return None
        return {"passes": r["passes"], "n": r["n"], "attempted": r["attempted"], "complete": r["complete"],
                "pos": list(r["pos"]) if r.get("pos") else None, "unranked": bool(r.get("nr"))}
    out["controls"] = []
    for k in list(controls) + [x for x in run_cond if x not in controls]:
        e = by_key.get(k)
        if not e:
            out["controls"].append({"k": k, "label": label.get(k, k), "missing": True})
            continue
        out["controls"].append({"k": k, "label": e["label"], "c": suite_of(e, "c"), "t": suite_of(e, "t"), "r": suite_of(e, "r"),
                                "I": e.get("I"), "lo": e.get("lo"), "hi": e.get("hi"),
                                "pos": list(e["pos"]) if e.get("I") is not None else None,
                                "exception": k in run_cond, "unranked": k in unranked})
    # the same weights measured more than once: on how many coding cells do the rows disagree
    out["pairs"] = []
    for name, keys in PAIRS:
        got = [by_key[k]["c"] for k in keys if k in by_key and "c" in by_key[k] and by_key[k]["c"]["complete"]]
        if len(got) == len(keys):
            diff = sum(1 for t in base if len({round(r["cells"][t]["f"], 9) for r in got}) > 1)
            out["pairs"].append({"name": name, "differ": diff, "of": len(base)})
    return out


def _score(s):
    """'30/32 (34-55)'; '18/20 of 32, no place' for a suite run in part; '31/32 (unranked: no place)'
    for a row registered as unranked; '-' when the suite was not run."""
    if not s:
        return "-"
    if not s["complete"]:
        return "%s/%d of %d, no place" % (MT.fmt_num(s["passes"]), s["attempted"], s["n"])
    if s.get("unranked") or not s.get("pos"):
        return "%s/%d (unranked: no place)" % (MT.fmt_num(s["passes"]), s["n"])
    return "%s/%d (%s)" % (MT.fmt_num(s["passes"]), s["n"], MT.fmt_pos(tuple(s["pos"])))


def block(res):
    """The lines of the block of METHODOLOGY.md 4.5 (between BEGIN and END, both included)."""
    g = res["graders"]
    L = [BEGIN,
         "Derived by `summary_table.py` from the data the published tables are built from: the coding cells of",
         "`master_cells.json` written %s under scoring protocol `%s` (coding grader fingerprint `%s`), and the text"
         % (str(res["cells"]["generated"])[:10], res.get("protocol"), str(g["c"])[:12]),
         "and reasoning rows graded by the graders of fingerprint `%s` and `%s`. Place ranges are tie groups (2.4)."
         % (str(g["t"])[:12], str(g["r"])[:12]),
         "",
         "| Suite | Models with a row | Ranked (ran the whole suite; unranked rows excluded) | Passed cells | Best score groups (score: ranked models) |",
         "|---|---|---|---|---|"]
    for letter, _, _, _, _ in SUITES:
        s = res["suites"][letter]
        grp = "; ".join("%s/%d: %d" % (MT.fmt_num(p), s["tasks"], n) for p, n in s["groups"][:TOP_GROUPS])
        L.append("| %s (%d tasks) | %d | %d | %s of %s | %s |" % (
            s["name"], s["tasks"], s["models"], s["ranked"], _thousands(s["passed"]), _thousands(s["attempted"]), grp or "-"))
    out_of = sorted({lab for s in res["suites"].values() for lab in s.get("unranked", [])}, key=lambda x: (x.lower(), x))
    if out_of:
        L += ["",
              "Shown without a place and counted in no score group above (registered as unranked, 2.13): %s." % "; ".join(out_of)]
    w = res["wtf"]
    att = ", ".join("%d attempted %s" % (n, "all %d" % a if a == w["tasks"] else str(a)) for a, n in w["by_attempted"])
    who = "; ".join("%s %s/%d" % (lab, MT.fmt_num(p), a) for lab, p, a in w["passers"])
    ann = "; ".join("task %s (`%s`) is annulled%s and counted nowhere" % (c[1:] if c.startswith("W") else c, t, (" since %s" % d) if d else "")
                    for c, t, d, _ in w.get("annulled", []))
    L += ["",
          "WTF (%d task%s counted%s; never part of a score): %d models were given it (%s); %s pass%s in total%s."
          % (w["tasks"], "" if w["tasks"] == 1 else "s", ("; " + ann) if ann else "", w["models"], att or "none",
             MT.fmt_num(w["passes"]), "" if w["passes"] == 1 else "es", (" (%s)" % who) if who else "")]
    i = res["integral"]
    if i["top"]:
        L += ["",
              "Integral table at equal weights: %d rows, %d ranked and %d without a place; %d distinct values of `I`, "
              "%d of the ranked rows share their place with another row. The best `I` is %.3f (%d model%s), 95%% interval "
              "%.3f-%.3f."
              % (i["rows"], i["ranked"], i["unranked"], i["distinct"], i["shared"], i["top"]["I"], i["top"]["models"],
                 "" if i["top"]["models"] == 1 else "s", i["top"]["lo"], i["top"]["hi"])]
    L += ["",
          "| Control model | Coding (place) | Text (place) | Reasoning (place) | `I` at equal weights | 95% interval of `I` | Place |",
          "|---|---|---|---|---|---|---|"]
    for c in res["controls"]:
        name = c["label"] + ((" (the registered exception of 2.13%s)" % (", unranked" if c.get("unranked") else "")) if c.get("exception") else "")
        if c.get("missing"):
            L.append("| %s | not in the tables | | | | | |" % name)
        elif c["I"] is None:
            L.append("| %s | %s | %s | %s | - | - | no place |" % (name, _score(c["c"]), _score(c["t"]), _score(c["r"])))
        else:
            L.append("| %s | %s | %s | %s | %.3f | %.3f-%.3f | %s |" % (
                name, _score(c["c"]), _score(c["t"]), _score(c["r"]), c["I"], c["lo"], c["hi"], MT.fmt_pos(tuple(c["pos"]))))
    if res["pairs"]:
        L += ["",
              "The same model in more than one row (different builds, quantisations or engines - not repeated measurements of one file): " + "; ".join(
                  "%s disagree on %d of the %d coding cells" % (p["name"], p["differ"], p["of"]) for p in res["pairs"]) + "."]
    L.append(END)
    return L


def history_block():
    """The lines of the protocol-history block of METHODOLOGY.md 3.1 (between HIST_BEGIN and HIST_END,
    both included): one table row per entry of scoring.PROTOCOL_HISTORY, the current version marked.
    The document holds nothing about a version that the code does not carry."""
    L = [HIST_BEGIN,
         "| Version | In force since | What changed |",
         "|---|---|---|"]
    for version, date, what in scoring.PROTOCOL_HISTORY:
        what = " ".join(str(what).split())
        L.append("| `%s`%s | %s | %s |" % (version, " (current)" if version == scoring.PROTOCOL_VERSION else "", date,
                                          what[:1].upper() + what[1:]))
    L.append(HIST_END)
    return L


def _norm(line):
    return re.sub(r"\s+", " ", line.strip())


def doc_block(text, begin=BEGIN, end=END):
    """A derived block as the document holds it -> list of lines, or None when the markers are not there."""
    lines = text.splitlines()
    try:
        a = next(i for i, ln in enumerate(lines) if ln.strip() == begin)
        b = next(i for i, ln in enumerate(lines) if i > a and ln.strip() == end)
    except StopIteration:
        return None
    return lines[a:b + 1]


def _check_block(doc_path, want, begin, end, what, source):
    """-> list of problems; [] when the block in the document is `want`."""
    with open(doc_path, encoding="utf-8") as fh:
        got = doc_block(fh.read(), begin, end)
    if got is None:
        return ["the document holds no %s (the marker lines were not found). Expected:\n    %s" % (what, "\n    ".join(want))]
    g, w = [_norm(x) for x in got if x.strip()], [_norm(x) for x in want if x.strip()]
    if g == w:
        return []
    problems = []
    for i in range(max(len(g), len(w))):
        a, b = (g[i] if i < len(g) else "(nothing)"), (w[i] if i < len(w) else "(nothing)")
        if a != b:
            problems.append("the document prints\n    %s\n  %s\n    %s" % (a, source, b))
    return problems


def _update_block(doc_path, want, begin, end, what, where):
    """Replace a derived block in the document. -> True when the file changed."""
    with open(doc_path, encoding="utf-8", newline="") as fh:
        text = fh.read()
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    try:
        a = next(i for i, ln in enumerate(lines) if ln.strip() == begin)
        b = next(i for i, ln in enumerate(lines) if i > a and ln.strip() == end)
    except StopIteration:
        raise SummaryError("%s holds no %s: put the two marker lines\n  %s\n  %s\nwhere the block belongs "
                           "(%s) and run the command again." % (doc_path, what, begin, end, where))
    new = nl.join(lines[:a] + list(want) + lines[b + 1:])
    if new == text:
        return False
    tmp = doc_path + ".tmp%d" % os.getpid()
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        fh.write(new)
    os.replace(tmp, doc_path)
    return True


def check_doc(res, doc_path):
    """-> list of problems; [] when the document prints what the data gives."""
    return _check_block(doc_path, block(res), BEGIN, END, "summary block", "the data gives")


def update_doc(res, doc_path):
    """Replace the summary block in the document. -> True when the file changed."""
    return _update_block(doc_path, block(res), BEGIN, END, "summary block", "section 4.5")


def check_history(doc_path):
    """-> list of problems; [] when the document's protocol history is scoring.PROTOCOL_HISTORY."""
    return _check_block(doc_path, history_block(), HIST_BEGIN, HIST_END, "protocol-history block", "scoring.PROTOCOL_HISTORY gives")


def update_history(doc_path):
    """Replace the protocol-history block in the document. -> True when the file changed."""
    return _update_block(doc_path, history_block(), HIST_BEGIN, HIST_END, "protocol-history block", "section 3.1")


def main(argv=None):
    MT._safe_streams()             # a label or a reason the console cannot encode must not stop the run
    doc_default = os.path.join(BENCH, "METHODOLOGY.md")
    ap = argparse.ArgumentParser(description="Summary of the published tables (METHODOLOGY.md 4.5), derived from the data.")
    ap.add_argument("--data-dir", default=BENCH, help="where results_*.jsonl, models_meta.json and master_cells.json are")
    ap.add_argument("--code-dir", default=None, help="take the graders and tests_*.json from this directory instead")
    ap.add_argument("--cells", default=None, help="coding cells written by master_table.py (default: <data-dir>/master_cells.json)")
    ap.add_argument("--controls", default=None, help="comma-separated canonical keys of the control models (default: the Qwen4 and Inkling-2-Mini rows)")
    ap.add_argument("--json", action="store_true", help="print the figures as JSON")
    ap.add_argument("--markdown", action="store_true", help="print the block of METHODOLOGY.md 4.5 (the default output)")
    ap.add_argument("--check-doc", nargs="?", const=doc_default, default=None, metavar="FILE",
                    help="compare the block in FILE (default: METHODOLOGY.md) with the data; exit code 1 if they differ")
    ap.add_argument("--update-doc", nargs="?", const=doc_default, default=None, metavar="FILE",
                    help="replace the block in FILE (default: METHODOLOGY.md) with the current one")
    ap.add_argument("--history", action="store_true",
                    help="print the history of the protocol version (METHODOLOGY.md 3.1), from scoring.PROTOCOL_HISTORY; reads no data")
    ap.add_argument("--check-history", nargs="?", const=doc_default, default=None, metavar="FILE",
                    help="compare the protocol-history block in FILE (default: METHODOLOGY.md) with scoring.PROTOCOL_HISTORY; "
                         "exit code 1 if they differ; reads no data")
    ap.add_argument("--update-history", nargs="?", const=doc_default, default=None, metavar="FILE",
                    help="replace the protocol-history block in FILE (default: METHODOLOGY.md); reads no data")
    a = ap.parse_args(argv)

    def log(s):
        print(s, file=sys.stderr, flush=True)

    # Two derived blocks, two parts. Each part that was asked for runs; the exit code is the worse one
    # (0 = fine, 1 = a block differs from its source, 2 = it could not be computed or written).
    want_history = bool(a.history or a.check_history or a.update_history)
    want_summary = bool(a.check_doc or a.update_doc or a.json or a.markdown) or not want_history
    codes = []
    if want_history:
        codes.append(_history_part(a, log))
    if want_summary:
        codes.append(_summary_part(a, log))
    return max(codes)


def _history_part(a, log):
    """--history / --check-history / --update-history -> exit code of this part. The history of the
    protocol version is derived from scoring.py alone: no results are read."""
    try:
        if a.update_history:
            changed = update_history(a.update_history)
            log("%s: the protocol-history block was %s" % (a.update_history, "replaced" if changed else "already current"))
        if a.history:
            print("\n".join(history_block()))
    except SummaryError as e:
        print("FAILED: %s" % e, file=sys.stderr)
        return 2
    if a.check_history:
        problems = check_history(a.check_history)
        if problems:
            print("PROTOCOL HISTORY DIFFERS: %s does not print what scoring.PROTOCOL_HISTORY holds (current version %s):"
                  % (a.check_history, scoring.PROTOCOL_VERSION), file=sys.stderr)
            for p in problems:
                print("  " + p, file=sys.stderr)
            print("Regenerate the block with  python -B summary_table.py --update-history .", file=sys.stderr)
            return 1
        print("protocol history OK: %s prints scoring.PROTOCOL_HISTORY (current version %s)"
              % (os.path.basename(a.check_history), scoring.PROTOCOL_VERSION), file=sys.stderr)
    return 0


def _summary_part(a, log):
    """The summary of 4.5 (the default output, --markdown, --json, --check-doc, --update-doc) ->
    exit code of this part."""
    controls = tuple(k.strip() for k in a.controls.split(",") if k.strip()) if a.controls is not None else CONTROLS
    try:
        res = compute(os.path.abspath(a.data_dir), a.code_dir, a.cells, controls, log)
    except (SummaryError, MT.CellsError, MT.StudyDataError) as e:
        print("FAILED: %s" % e, file=sys.stderr)
        return 2
    if res["crashed"]:
        print("!!! a grader CRASHED on %d row(s); a summary that counts them as fails is not to be quoted:" % len(res["crashed"]),
              file=sys.stderr)
        for m, tid, why in res["crashed"][:20]:
            print("    %s  %s  %s" % (m, tid, why), file=sys.stderr)
        return 2
    if res["cells"]["stale"]:
        log("NOTE: master_cells.json no longer matches the current coding grader or corpus (it is STALE). The summary "
            "describes the tables as they were graded on %s; after  python -B master_table.py  it will change - then "
            "run  python -B summary_table.py --update-doc ." % res["cells"]["generated"])
    try:
        if a.update_doc:
            changed = update_doc(res, a.update_doc)
            log("%s: the summary block was %s" % (a.update_doc, "replaced" if changed else "already current"))
        elif a.json:
            print(json.dumps(res, ensure_ascii=False, indent=1))
        elif not a.check_doc or a.markdown:
            print("\n".join(block(res)))
    except SummaryError as e:
        print("FAILED: %s" % e, file=sys.stderr)
        return 2
    if a.check_doc:
        problems = check_doc(res, a.check_doc)
        if problems:
            print("SUMMARY DIFFERS: %s does not print what the data gives:" % a.check_doc, file=sys.stderr)
            for p in problems:
                print("  " + p, file=sys.stderr)
            print("Regenerate the block with  python -B summary_table.py --update-doc  (or paste the output of --markdown).",
                  file=sys.stderr)
            return 1
        print("summary OK: %s prints what the data gives" % os.path.basename(a.check_doc), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
