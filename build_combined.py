# Combined report (PDF + HTML) across 3 benchmarks: coding / text / reasoning.
# PDF: (1) three FULL per-test matrices (cells = tok/s, green=pass / red=fail), (2) brief test descriptions,
#      (3) appendix with detailed descriptions. Model names carry a superscript cross-ref to their POSITION in the
#      OTHER benchmarks: c=coding, t=text, r=reasoning.
# HTML: the same three matrices + ONE GPU-memory slider that filters models (rows) across all three,
#       + the integral table.
#
# Scoring follows the scoring protocol (METHODOLOGY.md, scoring.py). Its version is
# scoring.PROTOCOL_VERSION - two components, printed in the page header, the footer, the PDF and a
# <meta name="bench-build"> tag; this file never spells the version out:
#   * a cell is its BASE attempt (scoring.score_cell); larger-budget retries are shown, never counted;
#   * the coding score is the base tasks; the WTF tasks are a separate column and never enter the integral;
#   * a test whose definition is annulled (MT.annulment) is shown as annulled, with the reason, and is in
#     no score, no count and no denominator - WTF is "x of 4" while task E is annulled;
#   * a model registered as unranked (models_meta.json -> run_conditions) is shown with its score and
#     its conditions, without a place, outside every tie group and outside the integral ranking;
#   * a cell whose scored generation used more tokens than the table's budget is marked (cell["ob"]);
#   * integral I = weighted mean of the per-suite pass fractions, with a 95% interval for I itself
#     (the per-suite Wilson intervals combined by the square-and-add rule, MT.integral_interval);
#   * one generation per cell: a cell that holds several samples stops the build (MT.load_rows
#     refuses such rows; sampled runs live in results_study_* / results_v2_* and have their own tools);
#   * positions are tie groups ("54-58"); a tie is ordered by label, never by tok/s. With the
#     "collapse families" switch on - the page's default - every table of the page counts a family once;
#   * tok/s is a column of its own, shown with the GPU placement it was measured on where the
#     runner recorded one (meta.devices); it never orders anything;
#   * a lost cell whose generation did not finish says which of the three kinds it is
#     (scoring.stop_kind: token budget / engine "length" / engine abort) - one label for all of
#     them called an aborted generation "cut at the token limit";
#   * a model that did not run a suite is unranked there, not scored 0;
#   * an unregistered model (no VRAM entry in models_meta.json) FAILS the build.
#
#   python -B master_table.py                 (grades coding -> master_cells.json; cached, parallel)
#   python -B build_combined.py [--out-dir DIR] [--no-pdf]
import argparse, json, os, re, struct, sys

BENCH = os.path.dirname(os.path.abspath(__file__))

_ap = argparse.ArgumentParser(description="Build the combined report (HTML + PDF) under the scoring protocol "
                                          "(its version, scoring.PROTOCOL_VERSION, is printed on the page).")
_ap.add_argument("--out-dir", default=BENCH,
                 help="where benchmark_combined.html / benchmark_combined_report.pdf are written "
                      "(default: the benchmark directory, i.e. the published files)")
_ap.add_argument("--data-dir", default=BENCH,
                 help="read results_*.jsonl, models_meta.json and master_cells.json from here")
_ap.add_argument("--cells", default=None,
                 help="coding cells written by master_table.py (default: <data-dir>/master_cells.json)")
_ap.add_argument("--code-dir", default=None,
                 help="take grader_text.py / grader_reason.py and tests_*.json from this directory instead "
                      "(to measure another version of the graders)")
_ap.add_argument("--allow-stale", action="store_true",
                 help="build even though master_cells.json does not match the current corpus / grader, "
                      "or records rows on which the coding grader crashed")
_ap.add_argument("--no-pdf", action="store_true", help="write only the HTML page")
_ap.add_argument("--v2-table", default=None,
                 help="the table of Benchmark v2.0 that v2/aggregate.py wrote (v2_table.json), shown on the tab "
                      "'Benchmark 26.12' (default: <data-dir>/v2_table.json; without that file the tab says that no table "
                      "has been built)")
ARGS = _ap.parse_args()
OUT = os.path.abspath(ARGS.out_dir)
DATA = os.path.abspath(ARGS.data_dir)
os.makedirs(OUT, exist_ok=True)

if BENCH in sys.path:
    sys.path.remove(BENCH)
sys.path.insert(0, BENCH)
import scoring
import master_table as MT
import math
from decimal import Decimal, ROUND_HALF_UP
from functools import cmp_to_key
import page_strings as PSTR   # the words of the web page, Russian and English
MT._safe_streams()                 # a message with text the console cannot encode must not stop the build
# Graders (and whatever they import) are looked up in --code-dir first, then here. The path is
# extended only AFTER the two imports above: a --code-dir such as the pre-audit backup holds its
# own, older master_table.py, and that is not the one this build must run with.
if ARGS.code_dir:
    sys.path.insert(0, os.path.abspath(ARGS.code_dir))
from grader_text import grade_one as grade_text
from grader_reason import grade_one as grade_reason
from test_descriptions import DESCRIPTIONS as TESTDESC
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily

WIN = r"C:\Windows\Fonts"
pdfmetrics.registerFont(TTFont("AR", os.path.join(WIN, "arial.ttf")))
pdfmetrics.registerFont(TTFont("ARB", os.path.join(WIN, "arialbd.ttf")))
pdfmetrics.registerFont(TTFont("MON", os.path.join(WIN, "consola.ttf")))
registerFontFamily("AR", normal="AR", bold="ARB")

def die(msg):
    """Stop the build. A report built from inconsistent inputs is worse than no report."""
    sys.stderr.write("\nBUILD FAILED: " + msg.rstrip() + "\n")
    sys.exit(1)

# tests_*.json: from --code-dir when given, otherwise next to the data (same rule as master_table.py)
TESTS_DIR = os.path.abspath(ARGS.code_dir) if ARGS.code_dir else DATA

# Model metadata (canon slug / display label / VRAM GB / family) lives in models_meta.json so new
# models are registered by editing data, not this generator (A7 reproducibility).
_meta = json.load(open(os.path.join(DATA, "models_meta.json"), encoding="utf-8"))
CANON = _meta["canon"]
LABEL = _meta["label"]
VRAM = _meta["vram"]
# family id -> {"label", "base": [keys], "derivatives": [keys]}. A family is one upstream model plus
# its finetunes / abliterations / merges / requants. 27 of the 230 rows are Qwen3.8-27B in one form
# or another; the page collapses such a family to its best row (the default since 2026-12-06; a
# switch shows every row). Only families registered here are collapsed: a derivative whose base is
# not confirmed in the registry stays a row of its own.
FAMILY = {k: v for k, v in _meta.get("family", {}).items() if isinstance(v, dict)}   # "_about" is a note
FAM_OF = {}
FAM_BASE = set()          # the upstream model itself (and its other-engine runs), as opposed to derivatives
for _fid, _f in FAMILY.items():
    FAM_BASE.update(_f.get("base", []))
    for _k in list(_f.get("base", [])) + list(_f.get("derivatives", [])):
        if _k in FAM_OF and FAM_OF[_k] != _fid:
            die("models_meta.json: %r is listed in two families (%s and %s)" % (_k, FAM_OF[_k], _fid))
        FAM_OF[_k] = _fid
# Rows that were NOT generated under the corpus conditions (temperature 0.2 sent by the runner, the
# suite's token budget): canon key -> what differed, in the page's language. The rows themselves
# record nothing about it (they predate the meta block), so it is registered as data and the page
# says it next to the statement it is an exception to - see SAMPLING_NOTE below.
# MT.read_run_conditions: {canon key: {"note": what differed, "unranked": bool}}.
try:
    RUN_COND = MT.read_run_conditions(_meta)
except MT.DefinitionError as e:     # "unranked" written as something that is neither true nor false
    die(str(e))
# Rows shown WITHOUT a place (third report of the auditor, error 5): the score and the conditions
# are printed, but the row is in no ranking - no tie group of any matrix counts it, the superscript
# places skip it, and the integral table lists it at the bottom whatever the weights are.
UNRANKED = {k for k, v in RUN_COND.items() if v["unranked"]}

def canon(tag):
    return MT.canon_key(tag, CANON)

def _model_row(raw, cells, ids):
    """One table row: a model's cells in one suite plus the aggregates every table needs.
    `ids` are the tests that COUNT (annulled ones are not among them)."""
    s = MT.summarize(cells, ids)
    k = canon(raw)
    s.update({"k": k, "raw": raw, "label": LABEL.get(k, raw), "cells": cells,
              # the suite score as a pass fraction; None while the suite is incomplete (see MT.summarize)
              "frac": (s["passes"] / s["n"]) if s["complete"] else None,
              # shown without a place (UNRANKED): the score is printed, the row is ranked nowhere
              "nr": k in UNRANKED})
    return s

def load_coding():
    """Coding cells come from master_table.py (master_cells.json): running model code is slow and
    sandboxed, so it is done once, there, cached - this script only presents the result.
    -> (every test in column order, the base tasks that count, the WTF tasks that count,
        {annulled test id: {date, reason}}, rows)"""
    try:
        # refuses a master_cells.json that no longer matches the corpus / the grader (see MT.load_cells)
        blob = MT.load_cells(ARGS.cells, DATA, ARGS.code_dir, ARGS.allow_stale, warn=print)
    except MT.CellsError as e:
        die(str(e))
    order, base, wtf = blob["order"], blob["base"], blob["wtf"]
    out = []
    for raw, rec in blob["models"].items():
        r = _model_row(raw, rec["cells"], base)
        if not r["attempted"]:
            continue
        # WTF: its own number, x passed out of the tasks that count and how many were attempted.
        # Never added to the score.
        r["wtf"] = MT.summarize(rec["cells"], wtf)
        out.append(r)
    return order, base, wtf, blob.get("annulled") or {}, blob, out

def load_suite(tests_file, results_file, grade_fn, budget):
    """-> (every test in column order, the tests that count, {annulled test id: {date, reason}}, rows)"""
    tests = {t["id"]: t for t in json.load(open(os.path.join(TESTS_DIR, tests_file), encoding="utf-8"))["tests"]}
    try:
        ann = MT.annulled_tests(tests)      # DefinitionError (a StudyDataError) on an "annulled" record nobody documented
        order = [t for t in tests if t not in ann]
        cells, models, _ = MT.load_rows([results_file], DATA, tests, warn=print)
    except MT.StudyDataError as e:
        die(str(e))
    # same function as coding: base attempt only, retries reported separately
    scored = MT.score_rows(tests, cells, MT.make_grade(grade_fn), table_budget=budget)
    out = [r for r in (_model_row(m, scored[m], order) for m in models if scored.get(m)) if r["attempted"]]
    return list(tests), order, ann, out

# x_order = the tests that count; x_cols = every column that is shown, annulled tests included
c_all, c_base, c_wtf, c_ann, CELLS_BLOB, coding = load_coding()
c_order = c_all
c_cols = [t for t in c_all if not MT.is_wtf(t)]
w_cols = [t for t in c_all if MT.is_wtf(t)]
t_cols, t_order, t_ann, text = load_suite("tests_text.json", "results_text.jsonl", grade_text, MT.TABLE_BUDGET["text"])
r_cols, r_order, r_ann, reason = load_suite("tests_reason3.json", "results_reason3.jsonl", grade_reason, MT.TABLE_BUDGET["reason"])
SUITES = (("c", coding), ("t", text), ("r", reason))
ANN = {"c": c_ann, "t": t_ann, "r": r_ann}
LKEY = {"c": "coding", "t": "text", "r": "reason"}
NC, NT, NR, NW = len(c_base), len(t_order), len(r_order), len(c_wtf)

def ru_n(n, one, few, many):
    """Russian plural: ru_n(4, "задача", "задачи", "задач") -> "4 задачи"."""
    n10, n100 = n % 10, n % 100
    word = one if n10 == 1 and n100 != 11 else few if 2 <= n10 <= 4 and not 12 <= n100 <= 14 else many
    return "%d %s" % (n, word)

def ann_note(suite):
    """What the page says about the annulled tests of a suite: "WE аннулирована 06.12.2026: причина"; "" for none."""
    out = []
    for tid, a in ANN[suite].items():
        when = ""
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})$", a.get("date") or "")
        if m:
            when = " %s.%s.%s" % (m.group(3), m.group(2), m.group(1))
        out.append("%s аннулирована%s%s" % (short_cols([tid])[0], when, (": " + a["reason"].rstrip(".")) if a.get("reason") else ""))
    return "; ".join(out)

def wtf_what():
    """'5 задач' / '4 задачи (ещё 1 аннулирована)' - how many WTF tasks count, said from the test definitions."""
    n_ann = len(w_cols) - NW
    return ru_n(NW, "задача", "задачи", "задач") + (" (ещё %d %s)" % (n_ann, "аннулирована" if n_ann == 1 else "аннулированы") if n_ann else "")

# The coding pill says "32 задачи · WTF отдельно"; WTF is an acronym nobody can be expected to expand,
# so the full name lives in a tooltip instead of stretching the badge on a 375px screen.
def mxc_tip():
    return (' title="Балл кодинга — %s. WTF-2026 — AtCoder World Tour Finals '
            '(финал мирового тура AtCoder): задачи, которые получала только часть моделей; в счёт идут %s. '
            'Они показаны отдельной колонкой WTF (пройдено/%d) и не входят ни в балл, ни в место, '
            'ни в интегральную оценку. Звёздочка после балла (например 29/%d*3) — у скольких потерянных '
            'задач генерация НЕ ЗАКОНЧИЛАСЬ САМА: дошла до лимита токенов, остановлена движком по длине '
            'или прервана движком (разбивка — в подсказке у звёздочки). '
            'Стрелка (↑2) — сколько потерянных задач проходит при повторе с увеличенным бюджетом; '
            'в балл это не входит."' % (ru_n(NC, "базовая задача", "базовые задачи", "базовых задач"), wtf_what(), NW, NC))

# Two different runs can normalise to the SAME canonical key - e.g. the llama.cpp label "Qwen3.8-27B"
# and the Ollama tag "qwen3.8:27b" both became "qwen3.8-27b", because ":" and "-" normalise alike.
# That is not cosmetic: the position map and the integral-score map are plain dicts keyed by r["k"],
# so the second entry silently overwrites the first and the integral score is computed from whichever
# run happened to be loaded last. Fix collisions in models_meta.json (give one run its own canon key).
def _check_key_collisions():
    bad = []
    for name, lst in SUITES:
        seen = {}
        for r in lst:
            if r["k"] in seen:
                bad.append("  %-2s key=%s : %r (%s/%s) vs %r (%s/%s)" %
                           (name, r["k"], seen[r["k"]]["raw"], MT.fmt_num(seen[r["k"]]["passes"]), seen[r["k"]]["n"],
                            r["raw"], MT.fmt_num(r["passes"]), r["n"]))
            else:
                seen[r["k"]] = r
    return bad

# An UNREGISTERED model is one with no VRAM value in models_meta.json. Until 2026-12-05 the build
# carried on with VRAM = 0 and the raw tag as the label: six such rows (a 33B model among them)
# passed the "fits 6 GB" filter and reordered 47 of the 49 legitimate rows there. Registration is
# data the page cannot guess, so the build stops and says exactly what to add. A value that is
# not a positive number is the same defect written down explicitly, and is refused the same way.
def _check_registered():
    miss = {}
    for _, lst in SUITES:
        for r in lst:
            v = VRAM.get(r["k"])
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0:
                miss.setdefault(r["k"], set()).add(r["raw"])
    return ["  %s   (corpus tag: %s)" % (k, ", ".join(sorted(v))) for k, v in sorted(miss.items())]

# One generation per cell. The text and reasoning rows went through MT.load_rows, which refuses a
# row with a sample index; the coding cells come from a file, so the same rule is checked on what
# the file holds. A model scored on several samples has a fractional score that falls between the
# tiers of the models scored on one, and the page would have to explain two kinds of score.
_multi = sorted({r["raw"] for _, lst in SUITES for r in lst for c in r["cells"].values()
                 if c.get("k", 1) != 1 or 0 < c["f"] < 1})
if _multi:
    die("%d model(s) have cells that hold several samples: %s.\nThe published tables are one generation per "
        "cell (METHODOLOGY.md 2.1, 2.13). Sampled runs belong in results_study_*.jsonl or results_v2_*.jsonl, "
        "not in a corpus file; remove those rows and re-run  python -B master_table.py ."
        % (len(_multi), ", ".join(_multi[:10]) + (" ..." if len(_multi) > 10 else "")))

_bad = _check_key_collisions()
if _bad:
    die("canonical key collision - two different runs share one key, so one would overwrite the other "
        "in every position and in the integral score:\n" + "\n".join(_bad) +
        "\nGive one of them its own key in models_meta.json -> \"canon\".")
_bad = _check_registered()
if _bad:
    die("%d model(s) in the corpus are not registered in models_meta.json (no positive VRAM value):\n%s\n"
        "For each one add to models_meta.json:  \"canon\": {\"<corpus tag>\": \"<key>\"},  "
        "\"label\": {\"<key>\": \"<display name>\"},  \"vram\": {\"<key>\": <GB, weights + KV cache>}.\n"
        "Without a VRAM value the GPU-memory filter would treat the model as needing 0 GB."
        % (len(_bad), "\n".join(_bad)))

# Positions. Only COMPLETE suites are ranked (a model half-way through a suite has no comparable
# score yet). Equal scores share a tie group: "54-58", not five consecutive places decided by tok/s.
# A row registered as unranked (UNRANKED) is not ranked either: it is listed after the ranked rows,
# with its score, and no tie group counts it - the groups are formed from the other rows alone.
def _rank(lst):
    ranked = MT.rank_groups([r for r in lst if r["complete"] and not r["nr"]], lambda r: r["frac"], lambda r: r["label"])
    rest = sorted((r for r in lst if not r["complete"] or r["nr"]), key=lambda r: (r["label"].lower(), r["label"]))
    for r in rest:
        r["pos"] = None
    lst[:] = ranked + rest
for _, lst in SUITES:
    _rank(lst)
def pos_str(pos):
    return "—" if pos is None else MT.fmt_pos(pos).replace("-", "–")
RANK = {l: {r["k"]: pos_str(r["pos"]) for r in lst if r["pos"]} for l, lst in SUITES}
def xref(k, exclude):
    return ", ".join("%s:%s" % (l, RANK[l][k]) for l in ("c", "t", "r") if l != exclude and k in RANK[l])

TIERS = [8, 16, 24, 32, 48]
def fit_tier(v):
    for t in TIERS:
        if v <= t:
            return t
    return 0
TIERHEX = {8: "#c8e6c9", 16: "#dcedc8", 24: "#fff9c4", 32: "#ffe0b2", 48: "#ffcc80", 0: "#ffcdd2"}
GREEN, GREEN_T = colors.HexColor("#c8e6c9"), colors.HexColor("#1b5e20")
RED, RED_T = colors.HexColor("#ffcdd2"), colors.HexColor("#b71c1c")
GREY, GREY_T = colors.HexColor("#eceff1"), colors.HexColor("#78909c")      # an annulled task: neither passed nor lost

def short_cols(order):
    out = []
    for c in order:
        if c.startswith("t_longctx_early"):
            out.append("LE")
        elif c.startswith("t_longctx_late"):
            out.append("LL")
        elif c.startswith("wtf_"):
            out.append("W" + c.split("_")[1][0].upper())  # wtf_a_mincut -> WA
        else:
            m = re.match(r"t0*(\d+)", c)
            out.append(m.group(1) if m else c[:3])
    return out

def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

styles = getSampleStyleSheet()
H = ParagraphStyle("H", parent=styles["Title"], fontName="ARB", fontSize=15)
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontName="ARB", fontSize=12)
P = ParagraphStyle("P", parent=styles["Normal"], fontName="AR", fontSize=9, leading=12)
PS = ParagraphStyle("PS", parent=styles["Normal"], fontName="AR", fontSize=7.5, leading=10)
MCELL = ParagraphStyle("MCELL", parent=styles["Normal"], fontName="AR", fontSize=7, leading=8)

def cell_state(c):
    """'g' passed, 'r' lost. (One generation per cell: there is no third state - see _multi above.)"""
    return "g" if c["f"] >= 1 else "r"

# Why a LOST attempt did not finish by itself (scoring.stop_kind through MT.lost_stop_kinds). Three
# different things, and the page used to call all of them "cut at the token limit":
#   cap      the generation produced exactly as many tokens as its budget allowed;
#   length   the engine reported done_reason "length" (token budget or context window exhausted);
#   aborted  text came back with no token statistics and no stop reason: the engine gave up
#            mid-generation (Ollama's repetition guard, or the runner process died).
KIND_RU = {"cap": "дошла до лимита токенов",
           "length": "остановлена движком по длине (исчерпан бюджет токенов или окно контекста)",
           "aborted": "прервана движком: текст есть, но нет ни счётчика токенов, ни причины остановки "
                      "(защита Ollama от повторов или падение раннера)"}
KIND_SHORT = {"cap": "на лимите токенов", "length": "остановлено движком по длине", "aborted": "прервано движком"}
KIND_CLS = {"cap": "tc", "length": "tl", "aborted": "ta"}
KIND_PDF = {"cap": "*", "length": "~", "aborted": "!"}

def kinds_of(cell):
    """The stop kinds of a LOST cell, [] when it finished by itself or passed."""
    if cell is None or cell["f"] >= 1:
        return []
    return [k for k in (cell.get("sk") or "").split("+") if k in KIND_RU]

# the kind of stop when every unfinished task of a row stopped the same way: after "все N —" / "обе —", and for one task
KIND_ALL = {"cap": "на лимите токенов", "length": "остановлены движком по длине", "aborted": "прерваны движком"}
KIND_ONE = {"cap": "на лимите токенов", "length": "остановлена движком по длине", "aborted": "прервана движком"}

def unfin_title(r):
    """Tooltip of the *N marker: how many lost tasks did not finish, split by kind. The number leads and its words agree
    with it (ru_n): "5 задач не закончились сами (все 5 — на лимите токенов)"; several kinds are listed with their counts.
    (Until the live check of 2026-12-11 it read "не закончилось само задач: 5 (на лимите токенов: 5). Это не то же самое,
    что ..."; "не то же, что" - the words of the method block - keeps the page within its size: a row with a *N mark
    carries this tip, a few hundred of them.)"""
    n, kinds = r["unfin"], r["unfin_kinds"]
    head = ru_n(n, "задача не закончилась сама", "задачи не закончились сами", "задач не закончились сами")
    if len(kinds) == 1 and list(kinds.values())[0] == n:
        k = list(kinds)[0]
        why = KIND_ONE[k] if n == 1 else ("обе — " if n == 2 else "все %d — " % n) + KIND_ALL[k]
    else:
        why = "; ".join("%s: %d" % (KIND_SHORT[k], c) for k, c in kinds.items())
    return "%s (%s). Это не то же, что неверный ответ: модель не остановилась сама" % (head, why)

def dev_tag(by_dev):
    """Speed conditions for one table row. by_dev = {placement: mean tok/s}, placement as recorded
    in meta.devices ("1", "0,1") or "?" for attempts with no record.
    -> (tag, tooltip): ("1к", ...) one card, ("2к", ...) two cards, ("1–2к", ...) mixed,
       ("", "") when no attempt of the row records its placement (every row of the corpus so far:
       it was written by runners that did not record it)."""
    known = {d: v for d, v in by_dev.items() if MT.n_devices(d)}
    if not known:
        return "", ""
    ns = sorted({MT.n_devices(d) for d in known})
    tag = ("%dк" % ns[0]) if len(ns) == 1 else "%d–%dк" % (ns[0], ns[-1])
    def one(d, v):
        n = MT.n_devices(d)
        return "%s (устройства CUDA %s): %d ток/с" % ("одна карта" if n == 1 else "%d карты" % n, d, round(v))
    parts = [one(d, v) for d, v in sorted(known.items(), key=lambda kv: (MT.n_devices(kv[0]), kv[0]))]
    if "?" in by_dev:
        parts.append("размещение не записано: %d ток/с" % round(by_dev["?"]))
    lead = "Размещение прогона на видеокартах" if len(parts) == 1 else "Скорость измерена в разных размещениях, одно среднее по ним — не одно число"
    return tag, "%s. %s" % (lead, "; ".join(parts))

def placement_note():
    """What the page and the PDF say about where the 1к / 2к tag comes from - counted from the rows
    of THIS build, not stated as a date.

    Until the repair of 2026-12-06 both said, in Russian, that the runner records the placement
    "since protocol v2". The page dates protocol v2 to 05.12.2026, so that read as "rows written
    since then carry it" - while no row of the corpus does: the runners that write meta.devices
    are a separate deployment (METHODOLOGY.md 2.13), and the corpus was written by the runners
    before them. The sentence now says who writes the field and how many rows of these tables
    have it; with none it says so."""
    rows = [r for _, lst in SUITES for r in lst]
    tagged = sum(1 for r in rows if dev_tag(r["by_dev"])[0])
    who = ("размещение записывают в строку результата новые раннеры (meta.devices); "
           "раннеры, которыми собран корпус, его не записывали")
    if not tagged:
        return who + ". В этих таблицах строк с записанным размещением нет"
    return who + ". В этих таблицах размещение записано у %d из %d строк; без метки оно не записано" % (tagged, len(rows))

PLACEMENT_NOTE = placement_note()

def score_txt(r):
    """'30/32' for a complete suite; an incomplete one shows what was attempted: '18/20'."""
    return "%s/%d" % (MT.fmt_num(r["passes"]), r["n"] if r["complete"] else r["attempted"])

def wtf_txt(w):
    """'1/4'; '0/4 (2)' when only 2 of the 4 tasks that count were attempted; '' when the model never
    got one of them. The denominator is the number of WTF tasks that count (an annulled one is not
    among them)."""
    if not w or not w["attempted"]:
        return ""
    s = "%s/%d" % (MT.fmt_num(w["passes"]), w["n"])
    return s if w["attempted"] == w["n"] else "%s (%d)" % (s, w["attempted"])

# A cell whose scored generation used more tokens than the table allows a task (cell["ob"], see
# MT.over_budget): the row was generated under a larger budget than the rest of the table. The
# verdict stays; the cell says so. "+" in the PDF, a corner mark and a tooltip on the page.
# The wording is about the GENERATION and about this CELL (repair after the review of 2026-12-07):
# three of the four marked cells of the corpus are empty answers after 20,375 / 24,000 tokens, which
# "ответ занял" misdescribed, and a marked cell says nothing about the budget of the row's other cells.
OB_RU = "генерация заняла %s токенов — больше бюджета таблицы (%s на задачу): эта ячейка получена с бюджетом больше табличного"

def ob_title(cell, suite):
    sp = lambda n: "{:,}".format(int(n)).replace(",", " ")
    return OB_RU % (sp(cell["ev"]) if cell.get("ev") else "больше", sp(MT.TABLE_BUDGET[LKEY[suite]]))

def nr_title(k):
    """Tooltip of an unranked row: why it has no place."""
    return "вне зачёта — без места и вне групп равных: " + RUN_COND[k]["note"].rstrip(".")

def matrix_table(letter, lst, base, wtf=()):
    # Column order makes the scoring rule visible: the score sits right after the tasks it counts,
    # and the WTF block comes after it with its own total. `base` and `wtf` are the columns SHOWN:
    # an annulled test keeps its column (header in brackets, grey cells) and counts nowhere.
    cols = list(base) + list(wtf)
    nb, nw = len(base), len(wtf)
    ann = ANN[letter]
    hd = lambda ids: ["(%s)" % s if t in ann else s for t, s in zip(ids, short_cols(ids))]
    head = ["№", "Модель", "VRAM", "GPU"] + hd(base) + ["Балл"] + hd(wtf) + (["WTF"] if nw else []) + ["ток/с*", "Ток/зад"]
    c0 = 4                                   # first task column
    csc = c0 + nb                            # score column
    cw0 = csc + 1                            # first WTF column
    data = [head]
    st = [("FONT", (0, 0), (-1, 0), "ARB", 6.5), ("FONT", (0, 1), (-1, -1), "AR", 7),
          ("FONT", (c0, 1), (-1, -1), "MON", 6.3), ("FONT", (0, 1), (0, -1), "MON", 6.3), ("FONT", (2, 1), (3, -1), "MON", 7),
          ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#37474f")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
          ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("ALIGN", (1, 0), (1, -1), "LEFT"),
          ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cfd8dc")),
          ("TOPPADDING", (0, 0), (-1, -1), 1.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.6),
          ("LEFTPADDING", (c0, 0), (-1, -1), 1), ("RIGHTPADDING", (c0, 0), (-1, -1), 1),
          ("LEFTPADDING", (0, 0), (0, -1), 1), ("RIGHTPADDING", (0, 0), (0, -1), 1)]
    if nw:
        st.append(("BACKGROUND", (cw0, 0), (cw0 + nw, 0), colors.HexColor("#5c6bc0")))
    for i, r in enumerate(lst, 1):
        vr = VRAM[r["k"]]; ft = fit_tier(vr)
        x = xref(r["k"], letter)
        sup = (' <super><font size=5 color="#185fa5">%s</font></super>' % x) if x else ""
        # an unranked row says so next to its name; the reason is in the legend above the tables
        out_of = ' <font size=5.5 color="#b71c1c">вне зачёта‡</font>' if r["nr"] else ""
        row = [pos_str(r["pos"]), Paragraph("%s%s%s" % (esc(r["label"]), out_of, sup), MCELL), str(vr), (str(ft) if ft else ">48")]
        for j, c in enumerate(cols):
            if j == nb:
                row.append(None)                 # placeholder, the score goes here (filled below)
            cell = r["cells"].get(c)
            if cell is None:
                row.append("-")
                continue
            # a cell without a speed is not "0 tok/s"; a speed at or above MT.SPEED_CAP is a sentinel of a failed
            # measurement, not a speed (external audit 5.4, 2026-12-11: the PDF printed 1000000 in a cell)
            t = str(round(cell["tok"])) if cell["tok"] and cell["tok"] < MT.SPEED_CAP else "–"
            if c in ann:
                row.append(t)                    # an annulled task: the number, no verdict mark
                continue
            # ^ lost, but passes on a larger-budget retry (not counted)
            # * ~ ! lost and the generation did not finish: token cap / engine "length" / engine abort
            # + the generation used more tokens than the table's budget (passed or lost)
            ks = kinds_of(cell)
            row.append(t + ("^" if cell["f"] < 1 and cell["rt"] else KIND_PDF[ks[0]] if ks else "") + ("+" if cell.get("ob") else ""))
        if nw == 0:
            row.append(None)
        uf, rs = r["unfin"], r["rescued"]
        row[csc] = score_txt(r) + (("*%d" % uf) if uf else "") + (("^%d" % rs) if rs else "") + ("" if r["complete"] else "†")
        if nw:
            row.append(wtf_txt(r.get("wtf")) or "-")
        dtag = dev_tag(r["by_dev"])[0]
        row.append((str(round(r["avg"])) + (" " + dtag if dtag else "")) if r["avg"] else "-")
        row.append(str(r["etok"] or "-"))
        data.append(row)
        st.append(("BACKGROUND", (3, i), (3, i), colors.HexColor(TIERHEX.get(ft, "#ffcdd2"))))
        for j, c in enumerate(cols):
            cell = r["cells"].get(c)
            if cell is None:
                continue
            col = c0 + j + (1 if j >= nb else 0)
            bg, fg = (GREY, GREY_T) if c in ann else {"g": (GREEN, GREEN_T), "r": (RED, RED_T)}[cell_state(cell)]
            st.append(("BACKGROUND", (col, i), (col, i), bg))
            st.append(("TEXTCOLOR", (col, i), (col, i), fg))
    avail = 812.0
    # score column 46pt: "16/32*16^2" is ~40pt at Consolas 6.3, and a Table cell holding a plain
    # string does not wrap - it would overflow the cell instead.
    fixed = 30 + 118 + 22 + 20 + 46 + (34 if nw else 0) + 30 + 30
    n = nb + nw
    cw = max(10.5, (avail - fixed) / n)
    widths = [30, 118, 22, 20] + [cw] * nb + [46] + [cw] * nw + ([34] if nw else []) + [30, 30]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle(st))
    return t

# ---- what the reader is told before the tables: the same facts on the page (the banner) and in the PDF
def ru_date(iso):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})$", iso or "")
    return "%s.%s.%s" % (m.group(3), m.group(2), m.group(1)) if m else (iso or "")

PROTO = scoring.PROTOCOL_VERSION
PROTO_SINCE = ru_date(MT.protocol_date())

def top_group(lst):
    """The best tie group of one suite, from the ranked rows of THIS build:
    {"score": "32/32", "n": rows in the group, "nfam": the same with every registered family counted
     once (how the page counts by default), "of": ranked rows}; None when nothing is ranked."""
    ranked = [r for r in lst if r["pos"]]
    top = [r for r in ranked if r["pos"][0] == 1]
    if not top:
        return None
    return {"score": "%s/%d" % (MT.fmt_num(top[0]["passes"]), top[0]["n"]), "n": len(top), "of": len(ranked),
            "nfam": len({FAM_OF.get(r["k"], "\x00" + r["k"]) for r in top})}

TOP = {l: top_group(lst) for l, lst in SUITES}
SUITE_RU = {"c": "кодинг", "t": "текст", "r": "ризонинг"}
# Benchmark v2.0 = the next-generation TASK SETS under bench\v2 (unrelated to the protocol version).
# Whether a run exists is read from the data directory, so the sentence about it cannot outlive the
# first run. bench_v2.ps1 writes results_v2_<suite>.jsonl (the primary arm, no sampler fields sent),
# results_v2_<suite>_protocol.jsonl (the comparison arm, temperature 0.2 sent) and, for the agentic
# suite, an error log next to the results (results_v2_agentic.jsonl.errors.jsonl).
def v2_result_files(directory):
    """-> (primary, comparison): the names of the Benchmark v2.0 result files in `directory` that
    hold at least one row, sorted.

    A result file is named results_v2_<suite>.jsonl - letters, digits and "_" between the prefix
    and the extension, so the error log of the agentic suite (...jsonl.errors.jsonl) is not one.
    A file counts only when it holds a row: a line that is a JSON object naming a model and a test.
    An empty file left by a run that was stopped before its first answer is not a run.
    (Until the review of 2026-12-07 every name that began with results_v2_ and ended in .jsonl
    counted, rows or not.)"""
    primary, comparison = [], []
    for f in sorted(os.listdir(directory)):
        if not re.match(r"results_v2_[a-z0-9_]+\.jsonl$", f.lower()):
            continue
        has_row = False
        try:
            with open(os.path.join(directory, f), encoding="utf-8-sig") as fh:
                for ln in fh:
                    ln = ln.strip()
                    if not ln:
                        continue
                    try:
                        r = json.loads(ln)
                    except ValueError:
                        continue
                    if isinstance(r, dict) and r.get("model") and r.get("test_id"):
                        has_row = True
                        break
        except OSError:
            continue
        if has_row:
            (comparison if f.lower().endswith("_protocol.jsonl") else primary).append(f)
    return primary, comparison

V2_PRIMARY, V2_COMPARE = v2_result_files(DATA)
V2_RESULTS = sorted(V2_PRIMARY + V2_COMPARE)

# ---- Benchmark 26.12 = Benchmark v2.0 (the owner, 2026-12-13: the site has two tabs, "Benchmark 26.12" for
# Benchmark v2.0 and "Benchmark 26.09" for everything the page showed before). The tab shows the table that
# v2/aggregate.py wrote (v2_table.json) and nothing else: every number on it is a number of that file. This build
# computes no score of Benchmark v2.0; it orders the ranked models by their I to give the places, and it counts,
# for the models of the run (v2/pool.json), how many of the five suites are ready.
V2_TAB = "Benchmark 26.12"
V2_OLD_TAB = "Benchmark 26.09"
V2_SUITES = ("coding", "reasoning", "text", "longctx_code", "agentic")


def _v2f(x):
    """A number of the table as the tab prints it (and as its places are decided)."""
    return "%.3f" % x

V2_TABLE_FILE = os.path.abspath(ARGS.v2_table) if ARGS.v2_table else os.path.join(DATA, "v2_table.json")


def v2_pool():
    """The models of the first run of Benchmark v2.0 (v2/pool.json): [{"line", "name", "tag"}], in the plan's order."""
    try:
        pool = json.load(open(os.path.join(BENCH, "v2", "pool.json"), encoding="utf-8"))["pool"]
    except (OSError, ValueError, KeyError) as e:
        die("v2/pool.json cannot be read (%s): the tab %s cannot say which models of the run are done" % (type(e).__name__, V2_TAB))
    tags = [p.get("tag") for p in pool]
    if not pool or len(set(tags)) != len(tags) or not all(isinstance(p.get("name"), str) and p.get("name") and t for p, t in zip(pool, tags)):
        die("v2/pool.json: every model needs a name and a tag of its own")
    if not all(re.fullmatch(r"[a-z]+", str(p.get("effort"))) and re.fullmatch(r"[a-z]+", str(p.get("effort_top", "x"))) for p in pool):
        die("v2/pool.json: every model needs the level of reasoning effort it ran at (effort; effort_top only when a higher one exists)")
    return pool


def v2_agentic_how(t):
    """How the table scored the agentic suite: "recorded" (--agentic-trust: the verdicts the harness wrote on the GPU
    machine), "docker" (the hidden tests replayed in a container here), or None (anything else)."""
    how = str(next((s.get("tests") or {} for s in t.get("suites") or [] if s.get("name") == "agentic"), {}).get("how") or "")
    if how.startswith("the verdicts the harness recorded"):
        return "recorded"
    if how.startswith("hidden tests replayed; isolation: docker"):
        return "docker"
    return None


def v2_table():
    """-> (table, sha256 of the file) or (None, None) when the file does not exist. The build stops when the file is
    not a table of the rules: the published table is the one of RUN_PLAN.md, section 5 - the five suites at the
    headline weights, both sampling arms apart, stage one at k = 3, the live sets, the scoring rules of this build."""
    if not os.path.isfile(V2_TABLE_FILE):
        return None, None
    import hashlib
    raw = open(V2_TABLE_FILE, "rb").read()
    try:
        t = json.loads(raw.decode("utf-8-sig"))
    except ValueError as e:
        die("%s is not JSON (%s)" % (V2_TABLE_FILE, e))
    bad = []
    if t.get("scoring_rules") != PROTO:
        bad.append("scored under the rules %r, this build is %s" % (t.get("scoring_rules"), PROTO))
    if [s.get("name") for s in t.get("suites") or []] != list(V2_SUITES):
        bad.append("its suites are %s, not the five" % [s.get("name") for s in t.get("suites") or []])
    if t.get("suites_left_out"):
        bad.append("suites left out: %s" % t.get("suites_left_out"))
    if t.get("default_weights") is not True:
        bad.append("not the headline weights")
    if t.get("split_arms") or t.get("arm") not in (None, "unpinned"):
        bad.append("not the primary arm (arm %r, split %r)" % (t.get("arm"), t.get("split_arms")))
    if t.get("min_k") != (t.get("rules") or {}).get("stage_one_k"):
        bad.append("ranked at k >= %r, the rule is %r" % (t.get("min_k"), (t.get("rules") or {}).get("stage_one_k")))
    if any((s.get("tests") or {}).get("set") != "live" for s in t.get("suites") or []):
        bad.append("a suite was scored on another set than the live one")
    if v2_agentic_how(t) not in ("recorded", "docker"):
        bad.append("the agentic suite was scored neither from the recorded verdicts nor by a replay in docker (RUN_PLAN.md, "
                   "section 4)")
    for m in t.get("models") or []:
        if m.get("ranked") and not (isinstance(m.get("I"), (int, float)) and isinstance(m.get("interval"), list)
                                    and len(m["interval"]) == 2 and isinstance(m.get("league"), int)):
            bad.append("ranked model %s without I, interval or league" % m.get("model"))
        for s in V2_SUITES:
            if not isinstance((m.get("suites") or {}).get(s), dict):
                bad.append("model %s has no entry for %s" % (m.get("model"), s))
    if bad:
        die("%s is not the table of the rules (RUN_PLAN.md, section 5): %s" % (V2_TABLE_FILE, "; ".join(bad[:4])))
    return t, hashlib.sha256(raw).hexdigest()


def v2_needs_k(t):
    """The models the rule of stage two still asks two more samples of ([] when stage two is over)."""
    return (t.get("stage_two") or {}).get("needs_k") or []


V2_POOL = v2_pool()
V2T, V2T_SHA = v2_table()


def v2_ready(m, min_k):
    """The suites of a table entry that are ready: every task scored, every cell at the samples of stage one."""
    return [s for s in V2_SUITES if (m.get("suites") or {}).get(s, {}).get("status") == "complete"
            and ((m.get("suites") or {}).get(s, {}).get("k_min") or 0) >= min_k]


def v2_rows():
    """-> (ranked, waiting). ranked: [(place, entry)] by I, highest first (an I equal as the page prints it, to three
    decimals, shares a group of places, ordered by name - two rows that read 0.873 never stand at 2 and 3); waiting: [(name, tag, ready suites, entry or None)] - the models of the run without a place, in the plan's
    order, then any other model of the table."""
    if V2T is None:
        return [], [(p["name"], p["tag"], [], None) for p in V2_POOL]
    names = {p["tag"]: p["name"] for p in V2_POOL}
    ent = {m["model"]: m for m in V2T["models"]}
    shown = lambda m: _v2f(m["I"])
    ranked = sorted((m for m in V2T["models"] if m.get("ranked")),
                    key=lambda m: (-float(shown(m)), names.get(m["model"], m["model"]).lower()))
    out, i = [], 0
    while i < len(ranked):
        j = i
        while j + 1 < len(ranked) and shown(ranked[j + 1]) == shown(ranked[i]):
            j += 1
        pos = str(i + 1) if i == j else "%d–%d" % (i + 1, j + 1)
        out += [(pos, m) for m in ranked[i:j + 1]]
        i = j + 1
    waiting = [(p["name"], p["tag"], v2_ready(ent[p["tag"]], V2T["min_k"]) if p["tag"] in ent else [], ent.get(p["tag"]))
               for p in V2_POOL if not (p["tag"] in ent and ent[p["tag"]].get("ranked"))]
    waiting += [(m["model"], m["model"], v2_ready(m, V2T["min_k"]), m) for m in V2T["models"]
                if m["model"] not in names and not m.get("ranked")]
    return out, waiting


V2_RANKED, V2_WAITING = v2_rows()
V2_DONE = sum(1 for _p, m in V2_RANKED if m["model"] in {p["tag"] for p in V2_POOL})
ON_PAGE = {r["k"]: r["label"] for _, lst in SUITES for r in lst}
EXC_ON_PAGE = [k for k in sorted(RUN_COND) if k in ON_PAGE]

def banner_facts():
    """The three statements of the banner, as plain text (the page wraps them in markup, the PDF
    prints them as a paragraph). Every number comes from the rows of this build."""
    one = "Одна генерация на ячейку, раннер отправлял температуру 0.2"
    if EXC_ON_PAGE:
        n_out = sum(1 for k in EXC_ON_PAGE if k in UNRANKED)
        one += " (%s измерен%s в других условиях%s)" % (
            ru_n(len(EXC_ON_PAGE), "строка", "строки", "строк"), "а" if len(EXC_ON_PAGE) == 1 else "ы",
            (" и показан%s вне зачёта" % ("а" if n_out == 1 else "ы")) if n_out == len(EXC_ON_PAGE) else "")
    one += "."
    parts = []
    for l in ("c", "t", "r"):
        g = TOP[l]
        if g:
            parts.append("%s — %s с %s%s" % (SUITE_RU[l], ru_n(g["n"], "модель", "модели", "моделей"), g["score"],
                                             (" (%d, если считать каждое семейство один раз)" % g["nfam"]) if g["nfam"] != g["n"] else ""))
    two = "Верхнюю группу делят: " + "; ".join(parts) + ". Этот набор задач модели внутри группы не различает."
    if V2T is not None:
        # since 2026-12-13 the table of Benchmark v2.0 is published, on a tab of its own
        three = ("%s (новые задачи, не менее 3 генераций на ячейку) — %s; его таблица — на вкладке «%s» "
                 "веб-страницы, в эти таблицы он не входит." % (
                     V2_TAB, ("%s, готовы все %d моделей" % ("первый этап прогона закончен" if v2_needs_k(V2T) else "оба этапа прогона закончены", len(V2_POOL)))
                     if V2_DONE >= len(V2_POOL)
                     else ("идёт прогон, готово %d из %d моделей" % (V2_DONE, len(V2_POOL))), V2_TAB))
    elif V2_RESULTS:
        files = ru_n(len(V2_RESULTS), "файл результатов", "файла результатов", "файлов результатов")
        if V2_COMPARE:
            files += ", из них %d — сравнительный режим с температурой 0.2" % len(V2_COMPARE)
        three = ("%s — новые задачи, не менее 3 генераций на ячейку — подготовлен, первые прогоны сделаны "
                 "(%s); в эти таблицы они не входят." % (V2_TAB, files))
    else:
        three = ("%s — новые задачи, не менее 3 генераций на ячейку — подготовлен и ещё не запускался: "
                 "ни одной модели на нём нет." % V2_TAB)
    return one, two, three

BANNER = banner_facts()

# The footnote of the speed column (question 9 of the third report): the header carries a visible
# mark and these words, not only a tooltip.
SPEED_MARK = "условия не унифицированы"
SPEED_FOOT = ("скорость измерялась в разных условиях — одна видеокарта или две, с ускоренным декодированием и без, разные движки "
              "и их версии, — поэтому между строками она сравнима лишь приблизительно; на место она не влияет и ничью не разбивает.")
_sp = lambda n: "{:,}".format(int(n)).replace(",", " ")
BUDGET_RU = "%s токенов в кодинге и ризонинге, %s в тексте" % (_sp(MT.TABLE_BUDGET["coding"]), _sp(MT.TABLE_BUDGET["text"])) \
    if MT.TABLE_BUDGET["coding"] == MT.TABLE_BUDGET["reason"] else \
    "%s токенов в кодинге, %s в ризонинге, %s в тексте" % tuple(_sp(MT.TABLE_BUDGET[k]) for k in ("coding", "reason", "text"))
# annulled tests and unranked rows, for the PDF legend ("" when there are none)
_ann_all = "; ".join(x for x in (ann_note(l) for l in ("c", "t", "r")) if x) if any(ANN.values()) else ""
ANN_PDF = (" Столбец в скобках — аннулированная задача (серые ячейки, в счёт и в знаменатель не входит): %s." % esc(_ann_all)) if _ann_all else ""
NR_PDF = "".join(" <b>‡ Вне зачёта</b> — %s: %s. Строка показана с баллом, но без места и вне групп равных." % (esc(ON_PAGE[k]), esc(RUN_COND[k]["note"].rstrip(".")))
                 for k in EXC_ON_PAGE if k in UNRANKED)

story = [Paragraph("Локальные LLM (GPU-стенд, RTX 5080+5090 / 48 ГБ) — три бенчмарка: кодинг · текст · ризонинг", H), Spacer(1, 5)]
story.append(Paragraph("<b>Что это за таблицы.</b> " + " ".join("(%d) %s" % (i, esc(s)) for i, s in enumerate(BANNER, 1)), P))
story.append(Paragraph("Ячейка = скорость (ток/с), <font color='#1b5e20'>зелёный = пройден</font>, <font color='#b71c1c'>красный = провален</font>. "
                       "Надстрочный индекс у имени модели — её место в <i>других</i> бенчмарках: <b>c</b> кодинг, <b>t</b> текст, <b>r</b> ризонинг "
                       "(напр. «c:3–7, r:5» = делит 3–7-е места в кодинге, 5-е в ризонинге). «GPU» = мин. видеопамять (вес+KV). "
                       "В этом PDF показаны все строки, и места посчитаны по всем строкам; страница по умолчанию сворачивает семейства "
                       "с подтверждённой базой и считает каждое один раз.", P))
story.append(Paragraph("<b>Протокол подсчёта " + esc(PROTO) + (" (с %s)" % PROTO_SINCE if PROTO_SINCE else "") + ".</b> Балл ячейки — только базовая попытка модели; повтор с увеличенным бюджетом токенов в балл не входит. "
                       "Знак <b>^</b> в красной ячейке: базовая попытка провалена, но повтор с большим бюджетом проходит (справочно). "
                       "Генерация, которая не закончилась сама, помечена по причине остановки: <b>*</b> — дошла до лимита токенов; "
                       "<b>~</b> — остановлена движком по длине (исчерпан бюджет токенов или окно контекста); "
                       "<b>!</b> — прервана движком (текст есть, но нет ни счётчика токенов, ни причины остановки: защита от повторов или падение раннера). "
                       "После балла: <b>*N</b> — у скольких потерянных задач генерация не закончилась сама (все три вида вместе), "
                       "<b>^N</b> — сколько проходит при повторе. Место (№) — группа равных: «54–58» значит, что пять моделей делят эти места; "
                       "внутри группы порядок алфавитный, скорость на место не влияет. <b>Колонка ток/с* — условия не унифицированы</b>: "
                       + SPEED_FOOT + " "
                       "«–» вместо числа в ячейке: скорость не записана или равна " + _sp(MT.SPEED_CAP) + " ток/с и выше (сбой замера, "
                       "в среднее не входит); вердикт ячейки от этого не меняется. "
                       "Метка «1к» / «2к» после числа — на скольких картах шёл прогон: " + PLACEMENT_NOTE + ". "
                       "Знак <b>+</b> после числа в ячейке: генерация заняла больше токенов, чем бюджет таблицы на задачу (" + BUDGET_RU + "), "
                       "то есть эта ячейка получена с бюджетом больше табличного. "
                       "Балл кодинга — " + ru_n(NC, "базовая задача", "базовые задачи", "базовых задач") + "; задачи финала AtCoder (WTF) получала только часть моделей, "
                       "поэтому они вынесены в отдельную колонку «WTF» (пройдено/" + str(NW) + ", в скобках — сколько запущено, если не все) и не входят ни в балл, ни в место."
                       + ANN_PDF + NR_PDF, P))
story.append(Spacer(1, 7))
for letter, title, lst, order, wtf in [("c", "Кодинг — %s (WTF отдельно, в балл не входит)" % ru_n(NC, "задача", "задачи", "задач"), coding, c_cols, w_cols),
                                       ("t", "Текст — %s" % ru_n(NT, "тест", "теста", "тестов"), text, t_cols, ()),
                                       ("r", "Ризонинг — %s (оригинальные)" % ru_n(NR, "тест", "теста", "тестов"), reason, r_cols, ())]:
    story.append(Paragraph(title, H2)); story.append(Spacer(1, 2))
    story.append(matrix_table(letter, lst, order, wtf)); story.append(Spacer(1, 11))

story.append(PageBreak())

DSUITES = [("coding", "Кодинг — %s + отдельно %s финала AtCoder (WTF, в балл не входят)" % (ru_n(NC, "задача", "задачи", "задач"), wtf_what()), c_order, c_ann),
           ("text", "Текст — %s" % ru_n(NT, "тест", "теста", "тестов"), t_cols, t_ann),
           ("reason", "Ризонинг — %s" % ru_n(NR, "тест", "теста", "тестов"), r_cols, r_ann)]

story.append(Paragraph("Краткое описание тестов", H2)); story.append(Spacer(1, 4))
story.append(Paragraph("Чёткая формулировка каждой задачи: исходные условия и что требуется получить на выходе. "
                       "Подробное описание, правильный ответ и способ проверки — в Приложении ниже.", P))
def ann_line(a):
    """'Задача аннулирована 06.12.2026 и не засчитывается: причина.' for one annulment record."""
    return "Задача аннулирована%s и не засчитывается ни в один счёт%s." % (
        (" " + ru_date(a["date"])) if a.get("date") else "", (": " + a["reason"].rstrip(".")) if a.get("reason") else "")

for key, title, order, ann in DSUITES:
    story.append(Spacer(1, 3)); story.append(Paragraph("<b>%s</b>" % title, P))
    for tid in order:
        d = TESTDESC[key].get(tid)
        if not d:
            continue
        story.append(Paragraph("• <b>%s</b> — %s%s" % (esc(tid), ("<b>[аннулирована]</b> " if tid in ann else ""), esc(d["brief"])), PS))

story.append(PageBreak())
story.append(Paragraph("Приложение — подробное описание, правильный ответ и проверка", H2)); story.append(Spacer(1, 4))
story.append(Paragraph("Для каждого теста: точная постановка задачи, правильный ответ (или эталонное поведение) и как код-грейдер засчитывает результат "
                       "(без участия LLM-судьи). Ризонинг-задачи оригинальны и процедурно сгенерированы (приватный seed — обучиться нельзя); "
                       "логические головоломки проверены перебором на единственность решения.", P))
for key, title, order, ann in DSUITES:
    story.append(Spacer(1, 6)); story.append(Paragraph(title, H2)); story.append(Spacer(1, 2))
    for tid in order:
        d = TESTDESC[key].get(tid)
        if not d:
            continue
        story.append(Paragraph("<b>%s · %s</b>" % (esc(tid), esc(d["title"])), PS))
        if tid in ann:
            story.append(Paragraph("<b>%s</b>" % esc(ann_line(ann[tid])), PS))
        story.append(Paragraph("<i>Задача:</i> %s" % esc(d["full"]), PS))
        story.append(Paragraph("<i>Правильный ответ:</i> %s" % esc(d["answer"]), PS))
        story.append(Paragraph("<i>Проверка:</i> %s" % esc(d["grading"]), PS))
        story.append(Spacer(1, 3))

if ARGS.no_pdf:
    print("skipped the PDF (--no-pdf)")
else:
    # The PDF is written to a file of its own next to the target and then put in its place, so the target is
    # either the new PDF or untouched. A target that cannot be replaced (held open by a viewer) STOPS the build
    # (external audit, 2026-12-11): it used to print a warning and exit 0, and publish.ps1 then copied the
    # PDF of an earlier build to the site next to the new page.
    _pdf = os.path.join(OUT, "benchmark_combined_report.pdf")
    _pdf_tmp = _pdf + ".part"
    try:
        SimpleDocTemplate(_pdf_tmp, pagesize=landscape(A4),
                          leftMargin=10 * mm, rightMargin=10 * mm, topMargin=11 * mm, bottomMargin=10 * mm).build(story)
        os.replace(_pdf_tmp, _pdf)
    except PermissionError as e:
        try:
            os.remove(_pdf_tmp)
        except OSError:
            pass
        die("benchmark_combined_report.pdf is LOCKED (open in a viewer?) and was NOT written: %s. The PDF in %s is the one "
            "of an earlier build. Close the viewer and build again, or build with --no-pdf." % (e, OUT))
    print("wrote %s" % _pdf)

# ============================ HTML: the web page (presentation only) ============================
# Everything below turns the rows above into benchmark_combined.html. Places, scores, ties, families
# and the PDF are decided above and are not touched here.
#
# The page's words live in page_strings.py, in Russian and in English; the build stops when a key
# lacks either language. The page is built in Russian; its language switch puts the English text in
# place (the i18n block at the end of the page). In the templates below @@key@@ is the Russian text
# of a key escaped for HTML, @@!key@@ the same as HTML.
_bad = PSTR.problems()
if _bad:
    die("page_strings.py: " + "; ".join(_bad))

def attr(s):
    return esc(s).replace('"', "&quot;")

# A number with thousands ("40 960", "20 000") broke across lines at the space between its digit groups (live check of
# 2026-12-11). In the text the page shows, that space is a no-break space: nb_num_html() is run over the page once it is
# put together and over the Russian texts of the language switch. Only text between tags: no attribute (a tooltip keeps
# its exact Russian, by which the language switch finds its English twin), no script, no style sheet. A digit group glued
# to a letter or a point ("Qwen3 235B", "0.5 100") is not a number with thousands and is left as it is.
NB_NUM = re.compile(r"(?<![\w.,\u00a0])\d{1,3}(?: \d{3})+(?!\w)")

def nb_num(text):
    return NB_NUM.sub(lambda m: m.group(0).replace(" ", "\u00a0"), text)

def nb_num_html(h):
    """nb_num() on the text of an HTML page or fragment, never inside a tag, a script or a style sheet."""
    return re.sub(r"(?s)(<script\b.*?</script>|<style>.*?</style>|<[^>]*>)|([^<]+)", lambda m: m.group(1) or nb_num(m.group(2)), h)

# ---- JavaScript's number formatting, so that the answer printed by the builder is byte for byte
#      the answer the page script prints (selftest_aggregate.py compares the two)
def jsnum(v):
    """String(number) of JavaScript for the numbers this page holds."""
    v = float(v)
    return str(int(v)) if v.is_integer() else repr(v)

def js_round(x):
    """Math.round: halves go up."""
    f = math.floor(x)
    return f + 1 if x - f >= 0.5 else f

def to_fixed(x, d):
    """Number.prototype.toFixed: the exact binary value, halves away from zero (x >= 0 here)."""
    return format(Decimal(x).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP), "f")

def fmtn(x):
    return jsnum(x) if float(x).is_integer() else re.sub(r"\.$", "", re.sub(r"0+$", "", to_fixed(x, 2)))

def esc_h(s):
    """escH() of the page script."""
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

def en_date(iso):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})$", iso or "")
    if not m:
        return iso or ""
    mon = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[int(m.group(2)) - 1]
    return "%d %s %s" % (int(m.group(3)), mon, m.group(1))

# ---- the strings: {key: (Russian, English)}, with the values only the build knows filled in
STR = {"ru": {k: v[0] for k, v in PSTR.STRINGS.items()}, "en": {k: v[1] for k, v in PSTR.STRINGS.items()}}

def tr(l, k):
    return STR[l].get(k, STR["ru"][k])

def fmt(text, /, **o):
    """fmt() of the page script: {name} slots, one pass; a slot nobody fills is left for the script."""
    return re.sub(r"\{(\w+)\}", lambda m: str(o[m.group(1)]) if m.group(1) in o else m.group(0), text)

def plural(l, k, n):
    f = tr(l, k).split("|")
    if l == "en":
        return f[0] if n == 1 else f[1]
    a, b = n % 10, n % 100
    return f[0] if a == 1 and b != 11 else f[1] if 2 <= a <= 4 and (b < 12 or b > 14) else f[2]

CELLS_DATE = str(CELLS_BLOB.get("generated") or "")[:10]
DATE_RU, DATE_EN = ru_date(CELLS_DATE), en_date(CELLS_DATE)
SINCE_EN = en_date(MT.protocol_date())

def wtf_what_en():
    n_ann = len(w_cols) - NW
    return "%d %s" % (NW, "task counts" if NW == 1 else "tasks count") + (" (%d more annulled)" % n_ann if n_ann else "")

def _ann_en():
    """The English twins of the annulment notes ("WE annulled on 6 Dec 2026: reason"); a reason whose
    twin is missing or stale stays Russian, and the build says so."""
    out = []
    for l in ("c", "t", "r"):
        for tid, a in ANN[l].items():
            reason = (a.get("reason") or "").rstrip(".")
            en = PSTR.ANN_EN.get(tid)
            if not en or PSTR.ANN_SRC.get(tid, "").rstrip(".") != reason:
                print("WARN: page_strings.ANN_EN has no current English twin for the reason of %s - the English page shows it in Russian" % tid)
                en = reason
            out.append((tid, short_cols([tid])[0], a.get("date") or "", en))
    return out
ANN_EN_LIST = _ann_en()

def _status_tops(l):
    out = []
    for i, x in enumerate(("c", "t", "r")):
        g = TOP[x]
        if not g:
            continue
        n = ("%d %s" % (g["nfam"], plural(l, "n_model", g["nfam"]))) if not out else str(g["nfam"])
        if l == "ru":
            n = '<span class="n" data-top="%s" data-n="%d" data-nfam="%d" data-score="%s">%s</span>' % (x, g["n"], g["nfam"], g["score"], n)
        out.append(fmt(tr(l, "status_top"), suite=tr(l, "suite_" + x), n=n, score=g["score"]))
    return ", ".join(out)

_KW = {
    "status": ({"date": DATE_RU, "proto": esc(PROTO), "tops": _status_tops("ru")}, {"date": DATE_EN, "proto": esc(PROTO), "tops": _status_tops("en")}),
    "footer": ({"date": DATE_RU, "proto": esc(PROTO)}, {"date": DATE_EN, "proto": esc(PROTO)}),
    "meth_t": ({"proto": PROTO, "since": PROTO_SINCE}, {"proto": PROTO, "since": SINCE_EN}),
    "mx_c_sub": ({"nc": ru_n(NC, "задача", "задачи", "задач")}, {"nc": NC}),
    "mx_t_sub": ({"nt": ru_n(NT, "тест", "теста", "тестов")}, {"nt": NT}),
    "mx_r_sub": ({"nr": ru_n(NR, "задача", "задачи", "задач")}, {"nr": NR}),
    "read_c": ({"nc": ru_n(NC, "задача", "задачи", "задач")}, {"nc": NC}),
    "read_t": ({"nt": ru_n(NT, "тест", "теста", "тестов")}, {"nt": NT}),
    "read_r": ({"nr": ru_n(NR, "задача", "задачи", "задач")}, {"nr": NR}),
    "tsn_c": ({"nc": ru_n(NC, "задача", "задачи", "задач"), "nw": wtf_what()}, {"nc": NC, "nw": wtf_what_en()}),
    "tsn_t": ({"nt": ru_n(NT, "тест", "теста", "тестов")}, {"nt": NT}),
    "tsn_r": ({"nr_orig": ru_n(NR, "оригинальный тест", "оригинальных теста", "оригинальных тестов")}, {"nr_orig": NR}),
    "k_ob": ({"budget": BUDGET_RU}, {"budget": "%s tokens in coding and reasoning, %s in text" % (
        "{:,}".format(MT.TABLE_BUDGET["coding"]), "{:,}".format(MT.TABLE_BUDGET["text"]))}),
    "k_ann": ({"ann": esc(_ann_all)}, {"ann": esc("; ".join("%s annulled on %s: %s" % (col, en_date(d), r) for _, col, d, r in ANN_EN_LIST))}),
    "k_wtf": ({"cols": ("столбцы <code>%s</code>–<code>%s</code> и <code>WTF</code>" % (short_cols(w_cols)[0], short_cols(w_cols)[-1]))
                       if len(w_cols) > 1 else "столбец <code>WTF</code>", "nwn": NW},
              {"cols": ("columns <code>%s</code>–<code>%s</code> and <code>WTF</code>" % (short_cols(w_cols)[0], short_cols(w_cols)[-1]))
                       if len(w_cols) > 1 else "the column <code>WTF</code>", "nwn": NW}),
}
FILLED = {}
for _k in PSTR.STRINGS:
    _ru, _en = STR["ru"][_k], STR["en"][_k]
    if _k in _KW:
        _ru, _en = fmt(_ru, **_KW[_k][0]), fmt(_en, **_KW[_k][1])
    FILLED[_k] = [_ru, _en]
FILLED["k_ob"] = ['<span class="obm">+</span> ' + FILLED["k_ob"][0], '<span class="obm">+</span> ' + FILLED["k_ob"][1]]
FILLED["th_spd"] = ['ток/с<span class="star">*</span><span class="cav">%s</span>' % esc(SPEED_MARK),
                    'tok/s<span class="star">*</span><span class="cav">%s</span>' % esc(PSTR.EN_OF["spd_mark"])]
FILLED["foot"] = ['<span class="star">*</span> <b>ток/с — %s</b>: %s' % (esc(SPEED_MARK), esc(SPEED_FOOT)),
                  '<span class="star">*</span> <b>tok/s — %s</b>: %s' % (esc(PSTR.EN_OF["spd_mark"]), esc(PSTR.EN_OF["spd_foot"]))]
# the strings the page script uses, with the build's values in place
for _k in PSTR.JS_KEYS:
    STR["ru"][_k], STR["en"][_k] = FILLED[_k]
STR_JS = {"ru": {k: STR["ru"][k] for k in PSTR.JS_KEYS}, "en": {k: STR["en"][k] for k in PSTR.JS_KEYS}}
_str_json = json.dumps(STR_JS, ensure_ascii=False)
if "document" in _str_json or "window" in _str_json:
    die("page_strings.py: a string the page script uses holds the word 'document' or 'window' (the pure part of the script must not)")

def TX(k):
    """The Russian text of a key, escaped for HTML text and attributes."""
    return attr(FILLED[k][0])

def HX(k):
    """The Russian text of a key that is HTML."""
    return FILLED[k][0]

# ---- the answer: a Python twin of answerModel / leadText / answerHTML / nrLine in the page script.
#      The builder prints the answer for 16 GB, the overall score, in Russian; the script prints the
#      same and then follows the reader's choices.
def _wilson(p, n):
    if n <= 0:
        return (0, 1)
    z = 1.959963984540054
    ph = p / n
    d = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / d
    h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))

def _integral_ci(I, parts):
    a = b = 0
    for K, p, n in parts:
        f = p / n
        lo, hi = _wilson(p, n)
        dl, du = K * (f - lo), K * (hi - f)
        a += dl * dl
        b += du * du
    return (max(0, I - math.sqrt(a)), min(1, I + math.sqrt(b)))

def _lcmp(a, b):
    x, y = a.lower(), b.lower()
    return -1 if x < y else 1 if x > y else (-1 if a < b else 1 if a > b else 0)

def _compute(MDP, keys, w, collapse):
    """computeIntegral() of the page script (match = null)."""
    s = w["c"] + w["t"] + w["r"]
    K = {x: w[x] / s for x in "ctr"} if s > 0 else {x: 1 / 3 for x in "ctr"}
    need = [x for x in "ctr" if K[x] > 0]
    rows = []
    for k in keys:
        m = MDP[k]
        ranked = not m.get("nr") and all(m.get(x) for x in need)
        r = {"k": k, "label": m.get("label") or k, "vram": m["vram"], "fam": m.get("fam") or None, "base": bool(m.get("fbase")),
             "ranked": ranked, "I": None, "lo": None, "hi": None, "pos1": 0, "pos2": 0}
        if ranked:
            I, parts = 0, []
            for x in need:
                I += K[x] * m[x][0] / m[x][1]
                parts.append((K[x], m[x][0], m[x][1]))
            r["I"] = js_round(I * 1e9) / 1e9
            r["lo"], r["hi"] = _integral_ci(r["I"], parts)
        rows.append(r)
    def cmp(a, b):
        if a["ranked"] != b["ranked"]:
            return -1 if a["ranked"] else 1
        if a["ranked"] and a["I"] != b["I"]:
            return b["I"] - a["I"]
        return _lcmp(a["label"], b["label"])
    rows.sort(key=cmp_to_key(cmp))
    if collapse:
        rep = {}
        for r in rows:
            if not r["fam"]:
                continue
            c = rep.get(r["fam"])
            if c is None or (r["ranked"] and c["ranked"] and r["I"] == c["I"] and r["base"] and not c["base"]):
                rep[r["fam"]] = r
        rows = [r for r in rows if not r["fam"] or rep[r["fam"]] is r]
    R = [r for r in rows if r["ranked"]]
    i = 0
    while i < len(R):
        j = i
        while j + 1 < len(R) and R[j + 1]["I"] == R[i]["I"]:
            j += 1
        for x in range(i, j + 1):
            R[x]["pos1"], R[x]["pos2"] = i + 1, j + 1
        i = j + 1
    return rows

def answer_model_py(MDP, gb, mode):
    allk = list(MDP)
    keys = [k for k in allk if MDP[k]["vram"] <= gb]
    w = {x: 1 if mode in ("I", x) else 0 for x in "ctr"}
    res, flat = _compute(MDP, keys, w, True), _compute(MDP, keys, w, False)
    groups = []
    for r in res:
        if not r["ranked"]:
            continue
        if groups and groups[-1]["p1"] == r["pos1"]:
            groups[-1]["rows"].append(r)
        else:
            groups.append({"p1": r["pos1"], "p2": r["pos2"], "rows": [r]})
    for g in groups:
        for r in g["rows"]:
            r["mem"] = [x for x in flat if r["fam"] and x["fam"] == r["fam"] and x["k"] != r["k"] and x["ranked"]]
    top = groups[0] if groups else None
    K = 0
    if top:
        lo = min(r["lo"] for r in top["rows"])
        K = sum(1 for g in groups[1:] for r in g["rows"] if r["hi"] >= lo)
    return {"gb": gb, "mode": mode, "fit": len(keys), "total": len(allk), "groups": [g for g in groups if g["p1"] <= 10],
            "top": top, "K": K, "nr": [k for k in keys if MDP[k].get("nr")]}

def fit_line_py(fit, total, l):
    return fmt(tr(l, "fit_line"), fit=fit, total=total, total_w=plural(l, "n_model_gen", total), fit_w=plural(l, "n_fits", fit))

def lead_text_py(A, MDP, l):
    T = lambda k: tr(l, k)
    gb = A["gb"]
    if not A["fit"]:
        return fmt(T("lead_none"), gb=gb)
    top = A["top"]
    mo = A["mode"].lower()
    if not top:
        return fmt(T("lead_noranked"), gb=gb, suite=T("suite_" + mo))
    sfx, r0, n = T("sfx_" + mo), top["rows"][0], len(top["rows"])
    m0 = MDP[r0["k"]]
    s = to_fixed(r0["I"], 3) if A["mode"] == "I" else fmtn(m0[A["mode"]][0]) + "/" + jsnum(m0[A["mode"]][1])
    if n == 1:
        h = fmt(T("lead_one"), sfx=sfx, gb=gb, name=esc_h(r0["label"]), s=s)
        if r0["vram"] <= gb / 2 and not m0.get("vs"):
            h += fmt(T("lead_needs"), v=jsnum(r0["vram"]))
    elif n <= 5:
        nm = ["<b>" + esc_h(r["label"]) + "</b>" for r in top["rows"]]
        names = ", ".join(nm[:-1]) + T("and_w") + nm[-1]
        h = fmt(T("lead_few"), sfx=sfx, gb=gb, s=s, n=n, n_w=plural(l, "n_model", n), names=names)
    else:
        h = fmt(T("lead_many"), sfx=sfx, gb=gb, s=s, n=n, n_w=plural(l, "n_model", n), sat=T("sat_" + mo))
    if A["K"] > 0 and n <= 5:
        h += fmt(T("lead_tail"), k=A["K"], k_w=plural(l, "n_model_gen", A["K"]), k_v=plural(l, "n_overlap", A["K"]),
                 whose=T("whose_one" if n == 1 else "whose_many"))
    return h

def _xpct(v):
    return max(0, min(100, js_round((v - 0.6) * 250)))

def _whisker(r):
    a, b, c = _xpct(r["lo"]), _xpct(r["hi"]), _xpct(r["I"])
    return ('<span class="wk%s" style="left:%d%%;width:%d%%"></span><span class="dt%s" style="left:%d%%"></span>'
            % (" clip" if r["lo"] < 0.6 else "", a, b - a, " clip" if r["I"] < 0.6 else "", c))

_AX = '<span class="ax" aria-hidden="true"><i style="left:0%">0.6</i><i style="left:50%">0.8</i><i style="left:100%">1</i></span>'

def answer_html_py(A, MDP, l):
    T = lambda k: tr(l, k)
    if not A["groups"]:
        return ""
    mo = A["mode"]
    on = lambda s: " on" if mo == s else ""
    h = ('<div class="axm" aria-hidden="true">' + _AX + '</div>'
         '<table class="ans"><caption class="sr">' + esc_h(fmt(T("a_caption"), gb=A["gb"], sfx=T("sfx_" + mo.lower()))) + '</caption><thead><tr>'
         '<th scope="col" class="c-pos">' + T("a_pos") + '</th><th scope="col" class="c-name">' + T("a_model") + '</th>'
         '<th scope="col" class="c-gb">' + T("gb") + '</th><th scope="col" class="c-i">' + T("a_score") + '</th>'
         '<th scope="col" class="c-ci"><span class="sr">' + T("a_ci") + '</span>' + _AX + '</th>'
         '<th scope="col" class="c-s' + on("c") + '">' + T("rank_c") + '</th><th scope="col" class="c-s' + on("t") + '">' + T("rank_t") + '</th>'
         '<th scope="col" class="c-s' + on("r") + '">' + T("rank_r") + '</th></tr></thead>')
    for gi, g in enumerate(A["groups"]):
        tie, big = len(g["rows"]) > 1, len(g["rows"]) > 6
        pl = str(g["p1"]) if g["p1"] == g["p2"] else "%d–%d" % (g["p1"], g["p2"])
        h += '<tbody class="g' + (" tie" if tie else "") + '">'
        for i, r in enumerate(g["rows"]):
            m, n = MDP[r["k"]], len(r["mem"])
            fam = ('<button type="button" class="fam" aria-expanded="false" data-fam="%d-%d" aria-label="%s">+%d %s</button>'
                   % (gi, i, esc_h(fmt(T("fam_aria"), label=r["label"], n=n)), n, plural(l, "n_deriv", n))) if n else ""
            sc = lambda s: ('<td class="c-s' + on(s) + '" data-l="' + T("s_" + s) + '">'
                            + ((fmtn(m[s][0]) + "/" + jsnum(m[s][1])) if m.get(s) else "—") + "</td>")
            pos = ('<span class="pl">' + pl + '</span>' + ('<span class="tl">' + T("tied") + '</span>' if tie else "")) if i == 0 \
                else '<span class="sr">' + pl + '</span>'
            h += ('\n<tr class="r' + (" tx" if big and i >= 5 else "") + '" data-k="' + esc_h(r["k"]) + '"><td class="c-pos">' + pos + '</td>'
                  '<th scope="row" class="c-name"><span class="nm" translate="no">' + esc_h(r["label"]) + '</span>' + fam + '</th>'
                  '<td class="c-gb' + (" est" if m.get("vs") else "") + '" data-l="' + T("gb") + '">' + jsnum(r["vram"]) + '</td>'
                  '<td class="c-i">' + to_fixed(r["I"], 3) + '</td>'
                  '<td class="c-ci"><span class="trk" role="img" aria-label="' + to_fixed(r["lo"], 3) + "–" + to_fixed(r["hi"], 3)
                  + '" title="' + to_fixed(r["lo"], 3) + "–" + to_fixed(r["hi"], 3) + '">'
                  + _whisker(r) + '</span></td>' + sc("c") + sc("t") + sc("r") + '</tr>')
            if n:
                h += ('\n<tr class="mem" hidden><td></td><td colspan="7"><ul>' + "".join(
                    '<li><span translate="no">' + esc_h(x["label"]) + '</span> <b>' + to_fixed(x["I"], 3) + '</b> <span class="gbm'
                    + (" est" if MDP[x["k"]].get("vs") else "") + '">' + jsnum(x["vram"]) + "\u00a0" + T("gb") + '</span></li>' for x in r["mem"])
                      + '</ul></td></tr>')
        if big:
            n = len(g["rows"]) - 5
            h += ('\n<tr class="more"><td></td><td colspan="7"><button type="button" class="lnk" data-more="%d" data-n="%d" aria-expanded="false">%s</button></td></tr>'
                  % (gi, n, fmt(T("more"), n=n)))
        h += "</tbody>"
    return h + "</table>"

def nr_line_py(A, MDP, l, nr_en):
    out = []
    for k in A["nr"]:
        m = MDP[k]
        su = ", ".join(tr(l, "suite_" + s) + " " + fmtn(m[s][0]) + "/" + jsnum(m[s][1]) for s in "ctr" if m.get(s))
        tip = nr_en[k] if (l == "en" and k in nr_en) else m["nr"][1]
        out.append(fmt(tr(l, "nr_line"), label=esc_h(m.get("label") or k), suites=su)
                   + ' <button type="button" class="info" data-tip="' + esc_h(tip) + '" aria-label="' + tr(l, "why") + '">?</button>')
    return "<br>".join(out)

# ============================ the matrices ============================
# ---- the English test titles and summaries (test_descriptions_en.py). Both forms are read:
#      {test id: {"title", "summary"}} and {suite: {test id: {"title", "brief"}}}
def _tests_en():
    try:
        import test_descriptions_en as TDE
        src = getattr(TDE, "DESCRIPTIONS_EN", None) or {}
    except ImportError:
        src = {}
    nested = bool(src) and all(isinstance(v, dict) and v and all(isinstance(x, dict) for x in v.values()) for v in src.values())
    out, gaps = {}, []
    for key in ("coding", "text", "reason"):
        out[key] = {}
        for tid in TESTDESC.get(key, {}):
            e = (src.get(key) or {}).get(tid) if nested else src.get(tid)
            t = isinstance(e, dict) and e.get("title")
            b = isinstance(e, dict) and (e.get("brief") or e.get("summary"))
            if t and b:
                out[key][tid] = {"t": t, "b": b}
            else:
                gaps.append(tid)
    if gaps:
        print("WARN: test_descriptions_en.py has no English title or summary for %d test(s): %s - the English page shows them in Russian"
              % (len(gaps), ", ".join(gaps[:8]) + (" ..." if len(gaps) > 8 else "")))
    return out
TESTS_EN = _tests_en()

# ---- English twins of the tooltips. The page keeps its Russian title attributes; every Russian tooltip
#      the build writes is put here with its English twin (TIP_EN goes into the i18n block), and the
#      language switch swaps them. A twin that would still hold Cyrillic (a stale note) is left out, so the
#      English page shows that tooltip whole in Russian; the check at the end of the build names it.
CYR = re.compile("[%s-%s]" % (chr(0x400), chr(0x52F)))          # Cyrillic and its supplement
TIP_EN = {}
HEAD_TIP = {}          # the tooltip of a task's column head -> (suite key, test id, annulled): see tip_pack()

def tip2(ru, en):
    """Record the English twin of the Russian tooltip `ru`; returns `ru` unchanged."""
    if en and not CYR.search(en):
        if TIP_EN.setdefault(ru, en) != en:
            die("tooltip %r has two different English twins" % ru[:60])
    return ru

# ---- the twins go into the page packed (TIP_EN itself, keyed by the whole Russian text, was 45 KB):
#   tipx  {h(title): English}                       a title whose twin cannot be a template
#   tips  {h(title, numbers as '#'): English with {0}, {1} ...}  one entry for all titles that differ only in their
#         numbers; {i} is the i-th number of the Russian title ("13 задач не закончились сами (...: 12; ...: 1)")
#   none  the tooltip of a task's column head: the page script makes it from the test id and the English summary
#         (i18n tests), after the English annulment line (i18n annc) when the column is struck through
# h() is 32-bit FNV-1a over the UTF-16 code units, base 36 - uiH() of the page script. tip_twin() is the page
# script's uiTwin(); the build checks it against TIP_EN for every title of the page.
TIP_NUM = re.compile(r"[0-9]+")

def tip_h(s):
    h = 0x811C9DC5
    for (u,) in struct.iter_unpack("<H", s.encode("utf-16-le")):
        h = ((h ^ u) * 0x01000193) & 0xFFFFFFFF
    d = ""
    while True:
        h, r = divmod(h, 36)
        d = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + d
        if not h:
            return d

def _head_twin(ru, head):
    key, tid, ann = head
    te = TESTS_EN.get(key, {}).get(tid)
    if not te or (tid + " · ") not in ru:
        return None
    if ann and (tid not in ANNC_EN or CYR.search(ANNC_EN[tid])):
        return None                 # the reason of the annulment has no English twin: the head stays Russian
    return ((ANNC_EN[tid] + " ") if ann else "") + tid + " · " + te["b"]

def _tip_template(inst):
    """One English template for the [(Russian, English)] that share a Russian skeleton, or None."""
    rn = [TIP_NUM.findall(r) for r, _ in inst]
    en_n = [TIP_NUM.findall(e) for _, e in inst]
    if any(re.search(r"\{\d+\}", e) for _, e in inst) or len({len(x) for x in en_n}) != 1:
        return None
    choice = []
    for j in range(len(en_n[0])):
        c = [i for i in range(len(rn[0])) if all(rn[k][i] == en_n[k][j] for k in range(len(inst)))]
        if c:
            choice.append("{%d}" % c[0])
        elif len({x[j] for x in en_n}) == 1:
            choice.append(en_n[0][j])
        else:
            return None
    parts = TIP_NUM.split(inst[0][1])
    tmpl = parts[0] + "".join(c + p for c, p in zip(choice, parts[1:]))
    for (_, e), nums in zip(inst, rn):
        if re.sub(r"\{(\d+)\}", lambda m: nums[int(m.group(1))], tmpl) != e:
            return None
    return tmpl

def tip_pack(pairs):
    groups = {}
    for ru, en in pairs.items():
        if not CYR.search(ru) or (ru in HEAD_TIP and _head_twin(ru, HEAD_TIP[ru]) == en):
            continue                # a title with no Cyrillic stays as it is on the English page
        groups.setdefault(TIP_NUM.sub("#", ru), []).append((ru, en))
    tips, tipx = {}, {}
    for sk, inst in sorted(groups.items()):
        tmpl = _tip_template(inst)
        if tmpl is None:
            for ru, en in inst:
                tipx[tip_h(ru)] = en
        elif tips.setdefault(tip_h(sk), tmpl) != tmpl:
            die("two tooltip templates share the key %s" % tip_h(sk))
    return tips, tipx

def tip_twin(ru, tips, tipx, head=None):
    if not ru or not CYR.search(ru):
        return None
    h = tip_h(ru)
    if h in tipx:
        return tipx[h]
    k = tip_h(TIP_NUM.sub("#", ru))
    if k in tips:
        nums = TIP_NUM.findall(ru)
        return re.sub(r"\{(\d+)\}", lambda m: nums[int(m.group(1))] if int(m.group(1)) < len(nums) else m.group(0), tips[k])
    return _head_twin(ru, head) if head else None

E = PSTR.EN_OF
KIND_EN = {k: E["kind_" + k] for k in KIND_RU}
KIND_SHORT_EN = {k: E["kind_short_" + k] for k in KIND_RU}

def unfin_title_en(r):
    parts = ["%s: %d" % (KIND_SHORT_EN[k], n) for k, n in r["unfin_kinds"].items()]
    return fmt(E["tip_unf"], n=r["unfin"], parts="; ".join(parts))

def ob_title_en(cell, suite):
    budget = "{:,}".format(int(MT.TABLE_BUDGET[LKEY[suite]]))
    if cell.get("ev"):
        return fmt(E["tip_ob"], ev="{:,}".format(int(cell["ev"])), budget=budget)
    return fmt(E["tip_ob_noev"], budget=budget)

def nr_title_en(k):
    """The English twin of nr_title(k); None when page_strings holds no current twin of the note."""
    en = PSTR.NR_EN.get(k)
    if en and PSTR.NR_SRC.get(k, "").rstrip(".") == RUN_COND[k]["note"].rstrip("."):
        return fmt(E["tip_nr"], note=en)
    return None

def dev_tip_en(by_dev):
    """The English twin of the tooltip of dev_tag(by_dev); "" when the row has no tag."""
    known = {d: v for d, v in by_dev.items() if MT.n_devices(d)}
    if not known:
        return ""
    def one(d, v):
        n = MT.n_devices(d)
        return fmt(E["dev_part"], gpus=E["dev_one"] if n == 1 else fmt(E["dev_n"], n=n), d=d, v=round(v))
    parts = [one(d, v) for d, v in sorted(known.items(), key=lambda kv: (MT.n_devices(kv[0]), kv[0]))]
    if "?" in by_dev:
        parts.append(fmt(E["dev_unrec"], v=round(by_dev["?"])))
    return "%s. %s" % (E["dev_lead_one"] if len(parts) == 1 else E["dev_lead_many"], "; ".join(parts))

def placement_note_en():
    rows = [r for _, lst in SUITES for r in lst]
    tagged = sum(1 for r in rows if dev_tag(r["by_dev"])[0])
    tail = E["placement_none"] if not tagged else fmt(E["placement_some"], n=tagged, total=len(rows))
    return E["placement_who"] + ". " + tail[0].upper() + tail[1:]

def ann_note_en(suite):
    """The English twin of ann_note(suite)."""
    by = {tid: (col, d, r) for tid, col, d, r in ANN_EN_LIST}
    return "; ".join(fmt(E["ann_short"], col=by[tid][0], date=en_date(by[tid][1]), reason=by[tid][2])
                     for tid in ANN[suite] if tid in by)

def ann_line_en(tid):
    """The English twin of ann_line(ANN[..][tid]): the same text as the English annulled-task card."""
    for t, _, d, r in ANN_EN_LIST:
        if t == tid:
            return fmt(tr("en", "ann_card"), date=en_date(d), reason=r.rstrip("."))
    return ""

def html_cell(cell, suite="c", annulled=False):
    """One task cell. The cell shows a mark, not a number (the CSS draws the glyph); the classes and
    the tooltips are the scoring protocol's and stay as they were."""
    if cell is None:
        return '<td class="na">&middot;</td>'
    if annulled:
        # the task is annulled: its cell is shown, but as neither passed nor lost, and no marker applies
        return '<td class="ctr an" title="%s"></td>' % attr(tip2("задача аннулирована — ячейка не засчитывается", E["tip_cell_ann"]))
    # Classes; the legend explains each marker once. Only the unfinished cells (about 7% of the
    # page) also carry a tooltip, because there are three kinds of them.
    #   tr = lost, and the scored attempt did not finish by itself; the second class says why:
    #        tc token cap, tl engine "length", ta engine abort (scoring.stop_kind, never a guess)
    #   rp = lost on the base attempt, passes on a larger-budget retry - shown, not counted
    #   ob = the scored generation used more tokens than the table's budget for the task
    cls, tips, tips_en = cell_state(cell), [], []
    ks = kinds_of(cell)
    if ks:
        cls += " tr " + KIND_CLS[ks[0]]
        tips.append("генерация не закончилась сама: %s" % "; ".join(KIND_RU[k] for k in ks))
        tips_en.append(fmt(E["tip_cell_unfin"], kinds="; ".join(KIND_EN[k] for k in ks)))
    if cell["f"] < 1 and cell["rt"]:
        cls += " rp"
    if cell.get("ob"):
        cls += " ob"
        tips.append(ob_title(cell, suite))
        tips_en.append(ob_title_en(cell, suite))
    tip = (' title="%s"' % attr(tip2(". ".join(tips), ". ".join(tips_en)))) if tips else ""
    return '<td class="ctr %s"%s></td>' % (cls, tip)

VS = {k for k in _meta.get("vram_source", {}) if not k.startswith("_")}   # memory estimated, not measured (11.2)
MX_SUB = {"c": "mx_c_sub", "t": "mx_t_sub", "r": "mx_r_sub"}
MX_TITLE = {"c": "Кодинг", "t": "Текст", "r": "Ризонинг"}
# the tooltips of three column heads of a matrix (their English twins: page_strings.EN_OF tip_th_*)
TH_POS_TIP = ("Место. Модели с равным баллом делят группу мест (54–58); внутри группы порядок алфавитный. Пока семейства "
              "свёрнуты (так по умолчанию), каждое семейство считается один раз, своей лучшей строкой — также когда эта "
              "строка не помещается в выбранную память или скрыта поиском. Особый случай — строка с пометкой «своё место»: "
              "лучшая строка её семейства скрыта фильтром, и её место посчитано так, будто в семействе она одна. "
              "Интегральная таблица считает семейства так же, "
              "но только среди строк, помещающихся в выбранную память. Строка «вне зачёта» места не имеет и ни в одну "
              "группу не входит")
# the sentence on the speed sentinel (master_table.SPEED_CAP) in the speed tips of the matrices and of the overall table
SPD_CAP_RU = "скорость %s ток/с и выше — сбой замера, в среднее она не входит" % _sp(MT.SPEED_CAP)
TH_SPD_TIP = ("Средняя скорость генерации по всем оценённым задачам набора, зачтённым и нет; " + SPD_CAP_RU + ". Справочно: на место не влияет "
              "и ничью не разбивает. Замерялась в разных условиях (одна карта или две через OCuLink, с ускоренным "
              "декодированием MTP и без, разные движки), поэтому между моделями сравнима лишь приблизительно. Метка 1к / 2к "
              "— на скольких видеокартах шёл прогон: %s")
TH_TPT_TIP = "Медиана выходных токенов на одну задачу — меньше значит экономичнее"

def html_matrix(letter, lst, base, wtf=()):
    """One matrix in its fold. `base` and `wtf` are the columns SHOWN, annulled tests included: an
    annulled test keeps its column (struck-through header with the reason, neutral cells) and counts nowhere."""
    key = LKEY[letter]
    ann = ANN[letter]
    title = MX_TITLE[letter]
    def heads(ids):
        ths = []
        for o, s in zip(ids, short_cols(ids)):
            cls = "wtfh" if o.startswith("wtf_") else ""
            d = TESTDESC[key].get(o)
            de = TESTS_EN.get(key, {}).get(o)
            tip = "%s · %s" % (o, d["brief"]) if d else o
            tip_en = ("%s · %s" % (o, de["b"]) if de else "") if d else o
            if o in ann:
                cls = (cls + " annh").strip()
                tip = "%s %s" % (ann_line(ann[o]), tip)
                al = ann_line_en(o)
                tip_en = "%s %s" % (al, tip_en) if (al and tip_en) else ""
            tip2(tip, tip_en)
            if d:
                HEAD_TIP[tip] = (key, o, o in ann)     # the page script can make its twin from the test's summary
            ca = (' class="%s"' % cls) if cls else ""
            if d:
                ths.append('<th scope="col"%s><a class="hl" href="#d-%s-%s" title="%s">%s</a></th>'
                           % (ca, key, o, attr(tip), s))
            else:
                ths.append('<th scope="col"%s%s>%s</th>' % (ca, (' title="%s"' % attr(tip)) if o in ann else "", s))
        return "".join(ths)
    rows = []
    for r in lst:
        vr = VRAM[r["k"]]
        x = xref(r["k"], letter)
        sup = ('<span class="xr">%s</span>' % x) if x else ""
        fam = FAM_OF.get(r["k"])
        tds = "".join(html_cell(r["cells"].get(c), letter, c in ann) for c in base)
        uf, rs = r["unfin"], r["rescued"]
        ufm = ('<span class="unf" title="%s">*%d</span>' % (attr(tip2(unfin_title(r), unfin_title_en(r))), uf)) if uf else ""
        rsm = ('<span class="rsc" title="%s">↑%d</span>'
               % (attr(tip2("ещё %s при повторе с увеличенным бюджетом токенов. В балл не входит: балл — только базовая попытка"
                            % ru_n(rs, "потерянная задача проходит", "потерянные задачи проходят", "потерянных задач проходят"),
                            E["tip_rsc_one"] if rs == 1 else fmt(E["tip_rsc_many"], n=rs))), rs)) if rs else ""
        inc = "" if r["complete"] else '<span class="unf" title="%s">†</span>' % attr(tip2(
            "сюита пройдена не полностью (%d из %d задач) — без места и без интегральной оценки" % (r["attempted"], r["n"]),
            fmt(E["tip_inc"], a=r["attempted"], n=r["n"])))
        # a row registered as unranked: a visible badge next to the name, the conditions in its tooltip
        nrb = ('<span class="nrb" title="%s">вне зачёта</span>' % attr(tip2(nr_title(r["k"]), nr_title_en(r["k"])))) if r["nr"] else ""
        wtds = ""
        if wtf:
            w = r.get("wtf")
            wtds = "".join(html_cell(r["cells"].get(c), letter, c in ann) for c in wtf) + '<td class="wsc">%s</td>' % (wtf_txt(w) or "&middot;")
        et = r["etok"]
        # the thousands of tokens per task are set off by a no-break space (the page script swaps it for a comma in English)
        etd = ('<td class="etk">%s</td>' % ("{:,}".format(et).replace(",", "\u00a0") if et else "&middot;"))
        dtag, dtip = dev_tag(r["by_dev"])
        spd = '<td class="etk">%s%s</td>' % (round(r["avg"]) if r["avg"] else "&middot;",
                                             ('<span class="dv" title="%s">%s</span>' % (attr(tip2(dtip, dev_tip_en(r["by_dev"]))), dtag)) if dtag else "")
        # gen_okf.py scrapes  data-m="…" … <span class="scn">N/M</span>  - keep that shape and keep
        # the suite score the FIRST .scn in the row (the WTF total deliberately uses another class).
        # data-v is the SAME number the page data carries (json), so the matrices and the integral
        # table cannot disagree about a fractional VRAM value.
        # data-nr marks a row shown without a place (UNRANKED): the page script ranks it nowhere
        rows.append('<tr data-v="%s" data-m="%s"%s%s><td class="pos">%s</td><th scope="row" class="ml">%s%s%s</th>'
                    '<td class="num%s">%s</td><td class="sc"><span class="scn">%s</span>%s%s%s</td>%s%s%s%s</tr>'
                    % (json.dumps(vr), attr(r["k"]), (' data-f="%s"%s' % (attr(fam), ' data-b="1"' if r["k"] in FAM_BASE else "")) if fam else "",
                       ' data-nr="1"' if r["nr"] else "", pos_str(r["pos"]),
                       esc(r["label"]), nrb, sup,
                       " est" if r["k"] in VS else "", json.dumps(vr), score_txt(r), ufm, rsm, inc, tds, wtds, spd, etd))
    wth = (heads(wtf) + '<th scope="col" class="wtfh" title="%s">WTF</th>' % attr(tip2(
        "WTF: пройдено из %s финала AtCoder, которые идут в счёт%s; в скобках — сколько из них было запущено, если не все. В балл, в место и в интегральную оценку не входит"
        % (ru_n(NW, "задачи", "задач", "задач"), (" (" + ann_note(letter) + ")") if ann else ""),
        fmt(E["tip_wtf"], n=NW, ann=(" (" + ann_note_en(letter) + ")") if ann else "")))) if wtf else ""
    return ('<section class="mx" data-suite-key="%s"><details class="fold mxd" id="mx-%s"><summary><h3>%s</h3> <span class="sub" data-i18n="%s">%s</span></summary>\n'
            '<div class="fbody">\n<p class="keyline" data-i18n-html="keyline">%s</p>\n'
            '<div class="twwrap"><div class="tw"><table data-suite="%s" aria-label="%s" data-i18n-label="ts_%s">\n'
            '<thead><tr><th scope="col" class="pos" title="%s" data-i18n="th_pos">№</th>'
            '<th scope="col" class="ml" data-i18n="th_model">Модель</th><th scope="col" class="num" data-i18n="gb">ГБ</th><th scope="col" class="sc" data-i18n="th_score">Балл</th>%s%s'
            '<th scope="col" class="etk spd" title="%s" data-i18n-html="th_spd">%s</th>'
            '<th scope="col" class="etk" title="%s" data-i18n="th_tpt">Ток/зад</th></tr></thead>\n'
            '<tbody>\n%s\n</tbody></table></div></div>\n'
            '<p class="foot">%s</p>\n</div></details></section>'
            % (letter, letter, title, MX_SUB[letter], TX(MX_SUB[letter]), HX("keyline"), letter, attr(title), letter,
               attr(tip2(TH_POS_TIP, E["tip_th_pos"])), heads(base), wth,
               attr(tip2(TH_SPD_TIP % PLACEMENT_NOTE, fmt(E["tip_th_spd"], placement=placement_note_en(), cap="{:,}".format(MT.SPEED_CAP)))), HX("th_spd"),
               attr(tip2(TH_TPT_TIP, E["tip_th_tpt"])), "\n".join(rows), HX("foot")))

mats = "\n".join(html_matrix(l, lst, o, w) for l, lst, o, w in
                 [("c", coding, c_cols, w_cols), ("t", text, t_cols, ()), ("r", reason, r_cols, ())])

# ---- per-model data for the client-side integral score: I = Kc*Fc + Kt*Ft + Kr*Fr ----
# F = the suite's PASS FRACTION (coding: the 32 base tasks). It replaced the rank-percentile M:
#   * M moved when unrelated rows were added or removed (27 rows of one model family shifted everyone);
#   * on tied data M is a step function - one reasoning point (9 -> 8) cost 0.65, as much as eight
#     coding points - while F moves by exactly what was lost;
#   * with WTF inside the count, 192 of 220 models could not reach Mc = 1 at all.
# Only COMPLETE suites are exported, so "did not run the suite" is absent rather than 0: the page
# shows such a model unranked. `w` (WTF) is display-only and never enters I: [passed, attempted,
# tasks that count]. `nr` marks a row registered as unranked: [1, why] - its suite scores are
# exported for display, and the page script gives it no place in any table. `vs` marks a model
# whose memory is an estimate (models_meta.json -> vram_source): the page prints "≈" before it.
SCORED_IDS = {"c": c_base, "t": t_order, "r": r_order}
_m = {}
for suite, lst in SUITES:
    for r in lst:
        e = _m.setdefault(r["k"], {"label": LABEL.get(r["k"], r["k"]), "vram": VRAM[r["k"]], "_tok": [], "_dev": {}})
        if r["complete"]:
            e[suite] = [r["passes"], r["n"]]
        if r["nr"]:
            e["nr"] = [1, nr_title(r["k"])]
        # speed: the scored attempts of the tasks that count (for coding the base tasks, not WTF);
        # a speed at or above MT.SPEED_CAP is a sentinel, not a measurement, and is left out
        ids = SCORED_IDS[suite]
        for t in ids:
            c = r["cells"].get(t)
            if c and c["tok"] and c["tok"] < MT.SPEED_CAP:
                e["_tok"].append(c["tok"])
                e["_dev"].setdefault(c.get("dev") or "?", []).append(c["tok"])
        if suite == "c" and r.get("wtf") and r["wtf"]["attempted"]:
            e["w"] = [r["wtf"]["passes"], r["wtf"]["attempted"], r["wtf"]["n"]]
        if r["k"] in FAM_OF:
            e["fam"] = FAM_OF[r["k"]]
            if r["k"] in FAM_BASE:
                e["fbase"] = 1
        if r["k"] in VS:
            e["vs"] = 1
for e in _m.values():
    tk = e.pop("_tok")
    e["spd"] = round(sum(tk) / len(tk)) if tk else 0
    # the conditions that speed was measured under, where recorded: [tag, tooltip] (see dev_tag); the overall
    # table prints this tooltip, so its English twin goes into the i18n block as well
    _dv_by = {d: sum(v) / len(v) for d, v in e.pop("_dev").items()}
    dtag, dtip = dev_tag(_dv_by)
    if dtag:
        e["dv"] = [dtag, tip2(dtip, dev_tip_en(_dv_by))]
models_json = json.dumps(_m, ensure_ascii=False).replace("</", "<\\/")
fam_json = json.dumps({fid: f.get("label", fid) for fid, f in FAMILY.items()}, ensure_ascii=False).replace("</", "<\\/")
MDP = json.loads(json.dumps(_m))           # the page data exactly as the page script reads it

# ---- English twins of the notes of unranked rows (the page shows the Russian note when a twin is missing or stale)
NR_I18N = {}
for _k, _e in _m.items():
    if "nr" not in _e:
        continue
    _en = nr_title_en(_k)
    if _en:
        NR_I18N[_k] = _en
    else:
        print("WARN: page_strings.NR_EN has no current English twin for the note of %s - the English page shows it in Russian" % _k)

# ---- the static answer: 16 GB, the overall score, Russian (the page script prints the same)
GB_START = 16
A_START = answer_model_py(MDP, GB_START, "I")
LEAD_HTML = lead_text_py(A_START, MDP, "ru")
ANSWER_HTML = answer_html_py(A_START, MDP, "ru")
NRLINE_HTML = nr_line_py(A_START, MDP, "ru", NR_I18N)

# ============================ the test descriptions tab ============================
DTAB = [("coding", "ts_c", "tsn_c", c_order, c_ann), ("text", "ts_t", "tsn_t", t_cols, t_ann), ("reason", "ts_r", "tsn_r", r_cols, r_ann)]
dparts = ['<p class="tlede" data-i18n="ts_lede">%s</p>' % TX("ts_lede")]
for key, lab_k, note_k, order, ann in DTAB:
    dparts.append('<section class="tsuite"><h3 class="tsh"><span data-i18n="%s">%s</span> <span class="tsn" data-i18n="%s">%s</span></h3>'
                  % (lab_k, TX(lab_k), note_k, TX(note_k)))
    for tid in order:
        d = TESTDESC[key].get(tid)
        if not d:
            continue
        badge = esc(short_cols([tid])[0])
        # an annulled test says so on its card, with the reason from its definition
        annp = ('<p class="brief annp"><b>%s</b></p>' % esc(ann_line(ann[tid]))) if tid in ann else ""
        dparts.append(
            '<article class="test" id="d-%s-%s">'
            '<div class="thd"><span class="colbadge">%s</span><span class="ttl">%s</span><span class="tid">%s</span></div>'
            '%s<p class="brief">%s</p>'
            '<details><summary data-i18n="more_ru">%s</summary><div class="detail" lang="ru"><p class="ru-note" lang="en">%s</p>'
            '<div class="row"><span class="lab">%s</span>%s</div>'
            '<div class="row"><span class="lab">%s</span>%s</div>'
            '<div class="row"><span class="lab">%s</span>%s</div>'
            '</div></details></article>'
            % (key, tid, badge, esc(d["title"]), esc(tid), annp, esc(d["brief"]), TX("more_ru"), attr(FILLED["ru_note"][1]),
               TX("lab_task"), esc(d["full"]), TX("lab_answer"), esc(d["answer"]), TX("lab_check"), esc(d["grading"])))
    dparts.append('</section>')
descs_html = "\n".join(dparts)
ANNC_EN = {tid: fmt(tr("en", "ann_card"), date=en_date(dt), reason=r.rstrip(".")) for tid, _, dt, r in ANN_EN_LIST}

# ============================ the key (legend) ============================
# The token cap is explained always; the two rarer kinds only when the page holds such a cell.
KINDS_ON_PAGE = {k for _, lst in SUITES for r in lst for c in r["cells"].values() for k in kinds_of(c)}
# cells whose scored generation used more tokens than the table's budget: (label, test column, passed)
OVER = [(r["label"], short_cols([t])[0], c["f"] >= 1) for l, lst in SUITES for r in lst
        for t, c in r["cells"].items() if c.get("ob") and t in SCORED_IDS[l]]

def _key_html():
    def item(term, k, term_i18n=None):
        # a term that is a word goes through the language switch as text; a mark stays as it is
        ti = (' data-i18n="%s"' % term_i18n) if term_i18n else ""
        return '<dt%s>%s</dt><dd data-i18n-html="%s">%s</dd>' % (ti, term, k, HX(k))
    cells = [item('<i class="p"></i>', "k_p"), item('<i class="f"></i>', "k_f"), item('<i class="f tr"></i>', "k_tr")]
    if "length" in KINDS_ON_PAGE:
        cells.append(item('<i class="f tl"></i>', "k_tl"))
    if "aborted" in KINDS_ON_PAGE:
        cells.append(item('<i class="f ta"></i>', "k_ta"))
    cells.append(item('<i class="f rp"></i>', "k_rp"))
    if OVER:
        cells.append(item('<i class="p ob"></i>', "k_ob"))
    cells.append(item('<i class="na"></i>', "k_na"))
    if any(ANN.values()):
        first = next(t for l in ("c", "t", "r") for t in ANN[l])
        cells.append(item('<span class="annk">%s</span>' % esc(short_cols([first])[0]), "k_ann"))
    rows = [item("№", "k_pos", "th_pos"), item('<span class="kt">29/32 *3 ↑1 †</span>', "k_score"),
            item('<span class="kt fbk">+N</span>', "k_fam")]
    if any(k in UNRANKED for k in EXC_ON_PAGE):
        rows.append(item('<span class="nrb" data-i18n="nr_badge">вне зачёта</span>', "k_nr"))
    rows.append(item(TX("k_gb_t"), "k_gb", "k_gb_t"))
    if w_cols:
        rows.append(item('<span class="kt">%s–%s, WTF</span>' % (short_cols(w_cols)[0], short_cols(w_cols)[-1]), "k_wtf"))
    rows += ['<dt data-i18n-html="k_spd_t">%s</dt><dd data-i18n-html="k_spd">%s</dd>' % (HX("k_spd_t"), HX("k_spd")),
             item(TX("th_tpt"), "k_tpt", "th_tpt"), item(TX("k_hover_t"), "k_hover", "k_hover_t")]
    return ('<div class="keycols"><div><h4 data-i18n="k_cells">%s</h4><dl>\n%s\n</dl></div>'
            '<div><h4 data-i18n="k_rows">%s</h4><dl>\n%s\n</dl></div></div>'
            % (TX("k_cells"), "\n".join(cells), TX("k_rows"), "\n".join(rows)))
KEY_HTML = _key_html()

# ============================ "Как считается балл" ============================
LI_CODING = ("<li><b>Кодинг — %s.</b> Задачи финала AtCoder (WTF) получала только часть моделей. У них отдельный счёт (в счёт идут %s); "
             "в балл, место и интегральную оценку они не входят.</li>" % (ru_n(NC, "задача", "задачи", "задач"), wtf_what()))
# the family switch: its tooltip, and the sentence of the method block about families (question 12 of the third report)
FAM_TIP = ("Семейство — одна исходная модель и её производные: файнтюны, аблитерации, слияния, перепаковки и кванты. "
           "Сворачиваются только семейства, у которых база подтверждена в реестре (models_meta.json): производная, чья база там "
           "не подтверждена, остаётся отдельной строкой. Пока семейства свёрнуты (так по умолчанию), в каждой таблице от семейства "
           "остаётся одна строка — лучшая (при равном балле — сама исходная модель). Баллы от этого не меняются. Места "
           "пересчитываются во всех таблицах: каждое семейство считается один раз, своей лучшей строкой — и в интегральной "
           "таблице, и в номере места (№) и надстрочных местах трёх матриц. В матрицах остальные строки считают семейство по "
           "его лучшей строке, даже если она не помещается в выбранную память. Особый случай — строка с пометкой «своё место»: "
           "лучшая строка её семейства скрыта фильтром (памятью или поиском), и место самой этой строки посчитано так, будто "
           "в семействе она одна. Интегральная таблица считает места только среди помещающихся строк, "
           "поэтому при уменьшенном ползунке памяти места в ней и в матрицах могут различаться. Если показать все строки, "
           "места считаются по всем строкам.")
FILLED["fam_tip"] = [FAM_TIP, PSTR.EN_OF["fam_tip"]]
FAM_TXT = ("Свёрнуты только семейства с базой, подтверждённой в реестре: от каждого показана одна, лучшая строка. "
           "При одной генерации на ячейку разница в 1–3 задачи между базовой моделью и её производной — шум: "
           "вывода о пользе или вреде дообучения из неё не следует.")
_meth = ["<li><b>Семейства свёрнуты по умолчанию.</b> " + FAM_TXT + " Если лучшую строку семейства скрывает фильтр памяти или "
         "поиск, семейство представляет другая его строка: её место посчитано так, будто в семействе она одна. Если это место "
         "отличается от места лучшей строки, у строки пометка «своё место». Кнопка «Показать все строки» возвращает каждую производную отдельной строкой.</li>"]
if any(ANN.values()):
    _meth.append("<li><b>Аннулированная задача не считается.</b> %s. Её столбец оставлен в таблице серым: ответы на неё оценены, "
                 "но ни в балл, ни в отдельный счёт, ни в знаменатель они не входят.</li>" % esc(_ann_all))
if OVER:
    # Not "каждой задаче отведено N": the first runs of the corpus recorded no budget, and some of them
    # had another one (METHODOLOGY.md 6.2). The sentence says what the table's budget is and what the mark shows.
    _meth.append("<li><b>Бюджет токенов.</b> Бюджет таблицы на задачу — %s. Ячейка с плюсом в углу — генерация, занявшая больше: "
                 "эта ячейка получена с бюджетом больше табличного, вердикт оставлен как есть. На этой странице таких ячеек %d (%s). "
                 "Отсутствие плюса не значит, что бюджет был ровно табличным: ранние прогоны его в строку не записывали.</li>"
                 % (BUDGET_RU, len(OVER), "; ".join("%s, задача %s — %s" % (esc(lab), col, "зачтена" if ok else "не зачтена") for lab, col, ok in OVER)))
METH_EXTRA = "".join(_meth)

def sampling_note():
    """The item of "Как считается балл" that says how many generations a cell is and under which
    sampler setting - written from the data, not as a fixed sentence.

    Until 2026-12-06 the page said "every cell is a single generation at temperature 0.2" whatever
    it held. What can make that sentence false is a row registered in models_meta.json ->
    "run_conditions" as generated under other conditions (one June llama.cpp run: temperature 0.6
    and a larger token budget): such a row is named here as the exception, and when it is
    registered as unranked the sentence says that it is shown without a place.
    The rest is enforced before this function runs: MT.load_rows refuses every row that was not
    generated under MT.TABLE_SAMPLING (by its `sampling` field, by the temperature it records or
    by a sent top-p / top-k it records) and every row with a sample index, and the build stops on
    a coding cell that holds several samples - so "one generation, temperature 0.2 sent" is a
    property of the whole table.
    The sentence names what the runners sent PER ENGINE: temperature 0.2 on both, top-p 0.9 and
    top-k 40 on llama.cpp only. That is not one identical sampler across the two engines, and the
    page says so.
    """
    exc = "".join(" Исключение — <b>%s</b>: %s.%s" % (esc(ON_PAGE[k]), esc(RUN_COND[k]["note"].rstrip(".")),
                                                      " Эта строка показана вне зачёта: без места и вне групп равных." if k in UNRANKED else "")
                  for k in EXC_ON_PAGE)
    base = ("Каждой модели раннер отправлял температуру 0.2. Моделям на Ollama — только её: остальные параметры "
            "семплинга (top-p, top-k и прочие) брались из пакета модели, а где пакет их не задаёт — из умолчаний движка. "
            "Моделям на llama.cpp раннер задавал ещё top-p 0.9 и top-k 40, поэтому на двух движках настройка семплинга "
            "не одна и та же.") + exc
    return ("<li><b>Один прогон — одна выборка.</b> Каждая ячейка — единственная генерация. " + base +
            " Разница в 1–3 задачи между двумя моделями лежит внутри 95% интервала, показанного в интегральной таблице.</li>")

SAMPLING_NOTE = sampling_note()
N_VS = len(VS & set(_m))
# The paragraph that stood above the integral table, now the last item of the method block, with one
# sentence on the estimated memory values.
LI_INTEGRAL = (
    "<li><b>Общий балл и его интервал.</b> "
    "<b>I = K<sub>c</sub>·F<sub>c</sub> + K<sub>t</sub>·F<sub>t</sub> + K<sub>r</sub>·F<sub>r</sub></b>, "
    "где F — доля пройденных задач сюиты (кодинг — %s; WTF в I не входит). "
    "I модели зависит только от её собственных ответов и не меняется, когда в таблицу добавляют или из неё убирают другие модели. "
    "<b>Место</b> — группа равных: «54–58» значит, что пять моделей с одинаковым I делят места с 54-го по 58-е; внутри группы порядок алфавитный, скорость на место не влияет. "
    "<b>95%% ДИ</b> — интервал для самой оценки I при выбранных весах. Он собран из интервалов Уилсона трёх сюит (%d, %d и %d задач) по правилу «квадрат и сумма» (MOVER, Ньюкомб): "
    "вниз от I откладывается √Σ K²·(F − l)², вверх — √Σ K²·(u − F)², где [l, u] — интервал Уилсона сюиты. Поэтому интервал всегда содержит I, двигается вместе с ползунками, "
    "а при весе 1 у одной сюиты совпадает с её интервалом Уилсона; сюита с нулевым весом в него не входит. "
    "Он показывает, насколько точно такой набор задач вообще способен измерить модель: если интервалы двух моделей перекрываются, эти задачи их не различают. "
    "Ячейки считаются независимыми испытаниями; разброс между повторными прогонами одной и той же модели в интервал не входит. "
    "Модель, не проходившая сюиту с ненулевым весом, показана внизу без места (<b>—</b>), а не с нулём; обнулите вес этой сюиты — и модель получит место по остальным. "
    "Строка с пометкой «вне зачёта» места не получает при любых весах: её условия прогона отличались от условий таблицы.%s</li>"
    % (ru_n(NC, "базовая задача", "базовые задачи", "базовых задач"), NC, NT, NR,
       (" Знак ≈ у памяти — оценка, а не замер: так у %s." % ru_n(N_VS, "модели", "моделей", "моделей")) if N_VS else ""))
METH_HTML = "\n".join([
    "<li><b>Одна попытка на ячейку.</b> Балл ячейки — базовая попытка модели. Повторный запуск с увеличенным бюджетом токенов показан значком <code>↑</code>, но в балл не входит. Раньше засчитывалась лучшая из попыток, а повтор получала только часть моделей — одни оценивались по одной попытке, другие по двум-трём.</li>",
    LI_CODING,
    "<li><b>Места — группами.</b> Модели с равным баллом делят группу мест (<code>54–58</code>): это одна ступень, а не пять разных мест. Внутри группы порядок алфавитный. Скорость ничью не разбивает: она измерялась в разных условиях (одна видеокарта или две, с ускоренным декодированием и без, разные движки) и показана справочно, вместе с размещением на картах там, где оно записано. Поиск по имени только скрывает строки — места от него не меняются.</li>",
    # the marks of an unfinished generation are glyphs in the cell now (…, … over a dashed line, ⊘), no longer bars under it
    "<li><b>Не закончено — не то же, что неверно.</b> Знак в красной ячейке и <code>*N</code> у балла означают, что генерация не остановилась сама. Причин три, и они показаны по-разному: «…» — выдано ровно столько токенов, сколько разрешал лимит; «…» с пунктиром под ячейкой — движок сам сообщил об остановке по длине (кончился лимит токенов или окно контекста); «⊘» — движок оборвал генерацию, не вернув ни счётчика токенов, ни причины (защита от повторов или падение процесса). Ответ, который модель закончила сама, так не помечается, даже если он остановился за несколько токенов до лимита.</li>",
    "<li><b>Нет сюиты — нет места.</b> Модель, не проходившая сюиту, не получает за неё ноль: в интегральной таблице она показана без места.</li>",
    SAMPLING_NOTE, METH_EXTRA, LI_INTEGRAL])
METH_EN_HTML = ('<div class="meth-en" lang="en"><ul>%s</ul><p class="meth-ru">%s</p></div>'
                % ("".join("<li>%s</li>" % x for x in PSTR.METH_EN), esc(FILLED["meth_ru"][1])))

# ============================ the status line (the banner of the page) ============================
def banner_html():
    """The status line above the folds: the date of the data, the protocol and how many models share
    the top score of each suite, each family counted once (what the collapsed tables show). The numbers
    also sit in data attributes, so that a test can compare them with the page's data. The three
    statements of the old banner are printed in the PDF (BANNER) and on the build's console."""
    return ('<section class="banner" role="note" aria-label="%s" data-i18n-label="status_aria" data-v2runs="%d">'
            '<p class="st" data-i18n-html="status">%s</p></section>' % (TX("status_aria"), len(V2_RESULTS), HX("status")))

# What identifies this build: the protocol version, the grading run of the coding cells and the
# fingerprints of the three graders. Two pages built under different rules or from different
# grading runs carry different stamps; publish.ps1 compares the stamp of the page the site serves
# with the stamp of the file it copied there.
BUILD_STAMP = "protocol=%s; cells=%s; coding=%s; text=%s; reason=%s; v2=%s" % (
    PROTO, CELLS_BLOB.get("generated"), str(CELLS_BLOB.get("grader"))[:12],
    MT.grader_fingerprint("grader_text", MT.code_dirs(ARGS.code_dir))[:12],
    MT.grader_fingerprint("grader_reason", MT.code_dirs(ARGS.code_dir))[:12],
    V2T_SHA[:12] if V2T_SHA else "none")   # the table of the tab Benchmark 26.12 (sha256 of v2_table.json)

# RAW string on purpose: the template carries JS regexes full of backslashes (glob->regex escaping,
# markdown parsing). In a normal string Python eats them - `[.+^${}()|[\]\\]` became `[.+^${}()|[\]\]`,
# an unterminated character class that threw a SyntaxError and killed the ENTIRE inline script
# (slider, tabs, search, integral table all dead). Keep the r prefix.
HTML = r"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light">
<meta name="theme-color" content="#FFFFFF">
<meta name="bench-build" content="__BUILD__">
<title>@@title@@</title>
<script id="boot">(function(){var d=document.documentElement,q=null,s=function(k){try{return localStorage.getItem(k);}catch(e){return null;}};try{q=new URLSearchParams(location.search);}catch(e){}var g=function(k){return q?q.get(k):null;};var t=g('theme')||s('bench-theme');if(t==='dark'||t==='light')d.setAttribute('data-theme',t);if(t==='dark'){var m=document.querySelector('meta[name=theme-color]');if(m)m.setAttribute('content','#0F1419');}var l=g('lang')||s('bench-lang');if(l==='en'||l==='ru')d.setAttribute('lang',l);})();</script>
<style>
:root{--paper:#FFFFFF;--mist:#F4F6F8;--frost:#DDE2E8;--rule:#C3CAD2;--edge:#8592A0;--ink:#16202A;--slate:#56626E;--acc:#3B49C9;--on-acc:#FFFFFF;
  --pass:#5F6B77;--failbg:#EFB5B5;--fail:#7A1C1C;--lg1:#EEF0FB;color-scheme:light;
  --ui:system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans","Helvetica Neue",Arial,sans-serif}
:root[data-theme=dark]{--paper:#0F1419;--mist:#161D24;--frost:#2A333D;--rule:#3D4752;--edge:#66727E;--ink:#E6EBF0;
  --slate:#9DA9B5;--acc:#8390F2;--on-acc:#0F1419;--pass:#8C98A4;--failbg:#6A2A31;--fail:#FFD0D0;--lg1:#1B2133;color-scheme:dark}
/* --edge: the boundary of a field and of a slider's track, 3:1 against the paper (WCAG 1.4.11) */
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
/* on a wide screen the sticky header and the toolbar of the tables cover the top of the page: what is focused or
   jumped to lands below them (the elements themselves keep a small margin) */
@media (min-width:900px){html{scroll-padding-top:calc(var(--hh,56px) + var(--tbh,0px))}
  /* ... and inside a table its head sticks too: what is focused in a table's body lands below the head (--thh, its height,
     set on each table's box by the page script), with Tab and with Shift+Tab (WCAG 2.4.11) */
  .mx tbody :is([tabindex="0"],button,a[href]){scroll-margin-top:calc(var(--thh,52px) + 8px)}}
/* a table that scrolls sideways keeps its place and name columns in view: what is focused in it (a column head's link,
   a mark after a score) lands to the right of them, not under them, and not past the box's right edge. The box's own
   padding, not a margin on the marks: the browser leaves a focused element where it is as long as any part of it, even
   its edge, touches the part of the box inside the padding, and only the padding counts for that. Hence the 32px on
   both sides, more than the widest of these elements: what the browser leaves where it is shows in full. --stw is the
   width of the two sticky columns, measured by the page script (uiThh) */
.mx .tw{scroll-padding-left:calc(var(--stw,224px) + 32px);scroll-padding-right:32px}
/* ... and above and below, what is focused in a table keeps 8px clear of the box's edge and of the window's, so that its
   focus ring (2px, 2px off the element) is not cut (live check of 2026-12-11: Tab scrolled just far enough for the element
   itself). The rule above, more specific, keeps the room for the sticky head at the top of a table's body */
.mx :is([tabindex="0"],button,a[href]){scroll-margin-block:8px}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.5 var(--ui);-webkit-font-smoothing:antialiased}
a{color:var(--acc);text-underline-offset:2px}
button{font:inherit;color:inherit;touch-action:manipulation}
:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
[id]{scroll-margin-top:8px}
::placeholder{color:var(--slate);opacity:1}
h1,h2,h3,h4{text-wrap:balance}
span.sr,caption.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap;margin:0;padding:0}
.skip{position:absolute;left:8px;top:-60px;z-index:30;display:inline-flex;align-items:center;min-height:44px;background:var(--acc);color:var(--on-acc);padding:0 12px;border-radius:6px}
.skip:focus{top:8px}
.wrap{max-width:1120px;margin:0 auto;padding:0 24px}
/* header */
header.top{background:var(--paper);border-bottom:1px solid var(--frost)}
.hbar{max-width:1120px;margin:0 auto;padding:0 24px;min-height:56px;display:flex;align-items:center;gap:8px 24px}
h1{margin:0;font-size:20px;font-weight:650;line-height:1.2}
.tabs{display:flex;gap:4px}
/* a tab's name stays on one line ("Описание тестов" broke in two at 600-960px) */
.tabs button{border:0;background:none;min-height:44px;padding:0 10px;font-size:14px;color:var(--slate);cursor:pointer;white-space:nowrap}
.tabs button[aria-selected=true]{color:var(--ink);font-weight:600;box-shadow:inset 0 -2px var(--acc)}
.tabs button:hover{color:var(--ink)}
/* the two parts of Benchmark 26.09 (results, test descriptions) under the header's two benchmarks */
.stabs{margin-top:8px;border-bottom:1px solid var(--frost)}
/* the tab Benchmark 26.12 (Benchmark v2.0) */
/* (2026-12-14) the answer first: a short lead, the formula quieter than the table, the table in 15px; league 1 is a
   shaded row (explained in the line under the table), not a link-blue number; every sortable head shows a faint arrow */
.v2{padding-top:24px;padding-bottom:32px}
.v2h{margin:0 0 10px;font-size:24px;font-weight:650;line-height:1.25}
.v2sub{font-size:15px;font-weight:400;color:var(--slate);white-space:nowrap}
.v2lead,.v2run,.v2st2,.v2note,.v2go,.v2legend{margin:0 0 12px;font-size:14px;line-height:1.5;color:var(--slate);max-width:72ch}
.v2run{display:inline-block;margin-bottom:10px;padding:2px 10px;border:1px solid var(--frost);border-radius:999px;background:var(--mist);font-size:13px;color:var(--ink)}
.v2lead{margin-bottom:2px;font-size:15px;color:var(--ink)}
.v2go{padding-left:10px;border-left:3px solid var(--rule);color:var(--ink)}
.v2legend{margin-bottom:6px;font-size:13px;max-width:80ch}
.v2sw{display:inline-block;width:12px;height:12px;margin-right:6px;vertical-align:-1px;border:1px solid var(--frost);border-radius:2px;background:var(--lg1)}
.v2w{margin:8px 0 12px}
.v2w .tw>table{margin:0;flex:0 1 auto}
table.v2t{border-collapse:collapse;font-size:15px;font-variant-numeric:tabular-nums}
.v2t th,.v2t td{height:40px;padding:0 10px;text-align:right;white-space:nowrap;border-bottom:1px solid var(--frost)}
.v2t thead th{height:34px;font-size:13px;font-weight:600;line-height:1.2;color:var(--ink);vertical-align:bottom;padding-bottom:5px;border-bottom-color:var(--rule);white-space:normal}
.v2t .v2m{text-align:left;font-weight:500;white-space:normal;min-width:160px;max-width:240px;line-height:1.25}
.v2t thead .v2m{font-weight:600}
.v2t .v2p{color:var(--slate);min-width:36px}
.v2t td.v2i b{font-weight:650}
.v2t td.v2c{color:var(--slate);font-size:14px}
.v2t tr[data-v2lg="1"]>*{background-color:var(--lg1)}
.v2t tr[data-v2lg="1"] td.v2l{color:var(--ink);font-weight:650}
.v2t td.v2s{background-image:linear-gradient(var(--edge),var(--edge)),linear-gradient(var(--frost),var(--frost));background-repeat:no-repeat;background-position:right calc(10px + (100 - var(--p)) * .44px) bottom 6px,right 10px bottom 6px;background-size:calc(var(--p) * .44px) 3px,44px 3px}
.v2t sup.v2lim{font-size:10px;line-height:0;margin-left:3px;color:var(--slate);font-weight:600;cursor:help;white-space:nowrap}
.v2t thead button.v2sb{all:unset;cursor:pointer;display:inline-flex;align-items:flex-end;gap:3px}
.v2t thead button.v2sb:hover span[data-i18n]{text-decoration:underline}
.v2t thead button.v2sb:focus-visible{outline:2px solid var(--acc);outline-offset:2px;border-radius:2px}
.v2t .v2ar{display:inline-block;min-width:10px;font-size:10px;color:var(--acc)}
.v2t .v2ar:empty::after{content:"\2195";color:var(--slate);font-size:11px}
.v2form{margin:0 0 12px;font-size:14px;font-weight:400;line-height:1.5;color:var(--slate)}
.v2hint{margin:0 0 8px;font-size:13px;line-height:1.5;color:var(--slate);max-width:80ch}
.v2wait{margin:4px 0 12px;padding-left:20px;font-size:14px;line-height:1.6}
.v2cnt{margin-left:6px;font-weight:400;color:var(--slate)}
.b09i{margin:12px 0 0;font-size:13px;line-height:1.5;color:var(--slate);max-width:80ch}
.v2wn{font-weight:500}
.v2more,.v2notes{margin:16px 0 0;border-top:1px solid var(--rule)}
.v2more>summary,.v2notes>summary{list-style:none;cursor:pointer;min-height:44px;display:flex;align-items:center;padding-left:24px;position:relative;font-size:15px;font-weight:600;scroll-margin-block:8px}
.v2more>summary::-webkit-details-marker,.v2notes>summary::-webkit-details-marker{display:none}
.v2more>summary::before,.v2notes>summary::before{content:"\25B8";position:absolute;left:4px;font-size:14px;color:var(--slate);transition:transform .12s}
.v2more[open]>summary::before,.v2notes[open]>summary::before{transform:rotate(90deg)}
.v2notes ul{margin:4px 0 0;padding-left:20px;font-size:14px;line-height:1.55;max-width:80ch}
.v2notes li{margin:0 0 8px}
.v2cost td{color:var(--slate)}
.tools{margin-left:auto;display:flex;align-items:center;gap:8px}
.langsw{display:flex;border:1px solid var(--frost);border-radius:6px;overflow:hidden}
.langsw button{border:0;background:none;min-width:40px;min-height:36px;font-size:13px;font-weight:600;color:var(--slate);cursor:pointer}
.langsw button[aria-pressed=true]{background:var(--mist);color:var(--ink)}
.iconbtn{display:inline-flex;align-items:center;justify-content:center;width:40px;height:38px;border:1px solid var(--frost);border-radius:6px;background:none;color:var(--slate);cursor:pointer}
.iconbtn svg{width:20px;height:20px}
.iconbtn .sun{display:none}
:root[data-theme=dark] .iconbtn .sun{display:block}
:root[data-theme=dark] .iconbtn .moon{display:none}
.pdf{font-size:13px;font-weight:600;text-decoration:none;padding:9px 10px;border:1px solid var(--frost);border-radius:6px;color:var(--slate)}
.langsw button:hover,.iconbtn:hover,.pdf:hover{color:var(--ink)}
@media (min-width:900px){header.top{position:sticky;top:0;z-index:5}}
main{padding-bottom:16px}
.panel{display:none}
.panel.active{display:block}
/* memory picker and rank switch */
.pick{padding-top:24px}
#pick-h{margin:0 0 8px;font-size:13px;font-weight:500;color:var(--slate)}
.prow{display:flex;align-items:center;flex-wrap:wrap;gap:12px 16px}
.presets{display:flex;gap:4px}
.presets button{width:48px;height:44px;border:1px solid var(--frost);border-radius:6px;background:var(--paper);font-size:15px;font-weight:600;font-variant-numeric:tabular-nums;cursor:pointer}
.presets button:hover{border-color:var(--slate)}
.presets button[aria-pressed=true]{background:var(--acc);border-color:var(--acc);color:var(--on-acc)}
.unit{font-size:13px;color:var(--slate);margin-left:-8px}
.slide{display:flex;align-items:center;gap:12px;flex:1 1 220px;min-width:200px;max-width:340px}
input[type=range]{-webkit-appearance:none;appearance:none;background:transparent;height:28px;margin:0;cursor:pointer;flex:1;min-width:0}
input[type=range]::-webkit-slider-runnable-track{height:4px;border-radius:2px;background:var(--edge)}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:20px;height:20px;margin-top:-8px;border-radius:50%;background:var(--acc);border:2px solid var(--paper)}
input[type=range]::-moz-range-track{height:4px;border-radius:2px;background:var(--edge)}
input[type=range]::-moz-range-thumb{width:16px;height:16px;border-radius:50%;background:var(--acc);border:2px solid var(--paper)}
#gbo{font-size:13px;font-weight:600;min-width:48px;font-variant-numeric:tabular-nums}
#gcnt{font-size:13px;font-weight:500;color:var(--slate);font-variant-numeric:tabular-nums}
.ranksw{display:inline-flex;margin-top:16px;gap:4px;border-bottom:1px solid var(--frost)}
.ranksw button{border:0;background:none;min-height:44px;padding:0 12px;font-size:14px;color:var(--slate);cursor:pointer}
.ranksw button[aria-pressed=true]{color:var(--acc);font-weight:600;box-shadow:inset 0 -2px var(--acc)}
.ranksw button:hover{color:var(--ink)}
/* the answer */
.answer{margin-top:24px}
#lead{font-size:17px;line-height:1.45;margin:0 0 16px;max-width:80ch}
/* a model name moves to the next line whole instead of breaking at a hyphen (a name longer than the line still wraps) */
#lead b{font-weight:600;display:inline-block;max-width:100%}
table.ans{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
/* a name that wraps (narrow windows) keeps 6px above and below, so that the names of a tie group do not run together */
.ans th,.ans td{padding:6px 8px;height:44px;text-align:left;vertical-align:middle}
.ans thead th{height:32px;font-size:13px;font-weight:500;color:var(--slate);border-bottom:1px solid var(--frost)}
.ans tbody{border-top:1px solid var(--frost)}
.ans thead+tbody{border-top:0}
/* hover only where there is a mouse: on a touch screen a tapped row (or its family button) stayed grey */
@media (hover:hover) and (pointer:fine){.ans tr.r:hover>*{background:var(--mist)}.fam:hover{background:var(--mist)}}
.ans .c-pos{width:64px;white-space:nowrap;line-height:1.15}
.ans .pl{font-weight:600}
.ans .tl{display:block;font-size:12px;color:var(--slate)}
.ans tbody.tie td.c-pos{box-shadow:inset 2px 0 var(--frost)}
.ans th.c-name{font-weight:600}
.ans .nm{font-size:15px}
.fam{border:0;background:none;padding:4px 6px;margin-left:6px;font-size:13px;font-weight:500;color:var(--acc);cursor:pointer;border-radius:4px;min-height:32px}
.ans .c-gb,.ans .c-i,.ans .c-s{text-align:right;white-space:nowrap}
.ans .c-gb{width:56px;color:var(--slate)}
.ans .c-i{width:64px}
.ans td.c-i{font-size:17px;font-weight:650}
.ans .c-ci{width:28%;min-width:180px;padding:0 20px}
.ans .c-s{width:88px;color:var(--slate)}
.ans .c-s.on{color:var(--ink);font-weight:600}
.trk,.ax{position:relative;display:block;height:20px}
.trk::before{content:"";position:absolute;left:0;right:0;top:9px;height:1px;background:var(--frost)}
.trk::after{content:"";position:absolute;left:50%;top:0;bottom:0;border-left:1px dashed var(--frost)}
.ax i{position:absolute;top:2px;transform:translateX(-50%);font-style:normal;font-size:12px;color:var(--slate)}
.ax i:first-child{transform:none}
.ax i:last-child{transform:translateX(-100%)}
.trk .wk{position:absolute;top:9px;height:2px;background:var(--acc);z-index:1}
.trk .wk::before,.trk .wk::after{content:"";position:absolute;top:-3px;width:1px;height:8px;background:var(--acc)}
.trk .wk::before{left:0}
.trk .wk::after{right:0}
.trk .wk.clip::before{content:"\2039";width:auto;height:auto;background:none;color:var(--acc);top:-10px;left:-1px;font-size:13px;line-height:1}
.trk .dt{position:absolute;top:6px;width:7px;height:7px;transform:translateX(-50%);border-radius:50%;background:var(--acc);z-index:2}
.trk .dt.clip{background:var(--paper);box-shadow:inset 0 0 0 1.5px var(--acc)}
.ans tr.tx{display:none}
.ans tbody.open tr.tx{display:table-row}
.ans tr.more td,.ans tr.mem td{height:auto;padding-top:2px;padding-bottom:10px}
.lnk{border:0;background:none;padding:6px 0;color:var(--acc);font-size:14px;cursor:pointer;text-decoration:underline;text-underline-offset:2px;min-height:32px}
.read .lnk{padding:0;min-height:0;font-size:inherit;line-height:inherit}
.ans tr.mem ul{margin:0;padding:0;list-style:none;columns:3 220px;column-gap:24px;font-size:14px;color:var(--slate)}
.ans tr.mem li{break-inside:avoid;padding:2px 0}
.ans tr.mem b{color:var(--ink);font-weight:600}
.axm{display:none}
.nrline{margin:12px 0 0;font-size:14px;color:var(--slate)}
.read{margin:16px 0 0;font-size:14px;color:var(--slate);max-width:96ch}
.allp{margin:12px 0 0}
.allfit{border:1px solid var(--frost);border-radius:6px;background:var(--paper);min-height:44px;padding:0 16px;font-size:14px;font-weight:600;color:var(--acc);cursor:pointer}
.allfit:hover{border-color:var(--acc)}
.info{display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;padding:0;border:1px solid var(--rule);border-radius:50%;background:var(--paper);color:var(--slate);font-size:12px;font-weight:600;cursor:pointer;position:relative;vertical-align:1px}
.info::before{content:"";position:absolute;left:-11px;top:-11px;right:-11px;bottom:-11px}
.info:hover{color:var(--ink);border-color:var(--slate)}
.est::before{content:"\2248";content:"\2248" / "около"}
:root:lang(en) .est::before{content:"\2248";content:"\2248" / "about"}
/* status line */
.banner{margin:32px 0 0;background:var(--mist);padding:10px 16px}
.banner .st{margin:0;font-size:13px;font-weight:500;color:var(--slate);line-height:1.5}
.banner .n{color:var(--ink);font-weight:600}
/* folds */
.folds{margin-top:48px;padding:0 16px}
.folds>h2,.folds>details,.mx summary,.mx .fbody>:not(.twwrap){max-width:1072px;margin-left:auto;margin-right:auto}
.fh{margin-bottom:8px;font-size:13px;font-weight:500;color:var(--slate)}
/* a fold's heading keeps 8px clear of the window's edge when Tab brings it into view, as the marks of the tables do, so
   that its focus ring is not cut (follow-up check of 9c6257d) */
.folds summary{list-style:none;cursor:pointer;min-height:48px;display:flex;align-items:baseline;flex-wrap:wrap;column-gap:12px;padding:12px 0 12px 24px;position:relative;border-top:1px solid var(--rule);scroll-margin-block:8px}
.folds summary::-webkit-details-marker{display:none}
.folds summary::before{content:"\25B8";position:absolute;left:4px;top:12px;font-size:14px;color:var(--slate);transition:transform .12s}
.folds details[open]>summary::before{transform:rotate(90deg)}
.folds summary h3,.folds summary .ft,.folds details.meth>summary{margin:0;font-size:17px;font-weight:600;line-height:1.3}
.folds summary .sub{font-size:14px;color:var(--slate)}
.folds summary:hover h3,.folds summary:hover .ft,.folds details.meth>summary:hover{color:var(--acc)}
.folds details.meth{border-bottom:1px solid var(--rule)}
.fbody{padding:16px 0 24px}
/* the toolbar of the tables: only while a table is open. It spans the width of the tables (its content keeps the
   1072px column), so that rows scrolling under it never show at its sides; the page script measures its height
   (--tbh) and the header's (--hh) for the height of a table's box and for where a fold lands when it is opened */
.control{display:none;margin-bottom:8px;padding:6px 0;align-items:center;justify-content:center;flex-wrap:wrap;gap:6px 24px;font-size:14px;border-bottom:1px solid var(--frost);background:var(--paper)}
.folds.anyopen .control{display:flex}
.mxstat{display:none;margin:0 auto 12px;max-width:1072px;font-size:13px;color:var(--slate)}
.folds.anyopen .mxstat{display:block}
@media (min-width:900px){.control{position:sticky;top:var(--hh,56px);z-index:4}}
.cg{display:flex;align-items:center;flex-wrap:wrap;gap:8px 10px}
.sbtn{border:1px solid var(--frost);border-radius:6px;background:var(--paper);min-height:32px;padding:0 12px;font-size:13px;font-weight:600;cursor:pointer}
.sbtn[aria-pressed=true]{background:var(--acc);border-color:var(--acc);color:var(--on-acc)}
.famsw{display:inline-flex;align-items:center;gap:6px;min-height:32px;cursor:pointer}
.famsw input,.rex input{width:18px;height:18px;accent-color:var(--acc);margin:0}
.fambtn{border:0;background:none;padding:6px 0;color:var(--acc);font-size:14px;cursor:pointer;text-decoration:underline;text-underline-offset:2px}
.famline{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
#q{height:32px;width:220px;padding:0 10px;border:1px solid var(--edge);border-radius:6px;background:var(--paper);color:var(--ink);font:inherit;font-size:14px}
#q.bad{border-color:var(--fail)}
.rex{display:inline-flex;align-items:center;gap:6px;font-size:13px;color:var(--slate);cursor:pointer}
.scount{font-size:13px;color:var(--slate);font-variant-numeric:tabular-nums}
/* the tables */
.twwrap{position:relative}
/* Vertically only the page scrolls. A table that fits the width (class fit, set by the page script: every table from
   1366px on) has no box at all, and on a wide screen its column heads stick under the header and the toolbar. A table
   wider than the screen scrolls sideways in its box: on a phone the box is as tall as the table; on a wide screen it is
   as tall as the space under the header and the toolbar, so that its heads and its sideways scrollbar stay in view,
   and scrolling past its end goes on to the page (no overscroll-behavior) */
.tw{display:flex;overflow:auto;border-top:1px solid var(--frost);border-bottom:1px solid var(--frost)}
@media (min-width:900px){
  /* the matrices take 8px more on each side than the text column, so that the coding matrix (1,321px) fits a
     1366px screen with its scrollbar */
  .mx .twwrap{margin-left:-8px;margin-right:-8px}
  .tw{max-height:calc(100dvh - var(--hh,56px) - var(--tbh,0px) - 8px)}
  .twwrap.fit>.tw{overflow:visible;max-height:none}
  .mx .twwrap.fit thead th{top:calc(var(--hh,56px) + var(--tbh,0px))}
}
.tw>table{flex:none;margin:0 auto}
/* the overall table is narrower than the column of the text: it starts where its weights and its count line start */
#integral .twwrap{max-width:1072px;margin:0 auto}
#integral .tw>table{margin:0}
.twwrap::after{content:"";position:absolute;top:0;right:0;bottom:0;width:32px;background:linear-gradient(to right,transparent,var(--paper));pointer-events:none;opacity:0;transition:opacity .12s}
.twwrap.fr::after{opacity:1}
.mx table{border-collapse:separate;border-spacing:0;font-size:14px;font-variant-numeric:tabular-nums}
.mx th,.mx td{height:28px;padding:0 6px;white-space:nowrap;text-align:center;background-color:var(--paper)}
.mx thead th{position:sticky;top:0;z-index:2}
/* the head row, and its copies that a narrow screen repeats every 20 rows (tr.rh) */
.mx thead th,.mx tr.rh>th{height:34px;font-size:12px;font-weight:500;color:var(--slate);border-bottom:1px solid var(--frost);vertical-align:bottom;padding-bottom:5px}
.mx tr.rh>th{border-top:1px solid var(--frost)}
.mx td.pos,.mx th.pos{position:sticky;left:0;z-index:1;width:64px;min-width:64px;max-width:64px;text-align:right;color:var(--slate);font-size:13px;padding:0 8px 0 4px}
/* the name column sticks right after the place column: --posw is the place column's real width, measured by the page
   script (uiThh), so that a wide place ("184–186") is never cut by the name column when the table is scrolled sideways */
.mx th.ml{position:sticky;left:var(--posw,64px);z-index:1;min-width:160px;max-width:160px;text-align:left;font-weight:500;white-space:normal;line-height:1.25;padding:4px 8px;border-right:1px solid var(--frost)}
.mx thead th.pos,.mx thead th.ml{z-index:3}
/* From 1100px the name column has room, and a model's name no longer breaks at its hyphens into two or three lines (live
   check of 2026-12-11): 240px. So the coding matrix too, where it scrolls sideways anyway: below 1355px it does not fit the
   window even with a 160px name column (its other columns take 1,162px, the margins and the scrollbar 33px), and a narrow
   column bought nothing there but names broken in two (follow-up check of 9c6257d). From 1355px it takes what the window
   leaves beside its other columns, from 160px to 240px. 100vw counts the page's own scrollbar, and at 24/48 GB or "show
   all" the other columns are a little wider, so 1,203px overflowed by a few pixels at 1366-1459px (second follow-up
   check); 1,230px keeps the 160px of before up to 1390px and from there at least 24px more room than before. At 1355-1365px
   (Russian) and 1355-1367px (English) the matrix still scrolls inside its box at 24 GB and more, exactly as before */
@media (min-width:1100px){
  .mx th.ml{min-width:240px;max-width:240px}
}
@media (min-width:1355px){
  .mx table[data-suite=c] th.ml{min-width:clamp(160px,100vw - 1230px,240px);max-width:clamp(160px,100vw - 1230px,240px)}
}
.mx td.num{color:var(--slate);text-align:right;min-width:40px}
.mx td.sc{text-align:left;min-width:88px;padding:0 8px}
.scn{font-weight:600}
.unf,.rsc{font-size:12px;color:var(--slate);margin-left:3px;cursor:help}
.rsc{color:var(--acc)}
.mx a.hl{display:block;min-width:18px;color:var(--slate);text-decoration:none;line-height:24px}
.mx :is(thead,.rh) th:has(>a.hl){padding-left:0;padding-right:0}
.mx thead th.wtfh:has(>a.hl){min-width:26px}
.mx a.hl:hover{color:var(--acc);text-decoration:underline}
.mx :is(thead,.rh) th.wtfh,.mx :is(thead,.rh) th.wtfh a.hl{color:var(--acc)}
.mx :is(thead,.rh) th.annh,.mx :is(thead,.rh) th.annh a.hl{text-decoration:line-through;color:var(--slate)}
.mx td.na{color:var(--slate);padding:0}
.mx td.wsc{min-width:40px}
.mx td.etk,.mx th.etk{min-width:48px;text-align:right;color:var(--slate);padding-right:8px}
.cav{display:block;font-size:12px;line-height:1.15;white-space:normal;max-width:88px;margin-left:auto}
.star{color:var(--slate)}
.dv{font-size:12px;color:var(--slate);border:1px solid var(--frost);border-radius:6px;padding:0 4px;margin-left:4px;cursor:help}
.mx tr.hid,.mx tr.hv,.mx tr.tie-x{display:none}
/* rows that do not fit the memory, shown on request: grey and the name in italics (colour, not opacity: 4.5:1 holds) */
.mx tr.dim>*{color:var(--slate)}
.mx tr.dim th.ml{font-style:italic}
/* a row under the mouse is shaded, a failed cell keeps its red; with a mouse only, as in the answer list: on a phone the
   row a finger tapped (to open a cell's tip) stayed grey (follow-up check of 9c6257d) */
@media (hover:hover) and (pointer:fine){.mx tbody tr:hover>*{background-color:var(--mist)}.mx tbody tr:hover>td.ctr.r{background-color:var(--failbg)}}
.mx tr.gs:not(:first-child)>*{border-top:1px solid var(--rule)}
.mx tr.prep td.pos{color:transparent}
.xr{display:none;margin-left:6px;font-size:12px;font-weight:400;color:var(--slate)}
/* the places in the other tables appear on mouse hover and on keyboard focus only: on a touch screen the row a finger
   touches is "hovered" before the click, the line grew the row, the rows below moved, and the click landed a row lower */
@media (hover:hover) and (pointer:fine){.mx tr:hover .xr{display:inline}}
.mx th.ml:has(:focus-visible) .xr{display:inline}
/* the family mark is one box: where it does not fit beside the name it moves to a line of its own as a whole, and only a
   mark wider than the whole column breaks inside (follow-up check of 9c6257d: a mark held on one line ran out of the 160px
   name column of the coding matrix, over the GB number and the cells; without the box there was no break before it) */
.fb:not(:empty){display:inline-block;margin-left:6px;font-size:12px;font-weight:500;color:var(--acc);cursor:help}
.fb.fw{text-decoration:underline dotted;text-underline-offset:2px}
.nrb{display:inline-block;margin-left:6px;padding:0 6px;border:1px solid var(--slate);border-radius:4px;font-size:12px;font-weight:500;line-height:18px;color:var(--slate);cursor:help;white-space:nowrap}
.mx tr.tiemore td{text-align:left;height:40px;padding-left:72px;white-space:normal}
/* ... but not the empty cell under the places: with its padding (78px) it widened the place column past the 64px where
   the name column sticks, and the name column then cut the last digits of the places ("9–22" read "9–2") */
.mx tr.tiemore td:first-child{padding:0}
.mx tr.tiemore .lnk{position:sticky;left:8px;max-width:min(560px,calc(100vw - 112px));text-align:left}
.foot,.keyline,.icount{font-size:13px;color:var(--slate)}
.foot{margin-top:8px;margin-bottom:0}
.keyline{margin-top:0;margin-bottom:8px}
.icount{margin-top:0;margin-bottom:8px}
/* the task cells: one glyph per state; the fill is the second channel */
/* a task column is 20px with its border (the head's link has no side padding; a WTF column 26px, for its two-letter
   head), so that the 45 columns of the coding matrix fit a 1366px screen with its scrollbar */
.mx td.ctr{width:20px;min-width:20px;max-width:20px;padding:0;border:1px solid var(--paper);font-size:13px;line-height:1;position:relative}
td.ctr.g::before{content:"\2713";content:"\2713" / "решена";color:var(--pass)}
td.ctr.r{background-color:var(--failbg);color:var(--fail);font-weight:600}
td.ctr.r::before{content:"\2717";content:"\2717" / "не решена"}
td.ctr.tr.tc::before{content:"\2026";content:"\2026" / "не закончила: лимит токенов"}
td.ctr.tl::before{content:"\2026";content:"\2026" / "остановлена движком по длине"}
td.ctr.tl,i.f.tl{background-image:repeating-linear-gradient(90deg,var(--fail) 0 3px,transparent 3px 5px);background-size:100% 2px;background-position:left bottom;background-repeat:no-repeat}
td.ctr.ta::before{content:"\2298";content:"\2298" / "оборвана движком"}
/* the corner marks: accent on a passed cell, the cell's own glyph colour on a failed one (accent on the red fill would
   be 4:1 in the light theme and 3.6:1 in the dark one; the fail colour is 5.9:1 and 7.6:1) */
td.ctr.rp::after,td.ctr.ob::after,i.f.rp::after,i.p.ob::after{position:absolute;top:1px;right:1px;font-size:10px;line-height:1;font-weight:700;color:var(--acc)}
td.ctr.r::after,i.f.rp::after{color:var(--fail)}
td.ctr.rp::after{content:"\2191";content:"\2191" / "повтор прошёл"}
td.ctr.ob::after{content:"+";content:"+" / "бюджет выше табличного"}
td.ctr.rp.ob::after{content:"\2191+";content:"\2191+" / "повтор прошёл; бюджет выше табличного"}
td.ctr.an{background-color:var(--mist);color:var(--slate)}
td.ctr.an::before{content:"\2013";content:"\2013" / "аннулирована"}
:root:lang(en) td.ctr.g::before{content:"\2713";content:"\2713" / "solved"}
:root:lang(en) td.ctr.r::before{content:"\2717";content:"\2717" / "not solved"}
:root:lang(en) td.ctr.tr.tc::before{content:"\2026";content:"\2026" / "did not finish: token limit"}
:root:lang(en) td.ctr.tl::before{content:"\2026";content:"\2026" / "stopped by the engine at length"}
:root:lang(en) td.ctr.ta::before{content:"\2298";content:"\2298" / "cut off by the engine"}
:root:lang(en) td.ctr.rp::after{content:"\2191";content:"\2191" / "retry passed"}
:root:lang(en) td.ctr.ob::after{content:"+";content:"+" / "over the table budget"}
:root:lang(en) td.ctr.rp.ob::after{content:"\2191+";content:"\2191+" / "retry passed; over the table budget"}
:root:lang(en) td.ctr.an::before{content:"\2013";content:"\2013" / "annulled"}
.keyline i,.key i{display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;vertical-align:middle;font-style:normal;font-size:13px;font-weight:600;position:relative}
i.p::before{content:"\2713";content:"\2713" / "";color:var(--pass)}
i.f{background-color:var(--failbg);color:var(--fail)}
i.f::before{content:"\2717";content:"\2717" / ""}
i.f.tr::before,i.f.tl::before{content:"\2026";content:"\2026" / ""}
i.f.ta::before{content:"\2298";content:"\2298" / ""}
i.f.rp::after{content:"\2191";content:"\2191" / ""}
i.p.ob::after{content:"+";content:"+" / ""}
i.na::before{content:"\00B7";content:"\00B7" / "";color:var(--slate)}
.annk{text-decoration:line-through;color:var(--slate)}
.obm{color:var(--acc);font-weight:700}
/* the key */
.keycols{display:grid;grid-template-columns:1fr 1fr;gap:16px 48px}
.key h4{margin:0 0 8px;font-size:13px;font-weight:500;color:var(--slate)}
.key dl{margin:0;display:grid;grid-template-columns:auto 1fr;gap:8px 12px;align-items:baseline;font-size:14px}
.key dt{white-space:nowrap;font-weight:600;min-width:28px}
.key dd{margin:0}
.kt{font-variant-numeric:tabular-nums}
.fbk{color:var(--acc)}
/* the method */
.meth ul{margin:0;padding-left:20px}
.meth li{max-width:76ch}
.meth li{margin:8px 0}
/* no monospace on the page: a code sample in the key or the method is set in the page's own type */
.key code,.meth code{font:inherit;font-variant-numeric:tabular-nums}
.meth-ru{font-size:13px;color:var(--slate);margin:16px 0 0}
:root:not(:lang(en)) .meth-en,:root:not(:lang(en)) .ru-note{display:none}
/* the overall table */
.folds details.wts>summary{min-height:44px;padding:10px 0 10px 24px;border-top:0;font-size:15px;font-weight:600;color:var(--acc)}
.wgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:16px 24px;margin:4px 0 8px}
.wcell .wtop{display:flex;justify-content:space-between;align-items:baseline}
.wcell .wname{font-size:14px;font-weight:600}
.wcell .wk{font-size:15px;font-weight:600;font-variant-numeric:tabular-nums}
.wcell input[type=range]{width:100%}
.wraw{font-size:13px;color:var(--slate)}
.wraw sub{font-size:12px}
.wnote{font-size:13px;color:var(--slate);margin:4px 0 8px;max-width:76ch}
.mx td.ival{text-align:left;font-weight:650;padding-right:12px}
.ibar{display:inline-block;vertical-align:middle;width:56px;height:4px;background:var(--frost);margin-left:8px}
.ibar i{display:block;height:100%;background:var(--acc)}
.mx td.ci{text-align:left;color:var(--slate)}
.mx td.miss{color:var(--slate)}
/* a suite at weight 0 does not enter I: its column is struck through (not faded: the text keeps its contrast) */
.mx td.off{text-decoration:line-through;text-decoration-color:var(--rule)}
.mx tr.unr th.ml,.mx tr.unr td{color:var(--slate)}
.mx td.nores{padding:12px;color:var(--slate);text-align:left}
/* the tests tab */
.tests{padding-top:24px}
.tlede{font-size:15px;color:var(--slate);max-width:72ch;margin:0}
.tsuite{margin-top:32px}
.tsh{font-size:17px;font-weight:600;margin:0 0 8px;display:flex;flex-wrap:wrap;gap:4px 12px;align-items:baseline}
.tsn{font-size:13px;font-weight:500;color:var(--slate);max-width:72ch}
.test{padding:12px 0;border-top:1px solid var(--frost)}
.thd{display:flex;align-items:baseline;gap:12px}
.colbadge{flex:none;width:32px;text-align:right;font-weight:600;color:var(--slate);font-variant-numeric:tabular-nums}
.ttl{font-weight:600}
.tid{font-size:12px;color:var(--slate)}
.test .brief,.test details{margin:4px 0 0 44px;max-width:76ch}
.brief{font-size:14px;color:var(--slate)}
.brief.annp{color:var(--ink)}
.test summary{cursor:pointer;color:var(--acc);font-size:14px;min-height:32px;display:inline-flex;align-items:center}
.ru-note{font-size:13px;color:var(--slate);margin:0}
.detail{display:grid;gap:8px;padding:8px 0 4px;font-size:14px}
.detail .lab{display:block;font-size:12px;font-weight:600;color:var(--slate)}
.test.flash{background:var(--mist)}
footer{border-top:1px solid var(--frost);margin-top:48px}
footer .wrap{padding-top:16px;padding-bottom:32px;font-size:13px;color:var(--slate)}
footer .priv{margin:12px 0 0;max-width:72ch;line-height:1.5}
#tip{position:absolute;z-index:20;max-width:320px;padding:8px 10px;border:1px solid var(--rule);border-radius:6px;background:var(--paper);color:var(--ink);font-size:13px;line-height:1.4;white-space:pre-line}
#tip[hidden]{display:none}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important;scroll-behavior:auto!important}}
/* touch: below 900px every control is at least 44px tall (a checkbox through its label) */
@media (max-width:899px){
  .langsw button{min-width:44px;min-height:44px}
  .iconbtn{width:44px;height:44px}
  .pdf{display:inline-flex;align-items:center;min-height:44px;padding:0 12px}
  .sbtn,.lnk,.fambtn,.allfit,.famsw,.rex,.test summary{min-height:44px}
  .fam{display:inline-flex;align-items:center;min-height:44px}
  #q{height:44px}
  input[type=range]{height:44px}
  footer .wrap a{display:inline-flex;align-items:center;min-height:44px;vertical-align:middle}
  /* the link inside a sentence gets its 44px through an invisible box, so that it does not open a gap between lines */
  .read .lnk{position:relative}
  .read .lnk::before{content:"";position:absolute;inset:-12px -4px}
  /* a column head opens its test's description: 24 x 44 on a phone (the columns grow from 20 to 24); the same
     descriptions are a 44px tap away under the tab "Описание тестов" */
  .mx td.ctr{width:22px;min-width:22px;max-width:22px}
  .mx :is(thead,.rh) th a.hl{line-height:44px;min-width:24px}
  .mx :is(thead,.rh) th:has(>a.hl){padding-bottom:0}
  .mx tr.tiemore td{padding-left:8px}
  .mx tr.tiemore .lnk{max-width:calc(100vw - 96px)}
  /* the small marks that open a tip (+N, «своё место», «вне зачёта» in a name cell; *N, ↑N, † after a score) have no tap
     boxes of their own: a tap opens one tip for the whole cell, which explains every mark in it (and, in a name cell,
     the places in the other tables), so each cell is one target that overlaps no other. The 44px boxes around the marks
     overlapped: *N and ↑N side by side, and the rows above and below (the page script, uiCellTip) */
  /* the answer list as cards below 900px: between 600 and 899px its eight columns squeezed the names to 110px */
  .ans thead{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
  .axm{display:block;margin:0 0 2px 48px}
  table.ans,.ans tbody{display:block}
  .ans tr.r{display:flex;flex-wrap:wrap;align-items:baseline;padding:8px 0}
  .ans tr.r::before{content:"";order:4;flex-basis:100%;height:0}
  .ans tr.r>*{height:auto;padding:0}
  .ans tr.r .c-pos{order:1;flex:none;width:48px;white-space:nowrap}
  .ans tr.r .c-name{order:2;flex:1 1 0;min-width:0;overflow-wrap:anywhere}
  .ans tr.r .fam{display:flex;margin:0;padding:0}
  .ans tr.r .c-i{order:3;width:auto;padding-left:8px}
  .ans tr.r .c-gb{order:5;width:auto;margin-left:48px;font-size:13px}
  .ans tr.r .c-gb::after{content:"\00a0" attr(data-l)}
  .ans tr.r .c-s{order:6;width:auto;margin-left:12px;font-size:13px}
  .ans tr.r .c-s::before{content:attr(data-l) "\00a0";color:var(--slate);font-weight:400}
  .ans tr.r .c-ci{order:8;flex:1 1 100%;margin:6px 0 0 48px;min-width:0;width:auto}
  .ans tr.r .trk{height:12px}
  .ans tr.r .trk::before,.ans tr.r .trk .wk{top:5px}
  .ans tr.r .trk .dt{top:2px}
  .ans tbody.tie td.c-pos{box-shadow:none}
  .ans tr.more,.ans tr.mem{display:block;padding-left:48px}
  .ans tr.more td,.ans tr.mem td{display:block;padding:0;height:auto}
  .ans tr.more td:first-child,.ans tr.mem td:first-child{display:none}
  .ans tr.mem[hidden]{display:none}
  /* the rows past the fifth of a long tie group stay folded until the link under them is pressed (the card rule
     above would show them: it is as specific and comes later than the rule that hides them) */
  .ans tr.r.tx{display:none}
  .ans tbody.open tr.r.tx{display:flex}
  /* (2026-12-14) the table of Benchmark 26.12 is wider than a phone: its place and name columns stick to the left */
  .v2t th,.v2t td{padding:0 6px}
  .v2t td.v2s{background-position:right calc(6px + (100 - var(--p)) * .44px) bottom 6px,right 6px bottom 6px}
  .v2t .v2p{position:sticky;left:0;z-index:1;background-color:var(--paper);width:40px;min-width:40px;max-width:40px}
  .v2t .v2m{position:sticky;left:40px;z-index:1;background-color:var(--paper);min-width:124px;max-width:136px;box-shadow:inset -1px 0 var(--frost)}
  .v2cost .v2m{left:0}
  .v2t tr[data-v2lg="1"]>.v2p,.v2t tr[data-v2lg="1"]>.v2m{background-color:var(--lg1)}
}
@media (max-width:599px){
  .wrap,.hbar{padding-left:16px;padding-right:16px}
  .hbar{flex-wrap:wrap;padding-top:8px;padding-bottom:4px;gap:4px 8px}
  h1{font-size:18px;flex:1 1 100%}
  .pdf{display:none}
  .tabs button{padding:0 6px;font-size:13px}
  .presets{flex:1 1 100%}
  .presets button{flex:1;width:auto}
  .unit{display:none}
  .slide{max-width:none;flex:1 1 60%}
  .ranksw{display:flex;width:100%}
  .ranksw button{flex:1;padding:0 2px;font-size:13px;white-space:nowrap}
  #lead{font-size:16px}
  .control{flex-direction:column;align-items:stretch}
  #q{width:100%;font-size:16px}
  .keycols{grid-template-columns:1fr}
  .mx table{font-size:13px}
  .mx td.pos,.mx th.pos{width:56px;min-width:56px;max-width:56px;font-size:12px;padding:0 4px 0 2px}
  .mx th.ml{left:var(--posw,56px);min-width:124px;max-width:124px;font-size:13px}
  .mx .tw{scroll-padding-left:calc(var(--stw,180px) + 32px)}
  .wgrid{grid-template-columns:1fr}
  .test .brief,.test details{margin-left:0}
}
/* 600-719px: the title takes a line of its own (squeezed beside the tabs it broke into four lines) */
@media (min-width:600px) and (max-width:719px){.hbar{flex-wrap:wrap;padding-top:8px;padding-bottom:4px;gap:4px 8px}h1{flex:1 1 100%}}
/* the tabs no longer break, so at 720-819px the Russian title took three lines: less gap and a slightly smaller title
   (two lines from 728px; at 720-727px still three, in a lower header than before) */
@media (min-width:720px) and (max-width:819px){.hbar{column-gap:12px}h1{font-size:18px}}
@media (max-width:359px){.ranksw{display:grid;grid-template-columns:1fr 1fr}}
</style>
</head>
<body>
<a class="skip" href="#answer" data-i18n="skip">@@skip@@</a>
<header class="top"><div class="hbar">
<h1 data-i18n="h1">@@h1@@</h1>
<nav class="tabs btabs" role="tablist" aria-label="@@btabs_aria@@" data-i18n-label="btabs_aria">
<button type="button" role="tab" id="bt-b2612" data-btab="b2612" aria-selected="true" aria-controls="tab-b2612" translate="no">__V2TAB__</button>
<button type="button" role="tab" id="bt-b2609" data-btab="b2609" aria-selected="false" aria-controls="tab-b2609" translate="no">__V2OLD__</button>
</nav>
<div class="tools">
<div class="langsw" id="langsw" role="group" aria-label="@@lang_aria@@" data-i18n-label="lang_aria"><button type="button" data-lang="ru" lang="ru" translate="no" aria-pressed="true">RU</button><button type="button" data-lang="en" lang="en" translate="no" aria-pressed="false">EN</button></div>
<button type="button" id="tt" class="iconbtn" aria-pressed="false" aria-label="@@theme@@" data-i18n-label="theme"><svg class="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 13A9 9 0 1 1 11 3a7 7 0 0 0 10 10z"/></svg><svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1 1M18 18l1 1M5 19l1-1M18 6l1-1"/></svg></button>
<a class="pdf" href="benchmark_combined_report.pdf" title="@@pdf_title@@" data-i18n-title="pdf_title">PDF</a>
</div>
</div></header>
<main>
<section id="tab-b2612" class="panel active" role="tabpanel" aria-labelledby="bt-b2612">
__V2PANEL__
</section><!-- /tab-b2612 -->
<section id="tab-b2609" class="panel" role="tabpanel" aria-labelledby="bt-b2609">
<div class="wrap"><p class="b09i" data-i18n-html="b09_intro">@@!b09_intro@@</p><nav class="tabs stabs" role="tablist" aria-label="@@tabs_aria@@" data-i18n-label="tabs_aria">
<button type="button" role="tab" data-tab="results" aria-selected="true" aria-controls="tab-results" data-i18n="tab_results">@@tab_results@@</button>
<button type="button" role="tab" data-tab="tests" aria-selected="false" aria-controls="tab-tests" data-i18n="tab_tests">@@tab_tests@@</button>
</nav></div>
<section id="tab-results" class="panel active" role="tabpanel" aria-label="@@tab_results@@" data-i18n-label="tab_results">
<div class="wrap">
<section class="pick" aria-labelledby="pick-h">
<h2 id="pick-h" data-i18n="pick_h">@@pick_h@@</h2>
<div class="prow">
<div class="presets" role="group" aria-label="@@presets_aria@@" data-i18n-label="presets_aria">__PRESETS__</div>
<span class="unit" data-i18n="gb">@@gb@@</span>
<div class="slide"><input type="range" id="gb" min="4" max="48" step="1" value="16" aria-label="@@slider_aria@@" data-i18n-label="slider_aria"/><output id="gbo" for="gb">16 @@gb@@</output></div>
<span id="gcnt" role="status" aria-live="polite">__GCNT__</span>
</div>
<div class="ranksw" role="group" aria-label="@@rank_aria@@" data-i18n-label="rank_aria"><button type="button" data-mode="I" aria-pressed="true" data-i18n="rank_i">@@rank_i@@</button><button type="button" data-mode="c" aria-pressed="false" data-i18n="rank_c">@@rank_c@@</button><button type="button" data-mode="t" aria-pressed="false" data-i18n="rank_t">@@rank_t@@</button><button type="button" data-mode="r" aria-pressed="false" data-i18n="rank_r">@@rank_r@@</button></div>
</section>
<section class="answer" id="answer" aria-labelledby="lead">
<p id="lead">__LEAD__</p>
<div id="alist">__ANSWER__</div>
<p class="nrline" id="nrline"__NRHID__>__NRLINE__</p>
<p class="read"><span id="readm">__READ__</span> <span data-i18n="read_ci">@@read_ci@@</span> <button type="button" class="lnk" data-go="meth" data-i18n="how">@@how@@</button></p>
<p class="allp"><button type="button" class="allfit" id="allfit">__ALLFIT__</button></p>
</section>
__BANNER__
</div>
<div class="folds" id="folds">
<h2 class="fh" data-i18n="folds_h">@@folds_h@@</h2>
<span class="sr" id="mxlive" aria-live="polite"></span>
<section class="control" id="mxbar" aria-label="@@mxbar_aria@@" data-i18n-label="mxbar_aria">
<div class="cg"><button type="button" id="mxall" class="sbtn" aria-pressed="false" data-i18n="mxall">@@mxall@@</button><button type="button" class="lnk" id="mxgo" data-i18n="mxgo">@@mxgo@@</button></div>
<div class="cg"><label class="famsw" title="__FAMTIP__"><input type="checkbox" id="fam" checked/> <span data-i18n="fam_sw">@@fam_sw@@</span></label><button type="button" class="info" data-tip-from="famsw" aria-label="@@info_aria@@" data-i18n-label="info_aria">?</button><button type="button" class="fambtn" id="famall" aria-controls="fam">__FAMBTN__</button><span class="famline" id="famnote"></span></div>
<div class="cg"><input id="q" type="search" placeholder="@@q_ph@@" data-i18n-ph="q_ph" autocomplete="off" spellcheck="false" aria-label="@@q_aria@@" data-i18n-label="q_aria"/><label class="rex"><input type="checkbox" id="rex"/> regex</label><button type="button" class="info" data-tip-key="search_tip" aria-label="@@search_info@@" data-i18n-label="search_info">?</button><span class="scount" id="scount"></span></div>
</section>
<p class="mxstat" id="mxstat" role="status"></p>
<section class="mx" id="integral"><details class="fold mxd" id="mx-i"><summary><h3 class="ft" data-i18n="mx_i_t">@@mx_i_t@@</h3> <span class="sub" data-i18n="mx_i_sub">@@mx_i_sub@@</span></summary>
<div class="fbody">
<details class="wts"><summary data-i18n="wts">@@wts@@</summary>
<div class="wgrid">
<div class="wcell"><div class="wtop"><span class="wname" data-i18n="rank_c">@@rank_c@@</span><span class="wk" id="wcv">33</span></div>
<input type="range" id="wc" min="0" max="100" value="33" aria-label="@@w_aria_c@@" data-i18n-label="w_aria_c"/>
<div class="wraw">K<sub>c</sub> = <b id="kc">0.33</b></div></div>
<div class="wcell"><div class="wtop"><span class="wname" data-i18n="rank_t">@@rank_t@@</span><span class="wk" id="wtv">33</span></div>
<input type="range" id="wt" min="0" max="100" value="33" aria-label="@@w_aria_t@@" data-i18n-label="w_aria_t"/>
<div class="wraw">K<sub>t</sub> = <b id="kt">0.33</b></div></div>
<div class="wcell"><div class="wtop"><span class="wname" data-i18n="rank_r">@@rank_r@@</span><span class="wk" id="wrv">33</span></div>
<input type="range" id="wr" min="0" max="100" value="33" aria-label="@@w_aria_r@@" data-i18n-label="w_aria_r"/>
<div class="wraw">K<sub>r</sub> = <b id="kr">0.33</b></div></div>
</div>
<p class="wnote" data-i18n="wnote">@@wnote@@</p>
</details>
<p class="icount"><span id="icount"></span></p>
<div class="twwrap"><div class="tw"><table aria-label="@@mx_i_t@@" data-i18n-label="mx_i_t">
<thead><tr><th scope="col" class="pos" title="__TIPI_POS__" data-i18n="th_pos">№</th><th scope="col" class="ml" data-i18n="th_model">@@th_model@@</th><th scope="col" class="num" data-i18n="gb">@@gb@@</th><th scope="col" title="__TIPI_C__" data-i18n="rank_c">@@rank_c@@</th><th scope="col" title="__TIPI_T__" data-i18n="rank_t">@@rank_t@@</th><th scope="col" title="__TIPI_R__" data-i18n="rank_r">@@rank_r@@</th><th scope="col" class="sc">I</th><th scope="col" title="__TIPI_CI__" data-i18n="th_ci">@@th_ci@@</th><th scope="col" class="wtfh" title="__TIPI_WTF__">WTF</th><th scope="col" class="etk spd" title="__TIPI_SPD__" data-i18n-html="th_spd">@@!th_spd@@</th></tr></thead>
<tbody id="ibody"></tbody>
</table></div></div>
<p class="foot">@@!foot@@</p>
</div></details></section>
__MATS__
<details class="fold" id="key"><summary><h3 class="ft" data-i18n="key_t">@@key_t@@</h3> <span class="sub" data-i18n="key_sub">@@key_sub@@</span></summary>
<div class="fbody key">
__KEY__
</div></details>
<details class="meth"><summary><h3 class="ft" data-i18n="meth_t">@@meth_t@@</h3></summary>
<div class="fbody">
__METH_EN__
<ul lang="ru">
__METH__
</ul>
</div></details>
</div>
</section>
<section id="tab-tests" class="panel" role="tabpanel" aria-label="@@tab_tests@@" data-i18n-label="tab_tests">
<div class="wrap tests">
__DESCS__
</div>
</section>
</section><!-- /tab-b2609 -->
</main>
<footer><div class="wrap"><div data-i18n-html="footer">@@!footer@@</div><p id="privacy" class="priv" data-i18n-html="priv">@@!priv@@</p></div></footer>
<div id="tip" role="tooltip" hidden></div>
<script id="i18n" type="application/json">__I18N__</script>
<script id="mdata" type="application/json">__MODELS__</script>
<script id="fdata" type="application/json">__FAMS__</script>
<script>
const root=document.documentElement,RM=matchMedia('(prefers-reduced-motion:reduce)');
// ---- storage and the address: every access guarded (private mode, a page opened from disk, the test stub)
function uiGet(k){ try{ return localStorage.getItem(k); }catch(e){ return null; } }
function uiSet(k,v){ try{ localStorage.setItem(k,v); }catch(e){} }
function uiParam(n){ try{ if(typeof location.search!=='string') return null; return new URLSearchParams(location.search).get(n); }catch(e){ return null; } }
// ---- theme: the boot script in the head has set data-theme from the stored choice before the first paint.
// Light unless the reader chose dark: the system setting is not followed (the owner's decision)
const uiTt=document.getElementById('tt');
function uiDark(){ return root.getAttribute('data-theme')==='dark'; }
function uiThemeSync(){ if(uiTt) uiTt.setAttribute('aria-pressed',uiDark()?'true':'false');
  // the colour of the browser's own bar follows the page's theme (the boot script sets it for a stored dark choice)
  const m=document.querySelector('meta[name=theme-color]'); if(m&&m.setAttribute) m.setAttribute('content',uiDark()?'#0F1419':'#FFFFFF'); }
uiTt.addEventListener('click',()=>{ const t=uiDark()?'light':'dark'; root.setAttribute('data-theme',t); uiSet('bench-theme',t); uiThemeSync(); });
// ---- tabs
// the two benchmarks (since 2026-12-13): Benchmark 26.12 opens first; its address is #b2612, the other's #b2609.
// A link into Benchmark 26.09 (a test card #d-..., or ?gb= / ?rank= / ?open= of a shared view) opens that one.
const bTabBtns=Array.prototype.slice.call(document.querySelectorAll('.btabs button'));
const bPanels={b2612:document.getElementById('tab-b2612'),b2609:document.getElementById('tab-b2609')};
let uiBTab='b2612';
function showBTab(name,keepHash){ if(!(name in bPanels)) return; const was=uiBTab; uiBTab=name;
  bTabBtns.forEach(b=>b.setAttribute('aria-selected',b.dataset.btab===name?'true':'false'));
  Object.keys(bPanels).forEach(k=>{ if(bPanels[k]) bPanels[k].classList.toggle('active',k===name); });
  const sk=document.querySelector('a.skip'); if(sk&&sk.setAttribute) sk.setAttribute('href',name==='b2609'?'#answer':(document.getElementById('v2t')?'#v2t':'#tab-b2612'));
  if(!keepHash){ try{ if(typeof history!=='undefined'&&history.replaceState&&typeof location.search==='string')
    history.replaceState(null,'',location.pathname+location.search+'#'+name); }catch(e){} }
  // the tables of Benchmark 26.09 measure themselves when they are shown (a hidden table has no width)
  if(name==='b2609'&&was!=='b2609'&&typeof render==='function') render(); }
function tabKeys(btns,show,attr){ return e=>{
  const i=btns.indexOf(document.activeElement);if(i<0)return;let j=-1;
  if(e.key==='ArrowRight'||e.key==='ArrowDown')j=(i+1)%btns.length;
  else if(e.key==='ArrowLeft'||e.key==='ArrowUp')j=(i-1+btns.length)%btns.length;
  else if(e.key==='Home')j=0;else if(e.key==='End')j=btns.length-1;
  if(j<0)return;e.preventDefault();btns[j].focus();show(btns[j].dataset[attr]);}; }
bTabBtns.forEach(b=>b.addEventListener('click',()=>showBTab(b.dataset.btab)));
// (2026-12-13) the table of Benchmark 26.12 can be ordered by a column: place (the order by I, in which the page is
// built), I or a suite. A score column puts the highest first, a second click reverses; equal values keep the order
// by I. The place and the league of a row do not change.
(function(){ const t=document.getElementById('v2t'); if(!t||!t.tBodies||!t.tBodies.length||!t.tHead) return;
  const tb=t.tBodies[0], btns=Array.prototype.slice.call(t.tHead.querySelectorAll('button.v2sb'));
  let cur=0, dir=1;
  const ord=tr=>Number(tr.getAttribute('data-v2o'));
  const key=(tr,c)=>{ if(c===0) return -ord(tr); const x=parseFloat((tr.cells[c]||{}).textContent); return isNaN(x)?-Infinity:x; };
  function sortV2(c){ if(c===cur) dir=-dir; else { cur=c; dir=1; }
    const rows=Array.prototype.slice.call(tb.rows).filter(r=>r.hasAttribute('data-v2o'));
    rows.sort((a,b)=>{ const x=key(a,c), y=key(b,c); return x!==y?(x<y?dir:-dir):ord(a)-ord(b); });
    rows.forEach(r=>tb.appendChild(r));
    btns.forEach(b=>{ const bc=Number(b.getAttribute('data-v2c')), th=b.parentNode, ar=b.querySelector('.v2ar');
      let s='none'; if(bc===cur) s=(c===0)===(dir===1)?'ascending':'descending';
      th.setAttribute('aria-sort',s); if(ar) ar.textContent=s==='ascending'?'\u25B2':s==='descending'?'\u25BC':''; }); }
  btns.forEach(b=>b.addEventListener('click',()=>sortV2(Number(b.getAttribute('data-v2c'))))); })();
document.querySelector('.btabs').addEventListener('keydown',tabKeys(bTabBtns,n=>showBTab(n),'btab'));
// the two parts of Benchmark 26.09: its results and the descriptions of its tests
const tabBtns=Array.prototype.slice.call(document.querySelectorAll('.stabs button'));
const panels={results:document.getElementById('tab-results'),tests:document.getElementById('tab-tests')};
function showTab(name){if(uiBTab!=='b2609')showBTab('b2609',true);tabBtns.forEach(b=>b.setAttribute('aria-selected',b.dataset.tab===name?'true':'false'));Object.keys(panels).forEach(k=>panels[k].classList.toggle('active',k===name));}
tabBtns.forEach(b=>b.addEventListener('click',()=>showTab(b.dataset.tab)));
document.querySelector('.stabs').addEventListener('keydown',tabKeys(tabBtns,showTab,'tab'));
// ---- the reader's choices: the address first, then what this browser remembers, then the defaults
let uiLang=(function(){ const l=uiParam('lang')||uiGet('bench-lang'); return (l==='en'||l==='ru')?l:'ru'; })();
let uiMode=(function(){ const r=uiParam('rank'); return (r==='c'||r==='t'||r==='r')?r:'I'; })();
// an integer is clamped to 4..48, a negative one too (?gb=-3 is 4: live check of 2026-12-11); anything else is ignored
const uiGbStart=(function(){ let g=uiParam('gb'); if(g===null||g==='') g=uiGet('bench-gb');
  if(g===null||g===undefined||!/^-?\d+$/.test(String(g).trim())) return null; return Math.max(4,Math.min(48,parseInt(g,10))); })();
const uiI18n=(function(){ try{ const o=JSON.parse(document.getElementById('i18n').textContent); return (o&&typeof o==='object')?o:{}; }catch(e){ return {}; } })();
function uiT(k){ const d=(uiLang==='en'?uiI18n.ui:uiI18n.ru)||{}; return (k in d)?d[k]:tr(uiLang,k); }
const sl=document.getElementById('gb'),ou=document.getElementById('gbo'),cn=document.getElementById('gcnt');
const MD=JSON.parse(document.getElementById('mdata').textContent);
const qEl=document.getElementById('q'),rexEl=document.getElementById('rex'),scEl=document.getElementById('scount');
const famEl=document.getElementById('fam'),FAMN=JSON.parse(document.getElementById('fdata').textContent);
const famAll=document.getElementById('famall');
let uiMxAll=false;
const uiTieOpen=new Set();
// What the places in the three matrices are recomputed from when families are collapsed: the pass
// fraction of every model in every suite it ran completely (the same numbers I is computed from),
// and the family of every model. A row registered as unranked (m.nr) is left out: it has no place
// in any table, and no tie group counts it.
const SC={c:{},t:{},r:{}},FAMK={};
Object.keys(MD).forEach(k=>{ const m=MD[k]; if(m.fam) FAMK[k]=m.fam; ['c','t','r'].forEach(s=>{ if(m[s]&&!m.nr) SC[s][k]=m[s][0]/m[s][1]; }); });
// rows a collapsed table hides: every member of a family but one
const FAMHID=(function(){ const seen={}; let n=0; Object.keys(MD).forEach(k=>{ const f=MD[k].fam; if(!f) return; if(seen[f]) n++; else seen[f]=1; }); return n; })();

// --- name search. Default: glob (`*`/`?`) anchored, so "qwen*" means "starts with qwen";
// a query without wildcards is a plain substring match. The regex checkbox passes the query through raw. ---
function buildMatcher(){
  const raw=(qEl.value||'').trim();
  qEl.classList.remove('bad');
  if(!raw) return null;
  try{
    if(rexEl.checked) return new RegExp(raw,'i');
    if(/[*?]/.test(raw)){
      const rx=raw.replace(/[.+^${}()|[\]\\]/g,'\\$&').replace(/\*/g,'.*').replace(/\?/g,'.');
      return new RegExp('^'+rx+'$','i');
    }
    return new RegExp(raw.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'),'i');
  }catch(e){ qEl.classList.add('bad'); return null; }
}
function nameOf(k){ return (MD[k]&&MD[k].label)?MD[k].label:k; }
// A small mark of a matrix that opens a tip (+N, «вне зачёта», *N, ↑N) is a button: the Tab key reaches it, Enter or a
// click opens its tip, and a screen reader reads the tip as its description. An empty mark is none.
function uiMark(e){ if(!e||!e.setAttribute) return;
  if(e.textContent&&e.getAttribute('title')){ e.setAttribute('role','button'); e.setAttribute('tabindex','0'); }
  else { e.removeAttribute('role'); e.removeAttribute('tabindex'); } }

function render(){
  const b=+sl.value; ou.textContent=b+'\u00a0'+tr(uiLang,'gb');
  const re=buildMatcher(), collapse=famEl.checked;
  // match: the models the search matches; onM: those of them a table shows now (the search counter counts these)
  const seen=new Set(),fit=new Set(),match=new Set(),onM=new Set();
  // Families collapsed: the places in the matrices (the № column and the cross-table places) count
  // every family once, as the integral table does - see collapsedPos(). The text the server built
  // (places among all rows) is kept in data-p0 / data-x0 and put back when the switch is turned off.
  const CP=collapse?{c:collapsedPos(SC.c,FAMK),t:collapsedPos(SC.t,FAMK),r:collapsedPos(SC.r,FAMK)}:null;
  document.querySelectorAll('table[data-suite]').forEach(tbl=>{
    const suite=tbl.dataset.suite;
    // the fold rows of long tie groups and the repeated head rows are built by the previous render: drop them first
    tbl.querySelectorAll('tr.tiemore,tr.rh').forEach(x=>{ if((x.classList.contains('tiemore')||x.classList.contains('rh'))&&x.parentNode) x.parentNode.removeChild(x); });
    const st=Array.prototype.map.call(tbl.querySelectorAll('tr[data-v]'),row=>{
      const m=row.dataset.m,xr=row.querySelector('.xr');
      if(row.dataset.p0===undefined){ row.dataset.p0=row.cells[0].textContent; if(xr) row.dataset.x0=xr.textContent; }
      // famReps() compares the places among ALL rows (data-p0), whatever is displayed
      const sn=row.querySelector('.scn');
      const s={tr:row,f:row.dataset.f||'',okV:(+row.dataset.v)<=b,okQ:!re||re.test(nameOf(m)),
               pos:row.dataset.p0,base:row.dataset.b==='1',sc:sn?sn.textContent:'',weaker:false};
      row.cells[0].textContent=(CP&&CP[suite]&&CP[suite][m])?fmtPos(CP[suite][m]):row.dataset.p0;
      if(xr) xr.textContent=CP?['c','t','r'].filter(l=>l!==suite&&CP[l][m]).map(l=>l+':'+fmtPos(CP[l][m])).join(', '):row.dataset.x0;
      seen.add(m); if(s.okV) fit.add(m); if(s.okQ) match.add(m);
      return s;
    });
    // family collapse: which row stays is decided by famReps() (pure, tested under node); with the rows that do not fit
    // shown, the family's best row stays even when it does not fit
    const fr=collapse?famReps(st,uiMxAll):{rep:{},cnt:{}};
    // per family: how many rows are visible under the memory filter, and its best row (rows are best-first)
    const vis={},best={};
    st.forEach(s=>{ if(!s.f) return; if(best[s.f]===undefined) best[s.f]=s; if(s.okQ&&(s.okV||uiMxAll)) vis[s.f]=(vis[s.f]||0)+1; });
    st.forEach((s,i)=>{
      const mine=collapse&&!!s.f&&fr.rep[s.f]===i;
      s.tr.classList.toggle('dim',!s.okV);
      s.tr.classList.toggle('hv',!s.okV&&!uiMxAll);
      s.tr.classList.toggle('hid',!s.okQ||(collapse&&!!s.f&&!mine));
      // the mark of a family's row (+N, «своё место»): its span is made here, at the end of the name cell
      let fb=s.tr.querySelector('.fb');
      if(!fb&&s.f&&s.tr.cells[1]&&s.tr.cells[1].insertAdjacentHTML){ s.tr.cells[1].insertAdjacentHTML('beforeend','<span class="fb"></span>'); fb=s.tr.querySelector('.fb'); }
      if(fb){ const n=mine?(vis[s.f]||0)-((s.okQ&&(s.okV||uiMxAll))?1:0):0;
        // a weaker representative: the row shown is not at the place of the family's best row (famReps() then took it
        // because a filter hides the best one), so it stands at the place it would hold as the family's only row
        // (collapsedPos), which can differ from its neighbours'. The row always says so in words, "своё место" (own
        // place): after +N, or - when no other row of the family is shown - as "семейство: своё место"; the tip says why,
        // and only a row at the best row's place has the tip "показана лучшая". The rule texts of the page name this
        const bs=best[s.f], weaker=mine&&famWeaker(s,bs);
        s.weaker=!!weaker;
        fb.textContent=n>0?('+'+n+(weaker?tr(uiLang,'fam_own'):'')):(weaker?tr(uiLang,'fam_mark'):'');
        if(fb.classList) fb.classList.toggle('fw',!!weaker);
        fb.title=n>0?(fmt(tr(uiLang,weaker?'fam_title_w':'fam_title'),{f:FAMN[s.f]||s.f,n:n,rows:plural(uiLang,'n_famrow',n)})+(weaker?tr(uiLang,'fam_weaker'):''))
                    :(weaker?fmt(tr(uiLang,'fam_weaker0'),{f:FAMN[s.f]||s.f}):'');
        uiMark(fb); }
    });
    // the groups as drawn: a run of visible rows with one score (mxRuns). A group starts with a rule and prints its
    // place once; a weaker representative inside it prints its own place. A group of more than 12 visible rows
    // (search empty only) keeps its first 5 and a line that opens the rest.
    const on=st.filter(s=>!s.tr.classList.contains('hid')&&!s.tr.classList.contains('hv'));
    // a row that is not hidden matches the search (a search miss is 'hid'); while a search is typed no tie group folds
    on.forEach(s=>onM.add(s.tr.dataset.m));
    mxRuns(on.map(s=>({p:s.tr.cells[0].textContent,s:s.sc,w:s.weaker}))).forEach(g=>{
      const n=g.j-g.i+1,key=suite+'|'+g.p,fold=!re&&g.p!=='—'&&n>12&&!uiTieOpen.has(key);
      let said=false;
      for(let x=g.i;x<=g.j;x++){ const c=on[x].tr.classList,q=on[x].tr.cells[0].textContent;
        c.toggle('tie-x',fold&&x-g.i>=5); c.toggle('gs',x===g.i); c.toggle('prep',x>g.i&&q===g.p&&said);
        if(q===g.p&&!c.contains('tie-x')) said=true; }
      // the fold line carries how many rows it opens and their place: the words said when it is opened (uiTieFocus)
      if(fold&&on[g.i+4].tr.insertAdjacentHTML)
        on[g.i+4].tr.insertAdjacentHTML('afterend','<tr class="tiemore"><td></td><td colspan="999"><button type="button" class="lnk" data-tie="'+escH(key)+'" data-n="'+(n-5)+'" data-p="'+escH(g.p)+'">'+escH(fmt(tr(uiLang,'tiemore'),{n:n-5,place:g.p}))+'</button></td></tr>');
    });
    // Below 900px the column heads cannot stick (the table scrolls sideways in its own box while the page scrolls
    // down): the head row is repeated, as a copy that screen readers and the Tab key skip, before the first group
    // that starts after 20 rows shown - so that it never splits a tie group - or inside a long open group after 40
    const hr=tbl.tHead&&tbl.tHead.rows&&tbl.tHead.rows[0];
    if(hr&&hr.cloneNode&&!uiWide.matches){
      const vr=on.filter(s=>!s.tr.classList.contains('tie-x'));
      let since=0;
      vr.forEach((s,x)=>{
        if(x>0&&x<vr.length-1&&((since>=20&&s.tr.classList.contains('gs'))||since>=40)){
          const c=hr.cloneNode(true); c.className='rh'; c.setAttribute('aria-hidden','true');
          c.querySelectorAll('[title],[data-i18n],[data-i18n-html],a').forEach(e=>{ ['title','data-i18n','data-i18n-html'].forEach(a=>e.removeAttribute(a)); if(e.tagName==='A') e.setAttribute('tabindex','-1'); });
          s.tr.before(c); since=0; }
        since++; });
    }
  });
  // the line for the family switch: what "collapsed" means for the places, and - when some rows do not
  // fit the GPU-memory setting - where the matrices and the integral table then count differently
  const fn=document.getElementById('famnote');
  if(fn) fn.textContent=uiLang==='ru'?famNote(collapse,fit.size===seen.size):famNote(collapse,fit.size===seen.size,uiLang);
  // the switch is a visible button as well: it says what a click will do, with the numbers
  if(famAll) famAll.textContent=famButton(collapse,Object.keys(MD).length,FAMHID,uiLang);
  cn.textContent=fitLine(fit.size,seen.size,uiLang);
  sl.setAttribute('aria-valuetext',b+'\u00a0'+tr(uiLang,'gb')+' — '+fitLine(fit.size,seen.size,uiLang));
  const ms=document.getElementById('mxstat'); if(ms) ms.textContent=fmt(tr(uiLang,uiMxAll?'mxstat_all':'mxstat'),{gb:b,fit:fit.size,total:seen.size,fam:collapse?tr(uiLang,'mxstat_fam'):''});
  const ma=document.getElementById('mxall'); if(ma) ma.setAttribute('aria-pressed',uiMxAll?'true':'false');
  const af=document.getElementById('allfit'); if(af) af.textContent=fmt(tr(uiLang,'allfit'),{fit:fit.size,fit_w:plural(uiLang,'n_model',fit.size),gb:b});
  document.querySelectorAll('.presets button').forEach(x=>x.setAttribute('aria-pressed',(+x.dataset.gb===b)?'true':'false'));
  document.querySelectorAll('.ranksw button').forEach(x=>x.setAttribute('aria-pressed',x.dataset.mode===uiMode?'true':'false'));
  const iOn=buildIntegral(b,re);
  // The search counter counts the models the tables show: a matching row visible in a matrix, or in the overall table
  // under its own name (a collapsed family is shown there by its best row that the search matches). The models the
  // search matches but no table shows are said apart: those that do not fit the memory, and those folded into a family.
  // (Live check of 2026-12-11: the counter counted every match - «найдено: 52» over tables of 2 rows.)
  if(re){ (iOn||[]).forEach(k=>onM.add(k));
    let mem=0,fam=0; match.forEach(m=>{ if(onM.has(m)) return; if(!fit.has(m)&&!uiMxAll) mem++; else fam++; });
    scEl.textContent=foundLine(onM.size,mem,fam,uiLang); }
  else scEl.textContent='';
  renderAnswer(b);
  uiFades();
  uiThh();
  uiSync();
}
// the answer at the top: the best places among the models that fit, in the chosen ranking
function renderAnswer(b){
  const A=answerModel(MD,b,uiMode);
  const le=document.getElementById('lead'); if(le) le.innerHTML=leadText(A,MD,uiLang);
  const al=document.getElementById('alist'); if(al) al.innerHTML=answerHTML(A,MD,uiLang);
  const nl=document.getElementById('nrline'); if(nl){ const h=nrLine(A,MD,uiLang,uiI18n.nr||{}); nl.innerHTML=h; nl.hidden=!h; }
  const rd=document.getElementById('readm'); if(rd) rd.textContent=tr(uiLang,'read_'+uiMode.toLowerCase());
}

// --- integral score ---
// I = Kc*Fc + Kt*Ft + Kr*Fr, F = the suite's pass fraction. computeIntegral() is PURE (no DOM) so the
// regression test can run it under node against a Python reference (selftest_aggregate.py).
function wilson(p,n){
  // 95% Wilson score interval for p passes out of n cells
  if(n<=0) return [0,1];
  const z=1.959963984540054,ph=p/n,d=1+z*z/n,c=(ph+z*z/(2*n))/d,h=z*Math.sqrt(ph*(1-ph)/n+z*z/(4*n*n))/d;
  return [Math.max(0,c-h),Math.min(1,c+h)];
}
function integralCI(I,parts){
  // 95% interval of the weighted score I ITSELF. parts = [[K, passes, n], ...], one per suite with K > 0.
  // Square-and-add over the per-suite Wilson intervals [l, u] (MOVER / Newcombe):
  //   lo = I - sqrt(sum K^2 (F - l)^2),  hi = I + sqrt(sum K^2 (u - F)^2),  F = passes / n.
  // It contains I for every model at every slider setting, moves with the sliders, and with one
  // suite at weight 1 it is that suite's Wilson interval. The Python twin is master_table.integral_interval.
  let a=0,b=0;
  parts.forEach(q=>{ const f=q[1]/q[2],ci=wilson(q[1],q[2]),dl=q[0]*(f-ci[0]),du=q[0]*(ci[1]-f); a+=dl*dl; b+=du*du; });
  return [Math.max(0,I-Math.sqrt(a)),Math.min(1,I+Math.sqrt(b))];
}
function lcmp(a,b){ const x=a.toLowerCase(),y=b.toLowerCase(); return x<y?-1:x>y?1:(a<b?-1:a>b?1:0); }
function computeIntegral(MD,keys,w,collapse,match){
  // match (optional): predicate on a model label - the name search. It only decides which rows are
  // SHOWN (r.shown); scores and positions are computed over all of `keys`, so searching for a model
  // shows the place it holds in the table, not "1" because it is the only row left.
  const sum=w.c+w.t+w.r;
  const K=sum>0?{c:w.c/sum,t:w.t/sum,r:w.r/sum}:{c:1/3,t:1/3,r:1/3};
  // A suite with zero weight is not needed: a coding-only model is ranked once text and reasoning are zeroed.
  const need=['c','t','r'].filter(s=>K[s]>0);
  let rows=keys.map(k=>{
    // A row registered as unranked (m.nr) is never ranked, whatever the weights: it is listed with
    // the rows without a place, and no tie group counts it.
    const m=MD[k], ranked=!m.nr&&need.every(s=>!!m[s]);
    const r={k:k,label:m.label||k,vram:m.vram,fam:m.fam||null,base:!!m.fbase,ranked:ranked,nr:!!m.nr,I:null,lo:null,hi:null,pos1:0,pos2:0,hidden:0};
    if(ranked){
      // A model that did not run a needed suite gets NO score (it is listed unranked), not F = 0.
      // A suite with weight 0 is not in `need`: it enters neither I nor its interval.
      let I=0; const parts=[]; need.forEach(s=>{ I+=K[s]*m[s][0]/m[s][1]; parts.push([K[s],m[s][0],m[s][1]]); });
      // rounded so that mathematically equal scores compare equal whatever order they were summed in
      r.I=Math.round(I*1e9)/1e9;
      // the interval is laid out from the SAME rounded I, so lo <= I <= hi holds exactly
      const ci=integralCI(r.I,parts); r.lo=ci[0]; r.hi=ci[1];
    }
    return r;
  });
  // Best first; a tie is ordered by label - never by tok/s or VRAM, which say nothing about quality.
  const order=(a,b)=>(a.ranked!==b.ranked)?(a.ranked?-1:1):(a.ranked&&a.I!==b.I)?(b.I-a.I):lcmp(a.label,b.label);
  rows.sort(order);
  // the family's rows, best first, and which of them stands for it: its best row; among equally scored rows the base model
  const pick=(c,r)=>!c||(r.ranked&&c.ranked&&r.I===c.I&&r.base&&!c.base);
  const rep={},names={},byFam={};
  if(collapse){
    // One row per family.
    rows.forEach(r=>{ if(!r.fam) return; (byFam[r.fam]=byFam[r.fam]||[]).push(r); (names[r.fam]=names[r.fam]||[]).push(r.label);
      if(pick(rep[r.fam],r)) rep[r.fam]=r; });
    rows=rows.filter(r=>!r.fam||rep[r.fam]===r);
    rows.forEach(r=>{ if(r.fam){ r.hidden=byFam[r.fam].length-1; r.members=names[r.fam].filter(n=>n!==r.label); } });
  }
  // Positions are TIE GROUPS: five models with the same I are all "54–58".
  const R=rows.filter(r=>r.ranked);
  for(let i=0;i<R.length;){ let j=i; while(j+1<R.length&&R[j+1].I===R[i].I) j++;
    for(let x=i;x<=j;x++){ R[x].pos1=i+1; R[x].pos2=j+1; } i=j+1; }
  // The search hides rows; it moves no other row. A collapsed family whose row (its best) the search does not match,
  // while another of its rows does, is represented by its best row that the search matches - as in the matrices
  // (famReps): that row stands where it would stand as the family's only row (the place of every other row stays as
  // it is), and r.own says so when that place is not the best row's (the mark «своё место»). External audit 5.4,
  // 2026-12-11: the table kept showing the family's best row, which the search did not match.
  if(collapse&&match){
    let moved=false;
    rows.slice().forEach(b=>{
      if(!b.fam||match(b.label)) return;
      let a=null; byFam[b.fam].forEach(x=>{ if(x!==b&&match(x.label)&&pick(a,x)) a=x; });
      if(!a) return;
      a.hidden=b.hidden; a.members=names[b.fam].filter(n=>n!==a.label);
      if(a.ranked){ let gt=0,eq=0; R.forEach(x=>{ if(x===b) return; if(x.I>a.I) gt++; else if(x.I===a.I) eq++; });
        a.pos1=gt+1; a.pos2=gt+1+eq; }
      a.own=a.ranked&&(a.pos1!==b.pos1||a.pos2!==b.pos2);
      rows=rows.filter(x=>x!==b); rows.push(a); moved=true;
    });
    if(moved) rows.sort(order);
  }
  // A collapsed family stays visible when any of its hidden members matches: the row stands for all of them.
  rows.forEach(r=>{ r.shown=!match||match(r.label)||(r.members||[]).some(match); });
  return {K:K,need:need,rows:rows};
}
// Family collapse in ONE matrix: which row stands for each family. PURE (no DOM) for the same reason.
// rows are best-first: [{f:family id or '', okV:fits the GPU budget, okQ:matches the search,
//                        pos:position text, base:is the family's base model}]
// all: the rows that do not fit are shown too (the toolbar's "Показать и не помещающиеся")
// The representative is the family's first row that matches the search and fits the budget (failing
// that, its first matching row). With all, the budget does not count: a row that does not fit is shown
// as well, so the family's first matching row - its best - stands for it, at the family's place. Among
// rows of the SAME position group the family's base model is preferred: a tie is ordered alphabetically,
// and "Qwen3.8-27B" should not be hidden behind a derivative that merely sorts earlier.
// -> {rep:{family:row index}, cnt:{family:matching rows}}
function famReps(rows,all){
  const rep={},cnt={},ok=s=>!!all||s.okV;
  rows.forEach((s,i)=>{
    if(!s.f||!s.okQ) return;
    cnt[s.f]=(cnt[s.f]||0)+1;
    const c=rep[s.f]===undefined?null:rows[rep[s.f]];
    if(!c||(ok(s)&&!ok(c))||(ok(s)===ok(c)&&s.pos===c.pos&&s.pos!=='—'&&s.base&&!c.base)) rep[s.f]=i;
  });
  return {rep:rep,cnt:cnt};
}
// Is the row that stands for a family in a matrix a weaker one (marked «своё место»)? PURE (no DOM).
//   s  the row shown, best  the family's best row; each {pos: place text as printed among all rows}
// Only a row WITH a place can stand at a place of its own: a row without one ('—', a suite run in part, or unranked)
// carries no such mark (external audit 5.4, 2026-12-11: the old test did not look at '—').
function famWeaker(s,best){ return !!s&&!!best&&best!==s&&best.pos!==s.pos&&s.pos!=='—'; }
// Places in ONE matrix when families are collapsed. PURE (no DOM).
//   sc  {model key: pass fraction of the suite}, only models that ran the whole suite
//   fam {model key: family id}, only models that belong to a family
// Every family counts ONCE, by its best row; a row outside any family is placed among the other
// such rows and one row per family. A row OF a family is placed as the row standing for its family:
// among the rows outside families and one (best) row of every OTHER family - so the family's best
// row, and any member tied with it, gets the place the family holds, and a weaker member the place
// it would hold if it were the one row shown. Ties are groups, as everywhere: -> {key: [first, last]}.
// Neither the name search nor the GPU slider takes part (as in the matrices without the switch).
// With fam = {} this is the plain tie-group ranking the server prints (master_table.rank_groups).
function collapsedPos(sc,fam){
  const r9=x=>Math.round(x*1e9)/1e9,keys=Object.keys(sc),best={},solo=[],out={};
  keys.forEach(k=>{ const v=r9(sc[k]),f=fam[k]; if(!f) solo.push(v); else if(best[f]===undefined||v>best[f]) best[f]=v; });
  const fams=Object.keys(best);
  keys.forEach(k=>{
    const v=r9(sc[k]),f=fam[k]; let gt=0,eq=0;
    solo.forEach(x=>{ if(x>v) gt++; else if(x===v) eq++; });
    fams.forEach(g=>{ if(g===f) return; if(best[g]>v) gt++; else if(best[g]===v) eq++; });
    if(!f) eq--;                                   // the row itself is one of solo
    out[k]=[gt+1,gt+1+eq];
  });
  return out;
}
function fmtPos(p){ return p[0]===p[1]?String(p[0]):(p[0]+'–'+p[1]); }
// The line for the family switch (visually hidden, read by screen readers). PURE (no DOM).
//   collapse  the switch is on
//   allFit    every model fits the GPU-memory setting (the slider is at a value nobody exceeds)
// collapsedPos() places a family by its best row whatever the slider says, while the integral table
// counts places among the rows that fit. So with the slider lowered the two can print different
// places for one row: a family whose best row does not fit still stands at that row's place in the
// matrices. That is by design (2.4, 2.10 of the methodology).
function famNote(collapse,allFit,lang){
  if(!collapse) return '';
  if(lang==='en') return 'families collapsed: places in every table count each family once'+(allFit?'':'. In the matrices the other rows count a family at its best row even when that row does not fit the chosen memory, and a weaker row that then stands for the family is marked "own place": it stands as if it were the family\'s only row; the overall table counts places only among rows that fit, so places there and in the matrices may differ now');
  const base='семейства свёрнуты: места во всех таблицах считают каждое семейство один раз';
  return allFit?base:base+'. В матрицах остальные строки считают семейство по его лучшей строке, даже если она не помещается в выбранную память, а более слабая строка, которая тогда стоит за семейство, помечена «своё место»: она стоит так, будто в семействе она одна; интегральная таблица считает места только среди помещающихся строк, поэтому места в ней и в матрицах сейчас могут различаться';
}
// The label of the button next to the family switch. PURE (no DOM).
//   collapse  the switch is on (the page's default)      all     rows of the page (models)
//   hidden    rows a collapsed table hides: every member of a registered family but one
// It always says what a click will do: show every row, or collapse again. "Family rows", not "derivatives": a family
// can hold its upstream model twice (run on two engines), and that row is no derivative.
function famButton(collapse,all,hidden,lang){
  if(lang==='en') return collapse?('Show all rows ('+all+'), including folded family rows ('+hidden+')'):('Collapse families: hide family rows ('+hidden+')');
  return collapse?('Показать все строки ('+all+'), включая свёрнутые строки семейств ('+hidden+')')
                 :('Свернуть семейства: скрыть строки семейств ('+hidden+')');
}
// The groups of ONE matrix as drawn. PURE (no DOM).
//   rows  the visible rows in order: [{p: place text, s: score text, w: a family's weaker representative}]
// A group is a run of rows with one score (rows without a place, '—', form groups of their own). Its place is the
// place of its first row that is not a weaker representative: such a row (see the family mark) can stand at a place
// one off its neighbours', and it stays inside their group instead of splitting it. -> [{i, j, p}] (first, last, place)
function mxRuns(rows){
  const out=[],key=r=>(r.p==='—'?'—':'')+r.s;
  for(let i=0;i<rows.length;){ const k=key(rows[i]); let j=i;
    while(j+1<rows.length&&key(rows[j+1])===k) j++;
    let lead=rows[i]; for(let x=i;x<=j;x++){ if(!rows[x].w){ lead=rows[x]; break; } }
    out.push({i:i,j:j,p:lead.p}); i=j+1; }
  return out;
}
// ---- the words of the script in both languages (page_strings.py), and the helpers that use them. PURE.
const STR=__STR__;
function tr(l,k){ const d=STR[l]||STR.ru; return (k in d)?d[k]:STR.ru[k]; }
function fmt(s,o){ return String(s).replace(/\{(\w+)\}/g,(m,k)=>(k in o)?String(o[k]):m); }
function ruN(n,one,few,many){ const a=n%10,b=n%100; return (a===1&&b!==11)?one:(a>=2&&a<=4&&(b<12||b>14))?few:many; }
function enN(n,one,many){ return n===1?one:many; }
function plural(l,k,n){ const f=tr(l,k).split('|'); return l==='en'?enN(n,f[0],f[1]):ruN(n,f[0],f[1],f[2]); }
function fmtn(x){ return Number.isInteger(x)?String(x):x.toFixed(2).replace(/0+$/,'').replace(/\.$/,''); }
function escH(s){ return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }
function fitLine(fit,total,lang){ const l=lang||'ru'; return fmt(tr(l,'fit_line'),{fit:fit,total:total,total_w:plural(l,'n_model_gen',total),fit_w:plural(l,'n_fits',fit)}); }
// The search counter. PURE (no DOM).
//   n    models the tables show that match the search
//   mem  models that match but no table shows, because they do not fit the memory (and "show those that do not fit" is off)
//   fam  models that match but no table shows, because they are folded into a family
// "найдено: 2 (ещё 50 скрыты фильтром памяти)" / "found: 2 (50 more hidden by the memory filter)"
function foundLine(n,mem,fam,lang){ const l=lang||'ru',parts=[];
  if(mem) parts.push(fmt(tr(l,'found_mem'),{k:mem,k_w:plural(l,'n_hid',mem)}));
  if(fam) parts.push(fmt(tr(l,'found_fam'),{k:fam}));
  return fmt(tr(l,'found'),{n:n})+(parts.length?fmt(tr(l,'found_more'),{parts:parts.join(', ')}):''); }
// The answer: the tie groups whose first place is 10 or better among the models that fit `gb`,
// ranked by the overall score at equal weights (mode 'I') or by one suite ('c', 't', 'r').
// Families are always collapsed here; mem = the family's other rows that fit and are ranked, in the
// order of the uncollapsed ranking. K = rows outside the top group whose interval reaches the top's.
function answerModel(MD,gb,mode){
  const all=Object.keys(MD),keys=all.filter(k=>MD[k].vram<=gb);
  const w={c:(mode==='I'||mode==='c')?1:0,t:(mode==='I'||mode==='t')?1:0,r:(mode==='I'||mode==='r')?1:0};
  const res=computeIntegral(MD,keys,w,true,null),flat=computeIntegral(MD,keys,w,false,null);
  const groups=[];
  res.rows.forEach(r=>{ if(!r.ranked) return; const g=groups[groups.length-1];
    if(g&&g.p1===r.pos1) g.rows.push(r); else groups.push({p1:r.pos1,p2:r.pos2,rows:[r]}); });
  groups.forEach(g=>g.rows.forEach(r=>{ r.mem=flat.rows.filter(x=>!!r.fam&&x.fam===r.fam&&x.k!==r.k&&x.ranked); }));
  const top=groups.length?groups[0]:null; let K=0;
  if(top){ const lo=Math.min.apply(null,top.rows.map(r=>r.lo)); groups.slice(1).forEach(g=>g.rows.forEach(r=>{ if(r.hi>=lo) K++; })); }
  return {gb:gb,mode:mode,fit:keys.length,total:all.length,groups:groups.filter(g=>g.p1<=10),top:top,K:K,nr:keys.filter(k=>!!MD[k].nr)};
}
// The sentence above the list (HTML; names escaped).
function leadText(A,MD,lang){
  const l=lang||'ru',T=k=>tr(l,k),gb=A.gb;
  if(!A.fit) return fmt(T('lead_none'),{gb:gb});
  const top=A.top,mo=A.mode.toLowerCase();
  if(!top) return fmt(T('lead_noranked'),{gb:gb,suite:T('suite_'+mo)});
  const sfx=T('sfx_'+mo),r0=top.rows[0],n=top.rows.length,m0=MD[r0.k];
  const s=A.mode==='I'?r0.I.toFixed(3):(fmtn(m0[A.mode][0])+'/'+m0[A.mode][1]);
  let h;
  if(n===1){ h=fmt(T('lead_one'),{sfx:sfx,gb:gb,name:escH(r0.label),s:s});
    if(r0.vram<=gb/2&&!m0.vs) h+=fmt(T('lead_needs'),{v:String(r0.vram)}); }
  else if(n<=5){ const nm=top.rows.map(r=>'<b>'+escH(r.label)+'</b>');
    h=fmt(T('lead_few'),{sfx:sfx,gb:gb,s:s,n:n,n_w:plural(l,'n_model',n),names:nm.slice(0,-1).join(', ')+T('and_w')+nm[nm.length-1]}); }
  else h=fmt(T('lead_many'),{sfx:sfx,gb:gb,s:s,n:n,n_w:plural(l,'n_model',n),sat:T('sat_'+mo)});
  if(A.K>0&&n<=5) h+=fmt(T('lead_tail'),{k:A.K,k_w:plural(l,'n_model_gen',A.K),k_v:plural(l,'n_overlap',A.K),whose:T(n===1?'whose_one':'whose_many')});
  return h;
}
// the interval on the shared 0.6 .. 1 axis of the list
function xPct(v){ return Math.max(0,Math.min(100,Math.round((v-0.6)*250))); }
// a score or a bound below the axis' 0.6 is drawn at its edge and marked: the whisker with '‹', the dot hollow (clip)
function whisker(r){ const a=xPct(r.lo),b=xPct(r.hi),c=xPct(r.I);
  return '<span class="wk'+(r.lo<0.6?' clip':'')+'" style="left:'+a+'%;width:'+(b-a)+'%"></span><span class="dt'+(r.I<0.6?' clip':'')+'" style="left:'+c+'%"></span>'; }
const AXIS='<span class="ax" aria-hidden="true"><i style="left:0%">0.6</i><i style="left:50%">0.8</i><i style="left:100%">1</i></span>';
// The list (HTML). Rows carry data-k, never data-m; the place cell is c-pos, never pos.
function answerHTML(A,MD,lang){
  const l=lang||'ru',T=k=>tr(l,k);
  if(!A.groups.length) return '';
  const mo=A.mode,on=s=>mo===s?' on':'';
  let h='<div class="axm" aria-hidden="true">'+AXIS+'</div>'+
    '<table class="ans"><caption class="sr">'+escH(fmt(T('a_caption'),{gb:A.gb,sfx:T('sfx_'+mo.toLowerCase())}))+'</caption><thead><tr>'+
    '<th scope="col" class="c-pos">'+T('a_pos')+'</th><th scope="col" class="c-name">'+T('a_model')+'</th>'+
    '<th scope="col" class="c-gb">'+T('gb')+'</th><th scope="col" class="c-i">'+T('a_score')+'</th>'+
    '<th scope="col" class="c-ci"><span class="sr">'+T('a_ci')+'</span>'+AXIS+'</th>'+
    '<th scope="col" class="c-s'+on('c')+'">'+T('rank_c')+'</th><th scope="col" class="c-s'+on('t')+'">'+T('rank_t')+'</th>'+
    '<th scope="col" class="c-s'+on('r')+'">'+T('rank_r')+'</th></tr></thead>';
  A.groups.forEach((g,gi)=>{
    // a long tie group shows its first 5 rows and a line that opens the rest; from 7 rows on, so that the line never
    // takes the place of the one row it would hide
    const tie=g.rows.length>1,big=g.rows.length>6,pl=g.p1===g.p2?String(g.p1):(g.p1+'–'+g.p2);
    h+='<tbody class="g'+(tie?' tie':'')+'">';
    g.rows.forEach((r,i)=>{
      const m=MD[r.k],n=r.mem.length;
      const fam=n?('<button type="button" class="fam" aria-expanded="false" data-fam="'+gi+'-'+i+'" aria-label="'+escH(fmt(T('fam_aria'),{label:r.label,n:n}))+'">+'+n+' '+plural(l,'n_deriv',n)+'</button>'):'';
      const sc=s=>'<td class="c-s'+on(s)+'" data-l="'+T('s_'+s)+'">'+(m[s]?(fmtn(m[s][0])+'/'+m[s][1]):'—')+'</td>';
      const pos=i===0?('<span class="pl">'+pl+'</span>'+(tie?'<span class="tl">'+T('tied')+'</span>':'')):('<span class="sr">'+pl+'</span>');
      h+='\n<tr class="r'+(big&&i>=5?' tx':'')+'" data-k="'+escH(r.k)+'"><td class="c-pos">'+pos+'</td>'+
        '<th scope="row" class="c-name"><span class="nm" translate="no">'+escH(r.label)+'</span>'+fam+'</th>'+
        '<td class="c-gb'+(m.vs?' est':'')+'" data-l="'+T('gb')+'">'+r.vram+'</td>'+
        '<td class="c-i">'+r.I.toFixed(3)+'</td>'+
        '<td class="c-ci"><span class="trk" role="img" aria-label="'+r.lo.toFixed(3)+'–'+r.hi.toFixed(3)+'" title="'+r.lo.toFixed(3)+'–'+r.hi.toFixed(3)+'">'+whisker(r)+'</span></td>'+
        sc('c')+sc('t')+sc('r')+'</tr>';
      if(n) h+='\n<tr class="mem" hidden><td></td><td colspan="7"><ul>'+r.mem.map(x=>'<li><span translate="no">'+escH(x.label)+'</span> <b>'+x.I.toFixed(3)+'</b> <span class="gbm'+(MD[x.k].vs?' est':'')+'">'+x.vram+'\u00a0'+T('gb')+'</span></li>').join('')+'</ul></td></tr>';
    });
    if(big){ const n=g.rows.length-5;
      h+='\n<tr class="more"><td></td><td colspan="7"><button type="button" class="lnk" data-more="'+gi+'" data-n="'+n+'" aria-expanded="false">'+fmt(T('more'),{n:n})+'</button></td></tr>'; }
    h+='</tbody>';
  });
  return h+'</table>';
}
// "Вне зачёта": the rows that fit and have no place, with their suites and a "?" that says why.
function nrLine(A,MD,lang,nrEn){
  const l=lang||'ru';
  return A.nr.map(k=>{ const m=MD[k];
    const su=['c','t','r'].filter(s=>m[s]).map(s=>tr(l,'suite_'+s)+' '+fmtn(m[s][0])+'/'+m[s][1]).join(', ');
    const tip=(l==='en'&&nrEn&&(k in nrEn))?nrEn[k]:m.nr[1];
    return fmt(tr(l,'nr_line'),{label:escH(m.label||k),suites:su})+' <button type="button" class="info" data-tip="'+escH(tip)+'" aria-label="'+tr(l,'why')+'">?</button>';
  }).join('<br>');
}
const WC=document.getElementById('wc'),WT=document.getElementById('wt'),WR=document.getElementById('wr');
// -> the keys of the rows it shows whose own name the search matches (for the search counter; [] without a search)
function buildIntegral(b,re){
  const body=document.getElementById('ibody'); if(!body) return [];
  // eligible = fits the VRAM budget. Positions are counted among the eligible rows ("the best models
  // for this much GPU memory"). The name search does NOT take part: it only hides rows, so the place
  // shown next to a found model is the place it holds, exactly as in the three matrices.
  const keys=Object.keys(MD).filter(k=>MD[k].vram<=b);
  const res=computeIntegral(MD,keys,{c:+WC.value,t:+WT.value,r:+WR.value},famEl.checked,re?(s=>re.test(s)):null);
  const shown=res.rows.filter(r=>r.shown);
  const kc=res.K.c,kt=res.K.t,kr=res.K.r;
  // display-only rounding: 0.33+0.33+0.33 would read as 0.99, so the rounding residual goes to the
  // largest weight. The arithmetic above always uses the exact normalized values.
  const disp=[kc,kt,kr].map(v=>Math.round(v*100)/100);
  const resid=Math.round((1-(disp[0]+disp[1]+disp[2]))*100)/100;
  if(resid){ const bi=[kc,kt,kr].indexOf(Math.max(kc,kt,kr)); disp[bi]=Math.round((disp[bi]+resid)*100)/100; }
  document.getElementById('kc').textContent=disp[0].toFixed(2);
  document.getElementById('kt').textContent=disp[1].toFixed(2);
  document.getElementById('kr').textContent=disp[2].toFixed(2);
  document.getElementById('wcv').textContent=WC.value;
  document.getElementById('wtv').textContent=WT.value;
  document.getElementById('wrv').textContent=WR.value;
  const T=k=>tr(uiLang,k);
  const sc=(m,s)=>m[s]?('<td class="num mval'+(res.K[s]>0?'':' off')+'">'+fmtn(m[s][0])+'/'+m[s][1]+'</td>')
                      :'<td class="num miss" title="'+T('miss_title')+'">—</td>';
  let prev=null;
  body.innerHTML = shown.length ? shown.map((r,i)=>{
    const m=MD[r.k];
    const dv=m.dv?('<span class="dv" title="'+escH(uiTipEn(m.dv[1]))+'">'+escH(uiDvTag(m.dv[0]))+'</span>'):'';
    const pos=r.ranked?(r.pos1===r.pos2?String(r.pos1):(r.pos1+'–'+r.pos2)):'—';
    // a family's row that a search put in place of its best row stands at its own place and says so, as in the matrices
    const fam=r.hidden?('<span class="fb'+(r.own?' fw':'')+'" role="button" tabindex="0" title="'+escH(fmt(T(r.own?'fam_title_w':'fam_title'),{f:FAMN[r.fam]||r.fam,n:r.hidden,rows:plural(uiLang,'n_famrow',r.hidden)})+(r.own?T('fam_weaker'):''))+'">+'+r.hidden+(r.own?T('fam_own'):'')+'</span>'):'';
    const wtf=m.w?(fmtn(m.w[0])+'/'+m.w[2]+(m.w[1]<m.w[2]?' ('+m.w[1]+')':'')):'·';
    // a row registered as unranked: the same badge as in the matrices, with its conditions in the tooltip
    const nrT=m.nr?((uiLang==='en'&&uiI18n.nr&&uiI18n.nr[r.k])||m.nr[1]):'';
    const nrb=m.nr?('<span class="nrb" role="button" tabindex="0" title="'+escH(nrT)+'">'+T('nr_badge')+'</span>'):'';
    const why=m.nr?escH(nrT):T('no_place');
    // as in the matrices, a tie group prints its place once, on its first row, and a rule sets it apart
    const tie=x=>!!x&&x.indexOf('–')>0, cl=[r.ranked?'':'unr', i&&pos!==prev&&(tie(pos)||tie(prev))?'gs':'', i&&pos===prev&&pos!=='—'?'prep':''].filter(Boolean).join(' ');
    prev=pos;
    return '<tr data-v="'+r.vram+'" data-m="'+escH(r.k)+'"'+(cl?' class="'+cl+'"':'')+'>'+
      '<td class="pos">'+pos+'</td>'+
      '<th scope="row" class="ml">'+escH(r.label)+nrb+fam+'</th>'+
      '<td class="num'+(m.vs?' est':'')+'">'+r.vram+'</td>'+
      sc(m,'c')+sc(m,'t')+sc(m,'r')+
      (r.ranked
        ? '<td class="ival">'+r.I.toFixed(3)+'<span class="ibar"><i style="width:'+Math.round(r.I*100)+'%"></i></span></td>'+
          // same unit and same rounding as I, so the printed I always lies inside the printed interval
          '<td class="ci">'+r.lo.toFixed(3)+'–'+r.hi.toFixed(3)+'</td>'
        : '<td class="ival miss" title="'+why+'">—</td><td class="ci">—</td>')+
      '<td class="wsc">'+wtf+'</td><td class="etk">'+(m.spd||'·')+dv+'</td></tr>';
  }).join('\n') : '<tr><td colspan="10" class="nores">'+(re&&Object.keys(MD).some(k=>MD[k].vram>b&&re.test(MD[k].label||k))
      ? fmt(T('nores_mem'),{gb:b}) : T('nores'))+'</td></tr>';
  // ranked + without a place + folded into families = every model that fits (the number on the button above)
  const nr=res.rows.filter(r=>r.ranked).length, nu=res.rows.length-nr, nf=res.rows.reduce((a,r)=>a+(r.hidden||0),0);
  document.getElementById('icount').textContent=fmt(T('i_ranked'),{n:nr})+(nu?fmt(T('i_unranked'),{n:nu}):'')+(nf?fmt(T('i_fam'),{n:nf}):'')+(re?fmt(T('i_shown'),{n:shown.length}):'');
  return re?shown.filter(r=>re.test(r.label)).map(r=>r.k):[];
}
// the weights move the overall table, and through it the search counter: the whole render() (external audit 5.4,
// 2026-12-11: the handler rebuilt the table only, and the counter above it could stay as it was)
[WC,WT,WR].forEach(w=>w.addEventListener('input',render));
qEl.addEventListener('input',render);
rexEl.addEventListener('change',render);
famEl.addEventListener('change',render);
// the button does what the checkbox does - one switch, two handles
if(famAll) famAll.addEventListener('click',()=>{ famEl.checked=!famEl.checked; render(); });
sl.addEventListener('input',()=>{ uiSet('bench-gb',sl.value); render(); });
// ---- the address keeps what differs from the defaults (gb, rank, lang, open), so a view can be shared
const uiFolds={i:'mx-i',c:'mx-c',t:'mx-t',r:'mx-r',key:'key'};
function uiFold(n){ return n==='meth'?document.querySelector('details.meth'):document.getElementById(uiFolds[n]); }
function uiOpenList(){ return ['i','c','t','r','key','meth'].filter(n=>{ const d=uiFold(n); return !!(d&&d.open); }); }
function uiSync(){
  try{
    if(typeof history==='undefined'||!history.replaceState||typeof location.search!=='string') return;
    const p=[],g=+sl.value,o=uiOpenList();
    if(g!==16) p.push('gb='+g);
    if(uiMode!=='I') p.push('rank='+uiMode);
    if(uiLang!=='ru') p.push('lang='+uiLang);
    if(o.length) p.push('open='+o.join(','));
    history.replaceState(null,'',location.pathname+(p.length?('?'+p.join('&')):'')+location.hash);
  }catch(e){}
}
// the folds: the toolbar of the tables shows while a table is open
function uiFades(){ document.querySelectorAll('.twwrap').forEach(w=>{ const tw=w.querySelector('.tw'),tb=tw&&tw.querySelector('table'); if(!tw) return;
  w.classList.toggle('fit',!tb||tb.offsetWidth<=w.clientWidth);
  const over=tw.scrollWidth>tw.clientWidth+2; w.classList.toggle('has-scroll',over); w.classList.toggle('sl',tw.scrollLeft>4);
  w.classList.toggle('fr',over&&tw.scrollLeft+tw.clientWidth<tw.scrollWidth-4); }); }
// the heights of the sticky header and of the toolbar, for the CSS: the height of a table's box, where a fold lands
const uiBar=document.getElementById('mxbar'),uiHead=document.querySelector('header.top'),uiWide=matchMedia('(min-width:900px)');
if(uiWide.addEventListener) uiWide.addEventListener('change',()=>render());
function uiBars(){ root.style.setProperty('--hh',(uiHead?uiHead.offsetHeight:56)+'px'); root.style.setProperty('--tbh',(uiBar?uiBar.offsetHeight:0)+'px'); uiThh(); }
// the height of each open table's head, for the CSS: a focused element of the table lands below the head; and the widths
// of its sticky columns: the name column sticks right after the place column (--posw), and what is focused in a table
// that scrolls sideways lands to the right of both (--stw). Set on the table's box; a closed table keeps its last values
function uiThh(){ document.querySelectorAll('.mx table').forEach(t=>{ const h=t.tHead?t.tHead.offsetHeight:0,tw=t.parentNode;
  if(!h||!tw||!tw.style||!tw.style.setProperty) return;
  tw.style.setProperty('--thh',h+'px');
  const p=t.tHead.querySelector('th.pos'),m=t.tHead.querySelector('th.ml'); if(!p||!m) return;
  const pw=p.getBoundingClientRect().width,mw=m.getBoundingClientRect().width;
  tw.style.setProperty('--posw',pw+'px'); tw.style.setProperty('--stw',(pw+mw)+'px'); }); }
// a table that scrolls sideways is a box on a wide screen, and its head sticks to the top of the box, not of the page: the
// Tab key can leave the box's top (and the head) under the header and the toolbar (the browser only makes sure that the
// focused element itself shows). After a keyboard focus in such a box the page moves the box's top below them
addEventListener('focusin',e=>{ const t=e.target,tw=t&&t.closest?t.closest('.mx .tw'):null;
  if(!tw||!uiWide.matches||tw.parentNode.classList.contains('fit')) return;
  try{ if(!t.matches(':focus-visible')) return; }catch(x){ return; }
  setTimeout(()=>{ const lim=(uiHead?uiHead.offsetHeight:56)+(uiBar?uiBar.offsetHeight:0),y=tw.getBoundingClientRect().top;
    if(y<lim&&document.activeElement===t) scrollBy(0,y-lim); },0); });
if(typeof ResizeObserver!=='undefined'){ const ro=new ResizeObserver(()=>uiBars()); if(uiBar) ro.observe(uiBar); if(uiHead) ro.observe(uiHead); }
else addEventListener('resize',uiBars);
function uiFoldSync(e){
  const any=['i','c','t','r'].some(n=>{ const d=uiFold(n); return !!(d&&d.open); });
  const f=document.getElementById('folds'),was=!!(f&&f.classList.contains('anyopen'));
  // the toolbar appears (or goes) above the folds: the fold that was clicked stays where it was on the screen,
  // and on a wide screen it is not left under the sticky toolbar
  const a=(e&&e.target&&e.target.getBoundingClientRect&&any!==was)?e.target:null,y=a?a.getBoundingClientRect().top:0;
  if(f) f.classList.toggle('anyopen',any);
  uiBars();
  if(a){ const t=a.getBoundingClientRect().top,lim=uiWide.matches?(uiHead?uiHead.offsetHeight:56)+(uiBar?uiBar.offsetHeight:0)+8:0;
    const want=(any&&y<lim)?lim:y; if(t!==want) scrollBy(0,t-want); }
  uiFades(); uiSync();
}
['i','c','t','r','key','meth'].forEach(n=>{ const d=uiFold(n); if(d&&d.addEventListener) d.addEventListener('toggle',uiFoldSync); });
document.querySelectorAll('.tw').forEach(tw=>tw.addEventListener('scroll',uiFades,{passive:true}));
addEventListener('resize',uiFades);
function uiOpenAndGo(d){ if(!d) return; d.open=true; uiFoldSync(); if(d.scrollIntoView) d.scrollIntoView({behavior:RM.matches?'auto':'smooth',block:'start'}); }
// ---- the toggletip: one for the page; the "?" buttons, and a tap on anything with a tooltip
const uiTip=document.getElementById('tip');
let uiTipFor=null,uiPtr='mouse';
let uiTipY=0;
function uiTipHide(){ if(uiTip) uiTip.hidden=true; if(uiTipFor){ uiTipFor.removeAttribute('aria-describedby'); uiTipFor=null; } }
function uiTipShow(el,text){
  if(!uiTip||!text) return;
  if(uiTipFor===el){ uiTipHide(); return; }
  // a number's thousands stay on one line in the tip ("20 375" from a title: a no-break space)
  uiTipHide(); uiTip.textContent=String(text).replace(/(\d) (?=\d{3}(?!\d))/g,'$1\u00a0'); uiTip.hidden=false;
  const r=el.getBoundingClientRect(),w=Math.min(320,innerWidth-16);
  uiTip.style.maxWidth=w+'px';
  const tw=uiTip.offsetWidth,th=uiTip.offsetHeight;
  uiTip.style.left=Math.max(8,Math.min(r.left,innerWidth-tw-8))+scrollX+'px';
  // below the target; above it when there is no room below and there is room above
  const up=r.bottom+6+th>innerHeight&&r.top-6-th>=0;
  uiTip.style.top=(up?r.top-6-th:r.bottom+6)+scrollY+'px';
  el.setAttribute('aria-describedby','tip'); uiTipFor=el; uiTipY=scrollY;
}
function uiXrText(s){ const nm={c:uiT('suite_c'),t:uiT('suite_t'),r:uiT('suite_r')};
  const parts=String(s||'').split(', ').map(x=>{ const m=/^([ctr]):(.+)$/.exec(x); return m?(nm[m[1]]+' '+m[2]):''; }).filter(Boolean);
  return parts.length?fmt(tr(uiLang,'xr_tip'),{list:parts.join(', ')}):''; }
// A tap (touch, pen) in a cell of a matrix is one target for everything in it: the tip lists the places in the other
// tables (a name cell) and every mark of the cell with what it means. The small marks have no tap boxes of their own:
// side by side (*N ↑N) and row above row their boxes overlapped, and a tap on *N opened the tip of ↑N. "" for a cell
// with nothing to say. The mouse and the keyboard still open each mark's own tip.
function uiCellTip(c){ const parts=[],xr=c.matches('th.ml')?c.querySelector('.xr'):null;
  if(xr&&xr.textContent){ const s=uiXrText(xr.textContent); if(s) parts.push(s); }
  c.querySelectorAll('[role=button][title]').forEach(m=>{ const k=m.textContent,s=m.getAttribute('title');
    if(k&&s) parts.push(s.indexOf(k)===0?s:(k+' — '+s)); });
  return parts.join('\n'); }
// A long tie group of a matrix opens by its fold line, which render() then removes: the focus would drop to the page
// (live check of 2026-12-11). It goes to the first row the group revealed - its name cell, focusable for that moment
// only - and a polite live region says what was opened, so the keyboard and a screen reader keep their place.
//   prev  the row above the fold line (the group's fifth row), taken before render()
function uiTieFocus(prev,n,p){
  let r=prev?prev.nextElementSibling:null;
  while(r&&(!r.dataset||r.dataset.v===undefined||r.classList.contains('hid')||r.classList.contains('hv')||r.classList.contains('tie-x'))) r=r.nextElementSibling;
  const c=r&&r.cells?r.cells[1]:null;
  if(c&&c.focus){ c.setAttribute('tabindex','-1'); c.addEventListener('blur',()=>c.removeAttribute('tabindex'),{once:true}); c.focus({preventScroll:true}); }
  const lv=document.getElementById('mxlive');
  if(lv&&n){ lv.textContent=''; setTimeout(()=>{ lv.textContent=fmt(tr(uiLang,'tieopen'),{n:n,place:p||''}); },60); }
}
const uiRes=document.getElementById('tab-results');
uiRes.addEventListener('pointerdown',e=>{ uiPtr=e.pointerType||'mouse'; },{passive:true});
uiRes.addEventListener('click',e=>{
  const t=e.target; if(!t||!t.closest) return;
  let x;
  if((x=t.closest('a.hl'))){ const id=(x.getAttribute('href')||'').slice(1); if(document.getElementById(id)){ e.preventDefault(); gotoDesc(id); } return; }
  if(uiPtr!=='mouse'&&!t.closest('a,button,input,label,summary')&&(x=t.closest('.mx tbody th.ml,.mx tbody td.sc'))){ const s=uiCellTip(x); if(s){ uiTipShow(x,s); return; } }
  if((x=t.closest('.mx [role=button][title]'))){ uiTipShow(x,x.getAttribute('title')); return; }
  if((x=t.closest('.presets button'))){ sl.value=x.dataset.gb; uiSet('bench-gb',sl.value); render(); return; }
  if((x=t.closest('.ranksw button'))){ uiMode=x.dataset.mode; render(); return; }
  if((x=t.closest('button.fam'))){ const row=x.closest('tr'),m=row&&row.nextElementSibling;
    if(m&&m.classList.contains('mem')){ m.hidden=!m.hidden; x.setAttribute('aria-expanded',m.hidden?'false':'true'); } return; }
  if((x=t.closest('[data-more]'))){ const tb=x.closest('tbody'); if(!tb) return; const o=tb.classList.toggle('open');
    x.setAttribute('aria-expanded',o?'true':'false'); x.textContent=o?tr(uiLang,'less'):fmt(tr(uiLang,'more'),{n:x.dataset.n}); return; }
  if((x=t.closest('[data-tie]'))){ const fr=x.closest('tr'),prev=fr?fr.previousElementSibling:null,n=x.dataset.n,p=x.dataset.p;
    uiTieOpen.add(x.dataset.tie); render(); uiTieFocus(prev,n,p); return; }
  if((x=t.closest('#mxall'))){ uiMxAll=!uiMxAll; render(); return; }
  if((x=t.closest('#mxgo'))){ const h=document.getElementById('pick-h'); if(h&&h.scrollIntoView) h.scrollIntoView({behavior:RM.matches?'auto':'smooth',block:'start'}); sl.focus({preventScroll:true}); return; }
  if((x=t.closest('#allfit'))){ uiOpenAndGo(uiFold('i')); return; }
  if((x=t.closest('[data-go="meth"]'))){ uiOpenAndGo(uiFold('meth')); return; }
  if((x=t.closest('.info'))){
    let s='';
    if(x.dataset.tip) s=x.dataset.tip;
    else if(x.dataset.tipKey) s=uiT(x.dataset.tipKey);
    else if(x.dataset.tipFrom){ const lab=document.querySelector('.'+x.dataset.tipFrom); s=(uiLang==='en'&&uiI18n.ui&&uiI18n.ui.fam_tip)?uiI18n.ui.fam_tip:(lab?lab.getAttribute('title'):''); }
    uiTipShow(x,s); return; }
  if(uiPtr!=='mouse'&&!t.closest('summary')&&!t.closest('a')&&!t.closest('button')&&!t.closest('input')&&!t.closest('label')){
    const ml=t.closest('th.ml'),xr=ml&&ml.querySelector('.xr');
    const ti=t.closest('[title]');
    if(ti&&ti!==ml){ uiTipShow(ti,ti.getAttribute('title')); return; }
    if(xr){ uiTipShow(ml,uiXrText(xr.textContent)); return; }
  }
  uiTipHide();
});
addEventListener('keydown',e=>{ if(e.key==='Escape'){ uiTipHide(); return; }
  const t=e.target; if((e.key==='Enter'||e.key===' ')&&t&&t.matches&&t.matches('.mx [role=button][title]')){ e.preventDefault(); uiTipShow(t,t.getAttribute('title')); } });
// the tip is placed in page coordinates and moves with its target; it closes once the page has really scrolled away
// (not on the few pixels of a layout adjustment or of a phone's address bar)
addEventListener('scroll',()=>{ if(uiTipFor&&Math.abs(scrollY-uiTipY)>48) uiTipHide(); },{passive:true});
addEventListener('click',e=>{ if(uiTipFor&&uiRes&&uiRes.contains&&!uiRes.contains(e.target)) uiTipHide(); });
// ---- the language switch: the Russian text is the page's own; the English comes from the i18n block
const uiTestRu=new Map();
// tooltips: the build put the English twin of every Russian title into the i18n block, packed (build_combined.py,
// tip_pack): tipx {uiH(title): English}; tips {uiH(title with its numbers as '#'): English with {0}, {1}... for
// those numbers}; a task's column head gets its test id and English summary (tests), after the English annulment
// line (annc) when the column is struck through. An element is taken over only when its title, as first seen, has
// a twin, so the titles the script writes stay its own. uiTwin() is tip_twin() of the build, which checks it.
const uiTipRu=new WeakMap(),uiNumRu=new WeakMap(),uiHas=(o,k)=>!!o&&Object.prototype.hasOwnProperty.call(o,k);
function uiH(s){ let h=0x811c9dc5; for(let i=0;i<s.length;i++) h=Math.imul(h^s.charCodeAt(i),0x01000193); return (h>>>0).toString(36); }
function uiTwin(ru,el){
  if(!ru||!/[Ѐ-ԯ]/.test(ru)) return null;
  const X=uiI18n.tipx,P=uiI18n.tips,h=uiH(ru),k=uiH(ru.replace(/[0-9]+/g,'#'));
  if(uiHas(X,h)) return X[h];
  if(uiHas(P,k)){ const n=ru.match(/[0-9]+/g)||[]; return P[k].replace(/\{(\d+)\}/g,(m,i)=>(+i<n.length)?n[+i]:m); }
  const a=(el&&el.matches&&el.matches('th>a.hl'))?el:null,m=a?/^#d-(\w+?)-(.+)$/.exec(a.getAttribute('href')||''):null;
  const te=m?((uiI18n.tests||{})[m[1]]||{})[m[2]]:null;
  if(!te||ru.indexOf(m[2]+' · ')<0) return null;
  const an=a.parentNode.classList.contains('annh'),ac=an&&uiHas(uiI18n.annc,m[2])?uiI18n.annc[m[2]]:null;
  if(an&&(ac===null||/[Ѐ-ԯ]/.test(ac))) return null;
  return (an?ac+' ':'')+m[2]+' · '+te.b;
}
function uiTipEn(ru){ if(uiLang!=='en') return ru; const en=uiTwin(ru,null); return en===null?ru:en; }
function uiDvTag(t){ if(uiLang!=='en') return t; const m=/^(\d+)(?:–(\d+))?к$/.exec(t); return m?(m[2]?m[1]+'–'+m[2]+' GPUs':m[1]+(m[1]==='1'?' GPU':' GPUs')):t; }
function uiTips(l){
  document.querySelectorAll('[title]').forEach(e=>{
    let p=uiTipRu.get(e);
    if(p===undefined){ const cur=e.getAttribute('title'),en=uiTwin(cur,e); if(en===null) return; p=[cur,en]; uiTipRu.set(e,p); }
    e.setAttribute('title',l==='en'?p[1]:p[0]);
  });
  document.querySelectorAll('.mx span.nrb').forEach(e=>{ e.textContent=uiT('nr_badge'); });
  document.querySelectorAll('.mx span.dv').forEach(e=>{ if(!e.dataset.ru) e.dataset.ru=e.textContent; e.textContent=uiDvTag(e.dataset.ru); });
  // tokens per task: the page prints "1 340" (a no-break space); in English the thousands take a comma
  document.querySelectorAll('.mx td.etk').forEach(e=>{ if(e.children.length) return; let t=uiNumRu.get(e);
    if(t===undefined){ t=e.textContent; if(!/\d[ \u00a0]\d/.test(t)) return; uiNumRu.set(e,t); }
    e.textContent=l==='en'?t.replace(/(\d)[ \u00a0](?=\d{3}(?!\d))/g,'$1,'):t; });
}
function applyLang(l,save){
  uiLang=l; root.setAttribute('lang',l); uiTipHide();
  const D=(l==='en'?uiI18n.ui:uiI18n.ru)||{};
  document.title=uiT('title');
  document.querySelectorAll('[data-i18n]').forEach(e=>{ const k=e.getAttribute('data-i18n'); if(k in D) e.textContent=D[k]; });
  document.querySelectorAll('[data-i18n-html]').forEach(e=>{ const k=e.getAttribute('data-i18n-html'); if(k in D) e.innerHTML=D[k]; });
  document.querySelectorAll('[data-i18n-ph]').forEach(e=>{ const k=e.getAttribute('data-i18n-ph'); if(k in D) e.setAttribute('placeholder',D[k]); });
  document.querySelectorAll('[data-i18n-label]').forEach(e=>{ const k=e.getAttribute('data-i18n-label'); if(k in D) e.setAttribute('aria-label',D[k]); });
  document.querySelectorAll('[data-i18n-title]').forEach(e=>{ const k=e.getAttribute('data-i18n-title'); if(k in D) e.setAttribute('title',D[k]); });
  document.querySelectorAll('section[data-suite-key]').forEach(s=>{ const h=s.querySelector('h3'); if(h) h.textContent=uiT('ts_'+s.getAttribute('data-suite-key')); });
  if('foot' in D) document.querySelectorAll('p.foot').forEach(p=>{ p.innerHTML=D.foot; });
  const TE=uiI18n.tests||{},AN=uiI18n.annc||{};
  document.querySelectorAll('article.test').forEach(a=>{
    const m=/^d-(\w+?)-(.+)$/.exec(a.id); if(!m) return;
    const t=a.querySelector('.ttl'),b=a.querySelector('p.brief:not(.annp)'),an=a.querySelector('p.annp b');
    if(!uiTestRu.has(a)) uiTestRu.set(a,[t?t.textContent:'',b?b.textContent:'',an?an.textContent:'']);
    const ru=uiTestRu.get(a),en=(TE[m[1]]||{})[m[2]];
    if(t) t.textContent=(l==='en'&&en)?en.t:ru[0];
    if(b) b.textContent=(l==='en'&&en)?en.b:ru[1];
    if(an) an.textContent=(l==='en'&&AN[m[2]])?AN[m[2]]:ru[2];
  });
  // the three labels of an opened test card are the page's own words; the texts under them stay Russian
  const LAB=['lab_task','lab_answer','lab_check'];
  document.querySelectorAll('.detail').forEach(d=>{ Array.prototype.forEach.call(d.querySelectorAll('.lab'),(e,i)=>{ if(i>2) return;
    e.textContent=uiT(LAB[i]); if(l==='en') e.setAttribute('lang','en'); else e.removeAttribute('lang'); }); });
  uiTips(l);
  document.querySelectorAll('#langsw button').forEach(x=>x.setAttribute('aria-pressed',x.getAttribute('data-lang')===l?'true':'false'));
  if(save) uiSet('bench-lang',l);   // only the reader's click is remembered, not a ?lang= in a shared link
  render();
}
document.getElementById('langsw').addEventListener('click',e=>{ const b=e.target&&e.target.closest?e.target.closest('button[data-lang]'):null; if(b&&b.dataset.lang!==uiLang) applyLang(b.dataset.lang,true); });
function gotoDesc(id){const el=document.getElementById(id);if(!el)return;showTab('tests');
  requestAnimationFrame(()=>{el.scrollIntoView({behavior:RM.matches?'auto':'smooth',block:'center'});
    if(!el.hasAttribute('tabindex'))el.setAttribute('tabindex','-1');el.focus({preventScroll:true});
    el.classList.remove('flash');void el.offsetWidth;el.classList.add('flash');});}
if(location.hash.length>1){const id=location.hash.slice(1);if(/^d-/.test(id)&&document.getElementById(id))setTimeout(()=>gotoDesc(id),60);}
// ---- start: the benchmark the address names, the address or the stored memory size, the folds named in the address,
// then the first render
(function(){ const h=(typeof location.hash==='string')?location.hash.slice(1):'';
  if(h==='b2609'||h==='b2612') showBTab(h,true);
  else if(/^d-/.test(h)||h==='answer'||uiParam('gb')!==null||uiParam('rank')!==null||uiParam('open')!==null) showBTab('b2609',true);
  else showBTab('b2612',true); })();
addEventListener('hashchange',()=>{ const h=(typeof location.hash==='string')?location.hash.slice(1):'';
  if(h==='b2609'||h==='b2612') showBTab(h,true); else if(/^d-/.test(h)&&document.getElementById(h)) gotoDesc(h); });
if(uiGbStart!==null) sl.value=uiGbStart;
document.querySelectorAll('.mx .unf,.mx .rsc,.mx .nrb').forEach(uiMark);
(function(){ const o=uiParam('open'); if(!o) return; o.split(',').forEach(n=>{ const d=uiFold(n.trim()); if(d) d.open=true; }); uiFoldSync(); })();
uiThemeSync();
render();
if(uiLang==='en') applyLang('en');
</script>
</body>
</html>"""

# ============================ the tab Benchmark 26.12 (Benchmark v2.0) ============================
# Every number here is a number of v2_table.json (v2_table() above); the build only orders and formats them.
# The cells of a row are separated by a line break: with the tags taken out, the privacy gate must not read three
# decimals glued together as an address. No class here is one that gen_okf.py or the matrix checks read
# (td.pos, span.scn, data-m, data-v, a bare h3): the three matrices of the tab Benchmark 26.09 stay their only source.
V2_S_RU = {"coding": "кодинг", "reasoning": "ризонинг", "text": "текст", "longctx_code": "длинный контекст", "agentic": "агентные"}
V2_S_EN = {"coding": "coding", "reasoning": "reasoning", "text": "text", "longctx_code": "long context", "agentic": "agentic"}



def _v2_dyn(key, ru, en):
    """A text of the tab that only this build knows, in both languages (the language switch reads FILLED)."""
    FILLED[key] = [ru, en]
    return key


def _v2_num(x):
    """A decimal of the table as the Russian text writes it (0,05) and as the English one does (0.05)."""
    s = ("%g" % x)
    return s.replace(".", ","), s


def v2_limit_marks(e, key):
    """(2026-12-20, the owner's decision of that day) the marks of a suite cell for the token budget: "⌛N" - N samples
    the budget cut, which are no error and count as failed until they are generated again with the budget raised; "×2"
    / "×4" / "×8" - samples generated again with the budget raised that are scored in the cut ones' place. "↻N" (2026-12-22, the
    owner's decision) - N samples that repeated the same text until the raised budget cut them too: the model's failure,
    not raised further. "×2" also marks (2027-01-01) samples that needed more than the suite's budget and had it, because the
    run gave every first draw the raised budget. Every number is one of v2_table.json (limit_cut, looped, raised, first_raised). "" when there is none. The marks follow the score in the cell: the page
    script sorts by parseFloat of its text, which reads the score and stops at the mark."""
    cut = e.get("limit_cut") or 0
    raised = sorted(((int(str(k).lstrip("x")), n) for k, n in (e.get("raised") or {}).items() if n), key=lambda kv: kv[0])
    out = []
    if cut:
        one = cut % 10 == 1 and cut % 100 != 11          # the Russian verb agrees with the noun ru_n chose
        ru = ("%s %s в лимит длины ответа — это не ошибка, а нехватка лимита. Пока %s как %s; %s перегоняют с лимитом в 2 "
              "раза больше, затем в 4" % (ru_n(cut, "попытка", "попытки", "попыток"), "упёрлась" if one else "упёрлись",
                                          "она засчитана" if one else "они засчитаны", "непройденная" if one else "непройденные",
                                          "её" if one else "их"))
        en = ("%d generation%s ran into the output limit — not an error, a limit that was too small. For now %s counted as "
              "failed; %s generated again with the limit raised 2 times, then 4"
              % (cut, "" if cut == 1 else "s", "it is" if cut == 1 else "they are", "it is" if cut == 1 else "they are"))
        k = _v2_dyn(key + "_c", ru, en)
        out.append('<sup class="v2lim" title="%s" data-i18n-title="%s">⌛%d</sup>' % (attr(ru), k, cut))
    loops = e.get("looped") or 0
    if loops:
        one = loops % 10 == 1 and loops % 100 != 11
        ru = ("%s %s: модель повторяла один и тот же текст и с увеличенным лимитом. Это провал модели, а не нехватка лимита; "
              "%s больше не перегоняют" % (ru_n(loops, "попытка", "попытки", "попыток"), "зациклилась" if one else "зациклились",
                                           "её" if one else "их"))
        en = ("%d generation%s looped: the model repeated the same text even with the limit raised. This is the model's failure, "
              "not a limit that was too small; %s not run again" % (loops, "" if loops == 1 else "s", "it is" if loops == 1 else "they are"))
        k = _v2_dyn(key + "_l", ru, en)
        out.append('<sup class="v2lim" title="%s" data-i18n-title="%s">↻%d</sup>' % (attr(ru), k, loops))
    for f, n in raised:
        one = n % 10 == 1 and n % 100 != 11
        ru = ("%s %s в лимит длины ответа и %s с лимитом в %d %s больше; засчитана новая генерация"
              % (ru_n(n, "попытка", "попытки", "попыток"), "упёрлась" if one else "упёрлись",
                 "перегнана" if one else "перегнаны", f, "раза" if f in (2, 4) else "раз"))
        en = ("%d generation%s ran into the output limit and %s generated again with the limit raised %d times; the new "
              "generation is scored" % (n, "" if n == 1 else "s", "was" if n == 1 else "were", f))
        k = _v2_dyn("%s_x%d" % (key, f), ru, en)
        out.append('<sup class="v2lim v2rz" title="%s" data-i18n-title="%s">×%d</sup>' % (attr(ru), k, f))
    for f, n in sorted((int(str(x).lstrip("x")), (h or {}).get("over") or 0) for x, h in (e.get("first_raised") or {}).items()):
        if not n:
            continue
        ru = ("%s %s больше токенов, чем обычный лимит длины ответа: у этой модели лимит сразу был в %d %s больше"
              % (ru_n(n, "попытке", "попыткам", "попыткам"), "понадобилось", f, "раза" if f in (2, 4) else "раз"))
        en = ("%d generation%s needed more tokens than the usual output limit: this model ran with a limit %d times as "
              "large from the start" % (n, "" if n == 1 else "s", f))
        k = _v2_dyn("%s_f%d" % (key, f), ru, en)
        out.append('<sup class="v2lim v2rz" title="%s" data-i18n-title="%s">×%d</sup>' % (attr(ru), k, f))
    return "".join(out)


def v2_effort_td(p, key):
    """(2026-12-30, the owner's decision of that day) the level of reasoning effort a model ran at (v2/pool.json): the
    default of its package. An arrow marks a model that offers a higher level; which one, its tooltip says."""
    if not p:
        return "<td>—</td>"
    if p["effort"] == "on":
        return '<td class="v2ef" data-i18n="v2_ef_on">%s</td>' % TX("v2_ef_on")
    up = ""
    if p.get("effort_top"):
        ru, en = (fmt(x, top=p["effort_top"]) for x in FILLED["v2_ef_up"])
        k = _v2_dyn(key, ru, en)
        up = '<sup class="v2lim" title="%s" data-i18n-title="%s">↑</sup>' % (attr(ru), k)
    return '<td class="v2ef">%s%s</td>' % (esc(p["effort"]), up)


def v2_suite_td(x, marks=""):
    """(2026-12-14) a suite's score with a thin bar under it: its length is the score in hundredths (an integer, so that
    the attribute holds nothing the privacy gate could read as an address). The text of the cell starts with the
    number: the page script sorts by it. (2026-12-20) the marks of the token budget follow it (v2_limit_marks)."""
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return '<td class="v2s" style="--p:%d">%s%s</td>' % (max(0, min(100, int(round(x * 100)))), _v2f(x), marks)
    return '<td>%s%s</td>' % (_v2f(x), marks)


def v2_panel_html():
    head = ('<div class="wrap v2">\n<h2 class="v2h">%s <span class="v2sub" data-i18n="v2_sub">%s</span></h2>\n'
            % (esc(V2_TAB), TX("v2_sub")))
    # (2026-12-14) the picker by GPU memory lives on Benchmark 26.09: a line near the top points to it
    go = '<p class="v2go" data-i18n-html="v2_oldtab">%s</p>' % HX("v2_oldtab")
    if V2T is None:
        return head + '<p class="v2run" data-i18n="v2_none">%s</p>\n%s\n</div>' % (TX("v2_none"), go)
    t = V2T
    k1 = t["rules"]["stage_one_k"]
    w = t["weights"]
    import time as _time
    built = _time.strftime("%Y-%m-%d", _time.localtime(os.path.getmtime(V2_TABLE_FILE)))
    lead = _v2_dyn("v2_lead_f", fmt(FILLED["v2_lead"][0], k=k1), fmt(FILLED["v2_lead"][1], k=k1))
    if V2_DONE >= len(V2_POOL):
        done = FILLED["v2_run_done" if v2_needs_k(t) else "v2_run_done2"]   # (2026-12-25) stage two is over when nobody needs k = 5
        run = _v2_dyn("v2_run_f", fmt(done[0], total=len(V2_POOL), date=ru_date(built)),
                      fmt(done[1], total=len(V2_POOL), date=en_date(built)))
    else:
        run = _v2_dyn("v2_run_f", fmt(FILLED["v2_run"][0], n=V2_DONE, total=len(V2_POOL), date=ru_date(built)),
                      fmt(FILLED["v2_run"][1], n=V2_DONE, total=len(V2_POOL), date=en_date(built)))
    # (2026-12-13) the formula of I in full, as a line of its own
    f_ru = "I = " + " + ".join("%s × %s" % (_v2_num(w[s])[0], V2_S_RU[s]) for s in V2_SUITES)
    f_en = "I = " + " + ".join("%s × %s" % (_v2_num(w[s])[1], V2_S_EN[s]) for s in V2_SUITES)
    form = _v2_dyn("v2_form_f", f_ru, f_en)
    # (2026-12-14) the order: the state of the run, one sentence, the formula, the pointer to the picker, the table
    out = [head, '<p class="v2run" role="status" data-i18n-html="%s">%s</p>' % (run, FILLED[run][0]),
           '<p class="v2lead" data-i18n-html="%s">%s</p>' % (lead, FILLED[lead][0]),
           '<p class="v2form" data-i18n="%s">%s</p>' % (form, esc(f_ru)), go]
    names = {p["tag"]: p["name"] for p in V2_POOL}
    plan = {p["tag"]: p for p in V2_POOL}

    # (2026-12-13) a column with col= can order the table: its label is a button (the page script sorts the rows;
    # the place column gives back the order by I, which is the order the table is built in)
    def th(key, tip, cls="", col=None):
        lab = '<span data-i18n="%s">%s</span>' % (key, TX(key))
        sort = ""
        if col is not None and V2_RANKED:
            lab = '<button type="button" class="v2sb" data-v2c="%d">%s<span class="v2ar" aria-hidden="true">%s</span></button>' % (
                col, lab, "▲" if col == 0 else "")
            sort = ' aria-sort="%s"' % ("ascending" if col == 0 else "none")
        return '<th scope="col"%s%s title="%s" data-i18n-title="%s">%s</th>' % (
            (' class="%s"' % cls) if cls else "", sort, TX(tip), tip, lab)
    heads = [th("th_pos", "v2_tip_pos", "v2p", 0), '<th scope="col" class="v2m" data-i18n="th_model">%s</th>' % TX("th_model"),
             th("v2_th_i", "v2_tip_i", "v2i", 2), th("v2_th_ci", "v2_tip_ci"), th("v2_th_lg", "v2_tip_lg")] \
        + [th("v2_s_" + s, "v2_tip_s", "", 5 + j) for j, s in enumerate(V2_SUITES)] + [th("v2_th_k", "v2_tip_k"), th("v2_th_ef", "v2_tip_ef")]
    out.append('<div class="twwrap v2w"><div class="tw"><table class="v2t" id="v2t" aria-label="%s" data-i18n-label="v2_t_aria">'
               % TX("v2_t_aria"))
    out.append("<thead><tr>\n%s\n</tr></thead>\n<tbody>" % "\n".join(heads))
    for i, (pos, m) in enumerate(V2_RANKED):
        tag = m["model"]
        lo, hi = m["interval"]
        # the paired difference to the leader of the table (vs_top: a model outside league 1; vs_leader: a model of
        # league 1 that is not a leader - its league's leader is the table's)
        vs = m.get("vs_top") or (m.get("vs_leader") if isinstance((m.get("vs_leader") or {}).get("diff"), (int, float)) else None)
        lg_title = ""
        if vs and isinstance(vs.get("diff"), (int, float)):
            ru = "отрыв лидера таблицы %+.3f [%+.3f, %+.3f], p = %s" % (vs["diff"], vs["lo"], vs["hi"], "%.3g" % vs["p"])
            en = "the margin of the table's leader %+.3f [%+.3f, %+.3f], p = %s" % (vs["diff"], vs["lo"], vs["hi"], "%.3g" % vs["p"])
            k = _v2_dyn("v2lg_%d" % i, ru, en)
            lg_title = ' title="%s" data-i18n-title="%s"' % (attr(ru), k)
        kk = str(m["k_min"]) if m.get("k_min") == m.get("k_max") else "%s–%s" % (m.get("k_min"), m.get("k_max"))
        cells = ['<td class="v2p">%s</td>' % esc(pos),
                 '<th scope="row" class="v2m" title="%s">%s</th>' % (attr(tag), esc(names.get(tag, tag))),
                 '<td class="v2i"><b>%s</b></td>' % _v2f(m["I"]),
                 '<td class="v2c">%s–%s</td>' % (_v2f(lo), _v2f(hi)),
                 '<td class="v2l"%s>%d</td>' % (lg_title, m["league"])] \
            + [v2_suite_td(m["suites"][s]["mean"], v2_limit_marks(m["suites"][s], "v2lim_%d_%s" % (i, s))) for s in V2_SUITES] \
            + ['<td>%s</td>' % esc(kk), v2_effort_td(plan.get(tag), "v2ef_%d" % i)]
        out.append('<tr data-v2lg="%d" data-v2o="%d">\n%s\n</tr>' % (m["league"], i, "\n".join(cells)))
    if not V2_RANKED:
        out.append('<tr><td class="v2p">—</td>\n<td class="v2m" colspan="%d" data-i18n="v2_noranked">%s</td></tr>'
                   % (6 + len(V2_SUITES), TX("v2_noranked")))
    out.append("</tbody></table></div></div>")
    # (2026-12-14) under the table: what the shading, the interval and k mean, then how to order the table
    if V2_RANKED:
        out.append('<p class="v2legend"><span class="v2sw" aria-hidden="true"></span><span data-i18n-html="v2_legend">%s</span></p>'
                   % HX("v2_legend"))
        if any((m["suites"][s].get("limit_cut") or m["suites"][s].get("looped") or (m["suites"][s].get("raised") or {}) or m["suites"][s].get("first_raised")) for _p, m in V2_RANKED for s in V2_SUITES):
            out.append('<p class="v2legend v2limleg" data-i18n-html="v2_lim_legend">%s</p>' % HX("v2_lim_legend"))
        tops = {}                                        # (2026-12-30) the higher level -> the ranked models that offer it
        for _p, m in V2_RANKED:
            if plan.get(m["model"], {}).get("effort_top"):
                tops.setdefault(plan[m["model"]]["effort_top"], []).append(names[m["model"]])
        ls = "; ".join("%s — %s" % (", ".join(esc(n) for n in v), esc(top)) for top, v in sorted(tops.items()))
        up = [fmt(x, list=ls) if ls else "" for x in FILLED["v2_ef_legend_up"]]
        k = _v2_dyn("v2_ef_legend_f", fmt(FILLED["v2_ef_legend"][0], up=up[0]), fmt(FILLED["v2_ef_legend"][1], up=up[1]))
        out.append('<p class="v2legend" data-i18n-html="%s">%s</p>' % (k, FILLED[k][0]))
        out.append('<p class="v2hint" data-i18n="v2_sort_hint">%s</p>' % TX("v2_sort_hint"))
    st2 = v2_needs_k(t)
    if st2:
        add = t["rules"]["stage_two_k"] - t["rules"]["stage_one_k"]
        nm = ", ".join(names.get(x, x) for x in st2)
        mg = _v2_num(t["rules"]["stage_two_margin"])
        k = _v2_dyn("v2_st2_f", fmt(FILLED["v2_st2"][0], add=add, names=esc(nm), margin=mg[0]),
                    fmt(FILLED["v2_st2"][1], add=add, names=esc(nm), margin=mg[1]))
        out.append('<p class="v2st2" data-i18n-html="%s">%s</p>' % (k, FILLED[k][0]))
    if V2_WAITING:
        # (2026-12-14) folded, with the count beside its title; open when no model has a place yet (then it is all there is)
        out.append('<details class="v2more"%s><summary><span data-i18n="v2_wait_h">%s</span><span class="v2cnt">(%d)</span></summary>\n<ul class="v2wait">'
                   % ("" if V2_RANKED else " open", TX("v2_wait_h"), len(V2_WAITING)))
        for i, (name, tag, ready, m) in enumerate(V2_WAITING):
            if m is None:
                ru, en = FILLED["v2_wait_0"]
            elif len(ready) == len(V2_SUITES):
                why = "; ".join(m.get("why_unranked") or []) or "-"
                ru, en = fmt(FILLED["v2_wait_nr"][0], why=esc(why)), fmt(FILLED["v2_wait_nr"][1], why=esc(why))
            else:
                lr = (" (%s)" % ", ".join(V2_S_RU[s] for s in ready)) if ready else ""
                le = (" (%s)" % ", ".join(V2_S_EN[s] for s in ready)) if ready else ""
                ru, en = fmt(FILLED["v2_wait_n"][0], n=len(ready), list=lr), fmt(FILLED["v2_wait_n"][1], n=len(ready), list=le)
            k = _v2_dyn("v2w_%d" % i, ru, en)
            out.append('<li><span class="v2wn" title="%s">%s</span> — <span data-i18n-html="%s">%s</span></li>'
                       % (attr(tag), esc(name), k, ru))
        out.append("</ul></details>")
    if V2_RANKED:
        ch = ['<th scope="col" class="v2m" data-i18n="th_model">%s</th>' % TX("th_model")] \
            + ['<th scope="col" data-i18n="v2_s_%s">%s</th>' % (s, TX("v2_s_" + s)) for s in V2_SUITES]
        rows = []
        for _pos, m in V2_RANKED:
            cs = []
            for s in V2_SUITES:
                e = m["suites"][s]
                tk, sec, calls = e.get("tokens_median"), e.get("seconds_median"), e.get("calls_median")
                txt = "—" if tk is None or sec is None else "%s / %s" % ("{:,}".format(int(round(tk))).replace(",", " "), "%.0f" % sec)
                if calls is not None and txt != "—":
                    txt += " / %s" % ("%g" % calls)
                cs.append("<td>%s</td>" % txt)
            rows.append('<tr>\n<th scope="row" class="v2m" title="%s">%s</th>\n%s\n</tr>'
                        % (attr(m["model"]), esc(names.get(m["model"], m["model"])), "\n".join(cs)))
        out.append('<details class="v2more"><summary data-i18n="v2_cost_h">%s</summary>\n<p class="v2note" data-i18n="v2_cost_note">%s</p>\n'
                   '<div class="twwrap v2w"><div class="tw"><table class="v2t v2cost" aria-label="%s" data-i18n-label="v2_cost_aria">'
                   '<thead><tr>\n%s\n</tr></thead>\n<tbody>%s</tbody></table></div></div></details>'
                   % (TX("v2_cost_h"), TX("v2_cost_note"), TX("v2_cost_aria"), "\n".join(ch), "\n".join(rows)))
    ag_key = "v2_n_ag_rec" if v2_agentic_how(t) == "recorded" else "v2_n_ag_rep"
    sets = ", ".join("%s %s" % (s["name"], (s.get("tests") or {}).get("seed")) for s in t["suites"])
    sk = _v2_dyn("v2_n_sets_f", fmt(FILLED["v2_n_sets"][0], date=ru_date(built), sets=esc(sets)),
                 fmt(FILLED["v2_n_sets"][1], date=en_date(built), sets=esc(sets)))
    notes = ["v2_n_rule", "v2_n_places", "v2_n_ci", ag_key, "v2_n_private", sk]
    out.append('<details class="v2notes"><summary data-i18n="v2_notes_h">%s</summary>\n<ul>\n%s\n</ul></details>'
               % (TX("v2_notes_h"), "\n".join('<li data-i18n-html="%s">%s</li>' % (k, FILLED[k][0]) for k in notes)))
    out.append("</div>")
    return "\n".join(out)


V2_PANEL_HTML = v2_panel_html()

# ============================ putting the page together ============================
PRESETS = (4, 8, 12, 16, 24, 32, 48)   # 4 GB since 2026-12-12 (30 models of the page fit in it)
_presets_html = "".join('<button type="button" data-gb="%d" aria-pressed="%s">%d</button>' % (g, "true" if g == GB_START else "false", g)
                        for g in PRESETS)
_famsize = {}
for _e in _m.values():
    if _e.get("fam"):
        _famsize[_e["fam"]] = _famsize.get(_e["fam"], 0) + 1
FAMHID = sum(n - 1 for n in _famsize.values())          # rows a collapsed table hides (famHid of the page script)
WTF_TIP = ("WTF: пройдено из %s финала AtCoder, которые идут в счёт%s; в скобках — сколько из них было запущено, если не все."
           % (ru_n(NW, "задачи", "задач", "задач"), (" (" + ann_note("c") + ")") if c_ann else ""))
# the tooltips of the column heads of the overall table, each with its English twin
TIPI = {
    "POS": ("Место. Модели с равным I делят группу мест; внутри группы порядок алфавитный", E["tip_i_pos"]),
    "C": ("Кодинг: пройдено из %d базовых задач (WTF не входит)" % NC, fmt(E["tip_i_c"], n=NC)),
    "T": ("Текст: пройдено из %d" % NT, fmt(E["tip_i_t"], n=NT)),
    "R": ("Ризонинг: пройдено из %d" % NR, fmt(E["tip_i_r"], n=NR)),
    "CI": ("95% интервал для самой оценки I при текущих весах: интервалы Уилсона сюит, объединённые по правилу «квадрат и "
           "сумма» (MOVER). Всегда содержит I и меняется вместе с ползунками. Перекрывающиеся интервалы — модели этим "
           "набором задач не различаются", E["tip_i_ci"]),
    "WTF": (WTF_TIP + " В I и в место не входит",
            fmt(E["tip_i_wtf"], n=NW, ann=(" (" + ann_note_en("c") + ")") if c_ann else "")),
    "SPD": ("Средняя скорость генерации по всем оценённым задачам набора, зачтённым и нет; " + SPD_CAP_RU + ". Справочно: на "
            "место не влияет и ничью не разбивает. Метка 1к / 2к — на скольких видеокартах шёл прогон, если раннер это "
            "записал; без метки размещение не записано", fmt(E["tip_i_spd"], cap="{:,}".format(MT.SPEED_CAP))),
}

_sub = {
    "PRESETS": _presets_html,
    "GCNT": esc(fit_line_py(A_START["fit"], A_START["total"], "ru")),
    "LEAD": LEAD_HTML, "ANSWER": ANSWER_HTML, "NRLINE": NRLINE_HTML, "NRHID": "" if NRLINE_HTML else " hidden",
    "READ": TX("read_i"),
    "ALLFIT": esc(fmt(tr("ru", "allfit"), fit=A_START["fit"], fit_w=plural("ru", "n_model", A_START["fit"]), gb=GB_START)),
    "BANNER": banner_html(),
    "FAMTIP": attr(tip2(FAM_TIP, PSTR.EN_OF["fam_tip"])),
    "FAMBTN": esc("Показать все строки (%d), включая свёрнутые строки семейств (%d)" % (len(_m), FAMHID)),
    "NC": str(NC), "NT": str(NT), "NR": str(NR),
    **{"TIPI_" + k: attr(tip2(ru, en)) for k, (ru, en) in TIPI.items()},
    "MATS": mats, "KEY": KEY_HTML, "METH": METH_HTML, "METH_EN": METH_EN_HTML, "DESCS": descs_html,
    "V2TAB": esc(V2_TAB), "V2OLD": esc(V2_OLD_TAB), "V2PANEL": V2_PANEL_HTML,
    "MODELS": models_json, "FAMS": fam_json, "BUILD": attr(BUILD_STAMP),
    # the words of the page script, one key per line (the pure part of the script must hold neither
    # 'document' nor 'window': checked above)
    "STR": json.dumps(STR_JS, ensure_ascii=False, indent=0).replace("</", "<\\/"),
}
_unk = sorted(set(re.findall(r"__([A-Z][A-Z0-9_]*?)__", HTML)) - set(_sub) - {"I18N"})
if _unk:
    die("page template: placeholder(s) the builder does not fill: %s" % ", ".join(_unk))
_html = re.sub(r"@@(!?)([a-z0-9_]+)@@", lambda m: (HX if m.group(1) else TX)(m.group(2)), HTML)
_left = sorted(set(re.findall(r"@@!?[a-z0-9_]*@@", _html)))
if _left:
    die("page template: unknown string(s) %s" % ", ".join(_left))

# one pass: what is put in place is not searched again for placeholders
_html = re.sub(r"__([A-Z][A-Z0-9_]*?)__", lambda m: _sub[m.group(1)] if m.group(1) in _sub else m.group(0), _html)

# The language switch: for every key the page names in a data-i18n attribute, its English and its
# Russian text (the Russian to switch back). Plus what the script asks for by name, the English test
# titles and summaries, the English notes of unranked rows and the English cards of annulled tasks.
_keys = set(re.findall(r'data-i18n(?:-html|-ph|-label|-title)?="([a-z0-9_]+)"', _html))
_keys |= {"title", "foot", "search_tip", "ts_c", "ts_t", "ts_r", "suite_c", "suite_t", "suite_r"}
_miss = sorted(k for k in _keys if k not in FILLED)
if _miss:
    die("page template: the language switch names key(s) page_strings.py does not hold: %s" % ", ".join(_miss))
TIPS, TIPX = tip_pack(TIP_EN)
# the texts the switch puts in place keep their thousands on one line, as the page's own text does (nb_num_html)
I18N = {"ui": {k: nb_num_html(FILLED[k][1]) for k in sorted(_keys)}, "ru": {k: nb_num_html(FILLED[k][0]) for k in sorted(_keys)},
        "tests": TESTS_EN, "nr": NR_I18N, "annc": ANNC_EN, "tips": TIPS, "tipx": TIPX}
I18N["ui"]["fam_tip"] = FILLED["fam_tip"][1]
# Every Russian tooltip of the page needs an English twin: in TIP_EN, or a data-i18n-title key on its element.
# One without (a stale note, or a new tooltip written without its twin) stays Russian on the English page.
# The page script finds a twin as tip_twin() does; the build stops when that gives a wrong twin for any title of the
# page, or a twin for a title that has none (a key that two texts share).
from html import unescape as _unesc
_nohtml = re.sub(r"(?s)<script\b.*?</script>", "", _html)
_heads = {_unesc(t): (k, tid, "annh" in (c or "")) for c, k, tid, t in
          re.findall(r'<th scope="col"(?: class="([^"]*)")?><a class="hl" href="#d-(\w+?)-([^"]+)" title="([^"]*)">', _nohtml)}
_untw, _wrong = set(), []
for _tag, _t in re.findall(r'(<[a-zA-Z][^>]*\stitle="([^"]*)"[^>]*>)', _nohtml):
    _t = _unesc(_t)
    if not CYR.search(_t) or "data-i18n-title=" in _tag:
        continue
    _got, _exp = tip_twin(_t, TIPS, TIPX, _heads.get(_t) if _tag.startswith('<a class="hl"') else None), TIP_EN.get(_t)
    if _got != _exp:
        _wrong.append(_t)
    elif _exp is None:
        _untw.add(_t)
for _t in TIP_EN:
    # a title with no Cyrillic (a bare task id on a page without its description, as in the selftest's fixture)
    # is left as it is by the page script, so its twin must be itself
    if (tip_twin(_t, TIPS, TIPX, _heads.get(_t)) if CYR.search(_t) else _t) != TIP_EN[_t]:
        _wrong.append(_t)
if _wrong:
    die("the packed English tooltips give a wrong twin for %d title(s): %s" % (len(_wrong), "; ".join(t[:50] for t in _wrong[:3])))
if _untw:
    print("WARN: %d Russian tooltip(s) of the page have no English twin - the English page shows them in Russian: %s"
          % (len(_untw), "; ".join(t[:50] for t in sorted(_untw)[:4]) + (" ..." if len(_untw) > 4 else "")))
_slot = '<script id="i18n" type="application/json">__I18N__</script>'
if _html.count(_slot) != 1:
    die("page template: the i18n block must appear once")
# The page must stay no larger than the page before the redesign (1.2 MB), so its style sheet and script go out
# without their comments and their indentation (about 14 KB; both stay here, in the template): /* ... */ in the style
# sheet, and in the script every line that is a // comment as a whole. The script has no template literal and no
# string that spans lines, so a line that begins with // is always a comment and the spaces that begin a line are
# never part of a string.
_html = re.sub(r"(?s)(<style>)(.*?)(</style>)", lambda m: m.group(1) + "\n".join(ln.lstrip() for ln in re.sub(r"(?s)/\*.*?\*/\n?", "", m.group(2)).split("\n")) + m.group(3), _html, count=1)
_js_at = _html.rindex("<script>")
_js_end = _html.index("</script>", _js_at)
if "`" in re.sub(r"(?m)^\s*//.*$", "", _html[_js_at:_js_end]):
    die("page template: the page script holds a template literal - its comment lines cannot be left out safely")
_html = _html[:_js_at] + "\n".join(ln.lstrip() for ln in _html[_js_at:_js_end].split("\n") if not ln.lstrip().startswith("//")) + _html[_js_end:]
_html = _html.replace(_slot, _slot.replace("__I18N__", json.dumps(I18N, ensure_ascii=False).replace("</", "<\\/")))
# the thousands of a number in the text the page shows: a no-break space (nb_num_html; scripts and attributes untouched)
_html = nb_num_html(_html)
# a line longer than this outside the three data blocks makes the page hard to read and to diff
_long = [i + 1 for i, ln in enumerate(_html.split("\n")) if len(ln) > 20000 and not ln.lstrip().startswith("<script id=")]
if _long:
    die("page: line(s) %s are longer than 20 000 characters" % ", ".join(map(str, _long[:5])))

_page = os.path.join(OUT, "benchmark_combined.html")
# LF line ends on every system (the page is served as it is; CR LF only added 2 KB)
open(_page, "w", encoding="utf-8", newline="\n").write(_html)
# The three statements the page's banner used to carry. They stay in the PDF (above its tables);
# the build prints them, so that a run shows them and a test can read them.
MT._safe_streams()
print("banner (PDF): " + " ".join("(%d) %s" % (i, s) for i, s in enumerate(BANNER, 1)))
print("wrote %s" % _page)
