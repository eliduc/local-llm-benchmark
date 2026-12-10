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
import argparse, json, os, re, sys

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
ARGS = _ap.parse_args()
OUT = os.path.abspath(ARGS.out_dir)
DATA = os.path.abspath(ARGS.data_dir)
os.makedirs(OUT, exist_ok=True)

if BENCH in sys.path:
    sys.path.remove(BENCH)
sys.path.insert(0, BENCH)
import scoring
import master_table as MT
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

def unfin_title(r):
    """Tooltip of the *N marker: how many lost tasks did not finish, split by kind."""
    parts = ["%s: %d" % (KIND_SHORT[k], n) for k, n in r["unfin_kinds"].items()]
    return ("не закончилось само задач: %d (%s). Это не то же самое, что неверный ответ: "
            "модель не остановилась сама" % (r["unfin"], "; ".join(parts)))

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
    who = ("размещение записывают в строку результата раннеры v2 (meta.devices); "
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
            t = str(round(cell["tok"])) if cell["tok"] else "–"     # a cell without a speed is not "0 tok/s"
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
    if V2_RESULTS:
        files = ru_n(len(V2_RESULTS), "файл результатов", "файла результатов", "файлов результатов")
        if V2_COMPARE:
            files += ", из них %d — сравнительный режим с температурой 0.2" % len(V2_COMPARE)
        three = ("Benchmark v2.0 — новые задачи, не менее 3 генераций на ячейку — подготовлен, первые прогоны сделаны "
                 "(%s); в эти таблицы они не входят." % files)
    else:
        three = ("Benchmark v2.0 — новые задачи, не менее 3 генераций на ячейку — подготовлен и ещё не запускался: "
                 "ни одной модели на нём нет.")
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
    try:
        SimpleDocTemplate(os.path.join(OUT, "benchmark_combined_report.pdf"), pagesize=landscape(A4),
                          leftMargin=10 * mm, rightMargin=10 * mm, topMargin=11 * mm, bottomMargin=10 * mm).build(story)
        print("wrote %s" % os.path.join(OUT, "benchmark_combined_report.pdf"))
    except PermissionError:
        print("WARN: benchmark_combined_report.pdf is LOCKED (open in a viewer) — skipped PDF, HTML still written.")

# ============================ HTML (3 matrices + 1 slider) ============================
def tier_cls(ft):
    return {8: "t8", 16: "t16", 24: "t24", 32: "t32", 48: "t48", 0: "tx"}.get(ft, "tx")

def attr(s):
    return esc(s).replace('"', "&quot;")

def html_cell(cell, suite="c", annulled=False):
    if cell is None:
        return '<td class="na">&middot;</td>'
    num = ("%d" % round(cell["tok"])) if cell["tok"] else "–"       # a cell whose row records no speed shows a dash, not "0"
    if annulled:
        # the task is annulled: its cell is shown, but as neither passed nor lost, and no marker applies
        return '<td class="ctr an" title="задача аннулирована — ячейка не засчитывается">%s</td>' % num
    # Classes; the legend explains each marker once. Only the unfinished cells (about 7% of the
    # page) also carry a tooltip, because there are three kinds of them.
    #   tr = lost, and the scored attempt did not finish by itself; the second class says why:
    #        tc token cap, tl engine "length", ta engine abort (scoring.stop_kind, never a guess)
    #   rp = lost on the base attempt, passes on a larger-budget retry - shown, not counted
    #   ob = the scored generation used more tokens than the table's budget for the task
    cls, tips = cell_state(cell), []
    ks = kinds_of(cell)
    if ks:
        cls += " tr " + KIND_CLS[ks[0]]
        tips.append("генерация не закончилась сама: %s" % "; ".join(KIND_RU[k] for k in ks))
    if cell["f"] < 1 and cell["rt"]:
        cls += " rp"
    if cell.get("ob"):
        cls += " ob"
        tips.append(ob_title(cell, suite))
    tip = (' title="%s"' % attr(". ".join(tips))) if tips else ""
    return '<td class="ctr %s"%s>%s</td>' % (cls, tip, num)

def html_matrix(letter, title, count, lst, base, wtf=()):
    """One matrix. `base` and `wtf` are the columns SHOWN, annulled tests included: an annulled test
    keeps its column (struck-through header with the reason, neutral cells) and counts nowhere."""
    key = LKEY[letter]
    ann = ANN[letter]
    def heads(ids):
        ths = []
        for o, s in zip(ids, short_cols(ids)):
            cls = "wtfh" if o.startswith("wtf_") else ""
            d = TESTDESC[key].get(o)
            tip = "%s · %s" % (o, d["brief"]) if d else o
            if o in ann:
                cls = (cls + " annh").strip()
                tip = "%s %s" % (ann_line(ann[o]), tip)
            ca = (' class="%s"' % cls) if cls else ""
            if d:
                ths.append('<th scope="col"%s><a class="hl" href="#d-%s-%s" title="%s">%s</a></th>'
                           % (ca, key, o, attr(tip), s))
            else:
                ths.append('<th scope="col"%s%s>%s</th>' % (ca, (' title="%s"' % attr(tip)) if o in ann else "", s))
        return "".join(ths)
    body = ""
    for r in lst:
        vr = VRAM[r["k"]]; ft = fit_tier(vr); tl = str(ft) if ft else ">48"
        x = xref(r["k"], letter)
        sup = ('<span class="xr">%s</span>' % x) if x else ""
        fam = FAM_OF.get(r["k"])
        tds = "".join(html_cell(r["cells"].get(c), letter, c in ann) for c in base)
        pct = round(100.0 * r["passes"] / r["n"]) if r["n"] else 0
        uf, rs = r["unfin"], r["rescued"]
        ufm = ('<span class="unf" title="%s">*%d</span>' % (attr(unfin_title(r)), uf)) if uf else ""
        rsm = ('<span class="rsc" title="ещё %d потерянных задач проходит при повторе с увеличенным бюджетом токенов. В балл не входит: балл — только базовая попытка">↑%d</span>' % (rs, rs)) if rs else ""
        inc = "" if r["complete"] else '<span class="unf" title="сюита пройдена не полностью (%d из %d задач) — без места и без интегральной оценки">†</span>' % (r["attempted"], r["n"])
        # a row registered as unranked: a visible badge next to the name, the conditions in its tooltip
        nrb = ('<span class="nrb" title="%s">вне зачёта</span>' % attr(nr_title(r["k"]))) if r["nr"] else ""
        wtds = ""
        if wtf:
            w = r.get("wtf")
            wtds = "".join(html_cell(r["cells"].get(c), letter, c in ann) for c in wtf) + '<td class="wsc">%s</td>' % (wtf_txt(w) or "&middot;")
        et = r["etok"]
        etd = ('<td class="etk">%s</td>' % ("{:,}".format(et).replace(",", " ") if et else "&middot;"))
        dtag, dtip = dev_tag(r["by_dev"])
        spd = '<td class="etk">%s%s</td>' % (round(r["avg"]) if r["avg"] else "&middot;",
                                             ('<span class="dv" title="%s">%s</span>' % (attr(dtip), dtag)) if dtag else "")
        # gen_okf.py scrapes  data-m="…" … <span class="scn">N/M</span>  - keep that shape and keep
        # the suite score the FIRST .scn in the row (the WTF total deliberately uses another class).
        # data-v is the SAME number the page data carries (json), so the matrices and the integral
        # table cannot disagree about a fractional VRAM value (%d used to truncate it here only)
        # data-nr marks a row shown without a place (UNRANKED): the page script ranks it nowhere
        body += ('<tr data-v="%s" data-m="%s"%s%s><td class="pos">%s</td><th scope="row" class="ml">%s%s%s%s</th>'
                 '<td class="num">%s</td><td><span class="chip %s">%s</span></td>%s'
                 '<td class="sc"><span class="scn">%s</span>%s%s%s'
                 '<span class="bar"><i style="width:%d%%"></i></span></td>%s%s%s</tr>'
                 % (json.dumps(vr), attr(r["k"]), (' data-f="%s"%s' % (attr(fam), ' data-b="1"' if r["k"] in FAM_BASE else "")) if fam else "",
                    ' data-nr="1"' if r["nr"] else "", pos_str(r["pos"]),
                    esc(r["label"]), nrb, sup, '<span class="fb"></span>' if fam else "",
                    json.dumps(vr), tier_cls(ft), tl, tds, score_txt(r), ufm, rsm, inc, pct, wtds, spd, etd))
    tip = mxc_tip() if letter == "c" else ""
    wth = (heads(wtf) + '<th scope="col" class="wtfh" title="WTF: пройдено из %s финала AtCoder, которые идут в счёт%s; в скобках — сколько из них было запущено, если не все. В балл, в место и в интегральную оценку не входит">WTF</th>'
           % (ru_n(NW, "задачи", "задач", "задач"), (" (" + attr(ann_note(letter)) + ")") if ann else "")) if wtf else ""
    return ('<section class="mx"><div class="mxh"><h3>%s</h3><span class="mxc"%s>%s</span></div>'
            '<div class="twwrap"><div class="twtop" aria-hidden="true"><div class="twtop-in"></div></div><div class="tw"><table data-suite="%s" aria-label="%s">'
            '<thead><tr><th scope="col" class="pos" title="Место. Модели с равным баллом делят группу мест (54–58); внутри группы порядок алфавитный. Пока семейства свёрнуты (так по умолчанию), каждое семейство считается один раз, своей лучшей строкой — также когда эта строка не помещается в выбранную память или скрыта поиском. Интегральная таблица считает семейства так же, но только среди строк, помещающихся в выбранную память. Строка «вне зачёта» места не имеет и ни в одну группу не входит">№</th>'
            '<th scope="col" class="ml">Модель</th><th scope="col">ГБ</th><th scope="col">GPU</th>%s'
            '<th scope="col" class="sc">Балл</th>%s'
            '<th scope="col" class="etk spd" title="Средняя скорость генерации по всем оценённым задачам набора, зачтённым и нет. Справочно: на место не влияет и ничью не разбивает. Замерялась в разных условиях (одна карта или две через OCuLink, с ускоренным декодированием MTP и без, разные движки), поэтому между моделями сравнима лишь приблизительно. Метка 1к / 2к — на скольких видеокартах шёл прогон: %s">ток/с<span class="star">*</span><span class="cav">%s</span></th>'
            '<th scope="col" class="etk" title="Медиана выходных токенов на одну задачу — меньше значит экономичнее">Ток/зад</th></tr></thead>'
            '<tbody>%s</tbody></table></div></div>'
            '<p class="foot"><span class="star">*</span> <b>ток/с — %s</b>: %s</p></section>'
            % (title, tip, count, letter, attr(title), heads(base), wth, attr(PLACEMENT_NOTE), SPEED_MARK, body, SPEED_MARK, SPEED_FOOT))

mats = "".join(html_matrix(l, t, n, lst, o, w) for l, t, n, lst, o, w in
               [("c", "Кодинг", "%s · WTF отдельно" % ru_n(NC, "задача", "задачи", "задач"), coding, c_cols, w_cols),
                ("t", "Текст", ru_n(NT, "тест", "теста", "тестов"), text, t_cols, ()),
                ("r", "Ризонинг", ru_n(NR, "тест", "теста", "тестов"), reason, r_cols, ())])

# ---- per-model data for the client-side integral score: I = Kc*Fc + Kt*Ft + Kr*Fr ----
# F = the suite's PASS FRACTION (coding: the 32 base tasks). It replaced the rank-percentile M:
#   * M moved when unrelated rows were added or removed (27 rows of one model family shifted everyone);
#   * on tied data M is a step function - one reasoning point (9 -> 8) cost 0.65, as much as eight
#     coding points - while F moves by exactly what was lost;
#   * with WTF inside the count, 192 of 220 models could not reach Mc = 1 at all.
# Only COMPLETE suites are exported, so "did not run the suite" is absent rather than 0: the page
# shows such a model unranked. `w` (WTF) is display-only and never enters I: [passed, attempted,
# tasks that count]. `nr` marks a row registered as unranked: [1, why] - its suite scores are
# exported for display, and the page script gives it no place in any table.
SCORED_IDS = {"c": c_base, "t": t_order, "r": r_order}
_m = {}
for suite, lst in SUITES:
    for r in lst:
        e = _m.setdefault(r["k"], {"label": LABEL.get(r["k"], r["k"]), "vram": VRAM[r["k"]], "_tok": [], "_dev": {}})
        if r["complete"]:
            e[suite] = [r["passes"], r["n"]]
        if r["nr"]:
            e["nr"] = [1, nr_title(r["k"])]
        # speed: the scored attempts of the tasks that count (for coding the base tasks, not WTF)
        ids = SCORED_IDS[suite]
        for t in ids:
            c = r["cells"].get(t)
            if c and c["tok"]:
                e["_tok"].append(c["tok"])
                e["_dev"].setdefault(c.get("dev") or "?", []).append(c["tok"])
        if suite == "c" and r.get("wtf") and r["wtf"]["attempted"]:
            e["w"] = [r["wtf"]["passes"], r["wtf"]["attempted"], r["wtf"]["n"]]
        if r["k"] in FAM_OF:
            e["fam"] = FAM_OF[r["k"]]
            if r["k"] in FAM_BASE:
                e["fbase"] = 1
for e in _m.values():
    tk = e.pop("_tok")
    e["spd"] = round(sum(tk) / len(tk)) if tk else 0
    # the conditions that speed was measured under, where recorded: [tag, tooltip] (see dev_tag)
    dtag, dtip = dev_tag({d: sum(v) / len(v) for d, v in e.pop("_dev").items()})
    if dtag:
        e["dv"] = [dtag, dtip]
models_json = json.dumps(_m, ensure_ascii=False).replace("</", "<\\/")
fam_json = json.dumps({fid: f.get("label", fid) for fid, f in FAMILY.items()}, ensure_ascii=False).replace("</", "<\\/")
# RAW string on purpose: the template carries JS regexes full of backslashes (glob->regex escaping,
# markdown parsing). In a normal string Python eats them - `[.+^${}()|[\]\\]` became `[.+^${}()|[\]\]`,
# an unterminated character class that threw a SyntaxError and killed the ENTIRE inline script
# (slider, tabs, search, integral table all dead). Keep the r prefix.
HTML = r"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="bench-build" content="__BUILD__">
<title>Лучшие локальные модели для вашего GPU — Local LLM Benchmark</title>
<style>
:root{
  --bg:#ECEFF3;--surface:#FFFFFF;--surface2:#F4F6F9;--ink:#0F1720;--muted:#57646F;--faint:#8A97A2;--line:#DCE2E8;
  --accent:#3B49C9;--accent-soft:#3b49c914;
  --pass-bg:#E6F4EC;--pass-ink:#0E7A47;--fail-bg:#FBEAEA;--fail-ink:#B23838;
  --shadow:0 1px 2px rgba(15,32,45,.05),0 16px 36px -24px rgba(15,32,45,.26);
  --ui:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
  --mono:ui-monospace,"SF Mono","Cascadia Code","JetBrains Mono",Menlo,Consolas,monospace;
}
@media (prefers-color-scheme:dark){:root{
  --bg:#0B1014;--surface:#141B22;--surface2:#0F161C;--ink:#E7EDF2;--muted:#94A2AD;--faint:#61707B;--line:#232E37;
  --accent:#7480F4;--accent-soft:#7480f420;
  --pass-bg:#122A1D;--pass-ink:#5FCB8D;--fail-bg:#2C1717;--fail-ink:#E68C8C;
  --shadow:0 1px 2px rgba(0,0,0,.4),0 18px 42px -26px rgba(0,0,0,.72);
}}
:root[data-theme=light]{--bg:#ECEFF3;--surface:#FFFFFF;--surface2:#F4F6F9;--ink:#0F1720;--muted:#57646F;--faint:#8A97A2;--line:#DCE2E8;--accent:#3B49C9;--accent-soft:#3b49c914;--pass-bg:#E6F4EC;--pass-ink:#0E7A47;--fail-bg:#FBEAEA;--fail-ink:#B23838;--shadow:0 1px 2px rgba(15,32,45,.05),0 16px 36px -24px rgba(15,32,45,.26);}
:root[data-theme=dark]{--bg:#0B1014;--surface:#141B22;--surface2:#0F161C;--ink:#E7EDF2;--muted:#94A2AD;--faint:#61707B;--line:#232E37;--accent:#7480F4;--accent-soft:#7480f420;--pass-bg:#122A1D;--pass-ink:#5FCB8D;--fail-bg:#2C1717;--fail-ink:#E68C8C;--shadow:0 1px 2px rgba(0,0,0,.4),0 18px 42px -26px rgba(0,0,0,.72);}
:root{--colshadow:rgba(15,32,45,.30);}
@media (prefers-color-scheme:dark){:root{--colshadow:rgba(0,0,0,.62);}}
:root[data-theme=light]{--colshadow:rgba(15,32,45,.30);}
:root[data-theme=dark]{--colshadow:rgba(0,0,0,.62);}

*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--ui);line-height:1.5;-webkit-font-smoothing:antialiased;}
/* ---- header + tabs ---- */
header.top{position:sticky;top:0;z-index:30;background:color-mix(in srgb,var(--bg) 85%,transparent);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);border-bottom:1px solid var(--line);}
.hbar{max-width:min(1780px,96vw);margin:0 auto;padding:11px clamp(14px,3vw,28px);display:flex;align-items:center;gap:16px;flex-wrap:wrap;}
.brand{display:flex;flex-direction:column;gap:2px;}
.eyebrow{font-family:var(--mono);font-size:11px;letter-spacing:.16em;text-transform:uppercase;color:var(--accent);}
h1{font-size:clamp(16px,2.2vw,21px);font-weight:760;letter-spacing:-.02em;margin:0;line-height:1.08;}
.spacer{flex:1}
.tabs{display:inline-flex;gap:3px;background:var(--surface2);border:1px solid var(--line);border-radius:12px;padding:3px;}
.tabs button{font:inherit;font-size:13.5px;font-weight:600;color:var(--muted);background:transparent;border:0;border-radius:9px;padding:7px 16px;cursor:pointer;transition:color .15s,background .15s;}
.tabs button[aria-selected=true]{background:var(--surface);color:var(--ink);box-shadow:var(--shadow);}
.tabs button[aria-selected=false]:hover{color:var(--ink);}
.tabs button:focus-visible{outline:2px solid var(--accent);outline-offset:2px;}
.tog{font:inherit;font-size:13px;color:var(--muted);background:var(--surface);border:1px solid var(--line);border-radius:9px;padding:7px 12px;cursor:pointer;}
.tog:hover{border-color:var(--accent);color:var(--ink);}
.tog:focus-visible{outline:2px solid var(--accent);outline-offset:2px;}

/* ---- layout ---- */
.pw{max-width:1120px;margin:0 auto;padding:0 clamp(14px,3vw,28px);}
.pw.wide{max-width:min(1780px,96vw);}
main{padding-bottom:20px;}
.panel{display:none;}
.panel.active{display:block;}

/* ---- GPU control ---- */
.control{max-width:1180px;margin:24px auto 8px;background:var(--surface);border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow);padding:clamp(16px,2.4vw,24px);}
.control .lab{font-family:var(--mono);font-size:11px;letter-spacing:.13em;text-transform:uppercase;color:var(--muted);}
.readout{display:flex;align-items:baseline;gap:16px;flex-wrap:wrap;margin:3px 0 14px;}
.gbval{font-family:var(--mono);font-weight:700;font-size:clamp(30px,6vw,46px);letter-spacing:-.02em;color:var(--ink);line-height:1;font-variant-numeric:tabular-nums;}
.fit{font-size:14.5px;color:var(--muted);}
.fit b{color:var(--accent);font-variant-numeric:tabular-nums;font-family:var(--mono);font-weight:700;}
input[type=range]{width:100%;accent-color:var(--accent);height:24px;cursor:pointer;}
input[type=range]:focus-visible{outline:2px solid var(--accent);outline-offset:4px;border-radius:4px;}
.ticks{display:flex;justify-content:space-between;font-family:var(--mono);font-size:11px;color:var(--faint);margin-top:1px;}
.legend{margin-top:15px;padding-top:13px;border-top:1px solid var(--line);font-size:12.5px;color:var(--muted);display:flex;flex-wrap:wrap;gap:7px 20px;align-items:center;}
.legend .sw{display:inline-flex;align-items:center;gap:6px;}
.legend i{width:11px;height:11px;border-radius:3px;display:inline-block;}
.legend .p{background:var(--pass-bg);box-shadow:inset 0 0 0 1px var(--pass-ink);}
.legend .f{background:var(--fail-bg);box-shadow:inset 0 0 0 1px var(--fail-ink);}
.legend code{font-family:var(--mono);color:var(--ink);font-size:11.5px;}

/* ---- matrices ---- */
.mx{margin-top:30px;}
.mxh{display:flex;align-items:baseline;gap:11px;margin-bottom:11px;}
.mx h3{font-size:17px;font-weight:730;letter-spacing:-.01em;margin:0;padding:0;border:0;}
.mxc{font-family:var(--mono);font-size:11px;color:var(--muted);background:var(--surface2);border:1px solid var(--line);padding:2px 9px;border-radius:20px;}
.twwrap{position:relative;}
.twtop{overflow-x:auto;overflow-y:hidden;height:0;}
.twwrap.has-scroll .twtop{height:13px;margin-bottom:5px;}
.twtop-in{height:1px;}
.twtop::-webkit-scrollbar{height:10px;}
.twtop::-webkit-scrollbar-track{background:var(--surface2);border-radius:6px;}
.twtop::-webkit-scrollbar-thumb{background:var(--line);border-radius:6px;}
.twtop::-webkit-scrollbar-thumb:hover{background:var(--faint);}
.twtop{scrollbar-width:thin;scrollbar-color:var(--line) var(--surface2);}
.twwrap::after{content:"";position:absolute;top:18px;right:1px;bottom:1px;width:52px;background:linear-gradient(to right,transparent,var(--surface));border-radius:0 14px 14px 0;pointer-events:none;opacity:0;transition:opacity .2s;z-index:4;}
.twwrap.sr::after{opacity:1;}
/* Vertical scroll: only ~20 rows are shown at a time (the tables keep growing as models are added);
   the rest scrolls inside the card. The header row is pinned so it survives both scroll axes. */
.tw{overflow:auto;border:1px solid var(--line);border-radius:14px;background:var(--surface);box-shadow:var(--shadow);}
.twwrap.sl thead th.ml,.twwrap.sl tbody th.ml{box-shadow:7px 0 9px -6px var(--colshadow);}
table{width:100%;border-collapse:separate;border-spacing:0;font-size:12px;}
thead th{background:var(--surface2);color:var(--muted);font-family:var(--mono);font-weight:600;font-size:10.5px;letter-spacing:.04em;text-transform:uppercase;padding:9px 6px;text-align:center;border-bottom:1px solid var(--line);white-space:nowrap;position:sticky;top:0;z-index:2;}
thead th.ml{text-align:left;position:sticky;left:0;top:0;z-index:4;padding-left:14px;border-right:1px solid var(--line);}
tr.hid{display:none;}
.nores{padding:13px 15px;font-size:13px;color:var(--muted);}
thead th.wtfh{color:var(--accent);background:var(--accent-soft);}
a.hl{color:inherit;text-decoration:none;display:inline-block;min-width:1.05em;padding:1px 4px;border-radius:6px;transition:background .14s,color .14s;}
a.hl:hover{background:var(--accent-soft);color:var(--accent);text-decoration:underline;text-underline-offset:2px;}
a.hl:focus-visible{outline:2px solid var(--accent);outline-offset:1px;}
thead th.wtfh a.hl{color:var(--accent);}
tbody th.ml{position:sticky;left:0;background:var(--surface);text-align:left;white-space:nowrap;font-weight:600;color:var(--ink);padding:7px 12px 7px 14px;border-right:1px solid var(--line);border-bottom:1px solid var(--line);z-index:1;}
tbody td{padding:6px 7px;text-align:center;font-family:var(--mono);font-variant-numeric:tabular-nums;border-bottom:1px solid var(--line);color:var(--ink);}
tbody tr:last-child td,tbody tr:last-child th{border-bottom:0;}
td.num{color:var(--muted);}
td.ctr.g{background:var(--pass-bg);color:var(--pass-ink);}
td.ctr.r{background:var(--fail-bg);color:var(--fail-ink);}
td.na{color:var(--faint);}
.chip{font-family:var(--mono);font-size:10.5px;font-weight:600;padding:2px 8px;border-radius:20px;border:1px solid var(--line);color:var(--muted);background:var(--surface2);display:inline-block;}
.chip.t8{background:var(--accent-soft);color:var(--accent);border-color:transparent;}
.chip.t16{background:var(--accent-soft);color:var(--accent);border-color:transparent;}
tr[data-v]{transition:opacity .22s ease;}
tr.dim{opacity:.26;}
td.sc{white-space:nowrap;padding-right:12px;text-align:left;}
.scn{font-weight:700;color:var(--ink);}
.unf{color:#c62828;font-size:.78em;font-weight:700;margin-left:2px;cursor:help}
.rsc{color:var(--accent);font-size:.78em;font-weight:700;margin-left:3px;cursor:help}
/* cell markers of the scoring protocol. .tr = lost and the generation did not finish by itself; the
   bar under the cell says why (scoring.stop_kind): solid .tc = token cap, dashed .tl = engine "length",
   dotted .ta = engine abort. .rp = passes only on a larger-budget retry. .ob = the generation used
   more tokens than the table's budget. .an = a cell of an annulled task (neither passed nor lost) */
td.ctr.an{background:var(--surface2);color:var(--faint);}
thead th.annh,thead th.annh a.hl,thead th.wtfh.annh a.hl{text-decoration:line-through;color:var(--faint);}
td.ctr.ob{position:relative;}
td.ctr.ob::before{content:"+";position:absolute;top:-1px;right:2px;font-size:.74em;font-weight:700;}
.legend .obm{font-family:var(--mono);font-weight:700;color:var(--pass-ink);}
.nrb{font-family:var(--mono);font-size:9.5px;font-weight:700;color:var(--fail-ink);border:1px solid var(--fail-ink);border-radius:10px;padding:0 6px;margin-left:6px;cursor:help;white-space:nowrap;}
.star{color:var(--fail-ink);font-weight:700;}
thead th .cav{display:block;font-size:8.5px;letter-spacing:0;text-transform:none;color:var(--fail-ink);font-weight:600;white-space:normal;line-height:1.15;max-width:96px;margin-left:auto;}
.foot{font-size:12px;color:var(--muted);margin:7px 2px 0;max-width:980px;line-height:1.45;}
/* the banner above the tables: what kind of measurement this is */
.banner{max-width:1180px;margin:22px auto 0;background:var(--accent-soft);border:1px solid var(--accent);border-radius:14px;padding:13px 18px 12px;font-size:13.5px;color:var(--ink);}
.banner h2{font-size:14.5px;margin:0 0 6px;font-weight:730;letter-spacing:-.01em;}
.banner ol{margin:0;padding-left:21px;line-height:1.5;}
.banner li{margin:3px 0;}
.banner .n{font-family:var(--mono);font-weight:700;font-variant-numeric:tabular-nums;}
/* the family switch: collapsed by default, with a button that shows every row */
.famrow{display:flex;align-items:center;gap:10px 14px;flex-wrap:wrap;margin-top:14px;padding-top:13px;border-top:1px solid var(--line);}
.famsw{display:inline-flex;align-items:center;gap:7px;font-size:13.5px;font-weight:640;color:var(--ink);cursor:pointer;user-select:none;}
.famsw input{accent-color:var(--accent);width:16px;height:16px;}
.fambtn{font:inherit;font-size:13.5px;font-weight:640;color:var(--surface);background:var(--accent);border:0;border-radius:10px;padding:8px 15px;cursor:pointer;}
.fambtn:hover{filter:brightness(1.08);}
.fambtn:focus-visible{outline:2px solid var(--accent);outline-offset:2px;}
.famtxt{flex-basis:100%;font-size:12.5px;color:var(--muted);line-height:1.5;max-width:900px;}
/* the line that says the families are collapsed: shown by default, so it must wrap on a narrow screen */
.famline{flex-basis:100%;font-size:12.5px;color:var(--muted);font-family:var(--mono);line-height:1.45;}
.famline:empty{display:none;}
td.ctr.tr{box-shadow:inset 0 -2px 0 var(--fail-ink);}
td.ctr.rp::after{content:"↑";font-size:.82em;margin-left:1px;}
td.ctr.tl,td.ctr.ta,.legend .f.tl,.legend .f.ta{box-shadow:none;background-size:100% 2px;background-position:left bottom;background-repeat:no-repeat;}
td.ctr.tl,.legend .f.tl{background-image:repeating-linear-gradient(90deg,var(--fail-ink) 0 6px,transparent 6px 9px);}
td.ctr.ta,.legend .f.ta{background-image:repeating-linear-gradient(90deg,var(--fail-ink) 0 2px,transparent 2px 4px);}
.dv{font-size:9.5px;color:var(--faint);border:1px solid var(--line);border-radius:8px;padding:0 4px;margin-left:5px;cursor:help;}
td.pos,thead th.pos{font-family:var(--mono);color:var(--faint);white-space:nowrap;font-size:11px;padding-left:10px;padding-right:2px;text-align:right;}
td.wsc{white-space:nowrap;color:var(--accent);font-weight:600;}
.fb{font-family:var(--mono);font-size:9.5px;font-weight:500;color:var(--muted);background:var(--surface2);border:1px solid var(--line);border-radius:10px;padding:0 6px;margin-left:6px;cursor:help;}
.fb:empty{display:none;}
tr.unr th.ml,tr.unr td{color:var(--faint);}
td.ci{color:var(--muted);white-space:nowrap;text-align:left;}
td.off{opacity:.45;}
.legend .f.tr{box-shadow:inset 0 0 0 1px var(--fail-ink),inset 0 -4px 0 var(--fail-ink);}
.legend .f.tl,.legend .f.ta{width:24px;background-size:100% 4px;box-shadow:inset 0 0 0 1px var(--fail-ink);}
.meth{margin-top:13px;padding-top:12px;border-top:1px solid var(--line);font-size:13px;color:var(--muted);}
.meth summary{cursor:pointer;color:var(--accent);font-weight:600;font-family:var(--mono);font-size:12.5px;}
.meth ul{margin:9px 0 0;padding-left:20px;max-width:900px;line-height:1.55;}
.meth li{margin:4px 0;}
.meth b{color:var(--ink);}
.bar{display:inline-block;vertical-align:middle;width:42px;height:5px;border-radius:3px;background:var(--line);margin-left:9px;overflow:hidden;}
.bar i{display:block;height:100%;background:var(--accent);border-radius:3px;}
.xr{font-family:var(--mono);font-size:9px;color:var(--accent);margin-left:6px;letter-spacing:.02em;font-weight:500;}

/* ---- search ---- */
.srow{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:14px;padding-top:13px;border-top:1px solid var(--line);}
#q{font:inherit;font-size:13.5px;font-family:var(--mono);background:var(--surface2);border:1px solid var(--line);border-radius:10px;padding:8px 12px;color:var(--ink);min-width:min(320px,60vw);flex:1;}
#q:focus{outline:2px solid var(--accent);outline-offset:1px;border-color:transparent;}
#q.bad{border-color:var(--fail-ink);}
.shint{font-size:12px;color:var(--faint);}
.shint code{font-family:var(--mono);color:var(--muted);}
.scount{font-size:12.5px;color:var(--muted);font-family:var(--mono);white-space:nowrap;}
.rex{display:inline-flex;align-items:center;gap:6px;font-size:12.5px;color:var(--muted);cursor:pointer;user-select:none;}
.rex input{accent-color:var(--accent);}

/* ---- integral score ---- */
.wgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:16px 22px;margin:14px 0 6px;}
.wcell .wtop{display:flex;align-items:baseline;justify-content:space-between;gap:8px;}
.wcell .wname{font-size:13.5px;font-weight:640;}
.wcell .wk{font-family:var(--mono);font-size:17px;color:var(--ink);font-weight:700;font-variant-numeric:tabular-nums;}
.wcell input[type=range]{margin-top:2px;}
.wcell .wraw{font-family:var(--mono);font-size:11.5px;color:var(--muted);}
.wcell .wraw b{color:var(--accent);}
.wnote{font-size:12.5px;color:var(--faint);margin:2px 0 10px;line-height:1.5;max-width:820px;}
.ibar{display:inline-block;vertical-align:middle;width:74px;height:6px;border-radius:3px;background:var(--line);margin-left:9px;overflow:hidden;}
.ibar i{display:block;height:100%;background:var(--accent);border-radius:3px;}
td.ival{text-align:left;white-space:nowrap;font-weight:700;padding-right:12px;}
td.mval{color:var(--muted);}
td.miss{color:var(--fail-ink);}
.ipos{color:var(--faint);font-family:var(--mono);}
td.etk{text-align:right;padding-right:14px;color:var(--muted);white-space:nowrap;}
thead th.etk{text-align:right;padding-right:14px;}

/* ---- test descriptions tab ---- */
.tlede{font-size:13.5px;color:var(--muted);max-width:780px;margin:24px 0 4px;line-height:1.55;}
.tsuite{margin-top:26px;}
.tsh{font-size:15px;font-weight:730;letter-spacing:-.01em;margin:0 0 4px;display:flex;align-items:baseline;gap:9px;flex-wrap:wrap;}
.tsh .tsn{font-family:var(--mono);font-size:11px;font-weight:500;color:var(--muted);}
.test{scroll-margin-top:96px;background:var(--surface);border:1px solid var(--line);border-radius:13px;padding:13px 16px;margin:10px 0;}
.test:focus{outline:none;box-shadow:0 0 0 2px var(--accent);}
.test:focus:not(:focus-visible){box-shadow:0 0 0 2px var(--accent);}
.thd{display:flex;align-items:baseline;gap:9px;flex-wrap:wrap;}
.colbadge{font-family:var(--mono);font-size:11px;font-weight:700;color:var(--accent);background:var(--accent-soft);border-radius:6px;padding:1px 7px;min-width:26px;text-align:center;}
.tid{font-family:var(--mono);font-size:11.5px;color:var(--faint);}
.ttl{font-weight:670;font-size:14.5px;color:var(--ink);}
.brief{margin:8px 0 0;font-size:13.5px;color:var(--muted);line-height:1.5;}
.test details{margin-top:9px;}
.test summary{cursor:pointer;font-size:12.5px;color:var(--accent);font-weight:600;font-family:var(--mono);list-style:none;display:inline-flex;align-items:center;gap:6px;width:max-content;}
.test summary::-webkit-details-marker{display:none;}
.test summary::before{content:"▸";display:inline-block;transition:transform .15s;}
.test details[open] summary::before{transform:rotate(90deg);}
.test summary:hover{text-decoration:underline;}
.test summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:4px;}
.detail{margin-top:10px;padding-top:11px;border-top:1px solid var(--line);display:grid;gap:9px;}
.detail .row{font-size:13px;line-height:1.5;color:var(--ink);}
.detail .lab{font-family:var(--mono);font-size:10px;letter-spacing:.07em;text-transform:uppercase;color:var(--accent);display:block;margin-bottom:2px;}
.test.flash{animation:flash 1.9s ease;}
@keyframes flash{0%,16%{background:var(--accent-soft);border-color:var(--accent);}100%{background:var(--surface);border-color:var(--line);}}

footer{border-top:1px solid var(--line);color:var(--faint);font-size:12.5px;padding:22px 0 44px;margin-top:24px;}
footer a{color:var(--muted);}
footer a:hover{color:var(--accent);}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}html{scroll-behavior:auto}}
</style>
</head>
<body>
<header class="top"><div class="hbar">
  <div class="brand"><span class="eyebrow">Local LLM Benchmark</span><h1>Лучшие локальные модели для вашего GPU</h1></div>
  <nav class="tabs" role="tablist" aria-label="Разделы">
    <button type="button" role="tab" data-tab="results" aria-selected="true" aria-controls="tab-results">Результаты</button>
    <button type="button" role="tab" data-tab="tests" aria-selected="false" aria-controls="tab-tests">Описание тестов</button>
  </nav>
  <div class="spacer"></div>
  <button class="tog" id="tt" type="button">Тема</button>
</div></header>

<main>
  <section id="tab-results" class="panel active" role="tabpanel" aria-label="Результаты">
    <div class="pw wide">
      __BANNER__
      <section class="control" aria-label="Фильтр по памяти GPU">
        <div class="lab">Память GPU</div>
        <div class="readout"><span class="gbval" id="gbo">48 GB</span><span class="fit" id="gcnt" role="status" aria-live="polite"></span></div>
        <input type="range" id="gb" min="6" max="48" step="1" value="48" aria-label="Память GPU в гигабайтах"/>
        <div class="ticks"><span>6</span><span>16</span><span>24</span><span>32</span><span>48</span></div>
        <div class="legend">
          <span class="sw"><i class="p"></i>тест пройден</span>
          <span class="sw"><i class="f"></i>не пройден</span>
          <span>число в ячейке — <code>ток/с</code></span>
          <span>клик по <code>№</code> теста — открыть его описание</span>
          <span><code>Ток/зад</code> — медиана выходных токенов на задачу (меньше = экономичнее и быстрее до ответа)</span>
          <span>надстрочно — место в др. бенчах: <code>c</code> кодинг · <code>t</code> текст · <code>r</code> ризонинг</span>
          <span><code>№</code> — место; равные баллы делят группу мест (<code>54–58</code>), внутри группы порядок алфавитный</span>
          <span class="sw"><i class="f tr"></i>красная со сплошной чертой — генерация не закончилась сама: дошла до лимита токенов</span>
          __KINDS__
          <span><code>↑</code> в красной ячейке — базовая попытка не прошла, повтор с увеличенным бюджетом прошёл; в балл не входит</span>
          __LEGEND_EXTRA__
          <span><code>ток/с</code><span class="star">*</span> — __SPEEDMARK__: справочно, на место не влияет; метка <code>1к</code> / <code>2к</code> — на скольких видеокартах шёл прогон (есть только там, где это записано)</span>
        </div>
        <div class="famrow">
          <label class="famsw" title="__FAMTIP__"><input type="checkbox" id="fam" checked/> <span>свернуть семейства</span></label>
          <button type="button" class="fambtn" id="famall" aria-controls="fam">Показать все строки, включая производные</button>
          <span class="famline" id="famnote"></span>
          <span class="famtxt">__FAMTXT__</span>
        </div>
        <div class="srow">
          <input id="q" type="search" placeholder="поиск модели:  qwen*   *coder*   ^gemma" autocomplete="off" spellcheck="false" aria-label="Поиск модели по имени"/>
          <label class="rex"><input type="checkbox" id="rex"/> regex</label>
          <span class="scount" id="scount"></span>
          <span class="shint"><code>*</code> и <code>?</code> — подстановки; без них ищется вхождение. С «regex» — полноценное регулярное выражение.</span>
        </div>
        <details class="meth"><summary>Как считается балл — протокол подсчёта __PROTO__ (с __SINCE__)</summary>
          <ul>
            <li><b>Одна попытка на ячейку.</b> Балл ячейки — базовая попытка модели. Повторный запуск с увеличенным бюджетом токенов показан значком <code>↑</code>, но в балл не входит. Раньше засчитывалась лучшая из попыток, а повтор получала только часть моделей — одни оценивались по одной попытке, другие по двум-трём.</li>
            __LI_CODING__
            <li><b>Места — группами.</b> Модели с равным баллом делят группу мест (<code>54–58</code>): это одна ступень, а не пять разных мест. Внутри группы порядок алфавитный. Скорость ничью не разбивает: она измерялась в разных условиях (одна видеокарта или две, с ускоренным декодированием и без, разные движки) и показана справочно, вместе с размещением на картах там, где оно записано. Поиск по имени только скрывает строки — места от него не меняются.</li>
            <li><b>Не закончено — не то же, что неверно.</b> Черта под красной ячейкой и <code>*N</code> у балла означают, что генерация не остановилась сама. Причин три, и они показаны по-разному: сплошная черта — выдано ровно столько токенов, сколько разрешал лимит; пунктирная — движок сам сообщил об остановке по длине (кончился лимит токенов или окно контекста); точечная — движок оборвал генерацию, не вернув ни счётчика токенов, ни причины (защита от повторов или падение процесса). Ответ, который модель закончила сама, так не помечается, даже если он остановился за несколько токенов до лимита.</li>
            <li><b>Нет сюиты — нет места.</b> Модель, не проходившая сюиту, не получает за неё ноль: в интегральной таблице она показана без места.</li>
            __SAMPLING__
            __METH_EXTRA__
          </ul>
        </details>
      </section>
      __MATS__

      <section class="mx" id="integral">
        <div class="mxh"><h3>Интегральная оценка</h3><span class="mxc" id="icount"></span></div>
        <p class="tlede" style="margin:0 0 4px">
          <b>I = K<sub>c</sub>·F<sub>c</sub> + K<sub>t</sub>·F<sub>t</sub> + K<sub>r</sub>·F<sub>r</sub></b>,
          где F — доля пройденных задач сюиты (кодинг — __NC_BASE__; WTF в I не входит).
          I модели зависит только от её собственных ответов и не меняется, когда в таблицу добавляют или из неё убирают другие модели.
          <b>Место</b> — группа равных: «54–58» значит, что пять моделей с одинаковым I делят места с 54-го по 58-е; внутри группы порядок алфавитный, скорость на место не влияет.
          <b>95% ДИ</b> — интервал для самой оценки I при выбранных весах. Он собран из интервалов Уилсона трёх сюит (__NC__, __NT__ и __NR__ задач) по правилу «квадрат и сумма» (MOVER, Ньюкомб):
          вниз от I откладывается √Σ K²·(F − l)², вверх — √Σ K²·(u − F)², где [l, u] — интервал Уилсона сюиты. Поэтому интервал всегда содержит I, двигается вместе с ползунками,
          а при весе 1 у одной сюиты совпадает с её интервалом Уилсона; сюита с нулевым весом в него не входит.
          Он показывает, насколько точно такой набор задач вообще способен измерить модель: если интервалы двух моделей перекрываются, эти задачи их не различают.
          Ячейки считаются независимыми испытаниями; разброс между повторными прогонами одной и той же модели в интервал не входит.
          Модель, не проходившая сюиту с ненулевым весом, показана внизу без места (<b style="color:var(--fail-ink)">—</b>), а не с нулём; обнулите вес этой сюиты — и модель получит место по остальным.
          Строка с пометкой «вне зачёта» места не получает при любых весах: её условия прогона отличались от условий таблицы.
        </p>
        <div class="wgrid">
          <div class="wcell">
            <div class="wtop"><span class="wname">Кодинг</span><span class="wk" id="wcv">33</span></div>
            <input type="range" id="wc" min="0" max="100" value="33" aria-label="Значимость кодинга, 0-100"/>
            <div class="wraw">K<sub>c</sub> = <b id="kc">0.33</b></div>
          </div>
          <div class="wcell">
            <div class="wtop"><span class="wname">Текст</span><span class="wk" id="wtv">33</span></div>
            <input type="range" id="wt" min="0" max="100" value="33" aria-label="Значимость текста, 0-100"/>
            <div class="wraw">K<sub>t</sub> = <b id="kt">0.33</b></div>
          </div>
          <div class="wcell">
            <div class="wtop"><span class="wname">Ризонинг</span><span class="wk" id="wrv">33</span></div>
            <input type="range" id="wr" min="0" max="100" value="33" aria-label="Значимость ризонинга, 0-100"/>
            <div class="wraw">K<sub>r</sub> = <b id="kr">0.33</b></div>
          </div>
        </div>
        <p class="wnote">Каждый ползунок задаёт свою «значимость» 0–100 и двигается независимо от других.
        K — уже нормированные веса (значимость ÷ сумма значимостей), их сумма всегда 1; если все три обнулить, берутся равные доли.</p>
        <div class="twwrap"><div class="tw"><table aria-label="Интегральная оценка">
          <thead><tr><th scope="col" class="pos" title="Место. Модели с равным I делят группу мест; внутри группы порядок алфавитный">№</th><th scope="col" class="ml">Модель</th><th scope="col">ГБ</th><th scope="col">GPU</th>
            <th scope="col" title="Кодинг: пройдено из __NC__ базовых задач (WTF не входит)">Кодинг</th><th scope="col" title="Текст: пройдено из __NT__">Текст</th><th scope="col" title="Ризонинг: пройдено из __NR__">Ризонинг</th><th scope="col" class="sc">I</th>
            <th scope="col" title="95% интервал для самой оценки I при текущих весах: интервалы Уилсона сюит, объединённые по правилу «квадрат и сумма» (MOVER). Всегда содержит I и меняется вместе с ползунками. Перекрывающиеся интервалы — модели этим набором задач не различаются">95% ДИ для I</th><th scope="col" class="wtfh" title="__WTFTIP__ В I и в место не входит">WTF</th><th scope="col" class="etk spd" title="Средняя скорость генерации по всем оценённым задачам набора, зачтённым и нет. Справочно: на место не влияет и ничью не разбивает. Метка 1к / 2к — на скольких видеокартах шёл прогон, если раннер это записал; без метки размещение не записано">ток/с<span class="star">*</span><span class="cav">__SPEEDMARK__</span></th></tr></thead>
          <tbody id="ibody"></tbody>
        </table></div></div>
        <p class="foot"><span class="star">*</span> <b>ток/с — __SPEEDMARK__</b>: __SPEEDFOOT__</p>
      </section>
    </div>
  </section>

  <section id="tab-tests" class="panel" role="tabpanel" aria-label="Описание тестов">
    <div class="pw">
      __DESCS__
    </div>
  </section>
</main>

<footer><div class="pw wide">Протокол подсчёта __PROTO__ · Обновляется автоматически после каждого прогона бенчмарка · <a href="/benchmark_combined_report.pdf">PDF-версия</a> · locallm.fregene.ai</div></footer>

<script id="mdata" type="application/json">__MODELS__</script>
<script id="fdata" type="application/json">__FAMS__</script>
<script>
const root=document.documentElement,RM=matchMedia('(prefers-reduced-motion:reduce)');
document.getElementById('tt').addEventListener('click',()=>{const s=matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light';const cur=root.getAttribute('data-theme')||s;root.setAttribute('data-theme',cur==='dark'?'light':'dark');});
const tabBtns=Array.prototype.slice.call(document.querySelectorAll('.tabs button'));
const panels={results:document.getElementById('tab-results'),tests:document.getElementById('tab-tests')};
function showTab(name){tabBtns.forEach(b=>b.setAttribute('aria-selected',b.dataset.tab===name?'true':'false'));Object.keys(panels).forEach(k=>panels[k].classList.toggle('active',k===name));}
tabBtns.forEach(b=>b.addEventListener('click',()=>showTab(b.dataset.tab)));
document.querySelector('.tabs').addEventListener('keydown',e=>{
  const i=tabBtns.indexOf(document.activeElement);if(i<0)return;let j=-1;
  if(e.key==='ArrowRight'||e.key==='ArrowDown')j=(i+1)%tabBtns.length;
  else if(e.key==='ArrowLeft'||e.key==='ArrowUp')j=(i-1+tabBtns.length)%tabBtns.length;
  else if(e.key==='Home')j=0;else if(e.key==='End')j=tabBtns.length-1;
  if(j<0)return;e.preventDefault();tabBtns[j].focus();showTab(tabBtns[j].dataset.tab);});
const sl=document.getElementById('gb'),ou=document.getElementById('gbo'),cn=document.getElementById('gcnt');
const MD=JSON.parse(document.getElementById('mdata').textContent);
const qEl=document.getElementById('q'),rexEl=document.getElementById('rex'),scEl=document.getElementById('scount');
const famEl=document.getElementById('fam'),FAMN=JSON.parse(document.getElementById('fdata').textContent);
const famAll=document.getElementById('famall');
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

// cap every matrix at ~20 visible rows; the rest scrolls inside the card
function capHeight(){
  document.querySelectorAll('.tw').forEach(tw=>{
    const th=tw.querySelector('thead'), rows=tw.querySelectorAll('tbody tr:not(.hid)');
    if(!th||!rows.length){ tw.style.maxHeight=''; return; }
    const rh=rows[0].getBoundingClientRect().height||27;
    tw.style.maxHeight=Math.round(th.getBoundingClientRect().height+rh*20+2)+'px';
  });
}

function render(){
  const b=+sl.value; ou.textContent=b+' GB';
  const re=buildMatcher(), collapse=famEl.checked;
  const seen=new Set(),fit=new Set(),shown=new Set();
  // Families collapsed: the places in the matrices (the № column and the superscript places) count
  // every family once, as the integral table below does - see collapsedPos(). Until 2026-12-06 only
  // the integral table recounted and the matrices kept places among all rows, so the two halves of
  // the page disagreed. The text the server built (places among all rows) is kept in data-p0 /
  // data-x0 and put back when the switch is turned off.
  const CP=collapse?{c:collapsedPos(SC.c,FAMK),t:collapsedPos(SC.t,FAMK),r:collapsedPos(SC.r,FAMK)}:null;
  document.querySelectorAll('table[data-suite]').forEach(tbl=>{
    const suite=tbl.dataset.suite;
    const st=Array.prototype.map.call(tbl.querySelectorAll('tr[data-v]'),tr=>{
      const m=tr.dataset.m,xr=tr.querySelector('.xr');
      if(tr.dataset.p0===undefined){ tr.dataset.p0=tr.cells[0].textContent; if(xr) tr.dataset.x0=xr.textContent; }
      // famReps() compares the places among ALL rows (data-p0), whatever is displayed
      const s={tr:tr,f:tr.dataset.f||'',okV:(+tr.dataset.v)<=b,okQ:!re||re.test(nameOf(m)),
               pos:tr.dataset.p0,base:tr.dataset.b==='1'};
      tr.cells[0].textContent=(CP&&CP[suite]&&CP[suite][m])?fmtPos(CP[suite][m]):tr.dataset.p0;
      if(xr) xr.textContent=CP?['c','t','r'].filter(l=>l!==suite&&CP[l][m]).map(l=>l+':'+fmtPos(CP[l][m])).join(', '):tr.dataset.x0;
      seen.add(m); if(s.okV) fit.add(m); if(s.okQ) shown.add(m);
      return s;
    });
    // family collapse: which row stays is decided by famReps() (pure, tested under node)
    const fr=collapse?famReps(st):{rep:{},cnt:{}};
    st.forEach((s,i)=>{
      const mine=collapse&&!!s.f&&fr.rep[s.f]===i;
      s.tr.classList.toggle('dim',!s.okV);
      s.tr.classList.toggle('hid',!s.okQ||(collapse&&!!s.f&&!mine));
      const fb=s.tr.querySelector('.fb');
      if(fb){ const n=mine?fr.cnt[s.f]-1:0;
        fb.textContent=n>0?('+'+n):'';
        fb.title=n>0?('семейство '+(FAMN[s.f]||s.f)+': ещё '+n+' строк свёрнуто, показана лучшая'):''; }
    });
  });
  // the line next to the switch: what "collapsed" means for the places, and - when some rows do not
  // fit the GPU-memory setting - where the matrices and the integral table then count differently
  const fn=document.getElementById('famnote');
  if(fn) fn.textContent=famNote(collapse,fit.size===seen.size);
  // the switch is a visible button as well: it says what a click will do, with the numbers
  if(famAll) famAll.textContent=famButton(collapse,Object.keys(MD).length,FAMHID);
  cn.innerHTML='<b>'+fit.size+'</b> / '+seen.size+' моделей помещаются';
  sl.setAttribute('aria-valuetext',b+' ГБ — '+fit.size+' из '+seen.size+' моделей помещаются');
  scEl.textContent = re ? ('найдено: '+shown.size) : '';
  buildIntegral(b,re);
  capHeight();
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
  // suite at weight 1 it is that suite's Wilson interval. (Until 2026-12-06 this column showed the
  // Wilson interval of the pooled count p/52 - an interval for another quantity: I lay outside it
  // for 7 of 206 models at equal weights.) The Python twin is master_table.integral_interval.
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
  rows.sort((a,b)=>(a.ranked!==b.ranked)?(a.ranked?-1:1):(a.ranked&&a.I!==b.I)?(b.I-a.I):lcmp(a.label,b.label));
  if(collapse){
    // One row per family: its best row; among equally scored rows the family's base model.
    const rep={},size={},names={};
    rows.forEach(r=>{ if(!r.fam) return; size[r.fam]=(size[r.fam]||0)+1; (names[r.fam]=names[r.fam]||[]).push(r.label); const c=rep[r.fam];
      if(!c||(r.ranked&&c.ranked&&r.I===c.I&&r.base&&!c.base)) rep[r.fam]=r; });
    rows=rows.filter(r=>!r.fam||rep[r.fam]===r);
    rows.forEach(r=>{ if(r.fam){ r.hidden=size[r.fam]-1; r.members=names[r.fam].filter(n=>n!==r.label); } });
  }
  // Positions are TIE GROUPS: five models with the same I are all "54–58".
  const R=rows.filter(r=>r.ranked);
  for(let i=0;i<R.length;){ let j=i; while(j+1<R.length&&R[j+1].I===R[i].I) j++;
    for(let x=i;x<=j;x++){ R[x].pos1=i+1; R[x].pos2=j+1; } i=j+1; }
  // The search hides rows, nothing else. A collapsed family stays visible when any of its hidden
  // members matches: the row stands for all of them.
  rows.forEach(r=>{ r.shown=!match||match(r.label)||(r.members||[]).some(match); });
  return {K:K,need:need,rows:rows};
}
// Family collapse in ONE matrix: which row stands for each family. PURE (no DOM) for the same reason.
// rows are best-first: [{f:family id or '', okV:fits the GPU budget, okQ:matches the search,
//                        pos:position text, base:is the family's base model}]
// The representative is the family's first row that matches the search and fits the budget (failing
// that, its first matching row). Among rows of the SAME position group the family's base model is
// preferred: a tie is ordered alphabetically, and "Qwen3.8-27B" should not be hidden behind a
// derivative that merely sorts earlier. -> {rep:{family:row index}, cnt:{family:matching rows}}
function famReps(rows){
  const rep={},cnt={};
  rows.forEach((s,i)=>{
    if(!s.f||!s.okQ) return;
    cnt[s.f]=(cnt[s.f]||0)+1;
    const c=rep[s.f]===undefined?null:rows[rep[s.f]];
    if(!c||(s.okV&&!c.okV)||(s.okV===c.okV&&s.pos===c.pos&&s.pos!=='—'&&s.base&&!c.base)) rep[s.f]=i;
  });
  return {rep:rep,cnt:cnt};
}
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
    if(!f) eq--;                                   // the row itself is one of `solo`
    out[k]=[gt+1,gt+1+eq];
  });
  return out;
}
function fmtPos(p){ return p[0]===p[1]?String(p[0]):(p[0]+'–'+p[1]); }
// The line shown next to the family switch. PURE (no DOM).
//   collapse  the switch is on
//   allFit    every model fits the GPU-memory setting (the slider is at a value nobody exceeds)
// collapsedPos() places a family by its best row whatever the slider says, while the integral table
// counts places among the rows that fit. So with the slider lowered the two can print different
// places for one row: a family whose best row does not fit still stands at that row's place in the
// matrices. That is by design (2.4, 2.10 of the methodology) - and the page has to say it where the
// reader meets it, not only in a tooltip.
function famNote(collapse,allFit){
  if(!collapse) return '';
  const base='семейства свёрнуты: места во всех таблицах считают каждое семейство один раз';
  return allFit?base:base+'. В матрицах семейство стоит по своей лучшей строке, даже если она не помещается в выбранную память; интегральная таблица считает места только среди помещающихся строк, поэтому места в ней и в матрицах сейчас могут различаться';
}
// The label of the button next to the family switch. PURE (no DOM).
//   collapse  the switch is on (the page's default)      all     rows of the page (models)
//   hidden    rows a collapsed table hides: every member of a registered family but one
// It always says what a click will do: show every row, or collapse again.
function famButton(collapse,all,hidden){
  return collapse?('Показать все строки ('+all+'), включая производные ('+hidden+')')
                 :('Свернуть семейства: скрыть производные ('+hidden+')');
}
const WC=document.getElementById('wc'),WT=document.getElementById('wt'),WR=document.getElementById('wr');
function fmtn(x){ return Number.isInteger(x)?String(x):x.toFixed(2).replace(/0+$/,'').replace(/\.$/,''); }
function escH(s){ return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }
function buildIntegral(b,re){
  const body=document.getElementById('ibody'); if(!body) return;
  // eligible = fits the VRAM budget. Positions are counted among the eligible rows ("the best models
  // for this much GPU memory"). The name search does NOT take part: it only hides rows, so the place
  // shown next to a found model is the place it holds, exactly as in the three matrices above.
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
  const tier=v=>v<=8?'t8':v<=16?'t16':v<=24?'t24':v<=32?'t32':v<=48?'t48':'tx';
  const sc=(m,s)=>m[s]?('<td class="num mval'+(res.K[s]>0?'':' off')+'">'+fmtn(m[s][0])+'/'+m[s][1]+'</td>')
                      :'<td class="num miss" title="эту сюиту модель не проходила (или прошла не полностью)">—</td>';
  body.innerHTML = shown.length ? shown.map(r=>{
    const m=MD[r.k];
    const dv=m.dv?('<span class="dv" title="'+escH(m.dv[1])+'">'+escH(m.dv[0])+'</span>'):'';
    const pos=r.ranked?(r.pos1===r.pos2?String(r.pos1):(r.pos1+'–'+r.pos2)):'—';
    const fam=r.hidden?('<span class="fb" title="семейство '+escH(FAMN[r.fam]||r.fam)+': ещё '+r.hidden+' строк свёрнуто, показана лучшая">+'+r.hidden+'</span>'):'';
    const wtf=m.w?(fmtn(m.w[0])+'/'+m.w[2]+(m.w[1]<m.w[2]?' ('+m.w[1]+')':'')):'·';
    // a row registered as unranked: the same badge as in the matrices, with its conditions in the tooltip
    const nrb=m.nr?('<span class="nrb" title="'+escH(m.nr[1])+'">вне зачёта</span>'):'';
    const why=m.nr?escH(m.nr[1]):'нет одной из сюит с ненулевым весом — без места';
    return '<tr data-v="'+r.vram+'" data-m="'+escH(r.k)+'"'+(r.ranked?'':' class="unr"')+'>'+
      '<td class="pos">'+pos+'</td>'+
      '<th scope="row" class="ml">'+escH(r.label)+nrb+fam+'</th>'+
      '<td class="num">'+r.vram+'</td>'+
      '<td><span class="chip '+tier(r.vram)+'">'+(r.vram<=48?(r.vram<=8?8:r.vram<=16?16:r.vram<=24?24:r.vram<=32?32:48):'>48')+'</span></td>'+
      sc(m,'c')+sc(m,'t')+sc(m,'r')+
      (r.ranked
        ? '<td class="ival">'+r.I.toFixed(3)+'<span class="ibar"><i style="width:'+Math.round(r.I*100)+'%"></i></span></td>'+
          // same unit and same rounding as I, so the printed I always lies inside the printed interval
          '<td class="ci">'+r.lo.toFixed(3)+'–'+r.hi.toFixed(3)+'</td>'
        : '<td class="ival miss" title="'+why+'">—</td><td class="ci">—</td>')+
      '<td class="wsc">'+wtf+'</td><td class="etk">'+(m.spd||'·')+dv+'</td></tr>';
  }).join('') : '<tr><td colspan="11" class="nores">Ничего не найдено под текущие фильтры.</td></tr>';
  const nr=res.rows.filter(r=>r.ranked).length, nu=res.rows.length-nr;
  document.getElementById('icount').textContent=nr+' с местом'+(nu?(' · '+nu+' без места'):'')+(re?(' · показано '+shown.length):'');
}
[WC,WT,WR].forEach(w=>w.addEventListener('input',()=>{buildIntegral(+sl.value,buildMatcher());capHeight();}));
qEl.addEventListener('input',render);
rexEl.addEventListener('change',render);
famEl.addEventListener('change',render);
// the button does what the checkbox does - one switch, two handles
if(famAll) famAll.addEventListener('click',()=>{ famEl.checked=!famEl.checked; render(); });
sl.addEventListener('input',render);
addEventListener('resize',capHeight);
render();
function gotoDesc(id){const el=document.getElementById(id);if(!el)return;showTab('tests');
  requestAnimationFrame(()=>{el.scrollIntoView({behavior:RM.matches?'auto':'smooth',block:'center'});
    if(!el.hasAttribute('tabindex'))el.setAttribute('tabindex','-1');el.focus({preventScroll:true});
    el.classList.remove('flash');void el.offsetWidth;el.classList.add('flash');});}
document.querySelectorAll('a.hl').forEach(a=>a.addEventListener('click',function(e){const id=this.getAttribute('href').slice(1);if(document.getElementById(id)){e.preventDefault();gotoDesc(id);}}));
if(location.hash.length>1){const id=location.hash.slice(1);if(/^d-/.test(id)&&document.getElementById(id))setTimeout(()=>gotoDesc(id),60);}
document.querySelectorAll('.twwrap').forEach(function(w){
  const tw=w.querySelector('.tw'),top=w.querySelector('.twtop'),inner=w.querySelector('.twtop-in');
  function fades(){const over=tw.scrollWidth>tw.clientWidth+2;
    w.classList.toggle('has-scroll',over);
    w.classList.toggle('sl',tw.scrollLeft>4);
    w.classList.toggle('sr',over&&tw.scrollLeft+tw.clientWidth<tw.scrollWidth-4);}
  function sizeTop(){if(inner)inner.style.width=tw.scrollWidth+'px';fades();}
  let lock=false;
  tw.addEventListener('scroll',function(){if(!lock&&top){lock=true;top.scrollLeft=tw.scrollLeft;lock=false;}fades();},{passive:true});
  if(top)top.addEventListener('scroll',function(){if(lock)return;lock=true;tw.scrollLeft=top.scrollLeft;lock=false;},{passive:true});
  window.addEventListener('resize',sizeTop);sizeTop();});
</script>
</body>
</html>"""
DTAB = [("coding", "Кодинг", "%s в балле (30 базовых + 2 «длинный контекст») и отдельно задачи финала мирового тура AtCoder "
                              "(WTF-2026: в счёт идут %s; в балл не входят)" % (ru_n(NC, "задача", "задачи", "задач"), wtf_what()), c_order, c_ann),
        ("text", "Текст", ru_n(NT, "тест", "теста", "тестов"), t_cols, t_ann),
        ("reason", "Ризонинг", "%s (процедурно сгенерированы)" % ru_n(NR, "оригинальный тест", "оригинальных теста", "оригинальных тестов"), r_cols, r_ann)]
dparts = ['<p class="tlede">Каждый тест — короткая формулировка задачи. Нажмите «Подробнее…», чтобы увидеть '
          'полную постановку, правильный ответ и способ проверки код-грейдером (без участия LLM-судьи). '
          'Номера тестов в таблице результатов ведут прямо сюда.</p>']
for key, label, note, order, ann in DTAB:
    dparts.append('<section class="tsuite"><h3 class="tsh">%s <span class="tsn">%s</span></h3>' % (esc(label), esc(note)))
    for tid in order:
        d = TESTDESC[key].get(tid)
        if not d:
            continue
        badge = esc(short_cols([tid])[0])
        # an annulled test says so on its card, with the reason from its definition
        annp = ('<p class="brief annp"><b>%s</b></p>' % esc(ann_line(ann[tid]))) if tid in ann else ""
        dparts.append(
            '<article class="test" id="d-%s-%s">'
            '<div class="thd"><span class="colbadge">%s</span><span class="tid">%s</span><span class="ttl">%s</span></div>'
            '%s<p class="brief">%s</p>'
            '<details><summary>Подробнее…</summary><div class="detail">'
            '<div class="row"><span class="lab">Задача</span>%s</div>'
            '<div class="row"><span class="lab">Правильный ответ</span>%s</div>'
            '<div class="row"><span class="lab">Проверка</span>%s</div>'
            '</div></details></article>'
            % (key, tid, badge, esc(tid), esc(d["title"]), annp, esc(d["brief"]),
               esc(d["full"]), esc(d["answer"]), esc(d["grading"])))
    dparts.append('</section>')
descs_html = "".join(dparts)
# The token cap is explained always; the two rarer kinds only when the page holds such a cell.
KINDS_ON_PAGE = {k for _, lst in SUITES for r in lst for c in r["cells"].values() for k in kinds_of(c)}
KIND_LEGEND = {"length": '<span class="sw"><i class="f tl"></i>с пунктирной чертой — движок остановил генерацию по длине '
                         '(исчерпан бюджет токенов или окно контекста)</span>',
               "aborted": '<span class="sw"><i class="f ta"></i>с точечной чертой — движок оборвал генерацию: текст есть, '
                          'но нет ни счётчика токенов, ни причины остановки (защита от повторов или падение раннера)</span>'}
KINDS_LEGEND = "".join(KIND_LEGEND[k] for k in ("length", "aborted") if k in KINDS_ON_PAGE)

# ---- legend lines that depend on what the page holds
# cells whose scored generation used more tokens than the table's budget: (label, test column, passed)
OVER = [(r["label"], short_cols([t])[0], c["f"] >= 1) for l, lst in SUITES for r in lst
        for t, c in r["cells"].items() if c.get("ob") and t in SCORED_IDS[l]]
WTF_COLS_RU = ("столбцы <code>%s</code>–<code>%s</code> и <code>WTF</code>" % (short_cols(w_cols)[0], short_cols(w_cols)[-1])) if len(w_cols) > 1 else "столбец <code>WTF</code>"
_legend = []
if w_cols:
    _legend.append('<span>%s — финал WTF-2026: отдельный счёт (пройдено/%d), в балл кодинга и в интегральную оценку не входит</span>' % (WTF_COLS_RU, NW))
if any(ANN.values()):
    _legend.append('<span>зачёркнутый столбец и серые ячейки — аннулированная задача, она не входит ни в один счёт: %s</span>' % esc(_ann_all))
if OVER:
    _legend.append('<span><span class="obm">+</span> в углу ячейки — генерация заняла больше токенов, чем бюджет таблицы на задачу (%s): '
                   'эта ячейка получена с бюджетом больше табличного</span>' % BUDGET_RU)
if any(k in UNRANKED for k in EXC_ON_PAGE):
    _legend.append('<span><span class="nrb">вне зачёта</span> — строка показана с баллом, но без места и вне групп равных: '
                   'её условия прогона отличались (в подсказке у пометки)</span>')
LEGEND_EXTRA = "".join(_legend)

# ---- the family switch: tooltip, and the sentence printed next to it (question 12 of the third report)
FAM_TIP = ("Семейство — одна исходная модель и её производные: файнтюны, аблитерации, слияния, перепаковки и кванты. "
           "Сворачиваются только семейства, у которых база подтверждена в реестре (models_meta.json): производная, чья база там "
           "не подтверждена, остаётся отдельной строкой. Пока семейства свёрнуты (так по умолчанию), в каждой таблице от семейства "
           "остаётся одна строка — лучшая (при равном балле — сама исходная модель). Баллы от этого не меняются. Места "
           "пересчитываются во всех таблицах: каждое семейство считается один раз, своей лучшей строкой — и в интегральной "
           "таблице, и в номере места (№) и надстрочных местах трёх матриц. В матрицах семейство стоит по лучшей строке, даже "
           "если она не помещается в выбранную память; интегральная таблица считает места только среди помещающихся строк, "
           "поэтому при уменьшенном ползунке памяти места в ней и в матрицах могут различаться. Если показать все строки, "
           "места считаются по всем строкам.")
FAM_TXT = ("Свёрнуты только семейства с базой, подтверждённой в реестре: от каждого показана одна, лучшая строка. "
           "При одной генерации на ячейку разница в 1–3 задачи между базовой моделью и её производной — шум: "
           "вывода о пользе или вреде дообучения из неё не следует.")

LI_CODING = ("<li><b>Кодинг — %s.</b> Задачи финала AtCoder (WTF) получала только часть моделей. У них отдельный счёт (в счёт идут %s); "
             "в балл, место и интегральную оценку они не входят.</li>" % (ru_n(NC, "задача", "задачи", "задач"), wtf_what()))
_meth = ["<li><b>Семейства свёрнуты по умолчанию.</b> " + FAM_TXT + " Кнопка «Показать все строки» возвращает каждую производную отдельной строкой.</li>"]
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

def banner_html():
    """The banner above the tables (question 10 of the third report). The numbers of the second
    item sit in data attributes as well, so that a test can compare them with the page's data."""
    one, two, three = BANNER
    tops = []
    for l in ("c", "t", "r"):
        g = TOP[l]
        if g:
            tops.append('%s — <span class="n" data-top="%s" data-n="%d" data-nfam="%d" data-score="%s">%s</span> с %s%s'
                        % (SUITE_RU[l], l, g["n"], g["nfam"], g["score"], ru_n(g["n"], "модель", "модели", "моделей"), g["score"],
                           (" (%d, если считать каждое семейство один раз)" % g["nfam"]) if g["nfam"] != g["n"] else ""))
    two_html = "Верхнюю группу делят: " + "; ".join(tops) + ". Этот набор задач модели внутри группы не различает."
    return ('<section class="banner" role="note" aria-label="Что это за таблицы" data-v2runs="%d">'
            '<h2>Что это за таблицы</h2><ol><li>%s</li><li>%s</li><li>%s</li></ol></section>'
            % (len(V2_RESULTS), esc(one), two_html, esc(three)))

# What identifies this build: the protocol version, the grading run of the coding cells and the
# fingerprints of the three graders. Two pages built under different rules or from different
# grading runs carry different stamps; publish.ps1 compares the stamp of the page the site serves
# with the stamp of the file it copied there.
BUILD_STAMP = "protocol=%s; cells=%s; coding=%s; text=%s; reason=%s" % (
    PROTO, CELLS_BLOB.get("generated"), str(CELLS_BLOB.get("grader"))[:12],
    MT.grader_fingerprint("grader_text", MT.code_dirs(ARGS.code_dir))[:12],
    MT.grader_fingerprint("grader_reason", MT.code_dirs(ARGS.code_dir))[:12])

_page = os.path.join(OUT, "benchmark_combined.html")
_subst = [("__MATS__", mats), ("__DESCS__", descs_html), ("__MODELS__", models_json),
          ("__BANNER__", banner_html()),
          ("__KINDS__", KINDS_LEGEND), ("__LEGEND_EXTRA__", LEGEND_EXTRA),
          ("__SAMPLING__", SAMPLING_NOTE), ("__METH_EXTRA__", METH_EXTRA), ("__LI_CODING__", LI_CODING),
          ("__FAMTIP__", attr(FAM_TIP)), ("__FAMTXT__", esc(FAM_TXT)),
          ("__SPEEDMARK__", esc(SPEED_MARK)), ("__SPEEDFOOT__", esc(SPEED_FOOT)),
          ("__WTFTIP__", attr("WTF: пройдено из %s финала AtCoder, которые идут в счёт%s; в скобках — сколько из них было запущено, если не все."
                              % (ru_n(NW, "задачи", "задач", "задач"), (" (" + ann_note("c") + ")") if c_ann else ""))),
          ("__NC_BASE__", ru_n(NC, "базовая задача", "базовые задачи", "базовых задач")),
          ("__NC__", str(NC)), ("__NT__", str(NT)), ("__NR__", str(NR)),
          ("__BUILD__", attr(BUILD_STAMP)),
          # the header of "Как считается балл" and the footer state the version the page was built under
          ("__PROTO__", esc(PROTO)), ("__SINCE__", esc(PROTO_SINCE)),
          ("__FAMS__", fam_json)]
_html = HTML
for _k, _v in _subst:
    _html = _html.replace(_k, _v)
open(_page, "w", encoding="utf-8").write(_html)
print("wrote %s" % _page)
