# Benchmark ONE (new) REASONING model across all 10 reasoning-v3 tests via Ollama, Q8 KV.
# Appends tier="reason3" rows to results_reason3.jsonl (build_dashboard_reason.py / build_pdf_reason.py / build_combined.py).
# After this, truncated cells can be re-run with a bigger budget via runbench_retrunc.ps1; those retry rows
# are reported separately and never folded into the score (scoring.py, since its rules of 2026-12-05).
# Usage:  bench_new_reason.ps1 -Model <ollama-tag-or-hf.co/...>
# -KvType: KV cache quantization. Default q8_0 (as always). Pass f16 for archs whose value-head dim is
# not divisible by the q8_0 block size (32), e.g. Kimi-Linear n_embd_head_v=72, which otherwise aborts on load.
#
# Runner set v2 (2026-12-05, first external audit #5 / #7 / #13 / #18) - prompts, token budgets, context sizes
# and answer extraction are untouched; what is new is below. Helpers live in repro_meta.ps1.
# -Devices: which CUDA devices Ollama may use. Default "auto" = the 32 GB card alone (CUDA index 1)
#   when the model plus a margin for KV/compute at the cell's context fits into what is free on it,
#   both cards otherwise. "0,1" (the default until v2) or a single index still work and are taken
#   literally. Why auto: tok/s feeds the tables and breaks ties, and a split across the Gen4 x4
#   OCuLink link is not a micro-cost - ~22% for an ordinary model, and Inkling-2-Mini (depth-recurrent)
#   measured 9.9 tok/s split against 79.7 on the 5090 alone. If auto turns out wrong - Ollama leaves
#   layers on the CPU, or the runner dies on the single card (Qwen4 loads in 20.7 GiB and still ran out
#   of memory there on long generations) - the run goes back to both cards and repeats that cell, once,
#   so auto is never worse than the old default. The attempt that is thrown away is kept, text and all,
#   in discarded_attempts.jsonl; the row that replaces it says so (meta.discarded_attempt) and every
#   later row carries meta.auto_fallback. A reply that Ollama itself cut short while the model is still
#   loaded (its token-repeat guard: HTTP 200, no token count) is NOT such a case: it is what the model
#   produced, it is stored as the cell's row on every device setting alike, and meta.reply_cut names
#   it. If nvidia-smi does not answer, auto means both cards.
# -Samples k: run every cell k times; rows then carry sample = 1..k and resume works per
#   (model, test, sample). Without the argument a protocol run writes its rows exactly as before (no
#   sample field). An explicit -Samples 1 writes sample = 1, so a later -Samples 3 only adds samples 2
#   and 3. A run that writes a sample index is a study, not corpus data: its rows
#   go to results_study_reason3.jsonl, never to results_reason3.jsonl (master_table.py refuses a corpus file
#   that holds a sample index, whichever model the row belongs to).
#   One results file holds one of the two layouts, whatever the model: a run does not start when the
#   file already holds a base row of the other layout (MIXED_SAMPLES), nor when it holds rows of this
#   model under a name that differs only by a trailing ":latest" (MODEL_SPELLING).
# -Sampling protocol|unpinned: protocol (default) sends what was always sent (temperature 0.2, nothing
#   else). unpinned (the old name "vendor" is still accepted) sends NO sampler field; those rows are a
#   study and go to results_study_reason3.jsonl, never to results_reason3.jsonl, and they always carry a sample
#   index (sample = 1 without -Samples: study_table.py refuses a study row that has none). What applies
#   then is decided by the model package, so the row's label is: sampling = "vendor_declared" when the
#   package declares a sampler parameter, "engine_default" when it declares none (Ollama's own defaults ran).
#   One exception to "no sampler field" (third external review, 2026-12-07): a model that has an entry
#   in bench\vendor_cards.json - the values its author published on the model card - and whose package
#   declares no sampler parameter. For it the card's values are SENT, the label is "vendor_card", and
#   each of those values has the source "card" in the row, with the address of the card.
#   The rows a model already has in the results file keep the label they were generated under: a run
#   that would put another label - or the values of a changed card - next to them is refused
#   (MIXED_LABELS; repro_meta.ps1, "one sampler setting per model in a results file"), before anything
#   is started where vendor_cards.json alone decides it, else when the package has been read.
# -DryRun: print the device decision and the request body for the first test, then exit. Starts and
#   stops nothing, calls no server, writes no file; it reads the results file, to say whether a run
#   would be refused.
# Every row's meta records what was sent (temp, top_p, top_k, think - "not sent" for a field the
# request did not carry), what applied (sampler_temperature / _top_p / _top_k / _min_p /
# _repeat_penalty, each with a _source: sent, package, engine-documented),
# the device list the server was started with, VRAM per card before load and after the call, the share
# of the model on GPU, and the stamp of the runner set (meta.runner_set, also under its old key
# meta.protocol_version - the name of the SCRIPTS that generated the row, not the version of the
# scoring rules, which no runner knows). After a call that did not end normally it also records
# what became of the runner (runner_state) and, for HTTP 200 without a token count, what the reply
# looks like (reply_cut: repeat_guard / runner_gone / unknown, with repeat_unit and repeat_count).
# done_reason is on every row (empty when the engine gave none).
#
# Integration pass of 2026-12-06:
# * The runner registers itself as the owner of the GPU lock it runs under (bench_lock.ps1 -Action
#   adopt), like the WTF and retry runners: its model pull may take up to 12 hours (repro_meta.ps1 $script:BenchPullTimeoutSec) and one generation may be
#   silent for 17 minutes or more, so "the logs are quiet" must not be read as "nobody is using the GPUs".
# * Stopping, starting and placing the daemon is done by the functions every runner shares
#   (repro_meta.ps1, "one placement logic"). A model listed in bench\device_overrides.json gets the
#   device list given there instead of the estimate (meta.devices_override says why); an explicit
#   -Devices still wins over that file.
param([Parameter(Mandatory=$true)][string]$Model, [string]$KvType="q8_0", [string[]]$StopOverride=@(), [switch]$Think, [string]$Devices="auto",
      [ValidateRange(1,50)][int]$Samples=1, [ValidateSet("protocol","unpinned","vendor")][string]$Sampling="protocol", [switch]$DryRun)
$ErrorActionPreference = "Continue"
$hasSamples = $PSBoundParameters.ContainsKey("Samples")   # an explicit -Samples puts a sample index on the rows - and so does the unpinned arm, see $sampled
# ValidateSet and -eq ignore case, the readers of the rows do not: the arm is kept in lower case.
# "vendor" is the name the unpinned arm had until 2026-12-06; it means the same run.
# -Devices: blanks and ";" separate devices just as commas do. Deleting the blanks, as the first v2
# round did, turned "0 1" into CUDA_VISIBLE_DEVICES=01 - a device that does not exist.
$Sampling = $Sampling.ToLowerInvariant(); if ($Sampling -eq "vendor") { $Sampling = "unpinned" }; $Devices = (($Devices.Trim() -replace '[\s,;]+', ',').Trim(',')).ToLowerInvariant()

# Ollama normally splits reasoning into .thinking, but some GGUFs carry a template that emits the
# chain of thought into .response and closes it with a BARE </think> - no opening tag. The graders then
# judge "CoT + </think> + answer" as the answer: absurd word counts, "no JSON array", missing fields.
# Measured on gnani-evon-v3.3-30B-A3B (2026-09-30): coding 12/32 -> 22/32, text 4/10 -> 8/10 once the
# tail after the last </think> is taken. (Until 2026-12-11 this comment said the llama.cpp runners had
# this guard since 08-16. They never had: their Strip-Think cuts <think>...</think> pairs only and leaves
# a bare </think> in the stored text; response_norm.strip_think takes the tail at grade time - external
# audit 2.1.b, review ruling.)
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
$bench   = Join-Path $HOME "bench"
$ollama  = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
$statusF = Join-Path $bench "status_newreason.json"
$logF    = Join-Path $bench "run_newreason.log"

$T0 = Get-Date
function Log($m){ if ($DryRun) { return }; Add-Content $logF ("[{0}] {1}" -f (Get-Date -Format HH:mm:ss),$m) -Encoding utf8 }

. (Join-Path $bench "repro_meta.ps1")   # A7: provenance metadata for each result row + the helpers the runners of this set share
# The runners and repro_meta.ps1 are deployed as separate files; an old copy would make every cell fail
# on a missing function AFTER the stand has been taken over. Refuse before touching anything.
if (-not ($script:ReproMetaVersion -ge 10)) {
  if ($DryRun) { Write-Output "DRYRUN REPRO_META_STALE: bench\repro_meta.ps1 is missing or older than this runner needs" } else { Log "REPRO_META_STALE: bench\repro_meta.ps1 is missing or older than this runner needs - aborting (no rows written)" }
  return
}
if ($Devices -ne "auto" -and $Devices -notmatch '^\d+(,\d+)*$') {
  if ($DryRun) { Write-Output "DRYRUN BAD_DEVICES: -Devices must be auto or a list like 0,1" } else { Log "BAD_DEVICES '$Devices' - must be auto or a list like 0,1; aborting (no rows written)" }
  return
}
# Does this run write a sample index on its rows? With -Samples, and always on the unpinned arm (its rows
# are study rows, and a study file is sampled throughout) - one definition for every runner, in repro_meta.ps1.
$sampled = Test-BenchSampledRun $hasSamples $Sampling
# The corpus file takes the rows of a plain protocol run only; a study run (unpinned, or -Samples) goes to the study file.
$resF = Get-BenchResultsFile $bench "results_reason3.jsonl" $Sampling $sampled
$discF = Join-Path $bench "discarded_attempts.jsonl"   # attempts thrown away by the -Devices auto fallback
# Vendor card (third external review, question 6a; repro_meta.ps1 "vendor cards"). Only the unpinned arm
# looks. $card = the entry bench\vendor_cards.json holds for this model, if any; $cardUse = the same
# entry once the run has established that the model package declares no sampler parameter - from then
# on its values are SENT and the rows are labelled vendor_card. A file that cannot be used stops the
# run here, before anything is touched.
$card = $null; $cardUse = $null
if ($Sampling -ne "protocol") {
  $card = Get-BenchVendorCard $Model $bench
  if ($card -and $card["error"]) {
    if ($DryRun) { Write-Output ("DRYRUN BAD_VENDOR_CARDS: " + $card["why"] + "; a run would not start") } else { Log ("BAD_VENDOR_CARDS " + $card["why"] + "; aborting (no rows written, nothing was started)") }
    return
  }
}

$tmap = @{}; $order = @()
foreach ($t in (Get-Content (Join-Path $bench "tests_reason3.json") -Raw -Encoding UTF8 | ConvertFrom-Json).tests) { $tmap[$t.id] = $t; $order += $t.id }
function Ctx-For([string]$id){ return 24576 }

# Where the model sits: one state for the whole run (see repro_meta.ps1, "one placement logic").
$P = New-BenchOllamaPlacement -Model $Model -Requested $Devices -KvType $KvType -BenchDir $bench -OllamaExe $ollama -Log ${function:Log}

# One cell = request body + the record it will be written into. The dry run and the real loop both go
# through here, so what -DryRun prints is what a run sends. meta is filled from the body itself.
function New-Cell([string]$id, [int]$s, [string]$dev, [switch]$Offline){
  $t = $tmap[$id]
  $bh = New-OllamaBody -Model $Model -Prompt $t.prompt -NumCtx (Ctx-For $id) -NumPredict 20000 -Sampling $Sampling -Stop $StopOverride -Think ([bool]$Think) -Card $cardUse
  $sent = Read-BenchSent $bh
  $meta = Repro-Meta $Model $bh.options.num_ctx $bh.options.num_predict $sent.temp -TopP $sent.top_p -TopK $sent.top_k -Think $sent.think -Sampling $Sampling `
            -Devices $dev -DevicesRequested $Devices -VramIdle $P.vramIdle -ProtocolVersion $script:BenchRunnerSet -Samples $(if ($sampled) { $Samples } else { 0 }) -Offline:$Offline -Card $cardUse -CardEntry $card
  Add-BenchPlacementMeta $P $meta
  $rec = [ordered]@{ tier="reason3"; model=$Model; test_id=$id }
  if ($Sampling -ne "protocol") { $rec["sampling"] = $meta["sampling"] }   # the label: vendor_declared / engine_default / vendor_card
  if ($sampled) { $rec["sample"] = $s }
  $rec["ok_http"]=$false; $rec["tok_s"]=0; $rec["eval_count"]=0; $rec["total_s"]=0; $rec["response"]=""; $rec["meta"]=$meta
  return @{ body=$bh; rec=$rec; meta=$meta }
}

# resume: skip cells already recorded. A cell counts as done only if the HTTP call succeeded AND the
# response is not an error/timeout marker; failed cells get retried on re-run. Unit = (model,test), or
# (model,test,sample) for a run that writes a sample index - see Get-BenchResume. The same pass looks
# for a base row of the other layout (sampled / not sampled) anywhere in the file, and for rows of this
# model under a name that differs only by ":latest": such a run is refused here, before anything is
# started (the dry run says so too).
$resume = Get-BenchResume -ResFile $resF -Sampling $Sampling -Sampled $sampled -Tier "reason3" -Model $Model -TestIds $order
$refuse = Get-BenchResumeRefusal $resF $resume $sampled $Model
if ($refuse) {
  if ($DryRun) { Write-Output ("DRYRUN " + $refuse + "; a run would not start") } else { Log ($refuse + "; nothing was started") }
  return
}
# One sampler setting per model in a results file (repro_meta.ps1): the rows this model already has
# keep their label, and a run that would write another one next to them is refused. What
# vendor_cards.json alone decides is decided here, before anything is started (an entry and stored
# engine_default rows; no entry, or an edited one, and stored vendor_card rows); the rest when the label
# of the run is final, below. The dry run says so too.
if ($Sampling -ne "protocol") {
  $labelCheck = Get-BenchLabelCheck -ResFile $resF -Resume $resume -Model $Model -Card $card -Engine "ollama" -Endpoint "native"
  if ($labelCheck.refuse) {
    if ($DryRun) { Write-Output ("DRYRUN " + $labelCheck.refuse + "; a run would not start") } else { Log ($labelCheck.refuse + "; nothing was started") }
    return
  }
}

if ($DryRun) {
  $gpu = Get-BenchGpuState
  $bytes = if ($Devices -eq "auto") { Get-OllamaModelBytes $Model } else { [double]0 }
  $P.vramIdle = $gpu.vram
  Write-Output ("DRYRUN bench_new_reason.ps1  model={0}  suite=reasoning  tier=reason3  tests={1}" -f $Model, $order.Count)
  Write-Output "DRYRUN nothing is started, stopped, requested or written in this mode"
  Write-Output ("DRYRUN mode: sampling={0}  samples={1} ({2})  rows -> {3}" -f $Sampling, $Samples, $(if ($sampled) { "rows carry sample=1..$Samples" } else { "no sample field, as before v2" }), $resF)
  if ($card) { Write-Output ("DRYRUN " + (Format-BenchCardDryRun $card "ollama" "native")) }
  Write-Output ("DRYRUN gpu now: {0}" -f $(if ($gpu.ok) { $gpu.vram + "  (nvidia-smi index, MiB used)" } else { "nvidia-smi unavailable - nominal $($script:BenchBigCardNominalFreeMiB) MiB free on GPU 1 assumed for this printout only; a real run that cannot read nvidia-smi uses both cards" }))
  if ($Devices -eq "auto") { Write-Output ("DRYRUN model size: {0}" -f $(if ($bytes -gt 0) { "$([math]::Round($bytes / 1GB, 2)) GiB (Ollama manifest on disk)" } else { "unknown - no local manifest; a real run asks /api/tags after the pull and decides then" })) }
  $first = $null
  foreach ($c in @($order | ForEach-Object { Ctx-For $_ } | Select-Object -Unique)) {
    $sel = Select-BenchDevices $Devices $bytes $c $KvType $gpu -Nominal -Model $Model -BenchDir $bench
    if ($null -eq $first) { $first = $sel; $P.override = $sel.override }
    Write-Output ("DRYRUN devices for num_ctx {0}: requested={1} -> CUDA_VISIBLE_DEVICES={2} [{3}] - {4}" -f $c, $Devices, $sel.devices, (Get-BenchGpuLabel $sel.devices), $sel.why)
  }
  $cell = New-Cell $order[0] 1 $first.devices -Offline
  # Start-BenchOllamaServe is what sets these two in a real run; here nothing is started, so say what it would set
  $cell.meta["kv_cache"] = $KvType; $cell.meta["flash_attn"] = "1"
  Write-Output ("DRYRUN request for test {0}: POST http://127.0.0.1:11434/api/generate (timeout 1200 s)" -f $order[0])
  Write-Output (ConvertTo-BenchAsciiJson ($cell.body | ConvertTo-Json -Depth 6))
  Write-Output "DRYRUN row skeleton (response and metrics are filled after the call; meta.vram_after_load, meta.gpu_pct and meta.done_reason are measured then):"
  Write-Output ($cell.rec | ConvertTo-Json -Compress -Depth 6)
  return
}

$done = $resume.done

# A run is only real if it left USABLE rows behind. Twice on 2026-09-30 a suite reported success and
# produced nothing: once 52 rows of HTTP 500 after a half-failed pull, once a 20-minute server-startup
# timeout logged as "done". Counting rows for THIS model (not rows written by this invocation, so a
# resumed run that legitimately skips everything still passes) is the only honest completion test.
# v2: only rows of this run's kind count - its sampling arm, and when sampled only rows with a sample
# index up to k - otherwise the other arm of a study file, or the model's old un-indexed rows, would
# let a run that produced nothing signal ALL DONE.
function Assert-Rows([string]$resFile, [string]$model, [int]$expected, [string]$suiteName, [string]$arm = "protocol", [int]$k = 0){
  # the cells of THIS run's own test set that hold an answer, counted as the resume counts them
  # (Measure-BenchDoneCells): until 2026-12-11 rows with eval_count > 0 were counted, so a reply the
  # engine cut made a complete run PARTIAL and two rows of one cell hid a missing one (external
  # audit 2.5.a / 2.5.b); the model name is compared exactly, as every reader does. A cell whose row is
  # a reply a dying runner cut off (meta.reply_cut runner_gone) is a stand failure: named (RUNNER GONE)
  # and not counted as done, as eval_count > 0 had kept it out (review of these fixes, 2026-12-11)
  $cnt = Get-BenchCellCount -ResFile $resFile -Model $model -TestIds $order -Sampling $arm -Sampled ($k -gt 0) -Samples $k -Tier "reason3"
  $gone = @($cnt.gone); $ok = $cnt.done - $gone.Count
  if ($gone.Count) { Log (Format-BenchRunnerGone $suiteName $model $gone $expected $resFile) }
  if ($ok -eq 0) { Log ("NO USABLE ROWS !! {0} {1} - run produced nothing; NOT signalling ALL DONE" -f $suiteName, $model); return $false }
  if ($ok -lt $expected) { Log ("PARTIAL ROWS !! {0} {1} - {2}/{3} usable" -f $suiteName, $model, $ok, $expected) }
  return $true
}

function Flush($s){ ($s|ConvertTo-Json -Compress)|Set-Content $statusF -Encoding utf8 }
# tolerant tag match: Ollama appends ':latest' to HF repos whose quant is in the repo name, so compare ignoring a trailing ':latest'
function Has-Model($have, $m){ $b = $m -replace ':latest$',''; foreach ($h in $have) { if (($h -eq $m) -or (($h -replace ':latest$','') -eq $b)) { return $true } }; return $false }
# GPU lock (audit #16): record this process as the owner of the lock it runs under, before the stand is
# touched. Nothing is taken or released here - the orchestrator does that (LOCKING.md).
Log (Register-BenchLockOwner $bench ("bench_new_reason.ps1 " + $Model))

$sel0 = Enter-BenchOllamaPlacement $P (Ctx-For $order[0])
if (-not $P.up) { Log "SERVE_FAILED: ollama serve did not answer within 60 s - aborting (no rows written)"; $null = Reset-BenchOllama $P; return }   # 2.5.t: not reported as PULL_FAILED any more
Log "serve up; REASONING model=$Model"
Log ("run mode: runner_set={0} sampling={1} samples={2} results={3}" -f $script:BenchRunnerSet, $Sampling, $(if ($sampled) { $Samples } else { "1 (no sample field)" }), (Split-Path $resF -Leaf))
Log ("devices: requested={0} using={1} [{2}] - {3}; idle vram(MiB): {4}" -f $Devices, $P.cur, (Get-BenchGpuLabel $P.cur), $sel0.why, $P.vramIdle)

$have = @((Invoke-RestMethod "http://127.0.0.1:11434/api/tags").models.name)
if (-not (Has-Model $have $Model)) {
  Flush ([ordered]@{ phase="pull"; model=$Model; updated=(Get-Date -Format HH:mm:ss) }); Log "pulling $Model"
  $body=(@{name=$Model;stream=$false}|ConvertTo-Json)
  try { Invoke-RestMethod "http://127.0.0.1:11434/api/pull" -Method Post -Body $body -ContentType "application/json" -TimeoutSec $script:BenchPullTimeoutSec | Out-Null } catch { Log ("pull ERROR: "+$_.Exception.Message) }
  $have = @((Invoke-RestMethod "http://127.0.0.1:11434/api/tags").models.name)
}
if (-not (Has-Model $have $Model)) { Log "PULL_FAILED $Model"; Flush ([ordered]@{ phase="pull_failed"; model=$Model }); $null = Reset-BenchOllama $P; return }   # Reset: 2.5.s
# a model that was not on disk before the pull has a size only now
Sync-BenchOllamaModelSize $P

# What applied to the sampler must be on record before a single cell is generated. A run of the
# unpinned arm is labelled by it (vendor_declared / engine_default), so it does not start when the
# package's parameters or the Ollama version cannot be read. A corpus run goes on and says so.
$meta0 = (New-Cell $order[0] 1 $P.cur).meta
$samplerWhy = Get-BenchSamplerProblem $meta0
if ($samplerWhy) {
  if ($Sampling -ne "protocol") {
    Log ("SAMPLER_UNKNOWN $Model - " + $samplerWhy + "; aborting (no rows written)")
    Flush ([ordered]@{ phase="sampler_unknown"; model=$Model; updated=(Get-Date -Format HH:mm:ss) })
    Log (Format-BenchVramFreed (Reset-BenchOllama $P))
    return
  }
  Log ("WARNING: sampler record incomplete - " + $samplerWhy)
}
# The vendor card: used exactly when that first row says engine_default - the package declares no
# sampler parameter that is in force. Decided once, here. With it the label of the run is final, and
# the rows the model already has in the file must carry that label (and, for vendor_card, the values
# this run sends): otherwise MIXED_LABELS - no request is sent, the daemon is put back, no ALL DONE.
# Only a run that goes on says in its log what the card does, with every value.
$cd = $null
if ($card) { $cd = Resolve-BenchVendorCard $card $meta0 "ollama" "native"; if ($cd.use) { $cardUse = $card } }
if ($Sampling -ne "protocol") {
  $labelCheck = Get-BenchLabelCheck -ResFile $resF -Resume $resume -Model $Model -Card $card -Label $(if ($cardUse) { $script:BenchLabelCard } else { [string]$meta0["sampling"] }) -Engine "ollama" -Endpoint "native"
  if ($labelCheck.refuse) {
    Log ($labelCheck.refuse + "; aborting (no rows written)")
    Flush ([ordered]@{ phase="mixed_labels"; model=$Model; updated=(Get-Date -Format HH:mm:ss) })
    Log (Format-BenchVramFreed (Reset-BenchOllama $P))
    return
  }
  if ($labelCheck.note) { Log $labelCheck.note }
}
if ($cd) { Log $cd.log }

$tot=$order.Count
for ($s=1; $s -le $Samples; $s++) {
  $n=0
  foreach ($id in $order) {
    $n++
    if ($done[$(if ($sampled) { "$Model|$id|$s" } else { "$Model|$id" })]) { continue }
    # -Devices auto decides per context size; every reasoning cell uses 24576, so after the first cell this
    # only acts when a freshly pulled model's size became known or after the fallback.
    Update-BenchOllamaPlacement $P (Ctx-For $id)
    $st = [ordered]@{ phase="test"; model=$Model; test_id=$id; idx=$n; total=$tot; updated=(Get-Date -Format HH:mm:ss) }
    if ($sampled) { $st["sample"]=$s; $st["samples"]=$Samples }
    Flush $st
    $discarded = $null
    for ($attempt=1; $attempt -le 2; $attempt++) {
      $cell = New-Cell $id $s $P.cur
      $rec = $cell.rec; $meta = $cell.meta
      # this row replaces an attempt the auto fallback threw away: the row itself says so
      if ($null -ne $discarded) { $meta["discarded_attempt"] = $discarded }
      # every character outside ASCII as a JSON escape: Windows PowerShell 5.1 posts a text body as
      # ISO-8859-1, and the euro sign of text t02 arrived as "?" until 2026-12-11 (external audit 2.4.a)
      $b = ConvertTo-BenchAsciiJson ($cell.body | ConvertTo-Json -Depth 6)
      $r = $null; $callErr = $null; $raw = $null; $timedOut = $false
      try {
        $r=Invoke-RestMethod "http://127.0.0.1:11434/api/generate" -Method Post -Body $b -ContentType "application/json" -TimeoutSec 1200
        # HTTP 200 that is no reply (an "error" field) is a failed call: an ERROR row (external audit 2.5.f)
        $why = Get-BenchReplyProblem $r "ollama"; if ($why) { throw $why }
        $raw=$(if ([string]::IsNullOrWhiteSpace($r.response)) { $r.thinking } else { $r.response })
      } catch { $callErr = Get-BenchCallError $_; $timedOut = Test-BenchTimeout $_ }
      if ($null -ne $callErr) { $rec.response="ERROR: "+$callErr }
      else {
        # The answer goes into the record first; extraction and the derived numbers come after it, each
        # on its own, so an exception there can no longer turn a delivered answer into an ERROR row.
        $rec.ok_http=$true; $rec.response=$raw; $rec.eval_count=$r.eval_count
        try { $rec.response=(Final-Answer $raw) } catch {}
        try { if ($r.eval_duration){ $rec.tok_s=[math]::Round($r.eval_count/($r.eval_duration/1e9),1) } } catch {}
        try { $rec.total_s=[math]::Round($r.total_duration/1e9,1) } catch {}
        # the engine left .response empty and the text stored is what it put into .thinking: say so,
        # because a grader must be able to tell a delivered answer from reasoning that never ended
        if ([string]::IsNullOrWhiteSpace($r.response) -and (-not [string]::IsNullOrWhiteSpace($r.thinking))) { $meta["answer_field"] = "thinking" }
        # an answer AND reasoning: the end of the reasoning stays on record (meta.thinking_tail, external audit 1.3.a)
        Add-BenchThinkingTail $meta $r
      }
      # done_reason, where it ran and what became of the runner, measured while the model is still loaded
      # (keep-alive 15m): vram_after_load, gpu_pct and - after a failed or incomplete call - runner_state /
      # reply_cut. It is given $raw, not the stored response: answer extraction trims a white-space run.
      # Then the decision whether auto must give up the single card (layers on the CPU, or the runner
      # died there): decided by placement and by whether the stand survived, never by what the answer
      # says. In particular a reply that the engine cut short while the model is still loaded (Ollama's
      # token-repeat guard: HTTP 200, no token count) is this cell's row and is NOT repeated - repeating
      # it would be a second draw that only models sitting on one card get.
      $fin = Complete-BenchOllamaCall -P $P -Meta $meta -Reply $r -CallErr $callErr -TimedOut $timedOut -Raw ([string]$raw)
      $after = $fin.after
      if ($fin.giveUp) {
        # the attempt that is thrown away is written down, text and all, before anything is restarted;
        # the run goes back to both cards for the rest of it and this cell is repeated there, once
        $discarded = Invoke-BenchOllamaFallback -P $P -Rec $rec -Why $fin.giveUp -TestId $id
        continue
      }
      break
    }
    # the row is written before anything else can go wrong; logging comes after
    if (-not (Add-BenchRow $resF $rec)) { Log ("ROW NOT WRITTEN !! {0} - {1} could not be opened; the row is in {1}.unwritten" -f $id, (Split-Path $resF -Leaf)) }
    if ($null -ne $callErr) { Log ("gen ERR {0}: {1}" -f $id,$callErr) }
    Write-BenchAfterCallLog $P $after $meta $id
    Log (("[{0}/{1}] {2} {3} tok/s={4} evtok={5}" -f $n,$tot,$Model,$id,$rec.tok_s,$rec.eval_count) + $(if ($sampled) { " sample=$s/$Samples" } else { "" }))
  }
}
Flush ([ordered]@{ phase="done"; model=$Model; total=$tot; updated=(Get-Date -Format HH:mm:ss) })
$vfin = Reset-BenchOllama $P   # release GPU memory before signalling ALL DONE, so the next model never starts on an occupied GPU
Log (Format-BenchVramFreed $vfin)
if (-not (Assert-Rows $resF $Model ($tot * $Samples) "reasoning" $Sampling $(if ($sampled) { $Samples } else { 0 }))) { return }
# A study run (the unpinned arm, or -Samples) still says ALL DONE (pollers wait for it) but says what it was: its rows are not corpus rows.
Log ("ALL DONE newreason $Model" + $(if ($sampled) { " [study: sampling=$Sampling, rows in $(Split-Path $resF -Leaf)]" } else { "" }))
