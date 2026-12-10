# Run all 30 tests on qwen3.6:27b Q6_K via standalone llama.cpp, both GPUs (48GB),
# 128K context, Q8 KV-cache, Qwen-recommended sampling (temp 0.6 / top_p 0.95 / top_k 20).
$ErrorActionPreference = "Continue"
$bench   = Join-Path $HOME "bench"
$srv     = (Get-Content (Join-Path $bench "llamacpp_path.txt") -Raw).Trim()
$gguf    = Join-Path $bench "models\Qwen3.6-27B-Q6_K.gguf"
$statusF = Join-Path $bench "status_lcpp.json"
$logF    = Join-Path $bench "run_lcpp.log"
$resF    = Join-Path $bench "results_lcpp.jsonl"
Remove-Item $resF -ErrorAction SilentlyContinue
$tests = (Get-Content (Join-Path $bench "tests_all.json") -Raw | ConvertFrom-Json).tests
$T0 = Get-Date
$MODEL = "qwen3.6:27b-Q6_K(llama.cpp)"
function Log($m) { Add-Content $logF ("[{0}] {1}" -f (Get-Date -Format HH:mm:ss), $m) -Encoding utf8 }
function Flush($st) { ($st | ConvertTo-Json -Compress) | Set-Content $statusF -Encoding utf8 }

# Free GPUs (kills ollama + any llama-server) then start our llama.cpp server on BOTH GPUs
Get-Process -Name "ollama","ollama app","ollama-app","llama-server","ollama_llama_server" -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
$env:CUDA_DEVICE_ORDER = "PCI_BUS_ID"; $env:CUDA_VISIBLE_DEVICES = "0,1"
$srvArgs = @("-m", $gguf, "--ctx-size", "131072", "--flash-attn", "on",
  "--cache-type-k", "q8_0", "--cache-type-v", "q8_0", "--n-gpu-layers", "99",
  "--host", "127.0.0.1", "--port", "8080", "--temp", "0.6", "--top-p", "0.95",
  "--top-k", "20", "--jinja", "-np", "1")
Start-Process -FilePath $srv -ArgumentList $srvArgs -WindowStyle Hidden `
  -RedirectStandardOutput (Join-Path $bench "lcpp_out.log") -RedirectStandardError (Join-Path $bench "lcpp_err.log")
Log "server starting (Q6_K, 128K, Q8 KV, both GPUs)"
Flush ([ordered]@{ phase = "loading"; model = $MODEL; op = "server start + KV alloc"; updated = (Get-Date -Format HH:mm:ss) })

$up = $false
for ($i = 0; $i -lt 200; $i++) {
  try { $h = Invoke-RestMethod "http://127.0.0.1:8080/health" -TimeoutSec 3; if ($h.status -eq "ok") { $up = $true; break } } catch {}
  Start-Sleep -Seconds 3
}
if (-not $up) { Log "server FAILED to start"; Flush ([ordered]@{ phase = "error"; op = "server failed (see lcpp_err.log)" }); exit 1 }
$smi = (& nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits) -join " | "
Log "server UP; vram(MiB): $smi"

$i = 0
foreach ($t in $tests) {
  $i++
  Flush ([ordered]@{ phase = "test"; model = $MODEL; test_id = $t.id; idx = $i; total = $tests.Count; vram = $smi; elapsed_min = [math]::Round(((Get-Date) - $T0).TotalMinutes, 1); updated = (Get-Date -Format HH:mm:ss) })
  $body = @{ model = "qwen"; messages = @(@{ role = "user"; content = $t.prompt }); temperature = 0.6; top_p = 0.95; top_k = 20; min_p = 0.0; max_tokens = 40960; stream = $false } | ConvertTo-Json -Depth 6
  $rec = [ordered]@{ tier = "llamacpp_Q6K_128K_Q8KV"; model = $MODEL; test_id = $t.id; ok_http = $false; tok_s = 0; eval_count = 0; total_s = 0; vram = $smi; response = "" }
  try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8080/v1/chat/completions" -Method Post -Body $body -ContentType "application/json" -TimeoutSec 1200
    $msg = $r.choices[0].message
    $resp = if ($msg.content) { $msg.content } else { $msg.reasoning_content }
    $rec.ok_http = $true
    $rec.response = $resp
    $rec.eval_count = $r.usage.completion_tokens
    if ($r.timings) {
      if ($r.timings.predicted_per_second) { $rec.tok_s = [math]::Round($r.timings.predicted_per_second, 1) }
      $rec.total_s = [math]::Round((($r.timings.prompt_ms + $r.timings.predicted_ms) / 1000), 1)
    }
  } catch { $rec.response = "ERROR: " + $_.Exception.Message; Log ("gen ERROR {0}: {1}" -f $t.id, $_.Exception.Message) }
  ($rec | ConvertTo-Json -Compress -Depth 6) | Add-Content $resF -Encoding utf8
  Log ("done {0}/{1} {2} tok/s={3} evtok={4}" -f $i, $tests.Count, $t.id, $rec.tok_s, $rec.eval_count)
}
Flush ([ordered]@{ phase = "done"; model = $MODEL; total = $tests.Count; elapsed_min = [math]::Round(((Get-Date) - $T0).TotalMinutes, 1); updated = (Get-Date -Format HH:mm:ss) })
Log "ALL DONE lcpp"
Get-Process -Name "llama-server" -ErrorAction SilentlyContinue | Stop-Process -Force
