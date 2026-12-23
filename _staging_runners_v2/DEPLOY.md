# Runner set v2 - where it is in force, and how it gets onto the GPU machine

## 0. Status - read this first

Status on 2026-12-09: the first runs of Benchmark v2.0 have begun, see `README.md` at the top of
the repository. The sentences below that say no model has been run describe the state before them.

**What the set is.** The 21 files that `SHA256SUMS.txt` lists (section 1): the runner scripts,
their library `repro_meta.ps1`, two data files and the two selftests. This folder is the
source. `bench\` on the grading workstation holds a copy of it, and `~\bench` on the GPU machine
holds the copy that was last made there. Nothing in this folder copies a file to
that machine: a copy is made by hand, by the steps of sections 2 to 4, with the machine owner's
permission.

**Where the present state is written - not in this file.** Which files the GPU machine holds, since
when, and how the checks ended there changes with every copy and with every change of this
folder. This document therefore does not say it in words of its own:

| question | where the answer is |
|---|---|
| Is `bench\` on the workstation this set? | `python -B selftest_runner_deploy.py` in `bench\` must end with `RUNNER DEPLOY OK` |
| What was copied to the GPU machine and when, what did the copy replace, which checks were made there and how did each end, what did the machine look like at that hour? | the receipt `DEPLOYED_gpu_host.json` in this folder: `deployed`, `list_copied` (the list of that day is kept next to it as `SHA256SUMS_deployed_gpu_host_<day>.txt`), `replaced_by_this_copy`, `backup_of_replaced_files`, `check_a_hashes`, `check_b_dry_runs`, `check_c_selftests`, `also_copied`, `state_of_host`, `model_runs_with_this_set`. The receipts of the earlier copies are kept inside it, under `previous_receipt` |
| Is the set on the GPU machine the set of this folder - and if not, which files differ? | the line `RECEIPT gpu-host:` that the same `selftest_runner_deploy.py` prints. It holds the list the receipt was written for against `SHA256SUMS.txt` as it is now; when the two differ it says `STALE` and names the changed, the new and the removed files. Those are the files the next copy has to bring |
| Is the v2.0 test content on the GPU machine the content of the workstation? | the NOTE that `python -B selftest_aggregate_v2.py` prints in `bench\v2\`: it holds the six files the receipt lists under `also_copied` - the five `tests.json` and `agentic\harness.py`, each with the first digits of its hash - against the files of the workstation and names every one that is another file now |

**What else goes to the GPU machine with the set.** Seven files that are no part of this folder and are
not in `SHA256SUMS.txt` (section 1): the v2.0 test content - `bench\v2\<suite>\tests.json` of
the five suites and `bench\v2\agentic\harness.py` - and `bench\tests_wtf.json`. They change
whenever a season is rotated, an instance set is generated again or the harness is changed.
Compare all seven by hash on the day of a copy, and copy the test content and the runner set
together: a v2.0 row carries the fingerprint of the tests file it was generated from, and rows
of two instance sets are refused in one results file (`MIXED_SETS`, section 7).

**What has never been done.** No model has been run with any state of this set, on the GPU machine or
anywhere. Everything this file says about what a runner does on a real model server was tested
with mocked servers and `-DryRun` only, and section 8 (what to watch on the first real run)
applies in full. Every row of the published corpus was written by the runners that were on
the GPU machine before 2026-12-06; the 624 rows of the 2026-12-05 study were written by that study's
own driver script.

**Two facts about the machines that no copy changes.**

- On the GPU machine `python` is not a command (found on 2026-12-06: the name resolves to the Microsoft
  Store stub). Python 3.12 and 3.14 are under `%LOCALAPPDATA%\Programs\Python\`: the agentic
  suite is started with `-Python` naming one of them, and the hash check of section 4a is run
  with that interpreter.
- On the workstation the scripts in `bench\` start no benchmark run. They build their paths
  from `%USERPROFILE%\bench`, and that folder does not exist there (looked at again on
  2026-12-08): the twelve scripts that load `repro_meta.ps1` stop at their first check, before
  they stop or start any process. "Deployed on the workstation" means that the files are in
  place, identical to this folder, and that their selftests are run from there - not that rows
  were generated with them.

**What a change of this folder replaced on the workstation** is kept under `bench\`, each
state in a folder of its own:

- `_backup_runners_pre_v2_20261206`: the scripts before this set;
- `_backup_runners_pre_round3_20261207`: the set of 2026-12-06;
- four folders `_backup_runners_round3_*_20261207`: states between the passes of 2026-12-07,
  never copied anywhere else;
- `_backup_runners_pre_round4_20261208`: the three files the pass of section 17 changed, as
  they were before it, with the `LOCKING.md` of that hour;
- `_backup_runners_round4_impl_20261208`: `bench_speed.ps1` and `selftest_runners.ps1` as they
  stood between that pass and its repair, never copied anywhere else;
- `_backup_runners_pre_final_check_20261209`: `selftest_runners.ps1` as it was before the
  change of section 18;
- `_backup_runners_pre_night_round1_20261209`: `vendor_cards.json` as it was before the change
  of section 19;
- `_backup_runners_pre_night_round2_20261209`: `vendor_cards.json` as it was before the change
  of section 20 - the file of the fourth copy to the GPU machine.

What a copy replaced on the GPU machine is kept there; the receipt names the folder.

**The selftests of the set as it is.** Run on the workstation on 2026-12-12, in a clone of the
repository with all fixes of the external audit of 2026-12-11 merged and the change of section
21, item 12, the set as it stands in this folder and the files of the set that are not
published copied in: `python -B selftest_runner_deploy.py` ended `RUNNER DEPLOY OK` (with the
`RECEIPT gpu-host:` line `STALE`); `selftest_runners.ps1` ended `RUNNERS SELFTEST OK (2534
checks)`; `selftest_aux_runners.ps1` ended `SELFTEST OK` with 1089 checks passed and none
failed, both from this folder and from the copy in the benchmark directory. The clone holds no
`v2\agentic\tests.json`, so the scenario of the first selftest that starts the real agentic
harness printed `note: not run` there. It last met a harness in the run before that change, in
the working copy of the integration: the `v2\agentic\harness.py` of that copy (1.8.1); neither
that harness nor `selftest_runners.ps1` changed since. Whoever changes a file of the set
replaces this paragraph after the new runs (section 9).

**The GPU machine holds an older set.** 17 of the 21 files listed in `SHA256SUMS.txt` changed
after the copy of 2026-12-09 (section 21; the list was regenerated on 2026-12-12). Benchmark
v2.0 runs on the GPU machine with the files of that copy; this set is copied there after that
run, and until then the `RECEIPT gpu-host:` line says `STALE`.

## 1. Files to copy to `~\bench` on the GPU machine

All of them go into the one folder `%USERPROFILE%\bench`; `tools\make_reason.py` goes into
`~\bench\tools\`. Which of them a copy has to bring - the files that are other files on the GPU machine,
or are not there yet - is named by the `RECEIPT gpu-host:` line (section 0).

| # | file | what it is |
|---|---|---|
| 1 | `repro_meta.ps1` | the library every runner loads, file version 10 (since 2026-12-11, section 21): row meta, the placement logic, the row writer, sampling arms and labels, the record of the sampler values in force, where the rows of a run go, the one-layout-per-file and one-spelling-per-model checks, the stamp of the runner set (section 6), the vendor cards and one sampler setting per model in a results file (`MIXED_LABELS`, section 7), annulled tests, the failed-call rows of a cell, the machine's own name as `meta.host` (sections 15 and 16) |
| 2 | `bench_lock.ps1` | the benchmark lock: owner record, `adopt`, quiet period 45 min, age limit 168 h, ignored logs (see `..\LOCKING.md`) |
| 3 | `device_overrides.json` | per-model device override (holds two Qwen4 names -> both cards) |
| 4 | `bench_new_model.ps1` | coding base runner; also the loop Benchmark v2.0 runs through |
| 5 | `bench_new_text.ps1` | text base runner |
| 6 | `bench_new_reason.ps1` | reasoning base runner |
| 7 | `bench_lcpp_suite.ps1` | llama.cpp base runner (all three suites; v2.0 with `-Raw`) |
| 8 | `bench_wtf.ps1` | WTF runner, Ollama; does not send a task `tests_wtf.json` marks as annulled (section 6) |
| 9 | `bench_lcpp_wtf.ps1` | WTF runner, llama.cpp; the same |
| 10 | `runbench_retrunc.ps1` | reasoning retry sweep, Ollama |
| 11 | `retrunc_coding.ps1` | coding retry, Ollama |
| 12 | `retrunc_lcpp.ps1` | reasoning retry, llama.cpp |
| 13 | `retrunc_lcpp_coding.ps1` | coding retry, llama.cpp |
| 14 | `driver_drain.ps1` | per-model driver (adopts the lock; retries its own model only) |
| 15 | `bench_v2.ps1` | Benchmark v2.0: one command per suite; `-Isolation` for the agentic suite; `-Public` for a rehearsal on the public instance set (section 7) |
| 16 | `selftest_runners.ps1` | regression tests, no GPU needed |
| 17 | `selftest_aux_runners.ps1` | regression tests, no GPU needed |
| 18 | `retrunc_minicpm.ps1` | a one-off record of 2026-09-10; nothing calls it |
| 19 | `tools\make_reason.py` | a maintenance tool (section 9). Nothing on the GPU machine runs it, but it is one of the files `SHA256SUMS.txt` lists |
| 20 | `bench_speed.ps1` | the speed measurement under fixed conditions; the definition is `speed-2` (section 7b) |
| 21 | `vendor_cards.json` | sampler values a model's author published, for models whose package declares none (section 7). It holds one example entry that matches no model, and entries for real models: the file itself is the list |
| - | `SHA256SUMS.txt`, and `..\selftest_runner_deploy.py` | not of the 21: for the hash check of section 4a, which needs Python on the GPU machine |

Rows 1 to 21 are the 21 files `SHA256SUMS.txt` lists. Rows 18 and 19 are not needed to run
anything; they are in the list so that "the folder is the staged set" can be checked with one
command. If a file is left out, the hash check of section 4a names it as `MISSING` and exits 1
- copy all 21 if that check is to end with `RUNNER DEPLOY OK`; copying a file that is there
already changes nothing.

**For Benchmark v2.0: what goes to the GPU machine, and what never does.** The test content is
NOT part of this folder (it belongs to the v2 suites). From `bench\v2\` on the workstation to
`~\bench\v2\` on the GPU machine, keeping the folder names, go exactly six files:

- `v2\coding\tests.json`, `v2\reasoning\tests.json`, `v2\text\tests.json`, `v2\longctx_code\tests.json`
- `v2\agentic\tests.json` and `v2\agentic\harness.py` (the harness needs Python 3.10+ on the GPU machine;
  it is standard library only). The wrapper of this set needs the harness that knows
  `--isolation` (version 1.4 and later); with an older one it refuses to start the suite

Never copied there (the coordinator's rule of 2026-12-07; no script enforces it):

| what | what it is |
|---|---|
| `v2\seed_live.txt` | the seed the live instance sets are generated from. Nothing on the GPU machine reads it |
| `v2\<suite>\ref\`, and for the coding suite `wrong\` and `accept\` (their public counterparts `ref_public\`, `wrong_public\`, `accept_public\` as well) | reference answers, and the answers the checkers are tested with |
| `v2\<suite>\tests_public.json` | the public instance set of a suite. `bench_v2.ps1` reads it only with `-Public` (section 7, "Instance sets"); where the file is not there - on the GPU machine, by this rule - that run ends with `TESTS_MISSING`, which says so, and the live `tests.json` is not run in its place. A rehearsal therefore runs on a machine that holds `bench\v2` in full |
| the checkers, the generators and their libraries, the suites' selftests, `v2\aggregate.py`, `v2\pilot_check.py`, and anything else that holds or computes expected answers | grading, generation and aggregation are done on the workstation |

**What that rule does not achieve - `tests.json` itself holds the expected answers of the live
set.** A generation loop of this set reads, of a test, `id`, `prompt`, `budget_tokens` and
`num_ctx` (and of the header `suite`, `benchmark`, `set`, `seed`, `samples_per_cell`), and
posts the prompt and nothing else of it: the selftest puts hidden answers next to the prompts of
its fixtures and checks that none reaches a request. But the file as the suites write it also
carries what the checkers grade by (the 2026-12-07 files name `expected`, `cases`, `asserts`,
`ref` and more among their keys), and the agentic harness must have its hidden battery
(`hidden`) on the machine, because it runs it there. So the answers of the live set GO to
the GPU machine, inside those five files; what stays away is the seed, the answer folders and the public
set. A copy of a single-turn suite that holds prompts and budgets only would need a tool nobody
has written, and a hash check that compares something other than the whole file.

**For the published-table WTF runners** one more file matters, and it is not part of this folder
either: `bench\tests_wtf.json`. The WTF runners read the copy that lies in `~\bench` on the
machine they run on, and they leave out a task that copy marks as annulled (section 6). The
workstation's file marks task E (`wtf_e_evenrows`, annulled 2026-12-06). Copy it with the set;
the check is the log of the next WTF run, which must hold the line `ANNULLED wtf_e_evenrows -
not sent: ...` and progress lines that count four tasks (`[1/4]` ...). A WTF run that finds no
such file in `~\bench`, or one it cannot read as JSON, ends with `TESTS_MISSING tests_wtf.json
...` and starts nothing (section 6).

## 2. Before copying

1. No run in progress: `powershell -NoProfile -ExecutionPolicy Bypass -File $HOME\bench\bench_lock.ps1 -Action status`
   must say `UNLOCKED`, and no `ollama` runner / `llama-server` should be generating. Do not
   deploy under a held lock: a runner started by the old driver would pick up half of the set.
2. Back up what is there, into one dated folder on the GPU machine, for example
   `~\bench\_backup_pre_runners_<date>\`: the files that get replaced - those the `RECEIPT
   gpu-host:` line names (section 0), and whichever of the seven files of test content named
   there have another hash on the workstation. This folder is the whole of the roll-back.

## 3. Order

1. **`repro_meta.ps1` first**, and `vendor_cards.json` with it, whenever the library is among
   the files that changed. Runners of an earlier day keep working next to a newer library: the
   calls they make are all kept (measured with the mock on 2026-12-07, for the runners of
   2026-12-06 next to the library of file version 9). The reverse is the one combination that
   does not work, and it is refused: a runner of this set next to an older `repro_meta.ps1`
   (file version 1 to 8) logs `REPRO_META_STALE` and touches nothing. Whether the library is
   among the files that changed since the last copy is in the `RECEIPT gpu-host:` line (section
   0); where it is not, the changed files can go in any order.
2. Files that are there already with the same hash: copying them again changes nothing.
3. The thirteen runner files, rows 4-15 and 20, in any order.
4. The six files of `bench\v2\...` (section 1), if v2.0 is to be run - together with step 3
   (section 0, "What else goes to the GPU machine with the set"); and `tests_wtf.json` (section 1), if WTF tasks
   are to be run.
5. The two selftests, and rows 18 and 19.

Copy with the tool of your choice, but check the copy in a separate call, and never copy `results_*.jsonl` in either direction while a
runner is writing.

## 4. The checks after copying (no GPU needed, nothing is started or stopped)

**a. The files are the staged ones.** With `SHA256SUMS.txt` and `selftest_runner_deploy.py`
copied next to the runners:

```
python -B $HOME\bench\selftest_runner_deploy.py --bench $HOME\bench --sums $HOME\bench\SHA256SUMS.txt
```

must end with `RUNNER DEPLOY OK`; otherwise it ends with `RUNNER DEPLOY FAILED`, exit code 1,
and names every file of the list that is missing or differs. The list holds all 21 files of
section 1, `tools/make_reason.py` among them. (Run in the benchmark directory of the
workstation, without `--sums`, the same script also prints a `RECEIPT <host>` line for each
`DEPLOYED_<host>.json` in this folder: whether that receipt was written for the list as it is
now, or for an earlier one - section 0.)

**b. The one-line check.**

```
powershell -NoProfile -ExecutionPolicy Bypass -File $HOME\bench\bench_new_model.ps1 -Model qwen4:latest -DryRun
```

It must print lines beginning with `DRYRUN`, among them

```
DRYRUN devices for num_ctx 24576: requested=auto -> CUDA_VISIBLE_DEVICES=0,1 [RTX5080-16G+RTX5090-32G] - per-model override in device_overrides.json: measured 2026-12-05: ...
```

and must NOT print `DRYRUN REPRO_META_STALE` (old library still in place), `DRYRUN BAD_...`,
`DRYRUN MIXED_SAMPLES`, `DRYRUN MODEL_SPELLING`, `DRYRUN MIXED_LABELS` or a PowerShell error. That one line shows that
the new runner, the new library and the override file are in place together. A dry run writes
nothing and opens no log or status file; it reads the results file, to say whether a run would
be refused (a line is parsed only when it holds the model's name or may be a row with a sample
index; on the workstation copy of the 157 MB `results_new.jsonl` that pass cost about 1.5 s of
CPU on 2026-12-06).

For v2.0, the same kind of check per suite:

```
powershell -NoProfile -ExecutionPolicy Bypass -File $HOME\bench\bench_v2.ps1 -Suite coding -Model qwen4:latest -DryRun
```

The dry run of a suite begins with one line of the wrapper that says where the numbers of the
run come from: how many samples per cell (and whether that is `-Samples`, the suite file's
`samples_per_cell`, or the script's default), that budgets and contexts are per test from the
suite's `tests.json`, and the time limit computed from the largest budget.
For `-Suite agentic` the command needs `-Isolation` (section 7), in a dry run as well:

```
powershell -NoProfile -ExecutionPolicy Bypass -File $HOME\bench\bench_v2.ps1 -Suite agentic -Model qwen4:latest -Isolation docker -DryRun
```

It prints `DRYRUN isolation: docker ...` - the isolation that would be asked for - and the
harness command line with `--isolation docker`. Without `-Isolation` the only line is `DRYRUN
ISOLATION_REQUIRED ...`.

(`TESTS_MISSING` means `bench\v2\coding\tests.json` was not copied; for `-Suite agentic`,
`HARNESS_MISSING` means `bench\v2\agentic\harness.py` was not and `PYTHON_MISSING` that the
name given with `-Python`, by default `python`, is no command on the box; the dry run prints
what that name resolves to. `BAD_VENDOR_CARDS` means `bench\vendor_cards.json` is there and
cannot be used. `TESTS_BAD_SAMPLES` means the suite's `tests.json` names a `samples_per_cell`
that is not a whole number from 1 to 50. `TESTS_WRONG_SET` means the tests file is not the
instance set the command line asks for. `TESTS_NO_SEED` means the header of the tests file
names no seed entry (section 7, "Instance sets"): copy the suite's `tests.json` again from the
workstation. `MIXED_ARMS`, `MIXED_SAMPLES`, `MODEL_SPELLING`,
`MIXED_LABELS` and `MIXED_SETS` mean the results
file the run would write to holds rows this run must not be put next to, see sections 6 and 7.
With `-Gguf` the dry run also prints what the GGUF declares about sampling. This dry run reads
that one results file, if it exists, the GGUF header, `vendor_cards.json`, and nothing else;
for `-Suite agentic` it does not start the interpreter either, so the two questions of section 7
- whether the harness reads the labels, and whether it accepts the run and its isolation - are
put only when a run starts.)

For the speed measurement:

```
powershell -NoProfile -ExecutionPolicy Bypass -File $HOME\bench\bench_speed.ps1 -Model qwen4:latest -DryRun
```

prints the device decision at the measurement's context and the three requests (section 7b).

**c. The fuller check**, a few minutes of CPU and still no GPU: run the two selftests on
the GPU machine. They build a sandbox of their own under the temp folder, shadow every command that
could reach a server or a process, and delete nothing they did not create.

```
powershell -NoProfile -ExecutionPolicy Bypass -File $HOME\bench\selftest_runners.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File $HOME\bench\selftest_aux_runners.ps1
```

Expected last lines: `RUNNERS SELFTEST OK (<n> checks) - ...` and `SELFTEST OK`.
One scenario of `selftest_runners.ps1` starts the real Python interpreter with the real agentic
harness, when `v2\agentic\harness.py` lies next to the runners (as it does in `~\bench` once
`bench\v2` is copied) and Python 3.10+ answers to the name `python`: the wrapper's questions
(starts with `--samples 0`, which run nothing: the question as the wrapper puts it; the same
with an acceptance text that ends in a backslash; without `--isolation`; with the values of a
vendor card; and, when the harness reads the labels, with a label as `meta.sampling`), the
question whether it reads the labels, and three runs of one task each against a
local port nobody listens on, to read what the harness itself writes into a row. Those runs are
started with `--isolation none` and the acceptance text the harness asks for: the port is
closed, no model answers, so no model-written code exists to be executed, and no container is
needed. It reaches no server and no model. Where the harness or Python is missing it prints
`note: not run` and checks nothing. One library scenario starts Python alone, with a one-line
program that prints its arguments (how a program receives an argument that holds a blank and
ends with a backslash); where no Python answers it prints a note and leaves that one check
out. Two more notes of that kind are printed where `scoring.py`
or the real suites' `tests.json` do not lie next to the runners or one folder up (on the GPU machine:
`scoring.py` does not): the comparison they would have made is then left out and said so.
Neither selftest leaves anything in the folder it is started from. (Until the repair of
2026-12-06 `selftest_aux_runners.ps1` left a folder `Microsoft\Windows\PowerShell\` holding one
file, `ModuleAnalysisCache`, there: a child PowerShell whose profile is redirected into the
sandbox wrote its module cache into its working directory. A folder of that name next to an
earlier run is that and nothing else.)

## 5. Roll back

Copy the files of the backup folder (section 2) back into `~\bench`, all of them together,
and delete the files that were new with the copy being rolled back - for the copy of
2026-12-06 `bench_v2.ps1` and `device_overrides.json`, for the copy of 2026-12-07
`bench_speed.ps1` and `vendor_cards.json` (the older scripts do not look at them; leaving them
does no harm either); the copy of 2026-12-09 brought no new file. Then the one-line check of
the old state, for a roll-back to the scripts
of before 2026-12-06:
`bench_lock.ps1 -Action status` answers and the usage line of `bench_lock.ps1` no longer lists
`adopt`. (On the workstation the same, from `bench\_backup_runners_pre_round4_20261208\` for
the three files of the set of 2026-12-07, from `bench\_backup_runners_pre_round3_20261207\` for
the set of 2026-12-06 or from `bench\_backup_runners_pre_v2_20261206\` for the scripts before
it; after that `selftest_runner_deploy.py` reports the files as different or missing again,
which is then the truth.)

Rows written by the new runners stay valid after a roll-back: they have the same top-level
keys as before and more keys in `meta`. Some of those keys ARE read on the workstation, and
reading them is what the new rows are for: `scoring.py` takes the token budget from
`meta.num_predict` (as it always did) and the reason a generation stopped from
`meta.done_reason`, and `master_table.py` reads `meta.devices`, `meta.temp`, the row's
`sampling` and - to tell the rows of the 2026-12-05 study - `meta.protocol_version`. A row
with these keys is graded and tabled by the current workstation code
whichever runner version wrote it; a row written after a roll-back simply lacks `done_reason`
and `devices` again, like every row of the corpus today, and is then judged by the token count
alone. `results_v2_*.jsonl`, `results_speed.jsonl`, `discarded_attempts.jsonl` and the
`run_v2_*.log` / `run_speed.log` files are new files that the old scripts never open.

## 6. What is different once it is deployed (things an operator will notice)

- **Devices.** Every runner now decides the devices the same way (`-Devices auto` is the
  default everywhere, the WTF and retry runners included, which pinned both cards until now):
  the 32 GB card alone when the model plus the KV margin of the context fits what is free on
  it, both cards otherwise; `device_overrides.json` for models that were measured not to fit;
  an explicit `-Devices 0,1` or `-Devices 1` is taken literally. If a runner dies on the one
  card (or layers stay on the CPU), the run goes back to both cards and repeats that one cell;
  the attempt thrown away is appended, text and all, to `bench\discarded_attempts.jsonl`
  (fetch it with the results). Typed at a PowerShell prompt, quote the list: `-Devices "0,1"`.
- **The stamp of a row is the name of the runner set - not the version of the scoring rules**
  (third external review, finding 3). Three different things carry a "v2" in their name:
  *Benchmark v2.0* is the new TASK SETS (`bench\v2`); the *runner set* v2 is the scripts of this
  folder; the *scoring rules* are what the graders and the aggregation do with a stored answer,
  and their version is `PROTOCOL_VERSION` in `bench\scoring.py` on the workstation (it has had
  three values since 2026-12-05 - its `PROTOCOL_HISTORY` - while the runner set stayed `v2`). A
  row is generated before it is scored, so no script of this folder knows, writes or logs the
  version of the scoring rules.
  What a row carries:

  | key | value |
  |---|---|
  | `meta.runner_set` | `v2` - the name of the runner set that generated the row |
  | `meta.runner_lib` | `10` since 2026-12-11 (`9` before; section 21) - the file version of `repro_meta.ps1`, to tell revisions of the set apart (file version 6, the library of the set of 2026-12-06, wrote neither of these two keys; 7 and 8 were the library for some hours each on 2026-12-07 and generated no row) |
  | `meta.protocol_version` | the same word as `meta.runner_set`, under the key the stamp has had since 2026-12-05. Kept because `master_table.py` tells the rows of the 2026-12-05 study by it (`v2-study`) and the agentic harness writes it; it never held, and does not hold, the version of the scoring rules |
  | `meta.suite`, `meta.benchmark`, `meta.tests_set`, `meta.tests_seed`, `meta.tests_file` | rows of another instance set only (Benchmark v2.0): which suite, which generation of task sets (`v2.0`), which instance set (`live` / `public`) and seed, as the suite's `tests.json` says it. These are the keys of a row of the four single-turn suites; an agentic row is written by the harness and says its set in other keys (section 7, "Instance sets") |

  The run-mode line of every log says `run mode: runner_set=v2 ...` (it said `protocol=v2`).
  The retry runners no longer say "informational under protocol v2": they say that
  `scoring.py` scores a cell on its base attempt, without a version.
- **Rows.** Top-level keys are unchanged. `meta` gains: `devices`, `devices_requested`,
  `vram_idle`, `vram_after_load`, `gpu_pct`, `engine`, `done_reason` (on every row; empty when
  the engine gave none or the call failed), `prompt_tokens`, and when they apply
  `devices_override`, `auto_fallback`, `discarded_attempt`, `placement_warning`,
  `runner_state`, `reply_cut` (+ `repeat_unit`, `repeat_count`), `answer_field` (`thinking`
  on Ollama; `reasoning_content` or `reasoning_content+content` on llama.cpp: the stored text
  is, or starts with, the engine's reasoning field), `redrawn_after_error` (rows of
  `bench_new_model.ps1` and `bench_lcpp_suite.ps1` that replace a failed call: section 7, "A
  failed call and a top-up").
  **`meta.host` is the name the machine gives itself**, in lower case (`COMPUTERNAME`; asked of
  the system when that is empty). Until file version 9 of the library every row said one fixed word,
  a literal in the script, wherever it had been generated; the rows of the corpus all carry that
  word. What name the GPU machine gives itself has not been looked at (section 8, item 16); no program on
  the workstation reads `meta.host` (searched 2026-12-07: the Python files of `bench\` and
  `bench\v2`).
  **Comparing tok/s.** `meta.devices` is the list of cards the server was GIVEN, not where the
  model sat: with `0,1` (explicit, by override, or after a fallback) a model that fits one card
  may still have been put on one. Where it sat is `meta.vram_after_load` (MiB used per card
  after the call) against `meta.vram_idle` (before the load). Compare tok/s only between rows
  whose `meta.devices` agree AND whose `vram_after_load` shows the model on the same card(s).
- **The sampler values in force, on every row** (second external review, 2026-12-06). For
  each of temperature, top_p, top_k, min_p and repeat_penalty the row has
  `meta.sampler_<name>` (the value) and `meta.sampler_<name>_source`:

  | source | meaning |
  |---|---|
  | `sent` | the runner sent the value in the request |
  | `card` | the runner sent the value, and it is the one the model's author published - recommended on the model card of the author's own repository or, only where that card does not mention sampling parameters at all, stated in `generation_config.json` of that repository: an entry of `bench\vendor_cards.json` (section 7, "What is entered"). `meta.sampler_card_url` and `meta.sampler_card_date` name the card |
  | `package` | the model package declares it. Ollama: a `PARAMETER` line, read from `/api/show`. llama.cpp: a `general.sampling.*` key of the GGUF, read from the file's header, AND `/props` reports that very value |
  | `engine` | read from the engine: llama.cpp `/props` (`default_generation_settings`) |
  | `engine-documented` | Ollama's built-in default. Ollama has no endpoint that reports it, so it is not read back: it is the documented default for the Ollama version the row logs (`meta.ollama`), from a table in `repro_meta.ps1`; `meta.sampler_doc` names the documents |
  | `unknown` | none of these could be established (value null); `meta.sampler_note` says why |

  `presence_penalty` / `frequency_penalty` get the same two keys only when the package
  declares them. `meta.sampler_note` holds anything else a reader must know: a GGUF header
  that could not be read, a value the GGUF declares that the server does not apply, an Ollama
  newer than the last version the table was checked for, a sampler parameter the package
  declares outside these seven (`mirostat 2`, say: named, not read back), a seed the package
  fixes (the samples of a cell are then not independent draws). llama.cpp rows also record
  `meta.gguf_sampling` (every `general.sampling.*` key of the file, `(none)`, or `?`), next to
  `meta.server_defaults`; Ollama rows keep `meta.model_params`.
  `meta.temp` / `top_p` / `top_k` / `think` remain what the request carried; a field that was
  not sent now says **`not sent`** (it said `engine default`, which was a claim about what
  applied and wrong wherever the package declares the value).
  The table of Ollama's documented defaults, as in the script: temperature 0.8, top_p 0.9,
  top_k 40, min_p 0, repeat_penalty 1.1 up to Ollama 0.32.9 and 1.0 from 0.32.10. A run of
  the corpus kind (temperature 0.2 sent, nothing else) is not stopped when this record cannot
  be completed: the rows say `unknown`, and the four base runners also log
  `WARNING: sampler record incomplete - ...` once (the WTF and retry runners log nothing).
- **A reply the engine cut short stores `eval_count` null, never 0.** Such a row carries
  `meta.reply_cut`; whether the engine left the token count out or sent 0, the row says null.
  The row writer decides it from the row itself - HTTP 200, a `done_reason` that is on record
  and empty, no positive token count - and writes `reply_cut` = `unknown` where nothing more
  specific was established. Rows of a failed call (`ERROR: ...`, `ok_http` false) keep the 0
  they always had.
- **Where the rows of a corpus-suite run go.** The three corpus files (`results_new.jsonl`,
  `results_reason3.jsonl`, `results_text.jsonl`) receive the rows of a plain protocol run and
  nothing else: temperature 0.2 sent, no `-Samples`, no sample index. Every other run of these
  suites is a study and goes to `results_study_<suffix>.jsonl` (`results_study_new.jsonl`,
  `..._reason3.jsonl`, `..._text.jsonl`, the files of the 2026-12-05 study):

  | run | rows carry | file |
  |---|---|---|
  | `-Sampling protocol` (default), no `-Samples` | no sample index | the corpus file |
  | `-Samples k`, either arm | `sample` = 1..k | the study file |
  | `-Sampling unpinned`, no `-Samples` | `sample` = 1 | the study file |

  An unpinned run always writes a sample index, because a study file is sampled throughout
  (`study_table.py` refuses a study row without a sample number). The `ALL DONE` line of a
  study run says so: `ALL DONE <word> <model> [study: sampling=<arm>, rows in <file>]`.
  `bench_new_model.ps1` and `bench_lcpp_suite.ps1` take `-ResultsFile` to send the rows
  elsewhere; naming a corpus file there is refused (`BAD_ARGS`) for every run but a plain
  protocol run of the corpus suite. Until the repair of 2026-12-06 a `-Samples` run of the
  protocol arm was written to the corpus file, where `master_table.py` refuses any row with a
  sample index - the next regrade stopped until those rows were moved by hand.
- **One results file holds one layout: one generation per cell, or sampled throughout -
  whatever the model.** A run that writes a sample index (`-Samples`, the unpinned arm, every
  v2.0 run) does not start when the file already holds a base row WITHOUT one, and a run that
  writes none (the WTF runners included) does not start when the file holds a sampled base
  row: `MIXED_SAMPLES ... nothing was started`, naming the first such line. The row may belong
  to any model, sampling arm or test - the layout is a property of the file, because that is
  how the readers treat it: `master_table.py` refuses a corpus file in which any row has a
  sample index, `study_table.py` a study file in which any row has none, `scoring.py` a cell
  that holds both. Retry rows (tier `*_big`, `meta.retrunc`) are not looked at; a failed row
  counts. (The first version of this check, earlier on 2026-12-06, looked only at the rows of
  the same model and arm in the cells of the run; before it, `-Samples 2` over a model's
  existing rows appended sampled rows next to them.) On the workstation copy of the corpus
  every results file is in one layout already: 16 files hold no sample index, the 3 study
  files hold one on every row.
- **One spelling per model.** Rows are keyed by the model name as written, here and in the
  aggregation, while Ollama reads `qwen4` and `qwen4:latest` as one model. A run whose
  `-Model` differs from a name already in the results file only in letter case or by a
  trailing `:latest` does not start (`MODEL_SPELLING ...`, naming the stored name and the
  `-Model` to use): it would begin a second "model" for the same weights. Until 2026-12-11
  another letter case counted as the same name for the resume, while every Python reader
  keeps the two apart (external audit 2.2.a / 2.2.b; section 21). The retry runners refuse
  the same way since then.
- **Results files** are written without a byte-order mark, and a row is no longer lost when
  another program holds the file at that moment (the append is retried for up to 60 s; a row
  that still cannot be written goes to `<file>.unwritten` and the log says `ROW NOT WRITTEN !!`).
- **Lock.** Every runner writes one line `lock: ...` at its start and, under a held lock,
  becomes its owner. See `..\LOCKING.md`.
- **Log lines pollers may meet:** `REPRO_META_STALE`, `BAD_DEVICES`, `BAD_ARGS`,
  `TESTS_MISSING`, `HARNESS_MISSING`, `PYTHON_MISSING`, `MIXED_ARMS`, `MIXED_SAMPLES`,
  `MODEL_SPELLING`, `MIXED_LABELS`, `SAMPLER_UNKNOWN`, `TESTS_INCOMPLETE`, `TESTS_BAD_SAMPLES`,
  `TESTS_WRONG_SET`, `TESTS_NO_SEED`, `MIXED_SETS`, `TESTS_BAD_ANNULLED`, `NOTHING TO SEND: ...`,
  `BAD_VENDOR_CARDS`, `ISOLATION_REQUIRED`,
  `HARNESS_REFUSED`, `VENDOR_CARD_UNSUPPORTED`, `vendor card: ...`, `isolation: ...`,
  `bench_v2.ps1  suite=... samples per cell: ...` (the first line of a single-turn v2 run),
  `PUBLIC REHEARSAL: ...`, `ANNULLED <task> - not sent: ...`,
  `redrawn after an error row: <n> of the <m> generation(s) of this run ...` (one per run of
  `bench_new_model.ps1`, `bench_lcpp_suite.ps1` and the agentic wrapper, when the generation
  loop has ended),
  `HARNESS_FAILED !!`, `ISOLATION FAILED !!`, `AUTO-FALLBACK ...`,
  `INCOMPLETE REPLY ...`, `WARNING: GPU n holds ...`, `WARNING: context - ...`,
  `WARNING: sampler record incomplete`, `ROW NOT WRITTEN !!`,
  `devices: ... -> ... for num_ctx ...`,
  `RUNNER GONE !! <suite> <model> - n of the N cell(s) ...` (the base runners, since 2026-12-11:
  cells whose row is a reply a dying runner cut off; section 21, item 3).
  The `ALL DONE ...`, `NO USABLE ROWS !!` and `PARTIAL ROWS !!` lines of a plain corpus run
  are unchanged; a study run's `ALL DONE` line ends with `[study: ...]` (above); v2.0 runs log
  to `run_v2_<suite>.log` and end with `ALL DONE v2_<suite> <model>` (the comparison arm:
  `run_v2_<suite>_protocol.log`, `ALL DONE v2_<suite>_protocol <model>`; a rehearsal on the
  public set: `run_rehearsal_public_v2_<suite>.log`, `ALL DONE rehearsal_public_v2_<suite>
  <model>`). None of the lines above holds the words `ALL DONE` but `NOT signalling ALL DONE: ...`,
  which says the opposite. The speed measurement
  logs to `run_speed.log`: `SPEED <model> ...` with the medians, then `ALL DONE speed <model>`;
  `SPEED ABORTED`, `SPEED INCOMPLETE !!`, `ALREADY MEASURED` are its other outcomes (section 7b).
  Lines `WARNING: speed spread - <test>: ...` and `WARNING: speed prefill - ...` may stand
  right before the `SPEED` line; they change nothing about the outcome (section 7b).
- **Every runner of this set refuses a `repro_meta.ps1` older than file version 10** (9 until 2026-12-11)
  (`REPRO_META_STALE`).
- **An annulled WTF task is not sent** (third external review, question 17; the coordinator's
  decision of 2026-12-07). `tests_wtf.json` marks a task whose statement is defective with
  `"annulled": {"date": "...", "reason": "..."}`; `master_table.py` counts such a task in no
  score and no total. Until the integration pass `bench_wtf.ps1` and `bench_lcpp_wtf.ps1` sent
  it all the same - up to 100,000 tokens and 40 minutes of the stand for a cell nothing counts.
  Now, before the stand is touched, each of them reads the field of every task:

  | the field | the task |
  |---|---|
  | absent, `null`, `false` | is sent |
  | an object whose `reason` is a non-empty text and whose `date` is a text, `null` or absent | is not sent. The log says `ANNULLED <task> - not sent: tests_wtf.json marks the task as annulled (<date>: <reason>). ...` |
  | anything else - `true`, a text (`"false"` too), a number, a list, an object without a reason, a reason or a date that is not a text | the run is refused: `TESTS_BAD_ANNULLED tests_wtf.json: task <id> carries "annulled" = ...; nothing was started`. Whether a task is sent is not guessed, in either direction |

  That is the rule `master_table.annulment()` applies, and since the repair of section 16 it is
  applied to the letter (`Get-BenchAnnulment` in `repro_meta.ps1`):

  - the names `annulled`, `reason` and `date` count in exactly that case, as in a Python dict. A
    field spelled `Annulled` is not the record: the task is sent, and the table counts it.
    `Reason` is no reason (refused), `Date` is no date (a record with a reason and no date:
    annulled);
  - a value is taken as it stands: a list is no text, a list of one text either;
  - "non-empty", and what is trimmed off the reason and the date, is what Python's `str.strip()`
    takes for blank - .NET's own trimming leaves the characters U+001C to U+001F standing.

  `selftest_runners.ps1` puts one list of 56 inputs to that function and, wherever
  `master_table.py` lies next to the runners or one folder up and a Python 3.8+ answers to
  `python`, to `annulment()` itself - the function is taken out of the file by name and executed
  alone; `master_table.py` is not run. On the workstation the two agree on 52 of them. The
  other 4 are the two kinds of input Windows PowerShell 5.1 cannot hand over the way Python
  reads them. On both the runner stops; neither is ever read as "annulled" or as "counts":

  - a text written `"\/Date(<n>)\/"` (with the escaped slashes) as reason or date: PowerShell
    makes a date value of it, which is no text here - `TESTS_BAD_ANNULLED` - where the table
    reads a text and annuls;
  - two names of one object that differ only in case (`"annulled"` next to `"Annulled"`):
    PowerShell refuses the whole file, so the runner finds no task - `TESTS_MISSING` - where the
    table reads the file.

  Where `master_table.py` or such a Python is not at hand (on the GPU machine `python` was not on the
  PATH on 2026-12-06, section 0) the selftest checks the same inputs against the answers
  written into it and prints a note that the comparison itself was not made.

  The progress lines and the completion test count the tasks that are sent: with task E annulled
  a full run is four rows, `[n/4]`, and `PARTIAL ROWS` names a missing task of those four only.
  Rows a model already has for an annulled task are not changed and play no part in the run. A file in which
  every task is annulled ends with `NOTHING TO SEND: ...`, nothing started. A file that is not
  in `bench\` on the machine, cannot be read as JSON - a copy that broke off half-way - or names
  no task ends with `TESTS_MISSING tests_wtf.json ... There is no task to run; nothing was
  started` (until the repair of section 16 such a run stopped too, and gave `every task of
  tests_wtf.json is annulled` as the reason). The runner reads the
  `tests_wtf.json` of the machine it runs on (section 1); the retry runners never ran WTF tasks.
  `bench_wtf.ps1` reads that file in the machine's ANSI code page, as it always has, and
  `bench_lcpp_wtf.ps1` as UTF-8; the workstation's file is plain ASCII (checked 2026-12-07), so
  both read the same text.
- **WTF and retry runners refuse to start next to an old `repro_meta.ps1`** (they used to
  carry on with a minimal meta for one day's worth of staging; they place servers through that
  file now).
- **`runbench_retrunc.ps1` with nothing to retry** no longer stops and restarts the daemon.

## 7. Benchmark v2.0 - one command per suite

```
powershell -NoProfile -ExecutionPolicy Bypass -File $HOME\bench\bench_v2.ps1 -Suite coding       -Model <ollama tag>
powershell -NoProfile -ExecutionPolicy Bypass -File $HOME\bench\bench_v2.ps1 -Suite reasoning    -Model <ollama tag>
powershell -NoProfile -ExecutionPolicy Bypass -File $HOME\bench\bench_v2.ps1 -Suite text         -Model <ollama tag>
powershell -NoProfile -ExecutionPolicy Bypass -File $HOME\bench\bench_v2.ps1 -Suite longctx_code -Model <ollama tag>
powershell -NoProfile -ExecutionPolicy Bypass -File $HOME\bench\bench_v2.ps1 -Suite agentic      -Model <ollama tag> -Isolation docker
```

For a model served by llama.cpp add `-Gguf <first shard .gguf>`; `-Model` is then the label
the rows carry. Defaults: no sampler field sent (the primary arm; one exception, "Vendor cards"
below). Rows go to `bench\results_v2_<suite>.jsonl` and never into a corpus file (the runners
refuse those names). Runs are resumable per (model, test, sample).

**Instance sets, and the rehearsal on the public one (`-Public`).** Every suite has two tests
files with the same test ids: `tests.json`, the LIVE set a table is run on, and
`tests_public.json`, the public demonstration set - other instances of the same tasks. Without
`-Public` the script reads `tests.json` and nothing else. With it:

```
powershell -NoProfile -ExecutionPolicy Bypass -File $HOME\bench\bench_v2.ps1 -Suite coding -Model <ollama tag> -Public
```

the run reads `tests_public.json`, and its rows, its log, its status file and its done line
have names of their own:

| | a run of the live set | a rehearsal (`-Public`) |
|---|---|---|
| rows | `results_v2_<suite>.jsonl` | `rehearsal_public_v2_<suite>.jsonl` |
| log, status | `run_v2_<suite>.log`, `status_v2_<suite>.json` | `run_rehearsal_public_v2_<suite>.log`, `status_rehearsal_public_v2_<suite>.json` |
| last log line | `ALL DONE v2_<suite> <model>` | `ALL DONE rehearsal_public_v2_<suite> <model>` |
| agentic side files | `results_v2_agentic.jsonl.errors.jsonl`, `.transcripts\` | `rehearsal_public_v2_agentic.jsonl.errors.jsonl`, `.transcripts\` |

(the comparison arm adds `_protocol` to each name, as it does for the live set). The rows of a
rehearsal are deliberately not in a file called `results_*`: `v2\aggregate.py` and
`v2\pilot_check.py` look for `results_v2_<suite>.jsonl` in the folder they are given (read
2026-12-07), and a copy of `results_*.jsonl` does not pick the rehearsal up. Fetch
`rehearsal_public_*.jsonl` by name and score it against the tests file it was generated from
(those two programs take `--public` and `--results <suite>=<file>`; they are not files of this
folder and were not run here). The log of a rehearsal says what it is - `PUBLIC REHEARSAL: this
run reads the public instance set (...), not the live one. ...` - and so does the dry run; that
line does not spell out the last line of a finished run, so a poller that waits for those words
cannot meet them early. What keeps its name is what every run on the machine shares: an attempt
the auto fallback throws away is appended to `bench\discarded_attempts.jsonl` whichever set it
was of, and the server logs (`serve_*.log`, `lcpp_*.log`) are the same files. Nothing reads
those as results.

The rows say which set they are from, and not in the same keys for every suite:

| rows | written by | what says the set | tier |
|---|---|---|---|
| the four single-turn suites | the generation loops of this set | `meta.tests_set` (`public`), `meta.tests_seed`, `meta.tests_file` (`tests_public.json`) | stays `v2_<suite>` |
| the agentic suite | the harness (`v2\agentic\harness.py`, read at version 1.6) | `meta.instance_set` (`public` - the `set` word of the tests file), `meta.tests_seed`, `meta.instance` (a fingerprint of the task instance). No `meta.tests_set` and no `meta.tests_file`: the harness writes neither, and the wrapper does not hand them over | `agentic` |

Four refusals keep the two sets apart, each before anything is started, and in a dry run too:

| line | when |
|---|---|
| `TESTS_MISSING ... -Public runs the suite's PUBLIC instance set, and that file is not on this machine ...` | `-Public`, and `bench\v2\<suite>\tests_public.json` is not there - which is the state of the GPU machine by the rule of section 1. The live `tests.json` is not run in its place |
| `TESTS_WRONG_SET` | the header of the file does not say what the command line says: a `tests.json` whose `set` is `public` (the public file copied over it), run without `-Public` - its rows would go to the results file of the live set; or a `tests_public.json` whose `set` is anything else, run with `-Public` |
| `TESTS_NO_SEED` | the tests file names no seed entry: its header has no `seed`, or one that is `null`, a blank text, or neither a text nor a whole number written in digits (a fraction, a number in exponent form, `true`, a list, an object). All five suites, with and without `-Public`. The seed entry is what every row carries as `meta.tests_seed` and what the next check compares by. Until the repair of section 16 such a file was run: its rows carried no `meta.tests_seed`, and the next check compared nothing - the run went into a results file that held rows of another set. Every `gen.py` of `bench\v2` writes the entry (the ten tests files on the workstation carried one on 2026-12-07 at 21:30: `live-<12 hexadecimal digits>` the live sets, the number 20261205 the public ones) |
| `MIXED_SETS` | **one results file holds one instance set.** For the four single-turn suites the script compares the `seed` entry of the tests file with `meta.tests_seed` of every row the results file already holds, whatever its model; a row that carries another one, or none, stops the run. (The entry is compared as text: the number 20261205 in a row and the digits `"20261205"` in a file are one set.) The two sets of a suite share their test ids, so a file that held both would give a cell samples of two different tasks. The same check stops a top-up after a live set was generated again: the seed entry of a live set is a fingerprint of its content, written by the suites' generators. A file that holds a row of another sampling arm is `MIXED_ARMS` first - the rows are read once for both questions |

For the agentic suite the wrapper makes no such comparison of its own. The harness does: asked
with `--samples 0` before the stand is touched, it compares the fingerprint of each task
instance (`meta.instance`) with the rows the results file holds and refuses a file that holds
rows of another instance set (exit code 2, read in `harness.py` on 2026-12-07); the wrapper logs
that as `HARNESS_REFUSED` with the harness's sentence. No row of a real model exists for any
suite, so none of these four refusals has met a real file.

**Where a rehearsal can run today: nowhere without a further step.** The rule of section 1 keeps
`tests_public.json` off the GPU machine. The workstation holds `bench\v2` in full, but the scripts build
their paths from `%USERPROFILE%\bench`, which is not there (section 0), and stop at their first
check. A rehearsal needs a machine with an engine, a `%USERPROFILE%\bench` that holds this set,
and `v2\<suite>\tests_public.json` in it. Which machine that is to be - or whether the public
set may go to the GPU machine for that purpose after all - is the coordinator's decision; the switch
does not depend on the answer, and until there is one it has run against mocked servers only.

**No number of a suite is written into the script** (third external review, questions 15 and
16: the owners of the suites change such numbers - in this pass the agentic call limit and the
answer budget of the long-context suite). What a run uses, and where it comes from:

| number | where it comes from |
|---|---|
| token budget and context of a request | `budget_tokens` and `num_ctx` of that test in the suite's `tests.json`. A file in which a test names none is refused (`TESTS_INCOMPLETE`, nothing started): the generation loops would run such a test with the numbers of the corpus suites. A value that is there but is not a whole number above 0 - text, a fraction, `true`, a negative number - counts as none; a whole number written as digits in a string, or as `9001.0`, is that number |
| samples per cell | `-Samples`; when that is not given, `samples_per_cell` of the suite's `tests.json`; when the file names none, 3. A `samples_per_cell` the file names that is not a whole number from 1 to 50 is refused (`TESTS_BAD_SAMPLES`, nothing started) - it is not replaced by the 3; with `-Samples` on the command line the file's number is not looked at. On 2026-12-07 the files of the coding and the reasoning suite name it (3), those of the other three do not |
| time limit of a request | 600 s + (the largest `budget_tokens` of the suite's `tests.json`) / 16 - the formula is the script's, the budget the file's |
| context of the agentic server | the largest `num_ctx` of `v2\agentic\tests.json` |
| agentic call limit, token budget of a run, wall clock of a run | the harness and its `tests.json`; the wrapper passes none of them |

**Where a run says it.** A run of a single-turn suite writes, as the first line of its log
(`run_v2_<suite>.log`) and before the generation loop is started, and a dry run prints:

```
bench_v2.ps1  suite=v2_<suite>  samples per cell: <k> (<-Samples | samples_per_cell of the suite's tests.json | this script's default - the suite's tests.json names no samples_per_cell>)  budgets and contexts: per test, from <tests.json>  time limit per request: <n> s (600 + largest budget <B> / 16)
```

(Until the review of 2026-12-07 only the dry run printed it; the log of a run named the number of
samples without its source.) The agentic suite says the samples and their source in the
`run mode: ...` line of its log and in its dry run; its budgets and its clock are the harness's.

The selftest changes those numbers in a tests file to values no script could hold and checks
that the requests and that log line follow, and it searches the script's text for every budget
and context of the real suites (and every other suite number of 1000 or more): none may occur in it.

**Isolation of the agentic suite** (third external review, question 14). The agentic harness
executes code the model writes - its `run_tests` tool and the hidden battery - on the machine
the suite runs on, under the account that starts it. `bench_v2.ps1 -Suite agentic` therefore
does not start, and does not dry-run, without one of:

| argument | meaning |
|---|---|
| `-Isolation docker` | the harness runs that code in containers, with the limits written in the harness (`bench\v2\agentic\README.md`, "Isolation"). `-DockerImage <image>` names another image than the harness's default; the image must already be on the machine, nothing is pulled |
| `-Isolation none -AcceptNoIsolation "<who accepted it and why>"` | no isolation: on the machine itself. It has to be accepted in words - at least two of them - which the harness stores in every row (`meta.isolation_accepted_by`). A double quote in the text is written as an apostrophe (PowerShell 5.1 cannot pass one to a program intact) |
| `-Isolation wsl` | accepted by the wrapper and handed over as it is. The harness of 2026-12-07 offers `docker` and `none` only (its source says why a WSL mode is not offered), so with it this ends in `HARNESS_REFUSED` |

Without `-Isolation`: `ISOLATION_REQUIRED`, nothing started. `-AcceptNoIsolation` next to
another mode than `none`, `-DockerImage` without `docker`, and any of the three with a
single-turn suite (which executes nothing on the machine) are `BAD_ARGS`: an argument that
would be ignored is refused instead.

**The owner's decision of 2026-12-07 for the GPU machine: `-Isolation docker`, and nothing
else.** On the GPU machine the agentic suite runs inside Docker or not at all; `-Isolation none` is not
used there, whatever is written after `-AcceptNoIsolation` (`bench\v2\README.md` and
`bench\v2\RUN_PLAN.md` state the same decision). **No script enforces it.** `bench_v2.ps1`
takes both forms on any machine, and which machine it runs on plays no part in what it accepts:
the decision is a rule for whoever types the command.
Where Docker stands on the GPU machine, by the coordinator's account of 2026-12-07 - not looked at from
this folder: it is PREPARED and not yet installed. The coordinator's preparation script switches
on the two Windows features Docker's WSL 2 backend needs, which take effect when the machine is
next started, downloads the Docker Desktop installer and checks its signature; it runs no
installer and restarts nothing (read in the script; its log on the GPU machine was not read here). The
installation follows after the owner has restarted the machine. Until a Docker daemon answers
there and the image the harness names is on the machine (`python:3.12-slim` unless
`-DockerImage` says otherwise; the harness pulls nothing), `bench_v2.ps1 -Suite agentic
-Isolation docker` ends with `HARNESS_REFUSED` before anything is started or loaded, with the
harness's own sentence about what is missing. The four single-turn suites do not depend on any
of this.

The wrapper decides nothing about isolation itself and builds none: it passes the arguments on
as `--isolation`, `--accept-no-isolation`, `--docker-image`. What it adds is the moment of the
question. **Before the stand is touched** - before a server is stopped or started and before
the lock is adopted - it starts the harness once with `--samples 0` and the options of the
run. The harness then reads its arguments and the results file, checks the isolation it was
asked for (for `docker`: the client, the daemon, the image, one probe container) and runs
nothing; put to the real harness of 2026-12-07 by the selftest, such a start ends with exit
code 0 and writes no file. Any other exit code is a refusal and stops the run with the
harness's own last line: `HARNESS_REFUSED the agentic harness does not accept this run ...`.
That is also what happens with a harness that does not know `--isolation` (the line then says
that it is older than the wrapper needs), with a mode it does not offer, with a `--meta` key
it does not take, and with an interpreter that is not a working Python (section 8, item 6).

That question is not the command line of the run word for word. The run hands the harness
some thirty `--meta` pairs, most of them measured after the model is loaded (where it sits, the
sampler values in force). The harness refuses a `--meta` KEY it writes itself or a grader
reads, so the question carries every key a run on that engine can hand over: the stamp and the
engine with their values, `temp` / `top_p` / `top_k` = `not sent` exactly where the run will
say so, a label of the arm as `sampling` when the harness reads the labels, and for everything
measured later the text `(asked before the stand was touched; the run says the value)`. For a
model with a vendor card a second question is put, with the card's values and the label
`vendor_card` (below). The selftest checks, for every start of its stand-in harness, that no
key is handed over that a question of that start had not carried. An argument that holds a
blank and ends with a backslash (a path at the end of the acceptance text) is handed over with
that backslash doubled, which is what Windows PowerShell 5.1 needs for the program to get the
text as typed; without it the arguments after such a text were swallowed. When the answer is
yes the log says `isolation: <mode> - asked of the harness with --samples 0 before the stand
was touched, and accepted; the harness says - <its own line about the isolation>`. The rows say
what they ran under in the harness's keys (`meta.isolation`, `meta.isolation_accepted_by`, for
docker the image and its limits).

**When the isolation fails during a run.** The harness (since version 1.5) ends a run whose
container could not be created or started, or whose docker daemon went away, as an error row
with `meta.ended_by` = `isolation_error`, writes it to the `.errors.jsonl` file whatever its
other options say, and stops its batch at that run: every further run would do the model's work
for nothing. The wrapper reads the lines a pass added to that file and tells two kinds apart by
`meta.ended_by`:

- `isolation_error`: the log says `ISOLATION FAILED !! harness pass <n>: <k> run(s) ended as
  isolation_error - the place where the code the model writes is executed was not there (<task>
  sample <s>: <the harness's text>). ...`. Such a line is NOT tested for a runner death -
  docker's own messages hold "connection refused" and "unexpected EOF", which is what the
  pattern for a dead runner looks for. The engine is left as it is, and no second pass is made,
  whatever else the pass shows: a transport failure next to it, a model that is no longer
  loaded, a llama.cpp server that no longer answers. With cells missing the run ends with `NOT
  signalling ALL DONE: the isolation failed with <a>/<b> runs done`. Repair Docker and run the
  same command again: every cell without a row is run, the one that failed among them;
- anything else is a transport failure, counted and logged as before (`harness pass <n>: <k>
  run(s) failed at transport level ...`), and only these lines are read for a runner death.

Until the integration pass of 2026-12-07 every new line of the errors file was tested against
the runner-death pattern. With the selftest's stand-in for the harness and a text of docker's
that holds "actively refused it", the wrapper as it was restarted the engine on both cards and
made a second pass; this one makes one pass and restarts nothing. No real container has failed
under this wrapper: the row comes from a stand-in that writes what the harness's source says it
writes.

**Vendor cards** (third external review, question 6a). `bench\vendor_cards.json` holds, per
model name, the sampler values the model's AUTHOR published in the model's own repository, with
the address they were read at and the day:

```
{ "cards": [ { "models": ["<name>"], "sampler": { "temperature": 0.7, "top_p": 0.8, "top_k": 20 },
               "source": "<README or generation_config.json; optional>",
               "url": "<address the values were read at>", "date": "<YYYY-MM-DD>", "note": "<optional>" } ] }
```

**What is entered** - the rule as the external auditor made it strict on 2026-12-09 (answer
(b) in section 3 of `audit_report_v4_cycle2_2026-12-09.md`; it replaces the looser order
"the card, then `generation_config.json`, then nothing" that followed his answer 16 earlier
that day). The head of `vendor_cards.json` states it in the same words:

- (a) sampling values the author states as a recommendation in the model card - the
  `README.md` - of the author's OWN repository are entered;
- (b) `generation_config.json` of the author's own repository is used ONLY when that README
  does not mention sampling parameters at all (the case of Inkling-2-Mini);
- (c) when the README mentions sampling only as ranges, or as the conditions of the author's
  own evaluations, without a recommended profile, NOTHING is entered - not from the README
  and not from `generation_config.json`: the model runs on what its package declares (rows
  labelled `vendor_declared`) or on the engine's defaults (`engine_default`).

So the question (b) asks of a README is whether it mentions sampling parameters, not whether
a value can be taken from it: a card that speaks of sampling in any way closes the way to
`generation_config.json`. The auditor's reason: in a fine-tune that file is often inherited
unchanged from the base model, and one formal rule needs no reading of what an author may
have meant. A README that does not mention sampling, next to a `generation_config.json`
that states no sampling value, gives no entry either.

An entry says in which of the two places it was read (`source`; an entry without it was read
on the card). Its `url` is the address of the card or of the file, its `date` the day whoever
made the entry read it, and its `note` says where the values stand. Of a
`generation_config.json` that (b) admits, only the values the file itself states are
entered: what it leaves out is not filled in from a library's defaults, and a key the runners
do not send (`do_sample`) is quoted in the note. Never entered: a value from the page of
somebody who repackaged the model, from the card of the base model of a derivative or of a
similar model, or from memory. A card that gives a range, or several alternative settings,
gives no value that can be entered: choosing one of them would be the benchmark's choice and
not the author's.

The first entry of the file is an example whose model name begins with `example.invalid/` and
therefore matches no model. The other entries are real. Which models have one is the content
of the file; on 2026-12-09 they are four models of the v2.0 pool (`..\v2\RUN_PLAN.md`,
section 2):

| name in the file | values | read in | where |
|---|---|---|---|
| `hf.co/FINAL-Bench/Darwin-27B-RSI-GGUF:Q4_K_M` | temperature 0.6, top_p 0.95 | the card (a), 2026-12-08 | `huggingface.co/FINAL-Bench/Darwin-27B-RSI`, "Usage" |
| `qwen-agentworld-35b:q4_K_M` (the local Ollama tag) | temperature 0.6, top_p 0.95, top_k 20 | the card (a), 2026-12-08 | `huggingface.co/Qwen/Qwen-AgentWorld-35B-A3B`, "Best Practices". The card recommends the values "for world model inference", and the entry's note quotes those words. The auditor's answer 16 keeps the entry with that note: by his reading it is the only recommendation the author gives for inference |
| `Muse-Glimmer-30B` (the label of the llama.cpp row) and `muse-glimmer:30b-q4_K_M` (the official Ollama tag) | temperature 1.0, top_p 0.95, top_k 64 | the card (a), 2026-12-08 | `huggingface.co/meta-models/Muse-Glimmer-30B`, "Best Practices" |
| `inkling-2-mini:latest` (the official Ollama tag) | temperature 1.0 | `generation_config.json` (b), 2026-12-09 | `huggingface.co/thinkingmachines/Inkling-2-Mini`, the file `generation_config.json` |

The three cards were each read twice on 2026-12-08, on the page of the author's own repository
and in its `README.md`, with the same values both times; the `note` of the entry quotes the
sentence. The repository `thinkingmachines/Inkling-2-Mini` was read on 2026-12-09. Its
`README.md` - the card, which names Thinking Machines Lab, Inc. as the model provider - does
not mention sampling parameters at all: the words temperature, top_p, top_k and sampling do
not occur in it. The vendor's own model-card page names none either. Its
`generation_config.json` (98 bytes at revision `fcd43a4241eb71e9f56f5f4d4bb125438cc613d9`,
read twice with the same bytes) holds `do_sample` true and `temperature` 1.0, and no other
sampling key. So rule (b) applies and gives temperature 1.0 and nothing else: top_p, top_k
and the penalties are not sent, keep the engine's defaults, and stand in the row with that
source.

**An entry touches no row that exists.** It decides the label of the rows a later run writes
and relabels nothing. What the four models have in the 19 results files of the workstation
(13,332 rows, counted on 2026-12-09):

- Darwin-27B-RSI, Qwen-AgentWorld and Muse-Glimmer have 58 rows each in the published corpus:
  37 in `results_new.jsonl`, 11 in `results_reason3.jsonl`, 10 in `results_text.jsonl`. Those
  rows carry no sampling label, which the runners read as the protocol arm, and record
  temperature 0.2 where they record one. None of the three has a row of the no-sampler arm.
- Inkling-2-Mini has 57 rows of that kind in the published corpus, under the name
  `inkling-2-mini` (37, 10 and 10), and 312 rows in the three files of the sampling study of
  2026-12-05, under `inkling-2-mini:latest`: 156 say `protocol`, and 156 say `vendor`, the old
  name of the no-sampler arm - generated with no sampler field sent, on the engine's defaults.
  Those rows stay what they are. A further `-Sampling unpinned` run of a corpus suite for this
  model would now send the entry's value and write `vendor_card` rows; next to the `vendor`
  rows it is refused (`MIXED_LABELS`, below) until they are moved into a file of their own.
  The two llama.cpp labels under which the published tables hold the same weights
  (`inkling-2-mini:26b-UD-Q4_K_M(llama.cpp)` and `inkling-2-mini:26b-NVFP4(llama.cpp)`) have
  no entry: names are compared whole.

No row of Benchmark v2.0 exists for any model, no row labelled `vendor_card` exists in any of
those files, and no model has been run with a runner set that knows the label (section 0).
Whether an entry is USED is decided at the run, from what the package on the machine declares
(below). The llama.cpp entry is found only when `-Model` is spelled `Muse-Glimmer-30B`.

**Read and not entered - decided on 2026-12-09 for two pool models.** The cards were read on
2026-12-08, and on 2026-12-09 the `generation_config.json` of the three pool models below
was read once, before the rule had its strict form; nothing was entered from it. Two of the
three were an open question that day. The auditor's answer (b) decides both with the rule
above, and nothing is left to decide:

- **`Suri-Qwen3.8-27B-Uncensored`**
  (`hf.co/SpaceTimee/Suri-Qwen-3.8-27B-Uncensored-GGUF:Q4_K_M`): **no entry.** Its card gives
  ranges (temperature 0.7 to 1.0, top_p 0.8 to 0.95, repetition penalty 1 to 1.1) and no
  recommended profile: case (c). The card mentions sampling parameters, so (b) does not
  apply, and what the file holds (`do_sample` true, temperature 1.0, top_k 20, top_p 0.95)
  is not used. The model runs on what its package declares (`vendor_declared`) or on the
  engine's defaults (`engine_default`);
- **`gemma-4-31B-it-scotoma-2`**
  (`hf.co/ReadyArt/gemma-4-31B-it-scotoma-2-GGUF:Q4_K_M`): **no entry.** Its card only
  reports the conditions of its own evaluations (they ran at temperature 1.0), which is no
  recommendation: case (c). What the file holds (`do_sample` true, temperature 1.0, top_k
  64, top_p 0.95) is not used. For this model look first at what the Ollama package declares
  when it is pulled on the GPU machine (`ollama show <tag> --parameters`): a package that declares a
  sampler parameter gives `vendor_declared` rows, one that declares none gives
  `engine_default` rows, and in neither case is an entry written;
- `iCoder-27B` (`i-Coder/iCoder-27B`): no entry, and none was in question - no sampler value
  on the card, and none in the file (token ids only);
- outside the pool, `qwen38-turbo-fcf-neocoder`: no entry - the card lists three settings by
  mode, and choosing one of them would be the benchmark's choice.

Which of the two labels the rows of Suri and of scotoma-2 carry is read at the run, from the
package on the machine (below); neither model was on the GPU machine at the copy of 2026-12-09 (the
receipt, `state_of_host`), so what their packages declare has not been read.

Of the other eight pool models, `qwen3.8:27b` and `qwen4:latest` declare sampler parameters in
their package (read on the GPU machine by the coordinator), and the Ollama library pages of the six
official tags that were not on the GPU machine showed a `params` layer with sampler values on
2026-12-08. What a package on the machine declares is read at the run; one that declares a
sampler parameter needs no card.

The rule, the same in the three Ollama base runners, the llama.cpp base runner and the agentic
wrapper:

- only the unpinned arm looks at the file (the primary arm of v2.0, `-Sampling unpinned` of the
  base runners); the protocol arm sends what it always sent;
- the card is used exactly when the row would otherwise be labelled `engine_default`: the
  package declares no sampler parameter that is in force. Then the request carries the card's
  values, the row is labelled **`vendor_card`**, each of those values has the source `card`,
  and `meta.sampler_card_url` / `meta.sampler_card_date` name the card. `meta.temp` / `top_p` /
  `top_k` are the numbers that were sent. The log says it once, with every value:
  `vendor card: ... are SENT with every request and the rows are labelled vendor_card: ...`;
- a package that does declare a sampler parameter keeps it: the card is not used, the rows stay
  `vendor_declared`, their `meta.sampler_note` says that an entry exists and was not used, and
  the log says what the package declares;
- names are compared whole and case-insensitively, a trailing `:latest` ignored; for a
  llama.cpp run the name is the label given with `-Model`;
- a file that cannot be read, an entry without `url` or `date`, an unknown value name, a value
  that is not a number or outside what the parameter can be, and a model named in two entries
  make the whole file unusable: an unpinned run then refuses to start (`BAD_VENDOR_CARDS`). A
  missing file means no model has a card;
- `sampler` may hold temperature, top_p, top_k, min_p, repeat_penalty, presence_penalty,
  frequency_penalty. Ollama's own API and llama.cpp are sent all of a card. **The agentic suite
  on Ollama is sent temperature and top_p only**: the harness talks to Ollama's
  OpenAI-compatible endpoint, and that this endpoint applies any other sampler field of a
  request is not established here; a value that might be dropped silently is not sent and not
  named as in force - the row keeps Ollama's documented default for it, and
  `meta.sampler_note` says what the card gives and that it was not sent.

`vendor_card` is a third label of the ONE primary arm: its rows share the arm's results file,
are resumed and counted with it, and are not another arm to `MIXED_ARMS`. Between MODELS the
three labels mix freely in a file. Within one model they do not:

**An entry is added, changed or removed - one sampler setting per model in a results file**
(repair after the review of 2026-12-07; until then nothing compared the label a run was about to
write with the rows the model already had). The samples of a cell are pooled into one pass
fraction, so every row a model has in one results file must have been generated under one
sampler setting. The label of a run is decided anew each time - from `vendor_cards.json` and
from the model package - so two runs of a model can disagree: an entry is added after a first
run showed `engine_default` (the planned way to use the file, and the top-up from 3 to more
samples is exactly such a second run), an entry is removed or its values are edited, a package
is pulled again with other `PARAMETER` lines, a llama.cpp label is given with another GGUF.

The rule, the same in the three Ollama base runners, the llama.cpp base runner and the agentic
wrapper (`Get-BenchLabelCheck` in `repro_meta.ps1`):

- every base row the model has in the results file of the run, on the run's arm, must carry
  the label the run writes. A failed row counts (the tables count it); a retry row does not;
  rows of other models do not;
- its `vendor_card` rows must have been generated with the values the run sends. The address
  of the card and the day it was read may differ - they say where the values come from, not
  what was sent - so correcting `url`, `date` or `note` of an entry stops nothing;
- one exception: a row written before 2026-12-06 says `vendor`, the arm's old name. It was
  generated without sampler fields, as `vendor_declared` and `engine_default` rows are, and
  which of the two it would be is not on record. A run under either of those labels goes on
  next to it and logs one `NOTE: ... rows ... that say 'vendor' ...` line; a `vendor_card` run
  does not go on;
- for an agentic row the label is read from `meta.sampling_label` (the wrapper always hands it
  over), so the rule holds whichever word the harness keeps in `meta.sampling`.

A run that breaks the rule ends with `MIXED_LABELS <file> already holds ... (line n); this run
would write ...`, writes no row and does not say `ALL DONE`. When it is refused:

| what is in the file and in `vendor_cards.json` | when |
|---|---|
| `engine_default` rows, and an entry for the model (with a value that can be sent on this engine) | before anything is started: with an entry a run writes `vendor_card` or `vendor_declared`, never `engine_default`. The dry run says it too |
| `vendor_card` rows, and no entry (or one of which nothing can be sent here) | before anything is started: without an entry a run never writes `vendor_card` |
| `vendor_card` rows, and an entry whose values differ from the ones those rows were generated with | before anything is started |
| any other disagreement - the package changed, an entry meets `vendor_declared` rows, a `vendor_card` run meets rows that say `vendor` | when the label is final: the daemon / the server has been started and read (for the agentic suite the model is loaded), no request has been sent and the agentic harness has not been started. The runner - the agentic wrapper too - then puts the daemon back / stops its server and logs the VRAM line |

The line `vendor card: ... are SENT with every request ...` is written only after this check
let the run go on. (Before the repair a run with every cell done, started after an entry had
been added, logged that line and `ALL DONE` while it sent nothing and no row carried the label.)

What to do with the stored rows is the operator's decision; no script of this folder moves,
rewrites or deletes a row. The ways that keep every file consistent:

- **to put the model on the card's values:** move its rows out of the results file into a file
  of their own (not while a runner is writing; keep them - they are the model's result on the
  engine's defaults), then run the same command again: the model starts from sample 1 under
  `vendor_card`. Grade the two files separately and never concatenate them;
- **to finish the cells under the setting they were started with:** take the entry out of
  `vendor_cards.json` for that run (or put the old values back), top the cells up, and make the
  change afterwards with the step above;
- **another results file for the new setting** is the same thing seen from the other side.
  Only `bench_new_model.ps1` and `bench_lcpp_suite.ps1` take `-ResultsFile`; the text and the
  reasoning runner and `bench_v2.ps1` have no such argument, so there the rows are moved (the
  `MIXED_LABELS` line therefore says "move the rows", which works everywhere).

The check is per results file. Nothing in this folder compares a model's label ACROSS files:
an entry added between the run of one suite and the run of the next leaves the model
`engine_default` in the first suite's file and `vendor_card` in the second, each file
consistent in itself. Whoever reads the files of several suites together has to look at the
labels (`v2\aggregate.py` lists them per model).

**What the check does not compare.** It compares labels, and for `vendor_card` the values that
were sent. It does not compare the values BEHIND the other two labels: a package pulled again
with another declared temperature still gives `vendor_declared`, and an engine whose own
defaults differ (another llama.cpp build; an Ollama whose documented default changed) still
gives `engine_default`. A run goes on next to such rows. The rows themselves record what was in
force - `meta.sampler_*` with the source of each value, `meta.model_params`, `meta.digest`,
`meta.ollama` / `meta.release` - so the difference can be found afterwards, but nothing in this
folder looks for it.

**The agentic suite and a vendor card.** The harness decides by itself what arm a run belongs
to, from the sampler fields it sends. So the wrapper asks it: whenever the model has an entry,
the run is put to the harness with the card's values under the label (`--sampling vendor
--temperature ... --meta sampling=vendor_card --samples 0`) before the stand is touched, and on
a refusal nothing is started: `VENDOR_CARD_UNSUPPORTED`. The wrapper does not fall back to a run
without the card, because that is the run the card exists to prevent. What the harness answers
depends on its version. 1.5, asked in the morning of 2026-12-07, refused (exit code 1: the
requests would belong to its arm `custom`). **1.6 - the file on the workstation at 20:25 that
day - accepts**: put by hand, that question ended with exit code 0, and the label `vendor_card`
on a run that sends no sampler field with exit code 1. (The coordinator decided in the
integration pass that `vendor_card` is a third label of the no-sampler arm for every reader of
the arm.) The harness on the workstation said 1.7 on 2026-12-08; the selftest's scenario with
the real harness puts the question to whatever file is there each time it runs (section 4c).
Three models have an entry since 2026-12-08 (above); none of them has been run with an entry in
force.

**Who else has to know the word `vendor_card`** (none of these files is in this folder; the
coordinator decided on 2026-12-07 that `vendor_card` is a third label of the no-sampler arm for
EVERY reader of the arm. The table is those files as they were read on the workstation that
evening at 22:06; their owners were still at work on some of them, and a later change is
not in it):

| file | what it does with the labels | with a `vendor_card` row |
|---|---|---|
| `scoring.py` | does not read `sampling` at all (the word does not occur in the file) | nothing to learn |
| the four single-turn v2 checkers (`v2\coding`, `reasoning`, `text`, `longctx_code`) | do not read `sampling` (the word occurs in none of the four) | nothing to learn |
| `v2\agentic\harness.py` (version 1.6) | `NO_SAMPLER_LABELS`: `vendor_declared`, `engine_default`, `vendor_card` - all three are its no-sampler arm (`arm_of`, `row_arm`) | a row labelled so is a row of that arm: resumed with it. A run that sends a card's values under the label is accepted and filed under that arm (`run_arm`); the label on a run that sends no sampler field, or on a `--sampling protocol` run, is refused (exit code 1). The harness does not compare the label of a run with the rows the file already holds - the wrapper does (`MIXED_LABELS`, above) |
| `v2\agentic\checker.py` | selects rows with the harness's function | follows the harness: `--arm vendor` takes rows of all three labels; a label is not an arm, and asking for one alone is refused |
| `v2\aggregate.py` | `UNPINNED_WORDS`: unpinned, vendor, vendor_declared, engine_default, vendor_card - one arm | read as the primary arm. It REFUSES (`InputError`, nothing scored) a results file in which one model has rows under two labels of the arm, or `vendor_card` rows generated with different card values (`sampler_settings`): the same rule as `MIXED_LABELS` of the runners, with the same exception for rows that say `vendor` or `unpinned` |
| `study_table.py` | `ARMS` and `UNPINNED` list the word next to `vendor`, `unpinned`, `vendor_declared`, `engine_default` | a study file with such rows - an unpinned run of a corpus suite for a model with a card - gets a line for them like the rows of any other word of the arm (the script groups by the row's `sampling` word), described as `vendor card: the values the model's author published were sent`, never as "no sampler fields sent". No stored row carries the label |
| `master_table.py` | refuses any row of a corpus file that is not of the protocol arm | the same refusal, which is right: such rows never belong in a corpus file |

The wrapper depends on none of it - it asks the harness that is on the machine (above).

**Two arms, and what a row says applied.** An arm is what the runner sends:

- the **primary arm**, `-Sampling unpinned` (the default): no sampler field at all. Until
  2026-12-06 it was called `vendor`; `-Sampling vendor` is still accepted and is the same run.
- the **comparison arm**, `-Sampling protocol`: temperature 0.2 pinned (llama.cpp: also
  top_p 0.9 / top_k 40), as the corpus was generated.

What applies on the primary arm depends on the model package, so the row carries a **label**,
decided per model, in its `sampling` field and in `meta.sampling`:

| label | when |
|---|---|
| `vendor_declared` | the package declares a sampler parameter: one of temperature, top_p, top_k, min_p, repeat_penalty, presence_penalty, frequency_penalty that is in force (the row gives its value with source `package`), or a sampler parameter outside those seven - Ollama: typical_p, tfs_z, repeat_last_n, mirostat, mirostat_tau, mirostat_eta; llama.cpp: any further `general.sampling.*` key of the GGUF. Those are not read back; `meta.sampler_note` names them. The thirteen Ollama names are the ones `study_table.py` calls sampler parameters |
| `engine_default` | none of that: the package declares no sampler parameter, or the engine does not apply what it declares (a declared value of the seven that is not in force does not count; when a llama.cpp server applies none of the logged values a GGUF declares, the file's further keys do not count either) - and the model has no vendor card. The engine's own defaults produced the row. Ollama's and llama.cpp's defaults differ |
| `vendor_card` | the same situation, for a model that has an entry in `bench\vendor_cards.json`: the values its author published were SENT (above) |
| `protocol` | a row of the comparison arm (`meta.sampling`; such a row has no `sampling` field) |

Why the split: the 2026-12-05 study called the unpinned arm of a package that declares nothing
"its own settings", and what ran was the engine's defaults. All these labels are rows of the one
primary arm and share its file; the values behind a label are in `meta.sampler_*` (section 6).
A v2.0 run - of either arm - does not start generating when those values cannot be established
(`SAMPLER_UNKNOWN`: `/api/show`, the Ollama version or `/props` could not be read); no row is
written then. The GGUF header stops the primary arm only: its label is decided by what the
file declares. A comparison-arm run on a file whose header cannot be read goes on - the
values come from `/props` and the row says the header was not read. A row that still says
`vendor` (written before the rename) is read as a row of the primary arm.

**The agentic suite: where the label sits depends on the harness.** Its rows are written by
the harness (`bench\v2\agentic\harness.py`), which is not part of this folder. The harness
resumes by `meta.sampling`, and its checker selects rows with the same function, both in the
harness's own words: `protocol`, and `vendor` for the arm that sends nothing. Before a run of
the primary arm starts anything, the wrapper therefore asks the harness on the machine one
question (one start of the interpreter, `python -B -c ...`, no server): does it read a row
whose `meta.sampling` is `vendor_declared` / `engine_default` as a row of its no-sampler arm?
(This is the older of the wrapper's two questions; the other - does the harness accept the
run and its isolation - is described under "Isolation" above.)

- **The harness since version 1.3 (2026-12-06, the copy on the workstation and on the GPU machine)
  answers yes** (the selftest puts the question to the real file). It gets the label as
  `meta.sampling` as well as `meta.sampling_label` (the log says `harness: reads the labels
  ...`); rows written earlier that say `vendor` are the same arm to it, and its checker scores
  them together. With this the label of finding 6 of the second external review is in
  `meta.sampling` for all five suites. Verified with the scripted mock endpoint and the
  wrapper's own question; no agentic run against a real model has been made.
- **An older harness (version 1.2 and before) answers no.** Then `meta.sampling` of its rows
  stays **`vendor`** - replacing it would make that harness run every finished cell again -
  and the label is only in **`meta.sampling_label`**. The log says `harness: does not read the
  labels ...`. This is the fallback the wrapper keeps; it is not the state of the files today.

In both cases the wrapper hands over the `sampler_*` values as text (the harness stores
`--meta` values as text) and, for each of temperature / top_p / top_k that the harness is not
told to send, `meta.temp` / `top_p` / `top_k` = **`not sent`**, in place of the harness's own
`engine default`. A field that is sent is left to the harness, which records the number: on
the comparison arm `meta.temp` is 0.2 (on llama.cpp also `top_p` 0.9, `top_k` 40).
The harness ends a pass with exit code 2 when a run failed at transport level; the wrapper
reads that as what it is (`harness pass n: k run(s) failed at transport level ...`), not as a
broken harness. `HARNESS_FAILED !!` is any other non-zero code, a 2 that added no line to the
`.errors.jsonl` file, and a harness that could not be started at all.
Next to the provenance the wrapper hands over `runner_set` and `runner_lib` (section 6); the
harness writes `meta.protocol_version` - the same word - by itself.
The harness talks to `/v1/chat/completions`. An Ollama older than 0.40.14 put temperature 1.0
and top_p 1.0 in place of an omitted field on that endpoint, whatever the package declares;
the wrapper records exactly that for such a version (`sampler_temperature` 1,
`engine-documented`, and a note), and the label is then decided without the package's
temperature and top_p.

**One results file holds one sampling arm.** `results_v2_<suite>.jsonl` is the primary arm
and nothing else. The comparison arm is a run of its own with files of its own:

| | primary arm (default) | comparison arm (`-Sampling protocol`) |
|---|---|---|
| rows | `results_v2_<suite>.jsonl` | `results_v2_<suite>_protocol.jsonl` |
| log, status | `run_v2_<suite>.log`, `status_v2_<suite>.json` | `run_v2_<suite>_protocol.log`, `status_v2_<suite>_protocol.json` |
| last log line | `ALL DONE v2_<suite> <model>` | `ALL DONE v2_<suite>_protocol <model>` |
| agentic side files | `results_v2_agentic.jsonl.errors.jsonl`, `.transcripts\` | `results_v2_agentic_protocol.jsonl.errors.jsonl`, `.transcripts\` |

The reason is on the grading side: the checkers of the four single-turn suites and
`scoring.scored_rows` do not tell the arms apart, they score a cell on the rows a file holds
for it. With both arms in one file (as the first version of `bench_v2.ps1` wrote them) a
primary-arm sample that had timed out was scored on the comparison arm's answer, and the text
checker averaged both arms. Never concatenate the two files, and grade each on its own.
`bench_v2.ps1` refuses to write into a file that already holds rows of another arm
(`MIXED_ARMS`, nothing started): move those rows into a file of their own first. The tier of
the rows is `v2_<suite>` in both files.

**One results file holds one layout.** Every v2.0 row has a sample index. A file that holds a
base row without one - of any model - is refused (`MIXED_SAMPLES`, section 6), and so is one
that holds rows of the model under a name differing only by `:latest` (`MODEL_SPELLING`).

**A failed call and a top-up - which samples a later run draws again** (asked by the owner of
the v2 aggregation; integration pass of 2026-12-07). The resume rule of every generation loop
is: a sample is done when one of its rows is an ANSWER - the call succeeded and the text is not
the runner's own `ERROR: ...` marker. The row of a failed call - the time limit of the request,
an HTTP error, a connection that broke - does not make the sample done. Nothing about that rule
is new; what it means for a top-up was written down nowhere:

- `bench_v2.ps1 -Samples 5` over a file that holds 3 samples per cell sends samples 4 and 5 of
  every cell **and every one of samples 1 to 3 whose rows so far are failed calls**. A run that
  only repeats the command with the same number of samples does the second half of that;
- the new row is appended and the `ERROR` row stays in the file. On the workstation
  `scoring.scored_rows` takes, per sample index, the first usable row (read 2026-12-07), so the
  sample is scored on the new row and the failed call no longer counts as a failed sample
  (`bench\v2\RUN_PLAN.md`, section 7, says the same of the v2 pipeline);
- a sample that ended as an answer - right, wrong, cut at the budget, empty - is never drawn
  again.

So the two kinds of bad outcome are not treated alike. A wrong answer stays. A failed call gets
another draw, and another in every later run, until one comes back as an answer. Where the
failed call was the stand's doing - a daemon that restarted, a connection that dropped - that is
the repair it was meant to be. Where it was the **time limit of the request** (600 s + B / 16,
item 9 of section 8) it is a second draw that only a slow or a looping generation gets: a
request that runs into the limit is stored as an `ERROR` row, not as an answer cut at its
budget, and the next run draws the sample again. A model some of whose generations run into the
limit is, after a top-up, scored on draws that happened to end sooner. After a top-up to k = 5 a
cell can thus hold five scored samples of which some are a second or a third draw, while the
cell of a model that only answered wrongly holds first draws throughout - and the verdicts alone
do not show the difference. Whether a row that hit the time limit should count as a finished,
failed sample is for the coordinator to decide; the runners draw again what they always drew
again.

What they do since the integration pass is say it, so that the number is in the data:

- a generation that replaces a failed call writes `meta.redrawn_after_error` into its row: the
  number of failed-call rows the sample had in the file when the run started (2 after two
  failures). The key marks a REDRAW, not a successful one: when the new call fails as well, its
  `ERROR` row carries the key too, and the next run draws the sample once more. The two
  generation loops Benchmark v2.0 runs through write it, `bench_new_model.ps1` and
  `bench_lcpp_suite.ps1` - on a corpus run through either of them too, it is the same loop;
- each run of those two writes one line into its log when its loop has ended, also when the
  number is 0: `redrawn after an error row: <n> of the <m> generation(s) of this run replace a
  sample whose earlier row was a failed call (an ERROR row): <the cells, at most 12>. ...`.
  Here m is every generation the run SENT, the ones that failed included, and n those of them
  whose sample had only failed calls before;
- the agentic suite: a failed run is a line in `<results>.errors.jsonl` (test, sample, the
  error), and the harness writes the rows. The wrapper counts when the passes have ended and
  logs the same line, with other numbers: m is the cells that GOT A ROW in this invocation (a
  run that failed again got none and is not in it), n those of them that have a line in the
  errors file. The second pass after an auto fallback counts (its cells failed in the first),
  and so does the run after an isolation failure. An agentic row carries no
  `meta.redrawn_after_error`: the fact is in the log and in the errors file.

What is not covered: `bench_new_text.ps1` and `bench_new_reason.ps1` (the corpus text and
reasoning suites on Ollama; on llama.cpp those suites run through `bench_lcpp_suite.ps1`, which
does count), the WTF runners and the retry runners follow the same resume rule and say
nothing about it; the count is per run and per file, and nothing in this folder adds it up over
runs or holds it against a model. A reader of the results has to: the rows with
`meta.redrawn_after_error`, or - for any file, older rows included - the sample indices that
have an `ERROR` row before an answer row.

Grading happens on the workstation with each suite's `checker.py` (`bench\v2\<suite>\README.md`),
one results file per call. The four single-turn checkers and `scoring.py` do not read the
`sampling` field at all (searched 2026-12-06), so the new labels change nothing for them. For
the agentic suite pass `--arm vendor` with `results_v2_agentic.jsonl`, as before: its checker
scores the `protocol` arm by default, selects rows by the harness's reading of `meta.sampling`,
and would leave every primary-arm row out (the default fits `results_v2_agentic_protocol.jsonl`).

The agentic suite runs model-written code on the GPU machine (its `run_tests` tool and the hidden
battery), under the account that starts it - in containers with `-Isolation docker`, on the
machine itself with `-Isolation none`. Read `bench\v2\agentic\README.md` and
`bench\SECURITY.md` before the first run.

## 7b. The speed measurement - `bench_speed.ps1`

**It has never run on a model.** Written on 2026-12-07; tested against mocked servers and with
`-DryRun` only. What the engines really send in the counters it reads is in section 8. The
definition described here is **`speed-2`**, of 2026-12-08 (fourth external review, 3.5). It
differs from `speed-1` in the decode test: llama.cpp is told to ignore the end-of-text token,
a repetition counts at 504 to 516 tokens that the token limit ended (`speed-1`: exactly 512,
whatever had ended the text), and the prompt names a length. No row of `speed-1` was ever
written.

```
powershell -NoProfile -ExecutionPolicy Bypass -File $HOME\bench\bench_speed.ps1 -Model <ollama tag>
powershell -NoProfile -ExecutionPolicy Bypass -File $HOME\bench\bench_speed.ps1 -Model <label> -Gguf <first shard .gguf>
```

Why (third external review, question 9): the tok/s in the quality tables is what each quality
run happened to measure - prompts of different length, answers that end where the model ends
them, a context that differs by suite, cards that differ by model. This script times three
things that are the same for every model, apart from the quality runs:

| `test_id` | what is timed | how |
|---|---|---|
| `prefill_2k` | reading a prompt of about 2,000 tokens | 1 token is generated |
| `prefill_32k` | reading a prompt of about 32,000 tokens | 1 token is generated |
| `decode_512` | generating 512 tokens, ended by the token limit | a short prompt that asks for a long neutral text |

each `-Repeats` times (3), in the order 2k, 32k, decode, and again. The figure of a test is the
**median** of its repetitions. All rates are the engine's own counters: prompt tokens per second
= `prompt_eval_count` / `prompt_eval_duration` on Ollama, `timings.prompt_n` /
`timings.prompt_ms` on llama.cpp; tokens per second = `eval_count` / `eval_duration`,
`timings.predicted_n` / `timings.predicted_ms`.

The fixed conditions, each of them recorded in every row:

- **context 40960** for all three tests, so the model is loaded once and every repetition meets
  the same server;
- **the prompts** are built by the script from a fixed word list with a fixed pseudo-random
  sequence - the same characters for every model, on every machine (`meta.prompt_sha256`; the
  selftest holds the three hashes, so a changed prompt cannot pass as the same measurement).
  "About 2,000 / 32,000 tokens" is the script's ESTIMATE, one token per word and per full stop;
  it was not checked against any tokenizer. What the engine counted is in the row
  (`prompt_tokens`) and differs from model to model;
- **no cache**: every prefill request begins with a line that is new for that request, and
  that line begins with a letter no other request of the run begins with (`A [run <id> <test>
  <repetition>]`, `B [run ...]`, in the order of the requests). Two prompts of a run therefore
  differ at their first character, and what the engine may still hold from an earlier request
  shares with the new one only what the chat template puts in front of the prompt. llama.cpp is
  also sent `"cache_prompt": false`. Ollama has no such field: the first line is the whole
  protection there, and whether it is enough has not been seen on hardware (section 8);
- **sampling**: temperature 0 is sent and nothing else - the same tokens in every repetition.
  The rows say `sampling = "speed"`: they belong to neither sampling arm of the quality runs;
- **decode**: the request asks for 512 tokens, and the measurement is of a generation that the
  token limit ended. llama.cpp is sent `"ignore_eos": true` with the decode request (not with
  the prefill requests), so that the model does not end its text before the limit; the row says
  that the field was sent (`meta.ignore_eos`), and whether the build on the GPU machine honours it is
  one of the things to see on the first run (section 8). **Ollama has no such field.** There
  the prompt is the whole protection:
  it asks for at least 2,000 words of prose on six named subjects - several times what 512
  tokens hold - and tells the model not to conclude. A model that ends its answer before 504
  tokens all the same has no decode figure on Ollama: the repetition is marked not valid with
  the reason (`... the text ended before the token limit - Ollama has no request field that
  keeps a model generating ...`), and because temperature 0 gives the same text in every
  repetition the whole set ends as `SPEED INCOMPLETE !!`, without a median and without `ALL
  DONE`. How many models that concerns is not known - none has been measured (section 8);
- **placement**: the shared logic - `-Devices auto` = the 32 GB card alone when the model plus
  the margin of a 40960-token context fits what is free on it, both cards otherwise;
  `device_overrides.json`; an explicit list taken literally. It is decided once. On Ollama the
  model is loaded first and looked at: if `auto` chose one card and layers were left on the
  CPU, the daemon is restarted on both cards before anything is timed. After that nothing is
  moved or repeated: a call that fails ends the measurement (`SPEED ABORTED`). Every row says
  where it ran: `meta.devices`, `meta.placement` (`one card` / `both cards given`),
  `meta.vram_idle`, `meta.vram_after_load`, `meta.gpu_pct`, and `meta.cards_holding_model` -
  the cards whose memory rose by a model's worth over the idle reading.

Rows go to `bench\results_speed.jsonl`, one per repetition: `tier` = `speed`, `sample` = 1..3,
`measure` (`prefill` / `decode`), `prompt_tok_s` (the measurement of a prefill row), `tok_s`
(the measurement of a decode row), `prompt_tokens`, `eval_count`, and the meta of every row of
the set plus `speed_run` (one id per invocation), `speed_set` (the name of this definition,
`speed-2`), `speed_valid` / `speed_note`, and the counters as the engine sent them. A decode
row also records `meta.decode_tokens` (the number of tokens its rate was measured over: Ollama's
`eval_count`, llama.cpp's `timings.predicted_n`), `meta.decode_stop` (the engine's word for why
the generation ended) and `meta.decode_window` (`504..516`). A
repetition is valid when the call succeeded, the counters are there, and - prefill - the engine
counted at least half the estimated tokens and fewer than the context (on llama.cpp also: it
evaluated at least 90 % of the tokens it counted), or - decode - 504 to 516 tokens were
generated AND the engine reported that the token limit ended the generation: Ollama's
`done_reason`, llama.cpp's `finish_reason` (or `stop_type`) is `length`, `max_tokens` or
`limit`. An engine may count a token more or less than it was asked for, and the rate of 511 or
513 tokens is the same measurement; a text the model ended by itself is not, however close to
512 it came, and neither is a reply whose two token counts (the reply's and the timings')
disagree, nor a llama.cpp reply that names no count of its own next to its timings (no `usage`,
or 0 there): a valid decode row says one number in `eval_count` and in `meta.decode_tokens`.
The log ends with `SPEED <model> [...]: prefill_2k median ... | prefill_32k median
... | decode_512 median ...`, giving every repetition, and with `ALL DONE speed <model>` only
when every test has its valid repetitions; otherwise `SPEED INCOMPLETE !!` and no ALL DONE. A
model that already has a complete set under the same conditions - the engine, the devices
asked for, and on Ollama the KV cache type (`-KvType`), on llama.cpp the GGUF file - is not
measured again without `-Force` (`ALREADY MEASURED`, naming those conditions, then the stored
medians and ALL DONE). Another KV cache type or another GGUF file under the same label is
another set and is measured.

**The repetitions of a test are not checked against each other.** Whether a repetition is valid
is decided from that repetition alone (above). A prefill reply that reports the full prompt
count next to almost no evaluation time - what the counters would look like if the engine had
not read the prompt again - is therefore a valid repetition, however fast. The script does not
decide that case; it says it. When the fastest valid repetition of a test is 3 times its
slowest or more, the log has one line per such test, right before the `SPEED` line (and again
when a stored set is reported under `ALREADY MEASURED`):

```
WARNING: speed spread - <test>: the fastest valid repetition (<a> tok/s) is <f> times the slowest (<b> tok/s). Nothing is decided from this: every repetition stays valid and the median is reported as computed. Look at meta.counters in the rows of speed_run <id> before the median is used
```

(for a prefill test with one more sentence before "Look at": `For a prefill test a repetition
that much faster is what the counters look like when the engine did not read the prompt again
(a cache).`) With one such repetition of three the median is one of the other two; with two it
is one of the fast ones; and three repetitions that are too fast alike raise no such line at
all. For that case the two prefill tests are compared with each other. By the medians - of the
rates, and of the prompt tokens the engine counted - the time the engine spent on each prompt
is tokens / rate; when the prompt of `prefill_32k` holds at least 4 times the tokens of the
prompt of `prefill_2k` and took less than twice its time, the log has, in the same place:

```
WARNING: speed prefill - by the medians the engine spent <t> s on the <n> prompt tokens of prefill_32k and <t> s on the <n> of prefill_2k: less than twice the time for <k> times the tokens. Nothing is decided from this: every repetition stays valid and the medians are reported as computed. An engine that reads both prompts spends several times longer on the long one; these counters are what a prompt that was not read again (a cache) looks like, or a fixed cost that outweighs the reading. Look at meta.counters in the rows of speed_run <id> before a prefill median is used
```

Nothing follows from either line: no row is marked, the median is the middle value, `ALL DONE`
is said. The numbers behind them - 3; twice the time for 4 times the tokens - are the script's
choice and were not calibrated on hardware: by how much an honest first repetition and a later
one differ on the GPU machine is not known, and with a very small model a fixed cost per request may
outweigh the reading of the short prompt. What neither line sees: a set in which every prefill
repetition is too fast by the same factor while the long prompt still takes several times
longer than the short one. The lines are in the log only, not in the rows: a reader of
`results_speed.jsonl` has to make these comparisons itself.

**Two definitions are two measurements.** The script counts only rows of its own definition
(`meta.speed_set`): a model that has a complete set under another one is measured again, none
of those rows enters a median, and the log says once that they are there (`NOTE: ... holds <n>
row(s) of <model> under another definition of the measurement (<name>) ...`; a dry run prints
the same line). A reader of the file must do the same: rows of `speed-1` and `speed-2` are never
pooled, compared or put into one column.

The medians are not rows. **Nothing on the workstation reads `results_speed.jsonl` yet**: a
reader would take, per model and placement, the latest `speed_run` of ONE definition that has a
complete set, and the median of its rows.

## 8. Not verified - check on the first real run

(A note stood here until 2026-12-07: the checker of the v2.0 long-context code suite tried up
to four code blocks. That checker - `bench\v2\longctx_code\checker.py`, not a file of this
folder - was rewritten by its owner in the pass after the third external review; what it does
now is described in that suite's README.)

Nothing ran on hardware. On the first run of each kind, look at:

1. `meta.vram_after_load` against `meta.devices` in the first rows: the memory must sit on the
   card(s) the row names. If a scheduled task respawns `ollama serve` on the GPU machine, another daemon
   may be the one answering; the rows then carry `meta.placement_warning`.
2. What `/api/ps` reports right after a real runner death, and `size_vram` against `size` for a
   fully loaded model (`meta.gpu_pct` should be 100). **This one decides whether `-Devices auto`
   is usable at all.** `gpu_pct` is `floor(100 * size_vram / size)`, and anything below 100 on
   the one card is read as "layers were left on the CPU": the run throws away that cell's
   first draw (kept in `discarded_attempts.jsonl`, the row is marked) and moves to both cards.
   If the installed Ollama reports `size_vram` a little below `size` for a model that IS fully
   on the GPU, every `-Devices auto` run of every model would do that, on its first cell. So:
   on the first run look for `AUTO-FALLBACK` in the log and for `gpu_pct` in the first rows. A
   fallback on the first cell of a small model with `gpu_pct` 97-99 is this artefact, not a
   placement problem; until the rule is corrected run with an explicit `-Devices "0,1"` or
   `-Devices 1`, which are taken literally and never fall back.
3. `meta.prompt_tokens` of the long-context cells (v2 text `l03` / `l04`, v2 `longctx_code`)
   against the context: the v2 READMEs say what to do if a prompt is larger than estimated.
4. The first `LOCK BUSY` / `status` answer: which log it names. If that is not a benchmark's
   log, add it to `-IgnoreLogs` (`..\LOCKING.md`).
5. The agentic suite on Ollama: that `OLLAMA_CONTEXT_LENGTH` (set to the largest `num_ctx` of
   the suite's `tests.json`) is honoured by the installed
   version (rows are flagged `ctx_truncated_suspect` by the harness if the conversation was cut),
   and that loading the model with an empty prompt does not make the first run reload it.
   `meta.server_ctx` in those rows is what the server was ASKED for, not a measurement. A model
   package that declares its own `PARAMETER num_ctx` takes precedence over that server setting,
   and the endpoint the harness uses cannot set it back: the wrapper then logs
   `WARNING: context - ...` and the rows carry `meta.model_num_ctx` and `meta.ctx_warning`.
   If the installed Ollama reports a `context_length` in `/api/ps`, the rows also carry it as
   `meta.ctx_loaded` (a measurement); whether it does, and that the precedence is as described,
   has not been seen on the box. The run is not stopped in either case - read the warning.
6. The agentic suite needs Python 3.10 or later on the GPU machine under the name given with `-Python`
   (default `python`). Both ways of getting that wrong are caught before anything is started,
   stopped or loaded. A name that is no command at all: `PYTHON_MISSING`. A name that resolves
   to something that is not a working Python 3.10+: the wrapper's question (section 7,
   "Isolation") is the first start of the interpreter, and it ends as `HARNESS_REFUSED the
   agentic harness does not accept this run (asked with --samples 0, exit code <n>): <the
   interpreter's own last line>` - exit code 9009 and `Python was not found; ...` for the
   Microsoft Store stub, which is what the bare name `python` is on the GPU machine (section 0), exit
   code 1 and a `SyntaxError` for a Python too old for the harness's source. No model is loaded
   and there is no `HARNESS_FAILED !!` line (the selftest shows both cases with stand-ins for
   such interpreters; neither was seen on the GPU machine). `HARNESS_FAILED !!` remains what a harness
   that breaks off DURING the run is logged as. On the GPU machine give `-Python` the path of the 3.12 or
   3.14 interpreter.
7. Long paths. The agentic harness writes its transcripts under
   `<results file>.transcripts\<model>\<task>_s<k>_<time>.json` and fails on a path longer than
   260 characters (seen on the workstation in a deep test folder: `HARNESS_FAILED !! exit code
   1`). In `~\bench` on the GPU machine that path is about 120 characters plus the model name; the
   comparison arm's is 9 longer.
8. The WTF time limit on one card: a model that now fits one card runs faster than its split
   WTF rows did; its new and old WTF tok/s are not comparable (different `meta.devices`).
9. The v2.0 time limit (600 s + budget / 16 per request, the budget being the largest
   `budget_tokens` of the suite's `tests.json`; the dry run of a suite prints the number) is a
   setting nobody has decided yet, and it can decide a verdict: a request that runs into it is
   an `ERROR` row, which `scoring.py` counts as a failed sample and which every later run of
   the same command draws again. To spend a budget of B tokens inside the limit a model must
   generate at B / (600 + B / 16) tok/s, prompt evaluation not counted - a number that moves
   with the budget, so it is not written here (for any budget it is below 16). Measured on the
   corpus (2026-12-06, 10,989 usable base rows with a speed on record): the slowest single row
   ran at 17.5 tok/s (coding), 30.6 (reasoning) and 44.5 (text), so no model measured so far is
   near the line - but those speeds depend on the placement (one card or both), and a model
   slower than the line would pass or time out depending on where `-Devices auto` put it. Look
   for `gen ERR ... timed out` in `run_v2_<suite>.log` on the first runs.
10. **The sampler record** (new on 2026-12-06; every part of it was tested against mocks only).
    On the first rows of a model compare:
    - `meta.model_params` with `ollama show <model> --parameters`: the record assumes that
      `/api/show` returns the package's `PARAMETER` lines as `name value` text, one per line.
    - `meta.sampler_*_source = engine-documented`: these values are NOT measured. They are
      Ollama's documented defaults (`docs/modelfile.mdx` and `api/types.go DefaultOptions()`,
      read on 2026-12-06 at the tags of the oldest and the newest Ollama in the corpus -
      `api/types.go` at v0.30.10 and v0.40.21, the document at v0.40.21 - and at main; the two
      changes in between were located by their commits, named in `repro_meta.ps1`). After an
      Ollama upgrade past 0.40.21 the rows carry a note saying the table was not checked for
      that version: read the two documents for the new version and extend the table in
      `repro_meta.ps1` (section 9).
    - llama.cpp: that `/props` of the installed build lists temperature, top_k, top_p, min_p
      and repeat_penalty under `default_generation_settings` (the reader looks in `.params`
      and one level up). If one is missing a v2.0 run stops with `SAMPLER_UNKNOWN` before the
      first request, and a corpus run writes `unknown` for it.
    - llama.cpp, a GGUF that declares `general.sampling.*`: whether the installed build
      applies it. The row tells: source `package` when `/props` reports the declared value,
      else source `engine` with a note that the declared value is not in force.
    - the agentic suite on Ollama: the statement about the OpenAI-compatible endpoint
      (section 7) comes from Ollama's source history, not from a measurement on the box. The
      Ollama there was 0.40.21 on 2026-12-05, a version in which omitted fields are left to the
      package.
    - a package that declares a sampler parameter outside the seven (mirostat, repeat_last_n,
      typical_p, tfs_z; a GGUF's xtc_* / penalty_last_n / sequence): the row is labelled
      `vendor_declared` on the declaration alone. Whether the installed engine still applies
      such a parameter was not read back and is not known here.
11. **Where a sampled run's rows go** (changed on 2026-12-06, mock only): the first `-Samples`
    or unpinned run of a corpus suite on the GPU machine must log `ALL DONE ... [study: ...]` and leave
    the corpus file's size unchanged. If the files of the 2026-12-05 study are still in
    `~\bench` on the GPU machine, new study rows are appended to them, and `study_table.py` then reads
    more than the two models of that study.
12. **The agentic harness's exit code.** The wrapper treats 2 as "a run failed at transport
    level" (read from the harness's source and seen in the selftest against a closed port). On
    the first real agentic run with a failed call, the log must show `harness pass n: k run(s)
    failed at transport level` and no `HARNESS_FAILED !!`.

13. **Isolation on the GPU machine** (new on 2026-12-07; the wrapper's side was tested with a stand-in
    for the harness and, for the question itself, with the real harness under `--isolation
    none`). By the coordinator's account Docker is prepared on the GPU machine and installed only after
    the owner has restarted the machine (section 7, "The owner's decision"); whether its daemon
    runs and whether the harness's image is there is not known here, and on the workstation the
    harness's own check ended with `the docker daemon does not answer`. Before the first
    agentic run, on the GPU machine: `docker version`, and `docker image inspect` of the image the
    harness names. With `-Isolation docker` the wrapper's question starts one probe container
    (the harness's `preflight`); nothing of that has been seen on a machine with a running
    daemon. An isolation that fails DURING a run (`ISOLATION FAILED !!`, section 7) has been
    produced by the selftest's stand-in only: what a real docker failure leaves in the errors
    file, and that its line carries `meta.ended_by` = `isolation_error`, is read from the
    harness's source.
14. **Vendor cards** (new on 2026-12-07, mock only; real models have an entry since
    2026-12-08 and no run has used one). On the first run in which an entry is used: that the
    log says `vendor card: ... are SENT ...` with the values of the card, and that the engine
    applies what is sent. An entry that gives one value only (`inkling-2-mini:latest`:
    temperature 1.0, read in `generation_config.json`) must show in the row as that value
    in `meta.sampler_temperature` with the source `card`, and every other value with the
    source it would have had without a card. The row records a sent value as in
    force because it was sent. For Ollama's `/api/generate` that rests on the option names
    being the names of its `PARAMETER` lines; for llama.cpp on the request fields having the
    names `/props` lists; neither was read back from a server. For the agentic suite on Ollama
    only temperature and top_p are sent (section 7) - whether its OpenAI-compatible endpoint
    would also apply top_k, min_p or a penalty could be established by one request with an
    extreme value, and the list in `repro_meta.ps1` (`BenchCardFieldsOllamaOpenAi`) extended.
15. **The speed measurement** (new on 2026-12-07, mock only; section 7b). On the first run:
    - `prompt_tokens` of the two prefill tests against "about 2,000 / 32,000": the script's
      estimate was not checked against a tokenizer. A count far above it for `prefill_32k`
      would come near the context (40960) and the row is then marked not valid;
    - the three repetitions of a prefill test against each other: a repetition several times
      faster than the others means the engine did not read the prompt again (a cache). The
      script does not decide that: a reply that reports the full prompt count next to almost
      no evaluation time is stored as a valid repetition, however fast, and only a `WARNING:
      speed spread` or `WARNING: speed prefill` line in the log points at it (section 7b). The
      numbers behind those lines were not calibrated either, so on the first run compare the
      repetitions by hand, also where no line stands. With one such
      repetition of three the median is still an honest one; with two it is not. On Ollama the
      first line of the prompt is the only protection, and what `prompt_eval_count` and
      `prompt_eval_duration` hold after a partly cached prompt has not been seen;
    - that Ollama reports `prompt_eval_duration` at all for a request that generates one token;
    - the decode test (definition `speed-2`, 2026-12-08; mock only), on both engines: what the
      reply of a generation that ran into the limit really reports. The window of 504 to 516
      tokens and the words `length`, `max_tokens`, `limit` come from the fourth review, not
      from a measurement of this script. For Ollama the external auditor looked at the
      published corpus on 2026-12-09: in ten of ten rows that ran into `num_predict` the
      engine reported `done_reason` `length` and an `eval_count` equal to the limit;
    - **the decode test on Ollama: a model that ends the text before 504 tokens** (external
      audit of 2026-12-09, finding 3.3 and answer 12). Ollama has no `ignore_eos`, and the
      prompt - an essay of at least 2,000 words - is all that keeps a model writing. Watch
      whether a model ends it earlier all the same. Such a model ends `SPEED INCOMPLETE !!`
      and has no decode figure: the measurement is then incomplete by design, and no figure
      is made from the shorter text. If a model of the pilot does so, the decode prompt is
      replaced by one that has no natural end, under a new definition name (section 9: a
      changed prompt is another definition), and every model is measured under the new one;
    - **the decode test on llama.cpp: two token counts that differ by one** (the same
      finding). That the build accepts `"ignore_eos": true` in `/v1/chat/completions`, that
      the model then generates up to the limit (a build that ignores the field, or a stop
      word of the chat template, lets it end early: the repetition is marked not valid, `...
      although ignore_eos was sent`), and that the reply says `finish_reason` `length`. And
      whether `timings.predicted_n` and `usage.completion_tokens` are one number. The script
      demands equality today: a reply in which they differ is not a valid repetition (`the
      engine gave two token counts for one generation: ...`), and neither is one that names
      no count of its own. By the auditor's account some builds of `llama-server` differ by
      one between the two fields when `ignore_eos` is sent. Nothing was changed for that.
      Read the reason in the log of the first runs: if the two counts differ by exactly one
      in repetition after repetition, the check is relaxed to a difference of at most 1; a
      single odd reply relaxes nothing;
    - llama.cpp: that the build accepts `"cache_prompt": false` in `/v1/chat/completions` and
      reports `timings.prompt_n` (tokens evaluated) next to `usage.prompt_tokens`;
    - `meta.cards_holding_model` against `meta.devices`: with both cards given, where the model
      really sat.
16. **`meta.host`** (changed in the integration pass of 2026-12-07). The rows now carry the
    name the machine gives itself, in lower case. What that is on the GPU machine has not been looked at:
    if it is not the fixed word that the earlier rows carry, the rows of this set and the rows of the corpus name one machine by
    two words. Look at `meta.host` in the first row.
17. **The annulled WTF task** (the same pass, mock only). The first WTF run with this set must
    log `ANNULLED wtf_e_evenrows - not sent: ...` and count four tasks. If the line is missing
    the `tests_wtf.json` on the GPU machine is the copy without the record (section 1), and all five
    tasks were sent. If the run ends at once with `TESTS_MISSING tests_wtf.json ...`, the file
    is not there or did not arrive whole.
18. **A rehearsal on the public set** (`-Public`; the same pass, mock only) has not been run
    on any model, on any machine. By the rule of section 1 it is not run on the GPU machine at all.
    Where it is run first, look at what says the set in a row: `meta.tests_set` = `public` in a
    row of a single-turn suite; `meta.instance_set` = `public` in an agentic row, which has no
    `meta.tests_set` (section 7, "Instance sets"). And that the aggregation programs take the
    file with `--public --results` - they belong to another area and were not run from here.
19. **The count of redrawn samples** (the same pass, mock only). After the first top-up, or
    the first repeated command, hold the line `redrawn after an error row: <n> of the <m> ...`
    against the `ERROR` rows of the file: n is the number of sample indices of that model that
    had only failed calls before the run and were sent in it (a single-turn suite; the agentic
    wrapper counts the cells that got a row - section 7).
20. **`TESTS_NO_SEED`** (the repair of section 16, mock only). The `tests.json` files that go to
    the GPU machine must be the workstation's of 2026-12-07 or later - they carry a seed entry. A dry run
    of each suite shows it without touching anything: `bench_v2.ps1 -Suite <suite> -Model <tag>
    -DryRun` (add `-Isolation docker` for the agentic one) must not begin with `DRYRUN
    TESTS_NO_SEED`.

## 9. Maintaining this set

- **This folder is the source; `bench\` is a copy of it.** Change a file here, run both
  selftests, regenerate `SHA256SUMS.txt` (one line per file: `<sha256>  <name>`, for every
  `*.ps1`, `device_overrides.json`, `vendor_cards.json` and `tools\make_reason.py`), copy the changed files to
  `bench\`, and run `python -B selftest_runner_deploy.py` there: it exits 1 and names every
  file that is missing or differs - in `bench\`, or in this folder against the list.
  `python -B selftest_runner_deploy.py --selftest` shows on scratch copies that it does.
  Regenerating the list makes every receipt `DEPLOYED_<host>.json` stale - it records the hash
  of the list it was written for. Do not rewrite a receipt: keep the list it was written for
  next to it (`SHA256SUMS_deployed_<host>_<date>.txt`) and add a `stale` block that names that
  file, or bring the `why` of the block that is there up to date. The script then names the
  files that differ. Section 0 does not say what a machine holds: that is the receipt's to
  say. What section 0 does carry is the dated record of the selftests of the set as it is;
  replace that paragraph after the runs, never before them.
- `bench_new_reason.ps1` is not written by hand: it is `bench_new_text.ps1` with a fixed list of
  replacements, applied by `tools\make_reason.py` (`python tools\make_reason.py bench_new_text.ps1
  bench_new_reason.ps1`; every replacement must hit exactly once or the script stops). Change the
  text runner, then regenerate.
- **The speed definition has a name** (`$SpeedSet` in `bench_speed.ps1`). Its prompts, context,
  token counts, the decode window and the stop words are the definition: change one of them and
  the name changes, because rows of two definitions are never pooled. The selftest holds the
  hashes of the three prompts.
- **`vendor_cards.json` is data, and the selftest names no model when it reads the shipped
  file** - neither one that must have an entry nor one that must have none. (Until the repair
  of 2026-12-08 one check required that `qwen4:latest` has none; an entry for a model whose
  package declares a sampler is allowed and simply not used.) The selftest checks the shape of
  the file (one example entry; every other entry with an https address, a day, a note and a
  value), that the library finds every entry under each of its names with the address and the
  numbers the file gives, and that the example entry is found under its own name alone. The
  scenarios that need a card write their own file into the stand; none reads the shipped one.
  Section 7 says what may be entered. Two selftests of other folders hold documents to the
  file: `bench\selftest_aggregate.py` requires the words "no real model has an entry" in
  section 2.13 of `METHODOLOGY.md` exactly while the file has no entry for a real model, and
  `bench\v2\selftest_aggregate_v2.py` requires that `v2\RUN_PLAN.md` names every real entry
  as the name in backticks followed by its values in brackets. A new entry therefore turns
  that selftest red until the plan names it.
- All 21 files are pure ASCII with LF line endings (Windows PowerShell 5.1 reads a BOM-less file
  as ANSI). The selftests check it for the sixteen scripts they test - every `*.ps1` of the
  set but the two selftests (the "parse" scenario of each) - and for `vendor_cards.json`; for
  the two selftests themselves, `device_overrides.json` and `tools\make_reason.py` nothing
  checks it but the hash.
- After any change run both selftests. `-RunnerDir <folder>` tests the copies in another folder;
  the runners as they were before a change must fail the scenarios written for it (measured for
  the changes of section 11: the set as it was before them fails 103 checks of
  `selftest_runners.ps1` and 34 of `selftest_aux_runners.ps1`; for the changes of section 12:
  the set as it was before them fails 135 of the 1729 checks of `selftest_runners.ps1`
  that ran against it and 24 of the 729 of `selftest_aux_runners.ps1`; for the changes of
  section 13: the set as it was before them fails 122 of the 1749 checks of `selftest_runners.ps1` that ran against it - a lower bound, a scenario stops at its first exception - and 39 of the 771 of `selftest_aux_runners.ps1`; for the changes of
  section 14: the set as it was before them fails 139 of the 2192 checks of `selftest_runners.ps1` that ran against it and 24 of the 789 of `selftest_aux_runners.ps1`; for its second step: the set as it stood after the first step fails 5 of the 2215 checks of `selftest_runners.ps1` that ran against it - a lower bound, the scenario with the suite numbers stops at its first exception; for the changes of section 15: the set as it was before them fails 84 of the 2276 checks of `selftest_runners.ps1` that ran against it - a lower bound again, a scenario stops at its first exception - and 60 of the 853 of `selftest_aux_runners.ps1`; for the changes of section 16: the set as it was before them fails 43 of the 2432 checks of `selftest_runners.ps1` that ran against it and 17 of the 874 of `selftest_aux_runners.ps1` - a lower bound there, one scenario stops at its first exception; for the changes of section 17: the set as it was before them fails 36 of the 212 checks of the scenarios that pass changed in `selftest_runners.ps1` (`-Only "bench_speed|^parse: |^lib: vendor cards"`), all 36 on `bench_speed.ps1`; the set as it stood before the repair of that pass fails 4 of the 212).
- **One library version for the whole set.** When `repro_meta.ps1` gets a function a runner
  calls, raise `ReproMetaVersion` and the number every runner asks for (one line each, the same
  in all twelve scripts that load the library), and add the old number to the libraries the
  selftests put next to the runners.
- **A new log line must not hold the words `ALL DONE`** unless it is the line that ends a
  finished run (or says `NOT signalling ALL DONE`): a poller waits for those words. Two lines
  written in the integration pass did at first - the announcement of a rehearsal even spelled
  out the done line of its run - and the selftest now counts the lines of a rehearsal's log that
  hold them.
- **A row made by hand for a selftest of `bench_v2.ps1` needs `meta.tests_seed`**, as every row
  the set writes into a v2 results file has it: without it the run is stopped as `MIXED_SETS`
  before the check the row was made for is reached. And a tests file made by hand needs a
  `seed` entry in its header, or the run is stopped as `TESTS_NO_SEED` before anything else.
- **A function that reads what a Python program also reads is tested against that program.**
  PowerShell finds a property whatever its case, `$( ... )` turns a list of one element into
  that element, and .NET's `Trim()` is not Python's `strip()`: each of the three made
  `Get-BenchAnnulment` read an input otherwise than `master_table.annulment()` does (section
  16). And `-match` ignores case: the first check written for the repair failed a correct log
  because it looked for `TESTS_` and found the file name `tests_wtf.json` (use `-cmatch` where
  the case is the point). The selftest now puts its inputs to the Python function itself; do
  the same for the next reader of a hand-written field.
- **A runner must not depend on who starts it.** A statement that fails with a terminating
  error (`ConvertFrom-Json` on a text that is not JSON) goes on to the next line when the
  script is started plainly, and ends the script when the caller catches errors - as the
  selftests do. Catch such a read where it is made and say what was wrong in the log.
- **A number of a v2 suite does not belong in a script of this folder** (section 7). The
  selftest's own fixtures carry such numbers; the scripts must not.
- **The stamp** is written in one place, `Add-BenchStamp` in `repro_meta.ps1`. A new runner
  calls it (or passes `-ProtocolVersion $script:BenchRunnerSet` to `Repro-Meta`); it never
  writes a literal into `meta.protocol_version`, and never anything that names the scoring
  rules. The selftests search every script for both.
- The selftests hold no stop-watch limit (they are run on shared machines): where a check is
  about speed it measures CPU time, and where it was "answered within 12 s" it now reads the
  answer, which already tells the two outcomes apart.
- **The table of Ollama's documented defaults** is in `repro_meta.ps1` ("sampler settings that
  applied"), with the documents and commits it was taken from. It has two version-dependent
  entries today (repeat_penalty, and what the OpenAI-compatible endpoint did with omitted
  fields) and one "checked up to" version. When Ollama on the GPU machine is upgraded past it: read the
  two documents at the new tag, add an entry if a default changed, raise the "checked up to"
  version, add a case to "lib: Ollama's documented defaults by version" in `selftest_runners.ps1`.

## 10. What the repair after the first review changed (2026-12-06, morning)

The review of the integration pass found one blocking defect and listed smaller ones. Changed:

1. **Sampling arms in separate files (blocking).** `bench_v2.ps1 -Sampling protocol` appended
   the comparison arm to `results_v2_<suite>.jsonl`, and this document said that was fine. It
   is not: see section 7. The comparison arm now has its own results file, log, status file
   and `ALL DONE` word, and a file holding rows of another arm is refused (`MIXED_ARMS`).
2. `bench_v2.ps1 -Suite agentic`: an interpreter name that is no command is refused before the
   stand is touched (`PYTHON_MISSING`; it used to end as "harness pass 1 ended, exit code 0"
   and, with earlier rows in the file, `ALL DONE`); a harness call that raises is
   `HARNESS_FAILED !!`. The context note of section 8.5 (`model_num_ctx`, `ctx_loaded`,
   `ctx_warning`) is new.
3. `repro_meta.ps1`: the llama.cpp runners now write `meta.answer_field` when the stored text
   is, or starts with, the server's `reasoning_content` (only the Ollama runners said so).
4. Selftests: the v2 fixtures hold a prompt with a euro sign, an e-acute and an em dash, and the
   posted body must be pure ASCII (removing the escaping from the runners used to leave the
   selftest green); the checks named in section 9 lost their stop-watch limits.
5. This document (sections 4 to 8) and `..\LOCKING.md` (the table of how long a runner can be
   silent; owner labels of the comparison arm).

## 11. What the second external review changed (2026-12-06, later the same day)

The external reviewer read the methodology and the code and listed findings; four of them
concern this folder.

1. **Finding 2 - documented as in force, not deployed.** The set was in this folder only; the
   scripts in `bench\` were the old ones and `bench_v2.ps1` was not there. The set is now
   copied to `bench\` on the workstation, and `bench\selftest_runner_deploy.py` fails when the
   two differ (section 0, section 9). (When this was written the GPU machine was not deployed; it was,
   later the same day - section 0.)
2. **Finding 6 / suggestion 3 - "vendor" named engine defaults.** The arm that sends no sampler
   field is `unpinned`; its rows are labelled `vendor_declared` or `engine_default` by what
   applied; every row records the five sampler values in force with their source; a field
   that was not sent says `not sent` (sections 6 and 7). `repro_meta.ps1` became file
   version 5 with this (it is version 6 now, section 12).
3. **Finding 4 - a sampled run next to stored rows.** A results file holds one layout; a run
   that would mix them is refused (`MIXED_SAMPLES`, section 6). In all base and WTF runners
   and in `bench_v2.ps1`.
4. **Finding 7, third item - eval_count 0 for a reply the engine cut.** Such rows store null
   (section 6); in every runner, through the one row writer. The WTF runners' `EMPTY ANSWER !!`
   line follows `scoring.py` as it is now: a cell is called empty when its answer rows hold no
   text; text next to a token count of 0 is an (aborted) answer, not an empty one.

Files changed by it: `repro_meta.ps1`, `bench_new_model.ps1`, `bench_new_text.ps1`,
`bench_new_reason.ps1` (regenerated), `bench_lcpp_suite.ps1`, `bench_v2.ps1`, `bench_wtf.ps1`,
`bench_lcpp_wtf.ps1` (the layout check), the four retry runners (they require library
version 5; nothing else), `tools\make_reason.py` (one replacement), both selftests, this
document, `SHA256SUMS.txt`. `bench_lock.ps1`, `driver_drain.ps1`, `retrunc_minicpm.ps1` and
`device_overrides.json` are unchanged.

## 12. What the repair after the review of that pass changed (2026-12-06, afternoon)

An independent review of section 11's changes found three blocking defects and listed smaller
points. `repro_meta.ps1` is file version 6; every runner refuses versions 1 to 5.

1. **Agentic rows (finding 6 was not closed for the fifth suite).** A new agentic row would
   have said `meta.temp` = `engine default` next to `sampler_temperature` 1 / `package`. The
   wrapper now hands over `temp` / `top_p` / `top_k` = `not sent` for every field the harness
   is not told to send, and asks the harness whether it reads the labels; `meta.sampling`
   carries the label when it does (section 7). With the harness as it was then, `meta.sampling` of
   agentic rows was still `vendor` - that part needed a change in `v2\agentic\harness.py`,
   which is not in this folder (made later the same day: harness 1.3 reads the labels). The selftest now also runs the REAL harness with the wrapper's
   arguments; that showed a second defect of the wrapper, fixed with it: the harness ends a
   pass with exit code 2 when a run failed at transport level, and the wrapper took that for a
   harness that broke off (`HARNESS_FAILED !!`, and no `ALL DONE` short of a full set of rows).
2. **The one-layout check was narrower than this document and its own message said.** It
   looked at the rows of one model and arm in the cells of the run, so
   `bench_new_model.ps1 -Model <a new model> -Samples 3` was let into a corpus file full of
   plain rows, and `master_table.py` refuses a corpus file that holds a sample index. Now a
   run that writes a sample index never goes to a corpus file (it goes to the study file;
   `-ResultsFile <corpus file>` is `BAD_ARGS`), the unpinned arm always writes a sample index,
   and the check is the file's: a base row of the other layout from any model stops the run
   (section 6).
3. **A false sentence in section 0** ("every row ... of the 2026-12-05 study was written by
   the old runners") is corrected: the study's rows were written by its own driver.
4. Smaller points: `MODEL_SPELLING` (section 6); the label counts every sampler parameter a
   package can declare and the row names those outside the seven, and a declared seed
   (section 7); the row writer decides "cut short" from the row itself (section 6);
   `tools\make_reason.py` is in the copy list, so the hash check of section 4a can pass, and
   has LF line endings like the rest; the wording of sections 0, 7 and 9 named in the review.
5. Found while testing: `selftest_aux_runners.ps1` left a `Microsoft\Windows\PowerShell\`
   folder in whatever folder it was started from (section 4c). It no longer does, and checks
   that it does not.

Files changed by it: `repro_meta.ps1`, `bench_new_model.ps1`, `bench_new_text.ps1`,
`bench_new_reason.ps1` (regenerated), `bench_lcpp_suite.ps1`, `bench_v2.ps1`, `bench_wtf.ps1`,
`bench_lcpp_wtf.ps1`, the four retry runners (they require library version 6; nothing else),
`tools\make_reason.py` (one replacement; line endings), both selftests
(`selftest_runners.ps1`: 1765 checks, `selftest_aux_runners.ps1`: 729), this document,
`SHA256SUMS.txt`. `bench_lock.ps1`, `driver_drain.ps1`, `retrunc_minicpm.ps1` and
`device_overrides.json` are unchanged.

## 13. What the third external review changed (2026-12-07)

The reviewer's third report confirmed the earlier repairs, listed eight remaining defects and
answered eighteen open questions. Five of its points concern this folder. `repro_meta.ps1` is
file version 7; every runner refuses versions 1 to 6.

1. **Finding 3 - what a row is stamped with.** `meta.protocol_version` was written as if it
   were the version of the scoring rules and logged as `protocol=v2`. It is the name of the
   runner set: section 6 says what the row now carries (`meta.runner_set`, `meta.runner_lib`,
   and the old key with the same word) and that no script knows or writes the version of the
   scoring rules. Three runners that wrote the literal `"v2"` by themselves now take the stamp
   from the one place where it is defined; the log lines and headers that said "protocol v2"
   were reworded.
2. **Question 6a - vendor cards.** New file `vendor_cards.json`, a third label `vendor_card`
   and a third source `card`: section 7. In the three Ollama base runners, the llama.cpp base
   runner and the agentic wrapper.
3. **Question 9 - the speed measurement.** New script `bench_speed.ps1`: section 7b. It has
   never run on a model.
4. **Question 14 - isolation of the agentic suite, the wrapper's side.** `bench_v2.ps1 -Suite
   agentic` needs `-Isolation docker | wsl | none`, `none` needs `-AcceptNoIsolation`, and the
   harness is asked before the stand is touched: section 7.
5. **Questions 15 and 16 - the wrapper follows the suites.** No number of a suite is written
   into the script; the number of samples per cell comes from the suite file when it names
   one: section 7. The rows of the single-turn suites record which task sets they belong to as
   the file says it (`meta.benchmark`, `meta.tests_set`).

Also changed: `selftest_runner_deploy.py` (in `bench\`, not a file of the set) says what a
deployment receipt describes, because after this pass the receipt of 2026-12-06 no longer
describes the staged files (section 0); the selftests' stand-in for the agentic harness refuses
a run without `--isolation`, as the real harness does since version 1.4.

Files changed by it: the 17 named in section 0; new: `bench_speed.ps1`, `vendor_cards.json`.
`bench_lock.ps1` and `device_overrides.json` are unchanged. (`repro_meta.ps1` is file version 8
since the repair of the same day, section 14, and file version 9 since the integration pass of
that evening, section 15.)

## 14. What the repair after the review of that pass changed (2026-12-07, later the same day)

An independent review of section 13's changes found three blocking defects and listed smaller
points. `repro_meta.ps1` is file version 8; every runner refuses versions 1 to 7. (That was the
state after this repair; since the integration pass of the same evening it is file version 9,
section 15.)

1. **Vendor cards: two sampler settings in one cell (blocking).** A run never compared the
   label it was about to write with the rows the model already had: an entry added after a
   first run put `engine_default` and `vendor_card` samples into one cell (or, with every cell
   done, changed nothing while the log said the card's values were being sent); an entry
   removed or edited did the same the other way round. Now: `MIXED_LABELS`, section 7, "An
   entry is added, changed or removed". In the three Ollama base runners, the llama.cpp base
   runner and the agentic wrapper; the rule also catches a package that changed between two
   runs, which has nothing to do with the card file.
2. **A false sentence in section 8, item 6 (blocking).** It said an interpreter that is not a
   working Python is noticed only after the model was loaded. Since the wrapper puts its
   question before the stand is touched that is where it is noticed; the item is rewritten and
   the two cases are in the selftest. No script changed for this.
3. **"The log and the dry run say which of the three it was" (blocking).** For the four
   single-turn suites only the dry run said where the number of samples came from. A run now
   writes that line into its log, with the file the budgets come from and the time limit; and a
   `samples_per_cell` the suite file names that cannot be taken (0, 99, 2.5, a word) is refused
   (`TESTS_BAD_SAMPLES`) - it used to be run with the script's 3 and reported as "the file
   names no samples_per_cell".
4. Smaller points, from the review's notes:
   - the question put to the harness carries every `--meta` key the run hands over, not the
     stamp alone (section 7), so a key the harness refuses is refused before a model is loaded;
   - an argument that holds a blank and ends with a backslash no longer swallows the arguments
     after it (section 7);
   - `bench_speed.ps1`: "already measured" also compares the KV cache type (Ollama) and the
     GGUF file (llama.cpp); the first line of a prefill prompt begins with a letter of its own
     (section 7b). The selftest's three rates of a test are no longer symmetric about their
     middle one: with the old ones a script that reported the mean passed every check on "the
     median";
   - `vendor_cards.json`: a `date` in the right shape that is no day (`2026-13-45`) is refused;
     a value written as a JSON date is refused in words, without a cast error on the error
     stream;
   - wording of section 0 (which library versions the selftests put next to which runner; the
     harness version).
   Not done, and why: a check that marks a prefill repetition "several times faster than the
   others" as NOT VALID (section 8, item 15). What factor separates a cache hit from an honest
   spread between a first and a later repetition is not known without one measurement on
   hardware, and a wrong factor would withhold `ALL DONE` from an honest set. What the second
   step (below) did in its place: the log says it, and nothing is decided from it.

Files changed by it, 16 of the 21: `repro_meta.ps1`; the twelve scripts that ask for the
library version (`bench_new_model.ps1`, `bench_new_text.ps1`, `bench_new_reason.ps1`,
`bench_lcpp_suite.ps1`, `bench_v2.ps1`, `bench_speed.ps1` - these six also in what they do -
and `bench_wtf.ps1`, `bench_lcpp_wtf.ps1`, `retrunc_coding.ps1`, `retrunc_lcpp.ps1`,
`retrunc_lcpp_coding.ps1`, `runbench_retrunc.ps1`, in that one number only); both selftests
(`selftest_runners.ps1`: 2236 checks on the workstation after this first step,
`selftest_aux_runners.ps1`: 789); `vendor_cards.json` (its comment only: what an entry does to a model that already
has rows - the one entry, the example, is as it was). Also this document, `SHA256SUMS.txt`,
and `..\LOCKING.md`. `bench_lock.ps1`, `device_overrides.json`, `driver_drain.ps1`,
`retrunc_minicpm.ps1` and `tools\make_reason.py` are unchanged (`bench_new_reason.ps1` is still what that tool makes of
`bench_new_text.ps1`). Against the set on the GPU machine the lists of section 0 are the same as before the repair.
Both selftests pass on the workstation from the staged folder and from `bench\`, the scenario
with the real agentic harness included.

**Second step, the same day (evening).** Before the repair was reported it was checked again.
Both selftests and `selftest_runner_deploy.py` were run again from `bench\` - the files of the
other areas had changed in the eight hours between (the agentic harness still said 1.5) - and
passed as they were. Then the reviewer's own probe scenarios, the ones that had shown the
defects, were run against the repaired set. They no longer show what they were written for:
the vendor-card cases (an entry added to a partly and to a fully generated model, removed,
edited; the llama.cpp runner) end in `MIXED_LABELS` with one label and one set of values per
cell; the two interpreters that are no working Python end in `HARNESS_REFUSED` with nothing
started; no run hands the harness a `--meta` key its question had not carried; `-KvType f16`
after a `q8_0` set is measured; two prompts of a speed run share no first character. One case of
those probes ended in a PowerShell error, as it had during the review, where it was not listed:
a suite file in which the `budget_tokens` of a test is text. What this step changed:

- `bench_v2.ps1`: a `budget_tokens` / `num_ctx` that is there but is not a whole number above
  0 counts as none - `TESTS_INCOMPLETE`, nothing started (section 7). Before, the value was cast
  as it stood. Text gave a PowerShell cast error: started plainly, the script wrote the error
  and still ended in `TESTS_INCOMPLETE` (seen with a dry run in a scratch folder); started by a
  caller that catches errors - the selftest is one - it ended at the error, without that line.
  A fraction was rounded and `true` became a budget of 1 token, and those two went on to the
  generation loop. No real suite file holds such a value (the five `tests.json` were read on
  2026-12-07: whole numbers throughout);
- `bench_speed.ps1`: the lines `WARNING: speed spread - ...` and `WARNING: speed prefill - ...`
  (section 7b) - the review's note on a prefill repetition that is too fast to be one. The
  first compares the repetitions of one test; the second was added because the review's own
  probe for that note - every prefill request answered with the full prompt count and 1 ms -
  has no repetition that differs from the others. They are log lines; no row, no median and no
  `ALL DONE` depends on them;
- `selftest_runners.ps1`: the checks for both.

Files changed by the second step, 3 of the 21: `bench_v2.ps1`, `bench_speed.ps1`,
`selftest_runners.ps1` (2252 checks on the workstation from `bench\`;
`selftest_aux_runners.ps1` is unchanged). Also this document and `SHA256SUMS.txt`.
`repro_meta.ps1` is unchanged: the library stays file version 8. Against the set on the GPU machine the
lists of section 0 are the same as before. Both selftests pass on the workstation from the
staged folder and from `bench\`, the scenario with the real agentic harness included.

## 15. What the integration pass changed (2026-12-07, evening)

The eight areas that worked on the third external review each ended with a list of changes they
needed in files of other areas, and the coordinator decided the points they had left open. This
pass applied what fell to the runners. `repro_meta.ps1` is file version 9; every runner refuses
versions 1 to 8.

1. **An annulled WTF task is not sent** (asked by the owner of the coding grader; decided by the
   coordinator). `bench_wtf.ps1` and `bench_lcpp_wtf.ps1` read the `annulled` record of
   `tests_wtf.json` by the rule `master_table.py` applies, leave the task out and say so in
   the log: section 6. Until then both scripts sent every task of the file, an annulled one
   included. (As this pass left it the reading was NOT that rule in three kinds of input; the
   repair of section 16 made it so.)
2. **An isolation failure of the agentic harness is not a runner death** (asked by the owner of
   the agentic suite). An error row with `meta.ended_by` = `isolation_error` is not tested
   against the runner-death pattern, restarts nothing, starts no second pass, and is logged as
   `ISOLATION FAILED !!`; with cells missing the run does not say `ALL DONE`: section 7, "When
   the isolation fails during a run".
3. **A rehearsal on the public instance set** (asked by the owner of the v2 coding suites):
   `bench_v2.ps1 -Public` reads `tests_public.json` and writes to files whose names say what
   they are. With it came two checks that nothing made before: `TESTS_WRONG_SET`, and
   `MIXED_SETS` - one results file holds one instance set (single-turn suites; the agentic
   harness had its own). Section 7, "Instance sets"; section 1 says what goes to the GPU machine
   and what never does, and that `tests.json` itself holds the expected answers.
4. **What a failed call means for a top-up, and the count of it** (asked by the owner of the v2
   aggregation): section 7, "A failed call and a top-up". `Get-BenchResume` reports the
   failed-call rows of a cell; `bench_new_model.ps1`, `bench_lcpp_suite.ps1` and the agentic
   wrapper log one line per run, and a single-turn row that replaces a failed call says so
   (`meta.redrawn_after_error`). WHICH samples a run draws again is unchanged.
5. **The host a row names is the machine's own name** (section 6). A literal, one fixed word, stood
   in the agentic wrapper's hand-over - the point the previous pass had listed as not done - and,
   the same literal, in the two functions of the library that build the meta of every other row
   of the set; all of them now ask the machine.
6. The owner's decision of 2026-12-07 on Docker for the GPU machine, and how far the
   preparation has got by the coordinator's account, are written down (section 7). No script
   changed for it, and none enforces it.

Found by the new selftests before anything was copied, and corrected:

- `"annulled": []` was read as "not annulled". The error text was made by piping the value into
  `ConvertTo-Json`, an empty list pipes nothing, and an empty error text read as "no error" - the
  task would have been sent. The text is built without the pipe and is never empty;
- two new log lines held the words `ALL DONE`: the line of a WTF run with nothing to send, and
  the announcement of a rehearsal, which spelled out the done line of its own run (section 9).

Not done, and why:

- nothing changes WHICH samples are drawn again, and a row that hit the time limit does not
  count as a finished sample: the coordinator asked for the statement and the count, and the
  rule is the coordinator's to change (section 7);
- `bench_new_text.ps1`, `bench_new_reason.ps1`, the WTF and the retry runners do not count
  redrawn samples. Benchmark v2.0 does not run through them;
- no script refuses `-Isolation none` on the GPU machine: the decision names a machine, and the scripts
  do not know which machine they are on beyond the name they now write into `meta.host`;
- nothing strips the expected answers out of a `tests.json` for the copy to the GPU machine (section 1).

Files changed by it, 15 of the 21: `repro_meta.ps1`; the twelve scripts that ask for the
library version - `bench_wtf.ps1`, `bench_lcpp_wtf.ps1`, `bench_v2.ps1`, `bench_new_model.ps1`
and `bench_lcpp_suite.ps1` also in what they do, `bench_new_text.ps1`, `bench_new_reason.ps1`,
`bench_speed.ps1`, `retrunc_coding.ps1`, `retrunc_lcpp.ps1`, `retrunc_lcpp_coding.ps1` and
`runbench_retrunc.ps1` in that one number only (`bench_new_reason.ps1` is still what
`tools\make_reason.py` makes of `bench_new_text.ps1`); both selftests (`selftest_runners.ps1`:
2358 checks on the workstation from `bench\`, `selftest_aux_runners.ps1`:
853). In `selftest_runners.ps1` two rows that an older scenario makes by hand got
`meta.tests_seed` (section 9), the sandbox gives its machine a name of its own, and the
scenario with an older library puts version 8 there instead of 7. Also this document,
`SHA256SUMS.txt` and `..\LOCKING.md`. `bench_lock.ps1`, `device_overrides.json`,
`driver_drain.ps1`, `retrunc_minicpm.ps1`, `tools\make_reason.py` and `vendor_cards.json` are
unchanged. Against the set on the GPU machine the lists of section 0 are the same as before. Both
selftests pass on the workstation from the staged folder and from `bench\`, the scenario with the real agentic harness included (the harness said 1.6 when they ran: it reads the labels, and it takes a vendor card's values under the label `vendor_card`).

## 16. What the repair after the review of the integration pass changed (2026-12-07, late evening)

The review of the integration pass ran both selftests from `bench\` (all checks passed) and then
put inputs to the new code that those selftests did not try. Six findings were blocking - three
in code, three in this document. `repro_meta.ps1` stays file version 9: the file of the
integration pass was copied to no machine but the workstation, where no runner can start
(section 0), so no copy of the unrepaired version 9 is in use anywhere.

1. **The annulled record was not read by `master_table.py`'s rule (blocking).** Four places
   said it was. `Get-BenchAnnulment` found the three names whatever their case and took the
   values through a subexpression, which turns a list of one element into that element. So a
   field spelled `"Annulled"` annulled a task the table counts - the runner never sent it and
   logged that the aggregation counts it nowhere; `"Reason"` in place of `"reason"`, and a
   reason or a date that is a list of one text, were read as annulled where the table refuses
   the file; and `{"Date": 5, "reason": ...}` was refused where the table annuls. The names are
   now taken in their exact case and the values as they stand, and "blank" is Python's
   (section 6). The claim is tested against `annulment()` itself: 56 inputs,
   52 read alike, and the 4 on which Windows PowerShell 5.1 cannot follow Python are
   named in section 6 - the runner stops on each. The sentence "master_table.py refuses the
   same file" is gone from the text of `TESTS_BAD_ANNULLED`: for a text written
   `"\/Date(<n>)\/"` it is not true.
2. **`MIXED_SETS` could be passed by a missing key (blocking).** With a tests file that named no
   seed entry the comparison returned at once: a run went into a results file that held rows of
   another instance set (seen by the reviewer: 3 rows of `live`, then 3 rows without
   `meta.tests_seed`, and `ALL DONE`). Such a tests file is now refused before anything is
   started - `TESTS_NO_SEED`, all five suites, both engines, a dry run, a rehearsal (section 7).
3. **A WTF run without a usable tests file gave a false reason (blocking).** `tests_wtf.json`
   not there, cut off in a copy, or without a task: the run stopped, and logged `NOTHING TO
   SEND: every task of tests_wtf.json is annulled`. It now logs `TESTS_MISSING tests_wtf.json
   ...` and says which of the two it is - not there, or not readable / no task; `NOTHING TO
   SEND` is left for a file whose tasks are all annulled (section 6). Found while the test for
   it was written: under a caller that catches errors - the selftests are one - the read of a
   file that is not JSON ended the script before it had written any line to its log. Both WTF
   runners now catch that read themselves (section 9).
4. **What an agentic row of a rehearsal says about its set (blocking, this document and the
   header of `bench_v2.ps1`).** Both said every v2 row carries `meta.tests_set` and
   `meta.tests_file` and keeps the tier `v2_<suite>`. An agentic row is written by the harness:
   `meta.instance_set`, `meta.tests_seed`, `meta.instance`, tier `agentic` - and neither of
   those two keys. Section 7 and item 18 of section 8 now say it per kind of row.
5. **Section 0 contradicted itself (blocking).** "None of these ... writes a row" stood over a
   list whose fourth entry is a complete WTF run that writes five. The lead now says three
   refusals and one run.
6. **Three rows of the table "Who else has to know the word `vendor_card`" described files as
   they no longer were (blocking)**, one of them (`v2\aggregate.py`: "does not itself stop a
   file ...") without saying so. The rows for `harness.py`, `study_table.py` and `aggregate.py`
   were written again from the files, and the paragraph that called the table out of date is
   gone.

Smaller points of the same review, changed:

- "everything a rehearsal leaves behind has a name of its own" was too wide: the shared
  `discarded_attempts.jsonl` and the server logs keep theirs. Section 7 and the header of
  `bench_v2.ps1` now say rows, log, status file and done line;
- the count of redrawn samples: section 7 says what m and n are in a single-turn loop and in
  the agentic wrapper - they are not the same - and that `meta.redrawn_after_error` marks a
  redraw, not a successful one;
- "not covered: `bench_new_text.ps1` and `bench_new_reason.ps1`" lacked "on Ollama": on
  llama.cpp those suites run through `bench_lcpp_suite.ps1`, which counts;
- `bench_v2.ps1` read the results file twice before a single-turn run, once per question
  (another arm? another instance set?). It reads it once now (`Find-OtherRows`); what is
  reported, and in which order, is unchanged, and a check holds that.

Not changed, and still open (none of them a finding of that review):

- a rehearsal has no machine today (section 7); the Docker-only decision for the GPU machine is written
  down and not enforced; `tests.json` itself carries the expected answers of the live set
  (section 1); a row that hit the time limit is still drawn again by every later run; what
  the GPU machine calls itself is not known until the first row (section 8, item 16);
- the second half of what the owner of the coding grader asked - a separator between
  `reasoning_content` and `content` in the llama.cpp rows, and a mark on an Ollama row whose
  `.thinking` was not empty next to a `.response` that was not empty either - is not done: it
  changes what the published-table runners store and needs a key the graders agree to read.

Files changed by it, 6 of the 21: `repro_meta.ps1`, `bench_wtf.ps1`, `bench_lcpp_wtf.ps1`,
`bench_v2.ps1`, `selftest_runners.ps1` (2506 checks on the workstation from `bench\`, where
`master_table.py` and the real agentic harness are at hand; 2432 in a folder that has neither
next to it) and `selftest_aux_runners.ps1` (897). No check that existed was changed or
removed; the new ones are four scenarios named "... (review of the integration pass)". Also
this document, `SHA256SUMS.txt` and `..\LOCKING.md`. The other fifteen files are unchanged, and
`bench_new_reason.ps1` is still what `tools\make_reason.py` makes of `bench_new_text.ps1`.
Against the set on the GPU machine the lists of section 0 are the same as before. Both selftests pass on
the workstation from the staged folder and from `bench\`.

## 17. What the pass after the fourth external review changed (2026-12-08)

The review (`audit_report_v3_2026-12-08.md`, section 3.5 and checklist B.5) found the decode
test of the speed measurement fragile and the file of vendor cards empty. Three of the 21 files
changed; the library and every runner that writes quality rows are as they were.

1. **`bench_speed.ps1`: the definition is `speed-2`** (section 7b). The decode request to
   llama.cpp carries `"ignore_eos": true`. A decode repetition counts when 504 to 516 tokens
   were generated and the engine reports a length stop (`length`, `max_tokens` or `limit` as
   Ollama's `done_reason`, llama.cpp's `finish_reason` or `stop_type`), where `speed-1` asked
   for exactly 512 tokens and looked at nothing else; a reply whose two token counts disagree
   does not count, and neither does one that names no count of its own (the repair, below).
   The row records the count the rate was measured over, the engine's stop word
   and the window. Rows of another definition are never part of a set, and the log says when
   the file holds some. One change the review did not ask for: the decode prompt now asks for
   "at least 2,000 words", because on Ollama - which has no `ignore_eos` - the prompt is all
   that keeps a model from ending before the limit. The hash of that prompt changed with it.
2. **`vendor_cards.json`: three entries** read on the authors' own model cards, and the rule
   for what may be entered (section 7). For `inkling-2-mini`, the model the review names first,
   the card gives no sampler value and nothing was entered.
3. **`selftest_runners.ps1`**: the scenarios of the speed measurement follow the new definition
   (one scenario is new: the window, the stop words, two definitions in one file), and the
   check that the file of vendor cards holds its example alone became a check of the shape of
   every entry. The set as it was before fails 36 of the 103 checks on `bench_speed.ps1`.

Also changed with them: this document (section 0 is the present state instead of the history
of the passes), `SHA256SUMS.txt`, the `stale` mark in `DEPLOYED_gpu_host.json`, and the status
paragraph of `..\LOCKING.md`.

**The repair after the review of this pass (the same day).** The reviewer found four things in
this folder, and all four are repaired; two of the 21 files changed (`bench_speed.ps1`,
`selftest_runners.ps1`), so against the GPU machine the set still differs by the same three files.

1. This document said of the three models with a vendor card that none "has a row" and none
   "has been run". Each has 58 rows in the published corpus, generated under the protocol
   arm. What is true is narrower and now stands in section 7: none has a row of the no-sampler
   arm or of Benchmark v2.0, and no run has used an entry.
2. `bench_speed.ps1` took a llama.cpp decode reply that names no token count of its own - no
   `usage`, or 0 there - as valid on its timings alone and wrote `eval_count` 0 into a valid
   row. Such a repetition is now not valid, with a reason of its own (`the reply carries no
   token count of its own: ...`), so a valid decode row says one number in `eval_count` and in
   `meta.decode_tokens`, and the `SPEED` line prints that number. The definition keeps the
   name `speed-2`: no row exists, and the header already said that the count "must be the
   row's eval_count as well".
3. `selftest_runners.ps1` required that `qwen4:latest`, a model of the v2.0 pool, has no
   entry in the shipped `vendor_cards.json`: a well-formed entry for it would have turned the
   selftest red. The check now asks the shipped file only for its own names and for names
   under `example.invalid/` (section 9).
4. The check that the library finds every shipped entry "with exactly its values" compared
   the names of the values. It now compares each number.

Measured on scratch copies on 2026-12-08: the set as it stood before the repair fails 4 of the
212 checks of the changed scenarios; a shipped file with added entries for `qwen4:latest` and
`tiny:latest` passes the 28 parse and library scenarios (674 checks); a library that rounds
the values of a card fails the check of the shipped file, which the earlier form of that check
did not notice.

Not changed, and written down here because the coordinator asked what a v2.0 run would do with
it: a package that declares
`num_predict` or `num_ctx` (on the GPU machine: `hf.co/apus-ailab/APUS-OpenJev-v1-35B-A3B-GGUF:q4_K_M`,
with temperature 0, `num_predict` 1 and `num_ctx` 9216). Every request of a single-turn suite
carries `options.num_ctx` and `options.num_predict` of its test, and in Ollama an option of the
request takes the place of the package's parameter. The 54 rows that model has in the corpus
agree with that: 53 of them record a budget of 16,000 to 60,000 tokens that was sent, and the
shortest of the 54 answers has 289 tokens - provided the package declared `num_predict` 1 then
as it does now, which those rows do not record; it was not read back on the GPU machine. The declared
temperature 0 stays in force, because the primary arm sends no sampler field: the rows would
say `vendor_declared` with temperature 0 from the package, and the samples of a cell would be
the same greedy text. The row records the value; nothing in the log points at the consequence.
In the agentic suite the harness sends its own token limit with every request, but the
endpoint it uses has no field for the context: the package's `num_ctx` overrides the server's,
and the run logs `WARNING: context - ...` (section 8, point 5). The model is not in the v2.0
pool.

## 18. What the final check of the fourth round changed (2026-12-09)

One file of the 21, after the third copy to the GPU machine: `selftest_runners.ps1`.

On the GPU machine the selftest of that copy ended `RUNNERS SELFTEST FAILED: 1 of 2481 checks` (the
receipt, `check_c_selftests`). The check belongs to the scenario that puts the inputs of the
annulled record to `master_table.annulment()` itself "where that file is at hand": it takes
the function out of a `master_table.py` next to the runners or one folder up and runs it
alone. On the workstation that file is the grading script in force. On the GPU machine it is, by the
receipt, a mirror of the grading script of 2026-07-10 - 2,692 bytes, no function `annulment` -
and the check "the function was found and answered for every input" failed on it. Nothing of
the runner set was wrong; the selftest asked a question of a file that is not the grading
script in force.

What changed: where the `master_table.py` at hand has no function `annulment`, the scenario
looks whether the file mentions an annulled task at all. If it does not, it is an older file of
that name: the scenario prints `note: not compared with master_table.annulment() itself - the
master_table.py at hand (...) never mentions an annulled task ...` and makes no comparison. If
it does, the grading script has lost or renamed its function, and the check fails as before -
so on the workstation the comparison cannot go quiet. One check was added that puts both
kinds of file, made up in the sandbox, to the same question and requires the two answers
(exit code 4 for the old mirror, 3 for the function gone); it is made wherever a
`master_table.py` and a Python 3.8+ are at hand, on the GPU machine too.

Measured on 2026-12-09 on the workstation, in a scratch folder that held the 21 files and,
next to them, the workstation's own grading script of that size and day
(`bench\_backup_pre_audit_20261205\master_table.py`: 2,692 bytes, 2026-07-10, no word about an
annulled task; that it is byte for byte the mirror on the GPU machine was not checked - no file of
the GPU machine was read): the selftest as it was ends `RUNNERS SELFTEST FAILED: 1 of 62 checks` for
that scenario (`-Only "annulled record"`), the changed one `RUNNERS SELFTEST OK (62 checks)`
with the note. A made-up file of that kind gives the same two results. In `bench\`, next to
the grading script in force, the scenario compares as before (52 of the 56 inputs read alike,
the other four are the documented ones on which the runner stops), and the whole selftest
counts 2540 checks, one more than before.

What this did not settle: when the change was made the changed selftest had not been run on
the GPU machine. The fourth copy, later the same night, ran it there, and by the receipt
(`check_c_selftests`) it ended `RUNNERS SELFTEST OK (2481 checks)` with that note. The four
July mirrors of grading scripts were still there at that copy (`master_table.py`,
`grader.py`, `grader_reason.py`, `build_combined.py`; nobody updates them, they are no part
of this set, and whether they stay is the owner's decision).

## 19. What the first night round with the external auditor changed (2026-12-09)

The audit report of that night (`audit_report_v4_2026-12-09.md`: answer 16, finding 3.3)
confirmed the set and left two things for this folder. One file of the 21 changed,
`vendor_cards.json`; no script did.

1. **`vendor_cards.json`: the rule for what counts as published by the author, and an entry
   for `inkling-2-mini:latest`** (section 7). The order written in that round was the model
   card of the author's own repository, then `generation_config.json` of that repository,
   then the engine's defaults. It is no longer the rule: the second night round replaced it
   by the strict one (section 20; section 7, "What is entered"), under which that file is
   used only when the card does not mention sampling parameters at all. The entry made in
   this round is such a case: the card of `thinkingmachines/Inkling-2-Mini` does not mention
   sampling and its `generation_config.json` holds temperature 1.0, so the entry gives
   temperature 1.0 and says its source. The three entries of 2026-12-08 are unchanged, the note about "world
   model inference" on the Qwen-AgentWorld entry included. The model has `vendor` rows in the
   study files of 2026-12-05; what the entry means for a further run next to them is in
   section 7.
2. **Finding 3.3, the speed measurement: nothing was changed.** `bench_speed.ps1` still
   demands that the two token counts of a llama.cpp decode reply are one number, and still
   gives no decode figure for a model that ends the text early on Ollama. Section 8, point
   15, says what to watch on the first real run and what would follow.
3. **This document.** Sections 0 and 1 state what does not change with a copy, and point to
   the receipt and to the `RECEIPT gpu-host:` line for everything that does; the table of
   section 1 says what a file is and no longer what the GPU machine holds.

Also changed with them: `SHA256SUMS.txt` and the `stale` mark in `DEPLOYED_gpu_host.json` (the
marker only). One thing follows outside this folder: `bench\v2\selftest_aggregate_v2.py`
holds `v2\RUN_PLAN.md` to the card file and fails one check until the plan names the new
entry (section 9).

## 20. What the second night round with the external auditor changed (2026-12-09)

The auditor's report on the second cycle of that night
(`audit_report_v4_cycle2_2026-12-09.md`, section 3, answer (b)) confirmed the changes of
section 19 and answered the question that round had left open: what the rule means for the
two pool models whose cards speak of sampling without recommending a profile. One file of
the 21 changed, `vendor_cards.json`, and of it the head comment alone; no script did.

1. **The rule is strict** (section 7, "What is entered"). (a) Sampling values the author
   states as a recommendation in the README of the author's own repository are entered. (b)
   `generation_config.json` of that repository is used only when that README does not
   mention sampling parameters at all. (c) When the README mentions sampling only as ranges,
   or as the conditions of the author's own evaluations, nothing is entered, and the model
   runs on what its package declares or on the engine's defaults. The head comment of
   `vendor_cards.json` states the rule and the decision of item 2. The five entries of the
   file - the example and the four real ones - are the same: compared as parsed objects
   before and after, and line 2 of the file, the comment, is the only line that differs. No
   script reads the comment (the library reads `cards`), so no run decides anything
   otherwise than before, and nothing follows for `MIXED_LABELS`.
2. **Decided with it: no entry for `Suri-Qwen3.8-27B-Uncensored` and none for
   `gemma-4-31B-it-scotoma-2`** (section 7, "Read and not entered"). The card of the first
   gives ranges; the card of the second only reports the conditions of its evaluations. For
   scotoma-2 the first thing to look at is what the Ollama package declares when it is
   pulled.
3. **This document.** Section 7 states the rule and the decision. The `card` line of the
   table in section 6 and item 1 of section 19 no longer give the earlier order as the rule,
   and section 18 says how the changed selftest ended on the GPU machine at the fourth copy.

Also changed with them: `SHA256SUMS.txt` (one hash) and the `stale` mark in
`DEPLOYED_gpu_host.json` (the marker only). The GPU machine holds the `vendor_cards.json` of the fourth
copy: the same five entries under the comment of section 19. The next copy brings this one.

## 21. What the external audit of the public repository changed in the runners and the lock (2026-12-11)

An external auditor read the public repository at commit 931675d (report sections 2.1 to 2.5,
claims of the runner and lock areas). What the audit and its verification found real is
changed here; nothing is copied to the GPU machine while Benchmark v2.0 runs there (the
coordinator deploys the set after the run). `SHA256SUMS.txt` was regenerated on 2026-12-12, when
the fixes of all areas were brought together: 17 of the 21 hashes changed (every file of the
set except `device_overrides.json`, `vendor_cards.json`, `retrunc_minicpm.ps1` and
`tools\make_reason.py`), so until that copy the `RECEIPT gpu-host:` line says `STALE`. No stored
row is changed, and no published table moves: the runners write rows, and the rows already
written stay as they are.

1. **`repro_meta.ps1` is file version 10; every runner refuses an older copy.** New rows say
   `meta.runner_lib = 10`.
2. **Exact names and markers (2.2.a-c).** The resume, the completion test and the retry runners
   compare the model name, the cell keys and the `ERROR:` marker exactly, as the Python readers
   do. A name that differs only in letter case is `MODEL_SPELLING` (section 6, "One spelling per
   model").
3. **Completion test (2.5.a, 2.5.b).** A run is complete when every cell of its own test set
   (every sample index 1..k) holds an answer, counted as the resume counts it
   (`Measure-BenchDoneCells`); `eval_count > 0` is no longer asked, and a cell is counted once.
   A reply the model's own generation was cut in (`meta.reply_cut` `repeat_guard` or `unknown`)
   counts. A reply a dying runner cut off (`meta.reply_cut` `runner_gone`) does NOT: it is a
   stand failure. The base runners (`bench_new_model` / `_text` / `_reason`, `bench_lcpp_suite`,
   and so the single-turn suites of `bench_v2`) log
   `RUNNER GONE !! <suite> <model> - n of the N cell(s) ...` naming those cells and leave them out
   of the count, so a run made of nothing else ends in `NO USABLE ROWS` and no `ALL DONE` - as on
   931675d, where `eval_count > 0` kept such rows out. The resume still takes such a row as the
   cell's row (as do the readers), so no later run draws the cell again: move those rows out of
   the results file and run the same command again. (The first version of this fix counted them
   as done; the review of these fixes found it.) The WTF runners and the agentic suite count
   cells as they did on 931675d.
4. **What is stored (2.1.a-d, 2.5.c, 2.5.f).** llama.cpp coding and WTF rows are stored as they
   came. Text and reasoning rows are cut as `response_norm.final_channel` and
   `response_norm._drop_think_blocks` cut them (`Get-BenchFinalChannel`, `Remove-BenchThinkBlocks`,
   which is linear in the length of the reply) - nothing more: the dialects and the close-only
   `</think>` rule of `response_norm.strip_think` are left to the readers, which apply them at
   grade time. A reply that ends inside its analysis channel is stored as an open `<think>` block,
   as `final_channel` returns it since protocol v4.2 (audit 3.1.2), and `bench_lcpp_suite.ps1`
   keeps a text or reasoning reply that holds a reasoning marker as it came, because the readers
   look for the channel outside closed reasoning only (audit 3.1.3). Until the integration of
   2026-12-12 the runner copy dropped the analysis marker and cut out a channel quoted inside the
   reasoning; the review of the merged fixes found both (`selftest_aux_runners.ps1` compares the
   copy with `response_norm.py` on 26 shapes). The coding and WTF rows are never cut.
   Blank `content` is no content; reasoning and content together are stored as
   `<think>reasoning</think>content`. An HTTP 200 with an `error` field or without `choices`
   is a failed call (an `ERROR:` row), drawn again by the next run.
5. **What is sent (2.4.a, 2.4.b).** Every request body is ASCII on the wire (JSON escapes), the
   corpus suites included (`bench_lcpp_wtf.ps1`, `retrunc_lcpp.ps1` and `retrunc_lcpp_coding.ps1`
   since the integration of 2026-12-12 - the review of these fixes found them sending the plain
   text; `selftest_aux_runners.ps1` now reads every runner that sends a prompt for it); `tests_all.json` / `tests_longctx.json` are read as UTF-8. The corpus
   rows already stored for text `t02` were generated with `?` for the euro sign.
6. **Stand handling (2.5.e, 2.5.k, 2.5.o-t).** A GGUF path with a blank reaches llama-server as
   one argument; failed `/api/show` / `/api/version` / `/api/tags` answers are asked again; the
   idle reading waits for drained, stable cards (`meta.idle_not_drained` when it gave up); the
   llama.cpp fallback also follows a reply cut with the server gone (in `bench_lcpp_suite.ps1`
   since item 12), and a failed restart leaves
   no reading of the dead server in the rows (and, as before, no `auto_fallback`); an HTTP error
   before the model was ever in place (a 400, a template 500) no longer moves the model to both
   cards - only one whose text names memory or a runner that died while loading does (2.5.r);
   for that the Ollama runners read the server's error body, which Windows PowerShell 5.1 leaves
   out of the exception's message, and an Ollama `ERROR:` row now carries it after the message
   (`Get-BenchCallError`); `PULL_FAILED` resets the daemon; a daemon that does not come up is
   `SERVE_FAILED`. An HTTP 200 that is no reply is read by the same rule as a 4xx / 5xx before the
   load. The wordings of a runner that died or never came up while loading count as such
   ("llama runner process has terminated" / "... no longer running", "model runner has
   unexpectedly stopped", "timed out waiting for llama runner to start"). **Known limit:** a load
   failure in any other words is the cell's `ERROR:` row on the one card - a model that would
   have run on both cards then ends the run with `NO USABLE ROWS` / `PARTIAL ROWS`; run it again
   with `-Devices 0,1`. No row is wrong either way. Windows PowerShell 5.1 drops what looks like
   a tag (`<...>`) from the error body it keeps, so such a piece is missing from the stored text.
   The quoting of a llama-server argument is for white space only: no argument the runners pass
   can hold a double quote (a Windows path cannot), and one would not be escaped.
7. **Retry runners and the driver (2.5.u-z).** `ALL DONE` lines count what was retried; rows of
   another spelling are refused (the output names the refusal by its own word, `MODEL_SPELLING`
   or `MIXED_SAMPLES`); `runbench_retrunc.ps1` skips llama.cpp rows (by `meta.engine`, or by the
   `(llama.cpp)` in the model label), needs `-Only` or `-All`, and adopts the lock only with cells
   to retry; a recorded budget that is not one is skipped and named (`BAD_BUDGET`) - any of
   `num_predict`, `n_predict`, `max_tokens` that is there, as `scoring.budget_problem` reads
   them; `driver_drain.ps1` refuses an unknown suite and a missing or empty tests file.
8. **Sampler record, speed, the agentic wrapper (2.5.d, 2.5.i, 2.5.l, 2.5.m, 2.5.n, 2.5.aa).** A
   vendor card that has no value the endpoint can carry no longer asks the harness for the
   `vendor_card` label; the package's `num_ctx` is read from the parsed PARAMETER lines; a
   whole-number `top_k` of a card is an integer; numbers in `meta.sampler_note` are written the
   same on every machine; `bench_speed.ps1` sends one unmeasured warm-up generation first
   (`meta.warmup`), marks a llama.cpp row with a placement warning not valid and labels an
   Ollama row with part of the model on the CPU (`meta.speed_condition`).
9. **Reasoning next to an answer (1.3.a, runner part).** An Ollama reply with an answer and
   reasoning keeps the last 12,000 characters of the reasoning in `meta.thinking_tail` (with
   `meta.thinking_chars`); the answer, and what is graded, do not change.
10. **The lock (2.3.1a, 2.3.1b, 2.3.2, 2.3.3, 2.5.t1-t3, x3-B).** `LOCKING.md` says what changed:
    `release` takes the guard, `adopt` writes only under it and only into an existing file, the
    owner adopting again renews the stamp, log ages are UTC, a model pull has a 12 h limit
    (`$script:BenchPullTimeoutSec`) instead of the 24.86 days `-TimeoutSec 7200000` gave, and the
    comments that said a live owner is "never" reclaimed name the 168 h last resort.
11. **The review of these fixes (2026-12-11).** A second reader checked the items above against
    the code. What it found is in the items: a run whose cells all ended with the runner dead was
    `ALL DONE` (item 3, now `RUNNER GONE` and not counted); the account of what a text or
    reasoning row loses was too broad (item 4); the residual limit of the 2.5.r rule was not
    written down, and an HTTP 200 that is no reply fell back whatever it said (item 6); a budget
    was read from the first field only, a llama.cpp row was told by `meta.engine` only, and a
    layout refusal of a retry runner was printed as `MODEL_SPELLING` (item 7). Comments in
    `bench_new_text.ps1` / `bench_new_reason.ps1` (the llama.cpp runners never cut a bare
    `</think>`), `retrunc_lcpp.ps1` and `bench_lock.ps1` (a pull may take 12 h) say what the code
    does.
12. **The final check of the merged fixes (2026-12-12).** `bench_lcpp_suite.ps1` - and with it
    the single-turn suites of `bench_v2.ps1` on llama.cpp - handed `-Meta $meta` to
    `Invoke-BenchLcppFallback`, a variable that exists only inside its `New-Cell`. Read in the
    loop it was `$null` (PowerShell takes a variable the script's scope does not hold for empty
    and says nothing), so the 2.5.q part of item 6 did not work in this runner: a reply cut with
    the server gone was stored as the cell's row, and the run moved to both cards one cell later,
    on the failed call that followed - as on 931675d. The runner now hands over `$cell.meta`.
    `bench_lcpp_wtf.ps1`, `retrunc_lcpp.ps1` and `retrunc_lcpp_coding.ps1` set `$meta` in their
    own loop and were right. The library scenario gives the function a meta made by hand, and the
    RUNNER GONE scenario of item 3 runs on `-Devices 0,1`, where nothing falls back, so neither
    saw it. `selftest_aux_runners.ps1` now runs `bench_lcpp_suite.ps1` and `bench_v2.ps1 -Gguf`
    end to end on `-Devices auto` against a server that answers the second cell with a cut
    HTTP 200 and is gone: the cut cell itself is sent again on both cards (the set as it was
    before fails 14 of the 18 checks of that scenario). Every script of the set was searched for
    the same kind of fault - a variable that a script reads at its own level, in a loop or as an
    argument, and that only a function assigns: this was the only one.

## 22. Raised limits for the agentic suite (2026-12-23)

One change, in `bench_v2.ps1`: the parameter `-RaisedTests <file name>`. It is set by
`bench_v2_raise.ps1` only and names a tests file that script wrote under `bench\_raise\`: the
tests of the agentic runs the token budget cut, with the raised budget and context
(`v2/README.md`, "Raised limits"). With it the run reads that file instead of the suite's, writes
its rows, errors and transcripts next to it, has the log and the `ALL DONE` word
`v2_agentic_raise_x<F>`, and hands the harness `--wall` 3,600 s x F. Any other suite, arm or
instance set, and any other form of file name, is `BAD_ARGS`. Without the parameter the script does
what it did: the block is skipped and the harness's command line is the same.

`bench_v2_raise.ps1` is not part of this set (it lies next to the runners it starts). Since the same
day it takes `-Suite agentic` with `-Isolation` / `-Python`, a model on llama.cpp (`-Gguf`), and the
step x8, for which the plan must quote the owner.

The GPU machine holds an older `bench_v2.ps1` (its receipt) and is in the middle of a run that must
not change its scripts. The raised runs there are started from a folder of their own that holds this
change applied to that older file, and unchanged copies of the two generation loops; the deployed
set is not touched.
