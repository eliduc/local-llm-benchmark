# GPU lock protocol

Only one benchmark run may touch the GPUs at a time. Exclusivity is enforced by
`bench_lock.ps1`, which keeps a lock file (`bench\.bench.lock` on the GPU machine) and decides
when a lock left behind may be taken over.

**Status: described here is the lock script of 2026-12-06, which has not changed since, and,
where a runner is named, the runner scripts of the staged set** (`_staging_runners_v2`, the
files listed in its `SHA256SUMS.txt`). A copy of every file of that set, the lock script among
them, is in this directory on the grading workstation. The lock itself lives on the GPU machine, so the
script that decides is the copy there.

Which state of the set the GPU machine holds is not written in this file: it changes with every copy
to that machine and with every change of the staged set. Every copy leaves a receipt,
`_staging_runners_v2\DEPLOYED_gpu_host.json`: the day of the copy, the list of files that was
copied, the checks made on the GPU machine, and the number of model runs made with the set.
`python -B selftest_runner_deploy.py` prints a line that begins `RECEIPT gpu-host:`. It says
whether the staged set is still the one the receipt was written for, and when it is not, it
names the files by which the two differ (`_staging_runners_v2\DEPLOY.md`, section 0, says how
the receipt and that line are read; it does not state the present state in words of its own).
While `bench_lock.ps1` is not among the files that line names, the lock script that was copied
to the GPU machine is the one described here. For a runner that the line does name, what this file says
is true of the staged script, and the GPU machine runs the earlier one until the set is copied again.

| place | `bench_lock.ps1` there | how to check |
|---|---|---|
| grading workstation, `bench\` | the lock script of 2026-12-06 (unchanged since), a copy of the staged file | `python -B selftest_runner_deploy.py` ends with `RUNNER DEPLOY OK` |
| the GPU machine, `~\bench` | the same lock script, copied on 2026-12-06 with the owner's permission together with the runner set of that day; the old script (actions `acquire \| release \| status` only, see "The rule before the change" below) is kept in `~\bench\_backup_pre_runners_v2_20261206\` | checked there on 2026-12-06: file hash against the `SHA256SUMS.txt` of that day, `-Action status` answered `UNLOCKED`, and the lock scenarios of `selftest_aux_runners.ps1` passed in a sandbox (the earlier receipt kept inside `_staging_runners_v2\DEPLOYED_gpu_host.json`). Its hash is the same in the list of that copy, in the list of the copy of 2026-12-07 and in the staged list |

The lock is a file on the GPU machine and is taken by whoever drives a session there. The rules below
are what the installed script does from 2026-12-06 on; **no benchmark run has been started on
the GPU machine since the copy, so no lock has yet been taken, adopted or reclaimed under them** (the
receipt counts the model runs made with the set, and every receipt so far counts none) - what
is written here about their behaviour was verified with the runner selftests (mocked
processes, a sandbox folder), on the workstation and on the GPU machine, not on a real run. Every lock
taken before that day was under the old rule. The copy on the workstation changes nothing
about that: no benchmark run and no lock exist on the workstation (the runners build their
paths from `%USERPROFILE%\bench`, which is not there). The header of the script is
authoritative: if it and this file disagree, the script is right.

## The lock file

`bench\.bench.lock`, plain text, one item per line:

```
held <time the lock was acquired>
pid=<process id of the owner>
pstart=<start time of that process, UTC>
pname=<name of that process>
owner=<label: what is running>
adopted <time the owner was recorded by "adopt">     (only after an adopt)
```

Only `held` is always there. The **owner** is the long-lived process that keeps the GPUs busy
(a runner, `driver_drain.ps1`, a chain script), never the one-shot helper that calls the lock
script and exits a second later. `pstart` and `pname` exist so that a recycled process id is
not mistaken for the owner. A lock file written by the old script has the `held` line only
and is read as "no owner recorded".

A second file, `bench\.bench.lock.guard`, is opened exclusively for the duration of one
`acquire`, `adopt` or `release` call. It serialises those calls; it is not the lock and may be left lying.
Changed on 2026-12-11 after the external audit of the public repository (2.3.1a, 2.3.2):
`release` takes the guard as well (it waits up to `-GuardWaitSec`, 60 s, and releases without
it after that, saying so in a `NOTE:` line); `adopt` waits up to 60 s for it and, when it cannot
have it, writes nothing (`LOCKED: not adopted - another bench_lock.ps1 call held the guard ...`).
Until then an adopt went ahead without the guard, and a release could remove the lock between an
adopt's look and its write - which then created a lock nobody held. `adopt` now rewrites the file
in place only (it fails on a missing file instead of creating one) and answers
`UNLOCKED (nothing adopted - the lock was released while adopting)` when it is gone.

## The four actions

`powershell -NoProfile -ExecutionPolicy Bypass -File bench\bench_lock.ps1 -Action <action> [...]`

| action | what it does | answer | exit code |
|---|---|---|---|
| `acquire` | takes the lock if it is free or may be reclaimed (rule below) | `LOCK ACQUIRED` (after `stale lock reclaimed (...)` if it took one over), or `LOCK BUSY (...)` | 0 only together with `LOCK ACQUIRED`; otherwise 1 |
| `adopt -OwnerPid <pid> -Owner "<label>"` | records a live process as the owner of a lock that is already held | `LOCK ADOPTED (...)`; `UNLOCKED (...)` if no lock is held (none is created); `LOCKED: ... not displaced` if another owner is alive | always 0 |
| `release` | removes the lock, whoever holds it | `LOCK RELEASED`, or `LOCK NOT RELEASED (...)` if the file could not be removed | 0, or 1 if not released |
| `status` | reports | `UNLOCKED`, or `LOCKED: <file content> \| <owner state> \| lock age N min \| logs quiet N min [<log>]` | always 0 |

Parameters (defaults are in the script's `param` block):

| parameter | default | meaning |
|---|---|---|
| `-QuietMin` | 45 | the quiet period, in minutes (rule 2 below) |
| `-MaxAgeHours` | 168 | the age limit: last resort for a lock nobody has taken or adopted for this long |
| `-IgnoreLogs` | `serve_site*.log`, `cf_watchdog*.log` | logs that are not benchmark activity |
| `-OwnerPid`, `-Owner` | none | the process to record as owner, and its label |

`acquire` **fails closed**: an argument the script does not know (a mistyped `-QuiteMin 1`),
a damaged lock file or an internal error gives `LOCK BUSY (...)` and exit code 1 with the lock
left as it is. There is no path to exit code 0 without `LOCK ACQUIRED`.

## When a held lock may be taken away

**A lock is taken away only when the process that owns it is gone.** Silent logs are never a
reason to take a lock from a live owner; its age is one only as the last resort.

1. **Owner alive: the lock is busy**, however long it has been held and whatever the logs look
   like. "Alive" means a process with the recorded pid exists and is the recorded one: same
   name, same start time (within 2 s). The start time of a process of another account or
   session cannot always be read; then pid and name decide, and the answer says
   `[not verified: ...]`. That errs towards busy on purpose: taking the lock from a live run is
   the worse mistake. A lock that is in fact dead but answers that way must be released by hand.
   **Age limit (last resort):** a lock that nobody has taken or adopted for `-MaxAgeHours`
   (168 h = 7 days) is reclaimed even from a live owner, so that a hung owner cannot block the
   box for ever. The answer then says `last resort`.
2. **No live owner** (the recorded process has exited, its pid now belongs to another program,
   or no owner was recorded): **quiet period first.** The GPUs may still be in use - an
   orchestrator between two launches, something that does not register - so the lock is
   reclaimed only when BOTH the lock file and the benchmark logs have been untouched for more
   than `-QuietMin` minutes (45), or after `-MaxAgeHours`. Both ages are measured in UTC (the
   log age was local time until 2026-12-11: in the hour after the clocks go back a log written
   a minute ago read as 61 minutes quiet - external audit 2.3.3). Until then the answer is
   `LOCK BUSY (...; logs active N min ago [<log>], lock age N min; reclaimable after 45 quiet min)`.

**Ignored logs.** "Benchmark logs" are `bench\*.log` except the patterns in `-IgnoreLogs`.
The public site's server and the tunnel watchdog write `serve_site*.log` / `cf_watchdog*.log`
on their own schedule; that says nothing about the GPUs and would keep a dead lock looking
alive. A `LOCK BUSY` answer and `status` name the log that was active. If that is not a
benchmark's log, add it to `-IgnoreLogs` - while it keeps changing, a dead lock is not
reclaimed before the age limit. A list given there REPLACES the default, so repeat the two
default patterns; one comma-separated string is fine (that is how `powershell -File` passes it):

```
-IgnoreLogs "serve_site*.log,cf_watchdog*.log,other_tool.log"
```

**What the quiet period does not promise.** 45 minutes is not longer than every stretch a
runner can be silent for. A runner writes its log when a request returns, and one request may
take, by the limits in the staged scripts:

| run | limit of one request |
|---|---|
| base runners on the corpus suites (`bench_new_model`, `bench_new_text`, `bench_new_reason`, `bench_lcpp_suite`) | 1000 s, 1000 s, 1200 s, 1800 s |
| the same runners started by `bench_v2.ps1` | 600 s + B / 16, where B is the largest `budget_tokens` of the suite's `tests.json` - the number belongs to the suite and changes with it; the first line of the run's log and the dry run of the suite give the limit |
| WTF runners | 2400 s |
| retry runners | 2400 to 7200 s |
| `bench_v2.ps1 -Suite agentic` | the harness writes nothing into `bench\*.log` until it has ended, which is after every run of the model: tasks x samples runs, each limited by the harness's own wall clock (the wrapper passes none) |
| `bench_speed.ps1` | 1800 s (nine requests, a log line after each) |
| a model pull | 12 h (`$script:BenchPullTimeoutSec` in `repro_meta.ps1`). Until 2026-12-11 the runners passed `-TimeoutSec 7200000` - two hours written in milliseconds, which Windows PowerShell 5.1 clamps to 24.86 days, longer than the 168 h age limit (external audit 2.5.t1-t3) |

So 45 minutes (2700 s) covers one request of the base runners on the corpus suites, of
`bench_speed.ps1`, and of a v2 suite whose largest budget is at most 33,600 tokens (600 +
B / 16 is then at most 2700 s), and nothing else in that table; whether any log moves during
a pull or a long generation has not been verified on the box. This does not matter for the
runners of the staged set, because all of them register as owner (next section) and then
rule 1 applies: a live owner keeps the lock however quiet the logs are. It still matters for
anything that uses the GPUs without registering: an older copy of a runner, another tool.

## The owner record: who is written into the lock

**At `acquire`:** the process given with `-OwnerPid`; failing that, the calling process when
the lock script is called from another script file (a chain script that takes the lock itself);
failing that, nobody. A one-shot `powershell -File bench_lock.ps1 -Action acquire`, as the
orchestrator sends it over ssh, records no owner - the process that ran it is gone a second later.

**By `adopt`:** a runner started under such a lock registers itself:

```
bench_lock.ps1 -Action adopt -OwnerPid $PID -Owner "<runner> <model>"
```

A live owner is never displaced by an adopt, and an adopt never creates a lock (since 2026-12-11
also not when a release removes it during the adopt, see the guard above). The time the
lock was first taken (`held`) is kept. Since the integration pass of 2026-12-06 **every runner
of the staged set adopts, before it stops or starts any server and before a model pull**:

| runner | label written as owner |
|---|---|
| `bench_new_model.ps1`, `bench_new_text.ps1`, `bench_new_reason.ps1` | `<runner> <model>` (plus ` [v2_<suite>]` when started by `bench_v2.ps1`; ` [v2_<suite>_protocol]` for its comparison arm; ` [rehearsal_public_v2_<suite>]` for a rehearsal on the public instance set, `bench_v2.ps1 -Public`) |
| `bench_lcpp_suite.ps1` | `bench_lcpp_suite.ps1 <model> <suite>` (started by `bench_v2.ps1`: `<model> v2_<suite>`, or `<model> v2_<suite>_protocol`; a rehearsal: `<model> rehearsal_public_v2_<suite>`) |
| `bench_v2.ps1 -Suite agentic` | `bench_v2.ps1 agentic <model>` (plus ` [v2_agentic_protocol]` for the comparison arm, ` [rehearsal_public_v2_agentic]` for a rehearsal; the single-turn suites adopt through the runner they start) |
| `bench_speed.ps1` | `bench_speed.ps1 <model>` |
| `bench_wtf.ps1`, `bench_lcpp_wtf.ps1` | `<runner> <model>` |
| `retrunc_coding.ps1`, `retrunc_lcpp.ps1`, `retrunc_lcpp_coding.ps1` | `<runner> <model>` |
| `runbench_retrunc.ps1` | `runbench_retrunc.ps1 <its -Only filter>` (a sweep has no single model) |
| `driver_drain.ps1` | `driver_drain.ps1 <model>` |

The runners that `driver_drain.ps1` starts run inside its process: their adopt finds the
driver already recorded under the same pid and changes nothing in the file but its stamp - since
2026-12-11 the file is rewritten as it is, so the 168 h last resort counts from the last adopt of a
live owner; until then a drain that kept adopting lost its lock 168 h after the first adopt
(external audit, refuter finding x3-B). Each runner writes the lock
script's answer into its own log as the line `lock: ...` (`LOCK ADOPTED ...`, `UNLOCKED ...`
when it was started with no lock held, `LOCKED: ... not displaced` when another live process
owns the lock). `-DryRun` adopts nothing. A run that is refused before the stand is touched
adopts nothing either - among them `bench_v2.ps1 -Suite agentic` without `-Isolation`, or
with a harness that does not accept the run: the wrapper puts that question to the harness
(one start of the interpreter that runs nothing; with `-Isolation docker` the harness starts
one probe container) BEFORE it adopts, and it uses no GPU. `bench_speed.ps1` that finds the
model already measured stops before the adopt as well. So does a run that is refused because
of the rows its results file already holds, where that is known without a server:
`MIXED_ARMS`, `MIXED_SETS`, `MIXED_SAMPLES`, `MODEL_SPELLING`, and `MIXED_LABELS` when
`vendor_cards.json` alone decides it (`_staging_runners_v2\DEPLOY.md`, section 7). And so does
a run that is refused because of its tests file: `TESTS_MISSING`, `TESTS_WRONG_SET`,
`TESTS_NO_SEED`, `TESTS_INCOMPLETE`, `TESTS_BAD_SAMPLES` of `bench_v2.ps1`, and `TESTS_MISSING` /
`TESTS_BAD_ANNULLED` / `NOTHING TO SEND` of the two WTF runners, which read `tests_wtf.json` and
its `annulled` records before they register (section 6 of that document; `TESTS_MISSING` there:
the file is not on the machine, cannot be read as JSON or names no task).

One refusal comes AFTER the adopt: a `MIXED_LABELS` that is known only when the model package
(or the llama.cpp server) has been read. By then the runner has recorded itself as owner and
has stopped and started the model server like any run. It sends no request, puts the Ollama
daemon back on both cards (or stops its llama.cpp server), logs the VRAM line and ends without
`ALL DONE`. The lock is not released by it - no runner releases - so the orchestrator goes on
as after any run that ended; a poller that waits for `ALL DONE` has to treat `MIXED_LABELS`
as an end too.

A second end without `ALL DONE` that comes after the adopt, since the integration pass of
2026-12-07: `bench_v2.ps1 -Suite agentic` whose isolation failed during the run. The harness
stops its batch at such a run; the wrapper logs `ISOLATION FAILED !! ...`, does not restart the
engine and makes no second pass, frees the cards as after any run, and - with cells missing -
ends with `NOT signalling ALL DONE: the isolation failed with <a>/<b> runs done`
(`_staging_runners_v2\DEPLOY.md`, section 7). A poller has to treat that line as an end as
well. A rehearsal (`bench_v2.ps1 -Public`) ends with a line of its own, `ALL DONE
rehearsal_public_v2_<suite> <model>`, in a log of its own, `run_rehearsal_public_v2_<suite>.log`
- one of `bench\*.log`, so the quiet period sees it like any benchmark log.

The base runners (`bench_new_*`, `bench_lcpp_suite.ps1`) did not register before that pass:
under a lock taken by a one-shot `acquire` they ran with no owner on record, protected only by
the quiet period.

## Consequences worth knowing

- **Between two launches there is no live owner.** A session that holds the lock across
  several models (acquired by a one-shot call) is protected in the gaps only by the quiet
  period: a pause longer than `-QuietMin` with no log activity lets another `acquire` take it.
- **The lock is advisory.** Runners do not ask it for permission before they stop and start
  the model servers; they only record themselves. A lock that is released by mistake or never
  acquired leads straight to two runs on the same GPUs. A runner that finds the lock owned by
  ANOTHER live process says so in its log (`lock: LOCKED: ... not displaced`) and runs anyway.
- **An owner that is alive but stuck** holds the lock until somebody releases it or the age
  limit fires. `release` is unconditional; check `status` before using it on a lock you did
  not take.
- **`adopt` is not tied to a particular `acquire`.** Whichever runner starts first under a lock
  without a live owner becomes its owner.
- **A log that keeps changing and is not on the ignore list** keeps a dead or ownerless lock
  busy until the age limit (7 days; it was 6 hours under the old rule). Nobody has listed
  the GPU machine's logs against the default patterns yet: on first deployment, look at what the first
  `LOCK BUSY` / `status` answer names.

## The rule before the change, and why it was replaced

`bench_lock.ps1` dated before 2026-12-05 (actions `acquire | release | status` only) - the
script that was on the GPU machine until 2026-12-06 and is kept there in the backup folder - reclaims a lock when the logs have
been quiet for more than 30 minutes and the lock has been held for more than 30 minutes, or
when it has been held for 6 hours. Its comment claims that 30 minutes exceeds any single pull
plus test, "so a live run is never stolen". The audit (finding #16) showed otherwise:

- One request of the WTF and retrunc runners may run 40 to 120 minutes (timeouts 2400 to
  7200 s) and the runner writes its log only when the request returns. 25 requests in the
  corpus ran for more than 30 minutes.
- The 6-hour clause needs no silence at all, while one session is meant to hold the lock
  across many models and a drain has held it for more than 24 hours.
- "Logs quiet" is measured over every `bench\*.log`, including the public site's log.
- Reclaiming is not atomic: with six callers reclaiming one stale lock at the same moment, the
  old script let two to four of them report `LOCK ACQUIRED`.

No collision caused by a stolen lock is on record. The defect was latent, not harmless.

## Who acquires the lock

The **orchestrator** (the agent driving a benchmark session) takes the lock. Around every
detached launch it runs, in order:

1. `bench_lock.ps1 -Action acquire`
2. launch `driver_drain.ps1` / `bench_new_model.ps1` / `bench_wtf.ps1` / `bench_v2.ps1` detached (per model)
3. monitor to completion
4. `bench_lock.ps1 -Action release` after the last model of the session

This is deliberately kept in the orchestration layer (not inside the runners) so a single
session can hold the lock across many sequential model launches without a release / re-acquire
between each. The runners never acquire and never release; they adopt.

`driver_drain.ps1` additionally writes `WARNING: GPU lock NOT held at launch` into its driver
log when it is started unguarded (a manual run outside the orchestrator), so that an
unprotected launch is visible in the artifacts.

## If you need runner-enforced mutual exclusion

For fully unsupervised use where no orchestrator holds the lock, give `driver_drain.ps1`
ownership: acquire at start (the script then records the driver as owner by itself, because it
is called from a script file), release in a `finally`. That is a deliberate change of lock
ownership semantics (it must not run while the orchestrator also holds the lock) and is
intentionally left out of the default path.

## How this is tested

No GPU is needed. `selftest_aux_runners.ps1` (in this directory and, identical, in
`_staging_runners_v2\`; run it with `powershell -NoProfile -ExecutionPolicy Bypass -File`)
runs the lock script in child
processes inside a sandbox (their `%USERPROFILE%` points into it, so the real lock of a machine
is never read or written): texts and exit codes of the four actions, the two rules, the age
limit, the ignore list, a recycled pid, an owner that cannot be queried, a damaged lock file,
an unknown argument, six callers at once. The scenario "lock: a running base runner is seen as
the lock owner ..." starts each base runner and `bench_v2.ps1` under an ownerless lock and,
while the runner is in the middle of a request, asks for the lock from another process with the
lock file and every log made three hours old: the answer must be `LOCK BUSY (owner pid <the
runner> ALIVE (<runner> <model>), ...)`. With the runners as they were before the integration
pass the same call reclaims the lock.
