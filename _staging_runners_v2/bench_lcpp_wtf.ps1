# Benchmark ONE model on ONLY the WTF-2026 ceiling tasks (tests_wtf.json) via standalone llama.cpp -
# those of them that the file does not mark as annulled (see "An annulled task is NOT SENT" below).
# llama.cpp counterpart of bench_wtf.ps1, for models the installed Ollama cannot run (e.g. Muse-Glimmer).
# Envelope, identical in bench_wtf.ps1: context 150000, at most 100000 generated tokens, 2400 s per
# request, temperature 0.2 (plus top_p 0.9 / top_k 40, which every llama.cpp runner pins). tier="new",
# appended to results_new.jsonl so master_table.py picks the wtf_* columns up unchanged. Each row
# records the envelope in meta (num_ctx, num_predict, timeout_s). -Ctx below 150000 (a model that
# does not load at that size) is a departure from the envelope and shows as such in meta.num_ctx.
# The two limits meet at about 42 tok/s: a slower model that keeps generating hits the 2400 s first,
# and that call is an ERROR row (run again by the next invocation), not a row cut at the token cap.
# (With the 5400 s this runner allowed until 2026-12-05, a model between about 19 and 42 tok/s would
# have reached the token cap instead. The five llama.cpp WTF rows in the corpus took at most 1835 s.)
# Resumable: a cell that already has an answer row is skipped; failed calls are run again.
# Only run this for models that land in the coding Top-5.
# Usage: bench_lcpp_wtf.ps1 -Model <label> -Gguf <first-shard.gguf>
param(
  [Parameter(Mandatory=$true)][string]$Model,
  [Parameter(Mandatory=$true)][string]$Gguf,
  [int]$Ctx = 150000,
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
$ErrorActionPreference = "Continue"
$Devices = (($Devices.Trim() -replace '[\s,;]+', ',').Trim(',')).ToLowerInvariant()

# ONE WTF envelope for both engines (external audit 2026-12-05, #13). Until then bench_wtf.ps1 sent
# num_predict 150000 with a 2400 s timeout while this runner sent max_tokens 100000 with 5400 s - and
# its header called that "the same envelope". Both now use the stricter value of each pair. Nothing in
# the corpus needed more: the 10 passing WTF cells used at most 96456 tokens and 1907 s, and the five
# llama.cpp WTF rows took at most 1835 s. The next line must stay identical in both WTF runners;
# selftest_aux_runners.ps1 compares them and the requests they send.
$WtfCtx = 150000; $WtfMaxTok = 100000; $WtfTimeoutSec = 2400

$bench = Join-Path $HOME "bench"
$srv   = (Get-Content (Join-Path $bench "llamacpp_path.txt") -Raw).Trim()
$resF  = Join-Path $bench "results_new.jsonl"
$logF  = Join-Path $bench "run_wtf.log"
$statF = Join-Path $bench "status_wtf.json"
function Log($m){ Add-Content $logF ("[{0}] {1}" -f (Get-Date -Format HH:mm:ss),$m) -Encoding utf8 }
function Flush($s){ ($s|ConvertTo-Json -Compress)|Set-Content $statF -Encoding utf8 }

# Provenance metadata and the placement logic every runner shares. This runner starts and stops model
# servers through it, so a missing or older copy is refused BEFORE the stand is touched, exactly as the
# base runners do.
try { . (Join-Path $bench "repro_meta.ps1") } catch {}
if (-not ($script:ReproMetaVersion -ge 9)) { Log "REPRO_META_STALE: bench\repro_meta.ps1 is missing or older than this runner needs - aborting (no rows written)"; return }
if ($Devices -ne "auto" -and $Devices -notmatch '^\d+(,\d+)*$') { Log "BAD_DEVICES '$Devices' - must be auto or a list like 0,1; aborting (no rows written)"; return }
# Multi-channel answer format (to=self analysis + final to=user channel) - keep only the final channel,
# otherwise format-strict graders see the analysis + special tokens. See bench_lcpp_suite.ps1 for the full note.
function Final-Channel([string]$r){
  if ([string]::IsNullOrEmpty($r)) { return $r }
  $m = [regex]::Matches($r, 'to=user<\|message\|>(.*?)(?:<\|eot\|>|<\|eom\|>|$)', 'Singleline')
  if ($m.Count -gt 0) { return $m[$m.Count-1].Groups[1].Value.Trim() }
  $m = [regex]::Matches($r, '<\|message\|>(.*?)(?:<\|eot\|>|<\|eom\|>|$)', 'Singleline')
  if ($m.Count -gt 0) { return $m[$m.Count-1].Groups[1].Value.Trim() }
  return $r
}
function Strip-Think([string]$r){
  if ([string]::IsNullOrEmpty($r)) { return $r }
  $s = [regex]::Replace($r, '<think>.*?</think>', '', 'Singleline, IgnoreCase').Trim()
  if ([string]::IsNullOrWhiteSpace($s)) { return $r }
  return $s
}
# Same completion test as bench_wtf.ps1: this model's distinct WTF cells that have a usable row. This
# runner had no such test at all - it said ALL DONE even when every request had failed.
# "Usable" is the resume's own test (Test-RowUsable, below), so the two cannot disagree: a cell named
# here as having no answer is exactly a cell the next invocation runs. An answer row that holds
# nothing scoring.py accepts as an answer (no text) is named in a line of its own,
# EMPTY ANSWER; the call succeeded, so it is not run again - purge the rows to re-run them.
function Assert-Rows([string]$resFile, [string]$model, $ids, [string]$suiteName){
  $seen = @{}; $full = @{}
  if (Test-Path $resFile) {
    foreach ($ln in (Get-Content $resFile -Encoding UTF8)) {
      if (-not $ln.Trim()) { continue }
      try { $o = $ln | ConvertFrom-Json } catch { continue }
      if ($o.model -ne $model) { continue }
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

if (-not (Test-Path $srv))  { Log "LCPP_MISSING"; return }
if (-not (Test-Path $Gguf)) { Log "GGUF_MISSING $Gguf"; return }

$tmap=@{}; $order=@()
# A file that is not there or is not JSON leaves the list empty, and the run says so right below
# (TESTS_MISSING). The read is caught here: a text that is not JSON is a terminating error, which under
# a caller that catches errors ended this script before it had written that line to its log.
$tdoc = $null
try { $tdoc = Get-Content (Join-Path $bench "tests_wtf.json") -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json -ErrorAction Stop } catch { $tdoc = $null }
foreach ($t in @($tdoc.tests)) { if ($null -ne $t) { $tmap[$t.id]=$t; $order+=$t.id } }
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

# resume: skip a cell only if a row holds an ANSWER for it (the call succeeded and the text is not this
# runner's own "ERROR: ..." marker); failed calls are run again. Same rule as bench_wtf.ps1.
function Test-RowUsable($o){ return (($o.ok_http -eq $true) -and ($o.response -notlike 'ERROR:*')) }
$done=@{}
if (Test-Path $resF) { foreach ($ln in (Get-Content $resF -Encoding UTF8)) { if ($ln.Trim()) { try { $o=$ln|ConvertFrom-Json; if (Test-RowUsable $o) { $done["$($o.model)|$($o.test_id)"]=$true } } catch {} } } }

# GPU lock (audit #16): record this process as the owner of the lock it runs under. One request below
# may take 40 minutes without a single log line; bench_lock.ps1 never reclaims a lock whose owner is
# alive. Nothing is taken or released here - the orchestrator does that (LOCKING.md).
Log (Register-BenchLockOwner $bench ("bench_lcpp_wtf.ps1 " + $Model))

$T0=Get-Date
$srvArgs=@("-m",$Gguf,"--ctx-size","$Ctx","--flash-attn","on","--cache-type-k","q8_0","--cache-type-v","q8_0",
  "--n-gpu-layers","99","--host","127.0.0.1","--port","8080","--jinja","--reasoning-format","none","-np","1")
# Where the model sits: free the cards, read them idle, decide, start the server (and go back to both
# cards if it does not come up on the one card auto picked).
$P = New-BenchLcppPlacement -Model $Model -Gguf $Gguf -Requested $Devices -Ctx $Ctx -SrvExe $srv -SrvArgs $srvArgs -BenchDir $bench -Log ${function:Log} -What "suite=wtf" -Polls 300
Log "WTF server starting ctx=$Ctx model=$Model  envelope: max_tokens=$WtfMaxTok timeout=${WtfTimeoutSec}s"
if ($Ctx -ne $WtfCtx) { Log "NOTE: -Ctx $Ctx differs from the shared WTF envelope ($WtfCtx); rows record it in meta.num_ctx" }
Flush ([ordered]@{phase="loading";model=$Model;suite="wtf";updated=(Get-Date -Format HH:mm:ss)})
$null = Enter-BenchLcppPlacement $P
if (-not $P.up){ Log "SERVER_FAILED (likely OOM at ctx=$Ctx; see lcpp_err.log)"; Flush ([ordered]@{phase="error";op="server failed"}); return }

$rel = try { Split-Path (Split-Path $srv -Parent) -Leaf } catch { "?" }
$n=0; $tot=$order.Count
foreach ($id in $order) {
  $n++
  if ($done["$Model|$id"]) { Log "skip (done) $id"; continue }
  $t=$tmap[$id]
  Flush ([ordered]@{phase="test";model=$Model;suite="wtf";test_id=$id;idx=$n;total=$tot;vram=$P.smi;updated=(Get-Date -Format HH:mm:ss)})
  # temperature 0.2 / top_p 0.9 / top_k 40, as every llama.cpp runner pins them (New-LcppBody)
  $bh = New-LcppBody -Prompt $t.prompt -MaxTokens $WtfMaxTok
  $body = $bh | ConvertTo-Json -Depth 6
  $discarded = $null
  for ($attempt=1; $attempt -le 2; $attempt++) {
    # the envelope and where the server was started are on record in every row
    $meta = New-BenchLcppMeta -P $P -Release $rel -NumPredict $bh.max_tokens -Sent (Read-BenchSent $bh)
    $meta["timeout_s"] = $WtfTimeoutSec
    # this row replaces an attempt the auto fallback threw away: the row itself says so
    if ($null -ne $discarded) { $meta["discarded_attempt"] = $discarded }
    $rec=[ordered]@{tier="new";model=$Model;test_id=$id;ok_http=$false;tok_s=0;eval_count=0;total_s=0;vram=$P.smi;response="";meta=$meta}
    $r = $null; $callErr = $null; $resp = $null; $timedOut = $false
    try {
      $r=Invoke-RestMethod -Uri "http://127.0.0.1:8080/v1/chat/completions" -Method Post -Body $body -ContentType "application/json" -TimeoutSec $WtfTimeoutSec
      $msg=$r.choices[0].message   # a reply without choices is a failed call, not an answer
      $resp = if ($msg.content -and $msg.reasoning_content) { [string]$msg.reasoning_content + [string]$msg.content } elseif ($msg.content) { $msg.content } else { $msg.reasoning_content }
    } catch { $callErr = [string]$_.Exception.Message; $timedOut = Test-BenchTimeout $_ }
    if ($null -ne $callErr) { $rec.response="ERROR: "+$callErr }
    else {
      # The answer goes into the record first; extraction and the derived numbers come after it, each on
      # its own, so an exception there cannot turn a delivered answer into an ERROR row.
      $rec.ok_http=$true; $rec.response=$resp; $rec.eval_count=$r.usage.completion_tokens
      try { $rec.response=(Strip-Think (Final-Channel $resp)) } catch {}
      try { if ($r.timings){ if($r.timings.predicted_per_second){$rec.tok_s=[math]::Round($r.timings.predicted_per_second,1)}; $rec.total_s=[math]::Round((($r.timings.prompt_ms+$r.timings.predicted_ms)/1000),1) } } catch {}
      # done_reason ("stop" / "length" as the server reported it), the prompt tokens it counted, and -
      # for a reply without a token count and without a finish reason - reply_cut
      $am = Get-BenchLcppAfterCall -Reply $r -Text ([string]$resp)
      foreach ($k in @($am.Keys)) { $meta[$k] = $am[$k] }
    }
    if (-not $meta.Contains("done_reason")) { $meta["done_reason"] = "" }   # a failed call: no reply, no reason
    # the server died on the one card auto picked: back to both cards, this cell once more
    $fb = Invoke-BenchLcppFallback -P $P -Rec $rec -CallErr $callErr -TimedOut $timedOut -TestId $id
    if (($null -ne $fb) -and $fb.repeat) { $discarded = $fb.note; continue }
    break
  }
  # the row is written before anything is logged
  if (-not (Add-BenchRow $resF $rec)) { Log ("ROW NOT WRITTEN !! {0} - {1} could not be opened; the row is in {1}.unwritten" -f $id, (Split-Path $resF -Leaf)) }
  if ($meta.Contains("reply_cut")) { Log ("INCOMPLETE REPLY {0}: HTTP 200 without a token count; reply_cut={1}; stored as the cell's row" -f $id, $meta["reply_cut"]) }
  if ($null -ne $callErr) { Log ("gen ERR {0}: {1}" -f $id,$callErr) }
  Log ("[{0}/{1}] {2} {3} tok/s={4} evtok={5}" -f $n,$tot,$Model,$id,$rec.tok_s,$rec.eval_count)
}
Flush ([ordered]@{phase="done";model=$Model;suite="wtf";total=$tot;elapsed_min=[math]::Round(((Get-Date)-$T0).TotalMinutes,1);updated=(Get-Date -Format HH:mm:ss)})
# free VRAM before signalling ALL DONE (parity with the other runners)
$vfin = Reset-BenchLcpp $P
Log (Format-BenchVramFreed $vfin)
if (-not (Assert-Rows $resF $Model $tsend "bench_lcpp_wtf")) { return }
Log ("ALL DONE wtf {0}" -f $Model)
