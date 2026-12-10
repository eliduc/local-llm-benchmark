# RETIRED 2026-12-06 - this script does not run any more. It exits with a message.
#
# Why: it computed or presented scores the pre-audit way. It took the LAST stored row of every cell, called the grader without the row (a generation cut at its
# token cap was graded as a finished answer), knew the VRAM of the June models only and gave every other
# model 0 GB, and ordered equal scores by VRAM as if that were a ranking.
# Nothing calls it: the build pipeline is master_table.py -> build_combined.py, and its output,
# benchmark_text_dashboard.html / benchmark_text_data.json (last written 2026-06-20), has not been rebuilt since.
# Scores are produced in ONE place now (scoring.score_cell through master_table.py; see METHODOLOGY.md).
# The code below the exit is kept only as a record of what the script did; it is unreachable.
import sys
sys.exit("build_dashboard_text.py is RETIRED (2026-12-06): it scored the pre-audit way and would print numbers that "
         "disagree with the published table. Use:  python -B master_table.py  then  python -B build_combined.py "
         "[--out-dir DIR]  - the text matrix is part of benchmark_combined.html. See METHODOLOGY.md.")

# ---------------------------------------------------------------- retired code (unreachable)
# Build a standalone interactive HTML dashboard for the text benchmark.
# GPU-memory slider highlights models that fit; test cells colored green(pass)/red(fail) with tok/s.
import sys, json, os
from grader_text import grade_one

BENCH = os.path.dirname(os.path.abspath(__file__))
tests = json.load(open(os.path.join(BENCH, "tests_text.json"), encoding="utf-8"))["tests"]
order = [t["id"] for t in tests]
test_meta = {t["id"]: t for t in tests}
short = {  # column header + tooltip
    "t01_sentiment": ("t1", "Тональность"), "t02_extract_fields": ("t2", "Извлечение полей"),
    "t03_intent": ("t3", "Интент"), "t04_format_rules": ("t4", "Формат-ограничения"),
    "t05_multihop_qa": ("t5", "Многошаговый QA"), "t06_summary": ("t6", "Резюме"),
    "t07_ner_roundtrip": ("t7", "NER анон/деанон"), "t08_triples": ("t8", "Триплеты"),
    "t09_needle_longctx": ("t9", "Длинный контекст"), "t10_redact_structure": ("t10", "Редакция PII"),
}

LABEL = {
    "nemotron3:33b": "nemotron3:33b", "qwen3.6:35b-a3b": "qwen3.6:35b-a3b", "qwen3.5:35b": "qwen3.5:35b",
    "nemotron-3-nano:30b": "nemotron-3-nano:30b", "nemotron-cascade-2:30b": "nemotron-cascade-2:30b",
    "laguna-xs.2:q4_K_M": "laguna-xs.2", "gemma4:31b-it-q4_K_M": "gemma4:31b",
    "glm-4.7-flash:q4_K_M": "glm-4.7-flash", "gemma4:26b-a4b-it-q4_K_M": "gemma4:26b-a4b",
    "qwen3.6:27b-q4_K_M": "qwen3.6:27b", "qwen3.5:27b": "qwen3.5:27b", "granite4.1:30b": "granite4.1:30b",
    "hf.co/LGAI-EXAONE/EXAONE-4.5-33B-GGUF:Q4_K_M": "EXAONE-4.5-33B",
    "gemma4:31b-it-q8_0": "gemma4:31b-q8", "qwen3.6:35b-a3b-q8_0": "qwen3.6:35b-a3b-q8",
}
# weights GB, loaded-VRAM GB (estimates; overridden by vram_text.json if present)
VRAM = {
    "granite4.1:30b": (17, 19), "qwen3.6:27b-q4_K_M": (18, 18), "qwen3.5:27b": (17, 19),
    "glm-4.7-flash:q4_K_M": (19, 19), "gemma4:26b-a4b-it-q4_K_M": (18, 20), "laguna-xs.2:q4_K_M": (22, 21),
    "gemma4:31b-it-q4_K_M": (20, 22), "hf.co/LGAI-EXAONE/EXAONE-4.5-33B-GGUF:Q4_K_M": (20, 22),
    "qwen3.6:35b-a3b": (24, 22), "nemotron-3-nano:30b": (24, 23), "nemotron-cascade-2:30b": (24, 23),
    "qwen3.5:35b": (24, 26), "nemotron3:33b": (28, 30),
    "gemma4:31b-it-q8_0": (33, 35), "qwen3.6:35b-a3b-q8_0": (37, 39),
}
vpath = os.path.join(BENCH, "vram_text.json")
if os.path.exists(vpath):
    for k, v in json.load(open(vpath, encoding="utf-8")).items():
        VRAM[k] = (v[0], v[1])

args = [a for a in sys.argv[1:] if not a.startswith("--")]
complete_only = "--complete-only" in sys.argv
results_path = args[0] if args else os.path.join(BENCH, "results_text.jsonl")
by_model = {}
with open(results_path, encoding="utf-8-sig") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        by_model.setdefault(r.get("model"), {})[r.get("test_id")] = r

rows = []
for m, res in by_model.items():
    if complete_only and any(tid not in res for tid in order):
        continue
    cells = []
    npass = 0
    toks = []
    for tid in order:
        if tid in res:
            p, _ = grade_one(test_meta[tid], res[tid].get("response", ""))
            ts = res[tid].get("tok_s") or 0
            if p:
                npass += 1
            if ts:
                toks.append(ts)
            cells.append({"pass": bool(p), "tok": round(ts)})
        else:
            cells.append(None)
    w, l = VRAM.get(m, (0, 0))
    rows.append({"name": LABEL.get(m, m), "weights": w, "vram": l,
                 "score": npass, "avg": round(sum(toks) / len(toks)) if toks else 0, "cells": cells})
rows.sort(key=lambda r: (-r["score"], r["vram"]))

cols = [short[t][0] for t in order]
tips = [short[t][1] for t in order]
data = {"rows": rows, "cols": cols, "tips": tips, "ntests": len(order)}

HTML = """<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Текстовый бенчмарк LLM - GPU fit dashboard</title>
<style>
:root{--bg:#ffffff;--fg:#1a1a1a;--mut:#6b6b6b;--line:#e3e3e0;--ok:#1d9e75;--okbg:#e1f5ee;--bad:#e24b4a;--badbg:#fcebeb;--fitbg:#eaf3de;}
@media(prefers-color-scheme:dark){:root{--bg:#1e1e1e;--fg:#ececec;--mut:#9a9a9a;--line:#3a3a3a;--okbg:#0f3a2c;--badbg:#3a1717;--fitbg:#1f3010;}}
body{font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;background:var(--bg);color:var(--fg);margin:0;padding:24px;line-height:1.5;}
h1{font-size:20px;font-weight:600;margin:0 0 4px;} .sub{color:var(--mut);font-size:13px;margin:0 0 18px;}
.ctl{display:flex;align-items:center;gap:12px;max-width:560px;margin-bottom:6px;}
.ctl label{font-size:14px;color:var(--mut);white-space:nowrap;}
input[type=range]{flex:1;} .out{font-size:16px;font-weight:600;min-width:64px;text-align:right;}
.cnt{font-size:13px;color:var(--mut);margin:0 0 14px;}
.leg{display:flex;gap:16px;flex-wrap:wrap;font-size:12px;color:var(--mut);margin-bottom:12px;}
.sw{display:inline-block;width:11px;height:11px;border-radius:2px;vertical-align:-1px;border:0.5px solid var(--line);}
table{border-collapse:collapse;width:100%;font-size:12px;} th,td{padding:6px 5px;}
th{color:var(--mut);font-weight:500;border-bottom:1px solid var(--line);}
td{border-bottom:0.5px solid var(--line);} .nm{text-align:left;white-space:nowrap;} .num{text-align:right;font-variant-numeric:tabular-nums;}
.c{text-align:center;font-variant-numeric:tabular-nums;border-radius:4px;}
tr.no{opacity:.32;} .vfit{background:var(--fitbg);border-radius:6px;font-weight:600;}
.foot{font-size:11px;color:var(--mut);margin-top:12px;}
</style></head><body>
<h1>Текстовый бенчмарк LLM - что влезает в GPU</h1>
<p class="sub">Open-weight модели (после 01.03.2026, &le;48 ГБ), 10 текстовых тестов. Двигай слайдер памяти GPU - подсвечиваются модели, которые помещаются.</p>
<div class="ctl"><label>Память GPU</label><input id="b" type="range" min="8" max="48" step="1" value="32"><span class="out" id="bo">32 GB</span></div>
<p class="cnt" id="cnt"></p>
<div class="leg">
<span><span class="sw" style="background:var(--fitbg)"></span> влезает</span>
<span><span class="sw" style="background:var(--okbg)"></span> тест пройден (tok/s)</span>
<span><span class="sw" style="background:var(--badbg)"></span> тест провален</span>
<span>число в ячейке = скорость генерации, tok/s</span>
</div>
<table><thead><tr><th class="nm">Модель</th><th class="num">VRAM</th>__COLS__<th class="num">Score</th><th class="num">t/s</th></tr></thead>
<tbody id="tb"></tbody></table>
<p class="foot" id="tips"></p>
<script>
const D = __DATA__;
const tb=document.getElementById('tb');
D.rows.forEach(r=>{
  const tr=document.createElement('tr'); tr.dataset.v=r.vram;
  let h=`<td class="nm">${r.name}</td><td class="num vcell">${r.vram}</td>`;
  r.cells.forEach(c=>{
    if(!c){h+=`<td class="c" style="color:var(--mut)">-</td>`;}
    else{const bg=c.pass?'var(--okbg)':'var(--badbg)';const fg=c.pass?'var(--ok)':'var(--bad)';
      h+=`<td class="c" style="background:${bg};color:${fg}">${c.tok}</td>`;}
  });
  h+=`<td class="num"><b>${r.score}/${D.ntests}</b></td><td class="num" style="color:var(--mut)">${r.avg}</td>`;
  tr.innerHTML=h; tb.appendChild(tr);
});
const b=document.getElementById('b'),bo=document.getElementById('bo'),cnt=document.getElementById('cnt');
function render(){const v=+b.value;bo.textContent=v+' GB';let f=0;
  [...tb.children].forEach(tr=>{const ok=(+tr.dataset.v)<=v;if(ok)f++;tr.classList.toggle('no',!ok);
    const vc=tr.querySelector('.vcell');vc.classList.toggle('vfit',ok);});
  cnt.textContent=f+' из '+D.rows.length+' моделей помещаются в '+v+' GB (вес + KV-кэш).';}
b.addEventListener('input',render);
document.getElementById('tips').textContent=D.cols.map((c,i)=>c+' '+D.tips[i]).join(' · ');
render();
</script></body></html>"""

colhdr = "".join('<th class="num" title="%s">%s</th>' % (tips[i], cols[i]) for i in range(len(cols)))
html = HTML.replace("__COLS__", colhdr).replace("__DATA__", json.dumps(data, ensure_ascii=False))
out = os.path.join(BENCH, "benchmark_text_dashboard.html")
open(out, "w", encoding="utf-8").write(html)
json.dump(data, open(os.path.join(BENCH, "benchmark_text_data.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("wrote", out, "with", len(rows), "model rows")
