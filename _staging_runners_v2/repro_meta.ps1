# Shared reproducibility metadata for result rows (A7) + the helpers shared by the runners of runner set v2.
# Dot-source this in a runner, then attach the ordered hashtable returned by Repro-Meta to each result
# record's 'meta' field. The Ollama version and per-model digest are fetched once and cached; the rest
# is cheap. Grading tools ignore 'meta' - it is provenance only (which engine + which exact weights +
# what sampling produced this row, and since v2 also where it ran).
#
# Runner set v2 (2026-12-05, first external audit #5 / #7 / #13 / #18). What changed and why:
#   * meta used to carry a literal temp next to the request literal and a hard-coded gpus label, so it
#     could not show that the Ollama path sends temperature only while llama.cpp also pins top_p/top_k,
#     nor on which card a model actually ran. Now the sampler values are READ BACK from the request
#     body that is about to be sent (Read-BenchSent), and devices / VRAM are measured.
#   * tok/s feeds the tables and breaks ties, and a split across the OCuLink link costs ~22% for an
#     ordinary model and 8x for a depth-recurrent one, so the runners now pick the 32 GB card alone
#     when the model fits there (Select-BenchDevices).
#   * k samples per cell and a vendor-sampling study arm need one shared definition of "this cell is
#     done" (Get-BenchDone) and of where study rows go (Get-BenchResultsFile).
# Repair after the review of 2026-12-05 (file version 3):
#   * A reply that Ollama's own token-repeat guard cut short (HTTP 200, no token count, model still
#     loaded) was taken for a dead runner and, under -Devices auto on one card, thrown away and drawn
#     again. It is now the cell's row on every device setting (Get-BenchFallbackReason rule 3,
#     Get-BenchRunnerState, Get-BenchRepeatTail, Get-OllamaAfterCall).
#   * What a row can now say about such things: meta.runner_state, meta.reply_cut, meta.repeat_unit /
#     repeat_count, meta.placement_warning; and about a repeat the -Devices auto fallback did make:
#     meta.auto_fallback, meta.discarded_attempt (New-BenchDiscardNote; the attempt itself goes to
#     discarded_attempts.jsonl).
#   * nvidia-smi is asked with a time limit (Invoke-BenchSmi).
# Integration pass of 2026-12-06 (file version 4) - one placement logic for EVERY runner:
#   * The glue that used to be written out in each base runner (stop the servers, read the idle cards,
#     decide, start, measure after each call, go back to both cards and repeat the cell once) now lives
#     here: New-/Enter-/Update-BenchOllamaPlacement, Complete-BenchOllamaCall, Invoke-BenchOllamaFallback,
#     Reset-BenchOllama and their llama.cpp counterparts (New-/Enter-BenchLcppPlacement,
#     Invoke-BenchLcppFallback, Get-BenchLcppAfterCall). The WTF and retry runners, which pinned both
#     cards, call the same functions, so meta.devices in every row is what was measured for that row.
#   * Per-model override (Get-BenchDeviceOverride, bench\device_overrides.json): a model that fits one
#     card on paper and does not in practice (Qwen4) is sent to both cards without first dying there.
#   * Add-BenchRow writes result rows: UTF-8 without a byte-order mark (a new results file used to start
#     with one, which two of the v2 checkers cannot read) and with a retry while another program holds
#     the file (a reader used to make the runner drop the row).
#   * meta.engine, meta.prompt_tokens, meta.answer_field; done_reason on every row, failed calls included.
#     (Repair after review, same day: meta.answer_field is written by the llama.cpp runners too -
#     "reasoning_content" / "reasoning_content+content", through Get-BenchLcppAfterCall.)
# Second external review, 2026-12-06 (file version 5):
#   * Finding 6. The arm that sends no sampler field was called "vendor", and a row of it said
#     temp = "engine default" - both a claim about what applied, and both wrong for part of the models:
#     where the package declares nothing the ENGINE's defaults produced the row, and where it declares a
#     temperature that is not an engine default. Now the arm is "unpinned" (what the runner does), the
#     row's label is "vendor_declared" or "engine_default" (what applied), a field that was not sent says
#     "not sent", and every row carries the effective temperature / top_p / top_k / min_p /
#     repeat_penalty with the source of each (meta.sampler_*, see "sampler settings that applied").
#   * Finding 4. A results file is either one generation per cell or sampled throughout: a run that would
#     put rows of the other layout next to stored ones is refused (Get-BenchResume, MIXED_SAMPLES).
#   * Finding 7. A reply the engine cut short stores eval_count null, never 0 (Add-BenchRow).
# Repair after the review of that pass, same day (file version 6):
#   * The layout check was per model and cell while its message and the documents spoke of the file: a
#     sampled run of a model without rows was let into a corpus file full of plain rows, and
#     master_table.py then refuses that file. Now it is the file: the resume pass refuses a run when the
#     file holds a base row of the other layout from ANY model (Get-BenchResume), and a run that writes a
#     sample index is never routed to a corpus file (Get-BenchResultsFile, Test-BenchCorpusFile).
#   * A stored model name that differs from -Model only by a trailing ":latest" is reported (.alias):
#     the runners refuse, because the rows would start a second "model" for the same weights.
#   * Add-BenchRow decides "cut short" from the row itself, not only from a marker set earlier.
#   * The label of an unpinned row counts every sampler parameter a package can declare, not only the
#     five that are logged (Test-BenchSamplerName); what is declared outside the five is said in
#     meta.sampler_note, and so is a declared seed.
# Third external review, 2026-12-07 (file version 7):
#   * Finding 3 - what a row is stamped with. meta.protocol_version was never the version of the
#     scoring rules: a row is generated before it is scored, and the scoring rules have a version of
#     their own that changes without a single row being generated (bench\scoring.py PROTOCOL_VERSION).
#     The stamp is the name of the RUNNER SET that generated the row. It keeps its key, and the row now
#     also says it under a key that names what it is: meta.runner_set, with meta.runner_lib = the version
#     of this file (Add-BenchStamp). No runner knows, writes or logs the version of the scoring rules.
#   * Question 6a - vendor cards. A model whose package declares no sampler parameter, while its author
#     published official values in the author's own repository, is no longer run on the engine's
#     defaults: when bench\vendor_cards.json has an entry for the model, a run of the unpinned arm SENDS
#     those values, the row is labelled "vendor_card" and each value is recorded with the source "card"
#     and the address it was read at (see "vendor cards" below; what may be entered is the strict rule
#     stated there).
# Repair after the review of that pass, same day (file version 8):
#   * One sampler setting per model in a results file. The three labels of the unpinned arm are one arm,
#     and the resume pass counted a stored row for its ARM only. An entry added to vendor_cards.json
#     after a model's first run therefore put engine_default and vendor_card samples into one cell (or,
#     with every cell done, changed nothing while the log said the card's values were being sent); an
#     entry removed or edited between runs did the same the other way round. Now the resume pass reports
#     the labels and card values of the model's stored rows (Get-BenchResume .labels / .cards) and a run
#     that would write another label, or other card values, is refused (Get-BenchLabelCheck,
#     MIXED_LABELS) - see "one sampler setting per model in a results file" below.
#   * vendor_cards.json: a 'date' must be a day that exists; a value that is not a number type is
#     refused in words (a JSON date used to end in a cast error).
#   * ConvertTo-BenchNativeArg: Windows PowerShell 5.1 puts quotes around an argument that holds a blank
#     and leaves a backslash at its end as it is, so the closing quote was read as part of the text and
#     the arguments after it were swallowed.
# Integration pass after that repair, same day (file version 9):
#   * Annulled tests (Get-BenchAnnulment, Split-BenchAnnulled). A test definition may carry
#     "annulled": {"date", "reason"} - the task itself turned out to be defective; master_table.py
#     counts it in no score and no total. The WTF runners sent such a task all the same; they no longer
#     do. The field is read by the rule master_table.annulment() applies (see "annulled tests" below;
#     repaired the same evening after the review of that pass, the version number unchanged: the
#     file of the pass was copied to no machine but the workstation, where no runner starts).
#   * The resume pass also reports the cells whose stored rows are failed calls (Get-BenchResume
#     .failed). Such a cell is generated again by every later run - that has always been the resume
#     rule - and a runner can now say how many of the samples it generated replace an ERROR row
#     (Get-BenchErrorRows, Format-BenchRedraw; the row says it as meta.redrawn_after_error).
#   * meta.host is the name the machine gives itself (Get-BenchHost). Until then every row said
#     one fixed word, wherever it had been generated.
# External audit of the public repository, 2026-12-11 (file version 10). Each item names the audit's
# claim; the runners of the set need this version (they refuse an older copy):
#   * 2.2.a / 2.2.b - one spelling per model, letter case included. The resume pass compared the stored
#     name with -Model ignoring case, while every Python reader compares it exactly: rows of
#     "Qwen4:latest" resumed under "qwen4:latest" skipped the old cells and wrote the new ones under the
#     other spelling - two half models in the tables. A name that differs only in case or by ":latest"
#     is now MODEL_SPELLING; the maps of the pass compare keys exactly (ordinal).
#   * 2.2.c - an "ERROR:" marker is told in its exact case (Python: startswith("ERROR:")); a model's own
#     answer that begins "error: ..." is an answer.
#   * 2.5.g / 2.5.h - the layout test reads the key "sample" with a value, not the word anywhere in the
#     line; a retry row (tier *_big, meta.retrunc) never marks a base cell done.
#   * 2.5.a / 2.5.b - Measure-BenchDoneCells: the completion test of the base runners counts the distinct
#     cells of the run's own test set that the resume counts as done, as bench_wtf.ps1 has done since
#     2026-12-05 (eval_count > 0 is no longer asked: a reply the engine cut is an answer, not a failure).
#     A cell whose answer row a dying runner cut off (meta.reply_cut "runner_gone") is a stand failure:
#     Get-BenchCellCount names such cells (.gone), the base runners log RUNNER GONE and do not count
#     them as done - as eval_count > 0 did not (review of the audit fixes, 2026-12-11).
#   * 2.1.a-d - Remove-BenchThinkBlocks (one pass over the tags, not the lazy regex that rescans the text
#     from every unclosed tag) and Get-BenchFinalChannel (the END set and the named "final" channel of
#     response_norm.final_channel, and its generic <|message|> fallback - a text with no marker at all
#     is kept as it came). They do what response_norm.final_channel and _drop_think_blocks do, no more:
#     strip_think's dialect folding and its close-only </think> rule stay with the readers.
#   * 2.5.c - Get-BenchLcppText: blank content is no content; reasoning and content are stored with the
#     reasoning between <think> tags, so that the graders can cut it.
#   * 2.5.f - Get-BenchReplyProblem: HTTP 200 with an "error" field, without a reply object or (llama.cpp)
#     without choices is a failed call, an ERROR row, drawn again by the next run.
#   * 2.5.e - Start-BenchLcppServer quotes an argument with white space (a GGUF path with a blank). No
#     argument the runners pass can hold a double quote (a Windows path cannot, the rest are fixed words).
#   * 2.5.k - a failed /api/show, /api/version or /api/tags answer is not kept: the next row asks again.
#   * 2.5.l - a whole-number top_k of a vendor card is handed over as an integer ("20", never "20.0").
#   * 2.5.o - Wait-BenchGpuIdle waits for a stable residual below $script:BenchIdleDrainedMiB on every
#     card; the reading says when it timed out (meta.idle_not_drained).
#   * 2.5.p / 2.5.q - llama.cpp fallback: a reply cut with the server gone falls back like a failed call;
#     a restart that fails leaves no reading of the dead server in the meta.
#   * 2.5.r - before the model was ever in place, an HTTP error (4xx / 5xx) gives up the single card only
#     when its text - the server's error body included (Get-BenchCallError) - names memory or a runner
#     that died while loading; other failures before the load (no answer at all) fall back as before.
#     An HTTP 200 that is no reply (Get-BenchReplyProblem) is an answer of the server too and is read
#     the same way (review of the audit fixes, 2026-12-11).
#   * 2.5.t - Start-BenchOllamaServe says whether the daemon came up ($P.up); the runners stop with
#     SERVE_FAILED instead of reporting PULL_FAILED.
#   * 2.5.y - Get-BenchRowBudget: a recorded budget that is not a positive whole number is no budget -
#     any of the three fields, as scoring.budget / budget_problem read them.
#   * 2.5.aa - numbers in meta.sampler_note are written with Format-BenchNumber (0.95, never 0,95).
#   * 2.5.ab - $script:BenchPullTimeoutSec: a model pull has a time limit (12 h), well under the lock's
#     last-resort age of 168 h.
#   * 1.3.a - Add-BenchThinkingTail: an Ollama reply that has an answer AND reasoning keeps the last
#     12,000 characters of the reasoning in meta.thinking_tail (the loop detector reads it).
# Everything here is plain ASCII on purpose: Windows PowerShell 5.1 reads a BOM-less file as ANSI.

$script:ReproMetaVersion     = 10           # runners refuse to start against an older copy of this file
# THE STAMP. Every row this set writes carries the name of the RUNNER SET that generated it:
#   meta.runner_set        "v2" - the set of runner scripts this file belongs to
#   meta.runner_lib        the version of this file (ReproMetaVersion), to tell revisions of the set apart
#   meta.protocol_version  the same word as meta.runner_set, under the key the stamp has had since
#                          2026-12-05. The key is kept because stored rows, the agentic harness and
#                          master_table.py (which tells the rows of the 2026-12-05 study by it) use it.
# It is NOT the version of the scoring rules. Those are versioned in bench\scoring.py (PROTOCOL_VERSION,
# with its history), on the grading workstation; a runner generates a row before anything scores it and
# does not know that version, so it neither writes nor logs it. "Benchmark v2.0" is something else
# again: the name of the new TASK SETS (bench\v2\<suite>), which a row names in meta.suite / its tier.
$script:BenchRunnerSet       = "v2"
$script:BenchProtocolVersion = $script:BenchRunnerSet   # the name this variable had until 2026-12-07 (runners of file version 6 pass it)
$script:BenchNotSent         = "not sent"   # meta.temp / top_p / top_k / think of a field the request did NOT carry
$script:BenchEngineDefault   = $script:BenchNotSent   # the name this marker had while its text was "engine default"
$script:BenchBigCard         = "1"          # CUDA index (PCI_BUS_ID order) of the 32 GB RTX 5090
$script:BenchBothCards       = "0,1"        # the long-standing stand configuration (pre-v2 default)

# --- fit estimate for -Devices auto -----------------------------------------------------------------
# need = model bytes + fixed overhead + growth per context token. Measured on this stand (llama.cpp,
# q8_0 KV, nvidia-smi after load, ctx 81920 vs 131072 / 24576 vs 81920): memory grows by 16-49 KiB per
# context token for most models and by ~115 KiB for the two worst (K2-Horizon-MoVA-36B 115, Inkling-2-Mini
# 116 - KV plus the compute buffer, which is what the hand KV calculation missed on 2026-11-25). 128 is
# therefore the conservative end, not a typical value: an over-estimate only sends a border-line model
# to both cards (the old behaviour), an under-estimate is caught after load by the runners' fallback.
$script:BenchKvKiBPerToken   = 128          # q8_0 KV; f16 KV is twice as large
$script:BenchFixedMiB        = 1536         # CUDA context + compute buffers at small context
# Used only when nvidia-smi cannot be asked (dry run on another machine): the 5090 reports 32607 MiB
# and the desktop holds up to ~2.2 GiB of it at idle ("1, 2212" is the commonest idle reading).
$script:BenchBigCardNominalFreeMiB = 30000
# The 5090 reports 32607 MiB, the 5080 16303: anything under this at CUDA index 1 is not the big card.
$script:BenchBigCardMinTotalMiB    = 24000
# nvidia-smi normally answers in a fraction of a second. It is asked between receiving an answer and
# writing its row, and it can hang when the eGPU drops off the bus, so the wait is bounded.
$script:BenchSmiTimeoutSec   = 20
# A card that holds this much more than at idle holds (part of) a model: the smallest model of the
# corpus takes well over 1 GiB with its context, a bare CUDA context about 0.4 GiB.
$script:BenchModelHeldMiB    = 768
# Memory this far above idle on a card the server was NOT given is not desktop noise.
$script:BenchForeignHeldMiB  = 1536
# Ollama cuts a generation by itself when one token (compared after trimming white space) comes more
# than 30 times in a row; the 31 repeats that were already forwarded are what the reply ends in.
$script:BenchRepeatGuardRun  = 31
# A model pull (POST /api/pull, stream=false) gives up after this many SECONDS (external audit 2.5.ab,
# 2026-12-11). The runners passed -TimeoutSec 7200000: two hours written in milliseconds, which Windows
# PowerShell 5.1 clamps to Int32.MaxValue ms (24.86 days) - no limit in practice, and longer than the
# lock's last-resort age (bench_lock.ps1 -MaxAgeHours 168), after which another session may take the
# lock from this live runner. 12 h is far above any pull seen on the stand and far below 168 h.
$script:BenchPullTimeoutSec  = 43200
# Wait-BenchGpuIdle: a card counts as drained when it holds at most this much and two readings in a row
# agree within $script:BenchIdleStableMiB (external audit 2.5.o). The desktop holds up to ~2.2 GiB of
# the 5090 at idle; a model, even the smallest, holds well over 3 GiB with its context.
$script:BenchIdleDrainedMiB  = 3072
$script:BenchIdleStableMiB   = 64
# Add-BenchThinkingTail: how much of an Ollama reply's reasoning field a row keeps when the reply also
# has an answer - the window the loop detector of the pilot check reads (external audit 1.3.a).
$script:BenchThinkingTailChars = 12000

$script:_reproOllamaVer = $null
$script:_reproDigest    = @{}
$script:_reproParams    = @{}

# Writes the stamp into a row's meta (see THE STAMP above). -Name is for a caller that generates rows
# outside this set and names itself (the 2026-12-05 study driver wrote "v2-study").
function Add-BenchStamp($Meta, [string]$Name = "") {
  $n = $(if ($Name) { $Name } else { $script:BenchRunnerSet })
  $Meta["protocol_version"] = $n
  $Meta["runner_set"] = $n
  $Meta["runner_lib"] = $script:ReproMetaVersion
}
# The name the machine gives itself, in lower case: meta.host of every row, and what the agentic
# wrapper hands its harness as host. Read from the environment of the process (COMPUTERNAME), else
# asked of the system; "unknown" when neither answers. Until file version 9 the rows said one fixed word as
# a literal - true of the GPU box and of nothing else, and this set can be started on any machine that
# has a bench folder (a rehearsal on the public instance sets, say).
function Get-BenchHost {
  $n = ""
  try { $n = ([string]$env:COMPUTERNAME).Trim() } catch { $n = "" }
  if (-not $n) { try { $n = ([string][Environment]::MachineName).Trim() } catch { $n = "" } }
  if (-not $n) { return "unknown" }
  return $n.ToLowerInvariant()
}
# A number as text, the same on every machine ("-f" follows the Windows display language: 0,7).
function Format-BenchNumber($Value) {
  return [string]::Format([System.Globalization.CultureInfo]::InvariantCulture, "{0}", $Value)
}
# One argument for a program (python.exe), as Windows PowerShell 5.1 has to be given it. That version
# builds the command line itself: an argument that holds a blank is put between double quotes and
# nothing inside it is escaped. A backslash right before the closing quote then escapes that quote for
# the program that reads the line - "...path C:\bench\" swallowed every argument after it (seen with
# an argv echo: 14 arguments arrived as 8). Doubling the backslashes at the end of such an argument
# gives the program the text as it was typed. An argument without a blank is not quoted and is left
# alone; a double quote inside an argument cannot be passed at all and is replaced by the callers.
function ConvertTo-BenchNativeArg([string]$Value) {
  if (($Value -match '\s') -and ($Value -match '(\\+)$')) { return ($Value + $Matches[1]) }
  return $Value
}

# Label for the cards the server could SEE. It is not proof of where the model ran (Ollama puts a
# model on one card by itself when it fits) - meta.vram_after_load is the evidence for that.
function Get-BenchGpuLabel([string]$Devices) {
  if ([string]::IsNullOrWhiteSpace($Devices) -or $Devices -eq "0,1") { return "RTX5080-16G+RTX5090-32G" }
  if ($Devices -eq "1") { return "RTX5090-32G" }
  if ($Devices -eq "0") { return "RTX5080-16G" }
  return ("CUDA:" + $Devices)
}

# nvidia-smi --query-gpu=<Query>: one text line per card. When the command resolves to an executable
# it is run as a child process with a time limit ($script:BenchSmiTimeoutSec). Why: the Ollama runners
# ask between receiving an answer and writing its row, and nvidia-smi has hung before when the eGPU
# dropped off the bus (2026-11-21) - an unbounded wait there loses the answer that is held in memory.
# Throws on a timeout or a missing command; Get-BenchGpuState turns that into ok = $false.
# When "nvidia-smi" resolves to anything else (a function standing in for it) it is simply called.
function Invoke-BenchSmi([string]$Query) {
  $cmd = @(Get-Command nvidia-smi -ErrorAction SilentlyContinue)[0]
  if ($cmd -and ($cmd.CommandType -eq [System.Management.Automation.CommandTypes]::Application)) {
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $cmd.Path
    $psi.Arguments = "--query-gpu=$Query --format=csv,noheader,nounits"
    $psi.UseShellExecute = $false; $psi.CreateNoWindow = $true
    $psi.RedirectStandardOutput = $true; $psi.RedirectStandardError = $true
    $p = [System.Diagnostics.Process]::Start($psi)
    try {
      # both pipes are drained in the background, so neither a chatty error nor a hang can block us
      $outTask = $p.StandardOutput.ReadToEndAsync(); $null = $p.StandardError.ReadToEndAsync()
      if (-not $p.WaitForExit($script:BenchSmiTimeoutSec * 1000)) {
        try { $p.Kill() } catch {}
        throw "nvidia-smi did not answer within $($script:BenchSmiTimeoutSec) s"
      }
      if (-not $outTask.Wait(5000)) { throw "nvidia-smi exited but its output could not be read" }
      return @(($outTask.Result -split "`r?`n") | Where-Object { $_.Trim() })
    } finally { try { $p.Dispose() } catch {} }
  }
  return @(& nvidia-smi "--query-gpu=$Query" "--format=csv,noheader,nounits" 2>$null)
}

# nvidia-smi per card: ok, vram ("0, 524 | 1, 2212" - the format the llama.cpp rows always used) and
# cards[index] = @{total; used} in MiB. Never throws and never waits for long: a missing, failing or
# hanging nvidia-smi gives ok=$false, vram="?".
function Get-BenchGpuState {
  $out = [ordered]@{ ok = $false; vram = "?"; cards = @{} }
  $save = $env:CUDA_VISIBLE_DEVICES
  try {
    $env:CUDA_VISIBLE_DEVICES = ""
    $lines = @(Invoke-BenchSmi "index,memory.total,memory.used")
    $parts = @()
    foreach ($ln in $lines) {
      $f = @(([string]$ln) -split ",")
      if ($f.Count -lt 3) { continue }
      $idx = $f[0].Trim()
      $out.cards[$idx] = @{ total = [int]$f[1].Trim(); used = [int]$f[2].Trim() }
      $parts += ("{0}, {1}" -f $idx, $out.cards[$idx].used)
    }
    if ($parts.Count -gt 0) { $out.ok = $true; $out.vram = ($parts -join " | ") }
  } catch { $out.ok = $false } finally { $env:CUDA_VISIBLE_DEVICES = $save }
  return $out
}

# The reading the fit decision is based on - and meta.vram_idle, the baseline every later reading of
# the row is compared with - must be taken with the cards drained: a runner killed a moment ago can
# still hold its VRAM for a second or two. Until 2026-12-11 a card counted as drained at 8000 MiB or
# less, the "still busy" line of Free(); a card halfway through freeing a model passed, and 186 of 1,595
# stored idle readings show GPU 0 at 4,000 MiB or more (external audit 2.5.o). Now every card must be at
# or below $script:BenchIdleDrainedMiB and two readings in a row must agree within
# $script:BenchIdleStableMiB. A reading that is still not drained after -MaxSec seconds is returned as
# it is, with drained = $false: the rows then say meta.idle_not_drained (Test-BenchIdleNotDrained).
function Wait-BenchGpuIdle([int]$MaxSec = 20) {
  $g = Get-BenchGpuState; $prev = $null; $ok = $false
  for ($i = 0; $i -le $MaxSec; $i++) {
    if (-not $g.ok) { break }
    $settled = ($null -ne $prev)
    foreach ($k in @($g.cards.Keys)) {
      $u = [int]$g.cards[$k].used
      if ($u -gt $script:BenchIdleDrainedMiB) { $settled = $false }
      elseif ($prev -and $prev.cards.ContainsKey($k) -and ([math]::Abs($u - [int]$prev.cards[$k].used) -gt $script:BenchIdleStableMiB)) { $settled = $false }
    }
    if ($settled) { $ok = $true; break }
    if ($i -ge $MaxSec) { break }
    Start-Sleep 1
    $prev = $g; $g = Get-BenchGpuState
  }
  if ($g.ok) { $g["drained"] = $ok }
  return $g
}
# A reading Wait-BenchGpuIdle gave up on (cards still above the drained line, or still moving).
function Test-BenchIdleNotDrained($Idle) {
  try { return [bool]($Idle -and $Idle.ok -and $Idle.Contains("drained") -and ($Idle["drained"] -eq $false)) } catch { return $false }
}

function Get-BenchNeedMiB([double]$ModelBytes, [int]$NumCtx, [string]$KvType = "q8_0") {
  $kv = $script:BenchKvKiBPerToken * $NumCtx / 1024.0
  if ($KvType -eq "f16") { $kv = $kv * 2 }
  return [int][math]::Ceiling($ModelBytes / 1MB + $script:BenchFixedMiB + $kv)
}

# Per-model device override: bench\device_overrides.json
#   { "overrides": [ { "models": ["qwen4:latest", "..."], "devices": "0,1", "why": "..." } ] }
# Why it exists: "fits one card" is estimated from the file size before the load, and for some
# architectures the estimate is wrong in a way no margin fixes. Measured 2026-12-05: Qwen4 (hybrid
# attention / state-space) loads in 20.7 GiB, fits the 32 GB card on paper, and its runner died three
# times in 15 minutes with CUDA out-of-memory on long generations there; on both cards the same cells
# ran clean. The fallback catches that at run time, at the price of one dead runner and one repeated
# cell per run; a model listed here goes straight to the devices that were measured to work.
# Returns $null (no entry), or @{ devices; why; name }, or @{ error = $true; why } when the file is there
# but cannot be used. Names are compared whole and case-insensitively, a trailing ":latest" ignored -
# never as substrings ("qwen4" does not match "wikiqwen-4b").
function Get-BenchDeviceOverride([string]$Model, [string]$BenchDir = "") {
  if (-not $BenchDir) { $BenchDir = Join-Path $HOME "bench" }
  $p = Join-Path $BenchDir "device_overrides.json"
  if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { return $null }
  $doc = $null
  try { $doc = Get-Content -LiteralPath $p -Raw -Encoding UTF8 | ConvertFrom-Json } catch { $doc = $null }
  if ($null -eq $doc) { return [ordered]@{ error = $true; why = "device_overrides.json cannot be read" } }
  $want = ($Model -replace ':latest$', '')
  foreach ($o in @($doc.overrides)) {
    if ($null -eq $o) { continue }
    $names = @()
    if ($o.model) { $names += [string]$o.model }
    foreach ($n in @($o.models)) { if ($n) { $names += [string]$n } }
    foreach ($n in $names) {
      if ((($n -replace ':latest$', '')) -ne $want) { continue }      # -ne on strings ignores case
      $dev = ((([string]$o.devices).Trim() -replace '[\s,;]+', ',').Trim(','))
      if ($dev -notmatch '^\d+(,\d+)*$') { return [ordered]@{ error = $true; why = "device_overrides.json: devices '$($o.devices)' for $n is not a list like 0,1" } }
      $why = (([string]$o.why) -replace '\s+', ' ').Trim()
      if (-not $why) { $why = "no reason given" }
      return [ordered]@{ devices = $dev; why = $why; name = $n }
    }
  }
  return $null
}

# -Devices auto: the 32 GB card alone when model + margin fits into what is FREE on it right now,
# both cards otherwise. An explicit list ("0,1", "1", "0") is returned untouched. Anything that makes
# the answer uncertain (size unknown, GPU 1 not listed, nvidia-smi not answering) falls back to both
# cards = the pre-v2 default, so "auto" can never be worse than what the stand did before.
# Why a silent nvidia-smi must mean both cards: the 5090 sits on an eGPU link and has dropped off the
# bus before (2026-11-21, NVML "GPU is lost" while PnP reported it healthy). With the card gone CUDA
# index 1 does not exist, and CUDA_VISIBLE_DEVICES=1 is then a CPU-only run that writes rows at 2 tok/s;
# "0,1" degrades to the 5080 alone, which is what the stand did before v2.
# -Nominal is for -DryRun only: on a machine without nvidia-smi it assumes the usual idle 5090 so the
# printout can still show the arithmetic. A real run never passes it.
function Select-BenchDevices {
  param([string]$Requested = "auto", [double]$ModelBytes = 0, [int]$NumCtx = 0, [string]$KvType = "q8_0", $Gpu = $null, [switch]$Nominal,
        [string]$Model = "", [string]$BenchDir = "")
  $r = [ordered]@{ devices = $script:BenchBothCards; requested = $Requested; need_mib = 0; free_mib = 0; why = ""; override = "" }
  if ($Requested -and ($Requested -ne "auto")) { $r.devices = $Requested; $r.why = "explicit -Devices"; return $r }
  $r.requested = "auto"
  # A model named in bench\device_overrides.json is not estimated at all: somebody measured that the
  # estimate is wrong for it. An explicit -Devices (above) still wins; the fallback after a runner death
  # still applies. A file that cannot be read means both cards for every model - the pre-v2 default.
  if ($Model) {
    $ov = Get-BenchDeviceOverride $Model $BenchDir
    if ($null -ne $ov) {
      if ($ov["error"]) { $r.why = $ov["why"] + " - both cards (the pre-v2 default)"; return $r }
      $r.devices = $ov["devices"]; $r.override = $ov["why"]
      $r.why = "per-model override in device_overrides.json: " + $ov["why"]
      return $r
    }
  }
  if ($ModelBytes -le 0) { $r.why = "model size unknown - both cards (the pre-v2 default)"; return $r }
  $r.need_mib = Get-BenchNeedMiB $ModelBytes $NumCtx $KvType
  $src = "nvidia-smi"
  if ($Gpu -and $Gpu.ok) {
    $c = $Gpu.cards[$script:BenchBigCard]
    # without the 5090 CUDA index 1 does not exist; CUDA_VISIBLE_DEVICES=1 would mean a CPU-only run
    if (-not $c) { $r.why = "GPU 1 MISSING in nvidia-smi - both cards (the pre-v2 default)"; return $r }
    # Index 1 is the 5090 only while the PCI order holds, and the card hangs on an eGPU link. If a 16 GB
    # card answers there, pinning to it would be slower than the split and the row's gpus label
    # ("RTX5090-32G" for devices "1") would be false.
    if ([int]$c.total -lt $script:BenchBigCardMinTotalMiB) { $r.why = "GPU 1 reports $([int]$c.total) MiB in total - not the 32 GB card; both cards (the pre-v2 default)"; return $r }
    $r.free_mib = [int]$c.total - [int]$c.used
  } elseif ($Nominal) {
    $r.free_mib = $script:BenchBigCardNominalFreeMiB; $src = "nominal, nvidia-smi unavailable"
  } else {
    $r.why = "nvidia-smi unavailable, GPU 1 cannot be confirmed - both cards (the pre-v2 default)"; return $r
  }
  if ($r.need_mib -le $r.free_mib) {
    $r.devices = $script:BenchBigCard
    $r.why = "fits the 32 GB card: need $($r.need_mib) MiB <= free $($r.free_mib) MiB ($src)"
  } else {
    $r.why = "does not fit the 32 GB card: need $($r.need_mib) MiB > free $($r.free_mib) MiB ($src) - both cards"
  }
  return $r
}

# Size of an Ollama model WITHOUT asking the server (the decision is needed before the server starts,
# and a dry run must not call it): sum of the layer sizes in the on-disk manifest, which is the number
# /api/tags reports as "size". 0 when the manifest is not there (model not pulled yet, or the models
# directory belongs to another account) - the runner then asks /api/tags after the pull.
function Get-OllamaModelBytes([string]$Model) {
  try {
    $root = if ($env:OLLAMA_MODELS) { $env:OLLAMA_MODELS } else { Join-Path $HOME ".ollama\models" }
    $name = $Model; $tag = "latest"
    $i = $name.LastIndexOf(":"); $j = $name.LastIndexOf("/")
    if ($i -gt $j) { $tag = $name.Substring($i + 1); $name = $name.Substring(0, $i) }
    $seg = @($name -split "/")
    if ($seg.Count -eq 1) { $seg = @("registry.ollama.ai", "library", $seg[0]) }
    elseif ($seg.Count -eq 2) { $seg = @("registry.ollama.ai", $seg[0], $seg[1]) }
    $mf = Join-Path $root "manifests"
    foreach ($s in $seg) { $mf = Join-Path $mf $s }
    $mf = Join-Path $mf $tag
    if (-not (Test-Path -LiteralPath $mf -PathType Leaf)) { return [double]0 }
    $man = Get-Content -LiteralPath $mf -Raw | ConvertFrom-Json
    $sum = [double]0
    foreach ($l in @($man.layers)) { $sum += [double]$l.size }
    return $sum
  } catch { return [double]0 }
}

function Get-OllamaModelBytesApi([string]$Model) {
  try {
    $b = $Model -replace ':latest$',''
    foreach ($t in (Invoke-RestMethod "http://127.0.0.1:11434/api/tags" -TimeoutSec 10).models) {
      if (($t.name -eq $Model) -or (($t.name -replace ':latest$','') -eq $b)) { return [double]$t.size }
    }
  } catch {}
  return [double]0
}

# What /api/ps says about the model right now:
#   answered - the daemon replied and the reply could be read;
#   listed   - the model is in its list of loaded models;
#   pct      - share of the model that sits in VRAM, 0..100 ("ollama ps": 100 = "100% GPU"), -1 when
#              it is not listed or the sizes cannot be read. Below 100 means layers were left on the
#              CPU - the one outcome of pinning a model to a single card that is worse than the old
#              two-card split, so the runners check for it.
# "Not listed" and "could not ask" are kept apart on purpose: only the first is evidence that a runner
# is gone. Never throws; a reply that cannot be parsed counts as not answered.
function Get-OllamaLoadState([string]$Model) {
  $o = [ordered]@{ answered = $false; listed = $false; pct = -1 }
  try {
    $resp = Invoke-RestMethod "http://127.0.0.1:11434/api/ps" -TimeoutSec 5
    $ms = @($resp.models | Where-Object { $null -ne $_ })
    $b = $Model -replace ':latest$',''
    $hit = $null
    foreach ($m in $ms) { if (($m.name -eq $Model) -or (($m.name -replace ':latest$','') -eq $b)) { $hit = $m; break } }
    if (-not $hit -and $ms.Count -eq 1) { $hit = $ms[0] }   # OLLAMA_MAX_LOADED_MODELS=1: the only one loaded
    $pct = -1
    if ($hit -and ([double]$hit.size -gt 0)) { $pct = [int][math]::Floor(100.0 * [double]$hit.size_vram / [double]$hit.size) }
    $o.listed = [bool]$hit; $o.pct = $pct; $o.answered = $true
  } catch {}
  return $o
}
# kept for callers that only want the share (-1 = not listed or not readable)
function Get-OllamaGpuPct([string]$Model) { return [int](Get-OllamaLoadState $Model).pct }

# Does any card hold a model, judged by memory in use against the idle reading taken before the
# server was started? $true = some card holds at least $script:BenchModelHeldMiB more than at idle;
# $false = none does (whatever was loaded has left VRAM); $null = cannot tell (nvidia-smi did not
# answer for one of the two readings).
function Test-BenchVramHeld($GpuIdle, $GpuNow) {
  if (-not ($GpuIdle -and $GpuIdle.ok -and $GpuNow -and $GpuNow.ok)) { return $null }
  foreach ($k in @($GpuNow.cards.Keys)) {
    # a card that was not in the idle reading has no baseline: all of its memory counts, which errs
    # towards "held" - the answer that changes nothing
    $base = 0
    if ($GpuIdle.cards.ContainsKey($k)) { $base = [int]$GpuIdle.cards[$k].used }
    if (([int]$GpuNow.cards[$k].used - $base) -ge $script:BenchModelHeldMiB) { return $true }
  }
  return $false
}

# Has the model LEFT VRAM? True only when all three readings exist and agree: $GpuLoaded was taken
# after a complete reply from this very server start (so it shows the model in place), no card holds a
# model now compared with idle, and some card has dropped by at least $script:BenchModelHeldMiB since
# $GpuLoaded. Two readings instead of one because either alone can mislead: an idle reading taken
# while a previous runner was still letting go of its memory makes a small model look absent, and a
# drop alone also happens when Ollama reloads a model with a smaller context. Without $GpuLoaded (the
# first cell after a start) VRAM proves nothing here and the answer is $false.
function Test-BenchVramLeft($GpuIdle, $GpuLoaded, $GpuNow) {
  if (-not ($GpuLoaded -and $GpuLoaded.ok)) { return $false }
  if ((Test-BenchVramHeld $GpuIdle $GpuNow) -ne $false) { return $false }   # held, or cannot tell
  foreach ($k in @($GpuLoaded.cards.Keys)) {
    $now = 0
    if ($GpuNow.cards.ContainsKey($k)) { $now = [int]$GpuNow.cards[$k].used }
    if (([int]$GpuLoaded.cards[$k].used - $now) -ge $script:BenchModelHeldMiB) { return $true }
  }
  return $false
}

# Is the model a call was sent to still there? Asked after a call that did not end normally.
#   "gone"    - /api/ps answered and does not list it, or the model has left VRAM (Test-BenchVramLeft).
#               The second clause exists because it is not established on this stand that /api/ps
#               drops a runner the moment it dies; that a dead process has handed back its VRAM is.
#   "loaded"  - /api/ps lists it and VRAM does not show it gone.
#   "unknown" - /api/ps could not be asked and VRAM does not show the model gone.
function Get-BenchRunnerState($Ps, $GpuIdle, $GpuNow, $GpuLoaded = $null) {
  if ($Ps -and $Ps.answered -and (-not $Ps.listed)) { return "gone" }
  if (Test-BenchVramLeft $GpuIdle $GpuLoaded $GpuNow) { return "gone" }
  if ($Ps -and $Ps.answered -and $Ps.listed) { return "loaded" }
  return "unknown"
}

# Does the text end in a run of one repeated token? Returns $null or @{ unit; count }.
# This is the signature of Ollama's own token-repeat guard: it compares each token with the one before
# AFTER trimming white space and cuts the generation when the same one came more than 30 times in a
# row, so the reply ends in 31 forwarded copies - and it then answers HTTP 200 with the text so far, no
# token count and no done_reason, while the model stays loaded. The comparison here mirrors the
# engine's: white space is ignored (" **" 31 times and "**" 31 times are the same run), and tokens that
# are nothing but white space all trim to the same empty token, so 31 of them show as a blank tail of
# at least 31 characters. The token itself is not known, only its text: every unit length up to
# $MaxUnit is tried, and a unit that is several tokens long (a looping phrase) counts as well - "ends
# in a repetition run" is what the caller needs to know.
function Get-BenchRepeatTail([string]$Text, [int]$MaxUnit = 40) {
  if ([string]::IsNullOrEmpty($Text)) { return $null }
  $min = $script:BenchRepeatGuardRun
  $blank = $Text.Length - $Text.TrimEnd().Length
  if ($blank -ge $min) { return [ordered]@{ unit = "(white space)"; count = $blank } }
  # 31 units of at most $MaxUnit visible characters, plus the white space between them, fit in here
  $tail = $Text.Substring([Math]::Max(0, $Text.Length - 4 * $min * $MaxUnit))
  $s = [regex]::Replace($tail, '\s+', '')
  for ($p = 1; $p -le $MaxUnit; $p++) {
    if ($s.Length -lt $p * $min) { break }
    $n = 1
    $i = $s.Length - 2 * $p
    while (($i -ge 0) -and ([string]::CompareOrdinal($s, $i, $s, $s.Length - $p, $p) -eq 0)) { $n++; $i -= $p }
    if ($n -ge $min) { return [ordered]@{ unit = $s.Substring($s.Length - $p); count = $n } }
  }
  return $null
}

# HTTP 200, but the engine did not say that it finished: no token count and no done_reason.
function Test-BenchIncomplete($EvalCount, $DoneReason) {
  $n = 0
  try { $n = [int]$EvalCount } catch { $n = 0 }
  return (($n -le 0) -and [string]::IsNullOrEmpty([string]$DoneReason))
}

# The runner records the device list IT started the server with. If another daemon is the one that
# answers (a scheduled task that respawns Ollama can win the race after the kill), that record is
# wrong, and so are kv_cache and flash_attn. Memory appearing on a card the server was not given is
# the visible sign. Returns "" or the text that goes into meta.placement_warning and the log.
function Get-BenchPlacementNote([string]$Devices, $GpuIdle, $GpuNow) {
  if (-not ($Devices -and $GpuIdle -and $GpuIdle.ok -and $GpuNow -and $GpuNow.ok)) { return "" }
  $given = @($Devices -split "," | ForEach-Object { $_.Trim() })
  foreach ($k in @($GpuNow.cards.Keys | Sort-Object)) {
    if (($given -contains $k) -or (-not $GpuIdle.cards.ContainsKey($k))) { continue }
    $d = [int]$GpuNow.cards[$k].used - [int]$GpuIdle.cards[$k].used
    if ($d -ge $script:BenchForeignHeldMiB) { return "GPU $k holds $d MiB more than at idle although the server was started with devices=$Devices - another daemon may be answering" }
  }
  return ""
}

# Everything an Ollama runner measures between receiving a reply and writing its row, in one place so
# the three runners cannot drift apart. Returns
#   gpu / ps    - the nvidia-smi and /api/ps readings (see Get-BenchGpuState, Get-OllamaLoadState)
#   incomplete  - HTTP 200 without token count and done_reason
#   state       - Get-BenchRunnerState
#   repeat      - Get-BenchRepeatTail of an incomplete reply, else $null
#   placement   - Get-BenchPlacementNote
#   meta        - what goes into the row: vram_after_load and gpu_pct always; runner_state after a
#                 failed or incomplete call; reply_cut (+ repeat_unit / repeat_count) on an incomplete
#                 reply; placement_warning when memory sits on a card the server was not given.
# An incomplete reply is one of two unrelated things, and the row now says which it looks like:
#   reply_cut "repeat_guard" - the text ends in a repetition run and the model is still there: the
#                              engine cut a generation because of what the model wrote. 27 of the 29
#                              such rows in the corpus (2026-12-05) are this. It is the model's reply.
#   reply_cut "runner_gone"  - the model is no longer loaded: the runner died in mid-generation
#                              (measured 2026-12-05: Qwen4 on one card, CUDA out of memory). A stand
#                              failure. repeat_unit / repeat_count are still given when the text
#                              happens to end in a run.
#   reply_cut "unknown"      - neither could be shown.
# $Text must be the reply as the engine sent it, before any answer extraction: trimming removes a
# white-space run. $GpuLoaded is the .gpu of the last call that ended normally on this server start
# ($null on the first cell after a start): see Test-BenchVramLeft.
function Get-OllamaAfterCall {
  param([string]$Model, [string]$Devices = "", $GpuIdle = $null, $CallErr = $null, $Reply = $null, [string]$Text = "", $GpuLoaded = $null)
  # It runs between receiving the answer and writing its row, so it must hand back a complete result
  # whatever happens inside: the caller's row is written from this, and a half-filled or stale result
  # would either lose the row or decide a fallback on the previous cell's readings.
  $out = @{ gpu = [ordered]@{ ok = $false; vram = "?"; cards = @{} }; ps = [ordered]@{ answered = $false; listed = $false; pct = -1 }
            incomplete = $false; state = "unknown"; repeat = $null; placement = ""; meta = [ordered]@{ vram_after_load = "?" } }
  try {
    $incomplete = (($null -eq $CallErr) -and (Test-BenchIncomplete $Reply.eval_count $Reply.done_reason))
    $abnormal = (($null -ne $CallErr) -or $incomplete)
    $out.incomplete = $incomplete
    $g = Get-BenchGpuState; $ps = Get-OllamaLoadState $Model
    $state = Get-BenchRunnerState $ps $GpuIdle $g $GpuLoaded
    if ($abnormal) {
      # A dying runner needs a moment to hand back its memory and to leave the list. Only after an
      # abnormal call, so an ordinary cell never waits here.
      for ($i = 0; ($i -lt 3) -and ($state -eq "loaded"); $i++) {
        Start-Sleep -Seconds 2
        $g = Get-BenchGpuState; $ps = Get-OllamaLoadState $Model
        $state = Get-BenchRunnerState $ps $GpuIdle $g $GpuLoaded
      }
    }
    $out.gpu = $g; $out.ps = $ps; $out.state = $state
    $meta = [ordered]@{}
    $meta["vram_after_load"] = $g["vram"]
    if ($ps["pct"] -ge 0) { $meta["gpu_pct"] = $ps["pct"] }
    if ($abnormal) { $meta["runner_state"] = $state }
    $out.meta = $meta
    if ($incomplete) {
      $run = Get-BenchRepeatTail $Text
      $out.repeat = $run
      $meta["reply_cut"] = $(if ($state -eq "gone") { "runner_gone" } elseif ($null -ne $run) { "repeat_guard" } else { "unknown" })
      if ($null -ne $run) { $meta["repeat_unit"] = $run["unit"]; $meta["repeat_count"] = $run["count"] }
    }
    $note = Get-BenchPlacementNote $Devices $GpuIdle $g
    if ($note) { $meta["placement_warning"] = $note; $out.placement = $note }
  } catch {}
  # Whatever went wrong above, a reply without a token count and a stop reason leaves here marked: the
  # row writer stores eval_count null for a marked row, and "unknown" is the truth when nothing was read.
  try { if ($out.incomplete -and (-not $out.meta.Contains("reply_cut"))) { $out.meta["reply_cut"] = "unknown" } } catch {}
  return $out
}

# Was this failed call the CLIENT giving up (-TimeoutSec)? Then the model is still loaded and still
# generating - slow, not dead - and no device change would help. Asked by status first, because the
# message text follows the Windows display language.
function Test-BenchTimeout($Err) {
  try {
    $e = $Err.Exception
    if (($e -is [System.Net.WebException]) -and ($e.Status -eq [System.Net.WebExceptionStatus]::Timeout)) { return $true }
    return ([string]$e.Message -match 'timed out')
  } catch { return $false }
}

# "Fits one card" is judged from the file size BEFORE the load; these are the three ways it can turn
# out wrong, each of them worse than the pre-v2 two-card split. Called after a cell while -Devices
# auto has the model on the single card; returns why the run must go back to both cards and repeat
# that cell, or "" when it must not.
#   1. part of the model is on the CPU (Ollama offloads layers rather than overcommit the card);
#   2. the call failed - not a client timeout - and the model is not loaded any more: the runner died;
#   3. HTTP 200 without token count and done_reason, AND the model is gone, AND the text does not end
#      in a repetition run. Measured 2026-12-05: Qwen4 loads in 20.7 GiB, "fits" the 5090, and its
#      runner died three times in 15 minutes with CUDA out-of-memory on long generations, each time
#      handing back the text so far with HTTP 200; on both cards the same 52 cells ran clean.
# Why rule 3 has two more conditions than "no token count" (it had none until the review of
# 2026-12-05): the very same reply is what Ollama's token-repeat guard sends when it cuts a generation
# because of what the model WROTE (31 times the same token - see Get-BenchRepeatTail), and that is what
# 27 of the 29 such rows in the corpus are, on models as small as 2B that no card runs out of memory
# for. Repeating such a cell is a second draw triggered by the answer: it breaks "score the base
# attempt only" and gives only the models that happen to sit on one card that second draw. So a reply
# whose runner is still there, or whose state cannot be shown, or that ends in a repetition run, is the
# cell's row. What remains is decided by where the model sits and whether the stand survived, never by
# what the answer says.
# -RunnerState is "loaded" / "gone" / "unknown" (Get-BenchRunnerState). A caller that does not pass it
# gets the cautious reading of the GPU share: rule 2 as before, rule 3 never.
# -WasLoaded $false (external audit 2.5.r, 2026-12-11): no call of this daemon has yet shown the model
# in place ($P.gpuLoaded is empty). An HTTP error then - a 400 for a request the daemon rejects, a 500
# for a template it cannot render or a model it does not support - leaves the model "gone" too, and
# both cards would not change that answer. Such an error (the status in the text: "(4xx)" / "(5xx)")
# gives up the single card only when its text names memory or a runner that died while loading
# ($script:BenchMemoryErrorPattern) - Ollama's answer to a model that does not fit, which the runners
# read from the error body (Get-BenchCallError; Windows PowerShell 5.1 leaves the body out of the
# exception's own message). A failure that is no HTTP answer at all (the daemon does not answer) falls
# back as before: the model may have taken the daemon down with it. Otherwise the row is the cell's
# ERROR row, drawn again by the next run.
# Review of these fixes (2026-12-11): an HTTP 200 that is no reply (Get-BenchReplyProblem: "HTTP 200
# with an error: ...", "HTTP 200 without ...") is an answer of the daemon as much as a 500 is, and is
# read by the same rule; until then it fell back whatever it said. The wordings of a runner that died or
# never came up while loading are in the pattern as well: "llama runner process no longer running",
# "model runner has unexpectedly stopped", "timed out waiting for llama runner to start". KNOWN LIMIT:
# a load failure in any other words is the cell's ERROR row on the one card, and a model that would
# have run on both cards ends that run with NO USABLE ROWS / PARTIAL ROWS - fail-closed (no row is
# wrong, nothing is moved on a guess); run it again with -Devices 0,1. Windows PowerShell 5.1 also
# drops what looks like a tag (<...>) from the error body it keeps (seen in the review: a template
# error lost "<.Foo>"), so the stored text can miss such a piece, and a memory word inside one would
# not be seen.
$script:BenchMemoryErrorPattern = '(?i)out of memory|\bOOM\b|cudaMalloc|CUDA error|requires more .*memory|insufficient .*memory|not enough memory|(failed|unable) to allocate|runner process has terminated|runner process no longer running|runner has unexpectedly stopped|waiting for llama runner to start'
# An answer of the server: an HTTP status 4xx / 5xx in the text, or an HTTP 200 that is no reply.
$script:BenchHttpAnswerPattern = '\([45]\d\d\)|^HTTP 200 '
# The text of a failed call for the row and for the decision above: the exception's message and, when
# the server answered with an error body (Windows PowerShell 5.1 keeps it in ErrorDetails, not in the
# message), that body after it - white space collapsed, at most 400 characters (external audit 2.5.r).
function Get-BenchCallError($Err) {
  $m = ""; try { $m = [string]$Err.Exception.Message } catch {}
  $b = ""; try { if ($Err.ErrorDetails -and $Err.ErrorDetails.Message) { $b = (([string]$Err.ErrorDetails.Message) -replace '\s+', ' ').Trim() } } catch {}
  if ($b) { if ($b.Length -gt 400) { $b = $b.Substring(0, 400) + "..." }; return ($m + " " + $b) }
  return $m
}
function Get-BenchFallbackReason {
  param([int]$GpuPct = -1, $CallErr = $null, [bool]$TimedOut = $false, $EvalCount = $null,
        $DoneReason = $null, [string]$RunnerState = "", $RepeatTail = $null, [bool]$WasLoaded = $true)
  if ($GpuPct -ge 0 -and $GpuPct -lt 100) { return "only $GpuPct% of the model is on GPU" }
  if (-not $RunnerState) { $RunnerState = $(if ($GpuPct -ge 0) { "loaded" } else { "unknown" }) }
  if ($null -ne $CallErr) {
    if ($TimedOut -or ($RunnerState -eq "loaded")) { return "" }
    if ((-not $WasLoaded) -and ([string]$CallErr -match $script:BenchHttpAnswerPattern) -and ([string]$CallErr -notmatch $script:BenchMemoryErrorPattern)) { return "" }
    $what = $(if ($RunnerState -eq "gone") { "the model is no longer loaded" } else { "the daemon does not answer" })
    return ("the call failed and " + $what + " (" + [string]$CallErr + ")")
  }
  if (-not (Test-BenchIncomplete $EvalCount $DoneReason)) { return "" }
  if (($RunnerState -ne "gone") -or ($null -ne $RepeatTail)) { return "" }
  return "the reply carries no token count and the model is no longer loaded (the runner died in mid-generation)"
}

# What a row says about an attempt that -Devices auto threw away before it (meta.discarded_attempt).
# The record itself, text included, is appended to discarded_attempts.jsonl by the runner, so a repeat
# is visible in the data and the first attempt can still be read and graded.
function New-BenchDiscardNote([string]$Reason, $Rec, [string]$KeptIn) {
  $m = $Rec["meta"]
  $n = [ordered]@{ reason = $Reason; devices = [string]$m["devices"]; ok_http = $Rec["ok_http"]; eval_count = $Rec["eval_count"]; tok_s = $Rec["tok_s"] }
  foreach ($k in @("done_reason", "gpu_pct", "runner_state", "reply_cut")) { if ($m.Contains($k)) { $n[$k] = $m[$k] } }
  $n["response_chars"] = ([string]$Rec["response"]).Length
  $n["kept_in"] = $KeptIn
  return $n
}

# Size of a GGUF given its first shard: all shards "<name>-00001-of-0000N.gguf" are summed.
function Get-GgufBytes([string]$Gguf) {
  try {
    $f = Get-Item -LiteralPath $Gguf -ErrorAction Stop
    $m = [regex]::Match($f.Name, '^(.*)-(\d{5})-of-(\d{5})\.gguf$')
    if (-not $m.Success) { return [double]$f.Length }
    $rx = '^' + [regex]::Escape($m.Groups[1].Value) + '-\d{5}-of-' + $m.Groups[3].Value + '\.gguf$'
    $sum = [double]0
    foreach ($s in @(Get-ChildItem -LiteralPath $f.DirectoryName)) { if ((-not $s.PSIsContainer) -and ($s.Name -match $rx)) { $sum += [double]$s.Length } }
    return $sum
  } catch { return [double]0 }
}

# --- result rows --------------------------------------------------------------------------------------
# One result row, appended as one JSON line. Two things the runners' "Add-Content -Encoding utf8" got
# wrong, both silently:
#   * a results file that did not exist yet was created with a UTF-8 byte-order mark. The three legacy
#     files have existed since June, so it never showed; every results_v2_*.jsonl is a new file, and
#     v2\text\checker.py and v2\agentic\checker.py opened their input as plain utf-8 and failed on
#     line 1 (since 2026-12-06 both read a file with a byte-order mark; new files still get none).
#   * while any other program held the file (a reader, a copy in progress) the append failed with a
#     non-terminating error and the runner went on: the answer was lost: reading a results file
#     during a run drops rows. Here the append is retried for up to $WaitSec.
# Returns $true when the line is in the file. If it could not be written in time it is appended to
# "<file>.unwritten" instead, so the answer exists somewhere, and the caller logs it.
# One more thing is settled here, because every runner writes through this function: a reply the engine
# cut short (HTTP 200 without a token count and without a stop reason - the row carries meta.reply_cut)
# stores eval_count as null. An engine says "no count" in two ways, by leaving the field out or by
# sending 0, and until 2026-12-06 the row kept whichever it was. A stored 0 next to text reads as "no
# tokens were generated" - a stand stall - while null reads as "the engine did not say"; scoring.py now
# takes both for an aborted answer, but the data should not need that reading. Rows of a failed call
# (ok_http false, "ERROR: ...") keep the 0 they always had: there no reply exists at all.
# The decision is taken from the row itself, so it does not depend on the marker having been set
# earlier: HTTP 200, a done_reason that is on record and empty, and no positive token count (the test
# Get-OllamaAfterCall and Get-BenchLcppAfterCall use, Test-BenchIncomplete) is a cut reply. Such a row
# leaves here with eval_count null AND meta.reply_cut - "unknown" when nothing more specific was set.
# A row whose meta holds no done_reason key at all (written by a caller that never recorded one) is not
# judged: "no reason on record" is not "the engine gave none".
function Add-BenchRow([string]$Path, $Rec, [int]$WaitSec = 60) {
  try {
    $rm = $Rec["meta"]
    if (($null -ne $rm) -and ($Rec["ok_http"] -eq $true)) {
      $cut = [bool]$rm.Contains("reply_cut")
      if ((-not $cut) -and $rm.Contains("done_reason") -and (Test-BenchIncomplete $Rec["eval_count"] $rm["done_reason"])) { $rm["reply_cut"] = "unknown"; $cut = $true }
      if ($cut) { $Rec["eval_count"] = $null }
    }
  } catch {}
  $line = ($Rec | ConvertTo-Json -Compress -Depth 6) + "`r`n"
  $enc = New-Object System.Text.UTF8Encoding($false)
  $deadline = [DateTime]::UtcNow.AddSeconds($WaitSec)
  while ($true) {
    try { [System.IO.File]::AppendAllText($Path, $line, $enc); return $true }
    catch {
      $ex = $_.Exception.GetBaseException()
      # a sharing violation is an IOException; anything else (no such folder, access denied) will not pass by waiting
      if (($ex -is [System.IO.IOException]) -and (-not ($ex -is [System.IO.DirectoryNotFoundException])) -and ([DateTime]::UtcNow -lt $deadline)) {
        [System.Threading.Thread]::Sleep(250); continue    # not Start-Sleep: a real wait is wanted even where that is shadowed
      }
      break
    }
  }
  try { [System.IO.File]::AppendAllText($Path + ".unwritten", $line, $enc) } catch {}
  return $false
}

# --- one placement logic for every runner (file version 4) -----------------------------------------------
# A "placement" is a hashtable that carries what a runner knows about where its model sits: what was
# asked for, the idle reading, the device list the server was last started with, whether the run has
# gone back to both cards and why. The functions below are the ONLY code that stops and starts model
# servers for a benchmark run; every runner - base, WTF, retry, v2 - goes through them, so two rows can
# be compared for speed exactly when their meta.devices agree.
$script:BenchServerProcs = @("ollama", "ollama app", "ollama-app", "llama-server", "ollama_llama_server")
function Stop-BenchServers {
  Get-Process -Name $script:BenchServerProcs -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep -Seconds 3
}
function Test-BenchOllamaUp { try { $null = Invoke-RestMethod "http://127.0.0.1:11434/api/version" -TimeoutSec 2; return $true } catch { return $false } }
function Write-BenchPlacementLog($P, [string]$Text) { if ($P -and $P.log) { try { & $P.log $Text } catch {} } }

# -Env: extra environment for the daemon (the agentic suite needs OLLAMA_CONTEXT_LENGTH: its endpoint
# has no num_ctx field). Those variables are taken out again by Reset-BenchOllama.
function New-BenchOllamaPlacement {
  param([string]$Model, [string]$Requested = "auto", [string]$KvType = "q8_0", [string]$BenchDir = "", [string]$OllamaExe = "", $Log = $null, [hashtable]$Env = @{})
  if (-not $BenchDir) { $BenchDir = Join-Path $HOME "bench" }
  return @{ engine = "ollama"; model = $Model; requested = $Requested; kv = $KvType; bench = $BenchDir; exe = $OllamaExe; log = $Log; env = $Env
            idle = $null; vramIdle = ""; bytes = [double]0; cur = ""; why = ""; override = ""; forceBoth = $false; fallbackWhy = ""
            gpuLoaded = $null; placementSaid = $false; up = $false; disc = (Join-Path $BenchDir "discarded_attempts.jsonl") }
}
# The daemon is (re)started through here so the device list it was started with is always known
# ($P.cur) - that is what meta.devices records. Returns nothing on purpose (the callers that return a
# value would return this one too); whether the daemon answered within 60 s is $P.up (external audit
# 2.5.t, 2026-12-11: until then only retrunc_coding.ps1 checked, and the other runners reported a dead
# daemon as PULL_FAILED).
function Start-BenchOllamaServe($P, [string]$Dev) {
  $env:CUDA_DEVICE_ORDER = "PCI_BUS_ID"; $env:CUDA_VISIBLE_DEVICES = $Dev; $env:OLLAMA_HOST = "127.0.0.1:11434"
  $env:OLLAMA_MAX_LOADED_MODELS = "1"; $env:OLLAMA_FLASH_ATTENTION = "1"; $env:OLLAMA_KV_CACHE_TYPE = $P.kv; $env:OLLAMA_KEEP_ALIVE = "15m"
  foreach ($k in @($P.env.Keys)) { Set-Item -Path ("env:" + $k) -Value ([string]$P.env[$k]) }
  Start-Process -FilePath $P.exe -ArgumentList "serve" -WindowStyle Hidden -RedirectStandardOutput (Join-Path $P.bench "serve_out.log") -RedirectStandardError (Join-Path $P.bench "serve_err.log")
  $up = $false
  for ($i = 0; $i -lt 60; $i++) { if (Test-BenchOllamaUp) { $up = $true; break }; Start-Sleep 1 }
  $P.up = $up
  $P.cur = $Dev
  $P.gpuLoaded = $null   # a new daemon places the model anew: readings of the old one say nothing about it
}
# The first start of a run: free the cards, read them idle, decide, start. Returns the decision
# (Select-BenchDevices) so the runner can log it in its own words.
function Enter-BenchOllamaPlacement($P, [int]$NumCtx) {
  Stop-BenchServers
  $P.idle = Wait-BenchGpuIdle; $P.vramIdle = $P.idle.vram
  $P.bytes = if ($P.requested -eq "auto") { Get-OllamaModelBytes $P.model } else { [double]0 }
  $sel = Select-BenchDevices $P.requested $P.bytes $NumCtx $P.kv $P.idle -Model $P.model -BenchDir $P.bench
  $P.why = $sel.why; $P.override = $sel.override
  Start-BenchOllamaServe $P $sel.devices
  return $sel
}
# A model that was not on disk before the pull has a size only now.
function Sync-BenchOllamaModelSize($P) {
  if ($P.requested -ne "auto" -or $P.bytes -gt 0) { return }
  $P.bytes = Get-OllamaModelBytes $P.model
  if ($P.bytes -le 0) { $P.bytes = Get-OllamaModelBytesApi $P.model }
  Write-BenchPlacementLog $P "devices: model size after pull = $([math]::Round($P.bytes / 1GB, 2)) GiB"
}
# -Devices auto decides per context size: a long-context cell needs far more KV than a short one, and
# Ollama reloads the model for it anyway. With an explicit list, or when the answer does not change,
# this is a no-op.
function Update-BenchOllamaPlacement($P, [int]$NumCtx) {
  $sel = Select-BenchDevices $P.requested $P.bytes $NumCtx $P.kv $P.idle -Model $P.model -BenchDir $P.bench
  $want = if ($P.forceBoth) { $script:BenchBothCards } else { $sel.devices }
  if (-not $P.forceBoth) { $P.why = $sel.why; $P.override = $sel.override }
  if ($want -eq $P.cur) { return }
  Write-BenchPlacementLog $P ("devices: {0} -> {1} for num_ctx {2} ({3})" -f $P.cur, $want, $NumCtx, $(if ($P.forceBoth) { "after fallback" } else { $sel.why }))
  Stop-BenchServers; Start-BenchOllamaServe $P $want
}
# What every row says about placement, beyond what Repro-Meta records: written by the runner into meta
# right after Repro-Meta. (devices / devices_requested / vram_idle are Repro-Meta arguments.)
function Add-BenchPlacementMeta($P, $Meta) {
  if ($P.override) { $Meta["devices_override"] = $P.override }
  if ($P.fallbackWhy) { $Meta["auto_fallback"] = $P.fallbackWhy }
  if (Test-BenchIdleNotDrained $P.idle) { $Meta["idle_not_drained"] = $true }
}
# After one /api/generate call: measure where the model is and what became of the runner (see
# Get-OllamaAfterCall), put that into the row's meta, and decide whether -Devices auto must give up the
# single card (see Get-BenchFallbackReason). Returns @{ after; giveUp }; giveUp is "" or the reason.
function Complete-BenchOllamaCall {
  param($P, $Meta, $Reply = $null, $CallErr = $null, [bool]$TimedOut = $false, [string]$Raw = "")
  # stop / length as the engine reported it - on EVERY row, so that a reader never has to tell "the
  # engine gave no reason" from "this runner did not record one". Empty together with no token count
  # means the engine did not finish the generation by itself; meta.reply_cut then says what it looks
  # like. (A failed call has no reply at all: its done_reason is empty and the row is an ERROR row.)
  $Meta["done_reason"] = [string]$Reply.done_reason
  # how many prompt tokens the engine counted: the only way to see afterwards that a long prompt was
  # cut to fit the context window
  try { if ($null -ne $Reply.prompt_eval_count) { $Meta["prompt_tokens"] = $Reply.prompt_eval_count } } catch {}
  $wasLoaded = ($null -ne $P.gpuLoaded)   # read before this call's own reading can set it
  $after = Get-OllamaAfterCall -Model $P.model -Devices $P.cur -GpuIdle $P.idle -CallErr $CallErr -Reply $Reply -Text $Raw -GpuLoaded $P.gpuLoaded
  foreach ($k in @($after.meta.Keys)) { $Meta[$k] = $after.meta[$k] }
  # a call that ended normally shows the model in place: the reading a later "has it left VRAM?" is compared with
  if (($null -eq $CallErr) -and (-not $after.incomplete) -and $after.gpu.ok) { $P.gpuLoaded = $after.gpu }
  $giveUp = ""
  if ($P.requested -eq "auto" -and $P.cur -eq $script:BenchBigCard -and (-not $P.forceBoth)) {
    $giveUp = Get-BenchFallbackReason -GpuPct $after.ps.pct -CallErr $CallErr -TimedOut $TimedOut -EvalCount $Reply.eval_count -DoneReason $Reply.done_reason -RunnerState $after.state -RepeatTail $after.repeat -WasLoaded $wasLoaded
  }
  return @{ after = $after; giveUp = $giveUp }
}
# auto put the model on one card and that turned out worse than the old two-card split: the attempt is
# written down, text and all, BEFORE anything is restarted (discarded_attempts.jsonl), the daemon comes
# back on both cards for the rest of the run, and the caller repeats the cell there, once. Returns the
# note that goes into the replacing row (meta.discarded_attempt).
function Invoke-BenchOllamaFallback {
  param($P, $Rec, [string]$Why, [string]$TestId)
  $Rec["discard_reason"] = $Why
  try { $null = Add-BenchRow $P.disc $Rec } catch {}
  $note = New-BenchDiscardNote $Why $Rec (Split-Path $P.disc -Leaf)
  $P.fallbackWhy = ("{0}: {1}" -f $TestId, $Why)
  Write-BenchPlacementLog $P ("AUTO-FALLBACK {0}: {1} with devices={2}; restarting on {3} and repeating this cell (discarded attempt: ok_http={4} eval_count={5} tok/s={6}, kept in {7})" -f $TestId, $Why, $P.cur, $script:BenchBothCards, $Rec["ok_http"], $Rec["eval_count"], $Rec["tok_s"], (Split-Path $P.disc -Leaf))
  $P.forceBoth = $true
  # the next start truncates serve_err.log; keep the evidence of why one card was not enough
  try { Copy-Item (Join-Path $P.bench "serve_err.log") (Join-Path $P.bench "serve_err_onecard.log") -Force -ErrorAction SilentlyContinue } catch {}
  Stop-BenchServers; Start-BenchOllamaServe $P $script:BenchBothCards
  return $note
}
# The log lines every Ollama runner writes after a cell: an incomplete reply, a placement warning (once).
function Write-BenchAfterCallLog($P, $After, $Meta, [string]$TestId) {
  if ($After.incomplete) { Write-BenchPlacementLog $P ("INCOMPLETE REPLY {0}: HTTP 200 without a token count; reply_cut={1}{2}; stored as the cell's row" -f $TestId, $Meta["reply_cut"], $(if ($null -ne $After.repeat) { " (the text ends in $($After.repeat['count']) repeats)" } else { "" })) }
  if ($After.placement -and (-not $P.placementSaid)) { $P.placementSaid = $true; Write-BenchPlacementLog $P ("WARNING: " + $After.placement) }
}
# nvidia-smi index,memory.used as text lines ("0, 524"), asked with the time limit; @() when it does not answer.
function Get-BenchSmiLines {
  $g = Get-BenchGpuState
  if (-not $g.ok) { return @() }
  return @($g.cards.Keys | Sort-Object | ForEach-Object { "{0}, {1}" -f $_, $g.cards[$_].used })
}
# Free VRAM after the model's suite. Ollama's graceful unload (keep_alive=0 / 'ollama stop') can hang in
# 'Stopping...' and never release VRAM, and a live serve just reloads a killed runner, so hard-free:
# kill serve and the runner (the OS releases all GPU memory), wait for the cards to drain, then leave an
# idle serve behind that sees BOTH cards, as it did while "0,1" was the default - otherwise a run that
# picked the 5090 would leave the box with a one-card daemon. Returns the final reading as text lines.
# nvidia-smi is asked with the time limit here too (it was not until 2026-12-06: a hang at this point
# held up ALL DONE for ever although every row was written).
function Reset-BenchOllama($P) {
  Get-Process -Name $script:BenchServerProcs -ErrorAction SilentlyContinue | Stop-Process -Force
  for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep 1
    $g = Get-BenchGpuState; $busy = $false
    if ($g.ok) { foreach ($k in @($g.cards.Keys)) { if ([int]$g.cards[$k].used -gt 8000) { $busy = $true } } }
    if (-not $busy) { break }
  }
  foreach ($k in @($P.env.Keys)) { try { Remove-Item -Path ("env:" + $k) -ErrorAction SilentlyContinue } catch {} }
  $env:CUDA_VISIBLE_DEVICES = $script:BenchBothCards
  Start-Process -FilePath $P.exe -ArgumentList "serve" -WindowStyle Hidden -RedirectStandardOutput (Join-Path $P.bench "serve_out.log") -RedirectStandardError (Join-Path $P.bench "serve_err.log")
  for ($i = 0; $i -lt 60; $i++) { if (Test-BenchOllamaUp) { break }; Start-Sleep 1 }
  $P.cur = $script:BenchBothCards; $P.gpuLoaded = $null
  return (Get-BenchSmiLines)
}
# "VRAM freed: ..." / "VRAM NOT FREED !! ..." - the line every runner logs before it signals ALL DONE.
function Format-BenchVramFreed($Lines) {
  $v = @($Lines)
  $stuck = @($v | Where-Object { ($_ -match '^\s*\d+\s*,\s*(\d+)') -and ([int]$Matches[1] -gt 8000) })
  return ($(if ($stuck.Count) { "VRAM NOT FREED !! " } else { "VRAM freed: " }) + ($v -join "  "))
}
# GPU lock: a runner records itself as the owner of the lock it runs under (LOCKING.md). One request
# can be silent for 15 to 120 minutes, and a model pull for up to $script:BenchPullTimeoutSec (12 h);
# bench_lock.ps1 does not reclaim a lock whose owner process is alive before the lock is 168 hours
# old (-MaxAgeHours, its last resort - then it does, owner alive or not). Until 2026-12-11 this comment,
# and the same one in four runners, said "never" and "a pull has no time limit at all" (external audit
# 2.5.t1-t3). Nothing is taken or released here - the orchestrator does that. Returns the lock
# script's answer for the runner's log.
function Register-BenchLockOwner([string]$BenchDir, [string]$Owner) {
  try { return ("lock: " + ((& (Join-Path $BenchDir "bench_lock.ps1") -Action adopt -OwnerPid $PID -Owner $Owner) -join " ")) }
  catch { return "lock: adopt not available (bench_lock.ps1 missing or older than 2026-12-05)" }
}

# --- llama.cpp ---------------------------------------------------------------------------------------
# The same, for a runner that starts llama-server itself. llama.cpp allocates weights, KV and compute
# buffers at startup, so the context is a property of the server and one VRAM reading after a start
# is the VRAM of every cell served by that start.
function New-BenchLcppPlacement {
  param([string]$Model, [string]$Gguf, [string]$Requested = "auto", [int]$Ctx = 0, [string]$SrvExe = "", $SrvArgs = @(), [string]$BenchDir = "",
        $Log = $null, [string]$What = "", [int]$Polls = 240)
  if (-not $BenchDir) { $BenchDir = Join-Path $HOME "bench" }
  return @{ engine = "llama.cpp"; model = $Model; gguf = $Gguf; requested = $Requested; ctx = $Ctx; srv = $SrvExe; args = @($SrvArgs); bench = $BenchDir
            log = $Log; what = $What; polls = $Polls; idle = $null; vramIdle = ""; bytes = [double]0; cur = ""; why = ""; override = ""; up = $false
            vramLoaded = "?"; smi = ""; srvDefaults = "?"; props = $null; ggufDecl = $null; fallbackWhy = ""; placementNote = ""; fellBack = $false
            disc = (Join-Path $BenchDir "discarded_attempts.jsonl") }
}
function Test-BenchLcppUp { try { return ((Invoke-RestMethod "http://127.0.0.1:8080/health" -TimeoutSec 3).status -eq "ok") } catch { return $false } }
# One argument of Start-Process -ArgumentList (external audit 2.5.e, 2026-12-11). Windows PowerShell 5.1
# joins the list with blanks and quotes nothing, so a GGUF path with a blank in it reached llama-server
# as two arguments. An argument that holds white space is put between double quotes, a backslash run at
# its end doubled (see ConvertTo-BenchNativeArg); any other argument is passed as it is. A double quote
# INSIDE an argument is not escaped: none of the arguments the runners pass can hold one (the GGUF path
# is a Windows path, which cannot; the others are fixed words and numbers).
function ConvertTo-BenchProcessArg([string]$Value) {
  if ($Value -notmatch '\s') { return $Value }
  return ('"' + (ConvertTo-BenchNativeArg $Value) + '"')
}
# Starts llama-server on $Dev and waits for /health. The outcome is $P.up.
function Start-BenchLcppServer($P, [string]$Dev) {
  $env:CUDA_DEVICE_ORDER = "PCI_BUS_ID"; $env:CUDA_VISIBLE_DEVICES = $Dev
  $argv = @($P.args | ForEach-Object { ConvertTo-BenchProcessArg ([string]$_) })
  $proc = Start-Process -FilePath $P.srv -ArgumentList $argv -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput (Join-Path $P.bench "lcpp_out.log") -RedirectStandardError (Join-Path $P.bench "lcpp_err.log")
  $P.cur = $Dev
  Write-BenchPlacementLog $P ("server starting {0} ctx={1} devices={2} model={3}" -f $P.what, $P.ctx, $Dev, $P.model)
  $P.up = $false
  for ($i = 0; $i -lt $P.polls; $i++) {
    try { $h = Invoke-RestMethod "http://127.0.0.1:8080/health" -TimeoutSec 3; if ($h.status -eq "ok") { $P.up = $true; break } } catch {}
    # a server that died (allocation failure) will never answer: stop waiting instead of polling for 12 minutes
    $dead = $false; try { if ($proc -and $proc.HasExited) { $dead = $true } } catch {}
    if ($dead) { Write-BenchPlacementLog $P "server process exited during startup (see lcpp_err.log)"; break }
    Start-Sleep 3
  }
}
# the next start truncates lcpp_err.log; keep the evidence of why one card was not enough
function Save-BenchLcppOneCardLog($P) { try { Copy-Item (Join-Path $P.bench "lcpp_err.log") (Join-Path $P.bench "lcpp_err_onecard.log") -Force -ErrorAction SilentlyContinue } catch {} }
# What the rows record about the running server. Called again after a restart on other devices, so the
# later rows describe the server that produced them.
function Read-BenchLcppLoaded($P) {
  $gpuUp = Get-BenchGpuState; $P.vramLoaded = $gpuUp.vram
  $P.smi = if ($gpuUp.ok) { $gpuUp.vram } else { "" }
  Write-BenchPlacementLog $P "server UP; vram(MiB): $($P.smi)"
  # On Windows the driver may spill into shared system memory instead of failing an allocation; a card
  # that is full to the brim after load is the visible sign. Not acted on (unverified on this stand), only said.
  if ($gpuUp.ok -and ($P.cur -eq $script:BenchBigCard)) {
    $c1 = $gpuUp.cards[$script:BenchBigCard]
    if ($c1 -and (([int]$c1.total - [int]$c1.used) -lt 256)) { Write-BenchPlacementLog $P ("WARNING: GPU 1 is full after load ({0} of {1} MiB) - if tok/s looks low, re-run with -Devices 0,1" -f $c1.used, $c1.total) }
  }
  $P.props = Get-BenchLcppDefaults; $P.srvDefaults = $P.props.text
  # memory on a card this server was not given means some other server holds a model - said in every row
  $P.placementNote = Get-BenchPlacementNote $P.cur $P.idle $gpuUp
  if ($P.placementNote) { Write-BenchPlacementLog $P ("WARNING: " + $P.placementNote) }
}
# Free the cards (kill Ollama and any llama-server), decide the device list, start the server. If auto
# said "fits one card" and the server disagreed, the old default (both cards) would have run this model:
# go back to it rather than lose the run. An explicit -Devices is never overridden. Returns the
# decision; $P.up says whether a server is running.
function Enter-BenchLcppPlacement($P) {
  Stop-BenchServers
  $P.idle = Wait-BenchGpuIdle; $P.vramIdle = $P.idle.vram
  $P.bytes = if ($P.requested -eq "auto") { Get-GgufBytes $P.gguf } else { [double]0 }
  $sel = Select-BenchDevices $P.requested $P.bytes $P.ctx "q8_0" $P.idle -Model $P.model -BenchDir $P.bench
  $P.why = $sel.why; $P.override = $sel.override
  Write-BenchPlacementLog $P ("devices: requested={0} using={1} [{2}] - {3}; idle vram(MiB): {4}" -f $P.requested, $sel.devices, (Get-BenchGpuLabel $sel.devices), $sel.why, $P.vramIdle)
  Start-BenchLcppServer $P $sel.devices
  if ((-not $P.up) -and ($P.requested -eq "auto") -and ($P.cur -ne $script:BenchBothCards)) {
    Save-BenchLcppOneCardLog $P
    Write-BenchPlacementLog $P ("AUTO-FALLBACK: server did not come up on devices={0}; restarting on {1} (stderr of the first attempt: lcpp_err_onecard.log)" -f $P.cur, $script:BenchBothCards)
    $P.fallbackWhy = ("start: the server did not come up on devices={0}" -f $P.cur)
    Stop-BenchServers
    Start-BenchLcppServer $P $script:BenchBothCards
  }
  if ($P.up) { Read-BenchLcppLoaded $P }
  return $sel
}
# What an llama.cpp row says about placement and provenance, as one ordered meta.
# -Offline is the dry run: no server exists, so what /props reports is not known and the row skeleton
# says so instead of naming a label or a source.
function New-BenchLcppMeta {
  param($P, [string]$Release, [int]$NumPredict, $Sent, [string]$Sampling = "", [int]$Samples = 0, [switch]$Offline, $Card = $null, $CardEntry = $null)
  $meta = [ordered]@{ engine = "llama.cpp"; release = $Release; gguf = (Split-Path $P.gguf -Leaf); host = (Get-BenchHost); gpus = (Get-BenchGpuLabel $P.cur); num_ctx = $P.ctx; num_predict = $NumPredict
                      temp = $Sent.temp; kv_cache = "q8_0"; flash_attn = "1"; ts = (Get-Date -Format o) }
  $meta["top_p"] = $Sent.top_p; $meta["top_k"] = $Sent.top_k; $meta["think"] = $Sent.think; $meta["reasoning_format"] = "none"
  # what applied: the values the server reports for itself (/props), and which of them the GGUF declares
  if ($null -eq $P.ggufDecl) { $P.ggufDecl = Get-BenchGgufSampling $P.gguf }
  # -Card: the vendor card whose values this request carries; -CardEntry: an entry exists for the model
  $cu = Get-BenchCardUse $Card $CardEntry "llama.cpp" "openai" (ConvertTo-BenchSentMap $Sent.temp $Sent.top_p $Sent.top_k) ([bool]$Offline)
  $si = New-BenchSamplerInfo -Engine "llama.cpp" -Sent $cu.sent -Declared $P.ggufDecl -Props $P.props -Offline:$Offline -Card $cu.send -CardSkip $cu.skip -CardSkipWhy $cu.why -CardUnused $cu.unused
  if ($Sampling) { $meta["sampling"] = (Get-BenchRowLabel $Sampling $si -Offline:$Offline -CardEntry $cu.entry) }
  if ($Samples -gt 0) { $meta["samples"] = $Samples }
  $meta["devices"] = $P.cur; $meta["devices_requested"] = $P.requested; $meta["vram_idle"] = $P.vramIdle; $meta["vram_after_load"] = $P.vramLoaded
  $meta["server_defaults"] = $P.srvDefaults; $meta["gguf_sampling"] = $P.ggufDecl.text
  Add-BenchStamp $meta
  Add-BenchSamplerMeta $meta $si
  Add-BenchCardMeta $meta $Card $si
  if ($P.override) { $meta["devices_override"] = $P.override }
  if ($P.fallbackWhy) { $meta["auto_fallback"] = $P.fallbackWhy }
  if ($P.placementNote) { $meta["placement_warning"] = $P.placementNote }
  return $meta
}
# After a chat call that returned HTTP 200: what goes into meta besides done_reason. A reply without a
# token count and without a finish reason is not a finished generation (same test as for Ollama, same
# keys in the row): runner_state says whether the server still answers, reply_cut what the reply looks
# like. llama.cpp has no token-repeat guard of its own, so a repetition run at the end is recorded
# (repeat_unit / repeat_count) but the cause stays "unknown" unless the server is gone.
# The text an llama.cpp runner stores for a chat reply: -> @{ text; field }. field is "content",
# "reasoning_content" (content blank) or "reasoning_content+content". External audit 2.5.c, 2026-12-11:
# the runners asked PowerShell whether content was "true", and a content of "\n" is - so a reply whose
# whole text was in reasoning_content was stored as the reasoning glued to a line break, with nothing
# to tell where the reasoning ended. Now a content that is only white space is no content, and when
# both are there the reasoning is stored between <think> tags in front of the content, which is how
# the graders cut it (response_norm.strip_think, grader.answer_text).
function Get-BenchLcppText($Msg) {
  $c = [string]$Msg.content; $rc = [string]$Msg.reasoning_content
  $hasC = (-not [string]::IsNullOrWhiteSpace($c)); $hasR = (-not [string]::IsNullOrWhiteSpace($rc))
  if ($hasC -and $hasR) { return @{ text = ("<think>" + $rc + "</think>" + $c); field = "reasoning_content+content" } }
  if ($hasR) { return @{ text = $rc; field = "reasoning_content" } }
  return @{ text = $c; field = "content" }
}
# HTTP 200 that is no reply (external audit 2.5.f, 2026-12-11): "" when the reply is one, else what is
# wrong with it - the runner then treats the call as failed (an ERROR row, drawn again by the next
# run) instead of storing an empty answer with ok_http true. -Engine ollama: a reply object without
# an "error" field; llama.cpp: the same, with at least one entry in "choices".
function Get-BenchReplyProblem($Reply, [string]$Engine = "ollama") {
  if ($null -eq $Reply) { return "HTTP 200 without a reply" }
  if ($Reply -is [string]) { return "HTTP 200 with a reply that is not JSON" }
  $err = $null; try { $err = $Reply.error } catch {}
  if ($null -ne $err -and ([string]$err) -ne "") {
    $t = $(if ($err -is [string]) { $err } else { try { ($err | ConvertTo-Json -Compress -Depth 4) } catch { [string]$err } })
    if ($t.Length -gt 300) { $t = $t.Substring(0, 300) + "..." }
    return ("HTTP 200 with an error: " + $t)
  }
  if ($Engine -ne "ollama") {
    $n = 0; try { $n = @($Reply.choices | Where-Object { $null -ne $_ }).Count } catch { $n = 0 }
    if ($n -eq 0) { return "HTTP 200 without choices" }
  }
  return ""
}
function Get-BenchLcppAfterCall {
  param($Reply, [string]$Text = "")
  $m = [ordered]@{}
  $ec = $null; $dr = $null
  try { $ec = $Reply.usage.completion_tokens } catch {}
  try { $dr = $Reply.choices[0].finish_reason } catch {}
  $m["done_reason"] = [string]$dr
  try { if ($null -ne $Reply.usage.prompt_tokens) { $m["prompt_tokens"] = $Reply.usage.prompt_tokens } } catch {}
  # Where the stored text came from, when it is not simply message.content. The llama.cpp runners
  # store reasoning_content when content is blank, and both when the server sent both (a build that
  # ignores --reasoning-format none) - see Get-BenchLcppText, whose test this is, so the key cannot
  # disagree with the text. The row says so, as the Ollama rows do for .thinking: a grader must be able
  # to tell a delivered answer from reasoning.
  try {
    $msg = $Reply.choices[0].message
    $f = (Get-BenchLcppText $msg).field
    if ($f -ne "content") { $m["answer_field"] = $f }
  } catch {}
  if (Test-BenchIncomplete $ec $dr) {
    $state = $(if (Test-BenchLcppUp) { "loaded" } else { "gone" })
    $run = Get-BenchRepeatTail $Text
    $m["runner_state"] = $state
    $m["reply_cut"] = $(if ($state -eq "gone") { "runner_gone" } else { "unknown" })
    if ($null -ne $run) { $m["repeat_unit"] = $run["unit"]; $m["repeat_count"] = $run["count"] }
  }
  return $m
}
# auto put the model on one card and the server died there in mid-run - memory can grow during a long
# generation, so "it loaded" is not "it fits". The old default would have run this cell, so go back to
# both cards and repeat it, once. Decided by the server being gone (a failed call that was not the
# client's own timeout, and /health no longer answering), never by an answer. Returns $null when
# nothing is to be done, else @{ repeat; note }: repeat = the server is back on both cards and the
# cell must be run again (note = meta.discarded_attempt); repeat = $false = the restart failed too.
# -Meta (external audit 2.5.q, 2026-12-11): the row's meta after Get-BenchLcppAfterCall. A reply that
# came back as HTTP 200 without a token count and without a finish reason while the server is gone
# (reply_cut = runner_gone, and no repetition run at its end) is the server dying in mid-generation
# just as a failed call is - the Ollama runners have treated it so since 2026-12-05 (rule 3 of
# Get-BenchFallbackReason); the llama.cpp runners kept it as the cell's row.
# A restart that fails (external audit 2.5.p, 2026-12-11) leaves no reading of the dead server behind:
# the later rows (ERROR rows) say vram_after_load "?", no server_defaults, no placement warning. They
# carry no auto_fallback: no row ran on both cards, and that key says a row did (the log line
# SERVER_FAILED names the failed restart).
function Invoke-BenchLcppFallback {
  param($P, $Rec, $CallErr, [bool]$TimedOut, [string]$TestId, $Meta = $null)
  $cut = $false
  try { $cut = (($null -eq $CallErr) -and $Meta -and ([string]$Meta["reply_cut"] -eq "runner_gone") -and (-not $Meta.Contains("repeat_count"))) } catch { $cut = $false }
  if (((($null -eq $CallErr) -and (-not $cut))) -or $TimedOut -or ($P.requested -ne "auto") -or ($P.cur -ne $script:BenchBigCard) -or $P.fellBack -or (Test-BenchLcppUp)) { return $null }
  $P.fellBack = $true
  Save-BenchLcppOneCardLog $P
  $why = $(if ($cut) { "the server died on devices={0} in mid-generation (HTTP 200 without a token count, server gone)" -f $P.cur } else { "the server died on devices={0} ({1})" -f $P.cur, $CallErr })
  Write-BenchPlacementLog $P ("AUTO-FALLBACK {0}: {1}; restarting on {2} and repeating this cell (stderr of the dead server: lcpp_err_onecard.log)" -f $TestId, $why, $script:BenchBothCards)
  Stop-BenchServers
  Start-BenchLcppServer $P $script:BenchBothCards
  if (-not $P.up) {
    Write-BenchPlacementLog $P "SERVER_FAILED to restart on both cards (see lcpp_err.log) - the remaining cells will be ERROR rows"
    $P.vramLoaded = "?"; $P.smi = ""; $P.srvDefaults = "?"; $P.props = $null; $P.placementNote = ""
    return @{ repeat = $false; note = $null }
  }
  # only now is the failed attempt really thrown away: keep it, and let the rows say so
  $Rec["discard_reason"] = $why
  try { $null = Add-BenchRow $P.disc $Rec } catch {}
  $note = New-BenchDiscardNote $why $Rec (Split-Path $P.disc -Leaf)
  $P.fallbackWhy = ("{0}: {1}" -f $TestId, $why)
  Read-BenchLcppLoaded $P
  return @{ repeat = $true; note = $note }
}
# Free VRAM before signalling ALL DONE: hard-kill the server, wait for the cards to drain, and do not
# leave CUDA_VISIBLE_DEVICES=1 behind in the calling shell after a run that picked the 32 GB card by
# itself (an explicit list is the operator's and stays). Returns the final reading as text lines.
function Reset-BenchLcpp($P) {
  Get-Process -Name "llama-server" -ErrorAction SilentlyContinue | Stop-Process -Force
  if ($P.requested -eq "auto") { $env:CUDA_VISIBLE_DEVICES = $script:BenchBothCards }
  for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep 1
    $g = Get-BenchGpuState; $busy = $false
    if ($g.ok) { foreach ($k in @($g.cards.Keys)) { if ([int]$g.cards[$k].used -gt 8000) { $busy = $true } } }
    if (-not $busy) { break }
  }
  return (Get-BenchSmiLines)
}

# --- tests files ------------------------------------------------------------------------------------
# Tests of one or more files, in file order: @{ map = id -> test; order = ids; doc = header of the first
# file }. A path is taken as given when it exists, else relative to the bench folder.
function Read-BenchTests([string[]]$Files, [string]$BenchDir) {
  $out = @{ map = @{}; order = @(); doc = $null; paths = @() }
  foreach ($tf in $Files) {
    $p = $tf
    if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { $p = Join-Path $BenchDir $tf }
    $doc = Get-Content -LiteralPath $p -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($null -eq $out.doc) { $out.doc = $doc }
    $out.paths += $p
    foreach ($t in $doc.tests) { $out.map[$t.id] = $t; $out.order += $t.id }
  }
  return $out
}
# --- annulled tests ---------------------------------------------------------------------------------
# A test definition may carry   "annulled": {"date": "YYYY-MM-DD", "reason": "why the task is defective"}
# (bench\master_table.py, annulment(): WTF task E, whose statement does not name the rule its hidden
# cases assume). The aggregation counts such a task in no score, no count and no denominator. A runner
# that knows the field does not SEND the task: a generation nobody counts costs the stand up to the
# whole envelope of the suite. Rows a model already has for the task stay where they are.
# The field is written by hand, and master_table.py reads it strictly; this reads it by the same rule:
#   absent, null, false                                            -> not annulled, the task is sent
#   an object whose "reason" is a non-empty text and whose "date"
#   is a text, null or absent                                      -> annulled, the task is not sent
#   anything else (true, a text, a number, a list, an object
#   without a reason, a reason or a date that is no text)          -> .error: the runner refuses to
#                                                                     start. Whether a task is sent is
#                                                                     not guessed, in either direction.
# The same rule to the letter (repair after the review of the integration pass, 2026-12-07; until then
# this function read three kinds of input as "annulled" that master_table.py reads otherwise):
#   * the three names are taken in their exact case, as a Python dict takes them. A field spelled
#     "Annulled" is not this field: the task is sent, as master_table.py counts it. "Reason" is no
#     reason and "Date" no date. (PowerShell finds a property whatever its case, and this did.)
#   * a value is taken as it stands: a list is no text, a list of one element either. (Assigned
#     through a subexpression, $( ... ), a one-element list arrives as its element - and did.)
#   * "non-empty", and what is trimmed off a reason and a date, is what Python's str.strip() calls
#     blank ($script:BenchPyBlank): .NET's own Trim() leaves U+001C to U+001F standing.
# selftest_runners.ps1 puts one list of inputs to this function and to annulment() itself - the
# function, taken out of master_table.py by name - wherever that file lies next to the runners or one
# folder up. The two must agree on every input but those of the two kinds that follow.
# Two kinds of input Windows PowerShell 5.1 cannot hand over the way Python reads them. Both stop the
# run; neither is ever read as "annulled" or as "the task counts":
#   * a text written "\/Date(<n>)\/" (with the escaped slashes) as reason or date: ConvertFrom-Json
#     makes a date value of it, which is no text here (.error). To Python it is a text;
#   * two names of one object that differ only in case ("annulled" next to "Annulled"):
#     ConvertFrom-Json refuses the whole file, so a runner finds no task in it (the WTF runners then
#     say TESTS_MISSING). Python reads such a file.
# -> @{ annulled = bool; date; reason; error = "" or what the field holds }
$script:BenchPyBlank = [char[]](@(0x09..0x0D) + @(0x1C..0x20) + @(0x85, 0xA0, 0x1680) + @(0x2000..0x200A) + @(0x2028, 0x2029, 0x202F, 0x205F, 0x3000))
function Get-BenchAnnulment($Test) {
  $out = @{ annulled = $false; date = ""; reason = ""; error = "" }
  $prop = $null
  try { $prop = @($Test.PSObject.Properties | Where-Object { $_.Name -ceq "annulled" })[0] } catch { $prop = $null }
  if ($null -eq $prop) { return $out }
  $v = $prop.Value
  if (($null -eq $v) -or (($v -is [bool]) -and (-not $v))) { return $out }
  if ($v -is [System.Management.Automation.PSCustomObject]) {
    # plain assignments: the value keeps its type, a list stays a list
    $rv = $null; $dv = $null
    foreach ($p in $v.PSObject.Properties) { if ($p.Name -ceq "reason") { $rv = $p.Value } elseif ($p.Name -ceq "date") { $dv = $p.Value } }
    if (($rv -is [string]) -and ($rv.Trim($script:BenchPyBlank).Length -gt 0) -and (($null -eq $dv) -or ($dv -is [string]))) {
      $out.annulled = $true; $out.reason = $rv.Trim($script:BenchPyBlank)
      if ($dv -is [string]) { $out.date = $dv.Trim($script:BenchPyBlank) }
      return $out
    }
  }
  # -InputObject: piped, an empty list would send nothing and leave no text - and an empty .error reads
  # as "no error" to the caller. The text is never empty.
  $shown = ""
  try { $shown = [string](ConvertTo-Json -InputObject $v -Compress -Depth 4) } catch { $shown = "" }
  $shown = ($shown -replace '\s+', ' ').Trim()
  if (-not $shown) { $shown = "(a value of type " + $v.GetType().Name + ")" }
  if ($shown.Length -gt 160) { $shown = $shown.Substring(0, 160) + "..." }
  $out.error = $shown
  return $out
}
# The tests of a run, split: @{ send = ids to send, in order; annulled = ordered id -> @{ date; reason };
# error = "" or the text for the log (the first test whose field cannot be read as either) }.
function Split-BenchAnnulled($Map, $Order) {
  $out = @{ send = @(); annulled = [ordered]@{}; error = "" }
  foreach ($id in @($Order)) {
    $a = Get-BenchAnnulment $Map[$id]
    if ($a.error) {
      $out.error = ("task {0} carries ""annulled"" = {1}. An annulled task carries ""annulled"": {{""date"": ""YYYY-MM-DD"", ""reason"": ""why the task is defective""}} with a non-empty reason; a task that counts carries no such field (or null, or false). Nothing else is read as either, so correct the test definition" -f $id, $a.error)
      return $out
    }
    if ($a.annulled) { $out.annulled[[string]$id] = @{ date = $a.date; reason = $a.reason } } else { $out.send += [string]$id }
  }
  return $out
}
# The log line for a task that is not sent.
function Format-BenchAnnulled([string]$Id, $Record, [string]$File) {
  return ("ANNULLED {0} - not sent: {1} marks the task as annulled ({2}{3}). The aggregation counts it in no score and no total; rows this model already has for it stay as they are" -f $Id, $File, $(if ($Record.date) { $Record.date + ": " } else { "" }), $Record.reason)
}

# A JSON request body made safe for Windows PowerShell 5.1, which posts a string body as ISO-8859-1
# unless told otherwise: every character outside ASCII is written as a \uXXXX escape, which JSON reads
# back as the same character. (ConvertTo-Json leaves such characters as they are; they can only occur
# inside JSON strings, where the escape is legal.) Used for custom tests files only - the legacy suites
# keep sending what they always sent, one of their prompts holds a euro sign.
function ConvertTo-BenchAsciiJson([string]$Json) {
  return [regex]::Replace($Json, '[^\x00-\x7F]', { param($m) '\u{0:x4}' -f [int][char]$m.Value })
}

# --- request bodies -----------------------------------------------------------------------------------
# -Sampling protocol: exactly the values the corpus was generated with (Ollama: temperature 0.2 and
#   nothing else; llama.cpp: 0.2 / top_p 0.9 / top_k 40). Budgets and context are not sampler fields.
# -Sampling unpinned (old name: vendor): NO sampler field at all. What then applies is the package's
#   own value where it declares one and the engine's default where it does not - the row says which
#   (see "sampler settings that applied" below).
#   -Card (unpinned arm only): the vendor card that is IN USE for this run - its values are put into the
#   request. A runner passes it only after it has established that the package declares no sampler
#   parameter (Resolve-BenchVendorCard); see "vendor cards" below.
# No seed is ever sent: both engines then draw a fresh random seed per request, which is what makes
# the k samples of a multi-sample run independent draws.
function New-OllamaBody {
  param([string]$Model, [string]$Prompt, [int]$NumCtx, [int]$NumPredict, [string]$Sampling = "protocol", [string[]]$Stop = @(), [bool]$Think = $false, $Card = $null)
  $opt = [ordered]@{}
  if ((Get-BenchArm $Sampling) -ne $script:BenchArmUnpinned) { $opt["temperature"] = 0.2 }
  elseif ($Card) { $cs = Split-BenchVendorCard $Card "ollama" "native"; foreach ($k in @($cs.send.Keys)) { $opt[$k] = $cs.send[$k] } }
  $opt["num_ctx"] = $NumCtx; $opt["num_predict"] = $NumPredict
  if ($Stop -and $Stop.Count) { $opt["stop"] = $Stop }
  $b = [ordered]@{ model = $Model; prompt = $Prompt; stream = $false; options = $opt }
  if ($Think) { $b["think"] = $true }
  return $b
}

function New-LcppBody {
  param([string]$Prompt, [int]$MaxTokens, [string]$Sampling = "protocol", $Card = $null)
  $b = [ordered]@{ model = "m"; messages = @(@{ role = "user"; content = $Prompt }) }
  if ((Get-BenchArm $Sampling) -ne $script:BenchArmUnpinned) { $b["temperature"] = 0.2; $b["top_p"] = 0.9; $b["top_k"] = 40 }
  elseif ($Card) { $cs = Split-BenchVendorCard $Card "llama.cpp" "openai"; foreach ($k in @($cs.send.Keys)) { $b[$k] = $cs.send[$k] } }
  $b["max_tokens"] = $MaxTokens; $b["stream"] = $false
  return $b
}

# What the request body ACTUALLY carries, for meta. Reading it back from the body (instead of writing
# a second literal next to the request literal, as v1 did) means meta cannot drift from the request.
function Read-BenchSent($Body) {
  $src = @($Body)
  if ($Body.Contains("options")) { $src += $Body["options"] }
  $out = [ordered]@{}
  foreach ($pair in @(@("temp", "temperature"), @("top_p", "top_p"), @("top_k", "top_k"))) {
    $val = $script:BenchNotSent
    foreach ($h in $src) { if ($h.Contains($pair[1])) { $val = $h[$pair[1]] } }
    $out[$pair[0]] = $val
  }
  $out["think"] = $script:BenchNotSent
  if ($Body.Contains("think")) { $out["think"] = $Body["think"] }
  return $out
}

# --- results files and resume -------------------------------------------------------------------------
# The three corpus files hold ONE kind of row: one generation per cell at temperature 0.2, no sample
# index. master_table.py refuses a corpus file that holds anything else - a row of another sampling arm,
# or a row with a sample index, whichever model it belongs to. So a run of the corpus suites that is
# anything else is a study and is never routed there:
#   * the unpinned arm (no sampler field sent), and
#   * a run that writes a sample index (-Samples), of either arm - since file version 6; until then a
#     sampled protocol run was sent to the corpus file, where its rows stopped the next aggregation.
# Both go to results_study_<same suffix>.jsonl, the files the k=3 A/B study of 2026-12-05 wrote, both
# arms side by side (results_study_new.jsonl, ..._reason3.jsonl, ..._text.jsonl). study_table.py reads
# those and refuses a row WITHOUT a sample index, which is why a run of the unpinned arm always writes
# one (the runners: sample = 1 when -Samples is not given).
$script:BenchCorpusFiles = @("results_new.jsonl", "results_reason3.jsonl", "results_text.jsonl")
function Test-BenchCorpusFile([string]$Path) {
  if (-not $Path) { return $false }
  return ($script:BenchCorpusFiles -contains (Split-Path $Path -Leaf))
}
function Get-BenchResultsFile([string]$BenchDir, [string]$MainName, [string]$Sampling = "protocol", [bool]$Sampled = $false) {
  if ($Sampled -or ((Get-BenchArm $Sampling) -eq $script:BenchArmUnpinned)) { return (Join-Path $BenchDir ("results_study_" + ($MainName -replace '^results_', ''))) }
  return (Join-Path $BenchDir $MainName)
}
# Does a run write a sample index on its rows? With an explicit -Samples, always; and always on the
# unpinned arm, whose rows are study rows (see above). -HasSamples = the caller's
# $PSBoundParameters.ContainsKey("Samples").
function Test-BenchSampledRun([bool]$HasSamples, [string]$Sampling = "protocol") {
  return ($HasSamples -or ((Get-BenchArm $Sampling) -eq $script:BenchArmUnpinned))
}
# Why an explicit -ResultsFile cannot be used for this run: "" or the text for BAD_ARGS. A corpus file
# takes the rows of a plain protocol run of the corpus suites and nothing else.
function Get-BenchResultsFileProblem([string]$ResultsFile, [bool]$Custom, [bool]$Sampled, [string]$Sampling = "protocol") {
  if (-not (Test-BenchCorpusFile $ResultsFile)) { return "" }
  $leaf = Split-Path $ResultsFile -Leaf
  if ($Custom) { return "-ResultsFile $leaf is a corpus file; rows of another instance set must not go there" }
  if ((Get-BenchArm $Sampling) -eq $script:BenchArmUnpinned) { return "-ResultsFile $leaf is a corpus file; rows generated without sampler fields (-Sampling unpinned) are a study and must not go there" }
  if ($Sampled) { return "-ResultsFile $leaf is a corpus file; it holds one generation per cell, and rows with a sample index (-Samples) stop the aggregation there (master_table.py). Leave -ResultsFile out (the rows then go to the study file) or name another file" }
  return ""
}

# Resume map. A cell counts as done only if the HTTP call succeeded AND the response is not an
# error/timeout marker (unchanged rule); failed cells are retried on re-run.
#   not sampled: key "model|test" - any usable row of the cell, as always.
#   sampled:     key "model|test|sample" - only rows of this runner's tier that carry that sample index.
# A row counts only for its own sampling arm (rows without the field are protocol rows), because a
# study file holds both arms side by side. The arm is read with Get-BenchRowArm, so a row labelled
# "vendor" (written before 2026-12-06), "vendor_declared" or "engine_default" is a row of the unpinned arm.
#
# ONE LAYOUT PER FILE (second external review, finding 4; made a property of the FILE in file version 6).
# A results file is either one generation per cell (no row has a sample index) or sampled throughout
# (every row has one). Three readers depend on it, each in its own way: scoring.py raises
# MixedSamplesError on a cell that holds both kinds of base row; master_table.py refuses a corpus file
# in which any row has a sample index; study_table.py refuses a study file in which any row has none.
# So the same pass that builds the resume map looks for a base row of the OTHER layout anywhere in the
# file - whatever its model, sampling arm or test - and reports the first one in .mix; the runner then
# refuses to start (MIXED_SAMPLES). Version 5 looked only at this model's rows of this arm in the cells
# of the run, so a sampled run of a model that had no rows yet was let into a file full of plain rows.
# Retry rows (tier *_big, meta.retrunc) are not base rows for scoring.py and are not looked at; a
# failed row counts (scoring.py counts it too); a line that is not a JSON object with a test_id is not
# a row. -TestIds is accepted and ignored: callers written for version 5 pass it.
#
# ONE SPELLING PER MODEL (.alias). Rows are keyed by the model name as it is written - here, in
# scoring.py and in master_table.py. Ollama reads "qwen4" and "qwen4:latest" as one model, and so does
# this library where it asks the daemon; a run typed with the other spelling would therefore start a
# second "model" for the same weights (all cells again, or - if the two were treated as one here - the
# missing cells under the second name). The pass reports the first stored row whose model differs from
# -Model only by a trailing ":latest"; the runner refuses to start (MODEL_SPELLING).
#
# Cost. A line is parsed only when it has to be: when it holds the model's name (the last path segment
# without ":latest", and only when that consists of characters no JSON writer escapes, so a line can
# never be skipped because of how it was written), or when it may be a row of the other layout - told
# from the text: a JSON writer puts a top-level sample index on the line as the key "sample" in double
# quotes, and inside a string value a double quote is always written with a backslash before it, so a
# line without that text has no sample index. Once a row of the other layout is found no further line
# is parsed for it. On the corpus files (2026-12-06: no line holds that text) a plain run parses this
# model's lines only, as before.
#
# ONE SAMPLER SETTING PER MODEL (.labels, .cards; file version 8). For the base rows of -Model on the
# run's arm - failed rows included, the tables count them; retry rows not - the pass also reports
#   .labels   label -> the first line that carries it (Get-BenchStoredLabel)
#   .cards    for the rows labelled vendor_card: the values with the source "card", as one text
#             (Get-BenchCardKey) -> @{ line; url; date } of the first row generated with them
# Get-BenchLabelCheck (below, "one sampler setting per model in a results file") reads them.
#
# CELLS WHOSE ROWS ARE FAILED CALLS (.failed; file version 9). The resume rule above has a consequence
# that was nowhere on record: a sample that ended as a failed call (a time limit, an HTTP error - an
# "ERROR: ..." row) is generated AGAIN by every later run of the same command, a top-up to more samples
# included, and the readers then score the sample on that later row (scoring.scored_rows: the first
# usable row of a sample index). A sample that ended as a wrong answer is never generated again. So
# the pass also counts, per cell key (the same keys as .done), the base rows of -Model on the run's arm
# that are no answer; a retry row is not counted. The runner reads it with Get-BenchErrorRows before
# it sends a cell, writes the number into the new row (meta.redrawn_after_error) and says the total
# of the run in its log (Format-BenchRedraw).
function Test-BenchRetryRow($Row) {
  try { return (([string]$Row.tier).EndsWith("_big") -or [bool]($Row.meta -and $Row.meta.retrunc)) } catch { return $false }
}
# A row holds an ANSWER: the call succeeded (ok_http true) and the text is not a runner's own "ERROR: ..."
# marker - in exactly that case, as scoring.py reads it (str.startswith). Every runner of the set asks
# this function (until 2026-12-11 each had its own copy with the case-blind -notlike).
function Test-BenchRowAnswer($Row) {
  try { return (($Row.ok_http -eq $true) -and (-not ([string]$Row.response).StartsWith("ERROR:", [StringComparison]::Ordinal))) } catch { return $false }
}
# --- what a runner stores of a reply (external audit 2.1.a-d, 2026-12-11) ------------------------------
# The graders read the stored text again at grade time (response_norm.delivered_text for text and
# reasoning, grader.answer_text for coding), so a runner gains nothing by cutting the text before it
# stores it and can only lose: a runner-side cut that differs from the reader's turns the reader's
# input into something the reader would not have made of the raw reply. The rules of the set:
#   * coding rows (and WTF rows, graded by the coding grader) store the reply as it came;
#   * the text and reasoning runners that still cut use the functions below, which do what two of
#     response_norm's functions do and nothing more: Get-BenchFinalChannel = final_channel (the same
#     END set, the named "final" channel, the generic <|message|> fallback), Remove-BenchThinkBlocks =
#     _drop_think_blocks (<think>...</think> blocks only). What strip_think adds - the dialects folded
#     onto <think> (<ifm|think>, <|content_thinking|>, <|channel>thought, <seed:think>) and the close-only
#     rule (the text after the last </think> when no <think> is left) - is NOT done here: the readers do
#     it at grade time (response_norm.normalize / delivered_text), on the stored text.
#   What that means for an unfinished reply, said plainly because the first account of these fixes got
#   it wrong: a reply that ends inside its analysis channel ("<|channel|>analysis<|message|>We need ...",
#   or "<|start|>assistant to=self<|message|>draft") comes back as an open "<think>" block here, exactly
#   as response_norm.final_channel returns it since protocol v4.2 (audit 3.1.2; until the integration of
#   2026-12-12 this copy, like response_norm before v4.2, dropped the marker and kept the draft as text).
#   Since v4.2 the readers also look for a harmony channel only outside closed reasoning (audit 3.1.3);
#   this copy cannot see reasoning, so bench_lcpp_suite.ps1 keeps a reply that holds a reasoning marker
#   as it came and leaves it to the readers. Only the coding and WTF rows are never cut, because their
#   grader (grader.answer_text) reads the markers itself.
# Remove-BenchThinkBlocks: the text without its <think>...</think> blocks - what
# [regex]::Replace($t, '<think>.*?</think>', '', 'Singleline, IgnoreCase') returns, in one pass over the
# tags. That regex scans to the end of the text from every opening tag that is never closed: 8,000 such
# tags in a looping reply took minutes on the stand's CPU (O(N^2)); this takes milliseconds.
function Remove-BenchThinkBlocks([string]$Text) {
  if ([string]::IsNullOrEmpty($Text)) { return $Text }
  $sb = New-Object System.Text.StringBuilder
  $pos = 0; $opened = -1; $cut = $false
  foreach ($m in [regex]::Matches($Text, '<(/?)think>', 'IgnoreCase')) {
    if (-not $m.Groups[1].Value) { if ($opened -lt 0) { $opened = $m.Index } }
    elseif ($opened -ge 0) {
      $null = $sb.Append($Text, $pos, $opened - $pos)
      $pos = $m.Index + $m.Length; $opened = -1; $cut = $true
    }
  }
  if (-not $cut) { return $Text }
  $null = $sb.Append($Text, $pos, $Text.Length - $pos)
  return $sb.ToString()
}
# response_norm.final_channel: the last to=user channel; else the last named "final" channel (the
# llm-jp dialect, whose blocks end in <|end|>); else the last <|message|> block; else the text as it is.
# A last block that is a REASONING block (analysis / to=self) and runs to the end of the text without a
# terminator comes back as an open "<think>" block, as response_norm.final_channel returns it since
# protocol v4.2 (audit 3.1.2): the model never left its reasoning (integration of the fixes, 2026-12-12).
function Get-BenchFinalChannel([string]$Text) {
  if ([string]::IsNullOrEmpty($Text)) { return $Text }
  $end = '(?:<\|eot\|>|<\|eom\|>|<\|end\|>|<\|return\|>|$)'
  foreach ($pat in @(('to=user<\|message\|>(.*?)' + $end), ('<\|channel\|>\s*final\s*<\|message\|>(.*?)' + $end))) {
    $ms = [regex]::Matches($Text, $pat, 'Singleline')
    if ($ms.Count -gt 0) { return $ms[$ms.Count - 1].Groups[1].Value.Trim() }
  }
  $ms = [regex]::Matches($Text, ('<\|message\|>(.*?)' + $end), 'Singleline')
  if ($ms.Count -eq 0) { return $Text }
  $last = $ms[$ms.Count - 1]
  # response_norm: nothing but blanks after the block, no terminator at its end, and a reasoning head in
  # the 200 characters in front of it (searched as Python searches it: the text before the block, from 200 back)
  $open = ([string]::IsNullOrWhiteSpace($Text.Substring($last.Index + $last.Length)) -and
           ($last.Value -notmatch '(?:<\|eot\|>|<\|eom\|>|<\|end\|>|<\|return\|>)\z') -and
           ([regex]::new('(?:<\|channel\|>\s*analysis\b[^<]*|\bto=self\s*)\z', 'IgnoreCase').Match($Text.Substring(0, $last.Index), [Math]::Max(0, $last.Index - 200)).Success))
  if ($open) { return ("<think>" + $last.Groups[1].Value.Trim()) }
  return $last.Groups[1].Value.Trim()
}
# Token budget a stored row was generated under, for the retry runners' "was it cut at its cap?" - the
# same lookup as scoring.budget(): meta.num_predict, else n_predict, else max_tokens; a row that records
# none of them gets -Default. A recorded value that is not a positive whole number is NO budget: the
# answer is 0 and the caller leaves the row alone (scoring.budget_problem calls such a row damaged).
# Until 2026-12-11 the retry runners read such a value as "no budget" and used 20,000 in its place
# (external audit 2.5.y). Every one of the three fields that is there is read, as scoring.budget and
# budget_problem read them: a damaged one makes the row damaged even when an earlier field holds a
# budget (the first version of this fix stopped at the first field that was there).
function ConvertTo-BenchBudget($v) {
  if (($v -is [bool]) -or (($v -is [string]) -and ($v -notmatch '^\s*\d+\s*$'))) { return 0 }   # as_budget: digits as text count, other text does not
  $d = ConvertTo-BenchNumber $v
  if (($null -eq $d) -or ([double]$d -le 0) -or ([double]$d -ne [math]::Floor([double]$d)) -or ([double]$d -ge 1e12)) { return 0 }
  return [long][double]$d
}
function Get-BenchRowBudget($Row, [int]$Default) {
  $meta = $null; try { $meta = $Row.meta } catch {}
  if ($meta) {
    $named = [long]0
    foreach ($k in @("num_predict", "n_predict", "max_tokens")) {
      $v = $null; try { $v = $meta.$k } catch {}
      if ($null -eq $v) { continue }
      $b = ConvertTo-BenchBudget $v
      if ($b -le 0) { return 0 }
      if ($named -le 0) { $named = $b }
    }
    if ($named -gt 0) { return $named }
  }
  return $Default
}
# 1.3.a (external audit, 2026-12-11): an Ollama reply that has an answer in .response AND reasoning in
# .thinking was stored as the answer alone - the reasoning, where a model loops, was dropped, and the
# loop detector of the pilot check could not see it. The row now keeps the last
# $script:BenchThinkingTailChars characters of .thinking in meta.thinking_tail (with
# meta.thinking_chars, the length of the whole field). The answer and what is graded do not change.
function Add-BenchThinkingTail($Meta, $Reply) {
  try {
    $t = [string]$Reply.thinking; $r = [string]$Reply.response
    if ([string]::IsNullOrWhiteSpace($t) -or [string]::IsNullOrWhiteSpace($r)) { return }
    $n = [int]$script:BenchThinkingTailChars
    $Meta["thinking_chars"] = $t.Length
    $Meta["thinking_tail"] = $(if ($t.Length -gt $n) { $t.Substring($t.Length - $n) } else { $t })
  } catch {}
}
# How many of the cells of THIS run the results file holds an answer for, counted the way the resume
# counts (Get-BenchResume .done: exact model name, the run's arm and tier, base rows only, one per cell or
# per sample index 1..$Samples) and only over the run's own test ids. The completion test of the runners
# (external audit 2.5.a / 2.5.b, 2026-12-11): until then four of them counted ROWS with eval_count > 0,
# so a reply the engine cut (an answer, stored as the cell's row) made a complete run "PARTIAL", and two
# rows of one cell could hide a missing one.
# Get-BenchCellCount returns @{ done; gone }: done is that number; gone lists the cells among them whose
# answer row - the first one, the row the resume and the readers take - is a reply a dying runner cut off
# (meta.reply_cut "runner_gone", Get-OllamaAfterCall / Get-BenchLcppAfterCall), as "<test id>" or
# "<test id> sample <s>". The review of these fixes (2026-12-11) found the first version counting such
# cells as complete, so a run in which the runner died under every cell said ALL DONE: eval_count > 0
# had kept them out (such a reply has no token count), and only the model's own cut replies
# (reply_cut repeat_guard / unknown) were meant to count. The base runners subtract .gone from .done and
# name the cells (Format-BenchRunnerGone). Measure-BenchDoneCells is .done, as in the first version.
function Get-BenchCellCount {
  param([string]$ResFile, [string]$Model, $TestIds, [string]$Sampling = "protocol", [bool]$Sampled = $false, [int]$Samples = 0, [string]$Tier = "")
  $r = Get-BenchResume -ResFile $ResFile -Sampling $Sampling -Sampled $Sampled -Tier $Tier -Model $Model
  $n = 0; $gone = New-Object System.Collections.ArrayList
  foreach ($id in @($TestIds)) {
    if ($Sampled) {
      for ($s = 1; $s -le $Samples; $s++) {
        $k = ("{0}|{1}|{2}" -f $Model, $id, $s)
        if ($r.done.ContainsKey($k)) { $n++; if ($r.gone.ContainsKey($k)) { $null = $gone.Add(("{0} sample {1}" -f $id, $s)) } }
      }
    } else {
      $k = ("{0}|{1}" -f $Model, $id)
      if ($r.done.ContainsKey($k)) { $n++; if ($r.gone.ContainsKey($k)) { $null = $gone.Add([string]$id) } }
    }
  }
  return @{ done = $n; gone = @($gone) }
}
function Measure-BenchDoneCells {
  param([string]$ResFile, [string]$Model, $TestIds, [string]$Sampling = "protocol", [bool]$Sampled = $false, [int]$Samples = 0, [string]$Tier = "")
  return (Get-BenchCellCount -ResFile $ResFile -Model $Model -TestIds $TestIds -Sampling $Sampling -Sampled $Sampled -Samples $Samples -Tier $Tier).done
}
# The line a base runner logs when cells of its run hold a reply a dying runner cut off (Get-BenchCellCount
# .gone). Such a row is no answer of the model, yet the resume takes it as the cell's row (ok_http true)
# and so do the readers (scoring.scored_rows: the first usable row), so no later run draws the cell
# again: it has to be moved out of the results file by hand. The runner does not count these cells as
# done, so a run made of nothing else ends in NO USABLE ROWS and says no ALL DONE.
function Format-BenchRunnerGone([string]$Suite, [string]$Model, $Cells, [int]$Expected, [string]$ResFile) {
  $list = @($Cells | Where-Object { $_ })
  $shown = ((@($list | Select-Object -First 12)) -join ", ") + $(if ($list.Count -gt 12) { ", ... (" + $list.Count + " in all)" } else { "" })
  return ("RUNNER GONE !! {0} {1} - {2} of the {3} cell(s) hold, as their row, a reply cut off by a runner that died in mid-generation (meta.reply_cut runner_gone): a stand failure, not the model's answer. They are not counted as done; but the resume and the readers take that row as the cell's row, so no later run draws them again - move these rows out of {4} and run the same command again: {5}" -f $Suite, $Model, $list.Count, $Expected, (Split-Path $ResFile -Leaf), $shown)
}
# The model name as the daemon-facing code compares it: lower case, a trailing ":latest" removed.
function Get-BenchModelKey([string]$Model) {
  return (([string]$Model).Trim().ToLowerInvariant() -replace ':latest$', '')
}
# EXACT COMPARISON (file version 10, external audit 2.2.a / 2.2.b / 2.2.c / 2.5.g / 2.5.h, 2026-12-11).
# Every Python reader compares model names, cell keys and the "ERROR:" marker exactly, letter case
# included; this pass did not (PowerShell -ne, -notlike and @{} ignore case). So: a row counts for
# -Model only under exactly that name, a name that differs from it only in letter case or by ":latest"
# is .alias (the run is refused: MODEL_SPELLING), the maps compare their keys exactly, and a response is
# a failed call only when it starts with "ERROR:" in exactly that case. A retry row (Test-BenchRetryRow)
# never marks a cell done: the readers score a cell on its base attempt. The layout test of a sampled
# run looks for the key "sample" with a number; the bare word, which a response can end in (the JSON
# line then holds \"sample"), no longer hides a row without a sample index.
# .gone (review of these fixes, 2026-12-11): the keys of .done whose FIRST answer row - the one the
# resume stops at and the readers score - carries meta.reply_cut "runner_gone" (Test-BenchRunnerGoneRow):
# a stand failure stored as the cell's row. Read by Get-BenchCellCount.
function New-BenchExactMap { return (New-Object System.Collections.Hashtable ([StringComparer]::Ordinal)) }
function Test-BenchRunnerGoneRow($Row) {
  try { return ([string]$Row.meta.reply_cut -ceq "runner_gone") } catch { return $false }
}
function Get-BenchResume {
  param([string]$ResFile, [string]$Sampling = "protocol", [bool]$Sampled = $false, [string]$Tier = "", [string]$Model = "", $TestIds = $null)
  $out = @{ done = (New-BenchExactMap); failed = (New-BenchExactMap); gone = (New-BenchExactMap); mix = ""; alias = ""; labels = [ordered]@{}; cards = [ordered]@{} }
  if (-not (Test-Path -LiteralPath $ResFile -PathType Leaf)) { return $out }
  $arm = Get-BenchArm $Sampling
  $bare = Get-BenchModelKey $Model
  $needle = ""
  if ($Model) { $leaf = @(($Model.Trim() -replace '(?i):latest$', '') -split '/')[-1]; if ($leaf -match '^[A-Za-z0-9._:\-]+$') { $needle = $leaf } }
  $n = 0
  foreach ($ln in (Get-Content -LiteralPath $ResFile -Encoding UTF8)) {
    $n++
    if (-not $ln.Trim()) { continue }
    # may this line be a row of the other layout? (the text test: see "Cost" above)
    $look = $false
    if (-not $out.mix) {
      if ($Sampled) { $look = ($ln -cnotmatch '"sample"\s*:\s*\d') }
      else { $look = ($ln.IndexOf('"sample"', [StringComparison]::Ordinal) -ge 0) }
    }
    $mine = ((-not $needle) -or ($ln.IndexOf($needle, [StringComparison]::OrdinalIgnoreCase) -ge 0))
    if (-not ($look -or $mine)) { continue }
    try {
      $o = $ln | ConvertFrom-Json
      if ($null -eq $o.test_id) { continue }
      if ($look -and (-not (Test-BenchRetryRow $o))) {
        $has = ($null -ne $o.sample)
        if ($has -ne $Sampled) { $out.mix = ("line {0}: model {1}, test {2}, {3}" -f $n, [string]$o.model, [string]$o.test_id, $(if ($has) { "sample " + [string]$o.sample } else { "no sample index" })) }
      }
      if ($Model -and ([string]$o.model -cne $Model)) {
        if ((-not $out.alias) -and ((Get-BenchModelKey ([string]$o.model)) -ceq $bare)) { $out.alias = ("line {0}: model {1}" -f $n, [string]$o.model) }
        continue
      }
      if ((Get-BenchRowArm $o) -ne $arm) { continue }
      # what this model's base rows of the arm say applied (a failed row says it too)
      if ($Model -and (-not (Test-BenchRetryRow $o))) {
        $lab = Get-BenchStoredLabel $o
        if (-not $out.labels.Contains($lab)) { $out.labels[$lab] = $n }
        if ($lab -eq $script:BenchLabelCard) {
          $sc = Get-BenchStoredCard $o
          if (-not $out.cards.Contains($sc.key)) { $out.cards[$sc.key] = @{ line = $n; url = $sc.url; date = $sc.date } }
        }
      }
      $usable = Test-BenchRowAnswer $o
      $key = ""
      if ($Sampled) {
        if ($null -eq $o.sample) { continue }
        if ($Tier -and ([string]$o.tier -cne $Tier)) { continue }
        $key = "$($o.model)|$($o.test_id)|$([int]$o.sample)"
      } else {
        $key = "$($o.model)|$($o.test_id)"
      }
      if (Test-BenchRetryRow $o) { continue }      # informational: never done, never a failed base row
      if ($usable) {
        if ((-not $out.done.ContainsKey($key)) -and (Test-BenchRunnerGoneRow $o)) { $out.gone[$key] = $true }
        $out.done[$key] = $true
      }
      else { $out.failed[$key] = 1 + [int]$out.failed[$key] }
    } catch {}
  }
  return $out
}
# How many failed-call rows the cell $Key (a key of .done) already has in the results file, as
# Get-BenchResume counted them when the run started. 0 for a cell that has none.
function Get-BenchErrorRows($Resume, [string]$Key) {
  try { if ($Resume -and $Resume.failed -and $Resume.failed.ContainsKey($Key)) { return [int]$Resume.failed[$Key] } } catch {}
  return 0
}
# The line a run writes into its log when its generation loop has ended: how many of the samples it
# generated replace a sample that had ended as a failed call. Written also when the number is 0, so
# that "no such line" can only mean "an older runner". $Names: the cells, for the log (at most 12 are
# listed); $Note: what the rows say about it, in the caller's words.
function Format-BenchRedraw([int]$Generated, $Names, [string]$Note = "") {
  $list = @($Names | Where-Object { $_ })
  $shown = ""
  if ($list.Count) { $shown = ": " + ((@($list | Select-Object -First 12)) -join ", ") + $(if ($list.Count -gt 12) { ", ... (" + $list.Count + " in all)" } else { "" }) }
  return ("redrawn after an error row: {0} of the {1} generation(s) of this run replace a sample whose earlier row was a failed call (an ERROR row){2}. A failed call is not an answer, so every later run of the same command draws that sample again - a top-up to more samples too - and the sample is then scored on the new row; a sample that ended as a wrong answer is never drawn again{3}" -f $list.Count, $Generated, $shown, $(if ($Note) { ". " + $Note } else { "" }))
}
# The resume map alone, over every model of the file (the call the runners made until 2026-12-06).
function Get-BenchDone {
  param([string]$ResFile, [string]$Sampling = "protocol", [bool]$Sampled = $false, [string]$Tier = "")
  return (Get-BenchResume -ResFile $ResFile -Sampling $Sampling -Sampled $Sampled -Tier $Tier).done
}
# The text of the layout refusal, the same in every runner. $Mix is Get-BenchResume's .mix.
function Format-BenchSampleMix([string]$ResFile, [string]$Mix, [bool]$Sampled) {
  $have = $(if ($Sampled) { "a row without a sample index" } else { "a sampled row" })
  $want = $(if ($Sampled) { "sampled rows (sample = 1..k)" } else { "one row per cell without a sample index" })
  return ("MIXED_SAMPLES {0} already holds {1} ({2}), and this run would add {3}. One results file is either one generation per cell or sampled throughout, whatever the model: scoring.py refuses a cell that holds both kinds, master_table.py a corpus file that holds a sample index, study_table.py a study file that holds a row without one. Give this run a results file of its own, or move those rows out first" -f (Split-Path $ResFile -Leaf), $have, $Mix, $want)
}
# Why a run must not start on this results file: "" or the text every runner logs (MIXED_SAMPLES ... /
# MODEL_SPELLING ...). $Resume is what Get-BenchResume returned for the run.
function Get-BenchResumeRefusal([string]$ResFile, $Resume, [bool]$Sampled, [string]$Model = "") {
  if ($Resume.mix) { return (Format-BenchSampleMix $ResFile $Resume.mix $Sampled) }
  if ($Resume.alias) {
    $stored = ($Resume.alias -replace '^line \d+: model ', '')
    return ("MODEL_SPELLING {0} already holds rows of '{1}' ({2}); that name and -Model '{3}' differ only in letter case or by a trailing ':latest', which Ollama reads as the same model, while the rows and the tables keep the two names apart - this run would start a second 'model' for the same weights. Run it with -Model {1}, or move those rows out first" -f (Split-Path $ResFile -Leaf), $stored, $Resume.alias, $Model)
  }
  return ""
}

# --- sampling arms and row labels -------------------------------------------------------------------
# An ARM is what a runner sends. It is a property of a run and of its results file:
#   protocol  temperature 0.2 is sent (llama.cpp: also top_p 0.9 / top_k 40) - how the corpus was generated
#   unpinned  the runner pins nothing of its own: NO sampler field is sent - with one exception since
#             2026-12-07, a model that has a vendor card and whose package declares no sampler parameter:
#             then the card's values are sent (label vendor_card, below). Until 2026-12-06 this arm was
#             called "vendor"; that word is still accepted on every command line, and a stored row that
#             says it is read as a row of this arm.
# A LABEL is what a row says applied (its "sampling" field and meta.sampling). For the unpinned arm it
# depends on the model package, so it is decided per model, not per run:
#   vendor_declared  the package declares a sampler parameter: one of temperature, top_p, top_k, min_p,
#                    repeat_penalty, presence_penalty, frequency_penalty that is in force (for these the
#                    row records the value and its source), or any other sampler parameter (Ollama:
#                    typical_p, tfs_z, repeat_last_n, mirostat, mirostat_tau, mirostat_eta; llama.cpp:
#                    any further general.sampling.* key of the GGUF) - those are not read back, the
#                    row names them in meta.sampler_note
#   engine_default   none of that, so the engine's own defaults ran: the package declares no sampler
#                    parameter, or the engine does not apply what it declares (a declared value of the
#                    first group that is not in force does not count; and when a llama.cpp server
#                    applies none of the logged values a GGUF declares, that file's further keys do
#                    not count either)
#   vendor_card      the package declares no sampler parameter that is in force (the row would have been
#                    engine_default), and bench\vendor_cards.json has an entry for the model - values
#                    its author published in the author's own repository, entered under the strict
#                    rule stated under "vendor cards" below: those values were SENT. Each of them has
#                    the source "card" in the row, also when the entry was read in
#                    generation_config.json, and meta.sampler_card_url / _date name the address and
#                    the day the entry was read
# All three are rows of the one unpinned arm and share its results file.
# A row of the protocol arm is labelled "protocol". Why the split (second external review, finding 6):
# the 2026-12-05 study called the unpinned arm of a package that declares nothing "its own settings";
# what ran was Ollama's defaults, and Ollama's and llama.cpp's defaults differ.
$script:BenchArmUnpinned   = "unpinned"
$script:BenchLabelDeclared = "vendor_declared"
$script:BenchLabelEngine   = "engine_default"
$script:BenchLabelCard     = "vendor_card"
# what a dry run prints where a run writes the label: it calls no server, so it cannot know
$script:BenchLabelDryRun   = "unpinned: vendor_declared or engine_default - decided from the model package at run time"
# ... for a model that has an entry in vendor_cards.json (engine_default cannot be the outcome then)
$script:BenchLabelDryRunCard = "unpinned: vendor_declared or vendor_card - decided from the model package at run time"
function Get-BenchArm([string]$Label) {
  $l = ([string]$Label).Trim().ToLowerInvariant()
  if ((-not $l) -or ($l -eq "protocol")) { return "protocol" }
  if ((@("unpinned", "vendor", "vendor_declared", "engine_default", "vendor_card") -contains $l) -or $l.StartsWith("unpinned:")) { return $script:BenchArmUnpinned }
  return $l
}
# The arm of a stored row: its "sampling" field, else meta.sampling (where the agentic harness writes
# it), else protocol - a row that says nothing was generated at temperature 0.2.
function Get-BenchRowArm($Row) {
  $v = ""
  try { if ($Row.sampling) { $v = [string]$Row.sampling } elseif ($Row.meta -and $Row.meta.sampling) { $v = [string]$Row.meta.sampling } } catch { $v = "" }
  return (Get-BenchArm $v)
}
# The LABEL of a stored row, in lower case: its "sampling" field; else meta.sampling_label (an agentic
# row: the wrapper hands the label over under that key always, while meta.sampling is the label only
# with a harness that reads it as its no-sampler arm and the harness's own word "vendor" otherwise);
# else meta.sampling; else "protocol".
function Get-BenchStoredLabel($Row) {
  $v = ""
  try {
    if ($Row.sampling) { $v = [string]$Row.sampling }
    elseif ($Row.meta -and $Row.meta.sampling_label) { $v = [string]$Row.meta.sampling_label }
    elseif ($Row.meta -and $Row.meta.sampling) { $v = [string]$Row.meta.sampling }
  } catch { $v = "" }
  $v = $v.Trim().ToLowerInvariant()
  if (-not $v) { return "protocol" }
  return $v
}

# --- vendor cards (third external review, question 6a) ------------------------------------------------
# bench\vendor_cards.json:
#   { "cards": [ { "models": ["<name>", ...],
#                  "sampler": { "temperature": 0.7, "top_p": 0.8, "top_k": 20 },
#                  "url":  "<address the values were read at: the model card of the author's own
#                           repository or, where the rule below admits it, its generation_config.json>",
#                  "date": "<the day it was read, YYYY-MM-DD>",
#                  "note": "<free text, optional>" } ] }
# Why it exists. Where a model package declares no sampler parameter the unpinned arm ran on the ENGINE's
# defaults (label engine_default). When the model's author did publish official values in the author's
# own repository and only the person who packed the GGUF / the Ollama model left them out, that costs
# the model for somebody else's omission. An entry here puts the published values on record with their
# source, and the run sends them. Nothing is invented: a model without an entry keeps the engine's
# defaults and says so.
# WHAT MAY BE ENTERED is one strict rule, agreed with the external auditor on 2026-12-09 (the head comment
# of vendor_cards.json and METHODOLOGY.md 2.13 state it in full; until that day the comments of this file
# said "published on the model card" and no more):
#   (a) sampling values the author states as a recommendation in the README - the model card - of the
#       author's OWN repository are entered;
#   (b) generation_config.json of that repository is used ONLY when the README does not mention sampling
#       parameters at all;
#   (c) when the README mentions sampling only as ranges, or as the conditions of the author's own
#       evaluations, nothing is entered - not from the README and not from generation_config.json.
# Whichever of the two places an entry was read in, its values have the source "card" in the row.
# The rule, the same in every runner of the set:
#   * only the unpinned arm looks at the file; the protocol arm sends what it always sent;
#   * the card is used exactly when the row would otherwise be labelled engine_default - the package
#     declares no sampler parameter that is in force. A package that declares one is the vendor speaking
#     through the package: the card is not used, the row stays vendor_declared and its meta.sampler_note
#     says that an entry exists;
#   * when it is used the request carries the card's values, the row is labelled vendor_card, each of
#     those values has the source "card", and meta.sampler_card_url / meta.sampler_card_date name the card.
#     A value the card does not give keeps the source it would have had (engine-documented / engine);
#   * names are compared whole and case-insensitively, a trailing ":latest" ignored - never as substrings.
#     -Model of a llama.cpp run is the label the rows carry, so that is the name an entry must use.
# sampler: any of temperature, top_p, top_k, min_p, repeat_penalty, presence_penalty, frequency_penalty,
# as numbers. A file that cannot be read, an entry without url or date, an unknown name, a value that is
# not a number or lies outside what the parameter can be, and a model named in two entries all make the
# file unusable as a whole: an unpinned run then refuses to start (BAD_VENDOR_CARDS) rather than run a
# model on values nobody meant - or on none, when somebody did mean some.
# The file ships with one EXAMPLE entry whose model name (example.invalid/...) no real model can have.
# An entry decides the label of the rows a run writes, and the rows a model already has in a results
# file keep the label they were generated under: a run that would put another label, or other card
# values, next to them is refused (MIXED_LABELS - "one sampler setting per model in a results file").
$script:BenchCardRanges = @{ temperature = @(0.0, 5.0); top_p = @(0.0, 1.0); top_k = @(0.0, 100000.0); min_p = @(0.0, 1.0)
                             repeat_penalty = @(0.0, 10.0); presence_penalty = @(-2.0, 2.0); frequency_penalty = @(-2.0, 2.0) }
# Fields a request can carry a card value in. Ollama's own API (/api/generate, "options") and
# llama-server take all seven: they are the names of Ollama's PARAMETER lines and of llama-server's
# default_generation_settings, which this file already reads. Ollama's OpenAI-compatible endpoint
# (/v1/chat/completions - what the agentic harness talks to) is another matter: the source reading
# recorded under "Ollama's built-in sampler defaults" shows that it has temperature and top_p; that it
# applies any other sampler field of a request has not been established here. A value that may be
# dropped silently must not be named as in force, so on that endpoint only those two are sent and the
# row says what was left out (meta.sampler_note).
$script:BenchCardFieldsOllamaOpenAi = @("temperature", "top_p")
$script:BenchCardOllamaOpenAiWhy    = "it is not established that Ollama's OpenAI-compatible endpoint (/v1/chat/completions) applies a sampler field other than temperature and top_p"
# Why a card value cannot be used: "" or the reason.
function Test-BenchCardValue([string]$Name, $Value) {
  # a number as a JSON reader hands it over - not text, not true / false, not a date ("\/Date(0)\/" is one)
  if (-not (($Value -is [int]) -or ($Value -is [long]) -or ($Value -is [double]) -or ($Value -is [decimal]) -or ($Value -is [single]))) { return "is not a number" }
  $d = [double]$Value; $r = $script:BenchCardRanges[$Name]
  if (($d -lt $r[0]) -or ($d -gt $r[1])) { return ("is outside {0} .. {1}" -f (Format-BenchNumber $r[0]), (Format-BenchNumber $r[1])) }
  if (($Name -eq "top_p") -and ($d -le 0)) { return "must be above 0" }
  if (($Name -eq "repeat_penalty") -and ($d -le 0)) { return "must be above 0" }
  if (($Name -eq "top_k") -and ($d -ne [math]::Floor($d))) { return "must be a whole number" }
  return ""
}
# The entry of bench\vendor_cards.json for a model: $null (no file, or no entry for it), or
# @{ name; sampler = ordered name -> number; url; date; note }, or @{ error = $true; why } when the file
# is there and cannot be used (the whole file is checked, not only the entry asked for).
function Get-BenchVendorCard([string]$Model, [string]$BenchDir = "") {
  if (-not $BenchDir) { $BenchDir = Join-Path $HOME "bench" }
  $p = Join-Path $BenchDir "vendor_cards.json"
  if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { return $null }
  $doc = $null
  try { $doc = Get-Content -LiteralPath $p -Raw -Encoding UTF8 | ConvertFrom-Json } catch { $doc = $null }
  if (($null -eq $doc) -or ($null -eq $doc.PSObject.Properties["cards"])) { return [ordered]@{ error = $true; why = "vendor_cards.json cannot be read as JSON with a 'cards' list" } }
  $want = Get-BenchModelKey $Model
  $seen = @{}; $hit = $null; $i = 0
  foreach ($c in @($doc.cards)) {
    $i++
    if ($null -eq $c) { continue }
    $names = @()
    if ($c.model) { $names += [string]$c.model }
    foreach ($n in @($c.models)) { if ($n) { $names += [string]$n } }
    if ($names.Count -eq 0) { return [ordered]@{ error = $true; why = "vendor_cards.json, entry ${i}: no model is named ('models')" } }
    $where = "vendor_cards.json, entry $i ($($names[0]))"
    $url = ([string]$c.url).Trim()
    if ($url -notmatch '^https?://\S+$') { return [ordered]@{ error = $true; why = "${where}: 'url' must be the http(s) address of the model card the values were read from" } }
    $date = $(if ($c.date -is [datetime]) { $c.date.ToString("yyyy-MM-dd") } else { ([string]$c.date).Trim() })
    $day = [datetime]::MinValue
    if (($date -notmatch '^\d{4}-\d{2}-\d{2}$') -or (-not [datetime]::TryParseExact($date, "yyyy-MM-dd", [System.Globalization.CultureInfo]::InvariantCulture, [System.Globalization.DateTimeStyles]::None, [ref]$day))) { return [ordered]@{ error = $true; why = "${where}: 'date' must be the day the card was read, as YYYY-MM-DD" } }
    $given = @{}
    if ($null -ne $c.sampler) {
      foreach ($pr in @($c.sampler.PSObject.Properties)) {
        $k = ([string]$pr.Name).Trim().ToLowerInvariant()
        if ($script:BenchSamplerDeclKeys -notcontains $k) { return [ordered]@{ error = $true; why = "${where}: '$($pr.Name)' is not a sampler value this benchmark sends (known: $($script:BenchSamplerDeclKeys -join ', '))" } }
        $bad = Test-BenchCardValue $k $pr.Value
        if ($bad) { return [ordered]@{ error = $true; why = "${where}: $k '$($pr.Value)' $bad" } }
        # top_k is a whole number (Test-BenchCardValue): handed over as one, so that "top_k": 20.0 goes
        # out as 20 - in the request, in meta and on llama-server's command line (external audit 2.5.l)
        $given[$k] = $(if ($k -eq "top_k") { [long][double]$pr.Value } else { $pr.Value })
      }
    }
    if ($given.Count -eq 0) { return [ordered]@{ error = $true; why = "${where}: 'sampler' gives no value" } }
    $vals = [ordered]@{}
    foreach ($k in $script:BenchSamplerDeclKeys) { if ($given.ContainsKey($k)) { $vals[$k] = $given[$k] } }
    foreach ($n in $names) {
      $key = Get-BenchModelKey $n
      if ($seen.ContainsKey($key)) { return [ordered]@{ error = $true; why = "vendor_cards.json: the model '$n' is named in two entries ($($seen[$key]) and $i)" } }
      $seen[$key] = $i
      if ($key -eq $want) { $hit = [ordered]@{ name = $n; sampler = $vals; url = $url; date = $date; note = (([string]$c.note) -replace '\s+', ' ').Trim() } }
    }
  }
  return $hit
}
# "temperature 0.7, top_p 0.8, top_k 20" - the values of a card (or of any ordered name -> number map).
function Format-BenchCardValues($Map) {
  return ((@($Map.Keys) | ForEach-Object { "{0} {1}" -f $_, (Format-BenchNumber $Map[$_]) }) -join ", ")
}
# Which of a card's values a request to this engine / endpoint carries: @{ send; skip; why }, two ordered
# name -> number maps and the reason for what is in skip (see $script:BenchCardFieldsOllamaOpenAi).
function Split-BenchVendorCard($Card, [string]$Engine = "ollama", [string]$Endpoint = "native") {
  $out = @{ send = [ordered]@{}; skip = [ordered]@{}; why = "" }
  $limited = (($Engine -eq "ollama") -and ($Endpoint -eq "openai"))
  foreach ($k in @($Card["sampler"].Keys)) {
    if ($limited -and ($script:BenchCardFieldsOllamaOpenAi -notcontains $k)) { $out.skip[$k] = $Card["sampler"][$k] } else { $out.send[$k] = $Card["sampler"][$k] }
  }
  if ($out.skip.Count) { $out.why = $script:BenchCardOllamaOpenAiWhy }
  return $out
}
# Is the card to be used for this run? Asked once, when the model is there and the engine can be read,
# with the meta of a request built WITHOUT the card (the one the runners build for the sampler check):
# its label is what the row would say. -> @{ use; log }; the runner writes .log into its log - after
# Get-BenchLabelCheck has let the run go on with the label this decision gives it, not before: a run
# that is refused there sends nothing, and its log must not say that values "are SENT".
function Resolve-BenchVendorCard($Card, $Meta, [string]$Engine = "ollama", [string]$Endpoint = "native") {
  $out = @{ use = $false; log = "" }
  if (-not $Card) { return $out }
  $src = ("{0}, read {1}" -f $Card["url"], $Card["date"])
  $label = [string]$Meta["sampling"]
  if ($label -eq $script:BenchLabelEngine) {
    $cs = Split-BenchVendorCard $Card $Engine $Endpoint
    if ($cs.send.Count -eq 0) {
      $out.log = ("vendor card: vendor_cards.json has an entry for this model ({0}), but none of its values can be sent here ({1}; {2}) - NOT used, the rows stay engine_default" -f $src, (Format-BenchCardValues $cs.skip), $cs.why)
      return $out
    }
    $out.use = $true
    $out.log = ("vendor card: the model package declares no sampler parameter that is in force, so the values its author published are SENT with every request and the rows are labelled {0}: {1} [source: card - {2}]{3}" -f $script:BenchLabelCard, (Format-BenchCardValues $cs.send), $src, $(if ($cs.skip.Count) { "; NOT sent: " + (Format-BenchCardValues $cs.skip) + " - " + $cs.why } else { "" }))
  } elseif ($label -eq $script:BenchLabelDeclared) {
    $decl = @($script:BenchSamplerDeclKeys | Where-Object { [string]$Meta["sampler_" + $_ + "_source"] -eq "package" } | ForEach-Object { "{0} {1}" -f $_, (Format-BenchNumber $Meta["sampler_" + $_]) })
    $out.log = ("vendor card: vendor_cards.json has an entry for this model ({0}), but the model package declares sampler parameters of its own ({1}) - the card is NOT used, the rows are labelled {2}" -f $src, $(if ($decl.Count) { $decl -join ", " } else { "see meta.sampler_note" }), $script:BenchLabelDeclared)
  } else {
    $out.log = ("vendor card: vendor_cards.json has an entry for this model ({0}); whether it applies could not be decided, because the row cannot be labelled" -f $src)
  }
  return $out
}
# What Repro-Meta / New-BenchLcppMeta need to know about a card: -Card is the card IN USE (its values
# are in the request), -CardEntry an entry that exists for the model whether used or not. -> @{ sent;
# send; skip; why; unused; entry }: sent = the request's own values WITHOUT those that come from the
# card, so that the record gives each value one source.
function Get-BenchCardUse($Card, $CardEntry, [string]$Engine, [string]$Endpoint, [hashtable]$Sent, [bool]$Offline = $false) {
  $out = @{ sent = $Sent; send = $null; skip = $null; why = ""; unused = ""; entry = [bool]($Card -or $CardEntry) }
  if ($Card) {
    $cs = Split-BenchVendorCard $Card $Engine $Endpoint
    $out.send = $cs.send; $out.skip = $cs.skip; $out.why = $cs.why
    foreach ($k in @($cs.send.Keys)) { if ($Sent.ContainsKey($k)) { $Sent.Remove($k) } }
  } elseif ($CardEntry -and (-not $Offline)) { $out.unused = [string]$CardEntry["url"] }
  return $out
}
function Add-BenchCardMeta($Meta, $Card, $Info) {
  if ($Card -and $Info -and $Info.card) { $Meta["sampler_card_url"] = [string]$Card["url"]; $Meta["sampler_card_date"] = [string]$Card["date"] }
}
# --- one sampler setting per model in a results file (file version 8) --------------------------------
# The three labels of the unpinned arm share a results file, and that is right BETWEEN models: one
# model's package declares a temperature, another's declares nothing. WITHIN one model it is not: the
# samples of a cell are pooled into one pass fraction, so every row a model has in a file must have been
# generated under one sampler setting. The label is decided per run - from the model package and from
# vendor_cards.json - so two runs of one model can disagree: an entry is added after the first run
# showed engine_default (the planned way to use the file), an entry is removed or edited, a package is
# pulled again with other PARAMETER lines. The rule:
#   * every base row the model has in the file (on the run's arm) must carry the label the run writes;
#   * its vendor_card rows must have been generated with the values the run sends. The address of the
#     card and the day it was read may differ: they are where the values come from, not what was sent;
#   * one exception. A row written before 2026-12-06 says "vendor" - the arm's old name - where a row
#     now says vendor_declared or engine_default. It was generated without sampler fields, as rows of
#     those two labels are, and which of the two it would be is not on record; a run under either of
#     them goes on next to it and says so (.note). A vendor_card run does not: it sends values.
# Otherwise the run is refused: MIXED_LABELS, with the line of the first row that disagrees. The rows
# are never rewritten or skipped by a runner; what to do with them is the operator's decision
# (DEPLOY.md, section 7).
# The check is made twice (Get-BenchLabelCheck):
#   -Label ""  before the stand is touched, when the label is not known yet. What follows from
#              vendor_cards.json alone is decided here: with an entry (one that has a value a request
#              can carry on this engine) the run writes vendor_card or vendor_declared, never
#              engine_default; without one it never writes vendor_card. So: an entry and stored
#              engine_default rows; an entry and stored vendor_card rows with other values; no entry
#              and stored vendor_card rows.
#   -Label <l> when the label is final - the package / the server has been read and the card decided -
#              and before the first request.
# What two sets of card values are compared by: "temperature 0.6, top_p 0.95", in the fixed order of
# the names and with every number in one spelling (0.60, "0.6" and 0.6 are one value - the agentic
# harness stores what it is handed as text).
function Get-BenchCardKey($Map) {
  $out = @()
  if ($null -eq $Map) { return "" }
  foreach ($k in $script:BenchSamplerDeclKeys) {
    if (-not $Map.Contains($k)) { continue }
    $v = ConvertTo-BenchNumber $Map[$k]
    $out += ("{0} {1}" -f $k, $(if ($null -eq $v) { ([string]$Map[$k]).Trim() } else { ([double]$v).ToString("R", [System.Globalization.CultureInfo]::InvariantCulture) }))
  }
  return ($out -join ", ")
}
# The card values a stored row was generated with: its meta.sampler_<name> whose source is "card".
# -> @{ key; url; date } (key as Get-BenchCardKey writes it; "" for a row that names none).
function Get-BenchStoredCard($Row) {
  $vals = [ordered]@{}; $url = ""; $date = ""
  try {
    $m = $Row.meta
    if ($m) {
      foreach ($k in $script:BenchSamplerDeclKeys) { if ([string]$m.("sampler_" + $k + "_source") -eq "card") { $vals[$k] = $m.("sampler_" + $k) } }
      $url = ([string]$m.sampler_card_url).Trim(); $date = ([string]$m.sampler_card_date).Trim()
    }
  } catch {}
  return @{ key = (Get-BenchCardKey $vals); url = $url; date = $date }
}
# May this run add rows to the rows -Model already has in the file? -> @{ refuse; note }: refuse = ""
# or the text every runner logs (MIXED_LABELS ...); note = "" or one line for the log of a run that
# goes on. $Resume = Get-BenchResume's answer for the run; -Card = the model's entry in
# vendor_cards.json, if any (used or not); -Label = "" before the stand is touched, the final label
# afterwards (see above). A run of the protocol arm has one label and is never refused here.
function Get-BenchLabelCheck {
  param([string]$ResFile, $Resume, [string]$Model, $Card = $null, [string]$Label = "", [string]$Engine = "ollama", [string]$Endpoint = "native")
  $out = @{ refuse = ""; note = "" }
  if ((-not $Resume) -or ($null -eq $Resume.labels) -or ($Resume.labels.Count -eq 0)) { return $out }
  $leaf = Split-Path $ResFile -Leaf
  $old = @("vendor", $script:BenchArmUnpinned)          # what a row said before the labels existed
  $want = ([string]$Label).Trim().ToLowerInvariant()   # the label the run writes; "" = not known yet
  # what a request can carry of the entry here; no entry, or one with nothing to send, is "no card"
  $mine = ""; $src = ""
  if ($Card -and (-not $Card["error"])) {
    $cs = Split-BenchVendorCard $Card $Engine $Endpoint
    if ($cs.send.Count) { $mine = Get-BenchCardKey $cs.send; $src = ("{0}, read {1}" -f $Card["url"], $Card["date"]) }
  }
  $cardRow = { param($k) $c = $Resume.cards[$k]; ("line {0}: {1} [{2}, read {3}]" -f $c.line, $(if ($k) { $k } else { "no value with the source 'card'" }), $(if ($c.url) { $c.url } else { "no address" }), $(if ($c.date) { $c.date } else { "no day" })) }
  $have = ""; $would = ""
  if (-not $want) {
    if ($mine) {
      if ($Resume.labels.Contains($script:BenchLabelEngine)) {
        $have = ("rows of {0} labelled {1} (line {2})" -f $Model, $script:BenchLabelEngine, $Resume.labels[$script:BenchLabelEngine])
        $would = ("rows labelled {0} or {1}, never {2}: vendor_cards.json has an entry for this model ({3} [{4}])" -f $script:BenchLabelCard, $script:BenchLabelDeclared, $script:BenchLabelEngine, $mine, $src)
      } else {
        foreach ($k in @($Resume.cards.Keys)) {
          if ($k -ne $mine) {
            $have = ("{0} rows of {1} that were generated with other values of a card ({2})" -f $script:BenchLabelCard, $Model, (& $cardRow $k))
            $would = ("{0} rows with {1} [{2}], or rows labelled {3}" -f $script:BenchLabelCard, $mine, $src, $script:BenchLabelDeclared)
            break
          }
        }
      }
    } elseif ($Resume.labels.Contains($script:BenchLabelCard)) {
      $k = @($Resume.cards.Keys)[0]
      $have = ("rows of {0} labelled {1} ({2})" -f $Model, $script:BenchLabelCard, (& $cardRow $k))
      $would = ("rows labelled {0} or {1}, never {2}: vendor_cards.json has no entry for this model{3}" -f $script:BenchLabelDeclared, $script:BenchLabelEngine, $script:BenchLabelCard, $(if ($Card -and (-not $Card["error"])) { " with a value that can be sent here" } else { "" }))
    }
  } else {
    $would = ("rows labelled {0}" -f $want)
    if ($want -eq $script:BenchLabelCard) { $would += (" with {0} [{1}]" -f $mine, $src) }
    $noSampler = (@($script:BenchLabelDeclared, $script:BenchLabelEngine) -contains $want)
    foreach ($s in @($Resume.labels.Keys)) {
      if ($s -eq $want) { continue }
      if ($noSampler -and ($old -contains $s)) {
        $out.note = ("NOTE: {0} holds rows of {1} that say '{2}' (line {3}) - the name of this arm until 2026-12-06, written without sampler fields like the rows of this run ({4}); which of vendor_declared / engine_default they would be is not on record. The run goes on next to them" -f $leaf, $Model, $s, $Resume.labels[$s], $want)
        continue
      }
      $have = ("rows of {0} labelled {1} ({2})" -f $Model, $s, $(if ($s -eq $script:BenchLabelCard) { & $cardRow (@($Resume.cards.Keys)[0]) } else { "line " + $Resume.labels[$s] }))
      break
    }
    if ((-not $have) -and ($want -eq $script:BenchLabelCard)) {
      foreach ($k in @($Resume.cards.Keys)) {
        if ($k -ne $mine) { $have = ("{0} rows of {1} that were generated with other values of a card ({2})" -f $script:BenchLabelCard, $Model, (& $cardRow $k)); break }
      }
    }
  }
  if ($have) {
    $out.note = ""
    $out.refuse = ("MIXED_LABELS {0} already holds {1}; this run would write {2}. The samples of a cell are pooled into one pass fraction, so every row a model has in one results file must have been generated under one sampler setting. Move the rows of {3} out of {0} into a file of their own and run again (DEPLOY.md, section 7, 'An entry is added, changed or removed')" -f $leaf, $have, $would, $Model)
  }
  return $out
}

# What a dry run says about a card entry: it calls no server, so it cannot know whether the card applies.
function Format-BenchCardDryRun($Card, [string]$Engine = "ollama", [string]$Endpoint = "native") {
  $cs = Split-BenchVendorCard $Card $Engine $Endpoint
  return ("vendor card: vendor_cards.json has an entry for this model ({0}, read {1}): {2}. If the model package declares no sampler parameter that is in force - decided when a run starts - {3} sent with every request and the rows are labelled {4}; if it declares one, the card is not used ({5}). The request printed below is the one WITHOUT the card{6}" -f $Card["url"], $Card["date"], (Format-BenchCardValues $Card["sampler"]), $(if ($cs.send.Count) { (Format-BenchCardValues $cs.send) + " would be" } else { "none of these could be" }), $script:BenchLabelCard, $script:BenchLabelDeclared, $(if ($cs.skip.Count) { "; not sent in any case: " + (Format-BenchCardValues $cs.skip) + " - " + $cs.why } else { "" }))
}

# --- sampler settings that applied ------------------------------------------------------------------
# Every row says, for temperature, top_p, top_k, min_p and repeat_penalty, the value that was in force
# and where that value comes from:
#   meta.sampler_<name>          the value (null when it could not be determined)
#   meta.sampler_<name>_source   "sent"              the runner sent it in the request
#                                "card"              the runner sent it, and the value is the one of the
#                                                    model's entry in bench\vendor_cards.json: what its
#                                                    author recommends in the README (the model card) of
#                                                    the author's own repository or, only when that
#                                                    README does not mention sampling parameters at all,
#                                                    states in its generation_config.json
#                                                    (meta.sampler_card_url and meta.sampler_card_date
#                                                    name the address and the day the entry was read)
#                                "package"           the model package declares it (Ollama: a PARAMETER
#                                                    line, read from /api/show; llama.cpp: a
#                                                    general.sampling.* key of the GGUF, and the server
#                                                    reports that very value)
#                                "engine"            read from the engine: llama.cpp /props
#                                "engine-documented" Ollama's built-in default. Ollama has no endpoint
#                                                    that reports it, so it is NOT read back: it is the
#                                                    documented default for the Ollama version the row
#                                                    logs, from the table below (meta.sampler_doc names it)
#                                "unknown"           none of the above could be established
# presence_penalty / frequency_penalty get the same two keys only when they are sent or declared.
# meta.sampler_note says what else a reader must know (a GGUF that could not be read, a declared value
# the engine did not apply, an Ollama newer than the table, a sampler parameter the package declares
# outside the five, a seed the package fixes).
$script:BenchSamplerKeys     = @("temperature", "top_p", "top_k", "min_p", "repeat_penalty")
$script:BenchSamplerDeclKeys = $script:BenchSamplerKeys + @("presence_penalty", "frequency_penalty")
# Sampler parameters an Ollama package can declare besides those seven. No value is logged for them and
# nothing is read back; a package that declares one is labelled vendor_declared all the same, and the row
# names what it declares (meta.sampler_note). The seven and these six are the thirteen names
# study_table.py calls sampler parameters (SAMPLER_PARAMS), so the two tools label a package alike.
# (Until file version 6 a package that declared only one of these six - "mirostat 2", say - was labelled
# engine_default with five "engine-documented" values and no note.)
$script:BenchSamplerOtherKeys = @("typical_p", "tfs_z", "repeat_last_n", "mirostat", "mirostat_tau", "mirostat_eta")
# Is this PARAMETER name of a model package a sampler parameter?
function Test-BenchSamplerName([string]$Name) {
  $n = ([string]$Name).Trim().ToLowerInvariant()
  return (($script:BenchSamplerDeclKeys -contains $n) -or ($script:BenchSamplerOtherKeys -contains $n))
}

# Ollama's built-in sampler defaults - DOCUMENTED values, not measurements. Sources, read 2026-12-06:
#   github.com/ollama/ollama  docs/modelfile.mdx, table "Valid Parameters and Values":
#       temperature 0.8, top_k 40, top_p 0.9, min_p 0.0, repeat_penalty 1.0 ("disabled")
#   github.com/ollama/ollama  api/types.go, DefaultOptions(): the same numbers in code, and
#       PresencePenalty 0.0, FrequencyPenalty 0.0 (min_p is not set there: 0).
#   Both were read at tag v0.40.21 (the newest Ollama in the corpus) and at main; api/types.go also at
#   tag v0.30.10 (the oldest Ollama in the corpus): temperature 0.8, top_k 40, top_p 0.9, as today, and
#   RepeatPenalty 1.1.
#   repeat_penalty: 1.1 up to 0.32.9, 1.0 from 0.32.10. Commit 6a261db (2026-08-11) "api: stop applying
#       repeat_penalty 1.1 to models that don't set one" changed api/types.go and docs/modelfile.mdx
#       together; GitHub's compare shows it in tag v0.32.10 and not in v0.32.9.
#   The OpenAI-compatible endpoint (/v1/chat/completions - what the agentic harness talks to): up to
#       0.40.13 it filled in temperature 1.0 and top_p 1.0 for a request that left them out, and those
#       REPLACED what the package declares; commit c1db5f9 (2026-10-31) "openai: don't override model
#       sampler defaults" removed that - by GitHub's compare it is in tag v0.40.14 and not in v0.40.13
#       (openai/openai.go read at v0.40.13, where it fills in 1.0, and at main, where it does not).
# A release after the last one checked may change a default: the row then says so (meta.sampler_note).
$script:BenchOllamaDocSource            = "ollama docs/modelfile.mdx 'Valid Parameters and Values' + api/types.go DefaultOptions(), read 2026-12-06"
$script:BenchOllamaRepeatPenaltyOffFrom = New-Object System.Version(0, 32, 10)
$script:BenchOllamaOpenAiHonoursFrom    = New-Object System.Version(0, 40, 14)
$script:BenchOllamaDocCheckedUpTo       = New-Object System.Version(0, 40, 21)
function ConvertTo-BenchVersion([string]$Text) {
  $m = [regex]::Match([string]$Text, '^\s*v?(\d+)\.(\d+)\.(\d+)')
  if (-not $m.Success) { return $null }
  return (New-Object System.Version([int]$m.Groups[1].Value, [int]$m.Groups[2].Value, [int]$m.Groups[3].Value))
}
# -> @{ ok; values; forced; doc; note }. values = the default per parameter for that Ollama version;
# forced = what the endpoint puts in place of an omitted field whatever the package declares (the old
# OpenAI layer). ok = $false when the version cannot be read: then nothing is looked up.
function Get-BenchOllamaDocDefaults([string]$Version, [string]$Endpoint = "native") {
  $out = @{ ok = $false; values = @{}; forced = @{}; doc = $script:BenchOllamaDocSource; note = "" }
  $v = ConvertTo-BenchVersion $Version
  if ($null -eq $v) { $out.note = "the Ollama version ('$Version') cannot be read, so its documented defaults were not looked up"; return $out }
  $out.ok = $true
  $out.values = @{ temperature = 0.8; top_p = 0.9; top_k = 40; min_p = 0.0; presence_penalty = 0.0; frequency_penalty = 0.0 }
  $out.values["repeat_penalty"] = $(if ($v -lt $script:BenchOllamaRepeatPenaltyOffFrom) { 1.1 } else { 1.0 })
  if (($Endpoint -eq "openai") -and ($v -lt $script:BenchOllamaOpenAiHonoursFrom)) { $out.forced = @{ temperature = 1.0; top_p = 1.0 } }
  if ($v -gt $script:BenchOllamaDocCheckedUpTo) { $out.note = "the table of documented Ollama defaults was checked up to $($script:BenchOllamaDocCheckedUpTo); this row's Ollama $Version is newer" }
  return $out
}

function ConvertTo-BenchNumber($Value) {
  if ($null -eq $Value) { return $null }
  if (($Value -is [ValueType]) -and (-not ($Value -is [bool]))) { return $Value }
  $d = [double]0
  if ([double]::TryParse(([string]$Value).Trim().Trim('"'), [System.Globalization.NumberStyles]::Float, [System.Globalization.CultureInfo]::InvariantCulture, [ref]$d)) {
    if (($d -eq [math]::Floor($d)) -and ([math]::Abs($d) -lt 2147483647)) { return [int]$d }     # "top_k 20" is 20, not 20.0
    return $d
  }
  return $null
}
# What the request carries, as name -> value, from the three values Read-BenchSent reports (a field
# that was not sent holds the "not sent" marker there, or is $null for a caller that never names it).
function ConvertTo-BenchSentMap($Temp, $TopP, $TopK) {
  $m = @{}
  foreach ($pair in @(@("temperature", $Temp), @("top_p", $TopP), @("top_k", $TopK))) {
    $v = $pair[1]
    if (($null -ne $v) -and ($v -is [ValueType]) -and (-not ($v -is [bool]))) { $m[$pair[0]] = $v }
  }
  return $m
}

# -> @{ entries; label; notes; doc }. entries = ordered name -> @{ value; source } for the five
# parameters (and the two penalties when sent or declared). label = "vendor_declared" /
# "engine_default" for a request that sends no sampler field, or "" when that cannot be decided
# (the package or the engine could not be read) - a runner refuses to start an unpinned run then.
# vendor_declared: one of the seven has the source "package", or the package declares a sampler
# parameter outside the seven (see $script:BenchSamplerOtherKeys; for a GGUF: -Declared.other).
#   Ollama:    -Declared = Get-BenchOllamaDeclared, -Doc = Get-BenchOllamaDocDefaults
#   llama.cpp: -Declared = Get-BenchGgufSampling,   -Props = Get-BenchLcppDefaults
function New-BenchSamplerInfo {
  param([string]$Engine, [hashtable]$Sent = @{}, $Declared = $null, $Doc = $null, $Props = $null, [switch]$Offline,
        $Card = $null, $CardSkip = $null, [string]$CardSkipWhy = "", [string]$CardUnused = "")
  $entries = [ordered]@{}; $notes = @(); $anyDoc = $false; $anyPackage = $false; $anyCard = $false; $ggufSeen = 0
  $declOk = [bool]($Declared -and $Declared.ok)
  foreach ($n in $script:BenchSamplerDeclKeys) {
    $extra = (-not ($script:BenchSamplerKeys -contains $n))
    $val = $null; $src = "unknown"
    if ($Card -and $Card.Contains($n)) { $val = $Card[$n]; $src = "card" }
    elseif ($Sent.ContainsKey($n)) { $val = $Sent[$n]; $src = "sent" }
    elseif ($Offline) { $src = "(dry run: read at run time)" }
    elseif ($Engine -eq "ollama") {
      $declares = ($declOk -and $Declared.params.ContainsKey($n))
      if ($Doc -and $Doc.ok -and $Doc.forced.ContainsKey($n)) {
        $val = $Doc.forced[$n]; $src = "engine-documented"
        # numbers in a note through Format-BenchNumber: "-f" writes 0,95 under a decimal-comma locale (2.5.aa)
        if ($declares) { $notes += ("the package declares {0} {1}; this Ollama's OpenAI-compatible endpoint puts {2} in its place when the request leaves it out" -f $n, $Declared.params[$n], (Format-BenchNumber $val)) }
      }
      elseif (($Doc -and (-not $Doc.ok)) -and ($Doc.endpoint -eq "openai") -and (@("temperature", "top_p") -contains $n)) { $src = "unknown" }
      elseif ($declares) { $val = ConvertTo-BenchNumber $Declared.params[$n]; if ($null -eq $val) { $val = [string]$Declared.params[$n] }; $src = "package" }
      elseif ($declOk -and $Doc -and $Doc.ok) { $val = $Doc.values[$n]; $src = "engine-documented" }
    } else {
      if ($Props -and $Props.ok -and $Props.values.ContainsKey($n)) {
        $val = $Props.values[$n]; $src = "engine"
        if ($declOk -and $Declared.params.ContainsKey($n)) {
          $ggufSeen++
          $d = ConvertTo-BenchNumber $Declared.params[$n]; $pv = ConvertTo-BenchNumber $val
          if (($null -ne $d) -and ($null -ne $pv) -and ([math]::Abs([double]$d - [double]$pv) -le (1e-4 * [math]::Max(1.0, [math]::Abs([double]$d))))) { $src = "package" }
          else { $notes += ("the GGUF declares {0} {1}, the server reports {2}: the declared value is not in force" -f $n, (Format-BenchNumber $Declared.params[$n]), (Format-BenchNumber $val)) }
        }
      }
    }
    if ($extra -and ($src -ne "sent") -and ($src -ne "package") -and ($src -ne "card")) { continue }
    if ($src -eq "engine-documented") { $anyDoc = $true }
    if ($src -eq "package") { $anyPackage = $true }
    if ($src -eq "card") { $anyCard = $true }
    $entries[$n] = @{ value = $val; source = $src }
  }
  if ($Offline) { return @{ entries = $entries; label = ""; notes = @(); doc = ""; card = $false } }
  # Sampler parameters the package declares OUTSIDE the seven above: on record by name, never read back.
  # They make the row vendor_declared - with one exception, where the row itself holds evidence against
  # it: a llama.cpp server that reports another value for every one of the five the GGUF declares does
  # not apply that file's sampler metadata, so its further keys are taken as not in force either.
  $other = @()
  if ($declOk) {
    if ($Engine -eq "ollama") { foreach ($n in $script:BenchSamplerOtherKeys) { if ($Declared.params.ContainsKey($n)) { $other += ("{0} {1}" -f $n, $Declared.params[$n]) } } }
    elseif ($Declared.other) { foreach ($n in @($Declared.other.Keys)) { $other += ("{0} {1}" -f $n, (Format-BenchNumber $Declared.other[$n])) } }
  }
  if ($other.Count) {
    if (($Engine -ne "ollama") -and ($ggufSeen -gt 0) -and (-not $anyPackage)) {
      $notes += ("the GGUF also declares {0}; the server applies none of the logged values the file declares, so these are taken as not in force either" -f ($other -join ", "))
    } else {
      $anyPackage = $true
      $notes += ("the {0} also declares {1}: sampler settings outside the five values logged here; whether the engine applies them was not read back" -f $(if ($Engine -eq "ollama") { "package" } else { "GGUF" }), ($other -join ", "))
    }
  }
  if ($Engine -eq "ollama") {
    # a seed the package fixes is not a sampler setting, but it decides what "k samples" means
    if ($declOk -and $Declared.params.ContainsKey("seed")) { $notes += ("the package declares seed {0}: with a fixed seed the samples of a cell are not independent draws" -f $Declared.params["seed"]) }
    if ($Doc -and $Doc.note) { $notes += $Doc.note }
    if (-not $declOk) { $notes += "what the model package declares could not be read (/api/show)" }
  } else {
    if (-not $declOk) { $notes += ("the GGUF's own sampler metadata could not be read ({0}): a value it declares shows as source 'engine'" -f $(if ($Declared) { $Declared.why } else { "not looked at" })) }
    if (-not ($Props -and $Props.ok)) { $notes += "the server's sampler settings could not be read (/props)" }
  }
  # the label of a request that carries no sampler field: decidable only when both the package and
  # the engine side were read, and every one of the five values is known
  $label = ""
  $unknown = @($script:BenchSamplerKeys | Where-Object { $entries[$_].source -eq "unknown" })
  $engineOk = $(if ($Engine -eq "ollama") { [bool]($Doc -and $Doc.ok) } else { [bool]($Props -and $Props.ok) })
  if ($declOk -and $engineOk -and ($unknown.Count -eq 0)) { $label = $(if ($anyCard) { $script:BenchLabelCard } elseif ($anyPackage) { $script:BenchLabelDeclared } else { $script:BenchLabelEngine }) }
  # the vendor card: what of it could not be sent, and an entry that was not used at all
  if ($CardSkip -and $CardSkip.Count) { $notes += ("the vendor card also gives {0}; not sent: {1}" -f (Format-BenchCardValues $CardSkip), $CardSkipWhy) }
  if ($CardUnused -and ($label -eq $script:BenchLabelDeclared)) { $notes += ("vendor_cards.json has an entry for this model ({0}); it is not used, because the package declares sampler parameters of its own" -f $CardUnused) }
  return @{ entries = $entries; label = $label; notes = $notes; doc = $(if ($anyDoc) { [string]$Doc.doc } else { "" }); card = $anyCard }
}
# meta.sampling of a row: "protocol" for the protocol arm; for the unpinned arm the label, the dry-run
# text where nothing can be read, and the bare arm name where the label could not be decided (a runner
# refuses to start such a run, so that value is not expected in a file).
function Get-BenchRowLabel([string]$Sampling, $Info, [switch]$Offline, [bool]$CardEntry = $false) {
  $arm = Get-BenchArm $Sampling
  if ($arm -ne $script:BenchArmUnpinned) { return $arm }
  if ($Offline) { return $(if ($CardEntry) { $script:BenchLabelDryRunCard } else { $script:BenchLabelDryRun }) }
  if ($Info -and $Info.label) { return $Info.label }
  return $script:BenchArmUnpinned
}
function Add-BenchSamplerMeta($Meta, $Info) {
  foreach ($n in @($Info.entries.Keys)) {
    $Meta["sampler_" + $n] = $Info.entries[$n].value
    $Meta["sampler_" + $n + "_source"] = $Info.entries[$n].source
  }
  if ($Info.doc) { $Meta["sampler_doc"] = $Info.doc }
  if (@($Info.notes).Count) { $Meta["sampler_note"] = (@($Info.notes) -join "; ") }
}
# Why a row's sampler record is not good enough for a run that depends on it (every unpinned run, and
# every run of another instance set such as Benchmark v2.0): "" when it is, else the reason. Read from
# a meta built for the first cell, after the server is up and the model is there.
function Get-BenchSamplerProblem($Meta) {
  $bad = @($script:BenchSamplerKeys | Where-Object { [string]$Meta["sampler_" + $_ + "_source"] -eq "unknown" -or (-not $Meta.Contains("sampler_" + $_ + "_source")) })
  $why = @()
  if ($bad.Count) { $why += ("no value could be established for " + ($bad -join ", ")) }
  if (((Get-BenchArm ([string]$Meta["sampling"])) -eq $script:BenchArmUnpinned) -and (@($script:BenchLabelDeclared, $script:BenchLabelEngine, $script:BenchLabelCard) -notcontains [string]$Meta["sampling"])) { $why += "the row cannot be labelled vendor_declared or engine_default" }
  if ($why.Count -and $Meta.Contains("sampler_note")) { $why += [string]$Meta["sampler_note"] }
  return ($why -join "; ")
}

# --- Ollama provenance --------------------------------------------------------------------------------
# PARAMETER lines the model package declares, from /api/show: -> @{ ok; params; text }.
#   params  name -> value as text, lower-case names, the first line of a name (stop may repeat)
#   text    what meta.model_params records: the lines joined with "; ", "(none)" when the package
#           declares nothing, "?" when the daemon could not be asked (ok = $false)
# Asked once per model and run; an answer is kept, a failure is not (external audit 2.5.k, 2026-12-11:
# until then one failed /api/show made every later row of the run say "?"), so the next row asks again.
function Get-BenchOllamaDeclared([string]$Model) {
  if ($script:_reproParams.ContainsKey($Model) -and $script:_reproParams[$Model].ok) { return $script:_reproParams[$Model] }
  $out = @{ ok = $false; params = @{}; text = "?" }
  try {
    $b = @{ model = $Model; name = $Model } | ConvertTo-Json
    $s = Invoke-RestMethod "http://127.0.0.1:11434/api/show" -Method Post -Body $b -ContentType "application/json" -TimeoutSec 20
    $txt = [string]$s.parameters
    $keep = @()
    foreach ($ln in ($txt -split "`n")) {
      $c = ($ln -replace '\s+', ' ').Trim()
      if (-not $c) { continue }
      $keep += $c
      $i = $c.IndexOf(" ")
      if ($i -gt 0) { $name = $c.Substring(0, $i).ToLowerInvariant(); if (-not $out.params.ContainsKey($name)) { $out.params[$name] = $c.Substring($i + 1).Trim() } }
    }
    if ($keep.Count -eq 0) { $out.text = "(none)" }
    else {
      $t = ($keep -join "; ")
      if ($t.Length -gt 400) { $t = $t.Substring(0, 400) + "..." }
      $out.text = $t
    }
    $out.ok = $true
  } catch {}
  $script:_reproParams[$Model] = $out
  return $out
}
# meta.model_params: see Get-BenchOllamaDeclared.
function Get-ReproOllamaParams([string]$Model) { return (Get-BenchOllamaDeclared $Model).text }
# The daemon's version, asked once per run; a failed answer ("?") is asked again by the next row (2.5.k).
function Get-ReproOllamaVersion {
  if ((-not $script:_reproOllamaVer) -or ($script:_reproOllamaVer -eq "?")) {
    try { $script:_reproOllamaVer = [string](Invoke-RestMethod "http://127.0.0.1:11434/api/version" -TimeoutSec 5).version } catch { $script:_reproOllamaVer = "" }
    if (-not $script:_reproOllamaVer) { $script:_reproOllamaVer = "?" }
  }
  return $script:_reproOllamaVer
}

# llama.cpp counterpart: the sampler settings llama-server uses for a field the request does not send
# (its built-in defaults, or the GGUF's own sampling metadata where the build honours it), read from
# /props once the server is up: -> @{ ok; values; text }. text is what meta.server_defaults records,
# "?" when the endpoint cannot be read.
function Get-BenchLcppDefaults {
  $out = @{ ok = $false; values = @{}; text = "?" }
  try {
    $g = (Invoke-RestMethod "http://127.0.0.1:8080/props" -TimeoutSec 10).default_generation_settings
    $q = $g.params; if (-not $q) { $q = $g }      # older builds keep the fields one level up
    $keep = @()
    foreach ($k in @("temperature", "top_k", "top_p", "min_p", "repeat_penalty", "presence_penalty", "frequency_penalty")) {
      $v = $q.$k
      if ($null -ne $v) { $keep += "$k $v"; $out.values[$k] = $v }      # string interpolation is culture-invariant, -f is not
    }
    if ($keep.Count -gt 0) { $out.text = ($keep -join "; "); $out.ok = $true }
  } catch {}
  return $out
}
function Get-ReproLcppDefaults { return (Get-BenchLcppDefaults).text }

# Sampler settings a GGUF file declares for itself: its metadata keys general.sampling.* (llama.cpp
# src/llama-arch.cpp, LLM_KV_GENERAL_SAMPLING_*: sequence, top_k, top_p, min_p, xtc_probability,
# xtc_threshold, temp, penalty_last_n, penalty_repeat, mirostat, mirostat_tau, mirostat_eta; read at
# master on 2026-12-06). llama-server applies them when it loads the model, unless the same option was
# given on its command line (common/common.cpp, common_init_sampler_from_model) - the runners give none.
# -> @{ ok; why; params; other; text }
#   params  the five this benchmark logs, under the names the requests use: temp -> temperature,
#           top_k, top_p, min_p, penalty_repeat -> repeat_penalty
#   other   every further general.sampling.* key of the file, name -> value as text (sequence,
#           xtc_probability, xtc_threshold, penalty_last_n, mirostat, mirostat_tau, mirostat_eta, and
#           any key a later llama.cpp adds): sampler settings too, but not among the five
#   text    what meta.gguf_sampling records: every general.sampling.* key found, "(none)" when the file
#           has none, "?" when the header could not be read (ok = $false, why says what was wrong)
# Only the metadata block at the start of the first shard is read; nothing is written, no server asked.
# The file is read through a window of 4 MiB that is refilled when the next bytes are not in it; a
# value that is not wanted is stepped over without being read (a tokenizer holds some 250,000 strings).
$script:BenchGgufScalarSize = @{ 0 = 1; 1 = 1; 2 = 2; 3 = 2; 4 = 4; 5 = 4; 6 = 4; 7 = 1; 10 = 8; 11 = 8; 12 = 8 }
# Offset in $St.buf of the next $N bytes of the file, which are then counted as read.
function Get-BenchGgufOffset($St, [int]$N) {
  $off = $St.pos - $St.base
  if (($off -lt 0) -or (($off + $N) -gt $St.have)) {
    if (($St.pos + $N) -gt $St.len) { throw (New-Object System.IO.EndOfStreamException) }
    $St.fs.Position = $St.pos
    $got = 0
    while ($got -lt $N) { $r = $St.fs.Read($St.buf, $got, $St.buf.Length - $got); if ($r -le 0) { break }; $got += $r }
    $St.base = $St.pos; $St.have = $got; $off = 0
    if ($got -lt $N) { throw (New-Object System.IO.EndOfStreamException) }
  }
  $St.pos += $N
  return [int]$off
}
function Skip-BenchGgufValue($St, [int]$Type) {
  if ($script:BenchGgufScalarSize.ContainsKey($Type)) { $St.pos += [long]$script:BenchGgufScalarSize[$Type]; return }
  if ($Type -eq 8) { $n = [long][System.BitConverter]::ToUInt64($St.buf, (Get-BenchGgufOffset $St 8)); $St.pos += $n; return }
  if ($Type -eq 9) {
    $et = [int][System.BitConverter]::ToUInt32($St.buf, (Get-BenchGgufOffset $St 4))
    $cnt = [long][System.BitConverter]::ToUInt64($St.buf, (Get-BenchGgufOffset $St 8))
    if ($script:BenchGgufScalarSize.ContainsKey($et)) { $St.pos += $cnt * [long]$script:BenchGgufScalarSize[$et]; return }
    if ($et -eq 8) {
      # the one loop that runs a quarter of a million times: no function call inside it
      $buf = $St.buf; $base = [long]$St.base; $have = [long]$St.have; $pos = [long]$St.pos; $len = [long]$St.len; $fs = $St.fs
      for ($j = [long]0; $j -lt $cnt; $j++) {
        $off = $pos - $base
        if (($off + 8) -gt $have) {
          if (($pos + 8) -gt $len) { throw (New-Object System.IO.EndOfStreamException) }
          $fs.Position = $pos; $have = [long]$fs.Read($buf, 0, $buf.Length); $base = $pos; $off = 0
          if ($have -lt 8) { throw (New-Object System.IO.EndOfStreamException) }
        }
        $pos += 8 + [long][System.BitConverter]::ToUInt64($buf, [int]$off)
      }
      $St.base = $base; $St.have = $have; $St.pos = $pos
      return
    }
    if ($et -eq 9) { for ($j = [long]0; $j -lt $cnt; $j++) { Skip-BenchGgufValue $St 9 }; return }
    throw "array of unknown element type $et"
  }
  throw "unknown value type $Type"
}
function Read-BenchGgufScalar($St, [int]$Type) {
  $b = $St.buf
  switch ($Type) {
    0  { return [int]$b[(Get-BenchGgufOffset $St 1)] }
    1  { return [int][sbyte]($b[(Get-BenchGgufOffset $St 1)] -band 0x7F) - $(if ($b[([int]($St.pos - $St.base) - 1)] -band 0x80) { 128 } else { 0 }) }
    2  { return [System.BitConverter]::ToUInt16($b, (Get-BenchGgufOffset $St 2)) }
    3  { return [System.BitConverter]::ToInt16($b, (Get-BenchGgufOffset $St 2)) }
    4  { return [System.BitConverter]::ToUInt32($b, (Get-BenchGgufOffset $St 4)) }
    5  { return [System.BitConverter]::ToInt32($b, (Get-BenchGgufOffset $St 4)) }
    6  { return [math]::Round([double][System.BitConverter]::ToSingle($b, (Get-BenchGgufOffset $St 4)), 6) }
    7  { return [int]$b[(Get-BenchGgufOffset $St 1)] }
    10 { return [System.BitConverter]::ToUInt64($b, (Get-BenchGgufOffset $St 8)) }
    11 { return [System.BitConverter]::ToInt64($b, (Get-BenchGgufOffset $St 8)) }
    12 { return [System.BitConverter]::ToDouble($b, (Get-BenchGgufOffset $St 8)) }
    8  {
      $n = [long][System.BitConverter]::ToUInt64($b, (Get-BenchGgufOffset $St 8))
      if ($n -gt 4096) { throw "a sampling key holds a string of $n bytes" }
      return [System.Text.Encoding]::UTF8.GetString($b, (Get-BenchGgufOffset $St ([int]$n)), [int]$n)
    }
  }
  Skip-BenchGgufValue $St $Type
  return $null
}
function Get-BenchGgufSampling([string]$Gguf) {
  $out = @{ ok = $false; why = ""; params = @{}; other = [ordered]@{}; text = "?" }
  $fs = $null
  try {
    $fs = New-Object System.IO.FileStream($Gguf, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, ([System.IO.FileShare]::ReadWrite -bor [System.IO.FileShare]::Delete))
    $st = @{ fs = $fs; buf = (New-Object byte[] 4194304); base = [long]0; have = [long]0; pos = [long]0; len = [long]$fs.Length }
    if ($st.len -lt 24) { $out.why = "the file is shorter than a GGUF header"; return $out }
    if ([System.BitConverter]::ToUInt32($st.buf, (Get-BenchGgufOffset $st 4)) -ne 0x46554747) { $out.why = "the file does not start with the GGUF magic"; return $out }
    $ver = [System.BitConverter]::ToUInt32($st.buf, (Get-BenchGgufOffset $st 4))
    if (($ver -ne 2) -and ($ver -ne 3)) { $out.why = "GGUF version $ver is not one this reader knows (2, 3)"; return $out }
    $null = Get-BenchGgufOffset $st 8                                                    # tensor count
    $nkv = [long][System.BitConverter]::ToUInt64($st.buf, (Get-BenchGgufOffset $st 8))
    if (($nkv -lt 0) -or ($nkv -gt 1000000)) { $out.why = "implausible number of metadata keys ($nkv)"; return $out }
    $found = [ordered]@{}
    for ($i = [long]0; $i -lt $nkv; $i++) {
      $klen = [long][System.BitConverter]::ToUInt64($st.buf, (Get-BenchGgufOffset $st 8))
      if (($klen -lt 1) -or ($klen -gt 65535)) { throw "metadata key $($i + 1) of $nkv has length $klen" }
      $key = [System.Text.Encoding]::UTF8.GetString($st.buf, (Get-BenchGgufOffset $st ([int]$klen)), [int]$klen)
      $vt = [int][System.BitConverter]::ToUInt32($st.buf, (Get-BenchGgufOffset $st 4))
      if ($key.StartsWith("general.sampling.")) { $found[$key.Substring(17)] = Read-BenchGgufScalar $st $vt }
      else { Skip-BenchGgufValue $st $vt }
      if ($st.pos -gt $st.len) { throw (New-Object System.IO.EndOfStreamException) }
    }
    $map = @{ temp = "temperature"; top_k = "top_k"; top_p = "top_p"; min_p = "min_p"; penalty_repeat = "repeat_penalty" }
    $keep = @()
    foreach ($k in @($found.Keys)) {
      $v = $found[$k]
      $vt = $(if ($null -eq $v) { "(not a scalar)" } else { [string]::Format([System.Globalization.CultureInfo]::InvariantCulture, "{0}", $v) })
      $keep += ("{0} {1}" -f $k, $vt)
      if ($map.ContainsKey($k) -and ($null -ne (ConvertTo-BenchNumber $v))) { $out.params[$map[$k]] = ConvertTo-BenchNumber $v }
      elseif (-not $map.ContainsKey($k)) { $out.other[$k] = $vt }
    }
    $out.text = $(if ($keep.Count) { ($keep -join "; ") } else { "(none)" })
    $out.ok = $true
  } catch {
    $out.ok = $false; $out.params = @{}; $out.other = [ordered]@{}; $out.text = "?"
    $ex = $_.Exception.GetBaseException()
    $out.why = $(if ($ex -is [System.IO.EndOfStreamException]) { "the file ends inside its metadata" } else { [string]$ex.Message })
  } finally { if ($fs) { try { $fs.Dispose() } catch {} } }
  return $out
}

# The first four parameters are positional and unchanged, so a runner that calls
# "Repro-Meta $Model $ctx $maxTok 0.2" (bench_wtf.ps1, retrunc_coding.ps1, and the pre-v2 runners)
# keeps working. It gets devices / gpus (from the environment the server was started with),
# top_p / top_k = "not sent" (true for every Ollama caller: none sends them) and the sampler_* record
# of what applied. What a caller does not state - think, sampling, the stamp - is left out rather than
# guessed. -ProtocolVersion <name> writes the stamp (Add-BenchStamp: the name of the runner set, see
# THE STAMP at the top); the parameter keeps the name the stamp's key has.
# -Card: the vendor card whose values the request carries; -CardEntry: an entry exists for the model.
function Repro-Meta {
  param([string]$Model, [int]$NumCtx, [int]$NumPredict, $Temp,
        $TopP = $null, $TopK = $null, $Think = $null, [string]$Sampling = "",
        [string]$Devices = "", [string]$DevicesRequested = "", [string]$VramIdle = "",
        [string]$ProtocolVersion = "", [int]$Samples = 0, [switch]$Offline, [string]$Endpoint = "native", $Card = $null, $CardEntry = $null)
  if ($Offline) {
    $ver = "(dry run)"; $dg = "(dry run)"; $mp = "(dry run)"   # a dry run must not call the server
  } else {
    $null = Get-ReproOllamaVersion
    # a digest is kept for the run, "?" (the daemon did not answer, the model was not listed) is not (2.5.k)
    if ((-not $script:_reproDigest.ContainsKey($Model)) -or ($script:_reproDigest[$Model] -eq "?")) {
      $dg = "?"
      try {
        $b = $Model -replace ':latest$',''
        foreach ($t in (Invoke-RestMethod "http://127.0.0.1:11434/api/tags" -TimeoutSec 10).models) {
          if (($t.name -eq $Model) -or (($t.name -replace ':latest$','') -eq $b)) { $dg = $t.digest; break }
        }
      } catch {}
      $script:_reproDigest[$Model] = $dg
    }
    $ver = $script:_reproOllamaVer; $dg = $script:_reproDigest[$Model]; $mp = Get-ReproOllamaParams $Model
  }
  $dev = if ($Devices) { $Devices } else { [string]$env:CUDA_VISIBLE_DEVICES }
  $m = [ordered]@{
    ollama      = $ver
    digest      = $dg
    host        = (Get-BenchHost)
    gpus        = (Get-BenchGpuLabel $dev)
    num_ctx     = $NumCtx
    num_predict = $NumPredict
    temp        = $Temp
    kv_cache    = $env:OLLAMA_KV_CACHE_TYPE
    flash_attn  = $env:OLLAMA_FLASH_ATTENTION
    ts          = (Get-Date -Format o)
  }
  $m["top_p"] = $(if ($null -ne $TopP) { $TopP } else { $script:BenchNotSent })
  $m["top_k"] = $(if ($null -ne $TopK) { $TopK } else { $script:BenchNotSent })
  if ($null -ne $Think) { $m["think"] = $Think }
  # what applied: sent values as given, the rest from the package (/api/show) or the documented default
  # of this Ollama version. -Endpoint openai is the agentic harness's /v1/chat/completions.
  $doc = $null; $decl = $null
  if (-not $Offline) { $doc = Get-BenchOllamaDocDefaults $ver $Endpoint; $doc["endpoint"] = $Endpoint; $decl = Get-BenchOllamaDeclared $Model }
  $cu = Get-BenchCardUse $Card $CardEntry "ollama" $Endpoint (ConvertTo-BenchSentMap $Temp $TopP $TopK) ([bool]$Offline)
  $si = New-BenchSamplerInfo -Engine "ollama" -Sent $cu.sent -Declared $decl -Doc $doc -Offline:$Offline -Card $cu.send -CardSkip $cu.skip -CardSkipWhy $cu.why -CardUnused $cu.unused
  if ($Sampling) { $m["sampling"] = (Get-BenchRowLabel $Sampling $si -Offline:$Offline -CardEntry $cu.entry) }
  if ($Samples -gt 0) { $m["samples"] = $Samples }
  $m["devices"] = $dev
  if ($DevicesRequested) { $m["devices_requested"] = $DevicesRequested }
  if ($VramIdle) { $m["vram_idle"] = $VramIdle }
  $m["model_params"] = $mp
  $m["engine"] = "ollama"     # llama.cpp rows have always said engine = "llama.cpp"; the version is meta.ollama / meta.release
  if ($ProtocolVersion) { Add-BenchStamp $m $ProtocolVersion }
  Add-BenchSamplerMeta $m $si
  Add-BenchCardMeta $m $Card $si
  return $m
}
