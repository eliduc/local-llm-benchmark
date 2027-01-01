#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The table of Benchmark v2.0: five suites, several generations per cell, one score with an
interval, and a league of the models that the data cannot tell from the leader.

    python aggregate.py --agentic-trust                       # results_v2_<suite>.jsonl in the benchmark folder
    python aggregate.py --dir D --out-dir OUT --agentic-isolation docker
    python aggregate.py --suites coding,reasoning,text        # a table over fewer suites (said in the table)
    python aggregate.py --results coding=FILE --tests coding=tests_public.json ...
    python aggregate.py --compare "model A" "model B"         # paired difference of two models
    python aggregate.py --study                               # the sampling study of 2026-12-05 (see below)

INPUT. One results file per suite, results_v2_<suite>.jsonl, as bench_v2.ps1 writes them: ONE
sampling arm per file (the primary arm is the one in which the benchmark pins no sampler
setting of its own; its rows are labelled vendor_declared, engine_default or vendor_card - see
arm_of). A file that holds rows of more than one arm is refused unless --arm names the arm to
score or --split-arms makes every arm a row of its own ("model [arm]"). The three labels are
one arm BETWEEN models; WITHIN one model a file holds one sampler setting, because the samples
of a cell are pooled: a file in which one model has rows under two labels of the arm, or
vendor_card rows generated with different card values, is refused (sampler_settings; the
runners refuse to write such a file, MIXED_LABELS) - whenever that arm is SCORED: with no
switch, with --arm naming it, and with --split-arms. With --arm naming another arm its rows
are left out like all rows of an arm that is not scored, mixed or not. Rows that say "vendor"
or "unpinned" - those two words exactly, the arm's name before the labels existed - may stand
next to vendor_declared or engine_default rows, as the runners allow, and next to nothing
else; any other word that is read as this arm ("unpinned: ...") is a setting of its own, and a
model that has it next to a label is refused. Every row is graded by the checker of its suite -
bench/v2/<suite>/checker.py, grade_one(test, response, row) - and by nothing else; this file
holds no grading rule. What it adds is written out below, and nowhere else.

WHICH ROWS ARE SCORED. The two instance sets of a suite (live and public) share their test ids,
so a row is scored only when it says it belongs to the set of the tests file: its
meta.tests_seed must be the seed entry of that file - for a live set "live-<12 hex digits>", a
fingerprint of the set's content, so rows of two live seasons are told apart as well (agentic:
its meta.instance must be the fingerprint of the test, and a meta.tests_seed it carries must be
the seed entry too). A row of another set is not scored, and neither is a row that holds an
answer and records no set at all; the model is then unranked and the exit code is 1. A
transport failure (ok_http false) holds no answer to any instance and stays a failed sample;
how many samples of a model hold no answer is said under "Notes" ("no_answer" in the JSON).

THE CELL. The rows of one (model, task) are scored by the cell rule of bench/scoring.py
(scored_rows; the copy in this file is compared with that module by selftest_aggregate_v2.py):
one row per sample index - its first usable row -, and the cell score p is the FRACTION of the
k samples that pass: an unbiased estimate of pass@1, never a best-of. A cell has NO score and
is an error - the model is then incomplete in that suite, unranked, and the exit code is 1 -
when it holds rows with a sample index next to rows without one; when a sample index is not a
whole number (1 and "1" would count as two samples); when one of its rows is DAMAGED, that is,
carries a token count that is not a whole number or is below zero, or a recorded budget that is
not a positive whole number (the suite checker's own damaged(): whether such a generation ran
into the suite's budget cannot be told - "64k" cannot be read, -1 or 0, an engine's "no limit",
is no budget the suite set, a number of 10**12 or more is no count of tokens, and a count of -5
is one no engine gave; the five checkers answer
for every value a JSON document can hold, and should a checker's damaged() ever raise on a row,
that row is one the checker cannot read and is damaged by that name); and, in the agentic
suite, when a scored run has NO VERDICT in the way that was asked for (the checker's
no_verdict(): with a replay, a run without final_files or with a truncated snapshot; with
--agentic-trust, a run without a recorded verdict), or when a scored run is flagged as cut by
the engine's context (meta.ctx_truncated_suspect; external audit of 2026-12-11, 1.4). Such a
cell is "not scored", never a failed sample. Since 2026-12-16 (the owner's decision) the flag
of a cut stands only if the request could have reached the window: a run of an engine that
reports the uncut count (llama.cpp), flagged for a prompt count far below the text sent, whose
largest prompt plus budget fits in the context the server was started with, is scored like any
other run and said in the model's flags (agentic_cut_counted). A test whose definition carries
"annulled" is not graded here, is in no count and no denominator, and is listed as annulled.

LIMITS (the owner's rule of 2026-12-09, applied in this table by the owner's decision of 2026-12-20).
An error is a concrete answer that is wrong in substance; a generation that the token budget cut
(the suite checker's stop kind "cap" or "length", LIMIT_KINDS) is not one. Such a sample is
generated again with the budget raised x2 - and, if that generation is cut too, x4; after that the
owner is asked, and x8 is made only for the samples the owner names (the decision of 2026-12-23, for the
first of them) - by bench_v2_raise.ps1 and raise_limits.py. The raised row carries meta.limit_raise (2, 4 or 8) and
the sample index of the sample it stands for; it is generated with budget_tokens x factor and a
context grown by the tokens added to the budget (raised_test), and it is asked about other limits,
its stop kind and its verdict against those numbers. In the cell, the rows generated under the
suite's own limits are picked by the cell rule above, unchanged; then a picked sample that was cut
by the budget is replaced by its first usable x2 row, and that one - if it was cut too - by its
first usable x4 row, and that one in the same way by its first usable x8 row. A raised row that takes no sample's place (its sample was not cut, the step
before it was not cut, or it holds no answer) is not scored and is said in the model's flags. A
sample cut by the budget that has not been raised yet stays a failed sample, and is said - in the
model's flags and in the column of unfinished generations - as the budget, not an error.
LOOPS (the owner's decision of 2026-12-22): a raised generation that was cut too and whose text ends
in a repetition (looped: of the 12-word runs in its last 24000 characters fewer than 35 in 100 are
distinct) did not lack a budget - it is the model's failure. It is a failed sample for good, is
counted and said as looped and not as the budget, and gets no x4. A sample cut under the suite's own
limits is raised once in any case, whatever its text looks like. A row
with a meta.limit_raise that is not 2, 4 or 8, and a raised row without a sample index make the
cell "not scored".
RAISED FROM THE FIRST DRAW (since 2027-01-01): a run may give every first draw the raised budget at once, so that a
cut draw need not be made twice. Such a row carries meta.limit_first (2 or 4) instead of meta.limit_raise; it is a
first draw like any other - picked by the cell rule, never a second chance - and is asked about other limits, its
stop kind and its verdict against the raised numbers. If it was cut all the same, the chain goes on with the next
factor above its own. How many samples were made so, and how many of them used more than the suite's own budget,
is said. A row with both marks, or with another number, makes the cell "not scored".
A CALL THE BUDGET CUT (since 2027-01-01). When the budget of an agentic run ends in the middle of a tool call, an
engine can answer HTTP 500 for the unfinished call, and the run is a failed call (ok_http false) instead of a cut one. It
is the budget all the same, if the generation that failed used up exactly what was left of it. That number is in the
engine's log and not in the row, so a person who has read it there puts it into the row: meta.budget_cut = {"generated",
"left", "source"}. cut_call believes the mark only if left is the run's budget minus the tokens of the row and generated is
the same number. Such a row is a sample the budget cut: raised like any other, said like any other. A failed call
without the mark stays a failed sample.
DRAWN AGAIN (the owner's rule of 2026-12-09, applied in this table by the owner's decision of 2026-12-28): a
generation that ended BY ITSELF in the middle of its reasoning (broke_off: the stop reason is "stop" and all
the row holds is the thinking channel) gave no answer. It is drawn again under the SAME limits, up to three
draws in all, the first one included; then the owner is asked. The row of a second or third draw carries
meta.redraw (2 or 3), the sample index of the sample it stands for and, when the generation that broke off was
a raised one, its meta.limit_raise. It takes the place of the draw before it only if that one broke off; whether
an answer is right is never looked at. A sample that has no answer yet stays a failed sample and is said.
A redraw that takes no place is not scored and is said; a mark other than 2 or 3, or a redraw without a
sample index, makes the cell "not scored".
THE AGENTIC SUITE (since 2026-12-23; until then a raised row there made its cell an error). A run has
one token budget for all its turns, and that is what is raised, with the context by the tokens
added and the stand-safety wall clock by the factor; the tool-call limit is part of the task and
stays as it is. The run says the instance of the task WITH the raised budget (meta.instance covers
the budget), so a raised run is asked which instance it is, its verdict and its context against the
raised test like everything else. The text of its last generation is not in the row (the answer
of a run cut in its reasoning is "no final message"); raise_limits.py merge takes its end from the
transcript into meta.limit_raise_last_turn, and looped reads it there.

THE SUITE. A model has a suite score - the mean of p over the tasks - only for a COMPLETE run of
the suite: every task that is not annulled attempted, every cell scored, the same k in every
cell. Anything less is shown as incomplete, with the mean over the cells that exist printed in
brackets and used for nothing. Next to the score: k, the median output tokens per task, the
median seconds per task (each the median over the tasks of the per-task median over the scored
samples that carry the number) and, for the agentic suite, the median number of tool calls.

THE SCORE.  I = sum over the suites of  K_s * (suite score).  The weights K_s of the headline
index (DEFAULT_WEIGHTS): coding 0.25, reasoning 0.25, text 0.20, longctx_code 0.15, agentic
0.15. They were FIXED ON 2026-12-08 (WEIGHTS_FIXED), before any row of Benchmark v2.0 existed,
at the recommendation of the fourth external review: at one fifth per suite the 12 tasks of
the two six-task suites carried 40% of I - one of them moved I by 1/30, one coding task by
1/150. With these weights the twelve carry 30%: a six-task task moves I by 1/40, a coding task
by 1/120. The weights are a CHOICE, not a finding. The index at EQUAL weights (one fifth each;
"I at equal weights" in the table, "I_equal" in the JSON) is printed next to I for information
and decides nothing: places, intervals, leagues and the two stages all use I. --weights
changes the weights of I, and the table says so; a table over fewer suites uses the weights of
its suites scaled to sum to 1. A model without a complete run of EVERY suite of the
table has no I, no place and no league - it is listed as unranked with the reason, never scored
as if its run were complete. The same holds for a model whose rows were generated under other
limits than the suite's, for one named with --unranked MODEL=REASON, and for one whose cells
hold fewer samples than stage one asks for (STAGE_ONE_K; --min-k changes the number, and the
table then says so). This program does not read bench/models_meta.json: an "unranked" entry of
its run_conditions (the registry of the published tables, keyed by their model names) has no
effect here - a model is taken out of the v2.0 ranking with --unranked.
"Other limits" (default_conditions, agentic_conditions): the row names another token budget
than the test's; the row says its limits were overridden; the row records a context
(meta.num_ctx) below the test's; agentic also: another tool-call limit, more tool calls used
than the test allows, a run that records neither a tool-call limit nor the calls it used, and a
warning of the wrapper about the context or a meta.model_num_ctx / meta.ctx_loaded below the
test's (external audit of 2026-12-11, 1.4) - which since 2026-12-14 (the owner's decision) is
other limits only when the run could have needed more than it had: its largest prompt plus its
budget against the context the engine reported for the loaded model (_agentic_context). A row
that names NO budget is held to the budget of its test by every suite checker (agentic
included: stop_kind(row, test)), so a run that spent it is an unfinished generation, a failed
sample, like any other. These counts are read as whole numbers
whether a row carries them as numbers or as text (whole). ONLY A POSITIVE WHOLE NUMBER IS A
BUDGET (named_budget), and a budget is read exactly as the checkers read it (budget_value: a
text counts when it is digits with an optional sign - "48000.0" or "1e3" as a text is not a
whole number, there and here). A recorded budget that is not one - "64k", or -1, 0, "-1", -1.0, an
engine's "no limit" - makes the row a damaged row for the five suite checkers, by one rule
they share since 2026-12-08 (fourth external review, 3.4: until then three of them took -1 for
the budget and two fell back to the budget of the test), and its cell an error (THE CELL)
before the question of other limits is asked: the model is incomplete in that suite and
unranked. Such a number is never compared with a token count as a cap, and nothing falls back
to the budget of the test for it - here as in the checkers. For a suite whose checker has no
damaged() (the published-table graders of --study) default_conditions holds the same line in
the checkers' words ("meta.num_predict -1 is not a positive budget"): other limits, the model
unranked. No runner writes such a row.

THE INTERVAL of I: a bootstrap stratified by suite that resamples TASKS. Each task carries its
own pass fraction p in {0, 1/k, ..., 1}; a replicate draws, inside every suite, as many tasks
as the suite has, with replacement, and recomputes I. The 95% interval is the 2.5% and 97.5%
percentile of BOOT_REPLICATES replicates (widened to contain I if a percentile ever fell on the
wrong side of it, and kept inside [0, 1]). It narrows as k grows, because the within-task part
of the spread of p shrinks; it never goes below the spread between tasks.
Two corrections since 2026-12-11 (external audit, 1.2; score_interval). (a) The deviations of
the tasks of a suite from the suite's mean are scaled by sqrt(n / (n - 1)) before they are
resampled (_inflated): the plain bootstrap of a mean of n values has (n - 1)/n of the unbiased
variance, 5/6 of it in a suite of six tasks. The paired differences below are resampled the same
way. (b) The variance of a suite's replicate means is never below the binomial variance of its
pass rate, pbar (1 - pbar) / (n k) with pbar = (passes + 1/2) / (n k + 1) (suite_floor): where
it would be, the suite's deviations are scaled up to it, and a suite in which every task has the
same p - all 1, say - draws its deviations from a normal distribution of that variance. Until
then a model that passed every sample of every task had the interval [1, 1], and near the
ceiling the interval covered the pass rate of the task population in as few as 58% of simulated
runs. On a grid of 17 simulated task populations (1000 runs each, k = 3, the sizes and weights of
the headline table; measured on 2026-12-11 with score_interval itself, before and after) the
interval now covers it in about 90% to 100% of runs, against 58% to 100% before; the lowest
figures, 91.0% and 91.7%, are populations in which 90% or 80% of the tasks are always solved and
the others have a chance of 0.3 - a suite of six tasks then often holds none of the others, and
no interval built from the tasks one has can see them. A known limit (the figures carry about a
point of noise: 200 runs of the first gave 89.5%).

THE LEAGUE (rewritten on 2026-12-11 after an external audit, 1.1; assign_leagues). The leaders of
league 1 are the ranked models with the highest I - all of them when two or more have the same I,
so that no name decides. For every other ranked model the PAIRED difference to each leader is
computed over the tasks both have: d = p_leader - p_model per task, weighted like I, with a 95%
interval by the same stratified bootstrap over tasks, and with the p-value of a two-sided
sign-flip permutation test on d. The comparison least in favour of a separation stands for the
model (the largest p). The p-values of the round are ADJUSTED BY HOLM over the comparisons made
with the leader(s) (holm_adjusted: the smallest of m is multiplied by m, the next by m - 1, and
so on, made non-decreasing). A MODEL IS SEPARATED FROM THE LEADERS ONLY WHEN BOTH HOLD: the
interval excludes 0 against every leader, AND the adjusted p < 0.05 (1 - LEVEL). Never on the
interval alone, never on p alone, and a p-value that is missing separates nobody. League 1 is
the leaders, every model not separated from them, and every model whose I is not below the
lowest I among those (it REACHES DOWN: a model separated on its own stays in the league when a
model with a lower I is not separated, and its row says so). League 2 is built the same way from
the models outside league 1, and so on. Two separate intervals are never compared with one
another, and no model of a lower league has a higher I than a model of a higher league.
Why it changed. With one leader, raw p-values and no reaching down, (1) a model with a lower I
could stand in league 1 above a model with a higher I in league 2 - separation from the leader
is not transitive; (2) the name of one of two models with the same I picked the leader, and with
it the league of a third model; (3) a pool of models that do not differ at all was split into
two or more leagues in 62% of simulated pools of 10 models and 93% of pools of 20, because each
of M - 1 comparisons was made at 5% on its own and the leader is the luckiest of the pool. With
Holm the chance that ANY of the comparisons of a round separates models that do not differ is
at most 5% for comparisons fixed in advance. A known limit remains: the leader is chosen by the
same data, which the adjustment does not cover. Pools of equal models (92 tasks, k = 3, every
task's chance drawn uniformly, 1000 replicates) are still split in 8% of pools of 5 models, 12% of
10 and 18% of 15 and of 20 - against 27%, 62%, 83% and 93% under the old rule (200 to 400 pools
each, measured on 2026-12-11; a second run, 100 pools at 500 replicates, found 17% for 10 and for
15; the selftest repeats a small version, part_audit_1211_league). The error is REDUCED, NOT
REMOVED: three to four times the 5% of comparisons fixed in advance. Exact control of it asks for
another procedure (a step-down max-T over permutations of the models inside a task, or a model
confidence set); it is not used, and whether to adopt one is an open decision.
Why both (fourth external review, 3.3). The percentile interval is too narrow when few tasks
differ: four tasks that each differ in the same direction put it off 0 - a resample misses all
four with a chance of about e^-4 = 1.8%, below the 2.5% of the tail - where the sign-flip test
gives p = 2/2^4 = 0.125; five such tasks give p = 0.0625. Read alone, the interval would
separate both. The test alone is not the rule either: the interval is what the table prints,
and a model whose printed interval includes 0 stays with its leader. (History: the test was a
second condition until 2026-12-07, was dropped that day on a reading of the third review, and
is a condition again since 2026-12-08.)
The p-value is EXACT whenever it can be computed: every sign pattern is counted, up to
SIGNFLIP_EXACT_MAX tasks that differ by splitting them in two halves, and beyond that when the
differences are whole multiples of one unit (they are for pass fractions and decimal weights:
signflip_p, "on a grid"). Only where neither works is it a Monte-Carlo estimate - SIGNFLIP_DRAWS
random sign patterns from the seeded generator below - and the table then says "Monte-Carlo"
next to the number.

TWO STAGES (third external review, question 7a). Stage one: every model takes k = 3
(STAGE_ONE_K). Stage two: every ranked model with I >= I_leader - 0.05 (STAGE_TWO_MARGIN), and
since 2026-12-11 every model of league 1 (external audit, 1.1: a model the data cannot tell from
the leader stayed at k = 3 below the margin while a model of league 2 inside it was given k = 5),
whose cells hold fewer than 5 samples (STAGE_TWO_K) is listed as "needs k = 5" - all of them, by
this rule; nobody picks. k is read from the suites that are part of I (weight above 0) - a suite
with weight 0 decides nothing here, and rows of such a suite generated under other limits are
said in the flags and unrank nobody (external audit of 2026-12-11, 1.5). Models with different
k are compared on pass fractions only: every number
above is computed from p, never from a count of passes, and k is printed next to each model.

DETERMINISTIC. The resampling is seeded: seed RESAMPLING_SEED, combined with the names of the
model(s) and the suites in question, so a model's interval does not depend on which other
models are in the files. Only random.random() is used. The same input gives the same files.

AGENTIC. Its checker REPLAYS the hidden tests on the files a run left behind, which executes
code a model wrote. Say where: --agentic-isolation docker, or --agentic-isolation none
--accept-no-isolation "<who accepted and why>", or --agentic-trust (the verdict the harness
recorded, nothing executed). Without one of them an agentic file is refused.

--cache FILE keeps verdicts between runs. A verdict is reused only for the same row, graded by
the same code (every source file loaded from the benchmark folder, the tests files, the
interpreter's version) in the same way: for the agentic suite the way - recorded verdicts, a
replay without isolation, a replay in which image - is part of the key, so a table built with
--agentic-isolation never shows verdicts an earlier --agentic-trust run stored.

--study. The only multi-sample rows that exist today are those of the sampling study of
2026-12-05 (results_study_new.jsonl, results_study_reason3.jsonl, results_study_text.jsonl: two
models, k = 3, two sampling arms in one file). --study reads them with the PUBLISHED-TABLE
graders (grader.py, grader_reason.py, grader_text.py), treats every arm as a model and prints,
for each model, the paired difference between its arms. Those are other tasks than Benchmark
v2.0 - its three task sets are weighted equally, because the headline weights are defined for
the five suites of Benchmark v2.0 and not for them; the mode exists to run this program on
real rows.

OUTPUT. The table as markdown on stdout, and v2_table.json / v2_table.md in --out-dir (default:
the folder of the results files; --no-write writes nothing). A table built with --suites over
fewer than the five suites says which were left out: a NOTE line under the formula of I, and
"suites_left_out" in the JSON. --study only prints, unless
--out-dir is given: then it writes v2_aggregate_study.json / .md there. Exit code 0; 1 when
something could not be scored (a cell that cannot be scored, rows that cannot be matched to the
instance set); 2 for a usage error, a suite that cannot be loaded, a results file that holds
two sampling arms or two sampler settings of one model, a checker that raised while grading,
or a row whose token count is too large to compute with (too_large: a message, no traceback).
"""
import argparse
import bisect
import fractions
import hashlib
import importlib.util
import json
import math
import os
import random
import re
import statistics
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.environ.get("LLM_BENCH_DIR") or os.path.normpath(os.path.join(HERE, ".."))

SUITE_ORDER = ("coding", "reasoning", "text", "longctx_code", "agentic")
# The weights of the headline index I. Fixed on WEIGHTS_FIXED, before any row of Benchmark v2.0
# existed (fourth external review, 3.6: twelve tasks must not carry 40% of the index).
DEFAULT_WEIGHTS = {"coding": 0.25, "reasoning": 0.25, "text": 0.20, "longctx_code": 0.15, "agentic": 0.15}
WEIGHTS_FIXED = "2026-12-08"
STAGE_ONE_K = 3                 # every model
STAGE_TWO_K = 5                 # every model within STAGE_TWO_MARGIN of the leader after stage one
STAGE_TWO_MARGIN = 0.05
LEVEL = 0.95
P_BELOW = round(1.0 - LEVEL, 12)    # 0.05: the sign-flip p-value must be below this for a separation
BOOT_REPLICATES = 10000
RESAMPLING_SEED = 20261207
SIGNFLIP_EXACT_MAX = 30         # tasks that differ: up to here every sign pattern is counted by halves
SIGNFLIP_DRAWS = 20000          # Monte-Carlo sign patterns, where no exact count is possible
SIGNFLIP_GRID_DENOMINATOR = 10 ** 6     # a difference is read as a fraction with a denominator up to this
SIGNFLIP_GRID_BITS = 2 ** 28    # the exact count on a grid is made while its counting number fits this many bits
UNPINNED_WORDS = ("unpinned", "vendor", "vendor_declared", "engine_default", "vendor_card")
# The LABELS of that arm: what a row says applied. One model has ONE of them in a results file.
UNPINNED_LABELS = ("vendor_declared", "engine_default", "vendor_card")
CARD_LABEL = "vendor_card"      # the values of the author's model card were SENT with every request
# What a row of that arm said before the labels existed (until 2026-12-06): these two words EXACTLY, as
# repro_meta.ps1 has them (Get-BenchLabelCheck, $old). Rows that say one of them were written without
# sampler fields and may stand next to rows of one of the two labels that send none - and next to
# nothing else. Any other spelling of the arm ("unpinned: ...") is a setting of its own.
OLD_ARM_WORDS = ("vendor", "unpinned")
NO_FIELD_LABELS = ("vendor_declared", "engine_default")
# the sampler values a row records under meta.sampler_<name> (repro_meta.ps1, BenchSamplerDeclKeys)
SAMPLER_NAMES = ("temperature", "top_p", "top_k", "min_p", "repeat_penalty", "presence_penalty", "frequency_penalty")
NO_ANSWER = "no answer (transport failure or empty response)"
BROKE_OFF = "no answer (the generation ended by itself in the middle of the reasoning)"
CUT_CALL = "no answer (the token budget ended in the middle of a tool call, and the engine answered with an error)"
REASON_MAX = 300
# THE OWNER'S RULE ON LIMITS (2026-12-09; in this table since 2026-12-20, the owner's decision of that day):
# a generation the token budget cut is no error. Its sample is generated again with the budget raised
# x2, then - if that one is cut too - x4 (then the owner is asked: x8 only for the samples the owner names,
# first on 2026-12-23; raise_limits.py plan asks for that word), and the raised generation is scored in
# its place (score_suite, "LIMITS" in the head of this file).
LIMIT_KINDS = ("cap", "length")     # stop kinds of the suite checkers that mean "the token budget cut it"
RAISE_FACTORS = (2, 4, 8)           # the steps of the rule, in order
OWNER_FACTORS = (8,)                # the steps that are made only for samples the owner has named
RAISE_KEY = "limit_raise"           # meta key of a raised row: its factor
FIRST_KEY = "limit_first"           # meta key of a first draw made with a raised budget at once: the factor
FIRST_FACTORS = (2, 4)              # x8 is made only for samples the owner has named, never for a whole run
CUT_CALL_KEY = "budget_cut"         # meta key of a failed call whose generation the budget cut: {"generated", "left", "source"}
LAST_TURN_KEY = "limit_raise_last_turn"   # meta key of a raised agentic row: the end of its last generation (looped)
LIMIT_DECISION = "2026-12-20"       # the owner's decision to apply the rule in this table
REDRAW_KEY = "redraw"               # meta key of a generation drawn again under the same limits: the number of the draw
REDRAW_DRAWS = (2, 3)               # three draws in all (the owner's answer 4 of 2026-12-09); then the owner is asked
REDRAW_DECISION = "2026-12-28"      # the owner's decision to apply it in this table
# A LOOP IS THE MODEL'S FAILURE (the owner's decision of 2026-12-22): a raised generation that was cut too and
# ends in a repetition is no lack of budget. Measured on the 55 generations of the x2 pass that were cut again:
# the 32 that repeat themselves have a share of 0.001 to 0.274, the 23 that are merely long one of 0.462 to 1.
LOOP_DECISION = "2026-12-22"
LOOP_TAIL = 24000                   # characters at the end of the text that are looked at
LOOP_RUN = 12                       # words in a run
LOOP_MIN_RUNS = 50                  # fewer runs than this say nothing: no loop
LOOP_SHARE = 0.35                   # below this share of distinct runs the text is a repetition


def clip_middle(text, limit=REASON_MAX):
    """`text` in at most `limit` characters with its beginning AND its end: what a damaged row
    carries (a number of 400 digits) stands in the middle of the checker's sentence, and a cut
    at the end would remove what is wrong with it ("... is not a whole number")."""
    text = str(text)
    if len(text) <= limit:
        return text
    tail = limit // 3
    return "%s ... %s" % (text[:limit - tail - 5], text[-tail:])


class InputError(Exception):
    """The input cannot be scored as given (exit code 2)."""


class MixedCell(ValueError):
    """A cell holds rows WITH a sample index next to rows WITHOUT one: it has no score."""


# =============================================================================================
# rows
# =============================================================================================
def read_rows(path):
    """Every row of a results file, in file order. A line that is not JSON stops everything: a
    row left out could raise a cell's score. So does a row whose meta is there and is neither
    null nor an object: meta is where a row records its budget, its sampling and whether it is a
    retry, and the checkers of reasoning and text would grade such a row as if it recorded none
    (the coding and long-context checkers raise UnreadableRow for it, the agentic checker scores
    nothing). Until the integration of the fixes of the external audit (2026-12-12, note of 4.3.a)
    it was read here with an empty meta; no stored v2.0 row has the form."""
    rows = []
    try:
        with open(path, encoding="utf-8-sig") as f:
            for n, line in enumerate(f, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except ValueError as e:
                    raise InputError("%s: line %d is not JSON (%s) - nothing was scored" % (path, n, e))
                if not isinstance(row, dict):
                    raise InputError("%s: line %d is not a JSON object - nothing was scored" % (path, n))
                if row.get("meta") is not None and not isinstance(row.get("meta"), dict):
                    raise InputError("%s: line %d has a meta that is not an object (%s) - nothing was scored"
                                     % (path, n, type(row.get("meta")).__name__))
                rows.append(row)
    except UnicodeDecodeError as e:
        raise InputError("%s is not UTF-8 text (%s) - nothing was scored" % (path, e))
    return rows


def _meta(row):
    m = row.get("meta") if isinstance(row, dict) else None
    return m if isinstance(m, dict) else {}


def row_label(row):
    """What the row says about sampling, in lower case: its "sampling" field, else
    meta.sampling_label, else meta.sampling, else "" - the order of stored_label, without its
    default. Until 2026-12-11 meta.sampling_label was not read here (external audit, 1.6): a row
    with only meta.sampling_label "vendor_declared" was filed under the protocol arm while
    stored_label read it as a label of the no-sampler arm, and a row with meta.sampling "vendor"
    and meta.sampling_label "vendor_card" printed "vendor" in the column of the labels. No runner
    writes either row (the agentic harness always writes meta.sampling); arm_of(row_label(row))
    and arm_of(stored_label(row)) now name one arm for every row."""
    meta = _meta(row)
    for v in (row.get("sampling"), meta.get("sampling_label"), meta.get("sampling")):
        word = str(v).strip().lower() if v else ""
        if word:
            return word
    return ""


def arm_of(label):
    """The sampling arm a label stands for (the reading of repro_meta.ps1 Get-BenchArm; the
    selftest compares the list of words with that file): nothing or "protocol" is the protocol
    arm (temperature 0.2 sent); unpinned, vendor, vendor_declared, engine_default and
    vendor_card are the one arm in which the benchmark pins no sampler setting - the labels say
    what applied (the package's values, the engine's defaults, or the values of the author's
    model card, which bench/vendor_cards.json holds and the runner then sends); any other word
    is itself."""
    word = (label or "").strip().lower()
    if not word or word == "protocol":
        return "protocol"
    if word in UNPINNED_WORDS or word.startswith("unpinned:"):
        return "unpinned"
    return word


def row_arm(row):
    return arm_of(row_label(row))


def stored_label(row):
    """The LABEL a stored row carries, in lower case (the reading of repro_meta.ps1
    Get-BenchStoredLabel): its "sampling" field; else meta.sampling_label (an agentic row - the
    wrapper hands the label over under that name always, while meta.sampling of such a row is the
    label only with a harness that reads it as its no-sampler arm); else meta.sampling; else
    "protocol"."""
    meta = _meta(row)
    for v in (row.get("sampling"), meta.get("sampling_label"), meta.get("sampling")):
        word = str(v).strip().lower() if v else ""
        if word:
            return word
    return "protocol"


def card_values(row):
    """The card values a vendor_card row says were SENT: "temperature 0.7, top_p 0.8" from its
    meta.sampler_<name> whose meta.sampler_<name>_source is "card" (repro_meta.ps1,
    Get-BenchStoredCard), every number in one spelling - 0.60, "0.6" and 0.6 are one value (the
    agentic harness stores what it is handed as text). "" for a row that names none."""
    meta, out = _meta(row), []
    for name in SAMPLER_NAMES:
        if str(meta.get("sampler_%s_source" % name) or "").strip().lower() != "card":
            continue
        v = meta.get("sampler_" + name)
        try:
            v = repr(float(v)) if not isinstance(v, bool) else str(v)
        except (TypeError, ValueError):
            v = str(v).strip()
        out.append("%s %s" % (name, v))
    return ", ".join(out)


def sampler_settings(rows, arm=None):
    """{(model, arm): {setting: rows}} for every model that has rows under MORE THAN ONE sampler
    setting inside one sampling arm of these rows; empty when there is none. arm: look only at
    the rows of this arm (what --arm scores).

    The labels of the unpinned arm share a results file, and that is right between models: one
    package declares a temperature, another declares nothing. Within one model it is not: the
    samples of a cell are pooled into one pass fraction, so every row a model has in a file must
    have been generated under one setting. The rule is the runners' (repro_meta.ps1,
    Get-BenchLabelCheck, MIXED_LABELS): one label per model, and vendor_card rows generated with
    the same card values; a row that says "vendor" or "unpinned" - these two words exactly
    (OLD_ARM_WORDS: the arm's name until 2026-12-06, written without sampler fields) - may stand
    next to vendor_declared or engine_default rows and next to nothing else: not next to
    vendor_card rows, whose requests carried values, and not next to any other word that
    arm_of reads as this arm ("unpinned: vendor_declared or ..." - what a dry run prints where
    a run writes the label), which is a setting of its own here as it is for the runners."""
    seen, old_names = {}, set()
    for row in rows:
        model, a = row.get("model"), row_arm(row)
        if not isinstance(model, str) or (arm is not None and a != arm):
            continue
        label = stored_label(row)
        if a == "unpinned" and label == CARD_LABEL:
            setting = "%s [%s]" % (CARD_LABEL, card_values(row) or "no value with the source 'card'")
        elif a == "unpinned" and label in OLD_ARM_WORDS:
            setting = "'%s' (the arm's name before the labels existed)" % label
            old_names.add(setting)
        else:
            setting = label
        per = seen.setdefault((model, a), {})
        per[setting] = per.get(setting, 0) + 1
    mixed = {}
    for key, per in seen.items():
        named = [s for s in per if s not in old_names]
        if len(named) > 1 or (len(named) < len(per) and any(s not in NO_FIELD_LABELS for s in named)):
            mixed[key] = per
    return mixed


def whole(v):
    """v read as a whole number: an integer, a float without a fraction, or a text that spells
    either ("70000", "70000.0"). None for everything else - a boolean, nothing, "64k", 1.5. A
    count that a row carries as a text or as a float is still that count; the guards below must
    not be passed by a change of type.
    This reading is WIDER than the one the suite checkers give a recorded token budget (their
    damaged() takes a text only when it is digits with an optional sign: "70000.0", "1e3" and
    "1_000" are "not a whole number" there), and it stays wider on purpose: it reads tool-call
    limits, calls used and token counts, where a text it could not read would count as "not
    recorded" and pass a guard ("25.0" calls under a limit of 20). A recorded BUDGET is not read
    with it: named_budget uses budget_value, the checkers' own reading."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    if isinstance(v, str):
        try:
            return int(v.strip())
        except ValueError:
            try:
                v = float(v.strip())
            except ValueError:
                return None
    if isinstance(v, float):
        return int(v) if math.isfinite(v) and v == int(v) else None
    return None


BUDGET_KEYS = ("num_predict", "n_predict", "max_tokens")
# The checkers' reading of text, and their bound: the digits 0-9, at most 12 of them, with an
# optional sign and blanks around them; a number of 10**12 or more, in either direction, is no
# count of tokens (COUNT_LIMIT in the five checkers).
_BUDGET_TEXT = re.compile(r"\s*[-+]?\d{1,12}\s*", re.ASCII)
COUNT_LIMIT = 10 ** 12


def budget_value(v):
    """A recorded token budget read as a whole number THE WAY THE FIVE SUITE CHECKERS READ IT (the
    `whole` inside their damaged(row)): an integer; a float without a fraction; a text of the
    digits 0-9 with an optional sign and blanks around it ("48000", " 48000 ", "-1") - each below
    COUNT_LIMIT (10**12) in magnitude. None for everything else - a boolean, "48,000", "64k",
    48000.5, a list, a number of 10**12 or more (10**400, 1e300, text of 13 digits), and also the
    texts "48000.0", "1e3" and "1_000", which whole() would read as numbers: for a budget the
    checkers call them "not a whole number", and this program says the same sentence about the
    same row. Answers for every value a JSON document can hold and raises on none."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v if abs(v) < COUNT_LIMIT else None
    if isinstance(v, float):
        return int(v) if v == v and abs(v) < COUNT_LIMIT and v == int(v) else None
    if isinstance(v, str) and _BUDGET_TEXT.fullmatch(v) is not None:
        return int(v)
    return None


def named_budget(row):
    """(the token budget the row says it was generated under, what is wrong with a budget it
    names). (None, None): the row names no budget. ONLY A POSITIVE WHOLE NUMBER IS A BUDGET - the
    rule of damaged(row) in the five suite checkers, read as they read it (budget_value). The
    three keys the checkers read are looked at in their order, all of them: the first value that
    is there and is not a positive whole number makes the second item, in the checkers' own
    words - "meta.num_predict -1 is not a positive budget" for a whole number below 1 (-1, 0,
    "-1", -1.0: an engine's "no limit"), "meta.num_predict '64k' is not a whole number" for
    anything else - and the row then has NO budget: such a value is never handed on to be
    compared with a token count, and nothing falls back to another key or to the budget of the
    test."""
    meta, found = _meta(row), None
    for key in BUDGET_KEYS:
        v = meta.get(key)
        if v is None:
            continue
        n = budget_value(v)
        if n is None:
            return None, "meta.%s %r is not a whole number" % (key, v)
        if n <= 0:
            return None, "meta.%s %r is not a positive budget" % (key, v)
        if found is None:
            found = n
    return found, None


def row_budget(row):
    """The token budget a row says it was generated under - a positive whole number - or None
    (the row names none, or names something that is no budget: named_budget)."""
    return named_budget(row)[0]


def _number(v):
    """A positive number, or None."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return v if v > 0 else None


def _count(v):
    """A positive whole number (see whole), or None."""
    n = whole(v)
    return n if n is not None and n > 0 else None


# ---- the cell rule of bench/scoring.py, written out (is_retry, is_usable, scored_rows) -----------
def is_retry(row):
    return str(row.get("tier") or "").endswith("_big") or bool(_meta(row).get("retrunc"))


def is_usable(row):
    """The row holds a model answer (not a transport failure of the stand)."""
    resp = row.get("response")
    return row.get("ok_http") is not False and isinstance(resp, str) and bool(resp.strip()) and not resp.startswith("ERROR:")


def raise_factor(row):
    """(the factor a row's limits were raised by, what is wrong with the mark). (None, None): a row
    generated under the suite's own limits - it carries no meta.limit_raise. A raised row says
    meta.limit_raise = 2, 4 or 8 (RAISE_FACTORS; a whole number, as text or as a number); anything
    else under that key is no factor, and the cell is not scored (score_suite)."""
    meta = _meta(row)
    if RAISE_KEY not in meta:
        return None, None
    v = meta.get(RAISE_KEY)
    n = whole(v)
    if n in RAISE_FACTORS:
        return n, None
    return None, "meta.%s %r is not one of %s" % (RAISE_KEY, v, ", ".join(map(str, RAISE_FACTORS)))


def cut_call(row):
    """A failed call (ok_http false) that the run's token budget cut in the middle of a tool call ("A CALL THE BUDGET
    CUT" in the head of this file): the row carries meta.budget_cut, and its numbers agree with the row."""
    mark = _meta(row).get(CUT_CALL_KEY)
    if row.get("ok_http") is not False or not isinstance(mark, dict):
        return False
    made, left, used, budget = whole(mark.get("generated")), whole(mark.get("left")), whole(row.get("eval_count")), row_budget(row)
    return None not in (made, left, used, budget) and made == left == budget - used and left > 0 and bool(mark.get("source"))


def budget_ended(suite, test, row):
    """Whether the token budget ended the generation of this row, as an answer that was cut or as a call that was."""
    return (is_usable(row) and suite.stop_kind(test, row) in LIMIT_KINDS) or cut_call(row)


def first_factor(row):
    """(the factor the budget of a first draw was raised by at once, what is wrong with the mark); (None, None) for
    a row without meta.limit_first. A first draw with the mark is no raised row: it takes nobody's place."""
    meta = _meta(row)
    if FIRST_KEY not in meta:
        return None, None
    if RAISE_KEY in meta:
        return None, "a row carries meta.%s and meta.%s" % (FIRST_KEY, RAISE_KEY)
    n = whole(meta.get(FIRST_KEY))
    if n in FIRST_FACTORS:
        return n, None
    return None, "meta.%s %r is not one of %s" % (FIRST_KEY, meta.get(FIRST_KEY), ", ".join(map(str, FIRST_FACTORS)))


def broke_off(row):
    """The generation ended by itself and gave no answer: its stop reason is "stop" and everything the row holds
    is the thinking channel (meta.answer_field, written by the runner when the answer was empty)."""
    meta = _meta(row)
    return is_usable(row) and meta.get("answer_field") == "thinking" and (meta.get("done_reason") or row.get("done_reason")) == "stop"


def redraw_of(row):
    """(the number of the draw, what is wrong with the mark); (None, None) for a first draw."""
    meta = _meta(row)
    if REDRAW_KEY not in meta:
        return None, None
    n = whole(meta.get(REDRAW_KEY))
    if n in REDRAW_DRAWS:
        return n, None
    return None, "meta.%s %r is not one of %s" % (REDRAW_KEY, meta.get(REDRAW_KEY), ", ".join(map(str, REDRAW_DRAWS)))


def settled(row, factor, redraws, used):
    """The generation that counts for a sample at one factor of the limits: `row`, or - as long as it broke off -
    the next draw of the same sample at the same factor (the first usable one, file order)."""
    for draw in REDRAW_DRAWS:
        if not broke_off(row):
            break
        step = [r for r in redraws if r.get("sample") == row.get("sample") and redraw_of(r)[0] == draw
                and raise_factor(r)[0] == factor and is_usable(r)]
        if not step:
            break
        row = step[0]
        used.add(id(row))
    return row


def looped(row):
    """The generation ends in a repetition: of the runs of LOOP_RUN words in the last LOOP_TAIL characters of
    its text, fewer than LOOP_SHARE are distinct. Asked only about a raised generation the budget cut
    (score_suite): an answer that finished is graded, however much of it repeats. The text of an agentic
    run is the end of its last generation as raise_limits.py merge took it from the transcript
    (meta.limit_raise_last_turn); every other row holds the text itself."""
    text = _meta(row).get(LAST_TURN_KEY)
    if not isinstance(text, str):
        text = row.get("response")
    words = text[-LOOP_TAIL:].split() if isinstance(text, str) else []
    runs = len(words) - LOOP_RUN + 1
    if runs < LOOP_MIN_RUNS:
        return False
    return len(set(tuple(words[i:i + LOOP_RUN]) for i in range(runs))) / runs < LOOP_SHARE


def raised_test(test, factor):
    """The test as a generation raised by `factor` was run: budget_tokens times the factor, and the
    context grown by the tokens added to the budget (num_ctx + budget_tokens x (factor - 1)), so the
    prompt and the larger answer fit as they did at the suite's own numbers. bench_v2_raise.ps1
    sends exactly these numbers and records them in the row (meta.num_predict, meta.num_ctx); the
    question of other limits (default_conditions) and the suite checker's stop_kind and grade_one are
    asked against them. A factor of None or 1 is the test itself."""
    if not factor or factor == 1:
        return test
    b, c = _count(test.get("budget_tokens")), _count(test.get("num_ctx"))
    t = dict(test)
    if b:
        t["budget_tokens"] = b * factor
        if c:
            t["num_ctx"] = c + b * (factor - 1)
    return t


def scored_rows(rows):
    """The rows that make the cell's score, in sample order. Sampled cell: one row per sample
    index, its first usable row (else its first row: an attempted sample without an answer is a
    failed sample). Otherwise the first usable row (else the first row). Raises MixedCell."""
    base = [r for r in rows if not is_retry(r)]
    if not base:
        return []
    with_idx = [r for r in base if r.get("sample") is not None]
    if with_idx and len(with_idx) < len(base):
        raise MixedCell("rows with a sample index next to rows without one; a results file is either one "
                        "generation per cell or sampled throughout")
    if with_idx:
        order, first, good = [], {}, {}
        for r in with_idx:
            k = r.get("sample")
            if k not in first:
                first[k] = r
                order.append(k)
            if k not in good and is_usable(r):
                good[k] = r
        return [good.get(k, first[k]) for k in order]
    usable = [r for r in base if is_usable(r)]
    return [usable[0]] if usable else [base[0]]


# =============================================================================================
# suites
# =============================================================================================
class Suite(object):
    """One suite as this program needs it. `tests` is the list of test definitions in file
    order; `grade(test, row) -> (ok, reason)` and `stop_kind(test, row) -> None | "cap" |
    "length" | "aborted" | ...` are the suite checker's own functions behind one signature.
    Two more of the checker's own answers make a cell an ERROR instead of a score:
    `damaged(row) -> None | what is wrong` (a token count that is not a whole number or is below
    zero, a recorded budget that is not a positive whole number; asked of every row of a cell) and
    `unscored(test, row) -> None | why` (the row has no
    verdict in the way that was asked for - the agentic checker's no_verdict; asked of the rows
    that would be scored). `ctx_below(test, row) -> None | {"ctx", "want", "peak", "budget"}`
    (agentic: agentic_ctx_below) is asked of a scored row that is not under other limits: a
    context below the suite's that could not have bound the run, which the flags say."""

    def __init__(self, name, tests, grade, stop_kind=None, header=None, view=None, foreign=None,
                 conditions=None, source="", tests_file="", grading=None, damaged=None, unscored=None,
                 ctx_below=None, instance_id=None):
        self.name = name
        self.tests = list(tests)
        self.by_id = {t["id"]: t for t in self.tests}
        self.grade = grade
        self.stop_kind = stop_kind or (lambda test, row: None)
        self.header = dict(header or {})
        self.view = view or (lambda row: row)
        self.foreign = foreign or (lambda test, row: None)
        self.conditions = conditions or default_conditions
        self.damaged = damaged or (lambda row: None)
        self.unscored = unscored or (lambda test, row: None)
        self.ctx_below = ctx_below or first_fits
        self.instance_id = instance_id      # the fingerprint of a test, where the suite's rows carry one (agentic)
        self.source = source                # which checker grades, for the printout
        # HOW the checker grades, as far as it changes a verdict: part of the key of a cached
        # verdict (VerdictCache). The agentic checker gives one row another verdict when it
        # replays the hidden tests than when it takes the verdict the harness recorded.
        self.grading = source if grading is None else grading
        # the tests file(s) the definitions were read from - one path, or several (the study's coding
        # set is two files); every one of them is part of the fingerprint of a cached verdict
        self.tests_file = tests_file
        self.tests_files = tuple(f for f in ((tests_file,) if isinstance(tests_file, str) else tuple(tests_file or ())) if f)
        self.annulled = {t["id"]: t["annulled"] for t in self.tests if t.get("annulled")}
        self.ids = [t["id"] for t in self.tests if not t.get("annulled")]


def first_fits(test, row):
    """For a single-turn first draw made with the raised budget at once (meta.limit_first) whose context is below
    the one a raised row would have had: {"ctx", "want", "peak", "budget"} when prompt and whole budget fitted in it
    all the same, so that it could not have bound the generation (the owner's decision of 2026-12-14, as
    _agentic_context applies it to a run), else None. Any other row: None - the question is not asked."""
    meta = _meta(row)
    if first_factor(row)[0] is None or "instance" in meta:
        return None
    want, have = _count(test.get("num_ctx")), _count(meta.get("num_ctx"))
    prompt, budget = _count(meta.get("prompt_tokens")), row_budget(row)
    if not (want and have and prompt and budget) or have >= want or prompt + budget > have:
        return None
    return {"ctx": have, "want": want, "peak": prompt, "budget": budget}


def default_conditions(test, row):
    """What makes a row a row generated under OTHER limits than the suite's, or None. A recorded
    budget that is not a positive whole number ("64k"; -1 or 0, an engine's "no limit") is not
    the suite's budget either: the answer is then the sentence of the suite checkers' damaged()
    ("meta.num_predict -1 is not a positive budget"). With one of the five suites of bench/v2
    this line is never reached for such a row - its checker's damaged() makes the cell an error
    first (score_suite); it is here for a suite whose checker has no damaged().
    A row that records a context (meta.num_ctx) SMALLER than its test's num_ctx was generated
    under other limits too: prompt and answer may not have fitted (external audit of 2026-12-11,
    1.4). The single-turn runners copy the test's num_ctx into every row (every v2.0 row on the
    workstation did, on 2026-12-11), so the line holds against rows made in some other way; a larger context
    is not a limit the answer ran into and is not looked at here."""
    have, wrong = named_budget(row)
    if wrong is not None:
        return wrong
    want = _count(test.get("budget_tokens"))
    if have and want and have != want:
        return "token budget %d, the suite's is %d" % (have, want)
    ctx_want, ctx_have = _count(test.get("num_ctx")), _meta(row).get("num_ctx")
    if ctx_want and ctx_have is not None:
        n = whole(ctx_have)
        if n is None:
            return "a context that cannot be read (meta.num_ctx %r)" % (ctx_have,)
        if n < ctx_want and not first_fits(test, row):
            return "context %d, the suite's is %d" % (n, ctx_want)
    over = _meta(row).get("limits_overridden")
    if over:
        return "limits overridden: %s" % (", ".join(map(str, over)) if isinstance(over, (list, tuple)) else over)
    return None


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


NOT_RECORDED = "instance set not recorded"
ANOTHER_SET = "generated from another instance set"


def _tests_seed_check(doc):
    """-> foreign(test, row): why the row cannot be matched to the instance set of this tests
    file, or None. The runners copy the seed entry of the tests file they read into
    meta.tests_seed - the public seed, or "live-<12 hex digits>", a fingerprint of the content
    of a live set. The two instance sets of a suite share their test ids, so a row is scored
    only when it SAYS it belongs to this set: another entry is another set, and a row that holds
    an answer and carries no entry at all could be of either. (A transport failure holds no
    answer to any instance; without an entry it stays what it is, a failed sample.)"""
    want = doc.get("seed")

    def foreign(test, row):
        have = _meta(row).get("tests_seed")
        if have is None:
            if row.get("ok_http") is False:
                return None
            return "%s: the row carries no meta.tests_seed (the tests file says %s)" % (NOT_RECORDED, want)
        if str(have) != str(want):
            return "%s: tests_seed %s (the tests file says %s)" % (ANOTHER_SET, have, want)
        return None
    return foreign


def load_v2_suite(name, tests_file=None, public=False, agentic=None):
    """The suite `name` of bench/v2 with its own checker. tests_file: default tests.json (the
    live set), or tests_public.json with public=True. agentic: {"mode": "trust" | "docker" |
    "none", "accepted_by": text, "image": name} - how the agentic checker may grade."""
    folder = os.path.join(HERE, name)
    path = tests_file or os.path.join(folder, "tests_public.json" if public else "tests.json")
    if not os.path.isfile(path):
        raise InputError("suite %s: the tests file %s is not there" % (name, path))
    try:
        mod = _load_module("v2_checker_" + name, os.path.join(folder, "checker.py"))
    except Exception as e:                      # a checker that cannot be imported is not a model's failure
        raise InputError("suite %s: its checker cannot be loaded (%s: %s)" % (name, type(e).__name__, e))
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    if doc.get("seed") is None:
        raise InputError("suite %s: the tests file %s names no seed entry, so its rows cannot be told from rows of "
                         "another instance set - every gen.py of bench/v2 writes one" % (name, path))
    header = {k: doc.get(k) for k in ("suite", "benchmark", "set", "seed")}
    header["file"] = os.path.basename(path)
    source = "bench/v2/%s/checker.py" % name
    damaged = getattr(mod, "damaged", None)     # every checker of bench/v2 has it; a missing one is said by the selftest
    if name in ("coding", "longctx_code"):
        return Suite(name, doc["tests"], lambda t, r: mod.grade_one(t, r.get("response", ""), r),
                     lambda t, r: mod.stop_kind(r, t), header, foreign=_tests_seed_check(doc), source=source, tests_file=path,
                     damaged=damaged)
    if name in ("reasoning", "text"):
        return Suite(name, doc["tests"], lambda t, r: mod.grade_one(t, r.get("response", ""), r),
                     lambda t, r: mod.stop_kind(t, r), header, foreign=_tests_seed_check(doc), source=source, tests_file=path,
                     damaged=damaged)
    if name == "agentic":
        harness = mod.harness
        doc = harness.load_tests(path)          # as the suite's own command line reads it
        mode = (agentic or {}).get("mode")
        if mode == "trust":
            replay, iso, how, grading = False, None, "the verdicts the harness recorded, nothing executed", "recorded"
        elif mode in ("docker", "none"):
            try:
                iso = mod.Isolation(mode, accepted_by=(agentic or {}).get("accepted_by"),
                                    image=(agentic or {}).get("image") if mode == "docker" else None)
                iso.preflight()
            except harness.IsolationError as e:
                raise InputError("suite agentic: %s" % e)
            # where the replay runs, in words that are the same on every run: the harness's own
            # description of a container also carries how long its probe took
            where = iso.describe() if mode == "none" else "docker, image %s (%s), %s" % (
                getattr(iso, "image", None), getattr(iso, "image_id", None) or "id not inspected",
                " ".join(getattr(harness, "DOCKER_LIMITS", ())) or "the harness's limits")
            replay, how = True, "hidden tests replayed; isolation: %s" % where
            grading = "replayed|%s|%s|%s" % (mode, getattr(iso, "image", None), getattr(iso, "image_id", None))
        else:
            raise InputError(
                "suite agentic: its checker replays the hidden tests on the files each run left behind, which "
                "executes code a model wrote. Say where: --agentic-isolation docker, or --agentic-isolation none "
                "--accept-no-isolation \"<who accepted and why>\", or --agentic-trust to use the verdicts the "
                "harness recorded (nothing is executed). Nothing was scored.")
        header["how"] = how
        return Suite(name, doc["tests"], lambda t, r: mod.grade_one(t, r.get("response"), r, replay=replay, isolation=iso),
                     lambda t, r: mod.stop_kind(r, t), header, view=harness.scoring_view,
                     foreign=agentic_foreign(harness.instance_id, doc.get("seed")), conditions=agentic_conditions,
                     source=source + (" (%s)" % how), tests_file=path, grading="%s|%s" % (source, grading),
                     damaged=damaged, unscored=lambda t, r: mod.no_verdict(t, r, replay=replay), ctx_below=agentic_ctx_below,
                     instance_id=harness.instance_id)
    raise InputError("no suite %r in bench/v2 (the suites: %s)" % (name, ", ".join(SUITE_ORDER)))


def agentic_foreign(instance_id, seed=None):
    """-> foreign(test, row) of the agentic suite. The harness writes a fingerprint of the task
    instance a run was given into meta.instance (prompt, repository, hidden tests, call limit,
    token budget). A run is scored only when that fingerprint is the one of the test: another
    one is another repository, and a run without one could be of any. `seed`: the seed entry of
    the tests file; the harness copies it into meta.tests_seed like every other runner, and a
    run that carries another one is a run of another set as well."""
    def foreign(test, row):
        have = _meta(row).get("instance")
        if row.get("ok_http") is False:
            # a transport failure holds no answer; it stays a failed sample - unless it SAYS it was a run of
            # another instance or another set (as _tests_seed_check refuses a recorded seed of another set for
            # every row). Until 2026-12-11 such a row was taken before the question was asked (external
            # audit, 1.6); the harness writes it to <out>.errors.jsonl, which nothing here reads, so it is
            # reached only through files put together by hand.
            stamp = _meta(row).get("tests_seed")
            if have is not None and have != instance_id(test):
                return "%s: another instance of the task (a transport failure; the row says set %s)" % (
                    ANOTHER_SET, _meta(row).get("instance_set") or "not recorded")
            if seed is not None and stamp is not None and str(stamp) != str(seed):
                return "%s: tests_seed %s (a transport failure; the tests file says %s)" % (ANOTHER_SET, stamp, seed)
            return None
        if have is None:
            return "%s: the row carries no meta.instance" % NOT_RECORDED
        if have != instance_id(test):
            return "%s: another instance of the task (the row says set %s)" % (
                ANOTHER_SET, _meta(row).get("instance_set") or "not recorded")
        stamp = _meta(row).get("tests_seed")
        if seed is not None and stamp is not None and str(stamp) != str(seed):
            return "%s: tests_seed %s (the tests file says %s)" % (ANOTHER_SET, stamp, seed)
        return None
    return foreign


def agentic_conditions(test, row):
    """What makes an agentic run a run under OTHER limits than the suite's, or None. Beyond
    default_conditions: another tool-call limit, however the row spells it; more tool calls used
    than the suite allows, whatever limit the row names or omits; and a run that records neither
    a limit nor the calls it used (nothing then shows that it kept to the suite's limit).
    A run that names no token budget is NOT one: the suite's stop_kind(row, test) holds it to
    the budget of the test, like the four single-turn checkers, so a run that spent that budget
    is an unfinished generation - a failed sample of a ranked model - here and in the suite's own
    checker alike. (Until 2026-12-07 stop_kind had no test to fall back on, the suite's checker
    passed such a run, and this function unranked the model instead.)
    THE CONTEXT (external audit of 2026-12-11, 1.4). On Ollama the context of the agentic endpoint
    is a setting of the server, which a model package that declares its own num_ctx overrides;
    the wrapper bench_v2.ps1 then writes meta.ctx_warning into every row, with meta.model_num_ctx
    (the package's value) and meta.ctx_loaded (what the engine reports for the loaded model). Such
    a run was generated under other limits than the suite's: a ctx_warning of any text, or a
    model_num_ctx or ctx_loaded below the test's num_ctx (or one that cannot be read). Until
    2026-12-11 none of the three was read and such a model stayed ranked. Since 2026-12-14 (the
    owner's decision) a SMALLER context is other limits only when the run could have needed more
    than it had: _agentic_context."""
    why = default_conditions(test, row)
    if why or row.get("ok_http") is False:
        return why
    meta = _meta(row)
    why = _agentic_context(test, row)[0]
    if why:
        return why
    want, named = _count(test.get("max_tool_calls")), meta.get("max_tool_calls")
    have = whole(named)
    if named is not None and have is None:
        return "a tool-call limit that cannot be read (%r)" % (named,)
    if have is not None and want and have != want:
        return "tool-call limit %d, the suite's is %d" % (have, want)
    used = whole(meta.get("tool_calls"))
    if used is not None and want and used > want:
        return "%d tool calls used, the suite's limit is %d" % (used, want)
    if named is None and used is None and want:
        return "neither a tool-call limit nor the tool calls used are recorded (the suite's limit is %d)" % want
    return None


CTX_DECISION = "2026-12-14"         # the owner's decision on a smaller context (_agentic_context)
# The endings of an agentic run (meta.ended_by, agentic/harness.py) after which every request the harness sent
# came back with the engine's answer, and with it the engine's counts: only then can meta.peak_prompt_tokens hold
# the prompt of every turn the engine ran. Not wall_clock_cut (the last request never came back), http_error or
# isolation_error (error rows), and not a missing ending or one the harness does not write (_run_fits).
CTX_COUNTED_ENDINGS = ("final_answer", "empty_turn", "token_budget", "length_cut", "engine_abort",
                       "tool_call_limit", "wall_clock")
CUT_DECISION = "2026-12-16"         # the owner's decision on a run flagged as cut by the engine (agentic_cut_counted)
# The one wording of meta.ctx_truncated_suspect (agentic/harness.py) that a count of the whole prompt can carry
# without a cut: the engine counted far fewer prompt tokens than the characters sent (fewer than one token per 8
# characters). The other wording, "prompt tokens fell from A to B between turns", always stands.
CUT_RATIO_WORDING = re.compile(r"\d+ prompt tokens reported for a conversation of \d+ characters", re.ASCII)
# The engines whose prompt count is the count of the whole prompt the model was given, and which refuse a prompt
# longer than their context instead of cutting it: llama-server (meta.engine "llama.cpp"; bench_v2.ps1 starts it
# with one slot and without --context-shift). Ollama cuts a conversation silently and reports the count AFTER the
# cut: its count cannot show whether a request reached the window (agentic_cut_counted).
CUT_COUNTED_ENGINES = ("llama.cpp",)


def _run_fits(test, row, ctx):
    """The bound of the owner's base rule (a limit is not an error) that both of his decisions on
    the context of an agentic run read - 2026-12-14 (_agentic_context) and 2026-12-16
    (agentic_cut_counted) -> {"peak", "budget"} when the run could not have needed more than ctx
    tokens, else None. The most one turn could have needed is meta.peak_prompt_tokens - the
    largest prompt the engine counted for one turn of the run - plus the run's token budget, the
    larger of the test's budget_tokens and the budget the row names: the budget is ONE budget for
    the whole run, and each request asks for at most what is left of it (agentic/README.md), so a
    turn's prompt and output together are at most the sum. ALL of these must hold, and a row that
    does not record what one of them needs gets None:
      - peak_prompt_tokens is a positive whole number, and the budget is one;
      - meta.usage_estimated is recorded and false. The harness sets it when it estimated a turn's
        OUTPUT count from the text because the engine gave none; such a response may carry no
        prompt count either, and that prompt is then not in peak_prompt_tokens;
      - meta.ended_by is one of CTX_COUNTED_ENDINGS: every request of the run came back. The last
        request of a wall_clock_cut run never did, so the engine never counted its prompt, which
        was longer than every prompt it did count;
      - eval_count, the output of the whole run, is recorded, not below zero and not above the
        budget (an engine that did not hold max_tokens may have written more than the budget in
        one turn);
      - peak_prompt_tokens + the budget <= ctx.
    The bound takes every turn's prompt to be in peak_prompt_tokens. That holds when every
    response carried a prompt count: the harness takes one only when usage.prompt_tokens is a
    whole number, and a turn whose response gave an output count but no prompt count leaves no
    mark in the row."""
    meta = _meta(row)
    peak = _count(meta.get("peak_prompt_tokens"))
    budget = max([b for b in (_count(test.get("budget_tokens")), row_budget(row)) if b] or [0])
    spent = whole(row.get("eval_count"))
    ended = meta.get("ended_by")
    if (peak is None or not budget or meta.get("usage_estimated") is not False
            or not isinstance(ended, str) or ended not in CTX_COUNTED_ENDINGS
            or spent is None or spent < 0 or spent > budget or not ctx or peak + budget > ctx):
        return None
    return {"peak": peak, "budget": budget}


def agentic_cut_counted(test, row):
    """THE DECISION OF 2026-12-16 (the owner: a flag of a cut stands only if the request could have
    reached the window) -> for a run flagged meta.ctx_truncated_suspect that is NOT a cut by the
    engine's context, {"engine", "ctx", "peak", "budget"}; else None (no flag, or a flag that
    stands). Such a run is scored like any other run; a flag that stands makes its cell an error,
    as since 2026-12-11 (external audit, 1.4; score_suite).
    The harness flags a run when a turn's usage.prompt_tokens fell between turns, or when it is
    far below the text that was sent (fewer than one token per 8 characters). The second is what
    a conversation cut to fit the window looks like on Ollama, which cuts silently and reports the
    count after the cut. It is also what a chat template looks like that renders less than was
    sent: the model it was decided for has a template that leaves out the prose of an assistant
    turn that calls a tool, and the engine's count is the count of what the model was given. The
    flag is no cut, and the run is counted, only when ALL of these hold; otherwise it stands:
      1. the flag has the ratio wording (CUT_RATIO_WORDING); a count that fell always stands;
      2. meta.engine is one of CUT_COUNTED_ENGINES (llama.cpp): an engine that counts the whole
         prompt the model was given - the cached part too - and refuses a prompt longer than its
         context with an error instead of cutting it (one slot, context shift off: bench_v2.ps1);
         a row of Ollama keeps the rule of 1.4, because its count cannot show whether the request
         reached the window;
      3. the context the run had is recorded and readable: meta.server_ctx (what llama-server was
         started with, --ctx-size) is a positive whole number, and when meta.num_ctx is recorded
         as well it is one too, and the smaller of the two is the context;
      4. and 5. the bound of _run_fits against that context: the largest prompt the engine
         counted plus the run's budget fits in it, with peak_prompt_tokens, meta.usage_estimated
         (false), meta.ended_by (CTX_COUNTED_ENDINGS) and eval_count (not above the budget)
         recorded.
    The rule rests on what llama-server does, and the row cannot show all of it: the harness keeps
    only the FIRST suspicion of a run, so a count that fell on a later turn, after an earlier turn
    already carried the ratio wording, leaves no mark in the row. An engine that counted only the
    part of a prompt it had not cached would show such falls, and its largest count would be below
    the largest prompt. llama-server counts the whole prompt, the cached part too (in the runs
    this was decided for, the prompt counts of a run add up to several times its largest one,
    as counts that include the cache do), and a prompt longer than its context is refused with
    an error (meta.ended_by http_error, not one of CTX_COUNTED_ENDINGS), never cut. A counted run
    is said in the model's flags (build_table), with the context, the largest prompt and the
    budget."""
    meta = _meta(row)
    flag = meta.get("ctx_truncated_suspect")
    if not isinstance(flag, str) or CUT_RATIO_WORDING.fullmatch(flag.strip()) is None:
        return None
    engine = meta.get("engine")
    if not isinstance(engine, str) or engine not in CUT_COUNTED_ENGINES:
        return None
    ctx = _count(meta.get("server_ctx"))
    if ctx is None:
        return None
    if meta.get("num_ctx") is not None:
        n = _count(meta.get("num_ctx"))
        if n is None:
            return None
        ctx = min(ctx, n)
    fits = _run_fits(test, row, ctx)
    return dict(fits, engine=engine, ctx=ctx) if fits else None


def _agentic_context(test, row):
    """The context of an agentic run (agentic_conditions, THE CONTEXT) -> (why, below).
    why: what makes the run one generated under other limits than the suite's because of its
    context, in the words of the rule of 2026-12-11 (external audit, 1.4), or None. below: for a
    run whose context was below the suite's and could not have bound it, {"ctx", "want", "peak",
    "budget"}; else None.
    The rule of 1.4: a meta.ctx_warning of any text, or a meta.model_num_ctx or meta.ctx_loaded
    below the test's num_ctx, or one that cannot be read. THE DECISION OF 2026-12-14 (the owner:
    a limit is not an error, and a model does not lose its place for a limit that changed
    nothing): a context BELOW the suite's makes the run one under other limits only when the run
    could have needed more than it had. The context it had is meta.ctx_loaded - the context the
    engine reported for the loaded model (/api/ps, bench_v2.ps1) - or meta.model_num_ctx when
    that is smaller. A row without a readable ctx_loaded is not relaxed: model_num_ctx is what the
    model package declares, not what was loaded (Ollama loads a model with at most its own largest
    context, so a package that declares more than that runs with less than it says). The most one
    turn could have needed is meta.peak_prompt_tokens - the largest prompt the engine counted for
    one turn of the run - plus the run's token budget (_run_fits, which says why). The context is
    no other limit only when ALL of these hold; when one does not, or the row does not record what
    it needs, the wording of 1.4 stays:
      - ctx_loaded is recorded and readable;
      - the row is not flagged meta.ctx_truncated_suspect, or carries a flag that is no cut by the
        owner's decision of 2026-12-16 (agentic_cut_counted). A flag that stands makes the cell
        an error before this is asked (score_suite);
      - the bound of _run_fits against the context the run had: peak_prompt_tokens a positive
        whole number, meta.usage_estimated recorded and false, meta.ended_by one of
        CTX_COUNTED_ENDINGS, eval_count recorded and not above the budget, and
        peak_prompt_tokens + the budget <= the context the run had.
    In the runs this was decided for (Ollama's /v1 endpoint) each of the 156 responses carried
    both counts, and the wrapper records ctx_loaded only for Ollama.
    A context below the suite's that could not have bound is said in the model's flags
    (agentic_ctx_below, build_table). A warning without a reading below the suite's (no reading,
    or a package that declares a LARGER num_ctx) stays other limits, as before. A recorded
    meta.num_ctx below the test's is not this rule: default_conditions makes it other limits in
    every suite, and it is asked first."""
    meta = _meta(row)
    warned = meta.get("ctx_warning")
    warned = str(warned).strip() if warned not in (None, False) else ""
    why = "the wrapper warned about the context of the run (%s)" % clip_middle(warned, 160) if warned else None
    ctx_want = _count(test.get("num_ctx"))
    have, loaded = [], None
    for key in ("model_num_ctx", "ctx_loaded"):
        v = meta.get(key)
        if v is None or not ctx_want:
            continue
        n = whole(v)
        if n is None:
            return why or "a context that cannot be read (meta.%s %r)" % (key, v), None
        have.append(n)
        if key == "ctx_loaded":
            loaded = n
        if n < ctx_want and why is None:
            why = "context %d (meta.%s), the suite's is %d" % (n, key, ctx_want)
    if why is None:
        return None, None
    if loaded is None:
        # no report of the engine on the loaded model: what the package declares is no measurement
        return why, None
    ctx = min(have)
    if ctx >= ctx_want:
        return why, None
    if meta.get("ctx_truncated_suspect") not in (None, False) and agentic_cut_counted(test, row) is None:
        return why, None
    fits = _run_fits(test, row, ctx)
    if fits is None:
        return why, None
    return None, {"ctx": ctx, "want": ctx_want, "peak": fits["peak"], "budget": fits["budget"]}


def agentic_ctx_below(test, row):
    """For a scored agentic run that is not under other limits: {"ctx", "want", "peak", "budget"}
    when its context was below the suite's and could not have bound it (_agentic_context, the
    owner's decision of 2026-12-14), else None. What the model's flags say (build_table)."""
    if row.get("ok_http") is False or default_conditions(test, row):
        return None
    return _agentic_context(test, row)[1]


def load_study_suites(bench=None):
    """The three published-table suites with the published-table graders, for --study."""
    bench = bench or BENCH
    if bench not in sys.path:
        sys.path.insert(0, bench)
    out = []
    for name, module, files in (("coding", "grader", ("tests_all.json", "tests_longctx.json")),
                                ("reasoning", "grader_reason", ("tests_reason3.json",)),
                                ("text", "grader_text", ("tests_text.json",))):
        try:
            mod = _load_module("study_" + module, os.path.join(bench, module + ".py"))
        except Exception as e:
            raise InputError("--study: %s.py cannot be loaded from %s (%s: %s)" % (module, bench, type(e).__name__, e))
        tests = []
        for fn in files:
            with open(os.path.join(bench, fn), encoding="utf-8") as f:
                tests += json.load(f)["tests"]
        scoring = sys.modules.get("scoring")
        stop = (lambda t, r, s=scoring: s.stop_kind(r)) if scoring is not None and hasattr(scoring, "stop_kind") else None
        # tests_file: every file the definitions came from - part of the fingerprint of a cached verdict, so
        # an edit of a tests file is a new fingerprint (until 2026-12-11 the study's suites named none and
        # `--study --cache` kept verdicts across such an edit; external audit, 1.7)
        out.append(Suite(name, tests, lambda t, r, m=mod: m.grade_one(t, r.get("response", ""), r), stop,
                         {"suite": name, "benchmark": "published-table task set", "set": "corpus", "seed": None,
                          "file": " + ".join(files)}, source="bench/%s.py" % module,
                         tests_file=tuple(os.path.join(bench, fn) for fn in files)))
    return out


STUDY_FILES = {"coding": "results_study_new.jsonl", "reasoning": "results_study_reason3.jsonl",
               "text": "results_study_text.jsonl"}


def fingerprint_files(suites):
    """The files a cached verdict was produced by, sorted: every .py file loaded from the
    benchmark folder, from this folder or from the folder above it (the three differ when
    LLM_BENCH_DIR points elsewhere: the checkers of text and reasoning load response_norm.py and
    scoring.py from the folder above this one - left out of the fingerprint until 2026-12-11,
    external audit 1.7), and every tests file of the suites (Suite.tests_files)."""
    roots = tuple(os.path.join(os.path.normcase(os.path.abspath(d)), "") for d in (BENCH, HERE, os.path.dirname(HERE)))
    files = set(os.path.abspath(f) for s in suites for f in getattr(s, "tests_files", ()) if f)
    for mod in list(sys.modules.values()):
        path = getattr(mod, "__file__", None)
        if path and path.endswith(".py") and os.path.normcase(os.path.abspath(path)).startswith(roots):
            files.add(os.path.abspath(path))
    return sorted(files)


def code_fingerprint(suites):
    """sha256 over the files of fingerprint_files and over the version of the interpreter
    (answers are executed by it): what a cached verdict was produced by. HOW a suite was told to
    grade is not in here - it is part of each verdict's key (VerdictCache.key)."""
    files = fingerprint_files(suites)
    h = hashlib.sha256(("python %d.%d.%d\0" % tuple(sys.version_info[:3])).encode("ascii"))
    for path in files:
        try:
            with open(path, "rb") as f:
                h.update(os.path.basename(path).encode("utf-8") + b"\0" + f.read() + b"\0")
        except OSError:
            pass
    return h.hexdigest()


class VerdictCache(object):
    """Verdicts already computed for exactly this row by exactly this code, graded in exactly
    this way (--cache FILE). The file is used only while the fingerprint of the code is the one
    it was written under; a verdict is found again only for the same suite, the same way of
    grading (Suite.grading: for the agentic suite, recorded verdicts or a replay, and where the
    replay ran), the same test and the same row."""

    def __init__(self, path, fingerprint):
        self.path, self.fingerprint, self.data, self.dirty = path, fingerprint, {}, False
        if path and os.path.isfile(path):
            try:
                with open(path, encoding="utf-8") as f:
                    doc = json.load(f)
                if isinstance(doc, dict) and doc.get("fingerprint") == fingerprint and isinstance(doc.get("verdicts"), dict):
                    self.data = doc["verdicts"]
            except (OSError, ValueError):
                self.data = {}

    def key(self, suite, test, row):
        blob = json.dumps([suite.name, suite.grading, test.get("id"), row], sort_keys=True, ensure_ascii=True, default=str)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

    def get(self, key):
        return self.data.get(key)

    def put(self, key, verdict):
        self.data[key] = verdict
        self.dirty = True

    def save(self):
        if self.path and self.dirty:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump({"fingerprint": self.fingerprint, "verdicts": self.data}, f)


# =============================================================================================
# scoring: rows -> cells
# =============================================================================================
def score_suite(suite, rows, arm=None, split_arms=False, cache=None):
    """-> {model: entry} for the rows of one suite.

    entry = {"cells":      {test id: {"k", "p", "samples": [sample, ...]}},
             "errors":     {test id: why the cell has no score} - rows with and without a sample index,
                           a sample index that is not a whole number, a damaged row (suite.damaged),
                           a scored row without a verdict (suite.unscored), a scored row the engine's
                           context cut (meta.ctx_truncated_suspect, since 2026-12-11, unless the flag is
                           no cut by the owner's decision of 2026-12-16: agentic_cut_counted),
             "ctx_cut":    {test id: scored rows flagged meta.ctx_truncated_suspect whose flag stands} -
                           the cells of that last kind (pilot_check counts them),
             "cut_counted": {"<engine>/<context>": {"engine", "ctx", "rows", "peak", "budget"}} - scored rows
                           of scored cells whose flag is no cut (agentic_cut_counted), with the largest
                           prompt + budget among them; they are scored like any other row,
             "foreign":    {what: rows} - rows that cannot be matched to the instance set of the tests
                           file (another set, or none recorded); they are not scored,
             "conditions": {what: rows} - rows generated under other limits than the suite's,
             "ctx_below":  {"<context>/<the suite's>": {"ctx", "want", "rows", "peak", "budget"}} - scored
                           rows not under other limits whose context was below the suite's and could not
                           have bound the run (suite.ctx_below; the owner's decision of 2026-12-14), with
                           the largest prompt + budget among them,
             "labels":     {sampling label: rows}, "engines": {engine: rows},
             "unknown":    rows whose test id is not in the tests file, "annulled": rows of annulled tests,
             "raise_unused": raised rows (LIMITS) that take no sample's place - the sample they name was not cut
                           by the budget, or the step before them was not cut, or they hold no answer,
             "redraw_unused": rows drawn again (DRAWN AGAIN) that take no place: the draw before them did not break off}
    sample = {"ok", "reason", "kind" (None = the generation finished), "usable", "row",
              "raised" (None, or the factor of the raised row that is scored in the cut sample's place),
              "first" (None, or the factor of a first draw made with the raised budget at once; "first_over": it used
              more than the suite's own budget),
              "looped" (a raised row that was cut too and ends in a repetition: the model's failure),
              "redrawn" (None, or the number of the draw that is scored), "broke_off" (it has no answer yet)}
    """
    grouped, out = {}, {}
    for row in rows:
        if arm is not None and row_arm(row) != arm:
            continue
        model = row.get("model")
        if not isinstance(model, str) or not model:
            raise InputError("suite %s: a row has no model name" % suite.name)
        if split_arms:
            model = "%s [%s]" % (model, row_arm(row))
        entry = out.setdefault(model, {"cells": {}, "errors": {}, "ctx_cut": {}, "cut_counted": {}, "foreign": {}, "conditions": {},
                                       "ctx_below": {}, "labels": {}, "engines": {}, "unknown": 0, "annulled": 0,
                                       "raise_unused": 0, "redraw_unused": 0})
        tid = row.get("test_id")
        if tid in suite.annulled:
            entry["annulled"] += 1
            continue
        if tid not in suite.by_id:
            entry["unknown"] += 1
            continue
        test = suite.by_id[tid]
        label = row_label(row) or "protocol"
        entry["labels"][label] = entry["labels"].get(label, 0) + 1
        engine = str(_meta(row).get("engine") or "not recorded")
        entry["engines"][engine] = entry["engines"].get(engine, 0) + 1
        # (a raised row answers the test with the raised numbers; the agentic suite's instance covers the budget)
        what = suite.foreign(raised_test(test, raise_factor(row)[0] or first_factor(row)[0]), row)
        if what:
            entry["foreign"][what] = entry["foreign"].get(what, 0) + 1
            continue
        grouped.setdefault(model, {}).setdefault(tid, []).append(suite.view(row))
    for model, per_test in grouped.items():
        entry = out[model]
        for tid, cell_rows in per_test.items():
            test = suite.by_id[tid]
            # A row whose token count is not a whole number or is below zero, or whose recorded budget
            # is not a positive whole number (-1, 0: "no limit" - not the suite's budget): whether its
            # generation ran into the suite's budget cannot be told. The suite's checker fails such
            # a row by name and lists its cell as an error; so does this program - a damaged file is
            # repaired, not scored. Asked of every row of the cell, as the checkers ask it.
            # A row on which a checker's damaged() itself RAISES is a row it cannot read: damaged
            # too, named with the exception, never a traceback of this program. (The five checkers
            # of bench/v2 raise on no value a JSON document can hold - a recorded budget of 400
            # digits is "not a whole number" there; the line is for a checker that does.)
            broken = []
            for r in cell_rows:
                try:
                    b = suite.damaged(r)
                except Exception as e:
                    b = "the suite checker cannot read the row: damaged() raised %s: %s" % (type(e).__name__, e)
                if b:
                    broken.append(b)
            if broken:
                # (200 characters: the sentence then stands whole in the model's line "N cell(s) cannot be
                # scored (...)", which holds 300)
                entry["errors"][tid] = "a row of the cell is damaged (%s)" % (clip_middle(broken[0], 200),)
                continue
            # The cell rule tells samples apart by their index as it is written: 1 and "1" would
            # be two samples of one cell. The runners write whole numbers; anything else is not
            # scored (bench/scoring.py raises MixedSamplesError for it since 2026-12-07).
            odd = [r.get("sample") for r in cell_rows if r.get("sample") is not None
                   and (isinstance(r.get("sample"), bool) or not isinstance(r.get("sample"), int))]
            if odd:
                entry["errors"][tid] = "a sample index that is not a whole number (%r)" % (odd[0],)
                continue
            # Raised rows (LIMITS): kept apart from the cell rule, which picks among the rows generated under
            # the suite's own limits exactly as bench/scoring.py does; a raised row then takes the place of
            # the sample it was generated for, if that sample was cut by the budget.
            # Rows drawn again (DRAWN AGAIN) are kept apart from both: one takes the place of a draw that broke off.
            raises, own, redraws, mark = [], [], [], None
            for r in cell_rows:
                f, wrong = raise_factor(r)
                draw, odd_draw = redraw_of(r)
                odd_first = first_factor(r)[1]
                if (wrong or odd_draw or odd_first) and mark is None:
                    mark = wrong or odd_draw or odd_first
                (redraws if (draw or odd_draw) else raises if (f or wrong) else own).append(r)
            if mark is None and any(r.get("sample") is None for r in redraws):
                mark = "a row drawn again (meta.%s) without a sample index: it cannot take the place of a sample" % REDRAW_KEY
            if mark is None and any(r.get("sample") is None for r in raises):
                mark = "a raised row (meta.%s) without a sample index: it cannot take the place of a sample" % RAISE_KEY
            if mark:
                entry["errors"][tid] = "a row of the cell is not scored: %s" % mark
                continue
            try:
                picked = scored_rows(own)
            except MixedCell as e:
                entry["errors"][tid] = str(e)
                continue
            if not picked:                       # retry or raised rows only: the task itself was never run
                entry["raise_unused"] += len(raises)
                entry["redraw_unused"] += len(redraws)
                continue
            factors, again = [], set()
            picked = [settled(p, None, redraws, again) for p in picked]
            firsts = [first_factor(p)[0] for p in picked]       # the factor a first draw was made with at once
            if raises:
                chosen, used = [], set()
                for p, start in zip(picked, firsts):
                    row_used, f_used = p, start
                    if budget_ended(suite, raised_test(test, start), p):
                        # the chain: x2 takes the place of the cut sample; x4 counts only when the x2 row
                        # was cut too, x8 only when the x4 row was. In each step the first usable row of that
                        # factor (file order).
                        for f in RAISE_FACTORS:
                            if start and f <= start:
                                continue
                            step = [r for r in raises if r.get("sample") == p.get("sample")
                                    and raise_factor(r)[0] == f and (is_usable(r) or cut_call(r))]
                            if not step:
                                break
                            row_used, f_used = settled(step[0], f, redraws, again), f
                            used.add(id(step[0]))
                            if not budget_ended(suite, raised_test(test, f), row_used):
                                break
                    chosen.append(row_used)
                    factors.append(f_used)
                entry["raise_unused"] += sum(1 for r in raises if id(r) not in used)
                picked = chosen
            else:
                factors = list(firsts)
            entry["redraw_unused"] += sum(1 for r in redraws if id(r) not in again)
            # A scored row that has no verdict in the way that was asked for (agentic: nothing to
            # replay, or no recorded verdict under --agentic-trust). The suite's checker answers
            # such a row with "NO VERDICT" and does not score its cell; counted here as a failed
            # sample it would be a verdict nobody gave.
            blank = [(r.get("sample"), w) for r, w in ((r, suite.unscored(raised_test(test, f), r))
                                                       for r, f in zip(picked, factors) if is_usable(r)) if w]
            if blank:
                entry["errors"][tid] = "%d of its %d scored sample(s) have no verdict and are not scored - sample %s: %s" % (
                    len(blank), len(picked), blank[0][0], str(blank[0][1])[:REASON_MAX])
                continue
            # A scored run whose conversation the ENGINE cut (meta.ctx_truncated_suspect, written by the agentic
            # harness) is no measurement of the model: agentic/README.md calls such rows not valid. The cell is
            # not scored - never a failed sample, which would count the stand's cut against the model - and
            # the model is incomplete until the run is made again (external audit of 2026-12-11, 1.4). Since
            # 2026-12-16 (the owner's decision) a flag stands only if the request could have reached the
            # window: a flagged run that could not have is scored like any other, and said (agentic_cut_counted).
            cut, counted = [], []
            for r, f in zip(picked, factors):
                if _meta(r).get("ctx_truncated_suspect"):
                    held = agentic_cut_counted(raised_test(test, f), r)
                    if held:
                        counted.append(held)
                    else:
                        cut.append(r.get("sample"))
            if cut:
                entry["errors"][tid] = ("%d of its %d scored sample(s) were cut by the engine's context (meta.ctx_truncated_suspect) "
                                        "and are not scored - sample %s" % (len(cut), len(picked), cut[0]))
                entry["ctx_cut"][tid] = len(cut)
                continue
            for held in counted:
                said = entry["cut_counted"].setdefault("%s/%d" % (held["engine"], held["ctx"]), dict(held, rows=0))
                said["rows"] += 1
                if held["peak"] + held["budget"] > said["peak"] + said["budget"]:
                    said.update(peak=held["peak"], budget=held["budget"])
            samples = []
            for row, factor in zip(picked, factors):
                test = raised_test(suite.by_id[tid], factor)     # a raised row is asked against its own numbers
                what = suite.conditions(test, row)
                if what:
                    entry["conditions"][what] = entry["conditions"].get(what, 0) + 1
                else:
                    below = suite.ctx_below(test, row)
                    if below:
                        held = entry["ctx_below"].setdefault("%d/%d" % (below["ctx"], below["want"]),
                                                             dict(below, rows=0))
                        held["rows"] += 1
                        if below["peak"] + below["budget"] > held["peak"] + held["budget"]:
                            held.update(peak=below["peak"], budget=below["budget"])
                kind = suite.stop_kind(test, row)
                if cut_call(row):
                    samples.append({"ok": False, "reason": CUT_CALL, "kind": LIMIT_KINDS[0], "usable": False, "row": row,
                                    "raised": factor, "looped": False, "redrawn": None, "broke_off": False, "cut_call": True})
                    continue
                if not is_usable(row):
                    samples.append({"ok": False, "reason": NO_ANSWER, "kind": kind, "usable": False, "row": row,
                                    "raised": factor, "looped": False, "redrawn": None, "broke_off": False})
                    continue
                if broke_off(row):      # no answer was given: a draft inside the reasoning is not one, so nothing is graded
                    samples.append({"ok": False, "reason": BROKE_OFF, "kind": kind, "usable": True, "row": row,
                                    "raised": factor, "looped": False, "redrawn": redraw_of(row)[0], "broke_off": True})
                    continue
                key = cache.key(suite, test, row) if cache is not None else None
                verdict = cache.get(key) if cache is not None else None
                if verdict is None:
                    try:
                        ok, why = suite.grade(test, row)
                    except Exception as e:      # the checker's problem, never a failed sample
                        raise InputError("suite %s: the checker raised on %s / %s (%s: %s) - nothing was scored"
                                         % (suite.name, model, tid, type(e).__name__, e))
                    verdict = [bool(ok), str(why)[:REASON_MAX]]
                    if cache is not None:
                        cache.put(key, verdict)
                samples.append({"ok": bool(verdict[0]), "reason": verdict[1], "kind": kind, "usable": True, "row": row,
                                "raised": factor, "looped": bool(factor) and kind in LIMIT_KINDS and looped(row),
                                "redrawn": redraw_of(row)[0], "broke_off": False})
            test = suite.by_id[tid]
            for s in samples:                   # a first draw with the raised budget took nobody's place: said apart
                first = first_factor(s["row"])[0]
                s["first"] = first
                if first:
                    s["raised"] = None
                    s["first_over"] = (whole(s["row"].get("eval_count")) or 0) > (_count(test.get("budget_tokens")) or 0)
            entry["cells"][tid] = {"k": len(samples), "p": sum(1 for s in samples if s["ok"]) / len(samples),
                                   "samples": samples}
    return out


def _median(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def _task_median(cells, ids, read):
    """Median over the tasks of the per-task median over the scored samples that carry the number."""
    return _median([_median([read(s["row"]) for s in cells[i]["samples"] if s["usable"]]) for i in ids if i in cells])


def calls_used(row):
    """Tool calls an agentic run used (meta.tool_calls, read as a whole number), or None for a
    row that records none or is no run (a transport failure)."""
    n = whole(_meta(row).get("tool_calls"))
    return n if row.get("ok_http") is not False and n is not None and n >= 0 else None


def summarize_suite(suite, entry):
    """One model's rows of one suite -> the figures of the table (see the module docstring)."""
    ids = suite.ids
    if entry is None:
        return {"status": "no rows", "complete": False, "n": len(ids), "attempted": 0, "k_min": None, "k_max": None,
                "mean": None, "partial_mean": None, "p": {}, "k": {}, "tokens_median": None, "seconds_median": None,
                "calls_median": None, "unfinished": {}, "samples": 0, "no_answer": 0,
                "limit_cut": 0, "looped": 0, "raised": {}, "raise_unused": 0, "redrawn": 0, "broke_off": 0, "redraw_unused": 0,
                "why": ["no rows"]}
    cells = entry["cells"]
    got = [i for i in ids if i in cells]
    ks = sorted(set(cells[i]["k"] for i in got))
    why = []
    if entry["foreign"]:
        why.append("%d row(s) cannot be matched to the instance set of the tests file and are not scored - %s"
                   % (sum(entry["foreign"].values()),
                      "; ".join("%s, %d row(s)" % (w, n) for w, n in sorted(entry["foreign"].items()))))
    if entry["errors"]:
        why.append("%d cell(s) cannot be scored (%s)" % (len(entry["errors"]), "; ".join(sorted(set(entry["errors"].values())))[:300]))
    if len(got) < len(ids):
        why.append("%d of %d tasks attempted" % (len(got), len(ids)))
    if len(ks) > 1:
        why.append("cells hold %d to %d samples" % (ks[0], ks[-1]))
    complete = not why and bool(ids)
    unfinished, samples, no_answer, limit_cut, loops, raised, redrawn, broken = {}, 0, 0, 0, 0, {}, 0, 0
    first = {}
    for i in got:
        for s in cells[i]["samples"]:
            samples += 1
            no_answer += 0 if s["usable"] or s.get("cut_call") else 1
            if s["kind"]:
                unfinished[s["kind"]] = unfinished.get(s["kind"], 0) + 1
            if (s["usable"] or s.get("cut_call")) and s["kind"] in LIMIT_KINDS:
                if s.get("looped"):
                    loops += 1
                else:
                    limit_cut += 1
            redrawn += 1 if s.get("redrawn") else 0
            broken += 1 if s.get("broke_off") else 0
            if s.get("raised"):
                key = "x%d" % s["raised"]
                raised[key] = raised.get(key, 0) + 1
            if s.get("first"):
                held = first.setdefault("x%d" % s["first"], {"n": 0, "over": 0})
                held["n"] += 1
                held["over"] += 1 if s.get("first_over") else 0
    mean = sum(cells[i]["p"] for i in got) / len(got) if got else None
    return {"status": "complete" if complete else "incomplete: " + "; ".join(why or ["no tasks"]),
            "complete": complete, "n": len(ids), "attempted": len(got),
            "k_min": ks[0] if ks else None, "k_max": ks[-1] if ks else None,
            "mean": mean if complete else None, "partial_mean": None if complete else mean,
            "p": {i: cells[i]["p"] for i in got}, "k": {i: cells[i]["k"] for i in got},
            "tokens_median": _task_median(cells, ids, lambda r: _count(r.get("eval_count"))),
            "seconds_median": _task_median(cells, ids, lambda r: _number(r.get("total_s"))),
            "calls_median": _task_median(cells, ids, calls_used) if suite.name == "agentic" else None,
            "unfinished": unfinished, "samples": samples, "no_answer": no_answer,
            "limit_cut": limit_cut, "looped": loops, "raised": raised, "raise_unused": entry.get("raise_unused", 0),
            "redrawn": redrawn, "broke_off": broken, "redraw_unused": entry.get("redraw_unused", 0), "why": why,
            **({"first_raised": first} if first else {})}


# =============================================================================================
# resampling
# =============================================================================================
def _rng(*parts):
    """A generator seeded by RESAMPLING_SEED and the things the computation is about."""
    blob = json.dumps([RESAMPLING_SEED] + [str(p) for p in parts]).encode("utf-8")
    return random.Random(int.from_bytes(hashlib.sha256(blob).digest()[:8], "big"))


def _percentile_interval(values, level=LEVEL):
    values = sorted(values)
    n = len(values)
    tail = (1.0 - level) / 2.0
    lo = values[min(n - 1, int(tail * n))]
    hi = values[max(0, min(n - 1, int(round((1.0 - tail) * n)) - 1))]
    return lo, hi


def _inflated(vals):
    """The values of one stratum with their deviations from the stratum's mean scaled by
    sqrt(n / (n - 1)): the variance of a bootstrap mean of n values is the plain variance of the
    values over n, (n - 1)/n of the unbiased s^2/n - 5/6 of it in a six-task suite. Resampled
    from these values it is s^2/n (external audit of 2026-12-11, 1.2). One value stays itself."""
    n = len(vals)
    if n < 2:
        return list(vals)
    mean, f = sum(vals) / float(n), math.sqrt(n / (n - 1.0))
    return [mean + (v - mean) * f for v in vals]


def _stratum_replicates(strata, replicates, rng):
    """strata: [(weight, [value per task])], each non-empty. -> one list per stratum of
    `replicates` bootstrap means: a replicate draws len(values) tasks with replacement inside
    every stratum (replicate after replicate, stratum after stratum - one stream of
    rng.random()), from the values with the deviations scaled by sqrt(n / (n - 1)) (_inflated)."""
    strata = [(_inflated(vals), len(vals)) for _, vals in strata]
    rand = rng.random
    out = [[] for _ in strata]
    for _ in range(replicates):
        for j, (vals, n) in enumerate(strata):
            out[j].append(sum([vals[int(rand() * n)] for _ in range(n)]) / n)
    return out


def _stratified_bootstrap(strata, replicates, rng):
    """strata: [(weight, [value per task])]. One replicate draws len(values) tasks with
    replacement inside every stratum and returns sum of weight * mean (_stratum_replicates: the
    deviations scaled by sqrt(n / (n - 1)) since 2026-12-11)."""
    strata = [(w, vals) for w, vals in strata if vals]
    means = _stratum_replicates(strata, replicates, rng)
    return [sum(w * means[j][b] for j, (w, _) in enumerate(strata)) for b in range(replicates)]


def infer_k(values, limit=1000):
    """The smallest number of samples k (1 to `limit`) of which every pass fraction of `values`
    is a whole multiple: 3 for {0, 2/3, 1}, 1 for {0, 1} - a cell that always or never passes
    does not say its k, and 1 is the careful reading there (the widest floor, score_interval)."""
    for k in range(1, limit + 1):
        if all(abs(v * k - round(v * k)) < 1e-9 for v in values):
            return k
    return 1


def _normal_deviate(rng):
    """One standard normal deviate from ONE rng.random() (the inverse of the normal distribution
    function), so that the stream stays one stream of random()."""
    u = rng.random()
    return statistics.NormalDist().inv_cdf(min(max(u, 1e-12), 1.0 - 1e-12))


def normalise_weights(weights, suites):
    """Weights of the named suites, scaled to sum to 1. A suite with weight 0 is not part of I."""
    w = {s: float(weights.get(s, 0.0)) for s in suites}
    if any(v < 0 for v in w.values()) or sum(w.values()) <= 0:
        raise InputError("the weights must be non-negative and not all zero: %s" % w)
    total = sum(w.values())
    return {s: v / total for s, v in w.items()}


def default_weights(suites):
    """The weights of the headline index for these suites: DEFAULT_WEIGHTS (coding 0.25, reasoning
    0.25, text 0.20, longctx_code 0.15, agentic 0.15), scaled to sum to 1 when the table covers
    fewer than the five. A suite that is not one of the five (a constructed suite of the
    selftest) takes part with 0.2."""
    return normalise_weights({s: DEFAULT_WEIGHTS.get(s, 0.2) for s in suites}, suites)


def equal_weights(weights):
    """The same weight for every suite that is part of I (positive weight in `weights`), 0 for the
    others: the weights of the index that is printed next to I for information."""
    part = [s for s, w in weights.items() if w > 0]
    return {s: (1.0 / len(part) if s in part else 0.0) for s in weights}


def weighted_score(p_by_suite, weights):
    """I = sum of weight * mean pass fraction, over the suites with a positive weight."""
    return sum(w * sum(p_by_suite[s].values()) / len(p_by_suite[s]) for s, w in weights.items() if w > 0)


def suite_floor(values, k):
    """The smallest variance the interval gives the mean of one suite: the binomial variance of
    n tasks of k samples each at the suite's pass rate smoothed by Jeffreys' rule,
    pbar (1 - pbar) / (n k) with pbar = (passes + 1/2) / (n k + 1). See score_interval."""
    n, k = len(values), max(1, int(k or 1))
    passes = sum(v * k for v in values)
    pbar = (passes + 0.5) / (n * k + 1.0)
    return pbar * (1.0 - pbar) / (n * k)


def score_interval(p_by_suite, weights, name, replicates=BOOT_REPLICATES, k_by_suite=None, floor=True):
    """(I, lo, hi): the weighted score and its 95% interval from a bootstrap, stratified by
    suite, that resamples tasks. p_by_suite: {suite: {task: pass fraction}}; k_by_suite: the
    samples per cell of each suite (default: read from the fractions, infer_k).

    Two corrections since 2026-12-11 (external audit, 1.2; the construction was chosen on a grid
    of 17 simulated task populations with a copy of the method, and the coverage then measured
    on the same grid with this function, 1000 runs each, on that day; the selftest repeats a
    small version, part_audit_1211_interval): the deviations of every suite are
    scaled by sqrt(n / (n - 1)) (_inflated), and the variance of a suite's replicate means is
    never below suite_floor - when it is, the suite's deviations are scaled up to it, and a suite
    whose tasks all carry the same p (a suite at the ceiling, or at the floor) draws them from a
    normal distribution of that variance (_normal_deviate). Without the corrections a model that
    passed every sample of every task had the interval (1, 1, 1), and near the ceiling the
    interval covered the score of the task population in 58% of simulated runs (99% of the tasks
    always solved, the others with a chance of 0.3; width 0 in 42% of them); with both the
    coverage on the grid is about 90% to 100% (90% and 80% of the tasks always solved: 91.0% and
    91.7%, about a point of noise - a task of the others is often not in a suite at all) - a
    known limit. The interval is widened to contain I
    and kept inside [0, 1]. floor=False: the bootstrap without the floor (the selftest checks the
    resampling against values known by hand with it)."""
    suites = [s for s in weights if weights[s] > 0]
    i = weighted_score(p_by_suite, weights)
    named = [(s, weights[s], [p_by_suite[s][t] for t in sorted(p_by_suite[s])]) for s in suites]
    named = [(s, w, vals) for s, w, vals in named if vals]
    rng = _rng("interval", name, suites)
    means = _stratum_replicates([(w, vals) for _, w, vals in named], replicates, rng)
    total = [0.0] * replicates
    for j, (s, w, vals) in enumerate(named):
        mu = sum(vals) / float(len(vals))
        dev = [m - mu for m in means[j]]
        if floor:
            k = (k_by_suite or {}).get(s) or infer_k(vals)
            want = suite_floor(vals, k)
            have = sum(d * d for d in dev) / float(replicates)
            if have <= 1e-18:
                sd = math.sqrt(want)
                dev = [sd * _normal_deviate(rng) for _ in range(replicates)]
            elif have < want:
                f = math.sqrt(want / have)
                dev = [d * f for d in dev]
        for b in range(replicates):
            total[b] += w * (mu + dev[b])
    lo, hi = _percentile_interval(total)
    return i, max(0.0, min(lo, i)), min(1.0, max(hi, i))


def _on_a_grid(values):
    """The values as whole numbers of one common unit - [a_1, a_2, ...] with value_i = a_i * unit -
    or None when they do not lie on such a grid. Differences of pass fractions (j/k), divided by
    task counts and multiplied by decimal weights, are fractions with small denominators: each
    value is read as the fraction with a denominator of at most SIGNFLIP_GRID_DENOMINATOR that it
    equals to 1e-13, and the unit is one over the least common multiple of those denominators."""
    fracs, den = [], 1
    for x in values:
        f = fractions.Fraction(x).limit_denominator(SIGNFLIP_GRID_DENOMINATOR)
        if abs(float(f) - x) > 1e-13:
            return None
        fracs.append(f)
        den = den * f.denominator // math.gcd(den, f.denominator)
        if den > SIGNFLIP_GRID_BITS:            # finer than anything that could be counted below
            return None
    ints = [int(f * den) for f in fracs]
    common = 0
    for a in ints:
        common = math.gcd(common, abs(a))
    return [a // common for a in ints] if common > 1 else ints


def _signflip_on_grid(ints):
    """The two-sided sign-flip p-value of whole numbers whose sum is not 0, every sign pattern
    counted. The product of (1 + x^|a|) over the numbers holds, as the coefficient of x^e, how
    many sign patterns give the numbers taken with a plus sign the sum e; the signed sum of such
    a pattern is 2e - total. The product is kept in ONE whole number with n + 1 bits per
    coefficient (no coefficient exceeds 2^n, so none runs into its neighbour): a factor is one
    shift and one addition, and the number of patterns from a threshold on - the sum of the upper
    coefficients, at most 2^n - is the shifted number modulo 2^(n+1) - 1. The patterns at or
    beyond -|sum| are as many as those at or beyond +|sum|."""
    sizes = [abs(a) for a in ints]
    n, total, observed = len(sizes), sum(sizes), abs(sum(ints))
    width = n + 1
    poly = 1
    for a in sizes:
        poly += poly << (a * width)
    upper = (poly >> (((total + observed) // 2) * width)) % ((1 << width) - 1)
    return min(1.0, (2 * upper) / (2 ** n))


def signflip_p(values, rng=None, exact_max=SIGNFLIP_EXACT_MAX, draws=SIGNFLIP_DRAWS, grid=True):
    """Two-sided sign-flip permutation p-value for "the sum of these per-task differences is 0"
    (a task whose difference is 0 carries no information). -> (p, "exact" | "monte-carlo").

    EXACT - every sign pattern counted - in two ways: up to exact_max tasks that differ, by
    splitting the tasks in two halves; beyond that, when the differences are whole multiples of
    one unit (_on_a_grid: they are for pass fractions, task counts and decimal weights) and the
    count fits SIGNFLIP_GRID_BITS, by _signflip_on_grid. Only where neither works: MONTE-CARLO,
    `draws` random sign patterns from `rng` (a seeded generator; paired_difference hands one
    over), with the observed pattern counted in. grid=False leaves the second way out."""
    d = [x for x in values if abs(x) > 1e-12]
    if not d:
        return 1.0, "exact"
    if abs(sum(d)) <= 1e-9:
        return 1.0, "exact"
    obs = abs(sum(d)) - 1e-9
    if len(d) <= exact_max:
        def sums(part):
            acc = [0.0]
            for x in part:
                acc = [a + x for a in acc] + [a - x for a in acc]
            return acc
        left, right = sums(d[:len(d) // 2]), sorted(sums(d[len(d) // 2:]))
        hits = 0
        for a in left:
            hits += len(right) - bisect.bisect_left(right, obs - a)          # a + b >= obs
            hits += bisect.bisect_right(right, -obs - a)                     # a + b <= -obs
        return min(1.0, hits / float(len(left) * len(right))), "exact"
    ints = _on_a_grid(d) if grid else None
    if ints is not None and sum(ints) != 0 and (sum(abs(a) for a in ints) + 1) * (len(ints) + 1) <= SIGNFLIP_GRID_BITS:
        return _signflip_on_grid(ints), "exact"
    rng = rng or _rng("signflip", len(d))
    rand = rng.random
    hits = 1
    for _ in range(draws):
        if abs(sum([x if rand() < 0.5 else -x for x in d])) >= obs:
            hits += 1
    return hits / float(draws + 1), "monte-carlo"


def paired_difference(pa, pb, weights, name_a, name_b, replicates=BOOT_REPLICATES):
    """The paired difference A - B over the tasks both have.

    pa, pb: {suite: {task: pass fraction}}. Only suites with a positive weight in which both
    have at least one task take part; their weights are scaled to sum to 1 (for two ranked
    models that changes nothing). -> {"diff", "lo", "hi", "p", "p_how", "tasks", "differ",
    "a_better", "b_better", "suites": {suite: tasks}, "interval_excludes_0", "p_below",
    "separated"}; diff is None when the two share no task.

    `separated` (the league rule) is true only when BOTH hold: the 95% interval of the
    difference excludes 0 ("interval_excludes_0"), AND the two-sided sign-flip p-value is below
    P_BELOW, 0.05 ("p_below"). The interval alone does not separate - with four or five tasks
    that differ in one direction it is off 0 while p is 0.125 or 0.0625 -, p alone does not,
    and a p-value that is missing (no common task) never does. p_how says how p was computed:
    "exact", or "monte-carlo" with the seeded generator of this pair (signflip_p)."""
    common = {}
    for s, w in weights.items():
        if w > 0 and s in pa and s in pb:
            ids = sorted(set(pa[s]) & set(pb[s]))
            if ids:
                common[s] = ids
    if not common:
        return {"diff": None, "lo": None, "hi": None, "p": None, "p_how": None, "tasks": 0, "differ": 0,
                "a_better": 0, "b_better": 0, "suites": {}, "interval_excludes_0": False, "p_below": False,
                "separated": False}
    total = sum(weights[s] for s in common)
    strata, flat = [], []
    for s in [x for x in weights if x in common]:
        w = weights[s] / total
        d = [pa[s][t] - pb[s][t] for t in common[s]]
        strata.append((w, d))
        flat += [w * x / len(d) for x in d]
    diff = sum(flat)
    key = (name_a, name_b, sorted(common))
    lo, hi = _percentile_interval(_stratified_bootstrap(strata, replicates, _rng("paired", *key)))
    lo, hi = max(-1.0, min(lo, diff)), min(1.0, max(hi, diff))
    p, how = signflip_p(flat, _rng("signflip", *key))
    raw = [x for _, d in strata for x in d]
    excludes, below, separated = separation(lo, hi, p)
    return {"diff": diff, "lo": lo, "hi": hi, "p": p, "p_how": how, "tasks": len(raw),
            "differ": sum(1 for x in raw if abs(x) > 1e-12), "a_better": sum(1 for x in raw if x > 1e-12),
            "b_better": sum(1 for x in raw if x < -1e-12), "suites": {s: len(common[s]) for s in common},
            "interval_excludes_0": excludes, "p_below": below, "separated": separated}


def separation(lo, hi, p):
    """THE LEAGUE RULE, in one place. -> (the interval [lo, hi] of a paired difference excludes 0,
    the sign-flip p-value is below P_BELOW, the two models are separated). Separated means BOTH.
    A p-value that is missing (None) is not below anything; an interval that is missing excludes
    nothing."""
    excludes = lo is not None and hi is not None and bool(lo > 1e-12 or hi < -1e-12)
    below = p is not None and p < P_BELOW
    return excludes, below, excludes and below


def why_together(cmp):
    """Why a model is in the league of the leader it was compared with (cmp: what
    paired_difference returned, not separated; in a table also "p_holm" and "holm_family", the
    p-value adjusted for the comparisons made with that league's leader - see holm_adjusted)."""
    if cmp["diff"] is None:
        return "the two share no task, so nothing separates them"
    if not cmp["interval_excludes_0"]:
        return "the interval of the paired difference includes 0"
    if cmp["p"] is None:
        return "the interval of the paired difference excludes 0, but there is no sign-flip p-value, and a missing one separates nobody"
    adj, family = cmp.get("p_holm"), cmp.get("holm_family") or 1
    if cmp["p"] < P_BELOW and adj is not None and adj >= P_BELOW:
        return ("the interval of the paired difference excludes 0 and the sign-flip p-value is %.4g, but adjusted for the %d "
                "comparisons with the leader (Holm) it is %.4g, not below %.2f" % (cmp["p"], family, adj, P_BELOW))
    return ("the interval of the paired difference excludes 0, but the sign-flip p-value (%.4g) is not below %.2f"
            % (cmp["p"], P_BELOW))


def holm_adjusted(ps):
    """Holm's step-down adjustment of a family of p-values: sorted ascending, the i-th smallest
    (counting from 0) is multiplied by (m - i), the products are made non-decreasing and capped at
    1. A p-value that is missing (None) is read as 1 and its adjusted value is None: it separates
    nobody. Equal p-values get equal adjusted values (the order among them changes nothing), so
    no name decides. A comparison is significant at P_BELOW in Holm's procedure exactly when its
    adjusted value is below P_BELOW. For a family of m comparisons fixed in advance the chance that
    any comparison of models that do not differ is called significant is then at most P_BELOW; a
    league's leader is chosen from the same data, which the adjustment does not cover (THE LEAGUE
    in the head of this file says what that leaves)."""
    m = len(ps)
    order = sorted(range(m), key=lambda i: 1.0 if ps[i] is None else ps[i])
    out, run = [None] * m, 0.0
    for rank, i in enumerate(order):
        p = 1.0 if ps[i] is None else ps[i]
        run = max(run, min(1.0, (m - rank) * p))
        out[i] = None if ps[i] is None else run
    return out


# =============================================================================================
# the table
# =============================================================================================
def score_all(suites, rows_by_suite, arm=None, split_arms=False, cache=None):
    """Every suite's rows scored cell by cell. rows_by_suite: {suite name: [row], or None when
    the suite has no results file}. -> (scored, arms, notes): scored = {suite: score_suite(...)
    or None}, arms = {suite: {arm: rows}}. Raises InputError when a file holds more than one
    sampling arm, or the files are of different arms, and neither `arm` nor `split_arms` says
    what to do about it; and when a file holds rows of one model under more than one sampler
    setting of an arm that is scored (sampler_settings) - for that there is no switch."""
    names = [s.name for s in suites]
    scored, notes, arms = {}, [], {}
    for suite in suites:
        rows = rows_by_suite.get(suite.name)
        if rows is None:
            scored[suite.name] = None
            notes.append("suite %s: no results file - every model lacks it and is unranked" % suite.name)
            continue
        seen = {}
        for row in rows:
            seen[row_arm(row)] = seen.get(row_arm(row), 0) + 1
        arms[suite.name] = seen
        if arm is None and not split_arms and len(seen) > 1:
            raise InputError(
                "suite %s: its results file holds rows of %d sampling arms (%s). One file holds one arm, because a "
                "cell is scored on whatever rows the file holds for it. Name the arm to score with --arm, or give "
                "--split-arms to make every arm a row of its own. Nothing was scored."
                % (suite.name, len(seen), ", ".join("%s %d" % (a, seen[a]) for a in sorted(seen))))
        if arm is not None and len(seen) > (1 if arm in seen else 0):
            notes.append("suite %s: rows of other sampling arms than %r were left out (%s)"
                         % (suite.name, arm, ", ".join("%s %d" % (a, seen[a]) for a in sorted(seen) if a != arm)))
        mixed = sampler_settings(rows, arm=arm)
        if mixed:
            (model, in_arm), per = sorted(mixed.items(), key=lambda kv: (kv[0][0].lower(), kv[0]))[0]
            raise InputError(
                "suite %s: its results file holds rows of %s under %d sampler settings of the sampling arm %r (%s)%s. "
                "The samples of a cell are pooled into one pass fraction, so every row a model has in one results "
                "file must have been generated under ONE sampler setting; the runners refuse to write such a file "
                "(MIXED_LABELS). Move the rows of one setting into a file of their own. Nothing was scored."
                % (suite.name, model, len(per), in_arm, "; ".join("%s, %d row(s)" % (s, per[s]) for s in sorted(per)),
                   " - and %d more model(s) alike" % (len(mixed) - 1) if len(mixed) > 1 else ""))
        scored[suite.name] = score_suite(suite, rows, arm=arm, split_arms=split_arms, cache=cache)
    if arm is None and not split_arms:
        used = sorted(set(a for seen in arms.values() for a in seen))
        if len(used) > 1:
            raise InputError("the results files are of different sampling arms (%s): a table is one arm. Name it "
                             "with --arm, or give --split-arms. Nothing was scored."
                             % "; ".join("%s: %s" % (s, ", ".join(sorted(arms[s]))) for s in names if s in arms))
    return scored, arms, notes


def assign_leagues(ranked, versus):
    """THE LEAGUE RULE over the ranked models (THE LEAGUE in the head of this file). ranked: rows
    {"model", "I", ...} sorted by I, highest first; versus(a, b): paired_difference of a - b.
    Sets "league" and "vs_leader" on every row.

    Round after round, on the models not yet in a league: the LEADERS are every model with the
    highest I (an equal I by 1e-12 - a name decides nothing); every other model is compared with
    each leader, and the comparison least in favour of a separation stands for it (the largest p;
    a missing p or no common task separates nobody). The p-values of the round are adjusted by
    Holm (holm_adjusted); a model is SEPARATED when every interval excludes 0 and its adjusted p
    is below P_BELOW. The league is the leaders and every model whose I is not below the lowest
    I of a model that is not separated: a model separated on its own but with a higher I than one
    that is not stays in the league (vs_leader["separated_alone"]), so that no model of a lower
    league has a higher I than a model of a higher one. The rest go to the next round.
    Until 2026-12-11 there was one leader (the first name among equal I), no adjustment and no
    reaching down (external audit, 1.1)."""
    remaining, league = list(ranked), 0
    while remaining:
        league += 1
        leaders = [r for r in remaining if r["I"] >= remaining[0]["I"] - 1e-12]
        others = [r for r in remaining if r["I"] < remaining[0]["I"] - 1e-12]
        co = [r["model"] for r in leaders]
        for r in leaders:
            r["league"] = league
            r["vs_leader"] = {"leader": r["model"], "is_leader": True, "co_leaders": [m for m in co if m != r["model"]]}
        worst = []                                # per other model: the comparison least in favour of a separation
        for r in others:
            cmps = [dict(versus(m, r["model"]), leader=m) for m in co]
            if any(c["diff"] is None for c in cmps):
                pick = [c for c in cmps if c["diff"] is None][0]
            elif any(c["p"] is None for c in cmps):
                pick = [c for c in cmps if c["p"] is None][0]
            else:
                # the largest p; among equal p the interval nearest to 0; among those the first co-leader
                pick = sorted(cmps, key=lambda c: (-c["p"], c["lo"]))[0]
            worst.append((r, pick, all(c["diff"] is not None and c["interval_excludes_0"] for c in cmps)))
        adjusted = holm_adjusted([None if c["diff"] is None else c["p"] for _, c, _ in worst])
        split = [ex and adj is not None and adj < P_BELOW for (_, _, ex), adj in zip(worst, adjusted)]
        stay = [r["I"] for (r, _, _), s in zip(worst, split) if not s]
        floor = min(stay) if stay else None
        rest = []
        for (r, cmp, _), adj, s in zip(worst, adjusted, split):
            cmp = dict(cmp, p_holm=adj, holm_family=len(worst), separated_unadjusted=cmp["separated"])
            if floor is None or r["I"] < floor - 1e-12:
                rest.append(r)
                continue
            r["league"] = league
            if s:
                because = ("separated from %s on its own (p %.4g, %.4g adjusted by Holm), but a model with a lower I is "
                           "not, and a league reaches down to the lowest I it holds" % (cmp["leader"], cmp["p"], adj))
            else:
                because = why_together(cmp)
            r["vs_leader"] = dict(cmp, separated=False, is_leader=False, co_leaders=co, separated_alone=bool(s), because=because)
        remaining = rest
    return ranked


def build_table(suites, rows_by_suite, weights=None, arm=None, split_arms=False, min_k=STAGE_ONE_K,
                unranked=None, replicates=BOOT_REPLICATES, cache=None, compare=(), weights_note=None):
    """suites: [Suite] - the suites of this table; rows_by_suite: {suite name: [row] or None when
    the suite has no results file}. -> the table as a dict (what v2_table.json holds, plus
    "_scored": the per-sample detail, which pilot_check.py reads and which is never written).
    weights: the weights of I (default: default_weights - the headline weights of these suites).
    Everything that decides - the interval, the paired differences, the leagues, stage two - is
    computed from I under these weights; "I_equal", the index at equal weights, is carried next
    to it and read by nothing. weights_note: what the table says about weights that are given
    (the study says why its weights are equal)."""
    names = [s.name for s in suites]
    if replicates < 1:
        raise InputError("the bootstrap needs at least 1 replicate, not %d" % replicates)
    weights = normalise_weights(weights, names) if weights else default_weights(names)
    equal = equal_weights(weights)
    unranked = dict(unranked or {})
    scored, arms, notes = score_all(suites, rows_by_suite, arm=arm, split_arms=split_arms, cache=cache)
    models = sorted(set(m for s in names if scored[s] for m in scored[s]), key=lambda m: (m.lower(), m))
    bare = {}
    for m in models:
        bare.setdefault(m[:-7] if m.endswith(":latest") else m, []).append(m)
    for group in bare.values():
        if len(group) > 1:
            notes.append("these names differ only by a trailing :latest and are scored as separate models: %s"
                         % ", ".join(group))
    table = []
    for model in models:
        per, why, flags, labels, engines = {}, [], [], {}, {}
        for suite in suites:
            entry = scored[suite.name].get(model) if scored[suite.name] else None
            per[suite.name] = summarize_suite(suite, entry)
            if entry:
                for src, dst in ((entry["labels"], labels), (entry["engines"], engines)):
                    for word, n in src.items():
                        dst[word] = dst.get(word, 0) + n
                if entry["conditions"]:
                    said = "%s: rows generated under other limits than the suite's (%s)" % (
                        suite.name, "; ".join("%s in %d row(s)" % (w, n) for w, n in sorted(entry["conditions"].items())))
                    # a suite with weight 0 is not part of I: what is wrong with its rows is said, and takes
                    # no model out of the ranking (until 2026-12-11 it did; external audit, 1.5)
                    if weights[suite.name] > 0:
                        why.append(said)
                    else:
                        flags.append(said + " - a suite with weight 0, not part of I")
                # a context below the suite's that no run could have filled is said, and is no other limit
                # (the owner's decision of 2026-12-14; _agentic_context)
                for _, b in sorted((entry.get("ctx_below") or {}).items()):
                    flags.append("%s: %d scored run(s) had a context of %d, below the suite's %d, and none could have "
                                 "needed more (largest prompt %d + budget %d = %d tokens) - not other limits, by the "
                                 "owner's decision of %s" % (suite.name, b["rows"], b["ctx"], b["want"], b["peak"],
                                                             b["budget"], b["peak"] + b["budget"], CTX_DECISION))
                # a run flagged as cut by the engine that could not have reached the window is counted, and said
                # (the owner's decision of 2026-12-16; agentic_cut_counted)
                for _, c in sorted((entry.get("cut_counted") or {}).items()):
                    flags.append("%s: %d scored run(s) flagged as cut by the engine's context (meta.ctx_truncated_suspect, "
                                 "a prompt count far below the text sent) are counted: %s context %d, largest prompt %d + "
                                 "budget %d = %d <= %d tokens, so no request could have reached the window - by the "
                                 "owner's decision of %s" % (suite.name, c["rows"], c["engine"], c["ctx"], c["peak"],
                                                             c["budget"], c["peak"] + c["budget"], c["ctx"], CUT_DECISION))
                if entry["unknown"]:
                    flags.append("%s: %d row(s) name a test that is not in the tests file" % (suite.name, entry["unknown"]))
                if per[suite.name]["no_answer"]:
                    flags.append("%s: %d of %d sample(s) hold no answer (a transport failure, an error text or an empty "
                                 "reply) and are scored as failed samples"
                                 % (suite.name, per[suite.name]["no_answer"], per[suite.name]["samples"]))
                # LIMITS: a sample cut by the budget is no error; until it is generated again with a raised budget it
                # is scored as a failed sample, and said
                ps = per[suite.name]
                if ps["limit_cut"]:
                    flags.append("%s: %d of %d sample(s) were cut by the token budget - NOT an error (the owner's rule on "
                                 "limits): scored as failed samples until they are generated again with the budget "
                                 "raised x2, then x4 (and x8 where the owner says so)" % (suite.name, ps["limit_cut"], ps["samples"]))
                if ps["looped"]:
                    flags.append("%s: %d of %d sample(s) looped - generated again with the budget raised, the model repeated "
                                 "the same text until that budget cut it too: the model's failure, scored as failed samples "
                                 "and not raised further (the owner's decision of %s)"
                                 % (suite.name, ps["looped"], ps["samples"], LOOP_DECISION))
                if ps["raised"]:
                    flags.append("%s: %s sample(s) cut by the token budget were generated again with the budget raised; "
                                 "the raised generation is scored in the cut one's place (the owner's decision of %s)"
                                 % (suite.name, ", ".join("%s: %d" % (k, n) for k, n in sorted(ps["raised"].items(),
                                                                                            key=lambda kv: int(kv[0][1:]))),
                                    LIMIT_DECISION))
                for key, held in sorted((ps.get("first_raised") or {}).items()):
                    flags.append("%s: %d of %d sample(s) were generated with the budget raised %s from the first draw on; %d of "
                                 "them used more than the suite's own budget" % (suite.name, held["n"], ps["samples"], key, held["over"]))
                if ps["raise_unused"]:
                    flags.append("%s: %d raised row(s) take no sample's place (the sample they name was not cut by the "
                                 "budget, or the step before was not cut, or they hold no answer) and are not scored"
                                 % (suite.name, ps["raise_unused"]))
                # DRAWN AGAIN
                if ps["redrawn"]:
                    flags.append("%s: %d sample(s) had ended by themselves in the middle of the reasoning, without an answer; "
                                 "they were drawn again under the same limits (three draws at most), and that generation is "
                                 "scored in their place (the owner's decision of %s)" % (suite.name, ps["redrawn"], REDRAW_DECISION))
                if ps["broke_off"]:
                    flags.append("%s: %d of %d sample(s) ended by themselves in the middle of the reasoning, without an answer: "
                                 "scored as failed samples unless another draw under the same limits (three at most) answers"
                                 % (suite.name, ps["broke_off"], ps["samples"]))
                if ps["redraw_unused"]:
                    flags.append("%s: %d row(s) drawn again take no sample's place (the draw before did not break off, or they "
                                 "hold nothing) and are not scored" % (suite.name, ps["redraw_unused"]))
        for s in names:
            if weights[s] > 0 and not per[s]["complete"]:
                why.append("%s %s" % (s, per[s]["status"]))
        # k of the suites that are part of I (weight above 0): what stage two and the column k read. Until
        # 2026-12-11 a suite with weight 0 counted here too - k = 3 in it listed a model with k = 5 in every
        # suite of I as "needs k = 5" (external audit, 1.5)
        ks = [(s, per[s]["k_min"], per[s]["k_max"]) for s in names if per[s]["k_min"] is not None and weights[s] > 0]
        k_min = min([k for _, k, _ in ks]) if ks else None
        k_max = max([k for _, _, k in ks]) if ks else None
        mixed_inside = [s for s, lo, hi in ks if lo != hi]
        if mixed_inside:
            k_text = "%d-%d MIXED" % (k_min, k_max)
            flags.append("cells of one suite hold different numbers of samples (%s): the run is not finished"
                         % ", ".join(mixed_inside))
        elif ks and k_min != k_max:
            k_text = "/".join(str(lo) for _, lo, _ in ks) + " DIFFERS"
            flags.append("k differs between suites (%s)" % ", ".join("%s %d" % (s, lo) for s, lo, _ in ks))
        else:
            k_text = str(k_min) if ks else "-"
        ranked_k = [per[s]["k_min"] for s in names if weights[s] > 0 and per[s]["k_min"] is not None]
        if ranked_k and min(ranked_k) < min_k:
            why.append("k = %d: stage one asks for %d samples per cell" % (min(ranked_k), min_k))
        if model in unranked:
            why.append("unranked by declaration: %s" % unranked[model])
        row = {"model": model, "ranked": not why, "why_unranked": why, "k": k_text, "k_min": k_min, "k_max": k_max,
               "sampling": sorted(labels), "engines": sorted(engines), "flags": flags, "suites": per,
               "I": None, "interval": None, "I_equal": None, "league": None, "vs_leader": None, "stage_two": None}
        if row["ranked"]:
            p = {s: per[s]["p"] for s in names if weights[s] > 0}
            i, lo, hi = score_interval(p, weights, model, replicates, k_by_suite=dict((s, per[s]["k_min"]) for s in p))
            row["I"], row["interval"] = i, [lo, hi]
            row["I_equal"] = weighted_score(p, equal)      # information: nothing below reads it
        table.append(row)
    for name in sorted(unranked):
        if name not in models:
            notes.append("--unranked names %r, which has no rows" % name)

    # ---- leagues (THE LEAGUE in the head of this file): paired difference to the league's leader(s), never an
    # overlap of two intervals. A model leaves the league only when, against EVERY co-leader, the interval
    # excludes 0, and its sign-flip p (the largest over the co-leaders), adjusted by Holm over the comparisons
    # of the round, is below P_BELOW; the league then reaches down by I to the lowest model that stays ----
    ranked = sorted([r for r in table if r["ranked"]], key=lambda r: (-r["I"], r["model"].lower(), r["model"]))
    p_of = dict((r["model"], dict((s, r["suites"][s]["p"]) for s in names)) for r in table)
    memo = {}

    def versus(a, b, w=None):
        # the memo key holds the weights themselves: until 2026-12-11 it held only the names of the suites,
        # and a second call with other weights on the same suites got the first call's answer (external audit, 1.7)
        key = (a, b, None if w is None else tuple(sorted((s, float(v)) for s, v in w.items())))
        if key not in memo:
            memo[key] = paired_difference(p_of[a], p_of[b], w or weights, a, b, replicates)
        return memo[key]
    assign_leagues(ranked, versus)
    top = ranked[0] if ranked else None
    for r in ranked:                              # what separated a model of a lower league from the TOP leader
        if r["league"] != 1:
            r["vs_top"] = versus(top["model"], r["model"])

    # ---- stage two: every model within the margin and every model of league 1, by rule ----
    stage = {"leader": top["model"] if top else None, "threshold": None, "needs_k": [], "done": [], "below": [],
             "rule": "every ranked model with I >= I_leader - %.2f, and every model of league 1, whose cells hold fewer "
                     "than %d samples" % (STAGE_TWO_MARGIN, STAGE_TWO_K)}
    if top:
        stage["threshold"] = top["I"] - STAGE_TWO_MARGIN
        for r in ranked:
            # league 1 too since 2026-12-11 (external audit, 1.1): a model the data cannot tell from the leader
            # below the margin stayed at k = 3 while a model of league 2 inside the margin was given k = 5
            if r["I"] >= stage["threshold"] - 1e-12 or r["league"] == 1:
                if r["k_min"] < STAGE_TWO_K:
                    r["stage_two"] = "needs k = %d" % STAGE_TWO_K
                    stage["needs_k"].append(r["model"])
                else:
                    r["stage_two"] = "has k = %d" % r["k_min"]
                    stage["done"].append(r["model"])
            else:
                r["stage_two"] = "not needed"
                stage["below"].append(r["model"])

    comparisons = []
    for a, b in compare:
        for name in (a, b):
            if name not in p_of:
                raise InputError("--compare: no model %r in the results (models: %s)" % (name, ", ".join(models) or "none"))
        item = {"a": a, "b": b, "I": versus(a, b), "suites": {}}
        for s in names:
            one = versus(a, b, {s: 1.0})
            if one["diff"] is not None:
                n = one["tasks"]
                item["suites"][s] = dict(one, in_tasks=[one["diff"] * n, one["lo"] * n, one["hi"] * n])
        comparisons.append(item)

    rules = scoring_rules_version()
    order = sorted(table, key=lambda r: (0, r["league"], -r["I"], r["model"].lower()) if r["ranked"] else (1, 0, 0, r["model"].lower()))
    return {
        "scoring_rules": rules,
        "suites": [{"name": s.name, "weight": weights[s.name], "tasks": len(s.ids), "annulled": s.annulled,
                    "graded_by": s.source, "tests": s.header, "arms": arms.get(s.name)} for s in suites],
        "weights": weights, "default_weights": all(abs(weights[s] - v) < 1e-12 for s, v in default_weights(names).items()),
        "weights_fixed": WEIGHTS_FIXED, "weights_note": weights_note, "equal_weights": equal,
        "arm": arm, "split_arms": bool(split_arms), "min_k": min_k,
        "resampling": {"seed": RESAMPLING_SEED, "bootstrap_replicates": replicates, "level": LEVEL,
                       "p_below": P_BELOW, "signflip_exact_up_to": SIGNFLIP_EXACT_MAX, "signflip_draws": SIGNFLIP_DRAWS,
                       "league_rule": "the leaders of a league are the models with its highest I; a model is separated "
                                      "from them only when BOTH hold against every leader: the paired %d%% interval of "
                                      "the difference excludes 0, and the two-sided sign-flip p-value (the largest over "
                                      "the leaders), adjusted by Holm over the comparisons of the league, is below %.2f; "
                                      "a league is its leaders, every model not separated from them, and every model "
                                      "with an I not below the lowest of those (since 2026-12-11, external audit)"
                                      % (round(LEVEL * 100), P_BELOW),
                       "interval": "bootstrap of the tasks, deviations scaled by sqrt(n/(n-1)), the variance of every "
                                   "suite at least its smoothed binomial variance (since 2026-12-11, external audit)"},
        "rules": {"stage_one_k": STAGE_ONE_K, "stage_two_k": STAGE_TWO_K, "stage_two_margin": STAGE_TWO_MARGIN},
        "models": order, "stage_two": stage, "comparisons": comparisons, "notes": notes, "_scored": scored,
    }


def scoring_rules_version():
    """PROTOCOL_VERSION of bench/scoring.py - the version of the scoring rules - or None when that
    file is not in the benchmark folder. Never a constant of this file."""
    if not os.path.isfile(os.path.join(BENCH, "scoring.py")):
        return None
    if BENCH not in sys.path:
        sys.path.append(BENCH)
    try:
        import scoring
    except Exception:
        return None
    return getattr(scoring, "PROTOCOL_VERSION", None)


def suites_left_out(names):
    """The suites of Benchmark v2.0 that a table over the suites `names` does not cover, in the
    order of SUITE_ORDER. Such a table says so (render_markdown, "suites_left_out" in the JSON)."""
    return [s for s in SUITE_ORDER if s not in names]


def problems(table):
    """True when something could not be scored: a cell that mixes rows with and without a sample
    index, holds a sample index that is not a whole number, a damaged row or a scored row
    without a verdict; or rows that cannot be matched to the instance set of the tests file
    (another set, or none recorded)."""
    for name, per_model in (table.get("_scored") or {}).items():
        for entry in (per_model or {}).values():
            if entry["errors"] or entry["foreign"]:
                return True
    return False


# =============================================================================================
# output
# =============================================================================================
def _f(x, fmt="%.3f", missing="-"):
    return fmt % x if x is not None else missing


def _p(p, how=None):
    """A sign-flip p-value as the table prints it; one that was estimated says so."""
    if p is None:
        return "no p-value"
    return ("p < 0.001" if p < 0.001 else "p = %.3f" % p) + (" (Monte-Carlo)" if how == "monte-carlo" else "")


def weights_text(table):
    """What the table says about the weights of its I, in brackets after the formula."""
    names = [s["name"] for s in table["suites"]]
    if table.get("weights_note"):
        return table["weights_note"]
    if not table["default_weights"]:
        return "NOT the headline weights"
    if sorted(names) == sorted(SUITE_ORDER):
        return "the headline weights, fixed on %s, before any row of Benchmark v2.0 existed" % table.get("weights_fixed", WEIGHTS_FIXED)
    return "the default weights of these suites, scaled to sum to 1"


def render_markdown(table, title="Benchmark v2.0"):
    names = [s["name"] for s in table["suites"]]
    w = table["weights"]
    out = ["# %s - table" % title, ""]
    out.append("Scoring rules: %s. Graded by: %s." % (
        "protocol %s (bench/scoring.py)" % table["scoring_rules"] if table["scoring_rules"]
        else "bench/scoring.py is not importable here, so no version of the scoring rules is named",
        "; ".join("%s - %s" % (s["name"], s["graded_by"]) for s in table["suites"])))
    out.append("Task sets: " + "; ".join("%s - %s, set %s, seed entry %s, %d tasks%s" % (
        s["name"], s["tests"].get("benchmark") or "?", s["tests"].get("set"), s["tests"].get("seed"), s["tasks"],
        (", annulled and in no count: " + ", ".join(sorted(s["annulled"]))) if s["annulled"] else "") for s in table["suites"]) + ".")
    arms = sorted(set(a for s in table["suites"] for a in (s["arms"] or {})))
    out.append("Sampling arm: %s." % (table["arm"] or ("every arm is a row of its own" if table["split_arms"] else ", ".join(arms) or "-")))
    out.append("I = " + " + ".join("%.3g x %s" % (w[s], s) for s in names if w[s] > 0) + " (%s)." % weights_text(table))
    eq = table.get("equal_weights") or equal_weights(w)
    out.append("\"I at equal weights\" (%s) is printed next to I for information and decides nothing: places, intervals, "
               "leagues and stage two use I." % " + ".join("%.3g x %s" % (eq[s], s) for s in names if eq[s] > 0))
    if table.get("suites_left_out"):
        out.append("NOTE: this table covers %d of the %d suites of Benchmark v2.0; left out: %s. Its I, places and leagues "
                   "are those of the suites named above, not of the full table."
                   % (len(names), len(names) + len(table["suites_left_out"]), ", ".join(table["suites_left_out"])))
    r = table["resampling"]
    out.append("Interval of I: bootstrap over tasks, stratified by suite, %d replicates, seed %d, %d%%; the deviations of "
               "a suite are scaled by sqrt(n/(n-1)), and its variance is never below the binomial variance of its pass "
               "rate (smoothed: (passes + 1/2) / (samples + 1)). League: paired difference to the league's leader over "
               "the common tasks; the leaders of a league are all models with its highest I. A model is separated from "
               "them only when BOTH hold against every leader: the %d%% interval of the difference excludes 0, and the "
               "two-sided sign-flip p-value, adjusted by Holm over the comparisons with the leader(s) in that league, "
               "is below %.2f. A league is its leaders, every model not separated from them, and every model whose I is "
               "not below the lowest I among those. The p-value is exact (every sign pattern counted) unless it is "
               "marked Monte-Carlo (%d seeded sign patterns)."
               % (r["bootstrap_replicates"], r["seed"], round(r["level"] * 100), round(r["level"] * 100),
                  r.get("p_below", P_BELOW), r.get("signflip_draws", SIGNFLIP_DRAWS)))
    if table["min_k"] != STAGE_ONE_K:
        out.append("NOTE: this table ranks models from k = %d; the rule of stage one is k = %d." % (table["min_k"], STAGE_ONE_K))
    out += ["", "| league | model | k | I | 95% interval | I at equal weights | leader - model [95% interval], p | "
            + " | ".join(names) + " | stage two |",
            "|---|---|---|---|---|---|---|" + "---|" * (len(names) + 1)]
    for m in table["models"]:
        cells = []
        for s in names:
            v = m["suites"][s]
            if v["complete"]:
                cells.append("%.3f" % v["mean"])
            elif v["attempted"]:
                cells.append("INCOMPLETE %d/%d (%s)" % (v["attempted"], v["n"], _f(v["partial_mean"])))
            else:
                cells.append("no rows")
        if not m["ranked"]:
            out.append("| unranked | %s | %s | - | - | - | - | %s | - |" % (m["model"], m["k"], " | ".join(cells)))
            continue
        vs = m["vs_leader"]
        below = table["resampling"].get("p_below", P_BELOW)
        if vs["is_leader"]:
            versus = "leader of league %d" % m["league"]
            if vs.get("co_leaders"):
                versus += " (the same I as %s)" % ", ".join(vs["co_leaders"])
        elif vs["diff"] is None:
            versus = "no task in common with the leader"
        else:
            versus = "%+.3f [%+.3f, %+.3f], %s" % (vs["diff"], vs["lo"], vs["hi"], _p(vs["p"], vs.get("p_how")))
            if vs.get("p_holm") is not None and (vs.get("holm_family") or 1) > 1:
                versus += ", Holm %s" % _p(vs["p_holm"])
            if len(vs.get("co_leaders") or ()) > 1:
                versus += " (to %s, the least separated of the leaders)" % vs["leader"]
            if vs.get("separated_alone"):
                versus += " - separated on its own, in the league because a model with a lower I is not separated"
            elif vs.get("interval_excludes_0"):   # the reader sees an interval off 0 next to a model that was not separated
                versus += " - not separated: " + (
                    "there is no p-value" if vs["p"] is None else
                    "p is not below %.2f" % below if vs["p"] >= below else
                    "p adjusted by Holm is not below %.2f" % below if vs.get("p_holm") is not None and vs["p_holm"] >= below else
                    "the interval to another leader includes 0")
        if m["league"] != 1 and m.get("vs_top"):
            t = m["vs_top"]
            versus += "; to the top leader %+.3f [%+.3f, %+.3f], %s" % (t["diff"], t["lo"], t["hi"], _p(t["p"], t.get("p_how")))
        out.append("| %d | %s | %s | %.3f | %.3f - %.3f | %s | %s | %s | %s |" % (
            m["league"], m["model"], m["k"], m["I"], m["interval"][0], m["interval"][1], _f(m.get("I_equal")), versus,
            " | ".join(cells), m["stage_two"] or "-"))
    st = table["stage_two"]
    out += ["", "## Stage two", ""]
    if st["leader"] is None:
        out.append("No ranked model: nothing to decide.")
    else:
        out.append("Rule: %s. Leader %s; threshold I >= %.3f." % (st["rule"], st["leader"], st["threshold"]))
        out.append("Needs k = %d: %s." % (STAGE_TWO_K, ", ".join(st["needs_k"]) or "nobody"))
        if st["done"]:
            out.append("Inside the margin with k >= %d already: %s." % (STAGE_TWO_K, ", ".join(st["done"])))
        if st["below"]:
            out.append("Below the margin, k = %d is enough: %s." % (STAGE_ONE_K, ", ".join(st["below"])))
    unranked = [m for m in table["models"] if not m["ranked"]]
    if unranked:
        out += ["", "## Unranked", ""]
        for m in unranked:
            out.append("- %s: %s" % (m["model"], "; ".join(m["why_unranked"])))
    out += ["", "## Cost and conditions", "",
            "Median over the tasks of the per-task median over the scored samples: output tokens / seconds"
            + (" / tool calls (agentic)." if "agentic" in names else "."), "",
            "| model | sampling (as the rows say) | engine | " + " | ".join(names) + " | unfinished generations |",
            "|---|---|---|" + "---|" * (len(names) + 1)]
    for m in table["models"]:
        cells, cut, raised, loops = [], {}, {}, 0
        for s in names:
            v = m["suites"][s]
            text = "%s tok / %s s" % (_f(v["tokens_median"], "%.0f"), _f(v["seconds_median"], "%.1f"))
            if s == "agentic":
                text += " / %s calls" % _f(v["calls_median"], "%g")
            cells.append(text if v["attempted"] else "-")
            for kind, n in v["unfinished"].items():
                cut[kind] = cut.get(kind, 0) + n
            for key, n in (v.get("raised") or {}).items():
                raised[key] = raised.get(key, 0) + n
            loops += v.get("looped") or 0
        total = sum(m["suites"][s]["samples"] for s in names)
        said = (", ".join("%s %d" % (k, cut[k]) for k in sorted(cut)) + " of %d" % total) if cut else "none of %d" % total
        if sum(n for k, n in cut.items() if k in LIMIT_KINDS) > loops:
            said += " (cap / length: the budget, not an error%s)" % ("; but %d of them looped: the model's failure" % loops if loops else "")
        elif loops:
            said += " (looped: the model's failure)"
        if raised:
            said += "; raised and scored: " + ", ".join("%s %d" % (k, raised[k]) for k in sorted(raised, key=lambda k: int(k[1:])))
        out.append("| %s | %s | %s | %s | %s |" % (
            m["model"], ", ".join(m["sampling"]) or "-", ", ".join(m["engines"]) or "-", " | ".join(cells), said))
    flagged = [(m["model"], f) for m in table["models"] for f in m["flags"]]
    if flagged or table["notes"]:
        out += ["", "## Notes", ""]
        out += ["- %s: %s" % mf for mf in flagged]
        out += ["- %s" % n for n in table["notes"]]
    if table["comparisons"]:
        out += ["", "## Paired comparisons", ""]
        for c in table["comparisons"]:
            i = c["I"]
            out.append("**%s minus %s**" % (c["a"], c["b"]))
            if i["diff"] is not None:
                out.append("- I over the common tasks: %+.3f, 95%% interval %+.3f to %+.3f, sign-flip %s (%s); "
                           "%d of %d tasks differ (first better on %d, second on %d)"
                           % (i["diff"], i["lo"], i["hi"], _p(i["p"]), i["p_how"], i["differ"], i["tasks"], i["a_better"], i["b_better"]))
            for s, v in c["suites"].items():
                out.append("- %s: %+.2f of %d tasks, 95%% interval %+.2f to %+.2f, sign-flip %s (%s); %d task(s) "
                           "differ (first better on %d, second on %d)"
                           % (s, v["in_tasks"][0], v["tasks"], v["in_tasks"][1], v["in_tasks"][2], _p(v["p"]), v["p_how"],
                              v["differ"], v["a_better"], v["b_better"]))
            out.append("")
    return "\n".join(out).rstrip("\n") + "\n"


def to_json(table):
    """The table without the per-sample detail, as text (sorted keys: the same input, the same bytes)."""
    doc = {k: v for k, v in table.items() if not k.startswith("_")}
    return json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


# =============================================================================================
# command line
# =============================================================================================
def _pairs(items, what):
    out = {}
    for item in items or ():
        if "=" not in item:
            raise InputError("%s: write NAME=VALUE, not %r" % (what, item))
        k, v = item.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description="The table of Benchmark v2.0 (see the head of this file).")
    ap.add_argument("--dir", default=BENCH, help="folder of the results files (default: the benchmark folder, %s)" % BENCH)
    ap.add_argument("--results", action="append", metavar="SUITE=FILE", help="a results file of a suite, by name")
    ap.add_argument("--tests", action="append", metavar="SUITE=FILE", help="the tests file of a suite (default: tests.json, the live set)")
    ap.add_argument("--public", action="store_true", help="rows were generated from the public sets (tests_public.json)")
    ap.add_argument("--suites", default=None, help="comma-separated suites of this table (default: all five)")
    ap.add_argument("--weights", default=None, metavar="SUITE=W,...",
                    help="weights of I (default, the headline weights: %s)" % ", ".join("%s %g" % (s, DEFAULT_WEIGHTS[s]) for s in SUITE_ORDER))
    ap.add_argument("--arm", default=None, help="score only the rows of this sampling arm (unpinned, protocol, ...)")
    ap.add_argument("--split-arms", action="store_true", help="every sampling arm is a row of its own: 'model [arm]'")
    ap.add_argument("--min-k", type=int, default=STAGE_ONE_K, help="samples per cell a model needs to be ranked (default %d, the rule)" % STAGE_ONE_K)
    ap.add_argument("--unranked", action="append", metavar="MODEL=REASON", help="show this model without a place, with the reason")
    ap.add_argument("--compare", action="append", nargs=2, metavar=("A", "B"), help="also print the paired difference A - B")
    ap.add_argument("--agentic-trust", action="store_true", help="agentic: the verdicts the harness recorded, nothing executed")
    ap.add_argument("--agentic-isolation", choices=("docker", "none"), default=None, help="agentic: where the replay executes the files")
    ap.add_argument("--accept-no-isolation", default=None, metavar="TEXT", help="with --agentic-isolation none: who accepted it and why")
    ap.add_argument("--docker-image", default=None, help="with --agentic-isolation docker")
    ap.add_argument("--out-dir", default=None, help="where v2_table.json and v2_table.md go (default: --dir)")
    ap.add_argument("--no-write", action="store_true", help="print only")
    ap.add_argument("--replicates", type=int, default=BOOT_REPLICATES, help="bootstrap replicates (default %d)" % BOOT_REPLICATES)
    ap.add_argument("--cache", default=None, metavar="FILE", help="keep verdicts of rows already graded by exactly this code")
    ap.add_argument("--study", action="store_true", help="the sampling study of 2026-12-05 with the published-table graders")
    return ap.parse_args(argv)


STUDY_WEIGHTS_NOTE = ("equal weights: these are the task sets of the published tables, not the five suites the headline "
                      "weights of Benchmark v2.0 are defined for")


def study_weights(suites):
    """The weights of the --study table: the same for each of its task sets (see STUDY_WEIGHTS_NOTE)."""
    return dict((s.name, 1.0) for s in suites)


def study_pairs(rows_by_suite):
    """[("model [unpinned]", "model [protocol]"), ...] for every model whose rows hold the arm
    that sends no sampler field next to another arm: the no-sampler arm minus the other."""
    arms = {}
    for rows in rows_by_suite.values():
        for row in rows or ():
            arms.setdefault(row.get("model"), set()).add(row_arm(row))
    return [("%s [unpinned]" % m, "%s [%s]" % (m, other)) for m in sorted(arms, key=str) if "unpinned" in arms[m]
            for other in sorted(arms[m] - {"unpinned"})]


def run(a):
    weights = None
    if a.weights:
        try:
            weights = {k: float(v) for k, v in _pairs(a.weights.split(","), "--weights").items()}
        except ValueError:
            raise InputError("--weights: write SUITE=NUMBER,..., not %r" % a.weights)
    if a.replicates < 1:
        raise InputError("--replicates must be at least 1, not %d" % a.replicates)
    if a.min_k < 1:
        raise InputError("--min-k must be at least 1, not %d" % a.min_k)
    unranked = _pairs(a.unranked, "--unranked")
    compare = [tuple(c) for c in (a.compare or ())]
    arm = arm_of(a.arm) if a.arm else None
    weights_note = None
    if a.study:
        suites = load_study_suites(BENCH)
        files = {s.name: os.path.join(a.dir, STUDY_FILES[s.name]) for s in suites}
        split, title, stem = True, "Sampling study of 2026-12-05 (published-table graders)", "v2_aggregate_study"
        if weights is None:                     # other task sets than Benchmark v2.0: its headline weights are not theirs
            weights, weights_note = study_weights(suites), STUDY_WEIGHTS_NOTE
    else:
        names = [s.strip() for s in (a.suites.split(",") if a.suites else SUITE_ORDER) if s.strip()]
        for s in names:
            if s not in SUITE_ORDER:
                raise InputError("no suite %r (the suites: %s)" % (s, ", ".join(SUITE_ORDER)))
        tests = _pairs(a.tests, "--tests")
        files = {s: os.path.join(a.dir, "results_v2_%s.jsonl" % s) for s in names}
        files.update(_pairs(a.results, "--results"))
        agentic = None
        if a.agentic_trust:
            agentic = {"mode": "trust"}
        elif a.agentic_isolation:
            agentic = {"mode": a.agentic_isolation, "accepted_by": a.accept_no_isolation, "image": a.docker_image}
        suites = []
        for s in names:
            if s == "agentic" and not os.path.isfile(files[s]) and agentic is None:
                # no agentic rows to grade: the suite is loaded without executing anything
                suites.append(load_v2_suite(s, tests.get(s), a.public, {"mode": "trust"}))
            else:
                suites.append(load_v2_suite(s, tests.get(s), a.public, agentic))
        split, title, stem = a.split_arms, "Benchmark v2.0", "v2_table"
    for what, given in (("--weights", weights or {}), ("--results", _pairs(a.results, "--results")),
                        ("--tests", _pairs(a.tests, "--tests"))):
        strangers = sorted(set(given) - set(s.name for s in suites))
        if strangers:
            raise InputError("%s names %s, which is not a suite of this table (%s)"
                             % (what, ", ".join(strangers), ", ".join(s.name for s in suites)))
    rows = {}
    for s in suites:
        rows[s.name] = read_rows(files[s.name]) if os.path.isfile(files[s.name]) else None
    if all(v is None for v in rows.values()):
        raise InputError("no results file found: %s" % ", ".join(files[s.name] for s in suites))
    if a.study and not compare:                 # the question of the study: one model, its arms
        compare = study_pairs(rows)
    cache = VerdictCache(a.cache, code_fingerprint(suites)) if a.cache else None
    table = build_table(suites, rows, weights=weights, arm=arm, split_arms=split, min_k=a.min_k, unranked=unranked,
                        replicates=a.replicates, cache=cache, compare=compare, weights_note=weights_note)
    if cache is not None:
        cache.save()
    table["files"] = {s.name: os.path.basename(files[s.name]) if rows[s.name] is not None else None for s in suites}
    # a table built with --suites over fewer than the five suites says so (the study is no v2.0 table)
    table["suites_left_out"] = [] if a.study else suites_left_out(table["weights"])
    text = render_markdown(table, title)
    sys.stdout.write(text)
    if not a.no_write and (a.out_dir or not a.study):
        out_dir = a.out_dir or a.dir
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, stem + ".json"), "w", encoding="utf-8", newline="\n") as f:
            f.write(to_json(table))
        with open(os.path.join(out_dir, stem + ".md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("\nwrote %s and %s" % (os.path.join(out_dir, stem + ".json"), os.path.join(out_dir, stem + ".md")))
    return 1 if problems(table) else 0


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    try:
        return run(parse_args(argv))
    except InputError as e:
        print("aggregate.py: %s" % e, file=sys.stderr)
        return 2
    except OverflowError as e:
        print("aggregate.py: %s" % too_large(e), file=sys.stderr)
        return 2


def too_large(e):
    """What the command line says when an OverflowError reaches it: a row carries a number that
    no float can hold - a time or a number of calls of hundreds of digits - at a place where a
    median or a share is computed. No runner writes such a row. (A recorded BUDGET or a TOKEN
    COUNT of that size does not get here when the suite is one of the five of bench/v2: its
    checker's damaged() names the row and score_suite makes the cell an error.) Nothing is
    scored, exit code 2 - a message, not a traceback."""
    import traceback
    where = traceback.extract_tb(e.__traceback__)[-1]
    return ("a number in the results is too large to compute with (%s: %s; %s, line %d of %s). Some row carries a count of "
            "hundreds of digits where a median or a share is computed - nothing was scored"
            % (type(e).__name__, e, where.name, where.lineno, os.path.basename(where.filename)))


if __name__ == "__main__":
    sys.exit(main())
