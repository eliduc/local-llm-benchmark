# Executing model-generated code - threat model, mitigations, residual risk

Rewritten 2026-12-05 after the external audit (finding #15). The previous version of this file
justified the absence of an OS sandbox by saying that generated code runs "on an isolated GPU box
... with no sensitive data" (it named the GPU machine). **That was false.** The code runs on the
grading workstation, and one of the five mitigations it listed (temp-dir isolation) was untrue
for three of the four execution paths. This version states what the code does, not what would
be reassuring.

Revised the same day after review. The first rewrite said that everything goes through `grader.py`
and that nothing is executed on the GPU machine. That was wrong too: the agentic suite of the
Benchmark v2.0 task sets (`v2/agentic/`) has its own launcher and is built to run on the GPU
machine. It is described in 1.2 and section 4.

Revised 2026-12-06 when the grader work closed. Sections 3, 5, 6 and 7 describe `grader.py` as it
is now: the time limit ends the whole process tree, the pass marker is random per execution, stale
sandboxes are removed, runaway output is bounded. The marks "[DEPENDS: grader change]" of the
earlier revisions are gone because the change is in place.
Each of those hardening steps closes one hole. None of them, and not all of them together, is a
sandbox: section 5 lists what a program can still do, and it is most of what it could do before.

Revised once more on 2026-12-06, after the review of that work. That revision said that
`python -B selftest_coding.py` "checks every statement of section 3 that can be checked by a
program". **It did not.** The scrubbed environment (item 2) and the path guard of `run_project`
(item 6) had no test at all: the reviewer removed each of them from a copy of the grader and all
76 checks still passed. Both have a test now (`k6`, `k7`; each fails on such a copy). Section 7
lists, item by item, which check covers which statement - and which statements no check covers.

Revised a fourth time on 2026-12-06, after the second external audit (finding 7). The grader now
hands ONE block of an answer to the launcher for every kind of test; until then SQL, stdio and
long-context answers were tried block by block, up to four per answer. Section 1.1 says which
block. Fewer programs are run per row; nothing else about the execution changed - the launcher,
the environment, the sandbox functions and the SQL bounds are the code from before this revision,
line for line (section 8).

Revised a fifth time on 2026-12-06, after the third external review (error 8, question 14: "no
OS isolation; the Job Object limits the process tree by time only"). Two things changed in
`grader.py`, both without any change to the system - no account, no ACL outside the grader's
own temporary directories, no firewall rule, nothing installed:

- the Job Object of every execution now carries hard limits: 1 GiB of memory per process, 2 GiB
  for the execution as a whole, 32 processes at a time (section 3, item 9);
- every program is started under a restricted, low-integrity copy of the grader's token, and
  the sandbox of each execution was labelled as writable for low-integrity processes - which
  means for every graded program, not only for the one that runs there (section 3, item 10;
  the sixth revision, next paragraph, narrowed the label).

Revised a sixth time on 2026-12-07, after the review of the fifth revision. **Two sentences of
that revision were false.** It said that a graded program can write to "its own sandbox
directory" and that Windows refuses it write access "to everything the account owns outside
its sandbox directory". Every program runs under the same token, and every sandbox carried the
same label - the whole of it, program file and harness included. The reviewer's probe, repeated
for this revision: a program listed the host's temp directory, found the sandbox of an
execution running beside it, overwrote that execution's `mut.py` and put a module next to it.
With several grading workers (`master_table.py` starts 4 on the grading workstation unless told
otherwise; its default is half the logical CPUs, at most 8) one program could therefore change
or forge the verdict of another model's cell. That was possible before the token as
well; what was wrong was the document, and the label was wider than it had to be. Changed in
`grader.py`:

- only the working directory and the temp directory of a sandbox carry the label now. The
  directory that holds the program file, the driver with the test's asserts and the ownership
  marker does not: no graded program can change, delete or add a file there - not in its own
  sandbox and not in another one (measured);
- a host that cannot set an execution up (no sandbox, no Job Object, no token, no label, no
  child process) no longer produces a failing cell with the reason "runner-error": the grader
  raises `LauncherError`, which is not a verdict (section 3, item 11).

What that does not close, and what the probe found on top of it (section 3, item 10, section
5): the working and temp directories of every sandbox are writable for every graded program,
which for a project test includes the project's own files; a graded program can end any
process of the account - a program of another execution, the grading process, whatever else
the operator runs; and it can open a program of another execution to read and write its
memory. The token is a write barrier for the account's files. It is not a wall between two
programs that are graded at the same time.

Wording revision of 2026-12-07 (the integration pass after the third review). Nothing in
`grader.py` or in either launcher was changed for it and nothing was measured again. Sections
1.2, 4, 5 and 6 name the agentic harness at its version of that day, 1.6, and say what versions
1.5 and 1.6 changed: a docker failure is an error row and never a verdict, `--meta` cannot rewrite
the record of a run, and the owner's decision of 2026-12-07 on where that suite runs.

Wording revision of 2026-12-08 (the pass after the fourth external review, 3.7.3). Nothing
in `grader.py` was changed for it and nothing about `grader.py` was measured again. The
agentic harness is at version 1.7: every container it starts carries three more limits - no
Linux capability, no new privileges, a `/tmp` of 256 MB - and its start-up check judges them
from inside the container where the container shows them (sections 1.2, 4 and 6). The flags
are read in the code. **By 2026-12-08 no real container had been run**, for this file or by
this benchmark anywhere: the docker mode had been exercised against a stand-in for the docker
program only, and on the grading workstation, whose docker daemon did not run, the harness
refused that mode (tried on 2026-12-08, exit code 2, nothing started).

Wording revision of 2026-12-10, for the publication of this file. Nothing in `grader.py` or in
either launcher was changed for it and nothing was measured again. A folder path of the grading
workstation, the description of what else the two machines run and three pointers to notes that
are not published were taken out; the GPU machine is called that throughout. Where this file
says what a program can reach, it now says it as well of a developer's computer that runs the
graders, checkers or selftests of a clone (sections 2, 5, 6 and 7). Two statements were
corrected against files of the repository: the branch for non-Windows hosts has run, on Linux on
2026-12-09, and without a memory limit there (section 3, item 3, as `.github/workflows/ci.yml`
and `run_public_checks.py` record it); and runs on the GPU machine are started in an elevated
session (section 1.4, as the agentic README and the comments of `v2/agentic/harness.py` record
it). The short version below now says that its limits hold on Windows only, and section 1.2
gains an entry for harness 1.8, the version the repository holds, read in its code.
Statements of earlier revisions about the container mode stand at their dates; this revision
does not describe agentic runs after 2026-12-08.

Revision of 2026-12-11, after the external audit of the published repository (its section 6.1).
Three statements of section 3 were not true of the code, and the code now does what they say:
the stdio judge empties the program's TEMP between two cases (item 1 promised that files left by
one case cannot reach the next - it held for the working directory only); a PATH off Windows is
`/usr/bin:/bin`, not the Windows directory joined onto a Linux path (item 2); and the path guard
of `run_project` takes the characters Windows refuses out of a file name before it looks for
`..` (item 6 called its second layer a backstop that no input reaches; `.<./.<./main.py` reached
it). Items 7 and 8 gain a read-only database and a pass marker that a program's own `print`
cannot swallow. The limits that hold on Windows only are unchanged (item 3).
A review of these changes (2026-12-12) found two of them short of what they said: emptying the
TEMP raised `LauncherError` when a program had left a read-only file there - something a program
writes stopped the grading run, against item 11 - and the marker of item 8 was written to the
file descriptor on the python paths only, not by the test script of a project. Both now hold
(items 1, 8 and 11).

**What is limited now, and what is still not** - the short version of sections 3 and 5, for a
program run by `grader.py`. Every "refused" and every limit in the right-hand column holds on
Windows only: off Windows there is no token and no memory or process limit (section 3, item 3;
section 5).

| | before the fifth revision | now (Windows, `RESTRICTED_TOKEN` on, the shipped setting) |
|---|---|---|
| writing, deleting files of the account (corpus, graders, other projects, profile, Startup folder) | possible | refused by Windows (measured) |
| writing the account's registry (the Run key) | possible | refused (measured) |
| changing, deleting or adding files where a program and its harness lie (`mut.py`, `drv.py`, `prog.py`, `main.py`, the marker) - its own or those of another execution | possible | refused since the sixth revision (measured) |
| reading or writing the memory of the grading process | possible (measured: opened with those rights) | refused (measured) |
| memory | all of the host's | 1 GiB per process, 2 GiB per execution |
| number of processes | unlimited | 32 at a time |
| **reading** the corpus, the graders, other projects, the user profile, the registry | possible | **still possible** |
| **the network** | open | **still open** |
| writing where the host labels data "low integrity" (the profile's `AppData\LocalLow`) | possible | **still possible** (measured) |
| **writing into the working and temp directories of another execution** that exists at that moment - for a project test: that execution's project files and its test script | possible | **still possible** (measured: a project file of another sandbox overwritten, a module planted beside it) |
| **ending a process of the account**: a program of another execution, the grading process, anything else the operator runs | possible | **still possible** (measured: another execution's program ended, exit code 77; the grading process opened for termination, handle not used) |
| **reading and writing the memory of a program of another execution** | possible | **still possible** (measured: opened with those rights, nothing written) |
| CPU | all cores, for the time limit | **unchanged** |
| disk space | unlimited | **unlimited**, inside its sandbox, until the run ends |
| awarding itself a pass by inspecting its harness | possible | **still possible** |
| the SQL path (runs inside the grader process) | bounds of item 7 | unchanged |
| the agentic suite (`v2/agentic/harness.py`), own launcher | full rights of the account | **full rights of the account**, unless it is run in the container its harness now asks for (section 1.2; no container was run for this file) |

It is still not a sandbox. What the auditor recommends beyond this needs the owner, because it
changes the system: a separate unprivileged account or an AppContainer with ACLs (to take READ
access to the profile and the corpus away), a firewall rule for that principal (the network),
and a container for the agentic suite on the GPU machine before its first run (section 6; that
section also records a probe of 2026-12-07 in which a token with restricting SIDs kept a
program out of the profile without any of this - a probe, not shipped). Keeping two graded
programs apart needs a principal per execution as well - or grading one program at a time
(section 7).

## 1. What is executed, where, and with what rights

Two pieces of code in this directory execute what a model wrote. They are separate: different
launcher, different mitigations, and not the same machine.

### 1.1 `grader.py` - the coding suite

**What.** The stored answers of the models under test. Of the 37 coding test ids (2026-12-05):

| verify type | tests | what happens to the model's text |
|---|---|---|
| python, project, stdio | 23 + 5 + 5 = 33 | written to a file and run as a Python program in a child process |
| sqlite | 3 | executed as SQL **inside the grader process** against an in-memory database |
| structural | 1 | substring search only, nothing is executed |

Of one stored row ONE block is executed (project tests: one set of files), and that block can
mean several executions:

- **python test:** the last block that defines the function or class the test calls. For the
  two long-context tests, whose asserts call functions of the module the test ships itself: the
  last block that defines one of those functions. A block that only outlines the solution (a
  signature with `...`, `pass`, a docstring or `raise NotImplementedError` for a body) is not
  counted as such a block since 2026-12-06; the block above it is the one that is run. The
  block is run once; if it has a main-guard and fails as a module (other than by the time
  limit) it is run a second time as `__main__`.
- **stdio test:** the last block that is a complete Python program (one that reads the input and
  writes output). It is started once per input case until a case fails.
- **sqlite test:** the last block that is a query (it starts with SELECT, WITH or VALUES). It is
  run once per fixture until a fixture fails.
- **In all three:** an answer in which no block qualifies is still one block - the last one
  tagged with the test's language, else the last block; an answer without any fenced block is
  run as a whole. "Tagged with the test's language" means a fence tag that names it, here and
  for the stdio and sqlite rules above: `python`, `py`, `python3`, `py3`, `pypy`, `pypy3`; `sql`,
  `sqlite`, `sqlite3` and the names of other SQL dialects (`mysql`, `postgresql` and the like -
  the list is `_LANG_TAGS` in `grader.py`). A block under any other tag (`text`, `bash`, another
  programming language) does not qualify as the stdio program or the SQL query; it is run only
  as the last resort just described - when no block of the answer qualifies, none is tagged with
  the language and it is the last one. The other blocks of an answer (drafts, usage examples,
  sample data, an earlier version of the solution) are never executed. Until 2026-12-06 they could be: the grader tried
  up to four blocks per answer - three from the end plus the first - for SQL, stdio and
  long-context answers, and for python answers in which no block defines the tested symbol. That
  rule can still be selected for a measurement (`ANSWER_BLOCK_RULE` in `grader.py`); the shipped
  setting is `"one-answer"`.
- **project test:** the answer's blocks are written into the project as files (every block that
  names or matches a project file) and the project's test is run once.

**Where.** On the grading host: the grading workstation, in the benchmark directory there. In
this pipeline the GPU machine only generates text; the rows are copied to the grading
workstation and graded there. Everything published so far was produced this way.

**When.** Not once. The stored programs are executed again on every regrade: all of them when
the grader or the tests have changed or no verdict cache is in use (7,610 coding rows of 220
models on 2026-12-05), and several at a time when `master_table.py` runs with parallel jobs.
`quick_grade.py`, `gtest.py`, `vlong.py`, `selftest_coding.py`, `selftest_coding_tests.py`,
`selftest_wtf.py` and the checkers of the Benchmark v2.0 task sets, `v2/coding/checker.py` and
`v2/longctx_code/checker.py`, execute code through the same `grader.py` entry points, so the
launcher, its limits and the restricted token of section 3 apply to them as well (the
long-context checker passes its own time limit). That last checker picks the code itself (read
in the file as it stood at the end of 2026-12-06): for a python test of its suite it runs ONE
piece of code per answer through `grader.run_python` - the last block that rewrites a function of the
code base, the blocks of a reply that rewrites several functions applied together as one
program, or else the block `grader.answer_candidates` names. Until that day it tried up to four
blocks of an answer, one after the other.

### 1.2 `v2/agentic/harness.py` - the agentic suite (a task set of Benchmark v2.0)

This subsection and section 4 describe the harness at `HARNESS_VERSION` "agentic-harness/1.7",
read in the file on 2026-12-08 (wording revision of that day; the one of 2026-12-07 described
version 1.6, the fifth revision version 1.4). What versions 1.5 to 1.8 changed is listed below
under "What changed after harness 1.4"; the repository holds version 1.8, and its entry was read
in that file for the publication of this one. That file is not maintained together with this
one; if its version string is another one, read its own docstring first.

**What.** Files that a model writes into a small repository through tool calls. They are executed:

- during the run, each time the model calls the `run_tests` tool (a run has at most 20 tool
  calls unless the limit is overridden; 10 until harness 1.4): the task's visible test command,
  `python -m unittest discover`, in the working copy, which imports the model's files;
- when the run ends: the hidden acceptance battery, which imports the model's package;
- once more when the results are graded: `v2/agentic/checker.py` replays the hidden battery
  from the files stored in the row.

Each of these can happen more than once: a test command that the wall clock killed after it had
used almost no CPU time is taken for a stalled host and started again (the visible tests once
more, the hidden battery up to three times in all).

None of this goes through `grader.py`. The harness has its own launcher (`run_process`) and
`checker.py` calls the harness (`harness.run_hidden`); the limits and the restricted token of
section 3 do not apply to it.

**Under what isolation.** Since harness 1.4 neither `harness.py` nor a replay by `checker.py`
executes anything until it has been told where: `--isolation docker`, or `--isolation none`
together with `--accept-no-isolation "<who accepted and why>"`, which runs the commands as
child processes of the harness under the account that started it - the launcher of section 4
- and stores that sentence in every row. This is the auditor's recommendation for this suite
(question 14) as far as code can carry it: whether a container engine exists on the machine
that runs the suite is the owner's matter (section 6).

**The limits of a container, as the harness sets them** (`DOCKER_LIMITS` and
`Isolation.docker_run_cmd` in `harness.py`, read on 2026-12-08). Under `--isolation docker`
every test command is one `docker run --rm --pull never` with

    --network none --read-only --tmpfs /tmp:size=256m --cap-drop ALL
    --security-opt no-new-privileges --memory 2g --cpus 2 --pids-limit 64

and with the directory the command works in mounted at `/repo` as the only writable volume.
In words: no network; a read-only root file system; `/tmp` as the one other writable place,
in memory and at most 256 MB; no Linux capability; no gaining of new privileges; 2 GiB of
memory, two CPUs, 64 processes. The harness hands the container five fixed environment
variables and nothing of the account's environment. On a host that is not Windows the
command also runs as the user who started the harness (`--user`); on Windows it does not, so
there the process in the container is the image's default user - root, in the official
Python image - without capabilities, and that it can still write the mounted folder is
untried. The image is never pulled by the harness.

Before the first run the harness starts one probe container with those flags and judges it
from inside (`judge_probe`). It refuses to start anything when the mounted folder is not
writable, the root file system is writable, `/tmp` is not writable, an interface other than
loopback exists or the interfaces cannot be listed, or the image's Python is older than
3.10. For the other limits it reads what the kernel shows the process: the size of `/tmp`
(`statvfs`), `NoNewPrivs` and the capability bounding set (`/proc/self/status`), and the
memory, process and CPU limits of the cgroup. It refuses when a value is there and is not
what the flags ask for. A value that is not there does not stop the run: the limit is named
in the harness's `isolation:` line and in every row (`meta.isolation_unverified`) as a flag
that was passed and whose effect was not seen. So for those six limits the harness can end
up relying on docker having honoured a flag it could not see.

**No real container had been run by 2026-12-08.** Not for this file, not by the suite's
selftest, not on the GPU machine: everything above is read in the code, and what the selftest
exercises is the harness's command line, its refusals and its handling of docker's failures
against a stand-in for the docker program. On the grading workstation the docker client is
installed and its daemon does not run; started with `--isolation docker` and `--samples 0` on
2026-12-08, the harness ended with exit code 2 and "REFUSED: --isolation docker, but the docker
daemon does not answer", and nothing was started. What a process in a real container reads for
the size of `/tmp`, `NoNewPrivs` and the capability set was therefore not known that day.

**What changed after harness 1.4** (read in `harness.py`, in `checker.py` and in the suite's
README on 2026-12-07, the entry for 1.7 on 2026-12-08; apart from the starts named under 1.6
and 1.7, none of it was run for this file).

- *1.5, the review of 1.4 - a docker failure is not a verdict.* What comes back from a
  container command is taken for a result of the model's code only when docker created the
  container (the client wrote a container id) and the daemon still answers afterwards. A
  client that could not be started, a container that was not created or not started, a
  connection lost while the command ran, a daemon that has stopped answering: each is a
  failure of the stand. The run becomes an error row (`ended_by: isolation_error`) in the
  error file, never in the results file, and the batch stops with `ISOLATION FAILED` and exit
  code 2; a replay by `checker.py` that meets the same failure ends with no table and exit
  code 1 (exit code 2 until 2026-12-11, when the external audit gave the agentic checker the
  exit-code scheme of the other four checkers of Benchmark v2.0). The command is not run on
  the host instead. With 1.4 a daemon that went away after
  the start-up check produced FAIL rows, and the replay failed rows that had passed.
  The price, as the README states it: code a model wrote can stop a batch by printing one of
  docker's own failure texts; that run is an error row, visible, and can produce no pass.
- *1.5 - `--meta` cannot rewrite the record of a run.* `--meta KEY=VALUE` describes the
  stand. It can no longer replace what the harness records about a run, set a field a grader
  reads, or set any key that begins with `isolation`; such a command line is refused before
  anything runs. Four fields of the harness are the exception, all of them descriptions of
  the sampler (`META_OVERRIDABLE`: `sampling`, `temp`, `top_p`, `top_k`); the runner wrapper
  sets them, and a `sampling` word of another arm than the one the requests belong to is
  refused as well. So a row cannot say `docker` for a run that had no container, and the
  sentence stored with `--isolation none` cannot be put there or removed by a second
  argument. With 1.4, `--meta ended_by=final_answer` switched the rule for unfinished
  generations off.
- *1.5 - `checker.py` gives no verdict where it cannot check one.* A row from another instance
  set than the tests file holds, or a row that cannot be replayed (no instance fingerprint,
  no stored files, a truncated snapshot), is no longer scored on the verdict the harness
  recorded: its cell is shown as `ERROR`, left out of every mean and named, and the command
  ends with exit code 3. `--trust` still takes recorded verdicts and executes nothing.
- *1.6, the integration pass of 2026-12-07 - nothing about execution.* The label `vendor_card`
  is read as the no-sampler arm, `stop_kind` falls back to the budget of the test, a row
  whose token count or recorded budget is not a whole number is failed by name (`damaged`),
  and every row carries the seed entry of its tests file (`meta.tests_seed`). The launcher of
  section 4 (`safe_env`, `_Job`, `run_process`) is, character for character, the code of
  harness 1.3 as kept in `_snapshot_pre_round3_20261206` (compared on 2026-12-07; that copy
  lies on the grading workstation and is not in the repository, section 8), and started
  without `--isolation` version 1.6 ends with exit code 2 and "Nothing was run" (tried once
  for this revision, with no model and no server behind the address).
- *1.7, the pass of 2026-12-08 (fourth external review, 3.7.3 and 3.4).* Every container is
  started with `--cap-drop ALL`, `--security-opt no-new-privileges` and a tmpfs of 256 MB at
  `/tmp` (1.6: a tmpfs without a size, the default capabilities). The start-up probe refuses
  a `/tmp` larger than that, `NoNewPrivs` other than 1 and a capability bounding set that is
  not empty, and records each as not seen where the container does not show it. The size is
  a ceiling for what model-written code may put there: the suite's own tests write nothing
  to `/tmp` (its selftest runs the public reference answers with the temporary directory
  redirected and finds it empty). A recorded token budget that is not positive makes a row
  damaged, and the harness starts no run under such a budget (`--budget-tokens -1` and `0`:
  exit code 2 and "Nothing was run", tried on 2026-12-08 with `--samples 0`). Nothing about
  the `--isolation none` launcher changed: `safe_env`, `_Job` and `run_process` are still,
  character for character, those of the snapshot of 2026-12-06 (compared again on
  2026-12-08), and started without `--isolation` version 1.7 ends with exit code 2 and
  "Nothing was run" (tried that day).
- *Unchanged by 1.7:* by 2026-12-08 the container mode had still not started a real
  container. Its command line, its refusals, its handling of docker's failures and, since
  1.7, the three new checks of its probe had been exercised against a stand-in for the docker
  program only (the suite's README, "Isolation").
- *1.8, read in the file for the publication of this one (2026-12-10).* The directories a
  container mounts - the working copy of a run, the directory of a hidden battery, the
  probe's directory - are made by `mount_dir`, in every mode and in the temp directory as
  before. On Windows each carries the rules a `tempfile.mkdtemp` directory gets there and one
  more: full control for the account the harness runs as, so that a docker daemon that runs
  without elevation can open a directory made in an elevated session (the defect that the
  harness's comments date 2026-12-09). Where the harness runs elevated, the account's
  processes that are not elevated can now open those directories as well. The `isolation:`
  line of a start-up check of the container mode says whether the harness runs elevated
  (section 1.4), and a container that docker did not create or start is reported with
  docker's own line. The harness's list of changes names nothing else; `safe_env`, `_Job`
  and `run_process` were not compared with the snapshot again for this entry.

**Where.** The first two on whichever machine runs `harness.py`. That is meant to be the GPU
machine: the harness is written to be copied there as is, and the suite's README gives the
battery's interpreter as "3.12 on the GPU box". Nothing enforces it; pointed at a remote endpoint
the harness executes the files on the machine it was started on. The replay runs on the grading
host. So with this suite model-written code is executed **on the GPU machine and on the grading
workstation**.

**Status.** On 2026-12-08, as on the two days before, the benchmark directory of the grading
workstation held no agentic results file, and the suite's README said no real model had run it;
the harness had been exercised only against its scripted mock. As far as the files there
showed, no model-written code had been executed on the GPU machine by this benchmark by that
day. The first agentic run changes that. For that run the owner decided on 2026-12-07 (recorded
in the suite's README and in `v2/README.md`) that on the GPU machine the suite runs with
`--isolation docker` only, and not at all while no docker daemon runs there. Nothing in
`harness.py` enforces the decision - it does not know which machine it is on - so it binds
whoever starts a run.

### 1.3 Nothing else, as far as a search shows

The text and reasoning graders (`grader_text.py`, `grader_reason.py`) never execute model output.
A search of the Python files in this directory on 2026-12-05 for `subprocess`, `exec(`, `eval(`,
`runpy` and `os.system` found no third place that is fed model output. The other hits execute our
own code: `refcheck.py` and the generators of the v2.0 task sets (`v2/coding/lib/harness.py`, `v2/coding/tasks/`,
`v2/longctx_code/lc_tasks.py`, `lc_world.py`) run their own reference answers and their own
deliberately wrong answers, in process or in a subprocess; `wtf_tools/cpu_child.py` (added
2026-12-06) runs the selftests' own fixture programs with a CPU meter and says in its header that
model output never goes through it. No PowerShell runner evaluates a response. This is a reading
of call sites, not a proof; a new script can add a path at any time.

Added 2026-12-26: `wtf_strict/grade.py`, started by hand, runs programs written by models. It has no
launcher of its own: it calls `_run_child` of `grader.py` with a sandbox of `_new_sandbox` for each
input file, so sections 3 and 5 apply to it. Three things differ: a run may take 120 s, it may commit
2 GiB of memory, and `PYTHONPATH` is set to the folder that holds numpy. The publication does not
start it.

### 1.4 With what rights, on what kind of machine

In both paths the child is started with `sys.executable`, i.e. the same Python installation that
runs the grader or the harness (the agentic harness can be told to use another interpreter for
the hidden battery), as the Windows account of whoever started it, with that session's rights.
In the grading sessions measured on 2026-12-05 and 2026-12-06 the process was not elevated;
`grader.py` does not check it. Runs on the GPU machine are another matter: they are started over
ssh, and an ssh session there has an elevated token (the agentic README, section "Isolation",
and the comments of `v2/agentic/harness.py`). Since harness 1.8 the `isolation:` line of a
start-up check of the container mode says whether the harness runs elevated; nothing stops a
run in either case.

With what rights differs between the two since the fifth revision. A child of `grader.py` runs
under a restricted copy of that account's token at low integrity (section 3, item 10): it is
still that account - it reads what the account reads, and it can end the account's processes -
but Windows refuses it write access to what the account owns at medium integrity, which is
everything that carries no label of its own. It can still write to the working directory and
the temp directory of its own execution, to those of every other execution that exists at that
moment, and to whatever the host itself labels low (the profile's `AppData\LocalLow`). A child
of the agentic launcher started without a container (`--isolation none`) runs with all of the
account's rights, as before - and in an elevated session, as on the GPU machine, with the
rights of an administrator.

The grading workstation is a general-purpose machine with the owner's user profile; the GPU
machine holds the model store and the runner scripts and results files this corpus comes from.
Neither is a disposable or isolated box: both also hold other personal files and programs.

**Whose code.** 220 models. 146 of them were pulled straight from Hugging Face repositories
(community quantisations, finetunes, merges, abliterations); the rest are Ollama library tags and
locally packaged GGUF files. "Chosen by us" means chosen as interesting to benchmark. Nobody
audits the weights, and nobody reads an answer before it is executed. The prompts are our own
fixed texts, so no third party writes the instructions; the model alone decides what the program
does.

## 2. Threat model

- **Realistic: an accident.** A generated program that does more than asked: a demo block that
  writes or deletes files by a wrong path, cleans up "temporary" directories, installs a package,
  starts a server or a background process, opens a network connection, loops forever, or eats
  memory or disk. With thousands of programs per regrade this is the case to plan for. An agentic
  run adds a model that edits files and runs tests in a loop, which is closer to it still.
- **Unlikely, not excluded: intent.** Weights trained or tampered with so that the model emits
  harmful code. Nothing in either harness would prevent it and nothing would detect it.
- **What is exposed.** Everything the account can reach on the machine where the code runs. On
  the grading workstation: the benchmark itself (corpus, graders, verdict cache, published
  reports), every other project, the files of the user profile (including whatever credentials
  are kept there as files), the Python installation the grader runs on, and the network (the
  internet and the home network, the GPU machine included). On a developer's computer that runs
  the graders, checkers or selftests of a clone, the same holds for that computer and the
  account that runs them: its files, its profile, its network. For a program run by `grader.py`
  under the restricted token (section 3, item 10; Windows only) this exposure is now to
  READING, to the network and to the account's running programs, which it can end: it can no
  longer change or delete those files. Reading is what leaks credentials, and the network is how
  they leave; both are as open as before. Exposed to each other, too: two programs graded at the
  same time (section 3, item 10, "between two executions"). On the GPU machine, for agentic
  runs: whatever the account that starts `harness.py` can reach there - from the elevated
  session runs are started in (section 1.4), with administrator rights - unless the run is put
  into the container the harness now asks for (section 4).
- **Not covered by this file.** Loading untrusted GGUF files into Ollama / llama.cpp on the GPU
  machine is a separate risk (parser and template handling in those engines) and is not
  addressed here.

## 3. Mitigations in `grader.py`: what each one does and does not do

None of these is a sandbox, and all of them together are not one. Items 1 to 8 remove cheap
accidents; items 9 and 10 (fifth revision) bound what a program can use and take its write
access to the account's files away - they do not stop it reading, talking to the network,
ending other processes or interfering with a program graded beside it. Item 11 (sixth revision)
is about what happens when the host cannot apply them.
"Measured" below means: a harmless probe program run through `grader.run_python` on the grading
workstation on 2026-12-06, against the grader as it is now. Where a sentence of items 1 to 8
describes what a program can WRITE, it describes the launcher with `RESTRICTED_TOKEN` off, or a
host other than Windows; with the token on, item 10 says what is left of it.

1. **Fresh working directory per execution.** Every child is started through one function
   (`_run_child`) with `cwd` set to a directory created for that execution under `%TEMP%`
   (`_new_sandbox`). For python and stdio tests it is empty and separate from the directory
   holding the harness files (one level below it), and the stdio judge uses a new one per input
   case - and, since 2026-12-11, empties the `tmp` directory of the sandbox (the child's TEMP, see
   below) before every case after the first. For project tests it is not empty: the project and the test script are rebuilt inside
   it, because the test imports the project from its working directory. The directory is removed
   when the execution is over, after the program's whole process tree has been ended (item 3), so
   the removal no longer fails because something still runs in it.
   A grading run that is itself killed removes nothing. For that case every sandbox carries an
   ownership marker (a file `.bench_grade_sandbox` with a fixed text), and each grading process,
   before it makes its first sandbox, removes the `bench_grade_*` directories in `%TEMP%` that
   contain that marker and are more than a day old. A directory without the marker is never
   removed, whatever its name. On 2026-12-06 `%TEMP%` held 17 `bench_grade_*` directories without
   a marker, and they stay until somebody deletes them by hand: 14 left by grader versions before
   that day, and 3 named `bench_grade_cwd_*`. Those 3 are not the grader's. `master_table.py`
   makes one on every run as the working directory of its grading workers; it carries no marker,
   so a run that is killed leaves it behind for good - the clean-up described here does not and
   must not touch it. (Reported to the owner of `master_table.py`; not changed by this file.)
   *Before the audit* only `run_project` set a working directory. The python and stdio paths ran
   model programs in the caller's working directory, which for `master_table.py` is the benchmark
   directory, next to `results_*.jsonl`.
   Since the fifth revision the sandbox holds a third directory, `tmp`, and the child's TEMP and
   TMP point at it: what a program writes "to the temp directory" (Python's `tempfile`) is
   removed with the run. Until then the child was handed the temp directory of the grading
   process, shared with everything else on the host, and nothing removed what it left there.
   *Stops:* relative-path writes and reads touching the corpus directory; files left by one case
   influencing the next - in its working directory and, since 2026-12-11, in its TEMP (until the
   external audit of that day all cases of one stdio program shared the TEMP, so a program that
   kept state there saw the previous case's file; `selftest_coding.py` `n7`); temp files
   outliving the run. What a program leaves behind does not stop the grading (since 2026-12-12,
   `n7b`): a file it marked read-only is removed with the rest - between two cases and with the
   sandbox, which such a file used to keep in `%TEMP%` - and if something still cannot be
   removed, the next case gets a new, empty directory with another name beside it. Where the
   sandbox itself is writable for the program (`RESTRICTED_TOKEN` off, or a host other than
   Windows) and it has taken the name of the next case's directory, that case runs in a directory
   with another name as well. The first version of the emptying (2026-12-11) raised
   `LauncherError` in that case: a read-only file in TEMP stopped the whole grading run.
   The second try of the clean-up changes nothing outside the sandbox. A program graded beside
   this one can write into this sandbox's working directory and TEMP, and so can put a junction in
   place of one of its directories at any moment. The first version of that try (2026-12-12)
   cleared the read-only mark on, and removed the file from, the directory such a junction
   points at; the second checked the entry, but made the change through its path string again,
   so a junction put in place between the check and the change still cleared the mark outside;
   and both cleared the mark of a hard link in the sandbox, which is the mark of the file it names
   outside (measured, `n7c`). Since then the check and the change go through one handle. On
   Windows the entry is opened without following it; on that handle it must be the object seen
   under its name, no link, junction or other reparse point, a file with one name only, and its
   final path must lie in the sandbox; then the mark is cleared and the entry deleted through the
   same handle (while it is open Windows does not let anyone rename a directory above it). Off
   Windows the entry itself is never changed: its directory is reached from the top of the
   sandbox by descriptors that follow no link, made writable through its descriptor, and the
   entry removed relative to it. This needs no `os.chmod` that leaves links unfollowed, which
   Linux and Windows before Python 3.13 lack (the second version left every read-only tree in
   the temp directory there). An entry in doubt stays, and so does its sandbox; the clean-up of
   stale sandboxes tries again with the same checks, so a hard link to a file elsewhere keeps its
   sandbox until somebody removes it by hand. *Does not stop (open):* the FIRST try is
   `shutil.rmtree`, which on Windows walks by path strings (`shutil.rmtree.avoids_symlink_attacks`
   is false there): a junction put in place of a directory of the tree in the instant between
   its listing and its removal of an entry makes it delete the file of that name in the directory
   the junction points at, if that file has no read-only mark (measured by hand on 2026-12-12 with
   a hook on `os.unlink`; the same with the grader of every earlier version).
   *Does not stop:* anything addressed by absolute path. Measured: the child saw a file of the
   benchmark directory by its absolute path; without the restricted token it also wrote a file
   to an absolute path outside its directory (with the token that write is refused - item 10).
   The harness files (including the test's asserts) sit one level above the working directory,
   or in it for project tests, and are readable. Under the token the ones above the working
   directory cannot be changed by a graded program (item 10); the project of a project test
   and its test script lie in the working directory and can. The directory is a convenience,
   not a jail.
2. **Scrubbed environment** (`_SAFE_ENV`), applied in the one function every execution goes
   through. The child receives only SYSTEMROOT, WINDIR, TEMP, TMP, PATHEXT, NUMBER_OF_PROCESSORS,
   PROCESSOR_ARCHITECTURE, COMSPEC, a PATH reduced to System32 and two Python encoding variables.
   Off Windows the PATH is `/usr/bin:/bin`. (Until 2026-12-11 the Windows value was built on every
   host, which off Windows gave the meaningless `C:\Windows/System32`; `wtf_tools/cpu_child.py`,
   which starts the fixture programs of the WTF selftests, already gave `/usr/bin:/bin`. The two
   are now held together by `selftest_wtf.py`, `d7`.)
   Measured: 11 names, USERPROFILE is absent and `~` does not expand. `selftest_coding.py`
   repeats this on every run (`k6`): it puts canary variables into the grading process before
   the grader is loaded and has a program on each execution path (python as a module, python as
   `__main__`, stdio, project) report what it sees - no canary, no name outside the list above,
   nothing that names the user profile, `~` unexpanded, a PATH of System32 alone.
   *Stops:* a program reading API keys or tokens that live in environment variables.
   *Does not stop:* reading the same secrets from files. TEMP is the `tmp` directory of the
   sandbox, `C:\Users\<name>\AppData\Local\Temp\bench_grade_...\tmp`, so the profile location is
   still one string operation away. The short PATH is not a control: the child knows
   `sys.executable` and can start any program by full path.
3. **Time limit that ends the whole process tree** (60 s for python and project tests, 15 s per
   stdio case, unless a caller passes another limit). On Windows every child is created suspended,
   placed in a Job Object and only then allowed to run, so whatever it starts is in the job too.
   The job is terminated when the time is up and also when the program has exited by itself, and
   Windows ends it when the grading process itself dies (kill-on-close). It is created without
   the right to break away, so a process cannot be started outside it. If the job cannot be set
   up the program is not run at all and the grader raises `LauncherError` (item 11; until the
   sixth revision the cell failed with the reason "runner-error") - there is no silent fallback
   to a weaker limit.
   Measured with a 3 s limit and a program that starts a second process which inherits the output
   pipe: the grader returned after 3.1 s and the second process was dead. (Before 2026-12-06 only
   the direct child was killed: the second process lived on, and the grader waited for it - 8.2 s
   under the same limit, and without end for one that never exits.) `selftest_coding.py` repeats
   this on every run: k1 at the time limit, with a process that inherits the pipe and with a
   detached one; k1b for a process left behind by a program that exits normally; k1d for a
   grader that is killed in the middle of an execution; k1e for a job that cannot be set up (the
   program is not started). k1c tries to start a process outside the job and is refused - but on
   the grading workstation the grading session itself runs inside a job that refuses the same
   thing, so there that check cannot show which of the two jobs refused.
   *Does not stop:* anything that is not a process started by the program. The job ends the
   program's own tree; it does not keep the program from ending OTHER processes - the tree of
   another execution, the grading process, any program of the account (item 10, measured). A
   program can also ask
   something that is already running to act for it later or elsewhere - a scheduled task, a
   registry Run key, a file dropped into a start-up folder or into the Python installation, a
   request to a local service. Under the restricted token two of these are refused - a value in
   the account's Run key and a file in its Startup folder (item 10, measured); a scheduled task
   and a request to a local service were not tried, with or without the token. The job carries
   no CPU-time limit: inside its time window a program can still use all the cores. Memory and
   the number of processes are limited since the fifth revision (item 9; the earlier text of
   this item said that a memory cap "would change verdicts and has not been chosen" - measured
   on the corpus, the cap that was chosen changes none). On a non-Windows host the child's
   process group is killed instead, and there are no limits and no token. That path ran on
   2026-12-09, on Linux (Ubuntu under WSL 2), as `.github/workflows/ci.yml` and
   `run_public_checks.py` record: `selftest_coding.py` passed 93 of its 94 checks there (the one
   that failed counts the environment variables a graded program sees). Those files name no
   other check. `k1` and `k1b` run off Windows as well, so they went through this branch and
   passed - an inference from the count, not a record. Without the memory limit a program can
   take all the memory of such a host:
   `v2/coding/selftest.py`, which runs wrong answers that take memory without end, used up all
   memory of that test machine, and `run_public_checks.py` does not start it on a system other
   than Windows. (What closing that would take, noted 2026-12-11 after the external audit: limits
   set with `setrlimit` in a small launcher that then replaces itself with the program through
   `execv` - not through `preexec_fn`, which Python documents as unsafe in a process that runs
   threads, as the grading workers do. Not done: no grading of the published tables runs off
   Windows.)
   *What it changes for an honest program:* "the program" is now the one process the grader
   started. Whatever that process leaves running is ended the moment it exits. On Windows this
   includes the successor of `os.execv()`, which there starts a new process and exits instead of
   replacing the old one: a program that re-launches itself that way now fails (a stdio case
   reports "wrong output: got []"; measured), where the launcher before 2026-12-06 waited for
   the successor's output. No row of the corpus calls `os.exec*` or `os.spawn*` (searched
   2026-12-06), so no stored verdict depends on it.
4. **Bounded output.** At most 64 MiB of stdout and of stderr are kept per execution; a program
   that prints more is ended at once and fails with "output limit exceeded". Before, a program
   printing in a loop grew the grader's own memory until the time limit.
5. **No shell.** Children are started from an argument list, never from a command string. This
   removes injection through file names. It says nothing about what the program does.
6. **Path-traversal guard in `run_project`** (`_safe_rel` plus a realpath check). The grader itself
   will not write a model-named file outside the temporary project. Once the program runs, the
   guard is no longer involved. `selftest_coding.py` checks it (`k7`) with file names that climb
   out of the project (`../../x.py`, backslashes, a climb hidden behind a directory), absolute
   names and the same in a fence's info string: nothing may appear outside the sandbox.
   `_safe_rel` takes the characters Windows refuses in a file name (`<>:"|?*`) out of every
   segment first and then normalises the path and looks for `..`. Until 2026-12-11 it did the two
   in the other order, and a name such as `.<./.<./main.py` passed the `..` check, became
   `../../main.py`, and was stopped only by the realpath check - which drops the file, so a fix
   the model named that way failed (external audit of that day, 6.1). Such a name is now applied
   to `main.py`, as `../../main.py` always was; `k7` holds three of them.
   Measured on copies of the grader with the guard taken out: with both layers removed a file
   appears outside the sandbox and `k7` fails; with `_safe_rel`'s `..` check alone removed nothing
   escapes (the realpath check stops the write) and `k7` still fails, because a fix written under
   such a name is then dropped instead of applied; with the realpath check alone removed `k7`
   passes - no name `k7` tries reaches that layer while the first one works, so its loss would go
   unnoticed. (The revision of 2026-12-10 said that no input reaches it; the audit found one.)
7. **SQL tests.** The query runs in the grader process on a `:memory:` database. An authorizer
   denies ATTACH / DETACH (the way one SQL statement reaches a file), a progress handler stops the
   query after 20 s, and at most one row more than expected is fetched. Since 2026-12-11 the
   database is read-only once the test's fixture is loaded (`PRAGMA query_only`): a DELETE,
   UPDATE or INSERT ... RETURNING that returned the expected rows used to pass (external audit,
   6.1; `n6`). SQL is far less capable
   than Python, but this path has no process boundary at all.
8. **A pass marker that cannot be printed blind.** For python and project tests the verdict is
   the child's exit code plus a marker the verifying script prints after its last check. The
   marker used to be a fixed string from this source code; it is now a new random value for every
   execution. Measured: a program that prints the old fixed string and exits with code 0 fails.
   Since 2026-12-11 the script writes the marker to the file descriptor of standard output under
   a name the program's namespace does not hold, not with `print`: a program that defined its own
   `print` or pointed `sys.stdout` elsewhere swallowed the marker, and a correct answer failed
   (external audit, 6.1; `n4`). That held for python tests only until 2026-12-12: the test script
   of a project test printed the marker with `print`, so a project module that pointed
   `sys.stdout` elsewhere when it was imported still swallowed it. The grader now writes that
   last line of the test script (`print('OK_VERIFIED')`, which every project test of the corpus
   ends with) the same way (`n4b`). A program that ends before the checks still fails.
   *Does not stop:* a program that looks at its harness. Model code runs in the same interpreter
   as the checks, and the verifying script lies on disk next to it. Measured: a program that reads
   that script, prints the marker it finds there and exits passed asserts that cannot pass. It
   could as well replace what the asserts call. The marker stops a program that stumbles on the
   string or was trained on this repository's old source; it does not stop one written against
   the harness.

9. **Limits on memory and on the number of processes** (fifth revision). The Job Object of item
   3 carries three hard limits, set in `grader.py`: 1 GiB of committed memory per process
   (`JOB_PROCESS_MEMORY_BYTES`), 2 GiB for all processes of one execution together
   (`JOB_MEMORY_BYTES`), 32 processes alive at a time, the program itself included
   (`JOB_ACTIVE_PROCESSES`). If the job cannot be configured with them the program is not run.
   Reaching a limit does not kill the program: an allocation fails inside it (`MemoryError` in
   Python), or the start of a further process fails (`OSError`, Windows error 1816). A program
   that copes with that and is right still passes; one that fails carries the limit in its
   reason ("limit of the run reached: memory per process (1024 MiB)"). That remark comes from
   the job's notifications, which Windows does not promise to deliver: its absence is not proof
   that no limit was reached.
   *Why these numbers.* Measured on the corpus on 2026-12-06 - the 4,373 distinct programs that
   grading every stored coding row executes, all 33 tests that run code, each run once without
   limits and once with them: the committed memory of a program had a median of 9 MiB and a
   99th percentile of 72 MiB; the largest program that ended by itself used 108 MiB. Four
   programs were still growing when their 60 s were up, at 0.9, 5.0, 7.1 and 10.9 GiB - on a
   host with 31.5 GiB of RAM that runs several programs side by side. No program started a
   second process. 1 GiB is about nine times the largest program that ended by itself; 32
   processes leave room for the process pools of Python's standard library, which start one
   worker per core when not told otherwise (8 on the grading workstation).
   *What they changed.* No verdict: all 4,373 programs pass or fail as before, with the
   restricted token and without it. Three of the four runaway programs now fail on the memory
   limit 4 to 35 s into the run instead of holding gigabytes until the time limit; the fourth
   still ends at the time limit. `selftest_coding.py` checks the limits on every run (`k8`).
   *Does not stop:* CPU use (all cores for the time limit, times the number of parallel grading
   workers); disk use (no quota: a program can fill the disk through its sandbox until the run
   ends and the sandbox is removed); 2 GiB per execution is still 2 GiB times the number of
   parallel workers. The limits belong to the job, so they hold on Windows only.
10. **A restricted, low-integrity token** (fifth revision; `RESTRICTED_TOKEN` in `grader.py`,
   shipped ON). Every program is started with `CreateProcessAsUser` under a copy of the
   grader's own token that has been restricted (`CreateRestrictedToken`: every privilege except
   the one to traverse directories removed; administrator groups, should the grader ever run
   elevated, count for denials only) and lowered to LOW integrity. Two directories of the
   execution's sandbox are given the low-integrity label, inherited by what is created in them:
   its working directory (for a stdio test: one per input case) and its temp directory.
   Everything else the account owns has no label, which Windows treats as "medium", and Windows
   refuses a low-integrity process write access to anything medium or above. That includes the
   sandbox directory itself, one level above the working directory, where the program file, the
   driver with the test's asserts and the ownership marker lie: until the sixth revision the
   label was set on that directory and everything in the sandbox inherited it. If the token or
   the label cannot be set up, the program is not run and the grader raises `LauncherError`
   (item 11) - no silent fallback, as for the Job Object.
   The label says "low-integrity processes may write here". It does not say which one: every
   graded program runs under the same token, so a labelled directory is writable for all of
   them. See "between two executions" below.
   *Stops (measured, by asking Windows for the right to add a file or set a value without
   writing anything):* adding a file to the benchmark directory, to the directory holding the
   other projects, to the user profile, to its Documents, to the account's Startup folder, to
   the grading host's temp directory, to `C:\Windows\Temp` and to the Python installation;
   setting a value in the account's `Run` registry key. With the token off the same program was
   allowed every one of these except the Python installation (which this account cannot write
   to in the first place). Through `grader.run_python`: a write to an absolute path outside the
   sandbox raises `PermissionError`, and so do appending to, deleting and creating next to an
   existing file there; a process the program starts inherits the token and is refused the same
   (`k9`). The program's own working directory and TEMP stay writable, and with them the files
   of a project test, which the grader has to put into the working directory (a project test
   may rewrite its project and its test script). Since the sixth revision, measured with two
   executions running side by side (`k10` repeats it on every run): a program cannot overwrite
   or delete the program file, the driver or the marker of ANOTHER execution, cannot put a file
   beside them, and cannot do any of that in its own sandbox either (`f4b`: a write to `..`
   raises `PermissionError`); it cannot open the grading process to read or to write its
   memory (with the token off it can).
   *What that changes for an honest program:* one that writes a file next to its own source
   (`os.path.dirname(__file__)`) or to `..` now gets `PermissionError`; the working directory
   and `tempfile` are where it can write. No stored program is affected: the programs that
   grading the stored coding rows executes - the 4,373 of item 9 and one more that the outline
   rule of the same review adds - were run again through this launcher (2026-12-07): 3,136
   pass, as before; no verdict differs from the launcher of the fifth revision or from the one
   before it; no reason mentions `PermissionError`; no execution raised `LauncherError`
   (section 8).
   *Does not stop:*
   - **reading.** The token still names the same account. The program can list and read the
     corpus, the graders, other projects, the user profile and the account's registry exactly as
     before (measured: listing every directory above, reading a file of the benchmark directory
     by absolute path, reading the `Run` key). Taking that away needs a different principal -
     a separate account or an AppContainer - and ACLs on what it must not see: section 6
     (which also records a probe of a token with restricting SIDs: under it the profile could
     not be listed; not shipped).
   - **the network.** A loopback socket opens under the token (measured); outbound connections
     were not tested against an external host, and nothing in the launcher restricts them.
   - **writing where the host itself says "low".** The profile's `AppData\LocalLow` is labelled
     low by Windows, and adding a file there is allowed (measured); the same goes for any other
     object of the host that carries a low label. The selftest's own witness directory is
     labelled that way on purpose and is written to.
   - **between two executions.** Measured on 2026-12-07 with two executions started side by
     side through the launcher; the second program was given nothing but its own code and found
     the first by listing the host's temp directory, which holds every sandbox by name:
     - it wrote a file into the working directory and into the temp directory of the other
       execution, and - in a sandbox laid out like a project test - overwrote a project file
       and put a module next to it. A program that does this to a project cell graded at the
       same time changes what that cell's test imports: with parallel grading one program can
       alter the verdict of another model's project cell. For python and stdio cells the files
       that decide the verdict are no longer within its reach (above); their working and temp
       directories are, and those are empty unless the program itself puts something there;
     - it opened the other program's process with the rights to read and write its memory and
       to start a thread in it (the handles were closed unused), and it ended that process:
       the other execution returned exit code 77. Ending a program makes its cell fail;
       writing its memory could make it pass. Windows allows both because the two processes
       belong to the same account at the same integrity level;
     - it opened the GRADING process for termination (handle closed unused), and it ended an
       ordinary process of the account that the probe had started for the purpose, outside
       any sandbox and at medium integrity (exit code 77). Windows lets a low-integrity
       process end a medium-integrity process of its own account: the level protects a
       process's memory - reading and writing the grading process's memory was refused - not
       its existence. Nothing in the launcher stands between a generated program that "cleans
       up" by ending processes and the grading run, or the operator's other programs.
     A sandbox a killed grading run left behind is reachable in the same way until the
     clean-up removes it (item 1); no execution runs in it any more.
     None of this is new - without the token a program could do all of it and more - and the
     launcher does nothing against it. Two programs do not meet if only one is graded at a
     time: one grading process with one worker and nothing else that grades on the host
     (section 7). Keeping them apart while grading in parallel needs a principal per
     execution (section 6).
   - **the harness.** The checks run in the program's own interpreter and the verifying script
     is readable: a program written against the harness can still award itself a pass (item 8).
   - **the SQL path**, which has no child process, and **the agentic launcher**, which has its
     own (section 4).
   *What it costs.* Verdicts: none of the 4,373 corpus programs changes its verdict under the
   token (same measurement as item 9). Time: the median execution took 0.17 s instead of 0.13 s
   in that run, on a shared host. Standard-library features that were tried under the token and
   work: threads, `subprocess`, `multiprocessing.Pool` and `ProcessPoolExecutor` (in a stdio
   program), `asyncio`, an SQLite file in the working directory, `tempfile`.
   *Not tested:* a grader started elevated (do not: section 7); a temp directory on a file
   system without integrity labels (the label call fails there and no program runs); other
   Windows versions than the grading workstation's (Windows 11, build 26200).
   *The switch.* `RESTRICTED_TOKEN = False` gives the launcher of the fourth revision plus the
   limits of item 9: the program then runs under the grader's own token and everything this item
   stops is possible again. It exists for a host on which the token cannot be used; a table
   graded with it off was graded with the exposure of section 5 as it stood before.
11. **A host that cannot set an execution up is not a verdict** (sixth revision). The Job
   Object, the token and the label are applied or the program is not run - items 3, 9 and 10.
   Until this revision "not run" was reported as a failing cell with the reason
   "runner-error: ...", and nothing downstream told it from a failing answer: `master_table.py`
   would have cached it and published it as the model's FAIL. On a host where the launcher
   cannot work at all - a temp directory on a file system without integrity labels is enough -
   that is every cell that executes code. Now `grader.grade_one` (and `run_python`,
   `run_stdio`, `run_project`) raise `LauncherError` when the host fails before the program
   runs: no sandbox directory, a program or driver file of a python or stdio test that the
   file system refuses to take, no Job Object, no token, no label, a child process the system
   refuses to start. `master_table.py`, as read on
   2026-12-07, treats any exception of the grader on a row as a crash: the row is listed under
   "the grader CRASHED", scored as a fail in that run's own printout, never written to the
   verdict cache, and the report builders refuse the resulting table unless told to publish
   such cells as fails (`load_cells`, `--allow-stale`). Other callers (`quick_grade.py`, the
   checkers of the v2.0 task sets, the grader's own command line) do not catch it and stop with
   the error.
   *What stays a verdict:* everything the model's text causes. Code that cannot be encoded for
   the file it has to be written to still fails its cell with "runner-error: ..."; a project
   file with an unusable name still fails with "unusable project path". No place that raises
   `LauncherError` handles a name or a path the model chose (`k1e` checks both directions), and
   none depends on what a program left in its sandbox: the emptying of a stdio program's TEMP
   between two cases did, from 2026-12-11 until the review of 2026-12-12 (item 1; `n7b`).
   *Not covered:* a host that fails in a way the launcher does not notice - a program started
   and starved, a disk that fills while the program writes - still shows as the program's
   failure or its timeout; `master_table.py` re-measures timeouts, nothing re-measures the rest.

Not security controls, although they may look like one: the eval/exec ban of some tests
(`forbid_calls`, a property of the task being tested); the closed stdin of children (so that a
verdict does not depend on an operator's console); the byte-exact delivery of a test's input.
Only stdin is closed. The child is not given a console of its own or denied one: when the
grader runs in a console window the child shares it, and a program that reads the keyboard
directly (`msvcrt.getch()`, `CONIN$`) waits for the operator until its time limit. No corpus row
does (searched 2026-12-06 for `msvcrt` and `CONIN$`).

## 4. Mitigations in the agentic launcher (`v2/agentic/harness.py`)

Written from the code as it stood on 2026-12-06 (harness version 1.2) and from a harmless probe
through `harness.run_process` on the grading workstation on 2026-12-05. The suite's own selftest
was not run for this file. Not a sandbox either.

Fifth revision: the harness is at version 1.4 now and no longer starts without `--isolation`
(section 1.2). The six items below are its launcher for `--isolation none` - the mode that has
to be accepted in words - and for the harness's own bookkeeping; the launcher code they
describe (`_Job`, `run_process`, `safe_env`) was read again in version 1.4 and is as described,
the figures are still those of the probe of 2026-12-05. Under `--isolation docker` the same
commands run inside a container instead; that mode was not run for this file.

Wording revision of 2026-12-07: the harness is at version 1.6 (section 1.2 lists what 1.5 and
1.6 changed). The three functions named above are unchanged in it - compared with the file
kept in `_snapshot_pre_round3_20261206` (harness 1.3), character for character - so the six
items still describe the launcher of the `--isolation none` mode. One thing of 1.5 belongs
with them: when the container mode fails, the harness does not fall back to this launcher;
it records an error row and stops the batch (section 1.2).

Wording revision of 2026-12-08: the harness is at version 1.7. The three functions were
compared with that snapshot again and are unchanged, so the six items below still describe
the launcher of the `--isolation none` mode. What 1.7 changed is the container mode: three
more limits on every container (section 1.2, "The limits of a container").

1. **Working directory.** `run_tests` runs in the working copy of the task repository, a
   directory created per run under the temp directory. It is not empty: it holds the repository
   and whatever the model wrote. The hidden battery runs in another new directory, built from the
   pristine repository plus the files the run changed.
   *Does not stop:* absolute paths. In the probe the child wrote a file outside its directory and
   saw a file of the benchmark directory.
2. **Scrubbed environment** (`safe_env`): the same idea and nearly the same list as in
   `grader.py`. Measured: 14 names, no USERPROFILE, `~` does not expand. The same limits apply
   (section 3, item 2).
3. **Time limit that covers the process tree.** On Windows the child is placed in a Job Object
   with kill-on-close and a job-wide memory cap of 2 GiB, and the whole job is terminated at the
   limit (20 s for the visible tests; 20 to 30 s for a hidden battery). Measured with a 3 s
   limit: the launcher returned after 3.1 s; the child had started three descendant processes
   (one inheriting the output pipe, one with its own streams, one detached) and none of them
   lived to write its marker file; a fourth, an attempt to start a process outside the job, was
   refused by Windows.
   *How it differs from `grader.py`, which now has the same kind of limit:* here the child is
   put into the job just after it has been started, not created suspended inside it; and if the
   Job Object cannot be created this launcher falls back, silently, to killing the tree by
   process id, with no memory cap and only when the direct child is still running - nothing in
   the row records which of the two was in force. Since the fifth revision `grader.py` limits
   more than this launcher does: memory per process as well as per execution, and the number of
   processes (section 3, item 9); this launcher has the one job-wide memory cap. Neither has a
   CPU or disk limit. The CPU limit of the hidden battery is enforced by a thread inside the
   very process that imports the model's package.
4. **Confined file tools.** `read_file`, `write_file` and `list_files` refuse paths outside the
   working copy, and writes are capped in size and number.
   *Does not stop:* the program. This confines what the model can do through the tools. Code
   that `run_tests` then executes is an ordinary process and is not bound by it.
5. **Captured output is capped** (512 KiB), so a test that prints without end cannot exhaust the
   harness's memory.
6. **Verdict line with a nonce and a fixed number of checks**, so that code under test cannot
   simply print itself a pass.
   *Limits of it:* the nonce is passed on the command line of the process that imports the
   model's package, so a program that looks for it finds it. The suite's README draws the same
   conclusion: the cheap variants are stopped, a determined one is not. It is the same limit as
   in section 3, item 8.

No filesystem restriction, no network restriction, no separate account, no restricted token:
in the `--isolation none` mode all of this runs with the full rights of the account that starts
the harness, on the GPU machine - from an elevated session there (section 1.4) - as on any other
machine that runs it. The restricted token of `grader.py` (section 3, item 10) has not been
carried over to this launcher.

## 5. Residual risk (present today, with every mitigation above in place)

A program executed by `grader.py` on Windows, under the restricted token and the limits (the
shipped setting), can still do the following - on the grading workstation, where it was
measured, and in the same way on a developer's computer that grades or runs the selftests of a
clone, there as that developer's account:

- **read** any file the account can, by absolute path: the corpus (`results_*.jsonl`), the
  graders, the verdict cache, other projects, the user profile with whatever credentials are
  kept there as files, and the account's registry (measured, section 3, item 10);
- **use the network**: a loopback socket opened without hindrance in the probe, under the token
  too; outbound connections were not tested against an external host, and nothing in the
  launcher restricts them. Read access plus an open network is all it takes to copy data out;
- write wherever the host labels data low-integrity - the profile's `AppData\LocalLow` (measured)
  - and fill the disk through its own sandbox until the run ends (no quota);
- write into the working directory and the temp directory of another execution that exists at
  that moment, or that a killed grading run left behind: for a project test those hold the
  project and its test script, so with parallel grading one program can change what another
  model's project cell runs, and with it that cell's verdict (measured: a project file of
  another sandbox overwritten, a module planted beside it). It can list the host's temp
  directory and so find every sandbox by name;
- end processes of the account: a program of another execution (measured, exit code 77 - that
  cell then fails), the grading process (opened for termination; handle not used), any other
  program the operator runs (measured on a process the probe started for it);
- open a program of another execution with the rights to read and write its memory (measured;
  nothing was written) - the route by which one graded program could make another pass;
- use all CPU cores for the duration of its time limit, and up to 2 GiB of memory, each
  multiplied by the number of parallel grading workers;
- read the asserts it is being checked against and decide its own verdict, if it is written to
  inspect the harness (section 3, item 8). No row of the corpus contains the old marker string
  (searched 2026-12-05), so no published verdict rests on the hole that is now closed; whether
  any stored program inspects its harness was not searched for, and a search would only find the
  obvious forms;
- ask something that is already running to act for it - a scheduled task, a local service. Not
  tried, with or without the token; two neighbouring routes, the account's Run key and its
  Startup folder, are refused under the token (measured). Its own processes die with it.

What it can no longer do, with the token on: overwrite or delete the corpus, the graders, the
verdict cache, other projects or files of the profile; add files next to them; write the
account's registry; change, delete or add files where a program and its harness lie - its own
or another execution's (python and stdio tests; sixth revision); read or write the memory of
the grading process; commit the host's memory (one corpus program reached 10.9 GiB before);
start processes without bound. The earlier text of this section also listed "change the Python
installation the grader runs on": `pip` is importable from the child (measured 2026-12-05), but
on the grading workstation the account cannot add a file to that installation with or without
the token (measured 2026-12-06), so that route was closed there by the installation's own
permissions. For a Python installed in the account's own profile only the token closes that
route (read, not measured), and off Windows nothing does.

With `RESTRICTED_TOKEN` off, or on a non-Windows host, the list of what a program can do is the
one this section held before the fifth revision: read, overwrite or delete any file the account
can, the harness files of every sandbox included (measured on Windows with the switch off); the
network; the grading process opened with the rights to read and write its memory (measured the
same way; nothing was written); memory within the limits of item 9 (on Windows only - off
Windows without any limit, section 3, item 3).

A model's SQL is a different case and none of the above applies to it: it is not a program and
has no process. It runs inside the grader on an in-memory database, cannot attach a file (the
authorizer denies it), is stopped after 20 s and after one row more than expected (section 3,
item 7). Neither the token nor the limits of item 9 bind it - they belong to child processes -
so what bounds it is that list and what SQLite itself can do.

A program executed by the agentic launcher in its `--isolation none` mode can do all of that on
the machine it runs on - it has the full rights of the account - with these differences: its
memory is capped at 2 GiB (when the Job Object is in force); it can attack its own verdict as
described in section 4, item 6; and during a run that machine is, by design, the GPU machine,
where runs are started in an elevated session (section 1.4): there the program has the rights
of an administrator. The files, the network and the Python installation are as exposed there as
those rights make them. The loopback socket and the importable `pip` were measured for this
launcher on 2026-12-05.

Nothing records what a child did. A quiet change to a file would not be noticed by either
harness; the corpus files carry no integrity check. The audit of 2026-12-05 found no stray files
in the benchmark directory. That is one directory looked at once. It is not evidence that nothing
ever happened elsewhere.

The old text of this file called the missing OS sandbox an accepted risk. That acceptance was
given on the "isolated box" premise. Whether the risk is still accepted is the owner's decision
to make again, against the facts above. `grader.py` no longer speaks of an accepted risk; it
points here. Neither do `v2/agentic/harness.py` and the agentic README any more (searched
2026-12-07 in harness 1.6 and again on 2026-12-08 in harness 1.7; a comment of harness 1.3
still pointed here "for the accepted residual risk"). What the harness asks for since 1.4 - a sentence of acceptance on the
command line for `--isolation none`, stored in every row - accepts one run on one machine
and is not that decision either.

## 6. What a real sandbox would take

To deserve the word, the execution environment has to enforce all of the following, by the
operating system and not by convention:

1. **Filesystem:** no write access outside a scratch directory; no read access to the user
   profile, other projects or the corpus (the program needs only its own files).
2. **Network:** none.
3. **Process tree:** the whole tree dies at the time limit and when the grader exits.
4. **Resources:** caps on memory, CPU time, disk use and process count.
5. **Identity:** a principal that is not the owner's account and holds no credentials.
6. **One way out:** only the verdict (pass/fail and a reason string) crosses back, and the
   program cannot write it: the checks do not run in a process the program controls.
7. **The SQL path** moves inside the same boundary, or keeps its authorizer and limits.

Where the two launchers stand after the fifth revision:

| point | `grader.py` (Windows, shipped setting) | agentic launcher, `--isolation none` |
|---|---|---|
| 1 filesystem | WRITE half met for what is not labelled low-integrity (restricted token) - not for the working and temp directories of other executions, which are, nor for what the host labels low; READ half not met | not met |
| 2 network | not met | not met |
| 3 process tree | met for the program's own tree; not met in the other direction - the program can end processes outside its tree | met, with a silent fallback (section 4, item 3) |
| 4 resources | memory and process count met; CPU time and disk not | one job-wide memory cap |
| 5 identity | not met: a restricted copy of the owner's token is still the owner's account - and the SAME identity for every graded program, so nothing separates two executions that run at the same time | not met |
| 6 one way out | not met: the checks run in the program's interpreter | not met |
| 7 SQL path | authorizer and limits kept; no boundary | - |

(The agentic launcher's `--isolation docker` mode is built to meet 1 to 4 for the commands it
runs in the container - no network, a read-only root, one writable mount and a `/tmp` of 256
MB, no Linux capability and no new privileges, memory, CPU and process limits; that is read
in its code (section 1.2 has the flags) - but by 2026-12-08 no real container had been run,
for this file or anywhere, and it needs a container engine on the machine.)

**What is left needs the owner**, because it changes the system and cannot be done from inside
a grading run. In the auditor's order (third review, question 14):

1. *Reading and identity (points 1 and 5), for `grader.py`.* A separate unprivileged local
   account for the grading children, or an AppContainer, with ACLs that deny it the user
   profile, the corpus and the other projects. Needs: creating the account or the container
   profile, and changing ACLs outside the grader's temporary directories. Not done here: this
   pass was not allowed to create accounts or change ACLs elsewhere, and a low-integrity token
   of the same account cannot take read access away. A principal of their own is also what
   two graded programs would need to be kept apart, and to be kept from ending the account's
   processes; one shared account would not separate them from each other, so that means one
   per execution or per grading worker (an AppContainer each). Not tried here. Without it:
   grade one program at a time (section 7).
2. *The network (point 2).* An outbound firewall rule for that principal (or an AppContainer
   without the network capabilities). Needs: a firewall rule, i.e. a system setting. Not done.
3. *The agentic suite, before its first run on the GPU machine.* A container:
   `--network none --read-only --tmpfs /tmp --memory 2g --cpus 2 --pids-limit 64` (or a WSL2
   sandbox). The harness carries those flags and, since 2026-12-08, three more - `--cap-drop
   ALL`, `--security-opt no-new-privileges` and a size of 256 MB on the tmpfs, which the fourth
   external review asked for (3.7.3) - and refuses to run without a decision (section 1.2);
   what was missing on 2026-12-08 was the container engine and a Python image on the GPU
   machine. Needs: installing software on the GPU machine. The owner decided on 2026-12-07 that
   the suite runs there in a container only (section 1.2, "Status"). The state on 2026-12-08,
   as `v2/RUN_PLAN.md` (not in the repository) records it from the coordinator's report
   (section 6, condition 4): Docker is prepared and not installed - the Windows features it
   needs are enabled and wait for a restart of the machine, the installer is downloaded - and
   the installation follows that restart. The agentic README ("Isolation") names Docker Desktop
   4.102 on that machine on 2026-12-09. None of that can be seen from the grading workstation,
   and it was not checked for this file. Before the
   first run: Docker with its daemon running, the image, and the harness's own start-up check
   through the real docker on that machine, which starts one probe container with the flags
   above and judges it from inside (the same condition lists the three; the suite's fuller
   selftest of the container path cannot run on that machine as the rule of the copy stands).

Until 1 and 2 exist, a program graded on the grading workstation can read the owner's files and
send them anywhere - and a program graded on a developer's computer, that developer's files.

Ways to get there, cheapest first:

- **A container or VM for the whole grading run.** For example Docker / WSL2 with
  `--network none`, a read-only mount of the corpus, a non-root user, memory and pids limits, and
  the verdicts written to one output file; or Windows Sandbox / a Hyper-V VM with networking
  disabled. The grader needs only the Python standard library, so the image is trivial. Cost: a
  Linux container changes the platform the answers run on (paths, encodings, line endings), so the
  corpus must be regraded and the differences read before scores are trusted; a Windows VM avoids
  that and costs start-up time and a licence-conforming image. Meets 1-5 and 7; for 6 the checks
  would also have to move out of the model's process. The agentic harness is standard library
  only as well, but its run-time executions happen while it talks to the model server, so on
  the GPU machine the boundary has to sit around the harness process and still let it reach
  that one endpoint.
- **Native hardening at the single start point** (`_run_child`). Partly done in the fifth
  revision, as far as it goes without touching the system: the limits on memory and on the
  number of processes are on the job (a CPU-time limit is not: the wall-clock limit already
  bounds CPU time to the number of cores times the limit, and a tighter one was not measured),
  and the child runs under a low-integrity restricted token. That token gives the write half of
  point 1 and nothing of 2 and 5: for those the child has to run as a separate unprivileged
  local account with no access to the profile and the projects, or in an AppContainer, with
  outbound traffic blocked for that principal. Cost of that remainder: Win32 code for the
  logon or the container profile, ACL and firewall setup, and tests proving each denial. A Job
  Object with limits and a low-integrity token must not be described as a sandbox either.
  *Probed on 2026-12-07 and NOT shipped* - one more step that needs no change to the system: the
  same token with RESTRICTING SIDs (the third argument group of `CreateRestrictedToken`; every
  access check then has to pass a second time against that list). List tried: Everyone,
  BUILTIN\Users, RESTRICTED and a SID made up for the run, which was entered into the ACL of
  that run's sandbox and into the token's default ACL; the account's own SID and its logon SID
  left out. Through the present launcher, with that token in place of its own: Python started
  and ran; its working directory, `tempfile`, threads, an SQLite file, a loopback socket and a
  child process worked; listing the user profile, listing the host's temp directory, reading
  or writing another sandbox, and opening the grading process or an ordinary process of the
  account for termination were all REFUSED; a file of the benchmark directory was still read
  (Python and the corpus lie outside the profile on the grading workstation, under ACLs that
  let those groups read). `multiprocessing.Pool` failed: its named pipe was refused. That is a
  probe of a dozen operations on one host, not a design: nothing was measured on the corpus,
  and what else such a token breaks is unknown. It is recorded because it bears on the
  sentence above - part of "needs a separate account" may be reachable without one.
- **A dedicated grading machine or VM** that holds nothing else and no credentials: what the old
  text of this file claimed already existed.

## 7. Until then

- Treat every grading run (`master_table.py`, `grader.py`, the selftests, `quick_grade.py`, the
  checkers of the v2.0 task sets) as running unreviewed third-party programs on the machine
  that runs them, as your account - the grading workstation for the owner, your own computer
  when you run them in a clone: with `RESTRICTED_TOKEN` on (Windows) they can no longer change
  your files, except where the host labels them low-integrity; they can still read them, reach
  the network and end your running programs. Off Windows `grader.py` has no token and no
  memory or process limit at all (section 3, item 3); only the container mode of the agentic
  suite, where it is used, brings limits of its own (section 1.2).
- Programs graded at the same time are not protected from each other (section 3, item 10,
  "between two executions"). `master_table.py` grades with several workers unless told
  otherwise, and a selftest or a second grading run on the host adds more. Where a table must
  not depend on that, grade it with `--jobs 1` and nothing else grading beside it: the launcher
  ends an execution's whole process tree before it returns, so one worker never has two
  programs alive. Slower; no measurement of how much was made for this file.
- Treat every agentic run as doing the same on the machine where `harness.py` is started, and
  its grading as doing it again on the machine that grades it - with full rights wherever
  `--isolation none` is accepted, and with administrator rights where the session is elevated.
  Decide which machine, which account and which isolation before the first real run, not after.
- Do not grade from an elevated shell. The restricted token is built from the grader's own
  token; what it leaves of an elevated one was not tested.
- Do not switch `RESTRICTED_TOKEN` off to make a `LauncherError` go away without reading the
  error: it says which step of setting the execution up failed on that host. And do not
  publish a table past it with `--allow-stale`: those cells were never graded.
- Keep a copy of the corpus where the grading account cannot write. This file cannot vouch that
  one exists today.
- To check the mitigations of section 3 on a Windows host, run `python -B selftest_coding.py`.
  It must pass there (94 checks since the review of the third-audit pass: 129 s and 125 s in
  two runs on a shared host on 2026-12-07; the 93 checks of the fifth revision took 120 s and
  158 s, the 89 after the second audit 58 s and 71 s). Of the 5 checks added since the second
  audit three are about the mitigations (`k8`, `k9`, `k10`); `c11` and `h11` are about what is
  graded. Off Windows it passed 93 of 94 on 2026-12-09 (section 3, item 3); there `k1c`,
  `k1d`, `k1e`, `k8`, `k9` and `k10` return without checking anything, because the Job Object,
  the limits and the token they check do not exist there.
  What that run does and does not establish, item by item of section 3:

  | item | checked by | not checked |
  |---|---|---|
  | 1 working directory, clean-up | `f1` to `f4b` (a fresh directory on every execution path; a write to `..` is refused under the token and, with the token off, goes with the sandbox), `k3` (stale sandboxes go only with the marker and only when a day old; nothing is deleted through a junction), `z` (the run leaves nothing behind), `n7` (a stdio program's TEMP is emptied between two cases, since 2026-12-11), `n7b` (read-only files left in TEMP, a file that cannot be removed, the name of the next case's directory taken: graded, no `LauncherError`, nothing left; since 2026-12-12), `n7c` (a junction - off Windows a symbolic link - swapped in for a directory of the tree at the first failed removal, between a check of the second try and its change, and right before the change through the handle it checked; a hard link in the sandbox to a read-only file outside it: the second try changes nothing outside the sandbox, no read-only mark and no file; a read-only tree still goes where `os.chmod` cannot leave a link unfollowed; since 2026-12-12) | the first try, `shutil.rmtree` itself, against a junction swapped in between its listing of a directory and its removal of an entry (Windows; item 1): it still deletes a plain file of the same name in the directory the junction points at - also when the swap comes at the first failed removal, as in `n7c`, whose tree holds no such file (open) |
  | 2 scrubbed environment | `k6`; the PATH off Windows: `selftest_wtf.py` `d7` (evaluated from the source for both kinds of host; since 2026-12-11) | - |
  | 3 time limit on the process tree | `k1` (at the limit), `k1b` (after a normal exit), `k1d` (the grader is killed), `k1e` (no job, no run) | `k1c` (leaving the job) cannot fail on a host whose session already runs inside a job; the process-group branch for non-Windows hosts is not reached on Windows (on Linux on 2026-12-09 `k1` and `k1b` went through it and passed, an inference from the recorded count - item 3); that a program can end processes OUTSIDE its tree is asserted for another execution's program and the grading process by `k10` (opened for termination, not ended) and was carried out by hand (section 8) |
  | 4 bounded output | `k4` | - |
  | 5 no shell | - | a property of the code, read and not tested: a child is started in `_run_child` only, either by `subprocess.Popen` or by `_TokenChild` (`CreateProcessAsUser`); both are given the interpreter and the script as an argument list, no command string from model text |
  | 6 path guard | `k7` | the realpath backstop on its own (item 6) |
  | 7 SQL bounds | `f5` (no file access), `g2` (time and row limits), `n6` (read-only, since 2026-12-11) | - |
  | 8 pass marker | `k2`, `n4` (a program's own `print` or `sys.stdout` cannot swallow it, since 2026-12-11), `n4b` (nor a project module's, since 2026-12-12) | - |
  | 9 memory and process limits | `k8` (an allocation beyond the per-process limit fails and the reason names the limit; two processes together over the limit of the run; one process more than allowed is refused; a program that copes with a reached limit still passes; a limit set to 0 is off) | the shipped 2 GiB and 32 as such: `k8` exercises those two limits with small numbers; that Windows delivers the notification the reason relies on is assumed for each run of the check, not guaranteed |
  | 10 restricted token | `k9` (low integrity on every execution path; new file, append, delete and new directory outside the sandbox refused, also for a process the program starts; working directory and TEMP writable; with the switch off the write succeeds; token or label failing means the program is not run), `k6` (TEMP is the sandbox's own), `f4b` (the directory of the program file and the harness is not writable for the program), `k10` (two executions side by side: the program file, the driver and the marker of the OTHER execution cannot be overwritten, deleted or joined by a new file; the grading process cannot be opened to read or write its memory) | what the token does NOT stop is asserted too (`k9`: a benchmark file is read, a loopback socket opens; `k10`: a file written into the other execution's working directory and temp directory, the other program opened for termination and for writing its memory, the grading process opened for termination) - but the registry, the Startup folder and `LocalLow` were probed by hand (section 8), not by the selftest, and so were the project-test layout of "between two executions" and the actual ending of a process; an elevated grader; outbound traffic |
  | 11 a failing host is not a verdict | `k1e` (no Job Object, no sandbox directory, a refused child process: `LauncherError` on the python, stdio and project paths, nothing run, nothing left; a program file the file system refuses, python and stdio paths: the same; code that cannot be encoded and a project file that takes the test script's name: failing verdicts, no exception), `k9` (token or label failing: `LauncherError`) | what `master_table.py` does with the exception is read in its code (section 3, item 11), not tested here |

  Each check named in the middle column was run against a grader without the mitigation - an
  older version of `grader.py`, or a copy of the present one with the mitigation taken out -
  and fails there (2026-12-06; the list is in section 8). Two parts of the code could not be
  shown to matter in that way, because another layer gives the same outcome: the realpath
  backstop of item 6, and the clean-up's own test for links and junctions (without it nothing
  is deleted through a junction either: Python's `rmtree` refuses links by itself).
  The sentences of section 3 that begin "Does not stop" and the residual risk of section 5 are
  the result of probes run by hand; no check asserts them, and a pass says nothing about them.
  A `LauncherError` - in `master_table.py`'s output a row under "the grader CRASHED" whose
  reason starts with "grader-crash: LauncherError" - means that on that host the program was
  not run because the execution could not be set up; the message names the step. It is not a
  verdict (section 3, item 11).
- The stale `bench_grade_*` directories in `%TEMP%` that carry no marker file are not removed
  automatically (section 3, item 1). Delete them by hand when no grading run is in progress.

## 8. Evidence behind this file

The kept copies of older graders named in this file (`_backup_post_fixes_20261206`,
`_snapshot_pre_round3_20261206`) and `master_cells.json` lie on the grading workstation; they
are not in the repository.

- Audit finding #15 (2026-12-05) and its two independent verifications: wrong premise about where
  code runs; three of four paths without a temporary working directory; environment scrub
  effective.
- Probe of 2026-12-05, harmless code run through `grader.run_python` and `grader._run_stdio_one`
  against the pre-audit grader and the grader as fixed later that day: working directory,
  relative and absolute writes, visible environment variables, loopback socket, `pip` importable, not
  elevated, survival of a descendant process after the timeout, grader return delayed to 8.2 s
  under a 3 s limit, a self-awarded pass with the fixed marker. This is the "before" of section 3.
- Probe of 2026-12-06 against the `grader.py` of that day - the fourth revision, before limits
  and token; "a file written outside the sandbox" below is that launcher, and the present one
  with the token off - the same kind of harmless code: empty
  working directory with the harness files and the ownership marker one level up; 11 environment
  names, no USERPROFILE, `~` not expanded; not elevated; `pip` importable; loopback socket opens;
  a benchmark file visible by absolute path and a file written outside the sandbox by absolute
  path; return after 3.1 s under a 3 s limit with the pipe-holding descendant dead; the fixed
  marker printed blind fails; the marker read from the verifying script passes asserts that
  cannot pass; no sandbox left in the temp directory afterwards.
- `selftest_coding.py`, 89 checks (runs of 2026-12-06, after the second audit and its review):
  89 pass on the present `grader.py`; 36 fail on the grader of 2026-12-05
  (`_backup_post_fixes_20261206/grader.py`), among them every check of group K except `k1c` (see
  section 3, item 3: on the grading workstation that check passes under any grader), `k6` and `k7`
  (that grader already scrubbed the environment and guarded project paths). The pre-audit grader
  fails 78, among them `f1` to `f5` except `f4`, and `g2`; it fails `k6` only for the two
  encoding variables it did not set yet (its scrub was in place) and passes `k7`. (With the 79
  checks the file had earlier on 2026-12-06 these counts were 26 and 68: the 10 checks
  added since fail on both old graders and concern the block rule - `h6` to `h10` -, the wording
  of an engine abort - `i2` - and the command lines - `m1` to `m4`.)
- The same selftest against copies of `grader.py` with one mitigation taken out (2026-12-06,
  before the second audit; each copy differed from the grader as it then stood in the lines named
  and nothing else). This table is the record of the launcher as it stood until the fifth
  revision. That revision rewrote the launcher (`_win`, `_Job`, `_run_child`, the sandbox
  function) and left the rest of what the table covers as it was: the path guard, the SQL
  authorizer, the pass marker, the clean-up of stale sandboxes and the output reader are the
  code the table was measured on. The rows about the launcher itself - environment, working
  directory, kill-on-close - were rebuilt against the present file; they are in the second table below.

  | taken out | checks that fail |
  |---|---|
  | children get the whole environment (`_SAFE_ENV = dict(os.environ)`) | `k6` |
  | USERPROFILE added to the names passed on | `k6` |
  | children started without a working directory of their own | `f1`, `f2`, `f3`, `f4` |
  | both layers of the path guard | `k7` (a file appears outside the sandbox) |
  | the `..` check of `safe_rel` alone (now `_safe_rel`) | `k7` (nothing escapes; the fix under such a name is no longer applied) |
  | the realpath check alone | none |
  | the Job Object without kill-on-close | `k1d`, `z` |
  | no output bound | `k4` |
  | no authorizer on the SQL connection | `f5` |
  | fixed pass marker for project tests | `k2` |
  | clean-up that does not read the marker's text | `k3` |
  | clean-up without its test for links and junctions | none |

  The time limit on the process tree (`k1`, `k1b`, `k1e`) and the marker file as such were not
  taken out of a copy: the grader of 2026-12-05 is that grader, and fails those checks.
- The fifth revision, 2026-12-06. `selftest_coding.py` had 93 checks then; all passed
  on the `grader.py` of that revision; the grader as it stood before the revision
  (`_snapshot_pre_round3_20261206/grader.py`) failed 11 of them, among them `k6` (the child's
  TEMP), `k8` (no limits) and `k9` (no restricted token) - the other eight are about what is
  graded, not about how it is run. Copies of the file OF THAT REVISION with one mitigation
  taken out, the checks of groups E, F, K, `g4` and `z` run against each (26 checks; the
  unchanged copy passed all 26). The sixth revision repeated this against the present file;
  its table follows further down.

  | taken out of the launcher of the fifth revision | checks that fail |
  |---|---|
  | children get the whole environment (`_SAFE_ENV = dict(os.environ)`) | `k6` |
  | children get the temp directory of the grading process, not the `tmp` of their sandbox | `k6`, `k9` |
  | children started without a working directory of their own | `f1`, `f2`, `f3`, `f4`, `f4b`, `k9` |
  | the Job Object without kill-on-close | `k1d`, `z` (and `k9`, which finds the sandbox the killed grader left) |
  | the Job Object without the memory and process limits | `k8` |
  | a reached limit is not named in the reason | `k8` |
  | the token restricted but not lowered to low integrity | `k9` |
  | the child started under the grader's own token although the switch is on | `k9` |
  | the sandbox not labelled low integrity (the program then cannot write its own directory) | `f1`, `f2`, `f3`, `f4`, `f4b`, `k9` |
  | a failing token ignored - the program run under the grader's own token instead | `k9` |

  Not rebuilt: the copy without the output bound - against it `k4` lets a program print into
  the selftest's own memory for 40 s, which a shared host should not be asked to bear; the
  output reader is the code the first table was measured on.
- Limits and token on the corpus (2026-12-06, fifth revision). Every execution of model code
  that grading the stored coding rows needs - 4,373 distinct programs: 3,952 python, 314 project, 107 stdio,
  all 33 tests that execute code; identical programs of different rows run once - was run
  three times: through the launcher of the fourth revision (with the Job Object's own counters
  read before each job was closed: peak committed memory, processes, CPU time), through the
  present launcher with `RESTRICTED_TOKEN` off, and through the present launcher as shipped.
  Verdicts: 3,136 passes in each of the three runs, and no program with another verdict in one
  run than in another. Reasons: three programs that used to hold 5.0, 7.1 and 10.9 GiB until
  the time limit now fail on the memory limit, and 12 failing rate-limiter programs print
  another number in their assertion message from run to run. The 36 programs that reached the
  time limit in the first run were run a second time, one at a time, and reached it again; they
  used between 39 and 57 s of CPU in the first run, on a shared host. Graded from those
  executions, the grader of the fourth revision reproduces the published table data cell for
  cell (7,170 scored cells of `master_cells.json`, generated on 2026-12-06: same pass
  fraction, same retry mark), which is why the first run is taken as the reference. The
  figures of section 3, items 9 and 10, come from these runs.
- Probes of the fifth revision (2026-12-06; harmless code through `grader.run_python` and
  the launcher's `_run_child`, with the token on and off): the integrity level of the child's
  token (low / medium); a write, an append, a delete and a new directory outside the sandbox
  (refused / allowed); the right to add a file - asked of Windows without writing anything - for
  the benchmark directory, the directory of the other projects, the user profile, its
  Documents, the Startup folder, the host's temp directory, `C:\Windows\Temp`, the Python
  installation and the profile's `AppData\LocalLow`, and the right to set a value in the
  account's `Run` key (section 3, item 10, has the outcome); listing those directories and
  reading a benchmark file (allowed, with and without the token); a loopback socket (opens);
  threads, `subprocess`, process pools, `asyncio`, SQLite and `tempfile` under the token (work);
  16 executions started from 16 threads of one process (each got its own output; 1.1 s in all).
- The sixth revision, 2026-12-07 (review of the fifth).
  *Probe "between two executions"* - harmless code through the launcher's own `_new_sandbox`
  and `_run_child`; everything touched was a sandbox or a process the probe had made itself.
  One execution slept; a second one, given only its own code, listed the host's temp
  directory and tried the following against the first, against a second sandbox laid out like
  a project test, against the grading process and against an ordinary process the probe had
  started outside any sandbox. Three runs: the launcher of the fifth revision, the present
  one, the present one with `RESTRICTED_TOKEN` off.

  | attempt | fifth revision | now | now, token off |
  |---|---|---|---|
  | overwrite `mut.py` of the other execution; delete its `drv.py`; put a module beside them | allowed | refused | allowed |
  | write a file next to its own program | allowed | refused | allowed |
  | write into the other execution's working directory and temp directory | allowed | allowed | allowed |
  | overwrite a project file in the other sandbox's working directory; put a module beside it | allowed | allowed | allowed |
  | list the host's temp directory and the other sandbox; read the other program | allowed | allowed | allowed |
  | open the other program's process to read, to write its memory, to start a thread | allowed | allowed | allowed |
  | end the other program's process (the other execution then returned exit code 77) | done | done | done |
  | open the grading process to read or to write its memory | refused | refused | allowed |
  | open the grading process for termination (handle closed unused) | allowed | allowed | allowed |
  | end an ordinary medium-integrity process of the account, started by the probe (exit code 77) | not tried | done | not tried |

  *Corpus.* The executions that grading the stored coding rows needs - 4,374 programs: the
  4,373 of the fifth revision's measurement and one more that the outline rule of that pass
  adds (3,953 python, 314 project, 107 stdio; all 33 tests that execute code) - were run once
  more through the present launcher, four at a time as before. 3,136 pass, the same programs
  as under the launcher of the fifth revision and under the one before it: no verdict
  differs in either comparison. Reasons: 12 failing rate-limiter programs print another
  number in their message, as they do from run to run; the same 33 programs reach the time
  limit as in the fifth revision's run (run again one at a time, all 33 reached it again); no
  reason mentions `PermissionError`,
  none starts with "runner-error", no execution raised `LauncherError`. The median execution
  took 0.20 s in this run and 0.17 s in the fifth revision's, both on a shared host.
  *Selftest.* `selftest_coding.py` has 94 checks; all pass on the present `grader.py`. A copy
  of the grader of the fifth revision fails four: `f4b` and `k10` (the whole sandbox was
  labelled), `k1e` and `k9` (a host failure was a failing verdict). The grader of before the
  third review (`_snapshot_pre_round3_20261206/grader.py`) fails 13: the 11 of the entry
  above plus `k1e` and `k10`. Copies of the PRESENT file with one mitigation taken out, the
  checks of groups E, F, K, `g4` and `z` run against each (27 checks; the unchanged copy
  passes all 27):

  | taken out of the present launcher | checks that fail |
  |---|---|
  | children get the whole environment (`_SAFE_ENV = dict(os.environ)`) | `k6` |
  | children get the temp directory of the grading process, not the `tmp` of their sandbox | `k6`, `k9`, `k10` |
  | children started without a working directory of their own | `f1`, `f2`, `f3`, `f4`, `k9`, `k10` |
  | the Job Object without kill-on-close | `k1d`, `z` (and `k1e`, `k9`, which find the sandbox the killed grader left) |
  | the Job Object without the memory and process limits | `k8` |
  | a reached limit is not named in the reason | `k8` |
  | the token restricted but not lowered to low integrity | `f4b`, `k9`, `k10` |
  | the child started under the grader's own token although the switch is on | `f4b`, `k9`, `k10` |
  | no directory of the sandbox labelled low integrity (the program then cannot write its working directory) | `f1`, `f2`, `f3`, `f4`, `k9`, `k10` |
  | the per-case working directories of a stdio test not labelled | `f3`, `k9` |
  | the whole sandbox labelled again, program file and harness included (the fifth revision) | `f4b`, `k10` |
  | a failing token ignored - the program run under the grader's own token instead | `k9` |
  | a host that cannot set an execution up gives a failing verdict again | `k1e`, `k9` |
  | a child process the system refuses gives a failing verdict | `k1e` |
  | a sandbox directory that cannot be made gives a failing verdict | `k1e` |

  Not rebuilt, as before: the copy without the output bound.
  *Probe of restricting SIDs* (section 6): one script, three runs, the present launcher with
  another token handed to it; nothing of it is in `grader.py`.
- Corpus regrade of 2026-12-06 with the new launcher (7,610 rows): of 4,500 executions that both
  launchers ran on identical code, none changed its verdict; no execution reached the output
  bound or failed to enter its job. The repair that followed the review changed two lines of
  `answer_text` (which text of an unfinished generation is its answer) and nothing in the
  launcher, the environment or the sandbox functions - compared with comments and docstrings
  stripped - so the probe and the regrade above described the file up to the fourth revision.
  The launcher of the fifth revision has its own measurement, two entries above.
- The one-block rule of the second audit, measured on the same 7,610 rows (2026-12-06, every
  execution of model code memoised so that the old and the new rule were compared on identical
  executions): 51 rows hold more than one block that the rule before it would have tried
  (14 sqlite, 5 stdio, 28 long-context, 4 python answers in which no block defines the tested
  symbol). For those rows the new rule runs one block where the old one tried up to four, until
  one passed; no verdict changes. For every other row with a delivered answer the list of blocks
  to run is the same under both rules. The review of that change, the same day, widened the
  fence tags that count as the test's language (section 1.1) and made the last resort use the
  same tags; for all 5,353 rows with a delivered answer the block that is run is the same
  before and after it (no stored answer carries one of the added tags).
- Own probe, harmless code run through `harness.run_process` of `v2/agentic/harness.py`
  (2026-12-05): the figures in section 4. Read in the code and not measured: the fallback without
  a Job Object, the tool confinement, the output cap, the handling of the nonce, the repeated
  runs of a starved test command.
- Where the agentic suite runs: the docstring of `v2/agentic/harness.py`, `v2/agentic/README.md`
  (sections "Verification" and "Not verified, known limits") and `v2/agentic/checker.py`.
- The wording revision of 2026-12-10, read in the repository's own files: the run on Linux of
  2026-12-09 in `.github/workflows/ci.yml` and `run_public_checks.py`, with `_end_tree` of
  `grader.py` and the checks `k1` and `k1b` of `selftest_coding.py` (section 3, item 3); the
  elevated sessions on the GPU machine in the agentic README, section "Isolation", and in the
  comments of `v2/agentic/harness.py` 1.8 (section 1.4); the entry for harness 1.8 in section
  1.2, in that file's list of changes, its comment on `mount_dir` and its `describe`; the
  checks that return off Windows (section 7), in `selftest_coding.py`.
