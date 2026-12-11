# Exclusive GPU-run lock for the bench box (one benchmark at a time).
# Usage:  powershell -NoProfile -ExecutionPolicy Bypass -File bench/bench_lock.ps1 -Action acquire|release|status|adopt
#
# The lock is the file bench\.bench.lock. Besides the time it was taken it records its OWNER: the
# long-lived process that keeps the GPUs busy (a runner, driver_drain.ps1, a chain script) - never the
# one-shot helper that merely calls this script and exits a second later.
#   held <time acquired>
#   pid=<owner process id>
#   pstart=<start time of that process; a recycled pid with another start time is not the owner>
#   pname=<name of that process; a recycled pid under another name is not the owner either>
#   owner=<label>
#
# acquire  exit 0 + "LOCK ACQUIRED", or exit 1 + "LOCK BUSY (...)". Lock calls are serialised through
#          bench\.bench.lock.guard, so of several callers arriving together exactly one wins.
#          An existing lock is reclaimed only in these cases:
#          1. Its owner process is ALIVE -> never, whatever the logs say and however long it has been
#             held. (Until 2026-12-05 a lock was reclaimed after 30 quiet minutes or after 6 hours.
#             Both were wrong for a live holder: one WTF / retrunc request can run 40-120 minutes
#             without a single log line, and a drain has held the lock for more than 24 hours.)
#             Last resort only: a lock nobody has taken or adopted for -MaxAgeHours (default 168 =
#             7 days) is reclaimed even then, so a hung owner cannot block the box for ever.
#             "Alive" = a process with the recorded pid exists and is the recorded one: same name,
#             same start time. A start time cannot always be read - not for a process of another
#             account or session (from a non-elevated session on a desktop that was 218 of 585
#             processes). Then pid and name decide, and the answer says "not verified": that errs
#             towards BUSY, because taking the lock from a live run is the worse mistake. If such
#             a lock is in fact dead, release it by hand.
#          2. No live owner (the recorded process has exited, or none was recorded). The GPUs may
#             still be in use - an orchestrator between two launches, a runner that does not
#             register - so the lock is reclaimed only after BOTH the lock file and the benchmark
#             logs have been untouched for more than -QuietMin minutes (or after -MaxAgeHours).
#             -QuietMin default 45: what protects a lock in the gaps where NO runner is alive - an
#             orchestrator between two launches, a runner being started. Since 2026-12-06 every
#             runner of this set registers itself with "adopt" before it touches the stand (the base
#             runners bench_new_model / _text / _reason and bench_lcpp_suite, bench_v2, bench_wtf,
#             bench_lcpp_wtf, the four retrunc runners, driver_drain.ps1), so while one of them runs,
#             case 1 applies and the quiet period is not what stands between it and a second run.
#             For anything that uses the GPUs WITHOUT registering (an older copy of a runner, some
#             other tool) the quiet period is all there is, and it is NOT known to cover
#             a model pull, which may take up to 12 hours ($script:BenchPullTimeoutSec in
#             repro_meta.ps1 since 2026-12-11; an older runner's pull had no real limit); whether
#             any log moves during a pull or a long generation has not been verified on the box.
#             "Benchmark logs" = bench\*.log except -IgnoreLogs: the public site's server writes
#             serve_site.log whenever a visitor's request fails, which says nothing about the GPUs
#             and could keep a dead holder looking alive. A BUSY answer names the log that was
#             active: if that is not a benchmark's log, add it to -IgnoreLogs - while it keeps
#             changing, a dead lock is not reclaimed before -MaxAgeHours. The list given REPLACES
#             the default, so repeat the two default patterns; one comma-separated string is fine:
#               -IgnoreLogs "serve_site*.log,cf_watchdog*.log,other_tool.log"
#          Who becomes the owner at acquire: -OwnerPid if given; else the calling process when this
#          script is called from another script file (a chain that takes the lock itself); else
#          nobody yet (a one-shot "powershell -File bench_lock.ps1 -Action acquire" over ssh) - the
#          runner started next registers with "adopt".
#          Fails closed: an argument this script does not know (a mistyped -QuietMin, say) or an
#          internal error gives "LOCK BUSY (...)" and exit 1 with the lock left as it is. There is
#          no path to exit 0 without "LOCK ACQUIRED".
# adopt    a runner started under a lock taken by somebody else records itself as the owner:
#          bench_lock.ps1 -Action adopt -OwnerPid $PID -Owner "<what is running>". Does nothing if
#          the lock is not held (prints "UNLOCKED ...") or if its recorded owner is still alive (a
#          live owner is never displaced; the owner itself adopting again renews the file's stamp).
#          Since 2026-12-11 (external audit 2.3.1a / 2.3.2 / x3-B) it writes only under the guard
#          (waits -GuardWaitSec, 60 s; without it: "LOCKED: not adopted - ... nothing was written") and
#          only into the existing file, so a release in between cannot leave a lock behind. Always
#          exit 0; the answer is in the text.
# release  removes the lock unconditionally: exit 0 + "LOCK RELEASED". Should the file refuse to go
#          away, the answer is "LOCK NOT RELEASED (...)" and exit 1 instead of a false RELEASED.
#          Takes the guard first (since 2026-12-11); after -GuardWaitSec without it, releases anyway
#          and says so in a "NOTE:" line before the answer.
# status   "LOCKED: ..." with owner, age and log activity, or "UNLOCKED". Always exit 0.
param(
  [ValidateSet('acquire','release','status','adopt')][string]$Action = 'status',
  [int]$QuietMin = 45,
  [int]$OwnerPid = 0,
  [string]$Owner = '',
  [int]$MaxAgeHours = 168,
  [string[]]$IgnoreLogs = @('serve_site*.log', 'cf_watchdog*.log'),
  # how long adopt and release wait for the guard of another call (acquire: 15 s); a parameter so that
  # the selftest can hold the guard and see what happens when it cannot be had
  [int]$GuardWaitSec = 60
)
# No [CmdletBinding()] on purpose: with it a mistyped parameter name ends the script before it can give
# any answer line. Without it the unknown words land here, and acquire refuses to act on them (below) -
# until 2026-12-05 "-QuiteMin 1" was silently ignored and the default rule applied.
$unknownArgs = @($args)
# "powershell -File bench_lock.ps1 -IgnoreLogs a*.log,b*.log" hands the list over as ONE string (only a
# call from inside PowerShell passes an array). Taken as one pattern it matches no file - and it has
# replaced the default patterns, so the site's log would count as benchmark activity again without a
# word. Hence every element is split on commas.
$IgnoreLogs = @($IgnoreLogs | ForEach-Object { ([string]$_) -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })
$bench = Join-Path $HOME 'bench'
$lock  = Join-Path $bench '.bench.lock'
# Path of the script file this call came from; empty for "powershell -File bench_lock.ps1" and for a
# command typed at a prompt or sent over ssh. Must be read here, at script level.
$callerScript = [string]$MyInvocation.PSCommandPath

# Process lookups go through .NET, not Get-Process: the answer decides whether a lock may be taken
# away, so it must not depend on a cmdlet that a caller or a test harness can shadow.
# A process that exists but may not be queried from this session (HasExited comes back empty, not
# true) is returned as well: it is running, only its identity is harder to check - see Get-OwnerState.
function Get-LockProc([int]$Id) {
  if ($Id -le 0) { return $null }
  try {
    $p = [System.Diagnostics.Process]::GetProcessById($Id)
    if ($p.HasExited) { return $null }
    return $p
  } catch { return $null }
}
# Start time as a round-trip UTC string; "" when it cannot be read (a process of another account).
function Get-LockProcStart($Proc) {
  try { $t = $Proc.StartTime; if ($t) { return ([datetime]$t).ToUniversalTime().ToString('o') } } catch {}
  return ''
}
# Process name; readable for every process, whatever its account (it comes with the process list).
function Get-LockProcName($Proc) {
  try { return ([string]$Proc.ProcessName).Trim() } catch { return '' }
}
function Read-LockFile {
  $info = @{ held = ''; opid = 0; pstart = ''; pname = ''; owner = ''; raw = '' }
  $raw = ''
  try { $raw = [System.IO.File]::ReadAllText($lock) } catch { $raw = '' }
  $info.raw = (($raw -split "`r?`n" | Where-Object { $_.Trim() }) -join ' | ')
  foreach ($ln in ($raw -split "`r?`n")) {
    if     ($ln -match '^held\s+(.+)$')  { $info.held   = $Matches[1].Trim() }
    # TryParse, not a cast: digits that do not fit an Int32 (a damaged file) used to throw here, and
    # the script then ended with exit code 0 and no answer at all. Such a line is no owner record.
    elseif ($ln -match '^pid=(\d+)\s*$') { $n = 0; if ([int]::TryParse($Matches[1], [ref]$n)) { $info.opid = $n } }
    elseif ($ln -match '^pstart=(.*)$')  { $info.pstart = $Matches[1].Trim() }
    elseif ($ln -match '^pname=(.*)$')   { $info.pname  = $Matches[1].Trim() }
    elseif ($ln -match '^owner=(.*)$')   { $info.owner  = $Matches[1].Trim() }
  }
  return $info
}
# 'alive' - the recorded owner process exists (same pid, same name, same start time)
# 'dead'  - an owner was recorded and is gone (or its pid now belongs to another process)
# 'none'  - no owner recorded (lock taken by a one-shot call, or written by the pre-2026-12 script)
# $script:ownerNote says, for 'alive', when that could not be fully verified; it goes into the answer.
$script:ownerNote = ''
function Get-OwnerState($Info) {
  $script:ownerNote = ''
  if ($Info.opid -le 0) { return 'none' }
  $p = Get-LockProc $Info.opid
  if (-not $p) { return 'dead' }
  # The name first: it needs no access rights, so it exposes a recycled pid even where nothing else
  # about the process can be read (the pid of a dead runner now carried by a service, say).
  $name = Get-LockProcName $p
  if ($Info.pname -and $name -and ($Info.pname -ne $name)) { return 'dead' }
  $now = Get-LockProcStart $p
  $why = ''
  if (-not $Info.pstart) { $why = 'was not recorded' }
  elseif (-not $now)     { $why = 'cannot be read from this session' }
  else {
    try {
      $style = [System.Globalization.DateTimeStyles]::RoundtripKind
      $a = [datetime]::Parse($Info.pstart, [System.Globalization.CultureInfo]::InvariantCulture, $style)
      $b = [datetime]::Parse($now, [System.Globalization.CultureInfo]::InvariantCulture, $style)
      if ([math]::Abs(($a - $b).TotalSeconds) -gt 2) { return 'dead' }
      return 'alive'
    } catch { $why = 'is not a readable time' }
  }
  # Not verified by start time: the pid (and the name, if recorded) decide. That errs towards BUSY.
  $script:ownerNote = "not verified: its start time {0}, only the pid{1}" -f $why, $(if ($Info.pname) { ' and name match' } else { ' matches' })
  return 'alive'
}
# Minutes since the freshest benchmark log changed, and which file that was. In UTC, as the lock's own
# age is: until 2026-12-11 this was local time, and in the hour after the clocks go back a log written
# a minute ago read as 61 minutes quiet (external audit 2.3.3).
function Get-LogQuiet {
  $fresh = $null
  foreach ($f in @(Get-ChildItem -Path (Join-Path $bench '*.log') -ErrorAction SilentlyContinue)) {
    $skip = $false
    foreach ($pat in $IgnoreLogs) { if ($pat -and ($f.Name -like $pat)) { $skip = $true } }
    if ($skip) { continue }
    if (($null -eq $fresh) -or ($f.LastWriteTimeUtc -gt $fresh.LastWriteTimeUtc)) { $fresh = $f }
  }
  if ($null -eq $fresh) { return @{ min = 99999; name = 'no log file' } }
  return @{ min = ([DateTime]::UtcNow - $fresh.LastWriteTimeUtc).TotalMinutes; name = $fresh.Name }
}
# Rewrites the lock file IN PLACE, or returns $false when there is no lock file to rewrite. adopt never
# creates a lock (LOCKING.md); until 2026-12-11 it wrote with WriteAllText, which creates the file when a
# release has removed it a moment before - a lock nobody holds (external audit 2.3.1a). FileMode.Open
# fails on a missing file instead.
function Set-LockText([string]$Text) {
  $fs = $null
  try { $fs = [System.IO.File]::Open($lock, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None) }
  catch [System.IO.FileNotFoundException] { return $false }
  catch [System.IO.DirectoryNotFoundException] { return $false }
  try { $bytes = (New-Object System.Text.UTF8Encoding($false)).GetBytes($Text); $fs.SetLength(0); $fs.Write($bytes, 0, $bytes.Length) } finally { $fs.Close() }
  return $true
}
# When the lock was taken or adopted (its last write, UTC); $null if the file is no longer there -
# the holder may release it between our Test-Path and this call, and that must not raise an error.
function Get-LockStamp {
  try { if ([System.IO.File]::Exists($lock)) { return [System.IO.File]::GetLastWriteTimeUtc($lock) } } catch {}
  return $null   # the lock is gone
}
# One acquire / adopt at a time. Both read the lock, decide, and write it in several steps; two callers
# interleaving those steps can each conclude "mine". Measured with six callers reclaiming one stale
# lock at the same moment: the pre-2026-12-05 script let 2 to 4 of them report LOCK ACQUIRED. The
# guard is a file next to the lock, opened for exclusive access: it needs nothing but the directory
# the lock lives in, works across logon sessions, and Windows lets go of it when this call ends or
# the process dies. Returns the open handle, or $null if it could not be had within the wait.
function Enter-LockGuard([int]$WaitSec = 15) {
  $deadline = (Get-Date).AddSeconds($WaitSec)
  while ($true) {
    try { return [System.IO.File]::Open($lock + '.guard', [System.IO.FileMode]::OpenOrCreate, [System.IO.FileAccess]::ReadWrite, [System.IO.FileShare]::None) } catch {}
    if ((Get-Date) -ge $deadline) { return $null }
    [System.Threading.Thread]::Sleep(50)   # not Start-Sleep: see the note on Get-Process above
  }
}
# The process to record as owner, or $null. See "Who becomes the owner" in the header.
function Resolve-LockOwner {
  $id = 0
  if ($OwnerPid -gt 0) { $id = $OwnerPid } elseif ($callerScript) { $id = $PID }
  $p = Get-LockProc $id
  if (-not $p) { return $null }
  $label = $Owner
  if (-not $label) { $label = $(if ($callerScript) { Split-Path $callerScript -Leaf } else { [string]$p.ProcessName }) }
  return @{ opid = $id; pstart = (Get-LockProcStart $p); pname = (Get-LockProcName $p); owner = (($label -replace '[\r\n]+', ' ').Trim()) }
}
function Format-LockText([string]$Held, $Own, [string]$Adopted) {
  $lines = @("held " + $Held)
  if ($Own) { $lines += ("pid=" + $Own.opid); $lines += ("pstart=" + $Own.pstart); $lines += ("pname=" + $Own.pname); $lines += ("owner=" + $Own.owner) }
  if ($Adopted) { $lines += ("adopted " + $Adopted) }
  return (($lines -join "`r`n") + "`r`n")
}
# Call it right after Get-OwnerState for the same lock: the "not verified" note is that call's.
function Describe-LockOwner($Info, [string]$State) {
  if ($State -eq 'none') { return 'no owner recorded' }
  $t = "owner pid {0} {1}{2}" -f $Info.opid, $State.ToUpper(), $(if ($Info.owner) { " (" + $Info.owner + ")" } else { "" })
  if (($State -eq 'alive') -and $script:ownerNote) { $t += " [" + $script:ownerNote + "]" }
  return $t
}

# Answers are collected and printed after the guard has been let go, and the exit code is set at the
# very end: an "exit" in the middle would leave the guard open in a caller that runs this script
# in-process (a runner calling "adopt"), and every later lock call on the box would wait for it.
# acquire starts as "not acquired" (1) and becomes 0 at one place only, after the lock file is written.
$code = $(if ($Action -eq 'acquire') { 1 } else { 0 })
$answer = New-Object System.Collections.ArrayList
function Add-LockAnswer([string]$Text) { [void]$answer.Add($Text) }

$guard = $null
# acquire with words it does not know: the caller wanted some rule this call would not apply
$refused = (($Action -eq 'acquire') -and ($unknownArgs.Count -gt 0))
try {
  # release takes the guard too since 2026-12-11 (external audit 2.3.1a): without it a release could
  # remove the lock between an adopt's look and its write. adopt and release wait longer than acquire.
  if ((-not $refused) -and ($Action -eq 'acquire')) { $guard = Enter-LockGuard }
  elseif ($Action -eq 'adopt' -or $Action -eq 'release') { $guard = Enter-LockGuard $GuardWaitSec }
  switch ($Action) {
    'acquire' {
      if ($refused) { Add-LockAnswer ("LOCK BUSY (not attempted - unknown argument: {0}; nothing was read or changed)" -f ($unknownArgs -join ' ')); break }
      if (-not $guard) { Add-LockAnswer "LOCK BUSY (another bench_lock.ps1 call is in progress)"; break }
      # What would be written is worked out first: up to the Remove-Item below nothing on disk has been
      # changed, so an error anywhere before it leaves the lock exactly as it was.
      $own = Resolve-LockOwner
      $txt = Format-LockText (Get-Date -Format s) $own ''
      $take = $true
      if (Test-Path -LiteralPath $lock) {
        $info  = Read-LockFile
        $state = Get-OwnerState $info
        $who   = Describe-LockOwner $info $state
        $stamp = Get-LockStamp
        # $null = the holder released it while we were looking: nothing to reclaim, just take it
        if ($null -ne $stamp) {
          $age = (Get-Date).ToUniversalTime() - $stamp
          $q   = Get-LogQuiet
          $why = ''
          if ($age.TotalHours -ge $MaxAgeHours) {
            $why = "{0}, not taken or adopted for {1} h >= {2} h - last resort" -f $who, [int]$age.TotalHours, $MaxAgeHours
          } elseif ($state -eq 'alive') {
            Add-LockAnswer ("LOCK BUSY ({0}, lock age {1} min)" -f $who, [int]$age.TotalMinutes)
            $take = $false
          } elseif ($q.min -gt $QuietMin -and $age.TotalMinutes -gt $QuietMin) {
            $why = "{0}, logs quiet {1} min, lock untouched {2} min" -f $who, [int]$q.min, [int]$age.TotalMinutes
          } else {
            Add-LockAnswer ("LOCK BUSY ({0}; logs active {1} min ago [{2}], lock age {3} min; reclaimable after {4} quiet min)" -f $who, [int]$q.min, $q.name, [int]$age.TotalMinutes, $QuietMin)
            $take = $false
          }
          if ($take) {
            Remove-Item -LiteralPath $lock -Force -ErrorAction SilentlyContinue
            Add-LockAnswer ("stale lock reclaimed ({0})" -f $why)
          }
        }
      }
      if ($take) {
        try {
          # CreateNew stays the atomic step, for a caller that does not go through the guard (a copy
          # of the older script still in use somewhere): exactly one of them gets the file.
          $fs = [System.IO.File]::Open($lock, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
          try { $bytes = [System.Text.Encoding]::UTF8.GetBytes($txt); $fs.Write($bytes, 0, $bytes.Length) } finally { $fs.Close() }
          Add-LockAnswer "LOCK ACQUIRED"
          $code = 0
        } catch { Add-LockAnswer "LOCK BUSY (race)" }
      }
    }
    'adopt' {
      # Without the guard nothing is written (external audit 2.3.2, 2026-12-11). Until then adoption went
      # ahead "because it only adds an owner to a lock that has no live one" - but between its look and
      # its write an acquire may reclaim that lock for another session, and the adopt then wrote itself
      # over the new holder. The runner carries on (an adopt is advisory); the answer says what happened.
      if (-not $guard) { Add-LockAnswer ($(if (Test-Path -LiteralPath $lock) { "LOCKED: not adopted" } else { "UNLOCKED (nothing adopted)" }) + (" - another bench_lock.ps1 call held the guard for {0} s; nothing was written" -f $GuardWaitSec)); break }
      if (-not (Test-Path -LiteralPath $lock)) { Add-LockAnswer "UNLOCKED (nothing to adopt - the GPU lock is not held)"; break }
      $info  = Read-LockFile
      $state = Get-OwnerState $info
      $who   = Describe-LockOwner $info $state
      $own   = Resolve-LockOwner
      if (-not $own) { Add-LockAnswer "LOCKED: not adopted - no live process to record (pass -OwnerPid <pid of the runner>)"; break }
      if ($state -eq 'alive') {
        if ($info.opid -eq $own.opid) {
          # the owner adopts again (a runner inside driver_drain.ps1 registers the same process): the
          # file is rewritten as it is, which renews its stamp - the 168 h last resort counts from the last
          # adopt of a live owner. Until 2026-12-11 nothing was written, and a live drain that kept
          # adopting lost its lock 168 h after the first one (refuter, finding x3-B).
          $same = $false; try { $same = (Set-LockText ([System.IO.File]::ReadAllText($lock))) } catch { $same = $false }
          Add-LockAnswer ("LOCK ADOPTED (pid {0} already is the owner: {1}){2}" -f $info.opid, $info.owner, $(if ($same) { "" } else { " - the stamp could not be renewed" }))
        }
        else { Add-LockAnswer ("LOCKED: {0} - still alive, not displaced by pid {1}" -f $who, $own.opid) }
        break
      }
      # held: when the lock was taken (local time, as acquire writes it). A lock file without that line
      # gets the time of its last write, read through Get-LockStamp - and, if the file is gone by now,
      # the time of this call: GetLastWriteTime of a missing file is 1601-01-01 (external audit 2.3.1b).
      $held = $info.held
      if (-not $held) { $st = Get-LockStamp; $held = $(if ($null -ne $st) { $st.ToLocalTime().ToString('s') } else { Get-Date -Format s }) }
      try {
        if (Set-LockText (Format-LockText $held $own (Get-Date -Format s))) { Add-LockAnswer ("LOCK ADOPTED (owner pid {0}: {1})" -f $own.opid, $own.owner) }
        else { Add-LockAnswer "UNLOCKED (nothing adopted - the lock was released while adopting)" }
      } catch { Add-LockAnswer ("LOCKED: not adopted - " + $_.Exception.Message) }
    }
    'release' {
      # without the guard the lock is still released: the call that holds the guard cannot be told
      # apart from one that hangs, and a release that waits for ever blocks the next session. Said.
      if (-not $guard) { Add-LockAnswer ("NOTE: another bench_lock.ps1 call held the guard for {0} s; releasing without it" -f $GuardWaitSec) }
      if (Test-Path -LiteralPath $lock) { Remove-Item -LiteralPath $lock -Force }
      # say RELEASED only if it is: a failed delete used to print an error and then "LOCK RELEASED"
      if (Test-Path -LiteralPath $lock) { Add-LockAnswer "LOCK NOT RELEASED (the lock file could not be removed)"; $code = 1 }
      else { Add-LockAnswer "LOCK RELEASED" }
    }
    'status'  {
      if (Test-Path -LiteralPath $lock) {
        $info = Read-LockFile; $state = Get-OwnerState $info; $who = Describe-LockOwner $info $state; $q = Get-LogQuiet
        $stamp = Get-LockStamp; $age = $(if ($null -ne $stamp) { (Get-Date).ToUniversalTime() - $stamp } else { [timespan]::Zero })
        Add-LockAnswer ("LOCKED: {0} | {1} | lock age {2} min | logs quiet {3} min [{4}]" -f $info.raw, $who, [int]$age.TotalMinutes, [int]$q.min, $q.name)
      } else { Add-LockAnswer "UNLOCKED" }
    }
  }
} catch {
  # Anything unexpected ends here, with an answer line and a truthful exit code. Until 2026-12-05 an
  # exception left the script through the "finally" below: no LOCK line was printed and, started with
  # -File, PowerShell reported exit code 0 - which a chain testing the exit code reads as "acquired".
  $err = (([string]$_.Exception.Message) -replace '\s+', ' ').Trim()
  $held = $false; try { $held = [System.IO.File]::Exists($lock) } catch {}
  switch ($Action) {
    'acquire' { Add-LockAnswer ("LOCK BUSY (bench_lock.ps1 failed, the lock was not taken: {0})" -f $err); $code = 1 }
    'release' { Add-LockAnswer ("LOCK NOT RELEASED (bench_lock.ps1 failed: {0})" -f $err); $code = 1 }
    'adopt'   { Add-LockAnswer ($(if ($held) { "LOCKED: not adopted" } else { "UNLOCKED (nothing adopted)" }) + (" - bench_lock.ps1 failed: {0}" -f $err)) }
    'status'  { Add-LockAnswer ($(if ($held) { "LOCKED: details unknown" } else { "UNLOCKED" }) + (" - bench_lock.ps1 failed: {0}" -f $err)) }
  }
} finally {
  if ($guard) { try { $guard.Close() } catch {} }
}
foreach ($line in $answer) { Write-Output $line }
# Always explicit, so that a caller that runs this script in-process and then reads $LASTEXITCODE does
# not see the exit code of some earlier command.
exit $code
