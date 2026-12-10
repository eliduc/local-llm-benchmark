# Fill all empty matrix cells: run each model's MISSING tests via Ollama.
# Both GPUs, Q8 KV-cache + flash attn (so long-context fits); per-test context sizing.
# Resumable: skips (model,test) already in results_fill.jsonl.
$ErrorActionPreference = "Continue"
$bench   = Join-Path $HOME "bench"
$ollama  = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
$statusF = Join-Path $bench "status_fill.json"
$logF    = Join-Path $bench "run_fill.log"
$resF    = Join-Path $bench "results_fill.jsonl"

$plan = Get-Content (Join-Path $bench "fillplan.json") -Raw | ConvertFrom-Json
$tmap = @{}
foreach ($tf in @("tests_all.json","tests_longctx.json")) {
  foreach ($t in (Get-Content (Join-Path $bench $tf) -Raw | ConvertFrom-Json).tests) { $tmap[$t.id] = $t }
}
$total = 0; foreach ($p in $plan.PSObject.Properties) { $total += $p.Value.Count }

# Resume set
$done = @{}
if (Test-Path $resF) { foreach ($ln in (Get-Content $resF -Encoding UTF8)) { if ($ln.Trim()) { try { $o = $ln | ConvertFrom-Json; $done["$($o.model)|$($o.test_id)"] = $true } catch {} } } }

$T0 = Get-Date; $n = 0
function Log($m) { Add-Content $logF ("[{0}] {1}" -f (Get-Date -Format HH:mm:ss), $m) -Encoding utf8 }
function Flush($st) { ($st | ConvertTo-Json -Compress) | Set-Content $statusF -Encoding utf8 }
function Api-Up() { try { $null = Invoke-RestMethod "http://127.0.0.1:11434/api/version" -TimeoutSec 2; return $true } catch { return $false } }
function Smi() { $s=$env:CUDA_VISIBLE_DEVICES; $env:CUDA_VISIBLE_DEVICES=""; try { return (& nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits) } finally { $env:CUDA_VISIBLE_DEVICES=$s } }
function Free() {
  try { foreach ($lm in (Invoke-RestMethod "http://127.0.0.1:11434/api/ps").models) { $b=@{model=$lm.name;keep_alive=0;prompt=""}|ConvertTo-Json; try{ Invoke-RestMethod "http://127.0.0.1:11434/api/generate" -Method Post -Body $b -ContentType "application/json" -TimeoutSec 60 | Out-Null }catch{} } } catch {}
  for ($i=0;$i -lt 30;$i++){ Start-Sleep 1; $r=Smi; $busy=$false; foreach($idx in 0,1){ $row=$r|Where-Object{$_ -match ("^"+$idx+",")}|Select-Object -First 1; if($row -and ([int]($row -split ",")[1].Trim() -gt 1500)){$busy=$true} }; if(-not $busy){break} }
}

Get-Process -Name "ollama","ollama app","ollama-app","llama-server","ollama_llama_server" -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
$env:CUDA_DEVICE_ORDER="PCI_BUS_ID"; $env:CUDA_VISIBLE_DEVICES="0,1"; $env:OLLAMA_HOST="127.0.0.1:11434"
$env:OLLAMA_MAX_LOADED_MODELS="1"; $env:OLLAMA_FLASH_ATTENTION="1"; $env:OLLAMA_KV_CACHE_TYPE="q8_0"; $env:OLLAMA_KEEP_ALIVE="10m"
Start-Process -FilePath $ollama -ArgumentList "serve" -WindowStyle Hidden -RedirectStandardOutput (Join-Path $bench "serve_out.log") -RedirectStandardError (Join-Path $bench "serve_err.log")
for ($i=0;$i -lt 60;$i++){ if (Api-Up){ break }; Start-Sleep 1 }
Log "serve up (both GPUs, q8 KV, flash attn). total fills: $total"

foreach ($prop in $plan.PSObject.Properties) {
  $model = $prop.Name; $ids = $prop.Value
  Flush ([ordered]@{ phase="free"; model=$model; done=$n; total=$total; elapsed_min=[math]::Round(((Get-Date)-$T0).TotalMinutes,1); updated=(Get-Date -Format HH:mm:ss) })
  Free
  Log ("model {0}: {1} tests" -f $model, $ids.Count)
  foreach ($id in $ids) {
    if ($done["$model|$id"]) { $n++; continue }
    $t = $tmap[$id]
    if (-not $t) { Log "MISSING test def $id"; continue }
    $nctx = if ($id -like "t_longctx*") { 81920 } else { 24576 }
    $n++
    Flush ([ordered]@{ phase="test"; model=$model; test_id=$id; done=$n; total=$total; nctx=$nctx; elapsed_min=[math]::Round(((Get-Date)-$T0).TotalMinutes,1); updated=(Get-Date -Format HH:mm:ss) })
    $body = @{ model=$model; prompt=$t.prompt; stream=$false; options=@{ temperature=0.2; num_ctx=$nctx; num_predict=20000 } } | ConvertTo-Json -Depth 6
    $rec=[ordered]@{ tier="fill"; model=$model; test_id=$id; ok_http=$false; tok_s=0; eval_count=0; total_s=0; vram=""; response="" }
    try {
      $r = Invoke-RestMethod "http://127.0.0.1:11434/api/generate" -Method Post -Body $body -ContentType "application/json" -TimeoutSec 1000
      $rec.ok_http=$true; $rec.response=$r.response; $rec.eval_count=$r.eval_count
      if ($r.eval_duration) { $rec.tok_s=[math]::Round($r.eval_count/($r.eval_duration/1e9),1) }
      $rec.total_s=[math]::Round($r.total_duration/1e9,1)
    } catch { $rec.response="ERROR: "+$_.Exception.Message; Log ("ERR {0} {1}: {2}" -f $model,$id,$_.Exception.Message) }
    ($rec | ConvertTo-Json -Compress -Depth 6) | Add-Content $resF -Encoding utf8
    Log ("[{0}/{1}] {2} {3} tok/s={4} evtok={5}" -f $n,$total,$model,$id,$rec.tok_s,$rec.eval_count)
  }
}
Flush ([ordered]@{ phase="done"; done=$n; total=$total; elapsed_min=[math]::Round(((Get-Date)-$T0).TotalMinutes,1); updated=(Get-Date -Format HH:mm:ss) })
Log "ALL DONE fill"
