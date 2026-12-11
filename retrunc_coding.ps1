# Ollama retrunc for the CODING suite: re-run, for ONE model, the cells whose base attempt was CUT AT
# ITS TOKEN CAP, at a much larger context AND token budget. Appends tier="new_big" rows to
# results_new.jsonl, exactly like its llama.cpp counterpart retrunc_lcpp_coding.ps1.
#
# Scoring rules since 2026-12-05 (bench\scoring.py; their version is its PROTOCOL_VERSION, which no
# runner knows): these retry rows are INFORMATIONAL. scoring.py scores a cell on its base
# attempt only and reports "passes with a larger budget" separately - a retry can no longer raise a
# score. (Until then master_table.py took any-pass over base and retry rows. Of the 70 coding cells that
# flipped to PASS that way, most did so in fewer tokens than the original 20000 budget: a second draw
# for one failure mode, not a budget rescue - and only about half of the models ever got it.)
#
# Which cells: a base row (tier new) is CAPPED only if it stopped because it ran out of the budget it
#   was given - eval_count >= that budget (meta.num_predict; 20000 for rows older than meta). The test
#   used to be eval_count >= 19900, which also picked up answers that ended by themselves just under
#   the cap (Qwen4 t27: 19994 of 20000 tokens, a complete answer). Genuine failures are never re-run.
# Resumable: a capped cell is skipped once it has a new_big row holding an answer; a failed retry
#   (timeout, HTTP error) is not an answer and is tried again on the next invocation.
#
# Usage: retrunc_coding.ps1 -Model <ollama-tag> [-Ctx 131072] [-MaxTok 60000] [-KvType q8_0]
param(
  [Parameter(Mandatory=$true)][string]$Model,
  [int]$Ctx = 131072,
  [int]$MaxTok = 60000,
  [string]$KvType = "q8_0",
  # Comma-separated test ids to re-run REGARDLESS of an existing new_big row. Needed to raise the
  # budget on a cell that already burned the previous one: without this the "already done" skip
  # silently makes a second, larger-budget attempt a no-op.
  [string]$Only = "", [switch]$Think, [string[]]$StopOverride=@(),
  # Which CUDA devices Ollama may use. Default "auto" (since 2026-12-06), the same decision as in the
  # base runners (repro_meta.ps1, "one placement logic"): the 32 GB card alone when the model plus the
  # KV margin of the retry context fits into what is free on it, both cards otherwise; a model listed
  # in bench\device_overrides.json gets the list given there; "0,1" (the default until then, as every
  # earlier retrunc ran) or a single index is taken literally. Why it matters: Inkling-2-Mini
  # (inkling2_loop) measured 9.9 tok/s across 5080+5090 against 79.7 on the 5090 alone, and a retry
  # row's tok/s is only comparable with rows whose meta.devices is the same. If auto picked one card
  # and the runner dies there (or layers stay on the CPU), the run goes back to both cards and repeats
  # that cell once; the attempt thrown away is kept in discarded_attempts.jsonl.
  [string]$Devices = "auto"
)
$ErrorActionPreference = "Continue"
$Devices = (($Devices.Trim() -replace '[\s,;]+', ',').Trim(',')).ToLowerInvariant()

# DELIBERATELY NOT normalised here, unlike the text/reasoning runners. Measured across the corpus
# 2026-09-30: taking only the tail after </think> costs the CODING suite 13 models a point and gains
# 3, because grader.py's extract_code_candidates already tries up to 3 fenced blocks and a working
# draft often sits INSIDE the chain of thought - truncating throws those candidates away. This is the
# evidence behind the long-standing "normalize is text+reasoning ONLY, never results_new" rule.
$bench  = Join-Path $HOME "bench"
$ollama = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
$resF   = Join-Path $bench "results_new.jsonl"
$logF   = Join-Path $bench "run_new.log"
function Log($m){ Add-Content $logF ("[{0}] {1}" -f (Get-Date -Format HH:mm:ss),$m) -Encoding utf8 }

# Provenance metadata and the placement logic every runner shares. This runner starts and stops model
# servers through it, so a missing or older copy is refused BEFORE the stand is touched, exactly as the
# base runners do. (Between 2026-12-05 and -06 this runner carried on with a minimal meta instead.)
try { . (Join-Path $bench "repro_meta.ps1") } catch {}
if (-not ($script:ReproMetaVersion -ge 10)) { Log "REPRO_META_STALE: bench\repro_meta.ps1 is missing or older than this runner needs - aborting (no rows written)"; return }
if ($Devices -ne "auto" -and $Devices -notmatch '^\d+(,\d+)*$') { Log "BAD_DEVICES '$Devices' - must be auto or a list like 0,1; aborting (no rows written)"; return }
function Has-Model($have, $m){ $b = $m -replace ':latest$',''; foreach ($h in $have) { if (($h -eq $m) -or (($h -replace ':latest$','') -eq $b)) { return $true } }; return $false }
# A row holds an ANSWER if the HTTP call succeeded and the text is not a runner's own "ERROR: ..." marker.
# (the marker in exactly that case, as scoring.py reads it - str.startswith; the case-blind -notlike
# took a model's own "error: ..." answer for a failed call until 2026-12-11, external audit 2.2.c)
function Test-RowUsable($o){ return (($o.ok_http -eq $true) -and (-not ([string]$o.response).StartsWith("ERROR:", [StringComparison]::Ordinal))) }
# Token budget the row was generated under (same lookup as scoring.py budget(); repro_meta.ps1
# Get-BenchRowBudget). 0 = the row records a budget that is not one (num_predict -1, say): such a row is
# left alone and named in the log - until 2026-12-11 it was judged against 20000 (external audit 2.5.y).
function Get-RowBudget($o, [int]$default){ return (Get-BenchRowBudget $o $default) }

# coding suite tests (same two files the coding runner uses)
$tmap=@{}
foreach ($tf in @("tests_all.json","tests_longctx.json")) {
  foreach ($t in (Get-Content (Join-Path $bench $tf) -Raw -Encoding UTF8 | ConvertFrom-Json).tests) { $tmap[$t.id]=$t }
}

# find capped cells for this model, and skip ones that already have an answer at the bigger budget
$capped=@{}; $already=@{}
# One spelling per model (external audit 2.5.v, 2026-12-11): rows of this model under a name that differs
# from -Model only in letter case or by ":latest" would be skipped here and the retry rows written under
# the other spelling - a second "model" in the tables. Refused as the base runners refuse it.
$spell = Get-BenchResumeRefusal $resF (Get-BenchResume -ResFile $resF -Sampled $false -Model $Model) $false $Model
# the output names the refusal by its own first word (MODEL_SPELLING or MIXED_SAMPLES); until the review
# of these fixes it said MODEL_SPELLING for both
if ($spell) { Log $spell; ($spell -split " ", 2)[0]; return }
foreach ($ln in (Get-Content $resF -Encoding UTF8)) {
  if (-not $ln.Trim()) { continue }
  try { $o=$ln|ConvertFrom-Json } catch { continue }
  if ([string]$o.model -cne $Model) { continue }
  if (-not $tmap.ContainsKey([string]$o.test_id)) { continue }       # WTF rows have their own budget and runner
  if ($o.tier -eq "new_big") { if (Test-RowUsable $o) { $already[$o.test_id]=$true }; continue }
  if ($o.tier -and ($o.tier -ne "new")) { continue }                 # a row without a tier is a base row (as for scoring.py)
  if ($o.sampling -and ($o.sampling -ne "protocol")) { continue }   # study rows are not corpus rows
  if (-not (Test-RowUsable $o)) { continue }                         # a failed call was not cut at the cap
  $bud = Get-RowBudget $o 20000
  if ($bud -le 0) { Log ("BAD_BUDGET {0} {1}: the row records a token budget that is not a positive whole number - not judged, not retried (2.5.y)" -f $Model, $o.test_id); continue }
  if ([int]$o.eval_count -ge $bud) { $capped[$o.test_id]=$true }
}
if ($Only) {
  $todo=@($Only -split "," | ForEach-Object { $_.Trim() } | Where-Object { $_ -and $tmap.ContainsKey($_) } | Sort-Object)
  Log ("RETRUNC-CODING(ollama) $Model : -Only override, todo=" + $todo.Count + " (" + ($todo -join ", ") + ") ctx=$Ctx maxTok=$MaxTok")
} else {
  $todo=@($capped.Keys | Where-Object { -not $already[$_] } | Sort-Object)
  Log ("RETRUNC-CODING(ollama) $Model : capped=" + $capped.Count + " todo=" + $todo.Count + " (" + ($todo -join ", ") + ") ctx=$Ctx maxTok=$MaxTok")
}
if ($todo.Count -eq 0) { Log "RETRUNC-CODING(ollama) nothing to do"; "NOTHING_TO_RETRUNC"; return }

# GPU lock (audit #16): record this process as the owner of the lock it runs under. One request below
# may take 2 hours without a single log line; bench_lock.ps1 does not reclaim a lock whose owner
# is alive before it is 168 h old (its last resort; LOCKING.md). Nothing is taken or released here - the orchestrator does that (LOCKING.md).
Log (Register-BenchLockOwner $bench ("retrunc_coding.ps1 " + $Model))

# Where the model sits: one state for the whole run. Free the cards, read them idle, decide, start.
$nAns = 0; $nErr = 0; $nGone = 0   # for the ALL DONE line (2.5.u)
$P = New-BenchOllamaPlacement -Model $Model -Requested $Devices -KvType $KvType -BenchDir $bench -OllamaExe $ollama -Log ${function:Log}
$sel0 = Enter-BenchOllamaPlacement $P $Ctx
if (-not (Test-BenchOllamaUp)) { Log "RETRUNC-CODING(ollama) SERVE_FAILED"; return }

$have = @((Invoke-RestMethod "http://127.0.0.1:11434/api/tags").models.name)
if (-not (Has-Model $have $Model)) { Log ("RETRUNC-CODING(ollama) MODEL_MISSING $Model"); $null = Reset-BenchOllama $P; return }
# a model whose manifest is not where this account looks has a size only now: decide again
Sync-BenchOllamaModelSize $P
Update-BenchOllamaPlacement $P $Ctx
Log ("RETRUNC-CODING(ollama) serve UP; devices: requested={0} using={1} [{2}] - {3}; idle vram(MiB): {4}" -f $Devices, $P.cur, (Get-BenchGpuLabel $P.cur), $P.why, $P.vramIdle)

$TimeoutSec = 7200
$n=0
foreach ($id in $todo) {
  $n++
  $t=$tmap[$id]
  $bh=@{model=$Model;prompt=$t.prompt;stream=$false;options=@{temperature=0.2;num_ctx=$Ctx;num_predict=$MaxTok}}; if ($StopOverride.Count) { $bh.options["stop"]=$StopOverride }; if ($Think) { $bh["think"]=$true }; $b=ConvertTo-BenchAsciiJson ($bh|ConvertTo-Json -Depth 6)
  $discarded = $null
  for ($attempt=1; $attempt -le 2; $attempt++) {
    # the budget and where the daemon was started are on record in every row: the budget decides
    # whether this row itself was cut at its cap, the devices what its tok/s may be compared with
    $meta = Repro-Meta $Model $Ctx $MaxTok 0.2 -Devices $P.cur -DevicesRequested $Devices -VramIdle $P.vramIdle
    Add-BenchPlacementMeta $P $meta
    $meta["retrunc"] = $true; $meta["timeout_s"] = $TimeoutSec; Add-BenchStamp $meta   # the name of the runner set (repro_meta.ps1, THE STAMP)
    if ($Think) { $meta["think"] = $true }
    # this row replaces an attempt the auto fallback threw away: the row itself says so
    if ($null -ne $discarded) { $meta["discarded_attempt"] = $discarded }
    $rec=[ordered]@{tier="new_big";model=$Model;test_id=$id;ok_http=$false;tok_s=0;eval_count=0;total_s=0;vram="";response="";meta=$meta}
    $r = $null; $callErr = $null; $raw = $null; $timedOut = $false
    try {
      $r=Invoke-RestMethod "http://127.0.0.1:11434/api/generate" -Method Post -Body $b -ContentType "application/json" -TimeoutSec $TimeoutSec
      # HTTP 200 that is no reply (an "error" field) is a failed call: an ERROR row (external audit 2.5.f)
      $why = Get-BenchReplyProblem $r "ollama"; if ($why) { throw $why }
      # thinking-fallback: some GGUFs route everything to .thinking and leave .response empty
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
  if (Test-RowUsable $rec) { $nAns++ } else { $nErr++ }
  if ($null -ne $callErr) { Log ("retrunc gen ERR {0}: {1}" -f $id,$callErr) }
  Write-BenchAfterCallLog $P $after $meta $id
  Log ("RETRUNC-CODING(ollama) [{0}/{1}] {2} {3} tok/s={4} evtok={5}" -f $n,$todo.Count,$Model,$id,$rec.tok_s,$rec.eval_count)
}
$vfin = Reset-BenchOllama $P   # release GPU memory before signalling ALL DONE
Log (Format-BenchVramFreed $vfin)
Log ("ALL DONE retrunc-coding {0} - {1} cell(s) retried: {2} answered, {3} failed calls (informational rows; a failed call is tried again by the next run)" -f $Model, ($nAns + $nErr), $nAns, $nErr)
