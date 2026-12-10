# RETIRED 2026-12-06 - this script does not run any more. It exits with a message.
#
# Why: it computed or presented scores the pre-audit way. It took the LAST stored row of every cell (so a larger-budget retry replaced the base attempt), called the
# grader without the row (a generation cut at its token cap was graded as a finished answer), and listed
# equal scores 1..N as if their order were a ranking.
# Nothing calls it: the build pipeline is master_table.py -> build_combined.py, and its output,
# benchmark_reason_report.pdf (last written 2026-06-20), has not been rebuilt since.
# Scores are produced in ONE place now (scoring.score_cell through master_table.py; see METHODOLOGY.md).
# The code below the exit is kept only as a record of what the script did; it is unreachable.
import sys
sys.exit("build_pdf_reason.py is RETIRED (2026-12-06): it scored the pre-audit way and would print numbers that "
         "disagree with the published table. Use:  python -B master_table.py  then  python -B build_combined.py "
         "[--out-dir DIR]  - the reasoning matrix is part of benchmark_combined_report.pdf. See METHODOLOGY.md.")

# ---------------------------------------------------------------- retired code (unreachable)
# Static colored PDF for the reasoning-v3 benchmark. Cells = tok/s, green=pass/red=fail; "*" = big-budget re-run.
import json, os, sys
from grader_reason import grade_one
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
tests = json.load(open(os.path.join(BENCH, "tests_reason3.json"), encoding="utf-8"))["tests"]
order = [t["id"] for t in tests]
tmeta = {t["id"]: t for t in tests}
SHORT = {t: "t%d" % i for i, t in enumerate(order, 1)}
DESC = {"t1": "арифметика (этапы)", "t2": "система ур-ний", "t3": "вкл-искл, 3 множества",
        "t4": "последние 3 цифры (a^b mod 1000)", "t5": "условная вер-ть (Байес)", "t6": "китайская т. об остатках",
        "t7": "подсчёт с ограничениями [потолок — не взял никто]", "t8": "логическая сетка 4×3",
        "t9": "рыцари/лжецы ×5 (вложенные)", "t10": "зебра-головоломка 4×4"}
LABEL = {
    "nemotron-cascade-2:30b": "nemotron-cascade-2:30b", "qwen3.6:35b-a3b": "qwen3.6:35b-a3b",
    "qwen3.6:35b-a3b-q8_0": "qwen3.6:35b-a3b-q8", "gemma4:31b-it-q4_K_M": "gemma4:31b",
    "gemma4:31b-it-q8_0": "gemma4:31b-q8", "glm-4.7-flash:q4_K_M": "glm-4.7-flash",
    "gemma4:26b-a4b-it-q4_K_M": "gemma4:26b-a4b", "qwen3.6:27b-q4_K_M": "qwen3.6:27b",
    "gemma4:e4b-it-q4_K_M": "gemma4:e4b", "gemma4:12b-it-q4_K_M": "gemma4:12b",
    "gemma4:e2b-it-q4_K_M": "gemma4:e2b", "lfm2.5:8b-a1b-q4_K_M": "lfm2.5:8b",
    "hf.co/unsloth/NVIDIA-Nemotron-3-Nano-Omni-30B-A3B-Reasoning-GGUF:UD-Q4_K_XL": "Nemotron-Nano-Omni-Reason",
    "hf.co/LGAI-EXAONE/EXAONE-4.5-33B-GGUF:Q4_K_M": "EXAONE-4.5-33B",
    "hf.co/unsloth/Qwen3.5-9B-GGUF:Q4_K_M": "Qwen3.5-9B",
}
VRAM = {"nemotron-cascade-2:30b": 23, "qwen3.6:35b-a3b": 22, "qwen3.6:35b-a3b-q8_0": 39,
        "gemma4:31b-it-q4_K_M": 22, "gemma4:31b-it-q8_0": 35, "glm-4.7-flash:q4_K_M": 19,
        "gemma4:26b-a4b-it-q4_K_M": 20, "qwen3.6:27b-q4_K_M": 18, "gemma4:e4b-it-q4_K_M": 10,
        "gemma4:12b-it-q4_K_M": 9, "gemma4:e2b-it-q4_K_M": 8, "lfm2.5:8b-a1b-q4_K_M": 7,
        "hf.co/unsloth/NVIDIA-Nemotron-3-Nano-Omni-30B-A3B-Reasoning-GGUF:UD-Q4_K_XL": 25,
        "hf.co/LGAI-EXAONE/EXAONE-4.5-33B-GGUF:Q4_K_M": 22, "hf.co/unsloth/Qwen3.5-9B-GGUF:Q4_K_M": 6}
TIERS = [16, 24, 32, 48]
def fit_tier(v):
    for t in TIERS:
        if v <= t:
            return t
    return 0

results_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BENCH, "results_reason3.jsonl")
by_model = {}
for line in open(results_path, encoding="utf-8-sig"):
    line = line.strip()
    if line:
        try:
            o = json.loads(line)
        except Exception:
            continue
        by_model.setdefault(o.get("model"), {})[o.get("test_id")] = o

rows = []
for m, res in by_model.items():
    cells, npass, toks = [], 0, []
    for tid in order:
        if tid in res:
            p, _ = grade_one(tmeta[tid], res[tid].get("response", ""))
            ts = round(res[tid].get("tok_s") or 0)
            big = (res[tid].get("tier") == "reason3_big")
            if p:
                npass += 1
            if ts:
                toks.append(ts)
            cells.append((p, ts, big))
        else:
            cells.append(None)
    rows.append({"name": LABEL.get(m, m), "v": VRAM.get(m, 0), "score": npass,
                 "avg": round(sum(toks) / len(toks)) if toks else 0, "cells": cells})
rows.sort(key=lambda r: (-r["score"], r["v"]))

GREEN = colors.HexColor("#c8e6c9"); GREEN_T = colors.HexColor("#1b5e20")
RED = colors.HexColor("#ffcdd2"); RED_T = colors.HexColor("#b71c1c")
TIERC = {16: colors.HexColor("#c8e6c9"), 24: colors.HexColor("#dcedc8"), 32: colors.HexColor("#fff9c4"),
         48: colors.HexColor("#ffe0b2"), 0: colors.HexColor("#ffcdd2")}
HEADBG = colors.HexColor("#37474f")

hdr = ["Модель", "VRAM", "GPU"] + [SHORT[t] for t in order] + ["Балл", "т/с"]
data = [hdr]
for r in rows:
    ft = fit_tier(r["v"])
    row = [r["name"], str(r["v"]), (str(ft) if ft else ">48")]
    for c in r["cells"]:
        row.append("-" if c is None else ("%d%s" % (c[1], "*" if c[2] else "")))
    row.append("%d/10" % r["score"]); row.append(str(r["avg"]))
    data.append(row)

tw = [150, 28, 30] + [34] * 10 + [34, 28]
st = [
    ("FONT", (0, 0), (-1, 0), "ARB", 8), ("FONT", (0, 1), (-1, -1), "AR", 8),
    ("FONT", (3, 1), (12, -1), "MON", 7.5), ("FONT", (1, 1), (2, -1), "MON", 8),
    ("BACKGROUND", (0, 0), (-1, 0), HEADBG), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("ALIGN", (1, 0), (-1, -1), "CENTER"), ("ALIGN", (0, 0), (0, -1), "LEFT"),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b0bec5")),
    ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
]
for i, r in enumerate(rows, start=1):
    st.append(("BACKGROUND", (2, i), (2, i), TIERC.get(fit_tier(r["v"]), TIERC[0])))
    for j, c in enumerate(r["cells"]):
        col = 3 + j
        if c is None:
            continue
        st.append(("BACKGROUND", (col, i), (col, i), GREEN if c[0] else RED))
        st.append(("TEXTCOLOR", (col, i), (col, i), GREEN_T if c[0] else RED_T))

styles = getSampleStyleSheet()
H = ParagraphStyle("H", parent=styles["Title"], fontName="ARB", fontSize=15)
P = ParagraphStyle("P", parent=styles["Normal"], fontName="AR", fontSize=8.5, leading=11)
PS = ParagraphStyle("PS", parent=styles["Normal"], fontName="AR", fontSize=7.5, leading=10)

doc = SimpleDocTemplate(os.path.join(BENCH, "benchmark_reason_report.pdf"), pagesize=landscape(A4),
                        leftMargin=14 * mm, rightMargin=14 * mm, topMargin=12 * mm, bottomMargin=12 * mm)
story = [Paragraph("Reasoning-бенчмарк LLM — оригинальные задачи (математика / логика)", H), Spacer(1, 4)]
story.append(Paragraph("Open-weight reasoning-модели (выпущены после 01.03.2026, ≤48 ГБ). 10 задач по возрастанию сложности, "
                       "сгенерированы процедурно (приватный seed) — модели не могли на них обучаться; ответы проверены кодом. "
                       "<font color='#1b5e20'>зелёный = верно</font>, <font color='#b71c1c'>красный = неверно</font>; число = ток/с; "
                       "<b>*</b> = перепрогон с увеличенным бюджетом токенов (оба GPU). Колонка «GPU» = мин. видеопамять.", P))
story.append(Spacer(1, 6))
t = Table(data, colWidths=tw, repeatRows=1); t.setStyle(TableStyle(st)); story.append(t)
story.append(Spacer(1, 8))
story.append(Paragraph("Задачи: " + "; ".join("%s — %s" % (k, DESC[k]) for k in [SHORT[x] for x in order]) + ".", PS))
doc.build(story)
print("wrote benchmark_reason_report.pdf with", len(rows), "rows")
