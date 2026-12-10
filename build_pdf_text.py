# RETIRED 2026-12-06 - this script does not run any more. It exits with a message.
#
# Why: it computed or presented scores the pre-audit way. It took the LAST stored row of every cell, called the grader without the row (a generation cut at its
# token cap was graded as a finished answer), and listed equal scores 1..N as if their order were a ranking.
# Nothing calls it: the build pipeline is master_table.py -> build_combined.py, and its output,
# benchmark_text_report.pdf (last written 2026-06-20), has not been rebuilt since.
# Scores are produced in ONE place now (scoring.score_cell through master_table.py; see METHODOLOGY.md).
# The code below the exit is kept only as a record of what the script did; it is unreachable.
import sys
sys.exit("build_pdf_text.py is RETIRED (2026-12-06): it scored the pre-audit way and would print numbers that "
         "disagree with the published table. Use:  python -B master_table.py  then  python -B build_combined.py "
         "[--out-dir DIR]  - the text matrix is part of benchmark_combined_report.pdf. See METHODOLOGY.md.")

# ---------------------------------------------------------------- retired code (unreachable)
# Static colored PDF for the text benchmark: matrix (tok/s cells, green=pass/red=fail),
# weights + loaded-VRAM columns, and a "fits in GPU" tier column (16/24/32/48 GB).
import json, os, sys
from grader_text import grade_one
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily

WIN = r"C:\Windows\Fonts"
pdfmetrics.registerFont(TTFont("AR", os.path.join(WIN, "arial.ttf")))
pdfmetrics.registerFont(TTFont("ARB", os.path.join(WIN, "arialbd.ttf")))
pdfmetrics.registerFont(TTFont("MON", os.path.join(WIN, "consola.ttf")))
registerFontFamily("AR", normal="AR", bold="ARB")

BENCH = os.path.dirname(os.path.abspath(__file__))
tests = json.load(open(os.path.join(BENCH, "tests_text.json"), encoding="utf-8"))["tests"]
order = [t["id"] for t in tests]
tmeta = {t["id"]: t for t in tests}
SHORT = {"t01_sentiment": "t1", "t02_extract_fields": "t2", "t03_intent": "t3", "t04_format_rules": "t4",
         "t05_multihop_qa": "t5", "t06_summary": "t6", "t07_ner_roundtrip": "t7", "t08_triples": "t8",
         "t09_needle_longctx": "t9", "t10_redact_structure": "t10"}
DESC = {"t1": "тональность", "t2": "извлечение полей→JSON", "t3": "классификация интента",
        "t4": "следование формату", "t5": "многошаговый QA", "t6": "резюме ≤60 слов",
        "t7": "NER анонимизация↔деанонимизация", "t8": "граф отношений (триплеты)",
        "t9": "длинный контекст (иголка)", "t10": "редакция PII + структура"}
LABEL = {"nemotron3:33b": "nemotron3:33b", "qwen3.6:35b-a3b": "qwen3.6:35b-a3b", "qwen3.5:35b": "qwen3.5:35b",
         "nemotron-3-nano:30b": "nemotron-3-nano:30b", "nemotron-cascade-2:30b": "nemotron-cascade-2:30b",
         "laguna-xs.2:q4_K_M": "laguna-xs.2", "gemma4:31b-it-q4_K_M": "gemma4:31b",
         "glm-4.7-flash:q4_K_M": "glm-4.7-flash", "gemma4:26b-a4b-it-q4_K_M": "gemma4:26b-a4b",
         "qwen3.6:27b-q4_K_M": "qwen3.6:27b", "qwen3.5:27b": "qwen3.5:27b", "granite4.1:30b": "granite4.1:30b",
         "hf.co/LGAI-EXAONE/EXAONE-4.5-33B-GGUF:Q4_K_M": "EXAONE-4.5-33B",
         "gemma4:31b-it-q8_0": "gemma4:31b-q8", "qwen3.6:35b-a3b-q8_0": "qwen3.6:35b-a3b-q8"}
VRAM = {"granite4.1:30b": (17, 19), "qwen3.6:27b-q4_K_M": (18, 18), "qwen3.5:27b": (17, 19),
        "glm-4.7-flash:q4_K_M": (19, 19), "gemma4:26b-a4b-it-q4_K_M": (18, 20), "laguna-xs.2:q4_K_M": (22, 21),
        "gemma4:31b-it-q4_K_M": (20, 22), "hf.co/LGAI-EXAONE/EXAONE-4.5-33B-GGUF:Q4_K_M": (20, 22),
        "qwen3.6:35b-a3b": (24, 22), "nemotron-3-nano:30b": (24, 23), "nemotron-cascade-2:30b": (24, 23),
        "qwen3.5:35b": (24, 26), "nemotron3:33b": (28, 30),
        "gemma4:31b-it-q8_0": (33, 35), "qwen3.6:35b-a3b-q8_0": (37, 39)}
TIERS = [16, 24, 32, 48]
def fit_tier(v):
    for t in TIERS:
        if v <= t:
            return t
    return 0

results_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BENCH, "results_text.jsonl")
by_model = {}
with open(results_path, encoding="utf-8-sig") as f:
    for line in f:
        line = line.strip()
        if line:
            try:
                r = json.loads(line)
            except Exception:
                continue
            by_model.setdefault(r.get("model"), {})[r.get("test_id")] = r

rows = []
for m, res in by_model.items():
    cells, npass, toks = [], 0, []
    for tid in order:
        if tid in res:
            p, _ = grade_one(tmeta[tid], res[tid].get("response", ""))
            ts = round(res[tid].get("tok_s") or 0)
            if p:
                npass += 1
            if ts:
                toks.append(ts)
            cells.append((p, ts))
        else:
            cells.append(None)
    w, l = VRAM.get(m, (0, 0))
    rows.append({"name": LABEL.get(m, m), "w": w, "v": l, "score": npass,
                 "avg": round(sum(toks) / len(toks)) if toks else 0, "cells": cells})
rows.sort(key=lambda r: (-r["score"], r["v"]))

GREEN = colors.HexColor("#c8e6c9"); GREEN_T = colors.HexColor("#1b5e20")
RED = colors.HexColor("#ffcdd2"); RED_T = colors.HexColor("#b71c1c")
TIERC = {16: colors.HexColor("#c8e6c9"), 24: colors.HexColor("#dcedc8"),
         32: colors.HexColor("#fff9c4"), 48: colors.HexColor("#ffe0b2"), 0: colors.HexColor("#ffcdd2")}
HEADBG = colors.HexColor("#37474f")

hdr = ["Модель", "вес", "VRAM", "GPU"] + [SHORT[t] for t in order] + ["Балл", "т/с"]
data = [hdr]
for r in rows:
    ft = fit_tier(r["v"])
    row = [r["name"], str(r["w"]), str(r["v"]), (str(ft) if ft else ">48")]
    for c in r["cells"]:
        row.append("-" if c is None else str(c[1]))
    row.append("%d/10" % r["score"]); row.append(str(r["avg"]))
    data.append(row)

ncol = len(hdr)
tw = [120, 24, 28, 30] + [32] * 10 + [34, 28]
st = [
    ("FONT", (0, 0), (-1, 0), "ARB", 8), ("FONT", (0, 1), (-1, -1), "AR", 8),
    ("FONT", (4, 1), (13, -1), "MON", 8), ("FONT", (1, 1), (3, -1), "MON", 8),
    ("BACKGROUND", (0, 0), (-1, 0), HEADBG), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("ALIGN", (1, 0), (-1, -1), "CENTER"), ("ALIGN", (0, 0), (0, -1), "LEFT"),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b0bec5")),
    ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ("ROWBACKGROUNDS", (0, 1), (0, -1), [colors.white, colors.HexColor("#f5f5f5")]),
]
for i, r in enumerate(rows, start=1):
    ft = fit_tier(r["v"])
    st.append(("BACKGROUND", (3, i), (3, i), TIERC.get(ft, TIERC[0])))
    for j, c in enumerate(r["cells"]):
        col = 4 + j
        if c is None:
            continue
        st.append(("BACKGROUND", (col, i), (col, i), GREEN if c[0] else RED))
        st.append(("TEXTCOLOR", (col, i), (col, i), GREEN_T if c[0] else RED_T))

styles = getSampleStyleSheet()
H = ParagraphStyle("H", parent=styles["Title"], fontName="ARB", fontSize=15)
P = ParagraphStyle("P", parent=styles["Normal"], fontName="AR", fontSize=8.5, leading=11)
PS = ParagraphStyle("PS", parent=styles["Normal"], fontName="AR", fontSize=7.5, leading=10)

doc = SimpleDocTemplate(os.path.join(BENCH, "benchmark_text_report.pdf"), pagesize=landscape(A4),
                        leftMargin=14 * mm, rightMargin=14 * mm, topMargin=12 * mm, bottomMargin=12 * mm)
story = [Paragraph("Текстовый бенчмарк LLM — 13 моделей × 10 тестов", H), Spacer(1, 4)]
story.append(Paragraph("Open-weight модели для работы с текстом (выпущены после 01.03.2026, влезают в 48 ГБ). "
                       "Все тесты оцениваются кодом. Цвет ячейки: <font color='#1b5e20'>зелёный = пройден</font>, "
                       "<font color='#b71c1c'>красный = провален</font>; число в ячейке — скорость, ток/с. "
                       "Колонка «GPU» = минимальный объём видеопамяти (вес+KV), куда помещается модель.", P))
story.append(Spacer(1, 6))
t = Table(data, colWidths=tw, repeatRows=1)
t.setStyle(TableStyle(st))
story.append(t)
story.append(Spacer(1, 8))
story.append(Paragraph("Тесты (по возрастанию сложности): " + "; ".join("%s — %s" % (k, DESC[k]) for k in
             ["t1", "t2", "t3", "t4", "t5", "t6", "t7", "t8", "t9", "t10"]) + ".", PS))
story.append(Paragraph("Колонка «GPU»: цвет порога — 16 / 24 / 32 / 48 ГБ (зелёный→оранжевый). "
                       "VRAM для уже измеренных моделей точная, для остальных — оценка (вес Q4 + KV-кэш Q8 при 20K контекста).", PS))
doc.build(story)
print("wrote benchmark_text_report.pdf with", len(rows), "rows")
