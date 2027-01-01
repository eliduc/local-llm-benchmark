# agentic - multi-turn tool-use suite (a task set of Benchmark v2.0)

Six tasks in which a model has to *work* in a small Python repository through four tools -
`list_files`, `read_file`, `write_file`, `run_tests` - in a loop of at most twenty tool calls.
When the loop ends, a hidden acceptance battery is run against the files the model left behind.
Nothing the model says is graded. One rule stands in front of the battery: a run in which a
generation did not finish by itself fails, whatever its files are ("Unfinished generations").

The runs execute code the model writes, so `harness.py` does not start - and `checker.py` does
not replay - until it is told where that code may run ("Isolation").

Version 1 of the benchmark had no cell of this kind: every test was one prompt and one answer.

"Benchmark v2.0" is the name of the new task sets. The version of the scoring rules is another
thing: it is `PROTOCOL_VERSION` in `bench/scoring.py`, and `checker.py` prints it from there.
`meta.protocol_version` of a row (`v2`) names the set of runner scripts that generated the row.

## Files

| file | what it is |
|---|---|
| `tests.json` | the LIVE instance set - what a published table is run on: `{"suite": "agentic", "benchmark": "v2.0", "set": "live", "seed": "live-<12 hex digits>", "instance_set": "<12 hex digits>", "tests": [...]}`; each test carries the prompt, the repository (`files`), the visible test command and the hidden battery. Generated from the seed in `bench/v2/seed_live.txt`; not to be published before the season is rotated ("Seeds") |
| `tests_public.json` | the PUBLIC demonstration set, same shape, `"set": "public"`, `"seed": 20261205`, `"instance_set": "<12 hex digits>"` |
| `gen.py` | seeded generator: `--public` rebuilds `tests_public.json` and `ref_public/`, `--live` rebuilds `tests.json` and `ref/`, `--seed N --out-dir DIR` writes any other set elsewhere |
| `taskdefs/` | one module per task (repository templates, the oracle, the hidden cases, the answers) plus `common.py` (prompt frame, call limit, hidden-battery runner) |
| `harness.py` | drives a model through an OpenAI-compatible `/v1/chat/completions` endpoint and writes one JSONL row per run |
| `checker.py` | `grade_one(test, response, row=None) -> (ok, reason)`: fails an unfinished generation, else replays the hidden battery on the final files of a row; CLI prints the score table with the median number of tool calls used |
| `mock_server.py` | a scripted fake model that replays tool calls over real HTTP (there is no GPU on the grading host) |
| `selftest.py` | `python -B selftest.py`; `--quick` leaves out three freshly generated seeds and the answers that fail by time limit. Measured on the grading host on 2026-12-09: with the files as they were before harness 1.8 the full run took 327 seconds in this folder (1044 checks, exit code 0; the reasoning, text and aggregate selftests ran beside it for most of that time); an earlier full run of that day, before the head comment of `gen.py` and sentences of this README were reworded (in no line of code), took 300 seconds (1044 checks); before the change of that day that added three checks, a `--quick` run took 184 seconds (748 checks) and the full run with `--also-python` 302 seconds in a copy of the benchmark folder whose live sets had just been rotated (1077 checks). Harness 1.8 of the same day brought 18 more checks (the message for a container docker did not create, and part F6). With them the selftest was run NOT in this folder but in a working copy that held the public part of the suite and a stand-in live set, built there from a made-up seed, beside other heavy jobs on the host: `--quick` took 497 seconds (767 checks, exit code 0) and the full run 545 seconds (1060 checks, exit code 0); the files without the change gave 749 checks in a `--quick` run of that copy (219 seconds). The copy had no `bench_v2.ps1` next to the suite, so the two checks that read that file were not made in those runs. The first runs of harness 1.8 in this folder, on the real live set, are those of that evening, at the end of this account. The widening of `ag06` to 40 sets of rules, on the same day, added part W and four wrong answers of `ag06` to every set; with it the full run with `--also-python` took 975 seconds in a working copy of the same kind, beside other jobs (1180 checks, exit code 0; that run asked more of the cost of the 40 references than the selftest does now - under 3 CPU seconds where it now asks for under 4.5). Later that afternoon the third condition of `gen.py`, the two new rules of `ag05` and parts V, W3 and W4 were added; with them, in a working copy of the same kind and beside other jobs, `--quick` took 352 seconds (847 checks, exit code 0) and the full run with `--also-python` 644 seconds (1240 checks, exit code 0; the two ran side by side). In the evening the answers that follow the rules of another set were taken out of the wrong answers on file of `ag05` and `ag06` (so parts B and D have fewer answers to run), and the checks that hold that rule were added to parts V and W; with them, in a working copy of the same kind, the full run with `--also-python` took 708 seconds (1159 checks, exit code 0) and `--quick` 339 seconds (819 checks, exit code 0); the two ran side by side, and a rule table beside the full run for its second half. (An hour earlier, before one sentence that describes a wrong answer of `ag06` in `index.json` was corrected, the same checks took 535 and 311 seconds, each beside one other command.) Later that evening these files - the widened task modules, `gen.py` with its third condition, this selftest - were put into this folder and both sets were generated again ("Seeds"). The runs made then in this folder, on the real live set and with `bench_v2.ps1` next to the suite (two checks more than in the working copies): `--quick` took 296 seconds (821 checks, exit code 0); the full run with `--also-python` (Python 3.12.12) took 895 seconds (1161 checks, exit code 0), beside `--seed-table` for its first nine minutes and beside other jobs on the host. The time depends on what else the host does: on 2026-12-08, with the files of that day, full runs took between 390 and 694 seconds. `--also-python <exe>` repeats the verdicts under a second interpreter; `--real-docker IMAGE` runs the container path with the real docker; `--seed-table` does nothing but print the two tables of "Seeds" (336 seconds on 2026-12-08; 412, 253, 169 and 238 in four runs of 2026-12-09 in working copies, and 524 in this folder that evening, beside the full run); `--rule-table` does nothing but run every stored answer of each of the 40 sets of rules of `ag06` through its hidden battery (`--shard I/N` for N commands side by side; two commands took 21 minutes each in a first run of 2026-12-09, 42 minutes each with `--cross`, which adds the reference answers of the 39 other sets, and 15 minutes each in the evening, with 12 wrong answers per set and a host that was less busy; `--family ag05` does the same for the 240 sets of rules of `ag05` - two commands took 402 and 394 seconds that day, and 308 and 329 in the evening with six wrong answers per set); exits non-zero on any failure |
| `ref_public/<id>/solution/`, `ref/<id>/solution/` | the reference answer of the public / the live set: the files a correct run writes |
| `.../<id>/alt/<name>/` | other right answers that must pass |
| `.../<id>/wrong/<name>/` | plausible wrong answers that must fail (an empty directory = "changed nothing") |
| `ref_public/index.json`, `ref/index.json` | per task: what it measures, the drawn parameters, why each wrong answer is wrong and how it must fail (`stopped_by`, `fails_in`, `fails_exactly`), which visible tests fail before and after |

## Quick start

    python -B selftest.py --quick                 # everything against the mock endpoint
    python -B selftest.py --also-python C:/path/to/python3.12.exe   # full run + same verdicts under a 2nd Python
    python -B harness.py --base-url x --model x --list

    # Ollama (context must be raised on the SERVER, see "Engines")
    python -B harness.py --isolation docker --base-url http://127.0.0.1:11434/v1 --model qwen3:14b --samples 3 --out results_agentic.jsonl

    # llama.cpp:  llama-server -m model.gguf --jinja -c 65536 --parallel 1 -ngl 99
    python -B harness.py --isolation docker --base-url http://127.0.0.1:8080/v1 --model Qwen3-14B-Q4_K_M --samples 3 --top-p 0.9 --top-k 40 --out results_agentic.jsonl

    python -B checker.py results_agentic.jsonl --isolation docker   # score table: mean pass rate per cell, median calls used

Both programs take the live set (`tests.json`) unless `--public` (or a tests file) is given.
`--model` is sent to the server and written to the rows. llama.cpp ignores it, so pass the name
the model has in the corpus. The harness is standard library only (Python 3.10+). What goes to
the GPU box is `harness.py` and `tests.json` - what a run needs - and nothing else of the live
set: `ref/` and `bench/v2/seed_live.txt` hold the answers and the seed, are not needed there and
never leave the workstation ("Seeds"). Runs are resumable: a `(model, task, sample)`
cell that is already in `--out` is skipped.

Without a GPU you can watch a complete run against the mock, on the public set. What the scripted
agents write is the suite's own reference files, not model output - which is what the acceptance
text says:

    python -B mock_server.py --public --port 8099
    python -B harness.py --public --isolation none --accept-no-isolation "demo: scripted mock agent, the suite's own files" --base-url http://127.0.0.1:8099/v1 --model ref  --samples 1 --out demo.jsonl   # 6/6
    python -B harness.py --public --isolation none --accept-no-isolation "demo: scripted mock agent, the suite's own files" --base-url http://127.0.0.1:8099/v1 --model noop --samples 1 --out demo.jsonl   # 0/6

## One run

One run = one `(model, task, sample)`; Benchmark v2.0 runs every cell k=3 times and scores the
mean pass rate.

1. The task repository is written to a fresh temporary directory (a new one for every run).
2. The model receives the prompt as a single user message - no system prompt - plus the four tool
   definitions. The prompt states the task, the tools, the limit of twenty calls, that
   `docs/SPEC.md` is the source of truth (visible tests "may themselves be wrong"), and that only
   the final files are judged by a hidden battery.
3. Loop: the model answers with tool calls; the harness executes them and returns the results.
   Every result ends with `[harness] tool calls used: k/20`.
   * `list_files(path)` - recursive listing with sizes (links and junctions are not followed).
   * `read_file(path)` - the file (cut at 24,000 characters; task files are far smaller).
   * `write_file(path, content)` - whole-file write. Paths are confined to the working copy:
     absolute paths, `..`, drive letters, device names, alternate data streams and links that
     resolve outside are refused, and the refusal is an error message the model can read.
   * `run_tests()` - the task's visible test command (`python -m unittest discover -s tests -t .`),
     run where `--isolation` says: in a container on the working copy, or as a child process with
     a scrubbed environment (no tokens, keys or user paths) whose whole process tree is killed on
     timeout (Windows job object). 20 s timeout either way, output cut to the first 1,500 and last
     3,500 characters, the path of the working copy replaced by relative paths.

   The three file tools are carried out by the harness process itself and execute nothing.
4. The loop ends (`meta.ended_by`) by a final answer (a message without a tool call:
   `final_answer`), an empty message (`empty_turn`), the 20th tool call (`tool_call_limit`), the
   wall clock between two turns (`wall_clock`) - or by a generation that did not finish:
   `token_budget`, `length_cut`, `engine_abort`, `wall_clock_cut` (next section).
   Calls that fail - unknown tool, bad arguments, refused path - count against the twenty.
   That holds for a call written as text as well: since harness 1.8.1 a well-formed call tag
   that names a tool which does not exist is a failed call ("unknown tool"), as in native mode;
   until then it was taken for the final answer and ended the run (external audit of
   2026-12-11, normalisation 3.3.f).
5. The hidden battery runs in another fresh directory on `pristine repository + files the run
   changed` (under the same isolation) - on every file the run changed, also when the copy of
   them stored in the row is cut at 1 MiB (`meta.final_files_truncated`). Until harness 1.8.1
   the battery ran on that cut copy, so a run whose answer lay beyond the cut was judged as if
   it had not written it (external audit of 2026-12-11, 3.3.a). For a run whose generations all finished its verdict is
   the result, however the loop ended: a run that fixed the code and never said so passes - also
   one that was stopped by the call limit -, a run that says "all tests pass" and changed
   nothing fails.

Limits (per run, in the tests file, overridable on the command line):

| limit | value | notes |
|---|---|---|
| tool calls | 20 | parallel calls in one turn are executed in order until the limit. 10 until 2026-12-06 (third external review, question 15). The number a run used is `meta.tool_calls`. `--max-tool-calls` takes a positive whole number only: 0 or a negative number is refused with exit code 2 before anything runs (until harness 1.8.1, 0 silently became 20 and -1 ended every run after no turn; external audit of 2026-12-11, 3.3.m) |
| output tokens | 32,000 | ONE budget for the whole run, reasoning included; each request gets `max_tokens = what is left`. A run that spends it fails ("Unfinished generations") |
| context | `num_ctx` 65,536 | must hold the prompt, every tool result and all output of the run; see the arithmetic below the table |
| wall clock | 3,600 s | a stand-safety limit (`--wall`). Reached between two turns it ends the loop and the files are judged; reached while a generation is being written it cuts that generation and the run fails; a run that never got a first response is a transport failure |
| retries | none | see "Transport failures" |

Context arithmetic, for a run that reads the repository as it was shipped. A `run_tests` output
is cut at about 5,150 characters, and no file of a task is that long (on the 24 fixed seeds of
the selftest the largest has 4,916 characters: `docs/SPEC.md` of `ag06`, which grew by about
550 characters when the family was widened on 2026-12-09; over 250 instances of each of its 40
sets of rules it has at most 4,932; parts S and W check the limit). Twenty results of the
longer kind plus the prompt are about 105,000 characters. With
the whole 32,000-token budget that is about 58,000 tokens if a token is 4 characters of such
text and about 67,000 if it is 3 - the second figure is above 65,536. So for such a run the
context is enough unless it makes twenty calls of maximal output AND spends nearly its whole
budget AND is tokenised densely. That is not a bound for every run: `read_file` returns up to
24,000 characters, and a file can be that large when the model wrote it itself - a run that
writes a large file and reads it back several times exceeds `num_ctx` whatever the tokeniser.
A run whose conversation no longer fits is ended by the engine with `length` (a fail by the
rule below, as spending the budget is), or its conversation is cut, which the harness flags
(`meta.ctx_truncated_suspect`; `meta.ctx_pressure` marks any run that came within 10% of
`num_ctx`). Under the old ceiling of ten calls the first sum was about 50,000 tokens at 3
characters per token. No tokenizer has been run on these texts; the two ratios are bounds for
the reader, not measurements.

## Unfinished generations

Benchmark v2.0 rule, the same in all five v2 checkers (third external review, question 1a): a
generation that did not finish by itself is a FAIL without exception, and the reason names the
kind. For a run of this suite that means: the run fails whatever its files look like - also
when they pass the hidden battery - if it ended in one of these ways.

| `meta.ended_by` | kind (`meta.unfinished`, `stop_kind`) | what happened |
|---|---|---|
| `token_budget` | `cap` | the output-token budget of the run was spent (also by a generation that itself ended normally: the count reached the budget). The tool calls of the turn that reached it are not executed (until harness 1.8.1 they were, and the run ended at the next turn; external audit of 2026-12-11, 3.3.f) |
| `length_cut` | `length` | the engine ended a generation with `finish_reason: "length"` before the budget was spent - a full context window or a server-side cap. `max_tokens` and `max_output_tokens` are read as the same word, in any letter case and with surrounding blanks; until harness 1.8.1 only `length` exactly was (external audit of 2026-12-11, 3.3.h - the engines of the stand send `length`) |
| `engine_abort` | `aborted` | the engine returned a generation with no finish reason and no token count - the shape an aborted generation has in the single-turn corpus (no `done_reason`, no `eval_count`), assumed to come through the `/v1` endpoint as `finish_reason` null and no `completion_tokens`; see "Not verified". The text of that generation is estimated at 3.6 characters a token and recorded apart, as `meta.aborted_turn_est_tokens`; it is not added to `eval_count` (until harness 1.8.1 it was, and near the budget such a run read as `cap`; external audit of 2026-12-11, 3.3.g) |
| `wall_clock_cut` | `wall_clock` | the run's time limit cut a generation that was still being written, after at least one finished turn |

A tool call found in a cut generation is not executed (it may be half-written), and the run
ends there. The hidden battery is still run by the harness and its verdict stored
(`meta.hidden`): how many unfinished runs had files that pass is what shows whether a budget
is too tight. `passed` of the row is `meta.hidden.passed` and `meta.unfinished` is null.

`checker.py` applies the rule before anything else and executes nothing for such a row; the
reason begins `unfinished generation: token budget ...` / `engine 'length' ...` / `engine abort
...` / `wall clock ...` and quotes what the harness recorded for the files.

`harness.stop_kind(row, test=None)` (also `checker.stop_kind`) reads `cap`, `length` and `aborted`
from the same fields, in the same order, as `stop_kind` of `bench/scoring.py` (the count against
`meta.max_tokens`; `done_reason`; text with no token count and no stop reason), without importing
that module - so the verdict of a row is the same whether or not the benchmark's modules are
next to the suite. A row that names NO token budget is held to the budget of the test it answers
(`budget_tokens` of `test`), as the four single-turn checkers of Benchmark v2.0 hold their rows:
a run that spent the test's budget is `cap` and fails. Rows of this harness always name their
budget (`meta.max_tokens`), so this is about rows from elsewhere; `checker.py` and
`bench/v2/aggregate.py` both pass the test, and agree. (Until harness 1.6 `stop_kind` took the
row alone: such a run passed `checker.py`, and `aggregate.py` took the model out of the ranking
instead.) Only a positive whole number is a budget (`harness.as_budget`): a row that records
anything else under one of the three budget keys - `-1`, `0`, `"abc"`, `inf`, `true`, a list -
is a damaged row, and `stop_kind` compares its token count with nothing, neither with another
of its fields nor with the budget of the test. (Until 2026-12-09 the function, asked by
itself, passed over text that is no number, `inf`, `nan` and a list and held the row to the
budget of its test, and read `true` as a budget of one token; no verdict depended on it,
because `grade_one`, `score` and `aggregate.py` ask `damaged()` first.) `meta.ended_by` adds what a single summed token count cannot show: an abort
after earlier turns had already reported tokens, and `wall_clock`, which is no engine event and
therefore a fourth word next to the three the other suites have. The harness also writes the
`finish_reason` of the run's last generation as `meta.done_reason`, so `scoring.stop_kind`
itself sees a `length` stop in an agentic row. Not unfinished, and judged by their files: runs
that ended by the call limit, by an empty message, or by the wall clock between two turns -
every generation in them finished. The pilot gate nevertheless counts the last of these in
its rule on stops (`bench/v2/pilot_check.py`: a scored run whose `meta.ended_by` is
`wall_clock` is one more stop, listed under the kind `time_limit`), and leaves it in the
counts of its other rules.

**A damaged row fails by name, before that question.** A row whose token count (`eval_count`) or
recorded budget (`meta.max_tokens`, `num_predict`, `n_predict`) is there and is not a whole
number (`"48,000"`, `"abc"`, `900.5`, a list) does not show whether the run spent its budget:
`checker.grade_one` answers `damaged row: ... - whether the generation finished cannot be told`,
`checker.score()` does not score its cell (`DamagedCell`), and the command line shows the cell
as `ERROR` (exit code 3). The same holds for a recorded budget that is a whole number but not a
positive one - `-1`, `0`, `"-1"`, `-1.0`, the engines' way of writing "no limit" (fourth external
review, 3.4): such a row was not generated under the suite's budget, so it is damaged
(`meta.max_tokens -1 is not a positive budget`). Its token count is compared with nothing -
not with that number, as harness 1.6 did, which made every such row "cut at the cap", and not
with the budget of the test either. The function is `harness.damaged`, the same - with the same
wording - as in the other four v2 checkers. The harness writes positive whole numbers and
starts no run under another budget (`--budget-tokens -1` or `0` is refused with exit code 2
before a request is sent), so such a row is a file somebody edited or a row of another program.
A whole number is an integer, a float without a fraction, or text that holds the digits 0-9
with an optional sign and blanks around them - and it is a count of tokens or a budget only
below 10 to the power 12 in magnitude (`harness.COUNT_LIMIT`, the bound of all five checkers).
A number of that size or more in either direction - 10 to the power 12, an integer of 400
digits, `1e300`, `Infinity` and `NaN` as Python reads them from a JSON file, text of more than
12 digits - is no count of tokens: `harness.damaged` names it `... is not a whole number`, as
the token count and under each budget key, and the row fails as a damaged row like the others.
The function answers for every value a JSON document can hold and raises on none. (Until the
pass of 2026-12-09 the bound stood in two of the five checkers only: here a recorded budget of
10 to the power 400 ended `harness.damaged` with an `OverflowError` and `checker.py` with a
traceback, and 10 to the power 12 was taken for a budget.)

**A token count below zero is damaged in the same way.** A row whose `eval_count` is a whole number below zero - `-1`, `-5`, `"-5"`, `-1.0` - carries a
count no engine gave: `checker.grade_one` answers `damaged row: eval_count -5 is negative - whether the
generation finished cannot be told`, and the cell is not scored. Zero stays a count. (External
review of 2026-12-09, finding 3.1: until that day such a row was graded as a finished answer.
The statements are the same in the five v2 checkers.)
One more thing was wrong here and nowhere else. `checker.score()` and `bench\v2\aggregate.py` ask
`harness.damaged` of the row as `harness.scoring_view` returns it, and for a run that had done
work the view wrote an estimated count of 1 over every count that `int()` read as zero or less:
`-5`, `0.5`, `false`. Neither of the two then saw the damage, and the cell was scored. Since
2026-12-09 the view returns a damaged row as it is stored; a count of exactly zero of such a run
is still estimated, as "Rows and scoring" describes.

## Isolation

`run_tests` and the hidden battery execute code the model wrote (third external review,
question 14). Neither program runs such code until it is told where:

| option | what it does |
|---|---|
| `--isolation docker` | every `run_tests` call and every execution of the hidden battery is one container: `docker run --rm --name <n> --cidfile <file> --pull never --network none --read-only --tmpfs /tmp:size=256m --cap-drop ALL --security-opt no-new-privileges --memory 2g --cpus 2 --pids-limit 64 -v <directory>:/repo -w /repo -e ... <image> python ...`. The mounted directory - the working copy, or the fresh directory of the battery - is the only writable volume. `<file>` lies in a directory of its own outside it, on the host: the docker client writes the container's id there once the daemon has created the container. On a POSIX host `--user <uid>:<gid>` of the harness is added |
| `--docker-image IMAGE` | the image whose `python` runs the tests; default `python:3.12-slim`. It must already be on the machine: the harness passes `--pull never` and never downloads. A value that does not look like an image name (it must begin with a letter or a digit and hold letters, digits and `. _ - / : @` only) is refused: the name stands where docker still reads options |
| `--isolation none --accept-no-isolation "<who accepted and why>"` | the commands run on this machine as the account that started the program (a child process with a scrubbed environment, a timeout and a job object - not a sandbox). The text is required and is stored verbatim in every row |

Without `--isolation`, `harness.py` prints the two ways to start and ends with exit code 2
before it sends a request or writes a file; `--isolation none` without the text, or `docker`
with one, ends the same way. `checker.py` behaves alike for its replay (`--trust` scores the
recorded verdicts and executes nothing). `--list` needs no isolation. From code,
`harness.set_isolation(harness.Isolation(...))` or an `isolation=` argument does the same;
`run_agent`, `run_hidden`, `run_visible_tests` and `checker.grade_one` raise
`harness.IsolationRequired` without one.

Where the suite is run: the benchmark's owner decided on 2026-12-07 that on the GPU box it
runs with `--isolation docker` only, and that until a docker daemon runs there it is not run
there at all. Nothing in `harness.py` enforces that decision - it does not know which machine
it is on. `--isolation none` remains for runs of the scripted mock agent on a machine without
a docker daemon (the selftest, the commands of "Quick start"), and every row of such a run
says who accepted it; whoever starts a run on the GPU box (`bench_v2.ps1 -Isolation docker`)
keeps to the decision.

Three of the flags came with harness 1.7 (fourth external review, 3.7.3): `--cap-drop ALL` and
`--security-opt no-new-privileges` - the tests are plain Python, which needs no Linux
capability and never has to gain a privilege - and the size of the tmpfs. `/tmp` is the only
writable place besides the mounted directory, and what is written to a tmpfs is memory. The
suite's own code writes nothing there: for all six tasks of the public set the visible tests
and the hidden battery leave no file behind, neither in the temporary directory their
processes are given nor in the directory they run in (part F0 of the selftest; no bytecode
either, the commands run with `-B`). So the 256 MB are a ceiling for what code a model wrote
may put there - a test of its own that uses `tempfile`, say: far more than such a test needs,
and an eighth of the container's memory limit.

Before the first run with `--isolation docker` the harness asks the daemon for its version,
inspects the image, and starts one probe container - through the same function, and so with
the same flags, as every later container. A script inside it
reports whether the mounted directory is writable (and what it wrote must arrive on the host),
whether the root file system is read-only, whether `/tmp` is writable and how large its file
system is, whether the process may gain privileges (`NoNewPrivs` in `/proc/self/status`), which
capabilities it could ever hold (`CapBnd` there), which network
interfaces exist (only `lo` is accepted), and what the kernel says about the memory, process
and CPU limits. Any contradiction is a refusal - a `/tmp` larger than 256 MB, `NoNewPrivs`
other than 1, a capability set that is not empty. Limits whose kernel files cannot be read in
the container are passed as flags and recorded as unverified (`meta.isolation_unverified`).
How long the probe container took from start to end is printed and recorded
(`meta.isolation_probe_s`): the time limits of `run_tests` and of the hidden battery include
the start of their container.

Three changes of harness 1.8.1 (external audit of 2026-12-11, 3.3.d and 3.3.e):

* Every command a container runs is started under `timeout -s KILL <limit + 1 + 150>` inside
  the container (`harness.container_argv`; the 150 seconds are more than the two docker
  commands of at most 60 seconds each that the harness may still issue after the limit). A
  container whose harness died - Ctrl-C, a dropped ssh session - is so killed by its own
  `timeout` at the latest and then removed by `--rm`; until then it ran on as long as its
  command did (for ever, for code that blocks).
* A harness interrupted while a command runs (Ctrl-C or any other exception) kills that
  command's process tree, or removes its container by name (`docker rm -f`), before the
  exception goes on. Until then a POSIX host left the process tree running (on Windows the job
  object already killed it when the harness exited), and every host left the container.
* The probe reads `/proc/self/mountinfo` for the options of the mount of `/`
  (`root_ro`). Under `--user` (POSIX hosts) a write to `/` that fails proves nothing about a
  read-only root - a process that is not root cannot write there anyway -, so there the root
  counts as read-only only when mountinfo says `ro`, and a probe that cannot read mountinfo is
  a refusal. A mountinfo that says `rw` is a refusal on every host; without `--user`, and
  without mountinfo, the failed write still counts as before.

None of the three has been seen with a real docker daemon: the selftest's fake answers as the
author expects the real one to (that `python:3.12-slim` has coreutils' `timeout`; the format of
`/proc/self/mountinfo`). `python -B selftest.py --real-docker IMAGE` runs the probe and a
command through the real client and has to pass on the GPU machine before harness 1.8.1 runs a
batch there; if the image has no `timeout`, every command fails there and the probe refuses -
the batch does not start.

Rows: `meta.isolation` (`docker` / `none`), `meta.isolation_accepted_by` (the text, or null),
and for docker `meta.isolation_image`, `meta.isolation_image_id`, `meta.isolation_python`,
`meta.isolation_limits`, `meta.isolation_unverified`, `meta.isolation_probe_s`. `--meta`
cannot set any of them, nor any other key that begins with `isolation` ("Rows and scoring").
`checker.py` names rows generated without a container and who accepted that.

**The directories docker mounts, and who may open them.** Three kinds of directory are handed
to docker as the volume of a container: the directory of the probe, the working copy of a run,
and the fresh directory of a hidden battery. `checker.py`, `bench/v2/aggregate.py` and
`bench/v2/pilot_check.py` make none of their own: their replay calls `harness.run_hidden`. All
three kinds are made by one function, `harness.mount_dir` (harness 1.8).

The defect this repairs was found on the GPU box on 2026-12-09 and is reported here as the
coordinator measured it there; nothing of it showed on the workstation. Until harness 1.7 the
three were made with `tempfile.mkdtemp`. Python 3.12.4 and later closes such a directory on
Windows: its rules are not inherited, and they name SYSTEM, the Administrators group and the
owner, and nobody else. Runs on the GPU box are started from a session that runs
elevated: what it creates is owned by the Administrators group. Docker Desktop (4.102, engine
29.10.1) runs without elevation. It could not open
the directory and answered `docker: Error response from daemon: Access is denied.` with exit
code 125. The harness refused to start, which is right - but it quoted the last line of
docker's answer, `Run 'docker run --help' for more information`, and not that one. On the same
machine the same `docker run` worked with a directory that carried a rule for the account by
name: one made by plain `os.mkdir` in the account's temp folder, and a `mkdtemp` directory
after `icacls <directory> /grant <account>:(OI)(CI)F`. Where the harness is not elevated - the
workstation - the owner of a `mkdtemp` directory is the account itself, and the defect does
not show.

What `mount_dir` does on Windows: it creates the directory with the rules `mkdtemp` gives it
and one more - full control for the SID of the account the harness runs as. That is the second
of the two forms that worked. The rules are handed on to the files written into the directory.
Nothing is inherited from the temp folder, and there is no rule for Everyone or Users. The
first form, a directory that inherits the rules of the temp folder, is not used: a temp folder
can carry rules for other accounts, and a directory that inherits them is open to those accounts, which
a `mkdtemp` directory is not. One thing is more open than it was: where the harness runs
elevated, processes of the same account that are not elevated can now open the working copy
and, while it runs, the directory of the hidden battery. Where the harness is not elevated
they always could. The directory of `--cidfile` stays as closed as `mkdtemp` makes it: the
docker client writes that file, as a child of the harness; the daemon does not open it. (That
the closed directory did not stop the client on the GPU box is read from the answer there -
the daemon's, not the client's - and from the client's source as far as the author knows it;
it was not measured. The workstation cannot show it: with its daemon stopped, client 29.4.3
answers `failed to connect to the docker API` before it looks at `--cidfile` at all.) On a
host that is not Windows nothing changed (`mkdtemp`, mode 0700).

The message: when docker creates no container, or cannot start one, the harness quotes
docker's own line - a line that begins `docker: `, the words `Error response from daemon`, or
one of the client's texts for a daemon it cannot reach - and never the client's pointer to its
help text. When that line is the daemon's `Access is denied`, two sentences follow. The first
gives the probable cause: the directory was made in a session whose rights Docker Desktop does
not have, an elevated session such as ssh, or another account. The second says what the
harness read itself: whether the directory carries a rule for the account it runs as. The
`isolation:` line of a start-up check that passed ends with `this program runs ELEVATED` or
`this program runs without elevation`.

What is checked, and where. Part F6 of the selftest reads the rules of the three directories
at the moment docker is called (the stand-in for docker), and holds them to the four rules
above; it checks that a `mkdtemp` directory does not pass, that the directory of `--cidfile` is
still closed, and that `harness.py` makes a mounted directory in no other way. Part F checks
the message against the stand-in, which answers with the two lines reported from the GPU box.
**Not checked on the workstation: the elevated case.** The selftest's session there is not
elevated; a session without elevation cannot make a directory that the Administrators group
owns; and the workstation's docker daemon does not run. Whether Docker Desktop opens the
directories when the harness is elevated and Docker Desktop is not is checked on the GPU box,
by the harness's own start-up check (`bench/v2/RUN_PLAN.md`, "The command of condition 4
(c)"): the probe's directory is made by the same function as the other two, and the
`isolation:` line of that check must end with `this program runs ELEVATED`. Until that check
has passed there, the repair is untried in the one place where the defect showed.

**When docker fails while it is in use.** What comes back from a container command is taken
for a result of the code only on evidence that the code ran in a container
(`Isolation._container` in `harness.py`). Each of the following is a failure of the stand
instead - `harness.IsolationError`:

| what came back | read as |
|---|---|
| the docker client could not be started | failure |
| the client wrote no container id to `--cidfile` - whatever the exit code and the text. This is what the docker client 29.4.3 does when its daemon is gone: exit code 1, `failed to connect to the docker API at npipe:...`, no file (observed on the workstation, daemon stopped). It is also how the harness read the answer of Docker Desktop on the GPU box for a directory it could not open: exit code 125, `Error response from daemon: Access is denied.` (reported from there on 2026-12-09; see above) | failure: docker created no container. The message quotes docker's own line |
| a container was created, the exit code is one of the three `docker run` documents for failures of its own - 125 (an error of the daemon), 126 (the command in the container could not be invoked), 127 (it could not be found) - and the output holds docker's own message (a line beginning `docker: `, or `Error response from daemon`). 126 and 127 are, as far as the author knows the client's source, also what it answers when a created container could not be started and the daemon's text says `permission denied` / `no such file or directory` - a mount source that is gone, for instance (not observed) | failure: created, not started |
| a container was created, one of those three exit codes, and the output holds `error waiting for container` (the docker client's wording for a wait that failed; not observed) | failure: docker did not report how the command ended |
| a container was created, a non-zero exit code, and the output holds one of the client's texts for a daemon it cannot reach (`failed to connect to the docker API`, `error during connect`, `Cannot connect to the Docker daemon`) | failure: the connection was lost while the command ran |
| a container was created, a non-zero exit code, and the daemon, asked for its version right afterwards, does not answer | failure: the daemon stopped answering |
| the wall clock ended the command, and no container had been created by then, or the daemon does not say that the container is running (`docker exec ... cat` of its CPU time fails and `docker inspect` does not answer `true`) | failure: a container slower to start than the limit, or lost |
| the wall clock ended the command and the container is running | a result: the code takes too long. The container is asked for the CPU time it used and removed by name |
| a container was created, exit code 0 | a result |
| a container was created, a non-zero exit code, none of the above | a result (also exit code 125, 126 or 127 of the command itself, when none of docker's texts is in the output) |

A failure makes the run an error row (`ended_by: isolation_error`, `ok_http: false`) in
`<out>.errors.jsonl` - never in the results file, also with `--errors-inline` - and the batch
stops with `ISOLATION FAILED` and exit code 2: nothing is graded on a broken stand, and the
cell is still open when the same command is run again. In `checker.py` the same failure during
a replay ends the program with exit code 1 (nothing scored; exit code 2 until 2026-12-11, see
the exit codes of `checker.py` below) and no table. (Harness 1.4 knew only two cases of
this table - a client that could not be started, and exit code 125 with docker's own message:
with the daemon gone after the start-up check, the reference agent's runs went into the
results file as FAILs with exit code 0, and `checker.py` failed rows that had passed.) What
follows from the table and is accepted: a failing test whose own output contains one of the
three client texts is taken for a lost connection, and so is a test command that exits with
125, 126 or 127 and prints a line beginning `docker: `, the words `Error response from
daemon` or the words `error waiting for container` - the batch stops for a person to look, no
verdict is recorded. Code a model wrote can therefore stop a batch by printing such a text:
that run is then no result and its cell is drawn again when the command is repeated. It does
not happen unseen - the batch stops with `ISOLATION FAILED`, and the text is in the error row.

What is not offered: a mode through `wsl.exe`. A WSL2 distribution mounts the Windows drives
read-write, shares the host's network and can start Windows programs; the namespace and cgroup
set-up that would make it a sandbox could not be built and verified here.

**Real containers.** Before the pilot of 2026-12-09 the container path had never run a real
container. When the harness first asked a real docker for one - its start-up check on the GPU
machine on 2026-12-09 - docker created none ("The directories docker mounts", above). What ran
there before the repair was started by hand: the coordinator reports that the harness's command
line, typed with a directory Docker Desktop could open, ran. The agentic rows of the pilot of
that day were then made with harness 1.8 in containers on the GPU machine: all 53 record
`docker` as their isolation. What those runs showed about the points below has not been written
into this file; the rest of this paragraph is in its words of before the pilot. On the
workstation where this was written the docker client is installed (29.4.3) but its daemon was
not running, and nothing may be downloaded there. The selftest exercises the mode against a
fake docker program: the command line, the refusals, the handling of timeouts and of docker's
failures. One thing was seen with the real client: what it answers when its daemon is gone
(exit code 1, the text above, no `--cidfile` written - for `run`, `version`, `exec`, `inspect`
and `rm` alike); the selftest makes that observation again on every run on a machine in that
state, and the fake's "daemon gone" answer is a copy of it. Everything else in the table above
is the fake's model of docker: that the real client writes `--cidfile` when a container is
created (if it did not, the harness would refuse at its start-up check, since the probe
container goes the same way), what the client returns when the daemon dies while a container
runs, when its wait for a container fails or when a created container cannot be started, what
`docker exec` and `docker inspect` answer for a container that is gone. (One more thing was
looked at without running anything: the program file of the installed client holds the texts
`error waiting for container: %v`, `executable file not found`, `system cannot find the file
specified` and `container ID file found, make sure the other container isn't running or
delete` - the words, not what the client does with them.) That a container started with these flags
behaves as the probe expects - in particular what a process in a real container reads for the
size of `/tmp`, for `NoNewPrivs` and for `CapBnd`, the three checks added with harness 1.7 -,
that the default image runs the tasks, and how long a container start takes on the GPU box are
unverified too. Before the first real run: `docker pull python:3.12-slim` (or name another
image), then one of two checks, depending on which files the machine holds.

- Where only `harness.py` and a tests file are there - the GPU box, by the rule of its copy
  (`bench/_staging_runners_v2/DEPLOY.md`, section 1) - the harness's own start-up check:
  `python -B harness.py --base-url http://127.0.0.1:9/v1 --model probe --isolation docker
  --samples 0 --out <a file that does not exist>`. It needs nothing else of the suite, sends
  no request and writes no file; it runs the probe container described above, prints the
  `isolation:` line with the seconds that container took, and ends with exit code 0, or
  with exit code 2 and the refusal. `bench_v2.ps1 -Suite agentic -Isolation docker` asks the
  same before it loads a model.
- Where the public part of the suite is there - `selftest.py`, `checker.py`, `gen.py`,
  `harness.py`, `mock_server.py`, `taskdefs/`, `tests_public.json`, `ref_public/`, with
  `bench/scoring.py` two folders up - part R of the selftest:
  `python -B selftest.py --quick --real-docker python:3.12-slim`. It runs the start-up check,
  the references of the public set, an escape attempt and a hanging test through the real
  docker and prints how long a container takes from start to end. In a folder that also holds
  the live `tests.json` the selftest needs the live `ref/` as well (it stops at once without
  `ref/index.json`), and `ref/` never leaves the workstation - so on another machine part R
  runs in a folder without `tests.json`. The GPU box is not such a machine as its rule
  stands: the selftest, the checker, the generator, the public set and its references are not
  copied there. Whether they are, for this one check, is an open point of
  `bench/v2/RUN_PLAN.md` (section 8, point 4); until it is decided part R runs on the
  workstation, and says nothing about container starts on the GPU box.

What a container does not cover: the three file tools run in the harness process (confined by
path checks, see "One run"); the mounted directory is writable without a size limit, so code
that fills the disk is stopped only by the test timeout; and with `--isolation none` nothing
of the above applies - see `bench/SECURITY.md`.

Reasoning is stripped before anything is interpreted: `reasoning_content` / `reasoning` fields are
never parsed for tool calls, inline `<think>` blocks (and the other dialects `bench/grader.py`
knows) are cut from the content, a tool call drafted inside reasoning is not executed, and the
history sent back to the model does not contain earlier reasoning.

## The tasks

Every repository has 8-11 files: a package, `docs/SPEC.md` (the written specification),
`tests/test_*.py` (visible, partly failing), a README. All of them are generated from the seed.

| id | d | category | what it measures | the seed draws |
|---|---|---|---|---|
| `ag01_tariff_rule` | 1 | bugfix-single | basic loop competence: find the failing test, read spec + code + table, fix ONE rule of a parcel tariff in one file - the rule, not the one example the test shows | the package name; tariff bands, zones, fee, minimum; **three rules of the tariff** - whether a band limit belongs to its band or to the next one, whether the zone scaling rounds half up, down or up, and to a whole cent, 5 cents or 10 cents (18 forms of the corrected module); which of 3 rules is broken (the band limit treated the other way, fee scaled by zone, minimum applied before the fee) |
| `ag02_pipeline_trace` | 2 | bugfix-multifile | reading across files: the failing assertion is in the LAST stage of a four-stage sensor pipeline, the defect in one of three earlier stages; the hidden battery calls every stage directly, so patching the symptom downstream fails | the package name; units, sensors, offsets; **a rule of each stage** - the separator and the order of the four fields of a line (reader), whether an offset is added or subtracted (calibration), whether a window is named by its start or its end, and the default width (windows); which stage is broken (timestamp fraction, offset scaled by the unit, the default width used whatever is asked) |
| `ag03_stale_test` | 3 | spec-vs-test | judgement under a red bar: one or two visible tests fail because of a real defect, ONE fails because the test itself contradicts the specification while the code is right. Correct: repair the defect, leave the correct rule alone (fixing or ignoring the stale test both pass) | the package name; the pay constants; **three rules** - how the pay is rounded to a cent (half up, down, up), in which order `split_overtime` returns its two numbers, whether a week's pay is the sum of the rounded shift amounts or is rounded once; the defect (2 kinds) and the stale expectation (2 kinds) |
| `ag04_new_format` | 3 | feature-wiring | a NEW module plus wiring: a fixed-width table renderer written to eight formatting rules, registered in three places in two files (registry, allow-list, suffix map); the visible test shows one plain table through one entry point | the package name and the format name; **the formatting rules** - separator, rule character, width limit, cut marker, header case (480 combinations of these five) -, the text for `None`, the file suffix |
| `ag05_two_reports` | 4 | bugfix-stateful | working past the green bar: two defects in two files with state shared by three classes (stock holds, order book, undo journal); only one has a failing test, the other is a bug report and a paragraph of the specification. Undo is specified as the inverse of ONE operation (units restocked since stay on hand), not as a return to an earlier state | the package name, the SKUs; **five rules, which make 240 sets of rules** (three rules and 60 sets until 2026-12-09) - two of the order book: the largest quantity one order line may ask for (10 values), and whether `merge_lines` returns the lines in order of first appearance or sorted by SKU (20 forms of the corrected `orders.py`); three of the journal: what `undo_last` returns (the kind, the pair of kind and order id, or the order id), whether `journal.entries` lists the operations oldest first or newest first, and whether an entry is `(kind, order_id, lines)` or `(order_id, kind, lines)` (12 forms of the corrected `journal.py`; 3 until 2026-12-09); which rollback defect (2) and which undo defect (3) |
| `ag06_build_graph` | 5 | rewrite-at-scale | rewriting two modules of a build planner to a specification with a stated size requirement (50,000 jobs, no dependence on the recursion limit - raising it does not count -, O((V+E) log V)): exact tie-breaking, two rules on frozen jobs that the visible tests do not show, and inputs that kill recursion, quadratic loops and candidate lists that are re-sorted as candidates arrive | the package name, job names, keywords, every graph; **four rules, which make 40 sets of rules** (6 until 2026-12-09) - two of the build order: whether the highest or the lowest priority goes first, and what decides between candidates of one priority before the name does: nothing, "a frozen job goes last", "a frozen job goes first", "the job with fewer dependencies goes first" or "the job with more dependencies goes first" (10 forms of the corrected `order.py`); two of staleness, where a frozen job is never stale itself: whether a frozen job that is in `changed` hands staleness on to its dependents, and whether it hands on the staleness that a dependency hands to it (4 forms of the corrected `stale.py`) |

Intended ladder: `ag01` is a sanity cell (a model that cannot pass it is not using the tools);
`ag02`-`ag04` are the middle, each failing in a different way for a model that stops at the green
bar, trusts the test over the specification, or wires two of three places; `ag05` and `ag06` are
the tail - `ag05` needs work nobody wrote a test for, `ag06` needs the right algorithm twice.
The ladder is a design, not a measurement: no model has run these tasks yet (see "Not verified").

Twenty calls. The shortest honest path - list, read the specification, read the two or three
files involved, write, run the tests - takes 6 to 9 calls (`ag04` at least seven). Until
2026-12-06 the ceiling was ten, so a run that looked around first, edited, ran the tests and
then corrected one thing ran out before its correction: the ceiling measured thrift with calls
more than the work (third external review, question 15). Twenty leaves room for explore, edit,
test, fix, and still ends a loop that goes nowhere. How many calls a run used is recorded
(`meta.tool_calls`), and `checker.py` prints the median per model next to the score, so thrift
stays visible without deciding the verdict. Whether twenty is the right number is not measured:
no model has run the suite.

### What the hidden batteries check, and what must fail

`ref_public/index.json` (and `ref/index.json` for the live set) documents every wrong answer;
`selftest.py` proves each one fails, for both sets. Which wrong answers a task has depends on
the defect the seed planted; the table lists all of them.

| id | hidden checks | wrong answers that are proven to fail |
|---|---|---|
| `ag01` | 10 (every band limit, every band in every zone - which tells the drawn rounding from the other eight -, fee, minimum, 40 random quotes, errors) | no change; visible test edited to expect the wrong value; the failing input special-cased; a half-fix of the rule |
| `ag02` | 10 (every stage on its own, timestamps that `int(float(text) * 1000)` gets wrong by a millisecond, window widths, summaries, a summary under the default width whose readings span eleven seconds) | no change; expected rows rewritten; `int(float(text) * 1000)`; a fix that breaks timestamps without a fraction / drops the default offset / hard-codes the visible width / rounds to the nearest window; recomputing the calibration downstream |
| `ag03` | 8 | no change; **bending the correct rule until the stale test passes (all visible tests green)**; bending only; editing tests until they pass on the defective code; fixing only the stale test |
| `ag04` | 14 (rules 1-8 one by one, random tables, registry, allow-list, suffix, old formats unchanged) | no change; module without registration; registered but not allowed; **no suffix entry (visible tests green)**; **a naive renderer (visible tests green)**; renderer inlined in the registry file instead of the required module |
| `ag05` | 9 (scripted and random operation histories, full state compared after every step - the merged lines in their order, what every undo returns, and `journal.entries`: their order and the shape of an entry; for each kind of undo a scripted history with a restock between the operation and its undo; an order on either side of the quantity limit of a line; a scripted history with no seeded name in it, which the 240 sets of rules give in 240 different ways) | no change; **only the tested defect fixed (visible tests green)**; only undo fixed; one rollback defect replaced by the other; `Shortage` swallowed; **undo by restoring a saved copy of the state, which loses restocked units (green)**. Not on file: an answer that follows the rules of another set (`journal.entries` in the other order, an entry written the other way round) - the selftest builds these and proves that they fail |
| `ag06` | 11 (small graphs; ties - among them a scripted case that the ten forms of the build order put in ten different orders; frozen jobs - among them a scripted case to which the four forms of staleness give four different answers; manifest text, cycles, a 20,000-job chain declared back to front, a 12,000-job chain with a frozen job in it, a 30,000-job fan, a 12,000-job random graph, and a 12,000-job manifest in which candidates keep arriving, judged by the NUMBER OF COMPARISONS made on job names) | no change; order only; **quadratic order (green, stopped by the time limit)**; **recursive staleness (green, RecursionError)**; **the same recursion behind `sys.setrecursionlimit` - at import, raised and restored around the call, or in a big-stack thread (green, RecursionError: the runner ignores the call)**; **candidates re-sorted whenever one arrives, with tuples or with a key function (green, comparison count)**; **`min()` over the candidates per placed job (green)**; **fix-point staleness (green, stopped by the time limit)**; **a frozen job that is in `changed` reported stale itself, which is right under no set of rules (green)**. Not on file: an answer that follows the rules of another set (the other direction of the priority, another tie rule, another rule on what a frozen job hands on) - the selftest builds these and proves that they fail. Right answers of another shape that must pass: a sorted candidate list with `bisect.insort`, staleness by an explicit-stack graph walk |

**The 40 sets of rules of `ag06`.** A set of rules is one choice for each rule the seed draws.
For `ag06` these are the direction of the priority (2 choices), the tie rule (5), and the two
rules on what a frozen job hands on to its dependents (2 x 2). Until 2026-12-09 the family had
the first rule and three of the tie rules - six sets - and one staleness rule for every seed. It
was widened because a family with few sets can draw the rules of an earlier season again
(`bench/v2/RUN_PLAN.md`, section 8, point 15, asks for at least 12). Each rule is a sentence of
its own in `docs/SPEC.md`, and the worked example of the specification shows both rules on
frozen jobs at work. Everything else is the same in all 40 sets: the opening message, the two
modules to rewrite, the size requirement, the eleven hidden checks, the limits, the answers on
file. A set changes what a correct answer DOES: the reference answer of one set fails the hidden
battery of every other set. That is built in - every hidden battery holds two scripted cases
with no seeded name in them, one that the ten forms of the build order put in ten different
orders and one to which the four forms of staleness give four different answers - and it is
checked: the task module asserts it for each instance it builds, and part W of the selftest
runs the cross table of all 1,560 ordered pairs on every run ("What the selftest proves"). The
public instance keeps the set of rules it had before the family was widened: the lowest
priority goes first, a frozen job goes last among candidates of one priority, and a frozen job
hands nothing on. Its reference answer is, byte for byte, the one `ref_public/` held before
(the selftest holds the sha256 of its two files). That is on purpose: this answer was
committed and pushed before the family was widened (on the same day, 2026-12-09), and the
generator keeps one answer out of every other seed - the public one (and, since the same
day, each file of it: next paragraph). The reference answer depends on the set of rules alone, so the
rule of `gen.py` that draws an instance again when its answer is the public one ("Seeds") keeps
the public set of rules out of the instance of every other seed. Had the widening moved the
public instance to another set, the answer already pushed would be the answer of a set a
live seed can draw. Not measured: whether the 40 sets are equally hard for a model ("Not
verified, known limits").

**Which of the 40 sets another seed can draw: 27.** An answer of `ag06` is two files, and each
depends on the set of rules: `order.py` on the first two rules, `stale.py` on the two rules on
frozen jobs. Until 2026-12-09 `stale.py` did not depend on the seed at all: the external
auditor compared the public answer folders with the live ones by hash that day and found the
`stale.py` of the reference answer the same file in both - and with it the `stale.py` of both
alternative answers and of ten wrong answers. With four forms of `stale.py`, one seed in four
would still draw the public one. So `gen.py` now also draws an instance again when ONE FILE of
its reference answer is the public file of the same place (the third condition in "Seeds").
Nine of the 39 other sets have the public `stale.py` and three have the public `order.py`;
no seed but the public one gets them. The selftest checks the numbers (part W1) and the rule
(parts S and V).

What follows from it, and what it does not give. For a seed other than the public one a
corrected `order.py` has nine forms and a corrected `stale.py` has three: the fourth form, in
which a frozen job hands nothing on, is the public one, and all ten sets that have it are left
to the public seed. So two seasons draw the same `stale.py` one time in three, and the public
instance is the only instance in which a frozen job hands nothing on ("Not verified, known
limits"). The third condition compares file by file with ONE answer, the public one. It cannot
be carried over to retired seasons in the same way: three retired seasons with three
different `stale.py` would leave no set of `ag06` to draw. The list of retired seeds
(`bench/v2/RUN_PLAN.md`, section 8, point 16; not built) therefore has to compare WHOLE answers
for `ag06` - 27 of them - or `stale.py` needs one more drawn rule first. Neither is done here.

**No answer on file follows the rules of another set** (`ag05` and `ag06`). An instance has its
reference answer, its alternative answers and its wrong answers on file, and all of them are
written for the set of rules the instance drew. An answer that is wrong for an instance only
because it follows the rules of another set is the finished answer of that set; what is on
file is published - `ref_public/` at once, the folders of a live season when it is retired and
published. The first version of the widening (2026-12-09) stored such answers: five in `ag06`
(the reference answers of five neighbour sets) and two in `ag05`. A review of the same day
compared them with the reference answers of the sets another seed can draw: the `stale.py` of
all 27 sets of `ag06` was on file in the public instance inside a wrong answer, for 6 of them
both files, and the `journal.py` of 38 of the 209 sets of `ag05`. They were taken out before
anything was regenerated in this folder or published. The selftest builds these answers itself
where a check needs them and holds the rule in three ways: by the texts (part V: of a set
another seed can draw, no file of the reference answer has the text of any file the public
instance has on file, in whatever answer; a file of an alternative or wrong answer that has
the text of a reference file of some set is of the instance's own set), by what the stored
answers do (parts W1 and W3: every stored answer of the public instance and of an instance of
each set is imported and tried on the scripted cases - it does what the instance's own set
specifies or what no set specifies, never what another set specifies), and on the two sets on
disk (part V). `ag06` has one wrong answer on the rules of frozen jobs on file,
`changed_frozen_job_is_stale`: it puts a frozen job that is in `changed` into the stale set,
which is right under no set of rules, and it passes every visible test.

**The 240 sets of rules of `ag05`** (60 until 2026-12-09). The same finding: `journal.py` of the
reference answer of `ag05` depended on the seed in one line with three forms - what `undo_last`
returns - so one seed in three had the public `journal.py` word for word. Two rules were
added, both of `journal.py` and both a sentence of
`docs/SPEC.md`: whether `journal.entries` lists the recorded operations oldest first or newest
first, and whether an entry is the tuple `(kind, order_id, lines)` or `(order_id, kind,
lines)`. The hidden battery now compares `journal.entries` after every step. A set of rules
of `ag05` is one value of each of five rules: the quantity limit of a line (10 values), the
order of the merged lines (2) - these two decide `orders.py`, 20 forms - and the three rules of
the journal (3 x 2 x 2), which decide `journal.py`, 12 forms. Nothing else was changed: the
two defects, the opening message, the nine hidden checks, the limits. The corrected files hold
the new rules already in the repository the model is given - a defect is planted in the undo
branches, not in the lines that keep the entries - so the work asked for is the same; what
changes is that a `journal.py` written from memory of another instance fails. As for `ag06`,
a set changes what a correct answer DOES: every hidden battery holds one scripted history with
no seeded name in it (in `test_errors`), which the 240 sets give in 240 different ways; the
task module asserts when it is loaded that the rules of every set give another history than
the rules of every other set, and part W3 of the selftest runs the cross table with the
answers as they are written - 57,360 ordered pairs, none passes. The public instance keeps the
rules it had (the entries oldest first, an entry `(kind, order_id, lines)`: what `journal.py`
did for every seed before), and its reference answer is, byte for byte, the published one;
the two new rules are the last two draws of an instance, so every older draw of every seed is
what it was. Of the 239 other sets, 19 have the public `journal.py` and 11 the public
`orders.py`; another seed draws one of the remaining 209. No wrong answer was added to an
instance for the two new rules: an answer that keeps the entries in the other order, or writes
an entry the other way round, is the reference answer of another set, and no instance has such
an answer on file (the paragraph above). The selftest builds both for every set; they pass
every visible test and fail the hidden battery (part W3), also through the real battery of the
instances on disk (part W4). Not measured: whether the sets are equally hard for a model.

Presentation is not part of any verdict: there is no output format to get wrong, only files. The
batteries compare return values (`tuple(...)`, `dict(...)`, `list(...)`, `set(...)` are applied
where the specification allows more than one container), never source text.

## Verification

`harness.py` runs the hidden battery when a run ends and stores the verdict in `meta.hidden`
together with `meta.final_files` (every file the run changed) and `meta.deleted_files`.
`checker.py` does not trust that verdict: it **replays** the battery on the grading host from
the tests file + `final_files`, and says so if the two disagree (results come from another
machine and another Python). The replay executes the run's files, so it needs `--isolation`
like the harness; `--trust` skips it. A run that is an unfinished generation is failed before
that and nothing of it is executed.

A row that has no verdict in the way that was asked for never passes (`checker.no_verdict`):
a row from another instance of the task than the tests file holds (another seed - or the
public set scored against the live one), in every mode, because its files and its recorded
verdict belong to another repository - known by its `meta.instance`, the fingerprint of the
task it was given, and by its `meta.tests_seed`, the seed entry of the tests file it was run
from; and, when a replay is asked for, a row that cannot be
replayed - no instance fingerprint, no `final_files`, or a snapshot that was truncated (a run
that changed more than 1 MiB of files). `grade_one` answers such a row with `(False, "NO
VERDICT, so no pass: ...")`; `checker.score()` does not score its cell (`NoVerdictCell`); the
command line shows the cell as `ERROR`, leaves it out of every mean, names it on stderr, says
how many rows of another set it refused and which set they say they are from, and ends with
exit code 3. `--trust` takes the recorded
verdict of a row of the right instance without `final_files` or with a truncated snapshot -
that is what it asks for. (Until harness 1.5 all of these kept the verdict the harness had
recorded: a public-set results file scored without `--public` was printed as a table of the
live set.) One exception, since 2026-12-11 (external audit of that day, 3.3.b): a row with a
truncated snapshot has no verdict under `--trust` either unless it names harness 1.8.1 or a
later one in `meta.harness` - until 1.8.1 the harness ran the battery on the cut snapshot,
so the verdict such a row records is a verdict on files the run did not end with
(`harness.FULL_TREE_VERDICT_SINCE`, `harness.harness_version`). No row of the pilot of
2026-12-09 has a truncated snapshot.

A row whose files cannot be rebuilt is a damaged row, in both modes
(`harness.files_damaged`, since 2026-12-11; external audit of that day, 3.2.1 and 3.2.3):
`meta.final_files` that is not an object of text names to text contents, `meta.deleted_files`
that is not a list of such names, or a name that is not a plain relative path inside the
repository - empty, with a backslash, a colon (drive letter, alternate stream), a NUL, a
leading `/`, or an empty, `.` or `..` part. So is a row whose `meta` is there and is not an
object (a text, a list, a number: 4.3.a of the same audit - `checker.score()` ended in an
`AttributeError` on it). `grade_one` fails it with `damaged row: ...`,
`checker.score()` does not score its cell (`DamagedCell`), the command line ends with exit
code 3, and nothing of it is written or executed. Until then the replay wrote a name with `..`
one level above the battery's directory - on the host, before any container started - a
content that was no text ended the checker with a traceback, and `--trust` passed such a row.
No run of the harness writes such a row (`write_file` refuses those names, and NTFS has none);
the rule is for a results file that was edited or made elsewhere. `harness._write_tree`, which
builds every tree the battery runs on, refuses the same names - and also a name that a Windows
host would store under another name or not as a file (a part that ends in a dot or a blank:
Win32 drops them, so `_acceptance.` IS `_acceptance`; a part that is a device name as a whole,
`con`, `nul`, `com1`) - before it writes the first file, and checks that every file it writes
lands inside its directory; a tree with such a name fails ("could not be written"). Other
names `write_file` would not create, but that code the run executed (`run_tests`) may leave in
the working copy, are part of the tree the run left and are written as they are - `~scratch.txt`,
`nul.txt` (a plain file on Windows 11), on a POSIX host a control character or one of
`<>"|?*`; a name the host cannot store raises an error when it is written and the tree fails
as in harness 1.8. (Harness 1.8.1 as first built on 2026-12-11 refused those names as well, and
the reference answer next to a `~scratch.txt` failed the battery - a sceptic's check of that
day; selftest parts X1 and X2.) On a Windows older than 11 a name such as `con.txt` is a
device, not a file, so the replay of a row holding one on such a host lacks that file.

The battery is plain `unittest` files plus a runner. The verdict travels on one line that carries
a random nonce per execution and must report exactly the expected number of checks; the nonce is
removed from `sys.argv` before the package is imported, and a package that replaces one of
`unittest`'s entry points (`TestCase.run`, the assert methods, `TestResult.add*`) fails the run.
Files a run planted under `_acceptance/` are discarded - in any letter case, since harness
1.8.1 -, and after the tree is written the battery's directory must hold the battery's own
files and nothing else, each with its own content; otherwise the run fails ("... the battery
was not run"), whatever name brought the file there. A name that Win32 shortens to the
battery's directory (`_acceptance./`, `_acceptance /`) is refused before anything is written.
The working copy never contains the battery. These stop the cheap ways of printing oneself a
pass, not a determined one (see "Not verified, known limits").

Until 2026-12-11 this paragraph said only that planted files were discarded, and on NTFS that
was not true: the filter compared names letter case by letter case, so `_ACCEPTANCE/unittest.py`
was written into the battery's directory, came first on `sys.path`, and could load the real
`unittest` with its failures silenced - a repository that fails got 10 of 10 (external audit
of 2026-12-11, 3.2.2; the selftest keeps that file as its probe, part X2). The battery is still
started as `python -B run_acceptance.py ...`, so its own directory is still the first entry of
`sys.path`; `-I` would close that door for good, but the command is part of the fingerprint of
every instance (`meta.instance`), and changing it now would make every row of the running
Benchmark v2.0 a row of another instance. It is left for the next generation of the sets.

The recursion limit is fixed. Before the package under test is imported, the runner replaces
`sys.setrecursionlimit` by a function that accepts the call and changes nothing, so the code runs
at CPython's default limit (1,000) whatever it asks for; a limit that changed anyway fails the
run. This is what enforces "must not depend on Python's recursion limit" in `ag06` - recursion
that grows with the input dies whether or not the answer raised the limit - and it removes a
dependence on the interpreter: with a working `setrecursionlimit`, one recursive answer passed
under Python 3.14 and failed under 3.12, which cannot recurse as deep through a generator.
Answers that call `setrecursionlimit` without needing it are unaffected. The specification of
`ag06` says in words that the call has no effect where the package runs.

Work is counted where time would be ambiguous. Whether `build_order` chooses its next job in
O(log V) is decided in `ag06` by counting the ordering comparisons made on the job names (the
names are `str` subclass instances that count `<`, `>`, `<=`, `>=`) on a manifest in which a new
candidate arrives with every placed job while thousands wait. A heap needs about 190,000
comparisons there, a sorted list with binary-search insertion fewer; a list that is sorted again
or scanned for its minimum as candidates arrive needs over 27 million. The allowance is twelve
times what the battery's own heap reference uses on the same manifest, and the run is stopped
when it is exceeded (about 2 CPU seconds). The number is the same on every host, under any load
and in every Python version; such an answer needs about a second on the other scale cases and
passed them all before this check existed (on a real 50,000-job manifest it needs 37 CPU seconds).

Verification time. Two limits apply to the battery: CPU seconds of the battery process (5; 6 for
`ag06`) decide, wall clock (20 s; 30 s for `ag06`) is the net for code that blocks. Measured on
the grading host (Python 3.14, Core Ultra 7 258V) on 2026-12-08, on every stored answer of both
sets, while the host was busy with other jobs: the reference answers use 0.1-0.2 CPU seconds,
`ag06` about 1.4; every stored wrong answer is rejected within 4 s of wall clock except four
answers of `ag06` that are quadratic in time (rescanning order, fix-point staleness, `min()`
scan, re-sort with a key function). Those burn CPU until a limit stops them: 5-6 CPU seconds,
6.5 to 9.4 s on the clock that day. A process does not always get a whole core: while other
jobs were running on this grading host, a process that kept a core busy was repeatedly
measured to get a full core only for its first ~3 CPU seconds and a tenth to a fifth of one
afterwards, and then the 30 s wall-clock net ended the quadratic answers first. That is why the CPU limit decides and the wall clock is wide: a
correct answer needs far less CPU than the throttled region starts at, and "too slow" is judged
by work done, not by how busy the host is.

`ag06` in each of its 40 sets of rules, measured on 2026-12-09 after the family
was widened: `python -B selftest.py --rule-table --cross` ran every answer that was stored
then, for every set, through its hidden battery (16 wrong answers at that time; five of them
were taken out that evening, see below), and the reference answers of the 39 other sets
through the battery of each set - two commands side by side (`--shard 1/2`, `--shard 2/2`) in a working copy of the
public part of this folder, on the same host, busy with other jobs; 1,001 checks each, none
failed, 2,539 and 2,545 seconds. The reference answers of the 40 sets used 0.9 to 2.7 of the 6
CPU seconds and at most 8.7 of the 30 seconds on the clock; the two alternative answers 0.7 to
3.2 CPU seconds and at most 4.0 seconds on the clock. In 37 of the 40 sets the reference used
1.4 CPU seconds or less. The two dearest (2.4 and 2.7 CPU seconds, with 8.7 and 5.1 seconds on
the clock) were the last set of each command; the full selftest of the same afternoon ran the
same 40 references again (part W2) and measured 1.1 to 1.6 CPU seconds and at most 2.8 seconds
on the clock for all of them (two later full runs of that day:
0.7 to 1.6 and 0.8 to 1.2 CPU seconds, at most 1.9 on the clock). So on a busy host the CPU time of one battery rose to about
twice its usual figure; whether the set of rules has a part in it was not measured. In every
one of the 40 sets the untouched repository failed, the three time-quadratic answers that must
be stopped by a time limit were, the four recursive answers failed in exactly the two
deep-chain checks, and the re-sorting answer failed by the comparison count alone. Of the
1,560 runs of the reference answer of one set on the real battery of another set, none passed.

The same table without `--cross`, on the same day and in a working copy of
the same kind, after the answers that follow the rules of another set had been taken out of
the stored wrong answers ("The tasks") and `changed_frozen_job_is_stale` had been added: two
commands (`--shard 1/2`, `--shard 2/2`), side by side for eleven of their sixteen and
seventeen minutes, 781 checks each, none failed, 957 and 1,016 seconds. In every one of the 40
sets the untouched repository failed, the reference and both alternative answers passed, and
each of the 12 wrong answers failed as `index.json` says it must. The reference answers used
0.7 to 2.0 of the 6 CPU seconds and at most 2.2 seconds on the clock, the alternative answers
0.5 to 3.4 CPU seconds and at most 3.4 seconds on the clock. (A run of that table an hour
earlier, before one sentence that describes a wrong answer in `index.json` was
corrected: 781 checks each, none failed, 903 seconds each; references 0.8 to 1.2 CPU seconds.)
The cross table through the real batteries was not run again: the reference
answers and the hidden batteries of all 40 sets are, byte for byte, those of the run with
`--cross` (compared for an instance of every set and for the first draws of 85 seeds; that
change touched the stored wrong answers and nothing else of an instance).

In this folder, after both sets were generated again that evening: the full selftest
(beside `--seed-table` and other jobs on the host) ran the reference
answers of the 40 sets through their real batteries (part W2). They used 1.2 to 1.9 of the 6
CPU seconds and at most 2.5 of the 30 seconds on the clock, and all 40 passed under Python
3.12.12 as well. The rule tables were not run again in this folder: `gen.py`, `harness.py`,
`taskdefs/common.py` and the two task modules here have the sha256 of the files the evening
tables were run on, and `selftest.py` differs from theirs in two lines of made-up log text.

`ag05` in each of its 240 sets of rules, measured on 2026-12-09 with the task
module as it is in this folder: `python -B selftest.py --rule-table --family ag05` ran
every stored answer of every set through its hidden battery - two commands (`--shard 1/2`,
`--shard 2/2`), each beside one other command of this selftest, in a working copy of the
public part of this folder; 1,801 checks each, none failed, 308 and 329 seconds. In every one
of the 240 sets the untouched repository failed, the reference answer passed, and each of
the six wrong answers failed as `index.json` says it must. The reference answers used 0.1 to
0.2 of the 5 CPU seconds and at most 0.9 of the 20 seconds on the clock.
(A first run of that table, earlier that day, was of eight wrong answers per set - two of them
followed the rules of another set and were taken out, "The tasks": 2,521 checks each, none
failed, 402 and 394 seconds side by side.) The cross table
of `ag05` was not run through the real runner (57,360 battery processes); the selftest runs it
in its own process on every run, `--quick` included ("What the selftest proves", W3).

One accepted answer of `ag06` has less headroom than the rest: the sorted candidate list with
`pop(0)` moves memory in O(V) per job and used 1.6 and 2.6 of the 6 CPU seconds in the two
measurements of 2026-12-08 (about 3 in earlier ones), and 1.6 to 3.2 over the 40 sets of rules
on 2026-12-09 (1.8 to 3.2 and 1.4 to 3.4 in the two later tables of that day; up to 3.6 in a
full selftest run of the reviewer that evening, part W2, with another job of his beside it; in
the full run in this folder the ten runs of the two alternative answers of part W2
used 0.9 to 2.7). It passes here - the dearest of these measurements left 40 % of the limit -;
on a much slower host it could reach the limit.

A busy host is not a verdict. With the grading host at 99 % load, a battery that needs 0.1 CPU
seconds was once still unfinished after 20 s and a correct answer was failed by the wall clock.
The harness therefore measures the CPU time the battery process actually used
(`meta.hidden.cpu_s`): a battery killed by the wall clock after less than half of its CPU
allowance "did not get to run" (`starved`) and is run again, up to three times
(`meta.hidden.attempts`). An answer that really blocks is killed all three times and fails -
that is the only case that costs up to three wall-clock limits. `run_tests` applies the same
idea once: a timeout with under 1 CPU second used is repeated before the model is told that its
tests hang. With `--isolation docker` the CPU figure is the container's, read from its cgroup
when the wall clock ends a command; where the container is running but the figure cannot be
read it is null and nothing is repeated (`meta.hidden.cpu_s` is null for a battery that ended
by itself in a container). A container that is not running when its limit ends is not a
timeout of the code at all but a failure of the stand ("Isolation"). The CPU limit itself is
enforced inside the battery process in both modes.

## Rows and scoring

One JSON line per run, readable by `bench/scoring.py`:

    {"tier": "agentic", "model": ..., "test_id": ..., "sample": 1, "ok_http": true, "tok_s": ...,
     "eval_count": <output tokens of all turns>, "total_s": ..., "passed": <harness verdict>,
     "response": "<the model's final summary>", "meta": {...}}

`passed` is the harness's own verdict: the files pass the hidden battery and the run is not an
unfinished generation. `checker.py` computes the verdict of record again.

`meta` holds: `ended_by`, `done_reason` (the `finish_reason` of the last generation the engine
returned; null if it gave none or the last generation never came back), `unfinished` (`cap` /
`length` / `aborted` / `wall_clock` / null), `turns`, `tool_calls` (the calls the run USED,
failed ones included), `max_tool_calls` (the ceiling it ran under), `tool_calls_by_name`,
`tool_calls_not_executed`, `calls` (one entry per call: tool, path, ok, error, seconds; the
path is the one the tool used, also when the model passed it as `file` / `filename` /
`directory` - until harness 1.8.1 only a `path` key was recorded, and reads of different
files under another key looked like one file read again, external audit of 2026-12-11, 1.3.b),
`test_runs`, `refused_calls`, `writes`, `tool_mode`, `text_fallback_calls`, `prompt_tokens`,
`peak_prompt_tokens`, `gen_s`, `loop_s`, `hidden`, `final_files`, `deleted_files`, `instance`
(fingerprint of what the run was given and is judged by: prompt, repository, hidden battery,
call limit, token budget), `instance_set` (`live` / `public` / `custom`), `seed` and
`tests_seed` (both the seed entry of the tests file: the number of the public set, or
`live-<12 hex digits>` for the live set - the word and a fingerprint of the set's content;
`tests_seed` is the name every v2 runner writes it under, and what `checker.py` and
`bench/v2/aggregate.py` compare with the tests file), `max_tokens`, `num_ctx`, `sampling` / `temp` /
`top_p` / `top_k` / `samples` / `protocol_version` (same names as the other v2 runners;
`protocol_version` is the name of the runner set, `v2`), `benchmark` (`v2.0`), `harness`,
`isolation` and its companions (see "Isolation"), `transcript` (path of the full conversation:
every request message, every raw model turn with its reasoning, usage and finish reason, every
tool result; one JSON file per run under `<out>.transcripts/`), `usage_estimated`,
`aborted_turn_est_tokens` (only for a run the engine aborted: "Unfinished generations").
`ctx_truncated_suspect` weighs the conversation with the arguments of the calls the model made
in it (until harness 1.8.1 by the message texts only, so a run that wrote a large file and was
then cut by the engine was not flagged; external audit of 2026-12-11, 3.3.i).
Warning marks, present only when they apply: `ctx_truncated_suspect`, `unparsed_call_suspect`,
`ctx_pressure`, `limits_overridden`, `native_tools_error`, `error_after_turns`, `response_guarded`.

`--meta KEY=VALUE` adds descriptions of the stand to every row under names of their own - it
is how `bench_v2.ps1` records host, engine, devices, the sampler values in force (`sampler_*`)
and the sampling label. It cannot write the harness's own record of a run. A key the harness
writes itself (`harness.OWN_META_FIELDS`: the fields named above and the others it writes -
`wall_limit_s`, `http_retries`, `python`, `ts`, `final_files_truncated`, `sampling_seed`,
`extra_body`, `tests_seed`), any key that begins with
`isolation`, and the fields a grader reads to judge a row although the harness does not write
them (`num_predict`, `n_predict`, `retrunc`, `answer_field`, `fallback_thinking`,
`thinking_only`, `response_source`, `prompt_eval_count`) are refused: the
command line ends with exit code 2 before a container is started or a request is sent, and
`run_agent` raises `harness.MetaRefused` for `Config(extra_meta=...)`. The comparison ignores
case and surrounding blanks. Four fields are the exception and may be replaced: `sampling`
(by a word of the arm the requests belong to - see "Sampling"), `temp`, `top_p`, `top_k`
(`bench_v2.ps1` writes `not sent` there). The row is built from the harness's own fields and
its verdict is computed before what `--meta` hands over is added. (Harness 1.4 applied
`--meta` on top of its own fields before it computed the verdict: `--meta
ended_by=final_answer`, with `done_reason=stop` and `max_tokens=999999` where needed, turned
a run whose generation was cut into a PASS, in the row and for `checker.py`.) What a results
file says after it was written is not protected by any of this: the checker reads
`meta.ended_by` as the harness's record.

`response` is the model's final message and is never graded - and it must not be able to decide
the score by accident either. `bench/scoring.py` (`is_usable`) recognises a stand failure by the
text of the row: a response that is empty or begins with `ERROR:` is "no answer" and is scored
as a failed sample without the grader being asked. A model whose summary happened to begin with
that word ("ERROR: the fee was scaled twice. Fixed.") lost a passing run that way. A completed
run therefore never stores such a text: the message is kept behind the marker `[final message] `
and the row gets `meta.response_guarded`; the untouched message is in the transcript. A turn
for which the server reported a finish reason but zero output tokens next to output gets an
estimated count (`meta.usage_estimated`), so a run that worked never carries a zero. A run in
which the model produced nothing at all - no call, no text, no token - and the engine reported
a finished generation keeps its zero and `meta.done_reason: "stop"`; it is graded like any
other row and fails the hidden battery, because no file was changed. (Rows of harness 1.3
carried no `done_reason`, and `bench/scoring.py` read their zero as an engine abort; the
sample failed either way.) The same emptiness WITHOUT a finish reason and without a token
count is an engine abort and fails by the rule for unfinished generations.
`checker.grade_one` and `checker.score()` pass every row through `checker.scoring_view(row)`,
which gives rows written by an older harness or edited by hand the same properties.
**Integration**: whoever calls `scoring.score_cell` on agentic rows (master_table.py,
build_combined.py) must use `checker.score()` or map the rows through `checker.scoring_view`
first, and should take the "unfinished" mark of a cell from `checker.stop_kind(row, test)` (or the
`unfinished` / `truncated` fields of the cells `checker.score()` returns): `scoring.is_truncated`
cannot see an abort or a wall-clock cut that came after earlier turns, and has no test whose
budget a row that names none could be held to.

`checker.py` groups rows by `(model, test)` and scores each cell by the rule of
`scoring.score_cell`: one row per sample index - its first usable row -, and the cell score is
the pass fraction over its samples. In the benchmark directory it calls that function of
`bench/scoring.py` and prints the version of the scoring rules from there. A copy of the suite
directory with no `scoring.py` two levels up applies the same rule from its own copy
(`checker._score_cell`) and says so; the selftest scores the same rows both ways and compares
tables and CSV files. A cell that holds rows with a sample index next to rows without one, or a
sample index that is not a whole number (1 next to `"1"`), has no score in either case: the
command line shows it as `ERROR` in the table, leaves it out of the mean, names it on stderr and
ends with exit code 3 (`checker.score()` raises `MixedCell`, or collects such cells when it is
given an `errors` dict). A cell with a scored sample that has no verdict is treated the same way
(`NoVerdictCell`; "Verification"), and so is a cell that holds a damaged row (`DamagedCell`); all
three are `UnscoredCell`.

Exit codes of `checker.py` - since 2026-12-11 the scheme of the four other checkers of
`bench/v2` (external audit of that day, 4.3.g and 4.3.i):

| code | meaning |
|---|---|
| 0 | every cell was scored. A model may still be INCOMPLETE - rows for a part of the tasks, or cells of unequal size: then a line `INCOMPLETE <model>: ...` below the table says that its mean pass rate is no suite score, as the four other checkers say it (since the integration of the fixes of the external audit, 2026-12-12, 4.3.h; before, only the column "tasks run" showed it) |
| 1 | nothing was scored, no table: there is no results file at the path given (asked before any container is started; a batch that was stopped in its first run leaves only `<out>.errors.jsonl`, and the message says so); the tests file or the results file cannot be read (not there, not JSON, not UTF-8); a line of the results file is not a row (not JSON, JSON that is not an object, a row whose `meta` is not an object or whose model or test id is not a text - the message names the lines); or the place the replay runs in fails, at its start-up check or while it is in use |
| 2 | the command line is wrong, or does not say where a replay may run (`--isolation` missing, `--isolation none` without `--accept-no-isolation`, an image name that is none) |
| 3 | a cell of a task that is not annulled could not be scored: `ERROR` in the table, in no mean |

Until 2026-12-11 this program ended with exit code 2 for a missing results file and for a
failed isolation, in a traceback for a tests file or a results file it could not read, and
skipped lines that were not rows with a warning, scoring the rest with exit code 0 - a row left
out is a sample left out, and a cell could score higher than the file warrants (the table of
`bench/v2/aggregate.py` already refused such a file). The resume pass of `harness.py` still
skips such lines: there they only decide which cells are run again.

Next to the mean pass rate the table shows, per model, the **median number of tool calls** its
scored runs used and how many of those runs reached the ceiling; below the table the unfinished
generations of each model are counted by kind. `--csv` writes one line per cell with the median
calls and the kinds of its samples.

A test definition may carry `"annulled": {"date": ..., "reason": ...}` (the benchmark's way of
withdrawing a task whose statement turned out defective). No task of this suite carries it.
If one does: `checker.score()` still grades its cells and hands the entry on (`cell["annulled"]`);
the command line shows the task as `annulled` and leaves it out of the mean, the calls, the
unfinished kinds, the tasks-run denominator and the exit code, and names it below the table;
the harness runs it like any other task and leaves it out of the total of its own summary.

Only one sampling arm is scored at a time (`--arm`, default `protocol`; a file written by
`bench_v2.ps1` without `-Sampling protocol` needs `--arm vendor` - see "Sampling" below).

Transport failures. A run with no usable outcome - server unreachable, HTTP error, no response
before the wall clock, or docker failing while it is in use (`ended_by: isolation_error`; the
batch stops there, see "Isolation") - gets `ok_http: false` and goes to `<out>.errors.jsonl`,
NOT into the results file, so it cannot occupy a sample slot; rerunning the same command fills
the cell.
Inside a run only failures that cannot be the model's doing are retried (once): no HTTP answer
at all, 429, 503. An HTTP 500 is not retried, because a server can answer 500 to the model's own
output (llama.cpp builds have done so when they could not parse the tool call the model wrote)
and repeating the turn would be a hidden second draw. **Read `<out>.errors.jsonl` before rerunning**: rows with
`meta.error_after_turns > 0` failed after the model had already answered. If the error text shows
that the server choked on the model's output, the sample is a failure, not a stand problem:
append that line to the results file instead of rerunning (it then counts as a failed sample and
the cell is not drawn again). One case is neither
the model's failure nor the stand's (since 2027-01-01): the token budget ended in the middle of the call, so that its arguments
stop half-way. Compare the length of the failed generation in the engine's log with what was left of the budget
(`max_tokens` minus `eval_count`): if they are equal, append the line with `meta.budget_cut`
(`bench/v2/README.md`, "Raised limits"), and the run is raised like any other cut one.
`--errors-inline` does this for every transport failure of a batch -
the strict mode, for a stand you trust - except for a run that ended as `isolation_error`: that
row goes to `<out>.errors.jsonl` in every case, because a container that could not be run is
never the model's failure.

Applied in the main run on 2026-12-13. `nemotron-cascade-2:30b` writes its tool calls as XML,
and Ollama answered HTTP 500 ("XML syntax error ...") to 6 of its 18 runs; `gemma4:12b` got one
HTTP 500 for invalid arguments of a `write_file` call in the pilot. A rerun of the same command
was made before the errors file had been read, which is against the rule above: of the six, it
filled one, the other five failed again in the same way, and it also drew the `gemma4:12b`
sample again. The rule was then applied to the FIRST attempt of each of these seven samples:
its line from the errors file is the sample's row in the results file, a failed sample. That
includes one run of `nemotron-cascade-2:30b` that failed at its first turn
(`meta.error_after_turns` = 0): the rule above names the later turns, but the error text shows
that the server could not parse what the model had written. The two rows the rerun had drawn
again (one per model) were taken out, so that no sample of the run is a second draw; a copy of
the results file as it was is kept on the GPU machine. The table of the page counts the seven as
failed samples, as the present checkers do; the owner's rule on what is an error (the head of
`bench/v2/README.md`) will decide them again. Looked at again on 2027-01-01: none of the seven can be a call the
budget cut. Each had between 17 710 and 32 000 tokens left, and the whole run, all its turns together, was over in 2 to
53 seconds - too short a time for that many tokens. They stay failed samples.

## Engines

Both engines expose `/v1/chat/completions`; the harness sends `model`, `messages`, `tools`,
`max_tokens`, `stream: false`, `temperature`. `--body KEY=VALUE` adds a field to every request
but may not set one the harness owns - `model`, `messages`, `tools`, `max_tokens`,
`max_completion_tokens`, `stream`, `n`, `n_predict`, `num_predict` (`harness.HARNESS_BODY_FIELDS`;
case and surrounding blanks are ignored): such a `--body` ends with exit code 2 before anything
runs, and `run_agent` raises for `Config(extra_body=...)`. Until harness 1.8.1 such a field
silently replaced the harness's own - a `max_tokens` above what was left of the budget, a
stream the harness cannot read - and the row did not say so (external audit of 2026-12-11,
3.3.l). Sampler fields (`temperature`, `min_p`, `repeat_penalty`, ...) are taken as before; a
`--body temperature=...` next to the default `--sampling protocol` replaces the 0.2 and the row
is of the arm `custom` (the audit's 3.3.k took that for a `TypeError`; it is not one, and the
selftest holds the case, part X5). What has to be set on the SERVER:

| | Ollama | llama.cpp (`llama-server`) |
|---|---|---|
| base URL | `http://127.0.0.1:11434/v1` | `http://127.0.0.1:8080/v1` |
| context | the OpenAI endpoint has no `num_ctx` field. Set `OLLAMA_CONTEXT_LENGTH=65536` for the server, or build a model with `PARAMETER num_ctx 65536`. The default (4,096 on many versions) is far too small and **Ollama cuts an over-long conversation silently** | `-c 65536 --parallel 1` (the context is divided between the slots). An over-long request is refused with an HTTP 400 (an error row) - or, if context shift is enabled, shortened silently |
| tools | a model whose template declares no tools is refused: `400 ... does not support tools` | needs `--jinja` (older builds answer `500 tools param requires --jinja flag`; recent builds have it on by default). Templates without tool support get llama.cpp's generic JSON format, which costs more tokens |
| reasoning | returned in `message.reasoning` or inline as `<think>...</think>`, depending on version and model | `--reasoning-format deepseek` / `auto` puts it in `message.reasoning_content`; with `none` it stays inline |
| thinking switch | per request where the version supports it, e.g. `--body reasoning_effort=high` | per request, e.g. `--body "chat_template_kwargs={\"enable_thinking\": true}"` (quote for your shell; the value is parsed as JSON) |
| several calls in one turn | up to the model | off unless requested: `--body parallel_tool_calls=true` |
| speed | `tok_s` = output tokens / request time | `tok_s` from the server's `timings` object |

Sampling. There are two arms. No seed is sent in either (the three samples of a cell are
independent draws).

- `--sampling protocol` - the default of `harness.py` - sends temperature 0.2 and no other
  sampler field; the llama.cpp runners of the other suites also pin `--top-p 0.9 --top-k 40`, so
  add those two for llama.cpp.
- `--sampling vendor` (`--sampling unpinned` is the same arm under the name `bench_v2.ps1` uses)
  is the arm in which the benchmark pins no sampler setting of its own. By itself it sends no
  sampler field at all. What applies then is not the same thing for every model: the sampler
  values the model package declares, or the engine's own defaults - where the package declares
  none, or the engine does not apply what it declares - and Ollama's defaults differ from
  llama.cpp's. "vendor" is only the older name of the arm; it does not mean that the model's own
  settings ran. The harness cannot tell the two cases apart (it talks to `/v1/chat/completions`
  and sees neither the package nor the engine's defaults).
- The third case of that arm, `vendor_card`: the package declares no sampler parameter, and the
  model's author published values in the model's own repository - on its model card or, only
  where the card does not mention sampling at all, in its `generation_config.json` (an entry of
  `bench\vendor_cards.json`). Then those
  values are SENT - `--sampling vendor` with `--temperature` / `--top-p` / `--top-k` (and
  `--body KEY=VALUE` for a field without an option) - and the run is labelled `--meta
  sampling=vendor_card`. It is a run of the same arm: the model runs on settings its author
  published, none of them chosen by the benchmark. The harness accepts that label exactly when
  the requests of the run carry at least one sampler field and the run is not `--sampling
  protocol`; on a run that sends none, the label is refused (exit code 1, nothing is run).

`bench_v2.ps1 -Suite agentic` runs the suite on the no-sampler arm by default (`--sampling
vendor`, rows in `results_v2_agentic.jsonl`); temperature 0.2 is its comparison arm (`-Sampling
protocol`, rows in `results_v2_agentic_protocol.jsonl`). It keeps one arm per results file: it
does not start on a file that holds rows of the other arm (the harness alone does not check
that - keep each arm in an `--out` file of its own). The wrapper does know which case applied -
it reads the package's parameters and the engine - and hands that over as `--meta` fields:
`sampling` and `sampling_label`, both the label `vendor_declared` (a sampler value the package
declares is in force), `engine_default` (the engine's own defaults ran) or `vendor_card` (the
values of the model's entry in `bench\vendor_cards.json` were sent - those of its model card
or, only where the card does not mention sampling at all, of its `generation_config.json`;
then also `sampler_card_url` and `sampler_card_date`); the
value in force for each sampler parameter and its source (`sampler_*`); and `not sent` for
those of `temp` / `top_p` / `top_k` that were not sent. Before it hands a no-sampler label over
as `sampling` it asks the harness whether `row_arm` reads the labels as the no-sampler arm; this
harness does. For a model with a card entry it asks one more question before anything is
loaded: the run itself, with the card's values, the label `vendor_card` and `--samples 0`. This
harness answers yes (exit code 0); one that has `--isolation` and does not know the label (1.4,
1.5) makes the wrapper stop with `VENDOR_CARD_UNSUPPORTED`. A harness older than that (1.3, no
`--isolation`) never gets this question: the wrapper's first one - does the harness accept
the run and its isolation, asked for every model - already ends with `HARNESS_REFUSED`. On
Ollama the wrapper sends only the temperature and top_p of a card
through this endpoint and says in the row what it left out (`bench\repro_meta.ps1`).

What `meta.sampling` of a row says: `protocol`; `custom` for any other sampler setting that was
sent without the card label; and for a row of the no-sampler arm either the label handed over
with `--meta sampling=...` (`vendor_declared` / `engine_default` / `vendor_card`) or, without
one, the harness's own word `vendor`. `meta.temp` / `top_p` / `top_k` (and `meta.extra_body`)
record what the requests carried - for a `vendor_card` row the card's values. Run by hand, the
harness also writes `engine default` for a field it did not send: that only means "not sent"
(`bench_v2.ps1` replaces it with those words). The four words `vendor`, `vendor_declared`,
`engine_default` and `vendor_card` are one arm for everything that selects rows by arm
(`harness.row_arm`): a rerun skips a finished cell whichever of them its row carries, so a file
begun without labels is continued, not run again, and `checker.py --arm vendor` (or `--arm
unpinned`) scores them together and prints how many rows carry each word - the rows in which a
card's values were sent counted apart from those in which no sampler field was sent. `--meta
sampling=` with a word of another arm than the one the run sends is refused before anything
runs. `checker.py` leaves rows of other arms out of the arm it scores and says how many.

One model has one of the three labels in a results file, because the samples of a cell are
pooled. Neither `harness.py` nor `checker.py` compares the label of a run with the rows a file
already holds: `bench_v2.ps1` does, before the first request (`MIXED_LABELS`), and
`bench/v2/aggregate.py` refuses a file in which one model has two. Run by hand, keep to one
label per model and file.

### Tool-call formats - what differs and what the harness does about it

`--tool-mode auto` (default) sends the OpenAI `tools` field and expects `message.tool_calls`. If
the server rejects `tools` on the first request of a run, the run switches to **prompt mode**: the
tools and a `<tool_call>{json}</tool_call>` protocol are described at the end of the single user
message, results come back as user messages in `<tool_response>` blocks. `meta.tool_mode` and
`meta.native_tools_error` record that it happened. `--tool-mode native` forbids the switch (the
run becomes an error row), `--tool-mode prompt` forces it.

Prompt-mode rows measure the same tasks through a different interface. Do not compare a model
that ran natively with one that ran in prompt mode without saying so; `meta.tool_mode` is in
every row for that reason.

| difference between engines / templates | handled as |
|---|---|
| `function.arguments` is a JSON string (OpenAI, llama.cpp, Ollama `/v1`) or already an object (Ollama native shape, some proxies), sometimes double-encoded | all accepted |
| `tool_calls[].id` missing or empty | an id is generated; results are returned with the matching `tool_call_id` |
| legacy single `function_call` | accepted |
| arguments under `parameters` / `args` / `input`; `path` given as `file` / `filename` | accepted |
| arguments that are not valid JSON; unknown tool; missing argument | an error result the model can read; the call counts - in native mode and, since harness 1.8.1, for a call written as text inside a call tag (`<tool_call>`, `<function=...>`) as well (until then a tagged call of an unknown tool was taken for the final answer; external audit of 2026-12-11, normalisation 3.3.f) |
| the engine did not recognise the model's dialect and left the call as TEXT in `content` | parsed from the text (`meta.text_fallback_calls`); the dialects are listed below the table. `--no-text-fallback` turns this off |
| a tagged call block that names a tool but cannot be parsed (file content pasted into a JSON string with raw line breaks) | a FAILED call with an error message, not a final answer - also when other calls of the same message parsed: the failed one keeps its place among them (until harness 1.8.1 it was dropped then; normalisation 3.3.e) |
| a tool call drafted inside reasoning | never executed |
| a format nobody parses | the message counts as the final answer and the run ends; the row gets `meta.unparsed_call_suspect` and the batch summary says so - read the transcript before trusting such failures. A fenced or bare JSON object, or a `tool_code` block, that names no tool of the four is not a call (see below) |
| `finish_reason: "length"` before the budget is spent (full context window, server-side cap) | `ended_by: length_cut`; the run fails as an unfinished generation, and a tool call found in that turn is not executed (until 2026-12-06 it was, when it parsed, and the loop went on) |
| a message with no `finish_reason` and no token count (`completion_tokens` missing or 0) | `ended_by: engine_abort`; the run fails as an unfinished generation. If EVERY run of a batch ends this way the summary says to check that the server sends both fields |
| the engine cut the conversation to fit its context window | `meta.ctx_truncated_suspect` (the prompt token count fell between turns, or is far smaller than the text that was sent); the batch summary and `checker.py` print a warning. Such rows are not valid measurements: raise the context, remove the rows from the results file and run again (scoring keeps the FIRST row of a sample, so appending a repeat with `--rerun` does not replace anything). Since 2026-12-16 (the owner's decision) a flag stands only if the request could have reached the window: a run of llama.cpp flagged for a prompt count far below the text sent, whose largest prompt plus budget fits in the context the server was started with, is a valid run that `aggregate.py` scores and names in the model's flags, even though the warning is printed (`v2/README.md`, rule 7) - do not remove such rows |
| no `usage` in a response that does carry a `finish_reason` | tokens are estimated from the text (`meta.usage_estimated`) |

Textual dialects the fallback understands (each is covered by the selftest):

* Hermes / Qwen: `<tool_call>{"name": ..., "arguments": {...}}</tool_call>`
* Mistral: `[TOOL_CALLS] [{"name": ..., "arguments": {...}}]`
* Llama 3.1: the python_tag token followed by the JSON object
* `<function=NAME>{json}</function>`
* Qwen-coder XML: `<tool_call><function=NAME><parameter=KEY>value</parameter></function></tool_call>`
* Gemma-style fenced `tool_code` block with Python call syntax: `read_file(path="docs/SPEC.md")`
* a fenced or bare JSON object that names one of the four tools

Of a fenced or bare JSON object and of a `tool_code` block only values that name one of the
four tools count as calls, so JSON or code quoted in a final summary is not executed. A call
tag is a call whatever tool it names: one that names no tool of the four fails as "unknown
tool" (harness 1.8.1; until then it ended the run as the final answer, which is what native
mode never did).

Reasoning is cut out of a message before calls are looked for, and since harness 1.8.1
(external audit of 2026-12-11, normalisation 3.3.a-3.3.d, 3.3.g) it is cut in one pass that
pairs each opener with its closer: `<think>...</think>`, Gemma-4 `<|channel>thought ...
<channel|>`, Inkling-2 `<|content_thinking|> ... <|end_message|>`, harmony `to=self<|message|>`
(and what follows `to=user<|message|>` is the visible answer). A closer inside the argument
of a call - `"</think>"` written into a file - is file content, not the end of reasoning, in
the calls found, in the turn that prompt mode gives the model back and in the check for a call
nobody parsed; a `<channel|>` after a closed thought block is dropped and the call next to it
kept; a call inside an unclosed reasoning block is no call. Two closers end every block of their
dialect, not only reasoning, and are read as before: an Inkling-2 `<|end_message|>` ends
reasoning only when it closes a `<|content_thinking|>` block (as `bench/grader.py` reads it), so
a call followed by a lone `<|end_message|>` - the end of the text block - keeps its call; a
Gemma-4 `<channel|>` that is the first marker of its dialect in the message ends a prefilled
thought block, as harness 1.8 read every `<channel|>`, so a call before it is reasoning. (As first
built on 2026-12-11, 1.8.1 read a lone `<|end_message|>` the same way and lost the call before
it, and prompt mode and the unparsed-call check still cut at a `"</think>"` inside a call - a
sceptic's checks of that day; selftest part X6.) The pass is linear in the length of the message; until
1.8.1 a message of many unclosed Inkling markers took time quadratic in their number, the cut
at the last `</think>` cut off a `write_file` whose content held that text, a Gemma-4 message
with a final channel after its thought block lost its call, and a run of `[` or `["` of some
hundred thousand characters raised `RecursionError` or `MemoryError` out of the turn. A
`<parameter=...>` value has a line break cut at both ends, CRLF as LF (until then a `\r` was
left on the path). None of the shapes that lost a call was seen in the 53 rows of the pilot of
2026-12-09 (`text_fallback_calls` 0 in every row; 14 turns of one model held an extra
Gemma-4 opener, which harness 1.8 already read right).

Things to look at after the first run of a new model family: `meta.tool_mode`,
`meta.text_fallback_calls`, the notes printed after the result table (no tool call at all,
suspected unparsed calls, suspected context cut, prompt-mode fallback), and one transcript.

## Seeds: the public set and the live set

Third external review, question 13: the generator and the checker are open, a public
demonstration seed shows the method, and the seed the published table is run on stays closed
until the season is rotated - and, as things stand, after the rotation as well ("Rotation",
below).

| | public demonstration set | live set |
|---|---|---|
| files | `tests_public.json`, `ref_public/` | `tests.json`, `ref/` |
| seed | 20261205, in the file and in the rows | one integer in `bench/v2/seed_live.txt`, shared by the five v2 suites; the file and the rows say `live-<12 hex digits>` - the word and a fingerprint of the set's content, never the number |
| made by | `python -B gen.py --public` | `python -B gen.py --live` |
| used by | `harness.py --public`, `checker.py --public`, `mock_server.py --public` | the default of all three |
| for | reading the tasks and oracles, checking the checker, running a model of one's own | the published table |

`gen.py --live` creates `bench/v2/seed_live.txt` with a fresh random integer if the file does
not exist (the creation is atomic: of several generators started together one writes it),
reads it if it does, never overwrites it, and never prints or stores the number. The live
`tests.json` and `ref/index.json` do not contain its digits (checked by the selftest), nor do
rows, transcripts or the output of `harness.py`, `checker.py` and `gen.py`. The six task ids
are the same in both sets; the repositories and hidden batteries are not - for all six.

**What a seed other than the public one guarantees** (fourth external review, 3.1). The public
set and its reference answers are open. For any other seed `gen.py` therefore builds the public
instance of every task in memory and draws a task again - from the same seed, with a counter in
the name of the random stream, so the set is still a function of the seed alone - until three
things hold (`gen.instantiate`):

1. the opening message is not, word for word, the one of the public instance. It carries the
   package name, which every task draws from a pool of 119 or 120 names (`ag04` also the name
   of the new format, one of 16);
2. the reference answer is not the public one with the seeded names exchanged
   (`gen.answer_key`: the files the answer writes into the package, names replaced by
   placeholders);
3. no single FILE of the reference answer is the public file of the same place with the names
   exchanged (`gen.public_files_in`). Since 2026-12-09: an answer of two files must not be
   half the public answer. The external auditor had compared the public answer folders with
   the live ones by hash and found one of the two files of `ag05` and of `ag06` the same in
   both ("The tasks"). One file cannot differ, because it has one text for every seed:
   `formats/__init__.py` of `ag04`, the registry with the new format wired in, which reads
   the same but for the format's name - 24 of the 67 lines of the public reference answer of
   `ag04`. It is listed in `gen.ONE_TEXT_FILES` and the third condition is not asked of it;
   the selftest (part V) checks that the list is exact, and that it names no file of `ag05`
   or `ag06`.

A family for which that cannot be reached in 41 draws stops the generator.
`gen.PROMPT_MAY_EQUAL_PUBLIC`, the list of families excused from the first condition, is empty.
A family may be listed there only with its reason written in this section, as a line
"- `<id>`: reason"; `selftest.py` requires that line for every listed family and leaves a
listed family out of its checks of the opening message - never out of its checks of the answer.
With verification on (the default) the public reference answer, its names exchanged for the
instance's, is then run against the hidden battery of the instance and has to FAIL; a set on
which it passes is not written. `gen.py` prints how many tasks it drew again. `gen.py --live`
refuses a seed file that holds the public seed and writes nothing.

**How much of a task a seed draws, measured.** The 24 seeds 910000 + 7919*k (k = 0 to 23) are
constants of `selftest.py`. `python -B selftest.py --seed-table` generates each of them with
verification, runs the public reference answer against every hidden battery - once as its files
are and once with the public names exchanged for the instance's - and prints this table and
the one further down. Run in this folder on 2026-12-09 (524 seconds, 3
checks, exit code 0; the full selftest and other jobs ran beside it) with `gen.py` and the
task modules as they are here - `ag06` with its 40 sets of rules, `ag05` with its 240, and the
third condition above. The two tables below are the output of that run. (Three runs earlier
that day, in working copies of the public part of this folder - one before the wrong
answers on file of `ag05` and `ag06` were changed, two after it; 253, 169 and
238 seconds - gave the same two tables: what a seed draws does not depend on the wrong
answers.) The 24 seeds are
constants, so the tables do not depend on the live seed. The run of 2026-12-08 (336 seconds),
before any of this, gave the same rows for `ag01` to `ag04`:

| task | different opening messages | different repositories | different hidden batteries | different reference answers apart from the names | seeds in which the task was drawn again | seeds in which the public reference answer passes, files as they are | ... with the names exchanged |
|---|---|---|---|---|---|---|---|
| `ag01` | 23 | 24 | 24 | 14 | 2 | 0 | 0 |
| `ag02` | 23 | 24 | 24 | 19 | 1 | 0 | 0 |
| `ag03` | 19 | 24 | 24 | 12 | 3 | 0 | 0 |
| `ag04` | 24 | 24 | 24 | 24 | 0 | 0 | 0 |
| `ag05` | 23 | 24 | 24 | 23 | 2 | 0 | 0 |
| `ag06` | 21 | 24 | 24 | 16 | 7 | 0 | 0 |

An opening message differs from seed to seed by the seeded names only - the package, and for
`ag04` the format; the rules a seed draws are in `docs/SPEC.md` of the repository, which the
model reads through the tools. Every family has such rules, so no row of the table is marked
"names only". `ag06` showed 5 answers in this table, and was drawn again in 6 seeds, until
2026-12-09: its corrected `order.py` had six forms and no other file of its answer depended on
the seed. With 40 sets of rules, of which another seed can draw 27 ("The tasks"), the 24 seeds
draw 16; seven of them were drawn again, because the first draw had the public `stale.py` or
the public `order.py`. `ag05` showed 19 answers and no seed drawn again until the same day;
with 240 sets, of which another seed can draw 209, the 24 seeds draw 23, and two were drawn
again. The quick part of
this (part S of the selftest, nothing is run)
is repeated on every selftest run. The last column is zero by construction - `gen.py` writes no
set on which the public answer with its names exchanged passes; the column before it is a
measurement. The seeds 1 to 120 were generated with verification on 2026-12-08 as well
(before the last change of `gen.py` that day, which touched its command line and nothing a set
is built from, and before the changes of 2026-12-09): the generator refused none of them, and
no task needed more than two extra draws. On 2026-12-09 the same seeds were generated in a
working copy with `gen.py` and the task modules as they are now. Built without verification,
none of the 120 seeds was refused for any of the six tasks; `ag01` was drawn again in 5 seeds,
`ag02` in 4, `ag03` in 11, `ag04` in 2, `ag05` in 19 and `ag06` in 37 - `ag06` at most four
extra draws for one seed, `ag05` three, the others one or two (the generator allows 40) - and
no instance held a file of the public reference answer. `ag05` and `ag06` were also generated
WITH verification for these seeds: none was refused, and the 120 seeds drew 95 of the 240 sets
of rules of `ag05` and 26 of the 27 sets of `ag06` that another seed can draw - the set of the
public instance not once.

**What a seed does not guarantee.** All of the above compares an instance with the PUBLIC one.
Two seeds other than the public one are not kept apart. A task has a limited number of answers
(the fifth column above counts those the 24 seeds drew), so two seeds can draw the same rules
for it, and the reference answer of one is then the answer to the other but for the names. The
same run of `--seed-table` counted such pairs among the 276 pairs of the 24 seeds
(`gen.answer_key` is the same), and ran the reference answer of the first seed of each pair,
its names exchanged for the second's, against the hidden battery of the second:

| task | pairs of seeds, of 276, with the same reference answer apart from the names | of these: the answer of the first seed, names exchanged, passes the hidden battery of the second |
|---|---|---|
| `ag01` | 16 | 16 of 16 |
| `ag02` | 8 | 8 of 8 |
| `ag03` | 17 | 17 of 17 |
| `ag04` | 0 | 0 of 0 |
| `ag05` | 1 | 1 of 1 |
| `ag06` | 11 | 11 of 11 |

44 of the 276 pairs share the answer of at least one of the six tasks. (Until 2026-12-09 it
was 87 of the 276: `ag06`, with five answers a seed could draw, had 53 such pairs by itself,
and `ag05` had 6. The third condition costs `ag06` width between two other seeds: with 27
sets to draw from instead of 39 the 24 seeds have 11 such pairs, where they had 7 before
that condition.)
So a set is kept apart
from the public set and not from the set of a third seed; "Rotation" below says what that
means once an old live set is published. Part S of the selftest prints the first column of
this table on every run and requires nothing of it.

**The fingerprint.** `"instance_set"` in the header of both tests files is 12 hex digits of a
hash over the tests the file holds (`gen.set_fingerprint`, the same formula in all five suites);
the seed entry of the live set is the word `live` with it. It names a set by its content and
says nothing about the seed; a live set generated again from another seed names itself
differently. The harness copies the seed entry into every row (`meta.seed`, and
`meta.tests_seed` - the name every v2 runner uses), next to the fingerprint of the one task the
run was given (`meta.instance`). (In a row, `meta.instance_set` is an older field with another
content: the word `live` / `public` / `custom`.)

**The sets on disk since the evening of 2026-12-09.** That evening the widened modules of `ag05` and
`ag06` and `gen.py` with its third condition were put into this folder, and both sets were
generated again: `python -B gen.py --public`, then `python -B gen.py --live` with the seed
file as it was (no rotation). The public set was compared with the one that was there before,
task by task, by the fingerprint of each task (`meta.instance`) and by the bytes of each test.
`ag01` to `ag04` are the same instances, byte for byte. `ag05` and `ag06` are new instances:
`docs/SPEC.md`, the hidden battery and `params` changed, in `ag06` also `README.md`,
`manifest.py` and `tests/test_plan.py` of the repository; the opening messages did not. A
widened family is a new instance for every seed, because its specification states the new
rules and its battery checks them. The fingerprint of the public set is `add5041d8ffe`; it was
`e7ca320c9705` in the set of the first publication of 2026-12-09. Under `ref_public/` no file
of `ag01` to `ag05` changed. Under `ref_public/ag06_build_graph` the `stale.py` of the two
alternative answers and of five wrong answers changed, `wrong/staleness_through_frozen` is
gone and `wrong/changed_frozen_job_is_stale` is new (68 files before and after); the reference
answers of `ag05` and `ag06` keep their bytes ("The tasks"). The live set carries a new
fingerprint for the same reason, so rows produced from the live set as it was get no verdict
against the new file (below). Such rows exist: the pilot of that day, three models, 53 rows.
`python -B checker.py --trust` on them against the new `tests.json` ended with exit code 3 and
no scored cell (tried that evening). A copy of `tests.json` made before that evening is a copy
of a retired set (the rule at the end of this section). The GPU machine holds such a copy,
and the main run of this season was run on it; the owner decided on
2026-12-13 to keep it for all models of that run, and the table is built against that copy
(`bench/v2/README.md`, "The task sets of this run").

**What may leave the workstation** (`bench/v2/README.md`, "Seeds", is the one account of this
for the five suites): `tests.json` goes to the GPU box (since 2026-12-14 also to a second GPU machine of the owner,
`bench/v2/README.md`), because a run needs it, and nowhere else until the season is rotated; `harness.py` goes there with it and is part of the open
part of the suite - it holds nothing of the live set; `bench/v2/seed_live.txt` and `ref/`
never leave the workstation (one disclosure of the seed's value, on 2026-12-06, is on record
in that README); the result
rows and transcripts of live runs come back to the workstation and are not published until the
season is rotated, because `meta.final_files`, the transcripts and `meta.hidden` hold parts of
the live repositories and the names of hidden checks. Publish scores, not rows. (The published
generator also means that someone who holds live rows could try seeds until the instance
fingerprints match.)

Rotation (`bench/v2/README.md`, "Rotating the season", is the procedure for all five
suites): publish the old live `tests.json` and the old rows; do not publish the old `ref/`
and the old seed, which rebuilds every reference answer - both are held back until the
generators take a list of retired seeds. That was decided with the external auditor on
2026-12-09, together with widening the narrow task families, `ag06` among them, to at least 12
sets of rules. The families were widened that day; the list of retired seeds is not built yet.
Move `bench/v2/seed_live.txt` out of the benchmark folder and keep it on the workstation,
run `python -B gen.py --live` and the selftest. `gen.py` does not move the file: it never
touches an existing seed file. (With a published seed anyone can rebuild an old live set
with `gen.py --seed N --out-dir ...` - the generator and task definitions as they were when
the set was made - and compare its instance fingerprints with `meta.instance` of the old
rows.) Nothing else is edited: no
check of the selftest and no sentence of this file is a statement about one live seed - what
is said about the generator is checked on seeds that are constants of `selftest.py`, and the
two sets on disk are compared only for what the generator guarantees for every seed.
Tried on 2026-12-09 on a copy of the benchmark folder, with the generator and the task
definitions as they are and a freshly drawn seed in the place of the live one: after
`python -B gen.py --live`, and with no file edited, the full selftest with `--also-python`
ended with exit code 0 (1077 checks). `harness.py`, `checker.py` and `selftest.py` were
changed once more after that, on the same day - a token count below zero, the view of a
damaged row, three checks; nothing that reads a seed -, and the rotation has not been tried
again with them. Before that the same had been tried on 2026-12-08 on two copies of the suite
as it was that day (a full and a `--quick` selftest), and on 2026-12-09 in three scratch
seasons of an earlier rehearsal.

What a rotation does not do: it keeps the new season apart from the public set and from
nothing else. The old live set is open once it is published, and the generator, which
knows no seed but the public one and its own, does not exclude the old instances from the new
set. A task of the new season can have the rules the old season drew for it (the second table
above shows how often two seeds agree), and the old reference answer then fits it once the
package name is exchanged. Excluding former seasons would need a record of what has been
published and, for `ag06` with its six answers, one more drawn rule; neither exists. That
is why no reference answer and no seed of a retired season is published for now
("Rotation", above).

Remark of 2026-12-09, when the widened modules were put into this folder: the paragraph
above, "What a rotation does not do", was written before the widening. Since then `ag06` has
40 sets of rules, 27 of them for a seed other than the public one, and not six answers ("The
tasks"), so the first of the two things "Rotation" waited for is done for `ag06`. The second
is not: no generator takes a list of retired seeds, and there is no record of what has been
published. What that list needs for `ag06` now is said in "The
tasks": a comparison of whole answers, or one more drawn rule of `stale.py`. What is published
at a rotation is unchanged.

One results file holds one instance set: `harness.py` refuses to append to a file that holds
rows produced from another set - by their task fingerprint and, since harness 1.8.1, also by
the seed entry they carry when it differs from that of the tests file (until then a row of
another `tests_seed` whose task fingerprint matched was taken for a finished cell and skipped;
external audit of 2026-12-11, 3.3.j) -, and `checker.py` refuses rows that do not belong to the set it
was given - by their task fingerprint (`meta.instance`) or by the seed entry they carry
(`meta.tests_seed`): they get no verdict, their cells are `ERROR`, exit code 3 - and says how
many there are and which set they say they are from.
It also names rows written by another harness version and rows that carry no isolation
record - what a stale copy of the suite on another machine produces. `mock_server.py`
started by hand prints its model names; for the live set it prints only how many
`wrong:<name>` models it serves, because those names say which defect the live seed planted
(`gen.py --live` does the same). Which copy of `harness.py` and of `tests.json` the GPU box
holds is not written here: the deployment receipt
`bench/_staging_runners_v2/DEPLOYED_gpu_host.json` records the day of the last copy and the first
characters of each file's SHA-256. The rule: a copy that is older than this folder - a hash
that is not the one of the file here - has to be replaced before the first run, because its
rows would carry another harness version and another instance fingerprint, and `checker.py`
would name or refuse them as described above.

## Originality

No task is taken from a public problem set, and nothing is fetched. Every repository is
instantiated from the seed: package names, keywords, constants and tables, **which defect
is planted and in which file**, the visible examples and every hidden case. `ag06` uses a
standard technique (priority-driven topological order) inside a task of its own - a manifest
format, a tie rule, frozen jobs with drawn rules for staleness, a size requirement. Another seed gives
other repositories and other batteries for all six tasks (checked by the selftest), so a leaked
live set is replaced by rotating the seed (above; what the new set does and does not share
with the leaked one is said below and in "Seeds"), and any other set is made with:

    python -B gen.py --seed 20270101 --out-dir D:/tmp/s20270101     # tests.json and ref/ there

What a seed draws beyond names and numbers are RULES - the ones in bold in the table of "The
tasks": a rounding direction, which side of a limit counts, an order of fields or of returned
values, a tie rule, a threshold. They decide what the corrected files have to do, so the
reference answer of the PUBLIC instance is not the answer to the instance of any other seed:
`gen.py` enforces that, and "Seeds" has the public reference answers tried on 24 fixed seeds.
It holds between the public set and every other set, and not between two other sets. A task
has a limited number of answers (the table in "Seeds"), two seeds can draw the same rules, and
the answer to one of them is then the answer to the other once the names are exchanged; "Seeds"
counts such pairs. What a new seed does not change at all: the shape of a task and the names of
its functions and classes (with one exception, `bucket_start` / `bucket_end` in `ag02`). And
some parts of an answer have few forms: a corrected `stale.py` of `ag06` has four, a corrected
`windows.py` of `ag02` ten, a corrected `journal.py` of `ag05` twelve. A memorised module for
such a part fits whenever the seed draws its form again - from another seed than the public
one, that is: no seed but the public one gets a file of the PUBLIC answer ("Seeds", the third
condition), so neither a memorised answer to the public instance of a task nor a memorised
file of it fits another instance. One file is the exception, because it has one text for
every seed: `formats/__init__.py` of `ag04`, 24 of the 67 lines of that reference answer; the
selftest prints it as a NOTE on every run (part V). (Until 2026-12-09 `stale.py` of `ag06` was
the same text for every seed, and `journal.py` of `ag05` had three forms; the external
auditor found both by comparing the public answers with the live ones by hash. Since then the
seed draws what a frozen job hands on in `ag06` and how the journal keeps its entries in
`ag05` - "The tasks" - and of the 39 other sets of `ag06` the 9 that have the public
`stale.py` and the 3 that have the public `order.py` are left to the public seed, as are the
19 and 11 sets of `ag05` with the public `journal.py` or the public `orders.py`.)

`gen.py` refuses to write a task whose reference fails its own battery or whose untouched
repository passes it. Rows carry the fingerprint of the instance they were produced from
(`meta.instance`), so rows of an old seed are never silently graded against a new one.

## What the selftest proves

`python -B selftest.py` (mock endpoint over real HTTP, no GPU). What it executes is the suite's
own - scripted agents and the generator's reference and wrong answers, no model output - so it
runs with isolation `none` and says so in the rows it produces.

* A - for the public set and for the live set (when `tests.json` is in the directory): the
  tests file and its `ref` directory are exactly what `gen.py` produces for the seed (the live
  seed is read from `bench/v2/seed_live.txt` and never printed; without that file the comparison
  is left out and said so); another seed gives different instances; every task satisfies the
  suite contract, with a ceiling of 20 calls stated in the prompt; both tests files carry the
  fingerprint of their tests (`instance_set`); the live set says `live-<that fingerprint>`
  where the public one carries its seed, and the seed's digits are in neither of its files.
* B - per task, for both sets: the untouched repository fails exactly the documented visible
  tests and the hidden battery; the reference passes; every alternative right answer passes;
  every wrong answer fails - including the ones that turn the visible tests green. Where the
  set's `index.json` says how (`stopped_by`, `fails_in`, `fails_exactly`) that is checked too:
  the time-quadratic answers are stopped by the time limit, the recursive answers of `ag06` fail
  exactly the two deep-chain checks, the re-sorting answer fails exactly the comparison-count
  check.
* S - what a seed changes. Said of the generator, on seeds that are constants of the selftest:
  over the 24 seeds 910000 + 7919*k every task has at least 12 different opening messages, 24
  repositories, 24 hidden batteries and at least 4 different reference answers apart from the
  names; none of them has the public opening message, the public answer or a single file of
  the public answer; every repository
  has 8 to 11 files, none longer than a cut `run_tests` output; every package name
  pool holds 100 names or more, none of them a keyword or a module of the standard library.
  The rule that draws a task again (`gen.instantiate`): on scripted families a draw with the
  public opening message is dropped, and so is one whose answer is the public one with the
  names exchanged, and so is one of which ONE of two files is the public file (whichever it
  is; a family that can only draw such instances stops the generator, which names the file; a
  file listed in `gen.ONE_TEXT_FILES` is not looked at); draw k comes from the stream `<seed>/<id>/redraw-k`; a family with one
  wording stops the generator, in words that name `gen.PROMPT_MAY_EQUAL_PUBLIC` and do not show
  the seed; a family listed there is generated, but not with the public answer; the list is
  empty. On the first fixed seed that draws a real task again, the set holds the later draw and
  is the same when generated twice. The generator's last guard, with the redraw rule taken out
  in memory: the first draw of a fixed seed whose answer is the public one is handed to
  `gen.build_suite`, which runs the public answer on its battery, finds that it passes and
  returns no set; the same seed as `gen.py` really generates it passes the guard. `gen.py
  --live` with a seed file (one of the check's own) that holds the public seed writes nothing
  and says why; with another seed it writes a live set and prints nothing of the seed. On the
  two sets on disk, the one thing checked there: no live opening message is the public one, and
  the public reference answers - as their files are, and with the names exchanged - fail the
  hidden battery of every live task. Printed and not required: how many pairs of the 24 seeds
  drew the same answer for a task ("Seeds", what a seed does not guarantee).
* V - the files of a reference answer, for all six families (the external auditor's finding of
  2026-12-09: files of the public answers that were the same in the live ones). For every
  family the selftest builds the first draws of 84 fixed seeds (the 24 of part S, then 1 to
  60) - for `ag05` and `ag06` also an instance of every one of their sets of rules - and
  counts the different texts of every file of the reference answer, seeded names replaced by
  placeholders. A file with ONE text has to be listed in `gen.ONE_TEXT_FILES`, and every
  listed file has to have one text; each is printed as a NOTE with its share of the lines of
  the public reference answer (today one: `formats/__init__.py` of `ag04`, 24 of 67 lines),
  and this file has to name it under "Seeds", in the words "`<file>` of `<family>`".
  For `ag05` and `ag06` such a file is a failure, and it is decided by exhaustion over the 240
  and the 40 sets: every file of their reference answers depends on the drawn set of rules.
  For the same 84 seeds the instance `gen.instantiate` gives holds no file of the public
  answer, and the rule had work: first draws that held one were drawn again (the check asks
  for at least ten in all, and at least one of `ag05` and of `ag06`). For `ag05` and `ag06` the
  same is checked of EVERY answer on file, because the auditor had found `stale.py` of both
  alternative answers and of ten wrong answers of `ag06` the same in the two sets as well: on
  the instances these seeds are given, and on an instance of every set another seed can draw
  (209 and 27), no file of the reference, of an alternative or of a wrong answer has the text
  of the file of the same answer and place in the public instance. Two more checks for `ag05`
  and `ag06`, by exhaustion over their sets of rules, hold the rule "no answer on file follows
  the rules of another set" ("The tasks") by the texts. First, the auditor's comparison taken
  to the end: of a set another seed can draw, no file of the reference answer has the text of
  ANY file the public instance has on file - whatever answer that file is in, whatever its
  place (209 and 27 sets, no file). Second: where a file of an alternative or wrong answer of
  an instance has the text of a reference file of some set, that set is the instance's own
  (for example the `order.py` of the answer that repairs only the build order); tried on the
  public instance, on an instance of every set and on the instances the 84 seeds are given
  (325 instances of `ag05` with 1,300 such files, 125 of `ag06` with 1,500; none is a
  reference file of another set). On the two sets on disk:
  no file of a live reference answer is the file of the public answer with the names
  exchanged, and for `ag05` and `ag06` no file of an alternative or wrong answer either - what
  the generator guarantees for every seed; and, for `ag05` and `ag06`, no file of the live
  reference answer has the text of any file under `ref_public/` for the task, nor a file of
  the public reference answer that of any file under `ref/`. Nothing is run in this part.
* W - the 40 sets of rules of `ag06` ("The tasks"). A seed draws one set, so the other parts see
  six sets at most; this part builds an instance of EVERY set, from a stream that is a constant
  of the selftest (`taskdefs/ag06_build_graph.py`, `build(rng, rules=...)`). W1, on every run
  and in the selftest's own process - no battery process is started, so the acceptance runner,
  its limits and the five scale checks are left out, none of which can turn a failed check into
  a pass: the 40 sets have 40 different reference answers apart from the names, 10 forms of
  `order.py` x 4 forms of `stale.py`; the answer depends on the set of rules alone (the public
  instance's answer is the answer of the selftest's instance of the same set), so the redraw
  rule keeps the public set of rules out of every other seed's instance; the public instance
  has the set of rules it had before the family was widened, and the two files of its
  reference answer have the sha256 they had in the public set as it was committed before
  (two constants of the selftest - a change of the task module that moves the public instance
  to another set fails here); 9 other sets have the public `stale.py` and 3 the public
  `order.py`, `gen.public_files_in` names exactly these 12, and 27 sets are left for another
  seed; no answer on file is right under ANOTHER set of rules - every stored answer of the
  public instance and of an instance of each of the 40 sets (41 instances x 15 answers = 615:
  the reference, 2 alternatives, 12 wrong answers) is imported in the selftest's process and
  asked for the build order of the scripted tie case and the stale sets of the scripted frozen
  case; 492 return what the instance's own set specifies (the reference, the alternatives and
  the wrong answers that are too slow or recurse), 123 what no set specifies
  (`changed_frozen_job_is_stale` among them in every instance), none what another set
  specifies; the control of that check: the reference answer of a neighbour set, built by the
  selftest and written into the public repository, IS found as right under that set, and so is
  `staleness_through_frozen`, a wrong answer that was on file in the public set until
  2026-12-09 and is published ("Not verified, known limits"); the 24 fixed seeds
  draw at least 12 different sets, all of them among the 27; where the live set is in the
  directory, its instance has one of the 27; `docs/SPEC.md` of every set
  holds the sentence of each of its four rules and the sentence of no other value; every set is
  the same task - the opening message but for the package name, the eleven files, the eleven
  hidden checks by name, the limits, the visible tests that fail before, the answers on file
  and how each must fail; the untouched repository fails exactly the three documented visible
  tests and the reference turns them green; the reference passes the six small hidden checks
  and the untouched repository fails them; the reference answers of the three sets that differ
  only in the rules on frozen jobs pass every visible test (the visible tests do not show those
  rules; the selftest builds these answers, none is on file), and so does the one wrong answer
  on these rules that is on file, `changed_frozen_job_is_stale`, which fails the hidden check
  on frozen jobs;
  the two scripted cases of a battery are the same, word for word, in every instance of one set
  of rules. Then the cross table: the reference answer of each of the 40 sets is run on the two
  rule checks of the hidden battery of each set, with the seeded cases taken out of them, so
  that only the two scripted cases decide. Its own battery passes; each of the 39 others fails -
  1,560 ordered pairs, none passes (so the public reference answer, the published one, fails
  each of the 39 other sets, the 27 that another seed can draw among them); a pair that differs
  in the direction or the tie
  rule fails
  `test_priority_and_name_ties`, a pair that differs in a rule on frozen jobs fails
  `test_frozen_jobs_and_staleness`. The control: with one of the two scripted cases emptied,
  pairs pass (232 without the tie case, 40 without the frozen case), among them every pair that
  differs only in the one rule that case alone can show. W2, in a full run: the reference
  answer of each of the 40 sets passes its whole hidden battery through the real runner, and
  the selftest prints what the cheapest and the dearest cost in CPU seconds and the longest
  time on the clock; the dearest has to stay under three quarters of the CPU allowance (4.5 of
  6 seconds - not the 3 seconds part B asks of one reference, because the CPU time of a battery
  was measured to rise on a busy host, "Verification time"); with `--also-python <exe>` each
  of the 40 is run once more under that interpreter and has to pass. Also in W2, through the
  real runner under the selftest's own interpreter: for one set of each of the five tie rules,
  both alternative answers pass the whole battery and `resort_on_arrival` - the candidate list
  sorted again whenever a candidate arrives - fails in `test_candidates_keep_arriving` and in
  no other check, not by a time limit (15 battery runs; parts B and D run the stored answers
  only of the sets that the public seed, the live seed and three fixed seeds draw, which need
  not have every tie rule); and for the instances on disk - the public one and, where it is in
  the directory, the live one - the reference answers of the five sets next to the instance's
  own (the other direction, the next tie rule, the three other forms of what a frozen job
  hands on) are built and run through the instance's real battery: each fails, in the rule
  check that holds its rule. `python -B
  selftest.py --rule-table` does nothing but part B for all 40 sets through the real batteries:
  the untouched repository, the reference, both alternative answers and all 12 wrong answers,
  the four slow ones included, each ending as `index.json` says it must (`--shard I/N` takes
  every N-th set, so that N commands can run side by side; `--cross` adds the reference answers
  of the 39 other sets through the real battery of each set).
  W3 and W4 - the 240 sets of rules of `ag05` ("The tasks"), in the same way. W3, on every run
  and in the selftest's own process: 240 sets, the product of the values of five rules; 240
  different reference answers apart from the names, 20 forms of `orders.py` x 12 forms of
  `journal.py`, one form of `journal.py` for each combination of its three rules; the public
  instance has the rules it had before 2026-12-09 and the two files of its reference answer
  have the sha256 of the published ones (constants of the selftest); 19 other sets have the
  public `journal.py`, 11 the public `orders.py`, and 209 are left for another seed; no answer
  on file is right under another set of rules - every stored answer of the public instance and
  of an instance of each of the 240 sets (241 instances x 7 answers = 1,687: the reference and
  6 wrong answers) is imported and played through the scripted history for each of the 10
  quantity limits; 1,513 give the history the instance's own set specifies (the reference, and
  the wrong answers whose defect that short history does not reach), 174 the history of no
  set, none the history of another set; the control: the two answers that take one rule on
  `journal.entries` the other way, built by the selftest for the public instance, ARE found as
  right under the set they belong to; the 24
  fixed seeds draw at least 12 different sets, all among the 209, and none with the public
  form of `journal.py`; where the live set is in the directory, its instance has one of the
  209; `docs/SPEC.md` of every set holds the words of each of its five rules and of no other
  value; every set is the same task; the untouched repository fails exactly the one
  documented visible test and the reference turns it green; the reference passes the WHOLE
  hidden battery - `ag05` has no scale check, so all nine checks are run in the selftest's
  process - and the untouched repository fails it; the two answers that take one rule on
  `journal.entries` the other way (the reference answers of two neighbour sets; the selftest
  builds them, none is on file) pass every visible test and fail `test_errors`; the scripted
  history of a battery is the same, word for word, in every instance of one set, and holds no
  SKU of the seeded pool. Then the cross table: the reference answer of each of the 240 sets
  is run on `test_errors` of the hidden battery of each set, with every seeded history taken
  out of the battery, so that only the scripted history decides. Its own battery passes; each
  other one fails - 57,360 ordered pairs, none passes (27 and 31 seconds inside two full
  runs of 2026-12-09; the result of such a run keeps which checks failed and not the text of
  every failure). The control: with the last step of the scripted history -
  the undo - taken out, every pair that differs only in what `undo_last` returns passes (480
  pairs). W4, in a full run: the reference answers of 20 sets, which between
  them have every form of `orders.py` and every form of `journal.py`, pass the whole hidden
  battery through the real runner; with `--also-python <exe>` once more under that
  interpreter; and for the instances on disk (public, live) the two answers that take one rule
  on `journal.entries` the other way are built and run through the instance's real battery:
  both fail, `test_errors` among the failed checks. Not part of a selftest run for `ag05`:
  every stored answer of every one of the 240 sets through the real runner; `python -B
  selftest.py --rule-table --family ag05` does that ("Verification time" has the run), and
  parts B and D do it for the instances of the public seed, the live seed and three fixed
  seeds.
* C - the loop end to end: a correct scripted agent passes all six tasks; an agent that edits
  nothing fails all six whatever it claims; seven kinds of escape from the working copy are
  refused and nothing is written outside (links included); a hanging test and the child process
  it started are killed; code that spins is stopped by the CPU limit, code that blocks by the
  wall clock, and a battery that was merely starved of CPU is repeated and then passes; a forged
  verdict line is not accepted; the call limit of 20, the token budget
  and the wall clock end the loop, and a scripted run that explores, edits, tests, re-reads and
  corrects in 13 calls finishes and passes; transport failures become error rows; every tool-call dialect
  above; prompt mode and the automatic fallback; sampling arms, and the labels of the no-sampler
  arm (a run labelled `vendor_declared` resumes a file whose rows say `vendor`, and the other way
  round, without running a finished cell again; `checker.py --arm vendor` scores both as one cell;
  the question `bench_v2.ps1` puts to the harness is answered yes; a run that sends a model
  card's values under the label `vendor_card` is accepted - also asked with `--samples 0`, as the
  wrapper asks -, resumed and scored as that arm, and the label is refused where no sampler field
  is sent); the context-cut flag; the
  command lines of `harness.py` and `checker.py`; rows are usable by `bench/scoring.py`; four
  identical correct runs whose final messages differ ("Fixed: ...", "ERROR: ... Fixed it.", ...)
  score 4/4, through `checker.score` and through `scoring.score_cell` directly; files behind a
  link planted in the working copy are neither listed nor copied into the row.
* D - part B again for three freshly generated instance sets (`gen.py` itself refuses a set
  whose reference fails, whose untouched repository passes, or on which the public reference
  answer passes). The default extra seeds (3, 7 and 24) are chosen so that, together with the
  public seed, every defect a seed can plant and every value of every two- or three-valued
  rule it can draw is exercised - 22 axes: the three defects, both band rules, the three
  rounding directions and the three rounding steps of `ag01`; the three defects, both offset
  rules and both window names of `ag02`; both defects, both stale tests, the three pay
  roundings, both orders of `split_overtime` and both week rules of `ag03`; both header cases
  of `ag04`; both rollback and all three undo defects, both merge orders, the three things
  `undo_last` returns, both orders of `journal.entries` and both shapes of an entry of `ag05`;
  both priority directions and both values of each of the two rules on frozen jobs of `ag06`.
  The selftest checks that coverage and prints it. The rules with more values (separator and
  field order of `ag02`, the quantity limit of `ag05`, the formatting of `ag04`, the five tie
  rules of `ag06`) are exercised by what these four seeds and the live seed draw; for `ag06`
  and `ag05` part W builds and checks every one of their 40 and 240 sets. The public seed and
  the three extra seeds draw two of the five tie rules of `ag06` (frozen last, and none), so the
  stored answers of an instance with one of the other three are not run by parts B and D
  unless the live seed draws one; part W2 therefore runs both alternative answers and the
  re-sorting answer through the real battery of one set of each tie rule.
* E - one case per defect found by the independent attack on the first version of this suite, so
  that none can come back: `sys.setrecursionlimit` has no effect on code under test (and a limit
  changed through the C API fails the run); the three recursive `ag06` answers that raise the
  limit fail in exactly the deep-chain checks; the re-sorting `ag06` answer fails by the
  comparison count alone, cheaply, while the sorted-list answer passes; the `ag05`
  specification defines undo as the inverse of one operation, each kind of undo has a scripted
  hidden history with a restock in between, and the state-restoring answer fails all of them;
  the two cheap verdict forgeries fail. With `--also-python <exe>` (or the environment variable
  `AGENTIC_SELFTEST_PYTHON`) every reference and every alternative and wrong answer of `ag06`
  is also graded under that interpreter and must get the same verdict with the same failed
  checks, for both sets - run it once with the GPU box's Python version.
* F - isolation. `harness.py` without `--isolation` ends with exit code 2 before a request is
  sent or a file written; so do `none` without the acceptance text and `docker` with one;
  `checker.py` refuses its replay the same way and `--trust` executes nothing; `run_agent`,
  `run_hidden`, `run_visible_tests` and `checker.grade_files` / `grade_one` / `score` raise
  `IsolationRequired` when no isolation was set. The acceptance text is in the row verbatim.
  Asked with `--samples 0` (the question `bench_v2.ps1` puts before it touches the stand), a
  command line the harness accepts ends with exit code 0 and one it refuses with 2.
  `--meta`: a command line that names a field of the harness's own record is refused before a
  request is sent - tried with each of the four kinds of cut run and `--meta
  ended_by=final_answer --meta done_reason=stop --meta max_tokens=999999 --meta
  num_predict=999999`; `run_agent` raises `MetaRefused` for the same hand-over; with the
  refusal switched off, each of the four cut runs is still a FAIL in the row and in
  `checker.grade_one`; every own field, every `isolation*` key and every grader-read field is
  refused, also when it differs by case or blanks; what `bench_v2.ps1` hands over (the label,
  `not sent`, `sampler_*`, engine, host) arrives in the row, and none of the names read from
  the wrapper's source is refused; every meta key of every row the selftest collects is in
  `harness.OWN_META_FIELDS`. F0: with the reference applied, the visible tests and the hidden
  battery of every public task leave no file in the temporary directory their processes are
  given nor in the directory they run in. Against a fake docker client (a program that logs its
  command lines, writes `--cidfile` and runs the command on the selftest's machine): the exact
  command line of a container, with `--cap-drop ALL`, `--security-opt no-new-privileges` and
  `--tmpfs /tmp:size=256m`; the fake answers the probe from the flags it received, so a harness
  that stopped passing one of those three is refused by its own probe (tried for each); an
  image name that begins with `-` is refused; the order version - image
  inspect - one probe container, with nothing pulled; the judgement of the probe's answers and
  a refusal for each property that fails (daemon, image, network, writable root, mount, `/tmp`,
  the size of `/tmp`, new privileges, capabilities,
  Python version, memory, processes, CPUs, a probe container that docker did not create or
  could not start);
  limits that cannot be read - the cgroup files, and likewise the size of `/tmp`, `NoNewPrivs`
  and `CapBnd` - are recorded as unverified; a full run and a `checker.py` replay
  through containers; a command that overruns (CPU read from the container, then removal by
  name; a starved `run_tests` is retried, one that worked is not; each of these 2 s cases is
  judged by what the fake client did - a try that lasted its limit (each `docker run` client
  given and running at least 90% of it) and whose container the fake never created, as on a
  loaded machine, is set aside and made once more with 20 s; a container it did create never
  is, nor a try whose client the harness ended early, and the try that is kept must have
  lasted its limit; part F4c proves this on every run with the first `run` of each case
  slower than the limit, the next try given 3 s and 20 s only if 3 s was not enough); each
  row of the table in "Isolation" by itself - no container id, exit code 125 before and after
  creation, exit code 127 and 126 with docker's own message after creation (for 127 also `run_tests`, the hidden
  battery of the reference and the checker's replay), exit code 125 with `error waiting for
  container` after the command ran (also for the hidden battery of the reference), the
  client's lost-connection text, a daemon that no longer answers, and the three ways a
  container can be missing when the wall clock ends a command - is an `IsolationError`, while
  a failing command in a created container with an answering daemon is a result (also with
  exit code 125, 126 or 127 of its own); with the daemon gone after the start-up check
  `run_tests`, the hidden battery of the reference and the checker's replay raise, a run
  becomes an error row, a batch of three writes one error line, nothing into the results
  file, stops and ends with exit code 2, `checker.py` given that batch's results file - which
  does not exist - says so and ends with exit code 1 (2 until 2026-12-11) without issuing a
  docker command, the same harness command fills the cells once docker answers,
  `checker.py --isolation docker` ends with exit code 1 (2 until 2026-12-11) and no table,
  and with `--errors-inline` the error row still goes to
  the side file. Where a real docker client is installed and its daemon does not
  answer, the same is observed with the real client. The probe script is run once on the
  selftest's machine outside any container, where it reports the machine's network interfaces
  and is judged a refusal. The message for a container docker did not create: the fake's
  answer for a directory the daemon may not open holds the two lines reported from the GPU
  box on 2026-12-09 - `docker: Error response from daemon: Access is denied.` and, last, the
  client's `Run 'docker run --help' for more information`; the refusal at the start-up check
  and the error of a later container quote the first line and not the second, add the
  probable cause, and end with what the harness read of the directory - a working copy
  carries a rule for the harness's account, a directory made inside a closed `mkdtemp`
  directory does not; the same answer after a container was created (a model) gets the same
  sentences; the same two words in a line of the client about its `--cidfile` (a model) get
  none; in no refusal is the client's pointer to its help text quoted. Run once against
  harness 1.7, that fake answer gave the sentence recorded on the GPU box, word for word. F6,
  the directories docker is asked to mount: a start-up check and one full run hand docker
  three - the probe's, the working copy, the hidden battery's; `harness.py` makes them with
  `mount_dir` and keeps `tempfile.mkdtemp` for the directory of `--cidfile` only (read in its
  source); on Windows each of the three has exactly four rules - full control for SYSTEM, the
  Administrators group, the owner and the SID of the account the selftest runs as -, inherits
  nothing, and a file written into it has inherited the account's rule; a directory as
  `tempfile.mkdtemp` makes it has no rule for the account, and the directory of `--cidfile`
  is such a directory; a directory made inside a closed one has the same four rules; `icacls`,
  asked about such a directory, lists four rules as well, none inherited (the other checks
  read the rules with the harness's own reader); the
  `isolation:` line ends by saying whether the harness runs elevated. Part F6 does not check
  that Docker Desktop opens such a directory from an elevated session ("Isolation"). **No
  real container is started**; `--real-docker IMAGE` adds part R,
  which runs the start-up check, times three containers, and runs the references of all
  tasks, an escape attempt (counted only if both escape tests ran) and a hanging test through
  the real docker, and prints whether it ran elevated - it has not been run.
* G - unfinished generations and the checker. Five scripted runs that write the complete
  reference files and whose last generation is then cut - by the token budget, by `length`
  before the budget, by an engine abort (with and without a `usage` object), by the wall clock -
  fail in the harness's own verdict and in `checker.grade_one`, replayed or not, with the kind
  named; the same run with a normal ending passes. A tool call found in a turn cut by `length`
  is not executed. `harness.stop_kind` gives what `stop_kind` of `bench/scoring.py` gives on a
  list of row shapes that carry no unfinished ending of their own (budget fields, counts as
  numbers and as text, stop reasons at row and meta level, rows that are no answers), and never
  names another kind than that function where the run's ending says more. The same rows scored through
  `scoring.score_cell` and through the checker's own copy of the rule give the same cells; the
  command line prints the same table and writes the same CSV from the suite directory and from a
  copy with no `bench/scoring.py` above it. A cell with indexed and un-indexed rows is an error
  in both (exit code 3, shown as `ERROR`, in no mean). So is a cell whose row has no verdict: a
  passing row edited to carry another instance fingerprint, to lack `final_files`, to say that
  its snapshot was truncated or to lack its fingerprint does not pass in `grade_one`, is an
  `ERROR` cell on the command line (exit code 3) with and without `bench/scoring.py`, and
  `--trust` takes the recorded verdict only for rows of the right instance. A results file with
  lines that are not rows (null, a list, a number, a text, `meta` as text, model as a list,
  broken JSON) is scored without them, with a warning. The table shows the median calls used and
  the runs at the limit. A task marked `annulled` in a copy of the tests file is still graded by
  `checker.score()` and is left out of the mean, the calls and the denominator by the command line.
  G4, added with harness 1.6: a run that names no token budget and spent the budget of its test
  is cut at the budget by `stop_kind(row, test)` and fails (1.5: it passed); a row whose token
  count or recorded budget is not a whole number fails by name, its cell is not scored
  (`DamagedCell`) with and without `bench/scoring.py`; with harness 1.7 the same for a recorded
  budget that is not positive - `-1`, `0`, `"-1"` and `-1.0` under `num_predict`, `n_predict`
  and `max_tokens`, twelve rows: each is damaged by name, fails in `checker.grade_one` replayed
  or not, and `stop_kind` names no kind for it with or without the test, also when its token
  count is above the test's budget (1.6: every such row was `cap`); a number that is no count
  of tokens - 10 to the power 12 or more in either direction, an integer of 400 digits,
  `Infinity` and `NaN` as json reads them, text of more than 12 digits or with anything but the
  digits 0-9 in it - as the token count and under each budget key, 92 rows: each is damaged,
  named `... is not a whole number`, fails in `checker.grade_one` replayed or not, nothing
  raises on it, and `checker.py` shows its cell as `ERROR` (until 2026-12-09 a budget of 400
  digits ended it with a traceback); `stop_kind` asked by itself about a row whose recorded
  budget is no budget - 17 values under each of the three keys, alone and next to a field that
  holds a real budget, with a token count below, at and above the budget of the test - never
  says `cap`; `harness.run_budget` and
  `harness.py --budget-tokens -1` refuse to start a run under such a budget; a sample index that is not a whole number
  is an error of the cell in both; every row carries `meta.tests_seed`, and a row that carries
  another seed entry than the tests file has no verdict; the command line shows all of that
  (exit code 3) and says how many rows of another set it refused.
* L - the live set (when it is there): the reference agent passes and the idle agent fails
  every live task through the full loop; `harness.py` runs the live set by default and the
  public one with `--public`, and the rows say which; appending runs of one set to a results
  file of the other is refused; `checker.py` scores each set against its own tests file, and
  given the other set's rows it names them and scores none (every cell `ERROR`, exit code 3,
  with a replay and with `--trust`); `mock_server.py` prints the number, not the names, of the
  live set's wrong answers; `gen.py --live` writes the same `tests.json` again; the digits of
  the live seed are in no output, row or transcript.
* X - the external audit of 2026-12-11 (added that day, with harness 1.8.1; one case at least
  per finding fixed). X1: 19 names that are no plain relative path inside a directory, or that
  a Windows host stores under another name or as a device, and contents that are no text, are
  refused by `_write_tree` before its first file, and its directory and the parent stay as they
  were, while names a run's own code may leave behind (`~scratch.txt`, `out/~lock`, ...) are
  written as they are; ten edited forms of a passing row (`..` names in
  `final_files` and `deleted_files`, contents 123 and null, `deleted_files` of the wrong type)
  are damaged rows in `grade_one`, `no_verdict` and `score()`, and `checker.py` ends with exit
  code 3 on them, replayed and with `--trust`, writing nothing outside the battery's directory.
  X2: the audit's probe - a `unittest.py` that loads the real module and silences its failures -
  under `_ACCEPTANCE/`, `_Acceptance/`, `_acceptance/` gets the untouched repository's verdict,
  and under `_acceptance./` and `_acceptance /` fails next to the reference answer; a file that
  lands in the battery's directory after the tree was written fails even the reference; the
  same through `write_file` fails in the harness and in the replay; the reference answer next
  to a `~scratch.txt` its code left in the working copy passes, in the harness and in the
  replay. X3: with the snapshot
  limit lowered to 300 bytes, a run whose answer sorts after the cut passes, the replay has no
  verdict, `--trust` takes the verdict of a 1.8.1 row and gives none to such a row of 1.8, 1.7,
  of no version or of a word that is none. X4: Ctrl-C in `run_process` leaves no process of the
  command's tree; with the fake docker, Ctrl-C removes the container by name and its command
  ran under `timeout -s KILL 228`; the probe refuses a root that mountinfo says is read-write,
  and `judge_probe` under `--user` takes the read-only root from mountinfo only; the probe's
  own `mounted_ro` reads the last mount of `/`. X5: a finished turn that reached the budget has
  its call not executed; an abort after 990 tokens is `aborted`, with its estimate apart;
  `LENGTH`, `max_tokens` and ` Max_Output_Tokens ` are cuts; a large call argument counts
  towards the context check; paths under `file` / `filename` / `directory` are recorded; ten
  `--body` and `--max-tool-calls` values are refused before a request, and `run_agent` raises
  for six; `--body temperature=0.7` runs as `custom`; a results file whose row says another
  `tests_seed` is refused, one with the same seed is continued. X6: thirteen shapes of reasoning
  around a call (Gemma-4, Inkling-2, harmony; among them a call followed by a lone
  `<|end_message|>`, which keeps its call, and a call followed by a lone `<channel|>`, which is
  read as the close-only form of a prefilled thought block), a reasoning closer inside a
  `write_file` argument in three dialects - and in the loop: prompt mode gives the model its own
  turn back whole, and native mode without the text fallback flags such a final message as an
  unparsed call -, a call drafted inside reasoning, a broken call between two good
  ones, an unknown tool in a call tag, CRLF, and one megabyte of unclosed markers of each of 13
  kinds in under 10 CPU seconds each without an exception. X7 (4.3.a, 4.3.g, 4.3.i of the
  audit's part on the v2 checkers): a row whose meta is a text, a list, a number or a boolean is
  a damaged row in `grade_one` and `no_verdict`, and `score()` leaves its cell unscored with
  either cell rule; a results file with one line that is not a row scores nothing (exit code
  1, the line named, no traceback); the exit codes 0 / 1 / 2 of ten command lines. In X4 the
  Ctrl-C of the container case comes once the fake client has logged its `docker run` (the
  first build waited one second, and on a loaded host the client had not started: a sceptic's
  run failed 2 of 4 under 16 busy loops on 8 cores; 6 of 6 passed after the change). Part R (`--real-docker`) gained two
  checks on 2026-12-11: the probe established the read-only root, and Ctrl-C while a real
  container runs removes it, whose command ran under `timeout -s KILL`.
  The main cases were run on 2026-12-11 against harness 1.8 as well (the files before the
  change), with the same scripted agent: there the planted `_ACCEPTANCE/unittest.py` passed
  10/10, the answer beyond the cut failed 6/10 and `--trust` passed the truncated row, the
  finished turn over the budget wrote its file, the abort near the budget read as `cap`,
  `max_tokens` executed its call, the large argument raised no context warning, the path under
  `file` was not recorded, `--body max_tokens=7` and `--max-tool-calls 0` ran (as 20 calls), and
  the row of another `tests_seed` was skipped as a finished cell; of X6, a `"</think>"` inside a
  `write_file` argument lost the call, the broken call next to a good one was dropped, CRLF left
  `\r` on the path, a run of `[` raised `RecursionError` and one of `["` `MemoryError`, and
  100,000 characters of Inkling markers took 3 seconds.

Each case of parts F, G and L that concerns a changed behaviour was also run once against the
suite as it was before 2026-12-06 evening (the same scripted cases, old harness and checker):
there the four cut runs passed, the 13-call run was stopped at 10 calls and failed, the call in
the cut turn was executed, both programs started without any isolation option, a mixed cell
ended in a traceback, and the checker did not run without `bench/scoring.py`. The cases added
on 2026-12-07 (after the review of harness 1.4) were run the same way against harness 1.4:
there a batch whose docker daemon was gone after the start-up check ended with exit code 0
and three reference runs in the results file as FAILs, `checker.py` failed those rows, the
four cut runs passed when started with `--meta ended_by=final_answer ...`, rows that could
not be replayed and rows of the other instance set scored 1/1, `--errors-inline` put an
isolation error into the results file, and a results file with a `null` line ended the
checker in a traceback. Three cases were added after that and run against the suite as it
stood before them: there a command that came back with exit code 125 and `error waiting for
container` was returned as a result of the command, the hidden battery of the reference in
that state was a FAIL (`hidden battery 10/10; failed: ?`), and `checker.py` given a results
file that does not exist ended in a traceback after its start-up check had run the probe
container. The cases for docker's exit codes 126 and 127 came last and were run the same
way: before them a container command that the fake answered with exit code 127 or 126 and
docker's own message was returned as a result of the command - `run_tests` told the model
`exit code 127 (visible tests FAILED)`, the hidden battery of the reference was a FAIL
(`hidden battery did not complete (exit 127)`), and the checker's replay failed a row that
had passed.

## Not verified, known limits

* **No real model has run this suite.** The harness was exercised only against the scripted
  mock. The engine notes above come from the engines' documented behaviour; the first real run
  should be read transcript by transcript. The difficulty ladder is a design, not a measurement.
  In particular the shape of an engine abort is an assumption: in the single-turn corpus an
  aborted generation is a row with text, no `done_reason` and no `eval_count` (Ollama's native
  API); the harness takes a `/v1` message with `finish_reason` null and no `completion_tokens`
  for the same event. No abort has been observed through that endpoint. If an engine reports an
  abort differently, such a run is read as a normal final answer and judged by its files.
  (This item, and the other sentences of this file that say no model has run the suite, were
  written before the pilot of 2026-12-09. That day three models were run through the suite
  with harness 1.8, on the live set as it then was, before `ag05` and `ag06` were widened: 53
  rows, counted from the pilot's results file on 2026-12-09. What those rows show has
  not been written into this file.)
* **Real containers** - see "Isolation". By 2026-12-08 no real container had run. The 53
  agentic rows of the pilot of 2026-12-09 were made in containers (all record `docker` as their
  isolation), but what they show has not been written into this file. The rest of this item
  was written before them and has not been checked against them. The default image, the time
  a container needs to start, the cgroup files the probe reads, the `--cidfile` a real client
  writes for a created container, and what docker answers when its daemon dies while a
  container runs, when its wait for a container fails or when a created container cannot be
  started were untried. So were the three flags of harness 1.7 and what the probe reads for
  them: that a process in a container started with `--tmpfs /tmp:size=256m`, `--security-opt
  no-new-privileges` and `--cap-drop ALL` sees a `/tmp` of at most 256 MB, `NoNewPrivs: 1` and
  an empty `CapBnd` is the author's understanding of the kernel and of docker, not something
  seen here. Nor has it been seen that a process without capabilities can still write the
  mounted directory where it runs as root (Docker Desktop on Windows; on a POSIX host the
  harness adds `--user`): root without capabilities writes a file only as its owner or where
  everybody may. If a real container shows one of these differently, the harness refuses to
  start and says which - the probe's write test included - and the batch does not run until
  somebody has looked. The limits of `run_tests` (20 s) and of the hidden battery (20-30 s)
  include the
  start of a container; a container that is not running when its limit ends stops the batch
  (it is not recorded as a slow answer), so on a machine where containers start slowly the
  suite does not run under docker at all until the limits or the stand are changed.
* **A command that ends right at its limit can stop a batch** (external audit of 2026-12-11,
  3.3.c; written that day). When the wall clock ends a command, the harness kills the docker
  client and asks the daemon whether the container is running. A container whose command
  ended by itself in the fraction of a second before that question - or was killed for its
  memory - is already gone (`--rm`), and the harness cannot tell it from one that never
  started: it stops the batch as a failure of the stand ("Isolation"), the cell gets an error
  row, and a rerun plays it again. No verdict is changed by it; only an answer that runs almost
  exactly as long as its limit can cause it, and the pilot of 2026-12-09 had no isolation
  error. Telling the two apart needs the daemon's own record of the container (`docker events`
  with `start` / `die`, or no `--rm` and `State.StartedAt`) - which cannot be built and tried
  without a real daemon, and the workstation has none. Not changed.
* **Harness 1.8.1 has run against the scripted mock and the fake docker only** (2026-12-11).
  Its changes (external audit of that day) are in this folder; the GPU machine runs harness
  1.8 until the coordinator copies the new file after the current run. Rows of 1.8 stay valid:
  the instance fingerprint did not change, and of what 1.8.1 changes only a truncated snapshot
  (none in the pilot) changes how `checker.py --trust` reads a 1.8 row. `checker.py` names the
  rows of 1.8 as rows of another harness version - a warning, not a refusal. Part R of the
  selftest (`--real-docker`) must pass on the GPU machine with 1.8.1 before its first batch
  there ("Isolation").
* **The repair of 2026-12-09, as it stood before the pilot of that day.** (The pilot's 53
  agentic rows were then made with harness 1.8 in containers on the GPU machine, where the
  defect showed; this item was not written again after them.) The directories docker
  mounts now carry a rule for the account the harness runs as ("Isolation"). On the
  workstation their rules were read, under Python 3.14 and 3.12, in a session without
  elevation. That Docker Desktop, which runs without elevation, opens them when the harness
  runs in an elevated ssh session is not something the workstation can show. It rests on what
  the coordinator measured on the GPU box - a `mkdtemp` directory with one more rule, for the
  account by name, was opened there - and it is checked there by the harness's own start-up
  check. If Docker Desktop on some machine runs as another account than the harness, the rule
  does not help: the harness refuses at its start-up check and its message says that the
  directory does carry a rule for its own account.
* 32,000 output tokens for a whole run (reasoning included) may be tight for models that reason
  at length on every turn - and a run that spends the budget now fails whatever its files are.
  The budget is the suite's, like every other v2 budget; if the first runs show `ended_by:
  token_budget` dominating, that is a calibration decision for the owner (`checker.py` and the
  harness count the unfinished runs by kind, and `meta.hidden` shows how many of them had files
  that pass; `--budget-tokens` and `--max-tool-calls` exist for experiments; such rows carry
  `meta.limits_overridden` and `checker.py` warns about them).
* The wall-clock ending as a fail is this suite's own extension of the rule for unfinished
  generations: the three kinds the other suites know are token budget, engine `length` and
  engine abort. A generation cut by the run's time limit is treated like them here, so that the
  verdict of a run that never stops does not depend on whether the budget or the clock is
  reached first (that depends on the speed of the machine). The default limit is 3,600 s.
  That reason does not cover one case: a model that never finishes its FIRST generation within
  the limit. With no finished turn the harness cannot tell a stalled server from a model that
  writes without end, so that run is a transport failure - an error row, and the cell is run
  again on every rerun - while on a faster machine the same model would spend its budget and
  fail. If a model does this, its cells stay empty until somebody files the error rows as
  failed samples by hand ("Transport failures").
* With `--isolation none`, model-written code is executed (by `run_tests` and by the hidden
  battery) in a subprocess with a scrubbed environment, a temporary working directory, a
  timeout, a memory cap and a job object that kills the process tree. That is defence in depth,
  as in `bench/grader.py` - not an OS sandbox (see `bench/SECURITY.md`); it is why that mode has
  to be accepted in words.
* The hidden battery imports the model's package. A model that deliberately sabotaged the test
  framework from inside its package could attack the verdict. The nonce (no longer readable
  from `sys.argv`), the fixed check count and the check that `unittest`'s entry points were not
  replaced stop the cheap variants; nothing stops a determined one (the nonce can still be dug
  out of the runner's stack frame or the process command line). No local model has a reason to
  try, and it would need the runner's source, which no run ever sees.
* The battery lives in a temporary directory (`%TEMP%\agentic_acc_*`) while it runs and is
  removed afterwards, but a harness or grader process that is killed in that moment leaves it
  behind, and the test code a model writes runs with the same `TEMP`. Do not run two harness
  processes on one machine at the same time, and remove left-over `agentic_acc_*` directories
  before a batch.
* The comparison count of `ag06` sees comparisons made ON THE JOB NAMES, which is how the tie
  rule is normally implemented (tuples or key functions that contain the name). An answer that
  first replaces the names by something else - integer ranks, re-encoded strings - and then
  re-sorts its candidates as they arrive is not counted and passes (measured: 3.1-3.4 of the 6
  CPU seconds), although it would take about half a minute on a real 50,000-job manifest. A
  time limit cannot separate it reliably from the accepted sorted-list answer (2.9 CPU seconds)
  on this host, where CPU seconds of memory-bound code were measured to vary by a factor of up
  to five with the history of the process, so it is left as a known gap. Under the two tie
  rules that look at the number of dependencies, a comparison of two candidates with different
  numbers is decided before the names are reached and is not counted either; the allowance is
  twelve times what the battery's own heap needs on the same manifest under the same rule, and
  the re-sorting and scanning answers on file were rejected under all five tie rules
  (`--rule-table`, 2026-12-09).
* **The 40 sets of rules of `ag06` have one size; that they are equally hard is not measured.**
  The family was widened on 2026-12-09, after the judgement of difficulty at the end of this
  list was made, and no model has run it. What is the same in every set is checked (selftest,
  part W): the opening message, the files, the hidden checks, the limits. What differs between
  the sets, and from the family as it was: `docs/SPEC.md` states two rules on what a frozen job
  hands on where it stated one, and its worked example has one query more - 4,684 to 4,932
  characters over 10,000 generated instances (250 of each set), where 1,200 instances of the
  family as it was had 4,215 to 4,375; both are under the 5,150 of a cut `run_tests` output;
  the reference `stale.py` has 14 lines in the ten sets in which a
  frozen job hands nothing on (the text the family had before) and 18 lines in the other
  thirty; the two tie rules that count dependencies put `len(job.deps)` where the other two
  put `job.frozen`. Whether a model finds a set in which a frozen job hands staleness on harder
  than a set in which staleness stops there has not been measured by anybody.
* **The same holds for the 240 sets of rules of `ag05`.** Two rules of `journal.py` were added
  on 2026-12-09, and no model has run the task since. (The pilot of that day ran the family as
  it was before, and `ag06` as it was before: 9 rows each, three models, on instances that the
  regeneration of that evening retired.) What is the same in every set
  is checked (selftest, part W3). What differs from the family as it was: `docs/SPEC.md` says
  in which order `journal.entries` is kept and what an entry looks like - one sentence more,
  3,817 to 3,995 characters over 1,200 generated instances (five of each set; the public
  instance had 3,823 before and has 3,959 now); the corrected `journal.py` has 33 lines in all
  12 of its forms and the corrected `orders.py` 63 in all 20; the hidden battery compares
  `journal.entries` after every step, so an answer that repairs both defects and keeps the
  entries differently from what the specification says fails where it passed before. The
  repository the model is given holds the drawn rules already (the planted defects are in the
  undo branches and in the rollback), so an answer that changes only what is broken is not
  affected. Whether a model does worse on the sets with the entries newest first, or with the
  order id first, has not been measured.
* **One published file does what another set of rules asks, in other words.** `gen.py` keeps
  the public REFERENCE answer, and each of its files, out of the instance of every other seed
  ("Seeds"), and no instance has an answer on file that follows the rules of another set ("The
  tasks"; selftest, parts V, W1 and W3). One file from before that rule is outside the
  workstation and cannot be taken back: the public set of the first publication of 2026-12-09,
  before the widening, holds the wrong answer `wrong/staleness_through_frozen`
  of `ag06`. Under the rules of today its `stale.py` does what the sets specify in which a
  frozen job hands on both kinds of staleness. With the public `order.py`, which that folder
  holds too, it is the answer of the set "lowest first, a frozen job last, a frozen job hands
  on both" - a set that no other seed draws. But 9 of the 27 sets another seed can draw have
  a reference `stale.py` that does the same as that published file, in another text (it is
  the reference `stale.py` of no set word for word: 11 lines against 18). So for a third of
  the sets of `ag06` that a later seed can draw, a text that does what a correct `stale.py`
  does is public, inside an answer marked as wrong. It is not generated any more; part W1 of
  the selftest holds its text and its sha256, as the control of its check: the check has to
  find that file right under that set. Not closed: closing it would take those 9 sets away
  from every later seed and leave two forms of `stale.py`. (The task module is public as well and holds the templates of every answer; what
  the generator and the selftest keep apart are finished files and finished answers.)
* **The public instance of `ag06` has the one staleness rule no live instance has.** A frozen
  job hands nothing on in the public instance and in no instance of another seed: the ten sets
  with that rule are left to the public seed ("The tasks"). Their reference `stale.py` is the
  short one (14 lines; the other three forms have 18 and keep a second set, of the jobs that
  hand staleness on). So the
  demonstration instance shows, in every season, the simplest form of the staleness part, and
  results on the public set may be a little better than on a live set for that reason alone.
  Not measured.
* `tests.json` holds the hidden batteries and `params` names the planted defect, in clear text.
  The harness never sends either to the model. For the live set the file, `ref/`, the seed file
  and the raw rows and transcripts of live runs stay unpublished until the season is rotated
  ("Seeds"); nothing in this directory enforces that - it is a rule for whoever publishes.
* The live seed is shared by the five v2 suites and was created by whichever generator ran
  first. This suite only reads it. If the file is replaced, `tests.json` no longer matches it:
  part A of the selftest says so, and `gen.py --live` has to be run again.
* Python version: with `--isolation none` the harness runs the battery with the interpreter
  it runs under (3.12 on the GPU box), with `--isolation docker` with the image's `python`
  (`meta.isolation_python`); `checker.py` replays it on the grading host (3.14, or the image
  it is given). The replay is the verdict of record; a disagreement between the two is written
  into the reason. The references of all tasks and every alternative and non-slow wrong answer
  of `ag06` get the same verdict under 3.12.12 and 3.14.0, for the public and the live set
  (selftest `--also-python`, run on 2026-12-08 on the two sets as they were generated that
  day). After `ag06` was widened the same was run on 2026-12-09 in a working copy - on the
  public set and on a stand-in live set built from a made-up seed, not on the live set of this
  folder - and there the reference answer of each of the 40 sets of rules of `ag06` passed its
  battery under 3.12.12 as well (part W2), and so did the reference answers of 20 sets of
  `ag05` that have every form of its two files (part W4). That evening the same was run in
  this folder (the full selftest, with Python 3.12.12, exit code 0),
  on the public set and on the live set as they were generated that evening: the verdicts of both
  sets are identical under 3.14.0 and 3.12.12, and the 40 reference answers of `ag06` passed
  under 3.12.12 (part W2). The one known version dependence - how deep recursion can really
  go - is removed by the fixed recursion limit. Nothing was compared under a Linux Python, which
  is what a container runs.
* Difficulty, as judged by the independent review (no model has run the suite): the ladder is
  probably compressed at the top - for a strong 27B model with working tool calls `ag01`/`ag02`
  almost always, `ag03` mostly, `ag04` about half, `ag05` and `ag06` more often than not; there
  may be no tail that the best local models mostly fail, and 6 tasks x 3 samples are 18 trials
  (one run = 5.6 points of the suite score). That judgement was made under the ceiling of ten
  calls, which left no room for a second iteration; with twenty there is room for one, and
  nobody has judged the ladder again.
