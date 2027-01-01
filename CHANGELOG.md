# Changelog

One entry per version of this repository, the newest first.

## 2027-01-01 - Benchmark v2.0: a twentieth model, Bienenelfe-Mini

- **Bienenelfe-Mini** by Aleph Alpha (`v2/pool.json`, line 20; 11.9 billion parameters, 0.65 billion of them active) has run
  all five suites at k = 3 on the owner's decision of the same day: `I` 0.796, place 17 of 20. It ran on one card with
  16 GB, at `high`, the highest of its effort levels. No other row changes.
- **Raised from the first draw.** A run may give every first draw the raised budget at once; its rows say so
  (`meta.limit_first`), are judged against the raised numbers, and the table says how many samples needed more than
  the suite's own budget (`v2/aggregate.py`, `first_factor`, `first_fits`; `v2/README.md`, "Raised limits").
- **A tool call the budget cut is no failed call.** When the budget of an agentic run ends in the middle of a tool
  call, the engine can answer HTTP 500. If its log shows that the generation used up exactly what was left, the run is
  raised like any other cut one (`meta.budget_cut`, `cut_call`). The seven failed calls already in the table were looked at
  again: none of them can be such a case.
- `vendor_cards.json` holds a seventh entry (`METHODOLOGY.md` 2.13).

## 2027-01-01 - Benchmark v2.0: the text checker reads "one shift a day" as 1

- **A right answer was rejected.** Where a number is asked for, the text checker read "1", "1 shift a day" and the bare
  word "one", but not a number in words together with the thing it counts ("one shift a day"), a known issue of
  `v2/text/README.md`. The answer is right in substance, so it passes now. Fractions, scales, comparisons and a second number word ("two thirds", "three dozen",
  "one more", "twenty one") are still not read as the figure (`v2/text/checker.py`, `parse_number`; cases in `v2/text/selftest.py`).
- **What changes in the table of 2026-12** (five samples of one task): scotoma-2 text 1.000, was 0.982, `I` 0.958, was 0.954;
  Qwen4-35B-A3B Uncensored text 1.000, was 0.970, `I` 0.941, was 0.935; `qwen4:latest` text 0.879, was 0.864, `I` 0.900,
  was 0.897. Two pairs of neighbours change places (8 and 9, 10 and 11). No league changes, no other model is touched.

## 2026-12-30 - Benchmark v2.0: the page says at which effort level each model ran

- **A new column, "Effort"**, on the owner's decision of the same day. The models of the table ran at the default
  level of their own package; six of the nineteen rows were made below the highest level the model offers, and an arrow marks
  them. The levels stand in `v2/pool.json` (`effort`, `effort_top`). No score, place or league changes.
- **The rule for new runs** (`METHODOLOGY.md` 2.14, the owner's decision of 2026-12-29): the highest level a
  model offers, sent with every request and recorded in the row.

## 2026-12-29 - Benchmark v2.0: a nineteenth model, and five samples of Qwen3.8-27B

- **Nemotron-Labs-Cascade-3-30B-A3B** by NVIDIA (`v2/pool.json`, line 19) has run all five suites at k = 3 on the
  owner's decision of 2026-12-27: `I` 0.850, place 14 of 19.
- **Qwen3.8-27B** now has five samples in every cell instead of three, and six samples that had ended by
  themselves without an answer were drawn again (the entry of 2026-12-28): `I` 0.959, was 0.946. Nine
  models have k = 5; the rule of stage two asks nobody else.
- How the two were run: `v2/README.md`, the notes on the table of 2026-12.

## 2026-12-28 - Benchmark v2.0: a generation that ended by itself without an answer is drawn again

On the owner's decision, by his rule of 2026-12-09: a generation that ends by itself in the middle of
its reasoning gives no answer. It is drawn again under the same limits, three draws in all.

- **The rule** (`v2/aggregate.py`, `broke_off` and `settled`; `v2/README.md`, "Drawn again"). Only a draw
  that broke off is replaced; whether an answer is right is never looked at, and a wrong answer is
  never drawn again. A sample without an answer stays a failed sample and is said in the flags; its
  text is not graded (corrected the same day: a draft inside the unfinished reasoning could pass. No
  published number rests on such a pass).
- **The rows** (`v2/raise_limits.py redraw`): the new row carries `meta.redraw` (2 or 3) and the
  index of the sample it stands for; the raised limits work on it as on any first draw.
- In the rows of 2026-12 one model did this, in five of its samples. The published table changes
  only when their new rows are in.
- `vendor_cards.json` holds a sixth entry, Nemotron-Labs-Cascade-3-30B-A3B (`METHODOLOGY.md` 2.13).

## 2026-12-26 - strict checks for the five contest tasks

New folder `wtf_strict/`: exact solvers of our own, a generator of cases up to the contest's full
size, a grader with a limit of 60 seconds, and a script that compares the solvers with exhaustive
search. The first checks were small and let a wrong program for task E pass.

- Nothing published changes: the tables, the WTF column and its earlier checks stay as they were.
- The statements of the problems and the examples of the contest are not in the folder
  (`README.md`, "Third-party material"). Answers of models are not in it either.
- Programs of models are started by the launcher of `grader.py` (`SECURITY.md` 1.3).
- What the checks do not cover (task B above N = 8, one kind of board of task E at the full size)
  is listed in `wtf_strict/README.md`.

## 2026-12-16 - Benchmark v2.0: a run flagged as cut by the engine counts when no request could have reached the window

On the owner's decision, by the base rule of his decision of 2026-12-14 (a limit is not an
error): the flag of a cut stands only if the request could have reached the window.

- **The rule** (`v2/aggregate.py`, `agentic_cut_counted`). Since the external audit of
  2026-12-11 (1.4) a scored agentic run flagged `meta.ctx_truncated_suspect` made its cell an
  error and the model incomplete. The harness writes the flag when the engine's prompt count
  fell between turns, or when it is far below the text that was sent (fewer than one token per
  8 characters). On Ollama the second is what a cut looks like: Ollama cuts a conversation
  silently and reports the count after the cut. llama-server counts the whole prompt the model
  was given and refuses a prompt longer than its context with an error instead of cutting it
  (`bench_v2.ps1` starts it with one slot and without `--context-shift`). Now a flagged run is no
  cut, and is scored like any other run, when all of these hold: the flag has the second
  wording (a count that fell always stands); `meta.engine` is `llama.cpp` (an Ollama row keeps
  the rule of 1.4); `meta.server_ctx` is a positive whole number, and so is `meta.num_ctx` when
  it is recorded - the smaller of the two is the context; and the largest prompt the engine
  counted (`meta.peak_prompt_tokens`) plus the run's budget fits in that context, with
  `meta.usage_estimated` recorded and false, `meta.ended_by` one of the endings after which
  every request came back, and `eval_count` recorded and not above the budget. Otherwise the
  flag stands, in the words it had.
- **One bound for both decisions**: the bound of 2026-12-14 (largest prompt + budget, and what
  it needs recorded) is now one function, `_run_fits`, read by both rules. The rule of
  2026-12-14 takes a flag that is no cut for no flag and is otherwise unchanged.
- **The flags**: a counted run is said in the model's flags - how many runs, the engine, the
  context, the largest prompt and the budget. `entry["ctx_cut"]`, which `v2/pilot_check.py`
  counts, holds only flags that stand.
- **The measured case**: the one model of the main run served by llama.cpp, its server started
  with a context of 65 536 (`meta.num_ctx` 65 536 as well). 6 of its 12 agentic runs so far
  carried the flag in the second wording - its chat template leaves out the prose of an
  assistant turn that calls a tool, so the engine counts fewer tokens than the text holds. The
  largest prompt of the six was 9 113 tokens, and 9 113 + 32 000 = 41 113 fit in 65 536; each
  of them records the engine's own counts and ended with `final_answer`, `tool_call_limit` or
  `token_budget`, with at most 32 000 output tokens. Its cells of the four agentic tasks it has
  run are now scored (before: three of the four were errors); it stays unranked, incomplete with
  4 of 6 tasks, until the other two are run. The entries of the other 14 models of the table in
  `v2_table.json` are the same before and after.
- `v2/README.md`, rule 7, and the head of `v2/aggregate.py` state the rule. Tests:
  `v2/selftest_aggregate_v2.py`, the section of 1.4 - the case above; a largest prompt that
  fills the context exactly and one token more; a count that fell, another wording, both
  wordings in one flag, no flag; Ollama, no engine, an engine spelled otherwise; `server_ctx`
  missing, unreadable or 0; `num_ctx` below the sum, equal to it (it decides, below
  `server_ctx`), unreadable, recorded as 0, empty or false, or not recorded; an estimated or
  unrecorded output count, no largest prompt, `wall_clock_cut`, an error ending, no ending, an
  output above the budget, at the budget or not recorded; the rule of 2026-12-14 with a counted
  flag and with flags that stand; a table in which four counted runs are scored and said in the
  flags while an Ollama run with the same flag, and a run whose count fell next to a counted
  one, keep their cells errors; and the pilot check, for which a counted run is no reason while
  the same flag on an Ollama row is. The numbers of the tests are made up.
- **The pilot check** (`v2/pilot_check.py`, the rule "context") counts only a flag that
  stands: a counted run is scored, and its flag is no reason either (`v2/README.md`).
- Not changed: the harness, which still writes the flag, and the agentic checker, which still
  prints a warning for every flagged row. `v2/agentic/README.md` now says that a run this rule
  counts is valid and is not to be removed from the results file.

## 2026-12-14 - Page: the two benchmarks are called only «Benchmark 26.12» and «Benchmark 26.09»

On the owner's request the page and the PDF name the two benchmarks only by the names of their
tabs: the words "Benchmark v2.0" are gone from the subtitle of «Benchmark 26.12», from its note
on provisional scores, from the line on top of «Benchmark 26.09» and from the third statement
of the PDF's banner ("Benchmark 26.12 (новые задачи, ...)"); "the v2 runners" in the note on GPU
placement became "the new runners". The repository keeps the name Benchmark v2.0 for the code
in `v2/`. No number changed; `selftest_aggregate.py` checks the new wording.

## 2026-12-14 - Documents: the state of the run; the live sets also on a second GPU machine

- `README.md`, "Status": brought to 2026-12-14 - the published tables are protocol v4.2; of the
  15 models of the main run of Benchmark v2.0, 7 have a place on the tab «Benchmark 26.12»;
  since 2026-12-14 the coding suite of the remaining models runs on a second GPU machine of the
  owner, whose runner differs from the one here only in reading two environment variables (the
  names of its cards, the path of its Ollama program); the plan of the new rule was approved.
- `v2/README.md` ("What may leave the workstation") and the READMEs of the five suites: by the
  owner's decision of 2026-12-14 the live `tests.json` also went to that second GPU machine; the
  same rules hold there.

## 2026-12-14 - Page: easier to read (no number changed)

On the owner's request the page was made easier to read; no number, place, league, interval or
ordering changed on either tab (checked row by row against the page built before the change).

- **Benchmark 26.12** (`build_combined.py`, `page_strings.py`): a short lead and the formula once;
  the state of the run with the date of its table; a line pointing to the picker by GPU memory on
  Benchmark 26.09; the rows of league 1 shaded instead of a blue number; a thin bar under each
  suite score, on one scale; a sort mark on every header that orders the table; one line under the
  table that says what the shading, the 95% interval and k mean; the list of models still in the
  run and the notes folded; on phones the place and the model stay in view when the table scrolls.
- **Benchmark 26.09**: one line at the top pointing to Benchmark 26.12; the footer and the PDF
  link say that their date and the PDF are those of Benchmark 26.09.

## 2026-12-14 - Benchmark v2.0: a smaller agentic context is other limits only when the run could have needed more

On the owner's decision, by his base rule: a limit is not an error, and a model does not lose its
place because of a limit that changed nothing.

- **The rule** (`v2/aggregate.py`, `_agentic_context`). Since the external audit of 2026-12-11
  (1.4) an agentic run whose context was below the suite's - a warning of the wrapper
  (`meta.ctx_warning`), or `meta.model_num_ctx` / `meta.ctx_loaded` below the test's `num_ctx` -
  counted as generated under other limits, and the model was unranked. Now such an agentic
  context is other limits only when the run could have needed more than it had: the largest
  prompt the engine counted for one turn (`meta.peak_prompt_tokens`) plus the run's token budget
  is compared with the context the engine reported for the loaded model (`meta.ctx_loaded`, or
  `meta.model_num_ctx` when that is smaller). The run stays under other limits, in the words of
  1.4, when that sum does not fit; when the row records no readable `meta.ctx_loaded` (what a
  model package declares is not what was loaded); when the largest prompt is not recorded; when
  the harness estimated a turn's output count (`meta.usage_estimated`); when the engine cut the
  conversation (`meta.ctx_truncated_suspect`); when the run's ending left a request unanswered
  or is an error (`meta.ended_by` `wall_clock_cut`, `http_error`, `isolation_error`, or an
  ending the harness does not write); when its output (`eval_count`) is above the budget; when a
  context cannot be read; and when the row does not record `meta.ended_by`,
  `meta.usage_estimated` or `eval_count`. The sum
  bounds every turn when every response carried its prompt count; the wrapper records
  `meta.ctx_loaded` only for Ollama. A run whose context is not below
  the test's is judged as before, and a recorded `meta.num_ctx` below the test's stays other
  limits in every suite.
- **The flags**: a context below the suite's that no run could have filled is said in the model's
  flags (the runs, the context, the largest prompt and the budget) and takes nobody out of the
  ranking. `v2/pilot_check.py` reads the rule through `aggregate.py`.
- **The measured case**: a model whose largest context is 40 960 tokens - Ollama loads it with that
  although the server asks for 65 536 - made the 18 agentic runs of the main run with a largest
  prompt of 8 929 tokens; 8 929 + 32 000 = 40 929 fit in 40 960. Each of its 156 turns carried
  the engine's prompt count, no count shrank, and the largest context one turn actually filled
  (prompt and output) was 12 122 tokens; its 18 rows meet the other conditions above, and the
  model is ranked.
- `v2/README.md`, rule 7, and the head of `v2/aggregate.py` state the refinement. Tests:
  `v2/selftest_aggregate_v2.py`, the section of 1.4 - the case above, a largest prompt of 9 000
  and of 8 961, a largest prompt that is missing, an estimated output count, a cut conversation,
  a last request that never came back, an error ending and an ending the harness does not write,
  every ending that leaves no request unanswered, no `meta.ended_by`, an output count that is
  missing or above the budget, a `meta.model_num_ctx` of 40 960 without `meta.ctx_loaded`, a
  context that cannot be read, `model_num_ctx` 4 096 with a prompt of 100, a warning with a
  larger context, and the flag in the table of a ranked model.

## 2026-12-13 - Benchmark v2.0 on the page: the tabs «Benchmark 26.12» and «Benchmark 26.09»

On the owner's decision the table of Benchmark v2.0 is published while its run goes on, scored with
the present checkers; it will be scored again under the owner's rule (an error is only a concrete
answer that is wrong in substance) once that rule is built.

- **The page** (`build_combined.py`, `page_strings.py`). Two tabs in the header. «Benchmark 26.12»
  opens first (`#b2612`): the table that `v2/aggregate.py` writes (`v2_table.json`, given by
  `--v2-table`, default the data directory) - place, `I` with its 95% interval, league, the five
  suite scores, k, and in a fold the median tokens and seconds per task (not a speed measurement);
  the models of the run without all five suites are listed under it with how many are ready; notes
  in Russian and English. «Benchmark 26.09» (`#b2609`) holds everything the page showed before,
  unchanged. The build stops on a table that is not the one of the rules (another scoring version,
  a suite left out, other weights or arm, ranking below k = 3, a set other than the live one, an
  agentic suite neither recorded nor replayed in docker) and adds no number of its own. The build
  stamp names the table (`v2=` and the start of its SHA-256); the third statement of the PDF banner
  points to the tab.
- **The models of the run**: `v2/pool.json` (the fifteen of the run plan).
- **The gate** (`publish_gate.py`). The tab «Benchmark 26.12» may hold table data only: its text is
  compared with the live sets and with the rows and transcripts of the run (`--v2-sources` or the
  variable `BENCH_V2_SOURCES`), and it may hold no `<pre>`, `<code>`, script or image. Without the
  five row files a page whose tab holds a table is not checked (exit code 2). The gate's self check
  has cases for it.
- `publish.ps1` watches `v2_table.json` like the other inputs of the build.
- Tests: `selftest_aggregate.py` part V (the two tabs, places with ties, the list of waiting models,
  the line of the run, the stamp, the banner, six tables the build refuses).
- Later the same day, on the owner's request: the table of «Benchmark 26.12» can be ordered by a
  column - place, `I` or one of the five suites (a button in the header, `aria-sort`; a second click
  reverses the order; the place column gives back the order by `I`). The place and the league of a
  row stay those by `I`. The formula of `I` stands above the table as a line of its own. Test:
  `selftest_aggregate.py` part V.

## 2026-12-12 - the fixes of the external audit of 2026-12-11

An external auditor read the repository at commit 931675d. Every claim was checked and
reproduced; what was found real is fixed, and what was not is answered in the documents.

- **Scoring protocol v4.2** (`METHODOLOGY.md` 3.6). The graders of the tables now do what
  their stated rules say in the places the audit found (a denied or hedged label, the sign in
  front of a fraction, an answer in front of a reasoning block that is never closed, a file
  header above its fence, the eval exemption only in a closed module, and more); the
  normaliser pairs each reasoning terminator with its block; a row in a form no runner writes
  is refused. All stored answers were graded again: no verdict, score or place of the
  published tables moved. What stays as it was is listed in `METHODOLOGY.md` 6.2.
  A correction followed by a question mark does not take a box back: `\boxed{96}, wait, 87?` fails.
- **Benchmark v2.0.** The league rule of `v2/aggregate.py` (Holm-adjusted, leagues that
  never reverse the order of `I`, co-leaders), the interval of `I` and the loop reading of
  `v2/pilot_check.py` changed (`v2/README.md`, dated 2026-12-11). The checkers of the five
  suites got one exit-code scheme, mark a partial run INCOMPLETE, refuse damaged rows and no
  longer crash on bad input; agentic harness 1.8.1. Reading defects that the coming strict scoring rule removes by
  construction are left for it. No stored v2.0 verdict moved.
- **Runner set** (`_staging_runners_v2/DEPLOY.md` section 21): `repro_meta.ps1` version 10,
  exact names, a completion test that does not count a dying runner's cells, ASCII request
  bodies, stand handling, the lock. Not copied to the GPU machine while v2.0 runs there.
  `bench_lcpp_suite.ps1` (and so the v2.0 single-turn suites on llama.cpp) repeats on both
  cards the cell whose reply a dying server cut off, not the next one.
- **Publication**: a PDF of an earlier build is never published, the gate reads every text of
  a PDF (pypdf 4.1.0 or later), and `repo_guard.py` finds a live head written with escaped
  letters, also on a line with an allowed one. The site is access-restricted since 2026-12-11
  (Cloudflare Access); step 9 of `publish.ps1` asks the origin over ssh for the served files and
  the public address only for the access gate. Its first real run stopped on reading ssh's
  output while a ProxyCommand child still held the file; the output is now read with shared
  access. The 2 s docker-overrun checks of the agentic selftest are judged by what the fake
  docker client did: a try whose container was never created, and whose client lasted its
  limit, is made once more with 20 s; part F4c slows the fake on purpose on every run.
- **Web page**: the memory choice starts at 4 GB. The presets are 4, 8, 12, 16, 24, 32 and
  48 GB; the slider, and a value from the address or the browser's memory, go down to 4 GB
  (they started at 8 and 6 GB). At 4 GB the page lists 30 of its 230 models.
- **Selftests in a clone**: `selftest_publish.ps1` skips the checks that need a file the
  public repository leaves out on purpose (`gen_okf.py`, `selftest_runners.ps1` and its
  staged copy, `wtf_oracles/selftest_wtf.py`). Each skip prints its reason, and the end of the
  run names them again. In the working folder, where these files exist, nothing is skipped.
- **The answer to the auditor**: `AUDIT_RESPONSE_2026-12-12.md` (in Russian) - every claim,
  its verdict and its state, what we found in our own fixes, and what stays open.

## 2026-12-11 - the redesigned web page

- `build_combined.py` writes a new web page; the PDF report and the knowledge page are as
  before, apart from three mean speeds (below) and the title of the PDF, which no longer
  names the GPU machine ("GPU-стенд" instead). The page opens on the question "which
  model is best for this much GPU memory": a memory choice, a ranking switch (the
  integral score at equal weights, or one suite) and the top tie groups among the models
  that fit. The full tables, the key and the protocol in short follow below it, folded.
  It is Russian with an English switch and light with a dark switch; both choices are
  remembered in the browser, and the OS dark setting is not followed.
- New files: `page_strings.py` (every interface string in both languages, the English
  twins of the data notes and of the tooltips) and `test_descriptions_en.py` (the English
  title and summary of each test; the full task texts stay Russian). `README.md` lists
  them under Layout.
- Places, ties and families are those of the tables: the page adds no rule of its own.
  A tie group in a matrix is a run of rows with the same score; a family's stand-in row
  whose family's best row is filtered out says so with its mark. `METHODOLOGY.md` says
  what the page shows (the first screen, 2.4, 2.10, the key).
- `master_table.py`: a speed of 100 000 tokens per second or more is a sentinel, not a
  measurement (`SPEED_CAP`); it enters no mean speed. Three mean speeds of the tables (one
  per suite) change from 31 446, 100 254 and 100 063 to 202, 283 and 70 tokens per second.
- `selftest_aggregate.py` checks the new page: the pure functions of its script, the
  English twins of the tooltips, the ranks of the first screen against the tables, and
  the wording it pins.
- After a fourth review: the rule "each family counts once, by its best row" is stated with
  its one exception wherever the page states it (the row marked «своё место» / "own place"
  stands as if it were its family's only row; `METHODOLOGY.md` 2.10); the speed tooltips
  say that the sentinel speed is left out; the small marks open their tip by tap or
  keyboard; on phones a long tie group of the first screen folds again (from seven rows),
  and the column heads of a matrix are repeated between tie groups; the first screen uses
  cards up to 899 px; the coding matrix fits a 1366 px window. `selftest_aggregate.py`
  pins the exception and the fold.
- After a fifth review: with "Показать и не помещающиеся" on and families collapsed, a
  family stands by its best row (in grey italics when it does not fit), no longer by a
  weaker row that fits under the tooltip «показана лучшая»; that tooltip is printed only on
  a row at the best row's place, and the status line of the mode says that each family
  counts once. On a touch screen a tap on a cell of a matrix opens one tip that explains
  every mark in it (the marks' own tap boxes overlapped, and a tap on `*N` opened the tip
  of `↑N`); the places in the other tables no longer appear inline under a finger (the
  row grew before the click, which then landed a row lower). A focused element inside a
  table lands below the table's sticky head. The tip of `↑N` agrees with its number. No
  place, score or tie changes. `selftest_aggregate.py` runs the page script on the family
  case in all four states.
- After a sixth review: in a table that scrolls sideways (the coding matrix below about
  1 350 px) a focused mark or column head no longer lies hidden under the sticky place and
  name columns, and the page keeps the table's head below the header and the toolbar after
  a keyboard focus. The places are no longer cut by the name column ("9–22" read "9–2"):
  the empty first cell of a tie group's fold line widened the place column, and the name
  column now sticks where the place column really ends. No place, score or tie changes.

## 2026-12-10 - SECURITY.md released; the final guard; the documents brought up to date

- In the repository now, after it was held back: `SECURITY.md` (how the code that models
  write is run, and what is not isolated). `README.md` says so. `SECURITY.md` dates its
  statements that no real container had been run: they hold for 2026-12-08.
- For the release of `SECURITY.md`: its `#HELD` line in `.gitignore` is a plain line that
  lets it in, `repo_guard.py` no longer holds it back, and the guard's self-test counts it
  among the files that must pass. The two held-back files of the runner set
  (`selftest_runners.ps1`, `retrunc_minicpm.ps1`) stay held back. Three rows of the table of
  the selftests in a clone in `README.md` were measured again.
- `repo_guard.py` in its final version (its section of `README.md` says the same): it finds
  more ways of writing a secret - a key name with a dot (`api.key`, `secret.key`), a key
  named in two words (`API key: ...`), a password word with a short note before its value,
  `Set the password to ...`, a value in Markdown or in a table row - and lets through a value
  that is only the name of an algorithm. It refuses a file or folder whose name begins with
  `results`, and a file that is neither valid UTF-8 nor UTF-16 or UTF-32 with a byte-order
  mark. For a branch or tag that is new to the remote, `pre-push` asks the remote itself
  what it has (`git ls-remote`), and refuses the push when the remote cannot be asked. A
  contributor whose account or computer name is an ordinary word of a file may set
  `REPO_GUARD_MACHINE_NAMES=note`; the workstation does not follow it. `publish_gate.py`
  prints nothing of a value it found any more, not even two characters and the length
  (`selftest_publish.ps1` checks that).
- The checkers of the text, reasoning, long-context and coding suites are as in the version
  before. A set of narrow fixes for them was tried and is not in this version: three reviews
  in a row still found serious defects in it. Instead, the README of each of these suites has
  a section "Known issues": the defects of its present checker that the audit of the pilot
  rows of 2026-12-09 confirmed, and what each means for a score. A stricter reading is to
  come with the new scoring rule.
- The four suite READMEs and the docstrings of three generators no longer say that the five
  narrow task families are to be widened: they were widened on 2026-12-09, and the list of
  retired seeds is what a rotation still waits for. `v2/agentic/README.md` no longer says
  that no real container has run: the 53 agentic rows of the pilot were made in containers.
- `.github/workflows/ci.yml`: `actions/checkout` and `actions/setup-python` are pinned to
  their newest releases, v7.0.1 and v7.1.0, by commit id. Both run on Node.js 24; the
  releases pinned before, v4 and v5, ran on Node.js 20, which is deprecated. Nothing else of
  the jobs changed.
- The state of Benchmark v2.0 in `README.md`, `METHODOLOGY.md` (sections 2.1, 2.13 and 8) and
  `v2/README.md`: the pilot of 2026-12-09 (three models, five suites, 347 result rows; the
  gate said NOT OK for every suite, and the owner decided that its ceiling verdict does not
  block the main run of the present suites); the main run, begun on 2026-12-09 and paused
  since 2026-12-10, when the second video card of the GPU machine was lost; rows labelled
  `vendor_card`; agentic rows made in containers. In these three files, the sentences that
  said no model had been run on Benchmark v2.0 are gone, and so are those that called the
  five narrow task families not widened. `v2/README.md` says that a new scoring rule is
  being built and is not in this version.
- `README.md`: a new section, "A smoke run without a GPU" (the agentic suite against a
  stand-in model server, in a clone).
- No clock time in `METHODOLOGY.md` and `v2/README.md` any more. The block of section 4.5
  names its grading run by the day (`summary_table.py` prints the day only); section 4.3 and
  the record of the disclosure of 2026-12-06 name no hour. In `METHODOLOGY.md` the pointers
  to `gen_okf.py` and the knowledge pages say that they are not in the repository.
- `grader.py`: one comment line says what is true of this repository.
- `selftest_aggregate.py` and `v2/selftest_aggregate_v2.py`: the checks that held the old
  sentences hold the new ones.

## 2026-12-10 - the check on the server

- GitHub Actions is switched on (`.github/workflows/ci.yml`): on every push to `main` and
  every pull request a Linux runner runs the guard's self-test, the guard on every file and
  on every new commit, and `run_public_checks.py --quick`. The four checks that need Windows
  run when the workflow is started by hand. The two actions it uses are pinned to commit ids.
- The three hooks: in a linked worktree (`git worktree add`) the seed file of the main
  working folder now switches on the strict search, as the comment in the hooks already
  said. Before, such a worktree without the private word list was checked without the
  seed and the private words, and without a word about it.
- The guard refuses `publish_target*.txt` by its name, not only through `.gitignore`.
- `run_public_checks.py` gives in its help text the timings that `README.md` gives.

## 2026-12-10 - first version of this repository

What the repository holds:

- the scoring protocol of the published tables (`METHODOLOGY.md`, protocol v4.1), the three
  graders, the programs that make the tables, the page and the report, and their selftests;
- the task files of the published tables (coding, text, reasoning) and their generators;
- Benchmark v2.0 (`v2/`): five suites, each with a seeded generator, a checker, a selftest,
  a README and one public task set with its reference answers; the aggregator and the gate
  between the pilot and the pool;
- the runner scripts that generate answers on the GPU machine, with the list of their hashes
  (`_staging_runners_v2/`), and the GPU lock (`LOCKING.md`);
- the one command that publishes (`publish.ps1`) and the privacy gate that every published
  file must pass (`publish_gate.py`);
- what keeps live and private material out: `repo_guard.py`, `.gitignore`, three git hooks;
- `run_public_checks.py`, one command that runs the checks which pass in a clone;
- the licence: MIT (`LICENSE`).

Not here: the answers of the models, the live task sets and their seed, the third-party task
set. `README.md` has the list and the reasons.

Benchmark v2.0 on 2026-12-09: a pilot on three models and five suites was run; the main run on
the model pool started the same day with text, reasoning and long-context code; coding and
agentic follow. No Benchmark v2.0 score is published yet. The scoring rule decided on
2026-12-09 is not in yet (an error is only a concrete answer that is wrong in substance; a
token or time limit is not an error): the checkers still fail an unfinished generation.
