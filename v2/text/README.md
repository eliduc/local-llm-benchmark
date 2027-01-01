# Text suite of Benchmark v2.0

22 generated text-work tasks for open-weight models of roughly 4B-35B parameters. They replace the
ten v1 text tasks, whose checks the 2026-12-05 audit found fragile: a banned-word list that punished
a generic term, substring fact matching that rejected correct paraphrases, and a "long context" of
1,800 tokens.

"Benchmark v2.0" is the name of the new task sets. It is not the version of the scoring rules: that
is `bench/scoring.py` `PROTOCOL_VERSION`, and no file of this suite carries it.

| file | what it is |
|---|---|
| `tests.json`, `ref/<id>.ref.txt`, `ref/<id>.wrong.json` | the **live** instance set - the one a model is measured on - with its reference answers and its plausible wrong answers (each must fail), the mistake named |
| `tests_public.json`, `ref_public/` | the **public** demonstration set (seed 20261205), same layout |
| `gen.py` + `genlib/` | seeded generator: `python gen.py --public`, `python gen.py --live`, `python gen.py --seed N --out DIR` |
| `checker.py` | `grade_one(test, response, row=None) -> (ok, reason)`; `score(tests, rows) -> (cells, errors)`; CLI: `python checker.py results.jsonl [tests.json]` |
| `solve.py` | independent solvers: read only the prompt, share no code with the generator. `python solve.py [tests file] [--show-live]` - the file defaults to `tests.json` when it is there, else to `tests_public.json`; for a live set only PASS / FAIL per task is printed. (Until 2026-12-07 this was `ref/solve.py`, inside the directory of the live reference answers; `ref/solve.py` is now a forwarder that holds nothing of the live set.) |
| `selftest.py` | `python selftest.py` - exit code 0 only if every check holds; `--set public`, `--set live`, `--quick`, `--show-live` |

An instance file: `{"suite": "text", "benchmark": "v2.0", "seed": ..., "set": "public" | "live" | "custom",
"instance_set": "<12 hex digits>", "generator": "gen.py ...", "tests": [...]}`, pure ASCII.

## Two seeds: a public set and a live set

- The generator, the checker, the solvers and the **public seed** are open. `python gen.py --public`
  rebuilds `tests_public.json`; anyone can read its documents, questions, reference answers and
  wrong answers and run a model on them.
- The table is measured on the **live** set, `tests.json`. Its seed is one integer in
  `bench/v2/seed_live.txt`, outside the suite directory, shared by the five v2 suites.
  `python gen.py --live` reads it - and draws it first if the file does not exist (exclusive create:
  an existing file is never overwritten).
- The live seed is never printed and never written into a file `gen.py` produces. The header of a
  live set reads `"seed": "live-<instance_set>"`: the hash of the tests names the instance set. That
  string is what a runner copies into `meta.tests_seed` of every row, so rows say which instance
  set they were generated on without carrying the seed. All five v2 suites name their sets this
  way, with one formula for the hash (`gen.instance_id` here and in the coding, reasoning and
  long-context suites; in the agentic suite the function is `gen.set_fingerprint`, because
  `instance_id` there names the fingerprint of one task).
- `selftest.py` checks the live set like the public one but prints nothing of it: a failed check
  names the task and what was checked, `--show-live` adds the details. Where `seed_live.txt` is
  absent (a copy of the suite directory made without it) the check that `tests.json` is what
  `gen.py --live` builds is skipped, the references are read from `ref/`, and the run says so.
  (The GPU machine is not such a place: of this suite only `tests.json` is copied there, below.)
- Rotating the season is the owner's step; the procedure is in `bench/v2/README.md`, "Rotating the
  season". Only the retired live `tests.json` files and the rows are published. The old
  `seed_live.txt` and the reference answers are NOT published (the generator rebuilds every
  reference answer from the seed) until the generators take a list of retired seeds. The five
  narrow task families were widened to at least 12 sets of rules on 2026-12-09; the list of
  retired seeds is not built yet. Once it is, a rotation publishes everything, the seed included.
  Score a model on one instance set.
- `python gen.py --seed N` writes only where it is told (`--out DIR`) or reports (`--check`): the
  suite directory holds the public set and the live set and nothing else. `--out DIR` always writes
  `DIR/tests.json` and `DIR/ref/`, for any seed, so `DIR` may not be the suite directory itself - there
  those two names are the live set (`gen.py` refuses it, also for `--public --out`).
- What can be published is this directory without `tests.json`, `ref/` and `bench/v2/seed_live.txt`:
  `gen.py`, `genlib/`, `checker.py`, `solve.py`, `selftest.py`, `tests_public.json`, `ref_public/`.
  `selftest.py`, `solve.py` and the checker's command line work there on `tests_public.json`.
  `ref/` and `ref_public/` hold reference answers and wrong answers only (plus the forwarder
  `ref/solve.py`).
- What may leave the workstation (`bench/v2/README.md`, "Seeds", is the one account of this for the
  five suites): `tests.json` goes to the GPU machine (since 2026-12-14 also a second one: `v2/README.md`, "What may leave the workstation"),
because the runner reads it, and nowhere else;
  `seed_live.txt` and `ref/` never leave the workstation; the rows of live runs are not published
  until the season is rotated.

## What the live seed protects

The public set is open, reference answers included. What a model cannot have seen is the live set,
so the two must not overlap, whatever seed a season draws.

- **The guarantee, by construction.** For every seed but the public one, no task has the prompt it
  has in the public set. `gen.build` makes the public instance of every task in memory (with the same
  `--tok30` / `--tok60`); a task whose draw has the public prompt is drawn again from a further random
  stream (seed, task function name, `redraw-n`) until the prompt differs, and `gen.py` names the tasks
  it drew again (ids only). The live seed itself may not be the public seed.
- **No exceptions.** A task whose prompt had one wording for every seed could not differ; `gen.py`
  then stops with an error that names the task, unless the task is listed in
  `gen.SAME_PROMPT_AS_PUBLIC_ALLOWED`. That constant is empty: every task draws its documents, names,
  codes and figures from the seed. A task may be listed only with its reason written here, as a line
  "- `<id>`: reason"; `selftest.py` requires that line for every listed task and leaves a listed task
  out of its checks of the guarantee and of the width (tried in a scratch copy on 2026-12-09 with
  `x01_order_email` given one wording and listed: `gen.py`, `gen.py --live` and `selftest.py` ended with
  exit code 0; without the reason line, or with another task repeating its public prompt, the selftest
  failed).
- **The width, measured.** On the 24 fixed seeds 910000 + 7919*k (k = 0..23) each of the 22 tasks
  has 24 different prompts, none of them the public one, and no task had to be drawn again
  (measured on 2026-12-08). `selftest.py` builds these 24 sets on every full run and fails when a
  task shows fewer than 12 different prompts or a prompt of the public set; it also forces the
  re-draw of every task of one seed and puts the resulting set through the per-set checks.
- **The answer changes with the instance.** In the same 24 seeds every task has 24 different
  reference answers, except l01 (22) and l03 (20), whose answer is one figure in a round number of
  litres or kilograms; and the reference answer of the PUBLIC instance passes the checker on none of
  the 528 task-seeds: knowing the public answers is worth nothing on another seed.
- On those 24 sets the per-set checks of the selftest hold as well (contract, references and their
  renderings, wrong answers, no-answer cases, the independent solvers on all 528 tasks, the
  instructions): 89,476 checks, no failure, on 2026-12-08.

| task | different prompts in 24 seeds | different reference answers in 24 seeds | seeds in which the public answer also passes |
|---|---|---|---|
| x01_order_email | 24 | 24 | 0 |
| x02_roster_notes | 24 | 24 | 0 |
| x03_claims_thread | 24 | 24 | 0 |
| f01_abstain_direct | 24 | 24 | 0 |
| f02_abstain_tempting | 24 | 24 | 0 |
| f03_abstain_computed | 24 | 24 | 0 |
| c01_conflict_list | 24 | 24 | 0 |
| c02_conflict_resolve | 24 | 24 | 0 |
| r01_timeline | 24 | 24 | 0 |
| r02_exact_lines | 24 | 24 | 0 |
| r03_work_brief | 24 | 24 | 0 |
| t01_region_totals | 24 | 24 | 0 |
| t02_timesheet_merge | 24 | 24 | 0 |
| t03_shipment_rollup | 24 | 24 | 0 |
| m01_two_hop | 24 | 24 | 0 |
| m02_four_hop | 24 | 24 | 0 |
| m03_set_argmin | 24 | 24 | 0 |
| m04_temporal_join | 24 | 24 | 0 |
| l01_tank_balance_30k | 24 | 22 | 0 |
| l02_crate_chain_30k | 24 | 24 | 0 |
| l03_amended_total_60k | 24 | 20 | 0 |
| l04_void_rule_60k | 24 | 24 | 0 |

A statement of this file or a check of `selftest.py` about the generator is made on seeds that are
named (the public seed, the 24 above, the four further seeds of the selftest), never by reading the
live set: a season rotation leaves the selftest green without an edit. The one check that compares
the two sets on disk - no task of the live set has its public prompt - holds for every live seed
because of the guarantee.

## Running it

- Send `prompt` as a single user message: no system prompt, no tools.
- `num_predict` = `budget_tokens` = 16000 for every task, no retries.
- `num_ctx` per task: 24576 (18 short tasks), 53248 (two ~30k-token prompts), 81920 (two ~60k-token
  prompts); `selftest.py` checks these three counts on every instance set.
- k = 3 samples per cell; the cell score is the fraction of the samples that pass.
- Pass the JSONL row as `row`: the checker reads `eval_count`, the budget the row records
  (`meta.num_predict`, else `n_predict`, else `max_tokens`; the test's `budget_tokens` when the row
  records none) and the stop reason (`done_reason`, also `finish_reason` / `stop_type` /
  `stop_reason`, on the row or in `meta`) to know whether the generation finished. A recorded
  budget must be a positive whole number: a row with `meta.num_predict` -1 or 0 was not generated
  under the suite's budget and is a damaged row (see "Cells and the command line").
  `scoring.score_cell(rows, lambda r: grade_one(t, r["response"], r))` works as is, and
  `checker.score` applies the same cell rule.

## What each task measures

Difficulty is the intended rung (1 sanity ... 5 hard tail). "Passes" always means the whole answer is right.

| id | cat. | diff | measures | verified by |
|---|---|---|---|---|
| x01_order_email | extraction | 2 | order e-mail -> strict JSON: number words and "a dozen", ISO dates, a superseded quantity, an old PO number and a closed account as distractors | strict schema (types, no extra keys, codes as written) + values |
| x02_roster_notes | extraction | 3 | free-prose onboarding notes -> sorted roster: manager name -> staff id, fractions of full time, JSON null for missing, a corrections paragraph, a non-staff person to leave out | strict schema + values + order |
| x03_claims_thread | extraction | 4 | newest-first mail thread -> final state of 5 claims: updates must be applied in time order, amounts in cents, moved attachments, duplicate link, status vocabulary | strict schema + values + order |
| f01_abstain_direct | abstention | 2 | 6 questions, 3 not answered by the text -> `NOT_IN_TEXT`; the missing attribute is given for other depots | every answer right |
| f02_abstain_tempting | abstention | 3 | 8 questions in answerable / unanswerable pairs: other year, annex vs depot, planned capacity vs current stock, two-step lookup ending in a gap | every answer right |
| f03_abstain_computed | abstention | 4 | computed answers: a total with a missing month is `NOT_IN_TEXT`, a figure given indirectly ("60 higher than February") is answerable | every answer right |
| c01_conflict_list | contradiction | 3 | two sources in different formats (dates, litres vs m3, name order, state codes): list only the cells that state different facts, incl. a same-surname operator | exact set of (id, field) + both values |
| c02_conflict_resolve | contradiction | 4 | merge two sources under a 5-rule precedence policy (later "verified" date wins, tie -> source A, fill gaps, null) | full merged table |
| r01_timeline | rewriting | 2 | shuffled notes with times as "6:20 pm", "a quarter to nine in the morning" -> 7 lines sorted by 24-hour time, code on each line, <= 10 words | count, order, time conversion, code, word limit |
| r02_exact_lines | rewriting | 4 | 5 lines sorted by quantity, each with an EXACT word count (in the public set: 15, 13, 11, 13, 10) and three required elements | count, order, exact words per line, required elements |
| r03_work_brief | rewriting | 3 | rambling voice note -> labelled brief: owner (not the absent person), due date by date arithmetic, steps in execution order reconstructed from "directly after" cues, a task to leave out | labels in order, owner, date, step order by code, title length |
| t01_region_totals | table | 2 | 12 sales rows -> units and revenue per region, ranked by revenue | values + order |
| t02_timesheet_merge | table | 3 | two timesheet sources with an override rule, void entries and "7h30" durations -> days and minutes per employee | values + order |
| t03_shipment_rollup | table | 5 | 36 shipments in kg / t / g with a status filter -> best month and its kg, top carrier, per warehouse | values (0.5 kg tolerance) + order |
| m01_two_hop | multihop | 1 | two-hop lookup over 20 shuffled facts | final answer line |
| m02_four_hop | multihop | 3 | four-hop chain over ~80 facts; the start person has a namesake with a different chain | final answer line |
| m03_set_argmin | multihop | 4 | hop to a firm, collect its staff, take the longest-serving, two more hops | final answer line |
| m04_temporal_join | multihop | 5 | year from one fact; which team held each device that year; who headed each team that year; filter by birthplace | year + exact device set |
| l01_tank_balance_30k | longcontext | 3 | ~30k tokens: stock-take + three movements of one tank, among 13 other tanks incl. look-alike codes | final number |
| l02_crate_chain_30k | longcontext | 4 | ~30k tokens: part -> crate -> shelf (two later moves) -> bay -> supervisor; six needles, same-style statements about 25 other crates | final name |
| l03_amended_total_60k | longcontext | 4 | ~60k tokens: five figures of one block plus a later amendment that names the amended entry | final number |
| l04_void_rule_60k | longcontext | 5 | ~60k tokens: a standing rule near the top, an outage window (two entries), seven readings; sum of the valid ones and the entry number of the highest valid one | sum + entry number |

## Intended difficulty ladder

- **Sanity (1-2):** m01, x01, f01, r01, t01. A model that fails these has a reading or format problem.
- **Broad middle (3-4):** 14 tasks. Each needs every part right (all 8 abstention answers, all 6 needles, all 5
  exact word counts), so a strong 27B model with ~90% per-step reliability should land near one half.
- **Hard tail (5):** t03 (36 rows of unit conversion and grouping without tools), m04 (two temporal joins), l04 (rule +
  window + seven needles in 60k tokens).

Not yet calibrated on real models - no GPU was available where this was built. The rungs are design intent. If the first
run shows a rung is off, the knobs are plain constants in `genlib/`: rows in `tables.py` (`n = 36`), hops and facts in
`multihop.py` (`_chain_task(...)` arguments), needles / look-alikes in `longctx.py`, questions per set in `faith.py`.
Changing a knob changes only that task (every task has its own random stream).

## How answers are graded (checker.py)

0. **An unfinished generation fails, without exception** (Benchmark v2.0, all five suites). The row says whether the
   generation finished; `checker.stop_kind(test, row)` gives the kind and the reason of the verdict starts with it:
   `unfinished (cap)` - the token count reached the budget the row was generated under (`meta.num_predict`; the
   test's `budget_tokens` when the row records none; a count at the budget is the budget, whatever stop reason stands
   next to it);
   `unfinished (length)` - the engine reported `length` (also `max_tokens`, `limit`) as its stop reason;
   `unfinished (aborted)` - text, but no token count and no stop reason: the engine gave up (the v2 runners store a
   null count and `meta.reply_cut`, which the reason quotes). Nothing in the text is read then. Until 2026-12-06 a
   generation cut at the cap passed when the reply was the complete answer and nothing else, and an engine abort was
   recognised only through `bench/scoring.py` - not at all when this directory stood alone. The decision is now taken
   from the row and the test alone, so it is the same with and without the benchmark's modules. Without a row the text
   is graded as a finished generation.
1. **Only the delivered answer.** Reasoning wrappers are removed with the benchmark's canonical
   `response_norm.normalize`; the same code is written out in `checker.py` for the suite directory on its own (every
   dialect - until 2026-12-06 the stand-alone fallback knew `<think>` only), and the selftest compares the two copies.
   A reply that ends inside its reasoning, or has nothing outside it, fails.
2. **Found by position, never by searching prose.** JSON tasks: the last complete top-level JSON value of the required
   type. Short answers: the last line marked `ANSWER:`, else the final non-empty line; an `ANSWER:` line that the next
   line of text takes back is not an answer - that line opens with a retraction or a hedge (`Wait, ...`, `No, ...`,
   `Actually ...`, `Correction: ...`, `Sorry, ...`, `Or Y.`, `(or Y)`, `Hmm, Y?`, `But maybe Y.`, `Alternatively Y.`,
   `Rather, Y.`, `Make that Y.`, `Not sure.`, `Wrong.`), is nothing but another value (`Y`, `It is Y.`, `The answer is
   Y.`, another number) or offers another of the task's entities (`Y is also possible.`). A line that explains (`This
   follows from the facts about Y.`, `No other candidate fits.`) takes nothing back.
   Rewriting: the text between the last `BEGIN` / `END` lines - every line of it counts -, else the whole reply (r01:
   its last unbroken run of lines that start with a time; r02: every line; r03: the labelled lines). A draft that is
   followed by a different final answer does not count.
3. **Equivalent renderings are the same answer.** `1250` = `"1,250"` = `1250.0` = `"1 250 kg"`; `2031-03-07` =
   `"7 March 2031"`; `"Tarrow, Quenby"` = `"Quenby Tarrow"`; `KX-417` = `kx417`; case, accents, quotes, markdown marks,
   code fences, list bullets and key capitalisation do not matter. `NOT_IN_TEXT` is accepted as `not in text` /
   `Not in the text.`; `null`, `unknown`, `n/a` are not the stated token. Where the expected value is null, JSON `null`
   and the word `null` are null; `-`, an empty string, `None`, `n/a` are not.
   - **A value that is hedged, put as a question or taken back is not that value** - in every kind, outside brackets
     as well as inside: `maybe X`, `possibly X`, `X, I guess`, `I think X`, `X?`, `X - no`, `X. No.`, `X (wrong)`,
     `X, scrap that`, `X, if fact 3 is right`, `X or NOT_IN_TEXT`, a cross behind the value (the lists `_WAVER`,
     `_HEDGE`, `_MARKS` in `checker.py`). A boolean may be the word `no`.
   - **A closing remark in brackets is set aside only when it is visibly not a second answer.** It fails the value
     when it holds a hedge or a retraction (`or`, `maybe`, `perhaps`, `possibly`, `probably`, `alternatively`, `wait`,
     `actually`, `no`, `sorry`, `instead`, `could`, `might`, `guess`, `I think`, `wrong`, `ruled out`, `tbc`, `not
     sure`, a question mark, the abstention token) or what may be another value of the field's kind: another date,
     another code, an entity or word the task could also be answered with (the candidates of a short-answer task, the
     strings of the expected JSON, the other person of r03) - also by one word of its name (`(Ziahaev when back)`) -,
     a capitalised word that is not the remark's first word, a first word that is capitalised and not an ordinary
     opener (`The`, `See`, `Source` ...), or a single capital letter that does not stand behind `source` / `table` /
     `rule` ... (`D (was E)`, `D (E in source B)`, `Klouviamholm (per source B: Staetuby)` fail). A remark that opens
     with `not` rejects what it names; one that is nothing but a pointer to a source (`[entries 41, 134]`, `(Source
     A)`, `(see fact 12)`) or restates the value (`standby (S)`, `2031-06-09 (9 June 2031)`) is presentation, like any
     other explanation in lower-case words (`(the trainer's birthplace)`, `(later date in source B)`).
   - **A number** is read with its remarks: one that hedges fails it; a number inside a remark must be the value
     again (also in a notation the task accepts: `7550 (7.55 m3)`), a reference, or a calculation that gives the value
     (`4100 (3600 - 450 + 1550 - 600)`; `2350 (2000 + 400)` and `2350 (2000 + 400 = 2400)` fail); a number behind
     `entry` / `fact` / `source` ... points at a source also inside a longer remark (`2350 (the stock-take of entry 301
     and the top-ups)`), while `2350 (entry 41: 2400)` holds another figure. And a number is not read past what
     rejects, bounds, approximates or multiplies it: `not 2350`, `2350? No.`, `2350 is wrong`, `!= 2350`, `>= 2350`,
     `more than 2350`, `at least 2350`, `about 2350`, `~2350`, `2350 or more`, `2350 thousand`, `2350k`, `2350M`,
     `2350e3`, `2350+`, `2350%`, and - since the second repair of 2026-12-07 - `2350 approx`, `2350 (approx.)`, `2350 (at
     least)`, `2350 (lower bound)`, `2350 (est.)`, `c. 2350`, `2350-ish`, `2350, give or take`, `close to 2350`,
     `upwards of 2350`, `2350 plus`, `2350 tops`, `max 2350`, `2350 squared`, `2350 K`, `2350, no.`, `2350 - no` are
     not 2350; and - since the fourth review, 2026-12-08 - neither are `2350 (rounded)`, `2350 rounded`, `rounded to
     2350`, `a rough 2350`, `on the order of 2350`, `about: 2350`, `2350 about`, `2350, around`, `2350 (near)`, `2350
     odd`, `2350 and change`, `2350, to the nearest ten`, and 2350 behind the tilde operator or `\sim`. An
     approximation word that qualifies something else leaves the figure alone: `2350 (about a third of the total)`
     and `2350 litres, roughly half of the capacity` are 2350 (both failed until 2026-12-08, when "about" or "roughly"
     anywhere in a remark was taken for a hedge of the figure).
   - **The abstention token** may carry a remark that explains it: the remark must say that something is absent
     (`NOT_IN_TEXT (no siding is given)`, `(the text does not say)`, `(not stated or implied)`) and hold nothing that
     reads as an answer. A remark with a digit, a code, a number word, a guessing word or a question mark, or one
     that names no absence, is a guess (`NOT_IN_TEXT (probably RS-16)`, `NOT_IN_TEXT [RS-16]`, `NOT_IN_TEXT (twelve)`,
     `NOT_IN_TEXT (it may be twelve)`, `NOT_IN_TEXT (Tiazen Musiwev)`, `NOT_IN_TEXT (see paragraph two)`); so is the
     token put as a question (`NOT_IN_TEXT?`) or hedged (`NOT_IN_TEXT, I think`).
   - **A sentence on the `ANSWER:` line** of a multi-hop or long-context task passes when it names exactly one of the
     task's entities, the expected one - and does not name it only to reject it (`not X`, `X is ruled out`, `X? No`,
     `anyone but X`), hedge it or take it back (`maybe X`, `X, I guess`, `X - no`, `X. No.`, `X or someone else`).

   Until 2026-12-07 every closing remark was dropped unread and the single number of a value was read whatever stood
   around it: `2350 (no wait, 2400)`, `X (or Y)`, `not 2350`, `2350 thousand`, `NOT_IN_TEXT (probably RS-16)` and
   `ANSWER: not X` all passed. The first repair of that day read the remarks and the listed forms; the second one
   reads the same hedges and retractions outside brackets and in further words (`X?`, `maybe X`, `X - no`, `2350
   approx`, `X (I think)`, `X (Ziahaev when back)`, `NOT_IN_TEXT (twelve)`, a next line `Or Y.`).
4. **Strict tasks (x01-x03)** enforce what their prompts spell out instead: JSON types (number, not string), dates as
   `YYYY-MM-DD`, JSON `null`, exactly the listed keys, **codes and the listed words exactly as written** (`KX-417` is
   not `kx417` there, `Finance` is not `finance`), **a person's name given name first**. Producing that schema is the
   task there. The last three were compared leniently until 2026-12-06 although the prompts asked for them. A string
   of a strict task is the value and nothing else: no remark in brackets is set aside there (`Planning (dept)`,
   `closed (paid out)`, `Wiazaer Logistics (the buyer)` fail; until 2026-12-07 a remark took such a value past the
   strict comparison and into the lenient one), and a question mark, quotes or markup inside the string are not the
   value either (`Wiazaer Logistics?`, `**Rahan Drougirk**` fail; case, outer spaces and one closing full stop are
   not a different spelling of a name or an organisation).
5. No word lists, no banned terms, no required phrases. The only tokens looked for inside a rewritten text are codes,
   names and figures that come from the generated source.

Deliberately not accepted (each is stated in the prompt): a second JSON value after the answer, a short answer inside
a sentence without the `ANSWER:` line (unless that final line holds exactly one number), a 12-hour time in the timeline,
truncated names ("Tarrow" for "Quenby Tarrow").

### No instruction the checker ignores

The third external review (2026-12-06, finding 4) found a v1 reasoning prompt that asked for a reduced fraction while
its grader accepted any. Going through the 22 prompts of this suite found the same pattern in most of them: the checker
is lenient about presentation on purpose, and the prompts demanded the presentation anyway. Each demand was settled one
way or the other - the prompt stops asking, or the checker enforces:

| what a prompt said | what the checker did | now |
|---|---|---|
| x01-x03: codes "as written", "one of: Finance, ...", "given name then surname" | compared them like everywhere else (`kx417`, `finance`, `Tarrow, Quenby` passed) | **enforced** in the strict tasks; the prompts say "as written" / "exactly one of" for every such field |
| f01-f03: "exactly the keys ...", "a JSON number for counts, ... a string for names" | other keys and `"1,250"` as a string passed | the prompt says "with the keys" and describes the values without a type demand |
| f01-f03: "the answer is exactly NOT_IN_TEXT" | `Not in the text.` and the token with a remark in brackets passed | "answer that question with the token NOT_IN_TEXT - do not guess": a guess beside the token fails, as before |
| c01: "Write the values in normalised form: ..." | a value quoted as its source writes it passed | "in normalised form (...) or as its source writes it; both are accepted" |
| c02: `"contact" (as "Given name Surname")`, `"ext" (number)`, "Use JSON null" | name order, a number as a string and the string `"null"` passed | plain key list; "Give null for a field that has no value" |
| t01-t03, m04, l04: "(number)", "two decimals at most", "(as YYYY-MM)", "as written in the table", "(given name then surname)" | strings, any precision within the tolerance, `April 2031`, any case, either name order passed | dropped; the tolerance the checker applies is stated instead (0.01, 0.5 kg) |
| m04: device codes "in ascending order" | compared as a set | "in any order" |
| m03: "exactly as written in the facts" | case-insensitive | "Give the town's name." |
| m01-m03, l01-l03: "Only that line is graded" | a reply without an `ANSWER:` line was graded on its last line | "The last line of that form is graded; if your reply has none, its last line is graded." |
| r01: "HH:MM CODE description - ... with two digits for the hour ..., in your own words" | `7:05` passed, the code could stand anywhere, the wording was not looked at | "each line starts with the time ... in 24-hour form ... and also holds the event's code and a short description" - each part enforced |
| r02: "one sentence per line", "do not number or bullet the lines" | not checked; a numbered line passed with either word count | dropped; "a bullet or a number in front of a line is a list marker, not a word of the line" - and a numbered line that is one word short now **fails**; the padding rule the checker always applied is stated (7 of every 10 words different) |
| r03: "in exactly this layout", "DUE ... as YYYY-MM-DD", "one step per numbered line" | bold or lower-case labels, `9 June 2031` and bulleted steps passed | "in this layout", "written so that day and month cannot be confused" (an ambiguous `09/06/2031` fails, as before), "one step per line of the list" |
| r01-r03: "only the text between the last BEGIN and END is graded" | a reply without the two lines was graded all the same | the prompt says what happens without them (r01: the last unbroken run of lines that start with a time; r02: every line counts; r03: the whole reply is read as the brief) |

The review of that pass (2026-12-07) found four instructions that were still stated and not enforced, and two that a
remark in brackets got around:

| what the prompt says | what the checker did | now |
|---|---|---|
| r01: "exactly 7 lines, one per event" | between BEGIN and END only the lines that start with a time were counted: a heading, a note or an eighth line of prose passed | every line of text between the markers is one of the lines (the prompt adds "Every line between them counts as one of the 7 lines"); a line that does not start with a time **fails** |
| r02: "Without these two lines every line of your reply counts as one of the 5 lines" | a first line that ended in a colon was dropped as a lead-in, so a lead-in plus the five lines passed | no line is dropped: six lines **fail** |
| r03: "list every step of the job and nothing that is not part of it" | in a numbered list only the numbered lines were read, so the task the note says to leave out passed as an unnumbered line | the prompt adds "If you number the steps, a line under STEPS without a number is not a step and must not name any code"; such a line **fails** when it names a code (a note without a code is still not graded) |
| c02: "Give null for a field that has no value" | `"-"`, `""`, `"?"`, `"..."` and `"None"` were read as null | JSON `null` or the word `null`; everything else **fails** |
| x02 / x03: "exactly one of: ..." | `Planning (dept)`, `planning (dept)`, `closed (paid out)` passed: the remark took the value past the strict check | decided by equality in the strict tasks: the word and nothing else |
| f01-f03: "answer that question with the token NOT_IN_TEXT - do not guess" | a guess in brackets behind the token passed (`NOT_IN_TEXT (probably RS-16)`) | the remark is read: a guess **fails**, an explanation passes |

`selftest.py` keeps this from coming back: the dropped phrases must not occur in any prompt (`DROPPED`), and for
every instruction that is left a reply that breaks it must fail (`instruction_cases`, with the phrase of the prompt
that asks for it: at least two per task, and the selftest prints how many it exercised on each instance set - the
number depends on the instance, 106 to 109 in the 24 fixed seeds of "What the live seed protects").

### Reasoning-only replies

A reply that is nothing but one closed reasoning block (`<think> ... ANSWER: X </think>` and then nothing) is graded
on the text of that block: `bench/response_norm.py` hands it to the grader on purpose (a template that prefills
`<think>` makes an instruct model answer inside it). `checker.REASONING_ONLY_IS_REPLY = False` fails such replies
instead; the selftest exercises both settings. A reply that ENDS inside its reasoning always fails.

### Cells and the command line

`checker.score(tests, rows) -> (cells, errors)` applies the cell rule of `bench/scoring.py` (`score_cell`): rows with a
sample index - one row per index, its first usable row, the score is the fraction of the samples that pass; rows
without - the first usable row is the cell. A cell that holds rows with a sample index next to rows without one has no
score: it is in `errors`, the command line lists it as `ERROR`, leaves it out of the sum and ends with exit code 3.
The rule is written out in `checker.py`: where `bench/scoring.py` is importable every cell is scored by both and a
cell on which they differ is an `ERROR` too ("cell rule drift"); where it is not, the same file gives the same
printout and exit codes, and a line on stderr says which rule scored. (Until 2026-12-06 nothing was scored without
`bench/scoring.py`.) Exit code 1: the results file is not UTF-8 or a line of it is not JSON. A cell with a row
whose `meta` is not an object is an `ERROR` too, with and without `bench/scoring.py`, and so is a cell with a damaged
row (`checker.damaged`): a token count or a recorded budget that is there and is not a whole number (`"16,000"`,
`"abc"`, a list), or a recorded budget that is not positive (`meta.num_predict` -1, an engine's "no limit"; 0).
Whether that generation finished under the suite's budget cannot be told, and `grade_one` on such a row answers
`damaged row: ...`. A budget that is not positive is never compared with the token count and nothing falls back to
the budget of the test. This is the rule decided on 2026-12-08 for all five v2 checkers and `bench/v2/aggregate.py`
(fourth external review, finding 3.4: until then this checker graded such a row under the test's budget, and the
review found three other checkers calling every such row cut); `selftest.py` compares `damaged()` with the
reasoning checker's statement by statement. A whole number is an integer, a float without a fraction, or text that
holds the digits 0-9 with an optional sign and blanks around them, and it is a count or a budget only below 10^12 in
magnitude (`checker.COUNT_LIMIT`, the bound of all five v2 checkers): a number of 10^12 or more in either direction,
an integer of 400 digits, `Infinity`, or text of more than 12 digits is "not a whole number", a damaged row.
`damaged()` answers for every value a JSON document can hold and raises on none (until the pass of 2026-12-09
this checker had no bound, and a recorded budget of 400 digits ended it and the command line with an
`OverflowError`).

A token count below zero makes a damaged row as well. A row whose `eval_count` is a whole number below zero - `-1`, `-5`, `"-5"`, `-1.0` - carries a
count no engine gave: `grade_one` answers `damaged row: eval_count -5 is negative - whether the
generation finished cannot be told`, and the cell is not scored. Zero stays a count. (External
review of 2026-12-09, finding 3.1: until that day such a row was graded as a finished answer.
The statements are the same in the five v2 checkers.)

Per model the command line prints the sum of the cell scores out of the number of tests of the instance file, and
marks a model that has rows for only a part of the tests `[INCOMPLETE: rows for N of M tests - not a suite score]`
(since 2026-12-07; the reasoning checker printed that note already). It refuses rows of another instance set: the
runners copy the seed entry of the tests file they read into every row (`meta.tests_seed`), and a results file that
holds rows stamped with another entry than the tests file named on the command line - the public set against the live
one, or a live set of another season - is refused as a whole (`checker.rows_of_another_set`): `NOT SCORED`, with the
number of such rows per set, nothing is scored, exit code 1; rows without a stamp are graded as they stand (until the
integration of 2026-12-07 the stamp was not looked at). A cell with a sample index that is not a whole number (1 next
to `"1"`) is an `ERROR`, as in `bench/scoring.py`. Beyond that it grades what it is given: it does not check under
which conditions a row was generated (a row made with a larger budget than the suite's is a finished answer for it);
`bench/v2/aggregate.py` is where run conditions are compared, and it does not score a row without a stamp. Arguments: `python checker.py results.jsonl [tests file]`; the two files may be given
in either order (the results file is the one that ends in `.jsonl`), here and in the reasoning checker.

Since 2026-12-11 (external audit, 4.3.c, 4.3.e, 4.3.f, 4.3.i) the four single-turn checkers of coding, long context,
reasoning and text share these rules of the command line and of `grade_one`. A test whose definition carries
`"annulled"` is listed (`annulled, in no sum and no count`) and counts nowhere: not in the sum, not in the number of
tests, and a cell of it that cannot be scored does not set the exit code (until then the field was not read here). A
model whose cells hold different numbers of samples is marked `[INCOMPLETE: cells hold N to M samples - not a suite
score]`. Exit code 0; 1 nothing was scored (the tests file cannot be read - until then a traceback -, the results
file is not UTF-8, a line of it is not JSON, rows of another instance set); 2 a wrong command line; 3 a cell of a
test that is not annulled could not be scored. `grade_one` asks in the order transport failure, damaged row,
unfinished generation, empty response (until then an empty response was named first, so an empty reply at the cap
read "empty response"; the verdict was FAIL either way); `stop_kind` names no kind for a transport failure - a row
with `ok_http` false or a response that begins with `ERROR:` (`bench/v2/aggregate.py` counted such a sample as "no
answer" and as an unfinished generation; the `ERROR:` text since the second review of these repairs, the rule
`bench/scoring.py` follows since its own repair of 2026-12-11). A response with text, no positive token count and a
stop reason other than `stop` (`error`, `unload`, ...) is an aborted generation, as `bench/scoring.py` reads it since
that repair (until then it was graded as finished).

### What the external audit of 2026-12-11 changed in the reading, and what it left

Repaired - each a case where the reading decided against the prompt's own form, or let a wrong reply pass; none of
them is a question of reading leniently, and `selftest.py` checks each with the case that showed it
(`check_audit_1211`):

- **A field of the work brief given twice with two values** (4.4.e): `OWNER: A` and then `OWNER: B` passed on the
  first one. Now the brief fails ("field OWNER is given twice, with two values"); the same for `TITLE` and `DUE`. The
  same value twice (in another letter case, or a date in another notation) is read as before. Under `STEPS` a line
  that begins with `Due:`, `Title:` or `Owner:` is a step when it carries a list marker (`- Due: ...`), and also when
  the steps carry none; only when the steps are numbered is such a line without a number a second field (second
  review of 2026-12-11: the first form of the check failed a brief whose bulleted step began with `Due:`).
- **A number in bold** (4.4.f): `**1.** Close valve VA-63` was not taken for a numbered line. A step of the brief
  that is only a code (`**1.** VA-63`) passed although `1. VA-63` fails, and exact lines and timeline lines numbered
  that way failed. A marker in `*` or `_` emphasis is now a marker.
- **`AM` or `PM` in the description of a timeline line** (4.4.g): `14:00 - PM team signs off` was read as 2 p.m. plus a
  description. `AM` / `PM` belongs to the time only when nothing but blanks stands between them; `07:00 PM team ...`
  still reads as 7 p.m. and fails - which of the two the writer meant cannot be told.
- **A final JSON that does not parse** (4.4.i): when the last JSON value of a reply was broken by a comment (`//`,
  `#`, `/* */`) between its brackets, or written with keys without quotes, the draft before it was graded - a wrong
  final value passed on a right draft. Now such a final value is a broken final answer and fails, as a final value
  with a trailing comma, single quotes or a missing bracket did already, and as the same value alone always did.
  Second review of 2026-12-11: the first form of the pattern read a run of `//` or `#` in more than one way and its
  time grew exponentially (`[` and 20 pairs `//`: 28 s); each comment is now read in one way only, the opener is
  looked at over its next 1,000 characters for the new forms, and `selftest.py` times the runs that showed it. The
  form read before 2026-12-11 - blanks and a key in quotes - is still looked at over any distance (its pattern is
  linear), so a broken final with 1,100 blanks or line breaks before its first key fails as it did then (integration
  of 2026-12-12; the window alone had let it pass). A remark on the shape of the answer with keys without quotes
  before the name of a type (`Shape used: [{region: str, units: int}]`) is no final answer and does not fail a right
  reply. Known limits: a remark of that kind whose keys stand in quotes (`[{"region": str}]`) is still read as a
  broken final, as before 2026-12-11 (this fails closed); a broken final whose bare keys stand before type-like bare
  values, or whose first key lies behind a comment or stands without quotes more than 1,000 characters after its
  bracket, is not recognised and the draft before it is graded (this fails open, as every such form did before
  2026-12-11, when no comment and no key without quotes was recognised at all).
- **The copy of `bench/response_norm.py`** (3.1.1.a, 3.1.1.c, 3.1.2, 3.1.3, 3.1.4.a, 3.1.4.b; second review of
  2026-12-11). The copy in `checker.py` follows the repair of `bench/response_norm.py` (commit b74ee36 of that
  repair): a second Gemma-4 or Inkling-2 terminator ends a block that is not reasoning instead of erasing the answer
  before it, and a Gemma `final` block is read as the answer; a harmony `analysis` or `to=self` block that runs
  unterminated to the end is open reasoning; a harmony token quoted inside closed reasoning no longer replaces the
  reply; `<thinking> ... </thinking>` is reasoning. The checker uses `bench/response_norm.py` itself wherever it is
  importable, so the verdicts move with that file; until both files are merged `selftest.py` fails the comparison of
  the two copies and says why.

Left as they are:

- 4.4.a-4.4.d (`ANSWER: 2350` followed by `NOT_IN_TEXT` or by `{"answer": 9999}`, `45 min` read as a minimum,
  `100 = 2350` and unpaired brackets around the number) are readings that the strict rule of reading (`../README.md`)
  removes by construction: an answer is read only in the one form the prompt asks for, and anything else is OPEN, not a
  guess. A repair of the reader now would change it while Benchmark v2.0 is being run with it.
- 4.4.h: `[] (no conflicts)` fails as "no JSON array" while `[]` passes. No list task of the suite has the empty list
  for its answer (0 of 192: 186 in 31 generated sets and 6 in the public one; c01 plants five or six conflicts), so the
  FAIL is right in substance; the reply also breaks the prompt's "JSON only".
- 3.1.1.b (the close-only Inkling form in `bench/grader.py`'s v1 path) is not a question of this checker.

`python -B selftest.py` after the second review of these repairs, run on 2026-12-11 in copies of the repository that
hold the public set only (no live set): with the repaired `bench/response_norm.py` and `bench/scoring.py` beside it,
`ALL 28293 CHECKS PASSED`, exit code 0; with the files of commit 931675d beside it, 1 of 28277 checks fails - the
comparison of the copy with the older `bench/response_norm.py`, as it must until the two are merged.

## Originality

- Nothing is taken from a published problem set or benchmark. Every document, table, fact base and journal is rendered
  by `genlib/` from the seed.
- All entities are invented (syllable-built names of people, towns, firms; random codes and figures), so no answer can
  be recalled; the same question has a different answer under every seed.
- Another seed replaces a leaked instance set. `selftest.py` re-checks four further seeds on every full run.
  During development (2026-12-05) 840 other seeds were swept (380 of them after all 22 solvers existed): the one
  generator fault found (a padding table one entry short in r02) was fixed, and no instance remained on which a
  reference fails, a wrong answer passes or a solver disagrees. That sweep was not repeated after 2026-12-06; the
  changes of that day and of 2026-12-07 do not touch what the generators draw (the public instance set differs from
  the earlier ones in the wording of the instructions of r01, r02 and r03 and in one added field, `not_owner` in r03).
- `solve.py` re-derives every expected answer from the prompt text alone, which is the evidence that each task is
  solvable and states one answer (the generator's own reference could not show that).

## Long context

`l01`/`l02` are ~108,000 characters (30,000 tokens at characters / 3.6), `l03`/`l04` ~216,000 characters (60,000);
`selftest.py` fails a set in which one of them is more than 3% off its nominal size. Each is one journal of numbered
entries, about 400 in the two smaller documents and about 800 in the two larger ones (395 to 428 and 770 to 808 in
the 24 fixed seeds of "What the live seed protects"; the filler decides the number). The needles are ordinary
entries; with the entries that make the same kind of statement about other objects they are 56 to 108 of a
document's entries in those seeds. Among the other objects are look-alikes of the target (codes with the digits
swapped, another letter, an extra digit or a neighbouring number; in l02 a part with the same noun and a crate
number with two digits swapped). Needles are spread over the whole document, one per slice.

The filler is plain prose with few digits and few invented names, so a real tokenizer should count fewer tokens than
characters / 3.6 (my hand estimate on sample entries is about 4.0 characters per token; no tokenizer was available to
measure it). Prompt + 16,000 + template must stay within 81,920: for the public set the larger of the two is
60,215 + 16,256 = 76,471. **Check `prompt_eval_count` of l03/l04 on the first run**; if any model reports more than
65,600, regenerate with `--tok60 56000` (the header of the instance file records the sizes).

## Self-test

`python selftest.py` checks, for each instance set on disk: the contract of the file and its header; that it is
exactly what `gen.py` builds; every reference in several renderings; every wrong answer; the no-answer cases of every
task (empty, reasoning only, unfinished reasoning, refusal, right answer replaced by a wrong one, and the complete
reference answer in an unfinished generation of each of the three kinds); the 22 independent solvers; the
instructions of every prompt (above). Once per run: the value normalisation and the stop kinds; the cell rule and the
command line with `bench/scoring.py`, in a process where neither it nor `response_norm.py` can be imported (same
printout), and with a `scoring.py` that scores a cell differently (an `ERROR`); `stop_kind` against
`scoring.stop_kind` on synthetic rows; the copy of the normaliser against `response_norm.py`; degenerate replies; that
`gen.py --live` neither prints nor writes the live seed; a recorded budget that is not positive under each of the
three keys (-1, 0, `"-1"`, -1.0: a damaged row, never a cap, never the budget of the test); what the live seed
protects (the guarantee, the empty exceptions constant and - unless `--quick` - the forced re-draw of every task and
the width over the 24 fixed seeds); and, unless `--quick`, all of the per-set checks again for four more seeds.
Timing checks use the CPU time of the process, not a wall clock: the workstation is shared.

The cases of the fourth review (2026-12-08, `review4_cases` in `selftest.py`), run against the checker as it stood
on 2026-12-07 on five instance sets (the public seed and the four further seeds of the selftest): the reviewer's
own line - a number behind "approximately" - and its plain neighbours (`about`, `around`, `~`, `roughly`, the "almost
equal" sign) failed already; of the 2,205 replies of that list that must fail 1,265 passed (the further spellings:
`2350 (rounded)`, `a rough 2350`, `2350, about`, the tilde operator ...), and of its 385 replies that must pass 220
failed (the figure with a remark such as `(about a third of the total)`). None of the 9,087 other cases of the
selftest on those five sets changed its verdict. No task of this suite asks for a reduced fraction, so the
reviewer's second line has no counterpart here.

The leftovers of that review (`leftover4_cases` in `selftest.py`; closed in the pass of 2026-12-09). The review
of the repair listed spellings that still read as the figure: a bound or a "not equal" written as a LaTeX command
(`\geq 2350`, `\le 2350`, `\neq 2350`, `\gg 2350`, `\gtrsim 2350`, `\approxeq 2350`), a range written with dots or
an ellipsis (`2350..2400` read as its lower end), `of the order of 2350`, `2350 (nearest integer)`, `2350 ca.` and
`2350 (ca.)`, the small tilde (it stood in the pattern but was folded away before the pattern was applied), the signs
for "much greater" and "much less", and in JSON string values `aprox 151` and `151 something`. They fail now. Run
against the checker as it stood before that pass, on the public set and the fixed seeds 910000 and 917919: of the
1,245 replies of the list that must fail 924 passed (the rest are strings in strict tasks, which fail whatever they
say, and one form that failed already); the 117 replies that must pass - the plain figure, `exactly 2350`, `= 2350`,
and the figure with a remark that holds the words the new patterns look for, such as `2350 (the nearest depot is not
involved)` - passed before and pass now. None of the 6,909 other replies the selftest builds for those three sets
changed its verdict. Probes with honest lines of other kinds - units, thousands separators (`2,350`, `2 350`,
`2'350`), `The tank holds 2350 litres.` - found no line that turned from pass to fail. Left open, because no pattern
for them was found that an honest answer could not also match, or because they are no English: `virtually 2350`,
`practically 2350`, `tends to 2350`, `2350 in round numbers`, `2350 (an approximation)`, `approximating 2350`,
`half of 2350`, `2350 percent`, and words of other languages (`etwa 2350`, `environ 2350`); 68 of the reviewer's 476
hostile lines still pass (116 before). A figure with the remark `(rounded from 2349.6)` fails, as `2350 (rounded)`
does since the fourth review: no task of this suite takes a rounded figure.

The final check of that round (2026-12-09; `final4_cases` in `selftest.py`) probed the neighbours once more. Closed:
misspelled `appx 2350`, `near to 2350` and `nigh on 2350`, a half of the figure (`half 2350`, and `half of 2350`,
which the paragraph above still lists as open), `2350 to two significant figures`, and "close" behind the figure
(`2350 (close)`, `2350, close enough`). And in the other direction: an answer that DENIES rounding failed - `2350 (no
rounding needed)`, `2350, no rounding`, `2350 (no approximation)`, `2350 (exact, not rounded)` - on "no" or "not",
which reject a value, and on "rounding" or "rounded", which approximate one. Such a phrase is now set aside before
the value is read (`_NOT_ROUNDED`); whatever else the value says is read as before (`about 2350, no rounding` and
`2400 (not rounded: 2350)` still fail). On the public set, where two of the 22 tasks have a line answer that is a
number: the 20 replies of the list that must fail all passed before and none does now; of the 14 that must pass 2
passed before and all do now. Every other case the selftest builds has the verdict it had. Of the 154 neighbouring
lines of the critic's probe 3 still pass (11 before) and are left open: `c 2350`, a bare letter for "circa" that an
honest value can also hold; `2350 per cent`, the two-word form of `2350 percent`; and `2350 e3`, the exponent behind a
blank, which is read as an identifier (`2350e3` fails).

The cases added on 2026-12-06, run against the checker as it stood before (three instance sets): the reference answer
in an unfinished generation passed in 198 of 198 cases, the instruction-breaking replies in 30 (strict codes 18,
listed words 6, name order 3, a list marker counted as a word 3) plus the 3 numbered-line cases; the right-answer
renderings (777) and the generators' wrong answers (373) got the same verdicts before and after.

The cases added on 2026-12-07 (review of that repair), run against the checker as it stood after the first repair,
on six instance sets (the public set, the live set of that day, four further seeds; the figures of this paragraph
and the next are records of that day, not properties of a later live set): 1,446 replies that must fail passed it -
1,362 of the
`review3_cases` (a hedge, a retraction or another value in a remark; a number or an entity the line rejects, bounds
or multiplies; a guess in brackets behind the abstention token; a stand-in for null; lines inside BEGIN / END that
are not counted; the excluded task under the numbered steps; an answer line taken back by the next line) and 84
instruction cases; on the public set alone 240. None passes now. Unchanged before and after: 1,556 renderings of
the right answer and 748 further replies that must pass (all pass), 744 wrong answers of the generators and 3,448
other replies that must fail (all fail). The text checker has never graded a stored answer: no model has run these
tasks, so there is no real reply on which the stricter reading of remarks could be measured; a right answer with an
explanatory remark that names another entity of the task (`Fymigate (the birthplace of Dredyrd Gaekend)` on a
multi-hop task) now fails, as the same words written as a sentence on the answer line always did.

The cases of the second repair of 2026-12-07 (`repair3_cases` in `selftest.py`: a value hedged, questioned,
bounded or taken back outside brackets; the same inside brackets in further words; a name or a bare capital letter
in a remark; a guess behind the abstention token in words; the line after the answer line), run against the checker
as it stood after the first repair, on the same six instance sets: of 2,702 replies that must fail 1,975 passed it
(326 of 446 on the public set alone; 2,295 passed the checker of the snapshot before round 3); none passes now. Of
the 258 replies of that list that must pass, 12 failed before (a number with an entry reference inside a longer
remark) and all pass now. Every other case of the selftest got the same verdict before and after: 1,556 renderings
of the right answer and 748 further replies that must pass, 744 wrong answers of the generators and 4,894 other
replies that must fail. Again no real reply exists to measure on; what the stricter reading costs is stated under
"Known limits".

### Known limits of the reading

- A remark is read by form, and what may be another value fails it - so an explanation with a name in it is lost:
  `Stake Glymordard (the mayor of Jipalford)` and `Klouviamholm (Oldtown in the old file)` fail like `Klouviamholm
  (Staetuby)`; `Klouviamholm (later date in B)` fails where `(later date in source B)` passes. A remark in lower-case
  words that offers another value in words the checker does not list still passes.
- A count in a remark next to a number is "another number": `2350 (after 3 draws)` fails, although the 3 is not an
  answer. So does a date there (`2350 (as of 2031-03-07)`), and a percentage (`2350 (about 33% of the total)`): an
  approximation word is set aside only in front of a fraction word (`about a third`, `roughly half`), and only
  behind the figure.
- A hedged value fails (`It could be X`, `probably 2350`), unlike in the reasoning suite, where one uncertain value is
  one value: here the prompts of the abstention tasks say "do not guess", and the answers are read off a text. The
  hedging and retracting words are lists (`_WAVER`, `_HEDGE`, `_NUM_WAVER`, `_NUM_NOT_BEFORE`, `_NUM_NOT_AFTER`): a
  hedge in other words passes - `2350, I'd say`, `2350, to the best of my knowledge`, `X, in theory`.
- Only the first line of text after the `ANSWER:` line is read for a retraction: one further down is missed, and so is
  a sentence there that argues for another value without being nothing but that value (`Verification gives 2400, so
  the answer is 2400.`).
- A lower-case `m` behind a number is taken for metres (`2350m` is 2350); `k`, `K`, `M`, `mn`, `bn` and `e3` multiply.
  The exponent counts only when it is written against the number: `2350 e3` is read as 2350 and an identifier.
- A remark that denies rounding is set aside in the forms the checker lists (`_NOT_ROUNDED`: `no rounding`, `not
  rounded`, `without rounding`, `no approximation`, `rounding was not needed`). A denial in other words still fails
  on its "rounded": `2350 (nothing was rounded)`.

## Known issues

The audit of the pilot rows of 2026-12-09 confirmed these defects of the present `checker.py`.
All but the first are open in this version. A stricter reading is to come with the new scoring rule
(`../README.md`).

- **A count in words followed by a noun** was closed on 2027-01-01: `two ferry trips a day` reads as 2, as
  `two` and `2 ferry trips a day` do. Until then a right answer in the source's own words failed. A number word
  followed by three or more words of its own (`two of the older ferry trips`) is still not read.
- **A number word next to the value is not read.** `2 (three on Sundays)` and `2 and a half` are
  read as 2, while `2 (3 on Sundays)` fails. An answer that gives a second value in words can
  pass.
- **The unit behind a figure is not read.** `7,410 square kilometres` counts as 7410 where the
  question asks for square metres. A wrong answer can pass.
- **`r03`, the work brief, checks "no other code" against the codes of the task only.** A step
  that names a code the task does not hold passes, and a step whose own code is written with a
  blank inside it fails. A wrong brief can pass, and a right one can fail.
- **An explanation on the answer line that names another person or place of the task fails the
  line** ("Known limits of the reading", above). A right answer can fail.
