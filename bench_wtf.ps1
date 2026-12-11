# Benchmark ONE model on ONLY the WTF-2026 ceiling tasks (tests_wtf.json) via Ollama - those of them
# that the file does not mark as annulled (see "An annulled task is NOT SENT" below).
# Appends tier="new" rows to results_new.jsonl (the file master_table.py reads). Resumable: a WTF cell
# that already has an ANSWER row is skipped; a cell whose only rows are failed calls (timeout, HTTP
# error) is run again - see "resume" below.
# Envelope, identical in bench_lcpp_wtf.ps1: context 150000, at most 100000 generated tokens,
# 2400 s per request, temperature 0.2. Each row records it in meta (num_ctx, num_predict, timeout_s).
# The two limits meet at about 42 tok/s: a slower model that keeps generating hits the 2400 s first,
# and that call is an ERROR row (run again by the next invocation), not a row cut at the token cap.
# Usage:  bench_wtf.ps1 -Model <ollama-tag>
#
# Integration pass of 2026-12-06 - placement is measured, not assumed:
# -Devices: default "auto", the same decision as in the base runners (repro_meta.ps1, "one placement
#   logic"): the 32 GB card alone when the model plus the KV margin of a 150000-token context fits
#   into what is free on it (roughly: models up to 9-10 GiB), both cards otherwise; a model listed in
#   bench\device_overrides.json gets the list given there; "0,1" or a single index is taken literally.
#   Until now this runner pinned "0,1" whatever the model, while the base runners could pick one card,
#   so a WTF tok/s was not comparable with the same model's base tok/s. Every row now records
#   meta.devices / devices_requested / vram_idle / vram_after_load / gpu_pct, and speeds are to be
#   compared only between rows whose meta.devices agree.
#   If auto picked one card and that turns out wrong (layers left on the CPU, or the runner dies there),
#   the run goes back to both cards and repeats that cell once; the attempt thrown away is kept in
#   discarded_attempts.jsonl and the replacing row says so (meta.discarded_attempt, meta.auto_fallback).
# -KvType: KV cache quantization, as in the base runners (default q8_0).
# Every row carries meta.done_reason (empty when the engine gave none, or the call failed) and, for an
# HTTP 200 reply without a token count, meta.reply_cut - the same keys as the base runners write.
param([Parameter(Mandatory=$true)][string]$Model, [string]$Devices="auto", [string]$KvType="q8_0")
$ErrorActionPreference = "Continue"
$Devices = (($Devices.Trim() -replace '[\s,;]+', ',').Trim(',')).ToLowerInvariant()

# ONE WTF envelope for both engines (external audit 2026-12-05, #13). Until then this runner sent
# num_predict 150000 with a 2400 s timeout while bench_lcpp_wtf.ps1 sent max_tokens 100000 with 5400 s
# - and called that "the same envelope". Both now use the stricter value of each pair. Nothing in the
# corpus needed more: the 10 passing WTF cells used at most 96456 tokens and 1907 s, and all 10 cells
# that ran past 100000 tokens failed. (150000 new tokens never fitted a 150000 context next to the
# prompt anyway.) The next line must stay identical in both WTF runners; selftest_aux_runners.ps1
# compares them and the requests they send.
$WtfCtx = 150000; $WtfMaxTok = 100000; $WtfTimeoutSec = 2400

# DELIBERATELY NOT normalised here, unlike the text/reasoning runners. Measured across the corpus
# 2026-09-30: taking only the tail after </think> costs the CODING suite 13 models a point and gains
# 3, because grader.py's extract_code_candidates already tries up to 3 fenced blocks and a working
# draft often sits INSIDE the chain of thought - truncating throws those candidates away. This is the
# evidence behind the long-standing "normalize is text+reasoning ONLY, never results_new" rule.
$bench   = Join-Path $HOME "bench"
$ollama  = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
$statusF = Join-Path $bench "status_wtf.json"
$logF    = Join-Path $bench "run_wtf.log"
$resF    = Join-Path $bench "results_new.jsonl"

$tmap = @{}; $order = @()
foreach ($tf in @("tests_wtf.json")) {
  # A file that is not there or is not JSON leaves the list empty, and the run says so further down
  # (TESTS_MISSING). The read is caught here: a text that is not JSON is a terminating error, which
  # under a caller that catches errors ended this script before it had written a line to its log.
  $tdoc = $null
  try { $tdoc = Get-Content (Join-Path $bench $tf) -Raw -ErrorAction Stop | ConvertFrom-Json -ErrorAction Stop } catch { $tdoc = $null }
  foreach ($t in @($tdoc.tests)) { if ($null -ne $t) { $tmap[$t.id] = $t; $order += $t.id } }
}
# resume: skip a (model,test) cell only if a row holds an ANSWER for it - the HTTP call succeeded and
# the text is not this runner's own "ERROR: ..." marker. Same rule as bench_lcpp_wtf.ps1 and the base
# runners. Until 2026-12-05 ANY row marked the cell done, so a 40-minute timeout was never tried again:
# 19 WTF cells of 8 models in the corpus are such a single timeout row.
# (the marker in exactly that case, as scoring.py reads it - str.startswith; the case-blind -notlike
# took a model's own "error: ..." answer for a failed call until 2026-12-11, external audit 2.2.c)
function Test-RowUsable($o){ return (($o.ok_http -eq $true) -and (-not ([string]$o.response).StartsWith("ERROR:", [StringComparison]::Ordinal))) }
$done = New-Object System.Collections.Hashtable ([StringComparer]::Ordinal)   # keys compared exactly (2.2.a)
if (Test-Path $resF) { foreach ($ln in (Get-Content $resF -Encoding UTF8)) { if ($ln.Trim()) { try { $o=$ln|ConvertFrom-Json; if (Test-RowUsable $o) { $done["$($o.model)|$($o.test_id)"]=$true } } catch {} } } }
$T0 = Get-Date
function Log($m){ Add-Content $logF ("[{0}] {1}" -f (Get-Date -Format HH:mm:ss),$m) -Encoding utf8 }

# Provenance metadata and the placement logic every runner shares. This runner starts and stops model
# servers through it, so a missing or older copy is refused BEFORE the stand is touched, exactly as the
# base runners do. (Between 2026-12-05 and -06 this runner carried on with a minimal meta instead; with
# placement living in that file there is nothing sensible left to carry on with.)
try { . (Join-Path $bench "repro_meta.ps1") } catch {}
if (-not ($script:ReproMetaVersion -ge 10)) { Log "REPRO_META_STALE: bench\repro_meta.ps1 is missing or older than this runner needs - aborting (no rows written)"; return }
if ($Devices -ne "auto" -and $Devices -notmatch '^\d+(,\d+)*$') { Log "BAD_DEVICES '$Devices' - must be auto or a list like 0,1; aborting (no rows written)"; return }
# No task to run. The list above is empty when tests_wtf.json is not in bench\ on this machine, when it
# cannot be read as JSON (a copy that broke off half-way; two names of one object that differ only in
# case, which Windows PowerShell 5.1 refuses) or when it holds no task. Said as that, and before the
# annulled records are looked at: until the repair of 2026-12-07 an empty list fell through to the
# line further down that says every task of the file is annulled.
if ($order.Count -eq 0) {
  $twhy = $(if (Test-Path -LiteralPath (Join-Path $bench "tests_wtf.json") -PathType Leaf) { "cannot be read as JSON or names no task - a copy that broke off half-way looks like this" } else { "is not in bench\ on this machine" })
  Log ("TESTS_MISSING tests_wtf.json " + $twhy + ". There is no task to run; nothing was started"); return
}
# An annulled task is NOT SENT (third external review, question 17; decided 2026-12-07). tests_wtf.json
# marks a task whose statement turned out to be defective with
#   "annulled": {"date": "YYYY-MM-DD", "reason": "..."}
# and master_table.py counts such a task in no score and no total. Until this pass both WTF runners sent
# it all the same: up to 100000 tokens and 40 minutes of the stand for a cell nothing counts. The field
# is read by the rule master_table.annulment() applies (repro_meta.ps1, Get-BenchAnnulment - names in
# their exact case, values as they stand; the two inputs PowerShell cannot hand over as Python reads
# them are named there, and both stop the run): absent, null and
# false mean "send it"; the object with a non-empty reason means "do not"; anything else stops the run
# before the stand is touched (TESTS_BAD_ANNULLED) - whether a task is sent is not guessed. The log
# names every task that is left out, with the reason the file gives. Rows the model already has for such
# a task stay where they are; the resume and the completion test below count the tasks that are sent.
# The runner reads the tests_wtf.json that lies in bench\ on the machine it runs on: an older copy of
# that file, without the field, still sends every task.
$ann = Split-BenchAnnulled $tmap $order
if ($ann.error) { Log ("TESTS_BAD_ANNULLED tests_wtf.json: " + $ann.error + "; nothing was started"); return }
foreach ($aid in @($ann.annulled.Keys)) { Log (Format-BenchAnnulled $aid $ann.annulled[$aid] "tests_wtf.json") }
$order = @($ann.send); $tsend = @{}; foreach ($sid in $order) { $tsend[$sid] = $tmap[$sid] }
if ($order.Count -eq 0) { Log "NOTHING TO SEND: every task of tests_wtf.json is annulled - nothing was started"; return }
# One results file holds one layout (repro_meta.ps1, Get-BenchResume). This runner writes one row per
# cell WITHOUT a sample index, so it does not start when the file already holds a sampled base row -
# of any model: results_new.jsonl is a corpus file, and master_table.py refuses one that holds a sample
# index (second external review, finding 4). Nor does it start when the file holds rows of this model
# under a name that differs only by a trailing ":latest" (MODEL_SPELLING): the WTF rows would be tabled
# as another model than the base rows.
$refuse = Get-BenchResumeRefusal $resF (Get-BenchResume -ResFile $resF -Sampled $false -Model $Model -TestIds $order) $false $Model
if ($refuse) { Log ($refuse + "; nothing was started"); return }

# A run is only real if it left USABLE rows behind. Twice on 2026-09-30 a suite reported success and
# produced nothing: once 52 rows of HTTP 500 after a half-failed pull, once a 20-minute server-startup
# timeout logged as "done". What is counted: this model's distinct WTF cells ($ids) that have a usable
# row - not rows written by this invocation, so a resumed run that legitimately skips everything still
# passes. $ids holds the tasks that are sent, so an annulled task is neither expected nor named as
# missing. Until 2026-12-05 the count ran over ALL rows of the model in results_new.jsonl, so the 32
# base-suite rows made it "succeed" (32 >= 5) for a WTF run in which every call had failed.
# "Usable" is the resume's own test (Test-RowUsable), so the two cannot disagree: a cell named here as
# having no answer is exactly a cell the next invocation runs, and a run that is refused ALL DONE
# always has something left to send. (The first 2026-12-05 version also asked for eval_count > 0
# here, which the resume does not: five HTTP-200 rows with eval_count 0 were skipped by the resume
# and refused by this check on every run - that model could never reach ALL DONE.)
# An answer row that holds nothing scoring.py accepts as an answer (no text) is
# named in a line of its own, EMPTY ANSWER. The call succeeded, so the cell is not run again; purge
# the rows to re-run them, as for any stand stall.
function Assert-Rows([string]$resFile, [string]$model, $ids, [string]$suiteName){
  $seen = @{}; $full = @{}
  if (Test-Path $resFile) {
    foreach ($ln in (Get-Content $resFile -Encoding UTF8)) {
      if (-not $ln.Trim()) { continue }
      try { $o = $ln | ConvertFrom-Json } catch { continue }
      if ([string]$o.model -cne $model) { continue }
      if (-not $ids.ContainsKey([string]$o.test_id)) { continue }
      if (-not (Test-RowUsable $o)) { continue }
      $seen[[string]$o.test_id] = $true
      # as scoring.py is_usable (since 2026-12-06): some text. A row that has text and reports 0 tokens
      # is an answer the engine aborted, not an empty one - scoring.py grades it as unfinished.
      if (-not [string]::IsNullOrWhiteSpace([string]$o.response)) { $full[[string]$o.test_id] = $true }
    }
  }
  $ok = $seen.Count; $expected = $ids.Count
  if ($ok -eq 0) { Log ("NO USABLE ROWS !! {0} {1} - run produced nothing; NOT signalling ALL DONE" -f $suiteName, $model); return $false }
  if ($ok -lt $expected) {
    $miss = @($ids.Keys | Where-Object { -not $seen.ContainsKey($_) } | Sort-Object)
    Log ("PARTIAL ROWS !! {0} {1} - {2}/{3} usable (no answer: {4})" -f $suiteName, $model, $ok, $expected, ($miss -join ", "))
  }
  $empty = @($seen.Keys | Where-Object { -not $full.ContainsKey($_) } | Sort-Object)
  if ($empty.Count) { Log ("EMPTY ANSWER !! {0} {1} - {2} answered cell(s) with no text: {3} (not run again: the call succeeded; purge the rows to re-run)" -f $suiteName, $model, $empty.Count, ($empty -join ", ")) }
  return $true
}

function Flush($s){ ($s|ConvertTo-Json -Compress)|Set-Content $statusF -Encoding utf8 }
function Has-Model($have, $m){ $b = $m -replace ':latest$',''; foreach ($h in $have) { if (($h -eq $m) -or (($h -replace ':latest$','') -eq $b)) { return $true } }; return $false }

# GPU lock (audit #16): record this process as the owner of the lock it runs under. One request below
# may take 40 minutes without a single log line; bench_lock.ps1 does not reclaim a lock whose owner is
# alive before it is 168 h old (its last resort). Nothing is taken or released here - the orchestrator
# does that (LOCKING.md).
Log (Register-BenchLockOwner $bench ("bench_wtf.ps1 " + $Model))

# Where the model sits: one state for the whole run. Free the cards, read them idle, decide, start.
$P = New-BenchOllamaPlacement -Model $Model -Requested $Devices -KvType $KvType -BenchDir $bench -OllamaExe $ollama -Log ${function:Log}
$sel0 = Enter-BenchOllamaPlacement $P $WtfCtx
if (-not $P.up) { Log "SERVE_FAILED: ollama serve did not answer within 60 s - aborting (no rows written)"; $null = Reset-BenchOllama $P; return }   # 2.5.t: not reported as PULL_FAILED any more
Log "serve up; WTF model=$Model  envelope: num_ctx=$WtfCtx num_predict=$WtfMaxTok timeout=${WtfTimeoutSec}s"
Log ("devices: requested={0} using={1} [{2}] - {3}; idle vram(MiB): {4}" -f $Devices, $P.cur, (Get-BenchGpuLabel $P.cur), $sel0.why, $P.vramIdle)

$have = @((Invoke-RestMethod "http://127.0.0.1:11434/api/tags").models.name)
if (-not (Has-Model $have $Model)) {
  Flush ([ordered]@{ phase="pull"; model=$Model; updated=(Get-Date -Format HH:mm:ss) })
  Log "pulling $Model"
  $body=(@{name=$Model;stream=$false}|ConvertTo-Json)
  try { Invoke-RestMethod "http://127.0.0.1:11434/api/pull" -Method Post -Body $body -ContentType "application/json" -TimeoutSec $script:BenchPullTimeoutSec | Out-Null } catch { Log ("pull ERROR: "+$_.Exception.Message) }
  $have = @((Invoke-RestMethod "http://127.0.0.1:11434/api/tags").models.name)
}
if (-not (Has-Model $have $Model)) { Log "PULL_FAILED $Model"; Flush ([ordered]@{ phase="pull_failed"; model=$Model }); $null = Reset-BenchOllama $P; return }   # Reset: 2.5.s

# a model that was not on disk before the pull has a size only now: decide again
Sync-BenchOllamaModelSize $P
Update-BenchOllamaPlacement $P $WtfCtx

$n=0; $tot=$order.Count
foreach ($id in $order) {
  $n++
  if ($done["$Model|$id"]) { continue }
  $t=$tmap[$id]
  Flush ([ordered]@{ phase="test"; model=$Model; test_id=$id; idx=$n; total=$tot; updated=(Get-Date -Format HH:mm:ss) })
  $b=ConvertTo-BenchAsciiJson (@{model=$Model;prompt=$t.prompt;stream=$false;options=@{temperature=0.2;num_ctx=$WtfCtx;num_predict=$WtfMaxTok}}|ConvertTo-Json -Depth 6)   # ASCII on the wire (2.4.a)
  $discarded = $null
  for ($attempt=1; $attempt -le 2; $attempt++) {
    # the envelope and where the server was started are on record in every row: the budget decides
    # whether the row was cut at its cap, the devices decide what its tok/s may be compared with
    $meta = Repro-Meta $Model $WtfCtx $WtfMaxTok 0.2 -Devices $P.cur -DevicesRequested $Devices -VramIdle $P.vramIdle
    Add-BenchPlacementMeta $P $meta
    $meta["timeout_s"] = $WtfTimeoutSec; Add-BenchStamp $meta   # the name of the runner set (repro_meta.ps1, THE STAMP)
    # this row replaces an attempt the auto fallback threw away: the row itself says so
    if ($null -ne $discarded) { $meta["discarded_attempt"] = $discarded }
    $rec=[ordered]@{ tier="new"; model=$Model; test_id=$id; ok_http=$false; tok_s=0; eval_count=0; total_s=0; vram=""; response=""; meta=$meta }
    $r = $null; $callErr = $null; $raw = $null; $timedOut = $false
    try {
      $r=Invoke-RestMethod "http://127.0.0.1:11434/api/generate" -Method Post -Body $b -ContentType "application/json" -TimeoutSec $WtfTimeoutSec
      # HTTP 200 that is no reply (an "error" field) is a failed call: an ERROR row (external audit 2.5.f)
      $why = Get-BenchReplyProblem $r "ollama"; if ($why) { throw $why }
      $raw=$(if ([string]::IsNullOrWhiteSpace($r.response)) { $r.thinking } else { $r.response })
    } catch { $callErr = Get-BenchCallError $_; $timedOut = Test-BenchTimeout $_ }
    if ($null -ne $callErr) { $rec.response="ERROR: "+$callErr }
    else {
      # The answer goes into the record first; the derived numbers come after it, each on its own, so an
      # exception there cannot turn a delivered answer into an ERROR row.
      $rec.ok_http=$true; $rec.response=$raw; $rec.eval_count=$r.eval_count
      try { if ($r.eval_duration){ $rec.tok_s=[math]::Round($r.eval_count/($r.eval_duration/1e9),1) } } catch {}
      try { $rec.total_s=[math]::Round($r.total_duration/1e9,1) } catch {}
      # the engine left .response empty and the text stored is what it put into .thinking: say so
      if ([string]::IsNullOrWhiteSpace($r.response) -and (-not [string]::IsNullOrWhiteSpace($r.thinking))) { $meta["answer_field"] = "thinking" }
      # an answer AND reasoning: the end of the reasoning stays on record (meta.thinking_tail, external audit 1.3.a)
      Add-BenchThinkingTail $meta $r
    }
    # done_reason ("stop" / "length" as the engine reported it, empty when it gave none), where the model
    # sits and what became of the runner; then whether auto must give up the single card - decided by
    # placement and by whether the stand survived, never by what the answer says.
    $fin = Complete-BenchOllamaCall -P $P -Meta $meta -Reply $r -CallErr $callErr -TimedOut $timedOut -Raw ([string]$raw)
    $after = $fin.after
    if ($after.gpu.ok) { $rec.vram = $after.gpu.vram }
    if ($fin.giveUp) { $discarded = Invoke-BenchOllamaFallback -P $P -Rec $rec -Why $fin.giveUp -TestId $id; continue }
    break
  }
  # the row is written before anything is logged
  if (-not (Add-BenchRow $resF $rec)) { Log ("ROW NOT WRITTEN !! {0} - {1} could not be opened; the row is in {1}.unwritten" -f $id, (Split-Path $resF -Leaf)) }
  if ($null -ne $callErr) { Log ("gen ERR {0}: {1}" -f $id,$callErr) }
  Write-BenchAfterCallLog $P $after $meta $id
  Log ("[{0}/{1}] {2} {3} tok/s={4} evtok={5}" -f $n,$tot,$Model,$id,$rec.tok_s,$rec.eval_count)
}
Flush ([ordered]@{ phase="done"; model=$Model; updated=(Get-Date -Format HH:mm:ss) })
# Release GPU memory before signalling ALL DONE, so the next model never starts on an occupied GPU.
# (This runner used to kill the runtime only on the way IN: caught 08-16, 31.5 GB left on the 5090
# after the qwen3.8 WTF run. Graceful unload is unreliable, so hard-kill both and restart serve.)
$vfin = Reset-BenchOllama $P
Log (Format-BenchVramFreed $vfin)
if (-not (Assert-Rows $resF $Model $tsend "bench_wtf")) { return }
Log "ALL DONE wtf $Model"
