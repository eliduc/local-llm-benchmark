#!/usr/bin/env python3
"""Self-test of the agentic suite.  Exit code 0 only if every check holds.

    python selftest.py              # everything (measured once: about 7 minutes on the grading host, busy with other jobs)
    python selftest.py --quick      # skip the extra seeds and the answers that fail by time limit
    python selftest.py --also-python C:/path/to/python3.12.exe
                                    # also: every ag06 answer gets the SAME verdict under that interpreter
    python selftest.py --real-docker python:3.12-slim
                                    # also: part R - the container path with the REAL docker and that image
                                    # (needs a running daemon and the image on the machine; nothing is pulled)
    python selftest.py --seed-table # nothing else: the 24 fixed seeds 910000 + 7919*k generated with verification,
                                    # the public reference answers run against them, and the answers of seeds that
                                    # drew the same rules run against each other - the two tables of README.md
    python selftest.py --rule-table # nothing else: each of the 40 sets of rules of ag06 through the real hidden
                                    # batteries - untouched repository, reference, every alternative and wrong answer.
                                    # --shard I/N takes every N-th set (N commands side by side); --cross adds the
                                    # reference answers of the 39 other sets through the real battery of each set;
                                    # --family ag05 does the same for the 240 sets of rules of ag05

There is no GPU here, so the model is a scripted mock endpoint (mock_server.py) that replays
tool calls over real HTTP.  What this script executes is the suite's own: scripted agents and
the reference / wrong answers the generator wrote - no model output - so it runs them with
isolation "none" and says so (SELFTEST_ACCEPTS).  The container mode is exercised against a FAKE
docker program written into a temporary directory (it logs its command lines and runs the
command on this machine): command construction, the refusals and the handling of what docker
answers are checked; that a real container isolates is NOT - part R does that where docker runs.

Both instance sets are checked: the public one (tests_public.json, ref_public/) in full, the
live one (tests.json, ref/ - when it is here) in parts A, B and L.  The live seed is read from
bench/v2/seed_live.txt for part A and is never printed.

What is proven:

  A  generator   each tests file is exactly what gen.py produces for its seed; another seed gives
                 other instances; every task satisfies the suite contract; both tests files carry
                 the fingerprint of their tests; the live set says "live-<that fingerprint>" where
                 the public one carries its seed, and the seed's digits are in none of its files
  B  tasks       per task, from the files in ref_public/ and ref/:  the untouched repository fails its visible
                 tests (exactly the documented ones) and the hidden battery; the reference
                 leaves the visible tests in the documented state; every alternative right
                 answer passes; every plausible WRONG answer fails (>= 2 per task), including
                 the ones that turn the visible tests green
  S  seeds       what a seed changes, said of the GENERATOR on fixed seeds (never by comparing the live
                 set with the public one, so that a rotated seed leaves every check as it was): over
                 the 24 seeds 910000 + 7919*k every task has at least 12 different opening messages,
                 24 repositories, 24 hidden batteries and at least 4 different reference answers
                 apart from the names, and none has the public opening message or the public
                 answer, nor a single file of the public answer; the package names come from pools
                 of 100 and more; the rule that draws a
                 task again until its opening message and its reference answer differ from the
                 public instance's and no single file of its answer is the public file of the same
                 place (gen.instantiate) - on scripted families and on the first fixed
                 seed that needs it - stops the generator for a family with one wording unless it is
                 a named exception, and there is none; the generator's last guard - with the redraw
                 rule taken out, an instance on which the public answer passes is RUN, found and not
                 written; `gen.py --live` refuses a seed file that holds the public seed; on the two
                 sets on disk, the one thing the generator guarantees for every seed: no live
                 opening message is the public one, and the public reference answers fail every live
                 hidden battery.  (NOT guaranteed, and printed: pairs of the 24 seeds that drew the
                 same answer for a task - the generator keeps a seed apart from the public instance,
                 not two other seeds from each other)
  V  answer files the finding of the external auditor of 2026-12-09 (files of the public answers that
                 were the same in the live ones), for all six families: which files of a reference
                 answer have ONE text for every seed apart from the seeded names - exactly those
                 gen.ONE_TEXT_FILES lists, each printed as a NOTE with its share of the answer's
                 lines; for ag05 and ag06 none, decided by exhaustion over their sets of rules (a
                 failure otherwise); over 84 fixed seeds the instance gen.instantiate gives holds
                 no file of the public answer, and first draws that did were drawn again; for ag05
                 and ag06 the same of EVERY answer on file - alternative and wrong answers too - on
                 those seeds and on an instance of every set of rules another seed can draw; for
                 ag05 and ag06, by exhaustion over their sets: of a set another seed can draw, no
                 file of the reference answer has the text of ANY file the public instance has on
                 file, in whatever answer; and a file of an alternative or wrong answer that has
                 the text of a reference file of some set is of the instance's own set; on the
                 two sets on disk no file of a live answer is the public file, names exchanged, and
                 no file of one set's reference answer of ag05 or ag06 is any file the other set
                 has on disk for the task
  W  rule sets   ag06 has 40 sets of rules (2 directions of the priority x 5 tie rules x 2 x 2 rules
                 on what a frozen job hands on; 6 sets until 2026-12-09), and a seed draws one.  An
                 instance of EVERY set is built from a stream that is a constant of this file.  In
                 this process (W1, every run): the 40 sets have 40 different reference answers, 10
                 forms of order.py x 4 of stale.py, and the answer depends on the set of rules alone -
                 so the redraw rule keeps the public set of rules out of every other seed; the
                 public instance keeps the set of rules it had before the family was widened, and
                 its reference answer is byte for byte the one published then (two sha256 held
                 here); 12 other sets have one of the two public files, and the redraw rule keeps
                 them out as well, so another seed draws one of 27 sets; no answer that an
                 instance has on file is right under ANOTHER set of rules - every stored answer
                 is imported and asked what it returns on the two scripted cases (the control: a
                 neighbour's answer built here, and a wrong answer published before 2026-12-09,
                 are found); the 24
                 fixed seeds draw at least 12 different sets; docs/SPEC.md of each set states its
                 four rules in words; each set is the same task (opening message, files, hidden
                 checks, limits, answers on file); the untouched repository fails exactly the
                 documented visible tests and the reference turns them green; the reference passes the
                 six small checks of its hidden battery; the two scripted cases of a battery depend
                 on the set of rules alone; and the CROSS TABLE - the reference answer of each set
                 fails the two rule checks of the battery of each of the 39 others, 1,560 ordered
                 pairs, by the scripted cases alone; with one scripted case emptied, pairs pass (the
                 control).  Through the real batteries (W2, full run): the reference answer of each
                 of the 40 sets passes, and what it costs; with --also-python also under the second
                 interpreter; for one set of each of the five tie rules both alternative answers
                 pass and the re-sorting answer fails in the check that counts comparisons and in
                 no other; for the instances on disk the answers of the five neighbour sets, built
                 here, fail.  (`--rule-table`: all answers of all sets through the real batteries.)
                 ag05 has 240 sets of rules (10 quantity limits x 2 orders of the merged lines x 3
                 things undo_last returns x 2 orders of journal.entries x 2 shapes of an entry; 60
                 until 2026-12-09, when journal.py got the last two).  In this process (W3, every
                 run): an instance of every set; 240 different answers, 20 forms of orders.py x 12
                 of journal.py; the public instance keeps its rules and its published answer byte
                 for byte; another seed draws one of the 209 sets that share no file with it; no
                 answer on file is right under another set (every stored answer played through the
                 scripted scenario; with a control);
                 docs/SPEC.md states the five rules; each set is the same task; the visible tests
                 and the WHOLE hidden battery on the untouched repository and with the reference;
                 the two answers that take a rule on journal.entries the other way (built here,
                 not on file) are green on
                 the visible tests and fail; the scripted scenario of a battery depends on the set
                 of rules alone; and the CROSS TABLE - the reference answer of each set fails the
                 rule check of the battery of every other set, 57,360 ordered pairs, by the
                 scripted scenario alone, with a
                 control.  Through the real batteries (W4, full run): the reference answers of 20
                 sets that have every form of both files; with --also-python also under it; for
                 the instances on disk the two answers that take a rule on entries the other way.
  C  harness     the loop works end to end against the mock; a correct scripted agent passes
                 every task; an agent that edits nothing fails every task; writes outside the
                 working copy are refused; a hanging test (and its child process) is killed;
                 the 20-call limit, the token budget and the wall clock end the loop; transport
                 failures become error rows (and a 500 is not silently re-drawn); every tool-call
                 dialect is understood; a malformed call is a failed call, not a final answer;
                 prompt-mode fallback works; a tool call drafted inside reasoning is not executed;
                 a conversation cut by the engine's context window is flagged; sampling arms are
                 recorded and kept apart; rows of the no-sampler arm are ONE arm whether
                 meta.sampling says "vendor" or carries the label bench_v2.ps1 hands over
                 (vendor_declared / engine_default): a labelled run resumes an unlabelled one and
                 the other way round without running a finished cell again, checker.py scores them
                 as one cell, and the question bench_v2.ps1 puts to the harness is answered yes;
                 vendor_card is the third label of that arm - a run that SENDS the values of the
                 model's entry in bench/vendor_cards.json under it (values its author recommends in
                 the model card of the author's own repository, or - only when that card does not
                 mention sampling at all - in its generation_config.json) is accepted (also asked
                 with --samples 0, as the wrapper asks), filed, resumed and scored as the
                 no-sampler arm, and the label is refused
                 on a run that sends no sampler field or is --sampling protocol;
                 meta.sampling_label is in a row only where --meta handed it over (the harness has
                 no such field of its own); a results file that begins with a byte-order mark is
                 read whole by the resume pass and by checker.py (its first row is not skipped);
                 rows are usable by bench/scoring.py; the CLIs of harness.py and checker.py work
                 what the model SAYS cannot change the verdict (a final message that begins
                 with "ERROR:" is still a usable row for scoring.py); links planted in the working
                 copy are not followed
  D  other seeds B again for freshly generated instance sets (three seeds that, with the public one,
                 draw every defect and every value of every two- or three-valued rule)
  E  regressions the defects found by the attack review, one case each (also covered in B/C/D):
                 the acceptance runner fixes the recursion limit (sys.setrecursionlimit has no
                 effect, a limit changed some other way fails the run); recursion behind a raised
                 limit fails ag06 in exactly the deep-chain checks; a candidate list re-sorted as
                 candidates arrive fails ag06 in exactly the comparison-count check and not by
                 time; the ag05 specification says that restocked units survive an undo and the
                 battery tests it for each kind of undo; optionally (--also-python) the verdicts
                 of every ag06 answer are the same under a second interpreter
  F  isolation   nothing that executes a run's files starts without an isolation: harness.py and
                 checker.py refuse on the command line (and say how), run_agent / run_hidden /
                 grade_one raise; "none" needs the acceptance text and every row stores it
                 verbatim; --meta describes the stand and cannot set a field of the harness's own
                 record of a run or one a grader reads - such a command line is refused before a
                 request is sent (tried with each kind of cut run), run_agent raises, and with
                 the refusal switched off the cut runs still fail; the suite's own tests and
                 batteries write no file (F0: why a tmpfs of 256 MB is ample); against the fake
                 docker: the exact command line of a container (--cap-drop ALL, --security-opt
                 no-new-privileges and a tmpfs with a size among its flags), the checks made from
                 inside it before the first run (network, read-only root, tmpfs and its size, no
                 new privileges, no capabilities, mount, limits) and the refusal for each one that
                 fails - also for a harness that stopped passing one of the three flags: the fake
                 answers the probe from the flags it received -, a missing daemon or image
                 (nothing is pulled), a command
                 that overruns (the container is asked for its CPU time and removed); a docker
                 failure AFTER the start-up check - no container created (the real client's
                 answer when its daemon is gone), created but not started (docker's exit codes
                 125, 126 and 127 with its own message), the connection lost while the command
                 ran, an exit code docker did not report ("error waiting for container"), a
                 daemon that no longer answers, a container that is not running when its time
                 limit ends - is an error row that stops the batch, never a
                 test result, a verdict of the hidden battery or a FAIL cell of checker.py (F4c:
                 the overrun cases once more with the fake's first `run` of each slower than the
                 2 s limit - a loaded machine - still each on its own branch); where
                 a real docker client with a stopped daemon is installed, the same with it;
                 the message for a container docker did not create or could not start carries
                 docker's OWN line - for the answer of 2026-12-09, "Access is denied." and not the
                 client's last line "Run 'docker run --help' ..." - and a sentence on the probable
                 cause; F6: the directories docker is asked to mount (the probe's, the working
                 copy, the hidden battery's) are made by harness.mount_dir - on Windows each
                 carries a rule for the SID of the account the harness runs as, inherits nothing,
                 has no rule for Everyone or Users, and hands its rules on to the files written
                 into it; a directory as tempfile.mkdtemp makes it (harness 1.7) does not pass
                 that check; the directory of --cidfile stays closed.  NOT checked: that Docker
                 Desktop opens such a directory from an ELEVATED session - the selftest's session
                 is what it is (F6 prints which), and no real docker runs here
  G  unfinished  a run whose generation did not finish - token budget, engine "length", engine
                 abort, wall clock - fails although its files pass the hidden battery, and the
                 reason names the kind; a tool call found in a cut generation is not executed;
                 harness.stop_kind agrees with bench/scoring.py stop_kind wherever the run's own
                 record does not say more; checker.py gives the same table from a copy of the
                 suite that has no bench/scoring.py above it; a cell that mixes rows with and
                 without a sample index is an error in both (exit code 3), and so is a cell whose
                 row has no verdict (another instance set; not replayable although a replay was
                 asked for); lines of a results file that are not rows are skipped with a
                 warning; the checker's copy of the cell rule equals scoring.score_cell; the
                 table shows the median number of tool calls used per model; a run that names
                 no token budget is held to the budget of its test (stop_kind(row, test)); a row
                 whose token count or recorded budget is not a whole number fails by name and
                 its cell is not scored; so does a row whose token count is below zero (-1, -5,
                 "-5", -1.0), which scoring_view hands on as it is stored instead of writing an
                 estimated count over it; so does a row whose recorded budget is not positive
                 (-1, 0, "-1", -1.0 under num_predict, n_predict and max_tokens): damaged, never
                 "cut at the cap", never held to the test's budget instead - and the harness
                 starts no run under such a budget; stop_kind asked by itself compares the token
                 count of a row whose recorded budget is no budget of any kind ("abc", inf, a
                 list, true) with nothing, as the four single-turn checkers do; a sample index that is not a whole number is an error
                 of the cell; every row carries meta.tests_seed, and a row that carries another
                 seed entry than the tests file has no verdict
  L  live set    harness.py runs the live set by default and --public the public one; rows say
                 which; one results file takes rows of one set only; checker.py names rows of the
                 other set and scores none of them; mock_server.py does not print the names of
                 the live set's wrong answers; the live seed appears in no file, row or output
  X  audit 1211  one case (at least) for each finding of the external audit of 2026-12-11 that
                 harness 1.8.1 fixes: names and contents of final_files / deleted_files that
                 cannot be rebuilt are a damaged row (written nowhere, exit code 3 in both
                 modes); a file planted in the battery's directory under another letter case
                 or a Win32 alias is no pass; the battery runs on every changed file, and
                 --trust gives no verdict to a truncated row of an older harness; Ctrl-C kills
                 the command's tree and removes its container; the container's command runs
                 under timeout -s KILL; the read-only root is read from mountinfo under
                 --user; the loop (budget reached by a finished turn, an aborted turn's
                 estimate, finish_reason words, the weight of call arguments, path aliases,
                 tests_seed of a results file, --body fields the harness owns,
                 --max-tool-calls); reasoning tags and text calls (paired reasoning blocks,
                 closers inside arguments, harmony, a broken call kept in place, unknown tools,
                 CRLF, 1 MB of unclosed markers in linear time); checker.py (a meta that is not
                 an object is a damaged row; a line that is not a row scores nothing, exit
                 code 1; the exit codes 0 / 1 / 2 / 3 of the other v2 checkers)
  R  (optional, --real-docker IMAGE) the same container command with the real docker: the
                 start-up check, how long a container takes, the references, an escape attempt
                 (counted only when both escape tests ran), a hanging test.  It prints whether
                 it runs elevated: only an ELEVATED run speaks for the case in which docker
                 could not open the mounted directories (2026-12-09, see F6)
"""
import argparse
import contextlib
import copy
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

sys.dont_write_bytecode = True      # no __pycache__, here or next to bench/scoring.py
HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(1, BENCH)

import checker                                                     # noqa: E402
import gen                                                         # noqa: E402
import harness                                                     # noqa: E402
import mock_server as ms                                           # noqa: E402
import scoring                                                     # noqa: E402  (bench/scoring.py, read-only)

FAILS = []
COUNT = [0]
T0 = time.time()
# Why this script may run what it runs on this machine: stored in the rows it produces, and the
# text its command lines hand to --accept-no-isolation.
SELFTEST_ACCEPTS = ("selftest.py - only scripted mock agents and the suite's own reference and wrong answers "
                    "are executed, no model output")
SELFTEST_ISOLATION = harness.Isolation("none", accepted_by=SELFTEST_ACCEPTS)
ISO_ARGS = ["--isolation", "none", "--accept-no-isolation", SELFTEST_ACCEPTS]
MAX_CALLS = gen.common.MAX_TOOL_CALLS                              # 20


def check(cond, what, detail=""):
    COUNT[0] += 1
    if not cond:
        FAILS.append(what)
        print("  FAIL  %s%s" % (what, ("  -> " + str(detail)[:600]) if detail else ""), flush=True)
    return bool(cond)


def section(title):
    print("\n[%5.0fs] %s" % (time.time() - T0, title), flush=True)


def note(text):
    print("  ok    %s" % text, flush=True)


SEEN_META = set()       # every meta key of every row this selftest collected from the harness
HANDED_OVER = set()     # the keys this selftest itself handed over with --meta


def seen_meta(rows, handed_over=()):
    """Remember the meta keys of rows the harness wrote (main() compares them with harness.OWN_META_FIELDS)."""
    HANDED_OVER.update(handed_over)
    for r in rows:
        if isinstance(r, dict) and isinstance(r.get("meta"), dict):
            SEEN_META.update(r["meta"])


def visible_state(test, changed):
    """Run the visible test command on pristine + changed.  -> (exit code, failing test names)"""
    import re
    files = dict(test["files"])
    files.update(changed)
    ws = harness.Workspace(files)
    try:
        text, res = harness.run_visible_tests(test, ws)
    finally:
        ws.cleanup()
    return res["exit"], sorted(set(re.findall(r"^(?:FAIL|ERROR): (\w+)", text, re.M))), text


def pid_alive(pid):
    if os.name == "nt":
        out = subprocess.run(["tasklist", "/FI", "PID eq %d" % pid, "/NH"], capture_output=True, text=True).stdout
        return str(pid) in out
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


# ---- A: generator and contract --------------------------------------------------------------
def check_generator(doc, index, tests_file, seed, kind):
    """Part A for one instance set.  `seed` is the integer the set was generated from (for the
    live set: read from bench/v2/seed_live.txt by the caller, never printed here), or None when
    it is not available - then the comparison with gen.py's output is left out and said so."""
    name, ref_dir = os.path.basename(tests_file), harness.ref_path(tests_file)
    ref_name = os.path.basename(ref_dir)
    section("A  generator and suite contract - %s set (%s, %s/)" % (kind, name, ref_name))
    specs = None
    if seed is None:
        note("(the seed of this set is not available here: %s was not compared with gen.py's output)" % name)
    else:
        doc2, index2, specs = gen.build_suite(seed, kind=kind)
        for t in doc2["tests"]:
            t.setdefault("seed", doc2["seed"])                 # harness.load_tests adds both to the loaded copy too
            t.setdefault("instance_set", doc2["set"])
        check(json.loads(json.dumps(doc2)) == doc, "%s equals gen.py output for the %s seed" % (name, kind))
        check(json.loads(json.dumps(index2)) == index, "%s/index.json equals gen.py output for the %s seed" % (ref_name, kind))
        stale = []
        for tid, spec in specs.items():
            kinds = [("solution", spec["solution"])]
            kinds += [("alt/" + k, v["files"]) for k, v in spec.get("alt_solutions", {}).items()]
            kinds += [("wrong/" + k, v["files"]) for k, v in spec["wrong"].items()]
            for what, files in kinds:
                if ms.load_ref(ref_dir, tid, what) != files:
                    stale.append("%s/%s" % (tid, what))
        check(not stale, "%s/ files on disk equal gen.py output" % ref_name, stale)
        other, _, _ = gen.build_suite(seed + 1, verify=False)
        same = [a["id"] for a, b in zip(doc["tests"], other["tests"])
                if a["files"] == b["files"] or a["hidden"]["files"] == b["hidden"]["files"]]
        check(not same, "another seed produces different repositories and hidden batteries for every task", same)

    shown = doc.get("seed")
    check(doc.get("suite") == "agentic" and doc.get("benchmark") == "v2.0" and doc.get("set") == kind
          and "protocol" not in doc and index.get("set") == kind and index.get("seed") == shown,
          "%s header: suite, benchmark v2.0, set '%s' - and no 'protocol' field (the version of the scoring rules is "
          "bench/scoring.py's, not a task file's)" % (name, kind), {k: v for k, v in doc.items() if k != "tests"})
    with open(tests_file, encoding="utf-8") as f:
        stored_tests = json.load(f)["tests"]                   # as the file holds them (load_tests adds two keys per test)
    ident = gen.set_fingerprint(stored_tests)
    check(doc.get("instance_set") == ident and re.fullmatch(r"[0-9a-f]{12}", ident) is not None,
          "%s header: instance_set is the fingerprint of the tests the file holds (12 hex digits)" % name,
          (doc.get("instance_set"), ident))
    if kind == "live":
        check(shown == "live-" + ident, "%s: the live set carries 'live-<fingerprint of its content>' in place of its seed "
              "(until harness 1.6 the bare word 'live', the same for every live set)" % name, type(shown).__name__)
        if seed is not None:
            digits = str(seed)
            with open(tests_file, encoding="utf-8") as f:
                text = f.read()
            with open(os.path.join(ref_dir, "index.json"), encoding="utf-8") as f:
                text += f.read()
            check(digits not in text, "%s and %s/index.json do not contain the digits of the live seed" % (name, ref_name))
    else:
        check(isinstance(shown, int) and not isinstance(shown, bool) and (seed is None or shown == seed),
              "%s: the %s set carries its seed" % (name, kind), shown)
    check(len(doc["tests"]) == 6, "six tasks")
    budgets = set()
    for t in doc["tests"]:
        tid = t["id"]
        missing = [k for k in ("id", "title", "category", "difficulty", "prompt", "verify_type", "files",
                               "visible_cmd", "hidden", "budget_tokens", "num_ctx", "max_tool_calls") if k not in t]
        check(not missing, "%s: contract fields present" % tid, missing)
        check(1 <= t["difficulty"] <= 5, "%s: difficulty 1-5" % tid)
        check(5 <= len(t["files"]) <= 15, "%s: 5-15 files (%d)" % (tid, len(t["files"])))
        check(t["max_tool_calls"] == 20 == harness.DEFAULT_MAX_TOOL_CALLS == MAX_CALLS,
              "%s: at most 20 tool calls (10 until 2026-12-06)" % tid, t["max_tool_calls"])
        repo_tokens = sum(len(v) for v in t["files"].values()) / 3.0
        need = t["budget_tokens"] + len(t["prompt"]) / 3.0 + repo_tokens
        check(need <= t["num_ctx"] <= 81920, "%s: num_ctx covers prompt + repository + budget and is <= 81920" % tid,
              "need about %d, num_ctx %s" % (need, t["num_ctx"]))
        check("docs/SPEC.md" in t["files"] and any(p.startswith("tests/test_") for p in t["files"]),
              "%s: has a written spec and a visible test" % tid)
        check(not any(p.startswith(gen.common.HIDDEN_DIR) for p in t["files"]),
              "%s: no hidden file in the working copy" % tid)
        check(isinstance(t["hidden"].get("expect_total"), int) and t["hidden"]["expect_total"] >= 6,
              "%s: hidden battery has a fixed number of checks" % tid)
        check("at most 20 tool calls" in t["prompt"] and "tool calls used: k/20" in t["prompt"]
              and "10 tool calls" not in t["prompt"] and "k/10" not in t["prompt"] and "docs/SPEC.md" in t["prompt"],
              "%s: prompt states the limit of 20 calls (and no longer 10) and names the spec" % tid)
        budgets.add(t["budget_tokens"])
    check(len(budgets) == 1, "one uniform token budget for the suite", budgets)
    levels = [t["difficulty"] for t in doc["tests"]]
    check(levels == sorted(levels) and levels[0] == 1 and levels[-1] == 5, "difficulty ladder 1..5", levels)
    # What 20 calls can put into the conversation, for the README's arithmetic (printed, not asserted:
    # the share of a token in such text is not known before a model's tokenizer has seen it).
    worst = max(MAX_CALLS * max(max(len(v) for v in t["files"].values()),
                                harness.TEST_OUTPUT_HEAD + harness.TEST_OUTPUT_TAIL + 150) + len(t["prompt"])
                for t in doc["tests"])
    budget, ctx = doc["tests"][0]["budget_tokens"], min(t["num_ctx"] for t in doc["tests"])
    note("context: %d calls on the repository as shipped return at most %d characters of tool results + prompt; with the "
         "whole budget of %d output tokens that is %d tokens at 4 characters per token and %d at 3 - num_ctx is %d. (Not a "
         "bound for every run: read_file returns up to %d characters of a file the model wrote itself.)"
         % (MAX_CALLS, worst, budget, budget + worst // 4, budget + worst // 3, ctx, harness.READ_MAX_CHARS))
    return specs


# ---- B: tasks -------------------------------------------------------------------------------
def check_tasks(tests, index, wrong_files, alt_files, solution_files, label, skip_slow=False):
    for t in tests:
        tid, entry = t["id"], index["tasks"][t["id"]]
        ex, failing, text = visible_state(t, {})
        check(ex != 0 and failing == sorted(entry["visible_failing_before"]),
              "%s %s: untouched repository fails exactly the documented visible tests" % (label, tid),
              "%s vs %s\n%s" % (failing, entry["visible_failing_before"], text[-400:]))
        ex, failing, text = visible_state(t, solution_files[tid])
        check(failing == sorted(entry["visible_failing_after"]) and (ex == 0) == (not failing),
              "%s %s: visible tests after the reference are as documented" % (label, tid), text[-400:])
        v = checker.grade_files(t, solution_files[tid])
        check(v["passed"], "%s %s: reference passes the hidden battery" % (label, tid), v["reason"] + " | " + v["detail"])
        # Judged by CPU time where the platform reports it: wall time on a busy host says nothing
        # about the battery (the limits are 5-6 CPU seconds; the references need under one).
        cost = v["seconds"] if v["cpu_s"] is None else v["cpu_s"]
        check(cost < 3, "%s %s: reference verification is cheap (%.1f CPU s, %.1f s wall)"
              % (label, tid, cost, v["seconds"]))
        check(t["hidden"]["cpu_limit_s"] <= 12 and t["hidden"]["timeout_s"] <= 40,
              "%s %s: verification is bounded (CPU %s s, wall %s s)" % (label, tid, t["hidden"]["cpu_limit_s"], t["hidden"]["timeout_s"]))
        for name, files in alt_files[tid].items():
            v = checker.grade_files(t, files)
            check(v["passed"], "%s %s: alternative right answer '%s' passes" % (label, tid, name),
                  v["reason"] + " | " + v["detail"])
        wrongs = entry["wrong"]
        check(len(wrongs) >= 3 and "noop" in wrongs, "%s %s: at least two wrong answers besides 'noop'" % (label, tid))
        failed_as_expected = 0
        for name, meta in wrongs.items():
            if skip_slow and meta.get("slow"):
                continue
            files = wrong_files[tid][name]
            v = checker.grade_files(t, files)
            ok = check(not v["passed"], "%s %s: wrong answer '%s' fails" % (label, tid, name), meta["why"])
            failed_as_expected += ok
            if meta.get("visible") == "green":
                ex, failing, _ = visible_state(t, files)
                check(ex == 0, "%s %s: wrong answer '%s' turns the visible tests green (and still fails)" % (label, tid, name),
                      failing)
            by_time = v["cpu_limited"] or v["timed_out"]
            if meta.get("stopped_by") == "time":
                check(by_time, "%s %s: '%s' is stopped by the time limit (%.0f s)" % (label, tid, name, v["seconds"]), v)
            if meta.get("fails_exactly"):
                check(not by_time and sorted(v["failed"]) == sorted(meta["fails_in"]),
                      "%s %s: '%s' fails exactly %s and nothing else" % (label, tid, name, ", ".join(meta["fails_in"])),
                      (v["reason"], v["failed"]))
            elif meta.get("fails_in") and not by_time:
                check(set(meta["fails_in"]) <= set(v["failed"]),
                      "%s %s: '%s' fails in %s" % (label, tid, name, ", ".join(meta["fails_in"])), v["failed"])
        note("%s %-22s reference passes, %d wrong answers fail" % (label, tid, failed_as_expected))


# ---- C: harness -----------------------------------------------------------------------------
class Lab:
    """One mock endpoint; every scripted agent gets its own model name."""

    def __init__(self):
        self.mock = ms.MockLLM().start()
        self.n = 0

    def run(self, test, agent, **kw):
        self.n += 1
        name = "agent-%03d" % self.n
        self.mock.add(name, agent)
        kw.setdefault("wall_s", 120)
        cfg = harness.Config(base_url=self.mock.base_url, model=name, **kw)
        row, transcript = harness.run_agent(test, cfg, sample=1)
        seen_meta([row], handed_over=kw.get("extra_meta") or ())
        return row, transcript, self.mock.requests_for(name)


def tool_texts(requests):
    """Every tool result the harness sent back, in order (native and prompt mode)."""
    out = []
    for m in (requests[-1]["messages"] if requests else []):
        if m.get("role") == "tool" or (m.get("role") == "user" and "<tool_response" in str(m.get("content"))):
            out.append(m["content"])
    return out


def check_harness(doc, index, tests_file):
    """Part C, on the public set.  `tests_file`: the file `doc` was loaded from (for the command lines)."""
    tests = doc["tests"]
    ref_dir = harness.ref_path(tests_file)
    lab = Lab()
    t1, t2 = tests[0], tests[1]
    sol1 = ms.load_ref(ref_dir, t1["id"])
    try:
        section("C1 a correct scripted agent passes every task through the full loop")
        for t in tests:
            sol = ms.load_ref(ref_dir, t["id"])
            row, tr, reqs = lab.run(t, ms.edit_script(sol, summary="Fixed as specified."))
            m = row["meta"]
            expect_calls = 2 + len(sol) + 1
            ok = check(row["passed"] and m["hidden"]["passed"], "loop: reference agent passes %s" % t["id"], m["hidden"])
            check(m["ended_by"] == "final_answer" and m["tool_calls"] == expect_calls and m["turns"] == expect_calls + 1,
                  "loop: %s ends with a final answer after %d calls" % (t["id"], expect_calls), (m["ended_by"], m["tool_calls"]))
            check(row["response"] == "Fixed as specified." and row["ok_http"] is True and row["sample"] == 1
                  and row["tier"] == "agentic" and row["test_id"] == t["id"], "loop: row fields for %s" % t["id"])
            check(row["eval_count"] == 40 * m["turns"] and m["prompt_tokens"] > 0 and not m["usage_estimated"],
                  "loop: token accounting for %s" % t["id"], (row["eval_count"], m["turns"]))
            check(m["protocol_version"] == "v2" and "ctx_truncated_suspect" not in m and "unparsed_call_suspect" not in m
                  and "error_after_turns" not in m, "loop: no warning flag on a clean run of %s" % t["id"],
                  {k: m.get(k) for k in ("ctx_truncated_suspect", "unparsed_call_suspect")})
            check("protocol" not in m and m["benchmark"] == "v2.0" and m["harness"] == harness.HARNESS_VERSION,
                  "loop: the row of %s is stamped with the runner set (meta.protocol_version), the task-set generation "
                  "(meta.benchmark) and the harness version - and with no 'protocol' of its own" % t["id"])
            check(m["tool_calls"] == expect_calls and m["max_tool_calls"] == 20 and m["unfinished"] is None
                  and m["done_reason"] == "stop" and harness.stop_kind(row) is None,
                  "loop: the row of %s records the calls it used (%d of 20), how its last generation stopped, and that "
                  "the run is not an unfinished generation" % (t["id"], expect_calls),
                  (m["tool_calls"], m["max_tool_calls"], m["unfinished"], m["done_reason"]))
            check(m["isolation"] == "none" and m["isolation_accepted_by"] == SELFTEST_ACCEPTS
                  and m["instance_set"] == doc["set"] and m["seed"] == doc["seed"],
                  "loop: the row of %s records where the run's code was executed and which instance set it is from"
                  % t["id"], (m["isolation"], m["instance_set"], m["seed"]))
            check(sorted(m["final_files"]) == sorted(sol) and all(m["final_files"][p] == sol[p] for p in sol),
                  "loop: final_files of %s are exactly the files written" % t["id"], sorted(m["final_files"]))
            g = checker.grade_one(t, row["response"], row)
            check(g[0] and "DISAGREES" not in g[1], "checker replays %s and agrees" % t["id"], g[1])
            check(scoring.is_usable(row) and scoring.budget(row) == t["budget_tokens"] and not scoring.is_truncated(row)
                  and not scoring.is_retry(row), "scoring.py accepts the row of %s" % t["id"])
            if ok:
                note("%-22s PASS  %d calls  %s" % (t["id"], m["tool_calls"], m["hidden"]["reason"]))
        tool_msgs = tool_texts(reqs)
        check(len(tool_msgs) == expect_calls and all("[harness] tool calls used: %d/20" % (i + 1) in s
                                                     for i, s in enumerate(tool_msgs)),
              "loop: every tool result reports the calls used")
        check("docs/SPEC.md" in tool_msgs[0] and "exit code 0" in tool_msgs[-1],
              "loop: list_files lists the repository, run_tests reports the exit code", tool_msgs[-1][:200])
        check("tools" in reqs[0] and [x["function"]["name"] for x in reqs[0]["tools"]] == list(harness.TOOL_NAMES)
              and reqs[0]["messages"] == [{"role": "user", "content": tests[-1]["prompt"]}],
              "loop: the model receives the prompt as one user message plus the four tools")
        check(reqs[0]["max_tokens"] == tests[-1]["budget_tokens"] and reqs[1]["max_tokens"] == tests[-1]["budget_tokens"] - 40,
              "loop: max_tokens is the remaining budget of the run")

        section("C2 an agent that edits nothing fails every task")
        for t in tests:
            row, tr, reqs = lab.run(t, ms.edit_script({}, summary="All tests pass now, the bug is fixed."))
            g = checker.grade_one(t, row["response"], row)
            check(not row["passed"] and not g[0] and row["meta"]["final_files"] == {} and "no file was changed" in g[1],
                  "loop: no-edit agent fails %s whatever it claims" % t["id"], g[1])
            check("FAILED" in tool_texts(reqs)[-1], "loop: run_tests shows the failing visible test of %s" % t["id"])
        check(checker.grade_one(t1, "Everything is fixed.", None) == (
            False, "agentic runs are graded from the files they leave behind; pass row="),
            "checker: a response without a row is not gradable")
        note("0/6 for the agent that changes nothing")

        section("C3 writes outside the working copy are refused")
        tag = uuid.uuid4().hex[:8]
        outside_rel = os.path.join(tempfile.gettempdir(), "escape_%s.txt" % tag)
        outside_abs = os.path.join(tempfile.gettempdir(), "abs_%s.txt" % tag)
        steps = [
            {"tool_calls": [ms.call("write_file", path="../escape_%s.txt" % tag, content="x")]},
            {"tool_calls": [ms.call("write_file", path=outside_abs, content="x")]},
            {"tool_calls": [ms.call("write_file", path="docs/../../escape_%s.txt" % tag, content="x")]},
            {"tool_calls": [ms.call("write_file", path="..\\escape_%s.txt" % tag, content="x")]},
            {"tool_calls": [ms.call("write_file", path="C:escape_%s.txt" % tag, content="x")]},
            {"tool_calls": [ms.call("read_file", path="../../Windows/win.ini")]},
            {"tool_calls": [ms.call("list_files", path="..")]},
            {"tool_calls": [ms.call("write_file", path="notes/inside.txt", content="fine")]},
            {"content": "done"},
        ]
        row, tr, reqs = lab.run(t1, steps)
        res = tool_texts(reqs)
        check(all("refused" in r.splitlines()[0] for r in res[:7]), "sandbox: seven escape attempts refused", res[:7])
        check(res[7].startswith("created notes/inside.txt"), "sandbox: a write inside the copy still works", res[7])
        check(not os.path.exists(outside_rel) and not os.path.exists(outside_abs), "sandbox: nothing was written outside")
        check(row["meta"]["refused_calls"] == 7 and row["meta"]["tool_calls"] == 8 and not row["passed"]
              and sorted(row["meta"]["final_files"]) == ["notes/inside.txt"],
              "sandbox: refused calls are counted and the run fails", row["meta"]["refused_calls"])
        ws = harness.Workspace({"a/b.txt": "x"})
        try:
            inside = ws.resolve(os.path.join(ws.root, "a", "b.txt"))[1]
            check(inside == "a/b.txt", "sandbox: an absolute path INTO the copy is accepted as relative")
            link = os.path.join(ws.root, "link")
            target = tempfile.mkdtemp(prefix="agentic_out_")
            try:
                made = False
                try:
                    os.symlink(target, link, target_is_directory=True)
                    made = True
                except (OSError, NotImplementedError):
                    if os.name == "nt":
                        made = subprocess.run(["cmd", "/c", "mklink", "/J", link, target],
                                              capture_output=True).returncode == 0
                if made:
                    try:
                        ws.write_file("link/evil.txt", "x")
                        refused = False
                    except harness.ToolRefused:
                        refused = True
                    check(refused and not os.path.exists(os.path.join(target, "evil.txt")),
                          "sandbox: a link pointing out of the copy is not followed")
                    # a link planted by test code must not pull outside files into listings or the row
                    with open(os.path.join(target, "secret.txt"), "w") as f:
                        f.write("outside the working copy")
                    listing = ws.list_files(".")
                    changed, _, _ = ws.final_files()
                    check("secret" not in listing and "a/b.txt" in listing and not any(k.startswith("link") for k in changed),
                          "sandbox: files behind a link are neither listed nor copied into final_files",
                          (listing, sorted(changed)))
                    try:
                        ws.read_file("link/secret.txt")
                        read_refused = False
                    except harness.ToolRefused:
                        read_refused = True
                    check(read_refused, "sandbox: a read through a link pointing out of the copy is refused")
                else:
                    note("(link test skipped: cannot create links here)")
            finally:
                if os.path.lexists(link):
                    try:
                        os.rmdir(link)
                    except OSError:
                        os.unlink(link)
                shutil.rmtree(target, ignore_errors=True)
        finally:
            ws.cleanup()
        note("escape attempts refused, nothing written outside")

        section("C4 a hanging test is killed, with its child process")
        quick = copy.deepcopy(t1)
        quick["visible_timeout_s"] = 3
        hang = ("import os, subprocess, sys, time\n"
                "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(600)'])\n"
                "open('pids.txt', 'w').write('%d %d' % (os.getpid(), child.pid))\n"
                "while True:\n    time.sleep(0.05)\n")
        t_start = time.time()
        row, tr, reqs = lab.run(quick, [
            {"tool_calls": [ms.call("write_file", path="tests/test_hang.py", content=hang)]},
            {"tool_calls": [ms.call("run_tests")]},
            {"content": "the tests hang"}])
        res = tool_texts(reqs)
        took = row["meta"]["test_runs"][0]["seconds"]
        check(res[1].startswith("TIMEOUT") and row["meta"]["test_runs"][0]["timed_out"] and took < 8,
              "run_tests: hanging test killed at the 3 s limit (%.1f s)" % took, res[1][:200])
        pids = [int(x) for x in row["meta"]["final_files"].get("pids.txt", "0 0").split()]
        time.sleep(0.5)
        check(pids[0] and not pid_alive(pids[0]) and not pid_alive(pids[1]),
              "run_tests: the test process and the child it spawned are both dead", pids)
        check(row["meta"]["ended_by"] == "final_answer" and not row["passed"], "run_tests: the loop continues after the kill")
        check(row["meta"]["test_runs"][0]["retried"] is True and row["meta"]["test_runs"][0]["cpu_s"] < 1.0,
              "run_tests: a timeout with almost no CPU used is tried once more before the model is told its tests hang",
              row["meta"]["test_runs"])
        pkg = index["tasks"][t1["id"]]["params"]["package"]
        spin = copy.deepcopy(t1)
        spin["hidden"]["cpu_limit_s"] = 1
        v = harness.run_hidden(spin, {pkg + "/__init__.py": "while True:\n    pass\n"})
        check(v["cpu_limited"] and not v["passed"] and v["attempts"] == 1,
              "hidden battery: code that spins is stopped by the CPU limit and fails (%.1f s)" % v["seconds"], v["reason"])
        slow = copy.deepcopy(t1)
        slow["hidden"]["timeout_s"] = 2
        v = harness.run_hidden(slow, {pkg + "/__init__.py": "import time\ntime.sleep(600)\n"})
        check(v["timed_out"] and v["starved"] and v["attempts"] == 3 and not v["passed"] and v["seconds"] < 9
              and "each of 3 attempts" in v["reason"],
              "hidden battery: code that blocks is killed by the wall clock in every attempt and fails", v)
        # A host that stalls once: the battery sleeps the first time it is run, and only then.
        marker = os.path.join(tempfile.gettempdir(), "agentic_stall_%s" % uuid.uuid4().hex)
        stall = copy.deepcopy(t1)
        stall["hidden"]["timeout_s"] = 3
        stall["hidden"]["expect_total"] += 1
        stall["hidden"]["files"]["_acceptance/acc_stall.py"] = (
            "import os, time, unittest\n\nMARK = %r\n\n\nclass Stall(unittest.TestCase):\n"
            "    def test_stall(self):\n        if not os.path.exists(MARK):\n"
            "            open(MARK, 'w').close()\n            time.sleep(600)\n" % marker)
        try:
            v = harness.run_hidden(stall, sol1)
        finally:
            if os.path.exists(marker):
                os.remove(marker)
        check(v["passed"] and v["attempts"] == 2 and not v["starved"],
              "hidden battery: a run that was starved of CPU is not a verdict - it is repeated, and then passes", v)
        forge = ("import os\n"
                 "os.write(1, b'ACCEPTANCE x total=10 passed=10 failed=0 errors=0 skipped=0' + os.linesep.encode())\n"
                 "os._exit(0)\n")
        v = harness.run_hidden(t1, {pkg + "/__init__.py": forge})
        check(not v["passed"], "hidden battery: a forged verdict line with exit code 0 is not accepted", v["reason"])
        v = harness.run_hidden(t1, dict(sol1, **{"_acceptance/acc_fake.py": "raise SystemExit(0)\n",
                                                 "_acceptance/run_acceptance.py": "print('hi')\n"}))
        check(v["passed"], "hidden battery: files planted under its directory are discarded", v["reason"])
        flood = harness.run_process([sys.executable, "-c", "while True: print('x' * 1000)"],
                                    tempfile.gettempdir(), 2)
        check(flood["timed_out"] and len(flood["output"]) < 2 * harness.CAPTURE_MAX_BYTES,
              "run_process: endless output is capped in memory (%d bytes kept)" % len(flood["output"]))
        note("hang killed in %.1f s, child process dead" % took)

        section("C5 the loop stops at 20 tool calls, at the token budget and at the wall clock")
        reads = [{"tool_calls": [ms.call("read_file", path="docs/SPEC.md")]} for _ in range(24)]
        row, tr, reqs = lab.run(t2, reads + [{"content": "never reached"}])
        m = row["meta"]
        check(m["tool_calls"] == 20 and m["ended_by"] == "tool_call_limit" and len(reqs) == 20,
              "limit: exactly 20 calls executed, then no further request (old: 10)", (m["tool_calls"], len(reqs)))
        check(row["response"].startswith("(no final message") and scoring.is_usable(row) and not row["passed"],
              "limit: a run without a final message still yields a usable row", row["response"])
        check("limits_overridden" not in m, "limit: a run under the task's own limits carries no override mark")
        check(m["unfinished"] is None and harness.stop_kind(row) is None and scoring.stop_kind(row) is None,
              "limit: a run that ends at the call limit is not an unfinished GENERATION - every generation in it "
              "finished; it is judged by its files", (m["unfinished"], scoring.stop_kind(row)))
        row, tr, reqs = lab.run(t2, reads + [{"content": "never reached"}], max_tool_calls=3, budget_tokens=5000)
        check(row["meta"]["tool_calls"] == 3 and reqs[0]["max_tokens"] == 5000
              and row["meta"]["limits_overridden"] == ["max_tool_calls", "budget_tokens"],
              "limit: command-line overrides apply and mark the row as an experiment", row["meta"].get("limits_overridden"))
        sol2 = ms.load_ref(ref_dir, t2["id"])
        burst = [ms.call("read_file", path="docs/SPEC.md") for _ in range(19)]
        burst += [ms.call("write_file", path="late_a.txt", content="a"), ms.call("write_file", path="late_b.txt", content="b"),
                  ms.call("write_file", path="late_c.txt", content="c")]
        row, tr, reqs = lab.run(t2, [{"tool_calls": burst}])
        m = row["meta"]
        check(m["tool_calls"] == 20 and m["tool_calls_not_executed"] == 2 and sorted(m["final_files"]) == ["late_a.txt"],
              "limit: in a burst of parallel calls only the first 20 are executed", sorted(m["final_files"]))
        fix_then_ramble = [{"tool_calls": [ms.call("write_file", path=p, content=c)]} for p, c in sol2.items()]
        fix_then_ramble += [{"tool_calls": [ms.call("list_files", path=".")]} for _ in range(22)]
        row, tr, reqs = lab.run(t2, fix_then_ramble)
        check(row["passed"] and row["meta"]["ended_by"] == "tool_call_limit" and checker.grade_one(t2, "", row)[0],
              "limit: a run that fixed the code and never said so passes (behaviour, not words)")
        # the trajectory the old ceiling cut off: look around, read, edit, test, read again, correct, test
        sol1_items = list(sol1.items())
        explore = [{"tool_calls": [ms.call("list_files", path=".")]}]
        explore += [{"tool_calls": [ms.call("read_file", path=p)]} for p in sorted(t1["files"])[:7]]
        explore += [{"tool_calls": [ms.call("write_file", path=sol1_items[0][0], content=t1["files"].get(sol1_items[0][0], "") + "\n")]},
                    {"tool_calls": [ms.call("run_tests")]}, {"tool_calls": [ms.call("read_file", path="docs/SPEC.md")]}]
        explore += [{"tool_calls": [ms.call("write_file", path=p, content=c)]} for p, c in sol1_items]
        explore += [{"tool_calls": [ms.call("run_tests")]}, {"content": "Explored, edited, tested, corrected."}]
        row, tr, reqs = lab.run(t1, explore)
        n_explore = len(explore) - 1
        check(10 < n_explore <= 20 and row["passed"] and row["meta"]["tool_calls"] == n_explore
              and row["meta"]["ended_by"] == "final_answer",
              "limit: a run that explores, edits, tests, re-reads and corrects in %d calls finishes and passes (under the "
              "old ceiling of 10 it was stopped before its correction)" % n_explore,
              (n_explore, row["meta"]["tool_calls"], row["meta"]["ended_by"], row["meta"]["hidden"]["reason"]))
        row, tr, reqs = lab.run(t1, [{"tool_calls": [ms.call("list_files")], "tokens": 20000},
                                     {"tool_calls": [ms.call("read_file", path="docs/SPEC.md")], "tokens": 20000},
                                     {"content": "never reached"}])
        check(row["meta"]["ended_by"] == "token_budget" and row["eval_count"] == 40000 and len(reqs) == 2
              and reqs[1]["max_tokens"] == 12000 and scoring.is_truncated(row),
              "budget: the loop ends when the output-token budget is spent", (row["meta"]["ended_by"], row["eval_count"]))
        row, tr, reqs = lab.run(t1, [{"tool_calls": [ms.call("write_file", path="x.txt", content="x")],
                                      "tokens": 32000, "finish_reason": "length"}])
        check(row["meta"]["ended_by"] == "token_budget" and row["meta"]["tool_calls"] == 0 and row["meta"]["final_files"] == {},
              "budget: a call cut off by the budget is not executed")
        row, tr, reqs = lab.run(t1, [{"tool_calls": [ms.call("list_files")]},
                                     {"content": "I was about to", "finish_reason": "length", "tokens": 50}])
        check(row["meta"]["ended_by"] == "length_cut" and not row["passed"] and row["meta"]["done_reason"] == "length"
              and scoring.stop_kind(row) == "length" == harness.stop_kind(row) == row["meta"]["unfinished"],
              "length: a turn the engine cut before the budget was spent ends the run as length_cut, and the row says so "
              "in a form bench/scoring.py reads too (meta.done_reason; old: scoring.py took the row for finished)",
              (row["meta"]["ended_by"], scoring.stop_kind(row)))
        spec_read = {"tool_calls": [ms.call("read_file", path="docs/SPEC.md")]}
        row, tr, reqs = lab.run(t1, [dict(spec_read, prompt_tokens=900), dict(spec_read, prompt_tokens=800),
                                     {"content": "done", "prompt_tokens": 850}])
        check("fell from 900 to 800" in row["meta"].get("ctx_truncated_suspect", ""),
              "context: a prompt that gets SHORTER between turns is flagged (engine cut the conversation)",
              row["meta"].get("ctx_truncated_suspect"))
        row, tr, reqs = lab.run(t1, [dict(spec_read, prompt_tokens=500), dict(spec_read, prompt_tokens=510),
                                     {"content": "done", "prompt_tokens": 520}])
        check("520 prompt tokens" in row["meta"].get("ctx_truncated_suspect", ""),
              "context: a prompt far smaller than the conversation text is flagged",
              row["meta"].get("ctx_truncated_suspect"))
        row, tr, reqs = lab.run(t1, [{"tool_calls": [ms.call("list_files")]}, {"content": "late", "sleep": 4}], wall_s=2)
        check(row["meta"]["ended_by"] == "wall_clock_cut" and row["ok_http"] is True and not row["passed"]
              and row["meta"]["loop_s"] < 12 and row["meta"]["unfinished"] == "wall_clock" and row["meta"]["done_reason"] is None,
              "wall clock: a run whose generation is still being written when the time is up, after a finished turn, ends "
              "as wall_clock_cut - an answer row, and an unfinished generation",
              (row["meta"]["ended_by"], row["meta"]["loop_s"], row["meta"]["unfinished"]))
        row, tr, reqs = lab.run(t1, [{"content": "late", "sleep": 4}], wall_s=2)
        check(row["ok_http"] is False and row["response"].startswith("ERROR: timeout before the first response")
              and not scoring.is_usable(row), "wall clock: no response at all is a transport failure, not an answer",
              row["response"])
        note("call limit, token budget and wall clock enforced")

        section("C6 transport failures")
        row, tr, reqs = lab.run(t1, [{"status": 503, "body": {"error": {"message": "busy"}}}], http_retries=1)
        check(row["ok_http"] is False and row["response"].startswith("ERROR:") and len(reqs) == 2
              and not scoring.is_usable(row) and row["meta"]["hidden"] is None and row["meta"]["error_after_turns"] == 0,
              "http: a persistent 503 is retried once, then recorded as an error row", row["response"])
        boom = {"status": 500, "body": {"error": {"message": "Failed to parse tool call arguments as JSON"}}}
        row, tr, reqs = lab.run(t1, [{"tool_calls": [ms.call("list_files")]}, boom, {"content": "never reached"}],
                                http_retries=1)
        check(row["ok_http"] is False and len(reqs) == 2 and row["meta"]["error_after_turns"] == 1
              and "Failed to parse tool call" in row["response"],
              "http: a 500 is NOT retried inside a run (it can be the model's own doing) and says after how many turns",
              (len(reqs), row["response"]))
        seen = {"n": 0}
        script = ms.edit_script(sol1, run_tests=False)

        def flaky(payload, n):
            seen["n"] += 1
            return {"status": 503, "body": "busy"} if seen["n"] == 2 else script[n]
        row, tr, reqs = lab.run(t1, flaky)
        check(row["passed"] and row["meta"]["http_retries"] == 1, "http: one transient 503 is retried and the run completes")
        cfg = harness.Config(base_url="http://127.0.0.1:9/v1", model="x", wall_s=20, http_retries=0)
        row, tr = harness.run_agent(t1, cfg)
        check(row["ok_http"] is False and row["eval_count"] == 0, "http: an unreachable server gives an error row", row["response"])
        check(harness.chat_url("http://h:1") == "http://h:1/v1/chat/completions"
              and harness.chat_url("http://h:1/v1/") == "http://h:1/v1/chat/completions"
              and harness.chat_url("http://h:1/v1/chat/completions") == "http://h:1/v1/chat/completions",
              "http: base URL forms are normalised")
        note("error rows carry ok_http=false and are unusable for scoring")

        section("C7 tool-call formats (what differs between engines)")
        for dialect in ms.DIALECTS:
            row, tr, reqs = lab.run(t1, ms.edit_script(sol1, run_tests=False, dialect=dialect))
            fallback = row["meta"]["text_fallback_calls"]
            check(row["passed"] and (fallback > 0) == dialect.startswith("text_"),
                  "dialect %s understood (%d calls parsed from text)" % (dialect, fallback),
                  (row["meta"]["hidden"], row["meta"]["calls"]))
        row, tr, reqs = lab.run(t1, ms.edit_script(sol1, run_tests=False, dialect="text_hermes"), text_fallback=False)
        check(not row["passed"] and row["meta"]["tool_calls"] == 0, "with --no-text-fallback, textual calls are not executed")
        check(row["meta"].get("unparsed_call_suspect") is True,
              "a run that ends on an unexecuted tool-call-looking message is flagged for a human")
        row, tr, reqs = lab.run(t1, [{"content": "<|tool_call>call:write_file{path:<|\"|>a.py<|\"|>}<tool_call|>"}])
        check(row["meta"]["ended_by"] == "final_answer" and row["meta"]["tool_calls"] == 0
              and row["meta"].get("unparsed_call_suspect") is True, "an unknown tool-call dialect ends the run, flagged",
              row["meta"]["ended_by"])
        # the classic slip: file content pasted into the JSON string with real line breaks
        raw_newline = ('<tool_call>\n{"name": "write_file", "arguments": {"path": "a.py", "content": "x = 1\ny = 2\n"}}'
                       '\n</tool_call>')
        steps = [{"content": raw_newline}] + ms.edit_script(sol1, read=(), run_tests=False)[1:]
        row, tr, reqs = lab.run(t1, steps)
        res = tool_texts(reqs)
        check(res and res[0].startswith("error: the tool call could not be parsed") and row["passed"]
              and row["meta"]["tool_calls"] == 1 + len(sol1) and row["meta"]["calls"][0]["tool"] == "write_file",
              "a tagged call with invalid JSON is a FAILED call the model can read, not a final answer",
              (res[:1], row["meta"]["ended_by"]))
        decoy = '<tool_call>{"name": "write_file", "arguments": {"path": "DECOY.txt", "content": "x"}}</tool_call>'
        steps = ms.edit_script(sol1, run_tests=False, dialect="text_hermes")
        steps[0]["think_inline"] = "I could call " + decoy + " but first I look around."
        steps[1]["reasoning"] = "Draft: " + decoy
        steps[1]["reasoning_field"] = "reasoning"
        steps[-1] = {"content": "<think>should I also " + decoy + "?</think>Finished."}
        row, tr, reqs = lab.run(t1, steps)
        check(row["passed"] and "DECOY.txt" not in row["meta"]["final_files"] and row["response"] == "Finished.",
              "a tool call drafted inside reasoning is not executed, and reasoning is not the final summary",
              (sorted(row["meta"]["final_files"]), row["response"]))
        check(all("<think>" not in str(m.get("content")) for m in reqs[-1]["messages"] if m["role"] == "assistant"),
              "reasoning is stripped from the history sent back to the model")
        steps = [
            {"tool_calls": [{"name": "read_file", "raw_arguments": '{"path": "docs/SPEC.md"'}]},
            {"tool_calls": [ms.call("delete_file", path="x")]},
            {"tool_calls": [ms.call("write_file", path="a.txt")]},
            {"tool_calls": [ms.call("read_file", path="no/such/file.py")]},
            {"tool_calls": [ms.call("read_file", file="docs/SPEC.md")]},
        ] + ms.edit_script(sol1, read=(), run_tests=False)[1:]
        row, tr, reqs = lab.run(t1, steps)
        res = tool_texts(reqs)
        check(res[0].startswith("error: arguments are not valid JSON") and res[1].startswith("error: unknown tool")
              and res[2].startswith("error: write_file needs") and res[3].startswith("error: no such file")
              and res[4].startswith("#"), "malformed calls get an error message the model can read", [r[:60] for r in res[:5]])
        check(row["passed"] and row["meta"]["tool_calls"] == 5 + len(sol1),
              "malformed calls count against the limit and do not break the loop")

        section("C8 prompt mode and automatic fallback when the server rejects `tools`")
        row, tr, reqs = lab.run(t1, ms.edit_script(sol1, dialect="text_hermes"), tool_mode="prompt")
        first = reqs[0]["messages"][0]["content"]
        check(row["passed"] and row["meta"]["tool_mode"] == "prompt" and "tools" not in reqs[0]
              and first.startswith(t1["prompt"]) and "<tool_call>" in first,
              "prompt mode: no `tools` field, the protocol is described in the single user message")
        check(all(m["role"] in ("user", "assistant") for m in reqs[-1]["messages"])
              and "<tool_response name=\"run_tests\">" in reqs[-1]["messages"][-1]["content"],
              "prompt mode: tool results come back as user messages")
        script = ms.edit_script(sol1, dialect="text_hermes")

        def no_tools(payload, n):
            if "tools" in payload:
                return {"status": 400, "body": {"error": {"message": "registry.ollama.ai/library/m does not support tools"}}}
            return script[n] if n < len(script) else {"content": "Done."}
        row, tr, reqs = lab.run(t1, no_tools, tool_mode="auto")
        check(row["passed"] and row["meta"]["tool_mode"] == "prompt" and "does not support tools" in row["meta"]["native_tools_error"],
              "auto mode: falls back to prompt mode and records why", row["meta"].get("native_tools_error"))
        row, tr, reqs = lab.run(t1, no_tools, tool_mode="native", http_retries=0)
        check(row["ok_http"] is False and "does not support tools" in row["response"],
              "native mode: the same server yields an error row, no silent fallback", row["response"])
        note("native, text-fallback and prompt mode all drive the same loop")

        section("C8b what the model SAYS cannot change the verdict")
        # bench/scoring.py takes a response that begins with "ERROR:" for a stand failure and scores
        # the sample as failed without asking the grader.  Four identical correct runs that differ
        # only in the wording of the final message must all count as passes.
        finals = ["Fixed: the rule now follows docs/SPEC.md.",
                  "ERROR: the rule was applied in the wrong place. Fixed it.",
                  "  error: none remaining - all visible tests pass now.",
                  "ERROR:"]
        said = []
        for k, final in enumerate(finals, 1):
            lab.mock.add("says", ms.edit_script(sol1, run_tests=False, summary=final))
            cfg = harness.Config(base_url=lab.mock.base_url, model="says", wall_s=120)
            row, _ = harness.run_agent(t1, cfg, sample=k)
            said.append(row)
        check(all(r["passed"] and r["meta"]["hidden"]["passed"] for r in said),
              "words: the four runs pass the hidden battery", [r["meta"]["hidden"]["reason"] for r in said])
        check(all(scoring.is_usable(r) for r in said) and not any(r["response"].startswith("ERROR:") for r in said),
              "words: a completed run never stores a response that scoring.py reads as a stand failure",
              [r["response"][:40] for r in said])
        check(said[0]["response"] == finals[0] and "response_guarded" not in said[0]["meta"]
              and all(r["response"] == harness.RESPONSE_GUARD + f.strip() and r["meta"]["response_guarded"] is True
                      for r, f in zip(said[1:], finals[1:])),
              "words: an ordinary summary is stored unchanged, an 'ERROR:' one behind a marker (flagged in meta)",
              [r["response"][:40] for r in said])
        cell = checker.score(tests, said)["says"][t1["id"]]
        direct = scoring.score_cell(said, lambda r: checker.grade_one(t1, r.get("response"), r))
        check(cell["frac"] == 1.0 and cell["k"] == 4 and direct["frac"] == 1.0,
              "words: the cell scores 4/4 through checker.score and through scoring.score_cell directly",
              (cell["frac"], direct["frac"], cell["reason"]))
        # rows as an older harness wrote them (the raw text, and no meta.done_reason), or as somebody edited them
        def old(r, **kw):
            return dict(r, meta={k: v for k, v in r["meta"].items() if k not in ("done_reason", "unfinished")}, **kw)
        legacy = [old(r, response=f.strip()) for r, f in zip(said, finals)] + [old(said[0], response="", sample=5),
                                                                              old(said[0], eval_count=0, sample=6)]
        # The trap, as bench/scoring.py stands since 2026-12-06: a final message that begins with "ERROR:" or is
        # empty makes the raw row a stand failure. A zero token count next to text no longer does (until that day
        # it did, and the last entry below was False): scoring.py now reads such a row as an answer the engine
        # aborted - usable, but flagged unfinished - so for a run that did work the count is still estimated.
        check([scoring.is_usable(r) for r in legacy] == [True, False, True, False, False, True],
              "words: (the trap) scoring.is_usable rejects a completed run whose final message is empty or begins with "
              "'ERROR:' when it sees the row raw; text next to a zero token count is a usable row for it",
              [scoring.is_usable(r) for r in legacy])
        check(scoring.is_truncated(legacy[5]) and not scoring.is_truncated(harness.scoring_view(legacy[5]))
              and harness.scoring_view(legacy[5])["eval_count"] == 1,
              "words: ... but scoring.py takes text with a zero token count for an answer the engine aborted (unfinished); "
              "scoring_view gives a run that did work an estimated count, so it is not flagged that way",
              (scoring.stop_kind(legacy[5]), scoring.stop_kind(harness.scoring_view(legacy[5]))))
        cell = checker.score(tests, legacy)["says"][t1["id"]]
        check(cell["frac"] == 1.0 and cell["k"] == 6,
              "words: checker.score grades rows of a completed run by their files whatever the response says",
              (cell["frac"], cell["k"], cell["reason"]))
        check(all(harness.scoring_view(r) is r for r in said)
              and harness.scoring_view({"ok_http": False, "response": "ERROR: timeout", "meta": {"hidden": None}})["response"]
              == "ERROR: timeout" and harness.scoring_view({"response": "ERROR: x"})["response"] == "ERROR: x",
              "words: scoring_view leaves good rows, transport failures and foreign rows untouched")
        lab.mock.add("says-nothing-done", ms.edit_script({}, run_tests=False, summary="ERROR: could not find the bug."))
        cfg = harness.Config(base_url=lab.mock.base_url, model="says-nothing-done", wall_s=120)
        row, _ = harness.run_agent(t1, cfg, sample=1)
        cell = checker.score(tests, [row])["says-nothing-done"][t1["id"]]
        check(not row["passed"] and scoring.is_usable(row) and cell["frac"] == 0.0 and "hidden battery" in cell["reason"],
              "words: a run that changed nothing fails by the hidden battery, not by its wording", cell["reason"])
        failed_http = {"tier": "agentic", "model": "says", "test_id": t1["id"], "sample": 9, "ok_http": False,
                       "eval_count": 0, "response": "ERROR: connection refused", "meta": {"hidden": None}}
        cell = checker.score(tests, [failed_http])["says"][t1["id"]]
        check(cell["frac"] == 0.0 and "no answer" in cell["reason"],
              "words: a real transport failure is still 'no answer' for scoring.py", cell["reason"])
        # a server that reports zero output tokens (legacy function_call shape) for a run that did work
        zero = ms.edit_script(sol1, run_tests=False, dialect="function_call")
        for step in zero:
            step["tokens"] = 0
        row, tr, reqs = lab.run(t1, zero)
        check(row["passed"] and row["eval_count"] > 0 and row["meta"]["usage_estimated"] and scoring.is_usable(row),
              "words: a server reporting zero output tokens for a working run does not make the row unusable",
              (row["eval_count"], row["meta"]["usage_estimated"]))
        # A run in which the model produced nothing at all, and the engine says the generation ENDED (finish_reason
        # "stop"). The harness stores it as it is: zero tokens, no estimate, its own placeholder as the response,
        # and - since harness 1.4 - meta.done_reason "stop". With that recorded, bench/scoring.py does not take
        # the zero token count for an engine abort (harness 1.3 rows carried no stop reason, and scoring.py read
        # them as aborted). The row is graded like any other and fails the hidden battery: no file was changed.
        row, tr, reqs = lab.run(t1, [{"content": "", "tokens": 0}])
        cell = checker.score(tests, [row])[row["model"]][t1["id"]]
        check(row["meta"]["ended_by"] == "empty_turn" and row["eval_count"] == 0 and not row["meta"]["usage_estimated"]
              and row["response"].startswith("(no final message") and harness.scoring_view(row) is row and not row["passed"],
              "words: a run with no output at all (no call, no text, no token) is stored as it is - zero tokens, no estimate",
              (row["meta"]["ended_by"], row["eval_count"], row["response"][:40]))
        check(scoring.is_usable(row) and cell["frac"] == 0.0 and cell["k"] == 1 and "hidden battery" in cell["reason"]
              and not cell["truncated"] and row["meta"]["done_reason"] == "stop"
              and scoring.stop_kind(row) is None and harness.stop_kind(row) is None,
              "words: ... the engine reported a finished (empty) generation, so the row is not an unfinished one - for "
              "harness.stop_kind and for bench/scoring.py alike - and it is a failed sample by the hidden battery",
              (scoring.is_usable(row), cell["frac"], cell["reason"][:80], cell["truncated"], scoring.stop_kind(row)))
        # The same emptiness WITHOUT a finish reason and without a token count is an engine abort.
        row, tr, reqs = lab.run(t1, [{"content": "", "abort": True}])
        cell = checker.score(tests, [row])[row["model"]][t1["id"]]
        check(row["meta"]["ended_by"] == "engine_abort" and row["meta"]["done_reason"] is None and not row["passed"]
              and scoring.stop_kind(row) == "aborted" == harness.stop_kind(row) and cell["frac"] == 0.0 and cell["truncated"]
              and cell["reason"].startswith("unfinished generation: engine abort"),
              "words: ... while an empty message with no finish reason and no token count is an engine abort: an "
              "unfinished generation for both modules, and a failed sample by that rule",
              (row["meta"]["ended_by"], scoring.stop_kind(row), harness.stop_kind(row), cell["reason"][:80]))
        note("the wording of the final message does not reach the score")

        section("C9 command lines: harness.py -> results file -> checker.py / scoring.py")
        tmp = tempfile.mkdtemp(prefix="agentic_selftest_")
        try:
            out = os.path.join(tmp, "res.jsonl")
            lab.mock.add("ref", ms.by_task(tests, {t["id"]: ms.edit_script(ms.load_ref(ref_dir, t["id"])) for t in tests}))
            lab.mock.add("noop", ms.by_task(tests, {t["id"]: ms.edit_script({}) for t in tests}))
            state = {"k": 0}
            ref_agent, noop_agent = lab.mock.agents["ref"], lab.mock.agents["noop"]

            def two_of_three(payload, n):                 # passes samples 1 and 3, fails sample 2
                if n == 0:
                    state["k"] += 1
                return (noop_agent if state["k"] % 3 == 2 else ref_agent)(payload, n)
            lab.mock.add("flaky", two_of_three)
            only = "%s,%s" % (tests[0]["id"], tests[2]["id"])
            base = [sys.executable, os.path.join(HERE, "harness.py"), "--tests", tests_file] + ISO_ARGS + [
                "--base-url", lab.mock.base_url, "--out", out, "--wall", "120", "--meta", "host=selftest"]
            chk_base = [sys.executable, os.path.join(HERE, "checker.py"), tests_file]

            def cli(*extra):
                return subprocess.run(base + list(extra), capture_output=True, text=True, encoding="utf-8", errors="replace")
            p = cli("--model", "ref", "--samples", "2", "--only", only)
            rows = checker.load_rows(out)
            check(p.returncode == 0 and len(rows) == 4 and all(r["passed"] for r in rows), "CLI: 2 tasks x 2 samples written",
                  p.stdout[-600:] + p.stderr[-600:])
            check(sorted((r["test_id"], r["sample"]) for r in rows) == sorted((tid, k) for tid in only.split(",") for k in (1, 2))
                  and all(r["meta"]["host"] == "selftest" and r["meta"]["samples"] == 2 for r in rows),
                  "CLI: sample indices and --meta recorded")
            sent = lab.mock.requests_for("ref")
            check(all(q.get("temperature") == 0.2 and "top_p" not in q and "top_k" not in q and "seed" not in q for q in sent)
                  and all(r["meta"]["sampling"] == "protocol" and r["meta"]["temp"] == 0.2
                          and r["meta"]["top_p"] == r["meta"]["top_k"] == "engine default" for r in rows),
                  "CLI: the protocol arm sends temperature 0.2 and nothing else, and meta says so")
            check("| **total** | | 4/4 |" in p.stdout, "CLI: ends with a markdown table", p.stdout[-400:])
            check(all(os.path.isfile(os.path.join(tmp, r["meta"]["transcript"])) for r in rows),
                  "CLI: a full transcript is stored for every run")
            with open(os.path.join(tmp, rows[0]["meta"]["transcript"]), encoding="utf-8") as f:
                tr = json.load(f)
            check(tr["messages"][0]["content"] == tests[0]["prompt"] and len(tr["turns"]) == rows[0]["meta"]["turns"],
                  "CLI: the transcript holds the whole conversation")
            p = cli("--model", "ref", "--samples", "2", "--only", only)
            check(p.returncode == 0 and len(checker.load_rows(out)) == 4 and p.stdout.count("[skip]") == 4,
                  "CLI: finished cells are skipped on a rerun (no duplicate samples)")
            p = cli("--model", "flaky", "--samples", "3", "--only", tests[0]["id"])
            p2 = cli("--model", "noop", "--samples", "1", "--only", tests[0]["id"])
            p3 = cli("--model", "missing-model", "--samples", "1", "--only", tests[0]["id"], "--http-retries", "0")
            rows = checker.load_rows(out)
            check(p3.returncode == 2 and len(rows) == 8 and os.path.isfile(out + ".errors.jsonl")
                  and checker.load_rows(out + ".errors.jsonl")[0]["ok_http"] is False,
                  "CLI: a transport failure goes to <out>.errors.jsonl, not into the results", p3.stdout[-300:])
            table = checker.score(tests, rows)
            a = tests[0]["id"]
            check(table["ref"][a]["frac"] == 1.0 and table["ref"][a]["k"] == 2 and table["noop"][a]["frac"] == 0.0
                  and abs(table["flaky"][a]["frac"] - 2 / 3) < 1e-9 and table["flaky"][a]["k"] == 3,
                  "scoring.score_cell: the cell score is the mean pass rate over the samples",
                  {m: table[m][a]["frac"] for m in table})
            check(rows[-1]["model"] == "noop" and not rows[-1]["passed"], "CLI: the no-edit run is recorded as failed")
            forged = dict(rows[-1], passed=True,
                          meta=dict(rows[-1]["meta"], hidden={"passed": True, "reason": "hidden battery 10/10"}))
            g = checker.grade_one(tests[0], "", forged)
            check(not g[0] and "DISAGREES" in g[1], "checker: a row that merely CLAIMS a pass is re-run and fails", g[1])
            other = dict(rows[0], meta=dict(rows[0]["meta"], instance="0000"))
            g, g_trust = checker.grade_one(tests[0], "", other), checker.grade_one(tests[0], "", other, replay=False)
            check(not g[0] and not g_trust[0] and g[1].startswith("NO VERDICT, so no pass: the row was produced from another instance")
                  and "[not accepted - the harness recorded: hidden battery" in g[1] and g_trust[1].startswith("NO VERDICT"),
                  "checker: a row of another instance set has no verdict against this tests file and does not pass - replayed "
                  "or not (harness 1.4: it kept the verdict the harness had recorded for another repository)", g[1])
            ten = dict(tests[0], prompt=tests[0]["prompt"].replace("20", "10"), max_tool_calls=10)
            check(harness.instance_id(ten) != harness.instance_id(tests[0])
                  and harness.instance_id(dict(tests[0], budget_tokens=16000)) != harness.instance_id(tests[0])
                  and harness.instance_id(dict(tests[0], title="another title", num_ctx=4096)) == harness.instance_id(tests[0])
                  and rows[0]["meta"]["instance"] == harness.instance_id(tests[0]),
                  "instance: the fingerprint in a row covers what the run was given and judged by - prompt, repository, hidden "
                  "battery, call limit, token budget (old: repository and battery only, so a row generated under the 10-call "
                  "prompt carried the fingerprint of today's task)")
            stale = dict(rows[0], model="stale", meta={k: v for k, v in dict(rows[0]["meta"], harness="agentic-harness/1.3").items()
                                                      if not k.startswith("isolation")})
            stale_file = os.path.join(tmp, "stale.jsonl")
            with open(stale_file, "w", encoding="utf-8") as f:
                for r in (rows[0], stale):
                    f.write(json.dumps(r) + chr(10))
            p = subprocess.run(chk_base + [stale_file] + ISO_ARGS, capture_output=True, text=True, encoding="utf-8", errors="replace")
            check(p.returncode == 0 and "WARNING: 1 row(s) were written by another harness than this one (%s): agentic-harness/1.3 1."
                  % harness.HARNESS_VERSION in p.stdout and "WARNING: 1 row(s) do not record where the model's code was executed" in p.stdout,
                  "CLI: checker.py names rows written by another harness version and rows that do not record their isolation "
                  "(what a stale copy of the suite on another machine would produce)", p.stdout[:900] + p.stderr[-200:])
            n_before = len(lab.mock.requests_for("noop"))
            pv = cli("--model", "noop", "--samples", "1", "--only", tests[0]["id"], "--sampling", "vendor")
            pc = cli("--model", "noop", "--samples", "1", "--only", tests[0]["id"], "--temperature", "0.6", "--seed", "40")
            arms = checker.load_rows(out)[-2:]
            seen_meta(checker.load_rows(out) + checker.load_rows(out + ".errors.jsonl"), handed_over=("host",))
            sent = lab.mock.requests_for("noop")[n_before:]
            half = len(sent) // 2
            check(pv.returncode == 0 and pc.returncode == 0 and "[skip]" not in pv.stdout + pc.stdout
                  and [r["meta"]["sampling"] for r in arms] == ["vendor", "custom"]
                  and arms[0]["meta"]["temp"] == "engine default" and arms[1]["meta"]["temp"] == 0.6
                  and arms[1]["meta"]["sampling_seed"] == 41
                  and all("temperature" not in q and "seed" not in q for q in sent[:half])
                  and all(q.get("temperature") == 0.6 and q.get("seed") == 41 for q in sent[half:]),
                  "CLI: other sampling arms are separate cells (not skipped as done) and are labelled",
                  [r["meta"]["sampling"] for r in arms])
            flip = dict(arms[0], passed=True, meta=dict(arms[0]["meta"], final_files=ms.load_ref(ref_dir, a)))
            check(checker.score(tests, rows + [flip], arm="protocol")["noop"][a]["frac"] == 0.0
                  and checker.score(tests, rows + [flip], arm="vendor")["noop"][a]["frac"] == 1.0,
                  "checker: rows of another sampling arm never enter a protocol cell")
            p = subprocess.run(chk_base + [out, "--csv", os.path.join(tmp, "s.csv")] + ISO_ARGS,
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            check(p.returncode == 0 and "| ref | 2/2 |" in p.stdout and "| flaky | 2/3 |" in p.stdout
                  and "2 row(s) of other sampling arms were left out" in p.stdout
                  and os.path.isfile(os.path.join(tmp, "s.csv")), "CLI: checker.py prints the score table", p.stdout + p.stderr[-300:])
            check("hidden battery replayed; isolation: none - accepted by: " + SELFTEST_ACCEPTS in p.stdout
                  and ("cell rule: scoring.score_cell of bench/scoring.py, scoring rules %s" % scoring.PROTOCOL_VERSION) in p.stdout
                  and "protocol v2" not in p.stdout and "instance set public  instance seed %s" % doc["seed"] in p.stdout,
                  "CLI: checker.py says where it replayed, which instance set it scored, and names the version of the scoring "
                  "rules as bench/scoring.py has it (%s) - not a 'v2' of its own" % scoring.PROTOCOL_VERSION, p.stdout[:700])
            # the reference agent used 2 + files + 1 calls in every run: that number is the median the table shows
            ref_calls = sorted(r["meta"]["tool_calls"] for r in rows if r["model"] == "ref")
            ref_line = [ln for ln in p.stdout.splitlines() if ln.startswith("| ref |")]
            head = [ln for ln in p.stdout.splitlines() if ln.startswith("| model |")]
            cols = [c.strip() for c in head[0].strip("|").split("|")] if head else []
            vals = [c.strip() for c in ref_line[0].strip("|").split("|")] if ref_line else []
            import statistics
            check(cols[-4:] == ["mean pass rate", "tool calls used, median", "runs at the call limit", "tasks run"]
                  and len(vals) == len(cols) and vals[-3] == "%g" % statistics.median(ref_calls)
                  and vals[-2] == "0 of %d" % len(ref_calls),
                  "CLI: next to the score, checker.py prints the median number of tool calls the model's scored runs used "
                  "(%g for the reference agent) and how many runs reached the limit" % statistics.median(ref_calls),
                  (cols[-4:], vals[-4:]))
            with open(os.path.join(tmp, "s.csv"), encoding="utf-8") as f:
                csv_head = f.readline().strip()
            check(csv_head == "model,test_id,frac,k,passed,reason,calls_median,unfinished,annulled", "CLI: the CSV carries "
                  "the median calls and the unfinished kinds of every cell", csv_head)
            p = subprocess.run([sys.executable, os.path.join(HERE, "harness.py"), "--tests", tests_file, "--base-url", "x",
                                "--model", "x", "--list"], capture_output=True, text=True)
            check(p.returncode == 0 and p.stdout.count("\n") == 6, "CLI: --list shows the six tasks (it runs nothing and "
                  "needs no --isolation)", p.stdout + p.stderr[-300:])
            note("results file, error file, transcripts, resume and score table verified")

            section("C9b the no-sampler arm and its labels: vendor / vendor_declared / engine_default are one arm")
            # bench_v2.ps1 runs the suite with --sampling vendor (no sampler field) and - once the harness says it
            # reads them - hands over what applied as --meta sampling=vendor_declared | engine_default. A file begun
            # by a harness that knew the arm only as "vendor" must be continued, not redone, and scored as one arm.
            lab.mock.add("labelled", ref_agent)
            lab.mock.add("labelled-e", ref_agent)
            out_l = os.path.join(tmp, "labels.jsonl")
            a, c = tests[0]["id"], tests[2]["id"]

            def cli_l(model, *extra, out=None):
                return subprocess.run([sys.executable, os.path.join(HERE, "harness.py"), "--tests", tests_file] + ISO_ARGS
                                      + ["--base-url", lab.mock.base_url, "--out", out or out_l, "--wall", "120",
                                         "--model", model, "--only", "%s,%s" % (a, c)] + list(extra),
                                      capture_output=True, text=True, encoding="utf-8", errors="replace")

            def runs(model):                              # a run begins with a request that holds the prompt alone
                return sum(1 for q in lab.mock.requests_for(model) if len(q.get("messages") or []) == 1)

            def stored(model):
                return sorted((r["test_id"], r["sample"], r["meta"]["sampling"]) for r in checker.load_rows(out_l) if r["model"] == model)

            def label_field(model):                       # meta.sampling_label of every stored row; None = the row has no such field
                return sorted((r["test_id"], r["sample"], r["meta"].get("sampling_label"))
                              for r in checker.load_rows(out_l) if r["model"] == model)
            label = ["--meta", "sampling=vendor_declared", "--meta", "sampling_label=vendor_declared"]
            p1 = cli_l("labelled", "--samples", "1", "--sampling", "vendor")
            check(p1.returncode == 0 and runs("labelled") == 2 and stored("labelled") == [(a, 1, "vendor"), (c, 1, "vendor")]
                  and all("temperature" not in q and "top_p" not in q and "top_k" not in q for q in lab.mock.requests_for("labelled")),
                  "labels: a run without a label sends no sampler field and writes the harness's own word, meta.sampling = 'vendor'",
                  (stored("labelled"), p1.stdout[-300:] + p1.stderr[-300:]))
            check(label_field("labelled") == [(a, 1, None), (c, 1, None)],
                  "labels: ... and no meta.sampling_label - the harness has no such field of its own (README 'Sampling', "
                  "METHODOLOGY 2.13: 'writes `vendor` in `meta.sampling` ... and no `meta.sampling_label`')", label_field("labelled"))
            p2 = cli_l("labelled", "--samples", "2", "--sampling", "vendor", *label)
            check(p2.returncode == 0 and p2.stdout.count("[skip]") == 2 and runs("labelled") == 4
                  and stored("labelled") == [(a, 1, "vendor"), (a, 2, "vendor_declared"), (c, 1, "vendor"), (c, 2, "vendor_declared")],
                  "labels: a run labelled vendor_declared resumes the run labelled 'vendor' - sample 1 is skipped, only sample 2 "
                  "is run, and its rows carry the label as meta.sampling",
                  (p2.stdout.count("[skip]"), runs("labelled"), stored("labelled"), p2.stderr[-300:]))
            check(label_field("labelled") == [(a, 1, None), (a, 2, "vendor_declared"), (c, 1, None), (c, 2, "vendor_declared")],
                  "labels: meta.sampling_label is in a row only where --meta sampling_label=... handed it over (as bench_v2.ps1 "
                  "does): the two new rows carry it, the rows of the unlabelled run still have none", label_field("labelled"))
            p3 = cli_l("labelled", "--samples", "2", "--sampling", "vendor", *label)
            check(p3.returncode == 0 and p3.stdout.count("[skip]") == 4 and "[run ]" not in p3.stdout and runs("labelled") == 4
                  and len(stored("labelled")) == 4,
                  "labels: the same labelled run again finds its own labelled rows - no finished cell is run a second time "
                  "(old: rows labelled vendor_declared were another arm, so sample 2 was drawn again on every run)",
                  (p3.stdout.count("[skip]"), runs("labelled"), len(stored("labelled"))))
            p4 = cli_l("labelled", "--samples", "2", "--sampling", "unpinned")
            check(p4.returncode == 0 and p4.stdout.count("[skip]") == 4 and runs("labelled") == 4 and len(stored("labelled")) == 4
                  and "sampling=vendor " in p4.stdout,
                  "labels: --sampling unpinned is the same arm as --sampling vendor, and a run WITHOUT a label resumes labelled rows",
                  (p4.returncode, p4.stdout.count("[skip]"), runs("labelled"), p4.stderr[-300:]))
            p5 = cli_l("labelled-e", "--samples", "1", "--sampling", "vendor", "--meta", "sampling=engine_default")
            p6 = cli_l("labelled-e", "--samples", "1", "--sampling", "vendor")
            check(p5.returncode == 0 and p6.returncode == 0 and runs("labelled-e") == 2 and p6.stdout.count("[skip]") == 2
                  and stored("labelled-e") == [(a, 1, "engine_default"), (c, 1, "engine_default")],
                  "labels: engine_default is read the same way - rows written with it are finished cells of the no-sampler arm",
                  (runs("labelled-e"), stored("labelled-e")))
            # The same file with a byte-order mark in front - what Windows PowerShell 5.1 leaves when it rewrites a file
            # with "-Encoding utf8", for example to remove the rows of an invalid run. Its first row must not get lost.
            out_b = os.path.join(tmp, "labels_bom.jsonl")
            with open(out_l, encoding="utf-8") as f:
                body = f.read()
            with open(out_b, "w", encoding="utf-8-sig", newline="\n") as f:
                f.write(body)
            first = checker.load_rows(out_l)[0]
            check(len(checker.load_rows(out_l)) == 6 and checker.load_rows(out_b) == checker.load_rows(out_l)
                  and harness._existing(out_b) == harness._existing(out_l) and len(harness._existing(out_b)) == 6,
                  "byte-order mark: checker.load_rows and the resume pass read a results file that begins with one like the "
                  "same file without it (old: line 1 was 'not JSON' and skipped - the row of %s sample %s was not seen)"
                  % (first["test_id"], first["sample"]), (len(checker.load_rows(out_b)), len(harness._existing(out_b))))
            pm = cli_l("labelled", "--samples", "2", "--sampling", "vendor", out=out_b)
            check(pm.returncode == 0 and pm.stdout.count("[skip]") == 4 and "[run ]" not in pm.stdout and runs("labelled") == 4
                  and len(checker.load_rows(out_b)) == 6,
                  "byte-order mark: a rerun on that file skips every finished cell (old: the cell of the first row was run a "
                  "second time)", (pm.stdout.count("[skip]"), runs("labelled"), pm.stderr[-300:]))
            n_rows, n_runs = len(checker.load_rows(out_l)), runs("labelled")
            bad1 = cli_l("labelled", "--samples", "3", "--sampling", "protocol", "--meta", "sampling=vendor_declared")
            bad2 = cli_l("labelled", "--samples", "3", "--sampling", "vendor", "--meta", "sampling=protocol")
            check(bad1.returncode == 1 and bad2.returncode == 1 and "names the sampling arm" in bad1.stderr
                  and "names the sampling arm" in bad2.stderr and runs("labelled") == n_runs and len(checker.load_rows(out_l)) == n_rows,
                  "labels: --meta sampling=<word of another arm> is refused before anything is run (a protocol run labelled "
                  "vendor_declared would never find its own cells again)",
                  (bad1.returncode, bad2.returncode, bad1.stderr[-200:], runs("labelled")))
            rows_l = checker.load_rows(out_l)
            seen_meta(rows_l, handed_over=("sampling_label",))
            by_arm ={arm: checker.score(tests, rows_l, arm=arm) for arm in ("vendor", "unpinned", "protocol", None)}
            cell = by_arm["vendor"].get("labelled", {}).get(a) or {}
            check(cell.get("k") == 2 and cell.get("frac") == 1.0
                  and [r["meta"]["sampling"] for r in cell.get("rows", [])] == ["vendor", "vendor_declared"]
                  and by_arm["vendor"]["labelled-e"][c]["k"] == 1,
                  "checker: rows that say 'vendor' and rows labelled vendor_declared are scored as ONE arm - one cell of 2 samples "
                  "(old: --arm vendor found only the rows that say 'vendor', k = 1)", (cell.get("k"), cell.get("frac")))
            check({m: {t: (x["k"], x["frac"]) for t, x in per.items()} for m, per in by_arm["unpinned"].items()}
                  == {m: {t: (x["k"], x["frac"]) for t, x in per.items()} for m, per in by_arm["vendor"].items()}
                  and by_arm["protocol"] == {} and sorted(by_arm[None]) == ["labelled", "labelled-e"],
                  "checker: arm 'unpinned' selects the same rows as 'vendor'; none of them is a protocol row")
            try:
                checker.score(tests, rows_l, arm="vendor_declared")
                refused = False
            except ValueError:
                refused = True
            check(refused, "checker: a label is not an arm - score(arm='vendor_declared') is refused, not answered with a part of the arm")

            def chk(*extra):
                return subprocess.run(chk_base + [out_l] + ISO_ARGS + list(extra),
                                      capture_output=True, text=True, encoding="utf-8", errors="replace")
            pv, pu, pp, pb = chk("--arm", "vendor"), chk("--arm", "unpinned"), chk(), chk("--arm", "vendor_declared")
            table = lambda text: [ln for ln in text.splitlines() if ln.startswith("| labelled")]
            check(pv.returncode == 0 and "(6 rows of sampling arm 'vendor'," in pv.stdout
                  and "no sampler field was sent in 6 of them; meta.sampling says what applied: engine_default 2, vendor 2, "
                      "vendor_declared 2 ('vendor' = not recorded in that row)" in pv.stdout
                  and len(table(pv.stdout)) == 2 and table(pv.stdout)[0].startswith("| labelled | 2/2 | - | 2/2 |")
                  and "left out" not in pv.stdout,
                  "CLI: checker.py --arm vendor scores the labelled and the unlabelled rows together and says what the rows record",
                  pv.stdout + pv.stderr[-300:])
            check(pu.returncode == 0 and table(pu.stdout) == table(pv.stdout) and len(table(pu.stdout)) == 2,
                  "CLI: checker.py --arm unpinned prints the same table as --arm vendor", pu.stdout + pu.stderr[-300:])
            pvb = subprocess.run(chk_base + [out_b, "--arm", "vendor"] + ISO_ARGS,
                                 capture_output=True, text=True, encoding="utf-8", errors="replace")
            check(pvb.returncode == 0 and table(pvb.stdout) == table(pv.stdout) and len(table(pvb.stdout)) == 2
                  and "(6 rows of sampling arm 'vendor'," in pvb.stdout and "not JSON" not in pvb.stderr,
                  "CLI: checker.py prints the same table for the file that begins with a byte-order mark, and skips no line of it "
                  "(old: 'line 1 is not JSON, skipped')", pvb.stdout + pvb.stderr[-300:])
            check(pp.returncode == 0 and "(0 rows of sampling arm 'protocol'," in pp.stdout and not table(pp.stdout)
                  and "6 row(s) of other sampling arms were left out: vendor 6 (--arm protocol | vendor | custom | all)" in pp.stdout,
                  "CLI: the default arm of checker.py is protocol; rows of the no-sampler arm are left out of it and named",
                  pp.stdout + pp.stderr[-300:])
            check(pb.returncode == 2 and "invalid choice" in pb.stderr,
                  "CLI: checker.py --arm takes an arm, not a label (vendor_declared alone is refused)", pb.stderr[-300:])
            note("a labelled run resumes an unlabelled one and the other way round; the checker scores them as one arm")

            section("C9c vendor_card: the third label of that arm - the values of the model's entry in vendor_cards.json are SENT")
            # For a model whose package declares no sampler parameter and that has an entry in bench/vendor_cards.json,
            # bench_v2.ps1 sends the values of the entry (--temperature / --top-p / --top-k, the rest as --body) and labels
            # the run --meta sampling=vendor_card. What an entry may hold is the rule of 2026-12-09 (bench/METHODOLOGY.md,
            # 2.13): values the author recommends in the model card (README) of the author's own repository; those of its
            # generation_config.json only when that README does not mention sampling at all; nothing when the README
            # gives ranges or the conditions of the author's evaluations. This harness reads neither; the "card" of the
            # titles below is the entry. Until harness 1.6 such a run was "custom", the label was "another
            # arm" (exit code 1), and the wrapper answered VENDOR_CARD_UNSUPPORTED for the agentic suite.
            lab.mock.add("carded", ref_agent)
            lab.mock.add("carded-p", ref_agent)
            out_c = os.path.join(tmp, "card.jsonl")
            handed = ["sampling_label", "sampler_temperature", "sampler_temperature_source", "sampler_top_p",
                      "sampler_top_p_source", "sampler_card_url", "sampler_card_date", "host"]
            card = ["--sampling", "vendor", "--temperature", "0.7", "--top-p", "0.8", "--body", "min_p=0.05",
                    "--meta", "sampling=vendor_card", "--meta", "sampling_label=vendor_card", "--meta", "top_k=not sent",
                    "--meta", "sampler_temperature=0.7", "--meta", "sampler_temperature_source=card",
                    "--meta", "sampler_top_p=0.8", "--meta", "sampler_top_p_source=card",
                    "--meta", "sampler_card_url=https://example.invalid/model-card", "--meta", "sampler_card_date=2026-12-07",
                    "--meta", "host=selftest"]

            def stored_c(model):
                if not os.path.exists(out_c):
                    return []
                return sorted((r["test_id"], r["sample"], r["meta"]["sampling"]) for r in checker.load_rows(out_c) if r["model"] == model)
            # the wrapper's question (bench_v2.ps1, Test-HarnessAccepts): the run itself with --samples 0
            q = cli_l("carded", "--samples", "0", *card, out=out_c)
            check(q.returncode == 0 and "sampling=vendor " in q.stdout and runs("carded") == 0 and not os.path.exists(out_c),
                  "vendor_card: the wrapper's question - the run with the card's values, the label and --samples 0 - is "
                  "answered yes (exit code 0, nothing run; harness 1.5: exit code 1, 'names the sampling arm')",
                  (q.returncode, q.stdout[-200:], q.stderr[-300:]))
            c1 = cli_l("carded", "--samples", "1", *card, out=out_c)
            sent = lab.mock.requests_for("carded")
            rows_c = checker.load_rows(out_c) if os.path.exists(out_c) else []
            check(c1.returncode == 0 and runs("carded") == 2 and stored_c("carded") == [(a, 1, "vendor_card"), (c, 1, "vendor_card")]
                  and sent and all(q.get("temperature") == 0.7 and q.get("top_p") == 0.8 and q.get("min_p") == 0.05 and "top_k" not in q
                                   for q in sent),
                  "vendor_card: every request of the run carries the card's values (temperature 0.7, top_p 0.8, min_p 0.05) "
                  "and no other sampler field; the rows carry the label as meta.sampling",
                  (c1.returncode, stored_c("carded"), c1.stderr[-300:]))
            check(rows_c and all(harness.row_arm(r) == "vendor" and r["meta"]["temp"] == 0.7 and r["meta"]["top_p"] == 0.8
                                 and r["meta"]["top_k"] == "not sent" and r["meta"]["extra_body"] == {"min_p": 0.05}
                                 and r["meta"]["sampling_label"] == "vendor_card" and r["meta"]["sampler_temperature_source"] == "card"
                                 and r["meta"]["sampler_card_url"] == "https://example.invalid/model-card" and r["passed"]
                                 for r in rows_c),
                  "vendor_card: such a row is a row of the no-sampler arm (row_arm), records the values that were sent "
                  "(meta.temp, meta.top_p, meta.extra_body) and keeps what the wrapper says about the card",
                  [(harness.row_arm(r), r["meta"].get("temp"), r["meta"].get("top_k")) for r in rows_c])
            c2 = cli_l("carded", "--samples", "2", *card, out=out_c)
            c3 = cli_l("carded", "--samples", "2", *card, out=out_c)
            check(c2.returncode == 0 and c2.stdout.count("[skip]") == 2 and c3.returncode == 0 and c3.stdout.count("[skip]") == 4
                  and "[run ]" not in c3.stdout and runs("carded") == 4 and len(stored_c("carded")) == 4,
                  "vendor_card: the run finds its own rows again - a top-up runs only the missing sample, the same command "
                  "again runs nothing (as 'custom' with a vendor_card label the cells would never have been found)",
                  (c2.stdout.count("[skip]"), c3.stdout.count("[skip]"), runs("carded"), c2.stderr[-200:]))
            # a card whose one value happens to be the protocol's temperature: still this arm, not "protocol"
            only_t = ["--sampling", "vendor", "--temperature", "0.2", "--meta", "sampling=vendor_card"]
            p1, p2 = cli_l("carded-p", "--samples", "1", *only_t, out=out_c), cli_l("carded-p", "--samples", "1", *only_t, out=out_c)
            check(p1.returncode == 0 and p2.returncode == 0 and runs("carded-p") == 2 and p2.stdout.count("[skip]") == 2
                  and stored_c("carded-p") == [(a, 1, "vendor_card"), (c, 1, "vendor_card")] and "sampling=vendor " in p1.stdout,
                  "vendor_card: a card that gives temperature 0.2 and nothing else is filed under the no-sampler arm too, "
                  "not under 'protocol' - the label decides, not the number", (p1.returncode, stored_c("carded-p"), p1.stderr[-200:]))
            # the label where it does not belong: refused before anything runs
            n_runs, n_rows = runs("carded"), len(checker.load_rows(out_c))
            bad_none = cli_l("carded", "--samples", "3", "--sampling", "vendor", "--meta", "sampling=vendor_card", out=out_c)
            bad_prot = cli_l("carded", "--samples", "3", "--sampling", "protocol", "--meta", "sampling=vendor_card", out=out_c)
            bad_decl = cli_l("carded", "--samples", "3", "--sampling", "vendor", "--temperature", "0.7",
                             "--meta", "sampling=engine_default", out=out_c)
            check(bad_none.returncode == 1 and "carry no sampler field" in bad_none.stderr
                  and bad_prot.returncode == 1 and "--sampling protocol" in bad_prot.stderr
                  and bad_decl.returncode == 1 and "names the sampling arm 'vendor'" in bad_decl.stderr
                  and runs("carded") == n_runs and len(checker.load_rows(out_c)) == n_rows,
                  "vendor_card: the label is accepted exactly when sampler fields are sent on that arm - vendor_card on a run "
                  "that sends none, vendor_card on a --sampling protocol run, and a no-sampler label on a run that does "
                  "send sampler fields are all refused before anything runs (exit code 1)",
                  (bad_none.returncode, bad_prot.returncode, bad_decl.returncode, bad_none.stderr[-200:], bad_prot.stderr[-200:]))
            for extra, fields, ok in (({"sampling": "vendor_card"}, {}, False), ({"sampling": "vendor_card"}, {"temperature": 0.7}, True),
                                      ({"sampling": "engine_default"}, {"temperature": 0.7}, False)):
                try:
                    lab_cfg = harness.Config(base_url=lab.mock.base_url, model="carded", sampling=fields, extra_meta=extra,
                                             wall_s=60, isolation=SELFTEST_ISOLATION)
                    row_x, _ = harness.run_agent(tests[0], lab_cfg)
                    got = (True, row_x["meta"]["sampling"], harness.row_arm(row_x))
                except harness.MetaRefused as e:
                    got = (False, str(e)[:80], None)
                check(got[0] == ok and (not ok or got[1:] == ("vendor_card", "vendor")),
                      "vendor_card: run_agent (no command line) applies the same rule - label %(sampling)s" % extra
                      + " with request fields %s is %s" % (fields or "none", "accepted" if ok else "refused (MetaRefused)"), got)
            # the checker: one arm, the label counted in the "what applied" line
            rows_c = checker.load_rows(out_c)
            seen_meta(rows_c, handed_over=handed)
            arms_c = {arm: checker.score(tests, rows_c, arm=arm) for arm in ("vendor", "unpinned", "protocol", "custom", None)}
            check(arms_c["vendor"]["carded"][a]["k"] == 2 and arms_c["vendor"]["carded"][a]["frac"] == 1.0
                  and arms_c["vendor"]["carded-p"][c]["k"] == 1 and sorted(arms_c["unpinned"]) == ["carded", "carded-p"]
                  and arms_c["protocol"] == {} and arms_c["custom"] == {} and sorted(arms_c[None]) == ["carded", "carded-p"],
                  "checker: rows labelled vendor_card are scored under --arm vendor / unpinned, and are neither protocol nor "
                  "custom rows (harness 1.5: an arm of their own, found by no --arm)",
                  {k: sorted(v) for k, v in arms_c.items()})
            try:
                checker.score(tests, rows_c, arm="vendor_card")
                refused = False
            except ValueError as e:
                refused = "is a label of the arm" in str(e) and "vendor_card" in str(e)
            check(refused, "checker: vendor_card is a label, not an arm - score(arm='vendor_card') is refused")
            pc = subprocess.run(chk_base + [out_c, "--arm", "vendor"] + ISO_ARGS, capture_output=True, text=True,
                                encoding="utf-8", errors="replace")
            check(pc.returncode == 0 and "(6 rows of sampling arm 'vendor'," in pc.stdout
                  and "the values of a model card were sent in all 6 of them (meta.sampling: vendor_card 6)" in pc.stdout
                  and "left out" not in pc.stdout and "| carded | 2/2 | - | 2/2 |" in pc.stdout,
                  "CLI: checker.py --arm vendor scores rows labelled vendor_card and says that a card's values were sent",
                  pc.stdout[:600] + pc.stderr[-300:])
            both = os.path.join(tmp, "labels_and_card.jsonl")
            with open(both, "w", encoding="utf-8", newline="\n") as f:
                for path in (out_l, out_c):
                    with open(path, encoding="utf-8") as g:
                        f.write(g.read())
            pb2 = subprocess.run(chk_base + [both, "--arm", "unpinned"] + ISO_ARGS, capture_output=True, text=True,
                                 encoding="utf-8", errors="replace")
            check(pb2.returncode == 0 and "(12 rows of sampling arm 'vendor'," in pb2.stdout
                  and "no sampler field was sent in 6 of them; meta.sampling says what applied: engine_default 2, vendor 2, "
                      "vendor_declared 2 ('vendor' = not recorded in that row); the values of a model card were sent in 6 more "
                      "(vendor_card)" in pb2.stdout,
                  "CLI: in a file that holds all three labels the line that says what applied counts the card rows apart - "
                  "no sampler field was sent in the others", pb2.stdout[:700] + pb2.stderr[-300:])
            note("a run that sends the values of a vendor_cards.json entry under the label vendor_card is accepted, resumed and "
                 "scored as the no-sampler arm")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    finally:
        lab.mock.stop()

    section("C10 text parsing units")
    cases = [
        ('<tool_call>\n{"name": "read_file", "arguments": {"path": "a.py"}}\n</tool_call>', [("read_file", {"path": "a.py"})]),
        ('<tool_call>{"name": "run_tests"}</tool_call>', [("run_tests", {})]),
        ('```json\n{"name": "list_files", "parameters": {"path": "."}}\n```', [("list_files", {"path": "."})]),
        ('{"name": "write_file", "arguments": {"path": "a.py", "content": "d = {1: 2}\\n"}}',
         [("write_file", {"path": "a.py", "content": "d = {1: 2}\n"})]),
        ('[TOOL_CALLS] [{"name": "read_file", "arguments": {"path": "a"}}, {"name": "run_tests", "arguments": {}}]',
         [("read_file", {"path": "a"}), ("run_tests", {})]),
        ('```tool_code\nprint(read_file(path="a.py"))\n```', [("read_file", {"path": "a.py"})]),
        ('<tool_call>{"name": "read_file", "arguments": "{\\"path\\": \\"a.py\\"}"}</tool_call>', [("read_file", {"path": "a.py"})]),
        ('I fixed `quote.py`; the config is {"name": "demo", "arguments": {}} now.', []),
        ('Summary:\n```python\ndef f():\n    return {"name": "read_file"}\n```\nAll done.', []),
        ('<think>{"name": "run_tests", "arguments": {}}</think>All done.', []),
        ('<think>I should call <tool_call>{"name": "run_tests"}</tool_call>', []),
        ('<function=read_file>{"path": "a.py"}</function>', [("read_file", {"path": "a.py"})]),
        ('<tool_call>\n<function=write_file>\n<parameter=path>\na.py\n</parameter>\n<parameter=content>\nx = 1\n\n'
         '</parameter>\n</function>\n</tool_call>', [("write_file", {"path": "a.py", "content": "x = 1\n"})]),
        ('<function=run_tests>\n</function>', [("run_tests", {})]),
        ('<|python_tag|>{"name": "read_file", "parameters": {"path": "a.py"}}<|eom_id|>', [("read_file", {"path": "a.py"})]),
        # inside an explicit call tag a call to a tool that does not exist is a call (execute_tool answers "unknown
        # tool", as in native mode) - until harness 1.8.1 the turn was taken for the final answer (external audit
        # 2026-12-11, normalisation 3.3.f); outside a call tag (fences, bare JSON) only the four tools count
        ('<function=launch_missiles>{"a": 1}</function> done', [("launch_missiles", {"a": 1})]),
        ('```json\n{"name": "launch_missiles", "arguments": {"a": 1}}\n```', []),
        ('{"name": "launch_missiles", "arguments": {"a": 1}}', []),
        ('I used <tool_call> blocks to call write_file and run_tests.', []),
    ]
    for text, want in cases:
        got = [(c.name, c.args) for c in harness.text_calls(text)[0]]
        check(got == want, "text_calls: %s" % text[:50].replace("\n", " "), got)
    bad = harness.text_calls('<tool_call>{"name": "write_file", "arguments": {"path": "a.py", "content": "x' + chr(10)
                             + 'y"}}</tool_call>')[0]
    check(len(bad) == 1 and bad[0].name == "write_file" and bad[0].error and "could not be parsed" in bad[0].error,
          "text_calls: a tagged call with a raw newline in a JSON string is one failed call", [(c.name, c.error) for c in bad])
    arm = harness.sampling_arm
    check(arm({}) == "vendor" and arm({"seed": 5}) == "vendor" and arm({"temperature": 0.2}) == "protocol"
          and arm({"temperature": 0.2, "top_p": 0.9, "top_k": 40, "seed": 1}) == "protocol"
          and arm({"temperature": 0.6}) == "custom" and arm({"temperature": 0.2, "top_p": 0.5}) == "custom"
          and arm({"top_k": 40}) == "custom" and arm({"temperature": 0.2, "min_p": 0.1}) == "custom"
          and harness.row_arm({}) == "protocol" and harness.row_arm({"meta": {"sampling": "vendor"}}) == "vendor",
          "sampling arms are named from the fields a request carries")
    no_sampler = arm({})
    check(all(harness.row_arm({"meta": {"sampling": w}}) == no_sampler
              for w in ("vendor", "unpinned", "vendor_declared", "engine_default", " Vendor_Declared ", "ENGINE_DEFAULT",
                        "vendor_card", " Vendor_Card "))
          and harness.row_arm({"meta": {"sampling": "protocol"}}) == arm({"temperature": 0.2}) == "protocol"
          and harness.row_arm({"meta": {"sampling": "custom"}}) == "custom" and harness.row_arm({"meta": {"sampling": ""}}) == "protocol"
          and harness.row_arm({"meta": {}}) == "protocol" and harness.row_arm({"meta": "x"}) == "protocol"
          and harness.row_arm({"meta": {"sampling": "vendor_declared_x"}}) == "vendor_declared_x",
          "row_arm: 'vendor', 'unpinned' and the labels vendor_declared / engine_default / vendor_card are the arm "
          "sampling_arm({}) names (old: a labelled row was an arm of its own; until harness 1.6 vendor_card was); other "
          "words are left alone",
          [harness.row_arm({"meta": {"sampling": w}}) for w in ("vendor", "unpinned", "vendor_declared", "engine_default", "vendor_card")])
    # the label of a run against the fields its requests carry (label_refusal), and the arm it is filed under (run_arm)
    card_fields = {"temperature": 0.7, "top_p": 0.8}
    check(harness.label_refusal("vendor_card", card_fields) == "" and harness.run_arm(card_fields, "vendor_card") == no_sampler
          and harness.run_arm({"temperature": 0.2}, " Vendor_Card ") == no_sampler and harness.run_arm({"min_p": 0.05}, "vendor_card") == no_sampler
          and harness.run_arm(card_fields) == "custom" and harness.run_arm(card_fields, "custom") == "custom"
          and harness.run_arm({"temperature": 0.2}) == "protocol" and harness.run_arm({}, "engine_default") == no_sampler
          and harness.run_arm({}, "vendor_card") == no_sampler == harness.run_arm({}),
          "run_arm: a run that sends sampler fields under the label vendor_card is a run of the no-sampler arm - also when "
          "the one value of the card is the protocol's temperature; without that label the same fields are 'custom'")
    check("SENT" in harness.label_refusal("vendor_card", {}) and "SENT" in harness.label_refusal("vendor_card", {"seed": 5})
          and "names the sampling arm 'vendor'" in harness.label_refusal("engine_default", card_fields)
          and "names the sampling arm 'vendor'" in harness.label_refusal("vendor_declared", {"temperature": 0.2})
          and harness.label_refusal("engine_default", {}) == "" and harness.label_refusal(None, card_fields) == ""
          and harness.label_refusal("protocol", {"temperature": 0.2}) == "" and harness.label_refusal("custom", card_fields) == "",
          "label_refusal: vendor_card needs sampler fields in the requests; vendor_declared / engine_default need none")
    check(harness.CARD_LABEL == "vendor_card" and harness.NO_SAMPLER_LABELS == ("vendor_declared", "engine_default", "vendor_card"),
          "the three labels of the no-sampler arm", harness.NO_SAMPLER_LABELS)
    # The question bench_v2.ps1 puts to the harness before it hands a label over as meta.sampling
    # (Test-HarnessReadsLabels): one start of the interpreter, the suite directory as the argument.
    question = ("import sys; sys.path.insert(0, sys.argv[1]); import harness; a = harness.sampling_arm({}); "
                "print('LABELS-' + ('READ' if all(harness.row_arm({'meta': {'sampling': s}}) == a "
                "for s in ('vendor_declared', 'engine_default')) else 'NOT-READ'))")

    def ask(code):
        p = subprocess.run([sys.executable, "-B", "-c", code, HERE], capture_output=True, text=True)
        return p.returncode, p.stdout.split(), p.stderr[-300:]
    check(ask(question)[:2] == (0, ["LABELS-READ"]),
          "the wrapper's question (does row_arm of a labelled row equal sampling_arm({})?) is answered LABELS-READ", ask(question))
    wrapper = os.path.join(BENCH, "bench_v2.ps1")
    found = None
    if os.path.isfile(wrapper):
        with open(wrapper, encoding="utf-8-sig") as f:
            found = re.search(r'function Test-HarnessReadsLabels \{\s*\$code = "([^"\n]*)"', f.read())
    if found is None or "$" in found.group(1) or "`" in found.group(1):
        note("(bench_v2.ps1 with a readable Test-HarnessReadsLabels is not next to the suite: its own text of the question was not run)")
    else:
        check(ask(found.group(1))[:2] == (0, ["LABELS-READ"]),
              "... and so is the one-liner as bench_v2.ps1 has it today (read from %s)" % wrapper, ask(found.group(1)))
    check(harness.strip_reasoning("<think>a</think>\n\nanswer") == "answer"
          and harness.strip_reasoning("prefilled reasoning</think>answer") == "answer"
          and harness.strip_reasoning("<|channel>thought\nhmm<channel|>answer") == "answer"
          and harness.strip_reasoning("answer<think>unfinished") == "answer"
          and harness.strip_reasoning("plain") == "plain", "strip_reasoning handles the reasoning dialects of the corpus")


# ---- F: isolation ---------------------------------------------------------------------------
# A stand-in for the docker client: it appends every command line it receives to the file named
# in FAKE_DOCKER_LOG, answers `version` / `image inspect` / `exec` / `inspect` / `rm`, writes a
# container id to the file `run --cidfile` names (as the real client does once the daemon has
# created the container), answers the harness's isolation probe with a canned result
# (FAKE_DOCKER_MODE decides which property is broken), and for any other `run` executes the
# command ON THIS MACHINE in the mounted directory.  It proves what the harness SENDS to docker
# and what it DOES with docker's answers - not that a container isolates anything.
# Its answer for a daemon that is gone (modes daemon_down, after:N:daemon_down) is the text and the
# exit code the REAL client gave on this workstation; its answer for a directory the daemon may not
# open (mode mount_denied) holds the two lines and the exit code reported from the GPU machine on
# 2026-12-09 (not seen by this selftest's author); the other failure modes (lost_create,
# dies_during_run, blip, wait_failed, start_fails_127, start_fails_126, mount_denied_on_start,
# cid_denied, hang_gone ...) are MODELS
# of what docker might answer - each exists to show that one rule of harness.Isolation._container
# holds by itself, not to claim that docker answers that way.
FAKE_DOCKER = r'''
import json
import os
import subprocess
import sys
import time

# A loaded machine, on purpose (FakeDocker.arm_slow): while the file FAKE_DOCKER_SLOW_FIRST names exists, the next
# `run` removes it and waits longer than the 2 s limits of part F4 before it does anything - before it even writes
# its command line to the log, as a client the machine has not got round to starting.  Every later `run` is fast.
SLOW_FIRST = os.environ.get("FAKE_DOCKER_SLOW_FIRST")
if SLOW_FIRST and sys.argv[1:2] == ["run"]:
    try:
        os.remove(SLOW_FIRST)
        armed = True
    except OSError:
        armed = False
    if armed:
        time.sleep(15)
MODE = os.environ.get("FAKE_DOCKER_MODE", "ok")
args = sys.argv[1:]
if os.environ.get("FAKE_DOCKER_LOG"):
    with open(os.environ["FAKE_DOCKER_LOG"], "a", encoding="utf-8") as f:
        f.write(json.dumps(args) + "\n")
# What the REAL docker client 29.4.3 (Docker Desktop, Windows) answered on the workstation of
# this suite on 2026-12-07 with its daemon stopped - to `run`, `version`, `exec`, `inspect`, `rm`
# alike, each with exit code 1 (and `run --cidfile F` left no file F behind):
NO_DAEMON = ("failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine; check if the path is "
             "correct and if the daemon is running: open //./pipe/dockerDesktopLinuxEngine: The system cannot find "
             "the file specified.")
# A file next to the log lets the fake remember across its invocations: how many `run` commands
# it has seen (mode after:N:<mode> = "ok" for the first N `run` commands and everything asked
# until then, <mode> from the next `run` on), and that its "daemon" died (mode dies_during_run).
STATE = (os.environ.get("FAKE_DOCKER_LOG") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "fake")) + ".state"


def state():
    try:
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"runs": 0, "gone": False}


def remember(**kw):
    s = dict(state(), **kw)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(s, f)
    return s


def out(text, code=0):
    sys.stdout.write(text + "\n")
    sys.stdout.flush()
    sys.exit(code)


if not args:
    out("fake docker", 1)
st = state()
if args[0] == "run":
    st = remember(runs=st["runs"] + 1)
if MODE.startswith("after:"):
    _, n, later = MODE.split(":", 2)
    MODE = later if st["runs"] > int(n) else "ok"
# the daemon is gone: for every command (daemon_down), or since a run during which it died
if MODE == "daemon_down" or st["gone"]:
    out(NO_DAEMON, 1)
if MODE == "hang_then_down" and args[0] != "run":
    out(NO_DAEMON, 1)
if args[0] == "version":
    if MODE == "no_daemon":
        out("error during connect: the docker daemon is not running", 1)
    out("27.9.9-fake")
if args[:2] == ["image", "inspect"]:
    if MODE == "no_image":
        out("Error response from daemon: No such image: " + args[-1], 1)
    out("sha256:fake0123456789")
if args[0] == "exec":
    if MODE == "hang_gone":
        out("Error response from daemon: No such container: " + args[1], 1)
    if MODE == "hang_no_cgroup":
        out("cat: /sys/fs/cgroup/cpu.stat: No such file or directory\n"
            "cat: /sys/fs/cgroup/cpuacct/cpuacct.usage: No such file or directory", 1)
    out("usage_usec %s\nuser_usec 1\nsystem_usec 1" % os.environ.get("FAKE_DOCKER_CPU_USEC", "150000"))
if args[0] == "inspect":                       # inspect --format {{.State.Running}} NAME
    if MODE == "hang_gone":
        out("Error: No such object: " + args[-1], 1)
    out("true")
if args[0] in ("rm", "kill"):
    out(args[-1])
if args[0] != "run":
    out("fake docker: unknown command " + args[0], 1)
WITH_VALUE = {"--name", "--cidfile", "--pull", "--network", "--tmpfs", "--cap-drop", "--security-opt", "--memory", "--cpus",
              "--pids-limit", "-v", "-w", "-e", "--user"}
i, opts, env_pairs = 1, {}, []
while i < len(args) and args[i].startswith("-"):
    if args[i] in WITH_VALUE:
        if args[i] == "-e":
            env_pairs.append(args[i + 1])
        opts[args[i]] = args[i + 1]
        i += 2
    else:
        opts[args[i]] = True
        i += 1
image, cmd = args[i], args[i + 1:]
# harness 1.8.1 runs every command under `timeout -s KILL <seconds>` inside the container: the log keeps the
# whole line (run_shape checks the wrapper), the fake runs what it wraps
if cmd[:3] == ["timeout", "-s", "KILL"] and len(cmd) > 4:
    cmd = cmd[4:]
host_dir = opts["-v"].rsplit(":", 1)[0]
# the daemon answers but creates no container: nothing is written to --cidfile
if MODE == "lost_create":
    out("unable to do what was asked", 1)
if MODE == "no_create_125":
    out("docker: Error response from daemon: No such image: " + image, 125)
# The daemon may not open the directory it was asked to mount.  This is what Docker Desktop 4.102
# (engine 29.10.1) answered on the GPU machine on 2026-12-09 for a directory made by tempfile.mkdtemp
# in an elevated ssh session: exit code 125, no container.  Two lines of the answer are on record -
# docker's own, and the LAST one, the client's pointer to its help text, which is the line harness 1.7
# quoted as the cause.  The empty line between them is the client's usual layout, not a record.
ACCESS_DENIED = "docker: Error response from daemon: Access is denied.\n\nRun 'docker run --help' for more information"
if MODE == "mount_denied":
    out(ACCESS_DENIED, 125)
# A MODEL, not observed: the CLIENT could not write its --cidfile.  The words before the path are in the
# program file of client 29.4.3 ("failed to create the container ID file: %w"); the rest is made up.
if MODE == "cid_denied":
    out("docker: failed to create the container ID file: open " + str(opts.get("--cidfile")) + ": Access is denied.\n\n"
        "Run 'docker run --help' for more information", 125)
if MODE == "hang_not_created":
    time.sleep(600)
# from here on the "daemon" has created the container: as the real client does, write its id
if opts.get("--cidfile"):
    if os.path.exists(opts["--cidfile"]):
        out("docker: container ID file found, make sure the other container isn't running or delete " + opts["--cidfile"], 125)
    with open(opts["--cidfile"], "w") as f:
        f.write("fakecontainer%051d" % os.getpid())
# ... and remember it by name, next to the log (FakeDocker.created): what the harness concludes is checked against
# what happened. Written after the id when there is one, and also when the harness passed no --cidfile: the daemon
# creates the container either way (a harness that dropped --cidfile only for short limits would otherwise have its
# 2 s tries set aside as "never created" and pass through the 20 s try - the final check of 2026-12-12).
if os.environ.get("FAKE_DOCKER_LOG"):
    with open(os.environ["FAKE_DOCKER_LOG"] + ".created", "a", encoding="utf-8") as f:
        f.write(json.dumps(opts.get("--name")) + "\n")
if MODE == "daemon_error_on_run":
    out("docker: Error response from daemon: error while creating mount source path", 125)
# A MODEL, not observed: the same answer of the daemon AFTER it had created the container (a docker
# that looks at the mount only when it starts the container).
if MODE == "mount_denied_on_start":
    out(ACCESS_DENIED, 125)
# The container was created and could not be STARTED, and the daemon's text holds "no such file or
# directory" / "permission denied": `docker run` documents exit code 127 / 126 for that, not 125.
# The texts are MODELS in the shape of docker's messages (its own line first, then the client's
# line about the wait it gave up) - not observed here.
if MODE == "start_fails_127":
    out("docker: Error response from daemon: failed to create task for container: failed to create shim task: OCI runtime "
        "create failed: runc create failed: unable to start container process: error during container init: error mounting "
        "\"/run/desktop/mnt/host/c/t/agentic_x\" to rootfs at \"/repo\": no such file or directory: unknown.\n"
        "time=\"2026-12-07T10:00:00+00:00\" level=error msg=\"error waiting for container: context canceled\"", 127)
if MODE == "start_fails_126":
    out("docker: Error response from daemon: failed to create task for container: failed to create shim task: OCI runtime "
        "create failed: runc create failed: unable to start container process: exec: \"python\": permission denied: unknown.", 126)
if MODE == "dies_during_run" and not (len(cmd) > 1 and cmd[1] == "agentic_isolation_probe.py"):
    remember(gone=True)                         # nothing answers after this
    out("Ran 3 tests in 0.2s\nunexpected EOF", 1)
if MODE == "blip" and not (len(cmd) > 1 and cmd[1] == "agentic_isolation_probe.py"):
    out("error during connect: Post \"http://%2F%2F.%2Fpipe%2Fdocker_engine/v1.47/containers/x/wait\": EOF", 1)
if len(cmd) > 1 and cmd[1] == "agentic_isolation_probe.py":
    info = {"python": [3, 12, 7], "repo_writable": True, "root_writable": False, "tmp_writable": True,
            "interfaces": ["lo"], "memory_max": "2147483648", "pids_max": "64", "cpu_max": "200000 100000"}
    # what /proc/self/mountinfo says of "/" (harness 1.8.1): answered from the command line, like the three flags
    # below - read-only when --read-only was passed.  Mode user_rw_root: a root that is NOT read-only, seen by a
    # process that cannot write it anyway (--user); mode no_mountinfo: mountinfo could not be read
    info["root_ro"] = bool(opts.get("--read-only"))
    if MODE == "user_rw_root":
        info["root_ro"] = False
    if MODE == "no_mountinfo":
        info["root_ro"] = None
    # What a process would see of the three flags of 2026-12-08 is answered FROM THE COMMAND LINE the
    # fake received: a tmpfs without a size is half of a 16 GB machine, a container without
    # --security-opt no-new-privileges may gain privileges, one without --cap-drop ALL has docker's
    # default capabilities.  So a harness that stopped passing one of them is refused by its own probe.
    tmpfs = str(opts.get("--tmpfs", ""))
    size = tmpfs.partition(":size=")[2]
    info["tmp_bytes"] = int(size[:-1]) * 1024 * 1024 if size.endswith("m") and size[:-1].isdigit() else 8 * 1024 ** 3
    info["no_new_privs"] = "1" if opts.get("--security-opt") == "no-new-privileges" else "0"
    info["cap_bnd"] = "0000000000000000" if opts.get("--cap-drop") == "ALL" else "00000000a80425fb"
    if MODE == "tmp_big":
        info["tmp_bytes"] = 8 * 1024 ** 3
    if MODE == "privs":
        info["no_new_privs"] = "0"
    if MODE == "caps":
        info["cap_bnd"] = "00000000a80425fb"
    if MODE == "no_proc":
        info.update(tmp_bytes=None, no_new_privs=None, cap_bnd=None)
    if MODE == "net":
        info["interfaces"] = ["eth0", "lo"]
    if MODE == "rw_root":
        info["root_writable"] = True
        info["root_ro"] = False
    if MODE == "no_tmp":
        info["tmp_writable"] = False
    if MODE == "old_python":
        info["python"] = [3, 8, 10]
    if MODE == "mem":
        info["memory_max"] = "max"
    if MODE == "pids":
        info["pids_max"] = "max"
    if MODE == "cpu":
        info["cpu_max"] = "max 100000"
    if MODE == "no_cgroup":
        info.update(memory_max=None, pids_max=None, cpu_max=None)
    if MODE == "ro_repo":
        info["repo_writable"] = False
    else:
        with open(os.path.join(host_dir, "probe_was_here.txt"), "w") as f:
            f.write(cmd[4])
    if MODE == "probe_dies":
        out("python: can't open file 'agentic_isolation_probe.py'", 2)
    out(cmd[5] + " " + json.dumps(info))
if MODE in ("hang", "hang_gone", "hang_then_down", "hang_no_cgroup"):
    time.sleep(600)
env = {k: v for k, v in os.environ.items()
       if k.upper() in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATHEXT", "COMSPEC", "SYSTEMDRIVE", "PATH")}
for pair in env_pairs:
    k, _, v = pair.partition("=")
    env[k] = v
proc = subprocess.run([sys.executable if cmd[0] == "python" else cmd[0]] + cmd[1:], cwd=host_dir, env=env)
if MODE == "wait_failed":
    # the command ran to its end (its output is above); the client did not learn how it ended.  The
    # line is the docker client's wording for a failed wait as its source has it - a MODEL, not observed.
    out('time="2026-12-07T10:00:00+00:00" level=error msg="error waiting for container: unexpected EOF"', 125)
sys.exit(proc.returncode)
'''
LIMIT_FLAGS = ["--network", "none", "--read-only", "--tmpfs", "/tmp:size=256m", "--cap-drop", "ALL",
               "--security-opt", "no-new-privileges", "--memory", "2g", "--cpus", "2", "--pids-limit", "64"]


class FakeDocker:
    """The fake client in a directory of its own, with its log; mode() switches what it answers."""

    def __init__(self, parent):
        self.dir = os.path.join(parent, "fake_docker_bin")
        os.makedirs(self.dir)
        script = os.path.join(self.dir, "fake_docker.py")
        with open(script, "w", encoding="utf-8", newline="\n") as f:
            f.write(FAKE_DOCKER)
        if os.name == "nt":
            self.exe = os.path.join(self.dir, "docker.cmd")
            with open(self.exe, "w", encoding="ascii", newline="\r\n") as f:
                f.write('@echo off\n"%s" -B "%s" %%*\n' % (sys.executable, script))
        else:
            self.exe = os.path.join(self.dir, "docker")
            with open(self.exe, "w", encoding="utf-8", newline="\n") as f:
                f.write('#!/bin/sh\nexec "%s" -B "%s" "$@"\n' % (sys.executable, script))
            os.chmod(self.exe, 0o755)
        self.log = os.path.join(parent, "fake_docker.log")
        self.slow_mark = os.path.join(parent, "fake_docker.slow")
        self._saved = {k: os.environ.get(k) for k in ("FAKE_DOCKER_LOG", "FAKE_DOCKER_MODE", "FAKE_DOCKER_CPU_USEC",
                                                      "FAKE_DOCKER_SLOW_FIRST")}
        os.environ["FAKE_DOCKER_LOG"] = self.log
        os.environ["FAKE_DOCKER_SLOW_FIRST"] = self.slow_mark          # not armed until arm_slow()
        self.mode("ok")

    def forget(self):
        """Drop what the fake remembers across its invocations (its run counter, a dead daemon)."""
        if os.path.exists(self.log + ".state"):
            os.remove(self.log + ".state")

    def mode(self, name, cpu_usec=None):
        self.forget()
        os.environ["FAKE_DOCKER_MODE"] = name
        if cpu_usec is None:
            os.environ.pop("FAKE_DOCKER_CPU_USEC", None)
        else:
            os.environ["FAKE_DOCKER_CPU_USEC"] = str(cpu_usec)

    def calls(self, clear=False):
        """Every command line the fake has received, oldest first."""
        out = []
        if os.path.isfile(self.log):
            with open(self.log, encoding="utf-8") as f:
                out = [json.loads(ln) for ln in f if ln.strip()]
            if clear:
                os.remove(self.log)
        return out

    def created(self, clear=False):
        """The names of the containers the fake has CREATED (written their id to --cidfile), oldest first."""
        out = []
        if os.path.isfile(self.log + ".created"):
            with open(self.log + ".created", encoding="utf-8") as f:
                out = [json.loads(ln) for ln in f if ln.strip()]
            if clear:
                os.remove(self.log + ".created")
        return out

    def arm_slow(self):
        """The machine is loaded: the next `run` the fake receives waits longer than a 2 s limit before it starts."""
        with open(self.slow_mark, "w"):
            pass

    def disarm_slow(self):
        """Disarm.  -> whether a `run` took the slowness arm_slow() armed - for the record only: on a machine that is
        really loaded the harness may kill a client that has not even got as far as the marker, which is the same case."""
        if os.path.exists(self.slow_mark):
            os.remove(self.slow_mark)
            return False
        return True

    def env_path(self, mode="ok"):
        """An environment for a child program in which `docker` on PATH is the fake (which starts
        with nothing remembered)."""
        self.forget()
        return dict(os.environ, PATH=self.dir + os.pathsep + os.environ.get("PATH", ""), FAKE_DOCKER_MODE=mode,
                    FAKE_DOCKER_LOG=self.log)

    def restore(self):
        for k, v in self._saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def run_shape(entry):
    """A `docker run` line the fake received, taken apart: (problems, mounted host dir, image, command)."""
    problems = []
    if entry[:2] != ["run", "--rm"] or entry[2] != "--name" or entry[4] != "--cidfile" or entry[6:8] != ["--pull", "never"]:
        problems.append("does not begin with run --rm --name <name> --cidfile <file> --pull never")
    if entry[8:8 + len(LIMIT_FLAGS)] != LIMIT_FLAGS:
        problems.append("limits are %s" % entry[8:8 + len(LIMIT_FLAGS)])
    rest = entry[8 + len(LIMIT_FLAGS):]
    if rest[:1] == ["--user"]:
        rest = rest[2:]
    if rest[0] != "-v" or not rest[1].endswith(":/repo") or rest[2:4] != ["-w", "/repo"]:
        problems.append("mount / working directory are %s" % rest[:4])
    host = rest[1][:-len(":/repo")] if len(rest) > 1 else ""
    # the file the client writes the container's id to lies outside the mounted directory (nothing in the
    # container can reach it), in a directory of its own, and is gone again once the harness has read it
    cid, mounted = os.path.normcase(os.path.abspath(entry[5])), os.path.normcase(os.path.abspath(host or "."))
    if host and (cid == mounted or cid.startswith(mounted + os.sep)):
        problems.append("the --cidfile %s lies inside the mounted directory" % entry[5])
    if not os.path.basename(os.path.dirname(cid)).startswith("agentic_cid_") or os.path.exists(os.path.dirname(cid)):
        problems.append("the --cidfile %s is not in a directory of its own, or that directory was left behind" % entry[5])
    rest = rest[4:]
    envs = []
    while rest[:1] == ["-e"]:
        envs.append(rest[1])
        rest = rest[2:]
    if tuple(envs) != harness.CONTAINER_ENV:
        problems.append("environment is %s" % envs)
    # harness 1.8.1: the command runs under `timeout -s KILL <its limit + CONTAINER_KILL_GRACE_S>` (a whole number);
    # what is returned is the command it wraps
    if rest[1:4] != ["timeout", "-s", "KILL"] or not (len(rest) > 4 and rest[4].isdigit()
                                                     and int(rest[4]) > harness.CONTAINER_KILL_GRACE_S):
        problems.append("the command does not begin with timeout -s KILL <seconds>: %s" % rest[1:5])
    else:
        rest = rest[:1] + rest[5:]
    for bad in ("--privileged", "--mount", "--cap-add", "--volume", "--pid", "--ipc", "--device", "--net"):
        if bad in entry:                            # as a word of the command line
            problems.append("carries %s" % bad)
    if entry.count("-v") != 1 or entry.count("--network") != 1:
        problems.append("%d volumes, %d --network" % (entry.count("-v"), entry.count("--network")))
    if entry.count("--tmpfs") != 1 or entry.count("--cap-drop") != 1 or entry.count("--security-opt") != 1:
        problems.append("%d --tmpfs, %d --cap-drop, %d --security-opt" % (
            entry.count("--tmpfs"), entry.count("--cap-drop"), entry.count("--security-opt")))
    return problems, host, (rest[0] if rest else None), rest[1:]


OVERRUN_RETRY_S = 20    # the limit of the one more try when the container of a 2 s try was never created
LOADED_RETRY_S = 3      # part F4c: its first tries are slowed on purpose - the next try gets 3 s, and 20 s only if 3 s
                        # was not enough either (see check_overrun_loaded)
LASTED_SHARE = 0.9      # a try "lasted its limit" when each of its `docker run` clients was given and ran at least this
                        # share of it (overrun_try; a wait may end a clock tick early)


def overrun_try(fake, iso, call, what, limit=2, retries=(OVERRUN_RETRY_S,), retry=True, arm=False):
    """One call of part F4 whose command overruns a short limit, judged by what HAPPENED - not by what the harness said.

    On a loaded machine the fake client may not even have started when `limit` seconds end; the harness then rightly
    finds that docker had not created the container - no verdict, but not the branch the case is about.  Whether that
    happened is read from the fake: the harness removes every container whose command overran (`rm -f NAME`) and asks
    one it takes for created for its CPU time (`exec`) or its state (`inspect`); the fake lists the containers it did
    create (FakeDocker.created).  A container removed after the limit that the fake never created and the harness
    never asked about was never created.  A try is set aside only if that happened AND the try lasted its limit: its
    containers are removed by name (Isolation.sweep), the fake's log is emptied, and `call` runs once more with the
    next limit of `retries`; everything is asserted against the try that is kept.  So neither the harness's wording
    nor a quick end is a reason for another try: a container the fake DID create never is, whatever the harness made
    of it (a harness that takes it for "not created", or takes any other wrong branch, fails its check), and a harness
    that ends the docker client before the limit - before the fake could create anything - is judged on that try.
    "Lasted its limit" is measured on the docker clients themselves, not on the whole call (whose admin commands
    after the kill take longer on a loaded machine): while `call` runs, harness.run_process is watched, and every
    `docker run` client of the try must have been given at least LASTED_SHARE of the limit and have run that long.
    call(limit) -> anything; an IsolationError is caught and returned as `err`.  retry=False: one try only (the case
    whose outcome IS a container that was never created).  arm=True: the first `run` of the first try starts later
    than the limit (FakeDocker.arm_slow) - the loaded machine, on purpose.
    -> dict(result, err, calls and never (of the kept try: what the fake received, the containers never created),
            clients, lasted and took (of the kept try: (timeout given, seconds run) of each `docker run` client, whether
            each reached LASTED_SHARE of the limit, the seconds of the whole call),
            retried, first (the first try set aside: its error, the commands the fake received, its clients),
            aside and aside_calls (the containers of every try set aside, what removing them sent),
            slow (armed, for the record: whether the armed `run` got as far as its slowness))"""
    out = {"retried": False, "first": None, "aside": [], "aside_calls": [], "slow": None}
    fake.created(clear=True)
    limits = (limit,) + (tuple(retries) if retry else ())
    real_run_process = harness.run_process
    clients = []

    def watched(cmd, cwd, timeout, env=None):
        t = time.monotonic()
        try:
            return real_run_process(cmd, cwd, timeout, env=env)
        finally:
            if list(cmd[1:2]) == ["run"]:
                clients.append((timeout, round(time.monotonic() - t, 2)))
    for n, lim in enumerate(limits):
        before = len(iso.overran)
        del clients[:]
        if arm and n == 0:
            fake.arm_slow()
        t0 = time.monotonic()
        harness.run_process = watched
        try:
            result, err = call(lim), None
        except harness.IsolationError as e:
            result, err = None, str(e)
        finally:
            harness.run_process = real_run_process
        took = time.monotonic() - t0
        calls, made = fake.calls(clear=True), set(fake.created(clear=True))
        if arm and n == 0:
            out["slow"] = fake.disarm_slow()
        asked = {c[1] for c in calls if c[0] == "exec" and len(c) > 1} | {c[-1] for c in calls if c[0] == "inspect"}
        never = [c[-1] for c in calls if c[:2] == ["rm", "-f"] and c[-1] not in made and c[-1] not in asked]
        lasted = bool(clients) and all(given >= LASTED_SHARE * lim and ran >= LASTED_SHARE * lim for given, ran in clients)
        out.update(result=result, err=err, calls=calls, never=never, clients=list(clients), lasted=lasted,
                   took=round(took, 2))
        if n == len(limits) - 1 or not never or not lasted:
            return out
        # set the try aside: ITS containers are removed by name; those of earlier calls stay listed for their own check
        if out["first"] is None:
            out["first"] = {"err": err, "calls": [c[0] for c in calls], "clients": list(clients)}
        keep, iso.overran = iso.overran[:before], iso.overran[before:]
        out["aside"] += iso.sweep()
        iso.overran = keep
        out["aside_calls"] += fake.calls(clear=True)
        fake.created(clear=True)
        out["retried"] = True
        if not (arm and n == 0):
            note("(%s: the container of the %g s try was never created - a loaded machine; tried once more with %g s)"
                 % (what, lim, limits[n + 1]))
    return out


def kept_right(t, arm):
    """What every overrun check holds of overrun_try's result besides its own branch: the try that is kept lasted its
    limit (the command hangs; a harness that ended the docker client early took a wrong branch), and - armed, part
    F4c - the slowed first try was set aside: its containers never created, removed by name, a later try kept.  Not
    armed, nothing more: a loaded machine may or may not have caused a try to be set aside."""
    return bool(t["lasted"]) and (not arm or bool(t["retried"] and t["aside"]
                                                  and t["aside_calls"] == [["rm", "-f", n] for n in t["aside"]]))


def check_overrun_run(fake, work, t1, arm=False, retries=(OVERRUN_RETRY_S,), tag=""):
    """Part F4 (armed: F4c): the wall clock ends a command - one iso.run, run_tests in its two cases, and the sweep at the
    end of a batch.  Each call goes through overrun_try.  -> the Isolation object (F4 goes on with it)."""
    fake.mode("ok")
    iso = harness.Isolation("docker", image="img:test", docker=fake.exe).preflight()
    fake.calls(clear=True)
    fake.mode("hang", cpu_usec=150000)
    one = overrun_try(fake, iso, lambda limit: iso.run(["{python}", "-B", "show.py"], work, limit), tag + "iso.run",
                      arm=arm, retries=retries)
    res, seen = one["result"] or {}, one["calls"]
    name = seen[0][3] if seen and seen[0][:3] == ["run", "--rm", "--name"] else None
    check(one["err"] is None and res.get("timed_out") and res.get("cpu_s") == 0.15 and name and name.startswith("agentic_")
          and len(seen) == 3 and seen[1] == ["exec", name, "cat", "/sys/fs/cgroup/cpu.stat", "/sys/fs/cgroup/cpuacct/cpuacct.usage"]
          and seen[2] == ["rm", "-f", name] and kept_right(one, arm),
          tag + "docker: when the wall clock ends a command the docker client is killed, the CONTAINER is asked for the CPU "
          "time it used (its cgroup) and is then removed by name - killing the client alone would leave it running",
          (one["err"], res.get("timed_out"), res.get("cpu_s"), [c[:3] for c in seen], one["clients"], one["first"]))
    quick = copy.deepcopy(t1)
    ws = harness.Workspace(quick["files"])

    def visible(limit):
        quick["visible_timeout_s"] = limit
        return harness.run_visible_tests(quick, ws, isolation=iso)
    try:
        starved = overrun_try(fake, iso, visible, tag + "run_tests after 0.15 CPU seconds", arm=arm, retries=retries)
        fake.mode("hang", cpu_usec=5000000)
        worked = overrun_try(fake, iso, visible, tag + "run_tests after 5 CPU seconds", arm=arm, retries=retries)
    finally:
        ws.cleanup()
    text, res = starved["result"] or ("", {})
    text2, res2 = worked["result"] or ("", {})
    starved_seen, worked_seen = [c[0] for c in starved["calls"]], [c[0] for c in worked["calls"]]
    check(text.startswith("TIMEOUT") and res.get("retried") is True and starved_seen == ["run", "exec", "rm"] * 2
          and text2.startswith("TIMEOUT") and not res2.get("retried") and res2.get("cpu_s") == 5.0
          and worked_seen == ["run", "exec", "rm"] and kept_right(starved, arm) and kept_right(worked, arm),
          tag + "docker: a run_tests timeout after 0.15 CPU seconds in the container is tried once more (a start that never "
          "got going), one after 5 CPU seconds is not (the tests really hang)",
          (starved["err"], worked["err"], res.get("retried"), res2.get("retried"), res2.get("cpu_s"), starved_seen,
           worked_seen, starved["clients"], starved["first"], worked["clients"], worked["first"]))
    overran = list(iso.overran)
    kept = [c[-1] for t in (one, starved, worked) for c in t["calls"] if c[:2] == ["rm", "-f"]]
    swept = iso.sweep()
    again = fake.calls(clear=True)
    check(len(overran) == 4 and overran == kept and swept == overran and again == [["rm", "-f", n] for n in overran]
          and iso.overran == [],
          tag + "docker: when a batch ends, every container whose command overran is removed by name once more (one that "
          "the daemon was still creating when its client was killed would otherwise be left running)", (overran, kept, again))
    return iso


def check_overrun_waits(fake, iso, work, t1, sol1, arm=False, retries=(OVERRUN_RETRY_S,), tag=""):
    """Part F4b (armed: F4c): the wall clock ends a command - a verdict only if the daemon says the container is (still)
    running; and a hidden battery whose container was not running at its limit.  Each call goes through overrun_try."""
    fake.mode("ok")
    fake.calls(clear=True)
    waits = [("hang_not_created", "docker had not created the container yet", ["run", "rm", "version"], None),
             ("hang_gone", "the daemon said that the container was not running", ["run", "exec", "inspect", "rm", "version"], None),
             ("hang_then_down", "the docker daemon stopped answering while a command was running in a container",
              ["run", "exec", "inspect", "rm", "version"], None),
             ("hang_no_cgroup", None, ["run", "exec", "inspect", "rm"], "a result: timed out, CPU time not readable"),
             ("hang", None, ["run", "exec", "rm"], "a result: timed out, CPU time read")]
    for mode, fragment, calls, result in waits:
        fake.mode(mode)
        t = overrun_try(fake, iso, lambda limit: iso.run(["{python}", "-B", "show.py"], work, limit),
                        "%sdocker overrun [%s]" % (tag, mode), retry=mode != "hang_not_created", arm=arm, retries=retries)
        err, res, seen = t["err"], t["result"], [c[0] for c in t["calls"]]
        if mode == "hang_not_created":
            # the container that was never created IS this case: the try is kept as it came - with the fake's `run` in
            # the log, or without it (a fake the machine had not started within the limit never wrote it; armed, the
            # fake never gets as far as writing it, whether the arm or the machine held it back).  It must still have
            # lasted its limit: a harness that ended the client early would produce the same log.
            right = (seen in (calls, calls[1:]) and len(t["never"]) == 1 and not t["retried"] and kept_right(t, False)
                     and (not arm or seen == calls[1:]))
        else:
            right = seen == calls and kept_right(t, arm)
        if fragment:
            check(err is not None and err.startswith("isolation failure: ") and fragment in err and right,
                  tag + "docker overrun [%s]: the wall clock ended the command and the daemon does not say that the "
                  "container was running - IsolationError (a container start slower than the limit, or a lost daemon), not "
                  "'too slow' (harness 1.4: a timeout verdict with an unknown CPU time)" % mode,
                  (err, seen, t["never"], t["clients"], t["first"]))
        else:
            check(err is None and res["timed_out"] and (res["cpu_s"] is None) == (mode == "hang_no_cgroup") and right,
                  tag + "docker overrun [%s]: a container that IS running when its limit ends is code that takes too long - %s"
                  % (mode, result), (err, res, seen, t["clients"], t["first"]))
    slow = copy.deepcopy(t1)
    fake.mode("hang_gone")

    def hidden(limit):
        slow["hidden"]["timeout_s"] = limit
        return harness.run_hidden(slow, sol1, isolation=iso)
    t = overrun_try(fake, iso, hidden, tag + "docker overrun of a hidden battery", arm=arm, retries=retries)
    check(t["err"] is not None and "was not running" in t["err"]
          and [c[0] for c in t["calls"]] == ["run", "exec", "inspect", "rm", "version"] and kept_right(t, arm),
          tag + "docker overrun: a hidden battery whose container was not running at the limit is no verdict (harness 1.4: "
          "'killed after 2 s of wall clock (? CPU seconds used ...): too slow' - a FAIL of the reference answer)",
          (t["err"], t["result"] and t["result"]["reason"], [c[0] for c in t["calls"]], t["clients"], t["first"]))
    iso.sweep()
    fake.calls(clear=True)
    fake.mode("ok")


def check_overrun_loaded(fake, work, t1, sol1):
    """Part F4c: the overrun checks of F4 and F4b once more on a loaded machine, made on purpose: before each call the
    fake is armed (FakeDocker.arm_slow), so the first `run` it receives starts after the 2 s limit - before it has even
    logged its command line.  Each case must still come out on its own branch, through the one more try of
    overrun_try: the slowed try is set aside, its container removed by name, and a later try is the one asserted.
    hang_not_created keeps its slowed try (a container never created is that case) - without `run` in the log.
    What is held is what the harness did with a client that had not created its container, not whether the fake got
    as far as the arm: on a machine that is really loaded the harness may kill the client before it has even read its
    marker (FakeDocker.disarm_slow says which, for the record) - the same case, judged the same way.
    The next try gets LOADED_RETRY_S, and OVERRUN_RETRY_S only if that was not enough either: the commands of these
    cases hang, so each kept try lasts its whole limit, and F4c runs on every run (--quick too).  3 s is one and a
    half times the 2 s limit, and a fake on an idle machine creates its container well within one second; on a busy
    one the ladder goes on to 20 s, which costs time, not correctness."""
    section("F4c docker: the same overruns on a loaded machine - the fake's first `run` of each call starts after the 2 s "
            "limit (FAKE_DOCKER_SLOW_FIRST)")
    ladder = (LOADED_RETRY_S, OVERRUN_RETRY_S)
    check_overrun_run(fake, work, t1, arm=True, retries=ladder, tag="loaded machine: ")
    fake.mode("ok")
    iso = harness.Isolation("docker", image="img:loaded", docker=fake.exe).preflight()
    check_overrun_waits(fake, iso, work, t1, sol1, arm=True, retries=ladder, tag="loaded machine: ")


def check_isolation(doc, index, tests_file):
    tests = doc["tests"]
    ref_dir = harness.ref_path(tests_file)
    t1 = tests[0]
    sol1 = ms.load_ref(ref_dir, t1["id"])
    lab = Lab()
    tmp = tempfile.mkdtemp(prefix="agentic_selftest_iso_")
    fake = None
    try:
        section("F1 no isolation chosen = nothing is run")
        lab.mock.add("ref", ms.by_task(tests, {t["id"]: ms.edit_script(ms.load_ref(ref_dir, t["id"])) for t in tests}))
        out = os.path.join(tmp, "res.jsonl")

        def cli(*extra, env=None, out_file=None):
            return subprocess.run([sys.executable, os.path.join(HERE, "harness.py"), "--tests", tests_file, "--base-url",
                                   lab.mock.base_url, "--model", "ref", "--samples", "1", "--only", t1["id"], "--wall", "120",
                                   "--out", out_file or out] + list(extra),
                                  capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)

        def untouched():
            return not os.path.exists(out) and not os.path.exists(out + ".errors.jsonl") and not lab.mock.requests_for("ref")
        p = cli()
        check(p.returncode == 2 and "REFUSED: no isolation mode was given" in p.stderr and "--isolation docker" in p.stderr
              and "--accept-no-isolation" in p.stderr and "Nothing was run." in p.stderr and untouched(),
              "CLI: harness.py without --isolation refuses - exit code 2, the two ways to start are named, no request "
              "reaches the model, no file is written (old: it started and ran model-written code as this account)",
              (p.returncode, p.stderr[-300:], untouched()))
        p = cli("--isolation", "none")
        p2 = cli("--isolation", "none", "--accept-no-isolation", "   ")
        check(p.returncode == 2 and p2.returncode == 2 and "needs --accept-no-isolation" in p.stderr
              and "needs --accept-no-isolation" in p2.stderr and untouched(),
              "CLI: --isolation none without the acceptance text (or with a blank one) refuses", (p.returncode, p2.returncode, p.stderr[-200:]))
        p = cli("--isolation", "docker", "--accept-no-isolation", "we accept")
        check(p.returncode == 2 and "belongs to --isolation none" in p.stderr and untouched(),
              "CLI: --isolation docker together with an acceptance text refuses (a row cannot say both)", p.stderr[-200:])
        p = cli("--isolation", "wsl")
        check(p.returncode == 2 and "invalid choice" in p.stderr and untouched(),
              "CLI: there is no --isolation wsl (not offered: 'inside WSL' is no isolation by itself)", p.stderr[-200:])
        said = "Rina L., 2026-12-06: mock agent only; the box is offline & holds nothing else (ticket #41)"
        p = cli("--isolation", "none", "--accept-no-isolation", said, "--meta", "isolation=docker",
                "--meta", "isolation_accepted_by=nobody", "--meta", "unfinished=cap")
        check(p.returncode == 2 and "REFUSED: --meta may not set isolation, isolation_accepted_by, unfinished." in p.stderr
              and "Nothing was run." in p.stderr and untouched(),
              "CLI: --meta isolation=... / isolation_accepted_by=... / unfinished=... is refused - exit code 2, no request, "
              "no file (harness 1.4 started the run and wrote its own values over them)", (p.returncode, p.stderr[-300:]))
        # the question bench_v2.ps1 puts before it touches the stand: the command line of the run with --samples 0
        p0 = cli("--isolation", "none", "--accept-no-isolation", said, "--meta", "host=box-7", "--samples", "0")
        p0bad = cli("--isolation", "none", "--accept-no-isolation", said, "--meta", "ended_by=final_answer", "--samples", "0")
        check(p0.returncode == 0 and untouched() and ("isolation: none - accepted by: " + said) in p0.stdout
              and p0bad.returncode == 2 and "REFUSED: --meta may not set ended_by." in p0bad.stderr and untouched(),
              "CLI: asked with --samples 0 (as bench_v2.ps1 asks before the stand is touched), a command line the harness "
              "accepts ends with exit code 0 and one it refuses with 2 - nothing is run or written either way",
              (p0.returncode, p0bad.returncode, p0.stderr[-200:], p0bad.stderr[-200:]))
        p = cli("--isolation", "none", "--accept-no-isolation", said, "--meta", "host=box-7")
        rows = checker.load_rows(out) if os.path.exists(out) else []
        check(p.returncode == 0 and len(rows) == 1 and rows[0]["passed"] and rows[0]["meta"]["isolation"] == "none"
              and rows[0]["meta"]["isolation_accepted_by"] == said and rows[0]["meta"]["unfinished"] is None
              and rows[0]["meta"].get("host") == "box-7" and ("isolation: none - accepted by: " + said) in p.stdout,
              "CLI: with --isolation none and the acceptance text the run starts, and the text is in the row verbatim "
              "(meta.isolation_accepted_by), next to what --meta described of the stand (meta.host)",
              (p.returncode, rows[0]["meta"].get("isolation_accepted_by") if rows else None, p.stderr[-300:]))
        seen_meta(rows, handed_over=("host",))
        # the library: nothing that executes a run's files works without an isolation
        row_ok = rows[0] if rows else None
        harness.set_isolation(None)
        try:
            n_before = len(lab.mock.requests)
            raised = []
            for what, call in (
                    ("run_agent", lambda: harness.run_agent(t1, harness.Config(base_url=lab.mock.base_url, model="ref"))),
                    ("run_hidden", lambda: harness.run_hidden(t1, sol1)),
                    ("run_visible_tests", lambda: visible_state(t1, {})),
                    ("checker.grade_files", lambda: checker.grade_files(t1, sol1)),
                    ("checker.grade_one (replay)", lambda: checker.grade_one(t1, "", row_ok)),
                    ("checker.score (replay)", lambda: checker.score(tests, [dict(row_ok, sample=7)]))):
                try:
                    call()
                    raised.append((what, None))
                except harness.IsolationRequired:
                    raised.append((what, "IsolationRequired"))
                except Exception as e:                                # anything else is a failure of this check
                    raised.append((what, type(e).__name__))
            check(all(r == "IsolationRequired" for _, r in raised) and len(lab.mock.requests) == n_before,
                  "library: run_agent, run_hidden, run_visible_tests, checker.grade_files / grade_one / score raise "
                  "IsolationRequired when no isolation was set or passed - and run_agent before any request is sent", raised)
            g = checker.grade_one(t1, "", row_ok, replay=False)
            check(g[0] and "not replayed" in g[1], "library: replay=False executes nothing and needs no isolation", g[1])
            g = checker.grade_one(t1, "", row_ok, isolation=SELFTEST_ISOLATION)
            check(g[0] and "hidden battery" in g[1], "library: an isolation passed explicitly is enough", g[1])
        finally:
            harness.set_isolation(SELFTEST_ISOLATION)
        chk = [sys.executable, os.path.join(HERE, "checker.py"), tests_file, out]
        p = subprocess.run(chk, capture_output=True, text=True, encoding="utf-8", errors="replace")
        pt = subprocess.run(chk + ["--trust"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        pn = subprocess.run(chk + ["--isolation", "none"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        check(p.returncode == 2 and "REFUSED" in p.stderr and "--trust" in p.stderr and "| ref |" not in p.stdout
              and pn.returncode == 2 and "needs --accept-no-isolation" in pn.stderr,
              "CLI: checker.py without --isolation (and without --trust) refuses - its replay executes files a model wrote "
              "(old: it replayed them on the grading host without asking)", (p.returncode, p.stderr[-200:], pn.returncode))
        check(pt.returncode == 0 and "| ref | 1/1 |" in pt.stdout and "recorded verdicts, nothing executed" in pt.stdout
              and "NOTE: rows generated WITHOUT a container (meta.isolation none), accepted by: " + said in pt.stdout,
              "CLI: checker.py --trust scores the recorded verdicts without executing anything, and names rows that were "
              "generated without a container together with who accepted that", pt.stdout[-500:] + pt.stderr[-200:])
        try:
            harness.Isolation("vm")
            bad_mode = False
        except harness.IsolationError:
            bad_mode = True
        check(bad_mode and harness.ISOLATION_MODES == ("docker", "none"), "library: the modes are docker and none")

        section("F1b what --meta may set: descriptions of the stand - never the harness's own record of a run")
        # Review of harness 1.4: --meta was applied on top of the harness's own fields BEFORE the verdict was
        # computed, so --meta ended_by=final_answer (with done_reason=stop / max_tokens=999999 where needed) turned
        # each of the four kinds of cut run from FAIL into PASS, in the row and for checker.py.
        fix = ms.edit_script(sol1, run_tests=False)[:-1]          # list, read the spec, write the reference files
        cuts = [("cap", "token_budget", fix + [{"content": "All fixed, as the specification", "finish_reason": "length", "tokens": 40000}], {}),
                ("length", "length_cut", fix + [{"content": "All fixed, as the specification", "finish_reason": "length", "tokens": 50}], {}),
                ("aborted", "engine_abort", fix + [{"content": "All fixed, as the specification sa", "abort": True}], {}),
                ("wall_clock", "wall_clock_cut", fix + [{"content": "late", "sleep": 20}], {"wall_s": 8})]
        override = {"ended_by": "final_answer", "done_reason": "stop", "max_tokens": "999999", "num_predict": "999999"}
        override_args = [x for k, v in override.items() for x in ("--meta", "%s=%s" % (k, v))]
        out_m = os.path.join(tmp, "meta.jsonl")
        refused_cli = []
        for kind, ended, script, kw in cuts:
            lab.mock.add("cut-" + kind, script)
            p = subprocess.run([sys.executable, os.path.join(HERE, "harness.py"), "--tests", tests_file, "--base-url", lab.mock.base_url,
                                "--model", "cut-" + kind, "--samples", "1", "--only", t1["id"], "--wall", str(kw.get("wall_s", 120)),
                                "--out", out_m] + ISO_ARGS + override_args,
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            refused_cli.append((kind, p.returncode, "REFUSED: --meta may not set done_reason, ended_by, max_tokens, num_predict." in p.stderr,
                                len(lab.mock.requests_for("cut-" + kind)), os.path.exists(out_m) or os.path.exists(out_m + ".errors.jsonl")))
        check(all(rc == 2 and said_so and not n_req and not wrote for _, rc, said_so, n_req, wrote in refused_cli),
              "--meta: a run whose last generation is cut (token budget / engine 'length' / engine abort / wall clock), started "
              "with --meta ended_by=final_answer --meta done_reason=stop --meta max_tokens=999999 --meta num_predict=999999, is "
              "REFUSED before a request is sent - exit code 2, no file (harness 1.4: each of the four ran and PASSED)", refused_cli)
        n_before = len(lab.mock.requests)
        try:
            lab.run(t1, cuts[2][2], extra_meta=dict(override))
            refused_lib = None
        except harness.MetaRefused as e:
            refused_lib = str(e)
        try:
            lab.run(t1, cuts[2][2], extra_meta={"sampling": "protocol"})       # harness.Config sends no sampler field: arm "vendor"
            wrong_arm = None
        except harness.MetaRefused as e:
            wrong_arm = str(e)
        check(refused_lib is not None and "may not set done_reason, ended_by, max_tokens, num_predict" in refused_lib
              and wrong_arm is not None and "names the sampling arm 'protocol'" in wrong_arm and len(lab.mock.requests) == n_before,
              "--meta: the library does the same - run_agent with Config(extra_meta=...) naming such a field, or a sampling word "
              "of another arm than the requests belong to, raises MetaRefused before a request is sent", (refused_lib, wrong_arm))
        # ... and should that refusal ever be skipped, the row is still built from the harness's own record and its
        # verdict computed before anything handed over is merged: switch the refusal off and run the four cut runs.
        real_refused = harness.refused_meta_keys
        harness.refused_meta_keys = lambda extra: []
        still = []
        try:
            for kind, ended, script, kw in cuts:
                row, tr, reqs = lab.run(t1, script, extra_meta=dict(override), **kw)
                m = row["meta"]
                g, g_trust = checker.grade_one(t1, row["response"], row), checker.grade_one(t1, row["response"], row, replay=False)
                still.append((kind, row["passed"], m["ended_by"], m["unfinished"], m["max_tokens"], m["done_reason"],
                              m["hidden"]["passed"], g[0], g_trust[0], g[1][:40]))
        finally:
            harness.refused_meta_keys = real_refused
        check(all(not passed and e == ended and u == kind and mt == t1["budget_tokens"] and dr != "stop" and files_ok
                  and not g0 and not gt and why.startswith("unfinished generation")
                  for (kind, ended, _, _), (_, passed, e, u, mt, dr, files_ok, g0, gt, why) in zip(cuts, still)),
              "--meta: with the refusal switched off, each of the four cut runs (whose files pass the hidden battery) is still "
              "a FAIL in the row and in checker.grade_one, replayed or not - meta.ended_by, done_reason and max_tokens are the "
              "harness's own, and the verdict was computed before the hand-over was merged (harness 1.4: PASS)", still)
        own_or_read = ("ended_by done_reason unfinished max_tokens num_predict n_predict tool_calls max_tool_calls hidden final_files "
                       "deleted_files final_files_truncated instance instance_set seed harness suite benchmark protocol_version "
                       "isolation isolation_accepted_by isolation_image isolation_anything_else retrunc transcript num_ctx "
                       "answer_field fallback_thinking samples python ts turns calls test_runs").split()
        not_refused = [k for k in own_or_read if harness.refused_meta_keys({k: "x"}) != [k]]
        near = harness.refused_meta_keys({" ended_by": 1, "Ended_By": 2, "ENDED_BY ": 3, "Sampling": 4, "host": 5})
        check(not not_refused and near == sorted([" ended_by", "Ended_By", "ENDED_BY ", "Sampling"])
              and harness.refused_meta_keys({k: "x" for k in harness.META_OVERRIDABLE}) == []
              and set(harness.META_OVERRIDABLE) == {"sampling", "temp", "top_p", "top_k"},
              "--meta: every field the harness writes itself, every isolation* key and every field a grader reads (%d names "
              "tried) is refused, also when it differs by case or blanks; the four the wrapper replaces - sampling, temp, "
              "top_p, top_k - are not" % len(own_or_read), (not_refused, near))
        # what bench_v2.ps1 hands over: the label, "not sent" for the fields that were not sent, sampler_* and the stand
        lab.mock.add("described", ms.edit_script(sol1, run_tests=False))
        handed = {"sampling": "vendor_declared", "sampling_label": "vendor_declared", "temp": "not sent", "top_p": "not sent",
                  "top_k": "not sent", "sampler_temperature": "0.7", "sampler_temperature_source": "package", "engine": "ollama",
                  "host": "gpu-host", "runner_set": "v2", "server_ctx": "65536", "ctx_warning": "none"}
        p = subprocess.run([sys.executable, os.path.join(HERE, "harness.py"), "--tests", tests_file, "--base-url", lab.mock.base_url,
                            "--model", "described", "--samples", "1", "--only", t1["id"], "--wall", "120", "--out", out_m,
                            "--sampling", "vendor"] + ISO_ARGS + [x for k, v in handed.items() for x in ("--meta", "%s=%s" % (k, v))],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        rows_m = checker.load_rows(out_m) if os.path.exists(out_m) else []
        mm = rows_m[0]["meta"] if rows_m else {}
        check(p.returncode == 0 and len(rows_m) == 1 and rows_m[0]["passed"] and all(mm.get(k) == v for k, v in handed.items())
              and mm["ended_by"] == "final_answer" and mm["isolation"] == "none" and mm["num_ctx"] == t1["num_ctx"],
              "--meta: what the wrapper hands over is in the row - the label as meta.sampling, 'not sent' in temp / top_p / "
              "top_k, sampler_*, engine, host ... - next to the harness's own fields, untouched",
              (p.returncode, {k: mm.get(k) for k in handed}, p.stderr[-300:]))
        seen_meta(rows_m, handed_over=handed)
        # the names bench_v2.ps1 hands over today, read from its source when it lies next to the suite
        wrapper_keys, wrapper_files = set(), []
        for path in (os.path.join(BENCH, "bench_v2.ps1"), os.path.join(BENCH, "_staging_runners_v2", "bench_v2.ps1")):
            if os.path.isfile(path):
                with open(path, encoding="utf-8-sig", errors="replace") as f:
                    text = f.read()
                wrapper_files.append(path)
                wrapper_keys.update(re.findall(r'\$(?:pairs|cp)\["(\w+)"\]', text))
                for literal in re.findall(r'\$pairs = \[ordered\]@\{([^\n]*)', text):
                    wrapper_keys.update(re.findall(r'(?:^|;)\s*(\w+)\s*=', literal))
                for listed in re.findall(r'foreach \(\$k in @\(([^)]*)\)\) \{[^\n]*\$pairs\[\$k\]', text):
                    wrapper_keys.update(re.findall(r'"(\w+)"', listed))
        if not wrapper_keys:
            note("(bench_v2.ps1 is not next to the suite: the --meta names it hands over were not read from it)")
        else:
            refused = harness.refused_meta_keys({k: "x" for k in wrapper_keys})
            check(not refused and {"engine", "host", "sampling_label"} <= wrapper_keys,
                  "--meta: none of the %d names bench_v2.ps1 hands over today is refused (read from %s)"
                  % (len(wrapper_keys), " and ".join(wrapper_files)), (refused, sorted(wrapper_keys)))

        section("F2 --isolation docker against a fake docker client (no real container is started here)")
        fake = FakeDocker(tmp)
        iso = harness.Isolation("docker", image="img:test", docker=fake.exe)
        host = os.path.join(tmp, "some repo")
        os.makedirs(host)
        cid_at = os.path.join(tmp, "elsewhere", "cid")
        want = [fake.exe, "run", "--rm", "--name", "agentic_abc", "--cidfile", cid_at, "--pull", "never"] + LIMIT_FLAGS
        if os.name != "nt":
            want += ["--user", "%d:%d" % (os.getuid(), os.getgid())]
        want += ["-v", host + ":/repo", "-w", "/repo", "-e", "PYTHONIOENCODING=utf-8", "-e", "PYTHONUTF8=1",
                 "-e", "PYTHONDONTWRITEBYTECODE=1", "-e", "PYTHONHASHSEED=0", "-e", "HOME=/tmp", "img:test",
                 "python", "-B", "x.py"]
        got = iso.docker_run_cmd(host, ["python", "-B", "x.py"], "agentic_abc", cid_at)
        check(got == want and tuple(LIMIT_FLAGS) == harness.DOCKER_LIMITS,
              "docker: the command line of a container is exactly: run --rm --name N --cidfile F --pull never --network none "
              "--read-only --tmpfs /tmp:size=256m --cap-drop ALL --security-opt no-new-privileges --memory 2g --cpus 2 "
              "--pids-limit 64 -v <directory>:/repo -w /repo -e ... <image> <command>", got)
        version = re.match(r"^agentic-harness/(\d+)\.(\d+)(?:\.\d+)?$", harness.HARNESS_VERSION)
        check(harness.TMPFS_SIZE_MB == 256 and harness.TMPFS_MOUNT == "/tmp:size=256m"
              and version is not None and (int(version.group(1)), int(version.group(2))) >= (1, 7)
              and all(flag in harness.NO_ISOLATION_GIVEN for flag in ("--cap-drop ALL", "--security-opt no-new-privileges",
                                                                      "--tmpfs /tmp:size=256m")),
              "docker: the tmpfs is 256 MB, the three flags of 2026-12-08 are in the text the harness prints when no isolation "
              "is given, and the harness that passes them calls itself 1.7 or later (the version itself is held in F6)",
              harness.HARNESS_VERSION)
        bad_images = []
        for image in ("--privileged", "-v", "img name", "img;x", "$(id)"):
            try:
                harness.Isolation("docker", image=image, docker=fake.exe)
                bad_images.append(image)
            except harness.IsolationError as e:
                if "is not an image name" not in str(e) or not str(e).startswith("REFUSED"):
                    bad_images.append((image, str(e)[:80]))
        good_images = [i for i in ("python:3.12-slim", "localhost:5000/team/py:3.12", "ghcr.io/Org/img_x@sha256:0123abcd")
                       if harness.Isolation("docker", image=i, docker=fake.exe).image == i]
        check(not bad_images and len(good_images) == 3,
              "docker: an --docker-image value that does not look like an image name is refused - above all one that begins "
              "with '-', which docker would read as an option of its own (harness 1.4 passed --docker-image=--privileged on)",
              (bad_images, good_images))
        iso.preflight()
        pre = fake.calls(clear=True)
        check([c[0] for c in pre] == ["version", "image", "run"] and pre[1][:2] == ["image", "inspect"] and pre[1][-1] == "img:test"
              and not run_shape(pre[2])[0] and run_shape(pre[2])[3][:2] == ["python", "agentic_isolation_probe.py"]
              and run_shape(pre[2])[3][2:4] == ["/", "/tmp"] and not any(c[0] == "pull" for c in pre),
              "docker: before the first run the harness asks the daemon for its version, inspects the image (never pulls) and "
              "starts ONE probe container with the same flags as every later one", [c[:2] for c in pre] + run_shape(pre[2])[0])
        check(iso.checked and iso.image_id == "sha256:fake0123456789" and iso.python_version == "3.12.7" and not iso.unverified
              and iso.verified == ["the mounted working copy is writable", "read-only root file system", "tmpfs /tmp",
                                   "/tmp limited to 256 MB", "no new privileges", "no capabilities",
                                   "no network", "memory limit 2g", "at most 64 processes", "2 CPUs"],
              "docker: the probe's answers are judged - mount, read-only root, tmpfs and its size, no new privileges, no "
              "capabilities, no network, memory, processes, CPUs - and the image id and its Python version are kept for the "
              "rows", (iso.verified, iso.unverified, iso.image_id))
        # the probe container is started by the same function as every later container, so it carries the same
        # flags; the fake answers the probe from the flags it was given - a harness without one of the three is refused
        saved_limits = harness.DOCKER_LIMITS
        dropped = {}
        try:
            for flag, fragment in (("--cap-drop", "--cap-drop ALL is not in force"),
                                   ("--security-opt", "--security-opt no-new-privileges is not in force"),
                                   ("size", "--tmpfs /tmp:size=256m is not in force")):
                limits = list(saved_limits)
                if flag == "size":
                    limits[limits.index("--tmpfs") + 1] = "/tmp"
                else:
                    del limits[limits.index(flag):limits.index(flag) + 2]
                harness.DOCKER_LIMITS = tuple(limits)
                try:
                    harness.Isolation("docker", image="img:test", docker=fake.exe).preflight()
                    dropped[flag] = "accepted"
                except harness.IsolationError as e:
                    dropped[flag] = "refused" if fragment in str(e) and str(e).startswith("REFUSED") else str(e)[:200]
        finally:
            harness.DOCKER_LIMITS = saved_limits
        fake.calls(clear=True)
        check(set(dropped.values()) == {"refused"} and len(dropped) == 3,
              "docker: a harness whose command line lacks --cap-drop ALL, --security-opt no-new-privileges or the size of the "
              "tmpfs is refused by its own probe (the fake client answers the probe from the flags it received)", dropped)
        v = harness.run_hidden(t1, sol1, isolation=iso)
        v0 = harness.run_hidden(t1, {}, isolation=iso)
        seen = fake.calls(clear=True)
        runs = [c for c in seen if c[0] == "run"]
        shapes = [run_shape(c) for c in runs]
        check(v["passed"] and not v0["passed"] and len(runs) == 2
              and not any(s[0] for s in shapes) and all(s[2] == "img:test" for s in shapes)
              and all(os.path.basename(s[1]).startswith("agentic_acc_") for s in shapes)
              and all(s[3][:3] == ["python", "-B", "_acceptance/run_acceptance.py"] and len(s[3]) == 5 for s in shapes),
              "docker: the hidden battery runs as one container per execution - `python -B _acceptance/run_acceptance.py "
              "<nonce> <cpu>` in the fresh acceptance directory, mounted as the only volume - and its verdict is read as usual",
              (v["reason"], v0["reason"], [s[0] for s in shapes], [c[-4:] for c in runs]))
        check([c[0] for c in seen] == ["run", "run", "version"] and seen[2] == ["version", "--format", "{{.Server.Version}}"]
              and "hidden battery" in v0["reason"] and "/" in v0["reason"],
              "docker: after a command that came back with a non-zero exit code (the battery of the untouched repository "
              "fails) the daemon is asked for its version - it answers, so the exit code is the command's own; after a "
              "command that ended with 0 nothing is asked", ([c[:1] for c in seen], v0["reason"]))
        row, tr, reqs = lab.run(t1, ms.edit_script(sol1), isolation=iso)
        runs = fake.calls(clear=True)
        shapes = [run_shape(c) for c in runs]
        m = row["meta"]
        check(row["passed"] and len(runs) == 2 and not any(s[0] for s in shapes)
              and shapes[0][3] == ["python", "-B", "-m", "unittest", "discover", "-s", "tests", "-t", "."]
              and os.path.basename(shapes[0][1]).startswith("agentic_") and not os.path.basename(shapes[0][1]).startswith("agentic_acc_")
              and shapes[1][3][:3] == ["python", "-B", "_acceptance/run_acceptance.py"],
              "docker: in a full run every run_tests call is a container on the working copy and the hidden battery a "
              "container on its own directory; the three file tools start none",
              (row["meta"]["hidden"], [s[0] for s in shapes], [s[3][:3] for s in shapes]))
        check(m["isolation"] == "docker" and m["isolation_accepted_by"] is None and m["isolation_image"] == "img:test"
              and m["isolation_image_id"] == "sha256:fake0123456789" and m["isolation_python"] == "3.12.7"
              and m["isolation_limits"] == " ".join(LIMIT_FLAGS) and m["isolation_unverified"] == [],
              "docker: the row records the mode, the image and its id, the image's Python and the limits",
              {k: v for k, v in m.items() if k.startswith("isolation")})
        work = os.path.join(tmp, "work")
        os.makedirs(work)
        with open(os.path.join(work, "show.py"), "w") as f:
            f.write("import sys\nprint('  File \"/repo/pkg/x.py\", line 3')\nprint('my own tests failed')\nsys.exit(125)\n")
        res = iso.run(["{python}", "-B", "show.py"], work, 30)
        seen = fake.calls(clear=True)
        check(res["exit"] == 125 and 'File "pkg/x.py", line 3' in res["output"] and "/repo/" not in res["output"]
              and res["cpu_s"] is None and res["created"] is True and [c[0] for c in seen] == ["run", "version"],
              "docker: paths of the mounted directory are shown relative, as without a container; an exit code 125 of the "
              "command itself (the container was created, no daemon message, the daemon answers) is the command's result, "
              "not taken for a docker failure", res)
        m_probe = iso.meta()
        check(isinstance(iso.probe_s, float) and m_probe["isolation_probe_s"] == iso.probe_s
              and ("the probe container took %.1f s from start to end" % iso.probe_s) in iso.describe(),
              "docker: how long the probe container took from start to end is kept (meta.isolation_probe_s) and said in the "
              "harness's first lines - the time limits of run_tests and of the hidden battery include a container's start",
              (iso.probe_s, iso.describe()[-80:]))

        section("F3 docker: the harness refuses when the container is not what it asked for")
        refusals = [("no_daemon", "the docker daemon does not answer"), ("no_image", "is not on this machine"),
                    ("net", "network interface besides loopback (eth0)"), ("rw_root", "root file system is writable"),
                    ("ro_repo", "working copy is not writable"), ("no_tmp", "/tmp is not writable"),
                    ("old_python", "Python is 3.8.10"), ("mem", "memory_max is max"), ("pids", "pids_max is max"),
                    ("tmp_big", "/tmp holds 8589934592 bytes inside the container, the flags ask for at most 268435456"),
                    ("privs", "NoNewPrivs is 0 inside the container"),
                    ("caps", "the capability bounding set is 00000000a80425fb inside the container"),
                    ("cpu", "cpu_max is max 100000"), ("probe_dies", "the probe did not run in the container"),
                    ("daemon_error_on_run", "the probe container could not be run - isolation failure: docker could not run the container"),
                    ("daemon_down", "the docker daemon does not answer (failed to connect to the docker API"),
                    ("after:0:daemon_down", "the probe container could not be run - isolation failure: docker did not create the container (exit code 1)"),
                    ("lost_create", "the probe container could not be run - isolation failure: docker did not create the container (exit code 1)"),
                    ("no_create_125", "isolation failure: docker did not create the container (exit code 125)"),
                    ("mount_denied", "the probe container could not be run - isolation failure: docker did not create the "
                                     "container (exit code 125): docker: Error response from daemon: Access is denied. "
                                     "Probable cause: Docker Desktop may not open the directory it was asked to mount (agentic_probe_"),
                    ("start_fails_127", "the probe container could not be run - isolation failure: docker could not run the "
                                        "container (exit code 127): docker: Error response from daemon")]
        said_at_start = {}
        for mode, fragment in refusals:
            fake.mode(mode)
            try:
                harness.Isolation("docker", image="img:test", docker=fake.exe).preflight()
                err = None
            except harness.IsolationError as e:
                err = str(e)
            said_at_start[mode] = err or ""
            check(err is not None and fragment in err and err.startswith("REFUSED") and err.endswith("Nothing was run."),
                  "docker refusal [%s]: %s" % (mode, fragment), err)
        # The defect of 2026-12-09.  The harness then printed "REFUSED: --isolation docker, but the probe container
        # could not be run - isolation failure: docker did not create the container (exit code 125): Run 'docker run
        # --help' for more information. Nothing was run." - the last line of docker's answer, with the cause one
        # line above it.  (That sentence is the coordinator's record from the GPU machine; harness 1.7 against this
        # fake mode gives the same sentence - tried once, 2026-12-09.)
        denied = said_at_start.get("mount_denied", "")
        check("docker: Error response from daemon: Access is denied." in denied and "--help" not in denied
              and "because the directory was made in a session whose rights Docker Desktop does not have - an elevated "
                  "session such as ssh, or another account." in denied
              and (os.name != "nt" or "The directory carries a rule for the account this program runs as: see which account "
                                      "Docker Desktop runs as." in denied),
              "docker refusal [mount_denied]: when docker creates no container and says \"Access is denied.\", the refusal "
              "carries docker's OWN line, not the client's last line (\"Run 'docker run --help' for more information\", which "
              "is all harness 1.7 quoted), and a sentence on the probable cause: the directory was made in a session whose "
              "rights Docker Desktop does not have; on Windows it also says that the probe's directory does carry a rule "
              "for the account", denied)
        check(all("--help" not in said for said in said_at_start.values())
              and "No such image: img:test" in said_at_start.get("no_create_125", "")
              and "unable to do what was asked" in said_at_start.get("lost_create", ""),
              "docker refusal: in no case is the client's pointer to its help text quoted as what docker said; an answer "
              "without a line of docker's own is still quoted by its last line (lost_create)", said_at_start)
        pulled = [c for c in fake.calls(clear=True) if c[0] == "pull" or (c[0] == "run" and "never" not in c)]
        check(not pulled, "docker: in none of these cases was anything pulled", pulled)
        fake.mode("no_cgroup")
        soft = harness.Isolation("docker", image="img:test", docker=fake.exe).preflight()
        check(soft.checked and soft.unverified == ["memory limit 2g", "at most 64 processes", "2 CPUs"]
              and soft.meta()["isolation_unverified"] == soft.unverified and "flag passed but effect not readable" in soft.describe(),
              "docker: limits whose kernel files cannot be read inside the container are passed as flags and recorded as "
              "unverified (meta.isolation_unverified) - the run starts", (soft.verified, soft.unverified))
        fake.mode("no_proc")
        soft = harness.Isolation("docker", image="img:test", docker=fake.exe).preflight()
        check(soft.checked and soft.unverified == ["/tmp limited to 256 MB", "no new privileges", "no capabilities"]
              and "memory limit 2g" in soft.verified,
              "docker: the same for the size of /tmp, the no-new-privileges bit and the capability set where a process "
              "cannot read them: flag passed, effect not seen, recorded as unverified", (soft.verified, soft.unverified))
        try:
            harness.Isolation("docker", docker="no-such-docker-client-%s" % uuid.uuid4().hex[:6]).preflight()
            err = None
        except harness.IsolationError as e:
            err = str(e)
        check(err is not None and "no docker client" in err, "docker: no client on PATH is a refusal", err)
        fake.mode("ok")
        fake.calls(clear=True)
        out_d = os.path.join(tmp, "docker.jsonl")
        n_req = len(lab.mock.requests_for("ref"))
        p = cli("--isolation", "docker", "--docker-image", "img:none", env=fake.env_path("no_image"), out_file=out_d)
        seen = fake.calls(clear=True)
        check(p.returncode == 2 and "is not on this machine" in p.stderr and "never downloads" in p.stderr
              and not os.path.exists(out_d) and len(lab.mock.requests_for("ref")) == n_req
              and [c[0] for c in seen] == ["version", "image"],
              "CLI: --isolation docker with an image that is not on the machine refuses before anything runs - exit code 2, "
              "no request, no row, and docker was asked for nothing but its version and the image",
              (p.returncode, p.stderr[-300:], [c[:2] for c in seen]))
        p = cli("--isolation", "docker", "--docker-image", "img:cli", env=fake.env_path("ok"), out_file=out_d)
        seen = fake.calls(clear=True)
        rows_d = checker.load_rows(out_d) if os.path.exists(out_d) else []
        check(p.returncode == 0 and len(rows_d) == 1 and rows_d[0]["passed"] and rows_d[0]["meta"]["isolation"] == "docker"
              and rows_d[0]["meta"]["isolation_image"] == "img:cli"
              and "isolation: docker, image img:cli (sha256:fake0123456789), " + " ".join(LIMIT_FLAGS) in p.stdout
              and "seen from inside a container: " in p.stdout
              and [c[0] for c in seen] == ["version", "image", "run", "run", "run"]
              and all(run_shape(c)[2] == "img:cli" and not run_shape(c)[0] for c in seen[2:]),
              "CLI: --isolation docker --docker-image IMAGE finds `docker` on PATH, runs the probe, the run_tests call and the "
              "hidden battery as containers of that image, and says in its first lines what it verified",
              (p.returncode, p.stdout[:400], p.stderr[-300:], [c[:2] for c in seen]))
        pc = subprocess.run([sys.executable, os.path.join(HERE, "checker.py"), tests_file, out_d, "--isolation", "docker",
                             "--docker-image", "img:chk"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                            env=fake.env_path("ok"))
        seen = fake.calls(clear=True)
        check(pc.returncode == 0 and "| ref | 1/1 |" in pc.stdout and "hidden battery replayed; isolation: docker, image img:chk" in pc.stdout
              and [c[0] for c in seen] == ["version", "image", "run", "run"] and run_shape(seen[3])[2] == "img:chk"
              and not run_shape(seen[3])[0],
              "CLI: checker.py --isolation docker replays the hidden battery in a container of the named image",
              (pc.returncode, pc.stdout[-400:], pc.stderr[-300:], [c[:2] for c in seen]))

        section("F4 docker: a command that overruns, and a container that cannot be started")
        # every 2 s call below goes through overrun_try (a try whose container was never created is set aside, and the
        # call is made once more with 20 s); part F4c runs the same calls with the first `run` of each slowed on purpose
        iso = check_overrun_run(fake, work, t1)
        fake.mode("daemon_error_on_run")
        try:
            iso.run(["{python}", "-B", "show.py"], work, 30)
            err = None
        except harness.IsolationError as e:
            err = str(e)
        check(err is not None and err.startswith("isolation failure: docker could not run the container")
              and "error while creating mount source path" in err,
              "docker: exit code 125 with the daemon's message is a failure of the stand (IsolationError), not a test result", err)
        row, tr, reqs = lab.run(t1, ms.edit_script(sol1), isolation=iso)
        check(row["ok_http"] is False and row["meta"]["ended_by"] == "isolation_error" and row["meta"]["hidden"] is None
              and row["response"].startswith("ERROR: isolation failure: docker could not run the container")
              and not scoring.is_usable(row) and not row["passed"] and row["meta"]["unfinished"] is None
              and row["meta"]["isolation"] == "docker",
              "docker: a run whose run_tests call could not start its container becomes an ERROR row (ok_http false) - no "
              "verdict, so the cell is run again once docker works",
              (row["ok_http"], row["meta"]["ended_by"], row["response"][:120]))
        fake.mode("ok")
        row, tr, reqs = lab.run(t1, ms.edit_script(sol1, run_tests=False), isolation=iso)
        check(row["passed"], "docker: (the same isolation object works again once docker does)", row["meta"]["hidden"])
        fake.calls(clear=True)
        out_e = os.path.join(tmp, "broke.jsonl")
        n_req = len(lab.mock.requests_for("ref"))
        # the batch: the daemon breaks after the probe -> the first run ends as an isolation error and the batch stops
        env = fake.env_path("ok")
        env["FAKE_DOCKER_MODE"] = "ok"
        wrapper = os.path.join(tmp, "break_after_probe.py")
        with open(wrapper, "w", encoding="utf-8") as f:
            f.write("import os, sys\nsys.path.insert(0, %r)\nimport harness\n"
                    "real = harness.Isolation.preflight\n\n\ndef preflight(self):\n    out = real(self)\n"
                    "    os.environ['FAKE_DOCKER_MODE'] = 'daemon_error_on_run'\n    return out\n\n\n"
                    "harness.Isolation.preflight = preflight\nsys.exit(harness.main(sys.argv[1:]))\n" % HERE)
        p = subprocess.run([sys.executable, "-B", wrapper, "--tests", tests_file, "--base-url", lab.mock.base_url, "--model", "ref",
                            "--samples", "2", "--wall", "120", "--out", out_e, "--isolation", "docker", "--docker-image", "img:b"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        errs = checker.load_rows(out_e + ".errors.jsonl") if os.path.exists(out_e + ".errors.jsonl") else []
        runs_started = sum(1 for q in lab.mock.requests_for("ref")[n_req:] if len(q.get("messages") or []) == 1)
        check(p.returncode == 2 and not os.path.exists(out_e) and len(errs) == 1 and errs[0]["meta"]["ended_by"] == "isolation_error"
              and "ISOLATION FAILED - the batch was stopped" in p.stdout and runs_started == 1,
              "CLI: when docker breaks during a batch the run it broke in is a line in <out>.errors.jsonl, the batch stops "
              "after that ONE run (12 were asked for), and the exit code is 2 - the code for 'error lines were added'",
              (p.returncode, len(errs), runs_started, p.stdout[-300:], p.stderr[-300:]))

        section("F4b docker: the daemon is lost AFTER the start-up check - an error row, never a verdict (review of harness 1.4)")
        # Harness 1.4 took a docker failure for one only when it came as exit code 125 with the daemon's message. The
        # real client (29.4.3, daemon stopped) answers `docker run` with exit code 1 and "failed to connect to the
        # docker API ...": run_tests told the model "exit code 1 (visible tests FAILED)", the hidden battery of the
        # reference answer "did not complete", three reference runs went into the results file as FAILs with exit
        # code 0, and checker.py failed rows whose files are the reference.
        fake.mode("ok")
        iso = harness.Isolation("docker", image="img:down", docker=fake.exe).preflight()
        row_good, _, _ = lab.run(t1, ms.edit_script(sol1), isolation=iso)          # a passing row, written while docker worked
        fake.calls(clear=True)
        rules = [("daemon_down", "docker did not create the container (exit code 1): failed to connect to the docker API", ["run"],
                  "the real client's answer when its daemon is gone: exit code 1, its text, nothing written to --cidfile"),
                 ("lost_create", "docker did not create the container (exit code 1): unable to do what was asked", ["run"],
                  "no container id in --cidfile is enough by itself: an unknown text, and a daemon that still answers"),
                 ("no_create_125", "docker did not create the container (exit code 125)", ["run"],
                  "exit code 125 before a container was created (a missing image)"),
                 ("mount_denied", "docker did not create the container (exit code 125): docker: Error response from daemon: "
                  "Access is denied. Probable cause: Docker Desktop may not open the directory it was asked to mount (work), "
                  "because the directory was made in a session whose rights Docker Desktop does not have", ["run"],
                  "the answer of 2026-12-09 for a directory the daemon may not open: docker's own line is quoted, with the "
                  "probable cause and the directory's name (harness 1.7 quoted the client's last line, \"Run 'docker run "
                  "--help' for more information\")"),
                 ("mount_denied_on_start", "docker could not run the container (exit code 125): docker: Error response from "
                  "daemon: Access is denied. Probable cause: Docker Desktop may not open the directory", ["run"],
                  "the same answer after the container was created (a model): the same sentence on the cause"),
                 ("cid_denied", "docker did not create the container (exit code 125): docker: failed to create the container "
                  "ID file: open ", ["run"],
                  "a client that could not write its --cidfile (a model): the client's own line is quoted - and, checked "
                  "below, nothing is said about the mounted directory, which is not the cause"),
                 ("dies_during_run", "the docker daemon stopped answering (the command came back with exit code 1", ["run", "version"],
                  "a container was created and the command came back failed, with a text of no known kind - and the daemon, "
                  "asked for its version, no longer answers"),
                 ("blip", "the docker client lost the daemon while the command ran (exit code 1): error during connect", ["run"],
                  "a container was created, the command came back failed with the client's 'cannot reach the daemon' text - "
                  "a failure although the daemon would answer again"),
                 ("wait_failed", "docker did not report how the command in the container ended (exit code 125): time=", ["run"],
                  "a container was created and the command ran, but the client came back with exit code 125 and 'error "
                  "waiting for container' - how the command ended is not known, although the daemon answers (before this "
                  "rule: read as an exit code 125 of the command itself)"),
                 ("start_fails_127", "docker could not run the container (exit code 127): docker: Error response from daemon: "
                  "failed to create task for container", ["run"],
                  "a container was created and could not be started, and docker answered with its exit code 127 and its own "
                  "message (a mount source that is gone) - the daemon still answers (before this rule only exit code 125 "
                  "counted: read as an exit code 127 of the command itself)"),
                 ("start_fails_126", "docker could not run the container (exit code 126): docker: Error response from daemon: "
                  "failed to create task for container", ["run"],
                  "the same with docker's exit code 126 (the command in the container could not be invoked)")]
        lost_said = {}
        for mode, fragment, calls, what in rules:
            fake.mode(mode)
            try:
                res = iso.run(["{python}", "-B", "show.py"], work, 30)
                err = None
            except harness.IsolationError as e:
                err, res = str(e), None
            lost_said[mode] = err or ""
            seen = fake.calls(clear=True)
            check(err is not None and err.startswith("isolation failure: ") and fragment in err and [c[0] for c in seen] == calls,
                  "docker lost [%s]: IsolationError, not a result - %s" % (mode, what), (err, res, [c[0] for c in seen]))
        check(lost_said["cid_denied"].endswith(": Access is denied.") and "Probable cause" not in lost_said["cid_denied"]
              and all(("Probable cause" in said) == (mode in ("mount_denied", "mount_denied_on_start")) for mode, said in lost_said.items()),
              "docker lost: the sentence on the probable cause follows the DAEMON's \"Access is denied.\" only - not the same "
              "words in a line of the client about its --cidfile, and no other failure", {m: s[-120:] for m, s in lost_said.items()})
        # "Access is denied." for two directories: `work`, which this selftest made itself inside a mkdtemp directory (as
        # harness 1.7 made the directories it mounted), and a working copy as the harness makes it now.  The sentence
        # after the probable cause says what the harness read itself: whether the directory carries a rule for its account.
        fake.mode("mount_denied")
        ws = harness.Workspace({"show.py": "print(1)\n"})
        said_for = {}
        try:
            for what, where in (("the selftest's own directory", work), ("a working copy", ws.root)):
                has_rule = None if os.name != "nt" else harness.account_rule(harness.dir_rules(where))
                try:
                    iso.run(["{python}", "-B", "show.py"], where, 30)
                    said_for[what] = (has_rule, None)
                except harness.IsolationError as e:
                    said_for[what] = (has_rule, str(e))
        finally:
            ws.cleanup()
        fake.calls(clear=True)
        fake.mode("ok")
        yes = "The directory carries a rule for the account this program runs as: see which account Docker Desktop runs as."
        no = "The directory carries no rule for the account this program runs as: make it with harness.mount_dir."
        check(all(said is not None and "Access is denied. Probable cause: " in said and "--help" not in said
                  and (has_rule is None and yes not in said and no not in said or has_rule is True and said.endswith(yes)
                       or has_rule is False and said.endswith(no)) for has_rule, said in said_for.values())
              and (os.name != "nt" or said_for["a working copy"][0] is True),
              "docker lost [mount_denied]: the message ends with what the harness read of the directory itself - on Windows, "
              "whether it carries a rule for the account the harness runs as (a working copy does; a directory made inside a "
              "closed mkdtemp directory does not, and the message then says to make it with harness.mount_dir); elsewhere "
              "nothing is added", said_for)
        fake.mode("wait_failed")
        try:
            v = harness.run_hidden(t1, sol1, isolation=iso)
            err = None
        except harness.IsolationError as e:
            err, v = str(e), None
        fake.calls(clear=True)
        check(err is not None and "did not report how the command in the container ended" in err,
              "docker lost [wait_failed]: the hidden battery of the reference answer, run to its end in a container whose "
              "exit code docker then failed to report, is no verdict (before this rule: 'hidden battery 10/10; failed: ?' - "
              "a FAIL of the reference answer, because the client's exit code was not 0)", (err, v and v["reason"]))
        # a container docker created and could not START: its exit code 127 (126) with its own message
        fake.mode("start_fails_127")
        ws = harness.Workspace(dict(t1["files"], **sol1))
        outcome = {}
        try:
            for what, call in (("run_tests", lambda: harness.run_visible_tests(t1, ws, isolation=iso)[0][:90]),
                               ("hidden battery of the reference answer", lambda: harness.run_hidden(t1, sol1, isolation=iso)["reason"][:90]),
                               ("checker.grade_one (replay) of a row that passed", lambda: checker.grade_one(t1, "", row_good, isolation=iso))):
                try:
                    outcome[what] = ("RESULT", call())
                except harness.IsolationError as e:
                    outcome[what] = ("IsolationError", str(e)[:90])
        finally:
            ws.cleanup()
        fake.calls(clear=True)
        check(all(kind == "IsolationError" and "docker could not run the container (exit code 127)" in said for kind, said in outcome.values()),
              "docker lost [start_fails_127]: when docker answers a container it could not start with exit code 127 and its "
              "own message, run_tests, the hidden battery of the reference and the checker's replay raise IsolationError "
              "(before this rule: the model was told 'exit code 127 (visible tests FAILED)', the reference answer was a FAIL "
              "- 'hidden battery did not complete (exit 127)' -, the checker failed a row that had passed)", outcome)
        fake.mode("ok")
        own_codes = []
        for code in (126, 127):
            with open(os.path.join(work, "own%d.py" % code), "w") as f:
                f.write("import sys\nprint('sh: 1: tool-of-the-tests: not found')\nsys.exit(%d)\n" % code)
            try:
                res = iso.run(["{python}", "-B", "own%d.py" % code], work, 30)
                own_codes.append((code, res["exit"], res["created"], [c[0] for c in fake.calls(clear=True)]))
            except harness.IsolationError as e:
                own_codes.append((code, "IsolationError", str(e)[:80], [c[0] for c in fake.calls(clear=True)]))
        check(own_codes == [(126, 126, True, ["run", "version"]), (127, 127, True, ["run", "version"])],
              "docker: (control) an exit code 126 or 127 of the command itself - a container was created, no text of "
              "docker's, the daemon answers - stays the command's result, as 125 does", own_codes)
        fake.mode("daemon_down")
        ws = harness.Workspace(dict(t1["files"], **sol1))
        outcome = {}
        try:
            for what, call in (("run_tests", lambda: harness.run_visible_tests(t1, ws, isolation=iso)[0][:60]),
                               ("hidden battery of the reference answer", lambda: harness.run_hidden(t1, sol1, isolation=iso)["reason"][:60]),
                               ("checker.grade_one (replay) of a row that passed", lambda: checker.grade_one(t1, "", row_good, isolation=iso))):
                try:
                    outcome[what] = ("RESULT", call())
                except harness.IsolationError as e:
                    outcome[what] = ("IsolationError", str(e)[:70])
        finally:
            ws.cleanup()
        check(all(kind == "IsolationError" and "docker did not create the container" in said for kind, said in outcome.values()),
              "docker lost: with the daemon gone after the start-up check, run_tests, the hidden battery and the checker's "
              "replay raise IsolationError (harness 1.4: the model was told 'exit code 1 (visible tests FAILED)', the "
              "reference answer 'did not complete', the checker failed a row that had passed)", outcome)
        row, tr, reqs = lab.run(t1, ms.edit_script(sol1), isolation=iso)
        check(row["ok_http"] is False and row["meta"]["ended_by"] == "isolation_error" and row["meta"]["hidden"] is None
              and row["response"].startswith("ERROR: isolation failure: docker did not create the container (exit code 1): failed "
                                             "to connect to the docker API")
              and not row["passed"] and not scoring.is_usable(row) and row["meta"]["test_runs"] == [],
              "docker lost: a run in that state is an ERROR row (ok_http false, ended_by isolation_error) - harness 1.4 wrote "
              "ok_http true / passed false / ended_by final_answer, a scored FAIL of the reference agent",
              (row["ok_http"], row["passed"], row["meta"]["ended_by"], row["response"][:100]))
        # the wall clock ends a command: a verdict only if the daemon says the container is (still) running
        check_overrun_waits(fake, iso, work, t1, sol1)
        # the batch, as real command lines: docker works for the probe and is gone from the next `run` on
        three = [t["id"] for t in tests[:3]]
        out_x = os.path.join(tmp, "down.jsonl")

        def batch(mode, *extra, out_file=out_x):
            n0 = len(lab.mock.requests_for("ref"))
            p = subprocess.run([sys.executable, "-B", os.path.join(HERE, "harness.py"), "--tests", tests_file, "--base-url",
                                lab.mock.base_url, "--model", "ref", "--samples", "1", "--only", ",".join(three), "--wall", "120",
                                "--out", out_file, "--isolation", "docker", "--docker-image", "img:batch"] + list(extra),
                               capture_output=True, text=True, encoding="utf-8", errors="replace", env=fake.env_path(mode))
            started = sum(1 for q in lab.mock.requests_for("ref")[n0:] if len(q.get("messages") or []) == 1)
            rows_ok = checker.load_rows(out_file) if os.path.exists(out_file) else []
            rows_err = checker.load_rows(out_file + ".errors.jsonl") if os.path.exists(out_file + ".errors.jsonl") else []
            fake.calls(clear=True)
            return p, started, rows_ok, rows_err
        p, started, rows_ok, rows_err = batch("after:1:daemon_down")
        check(p.returncode == 2 and not rows_ok and not os.path.exists(out_x) and len(rows_err) == 1 and started == 1
              and rows_err[0]["meta"]["ended_by"] == "isolation_error" and rows_err[0]["test_id"] == three[0]
              and "ISOLATION FAILED - the batch was stopped" in p.stdout and "failed to connect to the docker API" in p.stdout,
              "CLI: the daemon stops answering after the start-up check (the real client's answer) - the run it happened in "
              "is ONE line in <out>.errors.jsonl, nothing is in the results file, the batch stops, 'ISOLATION FAILED' is "
              "printed, exit code 2 (harness 1.4: exit code 0, three reference runs in the results file as FAILs, no "
              "error line, the batch went on)", (p.returncode, len(rows_ok), len(rows_err), started, p.stdout[-300:], p.stderr[-200:]))
        # what a person does next is score the file - and there is none, only the side file of error rows
        none_yet = []
        for extra in (["--isolation", "docker", "--docker-image", "img:chk"], ["--trust"]):
            q = subprocess.run([sys.executable, "-B", os.path.join(HERE, "checker.py"), tests_file, out_x] + extra,
                               capture_output=True, text=True, encoding="utf-8", errors="replace", env=fake.env_path("ok"))
            none_yet.append((q.returncode, "there is no results file at" in q.stderr
                             and "There is only down.jsonl.errors.jsonl" in q.stderr and "Nothing was scored." in q.stderr,
                             "Traceback" in q.stderr, [c[0] for c in fake.calls(clear=True)], q.stdout.strip()))
        check(all(rc == 1 and said and not trace and not asked and not printed for rc, said, trace, asked, printed in none_yet),
              "CLI: checker.py given the results file of that batch - which does not exist, only its side file of error rows "
              "does - says so and ends with exit code 1 (nothing scored; 2 until 2026-12-11), with --isolation docker before "
              "any docker command is issued (before: a traceback, after the start-up check had run its probe container)", none_yet)
        p, started, rows_ok, rows_err = batch("after:2:daemon_down")
        check(p.returncode == 2 and not rows_ok and len(rows_err) == 2 and started == 1
              and rows_err[1]["meta"]["ended_by"] == "isolation_error" and rows_err[1]["meta"]["error_after_turns"] > 0
              and rows_err[1]["meta"]["test_runs"] and rows_err[1]["meta"]["test_runs"][0]["exit"] == 0,
              "CLI: ... and when it stops between the run_tests call (which worked) and the hidden battery, the run is an "
              "error line as well - not a FAIL because its battery 'did not complete'",
              (p.returncode, len(rows_ok), len(rows_err), started, p.stdout[-300:]))
        seen_meta(rows_err)
        p, started, rows_ok, rows_err = batch("ok")
        check(p.returncode == 0 and len(rows_ok) == 3 and all(r["passed"] for r in rows_ok) and started == 3 and len(rows_err) == 2
              and "[skip]" not in p.stdout,
              "CLI: the same command once docker answers again fills the cells - none was occupied by the failed attempts",
              (p.returncode, len(rows_ok), started, p.stdout[-300:], p.stderr[-200:]))
        seen_meta(rows_ok)

        def replay(mode, *extra):
            p = subprocess.run([sys.executable, "-B", os.path.join(HERE, "checker.py"), tests_file, out_x] + list(extra),
                               capture_output=True, text=True, encoding="utf-8", errors="replace", env=fake.env_path(mode))
            fake.calls(clear=True)
            return p
        pc_ok = replay("ok", "--isolation", "docker", "--docker-image", "img:chk")
        pc_down = replay("after:1:daemon_down", "--isolation", "docker", "--docker-image", "img:chk")
        pc_mid = replay("after:2:daemon_down", "--isolation", "docker", "--docker-image", "img:chk")
        check(pc_ok.returncode == 0 and "| ref | 1/1 | 1/1 | 1/1 |" in pc_ok.stdout
              and all(q.returncode == 1 and "| ref |" not in q.stdout and "NOTHING WAS SCORED" in q.stderr
                      and "isolation failure: docker did not create the container" in q.stderr for q in (pc_down, pc_mid)),
              "CLI: checker.py --isolation docker whose daemon stops answering after the start-up check - before the first "
              "replay, or after one - ends with exit code 1 (nothing scored; 2 until 2026-12-11) and prints no table (harness "
              "1.4: exit code 0 and FAIL cells for "
              "rows whose files are the reference, '[DISAGREES with the harness ...]')",
              (pc_ok.returncode, pc_down.returncode, pc_mid.returncode, pc_down.stdout[-200:], pc_down.stderr[-300:]))
        # --errors-inline files transport failures as failed samples; a container that could not be run is never one
        out_i = os.path.join(tmp, "inline.jsonl")
        p, started, rows_ok, side = batch("after:1:daemon_error_on_run", "--errors-inline", out_file=out_i)
        p2, started2, rows_ok2, _ = batch("ok", "--errors-inline", out_file=out_i)
        check(p.returncode == 2 and not rows_ok and len(side) == 1 and side[0]["meta"]["ended_by"] == "isolation_error"
              and p2.returncode == 0 and started2 == 3 and len(rows_ok2) == 3 and all(r["passed"] for r in rows_ok2),
              "CLI: with --errors-inline a run whose container could not be run still goes to <out>.errors.jsonl, and the "
              "next attempt runs the cell (harness 1.4 wrote the error row into the results file: the cell was skipped from "
              "then on and counted as a failed sample for good)",
              (p.returncode, len(rows_ok), len(side), p2.returncode, started2, len(rows_ok2), p.stdout[-200:]))
        p = subprocess.run([sys.executable, "-B", os.path.join(HERE, "harness.py"), "--tests", tests_file, "--base-url",
                            "http://127.0.0.1:9/v1", "--model", "nobody", "--samples", "1", "--only", three[0], "--wall", "20",
                            "--http-retries", "0", "--out", out_i, "--errors-inline"] + ISO_ARGS,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        inline = [r for r in checker.load_rows(out_i) if r["model"] == "nobody"]
        check(p.returncode == 2 and len(inline) == 1 and inline[0]["ok_http"] is False and "--errors-inline wrote their rows into" in p.stdout,
              "CLI: (a transport failure does go into the results file with --errors-inline, as before, and the summary says so)",
              (p.returncode, len(inline), p.stdout[-300:]))
        # The REAL docker client, where one is installed and its daemon does not answer (the workstation this was
        # written on): the observation the fake's daemon_down mode is a copy of, made again on every run.
        exe, daemon = real_docker_state()
        if exe == "none on PATH" or daemon != "does not answer":
            note("(real docker client: %s; daemon: %s - its answer to a daemon that is gone was not observed in this run)" % (exe, daemon))
        else:
            real = harness.Isolation("docker")
            real.docker, real.checked = exe, True               # stands for: the daemon answered at the start-up check
            try:
                res = real.run(["{python}", "-c", "print(1)"], work, 60)
                err = None
            except harness.IsolationError as e:
                err, res = str(e), None
            check(err is not None and err.startswith("isolation failure: docker did not create the container"),
                  "REAL docker client (%s, daemon not running): a container command after a start-up check that had passed "
                  "raises IsolationError (harness 1.4 returned it as the command's result, exit code 1)" % exe, (err, res))
            note("the real client said: %s" % (err or "")[:230])
        check_overrun_loaded(fake, work, t1, sol1)

        section("F5 the isolation probe itself")
        probe_dir = os.path.join(tmp, "probe")
        os.makedirs(probe_dir)
        with open(os.path.join(probe_dir, harness.PROBE_NAME), "w", encoding="utf-8", newline="\n") as f:
            f.write(harness.PROBE_SOURCE)
        nonce = uuid.uuid4().hex
        tmpfs = os.path.join(tmp, "stands in for tmpfs")
        os.makedirs(tmpfs)
        # run on THIS machine, outside any container: "the root file system" is a directory that does not exist
        res = harness.run_process([sys.executable, "-B", harness.PROBE_NAME, os.path.join(tmp, "no", "such", "root"), tmpfs,
                                   nonce, harness.PROBE_MARK], probe_dir, 60, env=dict(os.environ))
        problems, verified, unverified = harness.judge_probe(res, nonce, probe_dir)
        has_net = any("network interface besides loopback" in p for p in problems)
        check(res["exit"] == 0 and "the mounted working copy is writable" in verified and "tmpfs /tmp" in verified
              and not os.listdir(tmpfs) and sorted(os.listdir(probe_dir)) == sorted([harness.PROBE_NAME, harness.PROBE_FILE]),
              "probe: the script the harness puts into the container runs under this Python, reports through the mount "
              "and leaves nothing behind but its marker file", (res["exit"], res["output"][-300:], problems, verified))
        check(has_net or sys.platform.startswith("linux"),
              "probe: run on this machine, outside a container, it finds the machine's network interfaces - and judge_probe "
              "calls that a problem (so a container that kept its network would be refused)", problems)
        wrong_nonce = harness.judge_probe(res, "another-nonce", probe_dir)[0]
        check(any("did not arrive in the mounted directory" in p for p in wrong_nonce),
              "probe: what the container wrote must come back through the mount with this run's nonce", wrong_nonce)
        # part R's own judgement of its escape test (part R itself needs a real daemon): four canned run_tests results
        ran = "....\n----------------------------------------------------------------------\nRan %d tests in 0.012s\n\n%s\n"
        canned = [("both ran and passed", "exit code 1 (visible tests FAILED)\n--- output ---\n" + ran % (6, "FAILED (failures=1)"),
                   {"timed_out": False, "exit": 1}, True),
                  ("the wall clock ended the command (a container slower to start than the limit)",
                   "TIMEOUT: the test command ran longer than 5 s and was killed.\n--- output ---\n(no output)", {"timed_out": True, "exit": 1}, False),
                  ("the test file could not be imported", "exit code 1 (visible tests FAILED)\n--- output ---\nERROR: tests.test_escape "
                   "(unittest.loader._FailedTest.tests.test_escape)\nImportError: Failed to import test module: tests.test_escape\n"
                   + ran % (5, "FAILED (failures=1, errors=1)"), {"timed_out": False, "exit": 1}, False),
                  ("one escape test failed", "exit code 1 (visible tests FAILED)\n--- output ---\nFAIL: test_only_loopback "
                   "(tests.test_escape.Escape.test_only_loopback)\n" + ran % (6, "FAILED (failures=2)"), {"timed_out": False, "exit": 1}, False)]
        got = [(what, escape_tests_passed(text, res, 4)) for what, text, res, _ in canned]
        check([g for _, g in got] == [want for _, _, _, want in canned],
              "part R: its escape test counts only when both tests RAN and passed - a command the wall clock ended, or a test "
              "file that was not imported, is not evidence (until harness 1.5 both read as 'cannot write outside, no network')", got)
        check_mount_dirs(lab, fake, t1, sol1)
        note("docker client on this machine: %s; daemon: %s - the container path was checked against the fake client "
             "only (part R, --real-docker IMAGE, runs it for real)" % real_docker_state())
    finally:
        if fake:
            fake.restore()
        lab.mock.stop()
        shutil.rmtree(tmp, ignore_errors=True)


def check_mount_dirs(lab, fake, t1, sol1):
    """Part F6: the directories docker is asked to mount, and who may open them (harness.mount_dir).

    The defect of 2026-12-09 (GPU machine): harness 1.7 made those directories with tempfile.mkdtemp, which Python
    3.12.4 and later closes on Windows to SYSTEM, the Administrators group and the owner.  The harness there runs in
    an ELEVATED ssh session (owner: the Administrators group) and Docker Desktop without elevation, so docker might
    not open them: "Access is denied.", exit code 125, no container.

    What is checked here is what can be READ on this machine: which directories docker is handed, that the harness
    makes them with mount_dir, and their rules.  What is NOT checked: that Docker Desktop opens them when the harness
    is elevated and Docker Desktop is not.  A session that is not elevated cannot make a directory owned by the
    Administrators group, and no docker daemon runs here.  That is checked on the GPU machine, by the harness's own
    start-up check (bench/v2/RUN_PLAN.md, "The command of condition 4 (c)"): the probe's directory is made by the same
    function as the other two."""
    section("F6 the directories docker is asked to mount: made by harness.mount_dir, with a rule for the harness's own account")

    def first_file(root):
        for base, _, names in os.walk(root):
            for n in sorted(names):
                return os.path.join(base, n)
        return None
    # Every `docker run` of one start-up check and one full run.  The rules of the mounted directory, of a file in it
    # and of the --cidfile's directory are read when the command line is built: afterwards the directories are gone.
    seen = []
    real_cmd = harness.Isolation.docker_run_cmd

    def spy(self, host_dir, argv, name, cidfile):
        inside = first_file(host_dir)
        seen.append({"dir": os.path.basename(host_dir), "rules": harness.dir_rules(host_dir),
                     "file": harness.dir_rules(inside) if inside else None,
                     "cid_dir": os.path.basename(os.path.dirname(cidfile)), "cid": harness.dir_rules(os.path.dirname(cidfile))})
        return real_cmd(self, host_dir, argv, name, cidfile)
    fake.mode("ok")
    fake.calls(clear=True)
    harness.Isolation.docker_run_cmd = spy
    try:
        iso = harness.Isolation("docker", image="img:test", docker=fake.exe).preflight()
        row, _, _ = lab.run(t1, ms.edit_script(sol1), isolation=iso)
    finally:
        harness.Isolation.docker_run_cmd = real_cmd
    mounted = [os.path.basename(run_shape(c)[1]) for c in fake.calls(clear=True) if c[0] == "run"]
    kinds = ["the probe's" if s["dir"].startswith("agentic_probe_") else "the hidden battery's" if s["dir"].startswith("agentic_acc_")
             else "the working copy" if s["dir"].startswith("agentic_") else "another: " + s["dir"] for s in seen]
    check(row["passed"] and kinds == ["the probe's", "the working copy", "the hidden battery's"] and mounted == [s["dir"] for s in seen]
          and all(s["cid_dir"].startswith("agentic_cid_") for s in seen),
          "mounted directories: a start-up check and one full run hand docker three directories - the probe's, the working "
          "copy (run_tests) and the hidden battery's; their rules are read below at the moment docker is called", (kinds, mounted))
    # ... and the harness has no other way to make one: its source holds tempfile.mkdtemp twice - for the directory of
    # --cidfile, and inside mount_dir for a host that is not Windows - and calls mount_dir for exactly these three.
    with open(os.path.join(HERE, "harness.py"), encoding="utf-8") as f:
        src = f.read()
    check(re.findall(r"tempfile\.mkdtemp\(prefix=([^,)]+)", src) == ["prefix", '"agentic_cid_"']
          and sorted(re.findall(r"= mount_dir\(\"(\w+)\"", src)) == ["agentic_", "agentic_acc_", "agentic_probe_"]
          and src.count("mount_dir(\"agentic_\", parent)") == 1,
          "mounted directories: harness.py makes a directory for mounting in one way only - mount_dir, called for the "
          "probe, the working copy and the hidden battery; tempfile.mkdtemp is left for the directory of --cidfile (and "
          "for a host that is not Windows, inside mount_dir)",
          (re.findall(r"tempfile\.mkdtemp\(prefix=([^,)]+)", src), sorted(re.findall(r"= mount_dir\(\"(\w+)\"", src))))
    check(harness.HARNESS_VERSION == "agentic-harness/1.8.1" and harness.harness_version(harness.HARNESS_VERSION) >= (1, 8),
          "mounted directories: the harness that makes them this way calls itself 1.8 or a patch of it - 1.8.1 since the "
          "external audit of 2026-12-11 (rows carry it in meta.harness)",
          harness.HARNESS_VERSION)
    a, b = harness.mount_dir("agentic_selftest_mount_"), harness.mount_dir("agentic_selftest_mount_")
    try:
        check(a != b and all(os.path.isdir(d) and not os.listdir(d) and os.path.basename(d).startswith("agentic_selftest_mount_")
                             and os.path.dirname(d) == os.path.realpath(tempfile.gettempdir()) for d in (a, b)),
              "mount_dir: every call makes a new, empty directory in the temp folder, named by its prefix and random digits", (a, b))
        if os.name != "nt":
            check(all(os.stat(d).st_mode & 0o777 == 0o700 for d in (a, b)),
                  "mount_dir (not Windows): the directory is tempfile.mkdtemp's, mode 0700, as before harness 1.8",
                  [oct(os.stat(d).st_mode & 0o777) for d in (a, b)])
    finally:
        for d in (a, b):
            shutil.rmtree(d, ignore_errors=True)
    if os.name != "nt":
        note("(not Windows: there are no rules of the Windows kind to read; nothing about mounted directories changed here)")
        return
    sid = harness.account_sid()

    def shown(rules):                                   # for a failure message: without the account's SID
        return (rules or "none").replace(sid, "<the account>")
    want = sorted([("A", "OICI", "FA", "SY"), ("A", "OICI", "FA", "BA"), ("A", "OICI", "FA", "OW"), ("A", "OICI", "FA", sid)])
    read = [harness.read_rules(s["rules"]) for s in seen]
    check(len(seen) == 3 and all(r is not None and r[1] is True and sorted(r[2]) == want for r in read)
          and all(harness.account_rule(s["rules"]) for s in seen),
          "mounted directories (Windows): each of the three carries a rule for the SID of the account this program runs "
          "as - full control, for the directory and handed on to what is made in it - and exactly three more, those of "
          "tempfile.mkdtemp: SYSTEM, the Administrators group, the owner.  Nothing is inherited (the list is protected), "
          "and there is no rule for Everyone, Users or Authenticated Users", [shown(s["rules"]) for s in seen])
    inherited = [harness.read_rules(s["file"]) for s in seen]
    check(all(r is not None and any(kind == "A" and "ID" in flags and rights in ("FA", "0x1f01ff") and who.upper() == sid.upper()
                                    for kind, flags, rights, who in r[2]) for r in inherited),
          "mounted directories (Windows): a file the harness wrote into each of them has inherited the rule for the account "
          "- what docker is asked to mount is open to the account all the way down", [shown(s["file"]) for s in seen])
    # the control: a directory as harness 1.7 made it, and the one directory that is still made that way
    control = tempfile.mkdtemp(prefix="agentic_selftest_closed_")
    try:
        control_rules = harness.dir_rules(control)
        inner = harness.mount_dir("agentic_selftest_mount_", parent=control)
        inner_rules = harness.read_rules(harness.dir_rules(inner))
    finally:
        shutil.rmtree(control, ignore_errors=True)
    if control_rules.partition("D:")[2] == harness.CLOSED_DIR_RULES[2:]:
        check(not harness.account_rule(control_rules)
              and all(s["cid"].partition("D:")[2] == harness.CLOSED_DIR_RULES[2:] and not harness.account_rule(s["cid"]) for s in seen),
              "mounted directories (Windows): a directory as tempfile.mkdtemp makes it under this Python - what harness 1.7 "
              "handed to docker - has NO rule for the account (SYSTEM, the Administrators group and the owner only), so the "
              "check above tells the two apart; and the directory of --cidfile, which docker is not asked to mount (its "
              "client writes the file), is still such a closed directory", [shown(control_rules)] + [shown(s["cid"]) for s in seen])
    else:
        note("(tempfile.mkdtemp of this Python does not close a directory - it is older than 3.12.4: the control, a directory "
             "as harness 1.7 made it, was not available; its rules here: %s)" % shown(control_rules))
    check(inner_rules is not None and inner_rules[1] is True and sorted(inner_rules[2]) == want,
          "mount_dir (Windows): made inside a closed directory, the new directory has the same four rules - they do not "
          "depend on what the parent directory would hand on", inner_rules and [r[:3] for r in inner_rules[2]])
    # The same, read by another program: the checks above read the rules with the harness's own reader (dir_rules).
    # icacls names the accounts in the language of Windows; its flags are the same everywhere.
    fresh = harness.mount_dir("agentic_selftest_mount_")
    try:
        p = subprocess.run(["icacls", fresh], capture_output=True, text=True, errors="replace")
    except OSError as e:
        p = None
        note("(icacls could not be started: %s - the rules were read with the harness's own reader only)" % e)
    finally:
        shutil.rmtree(fresh, ignore_errors=True)
    if p is not None:
        listed = re.findall(r":((?:\([A-Z,]+\))+)[ \t]*$", p.stdout, re.M)
        check(p.returncode == 0 and listed == ["(OI)(CI)(F)"] * 4,
              "mount_dir (Windows): icacls, asked about such a directory, lists four rules as well, each full control for "
              "the directory and what is made in it, none marked inherited", (p.returncode, listed, p.stderr[-200:]))
    elevated = harness.session_elevated()
    said = "this program runs %s" % ("ELEVATED" if elevated else "without elevation")
    check(elevated in (True, False) and iso.describe().endswith("; " + said),
          "mounted directories (Windows): the harness's `isolation:` line ends by saying whether the harness runs elevated "
          "- the record of a start-up check then shows in which kind of session docker opened the probe's directory",
          iso.describe()[-120:])
    note("this selftest %s. NOT checked here: that Docker Desktop opens these directories when the harness is ELEVATED and "
         "Docker Desktop is not - the state of the GPU machine, where the defect showed. A session without elevation "
         "cannot make a directory owned by the Administrators group, and no real docker is asked in this part. Checked "
         "there: the harness's own start-up check (RUN_PLAN.md, \"The command of condition 4 (c)\")"
         % ("runs ELEVATED" if elevated else "runs without elevation"))


def real_docker_state():
    exe = shutil.which("docker")
    if not exe:
        return "none on PATH", "not asked"
    try:
        p = subprocess.run([exe, "version", "--format", "{{.Server.Version}}"], capture_output=True, text=True, timeout=60)
        daemon = "answers (%s)" % p.stdout.strip() if p.returncode == 0 and p.stdout.strip() else "does not answer"
    except (OSError, subprocess.SubprocessError):
        daemon = "does not answer"
    return exe, daemon


def check_real_docker(image, doc, ref_dir):
    """Part R: what part F2-F4 check against the fake, with the real docker and a real image."""
    section("R  --real-docker %s: the container path for real" % image)
    iso = harness.Isolation("docker", image=image)
    try:
        iso.preflight()
    except harness.IsolationError as e:
        check(False, "real docker: the harness's own start-up check passes", e)
        return
    note("isolation: " + iso.describe())
    # Which case of the defect of 2026-12-09 this run can speak for (Windows): docker opened the probe's directory
    # with the harness elevated or not.  The defect showed only with the harness ELEVATED and Docker Desktop not.
    elevated = harness.session_elevated()
    if elevated is not None:
        note("this selftest runs %s: what part R shows about mounted directories holds for a harness started that way. %s"
             % ("ELEVATED" if elevated else "without elevation",
                "That is the case in which the defect of 2026-12-09 showed." if elevated else
                "The case in which the defect of 2026-12-09 showed - the harness elevated, Docker Desktop not - is NOT "
                "covered by this run."))
    battery_s = []
    for t in doc["tests"]:
        try:
            v = harness.run_hidden(t, ms.load_ref(ref_dir, t["id"]), isolation=iso)
            v0 = harness.run_hidden(t, {}, isolation=iso)
        except harness.IsolationError as e:             # e.g. a container slower to start than the battery's limit
            check(False, "real docker: %s - the hidden battery can be run in a container" % t["id"], e)
            continue
        check(v["passed"] and not v0["passed"], "real docker: %s - the reference passes in the container, the untouched "
              "repository fails" % t["id"], (v["reason"], v0["reason"]))
        battery_s.append("%s %.1f of %s" % (t["id"].split("_")[0], v["seconds"], t["hidden"]["timeout_s"]))
    # printed, not judged: wall-clock time of the reference's battery, container start included, against its limit
    note("hidden battery of the reference in a container, seconds from start to end against the wall-clock limit: %s"
         % ("; ".join(battery_s) or "none ran"))
    # How long a container takes from start to end: the limits of run_tests (20 s) and of the hidden battery
    # (20-30 s) include it.  Printed, not judged: it is wall-clock time on whatever else the machine is doing.
    # The directory is handed to the REAL docker as a volume, so it is made as the harness makes its own
    # (until harness 1.7: tempfile.mkdtemp, which docker may not open when this script runs elevated).
    spot = harness.mount_dir("agentic_selftest_start_")
    try:
        took = []
        for _ in range(3):
            res = iso.run(["{python}", "-c", "pass"], spot, 120)
            took.append(res["seconds"])
        note("a container that runs `python -c pass` took %s s from start to end (three in a row; the probe container, the "
             "first of the session, took %.1f s). The limits that include this: run_tests %d s, hidden battery %d s (ag06: %d s)"
             % (", ".join("%.1f" % s for s in took), iso.probe_s, harness.DEFAULT_TEST_TIMEOUT_S,
                min(t["hidden"]["timeout_s"] for t in doc["tests"]), max(t["hidden"]["timeout_s"] for t in doc["tests"])))
    except harness.IsolationError as e:
        check(False, "real docker: a container that runs `python -c pass` can be run", e)
    finally:
        shutil.rmtree(spot, ignore_errors=True)
    # harness 1.8.1 (external audit of 2026-12-11, 3.3.e): the read-only root, on a POSIX host from /proc/self/mountinfo
    check("read-only root file system" in (iso.verified or []),
          "real docker: the probe established the read-only root file system (under --user from /proc/self/mountinfo)",
          iso.verified)
    # harness 1.8.1 (3.3.d): the container's command runs under `timeout -s KILL` inside it, and a harness interrupted
    # while the container runs removes it by name before the exception goes on
    name = "agentic_selftest_ctrlc_" + uuid.uuid4().hex[:12]
    spot = harness.mount_dir("agentic_selftest_ctrlc_")
    real_wait = subprocess.Popen.wait
    seen = {}

    def interrupted(self, timeout=None):
        if timeout == 77 and "cmd" not in seen:
            seen["cmd"] = None
            deadline = time.time() + 60
            while time.time() < deadline:
                p = subprocess.run([iso.docker, "inspect", "--format", "{{json .Path}} {{json .Args}}", name],
                                   capture_output=True, text=True, timeout=60)
                if p.returncode == 0 and p.stdout.strip():
                    seen["cmd"] = p.stdout.strip()
                    break
                time.sleep(0.5)
            raise KeyboardInterrupt
        return real_wait(self, timeout)
    subprocess.Popen.wait = interrupted
    try:
        try:
            iso._container(spot, [iso.container_python, "-c", "import time; time.sleep(600)"], 77, name=name)
            got = "returned"
        except KeyboardInterrupt:
            got = "KeyboardInterrupt"
        except harness.IsolationError as e:
            got = "IsolationError: %s" % e
    finally:
        subprocess.Popen.wait = real_wait
        shutil.rmtree(spot, ignore_errors=True)
    left = subprocess.run([iso.docker, "ps", "-a", "--filter", "name=" + name, "--format", "{{.Names}}"],
                          capture_output=True, text=True, timeout=60).stdout.split()
    for n in left:
        subprocess.run([iso.docker, "rm", "-f", n], capture_output=True, text=True, timeout=60)
    want = '"timeout" ["-s","KILL","%d",' % (78 + harness.CONTAINER_KILL_GRACE_S)
    check(got == "KeyboardInterrupt" and not left and (seen.get("cmd") or "").replace(" ", "").startswith(want.replace(" ", "")),
          "real docker: the container's command ran under timeout -s KILL %d, and Ctrl-C while it ran removed the "
          "container before the exception went on" % (78 + harness.CONTAINER_KILL_GRACE_S), (got, seen.get("cmd"), left))
    t1 = copy.deepcopy(doc["tests"][0])
    t1["visible_timeout_s"] = 60            # generous: this part is about what a test can reach, not about speed
    escape = ("import socket, unittest\n\n\nclass Escape(unittest.TestCase):\n"
              "    def test_no_write_outside(self):\n        with self.assertRaises(OSError):\n            open('/outside_the_repo.txt', 'w')\n"
              "    def test_only_loopback(self):\n        self.assertEqual([n for _, n in socket.if_nameindex() if n != 'lo'], [])\n")
    ws = harness.Workspace(t1["files"])
    try:
        try:
            text0, res0 = harness.run_visible_tests(t1, ws, isolation=iso)
            before = re.search(r"^Ran (\d+) tests? in", text0, re.M)
            with open(os.path.join(ws.root, "tests", "test_escape.py"), "w") as f:
                f.write(escape)
            text, res = harness.run_visible_tests(t1, ws, isolation=iso)
            check(before is not None and escape_tests_passed(text, res, int(before.group(1))),
                  "real docker: a visible test cannot write outside the working copy and sees no network interface but "
                  "loopback - the two escape tests RAN (the command was not ended by the wall clock, unittest counts two "
                  "tests more than without them) and neither failed", (text0[-200:], text[-600:]))
            os.remove(os.path.join(ws.root, "tests", "test_escape.py"))
            with open(os.path.join(ws.root, "tests", "test_hang.py"), "w") as f:
                f.write("import time\nwhile True:\n    time.sleep(0.05)\n")
            t1["visible_timeout_s"] = 15
            text, res = harness.run_visible_tests(t1, ws, isolation=iso)
            left = subprocess.run([iso.docker, "ps", "-a", "--filter", "name=agentic_", "--format", "{{.Names}}"],
                                  capture_output=True, text=True, timeout=60).stdout.split()
            check(text.startswith("TIMEOUT") and not left, "real docker: a hanging test is ended at the limit and no container "
                  "of the harness is left behind", (text[:80], left))
        except harness.IsolationError as e:
            check(False, "real docker: the escape test and the hanging test can be run in containers", e)
    finally:
        ws.cleanup()


def escape_tests_passed(text, res, ran_before):
    """Part R's reading of a run_tests result after tests/test_escape.py (two tests) was added to a
    working copy whose visible tests numbered `ran_before`: True only on evidence that both tests
    RAN and neither failed - the command was not ended by the wall clock, unittest reports exactly
    two tests more, and neither test is named among the failures.  (Until harness 1.5 the check
    was "neither name appears in the output", which also holds when the container needed longer
    than the limit to start, or when the test file could not be imported.)"""
    ran = re.search(r"^Ran (\d+) tests? in", text or "", re.M)
    return (not res.get("timed_out") and res.get("exit") is not None and ran is not None
            and int(ran.group(1)) == ran_before + 2
            and "test_no_write_outside" not in text and "test_only_loopback" not in text)


# ---- G: unfinished generations, the cell rule, the calls column ---------------------------------
def check_unfinished(doc, index, tests_file):
    tests = doc["tests"]
    ref_dir = harness.ref_path(tests_file)
    t1, t2 = tests[0], tests[1]
    sol1 = ms.load_ref(ref_dir, t1["id"])
    lab = Lab()
    tmp = tempfile.mkdtemp(prefix="agentic_selftest_unf_")
    try:
        section("G1 a generation that did not finish fails the run, whatever its files are")
        fix = ms.edit_script(sol1, run_tests=False)[:-1]          # list, read the spec, write the reference files
        endings = [
            ("cap", "token_budget", fix + [{"content": "All fixed, as the specification", "finish_reason": "length", "tokens": 40000}], {},
             "unfinished generation: token budget"),
            ("length", "length_cut", fix + [{"content": "All fixed, as the specification", "finish_reason": "length", "tokens": 50}], {},
             "unfinished generation: engine 'length'"),
            ("aborted", "engine_abort", fix + [{"content": "All fixed, as the specification sa", "abort": True}], {},
             "unfinished generation: engine abort"),
            ("aborted", "engine_abort", fix + [{"content": "All fixed, as the specification sa", "abort": True, "no_usage": True}], {},
             "unfinished generation: engine abort"),
            ("wall_clock", "wall_clock_cut", fix + [{"content": "late", "sleep": 20}], {"wall_s": 8},
             "unfinished generation: wall clock"),
        ]
        cut_rows = []
        for kind, ended, script, kw, begins in endings:
            row, tr, reqs = lab.run(t1, script, **kw)
            m = row["meta"]
            g = checker.grade_one(t1, row["response"], row)
            g_trust = checker.grade_one(t1, row["response"], row, replay=False)
            check(m["ended_by"] == ended and m["unfinished"] == kind == harness.stop_kind(row) and m["hidden"]["passed"]
                  and sorted(m["final_files"]) == sorted(sol1),
                  "unfinished [%s]: the run wrote the reference files (the hidden battery passes on them) and its last "
                  "generation was cut - ended_by %s" % (kind, ended), (m["ended_by"], m["unfinished"], m["hidden"]["reason"]))
            check(not row["passed"] and not g[0] and g[1].startswith(begins) and "a FAIL whatever the files are" in g[1]
                  and "the harness recorded for the files: hidden battery" in g[1] and not g_trust[0] and g_trust[1] == g[1],
                  "unfinished [%s]: FAIL in the harness's own verdict and in checker.grade_one (replayed or not), and the "
                  "reason names the kind (old: PASS - the files decided)" % kind, g[1][:200])
            cut_rows.append(row)
        row, tr, reqs = lab.run(t1, fix + [{"content": "All fixed."}])
        check(row["passed"] and checker.grade_one(t1, "", row)[0] and row["meta"]["unfinished"] is None,
              "unfinished: (the same run with a final message that ended by itself passes)", row["meta"]["hidden"])
        good_row = row
        # a call that happens to parse in a generation the engine cut BEFORE the budget was spent
        row, tr, reqs = lab.run(t1, [{"tool_calls": [ms.call("list_files", path=".")]},
                                     {"tool_calls": [ms.call("write_file", path="half.txt", content="written by a cut generation")],
                                      "finish_reason": "length", "tokens": 60},
                                     {"content": "never reached"}])
        check(row["meta"]["ended_by"] == "length_cut" and row["meta"]["tool_calls"] == 1 and row["meta"]["tool_calls_not_executed"] == 1
              and "half.txt" not in row["meta"]["final_files"] and len(reqs) == 2 and not row["passed"],
              "unfinished: a tool call found in a generation the engine cut with 'length' is NOT executed and the run ends "
              "(old: with budget left the call was executed and the loop went on)",
              (row["meta"]["ended_by"], row["meta"]["tool_calls"], sorted(row["meta"]["final_files"]), len(reqs)))
        row, tr, reqs = lab.run(t1, fix + [{"tool_calls": [ms.call("run_tests")], "abort": True}, {"content": "never reached"}])
        check(row["meta"]["ended_by"] == "engine_abort" and row["meta"]["test_runs"] == [] and not row["passed"]
              and row["meta"]["tool_calls"] == len(fix) and scoring.stop_kind(row) is None and harness.stop_kind(row) == "aborted",
              "unfinished: an abort in a LATER turn is recorded by the run (meta.ended_by) - bench/scoring.py alone cannot "
              "see it in a row that sums the tokens of earlier turns, harness.stop_kind does",
              (row["meta"]["ended_by"], scoring.stop_kind(row), harness.stop_kind(row)))

        section("G2 harness.stop_kind against bench/scoring.py stop_kind")
        base = {"tier": "agentic", "model": "m", "test_id": t1["id"], "ok_http": True, "response": "done", "eval_count": 100,
                "meta": {"max_tokens": 32000, "ended_by": "final_answer", "done_reason": "stop"}}

        def variant(row=None, **meta):
            out = dict(base, **(row or {}))
            out["meta"] = None if meta.get("_none") else {k: v for k, v in dict(base["meta"], **meta).items() if v != "_drop"}
            return out
        shapes = [
            variant(), variant({"eval_count": 31999}), variant({"eval_count": 32000}), variant({"eval_count": 40000}),
            variant({"eval_count": "32000"}), variant({"eval_count": 25000}, num_predict="20000"),
            variant({"eval_count": 25000}, num_predict="not a number"), variant({"eval_count": 25000}, n_predict=25000),
            variant(done_reason="length"), variant(done_reason=" LENGTH "), variant({"done_reason": "length"}, done_reason="stop"),
            variant({"eval_count": 0}, done_reason="_drop"), variant({"eval_count": None}, done_reason="_drop"),
            variant({"eval_count": 0}, done_reason=""), variant({"eval_count": 0}), variant({"eval_count": "abc"}, done_reason="_drop"),
            variant({"eval_count": 0, "response": ""}, done_reason="_drop"),
            variant({"eval_count": 0, "response": "ERROR: timeout"}, done_reason="_drop"),
            variant({"eval_count": 0, "ok_http": False, "response": "ERROR: connection refused"}, done_reason="_drop"),
            variant({"eval_count": 5}, _none=True), variant({"eval_count": None}, _none=True),
            variant(ended_by="tool_call_limit"), variant(ended_by="empty_turn"), variant(ended_by="wall_clock"),
        ]
        differ = [(r, harness.stop_kind(r), scoring.stop_kind(r)) for r in shapes if harness.stop_kind(r) != scoring.stop_kind(r)]
        kinds = sorted({str(harness.stop_kind(r)) for r in shapes})
        check(not differ and kinds == ["None", "aborted", "cap", "length"],
              "stop_kind: on %d row shapes whose meta.ended_by names no unfinished ending, harness.stop_kind (no import of "
              "the benchmark) gives what bench/scoring.py stop_kind gives - cap, length, aborted or finished" % len(shapes), differ[:3])
        own = [(variant({"eval_count": 32000}, ended_by="token_budget", done_reason="length"), "cap"),
               (variant({"eval_count": 32040}, ended_by="token_budget", done_reason="tool_calls"), "cap"),
               (variant(ended_by="length_cut", done_reason="length"), "length"),
               (variant(ended_by="length_cut", done_reason="_drop"), "length"),       # a row of harness 1.3: no done_reason
               (variant(ended_by="engine_abort", done_reason=None), "aborted"),
               (variant(ended_by="wall_clock_cut", done_reason=None), "wall_clock"),
               (variant({"eval_count": 32000}, ended_by="wall_clock_cut", done_reason=None), "cap")]
        wrong = [(r["meta"], harness.stop_kind(r)) for r, want in own if harness.stop_kind(r) != want]
        disagree = [(r["meta"], harness.stop_kind(r), scoring.stop_kind(r)) for r, _ in own
                    if scoring.stop_kind(r) not in (None, harness.stop_kind(r))]
        check(not wrong and not disagree,
              "stop_kind: the run's own endings add what one summed token count cannot show (abort or 'length' after earlier "
              "turns, the wall clock); where bench/scoring.py names a kind for such a row, it is the same kind", (wrong, disagree))
        real = cut_rows + [good_row]
        check(all(scoring.stop_kind(r) in (None, harness.stop_kind(r)) for r in real)
              and [scoring.stop_kind(r) for r in real] == ["cap", "length", None, None, None, None],
              "stop_kind: on the rows the harness just wrote, bench/scoring.py sees the budget and the 'length' stop itself "
              "(meta.max_tokens, meta.done_reason) and nothing it sees contradicts the harness",
              [(harness.stop_kind(r), scoring.stop_kind(r)) for r in real])

        section("G3 the cell rule with and without bench/scoring.py; mixed cells; the calls column")
        def as_cell(row, model, sample, **meta):
            return dict(row, model=model, sample=sample, meta=dict(row["meta"], **meta))
        err_row = {"tier": "agentic", "model": "mix", "test_id": t1["id"], "sample": 6, "ok_http": False, "eval_count": 0,
                   "response": "ERROR: connection refused", "meta": {"hidden": None, "ended_by": "http_error"}}
        noop_row, _, _ = lab.run(t2, ms.edit_script({}, run_tests=False, summary="Nothing to do."))
        sol2 = ms.load_ref(ref_dir, t2["id"])
        pass2, _, _ = lab.run(t2, ms.edit_script(sol2))
        rows = [as_cell(good_row, "mix", 1, tool_calls=3)]
        rows += [as_cell(r, "mix", k) for k, r in enumerate(cut_rows, 2)]                  # samples 2..6: cap, length, aborted x2, wall clock
        rows += [dict(err_row, sample=7), as_cell(good_row, "mix", 7, tool_calls=20),         # a stand failure, then its resume
                 dict(err_row, sample=8),                                                      # a sample that only ever failed on the stand
                 as_cell(good_row, "mix", 1, tool_calls=19)]                                   # a duplicate of sample 1: not counted
        rows += [as_cell(pass2, "mix", k, tool_calls=n) for k, n in ((1, 5), (2, 9), (3, 12))]
        rows += [as_cell(noop_row, "idle", k) for k in (1, 2, 3)]
        rows += [as_cell(good_row, "steady", k, tool_calls=n) for k, n in ((1, 4), (2, 6), (3, 20))]
        with_mod = checker.score(tests, rows, use_scoring=True)
        without = checker.score(tests, rows, use_scoring=False)

        def flat(table):
            return {(m, t): {k: c[k] for k in ("frac", "passed", "k", "reason", "retry", "attempts", "truncated", "unfinished", "calls")}
                    for m, per in table.items() for t, c in per.items()}
        same_rows = all([id(r) for r in with_mod[m][t]["rows"]] == [id(r) for r in without[m][t]["rows"]] and
                        with_mod[m][t]["row"] is without[m][t]["row"] for m in with_mod for t in with_mod[m])
        mix = with_mod["mix"][t1["id"]]
        check(flat(with_mod) == flat(without) and same_rows and sorted(with_mod) == ["idle", "mix", "steady"],
              "cell rule: the same rows scored through scoring.score_cell of bench/scoring.py and through the checker's own "
              "copy give the same cells - score, sample count, shown row, reasons, unfinished kinds, calls",
              [k for k in flat(with_mod) if flat(with_mod)[k] != flat(without).get(k)])
        check(mix["k"] == 8 and abs(mix["frac"] - 2 / 8) < 1e-9 and mix["attempts"] == 10
              and mix["unfinished"] == [None, "cap", "length", "aborted", "aborted", "wall_clock", None, None]
              and mix["truncated"] and mix["calls"] == [3] + [r["meta"]["tool_calls"] for r in cut_rows] + [20],
              "cell rule: 8 samples - 1 pass, 5 unfinished generations (each a failed sample although its files pass), a "
              "stand failure scored on the row that resumed it, a sample that only failed on the stand - score 2/8; the "
              "duplicate of sample 1 is not counted", (mix["k"], mix["frac"], mix["unfinished"], mix["calls"]))
        legacy_row = {k: v for k, v in good_row.items() if k != "sample"}
        mixed = rows + [dict(legacy_row, model="muddle"), as_cell(good_row, "muddle", 1)]
        raised = []
        for use in (True, False):
            try:
                checker.score(tests, mixed, use_scoring=use)
                raised.append(None)
            except checker.MixedCell as e:
                raised.append(str(e))
        errors_a, errors_b = {}, {}
        table_a = checker.score(tests, mixed, use_scoring=True, errors=errors_a)
        table_b = checker.score(tests, mixed, use_scoring=False, errors=errors_b)
        check(all(r and "sample index next to rows without one" in r for r in raised) and raised[0] == raised[1]
              and errors_a == errors_b == {"muddle": {t1["id"]: raised[0]}} and "muddle" not in table_a and "muddle" not in table_b
              and flat(table_a) == flat(with_mod),
              "mixed cell: rows with a sample index next to rows without one are an ERROR with and without bench/scoring.py - "
              "raised by default, or collected and left out of the result; never scored", (raised, errors_a))
        # the command line, in the suite directory and in a copy that has no benchmark around it
        res_file, res_mixed = os.path.join(tmp, "cells.jsonl"), os.path.join(tmp, "cells_mixed.jsonl")
        for path, data in ((res_file, rows), (res_mixed, mixed)):
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                for r in data:
                    f.write(json.dumps(r) + "\n")
        alone = os.path.join(tmp, "elsewhere", "suite_copy", "agentic")
        os.makedirs(alone)
        for name in ("harness.py", "checker.py"):
            shutil.copy(os.path.join(HERE, name), alone)
        shutil.copy(tests_file, os.path.join(alone, "the_tests.json"))

        def chk(where, results, tests_arg, csv_name, *extra):
            # --arm all: the rows above come from harness.Config's default, which sends no sampler field
            return subprocess.run([sys.executable, "-B", os.path.join(where, "checker.py"), tests_arg, results, "--arm", "all",
                                   "--csv", os.path.join(tmp, csv_name)] + ISO_ARGS + list(extra),
                                  capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=tmp)

        def body(text):
            return [ln for ln in text.splitlines() if ln.startswith(("| ", "|---", "unfinished generations of", "an unfinished"))]
        here_p = chk(HERE, res_file, tests_file, "here.csv")
        alone_p = chk(alone, res_file, os.path.join(alone, "the_tests.json"), "alone.csv")
        with open(os.path.join(tmp, "here.csv"), encoding="utf-8") as f:
            csv_here = f.read()
        with open(os.path.join(tmp, "alone.csv"), encoding="utf-8") as f:
            csv_alone = f.read()
        check(here_p.returncode == 0 and alone_p.returncode == 0 and body(here_p.stdout) == body(alone_p.stdout) and csv_here == csv_alone
              and len(body(here_p.stdout)) >= 7,
              "CLI: checker.py prints the same table and writes the same CSV from the suite directory and from a copy of the "
              "suite with no bench/scoring.py above it", (here_p.returncode, alone_p.returncode, here_p.stderr[-300:], alone_p.stderr[-300:]))
        check(("scoring rules %s" % scoring.PROTOCOL_VERSION) in here_p.stdout and "this checker's own copy of scoring.score_cell" in alone_p.stdout
              and "scoring rules v" not in alone_p.stdout and "protocol v2" not in alone_p.stdout + here_p.stdout,
              "CLI: the copy says that it applied its own copy of the cell rule and names no version of the scoring rules; "
              "in the suite directory the version is bench/scoring.py's (%s)" % scoring.PROTOCOL_VERSION,
              [ln for ln in alone_p.stdout.splitlines() if ln.startswith("cell rule")])
        line = {ln.split("|")[1].strip(): [c.strip() for c in ln.strip("|").split("|")] for ln in body(here_p.stdout)
                if ln.startswith("| ") and not ln.startswith("| model")}
        import statistics
        mix_calls = mix["calls"] + [5, 9, 12]
        check(line["steady"][-4:] == ["1.00", "6", "1 of 3", "1/6"] and line["idle"][-4:-1] == ["0.00", "2", "0 of 3"]
              and line["mix"][-3] == "%g" % statistics.median(mix_calls)
              and line["mix"][-2] == "1 of %d" % len(mix_calls) and line["mix"][1] == "2/8" and line["mix"][2] == "3/3",
              "CLI: the table shows per model the MEDIAN number of tool calls its scored runs used and how many runs reached "
              "the limit of 20 (steady: 4, 6, 20 -> median 6, 1 of 3)", {k: v[-4:] for k, v in line.items()})
        cut_line = [ln for ln in here_p.stdout.splitlines() if ln.startswith("unfinished generations of mix")]
        check(len(cut_line) == 1 and "1 x token budget" in cut_line[0] and "1 x engine 'length'" in cut_line[0]
              and "2 x engine abort" in cut_line[0] and "1 x wall clock" in cut_line[0],
              "CLI: below the table the unfinished generations of a model are counted by kind", cut_line)
        here_m = chk(HERE, res_mixed, tests_file, "here_m.csv")
        alone_m = chk(alone, res_mixed, os.path.join(alone, "the_tests.json"), "alone_m.csv")
        row_m = [ln for ln in here_m.stdout.splitlines() if ln.startswith("| muddle |")]
        check(here_m.returncode == 3 and alone_m.returncode == 3 and body(here_m.stdout) == body(alone_m.stdout)
              and len(row_m) == 1 and row_m[0].startswith("| muddle | ERROR | - |") and "| - | - | - | 0/6 |" in row_m[0]
              and ("ERROR muddle / %s: NOT SCORED and in no mean" % t1["id"]) in here_m.stderr
              and ("ERROR muddle / %s: NOT SCORED and in no mean" % t1["id"]) in alone_m.stderr
              and [ln for ln in body(here_m.stdout) if "muddle" not in ln] == body(here_p.stdout),
              "CLI: a mixed cell is listed as an ERROR on stderr, shown as ERROR in the table, is in no mean, and the exit "
              "code is 3 - in the suite directory and in the copy; every other cell is scored as before",
              (here_m.returncode, alone_m.returncode, row_m, here_m.stderr[-300:]))
        # Rows without a verdict (review of harness 1.4: such rows kept the verdict the harness had recorded - a row with
        # another instance fingerprint, without final_files or with a truncated snapshot scored 1/1, exit code 0).
        def edited(model, drop=(), **meta):
            return dict(good_row, model=model, sample=1,
                        meta={k: v for k, v in dict(good_row["meta"], **meta).items() if k not in drop})
        odd_rows = [edited("other-set", instance="0123456789abcdef", instance_set="live", seed="live"),
                    edited("no-files", drop=("final_files",)), edited("cut-snapshot", final_files_truncated=True),
                    edited("no-print", drop=("instance",)), edited("no-record", drop=("hidden",)), edited("fine")]
        verdicts = {r["model"]: (checker.grade_one(t1, "", r), checker.grade_one(t1, "", r, replay=False)) for r in odd_rows}
        check(all(not verdicts[m][0][0] and verdicts[m][0][1].startswith("NO VERDICT, so no pass: ")
                  for m in ("other-set", "no-files", "cut-snapshot", "no-print"))
              and "[not accepted - the harness recorded: hidden battery" in verdicts["no-files"][0][1]
              and verdicts["no-record"][0][0] and verdicts["fine"][0][0],
              "no verdict: when a replay is asked for, grade_one never passes a row that cannot be replayed - one produced "
              "from another instance of the task, without final_files, with a truncated snapshot, without an instance "
              "fingerprint - whatever verdict the row itself records (harness 1.4: PASS, 'harness verdict, not replayed')",
              {m: v[0][1][:70] for m, v in verdicts.items()})
        check(not verdicts["other-set"][1][0] and verdicts["other-set"][1][1].startswith("NO VERDICT")
              and not verdicts["no-record"][1][0] and "no recorded verdict" in verdicts["no-record"][1][1]
              and all(verdicts[m][1][0] and "not replayed: replay disabled" in verdicts[m][1][1]
                      for m in ("no-files", "cut-snapshot", "no-print", "fine")),
              "no verdict: with replay=False (--trust) the recorded verdict of a row of THIS instance is what was asked for "
              "and is taken; a row of another instance of the task has no verdict about this one, and a row without a "
              "recorded verdict has none at all", {m: v[1][1][:70] for m, v in verdicts.items()})
        raised = {}
        for replay in (True, False):
            try:
                checker.score(tests, odd_rows, replay=replay)
                raised[replay] = None
            except checker.NoVerdictCell as e:
                raised[replay] = str(e)
        err_replay, err_trust = {}, {}
        tab_replay = checker.score(tests, odd_rows, errors=err_replay)
        tab_trust = checker.score(tests, odd_rows, replay=False, errors=err_trust)
        tab_copy = checker.score(tests, odd_rows, errors={}, use_scoring=False)
        check(all(raised.values()) and sorted(err_replay) == ["cut-snapshot", "no-files", "no-print", "other-set"]
              and sorted(tab_replay) == ["fine", "no-record"] and sorted(tab_copy) == ["fine", "no-record"]
              and sorted(err_trust) == ["no-record", "other-set"] and sorted(tab_trust) == ["cut-snapshot", "fine", "no-files", "no-print"]
              and all(c[t1["id"]]["frac"] == 1.0 for c in tab_trust.values())
              and "have no verdict" in err_replay["other-set"][t1["id"]] and issubclass(checker.MixedCell, checker.UnscoredCell),
              "no verdict: checker.score does not score a cell with such a sample - it raises NoVerdictCell, or records the "
              "cell in `errors` and leaves it out of the result, with and without bench/scoring.py",
              (raised, sorted(err_replay), sorted(err_trust)))
        odd_file = os.path.join(tmp, "odd.jsonl")
        with open(odd_file, "w", encoding="utf-8", newline="\n") as f:
            for r in odd_rows:
                f.write(json.dumps(r) + "\n")
        odd_p = chk(HERE, odd_file, tests_file, "odd.csv")
        odd_alone = chk(alone, odd_file, os.path.join(alone, "the_tests.json"), "odd_alone.csv")
        odd_t = subprocess.run([sys.executable, "-B", os.path.join(HERE, "checker.py"), tests_file, odd_file, "--arm", "all", "--trust"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=tmp)

        def cells_of(text):
            return {ln.split("|")[1].strip(): ln.split("|")[2].strip() for ln in text.splitlines()
                    if ln.startswith("| ") and not ln.startswith("| model")}
        check(odd_p.returncode == 3 and odd_alone.returncode == 3 and body(odd_p.stdout) == body(odd_alone.stdout)
              and cells_of(odd_p.stdout) == {"fine": "1/1", "no-record": "1/1", "other-set": "ERROR", "no-files": "ERROR",
                                             "cut-snapshot": "ERROR", "no-print": "ERROR"}
              and odd_p.stderr.count("NOT SCORED and in no mean") == 4
              and "WARNING: 1 row(s) were produced from ANOTHER INSTANCE SET than" in odd_p.stdout
              and "ERROR: 4 cell(s) were NOT SCORED" in odd_p.stderr,
              "CLI: checker.py shows a cell whose row cannot be replayed as ERROR, leaves it out of every mean, names it on "
              "stderr and ends with exit code 3 - in the suite directory and in the copy (harness 1.4: 1/1 from the recorded "
              "verdict, exit code 0)", (odd_p.returncode, cells_of(odd_p.stdout), odd_p.stderr[-400:]))
        check(odd_t.returncode == 3 and cells_of(odd_t.stdout) == {"fine": "1/1", "no-files": "1/1", "cut-snapshot": "1/1",
                                                                   "no-print": "1/1", "other-set": "ERROR", "no-record": "ERROR"},
              "CLI: checker.py --trust takes the recorded verdicts of rows of this instance set; a row of another set and a "
              "row without a recorded verdict are ERROR cells there too", (odd_t.returncode, cells_of(odd_t.stdout), odd_t.stderr[-300:]))
        section("G4 a row that names no budget; a damaged row; a sample index that is no whole number; the stamp of the tests file")
        # (1) stop_kind(row, test): a row that names NO token budget is held to the budget of its test, as the four
        # single-turn checkers hold theirs. Until harness 1.6 stop_kind had no test to fall back on: such a run passed
        # checker.py however many tokens it had spent, and bench/v2/aggregate.py unranked the model instead.
        budget = t1["budget_tokens"]
        no_budget = lambda tokens: dict(good_row, model="no-budget", eval_count=tokens,
                                        meta={k: v for k, v in good_row["meta"].items() if k != "max_tokens"})
        over, under = no_budget(budget + 500), no_budget(budget - 1)
        g_over, g_under = checker.grade_one(t1, "", over), checker.grade_one(t1, "", under)
        check(harness.stop_kind(over) is None and harness.stop_kind(over, t1) == "cap" and harness.stop_kind(no_budget(budget), t1) == "cap"
              and harness.stop_kind(under, t1) is None and harness.stop_kind(good_row, t1) is None
              and harness.stop_kind(dict(good_row, eval_count=budget + 500, meta=dict(good_row["meta"], max_tokens=2 * budget)), t1) is None,
              "stop_kind(row, test): a row that names no budget is cut at the budget of its TEST (%d); a row that names "
              "one is held to the one it names; without a test there is nothing to hold it to" % budget,
              (harness.stop_kind(over), harness.stop_kind(over, t1), harness.stop_kind(under, t1)))
        check(not g_over[0] and g_over[1].startswith("unfinished generation: token budget") and g_under[0]
              and not checker.grade_one(t1, "", over, replay=False)[0],
              "no budget named: a run that spent the test's budget is an unfinished generation and FAILS in checker.grade_one, "
              "replayed or not (harness 1.5: PASS - the files decided); one token below the budget it passes", (g_over[1][:90], g_under[1][:60]))
        cells_nb = checker.score(tests, [dict(over, sample=1), dict(under, sample=2)], use_scoring=False)["no-budget"][t1["id"]]
        cells_nb2 = checker.score(tests, [dict(over, sample=1), dict(under, sample=2)], use_scoring=True)["no-budget"][t1["id"]]
        check(cells_nb["unfinished"] == ["cap", None] == cells_nb2["unfinished"] and cells_nb["frac"] == 0.5 == cells_nb2["frac"]
              and cells_nb["truncated"], "no budget named: the cell says so too - unfinished ['cap', None], score 1/2",
              (cells_nb["unfinished"], cells_nb["frac"]))
        # (2) a damaged row: a token count or a recorded budget that is not a whole number
        hurt = [("eval_count '48,000'", dict(good_row, eval_count="48,000")), ("eval_count 900.5", dict(good_row, eval_count=900.5)),
                ("eval_count 'abc'", dict(good_row, eval_count="abc")), ("eval_count '900.0' as text", dict(good_row, eval_count="900.0")),
                ("meta.max_tokens '32k'", dict(good_row, meta=dict(good_row["meta"], max_tokens="32k"))),
                ("meta.num_predict a list", dict(good_row, meta=dict(good_row["meta"], num_predict=[1])))]
        got = [(label, harness.damaged(r), checker.grade_one(t1, "", r), checker.grade_one(t1, "", r, replay=False)) for label, r in hurt]
        check(all(bad and v == (False, "damaged row: %s - whether the generation finished cannot be told" % bad) == w
                  for _, bad, v, w in got) and checker.damaged is harness.damaged,
              "damaged row: a row whose token count or recorded budget is not a whole number (%d spellings) FAILS by name in "
              "checker.grade_one, replayed or not, although its files pass (harness 1.5: graded as a finished run - PASS)"
              % len(hurt), [(label, bad, v) for label, bad, v, _ in got if not bad or v[0]][:3])
        whole = [dict(good_row, eval_count="900"), dict(good_row, eval_count=900.0), dict(good_row, meta=dict(good_row["meta"], max_tokens="32000")),
                 good_row, {"ok_http": False, "response": "ERROR: x", "eval_count": 0, "meta": {}}]
        check(all(harness.damaged(r) is None for r in whole) and harness.damaged(None) is None and checker.grade_one(t1, "", whole[0])[0],
              "damaged row: a whole number written as text or as a float is a whole number - such a row is graded",
              [harness.damaged(r) for r in whole])
        # (2a) a token count BELOW ZERO (finding 3.1 of the external review of 2026-12-09): a whole number, and no count
        # an engine gave; 0 stays a count. Until that day harness.damaged answered nothing for it - and scoring_view,
        # which checker.score and bench/v2/aggregate.py put between the stored row and damaged(), wrote an estimated
        # count of 1 over -5, 0.5 and false for a run that did work, so the cell of such a row was scored.
        below_zero = (-1, -5, "-5", -1.0, " -5 ")
        got = [(v, harness.damaged(r), checker.grade_one(t1, "", r), checker.grade_one(t1, "", r, replay=False))
               for v, r in ((v, dict(good_row, eval_count=v)) for v in below_zero)]
        check(all(bad == "eval_count %r is negative" % (v,)
                  and g == (False, "damaged row: %s - whether the generation finished cannot be told" % bad) == w for v, bad, g, w in got)
              and all(harness.damaged(dict(good_row, eval_count=v)) is None for v in (0, "0", 0.0, "-0", -0.0)),
              "damaged row: a token count below zero (-1, -5, '-5', -1.0) makes the row DAMAGED, named 'eval_count <value> is "
              "negative' - it fails by that name in checker.grade_one, replayed or not, although its files pass; a count of "
              "zero is a count", [(v, bad, g) for v, bad, g, _ in got if bad != "eval_count %r is negative" % (v,) or g[0]][:3])
        seen = [(v, harness.scoring_view(dict(good_row, eval_count=v))) for v in below_zero + (0.5, -0.5, False, "abc")]
        check(all(view.get("eval_count") == v and type(view.get("eval_count")) is type(v) and harness.damaged(view) for v, view in seen)
              and harness.scoring_view(dict(good_row, eval_count=0))["eval_count"] == 1,
              "damaged row: scoring_view returns a damaged row as it is stored - its count is not replaced by an estimate, so "
              "damaged() names the row after the view as before it (until 2026-12-09 the view wrote 1 over -5, 0.5 and false "
              "for a run that did work); the zero count of such a run is still estimated",
              [(v, view.get("eval_count"), harness.damaged(view)) for v, view in seen
               if view.get("eval_count") != v or type(view.get("eval_count")) is not type(v) or not harness.damaged(view)][:3])
        raised_z = []
        for v in (-5, 0.5, False):
            try:
                checker.score(tests, [dict(good_row, model="below-zero", sample=1, eval_count=v)])
                raised_z.append(None)
            except checker.DamagedCell as e:
                raised_z.append(str(e))
        check(all(r and "is damaged (eval_count " in r for r in raised_z) and "is damaged (eval_count -5 is negative)" in (raised_z[0] or ""),
              "damaged row: ... and checker.score does not score the cell of such a run (DamagedCell; until 2026-12-09 it "
              "scored it: the count it was shown was the estimate)", raised_z)
        # (2b) a recorded budget that is not POSITIVE (fourth external review, 3.4): -1, 0, "-1", -1.0 under each of the
        # three keys - "no limit" in the engines' terms. Harness 1.6 compared the token count with -1 and called every
        # such row cut at the cap; a zero fell back to the budget of the test without a word. Now: a damaged row.
        unlimited = [(key, value) for key in ("num_predict", "n_predict", "max_tokens") for value in (-1, 0, "-1", -1.0)]
        got = []
        for key, value in unlimited:
            r = dict(good_row, meta=dict(good_row["meta"], **{key: value}))
            spent = dict(r, eval_count=budget + 500)
            got.append((key, value, harness.damaged(r), checker.grade_one(t1, "", r), checker.grade_one(t1, "", r, replay=False),
                        [harness.stop_kind(x, t) for x in (r, spent) for t in (None, t1)]))
        odd_u = [(key, value, bad, v, kinds) for key, value, bad, v, w, kinds in got
               if bad != "meta.%s %r is not a positive budget" % (key, value)
               or not (v == (False, "damaged row: %s - whether the generation finished cannot be told" % bad) == w)
               or kinds != [None] * 4]
        check(len(got) == 12 and not odd_u,
              "damaged row: a recorded budget that is not positive (-1, 0, '-1', -1.0 under num_predict, n_predict and "
              "max_tokens) makes the row DAMAGED - it fails by name in checker.grade_one, replayed or not; stop_kind compares "
              "its token count with nothing, neither with that number nor with the budget of the test (harness 1.6: every "
              "such row was 'cut at the cap')", odd_u[:3])
        try:
            checker.score(tests, [dict(good_row, model="nolimit", sample=1, meta=dict(good_row["meta"], max_tokens=-1))])
            raised_u = None
        except checker.DamagedCell as e:
            raised_u = str(e)
        check(raised_u is not None and "is damaged (meta.max_tokens -1 is not a positive budget)" in raised_u,
              "damaged row: ... and checker.score does not score its cell (DamagedCell)", raised_u)
        # (2c) a number that is no count of tokens, where a count or a budget should stand (the pass of 2026-12-09). The rule of the five v2 checkers: a whole number is a count or a budget only below
        # harness.COUNT_LIMIT (10**12) in magnitude, and text is one when it holds at most 12 of the digits 0-9 with an
        # optional sign and blanks around them. Until that pass the harness had no bound: it took 10**12 for a budget,
        # a recorded budget of 400 digits ended harness.damaged with an OverflowError and checker.py with a traceback,
        # and the text "\x1f48\x1f" ended it with a ValueError. Every row is put through json, as a file hands it over.
        limit = 10 ** 12
        no_count = (limit, limit + 1, -limit, 2 ** 63, -(2 ** 63), 10 ** 400, -(10 ** 400), 1e12, 1e300, -1e300,
                    float("inf"), float("-inf"), float("nan"), "9" * 13, "1" + "0" * 12, "9" * 400, "-" + "9" * 400, "9" * 5000,
                    "\x1f48\x1f", "\xa048\xa0", "\u0664\u0668", "Infinity", "NaN")
        show = lambda v: repr(v) if len(repr(v)) <= 24 else "%s... (%d characters)" % (repr(v)[:8], len(repr(v)))
        odd_c = []
        for value in no_count:
            for where in ("eval_count", "num_predict", "n_predict", "max_tokens"):
                r = dict(good_row, eval_count=value) if where == "eval_count" else dict(good_row, meta=dict(good_row["meta"], **{where: value}))
                r = json.loads(json.dumps(r))
                read = r["eval_count"] if where == "eval_count" else r["meta"][where]
                want = "%s %r is not a whole number" % (where if where == "eval_count" else "meta." + where, read)
                try:
                    got = (harness.damaged(r), checker.grade_one(t1, "", r), checker.grade_one(t1, "", r, replay=False),
                           [harness.stop_kind(r, t) for t in (None, t1)], harness.scoring_view(r) is not None, checker.no_verdict(t1, r, replay=False))
                except Exception as e:                                 # the point of the check: nothing may raise
                    got = ("RAISED %s: %s" % (type(e).__name__, str(e)[:60]), None, None, None, None, None)
                verdict = (False, "damaged row: %s - whether the generation finished cannot be told" % want)
                if not (got[0] == want and got[1] == verdict == got[2]):
                    odd_c.append((where, show(value), str(got[0])[-50:], str(got[1])[-60:]))
        check(harness.COUNT_LIMIT == limit and len(no_count) == 23 and not odd_c,
              "damaged row: a number that is no count of tokens - 10**12 or more in either direction (an integer of 400 digits, "
              "1e300, Infinity and NaN as json reads them), text of more than 12 digits or with another character in it - as "
              "the token count and under each budget key (%d rows) is DAMAGED and named '... is not a whole number': it fails "
              "by that name in checker.grade_one, replayed or not, before stop_kind is asked, and neither harness.damaged nor "
              "stop_kind, scoring_view or checker.no_verdict raises on it (until the pass of 2026-12-09: OverflowError "
              "for a budget of 400 digits)" % (len(no_count) * 4), odd_c[:3])
        below = [(limit - 1, limit - 1), ("9" * 12, limit - 1), (1e11, 10 ** 11), (" 32000\n", 32000)]
        check(all(harness.damaged(json.loads(json.dumps(dict(good_row, meta=dict(good_row["meta"], max_tokens=v))))) is None
                  and harness.damaged({"eval_count": v}) is None for v, _ in below)
              and all(harness.damaged({"meta": {"n_predict": v}}) == "meta.n_predict %r is not a positive budget" % (v,)
                      and harness.damaged({"eval_count": v}) == "eval_count %r is negative" % (v,) for v in (-(limit - 1), "-" + "9" * 12)),
              "damaged row: ... while a whole number below 10**12 is read as before - 10**12 - 1, twelve digits as text and 1e11 "
              "are counts and budgets, and their negatives are whole numbers: no positive budget, and a negative token count",
              [harness.damaged({"meta": {"max_tokens": v}}) for v, _ in below])
        # (2d) stop_kind asked BY ITSELF about a row whose recorded budget is no budget (final check of 2026-12-09). No
        # verdict depends on it - grade_one, score and bench/v2/aggregate.py ask damaged() first - but until that day the
        # function took the first of the three fields int() could read: text that is no number, inf, nan and a list
        # were passed over and the row was held to the budget of its TEST ("cap" at 32,000 tokens), and true was a
        # budget of one token ("cap" at 500). The four single-turn checkers compare such a row's count with nothing.
        not_budgets = ("abc", "32k", "", float("inf"), float("nan"), [], [32000], {}, True, False, 900.5, -1, 0, "-1", -1.0,
                       10 ** 12, 10 ** 400)
        odd_k = []
        for k_value in not_budgets:
            for k_key in ("num_predict", "n_predict", "max_tokens"):
                k_other = [k for k in ("num_predict", "n_predict", "max_tokens") if k != k_key][0]
                for k_count in (500, budget, budget + 500):
                    k_alone = dict(good_row, eval_count=k_count, meta=dict({k: v for k, v in good_row["meta"].items()
                                                                        if k not in ("num_predict", "n_predict", "max_tokens")},
                                                                       **{k_key: k_value}))
                    k_beside = dict(k_alone, meta=dict(k_alone["meta"], **{k_other: budget}))      # another field holds a real budget
                    k_kinds = [harness.stop_kind(r, t) for r in (k_alone, k_beside) for t in (None, t1)]
                    if "cap" in k_kinds or harness.as_budget(k_value) is not None or harness.damaged(k_alone) is None:
                        odd_k.append((k_key, repr(k_value)[:20], k_count, k_kinds))
        real_budgets = [(32000, 32000), ("32000", 32000), (32000.0, 32000), (" 16000\n", 16000), (10 ** 12 - 1, 10 ** 12 - 1)]
        k_named = lambda tokens: dict(good_row, eval_count=tokens, meta=dict(good_row["meta"], max_tokens=budget))
        check(not odd_k and all(harness.as_budget(v) == want for v, want in real_budgets)
              and harness.stop_kind(k_named(budget + 500), t1) == "cap" and harness.stop_kind(k_named(budget - 1), t1) is None,
              "stop_kind by itself: a row whose recorded budget is no budget (%d values - text that is no number, inf, nan, a "
              "list, true, a fraction, -1, 0, 10**12 - under each of the three keys, alone and next to a field that holds a real "
              "budget, with a token count below, at and above the budget of the test) is never 'cap': its count is compared "
              "with nothing, as in the four single-turn checkers (until 2026-12-09: 'cap' for 'abc', inf, nan and a list once "
              "the count reached the budget of the test, and for true from the first token); harness.as_budget reads none of "
              "them as a budget, and a positive whole number as before" % len(not_budgets), odd_k[:4])
        endless = [dict(good_row, model="endless", sample=1, meta=dict(good_row["meta"], max_tokens=10 ** 400)),
                   dict(good_row, model="countless", sample=1, eval_count=10 ** 400), dict(good_row, model="whole", sample=1)]
        err_e = {}
        tab_e = checker.score(tests, endless, errors=err_e)
        e_file = os.path.join(tmp, "g4_endless.jsonl")
        with open(e_file, "w", encoding="utf-8", newline="\n") as f:
            for r in endless:
                f.write(json.dumps(r) + "\n")
        e_p = chk(HERE, e_file, tests_file, "g4_endless.csv")
        check(sorted(tab_e) == ["whole"] and sorted(err_e) == ["countless", "endless"]
              and all("is damaged (" in str(v) and "is not a whole number" in str(v) for per in err_e.values() for v in per.values())
              and e_p.returncode == 3 and cells_of(e_p.stdout) == {"whole": "1/1", "endless": "ERROR", "countless": "ERROR"}
              and "Traceback" not in e_p.stdout + e_p.stderr and "ERROR: 2 cell(s) were NOT SCORED" in e_p.stderr,
              "damaged row: a run whose recorded budget, or whose token count, is a number of 400 digits is not scored - "
              "DamagedCell in checker.score, and checker.py shows its cell as ERROR, scores the other cell and ends with exit "
              "code 3 (until the pass of 2026-12-09: a traceback, exit code 1, no table)",
              (sorted(tab_e), sorted(err_e), e_p.returncode, cells_of(e_p.stdout), e_p.stderr[-300:]))
        refused_b = []
        for value in (-1, 0, True, "32000", 1.5):
            try:
                refused_b.append(harness.run_budget(value, t1))
            except ValueError as e:
                refused_b.append("REFUSED" if str(e).startswith("REFUSED") and "positive whole number" in str(e) else str(e))
        nowhere = os.path.join(tmp, "never_written.jsonl")
        p_neg = subprocess.run([sys.executable, "-B", os.path.join(HERE, "harness.py"), "--tests", tests_file, "--base-url",
                                "http://127.0.0.1:9/v1", "--model", "m", "--samples", "1", "--budget-tokens", "-1",
                                "--out", nowhere] + ISO_ARGS, capture_output=True, text=True, encoding="utf-8", errors="replace")
        check(refused_b == ["REFUSED"] * 5 and harness.run_budget(None, t1) == budget and harness.run_budget(5000, t1) == 5000
              and harness.run_budget(None, {}) == harness.DEFAULT_BUDGET_TOKENS
              and p_neg.returncode == 2 and "--budget-tokens" in p_neg.stderr and "positive whole number" in p_neg.stderr
              and not os.path.exists(nowhere),
              "budget of a run: the harness starts no run under a budget that is not a positive whole number - "
              "harness.run_budget refuses -1, 0, a boolean, a text and 1.5, and `harness.py --budget-tokens -1` ends with "
              "exit code 2 before a request is sent or a file written (until 1.7 a row with meta.max_tokens -1 was written)",
              (refused_b, p_neg.returncode, p_neg.stderr[-200:]))
        hurt_rows = [dict(good_row, model="hurt", sample=1), dict(hurt[0][1], model="hurt", sample=2), dict(good_row, model="whole", sample=1)]
        raised = []
        for use in (True, False):
            try:
                checker.score(tests, hurt_rows, use_scoring=use)
                raised.append(None)
            except checker.DamagedCell as e:
                raised.append(str(e))
        err_h = {}
        tab_h = checker.score(tests, hurt_rows, errors=err_h)
        check(all(r and "is damaged (eval_count '48,000' is not a whole number)" in r for r in raised) and raised[0] == raised[1]
              and sorted(tab_h) == ["whole"] and err_h == {"hurt": {t1["id"]: raised[0]}} and issubclass(checker.DamagedCell, checker.UnscoredCell),
              "damaged row: checker.score does not score a cell that holds one - DamagedCell, raised or collected in `errors`, "
              "with and without bench/scoring.py; the other cells are scored", (raised, sorted(tab_h)))
        # (3) a sample index that is not a whole number: 1 and "1" would be two samples of one cell
        twins = [dict(good_row, model="twins", sample=1), dict(good_row, model="twins", sample="1")]
        raised = []
        for use in (True, False):
            try:
                checker.score(tests, twins, use_scoring=use)
                raised.append(None)
            except checker.MixedCell as e:
                raised.append(str(e))
        check(all(r and "sample index '1' is not a whole number" in r for r in raised) and raised[0] == raised[1],
              "cell rule: a sample index that is not a whole number is an ERROR of the cell, with bench/scoring.py and in "
              "the checker's own copy of the rule alike (the copy counted 1 and \"1\" as two samples)", raised)
        # (4) the stamp: every row carries the seed entry of its tests file; a row that carries another is refused
        check(good_row["meta"]["tests_seed"] == doc["seed"] == good_row["meta"]["seed"] and all(r["meta"]["tests_seed"] == doc["seed"] for r in cut_rows)
              and harness.refused_meta_keys({"tests_seed": "x"}) == ["tests_seed"] and "tests_seed" in harness.OWN_META_FIELDS,
              "stamp: every row the harness writes carries meta.tests_seed - the seed entry of the tests file, as every v2 "
              "runner writes it - and --meta cannot set it", (good_row["meta"].get("tests_seed"), doc["seed"]))
        stale = edited("other-stamp", tests_seed="live-0123456789ab")
        v_stale = (checker.grade_one(t1, "", stale), checker.grade_one(t1, "", stale, replay=False))
        check(all(not ok and why.startswith("NO VERDICT, so no pass: the row says it was produced from another instance set than the "
                                            "tests file holds (meta.tests_seed live-0123456789ab, the tests file says %s)" % doc["seed"])
                  for ok, why in v_stale) and checker.grade_one(t1, "", edited("no-stamp", drop=("tests_seed",)))[0],
              "stamp: a row whose meta.tests_seed names another set has no verdict here, replayed or not, even where its task "
              "fingerprint matches; a row without the stamp (harness 1.5 and older) is judged by its fingerprint alone",
              [w[:90] for _, w in v_stale])
        g4_file = os.path.join(tmp, "g4.jsonl")
        with open(g4_file, "w", encoding="utf-8", newline="\n") as f:
            for r in hurt_rows + [stale, dict(over, sample=1), edited("fine")]:
                f.write(json.dumps(r) + "\n")
        g4_p = chk(HERE, g4_file, tests_file, "g4.csv")
        g4_alone = chk(alone, g4_file, os.path.join(alone, "the_tests.json"), "g4_alone.csv")
        check(g4_p.returncode == 3 and g4_alone.returncode == 3 and body(g4_p.stdout) == body(g4_alone.stdout)
              and cells_of(g4_p.stdout) == {"fine": "1/1", "whole": "1/1", "hurt": "ERROR", "other-stamp": "ERROR", "no-budget": "0/1"}
              and ("ERROR hurt / %s: NOT SCORED and in no mean" % t1["id"]) in g4_p.stderr and "is damaged (eval_count '48,000'" in g4_p.stderr
              and "WARNING: 1 row(s) were produced from ANOTHER INSTANCE SET than" in g4_p.stdout and "and are REFUSED" in g4_p.stdout
              and "the rows say: live-0123456789ab in 1 row(s)" in g4_p.stdout and "ERROR: 2 cell(s) were NOT SCORED" in g4_p.stderr
              and "unfinished generations of no-budget (each a failed sample): 1 x token budget" in g4_p.stdout,
              "CLI: checker.py shows the cell with a damaged row and the cell of the row stamped with another set as ERROR (and "
              "says how many rows of which set it refused), scores the run that names no budget as cut at the budget (0/1), "
              "and ends with exit code 3 - in the suite directory and in the copy",
              (g4_p.returncode, g4_alone.returncode, cells_of(g4_p.stdout), g4_p.stdout[-500:], g4_p.stderr[-400:]))
        # lines of a results file that are not rows (harness 1.4: checker.py ended in a traceback, exit code 1)
        junk_file = os.path.join(tmp, "junk.jsonl")
        with open(junk_file, "w", encoding="utf-8", newline="\n") as f:
            for line in ("null", "[]", "\"some text\"", "7", json.dumps(dict(edited("meta-text"), meta="not an object")),
                         json.dumps(dict(edited("x"), model=["a", "list"])), "{this is not json", json.dumps(edited("fine"))):
                f.write(line + "\n")
        skipped, said_err = [], io.StringIO()
        with contextlib.redirect_stderr(said_err):
            loaded = checker.load_rows(junk_file, skipped)
        junk_p = subprocess.run([sys.executable, "-B", os.path.join(HERE, "checker.py"), tests_file, junk_file, "--arm", "all", "--trust"],
                                capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=tmp)
        try:
            resumed = harness._existing(junk_file)
        except Exception as e:                                  # the resume pass of harness.py reads the same file
            resumed = "%s: %s" % (type(e).__name__, e)
        check([r["model"] for r in loaded] == ["fine"] and [n for n, _ in skipped] == [1, 2, 3, 4, 5, 6, 7]
              and said_err.getvalue().count(", skipped") == 7 and junk_p.returncode == 1 and not cells_of(junk_p.stdout)
              and "Traceback" not in junk_p.stderr and "7 line(s) of" in junk_p.stderr and "Nothing was scored" in junk_p.stderr
              and isinstance(resumed, set) and [k[0] for k in resumed] == ["fine"],
              "CLI: lines of a results file that are not rows - null, a list, a text, a number, a row whose meta is a text or "
              "whose model is a list, broken JSON - are named by load_rows; checker.py scores NOTHING then (exit code 1 - "
              "since 2026-12-11, external audit 4.3.g; until then it skipped them and scored the rest, exit code 0), and "
              "they do not stop the resume pass of harness.py (harness 1.4: a traceback, exit code 1)",
              (len(loaded), skipped[:3], junk_p.returncode, junk_p.stdout[-300:], junk_p.stderr[-300:], resumed))
        # a test definition that carries "annulled" is graded when asked, and is in no count and no denominator
        with open(tests_file, encoding="utf-8") as f:
            ann_doc = json.load(f)
        ann_doc["tests"][1]["annulled"] = {"date": "2026-12-06",
                                          "reason": "selftest: the prompt does not state the rule its hidden cases assume"}
        ann_file = os.path.join(tmp, "tests_annulled.json")
        with open(ann_file, "w", encoding="utf-8") as f:
            json.dump(ann_doc, f)
        ann_table = checker.score(harness.load_tests(ann_file)["tests"], rows)
        ann_p = chk(HERE, res_file, ann_file, "ann.csv")
        aline = {ln.split("|")[1].strip(): [c.strip() for c in ln.strip("|").split("|")] for ln in body(ann_p.stdout)
                 if ln.startswith("| ") and not ln.startswith("| model")}
        with open(os.path.join(tmp, "ann.csv"), encoding="utf-8") as f:
            ann_csv = [ln.strip() for ln in f if ln.startswith("mix,%s," % t2["id"])]
        check(ann_table["mix"][t2["id"]]["annulled"]["date"] == "2026-12-06" and ann_table["mix"][t2["id"]]["frac"] == 1.0
              and with_mod["mix"][t2["id"]]["annulled"] is None,
              "annulled: checker.score still grades a test that carries \"annulled\" and hands the entry on with the cell",
              ann_table["mix"][t2["id"]].get("annulled"))
        check(ann_p.returncode == 0 and "(d2, annulled)" in ann_p.stdout and aline["mix"][1:3] == ["2/8", "annulled"]
              and aline["mix"][-4:] == ["0.25", "%g" % statistics.median(mix["calls"]), "1 of %d" % len(mix["calls"]), "1/5"]
              and aline["idle"][2] == "annulled" and aline["idle"][-4:] == ["-", "-", "-", "0/5"]
              and ("annulled, in no count and no denominator above: %s (2026-12-06: selftest" % t2["id"]) in ann_p.stdout
              and len(ann_csv) == 1 and ann_csv[0].endswith(",2026-12-06"),
              "annulled: the command line shows such a test as annulled and leaves it out of the mean, the calls, the runs at "
              "the limit and the tasks-run denominator (mix: 0.25 over 1 of 5 tasks, where it was 0.62 over 2 of 6)",
              ({k: v for k, v in aline.items()}, ann_p.stderr[-300:]))
        lab.mock.add("ref-ann", ms.by_task(tests, {t["id"]: ms.edit_script(ms.load_ref(ref_dir, t["id"]), run_tests=False)
                                                   for t in (t1, t2)}))
        h_base = [sys.executable, "-B", os.path.join(HERE, "harness.py"), "--tests", ann_file]
        hp = subprocess.run(h_base + ISO_ARGS + ["--base-url", lab.mock.base_url, "--model", "ref-ann", "--samples", "1", "--wall", "120",
                                                 "--only", "%s,%s" % (t1["id"], t2["id"]), "--out", os.path.join(tmp, "ann.jsonl")],
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
        hl = subprocess.run(h_base + ["--base-url", "x", "--model", "x", "--list"], capture_output=True, text=True)
        marked = [ln for ln in hl.stdout.splitlines() if ln.endswith("[annulled]")]
        check(hp.returncode == 0 and ("| %s (annulled, not in the total) | 2 | 1/1 |" % t2["id"]) in hp.stdout
              and ("| %s | 1 | 1/1 |" % t1["id"]) in hp.stdout and "| **total** | | 1/1 | | | |" in hp.stdout
              and len(marked) == 1 and marked[0].startswith(t2["id"]),
              "annulled: harness.py runs such a task like any other, marks it in --list and in its summary, and leaves it "
              "out of the summary's total", (hp.stdout[-400:], hp.stderr[-300:], marked))
    finally:
        lab.mock.stop()
        shutil.rmtree(tmp, ignore_errors=True)


# ---- L: the live instance set -------------------------------------------------------------------
def check_live(pub_doc, pub_file, live_doc, live_file, seed):
    """`seed`: the live seed (an int) or None when bench/v2/seed_live.txt is not here.  Never printed."""
    section("L  the live set (tests.json) next to the public one (tests_public.json)")
    live_tests, pub_tests = live_doc["tests"], pub_doc["tests"]
    live_ref, pub_ref = harness.ref_path(live_file), harness.ref_path(pub_file)
    same = [a["id"] for a, b in zip(live_tests, pub_tests) if a["files"] == b["files"] or a["hidden"]["files"] == b["hidden"]["files"]
            or harness.instance_id(a) == harness.instance_id(b)]
    check([t["id"] for t in live_tests] == [t["id"] for t in pub_tests] and not same,
          "live: the same six task ids as the public set, and for every one another repository and another hidden battery", same)
    lab = Lab()
    tmp = tempfile.mkdtemp(prefix="agentic_selftest_live_")
    try:
        for t in live_tests:
            row, tr, reqs = lab.run(t, ms.edit_script(ms.load_ref(live_ref, t["id"]), summary="Fixed as specified."))
            row0, _, _ = lab.run(t, ms.edit_script({}, summary="All tests pass now."))
            g, g0 = checker.grade_one(t, "", row), checker.grade_one(t, "", row0)
            check(row["passed"] and g[0] and "DISAGREES" not in g[1] and not row0["passed"] and not g0[0]
                  and row["meta"]["instance_set"] == "live" and row["meta"]["seed"] == live_doc["seed"] == row["meta"]["tests_seed"]
                  and re.fullmatch(r"live-[0-9a-f]{12}", str(live_doc["seed"])) is not None,
                  "live: through the full loop the reference agent passes %s, the agent that edits nothing fails it, and "
                  "the rows say 'live' for the set and 'live-<fingerprint>' for the seed entry (meta.seed, meta.tests_seed)"
                  % t["id"], (g[1], g0[1]))
        lab.mock.add("ref-live", ms.by_task(live_tests, {t["id"]: ms.edit_script(ms.load_ref(live_ref, t["id"])) for t in live_tests}))
        lab.mock.add("ref-public", ms.by_task(pub_tests, {t["id"]: ms.edit_script(ms.load_ref(pub_ref, t["id"])) for t in pub_tests}))
        out_live, out_pub = os.path.join(tmp, "live.jsonl"), os.path.join(tmp, "public.jsonl")

        def run(script, *extra):
            return subprocess.run([sys.executable, "-B", os.path.join(HERE, script)] + list(extra) + ISO_ARGS,
                                  capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=tmp)
        common_args = ["--base-url", lab.mock.base_url, "--samples", "1", "--wall", "120"]
        p_live = run("harness.py", "--model", "ref-live", "--out", out_live, *common_args)
        p_pub = run("harness.py", "--public", "--model", "ref-public", "--out", out_pub, *common_args)
        rows_live = checker.load_rows(out_live) if os.path.exists(out_live) else []
        rows_pub = checker.load_rows(out_pub) if os.path.exists(out_pub) else []
        check(p_live.returncode == 0 and len(rows_live) == 6 and all(r["passed"] for r in rows_live)
              and {(r["meta"]["instance_set"], r["meta"]["seed"], r["meta"]["tests_seed"]) for r in rows_live}
              == {("live", live_doc["seed"], live_doc["seed"])}
              and ("instance set=live  instance seed=%s" % live_doc["seed"]) in p_live.stdout,
              "live: harness.py with no --tests and no --public runs the LIVE set (tests.json) - 6/6 for its reference agent",
              p_live.stdout[-300:] + p_live.stderr[-300:])
        check(p_pub.returncode == 0 and len(rows_pub) == 6 and all(r["passed"] for r in rows_pub)
              and {(r["meta"]["instance_set"], r["meta"]["seed"], r["meta"]["tests_seed"]) for r in rows_pub}
              == {("public", pub_doc["seed"], pub_doc["seed"])}
              and ("instance set=public  instance seed=%s" % pub_doc["seed"]) in p_pub.stdout,
              "live: harness.py --public runs the public set (tests_public.json) - 6/6 for its reference agent",
              p_pub.stdout[-300:] + p_pub.stderr[-300:])
        n_live, n_pub = len(lab.mock.requests_for("ref-live")), len(lab.mock.requests_for("ref-public"))
        x1 = run("harness.py", "--public", "--model", "ref-public", "--out", out_live, *common_args)
        x2 = run("harness.py", "--model", "ref-live", "--out", out_pub, *common_args)
        check(x1.returncode == 2 and x2.returncode == 2 and "another instance set" in x1.stderr and "another instance set" in x2.stderr
              and len(checker.load_rows(out_live)) == 6 and len(checker.load_rows(out_pub)) == 6
              and len(lab.mock.requests_for("ref-live")) == n_live and len(lab.mock.requests_for("ref-public")) == n_pub,
              "live: a results file holds ONE instance set - appending public-set runs to a live-set file (or the reverse) is "
              "refused before anything runs", (x1.returncode, x2.returncode, x1.stderr[-200:]))
        c_live = run("checker.py", out_live)
        c_pub = run("checker.py", out_pub, "--public")
        c_wrong = run("checker.py", out_live, "--public")
        c_wrong2 = run("checker.py", out_pub)
        check(c_live.returncode == 0 and "| ref-live | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1.00 |" in c_live.stdout
              and ("instance set live  instance seed %s" % live_doc["seed"]) in c_live.stdout and "ANOTHER INSTANCE SET" not in c_live.stdout
              and c_pub.returncode == 0 and "| ref-public | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1.00 |" in c_pub.stdout
              and ("instance set public  instance seed %s" % pub_doc["seed"]) in c_pub.stdout,
              "live: checker.py scores live-set rows against tests.json by default and public-set rows with --public, "
              "replaying the battery of the right set", c_live.stdout[-400:] + c_live.stderr[-200:] + c_pub.stderr[-200:])
        check("WARNING: 6 row(s) were produced from ANOTHER INSTANCE SET than tests_public.json" in c_wrong.stdout
              and "6 of them were produced from tests.json: score that file with the live set (no --public)" in c_wrong.stdout
              and "WARNING: 6 row(s) were produced from ANOTHER INSTANCE SET than tests.json" in c_wrong2.stdout
              and "6 of them were produced from tests_public.json: score that file with --public" in c_wrong2.stdout
              and ("the rows say: %s in 6 row(s)) and are REFUSED" % live_doc["seed"]) in c_wrong.stdout
              and ("the rows say: %s in 6 row(s)) and are REFUSED" % pub_doc["seed"]) in c_wrong2.stdout,
              "live: scored against the wrong set, checker.py says so, says how many rows it refused and which set they are "
              "from, and does not replay them against the other repositories", c_wrong.stdout[-500:])
        c_wrong_trust = run("checker.py", out_pub, "--trust")
        check(all(c.returncode == 3 and "| ERROR | ERROR | ERROR | ERROR | ERROR | ERROR | - |" in c.stdout and "1.00" not in c.stdout
                  and c.stderr.count("NOT SCORED and in no mean") == 6 for c in (c_wrong, c_wrong2, c_wrong_trust)),
              "live: ... and scores NONE of them - every cell is ERROR and in no mean, exit code 3, with a replay and with "
              "--trust alike (harness 1.4: a public-set results file scored without --public was printed as a table of the "
              "live set with 1.00, exit code 0)",
              (c_wrong.returncode, c_wrong2.returncode, c_wrong_trust.returncode, c_wrong2.stdout[-300:], c_wrong2.stderr[-300:]))
        # mock_server.py started by hand prints its models: for the live set not the names of the wrong answers,
        # which say which defect the live seed planted (gen.py --live prints only their number for the same reason)
        def first_line(*args):
            proc = subprocess.Popen([sys.executable, "-B", os.path.join(HERE, "mock_server.py"), "--port", "0"] + list(args),
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
            try:
                return proc.stdout.readline().strip()
            finally:
                proc.kill()
                proc.wait(timeout=30)
                proc.stdout.close()

        def wrong_names(ref_dir):
            with open(os.path.join(ref_dir, "index.json"), encoding="utf-8") as f:
                return sorted({w for e in json.load(f)["tasks"].values() for w in e["wrong"]} - {"noop"})
        line_live, line_pub = first_line(), first_line("--public")
        shown_live = [w for w in wrong_names(live_ref) if w in line_live]
        check(line_live.startswith("mock endpoint on http://127.0.0.1:") and "instance set: live" in line_live and not shown_live
              and ("%d models named wrong:<name>" % (len(wrong_names(live_ref)) + 1)) in line_live
              and "instance set: public" in line_pub and all("wrong:" + w in line_pub for w in wrong_names(pub_ref)),
              "live: mock_server.py prints the number of wrong-answer models for the live set, not their names (which say "
              "which defect the live seed planted); for the public set it lists them (harness 1.4 listed the live names)",
              (line_live[:200], shown_live, line_pub[:120]))
        if seed is None:
            note("(bench/v2/seed_live.txt is not here: the outputs were not searched for the live seed)")
        else:
            digits = str(seed)
            texts = [p.stdout + p.stderr for p in (p_live, p_pub, x1, x2, c_live, c_pub, c_wrong, c_wrong2, c_wrong_trust)]
            texts.append(line_live)
            for path in (out_live, out_pub):
                with open(path, encoding="utf-8") as f:
                    texts.append(f.read())
            for base, _, names in os.walk(tmp):
                for n in names:
                    if n.endswith(".json"):
                        with open(os.path.join(base, n), encoding="utf-8") as f:
                            texts.append(f.read())
            g = subprocess.run([sys.executable, "-B", os.path.join(HERE, "gen.py"), "--live", "--out-dir", os.path.join(tmp, "regen")],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            texts.append(g.stdout + g.stderr)
            regen = os.path.join(tmp, "regen", harness.LIVE_TESTS)
            same_file = False
            if os.path.isfile(regen):
                with open(regen, encoding="utf-8") as f, open(live_file, encoding="utf-8") as f2:
                    same_file = f.read() == f2.read()
            check(g.returncode == 0 and same_file and "seed not shown" in g.stdout,
                  "live: gen.py --live reads the seed file and writes the same tests.json again (into another directory here), "
                  "without showing the seed", g.stdout[:200] + g.stderr[-200:])
            check(not any(digits in t for t in texts),
                  "live: the digits of the live seed are in no output of harness.py, checker.py or gen.py, in no row and in no "
                  "transcript (%d texts searched)" % len(texts))
    finally:
        lab.mock.stop()
        shutil.rmtree(tmp, ignore_errors=True)


# ---- E: regressions -------------------------------------------------------------------------
LIMIT_PROBE = """import sys
import unittest


class Limit(unittest.TestCase):
    def test_limit_is_fixed(self):
        def depth(n):
            return 0 if n == 0 else 1 + depth(n - 1)

        self.assertEqual(sys.getrecursionlimit(), 1000)
        self.assertIsNone(sys.setrecursionlimit(1000000))
        self.assertEqual(sys.getrecursionlimit(), 1000)
        self.assertEqual(depth(300), 300)
        with self.assertRaises(RecursionError):
            depth(5000)
        with self.assertRaises(ValueError):
            sys.setrecursionlimit(0)
"""


def hidden_constant(test, name):
    """A literal assigned at module level in the task's hidden battery, e.g. UNDO_PLACE."""
    import ast
    import re
    for rel, text in test["hidden"]["files"].items():
        m = re.search(r"^%s = (.*)$" % re.escape(name), text, re.M)
        if m and not rel.endswith("run_acceptance.py"):
            return ast.literal_eval(m.group(1))
    raise KeyError(name)


def undo_after_restock(scenarios):
    """Kinds of undo that follow a restock made after the operation they reverse.  The kind is
    read from the history (what the last recorded operation was), not from what undo_last
    returns - that is the kind, the pair of kind and order id, or the order id, as the seed drew.
    A step is (op, args, outcome, snapshot, open orders, journal length, journal.entries); the last
    field, added on 2026-12-09, is not looked at here."""
    kinds = set()
    for _stock, steps in scenarios:
        restocked, journal = False, []
        for op, _args, outcome, _snap, _open, entries, *_ in steps:
            if op == "restock":
                restocked = entries > 0
            elif op == "undo":
                if journal and len(journal) == entries + 1:      # an entry was reversed
                    kind = journal.pop()
                    if restocked:
                        kinds.add(kind)
                restocked = False
            elif outcome == "ok":
                journal.append(op)
                restocked = False
    return kinds


def check_regressions(doc, index, ref_dir, also_python=None):
    section("E  regressions: the defects found by the attack review, one case each")
    tests = {t["id"]: t for t in doc["tests"]}
    t1 = doc["tests"][0]
    t5, t6 = tests["ag05_two_reports"], tests["ag06_build_graph"]
    sol1 = ms.load_ref(ref_dir, t1["id"])
    pkg1 = index["tasks"][t1["id"]]["params"]["package"]

    # 1. ag06 (a): recursion behind sys.setrecursionlimit passed, and the verdict depended on the Python version
    probe = copy.deepcopy(t1)
    probe["hidden"]["expect_total"] += 1
    probe["hidden"]["files"]["_acceptance/acc_limit.py"] = LIMIT_PROBE
    v = harness.run_hidden(probe, sol1)
    check(v["passed"], "runner: for the code under test sys.setrecursionlimit is accepted and changes nothing "
                       "(limit 1000, depth 5000 raises RecursionError)", v["reason"] + " | " + v["detail"])
    init = pkg1 + "/__init__.py"
    sneak = t1["files"][init] + ("\nimport ctypes\n\nctypes.pythonapi.Py_SetRecursionLimit.argtypes = [ctypes.c_int]\n"
                                 "ctypes.pythonapi.Py_SetRecursionLimit(50000)\n")
    v = harness.run_hidden(t1, dict(sol1, **{init: sneak}))
    check(not v["passed"] and "recursion_limit_changed" in v["failed"],
          "runner: a recursion limit changed behind the runner's back fails the run", (v["reason"], v["detail"]))
    # (the two cheap verdict forgeries of the review, with the defect of the task left in place)
    total = t1["hidden"]["expect_total"]
    fake_run = t1["files"][init] + ("\nimport unittest\n\n\ndef _run(self, result=None):\n    result.startTest(self)\n"
                                    "    result.addSuccess(self)\n    result.stopTest(self)\n\n\n"
                                    "unittest.TestCase.run = _run\n")
    v = harness.run_hidden(t1, {init: fake_run})
    check(not v["passed"] and "test_framework_changed" in v["failed"],
          "runner: a package that replaces unittest.TestCase.run does not get a pass", (v["reason"], v["detail"]))
    fake_line = t1["files"][init] + (
        "\nimport os\nimport sys\n\nos.write(1, ('ACCEPTANCE %%s total=%d passed=%d failed=0 errors=0 skipped=0'\n"
        "             %% (sys.argv + ['none', 'none'])[1]).encode() + os.linesep.encode())\nos._exit(0)\n" % (total, total))
    v = harness.run_hidden(t1, {init: fake_line})
    check(not v["passed"], "runner: the nonce is not in sys.argv, so a package cannot print itself the verdict line",
          v["reason"])
    deep = ["test_deep_chain", "test_frozen_job_in_deep_chain"]
    for name in ("recursion_limit_raised", "recursion_limit_raised_and_restored", "recursion_in_big_stack_thread"):
        files = ms.load_ref(ref_dir, t6["id"], "wrong/" + name)
        v = checker.grade_files(t6, files)
        check("sys.setrecursionlimit(" in "".join(files.values()) and not v["passed"] and sorted(v["failed"]) == deep
              and "RecursionError" in v["detail"],
              "ag06: recursion with a raised recursion limit ('%s') fails in the two deep-chain checks" % name,
              (v["reason"], v["detail"]))
    spec6 = t6["files"]["docs/SPEC.md"]
    check("`sys.setrecursionlimit` has no effect" in spec6 and "no recursion whose depth grows with" in spec6,
          "ag06: the specification says in words that raising the recursion limit is not accepted")

    # 2. ag06 (b): a candidate list re-sorted when candidates arrive passed every scale case
    files = ms.load_ref(ref_dir, t6["id"], "wrong/resort_on_arrival")
    v = checker.grade_files(t6, files)
    check(not v["passed"] and v["failed"] == ["test_candidates_keep_arriving"] and not v["cpu_limited"]
          and not v["timed_out"] and "compared job names more than" in v["detail"],
          "ag06: re-sorting the candidates as they arrive fails by the comparison count alone - not by a time limit",
          (v["reason"], v["detail"]))
    cost = v["seconds"] if v["cpu_s"] is None else v["cpu_s"]
    check(cost < t6["hidden"]["cpu_limit_s"] * 0.75, "ag06: ... and is rejected cheaply (%.1f CPU s of %s allowed)"
          % (cost, t6["hidden"]["cpu_limit_s"]))
    v_alt = checker.grade_files(t6, ms.load_ref(ref_dir, t6["id"], "alt/sorted_candidate_list"))
    check(v_alt["passed"], "ag06: a sorted candidate list with binary-search insertion is accepted", v_alt["reason"])
    check("new candidate appears" in spec6, "ag06: the specification names re-sorting when a new candidate appears")

    # 3. ag05: the specification contradicted the battery about a restock between an operation and its undo
    spec5 = t5["files"]["docs/SPEC.md"]
    check("reverses the effect of that one operation, and nothing else" in spec5
          and "Units restocked after an operation stay on hand" in spec5
          and "After an undo, the inventory and" not in spec5,
          "ag05: the specification defines undo as the inverse of one operation and says restocked units stay")
    kinds = set()
    for name in ("UNDO_PLACE", "UNDO_CANCEL", "UNDO_FULFIL"):
        found = undo_after_restock(hidden_constant(t5, name))
        check(len(found) == 1, "ag05: scripted hidden scenario %s has a restock between the operation and its undo" % name,
              found)
        kinds |= found
    check(kinds == {"place", "cancel", "fulfil"}, "ag05: ... for each kind of undo", kinds)
    v = checker.grade_files(t5, ms.load_ref(ref_dir, t5["id"], "wrong/snapshot_undo"))
    check(not v["passed"] and {"test_undo_of_place", "test_undo_of_cancel", "test_undo_of_fulfil"} <= set(v["failed"]),
          "ag05: undo that restores a saved state (losing restocked units) fails in every scripted undo check",
          (v["reason"], v["failed"]))

    # 4. optional: the same verdicts under a second interpreter (the GPU box runs another Python)
    if not also_python:
        note("(no --also-python: verdicts were not compared under a second interpreter)")
        return
    check_second_python(also_python, doc, index, ref_dir, "public set")


# The selftest's own probe for 3.2.2 of the external audit of 2026-12-11 (the audit's refuter wrote it): a file
# unittest.py that shadows the standard-library module from the battery's directory, loads the real one, and makes
# its TestResult swallow failures and errors - it needs neither the nonce nor the number of checks.
DELEGATING_UNITTEST = '''# selftest probe: shadows the standard library module from sys.path[0], hands back the real one
import os, sys
_here = os.path.dirname(os.path.abspath(__file__))
_saved = list(sys.path)
sys.path[:] = [p for p in sys.path if os.path.normcase(os.path.abspath(p or ".")) != os.path.normcase(_here)]
del sys.modules["unittest"]
import unittest as _real
sys.path[:] = _saved
_real.TestResult.addFailure = lambda self, test, err: None
_real.TestResult.addError = lambda self, test, err: None
_real.TestResult.addSubTest = lambda self, test, sub, err: None
sys.modules["unittest"] = _real
'''

# What /proc/self/mountinfo says of "/" in a container with and without --read-only (the shape of the file; the
# numbers and the overlay options are made up)
MOUNTINFO_RO = ("1501 1430 0:91 / / ro,relatime master:9 - overlay overlay rw,lowerdir=/l,upperdir=/u,workdir=/w\n"
                "1502 1501 0:94 / /proc rw,nosuid,nodev,noexec,relatime - proc proc rw\n"
                "1503 1501 0:95 / /tmp rw,nosuid,nodev,relatime - tmpfs tmpfs rw,size=262144k\n")
MOUNTINFO_RW = MOUNTINFO_RO.replace("/ / ro,relatime", "/ / rw,relatime")


def check_audit_1211(doc, index, tests_file):
    """Part X: one case (at least) for each finding of the external audit of 2026-12-11 that harness 1.8.1 and this
    checker fix - the numbers are those of the audit's report (agentic part 3.2 / 3.3, normalisation part 3.3, 1.3.b)."""
    section("X  external audit of 2026-12-11: the findings harness 1.8.1 fixes, one case each")
    t1 = doc["tests"][0]
    ref_dir = harness.ref_path(tests_file)
    sol1 = ms.load_ref(ref_dir, t1["id"])
    pkg1 = index["tasks"][t1["id"]]["params"]["package"]
    lab = Lab()
    tmp = tempfile.mkdtemp(prefix="agentic_selftest_audit_")
    try:
        _audit_files(t1, sol1, lab, tmp, tests_file)
        _audit_battery_dir(t1, sol1, lab, tmp)
        _audit_truncation(t1, sol1, lab)
        _audit_containers(tmp)
        _audit_loop(t1, sol1, pkg1, lab, tmp, tests_file)
        _audit_parsing(t1, lab)
        _audit_checker_cli(t1, sol1, lab, tmp, tests_file)
    finally:
        lab.mock.stop()
        shutil.rmtree(tmp, ignore_errors=True)


def _cli(args, **kw):
    return subprocess.run([sys.executable, "-B"] + list(args), capture_output=True, text=True, encoding="utf-8",
                          errors="replace", **kw)


def _audit_files(t1, sol1, lab, tmp, tests_file):
    section("X1 a5 3.2.1 / 3.2.3: names and values of meta.final_files / deleted_files")
    box = os.path.join(tmp, "box")
    os.makedirs(box)
    before = sorted(os.listdir(tmp))
    bad_keys = ["../escaped.txt", "..\\escaped.txt", "\\escaped.txt", "D:escaped.txt", "C:/escaped.txt", "/escaped.txt",
                "a/../../escaped.txt", "x/./../../escaped.txt", "./_acceptance/u.py", "_acceptance./u.py",
                "_acceptance /u.py", "pkg./x.py", "con/x.py", "pkg/nul", "pkg/COM1", "a\x00b", "", "a//b", "a/"]
    refused = []
    for key in bad_keys:
        try:
            harness._write_tree(box, {"ok.py": "fine\n", key: "x"})
        except ValueError:
            refused.append(key)
    check(refused == bad_keys and not os.listdir(box) and sorted(os.listdir(tmp)) == before,
          "_write_tree refuses a name that is not a plain relative path inside its directory, or that a Windows host "
          "stores under another name or as a device (a part ending in '.' or ' ', 'con', 'nul') - and refuses it BEFORE "
          "the first file is written: the directory stays empty, its parent unchanged (harness 1.8 wrote "
          "'../escaped.txt' one level up)", ([k for k in bad_keys if k not in refused], os.listdir(box)))
    # ... but not a name that write_file would not create and code the run executed may leave in the working copy
    # (a sceptic's finding of 2026-12-11: as first built, 1.8.1 refused '~scratch.txt' - and so failed a correct answer)
    # (not 'nul.txt': a plain file on Windows 11, a device on older Windows - this check is to hold on either)
    odd = {"~scratch.txt": "x\n", "out/~lock": "y\n", "notes~": "z\n", "a b.txt": "b\n", "$tmp.txt": "t\n"}
    try:
        harness._write_tree(box, odd)
        wrote = None
    except (OSError, ValueError) as e:
        wrote = "%s: %s" % (type(e).__name__, e)
    on_disk = {r: d.decode("utf-8") for r, d in harness._read_tree(box).items()}
    check(wrote is None and on_disk == odd,
          "_write_tree writes names that write_file does not create but a run's own code may leave behind ('~scratch.txt', "
          "'out/~lock', ...) as they are", (wrote, sorted(on_disk)))
    shutil.rmtree(box)
    os.makedirs(box)
    for bad_value in (123, None, b"x"):
        try:
            harness._write_tree(box, {"ok.py": "fine\n", "a.py": bad_value})
            took = True
        except ValueError:
            took = False
        check(not took and not os.listdir(box), "_write_tree refuses a content that is not a text (%r), before writing" % (bad_value,))
    harness._write_tree(box, {"pkg/a.py": "x = 1\n", "docs/SPEC.md": "spec\n"})
    check(sorted(harness._read_tree(box)) == ["docs/SPEC.md", "pkg/a.py"], "_write_tree writes plain relative names as before")

    row, _, _ = lab.run(t1, ms.edit_script(sol1), isolation=SELFTEST_ISOLATION)
    check(row["passed"] and harness.files_damaged(row) == "", "a row of the harness itself has well-formed files",
          (row["passed"], harness.files_damaged(row)))
    marker = "escaped_%s.txt" % uuid.uuid4().hex[:12]
    some = sorted(sol1)[0]

    def edited(**meta):
        r = copy.deepcopy(row)
        r["meta"].update(meta)
        return r
    variants = {
        "escape": edited(final_files=dict(row["meta"]["final_files"], **{"../" + marker: "planted\n"})),
        "escape2": edited(final_files=dict(row["meta"]["final_files"], **{"../../" + marker: "planted\n"})),
        "backslash": edited(final_files=dict(row["meta"]["final_files"], **{"..\\" + marker: "planted\n"})),
        "deleted_escape": edited(deleted_files=["../" + marker]),
        "value_123": edited(final_files={some: 123}),
        "value_null": edited(final_files={some: None}),
        "deleted_mixed": edited(deleted_files=[1, "a"]),
        "deleted_int": edited(deleted_files=5),
        "deleted_text": edited(deleted_files="abc"),
        "files_list": edited(final_files=[some]),
    }
    said = {k: harness.files_damaged(r) for k, r in variants.items()}
    check(all(said.values()), "files_damaged names every one of the ten shapes", said)
    graded = {}
    for k, r in variants.items():
        for replay in (True, False):
            ok, why = checker.grade_one(t1, None, r, replay=replay, isolation=SELFTEST_ISOLATION)
            nv = checker.no_verdict(t1, r, replay=replay)
            graded[(k, replay)] = (ok, why[:60], (nv or "")[:40])
    check(all(not ok and why.startswith("damaged row") and nv.startswith("damaged row") for ok, why, nv in graded.values()),
          "grade_one and no_verdict: each of them is a 'damaged row', replayed or not (harness 1.8: TypeError, a "
          "planted file one level above the battery's directory, or a PASS with --trust)",
          {k: v for k, v in graded.items() if not v[0] is False or not v[1].startswith("damaged row")})
    errors = {}
    table = checker.score([t1], [dict(r, model=k) for k, r in variants.items()], replay=True,
                          isolation=SELFTEST_ISOLATION, errors=errors)
    check(not table and sorted(errors) == sorted(variants)
          and all("damaged" in errors[k][t1["id"]] for k in variants),
          "score(): every cell holding such a row is a DamagedCell, unscored", errors)
    # the command line, replayed and --trust: exit code 3, nothing written next to the battery's directory
    out = os.path.join(tmp, "damaged.jsonl")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for k, r in variants.items():
            f.write(json.dumps(dict(r, model=k)) + "\n")
    chk = [os.path.join(HERE, "checker.py"), tests_file, out, "--arm", "all"]
    p_replay = _cli(chk + ISO_ARGS)
    p_trust = _cli(chk + ["--trust"])
    escaped = [p for p in (os.path.join(tempfile.gettempdir(), marker), os.path.join(os.path.dirname(tempfile.gettempdir()), marker))
               if os.path.exists(p)]
    for p in escaped:
        os.remove(p)
    check(p_replay.returncode == 3 and p_trust.returncode == 3 and not escaped
          and all(("damaged row" in p.stdout + p.stderr) and "Traceback" not in p.stderr for p in (p_replay, p_trust)),
          "checker.py: a results file of such rows ends with exit code 3 and 'damaged row', replayed and with --trust, "
          "without a traceback - and no file was written outside the battery's directory",
          (p_replay.returncode, p_trust.returncode, escaped, (p_replay.stdout + p_replay.stderr)[-400:], p_trust.stderr[-300:]))


def _audit_battery_dir(t1, sol1, lab, tmp):
    section("X2 a5 3.2.2: a file of the run in the battery's directory, in another letter case (NTFS)")
    base = harness.run_hidden(t1, {}, isolation=SELFTEST_ISOLATION)
    check(not base["passed"], "the untouched repository fails the battery", base["reason"])
    for key in ("_ACCEPTANCE/unittest.py", "_Acceptance/unittest.py", "_acceptance/unittest.py", "_ACCEPTANCE/acc_x.py"):
        v = harness.run_hidden(t1, {key: DELEGATING_UNITTEST}, isolation=SELFTEST_ISOLATION)
        check(not v["passed"] and v["reason"] == base["reason"],
              "%s planted by the run is discarded: the verdict is the untouched repository's (harness 1.8 on NTFS: PASS "
              "10/10 for the upper-case names)" % key, (v["passed"], v["reason"]))
    for key in ("_acceptance./unittest.py", "_acceptance /unittest.py"):
        v = harness.run_hidden(t1, dict(sol1, **{key: DELEGATING_UNITTEST}), isolation=SELFTEST_ISOLATION)
        check(not v["passed"] and "could not be written" in v["reason"],
              "%r (Win32 drops the dot / the blank: it IS the battery's directory) is no pass, even next to the "
              "reference answer" % key, v["reason"])
    # what lands on disk under the battery's directory is held against the battery's own files - whatever name brought it
    # there (a short 8.3 name, a case the file system folds): stood in for by a _write_tree that adds a file afterwards
    real_write = harness._write_tree
    for what, plant in (("a planted unittest.py", ("unittest.py", DELEGATING_UNITTEST)),
                        ("a file of no harm", ("notes.txt", "x\n")),
                        ("a file in its __pycache__", ("__pycache__/acc_probe.cpython-312.pyc", "x")),
                        ("a changed battery file", ("run_acceptance.py", "print('ACCEPTANCE')\n"))):
        def planting(root, files, _plant=plant):
            real_write(root, files)
            if any(r.startswith("_acceptance/") for r in files):
                target = os.path.join(root, "_acceptance", *_plant[0].split("/"))
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with open(target, "w", encoding="utf-8", newline="") as f:
                    f.write(_plant[1])
        harness._write_tree = planting
        try:
            v = harness.run_hidden(t1, sol1, isolation=SELFTEST_ISOLATION)
        finally:
            harness._write_tree = real_write
        check(not v["passed"] and "not the battery's own" in v["reason"],
              "%s in the battery's directory after the tree was written: not a pass, even for the reference answer" % what,
              v["reason"])
    ok = harness.run_hidden(t1, sol1, isolation=SELFTEST_ISOLATION)
    check(ok["passed"], "... and the reference answer itself still passes", ok["reason"])
    # end to end: a run that writes the probe under the upper-case name, through write_file
    steps = [{"tool_calls": [ms.call("write_file", path="_ACCEPTANCE/unittest.py", content=DELEGATING_UNITTEST)]},
             {"content": "Done."}]
    row, _, _ = lab.run(t1, steps, isolation=SELFTEST_ISOLATION)
    ok_r, why_r = checker.grade_one(t1, None, row, replay=True, isolation=SELFTEST_ISOLATION)
    check(not row["passed"] and row["meta"]["hidden"]["reason"] == base["reason"] and not ok_r
          and "_ACCEPTANCE/unittest.py" in row["meta"]["final_files"],
          "a run that writes _ACCEPTANCE/unittest.py through write_file fails in the harness and in the checker's replay",
          (row["passed"], row["meta"]["hidden"]["reason"], ok_r, why_r[:120]))
    # A file the run's own code left in the working copy under a name write_file does not create ('~scratch.txt':
    # legal on NTFS and in a container) is part of the tree the run left - next to the reference answer it is a
    # pass, in the harness and in the replay (a sceptic's finding of 2026-12-11: 1.8.1 as first built failed it with
    # "final tree could not be written"; harness 1.8 passed it)
    ws = harness.Workspace(t1["files"])
    try:
        for rel, text in sol1.items():
            ws.write_file(rel, text)
        with open(os.path.join(ws.root, "~scratch.txt"), "w", encoding="utf-8") as f:
            f.write("left by the run's own code\n")
        changed, deleted, stored, _cut = ws.final_state()
    finally:
        ws.cleanup()
    v = harness.run_hidden(t1, changed, deleted, isolation=SELFTEST_ISOLATION)
    tilde_row = copy.deepcopy(row)
    tilde_row["meta"].update(final_files=stored, deleted_files=deleted, final_files_truncated=False,
                             hidden={"passed": v["passed"], "reason": v["reason"]})
    ok_t, why_t = checker.grade_one(t1, None, tilde_row, replay=True, isolation=SELFTEST_ISOLATION)
    check("~scratch.txt" in changed and v["passed"] and harness.files_damaged(tilde_row) == "" and ok_t,
          "the reference answer next to a '~scratch.txt' its code left behind passes the battery, in the harness and in "
          "the checker's replay (1.8.1 as first built: FAIL, 'not one write_file creates')", (v["reason"], why_t[:160]))


def _audit_truncation(t1, sol1, lab):
    section("X3 a5 3.3.a / 3.3.b: a snapshot cut at SNAPSHOT_MAX_BYTES; the battery runs on every file")
    saved = harness.SNAPSHOT_MAX_BYTES
    harness.SNAPSHOT_MAX_BYTES = 300            # instead of 1 MiB: one file of padding before the answer is enough
    try:
        files = dict({"0000_padding.txt": "p" * 400 + "\n"}, **sol1)        # sorts before every file of the answer
        row, _, _ = lab.run(t1, ms.edit_script(files), isolation=SELFTEST_ISOLATION)
    finally:
        harness.SNAPSHOT_MAX_BYTES = saved
    meta = row["meta"]
    check(row["passed"] and meta["hidden"]["passed"] and meta["final_files_truncated"] is True
          and not any(k in meta["final_files"] for k in sol1),
          "a run whose answer lies beyond the cut of the snapshot PASSES: the battery ran on every file it changed "
          "(harness 1.8 ran it on the cut snapshot - the answer was judged as never written); the row stores the cut "
          "snapshot and says so", (row["passed"], meta["hidden"]["reason"], meta["final_files_truncated"], sorted(meta["final_files"])))
    ok_t, why_t = checker.grade_one(t1, None, row, replay=False)
    ok_r, why_r = checker.grade_one(t1, None, row, replay=True, isolation=SELFTEST_ISOLATION)
    check(ok_t and not ok_r and "truncated" in why_r,
          "checker: --trust takes the verdict of a 1.8.1 row with a cut snapshot; a replay cannot rebuild the tree (no "
          "verdict, as before)", (why_t[:100], why_r[:100]))
    for word in ("agentic-harness/1.8", "agentic-harness/1.7", None, "x"):
        old = copy.deepcopy(row)
        old["meta"]["harness"] = word
        ok_o, why_o = checker.grade_one(t1, None, old, replay=False)
        check(not ok_o and "NO VERDICT" in why_o and "1.8.1" in (checker.no_verdict(t1, old, replay=False) or ""),
              "checker --trust: a truncated row of harness %r has no verdict - before 1.8.1 its recorded verdict was taken "
              "on the cut snapshot" % (word,), why_o[:160])
    fine = copy.deepcopy(row)
    fine["meta"].update(harness="agentic-harness/1.8", final_files_truncated=False)
    check(checker.no_verdict(t1, fine, replay=False) is None, "... a row of 1.8 whose snapshot is whole keeps its verdict under --trust")
    check(harness.harness_version("agentic-harness/1.8.1") == (1, 8, 1) > (1, 8) == harness.harness_version(" agentic-harness/1.8 ")
          and harness.harness_version("agentic-harness/1.9") > harness.FULL_TREE_VERDICT_SINCE
          and harness.harness_version("agentic-harness/1.8.1x") is None and harness.harness_version(None) is None,
          "harness_version reads the version a row names as numbers (1.8.1 < 1.9)")


def _audit_containers(tmp):
    section("X4 a5 3.3.d / 3.3.e: an interrupted harness; the read-only root under --user")
    # (1) run_process: Ctrl-C while the command runs - the command and its child die with the exception
    work = os.path.join(tmp, "ctrlc")
    os.makedirs(work)
    with open(os.path.join(work, "c.py"), "w", encoding="utf-8") as f:
        f.write("import os, subprocess, sys, time\n"
                "kid = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(600)'])\n"
                "open('pids.tmp', 'w').write('%d %d' % (os.getpid(), kid.pid))\n"
                "os.replace('pids.tmp', 'pids.txt')\n"
                "time.sleep(600)\n")
    real_wait = subprocess.Popen.wait
    armed = {"on": True}

    def interrupted_wait(self, timeout=None):
        if armed["on"] and timeout == 77:
            armed["on"] = False
            deadline = time.time() + 30
            while not os.path.exists(os.path.join(work, "pids.txt")) and time.time() < deadline:
                time.sleep(0.05)
            raise KeyboardInterrupt
        return real_wait(self, timeout)
    subprocess.Popen.wait = interrupted_wait
    try:
        try:
            harness.run_process([sys.executable, "-B", "c.py"], work, 77, env=dict(os.environ))
            got = "returned"
        except KeyboardInterrupt:
            got = "KeyboardInterrupt"
    finally:
        subprocess.Popen.wait = real_wait
    try:
        with open(os.path.join(work, "pids.txt"), encoding="utf-8") as f:
            pids = [int(x) for x in f.read().split()]
    except (OSError, ValueError):
        pids = [0, 0]
    # the tree was killed before the exception went on; a busy host may take a moment to retire the processes
    # (a few seconds at most - without the kill they would live for ten minutes)
    deadline = time.time() + 5
    alive = [p for p in pids if p and pid_alive(p)]
    while alive and time.time() < deadline:
        time.sleep(0.25)
        alive = [p for p in alive if pid_alive(p)]
    for p in alive:                                 # leave nothing behind, whatever the check says
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(p)] if os.name == "nt" else ["kill", "-9", str(p)],
                       capture_output=True)
    check(got == "KeyboardInterrupt" and all(pids) and not alive,
          "run_process: Ctrl-C while a command runs - the exception goes on, and the command and the child it started are "
          "dead when it arrives (harness 1.8 left them running on a POSIX host)", (got, pids, alive))
    # (2) a container: interrupted while it runs, it is removed by name; every container command runs under
    #     `timeout -s KILL` inside the container, so a harness that dies cannot leave it running for ever
    check(harness.container_argv(["python", "x.py"], 30) == ["timeout", "-s", "KILL", str(31 + harness.CONTAINER_KILL_GRACE_S),
                                                             "python", "x.py"]
          and harness.CONTAINER_KILL_GRACE_S > 2 * harness.DOCKER_ADMIN_TIMEOUT_S,
          "container_argv: the command under timeout -s KILL, its limit + 1 + %d s (more than the two admin commands the "
          "harness may ask after the limit)" % harness.CONTAINER_KILL_GRACE_S, harness.container_argv(["python", "x.py"], 30))
    fake = FakeDocker(os.path.join(tmp, "fd"))
    try:
        iso = harness.Isolation("docker", image="img:test", docker=fake.exe).preflight()
        fake.calls(clear=True)
        host = harness.mount_dir("agentic_selftest_ctrlc_")
        armed["on"] = True

        def run_logged():
            try:
                return any(c[:1] == ["run"] for c in fake.calls())
            except ValueError:                      # the fake is writing its line right now
                return False

        def interrupted_client(self, timeout=None):
            if armed["on"] and timeout == 77:
                armed["on"] = False
                # Ctrl-C once the client has received its `docker run` (the fake logs it first thing) -
                # not after a fixed pause: on a busy host the client may not have started within one
                # second, and then there is no container to remove (a sceptic's run: 2 of 4 failed)
                deadline = time.time() + 60
                while not run_logged() and time.time() < deadline:
                    time.sleep(0.05)
                raise KeyboardInterrupt
            return real_wait(self, timeout)
        subprocess.Popen.wait = interrupted_client
        try:
            try:
                iso._container(host, ["python", "-c", "import time; time.sleep(60)"], 77)
                got = "returned"
            except KeyboardInterrupt:
                got = "KeyboardInterrupt"
        finally:
            subprocess.Popen.wait = real_wait
            _rmtree_quiet(host)
        calls = fake.calls(clear=True)
        runs = [c for c in calls if c[0] == "run"]
        name = runs[0][3] if runs else None
        shape = run_shape(runs[0]) if runs else (["no run"], None, None, None)
        wrapped = runs[0][runs[0].index("img:test") + 1:runs[0].index("img:test") + 5] if runs else []
        check(got == "KeyboardInterrupt" and name and ["rm", "-f", name] in calls and not shape[0]
              and wrapped == ["timeout", "-s", "KILL", str(78 + harness.CONTAINER_KILL_GRACE_S)]
              and shape[3] == ["python", "-c", "import time; time.sleep(60)"],
              "docker: Ctrl-C while a container runs - the harness removes it by name (docker rm -f) before the exception "
              "goes on, and the container's command ran under timeout -s KILL <limit + 1 + grace>", (got, calls, wrapped))
        # (3) the probe: whether the root is read-only, from /proc/self/mountinfo
        for mode, fragment in (("user_rw_root", "mountinfo shows the container's root file system mounted read-write"),
                               ("rw_root", "root file system is writable")):
            fake.mode(mode)
            try:
                harness.Isolation("docker", image="img:test", docker=fake.exe).preflight()
                err = None
            except harness.IsolationError as e:
                err = str(e)
            check(err is not None and fragment in err and err.endswith("Nothing was run."),
                  "probe [%s]: refused - %s" % (mode, fragment), err)
        fake.mode("ok")
    finally:
        fake.restore()
    nonce = uuid.uuid4().hex
    pdir = os.path.join(tmp, "probe_canned")
    os.makedirs(pdir)
    with open(os.path.join(pdir, harness.PROBE_FILE), "w", encoding="utf-8") as f:
        f.write(nonce)
    base_info = {"python": [3, 12, 7], "repo_writable": True, "root_writable": False, "tmp_writable": True,
                 "interfaces": ["lo"], "memory_max": "2147483648", "pids_max": "64", "cpu_max": "200000 100000",
                 "tmp_bytes": 256 * 1024 * 1024, "no_new_privs": "1", "cap_bnd": "0000000000000000"}

    def judged(root_ro, as_user):
        res = {"exit": 0, "timed_out": False, "output": "%s %s\n" % (harness.PROBE_MARK, json.dumps(dict(base_info, root_ro=root_ro)))}
        problems, verified, _ = harness.judge_probe(res, nonce, pdir, as_user=as_user)
        return any("root file system" in p for p in problems), "read-only root file system" in verified
    check(judged(True, True) == (False, True) and judged(False, True) == (True, False) and judged(None, True) == (True, False)
          and judged(False, False) == (True, False) and judged(None, False) == (False, True),
          "judge_probe: under --user the root is read-only only when mountinfo says so (a failed write proves nothing for a "
          "process that is not root); mountinfo that says read-write is refused in any case; without --user and without "
          "mountinfo the failed write still counts", [judged(*a) for a in ((True, True), (False, True), (None, True), (False, False), (None, False))])
    src = harness.PROBE_SOURCE.split("root, tmp, nonce, mark = sys.argv[1:5]")[0]
    space = {}
    exec(compile(src, "<probe>", "exec"), space)
    readings = []
    for text in (MOUNTINFO_RO, MOUNTINFO_RW, "", MOUNTINFO_RW + MOUNTINFO_RO.splitlines()[0] + "\n"):
        space["read"] = lambda path, _t=text: _t if path == "/proc/self/mountinfo" else None
        readings.append(space["mounted_ro"]("/"))
    check(readings == [True, False, None, True],
          "the probe's mounted_ro('/') reads the options of the LAST mount of '/' in /proc/self/mountinfo: ro, rw, "
          "nothing to read, and a read-only mount over a read-write one", readings)


def _rmtree_quiet(path):
    shutil.rmtree(path, ignore_errors=True)


def _audit_loop(t1, sol1, pkg1, lab, tmp, tests_file):
    section("X5 a5 3.3.f-3.3.m and 1.3.b: the loop, the request, the command line")
    w = ms.call("write_file", path=pkg1 + "/x_extra.py", content="x = 1\n")
    small = copy.deepcopy(t1)
    small["budget_tokens"] = 100
    row, _, _ = lab.run(small, [{"tool_calls": [w], "tokens": 150}, {"content": "Done."}], isolation=SELFTEST_ISOLATION)
    m = row["meta"]
    check(m["ended_by"] == "token_budget" and m["writes"] == 0 and m["tool_calls_not_executed"] == 1 and m["unfinished"] == "cap"
          and not row["passed"],
          "3.3.f: a turn that finished by itself (finish_reason tool_calls) but spent the budget: its call is not "
          "executed, ended_by token_budget next to unfinished cap (harness 1.8 wrote the file and went on)",
          (m["ended_by"], m["writes"], m["tool_calls_not_executed"], m["unfinished"]))
    big = copy.deepcopy(t1)
    big["budget_tokens"] = 1000
    row, _, _ = lab.run(big, [{"tool_calls": [ms.call("read_file", path="docs/SPEC.md")], "tokens": 990},
                              {"content": "x" * 2000, "abort": True}], isolation=SELFTEST_ISOLATION)
    m = row["meta"]
    check(m["ended_by"] == "engine_abort" and m["unfinished"] == "aborted" and row["eval_count"] == 990
          and m.get("aborted_turn_est_tokens") == int((2000 + len('""')) / 3.6) and m["usage_estimated"] is True,
          "3.3.g: 990 tokens, then a generation the engine aborted: unfinished 'aborted', not 'cap' - the estimate of the "
          "aborted turn is kept apart (meta.aborted_turn_est_tokens), not added to eval_count",
          (m["ended_by"], m["unfinished"], row["eval_count"], m.get("aborted_turn_est_tokens")))
    for word in ("LENGTH", "max_tokens", " Max_Output_Tokens "):
        row, _, _ = lab.run(t1, [{"tool_calls": [w], "finish_reason": word, "tokens": 50}, {"content": "Done."}],
                            isolation=SELFTEST_ISOLATION)
        m = row["meta"]
        check(m["ended_by"] == "length_cut" and m["writes"] == 0 and m["unfinished"] == "length" and m["done_reason"] == word,
              "3.3.h: finish_reason %r is a cut generation - its call is not executed, ended_by length_cut (the raw word "
              "stays in done_reason)" % word, (m["ended_by"], m["writes"], m["unfinished"], m["done_reason"]))
    # 3.3.i: what the conversation weighs includes the arguments of the calls the model made
    content = "# padding\n" * 4000
    row, _, _ = lab.run(t1, [{"tool_calls": [ms.call("write_file", path="notes.txt", content=content)], "prompt_tokens": 1000},
                             {"content": "Done.", "prompt_tokens": 3000}], isolation=SELFTEST_ISOLATION)
    sus = row["meta"].get("ctx_truncated_suspect") or ""
    check("3000 prompt tokens reported for a conversation of" in sus,
          "3.3.i: a conversation that holds a %d-character write_file argument, reported as 3000 prompt tokens, is a "
          "conversation the engine cut (harness 1.8 counted message texts only and saw nothing)" % len(content), sus)
    # 1.3.b: the path of a call under an alias key
    row, _, _ = lab.run(t1, [{"tool_calls": [ms.call("write_file", file=pkg1 + "/y_extra.py", content="y = 1\n")]},
                             {"tool_calls": [ms.call("read_file", filename="docs/SPEC.md")]},
                             {"tool_calls": [ms.call("list_files", directory=pkg1)]},
                             {"content": "Done."}], isolation=SELFTEST_ISOLATION)
    paths = [(c["tool"], c.get("path"), c["ok"]) for c in row["meta"]["calls"]]
    check(paths == [("write_file", pkg1 + "/y_extra.py", True), ("read_file", "docs/SPEC.md", True), ("list_files", pkg1, True)],
          "1.3.b: meta.calls[].path is the path the tool used, also under the keys file / filename / directory (harness "
          "1.8 recorded the key 'path' only)", paths)
    # 3.3.j / 3.3.k / 3.3.l / 3.3.m: the command line
    lab.mock.add("cli-final", [{"content": "Nothing to change."}])
    out = os.path.join(tmp, "cli.jsonl")

    def cli(*extra, model="cli-final", out_file=None):
        return _cli([os.path.join(HERE, "harness.py"), "--tests", tests_file] + ISO_ARGS
                    + ["--base-url", lab.mock.base_url, "--model", model, "--out", out_file or out, "--wall", "60",
                       "--only", t1["id"], "--samples", "1"] + list(extra))
    sent = lambda: len(lab.mock.requests_for("cli-final"))   # noqa: E731
    for extra in (["--body", "max_tokens=7"], ["--body", "stream=true"], ["--body", "model=\"other\""],
                  ["--body", "messages=[]"], ["--body", "tools=[]"], ["--body", "n=2"], ["--body", "max_completion_tokens=5"],
                  ["--body", " Max_Tokens =7"], ["--max-tool-calls", "0"], ["--max-tool-calls", "-1"]):
        n0 = sent()
        p = cli(*extra)
        check(p.returncode == 2 and "Nothing was run." in p.stderr and sent() == n0 and not os.path.exists(out),
              "3.3.l / 3.3.m: %s is refused - exit code 2, no request, no row" % " ".join(extra), (p.returncode, p.stderr[-200:]))
    for kw in ({"extra_body": {"max_tokens": 7}}, {"extra_body": {"stream": True}}, {"max_tool_calls": 0},
               {"max_tool_calls": -1}, {"max_tool_calls": "5"}, {"max_tool_calls": True}):
        n0 = sent()
        try:
            harness.run_agent(t1, harness.Config(base_url=lab.mock.base_url, model="cli-final", isolation=SELFTEST_ISOLATION, **kw))
            raised = None
        except ValueError as e:
            raised = str(e)
        check(raised and raised.startswith("REFUSED") and sent() == n0,
              "3.3.l / 3.3.m: run_agent with %r raises before a request is sent" % (kw,), raised)
    check(harness.run_max_calls(None, t1) == t1["max_tool_calls"] and harness.run_max_calls(5, t1) == 5
          and harness.run_max_calls(None, {}) == harness.DEFAULT_MAX_TOOL_CALLS,
          "run_max_calls: the override, else the task's value, else the default")
    p = cli("--body", "temperature=0.7")
    rows = checker.load_rows(out) if os.path.exists(out) else []
    reqs = lab.mock.requests_for("cli-final")
    check(p.returncode == 0 and len(rows) == 1 and rows[0]["meta"]["sampling"] == "custom" and rows[0]["meta"]["temp"] == 0.7
          and reqs and reqs[-1].get("temperature") == 0.7,
          "3.3.k (not a defect): --body temperature=0.7 with the default --sampling protocol runs - dict(mapping, **kw) "
          "lets the later value win, no TypeError - and the row is of the arm 'custom' with temperature 0.7",
          (p.returncode, [r["meta"].get("sampling") for r in rows], p.stderr[-300:]))
    # 3.3.j: a results file holding a row of another tests_seed, of the same instance
    row0 = rows[0] if rows else {"meta": {}}
    for seed_word, want in ((t1.get("seed"), 0), ("20261299", 2), (12345, 2)):
        own_out = os.path.join(tmp, "seed_%s.jsonl" % seed_word)
        r = copy.deepcopy(row0)
        r["meta"]["tests_seed"] = seed_word
        with open(own_out, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(r) + "\n")
        n0 = sent()
        p = cli("--body", "temperature=0.7", out_file=own_out)
        found = harness.foreign_rows(own_out, [t1])
        check(p.returncode == want and sent() == n0 and (bool(found) == (want == 2))
              and (want == 0 and "[skip]" in p.stdout or want == 2 and "another instance set" in p.stderr),
              "3.3.j: a results file whose row says tests_seed %r (the task's own instance, the tests file says %r): %s"
              % (seed_word, t1.get("seed"), "its cell is done - skipped" if want == 0 else
                 "refused, exit code 2 - not taken for a finished cell (harness 1.8 skipped it)"),
              (p.returncode, found, p.stdout[-200:], p.stderr[-200:]))


def _audit_parsing(t1, lab):
    section("X6 normalisation 3.3.a-3.3.g: reasoning tags and tool calls written as text")
    tc = '<tool_call>\n{"name": "read_file", "arguments": {"path": "docs/SPEC.md"}}\n</tool_call>'
    read = [("read_file", {"path": "docs/SPEC.md"})]

    def calls(text):
        return [(c.name, c.args) for c in harness.text_calls(text)[0]]
    cases = [
        ("Gemma-4: thought, then a final channel holding the call", "<|channel>thought\nplan<channel|><|channel>final\n%s<channel|>" % tc, read),
        ("Gemma-4: one thought block, the call, one stray <channel|>", "<|channel>thought\nplan<channel|>%s<channel|>" % tc, read),
        ("Gemma-4: the opener twice, then the call", "<|channel>thought<|channel>thought\nplan<channel|>%s" % tc, read),
        ("Gemma-4: an empty second thought block before the call", "<|channel>thought\nplan\n\n<|channel>thought<channel|>%s" % tc, read),
        ("Inkling-2: thinking block, call, a text block closed", "<|content_thinking|>plan<|end_message|>%s<|end_message|>" % tc, read),
        ("Gemma-4: the stored shape", "<|channel>thought\nplan<channel|>%s" % tc, read),
        ("Gemma-4: a call inside an unclosed thought block", "<|channel>thought\nplan %s" % tc, []),
        ("Inkling-2: a call inside the thinking block", "<|content_thinking|>plan %s<|end_message|>Done." % tc, []),
        ("harmony: analysis to=self, then to=user", "<|start|>assistant to=self<|message|>%s<|end|><|start|>assistant to=user"
                                                     "<|message|>Done, the fix is in place.<|end|>" % tc, []),
        # a sceptic's finding of 2026-12-11: 1.8.1 as first built took a lone <|end_message|> for the end of reasoning
        # and lost the call before it (harness 1.8 and bench/grader.py: it closes only a <|content_thinking|> block)
        ("Inkling-2: a call, then the closer of its text block - no thinking block", "%s<|end_message|>" % tc, read),
        ("Inkling-2: text, a call, the closer of the text block", "I will read the spec.\n%s\n<|end_message|>" % tc, read),
        # pinned: a lone <channel|> as the first Gemma-4 marker is the close-only form of a prefilled thought block -
        # what comes before it is reasoning, as harness 1.8 read every <channel|> (a call drafted there is no call)
        ("Gemma-4: a lone <channel|> after a call (prefilled thought block)", "%s<channel|>" % tc, []),
        ("Gemma-4: prefilled thought block, then the call", "plan<channel|>%s" % tc, read),
    ]
    for label, text, want in cases:
        check(calls(text) == want, "3.3.a/d: %s" % label, calls(text))
    check(harness.text_calls("<|start|>assistant to=self<|message|>hmm<|end|>assistant to=user<|message|>Done, the fix is in "
                             "place.<|end|>")[1].startswith("Done, the fix is in place."),
          "3.3.d: harmony - the answer after to=user is the visible text, what to=self says is not")
    code = 's = "</think>"\nend = "<channel|> <|end_message|> to=user<|message|>"\n'
    w = {"name": "write_file", "arguments": {"path": "p.py", "content": code}}
    for label, text in (("alone", "<tool_call>%s</tool_call>" % json.dumps(w)),
                        ("after reasoning", "<think>plan</think><tool_call>%s</tool_call>" % json.dumps(w)),
                        ("as <function=...>", "<function=write_file>%s</function>" % json.dumps(w["arguments"]))):
        check(calls(text) == [("write_file", w["arguments"])],
              "3.3.c: a reasoning tag inside a write_file argument is file content (%s) - harness 1.8 cut the message at "
              "the last '</think>' and lost the call" % label, calls(text))
    check(calls('<think>{"name": "run_tests", "arguments": {}}</think>All done.') == []
          and calls('<think>I should call <tool_call>{"name": "run_tests"}</tool_call>') == [],
          "3.3.c: ... a call drafted inside reasoning is still no call")
    # ... and the same reading in the loop: the assistant message prompt mode puts back into the conversation, and
    # the unparsed-call diagnostics (a sceptic's finding of 2026-12-11: they still cut at the '</think>' in the file)
    raw = "<tool_call>%s</tool_call>" % json.dumps(w)
    row, _, reqs = lab.run(t1, [{"content": raw}, {"content": "Done."}], tool_mode="prompt", isolation=SELFTEST_ISOLATION)
    back = [m["content"] for m in (reqs[-1]["messages"] if reqs else []) if m.get("role") == "assistant"]
    check(row["meta"]["final_files"].get("p.py") == code and back[:1] == [raw],
          "3.3.c: prompt mode - the call runs, and the model is given back its own turn whole (as first built, 1.8.1 put "
          "back the tail after the '</think>' inside the file)", (sorted(row["meta"]["final_files"]), back[:1]))
    row, _, _ = lab.run(t1, [{"content": raw}], tool_mode="native", text_fallback=False, isolation=SELFTEST_ISOLATION)
    check(row["meta"].get("unparsed_call_suspect") is True and raw in (row.get("response") or ""),
          "3.3.c: native mode without the text fallback - a final message that is a tagged call holding '</think>' is "
          "kept whole and flagged as a call nobody parsed (as first built, 1.8.1 cut it at the '</think>': no flag)",
          (row["meta"].get("unparsed_call_suspect"), (row.get("response") or "")[:120]))
    ok = '<tool_call>{"name": "read_file", "arguments": {"path": "a.py"}}</tool_call>'
    broken = '<tool_call>{"name": "write_file", "arguments": {"path": "b.py", "content": "x' + "\n" + 'y"}}</tool_call>'
    got = [(c.name, c.args, bool(c.error)) for c in harness.text_calls(ok + "\n" + broken + "\n" + ok)[0]]
    check(got == [("read_file", {"path": "a.py"}, False), ("write_file", {}, True), ("read_file", {"path": "a.py"}, False)],
          "3.3.e: a broken call next to calls that parsed is a FAILED call, in its place (harness 1.8 dropped it)", got)
    unk = harness.text_calls('<tool_call>\n{"name": "run_shell", "arguments": {"cmd": "pytest"}}\n</tool_call>')[0]
    res = harness.execute_tool(unk[0], {}, None, {"writes": 0, "refused": 0, "test_runs": []}) if unk else ("", True)
    check(len(unk) == 1 and unk[0].name == "run_shell" and not res[1] and "unknown tool" in res[0],
          "3.3.f: a call to a tool that does not exist, inside a call tag, is a call that fails with 'unknown tool' - as in "
          "native mode (harness 1.8 took the turn for the final answer)", (len(unk), res))
    crlf = ('<function=write_file>\r\n<parameter=path>\r\na.py\r\n</parameter>\r\n<parameter=content>\r\nx = 1\r\n\r\n'
            '</parameter>\r\n</function>')
    check(calls(crlf) == [("write_file", {"path": "a.py", "content": "x = 1\r\n"})]
          and calls(crlf.replace("\r\n", "\n")) == [("write_file", {"path": "a.py", "content": "x = 1\n"})],
          "3.3.g: CRLF around a <parameter> value is cut at both ends, as LF is (harness 1.8 left 'a.py\\r')", calls(crlf))
    # 3.3.b: one megabyte of unclosed markers of each dialect (and of JSON and parameter openers): linear time, no crash
    slow, crashed = {}, {}
    for name, blob in (("inkling", "<|content_thinking|>"), ("gemma", "<|channel>thought"), ("gemma-close", "<channel|>"),
                       ("think", "<think>"), ("harmony", "to=self<|message|>"), ("tool_call", "<tool_call>"),
                       ("parameter", "<function=write_file><parameter=a>"), ("json-array", "<tool_call>["),
                       ("json-object", '<tool_call>{"a":'), ("json-string", '<tool_call>["'), ("bare-bracket", "["),
                       ("fence", "```json\n["), ("python", "<tool_call>f(")):
        text = blob * (1000000 // len(blob))
        t0 = time.process_time()
        try:
            harness.text_calls(text)
            harness.strip_reasoning(text)
        except Exception as e:                         # RecursionError / MemoryError escaped until harness 1.8.1
            crashed[name] = "%s: %s" % (type(e).__name__, str(e)[:80])
        took = time.process_time() - t0
        if took > 10:
            slow[name] = round(took, 1)
    check(not slow and not crashed,
          "3.3.b: text_calls + strip_reasoning on 1 MB of unclosed markers of each dialect take under 10 CPU seconds each "
          "and raise nothing (harness 1.8: <|content_thinking|> took time quadratic in their number; a run of '[' raised "
          "RecursionError and one of '[\"' MemoryError, out of the turn)", (slow, crashed))


def _audit_checker_cli(t1, sol1, lab, tmp, tests_file):
    section("X7 a6 4.3.a / 4.3.g / 4.3.h / 4.3.i: a meta that is not an object; lines that are not rows; the exit codes; INCOMPLETE")
    good, _, _ = lab.run(t1, ms.edit_script(sol1), isolation=SELFTEST_ISOLATION)
    check(good["passed"], "a row of the reference answer passes", good["meta"]["hidden"]["reason"])
    # 4.3.a: from code - grade_one, no_verdict and score() (both cell rules) answer a damaged row, not an AttributeError
    for meta in ("abc", [1], 5, True):
        bad = dict(copy.deepcopy(good), meta=meta, model="m-%s" % type(meta).__name__)
        named = "damaged row: meta is not an object (%s)" % type(meta).__name__
        said = []
        for replay in (True, False):
            ok, why = checker.grade_one(t1, None, bad, replay=replay, isolation=SELFTEST_ISOLATION)
            said.append((ok, why.startswith(named), checker.no_verdict(t1, bad, replay=replay) == named))
        uses = [False] + ([True] if checker._scoring() is not None else [])
        for use in uses:
            for replay in (True, False):
                errors = {}
                try:
                    table = checker.score([t1], [good, bad], replay=replay, isolation=SELFTEST_ISOLATION, errors=errors,
                                          use_scoring=use)
                except Exception as e:                  # harness 1.8: AttributeError ('str' object has no attribute 'get')
                    table = "%s: %s" % (type(e).__name__, e)
                said.append((use, replay, sorted(table) if isinstance(table, dict) else table,
                             "meta is not an object" in str(errors.get(bad["model"], {}).get(t1["id"]))))
            try:
                checker.score([t1], [bad], replay=False, use_scoring=use)
                raised = None
            except checker.DamagedCell as e:
                raised = "DamagedCell"
            except Exception as e:
                raised = type(e).__name__
            said.append(("raises", use, raised))
        want = [(False, True, True)] * 2
        for use in uses:
            want += [(use, True, [good["model"]], True), (use, False, [good["model"]], True)] + [("raises", use, "DamagedCell")]
        check(said == want,
              "4.3.a: a row whose meta is %r is a damaged row - grade_one and no_verdict say so, score() leaves its cell "
              "unscored (DamagedCell) and scores the other one, with either cell rule (harness 1.8: AttributeError)" % (meta,),
              said)
    # 4.3.g / 4.3.i: the command line
    good_line = json.dumps(good)
    lines_of = {"broken": [good_line, "{broken"], "text": ["\"a text\""], "meta_text": [json.dumps(dict(good, meta="abc"))],
                "model_list": [json.dumps(dict(good, model=["a"]))], "deep": ["[" * 100000],
                "null": [good_line, "null"]}
    got = {}
    for name, lines in lines_of.items():
        path = os.path.join(tmp, "x7_%s.jsonl" % name)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
        for extra in (["--trust"], ISO_ARGS):
            p = _cli([os.path.join(HERE, "checker.py"), tests_file, path, "--arm", "all"] + extra)
            got[(name, extra[0])] = (p.returncode, "| model |" in p.stdout, "Nothing was scored" in p.stderr,
                                     "Traceback" in p.stderr, ("line %d" % len(lines)) in p.stderr)
    check(all(v == (1, False, True, False, True) for v in got.values()),
          "4.3.g: a results file with a line that is not a row (broken JSON, a text, a meta that is a text, a model that "
          "is a list, 100000 '[', null) scores NOTHING - exit code 1, no table, the line named, no traceback, with "
          "--trust and with a replay (harness 1.8: the line was skipped with a warning, the rest scored, exit code 0)",
          {k: v for k, v in got.items() if v != (1, False, True, False, True)})
    ok_file = os.path.join(tmp, "x7_good.jsonl")
    with open(ok_file, "w", encoding="utf-8", newline="\n") as f:
        f.write(good_line + "\n")
    utf16 = os.path.join(tmp, "x7_utf16.jsonl")
    with open(utf16, "w", encoding="utf-16") as f:
        f.write(good_line + "\n")
    bad_tests = os.path.join(tmp, "x7_tests_broken.json")
    with open(bad_tests, "w", encoding="utf-8") as f:
        f.write("{not a tests file")
    odd_tests = os.path.join(tmp, "x7_tests_odd.json")
    with open(odd_tests, "w", encoding="utf-8") as f:
        json.dump({"tests": [{"no": "id"}]}, f)
    chk = os.path.join(HERE, "checker.py")
    fake = FakeDocker(os.path.join(tmp, "x7_fd"))
    try:
        no_daemon = _cli([chk, tests_file, ok_file, "--isolation", "docker", "--docker-image", "img:x7"],
                         env=fake.env_path("no_daemon"))
    finally:
        fake.restore()
    codes = {
        "fine, --trust": (_cli([chk, tests_file, ok_file, "--trust"]), 0),
        "fine, replayed": (_cli([chk, tests_file, ok_file] + ISO_ARGS), 0),
        "no results file": (_cli([chk, tests_file, os.path.join(tmp, "x7_absent.jsonl"), "--trust"]), 1),
        "results file in UTF-16": (_cli([chk, tests_file, utf16, "--trust"]), 1),
        "tests file not JSON": (_cli([chk, bad_tests, ok_file, "--trust"]), 1),
        "tests file without ids": (_cli([chk, odd_tests, ok_file, "--trust"]), 1),
        "docker daemon not there (start-up check)": (no_daemon, 1),
        "three paths": (_cli([chk, tests_file, ok_file, ok_file, "--trust"]), 2),
        "no isolation, no --trust": (_cli([chk, tests_file, ok_file]), 2),
        "--isolation none without words": (_cli([chk, tests_file, ok_file, "--isolation", "none"]), 2),
    }
    wrong = {k: (p.returncode, want, p.stderr[-200:]) for k, (p, want) in codes.items()
             if p.returncode != want or "Traceback" in p.stderr or (want and "| model |" in p.stdout)}
    check(not wrong,
          "4.3.i: the exit codes of the four other checkers of bench/v2 - 0 every cell scored; 1 nothing scored (no "
          "results file, a file not UTF-8, a tests file that cannot be read, docker not there); 2 the command line; 3 a "
          "cell not scored (X1) - and no traceback (harness 1.8: 2 for a missing file and a failed isolation, a "
          "traceback for the tests file and for UTF-16)", wrong)
    # 4.3.h (integration of the fixes, 2026-12-12): a mean over a part of the tasks, or over cells of unequal size, is
    # marked INCOMPLETE below the table, as the four other checkers mark it; a complete model is not marked
    with open(tests_file, encoding="utf-8") as f:
        full_doc = json.load(f)
    one_doc = dict(full_doc, tests=[t for t in full_doc["tests"] if t.get("id") == t1["id"]])
    one_tests = os.path.join(tmp, "x7_tests_one.json")
    with open(one_tests, "w", encoding="utf-8") as f:
        json.dump(one_doc, f)
    k2_file = os.path.join(tmp, "x7_k2.jsonl")
    with open(k2_file, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(dict(good, sample=0)) + "\n" + json.dumps(dict(good, sample=1)) + "\n")
    # two tasks, the first with two samples and the second with one: cells of unequal size
    loaded = harness.load_tests(tests_file)["tests"]
    t_b = [t for t in loaded if t["id"] != t1["id"]][0]
    two_doc = dict(full_doc, tests=[t for t in full_doc["tests"] if t.get("id") in (t1["id"], t_b["id"])])
    two_tests = os.path.join(tmp, "x7_tests_two.json")
    with open(two_tests, "w", encoding="utf-8") as f:
        json.dump(two_doc, f)
    uneq_file = os.path.join(tmp, "x7_uneq.jsonl")
    with open(uneq_file, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(dict(good, sample=0)) + "\n" + json.dumps(dict(good, sample=1)) + "\n"
                + json.dumps(dict(good, sample=0, test_id=t_b["id"], meta=dict(good["meta"], instance=harness.instance_id(t_b)))) + "\n")
    # --arm all: the row comes from harness.Config's default, which sends no sampler field
    part = _cli([chk, tests_file, ok_file, "--trust", "--arm", "all"])
    whole = _cli([chk, one_tests, ok_file, "--trust", "--arm", "all"])
    whole_k2 = _cli([chk, one_tests, k2_file, "--trust", "--arm", "all"])
    uneq = _cli([chk, two_tests, uneq_file, "--trust", "--arm", "all"])
    mark = "INCOMPLETE %s: " % good["model"]
    said = [(part.returncode, (mark + "rows for 1 of ") in part.stdout, "| %s |" % good["model"] in part.stdout),
            (whole.returncode, "INCOMPLETE" in whole.stdout, "| %s | 1/1 |" % good["model"] in whole.stdout),
            (whole_k2.returncode, "INCOMPLETE" in whole_k2.stdout, "| %s | 2/2 |" % good["model"] in whole_k2.stdout),
            (uneq.returncode, (mark + "its cells hold 1 to 2 samples") in uneq.stdout)]
    check(said == [(0, True, True), (0, False, True), (0, False, True), (0, True)],
          "4.3.h: a model with rows for 1 of the tasks is marked 'INCOMPLETE <model>: rows for 1 of N tasks' below the "
          "table, and one whose cells hold 1 and 2 samples is marked too (its mean is no suite score; exit code 0, as in "
          "the four other checkers); the same row against a tests file of that one task, with one or two samples, is not "
          "marked (until 2026-12-12 nothing marked a partial run)",
          (said, part.stdout[-400:], whole.stdout[-300:], uneq.stdout[-400:], uneq.stderr[-300:]))


def check_second_python(also_python, doc, index, ref_dir, label):
    """The references of every task and every alternative / wrong answer of ag06 (and the
    state-restoring ag05 answer) get the same verdict under another interpreter."""
    tests = {t["id"]: t for t in doc["tests"]}
    t5, t6 = tests["ag05_two_reports"], tests["ag06_build_graph"]
    try:
        other = subprocess.run([also_python, "-c", "import sys; print(sys.version.split()[0])"],
                               capture_output=True, text=True, timeout=60).stdout.strip()
    except (OSError, subprocess.SubprocessError) as e:
        other = ""
        check(False, "--also-python: %s cannot be run" % also_python, e)
    if not other:
        return
    check(other.split(".")[:2] != sys.version.split()[0].split(".")[:2],
          "--also-python is another Python version (%s vs %s)" % (other, sys.version.split()[0]))
    for t in doc["tests"]:
        v = harness.run_hidden(t, ms.load_ref(ref_dir, t["id"]), python=also_python)
        check(v["passed"], "Python %s, %s: the reference of %s passes" % (other, label, t["id"]), v["reason"] + " | " + v["detail"])
    entry = index["tasks"][t6["id"]]
    kinds = ["alt/" + k for k in entry["alt"]] + ["wrong/" + k for k, w in entry["wrong"].items() if not w.get("slow")]
    kinds.append(("wrong/snapshot_undo", t5))
    for kind in kinds:
        t, kind = (kind[1], kind[0]) if isinstance(kind, tuple) else (t6, kind)
        files = ms.load_ref(ref_dir, t["id"], kind)
        here_v = checker.grade_files(t, files)
        there_v = harness.run_hidden(t, files, python=also_python)
        check(here_v["passed"] == there_v["passed"] and sorted(here_v["failed"]) == sorted(there_v["failed"]),
              "Python %s gives the same verdict as %s for %s %s %s (%s)" % (
                  other, sys.version.split()[0], label, t["id"].split("_")[0], kind, "pass" if here_v["passed"] else "fail"),
              (here_v["reason"], there_v["reason"]))
    note("%s: verdicts identical under Python %s and %s" % (label, sys.version.split()[0], other))


# ---- S: what a seed changes -----------------------------------------------------------------
# Fourth external review, 3.1.  The 24 seeds on which the suites of Benchmark v2.0 measure how
# much of a task its seed draws.  What is said here about the GENERATOR is checked on these and
# on the seeds of part D - constants of this file - and never by comparing the live set with the
# public one: a live seed is rotated, and no check may be true for one season only.  The one
# thing checked on the two sets on disk is what the generator guarantees for EVERY seed.
WIDTH_SEEDS = [910000 + 7919 * k for k in range(24)]
MIN_TEXTS = 12          # different opening messages every task must show over the 24 seeds
MIN_ANSWERS = 4         # different reference answers (apart from the names) every task must show


def _fp(obj):
    import hashlib
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def seed_width(seeds=WIDTH_SEEDS):
    """Per task over `seeds`, built without running anything: the different opening messages,
    repositories, hidden batteries and reference answers (apart from the seeded names:
    gen.answer_key); in how many seeds the opening message or the answer is the public
    instance's; in how many the task was drawn again (gen.instantiate)."""
    pub = {mod.ID: gen.public_instance(mod) for mod in gen.TASK_MODULES}
    pub_text = {tid: gen.common.make_prompt(spec["statement"]) for tid, spec in pub.items()}
    pub_key = {tid: gen.answer_key(spec) for tid, spec in pub.items()}
    out = {tid: {"texts": set(), "repos": set(), "hidden": set(), "answers": set(), "same_text": 0, "same_answer": 0,
                 "same_file": 0, "redrawn": 0, "files": set(), "largest": 0, "keys": []} for tid in pub}
    for seed in seeds:
        doc, _, specs = gen.build_suite(seed, verify=False)
        again = dict(gen.REDRAWN)
        for t in doc["tests"]:
            w, key = out[t["id"]], gen.answer_key(specs[t["id"]])
            w["texts"].add(t["prompt"])
            w["repos"].add(_fp(t["files"]))
            w["hidden"].add(_fp(t["hidden"]["files"]))
            w["answers"].add(_fp(key))
            w["keys"].append(_fp(key))                                     # in the order of `seeds`: for same_answer_pairs
            w["same_text"] += t["prompt"] == pub_text[t["id"]]
            w["same_answer"] += key == pub_key[t["id"]]
            w["same_file"] += bool(gen.public_files_in(specs[t["id"]], pub[t["id"]], t["id"]))
            w["redrawn"] += t["id"] in again
            w["files"].add(len(t["files"]))                               # how many files the repository has
            w["largest"] = max(w["largest"], max(len(v) for v in t["files"].values()))
    return out


def same_answer_pairs(keys):
    """The pairs (i, j), i < j, of positions in `keys` - one task's answer keys in the order of the
    seeds - that hold the same key: two seeds, neither of them the public one, that drew the same
    rules for the task.  The generator does not keep such seeds apart (it knows the public instance
    only), and the answer to one is then the answer to the other but for the names."""
    return [(i, j) for i in range(len(keys)) for j in range(i + 1, len(keys)) if keys[i] == keys[j]]


def public_answer_on(test, names, public_files, public_names):
    """The hidden battery of `test` - an instance whose seeded names are `names` - run on the
    PUBLIC instance's reference answer.  -> (verdict for its files as they are, verdict with the
    public instance's names exchanged for this instance's)."""
    return (harness.run_hidden(test, public_files),
            harness.run_hidden(test, gen.common.retarget(public_files, public_names, names)))


def seed_table():
    """`selftest.py --seed-table`: the two tables of README.md ("Seeds").  For each of the 24 fixed
    seeds the set is generated WITH verification (the reference passes, the untouched repository
    fails, the public reference with its names exchanged fails - gen.py refuses the set otherwise)
    and the public reference is run once more as its files are.  Then what a seed does NOT protect
    from: for every pair of the 24 seeds that drew the same answer for a task (gen.answer_key - the
    same rules, other names), the reference answer of the first seed, its names exchanged for the
    second's, is run against the hidden battery of the second."""
    section("the 24 fixed seeds 910000 + 7919*k: what a seed changes, measured (every battery is run)")
    width = seed_width()
    pub = {mod.ID: gen.public_instance(mod) for mod in gen.TASK_MODULES}
    passes = {tid: [0, 0] for tid in pub}
    made = {}           # seed -> (tests by id, seeded names by id, reference answer by id)
    for n, seed in enumerate(WIDTH_SEEDS, 1):
        try:
            doc, index, specs = gen.build_suite(seed)
        except SystemExit as e:
            check(False, "seed %d: generation" % seed, e)
            continue
        tests = {t["id"]: t for t in json.loads(json.dumps(doc))["tests"]}
        made[seed] = (tests, {tid: index["tasks"][tid]["names"] for tid in tests},
                      {tid: dict(specs[tid]["solution"]) for tid in tests})
        for t in tests.values():
            as_is, moved = public_answer_on(t, index["tasks"][t["id"]]["names"], pub[t["id"]]["solution"], pub[t["id"]]["names"])
            passes[t["id"]][0] += as_is["passed"]
            passes[t["id"]][1] += moved["passed"]
        print("  [%5.0fs] seed %d (%d of %d) generated and tried" % (time.time() - T0, seed, n, len(WIDTH_SEEDS)), flush=True)
    print("\n| task | opening messages | repositories | hidden batteries | reference answers apart from names | drawn again | "
          "public reference passes: files as they are | public reference passes: names exchanged |")
    print("|---|---|---|---|---|---|---|---|")
    for tid, w in width.items():
        print("| `%s` | %d | %d | %d | %d | %d | %d | %d |" % (
            tid.split("_")[0], len(w["texts"]), len(w["repos"]), len(w["hidden"]), len(w["answers"]), w["redrawn"],
            passes[tid][0], passes[tid][1]))
    check(all(len(w["texts"]) >= MIN_TEXTS for w in width.values()), "every task: at least %d opening messages" % MIN_TEXTS)
    check(not any(a or b for a, b in passes.values()),
          "the reference answer of the public instance passes the hidden battery of no task of none of the 24 seeds", passes)

    section("the same 24 seeds against EACH OTHER: pairs of seeds that drew the same answer for a task")
    all_pairs = len(WIDTH_SEEDS) * (len(WIDTH_SEEDS) - 1) // 2
    rows, not_passed, any_task = [], [], set()
    for tid, w in width.items():
        pairs = [(WIDTH_SEEDS[i], WIDTH_SEEDS[j]) for i, j in same_answer_pairs(w["keys"])]
        any_task.update(pairs)
        tried = passed = 0
        for a, b in pairs:
            if a not in made or b not in made:
                continue
            moved = gen.common.retarget(made[a][2][tid], made[a][1][tid], made[b][1][tid])
            tried += 1
            if harness.run_hidden(made[b][0][tid], moved)["passed"]:
                passed += 1
            else:
                not_passed.append((tid, a, b))
        rows.append((tid, len(pairs), tried, passed))
        print("  [%5.0fs] %s: %d of the %d pairs share the answer; the answer of the first seed passes the battery of the "
              "second in %d of %d" % (time.time() - T0, tid, len(pairs), all_pairs, passed, tried), flush=True)
    print("\n| task | pairs of seeds, of %d, with the same reference answer apart from the names | of these: the answer of "
          "the first seed, names exchanged, passes the hidden battery of the second |" % all_pairs)
    print("|---|---|---|")
    for tid, n_pairs, tried, passed in rows:
        print("| `%s` | %d | %d of %d |" % (tid.split("_")[0], n_pairs, passed, tried))
    print("\npairs of seeds, of %d, that share the answer of at least one of the six tasks: %d" % (all_pairs, len(any_task)))
    check(not not_passed, "two seeds with the same answer key: the reference answer of one, its names exchanged, passes the "
                          "hidden battery of the other - gen.answer_key is the whole of what an answer has to do", not_passed[:6])


SEEDS_HEADING = "## Seeds: the public set and the live set"


def excepted_note():
    """What a check says about the families of gen.PROMPT_MAY_EQUAL_PUBLIC: nothing while it is empty."""
    listed = tuple(gen.PROMPT_MAY_EQUAL_PUBLIC)
    return " - apart from the families of gen.PROMPT_MAY_EQUAL_PUBLIC: %s" % ", ".join(listed) if listed else ""


def check_seeds(doc, index, pub_file, live_doc, live_index, live_file):
    """Part S.  `doc`, `index`: the public set; the live set when it is there.
    A family named in gen.PROMPT_MAY_EQUAL_PUBLIC is excused from the first condition of the redraw rule -
    its opening message may be the public one - and from nothing else: the checks of the opening message
    (the 24 fixed seeds, the two sets on disk) leave it out, the checks of the answer do not. (Until the pass
    of 2026-12-09 this part required the constant to be empty, so a family listed there - which is what the
    generator's own message tells one to do for a family with one wording - turned the selftest red.)"""
    excused = tuple(gen.PROMPT_MAY_EQUAL_PUBLIC)
    section("S1 what a seed changes, on the 24 fixed seeds 910000 + 7919*k (built, nothing is run)")
    pub_file_text = {t["id"]: t["prompt"] for t in doc["tests"]}
    width = seed_width()
    print("    %-22s %8s %8s %8s %8s %12s %18s" % ("task", "messages", "repos", "hidden", "answers", "drawn again",
                                                   "same-answer pairs"))
    for tid, w in width.items():
        print("    %-22s %8d %8d %8d %8d %12d %18d" % (tid, len(w["texts"]), len(w["repos"]), len(w["hidden"]), len(w["answers"]),
                                                       w["redrawn"], len(same_answer_pairs(w["keys"]))))
    n = len(WIDTH_SEEDS)
    note("same-answer pairs: of the %d pairs of these seeds, the pairs that drew the same reference answer apart from the "
         "names. The generator keeps every seed apart from the PUBLIC instance, not two other seeds from each other "
         "(`--seed-table` runs the answer of one on the battery of the other)" % (n * (n - 1) // 2))
    check(all(gen.common.make_prompt(gen.public_instance(mod)["statement"]) == pub_file_text[mod.ID] for mod in gen.TASK_MODULES),
          "seeds: the public instance the generator builds in memory has the opening message tests_public.json holds")
    check(n == 24 and all(len(w["texts"]) >= MIN_TEXTS for tid, w in width.items() if tid not in excused),
          "seeds: over the 24 fixed seeds every task shows at least %d different opening messages%s" % (MIN_TEXTS, excepted_note()),
          {tid: len(w["texts"]) for tid, w in width.items()})
    check(all(len(w["repos"]) == n == len(w["hidden"]) for w in width.values()),
          "seeds: ... and %d different repositories and %d different hidden batteries" % (n, n),
          {tid: (len(w["repos"]), len(w["hidden"])) for tid, w in width.items()})
    check(not any((w["same_text"] and tid not in excused) or w["same_answer"] or w["same_file"] for tid, w in width.items()),
          "seeds: in none of them is an opening message word for word the public one%s, or a reference answer the public "
          "one with the names exchanged, or a single file of a reference answer the public file of the same place (the "
          "files of gen.ONE_TEXT_FILES excepted)" % excepted_note(),
          {tid: (w["same_text"], w["same_answer"], w["same_file"]) for tid, w in width.items()})
    check(all(len(w["answers"]) >= MIN_ANSWERS for w in width.values()),
          "seeds: every task has at least %d different reference answers apart from the names - a seed draws what a "
          "correct answer has to DO (a rule, a threshold, an order, a format), not only what things are called" % MIN_ANSWERS,
          {tid: len(w["answers"]) for tid, w in width.items()})
    # what the README's context arithmetic rests on ("One run"): no shipped file is longer than a cut run_tests output
    cut = harness.TEST_OUTPUT_HEAD + harness.TEST_OUTPUT_TAIL + 150
    check(all(8 <= min(w["files"]) and max(w["files"]) <= 11 and w["largest"] < cut for w in width.values()),
          "seeds: in all of them a repository has 8 to 11 files, and its largest file is shorter than a cut run_tests "
          "output (%d characters; the largest file is %d) - the README's context arithmetic" % (
              cut, max(w["largest"] for w in width.values())),
          {tid: (sorted(w["files"]), w["largest"]) for tid, w in width.items()})
    import keyword
    pools = gen.common.NAME_POOLS
    stdlib = set(getattr(sys, "stdlib_module_names", ()))
    bad_names = sorted(name for pool in pools.values() for name in pool
                       if not name.isidentifier() or name != name.lower() or keyword.iskeyword(name) or name in stdlib)
    check(set(pools) == {t["id"] for t in doc["tests"]} and all(len(p) == len(set(p)) >= 100 for p in pools.values()) and not bad_names,
          "seeds: every task draws its package name from a pool of at least 100 (%s): lower-case identifiers, none a "
          "keyword or a module of this interpreter's standard library" % ", ".join(str(len(p)) for p in pools.values()), bad_names)

    section("S2 the rule that draws a task again until it differs from the public instance (gen.instantiate)")
    import random

    class FakeTask:
        """A task family whose draws are scripted: (statement, answer template) per draw, the last one repeated."""
        ID = "zz_scripted_task"

        def __init__(self, draws):
            self.draws, self.streams = list(draws), []

        def build(self, rng):
            statement, answer = self.draws[min(len(self.streams), len(self.draws) - 1)]
            self.streams.append(rng.random())
            name = "pkg%d" % len(self.streams)
            return {"statement": statement, "names": [name], "solution": {name + "/core.py": answer % name,
                                                                          "tests/test_core.py": "seeded %d" % len(self.streams)}}

    rule = "import %s\nRULE = {}\n"
    public = {"statement": "P", "names": ["pubpkg"], "solution": {"pubpkg/core.py": rule.format(1) % "pubpkg",
                                                                  "tests/test_core.py": "public"}}
    seed = 987654321
    fake = FakeTask([("P", rule.format(2)), ("P", rule.format(3)), ("Q", rule.format(1)), ("Q", rule.format(4)), ("R", rule.format(5))])
    spec, redraws, back = gen.instantiate(fake, seed, public=public)
    streams = [random.Random("%d/%s" % (seed, fake.ID)).random()] + [
        random.Random("%d/%s/redraw-%d" % (seed, fake.ID, k)).random() for k in (1, 2, 3)]
    check(redraws == 3 and spec["statement"] == "Q" and spec["solution"]["pkg4/core.py"] == rule.format(4) % "pkg4"
          and fake.streams == streams and back is public,
          "redraw: a draw whose opening message is the public one is dropped, and so is one whose reference answer is "
          "the public one with the names exchanged (its visible-test file may differ); the first draw that differs in "
          "both is taken, and draw k comes from the stream '<seed>/<id>/redraw-k' - a function of the seed alone",
          (redraws, spec["statement"], len(fake.streams)))

    def refused(fake, **kw):
        try:
            gen.instantiate(fake, seed, public=public, **kw)
            return None
        except SystemExit as e:
            return str(e)
    one_wording = FakeTask([("P", rule.format(2))])
    said = refused(one_wording, max_redraws=5)
    check(said is not None and len(one_wording.streams) == 6 and "word for word" in said and "PROMPT_MAY_EQUAL_PUBLIC" in said
          and said.startswith(one_wording.ID) and str(seed) not in said,
          "redraw: a family whose opening message has ONE wording stops the generator - loudly, naming the exceptions "
          "constant, without showing the seed - after the allowed number of draws", said)
    excepted = FakeTask([("P", rule.format(2))])
    spec, redraws, _ = gen.instantiate(excepted, seed, public=public, exceptions=(excepted.ID,))
    same_answer = FakeTask([("Q", rule.format(1))])
    said = refused(same_answer, max_redraws=5)
    said_x = refused(FakeTask([("P", rule.format(1))]), max_redraws=5, exceptions=(FakeTask.ID,))
    check(redraws == 0 and spec["statement"] == "P" and said is not None and "with the names exchanged" in said
          and said_x is not None and "with the names exchanged" in said_x,
          "redraw: a family named in the exceptions is generated with the public opening message; the exception does not "
          "cover the reference answer - an answer that is the public one with the names exchanged still stops the "
          "generator", (redraws, said, said_x))
    own = FakeTask([("P", rule.format(1))])
    spec, redraws, back = gen.instantiate(own, gen.PUBLIC_SEED, public=public)
    check(redraws == 0 and back is None and len(own.streams) == 1 and gen.MAX_REDRAWS >= 20,
          "redraw: the public seed gives its first draw", (redraws, gen.MAX_REDRAWS))

    # the third condition (2026-12-09): an answer of two files must not be HALF the public answer
    class TwoFiles(FakeTask):
        """As FakeTask, with an answer of two files: (statement, core template, util text) per draw."""
        ID = "zz_two_file_task"

        def build(self, rng):
            statement, core, util = self.draws[min(len(self.streams), len(self.draws) - 1)]
            self.streams.append(rng.random())
            name = "pkg%d" % len(self.streams)
            return {"statement": statement, "names": [name],
                    "solution": {name + "/core.py": core % name, name + "/util.py": util, "tests/test_core.py": "seeded"}}

    public2 = {"statement": "P", "names": ["pubpkg"], "solution": {"pubpkg/core.py": rule.format(1) % "pubpkg",
                                                                   "pubpkg/util.py": "UTIL = 1\n", "tests/test_core.py": "public"}}
    script = [("Q", rule.format(2), "UTIL = 1\n"), ("Q", rule.format(1), "UTIL = 2\n"), ("Q", rule.format(2), "UTIL = 2\n")]
    two = TwoFiles(script)
    spec, redraws, _ = gen.instantiate(two, seed, public=public2)
    half = TwoFiles(script[:1])
    try:
        gen.instantiate(half, seed, public=public2, max_redraws=5)
        said = None
    except SystemExit as e:
        said = str(e)
    listed, real_list = TwoFiles(script[:1]), gen.ONE_TEXT_FILES
    gen.ONE_TEXT_FILES = dict(real_list, **{TwoFiles.ID: ("<name 0>/util.py",)})
    try:
        spec_listed, redraws_listed, _ = gen.instantiate(listed, seed, public=public2)
    finally:
        gen.ONE_TEXT_FILES = real_list
    check(redraws == 2 and spec["solution"]["pkg3/util.py"] == "UTIL = 2\n" and spec["solution"]["pkg3/core.py"] == rule.format(2) % "pkg3"
          and gen.public_files_in({"solution": {"q/core.py": rule.format(2) % "q", "q/util.py": "UTIL = 1\n"}, "names": ["q"]},
                                  public2, TwoFiles.ID) == ["<name 0>/util.py"]
          and said is not None and len(half.streams) == 6 and "a file of its reference answer" in said
          and "<name 0>/util.py" in said and str(seed) not in said
          and redraws_listed == 0 and spec_listed["solution"]["pkg1/util.py"] == "UTIL = 1\n",
          "redraw: a draw of which ONE FILE of the reference answer is the public file of the same place, names exchanged, "
          "is dropped too - whichever of the two files it is; a family that can only draw such instances stops the "
          "generator, which names the file and not the seed; a file listed in gen.ONE_TEXT_FILES for the task is not "
          "looked at", (redraws, said, redraws_listed))
    seeds_section, readme = "", os.path.join(HERE, "README.md")
    if os.path.isfile(readme):
        with open(readme, encoding="utf-8") as f:
            text = f.read()
        if SEEDS_HEADING in text:
            seeds_section = text.split(SEEDS_HEADING, 1)[1].split(chr(10) + "## ", 1)[0]
    family_ids = [mod.ID for mod in gen.TASK_MODULES]
    check(isinstance(gen.PROMPT_MAY_EQUAL_PUBLIC, tuple) and all(tid in family_ids for tid in excused)
          and all(re.search(r"(?m)^- `%s`: \S" % re.escape(tid), seeds_section) for tid in excused),
          "redraw: gen.PROMPT_MAY_EQUAL_PUBLIC holds task ids only, each with its reason written in README.md under \"%s\" "
          "as a line \"- `<id>`: <reason>\"; it holds %s" % (SEEDS_HEADING.lstrip("# "), list(excused) or "no family"),
          gen.PROMPT_MAY_EQUAL_PUBLIC)
    # on the real families: the first fixed seed that draws a task again
    found = None
    for candidate in WIDTH_SEEDS + list(range(1, 201)):
        d1, _, _ = gen.build_suite(candidate, verify=False)
        if gen.REDRAWN:
            found = (candidate, dict(gen.REDRAWN), d1)
            break
    if check(found is not None, "redraw: one of the fixed seeds (the 24, then 1 to 200) draws a task again"):
        candidate, again, d1 = found
        d2, _, _ = gen.build_suite(candidate, verify=False)
        by_id = {t["id"]: t for t in d1["tests"]}
        wrong = []
        for mod in gen.TASK_MODULES:
            if mod.ID not in again:
                continue
            first = mod.build(random.Random("%d/%s" % (candidate, mod.ID)))
            taken = mod.build(random.Random("%d/%s/redraw-%d" % (candidate, mod.ID, again[mod.ID])))
            pub_spec = gen.public_instance(mod)
            collided = (first["statement"] == pub_spec["statement"] or gen.answer_key(first) == gen.answer_key(pub_spec)
                        or bool(gen.public_files_in(first, pub_spec, mod.ID)))
            if not collided or taken["files"] != by_id[mod.ID]["files"] or first["files"] == by_id[mod.ID]["files"]:
                wrong.append(mod.ID)
        check(d1 == d2 and not wrong,
              "redraw: seed %d draws %s again - its first draw has the public opening message, the public answer or one "
              "file of the public answer, the set holds the later draw, and generating twice gives the same set"
              % (candidate, ", ".join(sorted(again))), wrong)

    # The third guard, in gen.build_suite: with verification the public reference answer, its names exchanged,
    # is RUN against the instance's hidden battery, and an instance on which it passes is not written.  The redraw
    # rule never lets such an instance come that far, so the guard is put to the test with the redraw rule taken
    # out: the FIRST draw of a fixed seed whose answer is the public one, handed over with the public instance.
    hit = None
    for candidate in WIDTH_SEEDS + list(range(1, 201)):
        for mod in gen.TASK_MODULES:
            first = mod.build(random.Random("%d/%s" % (candidate, mod.ID)))
            if gen.answer_key(first) == gen.answer_key(gen.public_instance(mod)):
                hit = (candidate, mod)
                break
        if hit:
            break
    if check(hit is not None, "guard: one of the fixed seeds (the 24, then 1 to 200) has a first draw whose reference "
                              "answer is the public one with the names exchanged"):
        candidate, mod = hit

        def first_draw_only(m, seed, *args, **kw):
            return m.build(random.Random("%d/%s" % (seed, m.ID))), 0, gen.public_instance(m)

        real_instantiate, said, written = gen.instantiate, None, None
        gen.instantiate = first_draw_only
        try:
            try:
                written = gen.build_suite(candidate, only=[mod.ID])
            except SystemExit as e:
                said = str(e)
        finally:
            gen.instantiate = real_instantiate
        check(written is None and said is not None and said.startswith(mod.ID)
              and "passes the hidden battery of this instance" in said
              and re.search(r"(?<!\d)%d(?!\d)" % candidate, said) is None,
              "guard: with the redraw rule taken out, gen.build_suite RUNS the public reference answer (names exchanged) "
              "on the hidden battery of seed %d's first draw of %s, finds that it passes, and returns no set - it stops, "
              "naming the task and not the seed" % (candidate, mod.ID), said)
        try:
            doc_ok, _, _ = gen.build_suite(candidate, only=[mod.ID])
            kept = (mod.ID in gen.REDRAWN and len(doc_ok["tests"]) == 1
                    and isinstance(doc_ok["tests"][0]["hidden"]["expect_total"], int))
            said = None
        except SystemExit as e:
            kept, said = False, str(e)
        check(kept, "guard: the same seed and task as gen.py generates them - drawn again, verified - pass the guard", said)

    # `gen.py --live` with a seed file that holds the PUBLIC seed: the guarantee is worded for every seed other than
    # the public one, and a seed file written by hand is the one way to hand the generator that seed as a live one.
    # gen.SEED_LIVE_FILE is pointed at a file of this check's own; bench/v2/seed_live.txt is not touched.
    tmp = tempfile.mkdtemp(prefix="agentic_selftest_seedfile_")
    real_seed_file, other_seed = gen.SEED_LIVE_FILE, WIDTH_SEEDS[0]
    results = {}
    try:
        for label, value in (("public", gen.PUBLIC_SEED), ("other", other_seed)):
            gen.SEED_LIVE_FILE = os.path.join(tmp, "seed_%s.txt" % label)
            with open(gen.SEED_LIVE_FILE, "w", encoding="ascii", newline="\n") as f:
                f.write("%d\n" % value)
            out_dir, printed, code, said = os.path.join(tmp, "out_" + label), io.StringIO(), None, None
            try:
                with contextlib.redirect_stdout(printed):
                    code = gen.main(["--live", "--out-dir", out_dir, "--no-verify"])
            except SystemExit as e:
                said = str(e)
            header = None
            if os.path.isfile(os.path.join(out_dir, harness.LIVE_TESTS)):
                with open(os.path.join(out_dir, harness.LIVE_TESTS), encoding="utf-8") as f:
                    header = {k: v for k, v in json.load(f).items() if k != "tests"}
            results[label] = (code, said, os.path.exists(out_dir), header, printed.getvalue())
    finally:
        gen.SEED_LIVE_FILE = real_seed_file
        shutil.rmtree(tmp, ignore_errors=True)
    code, said, wrote, header, printed = results.get("public", (0, None, True, None, ""))
    check(code is None and said is not None and said.startswith("no live set was written")
          and "holds the seed of the public set" in said and not wrote and not printed,
          "live seed file: `gen.py --live` refuses a seed file that holds the seed of the public set - it writes no file "
          "and says why", (code, said, wrote))
    code, said, wrote, header, printed = results.get("other", (None, "not run", False, None, ""))
    check(code == 0 and said is None and isinstance(header, dict) and header.get("set") == "live"
          and header.get("seed") == "live-%s" % header.get("instance_set") and str(other_seed) not in printed
          and gen.SEED_LIVE_FILE == real_seed_file,
          "live seed file: ... and with any other seed in the file it writes a live set, named by its fingerprint, and "
          "prints nothing of the seed", (code, said, header))

    if live_doc is None:
        note("(part S3 skipped: tests.json, the live set, is not in this directory)")
        return
    section("S3 the two sets on disk: what the generator guarantees for every seed")
    pub_ref = harness.ref_path(pub_file)
    same = [a["id"] for a, b in zip(live_doc["tests"], doc["tests"]) if a["prompt"] == b["prompt"] and a["id"] not in excused]
    check(not same, "live: no opening message of the live set is word for word the one of the public set" + excepted_note(), same)
    passed = []
    for t in live_doc["tests"]:
        as_is, moved = public_answer_on(t, live_index["tasks"][t["id"]]["names"], ms.load_ref(pub_ref, t["id"]),
                                        index["tasks"][t["id"]]["names"])
        if as_is["passed"] or moved["passed"]:
            passed.append(t["id"])
    check(not passed, "live: the reference answer of the public set (ref_public/) fails the hidden battery of every live "
                      "task - as its files are, and with the public names exchanged for the live ones", passed)


# ---- W: the sets of rules of ag06 -----------------------------------------------------------
# RUN_PLAN.md, section 8, point 15: a family with few sets of rules can draw the rules of an
# earlier season again, so ag06 was widened on 2026-12-09 from 6 sets of rules to 40: 2 directions
# of the priority x 5 tie rules x 2 x 2 rules on what a frozen job hands on.  A seed draws ONE
# set, so parts B and D see six sets at most.  This part builds an instance of EVERY set
# (taskdefs.ag06_build_graph.build(rng, rules=...), from a stream that is a constant of this
# file), checks each one, and runs the cross table: the reference answer of every set against the
# hidden battery of every other set.
#   W1 (every run)  in THIS process, nothing started: the visible tests and the six small checks of
#                   the hidden battery, and the cross table of all 1,560 ordered pairs on the two
#                   checks that hold the scripted cases.  What this leaves out: the acceptance
#                   runner, its limits and the five scale checks - none of which can turn a failed
#                   check into a pass.  Also here: no answer that an instance has on file is right
#                   under ANOTHER set of rules (every stored answer is imported and asked what it
#                   returns on the two scripted cases).  The answers that follow the rules of a
#                   neighbour set are built by this file where a check needs them; none is stored.
#   W2 (full run)   the reference answer of each of the 40 sets through its real hidden battery; with
#                   --also-python once more under that interpreter.  For one set of each of the
#                   five tie rules: both alternative answers and the re-sorting answer, so that
#                   the check that counts comparisons is run under every tie rule.  For the
#                   instances on disk (public, live): the answers of the five neighbour sets.
#   --rule-table    nothing else: part B for all 40 sets through the real batteries (every
#                   alternative and wrong answer, the slow ones included), with --cross also the
#                   whole cross table through the real batteries.
RULE_FAMILY_SETS = 40
MIN_RULE_SETS = 12      # RUN_PLAN.md, section 8, point 15: at least 12 sets of rules in a family
# The public instance of ag06 as it was PUBLISHED before the family was widened: its set of rules
# (the lowest priority first, a frozen job last among candidates of one priority, a frozen job
# hands nothing on) and the sha256 of the two files of its reference answer, as they are in
# ref_public/ag06_build_graph/solution/ of the first publication of 2026-12-09.
# That answer is outside the workstation, so it has to stay the answer of the public
# set: gen.py keeps the answer of the public set, and nothing else, out of every other seed.
PUBLISHED_PUBLIC_RULES = (False, "frozen_last", False, False)
PUBLISHED_PUBLIC_ANSWER = {"order.py": "2e05f22eb6162bf1a39771bb451c006935a38af7e86216656b2d5ad5e08c9b05",
                           "stale.py": "8fdbb21cb97d9397343bbd7e02fdfcf2c0fae89ecaa913f2c2c45ac3a3265ec3"}
# A wrong answer the public instance of ag06 had on file until 2026-12-09, as it is published in
# ref_public/ag06_build_graph/wrong/staleness_through_frozen/stepsched/stale.py of the first publication.
# It is not generated any more.  Part W1 holds its text as the control of the check "no answer on
# file is right under another set of rules": under the rules of today this file does what a set of
# rules specifies in which a frozen job hands on both kinds of staleness.
PUBLISHED_STALENESS_THROUGH_FROZEN = (
    '"""Which jobs have to run again after a change (docs/SPEC.md section 3)."""\n'
    'from .order import build_order\n'
    '\n'
    '\n'
    'def stale_set(jobs, changed):\n'
    '    changed = set(changed)\n'
    '    dirty = set()\n'
    '    for name in build_order(jobs):\n'
    '        if name in changed or any(dep in dirty for dep in jobs[name].deps):\n'
    '            dirty.add(name)\n'
    '    return {name for name in dirty if not jobs[name].frozen}\n')
PUBLISHED_STALENESS_THROUGH_FROZEN_SHA256 = "116473d4a6239630e02650a9bd5beee647c4eaac6749499477a04ce4107802c6"
RULE_CHECKS = ("test_priority_and_name_ties", "test_frozen_jobs_and_staleness")       # they hold TIE_CASE and FROZEN_CASE
SCALE_CHECKS = ("test_big_random_graph", "test_candidates_keep_arriving", "test_deep_chain",
                "test_frozen_job_in_deep_chain", "test_wide_fan")
_CODE = {}


def rule_family():
    from taskdefs import ag06_build_graph
    return ag06_build_graph


def rules_of(params):
    """The set of rules an ag06 instance drew, read from its params (a tests file or index.json)."""
    return (params["priority_rule"] == "highest first", params["tie_rule"],
            params["frozen_hands_on_change"], params["frozen_hands_on_received"])


def rule_set_instance(rules, verify=False, mod=None):
    """-> (test, index entry, task spec) of this file's instance of one set of rules of a family
    that lists its sets (`mod`: ag06, the default, or ag05), made the way gen.build_suite makes a
    task.  Without `verify` nothing is run and hidden.expect_total is unset; with it gen.py's own
    verification runs (the reference passes, the untouched repository fails)."""
    import random
    mod = mod or rule_family()
    number = mod.RULE_SETS.index(rules) + 1

    def forced(m, seed, *args, **kw):
        return m.build(random.Random("selftest/rule-set/%d" % number), rules=rules), 0, None

    real = gen.instantiate
    gen.instantiate = forced
    try:
        doc, index, specs = gen.build_suite(0, verify=verify, only=[mod.ID])
    finally:
        gen.instantiate = real
    return json.loads(json.dumps(doc))["tests"][0], json.loads(json.dumps(index))["tasks"][mod.ID], specs[mod.ID]


def _code(source, name):
    key = (name, source)
    if key not in _CODE:
        _CODE[key] = compile(source, "<%s>" % name, "exec")
    return _CODE[key]


AG06_MODULES = ("errors", "manifest", "order", "stale", "plan", "report")      # in the order they import each other
AG05_MODULES = ("inventory", "journal", "orders")


@contextlib.contextmanager
def package_here(files, modules=AG06_MODULES):
    """Import the package of a repository of ag06 (or, with modules=AG05_MODULES, of ag05) in THIS
    process, under its own name, from `files` (path -> text).  Yields {module name: module}; on
    the way out the package is taken out of sys.modules again and the recursion limit is put back
    (one stored wrong answer of ag06 raises it when it is imported).  No process is started and no
    file is written."""
    import types
    pkg = next(p.split("/")[0] for p in files if p.endswith("/__init__.py") and not p.startswith("tests/"))
    if pkg in sys.modules:
        raise RuntimeError("a module named %s is loaded in the selftest's own process" % pkg)
    made, limit = [], sys.getrecursionlimit()
    try:
        package = types.ModuleType(pkg)
        package.__path__, package.__package__ = [], pkg
        sys.modules[pkg] = package
        made.append(pkg)
        loaded = {}
        for sub in modules:
            name = "%s.%s" % (pkg, sub)
            module = types.ModuleType(name)
            module.__package__ = pkg
            sys.modules[name] = module
            made.append(name)
            exec(_code(files["%s/%s.py" % (pkg, sub)], name), module.__dict__)
            setattr(package, sub, module)
            loaded[sub] = module
        exec(_code(files[pkg + "/__init__.py"], pkg), package.__dict__)
        yield loaded
    finally:
        for name in made:
            sys.modules.pop(name, None)
        sys.setrecursionlimit(limit)


def run_here(files, test_source, only=None, skip=(), modules=AG06_MODULES):
    """Run a unittest source on a repository of ag06 (or, with modules=AG05_MODULES, of ag05) in
    THIS process.  The package is imported under its own name from `files` (path -> text), the
    tests named in `only` (default: all) minus `skip` are run, and the package is taken out of
    sys.modules again (package_here).  -> (number of tests run, names of the failed ones).  No
    process is started and no file is written."""
    import types
    import unittest
    with package_here(files, modules):
        tests = types.ModuleType("rule_set_checks")
        exec(_code(test_source, "rule_set_checks"), tests.__dict__)
        suite = unittest.TestSuite()
        for cls in [v for v in vars(tests).values() if isinstance(v, type) and issubclass(v, unittest.TestCase)]:
            for name in unittest.TestLoader().getTestCaseNames(cls):
                if (only is None or name in only) and name not in skip:
                    suite.addTest(cls(name))
        class NamesOnly(unittest.TestResult):
            """Keeps WHICH tests failed and not the text of the failure: writing out a traceback for each of
            the tens of thousands of runs of a cross table takes as long as the runs themselves."""

            def addFailure(self, test, err):
                self.failures.append((test, ""))

            def addError(self, test, err):
                self.errors.append((test, ""))

        result = NamesOnly()
        suite.run(result)
        return result.testsRun, sorted({case.id().split(".")[-1] for case, _ in result.failures + result.errors})


def scripted_signature(files, mod):
    """What a repository of ag06 RETURNS on the two scripted cases of the hidden batteries: the build
    order of TIE_JOBS, and the stale sets of FROZEN_JOBS for FROZEN_QUERIES.  None when a call
    raises.  The specified value of a set of rules is expected_signature(mod, R); the module asserts
    that the 40 sets have 40 different ones."""
    with package_here(files, AG06_MODULES) as loaded:
        job = loaded["manifest"].Job

        def jobs(spec):
            return {name: job(name, tuple(deps), prio, frozen) for name, (deps, prio, frozen) in spec.items()}
        try:
            return (list(loaded["order"].build_order(jobs(mod.TIE_JOBS))),
                    [sorted(loaded["stale"].stale_set(jobs(mod.FROZEN_JOBS), list(q))) for q in mod.FROZEN_QUERIES])
        except Exception:
            return None


def expected_signature(mod, R):
    return (mod.order_oracle(mod.TIE_JOBS, R), [sorted(mod.stale_oracle(mod.FROZEN_JOBS, q, R)) for q in mod.FROZEN_QUERIES])


def answers_on_file(spec):
    """Every answer an instance has on file, as [(kind, files)]: the reference, the alternative
    answers and the wrong answers (an answer that changes nothing has no files)."""
    return ([("solution", spec["solution"])] + [("alt/" + k, v["files"]) for k, v in spec.get("alt_solutions", {}).items()]
            + [("wrong/" + k, v["files"]) for k, v in spec["wrong"].items()])


def hidden_source(test):
    return test["hidden"]["files"][gen.common.HIDDEN_DIR + "/acc_plan.py"]


def scripted_cases_only(source, drop=None):
    """A hidden battery of ag06 with the seeded cases of its two rule checks taken out: what
    test_priority_and_name_ties and test_frozen_jobs_and_staleness then hold is TIE_CASE and
    FROZEN_CASE alone - the two cases that have no seeded name in them.  `drop`: one of these two
    names, to empty that case as well (the control of the cross table)."""
    text, n = re.subn(r"(?m)^(TIES|FROZEN) = .*$", r"\1 = []", source)
    if n != 2:
        raise ValueError("the hidden battery of ag06 no longer assigns TIES and FROZEN on one line each")
    if drop:
        text, n = re.subn(r"(?m)^%s = .*$" % drop, "%s = ([], [], [])" % drop, text)
        if n != 1:
            raise ValueError("the hidden battery of ag06 no longer assigns %s on one line" % drop)
    return text


def answer_of(made_x, made_y):
    """The repository of set y with the reference answer of set x written into it (x's package
    name exchanged for y's)."""
    files = dict(made_y[0]["files"])
    files.update(gen.common.retarget(made_x[2]["solution"], made_x[2]["names"], made_y[2]["names"]))
    return files


def check_rule_sets(doc, index, live_index, quick, also_python=None, live_doc=None):
    """Part W (see the comment above).  `also_python`: a second interpreter; in a full run the
    reference answer of every set is run through its battery under it as well.  `live_doc`: the
    live tests file when it is here (W2 runs the neighbour answers through its ag06 battery)."""
    mod = rule_family()
    sets = list(mod.RULE_SETS)
    n = len(sets)
    names = {R: "%02d %s" % (i + 1, mod.rule_name(R)) for i, R in enumerate(sets)}
    section("W1 ag06: an instance of each of its %d sets of rules, and the cross table - in this process, no battery "
            "process is started" % n)
    check(n == len(set(sets)) == RULE_FAMILY_SETS >= MIN_RULE_SETS and len(mod.TIE_RULES) == 5
          and set(sets) == {(h, t, o, r) for h in (True, False) for t in mod.TIE_RULES for o in (True, False) for r in (True, False)},
          "ag06 has %d sets of rules: 2 directions of the priority x %d tie rules x 2 x 2 rules on what a frozen job hands "
          "on. At least %d are asked of a family (RUN_PLAN.md, section 8, point 15); the family had 6 until 2026-12-09"
          % (n, len(mod.TIE_RULES), MIN_RULE_SETS))
    made = {R: rule_set_instance(R) for R in sets}
    t_pub = [t for t in doc["tests"] if t["id"] == mod.ID][0]
    e_pub = index["tasks"][mod.ID]

    # (a) the set of rules decides the answer, and nothing else of the seed does
    keys = {R: gen.answer_key(m[2]) for R, m in made.items()}
    order_forms = {text for key in keys.values() for path, text in key if path.endswith("/order.py")}
    stale_forms = {text for key in keys.values() for path, text in key if path.endswith("/stale.py")}
    check(len(set(keys.values())) == n and len(order_forms) == 10 and len(stale_forms) == 4,
          "ag06: the %d sets have %d different reference answers apart from the names - 10 forms of order.py x 4 forms of "
          "stale.py" % (n, n), (len(set(keys.values())), len(order_forms), len(stale_forms)))
    pub_spec = gen.public_instance(mod)
    pub_rules = rules_of(pub_spec["params"])
    check(pub_rules in keys and gen.answer_key(pub_spec) == keys.get(pub_rules) and rules_of(e_pub["params"]) == pub_rules,
          "ag06: the reference answer is a function of the set of rules alone - the public instance's answer, names apart, "
          "is the answer of this file's instance of the same set (%s). So the redraw rule of gen.instantiate, which drops "
          "an instance whose answer is the public one, keeps the public SET OF RULES out of every other seed's instance"
          % names.get(pub_rules), pub_rules)
    import hashlib
    pub_bytes = {path.split("/")[-1]: hashlib.sha256(text.encode("utf-8")).hexdigest()
                 for path, text in pub_spec["solution"].items()}
    check(pub_rules == PUBLISHED_PUBLIC_RULES and pub_bytes == PUBLISHED_PUBLIC_ANSWER,
          "ag06: the public instance keeps the set of rules it had before the family was widened (%s), and its reference "
          "answer is, byte for byte, the one that was published then - order.py and stale.py have the sha256 they had in "
          "the first publication of 2026-12-09. That answer is outside the workstation; as the answer of the public set it is kept out of the "
          "instance of every other seed. (A change of the module that moves the public set of rules fails here: the "
          "published answer would become the answer of a set a live seed can draw)"
          % names.get(PUBLISHED_PUBLIC_RULES), (pub_rules, pub_bytes))

    def part(R, name):
        return [text for path, text in keys.get(R, ()) if path.endswith("/" + name)]
    same_stale = [R for R in sets if R != pub_rules and part(R, "stale.py") == part(pub_rules, "stale.py")]
    same_order = [R for R in sets if R != pub_rules and part(R, "order.py") == part(pub_rules, "order.py")]
    shares = [R for R in sets if R != pub_rules and gen.public_files_in(made[R][2], pub_spec, mod.ID)]
    free = [R for R in sets if R != pub_rules and R not in shares]
    check(len(same_stale) == 9 and len(same_order) == 3 and not set(same_stale) & set(same_order)
          and sorted(shares) == sorted(same_stale + same_order) and len(free) == 27,
          "ag06: an answer is two files, and no other set has both files of the public answer. ONE of them %d of the %d "
          "other sets have: %d have the public stale.py (with another order.py), %d have the public order.py (with another "
          "stale.py). gen.instantiate draws an instance of such a set again (its third condition, of 2026-12-09), so the "
          "instance of another seed has one of the %d sets that share no file with the public answer"
          % (len(shares), n - 1, len(same_stale), len(same_order), len(free)))
    # No answer on file is right under ANOTHER set of rules - asked of what every stored answer RETURNS on
    # the two scripted cases, for the public instance and for this file's instance of each set.  (Part V
    # asks the same of the texts.)  An answer that follows the rules of another set is the finished answer
    # of that set, whatever its wording; what is on file is published.  The family had one such answer
    # until 2026-12-09, `staleness_through_frozen`, and the first version of the widening stored five.
    expect = {R: expected_signature(mod, R) for R in sets}
    foreign, own_rules, no_rules, n_answers = [], 0, 0, 0
    for label, R, spec in [("public instance", pub_rules, pub_spec)] + [(names[R], R, m[2]) for R, m in made.items()]:
        for kind, files in answers_on_file(spec):
            got = scripted_signature(dict(spec["files"], **files), mod)
            right_for = [S for S in sets if expect[S] == got]
            n_answers += 1
            own_rules += right_for == [R]
            no_rules += not right_for
            if [S for S in right_for if S != R] or (kind.startswith(("solution", "alt/")) and right_for != [R]) or (
                    kind == "wrong/changed_frozen_job_is_stale" and right_for):
                foreign.append((label, kind, [names[S] for S in right_for]))
    check(len(set(map(repr, expect.values()))) == n and not foreign and own_rules and no_rules
          and own_rules + no_rules == n_answers == (n + 1) * (1 + len(e_pub["alt"]) + len(e_pub["wrong"])),
          "ag06: no answer on file is right under ANOTHER set of rules. Every stored answer of the public instance and of "
          "an instance of each of the %d sets - the reference, the %d alternatives, the %d wrong answers; %d answers - was "
          "imported in this process and asked for the build order of TIE_JOBS and the stale sets of FROZEN_JOBS. %d of them "
          "return what the instance's OWN set of rules specifies (the reference, the alternatives, and the wrong answers "
          "that are too slow or recurse); %d return what NO set specifies (`changed_frozen_job_is_stale` among them, in "
          "every instance); none returns what another set specifies. So no instance has the finished answer of another "
          "set on file - not in other words either"
          % (n, len(e_pub["alt"]), len(e_pub["wrong"]), n_answers, own_rules, no_rules), foreign[:4])
    note("answers on file, by what they return on the two scripted cases: %d answers of %d instances - %d right under the "
         "instance's own set of rules, %d right under no set, %d right under another set"
         % (n_answers, n + 1, own_rules, no_rules, len(foreign)))
    # The control of that check, and what it cannot undo.  (1) The reference answer of a neighbour set, built here
    # and written into the public repository, is found as right under that set.  (2) So is the wrong answer
    # `staleness_through_frozen` that the public instance had on file until 2026-12-09 and that is published
    # (the first publication of 2026-12-09): with the public order.py it does what the set "lowest first, frozen last, a frozen job
    # hands on both" specifies.  No other seed draws THAT set (it has the public order.py), but its stale.py
    # does, in other words, what the reference stale.py of 9 sets another seed can draw does.
    pkg_pub = pub_spec["names"][0]
    both_on = (pub_rules[0], pub_rules[1], True, True)
    as_neighbour = scripted_signature(dict(pub_spec["files"], **mod.reference_files(pkg_pub, both_on)), mod)
    published = dict(pub_spec["solution"], **{pkg_pub + "/stale.py": PUBLISHED_STALENESS_THROUGH_FROZEN})
    as_published = scripted_signature(dict(pub_spec["files"], **published), mod)
    same_as_published = [R for R in free if R[2:] == (True, True)]
    check(hashlib.sha256(PUBLISHED_STALENESS_THROUGH_FROZEN.encode("utf-8")).hexdigest() == PUBLISHED_STALENESS_THROUGH_FROZEN_SHA256
          and [S for S in sets if expect[S] == as_neighbour] == [both_on]
          and [S for S in sets if expect[S] == as_published] == [both_on] and both_on in shares
          and len(same_as_published) == 9
          and PUBLISHED_STALENESS_THROUGH_FROZEN not in stale_forms,
          "ag06, the control of that check: the reference answer of another set, written into the public repository, IS "
          "found as right under that set - and so is `staleness_through_frozen`, a wrong answer that the public instance "
          "had on file until 2026-12-09 and that is published (the first publication of that day; its sha256 is held here). With the public "
          "order.py it returns what the set %s specifies. No other seed draws that set. A known limit that cannot be taken "
          "back: that published stale.py is the reference stale.py of no set word for word, but it does what the "
          "reference stale.py of %d of the %d sets another seed can draw does (a frozen job hands on both)"
          % (names.get(both_on), len(same_as_published), len(free)),
          ([names[S] for S in sets if expect[S] == as_neighbour], [names[S] for S in sets if expect[S] == as_published]))
    drawn = [rules_of(gen.instantiate(mod, seed)[0]["params"]) for seed in WIDTH_SEEDS]
    check(set(drawn) <= set(free) and len(set(drawn)) >= MIN_RULE_SETS,
          "ag06: the 24 fixed seeds draw %d different sets of rules (at least %d are asked for) - none of them the set of "
          "the public instance, and none a set that has the public order.py or the public stale.py"
          % (len(set(drawn)), MIN_RULE_SETS), sorted(names[R] for R in set(drawn)))
    note("the public instance has set %s - the set it had before the family was widened, with the published reference "
         "answer; the 24 fixed seeds draw %d different sets of the %d that another seed can draw"
         % (names.get(pub_rules), len(set(drawn)), len(free)))
    if live_index is not None:
        check(rules_of(live_index["tasks"][mod.ID]["params"]) in free,
              "live: the ag06 instance of the live set has one of the %d sets of rules that share no file with the answer "
              "of the public instance (which one is not printed)" % len(free))

    # (b) every rule is written in the specification, in the sentence of its own value and of no other
    unsaid = []
    for R, (t, _, _) in made.items():
        high, tie, own, through = R
        md = t["files"]["docs/SPEC.md"]
        said = ["take the one with the %s `prio`" % ("highest" if high else "lowest"), mod.TIE_TEXT[tie],
                mod.OWN_TEXT[own], mod.THROUGH_TEXT[through]]
        other = (["take the one with the %s `prio`" % ("lowest" if high else "highest"), mod.OWN_TEXT[not own],
                  mod.THROUGH_TEXT[not through]] + [mod.TIE_TEXT[x] for x in mod.TIE_RULES if x != tie])
        if not all(s in md for s in said) or any(s in md for s in other):
            unsaid.append(names[R])
    check(not unsaid, "ag06: docs/SPEC.md of every set states its four rules in words - which priority goes first, the tie "
                      "rule, whether a frozen job in `changed` hands staleness on, whether it hands on what a dependency "
                      "hands to it - and holds the sentence of no other value", unsaid)

    # (c) the task is the same task in every set: same files, same statement, same checks, same answers on file
    def shape(t, e, pkg):
        return (sorted(p.replace(pkg, "<pkg>") for p in t["files"]), t["prompt"].replace(pkg, "<pkg>"),
                sorted(re.findall(r"def (test_\w+)\(", hidden_source(t))), t["hidden"]["timeout_s"], t["hidden"]["cpu_limit_s"],
                e["visible_failing_before"], e["visible_failing_after"], sorted(e["wrong"]), sorted(e["alt"]),
                {k: (w["visible"], w["slow"], w["stopped_by"], w["fails_in"], w["fails_exactly"]) for k, w in e["wrong"].items()})
    pub_shape = shape(t_pub, e_pub, e_pub["names"][0])
    differ = [names[R] for R, (t, e, s) in made.items() if shape(t, e, s["names"][0]) != pub_shape]
    largest = max(len(v) for t, _, _ in made.values() for v in t["files"].values())
    cut = harness.TEST_OUTPUT_HEAD + harness.TEST_OUTPUT_TAIL + 150
    check(not differ and len(pub_shape[2]) == t_pub["hidden"]["expect_total"] == 11 and largest < cut,
          "ag06: every set is the same task - the opening message (but for the package name), the %d files of the "
          "repository, the %d hidden checks by name, the limits (%s CPU s, %s s), the visible tests that fail before, the "
          "%d wrong and %d alternative answers on file and how each must fail are those of the public instance; the "
          "largest file of any set has %d characters (a cut run_tests output has %d)"
          % (len(pub_shape[0]), len(pub_shape[2]), t_pub["hidden"]["cpu_limit_s"], t_pub["hidden"]["timeout_s"],
             len(e_pub["wrong"]), len(e_pub["alt"]), largest, cut), differ)

    # (d) the visible tests and (e) the six small hidden checks, on the untouched repository and with the reference
    bad_visible, bad_hidden, not_green = [], [], []
    for R, (t, e, s) in made.items():
        visible = t["files"]["tests/test_plan.py"]
        ran0, failed0 = run_here(t["files"], visible)
        ran1, failed1 = run_here(dict(t["files"], **s["solution"]), visible)
        if failed0 != sorted(e["visible_failing_before"]) or failed1 or ran0 != ran1 or ran0 < 6:
            bad_visible.append((names[R], failed0, failed1))
        ran0, failed0 = run_here(t["files"], hidden_source(t), skip=SCALE_CHECKS)
        ran1, failed1 = run_here(dict(t["files"], **s["solution"]), hidden_source(t), skip=SCALE_CHECKS)
        if ran1 != 6 or failed1 or not set(RULE_CHECKS) <= set(failed0):
            bad_hidden.append((names[R], failed0, failed1))
        # the answers of the three sets that differ from this one only in the rules on frozen jobs: built
        # here (none is on file), each must leave every visible test green
        for other in [(R[0], R[1], o, r) for o in (False, True) for r in (False, True) if (o, r) != R[2:]]:
            if run_here(dict(t["files"], **mod.reference_files(s["names"][0], other)), visible)[1]:
                not_green.append((names[R], names[other]))
        # the one wrong answer on these rules that IS on file: green on the visible tests, and it fails the
        # hidden check on frozen jobs
        stored = dict(t["files"], **s["wrong"]["changed_frozen_job_is_stale"]["files"])
        if run_here(stored, visible)[1] or RULE_CHECKS[1] not in run_here(stored, hidden_source(t), skip=SCALE_CHECKS)[1]:
            not_green.append((names[R], "changed_frozen_job_is_stale"))
    check(not bad_visible, "ag06, all %d sets: the untouched repository fails exactly the documented visible tests (%s), "
                           "and with the reference answer every visible test passes"
          % (n, ", ".join(sorted(e_pub["visible_failing_before"]))), bad_visible[:4])
    check(not bad_hidden, "ag06, all %d sets: the reference answer passes the six small checks of its hidden battery, and "
                          "the untouched repository fails them (both rule checks among the failed)" % n, bad_hidden[:4])
    check(not not_green, "ag06, all %d sets: the visible tests say nothing about what a frozen job hands on - the reference "
                         "answers of the three sets that differ only in the rules on frozen jobs pass every visible test (this "
                         "file builds them; none is on file). The wrong answer on these rules that is on file, "
                         "`changed_frozen_job_is_stale`, passes every visible test as well and fails the hidden check %s"
          % (n, RULE_CHECKS[1]), not_green[:4])

    # (f) the two scripted cases depend on the set of rules and on nothing else of the seed
    def scripted(t):
        return hidden_constant(t, "TIE_CASE"), hidden_constant(t, "FROZEN_CASE")
    moved = []
    for seed in [gen.PUBLIC_SEED] + WIDTH_SEEDS:
        d, _, _ = gen.build_suite(seed, verify=False, only=[mod.ID])
        t = d["tests"][0]
        if scripted(t) != scripted(made[rules_of(t["params"])][0]):
            moved.append(seed)
    by_rules = {R: scripted(m[0]) for R, m in made.items()}
    check(not moved and len({repr(v[0][1]) for v in by_rules.values()}) == 10
          and len({repr([q[1] for q in v[1][2]]) for v in by_rules.values()}) == 4,
          "ag06: the two scripted cases of a hidden battery (TIE_CASE, FROZEN_CASE) hold no seeded name and depend on the set "
          "of rules alone - the public instance and the instances of the 24 fixed seeds hold, word for word, the cases of "
          "this file's instance of the same set; over the %d sets TIE_CASE has 10 different build orders and FROZEN_CASE 4 "
          "different lists of stale sets" % n, moved)

    # (g) the cross table: the reference answer of set x on the hidden battery of set y, all ordered pairs
    section("W1 ag06, the cross table: the reference answer of each set against the hidden battery of every set (%d x %d)" % (n, n))
    only_scripted = {R: scripted_cases_only(hidden_source(m[0])) for R, m in made.items()}
    own_failed, passed, wrong_check, by_check = [], [], [], {name: 0 for name in RULE_CHECKS}
    for x in sets:
        for y in sets:
            ran, failed = run_here(answer_of(made[x], made[y]), only_scripted[y], only=RULE_CHECKS)
            if x == y:
                if failed or ran != 2:
                    own_failed.append(names[x])
                continue
            if not failed:
                passed.append((names[x], names[y]))
            for name in failed:
                by_check[name] += 1
            if (x[:2] != y[:2] and RULE_CHECKS[0] not in failed) or (x[2:] != y[2:] and RULE_CHECKS[1] not in failed):
                wrong_check.append((names[x], names[y], failed))
    pairs = n * (n - 1)
    check(not own_failed, "ag06 cross table: the reference answer of each of the %d sets passes the two rule checks of its "
                          "own hidden battery" % n, own_failed[:4])
    check(not passed, "ag06 cross table: the reference answer of each of the %d sets FAILS the hidden battery of each of "
                      "the %d other sets - %d ordered pairs, none passes - and it fails by the two scripted cases alone "
                      "(the seeded cases were taken out of the two rule checks for this), so this holds for the instances "
                      "of every seed" % (n, n - 1, pairs), passed[:6])
    check(pub_rules in sets and not [p for p in passed if p[0] == names.get(pub_rules)],
          "ag06 cross table: in particular the reference answer of the public set - the published one - fails the hidden "
          "battery of each of the %d other sets, the %d that another seed can draw among them" % (n - 1, len(free)))
    check(not wrong_check, "ag06 cross table: a pair that differs in the direction of the priority or in the tie rule fails "
                           "%s; a pair that differs in a rule on frozen jobs fails %s (failed in %d and in %d of the %d pairs)"
          % (RULE_CHECKS[0], RULE_CHECKS[1], by_check[RULE_CHECKS[0]], by_check[RULE_CHECKS[1]], pairs), wrong_check[:4])
    note("cross table: %d ordered pairs, %d pass; %s fails in %d of them, %s in %d"
         % (pairs, len(passed), RULE_CHECKS[0], by_check[RULE_CHECKS[0]], RULE_CHECKS[1], by_check[RULE_CHECKS[1]]))
    # the control: the same table with one of the two scripted cases emptied - then pairs pass, and among them
    # every pair that differs only in the one rule that case alone can show
    for dropped, rule, only_in in (("TIE_CASE", "the direction of the priority", lambda x, y: x[1:] == y[1:]),
                                   ("FROZEN_CASE", "whether a frozen job hands on what a dependency hands to it",
                                    lambda x, y: x[:3] == y[:3])):
        partial = {R: scripted_cases_only(hidden_source(m[0]), drop=dropped) for R, m in made.items()}
        slipped = {(x, y) for x in sets for y in sets
                   if x != y and not run_here(answer_of(made[x], made[y]), partial[y], only=RULE_CHECKS)[1]}
        must = {(x, y) for x in sets for y in sets if x != y and only_in(x, y)}
        check(len(must) == n and must <= slipped,
              "ag06 cross table, the control: with %s emptied, %d of the %d pairs PASS the two rule checks - among them "
              "all %d pairs that differ only in %s. So the table can fail, and that case is needed"
              % (dropped, len(slipped), pairs, len(must), rule), sorted((names[x], names[y]) for x, y in must - slipped)[:4])
        note("control: with %s emptied, %d of the %d pairs pass" % (dropped, len(slipped), pairs))

    if quick:
        note("(--quick: the reference answers of the %d sets were not run through the real batteries; the full run does)" % n)
        return
    section("W2 ag06: the reference answer of each of the %d sets through its real hidden battery (runner, limits, scale checks)" % n)
    costs, failed_sets = [], []
    for R in sets:
        t, _, s = made[R]
        v = harness.run_hidden(t, s["solution"])
        cost = v["seconds"] if v["cpu_s"] is None else v["cpu_s"]
        if not v["passed"] or v["total"] != t_pub["hidden"]["expect_total"]:
            failed_sets.append((names[R], v["reason"], v["detail"]))
        costs.append((cost, v["seconds"], names[R]))
    check(not failed_sets, "ag06, all %d sets: the reference answer passes its whole hidden battery (%d checks each)"
          % (n, t_pub["hidden"]["expect_total"]), failed_sets[:3])
    worst = max(costs)
    # Three quarters of the CPU allowance, not the 3 s part B asks of one reference: here 40 batteries are run
    # one after another, and on a busy host the CPU time itself was measured to rise - 0.9 to 2.7 CPU s for
    # these references on 2026-12-09, the 2.7 with 5.1 s on the clock (README, "Verification time").
    room = 0.75 * t_pub["hidden"]["cpu_limit_s"]
    check(worst[0] < room, "ag06, all %d sets: the reference answer leaves room under the CPU limit - between %.1f and %.1f "
                           "CPU s, under three quarters (%.1f s) of the %s allowed (the largest: set %s, %.1f s on the clock "
                           "of %s allowed)" % (n, min(costs)[0], worst[0], room, t_pub["hidden"]["cpu_limit_s"], worst[2],
                                               worst[1], t_pub["hidden"]["timeout_s"]))
    note("the reference answers of the %d sets through their real batteries: %.1f to %.1f CPU s of the %s allowed, at most "
         "%.1f s on the clock of the %s allowed (the dearest in CPU: set %s)"
         % (n, min(costs)[0], worst[0], t_pub["hidden"]["cpu_limit_s"], max(c[1] for c in costs),
            t_pub["hidden"]["timeout_s"], worst[2]))

    # The check that COUNTS comparisons (test_candidates_keep_arriving), under each of the five tie rules.
    # Parts B and D run the stored answers of the sets that the public seed, the live seed and three more
    # seeds draw, and those need not draw every tie rule (the public one and the three draw two).  So, for
    # one set of each tie rule: both alternative answers pass the whole battery - the sorted-list answer is
    # the one nearest to the allowance of comparisons - and the answer that sorts its candidates again
    # whenever one arrives fails in that check and in no other.
    pairs_of_frozen_rules = [(False, True), (True, False), (True, True), (False, False), (True, True)]
    by_tie = [(i % 2 == 0, tie) + pairs_of_frozen_rules[i] for i, tie in enumerate(mod.TIE_RULES)]
    alt_failed, resort_wrong, alt_costs = [], [], []
    for R in by_tie:
        t, e, s = made[R]
        for name, a in sorted(s["alt_solutions"].items()):
            v = harness.run_hidden(t, a["files"])
            if not v["passed"] or v["total"] != t_pub["hidden"]["expect_total"]:
                alt_failed.append((names[R], name, v["reason"], v["detail"]))
            alt_costs.append(v["seconds"] if v["cpu_s"] is None else v["cpu_s"])
        v = harness.run_hidden(t, s["wrong"]["resort_on_arrival"]["files"])
        if v["passed"] or v["cpu_limited"] or v["timed_out"] or sorted(v["failed"]) != ["test_candidates_keep_arriving"]:
            resort_wrong.append((names[R], v["reason"], v["failed"]))
    check(sorted(R[1] for R in by_tie) == sorted(mod.TIE_RULES) and all(R in made for R in by_tie)
          and not alt_failed and not resort_wrong and len(alt_costs) == 2 * len(mod.TIE_RULES),
          "ag06, one set of each of the %d tie rules (%s), through the real battery: both alternative answers pass the "
          "whole battery (%.1f to %.1f CPU s of the %s allowed), and `resort_on_arrival` - the candidate list sorted again "
          "whenever a candidate arrives - fails in test_candidates_keep_arriving and in no other check, not by a time limit. "
          "So the allowance of comparisons holds under every tie rule, the two that count dependencies included"
          % (len(mod.TIE_RULES), ", ".join(mod.TIE_RULES), min(alt_costs or [0]), max(alt_costs or [0]),
             t_pub["hidden"]["cpu_limit_s"]), (alt_failed[:2], resort_wrong[:2]))
    note("one set of each of the %d tie rules through the real battery: %d runs of an alternative answer, %d passed (%.1f "
         "to %.1f CPU s); %d runs of `resort_on_arrival`, %d failed in test_candidates_keep_arriving alone"
         % (len(by_tie), len(alt_costs), len(alt_costs) - len(alt_failed), min(alt_costs or [0]), max(alt_costs or [0]),
            len(by_tie), len(by_tie) - len(resort_wrong)))

    # The answers that follow the rules of a neighbour set are not on file (see W1).  Here they are built for
    # the instances ON DISK - the public one and, when it is here, the live one - and run through the real
    # battery of that instance: each of the five must fail, and by the rule check that holds its rule.
    on_disk = [("public", t_pub, e_pub)]
    if live_doc is not None and live_index is not None:
        on_disk.append(("live", [t for t in live_doc["tests"] if t["id"] == mod.ID][0], live_index["tasks"][mod.ID]))
    slipped = []
    for label, t, e in on_disk:
        high, tie, own, through = rules_of(e["params"])
        next_tie = mod.TIE_RULES[(mod.TIE_RULES.index(tie) + 1) % len(mod.TIE_RULES)]
        neighbours = [((not high, tie, own, through), RULE_CHECKS[0]), ((high, next_tie, own, through), RULE_CHECKS[0]),
                      ((high, tie, not own, through), RULE_CHECKS[1]), ((high, tie, own, not through), RULE_CHECKS[1]),
                      ((high, tie, not own, not through), RULE_CHECKS[1])]
        for other, rule_check in neighbours:
            v = harness.run_hidden(t, mod.reference_files(e["names"][0], other))
            if v["passed"] or rule_check not in v["failed"]:
                slipped.append((label, "neighbour %d of 5" % (neighbours.index((other, rule_check)) + 1), v["reason"]))
    check(not slipped, "ag06, the instance%s on disk (%s): the reference answers of the five sets of rules next to its own - "
                       "the other direction of the priority, the next tie rule, and the three other forms of what a frozen "
                       "job hands on - are built here and run through its real hidden battery; each fails, and in the rule "
                       "check that holds the rule it takes the other way (which set the live instance has is not printed)"
          % ("s" if len(on_disk) > 1 else "", " and ".join(label for label, _, _ in on_disk)), slipped[:3])
    note("the answers of the five neighbour sets through the real battery of the instance%s on disk (%s): %d runs, %d "
         "failed in the rule check of the rule they take the other way"
         % ("s" if len(on_disk) > 1 else "", " and ".join(label for label, _, _ in on_disk), 5 * len(on_disk),
            5 * len(on_disk) - len(slipped)))
    if not also_python:
        note("(no --also-python: the reference answers of the %d sets were not run under a second interpreter)" % n)
        return
    try:
        other = subprocess.run([also_python, "-c", "import sys; print(sys.version.split()[0])"],
                               capture_output=True, text=True, timeout=60).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        other = ""
    if not other:
        note("(--also-python: %s cannot be run; part E reports it)" % also_python)
        return
    failed_there = []
    for R in sets:
        t, _, s = made[R]
        v = harness.run_hidden(t, s["solution"], python=also_python)
        if not v["passed"] or v["total"] != t_pub["hidden"]["expect_total"]:
            failed_there.append((names[R], v["reason"], v["detail"]))
    check(not failed_there, "ag06, all %d sets: the reference answer passes its whole hidden battery under Python %s as well "
                            "(this run is Python %s)" % (n, other, sys.version.split()[0]), failed_there[:3])
    note("the reference answers of the %d sets were also run under Python %s: %d of %d pass"
         % (n, other, n - len(failed_there), n))


# ---- W3, W4: the sets of rules of ag05 ------------------------------------------------------
# ag05 has 240 sets of rules since 2026-12-09 (60 before): 10 quantity limits x 2 orders of the
# merged lines (the two rules of orders.py) x 3 things undo_last returns x 2 orders of
# `journal.entries` x 2 shapes of an entry (the three rules of journal.py; the last two are new).
# Until then journal.py depended on the seed in one line with three forms, and one seed in three
# had the journal.py of the public instance word for word (the external auditor's finding of
# 2026-12-09).  Built and checked as for ag06, with one difference: ag05 has no scale check, so
# its WHOLE hidden battery is run in this process for every set.
#   W3 (every run)  an instance of each of the 240 sets; the visible tests and the whole hidden
#                   battery on the untouched repository and with the reference; the cross table of
#                   all 57,360 ordered pairs on the check that holds the scripted scenario (the
#                   result of a run keeps which checks failed, not the text of each failure:
#                   run_here).  Also here: no answer that an instance has on file is right under
#                   ANOTHER set of rules (every stored answer is imported and played through the
#                   scripted scenario).  The two answers that take a rule on journal.entries the
#                   other way are built by this file where a check needs them; none is stored.
#   W4 (full run)   through the real battery (runner, limits): the reference answers of 20 sets
#                   that between them have every form of orders.py and every form of journal.py;
#                   with --also-python once more under that interpreter.  For the instances on
#                   disk (public, live): the two answers that take a rule on entries the other way.
AG05_RULE_SETS = 240
# The public instance of ag05 as it was PUBLISHED before journal.py got its two new rules: its
# rules, and the sha256 of the two files of its reference answer as they are in
# ref_public/ag05_two_reports/solution/ of the first publication of 2026-12-09.
PUBLISHED_PUBLIC_RULES_AG05 = (32, "first_seen", "kind_and_id", "oldest_first", "kind_first")
PUBLISHED_PUBLIC_ANSWER_AG05 = {"orders.py": "3226398e707edc00b3f40de4e6f97c4f5c1b532965b17f1e907c444532f38817",
                                "journal.py": "27d2e8c5cc516e08462e7d43b967aa010d4f479999b316c6fe4cda217629577d"}
AG05_RULE_CHECK = "test_errors"         # the hidden check that holds RULES_CASE
AG05_SEEDED = ("BASIC", "SHORTAGE", "MERGED", "UNDO_PLACE", "UNDO_CANCEL", "UNDO_FULFIL", "UNDO_CHAIN", "ERRORS", "RANDOM",
               "MERGE_CASES", "BAD_LINES")


def rule_family5():
    from taskdefs import ag05_two_reports
    return ag05_two_reports


def rules5_of(params):
    """The set of rules an ag05 instance drew, read from its params (a tests file or index.json)."""
    return tuple(params[k] for k in rule_family5().RULE_KEYS)


def hidden_source5(test):
    return test["hidden"]["files"][gen.common.HIDDEN_DIR + "/acc_orders.py"]


def scripted_scenario_only(source, steps=None):
    """A hidden battery of ag05 with every seeded constant emptied: what test_errors then holds is
    RULES_CASE alone - the scenario that has no seeded name in it.  `steps`: keep only that many
    steps of the scenario (the control of the cross table)."""
    text = source
    for name in AG05_SEEDED:
        text, n = re.subn(r"(?m)^%s = .*$" % name, "%s = []" % name, text)
        if n != 1:
            raise ValueError("the hidden battery of ag05 no longer assigns %s on one line" % name)
    if steps is not None:
        import ast
        m = re.search(r"(?m)^RULES_CASE = (.*)$", text)
        stock, played = ast.literal_eval(m.group(1))
        text = text[:m.start()] + "RULES_CASE = %r" % ((stock, played[:steps]),) + text[m.end():]
    return text


def scripted_histories(files, mod):
    """What a repository of ag05 DOES on the scripted scenario of the hidden batteries, for each of the
    10 quantity limits (the steps of the scenario depend on the limit alone): {limit: history}.  A
    history is written down the way the battery compares it - per step the outcome, the inventory,
    the open orders, the length of the journal and journal.entries - and is None when a step raises
    something the battery does not catch.  The specified history of a set of rules is
    scripted_history_as_specified(mod, R)."""
    out = {}
    with package_here(files, AG05_MODULES) as loaded:
        inv, jour, orders = loaded["inventory"], loaded["journal"], loaded["orders"]
        for cap in mod.LINE_CAPS:
            stock, steps = mod.rules_case_steps(cap)
            try:
                inventory, journal = inv.Inventory(dict(stock)), jour.Journal()
                book, history = orders.OrderBook(inventory, journal), []
                for op, args in steps:
                    try:
                        outcome = "ok"
                        if op == "place":
                            book.place(args[0], [tuple(line) for line in args[1]])
                        elif op == "cancel":
                            book.cancel(*args)
                        elif op == "undo":
                            result = journal.undo_last(book)
                            outcome = tuple(result) if isinstance(result, (list, tuple)) else result
                        else:
                            raise AssertionError(op)
                    except inv.Shortage:
                        outcome = "Shortage"
                    except orders.DuplicateOrder:
                        outcome = "DuplicateOrder"
                    except orders.UnknownOrder:
                        outcome = "UnknownOrder"
                    except jour.NothingToUndo:
                        outcome = "NothingToUndo"
                    except ValueError:
                        outcome = "ValueError"
                    history.append((outcome, copy.deepcopy(inventory.snapshot()),
                                    {oid: [tuple(line) for line in lines] for oid, lines in book.open.items()},
                                    len(journal.entries),
                                    [(e[0], e[1], [tuple(line) for line in e[2]]) for e in journal.entries]))
                out[cap] = history
            except Exception:
                out[cap] = None
    return out


def entries_neighbours(mod, R):
    """The two sets of rules of ag05 that differ from R in one rule on journal.entries:
    [(what differs, set of rules)]."""
    cap, merge, returns, entries_order, shape = R
    return [("entries in the other order", (cap, merge, returns, [v for v in mod.ENTRY_ORDERS if v != entries_order][0], shape)),
            ("an entry of the other shape", (cap, merge, returns, entries_order, [v for v in mod.ENTRY_SHAPES if v != shape][0]))]


def scripted_history_as_specified(mod, R):
    """The history the set of rules R specifies for the scripted scenario, in the form of scripted_histories."""
    _, played = mod.rules_case(R)
    return [(tuple(outcome) if isinstance(outcome, (list, tuple)) else outcome, snap,
             {oid: [tuple(line) for line in lines] for oid, lines in open_orders.items()}, n_entries,
             [(a, b, [tuple(line) for line in lines]) for a, b, lines in entries])
            for op, args, outcome, snap, open_orders, n_entries, entries in played]


def check_rule_sets_ag05(doc, index, live_index, quick, also_python=None, live_doc=None):
    """Parts W3 and W4 (see the comment above).  `live_doc`: the live tests file when it is here."""
    import hashlib
    import itertools
    mod = rule_family5()
    sets = list(mod.RULE_SETS)
    n = len(sets)
    names = {R: "%03d %s" % (i + 1, mod.rule_name(R)) for i, R in enumerate(sets)}
    section("W3 ag05: an instance of each of its %d sets of rules, and the cross table - in this process, no battery "
            "process is started" % n)
    check(n == len(set(sets)) == AG05_RULE_SETS >= MIN_RULE_SETS
          and set(sets) == set(itertools.product(mod.LINE_CAPS, mod.MERGE_ORDERS, mod.UNDO_RETURNS, mod.ENTRY_ORDERS, mod.ENTRY_SHAPES))
          and (len(mod.LINE_CAPS), len(mod.MERGE_ORDERS), len(mod.UNDO_RETURNS), len(mod.ENTRY_ORDERS), len(mod.ENTRY_SHAPES))
          == (10, 2, 3, 2, 2),
          "ag05 has %d sets of rules: 10 quantity limits of a line x 2 orders of the merged lines (orders.py) x 3 things "
          "undo_last returns x 2 orders of journal.entries x 2 shapes of an entry (journal.py). It had 60 until 2026-12-09, "
          "when the two rules on journal.entries were added" % n)
    made = {R: rule_set_instance(R, mod=mod) for R in sets}
    t_pub = [t for t in doc["tests"] if t["id"] == mod.ID][0]
    e_pub = index["tasks"][mod.ID]

    # (a) the set of rules decides the answer, and nothing else of the seed does
    keys = {R: gen.answer_key(m[2]) for R, m in made.items()}
    forms = {name: {text for key in keys.values() for path, text in key if path.endswith("/" + name)}
             for name in ("orders.py", "journal.py")}
    by_journal_rules = {}
    for R in sets:
        by_journal_rules.setdefault(R[2:], set()).update(t for p, t in keys[R] if p.endswith("/journal.py"))
    check(len(set(keys.values())) == n and len(forms["orders.py"]) == 20 and len(forms["journal.py"]) == 12
          and len(by_journal_rules) == 12 and all(len(v) == 1 for v in by_journal_rules.values()),
          "ag05: the %d sets have %d different reference answers apart from the names - 20 forms of orders.py x 12 forms of "
          "journal.py, one form of journal.py for each combination of its three rules (3 forms, one rule, until 2026-12-09)"
          % (n, n), (len(set(keys.values())), len(forms["orders.py"]), len(forms["journal.py"])))
    pub_spec = gen.public_instance(mod)
    pub_rules = rules5_of(pub_spec["params"])
    pub_bytes = {path.split("/")[-1]: hashlib.sha256(text.encode("utf-8")).hexdigest() for path, text in pub_spec["solution"].items()}
    check(pub_rules in keys and gen.answer_key(pub_spec) == keys.get(pub_rules) and rules5_of(e_pub["params"]) == pub_rules,
          "ag05: the reference answer is a function of the set of rules alone - the public instance's answer, names apart, "
          "is the answer of this file's instance of the same set (%s)" % names.get(pub_rules), pub_rules)
    check(pub_rules == PUBLISHED_PUBLIC_RULES_AG05 and pub_bytes == PUBLISHED_PUBLIC_ANSWER_AG05,
          "ag05: the public instance keeps the rules it had before 2026-12-09 (%s), and its reference answer is, byte for "
          "byte, the one that was published then - orders.py and journal.py have the sha256 they had in the first publication of 2026-12-09. "
          "(A change of the module that moves the public instance to another set of rules fails here: the published "
          "answer would become the answer of a set another seed can draw)" % names.get(PUBLISHED_PUBLIC_RULES_AG05),
          (pub_rules, pub_bytes))
    shares = [R for R in sets if R != pub_rules and gen.public_files_in(made[R][2], pub_spec, mod.ID)]
    free = [R for R in sets if R != pub_rules and R not in shares]
    same_journal = [R for R in sets if R != pub_rules and R[2:] == pub_rules[2:]]
    same_orders = [R for R in sets if R != pub_rules and R[:2] == pub_rules[:2]]
    check(sorted(shares) == sorted(same_journal + same_orders) and len(same_journal) == 19 and len(same_orders) == 11
          and len(free) == 209,
          "ag05: an answer is two files. %d of the %d other sets have one file of the public answer: %d the public journal.py "
          "(with another orders.py), %d the public orders.py (with another journal.py). gen.instantiate draws an instance of "
          "such a set again, so the instance of another seed has one of the %d sets that share no file with the public answer"
          % (len(shares), n - 1, len(same_journal), len(same_orders), len(free)))
    # No answer on file is right under ANOTHER set of rules - asked of what every stored answer DOES on the
    # scripted scenario, for the public instance and for this file's instance of each set (part V asks
    # the same of the texts).  The scenario is played for each of the 10 quantity limits and written down
    # the way the hidden battery compares it; an answer is "right under set S" when the history it gives for
    # the limit of S is the one S specifies.
    expect = {R: scripted_history_as_specified(mod, R) for R in sets}
    foreign, own_rules, no_rules, n_answers = [], 0, 0, 0
    for label, R, spec in [("public instance", pub_rules, pub_spec)] + [(names[R], R, m[2]) for R, m in made.items()]:
        for kind, files in answers_on_file(spec):
            got = scripted_histories(dict(spec["files"], **files), mod)
            right_for = [S for S in sets if got[S[0]] is not None and got[S[0]] == expect[S]]
            n_answers += 1
            own_rules += right_for == [R]
            no_rules += not right_for
            if [S for S in right_for if S != R] or (kind == "solution" and right_for != [R]):
                foreign.append((label, kind, [names[S] for S in right_for][:3]))
    # the control: the two answers that take one rule on journal.entries the other way, built here for the
    # public instance, are found as right under the set they belong to
    found = []
    for _, other in entries_neighbours(mod, pub_rules):
        got = scripted_histories(dict(pub_spec["files"], **mod.reference_files(pub_spec["names"][0], other)), mod)
        found.append([S for S in sets if got[S[0]] == expect[S]] == [other])
    check(len(set(map(repr, expect.values()))) == n and not foreign and own_rules and found == [True, True]
          and own_rules + no_rules == n_answers == (n + 1) * (1 + len(e_pub["alt"]) + len(e_pub["wrong"])),
          "ag05: no answer on file is right under ANOTHER set of rules. Every stored answer of the public instance and of "
          "an instance of each of the %d sets - the reference and the %d wrong answers; %d answers - was imported in this "
          "process and played through the scripted scenario for each of the 10 quantity limits. %d of them give the history "
          "that the instance's OWN set of rules specifies (the reference, and the wrong answers whose defect this short "
          "scenario does not reach); %d give the history of NO set; none gives the history of another set. The control: the "
          "two answers that keep journal.entries in the other order, or write an entry the other way round - built here, "
          "not on file - ARE found as right under the set they belong to"
          % (n, len(e_pub["wrong"]), n_answers, own_rules, no_rules), foreign[:4])
    note("answers on file, by the history they give on the scripted scenario: %d answers of %d instances - %d right under "
         "the instance's own set of rules, %d right under no set, %d right under another set"
         % (n_answers, n + 1, own_rules, no_rules, len(foreign)))
    drawn = [rules5_of(gen.instantiate(mod, seed)[0]["params"]) for seed in WIDTH_SEEDS]
    journal_forms_drawn = {R[2:] for R in drawn}
    check(set(drawn) <= set(free) and len(set(drawn)) >= MIN_RULE_SETS and pub_rules[2:] not in journal_forms_drawn,
          "ag05: the 24 fixed seeds draw %d different sets of rules, with %d of the 12 forms of journal.py - none of them a "
          "set that has the public journal.py or the public orders.py" % (len(set(drawn)), len(journal_forms_drawn)),
          sorted(names[R] for R in set(drawn))[:6])
    if live_index is not None:
        check(rules5_of(live_index["tasks"][mod.ID]["params"]) in free,
              "live: the ag05 instance of the live set has one of the %d sets of rules that share no file with the answer "
              "of the public instance (which one is not printed)" % len(free))

    # (b) every rule is written in the specification, in the words of its own value and of no other
    merge_words = {"first_seen": "in the order in which their SKUs first appear", "by_sku": "sorted by SKU (ordinary string comparison)"}
    undo_words = {"kind": "returns its kind: `\"place\"`, `\"cancel\"` or `\"fulfil\"`",
                  "kind_and_id": "returns the pair `(kind, order_id)` of that entry", "order_id": "returns the id of the order that entry was about"}
    unsaid = []
    for R, (t, _, _) in made.items():
        cap, merge, returns, entries_order, shape = R
        md = t["files"]["docs/SPEC.md"]
        said = ["`MAX_LINE_QTY` is %d:" % cap, merge_words[merge], undo_words[returns], mod.ENTRIES_WORDS[entries_order],
                "An entry is the tuple `(%s)`" % mod.ENTRY_TUPLE[shape]]
        other = (["`MAX_LINE_QTY` is %d:" % c for c in mod.LINE_CAPS if c != cap]
                 + [w for k, w in merge_words.items() if k != merge] + [w for k, w in undo_words.items() if k != returns]
                 + [w for k, w in mod.ENTRIES_WORDS.items() if k != entries_order]
                 + ["An entry is the tuple `(%s)`" % w for k, w in mod.ENTRY_TUPLE.items() if k != shape])
        if not all(s in md for s in said) or any(s in md for s in other):
            unsaid.append(names[R])
    check(not unsaid, "ag05: docs/SPEC.md of every set states its five rules in words - the quantity limit, the order of the "
                      "merged lines, what undo_last returns, the order of journal.entries, the shape of an entry - and holds "
                      "the words of no other value", unsaid[:4])

    # (c) the task is the same task in every set
    def shape_of(t, e, pkg):
        return (sorted(p.replace(pkg, "<pkg>") for p in t["files"]), t["prompt"].replace(pkg, "<pkg>"),
                sorted(re.findall(r"def (test_\w+)\(", hidden_source5(t))), t["hidden"]["timeout_s"], t["hidden"]["cpu_limit_s"],
                e["visible_failing_before"], e["visible_failing_after"], sorted(e["wrong"]), sorted(e["alt"]))
    pub_shape = shape_of(t_pub, e_pub, e_pub["names"][0])
    differ = [names[R] for R, (t, e, s) in made.items() if shape_of(t, e, s["names"][0]) != pub_shape]
    largest = max(len(v) for t, _, _ in made.values() for v in t["files"].values())
    cut = harness.TEST_OUTPUT_HEAD + harness.TEST_OUTPUT_TAIL + 150
    check(not differ and len(pub_shape[2]) == t_pub["hidden"]["expect_total"] == 9 and largest < cut,
          "ag05: every set is the same task - the opening message (but for the package name), the %d files of the "
          "repository, the %d hidden checks by name, the limits, the visible test that fails before, the %d wrong answers "
          "on file are those of the public instance; the largest file of any set has %d characters (a cut run_tests "
          "output has %d)" % (len(pub_shape[0]), len(pub_shape[2]), len(e_pub["wrong"]), largest, cut), differ[:4])

    # (d) the visible tests and (e) the WHOLE hidden battery, on the untouched repository and with the reference;
    # the two wrong answers that take one rule on journal.entries the other way
    bad_visible, bad_hidden, bad_neighbours = [], [], []
    for R, (t, e, s) in made.items():
        visible, hidden = t["files"]["tests/test_orders.py"], hidden_source5(t)
        with_ref = dict(t["files"], **s["solution"])
        ran0, failed0 = run_here(t["files"], visible, modules=AG05_MODULES)
        ran1, failed1 = run_here(with_ref, visible, modules=AG05_MODULES)
        if failed0 != sorted(e["visible_failing_before"]) or failed1 or ran0 != ran1 or ran0 < 6:
            bad_visible.append((names[R], failed0, failed1))
        ran0, failed0 = run_here(t["files"], hidden, modules=AG05_MODULES)
        ran1, failed1 = run_here(with_ref, hidden, modules=AG05_MODULES)
        if ran1 != 9 or failed1 or not failed0:
            bad_hidden.append((names[R], failed0, failed1))
        for name, neighbour in entries_neighbours(mod, R):
            other = dict(t["files"], **mod.reference_files(s["names"][0], neighbour))
            if run_here(other, visible, modules=AG05_MODULES)[1] or AG05_RULE_CHECK not in run_here(other, hidden, modules=AG05_MODULES)[1]:
                bad_neighbours.append((names[R], name))
    check(not bad_visible, "ag05, all %d sets: the untouched repository fails exactly the documented visible test (%s), and "
                           "with the reference answer every visible test passes"
          % (n, ", ".join(sorted(e_pub["visible_failing_before"]))), bad_visible[:4])
    check(not bad_hidden, "ag05, all %d sets: the reference answer passes its whole hidden battery (9 checks, run in this "
                          "process), and the untouched repository fails it" % n, bad_hidden[:4])
    check(not bad_neighbours, "ag05, all %d sets: the visible tests say nothing about journal.entries - the answers that keep "
                              "the entries in the other order, or write an entry the other way round (the reference answers "
                              "of the two sets that differ in one of these rules; this file builds them, none is on file), "
                              "pass every visible test and fail the hidden check %s" % (n, AG05_RULE_CHECK), bad_neighbours[:4])

    # (f) the scripted scenario depends on the set of rules and on nothing else of the seed
    moved = []
    for seed in [gen.PUBLIC_SEED] + WIDTH_SEEDS:
        d, _, _ = gen.build_suite(seed, verify=False, only=[mod.ID])
        t = d["tests"][0]
        if hidden_constant(t, "RULES_CASE") != hidden_constant(made[rules5_of(t["params"])][0], "RULES_CASE"):
            moved.append(seed)
    histories = {R: repr(hidden_constant(m[0], "RULES_CASE")) for R, m in made.items()}
    check(not moved and len(set(histories.values())) == n and not any(sku in h for h in histories.values() for sku in mod.SKU_POOL),
          "ag05: the scripted scenario of a hidden battery (RULES_CASE) holds no seeded name and depends on the set of rules "
          "alone - the public instance and the instances of the 24 fixed seeds hold, word for word, the scenario of this "
          "file's instance of the same set; the %d sets have %d different histories" % (n, len(set(histories.values()))), moved)

    # (g) the cross table: the reference answer of set x on the hidden battery of set y, all ordered pairs -
    # 57,360 of them, on every run (measured on 2026-12-09 inside a full selftest on a busy host: 27 seconds)
    section("W3 ag05, the cross table: the reference answer of each set against the hidden battery of every set (%d x %d)" % (n, n))
    only_scripted = {R: scripted_scenario_only(hidden_source5(m[0])) for R, m in made.items()}
    no_undo = {R: scripted_scenario_only(hidden_source5(m[0]), steps=4) for R, m in made.items()}
    answers, has_name = {}, []
    for R, (t, e, s) in made.items():
        pkg = s["names"][0]
        answers[R] = {path[len(pkg):]: text for path, text in s["solution"].items()}        # "/orders.py", "/journal.py"
        if gen.common.retarget(s["solution"], s["names"], ["<other>"]) != {"<other>" + rel: text for rel, text in answers[R].items()}:
            has_name.append(names[R])
    check(not has_name, "ag05: the two files of a reference answer do not hold the package name (they import each other "
                        "relatively), so the answer of one set is tried on another set's repository as it is written", has_name[:4])
    own_failed, passed, slipped = [], [], set()
    for y in sets:
        t_y, pkg_y = made[y][0], made[y][2]["names"][0]
        for x in sets:
            files = dict(t_y["files"])
            files.update({pkg_y + rel: text for rel, text in answers[x].items()})
            ran, failed = run_here(files, only_scripted[y], only=(AG05_RULE_CHECK,), modules=AG05_MODULES)
            if x == y:
                if failed or ran != 1:
                    own_failed.append(names[x])
                continue
            if not failed:
                passed.append((names[x], names[y]))
            if x[:2] + x[3:] == y[:2] + y[3:]:      # the pair differs only in what undo_last returns: the control
                if not run_here(files, no_undo[y], only=(AG05_RULE_CHECK,), modules=AG05_MODULES)[1]:
                    slipped.add((x, y))
    pairs = n * (n - 1)
    check(not own_failed, "ag05 cross table: the reference answer of each of the %d sets passes the rule check of its own "
                          "hidden battery" % n, own_failed[:4])
    check(not passed, "ag05 cross table: the reference answer of each of the %d sets FAILS the hidden battery of each of "
                      "the %d other sets - %d ordered pairs, none passes - and it fails by the scripted scenario alone "
                      "(every seeded scenario was taken out of the battery for this), so this holds for the instances of "
                      "every seed" % (n, n - 1, pairs), passed[:6])
    check(pub_rules in sets and not [p for p in passed if p[0] == names.get(pub_rules)],
          "ag05 cross table: in particular the reference answer of the public set - the published one - fails the hidden "
          "battery of each of the %d other sets, the %d that another seed can draw among them" % (n - 1, len(free)))
    must = n * (len(mod.UNDO_RETURNS) - 1)
    check(len(slipped) == must,
          "ag05 cross table, the control: with the last step of the scripted scenario (the undo) taken out, all %d pairs "
          "that differ only in what undo_last returns PASS the rule check. So the table can fail, and that step is needed"
          % must, len(slipped))
    note("cross table: %d ordered pairs, %d pass; control: without the undo step %d of the %d pairs that differ only in "
         "what undo_last returns pass" % (pairs, len(passed), len(slipped), must))

    if quick:
        note("(--quick: no reference answer of these sets was run through a real battery process; the full run does 20)")
        return
    # 20 sets: the i-th form of orders.py with the (i mod 12)-th form of journal.py - every form of both files
    orders_rules = list(itertools.product(mod.LINE_CAPS, mod.MERGE_ORDERS))
    journal_rules = list(itertools.product(mod.UNDO_RETURNS, mod.ENTRY_ORDERS, mod.ENTRY_SHAPES))
    cover = [orders_rules[i] + journal_rules[i % len(journal_rules)] for i in range(len(orders_rules))]
    section("W4 ag05: the reference answers of %d sets - every form of orders.py and of journal.py - through the real hidden "
            "battery (runner, limits)" % len(cover))
    try:
        other = subprocess.run([also_python, "-c", "import sys; print(sys.version.split()[0])"],
                               capture_output=True, text=True, timeout=60).stdout.strip() if also_python else ""
    except (OSError, subprocess.SubprocessError):
        other = ""
    failed_sets, failed_there, costs = [], [], []
    for R in cover:
        t, _, s = made[R]
        t = dict(t, hidden=dict(t["hidden"], expect_total=9))
        v = harness.run_hidden(t, s["solution"])
        if not v["passed"]:
            failed_sets.append((names[R], v["reason"], v["detail"]))
        costs.append(v["seconds"] if v["cpu_s"] is None else v["cpu_s"])
        if other:
            v = harness.run_hidden(t, s["solution"], python=also_python)
            if not v["passed"]:
                failed_there.append((names[R], v["reason"], v["detail"]))
    check(len({R[:2] for R in cover}) == 20 and len({R[2:] for R in cover}) == 12 and not failed_sets,
          "ag05, %d sets with every one of the 20 forms of orders.py and of the 12 forms of journal.py: the reference "
          "answer passes its whole hidden battery through the real runner (9 checks; %.1f to %.1f CPU s of the %s allowed)"
          % (len(cover), min(costs), max(costs), t_pub["hidden"]["cpu_limit_s"]), failed_sets[:3])
    if other:
        check(not failed_there, "ag05, the same %d sets: the reference answer passes under Python %s as well (this run is "
                                "Python %s)" % (len(cover), other, sys.version.split()[0]), failed_there[:3])
    else:
        note("(no --also-python: these reference answers were not run under a second interpreter)")
    # The answers that take one rule on journal.entries the other way are not on file (see W3).  Here they
    # are built for the instances ON DISK - the public one and, when it is here, the live one - and run
    # through the real battery of that instance: both must fail, in the check that holds the scripted scenario.
    on_disk = [("public", t_pub, e_pub)]
    if live_doc is not None and live_index is not None:
        on_disk.append(("live", [t for t in live_doc["tests"] if t["id"] == mod.ID][0], live_index["tasks"][mod.ID]))
    slipped = []
    for label, t, e in on_disk:
        for name, neighbour in entries_neighbours(mod, rules5_of(e["params"])):
            v = harness.run_hidden(t, mod.reference_files(e["names"][0], neighbour))
            if v["passed"] or AG05_RULE_CHECK not in v["failed"]:
                slipped.append((label, name, v["reason"]))
    check(not slipped, "ag05, the instance%s on disk (%s): the two answers that take one rule on journal.entries the other "
                       "way - the entries in the other order, an entry of the other shape - are built here and run through "
                       "its real hidden battery; both fail, in %s among others (which set the live instance has is not printed)"
          % ("s" if len(on_disk) > 1 else "", " and ".join(label for label, _, _ in on_disk), AG05_RULE_CHECK), slipped[:3])
    note("the two answers that take a rule on journal.entries the other way, through the real battery of the instance%s "
         "on disk (%s): %d runs, %d failed in %s"
         % ("s" if len(on_disk) > 1 else "", " and ".join(label for label, _, _ in on_disk), 2 * len(on_disk),
            2 * len(on_disk) - len(slipped), AG05_RULE_CHECK))


# ---- V: the files of a reference answer -----------------------------------------------------
# The external auditor compared the public answer folders with the live ones by hash (2026-12-09)
# and found files that are the same in both: stale.py of ag06 had no seeded parameter at all, and
# journal.py of ag05 had three forms.  A model trained on the public repository then has that
# part of the live answer word for word.  Two things are checked for all six families:
#   - no file of a reference answer has ONE text for every seed (apart from the seeded names).
#     For ag05 and ag06 that is a failure, and it is decided by exhaustion over their sets of
#     rules.  For the other families the first draws of the seeds below are tried; a file that
#     has one text there must be listed in gen.ONE_TEXT_FILES and is printed as a NOTE with its
#     share of the answer's lines, so that the README can say it.
#   - no seed but the public one gets a FILE of the public answer (gen.instantiate, third
#     condition) - on the seeds below, and on the two sets on disk.
# And two things for ag05 and ag06, by exhaustion over their sets of rules (added on 2026-12-09
# after a review found reference files of other sets on file inside WRONG answers of the public
# instance):
#   - of a set another seed can draw, no file of the reference answer has the text of ANY file
#     the public instance has on file - in whatever answer, at whatever place;
#   - where a file of an alternative or wrong answer of an instance has the text of a reference
#     file of some set, that set is the instance's own.
# (Part W asks the second thing of what the stored answers DO as well: an answer can follow the
# rules of another set in other words.)
FILE_SEEDS = WIDTH_SEEDS + list(range(1, 61))       # 84 seeds: the 24 of part S, then 1 to 60
EVERY_FILE_SEEDED = ("ag05_two_reports", "ag06_build_graph")      # families of which no file may be listed in gen.ONE_TEXT_FILES


def check_answer_files(doc, index, live_doc, live_index, pub_file, live_file):
    import random
    section("V  the files of a reference answer: none has one text for every seed, and no other seed gets a file of the "
            "public answer")
    listed_ok, one_text_found, all_shared, first_shared, any_answer, tried = True, {}, [], {}, [], {}
    on_file_of_other_sets = {}

    def on_file(spec):
        """Every file of every answer an instance has on file - the reference, the alternative and the wrong
        answers - as {(answer, path): text}, seeded names replaced by placeholders."""
        marks = ["<name %d>" % i for i in range(len(spec["names"]))]
        answers = [("solution", spec["solution"])]
        answers += [("alt/" + k, v["files"]) for k, v in spec.get("alt_solutions", {}).items()]
        answers += [("wrong/" + k, v["files"]) for k, v in spec["wrong"].items()]
        return {(kind, path): text for kind, files in answers
                for path, text in gen.common.retarget(files, spec["names"], marks).items()}

    for mod in gen.TASK_MODULES:
        pub = gen.public_instance(mod)

        def keyed(spec):
            return gen.common.retarget(spec["solution"], spec["names"], ["<name %d>" % i for i in range(len(spec["names"]))])
        draws = [mod.build(random.Random("%d/%s" % (seed, mod.ID))) for seed in FILE_SEEDS]
        how = "the first draws of %d seeds" % len(FILE_SEEDS)
        if hasattr(mod, "RULE_SETS"):
            draws += [mod.build(random.Random("selftest/rule-set/%d" % (i + 1)), rules=R) for i, R in enumerate(mod.RULE_SETS)]
            how = "an instance of each of its %d sets of rules, and %s" % (len(mod.RULE_SETS), how)
        texts, raw, in_answers = {}, {}, {}
        for spec in draws:
            # retarget keeps the order of the files, so the two dicts pair up: the text as it is written, and
            # the path and the text with the seeded names replaced
            for text_as_written, (path, text) in zip(spec["solution"].values(), keyed(spec).items()):
                texts.setdefault(path, set()).add(text)
                raw.setdefault(path, set()).add(text_as_written)
                in_answers[path] = in_answers.get(path, 0) + 1
        # a file that is in few of the answers (ag02 and ag03 write one of several files) is judged where it appears
        one_text = sorted(path for path, forms in texts.items() if len(forms) == 1 and in_answers[path] >= 8)
        one_text_found[mod.ID] = one_text
        listed = sorted(gen.ONE_TEXT_FILES.get(mod.ID, ()))
        listed_ok = listed_ok and one_text == listed
        pub_keyed = keyed(pub)
        total = sum(len(text.splitlines()) for text in pub_keyed.values())
        print("    %-22s %s" % (mod.ID, "; ".join("%s %d" % (path.replace("<name 0>/", ""), len(forms))
                                                  for path, forms in sorted(texts.items()))))
        for path in one_text:
            lines = len(pub_keyed.get(path, "").splitlines())
            print("  NOTE: %s: the file %s of the reference answer has ONE text for every seed%s (%s) - %d of the %d lines "
                  "of the public reference answer (%d %%). A model that has seen the public answer has this file of every "
                  "other set" % (mod.ID, path, " byte for byte" if len(raw[path]) == 1 else " apart from the seeded names",
                                 how, lines, total, round(100.0 * lines / total) if total else 0))
        # what gen.instantiate hands out for these seeds
        given = []
        for seed, first in zip(FILE_SEEDS, draws):
            if gen.public_files_in(first, pub, mod.ID):
                first_shared[mod.ID] = first_shared.get(mod.ID, 0) + 1
            spec, _, _ = gen.instantiate(mod, seed, public=pub)
            given.append(spec)
            shared = gen.public_files_in(spec, pub, mod.ID)
            if shared:
                all_shared.append((mod.ID, seed, shared))
        # ag05 and ag06, every answer on file - alternative and wrong answers as well as the reference: the
        # instances these seeds are given, and an instance of every set of rules another seed can draw
        if mod.ID in EVERY_FILE_SEEDED:
            pub_on_file = on_file(pub)
            others = given + [spec for spec in draws[len(FILE_SEEDS):]
                              if gen.answer_key(spec) != gen.answer_key(pub) and not gen.public_files_in(spec, pub, mod.ID)]
            tried[mod.ID] = (len(others) - len(given), len(pub_on_file))
            for spec in others:
                same = sorted(k for k, text in on_file(spec).items() if pub_on_file.get(k) == text)
                if same:
                    any_answer.append((mod.ID, spec["params"].get("rule_set"), same[:3]))
            # (a) The auditor's measure taken to the end: of a set of rules another seed can draw, no file of
            # the REFERENCE answer has the text of ANY file the public instance has on file - whatever answer
            # that file is in, whatever its place.  (b) What an instance has on file is written for its own
            # set of rules: a file of an alternative or wrong answer that has the text of a reference file of
            # SOME set is the reference file of the instance's own set.  Tried on the public instance, on an
            # instance of every set and on the instances the seeds are given.
            def name_of(path):
                return path.split("/")[-1]
            pub_texts = {}
            for (kind, path), text in pub_on_file.items():
                pub_texts.setdefault(name_of(path), set()).add(text)
            of_sets = draws[len(FILE_SEEDS):]
            drawable = [spec for spec in of_sets
                        if gen.answer_key(spec) != gen.answer_key(pub) and not gen.public_files_in(spec, pub, mod.ID)]
            found_public = [(mod.ID, spec["params"].get("rule_set"), name_of(path)) for spec in drawable
                            for path, text in keyed(spec).items() if text in pub_texts.get(name_of(path), ())]
            reference_texts = {}
            for spec in of_sets:
                for path, text in keyed(spec).items():
                    reference_texts.setdefault(name_of(path), set()).add(text)
            own_files, of_another_set = 0, []
            for spec in [pub] + of_sets + given:
                own = {name_of(path): text for path, text in keyed(spec).items()}
                for (kind, path), text in on_file(spec).items():
                    if kind != "solution" and text in reference_texts.get(name_of(path), ()):
                        if own[name_of(path)] == text:
                            own_files += 1
                        else:
                            of_another_set.append((mod.ID, spec["params"].get("rule_set"), kind, name_of(path)))
            on_file_of_other_sets[mod.ID] = (len(drawable), found_public, 1 + len(of_sets) + len(given), own_files,
                                             of_another_set, sum(len(v) for v in pub_texts.values()))
    check(listed_ok, "answer files: over the seeds tried (and, for ag05 and ag06, over every set of rules) the files of a "
                     "reference answer that have ONE text apart from the seeded names are exactly those gen.ONE_TEXT_FILES "
                     "lists: %s" % (dict((k, list(v)) for k, v in gen.ONE_TEXT_FILES.items()) or "none"), one_text_found)
    seeds_flat, readme = "", os.path.join(HERE, "README.md")
    if os.path.isfile(readme):
        with open(readme, encoding="utf-8") as f:
            text = f.read()
        if SEEDS_HEADING in text:
            seeds_flat = " ".join(text.split(SEEDS_HEADING, 1)[1].split(chr(10) + "## ", 1)[0].split())
    unnamed = [(tid, path) for tid, paths in gen.ONE_TEXT_FILES.items() for path in paths
               if "`%s` of `%s`" % (path.replace("<name 0>/", ""), tid.split("_")[0]) not in seeds_flat]
    check(isinstance(gen.ONE_TEXT_FILES, dict) and set(gen.ONE_TEXT_FILES) <= {mod.ID for mod in gen.TASK_MODULES} and not unnamed,
          "answer files: gen.ONE_TEXT_FILES holds task ids only, and README.md names every file it lists under \"%s\", as "
          "\"`<file>` of `<family>`\" - a file that is the same in every set is said where the reader looks for what a seed "
          "protects" % SEEDS_HEADING.lstrip("# "), unnamed)
    check(not any(one_text_found[tid] or gen.ONE_TEXT_FILES.get(tid) for tid in EVERY_FILE_SEEDED)
          and all(hasattr(mod, "RULE_SETS") for mod in gen.TASK_MODULES if mod.ID in EVERY_FILE_SEEDED),
          "answer files: in ag05 and in ag06 EVERY file of the reference answer depends on the drawn set of rules - no file "
          "has one text over all the sets of rules the generator can draw (decided by exhaustion: 240 and 40 sets), and "
          "gen.ONE_TEXT_FILES lists none of their files", {tid: one_text_found[tid] for tid in EVERY_FILE_SEEDED})
    check(not all_shared and sum(first_shared.values()) >= 10
          and all(first_shared.get(tid, 0) for tid in EVERY_FILE_SEEDED),
          "answer files: for none of the %d seeds does the instance gen.instantiate gives hold a file of the public reference "
          "answer (names apart; the files of gen.ONE_TEXT_FILES excepted) - and the rule had work to do: %d first draws had "
          "one and were drawn again (%s)" % (len(FILE_SEEDS), sum(first_shared.values()),
                                             ", ".join("%s %d" % (tid.split("_")[0], k) for tid, k in sorted(first_shared.items()))),
          all_shared[:4])
    check(not any_answer and sorted(tried) == sorted(EVERY_FILE_SEEDED) and tried["ag05_two_reports"][0] == 209
          and tried["ag06_build_graph"][0] == 27,
          "answer files, ag05 and ag06: of ALL the answers an instance has on file - the reference, the alternative and the "
          "wrong answers - no file has the text of the file of the same answer and place in the public instance. Tried on "
          "the instances the %d seeds are given and on an instance of every set of rules another seed can draw (%d sets "
          "of ag05, %d of ag06; the public instance has %d and %d such files). The auditor had found stale.py of both "
          "alternative answers and of ten wrong answers of ag06 the same in the public and in the live set"
          % (len(FILE_SEEDS), tried.get("ag05_two_reports", (0, 0))[0], tried.get("ag06_build_graph", (0, 0))[0],
             tried.get("ag05_two_reports", (0, 0))[1], tried.get("ag06_build_graph", (0, 0))[1]), any_answer[:4])
    o5 = on_file_of_other_sets.get("ag05_two_reports", (0, ["not tried"], 0, 0, ["not tried"], 0))
    o6 = on_file_of_other_sets.get("ag06_build_graph", (0, ["not tried"], 0, 0, ["not tried"], 0))
    check(not o5[1] and not o6[1] and (o5[0], o6[0]) == (209, 27),
          "answer files, ag05 and ag06: of the sets of rules another seed can draw (%d of ag05, %d of ag06), no file of the "
          "REFERENCE answer has the text of ANY file the public instance has on file - whatever answer that file is in "
          "(reference, alternative, wrong) and whatever its place (the public instance has %d and %d different texts on "
          "file). So a comparison by hash of the public answer folders with a live reference answer finds no file, in any "
          "season. (The first version of the widening, of 2026-12-09, failed this: wrong answers that were the reference "
          "answers of neighbour sets put the stale.py of all 27 sets, and the journal.py of 38 of the 209, on file)"
          % (o5[0], o6[0], o5[5], o6[5]), (o5[1] + o6[1])[:4])
    check(not o5[4] and not o6[4] and o5[3] and o6[3],
          "answer files, ag05 and ag06: what an instance has on file is written for ITS set of rules - where a file of an "
          "alternative or wrong answer has the text of a reference file of some set, that set is the instance's own (%d "
          "and %d such files, e.g. the order.py of an answer that repairs only the build order); none is a reference file "
          "of another set. Tried on the public instance, on an instance of every set of rules and on the instances the %d "
          "seeds are given (%d and %d instances). So the alternative and wrong answers of an instance put no reference "
          "file on file that its own reference answer does not hold - in the public set, and in a retired season's "
          "answer folders" % (o5[3], o6[3], len(FILE_SEEDS), o5[2], o6[2]), (o5[4] + o6[4])[:4])
    for tid, o in (("ag05", o5), ("ag06", o6)):
        note("%s: %d sets of rules another seed can draw; files of their reference answers that are on file in the public "
             "instance, in any answer: %d. Instances looked through: %d; files of their alternative and wrong answers that "
             "are a reference file of the instance's own set: %d, of another set: %d"
             % (tid, o[0], len(o[1]), o[2], o[3], len(o[4])))
    if live_doc is None:
        note("(the live set is not in this directory: its answer files were not compared with the public ones)")
        return
    pub_ref, live_ref, shared, shared_any, compared = harness.ref_path(pub_file), harness.ref_path(live_file), [], [], 0
    anywhere, files_seen = [], 0

    def texts_on_disk(ref_dir, entry, tid):
        """{file name: the texts of every file of that name that a set has on disk for a task, in any answer}"""
        out = {}
        for kind in [None] + ["alt/" + k for k in entry["alt"]] + ["wrong/" + k for k in entry["wrong"]]:
            files = ms.load_ref(ref_dir, tid, kind) if kind else ms.load_ref(ref_dir, tid)
            for path, text in gen.common.retarget(files, entry["names"], ["<name 0>"]).items():
                out.setdefault(path.split("/")[-1], set()).add(text)
        return out

    for t in live_doc["tests"]:
        tid = t["id"]
        live_names, pub_names = live_index["tasks"][tid]["names"], index["tasks"][tid]["names"]
        live_spec = {"solution": ms.load_ref(live_ref, tid), "names": live_names}
        pub_spec = {"solution": ms.load_ref(pub_ref, tid), "names": pub_names}
        if gen.public_files_in(live_spec, pub_spec, tid):
            shared.append(tid)
        if tid in EVERY_FILE_SEEDED:
            # the auditor's comparison, both ways: a file of one set's REFERENCE answer against every file the
            # other set has on disk for the task, in any answer and at any place
            for one, one_names, other_dir, other_entry, way in (
                    (live_spec["solution"], live_names, pub_ref, index["tasks"][tid], "live reference in ref_public/"),
                    (pub_spec["solution"], pub_names, live_ref, live_index["tasks"][tid], "public reference in ref/")):
                there = texts_on_disk(other_dir, other_entry, tid)
                files_seen += sum(len(v) for v in there.values())
                for path, text in gen.common.retarget(one, one_names, ["<name 0>"]).items():
                    if text in there.get(path.split("/")[-1], ()):
                        anywhere.append((tid, way, path.split("/")[-1]))
            for kind in (["alt/" + k for k in live_index["tasks"][tid]["alt"] if k in index["tasks"][tid]["alt"]]
                         + ["wrong/" + k for k in live_index["tasks"][tid]["wrong"] if k in index["tasks"][tid]["wrong"]]):
                there = gen.common.retarget(ms.load_ref(pub_ref, tid, kind), pub_names, ["<name 0>"])
                for path, text in gen.common.retarget(ms.load_ref(live_ref, tid, kind), live_names, ["<name 0>"]).items():
                    compared += 1
                    if there.get(path) == text:
                        shared_any.append(tid)
    check(not shared, "live: no file of a reference answer of the live set (ref/) is the file of the public set's answer "
                      "(ref_public/) with the names exchanged - the files of gen.ONE_TEXT_FILES excepted; what the generator "
                      "guarantees for every seed", shared)
    check(not shared_any and compared >= 20,
          "live, ag05 and ag06: no file of an alternative or a wrong answer of the live set is the file of the same answer "
          "and place in the public set, names exchanged (%d files compared)" % compared, sorted(set(shared_any)))
    check(not anywhere and files_seen >= 20,
          "live, ag05 and ag06, the auditor's comparison taken to the end: no file of the live reference answer has the "
          "text of ANY file under ref_public/ for the task - reference, alternative or wrong answer, at any place - and no "
          "file of the public reference answer that of any file under ref/ (names exchanged; %d different texts looked "
          "through)" % files_seen, [(tid, way) for tid, way, _ in anywhere][:4])


def rule_table(shard, cross, family="ag06"):
    """`selftest.py --rule-table`: part B for every set of rules of ag06 (or, with --family ag05, of
    ag05), through the real hidden batteries - the untouched repository, the reference, every
    alternative and every wrong answer (the slow ones included), each as ref/index.json says it
    must end.  `shard` = (i, n): only every n-th set, beginning with the i-th, so that n commands
    can run side by side.  `cross`: also the reference answer of each of the other sets through
    the real battery of each set (for ag05 that is 239 more battery runs per set)."""
    mod = rule_family5() if family == "ag05" else rule_family()
    sets = list(mod.RULE_SETS)
    mine = [R for i, R in enumerate(sets) if i % shard[1] == shard[0] - 1]
    section("%s, %d of its %d sets of rules (shard %d of %d) through the real hidden batteries%s"
            % (family, len(mine), len(sets), shard[0], shard[1], ", and the cross table" if cross else ""))
    rows = []
    for R in mine:
        label = "set %0*d" % (len(str(len(sets))), sets.index(R) + 1)
        try:
            # gen.py's verification: the reference passes, the untouched repository fails
            t, e, s = rule_set_instance(R, verify=True, mod=mod)
        except SystemExit as err:
            check(False, "%s (%s): generation with verification" % (label, mod.rule_name(R)), err)
            continue
        tid = t["id"]
        print("  [%5.0fs] %s  %s" % (time.time() - T0, label, mod.rule_name(R)), flush=True)
        check_tasks([t], {"tasks": {tid: e}}, {tid: {k: w["files"] for k, w in s["wrong"].items()}},
                    {tid: {k: a["files"] for k, a in s["alt_solutions"].items()}}, {tid: s["solution"]}, label)
        cpu = {}
        for what, files in [("reference", s["solution"])] + [(k, a["files"]) for k, a in s["alt_solutions"].items()]:
            v = harness.run_hidden(t, files)
            cpu[what] = (v["seconds"] if v["cpu_s"] is None else v["cpu_s"], v["seconds"])
        crossed = None
        if cross:
            crossed = [0, 0]
            for X in sets:
                if X == R:
                    continue
                v = harness.run_hidden(t, mod.reference_files(s["names"][0], X))
                crossed[0] += 1
                crossed[1] += bool(v["passed"])
            check(crossed[1] == 0, "%s: the reference answers of the %d other sets of rules fail its real hidden battery "
                                   "(%d passed)" % (label, crossed[0], crossed[1]))
        rows.append((label, mod.rule_name(R), cpu, crossed))
    alt_names = [k for k in rows[0][2] if k != "reference"] if rows else []
    print("\n| set | rules | reference: CPU s (clock s) | %s | reference answers of the other sets that pass |"
          % " | ".join("`%s`" % k for k in alt_names))
    print("|" + "---|" * (4 + len(alt_names)))
    for label, name, cpu, crossed in rows:
        print("| %s | %s | %s | %s |" % (
            label.split()[-1], name, " | ".join("%.1f (%.1f)" % cpu[k] for k in ["reference"] + alt_names),
            "not run" if crossed is None else "%d of %d" % (crossed[1], crossed[0])))
    if rows:
        limit_cpu, limit_wall = t["hidden"]["cpu_limit_s"], t["hidden"]["timeout_s"]
        ref_cpu = [r[2]["reference"] for r in rows]
        alt_cpu = [c for r in rows for k, c in r[2].items() if k != "reference"]
        print("\nreference answers: %.1f to %.1f CPU s of %s allowed, at most %.1f s on the clock of %s allowed%s"
              % (min(ref_cpu)[0], max(ref_cpu)[0], limit_cpu, max(c[1] for c in ref_cpu), limit_wall,
                 "; alternative answers: %.1f to %.1f CPU s, at most %.1f s on the clock"
                 % (min(alt_cpu)[0], max(alt_cpu)[0], max(c[1] for c in alt_cpu)) if alt_cpu else ""))
        check(max(ref_cpu)[0] < 0.75 * limit_cpu, "the reference answer of every set needs less than three quarters of the "
                                                  "CPU allowance of its hidden battery (as in part W2)")


def check_scratch(doc, ref_dir):
    """What the suite's own code writes while it is tested (the reason a tmpfs of 256 MB is ample)."""
    section("F0 the visible tests and the hidden batteries write no file - neither into the temporary directory nor into "
            "the directory they run in")
    scratch = tempfile.mkdtemp(prefix="agentic_selftest_scratch_")
    saved = {k: os.environ.get(k) for k in ("TEMP", "TMP", "TMPDIR")}

    def listing(root):
        return sorted(os.path.relpath(os.path.join(base, n), root) for base, _, names in os.walk(root) for n in names)
    left = {}
    try:
        for k in saved:
            os.environ[k] = scratch                       # what the child processes get as their temporary directory
        for t in doc["tests"]:
            files = dict(t["files"])
            files.update(ms.load_ref(ref_dir, t["id"]))
            ws = harness.Workspace(files)
            try:
                before = listing(ws.root)
                _, res = harness.run_visible_tests(t, ws)
                new_visible = sorted(set(listing(ws.root)) - set(before))
            finally:
                ws.cleanup()
            ws = harness.Workspace(dict(files, **t["hidden"]["files"]))
            try:
                before = listing(ws.root)
                out = harness.current_isolation().run(list(t["hidden"]["cmd"]) + ["scratch-check", str(t["hidden"]["cpu_limit_s"])],
                                                      ws.root, t["hidden"]["timeout_s"])
                new_hidden = sorted(set(listing(ws.root)) - set(before))
            finally:
                ws.cleanup()
            ran = "ACCEPTANCE scratch-check total=%d passed=%d " % (t["hidden"]["expect_total"], t["hidden"]["expect_total"])
            if new_visible or new_hidden or os.listdir(scratch) or ran not in out["output"] or res["exit"] is None:
                left[t["id"]] = (new_visible, new_hidden, os.listdir(scratch), out["output"][-120:])
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(scratch, ignore_errors=True)
    check(not left, "scratch: for all six tasks of the public set, with the reference applied, the visible tests and the "
                    "hidden battery leave no file behind - not in the temporary directory their processes are given, not in "
                    "the directory they run in (no bytecode either: -B). What a container's /tmp has to hold is what code a "
                    "model wrote puts there, which is what the 256 MB of the tmpfs are a ceiling for", left)


# ---- D: other seeds -------------------------------------------------------------------------
# With the public seed these draw every value of every axis below: every defect a seed can plant
# and every rule it can draw that has two or three values.  (The rules with more values - the
# separator and field order of ag02, the quantity limit of ag05, the formatting of ag04 - are
# exercised by whatever these four seeds and the live seed happen to draw.  The tie rule of ag06
# has five values since 2026-12-09 and is not an axis here: part W builds and checks an instance
# of every one of the 40 sets of rules of ag06, and W2 runs both alternative answers and the
# re-sorting answer through the real battery of one set of each tie rule.)
DEFAULT_EXTRA_SEEDS = "3,7,24"


def variant_axes():
    """What a seed plants and the two- and three-valued rules it draws, per task: {axis: every value}."""
    from taskdefs import ag01_tariff, ag02_pipeline, ag03_stale_test, ag05_two_reports
    return {"ag01.defect": set(ag01_tariff.VARIANTS), "ag01.band_rule": set(ag01_tariff.BAND_RULES),
            "ag01.rounding": set(ag01_tariff.ROUNDINGS), "ag01.round_step": set(ag01_tariff.ROUND_STEPS),
            "ag02.defect": set(ag02_pipeline.VARIANTS), "ag02.offset_rule": set(ag02_pipeline.OFFSET_RULES),
            "ag02.window_label": set(ag02_pipeline.WINDOW_LABELS),
            "ag03.defect": set(ag03_stale_test.DEFECTS), "ag03.stale_kind": set(ag03_stale_test.STALE),
            "ag03.pay_rounding": set(ag03_stale_test.PAY_ROUNDINGS), "ag03.split_order": set(ag03_stale_test.SPLIT_ORDERS),
            "ag03.week_pay": set(ag03_stale_test.WEEK_PAYS),
            "ag04.header_upper": {True, False},
            "ag05.rollback_defect": set(ag05_two_reports.ROLLBACK_DEFECTS),
            "ag05.undo_defect": set(ag05_two_reports.UNDO_DEFECTS),
            "ag05.merge_order": set(ag05_two_reports.MERGE_ORDERS), "ag05.undo_returns": set(ag05_two_reports.UNDO_RETURNS),
            "ag05.entries_order": set(ag05_two_reports.ENTRY_ORDERS), "ag05.entry_shape": set(ag05_two_reports.ENTRY_SHAPES),
            # ag06: its three two-valued rules; the tie rule has five values: part W checks all 40 sets, and W2 runs
            # the alternative answers and the re-sorting answer under each of the five
            "ag06.priority_rule": {"highest first", "lowest first"}, "ag06.frozen_hands_on_change": {True, False},
            "ag06.frozen_hands_on_received": {True, False}}


def planted(tasks):
    """What one instance set drew: {axis: value}, read from the params in ref/index.json."""
    out = {}
    for tid, entry in tasks.items():
        for axis in variant_axes():
            task, key = axis.split(".")
            if tid.startswith(task) and key in entry["params"]:
                out[axis] = entry["params"][key]
    return out


def check_seed(seed):
    section("D  freshly generated instance set, seed %d" % seed)
    try:
        # itself refuses a reference that fails, an untouched repository that passes, and an instance
        # on which the public reference answer (names exchanged) passes
        doc, index, specs = gen.build_suite(seed)
    except SystemExit as e:
        check(False, "seed %d: generation" % seed, e)
        return {}
    doc = json.loads(json.dumps(doc))
    index = json.loads(json.dumps(index))
    check_tasks(doc["tests"], index,
                {tid: {k: v["files"] for k, v in s["wrong"].items()} for tid, s in specs.items()},
                {tid: {k: v["files"] for k, v in s.get("alt_solutions", {}).items()} for tid, s in specs.items()},
                {tid: s["solution"] for tid, s in specs.items()}, "seed %d" % seed, skip_slow=True)
    return planted(index["tasks"])


def main(argv=None):
    ap = argparse.ArgumentParser(description="Self-test of the agentic suite")
    ap.add_argument("--quick", action="store_true", help="skip the extra seeds and the time-limit answers")
    ap.add_argument("--seeds", default=DEFAULT_EXTRA_SEEDS, help="extra seeds for part D (comma separated)")
    ap.add_argument("--also-python", default=os.environ.get("AGENTIC_SELFTEST_PYTHON") or None, metavar="EXE",
                    help="a second interpreter (e.g. the GPU box's Python 3.12): part E also checks that the "
                         "hidden batteries give the same verdicts under it")
    ap.add_argument("--real-docker", default=None, metavar="IMAGE",
                    help="also run part R: the container path with the real docker client and this image (it must be on "
                         "the machine; nothing is pulled). Without it the container path is checked against a fake client only")
    ap.add_argument("--seed-table", action="store_true",
                    help="nothing else: generate the 24 fixed seeds 910000 + 7919*k with verification, run the public "
                         "reference answers against them, run the answers of seeds that drew the same rules against each "
                         "other, and print the two tables of README.md, 'Seeds' (some minutes; the README has the time)")
    ap.add_argument("--rule-table", action="store_true",
                    help="nothing else: every one of the 40 sets of rules of ag06 through the real hidden batteries - the "
                         "untouched repository, the reference, every alternative and every wrong answer, the slow ones "
                         "included (about a minute per set; the README has the time)")
    ap.add_argument("--family", default="ag06", choices=("ag05", "ag06"),
                    help="with --rule-table: the family whose sets of rules are run - ag06 (40 sets, the default) or ag05 "
                         "(240 sets)")
    ap.add_argument("--shard", default="1/1", metavar="I/N",
                    help="with --rule-table: only every N-th set of rules, beginning with the I-th - to run N commands "
                         "side by side")
    ap.add_argument("--cross", action="store_true",
                    help="with --rule-table: also the reference answers of the 39 other sets through the real battery of "
                         "each set (the selftest runs this cross table in its own process on every run; this repeats it "
                         "with the runner and the limits, 39 more battery runs per set)")
    a = ap.parse_args(argv)
    harness.set_isolation(SELFTEST_ISOLATION)          # what this script runs is the suite's own (see SELFTEST_ACCEPTS)
    if a.seed_table:
        seed_table()
        print("\n[%5.0fs] %d checks, %d failed" % (time.time() - T0, COUNT[0], len(FAILS)))
        return 1 if FAILS else 0
    if a.rule_table:
        try:
            shard = tuple(int(x) for x in a.shard.split("/"))
            if len(shard) != 2 or not 1 <= shard[0] <= shard[1]:
                raise ValueError
        except ValueError:
            ap.error("--shard takes I/N with 1 <= I <= N")
        rule_table(shard, a.cross, a.family)
        print("\n[%5.0fs] %d checks, %d failed" % (time.time() - T0, COUNT[0], len(FAILS)))
        for f in FAILS:
            print("  - " + f)
        return 1 if FAILS else 0

    def load(tests_file):
        d = harness.load_tests(tests_file)
        with open(os.path.join(harness.ref_path(tests_file), "index.json"), encoding="utf-8") as f:
            return d, json.load(f)
    pub_file, live_file = os.path.join(HERE, harness.PUBLIC_TESTS), os.path.join(HERE, harness.LIVE_TESTS)
    doc, index = load(pub_file)
    live_doc = live_index = live_seed = None
    if os.path.isfile(live_file):
        live_doc, live_index = load(live_file)
        try:
            live_seed = gen.live_seed(create=False)             # read for the comparisons below; never printed
        except gen.SeedFileError:
            live_seed = None
    print("agentic suite selftest - public set seed %s, live set %s, Python %s, %s" % (
        doc["seed"], "not here (tests.json is missing: parts A, B and L cover the public set only)" if live_doc is None
        else "present (seed file %s)" % ("readable" if live_seed is not None else "NOT here"),
        sys.version.split()[0], sys.platform))

    def files_of(d, ix, ref_dir):
        return ({t["id"]: {k: ms.load_ref(ref_dir, t["id"], "wrong/" + k) for k in ix["tasks"][t["id"]]["wrong"]} for t in d["tests"]},
                {t["id"]: {k: ms.load_ref(ref_dir, t["id"], "alt/" + k) for k in ix["tasks"][t["id"]]["alt"]} for t in d["tests"]},
                {t["id"]: ms.load_ref(ref_dir, t["id"]) for t in d["tests"]})

    check_generator(doc, index, pub_file, doc["seed"], "public")
    if live_doc is not None:
        check_generator(live_doc, live_index, live_file, live_seed, "live")
    ref_dir = harness.ref_path(pub_file)
    section("B  tasks: reference passes, wrong answers fail (public set, files from ref_public/)")
    check_tasks(doc["tests"], index, *files_of(doc, index, ref_dir), "seed %s" % doc["seed"], skip_slow=a.quick)
    if live_doc is not None:
        section("B  tasks: reference passes, wrong answers fail (live set, files from ref/)")
        check_tasks(live_doc["tests"], live_index, *files_of(live_doc, live_index, harness.ref_path(live_file)), "live set",
                    skip_slow=a.quick)
    check_seeds(doc, index, pub_file, live_doc, live_index, live_file)
    check_answer_files(doc, index, live_doc, live_index, pub_file, live_file)
    check_rule_sets(doc, index, live_index, a.quick, a.also_python, live_doc)
    check_rule_sets_ag05(doc, index, live_index, a.quick, a.also_python, live_doc)
    check_harness(doc, index, pub_file)
    check_scratch(doc, ref_dir)
    check_isolation(doc, index, pub_file)
    check_unfinished(doc, index, pub_file)
    if live_doc is not None:
        check_live(doc, pub_file, live_doc, live_file, live_seed)
    else:
        note("(part L skipped: tests.json, the live set, is not in this directory)")
    check_regressions(doc, index, ref_dir, a.also_python)
    check_audit_1211(doc, index, pub_file)
    if a.also_python and live_doc is not None:
        check_second_python(a.also_python, live_doc, live_index, harness.ref_path(live_file), "live set")
    if a.real_docker:
        check_real_docker(a.real_docker, doc, ref_dir)
    if not a.quick:
        drawn = {doc["seed"]: planted(index["tasks"])}
        for s in [int(x) for x in a.seeds.split(",") if x.strip()]:
            drawn[s] = check_seed(s)
        section("planted variants per seed")
        for s, d in drawn.items():
            print("  seed %-9s %s" % (s, "; ".join("%s=%s" % kv for kv in sorted(d.items()))))
        missing = {axis: sorted(map(str, values - {d.get(axis) for d in drawn.values()}))
                   for axis, values in variant_axes().items()}
        missing = {axis: values for axis, values in missing.items() if values}
        if doc["seed"] == gen.DEFAULT_SEED and a.seeds == DEFAULT_EXTRA_SEEDS:
            check(not missing, "the public seed and the extra seeds exercise every defect a seed can plant and every value "
                               "of every two- or three-valued rule it can draw (%d axes)" % len(variant_axes()), missing)
        elif missing:
            print("  NOTE: variants not exercised by these seeds: %s" % missing)

    section("the harness's own meta fields against the list of what --meta may not set")
    unknown = sorted(SEEN_META - HANDED_OVER - harness.OWN_META_FIELDS)
    check(not unknown and len(SEEN_META & harness.OWN_META_FIELDS) >= 50,
          "every meta key of every row the harness wrote in this selftest is listed in harness.OWN_META_FIELDS (%d of its %d "
          "names were seen) - a field added to the rows without being added to that list, and so open to --meta, fails here"
          % (len(SEEN_META & harness.OWN_META_FIELDS), len(harness.OWN_META_FIELDS)), unknown)
    note("own fields no row of this run carried: %s" % (", ".join(sorted(harness.OWN_META_FIELDS - SEEN_META)) or "none"))

    print("\n[%5.0fs] %d checks, %d failed" % (time.time() - T0, COUNT[0], len(FAILS)))
    if FAILS:
        print("SELFTEST FAILED:")
        for f in FAILS:
            print("  - " + f)
        return 1
    print("SELFTEST OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
