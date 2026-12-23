# Benchmark v2.0 - ONE command per suite. Runs ONE model through ONE of the five task sets of
# Benchmark v2.0 (bench\v2\coding, reasoning, text, longctx_code, agentic).
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File bench\bench_v2.ps1 -Suite coding       -Model <ollama tag>
#   powershell -NoProfile -ExecutionPolicy Bypass -File bench\bench_v2.ps1 -Suite reasoning    -Model <ollama tag>
#   powershell -NoProfile -ExecutionPolicy Bypass -File bench\bench_v2.ps1 -Suite text         -Model <ollama tag>
#   powershell -NoProfile -ExecutionPolicy Bypass -File bench\bench_v2.ps1 -Suite longctx_code -Model <ollama tag>
#   powershell -NoProfile -ExecutionPolicy Bypass -File bench\bench_v2.ps1 -Suite agentic      -Model <ollama tag> -Isolation docker
# A model served by llama.cpp: add  -Gguf <first shard .gguf>  (-Model is then the label the rows carry).
# Add -DryRun to any of them: it prints what would be started and sent and touches nothing (no GPU needed).
# Add -Public to any of them for a REHEARSAL on the suite's public instance set (see "instance sets").
#
# THREE NAMES THAT ARE NOT ONE THING (third external review, 2026-12-06, finding 3):
#   "Benchmark v2.0"   the TASK SETS this script runs. A row names its set in meta.suite, meta.benchmark
#                      and its tier.
#   the runner set     the SCRIPTS that generate rows (this file, the runners it starts, repro_meta.ps1).
#                      Its name is the stamp every row carries: meta.runner_set, the same word under the
#                      older key meta.protocol_version, and meta.runner_lib (the version of repro_meta.ps1).
#   the scoring rules  what the graders and the aggregation do with a stored answer, on the grading
#                      workstation. Their version is bench\scoring.py PROTOCOL_VERSION. A row is generated
#                      before it is scored: no script of the runner set knows that version, and none
#                      writes or logs it.
#
# What this script fixes, the same for every model:
#   sampling   The primary arm (-Sampling unpinned, the default; "vendor" is the old name of the same arm
#              and still accepted) pins nothing: NO sampler field is sent. What applies then differs from
#              model to model, and the row says which it was: sampling = "vendor_declared" when a sampler
#              parameter the model package declares is in force (Ollama: a PARAMETER line; llama.cpp: a
#              general.sampling.* key of the GGUF), "engine_default" when the package declares none and
#              the engine's own defaults ran - Ollama's and llama.cpp's differ. The label is per row, the
#              file is per arm.
#              One exception to "no sampler field": a model that has an entry in bench\vendor_cards.json -
#              the sampler values its author published on the model card - and whose package declares no
#              sampler parameter. For it the card's values are SENT, the row is labelled "vendor_card",
#              and each of those values has the source "card" with the address of the card
#              (repro_meta.ps1, "vendor cards"). The file ships without an entry for any real model.
#              ONE SAMPLER SETTING PER MODEL IN A FILE. The rows a model already has in the results
#              file keep the label they were generated under. A run that would write another label
#              next to them - an entry was added to vendor_cards.json after the first run, or removed,
#              or its values changed, or the package now declares something else - is refused
#              (MIXED_LABELS): before anything is started where the card file alone decides it, else
#              when the package has been read and before the first request. The agentic suite too.
#              -Sampling protocol (temperature 0.2 pinned, as in the corpus) is the comparison arm. It is
#              a run of its own with files of its own (see "rows"); its rows say meta.sampling = "protocol".
#              EVERY row, of either arm, records the value that was in force for temperature, top_p,
#              top_k, min_p and repeat_penalty and where it comes from: meta.sampler_<name> and
#              meta.sampler_<name>_source = sent (in the request) / card (in the request, from the vendor
#              card) / package (declared by the model package) / engine (read from llama.cpp /props) /
#              engine-documented (Ollama reports no defaults; the documented one for the Ollama version
#              of the row, from the table in repro_meta.ps1). A run for which that cannot be established
#              does not start (SAMPLER_UNKNOWN). meta.temp / top_p / top_k stay what the request carried
#              ("not sent" for a field it did not carry).
#              The agentic rows are written by the harness (bench\v2\agentic\harness.py), which
#              resumes - and whose checker selects - by meta.sampling. Before anything is started the
#              wrapper asks that harness whether it reads a row labelled vendor_declared /
#              engine_default as a row of its no-sampler arm (Test-HarnessReadsLabels). If it does, the
#              label is meta.sampling there as well (harness 1.3 of 2026-12-06 and later). If it does
#              not - an older harness knows that arm only as "vendor" - meta.sampling keeps the
#              harness's word, because replacing it
#              would make the harness run finished cells again. Either way the wrapper hands over the
#              label as meta.sampling_label, the sampler_* values (as text: the harness stores --meta
#              as text) and, for every field the harness is not told to send, temp / top_p / top_k =
#              "not sent" in place of the harness's own "engine default".
#   samples    per cell: -Samples, or - when it is not given - the samples_per_cell of the suite's
#              tests.json, or 3 when that file names none. Each sample is a row with sample = 1..k; the
#              score is the pass fraction. A samples_per_cell the file names and that is not a whole
#              number from 1 to 50 is refused (TESTS_BAD_SAMPLES) rather than replaced by the 3. Which
#              of the three it was is said in the log of the run and in a dry run, with the file the
#              budgets come from and the time limit.
#              A results file that already holds a base row WITHOUT a sample index - of any model -
#              is refused (MIXED_SAMPLES): one file is one generation per cell or sampled throughout.
#              So is one that holds rows of the model under a name that differs only by a trailing
#              ":latest" (MODEL_SPELLING).
#   numbers of a suite   NONE is written into this script. The token budget and the context of every test
#              are the budget_tokens and num_ctx of that test in the suite's tests.json, and those are
#              what is sent; a file in which a test names none is refused (TESTS_INCOMPLETE), because the
#              generation loops would run that test with the numbers of the corpus suites. A value that
#              is there but is not a whole number above 0 (text, a fraction, true) is none. The number of
#              samples comes from the file too (above). The agentic call limit,
#              its token budget per run and its wall clock belong to the harness and its tests.json: this
#              script passes none of them. No retry with a larger budget exists for v2.
#   time limit per request 600 s + budget_tokens / 16 (a model at 16 tok/s or more can spend its whole
#              budget), computed from the largest budget of the suite's tests.json and recorded as
#              meta.timeout_s. The agentic harness has its own wall clock.
#   rows       results_v2_<suite>.jsonl in bench\ - never a corpus file; the runners refuse those names.
#              tier = v2_<suite> ("agentic" for the agentic suite, the harness's own).
#              ONE FILE HOLDS ONE SAMPLING ARM. results_v2_<suite>.jsonl is the primary arm and nothing
#              else. The comparison arm writes results_v2_<suite>_protocol.jsonl, logs to
#              run_v2_<suite>_protocol.log and ends with "ALL DONE v2_<suite>_protocol <model>" (the
#              agentic harness keeps its .errors.jsonl and .transcripts next to that file too).
#              Why: neither the v2 checkers of the four single-turn suites nor scoring.scored_rows tell
#              the arms apart - they score a cell on the rows the file holds for it. Until the review
#              of 2026-12-06 both arms went into the one file: a primary-arm sample that had timed out
#              was then scored on the comparison arm's answer, and the text checker averaged both arms.
#              A file that already holds rows of another arm is refused (MIXED_ARMS, nothing started).
#   instance sets  A suite has two: bench\v2\<suite>\tests.json, the LIVE set a table is run on, and
#              tests_public.json, the public demonstration set - the same task ids, other instances.
#              Without -Public this script reads tests.json and nothing else. With -Public it reads
#              tests_public.json, and the rows, the log, the status file and the done line of the run
#              carry another name, so that none of them can be taken for a result of the live set:
#                rows    rehearsal_public_v2_<suite>.jsonl   (not results_*: no tool that reads the
#                        results of a suite by name finds it; the agentic side files follow the name)
#                log     run_rehearsal_public_v2_<suite>.log, status_rehearsal_public_v2_<suite>.json
#                end     "ALL DONE rehearsal_public_v2_<suite> <model>"
#              (the comparison arm: ..._protocol in each). What keeps its name is what every run on the
#              machine shares: discarded_attempts.jsonl, to which an attempt thrown away by the auto
#              fallback is appended, and the server logs (serve_*.log, lcpp_*.log). Nothing reads
#              those as results.
#              The rows themselves say which set they are from - not in the same keys for every suite:
#                a single-turn row   meta.tests_set, meta.tests_seed and meta.tests_file, as the tests
#                                    file says them; its tier stays v2_<suite>
#                an agentic row      written by the harness: meta.instance_set (the file's "set"),
#                                    meta.tests_seed, meta.instance (a fingerprint of the task
#                                    instance); tier "agentic". No meta.tests_set, no meta.tests_file.
#              The file must be what the switch says: tests.json whose header says set = "public", or
#              a tests_public.json that does not, is refused (TESTS_WRONG_SET).
#              A TESTS FILE NAMES ITS SEED ENTRY, or the run is refused (TESTS_NO_SEED; all five
#              suites, a dry run too). The entry - "seed" in the header: a text, or a whole number
#              written in digits - is what every row carries as meta.tests_seed and what the check
#              below compares; every gen.py of bench\v2 writes one. Until the repair of 2026-12-07 a
#              file without it was run, its rows carried no meta.tests_seed, and the check below
#              compared nothing: such a run could write into a results file of another set.
#              ONE RESULTS FILE HOLDS ONE INSTANCE SET. For the four single-turn suites this script
#              compares the seed entry of the tests file with meta.tests_seed of every row the results
#              file already holds - of any model - before anything is started; a row of another set,
#              or one that does not say its set, stops the run (MIXED_SETS). That is also what stops a
#              top-up after a live set was generated again: its seed entry is "live-<fingerprint of the
#              content>" in the suites that write one. The agentic harness makes that comparison itself
#              (by meta.instance), and its refusal reaches the log as HARNESS_REFUSED.
#   redraws    A sample that ended as a failed call (a time limit, an HTTP error: an ERROR row; for the
#              agentic suite a line in the .errors.jsonl file) is generated again by every later run of
#              the same command, a top-up to more samples included; a sample that ended as a wrong
#              answer never is. Each run says in its log how many of its generations were such redraws
#              ("redrawn after an error row: n of m ..."), and a single-turn row that is one carries
#              meta.redrawn_after_error.
#   meta       the stamp of the runner set (above), engine and its version (ollama / release + gguf),
#              devices the server was started with and what was asked for, VRAM per card before load and
#              after the call, the parameters the model package declares (model_params; llama.cpp:
#              gguf_sampling and server_defaults), the sampler values in force, num_ctx, num_predict,
#              done_reason, the prompt tokens the engine counted, and which instance set the tests file
#              is (a single-turn row: meta.suite, benchmark, tests_seed, tests_set, tests_file; an
#              agentic row: see "instance sets"). The sample index is the
#              row's own "sample" field. meta.host is the name the machine gives itself (Get-BenchHost).
#   placement  the logic every runner shares (repro_meta.ps1): -Devices auto, the per-model override
#              file, back to both cards after a runner death on one card with the discarded attempt kept.
#   lock       the runner registers as the owner of the GPU lock it runs under (LOCKING.md).
#
# The four single-turn suites go through the existing generation loops with other tests, budgets and
# output file: bench_new_model.ps1 (Ollama) or bench_lcpp_suite.ps1 (llama.cpp, -Raw). The response is
# stored as the engine sent it; the v2 checkers do their own normalisation.
# The agentic suite has its own harness (bench\v2\agentic\harness.py, Python 3.10+, standard library
# only). This script wraps it: it places and starts the server with the context the suite needs, loads
# the model, measures where it sits, runs the harness and hands it the same provenance as --meta.
# Agentic rows carry meta.ended_by next to done_reason (a run is many turns); a run with no usable
# outcome is not a row at all but a line in results_v2_agentic.jsonl.errors.jsonl.
# Such a line is one of two things, and the wrapper tells them apart by its meta.ended_by:
#   isolation_error   the place where the model's code runs was not there (docker created no container,
#                     lost its daemon ...). The harness stops its batch at that run. That is a failure
#                     of the ISOLATION, not of the engine: the line is not tested against the
#                     runner-death pattern below - docker's own texts hold "connection refused" and
#                     "unexpected EOF" - nothing is restarted, no second pass is made, and the log says
#                     ISOLATION FAILED !!. With cells missing the run does not say ALL DONE.
#   anything else     a transport failure: no HTTP answer, or the engine's error. Only these are read
#                     for a runner death, which is what sends an auto-placed run back to both cards.
#
# ISOLATION (agentic suite only; third external review, question 14). The agentic harness executes code
# the model writes - its run_tests tool and the hidden battery - on the machine this script runs on. The
# suite therefore does not start unless the command line says where that code may run:
#   -Isolation docker   in a container (the harness's own limits; -DockerImage names another image than
#                       its default, the image must already be on the machine)
#   -Isolation wsl      handed over as it is; whether the harness offers that mode is the harness's answer
#   -Isolation none -AcceptNoIsolation "<who accepted it and why>"
#                       on this machine, as the account that started the script. The text is stored in
#                       every row by the harness; a double quote in it is written as an apostrophe.
# The wrapper passes them as --isolation / --accept-no-isolation / --docker-image and decides nothing
# about isolation itself. Before the stand is touched it starts the harness once with --samples 0 and
# the options of the run: the harness then checks its arguments and its isolation (for docker: the
# client, the daemon, the image, one probe container) and runs nothing. If that start does not end with
# exit code 0 the run is refused with the harness's own words (HARNESS_REFUSED) - which is also what
# happens with a harness that does not know these arguments, and with an interpreter that is not a
# working Python (the Microsoft Store stub ends with exit code 9009, an old Python with a SyntaxError).
# That question is not the command line of the run word for word: what the run hands over as --meta is
# mostly measured after the model is loaded. It carries every --meta KEY the run can carry - the
# harness refuses keys it writes itself - with the value where it is known (the stamp, what is not
# sent, a label of the arm) and a placeholder where it is not. A dry run starts no interpreter: it
# prints the isolation that would be asked for.
# For the four single-turn suites nothing is executed on this machine (grading happens on the
# workstation), so -Isolation is refused there rather than silently ignored.
#
# On Ollama the context of the agentic endpoint is a setting of the SERVER (OLLAMA_CONTEXT_LENGTH), which
# a model package that declares its own "PARAMETER num_ctx" overrides. The wrapper cannot change that; it
# says so (log WARNING, meta.model_num_ctx / meta.ctx_warning) and records the context /api/ps reports
# for the loaded model when the installed Ollama reports one (meta.ctx_loaded).
#
# RAISED LIMITS (-RaisedTests, agentic only; since 2026-12-23): bench_v2_raise.ps1 hands over a tests file it
# wrote under bench\_raise\ - the tests of the runs the token budget cut, with the raised budget and context
# (v2\README.md, "Raised limits"). The run then has a results file (next to that tests file), a log and an
# ALL DONE word of its own (v2_agentic_raise_x<F>), and the harness gets the wall clock x F. The tool-call
# limit is the test's own. Not for a start by hand.
param(
  [Parameter(Mandatory=$true)][ValidateSet("coding","reasoning","text","longctx_code","agentic")][string]$Suite,
  [Parameter(Mandatory=$true)][string]$Model,
  [string]$Gguf = "",                                        # given: the model is served by llama.cpp from this file
  [ValidateRange(0,50)][int]$Samples = 0,                    # 0 = not given: the suite's samples_per_cell (tests.json), 3 when it names none
  [ValidateSet("unpinned","protocol","vendor")][string]$Sampling = "unpinned",   # "vendor" = the old name of "unpinned"
  [string]$Devices = "auto",
  [string]$KvType = "q8_0",                                  # Ollama only (llama.cpp runs q8_0 KV, as its runner always did)
  [string[]]$StopOverride = @(), [switch]$Think,             # Ollama, single-turn suites only
  [string]$Python = "python",                                # agentic: the interpreter that runs harness.py
  [string]$Isolation = "",                                   # agentic, REQUIRED: docker | wsl | none - where model-written code may run
  [string]$AcceptNoIsolation = "",                           # agentic, required with -Isolation none: who accepted it and why
  [string]$DockerImage = "",                                 # agentic, optional with -Isolation docker: the image (default: the harness's own)
  [switch]$Public,                                           # a rehearsal on the PUBLIC instance set (tests_public.json), in files of its own
  [string]$RaisedTests = "",                                 # agentic, from bench_v2_raise.ps1 only: the name of a raised tests file in bench\_raise
  [switch]$DryRun
)
$ErrorActionPreference = "Continue"
$Suite = $Suite.ToLowerInvariant(); $Sampling = $Sampling.ToLowerInvariant(); if ($Sampling -eq "vendor") { $Sampling = "unpinned" }
$Devices = (($Devices.Trim() -replace '[\s,;]+', ',').Trim(',')).ToLowerInvariant()
$bench  = Join-Path $HOME "bench"
$here   = $PSScriptRoot                                      # the runners sit next to this file
$testsName = if ($Public) { "tests_public.json" } else { "tests.json" }   # the live set unless the command line says -Public
$tests  = Join-Path (Join-Path (Join-Path $bench "v2") $Suite) $testsName
$tag    = "v2_" + $Suite                                     # the tier of the single-turn rows: names the test set, not the arm
# One results file holds one sampling arm (header, "rows"). The primary arm keeps the plain names; any
# other arm carries its name in the results file, the log, the status file and the ALL DONE line, so a
# finished comparison run can never be read as "v2_<suite> is done for this model".
$runTag = if ($Sampling -eq "unpinned") { $tag } else { $tag + "_" + $Sampling }
# A rehearsal on the public set (header, "instance sets") is named as one in everything it leaves
# behind, and its rows do not go into a file called results_*: nothing that looks for the results of a
# suite by name - v2\aggregate.py, v2\pilot_check.py, a copy of results_*.jsonl - finds them by accident.
if ($Public) { $runTag = "rehearsal_public_" + $runTag }
$resN   = if ($Public) { $runTag + ".jsonl" } else { "results_" + $runTag + ".jsonl" }
$engine = if ($Gguf) { "llama.cpp" } else { "ollama" }
function Say([string]$m) { if ($DryRun) { Write-Output ("DRYRUN " + $m) } else { Add-Content (Join-Path $bench ("run_" + $runTag + ".log")) ("[{0}] {1}" -f (Get-Date -Format HH:mm:ss), $m) -Encoding utf8 } }
$raise = 0                                                   # the factor of a raised run (header, "RAISED LIMITS"); 0: the suite's own limits
if ($RaisedTests) {
  if (($Suite -ne "agentic") -or $Public -or ($Sampling -ne "unpinned") -or ($RaisedTests -cnotmatch '^raise_v2_agentic_x([248])_\w+\.json$')) { Say ("BAD_ARGS -RaisedTests '{0}' is for bench_v2_raise.ps1: -Suite agentic, the primary arm, the live set, and the name of a file raise_v2_agentic_x<F>_<stamp>_n<n>.json in bench\_raise; nothing was started" -f $RaisedTests); return }
  $raise  = [int]$Matches[1]
  $tests  = Join-Path (Join-Path $bench "_raise") $RaisedTests
  $runTag = "v2_agentic_raise_x" + $raise
  $resN   = "_raise\" + ($RaisedTests -replace '\.json$', '.jsonl')
}
# The shared library: arms and labels (Get-BenchRowArm), the resume pass, and for the agentic suite the
# placement logic. An old copy is refused here, before any file is looked at.
try { . (Join-Path $bench "repro_meta.ps1") } catch {}
if (-not ($script:ReproMetaVersion -ge 10)) { Say "REPRO_META_STALE: bench\repro_meta.ps1 is missing or older than this runner needs - aborting (no rows written)"; return }
# The two questions that are asked of the rows a results file already holds, before anything is
# started - answered in ONE pass over the file, each row parsed once (until the repair of 2026-12-07
# each question read the whole file). Read-only. A line that is not JSON is not a row.
# -> @{ arm; set }, each "" or a text for the log:
#   .arm   the first row of $path that belongs to another ARM than $arm. The arm of a stored row is its
#          "sampling" field, else meta.sampling, else "protocol" (the corpus convention: a row that
#          says nothing was generated at temperature 0.2); the labels vendor_declared, engine_default,
#          vendor_card and the old "vendor" are all the unpinned arm (Get-BenchRowArm). Such a row
#          ends the pass: MIXED_ARMS is what the run then says, whatever else the file holds.
#   .set   (only with $checkSet, and only when no row of another arm was found) the first row that
#          was generated from ANOTHER instance set than the tests file of this run, whose seed entry
#          is $seed. The two instance sets of a suite share their test ids, so a results file that
#          held both would give a cell samples of two different tasks; and a live set that was
#          generated again is another set too (its seed entry carries a fingerprint of the content).
#          The runners write the seed entry of the tests file they read into every row
#          (meta.tests_seed). A row - of any model - that carries another one, or none, is such a row.
#          $seed is never empty: a tests file without a seed entry does not get this far (TESTS_NO_SEED).
function Find-OtherRows([string]$path, [string]$arm, [string]$seed, [bool]$checkSet) {
  $out = @{ arm = ""; set = "" }
  if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { return $out }
  $n = 0
  foreach ($ln in (Get-Content -LiteralPath $path -Encoding UTF8)) {
    $n++
    if (-not $ln.Trim()) { continue }
    try { $o = $ln | ConvertFrom-Json } catch { continue }
    $a = Get-BenchRowArm $o
    if ($a -ne $arm) { $out.arm = ("line {0}: model {1}, test {2}, arm '{3}'" -f $n, [string]$o.model, [string]$o.test_id, $a); $out.set = ""; return $out }
    if ((-not $checkSet) -or $out.set -or ($null -eq $o.test_id)) { continue }
    $have = $null
    try { $have = $o.meta.tests_seed } catch { $have = $null }
    if ($null -eq $have) { $out.set = ("line {0}: model {1}, test {2}, the row does not say which instance set it is from (no meta.tests_seed)" -f $n, [string]$o.model, [string]$o.test_id) }
    elseif ([string]$have -cne $seed) { $out.set = ("line {0}: model {1}, test {2}, meta.tests_seed '{3}'" -f $n, [string]$o.model, [string]$o.test_id, [string]$have) }
  }
  return $out
}

# -Think / -StopOverride are fields of the Ollama single-turn request; nothing else here can send them,
# and a run that silently ignored them would be labelled as something it is not.
if (($Think -or $StopOverride.Count) -and (($engine -ne "ollama") -or ($Suite -eq "agentic"))) { Say "BAD_ARGS -Think / -StopOverride apply to the single-turn suites on Ollama only; nothing was started"; return }
# Isolation (header, "ISOLATION"). Decided from the command line alone, before any file is looked at,
# and in a dry run just the same. A double quote cannot be passed to a program intact by PowerShell 5.1,
# so one in the acceptance text is written as an apostrophe (as in every --meta value).
$iso = $Isolation.Trim().ToLowerInvariant()
$isoAccept = (($AcceptNoIsolation -replace '"', "'") -replace '[\r\n]+', ' ').Trim()
$isoImage = $DockerImage.Trim()
if ($Suite -ne "agentic") {
  if ($iso -or $isoAccept -or $isoImage) { Say "BAD_ARGS -Isolation / -AcceptNoIsolation / -DockerImage belong to -Suite agentic, the one suite that executes model-written code on this machine; nothing was started"; return }
} else {
  if (-not $iso) { Say "ISOLATION_REQUIRED the agentic suite executes code the model writes (its run_tests tool and the hidden battery) on this machine, so it does not start until the command line says where that code may run: -Isolation docker, or -Isolation none -AcceptNoIsolation ""<who accepted it and why>"" (wsl is passed on if the harness offers it); nothing was started"; return }
  if (@("docker", "wsl", "none") -notcontains $iso) { Say ("BAD_ARGS -Isolation '{0}' - must be docker, wsl or none; nothing was started" -f $Isolation); return }
  if ($iso -eq "none") {
    if (@($isoAccept -split '\s+' | Where-Object { $_ }).Count -lt 2) { Say "ISOLATION_REQUIRED -Isolation none means: code the model writes runs on this machine as the account that started this script. That has to be accepted in words, which are stored in every row: add -AcceptNoIsolation ""<who accepted it and why>"" (a name and a reason - more than one word); nothing was started"; return }
  } elseif ($isoAccept) { Say ("BAD_ARGS -AcceptNoIsolation belongs to -Isolation none; with -Isolation {0} there is nothing to accept, and a row cannot say both; nothing was started" -f $iso); return }
  if ($isoImage -and ($iso -ne "docker")) { Say "BAD_ARGS -DockerImage belongs to -Isolation docker; nothing was started"; return }
}
if (-not (Test-Path -LiteralPath $tests -PathType Leaf)) {
  if ($Public) { Say ("TESTS_MISSING {0} - -Public runs the suite's PUBLIC instance set, and that file is not on this machine. It is not among the files that are copied to the GPU machine (DEPLOY.md, section 1): a rehearsal runs where bench\v2 lies in full; nothing was started" -f $tests) }
  else { Say ("TESTS_MISSING {0} - copy bench\v2 to this machine first; nothing was started" -f $tests) }
  return
}
$doc = $null
try { $doc = Get-Content -LiteralPath $tests -Raw -Encoding UTF8 | ConvertFrom-Json } catch { $doc = $null }
if (($null -eq $doc) -or (@($doc.tests).Count -eq 0)) { Say ("TESTS_MISSING {0} cannot be read; nothing was started" -f $tests); return }
# The file must be what the command line says it is (header, "instance sets"): the names of the results
# file, the log and the ALL DONE line follow the switch, the rows follow the file.
$setWord = ([string]$doc.set).Trim().ToLowerInvariant()
if ($Public -and ($setWord -ne "public")) { Say ("TESTS_WRONG_SET {0} says set = '{1}', and -Public is a rehearsal on the public instance set: its rows go to {2}, which says so in its name. A file that is not the public set must not be run under that name; nothing was started" -f $tests, [string]$doc.set, $resN); return }
if ((-not $Public) -and ($setWord -eq "public")) { Say ("TESTS_WRONG_SET {0} says set = 'public', and without -Public this script writes to {1}, the results of the LIVE set. The public instance set is run with -Public and goes to a file of its own; nothing was started" -f $tests, $resN); return }
# The seed entry of the tests file (header, "instance sets") names the instance set: the generation
# loops and the agentic harness write it into every row as meta.tests_seed, and the one-instance-set
# check further down compares by it (the single-turn suites; the harness compares by meta.instance). A
# file that names none is refused - for all five suites, and in a dry run. What counts as an entry: a
# text that is not blank, or a whole number written in digits (what
# the public sets carry). Anything else - the key absent, null, a blank text, a fraction, a number in
# exponent form, true, a list, an object - is none: either the rows would carry no meta.tests_seed, or
# a value that does not come back from a results file as the text it was compared by.
# -> the entry as the text the rows are compared by, or "" for "none".
function Get-SeedEntry($v) {
  if ($v -is [string]) { if ($v.Trim()) { return $v } else { return "" } }
  if (($v -is [int]) -or ($v -is [long]) -or ($v -is [decimal])) {
    $s = [string]::Format([System.Globalization.CultureInfo]::InvariantCulture, "{0}", $v)
    if ($s -match '^-?\d+$') { return $s }
  }
  return ""
}
$seedWord = Get-SeedEntry $doc.seed
if (-not $seedWord) {
  $seedIs = "the header has no ""seed"", or it is null"
  if ($null -ne $doc.seed) {
    $seedShown = ""
    try { $seedShown = [string](ConvertTo-Json -InputObject $doc.seed -Compress -Depth 3) } catch { $seedShown = "" }
    $seedShown = ($seedShown -replace '\s+', ' ').Trim()
    if ($seedShown.Length -gt 80) { $seedShown = $seedShown.Substring(0, 80) + "..." }
    $seedIs = ("its ""seed"" is {0}, which is neither a text that is not blank nor a whole number written in digits" -f $(if ($seedShown) { $seedShown } else { "a value of type " + $doc.seed.GetType().Name }))
  }
  Say ("TESTS_NO_SEED {0} names no seed entry ({1}). The seed entry says which instance set a tests file is: every row of a run carries it as meta.tests_seed, the checkers tell the sets apart by it, and a results file of a single-turn suite is kept to one set by it. Every gen.py of bench\v2 writes the entry: generate the file again, or copy it again from where it was generated, rather than add one by hand. Nothing was started" -f $tests, $seedIs)
  return
}
# A budget or a context of the suite file as this script takes it: a whole number above 0, written as a
# JSON number or as digits in a string - what the generation loops then cast to [int] themselves. Anything
# else (text, a fraction, true / false, a negative number, nothing) is 0: "the test names none". Until
# the second step of the repair of 2026-12-07 the value was cast to [int] as it stood. A budget that was
# text gave a PowerShell cast error - on the error stream when the script was started plainly, and the
# end of the script, before any refusal line, under a caller that catches errors; a fraction was
# rounded and true became 1, and those went on to the generation loop.
function Get-SuiteWhole($v) {
  $n = [long]0
  if (($v -is [int]) -or ($v -is [long])) { $n = [long]$v }
  elseif ((($v -is [double]) -or ($v -is [decimal]) -or ($v -is [single])) -and ($v -eq [math]::Floor($v)) -and ([math]::Abs([double]$v) -lt 2000000000)) { $n = [long]$v }
  elseif (($v -is [string]) -and ($v.Trim() -match '^\d{1,9}$')) { $n = [long]$v.Trim() }
  if (($n -lt 1) -or ($n -gt 2000000000)) { return 0 }
  return [int]$n
}
# the suite's own budgets: the largest of the set decides the time limit and the agentic server context
$maxBudget = 0; $maxCtx = 0
foreach ($t in $doc.tests) {
  $sb = Get-SuiteWhole $t.budget_tokens; if ($sb -gt $maxBudget) { $maxBudget = $sb }
  $sc = Get-SuiteWhole $t.num_ctx; if ($sc -gt $maxCtx) { $maxCtx = $sc }
}
if (($maxBudget -le 0) -or ($maxCtx -le 0)) { Say ("TESTS_MISSING {0} carries no budget_tokens / num_ctx; nothing was started" -f $tests); return }
# EVERY test must carry its own budget and context. The generation loops this script starts take a
# test's own values when it has them and otherwise the numbers of the corpus suites - which are not this
# suite's, and which no suite file would show. Such a file is refused rather than run on borrowed numbers.
# A value that is there but is no whole number above 0 (Get-SuiteWhole) is none: the loops could not use it.
function Test-Positive($v) { return ((Get-SuiteWhole $v) -gt 0) }
$bare = @($doc.tests | Where-Object { (-not (Test-Positive $_.budget_tokens)) -or (-not (Test-Positive $_.num_ctx)) } | ForEach-Object { [string]$_.id })
if ($bare.Count) { Say ("TESTS_INCOMPLETE {0}: {1} test(s) carry no budget_tokens or no num_ctx of their own ({2}{3}) - a value that is not a whole number above 0 counts as none - they would be run with the numbers of the corpus suites, which are not this suite's; nothing was started" -f $tests, $bare.Count, (($bare | Select-Object -First 5) -join ", "), $(if ($bare.Count -gt 5) { ", ..." } else { "" })); return }
$timeout = 600 + [int][math]::Ceiling($maxBudget / 16.0)
# samples per cell: the command line, else the suite file, else 3 - and the log / the dry run say which.
# A samples_per_cell the file NAMES and this script cannot take (not a whole number from 1 to 50) is
# refused: the run would otherwise use the script's own 3 in place of a number the owner of the suite
# wrote down, and say of that file that it names none.
$samplesFrom = "-Samples"
if ($Samples -le 0) {
  $spcProp = $doc.PSObject.Properties["samples_per_cell"]
  if (($null -eq $spcProp) -or ($null -eq $spcProp.Value)) { $Samples = 3; $samplesFrom = "this script's default - the suite's tests.json names no samples_per_cell" }
  else {
    $spcRaw = $spcProp.Value; $spc = -1
    if (($spcRaw -is [int]) -or ($spcRaw -is [long])) { $spc = [long]$spcRaw }
    elseif ((($spcRaw -is [double]) -or ($spcRaw -is [decimal])) -and ($spcRaw -eq [math]::Floor($spcRaw)) -and ([math]::Abs([double]$spcRaw) -lt 1000000)) { $spc = [long]$spcRaw }
    elseif (($spcRaw -is [string]) -and ($spcRaw.Trim() -match '^\d{1,6}$')) { $spc = [long]$spcRaw.Trim() }
    if (($spc -lt 1) -or ($spc -gt 50)) { Say ("TESTS_BAD_SAMPLES {0} names samples_per_cell '{1}', which is not a whole number from 1 to 50. The number of samples is the suite's to say, and this script does not put its own 3 in place of a number the file names; correct the file, or say the number with -Samples. Nothing was started" -f $tests, (([string]$spcRaw) -replace '\s+', ' ')); return }
    $Samples = [int]$spc; $samplesFrom = "samples_per_cell of the suite's tests.json"
  }
}
# One results file, one arm: looked at before anything is started, stopped or written (the dry run
# looks too, so it tells the truth about what a run would do; it only reads).
$other = Find-OtherRows (Join-Path $bench $resN) $Sampling $seedWord ($Suite -ne "agentic")
if ($other.arm) { Say ("MIXED_ARMS {0} already holds rows of another sampling arm ({1}). One results file holds one arm, because the checkers score whatever rows a file holds for a cell; move those rows into a file of their own before a -Sampling {2} run writes here. Nothing was started" -f $resN, $other.arm, $Sampling); return }
# ... and one instance set (header, "instance sets"). The four single-turn suites: by meta.tests_seed,
# here (the same pass over the file). The agentic suite: by the harness, when it is asked whether it
# accepts the run.
if ($other.set) { Say ("MIXED_SETS {0} already holds a row generated from another instance set than {1}, whose seed entry is '{2}' ({3}). One results file holds one instance set: the sets of a suite share their test ids, so a cell would get samples of different tasks, and a tests file that was generated again is another set. Move the rows that are there into a file of their own (keep them) before this run writes here. Nothing was started" -f $resN, $tests, $seedWord, $other.set); return }
# What a rehearsal is, said in the log of the run and in the dry run before anything else. The line
# does not spell out the last line of a finished run: a poller that waits for those words anywhere in
# the log would read this announcement as the end of the run.
$rehearsal = ""
if ($Public) { $rehearsal = ("PUBLIC REHEARSAL: this run reads the public instance set ({0}), not the live one. Rows -> {1}, log -> run_{2}.log; the word a finished run ends with is {2}. Nothing of it is a result of the live set, and no file of the live set is read or written" -f $tests, $resN, $runTag) }

# ============================================================== the four single-turn suites
if ($Suite -ne "agentic") {
  $common = @{ Model = $Model; TestsFile = @($tests); ResultsFile = $resN; Tier = $tag; RunTag = $runTag; TimeoutSec = $timeout
               Samples = $Samples; Sampling = $Sampling; Devices = $Devices }
  if ($DryRun) { $common["DryRun"] = $true }
  # What this run takes from the suite's files and where each number comes from: said before the
  # generation loop is started, in the log of the run as in a dry run (the loop's own "run mode" line
  # names the number of samples, not its source).
  Say ("bench_v2.ps1  suite=v2_{0}  samples per cell: {1} ({2})  budgets and contexts: per test, from {3}  time limit per request: {4} s (600 + largest budget {5} / 16)" -f $Suite, $Samples, $samplesFrom, $tests, $timeout, $maxBudget)
  if ($rehearsal) { Say $rehearsal }
  if ($engine -eq "ollama") {
    $common["KvType"] = $KvType
    if ($Think) { $common["Think"] = $true }
    if ($StopOverride.Count) { $common["StopOverride"] = $StopOverride }
    & (Join-Path $here "bench_new_model.ps1") @common
  } else {
    # -Suite coding only picks the row layout (top-level vram, like the Ollama coding rows); tests,
    # budgets, tier, files and the ALL DONE word all come from the arguments
    & (Join-Path $here "bench_lcpp_suite.ps1") @common -Gguf $Gguf -Suite coding -Raw
  }
  return
}

# ============================================================================= agentic suite
$harness = Join-Path (Join-Path (Join-Path $bench "v2") "agentic") "harness.py"
$resF    = Join-Path $bench $resN
$errF    = $resF + ".errors.jsonl"
$logF    = Join-Path $bench ("run_" + $runTag + ".log")
$statusF = Join-Path $bench ("status_" + $runTag + ".json")
function Log($m) { if ($DryRun) { return }; Add-Content $logF ("[{0}] {1}" -f (Get-Date -Format HH:mm:ss), $m) -Encoding utf8 }
function Flush($s) { if ($DryRun) { return }; ($s | ConvertTo-Json -Compress) | Set-Content $statusF -Encoding utf8 }

if ($Devices -ne "auto" -and $Devices -notmatch '^\d+(,\d+)*$') { Say "BAD_DEVICES '$Devices' - must be auto or a list like 0,1; aborting (no rows written)"; return }
if (-not (Test-Path -LiteralPath $harness -PathType Leaf)) { Say ("HARNESS_MISSING {0} - copy bench\v2\agentic to this machine first; nothing was started" -f $harness); return }
# The interpreter is looked for before the stand is touched. A name that resolves to nothing used to
# surface only after the servers had been stopped and the model loaded - and then not even as a failure:
# PowerShell leaves the exit code at 0 for a command it could not start, so the log said "harness pass
# 1 ended, exit code 0" and, with rows of an earlier run in the file, ALL DONE.
$pyCmd = @(Get-Command $Python -ErrorAction SilentlyContinue)[0]
if (-not $pyCmd) { Say ("PYTHON_MISSING '{0}' is not a command on this machine - the agentic harness needs Python 3.10+ (name the interpreter with -Python); nothing was started" -f $Python); return }
# The harness writes a sample index on every row. A base row without one - of any model - means the
# file holds the other layout (written by hand or by another tool): refused, as in the single-turn
# runners. So are rows of this model under a name that differs only by ":latest" (Get-BenchResume).
$resume = Get-BenchResume -ResFile $resF -Sampling $Sampling -Sampled $true -Model $Model
$refuse = Get-BenchResumeRefusal $resF $resume $true $Model
if ($refuse) { Say ($refuse + "; nothing was started"); return }
# llama.cpp, unpinned arm: the label needs the GGUF's own sampler metadata - read before the stand is touched
$ggufDecl = $null
if ($engine -eq "llama.cpp") {
  $ggufDecl = Get-BenchGgufSampling $Gguf
  if (($Sampling -ne "protocol") -and (Test-Path -LiteralPath $Gguf) -and (-not $ggufDecl.ok)) { Say ("SAMPLER_UNKNOWN {0} - an unpinned run is labelled by what the GGUF declares about sampling, and its header could not be read: {1}; nothing was started" -f (Split-Path $Gguf -Leaf), $ggufDecl.why); return }
}

$ctx = $maxCtx                                                # the largest num_ctx of the suite's tests.json: the OpenAI endpoint has no num_ctx field, the SERVER must have it
# Vendor card (header, "sampling"; repro_meta.ps1 "vendor cards"): only the primary arm looks. $card = the
# entry for this model, if any; $cardUse = the same once the run has established that the model package
# declares no sampler parameter. A file that cannot be used stops the run here.
$card = $null; $cardUse = $null
if ($Sampling -ne "protocol") {
  $card = Get-BenchVendorCard $Model $bench
  if ($card -and $card["error"]) { Say ("BAD_VENDOR_CARDS " + $card["why"] + "; nothing was started"); return }
}
# what a request of the harness can carry of a card on this engine (Ollama: the OpenAI-compatible endpoint)
$cardEndpoint = "openai"
# One sampler setting per model in a results file (header, "sampling"; repro_meta.ps1): the rows this
# model already has keep their label. What vendor_cards.json alone decides is decided here, before the
# harness is asked and before the stand is touched; the rest when the label of the run is final
# (Get-RunLabelRefusal below).
if ($Sampling -ne "protocol") {
  $labelCheck = Get-BenchLabelCheck -ResFile $resF -Resume $resume -Model $Model -Card $card -Engine $engine -Endpoint $cardEndpoint
  if ($labelCheck.refuse) { Say ($labelCheck.refuse + "; nothing was started"); return }
}
# The label of the run is final - $cd is Resolve-BenchVendorCard's decision ($null: no entry), $m the
# record built WITHOUT the card: may its rows stand next to the rows the model already has? "" or the
# text for the log (MIXED_LABELS); a note about rows that still say "vendor" is logged from here.
function Get-RunLabelRefusal($cd, $m) {
  if ($Sampling -eq "protocol") { return "" }
  $lc = Get-BenchLabelCheck -ResFile $resF -Resume $resume -Model $Model -Card $card -Label $(if ($cd -and $cd.use) { $script:BenchLabelCard } else { [string]$m["sampling"] }) -Engine $engine -Endpoint $cardEndpoint
  if ($lc.note) { Log $lc.note }
  return $lc.refuse
}
$ollama = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
$srvFile = Join-Path $bench "llamacpp_path.txt"
$srv = if (Test-Path $srvFile) { ([string](Get-Content $srvFile -Raw)).Trim() } else { "" }
# llama.cpp for a tool-use loop: one slot (the context is divided between slots), the chat template's
# own tool format (--jinja), reasoning kept inline as in the other runners (the harness strips it)
$srvArgs = @("-m", $Gguf, "--ctx-size", "$ctx", "--flash-attn", "on", "--cache-type-k", "q8_0", "--cache-type-v", "q8_0",
  "--n-gpu-layers", "99", "--host", "127.0.0.1", "--port", "8080", "--jinja", "--reasoning-format", "none", "-np", "1")
$baseUrl = if ($engine -eq "ollama") { "http://127.0.0.1:11434/v1" } else { "http://127.0.0.1:8080/v1" }

# What the harness is told about the stand, as --meta KEY=VALUE (the harness stores the values as text).
# PowerShell 5.1 cannot pass an argument that holds a double quote to a program intact, so quotes in a
# value (a declared stop sequence, say) are written as apostrophes.
function Meta-Args($pairs) {
  $out = @()
  foreach ($k in $pairs.Keys) {
    $v = (([string]$pairs[$k]) -replace '"', "'" -replace '[\r\n]+', ' ').Trim()
    if ($v -ne "") { $out += @("--meta", ($k + "=" + $v)) }
  }
  return $out
}
# The values of a vendor card as harness arguments: the three the harness has options for, the rest as
# extra request fields (--body KEY=JSON).
function Card-Args($send) {
  $a = @()
  foreach ($k in @($send.Keys)) {
    $v = Format-BenchNumber $send[$k]
    if ($k -eq "temperature") { $a += @("--temperature", $v) } elseif ($k -eq "top_p") { $a += @("--top-p", $v) } elseif ($k -eq "top_k") { $a += @("--top-k", $v) } else { $a += @("--body", ($k + "=" + $v)) }
  }
  return $a
}
# The harness command line for the stand as it is right now. -N: the number of samples (0 = the
# question put to the harness before the stand is touched, see Test-HarnessAccepts); -CardOn: the
# vendor card whose values the requests carry.
function Harness-Args($pairs, [int]$N = $Samples, $CardOn = $cardUse) {
  # where model-written code may run: the harness's own arguments, passed on as given (header, "ISOLATION")
  $a = @("-B", $harness, "--isolation", $iso)
  if ($iso -eq "none") { $a += @("--accept-no-isolation", $isoAccept) }
  if ($isoImage) { $a += @("--docker-image", $isoImage) }
  if ($raise) { $a += @("--wall", [string](3600 * $raise)) }   # the harness's own 3600 s, raised with the budget
  # the harness's word for the arm that sends no sampler field is "vendor" (v2\agentic\harness.py --sampling)
  $a += @("--base-url", $baseUrl, "--model", $Model, "--tests", $tests, "--out", $resF, "--samples", "$N", "--sampling", $(if ($Sampling -eq "unpinned") { "vendor" } else { $Sampling }))
  # the comparison arm on llama.cpp pins what every llama.cpp runner pins next to temperature 0.2
  if (($engine -eq "llama.cpp") -and ($Sampling -eq "protocol")) { $a += @("--top-p", "0.9", "--top-k", "40") }
  if ($CardOn) { $a += (Card-Args (Split-BenchVendorCard $CardOn $engine $cardEndpoint).send) }
  return ($a + (Meta-Args $pairs))
}
# The --meta pairs of the QUESTION put to the harness before the stand is touched (Test-HarnessAccepts).
# The run hands over some thirty pairs, most of them measured after the model is loaded; the harness
# refuses a KEY it writes itself or a grader reads (exit code 2), and a `sampling` word of another arm
# than the requests belong to (exit code 1). Asked with the stamp alone, such a refusal would come only
# after the model had been loaded. So the question carries every key a run on this engine can hand
# over: $pairs as they are (the stamp), what is NOT sent as the run will say it (known without a
# server), -Label as meta.sampling when one is given, and a placeholder for everything that is
# measured later. The selftest checks that no run hands over a key its question did not carry.
$script:AskedLater = "(asked before the stand was touched; the run says the value)"
function Question-Pairs($pairs, [string]$Label = "", $CardOn = $null) {
  $q = [ordered]@{}
  foreach ($k in @($pairs.Keys)) { $q[$k] = $pairs[$k] }
  $keys = @("devices", "devices_requested", "gpus", "kv_cache", "flash_attn", "vram_idle", "vram_after_load", "server_ctx",
            "placement_warning", "devices_override", "auto_fallback", "sampling_label", "sampler_doc", "sampler_note")
  if ($engine -eq "ollama") { $keys += @("ollama", "digest", "model_params", "gpu_pct", "model_num_ctx", "ctx_loaded", "ctx_warning") }
  else { $keys += @("release", "gguf", "server_defaults", "gguf_sampling") }
  foreach ($n in $script:BenchSamplerDeclKeys) { $keys += @(("sampler_" + $n), ("sampler_" + $n + "_source")) }
  if ($CardOn) { $keys += @("sampler_card_url", "sampler_card_date") }
  foreach ($k in $keys) { if (-not $q.Contains($k)) { $q[$k] = $script:AskedLater } }
  if ($Label) { $q["sampling"] = $Label }
  # temp / top_p / top_k of a field the run does not send: the same request builders the run uses
  $sentNow = $(if ($engine -eq "ollama") { Read-BenchSent (New-OllamaBody -Model $Model -Prompt "" -NumCtx 1 -NumPredict 1 -Sampling $Sampling) } else { Read-BenchSent (New-LcppBody -Prompt "" -MaxTokens 1 -Sampling $Sampling) })
  if ($CardOn) {
    $cs = (Split-BenchVendorCard $CardOn $engine $cardEndpoint).send
    foreach ($pr in @(@("temp", "temperature"), @("top_p", "top_p"), @("top_k", "top_k"))) { if ($cs.Contains($pr[1])) { $sentNow[$pr[0]] = $cs[$pr[1]] } }
  }
  Add-NotSentPairs $q $sentNow
  return $q
}
# Does the harness accept this run? Asked BEFORE the stand is touched, by starting it once with the
# options of the run, the --meta keys of the run (Question-Pairs) and --samples 0: it then reads its
# arguments and the results file, checks the isolation it was asked for (docker: the client, the daemon,
# the image, one probe container) and runs nothing. Exit code 0 is "yes". Anything else is a refusal,
# in the harness's own words: no isolation to be had, a mode it does not offer, a --meta key it does
# not take, a harness that does not know --isolation at all (older than the wrapper needs), or an
# interpreter that is not a working Python - then the run must not go on to load a model for nothing,
# and above all must not run model-written code under another arrangement than the one that was asked for.
# -> @{ ok; code; said }. A call that cannot be made at all (no such interpreter) is a refusal too.
function Test-HarnessAccepts($pairs, $CardOn = $null) {
  $out = @(); $code = -1; $said = ""
  try { $global:LASTEXITCODE = 0; $hargs = @(Harness-Args $pairs 0 $CardOn | ForEach-Object { ConvertTo-BenchNativeArg ([string]$_) }); $out = @(& $Python @hargs 2>&1); $code = $LASTEXITCODE } catch { $code = -1; $said = [string]$_.Exception.Message }
  $global:LASTEXITCODE = 0
  if (-not $said) { $said = [string](@($out | ForEach-Object { ([string]$_).Trim() } | Where-Object { $_ }) | Select-Object -Last 1) }
  if ($said.Length -gt 600) { $said = $said.Substring(0, 600) + "..." }
  # what the harness itself says about the isolation it checked (its line "isolation: ...")
  $isoLine = [string](@($out | ForEach-Object { ([string]$_).Trim() } | Where-Object { $_ -like "isolation: *" }) | Select-Object -First 1)
  return @{ ok = ($code -eq 0); code = $code; said = $said; iso = $isoLine }
}
# Does this harness read a row whose meta.sampling is a LABEL (vendor_declared / engine_default) as a
# row of its no-sampler arm? It resumes by meta.sampling, and its checker selects the rows to score with
# the same function, so the wrapper may put the label there only if the answer is yes: with a harness
# that does not, every finished cell would be run again, and "checker.py --arm vendor" would find none.
# Asked of the harness itself: its row_arm() of such a row must equal what its sampling_arm() calls a
# request without sampler fields. One short start of the interpreter with -B (nothing is written), no
# server; any failure - an interpreter that is not Python, a harness without those functions - is "no".
function Test-HarnessReadsLabels {
  $code = "import sys; sys.path.insert(0, sys.argv[1]); import harness; a = harness.sampling_arm({}); print('LABELS-' + ('READ' if all(harness.row_arm({'meta': {'sampling': s}}) == a for s in ('vendor_declared', 'engine_default')) else 'NOT-READ'))"
  $out = @()
  try { $global:LASTEXITCODE = 0; $out = @(& $Python -B -c $code (Split-Path $harness -Parent) 2>&1) } catch { return $false }
  return (($LASTEXITCODE -eq 0) -and (@($out | ForEach-Object { [string]$_ }) -contains "LABELS-READ"))
}
# A sampler field the harness is not told to send says "not sent" in the row, as in every other v2 row
# (the harness's own text for it is "engine default" - a claim about what applied, and wrong wherever the
# package declares the value). $m is the meta the library built for what this arm sends on this engine;
# --meta is applied after the harness's own keys, so these three replace them. A field that IS sent is
# left to the harness, which records the number it sent.
function Add-NotSentPairs($pairs, $m) {
  foreach ($k in @("temp", "top_p", "top_k")) { if ([string]$m[$k] -eq $script:BenchNotSent) { $pairs[$k] = $script:BenchNotSent } }
}
# What the rows say about the sampler, handed to the harness as --meta (text): the label and, for each
# of the five parameters, the value in force and its source. $m is a meta built by Repro-Meta /
# New-BenchLcppMeta for this stand. The harness's own meta.sampling ("protocol" / "vendor") is replaced
# by the label only when this harness reads the label as that arm ($labelsRead, see above).
function Add-SamplerPairs($pairs, $m) {
  $pairs["sampling_label"] = [string]$m["sampling"]
  if ($labelsRead -and (@($script:BenchLabelDeclared, $script:BenchLabelEngine) -contains [string]$m["sampling"])) { $pairs["sampling"] = [string]$m["sampling"] }
  # vendor_card: handed over as meta.sampling always. A run that sends the card's values is refused before
  # the stand is touched unless the harness takes them together with this label (Test-HarnessAccepts).
  if ([string]$m["sampling"] -eq $script:BenchLabelCard) { $pairs["sampling"] = $script:BenchLabelCard }
  Add-NotSentPairs $pairs $m
  foreach ($k in @($m.Keys | Where-Object { $_ -like "sampler_*" })) {
    $v = $m[$k]
    $pairs[$k] = $(if ($null -eq $v) { "unknown" } else { [string]::Format([System.Globalization.CultureInfo]::InvariantCulture, "{0}", $v) })
  }
}
function Count-Lines([string]$path) { if (Test-Path -LiteralPath $path) { return @(Get-Content -LiteralPath $path -Encoding UTF8 | Where-Object { $_.Trim() }).Count } else { return 0 } }
# Runner death as the harness sees it: no HTTP answer, or the engine saying its runner is gone. Read
# from the error rows this pass added; a 4xx/5xx that carries the model's own malformed output is not it.
$deathRx = 'runner process|out of memory|CUDA error|connection (was |is )?(closed|reset|refused|aborted)|forcibly closed|actively refused|RemoteDisconnected|IncompleteRead|EOF occurred|unexpected EOF|No connection could be made|\[WinError 100(53|54|61)\]|timed out waiting for llama runner'
# -> @{ count = lines this pass added; iso = those of them that are isolation failures (meta.ended_by =
# isolation_error), isoText = the first of them; transport = the others; death = the first transport
# line that reads like a runner death }. An isolation failure is never tested against $deathRx (header,
# "Such a line is one of two things"). A line that is not JSON counts as a transport line, as before.
function Read-NewErrors([int]$skip) {
  $o = @{ count = 0; transport = 0; iso = 0; isoText = ""; death = "" }
  if (-not (Test-Path -LiteralPath $errF)) { return $o }
  $lines = @(Get-Content -LiteralPath $errF -Encoding UTF8 | Where-Object { $_.Trim() })
  for ($i = $skip; $i -lt $lines.Count; $i++) {
    $o.count++
    $r = $null; $ended = ""
    try { $r = $lines[$i] | ConvertFrom-Json } catch { $r = $null }
    try { if ($r -and $r.meta) { $ended = ([string]$r.meta.ended_by).Trim() } } catch { $ended = "" }
    $txt = ""
    try { $txt = [string]$r.response; if ($txt.Length -gt 200) { $txt = $txt.Substring(0, 200) } } catch { $txt = "" }
    if ($ended -eq "isolation_error") {
      $o.iso++
      if (-not $o.isoText) { $o.isoText = ([string]$r.test_id + " sample " + [string]$r.sample + ": " + $txt) }
      continue
    }
    $o.transport++
    try { if ($r -and (-not $o.death) -and ([string]$r.response -match $deathRx)) { $o.death = ([string]$r.test_id + " sample " + [string]$r.sample + ": " + ([string]$r.response).Substring(0, [Math]::Min(160, ([string]$r.response).Length))) } } catch {}
  }
  return $o
}
# The cells of this model and arm that have a line in the errors file: "test|sample" -> lines. Read
# when the passes have ended, to say how many of the runs this invocation added replace a failed one.
function Get-ErrorCells {
  $c = @{}
  if (-not (Test-Path -LiteralPath $errF)) { return $c }
  foreach ($ln in (Get-Content -LiteralPath $errF -Encoding UTF8)) {
    if (-not $ln.Trim()) { continue }
    try {
      $r = $ln | ConvertFrom-Json
      if ([string]$r.model -cne $Model) { continue }
      if ((Get-BenchRowArm $r) -ne $Sampling) { continue }
      $k = ([string]$r.test_id + "|" + [string][int]$r.sample)
      $c[$k] = 1 + [int]$c[$k]
    } catch {}
  }
  return $c
}

if ($DryRun) {
  $gpu = Get-BenchGpuState
  $bytes = if ($Devices -ne "auto") { [double]0 } elseif ($engine -eq "ollama") { Get-OllamaModelBytes $Model } else { Get-GgufBytes $Gguf }
  $sel = Select-BenchDevices $Devices $bytes $ctx $(if ($engine -eq "ollama") { $KvType } else { "q8_0" }) $gpu -Nominal -Model $Model -BenchDir $bench
  Write-Output ("DRYRUN bench_v2.ps1  model={0}  suite=v2_agentic  engine={1}  tests={2}  samples={3} ({4})  sampling={5}" -f $Model, $engine, @($doc.tests).Count, $Samples, $samplesFrom, $Sampling)
  Write-Output "DRYRUN nothing is started, stopped, requested or written in this mode"
  if ($rehearsal) { Write-Output ("DRYRUN " + $rehearsal) }
  Write-Output ("DRYRUN isolation: {0} - where the code the model writes would run; handed to the harness as {1}. The harness is asked whether it accepts this (one start with --samples 0: its arguments, and for docker the client, the daemon, the image and a probe container) when a run starts, before the stand is touched - not in a dry run, which starts no interpreter" -f $(if ($iso -eq "none") { "none (no isolation: on this machine, as the account that starts the script) - accepted by: " + $isoAccept } elseif ($isoImage) { $iso + ", image " + $isoImage } else { $iso }), $(if ($iso -eq "none") { "--isolation none --accept-no-isolation <that text>" } elseif ($isoImage) { "--isolation " + $iso + " --docker-image " + $isoImage } else { "--isolation " + $iso }))
  if ($card) { Write-Output ("DRYRUN " + (Format-BenchCardDryRun $card $engine $cardEndpoint)) }
  Write-Output ("DRYRUN rows -> {0}   transport failures -> {1}   log -> {2}   ALL DONE line: 'ALL DONE {3} {4}'" -f $resF, (Split-Path $errF -Leaf), (Split-Path $logF -Leaf), $runTag, $Model)
  Write-Output ("DRYRUN gpu now: {0}" -f $(if ($gpu.ok) { $gpu.vram + "  (nvidia-smi index, MiB used)" } else { "nvidia-smi unavailable - nominal $($script:BenchBigCardNominalFreeMiB) MiB free on GPU 1 assumed for this printout only; a real run that cannot read nvidia-smi uses both cards" }))
  Write-Output ("DRYRUN devices for context {0}: requested={1} -> CUDA_VISIBLE_DEVICES={2} [{3}] - {4}" -f $ctx, $Devices, $sel.devices, (Get-BenchGpuLabel $sel.devices), $sel.why)
  if ($engine -eq "ollama") { Write-Output ("DRYRUN server: ollama serve with OLLAMA_CONTEXT_LENGTH={0}, OLLAMA_KV_CACHE_TYPE={1}, OLLAMA_FLASH_ATTENTION=1; then the model is loaded once and /api/ps + nvidia-smi are read" -f $ctx, $KvType) }
  else { Write-Output ("DRYRUN server: {0} {1}" -f $(if ($srv) { $srv } else { "<llama-server path from bench\llamacpp_path.txt>" }), ($srvArgs -join " ")) }
  $pairs = [ordered]@{ engine = $engine; host = (Get-BenchHost); runner_set = $script:BenchRunnerSet; runner_lib = $script:ReproMetaVersion; devices = $sel.devices; devices_requested = $Devices; gpus = (Get-BenchGpuLabel $sel.devices); vram_idle = $gpu.vram; vram_after_load = "(measured after the model is loaded)"; server_ctx = $ctx }
  if ($sel.override) { $pairs["devices_override"] = $sel.override }
  # what this arm sends on this engine is known without a server: the same request builders the run uses
  Add-NotSentPairs $pairs $(if ($engine -eq "ollama") { Read-BenchSent (New-OllamaBody -Model $Model -Prompt "" -NumCtx 1 -NumPredict 1 -Sampling $Sampling) } else { Read-BenchSent (New-LcppBody -Prompt "" -MaxTokens 1 -Sampling $Sampling) })
  Write-Output ("DRYRUN meta.sampling of the rows: {0}" -f $(if ($Sampling -eq "unpinned") { "the label vendor_declared / engine_default if this harness reads those as its no-sampler arm, else the harness's own word 'vendor' with the label in meta.sampling_label (the harness is asked when a run starts, not in a dry run); the label and the sampler_* values are read from the server then" } else { "protocol" }))
  Write-Output ("DRYRUN harness: {0} {1}" -f $Python, ((Harness-Args $pairs | ForEach-Object { if ($_ -match '\s') { '"' + $_ + '"' } else { $_ } }) -join " "))
  Write-Output ("DRYRUN interpreter: '{0}' resolves to {1} (not started here; the harness needs Python 3.10+)" -f $Python, $(if ($pyCmd.Path) { $pyCmd.Path } else { "a " + [string]$pyCmd.CommandType + " named " + $pyCmd.Name }))
  return
}

if ($engine -eq "llama.cpp") {
  if ((-not $srv) -or (-not (Test-Path $srv))) { Log "LCPP_MISSING: llama-server path not found (run install_llamacpp.ps1)"; return }
  if (-not (Test-Path $Gguf)) { Log "GGUF_MISSING $Gguf"; return }
}
$T0 = Get-Date
# Asked before the stand is touched (see Test-HarnessReadsLabels). The comparison arm needs no answer:
# its rows say "protocol" in the harness's words and in the runners' alike.
$labelsRead = $false
if ($Sampling -eq "unpinned") { $labelsRead = Test-HarnessReadsLabels }
# The stamp of the runner set (repro_meta.ps1, THE STAMP): the harness writes meta.protocol_version by
# itself; the wrapper adds the key that says what that stamp is, and the version of the shared library.
# host: the name the machine gives itself (repro_meta.ps1, Get-BenchHost) - until file version 9 of the library it was one fixed word.
$pairs = [ordered]@{ engine = $engine; host = (Get-BenchHost); runner_set = $script:BenchRunnerSet; runner_lib = $script:ReproMetaVersion }
# Does the harness accept this run - its isolation above all? (Test-HarnessAccepts; nothing is run.)
# The question names a label of the arm as meta.sampling when the run will: with a harness that reads
# the labels the run hands over vendor_declared or engine_default, and the harness reads both alike.
$acc = Test-HarnessAccepts (Question-Pairs $pairs $(if ($labelsRead) { $script:BenchLabelEngine } else { "" }))
if (-not $acc.ok) {
  $hint = ""
  if ($acc.said -match 'unrecognized arguments:.*--(isolation|accept-no-isolation)') { $hint = " This harness does not know --isolation / --accept-no-isolation: it is older than this wrapper needs (the harness has them since version 1.4) - copy the current bench\v2\agentic to this machine." }
  elseif ($acc.said -match "argument --isolation: invalid choice") { $hint = " This harness does not offer the isolation mode '$iso'." }
  Log ("HARNESS_REFUSED the agentic harness does not accept this run (asked with --samples 0, exit code {0}): {1}{2} Nothing was started, no model was loaded" -f $acc.code, $(if ($acc.said) { $acc.said } else { "it said nothing" }), $hint)
  return
}
# ... and, for a model with a vendor card, the same run with the card's values sent and labelled - when
# the card has a value this endpoint can carry at all. A card that gives only fields Ollama's
# OpenAI-compatible endpoint is not known to apply (top_k alone, say) sends nothing, so its rows are
# never labelled vendor_card and the question is not asked: until 2026-12-11 it was, and an older
# harness then refused the run with a VENDOR_CARD_UNSUPPORTED that did not apply (external audit 2.5.d).
# Whether a card that CAN be sent will be used is decided only after the model is on the stand (the
# package's own declarations come first); asking for every such card before anything is touched keeps
# a run from loading a model it would then have to refuse.
if ($card -and ((Split-BenchVendorCard $card $engine $cardEndpoint).send.Count -gt 0)) {
  $accCard = Test-HarnessAccepts (Question-Pairs $pairs $script:BenchLabelCard $card) $card
  if (-not $accCard.ok) {
    Log ("VENDOR_CARD_UNSUPPORTED bench\vendor_cards.json has an entry for {0} ({1}), and the agentic harness does not accept a run that sends its values under the label {2} (asked with --samples 0, exit code {3}): {4} Running the model without the card would put it on the engine's defaults for an omission of whoever packed it, so nothing was started; the harness has to learn the label first (DEPLOY.md, section 7)" -f $Model, $card["url"], $script:BenchLabelCard, $accCard.code, $(if ($accCard.said) { $accCard.said } else { "it said nothing" }))
    return
  }
}
# GPU lock (audit #16): record this process as the owner of the lock it runs under, before the stand is touched.
Log (Register-BenchLockOwner $bench ("bench_v2.ps1 agentic " + $Model + $(if ($runTag -ne $tag) { " [" + $runTag + "]" } else { "" })))
Log ("run mode: runner_set={0} suite=v2_agentic engine={1} sampling={2} samples={3} ({4}) results={5}" -f $script:BenchRunnerSet, $engine, $Sampling, $Samples, $samplesFrom, $resN)
if ($rehearsal) { Log $rehearsal }
Log ("isolation: {0} - asked of the harness with --samples 0 before the stand was touched, and accepted{1}" -f $(if ($iso -eq "none") { "none, accepted by: " + $isoAccept } elseif ($isoImage) { $iso + ", image " + $isoImage } else { $iso }), $(if ($acc.iso) { "; the harness says - " + $acc.iso } else { "" }))
if ($Sampling -eq "unpinned") { Log ("harness: {0}" -f $(if ($labelsRead) { "reads the labels vendor_declared / engine_default as its no-sampler arm - meta.sampling of the rows is the label" } else { "does not read the labels vendor_declared / engine_default as its no-sampler arm - meta.sampling of the rows stays 'vendor' (the harness resumes by it), the label is meta.sampling_label" })) }

if ($engine -eq "ollama") {
  # --- place and start Ollama with the context the suite needs, load the model, measure where it sits ---
  $P = New-BenchOllamaPlacement -Model $Model -Requested $Devices -KvType $KvType -BenchDir $bench -OllamaExe $ollama -Log ${function:Log} -Env @{ OLLAMA_CONTEXT_LENGTH = "$ctx" }
  $sel0 = Enter-BenchOllamaPlacement $P $ctx
  if (-not $P.up) { Log "SERVE_FAILED: ollama serve did not answer within 60 s - aborting (no rows written)"; $null = Reset-BenchOllama $P; return }   # 2.5.t: not reported as PULL_FAILED any more
  Log ("serve up; AGENTIC model=$Model  OLLAMA_CONTEXT_LENGTH=$ctx")
  Log ("devices: requested={0} using={1} [{2}] - {3}; idle vram(MiB): {4}" -f $Devices, $P.cur, (Get-BenchGpuLabel $P.cur), $sel0.why, $P.vramIdle)
  function Has-Model($have, $m){ $b = $m -replace ':latest$',''; foreach ($h in $have) { if (($h -eq $m) -or (($h -replace ':latest$','') -eq $b)) { return $true } }; return $false }
  $have = @((Invoke-RestMethod "http://127.0.0.1:11434/api/tags").models.name)
  if (-not (Has-Model $have $Model)) {
    Flush ([ordered]@{ phase="pull"; model=$Model; updated=(Get-Date -Format HH:mm:ss) }); Log "pulling $Model"
    $body = (@{ name = $Model; stream = $false } | ConvertTo-Json)
    try { Invoke-RestMethod "http://127.0.0.1:11434/api/pull" -Method Post -Body $body -ContentType "application/json" -TimeoutSec $script:BenchPullTimeoutSec | Out-Null } catch { Log ("pull ERROR: " + $_.Exception.Message) }
    $have = @((Invoke-RestMethod "http://127.0.0.1:11434/api/tags").models.name)
  }
  if (-not (Has-Model $have $Model)) { Log "PULL_FAILED $Model - not in tags after pull; aborting (no rows written)"; Flush ([ordered]@{ phase="pull_failed"; model=$Model }); $null = Reset-BenchOllama $P; return }   # Reset: 2.5.s (OLLAMA_CONTEXT_LENGTH is removed)
  Sync-BenchOllamaModelSize $P
  Update-BenchOllamaPlacement $P $ctx
  # An empty prompt loads the model and generates nothing. Without num_ctx in the request the daemon
  # uses OLLAMA_CONTEXT_LENGTH - the same context the harness's requests will get, so nothing reloads.
  function Load-Model {
    $m = [ordered]@{}; $r = $null; $err = $null
    try { $r = Invoke-RestMethod "http://127.0.0.1:11434/api/generate" -Method Post -Body ((@{ model = $Model; stream = $false; keep_alive = "15m" }) | ConvertTo-Json) -ContentType "application/json" -TimeoutSec 1800 } catch { $err = Get-BenchCallError $_ }
    $fin = Complete-BenchOllamaCall -P $P -Meta $m -Reply ([pscustomobject]@{ done_reason = "load"; eval_count = 1 }) -CallErr $err -TimedOut $false -Raw ""
    return @{ err = $err; meta = $m; giveUp = $fin.giveUp; after = $fin.after }
  }
  Flush ([ordered]@{ phase="loading"; model=$Model; suite=$runTag; updated=(Get-Date -Format HH:mm:ss) })
  $ld = Load-Model
  if ($ld.giveUp) {
    # auto put the model on one card and it does not sit there in full: back to both cards before a single run
    $P.fallbackWhy = "load: " + $ld.giveUp; $P.forceBoth = $true
    Log ("AUTO-FALLBACK load: {0} with devices={1}; restarting on {2} (nothing had been generated)" -f $ld.giveUp, $P.cur, $script:BenchBothCards)
    Stop-BenchServers; Start-BenchOllamaServe $P $script:BenchBothCards
    $ld = Load-Model
  }
  if ($null -ne $ld.err) { Log ("LOAD_FAILED $Model - " + $ld.err + "; aborting (no rows written)"); $null = Reset-BenchOllama $P; return }
  if ($ld.after.placement) { Log ("WARNING: " + $ld.after.placement) }
  Log ("model loaded; vram(MiB): {0}; on GPU: {1}%" -f $ld.meta["vram_after_load"], $ld.meta["gpu_pct"])
  # -Endpoint openai: the harness talks to /v1/chat/completions, where an Ollama older than 0.40.14 put
  # temperature 1.0 / top_p 1.0 in place of an omitted field, whatever the package declares (repro_meta.ps1)
  $rm = Repro-Meta $Model $ctx $maxBudget $(if ($Sampling -eq "protocol") { 0.2 } else { $script:BenchNotSent }) -Sampling $Sampling -Endpoint "openai" -Devices $P.cur -DevicesRequested $Devices -VramIdle $P.vramIdle -CardEntry $card
  $samplerWhy = Get-BenchSamplerProblem $rm
  if ($samplerWhy) { Log ("SAMPLER_UNKNOWN $Model - " + $samplerWhy + "; aborting (no rows written)"); $null = Reset-BenchOllama $P; return }
  # The vendor card: used exactly when that record says engine_default. With that decision the label of
  # the run is final: the rows the model already has in the file must carry it (Get-RunLabelRefusal),
  # else the run stops here - before the harness is started, and without the line that says the card's
  # values are sent. Used, its values go into every request of the harness (Harness-Args), and the
  # record is built again for what is sent.
  $cd = $null
  if ($card) { $cd = Resolve-BenchVendorCard $card $rm "ollama" $cardEndpoint }
  $labelWhy = Get-RunLabelRefusal $cd $rm
  if ($labelWhy) { Log ($labelWhy + "; aborting (no rows written)"); Log (Format-BenchVramFreed (Reset-BenchOllama $P)); return }
  if ($cd) {
    Log $cd.log
    if ($cd.use) {
      $cardUse = $card; $cs = (Split-BenchVendorCard $card "ollama" $cardEndpoint).send
      $rm = Repro-Meta $Model $ctx $maxBudget $(if ($cs.Contains("temperature")) { $cs["temperature"] } else { $script:BenchNotSent }) -TopP $(if ($cs.Contains("top_p")) { $cs["top_p"] } else { $null }) -TopK $(if ($cs.Contains("top_k")) { $cs["top_k"] } else { $null }) -Sampling $Sampling -Endpoint "openai" -Devices $P.cur -DevicesRequested $Devices -VramIdle $P.vramIdle -Card $card -CardEntry $card
    }
  }
  foreach ($k in @("ollama", "digest", "gpus", "kv_cache", "flash_attn", "devices", "devices_requested", "vram_idle", "model_params")) { $pairs[$k] = $rm[$k] }
  Add-SamplerPairs $pairs $rm
  $pairs["vram_after_load"] = $ld.meta["vram_after_load"]; $pairs["gpu_pct"] = $ld.meta["gpu_pct"]; $pairs["server_ctx"] = $ctx
  if ($ld.meta.Contains("placement_warning")) { $pairs["placement_warning"] = $ld.meta["placement_warning"] }
  # server_ctx is what the server was ASKED for (OLLAMA_CONTEXT_LENGTH). That is the daemon's default
  # only: a package that declares its own PARAMETER num_ctx overrides it, and the OpenAI endpoint the
  # harness talks to has no field to set it back. Nothing here can change that, so it is said - in the
  # log and in every row - and the context the loaded model reports is recorded when this Ollama
  # reports one (/api/ps "context_length"; older versions do not, then there is no meta.ctx_loaded).
  # num_ctx from the parsed PARAMETER lines (Get-BenchOllamaDeclared), not from meta.model_params: that
  # text is cut at 400 characters, and a num_ctx line after the cut went unseen (external audit 2.5.i)
  $ctxNote = @()
  $declNow = Get-BenchOllamaDeclared $Model
  $mnc = $null; if ($declNow.ok -and $declNow.params.ContainsKey("num_ctx")) { $mnc = ConvertTo-BenchNumber $declNow.params["num_ctx"] }
  if ($null -ne $mnc) {
    $pairs["model_num_ctx"] = [string]$mnc
    if ([double]$mnc -ne [double]$ctx) { $ctxNote += ("the model package declares num_ctx {0}, which overrides OLLAMA_CONTEXT_LENGTH={1} on the endpoint the harness uses" -f $mnc, $ctx) }
  }
  $ctxLoaded = 0
  try {
    $psm = @((Invoke-RestMethod "http://127.0.0.1:11434/api/ps" -TimeoutSec 5).models | Where-Object { $null -ne $_ })
    $bare = $Model -replace ':latest$',''
    foreach ($m in $psm) { if ((($m.name -eq $Model) -or (($m.name -replace ':latest$','') -eq $bare) -or ($psm.Count -eq 1)) -and ($null -ne $m.context_length)) { $ctxLoaded = [int]$m.context_length; break } }
  } catch { $ctxLoaded = 0 }
  if ($ctxLoaded -gt 0) {
    $pairs["ctx_loaded"] = $ctxLoaded
    if ($ctxLoaded -ne $ctx) { $ctxNote += ("/api/ps reports the model loaded with context {0}, not {1}" -f $ctxLoaded, $ctx) }
  }
  if ($ctxNote.Count) {
    $pairs["ctx_warning"] = ($ctxNote -join "; ")
    Log ("WARNING: context - {0}. The agentic tasks are built for {1} tokens; with less, a long conversation is cut by the server and the model fails for a reason that is not its own. The rows of this run carry meta.ctx_warning; to run the suite as designed, package the model without PARAMETER num_ctx" -f $pairs["ctx_warning"], $ctx)
  }
} else {
  # --- llama.cpp: the server is the model; start it on the decided devices (both cards if it does not come up on one) ---
  $P = New-BenchLcppPlacement -Model $Model -Gguf $Gguf -Requested $Devices -Ctx $ctx -SrvExe $srv -SrvArgs $srvArgs -BenchDir $bench -Log ${function:Log} -What "suite=v2_agentic" -Polls 300
  $P.ggufDecl = $ggufDecl
  Flush ([ordered]@{ phase="loading"; model=$Model; suite=$runTag; updated=(Get-Date -Format HH:mm:ss) })
  $null = Enter-BenchLcppPlacement $P
  if (-not $P.up) { Log "SERVER_FAILED to start (see lcpp_err.log)"; return }
  $rel = try { Split-Path (Split-Path $srv -Parent) -Leaf } catch { "?" }
  $pairs["release"] = $rel; $pairs["gguf"] = (Split-Path $Gguf -Leaf); $pairs["gpus"] = (Get-BenchGpuLabel $P.cur); $pairs["kv_cache"] = "q8_0"; $pairs["flash_attn"] = "1"
  $pairs["devices"] = $P.cur; $pairs["devices_requested"] = $Devices; $pairs["vram_idle"] = $P.vramIdle; $pairs["vram_after_load"] = $P.vramLoaded
  $pairs["server_defaults"] = $P.srvDefaults; $pairs["gguf_sampling"] = $P.ggufDecl.text; $pairs["server_ctx"] = $ctx
  if ($P.placementNote) { $pairs["placement_warning"] = $P.placementNote }
  # what the harness sends on llama.cpp is what every llama.cpp runner sends for that arm (Harness-Args)
  $lm = New-BenchLcppMeta -P $P -Release $rel -NumPredict $maxBudget -Sent (Read-BenchSent (New-LcppBody -Prompt "" -MaxTokens 1 -Sampling $Sampling)) -Sampling $Sampling -CardEntry $card
  $samplerWhy = Get-BenchSamplerProblem $lm
  if ($samplerWhy) { Log ("SAMPLER_UNKNOWN $Model - " + $samplerWhy + "; aborting (no rows written)"); $null = Reset-BenchLcpp $P; return }
  $cd = $null
  if ($card) { $cd = Resolve-BenchVendorCard $card $lm "llama.cpp" $cardEndpoint }
  $labelWhy = Get-RunLabelRefusal $cd $lm
  if ($labelWhy) { Log ($labelWhy + "; aborting (no rows written)"); Log (Format-BenchVramFreed (Reset-BenchLcpp $P)); return }
  if ($cd) {
    Log $cd.log
    if ($cd.use) {
      $cardUse = $card
      $lm = New-BenchLcppMeta -P $P -Release $rel -NumPredict $maxBudget -Sent (Read-BenchSent (New-LcppBody -Prompt "" -MaxTokens 1 -Sampling $Sampling -Card $card)) -Sampling $Sampling -Card $card -CardEntry $card
    }
  }
  Add-SamplerPairs $pairs $lm
}
if ($P.override) { $pairs["devices_override"] = $P.override }
if ($P.fallbackWhy) { $pairs["auto_fallback"] = $P.fallbackWhy }

# --- the harness: every (task, sample) cell not yet in the results file -----------------------------------
$script:harnessBroke = $false; $script:isolationBroke = $false
for ($pass = 1; $pass -le 2; $pass++) {
  $errBefore = Count-Lines $errF
  Flush ([ordered]@{ phase="harness"; model=$Model; suite=$runTag; devices=$P.cur; pass=$pass; updated=(Get-Date -Format HH:mm:ss) })
  $hargs = Harness-Args $pairs
  Log ("harness pass {0} on devices={1}: {2} {3}" -f $pass, $P.cur, $Python, ($hargs -join " "))
  # as the interpreter has to be given them by Windows PowerShell 5.1: an argument that holds a blank and
  # ends with a backslash (a path in the acceptance text) would swallow the arguments after it
  $hargs = @($hargs | ForEach-Object { ConvertTo-BenchNativeArg ([string]$_) })
  $global:LASTEXITCODE = 0
  $hout = @(); $hthrew = $null
  try { $hout = @(& $Python @hargs 2>&1) } catch { $hthrew = [string]$_.Exception.Message }
  $hcode = $LASTEXITCODE
  foreach ($ln in @($hout | Select-Object -Last 12)) { Log ("  harness> " + [string]$ln) }
  # A command that could not be started at all (the interpreter vanished or is not executable, the
  # call itself raised) leaves no exit code behind - PowerShell keeps the 0 set above. That is not a
  # pass that ended well: it is said as what it is, and no second pass is tried with the same command.
  if ($null -ne $hthrew) {
    $script:harnessBroke = $true
    Log ("HARNESS_FAILED !! the harness could not be run with '{0}': {1} - no cell was attempted in this pass; fix the interpreter (-Python) and run the same command again" -f $Python, $hthrew)
    break
  }
  Log ("harness pass {0} ended, exit code {1}" -f $pass, $hcode)
  # What the harness's exit code says (v2\agentic\harness.py, the last line of main): 0 = every run of
  # the pass has a row; 2 = the pass FINISHED, and at least one run failed at transport level - each such
  # run is a line the harness added to the .errors.jsonl file. That is not a broken harness: the lines
  # are there to be read, and a runner death among them is what the fallback below acts on. (Until the
  # repair of 2026-12-06 every code but 0 was taken for a harness that broke off - written against a
  # stand-in that always ended with 0 - so a real pass with one failed run was logged as HARNESS_FAILED
  # and, short of a full set of rows, did not say ALL DONE.) Anything else means the program itself broke
  # off - an unhandled exception (1), an interpreter that is not Python - and so does a 2 that added no
  # error line: a command line the harness refuses ends with 2 as well. Cells may then be missing for a
  # reason that has nothing to do with the model.
  $ne = Read-NewErrors $errBefore
  # An isolation failure is said as what it is, whatever the exit code: it is neither a transport failure
  # nor a harness that broke off, and the engine had no part in it.
  if ($ne.iso -gt 0) {
    $script:isolationBroke = $true
    Log ("ISOLATION FAILED !! harness pass {0}: {1} run(s) ended as isolation_error - the place where the code the model writes is executed was not there ({2}). That is not a transport failure and not a runner death: the engine is left as it is, nothing is restarted and no second pass is made. The harness stops its batch at such a run; its line is in {3} and is not a result. Repair the isolation (-Isolation {4}) and run the same command again to fill the missing cells" -f $pass, $ne.iso, $ne.isoText, (Split-Path $errF -Leaf), $iso)
  }
  if (($hcode -eq 2) -and ($ne.count -gt 0)) { if ($ne.transport -gt 0) { Log ("harness pass {0}: {1} run(s) failed at transport level - that is what exit code 2 says; their lines are in {2}" -f $pass, $ne.transport, (Split-Path $errF -Leaf)) } }
  elseif ($hcode -ne 0) { $script:harnessBroke = $true; Log ("HARNESS_FAILED !! exit code {0} - the harness broke off (its last lines are above); the cells it did not reach are missing, run the same command again to fill them" -f $hcode) }
  if ($pass -ge 2) { break }
  # the isolation failed: a second pass would lose the model's work to the same failure, and whatever
  # else this pass shows - a transport line, a model that is no longer loaded - is not acted on
  if ($ne.iso -gt 0) { break }
  # Did the run lose its server on the one card auto picked? Then the old default (both cards) would
  # have run those cells: go back to it and let the harness fill them. What the first pass left behind
  # stays visible - its failed cells are lines in the .errors.jsonl file, with devices=1 in their meta.
  if (-not (($Devices -eq "auto") -and ($P.cur -eq $script:BenchBigCard))) { break }
  $why = ""
  if ($engine -eq "llama.cpp") { if (-not (Test-BenchLcppUp)) { $why = "the llama.cpp server no longer answers" } }
  elseif ($ne.transport -gt 0) {
    if ($ne.death) { $why = "the runner died (" + $ne.death + ")" }
    else { $ps = Get-OllamaLoadState $Model; if ($ps.answered -and (-not $ps.listed)) { $why = "the model is no longer loaded after $($ne.transport) failed run(s)" } }
  }
  if (-not $why) { break }
  $P.fallbackWhy = "agentic pass 1: " + $why
  Log ("AUTO-FALLBACK agentic: {0} with devices={1}; restarting on {2} and running the missing cells there ({3} failed run(s) of this pass are kept in {4})" -f $why, $P.cur, $script:BenchBothCards, $ne.transport, (Split-Path $errF -Leaf))
  if ($engine -eq "ollama") {
    $P.forceBoth = $true
    try { Copy-Item (Join-Path $bench "serve_err.log") (Join-Path $bench "serve_err_onecard.log") -Force -ErrorAction SilentlyContinue } catch {}
    Stop-BenchServers; Start-BenchOllamaServe $P $script:BenchBothCards
    $ld = Load-Model
    if ($null -ne $ld.err) { Log ("LOAD_FAILED on both cards - " + $ld.err); break }
    $pairs["vram_after_load"] = $ld.meta["vram_after_load"]; $pairs["gpu_pct"] = $ld.meta["gpu_pct"]
  } else {
    $P.fellBack = $true
    Save-BenchLcppOneCardLog $P
    Stop-BenchServers; Start-BenchLcppServer $P $script:BenchBothCards
    if (-not $P.up) { Log "SERVER_FAILED to restart on both cards (see lcpp_err.log)"; break }
    Read-BenchLcppLoaded $P
    $pairs["vram_after_load"] = $P.vramLoaded
  }
  $pairs["devices"] = $P.cur; $pairs["gpus"] = (Get-BenchGpuLabel $P.cur); $pairs["auto_fallback"] = $P.fallbackWhy
}

Flush ([ordered]@{ phase="done"; model=$Model; suite=$runTag; elapsed_min=[math]::Round(((Get-Date)-$T0).TotalMinutes,1); updated=(Get-Date -Format HH:mm:ss) })
$vfin = if ($engine -eq "ollama") { Reset-BenchOllama $P } else { Reset-BenchLcpp $P }   # release GPU memory before signalling ALL DONE
Log (Format-BenchVramFreed $vfin)

# A run is only real if it left rows behind: count the runs (test, sample 1..k) of this set that hold
# an answer for this model on this arm, as the resume counts them (Measure-BenchDoneCells). Until
# 2026-12-11 every ok_http row was counted, so two rows of one run could stand for a missing one
# (external audit 2.5.b).
$expected = @($doc.tests).Count * $Samples
$ok = Measure-BenchDoneCells -ResFile $resF -Model $Model -TestIds @($doc.tests | ForEach-Object { [string]$_.id }) -Sampling $Sampling -Sampled $true -Samples $Samples
# How many of the runs this invocation added replace a run that had failed (header, "redraws"): the
# cells that have a row now and had none when the run started, and of those the ones with a line in the
# errors file. The harness writes its rows itself, so the fact is in the log and in that file.
$doneAfter = (Get-BenchResume -ResFile $resF -Sampling $Sampling -Sampled $true -Model $Model).done
$errCells = Get-ErrorCells
$newCells = @($doneAfter.Keys | Where-Object { -not $resume.done.ContainsKey($_) } | ForEach-Object { ([string]$_).Substring(([string]$Model).Length + 1) } | Sort-Object)
$redrawn = @($newCells | Where-Object { $errCells.ContainsKey($_) } | ForEach-Object { ($_ -replace '\|(\d+)$', ' sample $1') })
Log (Format-BenchRedraw $newCells.Count $redrawn ("The failed runs are lines in {0}; the harness writes its rows itself, so an agentic row carries no meta.redrawn_after_error" -f (Split-Path $errF -Leaf)))
$errTotal = Count-Lines $errF
if ($errTotal -gt 0) { Log ("NOTE: {0} holds {1} line(s) - runs with no usable outcome. Read them before re-running: a failure after the model had answered (meta.error_after_turns > 0) may be the model's own doing and then belongs in the results as a failed sample (v2\agentic\README.md, 'Transport failures')" -f (Split-Path $errF -Leaf), $errTotal) }
if ($ok -eq 0) { Log ("NO USABLE ROWS !! {0} {1} - run produced nothing; NOT signalling ALL DONE" -f $runTag, $Model); return }
if ($ok -lt $expected) { Log ("PARTIAL ROWS !! {0} {1} - {2}/{3} runs have a row" -f $runTag, $Model, $ok, $expected) }
# The isolation failed and cells are missing: the harness stopped its batch there. Not a finished run.
if ($script:isolationBroke -and ($ok -lt $expected)) { Log ("NOT signalling ALL DONE: the isolation failed with {0}/{1} runs done - repair it and run the same command again" -f $ok, $expected); return }
# A harness that broke off is a stand failure, not a finished run: no ALL DONE while a run of the set
# has no row. (Until 2026-12-11 this comment said "whatever rows exist"; the code has always let a
# break-off after the last missing run through, as it should: every run then has its row - 2.5.b.)
if ($script:harnessBroke -and ($ok -lt $expected)) { Log ("NOT signalling ALL DONE: the harness broke off with {0}/{1} runs done" -f $ok, $expected); return }
Log ("ALL DONE {0} {1}" -f $runTag, $Model)
