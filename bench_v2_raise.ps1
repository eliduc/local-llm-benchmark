# Benchmark v2.0 - RAISED LIMITS for the samples of one model that the token budget cut (the owner's rule on
# limits of 2026-12-09, applied in the table since 2026-12-20: such a generation is no error; it is generated
# again with the budget raised x2, then x4, and then the owner is asked; x8 only for the samples the owner names).
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File bench\bench_v2_raise.ps1 -Suite coding -Model <tag> -Plan <plan.json> [-DryRun]
#   ... -Suite agentic -Model <tag> -Plan <plan.json> -Isolation docker [-Python <python.exe>]
# A model served by llama.cpp: add  -Gguf <first shard .gguf>, as with bench_v2.ps1.
#
# The plan is written on the grading workstation by bench\v2\raise_limits.py plan (it names test ids, sample
# indices and the numbers of each test - never a prompt or an answer). This script runs on the GPU machine:
#   1. reads the plan and the suite's tests.json (bench\v2\<suite>\tests.json): every test the plan names must
#      be there with the budget and the context the plan says (the two machines must hold the same set), and
#      the raised numbers must be the rule's: budget_tokens x factor, num_ctx + budget_tokens x (factor - 1);
#   2. writes, under bench\_raise\, one tests file per number of samples the plan asks for: the header of the
#      suite's file as it is (its seed entry included, so the rows say which instance set they are from) and
#      the tests the plan names with the raised numbers;
#   3. takes the GPU lock (bench_lock.ps1, LOCKING.md) and runs each of those files through the runner the
#      suite's own rows came from - bench_new_model.ps1, or bench_lcpp_suite.ps1 with -Gguf - with the arguments
#      bench_v2.ps1 gives it for a single-turn suite: the unpinned arm, -Samples n, tier v2_<suite>, the time limit
#      600 s + the largest raised budget / 16, and -Devices / -KvType / -Think / -StopOverride as given here (start
#      the raised run with the switches the model's rows say they were generated with: the plan lists them).
#      The agentic suite (since 2026-12-23) goes through bench_v2.ps1 -RaisedTests, which hands the file to its
#      harness with the wall clock x F; the tool-call limit stays the test's. Before that the harness on this
#      machine is asked for the fingerprint of every raised test, which must be the one the plan names;
#   4. releases the lock and names the files the rows went to: bench\_raise\raise_v2_<suite>_x<F>_<stamp>_n<n>.jsonl.
# The rows of a raised run go to files of their own, never into results_v2_<suite>.jsonl: they carry sample
# indices 1..n of the raised run, not the indices of the samples they stand for. bench\v2\raise_limits.py merge
# gives each row the index of its sample and meta.limit_raise and appends it to the results file of the suite
# on the workstation; bench\v2\aggregate.py then scores it in the cut sample's place ("LIMITS" in its head).
# Log: run_v2_<suite>_raise_x<F>.log (this script's lines and the runner's), ALL DONE v2_<suite>_raise_x<F> <model>
# once per tests file.
param(
  [Parameter(Mandatory=$true)][ValidateSet("coding","reasoning","text","longctx_code","agentic")][string]$Suite,
  [Parameter(Mandatory=$true)][string]$Model,
  [Parameter(Mandatory=$true)][string]$Plan,
  [string]$Devices = "auto",
  [string]$KvType = "q8_0",
  [string[]]$StopOverride = @(), [switch]$Think,
  [string]$Gguf = "",                                        # given: the model is served by llama.cpp from this file
  [string]$Python = "python", [string]$Isolation = "", [string]$AcceptNoIsolation = "", [string]$DockerImage = "",   # agentic: as in bench_v2.ps1
  [switch]$DryRun
)
$ErrorActionPreference = "Continue"   # every refusal below is an explicit exit; "Stop" would turn a stray stderr line of the lock call into a crash (PS 5.1)
$bench = Join-Path $HOME "bench"
$here  = Split-Path -Parent $MyInvocation.MyCommand.Path
function Say([string]$m) {
  $line = "[{0}] {1}" -f (Get-Date -Format HH:mm:ss), $m
  Write-Output $(if ($DryRun) { "DRYRUN " + $m } else { $line })
  if (-not $DryRun -and $script:logF) { Add-Content -LiteralPath $script:logF $line -Encoding utf8 }
}
$script:logF = $null

# ---- 1. the plan and the suite's tests file
if (-not (Test-Path -LiteralPath $Plan -PathType Leaf)) { Say ("RAISE_REFUSED the plan {0} is not there; nothing was started" -f $Plan); exit 1 }
$p = Get-Content -LiteralPath $Plan -Raw -Encoding UTF8 | ConvertFrom-Json
$factor = [int]$p.factor
if (@(2, 4, 8) -notcontains $factor) { Say ("RAISE_REFUSED the plan names factor {0}; the steps of the rule are 2, 4 and 8; nothing was started" -f $p.factor); exit 1 }
if (($factor -eq 8) -and (-not ([string]$p.owner_word).Trim())) { Say "RAISE_REFUSED the plan names factor 8 and does not quote the owner (owner_word); x8 is made only for samples the owner has named; nothing was started"; exit 1 }
if ($Gguf -and (-not (Test-Path -LiteralPath $Gguf -PathType Leaf))) { Say ("RAISE_REFUSED {0} is not there; nothing was started" -f $Gguf); exit 1 }
if ([string]$p.suite -cne $Suite) { Say ("RAISE_REFUSED the plan is for suite {0}, not {1}; nothing was started" -f $p.suite, $Suite); exit 1 }
if ([string]$p.model -cne $Model) { Say ("RAISE_REFUSED the plan is for model {0}, not {1}; nothing was started" -f $p.model, $Model); exit 1 }
$items = @($p.items)
if ($items.Count -eq 0) { Say "RAISE_REFUSED the plan names no sample; nothing was started"; exit 1 }
$runTag = "v2_{0}_raise_x{1}" -f $Suite, $factor
$script:logF = Join-Path $bench ("run_" + $runTag + ".log")
$tests = Join-Path (Join-Path (Join-Path $bench "v2") $Suite) "tests.json"
if (-not (Test-Path -LiteralPath $tests -PathType Leaf)) { Say ("RAISE_REFUSED {0} is not there; nothing was started" -f $tests); exit 1 }
$doc = Get-Content -LiteralPath $tests -Raw -Encoding UTF8 | ConvertFrom-Json
if (([string]$doc.set).Trim().ToLowerInvariant() -eq "public") { Say ("RAISE_REFUSED {0} is the public instance set; raised runs are for the live set the table is run on; nothing was started" -f $tests); exit 1 }
$byId = @{}; foreach ($t in $doc.tests) { $byId[[string]$t.id] = $t }
$bad = @()
foreach ($it in $items) {
  $id = [string]$it.test_id; $t = $byId[$id]
  if ($null -eq $t) { $bad += "$id is not in the tests file"; continue }
  $b = [long]$t.budget_tokens; $c = [long]$t.num_ctx
  if (($b -ne [long]$it.budget_tokens) -or ($c -ne [long]$it.num_ctx)) { $bad += ("{0}: the tests file says budget {1} / context {2}, the plan {3} / {4}" -f $id, $b, $c, $it.budget_tokens, $it.num_ctx) }
  if (([long]$it.raised_budget_tokens -ne $b * $factor) -or ([long]$it.raised_num_ctx -ne $c + $b * ($factor - 1))) { $bad += ("{0}: raised numbers {1} / {2} are not the rule's ({3} / {4})" -f $id, $it.raised_budget_tokens, $it.raised_num_ctx, ($b * $factor), ($c + $b * ($factor - 1))) }
  if (@($it.samples).Count -lt 1) { $bad += "$id names no sample" }
}
if ($bad.Count) { Say ("RAISE_REFUSED the plan does not fit the tests file on this machine: " + ($bad -join "; ") + "; nothing was started"); exit 1 }

# ---- 2. one tests file per number of samples
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$dir = Join-Path $bench "_raise"
$groups = $items | Group-Object { @($_.samples).Count } | Sort-Object { [int]$_.Name }
$runs = @()
foreach ($g in $groups) {
  $n = [int]$g.Name
  $sub = @()
  foreach ($it in $g.Group) {
    $t = $byId[[string]$it.test_id] | ConvertTo-Json -Depth 100 | ConvertFrom-Json     # a copy
    $t.budget_tokens = [long]$it.raised_budget_tokens
    $t.num_ctx = [long]$it.raised_num_ctx
    $sub += $t
  }
  $out = $doc | ConvertTo-Json -Depth 100 | ConvertFrom-Json
  $out.tests = @($sub)
  $name = "raise_v2_{0}_x{1}_{2}_n{3}" -f $Suite, $factor, $stamp, $n
  $runs += [pscustomobject]@{ n = $n; tests = ("_raise\" + $name + ".json"); results = ("_raise\" + $name + ".jsonl"); ids = @($g.Group | ForEach-Object { [string]$_.test_id }); maxBudget = (@($sub | ForEach-Object { [long]$_.budget_tokens }) | Measure-Object -Maximum).Maximum; doc = $out }
}
Say ("bench_v2_raise.ps1  {0}  model={1}  step x{2}  {3} sample(s) in {4} task(s), {5} run(s) of the runner  plan={6}" -f $Suite, $Model, $factor, (@($items | ForEach-Object { @($_.samples).Count }) | Measure-Object -Sum).Sum, $items.Count, $runs.Count, (Split-Path $Plan -Leaf))
foreach ($r in $runs) { Say ("  -Samples {0}: {1}  -> {2}  (time limit {3} s)" -f $r.n, ($r.ids -join ", "), $r.results, (600 + [int][math]::Ceiling($r.maxBudget / 16.0))) }
# The tests files are written in a dry run too (they are input, not rows), and read back: every field of
# every test must be the field of the suite's file, except the two raised numbers.
New-Item -ItemType Directory -Force -Path $dir | Out-Null
foreach ($r in $runs) {
  $json = $r.doc | ConvertTo-Json -Depth 100
  $path = Join-Path $bench $r.tests
  [IO.File]::WriteAllText($path, $json, (New-Object System.Text.UTF8Encoding $false))
  $back = Get-Content -LiteralPath $path -Raw -Encoding UTF8 | ConvertFrom-Json
  $diff = @()
  if ([string]$back.seed -cne [string]$doc.seed) { $diff += "the seed entry" }
  foreach ($bt in @($back.tests)) {
    $ot = $byId[[string]$bt.id]
    foreach ($prop in $ot.PSObject.Properties) {
      if (@("budget_tokens", "num_ctx") -contains $prop.Name) { continue }
      $a1 = $prop.Value | ConvertTo-Json -Depth 100 -Compress; $a2 = $bt.($prop.Name) | ConvertTo-Json -Depth 100 -Compress
      if ($a1 -cne $a2) { $diff += ("{0}.{1}" -f $bt.id, $prop.Name) }
    }
  }
  if (@($back.tests).Count -ne $r.ids.Count) { $diff += "the number of tests" }
  if ($diff.Count) { Say ("RAISE_REFUSED the tests file {0} read back differs from the suite's in: {1}; nothing was started" -f $r.tests, ($diff -join ", ")); exit 1 }
  Say ("  {0}: written and read back - {1} test(s), every field as in the suite's file but the raised budget and context" -f $r.tests, @($back.tests).Count)
  if ($Suite -eq "agentic") {
    # the harness writes a fingerprint of the test into every row, and the workstation takes only rows of the test the plan means
    $want = @{}; foreach ($it in $items) { $want[[string]$it.test_id] = [string]$it.raised_instance }
    $code = "import sys; sys.path.insert(0, sys.argv[1]); import harness; [print(t['id'], harness.instance_id(t)) for t in harness.load_tests(sys.argv[2])['tests']]"
    $said = @(); try { $said = @(& $Python -B -c $code (Join-Path $bench "v2\agentic") $path) } catch { $said = @() }
    $right = @($said | Where-Object { $w = ([string]$_).Trim() -split ' '; ($w.Count -eq 2) -and $w[1] -and ($want[$w[0]] -ceq $w[1]) })
    if (($right.Count -ne $r.ids.Count) -or ($said.Count -ne $r.ids.Count)) { Say ("RAISE_REFUSED the harness on this machine reads {0} of {1} test(s) of {2} as the raised tests of the plan; nothing was started" -f $right.Count, $r.ids.Count, $r.tests); exit 1 }
    Say ("  {0}: the harness on this machine reads every test as the raised test the plan names" -f $r.tests)
  }
}

# ---- 3. the GPU lock and the runs
$lock = Join-Path $bench "bench_lock.ps1"
if (-not $DryRun) {
  $a = @(& powershell -NoProfile -ExecutionPolicy Bypass -File $lock -Action acquire -OwnerPid $PID -Owner ("bench_v2_raise.ps1 " + $Model + " x" + $factor) 2>&1)
  Say ("lock: " + (($a | ForEach-Object { [string]$_ }) -join " / "))
  # any line: after a stale lock (the owner died in a crash) the first line says it was reclaimed, the next that it is acquired
  if (-not (@($a | Where-Object { [string]$_ -match '^LOCK ACQUIRED' }).Count)) { Say "RAISE_REFUSED the GPU lock is busy; nothing was started"; exit 1 }
}
try {
  foreach ($r in $runs) {
    if ($Suite -eq "agentic") {
      $ag = @{ Suite = "agentic"; Model = $Model; Samples = $r.n; Devices = $Devices; KvType = $KvType; Python = $Python; Isolation = $Isolation; RaisedTests = (Split-Path $r.tests -Leaf) }
      if ($Gguf) { $ag["Gguf"] = $Gguf }
      if ($AcceptNoIsolation) { $ag["AcceptNoIsolation"] = $AcceptNoIsolation }
      if ($DockerImage) { $ag["DockerImage"] = $DockerImage }
      if ($DryRun) { & (Join-Path $here "bench_v2.ps1") @ag -DryRun | ForEach-Object { "    " + $_ }; continue }
      & (Join-Path $here "bench_v2.ps1") @ag
      $rows = 0; $rf = Join-Path $bench $r.results
      if (Test-Path -LiteralPath $rf) { $rows = @(Get-Content -LiteralPath $rf -Encoding UTF8 | Where-Object { $_.Trim() }).Count }
      Say ("run -Samples {0} ended: {1} row(s) in {2} (expected {3})" -f $r.n, $rows, $r.results, ($r.n * $r.ids.Count))
      continue
    }
    $common = @{ Model = $Model; TestsFile = @($r.tests); ResultsFile = $r.results; Tier = ("v2_" + $Suite); RunTag = $runTag
                 TimeoutSec = (600 + [int][math]::Ceiling($r.maxBudget / 16.0)); Samples = $r.n; Sampling = "unpinned"; Devices = $Devices }
    $loop = "bench_new_model.ps1"
    if ($Gguf) { $loop = "bench_lcpp_suite.ps1"; $common["Gguf"] = $Gguf; $common["Suite"] = "coding"; $common["Raw"] = $true }   # as bench_v2.ps1 starts it: -Suite coding is the row layout
    else {
      $common["KvType"] = $KvType
      if ($Think) { $common["Think"] = $true }
      if ($StopOverride.Count) { $common["StopOverride"] = $StopOverride }
    }
    if ($DryRun) {
      Say ("{3} -DryRun with -Samples {0} -TestsFile {1} -ResultsFile {2}:" -f $r.n, $r.tests, $r.results, $loop)
      & (Join-Path $here $loop) @common -DryRun | Where-Object { $_ -notmatch '^\s*[\{\}\[\]"]' -and $_ -notmatch '"prompt"' } | ForEach-Object { "    " + $_ }
      continue
    }
    & (Join-Path $here $loop) @common
    $rows = 0
    $rf = Join-Path $bench $r.results
    if (Test-Path -LiteralPath $rf) { $rows = @(Get-Content -LiteralPath $rf -Encoding UTF8 | Where-Object { $_.Trim() }).Count }
    Say ("run -Samples {0} ended: {1} row(s) in {2} (expected {3})" -f $r.n, $rows, $r.results, ($r.n * $r.ids.Count))
  }
} finally {
  if (-not $DryRun) {
    $z = @(& powershell -NoProfile -ExecutionPolicy Bypass -File $lock -Action release 2>&1)
    Say ("lock: " + [string]$z[0])
  }
}
Say ("RAISE DONE {0} {1} x{2}: {3}" -f $Suite, $Model, $factor, (($runs | ForEach-Object { $_.results }) -join ", "))
