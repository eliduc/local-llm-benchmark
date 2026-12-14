# Coding suite - Benchmark v2.0 task set

30 coding tasks for open-weight models of roughly 4B-35B parameters: one user message, no system
prompt, no tools, 32,000 output tokens (reasoning included), one context size for the whole set
(`num_ctx` of the tests file: 36,864 in the public set), k = 3 samples per cell, cell score = mean
pass rate. No model has been run on the suite for a result yet. A pilot of the stand ran three
models once on 2026-12-09, on the live set of that morning (`live-a7dfe984b2b6`); the live set was
built again later that day, so those rows are rows of another instance set ("Open points").

What the audit of v1 found, and what this suite does about it:

| v1 finding | here |
|---|---|
| recognisable LeetCode / CLRS classics | every task is a small specification written for this suite; its rules, constants and names are drawn from the seed (see "Originality") |
| the published examples were the tests | the prompt shows one or a few examples; the verdict comes from hidden data - in the public set 33-117 cases or call scripts per Python task, 6-9 fixtures per SQL task, 11-14 runs per program task, and for each project a hidden test of randomised comparisons (a fixed table of template cases in c25; a table of fixed cases before the randomised part in c21 and c26) |
| checks graded text | only behaviour is graded: the delivered code is executed; no check looks for a word |
| top quarter saturated at 31-32 of 32 | a ladder from sanity tasks to tasks with a stated complexity, two interacting defects, or a dozen interacting rules |
| one sample per cell | designed for k = 3 and no retries: one uniform budget, no "bigger budget" second attempt |

The first release of this suite (2026-12-05) was then attacked by an independent reviewer who
wrote wrong answers until some passed. Eleven did. Section "Repairs after the independent attack"
lists them, what was changed, and how the self-test now keeps each of them out.

## Files

| path | what |
|---|---|
| `tests.json` | the LIVE instance set - what models are run on: 30 tests with prompt and verification data (generated; see "Seeds") |
| `ref/`, `wrong/`, `accept/` | the answers of the live set (see below) |
| `tests_public.json` | the PUBLIC instance set, seed 20261205: the same 30 task families with other parameters and other hidden cases |
| `ref_public/`, `wrong_public/`, `accept_public/` | the answers of the public set |
| `gen.py` | seeded generator: `python gen.py --public`, `python gen.py --live` |
| `tasks/cNN_*.py` | one module per task family: prompt template, reference, wrong answers, hidden-case generator |
| `lib/harness.py` | shared building blocks: hidden-assert harness, CPU-time limit, sqlite / project helpers |
| `checker.py` | `grade_one(test, response, row=None)`: fails every unfinished generation, hands a finished answer to the benchmark's coding grader; and a scoring command line |
| `selftest.py` | checks both sets: references pass, wrong answers fail, other correct answers pass, unfinished generations fail, the generator reproduces; with `--width 24`, and nothing else then, the width of every task family over 24 fixed seeds ("Seeds") |

The three answer directories of a set: `ref` - one reference answer per task (`.py`, `.sql`, or
for projects a model-style `.md` answer); `wrong` - plausible wrong answers with `manifest.json`
(what the mistake is), 4 to 18 per task and 280 in the public set; `accept` - OTHER correct
answers (different algorithm, different rendering) with `manifest.json`, 12 in the public set.
Which wrong answers a set holds, and so how many, depends on its seed for several task families
(in c05 and c15 to c20 some mistakes exist only under some of the drawn rules), so no number of
them is a property of the suite; `selftest.py` prints the counts of the sets it tests.

## Commands

```
python gen.py --public               # rebuild the public set (byte for byte): tests_public.json, *_public/
python gen.py --live                 # rebuild the live set from ..\seed_live.txt: tests.json, ref/, wrong/, accept/
python gen.py --seed 7 --outdir D    # an instance set of another seed, into another directory
python selftest.py                   # both sets: about 8 minutes together with --jobs 2 on a busy host ("Evidence" has the run); non-zero exit on any failure
python selftest.py --set public      # one set
python selftest.py --dir D           # the same for an instance set in another directory
python selftest.py --only c13        # one task, with the reason every wrong answer fails for
python selftest.py --width 24        # nothing else: the width check over the 24 fixed seeds, about 9 minutes with --jobs 2 ("Seeds" has what it requires)
python checker.py results.jsonl      # score a results file against tests.json (the live set)
python checker.py tests_public.json results.jsonl [scored.csv]   # ... against the public set
python checker.py results.jsonl tests_public.json --csv scored.csv   # the same; the files in any order
```

The command line tells the files apart by their names, in any order: the results file ends in
`.jsonl`, the tests file in `.json`, the table to write in `.csv` (or it follows `--csv`).
Anything else is a usage error (exit code 2), and so is a table to write that ends in `.json` or
`.jsonl` or is one of the two files read; the table goes to a temporary file next to it and is
moved into place, written with the `csv` module (a model name with a comma or a quote stays one
field). Until 2026-12-11 a first argument that did not end in `.json` was taken for the results
file and the second for the table, so `checker.py results.jsonl tests.json` - the order of the
text checker - overwrote the tests file with the table, and the table was joined with commas by
hand (external audit of 2026-12-11, 4.1).

While `gen.py` builds the six bug-fix projects it runs their files in a folder of its own in the
system's temporary folder (`llm_bench_v2_coding_gen_<random>`, removed when the generator ends);
it writes nothing into the suite folder but the set it was asked for. (Until 2026-12-09 that
folder was `_work_<random>` inside the suite folder, for every build, and a killed generator left
it there with the projects of whatever seed it was building. Nothing depended on the place: the
public set comes out byte for byte the same.) Since 2026-12-09 a build of any set but the public
one also grades: `gen.py` runs the reference answer of the public instance against every task it
draws ("Seeds"), with `checker.py` and the benchmark's grader, which works in folders of its own
under the temporary folder. Such a build takes about half a minute; the public set is built
without the grader, as before.

A tests file: `{"suite": "coding", "benchmark": "v2.0", "set": "live" | "public" | "custom",
"seed": "live-<12 hex digits>" | N, "instance_set": "<12 hex digits>", "budget_tokens": 32000,
"num_ctx": 36864, "samples_per_cell": 3, "tests": [...]}`. `instance_set` is a fingerprint of the
tests the file holds (a hash of them - `gen.instance_id`, the same formula in all five suites),
and the seed entry of a live set is the word `live` with that fingerprint: it names the set
without saying anything about the seed. Every test has `id, title, group, category,
difficulty (1-5), measures, prompt, verify_type, budget_tokens, num_ctx, ref` (path of the reference)
plus the verification data of its type: `lang` + `asserts` (python), `setup` + `expected` +
`more_cases` (sqlite), `cases` (stdio), `files` + `test_code` (project). `group` is `algorithmic`
(20), `bugfix-project` (6) or `spec-module` (4).

What a runner has to do: send `prompt` as the single user message, generate with at most
`budget_tokens` output tokens in a context of `num_ctx`, three times per test, and store rows with
`model`, `test_id`, `response`, `sample` (1..3), `eval_count`, `meta.num_predict` (the budget) and
`meta.done_reason` - the three from which the checker tells whether the generation finished by
itself. The v2 runners also store `meta.tests_seed`, the `"seed"` entry of the tests file they
read; the command line of the checker uses it to refuse rows of another instance set - the
public set against the live one, or a live set of another season, which carries another
fingerprint.

What the command line of `checker.py` prints, per model: the pass fraction of every cell, a mean
(overall and per group) only for a complete run - every test attempted, every cell scored, the
same number of samples in every cell - and otherwise `INCOMPLETE: ...`; below the table every cell
under 1.00 with the reason of each lost sample. A complete run whose cells hold another number of
samples than the tests file asks for (`samples_per_cell`, 3) keeps its mean - the mean of the
samples there are - and says both numbers: `complete; 1 sample(s) per cell, the tests file asks
for 3`. Rows whose `meta.num_predict` is another budget
than the test's `budget_tokens` are scored as they stand and listed (model, number of rows, both
budgets; CSV column `rows_under_another_budget`): an answer that had more room than the suite
gives does not compare with one that had not. A results file that holds rows stamped with
another instance set than the tests file (`meta.tests_seed`) is refused as a whole: `NOT SCORED`,
with the number of such rows per set, and nothing is scored; rows without a stamp are scored as
they stand (`bench\v2\aggregate.py` does not score such rows). A cell that holds a damaged row
(below) is shown as `?` and listed with the cells that could not be scored; so is a cell that
holds a row whose `meta` is not an object. A test whose definition carries `"annulled"` is shown
but is in no mean and no count, and a cell of it that cannot be scored is listed with `(an
annulled test: in no count)` and makes the run neither INCOMPLETE nor sets the exit code.

Exit code - one scheme in the four checkers of coding, long context, reasoning and text since
2026-12-11 (external audit, 4.3.i; until then this checker said 1 for a cell that could not be
scored and 2 for a file that could not be read, where the reasoning and text checkers said 3 and
1): 0 every cell was scored (a run can still be INCOMPLETE - its line says so); 1 nothing was
scored - a tests or results file that cannot be read or is not what it should be (a results line
that is not a JSON object is named by its number), rows of another instance set, or missing
benchmark modules; 2 a wrong command line; 3 a cell of a test that is not annulled could not be
scored (a cell that holds rows with a sample index next to rows without one, a sample index that
is not a whole number, a damaged row, a row whose `meta` is not an object).

## Seeds: a public set and a live set

Every task instance - the parameters of its specification, its example, its hidden cases, its
scale inputs - follows from one integer, the seed. The suite keeps two instance sets, built by
the same generator from two seeds.

* **Public** - seed 20261205, written by `python gen.py --public` (or `gen.py` without a flag) to
  `tests_public.json`, `ref_public/`, `wrong_public/` and `accept_public/`. Seed, tasks, hidden
  cases and answers of this set are for anyone to read: it is there so that the method can be
  checked.
* **Live** - written by `python gen.py --live` to `tests.json`, `ref/`, `wrong/` and `accept/`.
  Its seed is read from `bench\v2\seed_live.txt`, one folder above the suite folders (one line
  holding an integer; the five v2 suites share the file). The generator does not print that
  integer and does not write it into any file: the live `tests.json` says
  `"seed": "live-<12 hex digits>"` - the word and the fingerprint of its content.
  `selftest.py` searches every file of the live set for the value and fails if it is there.

What may be published without giving the live tasks away: `gen.py`, `tasks/`, `lib/`,
`checker.py`, `selftest.py`, this file, `tests_public.json` and the three `*_public`
directories. What gives them away: `tests.json`, `ref/`, `wrong/`, `accept/` and `seed_live.txt`.
Of these, `tests.json` goes to the GPU machine (since 2026-12-14 also a second one: `v2/README.md`, "What may leave the workstation"),
because the runner reads it, and nowhere else;
`seed_live.txt`, `ref/`, `wrong/` and `accept/` never leave the workstation; the rows of live
runs are not published until the season is rotated (`bench\v2\README.md`, "Seeds", is the one
account of this for the five suites).

A set of any other seed is written somewhere else: `python gen.py --seed 7 --outdir D`. The
generator refuses to write such a set, or a partial build (`--only`), into the suite folder -
also when `--outdir` names that folder in another spelling (other letter case, a relative path,
a trailing separator, a short name, a link): `gen.is_suite_folder` compares the folders, not the
path strings. It also refuses to write a live set built from another seed file than
`seed_live.txt` into the suite folder, and refuses a live seed file that holds the public seed.
A live seed that has been retired is not published at a rotation today, because the generator
rebuilds every reference answer from it: `gen.py --seed <that number> --outdir D` builds the same
tests the live set held - and so the same `instance_set` -; only the `"seed"` and `"set"` entries
differ. Only the retired live `tests.json` files and the rows are published; the old
`seed_live.txt` and the reference answers (the old `ref/`, and with it `wrong/` and `accept/`)
stay on the workstation until the generators take a list of retired seeds. The five narrow task
families (`c01`, `c12`, `c25` and `c26` of this suite, `ag06` of agentic) were widened to at
least 12 sets of rules on 2026-12-09; the list of retired seeds is not built yet. Once it is, a
rotation publishes everything of the old season, the reference answers and the seed included
(`bench/v2/README.md`, "Rotating the season"). To replace
a leaked live set, put a new integer into `seed_live.txt` and run `gen.py --live`: the new set
carries another fingerprint in its seed entry, so rows of the old one are refused against it.

**What a set of another seed never shares with the public set.** The public set is for anyone to
read, with a reference answer for every task. For every seed other than the public one `gen.py`
therefore guarantees four things, task by task and by construction (`gen.draw_task`):

* the prompt is not word for word the prompt of the public instance;
* the hidden cases are not those of the public instance;
* the rules are not those of the public instance. Every task module returns the behaviour rules
  it drew as `_rules`: the seeded choices that change what a correct answer has to do - a
  direction, a boundary, a threshold, an order, a format. Names (of functions, tables, columns,
  events, units), the letters and signs of a notation, and the example are not part of it. The
  generator compares the rules with those of the public instance, and the reference answer as a
  text as well. Without this an instance could have the public rules under other names or with
  another example: another prompt, other hidden cases, another reference text - and the answer
  in `ref_public/` passes it once its names are exchanged;
* the reference answer of the public instance does not pass the hidden cases of the instance.
  The generator runs it (`gen.public_answer_passes`): the answer is handed in the way a model
  hands in an answer and graded by `checker.grade_one` like a finished generation. Rules that
  differ do not prove that the answer fails - two sets of declared rules can agree on every
  hidden case an instance happens to hold, and a module can leave a choice out of `_rules` -,
  so since 2026-12-09 this is not left to the rules.

The generator builds the public instance of the task in memory and, where a draw fails one of the
four, draws the task again from a stream of the seed, the task id and an attempt counter - the
same draws on every run - until all four hold. The fourth is asked only of a draw that meets the
other three, and before the generator trusts a failure it grades the same public answer against
the PUBLIC instance, once per task: that has to pass, or the build stops - a grader that fails
every answer would make the guarantee empty. After 32 re-draws (`MAX_REDRAWS`) the build stops
with an error that names the task, and nothing is written. A task module that returns no `_rules`
stops the build at once, under the public seed too. The public set is built from its seed as
before, and nothing is graded for it. After a set of another seed `gen.py` prints one more line:
how many tasks it re-drew, which, and for which of the four reasons - task ids and counts,
nothing of the seed.

A task family is left out of the first guarantee only by naming it in
`gen.SAME_PROMPT_EXCEPTIONS`, and out of the third and the fourth only by naming it in
`gen.SAME_ANSWER_EXCEPTIONS`. Both constants are empty: in each of the 30 task families the
prompt and the rules depend on the seed.

What the third guarantee rests on, and why the fourth was added: `_rules` is what the author of
a task module declared. The generator makes sure that the declared rules of an instance are not
the public ones; that an answer written for other rules fails does not follow. Until 2026-12-09
it was measured (the table below) and checked by `selftest.py` on two fixed seeds, and for the
live set the self-test printed a note. On that day a rehearsal of a season rotation produced a
scratch season in which the public answer of c07_crowd_step passed, with every self-test green:
the instance had the turn direction of the public one and a priority order that differed from
the public one in its last two places, and none of its hidden cases held a conflict between just
those two facings. Two things were changed. c07 got six fixed hidden cases, one conflict of
two walkers for every pair of facings, so that no instance is passed by an answer with another
priority order - a model's answer included (on the seeds 910000 + 7919*k, k = 0 to 1999: 45
instances passed such an answer before, 2 of them the public answer; none does now - and
`selftest.py` shows it without sampling seeds: in every one of the 2,256 ordered pairs of the 48
rule sets the reference answer of one fails a fixed hidden case of the other, check 15). And the
generator runs the public answer against every instance it draws, for all 30 families. Two draws
that ask for the same answer must still give the same `_rules`: in c20 a closed day range with g
free days and a half-open one with g + 1 are one and the same query, so its rules hold the
threshold of that query and not the two draws.

**How far the instances of a family differ, measured.** `python -B selftest.py --width 24` makes
this measurement and checks it (check W of the self-test: a mode of its own, no part of the
ordinary run). It builds the 24 sets of the seeds 910000 + 7919*k (k = 0 to 23) with the
generator's own command line, `gen.py --seed N --outdir D`, four at a time (`--jobs`), into the
temporary folder of the self-test, holds each against the public instance of every task and
removes it. It ends with exit code 1 unless, for every task: the 24 sets show at least 12
different prompt texts; no prompt is word for word the public prompt; no hidden cases, no rules
and no reference file are those of the public instance; the reference answer of the public
instance, graded by `checker.grade_one` like a finished generation, passes the hidden cases of
none of the 24 sets; and - the control - every set's own reference answer passes them. It prints
the table below and the figures of the two paragraphs under it. `--width N` takes the first N
seeds of that progression and requires half of N different texts, rounded up, and two of two; above 24 seeds
the requirement stays 12, because a family whose prompt carries no seeded example has no more
texts than rule sets. The comparisons are made by the function the ordinary run uses for its two
fixed seeds (`held_against_public`), so the two cannot disagree about what "the public one"
means. The command is mandatory after any change to `gen.py` or to a task module
(`bench\v2\RUN_PLAN.md`, section 6).

Last run: 2026-12-09, in this folder on the grading host while it ran other
jobs, two sets built at a time (`--jobs 2`), with the task modules as they are since five
families were widened that day (c01, c12, c21, c25 and c26; "The public instances of the
families widened on 2026-12-09", below): 539 seconds, `WIDTH OK`, exit code 0 - 720
instances, 720 gradings of a public reference answer and 720 of a set's own. The table it
printed is the one below, row for row. Nothing that the run uses was changed after it: the task
modules, `gen.py` and `checker.py` are the files of that run, and in `selftest.py` three lines
of the head docstring, about run times, were edited.

The run before it was made that morning, four sets at a time, with the modules as
they were then: 347 seconds, `WIDTH OK`. For the 25 families that were not widened it printed
the rows of the table below. The five others showed fewer sets of rules among the 24 instances
then: c01 3, c12 3, c21 5, c25 3 and c26 3 (24 texts and "0 of 24" each, as now). The numbers of
that morning had also been measured on 2026-12-08 with the generator of that day, when the 24
sets were written by hand with `gen.py --seed N --outdir D`, and earlier on 2026-12-09 by a
script outside this folder: the changes of 2026-12-09 to the generator moved none of them.

"texts" is the number of different prompt texts among the 24 sets; "rule sets" is the number of
different `_rules` among the 24 instances; "public answer passes" is the number of those 24 sets
in which the reference answer of the public instance passes the hidden cases of the set's
instance of the task - the generator guarantees that it is 0.

| task | texts | rule sets | public answer passes | task | texts | rule sets | public answer passes |
|---|---|---|---|---|---|---|---|
| c01_quota_breach | 24 | 18 | 0 of 24 | c16_sql_bom_rollup | 24 | 23 | 0 of 24 |
| c02_span_parse | 24 | 6 | 0 of 24 | c17_freeze_clock | 24 | 24 | 0 of 24 |
| c03_sql_paid_totals | 24 | 21 | 0 of 24 | c18_merge_ban | 24 | 21 | 0 of 24 |
| c04_roster_minutes | 24 | 8 | 0 of 24 | c19_shift_cover | 24 | 21 | 0 of 24 |
| c05_window_throttle | 23 | 23 | 0 of 24 | c20_sql_busy_blocks | 24 | 20 | 0 of 24 |
| c06_expr_table | 24 | 24 | 0 of 24 | c21_proj_zones | 24 | 18 | 0 of 24 |
| c07_crowd_step | 19 | 19 | 0 of 24 | c22_proj_ledger | 24 | 8 | 0 of 24 |
| c08_version_pick | 24 | 15 | 0 of 24 | c23_proj_cache | 24 | 7 | 0 of 24 |
| c09_sql_asof_price | 24 | 20 | 0 of 24 | c24_proj_recur | 24 | 10 | 0 of 24 |
| c10_robot_program | 24 | 22 | 0 of 24 | c25_proj_template | 24 | 20 | 0 of 24 |
| c11_crew_schedule | 24 | 21 | 0 of 24 | c26_proj_matching | 24 | 21 | 0 of 24 |
| c12_config_parse | 24 | 19 | 0 of 24 | c27_mod_parking | 24 | 24 | 0 of 24 |
| c13_paint_runs | 24 | 19 | 0 of 24 | c28_mod_standings | 24 | 23 | 0 of 24 |
| c14_leaders_expiring | 24 | 17 | 0 of 24 | c29_mod_txstore | 24 | 22 | 0 of 24 |
| c15_sql_overdraft | 24 | 22 | 0 of 24 | c30_mod_sheet | 22 | 22 | 0 of 24 |

Every task shows at least 19 texts, and all but three show 24: c05 shows 23, c07 shows 19, c30
shows 22. c07 has 48 sets of rules (two turn directions, 24 priority orders) and c30 has 128
(eight grid widths, eight grid heights, two function sets); neither prompt carries a seeded
example, so two seeds that draw the same rules word the task alike.

The public answer passes none of the 24 sets for any of the 30 tasks. Fewer than 12 different sets
of rules among the 24 instances show c02 (6), c04 (8), c22 (8), c23 (7) and c24 (10): families
with few sets of rules in all ("What the seed does not
protect"); their prompts still differ in every set, because the example is seeded. Over the 24
sets the generator re-drew 30 task instances, each because its first draw had the rules of the
public instance (c01 in 3, c02 in 3, c04 in 5, c07 in 1, c08 in 4, c09 in 1, c17 in 1, c21 in 3,
c22 in 2, c23 in 2, c24 in 4, c25 in 1; it was 56 before the five families were widened); the
first draw of c07, under seed
965433, was thereby also worded as the public prompt. None of the 720 instances had to be drawn
again because the public answer passed it under other rules, and the 24 sets are 24 different
instance sets. The ordinary `selftest.py` repeats the grading of the public answer as a check:
on the sets of its two fixed seeds and on the two sets on disk, whatever the live seed is.

**The public instances of the families widened on 2026-12-09.** The reference answers of the
public set were published on 2026-12-09 (the first publication of that day), before c01, c12, c21, c25
and c26 were widened that day. The generator keeps a season away from the rules of the public
instance of TODAY, and from nothing else. If the public seed drew another set of rules after a
widening, the set that was published would be one a season can draw, and no check of the
generator would see it. So the widened modules of c01, c12, c25 and c26 are written so that the
public seed draws the rules the public instance had before. Which set a seed draws depends on the
sequence of the values in the module's tuples of rule values; that sequence is chosen for this.

| family | rules of the public instance, before the widening and now | its reference answer now |
|---|---|---|
| c01 | `>=`; positions from 0; ordered by position, ascending; `(user, position)` tuples | byte for byte the file published before (331 bytes) |
| c12 | a `+` sign is allowed; boolean words in any letter case; a trailing comma is an error; a repeated key is an error; parent tables are created | byte for byte the file published before (3,436 bytes) |
| c25 | a filter chain runs right to left; positions from 0; a string has no positions; the `length` of a missing value is missing; a None item is the text `None` | 2,341 bytes. The file published before has 2,269 (sha256 `3c9df2e0bf52ab51...`): a docstring sentence and a comment differ, the code is the same |
| c26 | a partly filled order keeps its place; a fill trades at the price of the resting order; an entry of `levels()` is (price, quantity); the best price first | 2,954 bytes. The file published before has 2,801 (sha256 `3010290a8077d7ba...`): the price of a fill now comes from a function of its own, the behaviour is the same |

Checks 16, 15-c12, 15-c25 and 15-c26 of `selftest.py` fail when the public seed draws another
set than the one in this table. Measured in this folder on 2026-12-09, after both sets
had been built again: the answer published before, graded by `checker.grade_one`, passes the
public test of today for each of the four families and fails the live test of today.
Over the 24 fixed seeds of the width check, each task drawn as `gen.py` draws it (that
day, a script outside this folder): the answer published before passes none of the 24
instances of any of the four, and none of those instances has the rules of the table.
For c26 the sequence of two tuples (`LEVELS`, `ORDER`) was changed when the five widened modules
were merged into this folder. As its engineer had delivered the module, the public seed drew
(price, number of orders, quantity) and the lowest price first, and the reviewer of the delivery
found four seeds (64, 75, 126 and 301) whose instance the published answer passed as it stands.
The line of check 15-c26 that holds the public rules was added with the change; with the
delivered sequence, put into the module in memory, that line fails and the other four lines of
the check pass (tried that day).

c21 is the exception: its public instance did not keep its rules. Before the widening every
instance converted a postcode that is not a str with `str()`. That is now one of three rules, and
the public seed draws another one (TypeError). The answer of c21 published before (991 bytes,
sha256 `04c048843069d3ab...`) fails the public test of today. As it stands it also fails the
instance of every other seed, because it holds the prefix table of the public instance:
measured on the live test of today and on the 24 fixed seeds of the width check - it passes none
of the 24 instances, and two of them (the seeds 981271 and 1020866) have the very rules it was
written for. So its rules - LookupError, letters and digits kept, `str()` - are now a set a
season can draw (1 of the 35), and what keeps the published text out is the prefix table. The
repair is the same edit in every set of rules of c21, so the published answer shows nothing
about the repair that the public instance of today does not show.
Another sequence of the values of one tuple of the module (`NOT_A_STRING`) would give the public
seed the rule `str()` again. It was tried in memory that day and not made: the answer
published before then passes the public instance, and the 24 fixed seeds show 18 sets of rules
and 3 re-drawn instances as now. It would change the public instance of c21, which is the one
the reviewers of the widened module accepted; whether to make it is open.

**What the seed does not protect.** The task FAMILIES are public. `tasks/` holds every rule a
seed can draw, and the public set shows one instance of every family with a correct answer. A new
seed gives another choice among those rules, other names, another example and other hidden cases
- not a new task. The number of rule sets of a family is finite: 8 in c02 and c23, 9 in c04 and
c22, 12 in c24, 24 in c08, 32 in c01 and c14, 36 in c21, 48 in c07, c12, c13 and c25, more in the
rest (72 in c26). Until 2026-12-09 five of these families had fewer - c01, c12, c25 and c26 had
4 sets of rules and c21 had 6 -; they were widened that day. So the seed makes the reference answer memorised from the public
set fail; it does not make the task unseen, and a model trained on many instances of this suite
would learn the families. That needs new task modules, not a new seed. In the six bug-fix
projects the KIND of defect belongs to the family: whoever has read the public instance knows
where to look. What the seed changes there is the code a repair has to return and, in c24, c25
and c26, which way round the defect is. In c21, c25 and c26 most of the seeded rules lie in code
that is correct in the package the prompt shows: a repair has to keep them, not write them. The
edit that repairs the package is the same in all 36 sets of c21 and has two forms in c25 and in
c26, one for each way round the defect is. So the number of sets of rules of these three is the
number of different files a correct answer returns - an answer written for one set fails every
other - and not a number of different repairs.

**What `wrong_public/` gives away.** The guarantees above are about the REFERENCE answer of the
public instance. The wrong answers of the public set are public as well, and some of them are,
as texts, correct answers of other sets of rules: several families store "the reference answer
with one rule of another set" among their wrong answers, to show that the hidden cases catch
each rule that is read wrong. The generator does not hold a drawn instance against these files.
Measured on 2026-12-09 in working copies of this folder, by the engineers who widened the
families and by their reviewers: in c01 six of the eight wrong answers of the public instance
are the reference answers of six of the 31 other sets of rules (before the widening: of 2 of the
3); in c12 six of the sixteen are the reference answers, written in the notation of the public
instance, of 6 of the 47 other sets, and in 142 of the seeds 1 to 300,000 the reference file of
the instance the generator keeps is byte for byte one of the six (before the widening: 2 of the
3 other sets); in c25 five of the ten are the reference answers of 5 of the 47 other sets, and
of 60 instances drawn for other seeds 4 were passed by one of the five (before the widening:
none of 40). c26 stores three answers of this kind since that day and c07 stored such answers
before it (8 of 60 instances of other seeds were passed by a file of its `wrong_public/`); for
c26 it was not measured. So "memorised from the public set, it fails" is true of `ref_public/`
and not of every file of `wrong_public/`. Whether these files stay in the public set, or the
generator draws again for them too, is for the owner of the benchmark to decide; it is open.

## The tasks

`d` is the intended difficulty. "seeded" lists what changes with the seed besides the example and
the hidden data. Every item listed is stated in the prompt, and names and stories apart each of
them changes what a correct answer has to do; the module docstrings in `tasks/` have the details.

### 20 algorithmic / data-structure / parsing / simulation / SQL tasks

| id | d | verify | what it measures | seeded |
|---|---|---|---|---|
| c01_quota_breach | 1 | python | sanity: per-key running totals, first crossing of a limit, output order and tuple form | `>` or `>=`; 0- or 1-based positions; the result ordered by position or by user name, ascending or descending; `(user, position)` or `(position, user)` tuples |
| c02_span_parse | 2 | python | a small grammar with strict rejection (unit order, leading zeros, signs, whitespace, ASCII digits only) | the unit table (one or two extra units of eight, week present or not, upper- or lower-case letters); units largest first or smallest first; whether a leading `+` is allowed; surrounding whitespace removed or an error |
| c03_sql_paid_totals | 2 | sqlite | LEFT JOIN with the filter in ON, COUNT vs SUM over NULL, empty tables, tie order, exact status match | table, column and status names; which rows are reported (the nullable column NULL or not NULL); a NULL amount counted or left out; column order; sort key, its direction and the direction of the name tie-break |
| c04_roster_minutes | 2 | stdio | clock arithmetic across midnight, a per-shift break rule, ordered summary | break threshold (5, 6 or 8 hours) and break length (20, 30 or 45 minutes) |
| c05_window_throttle | 3 | python | sliding window where only ACCEPTED requests count; near-linear time | closed or half-open window; the unit of W (timestamp units, minutes over seconds, seconds over milliseconds); rejected or accepted requests reported; 0- or 1-based positions, ascending or descending; tuple order and argument order; user names exact or case-insensitive |
| c06_expr_table | 3 | python | evaluator for an operator table that is NOT ordinary arithmetic; truncating division on integers of any size; errors | the whole table: operators, 3 levels, associativity per level |
| c07_crowd_step | 3 | python | simultaneous-update simulation with claims and a conflict priority | turn direction; priority order of the four headings |
| c08_version_pick | 3 | python | custom version order (padding, stages), constraint clauses, final-over-pre-release, validation | stage names, with or without a hyphen; at most 3, 4 or 5 numeric parts; highest or lowest version wins; first or last of equal versions; the compatible operator (`~` or `^`) and its upper bound; the clause separator |
| c09_sql_asof_price | 3 | sqlite | as-of lookup (the latest row up to the date), the exact date boundary, the rule for a NULL price, zero not NULL | subject area with its table and column names; a row applies from its date or from the day after; a NULL price means no price or a row to ignore; per month or per year; summed quantity or number of unpriced rows; column order; sort direction |
| c10_robot_program | 3 | stdio | recursive parsing of counted groups, grid simulation, distinct-cell and bump accounting | start facing; command letters, brackets, grid characters; repeat count before or after its item; jump of two or three cells; wall or wrap-around edges; 0- or 1-based output; order of the five output values |
| c11_crew_schedule | 4 | python | event simulation: workers, dependencies, same-instant completions, 3-level pick rule, cycles | field order of the task tuple; which criterion is compared first; priority direction; duration direction; name tie-break first or last; finish or start times (and the function name) |
| c12_config_parse | 4 | python | hand-written parser: strings with escapes decoded in one pass, nested lists, comments inside strings, a dozen error rules, typed values | comment character, separator, boolean words, string quote, header separator; `+` sign allowed or not; boolean words in any letter case or in lower case only; one trailing comma in a list allowed or an error; a key that is assigned again is an error, or its last value counts, or its first value counts; the missing parent tables of a section header are created, or are an error |
| c13_paint_runs | 4 | python | painting on a strip of 10^12 cells with colors of any size; O(m log m) required and tested | which stroke shows where strokes overlap (the last or the first); range convention (half-open, inclusive, start + count); color position; bare stretches listed or left out; ascending or descending |
| c14_leaders_expiring | 4 | python | leader over points that expire; exact expiry boundary; tie-break; O(n log n) in the worst case, tested with a leader that changes before every query | expiry boundary; smallest or largest key on a tie; key or (key, total) as the answer; the answer for an empty board; position of the time field; event names |
| c15_sql_overdraft | 4 | sqlite | running balance at day granularity, first overdraft against a stated limit and boundary, first later recovery or NULL, a stated fourth figure | table and column names; the overdraft limit; which side of the limit is overdrawn; the fourth column (lowest balance, overdrawn days or closing balance); the row order |
| c16_sql_bom_rollup | 4 | sqlite | recursive CTE over a DAG: path products, UNION ALL, leaf-only costing, the stated rule for a NULL cost, a stated count | table and column names; NULL cost as 0 or as a default price; the count (leaf units, different leaves or paths); the column order; the row order |
| c17_freeze_clock | 4 | stdio | interval union + prefix sums + binary search, three boundaries, the stated input and output format; O((N+Q) log N) tested | the story; the input layout (4); how an interval is written (3); the order of the two query numbers; a set-up of 0 to 8 units of work; what is printed (completion time, turnaround or lost time) |
| c18_merge_ban | 5 | python | union-find with bans inherited by groups; reciprocal foe sets merged small-to-large; near-linear tested | function name and operation words; the tuple form (3); numbering from 0 or 1; the result of a link inside one group; the result of a repeated ban; what follows the results (nothing, groups left or bans recorded) |
| c19_shift_cover | 5 | python | cheapest chain of shifts with a handover overlap: DP whose inner minimum needs a structure; O(n log n) tested on random shifts and on a staircase | function name; the tuple form (3); handover of at least H or of more than H; a fee per handover; -1 or None when there is no roster |
| c20_sql_busy_blocks | 5 | sqlite | interval merging in SQL (running maximum, not LAG), the stated link rule at its boundary, a stated count per block with NULL | table and column names; half-open or closed day ranges; the link rule (share a day, touch, or up to 1, 2 or 3 free days); the fifth column (distinct guests, maintenance rows or length in days); the row order |

### 6 multi-file bug-fix tasks (`project`)

Packages of 6-7 files. The prompt shows every file, the REAL output of the visible test run, and
asks for the complete new contents of each changed file. The hidden test exercises the documented
behaviour with other data - randomised comparisons against an independent model of the package
(c25 uses a fixed table of template cases instead) - so a fix that special-cases the shown inputs
fails, and so does a fix of only one defect. Since 2026-12-09 the hidden tests of c21, c25 and
c26 begin with a table of FIXED cases, the same in every instance of a set of rules (8, 11 and 9
cases): they tell the sets of rules of the family apart without the randomised part.

What the seed changes in a project. Data: the zone, rate and surcharge tables in c21, the chart
of accounts in c22, the fees in c26, and in all six the shown test, its output and the data of
the hidden test. Rules: each package has seeded behaviour in the files that carry its defects -
the files a repair returns -, stated in the docstrings the prompt shows and carried into the
shown test, the model of the hidden test and the stored wrong repairs. A repair written for one
set of rules fails the hidden test of every other set. In c21 the shown test carries the
no-match rule only; the two rules of `normalise()` are stated in its docstring and tested by the
hidden test - what it removes by the model too, what a postcode that is not a str gets by hidden
cases of its own.

| id | seeded rules | sets |
|---|---|---|
| c21_proj_zones | a postcode that matches no prefix raises LookupError, raises ValueError, or belongs to a default zone; what a postcode loses before the lookup: whitespace, whitespace and hyphens, everything but letters and digits, or everything but digits; a postcode that is not a str is converted with `str()`, raises TypeError, or raises ValueError | 36 |
| c22_proj_ledger | a negative amount is written, read and printed with a leading minus, in parentheses, or with a trailing minus; thousands separator and decimal mark (`1,234.50`, `1.234,50`, `1'234.50`) | 9 |
| c23_proj_cache | an entry is gone at t + ttl, or only after that moment; `keys()` lists the least or the most recently used key first; replacing the value of a live entry starts its lifetime again, or leaves it | 8 |
| c24_proj_recur | which ends of the window belong to it - [start, end), (start, end] or [start, end] -, the defect being a comparison at one end turned round; a monthly date in a month that is too short lies on its last day, or on the first day of the next month; a weekend or holiday date moves forward, or back | 12 |
| c25_proj_template | a filter chain is applied left to right, or right to left, the defect being a chain that runs the other way; positions in a path count from 0, or from 1; a string has no positions, or a position selects one of its characters; the `length` of a missing value is missing, or 0; an item that is None in a joined list counts as the text `None`, counts as the empty string, or is left out | 48 |
| c26_proj_matching | a resting order that is filled in part keeps its place in the queue, or goes to its back, the defect being the other of the two; a fill trades at the price of the resting order, at the price of the incoming order, at the lower or at the higher of the two (a market order has no price and trades at the price of the resting order); an entry of `levels()` is (price, quantity), (price, quantity, number of orders) or (price, number of orders, quantity); `levels()` lists the best, the lowest or the highest price first | 72 |

| id | d | defects | why it is not a one-line pattern match |
|---|---|---|---|
| c21_proj_zones | 2 | 1 | the failing test talks about a quote total; the defect is a prefix lookup three modules away that returns the shortest instead of the longest match |
| c22_proj_ledger | 3 | 2 | float truncation when parsing money, floor division when formatting negatives - both reached only through the journal and the report |
| c23_proj_cache | 4 | 2, masking each other | the shown failure exposes one defect; repairing it alone BREAKS a test that passes today, because the second defect was hidden by the first |
| c24_proj_recur | 4 | 2 | the visible output shows only the month-end drift; with it repaired the same test still fails, because one end of the window is treated the wrong way round |
| c25_proj_template | 4 | 2 in 2 of 7 files | a missing name resolves to "" instead of None, and the filter chain runs against the documented direction; both are needed for the one failing test |
| c26_proj_matching | 5 | 2, same rule | a reversed sort breaks time priority for buys only; a partly filled order put in the wrong place of the queue breaks it for both sides and only shows after the first repair; the obvious repair of the first one breaks the sell side |

### 4 specification modules (`python`, hidden behavioural battery)

| id | d | rules | the rule models are expected to drop |
|---|---|---|---|
| c27_mod_parking | 3 | 8 | the cap per CALENDAR day (not per stay, not per 24 h from entry); rate by block START; grace not deducted |
| c28_mod_standings | 4 | 6 | the group head-to-head mini-table: computed once per group of level teams, penalties excluded, not recomputed for the teams still level; and validation of EVERY match before replays and exclusions discard any |
| c29_mod_txstore | 4 | 7 + transactions | "no change" detection that must leave the redo list alone; a whole outermost transaction is ONE change; bounded history |
| c30_mod_sheet | 5 | grammar + 4 ordered steps | error precedence (#SYNTAX!, #REF!, #CYCLE! before any evaluation error), structural cycles, text skipped in ranges but an error as a single reference; exact division of integers of any size |

What the seed changes in a specification module: c27 - every number of the tariff (grace, block
length, day and night rate, the hours of the day rate, cap, lost-ticket fee, member discount);
c28 - the points for a win and a draw, whether the mini-table is decided by goal difference or by
goals scored, which of the two comes first over all matches, the direction of the name order, the
last or the first game of a repeated fixture, excluded teams listed last or left out, the position
of the points in a row; c29 - the history limit (2 to 6), RuntimeError or ValueError for misuse,
whether undo and redo inside a transaction raise that error or return False, whether deleting a
missing key returns False or raises KeyError, keys in ascending or descending order, what `set`
returns; c30 - the grid (one of eight last columns from H to Z, one of eight last rows from 20
to 99) and the function set (SUM, COUNT and one of MAX and MIN).

## Intended difficulty ladder

| d | tasks | expectation for a strong 27B model (k = 3 mean) |
|---|---|---|
| 1-2 | c01-c04, c21 (5) | sanity: close to 1.0; a model that fails these has a format or basic-competence problem |
| 3 | c05-c10, c22, c27 (8) | mostly passes; individual rules (window boundary, truncating division, wait-vs-turn) cost samples |
| 4 | c11-c17, c23-c25, c28, c29 (12) | the broad middle: about half; each task has one rule or one complexity requirement that the first idea gets wrong |
| 5 | c18-c20, c26, c30 (5) | the hard tail: mostly fails today; needs the right data structure AND the full rule set |

These levels are a design intent, not a measurement: no model has been run on this suite for a
result yet (the build had no GPU access; the pilot of 2026-12-09 was a test of the stand). The independent reviewer's estimate differs in one respect: the tail that
the best local models mostly fail is probably three tasks (c12, c18, c30), not five, with c08, c13,
c19, c20, c26, c28, c29 at about half. See "Open points".

## How answers are verified

`checker.grade_one(test, response, row=None)` is the entry point. `row` is the stored JSONL record
of the generation; without it nothing is known about how the generation stopped and the text is
graded as a finished answer.

**An unfinished generation fails, whatever it holds.** Before the text is looked at, `grade_one`
asks whether the generation finished by itself (`checker.stop_kind`). If not, the verdict is FAIL
and the reason names which of the three it was:

| reason | when |
|---|---|
| `unfinished: cut at the token cap` | `eval_count` reached the budget - `meta.num_predict` (`n_predict`, `max_tokens`) of the row where that is a positive whole number; `budget_tokens` of the test only for a row that names no budget at all |
| `unfinished: the engine stopped it with done_reason length` | the engine's stop reason is a length stop. It is read as the reasoning and text checkers read it (`checker.stop_reason`): the first of `done_reason`, `finish_reason`, `stop_type`, `stop_reason` that holds something, on the row or in its `meta`; `length`, `max_tokens` and `limit` are a length stop. The reason names the field and the value the row carries - `done_reason length` for a row of the v2 runners, `finish_reason length` or `done_reason max_tokens` for a row that spells it the other way |
| `unfinished: the engine aborted the generation` | the row holds text but no positive token count and no stop reason (in none of those four fields) |

**A damaged row fails by name, before that.** A row whose token count (`eval_count`) or recorded
budget (`meta.num_predict`, `n_predict`, `max_tokens`) is there and is not a whole number
(`"48,000"`, `"abc"`, `900.5`, a list) does not show whether its generation ran into the budget:
`grade_one` answers `damaged row: ... - whether the generation finished cannot be told`, and the
command line does not score the cell (`checker.damaged`; the rule and the wording of its messages
are those of the five v2 checkers). `"900"` as text and `900.0` are whole numbers; text is one
when it holds the digits 0-9 with an optional sign and blanks around them, and nothing else. A
number of 10**12 or more, in either direction, is no count of tokens and is named "not a whole
number" as well (`checker.COUNT_LIMIT`, the bound of all five v2 checkers and of
`bench\v2\aggregate.py`): an integer of 400 digits in a results file, `Infinity` or text of more
than 12 digits makes a damaged row, not an exception - `checker.damaged` answers for every value
a JSON document can hold and raises on none. The runners write whole numbers, so such a row is a
file somebody edited.

So does a row whose recorded budget is a whole number that is not positive (`-1`, which engines
read as "no limit"; `0`; `"-1"`; `-1.0`): it was not generated under the budget of the suite.
`grade_one` answers `damaged row: meta.num_predict -1 is not a positive budget - whether the
generation finished cannot be told`. Such a value is never compared with `eval_count` as a cap,
and the budget of the test does not stand in for it (`checker.named_budget`,
`checker.stop_kind`); the command line shows the cell as `?`, gives the run no mean and ends with
exit code 1. The rule is the same in the five v2 checkers and in `bench\v2\aggregate.py`.

So does a row whose token count is below zero. A row whose `eval_count` is a whole number below zero - `-1`, `-5`, `"-5"`, `-1.0` - carries a
count no engine gave: `grade_one` answers `damaged row: eval_count -5 is negative - whether the
generation finished cannot be told`, and the cell is not scored. Zero stays a count. (External
review of 2026-12-09, finding 3.1: until that day such a row was graded as a finished answer.
The statements are the same in the five v2 checkers.)

This is stricter than `bench/grader.py`, which for the published tables grades what an unfinished
generation had delivered before it was stopped (third external review, 2026-12-06, answer to
question 1: in Benchmark v2.0 every unfinished generation fails). The rule is written out in
`checker.py` and uses no other module, so a row gets the same verdict and reason when the checker
runs without the benchmark modules. On rows that name their budget and carry the stop reason as
`done_reason` it is the reading of `bench/scoring.py` (`stop_kind`), and `selftest.py` compares
the two on such rows. On other rows the two differ: a row that names no budget is held here to
the budget of the test, while `scoring.py` falls back on the budgets of the published tables'
tiers and, for a retry row, on `num_ctx` - neither of which a v2 row carries; `scoring.py` reads
`done_reason` `length` only; and `scoring.py` reads a damaged row as a finished one.

**A finished answer goes to `bench/grader.py` (`grade_one`), unchanged.** Reasoning is cut away
before grading and a response with no delivered answer fails. ONE block of an answer is run: the
last block that is a version of the solution - for a python test a block that defines what the
hidden cases call, for sqlite a block that is a query, for stdio a block that is a complete
program. A correct draft followed by a different final version is graded on the final version;
a usage example or an outline (`...`) after the solution does not displace it. (`selftest.py`
re-checks that on one task of each of the three kinds; the rule itself is the grader's and is
tested in `bench/selftest_coding.py`.) Without `bench/grader.py` and the modules it imports
(`scoring.py`, `response_norm.py`), `grade_one` still fails unfinished and empty generations as
above and raises `BenchModulesMissing` for anything else.

* **python** - the code block is imported as a module; the hidden `asserts` then run a table of
  cases through `_T_run` / `_T_script`. Arguments are deep-copied (an answer may mutate its input),
  lists and tuples compare equal, the reason names the first failing case. Expected errors are
  matched by exception class (subclasses pass). Return values the prompt leaves open are not looked
  at (c29: `begin`, `commit`, `rollback`; c30: `set`). Values are compared with `==`; for c12, whose
  prompt promises `int`, `True` / `False`, `str` and `list`, the TYPES inside the result are
  compared as well (a parser that returns 1 for the boolean word fails; a tuple for a list passes).
* **scale cases** (c05, c13, c14, c18, c19) - the input is built inside the harness by a small LCG,
  the answer is compared through an order-sensitive digest, and the call runs under a limit of 10 s
  of **CPU time**; the whole verification has a limit of 25 s of CPU time. c13, c14 and c19 run two
  inputs under that one limit (see the table below). c17 (stdio) carries its scale input literally
  and relies on the grader's 15 s per case.
* **sqlite** - the query must return the expected rows on every fixture: the main one plus
  several more (`more_cases`; 5 to 8 in the public set) that hold the NULLs, the empty tables,
  the ties and the task's own trap. Column names are free; values, column order and row order
  are compared.
* **stdio** - 11 to 14 cases in the public set, compared token by token.
* **project** - the returned files replace their originals, then the hidden `test_code` runs.

### Why the limits are CPU time, and how they were sized

Measured on the grading host on 2026-12-05 while it was busy and short of memory: the same correct
answer to c13 (a recursive lazy segment tree, O(m log m)) used 3.6 s of CPU time but 14.8 to 20.0 s
of wall-clock time from run to run (on 250,000 strokes; the reference went from 0.9 to 2.3 s). The
first draft of this suite had a wall-clock limit of 10 s, which that answer exceeded on every one
of those runs. CPU time is what the answer is responsible for; the wall-clock backstop is the
grader's subprocess timeout (60 s).

CPU seconds of the scale call (limit 10 s), measured on the first release (2026-12-05, not again
since - see "Open points") with the limit lifted on the grading host while it was under load from
other jobs (wall-clock time was 1.1 to 3 times the CPU time). "accept" marks
answers in `accept/`, "wrong" answers in `wrong/` that must fail by the time limit; "probe" marks
answers that were measured during the build and the review and are not shipped.

| task | correct answers (must pass) | too slow (must fail) |
|---|---|---|
| c05 | reference (deque) 0.03; accept: bisect per user 0.06; probe: `list.pop(0)` queue, about 3 | wrong: rescan of the history, more than 45; probe: window copied by a slice per request 27-35 |
| c13 | reference (skip pointers) 0.6; accept: interval map 0.5, sweep with a heap 1.3, recursive lazy segment tree 2.6; probe: segment tree written with a class and dicts 3.9-4.3 | wrong: per-segment loop about 250, list slice per stroke 137, `array('q')` slice per stroke 55 |
| c14 | reference (lazy heap) 0.4; accept: recursive segment tree 2.1, one sorted list kept with bisect 2.2 (probe: 2.3 in ascending order) | wrong: scan of all keys per query, more than 45; cached leader with a rescan when it loses points 131; `max()` over the distinct totals per query 57; probes: best-two cache 174, best-ten cache 36 |
| c17 | 0.14 per run; accept: line-by-line program 0.16 | wrong: walk over all freezes 202 (grader limit 15 s wall) |
| c18 | reference 0.3; accept: lazy member sets 0.4 | wrong: scan of all bans, more than 45; fixed merge direction, more than 200; probes: fixed direction with C-speed set unions 54 (in place) and 114 |
| c19 | reference 0.3; accept: heap sweep 0.5, segment tree 1.9; probes: three more independent solutions 0.3 to 0.6 | wrong: O(n^2) double loop, more than 45; `min()` over a slice of the DP table 108; pruned list searched step by step 79 |

So every correct answer we could think of has a margin of at least 2.3x (the dict-based segment
tree of c13; 3.8x and more for everything in `accept/`), and every too-slow answer in `wrong/` is
at least 4.5x over ("more than 45" means the run was stopped at 45 CPU seconds; every answer
that was run to the end took 55 s or more). Two verdicts are closer than that and are stated here rather than hidden: in c05
the `list.pop(0)` queue passes with about 3x to spare and the window-slice copy fails by 2.7x (both
are O(n * K) at memmove speed; the limit sits between them), and in c14 a cache of the best TEN
keys with a rescan when it runs dry fails by 3.6x (a cache of a few hundred keys would pass - that
is a square-root decomposition, which the limit does not try to forbid).

### Presentation is neither penalised nor rewarded

Each prompt ends with one fixed "Answer format" paragraph per kind. Accepted without penalty: prose
around the code block, a reasoning block with broken drafts in it, a demo under `if __name__ ==
"__main__"`, tuples for lists, any column names in SQL, any whitespace in program output, several
changed files in any order for projects, and for projects the file name written on the line before
the block (the way the prompt shows files), as a markdown heading, or as a bare path comment.
`selftest.py` checks the first two for every task and the file-name renderings for every project;
`accept/` holds answers that differ from the reference in algorithm and in rendering.

## Repairs after the independent attack (2026-12-05)

The reviewer's eleven wrong answers that passed, grouped by defect. Every fix has three parts: a
hidden case (or a scale input) that separates the answer, the answer itself added to `wrong/`
(written as a template, so it exists for every seed), and an assertion inside the generator that the
hidden cases of THIS seed catch it - so a new seed cannot quietly reopen the gap. `selftest.py`
names these answers in `ATTACK_REGRESSIONS` and fails if one is missing or stops failing.

The table records the repairs as they were made to the first release. The task modules of c02,
c03, c08, c12, c13, c14, c18, c19, c28 and c29 were rewritten on 2026-12-08 with seeded rules (the
names of units, stages, tables and statuses among them): the wrong answers named here are still
stored for every seed under the same labels, and `selftest.py` checks that on both sets and on
its fixed seeds, but the numbers of cases and the literal examples in the table are those of the
first release.

| task | what passed | why | repair |
|---|---|---|---|
| c28 | validation after the replay and exclusion rules: superseded replays and matches of excluded teams dropped first, the rest validated | the one case meant for rule 1's "(even if rule 2 or 3 would have discarded that match)" used a different fixture, so nothing superseded the bad match; no invalid match involved an excluded team | 7 hand-written cases (a negative score in a game that is replayed later; a negative score, a self-match and an unknown opponent in games of an excluded team) and 8 random leagues with one such game; 3 wrong answers (validate after both rules, after replays only, after exclusion only) |
| c14 | cached leader, all keys rescanned only when the leader's own points expire (0.11 s) | the single scale input drew keys uniformly from 60,000: the leader almost never lost points | a second scale input in which every tick a NEW key gets slightly fewer points than the one before: the oldest key holding points leads and is the next to lose them, so the leader changes before every query (60,000 rescans of 60,000 keys). The prompt now says "in the worst case" and names this approach as too slow. Also caught: `max()` over the distinct totals per query, a best-two cache. A sorted list kept with `bisect` still passes and is in `accept/` |
| c13 | quadratic repainting into a `bytearray` (4 s of the 10 s) | hidden colors were at most 5, so one byte per piece was enough - and made the C-speed slice assignment fast | colors of the scale input now come from a billion values, the prompt says "a positive integer of any size", small cases with colors 255 to 10^12; wrong answers: bytearray (ValueError), list slice and `array('q')` slice (time limit) |
| c06, c30 | `int(a / b)` for truncating division | no hidden division had an operand of 2^53 or more | c06: 11 or 13 cases with operands of 16 to 36 digits, each asserted in the generator to differ from the float result; c30: a script of 11 big-integer divisions with hand-computed exact values; wrong answer `float_truncation` in both |
| c12 | escapes decoded by chained `str.replace` calls | no hidden string had an escaped backslash followed by `n` or `t` | 7 hand-written cases (`"C:\\new\\table"`, `"\\n"`, `"\\\\n"`, ...), the random strings now contain such pieces; wrong answers for both replace orders |
| c12 | `[ a . b ]` accepted as a header; `1` / `0` returned for the boolean words | no case; `True == 1` under `==` | 3 header cases; the comparison for c12 also compares types; wrong answers `header_inner_spaces`, `bool_as_int` |
| c02 | non-ASCII digits accepted (`str.isdigit`, `int`) | no case for "(ASCII digits 0-9 only)" | 3 cases (Arabic-Indic and full-width digits); wrong answer `non_ascii_digits`. The case table is emitted in ASCII (`\u` escapes) |
| c08 | `1.0rc01` accepted | no case for "stage number without leading zeros" | 4 cases; wrong answer `stage_number_leading_zeros` |
| c29 | "no change" detected by comparing `str(value)` | no script stored `"1"` over `1` | 3 scripts; wrong answer `type_insensitive_change` |
| c03 | `status LIKE '...'` | no row whose status is written in another letter case | such rows in the main fixture and the random ones; wrong answer `status_case_insensitive` |
| c19 | (not blocking) only the useful chains kept, but searched step by step: 0.34 s | random shifts keep that list tiny | a second scale input, a staircase of 75,000 chains none of which makes another useless, plus 75,000 shifts that start in its middle; this also moved `min()` over a DP slice from 1.9x to several times over the limit |
| c18 | (not blocking) fixed merge direction with C-speed set unions: 20 s, 2.0x the limit | margin too thin for a faster host | the hub group of the scale input now has 90,000 bans instead of 60,000 (n = 300,000): 54 s |

Also repaired: `selftest.py --dir D` used to look for `D/gen.py` in its reproducibility check.

What the attack found in the GRADER, which this suite uses for finished answers and does not own,
is listed under "Open points" with what has become of it.

## What the third external review changed (2026-12-06)

| finding / question | what `checker.py` and `gen.py` do now | self-test |
|---|---|---|
| 2.4 The command line took the mean over the tests a model had attempted, complete suite or not. | A model gets a mean (overall and per group) only for a complete run: every test attempted, every cell scored, the same number of samples in every cell. Anything else is printed as `INCOMPLETE: ...` without a mean - the rule `master_table.py` has for the published tables. The CSV has the columns `attempted` and `complete`. A test whose definition carries `"annulled"` is graded and shown but is in no mean and no count. | check 11 |
| 2.4 The listing of lost cells said "cut at the token cap" for every kind of stop. | Every lost sample is listed with its own reason; for one that did not finish it is one of the three reasons in the table under "How answers are verified". | check 11 |
| 2.4 A stale sentence in the checker's description ("of several code blocks the last ones are tried first"). | The description says what the grader does: one block, the last version. | check 10 |
| Question 1: how strict should the rule for unfinished generations be? | In Benchmark v2.0 every unfinished generation fails. | checks 4 and 9 |
| A cell with rows of both layouts (with and without a sample index) ended the command line with a traceback. | It is shown as `?`, reported with its message, kept out of the mean; the exit code is 1. | check 11 |
| Question 13: leaked tasks. | A public and a live seed ("Seeds"). | checks 8 and 12 |

The review of that repair (2026-12-07) found one defect in this suite and left notes:

| finding | what `checker.py` and `gen.py` do now | self-test |
|---|---|---|
| `gen.py` compared path strings, so `--seed 7 --outdir` with the suite folder in another letter case replaced the live set, and `--live --only c05 --outdir` the same way left a live set of one test. | `gen.is_suite_folder` compares the folders themselves; `main` asks it for both refusals and `write` asks it again. A live set of another seed file is not written into the suite folder either; a live seed file holding the public seed is refused. | check 12: the function on other spellings of the folder (case, relative, trailing separator, `x\..`, short name), and `gen.py` run against a scratch copy of the suite |
| The expected "unfinished: ..." reasons of the self-test were built from the checker's own table. | The three reasons are written out in `selftest.py`. | checks 4, 9, 11 |
| The command line ended in a traceback for a results line that is JSON but not an object and for a missing file. | A message and exit code 2. | check 11 |
| A row that names a larger budget than the test was graded like any other and not marked. | Still graded as it stands; listed with both budgets, on the screen and in the CSV. | check 11 |
| A run with one sample in every cell was printed as `complete` although the tests file asks for three. | Still complete, with its mean; the status says both numbers (`complete; 1 sample(s) per cell, the tests file asks for 3`). | check 11 |

## What the fourth external review changed (2026-12-08)

| finding | what the suite does now | self-test |
|---|---|---|
| 3.1 After the season rotation of 2026-12-07, 11 of the 30 live prompts were word for word the public ones: seven task families had one prompt wording, others drew theirs from a handful. | 18 task modules (c02, c03, c05, c08 to c20, c28, c29) were rewritten so that the seed decides rules that the prompt states - the table under "The tasks". `gen.py` guarantees by construction that no prompt, no set of hidden cases and no set of rules of another seed is the public one and, since 2026-12-09, that the public reference answer passes no instance of another seed ("Seeds"); how far the instances of every family differ is measured there, by `selftest.py --width 24`. | checks 13 and 14; check W |
| 3.1 A list of "nine prompts that do not depend on the seed" had been read off one pair of sets and written into this file and into `selftest.py` as a property of the generator; the self-test failed after the rotation. | Neither `selftest.py` nor this file says anything that is true of one live seed only. What is said of the generator is checked on the public seed and on two fixed seeds (`GENERATOR_SEEDS`); the live set is compared with the public one only for what holds for every seed by construction; what is true of the season is printed as a note. | a season rotation leaves the self-test green without an edit ("Evidence that the checks are right") |
| 3.4 A recorded token budget of -1 was read as a cap that every row had reached: every such answer failed as "cut at the token cap". | A recorded budget that is not positive makes a damaged row ("How answers are verified"). | checks 9 and 11 |

The review of that work (2026-12-08) found these defects in this suite:

| finding | what the suite does now | self-test |
|---|---|---|
| Five of the six bug-fix projects (c22 to c26) had one package and one repair for every seed: the repair in the public set passed every instance, and the generator carried the five in a constant of exceptions. In the sixth (c21) the code of the repair was the same for every seed as well; the public answer failed only by the data tables of the file it returns. | Each of the six packages has seeded rules in the files that carry its defects ("The tasks"). `gen.SAME_ANSWER_EXCEPTIONS` is empty. | checks 13 and 14 |
| The third guarantee compared the reference TEXT (and, in six modules, a drawn specification that held names). An instance could have the public rules under other names: the reviewer counted, on 400 seeds per family, 2 to 8 instances whose reference answer was the public one once names were masked (c03, c09, c10, c15, c16, c18, c20), and in one scratch set the unchanged public answer of c10 passed. | Every task module returns `_rules`, its behaviour rules without names and notation; the generator re-draws while they are the public ones and refuses to build a module that names none ("Seeds"). | check 13: made-up families that have the public rules under another name (re-drawn), one set of rules (the build stops) and no rules (the build stops) |
| A check of the self-test could not fail: "at least two prompt texts" over the public seed and the two fixed seeds, where the check before it already demanded that both differ from the public one. | Every family must word its prompt differently under the public seed and under each fixed seed: three texts. | check 13 |
| A recorded budget that is an integer of 400 digits ended `checker.damaged` with an OverflowError and the command line with a traceback; the same digits as text were read as a positive budget. | A number of 10**12 or more is no count of tokens: a damaged row ("How answers are verified"). | check 9 |

The final check of that round (2026-12-09), a rehearsal of a season rotation on a scratch copy of
the benchmark folder, found one more:

| finding | what the suite does now | self-test |
|---|---|---|
| In one scratch season the reference answer of the public set passed c07_crowd_step while every self-test ended with exit code 0. The fixed hidden cases of c07 decided three kinds of conflict and left every other pair of facings to random grids; that the public answer fails a set of another seed was measured, not guaranteed, and for the live set the self-test printed it as a note. | c07 has a fixed hidden case for every pair of facings and three more wrong answers (the priority order with two neighbours exchanged), and its module stops the build when the fixed cases do not decide the priority order. `gen.py` runs the public reference answer against every instance it draws, in all 30 families, and draws again when it passes ("Seeds"). Both sets were generated again; only c07 changed in them. | check 14: on the two sets on disk and on the fixed seeds a check, no longer a note; the generator's control; made-up families whose hidden cases do not tell their rules apart (re-drawn by the real grader; the build stops) |

## What the external audit of 2026-12-11 changed

The external audit of the public repository (2026-12-11) found these defects in `checker.py`
and `lib/harness.py`. None of them changes a verdict on a row the v2 runners write: every such
row names its budget, records `ok_http` true for an answer, and has an object for `meta`; the
tests files are the same, byte for byte (the hidden tests embed `lib/harness.py`'s prelude, and
the prelude is not changed). Each repair has a check in `selftest.py` (`check_audit_1211`, run
with the command line checks).

| finding | what `checker.py` and `lib/harness.py` do now |
|---|---|
| 4.1 `checker.py results.jsonl tests.json` (the order of the text checker) overwrote the tests file with the CSV table; the table was joined with commas by hand, so a model name with a comma shifted its columns. | The files are told apart by their names, in any order; a table to write that ends in `.json`/`.jsonl` or is a file read is a usage error (exit code 2); the table is written with the `csv` module to a temporary file and moved into place ("Commands"). |
| 4.3.a A row whose `meta` is not an object ended `score()` and the command line in an `AttributeError` of `bench/scoring.py`. | The cell is not scored, by name (`?`, exit code 3); `grade_one` raises `UnreadableRow` with the reason, so `bench\v2\aggregate.py` stops with the message rather than counting a sample nobody graded. `damaged()` is not changed: it is the same in the five checkers. |
| 4.3.b `grade_one` passed a row with `ok_http` false when it carried a full answer (a direct call; neither `bench/scoring.py` nor `aggregate.py` hands such a row on). | Such a row holds no answer: `no answer (transport failure or empty response)`, first of all questions - as in the reasoning and text checkers. |
| 4.3.c `stop_kind` named such a row `cap` or `length` when its token count or stop reason said so; `aggregate.py` counted the sample as "no answer" and as an unfinished generation. | `stop_kind` is None for a transport failure, in the four single-turn checkers: a row with `ok_http` false, and (second review of 2026-12-11, the rule `bench/scoring.py` follows since its own repair) a response that begins with `ERROR:`; `grade_one` answers "no answer" for both. A response with text, no positive token count and a stop reason other than `stop` (`error`, `unload`, ...) is aborted, as `bench/scoring.py` reads it since that repair (until then: finished, and graded). |
| 4.3 A finished row that names no token budget and carries a v1 tier was held to the test's budget here and handed to `bench/grader.py` as it was; `bench/scoring.py` read it under the tier's budget (20,000 tokens for `new`) and erased an answer of 25,000 tokens. | `bench/grader.py` gets such a row with the budget this file used (`meta.num_predict` = `budget_tokens`); a row that names its budget is handed on unchanged. The check grades a reply with prose before its code, which fails when the row is handed on as it was (second review of 2026-12-11: a reply that opens with a code fence is graded whole by `bench/grader.py` even when it is read as cut, so the first form of the check passed on the code before the repair). |
| 4.3.e A cell of an annulled test that could not be scored made the run INCOMPLETE and set the exit code. | It is listed with `(an annulled test: in no count)` and counts nowhere. |
| 4.3.f The order of the questions differed between the checkers. | Transport failure, damaged row, unfinished generation, empty response - the same order in the four single-turn checkers. |
| 4.3.i The exit codes differed between the checkers (here 1 for an unscored cell and 2 for an unreadable file; reasoning and text 3 and 1). | One scheme: 0, 1 nothing scored, 2 wrong command line, 3 a cell not scored ("Commands"). |
| 6.1.g `lib/harness.py: cases_block` dropped the keyword arguments of a case, while `failed_cases` passed them. No task was affected: no task that calls `cases_block` gives any (c27 and c28 build their own tables). | A table in which a case has `kwargs` carries them in a fifth field and passes them to `_T_run`; a table without them is written exactly as before, so every tests file stays the same. |

Not changed, and why:

* **6.1.h `_T_digest` raises on `inf` and `nan`** (`OverflowError`, `ValueError`). The expected
  digest of every scale case is finite - the generator computed it - so an answer whose result
  holds `inf` or `nan` is wrong and fails either way; only the reason is a traceback of the
  hidden test instead of a wrong digest. The function is part of the prelude that every hidden
  test embeds: a change would change the content, and the fingerprint, of the public and the
  live set while Benchmark v2.0 is being run on the live set. It is listed under "Known issues"
  and is to be repaired with the next generation of the sets.

`python -B selftest.py` after the second review of these repairs, run on 2026-12-11 in copies of
the repository that hold the public set only (no live set): `SELFTEST OK`, exit code 0, 159 named
checks, both with the files of commit 931675d beside it and with the repaired `bench/scoring.py`,
`bench/grader.py` and `bench/response_norm.py` (where the stop-kind check compares with the
repaired `scoring.stop_kind` directly; with the older one it names the rows it holds to the rule of
the repair); the public set generated again is the same, byte for byte.

## Originality, and replacing a leaked instance set

* No task is a named problem. Each is a specification invented for this suite, usually a familiar
  technique placed inside rules that a memorised solution does not satisfy: an expression evaluator
  whose precedence table is drawn from the seed and contradicts ordinary arithmetic (c06), a rate
  limiter where rejected requests leave no trace (c05), a union-find whose groups inherit bans
  (c18), an interval cover with a handover overlap and costs (c19), a league table whose tie-break
  is deliberately not the recursive one of real competitions (c28), a version scheme that says
  "follow these rules, not those of an existing packaging tool" (c08).
* Nearest published relatives, so that nobody has to rediscover them (the reviewer's list): c19 is
  the closest to "a classic with a twist" - weighted interval cover as in USACO "Cleaning Shifts" /
  POJ 3171, here with a handover overlap `H` and half-open shifts; c18 resembles LeetCode 2076
  (friend requests with restrictions), here with bans arriving online and a near-linear
  requirement that the published brute force does not meet; c11 follows the worker-scheduling
  pattern of Advent of Code 2018 day 7; c13 is interval painting, c20 "gaps and islands", c05 a
  sliding-window limiter, c29 and c30 the interview-style transactional store and spreadsheet. In
  each of them the rules that decide the verdict (boundaries, tie-breaks, error order) are this
  suite's own and seeded.
* Parameters that decide the correct answer are seeded: comparison directions, index bases, window
  and expiry boundaries, priority orders, operator tables, input and output formats, the order of
  fields, columns and rows, comment and separator characters, all tariff numbers. A solution
  copied from the public instance fails on another seed's instance - the generator runs it
  against every instance it draws, and "Seeds" has the measurement.
* Hidden cases never appear in the prompt, and the examples in the prompt are not sufficient to
  pass: every task has wrong answers on file that satisfy the examples and fail hidden cases.
* If the live set leaks: a new integer in `seed_live.txt` and `python gen.py --live` give a new
  instance set of the same families, with other examples and other hidden cases and, for most
  tasks, other rules. What the generator guarantees is the difference from the PUBLIC set. The
  difference from the leaked set is left to the draw: a family with few rule sets can draw the
  rules of the leaked season again (c02 and c23, the families with the fewest, have seven rule sets
  besides the public one; "Open points").
* What a new seed does NOT change is the task family itself ("Seeds", "What the seed does not
  protect"). A model trained on many seeds of this suite would learn the families; that needs new
  task modules, not a new seed.

## Evidence that the checks are right

`python selftest.py` verifies, for each of the two instance sets on disk:

1. the contract (30 tasks, 20 / 6 / 4, uniform budget, `num_ctx` covers prompt + budget, what the
   set says about its seed);
2. every reference passes through `checker.grade_one`, in a row of a finished generation and
   inside reasoning + prose;
3. no delivered answer (empty, reasoning only, prose only) fails;
4. the reference answer of every task FAILS in a generation that did not finish, with the reason
   that names the kind of stop (cap, length, abort);
5. every wrong answer of the set fails - the mistakes models make: boundary comparisons, index
   base, wrong tie-break, floor or float instead of exact truncation, missing empty case, one of
   two defects repaired, the shown test special-cased, a dropped rule, the reference with one rule
   of another instance, quadratic where n log n is required (those must fail by the time limit,
   not by accident);
6. every other correct answer of the set passes;
7. the 20 answers of `ATTACK_REGRESSIONS` - what passed the first release, and its close variants -
   are among the wrong answers (and so fail under 5), the slow ones marked to fail by the time limit;
8. the generator reproduces every generated file of the set byte for byte from the set's seed,
   and the live set holds the value of its seed nowhere;

and once: the checker's reading of "unfinished" against `bench/scoring.py` and without the
benchmark modules, the length stop under its other fields and words, the damaged row and the
recorded budget that is not positive (9); the one-block rule on one task of each kind (10); the
command line - among its cases rows of the other instance set and of another live set, refused
with their number, a cell with a damaged row, and a results file whose rows record a budget of -1
(11); what `gen.py` refuses to do, with the fingerprint in the seed entry of a live set and the
line about re-drawn tasks (12); what a set of another seed never shares with the public one - on
the two sets on disk, on live sets of two fixed seeds (`GENERATOR_SEEDS`), where every family
must also word its prompt differently under each seed and every task module must name its rules,
and on made-up task families that force the re-draw, the loud failure and the exemption - and
that this file names every exempt family in a paragraph about its constant (13); and that no
reference answer of the public set passes a set of another seed - graded on the two sets on disk
and on the two fixed-seed sets for every family, with the generator's own control (the same
answers pass the public instance) and its re-draw tried on made-up families whose hidden cases
do not tell their rules apart (14); and c07_crowd_step by exhaustion - in every ordered pair of
its 48 rule sets the reference answer of one fails a fixed hidden case of the other, with the
control that this is not so without the six cases of two walkers (15).

The five families widened on 2026-12-09 are checked by exhaustion in the same way, once each:
in every ordered pair of the rule sets of a family the reference answer of one fails a FIXED
hidden case of the other, so that no draw of the random part of a hidden test is needed to tell
two rule sets apart. Each check has a control of its own:

* c12_config_parse (15-c12) - its 48 rule sets under two notations, that of the public instance
  and one that differs from it in every sign and word (2,256 ordered pairs under each); the control: the
  fixed cases which read the same in all 48 instances tell no pair apart.
* c21_proj_zones (15-c21) - its 36 rule sets are built with the same tables; eight fixed hidden
  cases stand at the head of every hidden test, the first about the longest prefix, each of the
  seven others there for one of its three choices; in every one of the 1,260 ordered pairs the
  reference answer of one passes the first case of the other and fails one of its seven others;
  without the cases of one choice exactly the pairs that differ in that choice alone pass; in
  all 36 instances every stored wrong answer fails a fixed case - the four that leave the lookup
  wrong fail the first - and the stored other correct answer passes all eight; one row of the
  table and the four answers with a wrong lookup are graded by `checker.grade_one` as well.
* c25_proj_template (15-c25) - 48 rule sets, each with 11 fixed hidden cases that hold no seeded
  word (2,256 ordered pairs); the control: without the fixed cases of one rule, exactly the pairs
  that differ in that rule alone pass; and the reference answer of the public instance, graded by
  `checker.grade_one` against one instance of every rule set, passes its own rule set and no
  other.
* c26_proj_matching (15-c26) - 72 sets of rules, nine fixed cases at the head of every hidden
  test (5,112 ordered pairs); the control: the pairs which differ in the trade price alone pass
  without the two cases of a limit order that crosses at other prices than its own; and the
  reference answer of the public instance, graded by `checker.grade_one` against one instance of
  every set, passes the one of its own set of rules and no other.
* c01_quota_breach (16) - 32 rule sets, 992 ordered pairs, for two draws of the names and
  amounts; the control: this is not so without the two cases named "order of the result".

Four of the five checks also hold the public instance to the set of rules it had before the
family was widened (16, 15-c12, 15-c25, 15-c26; "The public instances of the families widened on
2026-12-09" under "Seeds" says why, and why c21 is not among them). Check 16 also runs the
answer that lay in `ref_public/` before that day against the fixed cases of all 32 sets of c01:
it passes those of the public set alone. Which set the public seed draws depends on the sequence
of the values in a module's tuples of rule values - in c01 `COMPARE`, `FIRST_POSITION`, `ORDER`
and `TUPLE` -; the sequences are chosen for this, and each of the four checks fails when a
change gives the public instance another set of rules. A change of a sequence that leaves the
public seed on its set is not noticed by them.

`python selftest.py --width 24` is a mode of its own (check W) and no part of that run: it
builds the sets of the 24 fixed seeds 910000 + 7919*k and holds each against the public
instance - "Seeds", "How far the instances of a family differ, measured", says what it requires
and prints. It reads "the same as the public one" and "the public answer passes" through the
function the ordinary run uses for its two fixed seeds (`held_against_public`), so the two
cannot come to mean different things.

Inside the generator, before anything is written, a task module checks the instance it is
building and stops the build when a check fails; the module docstrings in `tasks/` say which
checks each one makes. In kind: the reference of an algorithmic task is compared on the hidden
cases with something written independently - a brute-force oracle or a simulation that knows
nothing of the intended algorithm (c05, c06, c13, c14, c17, c18, c19), a second implementation
(c02, c08, c10), for SQL a computation outside the query (c03, c09, c20); c19's two scale answers
are confirmed by two other algorithms; hand-checked expectations are asserted for the rule cases
of the specification modules; the stored wrong answers of the 18 modules rewritten on 2026-12-08
and of c06 and c30 - the merely slow ones apart - are run against the hidden cases of the seed
being built and must be caught; and for each project the visible test is really run on the
defective package (its output in the prompt is that run), on the repaired package, and the hidden
test on both.

Four of the five families widened on 2026-12-09 also run, on the fixed hidden cases of the
instance being built, the reference answer of each of their other rule sets, and each must fail
one of those cases. c01: 31 other sets; its stored wrong answers must each fail a fixed case too.
c21: 35 other sets, the repaired file of each written with the tables of the instance; it must
pass the first case, the one about the longest prefix, and fail one of the seven others; the
instance's own repair must pass all eight; each stored wrong answer must fail a case - the four
that leave the lookup wrong the first case, the three with one rule of another rule set a later
one -; and the whole hidden test is run on the stored other correct answer. c25: 47 other sets.
c26: 71 other sets; each stored wrong answer must fail one of the nine fixed cases, and the
repair of the instance must pass them all. c12 does not run the other 47 sets inside the
generator; check 15-c12 of the self-test does.

Two more checks were done by hand on the FIRST release and are not part of the suite. The builder
solved nine tasks (c22-c30) again from the prompt text alone; all nine passed at the first
attempt. The reviewer solved all 30 from the prompts alone (and ten of them a second time); all
40 answers passed the first release and all 40 still passed the instance set as repaired on
2026-12-05, while the reviewer's eleven passing wrong answers then all failed. That was the
evidence that the specifications were complete and unambiguous. It does not cover the 18 task
modules rewritten on 2026-12-08, nor the six bug-fix projects, whose rules were seeded that day.
Nor does it cover what five families got on 2026-12-09, when they were widened: in
c01_quota_breach two more seeded rules (what the result is ordered by; the form of a result
tuple), in c12 three (a trailing comma, a key that is assigned again, the parent tables of a
header), in c21 a second error class, a fourth normalise rule and the rule for a postcode that
is not a str, in c25 three of its five rules, in c26 the trade price, a third form of an entry
of `levels()` and the order of its list.
For 14 of the 18 the reviewer of that work reports answers written from the prompts of one
scratch set (seed 910000) alone - c02, c03, c05, c09 to c11, c13 to c20 -, all passing at the
first attempt. That was before the text of c18 and c19 got its two repairs of 2026-12-09
("Open points"). c01, c08, c12, c28, c29 and the six projects as they are now have not been
solved from the prompt alone by anyone who had not seen the modules ("Open points").

What was run on the morning of 2026-12-09, besides the width check of that morning under "Seeds". All
four items were run with the generator and the task modules as they were that morning: before
five families were widened (c01, c12, c21, c25, c26) and before the text of c18 and c19 was
repaired. The fingerprint of the public set and the numbers of wrong answers in these items are
those of that morning. The first three items were also run with the checker and the self-test as
they were before their last changes of that morning (a token count below zero is a
damaged row, and check 15; then, in the self-test alone, the `--width` mode, for which the
comparisons of checks 13 and 14 on the fixed seeds moved into one function). The last item was
run after those changes:

* A season rotation on a copy of the benchmark folder: no seed file, `gen.py --live` in the five
  suites - which draws a fresh seed -, then the self-tests, with no file edited. `selftest.py`
  ended with `SELFTEST OK` and exit code 0. In that live set (`live-f427892e2123`) all 30
  references pass, all 264 wrong answers fail, all 11 other correct answers pass and no reference
  answer of the public set passes a task; the generator had drawn three tasks again, each for the
  rules of the public instance. In the public set (`448a4e483027`) all 30 references pass, all
  263 wrong answers fail and all 11 other correct answers pass. Earlier rotations: two on
  2026-12-08 with the files of that day, and on 2026-12-09 three scratch seasons of a rehearsal
  made before the generator ran the public answers - in the first of them the public answer of
  c07 passed.
* `selftest.py --dir D --fast` on two of the 24 measured sets (seeds 910000 and 1092137), built
  with `gen.py --seed N --outdir D`: `SELFTEST OK` for both - 30 references pass, 262 and 261
  wrong answers fail, 11 other correct answers pass, the 20 answers of `ATTACK_REGRESSIONS` are
  present and fail.
* c07 on the seeds 910000 + 7919*k, k = 0 to 1999, built in memory: no instance passes an answer
  that has the priority order wrong and everything else right (46,000 such answers), and none
  passes the reference answer of the public instance.
* With the files as they were that morning: `python -B selftest.py` in this folder
  (314 seconds), `SELFTEST OK` and exit code 0. Its check 15 is c07 by exhaustion: 48 rule sets with 24 fixed hidden cases
  each, 2,256 ordered pairs of different rule sets, and none in which the reference answer of
  one passes every fixed case of the other (152 without the six cases of two walkers that
  claim one cell).

What was run in this folder on the evening of 2026-12-09, with the files as they are: the five
widened modules in place, the text of c18 and c19 repaired, the five new checks in
`selftest.py`. The grading host ran other jobs at the time, and every command that takes
`--jobs` was run with `--jobs 2`. With the default of four jobs the two self-test commands were
not timed after the widening.

* `python -B gen.py --public`, exit code 0: the public set has the
  fingerprint `feea79ed7a20` (`448a4e483027` before), 30 tests, `num_ctx` 36864. In
  `ref_public/` three files changed, those of c21, c25 and c26; the other 27 are byte for byte
  the files of before, the reference answers of c01, c12, c18 and c19 among them.
* `python -B gen.py --live`, exit code 0. The live seed was NOT rotated: it
  is the seed of the morning. The tasks changed, so the set is another one and its seed entry is
  `live-8c71a98ed226` (`live-a7dfe984b2b6` before). The generator drew one task again, for the
  rules of the public instance, and none because the public answer passed it. The GPU
  machine kept the set of before, and the main run of this season was run on it; the
  owner decided on 2026-12-13 to keep it for all models of that run (`bench/v2/README.md`,
  "The task sets of this run").
* `python -B selftest.py --jobs 2` (473 seconds), `SELFTEST OK` and exit
  code 0. Live set: all 30 references pass, all 279 wrong answers fail, all 12 other correct
  answers pass. Public set: all 30, all 280, all 12. The generator reproduces both sets byte for
  byte. The checks by exhaustion: c07 as above; c12 - 48 rule sets with 79 fixed hidden cases
  each, 2,256 ordered pairs under each of two notations, none passes, at least 3 fixed cases
  tell a pair apart; c21 - 36 rule sets with 8 fixed cases, 1,260 pairs, none passes (72, 108
  and 72 pass without the cases of the no-match rule, of `normalise()` and of the rule for a
  postcode that is not a str); c25 - 48 rule sets with 11 fixed cases, 2,256 pairs, none passes
  (48, 48, 48, 48 and 96 pass without the cases of one of its five rules); c26 - 72 sets with 9
  fixed cases, 5,112 pairs, none passes (216 pass without the two trade-price cases); c01 - 32
  rule sets with 11 fixed cases, 992 pairs in each of two draws, none passes (32 pass without
  the two cases named "order of the result").
  The same command was run a second time (494 seconds), after the run times in
  the head docstring of `selftest.py` had been changed: `SELFTEST OK`, exit code 0, the same
  counts. This file was edited after both runs. The self-test reads it for one thing only, the
  families named in two constants of `gen.py`, and both constants are empty.
* The width check: under "Seeds".
* The answers that were public before the widening against both sets of today: under
  "Seeds", "The public instances of the families widened on 2026-12-09".
* The two repairs of task text (c18, c19; "Open points"), by a script outside this
  folder: for the public seed and 12 seeds more, each task built from the same stream by the
  module as it was and by the module as it is. The prompt differs by the repaired sentence and
  by nothing else (c18: 125 characters longer, c19: 199); hidden cases, reference answer, wrong
  answers, other correct answers and rules are the same in all 26 pairs of builds. The new
  sentence of c19 was checked on the 884 hidden cases of those 13 instances that have at most 12
  shifts (in 827 of them a shift may follow a shift that starts later) and on 40,000 random
  inputs: the cheapest roster with the shifts in any order of start, the cheapest roster with
  the shifts in order of start, and the stored expected value are the same in every case.

Run on 2026-12-09 in working copies of this folder, by the engineers who widened the five
families and by their reviewers; each copy held one widened module and a made-up number in the
place of the live seed. These runs were not repeated in this folder:

* c12: all 256 notations with all 48 sets of rules, 12,288 formats built by the module: of
  577,536 ordered pairs of different rule sets none passes on the fixed cases; the reference
  answer of the public instance fails a fixed hidden case of each of the 12,287 other formats.
* c21, by the grader (`checker.grade_one`): one instance of each of the 36 sets of rules, built
  from one stream so that the 36 packages hold the same tables. Of the 1,260 ordered pairs of
  different sets none passes; in every one of them the reason the grader gives names one of the
  seven fixed cases about the rules, with the call, and never the first case; each of the 36
  references passes its own hidden test. All 252 stored wrong answers fail: for the 144 that
  leave the lookup wrong the reason is the first fixed case with its postcode, for the 108 with
  one rule of another set it is a case of that rule. The 36 stored other correct answers pass.
  So does the shortest repair, one changed line of the defective file, which is stored nowhere
  (36 gradings). On the seeds 910000 + 7919*k, k = 0 to 299, drawn as `gen.py` draws a task: 300
  different prompt texts; each of the 35 sets of rules besides the public one is drawn, 2 to 16
  times; 14 instances were drawn again, each because its first draw had the rules of the public
  instance; the reference answer of the public instance passes none of the 300.
* c25, by the grader: one instance of each of the 48 sets, 2,304 gradings: the 48 references
  pass their own hidden test, the 2,256 others fail, and the first failure the grader names is a
  fixed case in all of them. On 240 seeds (910000 + 7919*k) drawn as `gen.py` draws a task: 47
  different sets of rules, all but the public one; the reference answer of the public instance
  passes none; nor does the answer that was public before the widening.
* c26, by the grader: one instance of each of the 72 sets, 5,760 gradings: the 72 references
  pass their own hidden test; of the 5,112 ordered pairs of different sets none passes, and the
  reason the grader gives names one of the nine fixed cases in each; all 576 stored wrong
  answers fail. These runs were made with the module as its engineer delivered it, before the
  sequence of the values of two rules was changed at the merge ("Seeds"): the 72 sets of rules
  and their answers are the same, which seed draws which set is not.
* c01: the 32 rule sets through the grader - 32 references pass, 256 stored wrong answers fail
  (8 per set); an answer that reads the four rules off the WORDS of the prompt, and not off the
  drawn rules, agrees with every hidden case and with the example of the prompt for all 32 sets
  in 40 draws each (43,520 cases). It was written by the engineer who had written the module.

Run on 2026-12-08 and not repeated. Of the six project modules c21, c25 and c26 have been changed
since: they were widened on 2026-12-09, and the 6, 4 and 4 sets of this item are those of the
modules of 2026-12-08 (what was run for the widened modules is in the two paragraphs above):

* The repairs of the six bug-fix projects, one set of rules against another: one instance of every
  set of rules of each project was built (6, 9, 8, 12, 4 and 4 sets) and the reference answer of
  each was graded against the hidden test of every other instance of its project - for c21 with
  the data tables of that other instance put in, so that only the rules differ. Of the 314 ordered
  pairs none passes; each reference passes its own hidden test.

## Open points

* **No calibration.** The ladder above is intent. After the first runs, look at the k = 3 pass
  rates per task: a task above 0.9 for most 27B models belongs to the sanity group, and a task
  nobody passes should be read (via the grader's reason strings) for a rule that is harder to
  understand than intended. If the best models come out above about 0.85 overall, the d5 group
  needs more members. The pilot of 2026-12-09 (three models, one sample per cell, on the live
  set of that morning) was a test of the stand and is no calibration. Its rows carry the seed
  entry `live-a7dfe984b2b6`; the command line of `checker.py` refuses them against the live set
  of today.
* **The rules of the six bug-fix projects were seeded on 2026-12-08** (c21 to c26; "The tasks").
  Nobody who had not seen the modules has solved these six statements from the prompt alone, and
  the difficulty of the variants is unmeasured. Some sets of rules are the unusual ones on
  purpose - a filter chain applied right to left, a partly filled order that goes to the back of
  the queue, amounts with the minus sign at the end -, so that a model has to follow the
  docstrings against habit. Read the first failures on these six tasks for a rule that is harder
  to understand than it should be.
  Three of the six were widened on 2026-12-09: c21 from 6 to 36 sets of rules, c25 from 4 to 48,
  c26 from 4 to 72 ("The tasks"). Nobody has solved a statement of the wider families from the
  prompt alone, no model has run on them, and that each is as hard as it was is not measured.
  c21 got a second error class for a postcode without a prefix, a fourth normalise rule (digits
  only), and a rule for a postcode that is not a str. The defect and its repair are as before; the
  reference answer has 32 to 36 lines where it had 30 to 32.
  When an answer to c21 fails at one of the eight fixed hidden cases, the grader's reason names
  the case and shows the call. `fixed, longest prefix` is a postcode of digits that got the
  wrong zone, the same under every set of rules: the stored answers that leave the lookup wrong
  all fail there. `fixed, normalise`, `fixed, no match` and `fixed, not a string` are named for
  a rule of the instance; an answer fails there first only if it passed the first case.
  The 36 sets are not equally strict against a careless repair, one that finds the longest
  prefix and leaves something out (answers written for this on 2026-12-09, stored nowhere,
  graded in one instance of every set). A repair without the lines for a postcode that matches
  no prefix passes in the 12 sets that raise LookupError when it ends in `ZONE_PREFIXES[None]`
  (a KeyError is a LookupError), and in the 12 sets that raise ValueError when it takes `max()`
  of the matching prefixes (`max()` of nothing raises ValueError); in the 12 sets with a default
  zone neither passes. A `normalise()` written again without the line for a postcode that is not
  a str passes in 6 to 12 of the 12 sets that raise TypeError, by how it is written: in 6 when
  it goes through the postcode character by character (letters and digits, or digits only), in
  all 12 when it uses `re.sub`, which raises TypeError for an int by itself. Before the widening
  the first way passed in 3 of the 6 sets and the second in none. All of this agrees with the
  docstrings, so no wrong answer passes; but read a pass rate of one set of rules with these
  counts. And a lookup that tries the first four, three, two and one characters of a postcode
  passes all 36 instances, because no table of the family holds a prefix longer than four
  characters; it was so before the widening (seen by the reviewer of the widened module).
  c25 got three more seeded rules (positions in a string, the `length` of a missing value, a
  None item in a joined list). Its prompt has 11,697 to 12,054 characters (11,449 to 11,655
  before); it is the longest prompt of the suite.
  c26 got the price a fill trades at, a third form of an entry of `levels()` and the order of
  its list. A fill at the price of the incoming order, or at the lower or the higher of the two
  prices, is another rule against habit: 54 of the 72 sets have one of these three. In the 36
  sets where a partly filled order keeps its place, the defective line of `matcher.py` carries
  the comment `# put the remainder back into the queue`, and the prompt asks for a package that
  behaves as its docstrings and comments specify: that comment speaks for the defect. It was so
  before the widening (seen by the reviewer of the widened module).
* **Four of the statements rewritten on 2026-12-08 have not been solved from the prompt alone**
  (c08, c12, c28, c29; for the other 14 see "Evidence that the checks are right"). The rewritten
  modules state every seeded rule in the prompt as far as their authors and the checks inside the
  generator can tell, and the hidden cases are computed from a reference that is checked against
  an independent implementation or against hand-written expectations. Solve these four, and the
  six projects, from their prompts before the first run: a rule the hidden cases rely on and the
  prompt does not state is a defect of the task, not a failure of the model.
  c12 got three more seeded sentences on 2026-12-09 (a trailing comma in a list, a key that is
  assigned again, the parent tables of a header: 48 sets of rules where it had 4). A second
  parser, written from the sentences of the prompt and built another way, passes every hidden
  case of all 12,288 formats (1,142,784 cases, in a working copy). The engineer who widened the
  module wrote it: it shows that prompt, reference and hidden cases agree, and it is not a
  solution by someone who had not seen the module.
* **c01_quota_breach as widened on 2026-12-09 has not been solved from the prompt alone** by
  anyone who had not seen the module. Its statement holds two more seeded rules than before: what
  the result is ordered by, and the form of a result tuple. What was measured instead, by the
  engineer who widened it and had written the module: an answer that reads the four rules off the
  WORDS of the prompt, and not off the drawn rules, agrees with every hidden case and with the
  example of the prompt for all 32 sets of rules in 40 draws each (43,520 cases). The generator
  checks no second implementation for c01. The level of the task was kept at 1; no model has been
  run on it, so whether it is still as easy as before is not measured. Solve c01 from the prompts
  of several sets of rules together with the four statements and the six projects named above.
  One wording to watch (seen by the reviewer of the widened module): in the 4 sets of rules with
  `(position, user)` tuples ordered by user name, ascending, the prompt says "Order the list by
  `user`, ascending (ordinary string order, as `sorted()` gives it), whatever the positions are",
  and `sorted()` applied to that list orders it by position. The rule is stated; read the first
  failures of c01 under these sets.
* **Two task texts were repaired on 2026-12-09, after the audit of the pilot.** c18_merge_ban:
  the performance paragraph named "all bans of a group for a single operation" among what is too
  slow, and the reference answer does just that on a merge, for the group with the smaller set of
  bans. The paragraph now says "on every operation", and that the work of all operations
  together has to be near-linear while a single operation may take longer than the others.
  c19_shift_cover: the definition of a roster did not say whether its shifts go in order of
  start, and two models of the pilot spent their budget on that question. One sentence now says
  that they need not, and that among the cheapest rosters there is always one whose shifts are in
  order of start. Rules, hidden cases and reference answers of both tasks are as before
  ("Evidence that the checks are right" has the check). The other findings of that audit are not
  part of this change.
* **`_rules` is declared, not derived.** A task module says which of its seeded choices are
  rules. If it leaves out a choice that changes the answer, instances that differ from the public
  one in that choice alone count as having its rules and are drawn again for nothing. If it holds
  a choice that does not change the answer (c20, corrected on 2026-12-08: "Seeds"), an instance
  can have other declared rules than the public one and ask for the same answer. A value that is
  only another word for one rule belongs to the names: the answer of c14 for an empty board is
  None or a text, and its two texts count as one rule. Since 2026-12-09 the generator runs the
  public answer against every instance it draws, so an instance of the second kind is drawn again
  when the public answer passes it AS IT STANDS. It is not caught when the instance also has
  other names - functions, tables, columns, events: the public answer then fails on the names
  and would pass with them exchanged. That case still rests on the declarations and on
  measurement: on 2026-12-08, for 400 further seeds per family, the reference answer with its names masked was
  compared with the masked public reference (the reviewer's script). No instance was equal to it
  in c01, c02, c03, c04, c05, c06, c07, c08, c09, c11, c12, c13, c14, c15, c16, c17, c18, c20,
  c27, c28, c29 (c01 and c12 with their modules of that day: both were widened on 2026-12-09 and
  the survey was not repeated for them; for the widened c12 the reference answer of the public
  instance was run against all 12,287 other formats of the family in a working copy and fails a
  fixed hidden case of each). In c10 (5 instances) and c30 (42 instances) there were; every one of them differs
  from the public instance in a rule whose value the reference answer holds as a text, which that
  mask hides - in c10 the start facing; in c30 the function set and the last column of the grid -,
  and the unchanged public answer fails each of them. c19, whose instances take seconds each to
  build, was surveyed the same day on 100 seeds instead of 400: no instance was equal to the
  masked public reference, and the unchanged public answer passes none of the 100. Not surveyed:
  the six projects, where no mask applies.
* **The intended difficulty of the rewritten tasks is unmeasured.** Their levels were kept. Each
  rewrite added seeded rules of the kind the task already had (a boundary, a direction, an order,
  a format), so a prompt now states more rules than before.
* **A new season is guaranteed to differ from the public set, not from an earlier live set.** A
  family with few rule sets can draw the rules of an earlier season again; `gen.py` takes no list
  of retired seeds to keep away from.
* **Few rule sets in some families.** c02 and c23 have 8 sets of rules, c04 and c22 have 9, c24
  has 12. Their prompts differ in every measured set because the example and the data are
  seeded, and the re-draw keeps the public rules away, but a live season of a family with 8 sets
  of rules has one of only 7. Until 2026-12-09 five families had fewer: c01, c12, c25 and c26
  had 4 sets of rules and c21 had 6. They were widened that day to 32, 48, 48, 72 and 36 (c12
  has 12,288 formats = 256 notations x 48 sets of rules; its comment, separator, quote and
  boolean words are notation, not rules). Over the 24 fixed seeds they show 18, 19, 20, 21 and
  18 different sets of rules ("Seeds").
* **What the attack of 2026-12-05 found in the grader, and where it stands** (measured on
  2026-12-06 with the grader as it is now): several code blocks are no longer several attempts -
  the grader runs one block, the last version of the solution ("How answers are verified"); an
  answer that prints `OK_VERIFIED` and calls `os._exit(0)` at import fails (`exit 0`); the fence
  info string `` ```python:pkg/file.py `` is read as the file name and the multi-file project
  references pass with it (c23-c26).
* **A row cut at the token cap fails, always** - also when a complete, correct block stands in
  front of the runaway text. That is this suite's rule, not an accident of presentation.
* **A generation that stops by itself exactly at the budget** (its `eval_count` equals the
  budget) is read as cut at the cap and fails. The row cannot tell the two apart.
* **Verification time.** A reference needs a few seconds at most (the bound is 20 s; in the two
  rotation runs of 2026-12-08, on a host that ran other jobs, the slowest one took 1.7 s). An
  answer that runs into a scale limit uses 10 s of CPU, which is more wall-clock time the busier
  the host is; the grader's 60 s per run is the backstop, and `selftest.py` accepts either as the
  expected failure of a slow answer.
* **Each tests file is about 2 MB**, most of it the literal input and expected output of c17's
  scale case (the stdio verify type has no generated inputs); the size depends on how the
  instance writes its intervals. Windows PowerShell 5.1.26100 on the grading host read a tests
  file of that size with ConvertFrom-Json (tried on the first release).
* **The timing table under "Why the limits are CPU time" was measured on the first release.** The
  modules of c05, c13, c14, c17, c18 and c19 were rewritten on 2026-12-08; the sizes of their
  scale inputs are unchanged, but the CPU seconds were not measured again with the limit lifted.
  What was checked on 2026-12-08 is the verdict: in both sets every stored correct answer passes
  and every slow answer fails by its time limit.
* **`bench_v2.ps1` reads `tests.json` of a suite**; running a model on the public set needs that
  runner to be pointed at `tests_public.json`.
* **The scale cases depend on CPython speed.** They were sized on Python 3.14 on the grading host;
  on a much slower interpreter the margin of the slowest correct answers (c13: segment trees)
  shrinks. If c13 shows "TimeLimit" for answers that are O(m log m), raise `SCALE_LIMIT_S`.
* **A CPU-time limit does not stop a sleeping or blocked answer**; the grader's 60 s wall-clock
  timeout does.

## Known issues

The audit of the pilot rows of 2026-12-09 confirmed these defects of the present checks. They are
open in this version. A stricter reading is to come with the new scoring rule (`../README.md`);
the version of 2026-12-09 changed neither `checker.py` nor a task for them, and the repairs of
2026-12-11 ("What the external audit of 2026-12-11 changed", above) leave them as they are.

- **A finished row that holds only reasoning is graded on its drafts.** When the engine's answer
  field comes back empty and the runner stores the reasoning in its place, `bench/grader.py`
  (`answer_text`, rule 2d) grades a finished row like a delivered answer: it runs the last code
  block of the reasoning. A draft the model never delivered can then pass, although "How answers
  are verified" says that a reply with no delivered answer fails. No pass of the pilot rests on
  it.
- **`c18_merge_ban`: the scale input does not test two large groups.** The prompt asks that the
  work of all operations together be near-linear. An answer that is quadratic when two large
  groups meet again and again still passes, and `accept_public/c18_merge_ban__lazy_member_sets.py`
  is such an answer, kept as one that must pass. A too-slow answer can pass.
- **`c12_config_parse`: an empty list with blanks between its brackets.** Some hidden cases expect
  it to be read as an empty list, and the list rule of the prompt does not say so. A parser that
  follows the prompt to the letter can fail.
- **`_T_digest` raises on `inf` and `nan`** (external audit of 2026-12-11, 6.1.h). A scale case
  whose answer returns a result that holds `inf` or `nan` fails with an `OverflowError` or
  `ValueError` of the hidden test instead of "wrong digest". The verdict is right - the expected
  digest is finite - and only the reason is unclear. Not repaired during the run of Benchmark
  v2.0: the prelude is embedded in every hidden test, and a change would give both sets another
  content and fingerprint.
- **The wall-clock backstop is close to the CPU limit.** The grader stops a run after 60 s of
  wall-clock time, and a whole verification may use 25 s of CPU time. On a busy host a right
  answer that needs much of that CPU time can fail by the clock.
