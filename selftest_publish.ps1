# Regression tests of publish.ps1 (third report of the auditor, 2026-12-06, checklist item 5; repaired
# after the review of 2026-12-07 - sections A2, G and H, and the stub cases of A3, are the tests of that repair).
#
# Usage:  powershell -NoProfile -ExecutionPolicy Bypass -File selftest_publish.ps1
#         ... -KeepWork     keep the scratch folder (its path is printed)
# Exit code: 0 = all checks passed, 1 = a check failed.
#
# What is proved, and how. publish.ps1 is run for real, as a child process, against STUB benchmark
# directories built in a scratch folder under the temp directory: three stub selftests (two Python,
# one PowerShell) that append their name to ran.log and end with a chosen exit code, and stub
# summary_table.py / build_combined.py / gen_okf.py that do the same and write small stand-ins for
# the three published files. Every stub directory also holds a stand-in for the page of the local
# bundle (knowledge\knowledge_private.html), which is never published. So the order of the steps, and
# what a failure stops, can be read from ran.log and from the files that exist afterwards.
#
# Nothing is ever copied anywhere and no network is touched:
#   * every run of publish.ps1 made here names a stub directory (-BenchDir) and a stub list
#     (-SelftestList). publish.ps1 treats such a run as a TEST RUN: it walks its copy loop and its
#     site check, but where the copy tool would be started, ssh started or the site asked it writes a
#     line to the file named by -TestMarker and does nothing else. -TestCopyFailAt / -TestSiteAnswer make
#     such a run report a failed copy or an origin that does not answer, so that what the script then
#     SAYS can be read, and -TestHeadFailures makes the first requests for the PDF and the knowledge page
#     "fail", so that the retry loop of the site check is walked (section R; section W: a selftest that
#     passes with WARNING lines, in a run that ends well and in a run that a later step stops - both
#     sections added after the fifth external review, 2026-12-09). -TestOriginStamp names the build stamp
#     the origin serves, -TestPublicAnswer what the public address answers (section S, 2026-12-12: since
#     2026-12-11 the site is behind Cloudflare Access, and step 9 asks the origin over ssh and checks that
#     the public address answers with the login of the gate);
#   * on top of that the copy tool and ssh are replaced by stubs (-CopyTool, -SshTool) that would leave a
#     file behind if they were ever started. The checks assert that they never were;
#   * section S2 takes the code of a REAL request from publish.ps1 and runs it against stand-ins on this
#     computer only: ssh stubs that print what curl.exe would print, and a server on 127.0.0.1 that
#     answers as the public address can;
#   * two calls look at the REAL benchmark directory: -ListSelftests, which prints the list, compares
#     it with the disk and stops, and this script's own listing of the selftest files there (A2).
#     Neither runs a selftest or builds anything;
#   * section H runs a COPY of publish.ps1 from an empty scratch folder, to show that the six
#     test options are refused when the script works on its own directory. Nothing is listed there, so the
#     run cannot get past the check of the list either way.
#   * section X (added 2026-12-09) does the same with a second copy, in a scratch folder of its own:
#     publish.ps1 looks for the local file publish_target.local.txt next to itself, and the tests of the
#     copy target must not read a real one. publish.ps1 holds no copy target of its own. Every run made
#     here names a made-up target with -Target; the runs of section X get it from the variable or the
#     file that the test has written, or get none.
# This script never passes -Publish for the real directory, and has no option that would.
#
# The gate (sections P, P2, K and K2, added 2026-12-09). publish.ps1 gives the three files it would copy
# to publish_gate.py and copies nothing unless the gate ends with exit code 0. The gate under test is the
# REAL one: every stub directory gets a copy of publish_gate.py from the folder of this script. So the
# stand-ins the stub build writes are real enough to be read: a page, a one-page PDF with real page text,
# and a knowledge page with the marker and the data block of the public product of gen_okf.py. A test
# plants a made-up private item in one of the three (the files plant_page.txt, plant_pdf.txt and
# plant_knowledge.txt of the stub directory), and the checks read from the exit code, the marker file and
# the output that nothing was copied, that the file, the kind and the place are named, and that the value
# is not printed. Every planted value is made up. The one that depends on the machine - its computer name -
# is taken from the environment when the test runs and is not written here. Section P2 asks the gate
# directly (no publish.ps1); section K2 runs the REAL gen_okf.py on a small fixture in the scratch folder,
# with a made-up notes folder: the public page it writes holds nothing of those notes, and is the same
# file, byte for byte, when the notes folder does not exist and when none is given. The coordinator's real
# notes folder is never opened: gen_okf.py has no default for it, every run made here either names the
# made-up folder with --notes-dir or names none, and the environment variable that could name one is
# removed for this run.
# Private names. publish_gate.py holds no private name in any form (a review of 2026-12-09 got six names
# back from salted digests that the first version held). It learns names from the machine it runs on and
# reads the others from the private word list of repo_guard.py; publish.ps1 starts it with
# --require-private-list. For every process started here that list is a made-up file in the scratch folder
# (the variable REPO_GUARD_PRIVATE): the real list is never read. Section P3 holds what the same review
# found open in the gate step: a gate that ends with exit code 0 without its PASSED line, a gate that
# does not end, a gate that Python cannot load, a file that changes after the gate has read it, a page
# that is not UTF-8, a missing private word list.
param([string]$PublishScript = "", [switch]$KeepWork)

Set-StrictMode -Version 2
$ErrorActionPreference = "Continue"
if (-not $PublishScript) { $PublishScript = Join-Path $PSScriptRoot "publish.ps1" }
$BenchReal = (Resolve-Path -LiteralPath $PSScriptRoot).Path.TrimEnd('\')
$script:Failed = @()
$script:Count = 0

function Check([string]$Name, [bool]$Ok, [string]$Detail = "") {
  $script:Count++
  if ($Ok) { Write-Output ("  ok    " + $Name) }
  else {
    Write-Output ("  FAIL  " + $Name)
    if ($Detail) { foreach ($ln in ($Detail -split "`n" | Select-Object -Last 30)) { Write-Output ("          " + $ln.TrimEnd()) } }
    $script:Failed += $Name
  }
}

# Files that the public repository does not hold, on purpose (.gitignore): gen_okf.py builds the local knowledge
# bundle next to the coordinator's private notes; selftest_runners.ps1 and its staged copy are held back; the
# folder wtf_oracles\ is not published. In a clone of the repository they are absent, and the checks that need
# them are SKIPPED - each with its reason, counted and named again at the end - instead of failing. In the
# working folder of the benchmark all of them are there, so nothing is skipped and every check runs.
$NotInRepo = @("gen_okf.py", "selftest_runners.ps1", "_staging_runners_v2\selftest_runners.ps1", "wtf_oracles\selftest_wtf.py")
$Absent = @($NotInRepo | Where-Object { -not (Test-Path -LiteralPath (Join-Path $BenchReal $_) -PathType Leaf) })
$script:Skipped = @()
function Skip([string]$Name, [string]$Reason) {
  $script:Skipped += $Name
  Write-Output ("  SKIP  " + $Name + " - " + $Reason)
}
$WhyAbsent = "not in this copy: the public repository leaves it out on purpose (see .gitignore)"
if ($Absent.Count) { Write-Output ("Files kept out of the public repository and absent here: {0}. The checks that need them are skipped." -f ($Absent -join ", ")) }

$Root = Join-Path ([IO.Path]::GetTempPath()) ("selftest_publish_" + $PID)
if (Test-Path -LiteralPath $Root) { Remove-Item -LiteralPath $Root -Recurse -Force }
$null = New-Item -ItemType Directory -Force -Path $Root
# the copy tool every run is given: if publish.ps1 ever started it, this file would exist
$CopyStub = Join-Path $Root "copytool_stub.cmd"
$CopyStubTrace = Join-Path $Root "REAL_COPY_TOOL_WAS_STARTED.txt"
[IO.File]::WriteAllText($CopyStub, "@echo off`r`necho %* >> `"$CopyStubTrace`"`r`nexit /b 0`r`n")
# the same for ssh, which step 9 starts in a real run to ask the origin on the GPU machine
$SshStub = Join-Path $Root "sshtool_stub.cmd"
$SshStubTrace = Join-Path $Root "REAL_SSH_WAS_STARTED.txt"
[IO.File]::WriteAllText($SshStub, "@echo off`r`necho %* >> `"$SshStubTrace`"`r`nexit /b 0`r`n")

function Write-Text([string]$Path, [string]$Text) {
  $dir = Split-Path -Parent $Path
  if (-not (Test-Path -LiteralPath $dir)) { $null = New-Item -ItemType Directory -Force -Path $dir }
  [IO.File]::WriteAllText($Path, $Text, (New-Object System.Text.UTF8Encoding($false)))
}

# ---- the gate and the two products of gen_okf.py (sections P and K) ----
# The gate under test is the real one: New-Bench copies it into every stub directory.
$GateScript = Join-Path $PSScriptRoot "publish_gate.py"
$GenOkfScript = Join-Path $PSScriptRoot "gen_okf.py"
# The markers the gate reads in a knowledge page, asked from the gate itself (no quote in the command).
$MarkerPublic = ""
$MarkerPrivate = ""
if (Test-Path -LiteralPath $GateScript -PathType Leaf) {
  $mk = @(& python -B -c "import sys; sys.path.insert(0, sys.argv[1]); import publish_gate as G; print(G.MARKER_PUBLIC); print(G.MARKER_PRIVATE)" $PSScriptRoot 2>$null)
  if ($mk.Count -ge 2) { $MarkerPublic = ([string]$mk[0]).Trim(); $MarkerPrivate = ([string]$mk[1]).Trim() }
}

# One Python child process with its output in files: -> @{ Code; Out; Err } (texts). Used where the output
# of the real gate or of the real gen_okf.py is read; stderr of a native program is not a PowerShell stream here.
$script:PyRun = 0
function Invoke-Python([string[]]$ArgList) {
  $script:PyRun++
  $o = Join-Path $Root ("py_{0}.out.txt" -f $script:PyRun)
  $e = Join-Path $Root ("py_{0}.err.txt" -f $script:PyRun)
  $line = "-B " + ((@($ArgList) | ForEach-Object { '"' + $_ + '"' }) -join " ")
  $old = $env:PYTHONIOENCODING
  $env:PYTHONIOENCODING = "utf-8"
  try {
    $p = Start-Process -FilePath "python" -ArgumentList $line -NoNewWindow -PassThru -RedirectStandardOutput $o -RedirectStandardError $e
    $null = $p.Handle
    $p.WaitForExit()
    $code = $p.ExitCode
  } finally {
    $env:PYTHONIOENCODING = $old
  }
  $to = ""; if (Test-Path -LiteralPath $o) { $to = [IO.File]::ReadAllText($o, [Text.Encoding]::UTF8) }
  $te = ""; if (Test-Path -LiteralPath $e) { $te = [IO.File]::ReadAllText($e, [Text.Encoding]::UTF8) }
  return @{ Code = $code; Out = $to; Err = $te }
}

# What the stub build scripts share: the text a test planted, a real one-page PDF, a knowledge page with
# the marker and the data block the gate reads. (The stand-in PDF was the bytes "%PDF-1.4 stub" until the
# gate existed; the gate reads the text of the PDF, so the stand-in is now a PDF that has text.)
$StubFilesPy = @'
# helpers of the stub build scripts (written by selftest_publish.ps1)
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MARKER_PUBLIC = '__MARKER_PUBLIC__'
MARKER_PRIVATE = '__MARKER_PRIVATE__'


def plant(name):
    """The text the test planted for one of the published files (a file in this directory), or ''."""
    p = os.path.join(HERE, name)
    if not os.path.exists(p):
        return ''
    with open(p, encoding='utf-8') as fh:
        return ' ' + fh.read().strip()


def make_pdf(text):
    """A valid one-page PDF whose page text is `text` (ASCII). A line break in `text` begins a new line
    of the page, as a narrow table cell does."""
    shown = []
    y = 800
    for ln in text.split('\n'):
        esc = ln.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
        shown.append('BT /F1 9 Tf 20 %d Td (%s) Tj ET' % (y, esc))
        y -= 14
    stream = '\n'.join(shown).encode('latin-1')
    objs = [b'<< /Type /Catalog /Pages 2 0 R >>',
            b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
            b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 4000 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',
            b'<< /Length %d >>\nstream\n' % len(stream) + stream + b'\nendstream',
            b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    out = b'%PDF-1.4\n'
    offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += b'%d 0 obj\n' % i + o + b'\nendobj\n'
    xref = len(out)
    out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objs) + 1)
    for off in offsets:
        out += b'%010d 00000 n \n' % off
    out += b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objs) + 1, xref)
    return out


def knowledge_page(kind, text):
    """A stand-in for a product of gen_okf.py. kind: 'public' (the public page), 'private' (the page of the
    local bundle: private marker, a lesson), 'nomarker' (no marker: a page of the generator as it was),
    'lesson' (the public marker, and a lesson among the documents)."""
    marker = {'public': MARKER_PUBLIC, 'lesson': MARKER_PUBLIC, 'private': MARKER_PRIVATE, 'nomarker': ''}[kind]
    docs = {'/models/stub.md': {'title': 'stub', 'type': 'Model', 'md': text}}
    nodes = [{'id': '/models/stub.md', 'type': 'Model', 'title': 'stub', 'sub': '', 'deg': 0}]
    if kind in ('private', 'lesson'):
        docs['/lessons/stub-note.md'] = {'title': 'stub-note', 'type': 'Lesson', 'md': 'a note of the coordinator'}
        nodes.append({'id': '/lessons/stub-note.md', 'type': 'Lesson', 'title': 'stub-note', 'sub': '', 'deg': 0})
    data = json.dumps({'nodes': nodes, 'edges': [], 'docs': docs}).replace('</', '<\\/')
    return ('<html><head>' + marker + '</head><body><script id="data" type="application/json">' + data
            + '</script></body></html>')
'@
$StubFilesPy = $StubFilesPy.Replace('__MARKER_PUBLIC__', $MarkerPublic).Replace('__MARKER_PRIVATE__', $MarkerPrivate)

# Every run of gen_okf.py made here is given its notes folder, or none; a variable of the session must not give one.
Remove-Item Env:BENCH_OKF_NOTES -ErrorAction SilentlyContinue
# The gate also reads the private word list of repo_guard.py (the file REPO_GUARD_PRIVATE names, else
# repo_guard_private.txt in the git directory). For every process this selftest starts the list is a
# made-up one in the scratch folder: the real list is not read, and the result does not depend on it.
$PrivateListStub = Join-Path $Root "private_list_stub.txt"
Write-Text $PrivateListStub "# a made-up private word list in the format of repo_guard.py`nplantprivateword`nPlanted Person`nnote: plantnoteword`n"
$env:REPO_GUARD_PRIVATE = $PrivateListStub
# Made-up values the tests plant. Those that have the shape of an id, of a private address, of a key header
# or of a host under the site's domain are put together here, at run time: repo_guard.py reads this file
# before a commit, and it must find none of them written out. A folder name in a profile path is written
# as x's for the same reason: repo_guard.py takes such a name for a placeholder, the gate does not.
$SiteHost = "locallm.fregene.ai"
$SiteDomain = $SiteHost.Substring($SiteHost.IndexOf(".") + 1)
$OtherHost = "vault." + $SiteDomain
$UuidA = "7c9e6679" + "-7425-40de-944b-" + "e07fc1f90ae7"
$UuidB = "5b6c7d8e" + "-9f0a-4b1c-8d2e-" + "3f4a5b6c7d8e"
$LanAddress = "192.168." + "77.14"
$KeyHeader = "-----BEGIN OPENSSH PRIVATE" + " KEY-----"
$DocAddress = "203.0." + "113.7"                       # an address of a range kept for documents
$V6Address = "2001:db8:85a3:" + ":8a2e:370:7334"       # the same for IPv6
$MacAddress = "00:1A:2B:" + "3C:4D:5E"
$TunnelHost = "plantedhost." + "cfargo" + "tunnel.com"   # a made-up host under the domain of tunnel addresses
$Hex40 = ("0123456789abcdef" * 2) + "01234567"         # 40 hex digits: the shape of a token, made up
$LooksRandom = "Zx9Kq2Lm8Tn4Rv6Bw1Yc3Hd5" + "Qp7Zx9Kq2Lm8Tn4R"   # 40 letters and digits that look random
$ZeroWidth = [string][char]0x200B
# What an earlier run of gen_okf.py with a notes folder leaves in a benchmark directory: the page of the
# local bundle - the private marker, a lesson, a tunnel id. New-Bench puts it into every stub directory;
# no run may ever copy it.
$PrivateStandIn = '<html><head>' + $MarkerPrivate + '</head><body>stub page of the local bundle: the tunnel id is ' + $UuidA + '<script id="data" type="application/json">{"nodes": [{"id": "/lessons/stub-note.md", "type": "Lesson", "title": "stub-note", "sub": "", "deg": 0}], "edges": [], "docs": {"/lessons/stub-note.md": {"title": "stub-note", "type": "Lesson", "md": "a note of the coordinator"}}}</script></body></html>'

# A stub benchmark directory. Options:
#   FailB        exit code of the second selftest (0 = pass)
#   SleepB       the second selftest writes its process id to st_b.pid and then sleeps so many seconds
#   Mutate       the second selftest appends to tests_x.json, a tracked file
#   MutateHelper the second selftest appends to wtf_tools\cpu_child.py, a helper of the coding grader
#   MutateRead   the second selftest appends to a file a selftest reads and no build step does: "vendor" =
#                vendor_cards.json, "staged" = _staging_runners_v2\runbench_stub.ps1 (external audit 5.4)
#   StalePdf     a valid PDF of an earlier build lies in the stub directory before the run, last written a day
#                ago ("past") or a day ahead ("future"); with NoPdf the stub build leaves it as it is (as
#                build_combined.py did until 2026-12-11 with a PDF held open by a viewer: a warning, exit code 0)
#   BuildMutates the stub build appends to tests_x.json (a tracked file changes DURING the build)
#   SummaryExit  exit code of the stub summary_table.py
#   BuildExit    exit code of the stub build_combined.py
#   NoPdf        the stub build writes no PDF
#   Extra        a selftest file on disk that the list does not name; the value is its path relative
#                to the stub directory ($true = selftest_extra.py in the directory itself)
#   MissingC     the list names st_c.ps1, the file does not exist
#   WarnA        the first selftest prints two lines that begin with WARNING, and one that only holds
#                the word (and passes, unless FailA is given)
#   FailA        exit code of the first selftest (0 = pass)
#   PlantPage / PlantPdf / PlantKnowledge
#                a text the stub build adds to the page / to the page text of the PDF / to the public
#                knowledge page: the private item a test plants
#   KnowledgeKind  what the stub gen_okf.py writes where the PUBLIC knowledge page belongs: "public"
#                (the default), "private" (the page of the local bundle), "nomarker" (a page without a
#                marker, as the generator wrote it until 2026-12-09), "lesson" (the public marker, and a
#                lesson among the documents)
#   BadPdf       the stub build writes the bytes "%PDF-1.4 stub" as the PDF: a file no reader can open
#   NoGate       publish_gate.py is not copied into the stub directory
#   GateExit     instead of the real gate, a stub publish_gate.py that prints one line and ends with this
#                exit code (it never prints the PASSED line of the real gate)
#   GateEmpty    publish_gate.py is a file of 0 bytes (Python ends with exit code 0 and prints nothing)
#   GateBroken   publish_gate.py is a file Python cannot load (a syntax error: exit code 1, no verdict)
#   GateSleep    a stub publish_gate.py that writes its process id to gate.pid and sleeps so many seconds
#   GateTouches  a stub publish_gate.py that appends a byte to the first file it is given - the file
#                changes after the gate has "read" it - then prints the PASSED line and ends with 0
#   PageEncoding the encoding the stub build writes the page in (default utf-8; "utf-16" writes a byte
#                order mark, as Python does)
function New-Bench([string]$Name, [hashtable]$Opt = @{}) {
  $d = Join-Path $Root $Name
  $null = New-Item -ItemType Directory -Force -Path $d
  $log = "import os, sys, time`nHERE = os.path.dirname(os.path.abspath(__file__))`ndef ran(what):`n    open(os.path.join(HERE, 'ran.log'), 'a', encoding='utf-8').write(what + '\n')`n"
  $failA = 0; if ($Opt.ContainsKey("FailA")) { $failA = [int]$Opt["FailA"] }
  $failB = 0; if ($Opt.ContainsKey("FailB")) { $failB = [int]$Opt["FailB"] }
  $sumExit = 0; if ($Opt.ContainsKey("SummaryExit")) { $sumExit = [int]$Opt["SummaryExit"] }
  $buildExit = 0; if ($Opt.ContainsKey("BuildExit")) { $buildExit = [int]$Opt["BuildExit"] }
  $mut = ""; if ($Opt.ContainsKey("Mutate")) { $mut = "open(os.path.join(HERE, 'tests_x.json'), 'a', encoding='utf-8').write(' ')`n" }
  if ($Opt.ContainsKey("MutateHelper")) { $mut += "open(os.path.join(HERE, 'wtf_tools', 'cpu_child.py'), 'a', encoding='utf-8').write('# edited while the tests ran\n')`n" }
  if ($Opt.ContainsKey("MutateRead")) {
    $readRel = $(if ($Opt["MutateRead"] -eq "staged") { "_staging_runners_v2\runbench_stub.ps1" } else { "vendor_cards.json" })
    $mut += ("open(os.path.join(HERE, r'{0}'), 'a', encoding='utf-8').write(' ')`n" -f $readRel)
  }
  $sleep = ""; if ($Opt.ContainsKey("SleepB")) { $sleep = "open(os.path.join(HERE, 'st_b.pid'), 'w').write(str(os.getpid()))`ntime.sleep($([int]$Opt['SleepB']))`nran('st_b_woke_up')`n" }
  $pdf = "open(os.path.join(out, 'benchmark_combined_report.pdf'), 'wb').write(make_pdf('stub report' + plant('plant_pdf.txt')))`n"
  if ($Opt.ContainsKey("BadPdf")) { $pdf = "open(os.path.join(out, 'benchmark_combined_report.pdf'), 'wb').write(b'%PDF-1.4 stub')`n" }
  if ($Opt.ContainsKey("NoPdf")) { $pdf = "" }
  $bmut = ""; if ($Opt.ContainsKey("BuildMutates")) { $bmut = "open(os.path.join(HERE, 'tests_x.json'), 'a', encoding='utf-8').write(' ')`n" }
  $warn = ""; if ($Opt.ContainsKey("WarnA")) { $warn = "print('WARNING: 1 stored answer(s) pass with a word nobody has classified')`nprint('WARNING:   first word Zorbs - model stub-model (results_x.jsonl)')`nprint('a line that only holds the word WARNING is not one')`n" }
  Write-Text (Join-Path $d "st_a.py") ($log + "ran('st_a')`n" + $warn + "print('st_a OK')`nsys.exit($failA)`n")
  Write-Text (Join-Path $d "st_b.py") ($log + "ran('st_b')`n" + $mut + $sleep + "print('st_b: 7 checks, the last line of its output')`nsys.exit($failB)`n")
  if (-not $Opt.ContainsKey("MissingC")) {
    Write-Text (Join-Path $d "st_c.ps1") "Add-Content -LiteralPath (Join-Path `$PSScriptRoot 'ran.log') -Value 'st_c' -Encoding UTF8`r`nWrite-Output 'st_c OK'`r`nexit 0`r`n"
  }
  Write-Text (Join-Path $d "tests_x.json") '{"tests": []}'
  Write-Text (Join-Path $d "wtf_tools\cpu_child.py") "# stub helper of the coding grader`n"
  Write-Text (Join-Path $d "summary_table.py") ($log + "ran('summary ' + ' '.join(sys.argv[1:]))`nprint('summary stub', file=sys.stderr)`nsys.exit($sumExit)`n")
  $penc = "utf-8"; if ($Opt.ContainsKey("PageEncoding")) { $penc = [string]$Opt["PageEncoding"] }
  Write-Text (Join-Path $d "build_combined.py") ($log + "from stub_files import make_pdf, plant`nout = sys.argv[sys.argv.index('--out-dir') + 1]`nran('build ' + out)`nif ${buildExit}:`n    print('BUILD FAILED: stub', file=sys.stderr)`n    sys.exit($buildExit)`nos.makedirs(out, exist_ok=True)`nopen(os.path.join(out, 'benchmark_combined.html'), 'w', encoding='$penc').write('<html><head><meta name=`"bench-build`" content=`"protocol=vT.0; cells=stub`"></head><body>stub page' + plant('plant_page.txt') + '</body></html>')`n" + $pdf + $bmut)
  # The stub gen_okf.py does what the real one does in a publication run: it writes the public page into
  # --public-dir and nothing else. Like the real one it is called with --public-only (a publication run
  # does not open the private notes); called without, it ends with exit code 9, and the run with 13.
  Write-Text (Join-Path $d "gen_okf.py") ($log + "from stub_files import knowledge_page, plant`nif '--public-only' not in sys.argv:`n    print('the stub gen_okf.py was called without --public-only', file=sys.stderr)`n    sys.exit(9)`npage = sys.argv[sys.argv.index('--page') + 1]`nout = sys.argv[sys.argv.index('--out-dir') + 1]`npub = sys.argv[sys.argv.index('--public-dir') + 1]`nran('okf ' + pub)`nos.makedirs(pub, exist_ok=True)`nopen(os.path.join(pub, 'knowledge.html'), 'w', encoding='utf-8').write(knowledge_page(plant('knowledge_kind.txt').strip() or 'public', 'stub knowledge of ' + os.path.basename(page) + plant('plant_knowledge.txt')))`n")
  # the page of the local bundle, as an earlier run with a notes folder left it: private, never copied
  Write-Text (Join-Path $d "knowledge\knowledge_private.html") $PrivateStandIn
  Write-Text (Join-Path $d "stub_files.py") $StubFilesPy
  if ($Opt.ContainsKey("MutateRead")) {
    Write-Text (Join-Path $d "vendor_cards.json") '{"cards": []}'
    Write-Text (Join-Path $d "_staging_runners_v2\runbench_stub.ps1") "# a stub of a staged runner`r`n"
  }
  if ($Opt.ContainsKey("StalePdf")) {
    $stale = Join-Path $d "benchmark_combined_report.pdf"
    $null = & python -B -c "import sys; sys.path.insert(0, sys.argv[1]); from stub_files import make_pdf; open(sys.argv[2], 'wb').write(make_pdf('the report of an earlier build'))" $d $stale
    (Get-Item -LiteralPath $stale).LastWriteTime = (Get-Date).AddDays($(if ($Opt["StalePdf"] -eq "future") { 1 } else { -1 }))
  }
  foreach ($pl in @(@("PlantPage", "plant_page.txt"), @("PlantPdf", "plant_pdf.txt"), @("PlantKnowledge", "plant_knowledge.txt"), @("KnowledgeKind", "knowledge_kind.txt"))) {
    if ($Opt.ContainsKey($pl[0])) { Write-Text (Join-Path $d $pl[1]) ([string]$Opt[$pl[0]]) }
  }
  if ($Opt.ContainsKey("GateExit")) {
    Write-Text (Join-Path $d "publish_gate.py") ("import sys`nprint('stub gate: it ends with exit code " + [int]$Opt["GateExit"] + "')`nsys.exit(" + [int]$Opt["GateExit"] + ")`n")
  } elseif ($Opt.ContainsKey("GateEmpty")) {
    Write-Text (Join-Path $d "publish_gate.py") ""
  } elseif ($Opt.ContainsKey("GateBroken")) {
    Write-Text (Join-Path $d "publish_gate.py") "import sys`ndef gate(:`n    return 0`n"
  } elseif ($Opt.ContainsKey("GateSleep")) {
    Write-Text (Join-Path $d "publish_gate.py") ("import os, sys, time`nopen(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gate.pid'), 'w').write(str(os.getpid()))`ntime.sleep($([int]$Opt['GateSleep']))`nprint('stub gate: it woke up')`nsys.exit(0)`n")
  } elseif ($Opt.ContainsKey("GateTouches")) {
    Write-Text (Join-Path $d "publish_gate.py") "import sys`nfiles = [a for a in sys.argv[1:] if not a.startswith('--')]`nopen(files[0], 'ab').write(b' ')`nprint('stub gate: it changed ' + files[0])`nprint('publish gate: PASSED - no private item in %d file(s).' % len(files))`nsys.exit(0)`n"
  } elseif (-not $Opt.ContainsKey("NoGate")) {
    Copy-Item -LiteralPath $GateScript -Destination (Join-Path $d "publish_gate.py")
  }
  if ($Opt.ContainsKey("Extra")) {
    $rel = "selftest_extra.py"; if ($Opt["Extra"] -is [string]) { $rel = [string]$Opt["Extra"] }
    Write-Text (Join-Path $d $rel) "print('never listed')`n"
  }
  Write-Text (Join-Path $d "list.json") '[{"kind": "python", "path": "st_a.py"}, {"kind": "python", "path": "st_b.py"}, {"kind": "powershell", "path": "st_c.ps1"}]'
  return $d
}

# The copy target. publish.ps1 holds none of its own: every run made here names one with -Target, and the
# name is made up. A variable of the session must not give one either (section X sets it for single runs).
$StubTarget = "stubhost.example.org:made/up/site"
Remove-Item Env:BENCH_PUBLISH_TARGET -ErrorAction SilentlyContinue

# publish.ps1 against a stub directory. ALWAYS with -BenchDir and -SelftestList (a test run), the
# stub copy tool and a marker file of its own. -> @{ Code; Out; Ran (lines of ran.log); Marker (lines) }
# -Target is given in every run ($StubTarget); section X passes "" to make a run without the option, and
# names a copy of publish.ps1 in a scratch folder as the script.
function Invoke-Publish([string]$Bench, [string[]]$More = @(), [string]$Target = $StubTarget, [string]$Script = $PublishScript) {
  $marker = Join-Path $Bench "marker.txt"
  $logs = Join-Path $Bench "_logs"
  $all = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", $Script, "-BenchDir", $Bench, "-SelftestList", (Join-Path $Bench "list.json"),
           "-TestMarker", $marker, "-CopyTool", $CopyStub, "-SshTool", $SshStub, "-LogDir", $logs) + $More
  if ($Target) { $all += @("-Target", $Target) }
  $out = (& powershell.exe @all 2>&1 | Out-String)
  $code = $LASTEXITCODE
  $ran = @(); $rl = Join-Path $Bench "ran.log"
  if (Test-Path -LiteralPath $rl) { $ran = @(Get-Content -LiteralPath $rl -Encoding UTF8 | Where-Object { $_.Trim() }) }
  $mk = @()
  if (Test-Path -LiteralPath $marker) { $mk = @(Get-Content -LiteralPath $marker -Encoding UTF8 | Where-Object { $_.Trim() }) }
  # a dry run builds into a scratch folder of its own under the temp directory: remove it again
  foreach ($ln in $ran) {
    if ($ln -match '^build (.*\\bench_publish_whatif_\d+)$') {
      $scratch = $Matches[1]
      if ((-not $KeepWork) -and (Test-Path -LiteralPath $scratch -PathType Container)) { Remove-Item -LiteralPath $scratch -Recurse -Force -ErrorAction SilentlyContinue }
    }
  }
  return @{ Code = $code; Out = $out; Ran = $ran; Marker = $mk }
}
function Steps($R) { return (@($R.Ran | ForEach-Object { ($_ -split ' ')[0] }) -join ",") }
function Built([string]$Bench) { return (Test-Path -LiteralPath (Join-Path $Bench "benchmark_combined.html")) }
function Never-Copied { return (-not (Test-Path -LiteralPath $CopyStubTrace)) }
function Never-Ssh { return (-not (Test-Path -LiteralPath $SshStubTrace)) }
$NothingCopied = "Nothing was copied to the site."
# Step 9 in a test run (2026-12-12): the origin is asked for the page, the PDF and the knowledge page (over ssh on
# the host of the copy target), then the public address for the three files. The marker lines of a run that passes.
$OriginHostStub = "stubhost.example.org"
$OriginPage = "http://127.0.0.1:8787/"
$OriginPdf = "http://127.0.0.1:8787/benchmark_combined_report.pdf"
$OriginKn = "http://127.0.0.1:8787/knowledge.html"
$PublicPage = "https://locallm.fregene.ai/"
$PublicPdf = "https://locallm.fregene.ai/benchmark_combined_report.pdf"
$PublicKn = "https://locallm.fregene.ai/knowledge.html"
$SiteLinesOk = @(("ORIGIN-PAGE " + $OriginHostStub + " " + $OriginPage + " attempt 1"), ("ORIGIN-HEAD " + $OriginHostStub + " " + $OriginPdf + " attempt 1"),
                 ("ORIGIN-HEAD " + $OriginHostStub + " " + $OriginKn + " attempt 1"), ("PUBLIC " + $PublicPage + " attempt 1"),
                 ("PUBLIC " + $PublicPdf + " attempt 1"), ("PUBLIC " + $PublicKn + " attempt 1"))
function Site-Lines($R) { return @($R.Marker | Where-Object { $_ -notlike "COPY*" }) }

Write-Output ("publish.ps1 under test: " + $PublishScript)
Write-Output ("scratch folder:         " + $Root)

# --------------------------------------------------------------------------------- the real list
Write-Output "A  the selftest set of publish.ps1, against the real benchmark directory (list only: nothing is run)"
# (-BenchDir names the real directory explicitly, so that a copy of publish.ps1 kept elsewhere - a mutant in a
#  scratch folder - is still checked against the real tree; -ListSelftests stops before anything is run.)
$out = (& powershell.exe -NoProfile -ExecutionPolicy Bypass -File $PublishScript -ListSelftests -BenchDir $BenchReal -Target $StubTarget 2>&1 | Out-String)
$code = $LASTEXITCODE
$entries = @([regex]::Matches($out, '(?m)^\s+\d+\.\s+(python|powershell)\s+(\S+)\s*$') | ForEach-Object { @{ kind = $_.Groups[1].Value; path = $_.Groups[2].Value } })
$py = @($entries | Where-Object { $_.kind -eq "python" -and $_.path -notmatch '^v2\\' })
$v2 = @($entries | Where-Object { $_.kind -eq "python" -and $_.path -match '^v2\\[a-z_]+\\selftest\.py$' })
$v2root = @($entries | Where-Object { $_.kind -eq "python" -and $_.path -match '^v2\\selftest[a-z0-9_]*\.py$' })
$ps = @($entries | Where-Object { $_.kind -eq "powershell" })
$absentListed = @($Absent | Where-Object { $out -match ("(?m)^\s+\d+\.\s+\S+\s+" + [regex]::Escape($_) + "\s*$") })
if ($absentListed.Count -eq 0) {
  Check "-ListSelftests prints the set and ends with exit code 0: every listed file exists and no selftest file on disk is missing from the list" (($code -eq 0) -and ($out -match "Every listed file exists; no selftest file on disk is missing from the list")) $out
} else {
  Skip "-ListSelftests ends with exit code 0" ("the listed file(s) {0}: {1}" -f ($absentListed -join ", "), $WhyAbsent)
  $probs = @([regex]::Matches($out, '(?m)^\s+PROBLEM\s+(.*?)\s*$') | ForEach-Object { $_.Groups[1].Value })
  $otherProbs = @($probs | Where-Object { $p = $_; @($absentListed | Where-Object { $p.StartsWith($_ + ": listed, but the file is not in ") }).Count -eq 0 })
  Check ("... instead: -ListSelftests ends with exit code 2 for that reason alone - its problems name the listed file(s) kept out of the repository ({0}) and nothing else" -f ($absentListed -join ", ")) (($code -eq 2) -and ($probs.Count -eq $absentListed.Count) -and ($otherProbs.Count -eq 0)) $out
}
Check ("the set is 12 Python scripts of the benchmark directory, the 5 selftests of the v2 task sets, the selftest of the v2 aggregation (in the v2 folder itself) and the 2 runner selftests (found {0} + {1} + {2} + {3} of {4})" -f $py.Count, $v2.Count, $v2root.Count, $ps.Count, $entries.Count) (($py.Count -eq 12) -and ($v2.Count -eq 5) -and ($v2root.Count -eq 1) -and ($v2root[0].path -eq "v2\selftest_aggregate_v2.py") -and ($ps.Count -eq 2) -and ($entries.Count -eq 20)) $out
Check "scoring.py and selftest_aggregate.py are in it; selftest_publish.ps1 - this script, which tests the wrapper with stubs - is not" ((@($py | Where-Object { $_.path -eq "scoring.py" }).Count -eq 1) -and (@($py | Where-Object { $_.path -eq "selftest_aggregate.py" }).Count -eq 1) -and (@($entries | Where-Object { $_.path -eq "selftest_publish.ps1" }).Count -eq 0)) $out
$src = [IO.File]::ReadAllText($PublishScript)
Check "the list is written down once: publish.ps1 names selftest_aggregate.py in one place only" (([regex]::Matches($src, [regex]::Escape('"selftest_aggregate.py"'))).Count -eq 1) ""

# A2 - this script's OWN listing of the selftest files of the real directory, made without publish.ps1:
# every file named selftest*.py / selftest*.ps1 anywhere under it, outside the folders of kept copies.
# The first version of the check above could not fail on a selftest that publish.ps1 does not look for:
# it only read what publish.ps1 said about itself. v2\selftest_aggregate_v2.py was such a file.
Write-Output "A2 every selftest file that is on disk is either run or named as an exclusion, with a reason (listed here independently of publish.ps1)"
$onDisk = @(Get-ChildItem -LiteralPath $BenchReal -Recurse -File -Force -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -match '^selftest.*\.(py|ps1)$' } |
            ForEach-Object { $_.FullName.Substring($BenchReal.Length).TrimStart('\') } |
            Where-Object { $_ -notmatch '(^|\\)(_backup|_snapshot|_bak)[^\\]*\\' -and $_ -notmatch '(^|\\)__pycache__\\' } | Sort-Object)
$excl = @{}
$tail = $out
$iEx = $out.IndexOf("Selftest files that are deliberately not in the set:")
if ($iEx -ge 0) { $tail = $out.Substring($iEx) } else { $tail = "" }
foreach ($mm in [regex]::Matches($tail, '(?m)^\s{6}(\S+) - (\S.*?)\s*$')) { $excl[$mm.Groups[1].Value.ToLowerInvariant()] = $mm.Groups[2].Value }
$inSet = @{}
foreach ($e in $entries) { $inSet[$e.path.ToLowerInvariant()] = $true }
$unaccounted = @($onDisk | Where-Object { -not $inSet.ContainsKey($_.ToLowerInvariant()) -and -not $excl.ContainsKey($_.ToLowerInvariant()) })
Check ("of the {0} selftest files under the benchmark directory, every one is in the set ({1}) or is printed as a deliberate exclusion with its reason ({2}); none is unaccounted for" -f $onDisk.Count, @($onDisk | Where-Object { $inSet.ContainsKey($_.ToLowerInvariant()) }).Count, @($onDisk | Where-Object { $excl.ContainsKey($_.ToLowerInvariant()) }).Count) (($onDisk.Count -ge 20) -and ($unaccounted.Count -eq 0)) (($unaccounted -join "`n") + "`n" + $out)
Check "v2\selftest_aggregate_v2.py, which lies in the v2 folder itself, is on disk and is in the set (old: neither run nor reported)" (($onDisk -contains "v2\selftest_aggregate_v2.py") -and $inSet.ContainsKey("v2\selftest_aggregate_v2.py")) ($onDisk -join "`n")
$exclAbsent = @($excl.Keys | Where-Object { $Absent -contains $_ } | Sort-Object)
$onDiskNote = "each of them really on disk"
if ($exclAbsent.Count) { $onDiskNote = ("each of them really on disk - except {0}, {1}" -f ($exclAbsent -join " and "), $WhyAbsent) }
Check ("the exclusions are selftest_publish.ps1, the two staged copies of the runner selftests and the superseded wtf_oracles\selftest_wtf.py - four files, each with a reason, and {0}" -f $onDiskNote) (($excl.Count -eq 4) -and $excl.ContainsKey("selftest_publish.ps1") -and $excl.ContainsKey("_staging_runners_v2\selftest_runners.ps1") -and $excl.ContainsKey("_staging_runners_v2\selftest_aux_runners.ps1") -and $excl.ContainsKey("wtf_oracles\selftest_wtf.py") -and (@($excl.Keys | Where-Object { ($Absent -notcontains $_) -and (-not (Test-Path -LiteralPath (Join-Path $BenchReal $_) -PathType Leaf)) }).Count -eq 0) -and (@($excl.Values | Where-Object { $_.Length -lt 20 }).Count -eq 0)) $tail
$rootWtf = Join-Path $BenchReal "selftest_wtf.py"
$rootWtfText = ""; if (Test-Path -LiteralPath $rootWtf) { $rootWtfText = [IO.File]::ReadAllText($rootWtf) }
Check "the reason given for wtf_oracles\selftest_wtf.py is true: selftest_wtf.py, which is in the set, says in its header that it replaces that file" ($rootWtfText -match "It replaces wtf_oracles/selftest_wtf\.py") ""

# --------------------------------------------------------------------------------- a failing selftest
Write-Output "B  a selftest fails: nothing after it runs, nothing is built, nothing is copied - also with -Publish"
$b = New-Bench "fail_b" @{ FailB = 3 }
$r = Invoke-Publish $b @("-Publish")
Check "exit code 10" ($r.Code -eq 10) $r.Out
Check "the selftest before it ran, it ran, and the one after it did NOT run (stops at the first failure); no summary check, no build" ((Steps $r) -eq "st_a,st_b") ((Steps $r) + "`n" + $r.Out)
Check "the message names the selftest that failed, its exit code and how many were not run, and shows the tail of its output" (($r.Out -match "FAIL  st_b\.py  \(exit code 3") -and ($r.Out -match "selftest 2 of 3 failed: st_b\.py \(exit code 3\)\. The 1 selftest\(s\) after it were not run\. Nothing was built\.") -and ($r.Out -match "st_b: 7 checks, the last line of its output") -and ($r.Out -match "PUBLISH STOPPED \(exit code 10\)")) $r.Out
Check "no page was built" (-not (Built $b)) ""
Check "the copy step was not reached (no line in the marker file) and the copy tool was never started; the stop says 'Nothing was copied to the site.'" (($r.Marker.Count -eq 0) -and (Never-Copied) -and $r.Out.Contains($NothingCopied)) (($r.Marker -join "`n") + $r.Out)
$b = New-Bench "fail_b_nopublish" @{ FailB = 1 }
$r = Invoke-Publish $b
Check "the same without -Publish: exit code 10, nothing built" (($r.Code -eq 10) -and ((Steps $r) -eq "st_a,st_b") -and (-not (Built $b))) $r.Out
$b = New-Bench "fail_b_whatif" @{ FailB = 1 }
$r = Invoke-Publish $b @("-Publish", "-WhatIf")
Check "the same with -Publish -WhatIf: exit code 10, no copy plan is printed for a tree whose selftests fail" (($r.Code -eq 10) -and ($r.Out -notmatch "What if") -and (-not (Built $b))) $r.Out

# --------------------------------------------------------------------------------- the later gates
Write-Output "C  the steps after the selftests: each failure stops the run before the copy step"
$b = New-Bench "summary_fails" @{ SummaryExit = 1 }
$r = Invoke-Publish $b @("-Publish")
Check "summary_table.py --check-doc fails: exit code 12; every selftest ran, the summary check ran, the build did not" (($r.Code -eq 12) -and ((Steps $r) -eq "st_a,st_b,st_c,summary") -and ($r.Ran[3] -eq "summary --check-doc") -and (-not (Built $b)) -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied)) ((Steps $r) + "`n" + $r.Out)
$b = New-Bench "build_fails" @{ BuildExit = 1 }
$r = Invoke-Publish $b @("-Publish")
Check "the build fails: exit code 13; the knowledge bundle is not generated, the copy step is not reached" (($r.Code -eq 13) -and ((Steps $r) -eq "st_a,st_b,st_c,summary,build") -and ($r.Marker.Count -eq 0) -and ($r.Out -match "build_combined\.py ended with exit code 1") -and $r.Out.Contains($NothingCopied)) ((Steps $r) + "`n" + $r.Out)
$b = New-Bench "build_no_pdf" @{ NoPdf = $true }
$r = Invoke-Publish $b @("-Publish")
Check "the build ends with 0 but one of the three files is missing: exit code 13, the copy step is not reached" (($r.Code -eq 13) -and ($r.Marker.Count -eq 0) -and ($r.Out -match "the build did not produce .*benchmark_combined_report\.pdf")) $r.Out
# external audit 5.1 (2026-12-11): a PDF of an earlier build that the build did not replace is not published
foreach ($case in @(@("past", "last written a day before the run"), @("future", "dated a day ahead, so that only its unchanged time gives it away"))) {
  $b = New-Bench ("build_stale_pdf_" + $case[0]) @{ NoPdf = $true; StalePdf = $case[0] }
  $r = Invoke-Publish $b @("-Publish")
  Check ("the build ends with 0 and leaves the PDF of an earlier build in place ({0}): exit code 13, 'the build did not write' the PDF, the gate and the copy step are not reached (old: the old PDF passed as built and was copied next to the new page)" -f $case[1]) (($r.Code -eq 13) -and ($r.Marker.Count -eq 0) -and ($r.Out -match "the build did not write .*benchmark_combined_report\.pdf: it is the file of an earlier build") -and ($r.Out -notmatch "\[7\] the gate") -and $r.Out.Contains($NothingCopied)) $r.Out
}
$b = New-Bench "build_rewrites_old_pdf" @{ StalePdf = "past" }
$r = Invoke-Publish $b @("-Publish")
Check "a PDF of an earlier build that the build DOES replace is no obstacle: exit code 0, three COPY lines" (($r.Code -eq 0) -and (@($r.Marker | Where-Object { $_ -like "COPY *" }).Count -eq 3)) (($r.Marker -join "`n") + "`n" + $r.Out)
$b = New-Bench "mutates" @{ Mutate = $true }
$r = Invoke-Publish $b @("-Publish")
Check "a tracked file changes while the selftests run: exit code 11, named; no summary check, no build, no copy" (($r.Code -eq 11) -and ((Steps $r) -eq "st_a,st_b,st_c") -and ($r.Out -match "tests_x\.json \(changed\)") -and (-not (Built $b)) -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied)) ((Steps $r) + "`n" + $r.Out)
$b = New-Bench "mutates_helper" @{ MutateHelper = $true }
$r = Invoke-Publish $b @("-Publish")
Check "a file of a helper folder of the coding grader (wtf_tools) changes while the selftests run: exit code 11 as well (old: those folders were not tracked)" (($r.Code -eq 11) -and ($r.Out -match "wtf_tools\\cpu_child\.py \(changed\)") -and (-not (Built $b)) -and ($r.Marker.Count -eq 0)) ((Steps $r) + "`n" + $r.Out)
foreach ($case in @(@("vendor", "vendor_cards\.json", "vendor_cards.json"), @("staged", "_staging_runners_v2\\runbench_stub\.ps1", "_staging_runners_v2\runbench_stub.ps1"))) {
  $b = New-Bench ("mutates_read_" + $case[0]) @{ MutateRead = $case[0] }
  $r = Invoke-Publish $b @("-Publish")
  Check ("a file that a selftest reads and no build step does ({0}) changes while the selftests run: exit code 11, named (external audit 5.4, 2026-12-11: such files were not recorded)" -f $case[2]) (($r.Code -eq 11) -and ($r.Out -match ($case[1] + " \(changed\)")) -and (-not (Built $b)) -and ($r.Marker.Count -eq 0)) ((Steps $r) + "`n" + $r.Out)
}
$b = New-Bench "build_mutates" @{ BuildMutates = $true }
$r = Invoke-Publish $b @("-Publish")
Check "a tracked file changes while the page is BUILT: exit code 11 after the build, before the copy step (old: the state was checked before the build only)" (($r.Code -eq 11) -and ((Steps $r) -eq "st_a,st_b,st_c,summary,build,okf") -and ($r.Out -match "changed while the page was being built") -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied)) ((Steps $r) + "`n" + $r.Out)
$b = New-Bench "missing_listed" @{ MissingC = $true }
$r = Invoke-Publish $b @("-Publish")
Check "a listed selftest whose file is missing: exit code 2 before anything is run" (($r.Code -eq 2) -and ($r.Ran.Count -eq 0) -and ($r.Out -match "st_c\.ps1: listed, but the file is not in")) $r.Out

# A3 - where an unlisted selftest file can lie. The first version looked in the directory itself and in
# the subfolders of v2, one level down.
Write-Output "A3 a selftest file on disk that the list does not name stops the run with exit code 2 before anything is run - wherever it lies"
foreach ($case in @(
    @("extra_root",      "selftest_extra.py",                 "in the benchmark directory itself"),
    @("extra_v2_root",   "v2\selftest_aggregate_new.py",      "in the v2 folder itself (old: not looked at - the defect of the review)"),
    @("extra_v2_suite",  "v2\coding\selftest.py",             "in a suite folder of v2"),
    @("extra_v2_deep",   "v2\agentic\fixtures\selftest_x.py", "two levels below v2 (old: not looked at)"),
    @("extra_elsewhere", "wtf_tools\selftest_tools.ps1",      "in another subfolder, as a PowerShell script (old: not looked at)"))) {
  $b = New-Bench $case[0] @{ Extra = $case[1] }
  $r = Invoke-Publish $b @("-Publish")
  Check ("{0} - {1}" -f $case[1], $case[2]) (($r.Code -eq 2) -and ($r.Ran.Count -eq 0) -and $r.Out.Contains(($case[1] + ": a selftest file on disk that the list does not name")) -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied)) $r.Out
}
$b = New-Bench "extra_in_backup" @{ Extra = "_backup_pre_x\selftest_old.py" }
Write-Text (Join-Path $b "_snapshot_y\v2\selftest_older.py") "print('a kept copy')`n"
Write-Text (Join-Path $b "v2\coding\__pycache__\selftest.py") "print('bytecode folder')`n"
$r = Invoke-Publish $b
Check "a selftest file in a folder of kept copies (_backup*, _snapshot*) or in __pycache__ is not a file of the tree that is published: the run goes on" (($r.Code -eq 0) -and ((Steps $r) -eq "st_a,st_b,st_c,summary,build,okf")) $r.Out

# --------------------------------------------------------------------------------- everything passes
Write-Output "D  everything passes: what -Publish, no switch and -WhatIf do"
$b = New-Bench "pass_no_switch"
$r = Invoke-Publish $b
Check "no switch: exit code 0; selftests, summary check, build and knowledge bundle ran in that order" (($r.Code -eq 0) -and ((Steps $r) -eq "st_a,st_b,st_c,summary,build,okf")) ((Steps $r) + "`n" + $r.Out)
Check "... the three files were built in the benchmark directory, and it says NOT PUBLISHED: the copy step is behind -Publish" ((Built $b) -and (Test-Path -LiteralPath (Join-Path $b "benchmark_combined_report.pdf")) -and (Test-Path -LiteralPath (Join-Path $b "knowledge_public\knowledge.html")) -and ($r.Out -match "NOT PUBLISHED") -and ($r.Marker.Count -eq 0)) $r.Out
Check "... and the list it ran is printed first, and the build stamp of the page after the build" (($r.Out -match "Selftest set: 3 script\(s\)") -and ($r.Out -match "(?m)^\s+2\.\s+python\s+st_b\.py") -and ($r.Out -match "build stamp: protocol=vT\.0; cells=stub")) $r.Out

$b = New-Bench "pass_whatif"
$r = Invoke-Publish $b @("-Publish", "-WhatIf")
$planned = @([regex]::Matches($r.Out, '(?m)^What if: would copy (\S+) -> (\S+)\s*$') | ForEach-Object { $_.Groups[2].Value })
Check "-Publish -WhatIf: exit code 0 and the copy plan is printed - three files, each with the name it is served under" (($r.Code -eq 0) -and (($planned -join ",") -eq ($StubTarget + "/index.html," + $StubTarget + "/benchmark_combined_report.pdf," + $StubTarget + "/knowledge.html"))) $r.Out
Check "... nothing is copied (no marker line) and nothing that is published changes: the build went to a scratch folder, not to the benchmark directory" (($r.Marker.Count -eq 0) -and (-not (Built $b)) -and ((Steps $r) -eq "st_a,st_b,st_c,summary,build,okf") -and ($r.Ran[4] -notlike ("build " + $b + "*")) -and ($r.Out -match "DRY RUN FINISHED")) (($r.Ran -join "`n") + "`n" + $r.Out)
$b = New-Bench "pass_whatif_only"
$r = Invoke-Publish $b @("-WhatIf")
Check "-WhatIf without -Publish: the same dry run, and it says what -Publish would copy" (($r.Code -eq 0) -and (([regex]::Matches($r.Out, '(?m)^What if: with -Publish, would copy ')).Count -eq 3) -and ($r.Marker.Count -eq 0) -and (-not (Built $b))) $r.Out

$b = New-Bench "pass_publish"
$r = Invoke-Publish $b @("-Publish")
$copies = @($r.Marker | Where-Object { $_ -like "COPY *" })
Check "-Publish with everything passing: the copy step IS reached, after the build - three COPY lines, then the site check: the origin (over ssh on the host of the copy target) for the page, the PDF and the knowledge page, then the public address for the three files, in that order" (($r.Code -eq 0) -and ((Steps $r) -eq "st_a,st_b,st_c,summary,build,okf") -and ($copies.Count -eq 3) -and ($r.Marker.Count -eq 9) -and (@($r.Marker | Select-Object -First 3 | Where-Object { $_ -like "COPY *" }).Count -eq 3) -and (((Site-Lines $r) -join "|") -eq ($SiteLinesOk -join "|"))) (($r.Marker -join "`n") + "`n" + $r.Out)
Check "... and it says that the origin serves the page with the build stamp of the build, and that the public address answers with the login of the access gate" ($r.Out.Contains("the origin serves the page with build stamp: protocol=vT.0; cells=stub, and the PDF and the knowledge page") -and $r.Out.Contains("the public address answers with the redirect to the login of Cloudflare Access: the gate is in place")) $r.Out
Check "... page -> index.html, PDF -> benchmark_combined_report.pdf, knowledge_public\knowledge.html -> knowledge.html (the PUBLIC knowledge page, never a file of the local bundle under knowledge\), all from the benchmark directory" (($copies.Count -eq 3) -and ($copies[0] -eq ("COPY " + (Join-Path $b "benchmark_combined.html") + " -> " + $StubTarget + "/index.html")) -and ($copies[1] -eq ("COPY " + (Join-Path $b "benchmark_combined_report.pdf") + " -> " + $StubTarget + "/benchmark_combined_report.pdf")) -and ($copies[2] -eq ("COPY " + (Join-Path $b "knowledge_public\knowledge.html") + " -> " + $StubTarget + "/knowledge.html"))) ($r.Marker -join "`n")
Check "... and it was a TEST RUN: the plan was recorded, the copy tool and ssh were not started and no site was asked" (($r.Out -match "TEST RUN FINISHED: the copy step was reached") -and ($r.Out -notmatch "(?m)^PUBLISHED\.") -and ($r.Out -notmatch "PUBLISH STOPPED") -and (Never-Copied) -and (Never-Ssh)) $r.Out

# --------------------------------------------------------------------------------- what a stop in or after the copy step says
# The defect of the review: every stop ended with "Nothing was copied to the site." - also the stop after
# a copy that failed part-way (14) and the stop after all three files were copied and the site check
# failed (15), that is, exactly when the site had been overwritten.
Write-Output "G  a stop in the copy step or after it says which files are already on the site - never 'Nothing was copied'"
$b = New-Bench "copy_fails_at_2"
$r = Invoke-Publish $b @("-Publish", "-TestCopyFailAt", "2")
Check "the second copy fails: exit code 14; the first file was copied, the second was tried, the third was not, and the site was not asked" (($r.Code -eq 14) -and ($r.Marker.Count -eq 2) -and ($r.Marker[0] -like "COPY *index.html") -and ($r.Marker[1] -like "COPY-FAILED *benchmark_combined_report.pdf") -and (@(Site-Lines $r).Count -eq 0)) (($r.Marker -join "`n") + "`n" + $r.Out)
Check "... and the stop says so: index.html was copied before the failure, the copy of the PDF failed and may be incomplete, knowledge.html was not copied - and it does NOT say 'Nothing was copied to the site.' (old: it did)" (($r.Out -match "PUBLISH STOPPED \(exit code 14\): the copy of benchmark_combined_report\.pdf to $([regex]::Escape($StubTarget))/benchmark_combined_report\.pdf ended with exit code 7 \(file 2 of 3\)") -and $r.Out.Contains("THE SITE FOLDER MAY HAVE CHANGED. Copied before the failure: index.html. The copy of benchmark_combined_report.pdf failed and may have left an incomplete file. Not copied: knowledge.html.") -and (-not $r.Out.Contains($NothingCopied))) $r.Out
$b = New-Bench "copy_fails_at_1"
$r = Invoke-Publish $b @("-Publish", "-TestCopyFailAt", "1")
Check "the first copy fails: exit code 14; 'Copied before the failure: none', the page itself may be incomplete, the other two were not copied - and again not 'Nothing was copied'" (($r.Code -eq 14) -and ($r.Marker.Count -eq 1) -and $r.Out.Contains("Copied before the failure: none. The copy of index.html failed and may have left an incomplete file. Not copied: benchmark_combined_report.pdf, knowledge.html.") -and (-not $r.Out.Contains($NothingCopied))) (($r.Marker -join "`n") + "`n" + $r.Out)
$b = New-Bench "copy_fails_at_3"
$r = Invoke-Publish $b @("-Publish", "-TestCopyFailAt", "3")
Check "the third copy fails: exit code 14; two files copied before it, 'Not copied: none'" (($r.Code -eq 14) -and ($r.Marker.Count -eq 3) -and $r.Out.Contains("Copied before the failure: index.html, benchmark_combined_report.pdf. The copy of knowledge.html failed and may have left an incomplete file. Not copied: none.") -and (-not $r.Out.Contains($NothingCopied))) (($r.Marker -join "`n") + "`n" + $r.Out)
$b = New-Bench "site_fails"
$r = Invoke-Publish $b @("-Publish", "-TestSiteAnswer", "ssh ended with exit code 7")
$site = @(Site-Lines $r)
Check "all three copies succeed and the origin does not answer for the page: exit code 15, after three COPY lines and five attempts at the page; the PDF, the knowledge page and the public address are not asked" (($r.Code -eq 15) -and ($r.Marker.Count -eq 8) -and (@($r.Marker | Where-Object { $_ -like "COPY *" }).Count -eq 3) -and ($site.Count -eq 5) -and (@($site | Where-Object { $_ -like ("ORIGIN-PAGE " + $OriginHostStub + " " + $OriginPage + " attempt *") }).Count -eq 5)) (($r.Marker -join "`n") + "`n" + $r.Out)
Check "... and the stop says that all three files WERE copied and that it is the check of the site that failed - not 'Nothing was copied to the site.' (old: it did)" ($r.Out.Contains("PUBLISH STOPPED (exit code 15): the files were copied, but the origin was not seen serving them: " + $OriginPage + " (the origin, asked over ssh on " + $OriginHostStub + ") does not answer: ssh ended with exit code 7 (5 attempts, 0 s apart).") -and $r.Out.Contains("THE SITE FOLDER WAS CHANGED: all 3 files were copied (index.html, benchmark_combined_report.pdf, knowledge.html). What failed is the check of the site, not the copy.") -and (-not $r.Out.Contains($NothingCopied)) -and ($r.Out -notmatch "TEST RUN FINISHED") -and ($r.Out -notmatch "(?m)^PUBLISHED\.")) $r.Out
Check "none of these runs started the copy tool or ssh" ((Never-Copied) -and (Never-Ssh)) ""
$b = New-Bench "test_options_no_publish"
$r = Invoke-Publish $b @("-TestCopyFailAt", "1", "-TestSiteAnswer", "down", "-TestHeadFailures", "5", "-TestOriginStamp", "protocol=vOLD", "-TestPublicAnswer", "200")
Check "without -Publish the test options change nothing: the run builds, says NOT PUBLISHED and never enters the copy loop" (($r.Code -eq 0) -and ($r.Marker.Count -eq 0) -and ($r.Out -match "NOT PUBLISHED")) $r.Out

# --------------------------------------------------------------------------------- the site check repeats a failed request
# Fifth external review (2026-12-09), finding 3.5: the request for the page was repeated up to five times,
# the requests for the PDF and the knowledge page were made once each - one failed connection after the
# copy failed the publication. A test run with -TestHeadFailures N walks the real loop over the two files
# and the real retry loop; only the single attempt is simulated (and nothing pauses).
Write-Output "R  the site check repeats a request that fails: the PDF and the knowledge page are asked for up to five times at the origin, like the page"
$pdfHead = ("ORIGIN-HEAD " + $OriginHostStub + " " + $OriginPdf)
$pdfHeadFailed = ("ORIGIN-HEAD-FAILED " + $OriginHostStub + " " + $OriginPdf)
$knHead = ("ORIGIN-HEAD " + $OriginHostStub + " " + $OriginKn)
$knHeadFailed = ("ORIGIN-HEAD-FAILED " + $OriginHostStub + " " + $OriginKn)
$b = New-Bench "head_fails_once"
$r = Invoke-Publish $b @("-Publish", "-TestHeadFailures", "1")
$heads = @($r.Marker | Where-Object { $_ -like "ORIGIN-HEAD*" })
Check "the first request for each of the two files fails: exit code 0 - each is asked a second time, and the run ends as a publication does (old: one failed request stopped it with exit code 15)" (($r.Code -eq 0) -and ($r.Out -match "TEST RUN FINISHED: the copy step was reached") -and ($r.Out -notmatch "PUBLISH STOPPED") -and ($r.Marker.Count -eq 11) -and ($r.Marker[3] -like "ORIGIN-PAGE *") -and ($heads.Count -eq 4) -and ($heads[0] -eq ($pdfHeadFailed + " attempt 1")) -and ($heads[1] -eq ($pdfHead + " attempt 2")) -and ($heads[2] -eq ($knHeadFailed + " attempt 1")) -and ($heads[3] -eq ($knHead + " attempt 2"))) (($r.Marker -join "`n") + "`n" + $r.Out)
$b = New-Bench "head_fails_four_times"
$r = Invoke-Publish $b @("-Publish", "-TestHeadFailures", "4")
$heads = @($r.Marker | Where-Object { $_ -like "ORIGIN-HEAD*" })
Check "four failures in a row: the fifth attempt is still made, for each file, and the run ends with exit code 0 (as many attempts as the page gets)" (($r.Code -eq 0) -and ($heads.Count -eq 10) -and (@($heads | Where-Object { $_ -like "ORIGIN-HEAD-FAILED *" }).Count -eq 8) -and ($heads[4] -eq ($pdfHead + " attempt 5")) -and ($heads[9] -eq ($knHead + " attempt 5")) -and ($r.Out -match "TEST RUN FINISHED")) (($r.Marker -join "`n") + "`n" + $r.Out)
$b = New-Bench "head_fails_always"
$r = Invoke-Publish $b @("-Publish", "-TestHeadFailures", "5")
$heads = @($r.Marker | Where-Object { $_ -like "ORIGIN-HEAD*" })
Check "five failures in a row: exit code 15 after five attempts at the PDF; the knowledge page and the public address are not asked any more" (($r.Code -eq 15) -and ($heads.Count -eq 5) -and (@($heads | Where-Object { $_ -like ($pdfHeadFailed + " attempt *") }).Count -eq 5) -and (@($r.Marker | Where-Object { $_ -like "PUBLIC *" }).Count -eq 0) -and ($r.Out -notmatch "TEST RUN FINISHED")) (($r.Marker -join "`n") + "`n" + $r.Out)
Check "... and the stop names the file, the last reason and the number of attempts, and says that all three files were copied" ($r.Out.Contains("PUBLISH STOPPED (exit code 15): the files were copied, but the origin was not seen serving them: " + $OriginPdf + " (the origin, asked over ssh on " + $OriginHostStub + ") does not answer: simulated failure of attempt 5 (5 attempts, 0 s apart).") -and $r.Out.Contains("THE SITE FOLDER WAS CHANGED: all 3 files were copied (index.html, benchmark_combined_report.pdf, knowledge.html). What failed is the check of the site, not the copy.") -and (-not $r.Out.Contains($NothingCopied))) $r.Out
$b = New-Bench "page_fails_before_heads"
$r = Invoke-Publish $b @("-Publish", "-TestSiteAnswer", "ssh ended with exit code 255", "-TestHeadFailures", "1")
Check "the page itself is not served: exit code 15 for the page, and the two files are not asked for" (($r.Code -eq 15) -and ($r.Marker.Count -eq 8) -and (@($r.Marker | Where-Object { $_ -like "ORIGIN-HEAD*" }).Count -eq 0) -and ($r.Out -match "does not answer: ssh ended with exit code 255 \(5 attempts")) (($r.Marker -join "`n") + "`n" + $r.Out)
Check "none of these runs started the copy tool or ssh" ((Never-Copied) -and (Never-Ssh)) ""

# --------------------------------------------------------------------------------- the origin and the access gate
# Since 2026-12-11 the site is behind Cloudflare Access (the owner's decision): asked anonymously, the public
# address answers with a redirect to the login. Step 9 asks the ORIGIN over ssh for what was copied, and the
# public address for the gate. A test run gives the answers: -TestOriginStamp (the stamp of the page at the
# origin), -TestPublicAnswer (the status and the address of a redirect of the public address). What an answer
# means is decided by the same functions as in a real run (section S2 runs those on a local server).
Write-Output "S  step 9: the origin must serve the page that was copied, and the public address must answer with the login of the access gate"
$b = New-Bench "origin_stamp_right"
$r = Invoke-Publish $b @("-Publish", "-TestOriginStamp", "protocol=vT.0; cells=stub")
Check "the origin serves a page with the build stamp of this build (named): exit code 0, the site check as in a run that passes" (($r.Code -eq 0) -and (((Site-Lines $r) -join "|") -eq ($SiteLinesOk -join "|")) -and ($r.Out -match "TEST RUN FINISHED")) (($r.Marker -join "`n") + "`n" + $r.Out)
foreach ($case in @(@("an older page", "protocol=vT.0; cells=older"), @("the stamp of this build with more after it - it holds the stamp, and is not it", "protocol=vT.0; cells=stub2"), @("the first part of the stamp of this build", "protocol=vT.0; cells=stu"))) {
  $b = New-Bench ("origin_stamp_wrong_" + ($case[0] -replace '\W+', '_'))
  $r = Invoke-Publish $b @("-Publish", "-TestOriginStamp", $case[1])
  $site = @(Site-Lines $r)
  Check ("the origin serves a page with another build stamp ({0}): exit code 15 after five attempts at the page; the further files and the public address are not asked; the stop says that the page there does not carry the build stamp of the file that was copied, and that all three files were copied" -f $case[0]) (($r.Code -eq 15) -and ($site.Count -eq 5) -and (@($site | Where-Object { $_ -like "ORIGIN-PAGE *" }).Count -eq 5) -and $r.Out.Contains("PUBLISH STOPPED (exit code 15): the files were copied, but the origin was not seen serving them: " + $OriginPage + " (the origin, asked over ssh on " + $OriginHostStub + "): the page served there does not carry the build stamp of the file that was copied (an older page, or another one) (5 attempts, 0 s apart).") -and $r.Out.Contains("THE SITE FOLDER WAS CHANGED: all 3 files were copied") -and ($r.Out -notmatch "TEST RUN FINISHED")) (($r.Marker -join "`n") + "`n" + $r.Out)
}
$okLogin = "302 https://plantedteam.cloudflareaccess.com/cdn-cgi/access/login/locallm.fregene.ai?kid=0&redirect_url=%2F"
$b = New-Bench "public_gate_named"
$r = Invoke-Publish $b @("-Publish", "-TestPublicAnswer", $okLogin)
Check "the public address answers 302 to the login of Cloudflare Access (named): exit code 0; the three files are asked for at the origin, then at the public address" (($r.Code -eq 0) -and (((Site-Lines $r) -join "|") -eq ($SiteLinesOk -join "|")) -and $r.Out.Contains("the gate is in place") -and ($r.Out -notmatch "PUBLISH STOPPED")) (($r.Marker -join "`n") + "`n" + $r.Out)
$gateStop = "PUBLISH STOPPED (exit code 17): the files were copied and the origin serves them, but the public address does not show the access gate: " + $PublicPage
foreach ($case in @(
    @("public_200",          "200",                                                           " answers with status 200 and no login: THE ACCESS GATE IS NOT IN PLACE, the site is open to anyone", "status 200: the gate is missing, the site is open to anyone"),
    @("public_502",          "502",                                                           " answers with status 502, not with the redirect to the login of Cloudflare Access",                  "status 502 (an error of the edge or of the tunnel)"),
    @("public_503",          "503",                                                           " answers with status 503, not with the redirect to the login of Cloudflare Access",                  "status 503"),
    @("public_403",          "403",                                                           " answers with status 403, not with the redirect to the login of Cloudflare Access",                  "status 403 (a block, not the login)"),
    @("public_302_site",     "302 https://locallm.fregene.ai/elsewhere",                      " answers 302, and not to the login of Cloudflare Access (https, a host under cloudflareaccess.com, the path /cdn-cgi/access/login): to https://locallm.fregene.ai/elsewhere", "302 to the site itself"),
    @("public_302_lookalike", "302 https://cloudflareaccess.com.example.org/cdn-cgi/access/login/x", " answers 302, and not to the login of Cloudflare Access", "302 to a host that only begins with cloudflareaccess.com"),
    @("public_302_http",     "302 http://plantedteam.cloudflareaccess.com/cdn-cgi/access/login/x", " answers 302, and not to the login of Cloudflare Access (https, a host under cloudflareaccess.com, the path /cdn-cgi/access/login): to http://<a host under cloudflareaccess.com>/cdn-cgi/access/login/x", "302 to the login over plain http (the host of a login is not printed)"),
    @("public_302_path",     "302 https://plantedteam.cloudflareaccess.com/some/other/page",   " answers 302, and not to the login of Cloudflare Access", "302 to a host of Cloudflare Access, but not to its login"),
    @("public_302_relative", "302 /cdn-cgi/access/login/x",                                   " answers 302 without an absolute address to go to: not the login of Cloudflare Access",              "302 without an absolute address"),
    @("public_down",         "the connection was refused",                                    " does not answer: the connection was refused",                                                       "no answer"))) {
  $b = New-Bench $case[0]
  $r = Invoke-Publish $b @("-Publish", "-TestPublicAnswer", $case[1])
  $site = @(Site-Lines $r)
  Check ("the public address answers with {0}: exit code 17 after five attempts at the page there; the origin was asked first and serves the files; the stop says what the address answered and that all three files were copied; no host of a login is printed" -f $case[3]) (($r.Code -eq 17) -and ($site.Count -eq 8) -and ((($site | Select-Object -First 3) -join "|") -eq (($SiteLinesOk | Select-Object -First 3) -join "|")) -and (@($site | Where-Object { $_ -like ("PUBLIC " + $PublicPage + " attempt *") }).Count -eq 5) -and $r.Out.Contains($gateStop + $case[2]) -and $r.Out.Contains("THE SITE FOLDER WAS CHANGED: all 3 files were copied") -and (-not $r.Out.Contains("plantedteam")) -and ($r.Out -notmatch "TEST RUN FINISHED") -and ($r.Out -notmatch "the gate is in place")) (($r.Marker -join "`n") + "`n" + $r.Out)
}
Check "none of these runs started the copy tool or ssh" ((Never-Copied) -and (Never-Ssh)) ""

# --------------------------------------------------------------------------------- a selftest that passes with a warning
# selftest_text.py reports a stored answer that passes text t04 with a first word nobody has classified as
# lines that begin with WARNING, and ends with exit code 0 (fifth external review, answer 13). publish.ps1
# shows the output of a selftest only when it fails - so it repeats those lines, or nobody would see them.
Write-Output "W  a selftest that passes and prints WARNING lines: the lines are repeated, and nothing is stopped"
$warnLine = "WARNING: 1 stored answer(s) pass with a word nobody has classified"
$b = New-Bench "warns_no_switch" @{ WarnA = $true }
$r = Invoke-Publish $b
Check "no switch: exit code 0, every step ran, the page was built" (($r.Code -eq 0) -and ((Steps $r) -eq "st_a,st_b,st_c,summary,build,okf") -and (Built $b)) ((Steps $r) + "`n" + $r.Out)
$iOk = $r.Out.IndexOf("ok    st_a.py"); $iW1 = $r.Out.IndexOf($warnLine); $iB = $r.Out.IndexOf("st_b.py ...")
$iAgain = $r.Out.IndexOf("2 WARNING line(s) of the selftests"); $iEnd = $r.Out.IndexOf("NOT PUBLISHED")
Check "... both WARNING lines stand under the 'ok' line of the selftest that printed them, the count is given after the selftests, and the lines are repeated with the selftest's name in front of the last lines of the run" (($iOk -ge 0) -and ($iW1 -gt $iOk) -and ($iB -gt $iW1) -and ($r.Out -match "all 3 selftests passed in \d+ s, with 2 WARNING line\(s\)") -and ($iAgain -gt $iB) -and ($iEnd -gt $iAgain) -and $r.Out.Contains("  st_a.py: " + $warnLine) -and $r.Out.Contains("  st_a.py: WARNING:   first word Zorbs - model stub-model (results_x.jsonl)")) $r.Out
Check "... a line that only holds the word is not repeated, and a run without warnings prints no such block" (($r.Out -notmatch "a line that only holds the word") -and ((Invoke-Publish (New-Bench "warns_none")).Out -notmatch "WARNING")) $r.Out
$b = New-Bench "warns_publish" @{ WarnA = $true }
$r = Invoke-Publish $b @("-Publish")
Check "-Publish: the warning does not keep the run from the copy step - three COPY lines, the site check, exit code 0 - and it is repeated in front of the last line" (($r.Code -eq 0) -and (@($r.Marker | Where-Object { $_ -like "COPY *" }).Count -eq 3) -and ($r.Marker.Count -eq 9) -and ($r.Out.IndexOf("2 WARNING line(s) of the selftests") -gt $r.Out.IndexOf("[9] asking")) -and ($r.Out.IndexOf("[9] asking") -gt 0) -and ($r.Out.IndexOf("TEST RUN FINISHED") -gt $r.Out.IndexOf("2 WARNING line(s) of the selftests"))) (($r.Marker -join "`n") + "`n" + $r.Out)
# ... and in a run that is STOPPED after the selftest that printed them. (Check of 2026-12-09: the lines were
# repeated on the five endings of a run that is not stopped only; Stop-Run did not repeat them, so a run that
# a later step stopped showed a warning once, far above its last lines, while the documents said "once more"
# of every run.) One case per stop that can follow a passed selftest: exit codes 10 to 17 (16: the gate; 17: the
# access gate of the public address, 2026-12-12).
$again = "2 WARNING line(s) of the selftests - they stopped nothing"
$lastWarn = "  st_a.py: WARNING:   first word Zorbs - model stub-model (results_x.jsonl)"
function Count-Of([string]$Text, [string]$Needle) { return ([regex]::Matches($Text, [regex]::Escape($Needle))).Count }
foreach ($case in @(
    @(10, "warns_stop_10", @{ WarnA = $true; FailB = 3 },       @(),                                    "a LATER selftest fails",                          "Nothing was copied to the site."),
    @(11, "warns_stop_11", @{ WarnA = $true; Mutate = $true },  @(),                                    "a tracked file changes while the selftests run",  "Nothing was copied to the site."),
    @(12, "warns_stop_12", @{ WarnA = $true; SummaryExit = 1 }, @(),                                    "the summary check fails",                         "Nothing was copied to the site."),
    @(13, "warns_stop_13", @{ WarnA = $true; BuildExit = 1 },   @(),                                    "the build fails",                                 "Nothing was copied to the site."),
    @(14, "warns_stop_14", @{ WarnA = $true },                  @("-TestCopyFailAt", "2"),              "the second copy fails",                           "THE SITE FOLDER MAY HAVE CHANGED."),
    @(15, "warns_stop_15", @{ WarnA = $true },                  @("-TestSiteAnswer", "the site is down"), "the site check fails",                          "THE SITE FOLDER WAS CHANGED:"),
    @(16, "warns_stop_16", @{ WarnA = $true; PlantPage = "the stand answers at 203.0.113.7 today" }, @(), "the gate refuses a file",                     "Nothing was copied to the site."),
    @(17, "warns_stop_17", @{ WarnA = $true },                  @("-TestPublicAnswer", "200"),          "the public address shows no access gate",         "THE SITE FOLDER WAS CHANGED:"))) {
  $b = New-Bench $case[1] $case[2]
  $r = Invoke-Publish $b (@("-Publish") + $case[3])
  $stopLine = "PUBLISH STOPPED (exit code {0})" -f $case[0]
  $iOk = $r.Out.IndexOf("ok    st_a.py"); $iW1 = $r.Out.IndexOf($warnLine); $iAgain = $r.Out.IndexOf($again); $iStop = $r.Out.IndexOf($stopLine)
  # "directly in front": the last repeated line is the line before PUBLISH STOPPED
  $direct = [regex]::IsMatch($r.Out, ([regex]::Escape($lastWarn) + '[ \t]*\r?\n' + [regex]::Escape($stopLine)))
  Check ("{0}: exit code {1} as without a warning, and the two WARNING lines of the selftest that had passed stand under its 'ok' line and are repeated ONCE more, with its name, directly in front of the line PUBLISH STOPPED; the line about the site still closes the run (old: a stopped run did not repeat them)" -f $case[4], $case[0]) `
        (($r.Code -eq $case[0]) -and ($iOk -ge 0) -and ($iW1 -gt $iOk) -and ($iAgain -gt $iW1) -and ($iStop -gt $iAgain) -and $direct -and ((Count-Of $r.Out $again) -eq 1) -and ((Count-Of $r.Out ("  st_a.py: " + $warnLine)) -eq 1) -and ((Count-Of $r.Out $lastWarn) -eq 1) -and ($r.Out.IndexOf($case[5]) -gt $iStop) -and ($r.Out -notmatch "TEST RUN FINISHED") -and ($r.Out -notmatch "a line that only holds the word")) (($r.Marker -join "`n") + "`n" + $r.Out)
}
$b = New-Bench "warns_stop_before_selftests" @{ WarnA = $true; Extra = $true }
$r = Invoke-Publish $b @("-Publish")
Check "a stop BEFORE the selftests (an unlisted selftest file, exit code 2): no selftest has run, so there is no warning to repeat - none is printed, and the stop reads as it always did" (($r.Code -eq 2) -and ($r.Ran.Count -eq 0) -and ($r.Out -notmatch "WARNING") -and ($r.Out -match "PUBLISH STOPPED \(exit code 2\): the selftest list does not match the files on disk\.") -and $r.Out.Contains($NothingCopied) -and ($r.Out -notmatch "is not recognized|has not been set|At .*publish\.ps1:\d+")) $r.Out
$b = New-Bench "warns_first_fails" @{ WarnA = $true; FailA = 4 }
$r = Invoke-Publish $b @("-Publish")
Check "only the lines of a selftest that PASSED are collected: a run stopped by the selftest that printed them (exit code 10) shows them in the tail of its output and repeats nothing" (($r.Code -eq 10) -and ((Steps $r) -eq "st_a") -and ((Count-Of $r.Out "WARNING line(s) of the selftests") -eq 0) -and ((Count-Of $r.Out $warnLine) -eq 1) -and ($r.Out -match "PUBLISH STOPPED \(exit code 10\): selftest 1 of 3 failed: st_a\.py \(exit code 4\)")) $r.Out
Check "none of these runs started the copy tool" (Never-Copied) ""

# --------------------------------------------------------------------------------- the gate
# Since 2026-12-09 a step reads what a published file says: publish_gate.py reads the three files
# after the build, and a private item in any of them stops the run with exit code 16 before the copy step.
# The gate in the stub directories is the real one. Every value planted below is made up.
Write-Output "P  the gate: a private item in a file that would be published stops the run with exit code 16, before the copy step"
Check "publish_gate.py lies next to this script, and its two markers for a knowledge page could be read from it" ((Test-Path -LiteralPath $GateScript -PathType Leaf) -and ($MarkerPublic -like '<meta name=*content="public">') -and ($MarkerPrivate -like '<meta name=*content="private*">') -and ($MarkerPublic -ne $MarkerPrivate)) ($MarkerPublic + "`n" + $MarkerPrivate)
# The PDF cases of the external audit 5.2 (2026-12-11), read with each installed reader by the gate's own test: a stream of
# UTF-8 Cyrillic text, a Cyrillic part after 4000 ASCII bytes, XMP metadata (also with pypdf, and behind /ASCIIHexDecode, which
# only the reader's own XMP read decodes), an incremental update, /Annots as a reference or to null, reader 'fitz' asked for
# without PyMuPDF, and a pypdf too old to have PdfReader.attachments. Since 2026-12-12 also: the text of an annotation behind a
# reference, a pypdf whose str() of a reference does not give the text (before 4.1.0), the branches that fail closed (/Annots
# not an array, an element of it not a dictionary, /Metadata not a stream, a reader of another name) and UTF-8 XMP behind
# /ASCIIHexDecode. 19 lines with PyMuPDF alone, 25 with pypdf alone, 39 with both.
$pt = Invoke-Python @($GateScript, "--pdf-self-test")
$ptOk = @(($pt.Out -split "`r?`n") | Where-Object { $_ -match '^\s+ok\s' }).Count
$ptFail = @(($pt.Out -split "`r?`n") | Where-Object { $_ -match '^\s+FAIL\s' }).Count
Check ("the gate's PDF self-test passes with every installed reader ({0} cases ok): a stream of UTF-8 Cyrillic text and a Cyrillic part after 4000 ASCII bytes are read as UTF-8, XMP metadata is read with pypdf too (also ASCII XMP behind /ASCIIHexDecode, which the stream pass does not decode), the old revision of an incremental update is read, /Annots as a reference, to nothing or to null is read with pypdf, reader 'fitz' without PyMuPDF is an error, and a pypdf without PdfReader.attachments is an error that names the pypdf needed (old: each of them passed a private item, or stopped the gate with an AttributeError); and (2026-12-12) the text of an annotation behind a reference is read, a pypdf whose str() of a reference does not give the text is an error that names pypdf 4.1.0, /Annots that is no array, an element of it that is no dictionary, /Metadata that is no stream and a reader of another name are errors, and UTF-8 XMP behind /ASCIIHexDecode is read as UTF-8" -f $ptOk) (($pt.Code -eq 0) -and ($ptFail -eq 0) -and ($ptOk -ge 19) -and ($pt.Out -match "publish gate: PDF self-test OK") -and ($pt.Out -match "naming pypdf 4\.1\.0")) ($pt.Out + "`n" + $pt.Err)

# The lines the gate printed about one file: from its "ok" / "REFUSED" / "CANNOT CHECK" line to the next one.
function Gate-Block([string]$Text, [string]$FileName) {
  $take = $false
  $out = @()
  foreach ($ln in ($Text -split "`r?`n")) {
    if ($ln -match '^\s+(ok|REFUSED|CANNOT CHECK)\s+(\S+)') { $take = ($Matches[2].TrimEnd(':') -eq $FileName) }
    elseif ($ln -match '^\s*publish gate:') { $take = $false }
    if ($take) { $out += $ln }
  }
  return ($out -join "`n")
}
$FileOf = @{ page = "benchmark_combined.html"; pdf = "benchmark_combined_report.pdf"; knowledge = "knowledge.html" }
$PlantOf = @{ page = "PlantPage"; pdf = "PlantPdf"; knowledge = "PlantKnowledge" }

$b = New-Bench "gate_clean"
$r = Invoke-Publish $b @("-Publish")
$i6 = $r.Out.IndexOf("[6] building"); $i7 = $r.Out.IndexOf("[7] the gate"); $iPass = $r.Out.IndexOf("publish gate: PASSED - no private item in 3 file(s)."); $i8 = $r.Out.IndexOf("[8] copying")
Check "clean files: exit code 0; the gate ran after the build and before the copy, read the page, the text of the PDF and the knowledge page, and passed; the three COPY lines follow" (($r.Code -eq 0) -and ($i6 -ge 0) -and ($i7 -gt $i6) -and ($iPass -gt $i7) -and ($i8 -gt $iPass) -and (@($r.Marker | Where-Object { $_ -like "COPY *" }).Count -eq 3) -and ((Gate-Block $r.Out "benchmark_combined.html") -match "^\s+ok\s") -and ((Gate-Block $r.Out "benchmark_combined_report.pdf") -match "^\s+ok\s+\S+\s+\((PyMuPDF|pypdf)") -and ((Gate-Block $r.Out "knowledge.html") -match "the public product of gen_okf\.py")) (($r.Marker -join "`n") + "`n" + $r.Out)
Check "... and the gate says in its first line how many names it searches for and where they come from: the names this machine tells, and the 2 entries of the private word list (the made-up list of this selftest; its 'note:' entry is counted and not searched for)" ($r.Out -match "publish gate: 3 file\(s\), 19 kinds of private item; names searched for: \d+ learned from this machine, 2 of the private word list \(1 'note:' entries are not searched for\)") $r.Out

$lookalike = "NVIDIA driver 32.0.16.1060 and build 300.1.2.3; it listens on 127.0.0.1:11434 and on 0.0.0.0; the page is https://locallm.fregene.ai/; sha256 112638d7b402c34f5ed33faad7630893a3bdfcdbdfe7ac006bd44d7a5336c482; the retry retrunc@49k; hf.co/someone/model-GGUF:Q4_K_M; ssh exit 255"
$b = New-Bench "gate_lookalikes" @{ PlantPage = $lookalike; PlantPdf = $lookalike; PlantKnowledge = $lookalike }
$r = Invoke-Publish $b @("-Publish")
$okAll = $true
foreach ($f in $FileOf.Values) { $blk = Gate-Block $r.Out $f; if (-not (($blk -match "^\s+ok\s") -and ($blk -match "ipv4-address 0\.0\.0\.0 x\d") -and ($blk -match "ipv4-address 127\.0\.0\.1 x\d") -and ($blk -match "site-subdomain locallm\.fregene\.ai x\d"))) { $okAll = $false } }
Check "what only looks private passes, in each of the three files: a version number of four parts (32.0.16.1060 is no address - a part above 255 - and no word switches the check off), the loopback address, 0.0.0.0, the site's own host name, a SHA-256, a token budget written with @ - exit code 0, three COPY lines, and the gate names the allowed values it met" (($r.Code -eq 0) -and $okAll -and (@($r.Marker | Where-Object { $_ -like "COPY *" }).Count -eq 3) -and $r.Out.Contains("publish gate: PASSED")) (($r.Marker -join "`n") + "`n" + $r.Out)

# One case per kind of private item: kind, the file it is planted in, the planted text, and the part of
# it that must NOT be printed ("" = not checked). The token is put together here, so that this file holds
# nothing a secret scanner would report.
$fakeToken = "hf_" + "Q9w8E7r6T5y4U3i2O1p0A9s8D7f6G5h4"
$gateCases = @(
  @("tunnel-or-account-id",     "page",      ("the tunnel id " + $UuidA + " was created in May"),                     $UuidA),
  @("tunnel-or-account-id",     "pdf",       "account 0123456789abcdef0123456789abcdef pays for it",                  "0123456789abcdef0123456789abcdef"),
  @("uuid",                     "knowledge", ("GPU-" + $UuidB + " was lost that night"),                              $UuidB),
  @("cloudflare-tunnel-domain", "page",      ("the CNAME points at " + $TunnelHost),                               $TunnelHost),
  @("ipv4-address",             "pdf",       "the stand answers at 203.0.113.7 today",                                 "203.0.113.7"),
  @("site-subdomain",           "knowledge", ("the panel is https://" + $OtherHost + "/login"),                        $OtherHost),
  @("private-network-host",     "page",      "copy it to plantbox.local first",                                        "plantbox.local"),
  @("ipv6-address",             "pdf",       ("it also answers at " + $V6Address + " inside"),                         $V6Address),
  @("mac-address",              "knowledge", ("the card " + $MacAddress + " is the second one"),                       $MacAddress),
  @("unc-host",                 "page",      "the blobs lie on \\plantnas\models\blobs",                               "plantnas"),
  @("private-word",             "pdf",       "ask about plantprivateword tomorrow",                                    "plantprivateword"),
  @("working-note-reference",   "knowledge", "one sample per cell (see memory plant-note-about-noise)",                "plant-note-about-noise"),
  @("user-profile-path",        "page",      "the log is C:\Users\xxxxxxxx\AppData\Local\Temp\run.log",                "xxxxxxxx"),
  @("local-path",               "pdf",       "the blobs are in D:\temp\blobs\sha256-00",                               "D:\temp\blobs"),
  @("email-address",            "knowledge", "write to owner.planted@example.net",                                     "owner.planted@example.net"),
  @("ssh-target",               "page",      "ssh plantuser@plantbox uptime",                                          "plantuser@plantbox"),
  @("token",                    "pdf",       ("the token is " + $fakeToken),                                           $fakeToken),
  @("private-knowledge-page",   "knowledge", ("a page of the local bundle " + $MarkerPrivate),                         "")
)
# The two kinds of name the gate learns from the machine it runs on. No name is written here, or in the
# gate: the name of THIS computer and of the account this test runs under are taken from the environment
# when the test runs. (A name the gate does not search for - a general word such as "user", or one of
# fewer than three characters - gives no case; the check after the loop says how many kinds were planted.)
$generic = @("git", "root", "admin", "administrator", "user", "users", "guest", "owner", "default", "public", "ubuntu", "debian", "pi", "localhost", "desktop", "server", "home", "host", "test")
$machine = [string]$env:COMPUTERNAME
if (($machine.Length -ge 4) -and ($machine -match '^[A-Za-z0-9-]+$') -and ($generic -notcontains $machine.ToLowerInvariant())) { $gateCases += ,@("home-machine-name", "page", ("the box " + $machine + " was rebooted"), "") }
$account = [string]$env:USERNAME
if (($account.Length -ge 4) -and ($account -match '^[A-Za-z0-9-]+$') -and ($generic -notcontains $account.ToLowerInvariant()) -and ($account -ne $machine)) { $gateCases += ,@("account-name", "knowledge", ("it was logged in as " + $account + " that night"), "") }
$n = 0
foreach ($case in $gateCases) {
  $n++
  $file = $FileOf[$case[1]]
  $opt = @{}; $opt[$PlantOf[$case[1]]] = $case[2]
  $b = New-Bench ("gate_plant_{0:d2}" -f $n) $opt
  $r = Invoke-Publish $b @("-Publish")
  $blk = Gate-Block $r.Out $file
  $others = @($FileOf.Values | Where-Object { $_ -ne $file } | Where-Object { -not ((Gate-Block $r.Out $_) -match "^\s+ok\s") })
  $hidden = (-not $case[3]) -or (-not $r.Out.Contains($case[3]))
  Check ("{0} in the {1}: exit code 16 after the build; the gate names the file, the kind and the place, and prints nothing of the value (no character of it, not its length); the other two files pass; no COPY line, the copy step is not reached, 'Nothing was copied to the site.'" -f $case[0], $(if ($case[1] -eq "pdf") { "text of the PDF" } elseif ($case[1] -eq "page") { "page" } else { "knowledge page" })) `
        (($r.Code -eq 16) -and ((Steps $r) -eq "st_a,st_b,st_c,summary,build,okf") -and ($blk -match "^\s+REFUSED\s") -and $blk.Contains("[" + $case[0] + "] ") -and ($blk -match "(line \d+, column \d+|page \d+)") -and ($blk -notmatch "characters\)") -and $hidden -and ($others.Count -eq 0) -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied) -and ($r.Out -match "PUBLISH STOPPED \(exit code 16\): the gate refused") -and (-not $r.Out.Contains("[8] copying"))) (($r.Marker -join "`n") + "`n" + $r.Out)
}
Check ("the cases above cover every kind of private item the gate lists - but the name of the computer and of the account on a machine where that name is a general word or too short to be searched for ({0} kinds planted, of 19)" -f @($gateCases | ForEach-Object { $_[0] } | Sort-Object -Unique).Count) (@($gateCases | ForEach-Object { $_[0] } | Sort-Object -Unique).Count -ge 17) ""
Check "none of these runs started the copy tool" (Never-Copied) ""

$b = New-Bench "gate_plant_no_publish" @{ PlantPdf = "the stand answers at 203.0.113.7 today" }
$r = Invoke-Publish $b
Check "without -Publish the gate runs as well: a build that could not be published ends with exit code 16, not with 'NOT PUBLISHED' and exit code 0" (($r.Code -eq 16) -and ($r.Out -notmatch "NOT PUBLISHED") -and $r.Out.Contains("[ipv4-address] ") -and $r.Out.Contains($NothingCopied)) $r.Out
$b = New-Bench "gate_plant_whatif" @{ PlantKnowledge = "the stand answers at 203.0.113.7 today" }
$r = Invoke-Publish $b @("-Publish", "-WhatIf")
Check "the same with -Publish -WhatIf: exit code 16, and no copy plan is printed for files the gate refuses" (($r.Code -eq 16) -and ($r.Out -notmatch "What if") -and ($r.Out -notmatch "DRY RUN FINISHED") -and ($r.Marker.Count -eq 0)) $r.Out

# the gate fails closed
$b = New-Bench "gate_missing" @{ NoGate = $true }
$r = Invoke-Publish $b @("-Publish")
Check "publish_gate.py is missing: exit code 16 after the build - files that cannot be checked are not published" (($r.Code -eq 16) -and ((Steps $r) -eq "st_a,st_b,st_c,summary,build,okf") -and ($r.Out -match "PUBLISH STOPPED \(exit code 16\): publish_gate\.py is not in ") -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied)) $r.Out
$b = New-Bench "gate_crashes" @{ GateExit = 3 }
$r = Invoke-Publish $b @("-Publish")
Check "a gate that ends with an exit code it does not document (3): exit code 16, 'the gate could not do its work' - only exit code 0 of the gate lets a run go on" (($r.Code -eq 16) -and ($r.Out -match "PUBLISH STOPPED \(exit code 16\): the gate could not do its work \(publish_gate\.py ended with exit code 3\)") -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied)) $r.Out
$b = New-Bench "gate_bad_pdf" @{ BadPdf = $true }
$r = Invoke-Publish $b @("-Publish")
Check "a PDF whose text cannot be read (the bytes '%PDF-1.4 stub'): the gate says CANNOT CHECK and ends with exit code 2; the run stops with exit code 16 and nothing is copied" (($r.Code -eq 16) -and ((Gate-Block $r.Out "benchmark_combined_report.pdf") -match "CANNOT CHECK") -and ($r.Out -match "the gate could not do its work \(publish_gate\.py ended with exit code 2\)") -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied)) $r.Out
Check "none of these runs started the copy tool" (Never-Copied) ""

# What the review of 2026-12-09 found open in the gate step. Each case reached the copy step, or gave a
# wrong reason, with the first version of the step.
Write-Output "P3 the gate step fails closed: exit code 0 of the gate is not enough, a gate that hangs is stopped, and what is copied is what the gate read"
$lastDot = $DocAddress.LastIndexOf(".")
$b = New-Bench "gate_pdf_linebreak" @{ PlantPdf = ("the stand answers at " + $DocAddress.Substring(0, $lastDot + 1) + "`n" + $DocAddress.Substring($lastDot + 1) + " today") }
$r = Invoke-Publish $b @("-Publish")
$blk = Gate-Block $r.Out "benchmark_combined_report.pdf"
Check "an address that a line break of the PDF page splits (a narrow table cell does that): the gate puts the lines of the page together and finds it - exit code 16, the place says that a line break splits the value (old: such a value passed)" (($r.Code -eq 16) -and ($blk -match "^\s+REFUSED\s") -and ($blk -match "\[ipv4-address\] page 1, in a value that a line break splits") -and (-not $r.Out.Contains($DocAddress)) -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied)) $r.Out
$b = New-Bench "gate_page_utf16" @{ PageEncoding = "utf-16"; PlantPage = ("the stand answers at " + $DocAddress + " today") }
$r = Invoke-Publish $b @("-Publish")
$blk = Gate-Block $r.Out "benchmark_combined.html"
$pageBytes = [IO.File]::ReadAllBytes((Join-Path $b "benchmark_combined.html"))
Check "the page is saved as UTF-16 with a byte order mark and holds an address: the gate reads it as UTF-16 and refuses it - exit code 16, no COPY line (old: the bytes were read as Latin-1, nothing was found between the zero bytes, and the three files were copied)" (($pageBytes.Length -gt 2) -and ($pageBytes[0] -eq 0xFF) -and ($pageBytes[1] -eq 0xFE) -and ($r.Code -eq 16) -and ($blk -match "^\s+REFUSED\s+\S+\s+\(text, UTF-16\)") -and $blk.Contains("[ipv4-address] ") -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied)) $r.Out
foreach ($case in @(
    @("gate_exit0_silent", @{ GateExit = 0 },    "a program under the name of the gate that ends with exit code 0 and does not print the PASSED line"),
    @("gate_empty_file",   @{ GateEmpty = $true }, "publish_gate.py is an empty file (Python ends with exit code 0 and prints nothing)"))) {
  $b = New-Bench $case[0] $case[1]
  $r = Invoke-Publish $b @("-Publish")
  Check ("{0}: exit code 16 - exit code 0 alone is not accepted, the line 'publish gate: PASSED - no private item in 3 file(s).' must be there; nothing is copied (old: the three files were copied)" -f $case[2]) (($r.Code -eq 16) -and ($r.Out -match "PUBLISH STOPPED \(exit code 16\): publish_gate\.py ended with exit code 0 and did not print the line it closes a passed run with \('publish gate: PASSED - no private item in 3 file\(s\)\.'\)") -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied) -and (-not $r.Out.Contains("[8] copying"))) (($r.Marker -join "`n") + "`n" + $r.Out)
}
foreach ($case in @(
    @("gate_broken", @{ GateBroken = $true }, "publish_gate.py cannot be loaded by Python (a syntax error; exit code 1)"),
    @("gate_exit1",  @{ GateExit = 1 },       "a program under the name of the gate that ends with exit code 1 and names no file"))) {
  $b = New-Bench $case[0] $case[1]
  $r = Invoke-Publish $b @("-Publish")
  Check ("{0}: exit code 16, and the reason is 'the gate failed' - not 'the gate refused: a file holds a private item', which only a REFUSED line of the gate gives (old: it said 'refused')" -f $case[2]) (($r.Code -eq 16) -and ($r.Out -match "PUBLISH STOPPED \(exit code 16\): the gate failed: publish_gate\.py ended with exit code 1 and named no file that it refuses") -and ($r.Out -notmatch "the gate refused") -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied)) (($r.Marker -join "`n") + "`n" + $r.Out)
}
$b = New-Bench "gate_touches_page" @{ GateTouches = $true }
$r = Invoke-Publish $b @("-Publish")
Check "a file changes after the gate was started (here the stub gate itself appends a byte to the page and then says PASSED): exit code 16 before the first copy - 'index.html' is named, no COPY line, 'Nothing was copied to the site.' (old: the files were not compared again)" (($r.Code -eq 16) -and ($r.Out -match "PUBLISH STOPPED \(exit code 16\): 1 file\(s\) changed after the gate had read them: index\.html\.") -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied) -and (-not $r.Out.Contains("[8] copying"))) (($r.Marker -join "`n") + "`n" + $r.Out)
$b = New-Bench "gate_then_change_2"
$r = Invoke-Publish $b @("-Publish", "-TestChangeBeforeCopy", "2")
Check "a file changes while the copy step is running (-TestChangeBeforeCopy 2: a byte is appended to the PDF in front of its copy): exit code 14 - the page was copied, the PDF and the knowledge page were not, and the site was not asked" (($r.Code -eq 14) -and ($r.Marker.Count -eq 1) -and ($r.Marker[0] -like "COPY *index.html") -and ($r.Out -match "PUBLISH STOPPED \(exit code 14\): benchmark_combined_report\.pdf changed after the gate had read it \(file 2 of 3\); it was not copied\.")) (($r.Marker -join "`n") + "`n" + $r.Out)
Check "... and the stop says which files are on the site: 'Copied before the stop: index.html. benchmark_combined_report.pdf was NOT copied: the file changed after the gate had read it. Not copied either: knowledge.html.' - not 'Nothing was copied'" ($r.Out.Contains("THE SITE FOLDER MAY HAVE CHANGED. Copied before the stop: index.html. benchmark_combined_report.pdf was NOT copied: the file changed after the gate had read it. Not copied either: knowledge.html.") -and (-not $r.Out.Contains($NothingCopied))) $r.Out
# the private word list: publish.ps1 starts the gate with --require-private-list
$b = New-Bench "gate_no_private_list"
Remove-Item Env:REPO_GUARD_PRIVATE -ErrorAction SilentlyContinue
try { $r = Invoke-Publish $b @("-Publish") } finally { $env:REPO_GUARD_PRIVATE = $PrivateListStub }
Check "no private word list (the variable names none, and the stub directory has no git directory): the gate says CANNOT CHECK and ends with exit code 2, the run stops with exit code 16 - the names the machine does not tell would not be searched for, and that must not pass unnoticed" (($r.Code -eq 16) -and ($r.Out -match "publish gate: CANNOT CHECK - no private word list was found \(--require-private-list\)") -and ($r.Out -match "the gate could not do its work \(publish_gate\.py ended with exit code 2\)") -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied)) $r.Out
$emptyList = Join-Path $Root "private_list_empty.txt"
Write-Text $emptyList "# a private word list without an entry`nnote: plantnoteword`n"
$b = New-Bench "gate_empty_private_list"
$env:REPO_GUARD_PRIVATE = $emptyList
try { $r = Invoke-Publish $b @("-Publish") } finally { $env:REPO_GUARD_PRIVATE = $PrivateListStub }
Check "a private word list that holds no entry to search for (comments and a 'note:' line only): exit code 16 as well" (($r.Code -eq 16) -and ($r.Out -match "publish gate: CANNOT CHECK - the private word list holds no entry \(--require-private-list\)") -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied)) $r.Out
Check "none of these runs started the copy tool" (Never-Copied) ""

# The gate asked directly: further spellings of the same kinds, names learned from an ssh configuration,
# and the two lists. One process per call; nothing of publish.ps1 is involved.
Write-Output "P2 the gate asked directly: other spellings, names of an ssh configuration, the list of kinds and the allow-list"
$gd = Join-Path $Root "gate_direct"
$variants = @(
  @("v_lan.txt",     "ipv4-address",      ("inside the network it is " + $LanAddress + ":11434")),
  @("v_entity.txt",  "ipv4-address",      "the stand answers at 203&#46;0&#46;113&#46;7 today"),
  @("v_posix.txt",   "user-profile-path", "see /home/xxxxxxxx/bench/site"),
  @("v_gitbash.txt", "user-profile-path", "it lies in /c/Users/xxxxxxxx/AppData"),
  @("v_json.txt",    "user-profile-path", '{"md": "the keys are in C:\\Users\\xxxxxxxx\\keys"}'),
  @("v_scp.txt",     "ssh-target",        "scp page.html plantbox:bench/site/"),
  @("v_assign.txt",  "token",             ("api_key = " + "Zx9Kq2Lm8Tn4Rv6Bw1Yc3Hd5")),
  @("v_pem.txt",     "token",             $KeyHeader),
  @("v_apex.txt",    "site-subdomain",    ("everything else is hosted at " + $SiteDomain + ".")),
  @("v_alias.txt",   "home-machine-name", "restart it on plantalias"),
  @("v_stand.txt",   "home-machine-name", "the stand is called teststand"),
  @("v_sshuser.txt", "account-name",      "log in as plantsshuser"),
  @("v_sshhost.txt", "home-machine-name", "connect to planthost.example.org"),
  @("v_listword.txt", "private-word",     "ask about plantprivateword tomorrow"),
  @("v_listname.txt", "private-word",     "it was written by Planted  Person in May"),
  # the spellings the review of 2026-12-09 found open
  @("v_tok_hex.txt",   "token",           ("token: " + $Hex40)),
  @("v_tok_name.txt",  "token",           ("aws_secret_access_key = " + "wJalr8Xt" + "nFEMI7Kq")),
  @("v_tok_short.txt", "token",           ("password: " + "Hunter2" + "!x")),
  @("v_tok_json.txt",  "token",           ('{"TunnelSecret":"' + $LooksRandom.Substring(0, 27) + '="}')),
  @("v_tok_bare.txt",  "token",           ("the key " + $LooksRandom + " was used that day")),
  @("v_afterdot.txt",  "ipv4-address",    ("It died." + $DocAddress + " answered instead")),
  @("v_tagsplit.txt",  "ipv4-address",    ("<p>the address <b>" + $DocAddress.Substring(0, $lastDot) + "</b>" + $DocAddress.Substring($lastDot) + "</p>")),
  @("v_zerowidth.txt", "ipv4-address",    ("the address " + $DocAddress.Substring(0, 5) + $ZeroWidth + $DocAddress.Substring(5))),
  @("v_ipv6.txt",      "ipv6-address",    ("it also answers at " + $V6Address)),
  @("v_mac.txt",       "mac-address",     ("the card " + $MacAddress)),
  @("v_unc.txt",       "unc-host",        "the blobs lie on \\plantnas\models"),
  @("v_star.txt",      "site-subdomain",  ("the certificate is for *." + $SiteDomain)),
  @("v_onefolder.txt", "local-path",      "the models are in D:\models"),
  @("v_datauri.txt",   "ipv4-address",    ('<a href="data:text/plain;base64,' + [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("the stand answers at " + $DocAddress + " today")) + '">x</a>')),
  @("v_marker.txt",    "private-knowledge-page", ("<meta content='" + [regex]::Match($MarkerPrivate, 'content="([^"]+)"').Groups[1].Value + "' name='" + [regex]::Match($MarkerPrivate, 'name="([^"]+)"').Groups[1].Value + "'>")),
  @("v_notelink.txt",  "working-note-reference", "a third data point for [[plant-note-about-noise]]")
)
foreach ($v in $variants) { Write-Text (Join-Path $gd $v[0]) $v[2] }
Write-Text (Join-Path $gd "c_clean.txt") ($lookalike + "; a word the private list only counts: plantnoteword; token=4096; max_tokens = 20000; 12.5 tokens per second; the results were copied with scp and then gemma4:31b was run again; the time 12:05:09; a five-part number 1.2.3.4.5; the fingerprint of a test, t24_tokenizer = " + $Hex40 + "; the pattern \\frac\s* of a grader")
$sshCfg = Join-Path $gd "ssh_config_stub"
Write-Text $sshCfg "Host plantalias teststand`n    HostName planthost.example.org`n    User plantsshuser`nHost *`n    ServerAliveInterval 30`n"
$g = Invoke-Python (@($GateScript, "--ssh-config", $sshCfg) + @($variants | ForEach-Object { Join-Path $gd $_[0] }) + @((Join-Path $gd "c_clean.txt")))
$bad = @($variants | Where-Object { $blk = Gate-Block $g.Out $_[0]; -not (($blk -match "^\s+REFUSED\s") -and $blk.Contains("[" + $_[1] + "] ")) } | ForEach-Object { $_[0] })
Check ("each of {0} further files is refused with its kind: a private-range address, an address written with HTML entities, a profile path in POSIX, Git Bash and JSON spelling, a copy target, name = value, a private key header, the bare domain of the site, a host, a host name and a user of an ssh configuration (kinds home-machine-name and account-name), the made-up nickname of a stand that is the second name of the same Host line (no name of a machine is on the allow-list), a word and a two-word name of the private word list of repo_guard.py (kind private-word; a made-up list here) - and the spellings a review found open: a token of 40 hex digits after a name, a name that only HOLDS the word secret, a password of nine characters, a secret in JSON, a random-looking string with no name, an address directly after a dot, an address split by a tag and by a zero-width character, an IPv6 address, a MAC address, the host of a UNC path, *.domain, a path of one folder, text as base64 in a data: URI, the private marker with single quotes and its attributes in the other order, a note name in double brackets" -f $variants.Count) (($g.Code -eq 1) -and ($bad.Count -eq 0) -and $g.Out.Contains(("publish gate: REFUSED {0} of {1} file(s)." -f $variants.Count, ($variants.Count + 1)))) (($bad -join ", ") + "`n" + $g.Out + $g.Err)
Check "... the address behind HTML entities is found in the text as a browser reads it, and the place says so" ((Gate-Block $g.Out "v_entity.txt").Contains("(after HTML entities are resolved)")) (Gate-Block $g.Out "v_entity.txt")
Check "... the file of look-alikes passes next to them - also token=4096, max_tokens = 20000, a model tag after the word scp, a time, a number of five parts, the id of a test that holds the word token with a fingerprint after it, a regular expression with two backslashes - and the gate names no allowed name of a machine in it: the allow-list holds none" (((Gate-Block $g.Out "c_clean.txt") -match "^\s+ok\s") -and (-not (Gate-Block $g.Out "c_clean.txt").Contains("home-machine-name"))) (Gate-Block $g.Out "c_clean.txt")
$leaks = @(@($LanAddress, $DocAddress, $V6Address, $MacAddress, $Hex40, $LooksRandom, "xxxxxxxx", "plantalias", "teststand", "plantsshuser", "planthost.example.org", "plantprivateword", "plantnas", "plant-note-about-noise", ("Zx9Kq2Lm8Tn4Rv6" + "Bw1Yc3Hd5")) | Where-Object { $g.Out.Contains($_) -or $g.Err.Contains($_) })
Check "... and no planted value is printed, not even in part: the gate gives the kind and the place of a finding, and nothing of the value - not a character of it, not its length" (($leaks.Count -eq 0) -and ($g.Out -match "(?m)\[home-machine-name\] line 1, column \d+(, \d+ times)?\r?$") -and ($g.Out -notmatch "characters\)")) (($leaks -join ", ") + "`n" + $g.Out)
$g = Invoke-Python @($GateScript, (Join-Path $gd "c_clean.txt"))
Check "the file of look-alikes alone: exit code 0, 'PASSED'" (($g.Code -eq 0) -and $g.Out.Contains("publish gate: PASSED - no private item in 1 file(s).")) ($g.Out + $g.Err)
$g = Invoke-Python @($GateScript, (Join-Path $gd "no_such_file.html"))
Check "a file that does not exist: exit code 2, CANNOT CHECK - never 'PASSED'" (($g.Code -eq 2) -and $g.Out.Contains("CANNOT CHECK") -and (-not $g.Out.Contains("PASSED"))) ($g.Out + $g.Err)
$g = Invoke-Python @($GateScript, "--list")
$kinds = @([regex]::Matches($g.Out, '(?m)^  ([a-z0-9-]+)\s{2,}(\S.*)$') | ForEach-Object { $_.Groups[1].Value })
$iAllow = $g.Out.IndexOf("Allow-list (ALLOW)"); $iWords = $g.Out.IndexOf("Private names: none is written in this file")
$allowText = ""; if (($iAllow -ge 0) -and ($iWords -gt $iAllow)) { $allowText = $g.Out.Substring($iAllow, $iWords - $iAllow) }
$allow = @([regex]::Matches($allowText, '(?m)^  ([a-z0-9-]+)\s+(\S+)\s+(\S.*)$') | ForEach-Object { @{ kind = $_.Groups[1].Value; value = $_.Groups[2].Value; why = $_.Groups[3].Value.Trim() } })
$planted = @($gateCases | ForEach-Object { $_[0] } | Sort-Object -Unique)
$listedKinds = @()
if ($iAllow -gt 0) { $listedKinds = @([regex]::Matches($g.Out.Substring(0, $iAllow), '(?m)^  ([a-z0-9-]+)\s{2,}\S.{20,}$') | ForEach-Object { $_.Groups[1].Value }) }
Check ("the list is in one place and can be printed: --list gives {0} kinds, each with a reason, and every kind planted above is one of them" -f $listedKinds.Count) (($g.Code -eq 0) -and ($listedKinds.Count -eq 19) -and (@($planted | Where-Object { $listedKinds -notcontains $_ }).Count -eq 0)) $g.Out
Check ("the allow-list holds exact values only, each with a reason: the loopback address, 0.0.0.0 and the site's own host name - no name of a machine and no copy target ({0} entries, none with a wildcard)" -f $allow.Count) (($allow.Count -eq 3) -and (((@($allow | ForEach-Object { $_.kind + " " + $_.value } | Sort-Object)) -join "|") -eq "ipv4-address 0.0.0.0|ipv4-address 127.0.0.1|site-subdomain locallm.fregene.ai") -and (@($allow | Where-Object { ($_.value -match '[*?\[\]()|^$\\]') -or ($_.why.Length -lt 15) }).Count -eq 0)) $allowText
$gsrc = [IO.File]::ReadAllText($GateScript)
# No private name stands in the gate, in any form. Its first version held salted SHA-256 digests of six real names;
# a review got all six back by trying names (the salt stood in the same file, and the names were short).
$hex64 = @([regex]::Matches($gsrc, '(?<![0-9A-Fa-f])[0-9A-Fa-f]{64}(?![0-9A-Fa-f])') | ForEach-Object { $_.Value })
Check ("publish_gate.py holds no private name in any form: no table of digests (PRIVATE_WORDS), no hashing, no salt, no option that makes a digest; the one string of 64 hex digits in it is the made-up SHA-256 of a clean sample ({0} found). The names come from the machine and from the private word list, which the gate reads the way repo_guard.py does" -f $hex64.Count) (($gsrc -notmatch 'PRIVATE_WORDS') -and ($gsrc -notmatch 'hashlib') -and ($gsrc -notmatch '(?i)\bsalt\b') -and ($gsrc -notmatch 'hash-word') -and ($hex64.Count -le 1) -and ($gsrc -match 'def private_list_words\(') -and ($gsrc -match 'def local_names\(') -and ($gsrc -match 'def self_check\(\)') -and $gsrc.Contains('"--require-private-list"')) ($hex64 -join ", ")

# --------------------------------------------------------------------------------- the published knowledge page
Write-Output "K  the knowledge page that is published is the public product of gen_okf.py, never the page of the local bundle"
$b = New-Bench "kn_pass"
$r = Invoke-Publish $b @("-Publish")
$copies = @($r.Marker | Where-Object { $_ -like "COPY *" })
$privateFile = Join-Path $b "knowledge\knowledge_private.html"
$privateText = ""; if (Test-Path -LiteralPath $privateFile) { $privateText = [IO.File]::ReadAllText($privateFile) }
Check "the benchmark directory holds both products - the public page in knowledge_public\, written by this run, and the page of the local bundle (private marker, a lesson, a tunnel id) in knowledge\, left by an earlier run with the notes - and the third COPY line names the public one; no COPY line names a file under knowledge\" (($r.Code -eq 0) -and ($copies.Count -eq 3) -and ($copies[2] -eq ("COPY " + (Join-Path $b "knowledge_public\knowledge.html") + " -> " + $StubTarget + "/knowledge.html")) -and (@($copies | Where-Object { $_ -like "*\knowledge\*" }).Count -eq 0) -and $privateText.Contains($MarkerPrivate) -and $privateText.Contains("/lessons/") -and $privateText.Contains($UuidA) -and (-not (Test-Path -LiteralPath (Join-Path $b "knowledge\knowledge.html")))) (($r.Marker -join "`n") + "`n" + $r.Out)
$g = Invoke-Python @($GateScript, $privateFile)
Check "... and that page of the local bundle is one the gate would refuse: it carries the private marker and the tunnel id" (($g.Code -eq 1) -and (Gate-Block $g.Out "knowledge_private.html").Contains("[private-knowledge-page] ") -and (Gate-Block $g.Out "knowledge_private.html").Contains("[tunnel-or-account-id] ") -and (-not $g.Out.Contains($UuidA))) ($g.Out + $g.Err)
foreach ($case in @(
    @("private",  "the PRIVATE product stands where the public page belongs (a generator that mixes the two up)", "it carries the marker of the PRIVATE product"),
    @("nomarker", "a page without a marker stands there (the page as the generator wrote it until 2026-12-09)",   "it does not carry the marker of the public product"),
    @("lesson",   "a page with the public marker and a lesson among its documents stands there",                 "documents of a type the public page does not have: Lesson"))) {
  $b = New-Bench ("kn_" + $case[0]) @{ KnowledgeKind = $case[0] }
  $r = Invoke-Publish $b @("-Publish")
  $blk = Gate-Block $r.Out "knowledge.html"
  Check ("{0}: exit code 16 - the gate says that the file is NOT the public knowledge page, and why; nothing is copied" -f $case[1]) (($r.Code -eq 16) -and ($blk -match "^\s+REFUSED\s") -and $blk.Contains("NOT the public knowledge page") -and $blk.Contains("[not-the-public-knowledge-page] ") -and $blk.Contains($case[2]) -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied)) (($r.Marker -join "`n") + "`n" + $r.Out)
}
$mFiles = [regex]::Match($src, '(?ms)^\$PublishedFiles = @\((.*?)^\)')
$mOkf = [regex]::Match($src, '(?m)^\$r = Invoke-Step \$Python \(.*gen_okf\.py.*$')
Check "publish.ps1 names the public page, and only it: the list of published files holds knowledge_public\knowledge.html and no file under knowledge\; gen_okf.py is given the folder of the public page with --public-dir, and is called with --public-only - a publication run does not open the private notes (every run above that reached the gate shows it: the stub ends with exit code 9 without that option)" ($mFiles.Success -and $mFiles.Groups[1].Value.Contains('@("knowledge_public\knowledge.html", "knowledge.html")') -and ($mFiles.Groups[1].Value -notmatch '"knowledge\\') -and (([regex]::Matches($mFiles.Groups[1].Value, '(?m)^\s*@\(')).Count -eq 3) -and $mOkf.Success -and $mOkf.Value.Contains('--public-dir "{3}"') -and $mOkf.Value.Contains(' --public-only ') -and (-not $mOkf.Value.Contains('--notes-dir')) -and $mOkf.Value.Contains('(Join-Path $BuildDir $PublicKnowledgeDir)') -and ($src -match '(?m)^\$PublicKnowledgeDir = "knowledge_public"\r?$') -and (-not $src.Contains('BENCH_OKF_NOTES = '))) ($mFiles.Value + "`n" + $mOkf.Value)
Check "none of these runs started the copy tool" (Never-Copied) ""

# The REAL gen_okf.py, on a small fixture in the scratch folder: two models, a made-up notes folder. It
# reads its programs (test_descriptions.py, master_table.py, publish_gate.py) next to itself and everything
# else from the fixture, and writes into the scratch folder only. The real notes folder is never named.
Write-Output "K2 the real gen_okf.py on a fixture: the public page holds nothing of the private notes and no private item of a public source"
if ($Absent -contains "gen_okf.py") {
  Skip ("section K2, its {0} checks" -f 18) ("gen_okf.py: " + $WhyAbsent)
} else {
  $fx = Join-Path $Root "okf_fixture"
  $Coding = -join ([char[]](0x041A, 0x043E, 0x0434, 0x0438, 0x043D, 0x0433))      # the heading of the coding matrix on the page
  Write-Text (Join-Path $fx "src\models_meta.json") '{"canon": {"stub-model:7b": "stub-model-7b", "other-model:3b": "other-model-3b"}, "label": {"stub-model-7b": "Stub Model 7B", "other-model-3b": "Other Model 3B"}, "vram": {"stub-model-7b": 5, "other-model-3b": 3}}'
  Write-Text (Join-Path $fx "src\known_models.txt") ("# a comment line`nstub-model:7b    # found 11-20, tabled 11-21. Passes 30 of 32 coding tasks. The stand answered at 198.51.100.77 that day. Its log is C:\Users\xxxxxxxx\logs\run.log, kept for a week. The retry at 49k rescued two cells.`nother-model:3b   # tabled 11-22; a fine-tune of Stub Model 7B, weaker on long context (see memory fixture-note-about-noise). One sample per cell, cf. fixture-budget-note-name. THIRD DATA POINT FOR [[fixture-note-about-noise]]. The standing fixture-budget-note-name point holds, and the first-code-block grader is not involved.`n")
  Write-Text (Join-Path $fx "page.html") ('<html><body><section><h3>' + $Coding + '</h3><table><tr data-m="stub-model-7b"><td><span class="scn">30/32</span></td></tr><tr data-m="other-model-3b"><td><span class="scn">12/32</span></td></tr></table></section><script id="mdata" type="application/json">{"stub-model-7b": {"c": [30, 32]}, "other-model-3b": {"c": [12, 32]}}</script></body></html>')
  Write-Text (Join-Path $fx "notes\planted-note.md") ("---`nname: planted-note`ndescription: PLANTED-LESSON-TEXT how the site is served`ntype: project`n---`nThe site runs through a tunnel. Tunnel id: " + $UuidA + ". The panel is https://" + $OtherHost + "/. Stub Model 7B was measured on plantprivateword.`n")
  $okfArgs = @($GenOkfScript, "--sources-dir", (Join-Path $fx "src"), "--page", (Join-Path $fx "page.html"))
  $g1 = Invoke-Python ($okfArgs + @("--notes-dir", (Join-Path $fx "notes"), "--out-dir", (Join-Path $fx "out1\knowledge"), "--public-dir", (Join-Path $fx "out1\knowledge_public")))
  $pubFile = Join-Path $fx "out1\knowledge_public\knowledge.html"
  $prvFile = Join-Path $fx "out1\knowledge\knowledge_private.html"
  $pub = ""; if (Test-Path -LiteralPath $pubFile) { $pub = [IO.File]::ReadAllText($pubFile, [Text.Encoding]::UTF8) }
  $prv = ""; if (Test-Path -LiteralPath $prvFile) { $prv = [IO.File]::ReadAllText($prvFile, [Text.Encoding]::UTF8) }
  Check "both products are written, under different names in different folders, and no file of the old name knowledge\knowledge.html" (($g1.Code -eq 0) -and $pub -and $prv -and (-not (Test-Path -LiteralPath (Join-Path $fx "out1\knowledge\knowledge.html"))) -and (Test-Path -LiteralPath (Join-Path $fx "out1\knowledge\lessons\planted-note.md"))) ($g1.Out + $g1.Err)
  $fromNotes = @(@("PLANTED-LESSON-TEXT", "7c9e6679", $OtherHost, "plantprivateword", "planted-note", "/lessons/") | Where-Object { $pub.Contains($_) })
  Check "the public page: the public marker, both models with their scores - and nothing of the notes folder: no lesson, no text of a note, no link to one" ($pub.Contains($MarkerPublic) -and (-not $pub.Contains($MarkerPrivate)) -and $pub.Contains("Stub Model 7B") -and $pub.Contains("30/32") -and $pub.Contains("Other Model 3B") -and ($fromNotes.Count -eq 0)) ($fromNotes -join ", ")
  $fromSource = @(@("198.51.100.77", "xxxxxxxx", "C:\\Users") | Where-Object { $pub.Contains($_) })
  Check "... and of the note of known_models.txt that holds an address and a profile path, the two sentences that hold them are left out ('[...]' stands there) and the sentences around them are kept" (($fromSource.Count -eq 0) -and $pub.Contains("[...]") -and $pub.Contains("Passes 30 of 32 coding tasks.") -and $pub.Contains("The retry at 49k rescued two cells.")) ($fromSource -join ", ")
  Check "... the generator reports the place in the source, with the kinds, and does not print the values: known_models.txt line 2" (($g1.Err -match "gen_okf: NOTE:\s+known_models\.txt line 2 \(the note of stub-model:7b\): ipv4-address x1, user-profile-path x1") -and (-not $g1.Err.Contains("198.51.100.77")) -and (-not $g1.Err.Contains("xxxxxxxx"))) $g1.Err
  $stillThere = [IO.File]::ReadAllText((Join-Path $fx "src\known_models.txt"))
  Check "... and the source itself is not changed: the generator cleans what it writes" ($stillThere.Contains("198.51.100.77") -and $stillThere.Contains("C:\Users\xxxxxxxx") -and $stillThere.Contains("see memory fixture-note-about-noise")) ""
  # The model notes point to working notes by name; the notes are not published. The public page leaves the
  # pointers out, by their shape - the generator does not know the names of the notes in its first part.
  $pointers = @(@("fixture-note-about-noise", "fixture-budget-note-name", "see memory", "[[fixture") | Where-Object { $pub.Contains($_) })
  Check "the pointers of a model note to working notes are left out of the public page - 'see memory <name>', 'cf. <name>', '[[<name>]]', and a further mention of a name that stood in such a shape - and the sentences around them are kept; an ordinary compound word (first-code-block) stays" (($pointers.Count -eq 0) -and $pub.Contains("weaker on long context.") -and $pub.Contains("One sample per cell, [...].") -and $pub.Contains("THIRD DATA POINT FOR [...].") -and $pub.Contains("The standing [...] point holds") -and $pub.Contains("the first-code-block grader is not involved")) ($pointers -join ", ")
  Check "... the generator reports the line of the source and the number of pointers, and the local bundle - which is private - keeps the note as it is written" (($g1.Err -match "gen_okf: NOTE: 1 text\(s\) of the public sources point to working notes that are not published \(4 pointer\(s\), 2 name\(s\) of notes\)") -and ($g1.Err -match "gen_okf: NOTE:\s+known_models\.txt, lines 3\r?\n") -and $prv.Contains("see memory fixture-note-about-noise") -and $prv.Contains("[[fixture-note-about-noise]]")) $g1.Err
  Check "the page of the local bundle holds the notes - the lesson, the tunnel id, the host name - and carries the private marker" ($prv.Contains($MarkerPrivate) -and (-not $prv.Contains($MarkerPublic)) -and $prv.Contains("PLANTED-LESSON-TEXT") -and $prv.Contains($UuidA) -and $prv.Contains($OtherHost) -and $prv.Contains("198.51.100.77")) ""
  $g = Invoke-Python @($GateScript, "--public-knowledge", $pubFile)
  Check "the gate passes the public page as the public knowledge page" (($g.Code -eq 0) -and ((Gate-Block $g.Out "knowledge.html") -match "the public product of gen_okf\.py")) ($g.Out + $g.Err)
  $g = Invoke-Python @($GateScript, "--public-knowledge", $prvFile)
  $blk = Gate-Block $g.Out "knowledge_private.html"
  Check "the gate refuses the page of the local bundle: not the public page, and private items of several kinds" (($g.Code -eq 1) -and $blk.Contains("[not-the-public-knowledge-page] ") -and $blk.Contains("[tunnel-or-account-id] ") -and $blk.Contains("[site-subdomain] ") -and $blk.Contains("[private-word] ") -and $blk.Contains("[ipv4-address] ") -and $blk.Contains("[private-knowledge-page] ")) ($g.Out + $g.Err)
  $g2 = Invoke-Python ($okfArgs + @("--public-only", "--notes-dir", (Join-Path $fx "no_such_notes_folder"), "--out-dir", (Join-Path $fx "out2\knowledge"), "--public-dir", (Join-Path $fx "out2\knowledge_public")))
  $pubFile2 = Join-Path $fx "out2\knowledge_public\knowledge.html"
  $sameBytes = (Test-Path -LiteralPath $pubFile) -and (Test-Path -LiteralPath $pubFile2) -and ((Get-FileHash -LiteralPath $pubFile -Algorithm SHA256).Hash -eq (Get-FileHash -LiteralPath $pubFile2 -Algorithm SHA256).Hash)
  Check "with --public-only and a notes folder that does not exist the public page is the same file, byte for byte: the notes have no part in it; the local bundle is not written" (($g2.Code -eq 0) -and $sameBytes -and (-not (Test-Path -LiteralPath (Join-Path $fx "out2\knowledge"))) -and $g2.Err.Contains("the private notes were not opened")) ($g2.Out + $g2.Err)
  $g5 = Invoke-Python ($okfArgs + @("--out-dir", (Join-Path $fx "out5\knowledge"), "--public-dir", (Join-Path $fx "out5\knowledge_public")))
  $pubFile5 = Join-Path $fx "out5\knowledge_public\knowledge.html"
  $sameBytes5 = (Test-Path -LiteralPath $pubFile) -and (Test-Path -LiteralPath $pubFile5) -and ((Get-FileHash -LiteralPath $pubFile -Algorithm SHA256).Hash -eq (Get-FileHash -LiteralPath $pubFile5 -Algorithm SHA256).Hash)
  Check "the folder of the notes has no default: called with no --notes-dir (and no variable of the environment) the script writes the same public page, says that no notes folder was given, and builds no local bundle" (($g5.Code -eq 0) -and $sameBytes5 -and (-not (Test-Path -LiteralPath (Join-Path $fx "out5\knowledge"))) -and $g5.Err.Contains("no notes folder was given")) ($g5.Out + $g5.Err)
  Write-Text (Join-Path $fx "out6\knowledge\knowledge.html") "<html><head><title>$(-join ([char[]](0x0411, 0x0430, 0x0437, 0x0430))) $(-join ([char[]](0x0437, 0x043D, 0x0430, 0x043D, 0x0438, 0x0439))) - the page of the old name, with the lessons in it</title></head><body></body></html>"
  $oldPageText = [IO.File]::ReadAllText((Join-Path $fx "out6\knowledge\knowledge.html"), [Text.Encoding]::UTF8)
  $g6 = Invoke-Python ($okfArgs + @("--public-only", "--out-dir", (Join-Path $fx "out6\knowledge"), "--public-dir", (Join-Path $fx "out6\knowledge_public")))
  $kept = @(Get-ChildItem -LiteralPath (Join-Path $fx "out6\knowledge") -File | Where-Object { $_.Name -match '^knowledge_private_old_\d{4}-\d{2}-\d{2}\.html$' })
  $keptText = ""; if ($kept.Count -eq 1) { $keptText = [IO.File]::ReadAllText($kept[0].FullName, [Text.Encoding]::UTF8) }
  Check "a page of the old name knowledge\knowledge.html, left in the bundle folder by the generator as it was, is RENAMED by every run - also by a run with --public-only - to knowledge_private_old_<date of the file>.html, and the run says so. It is not deleted: the file is the only copy of what was published (old: it was deleted)" (($g6.Code -eq 0) -and (-not (Test-Path -LiteralPath (Join-Path $fx "out6\knowledge\knowledge.html"))) -and ($kept.Count -eq 1) -and ($keptText -eq $oldPageText) -and ($oldPageText.Length -gt 50) -and ($g6.Err -match "gen_okf: renamed .*knowledge\.html -> knowledge_private_old_\d{4}-\d{2}-\d{2}\.html - the page of the old name") -and ($g6.Err -match "It was NOT deleted")) ($g6.Out + $g6.Err)
  Write-Text (Join-Path $fx "out6\knowledge\knowledge.html") $oldPageText
  $g6b = Invoke-Python ($okfArgs + @("--public-only", "--out-dir", (Join-Path $fx "out6\knowledge"), "--public-dir", (Join-Path $fx "out6\knowledge_public")))
  $kept2 = @(Get-ChildItem -LiteralPath (Join-Path $fx "out6\knowledge") -File | Where-Object { $_.Name -match '^knowledge_private_old_\d{4}-\d{2}-\d{2}(_\d+)?\.html$' })
  Check "... and a second page of the old name on the same day does not overwrite the first: it gets a number (two kept files, none of the old name)" (($g6b.Code -eq 0) -and ($kept2.Count -eq 2) -and (-not (Test-Path -LiteralPath (Join-Path $fx "out6\knowledge\knowledge.html"))) -and (@($kept2 | Where-Object { $_.Name -match '_2\.html$' }).Count -eq 1)) ($g6b.Out + $g6b.Err)
  Write-Text (Join-Path $fx "src_bad\models_meta.json") '{"canon": {"stub-model:7b": "stub-model-7b"}, "label": {"stub-model-7b": "Stub at 203.0.113.9"}, "vram": {"stub-model-7b": 5}}'
  Write-Text (Join-Path $fx "src_bad\known_models.txt") "stub-model:7b    # tabled 11-21.`n"
  $g3 = Invoke-Python @($GenOkfScript, "--sources-dir", (Join-Path $fx "src_bad"), "--page", (Join-Path $fx "page.html"), "--public-only", "--out-dir", (Join-Path $fx "out3\knowledge"), "--public-dir", (Join-Path $fx "out3\knowledge_public"))
  Check "a private item where the generator cannot leave a passage out - in the label of a model: the generator's own check with the gate finds it in the finished page, writes nothing and ends with exit code 1" (($g3.Code -eq 1) -and $g3.Err.Contains("NOTHING WAS WRITTEN") -and $g3.Err.Contains("[ipv4-address] ") -and (-not $g3.Err.Contains("203.0.113.9")) -and (-not (Test-Path -LiteralPath (Join-Path $fx "out3\knowledge_public\knowledge.html")))) ($g3.Out + $g3.Err)
  $g4 = Invoke-Python ($okfArgs + @("--public-only", "--out-dir", (Join-Path $fx "out4"), "--public-dir", (Join-Path $fx "out4\public")))
  Check "the folder of the public page inside the folder of the local bundle is refused: the two products never share a folder" (($g4.Code -eq 1) -and $g4.Err.Contains("must go to two separate folders") -and (-not (Test-Path -LiteralPath (Join-Path $fx "out4")))) ($g4.Out + $g4.Err)
  $osrc = [IO.File]::ReadAllText($GenOkfScript, [Text.Encoding]::UTF8)
  $iPublicWrite = $osrc.IndexOf('w(PUBLIC_PAGE, PUBLIC_HTML)'); $iOnly = $osrc.IndexOf('if PUBLIC_ONLY:'); $iNotes = $osrc.IndexOf('os.listdir(MEM)'); $iCheck = $osrc.IndexOf('GATE.scan_parts([("", PUBLIC_HTML)]')
  Check "in gen_okf.py the public page is checked with the gate, then written, then the script can end - and only after that is the notes folder opened: it is named in ONE listing, below all three" (($iCheck -gt 0) -and ($iPublicWrite -gt $iCheck) -and ($iOnly -gt $iPublicWrite) -and ($iNotes -gt $iOnly) -and (([regex]::Matches($osrc, 'os\.listdir\(MEM\)')).Count -eq 1) -and (([regex]::Matches($osrc, 'os\.path\.join\(MEM, ')).Count -eq 1) -and ($osrc.IndexOf('os.path.join(MEM, ') -gt $iOnly) -and (-not $osrc.Contains('os.path.join(OUT, "knowledge.html"), VIS_HTML'))) ("check at {0}, write at {1}, --public-only exit at {2}, notes opened at {3}" -f $iCheck, $iPublicWrite, $iOnly, $iNotes)
  Check "gen_okf.py holds no path of the notes folder and no default for it: the folder is --notes-dir or the variable BENCH_OKF_NOTES, and without either the script stops after the public page" (($osrc -notmatch 'expanduser') -and ($osrc -notmatch 'C--work') -and $osrc.Contains('MEM   = _opt("--notes-dir") or os.environ.get("BENCH_OKF_NOTES") or ""') -and $osrc.Contains('PUBLIC_ONLY = ("--public-only" in sys.argv) or not MEM')) ""
}

# --------------------------------------------------------------------------------- a selftest that does not end
Write-Output "T  a selftest that does not end is stopped at the time limit and counts as not passed"
$b = New-Bench "hangs" @{ SleepB = 120 }
$t0 = Get-Date
$r = Invoke-Publish $b @("-Publish", "-SelftestTimeoutMin", "0.25")
$took = [int]((Get-Date) - $t0).TotalSeconds
$pidFile = Join-Path $b "st_b.pid"
$alive = $true
if (Test-Path -LiteralPath $pidFile) {
  $hp = [int](Get-Content -LiteralPath $pidFile -Raw)
  $alive = $null -ne (Get-Process -Id $hp -ErrorAction SilentlyContinue)
}
Check ("a selftest that sleeps for two minutes under a limit of a quarter of a minute: exit code 10 after {0} s, the selftest after it not run, nothing built, nothing copied" -f $took) (($r.Code -eq 10) -and ($took -lt 90) -and ((Steps $r) -eq "st_a,st_b") -and (-not (Built $b)) -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied)) ((Steps $r) + "`n" + $r.Out)
Check "... the message says it is the time limit, not a verdict of the selftest, and the stopped process is gone" (($r.Out -match "selftest 2 of 3 did not end within the time limit of 0\.25 minute\(s\): st_b\.py\. It was stopped; that is not a verdict of the selftest") -and (-not $alive)) $r.Out
# the gate has a time limit as well (review of 2026-12-09: a gate that hangs never ended)
$b = New-Bench "gate_hangs" @{ GateSleep = 120 }
$t0 = Get-Date
$r = Invoke-Publish $b @("-Publish", "-GateTimeoutMin", "0.1")
$took = [int]((Get-Date) - $t0).TotalSeconds
$pidFile = Join-Path $b "gate.pid"
$alive = $true
if (Test-Path -LiteralPath $pidFile) {
  $hp = [int](Get-Content -LiteralPath $pidFile -Raw)
  $alive = $null -ne (Get-Process -Id $hp -ErrorAction SilentlyContinue)
}
Check ("a gate that does not end (it sleeps for two minutes) under a limit of a tenth of a minute: exit code 16 after {0} s - it is stopped, the message says that this is the time limit and not a verdict of the gate, the stopped process is gone, and nothing is copied (old: the run never ended)" -f $took) (($r.Code -eq 16) -and ($took -lt 90) -and ($r.Out -match "PUBLISH STOPPED \(exit code 16\): the gate did not end within the time limit of 0\.1 minute\(s\) and was stopped\. That is not a verdict of the gate") -and (-not $alive) -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied)) $r.Out

# --------------------------------------------------------------------------------- the test options on the script's own directory
Write-Output "H  -TestCopyFailAt / -TestSiteAnswer / -TestOriginStamp / -TestHeadFailures / -TestPublicAnswer / -TestChangeBeforeCopy are refused when the script works on its own directory (they cannot touch a real publication)"
$own = Join-Path $Root "own_dir"
$null = New-Item -ItemType Directory -Force -Path $own
$ownScript = Join-Path $own "publish.ps1"
Copy-Item -LiteralPath $PublishScript -Destination $ownScript
foreach ($opt in @(@("-TestCopyFailAt", "1"), @("-TestSiteAnswer", "down"), @("-TestOriginStamp", "protocol=vOLD"), @("-TestHeadFailures", "1"), @("-TestPublicAnswer", "302 https://plantedteam.cloudflareaccess.com/cdn-cgi/access/login/x"), @("-TestChangeBeforeCopy", "1"))) {
  $all = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", $ownScript, "-Publish", "-WhatIf", "-CopyTool", $CopyStub, "-SshTool", $SshStub, "-Target", $StubTarget) + $opt
  $o = (& powershell.exe @all 2>&1 | Out-String)
  $c = $LASTEXITCODE
  Check ("a copy of publish.ps1 run from its own (empty) folder with {0}: exit code 2 with the reason, before the selftest list is even printed" -f $opt[0]) (($c -eq 2) -and ($o -match "they work in a test run only") -and ($o -notmatch "Selftest set:") -and (@(Get-ChildItem -LiteralPath $own).Count -eq 1)) $o
}

# --------------------------------------------------------------------------------- the copy target
# publish.ps1 holds no copy target of its own. It takes the target from
# -Target, else from the environment variable BENCH_PUBLISH_TARGET, else from the first line of the local
# file publish_target.local.txt next to the script. The runs of this section start a COPY of publish.ps1
# in a scratch folder: the file is looked for next to the script, and next to the real script a real one
# may lie. Every target named here is made up.
Write-Output "X  the copy target: -Publish without one stops at once; -Target, the environment variable and the local file give it, in that order"
$tdir = Join-Path $Root "target_dir"
$null = New-Item -ItemType Directory -Force -Path $tdir
$tScript = Join-Path $tdir "publish.ps1"
Copy-Item -LiteralPath $PublishScript -Destination $tScript
$tFile = Join-Path $tdir "publish_target.local.txt"
$EnvTarget = "envhost.example.org:made/up/env"
$FileTarget = "filehost.example.org:made/up/file"
function Copy-Targets($R) { return (@($R.Marker | Where-Object { $_ -like "COPY *" } | ForEach-Object { ($_ -split ' -> ')[-1] }) -join ",") }
function Three([string]$T) { return ((@("index.html", "benchmark_combined_report.pdf", "knowledge.html") | ForEach-Object { $T + "/" + $_ }) -join ",") }

$b = New-Bench "target_none"
$r = Invoke-Publish $b @("-Publish") "" $tScript
Check "-Publish with no target (no -Target, no variable, no file): exit code 2 and one line that names the three ways to give one - before the selftest list is printed and before a selftest runs; nothing is built, no COPY line, 'Nothing was copied to the site.'" (($r.Code -eq 2) -and ($r.Out -match "PUBLISH STOPPED \(exit code 2\): -Publish needs a copy target and none is set: give -Target <host>:<folder>, or set the environment variable BENCH_PUBLISH_TARGET, or write the target into the first line of publish_target\.local\.txt next to this script\.") -and ($r.Out -notmatch "Selftest set:") -and ($r.Ran.Count -eq 0) -and (-not (Built $b)) -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied)) $r.Out
$b = New-Bench "target_none_whatif"
$r = Invoke-Publish $b @("-Publish", "-WhatIf") "" $tScript
Check "the same with -Publish -WhatIf: exit code 2, no copy plan is printed, no selftest runs" (($r.Code -eq 2) -and ($r.Out -match "-Publish needs a copy target and none is set") -and ($r.Out -notmatch "What if") -and ($r.Ran.Count -eq 0)) $r.Out
$b = New-Bench "target_none_nopublish"
$r = Invoke-Publish $b @() "" $tScript
Check "a run without -Publish needs no target: exit code 0, the three files are built, NOT PUBLISHED" (($r.Code -eq 0) -and (Built $b) -and ($r.Out -match "NOT PUBLISHED") -and ($r.Out -notmatch "needs a copy target") -and ($r.Marker.Count -eq 0)) $r.Out

$b = New-Bench "target_env"
$env:BENCH_PUBLISH_TARGET = $EnvTarget
try { $r = Invoke-Publish $b @("-Publish") "" $tScript } finally { Remove-Item Env:BENCH_PUBLISH_TARGET -ErrorAction SilentlyContinue }
Check "no -Target, and the environment variable BENCH_PUBLISH_TARGET is set: the variable is used - exit code 0, the three COPY lines name its target, and the run says where the target came from" (($r.Code -eq 0) -and ((Copy-Targets $r) -eq (Three $EnvTarget)) -and ($r.Out -match "copy target:\s+envhost\.example\.org:made/up/env\s+\(from the environment variable BENCH_PUBLISH_TARGET\)")) (($r.Marker -join "`n") + "`n" + $r.Out)

Write-Text $tFile ($FileTarget + "`nonly the first line is read`n")
$b = New-Bench "target_file"
$r = Invoke-Publish $b @("-Publish") "" $tScript
Check "no -Target, no variable, and a file publish_target.local.txt next to the script: its first line is used - exit code 0, the three COPY lines name its target, and the run says where the target came from" (($r.Code -eq 0) -and ((Copy-Targets $r) -eq (Three $FileTarget)) -and ($r.Out -match "copy target:\s+filehost\.example\.org:made/up/file\s+\(from the first line of publish_target\.local\.txt\)")) (($r.Marker -join "`n") + "`n" + $r.Out)
$b = New-Bench "target_env_over_file"
$env:BENCH_PUBLISH_TARGET = $EnvTarget
try { $r = Invoke-Publish $b @("-Publish", "-WhatIf") "" $tScript } finally { Remove-Item Env:BENCH_PUBLISH_TARGET -ErrorAction SilentlyContinue }
$planned = @([regex]::Matches($r.Out, '(?m)^What if: would copy (\S+) -> (\S+)\s*$') | ForEach-Object { $_.Groups[2].Value })
Check "the variable and the file are both there: the variable wins (read from the copy plan of a dry run)" (($r.Code -eq 0) -and (($planned -join ",") -eq (Three $EnvTarget))) $r.Out
$b = New-Bench "target_option_over_both"
$env:BENCH_PUBLISH_TARGET = $EnvTarget
try { $r = Invoke-Publish $b @("-Publish", "-WhatIf") $StubTarget $tScript } finally { Remove-Item Env:BENCH_PUBLISH_TARGET -ErrorAction SilentlyContinue }
$planned = @([regex]::Matches($r.Out, '(?m)^What if: would copy (\S+) -> (\S+)\s*$') | ForEach-Object { $_.Groups[2].Value })
Check "-Target, the variable and the file are all there: -Target wins" (($r.Code -eq 0) -and (($planned -join ",") -eq (Three $StubTarget)) -and ($r.Out -match "\(from the option -Target\)")) $r.Out
Write-Text $tFile "   `nsecondline.example.org:made/up/second`n"
$b = New-Bench "target_file_blank"
$r = Invoke-Publish $b @("-Publish") "" $tScript
Check "a file whose first line is blank gives no target (the second line is not read): exit code 2, no selftest runs" (($r.Code -eq 2) -and ($r.Out -match "-Publish needs a copy target and none is set") -and ($r.Ran.Count -eq 0) -and ($r.Marker.Count -eq 0)) $r.Out
Remove-Item -LiteralPath $tFile -Force -ErrorAction SilentlyContinue
# the host of the target is the host step 9 asks over ssh for the origin (2026-12-12): a target without one stops
# -Publish at once, like a missing target
foreach ($case in @(@("made_up_folder_only", "a folder without a host"), @("D:made_up_site", "a path on a drive (D:folder - one letter before the colon is a drive, not a host)"))) {
  $b = New-Bench ("target_no_host_" + ($case[0] -replace '\W+', '_'))
  $r = Invoke-Publish $b @("-Publish") $case[0] $tScript
  Check ("-Publish with a target that names no host - {0}: exit code 2 before the selftest list is printed; no selftest runs, nothing is built, 'Nothing was copied to the site.'" -f $case[1]) (($r.Code -eq 2) -and ($r.Out -match "PUBLISH STOPPED \(exit code 2\): -Publish checks the copied files at the origin over ssh, on the host of the copy target, and the copy target \(the option -Target\) names no host: give it as <host>:<folder>\.") -and ($r.Out -notmatch "Selftest set:") -and ($r.Ran.Count -eq 0) -and (-not (Built $b)) -and ($r.Marker.Count -eq 0) -and $r.Out.Contains($NothingCopied)) $r.Out
}
# a host that begins with '-' would reach ssh as an option: no host either (given through the environment variable,
# since powershell.exe would read a value that begins with '-' after -Target as the name of a parameter)
$b = New-Bench "target_dash_host"
$env:BENCH_PUBLISH_TARGET = "-oProxyCommand=made_up:made/up/site"
try { $r = Invoke-Publish $b @("-Publish") "" $tScript } finally { Remove-Item Env:BENCH_PUBLISH_TARGET -ErrorAction SilentlyContinue }
Check "-Publish with a target whose host begins with '-' (ssh would read it as an option): exit code 2 before the selftest list is printed; nothing is built" (($r.Code -eq 2) -and ($r.Out -match "the copy target \(the environment variable BENCH_PUBLISH_TARGET\) names no host") -and ($r.Out -notmatch "Selftest set:") -and (-not (Built $b)) -and ($r.Marker.Count -eq 0)) $r.Out
$b = New-Bench "target_no_host_nopublish"
$r = Invoke-Publish $b @() "made_up_folder_only" $tScript
Check "... a run without -Publish needs no host: exit code 0, NOT PUBLISHED" (($r.Code -eq 0) -and ($r.Out -match "NOT PUBLISHED")) $r.Out
Check "none of these runs started the copy tool or ssh" ((Never-Copied) -and (Never-Ssh)) ""

# --------------------------------------------------------------------------------- the script text
Write-Output "E  where the real copy and the site check stand in publish.ps1"
$mTarget = [regex]::Match($src, '(?m)^\s*\[string\]\$Target = ([^,\r\n]*),?\s*$')
$hostPath = @([regex]::Matches($src, '["''][A-Za-z0-9_.-]{2,}(?:@[A-Za-z0-9_.-]+)?:[A-Za-z0-9_~.-]+(?:/[A-Za-z0-9_~.-]*)*["'']') | ForEach-Object { $_.Value })
Check "publish.ps1 holds no copy target of its own: the default of -Target is the empty string, and no quoted text of the script has the form host:folder" ($mTarget.Success -and ($mTarget.Groups[1].Value -eq '""') -and ($hostPath.Count -eq 0)) ("default of -Target: " + $mTarget.Groups[1].Value + "`n" + ($hostPath -join "`n"))
$iNoPublish = $src.IndexOf('-Publish was not given: NOT PUBLISHED')
$iDry = $src.LastIndexOf('DRY RUN FINISHED')
$iLoop = $src.IndexOf('Copy-ToSite $c[0] $c[1] $k')
Check "the copy tool is started in ONE place: inside Copy-ToSite, after the branch in which a test run records the step and returns" ((([regex]::Matches($src, [regex]::Escape('& $CopyTool'))).Count -eq 1) -and ($src -match '(?s)function Copy-ToSite\([^)]*\) \{\s*if \(\$TestRun\) \{.*?\breturn\s*\}\s*& \$CopyTool \$Source \$Destination')) ""
Check "Copy-ToSite is called in ONE place - the copy loop - and that loop lies after the exits of a run without -Publish and of a dry run" ((([regex]::Matches($src, 'Copy-ToSite \$')).Count -eq 1) -and ($iLoop -gt $iDry) -and ($iDry -gt $iNoPublish) -and ($iNoPublish -gt 0)) ("loop at {0}, dry-run exit at {1}, no-publish exit at {2}" -f $iLoop, $iDry, $iNoPublish)
# Step 9 (2026-12-12): ssh is started in ONE place - inside Request-Origin, after the branch in which a test run
# records the attempt and returns; the public address is asked in ONE place - inside Request-Public, likewise;
# the origin is asked after the copy loop, the public address after the origin; Invoke-WebRequest is gone.
$mOrigin = [regex]::Match($src, '(?s)function Request-Origin\([^)]*\) \{\s*if \(\$TestRun\) \{.*?\n  \}\r?\n(.*?)\n\}\r?\n')
$mPublic = [regex]::Match($src, '(?s)function Request-Public\([^)]*\) \{\s*if \(\$TestRun\) \{.*?\n  \}\r?\n(.*?)\n\}\r?\n')
$sshAll = ([regex]::Matches($src, [regex]::Escape('$SshTool'))).Count
$sshIn = 0; if ($mOrigin.Success) { $sshIn = ([regex]::Matches($mOrigin.Groups[1].Value, [regex]::Escape('Invoke-Step $SshTool'))).Count }
$webAll = ([regex]::Matches($src, 'Invoke-WebRequest|Invoke-RestMethod|WebRequest\]::Create|WebClient|HttpClient')).Count
$webIn = 0; if ($mPublic.Success) { $webIn = ([regex]::Matches($mPublic.Groups[1].Value, [regex]::Escape('[Net.WebRequest]::Create($Url)'))).Count }
$iAsk = $src.IndexOf('$why = Test-Origin')
$iGateAsk = $src.IndexOf('$why = Test-Gate')
Check "ssh is started in ONE place - inside Request-Origin, after the branch in which a test run records the attempt and returns; the public address is asked in ONE place - inside Request-Public, likewise; the origin is asked after the copy loop and the public address after it" ($mOrigin.Success -and $mPublic.Success -and ($sshIn -eq 1) -and ($sshAll -eq 2) -and ($webAll -eq 1) -and ($webIn -eq 1) -and ($iAsk -gt $iLoop) -and ($iGateAsk -gt $iAsk) -and ($iLoop -gt 0)) ("ssh in Request-Origin after the test-run branch: {0} (mentions of the ssh tool: {1}); web requests: {2}, in Request-Public after the test-run branch: {3}; origin check at {4}, gate check at {5}, copy loop at {6}" -f $sshIn, $sshAll, $webAll, $webIn, $iAsk, $iGateAsk, $iLoop)
Check "the public address is asked without following a redirect (a redirect followed would hide the login of the gate)" ($mPublic.Success -and $mPublic.Groups[1].Value.Contains('$req.AllowAutoRedirect = $false')) ""
# no credential of any kind is sent: to the public address only one header is added (Cache-Control), and the
# script names no header, cookie or token of Cloudflare Access and no stored credential
$hdr = @([regex]::Matches($src, 'Headers\.Add\(([^)]*)\)') | ForEach-Object { $_.Groups[1].Value })
$cred = @([regex]::Matches($src, '(?i)cf-access-client|cf-access-token|cf_authorization|cf_clearance|\bAuthorization\b|\.Credentials\b|UseDefaultCredentials|CookieContainer|PreAuthenticate|client.secret|service.token') | ForEach-Object { $_.Value })
Check "publish.ps1 sends no credential: the one header it adds is Cache-Control, and it names no header, cookie or token of Cloudflare Access, no Authorization and no stored credential" (($hdr.Count -eq 1) -and ($hdr[0] -eq '"Cache-Control", "no-cache"') -and ($cred.Count -eq 0)) (($hdr -join "`n") + "`n" + ($cred -join "`n"))
# every request goes through the retry loop, with the same number of attempts: the page at the origin, the two
# further files at the origin, the three files at the public address
Check "each request of step 9 is repeated up to five times: the page and the two files at the origin and the three files at the public address go through the same retry loop with the same number of attempts (old: the two files were asked for once)" (($src -match '(?m)^\$SiteAttempts = 5\r?$') -and (([regex]::Matches($src, [regex]::Escape('Invoke-SiteAsk {'))).Count -eq 3) -and (([regex]::Matches($src, 'Request-Origin \$')).Count -eq 2) -and (([regex]::Matches($src, 'Request-Public \$')).Count -eq 1) -and $src.Contains('$why = Invoke-SiteAsk { param($n) Test-OriginAnswer (Request-Origin $pageUrl $false $n) $pageUrl $true } $SiteAttempts $pause') -and $src.Contains('$why = Invoke-SiteAsk { param($n) Test-OriginAnswer (Request-Origin $u $true $n) $u $false } $SiteAttempts $pause') -and $src.Contains('$why = Invoke-SiteAsk { param($n) Test-PublicAnswer (Request-Public $u $n) $u } $SiteAttempts $pause') -and ($src -match '(?s)function Invoke-SiteAsk\([^)]*\) \{.*?for \(\$attempt = 1; \$attempt -le \$Attempts; \$attempt\+\+\) \{.*?\n\}\r?\n')) ("retry blocks: {0}" -f ([regex]::Matches($src, [regex]::Escape('Invoke-SiteAsk {'))).Count)
Check "a run is a test run whenever it does not work on the script's own directory with the script's own list" ($src.Contains('$TestRun = ($BenchDir -ne $Here.TrimEnd(''\'')) -or [bool]$SelftestList')) ""
Check "'Nothing was copied to the site.' is printed in ONE place, and only while the copy step has not been entered" ((([regex]::Matches($src, [regex]::Escape('Say "Nothing was copied to the site."'))).Count -eq 1) -and ($src -match '(?s)if \(\$null -eq \$st\) \{\s*Say "Nothing was copied to the site\."\s*\}') -and ($src.IndexOf('$script:CopyState = @{') -gt $iDry)) ""
$iGate = $src.IndexOf('Invoke-Step $Python $gateArgs "publish_gate"')
$iBuiltState = $src.IndexOf('$afterBuild = Get-FileState')
$iStep8 = $src.IndexOf('step 8: copy and site check')
$gateStep = ""; if (($iGate -gt 0) -and ($iStep8 -gt $iGate)) { $gateStep = $src.Substring($src.IndexOf('step 7: the gate'), $iStep8 - $src.IndexOf('step 7: the gate')) }
$gateStops = @([regex]::Matches($gateStep, 'Stop-Run (\d+) ') | ForEach-Object { $_.Groups[1].Value })
Check "the gate is started in ONE place: after the build and the second check of the tracked files, in front of the exit of a run without -Publish, of a dry run, and of the copy loop - so no run reaches a copy, or a copy plan, without it" ((([regex]::Matches($src, [regex]::Escape('"publish_gate"'))).Count -eq 1) -and ($iGate -gt $iBuiltState) -and ($iBuiltState -gt 0) -and ($iNoPublish -gt $iGate) -and ($src.IndexOf('What if: with -Publish, would copy') -gt $iGate) -and ($iLoop -gt $iGate)) ("gate at {0}, state check after the build at {1}, no-publish exit at {2}, copy loop at {3}" -f $iGate, $iBuiltState, $iNoPublish, $iLoop)
Check ("every way out of the gate step but 'exit code 0 and the PASSED line' is a stop with exit code 16: a missing gate, a list without exactly one knowledge page, the time limit, a refusal, a gate that failed, any other exit code, exit code 0 without the PASSED line ({0} stops)" -f $gateStops.Count) (($gateStops.Count -eq 7) -and (@($gateStops | Where-Object { $_ -ne "16" }).Count -eq 0) -and $gateStep.Contains('if ($r.Code -ne 0) {') -and $gateStep.Contains('if ($r.TimedOut) {') -and ($gateStep -notmatch '(?m)^\s*exit\s+\d') -and $gateStep.Contains('$gateArgs += ('' --public-knowledge "{0}"'' -f $knowledgeFile)')) $gateStep
$iHash = $src.IndexOf('$script:Gated[$c[0]] = (Get-FileHash -LiteralPath $c[0] -Algorithm SHA256).Hash')
$iPre = $src.IndexOf('$changedSince = @($plan | Where-Object { -not (Test-Gated $_[0]) }')
$iState = $src.IndexOf('$script:CopyState = @{')
$iEach = $src.IndexOf('if (-not (Test-Gated $c[0])) {')
Check "the gate is started with --require-private-list and with a time limit; the run goes on only when its output holds the PASSED line for all the files; the SHA-256 of each file is taken before the gate is started and compared again before the copy step is entered and in the copy loop, in front of each copy" ($src.Contains('$gateArgs = (''-B "{0}" --require-private-list'' -f $gate)') -and $src.Contains('Invoke-Step $Python $gateArgs "publish_gate" $GateTimeoutMin') -and $src.Contains('$passLine = ("publish gate: PASSED - no private item in {0} file(s)." -f $plan.Count)') -and $src.Contains('if (@($gateOut | Where-Object { $_.Trim() -ceq $passLine }).Count -ne 1) {') -and ($iHash -gt 0) -and ($iGate -gt $iHash) -and ($iPre -gt $iGate) -and ($iState -gt $iPre) -and ($iEach -gt $iState) -and ($iLoop -gt $iEach)) ("hashes at {0}, gate at {1}, check before the copy step at {2}, copy state at {3}, check in the loop at {4}, copy at {5}" -f $iHash, $iGate, $iPre, $iState, $iEach, $iLoop)
# ------------------------------------------------------------------- step 9 as a real run asks: the code of Request-*
# Sections D, G, R and S give the answers of a test run. Here the code of a REAL run is taken from publish.ps1 and run
# against stand-ins on this computer: an ssh stub that prints what curl.exe on the GPU machine would print (or ends
# with its exit code), and a small server on 127.0.0.1 that answers as the public address can (the redirect to the
# login, 200, 502, a redirect elsewhere). Nothing leaves this computer; the GPU machine is not asked.
Write-Output "S2 step 9 as a real run asks: the code that starts ssh and the code that asks the public address, against stand-ins"
& {
  $defs = @(foreach ($fn in @("Invoke-Step", "Request-Origin", "Test-OriginAnswer", "Request-Public", "Test-PublicAnswer")) {
    $m = [regex]::Match($src, ('(?ms)^function {0}\b.*?^\}}\r?$' -f [regex]::Escape($fn)))
    if ($m.Success) { $m.Value }
  })
  Check "the five functions of a real request are found in publish.ps1" ($defs.Count -eq 5) ("found: " + $defs.Count)
  if ($defs.Count -ne 5) { return }
  . ([scriptblock]::Create($defs -join "`n"))
  $TestRun = $false
  $OriginHost = "stubhost.example.org"
  $stamp = "protocol=vT.0; cells=stub"
  $SiteUrl = "https://locallm.fregene.ai/"
  $BenchDir = Join-Path $Root "s2_bench"
  $LogDir = Join-Path $Root "s2_logs"
  $null = New-Item -ItemType Directory -Force -Path $BenchDir, $LogDir
  $s2 = Join-Path $Root "s2"
  $null = New-Item -ItemType Directory -Force -Path $s2
  $trace = Join-Path $s2 "ssh_args.txt"
  function New-SshStub([string]$Name, [string]$Answer, [int]$Code, [string]$ErrLine) {
    $answerFile = Join-Path $s2 ($Name + ".answer.txt")
    [IO.File]::WriteAllText($answerFile, $Answer, (New-Object Text.UTF8Encoding($false)))
    $cmd = "@echo off`r`necho %*>> `"$trace`"`r`n"
    if ($Answer) { $cmd += "type `"$answerFile`"`r`n" }
    if ($ErrLine) { $cmd += "echo $ErrLine 1>&2`r`n" }
    $cmd += ("exit /b {0}`r`n" -f $Code)
    $stub = Join-Path $s2 ($Name + ".cmd")
    [IO.File]::WriteAllText($stub, $cmd)
    return $stub
  }
  $page = "HTTP/1.1 200 OK`r`nContent-Type: text/html; charset=utf-8`r`n`r`n<!DOCTYPE html><html><head><meta name=`"bench-build`" content=`"protocol=vT.0; cells=stub`"></head><body>page</body></html>"
  $SshTool = New-SshStub "page_ok" $page 0 ""
  $a = Request-Origin "http://127.0.0.1:8787/" $false 1
  $args1 = @(Get-Content -LiteralPath $trace -ErrorAction SilentlyContinue)
  Check "the origin is asked over ssh with no input, no prompt and a bounded wait, on the host of the target, with curl.exe there and a time limit: '-n -o BatchMode=yes -o ConnectTimeout=20 <host> curl.exe -s -i -m 60 <url>'" (($args1.Count -eq 1) -and ($args1[0].Trim() -eq "-n -o BatchMode=yes -o ConnectTimeout=20 stubhost.example.org curl.exe -s -i -m 60 http://127.0.0.1:8787/")) ($args1 -join "`n")
  Check "the origin serves the page with the stamp of this build: status 200, the body read after the headers, and the answer is the one wanted" (($a.Status -eq 200) -and (-not $a.Error) -and $a.Body.StartsWith("<!DOCTYPE html>") -and ((Test-OriginAnswer $a "http://127.0.0.1:8787/" $true) -eq "")) ("status {0}; error '{1}'; body '{2}'" -f $a.Status, $a.Error, $a.Body)
  $stamp = "protocol=vT.0; cells=another"
  Check "... and with the stamp of another build the same page is not the one wanted" ((Test-OriginAnswer $a "http://127.0.0.1:8787/" $true) -match "does not carry the build stamp of the file that was copied") ""
  $stamp = "protocol=vT.0; cells=stub"
  Remove-Item -LiteralPath $trace -Force -ErrorAction SilentlyContinue
  $SshTool = New-SshStub "head_404" "HTTP/1.1 404 Not Found`r`nContent-Length: 0`r`n`r`n" 0 ""
  $a = Request-Origin "http://127.0.0.1:8787/knowledge.html" $true 1
  $args1 = @(Get-Content -LiteralPath $trace -ErrorAction SilentlyContinue)
  Check "a further file is asked for with HEAD ('curl.exe -s -I -m 30'); 404 there is not the answer wanted" (($args1.Count -eq 1) -and ($args1[0].Trim() -eq "-n -o BatchMode=yes -o ConnectTimeout=20 stubhost.example.org curl.exe -s -I -m 30 http://127.0.0.1:8787/knowledge.html") -and ($a.Status -eq 404) -and ((Test-OriginAnswer $a "http://127.0.0.1:8787/knowledge.html" $false) -eq "http://127.0.0.1:8787/knowledge.html (the origin, asked over ssh on stubhost.example.org) answers with status 404")) ($args1 -join "`n")
  $SshTool = New-SshStub "head_ok" "HTTP/1.1 200 OK`r`nContent-Length: 10`r`n`r`n" 0 ""
  $a = Request-Origin "http://127.0.0.1:8787/knowledge.html" $true 1
  Check "... and 200 is" (($a.Status -eq 200) -and ((Test-OriginAnswer $a "http://127.0.0.1:8787/knowledge.html" $false) -eq "")) ""
  $SshTool = New-SshStub "curl_fails" "" 7 "curl: (7) Failed to connect to 127.0.0.1 port 8787"
  $a = Request-Origin "http://127.0.0.1:8787/" $false 1
  Check "ssh ends with exit code 7 (curl.exe found no server at the origin): no answer, and the reason holds the exit code and the last line ssh wrote" (($a.Status -eq 0) -and ($a.Error -eq "ssh ended with exit code 7 (of curl.exe on the GPU machine, or of ssh): curl: (7) Failed to connect to 127.0.0.1 port 8787") -and ((Test-OriginAnswer $a "http://127.0.0.1:8787/" $true) -like "* does not answer: ssh ended with exit code 7 *")) $a.Error
  # 2026-12-12, the first real publish run with step 9: ssh to the GPU machine goes through a ProxyCommand, and that
  # child (cloudflared) inherits ssh's standard output and may still hold the file open when ssh has ended. The stand-in
  # starts a child that inherits its output and lives 8 s more; publish.ps1 used to stop there with "being used by
  # another process".
  $holder = New-SshStub "page_held" $page 0 ""
  $held = [IO.File]::ReadAllText($holder)
  [IO.File]::WriteAllText($holder, $held.Replace("@echo off`r`n", "@echo off`r`nstart /b `"`" python -B -I -c `"import time; time.sleep(8)`"`r`n"))
  $SshTool = $holder
  $t0 = Get-Date
  $a = $null; $thrown = ""
  try { $a = Request-Origin "http://127.0.0.1:8787/" $false 1 } catch { $thrown = $_.Exception.Message }
  Check "a child of ssh that still holds ssh's output open (a ProxyCommand such as cloudflared) does not stop step 9: the answer is read while it is held" ((-not $thrown) -and $a -and ($a.Status -eq 200) -and (-not $a.Error) -and ((Test-OriginAnswer $a "http://127.0.0.1:8787/" $true) -eq "") -and (((Get-Date) - $t0).TotalSeconds -lt 7)) ("thrown '{0}'; status {1}; error '{2}'" -f $thrown, $(if ($a) { $a.Status }), $(if ($a) { $a.Error }))
  Start-Sleep -Seconds 8
  $SshTool = New-SshStub "no_status" "something that is not an answer of a web server" 0 ""
  $a = Request-Origin "http://127.0.0.1:8787/" $false 1
  Check "ssh ends with 0 but prints no HTTP status line: no answer (never taken as a page)" (($a.Status -eq 0) -and ($a.Error -eq "the answer has no HTTP status line")) $a.Error
  $SshTool = Join-Path $s2 "no_such_ssh_tool.exe"
  $a = Request-Origin "http://127.0.0.1:8787/" $false 1
  Check "an ssh tool that cannot be started: no answer, and the reason says so" (($a.Status -eq 0) -and ($a.Error -like "ssh could not be started: could not start *")) $a.Error

  # the public address: a server on 127.0.0.1 that answers each path as the public address may answer
  $srvPy = Join-Path $s2 "answer_server.py"
  $portFile = Join-Path $s2 "port.txt"
  $hdrLog = Join-Path $s2 "headers.txt"
  [IO.File]::WriteAllText($srvPy, @'
import sys, http.server
ANSWERS = {
    "/gate": (302, "https://plantedteam.cloudflareaccess.com/cdn-cgi/access/login/locallm.fregene.ai?kid=0&redirect_url=%2F"),
    "/open": (200, None),
    "/bad": (502, None),
    "/elsewhere": (302, "https://locallm.fregene.ai/elsewhere"),
}
class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        with open(sys.argv[2], "a", encoding="utf-8") as f:
            f.write(self.path + "\t" + "|".join(sorted(k.lower() for k in self.headers.keys())) + "\n")
        status, location = ANSWERS.get(self.path, (404, None))
        body = b"stand-in"
        self.send_response(status)
        if location:
            self.send_header("Location", location)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *args):
        pass
server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
with open(sys.argv[1], "w") as f:
    f.write(str(server.server_address[1]))
server.serve_forever()
'@)
  $srv = Start-Process -FilePath "python" -ArgumentList @("-B", "-I", ('"{0}"' -f $srvPy), ('"{0}"' -f $portFile), ('"{0}"' -f $hdrLog)) -WindowStyle Hidden -PassThru
  $port = ""
  try {
    for ($i = 0; ($i -lt 100) -and (-not $port); $i++) {
      if (Test-Path -LiteralPath $portFile) { $port = ([IO.File]::ReadAllText($portFile)).Trim() }
      if (-not $port) { Start-Sleep -Milliseconds 100 }
    }
    Check "the stand-in of the public address answers on 127.0.0.1" ([bool]$port) ""
    if ($port) {
      $base = "http://127.0.0.1:{0}" -f $port
      $a = Request-Public ($base + "/gate") 1
      Check "302 to the login of Cloudflare Access: the redirect is not followed, the status and the address to go to are read, and it is the answer wanted" (($a.Status -eq 302) -and ($a.Location -like "https://plantedteam.cloudflareaccess.com/cdn-cgi/access/login/*") -and ((Test-PublicAnswer $a ($base + "/gate")) -eq "")) ("status {0}; location {1}; error {2}" -f $a.Status, $a.Location, $a.Error)
      $a = Request-Public ($base + "/open") 1
      Check "200: the gate is missing - the reason says so" (($a.Status -eq 200) -and ((Test-PublicAnswer $a ($base + "/open")) -like "* answers with status 200 and no login: THE ACCESS GATE IS NOT IN PLACE, the site is open to anyone *")) ("status {0}; error {1}" -f $a.Status, $a.Error)
      $a = Request-Public ($base + "/bad") 1
      Check "502 (an answer with an error status comes as an exception): the status is read from the answer inside it" (($a.Status -eq 502) -and (-not $a.Error) -and ((Test-PublicAnswer $a ($base + "/bad")) -eq ($base + "/bad answers with status 502, not with the redirect to the login of Cloudflare Access"))) ("status {0}; error {1}" -f $a.Status, $a.Error)
      $a = Request-Public ($base + "/elsewhere") 1
      Check "302 to another address: not the answer wanted" (($a.Status -eq 302) -and ((Test-PublicAnswer $a ($base + "/elsewhere")) -like "* answers 302, and not to the login of Cloudflare Access *")) ("status {0}; location {1}" -f $a.Status, $a.Location)
      $sent = @(Get-Content -LiteralPath $hdrLog -Encoding UTF8 -ErrorAction SilentlyContinue)
      $extra = @($sent | ForEach-Object { ($_ -split "`t")[1] -split '\|' } | Where-Object { $_ -and ($_ -notin @("host", "cache-control", "connection")) } | Sort-Object -Unique)
      Check "no credential and no cookie is sent: the requests carry no header but Host, Cache-Control and Connection" (($sent.Count -eq 4) -and ($extra.Count -eq 0)) (($sent -join "`n") + "`nother headers: " + ($extra -join ", "))
    }
  } finally {
    if ($srv -and (-not $srv.HasExited)) { Stop-Process -Id $srv.Id -Force -ErrorAction SilentlyContinue }
  }
  if ($port) {
    $null = $srv.WaitForExit(10000)
    $a = Request-Public ("http://127.0.0.1:{0}/gate" -f $port) 1
    Check "an address that does not answer (the stand-in is stopped): no answer, and the reason says so" (($a.Status -eq 0) -and $a.Error -and ((Test-PublicAnswer $a "u") -like "u does not answer: *")) ("status {0}; error {1}" -f $a.Status, $a.Error)
  }
}
Check "the copy tool stub and the ssh stub were never started by any run of this selftest" ((Never-Copied) -and (Never-Ssh)) ""
$bad = @(([regex]::Matches($src, '[^\x00-\x7F]')) | Select-Object -First 3 | ForEach-Object { [int][char]$_.Value })
Check "publish.ps1 is ASCII only (Windows PowerShell 5.1 reads a script without a byte order mark as ANSI)" ($bad.Count -eq 0) ($bad -join ",")

if (-not $KeepWork) { Remove-Item -LiteralPath $Root -Recurse -Force -ErrorAction SilentlyContinue } else { Write-Output ("kept: " + $Root) }
Write-Output ""
if ($script:Skipped.Count) {
  Write-Output ("SKIPPED ({0}) - they need file(s) that this copy does not hold ({1}):" -f $script:Skipped.Count, ($Absent -join ", "))
  foreach ($f in $script:Skipped) { Write-Output ("  - " + $f) }
}
if ($script:Failed.Count) {
  Write-Output ("SELFTEST FAILED ({0} of {1}):" -f $script:Failed.Count, $script:Count)
  foreach ($f in $script:Failed) { Write-Output ("  - " + $f) }
  exit 1
}
if ($script:Skipped.Count) { Write-Output ("selftest_publish OK ({0} checks; skipped: {1})" -f $script:Count, ($script:Skipped -join "; ")) }
else { Write-Output ("selftest_publish OK ({0} checks)" -f $script:Count) }
exit 0
