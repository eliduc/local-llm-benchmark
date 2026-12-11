# llama.cpp retrunc: re-run, for ONE model, the reasoning-v3 cells whose base attempt was CUT AT ITS TOKEN
# CAP, at a much larger budget via llama-server. Appends tier="reason3_big" rows to results_reason3.jsonl.
# Use for models served through llama.cpp (Sarvam MoE) instead of the Ollama-based runbench_retrunc.ps1.
#
# Scoring rules since 2026-12-05 (bench\scoring.py; their version is its PROTOCOL_VERSION, which no
# runner knows): these retry rows are INFORMATIONAL. scoring.py scores a cell on its base
# attempt only and reports "passes with a larger budget" separately - a retry can no longer raise a score.
# Which cells: a base row (tier reason3) is CAPPED only if it stopped because it ran out of the budget it
#   was given - eval_count >= that budget (meta.num_predict; 20000 for rows older than meta). The test used
#   to be eval_count >= 19900, which also picked up answers that ended by themselves just under the cap.
# Resumable: a capped cell is skipped once it has a reason3_big row holding an answer; a failed retry
#   (timeout, HTTP error) is not an answer and is tried again on the next invocation.
param(
  [Parameter(Mandatory=$true)][string]$Model,
  [Parameter(Mandatory=$true)][string]$Gguf,
  # Which CUDA devices llama.cpp may use. Default "auto" (since 2026-12-06), the same decision as in
  # bench_lcpp_suite.ps1 (repro_meta.ps1, "one placement logic"): the 32 GB card alone when the GGUF
  # (all shards) plus the KV margin of this context fits into what is free on it, both cards otherwise;
  # a model listed in bench\device_overrides.json gets the list given there; "0,1" (what this runner
  # pinned until then) or a single index is taken literally. llama.cpp spreads the layers over every
  # card it can see, whatever the model size, so a pinned "0,1" put every row across the eGPU link and
  # its tok/s could not be compared with a base row that ran on one card. If the server does not come
  # up on the one card, or dies there in mid-run, it is restarted on both and the cell is repeated
  # once; the attempt thrown away is kept in discarded_attempts.jsonl. Every row records
  # meta.devices / devices_requested / vram_idle / vram_after_load.
  [string]$Devices = "auto"
)
$ErrorActionPreference="Continue"
$Devices = (($Devices.Trim() -replace '[\s,;]+', ',').Trim(',')).ToLowerInvariant()
$bench=Join-Path $HOME "bench"
$srv=(Get-Content (Join-Path $bench "llamacpp_path.txt") -Raw).Trim()
$logF=Join-Path $bench "run_retrunc.log"
$resF=Join-Path $bench "results_reason3.jsonl"
function Log($m){ Add-Content $logF ("[{0}] {1}" -f (Get-Date -Format HH:mm:ss),$m) -Encoding utf8 }

# Provenance metadata and the placement logic every runner shares. This runner starts and stops model
# servers through it, so a missing or older copy is refused BEFORE the stand is touched, exactly as the
# base runners do.
try { . (Join-Path $bench "repro_meta.ps1") } catch {}
if (-not ($script:ReproMetaVersion -ge 10)) { Log "REPRO_META_STALE: bench\repro_meta.ps1 is missing or older than this runner needs - aborting (no rows written)"; return }
if ($Devices -ne "auto" -and $Devices -notmatch '^\d+(,\d+)*$') { Log "BAD_DEVICES '$Devices' - must be auto or a list like 0,1; aborting (no rows written)"; return }
# llama.cpp leaves <think> inline where Ollama splits it into its own field, so a format-strict grader
# ends up judging the reasoning text as if it were the answer. bench_lcpp_suite.ps1 strips it from the
# text and reasoning rows; this one did not, which quietly penalised any reasoning cell re-run here.
# (Coding and WTF rows are stored as they came since 2026-12-11; their grader cuts the reasoning.)
# Only <think>...</think> pairs are cut, as response_norm._drop_think_blocks cuts them; a bare </think>
# and the other dialects are left to the reader (response_norm.strip_think at grade time).
function Strip-Think([string]$r){
  if ([string]::IsNullOrEmpty($r)) { return $r }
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

$tmap=@{}
foreach ($t in (Get-Content (Join-Path $bench "tests_reason3.json") -Raw -Encoding UTF8 | ConvertFrom-Json).tests) { $tmap[$t.id]=$t }

# find capped base cells and cells that already have an answer at the bigger budget, for THIS model
$trunc=[ordered]@{}; $bigdone=@{}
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
  if (-not $tmap.ContainsKey([string]$o.test_id)) { continue }
  if ($o.tier -eq "reason3_big") { if (Test-RowUsable $o) { $bigdone[$o.test_id]=$true }; continue }
  if ($o.tier -and ($o.tier -ne "reason3")) { continue }             # a row without a tier is a base row (as for scoring.py)
  if ($o.sampling -and ($o.sampling -ne "protocol")) { continue }   # study rows are not corpus rows
  if (-not (Test-RowUsable $o)) { continue }                         # a failed call was not cut at the cap
  $bud = Get-RowBudget $o 20000
  if ($bud -le 0) { Log ("BAD_BUDGET {0} {1}: the row records a token budget that is not a positive whole number - not judged, not retried (2.5.y)" -f $Model, $o.test_id); continue }
  if ([int]$o.eval_count -ge $bud) { $trunc[$o.test_id]=$true }
}
$work=@(); foreach ($k in $trunc.Keys) { if (-not $bigdone[$k]) { $work+=$k } }
if ($work.Count -eq 0) { Log "retrunc: nothing to do for $Model"; "NOTHING_TO_RETRUNC"; return }
Log "retrunc lcpp $Model cells: $($work -join ',') (informational: scoring.py scores a cell on its base attempt, retry rows do not change a score)"

# GPU lock (audit #16): record this process as the owner of the lock it runs under. One request below
# may take an hour without a single log line; bench_lock.ps1 does not reclaim a lock whose owner
# is alive before it is 168 h old (its last resort; LOCKING.md). Nothing is taken or released here - the orchestrator does that (LOCKING.md).
Log (Register-BenchLockOwner $bench ("retrunc_lcpp.ps1 " + $Model))

$ctx=49152; $maxTok=45000; $TimeoutSec=3600
$a=@("-m",$Gguf,"--ctx-size","$ctx","--flash-attn","on","--cache-type-k","q8_0","--cache-type-v","q8_0",
  "--n-gpu-layers","99","--host","127.0.0.1","--port","8080","--jinja","--reasoning-format","none","-np","1")
# Where the model sits: free the cards, read them idle, decide, start the server (and go back to both
# cards if it does not come up on the one card auto picked).
$nAns = 0; $nErr = 0; $nGone = 0   # for the ALL DONE line (2.5.u)
$P = New-BenchLcppPlacement -Model $Model -Gguf $Gguf -Requested $Devices -Ctx $ctx -SrvExe $srv -SrvArgs $a -BenchDir $bench -Log ${function:Log} -What "retrunc" -Polls 240
$null = Enter-BenchLcppPlacement $P
if (-not $P.up){ Log "retrunc SERVER_FAILED (see lcpp_err.log)"; "SERVER_FAILED"; return }
$rel = try { Split-Path (Split-Path $srv -Parent) -Leaf } catch { "?" }
foreach ($id in $work) {
  $t=$tmap[$id]
  # temperature 0.2 / top_p 0.9 / top_k 40, as every llama.cpp runner pins them (New-LcppBody)
  $bh = New-LcppBody -Prompt $t.prompt -MaxTokens $maxTok
  $body = ConvertTo-BenchAsciiJson ($bh | ConvertTo-Json -Depth 6)   # ASCII on the wire (2.4.a)
  $discarded = $null
  for ($attempt=1; $attempt -le 2; $attempt++) {
    # the budget and where the server was started are on record in every row
    $meta = New-BenchLcppMeta -P $P -Release $rel -NumPredict $bh.max_tokens -Sent (Read-BenchSent $bh)
    $meta["retrunc"] = $true; $meta["timeout_s"] = $TimeoutSec
    # this row replaces an attempt the auto fallback threw away: the row itself says so
    if ($null -ne $discarded) { $meta["discarded_attempt"] = $discarded }
    $rec=[ordered]@{tier="reason3_big";model=$Model;test_id=$id;ok_http=$false;tok_s=0;eval_count=0;total_s=0;num_ctx=$ctx;response="";meta=$meta}
    $r = $null; $callErr = $null; $resp = $null; $timedOut = $false
    try {
      $r=Invoke-RestMethod -Uri "http://127.0.0.1:8080/v1/chat/completions" -Method Post -Body $body -ContentType "application/json" -TimeoutSec $TimeoutSec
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
      # The answer goes into the record first; extraction and the derived numbers come after it, each on
      # its own, so an exception there cannot turn a delivered answer into an ERROR row.
      $rec.ok_http=$true; $rec.response=$resp; $rec.eval_count=$r.usage.completion_tokens
      try { $rec.response=(Strip-Think $resp) } catch {}
      try { if ($r.timings){ if($r.timings.predicted_per_second){$rec.tok_s=[math]::Round($r.timings.predicted_per_second,1)}; $rec.total_s=[math]::Round((($r.timings.prompt_ms+$r.timings.predicted_ms)/1000),1) } } catch {}
      # done_reason ("stop" / "length" as the server reported it), the prompt tokens it counted, and -
      # for a reply without a token count and without a finish reason - reply_cut
      $am = Get-BenchLcppAfterCall -Reply $r -Text ([string]$resp)
      foreach ($k in @($am.Keys)) { $meta[$k] = $am[$k] }
    }
    if (-not $meta.Contains("done_reason")) { $meta["done_reason"] = "" }   # a failed call: no reply, no reason
    # the server died on the one card auto picked: back to both cards, this cell once more
    $fb = Invoke-BenchLcppFallback -P $P -Rec $rec -CallErr $callErr -TimedOut $timedOut -TestId $id -Meta $meta
    if (($null -ne $fb) -and $fb.repeat) { $discarded = $fb.note; continue }
    break
  }
  # the row is written before anything is logged
  if (-not (Add-BenchRow $resF $rec)) { Log ("ROW NOT WRITTEN !! {0} - {1} could not be opened; the row is in {1}.unwritten" -f $id, (Split-Path $resF -Leaf)) }
  if (Test-RowUsable $rec) { $nAns++ } else { $nErr++ }
  if ($meta.Contains("reply_cut")) { Log ("INCOMPLETE REPLY {0}: HTTP 200 without a token count; reply_cut={1}; stored as the cell's row" -f $id, $meta["reply_cut"]) }
  if ($null -ne $callErr) { Log ("BIG ERR {0}: {1}" -f $id,$callErr) }
  Log ("BIG {0} {1} ctx={2} tok/s={3} evtok={4}" -f $Model,$id,$ctx,$rec.tok_s,$rec.eval_count)
}
# free VRAM before signalling ALL DONE (parity with the other runners) - this runner used to leave the
# whole model resident, so whatever ran next started on an occupied GPU.
$vfin = Reset-BenchLcpp $P
Log (Format-BenchVramFreed $vfin)
Log ("ALL DONE retrunc {0} - {1} cell(s) retried: {2} answered, {3} failed calls (informational rows; a failed call is tried again by the next run)" -f $Model, ($nAns + $nErr), $nAns, $nErr)
