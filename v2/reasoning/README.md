# Reasoning suite of Benchmark v2.0

28 procedurally generated reasoning tasks for open-weight models of roughly 4B-35B parameters. They
replace the ten v1 tasks, of which the 2026-12-05 audit found nine near the ceiling (78-98% pass) and
one passable only with a 45K-token retry, graded by a checker that fell back to the body of the
response (it passed 46 rows whose reasoning merely mentioned the expected word).

"Benchmark v2.0" is the name of the new task sets. It is not the version of the scoring rules: that
is `bench/scoring.py` `PROTOCOL_VERSION`, and no file of this suite carries it.

Every task is a **generator plus an exact solver**: the instance (numbers, graph, clues, statements)
is drawn from the seed, the solver computes the answer and rejects the instance unless the answer is
unique, and a second, independently written solver recomputes it. The answer is always one short
value on a committed final line, and the checker reads that line and nothing else.

| file | what it is |
|---|---|
| `tests.json`, `ref/` | the **live** instance set - the one a model is measured on - and its reference solutions |
| `tests_public.json`, `ref_public/` | the **public** demonstration set (seed 20261205) and its reference solutions |
| `gen.py` + `rlib/` | seeded generator: `python gen.py --public`, `python gen.py --live`, `python gen.py --seed N --out DIR` |
| `checker.py` | `grade_one(test, response, row=None) -> (ok, reason)`; `score(tests, rows) -> (cells, errors)`; CLI: `python checker.py tests.json results.jsonl [model]` |
| `crosscheck.py` | independent re-solver for every family: `check(test) -> (answer, method)`; `python crosscheck.py [tests file] [--show-live]` - the file defaults to `tests.json` when it is there, else to `tests_public.json`; for a live set it prints id, family and ok / FAIL only, the answers with `--show-live` |
| `ref*/<id>.md`, `ref*/answers.json` | task, reference solution and the final line, as a model would deliver it |
| `selftest.py` | `python selftest.py` - exit code 0 only if every check holds; `--set public`, `--set live`, `--quick`, `--show-live` |

A file is pure ASCII: `{"suite": "reasoning", "benchmark": "v2.0", "seed": ..., "set": "public" | "live" |
"custom", "instance_set": "<12 hex digits>", "tests": [...]}`.

## Two seeds: a public set and a live set

- The generator, the checker, the re-solver and the **public seed** are open. `python gen.py --public`
  rebuilds `tests_public.json` byte for byte; anyone can read its tasks, solutions and traps and run
  a model on them.
- The table is measured on the **live** set, `tests.json`. Its seed is one integer in
  `bench/v2/seed_live.txt`, outside the suite directory, shared by the five v2 suites.
  `python gen.py --live` reads it - and draws it first if the file does not exist (exclusive create:
  an existing file is never overwritten).
- The live seed is never printed and never written into a file `gen.py` produces. The header of a
  live set reads `"seed": "live-<instance_set>"`: the hash of the tests names the instance set. That
  string is what a runner copies into `meta.tests_seed` of every row, so rows say which instance
  set they were generated on without carrying the seed. `ref/` of a live set says the same. All
  five v2 suites name their sets this way, with one formula for the hash (`gen.instance_id` here
  and in the coding, text and long-context suites; in the agentic suite the function is
  `gen.set_fingerprint`, because `instance_id` there names the fingerprint of one task).
- `selftest.py` checks the live set like the public one but prints nothing of it (no answer, no
  prompt, no trap); a failed check names the task and what was checked. `--show-live` adds the
  details. Where `seed_live.txt` is absent (a copy of the suite directory made without it) the one
  check that needs it - `tests.json` is what `gen.py --live` builds - is skipped, and the run says so.
  (The GPU machine is not such a place: of this suite only `tests.json` is copied there, below.)
- Rotating the season is the owner's step; the procedure is in `bench/v2/README.md`, "Rotating the
  season". Only the retired live `tests.json` files and the rows are published. The old
  `seed_live.txt` and the reference answers are NOT published (the generator rebuilds every
  reference answer from the seed) until the generators take a list of retired seeds. The five
  narrow task families were widened to at least 12 sets of rules on 2026-12-09; the list of
  retired seeds is not built yet. Once it is, a rotation publishes everything, the seed included.
  Results on different instance sets are not comparable cell by cell: score a model on one set.
- `python gen.py --seed N` writes only where it is told (`--out DIR`) or prints (`--print`): the suite
  directory holds the public set and the live set and nothing else. `--out DIR` always writes
  `DIR/tests.json` and `DIR/ref/`, for any seed, so `DIR` may not be the suite directory itself - there
  those two names are the live set (`gen.py` refuses it, also for `--public --out`).
- `python gen.py --live --print` prints the whole live set, answers included (the selftest compares it
  with `tests.json`); only the seed is never printed.
- A copy of this directory without `tests.json`, `ref/` and `seed_live.txt` is the publishable part:
  `selftest.py`, `crosscheck.py` and the checker's command line work there on `tests_public.json`.
- What may leave the workstation (`bench/v2/README.md`, "Seeds", is the one account of this for the
  five suites): `tests.json` goes to the GPU machine (since 2026-12-14 also a second one: `v2/README.md`, "What may leave the workstation"),
because the runner reads it, and nowhere else;
  `seed_live.txt` and `ref/` - which holds every answer of the live set - never leave the
  workstation; the rows of live runs are not published until the season is rotated.

## What the live seed protects

The public set is open, reference solutions included. What a model cannot have seen is the live set,
so the two must not overlap, whatever seed a season draws.

- **The guarantee, by construction.** For every seed but the public one, no task has the prompt it
  has in the public set. `gen.build` makes the public instance of every task in memory; a task whose
  draw has the public prompt is drawn again from a further random stream (seed / task id / family /
  `redraw-n`) until the prompt differs, and `gen.py` names the tasks it drew again (ids only). The
  live seed itself may not be the public seed.
- **No exceptions.** A family whose prompt had one wording for every seed could not differ; `gen.py`
  then stops with an error that names the task, unless the task is listed in
  `gen.SAME_PROMPT_AS_PUBLIC_ALLOWED`. That constant is empty: every family draws its prompt from
  the seed. A task may be listed only with its reason written here, as a line "- `<id>`: reason";
  `selftest.py` requires that line for every listed task and leaves a listed task out of its checks
  of the guarantee and of the width (tried in a scratch copy on 2026-12-09 with `r01` given one
  wording and listed: `gen.py`, `gen.py --live` and `selftest.py` ended with exit code 0; without
  the reason line, or with another task repeating its public prompt, the selftest failed).
- **The width, measured.** On the 24 fixed seeds 910000 + 7919*k (k = 0..23) every task has 24
  different prompts, none of them the public one, and no task had to be drawn again (table below,
  measured on 2026-12-08). `selftest.py` builds these 24 sets on every full run and fails when a
  task shows fewer than 12 different prompts or a prompt of the public set; it also forces the
  re-draw of every task of one seed and puts the resulting set through sections C, D and E.
- **The answer changes with the instance.** The last column counts in how many of the 24 seeds the
  reference solution of the PUBLIC instance passes the checker on that seed's instance, i.e. how
  often knowing the public answer would have been enough: 30 of 672 task-seeds - 0 of 96 on the
  fraction tasks, 14 of 480 on the integer tasks, 16 of 96 on the four label tasks, whose answer
  is one of four names or one of six to ten steps and so repeats by chance (see "Known limits",
  guessing floors).
- On those 24 sets every check of sections B to E holds as well (reference solutions pass, the stored
  wrong answers fail, the independent solver agrees): 118,924 checks, no failure, on 2026-12-08.

| task | answer | different prompts in 24 seeds | different answers in 24 seeds | seeds in which the public answer is also right |
|---|---|---|---|---|
| r01 | one of 4 names | 24 | 9 | 4 |
| r02 | integer | 24 | 19 | 2 |
| r03 | integer | 24 | 18 | 0 |
| r04 | 3-digit code | 24 | 24 | 0 |
| r05 | fraction | 24 | 23 | 0 |
| r06 | one of 8-10 steps | 24 | 8 | 2 |
| r07 | integer | 24 | 13 | 3 |
| r08 | 2-digit code | 24 | 18 | 1 |
| r09 | integer | 24 | 23 | 0 |
| r10 | integer | 24 | 22 | 0 |
| r11 | integer | 24 | 23 | 0 |
| r12 | integer | 24 | 20 | 0 |
| r13 | integer | 24 | 23 | 0 |
| r14 | integer | 24 | 12 | 1 |
| r15 | integer | 24 | 15 | 1 |
| r16 | one of 7 statements | 24 | 6 | 3 |
| r17 | one of 6-9 steps | 24 | 6 | 7 |
| r18 | fraction | 24 | 24 | 0 |
| r19 | integer | 24 | 22 | 0 |
| r20 | integer | 24 | 18 | 2 |
| r21 | integer | 24 | 18 | 1 |
| r22 | integer | 24 | 17 | 0 |
| r23 | fraction | 24 | 24 | 0 |
| r24 | integer | 24 | 11 | 0 |
| r25 | integer | 24 | 23 | 0 |
| r26 | 3-digit code | 24 | 24 | 0 |
| r27 | integer | 24 | 12 | 3 |
| r28 | fraction | 24 | 23 | 0 |

A statement of this file or a check of `selftest.py` about the generator is made on seeds that are
named (the public seed, the 24 above, the public seed + 1), never by reading the live set: a season
rotation leaves the selftest green without an edit. The one check that compares the two sets on
disk - no task of the live set has its public prompt - holds for every live seed because of the
guarantee.

## Running it

- Send `prompt` as a single user message: no system prompt, no tools.
- `num_predict` = `budget_tokens` = 48000 for every task, no retries.
- `num_ctx` = 53248 for every task, so the model is loaded once for the whole suite. The prompts are
  short; `selftest.py` fails an instance set in which a prompt, counted pessimistically at two
  characters per token, does not fit next to the budget.
- k = 3 samples per cell; the cell score is the fraction of the samples that pass.
- Pass the JSONL row as `row`. The checker needs it to know whether the generation finished: it reads
  `eval_count` against the budget the row records (`meta.num_predict`, else `n_predict`, else
  `max_tokens`; the test's `budget_tokens` when the row records none) and the stop reason
  (`done_reason`, also `finish_reason` / `stop_type` / `stop_reason`, on the row or in `meta`).
  A recorded budget must be a positive whole number: a row with `meta.num_predict` -1 or 0 was not
  generated under the suite's budget and is a damaged row (see "Cells").
  `scoring.score_cell(rows, lambda r: grade_one(t, r["response"], r))` works as is, and
  `checker.score` applies the same cell rule (see "Cells").
- Prompts are pure ASCII on purpose: congruences are written `a = b (mod m)` with the meaning stated
  in the task. The v1 runners post the request body as a string, which Windows PowerShell 5.1 encodes
  as ISO-8859-1; a congruence sign would have reached the model as `?`.
- An instance file holds `expected`, `traps` and `params` right next to `prompt`: the runner must post
  the `prompt` field and nothing else, and it must store the stop reason the engine reports.

Fields of a test: `id`, `title`, `title_ru`, `category`, `difficulty`, `family`, `level`, `prompt`,
`verify_type` (`integer` / `fraction` / `label`), `expected`, `labels` (label tasks), `restates` (label
tasks that ask "which owner ...?": the predicates with which that question is answered as a sentence,
see rule 5), `code_digits` (answers that are a string of digits), `budget_tokens`, `num_ctx`, `measures`, `difficulty_estimate`
(`level`, `basis`, `solver_metrics`), `traps` (plausible wrong answers, each with the mistake that
produces it) and `params` (the instance data the re-solver works from). Only `prompt` goes to the model.

## What each task measures

`d` is the intended rung: 1 sanity, 2 easy, 3 the middle (a strong 27B model should pass about half
the time), 4 hard, 5 the tail that today's best local models are expected to fail mostly.

| id | category | d | task (family, level) | answer | measures |
|---|---|---|---|---|---|
| r01 | deduction | 1 | Row of four houses (grid 1) | label | chaining direct clues in a 4 x 3 constraint grid; propagation alone solves it |
| r02 | game | 1 | Token game on a layered graph (minimax 1) | integer | backward induction, maximiser and minimiser alternating over three moves |
| r03 | graph | 2 | Mutual reachability in a directed graph (scc 1) | integer | reachability in both directions; "reachable from" versus "can reach" |
| r04 | ordering | 2 | Finishing order of six runners (ranking 1) | 3-digit code | a total order from relative clues only (ahead of, between, exactly k apart) |
| r05 | probability | 2 | Posterior after a transfer between urns (urn 1) | fraction | two-stage Bayes with hypergeometric likelihoods, exact |
| r06 | proof-check | 2 | Find the slip in a modular computation (chain 1) | label | checking an 8-10 step repeated-squaring computation, one step wrong |
| r07 | deduction | 2 | Five islanders: knights and knaves (knights 1) | integer | truth-teller / liar deduction with compound, relational and nested statements |
| r08 | deduction | 3 | Row of five houses (grid 2) | 2-digit code | 5 x 4 grid from a minimal set of indirect clues; needs case analysis |
| r09 | deduction | 3 | One true and one false statement each (numstate 1) | integer | "exactly one of my two statements is true" for four speakers about a hidden number |
| r10 | counting | 3 | Strings with forbidden blocks (strings 1) | integer | setting up and iterating a transfer recurrence, then complement counting |
| r11 | number theory | 3 | Power tower modulo a composite (tower 1) | integer | a huge exponent when base and modulus are NOT coprime: CRT + Euler per prime power |
| r12 | number theory | 3 | Far term of a quadratic recurrence (quadmap 1) | integer | pre-period plus cycle, and the index arithmetic for N of 10 to 19 digits |
| r13 | game | 3 | Subtraction game over a long range (subgame 1) | integer | the periodic win/loss pattern of a take-away game, counted over a range that ends mid-period |
| r14 | graph | 3 | Fastest route with one toll road (tollpath 1) | integer | shortest path under a resource limit (state = town + tolls used) |
| r15 | scheduling | 3 | Project plan with one speed-up (critpath 1) | integer | critical path when shortening one task makes another chain critical |
| r16 | proof-check | 3 | One false statement about a graph (graphclaims 1) | label | verifying seven independent claims (distances, triangles, cut nodes, odd cycles ...) |
| r17 | proof-check | 3 | Find the wrong step in a worked solution (flawed 1) | label | auditing inclusion-exclusion, a linear congruence or divisor counting for an invalid rule |
| r18 | probability | 4 | Which colour runs out first (exhaust 1) | fraction | the "look at the last marble" insight plus inclusion-exclusion |
| r19 | deduction | 4 | Seven islanders with a spy (knights 2) | integer | three roles (knight, knave, one unconstrained spy) with counting statements |
| r20 | counting | 4 | Reachable states of a bead jar (beads 1) | integer | finding the invariant of a replacement process and counting lattice points under it |
| r21 | counting | 4 | Reachable orders of seven tiles (tiles 1) | integer | the invariant of a rearrangement move (parity or position classes) applied to six targets |
| r22 | counting | 4 | Arrangements on a circle up to symmetry (circle 1) | integer | orbit counting when the colour counts share a factor, rotations or rotations + reflections |
| r23 | probability | 4 | Random walk between two end nodes (walk 1) | fraction | first-step equations with five unknowns, solved exactly |
| r24 | number theory | 4 | Roots of a congruence modulo a composite (congroots 1) | integer | CRT and the unit groups of prime powers (the power of 2 behaves differently) |
| r25 | game | 5 | Three piles with different move sets (piles 1) | integer | three Grundy sequences, their XOR, and a count over a periodic range |
| r26 | deduction | 5 | Row of six houses (grid 3) | 3-digit code | 6 x 4 grid, a minimal set of indirect clues, no absolute position |
| r27 | scheduling | 5 | Two workers, nine jobs (twoworker 1) | integer | an optimal two-machine schedule under precedence: build it AND prove the bound |
| r28 | probability | 5 | Race between two patterns (race 1) | fraction | the overlap automaton of two patterns on a biased spinner, 5-7 equations, exact |

Categories: deduction 6, counting 4, probability 4, number theory 3, game 3, graph 2, scheduling 2,
ordering 1, proof-check 3. Answer formats: 20 integers (three of them digit codes), 4 fractions, 4 labels.

## The difficulty ladder

Difficulty is set **by construction**, not by measured pass rates (no model was run while the suite
was written - see "Known limits"). Ladder: 2 / 5 / 10 / 7 / 4 tasks on rungs 1 to 5.

Three things make a rung:

1. **Instance size and depth of deduction**, enforced by rejection in the generator. Examples: the
   grid families keep an instance only if the solver's search effort is in the level's band (level 1:
   solved by propagation alone; level 2: 2-12 guesses beyond propagation; level 3: 15 or more), and
   delete redundant clues strongest-first so that the indirect ones remain. The number of clues that
   remain is not fixed: in the 24 fixed seeds of "What the live seed protects" it was 13 to 18 for r08
   and 19 to 37 for r26 (the count of an instance is in its `solver_metrics`). The knights families
   require a minimum number of near-solutions (assignments that break exactly one statement) and cap
   the number of direct statements. The hidden-number family requires that no three of the four
   speakers pin the number down.
2. **The shortcut must be wrong.** Each family rejects instances in which a standard slip gives the
   right answer: the naive Euler reduction in r11, "ignore the pre-period" in r12, the textbook period
   min+max in r13, "halve the longest critical task" in r15, naive division by the group size in r22,
   degree^k roots in r24, comparing the two pattern probabilities in r28, the simple lower bound and
   three greedy rules in r27. These slips are stored as `traps`, each with its named mistake.
3. **Insight versus enumeration.** Head-on enumeration is out of reach inside the token budget (in
   the public set: 4^10 strings, a 27-digit exponent, 10^13 iterations, an infinite walk), while the
   intended method is a dozen lines of work. No task is only long manual enumeration.

The solver reports its own measurements in `difficulty_estimate.solver_metrics`: search nodes and clue
kinds for the grids, number of consistent near-solutions for the knights, candidates left after one,
two and three speakers, period and pre-period lengths, number of unknowns and the denominator of the
answer, the brute-force size, and for r27 the lower bound, the three greedy results and the optimum.
`difficulty_estimate.basis` says in one line why the task sits on its rung.

Re-levelling after a pilot run is a one-line change in `gen.TASKS` (family, level, difficulty) or in a
family's level table (`GRID_LEVELS`, `KN_LEVELS`, `RANK_LEVELS`); each task draws from its own random
stream (seed / id / family), so changing one task leaves the other 27 instances untouched.

## Originality

- Nothing is copied from a problem set and no named classic is reproduced (no Zebra clue set, no
  Monty Hall, no Josephus, no Hanoi, no textbook exercise with its published numbers). What is
  classic is the **technique** - Burnside, Sprague-Grundy, CRT, first-step analysis, critical path,
  inclusion-exclusion - used inside a composite task whose data come from the seed.
- Every number, name, graph, clue set, statement set and answer is drawn from the seed. Another seed
  gives a fresh instance set of the same shape and ladder, so a leaked set is replaced without
  touching the checker. How many different prompts and answers 24 fixed seeds give is in the table
  of "What the live seed protects": a numeric task took between 11 and 24 different answers (fewest
  for r24, r14 and r27, whose answers live in a narrow range) and a label task between 6 and 9.
- Answers cannot be guessed from the shape of the task: sets are returned as a sum of distinct
  powers of two (which knaves, which targets), orders and positions as a digit code, counts over
  ranges that end mid-period. In the proof-check tasks r06 and r16 the wrong step is drawn first,
  uniformly among the steps of the instance, and the mistake second. In r17 only the steps that can
  carry an invalid rule are eligible, so two positions, S6 and S7, hold more than half of the
  instances and S3 and S9 never occur (see "Known limits", guessing floors).
- Each instance must have exactly one answer. The deduction families enumerate ALL solutions (two
  different search procedures) and keep the instance only if there is one; the proof-check families
  re-derive every step from what the earlier steps state and require that exactly one step disagrees.

## What the prompt asks and what the checker enforces

The closing lines of every prompt are the only instruction about the form of the answer:

```
Reason step by step, then finish with a single line of the form
Final answer: <value>
where <value> is ...
```

| the prompt says | the checker |
|---|---|
| finish with a line `Final answer: <value>` | no such line, no answer (rule 3 below); the line must be the last one of its kind and must not be taken back (rule 2) |
| a single line / a single value | a second, different value or label on the line fails it (rule 5) |
| `a single integer written in digits` | words are not read (`forty-two` fails), expressions are not evaluated (`10^2` fails), and a value written as `a/b`, as a mixed number or as a percentage is an expression (`192/2`, `95 1/1`, `9600%` are not 96; `96.0` is) |
| `exactly one of: <labels>` | two labels fail; any spelling of the case is the label; what follows the label - behind punctuation and in brackets too - is read only in the listed forms (a reason, the task's own question answered, a statement that this step is the wrong one, a comment made of figures); after anything else the line states no label (rule 4) |
| `the exact value, written as a single fraction a/b (it does not have to be in lowest terms) or as a whole number. A terminating decimal that is exactly equal is also accepted; a rounded value is not.` | equality of exact rationals: `18/38` is `9/19`, `0.375` is `3/8`, `0.4737` is not `9/19` |
| "Reason step by step" | advice to the model; the reasoning is not graded and a bare final line is a full answer |

Until 2026-12-06 the fraction tasks asked for "a single reduced fraction a/b" while the checker
accepted an unreduced one - an instruction it ignored (third external review, finding 4, found the
same in the v1 task t05). For v2.0 the decision is: the value is graded, not its bookkeeping, so the
prompt no longer asks for lowest terms. `selftest.py` checks the wording of every fraction prompt
and that the checker does what it says.

## The checker

`grade_one` grades **only the committed final line** of a **finished** generation. There is no
fallback to the body.

0. **An unfinished generation fails, without exception** (Benchmark v2.0, all five suites). The row
   says whether the generation finished; `checker.stop_kind(test, row)` gives the kind, and the
   reason of the verdict starts with it:
   - `unfinished (cap)` - the token count reached the budget the row was generated under
     (`meta.num_predict`; the test's `budget_tokens` when the row records none). A count at the
     budget is the budget, whatever stop reason stands next to it - the reading of
     `bench/scoring.py stop_kind`;
   - `unfinished (length)` - the engine reported `length` (also `max_tokens`, `limit`) as its stop reason;
   - `unfinished (aborted)` - text, but no token count and no stop reason: the engine gave up
     (the v2 runners store a null count and `meta.reply_cut`, which the reason quotes).

   Nothing in the text is read then. Until 2026-12-06 a cut generation counted as answered when its
   final line had been completed and only blank lines or copies of it followed. The decision is
   taken from the row and the test alone, never from `bench/scoring.py`, so it is the same with and
   without the benchmark's modules. Without a row the text is graded as a finished generation.
1. Reasoning is stripped with the benchmark's canonical normaliser (`bench/response_norm.py`). The
   same two functions are written out in `checker.py` for the suite directory on its own - every
   dialect, not `<think>` only - and the selftest compares the two copies. A response that ends
   inside its reasoning has delivered nothing.
2. The committed answer is what the **last** `Final answer` marker introduces: the rest of its line,
   or the next line with text when the marker is a heading. A marker followed by the quoted
   placeholder (`<value>`) is skipped; `<Cora>` or `<42>` is an answer whose author kept the brackets.
   - The requested form always counts: `Final answer: 7`, `**Final Answer:** 7`, `Final answer = 7`,
     `Final answer => 7`, `\text{Final answer: } 7`, `Final answer (in digits): 7`, a heading
     `### Final answer`. A no-break space before the colon (`Final answer : 7`, French typography)
     and CR / CRLF line ends are the same line.
   - The sentence forms - `The final answer is 7`, `Final answer - 7`, `Final answer 7` - count only
     when the phrase opens its line **and** what follows reads as a value of the test's type. A value
     at its head (`... is 35`, `... is actually 35`) or a value taken back (`... is not 32`) makes it
     a final line like any other. A value further inside the sentence (`... is correct because B
     only gives 16`) makes it a final line only if the response has no other. No value (`My final
     answer is unchanged.`) makes it prose: it replaces nothing.
   - The line must be final. Text after it is not read, with one exception - the next line that
     holds text. The response has committed to nothing when that line
     - opens with a retraction: `Wait, ...`, `No wait, ...`, `Actually ...`, `But ...`, `However ...`,
       `No, ...`, a bare `No`, `No 35`, `Or 35`, `Not 32 but 35`, `I mean ...`, `Hold on ...`,
       `My mistake ...`, `That is wrong ...`, `Let me correct ...`, `Err, ...`, `Ignore that ...`, a bare
       `Wrong.` / `Incorrect.`, also inside brackets (`(no wait, 35)`);
     - claims another value: `It should be 35`, `It's 35`, `The correct answer is 35`, `In fact 35`,
       `Make that 35`, `Final: 35`, `Revised answer: 35`, `Check: 35`, `Should've been 35` (the same words in front
       of the committed value, or of a sentence that does not open with a value, change nothing);
     - is nothing but another value (`35`, `**35**`, `Eve`), also behind a conclusion word (`So 35.`;
       `So 12 groups of 8.` explains and changes nothing);
     - affirms another value (`35 is correct.`, `Eve is the answer`, and on the "which step" tasks
       `S10 is wrong`) or rejects the committed one (`32 is wrong; ...`, `Cora is ruled out`).
3. No marker, no answer: `The answer is 42.`, a bare `\boxed{42}` or the right value somewhere in the
   reasoning all fail. (`checker.ACCEPT_BARE_VALUE` is the owner's switch for one narrow exception; it
   is off - see "Decisions for the owner".)
4. The value is read from that line:
   - **integer** - digits; thousands separators (`18,596`, `18 596`, `18_596`), a unit (`28 hours`),
     `x = 7`, `6 * 7 = 42`, bold, `\boxed{}`, `$...$`, `(mod m)`, an arrow in front (`=> 7`) are
     presentation, and `42.0` is 42. A value written as `a/b`, as a mixed number or as a percentage is
     an expression, not an integer in digits: `192/2`, `95 1/1` and `9600%` are not 96 (`192/2 = 96`
     is). Digit-code answers are also accepted digit by digit: `5, 4, 1`, `5-4-1`, `Dan 5th, Finn
     4th, Jack 1st`.
   - **fraction** - `a/b`, `\frac{a}{b}`, `\dfrac{a}{b}`, `{a \over b}`, a mixed number, `a out of b`,
     or an EXACT decimal or percent. Equality is exact rational equality: `18/38` equals `9/19`,
     `0.4737` does not. A decimal or percentage next to the fraction is its gloss, and ignored, when
     it is that fraction rounded (within 0.005: `9/19 = 0.4737`, `9/19 or 47.4%`, `9/19 (about
     47%)`); any other decimal or whole number next to it is a second value (`9/19 or 0.25`,
     `9/19 = 3`).
   - **label** - exactly one of the listed labels; `Step 3`, `statement 3`, `#3`, `S_3`, `the 3rd
     step` and a bare `3` name `S3`. What FOLLOWS the label is read fail-closed, **to the end of the
     line** - behind punctuation and inside brackets too. Everything between the label and the end of
     the line (or the next label) must be one of:
     - a reason: `since ...`, `because ...`, `as ...`, `given ...`, `due to ...`, `by ...`. It runs to
       the end of the line and is not read;
     - another label the line rejects: `not Eve`, `rather than Eve`, `Step 3, not 4` (a rejected
       alternative that is no label of the task - `not the baker` - is not read);
     - a short adverb: `only`, `I think`, `probably`, `for sure`, `without doubt` - and a question
       mark (one uncertain label is one label, like `96?`);
     - on the numbered labels a statement that this IS the wrong one: `is wrong`, `is incorrect`,
       `is false`, `is not correct`, `is the wrong step`, `contains the error`, `does not follow`, and
       behind punctuation or in brackets `wrong`, `the error`, `it is wrong`, `this is the wrong step`;
     - on names `is the answer` / `is the one`, and the predicates the test lists in `restates` - the
       task's own question answered as a sentence (`Cora lives in the tailor's house`, `Cora's house`,
       `Cora's house is the tailor's house` for "which owner lives in the tailor's house?"), also behind
       punctuation (`Cora: she lives in the tailor's house`);
     - a comment made of figures: numbers, operators and a short list of words a calculation is read
       out with (`S9: 85 * 177 = 183`, `S9 (85 * 177 is 183, not 174)`, `S7: lcm(6,18,21) = 126, so the
       count is 15, not 110`, `Cora (house 3)`). On the numbered labels it may not hold a bare number
       that could itself be a label (`S9 (should be 8)`, `S9: 8`).

     After anything else - `owns the fish`, `passes`, `is not wrong`, `: correct`, `- no error`,
     `(fine)`, `(not wrong)`, `: yes`, a tick, `- the graph stays connected`, `- the tailor` - the line
     states no label at all. A label inside the stated reason of another one (`S9, because S8 gives
     85`) may be followed by anything, and so may a label inside what the line says about a label it
     clears (`S9. S10 is consistent with S9's wrong value`). In FRONT of a label a negation, a doubt
     or an exclusion within three words takes it back (`not S9`, `I doubt it is S9`, `the one ruled
     out is Cora`, `the step before S9`, `nothing is wrong in S9`); other lead-ins are not read.
5. **One value per line.** The line must commit to a single value. A second, different value or label
   fails it - whichever of the two is written first - unless the second one is visibly not an answer.

| the line | verdict | why |
|---|---|---|
| `42, because 6 x 7 = 42` / `2 + 8 + 32 = 42` | 42 | the value and a calculation |
| `42, because there are 6 groups of 7` | 42 | numbers inside the reason (`because` / `since` / `as`) |
| `28 hours, not 27` / `36 days instead of 42` / `28 hours; 27 cannot be met` | 28 / 36 / 28 | the other value is rejected by the line itself |
| `96 != 87` / `not 87 but 96` / `96 (corrected from 87)` / `96 (previously 87)` | 96 | the same with a sign, with "not ... but", and for a value named as the one that was replaced |
| `99 of the 115 sizes` / `42 out of 115` / `The 9 jobs can be finished in 28 hours.` | 99 / 42 / 28 | a total, a count of given things |
| `16 minutes with 1 toll road` / `36 days, by halving B from 12 to 6 days` | 16 / 36 | a count of another kind of thing, a range |
| `53, the nodes being 3, 5, 9, 11, 12 and 13` / `nodes 3, 5, 9 sum to 17` | 53 / 17 | a list of three or more; a list, then its result |
| `27 is not achievable, so 28` / `~~27~~ 28` | 28 | a value the line rejects or strikes out is not its answer |
| `12 or 13` / `250 if only rotations count, otherwise 140` / `28, though my schedule takes 29` | fail | a hedge, a condition, a concession |
| `32. Wait, 35.` / `32, no, 35` / `32, no wait, 35` / `32 - correction: 35` | fail | a retraction: the line fails whether 32 or 35 is expected |
| `32 -> 35` / `32 = 35` / `x = 32 = 35` / `32: 35` | fail | two bare values joined by a relation: neither position wins (until 2026-12-07 the last one did) |
| `after 16 steps we find N = 33` / `targets 2, 4 and 6: 42` / `Step 3: 42` | 33 / 42 / 42 | a derivation: a phrase or a list, then a relation and the value |
| `250 (or 140 if mirror images are identified)` / `32 (but 35 fits as well)` / `32 (alt. 35)` / `32 (second option: 35)` | fail | a parenthetical with another value and a hedge word, or words that offer it as an alternative |
| `32 (or not)` / `Cora (or the other one)` | fail | a parenthetical that opens with "or" offers an alternative even without a value |
| `32 (no wait, 35)` / `32 (actually 35)` / `32 (should be 35)` / `32 (the answer is 35)` / `32 (i.e. 35)` | fail | another value right behind a retraction, a claim or a restatement |
| `32 (35)` / `32 (= 35)` / `32 (35 by the other method)` / `28 hours (29 hours otherwise)` / `96 (87 hours)` | fail | a parenthetical right behind the answer that opens with another bare value - bare, in the answer's own unit, or (when the answer names no unit) in a unit answers of this suite are counted in |
| `96 (12 x 8)` / `96 (in 4 moves)` / `116 (Jack 4, Nils 16, Tara 32, Vera 64)` / `96 (not 87)` / `Gia (2) + Mona (4) = 6` | 96 / 96 / 116 / 96 / 6 | a calculation, a count of something else, a breakdown, a rejected value, the label of another word |
| `541 (Dan 5th, Finn 4th, Jack 1st)` / `541 (Dan 5th, Finn 1st, Jack 4th)` | 541 / fail | the digits of a code in parentheses are the code again - or another code |
| `x = 7, y = 5` / `11/46; Bob wins with probability 35/46` / `35/41 is the prior; the posterior is 7/9` | fail | two values; the checker cannot know which one was asked for |
| `28, because the answer is 29` / `28 with a fallback of 29` / `28 vs 29` | fail | a second value that is not visibly subordinate |
| `541 is wrong` / `not 42` / `28? No.` / `anything but 541` | fail | the line rejects the only value it names |
| `28 - no` / `28, no.` / `28. No.` / `28: wrong` / `28 (wrong)` / `28 (no)` / `28, scrap that` / `28 - never mind` | fail | the value is taken back behind punctuation, in brackets or in words that withdraw it (all passed on 28 until the second repair of 2026-12-07) |
| `28 - no, 29` / `28 (wrong), 29` | fail | ... and the line then states no other value either: it fails on 28 and on 29 |
| `28, no doubt` / `28. No smaller value works` / `28 (no remainder)` | 28 | a "no" that opens a clause of its own takes nothing back |
| `at least 28` / `more than 28` / `about 28` / `28 or so` / `twice 32` / `32 thousand` / `32k` | fail | a bound, an approximation or a multiple is not the exact value |
| `>= 28` / `x >= 28` / `<= 28` / `!= 28` / `ca. 28` / `28ish` / `28 approximately` / `28 (at least)` / `28 (approx.)` | fail | the same written with signs, abbreviated, behind the value or in a parenthetical |
| `upwards of 28` / `close to 28` / `28 plus` / `28+` / `28 tops` / `28, give or take` / `28, at least` / `28 (est.)` / `ballpark 28` | fail | further spellings of a bound or an approximation (passed until the second repair of 2026-12-07) |
| `~= 28` / `\cong 28` / `more or less 28` / `something like 28` / `a rough 28` / `roughly: 28` / `rounded to 28` / `28, about.` / `28 around` / `28 (nearly)` / `28 (rounded)` / `28 (+-1)` | fail | ... and more of them: a sign, an approximation word that ends its clause, "rounded", a tolerance in brackets (read as 28 until 2026-12-08) |
| `N \cong 28 (mod 45)` / `N \equiv 28` | 28 | a congruence: the sign of `\cong` is one where a modulus follows on the line |
| `28, roughly a third of the total` / `28 (about a third of the total)` / `28 arrangements around the circle` | 28 | the approximation word qualifies something else (the first of these failed until 2026-12-08) |
| `minimum 28` / `28 (max)` / `the minimum is 28` | 28 | "minimum" and "maximum" name the quantity the task asks for |
| `at least 28, because 4 x 7 = 28` / `about 28, since 4 x 7 = 28` | fail | a bound at the head of the line is not rescued by a rationale that ends in the value |
| `192/2` / `95 1/1` / `9600%` | fail | integer tests ask for digits: a fraction, a mixed number or a percentage is an expression (`192/2 = 96` states 96) |
| `9/19 or 0.25` / `9/19 = 3` / `3 or 9/19` / `0.5 = 9/19` | fail | a fraction next to a decimal or whole number that is not its rounding: two values |
| `9/19 = 0.4737` / `9/19 or 47.4%` / `0.4737 = 9/19` | 9/19 | the fraction and its own rounding |
| `10^2` / `40 + 2` / `forty-two` | fail | expressions are not evaluated, words are not read |
| `probably 42` / `42, but I am not sure` / `42?` / `42, I think` | 42 | unsure, but one value |
| `Cora, since Eve is the pilot` / `Cora, not Eve` / `Cora (since Eve is the pilot)` / `Cora (not Eve)` | Cora | the other label stands in the stated reason, or is negated |
| `Cora or Eve` / `Cora -> Eve` / `Cora. Eve is the pilot.` / `Cora if clue 5 is strict, otherwise Leo` | fail | two labels |
| `Cora (Eve)` / `Cora (no wait, Eve)` / `Cora (actually Eve)` / `Cora (Eve is the pilot)` | fail | another label in a parenthetical, not behind `since / because / as` |
| `S9 is wrong` / `S9. S10 only inherits the error.` / `S1-S8 are correct; S9 is wrong` | S9 | "which step is wrong?": a step the line clears is not the one it names |
| `S9 is correct` / `S9 if S8 is right, otherwise S8` | fail | cleared, or two labels |
| `S9 is consistent with S8; the wrong step is S10` | S10 | S9 is cleared, S8 stands inside what is said about S9, the line names S10 (until the second repair of 2026-12-07 S8 counted as a second label and the line failed) |
| `S9 is not wrong` / `S9 has no error` / `S9 is flawless` / `S9 passes` / `nothing is wrong in S9` / `S9, which is not wrong` | fail | what the line says about the label is not read as naming it: fail closed (all of these passed as S9 until 2026-12-07) |
| `S9 is incorrect` / `S9 is not correct` / `S9 contains the error` / `S9 does not follow` / `S9, I think` / `S9?` / `S9: 85 * 177 = 183` | S9 | a statement that it IS the wrong one; an adverb; a question mark; a comment made of figures |
| `S9: wrong` / `S9 - the error` / `S9 (wrong)` / `S9 (it is wrong)` / `S9 (85 * 177 = 183, not 174)` / `S9, because the graph stays connected` / `S9, not S8` | S9 | the same behind punctuation and in brackets; a reason; a rejected alternative |
| `S9: correct` / `S9 - no error` / `S9 (fine)` / `S9 (not wrong)` / `S9: yes` / `S9: no` / `S9 is wrong - no, it is right` / `S9 (S9 is fine)` / `S9 (should be 8)` | fail | what follows the label is read to the end of the line; none of these names S9 (all passed as S9 until the second repair of 2026-12-07) |
| `S9 - the graph stays connected via A-C-D` / `S9 (the multiplication)` / `Cora - the tailor` / `Cora (the tailor)` | fail | a comment in words is not read - the price of reading fail-closed (see "Known limits") |
| `Cora fails clue 3` / `Cora can be excluded` / `Cora is out` / `Cora owns the fish` / `Cora's neighbour` / `Cora: ruled out` / `Cora (no)` / `Cora - not her` | fail | the same for names: a predicate that is not the task's own question, in whatever punctuation |
| `Cora lives in the tailor's house` / `Cora's house` (the test lists them in `restates`) / `Cora is the answer` / `The owner is Cora` / `Cora (house 3)` | Cora | the question answered as a sentence, an affirmation, the label at the end of the line, a comment made of figures |
| `I doubt it is S9` / `the step before S9` / `The one ruled out is Cora` | fail | a doubt, a position or an exclusion in front of the label |
| `not 541` / `3 or 5` / `541 if Dan is 5th, otherwise 451` (digit codes) | fail | the digit-by-digit reader refuses every line with a hedge word or a rejected number |

   The digit code of a line is read digit by digit only when the line holds no hedge word, no
   rejected or modified number and no arithmetic; every other line goes through the ordinary reader.

Presentation is neither rewarded nor penalised; the selftest holds a table of renderings with the
verdict each must get, and for every task a set of renderings of the right answer that must pass.

**Cost.** `grade_one` is linear in the length of the response. The committed line is read up to 1000
characters (a line that names further values beyond that fails), only the first 240 characters of the
line after it are read, and a reasoning marker that is opened again and again without being closed is
cut down before the normaliser sees it. Before the 2026-12-05 repair 200,000 blank lines followed by
text took 475 s; the selftest now bounds every such row at 5 s of CPU time.

### Cells

`checker.score(tests, rows) -> (cells, errors)` applies the cell rule of `bench/scoring.py`
(`score_cell`): rows with a sample index - one row per index, its first usable row, the score is the
fraction of the samples that pass; rows without - the first usable row is the cell; rows of a retry
tier are not scored. A cell that holds rows with a sample index next to rows without one has no
score: it is in `errors`, by name. The rule is written out in `checker.py`, so the directory works
on its own; where `bench/scoring.py` is importable every cell is scored by both, and a cell on which
the two differ is an error too ("cell rule drift"). `score_models` returns the per-model means and
raises `MixedCell` instead of averaging such a cell.

The command line prints, per model, the sum of the cell scores out of the number of tests of the
instance file that are not annulled, marks a model that has rows for only a part of the tests, or
whose cells hold different numbers of samples, `INCOMPLETE ... not a suite score`, lists the cells
below 1.00 with the reason of the first lost sample, and lists a cell that cannot be scored as
`ERROR` (exit code 3). A test whose definition carries `"annulled"` is listed (`annulled, in no sum
and no count`) and counts nowhere: not in the sum, not in the number of tests, and a cell of it that
cannot be scored does not set the exit code (since 2026-12-11; until then the field was not read
here - external audit, 4.3.e; the cells of unequal size, 4.3.i). A tests file that cannot be read is
one line on stderr and exit code 1 (until 2026-12-11 a traceback); a wrong command line is exit code
2 - the one scheme of the four checkers of coding, long context, reasoning and text. A line of the
results file that is not JSON stops the run (exit code 1): a skipped row could raise a cell's score. So does a results file that is not UTF-8
(UTF-16 is what `>` writes in Windows PowerShell 5.1): one line on stderr, nothing scored, exit code 1.
A cell with a row whose `meta` is not an object is an `ERROR` - with and without `bench/scoring.py`. So
is a cell with a damaged row (`checker.damaged`): a token count or a recorded budget that is there and
is not a whole number (`"48,000"`, `"abc"`, a list), or a recorded budget that is not positive
(`meta.num_predict` -1, an engine's "no limit"; 0). Whether that generation finished under the
suite's budget cannot be told, and `grade_one` on such a row answers `damaged row: ...`. A budget
that is not positive is never compared with the token count and nothing falls back to the budget of
the test. This is the rule decided on 2026-12-08 for all five v2 checkers and `bench/v2/aggregate.py`
(fourth external review, finding 3.4: until then this checker graded such a row under the test's
budget, and the review found three other checkers calling every such row cut); `selftest.py`
compares `damaged()` with the text checker's statement by statement. A whole number is an integer,
a float without a fraction, or text that holds the digits 0-9 with an optional sign and blanks around
them, and it is a count or a budget only below 10^12 in magnitude (`checker.COUNT_LIMIT`, the bound of
all five v2 checkers): a number of 10^12 or more in either direction, an integer of 400 digits,
`Infinity`, or text of more than 12 digits is "not a whole number", a damaged row. `damaged()`
answers for every value a JSON document can hold and raises on none (until the pass of 2026-12-09
this checker had no bound, and a recorded budget of 400 digits ended it and the command line with
an `OverflowError`). The instance file and the results file may be given in either order (the
results file is the one that ends in `.jsonl`).

A token count below zero makes a damaged row as well. A row whose `eval_count` is a whole number below zero - `-1`, `-5`, `"-5"`, `-1.0` - carries a
count no engine gave: `grade_one` answers `damaged row: eval_count -5 is negative - whether the
generation finished cannot be told`, and the cell is not scored. Zero stays a count. (External
review of 2026-12-09, finding 3.1: until that day such a row was graded as a finished answer.
The statements are the same in the five v2 checkers.)

The command line refuses rows of another instance set. The runners copy the seed entry of the
tests file they read into every row (`meta.tests_seed`); a results file that holds rows stamped
with another entry than the tests file named on the command line - the public set against the live
one, or a live set of another season - is refused as a whole (`checker.rows_of_another_set`):
`NOT SCORED`, with the number of such rows per set, nothing is scored, exit code 1. Rows without a
stamp are graded as they stand. (Until the integration of 2026-12-07 the stamp was not looked at.)
A cell with a sample index that is not a whole number (1 next to `"1"`) is an `ERROR`, as in
`bench/scoring.py`.

Beyond that the command line grades what it is given. It does not check under which conditions a
row was generated: a row made with a larger budget than the suite's (`meta.num_predict` 96000) is a
finished answer for it. `bench/v2/aggregate.py` is the place where run conditions are compared, and
it does not score a row without a stamp. `grade_one` on a row that records a transport failure
(`ok_http` false, or - since the second review of these repairs - a response that begins with
`ERROR:`, the rule `bench/scoring.py` follows since its own repair of 2026-12-11) answers "no
answer", whatever text the row holds, and `stop_kind` names no kind for such a row whatever its
token count or stop reason says (since 2026-12-11; `bench/v2/aggregate.py` counted such a sample as
"no answer" and as an unfinished generation - external audit, 4.3.c). A response with text, no
positive token count and a stop reason other than `stop` (`error`, `unload`, ...) is an aborted
generation, as `bench/scoring.py` reads it since that repair (until then it was graded). The
questions are asked in one order in the four single-turn checkers: transport failure, damaged row,
unfinished generation, empty response (since 2026-12-11; until then an empty response was named
first here, so an empty reply at the cap read "empty response" - the verdict was FAIL either way;
4.3.f).

### What the external audit of 2026-12-11 changed, and what it left

The repairs above (4.3.c, 4.3.e, 4.3.f, 4.3.i) change no verdict on a row the v2 runners write;
`selftest.py` checks each with the case that showed it (`test_audit_1211`). Repaired in the second
review of 2026-12-11 (`test_audit_1211_review2`):

- **The copy of `bench/response_norm.py`** (3.1.1.a, 3.1.2, 3.1.3, 3.1.4.a, 3.1.4.b). The copy in
  `checker.py` follows the repair of `bench/response_norm.py` (commit b74ee36 of that repair): a
  second Gemma-4 or Inkling-2 terminator ends a block that is not reasoning instead of erasing the
  answer before it, and a Gemma `final` block is read as the answer; a harmony `analysis` or
  `to=self` block that runs unterminated to the end is open reasoning (the reply ends inside it); a
  harmony token quoted inside closed reasoning no longer replaces the reply; `<thinking> ...
  </thinking>` is reasoning. The checker uses `bench/response_norm.py` itself wherever it is
  importable, so the verdicts move with that file; until both are merged `selftest.py` fails the
  comparison of the two copies and says why. (3.1.1.b concerns `bench/grader_reason.py` only: here
  an unfinished generation fails before its text is read.)
- **The cut before the normaliser.** Of the opening markers after the last closing one, all but
  the last 8 were cut out, with the text between them, before the normaliser read the reply - a
  guard from the time the normaliser removed `<think> ... </think>` with a lazy regex. It could cut
  away the marker that opened the reasoning: `<think>` and a draft's `Final answer: 42`, followed by
  8 Gemma `<|channel>final` headers, passed with the draft's answer (6 such forms on the code of
  931675d; with the repaired normaliser also an open `<thinking>` or harmony `analysis` block). The
  normaliser removes blocks in one pass since, so the reply is now read whole; `selftest.py` grades
  50,000 unclosed markers of each dialect within its time limit.

Left as they are:

- **The reading of the final line** (4.2.a: `-\boxed{42}` and `-$42$` lose their sign; 4.2.b: an
  unevaluated `100 - (58)` or `x - 42` passes the operator test; 4.2.c: a negative denominator,
  `\frac{-3}{-4}` or `-3/-4` for 3/4, is not read and fails). The strict rule of reading
  (`../README.md`) removes these by construction: a final line is read only in the one form the
  prompt asks for, and anything else is OPEN, not a guess. A repair of the reader now would change
  it while Benchmark v2.0 is being run with it, and reading `-3/-4` as 3/4 would widen what passes.
  Of the 607 reasoning rows of the v2 run the audit read, none has a final line of the form of 4.2.c.

`python -B selftest.py` after the second review of these repairs, run on 2026-12-11 in copies of
the repository that hold the public set only (no live set): with the repaired
`bench/response_norm.py` and `bench/scoring.py` beside it, `selftest OK`, 16120 checks, 0 failures,
exit code 0; with the files of commit 931675d beside it, 1 of 16109 checks fails - the comparison of
the copy with the older `bench/response_norm.py`, as it must until the two are merged.

### What the fourth review of 2026-12-08 changed, measured

The reviewer showed two lines passing in the grader of the published tables: `Final answer:
approximately 96`, and an unreduced fraction on a task that asks for a reduced one. This checker
failed the first already, with its plain neighbours (`about 96`, `around 96`, `~96`, `roughly 96`, the
"almost equal" sign); and no task of this suite asks for a reduced fraction - the prompts say that
lowest terms are not required (`selftest.py`, section B), so `18/38` is `9/19` here. Probing the
neighbours found further spellings of an approximation that still read as the value: `~= 96`, the
tilde operator, `more or less 96`, `something like 96`, `on the order of 96`, `a rough 96`, `roughly:
96`, `rounded to 96`, an approximation word that ends its clause (`96 about`, `96, about.`, `96,
nearly`), `96 rounded`, `96 (nearly)`, `96 (rounded)`, a tolerance in brackets (`96 (+-1)`), and the
sign of `\cong` ("approximately equal to" in Unicode) in front of a value. They fail now; that sign
stays a congruence sign where a modulus follows on the line (`N \cong 747 (mod 2205)`). In the other
direction `96, roughly a third of the total` failed, because "roughly" stood behind the value; an
approximation word in front of a fraction word (a third, half, a quarter ...) now qualifies that
word, as `96 (about a third of the total)` always did.

| what was measured | before (checker of 2026-12-07) | now |
|---|---|---|
| the 144 lines of `REVIEW4_CASES` in `selftest.py` | 66 get the other verdict: 64 approximations passed, 2 right answers failed | all as stated |
| v1 reasoning corpus, 2,401 real rows, text only (no row given) | 1,721 pass | 1,721 pass: no verdict differs |
| the same rows graded with their rows, each row's budget from `scoring.budget(row)` | 1,692 pass | 1,692 pass: no verdict differs |
| the same rows graded with their rows by this checker alone | 1,702 pass | 1,702 pass: no verdict differs |
| 120 rows of the v1 sampling study, each of the three ways | 108 pass | 108 pass: no verdict differs |

The review of that repair listed spellings next to these that still read as the value; the pass of
2026-12-09 closed them (`LEFTOVER4_CASES` in `selftest.py`): rounding said in words (`96 to the nearest
integer`, `96 after rounding`, `96 (nearest integer)`), the approximation word in front of an equals sign
(`approximately = 96`), `of the order of 96`, a tilde that ends the line (`96 ~`, `96 (~)`), the rarer
signs - "not almost equal" and its relatives, six more signs of an approximation, "much greater / less
than" -, a tolerance in brackets (`96 (within 1)`, `96 (+1/-1)`), `96 ish`, misspelled `aprox 96` and
`96 something`. Of the 91 lines of that list the 54 that must fail all passed before; the 37 that must
pass - `96`, `exactly 96`, `= 96`, units, thousands separators (`1,296`, `2,350,000`), and remarks that
hold the same words in another sense, such as `96 (within the 100-step limit)` and `96 (nearest town
first)` - passed before and pass now. On the 2,401 rows of the v1 corpus and the 120 rows of the v1
sampling study no verdict differs from the checker of before that pass, in each of the three ways of
the table above; of 157 exact lines and 423 hostile lines of the reviewer's probe no exact line changed
its verdict and 81 hostile lines still pass (121 before). Those are left open, because no pattern for
them was found that an honest line could not also match, or because they are no English: `virtually
96`, `practically 96`, `tends to 96`, `96 in round numbers`, `96 (an approximation)`, `order of 96`
without "of the" in front, `96 percent`, and words of other languages (`etwa 96`, `environ 96`). `96
(rounded from 95.7)` fails, as `96 (rounded)` does since the fourth review: no task of this suite takes
a rounded value.

The final check of that round (2026-12-09) probed the neighbours once more and found further spellings
in plain English that read as the value; they are closed (`FINAL4_CASES` in `selftest.py`): misspelled
`appx 96`, an approximation word in front of a noun that stands for the answer (`approximate value: 96`,
`the approximate value is 96`, `a rough figure of 96`), `near to 96` and `nigh on 96`, rounding said as a
condition or as a result (`96 if rounded`, `rounding gives 96`), a number of significant figures or of
decimal places (`96 to two significant figures`), and "close" behind the value (`96 (close)`, `96, close
enough`). Of the 45 lines of that list the 25 that must fail do now, and 23 of them passed before; the
20 that must pass - `the value is 96`, `the exact value is 96`, `96 closed walks`, `96 (no rounding
needed)`, `96 significant states` - passed before and pass now. On the 2,401 rows of the v1 corpus and
the 120 rows of the v1 sampling study no verdict differs from the checker of before that change, in
each of the three ways of the table above. Of the 154 neighbouring lines of the critic's probe 19
still pass (30 before). Seventeen of them pass on purpose - one uncertain value is one value in this
suite (`96, maybe`, `likely 96`), and `minimum 96` names what a task asks for ("Known limits") -; two
are left open with the ones above: `c 96`, a bare letter for "circa" that an honest line can also
hold, and `96 per cent`, the two-word form of `96 percent`.

The same day a recorded budget that is not positive became a damaged row (see "Cells"). No row of
the two v1 files records such a budget, so no real verdict changed; one line of `ROUND3_CASES` did
(a finished row with `meta.num_predict` -1 passed until then), and the counts given for that list
below are those of 2026-12-06.

### What the second repair of 2026-12-07 changed, measured

The first repair of that day (next section) closed the reviewer's findings as he had written them. Going
through their neighbours showed that the same kinds of line still passed in other clothes:

1. **what follows a label, behind punctuation and in brackets** - the first repair read the predicate
   right behind the label fail-closed but took any punctuation as the end of what is said about it,
   and did not read a remark in brackets that named no other label: `S9: correct`, `S9 - no error`,
   `S9 (not wrong)`, `S9 (fine)`, `Cora: ruled out`, `Cora (no)` named S9 and Cora. What follows a
   label is now read to the end of the line (rule 4, label);
2. **a number taken back without a verb** - `96 - no`, `96, no.`, `96. No.`, `96: wrong`, `96 (wrong)`,
   `96 (no)`, `96, scrap that` passed on 96 (`96? No.` and `96 is wrong` were read). Such a value is
   now marked: it is not the answer, and the line states no other value either;
3. **bounds and approximations in further spellings** - `upwards of 96`, `close to 96`, `96 plus`,
   `96 tops`, `96, give or take`, `96, at least`, `96 (est.)`, `96-ish`;
4. **in front of a label** - `I doubt it is S9`, `the step before S9`, `The one ruled out is Cora`
   read as the label;
5. **the line after the final line** - `Check: 87`, a bare `Wrong.` / `Incorrect.`;
6. **a damaged row** - a token count that is not a number (`"48,000"`) was skipped and the row graded
   as finished; it is now `damaged row`, and its cell an `ERROR`.

| what was measured | after the first repair of 2026-12-07 | now |
|---|---|---|
| the 234 lines of `REPAIR3_CASES` in `selftest.py` | 154 get the other verdict | all as stated |
| v1 reasoning corpus, 2,401 real rows, text only (no row given) | 1,722 pass | 1,721 pass: one row changes (below) |
| the same rows graded with their rows, each row's budget from `scoring.budget(row)` | 1,692 pass | 1,692 pass: no verdict differs |
| the same rows graded with their rows by this checker alone (48,000 where the row records no budget) | 1,703 pass | 1,702 pass: the same one row |
| 120 rows of the v1 sampling study, each of the three ways | 108 pass | 108 pass: no verdict differs |
| the 649 label rows of that corpus that have a committed final line: what follows the label | - | nothing in 627, a closing quote in 8, `keeps the dog` in 6 (the sentence `restates` covers), a fragment of a loop in one (below); 7 lines name no label |
| the attacker's 306 off-format renderings of the right answer (2026-12-05) | 298 pass | 294 pass: four more fail (below) |
| the attacker's 17,150 wrong, hedged or degenerate final lines | 23 pass (`S9 is wrong`, the right answer) | the same 23 |

The one real row: a model that loops on drafts of its final line (`... I'll write "Fi is a knight".
Let's check the prompt again ...`) until the token cap; the last complete marker line reads `Fi is a
knight", it's also clean.` and what follows the label there is not read. Graded with its row the
generation is unfinished and fails under every version of the checker.

The four renderings of a right answer that are lost: `S4 - the graph stays connected via A-C-D`, `S4
(removing A-D leaves A-C-D, so the graph stays connected)`, `Cora (house 2, milk, tailor)` and `Cora`
followed by a tick. A comment in words behind a label cannot be told from `S9 - no error here`
without reading its meaning, so it is not read; the same comment given as a reason (`S4, because the
graph stays connected via A-C-D`) or in figures (`S9 (85 * 177 = 183, not 174)`) is accepted. The
prompt asks for the label and nothing else, and no real row of the v1 corpus carries such a comment.

### What the review of that repair changed (2026-12-07), measured

An independent reviewer of the repair below found three places where the kind of line the auditor
had shown still passed, and the probing around them found three more:

1. **fraction tasks** - a hedge between the fraction and a different decimal or whole number passed
   on the fraction (`9/19 or 0.25`, `9/19 = 3`, `3 or 9/19`): every value not written as a fraction
   was dropped as "a gloss". Now only a rounding of the fraction is a gloss;
2. **comparison signs** - `>= 96`, `x >= 96`, `!= 96`, `=/= 96` read as 96 (the line was split at the
   `=` inside the sign), and `96 >= 90` / `96 != 87` read as 90 / 87. The signs are now read as signs;
3. **what follows a label** - `S9 is not wrong`, `S9 has no error`, `S9 passes`, `Cora fails clue 3`,
   `Cora is out` read as the answers S9 and Cora: only a closed list of clearing words was known.
   The reading is now fail-closed (rule 4, label);
4. a bound at the head of the line was rescued by its rationale (`at least 96, because 6 x 16 = 96`
   read as 96);
5. two bare values joined by a relation gave the last one (`87 = 96`, `87 -> 96` passed on 96);
6. an integer written as `192/2`, `95 1/1` or `9600%` passed on 96.

| what was measured | the checker of 2026-12-06 (after its repair) | after the first repair of 2026-12-07 |
|---|---|---|
| the 201 lines of `REVIEW3_CASES` in `selftest.py` | 106 got the other verdict (105 from the checker of the snapshot before round 3); with the two lines the second repair turned round - `Cora - the tailor` and `Cora` with a tick now fail - it is 108 and 107 | all as stated then |
| v1 reasoning corpus, 2,401 real rows, text only (no row given) | 1,724 pass | 1,722 pass: two rows change, both `The Brit keeps the dog.` on the v1 house puzzle |
| the same rows graded with their rows (budget: the row's `meta.num_predict`, else this suite's 48,000) | 1,705 pass | 1,703 pass: the same two rows |
| 120 rows of the v1 sampling study, either way | 108 pass | 108 pass: no verdict differs |
| the attacker's 306 off-format renderings of the right answer (2026-12-05) | 298 pass | 298 pass, the same eight fail |
| the attacker's 17,150 wrong, hedged or degenerate final lines | 23 pass (`S9 is wrong`, the right answer) | the same 23 |

The two real rows are right answers given as a sentence - the label followed by a predicate - and
fail under the fail-closed reading of labels; the v1 tests carry no `restates`. That is the cost of
finding 3 on real data: 2 of 698 label rows. (Given the predicate of the v1 question, `restates =
["keeps the dog"]`, both pass again: 181 of the 237 rows of that test instead of 179.) In v2.0 the one task with such a question (r01, "which
owner lives in ...?") lists the predicates of its question, so `Cora lives in the tailor's house`
and `Cora's house` read as Cora there; on the three "which step is wrong" tasks a sentence that says
the step is wrong reads as that step. Every other sentence about a label loses the cell. No other
rule of this pass changed a real row.

"With their rows" depends on the budget a row is given: the first repair's figures below (1,696 ->
1,694) took each row's budget from `scoring.budget(row)`, which knows the 20,000-token default of the
v1 tier; this checker on its own uses the test's 48,000 for a row without `meta.num_predict` and then
reads 152 of the older rows as finished (266 cap instead of 418). The rows that change are the same
either way.

### What the third review of 2026-12-06 changed, measured

The reviewer showed hedged and self-corrected final lines passing in the v1 reasoning grader
(`96, no wait, 87` against 96; `961 or 861`; an unreduced fraction against "give a reduced
fraction"). This checker rejected the first two already; going through the neighbouring shapes found
the same self-correction passing here in two places - inside a parenthetical (`96 (no wait, 87)`
passed on 96) and on the line after the final line (`Final answer: 96` / `No wait, it is 87.` passed
on 96: "no" counted as a retraction only in front of punctuation). Both are closed, the unreduced
fraction is settled in the prompt (above), and every unfinished generation now fails.

| what was measured | before (checker of 2026-12-06 morning) | after the pass of 2026-12-06 |
|---|---|---|
| the 119 lines of `ROUND3_CASES` in `selftest.py` | 57 get the other verdict (61 with the suite directory on its own) | all as stated |
| v1 reasoning corpus, 2,401 real rows, text only (no row given) | 1,724 pass | 1,724 pass: no verdict differs |
| the same rows graded with their rows, each row's budget taken from `scoring.budget(row)` (the v1 tier's 20,000 where the row records none) | 1,696 pass | 1,694 pass: two rows that had looped on a completed final line until the cap |
| stop kind of those 2,401 rows and of 120 sampling-study rows, against `scoring.stop_kind`, budgets as in the row above | - | identical for every row (1,979 + 108 finished, 418 + 12 cap, 4 aborted) |
| the attacker's 306 off-format renderings of the right answer (2026-12-05) | 298 pass | 298 pass, the same eight fail |
| the attacker's 17,150 wrong, hedged or degenerate final lines | 23 pass (`S9 is wrong`, the right answer) | the same 23 |

The v2 checker has never graded a stored answer of its own tasks: no model has run them.

### What the repair of 2026-12-05 changed, measured (on that day)

An independent attack found four defects: a quadratic grading time, two-value lines that passed when
the expected value came first, a digit-code reader that ignored the words of the line, and a sentence
opening with "final answer is" that replaced the proper final line. All four are fixed and pinned in
`selftest.py` (table `REPAIR_CASES`, section D, section G). The attacker's own corpora, re-run then:

| corpus | before | after |
|---|---|---|
| 17,150 wrong, hedged or degenerate final lines that must fail | 2,743 pass | 23 pass - all of them `S9 is wrong` on the three "which step is wrong" tasks, which is the right answer |
| 26 conditional / two-reading lines | 19 pass | 0 pass |
| 306 off-format renderings of the right answer | 288 pass | 298 pass |
| 41 seeds x 38 clean renderings (43,624 lines) / 149,948 wrong ones | 0 fail / 0 pass | 0 fail / 0 pass |
| 106,848 two-value lines of my own (242 glue phrases) | - | pass only where the second value is rejected: `R, not W`, `R instead of W`, `R rather than W`, and `R of W` |
| v1 reasoning corpus, 2,401 real rows | 1,697 pass | 1,696 pass: three verdicts change (below) |

The three real rows: one long final line with a derivation glued to it now passes (its value, 961,
is right), and two rows that end in `x = 7, y = 5` now fail. That last change is the price of rule 5;
v1's task asked for one of two unknowns, no v2 task does.

The eight off-format renderings of the right answer that still fail: three label lines whose
rationale names other labels without a "since" (`Cora. Eve is the pilot and Leo the painter.`), a
label or number given only in a parenthetical (`the ninth step (S9)`, `thirty-two (32)`), and three
lines with two values (`11/46; Bob wins with probability 35/46`, `P(Ann) = 11/46, P(Bob) = 35/46`,
`305 winning sizes, 103 losing`). The first and the last corpus of this table were run again after
the changes of 2026-12-06 (table above); the other three were not.

## How every answer is verified

`gen.py` computes the answer with the family's own solver; `crosscheck.py` recomputes it a second way
from the data stored in the instance file (for two proof-check families: from the prompt text itself).

| family | generator's solver | independent re-solver |
|---|---|---|
| grid | bit-set constraint propagation + search, stops at 2 solutions | cell-by-cell backtracking without propagation; all solutions |
| knights | all role assignments | second implementation of the statement semantics; all assignments |
| numstate | all N in 1..200 | second implementation of every statement kind |
| ranking | all place vectors | all finishing orders, second implementation of every clue kind |
| critpath | forward pass per choice | explicit enumeration of every chain |
| twoworker | exact DP over (finished jobs, jobs in progress), decisions at completion times | unit-time breadth-first search |
| strings | transfer recurrence + complement | every one of the 4^n strings |
| circle | Burnside closed form | Burnside over explicit permutations + direct orbit enumeration (up to 40,000 arrangements) |
| beads | breadth-first search over the states | the invariant, counted as lattice points |
| tiles | breadth-first search over all 5040 orders | the invariant (sign / tiles on odd positions) |
| urn | Bayes formula | all equally likely labelled outcomes |
| exhaust | DP over the remaining counts | inclusion-exclusion closed form |
| walk | exact Gauss-Jordan elimination | floating-point Gauss-Seidel, agreement to 1e-9 |
| race | exact linear solve on the prefix automaton | distribution evolved spin by spin, agreement to 1e-9 |
| tower | big-integer `pow(a, b**c, m)` | per prime power (Euler or zero) + CRT |
| quadmap | orbit walk + index arithmetic | the map composed with itself by repeated squaring |
| congroots | product of the root counts per prime power | every x below the modulus |
| minimax | recursion | bottom-up pass by depth |
| scc | two depth-first searches | Floyd-Warshall transitive closure |
| subgame | win/lose table | Grundy values |
| tollpath | Dijkstra on (town, tolls used) | every simple path |
| piles | Sprague-Grundy values and XOR | win/lose table of the full three-pile game |
| chain, flawed | derivation engine: every step recomputed from the stated earlier values | every step re-verified from the prompt text |
| graphclaims | breadth-first searches | Floyd-Warshall, union-find, all 2-colourings |

## selftest.py

Exits non-zero on any failure. It runs on both instance sets that are on disk (`--set public` /
`--set live` picks one). Sections: **A** a table of renderings of a final line with the verdict each
must get - `REPAIR_CASES` pins the four defects of the 2026-12-05 attack, `ROUND3_CASES` the third
review (every kind of unfinished generation fails and its reason names the kind; the reviewer's
lines; retractions in a parenthetical and on the next line; unreduced fractions; reasoning wrappers
other than `<think>`), `REVIEW3_CASES` the review of that repair (a fraction next to another decimal
or whole number, comparison signs, what follows a label, a bound rescued by its rationale, two bare
values joined by a relation, integers written as fractions or percentages, further spellings of a
retraction on the next line), `REPAIR3_CASES` the second repair after that review (what follows a
label to the end of the line, behind punctuation and in brackets; a number taken back without a
verb; bounds in further spellings; doubt and exclusion in front of a label), `REVIEW4_CASES` the
fourth review (an approximated number in further spellings; an approximation word that qualifies
something else), a damaged token count, a recorded budget that is not positive under each of the
three keys (-1, 0, `"-1"`, -1.0: a damaged row, never a cap, never the budget of the test) -
and the `ACCEPT_BARE_VALUE` switch in both positions; **B** the contract
(28 tasks, fields, uniform budget and `num_ctx`, ladder, categories, ASCII prompts, the header, and
that the footer of every prompt asks only for what the checker enforces); **C** every reference
passes its own checker, and so do renderings of the right answer (prose after the final line and a
no-break space in the marker among them); **D** for every task at least two plausible wrong answers
- each the result of a named mistake - fail in three renderings, and so do: the right value only in
the body, a quoted placeholder, an empty response, a response that ends inside its reasoning, the
reference solution itself in an unfinished generation of each kind, and lines that name the right
value next to a wrong one or only to reject it (`R or W`, `R if X, otherwise W`, `R. Wait, W.`,
`R -> W`, `R (no wait, W)`, a next line `No wait, it is W.`, `not R`, `R? No.` ...), while
`R, not W` passes; and, per kind of task, the forms of the 2026-12-07 review (`R or 0.9`, `>= R`,
`W = R`, `R is not wrong`, `R fails clue 3` ... fail; `R = <its rounding>`, `=> R`, `R is wrong`,
`R <the question's predicate>` pass) and of the second repair (`R: correct`, `R (not wrong)`, `R: ruled
out`, `R - no`, `R (wrong)` on a number, `close to R` ... fail; `R: wrong`, `R (not W)`, `R?`, `R, by
elimination` pass); **E** the independent re-solver agrees on every answer, in
under 20 s of CPU time per task; **F** `gen.py --public` / `--live` reproduces the instance set byte
for byte in a fresh process, the reference files match, `gen.py --live` neither prints nor writes
the live seed, a seed other than the two is refused inside the suite directory - with and without
`--out`, tried in a copy of the directory that holds stand-ins for the live files - and a fresh seed
passes C, D and E as well; what the live seed protects (the guarantee, the forced re-draw of every
task, the empty exceptions constant, the width over the 24 fixed seeds - see that section);
**G** the checker never raises on junk and grades degenerate rows in under 5 s of CPU time
each: runaway final lines, 200,000 blank lines before or after the final line, CRLF and newline+tab
runs, 50,000 unclosed reasoning markers, 20,000 sentence-form lines; and in a process where
`response_norm.py` and `scoring.py` cannot be imported the table of A, the stop kinds and the cell
fixture of H give the same results; **H** the cell rule on a fixture (a resumed sample, a sample
lost on the stand, unfinished samples, rows without a sample index, a retry row, a mixed cell as an
error by name), the command line's exit codes (a file that is not UTF-8, a row whose `meta` is
not an object and a row whose token count is not a number among them), its two files in either
order, the drift alarm, the copy of the normaliser against
`response_norm.py` on every dialect marker and random mixtures of them, and `stop_kind` against
`scoring.stop_kind` on synthetic rows.

Timing checks use the CPU time of the process, not a wall clock: the workstation is shared.

## Known limits

- **Not calibrated on models.** The rungs are a design intention. After the first pilot run, tasks
  that land above 90% or at 0% for the strongest models should be re-levelled (see "The difficulty
  ladder") rather than kept.
- `budget_tokens` is 48000 and `num_ctx` 53248; the v1 reasoning runner hard-codes 20000 and reads
  `tests_reason3.json`. A v2 runner has to take both values from the instance file.
- A token count that reaches the budget is "cap" even when the engine reports `stop` next to it: a
  model whose last permitted token happened to be its end-of-text token is failed. The same reading
  as `bench/scoring.py`; with a 48,000-token budget it concerns one generation in tens of thousands.
- A response that is nothing but one closed reasoning block is graded on that block, because that is
  what the canonical normaliser returns (a template that prefills `<think>` makes an instruct model
  answer inside it).
- The marker needs a separator (`:`, `=`, `=>`, a dash) or the forms listed above; `The final answer
  should be 42` is prose and fails. A value spelled in words (`forty-two`) fails: the prompt asks for digits.
- The one-value rule reads words, not meaning. It cannot tell "Bob wins with probability 35/46" (a
  side fact) from "the posterior is 7/9" (a second answer), so both fail next to another value; and
  a second value spelled in words (`32 or thirty-five`) is not seen at all.
- Parentheticals are read by form. One that stands behind another word and holds another value
  without a hedge or a retraction word is taken for the label of that word and is not read
  (`96 as shown above (87)` passes on 96); behind the answer, a number followed by a noun that is
  neither the answer's unit nor a unit of this suite is taken for a count of something else
  (`96 (87 widgets)` passes; `96 (87 hours)` fails since 2026-12-07). Another value in a parenthetical
  that carries none of the listed hedge or "alternative" words and does not open it passes: `96
  (the model in the paper gets 87)`. A rationale that names another label must say `since` /
  `because` / `as`: `Cora (Eve is the pilot)` fails.
- What follows a label is read fail-closed, so right answers given as a sentence are lost unless the
  sentence is the task's own question (`restates`), "is the answer" or - on the numbered labels - a
  listed way of saying "this one is wrong": `Cora owns the fish` and `S9 breaks the chain of
  reasoning` state no label. On the v1 corpus that is 2 of 698 label rows. The same holds for a
  comment in words behind punctuation or in brackets (`S4 - the graph stays connected via A-C-D`,
  `Cora (the tailor)`): four of the attacker's 306 renderings of a right answer are lost to it, no
  real row of the v1 corpus.
- A reason behind a label (`since / because / as / given / by ...`) runs to the end of the line and is
  not read: `S9, since it is perfectly fine` and `Cora, as far as I can tell, is ruled out` read as
  S9 and Cora. What stands IN FRONT of a label is read only for a negation, a doubt or an exclusion
  within three words (`_NEGATION`, `_LABEL_DOUBT`) and for "nothing / no error ... in"; any other
  lead-in is not read.
- The words that bound, approximate or take back a number are lists (`_MOD_BEFORE`, `_MOD_AFTER`,
  `_BACK_AFTER`, `_BACK_LATER`, `_PAREN_BOUND`, `_PAREN_TOLERANCE`, `_PAREN_BACK`). A spelling outside
  them is not read: `96 at any rate` passes on 96 (it is no bound), and so would a hedge in words the
  lists do not hold. The sign of `\cong` approximates (`\cong 96` fails) unless the word `mod` or
  `modulo` follows on the line; a congruence written with that sign and without its modulus (`N
  \cong 747`) is therefore lost, the usual sign (`\equiv`) is not. `96, roughly 33% of all states`
  and `96, which is about a third of 288` fail: only a fraction word (a third, half ...) is known
  as the thing an approximation word may qualify instead of the answer, and a second number on the
  line is a second value.
- `minimum 96` and `96 minimum` read as 96: on a task that asks for a minimum that IS the answer,
  and the checker cannot tell it from "at least 96". `96 (a guess)`, `96 (?)`, `96?` and `likely 96` are
  one uncertain value and pass, like `probably 96`. (The text suite fails a hedged value: its prompts
  say "do not guess" where it matters, and its answers are copied from a text, not derived.)
- A derivation needs words or a list in front of its relation: `16 steps: 42` (a bare number with a
  unit, then a relation and another number) fails like `16 = 42`.
- Text after the final line is not read, except the next line that holds text. A retraction placed
  further down without a new final line is missed, and so is one in words the checker does not list:
  `Eve, sorry.`, `answer 87`, `87 hours`, `Verification gives 87, so the answer is 87.`
- A token count that cannot be read (`"48,000"`, `"abc"`, a list) makes the row a damaged row here
  (`damaged()`), not a finished one; `bench/scoring.py` skips such a count, so a page that labels rows
  with `scoring.stop_kind` may call the same row finished. A recorded budget of -1 is a damaged row
  here too; `scoring.budget` gives no budget for it and does not call the row damaged (read on
  2026-12-09 from `bench/scoring.py` as it stood that day, protocol v4.1; until that version it
  returned -1). The v2 runners write positive integers.
- Guessing floors of the label tasks: r01 has four names (25%); in r17 the wrong step is S6 or S7 in
  more than half of the instances and never S3 or S9 (only steps that can carry an invalid rule are
  eligible), so "always S6" scores about 30% on that one task. Over the 400 seeds 3000000 +
  104729*k (measured on 2026-12-08 by the reviewer of this suite and again on 2026-12-09): S6 in
  30.0% and S7 in 28.0% of the instances of r17; in r06 and r16 the most frequent label is right
  in 13.5% and 17.5%, where an instance has 8 to 10 and 7 steps.
- The canonical normaliser's harmony-channel rule uses lazy patterns; the checker cuts a runaway of
  unclosed reasoning markers down before calling it.

## Decisions for the owner

These are choices the checker makes that a reasonable person could make the other way. Each is one
place in the code and has a case in the selftest.

- **An unfinished generation fails without exception** (shared rule of Benchmark v2.0, third review,
  question 1a). The earlier rule of this checker - a cut generation counts when its final line was
  complete and nothing new followed - is gone; of 422 unfinished v1 rows it had passed two.
- **A fraction does not have to be reduced**, and the prompt says so; an exactly equal terminating
  decimal or percent is the same value. The alternative - ask for lowest terms and fail `18/38` -
  would grade bookkeeping.
- **No final line, no answer** (the brief of this suite). In the v1 reasoning corpus, which asked for
  the same line, 97 of 1,983 complete rows had no marker; they came mostly from 7 of 216 models that
  answer with the bare value and nothing else. `checker.ACCEPT_BARE_VALUE = True` grades a response
  whose WHOLE visible text is one bare value (`42`, `**42**`, `\boxed{42}`, `Cora`). That is not a
  fallback to the body - such a response has none - and everything longer keeps failing. Off.
- **Two labelled values fail** (`x = 7, y = 5`, `P(Ann) = 11/46, P(Bob) = 35/46`): the old reader
  took the first, so the same content in the other order failed. Two of 2,401 real v1 rows are of
  this kind.
- **A bound or an approximation is not the value**: `at least 28`, `28 or more`, `about 28` fail like
  `> 28` always did. (The first build passed the verbal forms; `>= 28`, `x >= 28` and `!= 28` passed
  until 2026-12-07, `~= 28`, `28 (rounded)` and `28, about.` until 2026-12-08.)
- **A recorded budget that is not positive is a damaged row** (2026-12-08, one rule for the five v2
  checkers): `meta.num_predict` -1 is not "no budget, use the test's" and not a cap of -1; the row was
  not generated under the suite's budget, its cell is an `ERROR` and has no score.
- **`S9 is wrong` is the answer S9** on the three "which step / statement is wrong" tasks; on every
  other task `X is wrong` rejects X.
- **What follows a label is read fail-closed, to the end of the line** (2026-12-07, both repairs). A
  sentence about a label is the answer only in the listed forms; every other predicate loses the
  cell, right answers included (`Cora owns the fish`), and so does a comment in words behind
  punctuation or in brackets (`S4 - the graph stays connected via A-C-D`). The alternative - keep
  reading any label that is not cleared in a listed wording - is what let `S9 is not wrong`, `Cora
  fails clue 3`, `S9: correct` and `Cora (no)` pass. To keep the natural sentence answer of the one
  "which owner ...?" task, its test lists the predicates of its question (`restates`); a comment is
  kept when it is a stated reason or made of figures.
- **One uncertain value is one value.** `probably 96`, `96, I think`, `96?`, `S9?` commit to it; a value
  the line takes back (`96 - no`, `96 (wrong)`) or bounds (`at least 96`) does not.
- **Two bare values joined by a relation fail** (`87 = 96`, `87 -> 96`), whichever is expected. Until
  2026-12-07 the last one was read as the result of a derivation.
- **An integer test wants digits**: `192/2`, `95 1/1`, `9600%` fail; `96.0` and `192/2 = 96` pass.
- **A sentence form after a proper final line** replaces it when it opens with a value or takes one
  back (`The final answer is 35.`, `The final answer is not 32.`), and is ignored otherwise.
- **Another label in a parenthetical fails unless it stands in a stated reason.** `Ada (Ben has the
  cat)` passed until 2026-12-06; without `since` it cannot be told from `Ada (Ben fits better)`.
- **The header of a live set does not carry its seed** (`"seed": "live-<hash>"`), because the runners
  copy that field into every row.

## Known issues

The audit of the pilot rows of 2026-12-09 confirmed this defect of the present `checker.py`. It
is open in this version. A stricter reading is to come with the new scoring rule
(`../README.md`); this version does not change the checker.

- **A digit code is read by position, even when the final line labels its digits.** Say a task
  asks for the houses of Orrin and of the canoe owner, in this order, and the answer is 42.
  `Final answer: canoe 4, Orrin 2` passes as 42, although it puts both in the wrong house;
  `Final answer: canoe 2, Orrin 4` fails as 24, although it is right. So on the three code tasks
  (`r04`, `r08`, `r26`) a wrong answer can pass and a right one can fail. Words that say who
  stands ahead of whom are not read either. No verdict of the pilot depends on it: every final
  line of these tasks there was a plain number.
