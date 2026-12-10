# RETIRED 2026-12-06 - this script does not run any more. It exits with a message.
#
# Why: it computed or presented scores the pre-audit way. It took the LAST stored row of every cell (so a larger-budget retry replaced the base attempt), called the
# grader without the row (a generation cut at its token cap was graded as a finished answer), scored a
# model that never ran a test as 0 for it, knew the VRAM of 15 models and gave every other model 0 GB,
# and ordered equal scores by VRAM as if that were a ranking.
# Nothing calls it: the build pipeline is master_table.py -> build_combined.py, and its output,
# benchmark_reason_dashboard.html / benchmark_reason_data.json (last written 2026-06-20), has not been rebuilt since.
# Scores are produced in ONE place now (scoring.score_cell through master_table.py; see METHODOLOGY.md).
# The code below the exit is kept only as a record of what the script did; it is unreachable.
import sys
sys.exit("build_dashboard_reason.py is RETIRED (2026-12-06): it scored the pre-audit way and would print numbers that "
         "disagree with the published table. Use:  python -B master_table.py  then  python -B build_combined.py "
         "[--out-dir DIR]  - the reasoning matrix is part of benchmark_combined.html. See METHODOLOGY.md.")

# ---------------------------------------------------------------- retired code (unreachable)
# Interactive HTML dashboard for the reasoning-v3 benchmark (GPU-memory slider + colored pass/fail cells).
# Reads results_reason3.jsonl (grader takes LAST row per cell, so reason3_big re-runs supersede truncated ones).
import json, os, sys
from grader_reason import grade_one

BENCH = os.path.dirname(os.path.abspath(__file__))
tests = json.load(open(os.path.join(BENCH, "tests_reason3.json"), encoding="utf-8"))["tests"]
order = [t["id"] for t in tests]
tmeta = {t["id"]: t for t in tests}
TIPS = {"t01": "арифметика", "t02": "система ур-ний", "t03": "3-множества", "t04": "посл. 3 цифры",
        "t05": "Байес", "t06": "КТО (CRT)", "t07": "подсчёт ⚑", "t08": "лог-сетка 4×3",
        "t09": "рыцари×5", "t10": "зебра 4×4"}
LABEL = {
    "nemotron-cascade-2:30b": "nemotron-cascade-2", "qwen3.6:35b-a3b": "qwen3.6:35b-a3b",
    "qwen3.6:35b-a3b-q8_0": "qwen3.6:35b-a3b-q8", "gemma4:31b-it-q4_K_M": "gemma4:31b",
    "gemma4:31b-it-q8_0": "gemma4:31b-q8", "glm-4.7-flash:q4_K_M": "glm-4.7-flash",
    "gemma4:26b-a4b-it-q4_K_M": "gemma4:26b-a4b", "qwen3.6:27b-q4_K_M": "qwen3.6:27b",
    "gemma4:e4b-it-q4_K_M": "gemma4:e4b", "gemma4:12b-it-q4_K_M": "gemma4:12b",
    "gemma4:e2b-it-q4_K_M": "gemma4:e2b", "lfm2.5:8b-a1b-q4_K_M": "lfm2.5:8b",
    "hf.co/unsloth/NVIDIA-Nemotron-3-Nano-Omni-30B-A3B-Reasoning-GGUF:UD-Q4_K_XL": "Nemotron-Nano-Omni-Reason",
    "hf.co/LGAI-EXAONE/EXAONE-4.5-33B-GGUF:Q4_K_M": "EXAONE-4.5-33B",
    "hf.co/unsloth/Qwen3.5-9B-GGUF:Q4_K_M": "Qwen3.5-9B",
}
VRAM = {  # loaded GB (estimate)
    "nemotron-cascade-2:30b": 23, "qwen3.6:35b-a3b": 22, "qwen3.6:35b-a3b-q8_0": 39,
    "gemma4:31b-it-q4_K_M": 22, "gemma4:31b-it-q8_0": 35, "glm-4.7-flash:q4_K_M": 19,
    "gemma4:26b-a4b-it-q4_K_M": 20, "qwen3.6:27b-q4_K_M": 18, "gemma4:e4b-it-q4_K_M": 10,
    "gemma4:12b-it-q4_K_M": 9, "gemma4:e2b-it-q4_K_M": 8, "lfm2.5:8b-a1b-q4_K_M": 7,
    "hf.co/unsloth/NVIDIA-Nemotron-3-Nano-Omni-30B-A3B-Reasoning-GGUF:UD-Q4_K_XL": 25,
    "hf.co/LGAI-EXAONE/EXAONE-4.5-33B-GGUF:Q4_K_M": 22, "hf.co/unsloth/Qwen3.5-9B-GGUF:Q4_K_M": 6,
}

results_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BENCH, "results_reason3.jsonl")
by_model = {}
for line in open(results_path, encoding="utf-8-sig"):
    line = line.strip()
    if not line:
        continue
    try:
        o = json.loads(line)
    except Exception:
        continue
    by_model.setdefault(o.get("model"), {})[o.get("test_id")] = o  # last row wins

rows = []
for m, res in by_model.items():
    cells = []
    npass = 0
    toks = []
    for tid in order:
        if tid in res:
            p, _ = grade_one(tmeta[tid], res[tid].get("response", ""))
            tk = round(res[tid].get("tok_s") or 0)
            big = (res[tid].get("tier") == "reason3_big")
            if p:
                npass += 1
            if tk:
                toks.append(tk)
            cells.append({"p": 1 if p else 0, "t": tk, "big": 1 if big else 0})
        else:
            cells.append({"p": -1, "t": 0, "big": 0})
    rows.append({"n": LABEL.get(m, m), "v": VRAM.get(m, 0),
                 "s": npass, "a": round(sum(toks) / len(toks)) if toks else 0, "c": cells})
rows.sort(key=lambda r: (-r["s"], r["v"]))

DATA = {"cols": order, "tips": [TIPS[t] for t in order], "rows": rows}
HTML = """<h2 class="sr-only">Interactive reasoning-benchmark dashboard: a GPU memory slider highlights which models fit; each cell is green for pass, red for fail, with tokens/sec.</h2>
<div style="padding:1rem 0;">
  <div style="display:flex;align-items:center;gap:12px;margin-bottom:4px;">
    <label for="rb" style="font-size:14px;color:var(--color-text-secondary);white-space:nowrap;"><i class="ti ti-device-sd-card" aria-hidden="true" style="vertical-align:-2px"></i> Память GPU</label>
    <input type="range" id="rb" min="6" max="48" step="1" value="32" style="flex:1;"/>
    <span id="rbo" style="font-size:16px;font-weight:500;min-width:56px;text-align:right;">32 GB</span>
  </div>
  <p id="rcnt" style="font-size:13px;color:var(--color-text-secondary);margin:0 0 12px;"></p>
  <div style="display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:var(--color-text-secondary);margin-bottom:10px;">
    <span><span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:var(--color-background-success);border:0.5px solid var(--color-border-tertiary);vertical-align:-1px"></span> входит</span>
    <span><span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:var(--color-background-success);vertical-align:-1px"></span> верно</span>
    <span><span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:var(--color-background-danger);vertical-align:-1px"></span> неверно</span>
    <span>число = ток/с · <b>*</b> = ре-прогон (большой бюджет)</span>
  </div>
  <div style="overflow-x:auto;">
    <table style="width:100%;border-collapse:collapse;table-layout:fixed;font-size:11px;">
      <colgroup><col style="width:172px"><col style="width:42px"><col span="10" style="width:30px"><col style="width:40px"><col style="width:34px"></colgroup>
      <thead><tr id="rhd" style="color:var(--color-text-secondary);"></tr></thead><tbody id="rtb"></tbody>
    </table>
  </div>
  <p id="rtips" style="font-size:11px;color:var(--color-text-tertiary);margin-top:10px;"></p>
</div>
<script>
const D=__DATA__;
const hd=document.getElementById('rhd');
let hh='<th style="text-align:left;padding:6px 6px;font-weight:500;">Модель</th><th style="text-align:right;padding:6px 4px;font-weight:500;">VRAM</th>';
D.cols.forEach((c,i)=>hh+=`<th style="padding:6px 1px;font-weight:500;" title="${D.tips[i]}">${c.replace('t0','t').replace('t1','t1')}</th>`);
hh+='<th style="text-align:right;padding:6px 3px;font-weight:500;">Σ</th><th style="text-align:right;padding:6px 3px;font-weight:500;">т/с</th>';
hd.innerHTML=hh;
const tb=document.getElementById('rtb');
D.rows.forEach(r=>{
  const tr=document.createElement('tr');tr.dataset.v=r.v;tr.style.borderTop="0.5px solid var(--color-border-tertiary)";
  let h=`<td style="text-align:left;padding:5px 6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;" title="${r.n}">${r.n}</td>`;
  h+=`<td class="vc" style="text-align:right;padding:5px 4px;font-variant-numeric:tabular-nums;border-radius:6px;">${r.v}</td>`;
  r.c.forEach(c=>{
    if(c.p===-1){h+=`<td style="text-align:center;padding:5px 1px;color:var(--color-text-tertiary)">-</td>`;return;}
    const bg=c.p?'var(--color-background-success)':'var(--color-background-danger)';
    const fg=c.p?'var(--color-text-success)':'var(--color-text-danger)';
    h+=`<td style="text-align:center;padding:5px 1px;background:${bg};color:${fg};border-radius:4px;font-variant-numeric:tabular-nums;">${c.t}${c.big?'*':''}</td>`;
  });
  h+=`<td style="text-align:right;padding:5px 3px;font-weight:500;">${r.s}/10</td><td style="text-align:right;padding:5px 3px;color:var(--color-text-secondary);">${r.a}</td>`;
  tr.innerHTML=h;tb.appendChild(tr);
});
const sl=document.getElementById('rb'),ou=document.getElementById('rbo'),cn=document.getElementById('rcnt');
function render(){const b=+sl.value;ou.textContent=b+' GB';let f=0;
  [...tb.children].forEach(tr=>{const ok=(+tr.dataset.v)<=b;if(ok)f++;tr.style.opacity=ok?'1':'0.3';
    const vc=tr.querySelector('.vc');vc.style.background=ok?'var(--color-background-success)':'transparent';vc.style.color=ok?'var(--color-text-success)':'var(--color-text-tertiary)';});
  cn.textContent=f+' из '+D.rows.length+' моделей входят в '+b+' GB (вес + KV).';}
sl.addEventListener('input',render);
document.getElementById('rtips').textContent=D.cols.map((c,i)=>c+' '+D.tips[i]).join(' · ');
render();
</script>"""
open(os.path.join(BENCH, "benchmark_reason_dashboard.html"), "w", encoding="utf-8").write(HTML.replace("__DATA__", json.dumps(DATA, ensure_ascii=False)))
json.dump(DATA, open(os.path.join(BENCH, "benchmark_reason_data.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("wrote benchmark_reason_dashboard.html with", len(rows), "rows")
