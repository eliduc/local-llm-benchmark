# Fill the last 2 cells: qwen3.6:27b Q6_K long-context (LE/LL) via standalone llama.cpp,
# both GPUs, 128K ctx, Q8 KV. Appends to results_lcpp_long.jsonl (same model name).
$ErrorActionPreference = "Continue"
$bench = Join-Path $HOME "bench"
$srv   = (Get-Content (Join-Path $bench "llamacpp_path.txt") -Raw).Trim()
$gguf  = Join-Path $bench "models\Qwen3.6-27B-Q6_K.gguf"
$resF  = Join-Path $bench "results_lcpp_long.jsonl"
$logF  = Join-Path $bench "run_lcpp_long.log"
Remove-Item $resF -ErrorAction SilentlyContinue
$tests = (Get-Content (Join-Path $bench "tests_longctx.json") -Raw | ConvertFrom-Json).tests
$MODEL = "qwen3.6:27b-Q6_K(llama.cpp)"
function Log($m) { Add-Content $logF ("[{0}] {1}" -f (Get-Date -Format HH:mm:ss), $m) -Encoding utf8 }

Get-Process -Name "ollama","ollama app","ollama-app","llama-server","ollama_llama_server" -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
$env:CUDA_DEVICE_ORDER = "PCI_BUS_ID"; $env:CUDA_VISIBLE_DEVICES = "0,1"
$srvArgs = @("-m", $gguf, "--ctx-size", "131072", "--flash-attn", "on", "--cache-type-k", "q8_0",
  "--cache-type-v", "q8_0", "--n-gpu-layers", "99", "--host", "127.0.0.1", "--port", "8080",
  "--temp", "0.6", "--top-p", "0.95", "--top-k", "20", "--jinja", "-np", "1")
Start-Process -FilePath $srv -ArgumentList $srvArgs -WindowStyle Hidden `
  -RedirectStandardOutput (Join-Path $bench "lcpp_out.log") -RedirectStandardError (Join-Path $bench "lcpp_err.log")
$up = $false
for ($i = 0; $i -lt 200; $i++) { try { $h = Invoke-RestMethod "http://127.0.0.1:8080/health" -TimeoutSec 3; if ($h.status -eq "ok") { $up = $true; break } } catch {}; Start-Sleep 3 }
if (-not $up) { Log "server FAILED"; exit 1 }
Log "server up"
foreach ($t in $tests) {
  $body = @{ model = "qwen"; messages = @(@{ role = "user"; content = $t.prompt }); temperature = 0.6; top_p = 0.95; top_k = 20; min_p = 0.0; max_tokens = 24000; stream = $false } | ConvertTo-Json -Depth 6
  $rec = [ordered]@{ tier = "lcpp_long"; model = $MODEL; test_id = $t.id; ok_http = $false; tok_s = 0; eval_count = 0; total_s = 0; vram = ""; response = "" }
  try {
    $r = Invoke-RestMethod "http://127.0.0.1:8080/v1/chat/completions" -Method Post -Body $body -ContentType "application/json" -TimeoutSec 1200
    $msg = $r.choices[0].message
    $rec.ok_http = $true; $rec.response = if ($msg.content) { $msg.content } else { $msg.reasoning_content }
    $rec.eval_count = $r.usage.completion_tokens
    if ($r.timings) { if ($r.timings.predicted_per_second) { $rec.tok_s = [math]::Round($r.timings.predicted_per_second, 1) }; $rec.total_s = [math]::Round((($r.timings.prompt_ms + $r.timings.predicted_ms) / 1000), 1) }
  } catch { $rec.response = "ERROR: " + $_.Exception.Message; Log ("ERR {0}: {1}" -f $t.id, $_.Exception.Message) }
  ($rec | ConvertTo-Json -Compress -Depth 6) | Add-Content $resF -Encoding utf8
  Log ("done {0} tok/s={1} evtok={2}" -f $t.id, $rec.tok_s, $rec.eval_count)
}
Log "ALL DONE lcpp_long"
Get-Process -Name "llama-server" -ErrorAction SilentlyContinue | Stop-Process -Force
