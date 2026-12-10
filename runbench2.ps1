# Round 2: harder tests on the 10/10 models. (a) 5090-only [fitting models], (b) both GPUs.
# Models are already cached, so no downloads. Separate output files from round 1.
$ErrorActionPreference = "Continue"
$bench   = Join-Path $HOME "bench"
$ollama  = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
$statusF = Join-Path $bench "status2.json"
$logF    = Join-Path $bench "run2.log"
$resF    = Join-Path $bench "results2.jsonl"

$plan = @(
  @{ tier = "5090_32GB"; devices = "1";   models = @("gemma4:12b","qwen3.6:27b-q4_K_M","qwen3-coder:30b") },
  @{ tier = "both_48GB"; devices = "0,1"; models = @("gemma4:12b","qwen3.6:27b-q4_K_M","qwen3-coder:30b","qwen3.6:27b-q8_0","qwen3-coder:30b-a3b-q8_0") }
)
$tests = (Get-Content (Join-Path $bench "tests2.json") -Raw | ConvertFrom-Json).tests
$T0 = Get-Date

# Resume support keyed on tier+model (a model runs in BOTH tiers, so key by both)
$done = @{}
if (Test-Path $resF) {
  $cnt = @{}
  foreach ($ln in (Get-Content $resF -Encoding UTF8)) { if ($ln.Trim()) { try { $o = $ln | ConvertFrom-Json; $k = "$($o.tier)|$($o.model)"; $cnt[$k] = 1 + [int]$cnt[$k] } catch {} } }
  foreach ($k in $cnt.Keys) { if ($cnt[$k] -ge $tests.Count) { $done[$k] = $true } }
}

$state = [ordered]@{ phase="init"; tier=""; model=""; op=""; test_id=""; test_idx=0; test_total=$tests.Count; model_idx=0; model_total=0; tok_s=0; results=0; elapsed_min=0; updated="" }
function Log($m) { Add-Content -Path $logF -Value ("[{0}] {1}" -f (Get-Date -Format "HH:mm:ss"), $m) -Encoding utf8 }
function Flush() { $state.elapsed_min = [math]::Round(((Get-Date)-$T0).TotalMinutes,1); $state.updated=(Get-Date -Format "HH:mm:ss"); ($state | ConvertTo-Json -Compress) | Set-Content -Path $statusF -Encoding utf8 }
function Api-Up() { try { $null = Invoke-RestMethod "http://127.0.0.1:11434/api/version" -TimeoutSec 2; return $true } catch { return $false } }
function Smi() { $s=$env:CUDA_VISIBLE_DEVICES; $env:CUDA_VISIBLE_DEVICES=""; try { return (& nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits) } finally { $env:CUDA_VISIBLE_DEVICES=$s } }
function Gpu-Used($devices) { $rows=Smi; $p=@(); foreach($idx in ($devices -split ",")){ $r=$rows|Where-Object{$_ -match ("^"+$idx+",")}|Select-Object -First 1; if($r){ $p+=("g{0}={1}MiB" -f $idx,(($r -split ",")[1].Trim())) } }; return ($p -join " ") }
function Start-Serve($devices) {
  Get-Process -Name "ollama","ollama app","ollama-app","llama-server","ollama_llama_server" -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep -Seconds 3
  $env:CUDA_DEVICE_ORDER="PCI_BUS_ID"; $env:CUDA_VISIBLE_DEVICES=$devices; $env:OLLAMA_HOST="127.0.0.1:11434"
  $env:OLLAMA_MAX_LOADED_MODELS="1"; $env:OLLAMA_FLASH_ATTENTION="1"; $env:OLLAMA_KEEP_ALIVE="15m"
  Start-Process -FilePath $ollama -ArgumentList "serve" -WindowStyle Hidden -RedirectStandardOutput (Join-Path $bench "serve_out.log") -RedirectStandardError (Join-Path $bench "serve_err.log")
  for ($i=0;$i -lt 60;$i++){ if (Api-Up){ return $true }; Start-Sleep -Seconds 1 }; return $false
}
function Free-VRAM($devices) {
  try { foreach ($lm in (Invoke-RestMethod "http://127.0.0.1:11434/api/ps").models) { $b=@{model=$lm.name;keep_alive=0;prompt=""}|ConvertTo-Json; try{ Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/generate" -Method Post -Body $b -ContentType "application/json" -TimeoutSec 60 | Out-Null }catch{} } } catch {}
  for ($i=0;$i -lt 30;$i++){ Start-Sleep -Seconds 1; $rows=Smi; $busy=$false; foreach($idx in ($devices -split ",")){ $r=$rows|Where-Object{$_ -match ("^"+$idx+",")}|Select-Object -First 1; if($r -and ([int]($r -split ",")[1].Trim() -gt 1500)){ $busy=$true } }; if(-not $busy){ break } }
}
function Run-Gen($model,$prompt) { $body=@{model=$model;prompt=$prompt;stream=$false;options=@{temperature=0.2;num_ctx=20480;num_predict=16000}}|ConvertTo-Json; return Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/generate" -Method Post -Body $body -ContentType "application/json" -TimeoutSec 900 }

Log "START round2"
foreach ($tg in $plan) {
  $state.phase="serve"; $state.tier=$tg.tier; $state.model=""; $state.op="serve devices=$($tg.devices)"; Flush
  Log ("TIER {0} devices={1}" -f $tg.tier,$tg.devices)
  if (-not (Start-Serve $tg.devices)) { Log "serve FAILED $($tg.tier)"; continue }
  $mi=0
  foreach ($model in $tg.models) {
    $mi++; $state.model=$model; $state.model_idx=$mi; $state.model_total=$tg.models.Count
    if ($done["$($tg.tier)|$model"]) { Log "resume-skip $($tg.tier)|$model"; continue }
    $state.phase="free"; $state.op="free VRAM"; Flush; Free-VRAM $tg.devices
    Log ("model {0} ({1}/{2}) tier {3}; freed: {4}" -f $model,$mi,$tg.models.Count,$tg.tier,(Gpu-Used $tg.devices))
    $vram=""; $ti=0
    foreach ($t in $tests) {
      $ti++; $state.phase="test"; $state.op="generate"; $state.test_id=$t.id; $state.test_idx=$ti; Flush
      $rec=[ordered]@{ tier=$tg.tier; model=$model; test_id=$t.id; ok_http=$false; tok_s=0; eval_count=0; total_s=0; vram=""; response="" }
      try {
        $r=Run-Gen $model $t.prompt
        if ($ti -eq 1) { $vram=Gpu-Used $tg.devices }
        $rec.ok_http=$true; $rec.eval_count=$r.eval_count
        $rec.tok_s=if($r.eval_duration){[math]::Round($r.eval_count/($r.eval_duration/1e9),1)}else{0}
        $rec.total_s=[math]::Round($r.total_duration/1e9,1); $rec.vram=$vram; $rec.response=$r.response; $state.tok_s=$rec.tok_s
      } catch { $rec.response="ERROR: "+$_.Exception.Message; Log ("gen ERROR {0} {1}: {2}" -f $model,$t.id,$_.Exception.Message) }
      ($rec | ConvertTo-Json -Compress -Depth 5) | Add-Content -Path $resF -Encoding utf8
      $state.results++; Flush
    }
    Log ("done {0}|{1}; vram@load={2}" -f $tg.tier,$model,$vram)
  }
}
$state.phase="done"; $state.op="complete"; $state.model=""; Flush
Log "ALL DONE round2"
