# publish.ps1 - the one command that publishes the benchmark tables.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File publish.ps1                    check everything and build; copy nothing
#   powershell -NoProfile -ExecutionPolicy Bypass -File publish.ps1 -Publish           ... then copy the three files to the site and check the site
#   powershell -NoProfile -ExecutionPolicy Bypass -File publish.ps1 -Publish -WhatIf   dry run: build into a scratch folder, print what would be copied
#   powershell -NoProfile -ExecutionPolicy Bypass -File publish.ps1 -ListSelftests     print the selftest set and stop
#
# What it does, in this order, stopping at the first step that fails (third report of the auditor,
# 2026-12-06, checklist item 5 - until then the page was built and copied by hand, whatever the tests said):
#
#   1. prints the selftest set (ONE list, below) and checks it against the disk: every listed file exists,
#      and no file named selftest*.py / selftest*.ps1 lies ANYWHERE under the benchmark directory that the
#      list does not name (folders of kept copies - _backup*, _snapshot*, _bak* - and __pycache__ are not
#      searched; the few selftest files that are deliberately not run are named below, each with its reason);
#   2. records the state of the files the result depends on (scripts, test definitions, registry,
#      methodology, result rows, coding cells, the helper folders of the coding grader) and of the files
#      the selftests read (vendor_cards.json, the staged runner set _staging_runners_v2; external audit 5.4,
#      2026-12-11: they were not recorded, so an edit to them while the selftests ran went unnoticed);
#   3. runs every selftest of the set, one after another. The first one that does not end with exit code 0
#      stops the run: its name and the tail of its output are printed, nothing is built, nothing is copied.
#      A selftest that has not ended after -SelftestTimeoutMin minutes is stopped and counts as not passed.
#      A selftest that PASSES may print lines that begin with WARNING - selftest_text.py does, when a stored
#      answer passes text t04 with a first word nobody has classified. Such lines stop nothing: they are
#      repeated under the selftest's "ok" line and once more at the end of the run, directly in front of
#      the message the run closes with - also when a later step, or a later selftest, stops the run: then
#      they stand in front of the line PUBLISH STOPPED;
#   4. checks that the files recorded in step 2 are still the same - the selftests passed on THESE files
#      (the workstation is shared; an edit made while the tests ran was not tested);
#   5. python -B summary_table.py --check-doc : METHODOLOGY.md 4.5 prints what the data gives;
#   6. builds the page, the PDF and the knowledge pages (build_combined.py, gen_okf.py). build_combined.py
#      itself refuses coding cells that do not match the corpus, the grader or the protocol version. Each of
#      the three files must have been written by this build: a file whose time of last write did not change,
#      or lies before the start of the build, stops the run with exit code 13 (external audit 5.1, 2026-12-11:
#      a PDF held open by a viewer was not rewritten, and the PDF of an earlier build was published next to
#      the new page). Then
#      the check of step 4 is repeated: what was built must have been built from the files that were tested.
#      gen_okf.py has two separate products: the PUBLIC knowledge page (knowledge_public\knowledge.html:
#      models, suites, chronology - the one file of it that is published) and the local bundle (knowledge\,
#      built with the coordinator's private notes - never published). This script calls it with
#      --public-only: a publication run builds the public page and does not open the private notes;
#   7. THE GATE (publish_gate.py; added 2026-12-09, because until then no step read what a published file
#      says): reads each of the
#      three files that would be copied - the text of the PDF as well - and stops the run with exit code 16
#      when one of them holds a private item, when the knowledge page is not the public product of
#      gen_okf.py, or when a file cannot be read. The kinds of private item, the reason of each and the
#      allow-list stand in ONE place, in publish_gate.py (python -B publish_gate.py --list). The kind and
#      the place of every finding are printed, never a value in full. The gate runs in every run, with and
#      without -Publish: a build that could not be published is reported when it is built.
#      The step fails closed. The run goes on only when the gate ends with exit code 0 AND its output holds
#      the line "publish gate: PASSED - no private item in 3 file(s)." (an empty file under the name of the
#      gate ends with exit code 0 too). A gate that has not ended after -GateTimeoutMin minutes is stopped,
#      and the run with it. The gate is started with --require-private-list: the names of the home machines
#      and of people are not written in publish_gate.py in any form - it learns them from this machine and
#      from the private word list of repo_guard.py (repo_guard_private.txt in the git directory, or the file
#      the variable REPO_GUARD_PRIVATE names) - and without that list it ends with exit code 2;
#   8. only with -Publish: checks that each of the three files is still, byte for byte, the file the gate
#      read (its SHA-256 is taken before the gate is started and compared again before the first copy and
#      before each copy), copies the three published files to the site folder on the GPU machine;
#   9. then asks the ORIGIN - the static server on the GPU machine, -OriginUrl (http://127.0.0.1:8787/ there),
#      over ssh on the host of the copy target - for the page and compares its build stamp with the file that
#      was copied, and asks it for the PDF and the knowledge page; then asks the PUBLIC address (-SiteUrl) for
#      the three files as an anonymous visitor, and each must answer 302 with a redirect to the login of
#      Cloudflare Access (https, a host under cloudflareaccess.com, the path /cdn-cgi/access/login): the
#      access gate is in place. A 200 there means the site is open to anyone, and stops the run (exit code 17),
#      like any other answer. No credential of any kind is used. Since 2026-12-11 the site is behind that gate
#      (the owner's decision: a one-time code by e-mail); until 2026-12-12 this step asked the public address
#      for the files, got the redirect, and stopped every publication after the copy.
#      Each request is made up to five times, six seconds apart: the copy is done by then, and one failed
#      connection must not fail the publication. (Until the fifth external review, 2026-12-09, finding 3.5,
#      only the request for the page was repeated; the other two were made once.)
#
# -Publish is the only way to the copy step. Without it steps 1-7 run and the script says that nothing was
# published. With -WhatIf nothing that is published changes: the build goes into a scratch folder under
# the temp directory and the copy plan is printed instead of carried out.
#
# The copy target is what the copy tool gets as the destination of the three files (for scp:
# <host>:<folder>). This script holds no target of its own. It takes
# the target from
#   1. the option -Target, else
#   2. the environment variable BENCH_PUBLISH_TARGET, else
#   3. the first line of the file publish_target.local.txt next to this script. That file is local:
#      .gitignore ignores it, and it is never committed.
# -Publish without a target ends at once with exit code 2 and one line that says so, before the selftest
# list is printed or checked and before anything is run or built. A run without -Publish needs no target.
# The host part of the target (before the first colon; one letter is a drive, not a host) is the host step 9
# asks over ssh (-SshTool) for the origin: -Publish with a target that names no host ends the same way.
#
# What a stop says about the site. Every stop before the copy step (exit codes 2, 10-13, 16) ends with the line
# "Nothing was copied to the site." A stop IN the copy step (14) or after it (15, 17) says instead which files
# are already on the site: after 14 the site may hold a mix of old and new files, after 15 and 17 it holds all
# three new files and only the check of the site failed. (Until the review of 2026-12-07 every stop ended
# with "Nothing was copied", also these two.)
#
# The copy and the site check are REAL only when the script works on its own directory with its own
# selftest list. A run with -BenchDir pointing elsewhere or with -SelftestList (both exist for
# selftest_publish.ps1, which drives this script with stub selftests in a scratch folder) is a test run:
# it walks the same copy loop and the same site check, but where the copy tool or ssh would be started and
# where the public address would be asked it writes a line to the file named by -TestMarker and touches
# neither the copy tool, nor ssh, nor the network. What an answer means is decided by the same code in a test
# run and in a real one; the test options only give the answers. -TestCopyFailAt N makes the N-th copy of a
# test run "fail"; -TestSiteAnswer TEXT makes every request for the page at the origin "fail" with that text
# (ssh or the origin does not answer); -TestOriginStamp TEXT is the build stamp the page at the origin
# carries (default: the stamp of this build); -TestHeadFailures N makes the first N attempts at the PDF and
# at the knowledge page at the origin "fail", so that the retry loop is walked without a network;
# -TestPublicAnswer "STATUS [LOCATION]" is what the public address answers (default: 302 to the login of a
# made-up Cloudflare Access team), or a text that is no status: it does not answer; and
# -TestChangeBeforeCopy N appends a byte to the N-th file in the copy loop, after the gate has read it.
# All six are refused outside a test run. So the selftests can show that the copy step is reached exactly
# when it should be, and what the script says when the copy or the site check fails, without ever copying
# anything - and a shortened selftest list cannot be used to publish.
#
# Exit codes:  0  done (published, or built and not published, or the dry run finished)
#              2  the command line or the selftest list is wrong (a listed file is missing, a selftest
#                 file on disk is not in the list, -Publish with -OutDir, -Publish without a copy target
#                 or with one that names no host, a test option outside a test run)
#             10  a selftest failed, or did not end within its time limit
#             11  a tracked file changed while the selftests ran or while the page was built
#             12  the summary of METHODOLOGY.md 4.5 does not match the data
#             13  the build failed
#             14  a copy failed, or a file changed after the gate had read it while the copy step was running
#                 (the site may hold a mix)
#             15  the files were copied, and the origin (asked over ssh) does not answer or does not serve the
#                 page that was copied, or the PDF or the knowledge page
#             16  the gate: a file that would be published holds a private item, the knowledge page is not the
#                 public product, the gate could not check a file, did not end in time or did not say PASSED,
#                 or a file changed between the gate and the first copy (nothing is copied)
#             17  the files were copied and the origin serves them, and the public address does not answer with
#                 the login of the access gate (Cloudflare Access): a 200 (the site is open to anyone), an error
#                 status, a redirect elsewhere, or no answer
#
# Windows PowerShell 5.1. ASCII only (a script without a byte order mark is read as ANSI there).
[CmdletBinding(SupportsShouldProcess = $true)]
param(
  [switch]$Publish,
  [switch]$ListSelftests,
  [string]$BenchDir = "",
  [string]$OutDir = "",
  [string]$SelftestList = "",
  [string]$TestMarker = "",
  [int]$TestCopyFailAt = 0,
  [string]$TestSiteAnswer = "",
  [string]$TestOriginStamp = "",
  [int]$TestHeadFailures = 0,
  [string]$TestPublicAnswer = "",
  [int]$TestChangeBeforeCopy = 0,
  [string]$Target = "",
  [string]$SiteUrl = "https://locallm.fregene.ai/",
  [string]$OriginUrl = "http://127.0.0.1:8787/",
  [string]$Python = "python",
  [string]$CopyTool = "scp",
  [string]$SshTool = "ssh",
  [string]$LogDir = "",
  [double]$SelftestTimeoutMin = 180,
  [double]$GateTimeoutMin = 30
)

Set-StrictMode -Version 2
$ErrorActionPreference = "Stop"
# -WhatIf is handled by this script itself (it prints its own plan); the cmdlets it uses for its own
# housekeeping - a log folder, a scratch build folder - must still do their work.
$DryRun = [bool]$WhatIfPreference
$WhatIfPreference = $false

# --------------------------------------------------------------------------------------------------
# THE SELFTEST SET. This is the one place where it is written down: 12 Python scripts in the benchmark
# directory, the 6 selftests of Benchmark v2.0 (one per task set, and the one of its aggregation in the
# v2 folder itself), the 2 PowerShell selftests of the runner scripts. Quick ones first, so that a broken
# tree is found in seconds rather than after ten minutes.
# kind = how it is started: "python" -> python -B <path> ; "powershell" -> powershell -File <path>.
# A selftest file that exists on disk and is missing here stops the run (step 1): a new selftest
# cannot be forgotten.
# --------------------------------------------------------------------------------------------------
$SelftestSet = @(
  @("python",     "scoring.py"),
  @("python",     "selftest_runner_deploy.py"),
  @("python",     "selftest_norm.py"),
  @("python",     "selftest_descriptions.py"),
  @("python",     "v2\reasoning\selftest.py"),
  @("python",     "v2\text\selftest.py"),
  @("python",     "selftest_text.py"),
  @("python",     "selftest_normalize_guard.py"),
  @("python",     "selftest_reason_audit.py"),
  @("python",     "selftest_reason.py"),
  @("python",     "v2\longctx_code\selftest.py"),
  @("python",     "v2\selftest_aggregate_v2.py"),
  @("python",     "selftest_aggregate.py"),
  @("python",     "selftest_coding.py"),
  @("python",     "selftest_wtf.py"),
  @("python",     "v2\coding\selftest.py"),
  @("python",     "v2\agentic\selftest.py"),
  @("python",     "selftest_coding_tests.py"),
  @("powershell", "selftest_runners.ps1"),
  @("powershell", "selftest_aux_runners.ps1")
)
# Selftest files that are deliberately NOT part of the set, each with the reason. Everything else that is
# named selftest*.py / selftest*.ps1 under the benchmark directory must be in the set.
$NotInSet = @(
  @("selftest_publish.ps1",                         "tests THIS script with stub selftests; it would start publish.ps1 from inside publish.ps1"),
  @("_staging_runners_v2\selftest_runners.ps1",     "the staged copy of selftest_runners.ps1; selftest_runner_deploy.py (in the set) compares the staged files with the copies that are run"),
  @("_staging_runners_v2\selftest_aux_runners.ps1", "the staged copy of selftest_aux_runners.ps1; the same"),
  @("wtf_oracles\selftest_wtf.py",                  "superseded by selftest_wtf.py (in the set), whose header says that it replaces this file")
)
# Folders that are not searched for selftest files: kept copies of earlier states, and bytecode.
$SkipDirPattern = '^(_backup|_snapshot|_bak)|^__pycache__$|^\.git$'

# The three published files: what is built, and the name it is served under.
# The knowledge page is the PUBLIC product of gen_okf.py, in a folder of its own. Nothing under knowledge\
# is ever named here: that folder is the local bundle, built with the coordinator's private notes.
$PublicKnowledgeDir = "knowledge_public"
$PublishedFiles = @(
  @("benchmark_combined.html",       "index.html"),
  @("benchmark_combined_report.pdf", "benchmark_combined_report.pdf"),
  @("knowledge_public\knowledge.html", "knowledge.html")
)
# The served name of the one published file that must be the public knowledge page: the gate is told which.
$KnowledgeServedName = "knowledge.html"

function Say([string]$Text) { Write-Output $Text }

# What the copy step has done so far. $null until the copy step is entered: then Done = the served names
# already copied, Failed = the one whose copy failed ("" if none did), Pending = the ones not tried.
$script:CopyState = $null

# The lines of a passing selftest's output that begin with WARNING (step 3 of the header): printed under
# its "ok" line and kept, so that Show-WarningsAgain can repeat them at the end of the run, directly in
# front of the message the run closes with. Every ending calls it: the five endings of a run that is not
# stopped, and Stop-Run for a run that is. A stop before the selftests have run (exit code 2) has no line
# to repeat, and neither has a run whose selftests printed none: then nothing is printed.
# (Until the check of 2026-12-09 Stop-Run did not call it, so a run that a later step stopped showed a
# warning once, far above its last lines.)
$script:Warnings = @()
function Show-Warnings($Step, [string]$Name) {
  if (-not (Test-Path -LiteralPath $Step.Out)) { return }
  foreach ($ln in @(Get-Content -LiteralPath $Step.Out -Encoding UTF8)) {
    if ($ln -cmatch '^WARNING') {
      Say ("        " + $ln)
      $script:Warnings += ("{0}: {1}" -f $Name, $ln)
    }
  }
}
function Show-WarningsAgain {
  if (-not $script:Warnings.Count) { return }
  Say ("{0} WARNING line(s) of the selftests - they stopped nothing, and somebody should read them:" -f $script:Warnings.Count)
  foreach ($w in $script:Warnings) { Say ("  " + $w) }
}

function Stop-Run([int]$Code, [string]$Text) {
  Say ""
  Show-WarningsAgain
  Say ("PUBLISH STOPPED (exit code {0}): {1}" -f $Code, $Text)
  $st = $script:CopyState
  if ($null -eq $st) {
    Say "Nothing was copied to the site."
  } elseif ($st.Failed) {
    Say ("THE SITE FOLDER MAY HAVE CHANGED. Copied before the failure: {0}. The copy of {1} failed and may have left an incomplete file. Not copied: {2}." -f `
         $(if ($st.Done.Count) { $st.Done -join ", " } else { "none" }), $st.Failed, $(if ($st.Pending.Count) { $st.Pending -join ", " } else { "none" }))
  } elseif ($st.Changed) {
    Say ("THE SITE FOLDER MAY HAVE CHANGED. Copied before the stop: {0}. {1} was NOT copied: the file changed after the gate had read it. Not copied either: {2}." -f `
         $(if ($st.Done.Count) { $st.Done -join ", " } else { "none" }), $st.Changed, $(if ($st.Pending.Count) { $st.Pending -join ", " } else { "none" }))
  } else {
    Say ("THE SITE FOLDER WAS CHANGED: all {0} files were copied ({1}). What failed is the check of the site, not the copy." -f $st.Done.Count, ($st.Done -join ", "))
  }
  exit $Code
}

$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $BenchDir) { $BenchDir = $Here }
$BenchDir = (Resolve-Path -LiteralPath $BenchDir).Path.TrimEnd('\')
# A test run: not this script's own directory, or not its own list. See the header.
$TestRun = ($BenchDir -ne $Here.TrimEnd('\')) -or [bool]$SelftestList
if ((-not $TestRun) -and (($TestCopyFailAt -ne 0) -or $TestSiteAnswer -or $TestOriginStamp -or ($TestHeadFailures -ne 0) -or $TestPublicAnswer -or ($TestChangeBeforeCopy -ne 0))) {
  Stop-Run 2 "-TestCopyFailAt, -TestSiteAnswer, -TestOriginStamp, -TestHeadFailures, -TestPublicAnswer and -TestChangeBeforeCopy simulate a failed copy, the answers of the origin and of the public address, and a file that changes after the gate has read it, for selftest_publish.ps1; they work in a test run only (-BenchDir elsewhere, or -SelftestList) and are refused on the real benchmark directory."
}

# ---- the copy target (see the header): -Target, else the environment variable BENCH_PUBLISH_TARGET, else
# the first line of the local file publish_target.local.txt next to this script. This script holds none.
# -Publish without a target stops here: before the selftest list is printed or checked, and before
# anything is run or built. A run without -Publish needs no target.
$TargetFile = "publish_target.local.txt"
$TargetFrom = "the option -Target"
if (-not $Target.Trim()) {
  $Target = [string]$env:BENCH_PUBLISH_TARGET
  $TargetFrom = "the environment variable BENCH_PUBLISH_TARGET"
}
if (-not $Target.Trim()) {
  $Target = ""
  $tf = Join-Path $Here $TargetFile
  if (Test-Path -LiteralPath $tf -PathType Leaf) {
    $first = @(Get-Content -LiteralPath $tf -TotalCount 1 -Encoding UTF8)
    if ($first.Count) { $Target = [string]$first[0] }
    $TargetFrom = ("the first line of {0}" -f $TargetFile)
  }
}
$Target = $Target.Trim()
if ($Publish -and (-not $Target)) {
  Stop-Run 2 ("-Publish needs a copy target and none is set: give -Target <host>:<folder>, or set the environment variable BENCH_PUBLISH_TARGET, or write the target into the first line of {0} next to this script. Nothing was checked, run or built." -f $TargetFile)
}
# The host step 9 asks over ssh for the origin: the host part of the copy target (the copy tool reaches the GPU
# machine under the same name). One letter before the colon is a drive, not a host; a host that begins with '-'
# would reach ssh as an option, and is no host either.
$OriginHost = ""
if ($Target -match '^([^:\\/\s-][^:\\/\s]+):') { $OriginHost = $Matches[1] }
if ($Publish -and (-not $OriginHost)) {
  Stop-Run 2 ("-Publish checks the copied files at the origin over ssh, on the host of the copy target, and the copy target ({0}) names no host: give it as <host>:<folder>. Nothing was checked, run or built." -f $TargetFrom)
}

# ---- the list in force
$Set = @()
if ($SelftestList) {
  $raw = Get-Content -LiteralPath $SelftestList -Raw -Encoding UTF8 | ConvertFrom-Json
  foreach ($e in @($raw)) { $Set += ,@([string]$e.kind, [string]$e.path) }
} else {
  $Set = $SelftestSet
}

function Show-Set {
  Say ("Selftest set: {0} script(s){1}" -f $Set.Count, $(if ($SelftestList) { "  [list replaced by -SelftestList: a TEST RUN]" } else { "" }))
  $i = 0
  foreach ($e in $Set) {
    $i++
    Say ("  {0,2}. {1,-10} {2}" -f $i, $e[0], $e[1])
  }
}

# Every file named selftest*.py / selftest*.ps1 under the benchmark directory, as paths relative to it.
# The whole tree is walked, not a list of known places: until the review of 2026-12-07 only the benchmark
# directory itself and the SUBFOLDERS of v2 were looked at, so v2\selftest_aggregate_v2.py - in the v2
# folder itself - was neither run nor reported.
function Get-SelftestFilesOnDisk {
  $found = @()
  $unreadable = @()
  $todo = New-Object System.Collections.Stack
  $todo.Push($BenchDir)
  while ($todo.Count) {
    $d = $todo.Pop()
    try {
      $items = @(Get-ChildItem -LiteralPath $d -Force -ErrorAction Stop)
    } catch {
      $unreadable += $d
      continue
    }
    foreach ($it in $items) {
      if ($it.PSIsContainer) {
        if ($it.Name -notmatch $SkipDirPattern) { $todo.Push($it.FullName) }
      } elseif ($it.Name -match '^selftest.*\.(py|ps1)$') {
        $found += $it.FullName.Substring($BenchDir.Length).TrimStart('\')
      }
    }
  }
  return @{ Found = @($found | Sort-Object); Unreadable = @($unreadable) }
}

function Get-ListProblems {
  $problems = @()
  $listed = @{}
  foreach ($e in $Set) {
    $listed[$e[1].ToLowerInvariant()] = $true
    if (@("python", "powershell") -notcontains $e[0]) { $problems += ("{0}: unknown kind '{1}' (python or powershell)" -f $e[1], $e[0]) }
    if (-not (Test-Path -LiteralPath (Join-Path $BenchDir $e[1]) -PathType Leaf)) { $problems += ("{0}: listed, but the file is not in {1}" -f $e[1], $BenchDir) }
  }
  $excluded = @{}
  foreach ($x in $NotInSet) { $excluded[$x[0].ToLowerInvariant()] = $true }
  $disk = Get-SelftestFilesOnDisk
  foreach ($d in $disk.Unreadable) { $problems += ("{0}: the folder cannot be read, so it cannot be searched for selftest files" -f $d) }
  foreach ($f in $disk.Found) {
    $k = $f.ToLowerInvariant()
    if ($excluded.ContainsKey($k)) { continue }
    if (-not $listed.ContainsKey($k)) {
      $problems += ("{0}: a selftest file on disk that the list does not name - add it to the selftest set in publish.ps1 (or to its list of exclusions, with the reason)" -f $f)
    }
  }
  return ,$problems
}

Show-Set
$listProblems = Get-ListProblems
if ($ListSelftests) {
  if (-not $SelftestList) {
    Say "Selftest files that are deliberately not in the set:"
    foreach ($x in $NotInSet) { Say ("      {0} - {1}" -f $x[0], $x[1]) }
  }
  if ($listProblems.Count) {
    foreach ($p in $listProblems) { Say ("  PROBLEM  " + $p) }
    exit 2
  }
  Say "Every listed file exists; no selftest file on disk is missing from the list."
  exit 0
}
if ($listProblems.Count) {
  foreach ($p in $listProblems) { Say ("  PROBLEM  " + $p) }
  Stop-Run 2 "the selftest list does not match the files on disk."
}
if ($Publish -and $OutDir -and -not $TestRun) {
  Stop-Run 2 "-Publish copies the files of the benchmark directory; it cannot be combined with -OutDir. Build a trial with -OutDir and without -Publish."
}

if (-not $LogDir) { $LogDir = Join-Path ([IO.Path]::GetTempPath()) ("bench_publish_" + (Get-Date -Format "yyyyMMdd_HHmmss") + "_" + $PID) }
$null = New-Item -ItemType Directory -Force -Path $LogDir
Say ""
Say ("benchmark directory: {0}{1}" -f $BenchDir, $(if ($TestRun) { "   [TEST RUN: the copy step and the site check only write to -TestMarker]" } else { "" }))
Say ("logs:                {0}" -f $LogDir)
Say ("mode:                {0}" -f $(if ($DryRun) { "dry run (-WhatIf): nothing that is published changes" } elseif ($Publish) { "publish" } else { "check and build; no copy (-Publish not given)" }))
if ($Target) { Say ("copy target:         {0}   (from {1})" -f $Target, $TargetFrom) }
if ($Publish) { Say ("site check:          the origin {0} over ssh on {1}; the access gate of {2}" -f $OriginUrl, $OriginHost, $SiteUrl) }

# ---- the state of the files the result depends on
# In the benchmark directory: every script, the test definitions, the result rows, the registry, the
# methodology, the coding cells, and vendor_cards.json, which selftest_aggregate.py checks METHODOLOGY 2.13
# against. Under v2: scripts, test definitions, documents. And every file of the folders the coding grader
# takes code and fixtures from (wtf_tools, wtf_oracles, tools), and of the staged runner set that
# selftest_runner_deploy.py compares with SHA256SUMS.txt (_staging_runners_v2). The last two were added on
# 2026-12-11 (external audit 5.4): no build step reads them, but "the selftests passed on these files" must
# hold for every file a selftest reads. v2_table.json (since 2026-12-13): the table of Benchmark v2.0 that the tab
# "Benchmark 26.12" of the page shows (build_combined.py reads it from the benchmark directory).
$GraderFolders = @("wtf_tools", "wtf_oracles", "tools", "_staging_runners_v2")
function Get-FileState {
  $state = @{}
  $files = @()
  $files += @(Get-ChildItem -LiteralPath $BenchDir -File | Where-Object {
      $_.Name -match '\.(py|ps1)$' -or $_.Name -match '^tests.*\.json$' -or $_.Name -match '^results.*\.jsonl$' -or
      (@("models_meta.json", "METHODOLOGY.md", "master_cells.json", "known_models.txt", "device_overrides.json", "vendor_cards.json", "v2_table.json") -contains $_.Name) })
  $v2 = Join-Path $BenchDir "v2"
  if (Test-Path -LiteralPath $v2 -PathType Container) {
    $files += @(Get-ChildItem -LiteralPath $v2 -Recurse -File | Where-Object { $_.Name -match '\.(py|json|md)$' -and $_.FullName -notmatch '\\__pycache__\\' })
  }
  foreach ($g in $GraderFolders) {
    $gd = Join-Path $BenchDir $g
    if (Test-Path -LiteralPath $gd -PathType Container) {
      $files += @(Get-ChildItem -LiteralPath $gd -Recurse -File | Where-Object { $_.FullName -notmatch '\\__pycache__\\' })
    }
  }
  foreach ($f in $files) {
    $rel = $f.FullName.Substring($BenchDir.Length).TrimStart('\')
    if ($f.Length -gt 4MB) {
      # result files of 30-160 MB: size and time of the last write are enough to see an append or a copy
      $state[$rel] = ("{0}|{1}" -f $f.Length, $f.LastWriteTimeUtc.Ticks)
    } else {
      $state[$rel] = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash
    }
  }
  return $state
}

function Compare-FileState($Before, $After) {
  $diff = @()
  foreach ($k in $Before.Keys) {
    if (-not $After.ContainsKey($k)) { $diff += ($k + " (gone)") }
    elseif ($After[$k] -ne $Before[$k]) { $diff += ($k + " (changed)") }
  }
  foreach ($k in $After.Keys) { if (-not $Before.ContainsKey($k)) { $diff += ($k + " (new)") } }
  return ,@($diff | Sort-Object)
}

# ---- one child process, output to a log file, exit code returned. With a time limit (minutes, 0 = none)
#      a process that has not ended by then is stopped together with its children; TimedOut says so.
function Invoke-Step([string]$Exe, [string]$Arguments, [string]$LogName, [double]$TimeoutMin = 0) {
  $out = Join-Path $LogDir ($LogName + ".out.txt")
  $err = Join-Path $LogDir ($LogName + ".err.txt")
  $code = -1
  $timedOut = $false
  try {
    $p = Start-Process -FilePath $Exe -ArgumentList $Arguments -WorkingDirectory $BenchDir -NoNewWindow -PassThru `
                       -RedirectStandardOutput $out -RedirectStandardError $err
    $null = $p.Handle          # keep the handle, or ExitCode is empty once the process is gone (PowerShell 5.1)
    if ($TimeoutMin -gt 0) {
      if (-not $p.WaitForExit([int][Math]::Min([double][int]::MaxValue, $TimeoutMin * 60000.0))) {
        $timedOut = $true
        # through cmd, so that nothing taskkill prints can become a PowerShell error record
        $null = & cmd.exe /c ("taskkill /PID {0} /T /F >nul 2>&1" -f $p.Id)
        $null = $p.WaitForExit(15000)
      }
    } else {
      $p.WaitForExit()
    }
    $code = $(if ($timedOut) { -2 } else { $p.ExitCode })
  } catch {
    Set-Content -LiteralPath $err -Value ("could not start '{0} {1}': {2}" -f $Exe, $Arguments, $_.Exception.Message) -Encoding UTF8
    $code = -1
  }
  return @{ Code = $code; Out = $out; Err = $err; TimedOut = $timedOut }
}

function Show-Tail($Step, [int]$Lines = 25) {
  foreach ($f in @($Step.Out, $Step.Err)) {
    if (Test-Path -LiteralPath $f) {
      $t = @(Get-Content -LiteralPath $f -Tail $Lines -Encoding UTF8)
      if ($t.Count) {
        Say ("    --- last lines of {0}" -f (Split-Path -Leaf $f))
        foreach ($ln in $t) { Say ("    " + $ln) }
      }
    }
  }
}

function Start-Selftest($Entry) {
  $path = Join-Path $BenchDir $Entry[1]
  $log = ($Entry[1] -replace '[\\/:]', '_')
  if ($Entry[0] -eq "python") { return (Invoke-Step $Python ('-B "{0}"' -f $path) $log $SelftestTimeoutMin) }
  return (Invoke-Step "powershell.exe" ('-NoProfile -ExecutionPolicy Bypass -File "{0}"' -f $path) $log $SelftestTimeoutMin)
}

# ================================================================================ steps 2-4: the selftests
Say ""
Say "[2] recording the state of the tracked files ..."
$before = Get-FileState
Say ("    {0} files" -f $before.Count)

Say ""
Say ("[3] running the {0} selftests; the first failure stops the run" -f $Set.Count)
$n = 0
$t0 = Get-Date
foreach ($e in $Set) {
  $n++
  $s0 = Get-Date
  Say ("  [{0}/{1}] {2} ..." -f $n, $Set.Count, $e[1])
  $r = Start-Selftest $e
  $secs = [int]((Get-Date) - $s0).TotalSeconds
  if ($r.TimedOut) {
    Say ("  FAIL  {0}  (no result after {1} s: stopped at the time limit)" -f $e[1], $secs)
    Show-Tail $r
    Stop-Run 10 ("selftest {0} of {1} did not end within the time limit of {2} minute(s): {3}. It was stopped; that is not a verdict of the selftest - the machine may have been busy. Run the command again, or raise -SelftestTimeoutMin. The {4} selftest(s) after it were not run. Nothing was built." -f $n, $Set.Count, $SelftestTimeoutMin, $e[1], ($Set.Count - $n))
  }
  if ($r.Code -ne 0) {
    Say ("  FAIL  {0}  (exit code {1}, {2} s)" -f $e[1], $r.Code, $secs)
    Show-Tail $r
    Stop-Run 10 ("selftest {0} of {1} failed: {2} (exit code {3}). The {4} selftest(s) after it were not run. Nothing was built." -f $n, $Set.Count, $e[1], $r.Code, ($Set.Count - $n))
  }
  Say ("  ok    {0}  ({1} s)" -f $e[1], $secs)
  Show-Warnings $r $e[1]
}
Say ("    all {0} selftests passed in {1} s{2}" -f $Set.Count, [int]((Get-Date) - $t0).TotalSeconds, $(if ($script:Warnings.Count) { ", with {0} WARNING line(s) - printed above, and again at the end" -f $script:Warnings.Count } else { "" }))

Say ""
Say "[4] the selftests passed on these files - checking that they are still the same ..."
$after = Get-FileState
$changed = Compare-FileState $before $after
if ($changed.Count) {
  foreach ($c in $changed) { Say ("    " + $c) }
  Stop-Run 11 ("{0} tracked file(s) changed while the selftests ran; what was tested is not what would be published. Run the command again." -f $changed.Count)
}
Say "    unchanged"

# ================================================================================ step 5: the summary of 4.5
Say ""
Say "[5] python -B summary_table.py --check-doc"
$r = Invoke-Step $Python ('-B "{0}" --check-doc' -f (Join-Path $BenchDir "summary_table.py")) "summary_check"
if ($r.Code -ne 0) {
  Show-Tail $r 40
  Stop-Run 12 ("METHODOLOGY.md 4.5 does not print what the data gives (summary_table.py --check-doc ended with {0}). After a grading run: python -B summary_table.py --update-doc, then run this command again." -f $r.Code)
}
Say "    ok"

# ================================================================================ step 6: the build
if ($OutDir) {
  $BuildDir = $OutDir
} elseif ($DryRun) {
  $BuildDir = Join-Path ([IO.Path]::GetTempPath()) ("bench_publish_whatif_" + $PID)
} else {
  $BuildDir = $BenchDir
}
$null = New-Item -ItemType Directory -Force -Path $BuildDir
$BuildDir = (Resolve-Path -LiteralPath $BuildDir).Path.TrimEnd('\')
Say ""
Say ("[6] building the page, the PDF and the knowledge pages into {0}" -f $BuildDir)
# Each of the three files must be written by THIS build (external audit 5.1, 2026-12-11). Until then a file that
# was already in the build folder passed as built: build_combined.py skipped a PDF held open by a viewer with a
# warning and exit code 0, and the PDF of an earlier build was copied next to the new page. The time of the last
# write of each file is taken before the build; after it, a file whose time did not change, or that was last
# written before the build started (2 seconds of tolerance for the clock of the file system), stops the run.
$preBuild = @{}
foreach ($f in $PublishedFiles) {
  $p0 = Join-Path $BuildDir $f[0]
  $preBuild[$f[0]] = $(if (Test-Path -LiteralPath $p0 -PathType Leaf) { (Get-Item -LiteralPath $p0).LastWriteTimeUtc.Ticks } else { [long]-1 })
}
$buildStart = (Get-Date).ToUniversalTime().AddSeconds(-2)
$r = Invoke-Step $Python ('-B "{0}" --out-dir "{1}"' -f (Join-Path $BenchDir "build_combined.py"), $BuildDir) "build_combined"
if ($r.Code -ne 0) {
  Show-Tail $r 40
  Stop-Run 13 ("build_combined.py ended with exit code {0}." -f $r.Code)
}
# gen_okf.py: the public knowledge page into its own folder (--public-dir). It is called with --public-only:
# a publication run does not open the coordinator's private notes and does not rebuild the local bundle
# (knowledge\; "python -B gen_okf.py --notes-dir DIR" rebuilds it). --out-dir names the folder of that bundle
# in the build directory all the same: a page of the old name knowledge\knowledge.html that still lies there
# is renamed (not deleted). The generator checks the public page with publish_gate.py before it writes it.
$r = Invoke-Step $Python ('-B "{0}" --page "{1}" --public-only --out-dir "{2}" --public-dir "{3}"' -f (Join-Path $BenchDir "gen_okf.py"), (Join-Path $BuildDir "benchmark_combined.html"), (Join-Path $BuildDir "knowledge"), (Join-Path $BuildDir $PublicKnowledgeDir)) "gen_okf"
if ($r.Code -ne 0) {
  Show-Tail $r 40
  Stop-Run 13 ("gen_okf.py ended with exit code {0}." -f $r.Code)
}
# what gen_okf.py left out of the public page: a passage of a public source that holds a private item, and
# the pointers to working notes that are not published. The lines name the place in the source, so that its
# owner can decide about it. And the line that says that a page of the old name was renamed.
if (Test-Path -LiteralPath $r.Err) {
  foreach ($ln in @(Get-Content -LiteralPath $r.Err -Encoding UTF8)) { if ($ln -cmatch '^gen_okf: (NOTE:|renamed |WARNING:)') { Say ("    " + $ln) } }
}
$plan = @()
# a run without -Publish may have no copy target: its plan is only printed (a dry run) or not used at all
$dest = $(if ($Target) { $Target.TrimEnd('/') } else { "<no-copy-target-set>" })
foreach ($f in $PublishedFiles) {
  $src = Join-Path $BuildDir $f[0]
  if (-not (Test-Path -LiteralPath $src -PathType Leaf) -or ((Get-Item -LiteralPath $src).Length -eq 0)) {
    Stop-Run 13 ("the build did not produce {0}." -f $src)
  }
  $wt = (Get-Item -LiteralPath $src).LastWriteTimeUtc
  if (($wt.Ticks -eq $preBuild[$f[0]]) -or ($wt -lt $buildStart)) {
    Stop-Run 13 ("the build did not write {0}: it is the file of an earlier build (last written {1:u} UTC, this build started at {2:u} UTC). A PDF held open by a viewer is not replaced - close it and run the command again." -f $src, $wt, $buildStart)
  }
  $plan += ,@($src, ($dest + "/" + $f[1]), $f[1])
}
# the stamp the page carries: protocol version, grading run of the coding cells, grader fingerprints
$stamp = ""
$page = Get-Content -LiteralPath $plan[0][0] -Raw -Encoding UTF8
$m = [regex]::Match($page, '<meta name="bench-build" content="([^"]*)"')
if ($m.Success) { $stamp = $m.Groups[1].Value }
if (-not $stamp) { Stop-Run 13 ("{0} carries no build stamp (<meta name=""bench-build"">): it was not written by this version of build_combined.py." -f $plan[0][0]) }
Say ("    build stamp: {0}" -f $stamp)
foreach ($c in $plan) {
  $i = Get-Item -LiteralPath $c[0]
  Say ("    {0,-32} {1,10:N0} bytes  sha256 {2}" -f $c[2], $i.Length, (Get-FileHash -LiteralPath $c[0] -Algorithm SHA256).Hash.Substring(0, 16).ToLowerInvariant())
}
# the build read the tracked files as well: they must still be the ones the selftests passed on
$afterBuild = Get-FileState
$changed = Compare-FileState $before $afterBuild
if ($changed.Count) {
  foreach ($c in $changed) { Say ("    " + $c) }
  Stop-Run 11 ("{0} tracked file(s) changed while the page was being built; what was built is not what was tested. Run the command again." -f $changed.Count)
}
Say "    the tracked files are still the ones the selftests passed on"

# ================================================================================ step 7: the gate
# No file is copied before publish_gate.py has read it: the page, the text of the PDF, the knowledge page.
# The gate is the one that lies next to the scripts that built the files ($BenchDir, like build_combined.py
# and gen_okf.py); in a real run that is this script's own directory. The step fails closed: a gate that is
# missing, that cannot read a file, that does not end within its time limit, that ends with any exit code
# but 0, or that ends with 0 without its PASSED line for all the files stops the run with exit code 16,
# with and without -Publish. This is the only place where the gate is started, and the copy loop lies
# after it.
#   --require-private-list: publish_gate.py holds no private name in any form. It learns the names of the
#   home machines and accounts from this machine, and reads the others from the private word list of
#   repo_guard.py. Without that list it would search for fewer names and say nothing: with this option it
#   ends with exit code 2 instead.
#   $script:Gated: the SHA-256 of each file, taken BEFORE the gate is started. The copy step compares each
#   file with it again (Test-Gated): what is copied is, byte for byte, what the gate read.
#   The tab "Benchmark 26.12" (since 2026-12-13): when it holds a table, the gate compares its text with the live
#   sets (v2\<suite>\tests.json) and the rows of the run, and ends with exit code 2 when it cannot find the five
#   row files. The folder of the rows (and of any copy of the task sets they were made from) is named by the
#   variable BENCH_V2_SOURCES, which the gate inherits:  $env:BENCH_V2_SOURCES = "<folder>;<folder>"
Say ""
Say "[7] the gate: does a file that would be published hold a private item? (publish_gate.py)"
$gate = Join-Path $BenchDir "publish_gate.py"
if (-not (Test-Path -LiteralPath $gate -PathType Leaf)) {
  Stop-Run 16 ("publish_gate.py is not in {0}: the files that would be published cannot be checked, so they are not published." -f $BenchDir)
}
$knowledgeFile = ""
$knowledgeCount = 0
$gateArgs = ('-B "{0}" --require-private-list' -f $gate)
foreach ($c in $plan) {
  if ($c[2] -eq $KnowledgeServedName) { $knowledgeFile = $c[0]; $knowledgeCount++ } else { $gateArgs += (' "{0}"' -f $c[0]) }
}
if ($knowledgeCount -ne 1) {
  Stop-Run 16 ("the list of published files names {0} file(s) served as {1}: the gate must be told which one file is the public knowledge page." -f $knowledgeCount, $KnowledgeServedName)
}
$gateArgs += (' --public-knowledge "{0}"' -f $knowledgeFile)
$script:Gated = @{}
foreach ($c in $plan) { $script:Gated[$c[0]] = (Get-FileHash -LiteralPath $c[0] -Algorithm SHA256).Hash }
$r = Invoke-Step $Python $gateArgs "publish_gate" $GateTimeoutMin
$gateOut = @()
if (Test-Path -LiteralPath $r.Out) { $gateOut = @(Get-Content -LiteralPath $r.Out -Encoding UTF8) }
foreach ($ln in $gateOut) { Say ("    " + $ln) }
if ($r.TimedOut) {
  Stop-Run 16 ("the gate did not end within the time limit of {0} minute(s) and was stopped. That is not a verdict of the gate - the machine may have been busy. Run the command again, or raise -GateTimeoutMin. A file that was not checked is not published." -f $GateTimeoutMin)
}
if ($r.Code -ne 0) {
  if (Test-Path -LiteralPath $r.Err) { foreach ($ln in @(Get-Content -LiteralPath $r.Err -Tail 15 -Encoding UTF8)) { Say ("    " + $ln) } }
  $refusedLines = @($gateOut | Where-Object { $_ -cmatch '^\s+REFUSED\s' })
  if (($r.Code -eq 1) -and $refusedLines.Count) {
    Stop-Run 16 "the gate refused: a file that would be published holds a private item, or the knowledge page is not the public product of gen_okf.py (publish_gate.py ended with exit code 1). The kind and the place of each finding are printed above; no value is printed in full. Take the item out of the source the file is built from - or, if the owner decides that the value is public, add its exact value to the allow-list in publish_gate.py, with the reason - and run the command again."
  }
  if ($r.Code -eq 1) {
    Stop-Run 16 "the gate failed: publish_gate.py ended with exit code 1 and named no file that it refuses. That is not a verdict about the files - the gate did not run as it should (an error while Python loaded it, or another program under its name); its last lines are printed above. A file that was not checked is not published."
  }
  Stop-Run 16 ("the gate could not do its work (publish_gate.py ended with exit code {0}): a file could not be read, the private word list is missing or empty, or the gate's own patterns no longer find their samples. A file that was not checked is not published." -f $r.Code)
}
$passLine = ("publish gate: PASSED - no private item in {0} file(s)." -f $plan.Count)
if (@($gateOut | Where-Object { $_.Trim() -ceq $passLine }).Count -ne 1) {
  Stop-Run 16 ("publish_gate.py ended with exit code 0 and did not print the line it closes a passed run with ('{0}'). Exit code 0 alone is not accepted - an empty file under the name of the gate ends with exit code 0 as well. A file that was not checked is not published." -f $passLine)
}

# Is the file still, byte for byte, the one the gate read? (The workstation is shared: a build of another
# job can replace a file between the gate and the copy.)
function Test-Gated([string]$Path) {
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $false }
  return ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -eq $script:Gated[$Path])
}

# ================================================================================ step 8: copy and site check
Say ""
if (-not $Publish) {
  if ($DryRun) {
    foreach ($c in $plan) { Say ("What if: with -Publish, would copy {0} -> {1}" -f $c[0], $c[1]) }
    Say ("What if: with -Publish, would then ask the origin {0} over ssh on the host of the copy target for the three files and compare the build stamp of the page, and check that {1} answers with the login of Cloudflare Access" -f $OriginUrl, $SiteUrl)
    Show-WarningsAgain
    Say ("DRY RUN FINISHED: every selftest passed, the build succeeded in {0} and the gate found no private item in the three files. Nothing was published; the benchmark directory was not changed." -f $BuildDir)
  } else {
    Show-WarningsAgain
    Say "[8] -Publish was not given: NOT PUBLISHED. The three files were built and nothing was copied."
    Say "    To publish: run the same command with -Publish (it runs every check again on the files as they then are)."
  }
  exit 0
}
if ($DryRun) {
  Say "[8] dry run (-WhatIf): the copy plan, not carried out"
  foreach ($c in $plan) { Say ("What if: would copy {0} -> {1}" -f $c[0], $c[1]) }
  Say ("What if: would then ask the origin {0} over ssh on {1} for the three files and compare the build stamp of the page, and check that {2} answers with the login of Cloudflare Access" -f $OriginUrl, $OriginHost, $SiteUrl)
  Show-WarningsAgain
  Say ("DRY RUN FINISHED: every selftest passed, the build succeeded in {0} and the gate found no private item in the three files. Nothing was published; the benchmark directory was not changed." -f $BuildDir)
  exit 0
}

# One copy. Sets $script:CopyExit (0 = copied). A TEST RUN never starts the copy tool: it records the
# step in the marker file, and "fails" at the copy the test names with -TestCopyFailAt.
$script:CopyExit = 0
function Copy-ToSite([string]$Source, [string]$Destination, [int]$Index) {
  if ($TestRun) {
    $failed = ($TestCopyFailAt -eq $Index)
    if ($TestMarker) { Add-Content -LiteralPath $TestMarker -Value ("{0} {1} -> {2}" -f $(if ($failed) { "COPY-FAILED" } else { "COPY" }), $Source, $Destination) -Encoding UTF8 }
    $script:CopyExit = $(if ($failed) { 7 } else { 0 })
    return
  }
  & $CopyTool $Source $Destination
  $script:CopyExit = $LASTEXITCODE
}

# Step 9 asks two questions (2026-12-12).
#   1. Does the ORIGIN serve what was copied? The static server on the GPU machine ($OriginUrl there) is asked
#      over ssh, on the host of the copy target ($OriginHost; the copy tool reaches the machine under the same
#      name), with curl.exe on that machine: the page must carry the build stamp of the file that was copied
#      (the same <meta name="bench-build"> as the built page), and the PDF and the knowledge page must be there
#      (status 200). (The static server has died while a served file was being replaced more than once; the
#      copy succeeds either way, so the only proof that the new page is served is to ask for it.)
#   2. Is the ACCESS GATE in place? The public address ($SiteUrl) is asked for the three files as an anonymous
#      visitor asks, without following a redirect: each answer must be 302 to the login of Cloudflare Access
#      (https, a host under cloudflareaccess.com, the path /cdn-cgi/access/login). A 200 means the site is open
#      to anyone. No credential of any kind is sent: the gate is seen as a visitor sees it.
# Until 2026-12-12 step 9 asked the public address for the three files. Since 2026-12-11 the site is behind
# Cloudflare Access (the owner's decision: a one-time code by e-mail), so the public address answers every
# anonymous request with the redirect to the login, and every publication stopped after the copy.
# A TEST RUN starts neither ssh nor a request: Request-Origin and Request-Public record each attempt in the
# marker file and give the answer the test named (-TestSiteAnswer, -TestOriginStamp, -TestHeadFailures,
# -TestPublicAnswer). What an answer MEANS is decided by the same functions in a test run and in a real one
# (Test-OriginAnswer, Test-PublicAnswer).
#
# EVERY request is repeated when it fails: up to $SiteAttempts attempts, $SitePauseSec seconds apart
# (Invoke-SiteAsk). The files are on the site by then, so a request that fails once - a connection reset,
# a TLS handshake that does not complete - must not fail the publication. Until the fifth external review
# (2026-12-09, finding 3.5) only the request for the page was repeated; the PDF and the knowledge page were
# asked for once each, and that reviewer saw such a single request fail and succeed a second later.
$SiteAttempts = 5
$SitePauseSec = 6

# One question to the site, asked again while the answer is not the wanted one. $Ask is ONE attempt (its
# argument: the number of the attempt); it returns "" when the site answered as it should, else the reason.
# -> "" as soon as an attempt succeeds; else the reason of the last attempt, with the number of attempts.
function Invoke-SiteAsk([scriptblock]$Ask, [int]$Attempts, [int]$PauseSec) {
  $reason = ""
  for ($attempt = 1; $attempt -le $Attempts; $attempt++) {
    $reason = [string](& $Ask $attempt)
    if (-not $reason) { return "" }
    if (($attempt -lt $Attempts) -and ($PauseSec -gt 0)) { Start-Sleep -Seconds $PauseSec }
  }
  return ("{0} ({1} attempts, {2} s apart)" -f $reason, $Attempts, $PauseSec)
}

# One request to the origin -> @{ Status = the HTTP status (0: no answer); Body = what was served; Error = why
# there is no answer ("" when there is one) }. $Head: a HEAD request (the PDF and the knowledge page), else a
# GET of the page, the status line and the headers in front of it. A TEST RUN records the attempt in the marker
# file and starts no ssh: the page is answered with a page that carries -TestOriginStamp (default: the stamp of
# this build), or fails with -TestSiteAnswer; the first -TestHeadFailures attempts at each further file fail.
function Request-Origin([string]$Url, [bool]$Head, [int]$Attempt) {
  if ($TestRun) {
    if ($Head) {
      $failed = ($Attempt -le $TestHeadFailures)
      if ($TestMarker) { Add-Content -LiteralPath $TestMarker -Value ("{0} {1} {2} attempt {3}" -f $(if ($failed) { "ORIGIN-HEAD-FAILED" } else { "ORIGIN-HEAD" }), $OriginHost, $Url, $Attempt) -Encoding UTF8 }
      if ($failed) { return @{ Status = 0; Body = ""; Error = ("simulated failure of attempt {0}" -f $Attempt) } }
      return @{ Status = 200; Body = ""; Error = "" }
    }
    if ($TestMarker) { Add-Content -LiteralPath $TestMarker -Value ("ORIGIN-PAGE {0} {1} attempt {2}" -f $OriginHost, $Url, $Attempt) -Encoding UTF8 }
    if ($TestSiteAnswer) { return @{ Status = 0; Body = ""; Error = $TestSiteAnswer } }
    $served = $(if ($TestOriginStamp) { $TestOriginStamp } else { $stamp })
    return @{ Status = 200; Body = ('<html><head><meta name="bench-build" content="{0}"></head><body>stub page</body></html>' -f $served); Error = "" }
  }
  # ssh without input (-n), without a prompt (BatchMode) and with a bounded wait for the connection; on the GPU machine curl.exe,
  # silent, with a time limit. ssh ends with the exit code of curl.exe (7: no connection to the origin, 28: no
  # answer in time), or with its own (255: no connection to the machine).
  $curl = $(if ($Head) { "-s -I -m 30" } else { "-s -i -m 60" })
  $r = Invoke-Step $SshTool ('-n -o BatchMode=yes -o ConnectTimeout=20 {0} curl.exe {1} {2}' -f $OriginHost, $curl, $Url) ("site_origin_{0}_{1}" -f ($Url -replace '[^A-Za-z0-9]+', '_'), $Attempt) 3
  if ($r.TimedOut) { return @{ Status = 0; Body = ""; Error = "ssh did not end within 3 minutes and was stopped" } }
  if ($r.Code -ne 0) {
    $last = ""
    if (Test-Path -LiteralPath $r.Err) { $last = (@(Get-Content -LiteralPath $r.Err -Tail 1 -Encoding UTF8) -join " ").Trim() }
    if ($r.Code -eq -1) { return @{ Status = 0; Body = ""; Error = ("ssh could not be started: {0}" -f $last) } }
    return @{ Status = 0; Body = ""; Error = ("ssh ended with exit code {0} (of curl.exe on the GPU machine, or of ssh){1}" -f $r.Code, $(if ($last) { ": " + $last } else { "" })) }
  }
  $out = ""
  # Read with FileShare ReadWrite, not with ReadAllText: ssh to the GPU machine can go through a ProxyCommand
  # (cloudflared), a child that inherits ssh's standard output - this file - and may hold it open for a moment after
  # ssh has ended. ReadAllText then fails with "being used by another process" (the first real publish run with
  # step 9, 2026-12-12). ssh has ended, so what it printed is all there; a few tries cover any other short hold.
  if (Test-Path -LiteralPath $r.Out) {
    for ($try = 1; $true; $try++) {
      try {
        $fs = [IO.FileStream]::new($r.Out, [IO.FileMode]::Open, [IO.FileAccess]::Read, ([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete))
        try { $out = [IO.StreamReader]::new($fs, [Text.Encoding]::UTF8).ReadToEnd() } finally { $fs.Dispose() }
        break
      } catch {
        if ($try -ge 10) { return @{ Status = 0; Body = ""; Error = ("the answer that ssh printed could not be read: {0}" -f $_.Exception.Message) } }
        Start-Sleep -Milliseconds 500
      }
    }
  }
  $m = [regex]::Match($out, '^HTTP/\S+\s+(\d{3})')
  if (-not $m.Success) { return @{ Status = 0; Body = ""; Error = "the answer has no HTTP status line" } }
  $body = ""
  $sep = [regex]::Match($out, '\r?\n\r?\n')
  if ($sep.Success) { $body = $out.Substring($sep.Index + $sep.Length) }
  return @{ Status = [int]$m.Groups[1].Value; Body = $body; Error = "" }
}

# What an answer of the origin means -> "" when it is the one wanted, else the reason. $Page: the answer to the
# GET of the page, which must carry the build stamp of the file that was copied, exactly; else the answer for a
# further file, which must be there. The same in a test run and in a real one.
function Test-OriginAnswer($A, [string]$Url, [bool]$Page) {
  $where = ("{0} (the origin, asked over ssh on {1})" -f $Url, $OriginHost)
  if ($A.Error) { return ("{0} does not answer: {1}" -f $where, $A.Error) }
  if ($A.Status -ne 200) { return ("{0} answers with status {1}" -f $where, $A.Status) }
  if ($Page) {
    $served = [regex]::Match([string]$A.Body, '<meta name="bench-build" content="([^"]*)"')
    if ((-not $served.Success) -or ($served.Groups[1].Value -cne $stamp)) {
      return ("{0}: the page served there does not carry the build stamp of the file that was copied (an older page, or another one)" -f $where)
    }
  }
  return ""
}

# One anonymous request to the public address, without following a redirect -> @{ Status (0: no answer);
# Location; Error }. No credential and no cookie is sent. A TEST RUN records the attempt in the marker file and
# sends no request: it answers -TestPublicAnswer ("STATUS [LOCATION]", or a text that is no status: the address
# does not answer), and without it 302 to the login of a made-up team of Cloudflare Access.
function Request-Public([string]$Url, [int]$Attempt) {
  if ($TestRun) {
    if ($TestMarker) { Add-Content -LiteralPath $TestMarker -Value ("PUBLIC {0} attempt {1}" -f $Url, $Attempt) -Encoding UTF8 }
    $answer = $TestPublicAnswer
    if (-not $answer) { $answer = ("302 https://plantedteam.cloudflareaccess.com/cdn-cgi/access/login/{0}?kid=0&redirect_url=%2F" -f ([Uri]$SiteUrl).Host) }
    $m = [regex]::Match($answer, '^\s*(\d{3})(?:\s+(\S+))?\s*$')
    if (-not $m.Success) { return @{ Status = 0; Location = ""; Error = $answer } }
    return @{ Status = [int]$m.Groups[1].Value; Location = $m.Groups[2].Value; Error = "" }
  }
  $resp = $null
  try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    $req = [Net.WebRequest]::Create($Url)
    $req.AllowAutoRedirect = $false
    $req.Method = "GET"
    $req.Timeout = 30000
    $req.Headers.Add("Cache-Control", "no-cache")
    try {
      $resp = $req.GetResponse()
    } catch {
      # an answer with an error status (4xx, 5xx) comes as an exception that holds the answer
      $ex = $_.Exception
      while (($null -ne $ex) -and (-not ($ex -is [Net.WebException]))) { $ex = $ex.InnerException }
      if (($null -eq $ex) -or ($null -eq $ex.Response)) { throw }
      $resp = $ex.Response
    }
    return @{ Status = [int]$resp.StatusCode; Location = [string]$resp.Headers["Location"]; Error = "" }
  } catch {
    return @{ Status = 0; Location = ""; Error = $_.Exception.Message }
  } finally {
    if ($null -ne $resp) { $resp.Close() }
  }
}

# What an answer of the public address means -> "" when it is the redirect to the login of Cloudflare Access,
# else the reason. The host of a login is not printed (it names the team). The same in a test run and in a real one.
function Test-PublicAnswer($A, [string]$Url) {
  if ($A.Error) { return ("{0} does not answer: {1}" -f $Url, $A.Error) }
  if ($A.Status -eq 200) { return ("{0} answers with status 200 and no login: THE ACCESS GATE IS NOT IN PLACE, the site is open to anyone (it is behind Cloudflare Access since 2026-12-11)" -f $Url) }
  if ($A.Status -ne 302) { return ("{0} answers with status {1}, not with the redirect to the login of Cloudflare Access" -f $Url, $A.Status) }
  $u = $null
  if (-not [Uri]::TryCreate([string]$A.Location, [UriKind]::Absolute, [ref]$u)) { return ("{0} answers 302 without an absolute address to go to: not the login of Cloudflare Access" -f $Url) }
  $access = $u.Host.ToLowerInvariant().EndsWith(".cloudflareaccess.com", [StringComparison]::Ordinal)
  if (($u.Scheme -ne "https") -or (-not $access) -or (-not $u.AbsolutePath.StartsWith("/cdn-cgi/access/login", [StringComparison]::Ordinal))) {
    return ("{0} answers 302, and not to the login of Cloudflare Access (https, a host under cloudflareaccess.com, the path /cdn-cgi/access/login): to {1}://{2}{3}" -f $Url, $u.Scheme, $(if ($access) { "<a host under cloudflareaccess.com>" } else { $u.Host }), $u.AbsolutePath)
  }
  return ""
}

# Step 9, the first question: the page, then the PDF and the knowledge page, at the origin. -> "" or the reason.
# The same loop in a real run and in a test run - only the single attempt differs, and a test run does not pause.
function Test-Origin {
  $pause = $(if ($TestRun) { 0 } else { $SitePauseSec })
  $pageUrl = $OriginUrl.TrimEnd('/') + "/"
  $why = Invoke-SiteAsk { param($n) Test-OriginAnswer (Request-Origin $pageUrl $false $n) $pageUrl $true } $SiteAttempts $pause
  if ($why) { return $why }
  foreach ($f in @($PublishedFiles | Select-Object -Skip 1)) {
    $u = $OriginUrl.TrimEnd('/') + "/" + $f[1]
    $why = Invoke-SiteAsk { param($n) Test-OriginAnswer (Request-Origin $u $true $n) $u $false } $SiteAttempts $pause
    if ($why) { return $why }
  }
  return ""
}

# Step 9, the second question: the three files at the public address, each answered with the login of the gate.
function Test-Gate {
  $pause = $(if ($TestRun) { 0 } else { $SitePauseSec })
  foreach ($f in $PublishedFiles) {
    $u = $SiteUrl.TrimEnd('/') + "/" + $(if ($f[1] -eq "index.html") { "" } else { $f[1] })
    $why = Invoke-SiteAsk { param($n) Test-PublicAnswer (Request-Public $u $n) $u } $SiteAttempts $pause
    if ($why) { return $why }
  }
  return ""
}

# Before anything is copied: all three files must still be the ones the gate read. A file that changed
# after the gate was started was not checked; the run stops while the site is still untouched.
$changedSince = @($plan | Where-Object { -not (Test-Gated $_[0]) } | ForEach-Object { $_[2] })
if ($changedSince.Count) {
  Stop-Run 16 ("{0} file(s) changed after the gate had read them: {1}. What would be copied is not what was checked. Run the command again." -f $changedSince.Count, ($changedSince -join ", "))
}
Say ("[8] copying the three files to {0}{1}" -f $Target, $(if ($TestRun) { "   [TEST RUN: recorded, not carried out]" } else { "" }))
$script:CopyState = @{ Done = @(); Failed = ""; Changed = ""; Pending = @($plan | ForEach-Object { $_[2] }) }
$k = 0
foreach ($c in $plan) {
  $k++
  $script:CopyState.Pending = @($script:CopyState.Pending | Where-Object { $_ -ne $c[2] })
  # ... and each file once more, directly in front of its own copy. (A TEST RUN can make the file change here.)
  if ($TestRun -and ($TestChangeBeforeCopy -eq $k)) { Add-Content -LiteralPath $c[0] -Value " " -Encoding Ascii }
  if (-not (Test-Gated $c[0])) {
    $script:CopyState.Changed = $c[2]
    Stop-Run 14 ("{0} changed after the gate had read it (file {1} of {2}); it was not copied. Run the command again: a complete run replaces all three files." -f $c[2], $k, $plan.Count)
  }
  Say ("    {0} -> {1}" -f $c[0], $c[1])
  Copy-ToSite $c[0] $c[1] $k
  if ($script:CopyExit -ne 0) {
    $script:CopyState.Failed = $c[2]
    Stop-Run 14 ("the copy of {0} to {1} ended with exit code {2} (file {3} of {4}). Repair the connection and run the command again: a complete run replaces all three files." -f $c[2], $c[1], $script:CopyExit, $k, $plan.Count)
  }
  $script:CopyState.Done = @($script:CopyState.Done) + $c[2]
}
Say "    copied"

Say ("[9] asking the origin {0} over ssh on {1}{2}" -f $OriginUrl, $OriginHost, $(if ($TestRun) { "   [TEST RUN: recorded, not carried out]" } else { "" }))
$why = Test-Origin
if ($why) {
  Say "    If the static server on the GPU machine is down, restart it there."
  Stop-Run 15 ("the files were copied, but the origin was not seen serving them: {0}." -f $why)
}
Say ("    the origin serves the page with build stamp: {0}, and the PDF and the knowledge page" -f $stamp)
Say ("[9] asking {0} as an anonymous visitor: the access gate (Cloudflare Access) must answer with its login{1}" -f $SiteUrl, $(if ($TestRun) { "   [TEST RUN: recorded, not carried out]" } else { "" }))
$why = Test-Gate
if ($why) {
  Say "    The site is to be reached through Cloudflare Access only (the owner's decision of 2026-12-11). Check the access application of the site in Cloudflare."
  Stop-Run 17 ("the files were copied and the origin serves them, but the public address does not show the access gate: {0}." -f $why)
}
Say "    the public address answers with the redirect to the login of Cloudflare Access: the gate is in place"
if ($TestRun) {
  Show-WarningsAgain
  Say "TEST RUN FINISHED: the copy step was reached."
  exit 0
}
Say ""
Show-WarningsAgain
Say "PUBLISHED."
exit 0
