#!/usr/bin/env python3
"""Seeded generator of the v2 coding suite (Benchmark v2.0 task set).

    python gen.py --public            # the PUBLIC set: tests_public.json, ref_public/, wrong_public/, accept_public/
                                      # (also what gen.py does without any of these flags)
    python gen.py --live              # the LIVE set:   tests.json, ref/, wrong/, accept/
    python gen.py --seed N --outdir D # an instance set of any other seed, into another directory
                                      # (D/tests.json, D/ref, D/wrong, D/accept)
    python gen.py --only c05 --outdir D   # only tasks whose id starts with the prefix (development)

Every task lives in tasks/<id>.py and exposes build(rng) -> dict. The task's spec parameters,
its example, its hidden cases and its scale inputs all come from `rng`, which is seeded from
(seed, task id): a new seed gives a new instance set of the same 30 task FAMILIES, so a leaked
set can be replaced without redesigning anything. The generator computes every expected value by
running the reference solution it is about to write, and (where the task module has one)
cross-checks that reference against an independent brute-force oracle first.

Two named seeds.
  PUBLIC  SEED_PUBLIC below, a number anyone may know. Its instance set stays in the suite
          folder under names that end in _public, so that the method can be checked: the tasks,
          the hidden cases, the reference, wrong and other correct answers, the checker on them.
  LIVE    read from SEED_LIVE_FILE - one line holding an integer, in the folder ABOVE the suite
          folders, never inside one. Its instance set is what models are run on and carries the
          plain names the runners read (tests.json). This generator never prints the value and
          never writes it into a file: a live set says "seed": "live-<12 hex digits>" where the
          public one gives the number. The digits are a fingerprint of the CONTENT of the set
          (instance_id: a hash of its tests), not of the seed; the runners copy the seed entry
          into every row (meta.tests_seed), so rows of two live seasons can be told apart, and
          rows of the live set from rows of the public one. Both sets also carry the
          fingerprint by itself, as "instance_set".
A set of any other seed (--seed N) is not one of the suite's two sets and is refused without
--outdir; so is a partial build (--only); so is either of them with --outdir D when D is the suite
folder under another spelling (other case, a relative path, a link - is_suite_folder); and so is a
live set built from another seed file than SEED_LIVE_FILE. A live seed file that holds the public
seed is refused as well.

What a set of another seed never shares with the public set (draw_task). The public set is for
anyone to read, with a reference answer for every task. So for every seed other than the public
one, and for every task, the generator guarantees by construction:
  - the PROMPT is not word for word the prompt of the public instance,
  - the HIDDEN CASES (the verification data of the test) are not those of the public instance, and
  - the RULES of the task are not those of the public instance (same_answer): every task module
    returns, as `_rules`, the behaviour rules it drew - directions, boundaries, thresholds,
    orders, formats; no names, no notation, no example - and those are not the public ones; nor
    is the reference answer, as a text, the reference answer of the public instance. Two
    instances with the same rules under other names or with another example would otherwise be
    told apart by their prompts and still be passed by one and the same answer, renamed.
  - the REFERENCE ANSWER OF THE PUBLIC INSTANCE DOES NOT PASS the hidden cases of the instance
    (public_answer_passes): the generator grades it, the way a finished answer of a model is
    graded (checker.grade_one). Rules that differ do not prove this - two sets of declared rules
    can agree on every hidden case an instance happens to hold, or a module can leave a choice
    out of `_rules` -, so it is not left to the rules: it is run.
It builds the public instance of the task in memory, draws the task from its usual stream, and
where the draw fails one of the conditions it draws again - attempt 1, 2, ... of a stream that
depends on the seed, the task id and the attempt counter (task_rng), so the result is the same on
every run - until all four hold. Prompt and hidden cases are compared as a tests file holds them
(as_written), the reference as its file holds it; the hidden cases are the fields named in
VERIFY_KEYS; the rules as JSON holds them. A task family whose prompt has one wording cannot meet
the first condition, and one that has a single set of rules, or whose reference answer is the
same text for every seed, cannot meet the third: after MAX_REDRAWS re-draws the build stops with
an error that names the task. So it does when the public answer passes every draw: the hidden
cases of the family do not tell its rules apart. A task module that returns no `_rules` stops the
build at once, for every seed, the public one included. The only way around these errors is to
name the family in SAME_PROMPT_EXCEPTIONS or in SAME_ANSWER_EXCEPTIONS (each entry needs its
reason in README.md); such a family keeps the public wording, or the public rules and with them
an instance the public answer passes, and is held to the other conditions. Both constants are
empty. The public set itself is built from its seed as it always was. After a set of another seed
is written, one more line says how many tasks were re-drawn and which families are exempt; that
line says nothing of the seed.

The grader. Building the PUBLIC set grades nothing and imports no grader. Building a set of any
other seed imports this suite's checker - and with it bench/grader.py - for the fourth condition
alone: one reference answer of the public set per drawn instance, and before that, once per task,
the same answer against the public instance, which has to pass (a grader that fails everything
would make "the public answer fails" mean nothing; the build stops if it does not). Every other
grading - references, wrong answers, other correct answers - is selftest.py's. (Until 2026-12-09
the generator graded nothing: that the public answer fails a set of another seed was measured on
fixed seeds and printed as a note for the live set. In a rehearsal of a season rotation on that
day the public answer of c07_crowd_step passed its instance of a scratch season while every
self-test ended with exit code 0.)
"""
import argparse
import hashlib
import importlib
import json
import math
import os
import random
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from lib import harness as H          # noqa: E402
from tasks import ORDER               # noqa: E402

BENCHMARK = "v2.0"             # the name of the task sets; the version of the scoring rules is bench/scoring.py's
SEED_PUBLIC = 20261205         # the PUBLIC demonstration seed
SEED_LIVE_FILE = os.path.normpath(os.path.join(HERE, "..", "seed_live.txt"))
GROUPS = ("algorithmic", "bugfix-project", "spec-module")          # 20 / 6 / 4 tasks
CATEGORIES = ("algorithm", "data-structure", "parsing", "simulation", "sql", "bugfix", "spec-module")
EXT = {"python": "py", "stdio": "py", "sqlite": "sql", "project": "md"}
GENERATED_DIRS = ("ref", "wrong", "accept")     # ref/ one reference per task; wrong/ answers that must
                                                # fail; accept/ other correct answers that must pass
# instance set -> (tests file, suffix of its three generated directories)
SET_FILES = {"live": ("tests.json", ""), "public": ("tests_public.json", "_public"), "custom": ("tests.json", "")}
MAX_NUM_CTX = 81920
# The fields of a test that an answer is run against - its hidden cases. A task module returns
# them as `data`; bench/grader.py reads them by verify type (python: asserts; sqlite: setup,
# expected, more_cases; stdio: cases; project: files, test_code).
VERIFY_KEYS = ("asserts", "setup", "expected", "more_cases", "cases", "files", "test_code")
MAX_REDRAWS = 32               # re-draws of one task before the build gives up (draw_task). A family whose
                               # draw is the public wording every second time fails all of them once in
                               # 2**33 builds; a family with one wording fails after 33 builds of the task
# Task families that are NOT held to "the prompt is never word for word the public one": their
# prompt has one wording, whatever the seed, so no re-draw can change it. Whoever has the public
# set has read these prompts as every live set words them, with a reference answer for each. The
# tuple is meant to be EMPTY, and it is: a family is named here only with its reason in README.md,
# and selftest.py fails when a family named here turns out to have more than one wording.
SAME_PROMPT_EXCEPTIONS = ()
# Task families that are NOT held to "the rules of the task are never those of the public
# instance": families with a single set of rules, or whose module names no rules (`_rules`), so
# that no re-draw can change what a correct answer has to do. Whoever has the public set has an
# answer that passes every instance of such a family. The tuple is meant to be EMPTY, and it is
# (until 2026-12-08 it named five bug-fix projects, c22 to c26, whose package and defects did not
# depend on the seed). A family is named here only with its reason in README.md, and selftest.py
# fails when a family named here turns out to have more than one set of rules.
SAME_ANSWER_EXCEPTIONS = ()


def same_path(a, b):
    """True when `a` and `b` name the same file or folder, however each is spelled: other case on
    a file system that ignores case, a relative path, a trailing separator, `x/..`, a short (8.3)
    name, a link or junction. What exists is compared by identity (os.path.samefile), the rest by
    its resolved, case-normalised path."""
    try:
        if os.path.samefile(a, b):
            return True
    except (OSError, ValueError):
        pass                                        # one of them does not exist
    canon = lambda p: os.path.normcase(os.path.realpath(p))
    return canon(a) == canon(b)


def is_suite_folder(path):
    """True when `path` IS the suite folder, however it is spelled (same_path). Every refusal to
    write into the suite folder asks this. (Until 2026-12-07 the path STRINGS were compared, so
    `--seed 7 --outdir` with the folder's name in capitals was let through and replaced the live
    set, and `--live --only c05 --outdir` the same way left a live set of one test.)"""
    return same_path(path, HERE)


def instance_id(tests):
    """12 hex digits that name an instance set by its content - every test definition: prompts,
    hidden cases, budgets. The same formula as in the reasoning and text suites (sha256 over the
    tests as compact JSON with sorted keys); bench/v2/selftest_aggregate_v2.py recomputes it for
    all five suites."""
    blob = json.dumps(tests, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("ascii")).hexdigest()[:12]


def read_live_seed(path=SEED_LIVE_FILE):
    """The live seed. The file holds one line with a non-negative integer (blank lines and lines
    that start with # are ignored). The value is returned and never shown."""
    try:
        with open(path, encoding="utf-8-sig") as f:
            lines = [l.strip() for l in f.read().splitlines()]
    except OSError:
        raise SystemExit("the live seed file %s cannot be read. It holds one line with an integer, lies outside "
                         "the suite folders and is not published; without it only the public set can be built."
                         % path)
    lines = [l for l in lines if l and not l.startswith("#")]
    if len(lines) != 1 or not re.fullmatch(r"\d+", lines[0]):
        raise SystemExit("the live seed file %s must hold exactly one line with a non-negative integer" % path)
    return int(lines[0])


def set_dirs(seed_name):
    """The three generated directories of an instance set: ref, wrong, accept (+ "_public")."""
    return tuple(d + SET_FILES[seed_name][1] for d in GENERATED_DIRS)


def est_prompt_tokens(prompt):
    # Deliberately pessimistic (code tokenises at 3.3-4 chars per token): num_ctx must COVER the
    # prompt plus the full output budget on every tokenizer we run. An estimate, not a count.
    return int(math.ceil(len(prompt) / 3.0))


def task_rng(seed, tid, attempt=0):
    """The stream one task instance is built from. Attempt 0 is the stream the suite has always
    used (lib.harness.task_rng: seed and task id); a re-draw - attempt 1, 2, ... - is another
    independent, reproducible stream of the same seed, the same task id and the attempt counter."""
    if attempt == 0:
        return H.task_rng(seed, tid)
    return random.Random("v2-coding:%s:%s:redraw-%d" % (seed, tid, attempt))


def hidden_cases(fields):
    """The hidden cases among `fields` - a task module's `data`, or a test of a tests file: the
    entries named in VERIFY_KEYS."""
    return {k: v for k, v in fields.items() if k in VERIFY_KEYS}


def as_written(value):
    """`value` as a tests file holds it: compact JSON with sorted keys, the form instance_id
    hashes. Two instances are the same when they are the same in the file - a tuple is written as
    a list is - so what draw_task compares is what anyone who holds the two files can compare."""
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def reference_text(b):
    """The reference answer of the task instance `b` as its file holds it (write() ends every
    generated file with a line end)."""
    return b["ref"] if b["ref"].endswith("\n") else b["ref"] + "\n"


def rules_of(b):
    """The behaviour rules the task module drew for the instance `b` - the entry `_rules` of what
    build() returns - or None when the module names none. `_rules` is a dict of the seeded choices
    that change what a correct answer has to DO: a direction, a boundary, a threshold, an order, a
    format. Names (of functions, tables, columns, events), notation and the example are not part
    of it: an instance that has the public rules under other names is passed by the public
    answer with the names exchanged, and must count as the public one. An empty dict is no
    rules."""
    rules = b.get("_rules")
    return rules if isinstance(rules, dict) and rules else None


def same_answer(b, public):
    """True when the instance `b` asks for the answer the public instance asks for, as far as the
    generator can tell without running anything:
      - its task module says that it drew the rules of the public instance: `_rules` (rules_of) is
        the public one, as JSON holds it. Such an instance has the public rules under other
        names or with another example; or
      - its reference answer is, as a text, the reference answer of the public instance - then the
        answer in ref_public/ passes this instance, whatever its prompt and its hidden cases.
    An instance whose module names no rules is compared by its reference text alone (draw_task
    refuses to build such a family unless it is exempt).
    The reverse is not proven here: two sets of rules that differ may still agree on the hidden
    cases of an instance. Whether the public reference answer passes an instance is therefore RUN,
    for every instance of every set of another seed (public_answer_passes, the fourth condition
    of draw_task)."""
    if reference_text(b) == reference_text(public):
        return True
    return (rules_of(b) is not None and rules_of(public) is not None
            and as_written(rules_of(b)) == as_written(rules_of(public)))


def need_rules(b, tid):
    """Stops the build (SystemExit) when the task module of `tid` names no rules for the instance
    `b` and the family is not exempt (SAME_ANSWER_EXCEPTIONS)."""
    if rules_of(b) is None and tid not in SAME_ANSWER_EXCEPTIONS:
        raise SystemExit(
            "%s: the task module names no rules: build() must return `_rules`, a dict of the seeded choices that change "
            "what a correct answer has to do (no names, no notation, no example). Without it the generator cannot tell "
            "an instance that has the rules of the public set under other names from a new one. Return it in "
            "tasks/%s.py. A family is left out of this guarantee only by naming it in gen.SAME_ANSWER_EXCEPTIONS, with "
            "its reason in README.md." % (tid, tid))


def as_answer(verify_type, text):
    """A reference answer handed in the way a model hands in an answer: a project reference is a
    model-style answer already (`# file:` blocks); anything else goes into one fenced block."""
    if verify_type == "project":
        return text
    return "```%s\n%s\n```\n" % ("sql" if verify_type == "sqlite" else "python", text.rstrip("\n"))


def graded_test(b, tid):
    """What an answer to the task instance `b` is run against, as a tests file holds it: the
    verify type, for a python test its language, and the hidden cases (`data`) - the entries of
    the test definition assemble() writes that the grader reads."""
    t = {"id": tid, "verify_type": b["verify_type"]}
    if b["verify_type"] == "python":
        t["lang"] = "python"
    t.update(b["data"])
    t["budget_tokens"] = H.BUDGET_TOKENS
    return json.loads(as_written(t))


def answer_passes(tid, b, text):
    """True when the answer `text` - a reference answer as its file holds it - passes the hidden
    cases of the task instance `b`, graded like a finished generation of a model by this suite's
    checker (checker.grade_one, and through it bench/grader.py). The checker is imported here and
    not at the head of the file: the public set is built without it."""
    import checker                                  # noqa: E402  (this folder's; bench/grader.py behind it)
    try:
        ok, _ = checker.grade_one(graded_test(b, tid), as_answer(b["verify_type"], text))
    except checker.BenchModulesMissing as e:
        raise SystemExit("a set of another seed than the public one is not built without the benchmark's grader: "
                         "the generator runs the reference answer of the public instance against every task it "
                         "draws (gen.draw_task). %s" % e)
    return bool(ok)


_CONTROL = set()               # task ids whose public reference has passed the public instance in this process


def public_answer_passes(tid, b, public):
    """True when the reference answer of the public instance of task `tid` passes the hidden cases
    of the instance `b` - the fourth condition of draw_task: such an instance is drawn again.

    `public` is the public instance (public_instance: its "ref" and "verify_type" are used). The
    control comes first, once per task and process: the same answer, graded the same way against
    the PUBLIC instance, has to pass. Where it does not, the grading does not work on this
    machine - no sandbox, a broken interpreter - and "the public answer fails this instance"
    would be true of every instance and say nothing; the build stops instead (SystemExit)."""
    if tid not in _CONTROL:
        if not answer_passes(tid, public, public["ref"]):
            raise SystemExit(
                "%s: the reference answer of the public instance does not pass the PUBLIC instance when the generator "
                "grades it (checker.grade_one). The grading does not work here, so that the same answer fails an instance "
                "of another seed would mean nothing: no set of another seed is built. Run selftest.py --set public." % tid)
        _CONTROL.add(tid)
    return answer_passes(tid, b, public["ref"])


def draw_task(build_fn, seed, tid, public=None, passes=None):
    """-> (the task instance of `seed`, what the draw took), the second a dict:
         "redraws"              how many re-draws the instance took (0: the first draw stands)
         "first_prompt_public"  the FIRST draw worded the prompt exactly as the public instance does
         "first_cases_public"   the FIRST draw built exactly the hidden cases of the public instance
         "first_answer_public"  the FIRST draw asked for the answer of the public instance (same_answer)
         "first_passed_by_public"  the FIRST draw met those three conditions and was passed by the
                                reference answer of the public instance all the same (`passes`)
         "prompt_public"        the instance that is returned words its prompt as the public one
                                does (possible only for a family in SAME_PROMPT_EXCEPTIONS)
         "answer_public"        the instance that is returned asks for the answer of the public
                                one (possible only for a family in SAME_ANSWER_EXCEPTIONS)

    The guarantee of this generator, for every seed other than the public one: the prompt of the
    instance is not word for word the prompt of the public instance, its hidden cases (the
    entries of `data` named in VERIFY_KEYS) are not those of the public instance - each compared
    as a tests file holds it (as_written) -, it does not ask for the answer of the public
    instance (same_answer: the drawn rules, `_rules`, and the reference text), and the reference
    answer of the public instance does not pass it. `build_fn(rng)` is the task module's build;
    `public` its public instance where the caller has built it already; `passes(b, public)` says
    whether the public reference answer passes the instance `b` - build() hands in
    public_answer_passes, which runs it; without it (None) the fourth condition is not asked, and
    only a caller that builds no set leaves it out. The task is drawn from task_rng(seed, tid,
    0), then 1, 2, ... until the four conditions hold - the same draws on every run. The fourth
    is asked only of a draw that meets the other three: it runs code, they compare texts. A
    family named in SAME_PROMPT_EXCEPTIONS is not held to the first condition, a family named in
    SAME_ANSWER_EXCEPTIONS not to the third and the fourth (the public answer passes it by its
    rules); nothing exempts a family from the second. When MAX_REDRAWS re-draws were not enough
    the build stops (SystemExit) with a message that names the task and what stayed the same; so
    it does, for every seed, when the module names no rules (need_rules). No message holds the
    seed."""
    if seed == SEED_PUBLIC:
        b = build_fn(task_rng(seed, tid))
        need_rules(b, tid)
        return b, {"redraws": 0, "first_prompt_public": False, "first_cases_public": False,
                   "first_answer_public": False, "first_passed_by_public": False,
                   "prompt_public": False, "answer_public": False}
    if public is None:
        public = build_fn(task_rng(SEED_PUBLIC, tid))
    need_rules(public, tid)
    public_prompt, public_cases = as_written(public["prompt"]), as_written(hidden_cases(public["data"]))
    prompt_exempt, answer_exempt = tid in SAME_PROMPT_EXCEPTIONS, tid in SAME_ANSWER_EXCEPTIONS
    first = None
    for attempt in range(MAX_REDRAWS + 1):
        b = build_fn(task_rng(seed, tid, attempt))
        need_rules(b, tid)
        same_prompt = as_written(b["prompt"]) == public_prompt
        same_cases = as_written(hidden_cases(b["data"])) == public_cases
        answer = same_answer(b, public)
        apart = not same_cases and (prompt_exempt or not same_prompt) and (answer_exempt or not answer)
        passed = bool(apart and passes is not None and not answer_exempt and passes(b, public))
        if first is None:
            first = {"first_prompt_public": same_prompt, "first_cases_public": same_cases, "first_answer_public": answer,
                     "first_passed_by_public": passed}
        if apart and not passed:
            return b, dict(first, redraws=attempt, prompt_public=same_prompt, answer_public=answer)
    if passed:
        raise SystemExit(
            "%s: every re-draw of this task (gen.MAX_REDRAWS) ends in an instance that the reference answer of the "
            "public set passes, although its prompt, its hidden cases, its rules and its reference text are not the "
            "public ones. Either the module leaves a seeded choice that changes the answer out of `_rules`, or its "
            "hidden cases do not tell two sets of rules apart: add the missing rule, or a hidden case for every "
            "rule the seed can draw, in tasks/%s.py." % (tid, tid))
    if same_prompt and not prompt_exempt:
        raise SystemExit(
            "%s: every draw and re-draw of this task (gen.MAX_REDRAWS) words its prompt exactly as the public set does. "
            "The prompt of this task family does not depend on the seed, or hardly: whoever has the public set has read "
            "the task. Make the prompt depend on the seed in tasks/%s.py. A family is left out of this guarantee only by "
            "naming it in gen.SAME_PROMPT_EXCEPTIONS, with its reason in README.md." % (tid, tid))
    if same_cases:
        raise SystemExit(
            "%s: every draw and re-draw of this task (gen.MAX_REDRAWS) builds exactly the hidden cases of the public set. "
            "The hidden cases of this task family do not depend on the seed: an answer could be fitted to the public ones. "
            "Make them depend on the seed in tasks/%s.py." % (tid, tid))
    raise SystemExit(
        "%s: every draw and re-draw of this task (gen.MAX_REDRAWS) asks for the answer the public set asks for: the "
        "task module drew the rules of the public set (`_rules`), or its reference answer is the reference answer of "
        "the public set. What a correct answer has to do does not depend on the seed in this task family, or hardly: "
        "whoever has the public set has read an answer that passes. Make the rules of the task depend on the seed in "
        "tasks/%s.py. A family is left out of this guarantee only by naming it in gen.SAME_ANSWER_EXCEPTIONS, with its "
        "reason in README.md." % (tid, tid))


_PUBLIC = {}                   # task id -> the public instance of the task, built once per process


def public_instance(tid):
    """{"prompt", "data", "ref", "_rules", "verify_type"} of the public instance of task `tid`
    ("_rules": the drawn rules, None where the task module names none), built in memory from
    SEED_PUBLIC: not read from tests_public.json and ref_public/, which may be absent or stale."""
    if tid not in _PUBLIC:
        b = importlib.import_module("tasks." + tid).build(task_rng(SEED_PUBLIC, tid))
        _PUBLIC[tid] = {"prompt": b["prompt"], "data": b["data"], "ref": b["ref"], "_rules": b.get("_rules"),
                        "verify_type": b.get("verify_type")}
    return _PUBLIC[tid]


def build(seed, only=None):
    """The task instances of `seed`, in suite order. Each carries "_draw", what draw_task says of
    it; assemble() does not write that entry. For every seed but the public one the reference
    answer of the public instance is run against each drawn instance (public_answer_passes)."""
    built = []
    for tid in ORDER:
        if only and not tid.startswith(only):
            continue
        mod = importlib.import_module("tasks." + tid)
        if seed == SEED_PUBLIC:
            b, drawn = draw_task(mod.build, seed, tid)
        else:
            b, drawn = draw_task(mod.build, seed, tid, public_instance(tid),
                                 passes=lambda b, public, tid=tid: public_answer_passes(tid, b, public))
        b["id"] = tid
        b["_draw"] = drawn
        built.append(b)
    return built


def redraw_note(built):
    """One line about a set of another seed than the public one: how many tasks were re-drawn so
    that neither their prompt nor their hidden cases nor their rules (the answer they ask for)
    are those of the public set and the public reference answer does not pass them, how many
    would have been the public ones or passed by the public answer without the re-draws, and
    which task families are exempt from the prompt part or from the answer part of the
    guarantee. Task ids and counts; nothing of the seed."""
    again = [b for b in built if b["_draw"]["redraws"]]
    said = "re-drawn: %d of %d task(s)" % (len(again), len(built))
    if again:
        said += " (%s)" % ", ".join("%s x%d" % (b["id"], b["_draw"]["redraws"]) for b in again)
    said += ("; without the re-draws %d prompt(s) would be word for word the public one, %d task(s) would have the "
             "hidden cases of the public set, %d task(s) would have the rules or the reference answer of the public set, "
             "%d task(s) with other rules would be passed by the reference answer of the public set"
             % (sum(1 for b in again if b["_draw"]["first_prompt_public"] and not b["_draw"]["prompt_public"]),
                sum(1 for b in again if b["_draw"]["first_cases_public"]),
                sum(1 for b in again if b["_draw"]["first_answer_public"] and not b["_draw"]["answer_public"]),
                sum(1 for b in again if b["_draw"].get("first_passed_by_public"))))
    for part, constant, key, kept in (("prompt", "SAME_PROMPT_EXCEPTIONS", "prompt_public", "worded as in the public set"),
                                      ("answer", "SAME_ANSWER_EXCEPTIONS", "answer_public",
                                       "with the rules or the reference answer of the public set")):
        exempt = [b for b in built if b["id"] in globals()[constant]]
        if exempt:
            said += ("; exempt from the %s part (gen.%s): %d task(s) (%s), %d of them %s"
                     % (part, constant, len(exempt), ", ".join(b["id"] for b in exempt),
                        sum(1 for b in exempt if b["_draw"][key]), kept))
        else:
            said += "; no task family is exempt from the %s part" % part
    return said


def assemble(built, seed, seed_name=None):
    """-> (the tests document, {relative path: text} of every generated file of the set)."""
    if seed_name is None:
        seed_name = "public" if seed == SEED_PUBLIC else "custom"
    ref_dir, wrong_dir, accept_dir = set_dirs(seed_name)
    need = max(est_prompt_tokens(b["prompt"]) for b in built) + H.BUDGET_TOKENS + 512
    num_ctx = int(math.ceil(need / 4096.0)) * 4096      # one context size for the whole suite
    if num_ctx > MAX_NUM_CTX:
        raise SystemExit("prompt + budget needs %d tokens of context, above %d" % (num_ctx, MAX_NUM_CTX))
    tests, files, manifest, accepted = [], {}, {}, {}
    for b in built:
        tid, vt = b["id"], b["verify_type"]
        assert b["category"] in CATEGORIES, (tid, b["category"])
        assert b["group"] in GROUPS, (tid, b["group"])
        assert 1 <= b["difficulty"] <= 5, tid
        ext = EXT[vt]
        ref_path = "%s/%s.%s" % (ref_dir, tid, ext)
        files[ref_path] = b["ref"]
        t = {"id": tid, "title": b["title"], "group": b["group"], "category": b["category"],
             "difficulty": b["difficulty"], "measures": b["measures"], "prompt": b["prompt"],
             "verify_type": vt}
        if vt == "python":
            t["lang"] = "python"
        t.update(b["data"])
        t["budget_tokens"] = H.BUDGET_TOKENS
        t["num_ctx"] = num_ctx
        t["prompt_tokens_est"] = est_prompt_tokens(b["prompt"])
        t["ref"] = ref_path
        tests.append(t)
        manifest[tid] = []
        for w in b["wrong"]:
            wpath = "%s/%s__%s.%s" % (wrong_dir, tid, w["label"], ext)
            files[wpath] = w["text"]
            manifest[tid].append({"file": wpath, "label": w["label"], "mistake": w["why"],
                                  "expect": w.get("expect", "")})
        if len(b["wrong"]) < 2:
            raise SystemExit("%s: fewer than two wrong answers" % tid)
        for a in b.get("accept", ()):            # other CORRECT answers: they must pass (selftest.py)
            apath = "%s/%s__%s.%s" % (accept_dir, tid, a["label"], ext)
            files[apath] = a["text"]
            accepted.setdefault(tid, []).append({"file": apath, "label": a["label"], "what": a["why"]})
    # what a file may say about the seed: the number of the public (or a custom) set; for the live
    # set the word "live" and the fingerprint of its content - never the number
    ident = instance_id(tests)
    doc = {"suite": "coding", "benchmark": BENCHMARK, "seed": ("live-" + ident) if seed_name == "live" else seed,
           "set": seed_name, "instance_set": ident, "generator": "gen.py",
           "budget_tokens": H.BUDGET_TOKENS, "num_ctx": num_ctx, "samples_per_cell": 3,
           "tests": tests}
    files["%s/manifest.json" % wrong_dir] = json.dumps(manifest, indent=1) + "\n"
    files["%s/manifest.json" % accept_dir] = json.dumps(accepted, indent=1) + "\n"
    return doc, files


def write(doc, files, outdir, partial):
    """Write one instance set; returns the path of its tests file."""
    if is_suite_folder(outdir) and (doc["set"] == "custom" or partial):   # main() refuses this first; never write it anyway
        raise SystemExit("not written: %s is the suite folder; a set of another seed, or a part of a set, would "
                         "replace a set that lives there" % outdir)
    for sub in set_dirs(doc["set"]):
        d = os.path.join(outdir, sub)
        os.makedirs(d, exist_ok=True)
        if not partial:                      # a full rebuild owns these directories
            for name in os.listdir(d):
                os.remove(os.path.join(d, name))
    for rel, text in files.items():
        with open(os.path.join(outdir, rel.replace("/", os.sep)), "w", encoding="utf-8", newline="\n") as f:
            f.write(text if text.endswith("\n") else text + "\n")
    path = os.path.join(outdir, SET_FILES[doc["set"]][0])
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, indent=1, ensure_ascii=True)
        f.write("\n")
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, default=None,
                    help="another seed than the public one (%d); needs --outdir" % SEED_PUBLIC)
    ap.add_argument("--public", action="store_true",
                    help="the PUBLIC set (seed %d): tests_public.json and the three *_public directories - the default"
                         % SEED_PUBLIC)
    ap.add_argument("--live", action="store_true",
                    help="the LIVE set: seed read from the live seed file; written to tests.json, ref/, wrong/, accept/")
    ap.add_argument("--live-seed-file", default=SEED_LIVE_FILE, help="default: %s" % SEED_LIVE_FILE)
    ap.add_argument("--outdir", default=HERE)
    ap.add_argument("--only", default=None, help="id prefix (development); needs --outdir, never a release build")
    a = ap.parse_args(argv)
    if a.live and a.seed is not None:
        raise SystemExit("--live reads its seed from the live seed file; do not give --seed with it")
    if a.public and (a.live or a.seed not in (None, SEED_PUBLIC)):
        raise SystemExit("--public is the set of seed %d; do not combine it with --live or another --seed" % SEED_PUBLIC)
    in_suite_folder = is_suite_folder(a.outdir)
    if a.live:
        seed, name = read_live_seed(a.live_seed_file), "live"
        if seed == SEED_PUBLIC:
            raise SystemExit("the live seed file %s holds the public seed %d: the live set would be the public "
                             "one. Put another integer into it." % (a.live_seed_file, SEED_PUBLIC))
        if in_suite_folder and not same_path(a.live_seed_file, SEED_LIVE_FILE):
            raise SystemExit("the live set in the suite folder is the set of %s. A set of another seed file goes "
                             "somewhere else: add --outdir DIR." % SEED_LIVE_FILE)
    elif a.seed is None or a.seed == SEED_PUBLIC:
        seed, name = SEED_PUBLIC, "public"
    else:
        seed, name = a.seed, "custom"
    if in_suite_folder and name == "custom":
        raise SystemExit("the suite folder holds two instance sets: the public one (no flag) and the live one "
                         "(--live). A set of another seed goes somewhere else: add --outdir DIR.")
    if in_suite_folder and a.only:
        raise SystemExit("--only builds a part of a set: add --outdir DIR, the sets in the suite folder stay whole")
    try:
        built = build(seed, a.only)
        if not built:
            raise SystemExit("no task matches --only %s" % a.only)
        doc, files = assemble(built, seed, name)
    except (SystemExit, Exception) as e:
        if name != "live":
            raise
        # nothing a failed live build says may carry the seed
        raise SystemExit("live build failed (%s): %s" % (type(e).__name__, str(e).replace(str(seed), "<live seed>")))
    os.makedirs(a.outdir, exist_ok=True)
    path = write(doc, files, a.outdir, partial=bool(a.only))
    print("%s set (seed %s): %d tests, num_ctx %d, %s %.0f KB -> %s"
          % (name, doc["seed"], len(doc["tests"]), doc["num_ctx"], os.path.basename(path),
             os.path.getsize(path) / 1024.0, a.outdir))
    if name != "public":
        print(redraw_note(built))


if __name__ == "__main__":
    main()
