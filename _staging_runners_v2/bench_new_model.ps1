# Benchmark ONE (new) model across all 32 tests via Ollama, Q8 KV + flash attn.
# Appends to results_new.jsonl (picked up by master_table.py / build_report.py).
# Usage:  bench_new_model.ps1 -Model <ollama-tag>
# -KvType: KV cache quantization. Default q8_0 (as always). Some archs have a value-head dim that the
# q8_0 block size (32) does not divide (e.g. Kimi-Linear n_embd_head_v=72) and llama-server aborts on
# load -> pass -KvType f16 for those.
#
# Runner set v2 (2026-12-05, first external audit #5 / #7 / #13 / #18) - prompts, token budgets, context sizes
# and response handling are untouched; what is new is below. Helpers live in repro_meta.ps1.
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
#   it. If nvidia-smi does not answer, auto means both cards. A model listed in
#   bench\device_overrides.json gets the device list given there instead of the estimate
#   (meta.devices_override says why); an explicit -Devices still wins over that file.
# -Samples k: run every cell k times; rows then carry sample = 1..k and resume works per
#   (model, test, sample). Without the argument a protocol run writes its rows exactly as before (no
#   sample field). An explicit -Samples 1 writes sample = 1, so a later -Samples 3 only adds samples 2
#   and 3. A run that writes a sample index is a study, not corpus data: its rows
#   go to results_study_new.jsonl, never to results_new.jsonl (master_table.py refuses a corpus file
#   that holds a sample index, whichever model the row belongs to).
#   One results file holds one of the two layouts, whatever the model: a run does not start when the
#   file already holds a base row of the other layout (MIXED_SAMPLES), nor when it holds rows of this
#   model under a name that differs only by a trailing ":latest" (MODEL_SPELLING).
# -Sampling protocol|unpinned: protocol (default) sends what was always sent (temperature 0.2, nothing
#   else). unpinned (the old name "vendor" is still accepted) sends NO sampler field; those rows are a
#   study and go to results_study_new.jsonl, never to results_new.jsonl, and they always carry a sample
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
# of the model on GPU, done_reason (empty when the engine gave none) and the stamp of the runner set
# (meta.runner_set, also under its old key meta.protocol_version - the name of the SCRIPTS that
# generated the row, not the version of the scoring rules, which no runner knows). After a call
# that did not end normally it also records what became of the runner (runner_state) and, for HTTP 200
# without a token count, what the reply looks like (reply_cut: repeat_guard / runner_gone / unknown,
# with repeat_unit and repeat_count).
#
# Integration pass of 2026-12-06:
# * The runner registers itself as the owner of the GPU lock it runs under (bench_lock.ps1 -Action
#   adopt), like the WTF and retry runners: its model pull may take up to 12 hours (repro_meta.ps1 $script:BenchPullTimeoutSec) and one generation may be
#   silent for 17 minutes, so "the logs are quiet" must not be read as "nobody is using the GPUs".
# * The same loop can run another instance set - this is how Benchmark v2.0 is run (bench_v2.ps1
#   builds the command line; do not type these by hand):
#   -TestsFile <file[,file]>  tests to run instead of tests_all.json + tests_longctx.json. A test's own
#                             num_ctx and budget_tokens are used when it has them.
#   -ResultsFile <name>       where the rows go (in bench\ unless a full path). Required with -TestsFile.
#                             One of the three corpus files is accepted only for a plain protocol run
#                             of the corpus suite: rows of another instance set, of the unpinned arm,
#                             or with a sample index must not land where the aggregators read (BAD_ARGS).
#   -Tier <tier>              tier of the rows (default "new").
#   -RunTag <tag>             names the log, the status file and the ALL DONE line: run_<tag>.log,
#                             status_<tag>.json, "ALL DONE <tag> <model>".
#   -TimeoutSec <s>           per-request time limit (default 1000).
param([Parameter(Mandatory=$true)][string]$Model, [string]$KvType="q8_0", [string[]]$StopOverride=@(), [switch]$Think, [string]$Devices="auto",
      [ValidateRange(1,50)][int]$Samples=1, [ValidateSet("protocol","unpinned","vendor")][string]$Sampling="protocol", [switch]$DryRun,
      [string[]]$TestsFile=@(), [string]$ResultsFile="", [string]$Tier="", [string]$RunTag="", [ValidateRange(0,86400)][int]$TimeoutSec=0)
$ErrorActionPreference = "Continue"
$hasSamples = $PSBoundParameters.ContainsKey("Samples")   # an explicit -Samples puts a sample index on the rows - and so does the unpinned arm, see $sampled
# ValidateSet and -eq ignore case, the readers of the rows do not: the arm is kept in lower case.
# "vendor" is the name the unpinned arm had until 2026-12-06; it means the same run.
# -Devices: blanks and ";" separate devices just as commas do. Deleting the blanks, as the first v2
# round did, turned "0 1" into CUDA_VISIBLE_DEVICES=01 - a device that does not exist.
$Sampling = $Sampling.ToLowerInvariant(); if ($Sampling -eq "vendor") { $Sampling = "unpinned" }; $Devices = (($Devices.Trim() -replace '[\s,;]+', ',').Trim(',')).ToLowerInvariant()
$TestsFile = @($TestsFile | ForEach-Object { ([string]$_) -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })   # "-File" hands a list over as one string
$custom  = ($TestsFile.Count -gt 0)                      # another instance set than the corpus suite
$tierName = if ($Tier) { $Tier } else { "new" }
$tag      = if ($RunTag) { $RunTag } else { "new" }
$timeout  = if ($TimeoutSec -gt 0) { $TimeoutSec } else { 1000 }

# DELIBERATELY NOT normalised here, unlike the text/reasoning runners. Measured across the corpus
# 2026-09-30: taking only the tail after </think> costs the CODING suite 13 models a point and gains
# 3, because grader.py's extract_code_candidates already tries up to 3 fenced blocks and a working
# draft often sits INSIDE the chain of thought - truncating throws those candidates away. This is the
# evidence behind the long-standing "normalize is text+reasoning ONLY, never results_new" rule.
# (The v2 suites want exactly this too: their checkers do their own normalisation and ask for the
# response as the engine sent it.)
$bench   = Join-Path $HOME "bench"
$ollama  = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
$statusF = Join-Path $bench ("status_" + $tag + ".json")
$logF    = Join-Path $bench ("run_" + $tag + ".log")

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
# Where the aggregators read the corpus, only rows of a plain protocol run of the corpus suite may go:
# never rows of another instance set, of the unpinned arm, or with a sample index (Get-BenchResultsFileProblem).
$badArgs = ""
if ($custom -and (-not $ResultsFile)) { $badArgs = "-TestsFile needs -ResultsFile (rows of another instance set must not go to results_new.jsonl)" }
elseif ($ResultsFile -and (Get-BenchResultsFileProblem $ResultsFile $custom $sampled $Sampling)) { $badArgs = Get-BenchResultsFileProblem $ResultsFile $custom $sampled $Sampling }
elseif ($custom -and (-not $Tier)) { $badArgs = "-TestsFile needs -Tier (rows of another instance set must not carry the corpus tier 'new')" }
if ($badArgs) {
  if ($DryRun) { Write-Output ("DRYRUN BAD_ARGS: " + $badArgs) } else { Log ("BAD_ARGS " + $badArgs + "; aborting (no rows written)") }
  return
}
$explicitRes = [bool]$ResultsFile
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
$resF = if ($explicitRes) { $(if ([IO.Path]::IsPathRooted($ResultsFile)) { $ResultsFile } else { Join-Path $bench $ResultsFile }) } else { Get-BenchResultsFile $bench "results_new.jsonl" $Sampling $sampled }

$tmap = @{}; $order = @(); $testsDoc = $null
if ($custom) {
  $tt = $null
  try { $tt = Read-BenchTests $TestsFile $bench } catch { $tt = $null }
  if (($null -eq $tt) -or ($tt.order.Count -eq 0)) {
    if ($DryRun) { Write-Output ("DRYRUN TESTS_MISSING: cannot read " + ($TestsFile -join ", ")) } else { Log ("TESTS_MISSING cannot read " + ($TestsFile -join ", ") + "; aborting (no rows written)") }
    return
  }
  $tmap = $tt.map; $order = $tt.order; $testsDoc = $tt.doc
} else {
  foreach ($tf in @("tests_all.json","tests_longctx.json")) {  # WTF ceiling tasks run separately via bench_wtf.ps1 @150k (20k here would false-truncate them)
    # read as UTF-8, as every other runner reads its tests (external audit 2.4.b, 2026-12-11)
    foreach ($t in (Get-Content (Join-Path $bench $tf) -Raw -Encoding UTF8 | ConvertFrom-Json).tests) { $tmap[$t.id] = $t; $order += $t.id }
  }
}
# Context and token budget of a cell. The corpus suite: 81920 for the two long-context tests, 24576
# otherwise, 20000 tokens for all. Another instance set: the test's own num_ctx / budget_tokens.
function Ctx-For([string]$id){
  if ($custom -and $tmap[$id].num_ctx) { return [int]$tmap[$id].num_ctx }
  if ($id -like "t_longctx*") { return 81920 } else { return 24576 }
}
function Predict-For([string]$id){
  if ($custom -and $tmap[$id].budget_tokens) { return [int]$tmap[$id].budget_tokens }
  return 20000
}

# Where the model sits: one state for the whole run (see repro_meta.ps1, "one placement logic").
$P = New-BenchOllamaPlacement -Model $Model -Requested $Devices -KvType $KvType -BenchDir $bench -OllamaExe $ollama -Log ${function:Log}

# One cell = request body + the record it will be written into. The dry run and the real loop both go
# through here, so what -DryRun prints is what a run sends. meta is filled from the body itself.
function New-Cell([string]$id, [int]$s, [string]$dev, [switch]$Offline){
  $t = $tmap[$id]
  $bh = New-OllamaBody -Model $Model -Prompt $t.prompt -NumCtx (Ctx-For $id) -NumPredict (Predict-For $id) -Sampling $Sampling -Stop $StopOverride -Think ([bool]$Think) -Card $cardUse
  $sent = Read-BenchSent $bh
  $meta = Repro-Meta $Model $bh.options.num_ctx $bh.options.num_predict $sent.temp -TopP $sent.top_p -TopK $sent.top_k -Think $sent.think -Sampling $Sampling `
            -Devices $dev -DevicesRequested $Devices -VramIdle $P.vramIdle -ProtocolVersion $script:BenchRunnerSet -Samples $(if ($sampled) { $Samples } else { 0 }) -Offline:$Offline -Card $cardUse -CardEntry $card
  Add-BenchPlacementMeta $P $meta
  if ($custom) {
    # which instance set this row belongs to, and the time limit it ran under
    if ($testsDoc.suite) { $meta["suite"] = [string]$testsDoc.suite }
    if ($testsDoc.benchmark) { $meta["benchmark"] = [string]$testsDoc.benchmark }   # the generation of TASK SETS the file says it is (v2.0 today) - not the runner set, not the scoring rules
    if ($null -ne $testsDoc.seed) { $meta["tests_seed"] = $testsDoc.seed }
    if ($testsDoc.set) { $meta["tests_set"] = [string]$testsDoc.set }               # which instance set of the suite the file says it is (live / public)
    $meta["tests_file"] = (@($TestsFile | ForEach-Object { Split-Path $_ -Leaf }) -join ",")
    $meta["timeout_s"] = $timeout
  }
  $rec = [ordered]@{ tier=$tierName; model=$Model; test_id=$id }
  if ($Sampling -ne "protocol") { $rec["sampling"] = $meta["sampling"] }   # the label: vendor_declared / engine_default / vendor_card
  if ($sampled) { $rec["sample"] = $s }
  $rec["ok_http"]=$false; $rec["tok_s"]=0; $rec["eval_count"]=0; $rec["total_s"]=0; $rec["vram"]=""; $rec["response"]=""; $rec["meta"]=$meta
  return @{ body=$bh; rec=$rec; meta=$meta }
}
# The body as it goes on the wire, every character outside ASCII as a JSON escape. Windows PowerShell 5.1
# posts a text body as ISO-8859-1: a character outside it arrives as "?". Until 2026-12-11 only another
# instance set was escaped and the corpus suites kept sending what they always sent - the euro sign of
# text t02 as "?" (external audit 2.4.a); the corpus rows already stored keep that prompt.
function Body-Json($bh){ return (ConvertTo-BenchAsciiJson ($bh | ConvertTo-Json -Depth 6)) }

# resume: skip cells already recorded. A cell counts as done only if the HTTP call succeeded AND the
# response is not an error/timeout marker; failed cells get retried on re-run. Unit = (model,test), or
# (model,test,sample) for a run that writes a sample index - see Get-BenchResume. The same pass looks
# for a base row of the other layout (sampled / not sampled) anywhere in the file, and for rows of this
# model under a name that differs only by ":latest": such a run is refused here, before anything is
# started (the dry run says so too).
$resume = Get-BenchResume -ResFile $resF -Sampling $Sampling -Sampled $sampled -Tier $tierName -Model $Model -TestIds $order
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
  Write-Output ("DRYRUN bench_new_model.ps1  model={0}  suite={1}  tier={2}  tests={3}" -f $Model, $(if ($custom) { $tag } else { "coding" }), $tierName, $order.Count)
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
  Write-Output ("DRYRUN log -> {0}   status -> {1}   ALL DONE line: 'ALL DONE {2} {3}'" -f (Split-Path $logF -Leaf), (Split-Path $statusF -Leaf), $tag, $Model)
  Write-Output ("DRYRUN request for test {0}: POST http://127.0.0.1:11434/api/generate (timeout {1} s)" -f $order[0], $timeout)
  Write-Output (Body-Json $cell.body)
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
  $cnt = Get-BenchCellCount -ResFile $resFile -Model $model -TestIds $order -Sampling $arm -Sampled ($k -gt 0) -Samples $k -Tier $tierName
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
Log (Register-BenchLockOwner $bench ("bench_new_model.ps1 " + $Model + $(if ($RunTag) { " [" + $RunTag + "]" } else { "" })))

$sel0 = Enter-BenchOllamaPlacement $P (Ctx-For $order[0])
if (-not $P.up) { Log "SERVE_FAILED: ollama serve did not answer within 60 s - aborting (no rows written)"; $null = Reset-BenchOllama $P; return }   # 2.5.t: not reported as PULL_FAILED any more
Log "serve up; model=$Model"
Log ("run mode: runner_set={0} sampling={1} samples={2} results={3}" -f $script:BenchRunnerSet, $Sampling, $(if ($sampled) { $Samples } else { "1 (no sample field)" }), (Split-Path $resF -Leaf))
Log ("devices: requested={0} using={1} [{2}] - {3}; idle vram(MiB): {4}" -f $Devices, $P.cur, (Get-BenchGpuLabel $P.cur), $sel0.why, $P.vramIdle)

# pull if missing
$have = @((Invoke-RestMethod "http://127.0.0.1:11434/api/tags").models.name)
if (-not (Has-Model $have $Model)) {
  Flush ([ordered]@{ phase="pull"; model=$Model; updated=(Get-Date -Format HH:mm:ss) })
  Log "pulling $Model"
  $body=(@{name=$Model;stream=$false}|ConvertTo-Json)
  try { Invoke-RestMethod "http://127.0.0.1:11434/api/pull" -Method Post -Body $body -ContentType "application/json" -TimeoutSec $script:BenchPullTimeoutSec | Out-Null } catch { Log ("pull ERROR: "+$_.Exception.Message) }
}

# verify present; bail if pull failed - otherwise the loop writes 32 ERROR rows that grade as a fake 0/32
# C1 success criterion: running with a nonexistent tag must log 'PULL_FAILED' and write 0 rows to results_new.jsonl
$have = @((Invoke-RestMethod "http://127.0.0.1:11434/api/tags").models.name)
if (-not (Has-Model $have $Model)) {
  Flush ([ordered]@{ phase="pull_failed"; model=$Model; updated=(Get-Date -Format HH:mm:ss) })
  Log "PULL_FAILED $Model - not in tags after pull; aborting (no rows written)"
  $null = Reset-BenchOllama $P   # 2.5.s: the daemon this run started goes back to both cards, its environment is removed
  return
}
# a model that was not on disk before the pull has a size only now
Sync-BenchOllamaModelSize $P

# What applied to the sampler must be on record before a single cell is generated. A run of the
# unpinned arm is labelled by it (vendor_declared / engine_default), and every row of another instance
# set (Benchmark v2.0) must carry the five effective values - so such a run does not start when the
# package's parameters or the Ollama version cannot be read. A corpus run goes on and says so.
$meta0 = (New-Cell $order[0] 1 $P.cur).meta
$samplerWhy = Get-BenchSamplerProblem $meta0
if ($samplerWhy) {
  if ($custom -or ($Sampling -ne "protocol")) {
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

# A cell whose stored rows are failed calls (a time limit, an HTTP error) is generated again - the
# resume rule - while a cell that ended as a wrong answer never is. How often that happens is said, so
# that it is in the data: the new row carries meta.redrawn_after_error (the number of ERROR rows the
# cell had when this run started), and the log gets one line with the total when the loop has ended.
$generated = 0; $redrawn = @()
$tot=$order.Count
for ($s=1; $s -le $Samples; $s++) {
  $n=0
  foreach ($id in $order) {
    $n++
    $ckey = $(if ($sampled) { "$Model|$id|$s" } else { "$Model|$id" })
    if ($done[$ckey]) { continue }
    $errBefore = Get-BenchErrorRows $resume $ckey
    # -Devices auto decides per context size: the long-context cells need far more KV than the others,
    # and Ollama reloads the model for them anyway. With an explicit list this is a no-op.
    Update-BenchOllamaPlacement $P (Ctx-For $id)
    $st = [ordered]@{ phase="test"; model=$Model; test_id=$id; idx=$n; total=$tot; elapsed_min=[math]::Round(((Get-Date)-$T0).TotalMinutes,1); updated=(Get-Date -Format HH:mm:ss) }
    if ($sampled) { $st["sample"]=$s; $st["samples"]=$Samples }
    Flush $st
    $discarded = $null
    for ($attempt=1; $attempt -le 2; $attempt++) {
      $cell = New-Cell $id $s $P.cur
      $rec = $cell.rec; $meta = $cell.meta
      # this row replaces an attempt the auto fallback threw away: the row itself says so
      if ($null -ne $discarded) { $meta["discarded_attempt"] = $discarded }
      # ... or a sample that had ended as a failed call in an earlier run
      if ($errBefore -gt 0) { $meta["redrawn_after_error"] = $errBefore }
      $b = Body-Json $cell.body
      $r = $null; $callErr = $null; $raw = $null; $timedOut = $false
      try {
        $r=Invoke-RestMethod "http://127.0.0.1:11434/api/generate" -Method Post -Body $b -ContentType "application/json" -TimeoutSec $timeout
        # HTTP 200 that is no reply (an "error" field) is a failed call: an ERROR row (external audit 2.5.f)
        $why = Get-BenchReplyProblem $r "ollama"; if ($why) { throw $why }
        $raw=$(if ([string]::IsNullOrWhiteSpace($r.response)) { $r.thinking } else { $r.response })
      } catch { $callErr = Get-BenchCallError $_; $timedOut = Test-BenchTimeout $_ }
      if ($null -ne $callErr) { $rec.response="ERROR: "+$callErr }
      else {
        # The answer goes into the record first; the derived numbers are computed after it, each on its
        # own, so an exception in arithmetic can no longer turn a delivered answer into an ERROR row.
        $rec.ok_http=$true; $rec.response=$raw; $rec.eval_count=$r.eval_count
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
      if ($after.gpu.ok) { $rec.vram = $after.gpu.vram }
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
    Log (("[{0}/{1}] {2} {3} tok/s={4}" -f $n,$tot,$Model,$id,$rec.tok_s) + $(if ($sampled) { " sample=$s/$Samples" } else { "" }))
    $generated++; if ($errBefore -gt 0) { $redrawn += $(if ($sampled) { "$id sample $s" } else { $id }) }
  }
}
Log (Format-BenchRedraw $generated $redrawn "Each such row carries meta.redrawn_after_error, the number of those earlier rows")
Flush ([ordered]@{ phase="done"; model=$Model; total=$tot; elapsed_min=[math]::Round(((Get-Date)-$T0).TotalMinutes,1); updated=(Get-Date -Format HH:mm:ss) })
$vfin = Reset-BenchOllama $P   # release GPU memory before signalling ALL DONE, so the next model never starts on an occupied GPU
Log (Format-BenchVramFreed $vfin)
if (-not (Assert-Rows $resF $Model ($tot * $Samples) $(if ($custom) { $tag } else { "coding" }) $Sampling $(if ($sampled) { $Samples } else { 0 }))) { return }
# A study run (the unpinned arm, or -Samples) still says ALL DONE (pollers wait for it) but says what it was: its rows are not corpus rows.
Log ("ALL DONE $tag $Model" + $(if ($sampled -and (-not $explicitRes)) { " [study: sampling=$Sampling, rows in $(Split-Path $resF -Leaf)]" } else { "" }))
