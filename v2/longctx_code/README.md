# longctx_code - long-context code suite (Benchmark v2.0 task set)

Six tasks over synthetic but coherent code bases of about 60 modules (small tier) or about 70
(large tier). Each prompt is one user message: a complete listing of the code base (about 108,000
or about 177,000 characters) followed by a task that cannot be done from any single place in it.

It replaces the v1 "long context" cell, which listed 900 near-identical functions, printed the
names of the eight relevant ones at the end of the prompt and checked one input.

**Score the suite through `checker.grade_one`, not through `bench/grader.py` directly.** The
generic grader does not know the exact-value tasks and applies neither the rule for unfinished
generations nor the bug-fix rule described under "Verification".

A pilot ran this suite on three models on 2026-12-09, and the main run of Benchmark v2.0
began that day with it (`../README.md` has the state of both). What is said below about
difficulty and about token counts is design and estimate, not a calibration.

## Files

| file | what it is |
|---|---|
| `tests.json` | the LIVE instance set - what models are run on: `{"suite", "benchmark": "v2.0", "set": "live", "seed": "live-<12 hex digits>", "instance_set": "<12 hex digits>", "generator", "tests": [...]}` |
| `ref/` | reference and wrong answers of the live set |
| `tests_public.json` | the PUBLIC instance set (seed 20261205), same six tasks with other companies, numbers, defects and hidden cases: `"set": "public", "seed": 20261205, "instance_set": "<12 hex digits>"` |
| `ref_public/` | reference and wrong answers of the public set |
| `gen.py` | seeded generator: `python gen.py --public`, `python gen.py --live` (see "Seeds") |
| `lc_skins.py` | six invented companies - names and vocabulary only, no rules |
| `lc_world.py` | the core of a code base: pricing rules, their documentation, for every rule its realistic wrong variants and a second correct implementation |
| `lc_filler.py` | 18 archetypes of small business features that make up the bulk of a listing |
| `lc_tasks.py` | the three task builders, the module layout, and every generation-time guarantee |
| `lc_oracle.py` | a further implementation of the rules, written from the documentation text and never shown to anyone |
| `checker.py` | `grade_one(test, response, row=None)`, and a command line that scores a results file |
| `selftest.py` | `python -B selftest.py`; exits non-zero on any failure |

In a reference directory: `<id>.py` / `<id>.txt` is the reference answer of a task and
`<id>.notes.txt` says why it is the answer; `<id>.alt.py` (code tasks) is a second correct answer,
written in another way - it must pass too; `<id>.other_function_rewritten.py` (bug fixes) is a
correct rewrite of a function that is NOT defective (the self-test puts it next to the fix);
`wrong/<id>.<mistake>.*` are plausible wrong answers, each of which must fail.

## Seeds: a public set and a live set

Every number, name, defect, question and hidden case follows from one integer, the seed. The
suite keeps two instance sets, built by the same generator from two seeds.

* **Public** - seed 20261205, written by `python gen.py --public` (or `gen.py` without a flag) to
  `tests_public.json` and `ref_public/`. The seed, the tasks, the hidden cases and the answers of
  this set are for anyone to read: it is there so that the method can be checked - generate it
  again, read the tasks, run the checker on the reference and wrong answers, run a model on it.
* **Live** - written by `python gen.py --live` to `tests.json` and `ref/`. Its seed is read from
  `bench\v2\seed_live.txt`, one folder above the suite folders (one line holding an integer;
  the five v2 suites share the file). The generator does not print that integer and does not
  write it into any file: the live `tests.json` says `"seed": "live-<12 hex digits>"` and each of
  its tests `"world_seed": "live:<id>"`, and the message of a failed live build has the value
  replaced by `<live seed>`. `selftest.py` checks this in two steps. On the live set it checks
  that those two entries say `live` and no number, and that no other key of the file has "seed"
  in its name. On sets of two fixed seeds of twelve digits - one of them with a task that is
  drawn again - it searches everything the generator prints and writes for the value. It does
  not search the live set for its own seed: a short seed stands in a listing by chance, as a
  quantity or a price, and that search failed for such a seed (review of 2026-12-08).

**The fingerprint.** `"instance_set"` in the header of both tests files is 12 hex digits of a
hash over the tests the file holds (`gen.instance_id`, the same formula in all five suites). It
names a set by its content and says nothing about the seed. The seed entry of the live set is
the word `live` with that fingerprint, so a live set that is generated again from another seed -
a new season - names itself differently. (Inside a test the live set keeps the plain
`"world_seed": "live:<id>"`, with `/redraw-<n>` behind it for a task that was drawn again: the
fingerprint is computed over the tests and cannot be part of them.)

What may be published without giving the live tasks away: `gen.py`, the `lc_*.py` modules,
`checker.py`, `selftest.py`, this file, `tests_public.json` and `ref_public/`. What gives them
away: `tests.json`, `ref/` and `seed_live.txt`. Of these, `tests.json` goes to the GPU machine (since 2026-12-14 also a second one: `v2/README.md`, "What may leave the workstation"),
because the runner reads it, and nowhere else; `seed_live.txt` and `ref/` never leave the
workstation; the rows of live runs are not published until the season is rotated
(`bench\v2\README.md`, "Seeds", is the one account of this for the five suites).

### What the live seed protects

For every seed other than the public one, **no task repeats its public instance** - by
construction, not by chance. `gen.py` builds the public instance of every task in memory and
draws a task again, from a further random stream, until both of these hold (`gen.draw_task`):

* its prompt is not word for word the public prompt of the task;
* no answer of the public instance passes it: the expected value of a trace question is not the
  public one, and neither reference answer of the public code task (`<id>.py`, `<id>.alt.py`)
  passes its hidden cases.

A task that still repeats its public instance after 12 re-draws (`REDRAW_LIMIT`) stops the
generator with an error that names the task, unless its id is listed in
`gen.SAME_AS_PUBLIC_ALLOWED`. **That list is empty**: every task draws its company, its rules, its
defect and its question from the seed. A task may be listed only with its reason written in this
section, as a line "- `<id>`: reason"; `selftest.py` requires that line for every listed task and
leaves a listed task out of its checks of the guarantee (the two sets on disk, the fixed seeds,
the width). A task that was drawn again says so in `meta.world_seed`
(`"<seed>:<id>/redraw-<n>"`), and the generator prints which tasks were.

The second condition is not idle. A bug-fix task that gets the company of the public instance and
plants its defect in the same function has the public fix as its correct answer, word for word,
although its prompt differs (other numbers, another report, another module order). Measured on
2026-12-08 over the 24 seeds `910000 + 7919*k`, k = 0..23, against the public set (each public
reference answer run against the hidden cases of each of the 24 sets):

| task | different prompt texts in the 24 seeds | seeds in which an answer of the public instance passes | what changes the correct answer |
|---|---|---|---|
| `lc1_trace_s` | 24 | 0 | the company, every table and the call asked about: 24 different expected values |
| `lc2_fix_s` | 24 | 0 (2 before the re-draw rule: seeds 1052542 and 1060461, now drawn again) | which function is defective (5 different rules, 7 different mistakes in the 24 seeds), its name and its code |
| `lc3_implement_s` | 24 | 0 | the prices and percentages of the new service (24 different sets), the project's rule for rounding a charge (half a cent up in 15 seeds, any fraction up in 9), its weekend, its tables and names |
| `lc4_trace_l` | 24 | 0 | as lc1: 24 different expected values |
| `lc5_implement_l` | 24 | 0 | as lc3, with the price of the highest band added (24 different sets; half a cent up in 13 seeds, any fraction up in 11) |
| `lc6_fix_l` | 24 | 0 | as lc2 (3 different rules, 7 different mistakes) |

Every one of the 24 prompts of a task also differs from the public prompt. `selftest.py` checks
the guarantee on the two sets on disk (prompts compared, the public answers graded against the
live tasks through the checker), checks the mechanism with a task builder of one wording, and
builds three of the 24 seeds on every run - one of them seed 1052542, whose small bug-fix task
is drawn again; `python -B selftest.py --width 24` builds all 24 and prints the first three
columns of the table, with the public answers graded through the checker.

What the seed does not change is said under "Known limits": all code bases share one
architecture.

A set of any other seed is written somewhere else: `python gen.py --seed 7 --out DIR`. The
generator refuses to write such a set into the suite folder (it would be called `tests.json` and
replace the live set) - also when `--out` names that folder in another spelling (other letter
case, a relative path, a trailing separator, a short name, a link): `gen.is_suite_folder`
compares the folders, not the path strings. It also refuses to write a live set built from
another seed file than `seed_live.txt` into the suite folder, and refuses a live seed file that
holds the public seed. A live seed that has been retired is not published at a rotation today,
because the generator rebuilds every reference answer from it:
`gen.py --seed <that number> --out DIR` builds the same six prompts, hidden cases and answers the
live set held; only the entries that name the seed differ (`"seed"`, `"set"`, `"world_seed"`, and
with `"world_seed"` the fingerprint). Only the retired live `tests.json` files and the rows are
published; the old `seed_live.txt`, which the five suites share, and the reference answers (the
old `ref/` folders) stay on the workstation until the generators take a list of retired seeds.
The five narrow task families (`c01`, `c12`, `c25` and `c26` of coding, `ag06` of agentic) were
widened to at least 12 sets of rules on 2026-12-09; the list of retired seeds is not built yet.
Once it is, a rotation publishes everything of the old season, the reference answers and the
seed included (`bench/v2/README.md`, "Rotating the season"). To replace a leaked live set, put
a new integer into `seed_live.txt` and run `gen.py --live`.

The v2 runners copy the `"seed"` entry of the tests file they read into every row they write
(`meta.tests_seed`: `"live-<12 hex digits>"`, or the number of the public set). The two sets use
the same six test ids, so the command line of `checker.py` refuses a results file whose rows name
another set than the tests file it was given - the public set against the live one, or a live
set of another season: `NOT SCORED`, with the number of such rows per set, nothing is scored,
exit code 1. Rows without the stamp are scored as they stand (`bench\v2\aggregate.py` does not
score such rows).

## What a code base looks like

One invented company with three priced services (A: per chargeable unit with a quantity band and a
day-kind uplift; B: per unit and calendar day over a period; C: flat fee by band plus capped cover)
and stored multi-line "sheets" built on them. The rules live in a fixed layering:

* **policy / table modules** hold prose rules and data and no logic - the service calendar, the
  site register, regional exceptions, quantity bands, chargeable units, money rounding, account
  classes, commercial terms, three tariffs, consolidation terms;
* **logic modules** implement one rule each and only *point* at its policy module
  (`"""Kind of an ISO date string ... (rules: service_calendar)."""`);
* **quote modules** compose them;
* **decoy modules** look alike and follow deliberately different rules: a crew roster with other
  rest days, payouts that round down, half-open sales territories, a second code format;
* **filler modules** (most of the text) are unrelated features - slab fees, late penalties,
  cut-off times, check characters, eligibility, cost splits, workflows, capacity, queues,
  commissions, seasons, price points, retention, service levels, deposits, surcharges, notice
  periods - many of which call the core helpers, so the functions a task is about are not the only
  ones in use.

Because rule and implementation are in different modules, no task can be done by reading one
place: whether `first <= n <= last` or `first <= n < last` is right is written down only in the
register module (and the sales-territory decoy legitimately uses the other one).

A module starts with one comment line, `# ===== module: <name> =====`.

## The tasks

| id | type | answer | what it measures |
|---|---|---|---|
| `lc1_trace_s` | trace | one integer | follow one quote call through ten functions and the tables they read, in a dozen modules; the input is chosen so that exactly four rules matter |
| `lc2_fix_s` | bug fix | corrected function | find the one function whose code contradicts the documented rules, given only a wrong price (or a wrongly refused request) in business words - no function name is given; defect of the boundary, omission or precedence kind |
| `lc3_implement_s` | implement | new function | write a quote function whose text refers to five project conventions (canonical site codes and their exceptions, regions with regional exceptions, chargeable units, service calendar, charge rounding and account terms) that are defined in a dozen modules |
| `lc4_trace_l` | trace | one integer | total of a stored three-line sheet, of which the question gives only the id: one line of each service, a multi-day period, cover with a cap, consolidation rebate - about 40 calls; the input is chosen so that as many rules as possible matter (at least eight of the ten, or the generator stops; ten in 21 and nine in 3 of the 24 seeds measured on 2026-12-08) |
| `lc5_implement_l` | implement | new function | multi-leg variant: the conventions of lc3 plus the band table and the uplift table of an existing tariff, a refusal rule, and account terms that must be composed from their parts because the existing settlement helper does not fit |
| `lc6_fix_l` | bug fix | corrected function | as lc2, with a defect of the rounding / order-of-operations / weekday kind, which does not show on most inputs and whose symptom is small |

Which company a task gets, every number, the module order, the defect, the question input and the
hidden cases follow from the seed; `<id>.notes.txt` in the reference directory and `meta` in the
tests file record what the instance is.

"A rule matters" for a trace input means: executing that rule the plausible wrong way (an
exception site looked up in the range table, a closure taken for an ordinary day, half a cent
rounded down ...) changes the result. The results of those wrong ways are the wrong answers of
the trace tasks.

### Intended difficulty ladder

| id | difficulty | why |
|---|---|---|
| lc1_trace_s | 2 | the sanity task of the suite: a single call, four pitfalls, integer arithmetic of a few steps |
| lc2_fix_s | 3 | the defect is a plain boundary or counting mistake once found, and the wrong price is far off; the work is finding it among about 190 functions |
| lc3_implement_s | 3 | every convention is one helper call away - if the helper is found and the look-alike is not taken |
| lc5_implement_l | 4 | seven rules, two of which need tables rather than helpers, plus an error rule and a composed minimum |
| lc6_fix_l | 4 | the symptom is small (often one cent or one day kind), the defective line looks reasonable on its own, and there are about 330 functions |
| lc4_trace_l | 5 | about 40 calls, 25 table look-ups and nine percentages in the largest prompts of the suite; one slip anywhere changes the result |

The middle (lc2, lc3, lc5, lc6) is aimed at "a strong 27B model passes about half the time", lc1
at "most capable models pass", lc4 at "mostly fails today". **None of this is measured**: no model
was run while the suite was written (no GPU access). The independent review expected lc1, lc2 and
lc3 to be passed mostly by a strong 27B model (lc3 is close to a copy of an existing quote function
with every helper one call away), lc5 and lc6 about half, lc4 mostly failed - so the ladder is
there, with a risk that the lower three saturate for the best models. Expect to adjust after the
first run; the knobs are in `gen.py` (`SPECS`: defect level, tier, difficulty label) and
`lc_tasks.py` (`need` in `build_trace`: how many rules must matter; the number of sheet lines of
the large trace).

## Verification

`checker.grade_one(test, response, row=None)` is the single entry point. `row` is the stored
JSONL record of the generation; without it nothing is known about how the generation stopped and
the text is graded as a finished answer.

### An unfinished generation fails, whatever it holds

Before the text is looked at, `grade_one` asks whether the generation finished by itself
(`checker.stop_kind`). If it did not, the verdict is FAIL and the reason names which of the three
it was:

| reason | when |
|---|---|
| `unfinished: cut at the token cap` | `eval_count` reached the budget - `meta.num_predict` (`n_predict`, `max_tokens`) of the row, and `budget_tokens` of the test for a row that records none. A budget is a positive whole number; a row that records anything else is a damaged row (below) and is never "cut at the cap" |
| `unfinished: the engine stopped it with done_reason length` | the engine's stop reason is a length stop. It is read as the reasoning and text checkers read it (`checker.stop_reason`): the first of `done_reason`, `finish_reason`, `stop_type`, `stop_reason` that holds something, on the row or in its `meta`; `length`, `max_tokens` and `limit` are a length stop. The reason names the field and the value the row carries - `done_reason length` for a row of the v2 runners, `finish_reason length` or `done_reason max_tokens` for a row that spells it the other way |
| `unfinished: the engine aborted the generation` | the row holds text but no positive token count and no stop reason (in none of those four fields) |

There is no exception: not for an `ANSWER:` line that stands before a re-check that ran into the
cap, not for a complete code block followed by a loop. (Until 2026-12-06 such a row passed here
when its reasoning was closed, while `v2/reasoning` failed it; third external review, finding 2.2
and its answer to question 1.)

The rule is written out in `checker.py` and uses no other module, so a row gets the same verdict
and the same reason when the checker runs without the benchmark modules. On rows that name their
budget and carry the stop reason as `done_reason` it is the reading of `bench/scoring.py`
(`stop_kind`); the self-test compares the two on a grid of such rows. On other rows the two
differ: a row that names no budget is held here to the budget of the test, while `scoring.py`
falls back on the budgets of the published tables' tiers and, for a retry row, on `num_ctx` -
neither of which a v2 row carries; `scoring.py` reads `done_reason` `length` only; and
`scoring.py` reads a damaged row as a finished one.

**A damaged row fails by name, before that.** A row whose token count (`eval_count`) or recorded
budget (`meta.num_predict`, `n_predict`, `max_tokens`) is there and is not a whole number
(`"48,000"`, `"abc"`, `900.5`, a list) does not show whether its generation ran into the budget:
`grade_one` answers `damaged row: ... - whether the generation finished cannot be told`, and the
command line does not score the cell (`checker.damaged`; the wording is the same in all five v2
checkers). `"900"` as text and `900.0` are whole numbers; text is one when it holds the digits
0-9 with an optional sign and blanks around them, and nothing else. A number of 10^12 or more, in
either direction, is no count of tokens and is named "not a whole number" as well (`COUNT_LIMIT`,
the bound of all five v2 checkers and of `bench\v2\aggregate.py`): a results file can carry an
integer of 400 digits, which no float holds, `Infinity`, or text of more than 12 digits, and such
a row has to get an answer, not an exception - `checker.damaged` answers for every value a JSON
document can hold and raises on none. The runners write whole numbers, so such a row is a file
somebody edited.

**A token count below zero is damaged in the same way.** A row whose `eval_count` is a whole number below zero - `-1`, `-5`, `"-5"`, `-1.0` - carries a
count no engine gave: `grade_one` answers `damaged row: eval_count -5 is negative - whether the
generation finished cannot be told`, and the cell is not scored. Zero stays a count. (External
review of 2026-12-09, finding 3.1: until that day such a row was graded as a finished answer.
The statements are the same in the five v2 checkers.)

**A recorded budget that is not positive is damaged in the same way.** A row whose
`meta.num_predict`, `n_predict` or `max_tokens` is a whole number of zero or less - `-1` ("no
limit"), `0`, `"-1"`, `-1.0` - was not generated under the suite's budget: `grade_one` answers
`damaged row: meta.num_predict -1 is not a positive budget - whether the generation finished
cannot be told`, the command line does not score the cell, the value is never compared with
`eval_count` as a cap, and the budget of the test does not stand in for it
(`checker.as_budget`, `named_budget`, `stop_kind` take positive whole numbers only).
`bench\v2\aggregate.py` leaves a model with such a row unranked. (Until 2026-12-08 this checker
took `-1` for the cap, so every such row read as cut at the cap - `0 >= -1` - while the reasoning
and text checkers graded the same row under the budget of the test; fourth external review,
finding 3.4.)

What does need `bench/grader.py` and the modules it imports (`scoring.py`, `response_norm.py`):
grading a finished answer - its reasoning is cut away with `grader.answer_text()` and code is run
with `grader.run_python()`. Without them `grade_one` still fails unfinished and empty generations
as above and raises `BenchModulesMissing` for anything else.

### Code tasks (`verify_type: "python"`)

The answer's code is appended to `preamble` - the whole listing - and `asserts` runs the hidden
cases (435 to 491 per task over the public set and the 24 seeds measured on 2026-12-08):

* a regression sweep over every core function with valid and refused inputs (messy site codes,
  range edges, exception sites, unknown sites, zero-padded four-digit codes, all holidays and
  closures, band bounds +-1, exact multiples, quantity 0, half-cent cases, every account class,
  period limits, the stored sheets);
* for a bug fix: 60 calls whose result the planted defect changes, on the defective function
  itself and on every service that uses it;
* for an implement task: 170 random calls of the new function; calls on which each listed wrong
  answer differs; calls searched for until six tell each wrong rounding of the function's own
  uplift and of its own discount from the project's rounding; refusals built on purpose (a
  zero-padded four-digit code; in the multi-leg task the offending leg in last and in middle
  position, for every kind of refusal);
* in every code task: for **each** wrong variant of **each** rule of the code base, calls whose
  result that variant changes - so an answer that misreads a rule the task is *not* about fails
  as well.

A case expects a value or a refusal with a project exception class (subclasses accepted).
Nothing about the text of the answer is inspected. The preamble ends with a harness epilogue,
never shown to the model, that registers every module name as an importable alias of the shared
namespace, so `from service_calendar import day_kind` in an answer is harmless rather than fatal.

**Which code is run: one piece per answer** (`checker.answer_code`). This is the rule of the
benchmark grader - "one answer, not a best-of over blocks" - with this suite's notion of what a
version of the solution is. (Until 2026-12-06 up to four blocks of an answer were tried here and
any one that verified passed the cell; third external review, finding 2.1.)

* **Implement tasks.** A version is a fenced block that defines the new function. The LAST
  version is the answer: a correct draft followed by a different final version is graded on the
  final version, a wrong draft followed by the right version passes.
* **Bug-fix tasks.** A version is a block that *rewrites* a name of the code base: it binds a
  top-level name to something else than the listing does (compared as syntax trees; docstrings,
  comments and layout do not count). If the blocks of a reply rewrite **more than one** name, they
  are applied together, in the order given, and graded once - "it is one of these three", with a
  rewrite of three different functions in three blocks, fails wherever the right block stands,
  exactly as it fails when the same code is put into one block. If they rewrite **one** name, the
  last block that does is the answer. A second function that is rewritten *correctly* is applied
  with the fix and the reply passes: behaviour is judged, not the number of blocks.
* **What is not a version**, in either kind of task: code of the listing restated unchanged (the
  old function quoted next to its fix, a caller shown for context, a constant restated with its
  value); an outline; a usage example, a test, printed output.
* **An outline** is a definition with a body of placeholders only (`pass`, `...`, a docstring,
  `raise NotImplementedError` - what `bench/grader.py` calls an outline), or with an *elision* in
  its body: a `...` statement anywhere in it, or a comment that **begins** with an ellipsis
  (`# ...`, `#...`, `# ... unchanged`, `# [...]`; the one-character ellipsis counts like three
  dots) on one of its lines or below its last statement, indented deeper than its `def` - the
  head of a function followed by `# ... the rest as before` is a quotation. Three dots anywhere
  else are no elision: `return n  # at least one...`, `# look up ... then round` and a string
  that holds `"# ..."` are lines of a complete function (comments are taken from Python's
  tokenizer, so a string is not a comment). Until 2026-12-07 any comment with three dots made
  its function an outline, so a complete final version with such a comment was skipped and the
  draft above it was graded.
* **A block Python cannot parse** is a version when it has `def <name>` at the start of a line
  and elides nothing: a final version with a syntax error is the final version and fails as one.
  Such text elides code where an ellipsis stands in the place of code - a line that begins with
  one (`... (unchanged) ...`), `def name(...):`, a body that begins with one on the line of its
  colon (`def name(code): ... as above`), a comment that begins with one - and is then an
  outline.
* **No block is a version** (the function was renamed, the reply has no fence): the one block
  `grader.answer_candidates()` names for such an answer is run - the last block tagged as Python,
  else the last block, else the whole text. A reply without a fence that Python cannot read and
  that holds no `def` or `class` line is prose and fails as `no code block`.
* **Presentation the generic grader does not read is normalised first:** `~~~` fences, a fence
  line with attributes (` ```python title="x.py" `, ` ```{python} `), a `from __future__` line at
  the top of a block (the block is appended to the listing), a bare `python` line in front of
  unfenced code.
* **Time.** The one run of an answer may take 20 s of wall-clock time (`PY_TIMEOUT`); in the
  self-test runs of 2026-12-08 grading one code answer took 0.2 to 0.3 s on average (wall clock,
  on a host that was busy with other jobs). An answer that never returns is reported as
  `timeout>20s`.

No task states a complexity requirement, so there is no scale case; inputs are single requests.

### Exact-value tasks (`verify_type: "exact_int"`, field `expected`)

The prompt asks for a last line `ANSWER: <integer>`. The reader in `checker.py`
(`extract_int`), applied to what is left after the reasoning is cut away:

1. **The answer line is the last line that starts with the marker** and carries a number. "Starts"
   is meant after decoration: bold, code, quote, heading, bullet or list number, any case,
   `ANSWER =`, `Answer is`, `Final answer:`, `Answer (in cents):`; the value may stand on the next
   line. A model may correct itself - the last such line counts. A sentence further down that
   merely contains the words ("This answer is based on 7 units at 1650 cents", "Note: without the
   minimum the answer is 4900") is a remark: it neither rescues a wrong answer line nor spoils a
   right one.
2. **How an integer may be written.** Plain digits, or digits grouped in threes by one kind of
   separator that cannot be a decimal point in an English text: comma, space, underscore,
   apostrophe (`11,297` / `11 297` / `11_297` / `11'297`). **A dot is always a decimal point,
   never a thousands separator:** `11.297` is the decimal eleven point three and a line that gives
   it as its value fails (`the answer line gives a decimal number, not an integer`). A decimal
   whose digits after the point are all zero is the integer in front of the point - `4473.0` is
   4473, and by the same rule `16.000` is sixteen, not sixteen thousand - and it is taken for the
   value only when the line holds no integer written as one. (Until 2026-12-06 a dot followed by
   three digits was read as continental grouping, so `11.297` passed as 11297; third external
   review, finding 2.3. `v2/reasoning` reads a dot the same way.)
3. **The line must give one value.** Accepted: a unit or a full stop, kept angle brackets,
   `\boxed{}`, a conversion (`16748 cents = 167.48 EUR`), the working (`11550 + 5198 = 16748`: with
   an equals sign the value is the side that is a single number), the call
   (`quote_x("L-550", 145, ...) = 16748`), a remark in parentheses (`16748 (7 racks)`). Dates,
   quoted strings and codes such as `QS-4821` are not values. **Rejected**, whichever number is
   right: `16748 or 11550`, `16748, 11550`, `16748 / 11550`, `16748 - 1`, `2 x 8374`,
   `16748 (or 11550 if the closure does not count)`, `16748 for 7 racks` - a line that names
   several different integers does not commit to one - and `16748 or 167.5`: an integer joined to
   another number by "or", "otherwise", "either", "else" or "alternatively". Also rejected:
   * a value that a hedge word joins to **another line** - a line that ends in "or", "or else",
     "alternatively" or "otherwise" (`ANSWER: 16748 or`, with the alternative on the next line) or
     that begins with "or", "alternatively", "otherwise" or "else" ("Or 16748.");
   * a line that says what the answer is **not** - its value right behind "not", "n't", "never"
     or "cannot" (`ANSWER: not 16748`, "it cannot be 16748"; reason `the answer line says what
     the answer is not`). A negation in front of another number denies that one:
     `16748 cents, not 167.48 EUR` gives 16748.
   * a value given as an **approximation or a bound** (reason `the answer line gives its value as
     an approximation or a bound, not as an exact integer`): a word or sign of approximation, or
     of an inequality, right in front of the number - `approximately 16748`, `about`, `around`,
     `roughly`, `approx.`, `circa`, `nearly`, `almost`, `close to`, `~16748`, the almost-equal
     signs, `\approx`, `at least 16748`, `at most`, `more than`, `up to`, `> 16748`, `>=`, `<` -
     or right behind it - `16748 or so`, `16748 or more`, `16748-ish`, `16748+`, `16748~`, `give
     or take`, and at the end of the clause `16748 approximately`, `16748 (approx.)`, `16748,
     roughly`, `16748 - approximately`, `16748 (about)`. A colon, an equals sign, a comma, a dash
     or an opening bracket between the word and the number changes nothing (`approximately:
     16748`, `about - 16748`, `approximately (16748)`), nor does markup around either
     (`<b>approximately 16748</b>`, `> <b>16748</b>`), nor a sign written as an HTML entity
     (`&gt; 16748`). The word may also end the line above the value (`ANSWER: approximately` /
     `16748`, "It comes to about" / `16748`). In front of **another** number it qualifies that
     number and the value stands: `16748 cents (about 167.48 EUR)`, `16748 cents ~ 167.48 EUR` and
     `16748, roughly a third of the total` give 16748.

     What is **no** approximation and no bound, so that the value stands: a markup tag around
     the value (`<b>16748</b>`, `<answer>16748</answer>`, `<span style="...">16748</span>` - the
     bracket that closes a tag is no "greater than"); kept angle brackets (`<16748>`,
     `<<16748>>`); an arrow (`f(12) -> 16748`, `=> 16748`, `|> 16748`, also `ANSWER => 16748`,
     where the marker would take the equals sign); a strike-through mark; the words over, under,
     above and below unless the number stands right behind them (`as shown above: 16748`,
     `carried over = 16748` and `see below: 16748` are exact, `above 16748` and `just under
     16748` are bounds); an inequality sign with a number right in front of it, which compares
     two numbers (`16748 (4400 <= 16748)`); `16748 or so I am told`; a word of doubt (`probably
     16748`).

   (Until the second pass of 2026-12-07 the first two read as the number on the line; until
   2026-12-08 the third did - the fourth external review found `approximately 96` passing the
   reader of the published reasoning tables, finding 3.7.2, and this reader had the same gap.
   Its second finding there, an unreduced fraction, has no counterpart here: a fraction on the
   answer line names two integers and was rejected already, `8374/1` and `33496/2` included.
   The first form of the third rule failed the exact answers of the paragraph above - markup,
   `above:`, `|>`, `ANSWER =>` - and let the punctuated forms pass; the review of that work found
   it the same day.)
4. **Only if no line starts with the marker:** the marker inside a sentence ("So the answer is
   16748."; not "Alternative answer: ...", not "the answer is not ..."), then the last `\boxed`
   value, then the last line of the reply. Rule 3 holds here too:
   * the text after a marker inside a sentence is read like an answer line;
   * a boxed value fails when its line boxes two different values (`\boxed{15545}, \boxed{16748}`)
     or holds several values and a hedge word (`\boxed{15545} or \boxed{16748}`,
     `\boxed{16748} or 15545 if the closure counts`, `\boxed{15545 or 16748}`); a boxed value on
     a later line replaces one on an earlier line, as a second answer line does;
   * the last line fails when it holds several values and a hedge word - "So the total is 15545
     or 16748.", "15545, alternatively 16748", "16.748 or 16748" - whichever value is right. A
     last line that shows its working without such a word ("base 11550 plus 5198 gives 16748",
     "15545, no wait, 16748") is read as the number it ends on - unless that number is denied
     ("It is 15545, not 16748" gives no answer);
   * a boxed line or a last line fails when the line of text above it ends in one of the joining
     words ("15545 or" / "16748").

   The hedge words are "or", "either", "alternatively", "otherwise" and "else". (Until 2026-12-07
   the fallbacks took the last boxed value and the last number of the last line whatever else the
   line said, so "15545 or 16748" passed without the marker and failed with it.)

The expected value is never searched for in the text.

### The command line

    python checker.py tests.json results.jsonl                   # the live set
    python checker.py tests_public.json results.jsonl            # rows generated from the public set
    python checker.py --prompt-tokens tests.json results.jsonl   # see "Sizes"

The two files may also be given as `results.jsonl tests.json`, the order of the text checker
(since 2026-12-11).

It needs the benchmark modules; a cell is scored by `scoring.score_cell` (the pass fraction over
its samples). What it prints, per model: the fraction of every cell, and a mean
over all six tests **only for a complete run** - every test attempted, every cell scored, the same
number of samples in every cell. Anything less is marked `INCOMPLETE: ...` and gets no mean. How
many samples a cell should hold is not checked: the tests files of this suite name no
`samples_per_cell` (a run with one sample in every cell is `complete`; the `k` column shows the
number). Given a tests file that names one, a complete run with another number says both.
Below the table every cell under 1.00 is listed with the reason of each sample that failed; for
a sample that did not finish that reason is one of the three in the table above. A test whose
definition carries `"annulled"` is graded and shown but is in no mean and no count; a cell of it
that cannot be scored is listed with `(an annulled test: in no count)` and makes the run neither
INCOMPLETE nor sets the exit code (until 2026-12-11 it did both; external audit, 4.3.e).

Rows whose `meta.num_predict` is another positive budget than the test's `budget_tokens` are
scored as they stand - unfinished when `eval_count` reached the budget the row names - and listed
under the table with both budgets (a recorded budget that is not positive makes a damaged row,
see above): with 32,000 in the row and 16,000 in the test, an answer of 20,000 tokens
counts as finished, and such a run does not compare with one under the suite's budget. (The
budget of this suite was 32,000 until 2026-12-06, and the tests file of that time says seed
20261205: rows generated from a copy of it would carry the seed of the public set, so
`meta.tests_seed` would not tell them from rows of today's public set. Their budget does.)

Exit code - one scheme in the four checkers of coding, long context, reasoning and text since
2026-12-11 (external audit, 4.3.i; until then this checker said 1 for a cell that could not be
scored and 2 for a file that could not be read, where the reasoning and text checkers said 3 and
1): 0 every cell was scored (a run can still be INCOMPLETE - its line says so); 1 nothing was
scored - a tests or results file that cannot be read or is not what it should be (a results line
that is not a JSON object is named by its number), a results file whose rows name another
instance set (their number is said), or missing benchmark modules; 2 a wrong command line; 3 a
cell of a test that is not annulled could not be scored - it holds rows with a sample index next
to rows without one, a sample index that is not a whole number, a damaged row or a row whose
`meta` is not an object (shown as `?`, with the message). `--help` prints the usage and exits
with 0.

## Guarantees the generator enforces

`gen.py` aborts if any of these fails (assertions and stops in `lc_tasks.py`; the last one is in
`gen.py`). They hold for every seed for that reason - the public one, the live one, any other:

1. **Needed facts are unique.** Every top-level name is defined once (AST check), every module
   banner occurs once, and each of ten rule sentences ("The exception always wins", "the LONGEST
   one decides", ...) occurs exactly once in the prompt.
2. **Needed facts are not near the end.** Every core module ends before the last 15 % of the
   prompt; the tail is filler only. The modules a task designates - entry point, defective
   function and its documentation for a bug fix; code rules, calendar, money rule and terms for
   the others - are pairwise at least 8 % of the prompt apart, and the core as a whole spans more
   than 55 % of it. Positions are recorded in `meta.facts`.
3. **The task text gives nothing away.** A bug report names no identifier of the code base; an
   implement task names only the new function; a trace question names only the call. The answer
   value of a trace question occurs nowhere in the prompt.
4. **An answer fitted to the visible example fails.** For a bug fix: the defective function with
   an early return for exactly the reported request, and the quote function with the reported
   price hard-wired. For an implement task: a function that follows the task text with Python
   defaults (no code normalisation, range table only, Saturday/Sunday weekend, fixed holidays
   only, rounding down) - the two examples shown in the prompt are chosen so that this function
   reproduces them. All of these are among the wrong answers and fail.
5. **Documentation and code agree.** `lc_oracle.py` computes every hidden case from the world's
   parameters by the prose rules, without executing generated code; any disagreement aborts.
   This is what makes "exactly one function is defective, all documentation is correct" true.
6. **Every hidden battery can tell each rule from each of its wrong variants** (at least three
   differing cases per variant of every existing helper).
7. **The same holds inside the new function of an implement task.** Its two percentage steps -
   the uplift and the class discount - are each written out by hand in every wrong way: fractions
   dropped, the other documented rule ("any fraction up" where the project rounds half a cent up,
   and the reverse), Python's `round()` of the percentage, and `round()` of the whole uplifted or
   discounted amount. Each of these eight answers must fail at least four hidden cases
   (`ROUNDING_MIN`); calls are searched for until six are found, and if a rounding cannot be
   told apart with the prices drawn, the prices are drawn again (`meta.price_draw`). Two design
   decisions make this possible for every seed: the prices of the new service end in 5 (with
   prices that are multiples of 10 and percentages that are multiples of 5, every uplift ended on
   .0 or .5 of a cent, where "half up" and "always up" agree), and an implement world has at
   least one class with an odd discount percentage (an even percentage never ends on half a cent).
   `meta.hidden_cases_failed_by` records the count for every wrong answer on file.
8. **Refusals are tested where an answer would cut corners.** A zero-padded four-digit code
   ("T-0038") is refused by the project and accepted by a normaliser written from memory; in the
   multi-leg task the offending leg stands in last or middle position in at least eight refusal
   cases (25 in the public set; 23 to 37 over the 24 seeds measured on 2026-12-08), so an answer
   that checks only the first leg fails.
9. **A correct answer written another way passes.** For a bug fix, a second implementation of
   *every* rule that can carry a defect (`World.rewrites`: `divmod` instead of floor division,
   `max()` over matches instead of a loop, ordinals instead of date subtraction ...) is run
   against the hidden cases; for an implement task, a second rendering of the rules (terms
   composed by hand where the reference calls the helper, and the other way round). The one that
   belongs to the task is stored as `<id>.alt.py`. For a bug fix the generator also checks
   that the fix next to a broken other function fails and next to a correct rewrite of another
   function passes.
10. **The prompt fits, by the pessimistic estimate, and has the size of its tier.** No prompt
    exceeds 60,000 tokens by that estimate, and estimate + 256 tokens for the chat template + the
    budget of 16,000 <= 81,920. A small prompt has 28,950 to 30,450 tokens by characters / 3.6, a
    large one 55,200 to 60,000 by the pessimistic estimate - for every seed, because the generator
    stops outside these corridors (see "Sizes").
11. **No task of another seed repeats its public instance** - not its prompt, and no answer of
    the public instance passes it; a task is drawn again until that holds ("What the live seed
    protects"). This one is enforced in `gen.py` (`draw_task`).

## What the reviews found, and how each finding is closed

The first version passed its own self-test and was then attacked by a second engineer. Four
findings were blocking; each has a section of `selftest.py` that fails if it comes back.

| finding | repair | self-test |
|---|---|---|
| The integer reader took "answer is" / "answer:" anywhere in any later line as the answer line and the first or last number of a line that offered several. | The reader described above: last line that *starts* with the marker; one value per line; in-sentence form only without such a line. | D (renderings read directly), B/C of both trace tasks (remark and working renderings that must pass, hedges and misplaced values that must fail) |
| A bug-fix reply that rewrote a different function in each of several blocks passed if any one block was right. | Blocks that rewrite more than one name of the code base are applied together and graded once. | H (hedged replies fail, committed replies with extra blocks pass, per bug-fix task) |
| In the new function of lc3 / lc5 the uplift could be rounded by either of the project's two candidate rules and pass: unit prices were multiples of 10, percentages multiples of 5. | Prices end in 5; guarantee 7. | R (all eight wrong roundings on file, each failing at least 4 hidden cases) |
| `round()` in the hand-composed class discount of lc5 failed one hidden case, or none after a regeneration. | Guarantee 7 (targeted cases: half a cent above an even number of cents). | R |

Closed from the non-blocking notes of that review as well: the zero-padded code and the later
offending leg (guarantee 8), `~~~` fences, fence attributes and `from __future__` (checker), the
command line printing "ok" for a cell below 1 (it prints the reason of every failed sample).

The third external review of the benchmark (2026-12-06) found four more things in this suite and
answered two open questions about it:

| finding / question | repair | self-test |
|---|---|---|
| 2.1 Up to four blocks of an answer were tried and any one could pass (several versions of the SAME function). | One piece of code per answer, the last version (`answer_code`). | O; H as before |
| 2.2 A generation cut at the budget passed an exact-value task if an `ANSWER:` line stood somewhere before the cut. | Every unfinished generation fails, with the kind of stop in the reason. | U, K |
| 2.3 `11.297` was read as 11297. | A dot is a decimal point; rule 2 of the reader. | D, C of both trace tasks |
| (same defect as the coding suite's 2.4) The command line averaged over the tests a model had attempted. | A mean only for a complete run; mixed cells and rows of the other set are reported, not scored. | L |
| Question 16: the large tier was about 41,000 tokens, 1.36 times the small one. | Output budget 16,000 instead of 32,000; large tier up to 60,000 tokens by the pessimistic estimate. | A |
| Question 13: leaked tasks. | A public and a live seed. | S, E |

The review of that repair (2026-12-07) found three defects, each closed with self-test cases that
fail on the code as it was:

| finding | repair | self-test |
|---|---|---|
| A comment that merely contained three dots (`# at least the minimum...`) made a complete final version an "outline": it was skipped and the draft above it graded - a correct draft rescued a wrong final version, and a right final version lost to a wrong draft. The same for text Python cannot parse with three dots anywhere in it. | Only a comment that begins with an ellipsis, or an ellipsis that stands in the place of code, is an elision ("Which code is run"). | O, per code task and on small definitions read directly |
| The one-value rule held only for a line with the `ANSWER` marker: without it "15545 or 16748" and two different boxed values passed when the right number stood last. | The boxed line and the last line fail when they hold several values and a hedge word; two different boxed values on one line fail (rule 4 of the reader). | D; C of both trace tasks |
| `gen.py` compared path strings, so `--seed 7 --out` with the suite folder in another letter case replaced the live set. | `gen.is_suite_folder` compares the folders themselves; `main` asks it and `write` asks it again. A live set of another seed file is not written into the suite folder either; a live seed file that holds the public seed is refused. | S: the function on other spellings of the folder, and `gen.py` run against a scratch copy of the suite |

From the notes of the same review: the three "unfinished: ..." reasons are written out in
`selftest.py` instead of being taken from the checker's own table; the command line answers a
results line that is not a JSON object, or a missing file, with a message and exit code 2 instead
of a traceback, and `--help` with exit code 0; rows that name another token budget than the test
are listed. Two readings that review listed as still passing are closed as well (section D, and C
of both trace tasks): `ANSWER: not 16748` and `ANSWER: 16748 or` with the alternative on the next
line - and with them their forms without the marker ("So the total is not 16748.", "15545 or" /
"16748", "Or 16748."), rule 3 of the reader. The same review noted that "complete" says nothing
about the number of samples: the tests files of this suite name no `samples_per_cell`, so the
command line still has nothing to compare with ("The command line").

The fourth external review (2026-12-08) found that statements read off one pair of sets had been
written down, in documents and self-tests of the benchmark, as properties of the generators; a
season rotation then broke three self-tests (not this one). What it means for this suite:

| finding | repair | self-test |
|---|---|---|
| 3.1 Statements that were true of the two sets on file only. Here: the sizes of the large prompts ("58,900 to 59,900 tokens") and counts of hidden cases in this file, and a check of the self-test that read a wrong answer (`other_mistake_same_function`) which 10 of 24 seeds do not have for the small bug-fix task - the self-test would have stopped with a KeyError after a rotation. | Sizes are corridors the generator enforces (guarantee 10); figures in this file are measurements over 24 fixed seeds, with their date; the self-test checks generator statements on fixed seeds and takes `fitted_to_report` where the other answer is not on file. | A, W, O |
| 3.1 What the live seed protects was not guaranteed. In this suite all prompts differed, but the public fix was the correct answer of the small bug-fix task in 2 of 24 seeds. | Guarantee 11: a task is drawn again until it does not repeat its public instance; the list of exceptions is empty. | P, W |
| 3.4 A recorded token budget of -1 was read differently by the five v2 checkers; here it made every row "cut at the cap". | A recorded budget that is not positive makes a damaged row; budgets are positive whole numbers wherever the checker reads one. | K, L |
| 3.7.2 (found in the reader of the published reasoning tables) `approximately 96` passed. The reader of this suite let `approximately 16748`, `~16748`, `at least 16748` and `16748 or so` pass as well. | A value given as an approximation or a bound is no answer (rule 3 of the reader). | D; C of both trace tasks |

The review of that work (2026-12-08) found five defects in it, each closed with self-test cases
that fail on the code as it was:

| finding | repair | self-test |
|---|---|---|
| The new approximation rule failed exact answers: every `>` that closes a markup tag in front of the value read as "greater than" (`ANSWER: <b>16748</b>`, `<answer>16748</answer>`), the ordinary words above, below, over and under read as bounds across a colon (`as shown above: 16748`), and so did the pipe arrow. Found while repairing it: `ANSWER => 16748` failed too (the marker took the equals sign of the arrow), and `<<16748>>` followed by a unit. | Tags are taken away before the search; the four words bound a number only when it stands right behind them; `\|>` and `=>` are arrows, also behind the marker; an inequality sign with a number in front of it compares two numbers. Measured on 2026-12-08 with 45,465 generated renderings of an exact answer (markers, lead-in words, markup, remarks): none that the reader accepted before the fourth review is refused now. | D (46 exact renderings added); B of both trace tasks |
| The same words still passed with punctuation between them and the number (`approximately (16748)`, `about - 16748`, `16748 (approximately).`, `16748 - approximately`, `16748~`, "It comes to about" / `16748`). | Rule 3 of the reader, second sentence; some further words (`the approximate value is`, `I estimate`, `in the vicinity of`, `16748 or greater`). | D (50 approximations added); C of both trace tasks |
| One check depended on the live seed after all: the self-test searched the live set for the seed as a number, and a short seed (7) stands in a listing by chance. | The live set is checked on the two places where a set names a seed; that the generator writes the value nowhere else is checked on fixed seeds of twelve digits, one with a task that is drawn again ("Seeds"). | S |
| No check made the two stops act that keep the sizes in their corridors: with both taken out of `lc_tasks.Layout` every size check stayed green. | With a corridor that no listing can meet, the build of the public seed must end with the message of the stop - once for each stop. | W |
| A recorded budget that is an integer too large for a float (10^400) ended `damaged()` in an OverflowError. | A count or a budget of 10^12 or more is "not a whole number": a damaged row ("An unfinished generation fails, whatever it holds"). The two lines of the rule that the five v2 checkers share are unchanged; the other four checkers had the same line when this was written, and whether they get the same limit is the coordinator's decision. | K, L |

The external audit of the public repository (2026-12-11) found these defects in `checker.py`.
None of them changes a verdict on a row the v2 runners write (every such row names its budget,
records `ok_http` true for an answer and has an object for `meta`), and no reply of the pilot or
of the running season holds the form of 4.2.j that changed; the tests files are not touched.
Each repair has checks in section L of `selftest.py` (`check_audit_1211`).

| finding | repair | self-test |
|---|---|---|
| 4.2.j `_bindings` took every name anywhere in an assignment target as rebound: after a bug fix, a usage example `seen[quote] = quote("A")` or `CACHE[target] = 1` was read as the last rewrite of `quote` / `target`, and that block was run instead of the fix. | A name is bound only where it is stored to (also in a tuple, a list or a starred target); an item or an attribute assignment (`RATES["A"] = 5`, `o.x = 1`) changes the container it names; a name in the index or in front of the dot is read, not bound. | L |
| 4.3.a A row whose `meta` is not an object ended `score()` in an `AttributeError` of `bench/scoring.py`. | The cell is not scored, by name (`?`, exit code 3); `grade_one` raises `UnreadableRow`, so `bench\v2\aggregate.py` stops with the message instead of counting a sample nobody graded. `damaged()` is unchanged (it is the same in the five checkers). | L |
| 4.3.b `grade_one` passed a row with `ok_http` false that carried the right answer (a direct call only). | Such a row holds no answer, first of all questions. | L |
| 4.3.c `stop_kind` named such a row `cap` or `length`; `aggregate.py` counted it as "no answer" and as an unfinished generation. | `stop_kind` is None for it, in the four single-turn checkers; since the second review of 2026-12-11 also for a response that begins with `ERROR:` (the rule `bench/scoring.py` follows since its own repair), and `grade_one` answers "no answer" for it. A response with text, no positive token count and a stop reason other than `stop` (`error`, `unload`, ...) is aborted, as `bench/scoring.py` reads it since that repair (until then: finished, and graded). | K, L |
| 4.3 A finished row that names no token budget and carries a v1 tier was read here under the test's budget and by `bench/scoring.py` (through `bench/grader.py`) under the tier's budget. | `bench/grader.py` gets such a row with the budget this file used. Second review of 2026-12-11: the check now grades such rows through `grade_one` (a test whose budget, 24,000, is above the 20,000 tokens of the tier `new`; a finished row of 22,000 tokens): the exact answer, prose and the exact answer, and prose and the reference fix pass, and each fails when the row is handed on as it was. | L |
| 4.3.e, 4.3.f, 4.3.i Annulled tests, the order of the questions (transport failure, damaged row, unfinished generation, empty response), the exit codes and the order of the two files differed between the checkers. | One rule in the four single-turn checkers ("The command line"). | L |

Left as they are, for the strict rule of reading (`../README.md`), which removes them by
construction - a reply is read only in the one form the prompt asks for, and anything else is
OPEN, not a guess: 4.2.d (`lstrip` takes a leading `-` or `>` off a value line), 4.2.e and
4.2.f (a value denied with `!=`, `\neq`, the not-equal sign, `(not 16748)`, `16748 is wrong`),
4.2.g (`16748 thousand`, `16748k`, `16748%`), 4.2.h (`\boxed{16748}` followed by a sentence that
takes it back) and 4.2.i (of two markers on one line the first is taken). 4.2.h and a part of
4.2.f are under "Known limits" already. A repair of the reader now would change it while
Benchmark v2.0 is being run with it.

`python -B selftest.py` after the second review of these repairs, run on 2026-12-11 in copies of
the repository that hold the public set only (no live set): 1133 of 1133 checks passed, exit code
0, both with the files of commit 931675d beside it and with the repaired `bench/scoring.py`,
`bench/grader.py` and `bench/response_norm.py` (where the stop-kind check of section K compares
with the repaired `scoring.stop_kind` directly; with the older one it notes the rows it holds to
the rule of the repair).

## Sizes

How many tokens a listing costs is **not measured**: no tokenizer of a benchmarked model was
available where the suite was built. Two estimates are computed from the characters of a prompt
and recorded for every test in the tests file (`prompt_tokens_estimated`, with `"measured":
false`):

* `chars_div_3_6` - characters / 3.6, the estimate named in the suite brief;
* `pessimistic` - `lc_tasks.est_tokens_dense`: every digit and every punctuation mark a token,
  underscores inside names included, capitals in three-letter pieces. On these listings it comes
  to about 3.0 characters per token, 1.2 times the other estimate. The one outside data point:
  the v1 long-context prompt is on record as "~54K" tokens on a Qwen model; the pessimistic count
  gives 56,617 for it, 5 % more.

The sizes follow from four numbers in `gen.py`: `num_ctx` 81,920 for all six tasks (one value, so
that the engine does not reload the model between them), an output budget of 16,000 tokens, 256
tokens set aside for the chat template, and a cap of 60,000 tokens on any prompt by the
pessimistic estimate. The context would leave 65,664 tokens for a prompt; the cap keeps 5,664 of
them free because the estimate is not a measurement. The small tier is built as requested (30,000
tokens by characters / 3.6); a large listing is shrunk - fewer filler modules, same task - until
it is under the cap.

**What holds for every seed** - the generator stops otherwise (`lc_tasks.Layout`, constants
`BUILT_FILL` and `SHRUNK_FILL_MIN`). `selftest.py` checks both sets against it and makes each of
the two stops act once, with a corridor that no listing can meet:

* a small prompt has 96.5 % to 101.5 % of the characters asked for: 28,950 to 30,450 tokens by
  characters / 3.6 (a listing built as asked for; a small listing would have to cost more than
  60,000 tokens by the pessimistic estimate to be shrunk instead, and the largest one measured
  costs 36,860);
* a large prompt is at most 60,000 tokens by the pessimistic estimate and fills at least 92 % of
  that: 55,200 to 60,000;
* so the largest prompt the generator can build, the chat template and the answer budget take at
  most 60,000 + 256 + 16,000 = 76,256 of the 81,920 tokens of context, by the pessimistic
  estimate.

**What was measured** on 2026-12-08, over the public set and the 24 seeds `910000 + 7919*k` (75
small and 75 large prompts):

| tier | characters | chars / 3.6 | pessimistic estimate | free in the context after prompt estimate, chat template and budget |
|---|---|---|---|---|
| small (lc1-lc3) | 106,700 to 109,300 | 29,640 to 30,348 | 35,540 to 36,860 | 28,804 to 30,124 |
| large (lc4-lc6) | 174,000 to 180,000 | 48,332 to 50,011 | 58,424 to 60,000 | 5,664 to 7,240 |

By the pessimistic estimate the large tier of a set is 1.62 to 1.66 times its small tier. These
are ranges of 25 sets, not bounds: another seed can fall outside them, but not outside the
corridors above. Until 2026-12-06 the budget of this suite was 32,000 tokens, which left 49,664
tokens for a prompt and made the large tier about 147,000 characters, 1.36 times the small one
(third external review, question 16).

**After the first run, compare.** A v2 runner stores the prompt token count the engine reports as
`meta.prompt_tokens` of each row (it includes the chat template).

    python checker.py --prompt-tokens tests.json results.jsonl

prints, per model and test, both estimates, the engine's count, the ratio of the engine's count
to the pessimistic estimate, and whether engine count + budget is within `num_ctx`. A ratio
above 1 means the pessimistic estimate was too low for that tokenizer; a prompt for which engine
count + budget exceeds `num_ctx` can end in `done_reason length` before the budget is spent, and
such a generation fails as unfinished. `gen.py --token-scale R` (R = measured tokens /
pessimistic estimate) rebuilds the sets with every bound scaled by a measured ratio.

Other sizes are a matter of two flags, for example `python gen.py --budget 20000
--max-prompt-tokens 56000 --seed 7 --out DIR`.

## Originality

* Nothing is taken from an existing code base, textbook or problem set. The companies, their
  services, every module, every rule and every number are produced by the generator; the domain
  is plain back-office pricing, chosen because it has no canonical solution to remember.
* The techniques inside are ordinary (range lookup, banding, percentage rounding, longest-prefix
  match, date arithmetic). What is asked is to apply *this* project's version of them, which
  exists nowhere else: which weekdays are the weekend, whether half a cent rounds up, which sites
  are exceptions.
* A new seed changes the company assigned to each task, all identifiers that vary, all numbers,
  the module order, which rule carries the defect, the question input and all hidden cases; no
  task of another seed repeats its public instance ("What the live seed protects").
  `selftest.py --seeds N` generates N further sets (seeds 1 to N) to show that the guarantees
  hold beyond the two on file, and `--width N` does the same for N of the 24 fixed seeds and
  compares each set with the public one.
* The six tasks use six different companies and three independent worlds per type, so no prompt
  shares identifiers or numbers with another.

## Regenerating and testing

    python gen.py --public               # tests_public.json and ref_public/ (byte-identical on every run)
    python gen.py --live                 # tests.json and ref/, from ..\seed_live.txt
    python gen.py --seed 7 --out DIR     # another instance set, somewhere else
    python -B selftest.py                # both sets on file and three fixed seeds; several minutes
    python -B selftest.py --set public   # one set
    python -B selftest.py --seeds 5      # plus five dry-run generations with other seeds
    python -B selftest.py --width 24     # section W on all 24 fixed seeds; prints the figures of this file

**A new season** is a new integer in `..\seed_live.txt` and `python gen.py --live`; no other file
of this suite changes. The self-test stays green without an edit, because nothing in it or in this
file depends on what the live seed happens to be, nor on how many digits it has: statements about
the generator are checked on fixed seeds, and what is checked on the live set (the size
corridors, the distance from the public set, the two entries that name the seed) is enforced by
the generator for every seed. If the generator ever cannot keep one of its guarantees for a seed,
`gen.py --live` stops with an error and writes nothing.

## Known limits

* Difficulty is designed, not measured, and so are both token estimates (see "Sizes").
* The public set tells a reader everything about the *kind* of task the live set holds. All code
  bases share one architecture (the same layering, the same kinds of rule) under different names
  and numbers; a new seed does not change it. A model cannot learn one task from another - it
  sees one prompt - but whoever has read the public set knows the architecture of the live one.
  The module of the error classes is always the first one of a listing.
* The six tasks are correlated for the same reason: a model that misreads one kind of rule (a
  weekend that is not Saturday and Sunday, say) loses several tasks at once.
* The code base is one flat namespace with banner comments instead of real packages. That is what
  lets a replacement function be appended and take effect everywhere; the price is that import
  structure, a real navigation aid, is absent.
* Six tasks times three samples is a coarse scale: a cell takes the values 0, 1/3, 2/3, 1.
* "The last version is the answer" has a price where reasoning is not tagged: a model that writes
  its drafts as fenced blocks in plain text and ends on the right one passes, but one that puts
  the right version first and then a block with a different, wrong attempt at the same function
  fails. In a bug-fix task a behaviour-changing rewrite of a second function, written out as a
  fenced draft before the model settles on the right one, is applied together with the fix and
  the reply fails. Tagged reasoning is cut away before grading and is not affected.
* A function of the code base quoted with a part left out, but without a `...` or a comment that
  begins with an ellipsis in the place of that part, counts as a rewrite of that function. That
  includes a quotation whose only mark of omission is a comment that ENDS in dots (`# the rest
  as before...`): in a bug-fix task it is applied together with the fix and the reply fails.
* The other side of the same rule: a COMPLETE final version that holds a `...` statement, or a
  comment that begins with an ellipsis (`# ... then the usual rounding`), is read as an outline -
  it is skipped and the version before it is graded, which passes the cell if that earlier
  version was right. The checker cannot tell such a version from a quotation without running it.
  The same happens to a final version Python cannot parse in which a line begins with an ellipsis
  for another reason - the continuation line of a doctest in its docstring (`...     f(i)`): in
  text that does not parse, a docstring cannot be told from code.
* Other things the one-answer rule does not see: a final version written without a fence, or in
  a fence that is never closed, after a fenced draft (the fenced draft is graded; the same holds
  in `bench/grader.py`); a function replaced through `globals()[name] = ...`; a final version
  that restores the code of the listing unchanged (it reads as the old code quoted). A block
  tagged with another language (` ```text `) that defines the function counts as a version here.
* The answer line of a trace task must hold one value. `ANSWER: 16748 for 7 racks` is rejected
  like `ANSWER: 16748 or 7`, and so is `ANSWER: 16748 cents or 167.48 EUR`; a remark or a
  conversion belongs in parentheses, after an equals sign or on another line. A writer who groups
  thousands with a dot (`16.748`) fails: the dot is read as a decimal point.
* Without the marker, a last line (or a boxed line) that holds several numbers and one of the
  hedge words fails even where the word joins no two answers ("7 racks or more at 1650 give
  11550"); so does an unmarked last line that begins with "Otherwise" or "Alternatively" although
  it is the only value of the reply, and one whose line above happens to end in "or". What the
  reader still takes although it commits to less than it seems: two numbers on an unmarked last
  line joined by a slash or a dash and no hedge word (the last one is read); `ANSWER: either
  16748` (read as 16748); a word of doubt (`probably 16748`, `16748 (I think)`: read as 16748);
  an approximation or a bound put in words outside the list of rule 3 (`c. 16748`, `ca 16748`
  without the full stop, `minimum 16748`, `max 16748`, `my best guess is 16748`, `16748
  (rounded)` - the code bases round, so the word may describe the code), or an abbreviated one
  behind the value with more text after it (`ANSWER: 16748 approx. That is all.`); a value denied in
  other words than "not", "n't", "never", "cannot" ("rather than 16748", "instead of 16748"); a
  condition or a doubt put in words outside the hedge list ("15545 unless the closure counts,
  then 16748" on an unmarked last line is read as 16748); an answer line followed by a sentence
  that takes it back without a new answer line ("No wait, the answer is 15545." is a remark, see
  rule 1); a hedge that stands in front of an in-sentence marker ("15545, or the answer is
  16748"), or on the line above an answer line.
* A float is accepted where an int is expected if it compares equal (`7150.0 == 7150` in a code
  task, `ANSWER: 7150.0` in a trace task). An exponent is not read: `ANSWER: 4473e3` gives 4473.
* The approximation rule reads words, not meaning: a model that writes `ANSWER: about 16748` out
  of habit fails although its number is exact. Exact answers it still fails, because one of its
  words or signs stands right at the value for another reason: `ANSWER: here is what you asked
  about: 16748`, `ANSWER: see above 16748` (no colon), and a comparison whose first number
  carries a unit, `ANSWER: 16748 (4400 cents < 16748)`. The prompt asks for a plain integer on
  that line.
* A generation that stops by itself exactly at the budget (its `eval_count` equals the budget) is
  read as cut at the cap and fails. The row cannot tell the two apart.
* Each tests file is about 1.7 MB because each code task carries the listing twice (prompt and
  preamble). The self-test keeps it under 2 MB; the reason on record is that ConvertFrom-Json of
  older Windows PowerShell builds refuses larger documents. (PowerShell 5.1.26100 on the grading
  host reads the 2.2 MB tests file of the coding suite.)
* `checker.py` uses `answer_text`, `answer_candidates`, `dedent_block` and `run_python` of
  `bench/grader.py`, and `score_cell`, `MixedSamplesError` and `PROTOCOL_VERSION` of
  `bench/scoring.py`. If one of them changes, `python -B selftest.py` says so.
* `bench_v2.ps1` reads `tests.json` of a suite; running a model on the public set needs that
  runner to be pointed at `tests_public.json`.

## Known issues

The audit of the pilot rows of 2026-12-09 confirmed these defects of the present `checker.py`,
in the reader of the trace tasks (`extract_int`). They are open in this version. A stricter
reading is to come with the new scoring rule (`../README.md`); this version does not change the
checker.

- **A reply without the `ANSWER:` line is read from the number its last line ends on, whatever
  that line says.** Say the expected value is 38261. A reply that says `The call returns 38398.`
  and ends with `If the holiday were a workday it would be 38261.` passes, and so does one that
  ends with a line of working (`Check: 38000 + 261 = 38261`). So a wrong answer can pass, and a
  right answer that ends on a line of working with another number fails.
- **A remark behind the value on the `ANSWER:` line may name another number.**
  `ANSWER: 38261 (sorry, I meant 38398)` and `ANSWER: 38261 (38398 if the holiday counts)` are
  read as 38261, while `ANSWER: 38261 (or 38398 if the holiday counts)` fails. A reply that takes
  its value back, or gives two, can pass.
