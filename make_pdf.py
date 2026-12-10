# RETIRED 2026-12-06 - this script does not run any more. It exits with a message.
#
# Why: it computed or presented scores the pre-audit way. It printed master_matrix.csv under a fixed June header ("12 models x 32 tests", a hand-written verdict
# naming a champion). The CSV now has 37 test columns (the 5 WTF tasks) and 220 models, so the column
# groups no longer line up; and the CSV is written even when the grader crashed on a row, which this
# script could not notice.
# Nothing calls it: the build pipeline is master_table.py -> build_combined.py, and its output,
# benchmark_results_full.pdf (last written 2026-06-19), has not been rebuilt since.
# Scores are produced in ONE place now (scoring.score_cell through master_table.py; see METHODOLOGY.md).
# The code below the exit is kept only as a record of what the script did; it is unreachable.
import sys
sys.exit("make_pdf.py is RETIRED (2026-12-06): it scored the pre-audit way and would print numbers that "
         "disagree with the published table. Use:  python -B master_table.py  then  python -B build_combined.py "
         "[--out-dir DIR]  - the coding matrix is part of benchmark_combined_report.pdf (and of the legacy build_report.py PDF). See METHODOLOGY.md.")

# ---------------------------------------------------------------- retired code (unreachable)
import csv, re
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

rows = list(csv.reader(open("master_matrix.csv", encoding="utf-8")))
header, data_rows = rows[0], rows[1:]
test_ids = header[1:-2]

def code(t):
    if "longctx_early" in t: return "LE"
    if "longctx_late" in t: return "LL"
    m = re.match(r"t(\d+)", t); return m.group(1) if m else t
codes = [code(t) for t in test_ids]

GREEN = colors.HexColor("#2e7d32"); RED = colors.HexColor("#c62828"); GRAY = colors.HexColor("#eceff1")
HEAD = colors.HexColor("#263238"); GROUP = colors.HexColor("#455a64")

# group header row (which round each block of columns belongs to)
groups = [("01-10  general", 10), ("11-15 harder", 5), ("16-20 hard-algo", 5),
          ("21-25 agentic", 5), ("26-30 hardest", 5), ("long-ctx", 2)]
grp_row = [""]
for label, n in groups:
    grp_row += [label] + [""] * (n - 1)
grp_row += [""]

tbl = [grp_row, ["Model"] + codes + ["Score"]]
style_cmds = []
for ri, row in enumerate(data_rows, start=2):
    model, cells, score = row[0], row[1:1 + len(test_ids)], row[-2]
    out = [model]
    for ci, v in enumerate(cells, start=1):
        if v == "1": out.append("P"); style_cmds += [("BACKGROUND", (ci, ri), (ci, ri), GREEN), ("TEXTCOLOR", (ci, ri), (ci, ri), colors.white)]
        elif v == "0": out.append("F"); style_cmds += [("BACKGROUND", (ci, ri), (ci, ri), RED), ("TEXTCOLOR", (ci, ri), (ci, ri), colors.white)]
        else: out.append(""); style_cmds.append(("BACKGROUND", (ci, ri), (ci, ri), GRAY))
    out.append(score)
    tbl.append(out)

ncols = len(codes)
colw = [44 * mm] + [6.8 * mm] * ncols + [15 * mm]

doc = SimpleDocTemplate("benchmark_results_full.pdf", pagesize=landscape(A4),
                        leftMargin=7 * mm, rightMargin=7 * mm, topMargin=9 * mm, bottomMargin=8 * mm)
ss = getSampleStyleSheet()
H = ParagraphStyle("H", parent=ss["Title"], fontSize=15, spaceAfter=2)
sub = ParagraphStyle("sub", parent=ss["Normal"], fontSize=8, textColor=colors.HexColor("#546e7a"), spaceAfter=6)
note = ParagraphStyle("note", parent=ss["Normal"], fontSize=8, leading=12)

story = [Paragraph("Local-LLM Coding Benchmark — the GPU machine (RTX 5080 + RTX 5090)", H),
         Paragraph("12 models &times; 32 tests &middot; Ollama 0.30.9 / llama.cpp b9721 &middot; graded by executing generated code. "
                   "<b>Green = passed, Red = failed, Gray = not run.</b>", sub)]

t = Table(tbl, colWidths=colw, repeatRows=2)
base = TableStyle([
    ("FONTSIZE", (0, 0), (-1, -1), 6),
    ("FONTNAME", (0, 0), (-1, 1), "Helvetica-Bold"),
    ("FONTNAME", (-1, 2), (-1, -1), "Helvetica-Bold"),
    ("ALIGN", (1, 0), (-1, -1), "CENTER"),
    ("ALIGN", (0, 0), (0, -1), "LEFT"),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#b0bec5")),
    ("BACKGROUND", (0, 1), (-1, 1), HEAD), ("TEXTCOLOR", (0, 1), (-1, 1), colors.white),
    ("BACKGROUND", (0, 0), (-1, 0), GROUP), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTSIZE", (0, 0), (-1, 0), 6),
    ("LEFTPADDING", (0, 0), (-1, -1), 1.5), ("RIGHTPADDING", (0, 0), (-1, -1), 1.5),
    ("TOPPADDING", (0, 0), (-1, -1), 1.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.6),
    ("FONTSIZE", (0, 2), (0, -1), 6.5),
])
# span the group labels across their blocks
ci = 1
for label, n in groups:
    base.add("SPAN", (ci, 0), (ci + n - 1, 0)); ci += n
for cmd in style_cmds: base.add(*cmd)
t.setStyle(base)
story += [t, Spacer(1, 8)]

legend = [
    "<b>Test legend.</b> 01 LIS &middot; 02 LRU &middot; 03 debug bsearch &middot; 04 roman &middot; <b>05 CLF log-parse</b> &middot; 06 SQL Nth-salary &middot; 07 rate-limiter &middot; 08 refactor &middot; 09 merge-intervals &middot; 10 HTML clock &middot; "
    "11 regex-DP &middot; <b>12 expr-eval</b> &middot; 13 LFU &middot; 14 median-2-sorted &middot; 15 streak-SQL &middot; 16 min-window &middot; 17 Dijkstra &middot; 18 longest-inc-path &middot; 19 decode-ways &middot; 20 hierarchy-CTE &middot; "
    "21 pricing &middot; 22 graph &middot; 23 leap-year &middot; <b>24 tokenizer</b> &middot; 25 memoize &middot; 26 sudoku &middot; <b>27 skyline</b> &middot; 28 text-justify &middot; 29 max-flow &middot; 30 word-break II &middot; LE/LL long-context (bug early / late, ~54K tokens)",
    "<b>Verdict.</b> qwen3.6:27b-q4_K_M = 32/32 (champion, ~71 t/s, 1 card). qwen3.6:35b-a3b best long-context+speed (2/2 @200). "
    "qwen3-coder:30b fastest (217 t/s) but failed long-context. gemma4:12b strong for 7.6 GB but spirals on hardest/agentic/long. "
    "Q8 &amp; Q6_K gave no accuracy gain over Q4 and ran slower.",
]
for p in legend:
    story.append(Paragraph(p, note)); story.append(Spacer(1, 4))

doc.build(story)
print("wrote benchmark_results_full.pdf")
