# Derive bench_new_reason.ps1 from bench_new_text.ps1 (the two were near-identical before v2 as well:
# `diff` of the pristine pair is 13 hunks). Every replacement must hit exactly the expected count.
import io, sys
src, dst = sys.argv[1], sys.argv[2]
s = io.open(src, encoding="utf-8", newline="").read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:100])
    s = s.replace(a, b)
rep('''# Benchmark ONE (new) TEXT model across all 10 text tests via Ollama, Q8 KV + flash attn.
# Appends to results_text.jsonl (picked up by build_dashboard_text.py / build_pdf_text.py / build_combined.py).
# Usage:  bench_new_text.ps1 -Model <ollama-tag-or-hf.co/...>
''', '''# Benchmark ONE (new) REASONING model across all 10 reasoning-v3 tests via Ollama, Q8 KV.
# Appends tier="reason3" rows to results_reason3.jsonl (build_dashboard_reason.py / build_pdf_reason.py / build_combined.py).
# After this, truncated cells can be re-run with a bigger budget via runbench_retrunc.ps1; those retry rows
# are reported separately and never folded into the score (scoring.py, since its rules of 2026-12-05).
# Usage:  bench_new_reason.ps1 -Model <ollama-tag-or-hf.co/...>
''')
rep('go to results_study_text.jsonl, never to results_text.jsonl', 'go to results_study_reason3.jsonl, never to results_reason3.jsonl', 2)
rep('"status_newtext.json"', '"status_newreason.json"')
rep('"run_newtext.log"', '"run_newreason.log"')
rep('Get-BenchResultsFile $bench "results_text.jsonl" $Sampling', 'Get-BenchResultsFile $bench "results_reason3.jsonl" $Sampling')
rep('(Join-Path $bench "tests_text.json")', '(Join-Path $bench "tests_reason3.json")')
rep('function Ctx-For([string]$id){ $t = $tmap[$id]; if ($t.num_ctx) { return [int]$t.num_ctx } else { return 20480 } }',
    'function Ctx-For([string]$id){ return 24576 }')
rep('-NumPredict 16000 ', '-NumPredict 20000 ')
rep('$rec = [ordered]@{ tier="text"; model=$Model; test_id=$id }', '$rec = [ordered]@{ tier="reason3"; model=$Model; test_id=$id }')
rep('"DRYRUN bench_new_text.ps1  model={0}  suite=text  tier=text  tests={1}"', '"DRYRUN bench_new_reason.ps1  model={0}  suite=reasoning  tier=reason3  tests={1}"')
rep('/api/generate (timeout 1000 s)', '/api/generate (timeout 1200 s)')
rep('-Sampled $sampled -Tier "text" -Model $Model -TestIds $order', '-Sampled $sampled -Tier "reason3" -Model $Model -TestIds $order')
rep('''    # -Devices auto decides per context size (one test carries its own, larger num_ctx). With an explicit
    # list, or when the answer does not change, this is a no-op.''', '''    # -Devices auto decides per context size; every reasoning cell uses 24576, so after the first cell this
    # only acts when a freshly pulled model's size became known or after the fallback.''')
rep('Log (Register-BenchLockOwner $bench ("bench_new_text.ps1 " + $Model))', 'Log (Register-BenchLockOwner $bench ("bench_new_reason.ps1 " + $Model))')
rep('Log "serve up; TEXT model=$Model"', 'Log "serve up; REASONING model=$Model"')
rep('-ContentType "application/json" -TimeoutSec 1000\n', '-ContentType "application/json" -TimeoutSec 1200\n')
rep('''Log (("[{0}/{1}] {2} {3} tok/s={4}" -f $n,$tot,$Model,$id,$rec.tok_s) + $(if''', '''Log (("[{0}/{1}] {2} {3} tok/s={4} evtok={5}" -f $n,$tot,$Model,$id,$rec.tok_s,$rec.eval_count) + $(if''')
rep('''($tot * $Samples) "text" $Sampling''', '''($tot * $Samples) "reasoning" $Sampling''')
rep('Log ("ALL DONE newtext $Model" + ', 'Log ("ALL DONE newreason $Model" + ')
for bad in ("newtext", "results_text", "tests_text", 'tier="text"', "bench_new_text", "study_text", '"text"'):
    assert bad not in s, bad
io.open(dst, "w", encoding="utf-8", newline="").write(s)
print("written", dst, len(s))
