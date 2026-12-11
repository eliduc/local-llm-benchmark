# Detached sequential driver: run all applicable suites for ONE queued model, then mark done.
# Launched detached so the run survives the orchestrator's SSH session ending. Resumable:
# each underlying runner skips (model,test) cells already recorded, so re-launch is safe.
# Usage:  driver_drain.ps1 -Model <tag> -Suites coding,text,reason
param(
  [Parameter(Mandatory=$true)][string]$Model,
  [string]$Suites = "coding,text,reason"
)
$bench = Join-Path $HOME "bench"
Set-Location $bench
$slug = ($Model -replace '[^A-Za-z0-9]','_')
$flag = Join-Path $bench ("driver_done_" + $slug + ".flag")
$dlog = Join-Path $bench ("driver_" + $slug + ".log")
Remove-Item $flag -ErrorAction SilentlyContinue
function D($m){ Add-Content $dlog ("[{0}] {1}" -f (Get-Date -Format s), $m) -Encoding utf8 }
$set = @{}; foreach ($s in ($Suites -split ',')) { if ($s.Trim()) { $set[$s.Trim().ToLowerInvariant()] = $true } }
D ("START model=" + $Model + " suites=" + $Suites)
# A suite name this driver does not know ran nothing and was checked by nothing, so a typo ("reasoning"
# for "reason") ended in ALL DONE (external audit 2.5.z, 2026-12-11). Refused before anything runs.
$unknown = @($set.Keys | Where-Object { @("coding", "text", "reason") -notcontains $_ })
if ($unknown.Count -or ($set.Count -eq 0)) {
  $why = $(if ($set.Count -eq 0) { "no suite named" } else { "unknown suite(s): " + ($unknown -join ", ") + " - known: coding, text, reason" })
  Set-Content $flag ("error " + $why) -Encoding utf8
  D ("DRIVER ERROR: " + $why + " (nothing was run)")
  return
}
# GPU lock at the launch point. The driver does NOT take the lock itself (the orchestrator holds it
# around detached launches, see LOCKING.md), but it does record itself as the lock's OWNER ("adopt"):
# bench_lock.ps1 does not reclaim a lock whose owner process is alive before the lock is 168 h old (its
# last resort; until 2026-12-11 this comment said "never" - external audit 2.5.t3), so a drain that runs for a day, or
# a request that is silent for an hour, can no longer be mistaken for a dead holder (audit #16).
# The answer is logged, so an unguarded manual launch is visible in the driver log instead of silently
# colliding: "LOCK ADOPTED ..." or "LOCKED: ..." when the lock is held, "UNLOCKED ..." when it is not.
# The match must be anchored: a plain -match "LOCKED" is TRUE for "UNLOCKED" (substring).
$lk = ""
try { $lk = (& (Join-Path $bench "bench_lock.ps1") -Action adopt -OwnerPid $PID -Owner ("driver_drain.ps1 " + $Model)) -join " " } catch { $lk = "" }
# a bench_lock.ps1 older than 2026-12-05 has no "adopt": fall back to what the driver always did
if (-not $lk) { try { $lk = (& (Join-Path $bench "bench_lock.ps1") -Action status) -join " " } catch { $lk = "status-check-failed" } }
D ("lock: " + $lk)
if ($lk -match '^\s*UNLOCKED') { D "WARNING: GPU lock NOT held at launch - concurrent run risk" }
try {
  if ($set["coding"])    { D "coding start";  & (Join-Path $bench "bench_new_model.ps1")  -Model $Model; D "coding end" }
  if ($set["text"])      { D "text start";    & (Join-Path $bench "bench_new_text.ps1")   -Model $Model; D "text end" }
  # The retry of capped reasoning cells is limited to THIS model (-Only ... -Exact). Without a filter
  # the sweep retried every outstanding capped cell of every model ever benchmarked and pulled the
  # weights of each one that is no longer on the box. The retry rows are informational (since
  # 2026-12-05 scoring.py never folds them into a score), so they are not worth that.
  if ($set["reason"])    { D "reason start";  & (Join-Path $bench "bench_new_reason.ps1") -Model $Model; D "reason end"
                           D "retrunc start"; & (Join-Path $bench "runbench_retrunc.ps1") -Only $Model -Exact; D "retrunc end" }
  # Verify each selected suite actually COMPLETED before writing the 'done' flag.
  # Count the model's DISTINCT successful cells (ok_http=true AND response not starting with 'ERROR:')
  # in each suite's results file and require it to equal the suite's test count. This catches per-cell
  # HTTP failures (which the runners log 'ALL DONE' through regardless) and is immune to stale historical
  # markers. Note: runbench_retrunc.ps1 swallows its own per-request errors and logs its own
  # 'ALL DONE retrunc', so a retrunc failure does NOT reach the outer catch and does NOT fail this
  # check - that is by design (a base ok_http response = a completed cell; a retry row is
  # informational and never part of the score). The count below is over all tiers; the retry
  # runners pick only cells whose base row is an answer, so a retry row does not stand in for a
  # missing base cell.
  # A tests file that is missing, cannot be read or names no test is an error, not a suite of 0 tests
  # that is complete with 0 rows (external audit 2.5.z, 2026-12-11); it is read as UTF-8, as the runners
  # read it. Ids, model and the ERROR marker are compared exactly, as every reader compares them.
  function Suite-TestIds($files) {
    $ids = New-Object System.Collections.Hashtable ([StringComparer]::Ordinal)
    foreach ($tf in $files) { $p = Join-Path $bench $tf
      if (-not (Test-Path $p)) { throw ("tests file " + $tf + " is missing") }
      foreach ($t in (Get-Content $p -Raw -Encoding UTF8 | ConvertFrom-Json).tests) { if ($null -ne $t) { $ids[[string]$t.id] = $true } } }
    if ($ids.Count -eq 0) { throw ("tests file(s) " + ($files -join ", ") + " name no test") }
    return $ids
  }
  function Count-Ok($resFile, $model, $ids) {
    $seen = New-Object System.Collections.Hashtable ([StringComparer]::Ordinal)
    if (Test-Path $resFile) {
      foreach ($ln in (Get-Content $resFile -Encoding UTF8)) { if ($ln.Trim()) { try {
        $o = $ln | ConvertFrom-Json
        $answer = (($o.ok_http -eq $true) -and (-not ([string]$o.response).StartsWith("ERROR:", [StringComparison]::Ordinal)))
        if (([string]$o.model -ceq $model) -and $answer -and $ids.ContainsKey([string]$o.test_id)) { $seen[[string]$o.test_id] = $true }
      } catch {} } }
    }
    return $seen.Count
  }
  $miss = @()
  if ($set["coding"]) { $ids = Suite-TestIds @("tests_all.json","tests_longctx.json"); $n = Count-Ok (Join-Path $bench "results_new.jsonl")     $Model $ids; if ($n -lt $ids.Count) { $miss += ("coding " + $n + "/" + $ids.Count) } }
  if ($set["text"])   { $ids = Suite-TestIds @("tests_text.json");                      $n = Count-Ok (Join-Path $bench "results_text.jsonl")    $Model $ids; if ($n -lt $ids.Count) { $miss += ("text "   + $n + "/" + $ids.Count) } }
  if ($set["reason"]) { $ids = Suite-TestIds @("tests_reason3.json");                   $n = Count-Ok (Join-Path $bench "results_reason3.jsonl") $Model $ids; if ($n -lt $ids.Count) { $miss += ("reason " + $n + "/" + $ids.Count) } }
  if ($miss.Count -eq 0) {
    Set-Content $flag ("done " + (Get-Date -Format s)) -Encoding utf8
    D "ALL DONE"
  } else {
    Set-Content $flag ("error incomplete: " + ($miss -join "; ")) -Encoding utf8
    D ("DRIVER INCOMPLETE: " + ($miss -join "; "))
  }
} catch {
  Set-Content $flag ("error " + $_.Exception.Message) -Encoding utf8
  D ("DRIVER ERROR: " + $_.Exception.Message)
}
