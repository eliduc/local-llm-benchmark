# Local LLM benchmark

A benchmark of open-weight language models that run on one local GPU machine, through Ollama
or llama.cpp. This repository holds its code and its rules. The results are on the
site: <https://locallm.fregene.ai>. Since 2026-12-11 the site is access-restricted (Cloudflare
Access: a visitor signs in with a one-time code).

**The published tables.** About 220 models, each of them one set of weights in one
quantisation on one engine. Three scored suites - coding (32 tasks), reasoning (10) and text
(10) - and an optional set of five contest tasks ("WTF"). Every answer of every model is
stored, and programs grade the stored answers. `METHODOLOGY.md` is the scoring protocol
(version v4.2 since 2026-12-11): how stored answers become scores and
positions, what was changed after the external reviews, and what the numbers cannot tell.

**Benchmark v2.0** (`v2/`). The next generation of task sets: five suites - coding (30
tasks), reasoning (28), text (22), long-context code (6) and agentic (6). Each suite has a
seeded generator, a checker, a selftest and two instance sets: a public one, which is here,
and a live one, which is not. The first runs began on 2026-12-09 ("Status" below); from
2026-12-13 their table, scored with the present checkers, is on the tab «Benchmark 26.12» of the
page while the run goes on.

## For a developer who is new here

Here are the graders, the scoring protocol, the task generators with one public task set per
suite, and the selftests of all of them. The answers of the models and the task sets that
models are scored on are not here, so no published table can be rebuilt from a clone. What a
clone gives: you can read, check and change how the scores are made. One command checks a
clean clone (Python 3.14 on Windows, standard library only; "Running the selftests" below):

    python -B run_public_checks.py            17 checks, half an hour to more than an hour
    python -B run_public_checks.py --quick    10 checks, two to six minutes

**Status on 2026-12-14.**

- The published tables on the site are protocol v4.2: the tab «Benchmark 26.09» of the page
  (since 2026-12-13) holds them. An external audit of this repository (2026-12-11) led to
  protocol v4.2: graders, runners, the v2.0 checkers and aggregation, and the publication chain
  were corrected. All stored answers were graded again under v4.2 on 2026-12-12; no verdict,
  score or place of the published tables moved (`METHODOLOGY.md` 3.6). The corrected runners
  reach the GPU machine after the present run of Benchmark v2.0.
- Benchmark v2.0 (`v2/`): a pilot ran on 2026-12-09 - three models, five suites, 347
  result rows. Its gate (`v2/pilot_check.py`) said NOT OK for every suite, in four of them
  for the ceiling. The owner decided that the ceiling verdict does not block the main run of
  the present suites, and approved the main run of a pool of 15 models (`v2/pool.json`). That
  run started on 2026-12-09 with text, reasoning and long-context code; coding and agentic
  followed. On 2026-12-14, 7 of the 15 models have run all five suites and have a place on the
  tab «Benchmark 26.12», scored with the present checkers and to be scored again under the new
  rule (`v2/README.md`). The second video card of the GPU machine has been lost more than once during
  the run; since 2026-12-14, by the owner's decision, the coding suite of the remaining models
  runs on a second GPU machine of his, with other cards, and the agentic suite waits for the
  card. The live task sets were copied to that machine for it (`v2/README.md`, "What may leave
  the workstation"). The runner there differs from the one in this repository in two places
  that only read environment variables - the names of its cards for the record of a row, and
  the path of its Ollama program; they come here with the runner fixes after the run.
- In these files since 2026-12-09: five coding families widened and two prompt texts
  repaired (the fingerprints of the coding sets changed); agentic tasks ag05 and ag06
  widened; harness 1.8; a privacy gate in front of every publication. Three runner scripts
  changed in comments: until the next copy the GPU machine holds an older set. Since
  2026-12-10 `SECURITY.md` is in the repository.
- **The scoring rule is about to change.** Decided on 2026-12-09: an error is only a
  concrete answer that is wrong in substance. Another wording of the right answer is not an
  error. Running into a token or time limit is not an error: the limit is doubled, then
  quadrupled, then the owner is asked. The checkers in this repository still apply the
  previous rule: an unfinished generation fails. The plan of the new rule's build was approved
  on 2026-12-14; the page keeps the present checkers until the new rule is built and checked.

**Named in the documents, not in this repository** (a pointer to one leads nowhere in a clone).

| what | why it is not here |
|---|---|
| the live task sets of Benchmark v2.0, their reference answers, the seed | models are scored on them, and a public set can be trained on |
| the corpus of model answers (`results*.jsonl`) | about 200 MB; the numbers are on the site |
| the third-party task set (`tests_wtf.json`, `wtf_oracles/`) | it restates contest problems that belong to AtCoder; it is not published |
| internal documents: the replies to the audits, `v2/RUN_PLAN.md`, the receipts of the copies to the GPU machine | working records of the owner's machines and of work in progress |
| the reports of the external reviews (`audit_report_*.md`) | the auditor's working documents |
| `gen_okf.py` and the folder `knowledge/` | the builder of the knowledge pages and its local bundle, which is built from private notes |
| a helper script of the GPU machine that a runner message names (`install_llamacpp.ps1`) | a one-off script, not part of the benchmark |
| the site: the built page, the PDF report, the knowledge page | generated files, served at the address above |

**Contributing safely.** Install the hooks once (`python -B tools_repo/install_hooks.py`) and
commit with `TZ=UTC git commit ...`. The hooks run `repo_guard.py`, and it refuses

- a commit whose author or committer does not carry a GitHub no-reply address
  (`<id>+<login>@users.noreply.github.com`), or whose dates do not carry the offset `+0000`;
- a staged file that has no line of its own in `.gitignore` (which ignores everything else),
  that is on the never-list, or that holds, in a line or in its name, an absolute path, an
  e-mail or network address, a key or a password, a time-zone offset, a uuid, a name of
  your machine or account, or the head or the fingerprint of a live task set;
- at a push, the same in every commit that is new to the remote, and in its message and in
  the name of the branch or tag.

The identity and time-zone rules protect the maintainer's machine, and yours: a commit must
not tell a personal address or where its machine stands. If a push refuses your last commit
for its address or its time zone (it was made without the hooks), set the address and run
`TZ=UTC git commit --amend --reset-author --no-edit`. The same checks run on GitHub Actions
for every push to the default branch and every pull request ("The check on the server" below).

If your account or computer name is an ordinary word of a file you change - an account
called `mark`, a computer called `bench` - the hooks refuse that file, and the guard says
how many of its findings are names of your machine. The way out is one variable, set for
the command that was refused:

    REPO_GUARD_MACHINE_NAMES=note TZ=UTC git commit ...     (Git Bash; the same for git push)
    $env:REPO_GUARD_MACHINE_NAMES = "note"                  (PowerShell, before the command; it
                                                            stays set in that window)

The names of your machine are then still searched for, and each place is counted and
reported as a note instead of being refused. The guard prints that the variable is set, and
every other check is made as always. Use it only when the name really is an ordinary word
of the file: with it a pasted console line that holds your account name is not stopped
either. On the maintainer's workstation the variable is not followed ("The names of the
machine" below).

## Layout

| path | what it is |
|---|---|
| `METHODOLOGY.md` | the scoring protocol of the published tables |
| `SECURITY.md` | how the code that models write is run when it is graded, what limits it, and what is not isolated |
| `LOCKING.md` | the lock that lets only one benchmark run at a time use the GPUs |
| `scoring.py`, `grader.py`, `grader_text.py`, `grader_reason.py`, `response_norm.py` | the scoring rules and the three graders |
| `master_table.py`, `build_combined.py`, `summary_table.py`, `study_table.py`, `test_descriptions.py` | from graded answers to the tables, the page and the PDF report |
| `page_strings.py`, `test_descriptions_en.py` | the texts of the web page: every interface string in Russian and English, the English twins of the data notes and of the tooltips; and the English title and summary of each test (the full task texts stay Russian). `build_combined.py` reads both |
| `publish.ps1`, `publish_gate.py`, `selftest_publish.ps1` | the one command that publishes: it runs every selftest, builds, runs the gate (`publish_gate.py`) on every file that would be copied, and copies nothing unless all of that passed. It holds no copy target of its own: `-Publish` needs `-Target`, the variable `BENCH_PUBLISH_TARGET` or a local file `publish_target.local.txt`, and stops at once without one |
| `selftest_*.py` | selftests of the graders, of the tables and of what the documents say |
| `tests.json` ... `tests5.json`, `tests_all.json`, `tests_longctx.json`, `tests_text.json`, `tests_reason3.json`; `gen_tests_all.py`, `gen_longctx.py`, `build_tests_text.py` | the coding, text and reasoning tasks of the published tables, and the generators of the coding and text files |
| `models_meta.json` | labels and sizes of the tested models |
| `_staging_runners_v2/` | the runner set: the PowerShell scripts that generate answers on the GPU machine, the list of their hashes (`SHA256SUMS.txt`) and `DEPLOY.md`. The same files lie in the top folder, where their selftests run; `selftest_runner_deploy.py` compares the two |
| `runbench*.ps1` | the runner scripts of June 2026, kept because the methodology quotes what they sent |
| `score_tags.py`, `per_cell.py`, `quick_grade.py`, `build_report.py`, `normalize_*.py` and the other small `*.py` | diagnostic commands, normalisation tools, and retired builders that only print where their work went |
| `wtf_tools/` | a helper of the selftests that meters the CPU time of a program |
| `wtf_strict/` | strict checks for the five contest tasks: our own exact solvers, a generator of cases up to the full size, a grader. Not used by the published tables |
| `v2/` | Benchmark v2.0: `README.md`, `aggregate.py`, `pilot_check.py`, and per suite `gen.py`, `checker.py`, `selftest.py`, `README.md`, `tests_public.json`, `ref_public/` |
| `run_public_checks.py` | one command that runs the checks which pass in a clone |
| `repo_guard.py`, `.gitignore`, `.gitattributes`, `tools_repo/` | what keeps live and private material out of this repository: the guard, the ignore list, and the three git hooks with the script that installs them |
| `LICENSE`, `CHANGELOG.md` | the licence (MIT), and what each version of the repository holds |

## Where the rules are

- `METHODOLOGY.md` - the published tables: terms, rules, history of the versions, measured
  effect, commands, limits.
- `v2/README.md` and the `README.md` of each suite - Benchmark v2.0: the tasks, how a run is
  made, how scores are computed, what a seed protects and what it does not.
- `v2/RUN_PLAN.md` - the plan of the first v2.0 run. It is a working document and is not in
  the repository (see below); the documents point to it.
- `_staging_runners_v2/DEPLOY.md` and `LOCKING.md` - the runner scripts and the GPU lock.
- `SECURITY.md` - how the code that models write is run when it is graded, and what is not
  isolated. Read it before you run a grader or a selftest on your own computer.

Two things the documents say and a clone does not explain. They write `bench\<file>` or
`bench/<file>` for a file of the top folder of this repository: `bench` is the name of the
folder the benchmark is worked on in. And "the first publication of 2026-12-09" means a
private publication of that day, which is not part of the history of this repository.

## Running the selftests

Python 3.14 on Windows is the interpreter the benchmark is graded with; the `*.ps1` files
are run with Windows PowerShell 5.1. The Python code uses the standard library only, with
two exceptions:

- `reportlab` (pinned in `requirements.txt`). Two scripts that run import it:
  `build_combined.py`, which writes the page and the PDF report in one run, and
  `build_report.py`, an older PDF of the coding suite. Three retired scripts
  (`build_pdf_text.py`, `build_pdf_reason.py`, `make_pdf.py`) still name it below the line
  where they stop; they never reach that import. Grading and the tables need no third-party
  package.
- PyMuPDF (the module `fitz`) or pypdf, neither in `requirements.txt`. Two places import
  them. One function of `selftest_aggregate.py` (`pdf_text`) imports PyMuPDF to read back
  the text of the PDF reports that the selftest has built from its fixtures; without the
  package those text checks print `SKIP` and the selftest goes on. And `publish_gate.py`,
  the gate that `publish.ps1` runs on every file before it is copied, reads the text of
  the PDF report with PyMuPDF or, when that is not installed, with pypdf; when neither can
  be imported the gate stops and nothing is published. So a publication needs one of the
  two. Grading, the tables and the checks of `run_public_checks.py` need neither.

**One command for a reader.** It runs the checks that pass in a clone, one after the other,
prints one line per check and a total, and ends with exit code 0 only if every check that
ran passed:

    python -B run_public_checks.py            17 checks
    python -B run_public_checks.py --quick    the 10 checks that take less than a minute each
    python -B run_public_checks.py --list     the commands, without running them

The 17 checks are the 14 selftests of the table below that pass in a clone, the guard of the
repository and its self-test (`repo_guard.py`, "How the repository is kept safe"), and
`gen_longctx.py --check`. It needs Python only. Measured twice on 2026-12-09 in a clone on the
grading workstation (Windows, Python 3.14, eight logical processors), both times while it
was busy with other jobs. Before the coding and agentic selftests were widened that day:
all 17 passed in 1,552 s (26 minutes). After the widening, with the run kept on two
logical processors: all 17 passed in 4,312 s (72 minutes); the longest were
`selftest_coding_tests.py` (1,258 s), `v2/agentic/selftest.py` (1,114 s) and
`v2/coding/selftest.py` (790 s). `--quick` took between two and six minutes. A long check
prints nothing until it ends. The long checks run programs side by side and need a few GB
of free memory: on a host that is short of memory a check can fail for that reason alone
(in one run a fixture of `selftest_coding_tests.py` ended with `MemoryError`; run again by
itself, the check passed).

**On a system other than Windows** the command runs 13 of the 17 checks and prints `SKIP`,
with the reason, for the other four: `selftest_coding.py`, `v2/coding/selftest.py`,
`v2/longctx_code/selftest.py` and `v2/agentic/selftest.py`. These four run programs under
a limit on memory and on the number of processes that is a Windows Job Object (in the
sandbox of the grader and in the harness of the agentic suite); on another system there is
no such limit. Do not start
`v2/coding/selftest.py` by hand on Linux or macOS: it runs wrong answers that take memory
without end, and on the Linux test machine it used up all memory. The 13 passed on Linux
(Ubuntu under WSL 2, Python 3.12) on the same day; `selftest_coding.py` passed 93 of its 94
checks there, and the last two of the four were not tried.

A selftest can also be run by itself; it ends with exit code 0 when it passed. From the top
folder:

    python -B scoring.py
    python -B selftest_norm.py
    python -B v2\coding\selftest.py
    powershell -NoProfile -ExecutionPolicy Bypass -File selftest_aux_runners.ps1

`publish.ps1 -ListSelftests` prints the selftest set of a publication: 20 scripts. What they
do in a clone was measured on 2026-12-09 (Python 3.14, Windows PowerShell 5.1) in a folder
that held the files of the repository and nothing else. Three of them were measured again
on 2026-12-10, in a clone of this version; their rows say so. 14 of the 20 pass there, two
of them with checks that are skipped and say so:

| selftest | in a clone | what it misses |
|---|---|---|
| `scoring.py` | passes | |
| `selftest_norm.py` | passes | |
| `selftest_normalize_guard.py` | passes (69 checks) | |
| `selftest_reason_audit.py` | passes (1,111 checks) | |
| `selftest_reason.py` | passes | |
| `selftest_coding.py` | passes | |
| `selftest_coding_tests.py` | passes | |
| `v2/coding/selftest.py`, `v2/reasoning/selftest.py`, `v2/text/selftest.py`, `v2/longctx_code/selftest.py`, `v2/agentic/selftest.py` | pass; each says that the live set is not there and that the public set was tested | |
| `selftest_runner_deploy.py` | fails: 19 of the 21 files of the runner set are there and equal to the list, 2 are missing (2026-12-10) | the two held-back files of the runner set |
| `selftest_aux_runners.ps1` | fails in 3 of 859 checks (2026-12-10) | `retrunc_minicpm.ps1` |
| `selftest_runners.ps1` | is not in the repository | |
| `selftest_text.py` | fails in 1 of 328 checks | stored answers of the corpus |
| `selftest_descriptions.py` | passes: 35 of its 38 checks run, 3 print `SKIP ... the optional external set is not here` | `tests_wtf.json` |
| `selftest_wtf.py` | passes: the 3 checks that read the descriptions alone run, the other 30 print the same `SKIP` | `tests_wtf.json`, `wtf_oracles/` |
| `selftest_aggregate.py` | fails in 12 checks and skips 8 (2026-12-10) | the corpus, the live sets, held-back files, `wtf_oracles/` |
| `v2/selftest_aggregate_v2.py` | fails: it prints its `FAIL` lines and ends with a traceback (`FileNotFoundError`) | the live seed, the live sets, `v2/RUN_PLAN.md` |

The long ones take several minutes each. `publish.ps1` stops at its first step in a clone,
because a file of its list is missing: `publish.ps1 -ListSelftests` names
`selftest_runners.ps1`, which is held back, and ends with exit code 2. `selftest_publish.ps1`
passes in a clone: measured on 2026-12-12 in a clone of this version, 202 checks, 0 failed.
It skips what needs a file that the repository leaves out on purpose, and prints the reason
for each skip and again at the end. Section K2 (18 checks of the real `gen_okf.py`) is
skipped. The check that `publish.ps1 -ListSelftests` ends with exit code 0 is skipped too.
In its place the script checks that the only problem `-ListSelftests` reports is the
held-back `selftest_runners.ps1`. In the working folder, where every file is present,
nothing is skipped: 220 checks.
Nothing can be built
or published from a clone: `master_table.py`,
`build_combined.py` and `summary_table.py` need the corpus or the graded cells.
`python -B gen_longctx.py --check` works.

## A smoke run without a GPU

A clone can run the agentic suite of Benchmark v2.0 from end to end without a GPU or a model.
`v2/agentic/mock_server.py` stands in for the model server. It replays the suite's own files
of the public set, so the run shows how the harness and the checker work, not how a model
does. Start the stand-in in one terminal and leave it running. Run the other three commands
in a second terminal. All four start in the folder `v2/agentic`:

    python -B mock_server.py --public --port 8099

    python -B harness.py --public --isolation none --accept-no-isolation "demo: scripted mock agent, the suite's own files" --base-url http://127.0.0.1:8099/v1 --model ref --samples 1 --out demo.jsonl
    python -B harness.py --public --isolation none --accept-no-isolation "demo: scripted mock agent, the suite's own files" --base-url http://127.0.0.1:8099/v1 --model noop --samples 1 --out demo.jsonl
    python -B checker.py --public --isolation none --accept-no-isolation "demo: scripted mock agent, the suite's own files" demo.jsonl

The model `ref` writes the reference solutions and `noop` writes nothing. Each harness
command ends with a table of the six tasks: the total is 6/6 for `ref` and 0/6 for `noop`.
The checker runs the hidden tests again on the files of the 12 rows and prints a mean of
1.00 for `ref` and 0.00 for `noop`. `--isolation none` runs the files on your machine, not in
a container; here they are the suite's own files. The harness skips a run of the same model,
task and sample that is already in `demo.jsonl`: delete the file and the folder
`demo.jsonl.transcripts` before a second run. Stop the stand-in with Ctrl+C. Measured on
2026-12-10 in a clone on Windows with Python 3.14: each command took less than a minute.

## What is deliberately not in the repository, and why

- **The live seed, the live instance sets and their reference answers** of Benchmark v2.0:
  `v2/seed_live.txt`, `v2/<suite>/tests.json`, `v2/<suite>/ref/`, `v2/coding/wrong/` and
  `v2/coding/accept/`. Models are to be scored on the live sets. A set that is public can be
  trained on, and the generators rebuild every live task and every reference answer from the
  seed. `v2/README.md`, "Seeds: what is public and what is not", says what becomes public
  when a season is rotated.
- **The corpus of model answers** (`results*.jsonl`, about 200 MB; one file is larger than
  the 100 MB GitHub accepts). It may be added later through Git LFS. Without it no table,
  page or report can be rebuilt from this repository: the published numbers are on the site.
- **Third-party task statements.** The five WTF tasks are problems A-E of AtCoder World
  Tour Finals 2026. `tests_wtf.json` holds short restatements of them, and five oracle files
  in `wtf_oracles/` carry what they call the published samples of the original statements.
  The owner decided on 2026-12-09 that the file and the folder are not published.
  `wtf_strict/` (since 2026-12-26) holds code of our own for the same tasks, without the
  statements and without the examples of the contest.
- **The generator of the reasoning set of the published tables** (`build_tests_reason3.py`).
  It holds the seed of that set, and the seed is not published. The ten tasks themselves
  are here with their expected answers (`tests_reason3.json`), and the published page
  describes each of them with its answer: the set is public, its generator is not.
- **Files that are part of the benchmark and are held back** until they are cleaned or
  decided upon. Some hold details of the machines the benchmark runs on: `gen_okf.py`, two
  files of the runner set (`selftest_runners.ps1`, `retrunc_minicpm.ps1`),
  `known_models.txt` and `master_cells.json` (the graded coding cells). Some are working
  records: the receipt of the last copy of the runner set to the GPU machine, and
  `v2/RUN_PLAN.md`. One is a generated export, `master_matrix.csv`. Each is a line that
  begins with `#HELD` in `.gitignore`, with its reason. `SECURITY.md` was held back until
  2026-12-10 and is in the repository since then.
- **Kept copies, logs, caches, generated pages and reports, one-off helper scripts.**

The documents and the code name some of these files. In a clone such a pointer leads nowhere;
that is known and is not a mistake of the clone.

## Third-party material

- The five WTF tasks are problems of AtCoder World Tour Finals 2026 and belong to AtCoder.
  Neither the original statements nor our restatements are in this repository;
  `test_descriptions.py` says in a sentence or two of our own what each task asks. This
  project is not affiliated with AtCoder.
- The 30 standard coding tasks of the published tables are well-known classic problems.
  The prompt texts are ours. Some test inputs are the examples that commonly circulate with
  those problems.
- Model names belong to their owners. No model weights are distributed here.
  `vendor_cards.json` quotes sampler settings from the authors' model cards and gives the
  address and the date of each card.
- No third-party code is bundled. `reportlab` is installed by the user (`requirements.txt`);
  PyMuPDF or pypdf is needed to publish and by one selftest ("Running the selftests" above).
  The PDF builders load the fonts Arial and Consolas from the Windows font folder.

## How the repository is kept safe

A repository that is public shows its whole history, and nothing can be taken out of a
history. So a file is checked before it is committed, and once more before it is pushed.

**`.gitignore`** ignores everything. A file enters only through an explicit line. The list
of things that must never enter - the live seed, the live sets, the corpus, kept copies,
logs, generated pages, model weights, data bases - stands at its end, where it wins over
every line above it. A line that begins with `#HELD` names a file that is held back.

**`repo_guard.py`** (standard library only) looks at what git is about to commit, at the
content as it is in the index. It ends with exit code 1 and names file and line when a file

- is on the never-list. The list repeats the end of `.gitignore` and the `#HELD` names: a
  live instance set under any name and at any depth below `v2/`, an answer folder of a
  suite other than the three `*_public` ones (`ref/`, `wrong/` or `accept/` at any depth
  below `v2/`, but not inside a `*_public` folder), the corpus in any format, a text file named
  as a seed file, generated pages, weights and data bases by their extension, files that
  programs keep passwords in (`.netrc`, `.git-credentials`, `credentials*.json` ...), a
  `.gitignore` below the top folder, every held-back file. Two more names: a file or
  folder whose name begins with `results`, whatever its extension; and, below the folders
  `ref_public`, `wrong_public` and `accept_public` (which `.gitignore` lets in whole), a
  file with an extension other than `py`, `md`, `sql`, `txt` and `json`. And the local
  file that gives `publish.ps1` its copy target (`publish_target*.txt`): it holds the name
  of a machine, and a line in `.gitignore` that lets it in changes nothing. Taking the
  `#HELD` off a line of `.gitignore` is therefore not enough to let a file in;
- is ignored by the `.gitignore` at the top and is there all the same (it was added by
  force). Because `.gitignore` ignores everything and lets files in by name, this one test
  is the net behind every list of names: a copy of the corpus, of a held-back file or of a
  live answer folder under a new name has no line and is refused. The test is made in every
  mode that reads git - the index, a commit, a push. It is judged by one file: the
  `.gitignore` at the top as it is in the index or in the commit that is checked. A
  `.gitignore` in a folder below, a `.gitignore` that was changed in the working folder and
  not staged, and git's own exclude files are not asked. git gives its answer in a small
  repository of its own that the script makes for the question, so the configuration of
  this repository and of the user has no say, and upper and lower case are told apart on
  every system, as GitHub tells them apart (`readme.MD` is not let in by the line of
  `README.md`). The build of that file is checked too: its first line must ignore
  everything, a line that lets something in must name its top folder or file in full, and
  a block of released seasons (between the lines `# >>> released seasons` and
  `# <<< released seasons`) must stand above the never-list at the end of the file, so that
  the never-list wins over it. The file has no such block yet; it is part of the design of
  retired seasons;
- is a symbolic link, or has a name with a backslash or a control character in it. Git for
  Windows reads a backslash as the slash of a path and git on other systems reads it as a
  letter of the name, so no line of `.gitignore` can be said to let such a name in;
- is not a text file that can be checked: a zero byte anywhere in it (an archive behind a
  page of comments is refused like an archive), or a content that is neither valid UTF-8
  nor UTF-16 or UTF-32 with a byte-order mark (compressed data need not hold a zero byte).
  A text file in another encoding would need an `ALLOW` entry of the kind `binary`; no
  file of the repository needs one;
- holds the value of the live seed, in its content or in its name. The script reads the
  seed file itself when the file is there, and never shows the value. It finds the value
  as it stands, as a hexadecimal number, in UTF-16 text, written with escapes, with digit
  separators (also colons and slashes) or quote-plus-quote joins between its digits, and
  in part: ten or more of its digits in a row are a finding;
- holds the head of a live instance set (as JSON, or at the start of a line as YAML and
  TOML write it; also over several lines, with the value on a line of its own; also with
  letters written as escapes, `\u006c` and the like; also as YAML inside a string, after an
  escaped line end) or the fingerprint of one, under any file name;
- holds an absolute path (the drive letter in either case, folder names with spaces or in
  another alphabet, also as Git Bash, WSL and Cygwin write it, and a network path, also
  written as `smb://host/share`, or as `//host/share` where a string or a token begins - not
  the slashes of a URL, not a comment of code, and not a web address that begins with two
  slashes directly after `src=`, `href=` or `url(` when its host has a dot and a top-level
  domain), a user name of the machine or the name of the machine
  itself, an e-mail address, a string shaped like a key or token, a user name and a
  password inside a URL, an IPv4 or IPv6 address, a time or a date with a time-zone offset
  other than `Z` or `+00:00` (also after a timestamp without colons, and also when the
  time is built and format fields stand in the place of its digits: `%H:%M:%S`,
  `{:02d}:{:02d}`, `HH:mm:ss` or `%sT%s` with the offset written out behind them), the name
  of a time
  zone (`Region/City`, or as Windows writes it: words that end in `Standard Time`), a uuid,
  or a word of the private list - also with digits glued to it, and inside a name in
  camelCase where a word of the name begins or ends (`myNameHere`);
- holds a value after a name that names a secret. A name does so when it HOLDS one of the
  words `password`, `passwd`, `pwd`, `secret`, `token`, `credential`, `passcode` or the name
  of a key (`api_key`, `private_key`, `secret_key` ...; also with a dot between its two
  words, as a file of Java properties, a dotted key of TOML, a flattened key of YAML or
  HOCON writes it: `api.key`, `openai.api.key`, `app.encryption.key`, `secret.key`,
  `jwt.secret.key`, `play.http.secret.key`), whatever stands in front of the word and
  whatever follows it in the name: `DB_PASSWORD_PROD`, `credentials`, `secret_for_tunnel`,
  `API_TOKEN_LIVE`. Behind a dot the name may go on with one or two words that name a
  place, a version or the value itself: `prod`, `production`, `dev`, `development`,
  `stage`, `staging`, `test`, `testing`, `qa`, `uat`, `live`, `local`, a version (`v2`,
  `2`: up to three digits),
  `value`, `val`, `base`, `raw`, `plain`, `current`, `primary`, `secondary`, `default`,
  `old`, `new` (`db.password.prod`, `api.key.v2`, `app.token.value`, `secret.key.base`).
  It also does when it ENDS with `pass`, `pw` or `auth` (after these a
  longer word is the usual thing: `passport`, `author`), when it ends with `_KEY` in
  capitals (`OPENAI_KEY`), and when it is one of the Russian words for password, token and
  key. A key named in two words with a space is a name too, when its separator follows
  directly: `API key: ...`, `**API key:** ...`, `| API key | ... |`, `Encryption key = ...`,
  `The private key is ...` (the first words: `api`, `access`, `secret`, `private`, `auth`,
  `session`, `signing`, `encryption`, `master`, `license`, `client`, `consumer`, `hmac`).
  The value may have any length:
  six characters or more in quotes, eight or more without. A value between two backticks
  is a value in quotes, and the marks of Markdown are skipped between a name and its
  value: `**Password:** ...`, `Password: **...**`, and the row of a table
  `| password | ... |` (a line that begins with a bar). A match that the script throws
  away - a harmless name, a placeholder, a call, a bar that belongs to no table - hides
  nothing that stands inside it: the search goes on directly behind its first character,
  so the name and the value behind a pipe (`echo $token | NAME=...`), behind a harmless
  name (`?max_tokens=100&NAME=...`) and inside a call are tried on their own. The name may be a string in a
  subscript (`settings["db_password"] = ...`), the first of two strings (the default in
  `os.getenv("DB_PASSWORD", ...)`), or the field `name` next to a field `value`. Found too:
  a value after an option (`-Password`, `--db-password-prod`), in a netrc line, behind
  `Basic` or `Bearer`, after the words `password is` or `token is` (the word and the
  value may stand in bold), after such a word and one to three words or a note in
  brackets and then a colon, an equals sign, a dash, `is` or the bar of a table row - the
  way a note is written in prose (`password for the server: ...`, `DB password (prod): ...`,
  `the token for the tunnel: ...`, `| Password for admin | ... |`, also in Russian), after
  such a word and the word `to` with a verb that gives the secret its value (`Set the
  password to ...`, `Change the root password to ...`, `The password was changed to ...`;
  the verbs `set`, `change`, `reset`, `update`, `rotate`, `switch`, and the Russian verbs
  for change, set and reset; there the word may be part of a name, and the name may stand
  in backticks: `Set DB_PASSWORD to ...`, ``Set `DB_PASSWORD` to `...` ``, `Update
  GITHUB_TOKEN to ...`, `the db_password was set to ...`, `Set the dbPassword to ...`; the
  name may end in `pass`, `pw` or `auth` after an underscore or a dot, or in `_KEY` in
  capitals: `Set OPENAI_KEY to ...`, `Set DB_PASS to ...`, `Set BASIC_AUTH to ...`; a
  password word may be glued to letters: `Set PGPASSWORD to ...`, `Set the adminpassword
  to ...`; and the signs of a variable may stand around the name: `Set $DB_PASSWORD to
  ...`, `Set ${DB_PASSWORD} to ...`, `Set %DB_PASSWORD% to ...`, `Set $env:DB_PASSWORD to
  ...`, `Set config['db_password'] to ...`), in
  quotes after `ConvertTo-SecureString` when
  `-AsPlainText` stands on its line, after `?key=` in a
  URL, in a `Cookie:` line, and as XML writes it
  (`<password>...</password>`, and `key="Password" value="..."`). A list below such a
  name, as YAML writes it (`passwords:` and then `- ...` on the lines below), has each item
  judged as a value after the name; of a list in brackets (`"passwords": ["..."]`) the
  first item, when it stands in quotes. Such a list is read below a name written in one
  piece (`api_keys:`), not below a key named in two words (`API keys:`).
  A placeholder is not reported, and a placeholder is a whole known shape, never a first
  character: `<...>`, `${NAME}`, `$NAME` in capitals or in letters only, `$env:NAME`,
  `$(...)`, `%NAME%`, `{{...}}`, `{name}`, a whole value in square or round brackets, a
  row of stars, hashes, `x` or dots, words such as `changeme`, and the letters that a token
  of a service begins with followed by nothing but a row of `x`, stars, zeros or dots
  (`hf_xxxxxxxxxxxxxxxxxxxx`, `sk-proj-xxxx...` - such a placeholder is not reported as a
  token either; `hf_xxxx7` is). So a hash as crypt
  writes it (`$2b$12$...`), a stored password with its scheme in front (`{SSHA}...`,
  `{noop}...` - also between the braces of YAML in flow style) and a
  password that only begins with `$`, `#`, `*` or a bracket are reported. A value that is
  wholly the name of a cipher, a hash or a way of signing (`AES-256-GCM`, `argon2id`,
  `HMAC-SHA256`) is not reported: it says how a secret is made, and it is never random.
  That holds when the name stands alone. A value without quotes that goes on directly
  behind such a name and a comma or a semicolon (`AES-256-GCM,...`), or whose next word
  mixes letters and digits in eight characters or more (`AES-256-GCM ...`), is judged as
  any other value.
  A few names are let
  through, because they name no secret:
  what is said about the tokens of a text (`max_tokens`, `tokenizer`, `tokenization`) and
  a name that ends in `hash`, `file` or `path` (`password_hash`, `token_file`). After the
  bare word `pass` a bare value that is the name of a test (`PASS: test_c12_config_parse`,
  `pass: t05_log_parse`) is taken for a verdict line.

The name of a file is checked with the same rules as its lines.

Nothing that looks like a secret is printed: not the seed, not a listed word, not a
password, not a name of the machine. When the name of a file is itself a finding of any
kind - it holds an address, a uuid, a listed word - the name is not printed either: the
file is named by its number in the list of checked files. Every exception is in the
script, in the list `ALLOW`, with its reason. Two of them serve the history: two made-up
self-test lines of the script as it was in the first commits, which a check of the whole
history reads (`--rev` of such a commit, a first push to a new place); the script of today
writes such lines in pieces, so the note about an exception that matched nothing is not
printed for those two. A harmless line can have the shape of a
finding - a version number of four parts, a matrix product written with `@`, the user name
in `https://name@host/...`, the name of a product or of a constant with a digit in it
after the word `auth` or `api_key` and a colon or an equals sign, a harmless value after a
name that holds one of the words above (a name such as `token_budget` with a value that
mixes letters and digits), a span or a difference of time that is written after a space
as a sign, two digits, a colon and two digits (hours and minutes with a sign in front: that
is the shape of a time-zone offset), a shell variable in
small letters with a digit in it where a password would stand (`$pw2`: only `$NAME` in
capitals or in letters only is taken for a placeholder), a cell with letters and digits
next to a cell `token` or `key` in a table, a value that mixes letters and digits after
such a word and a few words of prose (the words `token for the run:` and a name of a run),
or after such a word, a verb and `to` (`Set the token to` and the name of a setting with a
digit in it), a file name with a digit in it after a key named in two words or with a dot
(`Private key:` or `client.key =` and the name of a key file),
a web address that begins with two slashes in another place than `src=`, `href=` or `url(`
(in a string of a script), two slashes directly after code with a word, a slash and no space
behind them (a comment written without a space, a floor division written without one) -
and stops a commit all the same: give the
line another spelling, or add an `ALLOW` entry with the reason. The head of the script
says what it cannot find: a seed that is the result of arithmetic or is encoded (base64),
a password with a space in it or after no telling word, a password with more than three
words between the telling word and its colon, a key named in two words with another first
word (`Deploy key: ...`, `SSH key: ...`) or with words between it and its colon
(`Private key for the server: ...`; of the key names only `api key` and `access key` are
known there), a value behind the word `to` without one of the listed verbs (`the password
for the box goes to ...`), in that rule a name with more than three pieces in front of
the secret word, a word with an apostrophe between the pieces (`Reset the admin's password
to ...`) and more than three words between them (`Set the password for the admin user to
...`) and a colon behind `to` (`Set DB_PASSWORD to: ...`), and in that rule a name that
holds the secret word in another way than the ways listed above: a word glued in letters
of one case to `token`, `secret`, `pwd` or a key name (`githubtoken`, `OLDPWD`; only the
password words take glued letters, `PGPASSWORD`), a name that ends in `pass`, `pw` or
`auth` behind a hyphen (`db-pass`) or in `key` in small letters (`openai_key`), a name
that goes on behind such a short word (`DB_PASS_PROD`), and a dot behind the secret word
(`Set db.password.prod to ...`); in the other rules of prose a
name that holds the secret word - there the word must stand alone (`The DB_PASSWORD is
...`, `DB_PASSWORD for the server: ...`; a name is found before its own colon or equals
sign, `DB_PASSWORD: ...`), an arrow as the separator (`API key -> ...`), a list in YAML below a key named in
two words (`API keys:` and `- ...` below it), a key of YAML nested below another key (`api:`
and `key: ...` on the line below it: only the name on the line of the value counts), a
name with a dot behind the secret word and another word than those listed above
(`db.password.admin=...`, `api.key.header=...`, `secret.key.id=...`; also a dot behind
`pass`, `pw` or `auth`, `db.pass.prod=...`), a value behind `token`, `secret` or a key name and only a space
(`Use the token ... for the API`, ``Use token `...` ``, `The secret ...`; after a password
word a space is enough - the word alone, not a name that holds it: so a value behind a name
and a space is not found either, as in the command lines `setx OPENAI_API_KEY ...`,
`setx DB_PASSWORD "..."` and `aws configure set aws_secret_access_key ...`, and in Java
properties written with a space, `db.password ...`), a value behind the name of an
algorithm and a word that does not mix letters and digits (`Encryption key: AES-256-GCM and
...`), a password without quotes that
has a comma, a semicolon or a closing bracket among its first eight characters (`password:
sha256;...`), a
password that has the whole shape of a placeholder, a password in a table whose head
names the column, a secret in a
variable with one of the names that are let through, a later item of a list in brackets, an
absolute Unix path outside a home folder, an id of 32 hex digits without hyphens, a listed
word glued to letters of its own case (`mynamehere`), a private fact in plain words.

    python -B repo_guard.py                     every file in the index
    python -B repo_guard.py --staged            only what the next commit adds or changes
    python -B repo_guard.py --rev HEAD          every file of a commit, read from the commit
    python -B repo_guard.py --commit-identity   would a commit made now carry a GitHub no-reply
                                                address and dates with the offset +0000?
    python -B repo_guard.py --self-test         every rule and every closed bypass, on made-up
                                                cases (it needs git: it makes a scratch
                                                repository in the temporary folder of the
                                                system and deletes it again)

Without a seed file the search for the seed's value is not made, and the script says so: a
clone has no seed. On the workstation that holds the live seed the options `--require-seed`
and `--require-private` turn a missing or unreadable seed file, a missing private list, or
a private list without an entry (an emptied one), into a failure (exit code 1). A seed
file that is there and cannot be used - it cannot be decoded, or it holds no value - is a
failure with or without the option.

**The names of the machine** - its user names and its own name - are searched for in every
file, because a pasted console line holds them. They are findings where a commit can be made
from: when staged files or a push are checked, and in every run on the workstation. In a
plain run in a clone (`python -B repo_guard.py`, and so in `run_public_checks.py`) they are
counted and reported as one note: your account name may be an ordinary word of these files,
and you commit nothing. If you do commit here and your account name is such a word, the
hook refuses the files that hold it, and one line of the guard names the way out: the
variable `REPO_GUARD_MACHINE_NAMES=note` in the environment of the git command
("Contributing safely" above). With it the names are still searched for; a place where one
stands - in a file, in the name or the address of a commit, in a message, in the name of a
branch - is counted and reported as a note, and the guard says in every run that the
variable is set. Nothing else is checked less. On the workstation - the machine that holds
the seed file or the private word list - the variable is not followed, and the guard says
so: there a name of the machine is always a finding. The same holds with `--strict`.

**The private list** - names that must not appear - is not in the repository: the script
reads it from the file `repo_guard_private.txt` in the git directory (`.git`) when it is
there. In a clone without that file the patterns still work, the listed names do not.
The seed of an earlier season that is not published yet is kept out in the same way: one
line per seed in the optional file `repo_guard_retired_seeds.txt`, next to the private
list. In a linked worktree (`git worktree add`) the script reads the seed file of the main
working folder, and both lists from the git directory that all worktrees share.

**The hooks.** Git never commits the folder `.git/hooks`, and a clone does not get the
hooks of the place it came from. So the three hooks are ordinary files in
`tools_repo/hooks/`, and one command copies them into the git directory:

    python -B tools_repo/install_hooks.py           install the three hooks
    python -B tools_repo/install_hooks.py --check   are the installed hooks the committed ones?

If git is set to run hooks from a folder outside the git directory (`core.hooksPath`), the
script stops and writes nothing: other repositories may share that folder. `--force`
installs there all the same.

- `pre-commit` makes two checks. First the identity and the time zone of the commit
  (`repo_guard.py --commit-identity`): the commit is refused unless the e-mail addresses of
  author and committer are GitHub no-reply addresses and nothing else
  (`<id>+<login>@users.noreply.github.com`), both dates carry the offset `+0000`, and
  neither the names nor the part of the addresses in front of the `@` hold a listed word, a
  name of the machine or the seed. One name is let through there: the owner that a remote
  of the repository names on github.com. That login is public with the repository - it is
  in its address and in every no-reply address - and the script says so when it lets it
  through. A hook cannot set the time zone of a commit - git takes it from the environment
  of the `git` command itself - so a commit is made like this:

      TZ=UTC git commit ...                 (Git Bash)
      $env:TZ = "UTC"; git commit ...       (PowerShell)

  Only then does the hook set `TZ=UTC` for itself and check the staged files
  (`repo_guard.py --staged`). On a machine that has the seed file or the private list - the
  workstation - the hook adds `--require-seed --require-private`, so that neither of the
  two can go missing without a word. In a linked worktree (`git worktree add`) the hook
  looks for the seed file in the main working folder too, so a worktree of the workstation
  is checked as strictly as the main folder.
- `pre-merge-commit` makes the same two checks for the commit of a merge that needs no
  hand work; git does not call `pre-commit` for such a commit.
- `pre-push` runs `repo_guard.py --pre-push`. First it settles what is new to the remote.
  For a branch that the remote has already, git names the commit at its remote end. For a
  branch or tag that the remote calls new, the guard asks the remote itself
  (`git ls-remote --refs <address>`, 60 seconds at most) and takes as known only the
  commits that the remote names. It does not take the word of the remote-tracking refs of
  the clone: after `git remote set-url`, or when the repository at the address was deleted
  and made anew, those refs still name the old commits. So a first push to a new or empty
  place - the usual way to move a repository to a public address - is checked whole: every
  commit of the history, each by its own `.gitignore`. If the remote cannot be asked, the
  guard ends with exit code 2 and the push is refused: see that
  `git ls-remote --refs <remote>` answers from this folder, then push again. Two limits
  of this question. git applies the settings `url.<base>.insteadOf` to the address that is
  asked: when such settings map the push address to ANOTHER repository that holds the
  history (two rewrites that someone set on purpose), the guard asks that one, counts its
  history as known, and checks only the tree at the end and the commits that are new to
  it. And the line `it names N branch(es) and tag(s)` counts the different commits that
  the refs of the remote name, not the refs: two refs on one commit count once.
  For every branch that is pushed the hook then checks
  the whole tree at its end, and every file that a commit new to the remote adds or
  changes: its content and its name, also when the content is an old one under a new name
  (a copy, a rename), and also when a later commit of the same push took the file out
  again. Each of them meets every check that `pre-commit` makes on staged files: the
  never-list, the ignore test and the content rules. The ignore test asks every new commit
  for its own `.gitignore`, as `pre-commit` would have done when the commit was made: a
  file that a commit brings must have a line in the `.gitignore` of that commit. A later
  version of `.gitignore` cannot excuse it, and neither can the one at the end of the
  branch. A commit with no `.gitignore`, or with one of the wrong build (it ignores
  nothing, or lets files in by a wildcard at the top), is a finding of its own and excuses
  nothing - also when the next commit puts the right file back. The hook checks the
  author, the committer, the dates and the message of each new commit as well (of an
  annotated tag, and of a tag that it names: who made it, its date, its message), and the
  name of the branch or tag. This is the only check for a commit that never met
  `pre-commit`: one made with `--no-verify` or on a machine without the hooks, and one that
  came in by cherry-pick, by rebase or by a fast-forward merge.

  One thing passes by design, and the hook says so: a file that came in through a line of
  a `.gitignore` of the right build and went out again, together with its line, before the
  push. It is no finding - but it stays in the history that is pushed, and the diff of
  `.gitignore` over the whole push does not show its line. The hook prints one line
  `note: <file> came in through a line of the .gitignore of commit <id> ...` for each such
  file. The push is not stopped by a note. To see the notes before anything is sent, run
  `git push --dry-run`: git calls the hook and sends nothing. Read the diff of
  `.gitignore` whenever the hook says that the file is changed.

  The hooks run the `repo_guard.py` of the working folder. So a commit that changes the
  guard itself - a new `ALLOW` entry, a changed rule, a changed hook - is judged by its own
  new version. `pre-commit` and `pre-push` print one line
  `note: the guard itself is changed by what was checked here ...` when `repo_guard.py`, a
  file of `tools_repo/hooks/` or `tools_repo/install_hooks.py` is among the files: read
  that diff as you read the diff of `.gitignore`.

The hooks are local: `git push --no-verify` skips the last of them, and a machine where
they were never installed has none.

**The check on the server** is the workflow `.github/workflows/ci.yml` of GitHub Actions,
switched on on 2026-12-10, before outside developers get access. It refuses a commit
without a GitHub no-reply address, also one that GitHub itself makes (the merge button,
an edit in the web page). On every push to the default branch and on every pull request it
runs, on a Linux runner, the guard's self-test, the guard on every file and on every new
commit, and `run_public_checks.py --quick` (the short checks; the whole list costs more
minutes of the quota while the repository is private); the four checks that need Windows
run on a Windows runner when the workflow is started by hand. The guard there has neither
the private word list nor the live seed: it finds shapes, not the listed names.

On Windows a clone in a deep folder can stop at checkout with `Filename too long` (the
longest path of the repository has 99 characters): clone into a short path, or run
`git config --global core.longpaths true` first.

**`.gitattributes`** holds one line, `* -text`: files are stored and checked out byte for
byte, whatever the line-ending settings of the machine. `selftest_runner_deploy.py`
compares SHA-256 values, and a converted line end is a different file. A hook with
converted line ends would not run either.

The guard finds shapes and listed words. A private fact written in plain words is found by
nobody but a reader: read what you add.

## Licence

MIT, for everything in this repository: the code, the documents, the task generators and
the public task sets. The text is in `LICENSE`; the copyright holder it names is "The
local-llm-benchmark authors". The third-party task set (the five WTF
tasks, "Third-party material" above) is not in the repository and is not covered by the
licence. Model names belong to their owners.
