# Regression tests for the auxiliary runners and the GPU lock:
#   bench_wtf.ps1, bench_lcpp_wtf.ps1, runbench_retrunc.ps1, retrunc_coding.ps1, retrunc_lcpp.ps1,
#   retrunc_lcpp_coding.ps1, retrunc_minicpm.ps1 (parse only), driver_drain.ps1, bench_lock.ps1
# and, since 2026-12-11, what the external audit of the public repository found in the shared library
# (repro_meta.ps1) and in the base runners: the scenarios "audit 2026-12-11 ..." (one per group of
# claims, the claim ids in their names). This file is in the repository; selftest_runners.ps1 is not.
#
# Usage:  powershell -NoProfile -ExecutionPolicy Bypass -File selftest_aux_runners.ps1
#         ... -RunnerDir <dir>   test the copies in another folder (the files as they were before
#                                2026-12-05 must FAIL this)
#         ... -WorkDir <dir>     where the sandbox is built: always in a subfolder of its own,
#                                <dir>\bench_auxtest_sandbox, marked by a file this script writes. Nothing
#                                else in <dir> is changed or deleted. Default: a new folder under the temp
#                                dir, removed at the end unless -KeepWork; with -WorkDir the sandbox stays.
#                                If <dir>\bench_auxtest_sandbox exists and is not such a sandbox, the
#                                script stops with exit code 2 and touches nothing.
#         ... -Only <regex>      run only the scenarios whose name matches
#         ... -HarnessOnly       when dot-sourced: build the sandbox and the mocks, run no scenario
#         ... -ExportRows <dir>  keep the rows the "rows the engine cut short ..." scenario makes each runner
#                                write, one file per runner, so that they can be fed to scoring.py
#
# No GPU, no server, no real benchmark process is touched. Same approach as selftest_runners.ps1: the
# runners are executed for real, in-process, inside a sandbox - $HOME points at a scratch folder holding
# a small bench\ directory, and every command a runner uses to reach the outside world (Get-Process /
# Stop-Process / Start-Process / Start-Sleep / Invoke-RestMethod / nvidia-smi) is shadowed by a global
# function. Before every runner start the shadows are verified, because an unshadowed Stop-Process
# would kill a real Ollama on the machine the test runs on.
# The lock scenarios also start bench_lock.ps1 in child PowerShell processes, to check the real exit
# codes. Those children get USERPROFILE / HOMEDRIVE / HOMEPATH pointing into the sandbox, and that is
# verified first: the real bench\.bench.lock of the machine is never read or written. One helper
# process is started (it sleeps, and is stopped at the end) to stand for a live lock owner; the dead
# owner is a process id that no process can have.
# Exit code: 0 = all checks passed, 1 = a check failed, 2 = refused to start (see -WorkDir).
param([string]$RunnerDir = $PSScriptRoot, [string]$WorkDir = "", [string]$Only = "", [switch]$HarnessOnly, [switch]$KeepWork, [string]$ExportRows = "")
$ErrorActionPreference = "Continue"
$SelfPath  = $PSCommandPath   # read at script level; the sandbox scenario starts this file again
if ($ExportRows) { $ExportRows = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($ExportRows) }
$RunnerDir = (Resolve-Path -LiteralPath $RunnerDir).Path
$Owned = @("bench_wtf.ps1", "bench_lcpp_wtf.ps1", "runbench_retrunc.ps1", "retrunc_coding.ps1", "retrunc_lcpp.ps1",
           "retrunc_lcpp_coding.ps1", "retrunc_minicpm.ps1", "driver_drain.ps1", "bench_lock.ps1")

$script:pass = 0; $script:fail = 0; $script:failed = @(); $script:scn = ""
function Check([string]$name, $cond, [string]$detail = "") {
  if ($cond) { $script:pass++ }
  else { $script:fail++; $script:failed += ("[{0}] {1}{2}" -f $script:scn, $name, $(if ($detail) { " :: " + $detail } else { "" })); Write-Output ("  FAIL [{0}] {1}{2}" -f $script:scn, $name, $(if ($detail) { " :: " + $detail } else { "" })) }
}
function Scenario([string]$name, [scriptblock]$body) {
  if ($Only -and ($name -notmatch $Only)) { return }
  $script:scn = $name
  $before = $script:fail
  try { & $body } catch { Check "scenario ran without an exception" $false ([string]$_.Exception.Message) }
  Write-Output ("{0} {1}" -f $(if ($script:fail -eq $before) { "ok  " } else { "FAIL" }), $name)
}

# ------------------------------------------------------------------------------------------- sandbox
# Everything this script creates, changes or deletes lives in ONE folder of its own:
#   $sandbox = <WorkDir>\bench_auxtest_sandbox
# recognised by a marker file that the script writes at the moment it creates the folder.
#   the folder does not exist          -> it is created and marked
#   it exists and carries the marker   -> a sandbox left by an earlier run: emptied and used again
#   it exists without the marker       -> the script stops (exit 2) before it touches anything
# Nothing outside $sandbox is deleted, ever. The first version of this script (2026-12-05) built the
# sandbox directly in <WorkDir> and removed <WorkDir>\home and <WorkDir>\gguf on sight, whoever had made
# them. On the GPU box the real GGUF store is %USERPROFILE%\bench\gguf - the folder this file is deployed
# into - so "-WorkDir ." there would have wiped weights whose only copy it is. The scenario
# "selftest: ..." below runs this file against such a folder and checks that it survives.
$SANDBOX_NAME   = "bench_auxtest_sandbox"
$SANDBOX_MARKER = ".selftest_aux_runners.sandbox"
$SANDBOX_MAGIC  = "sandbox of selftest_aux_runners.ps1 - created by that script, holds test fixtures only"
function Test-SandboxMarker([string]$dir) {
  $m = Join-Path $dir $SANDBOX_MARKER
  if (-not [IO.File]::Exists($m)) { return $false }
  try { return (@([IO.File]::ReadAllLines($m))[0] -eq $SANDBOX_MAGIC) } catch { return $false }
}
# First junction / symlink under $dir, or $null. Does not descend into one. A tree that holds one is
# never handed to "Remove-Item -Recurse": what that does with a link depends on the PowerShell version
# (measured on 5.1.26100: it removed the link and left the target alone - not something to rely on for
# a folder of weights), and this script creates none, so finding one means the folder is not only ours.
function Find-ReparsePoint([string]$dir) {
  foreach ($e in [IO.Directory]::GetFileSystemEntries($dir)) {
    $a = [IO.File]::GetAttributes($e)
    if ($a -band [IO.FileAttributes]::ReparsePoint) { return $e }
    if ($a -band [IO.FileAttributes]::Directory) { $r = Find-ReparsePoint $e; if ($r) { return $r } }
  }
  return $null
}
# The ONLY recursive delete in this file. Removes what is inside a marked sandbox (and, with
# -AndFolder, the sandbox itself); answers with the reason if it will not, and then deletes nothing.
function Remove-SandboxContent([string]$dir, [switch]$AndFolder) {
  if ((Split-Path $dir -Leaf) -ne $SANDBOX_NAME) { return "not a sandbox folder name: $dir" }
  if (-not (Test-SandboxMarker $dir)) { return "no marker file $SANDBOX_MARKER in $dir" }
  $rp = Find-ReparsePoint $dir
  if ($rp) { return "it holds a junction or symbolic link, which this script never creates: $rp" }
  foreach ($e in [IO.Directory]::GetFileSystemEntries($dir)) {
    if ((Split-Path $e -Leaf) -eq $SANDBOX_MARKER) { continue }   # the marker goes last, with the folder
    Remove-Item -LiteralPath $e -Recurse -Force
  }
  if ($AndFolder) { Remove-Item -LiteralPath (Join-Path $dir $SANDBOX_MARKER) -Force; [IO.Directory]::Delete($dir, $false) }
  return ""
}
function Stop-Refused([string]$why) {
  Write-Output ("SELFTEST REFUSED: " + $why)
  Write-Output "Nothing was created, changed or deleted. Name another -WorkDir, or remove that folder yourself."
  exit 2
}

$script:madeWork = $false   # true only for a temp folder that did not exist before this run
if (-not $WorkDir) {
  do { $WorkDir = Join-Path ([IO.Path]::GetTempPath()) ("bench_auxtest_" + [guid]::NewGuid().ToString("N").Substring(0, 8)) } while (Test-Path -LiteralPath $WorkDir)
  $script:madeWork = $true
}
# full path, whether or not the folder exists yet: the .NET calls below do not know PowerShell's location
$WorkDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($WorkDir)
if (Test-Path -LiteralPath $WorkDir -PathType Leaf) { Stop-Refused "-WorkDir is a file: $WorkDir" }
$sandboxWanted = Join-Path $WorkDir $SANDBOX_NAME
if (Test-Path -LiteralPath $sandboxWanted) {
  # decided before anything is created or changed, in this process or on disk
  if (-not (Test-Path -LiteralPath $sandboxWanted -PathType Container)) { Stop-Refused "$sandboxWanted exists and is not a folder" }
  if (-not (Test-SandboxMarker $sandboxWanted)) { Stop-Refused "$sandboxWanted exists and was not made by this script (no marker file $SANDBOX_MARKER)" }
  $rp = Find-ReparsePoint $sandboxWanted
  if ($rp) { Stop-Refused "$sandboxWanted holds a junction or symbolic link, which this script never creates: $rp" }
}
if (-not (Test-Path -LiteralPath $WorkDir)) { $null = New-Item -ItemType Directory -Path $WorkDir }
$WorkDir = (Resolve-Path -LiteralPath $WorkDir).Path
$sandbox = Join-Path $WorkDir $SANDBOX_NAME
if (Test-Path -LiteralPath $sandbox) {
  $why = Remove-SandboxContent $sandbox
  if ($why) { Stop-Refused $why }
} else {
  $null = New-Item -ItemType Directory -Path $sandbox
  [IO.File]::WriteAllText((Join-Path $sandbox $SANDBOX_MARKER), ($SANDBOX_MAGIC + "`r`ncreated " + (Get-Date -Format s) + "`r`n"))
}
$homeDir = Join-Path $sandbox "home"
$bench   = Join-Path $homeDir "bench"
$ggufDir = Join-Path $sandbox "gguf"
# A child PowerShell derives its profile folders from USERPROFILE, which points into the sandbox (below).
# Windows PowerShell keeps its module analysis cache under <profile>\AppData\Local; when that folder does
# not exist the path it builds is a relative one, and a child that lives longer than about ten seconds
# writes Microsoft\Windows\PowerShell\ModuleAnalysisCache into its WORKING DIRECTORY - the folder this
# script was started from (seen 2026-12-06: such a folder appeared wherever a selftest had been run).
# With the folder in place the cache lands in the sandbox and goes with it.
$null = New-Item -ItemType Directory -Force -Path $bench, $ggufDir, (Join-Path $sandbox "localappdata"), (Join-Path $homeDir "AppData\Local")
# what lay in the folder this script was started from, before any child process existed (checked at the end)
$script:startDir = (Get-Location).ProviderPath
$script:strayCache = Join-Path $script:startDir "Microsoft\Windows\PowerShell\ModuleAnalysisCache"
$script:strayStamp = $(if ([IO.File]::Exists($script:strayCache)) { [IO.File]::GetLastWriteTimeUtc($script:strayCache).Ticks } else { [long]0 })

# what is changed in this process, to be put back at the end
$script:saved = @{ HOME = $HOME; env = @{} }
foreach ($n in @("USERPROFILE", "HOMEDRIVE", "HOMEPATH", "LOCALAPPDATA", "CUDA_VISIBLE_DEVICES", "CUDA_DEVICE_ORDER", "OLLAMA_HOST",
                 "OLLAMA_MAX_LOADED_MODELS", "OLLAMA_FLASH_ATTENTION", "OLLAMA_KV_CACHE_TYPE", "OLLAMA_KEEP_ALIVE")) {
  $script:saved.env[$n] = [Environment]::GetEnvironmentVariable($n, "Process")
}
Set-Variable -Name HOME -Value $homeDir -Force            # the runners and the lock build every path from $HOME\bench
$env:LOCALAPPDATA = Join-Path $sandbox "localappdata"     # ... and the Ollama exe path from this: nothing real there
$env:USERPROFILE  = $homeDir                              # a child PowerShell derives its $HOME from these three
$env:HOMEDRIVE    = [IO.Path]::GetPathRoot($homeDir).TrimEnd('\')
$env:HOMEPATH     = $homeDir.Substring($env:HOMEDRIVE.Length)

function Write-Json([string]$path, $obj) { [IO.File]::WriteAllText($path, ($obj | ConvertTo-Json -Depth 8), (New-Object Text.UTF8Encoding($false))) }
$WTF_IDS = @("wtf_a_mincut", "wtf_b_window", "wtf_c_descents", "wtf_d_adjswap", "wtf_e_evenrows")
$COD_IDS = @("t01_a", "t02_b", "t03_c")
$REA_IDS = @("t01", "t02", "t03", "t04", "t05", "t07")
function New-Tests($ids) { return @{ tests = @($ids | ForEach-Object { @{ id = $_; prompt = "PROMPT " + $_ } }) } }
Write-Json (Join-Path $bench "tests_wtf.json")     (New-Tests $WTF_IDS)
Write-Json (Join-Path $bench "tests_all.json")     (New-Tests $COD_IDS)
Write-Json (Join-Path $bench "tests_longctx.json") (New-Tests @("t_longctx_early"))
Write-Json (Join-Path $bench "tests_reason3.json") (New-Tests $REA_IDS)
Write-Json (Join-Path $bench "tests_text.json")    (New-Tests @("t01", "t02", "t03", "t04"))
# an instance set shaped like bench\v2\coding\tests.json: every test carries its own context and budget
$null = New-Item -ItemType Directory -Force -Path (Join-Path $bench "v2\coding")
Write-Json (Join-Path $bench "v2\coding\tests.json") @{ suite = "coding"; protocol = "v2"; seed = 20261205; tests = @(($COD_IDS + @("t_longctx_early")) | ForEach-Object { @{ id = $_; prompt = "PROMPT " + $_; budget_tokens = 32000; num_ctx = 36864 } }) }
foreach ($f in @("repro_meta.ps1", "bench_lock.ps1", "runbench_retrunc.ps1")) {
  if (Test-Path -LiteralPath (Join-Path $RunnerDir $f)) { Copy-Item -LiteralPath (Join-Path $RunnerDir $f) -Destination $bench }
}
$fakeSrv = Join-Path $sandbox "llama-b99999\llama-server.exe"
$null = New-Item -ItemType Directory -Force -Path (Split-Path $fakeSrv -Parent)
[IO.File]::WriteAllText($fakeSrv, "not an executable - the selftest never starts it")
[IO.File]::WriteAllText((Join-Path $bench "llamacpp_path.txt"), $fakeSrv)
$GGUF = Join-Path $ggufDir "Model-Q4_K_M.gguf"
# A GGUF header and nothing else: version 3, no tensors, one metadata key (general.architecture). The
# runners read what the file declares about sampling (general.sampling.*; this one declares nothing),
# and a v2 run of the unpinned arm does not start on a file whose header cannot be read.
$gg = New-Object IO.MemoryStream; $gw = New-Object IO.BinaryWriter($gg)
$gw.Write([byte[]](0x47, 0x47, 0x55, 0x46)); $gw.Write([uint32]3); $gw.Write([uint64]0); $gw.Write([uint64]1)
foreach ($t in @("general.architecture", $null, "testarch")) { if ($null -eq $t) { $gw.Write([uint32]8) } else { $tb = [Text.Encoding]::UTF8.GetBytes($t); $gw.Write([uint64]$tb.Length); $gw.Write([byte[]]$tb) } }
$gw.Flush(); [IO.File]::WriteAllBytes($GGUF, $gg.ToArray())
# Stand-ins for the base runners that driver_drain.ps1 calls: they only write the rows a real run would.
$stub = @'
param([string]$Model)
$b = Join-Path $HOME "bench"
foreach ($id in @(__IDS__)) {
  $ec = $(if ($id -eq "__CAPPED__") { 20000 } else { 500 })
  ([ordered]@{ tier="__TIER__"; model=$Model; test_id=$id; ok_http=$true; tok_s=50; eval_count=$ec; total_s=3; response="Final answer: 1"; meta=@{ num_predict=20000 } } | ConvertTo-Json -Compress -Depth 6) | Add-Content (Join-Path $b "__FILE__") -Encoding utf8
}
'@
function Write-Stub([string]$name, $ids, [string]$tier, [string]$file, [string]$capped) {
  $t = $stub.Replace("__IDS__", (($ids | ForEach-Object { '"' + $_ + '"' }) -join ",")).Replace("__TIER__", $tier).Replace("__FILE__", $file).Replace("__CAPPED__", $capped)
  [IO.File]::WriteAllText((Join-Path $bench $name), $t)
}
Write-Stub "bench_new_reason.ps1" $REA_IDS "reason3" "results_reason3.jsonl" "t01"
Write-Stub "bench_new_model.ps1" ($COD_IDS + @("t_longctx_early")) "new" "results_new.jsonl" "none"

# --------------------------------------------------------------------------------------------- mocks
# Everything a scenario wants the "server" to do is set in $global:AuxMock (not in local variables: the
# reply blocks run several scopes below the scenario, next to the runner's own variables).
function Reset-Mock {
  $global:AuxMock = @{
    http = New-Object System.Collections.ArrayList     # every Invoke-RestMethod: uri, body, timeout
    starts = New-Object System.Collections.ArrayList   # every Start-Process: file, args
    pulls = New-Object System.Collections.ArrayList
    kills = 0
    tags = @("m-a:q4", "m-b:q4", "fam:27b", "fam:27b-q8_0")   # models the mock Ollama has
    failTests = @()                                    # test ids whose generation "times out"
    reply = @{}                                        # test id -> the object the server returns
    loaded = $null                                     # name of the model a generation loaded; a server start or kill unloads it
    serverCvd = ""                                     # CUDA_VISIBLE_DEVICES the last server was started with
    psPct = { param($cvd) 100 }                        # share of the model on GPU that /api/ps reports
    modelMiB = 17000                                   # what a loaded model adds to nvidia-smi on the card(s) it was given
    lcppUp = { param($cvd) $true }                     # does llama-server come up / stay up with this device list
    sizes = @{}                                        # tag -> bytes /api/tags reports (default 1000: fits one card at any context)
    gen = { param($o)
      $M = $global:AuxMock; $tid = ([string]$o.prompt -replace '^PROMPT ', '')
      if ($M.failTests -contains $tid) { throw "The operation has timed out." }
      if ($M.reply.ContainsKey($tid)) { return $M.reply[$tid] }
      return [pscustomobject]@{ response = "ANSWER " + $tid; thinking = $null; done_reason = "stop"; eval_count = 100; eval_duration = 2000000000; total_duration = 3000000000 }
    }
    chat = { param($o)
      $M = $global:AuxMock; $tid = ([string]$o.messages[0].content -replace '^PROMPT ', '')
      if ($M.failTests -contains $tid) { throw "The operation has timed out." }
      if ($M.reply.ContainsKey($tid)) { return $M.reply[$tid] }
      return [pscustomobject]@{ choices = @([pscustomobject]@{ finish_reason = "stop"; message = [pscustomobject]@{ content = "ANSWER " + $tid; reasoning_content = $null } }); usage = [pscustomobject]@{ completion_tokens = 100 }; timings = [pscustomobject]@{ predicted_per_second = 50.04; prompt_ms = 1000; predicted_ms = 2000 } }
    }
  }
}
function global:Get-Process { }
function global:Stop-Process { $global:AuxMock.kills++; $global:AuxMock.loaded = $null }   # a killed server frees its VRAM
function global:Start-Sleep { }
function global:Start-Process {
  param($FilePath, $ArgumentList, $WindowStyle, $RedirectStandardOutput, $RedirectStandardError, [switch]$PassThru)
  $cvd = [string]$env:CUDA_VISIBLE_DEVICES
  $null = $global:AuxMock.starts.Add(@{ file = [string]$FilePath; args = @($ArgumentList); cvd = $cvd; kv = [string]$env:OLLAMA_KV_CACHE_TYPE; ctxlen = [string]$env:OLLAMA_CONTEXT_LENGTH })
  $global:AuxMock.loaded = $null; $global:AuxMock.serverCvd = $cvd
  # like the real redirect, every start truncates the server's stderr file
  if ($RedirectStandardError) { [IO.File]::WriteAllText([string]$RedirectStandardError, "stderr of the server started with CUDA_VISIBLE_DEVICES=" + $cvd) }
  if ($PassThru) { return [pscustomobject]@{ HasExited = (-not (& $global:AuxMock.lcppUp $cvd)) } }
}
function global:nvidia-smi {
  $M = $global:AuxMock
  $flat = (@($args) | ForEach-Object { @($_) -join "," }) -join " "
  $idle = @{ "0" = 524; "1" = 2212 }; $total = @{ "0" = 16303; "1" = 32607 }
  foreach ($i in @("0", "1")) {
    $used = $idle[$i]
    if ($M.loaded) { if ($M.serverCvd -eq $i) { $used += [int]$M.modelMiB } elseif ($M.serverCvd -eq "0,1") { $used += [int]($M.modelMiB / 2) } }
    # memory of another server on a card this one was not given (set by a scenario; unset = none)
    if ($M.loaded -and $M.foreignMiB -and ($M.serverCvd -ne "0,1") -and ($M.serverCvd -ne $i)) { $used += [int]$M.foreignMiB }
    if ($flat -match "memory\.total") { "{0}, {1}, {2}" -f $i, $total[$i], $used } else { "{0}, {1}" -f $i, $used }
  }
}
function global:Invoke-RestMethod {
  param([Parameter(Position = 0)][string]$Uri, $Method, $Body, $ContentType, $TimeoutSec)
  $M = $global:AuxMock
  $null = $M.http.Add(@{ uri = $Uri; body = $Body; timeout = $TimeoutSec; cvd = [string]$M.serverCvd })
  if ($Uri -like "*/api/version") { return [pscustomobject]@{ version = "0.99.0" } }
  if ($Uri -like "*/api/tags")    { return [pscustomobject]@{ models = @($M.tags | ForEach-Object { [pscustomobject]@{ name = $_; size = $(if ($M.sizes.ContainsKey($_)) { $M.sizes[$_] } else { 1000 }); digest = "sha256:" + $_ } }) } }
  if ($Uri -like "*/api/pull")    { $o = $Body | ConvertFrom-Json; $null = $M.pulls.Add([string]$o.name); throw "pull model manifest: file does not exist" }
  if ($Uri -like "*/api/show")    { return [pscustomobject]@{ parameters = "" } }
  if ($Uri -like "*/api/ps")      {
    if (-not $M.loaded) { return [pscustomobject]@{ models = @() } }
    return [pscustomobject]@{ models = @([pscustomobject]@{ name = $M.loaded; size = 1000000; size_vram = [long](10000 * (& $M.psPct ([string]$M.serverCvd))) }) }
  }
  if ($Uri -like "*/api/generate") { $o = $Body | ConvertFrom-Json; $M.loaded = [string]$o.model; return (& $M.gen $o) }
  if ($Uri -like "*/health")      { if (& $M.lcppUp ([string]$M.serverCvd)) { $M.loaded = "gguf"; return [pscustomobject]@{ status = "ok" } } else { throw "connection refused (simulated)" } }
  if ($Uri -like "*/props")       { return [pscustomobject]@{ default_generation_settings = [pscustomobject]@{ params = [pscustomobject]@{ temperature = 0.8; top_k = 40; top_p = 0.95; min_p = 0.05; repeat_penalty = 1.0 } } } }
  if ($Uri -like "*/v1/chat/completions") { return (& $M.chat ($Body | ConvertFrom-Json)) }
  throw ("mock: unexpected url " + $Uri)
}
$MOCKED = @("Get-Process", "Stop-Process", "Start-Process", "Start-Sleep", "Invoke-RestMethod", "nvidia-smi")

function Assert-Sandboxed {
  foreach ($c in $MOCKED) { if ((Get-Command $c).CommandType -ne "Function") { throw "SANDBOX BROKEN: $c is not shadowed - refusing to start a runner" } }
  if ($HOME -ne $homeDir) { throw "SANDBOX BROKEN: HOME is $HOME" }
  if (-not (Test-SandboxMarker $sandbox)) { throw "SANDBOX BROKEN: the marker file of $sandbox is gone" }
}
# Runs a runner inside the sandbox; returns nothing, keeps what it wrote to the output stream.
function Invoke-Runner([string]$name, [hashtable]$p) {
  Assert-Sandboxed
  $script:lastOut = @(& (Join-Path $RunnerDir $name) @p 2>&1)
}
function Get-Rows([string]$file) {
  $p = Join-Path $bench $file; $rows = @()
  if (Test-Path -LiteralPath $p) { foreach ($ln in (Get-Content -LiteralPath $p -Encoding UTF8)) { if ($ln.Trim()) { $rows += ($ln | ConvertFrom-Json) } } }
  return $rows   # one row per pipeline item: callers wrap the call in @( )
}
function Get-LogText([string]$file) { $p = Join-Path $bench $file; if (Test-Path -LiteralPath $p) { return ((Get-Content -LiteralPath $p) -join "`n") } else { return "" } }
function Clear-Bench {   # results, logs, status files, flags and the lock of the previous scenario
  if (-not $bench.StartsWith($sandbox + "\", [StringComparison]::OrdinalIgnoreCase)) { throw "SANDBOX BROKEN: $bench is not inside $sandbox - nothing deleted" }
  Get-ChildItem -LiteralPath $bench -Force | Where-Object { (-not $_.PSIsContainer) -and ($_.Name -like "results_*" -or $_.Name -like "*.log" -or $_.Name -like "status_*" -or $_.Name -like "*.flag" -or $_.Name -like ".bench.lock*") } | Remove-Item -Force
}
function New-Row([string]$tier, [string]$model, [string]$test, [bool]$ok, $ec, [string]$resp, $meta = $null) {
  $r = [ordered]@{ tier = $tier; model = $model; test_id = $test; ok_http = $ok; tok_s = $(if ($ok) { 50.0 } else { 0 }); eval_count = $ec; total_s = $(if ($ok) { 10.0 } else { 0 }); response = $resp }
  if ($null -ne $meta) { $r["meta"] = $meta }
  return $r
}
function Add-Row([string]$file, $obj) { Add-Content -LiteralPath (Join-Path $bench $file) -Value ($obj | ConvertTo-Json -Compress -Depth 6) -Encoding utf8 }
$TIMEOUT_TEXT = "ERROR: The operation has timed out."
# One entry per generation request the runner sent: engine, model, test id, token budget, context, timeout.
# One entry per pipeline item: callers wrap the call in @( ).
function Get-Gen {
  $out = @()
  foreach ($c in $global:AuxMock.http) {
    if ($c.uri -like "*/api/generate") { $o = $c.body | ConvertFrom-Json; $out += [pscustomobject]@{ engine = "ollama"; model = [string]$o.model; test = ([string]$o.prompt -replace '^PROMPT ', ''); budget = $o.options.num_predict; ctx = $o.options.num_ctx; timeout = $c.timeout; body = $o; cvd = $c.cvd } }
    elseif ($c.uri -like "*/v1/chat/completions") { $o = $c.body | ConvertFrom-Json; $out += [pscustomobject]@{ engine = "lcpp"; model = "gguf"; test = ([string]$o.messages[0].content -replace '^PROMPT ', ''); budget = $o.max_tokens; ctx = $null; timeout = $c.timeout; body = $o; cvd = $c.cvd } }
  }
  return $out
}
# ordinal order, so that what a check expects does not depend on the culture of the machine
function Sort-Ordinal($items) { $a = [string[]]@($items); [Array]::Sort($a, [StringComparer]::Ordinal); return ,$a }
function Get-GenKeys { return ((Sort-Ordinal @(Get-Gen | ForEach-Object { $_.model + "|" + $_.test })) -join " ") }
function Get-GenTests { return ((Sort-Ordinal @(Get-Gen | ForEach-Object { $_.test })) -join " ") }
function Get-FileText([string]$name) { return [IO.File]::ReadAllText((Join-Path $RunnerDir $name)) }

Reset-Mock
if ($HarnessOnly) { return }

try {
# ============================================================================================ parse
Scenario "parse: the nine owned files have zero parse errors, are pure ASCII and use LF line endings" {
  foreach ($f in $Owned) {
    $tok = $null; $errs = $null
    $null = [System.Management.Automation.Language.Parser]::ParseFile((Join-Path $RunnerDir $f), [ref]$tok, [ref]$errs)
    Check "$f parses" ($errs.Count -eq 0) ((@($errs | Select-Object -First 2 | ForEach-Object { [string]$_ })) -join " / ")
    $raw = [IO.File]::ReadAllBytes((Join-Path $RunnerDir $f))
    Check "$f is pure ASCII (PS 5.1 reads BOM-less files as ANSI)" (@($raw | Where-Object { $_ -gt 127 }).Count -eq 0)
    # the copies on the GPU box and the other runners use LF; a CRLF copy shows every line as changed in a diff
    Check "$f has LF line endings, like the copy on the GPU box" (@($raw | Where-Object { $_ -eq 13 }).Count -eq 0)
  }
}

# ====================================================================================== the sandbox
# Runs THIS file in a child process against folders that hold something worth keeping. The child
# builds and clears its sandbox - the part under test - and runs no scenario at all (-Only matches no
# name), so the outcome does not depend on the runners in -RunnerDir; BENCH_AUXTEST_CHILD keeps it from
# starting grandchildren in any case.
function Invoke-SelfChild([string]$workDir) {
  $old = $env:BENCH_AUXTEST_CHILD; $env:BENCH_AUXTEST_CHILD = "1"; $out = @(); $code = -1
  try { $out = @(& powershell.exe -NoProfile -ExecutionPolicy Bypass -File $SelfPath -RunnerDir $RunnerDir -WorkDir $workDir -Only "^no scenario has this name$" 2>&1); $code = $LASTEXITCODE }
  finally { $env:BENCH_AUXTEST_CHILD = $old }
  return @{ code = $code; out = ((@($out | ForEach-Object { [string]$_ })) -join "`n") }
}
# every file and folder below $dir, as one string: what a run added or removed shows as a difference
function Get-TreeText([string]$dir) {
  return ((Sort-Ordinal @([IO.Directory]::GetFileSystemEntries($dir, "*", [IO.SearchOption]::AllDirectories) | ForEach-Object { $_.Substring($dir.Length) })) -join " | ")
}

Scenario "selftest: deletes nothing it did not create - a -WorkDir laid out like the real bench folder survives" {
  if ($env:BENCH_AUXTEST_CHILD) { return }
  $area = Join-Path $sandbox "selfcheck"
  # 1. like bench\ on the GPU box: gguf\ with weights, home\, a results file
  $wd = Join-Path $area "like_bench"
  $null = New-Item -ItemType Directory -Force -Path (Join-Path $wd "gguf"), (Join-Path $wd "home")
  $kept = @((Join-Path $wd "gguf\Precious-Q4_K_M.gguf"), (Join-Path $wd "home\keep.txt"), (Join-Path $wd "results_new.jsonl"))
  foreach ($f in $kept) { [IO.File]::WriteAllText($f, "the only copy of " + (Split-Path $f -Leaf)) }
  $r = Invoke-SelfChild $wd
  Check "run with -WorkDir <that folder>: exit 0, SELFTEST OK" (($r.code -eq 0) -and ($r.out -match "SELFTEST OK")) ("exit {0}: {1}" -f $r.code, $r.out)
  foreach ($f in $kept) {
    $same = ([IO.File]::Exists($f)) -and ([IO.File]::ReadAllText($f) -eq ("the only copy of " + (Split-Path $f -Leaf)))
    Check ("still there, unchanged: " + $f.Substring($wd.Length)) $same
  }
  $sb = Join-Path $wd $SANDBOX_NAME
  Check "the sandbox was built in a marked subfolder of its own" (Test-SandboxMarker $sb)
  $top = (Sort-Ordinal @([IO.Directory]::GetFileSystemEntries($wd) | ForEach-Object { Split-Path $_ -Leaf })) -join " "
  Check "that subfolder is the only thing added to the folder" ($top -eq "bench_auxtest_sandbox gguf home results_new.jsonl") $top
  Check "the fixtures went into the sandbox, not into gguf\ and home\ beside it" ((Test-Path -LiteralPath (Join-Path $sb "gguf\Model-Q4_K_M.gguf")) -and (Test-Path -LiteralPath (Join-Path $sb "home\bench")) -and (@([IO.Directory]::GetFileSystemEntries((Join-Path $wd "gguf"))).Count -eq 1) -and (@([IO.Directory]::GetFileSystemEntries((Join-Path $wd "home"))).Count -eq 1))
  # 2. the same folder again: the sandbox of the run before is recognised by its marker and emptied
  $left = Join-Path $sb "home\bench\left_over.log"
  [IO.File]::WriteAllText($left, "from the run before")
  $r = Invoke-SelfChild $wd
  Check "second run: exit 0, and its own sandbox was emptied and used again" (($r.code -eq 0) -and (-not (Test-Path -LiteralPath $left)) -and (Test-SandboxMarker $sb)) ("exit {0}: {1}" -f $r.code, $r.out)
  Check "second run: the three files are still there" (@($kept | Where-Object { [IO.File]::Exists($_) }).Count -eq 3)
  # 3. a folder that has the sandbox's NAME but was not made by this script
  $wd2 = Join-Path $area "foreign"; $fsb = Join-Path $wd2 $SANDBOX_NAME
  $null = New-Item -ItemType Directory -Force -Path (Join-Path $fsb "gguf"), (Join-Path $fsb "home")
  [IO.File]::WriteAllText((Join-Path $fsb "gguf\Precious-Q4_K_M.gguf"), "the only copy")
  $before = Get-TreeText $wd2
  $r = Invoke-SelfChild $wd2
  Check "a folder of that name without the marker: exit 2, SELFTEST REFUSED" (($r.code -eq 2) -and ($r.out -match "SELFTEST REFUSED")) ("exit {0}: {1}" -f $r.code, $r.out)
  Check "... no scenario ran" ($r.out -notmatch "(?m)^(ok  |FAIL) ")
  Check "... and nothing in it was deleted, added or marked" ((Get-TreeText $wd2) -eq $before) (Get-TreeText $wd2)
  # 4. a marked sandbox into which somebody has put a junction to a folder outside it
  $wd3 = Join-Path $area "junction"; $jsb = Join-Path $wd3 $SANDBOX_NAME; $outside = Join-Path $wd3 "outside"; $jn = Join-Path $jsb "gguf"
  $null = New-Item -ItemType Directory -Force -Path $jsb, $outside
  [IO.File]::WriteAllText((Join-Path $jsb $SANDBOX_MARKER), $SANDBOX_MAGIC + "`r`n")
  [IO.File]::WriteAllText((Join-Path $outside "Precious-Q4_K_M.gguf"), "the only copy")
  try {
    $null = New-Item -ItemType Junction -Path $jn -Target $outside -ErrorAction Stop
    $isLink = [bool]([IO.File]::GetAttributes($jn) -band [IO.FileAttributes]::ReparsePoint)
    Check "(a junction could be made for this test)" $isLink
    $r = Invoke-SelfChild $wd3
    Check "a marked sandbox holding a junction: exit 2, SELFTEST REFUSED" (($r.code -eq 2) -and ($r.out -match "SELFTEST REFUSED") -and ($r.out -match "junction")) ("exit {0}: {1}" -f $r.code, $r.out)
    Check "... the folder the junction points at is untouched" ([IO.File]::Exists((Join-Path $outside "Precious-Q4_K_M.gguf")))
  } finally {
    # take the junction itself away again (a non-recursive delete removes the link, never the target),
    # so that the clean-up of this run's own sandbox is not refused for holding one
    if ([IO.Directory]::Exists($jn)) { [IO.Directory]::Delete($jn, $false) }
  }
  Check "after the junction is removed the target still has its file" ([IO.File]::Exists((Join-Path $outside "Precious-Q4_K_M.gguf")))
}

Scenario "headers: what the files say about themselves is what they do" {
  $a = @((Get-FileText "bench_wtf.ps1") -split "`r?`n" | Where-Object { $_ -match '^\$WtfCtx\s*=' })
  $b = @((Get-FileText "bench_lcpp_wtf.ps1") -split "`r?`n" | Where-Object { $_ -match '^\$WtfCtx\s*=' })
  Check "both WTF runners define the envelope in one identical line" (($a.Count -eq 1) -and ($b.Count -eq 1) -and ($a[0] -eq $b[0])) (($a -join "") + " <> " + ($b -join ""))
  foreach ($f in @("runbench_retrunc.ps1", "retrunc_coding.ps1", "retrunc_lcpp.ps1", "retrunc_lcpp_coding.ps1", "retrunc_minicpm.ps1")) {
    $t = Get-FileText $f
    # Third external review, finding 3: "protocol v2" was a hard-coded version of the SCORING RULES in a
    # runner. The rules have a version of their own (scoring.PROTOCOL_VERSION) that no runner knows.
    Check "$f says that retry rows are informational - a rule of scoring.py - without naming a version of the scoring rules" (($t -match 'INFORMATIONAL') -and ($t -match 'scoring\.py') -and ($t -notmatch '(?i)protocol v\d'))
    Check "$f no longer promises that a retry is taken by the grader" (($t -notmatch 'never a pass back into a fail') -and ($t -notmatch 'grader takes (the )?last'))
  }
  foreach ($f in @("runbench_retrunc.ps1", "retrunc_coding.ps1", "retrunc_lcpp.ps1", "retrunc_lcpp_coding.ps1")) {
    Check "$f does not select by the fixed 19900 threshold" ((Get-FileText $f) -notmatch '-ge\s+19900')
  }
  # The stamp (third external review, finding 3). No file of the set writes a literal as the stamp, none
  # prints a "protocol" version, and none names scoring.py's version as something it knows.
  foreach ($f in $Owned) {
    $t = Get-FileText $f
    Check "$f writes no literal into meta.protocol_version (the stamp comes from Add-BenchStamp in repro_meta.ps1)" ($t -notmatch 'protocol_version"\]\s*=')
    Check "$f neither logs nor prints 'protocol v<n>' / 'protocol=<n>'" (($t -notmatch '(?i)protocol v\d') -and ($t -notmatch 'protocol='))
  }
  $t = Get-FileText "bench_lock.ps1"
  Check "bench_lock.ps1 no longer claims that 30 quiet minutes exceed any single test" ($t -notmatch 'so a live run is never stolen')
  Check "bench_lock.ps1 does not claim that the quiet period covers a model pull" (($t -notmatch 'longer than any single request of a runner') -and ($t -match 'NOT known to cover\s+#?\s*a model pull'))
  Check "bench_lock.ps1 does not promise RELEASED whatever happens" ($t -notmatch 'Always exit 0 \+ "LOCK RELEASED"')
  $t = Get-FileText "runbench_retrunc.ps1"
  Check "runbench_retrunc.ps1: header and parameter agree that there is no bound on retries by default" (($t -match 'Default 0 = no bound') -and ($t -match '\[int\]\$MaxTries\s*=\s*0\b') -and ($t -notmatch 'at most -MaxTries times in all'))
  foreach ($f in @("bench_wtf.ps1", "bench_lcpp_wtf.ps1")) {
    Check "$f says what the shared time limit means for a slow model" ((Get-FileText $f) -match 'about 42 tok/s')
    Check "$f no longer says it runs 'the 5' WTF tasks: it runs those the tests file does not mark as annulled" (((Get-FileText $f) -notmatch 'ONLY the 5 WTF') -and ((Get-FileText $f) -match 'An annulled task is NOT SENT'))
  }
}

# ====================================================================================== WTF (Ollama)
# One results file holds one layout (second external review, finding 4; made a property of the FILE by
# the review of that pass). The WTF runners write one row per cell without a sample index into
# results_new.jsonl - a corpus file, which master_table.py refuses as soon as ANY row in it carries a
# sample index. So a sampled base row stops a WTF run whichever model and cell it belongs to.
Scenario "wtf: a results file that holds a sampled row - of any model, in any cell - is refused, and so is another spelling of the model - both engines (finding 4)" {
  foreach ($c in @(@{ name = "bench_wtf.ps1"; model = "m-a:q4"; p = @{ Model = "m-a:q4" } }, @{ name = "bench_lcpp_wtf.ps1"; model = "Lcpp-Model"; p = @{ Model = "Lcpp-Model"; Gguf = $GGUF } })) {
    Clear-Bench; Reset-Mock
    Add-Row "results_new.jsonl" ([ordered]@{ tier = "new"; model = $c.model; test_id = "wtf_b_window"; sample = 1; ok_http = $true; tok_s = 50; eval_count = 500; total_s = 3; response = "a sampled answer" })
    $before = [IO.File]::ReadAllText((Join-Path $bench "results_new.jsonl"))
    Invoke-Runner $c.name $c.p
    Check "$($c.name): MIXED_SAMPLES - nothing started, nothing killed, no request, nothing written, no ALL DONE" (($global:AuxMock.starts.Count -eq 0) -and ($global:AuxMock.kills -eq 0) -and (@(Get-Gen).Count -eq 0) -and ([IO.File]::ReadAllText((Join-Path $bench "results_new.jsonl")) -eq $before) -and ((Get-LogText "run_wtf.log") -match "MIXED_SAMPLES results_new\.jsonl already holds a sampled row .*line 1: model .*test wtf_b_window, sample 1.*nothing was started") -and ((Get-LogText "run_wtf.log") -notmatch "ALL DONE")) (Get-LogText "run_wtf.log")
    # the layout is the file's: another model's sampled row, or this model's in a cell that is not a WTF cell, stops the run just the same
    foreach ($row in @(@{ model = "someone-else"; test = "wtf_b_window"; what = "another model's sampled row" }, @{ model = $c.model; test = "t01_a"; what = "this model's sampled row of a cell that is not a WTF cell" })) {
      Clear-Bench; Reset-Mock
      Add-Row "results_new.jsonl" ([ordered]@{ tier = "new"; model = $row.model; test_id = $row.test; sample = 1; ok_http = $true; tok_s = 50; eval_count = 500; total_s = 3; response = "x" })
      $before = [IO.File]::ReadAllText((Join-Path $bench "results_new.jsonl"))
      Invoke-Runner $c.name $c.p
      Check "$($c.name): $($row.what) stops the run as well - the layout belongs to the file (such a run was let in until the review of this pass)" (($global:AuxMock.starts.Count -eq 0) -and ($global:AuxMock.kills -eq 0) -and (@(Get-Gen).Count -eq 0) -and ([IO.File]::ReadAllText((Join-Path $bench "results_new.jsonl")) -eq $before) -and ((Get-LogText "run_wtf.log") -match ("MIXED_SAMPLES results_new\.jsonl already holds a sampled row \(line 1: model " + [regex]::Escape($row.model) + ", test " + $row.test + ", sample 1\)")) -and ((Get-LogText "run_wtf.log") -notmatch "ALL DONE")) (Get-LogText "run_wtf.log")
    }
    # rows that are no sampled base rows do not stop it: other rows without an index, and a retry row (tier *_big) even with one
    Clear-Bench; Reset-Mock
    Add-Row "results_new.jsonl" ([ordered]@{ tier = "new"; model = "someone-else"; test_id = "t01_a"; ok_http = $true; tok_s = 50; eval_count = 500; total_s = 3; response = "x" })
    Add-Row "results_new.jsonl" ([ordered]@{ tier = "new_big"; model = $c.model; test_id = "t01_a"; sample = 1; ok_http = $true; tok_s = 50; eval_count = 500; total_s = 3; response = "x" })
    Invoke-Runner $c.name $c.p
    Check "$($c.name): a file of plain rows (and a retry row, which is no base row) is the runner's own layout - the run goes ahead" ((@(Get-Gen).Count -eq 5) -and ((Get-LogText "run_wtf.log") -match "ALL DONE wtf")) (Get-LogText "run_wtf.log")
    # one spelling per model: the WTF rows must carry the name the base rows carry, or the tables show two models
    Clear-Bench; Reset-Mock
    Add-Row "results_new.jsonl" ([ordered]@{ tier = "new"; model = ($c.model + ":latest"); test_id = "t01_a"; ok_http = $true; tok_s = 50; eval_count = 500; total_s = 3; response = "x" })
    $before = [IO.File]::ReadAllText((Join-Path $bench "results_new.jsonl"))
    Invoke-Runner $c.name $c.p
    Check "$($c.name): the file holds this model as '$($c.model):latest' - MODEL_SPELLING naming it, nothing started, nothing written" (($global:AuxMock.starts.Count -eq 0) -and ($global:AuxMock.kills -eq 0) -and (@(Get-Gen).Count -eq 0) -and ([IO.File]::ReadAllText((Join-Path $bench "results_new.jsonl")) -eq $before) -and ((Get-LogText "run_wtf.log") -match ("MODEL_SPELLING results_new\.jsonl already holds rows of '" + [regex]::Escape($c.model + ":latest") + "' .*Run it with -Model " + [regex]::Escape($c.model + ":latest") + ".*nothing was started")) -and ((Get-LogText "run_wtf.log") -notmatch "ALL DONE")) (Get-LogText "run_wtf.log")
  }
}

$script:wtfOllama = $null; $script:wtfLcpp = $null

Scenario "wtf: a timed-out cell is run again, an answered cell is not (audit #13)" {
  Clear-Bench; Reset-Mock
  foreach ($id in $COD_IDS) { Add-Row "results_new.jsonl" (New-Row "new" "m-a:q4" $id $true 900 "code") }
  Add-Row "results_new.jsonl" (New-Row "new" "m-a:q4" "wtf_a_mincut" $true 5000 "an answer")
  Add-Row "results_new.jsonl" (New-Row "new" "m-a:q4" "wtf_b_window" $false 0 $TIMEOUT_TEXT)
  Add-Row "results_new.jsonl" (New-Row "new" "m-a:q4" "wtf_c_descents" $true 7000 "an answer")
  Add-Row "results_new.jsonl" (New-Row "new" "m-b:q4" "wtf_d_adjswap" $true 7000 "another model's answer")
  Invoke-Runner "bench_wtf.ps1" @{ Model = "m-a:q4" }
  Check "requests: the timed-out cell and the two never-run cells" ((Get-GenTests) -eq "wtf_b_window wtf_d_adjswap wtf_e_evenrows") (Get-GenTests)
  $rows = @(Get-Rows "results_new.jsonl" | Where-Object { $_.model -eq "m-a:q4" -and $_.test_id -eq "wtf_b_window" })
  Check "the cell now holds the timeout row and an answer row" (($rows.Count -eq 2) -and ($rows[1].ok_http -eq $true) -and ($rows[1].response -eq "ANSWER wtf_b_window"))
  Check "ALL DONE is logged" ((Get-LogText "run_wtf.log") -match "ALL DONE wtf m-a:q4")
  Check "no PARTIAL line: all five cells have an answer" ((Get-LogText "run_wtf.log") -notmatch "PARTIAL ROWS")
}

Scenario "wtf: every WTF call fails while base rows exist -> NO USABLE ROWS, no ALL DONE (audit #13)" {
  Clear-Bench; Reset-Mock
  foreach ($i in 1..8) { Add-Row "results_new.jsonl" (New-Row "new" "m-a:q4" ("base_" + $i) $true 900 "code") }   # more than 5 usable base rows
  foreach ($id in $WTF_IDS) { Add-Row "results_new.jsonl" (New-Row "new" "m-b:q4" $id $true 900 "another model's answer") }
  $global:AuxMock.failTests = $WTF_IDS
  Invoke-Runner "bench_wtf.ps1" @{ Model = "m-a:q4" }
  $rows = @(Get-Rows "results_new.jsonl" | Where-Object { $_.model -eq "m-a:q4" -and $_.test_id -like "wtf_*" })
  Check "five error rows were written" (($rows.Count -eq 5) -and (@($rows | Where-Object { $_.ok_http -eq $false -and $_.response -like "ERROR:*" }).Count -eq 5))
  $log = Get-LogText "run_wtf.log"
  Check "NO USABLE ROWS is logged" ($log -match "NO USABLE ROWS !! bench_wtf m-a:q4")
  Check "ALL DONE is NOT logged" ($log -notmatch "ALL DONE wtf")
  # a second invocation tries all five again instead of declaring them done
  Reset-Mock
  Invoke-Runner "bench_wtf.ps1" @{ Model = "m-a:q4" }
  Check "the next invocation runs all five cells again" (@(Get-Gen).Count -eq 5) ([string]@(Get-Gen).Count)
  Check "... and now signals ALL DONE" ((Get-LogText "run_wtf.log") -match "ALL DONE wtf m-a:q4")
}

Scenario "wtf: two of five answered -> PARTIAL ROWS 2/5 naming the missing cells, and ALL DONE" {
  Clear-Bench; Reset-Mock
  foreach ($i in 1..8) { Add-Row "results_new.jsonl" (New-Row "new" "m-a:q4" ("base_" + $i) $true 900 "code") }
  $global:AuxMock.failTests = @("wtf_c_descents", "wtf_d_adjswap", "wtf_e_evenrows")
  Invoke-Runner "bench_wtf.ps1" @{ Model = "m-a:q4" }
  $log = Get-LogText "run_wtf.log"
  Check "PARTIAL ROWS 2/5" ($log -match "PARTIAL ROWS !! bench_wtf m-a:q4 - 2/5 usable") $log
  Check "the cells without an answer are named" ($log -match "no answer: wtf_c_descents, wtf_d_adjswap, wtf_e_evenrows")
  Check "ALL DONE is logged (a partial run is reported, not blocked)" ($log -match "ALL DONE wtf m-a:q4")
}

Scenario "wtf: a resumed run that has nothing left to do still signals ALL DONE" {
  Clear-Bench; Reset-Mock
  foreach ($id in $WTF_IDS) { Add-Row "results_new.jsonl" (New-Row "new" "m-a:q4" $id $true 900 "an answer") }
  Invoke-Runner "bench_wtf.ps1" @{ Model = "m-a:q4" }
  Check "no generation request" (@(Get-Gen).Count -eq 0)
  Check "no row added" (@(Get-Rows "results_new.jsonl").Count -eq 5)
  $log = Get-LogText "run_wtf.log"
  Check "ALL DONE is logged" ($log -match "ALL DONE wtf m-a:q4")
  Check "neither PARTIAL nor NO USABLE ROWS" (($log -notmatch "PARTIAL ROWS") -and ($log -notmatch "NO USABLE ROWS"))
}

# An annulled task is not sent (third external review, question 17; decided 2026-12-07). tests_wtf.json
# marks WTF task E with "annulled": {"date", "reason"}, and master_table.py counts that task in no
# score and no total. Until the integration pass of 2026-12-07 both WTF runners sent it all the same.
# The fixture of every other scenario has no such field - the file had none before 2026-12-06 - and
# those scenarios go on seeing five requests.
function Set-WtfTests($annulled) {   # id -> the value of that task's "annulled" field; a task not named has no such field
  $tests = @($WTF_IDS | ForEach-Object { $t = [ordered]@{ id = $_; prompt = "PROMPT " + $_ }; if ($annulled.ContainsKey($_)) { $t["annulled"] = $annulled[$_] }; $t })
  Write-Json (Join-Path $bench "tests_wtf.json") @{ tests = $tests }
}
$ANN_E = @{ date = "2026-12-06"; reason = "the statement the model gets does not name the rule the expected answers follow" }
$WTF_BOTH = @(@{ name = "bench_wtf.ps1"; word = "bench_wtf"; model = "m-a:q4"; p = @{ Model = "m-a:q4" } }, @{ name = "bench_lcpp_wtf.ps1"; word = "bench_lcpp_wtf"; model = "Lcpp-Model"; p = @{ Model = "Lcpp-Model"; Gguf = $GGUF } })
Scenario "wtf: a task that tests_wtf.json marks as annulled is not sent and not counted as missing, and the log says which and why - both engines (third review, question 17)" {
  try {
    foreach ($c in $WTF_BOTH) {
      Set-WtfTests @{ wtf_e_evenrows = $ANN_E }
      Clear-Bench; Reset-Mock
      Invoke-Runner $c.name $c.p
      $log = Get-LogText "run_wtf.log"
      Check "$($c.name): four requests - the annulled task E is not among them" ((Get-GenTests) -eq "wtf_a_mincut wtf_b_window wtf_c_descents wtf_d_adjswap") (Get-GenTests)
      $rows = @(Get-Rows "results_new.jsonl")
      Check "$($c.name): four rows, none of them for the annulled task" (($rows.Count -eq 4) -and (@($rows | Where-Object { $_.test_id -eq "wtf_e_evenrows" }).Count -eq 0)) ([string]$rows.Count)
      Check "$($c.name): the log names the task that was left out, with the date and the reason the file gives" ($log -match "ANNULLED wtf_e_evenrows - not sent: tests_wtf\.json marks the task as annulled \(2026-12-06: the statement the model gets does not name the rule the expected answers follow\)") $log
      Check "$($c.name): ALL DONE, and neither PARTIAL ROWS nor a missing cell - every task that is sent has an answer" (($log -match ("ALL DONE wtf " + [regex]::Escape($c.model))) -and ($log -notmatch "PARTIAL ROWS") -and ($log -notmatch "no answer:")) $log
      Check "$($c.name): the progress lines count the tasks that are sent ([4/4], never [n/5])" (($log -match "\[4/4\] ") -and ($log -notmatch "/5\] ")) $log
      # resume: nothing left to send, and still no request for the annulled task
      Reset-Mock
      Invoke-Runner $c.name $c.p
      Check "$($c.name): a second run sends nothing - the annulled task is not 'a cell without a row' to the resume" (@(Get-Gen).Count -eq 0) (Get-GenTests)
      # a sent task fails: it is named as missing, the annulled one is not; a row the model already has for the annulled task stays
      Clear-Bench; Reset-Mock
      Add-Row "results_new.jsonl" (New-Row "new" $c.model "wtf_e_evenrows" $true 900 "an answer from before the annulment")
      $global:AuxMock.failTests = @("wtf_c_descents")
      Invoke-Runner $c.name $c.p
      $log = Get-LogText "run_wtf.log"
      Check "$($c.name): one sent task fails - PARTIAL ROWS 3/4, naming that task and not the annulled one" ($log -match ("PARTIAL ROWS !! " + $c.word + " " + [regex]::Escape($c.model) + " - 3/4 usable \(no answer: wtf_c_descents\)")) $log
      $old = @(Get-Rows "results_new.jsonl" | Where-Object { $_.test_id -eq "wtf_e_evenrows" })
      Check "$($c.name): the row the model already had for the annulled task is still there, alone and as it was" (($old.Count -eq 1) -and ($old[0].response -eq "an answer from before the annulment"))
      # the values that do not annul: the task is sent
      foreach ($v in @(@{ what = "false"; v = $false }, @{ what = "null"; v = $null })) {
        Set-WtfTests @{ wtf_e_evenrows = $v.v }
        Clear-Bench; Reset-Mock
        Invoke-Runner $c.name $c.p
        Check "$($c.name): ""annulled"": $($v.what) does not annul - five requests, no ANNULLED line" ((@(Get-Gen).Count -eq 5) -and ((Get-LogText "run_wtf.log") -notmatch "ANNULLED")) (Get-GenTests)
      }
      # every task annulled: nothing to send is said, not reported as a finished run
      Set-WtfTests @{ wtf_a_mincut = $ANN_E; wtf_b_window = $ANN_E; wtf_c_descents = $ANN_E; wtf_d_adjswap = $ANN_E; wtf_e_evenrows = $ANN_E }
      Clear-Bench; Reset-Mock
      Invoke-Runner $c.name $c.p
      $log = Get-LogText "run_wtf.log"
      Check "$($c.name): every task annulled - NOTHING TO SEND, the stand is not touched, and the words ALL DONE are nowhere in the log" (($global:AuxMock.starts.Count -eq 0) -and ($global:AuxMock.kills -eq 0) -and (@(Get-Gen).Count -eq 0) -and ($log -match "NOTHING TO SEND") -and ($log -notmatch "ALL DONE")) $log
    }
  } finally { Write-Json (Join-Path $bench "tests_wtf.json") (New-Tests $WTF_IDS) }
}

Scenario "wtf: an 'annulled' field that is neither the documented object nor absent / null / false stops the run before the stand is touched - whether a task is sent is not guessed (as master_table.py reads the field)" {
  try {
    $bad = @(@{ what = "true"; v = $true }, @{ what = "the text 'yes'"; v = "yes" }, @{ what = "the text 'false'"; v = "false" }, @{ what = "the number 1"; v = 1 },
             @{ what = "an empty object"; v = @{} }, @{ what = "an object without a reason"; v = @{ date = "2026-12-06" } }, @{ what = "an empty reason"; v = @{ date = "2026-12-06"; reason = "  " } },
             @{ what = "a reason that is a number"; v = @{ reason = 5 } }, @{ what = "a date that is a number"; v = @{ date = 20261206; reason = "defective" } }, @{ what = "a list"; v = @("defective", "2026-12-06") })
    foreach ($c in $WTF_BOTH) {
      foreach ($b in $bad) {
        Set-WtfTests @{ wtf_b_window = $b.v }
        Clear-Bench; Reset-Mock
        Invoke-Runner $c.name $c.p
        $log = Get-LogText "run_wtf.log"
        Check "$($c.name), ""annulled"" = $($b.what): TESTS_BAD_ANNULLED naming the task - nothing started, nothing killed, no request, no row, no ALL DONE" (($global:AuxMock.starts.Count -eq 0) -and ($global:AuxMock.kills -eq 0) -and (@(Get-Gen).Count -eq 0) -and (@(Get-Rows "results_new.jsonl").Count -eq 0) -and ($log -match "TESTS_BAD_ANNULLED tests_wtf\.json: task wtf_b_window carries ""annulled"" = .*nothing was started") -and ($log -notmatch "ALL DONE")) $log
      }
      # the documented object without a date annuls, as master_table.py reads it
      Set-WtfTests @{ wtf_b_window = @{ reason = "defective" } }
      Clear-Bench; Reset-Mock
      Invoke-Runner $c.name $c.p
      Check "$($c.name): a reason without a date annuls - four requests, the line names the reason alone" (((Get-GenTests) -eq "wtf_a_mincut wtf_c_descents wtf_d_adjswap wtf_e_evenrows") -and ((Get-LogText "run_wtf.log") -match "ANNULLED wtf_b_window - not sent: tests_wtf\.json marks the task as annulled \(defective\)")) (Get-LogText "run_wtf.log")
    }
  } finally { Write-Json (Join-Path $bench "tests_wtf.json") (New-Tests $WTF_IDS) }
}

# Repair after the review of the integration pass (2026-12-07). The reviewer put inputs to both WTF
# runners that the two scenarios above do not try, and to master_table.annulment() next to them:
#   - a field spelled "Annulled": the table counts the task, the runner did not send it;
#   - "Reason" in place of "reason", a reason or a date that is a list of one text: the table refuses the
#     file, the runner read "annulled, not sent";
#   - a tests file that is not there, was cut off in a copy, or holds no task: the runner stopped - and
#     gave "every task of tests_wtf.json is annulled" as the reason.
# These scenarios write the tests file as TEXT: the case of a name and the shape of a value are the
# point, and nothing may respell them on the way.
function Set-WtfRaw([string]$json) { [IO.File]::WriteAllText((Join-Path $bench "tests_wtf.json"), $json, (New-Object Text.UTF8Encoding($false))) }
# the five tasks; $extraB is put into the definition of task B after its prompt
function New-WtfRaw([string]$extraB) {
  $one = { param($id, $extra) ('{"id": "' + $id + '", "prompt": "PROMPT ' + $id + '"' + $(if ($extra) { ', ' + $extra } else { '' }) + '}') }
  return ('{"tests": [' + ((@($WTF_IDS | ForEach-Object { & $one $_ $(if ($_ -eq "wtf_b_window") { $extraB } else { "" }) })) -join ", ") + ']}')
}
$WTF_NOT_B = "wtf_a_mincut wtf_c_descents wtf_d_adjswap wtf_e_evenrows"
$WTF_ALL5 = "wtf_a_mincut wtf_b_window wtf_c_descents wtf_d_adjswap wtf_e_evenrows"
$J_US = '\' + 'u001f'   # the JSON escape of U+001F: blank to Python's str.strip(), not to .NET's Trim()
Scenario "wtf: the annulled record is read in the exact case and with its values as they stand - 'Annulled' is not the field, 'Reason' is no reason, a list of one text is no text - both engines (review of the integration pass)" {
  try {
    foreach ($c in $WTF_BOTH) {
      # another case of the NAME: not this field. master_table.py counts the task, so the task is sent
      foreach ($k in @("Annulled", "ANNULLED")) {
        Set-WtfRaw (New-WtfRaw ('"' + $k + '": {"date": "2026-12-06", "reason": "x"}'))
        Clear-Bench; Reset-Mock
        Invoke-Runner $c.name $c.p
        $log = Get-LogText "run_wtf.log"
        Check "$($c.name): a field spelled ""$k"" is not the annulled record - five requests, no ANNULLED line, ALL DONE (the table counts that task)" (((Get-GenTests) -eq $WTF_ALL5) -and ($log -cnotmatch "ANNULLED") -and ($log -cnotmatch "TESTS_") -and ($log -match ("ALL DONE wtf " + [regex]::Escape($c.model)))) ((Get-GenTests) + " :: " + $log)
      }
      # neither "annulled" nor "counts": the table refuses such a file, the runner must not start
      $bad = @(@{ what = """Reason"" in place of ""reason"""; j = '"annulled": {"date": "2026-12-06", "Reason": "x"}' },
               @{ what = "a reason that is a list of one text"; j = '"annulled": {"reason": ["x"]}' },
               @{ what = "a date that is a list of one text"; j = '"annulled": {"date": ["2026-12-06"], "reason": "x"}' },
               @{ what = "a reason that is U+001F alone (blank, as Python strips it)"; j = ('"annulled": {"reason": "' + $J_US + '"}') },
               @{ what = "the documented object inside a list"; j = '"annulled": [{"date": "2026-12-06", "reason": "x"}]' })
      foreach ($b in $bad) {
        Set-WtfRaw (New-WtfRaw $b.j)
        Clear-Bench; Reset-Mock
        Invoke-Runner $c.name $c.p
        $log = Get-LogText "run_wtf.log"
        Check "$($c.name), $($b.what): TESTS_BAD_ANNULLED naming the task - nothing started, nothing killed, no request, no row, no ANNULLED line, no ALL DONE" (($global:AuxMock.starts.Count -eq 0) -and ($global:AuxMock.kills -eq 0) -and (@(Get-Gen).Count -eq 0) -and (@(Get-Rows "results_new.jsonl").Count -eq 0) -and ($log -match "TESTS_BAD_ANNULLED tests_wtf\.json: task wtf_b_window carries ""annulled"" = .*nothing was started") -and ($log -cnotmatch "\] ANNULLED ") -and ($log -notmatch "ALL DONE")) ((Get-GenTests) + " :: " + $log)
      }
      # "Date" is no date: the record has a reason and no date, which annuls (as the table reads it)
      Set-WtfRaw (New-WtfRaw '"annulled": {"Date": 5, "reason": "x"}')
      Clear-Bench; Reset-Mock
      Invoke-Runner $c.name $c.p
      $log = Get-LogText "run_wtf.log"
      Check "$($c.name): ""Date"": 5 next to a reason - the record has no date, and that annuls: four requests, the line names the reason alone" (((Get-GenTests) -eq $WTF_NOT_B) -and ($log -match "ANNULLED wtf_b_window - not sent: tests_wtf\.json marks the task as annulled \(x\)") -and ($log -cnotmatch "TESTS_")) ((Get-GenTests) + " :: " + $log)
      # the one text PowerShell cannot hand over as a text: stopped, never guessed
      Set-WtfRaw (New-WtfRaw '"annulled": {"date": "\/Date(0)\/", "reason": "x"}')
      Clear-Bench; Reset-Mock
      Invoke-Runner $c.name $c.p
      $log = Get-LogText "run_wtf.log"
      Check "$($c.name): a date written \/Date(0)\/ (Windows PowerShell 5.1 makes a date value of it) stops the run - TESTS_BAD_ANNULLED, nothing started" (($global:AuxMock.starts.Count -eq 0) -and (@(Get-Gen).Count -eq 0) -and ($log -match "TESTS_BAD_ANNULLED tests_wtf\.json: task wtf_b_window ") -and ($log -cnotmatch "\] ANNULLED ")) $log
    }
  } finally { Write-Json (Join-Path $bench "tests_wtf.json") (New-Tests $WTF_IDS) }
}

Scenario "wtf: a tests file that is not there, was cut off in a copy or names no task is said as that - TESTS_MISSING, never 'every task is annulled' - both engines (review of the integration pass)" {
  $tp = Join-Path $bench "tests_wtf.json"
  try {
    $cut = (New-WtfRaw "")
    $cases = @(@{ what = "the file is not there"; json = $null; rx = "TESTS_MISSING tests_wtf\.json is not in bench\\ on this machine\. There is no task to run; nothing was started" },
               @{ what = "the file was cut off in the middle of a text (not JSON)"; json = $cut.Substring(0, 61); rx = "TESTS_MISSING tests_wtf\.json cannot be read as JSON or names no task .* There is no task to run; nothing was started" },
               @{ what = "the file is empty"; json = ""; rx = "TESTS_MISSING tests_wtf\.json cannot be read as JSON or names no task " },
               @{ what = "the list of tests is empty"; json = '{"tests": []}'; rx = "TESTS_MISSING tests_wtf\.json cannot be read as JSON or names no task " },
               @{ what = "there is no list of tests"; json = '{"suite": "wtf"}'; rx = "TESTS_MISSING tests_wtf\.json cannot be read as JSON or names no task " },
               @{ what = "two names of one task differ only in case (PowerShell 5.1 refuses the whole file)"; json = (New-WtfRaw '"annulled": null, "Annulled": {"reason": "x"}'); rx = "TESTS_MISSING tests_wtf\.json cannot be read as JSON or names no task " })
    foreach ($c in $WTF_BOTH) {
      foreach ($k in $cases) {
        Clear-Bench; Reset-Mock
        if ($null -eq $k.json) { if (Test-Path -LiteralPath $tp) { Remove-Item -LiteralPath $tp -Force } } else { Set-WtfRaw $k.json }
        Invoke-Runner $c.name $c.p
        $log = Get-LogText "run_wtf.log"
        Check "$($c.name), $($k.what): TESTS_MISSING saying so - nothing started, nothing killed, no request, no row" (($global:AuxMock.starts.Count -eq 0) -and ($global:AuxMock.kills -eq 0) -and (@(Get-Gen).Count -eq 0) -and (@(Get-Rows "results_new.jsonl").Count -eq 0) -and ($log -match $k.rx)) $log
        Check "$($c.name), $($k.what): the log does not give 'annulled' as the reason - no NOTHING TO SEND, the word is nowhere - and holds neither ALL DONE nor a lock line (refused before the runner registers)" (($log -notmatch "NOTHING TO SEND") -and ($log -notmatch "(?i)annul") -and ($log -notmatch "ALL DONE") -and ($log -notmatch "\] lock: ")) $log
      }
      # the line that stays for what it says: a file that names tasks, every one of them annulled
      Set-WtfTests @{ wtf_a_mincut = $ANN_E; wtf_b_window = $ANN_E; wtf_c_descents = $ANN_E; wtf_d_adjswap = $ANN_E; wtf_e_evenrows = $ANN_E }
      Clear-Bench; Reset-Mock
      Invoke-Runner $c.name $c.p
      $log = Get-LogText "run_wtf.log"
      Check "$($c.name): a file whose five tasks are all annulled still says NOTHING TO SEND (five ANNULLED lines before it), not TESTS_MISSING" (($log -match "NOTHING TO SEND: every task of tests_wtf\.json is annulled") -and (@($log -split "`n" | Where-Object { $_ -match "\] ANNULLED wtf_" }).Count -eq 5) -and ($log -notmatch "TESTS_MISSING") -and ($global:AuxMock.starts.Count -eq 0)) $log
    }
  } finally { Write-Json $tp (New-Tests $WTF_IDS) }
}

# Rows a server can leave behind without the call failing: HTTP 200 with nothing in it (eval_count 0),
# text without a token count (Ollama aborting a repetition loop), tokens without text.
function Add-OddWtfRows([string]$model, [string[]]$zeroIds) {
  foreach ($id in $WTF_IDS) {
    if ($zeroIds -contains $id) { Add-Row "results_new.jsonl" (New-Row "new" $model $id $true 0 "") }
    else { Add-Row "results_new.jsonl" (New-Row "new" $model $id $true 900 "an answer") }
  }
}
Scenario "wtf: the resume and the completion test use one rule - no cell is skipped AND reported as missing (review)" {
  foreach ($c in @(@{ runner = "bench_wtf.ps1"; model = "m-a:q4"; p = @{ Model = "m-a:q4" }; tag = "bench_wtf" },
                   @{ runner = "bench_lcpp_wtf.ps1"; model = "Lcpp-Model"; p = @{ Model = "Lcpp-Model"; Gguf = $GGUF }; tag = "bench_lcpp_wtf" })) {
    $who = $c.runner
    # one cell answered with nothing: skipped by the resume, so it must not be called "no answer"
    Clear-Bench; Reset-Mock
    Add-OddWtfRows $c.model @("wtf_a_mincut")
    Invoke-Runner $c.runner $c.p
    $log = Get-LogText "run_wtf.log"
    Check "${who}: one empty answer row - no request is sent" (@(Get-Gen).Count -eq 0) (Get-GenTests)
    Check "${who}: ... and the cell is not reported as PARTIAL / no answer" ($log -notmatch "PARTIAL ROWS") $log
    Check "${who}: ... it is named as an empty answer instead" ($log -match ("EMPTY ANSWER !! " + $c.tag + " " + [regex]::Escape($c.model) + " - 1 answered cell\(s\).*: wtf_a_mincut ")) $log
    Check "${who}: ... and ALL DONE is logged" ($log -match ("ALL DONE wtf " + [regex]::Escape($c.model)))
    # all five answered with nothing: the old test refused ALL DONE on every run while sending nothing
    Clear-Bench; Reset-Mock
    Add-OddWtfRows $c.model $WTF_IDS
    Invoke-Runner $c.runner $c.p
    $log = Get-LogText "run_wtf.log"
    Check "${who}: five empty answer rows - no request is sent" (@(Get-Gen).Count -eq 0) (Get-GenTests)
    Check "${who}: ... so the run is not refused as NO USABLE ROWS for ever" ($log -notmatch "NO USABLE ROWS") $log
    Check "${who}: ... ALL DONE, with all five named as empty answers" (($log -match ("ALL DONE wtf " + [regex]::Escape($c.model))) -and ($log -match "EMPTY ANSWER !! .* - 5 answered cell\(s\)")) $log
    # text without a token count is an answer in full; tokens without text is an empty one
    Clear-Bench; Reset-Mock
    foreach ($id in $WTF_IDS) { Add-Row "results_new.jsonl" (New-Row "new" $c.model $id $true 900 "an answer") }
    Add-Row "results_new.jsonl" (New-Row "new" $c.model "wtf_b_window" $true $null "1111111111")
    Add-Row "results_new.jsonl" (New-Row "new" $c.model "wtf_c_descents" $true 1 "")
    Invoke-Runner $c.runner $c.p
    Check "${who}: cells that also have a full answer row are not called empty" ((Get-LogText "run_wtf.log") -notmatch "EMPTY ANSWER") (Get-LogText "run_wtf.log")
    Clear-Bench; Reset-Mock
    foreach ($id in @("wtf_a_mincut", "wtf_d_adjswap", "wtf_e_evenrows")) { Add-Row "results_new.jsonl" (New-Row "new" $c.model $id $true 900 "an answer") }
    Add-Row "results_new.jsonl" (New-Row "new" $c.model "wtf_b_window" $true $null "1111111111")
    Add-Row "results_new.jsonl" (New-Row "new" $c.model "wtf_c_descents" $true 1 "")
    Invoke-Runner $c.runner $c.p
    $log = Get-LogText "run_wtf.log"
    Check "${who}: text without a token count is an answer; tokens without text is an empty one" (($log -match "EMPTY ANSWER !! .* - 1 answered cell\(s\).*: wtf_c_descents ") -and ($log -notmatch "PARTIAL ROWS") -and (@(Get-Gen).Count -eq 0)) $log
    # text next to a token count of 0: since 2026-12-06 scoring.py takes that for an answer the engine aborted
    # (unfinished), not for "no answer" - so the runner must not call it an empty answer either
    Clear-Bench; Reset-Mock
    foreach ($id in @("wtf_a_mincut", "wtf_c_descents", "wtf_d_adjswap", "wtf_e_evenrows")) { Add-Row "results_new.jsonl" (New-Row "new" $c.model $id $true 900 "an answer") }
    Add-Row "results_new.jsonl" (New-Row "new" $c.model "wtf_b_window" $true 0 "text that ends in 1111111111")
    Invoke-Runner $c.runner $c.p
    $log = Get-LogText "run_wtf.log"
    Check "${who}: text next to eval_count 0 is not called an empty answer (scoring.py grades it as an aborted answer)" (($log -notmatch "EMPTY ANSWER") -and ($log -notmatch "PARTIAL ROWS") -and (@(Get-Gen).Count -eq 0) -and ($log -match "ALL DONE wtf")) $log
  }
}

# The six runners start and stop model servers through repro_meta.ps1 (placement, row meta). A missing or
# older copy must stop them BEFORE the stand is touched - the rule the base runners have had since v2.
# (For one day, 2026-12-05, three of them carried on with a minimal meta instead; that predates the
# placement logic living in that file.)
Scenario "wtf / retrunc: a missing or older repro_meta.ps1 is refused before the stand is touched (integration)" {
  $rm = Join-Path $bench "repro_meta.ps1"; $off = $rm + ".off"
  if (-not (Test-Path -LiteralPath $rm)) { Check "repro_meta.ps1 is in the sandbox to begin with" $false; return }
  $cases = @(
    @{ name = "bench_wtf.ps1"; p = @{ Model = "m-a:q4" }; log = "run_wtf.log"; res = "results_new.jsonl"; seed = { } },
    @{ name = "bench_lcpp_wtf.ps1"; p = @{ Model = "Lcpp-Model"; Gguf = $GGUF }; log = "run_wtf.log"; res = "results_new.jsonl"; seed = { } },
    @{ name = "runbench_retrunc.ps1"; p = @{ All = $true }; log = "run_retrunc.log"; res = "results_reason3.jsonl"; seed = { Add-Row "results_reason3.jsonl" (New-Row "reason3" "m-a:q4" "t01" $true 20000 "cut off" @{ num_predict = 20000 }) } },
    @{ name = "retrunc_coding.ps1"; p = @{ Model = "m-a:q4" }; log = "run_new.log"; res = "results_new.jsonl"; seed = { Add-Row "results_new.jsonl" (New-Row "new" "m-a:q4" "t01_a" $true 20000 "cut off" @{ num_predict = 20000 }) } },
    @{ name = "retrunc_lcpp.ps1"; p = @{ Model = "Lcpp-Model"; Gguf = $GGUF }; log = "run_retrunc.log"; res = "results_reason3.jsonl"; seed = { Add-Row "results_reason3.jsonl" (New-Row "reason3" "Lcpp-Model" "t01" $true 20000 "cut off" @{ num_predict = 20000 }) } },
    @{ name = "retrunc_lcpp_coding.ps1"; p = @{ Model = "Lcpp-Model"; Gguf = $GGUF }; log = "run_new.log"; res = "results_new.jsonl"; seed = { Add-Row "results_new.jsonl" (New-Row "new" "Lcpp-Model" "t01_a" $true 20000 "cut off" @{ num_predict = 20000 }) } }
  )
  $keep = [IO.File]::ReadAllText($rm)
  [IO.File]::Move($rm, $off)
  try {
    foreach ($kind in @("missing", "version 3", "version 4", "version 5", "version 6", "version 7", "version 8")) {
      # "version 3" is the copy the first workflow staged: it has Repro-Meta but none of the placement functions.
      # "version 4" is the copy staged before the second external review: no sampler record, no layout check,
      # and a row cut by the engine could store eval_count 0.
      # "version 5" is the copy staged after that review, before its repair: the layout check looked at one
      # model's cells only, and it knows neither Get-BenchResumeRefusal nor where a sampled run's rows go.
      # "version 6" is the copy deployed on 2026-12-06 (the one on the GPU box until the set is copied
      # again): it has no Add-BenchStamp, so a runner of this set next to it would write rows without
      # the stamp - or, for the three runners that call it directly, fail on every cell.
      # "version 7" is the library as it stood on the workstation for a few hours on 2026-12-07, before
      # the label check (Get-BenchLabelCheck). These six runners call nothing that version lacks; they
      # refuse it because the set has ONE library version and every runner of it asks for that one.
      # "version 8" is the library of the repair of 2026-12-07 (the label check), before the integration
      # pass of the same day: it has no Split-BenchAnnulled, so a WTF runner of this set next to it could
      # not tell which task is annulled, and no Get-BenchHost, so every row would be without a host.
      if ($kind -ne "missing") { [IO.File]::WriteAllText($rm, ([regex]::Replace($keep, '(?m)^\$script:ReproMetaVersion\s*=\s*\d+', ('$$script:ReproMetaVersion     = ' + $kind.Substring(8))))) }
      foreach ($c in $cases) {
        Clear-Bench; Reset-Mock; & $c.seed
        $rowsBefore = @(Get-Rows $c.res).Count
        Invoke-Runner $c.name $c.p
        Check "$($c.name), repro_meta.ps1 ${kind}: nothing started, nothing killed, no request" (($global:AuxMock.starts.Count -eq 0) -and ($global:AuxMock.kills -eq 0) -and (@(Get-Gen).Count -eq 0)) ("starts {0} kills {1} gen {2}" -f $global:AuxMock.starts.Count, $global:AuxMock.kills, @(Get-Gen).Count)
        Check "$($c.name), repro_meta.ps1 ${kind}: no row written, and no ALL DONE" ((@(Get-Rows $c.res).Count -eq $rowsBefore) -and ((Get-LogText $c.log) -notmatch "ALL DONE"))
        Check "$($c.name), repro_meta.ps1 ${kind}: the log says why" ((Get-LogText $c.log) -match "REPRO_META_STALE") (Get-LogText $c.log)
      }
    }
  } finally { if (Test-Path -LiteralPath $rm) { [IO.File]::Delete($rm) }; [IO.File]::Move($off, $rm) }
  Check "the real repro_meta.ps1 is back in the sandbox" ([IO.File]::ReadAllText($rm) -eq $keep)
}

Scenario "wtf: the envelope sent and recorded by the Ollama runner" {
  Clear-Bench; Reset-Mock
  $global:AuxMock.reply["wtf_b_window"] = [pscustomobject]@{ response = ""; thinking = "all of it went to thinking"; done_reason = "length"; eval_count = 100000 }
  Invoke-Runner "bench_wtf.ps1" @{ Model = "m-a:q4" }
  $g = @(Get-Gen)
  Check "five requests" ($g.Count -eq 5)
  Check "num_predict 100000 on every request" (@($g | Where-Object { $_.budget -eq 100000 }).Count -eq 5) (($g | ForEach-Object { $_.budget }) -join ",")
  Check "num_ctx 150000 on every request" (@($g | Where-Object { $_.ctx -eq 150000 }).Count -eq 5)
  Check "timeout 2400 s on every request" (@($g | Where-Object { $_.timeout -eq 2400 }).Count -eq 5) (($g | ForEach-Object { $_.timeout }) -join ",")
  Check "temperature 0.2" ($g[0].body.options.temperature -eq 0.2)
  $rows = @(Get-Rows "results_new.jsonl")
  Check "rows: tier new, meta records budget, context and timeout" (@($rows | Where-Object { $_.tier -eq "new" -and $_.meta.num_predict -eq 100000 -and $_.meta.num_ctx -eq 150000 -and $_.meta.timeout_s -eq 2400 }).Count -eq 5)
  Check "rows carry the engine version from repro_meta" ($rows[0].meta.ollama -eq "0.99.0")
  $b = @($rows | Where-Object { $_.test_id -eq "wtf_b_window" })[0]
  Check ".thinking fallback kept: an empty .response is replaced by .thinking" ($b.response -eq "all of it went to thinking")
  Check "a reply without durations is still an answer row" (($b.ok_http -eq $true) -and ($b.eval_count -eq 100000) -and ($b.tok_s -eq 0))
  Check "done_reason recorded" ($b.meta.done_reason -eq "length")
  $script:wtfOllama = @{ budget = $g[0].budget; timeout = $g[0].timeout; ctx = $g[0].ctx; meta = $rows[0].meta }
}

# =================================================================================== WTF (llama.cpp)
Scenario "wtf-lcpp: the envelope sent and recorded by the llama.cpp runner" {
  Clear-Bench; Reset-Mock
  Invoke-Runner "bench_lcpp_wtf.ps1" @{ Model = "Lcpp-Model"; Gguf = $GGUF }
  $g = @(Get-Gen)
  Check "five requests" ($g.Count -eq 5)
  Check "max_tokens 100000 on every request" (@($g | Where-Object { $_.budget -eq 100000 }).Count -eq 5)
  Check "timeout 2400 s on every request" (@($g | Where-Object { $_.timeout -eq 2400 }).Count -eq 5) (($g | ForEach-Object { $_.timeout }) -join ",")
  $st = @($global:AuxMock.starts)
  $ix = [array]::IndexOf($st[0].args, "--ctx-size")
  Check "llama-server started with --ctx-size 150000" (($st.Count -ge 1) -and ($ix -ge 0) -and ($st[0].args[$ix + 1] -eq "150000"))
  $rows = @(Get-Rows "results_new.jsonl")
  Check "rows: meta records budget, context and timeout" (@($rows | Where-Object { $_.tier -eq "new" -and $_.meta.num_predict -eq 100000 -and $_.meta.num_ctx -eq 150000 -and $_.meta.timeout_s -eq 2400 -and $_.meta.engine -eq "llama.cpp" }).Count -eq 5)
  Check "ALL DONE is logged" ((Get-LogText "run_wtf.log") -match "ALL DONE wtf Lcpp-Model")
  $script:wtfLcpp = @{ budget = $g[0].budget; timeout = $g[0].timeout; meta = $rows[0].meta }
}

Scenario "wtf: both engines use the same envelope (audit #13)" {
  $a = $script:wtfOllama; $b = $script:wtfLcpp
  Check "both runners produced a request" (($null -ne $a) -and ($null -ne $b))
  if ($a -and $b) {
    Check "same token budget" ($a.budget -eq $b.budget) ("{0} vs {1}" -f $a.budget, $b.budget)
    Check "same timeout" ($a.timeout -eq $b.timeout) ("{0} vs {1}" -f $a.timeout, $b.timeout)
    Check "same budget in meta" ($a.meta.num_predict -eq $b.meta.num_predict)
    Check "same context in meta" ($a.meta.num_ctx -eq $b.meta.num_ctx)
    Check "same timeout in meta" (($null -ne $a.meta.timeout_s) -and ($a.meta.timeout_s -eq $b.meta.timeout_s))
  }
}

Scenario "wtf-lcpp: every call fails -> NO USABLE ROWS, no ALL DONE; the next run tries again" {
  Clear-Bench; Reset-Mock
  foreach ($i in 1..8) { Add-Row "results_new.jsonl" (New-Row "new" "Lcpp-Model" ("base_" + $i) $true 900 "code") }
  $global:AuxMock.failTests = $WTF_IDS
  Invoke-Runner "bench_lcpp_wtf.ps1" @{ Model = "Lcpp-Model"; Gguf = $GGUF }
  $log = Get-LogText "run_wtf.log"
  Check "NO USABLE ROWS is logged" ($log -match "NO USABLE ROWS !! bench_lcpp_wtf Lcpp-Model")
  Check "ALL DONE is NOT logged" ($log -notmatch "ALL DONE wtf")
  Reset-Mock
  $global:AuxMock.reply["wtf_b_window"] = [pscustomobject]@{ usage = [pscustomobject]@{ completion_tokens = 5 } }   # a reply without choices
  Invoke-Runner "bench_lcpp_wtf.ps1" @{ Model = "Lcpp-Model"; Gguf = $GGUF }
  Check "the next invocation runs all five cells again" (@(Get-Gen).Count -eq 5)
  $rows = @(Get-Rows "results_new.jsonl" | Where-Object { $_.test_id -like "wtf_*" })
  $b = @($rows | Where-Object { $_.test_id -eq "wtf_b_window" } | Select-Object -Last 1)[0]
  Check "a reply without choices is an error row, not the previous cell's answer" (($b.ok_http -eq $false) -and ($b.response -like "ERROR:*") -and ($b.response -notmatch "ANSWER")) ([string]$b.response)
  $log = Get-LogText "run_wtf.log"
  Check "PARTIAL ROWS 4/5 and ALL DONE" (($log -match "PARTIAL ROWS !! bench_lcpp_wtf Lcpp-Model - 4/5 usable") -and ($log -match "ALL DONE wtf Lcpp-Model"))
}

# ============================================================================ reasoning retry sweep
$NP20 = @{ num_predict = 20000; num_ctx = 24576 }

Scenario "retrunc-reason: only cells cut at the budget they ran under are retried (Error #4)" {
  Clear-Bench; Reset-Mock
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "m-a:q4" "t01" $true 20000 "cut off mid-thought" $NP20)
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "m-a:q4" "t02" $true 19918 "Final answer: 348" $NP20)          # finished by itself just under the cap
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "m-a:q4" "t03" $true 20000 "cut off, row older than meta")
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "m-a:q4" "t04" $true 5000 "Final answer: 1" $NP20)
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "m-a:q4" "t05" $false 0 $TIMEOUT_TEXT $NP20)
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "m-b:q4" "t01" $true 16000 "cut at a smaller budget" @{ num_predict = 16000 })
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "m-b:q4" "t02" $true 20000 "finished inside a larger budget" @{ num_predict = 60000 })
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "m-b:q4" "t99_unknown" $true 20000 "a test that no longer exists" $NP20)
  Invoke-Runner "runbench_retrunc.ps1" @{ All = $true }
  Check "retried: exactly the three capped cells" ((Get-GenKeys) -eq "m-a:q4|t01 m-a:q4|t03 m-b:q4|t01") (Get-GenKeys)
  $log = Get-LogText "run_retrunc.log"
  Check "ALL DONE retrunc is logged" ($log -match "ALL DONE retrunc")
  Check "the log says the retry is informational, and names no version of the scoring rules" (($log -match "informational: scoring\.py scores a cell on its base attempt, retry rows do not change a score") -and ($log -notmatch "(?i)protocol v\d"))
}

Scenario "retrunc-reason: a failed retry is tried again every time; -MaxTries is an opt-in bound" {
  Clear-Bench; Reset-Mock
  foreach ($id in @("t01", "t03", "t07")) { Add-Row "results_reason3.jsonl" (New-Row "reason3" "m-a:q4" $id $true 20000 "cut off" $NP20) }
  Add-Row "results_reason3.jsonl" (New-Row "reason3_big" "m-a:q4" "t01" $true 30000 "Final answer: 5")
  Add-Row "results_reason3.jsonl" (New-Row "reason3_big" "m-a:q4" "t03" $false 0 $TIMEOUT_TEXT)
  Add-Row "results_reason3.jsonl" (New-Row "reason3_big" "m-a:q4" "t07" $false 0 $TIMEOUT_TEXT)
  Add-Row "results_reason3.jsonl" (New-Row "reason3_big" "m-a:q4" "t07" $false 0 $TIMEOUT_TEXT)
  $global:AuxMock.failTests = @("t03", "t07")
  Invoke-Runner "runbench_retrunc.ps1" @{ MaxTries = 2; All = $true }
  Check "-MaxTries 2: only the cell with one failed retry is run" ((Get-GenKeys) -eq "m-a:q4|t03") (Get-GenKeys)
  Check "-MaxTries 2: the cell left alone is named in the log" ((Get-LogText "run_retrunc.log") -match "not retried again after 2 failed attempts.*m-a:q4\|t07")
  # by default nothing is ever given up: t03 has failed twice by now, t07 twice before
  Reset-Mock
  Invoke-Runner "runbench_retrunc.ps1" @{ All = $true }
  Check "default: cells whose retries timed out twice are run again (a timeout never marks a cell done)" ((Get-GenKeys) -eq "m-a:q4|t03 m-a:q4|t07") (Get-GenKeys)
  Check "default: nothing is reported as left alone" ((Get-LogText "run_retrunc.log") -notmatch "(?s)not retried again.*not retried again")
  Reset-Mock
  Invoke-Runner "runbench_retrunc.ps1" @{ All = $true }
  Check "once answered, they are not run again" (@(Get-Gen).Count -eq 0) (Get-GenKeys)
}

Scenario "retrunc-reason: .thinking fallback, final-answer extraction and provenance on every row (audit #13)" {
  Clear-Bench; Reset-Mock
  foreach ($id in @("t01", "t02", "t03", "t04")) { Add-Row "results_reason3.jsonl" (New-Row "reason3" "m-a:q4" $id $true 20000 "cut off" $NP20) }
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "fam:27b-q8_0" "t01" $true 20000 "cut off" $NP20)
  $global:AuxMock.reply["t01"] = [pscustomobject]@{ response = ""; thinking = "long reasoning. Final answer: 42"; done_reason = "stop"; eval_count = 30000; eval_duration = 600000000000; total_duration = 601000000000 }
  $global:AuxMock.reply["t02"] = [pscustomobject]@{ response = "chain of thought with a draft Final answer: 9 </think>`nFinal answer: 7"; thinking = $null; done_reason = "stop"; eval_count = 25000; eval_duration = 500000000000; total_duration = 501000000000 }
  $global:AuxMock.failTests = @("t04")
  Invoke-Runner "runbench_retrunc.ps1" @{ All = $true }
  $big = @(Get-Rows "results_reason3.jsonl" | Where-Object { $_.tier -eq "reason3_big" })
  Check "five retry rows" ($big.Count -eq 5) ([string]$big.Count)
  $a = @($big | Where-Object { $_.model -eq "m-a:q4" })
  $r1 = @($a | Where-Object { $_.test_id -eq "t01" })[0]; $r2 = @($a | Where-Object { $_.test_id -eq "t02" })[0]
  $r3 = @($a | Where-Object { $_.test_id -eq "t03" })[0]; $r4 = @($a | Where-Object { $_.test_id -eq "t04" })[0]
  Check ".thinking fallback: an empty .response is replaced by .thinking" ($r1.response -eq "long reasoning. Final answer: 42") ([string]$r1.response)
  Check "... and the row says where the text came from" ($r1.meta.answer_field -eq "thinking")
  Check "an ordinary answer carries no answer_field" ($null -eq $r3.meta.answer_field)
  Check "final answer: the tail after a bare </think> is stored" ($r2.response -eq "Final answer: 7") ([string]$r2.response)
  Check "every row has meta, the failed call included" (@($big | Where-Object { $null -ne $_.meta }).Count -eq 5)
  Check "meta: budget = num_ctx - 4096, as sent" (($r3.meta.num_ctx -eq 49152) -and ($r3.meta.num_predict -eq 45056) -and ($r3.num_ctx -eq 49152))
  $g = @(Get-Gen | Where-Object { $_.model -eq "m-a:q4" -and $_.test -eq "t03" })[0]
  Check "request: the same budget, context and timeout" (($g.budget -eq 45056) -and ($g.ctx -eq 49152) -and ($g.timeout -eq 2400))
  Check "meta: engine version, timestamp, retrunc flag, timeout" (($r3.meta.ollama -eq "0.99.0") -and $r3.meta.ts -and ($r3.meta.retrunc -eq $true) -and ($r3.meta.timeout_s -eq 2400))
  Check "the failed call is an error row with the same provenance" (($r4.ok_http -eq $false) -and ($r4.response -like "ERROR:*") -and ($r4.meta.num_predict -eq 45056) -and ($r4.meta.retrunc -eq $true))
  $q8 = @($big | Where-Object { $_.model -eq "fam:27b-q8_0" })[0]
  Check "a q8_0 model keeps its smaller context: 28672 / 24576" (($q8.meta.num_ctx -eq 28672) -and ($q8.meta.num_predict -eq 24576))
}

Scenario "retrunc-reason: -Only is a substring filter, -Exact makes it one model" {
  Clear-Bench; Reset-Mock
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "fam:27b" "t01" $true 20000 "cut off" $NP20)
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "fam:27b-q8_0" "t01" $true 20000 "cut off" $NP20)
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "m-a:q4" "t01" $true 20000 "cut off" $NP20)
  Invoke-Runner "runbench_retrunc.ps1" @{ Only = "fam:27b"; Exact = $true }
  Check "-Only fam:27b -Exact: that model alone" ((Get-GenKeys) -eq "fam:27b|t01") (Get-GenKeys)
  Clear-Bench; Reset-Mock
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "fam:27b" "t01" $true 20000 "cut off" $NP20)
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "fam:27b-q8_0" "t01" $true 20000 "cut off" $NP20)
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "m-a:q4" "t01" $true 20000 "cut off" $NP20)
  Invoke-Runner "runbench_retrunc.ps1" @{ Only = "fam:27b" }
  Check "-Only fam:27b: every tag containing it, as before" ((Get-GenKeys) -eq "fam:27b-q8_0|t01 fam:27b|t01") (Get-GenKeys)
}

# ============================================================================== coding retry, Ollama
Scenario "retrunc-coding: selection by the row's own budget, resume by answer (Error #4)" {
  Clear-Bench; Reset-Mock
  Add-Row "results_new.jsonl" (New-Row "new" "m-a:q4" "t01_a" $true 20000 "cut off" $NP20)
  Add-Row "results_new.jsonl" (New-Row "new" "m-a:q4" "t02_b" $true 19994 "a complete answer" $NP20)                 # Qwen4 t27: stopped by itself
  Add-Row "results_new.jsonl" (New-Row "new" "m-a:q4" "t03_c" $true 20000 "cut off, row older than meta")
  Add-Row "results_new.jsonl" (New-Row "new" "m-a:q4" "t_longctx_early" $true 20000 "cut off" $NP20)
  Add-Row "results_new.jsonl" (New-Row "new" "m-a:q4" "wtf_a_mincut" $true 100000 "WTF rows are not this runner's" @{ num_predict = 100000 })
  Add-Row "results_new.jsonl" (New-Row "new" "m-b:q4" "t01_a" $true 20000 "another model" $NP20)
  Add-Row "results_new.jsonl" (New-Row "new_big" "m-a:q4" "t03_c" $true 31000 "an answer at the bigger budget" @{ num_predict = 60000 })
  Add-Row "results_new.jsonl" (New-Row "new_big" "m-a:q4" "t_longctx_early" $false 0 $TIMEOUT_TEXT @{ num_predict = 60000 })
  Invoke-Runner "retrunc_coding.ps1" @{ Model = "m-a:q4" }
  Check "retried: the capped cell and the cell whose retry failed" ((Get-GenTests) -eq "t01_a t_longctx_early") (Get-GenTests)
  $g = @(Get-Gen)
  Check "request: num_predict 60000, num_ctx 131072, timeout 7200" (@($g | Where-Object { $_.budget -eq 60000 -and $_.ctx -eq 131072 -and $_.timeout -eq 7200 }).Count -eq 2)
  $new = @(Get-Rows "results_new.jsonl" | Select-Object -Last 2)
  Check "rows: tier new_big, meta records budget, timeout and the retrunc flag" (@($new | Where-Object { $_.tier -eq "new_big" -and $_.ok_http -eq $true -and $_.meta.num_predict -eq 60000 -and $_.meta.timeout_s -eq 7200 -and $_.meta.retrunc -eq $true }).Count -eq 2)
  Check "ALL DONE is logged" ((Get-LogText "run_new.log") -match "ALL DONE retrunc-coding m-a:q4")
  Reset-Mock
  Invoke-Runner "retrunc_coding.ps1" @{ Model = "m-a:q4" }
  Check "second invocation: nothing left, no request, no server start" ((@(Get-Gen).Count -eq 0) -and ($global:AuxMock.starts.Count -eq 0) -and (($script:lastOut -join " ") -match "NOTHING_TO_RETRUNC"))
  Reset-Mock
  Invoke-Runner "retrunc_coding.ps1" @{ Model = "m-a:q4"; Only = "t02_b,t03_c" }
  Check "-Only still re-runs the listed cells regardless" ((Get-GenTests) -eq "t02_b t03_c") (Get-GenTests)
}

# =========================================================================== coding retry, llama.cpp
Scenario "retrunc-lcpp-coding: selection by the row's own budget, resume by answer (Error #4)" {
  Clear-Bench; Reset-Mock
  Add-Row "results_new.jsonl" (New-Row "new" "Lcpp-Model" "t01_a" $true 20000 "cut off" $NP20)
  Add-Row "results_new.jsonl" (New-Row "new" "Lcpp-Model" "t02_b" $true 19994 "a complete answer" $NP20)
  Add-Row "results_new.jsonl" (New-Row "new" "Lcpp-Model" "t03_c" $true 20000 "cut off" $NP20)
  Add-Row "results_new.jsonl" (New-Row "new" "Lcpp-Model" "t_longctx_early" $true 20000 "cut off" $NP20)
  Add-Row "results_new.jsonl" (New-Row "new_big" "Lcpp-Model" "t03_c" $true 31000 "an answer at the bigger budget" @{ num_predict = 60000 })
  Add-Row "results_new.jsonl" (New-Row "new_big" "Lcpp-Model" "t_longctx_early" $false 0 $TIMEOUT_TEXT @{ num_predict = 60000 })
  Invoke-Runner "retrunc_lcpp_coding.ps1" @{ Model = "Lcpp-Model"; Gguf = $GGUF }
  Check "retried: the capped cell and the cell whose retry failed" ((Get-GenTests) -eq "t01_a t_longctx_early") (Get-GenTests)
  $g = @(Get-Gen)
  Check "request: max_tokens 60000, timeout 7200" (@($g | Where-Object { $_.budget -eq 60000 -and $_.timeout -eq 7200 }).Count -eq 2)
  $new = @(Get-Rows "results_new.jsonl" | Select-Object -Last 2)
  Check "rows: tier new_big, meta records budget, timeout and the retrunc flag" (@($new | Where-Object { $_.tier -eq "new_big" -and $_.ok_http -eq $true -and $_.meta.num_predict -eq 60000 -and $_.meta.timeout_s -eq 7200 -and $_.meta.retrunc -eq $true }).Count -eq 2)
  Check "ALL DONE is logged" ((Get-LogText "run_new.log") -match "ALL DONE retrunc-coding Lcpp-Model")
}

# ======================================================================== reasoning retry, llama.cpp
Scenario "retrunc-lcpp: selection by the row's own budget, resume by answer (Error #4)" {
  Clear-Bench; Reset-Mock
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "Lcpp-Model" "t01" $true 20000 "cut off" $NP20)
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "Lcpp-Model" "t02" $true 19950 "Final answer: 3" $NP20)
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "Lcpp-Model" "t03" $true 20000 "cut off" $NP20)
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "Lcpp-Model" "t04" $true 20000 "cut off" $NP20)
  Add-Row "results_reason3.jsonl" (New-Row "reason3_big" "Lcpp-Model" "t03" $true 30000 "Final answer: 5" @{ num_predict = 45000 })
  Add-Row "results_reason3.jsonl" (New-Row "reason3_big" "Lcpp-Model" "t04" $false 0 $TIMEOUT_TEXT @{ num_predict = 45000 })
  Invoke-Runner "retrunc_lcpp.ps1" @{ Model = "Lcpp-Model"; Gguf = $GGUF }
  Check "retried: the capped cell and the cell whose retry failed" ((Get-GenTests) -eq "t01 t04") (Get-GenTests)
  $g = @(Get-Gen)
  Check "request: max_tokens 45000, timeout 3600" (@($g | Where-Object { $_.budget -eq 45000 -and $_.timeout -eq 3600 }).Count -eq 2)
  $new = @(Get-Rows "results_reason3.jsonl" | Select-Object -Last 2)
  Check "rows: tier reason3_big, meta records budget, timeout and the retrunc flag" (@($new | Where-Object { $_.tier -eq "reason3_big" -and $_.ok_http -eq $true -and $_.meta.num_predict -eq 45000 -and $_.meta.timeout_s -eq 3600 -and $_.meta.retrunc -eq $true }).Count -eq 2)
  Check "ALL DONE retrunc is logged" ((Get-LogText "run_retrunc.log") -match "ALL DONE retrunc")
}

# ================================================================ rows without a tier (all four)
Scenario "retrunc: a base row that has no tier field is a base row; a row of a foreign tier is not (review)" {
  # the row as a runner older than the tier field would have written it
  function New-TierlessRow([string]$model, [string]$test) { $r = New-Row "x" $model $test $true 20000 "cut off" $NP20; $r.Remove("tier"); return $r }
  Clear-Bench; Reset-Mock
  Add-Row "results_new.jsonl" (New-TierlessRow "m-a:q4" "t01_a")
  Add-Row "results_new.jsonl" (New-Row "text" "m-a:q4" "t02_b" $true 20000 "a row of another suite's tier" $NP20)
  Invoke-Runner "retrunc_coding.ps1" @{ Model = "m-a:q4" }
  Check "retrunc_coding.ps1: the capped row without a tier is retried, the foreign tier is not" ((Get-GenTests) -eq "t01_a") (Get-GenTests)
  Clear-Bench; Reset-Mock
  Add-Row "results_new.jsonl" (New-TierlessRow "Lcpp-Model" "t01_a")
  Add-Row "results_new.jsonl" (New-Row "text" "Lcpp-Model" "t02_b" $true 20000 "a row of another suite's tier" $NP20)
  Invoke-Runner "retrunc_lcpp_coding.ps1" @{ Model = "Lcpp-Model"; Gguf = $GGUF }
  Check "retrunc_lcpp_coding.ps1: the same" ((Get-GenTests) -eq "t01_a") (Get-GenTests)
  Clear-Bench; Reset-Mock
  Add-Row "results_reason3.jsonl" (New-TierlessRow "m-a:q4" "t01")
  Add-Row "results_reason3.jsonl" (New-Row "text" "m-a:q4" "t02" $true 20000 "a row of another suite's tier" $NP20)
  Invoke-Runner "runbench_retrunc.ps1" @{ All = $true }
  Check "runbench_retrunc.ps1: the same" ((Get-GenKeys) -eq "m-a:q4|t01") (Get-GenKeys)
  Clear-Bench; Reset-Mock
  Add-Row "results_reason3.jsonl" (New-TierlessRow "Lcpp-Model" "t01")
  Add-Row "results_reason3.jsonl" (New-Row "text" "Lcpp-Model" "t02" $true 20000 "a row of another suite's tier" $NP20)
  Invoke-Runner "retrunc_lcpp.ps1" @{ Model = "Lcpp-Model"; Gguf = $GGUF }
  Check "retrunc_lcpp.ps1: the same" ((Get-GenTests) -eq "t01") (Get-GenTests)
}

# ================================================================== integration pass of 2026-12-06
# One placement logic for every runner. Until then the WTF and retry runners pinned both cards (or took
# -Devices literally with "0,1" as default) while the base runners could pick the 32 GB card alone, so
# the same model's tok/s was not comparable between its base, WTF and retry rows.
function New-CappedSeed([string]$file, [string]$tier, [string]$model, $ids) { foreach ($id in $ids) { Add-Row $file (New-Row $tier $model $id $true 20000 "cut off" $NP20) } }
$RCOD = @("t01_a", "t02_b", "t03_c", "t_longctx_early")
$RCODS = @($RCOD | Sort-Object)     # the coding retry runners work through their cells in sorted order
$RREA = @("t01", "t02", "t03", "t04")
$AUXR = @(
  @{ name = "bench_wtf.ps1";           eng = "ollama"; model = "m-a:q4";     p = @{ Model = "m-a:q4" };                     res = "results_new.jsonl";     log = "run_wtf.log";     tier = "new";         ids = $WTF_IDS; seed = { } },
  @{ name = "runbench_retrunc.ps1";    eng = "ollama"; model = "m-a:q4";     p = @{ Only = "m-a:q4"; Exact = $true };       res = "results_reason3.jsonl"; log = "run_retrunc.log"; tier = "reason3_big"; ids = $RREA;    seed = { New-CappedSeed "results_reason3.jsonl" "reason3" "m-a:q4" $RREA } },
  @{ name = "retrunc_coding.ps1";      eng = "ollama"; model = "m-a:q4";     p = @{ Model = "m-a:q4" };                     res = "results_new.jsonl";     log = "run_new.log";     tier = "new_big";     ids = $RCODS;   seed = { New-CappedSeed "results_new.jsonl" "new" "m-a:q4" $RCOD } },
  @{ name = "bench_lcpp_wtf.ps1";      eng = "lcpp";   model = "Lcpp-Model"; p = @{ Model = "Lcpp-Model"; Gguf = $GGUF };   res = "results_new.jsonl";     log = "run_wtf.log";     tier = "new";         ids = $WTF_IDS; seed = { } },
  @{ name = "retrunc_lcpp.ps1";        eng = "lcpp";   model = "Lcpp-Model"; p = @{ Model = "Lcpp-Model"; Gguf = $GGUF };   res = "results_reason3.jsonl"; log = "run_retrunc.log"; tier = "reason3_big"; ids = $RREA;    seed = { New-CappedSeed "results_reason3.jsonl" "reason3" "Lcpp-Model" $RREA } },
  @{ name = "retrunc_lcpp_coding.ps1"; eng = "lcpp";   model = "Lcpp-Model"; p = @{ Model = "Lcpp-Model"; Gguf = $GGUF };   res = "results_new.jsonl";     log = "run_new.log";     tier = "new_big";     ids = $RCODS;   seed = { New-CappedSeed "results_new.jsonl" "new" "Lcpp-Model" $RCOD } }
)
# the rows a runner of that table wrote in this scenario, in the order it wrote them
function Get-NewRows($c) { return @(Get-Rows $c.res | Where-Object { $_.tier -eq $c.tier -and $_.model -eq $c.model -and ($c.ids -contains $_.test_id) -and ($null -ne $_.meta) -and ($null -ne $_.meta.protocol_version) }) }
function Get-StartCvds { return ((@($global:AuxMock.starts | ForEach-Object { $_.cvd })) -join " ") }
function Get-Disc { $p = Join-Path $bench "discarded_attempts.jsonl"; $o = @(); if (Test-Path -LiteralPath $p) { foreach ($ln in (Get-Content -LiteralPath $p -Encoding UTF8)) { if ($ln.Trim()) { $o += ($ln | ConvertFrom-Json) } } }; return $o }
function Clear-Side { foreach ($n in @("discarded_attempts.jsonl", "device_overrides.json")) { $p = Join-Path $bench $n; if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force } } }
$OK_GEN  = { param($n) [pscustomobject]@{ response = "ANSWER $n"; thinking = $null; done_reason = "stop"; eval_count = 100; eval_duration = 2000000000; total_duration = 3000000000 } }
$OK_CHAT = { param($n) [pscustomobject]@{ choices = @([pscustomobject]@{ finish_reason = "stop"; message = [pscustomobject]@{ content = "ANSWER $n"; reasoning_content = $null } }); usage = [pscustomobject]@{ completion_tokens = 100; prompt_tokens = 50 }; timings = [pscustomobject]@{ predicted_per_second = 50.04; prompt_ms = 1000; predicted_ms = 2000 } } }
$global:OkGen = $OK_GEN; $global:OkChat = $OK_CHAT

Scenario "placement: the WTF and retry runners decide the devices like the base runners and record them in every row (integration)" {
  foreach ($c in $AUXR) {
    $who = $c.name; $n = $c.ids.Count
    # (a) the default is auto; the model fits the 32 GB card
    Clear-Bench; Clear-Side; Reset-Mock; & $c.seed
    Invoke-Runner $c.name $c.p
    $rows = Get-NewRows $c
    Check "$who auto: one row per cell" ($rows.Count -eq $n) ([string]$rows.Count)
    # Third external review, finding 3: the stamp is the name of the runner set, under the key that says
    # so and under the key it always had, with the version of the shared library next to it.
    Check "${who}: every row carries the stamp of the runner set - meta.runner_set = meta.protocol_version = 'v2', meta.runner_lib = 10" (@($rows | Where-Object { $_.meta.runner_set -ceq "v2" -and $_.meta.protocol_version -ceq "v2" -and $_.meta.runner_lib -eq 10 }).Count -eq $n) (($rows | Select-Object -First 1 | ForEach-Object { "{0} / {1} / {2}" -f $_.meta.runner_set, $_.meta.protocol_version, $_.meta.runner_lib }))
    Check "$who auto, a model that fits one card: every row ran on the 32 GB card alone and says what was asked, what was used and what was measured" (@($rows | Where-Object { $_.meta.devices -eq "1" -and $_.meta.devices_requested -eq "auto" -and $_.meta.gpus -eq "RTX5090-32G" -and $_.meta.vram_idle -eq "0, 524 | 1, 2212" -and $_.meta.vram_after_load -eq "0, 524 | 1, 19212" }).Count -eq $n) (($rows | Select-Object -First 1 | ForEach-Object { $_.meta | ConvertTo-Json -Compress }))
    $g = @(Get-Gen)
    Check "$who auto: every request was served by a server started on that card" ($g.Count -eq $n -and @($g | Where-Object { $_.cvd -ne "1" }).Count -eq 0) ((@($g | ForEach-Object { $_.cvd })) -join " ")
    if ($c.eng -eq "ollama") {
      Check "$who auto: the share of the model on GPU is on record" (@($rows | Where-Object { $_.meta.gpu_pct -eq 100 }).Count -eq $n)
      Check "$who auto: the idle daemon left behind sees both cards" ((Get-StartCvds) -match " 0,1$") (Get-StartCvds)
      Check "$who auto: the decision is in the log" ((Get-LogText $c.log) -match "devices: 0,1 -> 1 for num_ctx \d+ \(fits the 32 GB card") (Get-LogText $c.log)
    } else {
      Check "$who auto: one server start, on the one card" ((Get-StartCvds) -eq "1") (Get-StartCvds)
      Check "$who auto: the decision is in the log" ((Get-LogText $c.log) -match "devices: requested=auto using=1 \[RTX5090-32G\] - fits the 32 GB card") (Get-LogText $c.log)
      Check "${who}: the calling shell is not left with CUDA_VISIBLE_DEVICES=1" ($env:CUDA_VISIBLE_DEVICES -eq "0,1") ([string]$env:CUDA_VISIBLE_DEVICES)
    }
    Check "$who auto: nothing was thrown away, no row claims a fallback or an override" ((@(Get-Disc).Count -eq 0) -and @($rows | Where-Object { ($null -ne $_.meta.auto_fallback) -or ($null -ne $_.meta.discarded_attempt) -or ($null -ne $_.meta.devices_override) }).Count -eq 0)
    # (b) an explicit list is taken literally
    Clear-Bench; Clear-Side; Reset-Mock; & $c.seed
    Invoke-Runner $c.name ($c.p + @{ Devices = "0,1" })
    $rows = Get-NewRows $c
    Check "$who -Devices 0,1: both cards, as this runner always ran, and the rows say so" ($rows.Count -eq $n -and @($rows | Where-Object { $_.meta.devices -eq "0,1" -and $_.meta.devices_requested -eq "0,1" -and $_.meta.gpus -eq "RTX5080-16G+RTX5090-32G" -and $_.meta.vram_after_load -eq "0, 9024 | 1, 10712" }).Count -eq $n -and @(Get-Gen | Where-Object { $_.cvd -ne "0,1" }).Count -eq 0) (($rows | Select-Object -First 1 | ForEach-Object { $_.meta | ConvertTo-Json -Compress }))
    # (c) the per-model override file
    Clear-Bench; Clear-Side; Reset-Mock; & $c.seed
    Write-Json (Join-Path $bench "device_overrides.json") @{ overrides = @(@{ models = @($c.model.ToUpper()); devices = "0,1"; why = "measured: dies on one card" }) }
    Invoke-Runner $c.name $c.p
    $rows = Get-NewRows $c
    Check "$who override: a model that fits one card runs on both, every row says why, no server was ever started on one card" ($rows.Count -eq $n -and @($rows | Where-Object { $_.meta.devices -eq "0,1" -and $_.meta.devices_requested -eq "auto" -and $_.meta.devices_override -eq "measured: dies on one card" }).Count -eq $n -and ((Get-StartCvds) -notmatch "(^| )1( |$)")) (Get-StartCvds)
    Clear-Side
    # blanks separate devices just as commas do ("0 1" must never become the device "01")
    Clear-Bench; Clear-Side; Reset-Mock; & $c.seed
    Invoke-Runner $c.name ($c.p + @{ Devices = "0 1" })
    Check "$who -Devices '0 1' means 0,1" ((Get-StartCvds) -match "^0,1( 0,1)*$" -and @(Get-NewRows $c | Where-Object { $_.meta.devices -eq "0,1" -and $_.meta.devices_requested -eq "0,1" }).Count -eq $n) (Get-StartCvds)
    # (d) a list that is not one
    Clear-Bench; Reset-Mock; & $c.seed
    Invoke-Runner $c.name ($c.p + @{ Devices = "both" })
    Check "$who -Devices both: refused before anything is touched" ($global:AuxMock.starts.Count -eq 0 -and $global:AuxMock.kills -eq 0 -and @(Get-Gen).Count -eq 0 -and ((Get-LogText $c.log) -match "BAD_DEVICES"))
  }
  # a model too big for one card at this context (Ollama reports its size once it is on the box)
  Clear-Bench; Clear-Side; Reset-Mock
  $global:AuxMock.sizes["m-a:q4"] = [long](40 * 1GB)
  Invoke-Runner "bench_wtf.ps1" @{ Model = "m-a:q4" }
  $rows = @(Get-Rows "results_new.jsonl")
  Check "bench_wtf.ps1 auto, a 40 GiB model: both cards, never restarted on one" ($rows.Count -eq 5 -and @($rows | Where-Object { $_.meta.devices -eq "0,1" -and $_.meta.devices_requested -eq "auto" }).Count -eq 5 -and ((Get-StartCvds) -eq "0,1 0,1")) (Get-StartCvds)
  # the WTF context costs 18.7 GiB of margin: a 12 GiB model fits one card for a retry at 49152 but not for WTF at 150000
  Clear-Bench; Clear-Side; Reset-Mock
  $global:AuxMock.sizes["m-a:q4"] = [long](12 * 1GB)
  Invoke-Runner "bench_wtf.ps1" @{ Model = "m-a:q4" }
  Check "bench_wtf.ps1 auto, a 12 GiB model at context 150000: both cards, and the log says why" (@(Get-Rows "results_new.jsonl" | Where-Object { $_.meta.devices -eq "0,1" }).Count -eq 5 -and ((Get-LogText "run_wtf.log") -notmatch "devices: 0,1 -> 1")) (Get-StartCvds)
  Clear-Bench; Clear-Side; Reset-Mock; New-CappedSeed "results_reason3.jsonl" "reason3" "m-a:q4" $RREA
  $global:AuxMock.sizes["m-a:q4"] = [long](12 * 1GB)
  Invoke-Runner "runbench_retrunc.ps1" @{ Only = "m-a:q4"; Exact = $true }
  Check "runbench_retrunc.ps1 auto, the same 12 GiB model at context 49152: the 32 GB card alone" (@(Get-Rows "results_reason3.jsonl" | Where-Object { $_.tier -eq "reason3_big" -and $_.meta.devices -eq "1" }).Count -eq 4) (Get-StartCvds)
}

# "Loads on one card" is not "fits one card": Qwen4 loaded in 20.7 GiB and ran out of memory on the 5090
# during long generations. The WTF and retry runners make the longest generations of all.
Scenario "placement: a runner that dies on the single card -> both cards, the cell is repeated once, the attempt thrown away is kept (integration)" {
  foreach ($c in @($AUXR | Where-Object { $_.eng -eq "ollama" })) {
    $who = $c.name; $n = $c.ids.Count; $second = $c.ids[1]
    Clear-Bench; Clear-Side; Reset-Mock; & $c.seed
    $global:AuxGenN = 0
    $global:AuxMock.gen = { param($o) $global:AuxGenN++; $M = $global:AuxMock
      # HTTP 200, the text so far, no token count - and the model is GONE (not listed any more)
      if ($global:AuxGenN -eq 2 -and $M.serverCvd -eq "1") { $M.loaded = $null; return [pscustomobject]@{ response = "PARTIAL TEXT cut when the runner di"; thinking = $null } }
      & $global:OkGen $global:AuxGenN }
    Invoke-Runner $c.name $c.p
    $rows = Get-NewRows $c
    Check "${who}: still exactly one row per cell, and the partial text is not among them" ($rows.Count -eq $n -and @($rows | Where-Object { $_.response -like "PARTIAL*" }).Count -eq 0) ([string]$rows.Count)
    Check "${who}: the cell was repeated on both cards and holds a complete answer" ($rows[1].test_id -eq $second -and $rows[1].ok_http -eq $true -and $rows[1].eval_count -eq 100 -and $rows[1].meta.devices -eq "0,1" -and $rows[1].meta.done_reason -eq "stop") ($rows[1] | ConvertTo-Json -Compress -Depth 4)
    Check "${who}: the cell before it keeps the card it really ran on" ($rows[0].meta.devices -eq "1" -and $null -eq $rows[0].meta.auto_fallback)
    $d = $rows[1].meta.discarded_attempt
    Check "${who}: the repeated row says what it replaces" (($null -ne $d) -and $d.reason -match "runner died" -and $d.devices -eq "1" -and $d.ok_http -eq $true -and $null -eq $d.eval_count -and $d.runner_state -eq "gone" -and $d.reply_cut -eq "runner_gone" -and $d.kept_in -eq "discarded_attempts.jsonl") ($rows[1].meta | ConvertTo-Json -Compress -Depth 4)
    Check "${who}: every row from the repeat on says why it ran on both cards; one row carries the marker" (@($rows | Select-Object -Skip 1 | Where-Object { $_.meta.devices -eq "0,1" -and $_.meta.auto_fallback -match "runner died" }).Count -eq ($n - 1) -and @($rows | Where-Object { $null -ne $_.meta.discarded_attempt }).Count -eq 1)
    $disc = @(Get-Disc)
    Check "${who}: the attempt that was thrown away is kept with its text, outside the results file" ($disc.Count -eq 1 -and $disc[0].test_id -eq $second -and $disc[0].tier -eq $c.tier -and $disc[0].response -eq "PARTIAL TEXT cut when the runner di" -and $disc[0].meta.devices -eq "1" -and $disc[0].meta.reply_cut -eq "runner_gone" -and $disc[0].discard_reason -match "runner died") (($disc | Select-Object -First 1 | ConvertTo-Json -Compress -Depth 4))
    Check "${who}: one extra request; daemon starts: both (size unknown), one card, both (fallback), idle" (@(Get-Gen).Count -eq ($n + 1) -and (Get-StartCvds) -eq "0,1 1 0,1 0,1") (Get-StartCvds)
    Check "${who}: logged once, with the reason" (@((Get-LogText $c.log) -split "`n" | Where-Object { $_ -match "AUTO-FALLBACK .*no token count and the model is no longer loaded" }).Count -eq 1)
    Check "${who}: the daemon's stderr of the one-card attempt is kept" ([IO.File]::ReadAllText((Join-Path $bench "serve_err_onecard.log")) -eq "stderr of the server started with CUDA_VISIBLE_DEVICES=1")
    # an explicit -Devices 1 is the operator's decision: never overridden, the death is on record
    Clear-Bench; Clear-Side; Reset-Mock; & $c.seed
    $global:AuxGenN = 0
    $global:AuxMock.gen = { param($o) $global:AuxGenN++; $M = $global:AuxMock
      if ($global:AuxGenN -eq 2) { $M.loaded = $null; return [pscustomobject]@{ response = "PARTIAL TEXT cut when the runner di"; thinking = $null } }
      & $global:OkGen $global:AuxGenN }
    Invoke-Runner $c.name ($c.p + @{ Devices = "1" })
    $rows = Get-NewRows $c
    Check "$who -Devices 1: no fallback, no repeat; the row says the runner was gone" (@(Get-Gen).Count -eq $n -and $rows.Count -eq $n -and $rows[1].response -eq "PARTIAL TEXT cut when the runner di" -and $rows[1].meta.reply_cut -eq "runner_gone" -and @($rows | Where-Object { $_.meta.devices -eq "1" }).Count -eq $n -and @(Get-Disc).Count -eq 0 -and ((Get-LogText $c.log) -notmatch "AUTO-FALLBACK"))
    # layers left on the CPU: seen after the first call, the run goes back to both cards
    Clear-Bench; Clear-Side; Reset-Mock; & $c.seed
    $global:AuxMock.psPct = { param($cvd) if ($cvd -eq "1") { 80 } else { 100 } }
    Invoke-Runner $c.name $c.p
    $rows = Get-NewRows $c
    Check "${who}: 80% of the model on GPU on one card -> both cards, the first cell repeated, the complete first draw kept" ($rows.Count -eq $n -and @($rows | Where-Object { $_.meta.devices -eq "0,1" -and $_.meta.gpu_pct -eq 100 }).Count -eq $n -and $rows[0].meta.discarded_attempt.reason -match "only 80% of the model is on GPU" -and @(Get-Disc).Count -eq 1 -and @(Get-Disc)[0].response -like "ANSWER *") (($rows | Select-Object -First 1 | ForEach-Object { $_.meta | ConvertTo-Json -Compress -Depth 4 }))
    # a client timeout is a slow model, not a dead one
    Clear-Bench; Clear-Side; Reset-Mock; & $c.seed
    $global:AuxMock.failTests = @($second)
    Invoke-Runner $c.name $c.p
    $rows = Get-NewRows $c
    Check "${who}: a timeout changes nothing about the devices" ($rows.Count -eq $n -and $rows[1].response -like "ERROR:*timed out*" -and @($rows | Where-Object { $_.meta.devices -eq "1" }).Count -eq $n -and ((Get-LogText $c.log) -notmatch "AUTO-FALLBACK"))
  }
  foreach ($c in @($AUXR | Where-Object { $_.eng -eq "lcpp" })) {
    $who = $c.name; $n = $c.ids.Count; $second = $c.ids[1]
    # the server dies on the one card in mid-run
    Clear-Bench; Clear-Side; Reset-Mock; & $c.seed
    $global:AuxGenN = 0; $global:AuxDead = $false
    $global:AuxMock.lcppUp = { param($cvd) -not ($global:AuxDead -and $cvd -eq "1") }
    $global:AuxMock.chat = { param($o) $global:AuxGenN++
      if ($global:AuxGenN -eq 2 -and $global:AuxMock.serverCvd -eq "1") { $global:AuxDead = $true; throw (New-Object System.Net.WebException("The underlying connection was closed: An unexpected error occurred on a receive.", [System.Net.WebExceptionStatus]::ReceiveFailure)) }
      & $global:OkChat $global:AuxGenN }
    Invoke-Runner $c.name $c.p
    $rows = Get-NewRows $c
    Check "${who}: one row per cell, none of them an ERROR row" ($rows.Count -eq $n -and @($rows | Where-Object { $_.ok_http -ne $true -or $_.response -like "ERROR:*" }).Count -eq 0) ((@($rows | ForEach-Object { [string]$_.response })) -join " / ")
    Check "${who}: server starts: one card, then both; one extra request" ((Get-StartCvds) -eq "1 0,1" -and @(Get-Gen).Count -eq ($n + 1)) (Get-StartCvds)
    Check "${who}: the first row keeps the card it ran on; the later rows record the restarted server and its re-measured VRAM" ($rows[0].meta.devices -eq "1" -and $rows[0].meta.vram_after_load -eq "0, 524 | 1, 19212" -and @($rows | Select-Object -Skip 1 | Where-Object { $_.meta.devices -eq "0,1" -and $_.meta.gpus -eq "RTX5080-16G+RTX5090-32G" -and $_.meta.vram_after_load -eq "0, 9024 | 1, 10712" -and $_.meta.auto_fallback -match "the server died on devices=1" }).Count -eq ($n - 1)) ($rows[1].meta | ConvertTo-Json -Compress -Depth 4)
    $d = $rows[1].meta.discarded_attempt; $disc = @(Get-Disc)
    Check "${who}: the repeated row says what it replaces, and the failed attempt is kept" (($null -ne $d) -and $d.reason -match "the server died on devices=1" -and $d.ok_http -eq $false -and $disc.Count -eq 1 -and $disc[0].test_id -eq $second -and $disc[0].response -like "ERROR:*connection was closed*" -and $disc[0].meta.devices -eq "1") ($rows[1].meta | ConvertTo-Json -Compress -Depth 4)
    Check "${who}: the stderr of the dead server is kept" ([IO.File]::ReadAllText((Join-Path $bench "lcpp_err_onecard.log")) -eq "stderr of the server started with CUDA_VISIBLE_DEVICES=1")
    # the server does not even come up on the one card
    Clear-Bench; Clear-Side; Reset-Mock; & $c.seed
    $global:AuxDead = $false
    $global:AuxMock.lcppUp = { param($cvd) $cvd -ne "1" }
    Invoke-Runner $c.name $c.p
    $rows = Get-NewRows $c
    Check "${who}: does not start on one card -> started on both, every row says why, nothing thrown away" ((Get-StartCvds) -eq "1 0,1" -and $rows.Count -eq $n -and @($rows | Where-Object { $_.meta.devices -eq "0,1" -and $_.meta.auto_fallback -eq "start: the server did not come up on devices=1" }).Count -eq $n -and @(Get-Disc).Count -eq 0) (Get-StartCvds)
    # an explicit -Devices 1 that fails to start is not silently moved to both cards
    Clear-Bench; Clear-Side; Reset-Mock; & $c.seed
    $global:AuxMock.lcppUp = { param($cvd) $cvd -ne "1" }
    Invoke-Runner $c.name ($c.p + @{ Devices = "1" })
    Check "$who -Devices 1 that fails to start: SERVER_FAILED, one start, no rows" ((Get-StartCvds) -eq "1" -and @(Get-NewRows $c).Count -eq 0 -and ((Get-LogText $c.log) -match "SERVER_FAILED") -and ((Get-LogText $c.log) -notmatch "ALL DONE"))
    $global:AuxDead = $false
  }
}

# Rows that the engine cut short must be distinguishable in the data, in EVERY runner: done_reason on
# every row (empty when the engine gave none, or the call failed) and, for an HTTP 200 reply without
# token statistics, meta.reply_cut. The rule below is scoring.py's (is_usable / is_aborted / stop_kind)
# written out in PowerShell; the same rows are also fed to the real scoring.py by the integration check
# (-ExportRows keeps them).
$GUARD_TEXT = 'What about `s = "' + ("1" * 31)
# (scoring.py as it is since the second external review: a row that has text and reports 0 tokens is an
# answer attempt the engine aborted, not a stand failure - the count no longer makes a row unusable.)
function Test-ScoringUsable($r) {
  if ($r.ok_http -ne $true) { return $false }
  if ([string]::IsNullOrWhiteSpace([string]$r.response)) { return $false }
  if (([string]$r.response).StartsWith("ERROR:")) { return $false }
  return $true
}
function Get-ScoringStopKind($r) {
  $dr = ([string]$r.meta.done_reason).Trim().ToLower()
  if (($null -ne $r.meta.num_predict) -and ([int]$r.eval_count -ge [int]$r.meta.num_predict)) { return "cap" }
  if ($dr -eq "length") { return "length" }
  if ((Test-ScoringUsable $r) -and (($null -eq $r.eval_count) -or ([int]$r.eval_count -le 0)) -and ($dr -eq "")) { return "aborted" }
  return ""
}
$ALLR = @($AUXR) + @(
  @{ name = "bench_new_model.ps1";  eng = "ollama"; model = "m-a:q4";     p = @{ Model = "m-a:q4" };                                        res = "results_new.jsonl";     log = "run_new.log";       tier = "new";     ids = $RCOD; seed = { } },
  @{ name = "bench_new_text.ps1";   eng = "ollama"; model = "m-a:q4";     p = @{ Model = "m-a:q4" };                                        res = "results_text.jsonl";    log = "run_newtext.log";   tier = "text";    ids = $RREA; seed = { } },
  @{ name = "bench_new_reason.ps1"; eng = "ollama"; model = "m-a:q4";     p = @{ Model = "m-a:q4" };                                        res = "results_reason3.jsonl"; log = "run_newreason.log"; tier = "reason3"; ids = $REA_IDS; seed = { } },
  @{ name = "bench_lcpp_suite.ps1"; eng = "lcpp";   model = "Lcpp-Model"; p = @{ Model = "Lcpp-Model"; Gguf = $GGUF; Suite = "coding" };    res = "results_new.jsonl";     log = "run_new.log";       tier = "new";     ids = $RCOD; seed = { } },
  @{ name = "bench_v2.ps1";         eng = "ollama"; model = "m-a:q4";     p = @{ Suite = "coding"; Model = "m-a:q4"; Samples = 1 };         res = "results_v2_coding.jsonl"; log = "run_v2_coding.log"; tier = "v2_coding"; ids = $RCOD; seed = { } },
  @{ name = "bench_v2.ps1";         eng = "lcpp";   model = "Lcpp-Model"; p = @{ Suite = "coding"; Model = "Lcpp-Model"; Gguf = $GGUF; Samples = 1 }; res = "results_v2_coding.jsonl"; log = "run_v2_coding.log"; tier = "v2_coding"; ids = $RCOD; seed = { } }
)
Scenario "rows the engine cut short are distinguishable in every runner: done_reason on every row, reply_cut where there are no token statistics (integration)" {
  $exported = 0
  foreach ($c in $ALLR) {
    $who = $c.name + $(if ($c.name -eq "bench_v2.ps1") { " (" + $c.eng + ")" } else { "" }); $ids = $c.ids
    # the budget this runner sends, to build a reply that reached it
    Clear-Bench; Clear-Side; Reset-Mock; & $c.seed
    $global:AuxMock.failTests = @($ids[1])                                  # cell 2: the call fails (client timeout)
    if ($c.eng -eq "ollama") {
      $global:AuxMock.reply[$ids[2]] = [pscustomobject]@{ response = $GUARD_TEXT; thinking = $null }                                                    # cell 3: HTTP 200, text, NO token count, NO done_reason
      $global:AuxMock.reply[$ids[3]] = [pscustomobject]@{ response = "ran out of room"; thinking = $null; done_reason = "length"; eval_count = 777 }  # cell 4: the engine says "length"
      if ($ids.Count -ge 5) { $global:AuxMock.reply[$ids[4]] = [pscustomobject]@{ response = ""; thinking = $null } }                                   # cell 5: HTTP 200 with nothing at all
    } else {
      $global:AuxMock.reply[$ids[2]] = [pscustomobject]@{ choices = @([pscustomobject]@{ message = [pscustomobject]@{ content = $GUARD_TEXT; reasoning_content = $null } }) }
      $global:AuxMock.reply[$ids[3]] = [pscustomobject]@{ choices = @([pscustomobject]@{ finish_reason = "length"; message = [pscustomobject]@{ content = "ran out of room"; reasoning_content = $null } }); usage = [pscustomobject]@{ completion_tokens = 777 } }
      if ($ids.Count -ge 5) { $global:AuxMock.reply[$ids[4]] = [pscustomobject]@{ choices = @([pscustomobject]@{ message = [pscustomobject]@{ content = ""; reasoning_content = $null } }) } }
    }
    Invoke-Runner $c.name $c.p
    $rows = Get-NewRows $c
    Check "${who}: one row per cell" ($rows.Count -eq $ids.Count) ([string]$rows.Count)
    if ($rows.Count -ne $ids.Count) { continue }
    Check "${who}: EVERY row carries meta.done_reason (the failed call too)" (@($rows | Where-Object { @($_.meta.PSObject.Properties | ForEach-Object { $_.Name }) -contains "done_reason" }).Count -eq $ids.Count)
    Check "${who}: every row says where it ran" (@($rows | Where-Object { $_.meta.devices -and $_.meta.devices_requested -and $_.meta.vram_idle }).Count -eq $ids.Count)
    Check "${who}, an ordinary answer: done_reason stop, no reply_cut" ($rows[0].meta.done_reason -eq "stop" -and $null -eq $rows[0].meta.reply_cut -and (Get-ScoringStopKind $rows[0]) -eq "")
    Check "${who}, a failed call: an ERROR row, done_reason empty, no reply_cut - not an answer at all for scoring.py" ($rows[1].response -like "ERROR:*" -and $rows[1].meta.done_reason -eq "" -and $null -eq $rows[1].meta.reply_cut -and (-not (Test-ScoringUsable $rows[1])) -and (Get-ScoringStopKind $rows[1]) -eq "")
    $cut = $rows[2]
    Check "${who}, HTTP 200 without token statistics: the text is stored, eval_count is null, done_reason is empty" ($cut.ok_http -eq $true -and ([string]$cut.response).EndsWith("1" * 31) -and $null -eq $cut.eval_count -and $cut.meta.done_reason -eq "") ($cut | ConvertTo-Json -Compress -Depth 4)
    Check "${who}, ... and the row carries reply_cut with the repetition run on record" ($cut.meta.reply_cut -eq $(if ($c.eng -eq "ollama") { "repeat_guard" } else { "unknown" }) -and $cut.meta.repeat_unit -eq "1" -and $cut.meta.repeat_count -eq 31 -and $cut.meta.runner_state -eq "loaded") ($cut.meta | ConvertTo-Json -Compress)
    Check "${who}, ... which is exactly what scoring.py calls aborted (stop_kind 'aborted')" ((Get-ScoringStopKind $cut) -eq "aborted")
    Check "${who}, the engine says 'length': done_reason length, no reply_cut, stop_kind 'length'" ($rows[3].meta.done_reason -eq "length" -and $null -eq $rows[3].meta.reply_cut -and $rows[3].eval_count -eq 777 -and (Get-ScoringStopKind $rows[3]) -eq "length")
    if ($ids.Count -ge 5) { Check "${who}, HTTP 200 with nothing in it: reply_cut is set, and scoring.py sees no answer (not usable, so not 'aborted')" ($null -ne $rows[4].meta.reply_cut -and $rows[4].meta.done_reason -eq "" -and (-not (Test-ScoringUsable $rows[4])) -and (Get-ScoringStopKind $rows[4]) -eq "") }
    # the two rules agree on every row: aborted for scoring.py <=> an answer row that carries reply_cut
    $bad = @($rows | Where-Object { ((Get-ScoringStopKind $_) -eq "aborted") -ne ((Test-ScoringUsable $_) -and ($null -ne $_.meta.reply_cut)) })
    Check "${who}: scoring.py's 'aborted' and the runner's reply_cut mark the same rows" ($bad.Count -eq 0) ((@($bad | ForEach-Object { $_.test_id })) -join ",")
    Check "${who}: a reply cut that way is not drawn again and not thrown away" (@(Get-Gen).Count -eq $ids.Count -and @(Get-Disc).Count -eq 0 -and ((Get-LogText $c.log) -notmatch "AUTO-FALLBACK") -and ((Get-LogText $c.log) -match ("INCOMPLETE REPLY .*" + [regex]::Escape($ids[2])))) (Get-LogText $c.log)
    if ($ExportRows) {
      $null = New-Item -ItemType Directory -Force -Path $ExportRows
      $exported++
      [IO.File]::WriteAllLines((Join-Path $ExportRows ("rows_{0:d2}_{1}_{2}.jsonl" -f $exported, ($c.name -replace '\.ps1$', ''), $c.eng)), @($rows | ForEach-Object { $_ | ConvertTo-Json -Compress -Depth 6 }), (New-Object Text.UTF8Encoding($false)))
    }
  }
  # Finding 7 of the second external review: an engine can say "no token count" by sending 0 instead of
  # leaving the field out. Until 2026-12-06 the row then stored 0, which next to text reads as a stand
  # stall. Every runner now stores null for a reply it marks as cut - in the file, not only in memory.
  foreach ($c in $ALLR) {
    $who = $c.name + $(if ($c.name -eq "bench_v2.ps1") { " (" + $c.eng + ")" } else { "" }); $ids = $c.ids
    Clear-Bench; Clear-Side; Reset-Mock; & $c.seed
    if ($c.eng -eq "ollama") { $global:AuxMock.reply[$ids[0]] = [pscustomobject]@{ response = $GUARD_TEXT; thinking = $null; eval_count = 0; eval_duration = 0; total_duration = 3000000000 } }
    else { $global:AuxMock.reply[$ids[0]] = [pscustomobject]@{ choices = @([pscustomobject]@{ message = [pscustomobject]@{ content = $GUARD_TEXT; reasoning_content = $null } }); usage = [pscustomobject]@{ completion_tokens = 0 } } }
    Invoke-Runner $c.name $c.p
    $rows = Get-NewRows $c
    $cut = @($rows | Where-Object { $_.test_id -eq $ids[0] })[0]
    $line = @(Get-Content -LiteralPath (Join-Path $bench $c.res) -Encoding UTF8 | Where-Object { $_ -match ([regex]::Escape('"test_id":"' + $ids[0] + '"')) -and $_ -match '"reply_cut"' })
    Check "${who}, the engine reports eval_count 0 next to text and no stop reason: the row carries reply_cut and stores eval_count null - never 0" (($null -ne $cut) -and $cut.ok_http -eq $true -and ([string]$cut.response).EndsWith("1" * 31) -and $null -ne $cut.meta.reply_cut -and $cut.meta.done_reason -eq "" -and $line.Count -eq 1 -and $line[0] -match '"eval_count":null' -and $line[0] -notmatch '"eval_count":0') ($(if ($line.Count) { $line[0].Substring(0, [Math]::Min(260, $line[0].Length)) } else { "no such row" }))
    if ($null -ne $cut) { Check "${who}, ... which scoring.py reads as an aborted answer" ((Get-ScoringStopKind $cut) -eq "aborted" -and (Test-ScoringUsable $cut)) }
    if ($ExportRows -and ($null -ne $cut)) {
      $exported++
      [IO.File]::WriteAllLines((Join-Path $ExportRows ("rows_{0:d2}_{1}_{2}_zero.jsonl" -f $exported, ($c.name -replace '\.ps1$', ''), $c.eng)), @($rows | ForEach-Object { $_ | ConvertTo-Json -Compress -Depth 6 }), (New-Object Text.UTF8Encoding($false)))
    }
  }
  # a reply that reached the budget is "cap" whatever the engine says about it
  Clear-Bench; Clear-Side; Reset-Mock
  $global:AuxMock.reply["wtf_a_mincut"] = [pscustomobject]@{ response = "kept writing"; thinking = $null; done_reason = "length"; eval_count = 100000 }
  Invoke-Runner "bench_wtf.ps1" @{ Model = "m-a:q4" }
  $r = @(Get-Rows "results_new.jsonl")[0]
  Check "bench_wtf.ps1: eval_count at the budget in meta.num_predict is stop_kind 'cap'" ($r.meta.num_predict -eq 100000 -and (Get-ScoringStopKind $r) -eq "cap")
}

# Where the stored text came from. The Ollama runners mark text taken from .thinking (meta.answer_field,
# tested above); the llama.cpp runners fall back to message.reasoning_content in the same way - and put
# it in front of message.content when the server sends both - and said nothing about it (review of
# 2026-12-06). A grader must be able to tell a delivered answer from reasoning: the row says so now.
Scenario "llama.cpp runners say when the stored text is, or starts with, the server's reasoning_content: meta.answer_field (review)" {
  foreach ($c in @($ALLR | Where-Object { $_.eng -eq "lcpp" })) {
    $who = $c.name + $(if ($c.name -eq "bench_v2.ps1") { " (lcpp)" } else { "" }); $ids = $c.ids
    Clear-Bench; Clear-Side; Reset-Mock; & $c.seed
    $global:AuxMock.reply[$ids[0]] = [pscustomobject]@{ choices = @([pscustomobject]@{ finish_reason = "stop"; message = [pscustomobject]@{ content = ""; reasoning_content = "ONLY-REASONING so the answer may be 7" } }); usage = [pscustomobject]@{ completion_tokens = 100 } }
    $global:AuxMock.reply[$ids[1]] = [pscustomobject]@{ choices = @([pscustomobject]@{ finish_reason = "stop"; message = [pscustomobject]@{ content = "DELIVERED-ANSWER 7"; reasoning_content = "SOME-REASONING first. " } }); usage = [pscustomobject]@{ completion_tokens = 100 } }
    Invoke-Runner $c.name $c.p
    $rows = Get-NewRows $c
    Check "${who}: one row per cell" ($rows.Count -eq $ids.Count) ([string]$rows.Count)
    if ($rows.Count -ne $ids.Count) { continue }
    Check "${who}: content empty, the text is the server's reasoning_content -> meta.answer_field = reasoning_content" ($rows[0].ok_http -eq $true -and ([string]$rows[0].response) -match "ONLY-REASONING" -and $rows[0].meta.answer_field -eq "reasoning_content") ($rows[0] | ConvertTo-Json -Compress -Depth 4)
    Check "${who}: both fields sent, the reasoning is stored in front of the answer -> meta.answer_field = reasoning_content+content" (([string]$rows[1].response) -match "DELIVERED-ANSWER 7" -and $rows[1].meta.answer_field -eq "reasoning_content+content") ($rows[1] | ConvertTo-Json -Compress -Depth 4)
    Check "${who}: an ordinary answer carries no answer_field" (@($rows | Select-Object -Skip 2 | Where-Object { $null -ne $_.meta.answer_field }).Count -eq 0 -and $rows.Count -gt 2)
  }
}

# ================================================================== runners register as lock owners
function Set-OwnerlessLock { [IO.File]::WriteAllText((Join-Path $bench ".bench.lock"), "held 2026-12-05T10:00:00`r`n") }
function Get-LockText { $p = Join-Path $bench ".bench.lock"; if (Test-Path -LiteralPath $p) { return [IO.File]::ReadAllText($p) } else { return "" } }

Scenario "lock: every long-running runner records itself as the owner of the lock it runs under (audit #16)" {
  $cases = @(
    @{ name = "bench_wtf.ps1"; p = @{ Model = "m-a:q4" }; log = "run_wtf.log"; seed = { } },
    @{ name = "bench_lcpp_wtf.ps1"; p = @{ Model = "Lcpp-Model"; Gguf = $GGUF }; log = "run_wtf.log"; seed = { } },
    @{ name = "runbench_retrunc.ps1"; p = @{ All = $true }; log = "run_retrunc.log"; seed = { Add-Row "results_reason3.jsonl" (New-Row "reason3" "m-a:q4" "t01" $true 20000 "cut off" $NP20) } },
    @{ name = "retrunc_coding.ps1"; p = @{ Model = "m-a:q4" }; log = "run_new.log"; seed = { Add-Row "results_new.jsonl" (New-Row "new" "m-a:q4" "t01_a" $true 20000 "cut off" $NP20) } },
    @{ name = "retrunc_lcpp.ps1"; p = @{ Model = "Lcpp-Model"; Gguf = $GGUF }; log = "run_retrunc.log"; seed = { Add-Row "results_reason3.jsonl" (New-Row "reason3" "Lcpp-Model" "t01" $true 20000 "cut off" $NP20) } },
    @{ name = "retrunc_lcpp_coding.ps1"; p = @{ Model = "Lcpp-Model"; Gguf = $GGUF }; log = "run_new.log"; seed = { Add-Row "results_new.jsonl" (New-Row "new" "Lcpp-Model" "t01_a" $true 20000 "cut off" $NP20) } }
  )
  foreach ($c in $cases) {
    Clear-Bench; Reset-Mock; & $c.seed; Set-OwnerlessLock
    Invoke-Runner $c.name $c.p
    $lk = Get-LockText
    Check "$($c.name): the lock now names this process as owner" ($lk -match ("(?m)^pid=" + $PID + "\s*$")) ($lk -replace "\s+", " ")
    Check "$($c.name): ... with a label that says what is running" ($lk -match ("(?m)^owner=" + [regex]::Escape($c.name)))
    Check "$($c.name): the time the lock was taken is kept" ($lk -match "(?m)^held 2026-12-05T10:00:00\s*$")
    Check "$($c.name): the runner still ran to the end" (@(Get-Gen).Count -ge 1)
    Check "$($c.name): the adoption is in its log" ((Get-LogText $c.log) -match "lock: LOCK ADOPTED")
    # without a lock: nothing is created, the launch is merely on record
    Clear-Bench; Reset-Mock; & $c.seed
    Invoke-Runner $c.name $c.p
    Check "$($c.name): started without a lock, it does not create one" (-not (Test-Path -LiteralPath (Join-Path $bench ".bench.lock")))
    Check "$($c.name): ... and says so in its log" ((Get-LogText $c.log) -match "lock: UNLOCKED")
  }
}

# ====================================================================================== driver_drain
Scenario "driver: adopts the lock and retries capped reasoning cells of its own model only" {
  Clear-Bench; Reset-Mock
  # an older model with an outstanding capped cell, whose weights are no longer on the box
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "gone-model:q4" "t01" $true 20000 "cut off" $NP20)
  Set-OwnerlessLock
  Push-Location
  try { Assert-Sandboxed; $script:lastOut = @(& (Join-Path $RunnerDir "driver_drain.ps1") -Model "m-a:q4" -Suites "reason" 2>&1) } finally { Pop-Location }
  $dlog = Get-LogText "driver_m_a_q4.log"
  Check "driver log: the lock was adopted" ($dlog -match "lock: LOCK ADOPTED") $dlog
  Check "driver log: no warning about a missing lock" ($dlog -notmatch "WARNING: GPU lock NOT held")
  $lk = Get-LockText
  Check "the lock names the driver process and model" (($lk -match ("(?m)^pid=" + $PID + "\s*$")) -and ($lk -match "(?m)^owner=driver_drain\.ps1 m-a:q4")) ($lk -replace "\s+", " ")
  Check "retry requests: this model's capped cell only" ((Get-GenKeys) -eq "m-a:q4|t01") (Get-GenKeys)
  Check "no model was pulled for the sake of a retry" ($global:AuxMock.pulls.Count -eq 0) (($global:AuxMock.pulls) -join ",")
  $flag = Join-Path $bench "driver_done_m_a_q4.flag"
  Check "the done flag is written" ((Test-Path -LiteralPath $flag) -and ((Get-Content -LiteralPath $flag -Raw) -match "^done "))
  Check "the driver did not release the lock" (Test-Path -LiteralPath (Join-Path $bench ".bench.lock"))
  # launched without a lock: the warning the driver has always written
  Clear-Bench; Reset-Mock
  Push-Location
  try { Assert-Sandboxed; $script:lastOut = @(& (Join-Path $RunnerDir "driver_drain.ps1") -Model "m-a:q4" -Suites "reason" 2>&1) } finally { Pop-Location }
  $dlog = Get-LogText "driver_m_a_q4.log"
  Check "no lock at launch: WARNING in the driver log" ($dlog -match "WARNING: GPU lock NOT held at launch")
  Check "no lock at launch: none is created" (-not (Test-Path -LiteralPath (Join-Path $bench ".bench.lock")))
}

# ======================================================================================== bench_lock
# Child processes: the way chains call the lock ("powershell -File bench_lock.ps1 -Action ...").
$lockScript = Join-Path $RunnerDir "bench_lock.ps1"
$lockFile   = Join-Path $bench ".bench.lock"
function Invoke-Lock {
  $out = @(& powershell.exe -NoProfile -ExecutionPolicy Bypass -File $lockScript @args 2>&1)
  return @{ code = $LASTEXITCODE; out = ((@($out | ForEach-Object { [string]$_ })) -join "`n") }
}
# in UTC, as bench_lock.ps1 measures every age since 2026-12-11 (external audit 2.3.3)
function Set-Age([string]$path, [double]$minutes) { [IO.File]::SetLastWriteTimeUtc($path, [DateTime]::UtcNow.AddMinutes(-$minutes)) }
function Set-LogAge([string]$name, [double]$minutes) { $p = Join-Path $bench $name; if (-not (Test-Path -LiteralPath $p)) { [IO.File]::WriteAllText($p, "log") }; Set-Age $p $minutes }
function Start-Helper([string]$exe, [string]$arguments) {
  $psi = New-Object System.Diagnostics.ProcessStartInfo
  $psi.FileName = $exe; $psi.Arguments = $arguments; $psi.UseShellExecute = $false; $psi.CreateNoWindow = $true
  return [System.Diagnostics.Process]::Start($psi)
}
function Get-StartText([int]$id) { return ([System.Diagnostics.Process]::GetProcessById($id)).StartTime.ToUniversalTime().ToString("o") }

# The lock scenarios run only if a child PowerShell really resolves $HOME into the sandbox; otherwise a
# child would work on the real bench\.bench.lock of this machine.
$script:sleeper = $null
$childHome = ((@(& powershell.exe -NoProfile -Command '$HOME')) -join "").Trim()
$script:lockReady = ($childHome -eq $homeDir)
if ($script:lockReady) { $script:sleeper = Start-Helper "powershell.exe" "-NoProfile -Command Start-Sleep -Seconds 900" }
$ALIVE = 0; if ($script:sleeper) { $ALIVE = $script:sleeper.Id }   # a live process that is not this one
# A pid that no process can have: Windows process ids are multiples of 4. (The pid of a helper that has
# just exited would not do - the very next child process may be given the same number.)
$DEAD = 999999
Scenario "lock: the child processes of this test are sandboxed" {
  Check "a child PowerShell resolves HOME into the sandbox" $script:lockReady ("child HOME = " + $childHome)
  Check "helper process is alive" (($null -ne $script:sleeper) -and (-not $script:sleeper.HasExited))
  $gone = $false; try { $null = [System.Diagnostics.Process]::GetProcessById($DEAD) } catch { $gone = $true }
  Check "the stand-in for a dead owner is not a running process" $gone
}

# $lockBody is found by the inner block through the call stack (Scenario's own parameter is $body).
function Scenario-Lock([string]$name, [scriptblock]$lockBody) {
  Scenario $name { if (-not $script:lockReady) { Check "lock scenarios need a sandboxed child process" $false; return }; Clear-Bench; & $lockBody }
}

Scenario-Lock "lock: acquire / busy / status / release keep their texts and exit codes" {
  $r = Invoke-Lock -Action status
  Check "status on a free lock: UNLOCKED, exit 0" (($r.code -eq 0) -and ($r.out -eq "UNLOCKED")) $r.out
  $r = Invoke-Lock -Action acquire
  Check "acquire: exit 0, LOCK ACQUIRED" (($r.code -eq 0) -and ($r.out -eq "LOCK ACQUIRED")) ("{0}: {1}" -f $r.code, $r.out)
  Check "the lock file starts with the time it was taken" ((Get-LockText) -match "^held \d{4}-\d\d-\d\dT")
  $r = Invoke-Lock -Action acquire
  Check "second acquire: exit 1, LOCK BUSY" (($r.code -eq 1) -and ($r.out -match "^LOCK BUSY")) ("{0}: {1}" -f $r.code, $r.out)
  $r = Invoke-Lock -Action status
  Check "status on a held lock starts with LOCKED:" (($r.code -eq 0) -and ($r.out -match "^LOCKED:")) $r.out
  $r = Invoke-Lock -Action release
  Check "release: exit 0, LOCK RELEASED, file gone" (($r.code -eq 0) -and ($r.out -eq "LOCK RELEASED") -and (-not (Test-Path -LiteralPath $lockFile)))
  $r = Invoke-Lock -Action release
  Check "release of a free lock: still exit 0, LOCK RELEASED" (($r.code -eq 0) -and ($r.out -eq "LOCK RELEASED"))
}

Scenario-Lock "lock: a one-shot acquire records no owner; -OwnerPid and a calling script do" {
  $null = Invoke-Lock -Action acquire
  Check "one-shot acquire: no pid line (the helper process is not the owner)" ((Get-LockText) -notmatch "(?m)^pid=")
  $null = Invoke-Lock -Action release
  $r = Invoke-Lock -Action acquire -OwnerPid $ALIVE -Owner "chain for m-a:q4"
  Check "acquire -OwnerPid: exit 0" ($r.code -eq 0) $r.out
  $lk = Get-LockText
  Check "acquire -OwnerPid: pid, start time and label recorded" (($lk -match ("(?m)^pid=" + $ALIVE + "\s*$")) -and ($lk -match "(?m)^pstart=\d{4}-") -and ($lk -match "(?m)^owner=chain for m-a:q4\s*$")) ($lk -replace "\s+", " ")
  $null = Invoke-Lock -Action release
  # in-process, from this script file: the calling process is the owner
  $o = @(& $lockScript -Action acquire 2>&1)
  Check "acquire from a script file: LOCK ACQUIRED" ((($o | ForEach-Object { [string]$_ }) -join " ") -eq "LOCK ACQUIRED")
  Check "acquire from a script file: this process is recorded as owner" ((Get-LockText) -match ("(?m)^pid=" + $PID + "\s*$"))
  $o = @(& $lockScript -Action acquire 2>&1); $code = $LASTEXITCODE
  Check "busy, in-process: LOCK BUSY, exit code 1, and the caller keeps running" (((($o | ForEach-Object { [string]$_ }) -join " ") -match "^LOCK BUSY \(owner pid $PID ALIVE") -and ($code -eq 1)) (($o -join " ") + " code=" + $code)
  $o = @(& $lockScript -Action status 2>&1); $code = $LASTEXITCODE
  Check "a successful in-process call resets the exit code to 0" ($code -eq 0) ([string]$code)
  # the busy in-process call above must not have left this (still running) process holding the guard
  # No stop-watch bound in these checks (it used to be "within 12 s", on a machine that may be busy):
  # a guard left held makes the next caller wait and then answer "another bench_lock.ps1 call is in
  # progress" - the TEXT of the answer already tells the two apart.
  $r = Invoke-Lock -Action acquire
  Check "after an in-process BUSY the next caller is answered by the lock itself, not by a guard left held" (($r.code -eq 1) -and ($r.out -match "^LOCK BUSY \(owner pid $PID ALIVE")) ("{0}: {1}" -f $r.code, $r.out)
  $null = Invoke-Lock -Action release
}

Scenario-Lock "lock: held by a live owner -> never reclaimed, however quiet the logs (audit #16)" {
  $null = Invoke-Lock -Action acquire
  $r = Invoke-Lock -Action adopt -OwnerPid $ALIVE -Owner "bench_wtf.ps1 m-a:q4"
  Check "adopt: exit 0, LOCK ADOPTED" (($r.code -eq 0) -and ($r.out -match "^LOCK ADOPTED")) ("{0}: {1}" -f $r.code, $r.out)
  Set-Age $lockFile 180; Set-LogAge "run_wtf.log" 180; Set-LogAge "serve_err.log" 180
  $r = Invoke-Lock -Action acquire
  Check "3 h of silence (one long WTF call): exit 1, LOCK BUSY" (($r.code -eq 1) -and ($r.out -match "^LOCK BUSY")) ("{0}: {1}" -f $r.code, $r.out)
  Check "the busy message names the live owner" ($r.out -match ("owner pid " + $ALIVE + " ALIVE \(bench_wtf\.ps1 m-a:q4\)")) $r.out
  Check "the lock still belongs to that owner" ((Get-LockText) -match ("(?m)^pid=" + $ALIVE + "\s*$"))
  $r = Invoke-Lock -Action acquire -QuietMin 30
  Check "-QuietMin 30, as the old default: still BUSY" ($r.code -eq 1) $r.out
}

Scenario-Lock "lock: held by a live owner -> not reclaimed after 6 hours or after a day (audit #16)" {
  $null = Invoke-Lock -Action acquire
  $null = Invoke-Lock -Action adopt -OwnerPid $ALIVE -Owner "driver_drain.ps1 m-a:q4"
  Set-LogAge "run_new.log" 1
  Set-Age $lockFile (7 * 60)
  $r = Invoke-Lock -Action acquire
  Check "7 h old, logs active: exit 1, LOCK BUSY" (($r.code -eq 1) -and ($r.out -match "^LOCK BUSY")) ("{0}: {1}" -f $r.code, $r.out)
  Set-Age $lockFile (30 * 60); Set-LogAge "run_new.log" 600
  $r = Invoke-Lock -Action acquire
  Check "30 h old, logs quiet for 10 h: still BUSY" (($r.code -eq 1) -and ($r.out -match "^LOCK BUSY")) ("{0}: {1}" -f $r.code, $r.out)
}

Scenario-Lock "lock: last resort - past -MaxAgeHours a lock is reclaimed even from a live owner" {
  $null = Invoke-Lock -Action acquire
  $null = Invoke-Lock -Action adopt -OwnerPid $ALIVE -Owner "hung runner"
  Set-Age $lockFile (200 * 60); Set-LogAge "run_new.log" 1
  $r = Invoke-Lock -Action acquire -MaxAgeHours 1000
  Check "200 h old, limit 1000 h: BUSY" ($r.code -eq 1) $r.out
  $r = Invoke-Lock -Action acquire
  Check "200 h old, default limit 168 h: reclaimed, exit 0" (($r.code -eq 0) -and ($r.out -match "stale lock reclaimed") -and ($r.out -match "LOCK ACQUIRED")) ("{0}: {1}" -f $r.code, $r.out)
  Check "the message says it was the last resort" ($r.out -match "last resort") $r.out
}

Scenario-Lock "lock: owner gone -> reclaimed after quiet minutes, but not while logs are active or the lock is fresh" {
  $null = Invoke-Lock -Action acquire
  $r = Invoke-Lock -Action adopt -OwnerPid $DEAD
  Check "adopt with a pid that is not running: not adopted" (($r.code -eq 0) -and ($r.out -match "^LOCKED: not adopted") -and ((Get-LockText) -notmatch "(?m)^pid=")) $r.out
  # a lock whose recorded owner has died
  [IO.File]::WriteAllText($lockFile, "held 2026-12-05T10:00:00`r`npid=$DEAD`r`npstart=2026-12-05T09:00:00.0000000Z`r`nowner=crashed runner`r`n")
  Set-Age $lockFile 180; Set-LogAge "run_new.log" 2
  $r = Invoke-Lock -Action acquire
  Check "dead owner, logs active 2 min ago: BUSY (a runner that does not register may be at work)" (($r.code -eq 1) -and ($r.out -match "^LOCK BUSY") -and ($r.out -match "run_new\.log")) $r.out
  Set-Age $lockFile 5; Set-LogAge "run_new.log" 180
  $r = Invoke-Lock -Action acquire
  Check "dead owner, logs quiet, lock written 5 min ago: BUSY (just taken)" ($r.code -eq 1) $r.out
  Set-Age $lockFile 180
  $r = Invoke-Lock -Action acquire
  Check "dead owner, logs and lock quiet for 3 h: reclaimed, exit 0" (($r.code -eq 0) -and ($r.out -match "stale lock reclaimed") -and ($r.out -match "LOCK ACQUIRED")) ("{0}: {1}" -f $r.code, $r.out)
  Check "the message names the dead owner" ($r.out -match ("owner pid " + $DEAD + " DEAD")) $r.out
}

Scenario-Lock "lock: a recycled pid is not the owner" {
  $real = Get-StartText $ALIVE
  [IO.File]::WriteAllText($lockFile, "held 2026-12-05T10:00:00`r`npid=$ALIVE`r`npstart=$real`r`nowner=the real one`r`n")
  Set-Age $lockFile 180; Set-LogAge "run_new.log" 180
  $r = Invoke-Lock -Action acquire
  Check "same pid, same start time: BUSY" ($r.code -eq 1) $r.out
  $other = ([datetime]::Parse($real, [Globalization.CultureInfo]::InvariantCulture, [Globalization.DateTimeStyles]::RoundtripKind)).AddHours(-5).ToString("o")
  [IO.File]::WriteAllText($lockFile, "held 2026-12-05T10:00:00`r`npid=$ALIVE`r`npstart=$other`r`nowner=an earlier process with this pid`r`n")
  Set-Age $lockFile 180
  $r = Invoke-Lock -Action acquire
  Check "same pid, another start time: the owner is gone -> reclaimed" (($r.code -eq 0) -and ($r.out -match "stale lock reclaimed")) ("{0}: {1}" -f $r.code, $r.out)
}

Scenario-Lock "lock: no owner recorded -> the inactivity rule, with a default longer than any unregistered request" {
  [IO.File]::WriteAllText($lockFile, "held 2026-12-05T10:00:00`r`n")      # the format the pre-2026-12-05 script wrote
  Set-Age $lockFile 40; Set-LogAge "run_lcpp.log" 40
  $r = Invoke-Lock -Action acquire
  Check "40 quiet minutes: BUSY by default (a base runner's request may last 30)" (($r.code -eq 1) -and ($r.out -match "no owner recorded")) ("{0}: {1}" -f $r.code, $r.out)
  $r = Invoke-Lock -Action status
  Check "status reads an old-format lock" (($r.code -eq 0) -and ($r.out -match "^LOCKED: held 2026-12-05T10:00:00") -and ($r.out -match "no owner recorded")) $r.out
  $r = Invoke-Lock -Action acquire -QuietMin 30
  Check "-QuietMin 30 is still honoured: reclaimed" (($r.code -eq 0) -and ($r.out -match "stale lock reclaimed")) ("{0}: {1}" -f $r.code, $r.out)
  $null = Invoke-Lock -Action release
  [IO.File]::WriteAllText($lockFile, "held 2026-12-05T10:00:00`r`n")
  Set-Age $lockFile 60; Set-LogAge "run_lcpp.log" 60
  $r = Invoke-Lock -Action acquire
  Check "60 quiet minutes: reclaimed by default" (($r.code -eq 0) -and ($r.out -match "stale lock reclaimed")) ("{0}: {1}" -f $r.code, $r.out)
}

Scenario-Lock "lock: the public site's log is not benchmark activity" {
  [IO.File]::WriteAllText($lockFile, "held 2026-12-05T10:00:00`r`n")
  Set-Age $lockFile 180; Set-LogAge "run_new.log" 180; Set-LogAge "serve_site.log" 0; Set-LogAge "cf_watchdog.log" 0
  $r = Invoke-Lock -Action acquire
  Check "only serve_site.log is fresh: the dead lock is reclaimed" (($r.code -eq 0) -and ($r.out -match "stale lock reclaimed")) ("{0}: {1}" -f $r.code, $r.out)
  $null = Invoke-Lock -Action release
  [IO.File]::WriteAllText($lockFile, "held 2026-12-05T10:00:00`r`n")
  Set-Age $lockFile 180; Set-LogAge "run_new.log" 1
  $r = Invoke-Lock -Action acquire
  Check "a fresh runner log does count: BUSY" ($r.code -eq 1) $r.out
  # Adding a log to the list, the way it is typed over ssh. "powershell -File" hands a comma list to the
  # script as ONE string, which matched no file - and silently dropped the two default patterns as well.
  $null = Invoke-Lock -Action release
  [IO.File]::WriteAllText($lockFile, "held 2026-12-05T10:00:00`r`n")
  Set-Age $lockFile 180; Set-LogAge "run_new.log" 180; Set-LogAge "serve_site.log" 0; Set-LogAge "other_tool.log" 0
  $r = Invoke-Lock -Action acquire
  Check "a log of some other tool keeps the dead lock BUSY, and the answer names it" (($r.code -eq 1) -and ($r.out -match "\[other_tool\.log\]")) ("{0}: {1}" -f $r.code, $r.out)
  $r = Invoke-Lock -Action acquire -IgnoreLogs "serve_site*.log,cf_watchdog*.log,other_tool.log"
  Check "-IgnoreLogs given as one comma list (as -File passes it): each pattern applies, the lock is reclaimed" (($r.code -eq 0) -and ($r.out -match "stale lock reclaimed")) ("{0}: {1}" -f $r.code, $r.out)
}

Scenario-Lock "lock: adopt never creates a lock and never displaces a live owner" {
  $r = Invoke-Lock -Action adopt -OwnerPid $ALIVE
  Check "adopt on a free lock: UNLOCKED, exit 0, nothing created" (($r.code -eq 0) -and ($r.out -match "^UNLOCKED") -and (-not (Test-Path -LiteralPath $lockFile))) ("{0}: {1}" -f $r.code, $r.out)
  [IO.File]::WriteAllText($lockFile, "held 2026-12-05T10:00:00`r`npid=$DEAD`r`npstart=2026-12-05T09:00:00.0000000Z`r`nowner=the previous runner`r`n")
  $r = Invoke-Lock -Action adopt -OwnerPid $ALIVE -Owner "next runner"
  $lk = Get-LockText
  Check "adopt over a dead owner: adopted" (($r.out -match "^LOCK ADOPTED") -and ($lk -match ("(?m)^pid=" + $ALIVE + "\s*$")) -and ($lk -match "(?m)^owner=next runner\s*$")) $r.out
  Check "the time the lock was taken is kept" ($lk -match "(?m)^held 2026-12-05T10:00:00\s*$")
  $r = Invoke-Lock -Action adopt -OwnerPid $PID -Owner "an intruder"
  Check "adopt against a live owner: refused, starts with LOCKED:, exit 0" (($r.code -eq 0) -and ($r.out -match "^LOCKED: owner pid $ALIVE ALIVE") -and ((Get-LockText) -match ("(?m)^pid=" + $ALIVE + "\s*$"))) $r.out
  $r = Invoke-Lock -Action adopt -OwnerPid $ALIVE
  Check "adopt by the owner itself: a no-op that says so" ($r.out -match "^LOCK ADOPTED \(pid $ALIVE already is the owner") $r.out
  [IO.File]::WriteAllText($lockFile, "not a lock file at all`r`npid=abc`r`n")
  $r = Invoke-Lock -Action status
  Check "status on unreadable content does not fail" (($r.code -eq 0) -and ($r.out -match "^LOCKED:")) $r.out
  $r = Invoke-Lock -Action acquire
  Check "acquire on unreadable fresh content: BUSY" ($r.code -eq 1) $r.out
}

Scenario-Lock "lock: a damaged lock file or an internal error never ends in exit 0 without an answer (review)" {
  # digits that do not fit an Int32: the cast used to throw, the script ended with no LOCK line and exit 0
  $damaged = "held x`r`npid=99999999999999999999`r`n"
  [IO.File]::WriteAllText($lockFile, $damaged); Set-LogAge "run_new.log" 1
  $r = Invoke-Lock -Action acquire
  Check "pid beyond Int32, fresh lock: exit 1, LOCK BUSY" (($r.code -eq 1) -and ($r.out -match "^LOCK BUSY \(no owner recorded")) ("{0}: {1}" -f $r.code, $r.out)
  Check "... the lock file is left as it was" ((Get-LockText) -eq $damaged)
  $r = Invoke-Lock -Action status
  Check "... status: exit 0, LOCKED: with the content" (($r.code -eq 0) -and ($r.out -match "^LOCKED: held x \| pid=99999999999999999999 \| no owner recorded")) ("{0}: {1}" -f $r.code, $r.out)
  $r = Invoke-Lock -Action adopt -OwnerPid $ALIVE -Owner "next runner"
  Check "... adopt: exit 0 and an answer line" (($r.code -eq 0) -and ($r.out -match "^LOCK ADOPTED \(owner pid $ALIVE")) ("{0}: {1}" -f $r.code, $r.out)
  [IO.File]::WriteAllText($lockFile, $damaged); Set-Age $lockFile 180; Set-LogAge "run_new.log" 180
  $r = Invoke-Lock -Action acquire
  Check "... and once quiet it is reclaimed like any lock without an owner" (($r.code -eq 0) -and ($r.out -match "stale lock reclaimed") -and ($r.out -match "LOCK ACQUIRED")) ("{0}: {1}" -f $r.code, $r.out)
  $null = Invoke-Lock -Action release
  # an error inside the script itself: a log pattern that is not a valid wildcard
  $plain = "held 2026-12-05T10:00:00`r`n"
  [IO.File]::WriteAllText($lockFile, $plain); Set-Age $lockFile 180; Set-LogAge "run_new.log" 180
  $r = Invoke-Lock -Action acquire -IgnoreLogs "["
  Check "internal error during acquire: exit 1 and a LOCK BUSY line" (($r.code -eq 1) -and ($r.out -match "(?m)^LOCK BUSY \(bench_lock\.ps1 failed")) ("{0}: {1}" -f $r.code, $r.out)
  Check "... no LOCK ACQUIRED, and the lock is as it was" (($r.out -notmatch "LOCK ACQUIRED") -and ((Get-LockText) -eq $plain))
  $r = Invoke-Lock -Action status -IgnoreLogs "["
  Check "internal error during status: exit 0, a line starting with LOCKED:" (($r.code -eq 0) -and ($r.out -match "(?m)^LOCKED: details unknown - bench_lock\.ps1 failed")) ("{0}: {1}" -f $r.code, $r.out)
  $r = Invoke-Lock -Action adopt -OwnerPid $ALIVE -IgnoreLogs "["
  Check "adopt does not look at the logs: unaffected" (($r.code -eq 0) -and ($r.out -match "^LOCK ADOPTED")) ("{0}: {1}" -f $r.code, $r.out)
  $r = Invoke-Lock -Action acquire
  Check "the failed calls left no guard held: the next call is answered by the lock itself" (($r.code -eq 1) -and ($r.out -match "^LOCK BUSY \(owner pid $ALIVE ALIVE")) ("{0}: {1}" -f $r.code, $r.out)
}

Scenario-Lock "lock: acquire refuses a call with an argument it does not know (review)" {
  $r = Invoke-Lock -Action acquire -QuiteMin 1
  Check "free lock, mistyped -QuiteMin 1: exit 1, LOCK BUSY (not attempted ...)" (($r.code -eq 1) -and ($r.out -match "^LOCK BUSY \(not attempted - unknown argument: -QuiteMin 1")) ("{0}: {1}" -f $r.code, $r.out)
  Check "... neither a lock nor a guard file was created" ((-not (Test-Path -LiteralPath $lockFile)) -and (-not (Test-Path -LiteralPath ($lockFile + ".guard"))))
  $plain = "held 2026-12-05T10:00:00`r`n"
  [IO.File]::WriteAllText($lockFile, $plain); Set-Age $lockFile 40; Set-LogAge "run_new.log" 40
  $r = Invoke-Lock -Action acquire -QuiteMin 1
  Check "a lock quiet for 40 min, mistyped -QuiteMin 1: not reclaimed, exit 1" (($r.code -eq 1) -and ($r.out -match "^LOCK BUSY \(not attempted") -and ((Get-LockText) -eq $plain)) ("{0}: {1}" -f $r.code, $r.out)
  $r = Invoke-Lock -Action status -Bogus 7
  Check "status still answers when given an unknown argument" (($r.code -eq 0) -and ($r.out -match "^LOCKED: held 2026-12-05T10:00:00")) ("{0}: {1}" -f $r.code, $r.out)
  $r = Invoke-Lock -Action acquire -QuietMin 1
  Check "spelled right, the same call reclaims it" (($r.code -eq 0) -and ($r.out -match "stale lock reclaimed") -and ($r.out -match "LOCK ACQUIRED")) ("{0}: {1}" -f $r.code, $r.out)
  $r = Invoke-Lock -Action release -Bogus
  Check "release is not held up by an unknown argument" (($r.code -eq 0) -and ($r.out -eq "LOCK RELEASED") -and (-not (Test-Path -LiteralPath $lockFile))) ("{0}: {1}" -f $r.code, $r.out)
}

# A process this session may not query (HasExited and StartTime both unreadable), or $null. On an
# elevated session there may be none. Through .NET: Get-Process is shadowed in this test.
function Find-Unqueryable {
  foreach ($p in @([System.Diagnostics.Process]::GetProcesses() | Sort-Object Id)) {
    if (($p.Id -le 0) -or ($p.Id -eq $PID) -or (-not $p.ProcessName) -or ($p.ProcessName -eq "powershell")) { continue }
    $st = $null; try { $st = $p.StartTime } catch {}
    if (($null -eq $p.HasExited) -and (-not $st)) { return $p }
  }
  return $null
}
Scenario-Lock "lock: the owner is known by pid, name and start time, and what cannot be verified is said so (review)" {
  $null = Invoke-Lock -Action acquire -OwnerPid $ALIVE -Owner "chain"
  Check "acquire -OwnerPid records the name of the process" ((Get-LockText) -match "(?m)^pname=powershell\s*$") ((Get-LockText) -replace "\s+", " ")
  $real = Get-StartText $ALIVE
  # the pid of a runner that is gone, now carried by a process of another name
  [IO.File]::WriteAllText($lockFile, "held 2026-12-05T10:00:00`r`npid=$ALIVE`r`npstart=$real`r`npname=some-other-program`r`nowner=the dead runner`r`n")
  Set-Age $lockFile 180; Set-LogAge "run_new.log" 180
  $r = Invoke-Lock -Action status
  Check "same pid under another process name: the owner is DEAD" ($r.out -match ("owner pid " + $ALIVE + " DEAD \(the dead runner\)")) $r.out
  $r = Invoke-Lock -Action acquire
  Check "... and the quiet lock is reclaimed" (($r.code -eq 0) -and ($r.out -match "stale lock reclaimed") -and ($r.out -match "LOCK ACQUIRED")) ("{0}: {1}" -f $r.code, $r.out)
  [IO.File]::WriteAllText($lockFile, "held 2026-12-05T10:00:00`r`npid=$ALIVE`r`npstart=$real`r`npname=PowerShell`r`nowner=the live runner`r`n")
  Set-Age $lockFile 180
  $r = Invoke-Lock -Action acquire
  Check "same pid, name (any case) and start time: BUSY, plainly ALIVE" (($r.code -eq 1) -and ($r.out -match ("owner pid " + $ALIVE + " ALIVE \(the live runner\), lock age")) -and ($r.out -notmatch "not verified")) ("{0}: {1}" -f $r.code, $r.out)
  [IO.File]::WriteAllText($lockFile, "held 2026-12-05T10:00:00`r`npid=$ALIVE`r`nowner=written by hand`r`n")
  Set-Age $lockFile 180
  $r = Invoke-Lock -Action acquire
  Check "pid alone, no start time on record: BUSY, and the answer says what was not verified" (($r.code -eq 1) -and ($r.out -match "ALIVE \(written by hand\) \[not verified: its start time was not recorded, only the pid matches\]")) ("{0}: {1}" -f $r.code, $r.out)
  $u = Find-Unqueryable
  if (-not $u) { Check "(this session can query every process - the unverifiable-owner case cannot arise here)" $true }
  else {
    $uid = $u.Id; $uname = $u.ProcessName
    $txt = "held 2026-12-05T10:00:00`r`npid=$uid`r`npstart=2026-12-05T09:00:00.0000000Z`r`npname=$uname`r`nowner=cannot be looked at`r`n"
    [IO.File]::WriteAllText($lockFile, $txt); Set-Age $lockFile 180
    $r = Invoke-Lock -Action acquire
    Check "an owner this session may not query (pid $uid, $uname): BUSY - the doubt goes to the live run" (($r.code -eq 1) -and ($r.out -match ("owner pid $uid ALIVE \(cannot be looked at\) \[not verified: its start time cannot be read from this session, only the pid and name match\]"))) ("{0}: {1}" -f $r.code, $r.out)
    Check "... the lock is left as it was" ((Get-LockText) -eq $txt)
    [IO.File]::WriteAllText($lockFile, "held 2026-12-05T10:00:00`r`npid=$uid`r`npstart=2026-12-05T09:00:00.0000000Z`r`npname=powershell`r`nowner=a runner that is gone`r`n"); Set-Age $lockFile 180
    $r = Invoke-Lock -Action acquire
    Check "that pid recorded for a powershell runner: it is another program now -> DEAD, reclaimed" (($r.code -eq 0) -and ($r.out -match "owner pid $uid DEAD") -and ($r.out -match "LOCK ACQUIRED")) ("{0}: {1}" -f $r.code, $r.out)
  }
}

Scenario-Lock "lock: release says RELEASED only when the lock file is gone (review)" {
  $null = Invoke-Lock -Action acquire
  # held open without sharing delete: the file cannot be removed while this handle lives
  $h = [IO.File]::Open($lockFile, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
  try { $r = Invoke-Lock -Action release } finally { $h.Close() }
  Check "the file cannot be removed: exit 1, LOCK NOT RELEASED, no LOCK RELEASED" (($r.code -eq 1) -and ($r.out -match "(?m)^LOCK NOT RELEASED") -and ($r.out -notmatch "(?m)^LOCK RELEASED")) ("{0}: {1}" -f $r.code, $r.out)
  Check "... and the lock is still there" (Test-Path -LiteralPath $lockFile)
  $r = Invoke-Lock -Action release
  Check "afterwards: exit 0, LOCK RELEASED, file gone" (($r.code -eq 0) -and ($r.out -eq "LOCK RELEASED") -and (-not (Test-Path -LiteralPath $lockFile))) ("{0}: {1}" -f $r.code, $r.out)
}

# The base runners did not register with the lock: a lock taken by a one-shot "acquire" over ssh had no
# owner while they ran, so only the quiet period protected it - and one of their requests can be silent
# for 17 to 30 minutes, a model pull for hours. They now adopt the lock like the other runners. The proof
# is taken from OUTSIDE: while the runner is in the middle of a request, another process asks for the
# lock, with the lock file and every log made to look three hours old.
Scenario-Lock "lock: a running base runner is seen as the lock owner - another process cannot take the lock from it, however quiet the logs (integration)" {
  $cases = @(
    @{ name = "bench_new_model.ps1";  p = @{ Model = "m-a:q4" }; eng = "ollama"; owner = "bench_new_model.ps1 m-a:q4"; res = "results_new.jsonl"; n = 4 },
    @{ name = "bench_new_text.ps1";   p = @{ Model = "m-a:q4" }; eng = "ollama"; owner = "bench_new_text.ps1 m-a:q4"; res = "results_text.jsonl"; n = 4 },
    @{ name = "bench_new_reason.ps1"; p = @{ Model = "m-a:q4" }; eng = "ollama"; owner = "bench_new_reason.ps1 m-a:q4"; res = "results_reason3.jsonl"; n = 6 },
    @{ name = "bench_lcpp_suite.ps1"; p = @{ Model = "Lcpp-Model"; Gguf = $GGUF; Suite = "reasoning" }; eng = "lcpp"; owner = "bench_lcpp_suite.ps1 Lcpp-Model reasoning"; res = "results_reason3.jsonl"; n = 6 },
    @{ name = "bench_v2.ps1";         p = @{ Suite = "coding"; Model = "m-a:q4"; Samples = 1 }; eng = "ollama"; owner = "bench_new_model.ps1 m-a:q4 [v2_coding]"; res = "results_v2_coding.jsonl"; n = 4 },
    # the comparison arm is a run of its own: own results file, and the owner label names the arm
    @{ name = "bench_v2.ps1"; who = "bench_v2.ps1 -Sampling protocol"; p = @{ Suite = "coding"; Model = "m-a:q4"; Samples = 1; Sampling = "protocol" }; eng = "ollama"; owner = "bench_new_model.ps1 m-a:q4 [v2_coding_protocol]"; res = "results_v2_coding_protocol.jsonl"; n = 4 }
  )
  foreach ($c in $cases) {
    $who = $(if ($c.who) { $c.who } else { $c.name })
    Clear-Bench; Reset-Mock
    [IO.File]::WriteAllText($lockFile, "held 2026-12-05T10:00:00`r`n")     # as a one-shot acquire leaves it: no owner
    $global:Probe = $null; $global:ProbeStatus = $null; $global:ProbeN = 0
    $probe = {
      $global:ProbeN++
      if ($global:ProbeN -eq 2) {
        # the runner is waiting for its second answer; nothing has been written anywhere for three hours
        foreach ($f in @(Get-ChildItem -LiteralPath $bench -Filter "*.log")) { Set-Age $f.FullName 180 }
        Set-Age $lockFile 180
        $global:Probe = Invoke-Lock -Action acquire
        $global:ProbeStatus = Invoke-Lock -Action status
      }
    }
    $global:ProbeBlock = $probe
    $global:AuxMock.gen  = { param($o) & $global:ProbeBlock; & $global:OkGen $global:ProbeN }
    $global:AuxMock.chat = { param($o) & $global:ProbeBlock; & $global:OkChat $global:ProbeN }
    Invoke-Runner $c.name $c.p
    Check "${who}: (the probe ran while the runner was in the middle of its work)" (($null -ne $global:Probe) -and ($global:ProbeN -eq $c.n)) ([string]$global:ProbeN)
    if ($null -eq $global:Probe) { continue }
    Check "${who}: acquire from another process: exit 1, LOCK BUSY, naming the runner as the live owner" (($global:Probe.code -eq 1) -and ($global:Probe.out -match ("^LOCK BUSY \(owner pid " + $PID + " ALIVE \(" + [regex]::Escape($c.owner) + "\), lock age 1[78]\d min\)"))) ("{0}: {1}" -f $global:Probe.code, $global:Probe.out)
    Check "${who}: status shows the same owner" (($global:ProbeStatus.code -eq 0) -and ($global:ProbeStatus.out -match ("^LOCKED: .*owner pid " + $PID + " ALIVE \(" + [regex]::Escape($c.owner) + "\)"))) $global:ProbeStatus.out
    $lk = Get-LockText
    Check "${who}: the lock was not taken away: it still names the runner, and the time it was first taken" (($lk -match ("(?m)^pid=" + $PID + "\s*$")) -and ($lk -match ("(?m)^owner=" + [regex]::Escape($c.owner) + "\s*$")) -and ($lk -match "(?m)^held 2026-12-05T10:00:00\s*$")) ($lk -replace "\s+", " ")
    Check "${who}: the run went on to the end" (@(Get-Rows $c.res | Where-Object { $_.ok_http -eq $true }).Count -eq $c.n)
    Check "${who}: the runner did not release the lock (the orchestrator does)" (Test-Path -LiteralPath $lockFile)
  }
  # once the runner has ended, the lock has no live owner any more and the quiet rule applies again
  Clear-Bench; Reset-Mock
  [IO.File]::WriteAllText($lockFile, "held 2026-12-05T10:00:00`r`npid=$DEAD`r`npstart=2026-12-05T09:00:00.0000000Z`r`npname=powershell`r`nowner=bench_new_model.ps1 m-a:q4`r`n")
  Set-Age $lockFile 180; Set-LogAge "run_new.log" 180
  $r = Invoke-Lock -Action acquire
  Check "after the runner process is gone, the same quiet lock is reclaimed" (($r.code -eq 0) -and ($r.out -match "stale lock reclaimed") -and ($r.out -match "LOCK ACQUIRED")) ("{0}: {1}" -f $r.code, $r.out)
}

Scenario-Lock "lock: six callers reclaim the same stale lock at once -> exactly one gets it" {
  $outs = @()
  foreach ($round in 1..3) {
    [IO.File]::WriteAllText($lockFile, "held 2026-12-05T10:00:00`r`n")
    Set-Age $lockFile 180; Set-LogAge "run_new.log" 180
    $procs = @(1..6 | ForEach-Object { Start-Helper "powershell.exe" ('-NoProfile -ExecutionPolicy Bypass -File "' + $lockScript + '" -Action acquire') })
    foreach ($p in $procs) { $null = $p.WaitForExit(120000) }
    $won = @($procs | Where-Object { $_.ExitCode -eq 0 }).Count
    $outs += $won
    Check "round ${round}: exactly one of six concurrent acquirers wins" ($won -eq 1) ("winners: " + $won)
    Check "round ${round}: the lock exists and is fresh" ((Test-Path -LiteralPath $lockFile) -and (((Get-Date) - [IO.File]::GetLastWriteTime($lockFile)).TotalMinutes -lt 5))
  }
  $r = Invoke-Lock -Action acquire
  Check "afterwards the lock itself answers and is simply busy (no guard left behind)" (($r.code -eq 1) -and ($r.out -match "^LOCK BUSY \(no owner recorded")) ("{0}: {1}" -f $r.code, $r.out)
}

# ====================================================== external audit of the public repository, 2026-12-11
# One scenario per group of claims (audit report sections 2.1 to 2.5, claim ids in the names). The library
# functions are exercised in this process against the mocks above; the runners as everywhere else here.
function Use-AuditLib { . (Join-Path $bench "repro_meta.ps1") }

Scenario "audit 2026-12-11 lib: what is stored is what the readers make of it (2.1.b, 2.1.d, 2.2.c, 2.5.c, 2.5.e, 2.5.f, 2.5.y)" {
  . (Join-Path $bench "repro_meta.ps1")
  Check "the library is file version 10" ($script:ReproMetaVersion -eq 10)
  $old = { param($t) [regex]::Replace($t, '<think>.*?</think>', '', 'Singleline, IgnoreCase') }
  $shapes = @("", "plain", "<think>a</think>b", "x<THINK>a</think>b<think>c</Think>d", "<think>a<think>b</think>c", "</think>a", "a<think>b", "a<think>b</think>c<think>d", "<think></think>", "q<think>1</think><think>2")
  Check "2.1.d Remove-BenchThinkBlocks returns what the lazy regex returns, on every shape" (@($shapes | Where-Object { (Remove-BenchThinkBlocks $_) -cne (& $old $_) }).Count -eq 0)
  $sw = [Diagnostics.Stopwatch]::StartNew(); $null = Remove-BenchThinkBlocks ("<think>loop " * 8000); $ms = $sw.ElapsedMilliseconds
  Check "2.1.d 8,000 opening tags that are never closed: one pass, well under 2 s" ($ms -lt 2000) ("{0} ms" -f $ms)
  Check "2.1.b final channel: the named 'final' channel of a reply whose blocks end in <|end|> (response_norm.final_channel)" ((Get-BenchFinalChannel "<|channel|>analysis<|message|>think<|end|><|start|>assistant<|channel|>final<|message|>ANSWER<|return|>") -ceq "ANSWER")
  Check "2.1.b final channel: to=user, ended by <|end|>" ((Get-BenchFinalChannel "<|channel|>analysis<|message|>t<|end|><|start|>assistant to=user<|message|> HI <|end|>") -ceq "HI")
  Check "2.1.b final channel: a text without markers is kept as it is" ((Get-BenchFinalChannel "no markers") -ceq "no markers")
  Check "2.2.c a model's own 'error: ...' is an answer; the runner's 'ERROR: ...' is not" ((Test-BenchRowAnswer ([pscustomobject]@{ ok_http = $true; response = "error: the input is empty" })) -and (-not (Test-BenchRowAnswer ([pscustomobject]@{ ok_http = $true; response = "ERROR: timed out" }))))
  $ws = Get-BenchLcppText ([pscustomobject]@{ content = "`n"; reasoning_content = "R1" })
  $both = Get-BenchLcppText ([pscustomobject]@{ content = "C"; reasoning_content = "R" })
  Check "2.5.c content that is only white space is no content: the reasoning is stored, and the field says so" ($ws.text -ceq "R1" -and $ws.field -eq "reasoning_content")
  Check "2.5.c both fields: the reasoning between <think> tags in front of the content" ($both.text -ceq "<think>R</think>C" -and $both.field -eq "reasoning_content+content")
  Check "2.5.f HTTP 200 with an error field / without choices is no reply; an ordinary reply is one" ((Get-BenchReplyProblem ([pscustomobject]@{ error = "boom" }) "ollama") -match "with an error: boom" -and (Get-BenchReplyProblem ([pscustomobject]@{ choices = @() }) "llama.cpp") -match "without choices" -and (Get-BenchReplyProblem ([pscustomobject]@{ response = "x" }) "ollama") -eq "")
  Check "2.5.e an argument with a blank is quoted for Start-Process, others are left alone" ((ConvertTo-BenchProcessArg "My Models\a.gguf") -ceq '"My Models\a.gguf"' -and (ConvertTo-BenchProcessArg "-m") -ceq "-m")
  $b = { param($v) Get-BenchRowBudget ([pscustomobject]@{ meta = [pscustomobject]@{ num_predict = $v } }) 20000 }
  Check "2.5.y a recorded budget that is not one is no budget (0); digits, whole numbers and no record as scoring.budget reads them" ((& $b (-1)) -eq 0 -and (& $b 0) -eq 0 -and (& $b 20000.5) -eq 0 -and (& $b "64k") -eq 0 -and (& $b "20000") -eq 20000 -and (& $b 32000) -eq 32000 -and (Get-BenchRowBudget ([pscustomobject]@{ meta = [pscustomobject]@{} }) 20000) -eq 20000)
  # review of these fixes (2026-12-11): every field that is there is read, as scoring.budget_problem reads them
  $bm = { param($m) Get-BenchRowBudget ([pscustomobject]@{ meta = [pscustomobject]$m }) 20000 }
  Check "2.5.y review: a damaged later field makes the row damaged although num_predict holds a budget (scoring.budget_problem); the first budget is taken when all are sound; a null field is no field" ((& $bm @{ num_predict = 20000; max_tokens = -1 }) -eq 0 -and (& $bm @{ num_predict = 20000; n_predict = "64k" }) -eq 0 -and (& $bm @{ num_predict = 2000; max_tokens = 1000 }) -eq 2000 -and (& $bm @{ num_predict = $null; n_predict = 30000 }) -eq 30000)
  # review of these fixes (2026-12-11): the runner-side cut is the first two steps of response_norm and no
  # more. Pinned to what response_norm.final_channel / _drop_think_blocks return for these texts (computed
  # with response_norm.py on 2026-12-11); the live comparison below repeats it where response_norm.py is.
  $an = "<|channel|>analysis<|message|>We need the draft ..."; $ts = "<|start|>assistant to=self<|message|>draft text"
  # integration of the fixes (2026-12-12): response_norm.final_channel of protocol v4.2 (audit 3.1.2) returns
  # such a reply as an open <think> block; this copy dropped the marker and kept the draft as text
  Check "2.1.c text/reasoning (parity with protocol v4.2): an unfinished analysis-only or to=self reply comes back from Get-BenchFinalChannel as an open <think> block, exactly as from response_norm.final_channel" ((Get-BenchFinalChannel $an) -ceq "<think>We need the draft ..." -and (Get-BenchFinalChannel $ts) -ceq "<think>draft text")
  Check "2.1.c a finished analysis block, or one with text after it, is not reasoning left open (response_norm.final_channel)" ((Get-BenchFinalChannel "<|channel|>analysis<|message|>We need<|end|>") -ceq "We need" -and (Get-BenchFinalChannel "<|channel|>analysis<|message|>x<|end|> tail") -ceq "x" -and (Get-BenchFinalChannel "<|start|>assistant<|message|>plain") -ceq "plain")
  Check "2.1.b (argued, parity): a bare </think> and the other dialects are NOT cut by Remove-BenchThinkBlocks, as response_norm._drop_think_blocks does not cut them (strip_think does, at grade time)" ((Remove-BenchThinkBlocks "reasoning here</think>answer") -ceq "reasoning here</think>answer" -and (Remove-BenchThinkBlocks "<ifm|think>r</ifm|think>answer") -ceq "<ifm|think>r</ifm|think>answer")
  $rnDir = @($RunnerDir, (Split-Path $RunnerDir -Parent)) | Where-Object { Test-Path -LiteralPath (Join-Path $_ "response_norm.py") -PathType Leaf } | Select-Object -First 1
  $py = @(Get-Command python -CommandType Application -ErrorAction SilentlyContinue)[0]
  if ($rnDir -and $py) {
    $all = @($shapes + @($an, $ts, "reasoning here</think>answer", "<ifm|think>r</ifm|think>answer", "<|channel|>analysis<|message|>think<|end|><|start|>assistant<|channel|>final<|message|>ANSWER<|return|>",
                          "<|channel|>analysis<|message|>t<|end|><|start|>assistant to=user<|message|> HI <|end|>", "no markers", "a<|message|>b<|eom|>c<|message|>d",
                          "<|channel|>analysis<|message|>We need<|end|>", "<|channel|>analysis<|message|>x<|end|> tail", "<|channel|>analysis<|message|>draft`n",
                          "<|channel|>ANALYSIS commentary<|message|>d", ((" " * 230) + "to=self<|message|>far"), ("w" + (" " * 199) + "xto=self<|message|>q"),
                          ("x" + "to=self" + (" " * 193) + "<|message|>q"), (" to=self" + (" " * 193) + "<|message|>q")))
    $in = Join-Path $sandbox "rn_parity_in.json"; [IO.File]::WriteAllText($in, (ConvertTo-Json -InputObject $all -Compress), (New-Object Text.UTF8Encoding($false)))
    $code = "import sys, json; sys.path.insert(0, sys.argv[1]); import response_norm as rn; xs = json.load(open(sys.argv[2], encoding='utf-8')); sys.stdout.write(json.dumps([[rn.final_channel(x), rn._drop_think_blocks(x)] for x in xs], ensure_ascii=True))"
    $outTxt = (@(& $py.Source -I -B -c $code $rnDir $in 2>&1) | ForEach-Object { [string]$_ }) -join ""
    $res = $null; try { $res = $outTxt | ConvertFrom-Json } catch { $res = $null }
    $bad = @()
    if ($null -ne $res) { for ($i = 0; $i -lt $all.Count; $i++) { if (((Get-BenchFinalChannel $all[$i]) -cne [string]$res[$i][0]) -or ((Remove-BenchThinkBlocks $all[$i]) -cne [string]$res[$i][1])) { $bad += $all[$i] } } }
    Check ("2.1.b / 2.1.c live parity with " + (Join-Path $rnDir "response_norm.py") + ": Get-BenchFinalChannel = final_channel and Remove-BenchThinkBlocks = _drop_think_blocks on all " + $all.Count + " shapes") (($null -ne $res) -and @($res).Count -eq $all.Count -and $bad.Count -eq 0) $(if ($null -eq $res) { $outTxt } else { ($bad -join " | ") })
    Remove-Item -LiteralPath $in -Force
  } else { Write-Output "  note: live parity with response_norm.py skipped (response_norm.py or python not found next to the runner set); the pinned checks above stand" }
  Check "2.5.e (the note corrected): only white space makes an argument quoted - a double quote is passed as it is, and no argument the runners pass can hold one" ((ConvertTo-BenchProcessArg 'a"b') -ceq 'a"b' -and (ConvertTo-BenchProcessArg "a`tb") -ceq "`"a`tb`"")
}

Scenario "audit 2026-12-11 lib: resume, completion and spelling (2.2.a, 2.2.b, 2.5.a, 2.5.b, 2.5.g, 2.5.h)" {
  . (Join-Path $bench "repro_meta.ps1")
  Clear-Bench
  $f = Join-Path $bench "results_text.jsonl"
  Add-Row "results_text.jsonl" (New-Row "text" "Qwen4:latest" "t01" $true 100 "an answer")
  $r = Get-BenchResume -ResFile $f -Model "qwen4:latest"
  Check "2.2.a rows of 'Qwen4:latest' do not count for -Model qwen4:latest: the name is .alias" ($r.done.Count -eq 0 -and $r.alias -match "Qwen4:latest")
  Check "2.2.a the refusal names letter case" ((Get-BenchResumeRefusal $f $r $false "qwen4:latest") -match "^MODEL_SPELLING .*differ only in letter case or by a trailing ':latest'")
  Check "2.2.a the maps compare their keys exactly" (-not (Get-BenchResume -ResFile $f -Model "Qwen4:latest").done.ContainsKey("qwen4:latest|t01"))
  Clear-Bench
  Add-Row "results_text.jsonl" (New-Row "text" "m-a:q4" "t01" $true 100 "x")
  Add-Row "results_text.jsonl" (New-Row "text" "m-a:q4" "t01" $true 100 "x again")
  Add-Row "results_text.jsonl" (New-Row "text" "m-a:q4" "t02" $true $null "cut by the engine")
  Add-Row "results_text.jsonl" (New-Row "text_big" "m-a:q4" "t03" $true 900 "a retry row")
  Check "2.5.a / 2.5.b distinct cells of the run's set: two rows of t01 count once, a reply without a token count counts, a retry row does not" ((Measure-BenchDoneCells -ResFile $f -Model "m-a:q4" -TestIds @("t01", "t02", "t03", "t04")) -eq 2)
  Check "2.5.h a retry row never marks a base cell done" (-not (Get-BenchResume -ResFile $f -Model "m-a:q4").done.ContainsKey("m-a:q4|t03"))
  Clear-Bench
  $row = New-Row "text" "m-a:q4" "t01" $true 10 'the reply ended in "sample'
  Add-Row "results_text.jsonl" $row
  $raw = [IO.File]::ReadAllText($f)
  $r = Get-BenchResume -ResFile $f -Sampled $true -Model "m-a:q4"
  Check "2.5.g a row without a sample index whose text ends in '""sample' is seen by a sampled run (MIXED_SAMPLES)" (($raw.IndexOf('"sample"', [StringComparison]::Ordinal) -ge 0) -and [bool]$r.mix) $r.mix
  # the other form the ruling named: the key is there, its value null
  Clear-Bench
  Add-Row "results_text.jsonl" ([ordered]@{ tier = "text"; model = "m-a:q4"; test_id = "t01"; sample = $null; ok_http = $true; eval_count = 10; response = "x" })
  $raw = [IO.File]::ReadAllText($f)
  $r = Get-BenchResume -ResFile $f -Sampled $true -Model "m-a:q4"
  Check "2.5.g a row whose key ""sample"" is there with the value null is a row without a sample index for a sampled run (MIXED_SAMPLES)" (($raw -match '"sample":null') -and ($r.mix -match "test t01, no sample index") -and ((Get-BenchResumeRefusal $f $r $true "m-a:q4") -match "^MIXED_SAMPLES ")) $r.mix
  # review of these fixes (2026-12-11): a reply a dying runner cut off is a stand failure, not an answer
  Clear-Bench
  $gone = @{ done_reason = ""; reply_cut = "runner_gone"; runner_state = "gone" }
  Add-Row "results_text.jsonl" (New-Row "text" "m-a:q4" "t01" $true 100 "an answer" @{ done_reason = "stop" })
  Add-Row "results_text.jsonl" (New-Row "text" "m-a:q4" "t02" $true $null "PARTIAL TEXT" $gone)
  Add-Row "results_text.jsonl" (New-Row "text" "m-a:q4" "t03" $true $null "PARTIAL TEXT" $gone)
  Add-Row "results_text.jsonl" (New-Row "text" "m-a:q4" "t03" $true 100 "a later answer" @{ done_reason = "stop" })
  Add-Row "results_text.jsonl" (New-Row "text" "m-a:q4" "t04" $true 100 "an answer" @{ done_reason = "stop" })
  Add-Row "results_text.jsonl" (New-Row "text" "m-a:q4" "t04" $true $null "PARTIAL TEXT" $gone)
  Add-Row "results_text.jsonl" (New-Row "text" "m-a:q4" "t05" $true $null "looping 1111" @{ done_reason = ""; reply_cut = "repeat_guard"; runner_state = "loaded" })
  $cnt = Get-BenchCellCount -ResFile $f -Model "m-a:q4" -TestIds @("t01", "t02", "t03", "t04", "t05", "t06")
  Check "review: a cell whose FIRST answer row is runner_gone is named (.gone) - t02, and t03 although a later row answered; t04 (answered first) and t05 (the model's own cut) are not" ($cnt.done -eq 5 -and ((@($cnt.gone) -join ",") -ceq "t02,t03") -and (Measure-BenchDoneCells -ResFile $f -Model "m-a:q4" -TestIds @("t01", "t02", "t03", "t04", "t05", "t06")) -eq 5) ((@($cnt.gone) -join ",") + " / " + $cnt.done)
  Check "review: the resume still takes such a row as the cell's row (the readers do too), so no later run draws it again" ((Get-BenchResume -ResFile $f -Model "m-a:q4").done.ContainsKey("m-a:q4|t02"))
  $line = Format-BenchRunnerGone "text" "m-a:q4" @($cnt.gone) 6 $f
  Check "review: the RUNNER GONE line names the count, the file and the cells, and holds none of the words other checks wait for" ($line -match "^RUNNER GONE !! text m-a:q4 - 2 of the 6 cell\(s\) " -and $line -match "move these rows out of results_text\.jsonl" -and $line -match ": t02, t03$" -and $line -notmatch "ALL DONE|NO USABLE ROWS|PARTIAL ROWS") $line
  Clear-Bench
  Add-Row "results_text.jsonl" ([ordered]@{ tier = "text"; model = "m-a:q4"; test_id = "t01"; sample = 1; ok_http = $true; eval_count = $null; response = "P"; meta = $gone })
  Add-Row "results_text.jsonl" ([ordered]@{ tier = "text"; model = "m-a:q4"; test_id = "t01"; sample = 2; ok_http = $true; eval_count = 100; response = "A"; meta = @{ done_reason = "stop" } })
  $cnt = Get-BenchCellCount -ResFile $f -Model "m-a:q4" -TestIds @("t01") -Sampled $true -Samples 2 -Tier "text"
  Check "review: sampled - the sample whose row is runner_gone is named by its index" ($cnt.done -eq 2 -and ((@($cnt.gone) -join ",") -ceq "t01 sample 1")) ((@($cnt.gone) -join ","))
  Clear-Bench
}

Scenario "audit 2026-12-11 lib: stand handling and the sampler record (2.5.i, 2.5.k, 2.5.l, 2.5.o, 2.5.p, 2.5.q, 2.5.r, 2.5.aa, 2.5.d)" {
  . (Join-Path $bench "repro_meta.ps1")
  Reset-Mock
  $keepEnv = @{ cvd = $env:CUDA_VISIBLE_DEVICES; order = $env:CUDA_DEVICE_ORDER }
  # 2.5.k / 2.5.i: a failed /api/show or /api/version is asked again; num_ctx after character 400 is read
  $global:AuxOrigIrm = ${function:global:Invoke-RestMethod}
  $global:AuxFailShow = 1; $global:AuxFailVersion = 1
  try {
    Set-Item -Path function:global:Invoke-RestMethod -Value {
      param([Parameter(Position = 0)][string]$Uri, $Method, $Body, $ContentType, $TimeoutSec)
      if (($Uri -like "*/api/show") -and ($global:AuxFailShow -gt 0)) { $global:AuxFailShow--; throw "(500) Internal Server Error (simulated)" }
      if (($Uri -like "*/api/version") -and ($global:AuxFailVersion -gt 0)) { $global:AuxFailVersion--; throw "Unable to connect (simulated)" }
      if ($Uri -like "*/api/show") { return [pscustomobject]@{ parameters = ((("stop `"<|unused_token_with_a_long_name|>`"`n") * 30) + "num_ctx 65536`n") } }
      return (& $global:AuxOrigIrm -Uri $Uri -Method $Method -Body $Body -ContentType $ContentType -TimeoutSec $TimeoutSec)
    }
    $d1 = Get-BenchOllamaDeclared "m-a:q4"; $d2 = Get-BenchOllamaDeclared "m-a:q4"
    Check "2.5.k a failed /api/show is not kept: the next row asks again and gets the answer" ((-not $d1.ok) -and $d2.ok)
    Check "2.5.i num_ctx declared after character 400 of the PARAMETER text is in the parsed lines (bench_v2.ps1 reads those)" ($d2.text.Length -le 403 -and $d2.text -notmatch "num_ctx" -and $d2.params["num_ctx"] -eq "65536") $d2.text.Length
    $v1 = Get-ReproOllamaVersion; $v2 = Get-ReproOllamaVersion
    Check "2.5.k a failed /api/version is not kept either" ($v1 -eq "?" -and $v2 -eq "0.99.0") ("{0} / {1}" -f $v1, $v2)
  } finally { Set-Item -Path function:global:Invoke-RestMethod -Value $global:AuxOrigIrm }
  Check "2.5.i bench_v2.ps1 takes num_ctx from the parsed lines, not from the cut text" (((Get-FileText "bench_v2.ps1") -notmatch 'model_params"\]\s*-match\s*''[^'']*num_ctx') -and ((Get-FileText "bench_v2.ps1") -match '\.params\.ContainsKey\("num_ctx"\)'))
  # 2.5.l
  $cd = Join-Path $sandbox "cardtest"; $null = New-Item -ItemType Directory -Force -Path $cd
  [IO.File]::WriteAllText((Join-Path $cd "vendor_cards.json"), '{"cards":[{"model":"m-a:q4","url":"https://example.invalid/card","date":"2026-12-01","sampler":{"top_k":20.0,"temperature":0.6}}]}')
  $card = Get-BenchVendorCard "m-a:q4" $cd
  Check "2.5.l a whole-number top_k of a card is handed over as an integer (20, never 20.0)" ((-not $card.error) -and ($card["sampler"]["top_k"] -is [long]) -and ($card["sampler"]["top_k"] -eq 20) -and ((@{ k = $card["sampler"]["top_k"] } | ConvertTo-Json -Compress) -ceq '{"k":20}')) ($card | ConvertTo-Json -Compress -Depth 4)
  # 2.5.d: a card with nothing the agentic endpoint can carry asks the harness nothing
  $onlyK = [ordered]@{ sampler = [ordered]@{ top_k = [long]20 } }
  Check "2.5.d a card that gives only top_k sends nothing on Ollama's OpenAI-compatible endpoint, and bench_v2.ps1 asks the harness only for a card that sends something" (((Split-BenchVendorCard $onlyK "ollama" "openai").send.Count -eq 0) -and ((Get-FileText "bench_v2.ps1") -match 'if \(\$card -and \(\(Split-BenchVendorCard \$card \$engine \$cardEndpoint\)\.send\.Count -gt 0\)\)'))
  # 2.5.o
  $global:AuxMock.loaded = "x"; $global:AuxMock.serverCvd = "1"
  $busy = Wait-BenchGpuIdle 3
  $global:AuxMock.loaded = $null
  $idle = Wait-BenchGpuIdle 3
  Check "2.5.o a card still holding a model is not taken for drained: the reading says so, and the rows would say idle_not_drained" (($busy["drained"] -eq $false) -and (Test-BenchIdleNotDrained $busy) -and ($idle["drained"] -eq $true) -and (-not (Test-BenchIdleNotDrained $idle)))
  # 2.5.r
  $e400 = "The remote server returned an error: (400) Bad Request."
  $e500 = "The remote server returned an error: (500) Internal Server Error."
  Check "2.5.r before the model was ever in place, an HTTP error that names no memory gives up nothing (400, and a 500 such as a template error)" ((Get-BenchFallbackReason -GpuPct -1 -CallErr $e400 -RunnerState "gone" -WasLoaded $false) -eq "" -and (Get-BenchFallbackReason -GpuPct -1 -CallErr ($e500 + ' {"error":"template: :1: unexpected EOF"}') -RunnerState "gone" -WasLoaded $false) -eq "")
  Check "2.5.r ... a 500 whose body says the model does not fit or its runner died loading does" ((Get-BenchFallbackReason -GpuPct -1 -CallErr ($e500 + ' {"error":"model requires more system memory (40.1 GiB) than is available (31.2 GiB)"}') -RunnerState "gone" -WasLoaded $false) -match "call failed" -and (Get-BenchFallbackReason -GpuPct -1 -CallErr ($e500 + ' {"error":"llama runner process has terminated: exit status 0xc0000409"}') -RunnerState "gone" -WasLoaded $false) -match "call failed")
  Check "2.5.r ... a failure that is no HTTP answer, and any failure after the model was in place, fall back as before" ((Get-BenchFallbackReason -GpuPct -1 -CallErr "Unable to connect to the remote server" -RunnerState "unknown" -WasLoaded $false) -match "does not answer" -and (Get-BenchFallbackReason -GpuPct -1 -CallErr $e500 -RunnerState "gone" -WasLoaded $true) -match "no longer loaded")
  # review of these fixes (2026-12-11): the load-failure wordings the reviewer named, and an HTTP 200 that is no reply
  $fb = { param($err, [bool]$loaded = $false) Get-BenchFallbackReason -GpuPct -1 -CallErr $err -RunnerState "gone" -WasLoaded $loaded }
  Check "2.5.r review: a runner that died or never came up while loading falls back - 'no longer running', 'unexpectedly stopped', 'timed out waiting for llama runner to start'" ((& $fb ($e500 + ' {"error":"llama runner process no longer running: -1 "}')) -match "call failed" -and (& $fb ($e500 + ' {"error":"timed out waiting for llama runner to start - progress 0.00 - "}')) -match "call failed" -and (& $fb 'HTTP 200 with an error: model runner has unexpectedly stopped, this may be due to resource limitations or an internal error') -match "call failed")
  Check "2.5.r review: an HTTP 200 that is no reply is an answer of the server - before the load it gives up nothing unless it names memory; after the load it falls back as before" ((& $fb 'HTTP 200 with an error: template: :1:2: executing "" at <.Foo>: unknown') -eq "" -and (& $fb "HTTP 200 without a reply") -eq "" -and (& $fb 'HTTP 200 with an error: cudaMalloc failed: out of memory') -match "call failed" -and (& $fb 'HTTP 200 with an error: template error' $true) -match "no longer loaded")
  $er = New-Object System.Management.Automation.ErrorRecord((New-Object System.Net.WebException($e500)), "selftest", [System.Management.Automation.ErrorCategory]::InvalidOperation, $null)
  $er.ErrorDetails = New-Object System.Management.Automation.ErrorDetails(('{"error":"model requires more system memory' + "`n" + ' than is available"}'))
  $plain = New-Object System.Management.Automation.ErrorRecord((New-Object System.Net.WebException("The operation has timed out.")), "selftest", [System.Management.Automation.ErrorCategory]::OperationTimeout, $null)
  Check "2.5.r Get-BenchCallError: the message, then the server's error body (white space collapsed); a call without a body keeps its message as it was" ((Get-BenchCallError $er) -ceq ($e500 + ' {"error":"model requires more system memory than is available"}') -and (Get-BenchCallError $plain) -ceq "The operation has timed out.") (Get-BenchCallError $er)
  # 2.5.q / 2.5.p: the llama.cpp fallback
  $P = New-BenchLcppPlacement -Model "unit" -Gguf $GGUF -Requested "auto" -Ctx 4096 -SrvExe $fakeSrv -SrvArgs @("-m", $GGUF) -BenchDir $bench -What "unit" -Polls 2
  $P.cur = "1"; $global:AuxMock.serverCvd = "1"; $global:AuxMock.lcppUp = { param($cvd) $cvd -ne "1" }
  $rec = [ordered]@{ ok_http = $true; response = "cut"; eval_count = $null; tok_s = 0; meta = [ordered]@{ devices = "1" } }
  $none = Invoke-BenchLcppFallback -P $P -Rec $rec -CallErr $null -TimedOut $false -TestId "u1" -Meta ([ordered]@{ done_reason = "stop" })
  $cut = Invoke-BenchLcppFallback -P $P -Rec $rec -CallErr $null -TimedOut $false -TestId "u1" -Meta ([ordered]@{ reply_cut = "runner_gone"; runner_state = "gone" })
  Check "2.5.q a finished reply does not fall back; a reply cut with the server gone does, onto both cards" (($null -eq $none) -and $cut -and $cut.repeat -and $P.cur -eq "0,1" -and $P.fallbackWhy -match "mid-generation")
  $P2 = New-BenchLcppPlacement -Model "unit" -Gguf $GGUF -Requested "auto" -Ctx 4096 -SrvExe $fakeSrv -SrvArgs @("-m", $GGUF) -BenchDir $bench -What "unit" -Polls 2
  $P2.cur = "1"; $P2.vramLoaded = "0, 524 | 1, 19212"; $P2.smi = "0, 524 | 1, 19212"; $P2.srvDefaults = "temperature 0.8"; $P2.placementNote = "a note"
  $global:AuxMock.lcppUp = { param($cvd) $false }
  $dead = Invoke-BenchLcppFallback -P $P2 -Rec $rec -CallErr "The underlying connection was closed" -TimedOut $false -TestId "u2" -Meta ([ordered]@{})
  Check "2.5.p a restart that fails leaves no reading of the dead server in the rows, and no row claims a fallback that did not happen" ($dead -and (-not $dead.repeat) -and $P2.vramLoaded -eq "?" -and $P2.smi -eq "" -and $P2.srvDefaults -eq "?" -and $P2.placementNote -eq "" -and $P2.fallbackWhy -eq "") ($P2.fallbackWhy)
  $disc = Join-Path $bench "discarded_attempts.jsonl"; if (Test-Path -LiteralPath $disc) { Remove-Item -LiteralPath $disc -Force }
  $env:CUDA_VISIBLE_DEVICES = $keepEnv.cvd; $env:CUDA_DEVICE_ORDER = $keepEnv.order
  Reset-Mock
  # 2.5.aa
  $res = & {
    $keepC = [Threading.Thread]::CurrentThread.CurrentCulture
    try {
      [Threading.Thread]::CurrentThread.CurrentCulture = [Globalization.CultureInfo]::GetCultureInfo("de-DE")
      $probe = ("{0}" -f 0.95)
      $si = New-BenchSamplerInfo -Engine "llama.cpp" -Sent @{} -Declared @{ ok = $true; params = @{ temperature = "0.7" }; other = $null; text = "temperature 0.7" } -Props @{ ok = $true; values = @{ temperature = 0.95; top_k = 40; top_p = 0.9; min_p = 0.05; repeat_penalty = 1.0 } }
      @{ probe = $probe; note = (@($si.notes) -join "; ") }
    } finally { [Threading.Thread]::CurrentThread.CurrentCulture = $keepC }
  }
  Check "2.5.aa under a decimal-comma locale the note writes 0.95, not 0,95" (($res.probe -eq "0,95") -and ($res.note -match "the server reports 0\.95") -and ($res.note -notmatch "0,95")) $res.note
}

Scenario "audit 2026-12-11 runners: what a base runner stores and when it says ALL DONE (2.2.a, 2.4.a, 2.5.a, 2.5.f, 2.5.r, 2.5.s, 2.5.t, 1.3.a)" {
  # 2.5.a: a reply the engine cut (no token count) is the cell's answer; the run is complete
  Clear-Bench; Reset-Mock
  $global:AuxMock.reply["t02"] = [pscustomobject]@{ response = "partial answer"; thinking = $null; done_reason = ""; eval_count = $null; eval_duration = $null; total_duration = 1000000000 }
  $global:AuxMock.reply["t01"] = [pscustomobject]@{ response = "A"; thinking = ("x" * 15000); done_reason = "stop"; eval_count = 100; eval_duration = 2000000000; total_duration = 3000000000 }
  Invoke-Runner "bench_new_text.ps1" @{ Model = "m-a:q4" }
  $log = Get-LogText "run_newtext.log"; $rows = @(Get-Rows "results_text.jsonl")
  Check "2.5.a a reply the engine cut is an answer: ALL DONE, no PARTIAL ROWS" (($log -match "ALL DONE") -and ($log -notmatch "PARTIAL ROWS") -and $rows.Count -eq 4) ($log -split "`n" | Select-Object -Last 2)
  $r1 = @($rows | Where-Object { $_.test_id -eq "t01" })[0]
  Check "1.3.a an answer with reasoning: the answer is stored, the last 12,000 characters of the reasoning are in meta.thinking_tail" ($r1.response -ceq "A" -and ([string]$r1.meta.thinking_tail).Length -eq 12000 -and $r1.meta.thinking_chars -eq 15000)
  Check "1.3.a a reply without reasoning carries no thinking_tail" (@($rows | Where-Object { $_.test_id -ne "t01" -and $null -ne $_.meta.thinking_tail }).Count -eq 0)
  # 2.5.f
  Clear-Bench; Reset-Mock
  $global:AuxMock.reply["t03"] = [pscustomobject]@{ error = "model runner has unexpectedly stopped" }
  Invoke-Runner "bench_new_text.ps1" @{ Model = "m-a:q4" }
  $r3 = @(@(Get-Rows "results_text.jsonl") | Where-Object { $_.test_id -eq "t03" })
  Check "2.5.f HTTP 200 with an error field is an ERROR row, not an empty answer" ($r3.Count -eq 1 -and $r3[0].ok_http -eq $false -and ([string]$r3[0].response).StartsWith("ERROR: HTTP 200 with an error: model runner has unexpectedly stopped")) ($r3 | ConvertTo-Json -Compress -Depth 3)
  # 2.2.a
  Clear-Bench; Reset-Mock
  Add-Row "results_text.jsonl" (New-Row "text" "M-A:q4" "t01" $true 100 "stored under another letter case")
  Invoke-Runner "bench_new_text.ps1" @{ Model = "m-a:q4" }
  Check "2.2.a rows under the name in another letter case: MODEL_SPELLING, nothing sent, nothing written" (((Get-LogText "run_newtext.log") -match "MODEL_SPELLING") -and @(Get-Gen).Count -eq 0 -and @(Get-Rows "results_text.jsonl").Count -eq 1)
  # 2.4.a
  Clear-Bench; Reset-Mock
  $tf = Join-Path $bench "tests_text.json"; $keepT = [IO.File]::ReadAllText($tf)
  try {
    Write-Json $tf @{ tests = @(@{ id = "t01"; prompt = ("PROMPT t01 costs 5 " + [char]0x20AC) }) }
    Invoke-Runner "bench_new_text.ps1" @{ Model = "m-a:q4" }
    $sent = @($global:AuxMock.http | Where-Object { $_.uri -like "*/api/generate" } | ForEach-Object { [string]$_.body })
    Check "2.4.a the euro sign goes on the wire as a JSON escape: the body is ASCII" ($sent.Count -eq 1 -and $sent[0] -match '\\u20ac' -and $sent[0] -notmatch '[^\x00-\x7F]') $sent[0]
  } finally { [IO.File]::WriteAllText($tf, $keepT) }
  # 2.4.a in every runner that sends a prompt (review of the fixes, integration 2026-12-12): bench_lcpp_wtf.ps1,
  # retrunc_lcpp.ps1 and retrunc_lcpp_coding.ps1 sent the plain ConvertTo-Json string, so a character outside ASCII
  # reached llama-server as '?'. Every request body made with ConvertTo-Json -Depth 6 goes through ConvertTo-BenchAsciiJson.
  $plain = @()
  foreach ($f in @("bench_new_model.ps1", "bench_new_text.ps1", "bench_new_reason.ps1", "bench_lcpp_suite.ps1", "bench_lcpp_wtf.ps1",
                   "bench_wtf.ps1", "bench_speed.ps1", "bench_v2.ps1", "retrunc_coding.ps1", "retrunc_lcpp.ps1", "retrunc_lcpp_coding.ps1",
                   "runbench_retrunc.ps1")) {
    $n = 0
    foreach ($ln in ((Get-FileText $f) -split "`n")) { $n++; if ($ln -match 'ConvertTo-Json -Depth 6' -and $ln -notmatch 'ConvertTo-BenchAsciiJson') { $plain += ("{0}:{1}" -f $f, $n) } }
  }
  Check "2.4.a every runner that sends a prompt passes each body made by ConvertTo-Json -Depth 6 through ConvertTo-BenchAsciiJson" ($plain.Count -eq 0) ($plain -join ", ")
  # 2.5.s
  Clear-Bench; Reset-Mock
  Invoke-Runner "bench_new_text.ps1" @{ Model = "absent:q4" }
  $st = @($global:AuxMock.starts)
  Check "2.5.s PULL_FAILED frees the stand: the daemon is started again on both cards, its environment removed" (((Get-LogText "run_newtext.log") -match "PULL_FAILED") -and $st.Count -eq 2 -and $st[$st.Count - 1].cvd -eq "0,1" -and @(Get-Rows "results_text.jsonl").Count -eq 0) ("starts {0}" -f $st.Count)
  # 2.5.t
  Clear-Bench; Reset-Mock
  $global:AuxOrigIrm = ${function:global:Invoke-RestMethod}
  try {
    Set-Item -Path function:global:Invoke-RestMethod -Value {
      param([Parameter(Position = 0)][string]$Uri, $Method, $Body, $ContentType, $TimeoutSec)
      if ($Uri -like "*/api/version") { throw "Unable to connect to the remote server (simulated)" }
      return (& $global:AuxOrigIrm -Uri $Uri -Method $Method -Body $Body -ContentType $ContentType -TimeoutSec $TimeoutSec)
    }
    Invoke-Runner "bench_new_text.ps1" @{ Model = "m-a:q4" }
  } finally { Set-Item -Path function:global:Invoke-RestMethod -Value $global:AuxOrigIrm }
  $log = Get-LogText "run_newtext.log"
  Check "2.5.t a daemon that does not come up is SERVE_FAILED, not PULL_FAILED; nothing is sent" (($log -match "SERVE_FAILED") -and ($log -notmatch "PULL_FAILED") -and @(Get-Gen).Count -eq 0) ($log -split "`n" | Select-Object -Last 2)
  # 2.5.r: the first cell fails before the model was ever in place
  foreach ($case in @(@{ err = "The remote server returned an error: (500) Internal Server Error."; fb = $false }, @{ err = "The remote server returned an error: (500) Internal Server Error. cudaMalloc failed: out of memory"; fb = $true })) {
    Clear-Bench; Reset-Mock
    $global:AuxFirstErr = $case.err
    $global:AuxMock.gen = { param($o) $tid = ([string]$o.prompt -replace '^PROMPT ', '')
      if (($tid -eq "t01") -and $global:AuxFirstErr -and ($global:AuxMock.serverCvd -eq "1")) { $global:AuxMock.loaded = $null; $x = $global:AuxFirstErr; $global:AuxFirstErr = $null; throw $x }
      return [pscustomobject]@{ response = "ANSWER " + $tid; thinking = $null; done_reason = "stop"; eval_count = 100; eval_duration = 2000000000; total_duration = 3000000000 } }
    Invoke-Runner "bench_new_text.ps1" @{ Model = "m-a:q4" }
    $rows = @(Get-Rows "results_text.jsonl"); $log = Get-LogText "run_newtext.log"
    $r1 = @($rows | Where-Object { $_.test_id -eq "t01" })
    if ($case.fb) {
      Check "2.5.r a 500 that names memory on the first cell: AUTO-FALLBACK, the cell repeated on both cards" (($log -match "AUTO-FALLBACK t01") -and $r1.Count -eq 1 -and $r1[0].ok_http -eq $true -and $r1[0].meta.devices -eq "0,1") ($r1 | ConvertTo-Json -Compress -Depth 3)
    } else {
      Check "2.5.r a 500 that names no memory on the first cell: the cell's ERROR row, no fallback, every row on the one card" (($log -notmatch "AUTO-FALLBACK") -and $r1.Count -eq 1 -and $r1[0].ok_http -eq $false -and ([string]$r1[0].response).StartsWith("ERROR: ") -and @($rows | Where-Object { $_.meta.devices -eq "1" }).Count -eq $rows.Count -and $rows.Count -eq 4) ($r1 | ConvertTo-Json -Compress -Depth 3)
    }
  }
  Reset-Mock; Clear-Bench
}

# Review of the audit fixes (2026-12-11): the first version of 2.5.a counted a cell whose row is a reply a
# dying runner cut off (meta.reply_cut runner_gone) as done, so a run in which the runner died under every
# cell said ALL DONE. On 931675d eval_count > 0 had kept such rows out. An explicit device list, so that
# no fallback repeats the cell.
Scenario "audit 2026-12-11 review runners: a reply a dying runner cut off is a stand failure - RUNNER GONE, not counted as done (2.5.a / 2.5.b)" {
  $partial = "PARTIAL TEXT cut when the runner di"
  foreach ($c in @($ALLR | Where-Object { @("bench_new_model.ps1", "bench_new_text.ps1", "bench_new_reason.ps1", "bench_lcpp_suite.ps1") -contains $_.name })) {
    $who = $c.name; $n = $c.ids.Count; $second = $c.ids[1]
    $mq = [regex]::Escape($c.model)
    # (a) the runner dies under every cell
    Clear-Bench; Clear-Side; Reset-Mock; $global:AuxGenN = 0; $global:AuxDead = $false; $global:AuxGoneAt = 0
    $global:AuxMock.gen = { param($o) $global:AuxGenN++
      if (($global:AuxGoneAt -eq 0) -or ($global:AuxGenN -eq $global:AuxGoneAt)) { $global:AuxMock.loaded = $null; return [pscustomobject]@{ response = "PARTIAL TEXT cut when the runner di"; thinking = $null } }
      & $global:OkGen $global:AuxGenN }
    $global:AuxMock.lcppUp = { param($cvd) -not $global:AuxDead }
    $global:AuxMock.chat = { param($o) $global:AuxGenN++
      if (($global:AuxGoneAt -eq 0) -or ($global:AuxGenN -eq $global:AuxGoneAt)) { $global:AuxDead = $true; return [pscustomobject]@{ choices = @([pscustomobject]@{ finish_reason = $null; message = [pscustomobject]@{ content = "PARTIAL TEXT cut when the runner di"; reasoning_content = $null } }); usage = [pscustomobject]@{ completion_tokens = $null } } }
      $global:AuxDead = $false; & $global:OkChat $global:AuxGenN }
    Invoke-Runner $c.name ($c.p + @{ Devices = "0,1" })
    $rows = Get-NewRows $c; $log = Get-LogText $c.log
    Check "${who}: every cell's row is the cut reply, marked runner_gone" ($rows.Count -eq $n -and @($rows | Where-Object { $_.ok_http -eq $true -and $_.response -ceq $partial -and $_.meta.reply_cut -eq "runner_gone" }).Count -eq $n) (($rows | Select-Object -First 1 | ForEach-Object { $_.meta | ConvertTo-Json -Compress -Depth 3 }))
    Check "${who}: the runner died under every cell -> RUNNER GONE names all of them, NO USABLE ROWS, no ALL DONE (as on 931675d)" ($log -match ("RUNNER GONE !! \S+ {0} - {1} of the {1} cell\(s\)" -f $mq, $n) -and $log -match "NO USABLE ROWS" -and $log -notmatch "\] ALL DONE ") ($log -split "`n" | Select-Object -Last 3 | Out-String)
    # (b) the runner dies under the second cell only
    Clear-Bench; Clear-Side; Reset-Mock; $global:AuxGenN = 0; $global:AuxDead = $false; $global:AuxGoneAt = 2
    $global:AuxMock.gen = { param($o) $global:AuxGenN++
      if (($global:AuxGoneAt -eq 0) -or ($global:AuxGenN -eq $global:AuxGoneAt)) { $global:AuxMock.loaded = $null; return [pscustomobject]@{ response = "PARTIAL TEXT cut when the runner di"; thinking = $null } }
      & $global:OkGen $global:AuxGenN }
    $global:AuxMock.lcppUp = { param($cvd) -not $global:AuxDead }
    $global:AuxMock.chat = { param($o) $global:AuxGenN++
      if (($global:AuxGoneAt -eq 0) -or ($global:AuxGenN -eq $global:AuxGoneAt)) { $global:AuxDead = $true; return [pscustomobject]@{ choices = @([pscustomobject]@{ finish_reason = $null; message = [pscustomobject]@{ content = "PARTIAL TEXT cut when the runner di"; reasoning_content = $null } }); usage = [pscustomobject]@{ completion_tokens = $null } } }
      $global:AuxDead = $false; & $global:OkChat $global:AuxGenN }
    Invoke-Runner $c.name ($c.p + @{ Devices = "0,1" })
    $rows = Get-NewRows $c; $log = Get-LogText $c.log
    $goneIds = @($rows | Where-Object { $_.meta.reply_cut -eq "runner_gone" } | ForEach-Object { [string]$_.test_id })
    Check "${who}: one cell cut by a dying runner -> RUNNER GONE names it, PARTIAL ROWS $($n - 1)/$n, then ALL DONE (as on 931675d)" ($goneIds.Count -eq 1 -and $log -match ("(?m)RUNNER GONE !! \S+ {0} - 1 of the {1} cell\(s\) .*: {2}$" -f $mq, $n, [regex]::Escape($goneIds[0])) -and $log -match ("PARTIAL ROWS !! \S+ {0} - {1}/{2} usable" -f $mq, ($n - 1), $n) -and $log -match "\] ALL DONE ") ($log -split "`n" | Select-Object -Last 4 | Out-String)
    # (c) the same command again: nothing is drawn again (the resume takes the row), and the line says it again
    Reset-Mock; $global:AuxGenN = 0
    Invoke-Runner $c.name ($c.p + @{ Devices = "0,1" })
    $log2 = Get-LogText $c.log
    Check "${who}: run again, nothing is generated and RUNNER GONE is said again - the rows have to be moved out by hand" (@(Get-Gen).Count -eq 0 -and @(($log2 -split "`n") | Where-Object { $_ -match "RUNNER GONE !!" }).Count -eq 2) ([string]@(Get-Gen).Count)
  }
  $global:AuxDead = $false; $global:AuxGoneAt = 0
  Reset-Mock; Clear-Bench; Clear-Side
}

# Final check of the merged fixes (2026-12-12): 2.5.q end to end in the llama.cpp suite runner. The
# scenario "lib: stand handling ..." gives Invoke-BenchLcppFallback a meta made by hand, and the RUNNER
# GONE scenario above runs on -Devices 0,1, where no fallback is possible - so neither saw that
# bench_lcpp_suite.ps1 passed -Meta $meta, a variable that exists only inside its New-Cell: read in the
# loop it was $null, the cut reply was stored as the cell's row and the run moved to both cards one cell
# later, on the failed call that followed. The other three llama.cpp runners set $meta in their own loop
# (the placement scenario above). Here: -Devices auto puts the model on the 32 GB card alone, the server
# answers the second cell with an HTTP 200 without a token count and without a finish reason, and is
# gone; a call to the dead server fails. bench_v2.ps1 runs its single-turn suites on llama.cpp through
# the same runner.
Scenario "audit 2026-12-11 final check: llama.cpp suite runner on -Devices auto - a reply cut with the server gone moves the run to both cards and repeats THAT cell (2.5.q)" {
  $partial = "PARTIAL TEXT cut when the server di"
  foreach ($c in @($ALLR | Where-Object { $_.eng -eq "lcpp" -and @("bench_lcpp_suite.ps1", "bench_v2.ps1") -contains $_.name })) {
    $who = $c.name + $(if ($c.name -eq "bench_v2.ps1") { " (lcpp)" } else { "" }); $n = $c.ids.Count; $second = $c.ids[1]
    Clear-Bench; Clear-Side; Reset-Mock; & $c.seed
    $global:AuxGenN = 0; $global:AuxDead = $false
    $global:AuxMock.lcppUp = { param($cvd) -not ($global:AuxDead -and $cvd -eq "1") }
    $global:AuxMock.chat = { param($o) $global:AuxGenN++
      if ($global:AuxDead -and $global:AuxMock.serverCvd -eq "1") { throw (New-Object System.Net.WebException("Unable to connect to the remote server", [System.Net.WebExceptionStatus]::ConnectFailure)) }
      if ($global:AuxGenN -eq 2 -and $global:AuxMock.serverCvd -eq "1") { $global:AuxDead = $true; return [pscustomobject]@{ choices = @([pscustomobject]@{ finish_reason = $null; message = [pscustomobject]@{ content = "PARTIAL TEXT cut when the server di"; reasoning_content = $null } }); usage = [pscustomobject]@{ completion_tokens = $null } } }
      & $global:OkChat $global:AuxGenN }
    Invoke-Runner $c.name $c.p
    $rows = Get-NewRows $c; $log = Get-LogText $c.log; $g = @(Get-Gen)
    Check "${who}: one row per cell, none of them the cut reply or an ERROR row" ($rows.Count -eq $n -and @($rows | Where-Object { $_.response -ceq $partial -or $_.ok_http -ne $true -or ([string]$_.response).StartsWith("ERROR:") }).Count -eq 0) ((@($rows | ForEach-Object { [string]$_.response })) -join " / ")
    Check "${who}: the cut cell itself was sent again, on both cards - requests: first cell and the cut one on card 1, then the cut one again and the rest on 0,1" ((@($g | ForEach-Object { $_.test + "@" + $_.cvd }) -join " ") -ceq ((@($c.ids[0] + "@1", $second + "@1") + @($c.ids | Select-Object -Skip 1 | ForEach-Object { $_ + "@0,1" })) -join " ")) ((@($g | ForEach-Object { $_.test + "@" + $_.cvd })) -join " ")
    Check "${who}: server starts: one card, then both" ((Get-StartCvds) -eq "1 0,1") (Get-StartCvds)
    Check "${who}: the cell before keeps the card it ran on; the repeated cell holds a complete answer from both cards" ($rows.Count -eq $n -and $rows[0].meta.devices -eq "1" -and $null -eq $rows[0].meta.auto_fallback -and $rows[1].test_id -eq $second -and $rows[1].ok_http -eq $true -and $rows[1].eval_count -eq 100 -and $rows[1].meta.done_reason -eq "stop" -and $null -eq $rows[1].meta.reply_cut -and $rows[1].meta.devices -eq "0,1") $(if ($rows.Count -gt 1) { $rows[1] | ConvertTo-Json -Compress -Depth 4 } else { [string]$rows.Count })
    $d = $(if ($rows.Count -gt 1) { $rows[1].meta.discarded_attempt } else { $null })
    Check "${who}: the repeated row says what it replaces: the cut reply on card 1, the server gone" (($null -ne $d) -and $d.reason -match "mid-generation" -and $d.devices -eq "1" -and $d.ok_http -eq $true -and $null -eq $d.eval_count -and $d.runner_state -eq "gone" -and $d.reply_cut -eq "runner_gone" -and $d.kept_in -eq "discarded_attempts.jsonl") $(if ($rows.Count -gt 1) { $rows[1].meta | ConvertTo-Json -Compress -Depth 4 } else { "" })
    Check "${who}: every row from the repeat on says why it ran on both cards; one row carries the marker" (@($rows | Select-Object -Skip 1 | Where-Object { $_.meta.devices -eq "0,1" -and $_.meta.auto_fallback -match ("^" + [regex]::Escape($second) + ": .*mid-generation") }).Count -eq ($n - 1) -and @($rows | Where-Object { $null -ne $_.meta.discarded_attempt }).Count -eq 1)
    $disc = @(Get-Disc)
    Check "${who}: the cut reply is kept with its text, outside the results file" ($disc.Count -eq 1 -and $disc[0].test_id -eq $second -and $disc[0].response -ceq $partial -and $disc[0].meta.devices -eq "1" -and $disc[0].meta.reply_cut -eq "runner_gone" -and $disc[0].discard_reason -match "mid-generation") (($disc | Select-Object -First 1 | ConvertTo-Json -Compress -Depth 4))
    Check "${who}: logged once, naming the cell; no INCOMPLETE REPLY, no RUNNER GONE, ALL DONE" (@(($log -split "`n") | Where-Object { $_ -match ("AUTO-FALLBACK " + [regex]::Escape($second) + ": .*mid-generation") }).Count -eq 1 -and @(($log -split "`n") | Where-Object { $_ -match "AUTO-FALLBACK" }).Count -eq 1 -and $log -notmatch "INCOMPLETE REPLY" -and $log -notmatch "RUNNER GONE" -and $log -match "\] ALL DONE ") ($log -split "`n" | Select-Object -Last 4 | Out-String)
    Check "${who}: the stderr of the dead server is kept" ((Test-Path -LiteralPath (Join-Path $bench "lcpp_err_onecard.log")) -and [IO.File]::ReadAllText((Join-Path $bench "lcpp_err_onecard.log")) -eq "stderr of the server started with CUDA_VISIBLE_DEVICES=1")
  }
  $global:AuxDead = $false
  Reset-Mock; Clear-Bench; Clear-Side
}

# Review of the audit fixes (2026-12-11): 2.2.b at the level the verdict asked for - the agentic suite of
# bench_v2.ps1 refuses a case variant before the harness is called.
Scenario "audit 2026-12-11 review: bench_v2.ps1 -Suite agentic refuses a model name in another letter case before the harness or the stand is touched (2.2.b)" {
  Clear-Bench; Reset-Mock
  $ad = Join-Path $bench "v2\agentic"; $null = New-Item -ItemType Directory -Force -Path $ad
  Write-Json (Join-Path $ad "tests.json") @{ suite = "agentic"; seed = "aux-agentic-1"; samples_per_cell = 1; tests = @(@{ id = "a1"; prompt = "PROMPT a1"; budget_tokens = 1000; num_ctx = 8192 }) }
  [IO.File]::WriteAllText((Join-Path $ad "harness.py"), "raise SystemExit('the selftest never runs this')`n")
  $pyStub = Join-Path $sandbox "pystub.cmd"; $pyMark = Join-Path $sandbox "pystub_called.txt"
  [IO.File]::WriteAllText($pyStub, "@echo called> `"$pyMark`"`r`n")
  if (Test-Path -LiteralPath $pyMark) { Remove-Item -LiteralPath $pyMark -Force }
  Add-Row "results_v2_agentic.jsonl" ([ordered]@{ tier = "v2_agentic"; model = "M-A:q4"; test_id = "a1"; sample = 1; sampling = "engine_default"; ok_http = $true; response = "x"; meta = @{ tests_seed = "aux-agentic-1" } })
  Invoke-Runner "bench_v2.ps1" @{ Suite = "agentic"; Model = "m-a:q4"; Isolation = "docker"; Python = $pyStub }
  $log = Get-LogText "run_v2_agentic.log"
  Check "2.2.b the case variant is refused (MODEL_SPELLING, nothing was started), the harness is never called, no server is started, nothing is sent" (($log -match "MODEL_SPELLING results_v2_agentic\.jsonl already holds rows of 'M-A:q4'") -and ($log -match "nothing was started") -and (-not (Test-Path -LiteralPath $pyMark)) -and $global:AuxMock.starts.Count -eq 0 -and $global:AuxMock.http.Count -eq 0) ($log -split "`n" | Select-Object -Last 2 | Out-String)
  Invoke-Runner "bench_v2.ps1" @{ Suite = "agentic"; Model = "m-a:q4"; Isolation = "docker"; Python = $pyStub; DryRun = $true }
  Check "2.2.b ... and the dry run says the same" (((@($script:lastOut | ForEach-Object { [string]$_ }) -join "`n") -match "DRYRUN MODEL_SPELLING ") -and (-not (Test-Path -LiteralPath $pyMark)))
  Remove-Item -LiteralPath $ad -Recurse -Force; Remove-Item -LiteralPath $pyStub -Force
  Reset-Mock; Clear-Bench
}

Scenario "audit 2026-12-11 runners: llama.cpp replies are stored as they came, coding and WTF rows uncut (2.1.a, 2.1.c, 2.5.c, 2.5.e, 2.5.f)" {
  Clear-Bench; Reset-Mock
  $spaced = Join-Path $ggufDir "With Space-Q4_K_M.gguf"; Copy-Item -LiteralPath $GGUF -Destination $spaced -Force
  $ok = { param($content, $reason) [pscustomobject]@{ choices = @([pscustomobject]@{ finish_reason = "stop"; message = [pscustomobject]@{ content = $content; reasoning_content = $reason } }); usage = [pscustomobject]@{ completion_tokens = 100 }; timings = [pscustomobject]@{ predicted_per_second = 50.0; prompt_ms = 1000; predicted_ms = 2000 } } }
  $global:AuxMock.reply["wtf_a_mincut"] = (& $ok "<think>draft ```python`nx```</think>FINAL" $null)
  $global:AuxMock.reply["wtf_b_window"] = (& $ok "`n" "R1")
  $global:AuxMock.reply["wtf_c_descents"] = [pscustomobject]@{ choices = @(); usage = [pscustomobject]@{ completion_tokens = 0 } }
  $global:AuxMock.reply["wtf_d_adjswap"] = (& $ok "C" "R")
  Invoke-Runner "bench_lcpp_wtf.ps1" @{ Model = "Lcpp-Model"; Gguf = $spaced }
  $rows = @(Get-Rows "results_new.jsonl"); $by = @{}; foreach ($x in $rows) { $by[[string]$x.test_id] = $x }
  Check "2.1.a / 2.1.c a WTF row (graded by the coding grader) is stored as it came, reasoning and markers included" ($by.ContainsKey("wtf_a_mincut") -and ([string]$by["wtf_a_mincut"].response) -ceq "<think>draft ```python`nx```</think>FINAL") ([string]$by["wtf_a_mincut"].response)
  Check "2.5.c content that is only a line break: the reasoning is the stored text, answer_field says so" ($by.ContainsKey("wtf_b_window") -and ([string]$by["wtf_b_window"].response) -ceq "R1" -and $by["wtf_b_window"].meta.answer_field -eq "reasoning_content")
  Check "2.5.c both fields: <think>reasoning</think>content" ($by.ContainsKey("wtf_d_adjswap") -and ([string]$by["wtf_d_adjswap"].response) -ceq "<think>R</think>C" -and $by["wtf_d_adjswap"].meta.answer_field -eq "reasoning_content+content")
  Check "2.5.f HTTP 200 without choices is an ERROR row" ($by.ContainsKey("wtf_c_descents") -and $by["wtf_c_descents"].ok_http -eq $false -and ([string]$by["wtf_c_descents"].response) -match "^ERROR: HTTP 200 without choices")
  $a = @($global:AuxMock.starts | Select-Object -First 1 | ForEach-Object { $_.args })
  Check "2.5.e a GGUF path with a blank reaches llama-server as one quoted argument" ($a -contains ('"' + $spaced + '"')) ($a -join " ")
  Remove-Item -LiteralPath $spaced -Force
  # review of these fixes (2026-12-11): the two other coding writers - bench_lcpp_suite -Suite coding (the
  # corpus path, not -Raw) and retrunc_lcpp_coding - store the reply as it came as well
  $draft = "<think>draft ```python`nx```</think>FINAL"
  $unfinished = "<|channel|>analysis<|message|>draft ```python`nx``` and still thinking"
  Clear-Bench; Reset-Mock
  $global:AuxMock.reply["t01_a"] = (& $ok $draft $null)
  $global:AuxMock.reply["t02_b"] = (& $ok $unfinished $null)
  Invoke-Runner "bench_lcpp_suite.ps1" @{ Model = "Lcpp-Model"; Gguf = $GGUF; Suite = "coding" }
  $rows = @(Get-Rows "results_new.jsonl"); $by = @{}; foreach ($x in $rows) { $by[[string]$x.test_id] = $x }
  Check "2.1.a bench_lcpp_suite.ps1 -Suite coding stores the reply as it came: the </think> pair and the analysis marker stay" ($by.ContainsKey("t01_a") -and ([string]$by["t01_a"].response) -ceq $draft -and $by.ContainsKey("t02_b") -and ([string]$by["t02_b"].response) -ceq $unfinished) ([string]$by["t02_b"].response)
  Clear-Bench; Reset-Mock
  Add-Row "results_new.jsonl" (New-Row "new" "Lcpp-Model" "t01_a" $true 20000 "cut off" $NP20)
  Add-Row "results_new.jsonl" (New-Row "new" "Lcpp-Model" "t02_b" $true 20000 "cut off" $NP20)
  $global:AuxMock.reply["t01_a"] = (& $ok $draft $null)
  $global:AuxMock.reply["t02_b"] = (& $ok $unfinished $null)
  Invoke-Runner "retrunc_lcpp_coding.ps1" @{ Model = "Lcpp-Model"; Gguf = $GGUF }
  $big = @(Get-Rows "results_new.jsonl" | Where-Object { $_.tier -eq "new_big" }); $by = @{}; foreach ($x in $big) { $by[[string]$x.test_id] = $x }
  Check "2.1.a retrunc_lcpp_coding.ps1 stores the retried reply as it came" ($big.Count -eq 2 -and ([string]$by["t01_a"].response) -ceq $draft -and ([string]$by["t02_b"].response) -ceq $unfinished) (($big | ForEach-Object { [string]$_.response }) -join " / ")
  # integration of the fixes (2026-12-12): what bench_lcpp_suite.ps1 -Suite text stores is what the readers of
  # protocol v4.2 make of the reply. Until then a channel quoted inside closed reasoning was cut out as the
  # answer (the readers look outside closed reasoning since audit 3.1.3), and an unfinished analysis-only
  # reply was stored as plain text (the readers keep it an open block since audit 3.1.2).
  Clear-Bench; Reset-Mock
  $global:AuxMock.reply["t01"] = (& $ok "<think>the format is to=user<|message|>EXAMPLE<|eot|></think>REAL" $null)
  $global:AuxMock.reply["t02"] = (& $ok "<|channel|>analysis<|message|>We need the draft" $null)
  $global:AuxMock.reply["t03"] = (& $ok "<|channel|>analysis<|message|>t<|end|><|start|>assistant<|channel|>final<|message|>ANSWER<|return|>" $null)
  Invoke-Runner "bench_lcpp_suite.ps1" @{ Model = "Lcpp-Model"; Gguf = $GGUF; Suite = "text" }
  $rows = @(Get-Rows "results_text.jsonl"); $by = @{}; foreach ($x in $rows) { $by[[string]$x.test_id] = $x }
  Check "3.1.3 parity: bench_lcpp_suite.ps1 -Suite text does not cut out a channel quoted inside closed reasoning as the answer (the reasoning pair is cut, the answer after it stays)" ($by.ContainsKey("t01") -and ([string]$by["t01"].response) -ceq "REAL") ([string]$by["t01"].response)
  Check "3.1.2 parity: bench_lcpp_suite.ps1 -Suite text stores an unfinished analysis-only reply as an open <think> block" ($by.ContainsKey("t02") -and ([string]$by["t02"].response) -ceq "<think>We need the draft") ([string]$by["t02"].response)
  Check "2.1.b bench_lcpp_suite.ps1 -Suite text still cuts a reply without reasoning markers to its final channel" ($by.ContainsKey("t03") -and ([string]$by["t03"].response) -ceq "ANSWER") ([string]$by["t03"].response)
  Reset-Mock; Clear-Bench
}

Scenario "audit 2026-12-11 retry runners and the driver (2.5.u, 2.5.v, 2.5.w, 2.5.x, 2.5.y, 2.5.z)" {
  # 2.5.v
  Clear-Bench; Reset-Mock
  Add-Row "results_new.jsonl" (New-Row "new" "M-A:q4" "t01_a" $true 20000 "cut off" @{ num_predict = 20000 })
  Invoke-Runner "retrunc_coding.ps1" @{ Model = "m-a:q4" }
  Check "2.5.v retrunc_coding.ps1: rows under another letter case are refused (MODEL_SPELLING), nothing is sent" (((Get-LogText "run_new.log") -match "MODEL_SPELLING") -and @(Get-Gen).Count -eq 0)
  # 2.5.y
  Clear-Bench; Reset-Mock
  Add-Row "results_new.jsonl" (New-Row "new" "m-a:q4" "t01_a" $true 20000 "cut off?" @{ num_predict = -1 })
  Invoke-Runner "retrunc_coding.ps1" @{ Model = "m-a:q4" }
  Check "2.5.y a row whose recorded budget is -1 is named (BAD_BUDGET) and not retried" (((Get-LogText "run_new.log") -match "BAD_BUDGET m-a:q4 t01_a") -and @(Get-Gen).Count -eq 0)
  # 2.5.u
  Clear-Bench; Reset-Mock
  Add-Row "results_new.jsonl" (New-Row "new" "m-a:q4" "t01_a" $true 20000 "cut off" @{ num_predict = 20000 })
  Invoke-Runner "retrunc_coding.ps1" @{ Model = "m-a:q4" }
  Check "2.5.u the ALL DONE line says what was retried and how it ended" ((Get-LogText "run_new.log") -match "ALL DONE retrunc-coding m-a:q4 - 1 cell\(s\) retried: 1 answered, 0 failed calls")
  # 2.5.w
  Clear-Bench; Reset-Mock
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "m-a:q4" "t01" $true 20000 "cut off" @{ num_predict = 20000 })
  Invoke-Runner "runbench_retrunc.ps1" @{}
  Check "2.5.w runbench_retrunc.ps1 without -Only or -All: NO_FILTER, nothing sent, the lock not adopted" (((Get-LogText "run_retrunc.log") -match "NO_FILTER") -and @(Get-Gen).Count -eq 0 -and ((Get-LogText "run_retrunc.log") -notmatch "lock: "))
  Clear-Bench; Reset-Mock
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "Lcpp-Model" "t01" $true 20000 "cut off" @{ num_predict = 20000; engine = "llama.cpp" })
  Invoke-Runner "runbench_retrunc.ps1" @{ All = $true }
  Check "2.5.w a llama.cpp row is not retried through Ollama: no pull, nothing sent" ($global:AuxMock.pulls.Count -eq 0 -and @(Get-Gen).Count -eq 0)
  # review of these fixes (2026-12-11): a row that records no engine but carries the label
  Clear-Bench; Reset-Mock
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "Foo-Q4_K_M (llama.cpp)" "t01" $true 20000 "cut off" @{ num_predict = 20000 })
  Invoke-Runner "runbench_retrunc.ps1" @{ All = $true }
  Check "2.5.w review: a row labelled '(llama.cpp)' without meta.engine is skipped too: no pull, nothing sent" ($global:AuxMock.pulls.Count -eq 0 -and @(Get-Gen).Count -eq 0 -and ((Get-LogText "run_retrunc.log") -match "nothing to retry"))
  # review of these fixes: a retry runner names a layout refusal by its own word, not MODEL_SPELLING
  Clear-Bench; Reset-Mock
  Add-Row "results_new.jsonl" ([ordered]@{ tier = "new"; model = "m-a:q4"; test_id = "t01_a"; sample = 1; ok_http = $true; eval_count = 20000; response = "cut off"; meta = @{ num_predict = 20000 } })
  Invoke-Runner "retrunc_coding.ps1" @{ Model = "m-a:q4" }
  $o = (@($script:lastOut | ForEach-Object { [string]$_ }) -join "`n")
  Check "review: retrunc_coding.ps1 on a file with a sampled row says MIXED_SAMPLES (log and output), never MODEL_SPELLING; nothing is sent" (((Get-LogText "run_new.log") -match "MIXED_SAMPLES") -and ($o -match "(?m)^MIXED_SAMPLES$") -and ($o -notmatch "MODEL_SPELLING") -and @(Get-Gen).Count -eq 0) $o
  # 2.5.x (the lock of a dead owner, untouched for two hours, stays untouched)
  Clear-Bench; Reset-Mock
  Add-Row "results_reason3.jsonl" (New-Row "reason3" "m-a:q4" "t01" $true 5000 "Final answer: 1" @{ num_predict = 20000 })
  Set-OwnerlessLock; $lk0 = Get-LockText; [IO.File]::SetLastWriteTimeUtc($lockFile, [DateTime]::UtcNow.AddMinutes(-120))
  Invoke-Runner "runbench_retrunc.ps1" @{ All = $true }
  $age = ([DateTime]::UtcNow - [IO.File]::GetLastWriteTimeUtc($lockFile)).TotalMinutes
  Check "2.5.x a sweep with nothing to retry does not adopt: the stale lock keeps its age and its text" ((Get-LockText) -ceq $lk0 -and $age -gt 100 -and ((Get-LogText "run_retrunc.log") -match "nothing to retry")) ("age {0:N0} min" -f $age)
  # 2.5.z
  Clear-Bench; Reset-Mock
  Push-Location; try { Invoke-Runner "driver_drain.ps1" @{ Model = "m-a:q4"; Suites = "reasoning" } } finally { Pop-Location }
  $flag = Join-Path $bench "driver_done_m_a_q4.flag"
  $ft = $(if (Test-Path -LiteralPath $flag) { [IO.File]::ReadAllText($flag) } else { "" })
  Check "2.5.z driver_drain.ps1: an unknown suite is an error, nothing runs" ($ft -match "^error unknown suite\(s\): reasoning" -and @(Get-Rows "results_reason3.jsonl").Count -eq 0) $ft
  Clear-Bench; Reset-Mock
  $lc = Join-Path $bench "tests_longctx.json"; $lcOff = $lc + ".off"; [IO.File]::Move($lc, $lcOff)
  Push-Location; try { Invoke-Runner "driver_drain.ps1" @{ Model = "m-a:q4"; Suites = "coding" } } finally { Pop-Location; [IO.File]::Move($lcOff, $lc) }
  $ft = $(if (Test-Path -LiteralPath $flag) { [IO.File]::ReadAllText($flag) } else { "" })
  Check "2.5.z ... and a missing tests file is an error, not a suite of 0 tests that is complete" ($ft -match "^error tests file tests_longctx\.json is missing") $ft
  Reset-Mock; Clear-Bench
}

Scenario "audit 2026-12-11 runners: bench_speed warms the model up and labels its conditions (2.5.m, 2.5.n)" {
  # what the engines answer to a speed request: the load (no prompt), the warm-up, a prefill (1 token)
  # or a decode (512 tokens, ended by the limit); the prompt tokens are its words
  $global:AuxSpeedGen = { param($o)
    if ($null -eq $o.prompt) { return [pscustomobject]@{ response = ""; done_reason = "load"; load_duration = 4200000000; total_duration = 4300000000 } }
    if (([string]$o.prompt).StartsWith("WARM-UP")) { $global:AuxWarm++; if ($global:AuxWarmFail) { throw "warm-up failed (simulated)" }; return [pscustomobject]@{ response = "Libraries lend books."; thinking = $null; done_reason = "length"; eval_count = 8; eval_duration = 9000000000; total_duration = 9500000000 } }
    $global:AuxSpeedN++
    $w = @(([string]$o.prompt) -split '\s+' | Where-Object { $_ }).Count
    if ([int]$o.options.num_predict -ne 1) { return [pscustomobject]@{ response = "A public library is ..."; thinking = $null; done_reason = "length"; eval_count = 512; eval_duration = 5120000000; prompt_eval_count = $w; prompt_eval_duration = 100000000; load_duration = 1000000; total_duration = 5300000000 } }
    return [pscustomobject]@{ response = "OK"; thinking = $null; done_reason = "length"; eval_count = 1; eval_duration = 20000000; prompt_eval_count = $w; prompt_eval_duration = [long]($w / 2000.0 * 1e9); load_duration = 1000000; total_duration = [long]($w / 2000.0 * 1e9) + 30000000 }
  }
  $global:AuxSpeedChat = { param($o)
    $c = [string]$o.messages[0].content
    if ($c.StartsWith("WARM-UP")) { $global:AuxWarm++; return [pscustomobject]@{ choices = @([pscustomobject]@{ finish_reason = "length"; message = [pscustomobject]@{ content = "Libraries lend books."; reasoning_content = $null } }); usage = [pscustomobject]@{ prompt_tokens = 12; completion_tokens = 8 }; timings = [pscustomobject]@{ prompt_n = 12; prompt_ms = 10; predicted_n = 8; predicted_ms = 9000 } } }
    $global:AuxSpeedN++
    $w = @($c -split '\s+' | Where-Object { $_ }).Count
    $dec = ([int]$o.max_tokens -ne 1); $n = $(if ($dec) { 512 } else { 1 })
    return [pscustomobject]@{ choices = @([pscustomobject]@{ finish_reason = "length"; message = [pscustomobject]@{ content = $(if ($dec) { "A public library is ..." } else { "OK" }); reasoning_content = $null } }); usage = [pscustomobject]@{ prompt_tokens = $w; completion_tokens = $n }; timings = [pscustomobject]@{ prompt_n = $w; prompt_ms = $(if ($dec) { 100 } else { [double]($w / 2.0) }); predicted_n = $n; predicted_ms = $(if ($dec) { 5120 } else { 20 }) } }
  }
  function Invoke-AuxSpeed([hashtable]$p, [switch]$Lcpp) {
    Clear-Bench; $global:AuxWarm = 0; $global:AuxSpeedN = 0
    if ($Lcpp) { $global:AuxMock.chat = $global:AuxSpeedChat } else { $global:AuxMock.gen = $global:AuxSpeedGen }
    Invoke-Runner "bench_speed.ps1" $p
    return @(Get-Rows "results_speed.jsonl")
  }
  function Get-AuxPrompts { return @($global:AuxMock.http | Where-Object { $_.uri -like "*/api/generate" } | ForEach-Object { $_.body | ConvertFrom-Json } | Where-Object { $null -ne $_.prompt }) }

  # (a) 2.5.m Ollama: one unmeasured warm-up right after the load, before repetition 1
  Reset-Mock; $global:AuxWarmFail = $false
  $rows = Invoke-AuxSpeed @{ Model = "m-a:q4" }
  $pr = Get-AuxPrompts; $log = Get-LogText "run_speed.log"
  Check "2.5.m one warm-up generation, the first request with a prompt: 8 tokens at the fixed context" ($global:AuxWarm -eq 1 -and $pr.Count -eq 10 -and ([string]$pr[0].prompt).StartsWith("WARM-UP") -and $pr[0].options.num_predict -eq 8 -and $pr[0].options.num_ctx -eq 40960 -and @($pr | Select-Object -Skip 1 | Where-Object { ([string]$_.prompt).StartsWith("WARM-UP") }).Count -eq 0) ((@($pr | ForEach-Object { ([string]$_.prompt).Substring(0, 12) })) -join " / ")
  Check "2.5.m the warm-up is no repetition: nine measured requests, nine rows, none of them the warm-up's reply" ($global:AuxSpeedN -eq 9 -and $rows.Count -eq 9 -and @($rows | Where-Object { ([string]$_.response) -eq "Libraries lend books." }).Count -eq 0 -and @($rows | Where-Object { $_.sample -eq 1 }).Count -eq 3) ([string]$rows.Count)
  Check "2.5.m every row says the warm-up went through (meta.warmup = true), the rows are valid, the log says so, ALL DONE" (@($rows | Where-Object { $_.meta.warmup -eq $true -and $_.meta.speed_valid -eq $true }).Count -eq 9 -and $log -match "warm-up before the measurement: done" -and $log -match "ALL DONE speed m-a:q4") ($log -split "`n" | Where-Object { $_ -match "warm-up|ALL DONE|INCOMPLETE" } | Select-Object -First 3 | Out-String)
  Check "2.5.m with every card fully used there is no speed_condition label" (@($rows | Where-Object { $null -ne $_.meta.speed_condition }).Count -eq 0)

  # (b) 2.5.m a warm-up that fails does not stop the measurement; the rows say it failed
  Reset-Mock; $global:AuxWarmFail = $true
  $rows = Invoke-AuxSpeed @{ Model = "m-a:q4" }
  $log = Get-LogText "run_speed.log"
  Check "2.5.m a failed warm-up: logged, the nine rows say meta.warmup = false, the measurement still completes" ($rows.Count -eq 9 -and @($rows | Where-Object { $_.meta.warmup -eq $false }).Count -eq 9 -and $log -match "WARM-UP failed: warm-up failed \(simulated\)" -and $log -match "warm-up before the measurement: FAILED" -and $log -match "ALL DONE speed m-a:q4")
  $global:AuxWarmFail = $false

  # (c) 2.5.n Ollama with part of the model on the CPU: labelled, not invalidated
  Reset-Mock; $global:AuxMock.psPct = { param($cvd) 70 }
  $rows = Invoke-AuxSpeed @{ Model = "m-a:q4"; Devices = "0,1" }
  Check "2.5.n Ollama at 70% on GPU: every row says speed_condition cpu_offload 70% and stays valid" ($rows.Count -eq 9 -and @($rows | Where-Object { ([string]$_.meta.speed_condition) -ceq "cpu_offload: 70% of the model on GPU" -and $_.meta.speed_valid -eq $true -and [int]$_.meta.gpu_pct -eq 70 }).Count -eq 9) (($rows | Select-Object -First 1 | ForEach-Object { [string]$_.meta.speed_condition + " valid=" + [string]$_.meta.speed_valid }) -join "")

  # (d) 2.5.n llama.cpp: the control run is valid, and a placement warning invalidates every row
  Reset-Mock
  $rows = Invoke-AuxSpeed @{ Model = "Lcpp-Model"; Gguf = $GGUF } -Lcpp
  $log = Get-LogText "run_speed.log"
  Check "2.5.m / 2.5.n llama.cpp control: one warm-up, nine valid rows that say meta.warmup = true, no placement warning, ALL DONE" ($global:AuxWarm -eq 1 -and $global:AuxSpeedN -eq 9 -and $rows.Count -eq 9 -and @($rows | Where-Object { $_.meta.speed_valid -eq $true -and $_.meta.warmup -eq $true -and $null -eq $_.meta.placement_warning }).Count -eq 9 -and $log -match "ALL DONE speed Lcpp-Model") (($rows | Select-Object -First 1 | ForEach-Object { [string]$_.meta.speed_note }) -join "")
  Reset-Mock; $global:AuxMock.foreignMiB = 6000
  $rows = Invoke-AuxSpeed @{ Model = "Lcpp-Model"; Gguf = $GGUF } -Lcpp
  $log = Get-LogText "run_speed.log"
  Check "2.5.n llama.cpp with memory on a card the server was not given: every row is invalid and names the warning" ($rows.Count -eq 9 -and @($rows | Where-Object { $_.meta.speed_valid -eq $false -and ([string]$_.meta.speed_note) -match "GPU 0 holds \d+ MiB more than at idle" -and ([string]$_.meta.placement_warning) -match "GPU 0 holds" }).Count -eq 9) (($rows | Select-Object -First 1 | ForEach-Object { [string]$_.meta.speed_note }) -join "")
  Check "2.5.n ... so no median is reported and ALL DONE is not signalled" ($log -match "SPEED INCOMPLETE !!" -and $log -notmatch "ALL DONE speed Lcpp-Model")
  Reset-Mock; Clear-Bench
}

Scenario "audit 2026-12-11 static: pull limit, lock comments, UTF-8, no lazy think regex (2.5.ab, 2.5.t1-t3, 2.4.b, 2.1.d, 2.3.3)" {
  . (Join-Path $bench "repro_meta.ps1")
  $files = @("bench_lcpp_suite.ps1", "bench_lcpp_wtf.ps1", "bench_new_model.ps1", "bench_new_reason.ps1", "bench_new_text.ps1", "bench_speed.ps1", "bench_v2.ps1",
             "bench_wtf.ps1", "retrunc_coding.ps1", "retrunc_lcpp.ps1", "retrunc_lcpp_coding.ps1", "runbench_retrunc.ps1", "driver_drain.ps1", "repro_meta.ps1")
  Check "2.5.ab the pull limit is in seconds, below the lock's last resort (604800 s) and below what PowerShell 5.1 can wait (2147483 s)" (($script:BenchPullTimeoutSec -gt 0) -and ($script:BenchPullTimeoutSec -lt 604800))
  # code lines only: the comments that say what changed quote the old text
  function Get-CodeLines([string]$name) { return @(((Get-FileText $name) -split "`n") | Where-Object { $_ -notmatch '^\s*#' }) }
  foreach ($f in $files) {
    $code = Get-CodeLines $f; $t = Get-FileText $f
    Check "2.5.ab ${f}: no -TimeoutSec 7200000, every pull waits `$script:BenchPullTimeoutSec" ((@($code | Where-Object { $_ -match '-TimeoutSec\s+7200000' }).Count -eq 0) -and (@($code | Where-Object { $_ -match '/api/pull' -and $_ -match 'Invoke-RestMethod' -and $_ -notmatch 'BenchPullTimeoutSec' }).Count -eq 0))
    Check "2.5.t1-t3 ${f}: no comment says a live owner's lock is never reclaimed, or that a model pull has no time limit" (($t -notmatch 'never reclaims a lock whose owner') -and ($t -notmatch 'model pull has no time limit'))
    Check "2.1.d ${f}: no lazy <think> regex left" (@($code | Where-Object { $_ -match "'<think>\.\*\?</think>'" }).Count -eq 0)
    Check "2.4.b ${f}: every tests file is read as UTF-8" (@($code | Where-Object { $_ -match 'Get-Content[^|]*tests' -and $_ -match 'ConvertFrom-Json' -and $_ -notmatch '-Encoding UTF8' }).Count -eq 0)
  }
  $code = Get-CodeLines "bench_lock.ps1"
  Check "2.3.3 bench_lock.ps1 measures file ages in UTC only" ((@($code | Where-Object { $_ -match '\.LastWriteTime\b(?!Utc)' -or $_ -match '\(Get-Date\)\s*-\s*\$' }).Count -eq 0) -and (@($code | Where-Object { $_ -match 'LastWriteTimeUtc' }).Count -gt 0))
  Check "2.3.1b bench_lock.ps1 never reads GetLastWriteTime of the lock (1601-01-01 for a missing file)" (@($code | Where-Object { $_ -match 'GetLastWriteTime\(' }).Count -eq 0)
  # review of these fixes (2026-12-11)
  Check "review: bench_lock.ps1 no longer says a model pull has no timeout; it names the 12 h limit" (((Get-FileText "bench_lock.ps1") -notmatch "a model pull, which has no timeout") -and ((Get-FileText "bench_lock.ps1") -match "up to 12 hours"))
  foreach ($f in @("bench_new_text.ps1", "bench_new_reason.ps1")) {
    Check "review 2.1.b ${f}: no comment says the llama.cpp runners have the bare-</think> guard" ((Get-FileText $f) -notmatch "llama\.cpp runners have had this guard")
  }
  foreach ($f in @("bench_new_model.ps1", "bench_new_text.ps1", "bench_new_reason.ps1", "bench_lcpp_suite.ps1")) {
    $code = Get-CodeLines $f
    Check "review 2.5.a ${f}: the completion test counts with Get-BenchCellCount and names runner_gone cells (Format-BenchRunnerGone)" ((@($code | Where-Object { $_ -match 'Get-BenchCellCount ' }).Count -eq 1) -and (@($code | Where-Object { $_ -match 'Format-BenchRunnerGone ' }).Count -eq 1) -and (@($code | Where-Object { $_ -match '\$ok = Measure-BenchDoneCells' }).Count -eq 0))
  }
}

Scenario-Lock "audit 2026-12-11 lock: adopt and release under the guard, no lock left behind, the owner's stamp renewed (2.3.1a, 2.3.1b, 2.3.2, x3-B)" {
  # 2.3.1a / 2.3.1b: a release that removes the lock between the adopt's look and its write
  $hooked = Join-Path $sandbox "bench_lock_hooked.ps1"
  $src = [IO.File]::ReadAllText($lockScript)
  $anchor = "      `$held = `$info.held`n"
  Check "(the hook anchor is in bench_lock.ps1 once)" (([regex]::Matches($src, [regex]::Escape($anchor))).Count -eq 1)
  [IO.File]::WriteAllText($hooked, $src.Replace($anchor, "      [System.IO.File]::Delete(`$lock)   # SELFTEST HOOK: a release at this moment`n" + $anchor))
  [IO.File]::WriteAllText($lockFile, "pid=$DEAD`r`npstart=2026-12-05T09:00:00.0000000Z`r`nowner=crashed runner`r`n")
  $out = @(& powershell.exe -NoProfile -ExecutionPolicy Bypass -File $hooked -Action adopt -OwnerPid $ALIVE -Owner "audit hook" 2>&1) -join "`n"
  Check "2.3.1a / 2.3.1b the lock released while adopting: UNLOCKED, and no lock file appears (none with held 1601)" (($out -match "^UNLOCKED \(nothing adopted - the lock was released while adopting\)") -and (-not (Test-Path -LiteralPath $lockFile))) $out
  Remove-Item -LiteralPath $hooked -Force
  # 2.3.2: adopt without the guard writes nothing; release without it says so
  Clear-Bench
  Set-OwnerlessLock; $lk0 = Get-LockText
  $g = [IO.File]::Open(($lockFile + ".guard"), [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
  try {
    $r = Invoke-Lock -Action adopt -OwnerPid $ALIVE -Owner "no guard" -GuardWaitSec 1
    Check "2.3.2 adopt while another call holds the guard: not adopted, nothing written" (($r.out -match "^LOCKED: not adopted - another bench_lock.ps1 call held the guard") -and ((Get-LockText) -ceq $lk0)) $r.out
    $r = Invoke-Lock -Action release -GuardWaitSec 1
    Check "2.3.1a release waits for the guard; without it it releases and says so" (($r.out -match "^NOTE: another bench_lock.ps1 call held the guard") -and ($r.out -match "LOCK RELEASED$") -and (-not (Test-Path -LiteralPath $lockFile))) $r.out
  } finally { $g.Close() }
  # x3-B: the live owner adopting again renews the stamp the 168 h last resort counts from
  Clear-Bench
  $real = Get-StartText $ALIVE
  [IO.File]::WriteAllText($lockFile, "held 2026-12-05T10:00:00`r`npid=$ALIVE`r`npstart=$real`r`nowner=the drain`r`n"); $lk0 = Get-LockText
  Set-Age $lockFile 6000
  $r = Invoke-Lock -Action adopt -OwnerPid $ALIVE -Owner "a runner inside the drain"
  $age = ([DateTime]::UtcNow - [IO.File]::GetLastWriteTimeUtc($lockFile)).TotalMinutes
  Check "x3-B the owner adopting again: LOCK ADOPTED, the text as it was, the stamp renewed" (($r.out -match "^LOCK ADOPTED \(pid $ALIVE already is the owner") -and ((Get-LockText) -ceq $lk0) -and ($age -lt 5)) ("{0} / age {1:N0} min" -f $r.out, $age)
}

# The helper process started before the lock scenarios has by now lived longer than the ten seconds
# after which a PowerShell writes its module analysis cache (if the scenarios were quicker than that,
# the rest of the time is waited here - a real wait, Start-Sleep is shadowed).
Scenario "selftest: a child PowerShell leaves nothing in the folder the selftest was started from (its module cache goes into the sandbox)" {
  if ($script:sleeper) {
    $age = ((Get-Date) - $script:sleeper.StartTime).TotalSeconds
    if ($age -lt 14) { [System.Threading.Thread]::Sleep([int](1000 * (14 - $age))) }
  }
  $now = $(if ([IO.File]::Exists($script:strayCache)) { [IO.File]::GetLastWriteTimeUtc($script:strayCache).Ticks } else { [long]0 })
  Check "no Microsoft\Windows\PowerShell\ModuleAnalysisCache was created or rewritten in the starting folder" ($now -eq $script:strayStamp) ($script:strayCache)
  Check "the sandbox profile has the folder a child keeps that cache in" (Test-Path -LiteralPath (Join-Path $homeDir "AppData\Local") -PathType Container)
}

} finally {
  # --------------------------------------------------------------------------------------- clean up
  if ($script:sleeper) { try { if (-not $script:sleeper.HasExited) { $script:sleeper.Kill() } } catch {} }
  foreach ($c in $MOCKED) { Remove-Item -LiteralPath ("function:" + $c) -ErrorAction SilentlyContinue }
  foreach ($n in @($script:saved.env.Keys)) { [Environment]::SetEnvironmentVariable($n, $script:saved.env[$n], "Process") }
  Set-Variable -Name HOME -Value $script:saved.HOME -Force
  # Only the marked sandbox is removed, and only when this run made up the temp folder around it; that
  # folder goes too if nothing else is in it (a non-recursive delete: it fails on a folder that is not
  # empty, and that failure is the intended outcome). A -WorkDir the caller named is left as it is.
  if ($script:madeWork -and (-not $KeepWork)) {
    try { if (-not (Remove-SandboxContent $sandbox -AndFolder)) { [IO.Directory]::Delete($WorkDir, $false) } } catch {}
  }
}

Write-Output ""
Write-Output ("runner dir : " + $RunnerDir)
Write-Output ("sandbox    : " + $sandbox)
Write-Output ("checks     : {0} passed, {1} failed" -f $script:pass, $script:fail)
if ($script:fail -gt 0) { Write-Output "SELFTEST FAILED"; exit 1 }
Write-Output "SELFTEST OK"
exit 0
