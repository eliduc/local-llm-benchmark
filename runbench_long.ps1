# Long-context test (~46K-token module bug-fix, bug early vs late) on 4 models via Ollama,
# both GPUs (48GB), num_ctx 80K + Q8 KV-cache + flash attention. temp 0.2 for determinism.
$ErrorActionPreference = "Continue"
$bench   = Join-Path $HOME "bench"
$ollama  = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
$statusF = Join-Path $bench "status_long.json"
$logF    = Join-Path $bench "run_long.log"
$resF    = Join-Path $bench "results_long.jsonl"
Remove-Item $resF -ErrorAction SilentlyContinue
$models = @("gemma4:12b","qwen3.6:27b-q4_K_M","qwen3-coder:30b","qwen3.6:35b-a3b")
$tests  = (Get-Content (Join-Path $bench "tests_longctx.json") -Raw | ConvertFrom-Json).tests
$T0 = Get-Date
function Log($m) { Add-Content $logF ("[{0}] {1}" -f (Get-Date -Format HH:mm:ss), $m) -Encoding utf8 }
function Flush($st) { ($st | ConvertTo-Json -Compress) | Set-Content $statusF -Encoding utf8 }
function Api-Up() { try { $null = Invoke-RestMethod "http://127.0.0.1:11434/api/version" -TimeoutSec 2; return $true } catch { return $false } }
function Smi() { $s=$env:CUDA_VISIBLE_DEVICES; $env:CUDA_VISIBLE_DEVICES=""; try { return (& nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits) } finally { $env:CUDA_VISIBLE_DEVICES=$s } }
function Gpu($d) { $r=Smi; $p=@(); foreach($i in ($d -split ",")){ $row=$r|Where-Object{$_ -match ("^"+$i+",")}|Select-Object -First 1; if($row){$p+=("g{0}={1}MiB" -f $i,(($row -split ",")[1].Trim()))} }; return ($p -join " ") }

# Start ollama on BOTH GPUs with Q8 KV-cache + flash attention
Get-Process -Name "ollama","ollama app","ollama-app","llama-server","ollama_llama_server" -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
$env:CUDA_DEVICE_ORDER="PCI_BUS_ID"; $env:CUDA_VISIBLE_DEVICES="0,1"; $env:OLLAMA_HOST="127.0.0.1:11434"
$env:OLLAMA_MAX_LOADED_MODELS="1"; $env:OLLAMA_FLASH_ATTENTION="1"; $env:OLLAMA_KV_CACHE_TYPE="q8_0"; $env:OLLAMA_KEEP_ALIVE="10m"
Start-Process -FilePath $ollama -ArgumentList "serve" -WindowStyle Hidden -RedirectStandardOutput (Join-Path $bench "serve_out.log") -RedirectStandardError (Join-Path $bench "serve_err.log")
for ($i=0;$i -lt 60;$i++){ if (Api-Up){ break }; Start-Sleep -Seconds 1 }
Log "serve up (both GPUs, q8 KV, flash attn)"

function Free() {
  try { foreach ($lm in (Invoke-RestMethod "http://127.0.0.1:11434/api/ps").models) { $b=@{model=$lm.name;keep_alive=0;prompt=""}|ConvertTo-Json; try{ Invoke-RestMethod "http://127.0.0.1:11434/api/generate" -Method Post -Body $b -ContentType "application/json" -TimeoutSec 60 | Out-Null }catch{} } } catch {}
  for ($i=0;$i -lt 30;$i++){ Start-Sleep 1; $r=Smi; $busy=$false; foreach($idx in 0,1){ $row=$r|Where-Object{$_ -match ("^"+$idx+",")}|Select-Object -First 1; if($row -and ([int]($row -split ",")[1].Trim() -gt 1500)){$busy=$true} }; if(-not $busy){break} }
}

$mi=0
foreach ($model in $models) {
  $mi++
  Flush ([ordered]@{ phase="free"; model=$model; model_idx=$mi; model_total=$models.Count; updated=(Get-Date -Format HH:mm:ss) })
  Free
  Log ("model {0} ({1}/{2}); freed: {3}" -f $model,$mi,$models.Count,(Gpu "0,1"))
  $vram=""
  $ti=0
  foreach ($t in $tests) {
    $ti++
    Flush ([ordered]@{ phase="test"; model=$model; model_idx=$mi; model_total=$models.Count; test_id=$t.id; test_idx=$ti; test_total=$tests.Count; elapsed_min=[math]::Round(((Get-Date)-$T0).TotalMinutes,1); updated=(Get-Date -Format HH:mm:ss) })
    $body = @{ model=$model; prompt=$t.prompt; stream=$false; options=@{ temperature=0.2; num_ctx=81920; num_predict=24000 } } | ConvertTo-Json -Depth 5
    $rec=[ordered]@{ tier="longctx_80K_q8kv"; model=$model; test_id=$t.id; ok_http=$false; tok_s=0; prefill_tok_s=0; prompt_tokens=0; eval_count=0; total_s=0; vram=""; response="" }
    try {
      $r = Invoke-RestMethod "http://127.0.0.1:11434/api/generate" -Method Post -Body $body -ContentType "application/json" -TimeoutSec 1200
      if ($ti -eq 1) { $vram = Gpu "0,1" }
      $rec.ok_http=$true; $rec.response=$r.response; $rec.eval_count=$r.eval_count; $rec.prompt_tokens=$r.prompt_eval_count
      if ($r.eval_duration) { $rec.tok_s=[math]::Round($r.eval_count/($r.eval_duration/1e9),1) }
      if ($r.prompt_eval_duration) { $rec.prefill_tok_s=[math]::Round($r.prompt_eval_count/($r.prompt_eval_duration/1e9),1) }
      $rec.total_s=[math]::Round($r.total_duration/1e9,1); $rec.vram=$vram
    } catch { $rec.response="ERROR: "+$_.Exception.Message; Log ("gen ERROR {0} {1}: {2}" -f $model,$t.id,$_.Exception.Message) }
    ($rec | ConvertTo-Json -Compress -Depth 5) | Add-Content $resF -Encoding utf8
    Log ("done {0} {1} prefill={2}t/s gen={3}t/s ptok={4} evtok={5}" -f $model,$t.id,$rec.prefill_tok_s,$rec.tok_s,$rec.prompt_tokens,$rec.eval_count)
  }
}
Flush ([ordered]@{ phase="done"; total=$models.Count; elapsed_min=[math]::Round(((Get-Date)-$T0).TotalMinutes,1); updated=(Get-Date -Format HH:mm:ss) })
Log "ALL DONE long"
