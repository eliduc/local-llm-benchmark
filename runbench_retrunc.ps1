# Re-run the reasoning-v3 cells whose base attempt was CUT AT ITS TOKEN CAP, with a much larger budget
# (Ollama). Appends tier="reason3_big" rows to results_reason3.jsonl.
#
# Scoring rules since 2026-12-05 (bench\scoring.py; their version is its PROTOCOL_VERSION, which no
# runner knows): these retry rows are INFORMATIONAL. scoring.py scores a cell on its base
# attempt only and reports "passes with a larger budget" separately - a retry can no longer raise a
# score. (Until then the table took any-pass over base and retry rows: 47 reasoning cells flipped to PASS
# that way, 28 of them in fewer tokens than the original 20000 budget - a second draw, not a rescue.)
#
# Which cells: a base row (tier reason3) is CAPPED only if it stopped because it ran out of the budget
#   it was given - eval_count >= that budget (meta.num_predict; 20000 for rows older than meta). The
#   test used to be eval_count >= 19900, which also picked up answers that ended by themselves just
#   under the cap (Seed-OSS-36B t07: 19918 tokens ending in "Final answer: 348").
# Resumable: a capped cell is skipped once it has a reason3_big row holding an answer. A failed retry
#   (timeout, HTTP error) is not an answer and is tried again on the next invocation - every time, as
#   in the other retry runners: a timeout never marks a cell done.
# -MaxTries N: opt-in bound for an unattended sweep - leave a cell alone once it has N failed retry
#   rows (each run names the cells it left alone in the log). Default 0 = no bound. A cell that times
#   out every time costs up to 40 minutes of GPU on each run; that is the price of the rule above.
# -Only:   restrict the sweep to models whose tag contains this text; with -Exact, to that one tag
#          (what driver_drain.ps1 passes: a driver retries its own model, it does not pull others).
# -KvType: KV cache quantization (default q8_0). Pass f16 for archs whose value-head dim is not divisible
#          by the q8_0 block size (32), e.g. Kimi-Linear n_embd_head_v=72, which otherwise aborts on load.
#          Use together with -Only so a per-arch KV setting is not applied to unrelated models.
# -Devices: default "auto", decided per model by the placement logic every runner shares
#          (repro_meta.ps1): the 32 GB card alone when the model plus the KV margin of the retry
#          context fits into what is free on it, both cards otherwise; a model listed in
#          bench\device_overrides.json gets the list given there; "0,1" or a single index is literal.
#          Until 2026-12-06 this runner pinned "0,1" for every model while the base runner could pick
#          one card, so a retry row's tok/s could not be compared with its base row's. If auto picked
#          one card and the runner dies there (or layers stay on the CPU), the model goes back to both
#          cards and that cell is repeated once; the attempt thrown away is kept in
#          discarded_attempts.jsonl and the replacing row says so (meta.discarded_attempt).
# Every row carries provenance in meta (engine version, digest, budget, timeout, retrunc=true, the
# devices the daemon was started with, VRAM before load and after the call, done_reason - empty when
# the engine gave none - and reply_cut for an HTTP 200 reply without a token count); the 250 rows this
# runner wrote before 2026-12-05 have none.
param([string]$KvType="q8_0", [string]$Only="", [string[]]$StopOverride=@(), [switch]$Think, [switch]$Exact, [int]$MaxTries=0, [string]$Devices="auto", [switch]$All)
$ErrorActionPreference = "Continue"
$Devices = (($Devices.Trim() -replace '[\s,;]+', ',').Trim(',')).ToLowerInvariant()
$bench  = Join-Path $HOME "bench"
$ollama = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
$logF   = Join-Path $bench "run_retrunc.log"
$resF   = Join-Path $bench "results_reason3.jsonl"
$TimeoutSec = 2400
function Log($m){ Add-Content $logF ("[{0}] {1}" -f (Get-Date -Format HH:mm:ss),$m) -Encoding utf8 }

# Provenance metadata and the placement logic every runner shares. This runner starts and stops model
# servers through it, so a missing or older copy is refused BEFORE the stand is touched, exactly as the
# base runners do. (Between 2026-12-05 and -06 this runner carried on with a minimal meta instead.)
try { . (Join-Path $bench "repro_meta.ps1") } catch {}
if (-not ($script:ReproMetaVersion -ge 10)) { Log "REPRO_META_STALE: bench\repro_meta.ps1 is missing or older than this runner needs - aborting (no rows written)"; return }
if ($Devices -ne "auto" -and $Devices -notmatch '^\d+(,\d+)*$') { Log "BAD_DEVICES '$Devices' - must be auto or a list like 0,1; aborting (no rows written)"; return }
# A sweep over every model ever benchmarked pulls the weights of each one that is no longer on the box:
# since 2026-12-11 it has to be asked for by name, -All (external audit 2.5.w). driver_drain.ps1 passes
# -Only <model> -Exact.
if ((-not $Only) -and (-not $All)) { Log "NO_FILTER: give -Only <model> (with -Exact for one tag) or -All for a sweep over every model - aborting (no rows written)"; return }
if ($Only -and $Exact) {
  # one spelling per model, as in the base runners (MODEL_SPELLING; external audit 2.5.v)
  $spell = Get-BenchResumeRefusal $resF (Get-BenchResume -ResFile $resF -Sampled $false -Model $Only) $false $Only
  if ($spell) { Log $spell; return }
}

# Ollama normally splits reasoning into .thinking, but some GGUFs carry a template that emits the
# chain of thought into .response and closes it with a BARE </think> - no opening tag. The graders then
# judge "CoT + </think> + answer" as the answer. bench_new_reason.ps1 has taken the tail after the last
# </think> since 2026-09-30; this runner stored the raw text. Same function, kept identical on purpose.
# Never returns empty: if the tail is blank the raw text is kept, so a model that legitimately writes
# </think> as its last characters cannot be turned into a blank row.
function Final-Answer([string]$r){
  if ([string]::IsNullOrEmpty($r)) { return $r }
  $i = $r.LastIndexOf("</think>", [StringComparison]::OrdinalIgnoreCase)
  if ($i -ge 0) {
    $t = $r.Substring($i + 8).Trim()
    if (-not [string]::IsNullOrWhiteSpace($t)) { return $t }
  }
  $s = (Remove-BenchThinkBlocks $r).Trim()
  if ([string]::IsNullOrWhiteSpace($s)) { return $r }
  return $s
}
# A row holds an ANSWER if the HTTP call succeeded and the text is not a runner's own "ERROR: ..." marker.
# (the marker in exactly that case, as scoring.py reads it - str.startswith; the case-blind -notlike
# took a model's own "error: ..." answer for a failed call until 2026-12-11, external audit 2.2.c)
function Test-RowUsable($o){ return (($o.ok_http -eq $true) -and (-not ([string]$o.response).StartsWith("ERROR:", [StringComparison]::Ordinal))) }
# Token budget the row was generated under (same lookup as scoring.py budget(); repro_meta.ps1
# Get-BenchRowBudget). 0 = the row records a budget that is not one (num_predict -1, say): such a row is
# left alone and named in the log - until 2026-12-11 it was judged against 20000 (external audit 2.5.y).
function Get-RowBudget($o, [int]$default){ return (Get-BenchRowBudget $o $default) }

$tmap = @{}
foreach ($t in (Get-Content (Join-Path $bench "tests_reason3.json") -Raw -Encoding UTF8 | ConvertFrom-Json).tests) { $tmap[$t.id] = $t }

# Capped base cells, cells that already have a retry answer, and failed retries per cell
$capped = [ordered]@{}; $bigok = @{}; $bigfail = @{}
foreach ($ln in (Get-Content $resF -Encoding UTF8)) {
  if (-not $ln.Trim()) { continue }
  try { $o = $ln | ConvertFrom-Json } catch { continue }
  if (-not $tmap.ContainsKey([string]$o.test_id)) { continue }
  $key = "$($o.model)|$($o.test_id)"
  if ($o.tier -eq "reason3_big") {
    if (Test-RowUsable $o) { $bigok[$key] = $true } else { $bigfail[$key] = 1 + [int]$bigfail[$key] }
    continue
  }
  if ($o.tier -and ($o.tier -ne "reason3")) { continue }             # a row without a tier is a base row (as for scoring.py)
  if ($o.sampling -and ($o.sampling -ne "protocol")) { continue }   # study rows are not corpus rows
  # a llama.cpp row: this runner retries through Ollama only - retrunc_lcpp.ps1 is that row's retry runner;
  # until 2026-12-11 the sweep tried to pull such a model from the Ollama registry (external audit 2.5.w).
  # Told by meta.engine, or by the "(llama.cpp)" in the model label of a row that records no engine (an
  # Ollama name cannot hold a parenthesis; every such stored row carries meta.engine as well, 2026-12-11)
  if (($o.meta -and ([string]$o.meta.engine -eq "llama.cpp")) -or ([string]$o.model).Contains("(llama.cpp)")) { continue }
  if (-not (Test-RowUsable $o)) { continue }                         # a failed call was not cut at the cap
  $bud = Get-RowBudget $o 20000
  if ($bud -le 0) { Log ("BAD_BUDGET {0} {1}: the row records a token budget that is not a positive whole number - not judged, not retried (2.5.y)" -f $o.model, $o.test_id); continue }
  if ([int]$o.eval_count -ge $bud) { $capped[$key] = @{ model=$o.model; test=$o.test_id } }
}
# Build per-model worklist
$work = [ordered]@{}; $gaveUp = @()
foreach ($k in $capped.Keys) {
  if ($bigok[$k]) { continue }
  $m = $capped[$k].model; $t = $capped[$k].test
  if ($Only) { if ($Exact) { if ($m -cne $Only) { continue } } elseif ($m -notlike "*$Only*") { continue } }
  if (($MaxTries -gt 0) -and ([int]$bigfail[$k] -ge $MaxTries)) { $gaveUp += $k; continue }
  if (-not $work.Contains($m)) { $work[$m] = New-Object System.Collections.ArrayList }
  [void]$work[$m].Add($t)
}

# tolerant tag match: Ollama appends ':latest' to HF repos whose quant is in the repo name, so compare ignoring a trailing ':latest'
function Has-Model($have, $m){ $b = $m -replace ':latest$',''; foreach ($h in $have) { if (($h -eq $m) -or (($h -replace ':latest$','') -eq $b)) { return $true } }; return $false }
# GPU lock (audit #16): record this process as the owner of the lock it runs under. One request below
# may take 40 minutes without a single log line; bench_lock.ps1 does not reclaim a lock whose owner is
# alive before it is 168 h old (its last resort; LOCKING.md). Nothing is taken or released here - the
# orchestrator does that. Only a run that has cells to retry adopts the lock: adopting rewrites the
# lock file, which made a stale lock of a dead owner look fresh for another 45 minutes although this
# run was gone 3 seconds later (external audit 2.5.x, 2026-12-11).
if ($work.Keys.Count -gt 0) { Log (Register-BenchLockOwner $bench ("runbench_retrunc.ps1 " + $Only)) }

$totalCells = 0; foreach ($m in $work.Keys) { $totalCells += $work[$m].Count }
Log "retrunc models: $($work.Keys.Count); cells: $totalCells (informational: scoring.py scores a cell on its base attempt, retry rows do not change a score)"
if ($gaveUp.Count) { Log ("retrunc: not retried again after {0} failed attempts (-MaxTries): {1}" -f $MaxTries, ($gaveUp -join ", ")) }

$nAns = 0; $nErr = 0; $nGone = 0   # for the ALL DONE line (2.5.u)
$P = $null
foreach ($model in $work.Keys) {
  # q8 weights are big (~38GB) -> less KV room; smaller ctx. q4/MoE (<=24GB) -> large ctx.
  $nctx = if ($model -match "q8_0") { 28672 } else { 49152 }
  $npred = $nctx - 4096
  # Where this model sits: free the cards (graceful unload hangs in "Stopping..." and a live serve
  # reloads a killed runner, so the servers are hard-killed), read them idle, decide for this model
  # at its retry context, start the daemon on that device list.
  $P = New-BenchOllamaPlacement -Model $model -Requested $Devices -KvType $KvType -BenchDir $bench -OllamaExe $ollama -Log ${function:Log}
  $sel0 = Enter-BenchOllamaPlacement $P $nctx
  if (-not $P.up) { Log ("SERVE_FAILED {0}: ollama serve did not answer within 60 s - its cells are left for the next run (2.5.t)" -f $model); $nGone++; continue }
  Log ("devices {0}: requested={1} using={2} [{3}] - {4}; idle vram(MiB): {5}" -f $model, $Devices, $P.cur, (Get-BenchGpuLabel $P.cur), $sel0.why, $P.vramIdle)
  $have = @((Invoke-RestMethod "http://127.0.0.1:11434/api/tags").models.name)
  if (-not (Has-Model $have $model)) { Log ("pulling {0} (not on this box) for its retry cells" -f $model); $pb=(@{name=$model;stream=$false}|ConvertTo-Json); try { Invoke-RestMethod "http://127.0.0.1:11434/api/pull" -Method Post -Body $pb -ContentType "application/json" -TimeoutSec $script:BenchPullTimeoutSec | Out-Null } catch { Log ("pull ERROR {0}: {1}" -f $model,$_.Exception.Message) }; $have = @((Invoke-RestMethod "http://127.0.0.1:11434/api/tags").models.name) }
  if (-not (Has-Model $have $model)) { Log ("PULL_FAILED {0}" -f $model); $nGone++; continue }
  # a model that was not on disk before the pull has a size only now: decide again
  Sync-BenchOllamaModelSize $P
  Update-BenchOllamaPlacement $P $nctx
  foreach ($id in $work[$model]) {
    $t = $tmap[$id]
    $opt=@{temperature=0.2;num_ctx=$nctx;num_predict=$npred}; if ($StopOverride.Count) { $opt["stop"]=$StopOverride }
    $bh=@{model=$model;prompt=$t.prompt;stream=$false;options=$opt}; if ($Think) { $bh["think"]=$true }; $b=ConvertTo-BenchAsciiJson ($bh|ConvertTo-Json -Depth 6)   # ASCII on the wire (2.4.a)
    $discarded = $null
    for ($attempt=1; $attempt -le 2; $attempt++) {
      # the budget and where the daemon was started are on record in every row: the budget decides
      # whether this row itself was cut at its cap, the devices what its tok/s may be compared with
      $meta = Repro-Meta $model $nctx $npred 0.2 -Devices $P.cur -DevicesRequested $Devices -VramIdle $P.vramIdle
      Add-BenchPlacementMeta $P $meta
      $meta["retrunc"] = $true; $meta["timeout_s"] = $TimeoutSec; Add-BenchStamp $meta   # the name of the runner set (repro_meta.ps1, THE STAMP)
      if ($Think) { $meta["think"] = $true }
      if ($StopOverride.Count) { $meta["stop"] = ($StopOverride -join " | ") }
      # this row replaces an attempt the auto fallback threw away: the row itself says so
      if ($null -ne $discarded) { $meta["discarded_attempt"] = $discarded }
      $rec=[ordered]@{ tier="reason3_big"; model=$model; test_id=$id; ok_http=$false; tok_s=0; eval_count=0; total_s=0; num_ctx=$nctx; response=""; meta=$meta }
      $r = $null; $callErr = $null; $raw = $null; $timedOut = $false
      try { $r=Invoke-RestMethod "http://127.0.0.1:11434/api/generate" -Method Post -Body $b -ContentType "application/json" -TimeoutSec $TimeoutSec; $why = Get-BenchReplyProblem $r "ollama"; if ($why) { throw $why } } catch { $callErr = Get-BenchCallError $_; $timedOut = Test-BenchTimeout $_ }
      if ($null -ne $callErr) { $rec.response="ERROR: "+$callErr }
      else {
        # .thinking fallback, as in bench_new_reason.ps1: some GGUFs route everything to .thinking and
        # leave .response empty. The row says so (meta.answer_field), because for a generation that was
        # cut at the cap the text stored this way is unfinished reasoning, not a delivered answer.
        $raw = $r.response
        if ([string]::IsNullOrWhiteSpace($raw)) { $raw = $r.thinking; if (-not [string]::IsNullOrWhiteSpace($raw)) { $meta["answer_field"] = "thinking" } }
        # an answer AND reasoning: the end of the reasoning stays on record (meta.thinking_tail, external audit 1.3.a)
        Add-BenchThinkingTail $meta $r
        # The answer goes into the record first; extraction and the derived numbers come after it, each
        # on its own, so an exception there cannot turn a delivered answer into an ERROR row.
        $rec.ok_http=$true; $rec.response=$raw; $rec.eval_count=$r.eval_count
        try { $rec.response=(Final-Answer $raw) } catch {}
        try { if ($r.eval_duration){ $rec.tok_s=[math]::Round($r.eval_count/($r.eval_duration/1e9),1) } } catch {}
        try { $rec.total_s=[math]::Round($r.total_duration/1e9,1) } catch {}
      }
      # done_reason ("stop" / "length" as the engine reported it, empty when it gave none), where the
      # model sits and what became of the runner; then whether auto must give up the single card -
      # decided by placement and by whether the stand survived, never by what the answer says.
      $fin = Complete-BenchOllamaCall -P $P -Meta $meta -Reply $r -CallErr $callErr -TimedOut $timedOut -Raw ([string]$raw)
      $after = $fin.after
      if ($fin.giveUp) { $discarded = Invoke-BenchOllamaFallback -P $P -Rec $rec -Why $fin.giveUp -TestId ($model + " " + $id); continue }
      break
    }
    # the row is written before anything is logged
    if (-not (Add-BenchRow $resF $rec)) { Log ("ROW NOT WRITTEN !! {0} {1} - {2} could not be opened; the row is in {2}.unwritten" -f $model, $id, (Split-Path $resF -Leaf)) }
    if (Test-RowUsable $rec) { $nAns++ } else { $nErr++ }
    if ($null -ne $callErr) { Log ("gen ERR {0} {1}: {2}" -f $model,$id,$callErr) }
    Write-BenchAfterCallLog $P $after $meta ($model + " " + $id)
    Log ("BIG {0} {1} ctx={2} tok/s={3} evtok={4}" -f $model,$id,$nctx,$rec.tok_s,$rec.eval_count)
  }
  Log ("done retrunc {0}" -f $model)
}
# Release GPU memory before signalling ALL DONE and leave an idle daemon that sees both cards. A sweep
# that had nothing to retry started no server and stops none.
if ($null -ne $P) { $vfin = Reset-BenchOllama $P; Log (Format-BenchVramFreed $vfin) } else { Log "retrunc: nothing to retry - no server was started or stopped" }
Log ("ALL DONE retrunc - {0} cell(s) retried: {1} answered, {2} failed calls; {3} model(s) not available (PULL_FAILED / SERVE_FAILED) (informational rows; a failed call is tried again by the next run)" -f ($nAns + $nErr), $nAns, $nErr, $nGone)
