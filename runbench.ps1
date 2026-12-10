# Master benchmark runner (runs on the GPU machine in one long-lived session).
# Resumable: skips models already fully tested in results.jsonl.
# Pull is auto-retrying: a 5-min read stall throws -> reconnect -> Ollama resumes
# the partial blob. Per tier: GPU-pinned serve; per model: free VRAM, pull, test.
$ErrorActionPreference = "Continue"
$bench   = Join-Path $HOME "bench"
$ollama  = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
$statusF = Join-Path $bench "status.json"
$logF    = Join-Path $bench "run.log"
$resF    = Join-Path $bench "results.jsonl"

$plan = @(
  @{ tier = "A_16GB"; devices = "0";   models = @("gemma4:12b","qwen2.5-coder:14b") },
  @{ tier = "B_32GB"; devices = "1";   models = @("glm-4.7-flash:q4_K_M","nemotron-3-nano:30b","qwen3.6:35b-a3b","qwen3.6:27b-q4_K_M","qwen3-coder:30b","qwen2.5:32b") },
  @{ tier = "C_48GB"; devices = "0,1"; models = @("glm-4.7-flash:q8_0","qwen3.6:27b-q8_0","qwen3-coder:30b-a3b-q8_0") }
)
$tests = (Get-Content (Join-Path $bench "tests.json") -Raw | ConvertFrom-Json).tests
$T0 = Get-Date

# Resume: models that already have a full set of results are skipped
$doneModels = @()
if (Test-Path $resF) {
  $counts = @{}
  foreach ($ln in (Get-Content $resF -Encoding UTF8)) {
    if (-not $ln.Trim()) { continue }
    try { $o = $ln | ConvertFrom-Json; if ($o.model) { $counts[$o.model] = 1 + [int]$counts[$o.model] } } catch {}
  }
  foreach ($k in $counts.Keys) { if ($counts[$k] -ge $tests.Count) { $doneModels += $k } }
}

$state = [ordered]@{ phase="init"; tier=""; model=""; op=""; pct=0; test_id=""; test_idx=0; test_total=$tests.Count; model_idx=0; model_total=0; tok_s=0; results=0; elapsed_min=0; updated="" }

function Log($m) { Add-Content -Path $logF -Value ("[{0}] {1}" -f (Get-Date -Format "HH:mm:ss"), $m) -Encoding utf8 }
function Flush() {
  $state.elapsed_min = [math]::Round(((Get-Date) - $T0).TotalMinutes, 1)
  $state.updated = (Get-Date -Format "HH:mm:ss")
  ($state | ConvertTo-Json -Compress) | Set-Content -Path $statusF -Encoding utf8
}
function Api-Up() { try { $null = Invoke-RestMethod "http://127.0.0.1:11434/api/version" -TimeoutSec 2; return $true } catch { return $false } }
function Smi() {
  $saved = $env:CUDA_VISIBLE_DEVICES; $env:CUDA_VISIBLE_DEVICES = ""
  try { return (& nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits) }
  finally { $env:CUDA_VISIBLE_DEVICES = $saved }
}
function Gpu-Used($devices) {
  $rows = Smi
  $parts = @()
  foreach ($idx in ($devices -split ",")) {
    $row = $rows | Where-Object { $_ -match ("^" + $idx + ",") } | Select-Object -First 1
    if ($row) { $parts += ("g{0}={1}MiB" -f $idx, (($row -split ",")[1].Trim())) }
  }
  return ($parts -join " ")
}
function Start-Serve($devices) {
  Get-Process -Name "ollama","ollama app","ollama-app","llama-server","ollama_llama_server" -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep -Seconds 3
  $env:CUDA_DEVICE_ORDER = "PCI_BUS_ID"; $env:CUDA_VISIBLE_DEVICES = $devices
  $env:OLLAMA_HOST = "127.0.0.1:11434"; $env:OLLAMA_MAX_LOADED_MODELS = "1"
  $env:OLLAMA_FLASH_ATTENTION = "1"; $env:OLLAMA_KEEP_ALIVE = "15m"
  Start-Process -FilePath $ollama -ArgumentList "serve" -WindowStyle Hidden `
    -RedirectStandardOutput (Join-Path $bench "serve_out.log") -RedirectStandardError (Join-Path $bench "serve_err.log")
  for ($i = 0; $i -lt 60; $i++) { if (Api-Up) { return $true }; Start-Sleep -Seconds 1 }
  return $false
}
function Free-VRAM($devices) {
  try {
    foreach ($lm in (Invoke-RestMethod "http://127.0.0.1:11434/api/ps").models) {
      $b = @{ model = $lm.name; keep_alive = 0; prompt = "" } | ConvertTo-Json
      try { Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/generate" -Method Post -Body $b -ContentType "application/json" -TimeoutSec 60 | Out-Null } catch {}
    }
  } catch {}
  for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1
    $rows = Smi; $busy = $false
    foreach ($idx in ($devices -split ",")) {
      $row = $rows | Where-Object { $_ -match ("^" + $idx + ",") } | Select-Object -First 1
      if ($row -and ([int]($row -split ",")[1].Trim() -gt 1500)) { $busy = $true }
    }
    if (-not $busy) { break }
  }
}
function Ensure-Pull($model) {
  for ($attempt = 1; $attempt -le 8; $attempt++) {
    try { if (@((Invoke-RestMethod "http://127.0.0.1:11434/api/tags").models.name) -contains $model) { $state.pct = 100; Flush; return $true } } catch {}
    $state.op = "pull (try $attempt)"; Flush
    try {
      $body = (@{ name = $model; stream = $true } | ConvertTo-Json)
      $req  = [System.Net.HttpWebRequest]::Create("http://127.0.0.1:11434/api/pull")
      $req.Method = "POST"; $req.ContentType = "application/json"; $req.Timeout = 60000; $req.ReadWriteTimeout = 300000
      $by = [Text.Encoding]::UTF8.GetBytes($body); $req.ContentLength = $by.Length
      $os = $req.GetRequestStream(); $os.Write($by, 0, $by.Length); $os.Close()
      $resp = $req.GetResponse(); $rd = New-Object IO.StreamReader($resp.GetResponseStream())
      $lw = Get-Date
      while (-not $rd.EndOfStream) {
        $line = $rd.ReadLine(); if (-not $line) { continue }
        try { $j = $line | ConvertFrom-Json } catch { continue }
        if ($j.total -and $j.completed) { $state.pct = [math]::Round(100 * $j.completed / $j.total, 1) }
        $state.op = "pull(try $attempt): " + $j.status
        if (((Get-Date) - $lw).TotalSeconds -ge 2) { Flush; $lw = Get-Date }
      }
      $rd.Close(); $resp.Close()
    } catch {
      Log ("pull try {0} for {1} ended: {2}" -f $attempt, $model, $_.Exception.Message); Start-Sleep -Seconds 4
    }
  }
  return $false
}
function Run-Gen($model, $prompt) {
  $body = @{ model = $model; prompt = $prompt; stream = $false; options = @{ temperature = 0.2; num_ctx = 24576; num_predict = 20000 } } | ConvertTo-Json
  return Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/generate" -Method Post -Body $body -ContentType "application/json" -TimeoutSec 600
}

Log ("START (resume; already done: {0})" -f ($doneModels -join ", "))
foreach ($tg in $plan) {
  if (-not ($tg.models | Where-Object { $doneModels -notcontains $_ })) { Log "tier $($tg.tier) fully done; skip"; continue }
  $state.phase = "serve"; $state.tier = $tg.tier; $state.model = ""; $state.op = "starting server (devices=$($tg.devices))"; Flush
  Log ("TIER {0} devices={1}" -f $tg.tier, $tg.devices)
  if (-not (Start-Serve $tg.devices)) { Log "serve FAILED $($tg.tier)"; $state.phase = "error"; Flush; continue }

  $mi = 0
  foreach ($model in $tg.models) {
    $mi++; $state.model = $model; $state.model_idx = $mi; $state.model_total = $tg.models.Count; $state.pct = 0
    if ($doneModels -contains $model) { Log "resume-skip $model"; continue }
    $state.phase = "free"; $state.op = "free VRAM"; Flush
    Free-VRAM $tg.devices
    Log ("model {0} ({1}/{2}) tier {3}; freed: {4}" -f $model, $mi, $tg.models.Count, $tg.tier, (Gpu-Used $tg.devices))
    $state.phase = "pull"; Flush
    if (-not (Ensure-Pull $model)) { Log "skip $model (pull failed after retries)"; continue }

    $vram = ""; $ti = 0
    foreach ($t in $tests) {
      $ti++; $state.phase = "test"; $state.op = "generate"; $state.test_id = $t.id; $state.test_idx = $ti; Flush
      $rec = [ordered]@{ tier = $tg.tier; model = $model; test_id = $t.id; ok_http = $false; tok_s = 0; eval_count = 0; total_s = 0; vram = ""; response = "" }
      try {
        $r = Run-Gen $model $t.prompt
        if ($ti -eq 1) { $vram = Gpu-Used $tg.devices }
        $rec.ok_http = $true; $rec.eval_count = $r.eval_count
        $rec.tok_s = if ($r.eval_duration) { [math]::Round($r.eval_count / ($r.eval_duration / 1e9), 1) } else { 0 }
        $rec.total_s = [math]::Round($r.total_duration / 1e9, 1); $rec.vram = $vram; $rec.response = $r.response
        $state.tok_s = $rec.tok_s
      } catch {
        $rec.response = "ERROR: " + $_.Exception.Message; Log ("gen ERROR {0} {1}: {2}" -f $model, $t.id, $_.Exception.Message)
      }
      ($rec | ConvertTo-Json -Compress -Depth 5) | Add-Content -Path $resF -Encoding utf8
      $state.results++; Flush
    }
    Log ("done model {0}; vram@load={1}" -f $model, $vram)
  }
}
$state.phase = "done"; $state.op = "complete"; $state.model = ""; Flush
Log "ALL DONE"
