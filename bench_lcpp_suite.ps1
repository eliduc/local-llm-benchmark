# Benchmark ONE model on ONE suite via standalone llama.cpp (llama-server), Q8 KV, flash-attn.
# Writes to the SAME canonical result/log/status files as the Ollama runners (bench_new_model / _reason / _text)
# so the normal grabbers (master_table.py / reason / text) pick it up UNCHANGED. Use this for models
# whose architecture is supported by mainline llama.cpp but not (yet) by the installed Ollama build - e.g. Sarvam MoE
# (sarvam_moe merged into llama.cpp 2026-05-09, PR ggml-org/llama.cpp#20275).
#
# Relation to the Ollama runners: same tests files, same tier tags, same temp 0.2, same num_predict per suite.
# NOT the same in three places, all of them now visible in each row's meta instead of only in this file:
# the context is 81920 for every coding test (Ollama: 24576, 81920 only for the two long-context ones) and
# 40960 for text (Ollama: 20480 / 24576); the per-call timeout is 1800 s (Ollama: 1000 / 1000 / 1200); and the
# request also pins top_p 0.9 / top_k 40, which the Ollama path leaves to the engine. Reasoning uses
# --reasoning-format none so <think> stays inline in the response text exactly like Ollama /api/generate
# (graders were written against that raw form). Resume-aware (skips ok cells); detach-safe.
#
# Usage: bench_lcpp_suite.ps1 -Model <label> -Gguf <first-shard.gguf> -Suite <coding|reasoning|text>
#
# Runner set v2 (2026-12-05, first external audit #5 / #7 / #13 / #18) - prompts, token budgets, context sizes
# and response handling are untouched; what is new is below. Helpers live in repro_meta.ps1.
# -Samples k: run every cell k times; rows then carry sample = 1..k and resume works per
#   (model, test, sample). Without the argument a protocol run writes its rows exactly as before (no
#   sample field). An explicit -Samples 1 writes sample = 1, so a later -Samples 3 only adds samples 2
#   and 3. A run that writes a sample index is a study, not corpus data: its rows
#   go to results_study_<suite file>.jsonl, never to the suite's corpus file (master_table.py refuses a corpus file
#   that holds a sample index, whichever model the row belongs to).
#   One results file holds one of the two layouts, whatever the model: a run does not start when the
#   file already holds a base row of the other layout (MIXED_SAMPLES), nor when it holds rows of this
#   model under a name that differs only by a trailing ":latest" (MODEL_SPELLING).
# -Sampling protocol|unpinned: protocol (default) sends what was always sent (0.2 / top_p 0.9 / top_k 40).
#   unpinned (the old name "vendor" is still accepted) sends NO sampler field, so llama-server applies
#   the GGUF's own sampler metadata where the file has any and its built-in defaults otherwise; those
#   rows are a study and go to results_study_<suite file>.jsonl, never to the main results files, and
#   they always carry a sample index (sample = 1 without -Samples: study_table.py refuses a study row
#   that has none). The row's label says which it was: sampling = "vendor_declared" when the GGUF
#   declares a sampler setting (general.sampling.*: one of the five logged values that is in force, or
#   any other key), "engine_default" when it declares none.
#   One exception to "no sampler field" (third external review, 2026-12-07): a model - by the label
#   given with -Model - that has an entry in bench\vendor_cards.json, the values its author published on
#   the model card, and whose GGUF declares no sampler setting that is in force. For it the card's
#   values are SENT, the label is "vendor_card", and each of those values has the source "card".
#   The rows a model already has in the results file keep the label they were generated under: a run
#   that would put another label - or the values of a changed card - next to them is refused
#   (MIXED_LABELS; repro_meta.ps1, "one sampler setting per model in a results file"), before anything
#   is started where vendor_cards.json alone decides it, else when the server has been read.
# -DryRun: print the device decision, the server command line and the request body for the first test,
#   then exit. Starts and stops nothing, calls no server, writes no file; it reads the results file
#   and the GGUF header, to say whether a run would be refused.
# Every row's meta records what was sent (temp, top_p, top_k, think - "not sent" for a field the
# request did not carry), what applied (sampler_temperature / _top_p / _top_k / _min_p /
# _repeat_penalty, each with a _source: sent, package, engine; gguf_sampling is what the file declares),
# the device list the server was started with, VRAM per card before and after load, the server's own
# sampler defaults, and the stamp of the runner set (meta.runner_set, also under its old key
# meta.protocol_version - the name of the SCRIPTS that generated the row, not the version of the
# scoring rules, which no runner knows). When -Devices auto had to give up the single card, every row
# written after that carries meta.auto_fallback, the row that replaces a thrown-away attempt carries
# meta.discarded_attempt, and that attempt itself is kept in discarded_attempts.jsonl. done_reason is on
# every row (empty when the server gave none); a reply without a token count and without a finish
# reason carries meta.reply_cut, as on the Ollama path.
#
# Integration pass of 2026-12-06:
# * The runner registers itself as the owner of the GPU lock it runs under (bench_lock.ps1 -Action
#   adopt), like the WTF and retry runners: one request may be silent for 30 minutes.
# * Stopping, starting and placing the server is done by the functions every runner shares
#   (repro_meta.ps1, "one placement logic"). A model listed in bench\device_overrides.json gets the
#   device list given there instead of the estimate (meta.devices_override says why).
# * The same loop can run another instance set - this is how Benchmark v2.0 is run on llama.cpp
#   (bench_v2.ps1 builds the command line; do not type these by hand):
#   -TestsFile <file[,file]>  tests to run instead of the suite's own. A test's budget_tokens is its
#                             max_tokens; the server context is the largest num_ctx of the set.
#   -ResultsFile <name>       where the rows go (in bench\ unless a full path). Required with -TestsFile.
#                             A corpus file is accepted only for a plain protocol run of a corpus suite
#                             (not another instance set, not the unpinned arm, not -Samples: BAD_ARGS).
#   -Tier <tier>              tier of the rows. Required with -TestsFile.
#   -RunTag <tag>             names the log, the status file and the ALL DONE line: run_<tag>.log,
#                             status_<tag>.json, "ALL DONE <tag> <model>".
#   -TimeoutSec <s>           per-request time limit (default 1800).
#   -Raw                      store the reply as the server sent it (no channel extraction, no <think>
#                             stripping): the v2 checkers do their own normalisation.
param(
  [Parameter(Mandatory=$true)][string]$Model,
  [Parameter(Mandatory=$true)][string]$Gguf,
  [Parameter(Mandatory=$true)][ValidateSet("coding","reasoning","text")][string]$Suite,
  # Which CUDA devices llama.cpp may use. Default "auto" = the 32 GB card alone (CUDA index 1) when the
  # GGUF (all shards) plus a margin for KV/compute at the suite's context fits into what is free on it,
  # both cards otherwise. If the server then fails to come up on one card, or dies there in mid-run
  # (memory can grow during a long generation: Qwen4 loads in 20.7 GiB and still ran out on one card),
  # it is restarted on both and the cell is repeated, once. If nvidia-smi does not answer, auto means
  # both cards. "0,1" (the default until v2) or a single index still work and are taken literally.
  # Why this matters more than it looks: llama.cpp splits the layers across every card it can see,
  # whatever the model size - a 1.7B model occupying 4.4 GB was spread over both cards - so before v2
  # every llama.cpp row crossed the Gen4 x4 OCuLink eGPU link and its tok/s (which feeds the tables and
  # breaks ties) was ~22% low for ordinary models. Inkling-2-Mini (inkling2_loop, depth-recurrent MoE)
  # ran at 9.9 tok/s split across 5080+5090 and 79.7 tok/s on the 5090 alone - an 8x difference, because
  # every loop iteration crosses the link. The split also made the coding context impossible: at ctx 81920
  # the compute buffer wants ~16.3 GiB on device 0, more than the whole 5080, so the server never came
  # up ("graph_reserve: failed to allocate compute buffers"). On the 5090 alone it fits in 26.3 GiB.
  [string]$Devices = "auto",
  [ValidateRange(1,50)][int]$Samples = 1,
  [ValidateSet("protocol","unpinned","vendor")][string]$Sampling = "protocol",
  [switch]$DryRun,
  [string[]]$TestsFile = @(), [string]$ResultsFile = "", [string]$Tier = "", [string]$RunTag = "", [ValidateRange(0,86400)][int]$TimeoutSec = 0, [switch]$Raw
)
$ErrorActionPreference = "Continue"
$hasSamples = $PSBoundParameters.ContainsKey("Samples")   # an explicit -Samples puts a sample index on the rows - and so does the unpinned arm, see $sampled
# ValidateSet and -eq ignore case, the readers of the rows do not: the arm is kept in lower case.
# "vendor" is the name the unpinned arm had until 2026-12-06; it means the same run.
# -Devices: blanks and ";" separate devices just as commas do. Deleting the blanks, as the first v2
# round did, turned "0 1" into CUDA_VISIBLE_DEVICES=01 - a device that does not exist.
$Sampling = $Sampling.ToLowerInvariant(); if ($Sampling -eq "vendor") { $Sampling = "unpinned" }; $Devices = (($Devices.Trim() -replace '[\s,;]+', ',').Trim(',')).ToLowerInvariant()
$TestsFile = @($TestsFile | ForEach-Object { ([string]$_) -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })   # "-File" hands a list over as one string
$custom  = ($TestsFile.Count -gt 0)                      # another instance set than the corpus suite
$tierArg = $Tier                                         # kept aside: PowerShell names ignore case, and $tier below is the suite's own
$timeout = if ($TimeoutSec -gt 0) { $TimeoutSec } else { 1800 }
$bench = Join-Path $HOME "bench"
$srvFile = Join-Path $bench "llamacpp_path.txt"
$srv   = if (Test-Path $srvFile) { ([string](Get-Content $srvFile -Raw)).Trim() } else { "" }

# --- per-suite config: tests, files, tier and token budget mirror the Ollama runners; context does not (see header) ---
switch ($Suite) {
  "coding"    { $testFiles=@("tests_all.json","tests_longctx.json"); $resN="results_new.jsonl";      $logN="run_new.log";       $statN="status_new.json";      $tier="new";     $ctx=81920; $maxTok=20000; $hasVram=$true }
  "reasoning" { $testFiles=@("tests_reason3.json");                   $resN="results_reason3.jsonl"; $logN="run_newreason.log";  $statN="status_newreason.json"; $tier="reason3"; $ctx=24576; $maxTok=20000; $hasVram=$false }
  "text"      { $testFiles=@("tests_text.json");                      $resN="results_text.jsonl";    $logN="run_newtext.log";    $statN="status_newtext.json";  $tier="text";    $ctx=40960; $maxTok=16000; $hasVram=$false }
}
if ($tierArg) { $tier = $tierArg }
if ($RunTag) { $logN = "run_" + $RunTag + ".log"; $statN = "status_" + $RunTag + ".json" }
$doneWord = if ($RunTag) { $RunTag } else { $Suite }
$logF=Join-Path $bench $logN; $statusF=Join-Path $bench $statN
function Log($m){ if ($DryRun) { return }; Add-Content $logF ("[{0}] {1}" -f (Get-Date -Format HH:mm:ss),$m) -Encoding utf8 }

. (Join-Path $bench "repro_meta.ps1")   # the helpers shared with the Ollama runners of this set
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
# Where the aggregators read the corpus, only rows of a plain protocol run of a corpus suite may go:
# never rows of another instance set, of the unpinned arm, or with a sample index (Get-BenchResultsFileProblem).
$badArgs = ""
if ($custom -and (-not $ResultsFile)) { $badArgs = "-TestsFile needs -ResultsFile (rows of another instance set must not go to $resN)" }
elseif ($ResultsFile -and (Get-BenchResultsFileProblem $ResultsFile $custom $sampled $Sampling)) { $badArgs = Get-BenchResultsFileProblem $ResultsFile $custom $sampled $Sampling }
elseif ($custom -and (-not $tierArg)) { $badArgs = "-TestsFile needs -Tier (rows of another instance set must not carry a corpus tier)" }
if ($badArgs) {
  if ($DryRun) { Write-Output ("DRYRUN BAD_ARGS: " + $badArgs) } else { Log ("BAD_ARGS " + $badArgs + "; aborting (no rows written)") }
  return
}
$explicitRes = [bool]$ResultsFile
# Vendor card (third external review, question 6a; repro_meta.ps1 "vendor cards"). Only the unpinned arm
# looks. $card = the entry bench\vendor_cards.json holds for this model, if any; $cardUse = the same
# entry once the run has established that the GGUF declares no sampler setting that is in force - from then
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
$resF = if ($explicitRes) { $(if ([IO.Path]::IsPathRooted($ResultsFile)) { $ResultsFile } else { Join-Path $bench $ResultsFile }) } else { Get-BenchResultsFile $bench $resN $Sampling $sampled }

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
  $cnt = Get-BenchCellCount -ResFile $resFile -Model $model -TestIds $order -Sampling $arm -Sampled ($k -gt 0) -Samples $k -Tier $tier
  $gone = @($cnt.gone); $ok = $cnt.done - $gone.Count
  if ($gone.Count) { Log (Format-BenchRunnerGone $suiteName $model $gone $expected $resFile) }
  if ($ok -eq 0) { Log ("NO USABLE ROWS !! {0} {1} - run produced nothing; NOT signalling ALL DONE" -f $suiteName, $model); return $false }
  if ($ok -lt $expected) { Log ("PARTIAL ROWS !! {0} {1} - {2}/{3} usable" -f $suiteName, $model, $ok, $expected) }
  return $true
}

function Flush($s){ ($s|ConvertTo-Json -Compress)|Set-Content $statusF -Encoding utf8 }
# Some models answer in an OpenAI-harmony-style MULTI-CHANNEL format:
#   to=self<|message|> ...internal analysis... <|eom|><|start|>assistant to=user<|message|> ...answer... <|eot|>
# With --reasoning-format none the whole envelope arrives in one string, so format-strict graders
# (JSON / exact / structural) see the analysis channel + special tokens and fail cells the model got
# RIGHT (Muse-Glimmer text scored 5/10 instead of 9/10 before this). Keep only the final to=user channel.
function Final-Channel([string]$r){
  # response_norm.final_channel, exactly (repro_meta.ps1 Get-BenchFinalChannel): until 2026-12-11 this
  # copy lacked the <|end|> / <|return|> ends and the named "final" channel (external audit 2.1.b).
  # A reply that also holds a reasoning marker of any dialect response_norm folds is kept as it came: the
  # readers look for the channel outside the closed reasoning only (response_norm.normalize, protocol v4.2,
  # audit 3.1.3), and a channel the model quoted while thinking is not its answer. This copy cannot see
  # the reasoning, so the readers cut such a reply at grade time (integration of the fixes, 2026-12-12).
  if ($r -match '(?i)</?think>|</?thinking>|</?seed:think>|</?ifm\|think|<\|content_thinking\|>|<\|end_message\|>|<\|channel>|<channel\|>') { return $r }
  return (Get-BenchFinalChannel $r)
}
# BACKEND PARITY with the Ollama runners. Ollama's /api/generate puts reasoning in a separate `.thinking`
# field and leaves `.response` clean; llama.cpp with --reasoning-format none keeps <think> INLINE, so the
# format-strict TEXT graders end up judging the reasoning too. Qwen3.8-27B lost 5 text cells that way -
# e.g. it wrote the banned word "May" while thinking, though its actual answer was correct (5/10 vs 10/10).
# Coding rows are NOT cut since 2026-12-11 (external audit 2.1.a): the cut erased the closing </think> of an
# unfinished reply and with it the marker grader.answer_text reads, so the draft inside was graded.
# If stripping would leave nothing (a truncated cell with no closing tag) the original text is kept.
# Only <think>...</think> pairs are cut (Remove-BenchThinkBlocks = response_norm._drop_think_blocks): a bare
# </think> with no opening tag, and the other dialects, stay in the stored text for the readers to cut.
function Strip-Think([string]$r){
  if ([string]::IsNullOrEmpty($r)) { return $r }
  $s = (Remove-BenchThinkBlocks $r).Trim()
  if ([string]::IsNullOrWhiteSpace($s)) { return $r }
  return $s
}

# load tests
$tmap=@{}; $order=@(); $testsDoc=$null
if ($custom) {
  $tt = $null
  try { $tt = Read-BenchTests $TestsFile $bench } catch { $tt = $null }
  if (($null -eq $tt) -or ($tt.order.Count -eq 0)) {
    if ($DryRun) { Write-Output ("DRYRUN TESTS_MISSING: cannot read " + ($TestsFile -join ", ")) } else { Log ("TESTS_MISSING cannot read " + ($TestsFile -join ", ") + "; aborting (no rows written)") }
    return
  }
  $tmap = $tt.map; $order = $tt.order; $testsDoc = $tt.doc
  # llama.cpp fixes the context when the server starts: one server for the whole set, at its largest num_ctx
  $big = 0; foreach ($id in $order) { if ($tmap[$id].num_ctx -and ([int]$tmap[$id].num_ctx -gt $big)) { $big = [int]$tmap[$id].num_ctx } }
  if ($big -gt 0) { $ctx = $big }
} else {
  foreach ($tf in $testFiles) { foreach ($t in (Get-Content (Join-Path $bench $tf) -Raw -Encoding UTF8 | ConvertFrom-Json).tests) { $tmap[$t.id]=$t; $order+=$t.id } }
}
# token budget of a cell: the suite's, or the test's own in another instance set
function Predict-For([string]$id){
  if ($custom -and $tmap[$id].budget_tokens) { return [int]$tmap[$id].budget_tokens }
  return $maxTok
}

$srvArgs=@("-m",$Gguf,"--ctx-size","$ctx","--flash-attn","on","--cache-type-k","q8_0","--cache-type-v","q8_0",
  "--n-gpu-layers","99","--host","127.0.0.1","--port","8080","--jinja","--reasoning-format","none","-np","1")
$rel = if ($srv) { try { Split-Path (Split-Path $srv -Parent) -Leaf } catch { "?" } } else { "?" }
$ggufName = Split-Path $Gguf -Leaf

# Where the model sits: one state for the whole run (see repro_meta.ps1, "one placement logic").
$P = New-BenchLcppPlacement -Model $Model -Gguf $Gguf -Requested $Devices -Ctx $ctx -SrvExe $srv -SrvArgs $srvArgs -BenchDir $bench -Log ${function:Log} -What ("suite=" + $Suite) -Polls 240

# One cell = request body + the record it will be written into. The dry run and the real loop both go
# through here, so what -DryRun prints is what a run sends. The sampler values in meta are read back
# from the body itself; devices and VRAM are what the server was started with / measured after load.
function New-Cell([string]$id, [int]$s){
  $t = $tmap[$id]
  $bh = New-LcppBody -Prompt $t.prompt -MaxTokens (Predict-For $id) -Sampling $Sampling -Card $cardUse
  $sent = Read-BenchSent $bh
  $meta = New-BenchLcppMeta -P $P -Release $rel -NumPredict $bh.max_tokens -Sent $sent -Sampling $Sampling -Samples $(if ($sampled) { $Samples } else { 0 }) -Offline:$DryRun -Card $cardUse -CardEntry $card
  if ($custom) {
    # which instance set this row belongs to, and the time limit it ran under
    if ($testsDoc.suite) { $meta["suite"] = [string]$testsDoc.suite }
    if ($testsDoc.benchmark) { $meta["benchmark"] = [string]$testsDoc.benchmark }   # the generation of TASK SETS the file says it is (v2.0 today) - not the runner set, not the scoring rules
    if ($null -ne $testsDoc.seed) { $meta["tests_seed"] = $testsDoc.seed }
    if ($testsDoc.set) { $meta["tests_set"] = [string]$testsDoc.set }               # which instance set of the suite the file says it is (live / public)
    $meta["tests_file"] = (@($TestsFile | ForEach-Object { Split-Path $_ -Leaf }) -join ",")
    $meta["timeout_s"] = $timeout
  }
  $rec=[ordered]@{tier=$tier;model=$Model;test_id=$id}
  if ($Sampling -ne "protocol") { $rec["sampling"] = $meta["sampling"] }   # the label: vendor_declared / engine_default / vendor_card
  if ($sampled) { $rec["sample"] = $s }
  $rec["ok_http"]=$false; $rec["tok_s"]=0; $rec["eval_count"]=0; $rec["total_s"]=0; $rec["response"]=""; $rec["meta"]=$meta
  if ($hasVram){ $rec["vram"]=$P.smi }
  return @{ body=$bh; rec=$rec; meta=$meta }
}
# The body as it goes on the wire, every character outside ASCII as a JSON escape. Windows PowerShell 5.1
# posts a text body as ISO-8859-1: a character outside it arrives as "?". Until 2026-12-11 only another
# instance set was escaped and the corpus suites kept sending what they always sent - the euro sign of
# text t02 as "?" (external audit 2.4.a); the corpus rows already stored keep that prompt.
function Body-Json($bh){ return (ConvertTo-BenchAsciiJson ($bh | ConvertTo-Json -Depth 6)) }

# resume: a cell is done only if the HTTP call succeeded AND the response is not an ERROR marker; failed
# cells retry. Unit = (model,test), or (model,test,sample) for a run that writes a sample index - see
# Get-BenchResume. The same pass looks for a base row of the other layout (sampled / not sampled)
# anywhere in the file, and for rows of this model under a name that differs only by ":latest": such a
# run is refused here, before anything is started.
$resume = Get-BenchResume -ResFile $resF -Sampling $Sampling -Sampled $sampled -Tier $tier -Model $Model -TestIds $order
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
  $labelCheck = Get-BenchLabelCheck -ResFile $resF -Resume $resume -Model $Model -Card $card -Engine "llama.cpp" -Endpoint "openai"
  if ($labelCheck.refuse) {
    if ($DryRun) { Write-Output ("DRYRUN " + $labelCheck.refuse + "; a run would not start") } else { Log ($labelCheck.refuse + "; nothing was started") }
    return
  }
}
# What the GGUF declares about sampling (general.sampling.*), read from its header: it decides the label
# of an unpinned run (vendor_declared / engine_default), so such a run does not start on a file whose
# header cannot be read. Looked at before the stand is touched; the dry run reports it.
$P.ggufDecl = Get-BenchGgufSampling $Gguf
$ggufWhy = if (($Sampling -ne "protocol") -and (-not $P.ggufDecl.ok)) { "SAMPLER_UNKNOWN $ggufName - an unpinned run is labelled by what the GGUF declares about sampling, and its header could not be read: " + $P.ggufDecl.why } else { "" }

if ($DryRun) {
  $gpu = Get-BenchGpuState
  $bytes = if ($Devices -eq "auto") { Get-GgufBytes $Gguf } else { [double]0 }
  $sel = Select-BenchDevices $Devices $bytes $ctx "q8_0" $gpu -Nominal -Model $Model -BenchDir $bench
  $P.cur = $sel.devices; $P.override = $sel.override; $P.vramIdle = $gpu.vram; $P.vramLoaded = "(measured after the server is up)"; $P.srvDefaults = "(read from /props after the server is up)"
  Write-Output ("DRYRUN bench_lcpp_suite.ps1  model={0}  suite={1}  tier={2}  tests={3}" -f $Model, $(if ($custom) { $doneWord } else { $Suite }), $tier, $order.Count)
  Write-Output "DRYRUN nothing is started, stopped, requested or written in this mode"
  Write-Output ("DRYRUN mode: sampling={0}  samples={1} ({2})  rows -> {3}" -f $Sampling, $Samples, $(if ($sampled) { "rows carry sample=1..$Samples" } else { "no sample field, as before v2" }), $resF)
  Write-Output ("DRYRUN gpu now: {0}" -f $(if ($gpu.ok) { $gpu.vram + "  (nvidia-smi index, MiB used)" } else { "nvidia-smi unavailable - nominal $($script:BenchBigCardNominalFreeMiB) MiB free on GPU 1 assumed for this printout only; a real run that cannot read nvidia-smi uses both cards" }))
  if ($Devices -eq "auto") { Write-Output ("DRYRUN model size: {0}" -f $(if ($bytes -gt 0) { "$([math]::Round($bytes / 1GB, 2)) GiB (all shards of $ggufName)" } else { "unknown - gguf not found" })) }
  Write-Output ("DRYRUN devices for ctx {0}: requested={1} -> CUDA_VISIBLE_DEVICES={2} [{3}] - {4}" -f $ctx, $Devices, $sel.devices, (Get-BenchGpuLabel $sel.devices), $sel.why)
  Write-Output ("DRYRUN server: {0} {1}" -f $(if ($srv) { $srv } else { "<llama-server path from bench\llamacpp_path.txt>" }), ($srvArgs -join " "))
  Write-Output ("DRYRUN sampler metadata of the GGUF (general.sampling.*): {0}" -f $(if ($P.ggufDecl.ok) { $P.ggufDecl.text } else { "not read - " + $P.ggufDecl.why }))
  if ($ggufWhy) { Write-Output ("DRYRUN " + $ggufWhy + "; a run would not start") }
  if ($card) { Write-Output ("DRYRUN " + (Format-BenchCardDryRun $card "llama.cpp" "openai")) }
  $cell = New-Cell $order[0] 1
  Write-Output ("DRYRUN log -> {0}   status -> {1}   ALL DONE line: 'ALL DONE {2} {3}'" -f (Split-Path $logF -Leaf), (Split-Path $statusF -Leaf), $doneWord, $Model)
  Write-Output ("DRYRUN request for test {0}: POST http://127.0.0.1:8080/v1/chat/completions (timeout {1} s)" -f $order[0], $timeout)
  Write-Output (Body-Json $cell.body)
  Write-Output "DRYRUN row skeleton (response, metrics and meta.done_reason are filled after the call):"
  Write-Output ($cell.rec | ConvertTo-Json -Compress -Depth 6)
  return
}

if ((-not $srv) -or (-not (Test-Path $srv)))  { Log "LCPP_MISSING: llama-server path not found (run install_llamacpp.ps1)"; Flush ([ordered]@{phase="error";op="llama-server missing"}); return }
if (-not (Test-Path $Gguf)) { Log "GGUF_MISSING $Gguf"; Flush ([ordered]@{phase="error";op="gguf missing"}); return }
if ($ggufWhy) { Log ($ggufWhy + "; aborting (no rows written, nothing was started)"); Flush ([ordered]@{phase="error";op="gguf sampler metadata unreadable"}); return }

$done = $resume.done

$T0=Get-Date

# GPU lock (audit #16): record this process as the owner of the lock it runs under, before the stand is
# touched. Nothing is taken or released here - the orchestrator does that (LOCKING.md).
Log (Register-BenchLockOwner $bench ("bench_lcpp_suite.ps1 " + $Model + " " + $doneWord))

# free GPUs (kill ollama + any llama-server), decide the device list, then start our llama.cpp server.
# auto said "fits one card" and the server disagreed: back to both cards rather than lose the run.
Log ("run mode: runner_set={0} sampling={1} samples={2} results={3}" -f $script:BenchRunnerSet, $Sampling, $(if ($sampled) { $Samples } else { "1 (no sample field)" }), (Split-Path $resF -Leaf))
Flush ([ordered]@{phase="loading";model=$Model;suite=$Suite;op="server start + KV alloc";updated=(Get-Date -Format HH:mm:ss)})
$null = Enter-BenchLcppPlacement $P
if (-not $P.up){ Log "SERVER_FAILED to start (see lcpp_err.log)"; Flush ([ordered]@{phase="error";op="server failed"}); return }

# What applied to the sampler must be on record before a single cell is generated. A run of the
# unpinned arm is labelled by it (vendor_declared / engine_default), and every row of another instance
# set (Benchmark v2.0) must carry the five effective values - so such a run does not go on when the
# server's settings (/props) cannot be read. A corpus run goes on and says so.
$meta0 = (New-Cell $order[0] 1).meta
$samplerWhy = Get-BenchSamplerProblem $meta0
if ($samplerWhy) {
  if ($custom -or ($Sampling -ne "protocol")) {
    Log ("SAMPLER_UNKNOWN $Model - " + $samplerWhy + "; aborting (no rows written)")
    Flush ([ordered]@{phase="error";op="sampler settings unknown"})
    Log (Format-BenchVramFreed (Reset-BenchLcpp $P))
    return
  }
  Log ("WARNING: sampler record incomplete - " + $samplerWhy)
}
# The vendor card: used exactly when that first row says engine_default - the GGUF declares no sampler
# setting that is in force. Decided once, here. With it the label of the run is final, and the rows the
# model already has in the file must carry that label (and, for vendor_card, the values this run
# sends): otherwise MIXED_LABELS - no request is sent, the server is stopped, no ALL DONE. Only a run
# that goes on says in its log what the card does, with every value.
$cd = $null
if ($card) { $cd = Resolve-BenchVendorCard $card $meta0 "llama.cpp" "openai"; if ($cd.use) { $cardUse = $card } }
if ($Sampling -ne "protocol") {
  $labelCheck = Get-BenchLabelCheck -ResFile $resF -Resume $resume -Model $Model -Card $card -Label $(if ($cardUse) { $script:BenchLabelCard } else { [string]$meta0["sampling"] }) -Engine "llama.cpp" -Endpoint "openai"
  if ($labelCheck.refuse) {
    Log ($labelCheck.refuse + "; aborting (no rows written)")
    Flush ([ordered]@{phase="error";op="mixed labels"})
    Log (Format-BenchVramFreed (Reset-BenchLcpp $P))
    return
  }
  if ($labelCheck.note) { Log $labelCheck.note }
}
if ($cd) { Log $cd.log }

# A cell whose stored rows are failed calls is generated again - the resume rule - while a cell that
# ended as a wrong answer never is. How often that happens is said, as in bench_new_model.ps1: the new
# row carries meta.redrawn_after_error, and the log gets one line with the total when the loop has ended.
$generated = 0; $redrawn = @()
$tot=$order.Count
for ($s=1; $s -le $Samples; $s++) {
  $n=0
  foreach ($id in $order) {
    $n++
    $ckey = $(if ($sampled) { "$Model|$id|$s" } else { "$Model|$id" })
    if ($done[$ckey]) { continue }
    $errBefore = Get-BenchErrorRows $resume $ckey
    $st = [ordered]@{phase="test";model=$Model;suite=$Suite;test_id=$id;idx=$n;total=$tot;vram=$P.smi;elapsed_min=[math]::Round(((Get-Date)-$T0).TotalMinutes,1);updated=(Get-Date -Format HH:mm:ss)}
    if ($sampled) { $st["sample"]=$s; $st["samples"]=$Samples }
    Flush $st
    $discarded = $null
    for ($attempt=1; $attempt -le 2; $attempt++) {
      $cell = New-Cell $id $s
      $rec = $cell.rec
      # this row replaces an attempt the auto fallback threw away: the row itself says so
      if ($null -ne $discarded) { $cell.meta["discarded_attempt"] = $discarded }
      # ... or a sample that had ended as a failed call in an earlier run
      if ($errBefore -gt 0) { $cell.meta["redrawn_after_error"] = $errBefore }
      $body = Body-Json $cell.body
      $r = $null; $callErr = $null; $resp = $null; $timedOut = $false
      try {
        $r=Invoke-RestMethod -Uri "http://127.0.0.1:8080/v1/chat/completions" -Method Post -Body $body -ContentType "application/json" -TimeoutSec $timeout
        # HTTP 200 that is no reply - an "error" field, no choices - is a failed call, an ERROR row drawn
        # again by the next run; until 2026-12-11 it was stored as an empty answer (external audit 2.5.f)
        $why = Get-BenchReplyProblem $r "llama.cpp"; if ($why) { throw $why }
        $msg=$r.choices[0].message
        # blank content is no content; when both fields are there the reasoning goes between <think>
        # tags in front of the content, where the graders cut it (Get-BenchLcppText, 2.5.c)
        $resp = (Get-BenchLcppText $msg).text
      } catch { $callErr = [string]$_.Exception.Message; $timedOut = Test-BenchTimeout $_ }
      if ($null -ne $callErr) { $rec.response="ERROR: "+$callErr }
      else {
        # The answer goes into the record first; channel/think handling and the derived numbers come after
        # it, each on its own, so an exception there can no longer turn a delivered answer into an ERROR row.
        $rec.ok_http=$true; $rec.response=$resp
        # coding rows are stored as they came: grader.answer_text cuts the reasoning at grade time and
        # knows markers this cut erased (external audit 2.1.a / 2.1.c, 2026-12-11); text and reasoning
        # rows are cut as response_norm.final_channel and _drop_think_blocks cut them - the first two steps
        # of what the readers do anyway; the dialects and the close-only </think> are left to the readers
        # (strip_think at grade time), and an analysis-only reply loses its marker here as it does there
        if ((-not $Raw) -and ($Suite -ne "coding")) { try { $rec.response=(Strip-Think (Final-Channel $resp)) } catch {} }
        try { $rec.eval_count=$r.usage.completion_tokens } catch {}
        try { if ($r.timings -and $r.timings.predicted_per_second){ $rec.tok_s=[math]::Round($r.timings.predicted_per_second,1) } } catch {}
        try { if ($r.timings){ $rec.total_s=[math]::Round((($r.timings.prompt_ms+$r.timings.predicted_ms)/1000),1) } } catch {}
        # stop / length as the server reported it (same key as the Ollama rows), the prompt tokens it
        # counted, and - for a reply without a token count and without a finish reason - reply_cut
        $am = Get-BenchLcppAfterCall -Reply $r -Text ([string]$resp)
        foreach ($k in @($am.Keys)) { $cell.meta[$k] = $am[$k] }
      }
      if (-not $cell.meta.Contains("done_reason")) { $cell.meta["done_reason"] = "" }   # a failed call: no reply, no reason
      # auto put the model on one card and the server died there in mid-run - memory can grow during a
      # long generation, so "it loaded" is not "it fits". The old default would have run this cell, so
      # go back to both cards and repeat it, once. Decided by the server being gone (a failed call that
      # was not the client's own timeout, and /health no longer answering), never by an answer.
      # The cell's meta is $cell.meta: $meta exists only inside New-Cell, and read here it was $null, so
      # a reply cut with the server gone was kept and the fallback came one cell later (2.5.q; final
      # check of the merged fixes, 2026-12-12).
      $fb = Invoke-BenchLcppFallback -P $P -Rec $rec -CallErr $callErr -TimedOut $timedOut -TestId $id -Meta $cell.meta
      if (($null -ne $fb) -and $fb.repeat) { $discarded = $fb.note; continue }
      break
    }
    # the row is written before anything else can go wrong; logging comes after
    if (-not (Add-BenchRow $resF $rec)) { Log ("ROW NOT WRITTEN !! {0} - {1} could not be opened; the row is in {1}.unwritten" -f $id, (Split-Path $resF -Leaf)) }
    if ($cell.meta.Contains("reply_cut")) { Log ("INCOMPLETE REPLY {0}: HTTP 200 without a token count; reply_cut={1}; stored as the cell's row" -f $id, $cell.meta["reply_cut"]) }
    if ($null -ne $callErr) { Log ("gen ERR {0}: {1}" -f $id,$callErr) }
    Log (("[{0}/{1}] {2} {3} tok/s={4} evtok={5}" -f $n,$tot,$Model,$id,$rec.tok_s,$rec.eval_count) + $(if ($sampled) { " sample=$s/$Samples" } else { "" }))
    $generated++; if ($errBefore -gt 0) { $redrawn += $(if ($sampled) { "$id sample $s" } else { $id }) }
  }
}
Log (Format-BenchRedraw $generated $redrawn "Each such row carries meta.redrawn_after_error, the number of those earlier rows")
Flush ([ordered]@{phase="done";model=$Model;suite=$Suite;total=$tot;elapsed_min=[math]::Round(((Get-Date)-$T0).TotalMinutes,1);updated=(Get-Date -Format HH:mm:ss)})
# free VRAM before signalling ALL DONE (parity with the Ollama runners): hard-kill the server - the OS
# releases all GPU memory - then wait for the cards to drain and log the reading. A run that picked the
# 32 GB card by itself does not leave CUDA_VISIBLE_DEVICES=1 behind in the calling shell.
$vfin = Reset-BenchLcpp $P
Log (Format-BenchVramFreed $vfin)
if (-not (Assert-Rows $resF $Model ($tot * $Samples) $(if ($custom) { $doneWord } else { "bench_lcpp_suite" }) $Sampling $(if ($sampled) { $Samples } else { 0 }))) { return }
# A study run still says ALL DONE (pollers wait for it) but says what it was: its rows are not corpus rows.
Log (("ALL DONE {0} {1}" -f $doneWord,$Model) + $(if ($sampled -and (-not $explicitRes)) { " [study: sampling=$Sampling, rows in $(Split-Path $resF -Leaf)]" } else { "" }))
