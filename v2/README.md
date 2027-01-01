# Benchmark v2.0 - the task sets, their scores, their seeds

This folder holds the next-generation task sets of the benchmark and everything that turns
their result rows into a table. The plan of the first run is [RUN_PLAN.md](RUN_PLAN.md), a
working document that is not in the repository.

Status on 2026-12-13. A pilot ran on 2026-12-09: three models, the five suites, 347
result rows. `pilot_check.py` said NOT OK for every suite, in four of them for the ceiling
(the best pilot model scored above 95%). The owner decided that the ceiling verdict does not
block the main run of the present suites, and approved the main run of a pool of models. That
run began on 2026-12-09 with text, reasoning and long-context code. It was paused on
2026-12-10, when the second video card of the GPU machine was lost, and went on after the card
came back; coding and agentic followed.

From 2026-12-13 the table of this run is put on the page while the run goes on, on the owner's
decision: the tab «Benchmark 26.12» of the page (`build_combined.py`, from the `v2_table.json`
that `aggregate.py` writes; `METHODOLOGY.md` section 8 says what the tab shows). Its scores are
those of the present checkers and will be computed again under the new scoring rule below. A
model gets a place once its five suites are complete at k = 3; the places of all models are
computed again each time. The models of the run are listed in `pool.json` (the pool of
RUN_PLAN.md section 2), so that the page can say how many of them are done.

The task sets of this run. The coding and agentic sets on disk were generated again on the
evening of 2026-12-09 (wider task families: `coding/README.md`, `agentic/README.md`), after
the last copy to the GPU machine; that copy was not repeated, so every coding and agentic row
of the run was produced from the sets of the morning of 2026-12-09. The owner decided on 2026-12-13 to keep those
two sets for all fifteen models of this run - every model gets the same tasks - and to bring
the wider sets with the next season. The table is built from copies of the sets the GPU
machine holds (`aggregate.py --tests coding=... --tests agentic=...`), which stay on the
workstation like every live set. Text, reasoning and long-context code are the sets on disk.

A new scoring rule is being built on the owner's decision of 2026-12-09: an error is a
concrete answer that is wrong in substance, and a token or time limit is not an error (the
limit is raised, and then the owner is asked). One part of it is in the table since
2026-12-20, by the owner's decision of that day: a sample that the token budget cut is said
to be no error, and a generation of the same sample with the budget raised is scored in its
place ("Raised limits", below). The rest is not in this version. The checkers here apply
the old rule of Benchmark v2.0: an unfinished generation fails ("An unfinished generation
fails", below) - and a cut sample that has not been generated again is scored that way. The defects of the present checkers that the audit of the pilot
rows confirmed are open in this version; the READMEs of `text`, `reasoning`, `longctx_code`
and `coding` list them under "Known issues".

Three names that are easy to confuse:

- **Benchmark v2.0** is the name of these TASK SETS (`"benchmark": "v2.0"` in every tests file).
- **The version of the scoring rules** is `PROTOCOL_VERSION` in `bench/scoring.py`. Programs
  here print it from that file and never spell it out themselves.
- **`meta.protocol_version` of a row** names the set of runner scripts that generated the row.

## The five suites

Each suite is a folder with `gen.py` (seeded generator), `checker.py`
(`grade_one(test, response, row=None) -> (ok, reason)`), `selftest.py`, `README.md`, and two
instance sets: `tests.json` (the live set) and `tests_public.json` (the public demonstration
set). The figures below are those of the public set. A set of any other seed has the same
tasks, budgets and kinds of checks; its contexts are the same as long as its prompts are no
longer, because the coding and the text generator compute the context from the prompts
(`selftest_aggregate_v2.py` compares this table with the public files, the tasks, budgets and
kinds of checks with the live files as well, and prints a note if a context of the live set
differs).

| suite | tasks | output budget, tokens | context, tokens | what a task's answer is checked by (`verify_type`, number of tasks) |
|---|---|---|---|---|
| `coding` | 30 | 32 000 | 36 864 | `python` 16 - the answer's code is imported and hidden cases are run against it; `sqlite` 5 - the query is executed on every hidden fixture; `stdio` 3 - the program is run once per hidden case; `project` 6 - the returned files replace their originals and hidden test code is run |
| `reasoning` | 28 | 48 000 | 53 248 | `integer` 20, `fraction` 4, `label` 4 - the value on the committed `Final answer:` line is compared with the value an exact solver computed |
| `text` | 22 | 16 000 | 24 576 (18 tasks), 53 248 (2), 81 920 (2) | `json` 12 - a JSON value compared field by field with the expected one; `line` 6 - a short answer on the answer line; `conflicts` 1 - the list of cells on which two sources disagree; `timeline` 1, `exact_lines` 1, `brief` 1 - rewriting tasks: the lines, their order, word counts and required content the prompt asks for |
| `longctx_code` | 6 | 16 000 | 81 920 | `python` 4 - the answer's code is appended to the code base and hidden cases are run; `exact_int` 2 - one integer on the `ANSWER:` line compared with the traced value |
| `agentic` | 6 | 32 000 | 65 536 | `agentic_hidden_tests` 6 - a hidden test battery is executed on the files the run left behind (at most 20 tool calls per run; the budget is for the whole run) |

**No structural test without execution.** In the published tables one coding task
(`t10_html_clock`) is graded by looking at the answer's text without running it. Benchmark v2.0
has no such test: `bench/grader.py` still knows the verify type `structural`, and no v2.0 tests
file uses it. Every answer that is code - all 30 coding tasks, 4 long-context tasks, all 6
agentic tasks - is graded by EXECUTING it against hidden cases. Every other answer is a value
or a text and is compared with an expected value that the generator computed (reasoning, the
two trace tasks, 19 text tasks) or, in the three rewriting tasks of the text suite, held
against the constraints its prompt states. `selftest_aggregate_v2.py` fails if a tests file of
either set carries a verify type that is not in this table.

**An unfinished generation fails - in all five suites, without exception.** A generation that
did not finish by itself is a FAIL whatever its text or files hold, and the reason names which
it was: the token budget was spent (`cap`), the engine stopped it with `length`, or the engine
aborted it (`aborted`: text, no token count, no stop reason). The agentic suite has a fourth
kind, `wall_clock`: the time limit of the run cut a generation. Each checker decides this from
the row and the test alone, so it gives the same verdict with and without the benchmark's
modules. A row that names no token budget is held to the budget of its test, in all five
(`stop_kind` takes the test). The four single-turn checkers read the engine's stop reason from
the same fields - `done_reason`, `finish_reason`, `stop_type`, `stop_reason`, on the row or in
its `meta` - and take `length`, `max_tokens` and `limit` for a length stop; the agentic harness
records how its own run ended (`meta.ended_by`). (The published-table graders are more lenient;
that is a difference between the two generations of task sets.)

**Raised limits (since 2026-12-20, the owner's decision of that day).** A sample whose
generation the token budget cut (`cap` or `length`) is no error: until it is generated again
it is scored as a failed sample, as above, and the table says it is the budget - in the
model's flags ("cut by the token budget - NOT an error") and in the column of unfinished
generations. It is generated again with the budget raised x2 and, if that generation is cut
too, x4; after that the owner is asked, and x8 is made only for the samples the owner names
(the first on 2026-12-23: one coding sample). A loop is the exception (the owner's decision of
2026-12-22): a raised generation that is cut too and ends in a repetition did not lack a
budget. It is the model's failure - a failed sample for good, counted as `looped` and not as
`limit_cut`, said so in the flags, and not raised to x4. The test is `looped` in
`aggregate.py`: of the 12-word runs in the last 24,000 characters of the text fewer than 35
in 100 are distinct. On the 55 generations of the x2 pass that were cut again the 32 loops
have a share of 0.001 to 0.274 and the 23 long ones 0.462 to 1. The score is the same either
way - a cut sample is a failed one until its raised generation passes. All five suites: the
agentic one since 2026-12-23 (until then a raised row there made its cell an error) - see below.
The steps:

    python -B v2/raise_limits.py plan  --suite coding --model <tag> --factor 2 --rows results_v2_coding.jsonl --tests <tests.json> --out plan.json
    bench\bench_v2_raise.ps1 -Suite coding -Model <tag> -Plan plan.json      (on the GPU machine; -DryRun first; llama.cpp: -Gguf <file>)
    python -B v2/raise_limits.py merge --plan plan.json --raised <rows of the raised run> --rows results_v2_coding.jsonl --tests <tests.json>

The plan names the cut samples (test id, sample index, the test's numbers and the raised
ones) and what the model's rows say about how they were generated - no prompt and no
answer. `bench_v2_raise.ps1` writes, for each number of samples the plan asks for, a tests
file with only those tests, budget x factor and the context grown by the tokens added
(`num_ctx + budget_tokens x (factor - 1)`), every other field as in the suite's file; it runs
them through `bench_new_model.ps1` (llama.cpp: `bench_lcpp_suite.ps1`) with the arguments
`bench_v2.ps1` gives a single-turn suite, under the GPU lock, into files of their own (`bench\_raise\`), never into the results
file. `merge` checks every row (the model, the test, the raised budget and context it
records, the seed entry of the tests file), gives it the index of the sample it stands for
and `meta.limit_raise` (2, 4 or 8), and appends it to the results file; nothing is written if
one row fails a check. In `aggregate.py` the rows under the suite's own limits are picked by
the cell rule exactly as before; then a picked sample that was cut is replaced by its first
usable x2 row, and that one, if it was cut too, by its first usable x4 row, and so on to x8. A raised row is
asked about other limits, its stop kind and its verdict against the raised numbers. A
raised row that takes no sample's place (its sample was not cut, the step before was not
cut, it holds no answer) is not scored and is named in the flags; a mark that is not 2, 4 or 8,
and a raised row without a sample index, make the cell an error. Raised rows add no sample:
`k` stays the number of samples under the suite's own limits. The version of the scoring
rules is not changed by this: the checkers are the same, and a table with no raised row is
the table it was (`selftest_aggregate_v2.py` checks both).

*The agentic suite.* A run has one token budget for all its turns. That budget is what is raised,
the context by the tokens added, and the wall clock (a stand-safety limit) by the factor; the
tool-call limit is part of the task and stays. `bench_v2_raise.ps1` starts `bench_v2.ps1
-RaisedTests`, so placement, isolation and the harness are those of the suite's own runs. The
fingerprint a row carries (`meta.instance`) covers the budget: the plan names the one of each
raised test, the harness on the GPU machine must read the same before anything is started, and
`merge` and `aggregate.py` take a raised row only with it. A run whose engine loaded less context
than the suite asks for - the model's own window ends there - is not raised: the larger budget
would not fit (the plan counts such samples; one of `qwen3:14b`). `merge` copies the transcript to
those of the results file and puts the end of the last generation into the row
(`meta.limit_raise_last_turn`), because the answer of a run cut in its reasoning is only "no final
message"; `looped` reads it there. In the first runs the budget cut 34 agentic runs of eight models.

*A tool call the budget cut (since 2027-01-01).* When the budget of an agentic run ends in the middle of a tool
call, an engine can answer HTTP 500 for the unfinished call; the run then looks like a failed call and not like a cut one
(`agentic/README.md`, "Transport failures"). If the generation that failed used up exactly what was left of the
budget, it is the budget. The engine's log says how long that generation was; whoever has read it there puts the
line of the errors file into the results file with `meta.budget_cut` = `{"generated", "left", "source"}`, and
`raise_limits.py plan` and `aggregate.py` (`cut_call`) treat it like any other cut sample - only if the two numbers are
equal and agree with the tokens the row records.

*The step x8* needs `--only TEST:SAMPLE` and `--owner-word "date: words"`; the plan keeps the words,
and `bench_v2_raise.ps1` refuses an x8 plan without them.

**Raised from the first draw (since 2027-01-01).** A run may give every first draw the raised budget at once,
so that a generation the suite's own budget would cut need not be made twice. Such a row carries
`meta.limit_first` (2 or 4) and no `meta.limit_raise`. It is a first draw like any other: the cell rule picks
it, it takes nobody's place, and a wrong one is never replaced. `aggregate.py` (`first_factor`) asks it about other limits,
its stop kind and its verdict against the raised numbers; if it was cut all the same, the chain goes on with the
next factor above its own. Where its context is below the one a raised row would have had, it counts only if the
prompt and the whole budget fitted in it (`first_fits`), so that the context could not have bound the
generation. The flags say how many samples were made so and how many of them used more than the suite's own budget;
on the page the mark "×2" stands for the latter. Such a run is no advantage over the other models: each
of them gets the same budget, x2 and then x4, for every sample its first budget cut. Without the mark, rows
with another budget stay rows of other limits and keep the model out of the ranking.

**Drawn again (since 2026-12-28, the owner's decision of that day).** A generation that ends by
itself in the middle of its reasoning - the stop reason is `stop` and the row holds only the
thinking channel - gives no answer. It is neither a wrong answer nor a lack of budget, so it is
drawn again under the same limits, up to three draws in all, the first one included; after that
the owner is asked. Whether an answer is right is never looked at: only a draw that broke off is
replaced, a wrong answer never is. The new draw is made with the runner and the settings of the
suite, on a tests file that holds only that task, and

    python -B v2/raise_limits.py redraw --suite coding --model <tag> --draw 2 --only TEST:SAMPLE --raised <new rows> --rows results_v2_coding.jsonl --tests <tests.json>

appends its row with the index of the sample it stands for and `meta.redraw` (2 or 3); `--factor 2`
when the draw that broke off was a raised one. In `aggregate.py` (`broke_off`, `settled`) it takes
the place of the draw before it and is then treated like any first draw: if the budget cuts it, it
is raised. A sample without an answer stays a failed sample and is said in the flags: its text is not
graded, so a draft of the answer inside the unfinished reasoning does not pass for one. In the rows of
2026-12 one model did this, Qwen3.8-27B, in six of its samples, in one of them
a second time when its budget had been raised; the next draw gave an answer each time.

**A damaged row is not graded - in all five suites.** A row does not show whether its
generation ran into the suite's budget when its token count (`eval_count`) is there and is not
a whole number (`"48,000"`, `"abc"`, `900.5`, a list) or is below zero (`-1`, `-5`, `"-5"`,
`-1.0`: a count no engine gave; zero stays a count), or when its recorded budget
(`meta.num_predict`, `n_predict`, `max_tokens`) is there and is not a POSITIVE whole number:
`"64k"`, or `-1`, `0`, `"-1"`, `-1.0` - an engine's "no limit", which is not the budget the
suite set. Every checker has the same function for it, `damaged(row)`: `grade_one` fails such a
row by name (`damaged row: ...`), and the checker's `score()` and command line list its cell
as an error instead of scoring it; `aggregate.py` does the same (rule 1 below). A recorded
budget that is not positive is never compared with the token count as a cap, and nothing falls
back to the budget of the test for it. (Until 2026-12-08 the five checkers did not read `-1`
alike: three took it for the budget, so every such row counted as cut, and two fell back to the
budget of the test - fourth external review, 3.4. `selftest_aggregate_v2.py` now puts one
battery of rows to all five functions and compares the answers. Until 2026-12-09 a token
count below zero was a whole number like another: the row was graded as a finished answer
and its model ranked on it - external review of that day, finding 3.1. And in the agentic
suite the harness's view of a row, which stands between the stored row and `damaged()` in
that suite's `score()` and in `aggregate.py`, wrote an estimated count of 1 over `-5`, `0.5`
and `false` for a run that had done work, so the cell of such a row was scored; the view now
returns a damaged row as it is stored.) The runners write positive whole numbers, so such a
row is a file somebody edited or a row of another program.

**What a whole number is - one reading in the five checkers and in `aggregate.py`.** An
integer; a float without a fraction (`48000.0`); or text that holds the digits 0-9 with an
optional sign and blanks around them (`"48000"`, `" 48000 "`). The text `"48000.0"` is not
one, and neither is text with any other character in it. A whole number is a count of tokens
or a budget only below 10^12 in magnitude (`COUNT_LIMIT` in the five checkers and in
`aggregate.py`): a number of 10^12 or more in either direction - `10**12`, `2**63`, an integer
of 400 digits, `1e300`, `Infinity` and `NaN` as Python reads them from a JSON file, text of
more than 12 digits - is no count of tokens and is named "not a whole number", as the token
count and under each of the three budget keys. So such a row is a damaged row like the others
above, and its cell is an error in the suite's checker, in `aggregate.py` and in
`pilot_check.py`. `damaged(row)` gives an answer for every value a JSON document can hold and
raises on none. (Until the pass of 2026-12-09 only the coding and the long-context checker
had the bound: the other three took `10**12` for a budget and stopped with an `OverflowError`
on a recorded budget of 400 digits, and all five stopped with a `ValueError` on digits between
two control characters.) `selftest_aggregate_v2.py` puts the battery - integers of every size,
floats, text, booleans, lists, objects and nothing, as the token count and under each budget
key - to the five functions and to `aggregate.py` and fails if two answers differ or one of
them raises.

Details of every suite - the task families, how hidden cases were verified, what was attacked
and repaired - are in the suite's own `README.md`.

## How a run is made

`bench\bench_v2.ps1` runs one model through one suite:

    bench\bench_v2.ps1 -Suite coding       -Model <tag>      (the same for reasoning, text, longctx_code)
    bench\bench_v2.ps1 -Suite agentic      -Model <tag> -Isolation docker
    bench\bench_v2.ps1 -Suite agentic      -Model <tag> -Isolation none -AcceptNoIsolation "<who accepted it and why>"

The agentic suite executes code the model writes on the machine that runs it, so that script
does not start it until the command line says where the code may run (`ISOLATION_REQUIRED`,
nothing started); for the four single-turn suites `-Isolation` is refused, because nothing is
executed there. The script accepts both forms above. For the GPU machine its owner decided on
2026-12-07 that only the first is used: the agentic suite runs there inside Docker or not at
all. With `-Isolation docker` the harness looks for the docker client, its daemon and the image
`python:3.12-slim` before anything is loaded, downloads nothing itself, and without them the
run is refused (`HARNESS_REFUSED`); [RUN_PLAN.md](RUN_PLAN.md), section 6, says what has to be
on that machine first.

**The sampling arm and its three labels.** The primary arm is the one in which the benchmark
pins no sampler setting of its own: a model runs on what its package declares, or on the
values its author recommends in the model's own repository, or - where there is neither - on
the engine's defaults. Each row says which case that was (`sampling`; agentic rows:
`meta.sampling`):

- `vendor_declared` - the model package declares sampler parameters; no sampler field is sent;
- `engine_default` - the package declares none, so the engine's own defaults ran; no sampler
  field is sent;
- `vendor_card` - the package declares none, and `bench\vendor_cards.json` holds the values the
  author published in the model's own repository - recommended on the model card, or stated
  in `generation_config.json` where the card does not mention sampling parameters at all:
  those values are SENT with every request. A card that gives ranges, or only the conditions
  of the author's own evaluations, gives no entry. The file holds one example entry that
  matches no model, and entries for real models as their cards are read ("What does not
  exist yet", last point).

The three labels are ONE arm for everything that reads rows here: the runners' resume pass, the
agentic harness (resume, and `checker.py --arm vendor`), `aggregate.py`, `pilot_check.py`. The
agentic harness accepts the label `vendor_card` exactly on a run of that arm that does send
sampler fields, so a model with a card entry can run all five suites. An older harness copy is
refused by the runner before anything is loaded, and how depends on its age: one that has
`--isolation` and does not know the label (1.4, 1.5) stops a model with a card entry
(`VENDOR_CARD_UNSUPPORTED`); one older still (1.3, no `--isolation`) stops every model at the
runner's first question (`HARNESS_REFUSED`), and the question about the card is never asked.
(Which copy the GPU machine holds is not written here: it changes with every copy, and the
receipt of the last one, `bench\_staging_runners_v2\DEPLOYED_gpu_host.json`, records it.)
WITHIN one model a results file holds
one setting, because the samples of a cell are pooled into one pass fraction: the runners
refuse a run that would write another label, or other card values, next to the rows a model
already has (`MIXED_LABELS`), and `aggregate.py` refuses a file that holds two (rule 0a
below). The comparison arm, `-Sampling protocol` (temperature 0.2 sent), goes to a results
file of its own.

The number of samples per cell is `-Samples`, else the `samples_per_cell` of the suite's tests
file, else three; budgets and contexts are the tests file's; rows go to
`results_v2_<suite>.jsonl`. One results file holds one sampling arm. Every row carries the
seed entry of the tests file it was generated from (`meta.tests_seed`; "Seeds" below). The
header of that script is the description of record, and `-DryRun` prints what a command would
do without touching anything.

## How scores are computed and presented: `aggregate.py`

    python aggregate.py --agentic-isolation docker      # or --agentic-trust: recorded verdicts, nothing executed
    python aggregate.py --suites coding,reasoning,text   # a table over fewer suites, said in the table
    python aggregate.py --compare "model A" "model B"

It reads the five results files, grades every row with the checker of its suite and prints the
table (markdown), writing `v2_table.json` and `v2_table.md` next to the results (`--out-dir`).
A table built with `--suites` over fewer than the five suites carries a `NOTE` line naming the
suites it leaves out (`suites_left_out` in the JSON): its `I`, places and leagues are not those
of the full table. The rules, as the code has them (the head of `aggregate.py` says the same in more words):

0. **Which rows.** A row is scored only when it says it belongs to the instance set of the
   tests file: its `meta.tests_seed` is the seed entry of that file - for a live set
   `live-<12 hex digits>`, a fingerprint of the set's content (agentic: its `meta.instance` is
   the fingerprint of the test, and a `meta.tests_seed` it carries is the seed entry too). A
   row of another set - the public one, or a live set of another season - is not scored, and
   neither is a row that holds an answer and records no set at all; the model is then unranked
   and the exit code is 1. A transport failure holds no answer and stays a failed sample; the
   notes under the table say for which model and suite samples hold no answer, and how many.
0a. **One arm per file, one sampler setting per model.** A results file that holds rows of two
   sampling arms is refused unless `--arm` names the one to score or `--split-arms` makes each
   a row of its own. A file in which one model has rows under two labels of the arm
   (`vendor_declared`, `engine_default`, `vendor_card`), or `vendor_card` rows generated with
   different card values, is refused whenever that arm is scored - with no switch, with
   `--arm` naming it, and with `--split-arms`: the message names the model and the settings,
   nothing is scored, exit code 2. With `--arm` naming another arm its rows are left out, like
   all rows of an arm that is not scored, and the note under the table says how many. Rows
   that say `vendor` or `unpinned` - those two words exactly, the arm's name before the labels
   existed - may stand next to `vendor_declared` or `engine_default` rows, as the runners
   allow, and next to nothing else. Any other word that is read as this arm (`unpinned: ...`,
   what a dry run prints in place of a label) is a setting of its own: a model that has it
   next to a label is refused.
1. **Cell.** The rows of one model and task are scored by the cell rule of `bench/scoring.py`:
   one row per sample index, and the cell score is the fraction `p` of the `k` samples that
   pass - an estimate of pass@1, never a best-of. A cell has no score, and is an error (the
   suite is then incomplete for the model, exit code 1), when it mixes rows with and without a
   sample index; when a sample index is not a whole number; when one of its rows is a damaged
   row (above); and, in the agentic suite, when a scored run has no verdict in the way that
   was asked for - with a replay a run without its files or with a truncated snapshot, with
   `--agentic-trust` a run without a recorded verdict. Such a cell is "not scored", never a
   failed sample. An annulled task is not graded, is in no count and no denominator, and is
   listed as annulled.
2. **Suite.** The suite score is the mean of `p` over the tasks, and exists only for a complete
   run: every task attempted, every cell scored, the same `k` in every cell. Otherwise the
   suite is shown as incomplete. Next to the score: `k`, the median output tokens per task and
   the median seconds per task (the median over the tasks of the per-task median over the
   samples), and for the agentic suite the median number of tool calls.
3. **Score.** `I`, the headline index, is the weighted sum of the suite scores with the
   weights coding 0.25, reasoning 0.25, text 0.20, long-context code 0.15, agentic 0.15
   (`DEFAULT_WEIGHTS`). They were fixed on 2026-12-08, before any row of Benchmark v2.0
   existed, at the recommendation of the fourth external review: at one fifth per suite the 12
   tasks of the two six-task suites carried 40% of `I`, and one of them moved `I` by 1/30
   where a coding task moved it by 1/150. Now the twelve carry 30%: a task of a six-task suite
   moves `I` by 1/40, a coding task by 1/120. The weights are a choice, not a finding. The
   index at equal weights (one fifth each) is printed next to `I` - the column "I at equal
   weights", `I_equal` in the JSON - as information; it decides nothing. The interval, the
   leagues and the two stages all use `I`. `--weights` changes the weights of `I`, and the
   table then says that they are not the headline weights; a table over fewer suites uses the
   weights of its suites scaled to sum to 1.
4. **Interval.** The 95% interval of `I` comes from a bootstrap stratified by suite that
   resamples tasks, each task carrying its own `p` in {0, 1/k, ..., 1}: 10 000 replicates,
   2.5% and 97.5% percentiles, kept inside [0, 1]. It narrows as `k` grows and never goes below
   the spread between tasks. Changed on 2026-12-11 after an external audit (1.2): the
   deviations of the tasks of a suite from the suite's mean are scaled by sqrt(n/(n-1)) before
   they are resampled (the plain bootstrap has (n-1)/n of the variance - 5/6 in a six-task
   suite), and the variance of a suite is never below the binomial variance of its pass rate,
   pbar(1-pbar)/(n k) with pbar = (passes + 1/2)/(n k + 1): a suite whose tasks all carry the
   same `p` (all 1, say) no longer gives an interval of width 0. On a grid of 17 simulated
   task populations (1000 runs each, measured with `score_interval` itself) the interval
   covers the population's pass rate in about 90% to 100% of runs (it fell to 58% near the
   ceiling before); the two lowest, 91.0% and 91.7%, are populations in which 90% or 80% of
   the tasks are always solved and the rest rarely - a six-task suite often holds none of the
   rest. A known limit.
5. **League.** Changed on 2026-12-11 after an external audit (1.1). The leaders of league 1
   are the ranked models with the highest `I` - all of them when two or more have the same
   `I`, so that no name decides. For every other ranked model the paired difference to each
   leader is computed over the tasks both have, with a 95% bootstrap interval and the p-value
   of a two-sided sign-flip permutation test over the tasks; the comparison least in favour of
   a separation (the largest p) stands for the model. The p-values of the comparisons made
   with the leaders are adjusted by Holm (the smallest of m multiplied by m, the next by m - 1,
   and so on, made non-decreasing). A model is separated from the leaders only when BOTH hold:
   the interval excludes 0 against every leader, and the adjusted p-value is below 0.05. Never
   on the interval alone: the percentile interval is too narrow when few tasks differ - four
   tasks that differ in the same direction already put it off 0, where the test gives
   p = 0.125, and five give p = 0.0625 (fourth external review, 3.3); such a model stays in the
   league, and the table says "not separated" next to its interval. A p-value that is missing
   separates nobody. League 1 is the leaders, every model not separated from them, and every
   model whose `I` is not below the lowest `I` among those: the league reaches down, so a model
   separated on its own stays in it when a model with a lower `I` is not separated (its row
   says so), and no model of league 2 has a higher `I` than a model of league 1. League 2 is
   built the same way from the models outside league 1, and so on. Two separate intervals are
   never compared. The p-value is exact - every sign pattern is counted - whenever that can be
   done: up to 30 tasks that differ, and beyond that whenever the differences are whole
   multiples of one unit, as they are for pass fractions and decimal weights. Only otherwise is
   it a Monte-Carlo estimate from 20 000 seeded sign patterns, and the table then marks it
   "Monte-Carlo".
   Why it changed: with one leader, raw p-values and no reaching down, a model with a lower
   `I` could stand in league 1 above a model with a higher `I` in league 2 (separation from the
   leader is not transitive); the name of one of two models with the same `I` chose the leader,
   and with it the league of a third model; and pools of models that do not differ at all were
   split into two or more leagues in 27% of simulated pools of 5 models, 62% of 10, 83% of 15
   and 93% of 20, because each comparison was made at 5% on its own and the leader is the
   luckiest model of the pool. The rule of 2026-12-11 still splits such pools in about 8%,
   12% to 17%, 17% to 18% and 18% (two runs of the simulation, 100 to 400 pools each):
   reduced, not removed - three to four times the 5% that comparisons fixed in advance would
   allow. That rest is a known limit: the leader is chosen by the same data, which Holm's
   adjustment does not cover; exact control asks for another procedure (a step-down max-T or a
   model confidence set), which is not used - whether to adopt one is an open decision.
6. **Two stages.** Every model takes `k = 3`. Every ranked model with `I >= I_leader - 0.05`,
   and every model of league 1 (since 2026-12-11, external audit 1.1: a model the data cannot
   tell from the leader stayed at `k = 3` below the margin while a model of league 2 inside it
   was given `k = 5`), whose cells hold fewer than 5 samples is listed as "needs k = 5" - all of
   them, by this rule, never a chosen few. `k` is read from the suites that are part of `I`: a
   suite with weight 0 (`--weights`) decides nothing here, and rows of such a suite generated
   under other limits are named in the flags and unrank nobody (since 2026-12-11, external
   audit 1.5). Models with different `k` are compared on pass fractions only;
   `k` is printed next to each model, and a model whose cells do not all hold the same `k` is
   flagged (inside one suite that is an unfinished run and the model is unranked; between
   suites it is ranked and flagged).
7. **Unranked.** A model has no `I`, no place and no league when a suite of the table is
   missing or incomplete for it (rows that were not scored under rule 0, and cells that are
   errors under rule 1, leave it incomplete), when its cells hold fewer than 3 samples, when
   its rows were generated under other limits than the suite's, or when it is named with
   `--unranked MODEL=REASON`. It is listed with the reason and with the suite scores it does
   have. "Other limits" means: a row names another token budget than its test's, or says its
   limits were overridden, or records a context (`meta.num_ctx`) smaller than its test's;
   agentic also: another tool-call limit, more tool calls used than the test allows, a run that
   records neither a tool-call limit nor the calls it used, and - since 2026-12-11 (external
   audit, 1.4) - a run of which the wrapper warned about the context (`meta.ctx_warning`, e.g. a
   model package that declares its own `num_ctx` and overrides the server's) or which records a
   context (`meta.model_num_ctx`, `meta.ctx_loaded`) below the test's. Since 2026-12-14 (the
   owner's decision) such an agentic context - `meta.model_num_ctx` or `meta.ctx_loaded` below
   the test's, with the wrapper's warning or without it - is other limits only when the run
   could have needed more than it had: a limit is not an error, and a model does not lose its
   place for a limit that changed nothing. A recorded `meta.num_ctx` below the test's stays
   other limits in every suite. The context a run had is the one the engine reported for the
   loaded model (`meta.ctx_loaded`), or `meta.model_num_ctx` when that is smaller; a run without
   a readable `meta.ctx_loaded` stays under other limits, since what a model package declares
   is not what was loaded (Ollama loads a model with at most its own largest context). The most
   one turn could have needed is the largest prompt the engine counted for one turn
   (`meta.peak_prompt_tokens`) plus the run's token budget, which is one budget for all turns
   (each request asks for what is left of it). The run stays under other limits, in the words
   above, unless all of these hold: that sum fits in its context; the engine gave its own
   output count for every turn (`meta.usage_estimated` recorded and false - the harness sets it
   when it estimated an output count, and such a response may carry no prompt count either);
   the engine did not cut the conversation (no `meta.ctx_truncated_suspect`, or one that is no
   cut by the decision of 2026-12-16 below); every request of
   the run came back and the run is no error row (`meta.ended_by` recorded and not
   `wall_clock_cut`, `http_error`, `isolation_error` or an ending the harness does not write);
   and the run's output (`eval_count`) is recorded and not above the budget. A row that does not
   record one of these stays under other limits. The sum bounds every turn only if every response carried its
   prompt count: a turn without one leaves no mark in the row (the wrapper records
   `meta.ctx_loaded` only for Ollama; in the case below each of the 156 turns carried it). A
   context below the test's that no run could have filled is said in the model's flags, with
   the largest prompt and the budget. The case it was decided for: a model whose largest
   context is 40 960 tokens, loaded with it although the server asks for 65 536; its largest
   prompt was 8 929 tokens, and 8 929 + 32 000 = 40 929 fit; the largest context one turn
   actually filled (prompt and output) was 12 122 tokens. A warning without a context below
   the test's (none recorded, or a package that declares a larger `num_ctx`) stays other
   limits, as before. A scored agentic run the
   engine's context cut (`meta.ctx_truncated_suspect`) is no measurement of the model: its cell
   is an error under rule 1, never a failed sample, and the model is incomplete until the run
   is made again. Since 2026-12-16 (the owner's decision, by the same base rule) that flag
   stands only if the request could have reached the window. The harness flags a run when the
   engine's prompt count fell between turns, or when it is far below the text that was sent
   (fewer than one token per 8 characters). On Ollama the second is what a cut looks like:
   Ollama cuts a conversation silently and reports the count after the cut, so its count
   cannot show whether a request reached the window. llama-server counts the whole prompt the
   model was given, the cached part too, and refuses a prompt longer than its context with an
   error instead of cutting it (`bench_v2.ps1` starts it with one slot and without
   `--context-shift`); there a count far below the text comes from the chat template, which
   renders less than was sent. A flagged run is no cut, and is scored like any other run, when
   all of these hold: the flag is of the second kind (a count that fell always stands); the
   row's `meta.engine` is `llama.cpp`; the context the server was started with
   (`meta.server_ctx`) is recorded and is a positive whole number, and so is `meta.num_ctx`
   when it is recorded - the smaller of the two is the context; and the bound above holds
   against that context: the largest prompt the engine counted plus the run's budget fits in
   it, `meta.usage_estimated` is recorded and false, `meta.ended_by` is recorded and is none of
   the endings named above, and `eval_count` is recorded and not above the budget. Otherwise
   the flag stands, in the words above. A counted run is said in the model's flags, with the
   context, the largest prompt and the budget (`agentic_cut_counted` in `aggregate.py`). The
   case it was decided for: the one model of the main run served by llama.cpp, started with a
   context of 65 536; 6 of its 12 agentic runs so far were flagged for a prompt count far
   below the text (its chat template leaves out the prose of an assistant turn that calls a
   tool); the largest prompt of those six was 9 113 tokens, and 9 113 + 32 000 = 41 113 fit in
   65 536. Every v2.0 row on the workstation on 2026-12-11 (the pilot and the main run
   so far) records the context of its test, and none carries a warning or a cut; the rows of
   the two cases above were made later. These counts are read as whole numbers whether a row carries
   them as numbers or as text. A
   recorded token budget that is not a positive whole number (`-1`, `0`, `"64k"`) does not
   get as far as this rule: the row is a damaged row for every checker (above), its cell is
   an error under rule 1 and the model is incomplete in that suite. A row that names no token
   budget is not such a row: every checker holds it to the budget of its test, so a run that
   spent it is an unfinished generation - a failed sample of a ranked model - in the suite's
   own checker and here alike.
   `aggregate.py` does not read `bench/models_meta.json`: an `"unranked": true` entry in the
   `run_conditions` of that file - the registry of the published tables, keyed by their model
   names - has no effect on this table. A model is taken out of the v2.0 ranking with
   `--unranked MODEL=REASON`, and the table prints the reason.
8. **Deterministic.** The resampling uses the fixed seed 20261207 (`RESAMPLING_SEED`), combined
   with the names of the model(s) and suites concerned, so a model's interval does not depend
   on which other models are in the files. The same input gives the same output files.
9. **Cache.** `--cache FILE` keeps verdicts between runs. One is reused only for the same row,
   the same code (the source files loaded from the benchmark folder, from `bench/v2` and from
   the folder above it, the tests files, the interpreter's version) and the same way of
   grading: the verdicts an `--agentic-trust` run stored are not the verdicts of a replay, and
   are never shown as such. Since 2026-12-11 (external audit, 1.7) the tests files of `--study`
   are part of that code too, and so are `response_norm.py` and `scoring.py` when
   `LLM_BENCH_DIR` points to another folder.

`selftest_aggregate_v2.py` checks all of this on constructed results with known answers, on the
five real checkers with the public sets, and on the only multi-sample rows that exist: the
sampling study of 2026-12-05 (`python aggregate.py --study` - published-table tasks and
graders, every sampling arm as a model).

## The gate before the pool: `pilot_check.py`

Three models go through the suites first. `python pilot_check.py` reads their results and ends
with one line per suite, `OK` or `NOT OK` with every reason (a `--suites` that names no suite,
such as `--suites ,`, is an error with exit code 2 since 2026-12-11 - before it was exit code 0
with no verdict; external audit 1.7):

- **ceiling** - the best pilot model scores above 95%; **floor** - a pilot model scores 0%;
- **budget** - the rule is that the 95th percentile of the output length of honest answers is
  at most 70% of the token budget, in other words that at most 5% of the honest answers are
  longer than 70% of the budget. An honest answer is a finished answer, or a generation that
  ran into the budget without looking like a loop; the second kind counts as longer than 70%,
  so a budget that cuts honest answers cannot pass by leaving them out. The verdict is read
  from counts with their uncertainty, not from a percentile of a handful of numbers (of six
  or of eighteen numbers the 95th percentile is the largest, so one honest answer at the
  budget used to fail a six-task suite - fourth external review, 3.6). Of the `n` honest
  answers of all pilot models of the suite `y` are longer than 70% of the budget, `x` of them
  cut at it, and each count gives an exact binomial bound on the share behind it, at 90%
  confidence on each side. **Too tight**: the data show a share above 5% - for all pilot
  models pooled, or for one model alone. **Within the rule**: the pooled data show a share of
  at most 5%; that takes 45 honest answers when none is long, 77 with one, 105 with two.
  **Undecided - too few answers**: neither is shown; the suite is `NOT OK`, the reason says
  how many answers would decide, and the remedy is more samples, not another budget.
  The report prints the counts and the bounds behind each of the three. Each of these tests
  is made at 90% by itself; the verdict as a whole is not. "Too tight" is asked of every
  pilot model and of all pooled, and any of the answers decides: when the share is exactly 5%
  for every model, the gate says "too tight" in 15% to 26% of pilots of the planned size
  (three models, 18 to 30 answers each), where a single test stays below 10% - a false alarm
  on a suite at the edge of the rule, never a hidden problem. "Within" is asked once and
  keeps its level: a suite whose share is 10% passes in fewer than 0.4% of such pilots.
  "Undecided" is the usual verdict of a pilot this small, also for a suite well inside the
  rule: with a share of 2% it says "within" in 26% to 50% of such pilots and "undecided" in
  50% to 71%. Not judged, and so a reason too: a model without an honest answer, or finished
  answers that carry no token count. The bounds err to the careful side when the chances of
  the answers differ (Hoeffding 1956) from a count of n x 5% + 1 up; the one count the bound
  calls "too tight" below that, 1 long answer of 2, is "undecided" (since 2026-12-11, external
  audit 1.7);
- **length** - the engine stopped a generation with `length` before the budget was spent;
- **stops** - generations that were cut by the wall clock of the agentic harness or aborted by
  the engine are more than 10% of the suite's generations, or there are 2 or more of them in
  a suite of 6 tasks or fewer (`longctx_code` and `agentic`); the reason names the models
  and the tasks. An agentic run that ended at its time limit between two turns
  (`meta.ended_by` is `wall_clock`) is counted with them, under the name `time_limit`. A
  plain threshold, agreed with the external auditor on 2026-12-09;
- **context** - the prompt tokens the engine counted plus the budget exceed the context of the
  test (rows carry the engine's count in `meta.prompt_tokens`), or an agentic run is flagged
  as cut by the engine and the flag stands (rule 7: since 2026-12-16 a flagged run of
  llama.cpp that could not have reached the window is no cut and no reason here), or - since
  2026-12-11 (external audit, 1.4) - the largest prompt of a
  turn of an agentic run (`meta.peak_prompt_tokens`) is above the context of the test: the
  run had a larger context than the suite's. Not measured, and so a reason too: a task for which no row of any
  pilot model carries the engine's count; a pilot model without a count of its own for a task
  on which it has a finished answer, or for a prompt of 10 000 tokens or more (a prompt is
  not the same number of tokens for every model); an agentic run that finished and records
  no engine prompt count;
- **calls** - agentic, read from the tool calls that passing runs used: with 20 passing runs
  or more, their 95th percentile exceeds 70% of the limit; with fewer than 20, the largest
  value exceeds 85% of the limit or the median exceeds 50%. (The 95th percentile of so few
  values is their largest, so that one passing run above 70% used to be a reason; the two
  thresholds were agreed with the external auditor on 2026-12-09.) With fewer than 20 the
  report prints every value. Not judged, and so a reason too: no pilot run passed, or a
  passing run records no tool calls;
- **incomplete** - a pilot model has no complete run of the suite, has rows generated under
  other limits, or has generations that hold no answer because the stand failed (a transport
  failure or the time limit of a request - the same runner command generates those samples
  again); fewer than three models were piloted; the results file is missing or holds no row
  of the sampling arm that was asked for.

A rule whose evidence is missing is never passed in silence: the suite is then `NOT OK` and the
reason says what the rows do not carry (or the tests file: a task for which it names no token
budget or no context is "not judged"). An empty reply of a call that did return is different:
it is the model's answer, a failed sample, shown per model and not a reason - no runner command
generates it again.

It also prints, per suite, which checker gave the verdicts - for the agentic suite whether they
are the ones the harness recorded (`--agentic-trust`) or a replay, and where the replay ran -
and, per model, the share of unfinished generations by kind and how many of those cut at the
budget look like a loop. A loop is looked for in the text a row holds (the same lines over
and over) - the engine's reasoning field, and since 2026-12-11 (external audit, 1.3) also the
tail of it a row keeps in `meta.thinking_tail` and the tail of the last generation of an
agentic run in `meta.last_generation_tail`, where the runners write them, then the response.
Each part is judged on its own: the end of the generation (the last part long enough to judge
- 20 lines or 2000 characters; before a short response such as "42", the reasoning) must look
like a loop by itself, and the parts joined must too - or, as before 2026-12-11, the reasoning
field and the response without the meta tails (so a response that loops after a long reasoning
tail is still a loop; integration of the fixes, 2026-12-12). A reasoning that drafts the answer and a
response that copies the draft look like one text said twice when joined, though neither
repeats itself; that is no loop. A llama.cpp row that keeps the reasoning glued in front of
the answer in one response (`meta.answer_field` `reasoning_content+content`) cannot be split,
a known limit. For an agentic run, a loop is also looked for in the list of tool calls its
row carries (`meta.calls`):
at least 6 of the last 8 calls of the run repeat calls it had already made since it last
changed a file, one of them for at least the third time (of a run with 6 or 7 calls: three
quarters of them; a run with fewer calls is never a loop; and a run that read its files a
second time is not yet in a circle and counts against the budget). A successful `read_file`
or `list_files` whose entry records no path (the harness records the argument `path`, not its
aliases `file`, `filename`, `directory`) is a new call every time: six reads of six files
through an alias are not one file read six times (since 2026-12-11, external audit 1.3). A
loop the gate does not see counts as an honest answer the budget cut - it can make a budget
look too tight, never pass one. An agentic row does not hold the
conversation, so a loop inside one long generation is not seen there; such a run counts as an
honest answer the budget cut. The token budgets (32 000 / 48 000 / 16 000 / 16 000 / 32 000)
are not calibrated until this check has run on real rows.

A generation that ended for another reason than the token budget or the engine's `length` -
an engine abort, the wall clock of the agentic harness - is counted per model and is in no
count of the budget rule. The rule **stops** says how many of them a suite may hold: at most
10% of its generations, and fewer than 2 in a suite of 6 tasks or fewer. Where a suite holds
some and keeps to that, the last block of the report says so in a `NOTE` line under the
suite, with their number. (Until 2026-12-09 no rule judged them, and a suite in which a
third of the generations ended that way was `OK`.)

The same rule counts an agentic run whose time limit passed between two turns. The harness
ends a run in two ways when its wall clock runs out: it cuts the generation that is being
written (`wall_clock_cut`, an unfinished generation of the kind `wall_clock`), or, when the
limit passes between two turns, it ends the loop before the next request (`meta.ended_by`
is `wall_clock`). In the second case every generation finished and the run is graded on its
files, so it has no kind of unfinished generation; a wall clock that is too short for the
machine produces both. The gate lists such a run as `time_limit`, with its model and task,
in the reason and in the `NOTE` line, and prints their number per model; the run stays in
the counts of the budget rule and of the rule on tool calls, because its generations
finished. (As first written on 2026-12-09 the rule read the kinds of unfinished generation
only, and a pilot in which every agentic run ended at its time limit between two turns was
`OK`; an independent check of the same day found that.)

Where the gate sees the other endings the harness records in `meta.ended_by`:
`final_answer` and `empty_turn` - the model ended the run itself; not a stop, the run is
graded on its files. `tool_call_limit` - a limit of the task, not of the stand: the rule
**calls** reads the calls of passing runs against it, and the report prints how many runs
were at the limit. `token_budget` - the rule **budget**; `length_cut` - the rule
**length**; `engine_abort` and `wall_clock_cut` - the rule **stops**, as generations
aborted by the engine or cut by the wall clock. `http_error` - which includes a time limit
that passed before the first response - and `isolation_error` are stand failures: the
harness writes such a run to its errors file, so that the sample is missing from the
results file, or - where it is told to keep failures inline - into the results file as a
row without an answer. The rule **incomplete** is about both: a missing task, a cell with
fewer samples than the others, a generation that holds no answer.

## Seeds: what is public and what is not

Every suite is generated from a seed: `gen.py` rebuilds an instance set byte for byte, and
another seed gives another instance of the same task families. There are two seeds.

| | public demonstration set | live set |
|---|---|---|
| seed | 20261205, written in every `gen.py` | one integer in `bench/v2/seed_live.txt`, one file for all five suites |
| built by | `python gen.py --public` | `python gen.py --live` |
| files | `tests_public.json`, `ref_public/` (coding also `wrong_public/`, `accept_public/`) | `tests.json`, `ref/` (coding also `wrong/`, `accept/`) |
| how a tests file names its set | `"set": "public", "seed": 20261205`, `"instance_set": "<12 hex digits>"` | `"set": "live", "seed": "live-<12 hex digits>"`, `"instance_set": "<the same 12 digits>"` - the word `live` and a fingerprint, never the number |
| what it is for | reading the tasks, checking the generator, the reference answers and the checker, trying a model | the published table |

**The fingerprint.** `instance_set` is 12 hex digits of a hash over the tests of the file (the
same formula in all five `gen.py`; `selftest_aggregate_v2.py` recomputes it for the ten tests
files). It names a set by its CONTENT, not by its seed: nothing about the live seed can be read
from it, and a live set that is generated again from another seed - a new season - gets
another one. The seed entry of a live set is the word `live` with that fingerprint, and the
seed entry is what every runner copies into every row as `meta.tests_seed` (the agentic
harness too; its rows also carry the fingerprint of the one task they were given,
`meta.instance`). So a row says which set it belongs to: the public one (`20261205`), or one
particular live set.

**What may leave the workstation, and what may not.**

| | where it may go |
|---|---|
| the generators, checkers, selftests, READMEs, the agentic harness (`agentic/harness.py`), the public seed, `tests_public.json`, `ref_public/` (coding also `wrong_public/`, `accept_public/`) | anywhere: this is the open part. Anyone can rebuild `tests_public.json`, inspect it and run a model on it; `aggregate.py --public` scores such rows. (To the GPU machine, of all this, only the harness is copied: the rule of that copy - `DEPLOY.md`, section 1 - keeps the rest on the workstation, where grading is done. That is a rule about one copy, not a secrecy of these files) |
| the live `tests.json` of each suite | to the GPU machine, because the runs need them - the agentic harness, a program that holds no task, goes there with them - and nowhere else until the season is rotated. Since 2026-12-14, by the owner's decision, also to a second GPU machine of his, on which the coding suite of the main run goes on while a card of the first one is lost; the same rules hold there (the rows come back to the workstation and are not published) |
| `seed_live.txt`; `ref/` of every suite; coding's `wrong/` and `accept/`; anything else that holds expected answers of the live set | never leave the workstation. The GPU machine does not need them: the runners read `tests.json` only (the agentic harness runs the hidden tests that file itself carries), and the five checkers and `aggregate.py` run on the workstation |
| the result rows of live runs (`results_v2_*.jsonl`) and the transcripts of the agentic suite | come back from the GPU machine to the workstation and are not published until the season is rotated: a row carries a model's answer to a live task - an agentic row the files of the live repository it changed - and the task can be read from it |
| the table (`v2_table.md` / `.json`: scores, intervals, leagues, cost) | published: since 2026-12-13 on the tab «Benchmark 26.12» of the page. Before a copy, `publish_gate.py` compares the text of that tab with the live sets and with the rows and transcripts of the run (the folders the variable `BENCH_V2_SOURCES` names) and refuses a tab that shares a run of text with them |

A live `tests.json` that sits on the GPU machine holds the hidden cases and expected values of
its tasks, as every tests file of this benchmark does; that is why it goes there - to the GPU machines of the run - and nowhere
else. Nothing in this folder copies or publishes anything; whoever copies files to the GPU
machine or builds a page applies this table (`bench\_staging_runners_v2\DEPLOY.md` is the
description of the copy).

**What the seed protects, stated plainly.** The public set is open, with a reference answer
for every task; what a model cannot have seen is the live set. The two must therefore not
overlap, whatever seed a season draws. Since 2026-12-08 that is a property of the five
generators. Before, it was a count read off one pair of sets ("nine coding prompts do not
depend on the seed", "one agentic opening message reads the same in both sets"), and the
next live seed made the count false (fourth external review, 3.1).

*The guarantee, by construction.* For every seed other than the public one, no task of a
generated set has, word for word, the prompt it has in the public set. Each `gen.py` builds
the public instance of every task in memory, draws a task again until its prompt differs -
from a further random stream of the same seed, so that a set is still a function of its seed
alone -, and stops with an error that names the task when no draw differs. Each also refuses
a live seed file that holds the public seed. Three suites ask more of a task than another
prompt:

- coding (`coding/gen.py`, `draw_task`): its hidden cases and its rules are not those of the
  public instance either, and the reference answer of the public instance does not pass its
  hidden cases. The rules are what the task module declares as the seeded choices that change
  what a correct answer has to do, names and notation apart; the answer is run by the
  generator against every instance it draws (since 2026-12-09: until then that the public
  answer fails was measured, and a rehearsed rotation drew an instance it passed);
- long-context code (`longctx_code/gen.py`, `draw_task`): no answer of the public instance
  passes it - the expected value of a trace question is not the public one, and neither
  reference answer of the public code task passes its hidden cases;
- agentic (`agentic/gen.py`, `instantiate`): its reference answer is not the public one with
  the seeded names exchanged, no single file of it is the public file of the same place with
  the names exchanged (since 2026-12-09; one listed exception, `formats/__init__.py` of
  `ag04`, `gen.ONE_TEXT_FILES`), and no set is written on which a public reference answer,
  names exchanged, passes a hidden battery.

In reasoning and text (`gen.build`) the guarantee is the prompt. A task family whose prompt
had one wording for every seed could not meet it. A generator builds such a family only when
a constant names it as an exception, and those constants are empty in all five generators
(`SAME_PROMPT_EXCEPTIONS` and `SAME_ANSWER_EXCEPTIONS` in coding, `SAME_PROMPT_AS_PUBLIC_ALLOWED`
in reasoning and text, `SAME_AS_PUBLIC_ALLOWED` in long-context code, `PROMPT_MAY_EQUAL_PUBLIC`
in agentic): no task family is exempt. A family is listed there only with its reason written
in the README of its suite; the suite's selftest requires that reason and leaves a listed
family out of its checks of the guarantee, and of nothing else. `selftest_aggregate_v2.py`
reads the constants from the five sources and compares the prompts of the ten tests files -
a listed family apart, which this paragraph then has to name -; each suite's selftest checks
its own generator on seeds that are constants of that selftest.

*The width, measured.* On 2026-12-08 the sets of the same 24 seeds, 910000 + 7919*k for
k = 0 to 23, were built in every suite and held against the public set (in coding once more
on 2026-12-09, after its generator and one task family were changed, and again that day
with the regular command `python -B selftest.py --width 24`: the same numbers). The
tables are in
the READMEs of the suites: coding, "Seeds: a public set and a live set"; reasoning, text and
long-context code, "What the live seed protects"; agentic, "Seeds: the public set and the
live set". Different prompt texts per task among the 24 sets: 24 for every task of reasoning,
text and long-context code; at least 19 for every coding task, and 24 for 27 of the 30; 19
to 24 opening messages for the six agentic tasks. Sets of the 24 in which the reference
answer of the public instance passes: none, for every task of coding, text, long-context
code and agentic. In reasoning it passes on 30 of the 672 task-seeds, 16 of them on the four
tasks whose answer is one of a few labels: such an answer repeats by chance, and no seed
prevents that. These are measurements on named seeds. They are not statements about the
present live seed, and no sentence of this file is one.

*What the seed does not protect.* The task FAMILIES are public: the generators hold every
rule a seed can draw, and the public set shows one instance of every family with a correct
answer. A new seed gives another choice among those rules, not a new task, and a model
trained on many instances learns the families. Some families have few sets of rules - in
coding from eight (`coding/README.md`, "What the seed does not protect"). A set is kept apart
from the PUBLIC set and from nothing else: no generator knows the sets of former seasons, and
in the agentic suite 44 of the 276 pairs of those 24 seeds drew the same answer, names apart,
for at least one task, so that the answer to one fits the other (`agentic/README.md`, "What a
seed does not guarantee"). And in reasoning and text it is the prompt the generator keeps
apart; that the public answer fails there is measured, not enforced.

How the files keep to this: no generator prints the live seed or writes it into a file it
produces (each says so at its head); rows carry the seed entry, which holds the word and the
fingerprint, not the number. `selftest_aggregate_v2.py` checks that the number in
`seed_live.txt` has the 15 digits or more that a generator draws and occurs, as a whole
number, in no other file under `bench/v2`.

**One disclosure, on record.** The table above is the rule; this is what happened. On
2026-12-06 a shell command of an agent session that worked on this benchmark
printed the content of `seed_live.txt` once. The value of the live seed is therefore in one
session transcript on the workstation, outside the benchmark folder, and it was part of that
session's request to the model API: the value has left the workstation that once. The file
itself was not changed. Scans of 2026-12-07 found the value in no other file of the benchmark
folder. Because of this the season was rotated on 2026-12-07, before any v2.0 row existed:
the printed seed was retired, `gen.py --live` drew a new one and rebuilt the five live sets
(every fingerprint changed). The retired seed was used for no run, so there is nothing to
publish with it. The rotation was made by a script that reports fingerprints only and checks
that neither the generators' output nor any file of this folder holds the new value; the
present seed has been printed nowhere.

**What that rotation showed, and a record that was false.** Until 2026-12-08 the paragraph
above ended with the words that the six selftests had been run again after the rotation. That
was written before the runs had ended, and two of the six failed on the new sets:
`selftest_aggregate_v2.py` and `coding/selftest.py`, and with them `bench\selftest_aggregate.py`
(fourth external review, 3.1). The failing checks held statements that had been read off one
pair of sets and written down as properties of the generators - which coding prompts do not
depend on the seed, that one agentic opening message reads the same in both sets, the size
range of the large long-context prompts. The new seed made each of them false. On 2026-12-08
the five generators were changed so that what replaces those statements holds for every seed
("What the seed protects", above), and the sets of all five suites were generated again,
the live ones from the seed of 2026-12-07 (`seed_live.txt` still carries that day's date). The
sets of coding, agentic and reasoning changed and carry new fingerprints (in reasoning one
descriptive field of two tasks; no prompt and no answer); those of text and long-context
code came out byte for byte as they were. On 2026-12-09 a further pass closed what the
reviews of that work had left open: one reading of a number that is no count of tokens in the
five checkers, further spellings of an approximation in the reasoning and text checkers, the
selftests' handling of a task family named as an exception, and the place of the coding
generator's work folder. No set was generated again in it. A final check of the same day - a
rotation rehearsed on a copy of the benchmark folder, and a critic who went through the
review item by item - left a dozen points, and a last pass closed them: the coding
generator runs the public reference answers against every instance it draws, and one coding
task family (`c07`) got a hidden case for every pair of its rules that could be confused;
further spellings of an approximation in the reasoning and text checkers; one more reading
of a recorded budget in the agentic harness, which no verdict depended on; and the places
of `RUN_PLAN.md` that had retold the receipt of the copy to the GPU machine. In that pass
the two coding sets were generated again, each from the seed it had, and carry new
fingerprints; only `c07` differs in them. The other eight tests files are those of
2026-12-08, byte for byte. The external auditor's report on that state, of the same day,
was followed by one more pass, which changed checkers, the gate and documents and no
generator and no set: a token count below zero is a damaged row in the five checkers; the
agentic harness no longer hands a row with a damaged token count to its checker and to
`aggregate.py` with an estimated count in its place; the gate got its rules on wall-clock
cuts and engine aborts and on the tool calls of few passing runs ("The gate before the
pool"); and the coding selftest now checks by exhaustion that the fixed hidden cases of
`c07` tell all 48 of its rule sets apart. An independent check of that pass left two points
in this folder, and a short pass of the same morning closed them: the gate's rule on stops
also counts an agentic run that ended at its time limit between two turns ("The gate before
the pool"), and the first sentence of "Rotating the season" now says itself what is
published at a rotation. That short pass changed `pilot_check.py`,
`selftest_aggregate_v2.py`, this file and `RUN_PLAN.md`, and no checker, no generator and
no set. Another pass of that morning gave the coding selftest a mode for the width check
over the 24 fixed seeds (`--width`; `RUN_PLAN.md`, section 8, point 17) and changed no
generator and no set either. The last pass of that morning wrote the auditor's answers on
that state into the documents - what a rotation publishes ("Rotating the season"), the rule
on vendor cards ("How a run is made") and two open points that stay open - in this file,
`RUN_PLAN.md`, `bench\METHODOLOGY.md`, `agentic\README.md` (a sentence of "Unfinished
generations" and the sentences on rotation in its section on seeds) and the one check of
`selftest_aggregate_v2.py` that holds the documents to what a rotation publishes; no other
program, no generator and no set changed. On 2026-12-09, after that work, the six
selftests of this folder (`reasoning`, `text`, `longctx_code`, `coding`, `agentic` and
`selftest_aggregate_v2.py`) and `bench\selftest_aggregate.py` were run on the files as they
are, and each ended with exit code 0: four of the suites before the three later passes,
which changed nothing a check of those four reads (of `agentic\README.md` the agentic
selftest reads only the lines of the section on seeds that name a task family excused from
the redraw; there is none, and the last pass wrote none); the coding selftest once more
after the pass that gave it the mode `--width`; and the other two after all three
(`RUN_PLAN.md`, section 6, condition 9). One more pass of that morning brought the last
sentences that still said to publish the old seed at a rotation to "Rotating the season" - in
`reasoning\README.md`, `text\README.md` and the head comments of the generators of `agentic`,
`reasoning` and `text`, in no line of code - and two sentences of `agentic\README.md` on the
label `vendor_card`; after it the selftests of `reasoning`, `text` and `agentic`,
`selftest_aggregate_v2.py` and `bench\selftest_aggregate.py` were run once more on the files
as they are, and each ended with exit code 0 (the same condition has the times).

**Rows of another set are refused everywhere.** The two sets share their task ids, so a row
graded against the wrong tests file would get a verdict that means nothing. `aggregate.py` and
`pilot_check.py` do not score a row whose `meta.tests_seed` (agentic: `meta.instance`, and
`meta.tests_seed` where the row has one) is not that of the tests file they were given, nor a
row that holds an answer and carries no such field: the model is unranked (`pilot_check.py`:
the suite is `NOT OK`) and the exit code is 1. The suites' own command lines refuse such rows
too, each saying how many: the coding, long-context, reasoning and text checkers refuse a
results file that holds rows stamped with another set as a whole - nothing is scored, exit
code 1 - and grade rows without a stamp as they stand; the agentic checker gives a row of
another set no verdict, shows its cell as an error and ends with exit code 3.
`selftest_aggregate_v2.py` compares this paragraph with those five files.

Rotating the season, as it is done today: publish the old live `tests.json` of the five
suites and the rows, and nothing else of the old season - no reference answer of any family
(the old `ref/` folders stay on the workstation, and with them coding's `wrong/` and
`accept/`); do NOT publish the old `seed_live.txt`, because the generator rebuilds every
reference answer from it; move that file out of the benchmark folder and keep it on the
workstation; run `python gen.py --live` in `agentic`, `reasoning` or `text` first (each of
them draws a fresh seed when the file is missing and never overwrites one), then in `coding`
and `longctx_code` (which only read the file). This holds until the generators take a list of
retired seeds ("What a rotation does not do", below); the five narrow families (`c01`, `c12`,
`c25` and `c26` of coding, `ag06` of agentic) were widened to at least 12 sets of rules on
2026-12-09. The kept seed is what that list will name; once it is built, a rotation publishes
everything of the old season, the reference answers and the seed included.
The new live sets carry new fingerprints, so the old rows are refused against them by every
program named above; they are moved out of `results_v2_<suite>.jsonl` with the season. Scores
of two seasons are measured on different instances and are not comparable cell by cell.

After a rotation the six selftests of this folder and `bench\selftest_aggregate.py` are run,
and each has to end with exit code 0 WITHOUT any file being edited: no check and no sentence
is meant to be true of one live seed only. That was tried on 2026-12-08 with other seeds in
the place of the live one, by the engineer of each suite on copies of the suite, and on
2026-12-09 on copies of the whole benchmark folder: three scratch seasons in a rehearsal, and
a fourth after the last change to a generator that day, with the generators as they are.
Each time the seven selftests ended with exit code 0 and no file was edited (the
checks that read the result rows of the published tables do not run in such a copy, which
holds no rows). The checkers and the selftests were changed once more after that fourth
rehearsal, by the pass that followed the auditor's report of 2026-12-09 and by the short
pass after it - in nothing that reads a seed -, and no rotation has been rehearsed with
them as they are. After a rotation
`selftest_aggregate_v2.py` also prints, in a NOTE, which
tests files the GPU machine does not hold yet (`RUN_PLAN.md`, section 6, condition 6). A
selftest that fails after a rotation has found a statement of that kind, as on 2026-12-07;
the new set is not used until the statement is found and corrected. (One thing a selftest does ask
of the seed itself: the 15 digits or more of a drawn seed, above. A seed typed by hand has
to be that long.) What the generators print on the way names task ids and counts and nothing
of the seed: which tasks were drawn again to keep them apart from the public instance.

Green selftests used not to be the whole acceptance of a rotation. Until 2026-12-09 the
coding selftest printed, as a note, how many reference answers of the public set passed the
new live set, and a rehearsal of that day drew a season in which one did (`c07_crowd_step`)
while all seven selftests ended with exit code 0. Since then the coding generator runs
those answers against every instance it draws and draws again when one passes, as the
generators of long-context code and agentic do, and the coding selftest grades them against
the new live set once more - as a check. What the operator does when a selftest fails after
a rotation, whichever it is: the new sets are not copied to the GPU machine and not run;
the failure is reported with the task and the check it names; the cause is corrected in
the generator, the task module or the document - never by editing a set -; then the live
sets are generated again, from the same seed while no row has been generated from it, and
all the selftests are run again.

What a rotation does not do: it keeps the new season apart from the public set and from
nothing else. The old live set is open once it is published, and no generator excludes
its instances from the new one. In the agentic suite a task of the new season can have the
rules the old season drew for it, and a published old reference answer then fits it once
the package name is exchanged (`agentic/README.md`, "What a rotation does not do"); coding
families with few sets of rules can draw a retired season's rules again in the same way. And
an old live set is rebuilt from its published seed only by the generators and task
definitions of its own season: a seed names its instances for one state of the generator.

Decided with the external auditor on 2026-12-09: the generators are to take a list of
retired seeds and keep a new set apart from the sets of those seeds as they keep it apart
from the public one, and the five narrow families - `c01`, `c12`, `c25` and `c26` of coding
and `ag06` of agentic - are to be widened to at least 12 sets of rules. The five families
were widened the same day (`coding/README.md`, `agentic/README.md`). The list of retired
seeds is not built (`RUN_PLAN.md`, section 8, point 16). Until it is built, a rotation publishes no
reference answer, of any family, and not the old `seed_live.txt`: the generator rebuilds
every reference answer from the seed, so a published seed would publish them all. "Rotating
the season", above, is written for that state: the old `tests.json` files and the rows are
published, the reference answers and the seed are kept. After the list is built a rotation
publishes everything, the seed included.

## Files of this folder

| file | what it is |
|---|---|
| `coding/`, `reasoning/`, `text/`, `longctx_code/`, `agentic/` | the five suites |
| `seed_live.txt` | the live seed; not to be published before the season is rotated, and at a rotation only once the generators take a list of retired seeds (the five narrow task families were widened on 2026-12-09; "Rotating the season") |
| `aggregate.py` | the table: scores, intervals, leagues, the stage-two list |
| `pilot_check.py` | the calibration gate between the pilot and the pool |
| `raise_limits.py` | raised limits: the plan of a raised run and the merge of its rows ("Raised limits") |
| `selftest_aggregate_v2.py` | `python -B selftest_aggregate_v2.py` - selftest of the three programs above (`--no-study`, `--no-real` leave out the slow parts) |
| `RUN_PLAN.md` | the plan of the first run, for the owner of the GPU machine to approve |
| `README.md` | this file |

## What does not exist yet

- A calibration on the pool. The difficulty ladders, the token budgets and the tool-call
  limit are designs; the pilot of 2026-12-09 measured them on three models only, and its
  gate said NOT OK for every suite (the head of this file). The main run of the pool is
  paused before its end.
- The weights of `I` (fixed on 2026-12-08) and the stage-two margin of 0.05 are choices made
  before any data.
- The two six-task suites are small: one task of them moves `I` three times as far as a
  coding task, and their part of the pilot gate needs three samples per cell before it can
  say "within the rule" (with one sample it can only say "too tight" or "undecided").
  Growing `longctx_code` and `agentic` to 10 to 12 tasks is an open point for season 2.
- The table is markdown and JSON. Nothing puts it on the published page.
- The table has no speed column measured under fixed conditions: `bench\bench_speed.ps1`
  writes such measurements to `results_speed.jsonl`, and nothing in this folder reads them.
  That is an open point, left open on purpose on 2026-12-08: the script had never measured a
  model, so no row of that file existed to build a reader on. Decided with the external
  auditor on 2026-12-09: it stays open until the first real measurements on the GPU machine,
  and the reader is written after them (`RUN_PLAN.md`, section 8, point 11). The first
  measurements were made in the pilot of 2026-12-09 (27 rows, three models); the reader is
  not written yet. What the table
  prints is the median output tokens and seconds per task of the quality runs.
- Two rules of `pilot_check.py` are plain thresholds, not counts with bounds like its budget
  rule: the one on tool calls and the one on stops - generations cut by the wall clock or
  aborted by the engine, and agentic runs that ended at their time limit between two turns
  (see "The gate before the pool"). Their numbers - 70%, 85% and 50% of the call
  limit; 10% of a suite's generations, 2 in a small suite - were agreed with the external
  auditor on 2026-12-09 and have been tried on one real run only, the pilot of that day.
- The level of the budget rule's tests on one model alone is open: each is made at 90%, which
  lets the gate as a whole say "too tight" more often than one test does.
- Of two things decided with the external auditor on 2026-12-09 one is not built (`RUN_PLAN.md`,
  section 8, points 15 and 16): the five narrow task families were widened that day, and no
  generator takes a list of retired seeds. Until one does, a rotation publishes the old
  `tests.json` files and the rows only ("Rotating the season"). The third, a mode of the
  coding selftest for the width check over the 24 fixed seeds, was built that day:
  `python -B selftest.py --width 24` in `bench\v2\coding`.
- The loop heuristics of the gate (on the text, and on the tool calls of an agentic run) have
  been tried on one real run only, the pilot of 2026-12-09.
- `aggregate.py --agentic-isolation docker` has not been run: on 2026-12-13 the workstation's
  Docker daemon runs, but it does not hold the image `python:3.12-slim` (getting it is a download,
  which waits for the owner's word). The table of the page is built with `--agentic-trust` until
  then, and the tab says so. `--agentic-isolation none` and `--agentic-trust` are
  exercised by the selftest.
- By 2026-12-08 the agentic harness had started no real container on any machine
  (`agentic/README.md`, "Isolation"). Installing Docker on the GPU machine is the
  coordinator's task by the owner's decision of 2026-12-07. State on 2026-12-08, as the coordinator reported it: prepared, not
  installed - the Windows features it needs are enabled and wait for a restart of the machine,
  and the installer is downloaded; the installation follows that restart, which is the owner's
  action. The agentic suite does not run there before it is done (`RUN_PLAN.md`, section 6,
  condition 4). Docker was installed there on 2026-12-09, and the agentic rows of the pilot
  of that day were made in containers: all 53 record `docker` as their isolation.
- Three vendor cards were entered on 2026-12-08, for the pool models Darwin-27B-RSI,
  Qwen-AgentWorld-35B-A3B and Muse-Glimmer-30B, and a fourth entry on 2026-12-09, for
  Inkling-2-Mini: its card does not mention sampling parameters at all, and the entry holds
  the one value that the `generation_config.json` of its author's repository states
  (`bench\vendor_cards.json` is the list, and its head states the rule: such a file is used
  only when the author's README does not mention sampling parameters at all, and a README
  that gives ranges or only the conditions of the author's own evaluations gives no entry;
  `bench\_staging_runners_v2\DEPLOY.md`, section 7, gives the addresses of the cards and what
  was read and not entered - no entry for Suri-Qwen3.8-27B-Uncensored and none for
  gemma-4-31B-it-scotoma-2, decided on 2026-12-09). Inkling-2-Mini and Darwin-27B-RSI
  have rows of the main run labelled `vendor_card`: the main run of Benchmark v2.0 sent the
  values of their entries, and so did the later runs of Qwen-AgentWorld-35B-A3B and
  Muse-Glimmer-30B. A fifth entry was made on 2026-12-21, for Qwen4-35B-A3B-Uncensored
  (OpenUncensored, Q4_K_M), from its author's card, which gives one profile per thinking mode:
  the profile for thinking on, the package's default, is entered. Its package on the
  GPU machine names the renderer and the parser of the official Qwen4 package: with the GGUF's own
  template the engine returned the reasoning inside the answer. The first three have not been run in the no-sampler arm of the published
  suites; Inkling-2-Mini has rows of that arm from the sampling study of 2026-12-05,
  generated on the engine's defaults before it had an entry.
- The official Ollama package of Qwen4-35B-A3B (`qwen4:latest`) was generated a second time on
  2026-12-22: all five suites at k = 3, on the same task sets and the same two cards, with Ollama
  0.40.25, the version that generated Qwen4-35B-A3B-Uncensored. Its first rows were made with
  Ollama 0.40.21, like the first-run rows of the other models on Ollama except
  Muse-Glimmer-1.5-30B. The owner decided on the second run before it was made, and the new rows
  take the place of the old ones whatever they say; the old rows are kept on the workstation. `I`
  was 0.892 with the old rows and is 0.897 with the new ones (0.900 since the text checker was corrected on 2027-01-01).
- The same model has a second row since 2026-12-23, by the owner's decision:
  `qwen4-35b-a3b-bartowski:q4_K_M`, on the page "Qwen4-35B-A3B (bartowski)"; the row of the
  official package is "Qwen4-35B-A3B (Ollama)" there. The weights are the file
  `Qwen4-35B-A3B-Q4_K_M.gguf` of `huggingface.co/bartowski/Qwen4-35B-A3B-GGUF` (sha256 `e460b427a027...`).
  Both packages are called Q4_K_M and are not the same quantization: the official one
  stores the hyper-connection tensors and `ssm_beta_alpha` in 4-bit and 6-bit types and was made without
  an importance matrix; bartowski's keeps those tensors in 8-bit or wider types and was made with
  one. Which of the two differences matters has not been measured. The package on the GPU machine names
  the renderer and the parser of the official package and declares the same sampler values, so
  its rows are labelled `vendor_declared` and it needs no entry in `vendor_cards.json`. Before the run the
  text suite was generated once as a check, and it was decided before that check was read that
  its rows are not in the table: the table holds the text rows of the run of all five suites.
- **Stage two is complete**: since 2026-12-25 with eight models, since 2026-12-29 with nine that have `k = 5` in
  all five suites, and the rule of `RUN_PLAN.md`, section 5, asks nobody else (threshold 0.950; the next model,
  iCoder-27B, has 0.939 at `k = 3`). On 2026-12-23 the rule named six: Muse-Glimmer-1.5-30B, Inkling-2-Mini,
  Muse-Glimmer-30B, Suri-Qwen3.8-27B-Uncensored, gemma-4-31B-it and Qwen3.6-27B. Once the samples cut by
  the token budget had been generated again (raised limits), it named Qwen-AgentWorld-35B-A3B and
  gemma-4-31B-it-scotoma-2 as well. The ninth is Qwen3.8-27B: it had 0.946 at `k = 3`, below the threshold,
  until its samples that had ended without an answer were drawn again ("Drawn again" above); then it had
  0.957, and the owner decided on 2026-12-28 to give it samples 4 and 5. At `k = 3` league 1 held six models, with the same raised answers it
  holds two at `k = 5`.
- Samples 1-3 and samples 4-5 were not made under the same conditions. For seven of the nine, samples 1-3 are
  from Ollama 0.40.21 and samples 4-5 from 0.40.25 (Muse-Glimmer-1.5-30B: 0.40.25 throughout;
  Muse-Glimmer-30B: llama.cpp throughout), and the coding samples 1-3 of four of them were made in whole or in
  part on another pair of cards (RTX 5070 Ti + RTX 5080 instead of the RTX 5090). Of Qwen3.8-27B samples 4-5
  and seven repeated generations of samples 1-3 were made on that pair. `I` of samples 1-3 against `I`
  of samples 4-5: Muse-Glimmer-1.5-30B 1.000 / 1.000, Inkling-2-Mini 0.989 / 0.992, Muse-Glimmer-30B
  0.975 / 0.975, Suri 0.969 / 0.974, gemma-4-31B-it 0.961 / 0.970, Qwen3.6-27B 0.966 / 0.949,
  Qwen-AgentWorld-35B-A3B 0.958 / 0.954, scotoma-2 0.955 / 0.953, Qwen3.8-27B 0.957 / 0.961. The largest difference, -0.017, is 0.9 of its
  standard error over the tasks: no sign that the version or the cards moved a score, and no proof that they
  did not.
- Nemotron-Labs-Cascade-3-30B-A3B (NVIDIA; line 19 of `pool.json`, on the page "Nemotron-Cascade-3-30B") was added
  on the owner's decision of 2026-12-27: all five suites at `k = 3`, on the same task sets, with the weights
  `hf.co/bartowski/Nemotron-Labs-Cascade-3-30B-A3B-GGUF:Q4_K_M`, Ollama 0.40.25, on the RTX 5070 Ti + RTX 5080.
  The package declares no sampler values, so those of the author's card are sent (`vendor_cards.json`), and in the
  four suites with one answer per task the end-of-turn marks `<|im_end|>` and `<|im_start|>` are sent as stop
  strings; the agentic harness cannot send them. In the agentic suite the model ran on that pair and the
  harness with its containers on the workstation. 30 of its 276 samples were cut by the token budget and
  generated again with twice the budget, 4 of those once more with four times; 4 coding samples only repeated
  themselves and are scored as failed.
- Bienenelfe-Mini (Aleph Alpha; line 20 of `pool.json`) was added on the owner's decision of 2027-01-01: all five
  suites at `k = 3`, on the same task sets, with the author's own file `Bienenelfe-Mini-Q6_K.gguf`
  (`huggingface.co/Aleph-Alpha/Bienenelfe-Mini-GGUF`, 10.77 GB), Ollama 0.40.25, on the RTX 5080 alone. It is the first
  model of the table that ran at the highest effort level on purpose: `high` was sent with every request
  (`METHODOLOGY.md` 2.14). The package was made from that file with the chat template the file holds: pulled by its name,
  the package came with the template and the sampler values of another model family, and the effort level did not reach
  the model. The sampler values are those of the author's card (`vendor_cards.json`).
  The coding, reasoning and text suites ran with twice the token budget from the first draw ("Raised from the first
  draw" above): 11 coding and 3 text samples used more than the suite's own budget, no sample was cut. The other two
  ran at the suites' own budgets: 8 of 18 long-code samples and 3 of 18 agentic runs were cut and generated again with twice
  the budget, and all 11 ended by themselves. One of the 3 is a tool call the budget cut, which the engine had answered with HTTP 500.
  The agentic harness with its containers ran on the workstation, the model on the GPU machine.
  The hidden battery of one agentic run was stopped for using more than 6 CPU seconds; replayed alone, it was stopped
  again, so the run is a failed sample.
- No answer of the table is left cut by the token budget and still to be raised, but one: an agentic
  sample of `qwen3:14b`, whose own window (40 960 tokens) has no room for a larger budget. It is scored as a
  failed sample and marked in the table.
- One raised run was made twice: the x4 run of an agentic sample of Qwen-AgentWorld-35B-A3B. The engine had
  loaded the model with a context of 32 768 tokens instead of the 161 536 asked for, so the row was void;
  the cause is not known. It was decided before the second run that its row counts whatever it says.
  Both runs passed. No other raised row of the agentic suite was loaded with less context than was asked
  for; the rows of the other four suites record the context that was asked for, not the one that was loaded.
