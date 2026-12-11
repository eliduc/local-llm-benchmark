#!/usr/bin/env python3
"""Seeded generator of the agentic suite.

Every task is a mini repository INSTANTIATED from a seed - package and identifier names,
constants and tables, rules of its specification (a rounding direction, an order of fields, a
tie rule, a threshold), which defect is planted and where, the visible examples and every
hidden case.  Nothing is fetched and no public problem set is used.

Two instance sets are kept next to this file (third external review, question 13):

    python gen.py --public     # tests_public.json + ref_public/   seed 20261205, for anyone to read and run
    python gen.py --live       # tests.json + ref/                 seed read from bench/v2/seed_live.txt

The PUBLIC set shows the method: tasks, oracles and checker can be inspected and a model can be
run on it.  The LIVE set is what a published table is run on.  Its seed is one integer in
bench/v2/seed_live.txt, shared by the five v2 suites: --live creates that file with a fresh
random integer if it does not exist, reads it if it does, never overwrites it and never prints
or stores the number - tests.json and the rows produced from it say "live-<12 hex digits>"
where the public set says its seed: the word, and a fingerprint of the CONTENT of the set
(set_fingerprint: a hash of its tests, not of the seed), so that rows of two live seasons can
be told apart.  Both sets also carry the fingerprint by itself, as "instance_set" in the header
of the tests file.  (In a ROW of this suite meta.instance_set is something else and older: the
word "live" / "public" / "custom"; the seed entry is meta.seed and meta.tests_seed.)
The seed file, tests.json and ref/ (which holds the answers) stay unpublished until the season
is rotated.  Then only the old tests.json and the rows are published: the old seed, which
rebuilds every reference answer, and ref/ are NOT published until the generators take a list
of the seeds of former seasons.  The five narrow task families (ag06 among them) were widened to
at least 12 sets of rules on 2026-12-09; that list is not built yet.  Once it is, everything is
published, the seed included, so that anyone
can rebuild the old live set and compare it with the instance fingerprints in the rows
(meta.instance).  A new seed file is made by moving the old one out of the benchmark folder
and running --live (bench/v2/README.md, "Rotating the season", is the procedure).

Any other set, for experiments:

    python gen.py --seed 7 --out-dir D:/tmp/s7      # tests.json + ref/ under that directory
    python gen.py --public --materialize D:/tmp/repos   # also write the repositories out for reading

While generating, the reference solution of each task is run through the hidden battery
(this fixes the number of checks, `hidden.expect_total`) and the untouched repository is
checked to FAIL it; selftest.py repeats this and much more.

WHAT A SEED OTHER THAN THE PUBLIC ONE GUARANTEES (fourth external review, 3.1).  The public
set, with its reference answers, is open.  For every other seed the generator therefore builds
the public instance of each task in memory and draws the task again - from the same seed, with
a counter in the stream's name, so the result is still a function of the seed alone - until
  (1) the opening message (`prompt`) is not, word for word, the one of the public instance, and
  (2) the reference answer is not the public one with the seeded names exchanged (answer_key), and
  (3) no single FILE of the reference answer is the public file of the same place with the names
      exchanged (public_files_in) - an answer of two files must not be half the public answer.
      Since 2026-12-09: the external auditor compared the public answers with the live ones by
      hash and found one of the two files of ag05 and of ag06 the same in both.  A file that has
      one text for every seed cannot differ; such files are listed in ONE_TEXT_FILES.
A task for which that cannot be reached in MAX_REDRAWS draws stops the generator, unless its id
is in PROMPT_MAY_EQUAL_PUBLIC (which lifts (1) only, and is empty).  With verification on, the
public reference answer, its names exchanged for the instance's, is then run against the
instance's hidden battery and must FAIL: an instance on which it passes is not written.
`--live` refuses a seed file that holds the public seed.

WHAT IT DOES NOT GUARANTEE.  All of the above compares an instance with the PUBLIC one.  Two
seeds other than the public one can draw the same rules for a task, and then the reference
answer of one, with the names exchanged, passes the hidden battery of the other
(`selftest.py --seed-table` counts such pairs among 24 fixed seeds).  The generator knows no
seed but the public one and its own: the instances of a former live seed that has been
published are not excluded from a later one.
"""
import argparse
import hashlib
import json
import os
import random
import secrets
import shutil
import sys

sys.dont_write_bytecode = True      # no __pycache__, here or next to bench/scoring.py
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import harness                                                     # noqa: E402
from taskdefs import TASK_MODULES                                  # noqa: E402
from taskdefs import common                                        # noqa: E402

PUBLIC_SEED = 20261205
DEFAULT_SEED = PUBLIC_SEED          # the name this constant had while there was one set
MAX_REDRAWS = 40                    # draws of one task beyond the first, before the generator gives up
# Task ids whose opening message MAY read as in the public set (a family with one wording could
# not be generated otherwise).  Empty: every family's opening message carries a seeded name.
PROMPT_MAY_EQUAL_PUBLIC = ()
# Files of a reference answer that have ONE text for every seed, apart from the seeded names:
# {task id: paths as answer_key writes them}.  The third condition of instantiate() cannot hold
# for such a file, so it is not asked of it.  selftest.py checks that this list is exact (a
# listed file has one text over every seed it tries, and no other file of any answer has) and
# that it names no file of ag05 or ag06.  The one entry: the registry of ag04 with the new format
# wired in, which reads the same but for the format's name.
ONE_TEXT_FILES = {"ag04_new_format": ("<name 0>/formats/__init__.py",)}
SUITE = "agentic"
SEED_LIVE_FILE = os.path.abspath(os.path.join(HERE, "..", "seed_live.txt"))
LIVE = "live"                       # what stands in for the live seed wherever a seed is written or printed:
                                    # the word, followed in a tests file by "-" and the set's fingerprint


def set_fingerprint(tests):
    """12 hex digits that name an instance set by its content - every test definition as the
    tests file holds it: prompts, repositories, hidden batteries, limits.  The same formula as in
    the other four suites (sha256 over the tests as compact JSON with sorted keys);
    bench/v2/selftest_aggregate_v2.py recomputes it for all five.  Not to be confused with
    harness.instance_id(test), the fingerprint of ONE task that every row carries."""
    blob = json.dumps(tests, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("ascii")).hexdigest()[:12]

# What the generator executes is its own: reference solutions and untouched repositories. No
# model output passes through here, so no container is needed for it - said in so many words.
TRUSTED = harness.Isolation("none", accepted_by="gen.py: executes only the generator's own reference solutions "
                                                "and untouched repositories, no model output")


class SeedFileError(Exception):
    """bench/v2/seed_live.txt is missing or does not hold one integer."""


def live_seed(create=True):
    """The live seed.  With create=True a missing file is created (atomically: of several
    generators started together only one writes it) with a fresh random integer; an existing
    file is only ever read.  The number is returned to the caller and goes nowhere else."""
    if create:
        try:
            fd = os.open(SEED_LIVE_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL)
        except FileExistsError:
            pass
        else:
            with os.fdopen(fd, "w", encoding="ascii", newline="\n") as f:
                f.write("%d\n" % (10 ** 17 + secrets.randbelow(9 * 10 ** 17)))
    try:
        with open(SEED_LIVE_FILE, encoding="utf-8-sig") as f:
            lines = [ln.strip() for ln in f.read().splitlines()]
    except OSError:
        raise SeedFileError("%s is not there (python gen.py --live creates it)" % SEED_LIVE_FILE)
    words = [ln for ln in lines if ln and not ln.startswith("#")]
    try:
        if len(words) != 1:
            raise ValueError
        return int(words[0])
    except ValueError:
        # the content is not shown: it may be the seed with something around it
        raise SeedFileError("%s does not hold exactly one integer" % SEED_LIVE_FILE)


def answer_key(spec):
    """The reference answer of an instance apart from its seeded names: the files it writes into
    the package (the visible tests it may also correct are left out), names replaced by
    placeholders.  Two instances with the same key have the same answer but for the names."""
    files = {path: text for path, text in spec["solution"].items() if not path.startswith("tests/")}
    marks = ["<name %d>" % i for i in range(len(spec["names"]))]
    return tuple(sorted(common.retarget(files, spec["names"], marks).items()))


def public_instance(mod):
    """The task as the public set holds it (built in memory; nothing is run)."""
    return mod.build(random.Random("%d/%s" % (PUBLIC_SEED, mod.ID)))


def public_files_in(spec, public, task_id=None):
    """The files of the reference answer of `spec` that are files of the public instance's
    reference answer: the same place and the same text once the seeded names of each instance
    are replaced by placeholders.  Paths as answer_key writes them, sorted.  The files that
    ONE_TEXT_FILES lists for the task are left out: they have one text for every seed."""
    there = dict(answer_key(public))
    one_text = ONE_TEXT_FILES.get(task_id or spec.get("id"), ())
    return sorted(path for path, text in answer_key(spec) if there.get(path) == text and path not in one_text)


def instantiate(mod, seed, public=None, exceptions=PROMPT_MAY_EQUAL_PUBLIC, max_redraws=MAX_REDRAWS):
    """-> (task spec, number of extra draws, the public instance or None).

    The public seed gives the first draw.  Any other seed gives the first of its draws whose
    opening message differs from the public instance's, whose reference answer is not the
    public one with the names exchanged, and of whose reference answer no single file is the
    public file of the same place with the names exchanged; draw k > 0 comes from the stream
    "<seed>/<id>/redraw-k".  SystemExit when no draw qualifies - the message does not show the seed."""
    first = random.Random("%d/%s" % (seed, mod.ID))        # one independent stream per task
    if seed == PUBLIC_SEED:
        return mod.build(first), 0, None
    public = public or public_instance(mod)
    public_prompt, public_key = common.make_prompt(public["statement"]), answer_key(public)
    why = ""
    for k in range(max_redraws + 1):
        spec = mod.build(first if k == 0 else random.Random("%d/%s/redraw-%d" % (seed, mod.ID, k)))
        same_prompt = common.make_prompt(spec["statement"]) == public_prompt
        if same_prompt and mod.ID not in exceptions:
            why = "its opening message is word for word the one of the public instance"
        elif answer_key(spec) == public_key:
            why = "its reference answer is the one of the public instance with the names exchanged"
        elif public_files_in(spec, public, mod.ID):
            why = ("a file of its reference answer is the file of the public instance's answer with the names "
                   "exchanged (%s)" % ", ".join(public_files_in(spec, public, mod.ID)))
        else:
            return spec, k, public
    raise SystemExit("%s: no instance was generated - after %d draws for this seed %s. A family whose opening message "
                     "has one wording can only be generated if its id is in gen.PROMPT_MAY_EQUAL_PUBLIC."
                     % (mod.ID, max_redraws + 1, why))


REDRAWN = {}        # task id -> extra draws of the last build_suite() call (for the note gen.py prints)


def build_suite(seed, verify=True, only=None, kind="custom"):
    """-> (tests document, ref index, {task_id: task spec}).  `only`: task-id prefixes.
    kind: "public", "live" or "custom" - recorded as the document's "set"; for "live" the
    document carries "live-<fingerprint of its content>" in place of the seed."""
    tests, index, specs = [], {}, {}
    REDRAWN.clear()
    for mod in TASK_MODULES:
        if only and not any(mod.ID.startswith(p) for p in only):
            continue
        spec, redraws, public = instantiate(mod, seed)
        if redraws:
            REDRAWN[spec["id"]] = redraws
        hidden_files = {common.HIDDEN_DIR + "/run_acceptance.py": common.ACCEPTANCE_RUNNER}
        for name, src in spec["hidden_tests"].items():
            hidden_files[common.HIDDEN_DIR + "/" + name] = src
        n_files = len(spec["files"])
        if not 5 <= n_files <= 15:
            raise SystemExit("%s: %d files, the contract is 5-15" % (spec["id"], n_files))
        test = {
            "id": spec["id"], "title": spec["title"], "category": spec["category"],
            "difficulty": spec["difficulty"],
            "prompt": common.make_prompt(spec["statement"]),
            "verify_type": "agentic_hidden_tests",
            "files": spec["files"],
            "visible_cmd": common.VISIBLE_CMD, "visible_timeout_s": 20,
            "hidden": {"files": hidden_files, "cmd": common.HIDDEN_CMD,
                       "timeout_s": spec.get("hidden_timeout_s", common.HIDDEN_TIMEOUT_S),
                       "cpu_limit_s": spec.get("hidden_cpu_s", common.HIDDEN_CPU_S),
                       "expect_total": None},
            "max_tool_calls": common.MAX_TOOL_CALLS,
            "budget_tokens": common.BUDGET_TOKENS, "num_ctx": common.NUM_CTX,
            "params": spec["params"],
        }
        if verify:
            ref = harness.run_hidden(test, spec["solution"], isolation=TRUSTED)
            if not ref["passed"]:
                raise SystemExit("%s: the reference solution fails its own battery: %s | %s"
                                 % (spec["id"], ref["reason"], ref["detail"]))
            test["hidden"]["expect_total"] = ref["total"]
            base = harness.run_hidden(test, {}, isolation=TRUSTED)
            if base["passed"]:
                raise SystemExit("%s: the untouched repository passes the hidden battery" % spec["id"])
            if public is not None:
                moved = common.retarget(public["solution"], public["names"], spec["names"])
                if harness.run_hidden(test, moved, isolation=TRUSTED)["passed"]:
                    raise SystemExit("%s: the reference answer of the public instance, with its names exchanged for "
                                     "this instance's, passes the hidden battery of this instance" % spec["id"])
        tests.append(test)
        specs[spec["id"]] = spec
        index[spec["id"]] = {
            "title": spec["title"], "difficulty": spec["difficulty"], "category": spec["category"],
            "measures": spec["measures"], "params": spec["params"],
            # the seeded names an answer is written with (the package; for ag04 also the format)
            "names": list(spec["names"]),
            "solution": {"files": sorted(spec["solution"]), "note": spec["solution_note"]},
            "alt": {k: {"files": sorted(v["files"]), "note": v["note"]}
                    for k, v in spec.get("alt_solutions", {}).items()},
            # visible: "green" = the wrong answer makes every visible test pass (and still fails);
            # slow = costly to reject (it burns CPU up to the battery's limit): skipped by the quick
            # selftest; stopped_by "time" = it must be the time limit that rejects it;
            # fails_in = hidden checks that must be among the failed ones; fails_exactly = and no
            # others, and not by the time limit (the answer passes everything but those checks)
            "wrong": {k: {"files": sorted(v["files"]), "why": v["why"], "visible": v.get("visible"),
                          "slow": bool(v.get("slow")), "stopped_by": v.get("stopped_by"),
                          "fails_in": sorted(v.get("fails_in", [])), "fails_exactly": bool(v.get("fails_exactly"))}
                      for k, v in spec["wrong"].items()},
            "visible_failing_before": spec["visible_failing_before"],
            "visible_failing_after": spec["visible_failing_after"],
            "hidden_checks": test["hidden"]["expect_total"],
        }
    # "benchmark" names the generation of task sets ("Benchmark v2.0"); the version of the
    # scoring rules is bench/scoring.py PROTOCOL_VERSION and is not stored in a task file
    ident = set_fingerprint(tests)
    shown = "%s-%s" % (LIVE, ident) if kind == LIVE else seed
    doc = {"suite": SUITE, "benchmark": harness.BENCHMARK, "set": kind, "seed": shown, "instance_set": ident,
           "generator": "gen.py", "tests": tests}
    return doc, {"suite": SUITE, "set": kind, "seed": shown, "tasks": index}, specs


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def write_suite(out_dir, doc, index, specs, tests_name=harness.LIVE_TESTS, ref_name=harness.LIVE_REF):
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, tests_name), "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    ref = os.path.join(out_dir, ref_name)
    for tid, spec in specs.items():
        shutil.rmtree(os.path.join(ref, tid), ignore_errors=True)     # no stale answers of an old seed
        for rel, text in spec["solution"].items():
            _write(os.path.join(ref, tid, "solution", *rel.split("/")), text)
        for name, alt in spec.get("alt_solutions", {}).items():
            for rel, text in alt["files"].items():
                _write(os.path.join(ref, tid, "alt", name, *rel.split("/")), text)
        for name, w in spec["wrong"].items():
            os.makedirs(os.path.join(ref, tid, "wrong", name), exist_ok=True)
            for rel, text in w["files"].items():
                _write(os.path.join(ref, tid, "wrong", name, *rel.split("/")), text)
    with open(os.path.join(ref, "index.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(index, f, ensure_ascii=False, indent=1)
        f.write("\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate an instance set of the agentic suite")
    which = ap.add_mutually_exclusive_group(required=True)
    which.add_argument("--public", action="store_true",
                       help="the public demonstration set (seed %d): tests_public.json and ref_public/" % PUBLIC_SEED)
    which.add_argument("--live", action="store_true",
                       help="the live set: tests.json and ref/, from the seed in %s (created if missing, never "
                            "overwritten, never shown)" % SEED_LIVE_FILE)
    which.add_argument("--seed", type=int, default=None,
                       help="any other seed, for experiments; needs --out-dir (tests.json and ref/ are written there)")
    ap.add_argument("--out-dir", "--outdir", dest="out_dir", default=None,
                    help="where the set is written (default for --public / --live: next to this file); "
                         "--outdir is the same option, the spelling of the coding suite")
    ap.add_argument("--no-verify", action="store_true",
                    help="skip running the reference solutions (expect_total stays unset)")
    ap.add_argument("--materialize", metavar="DIR",
                    help="also write every task repository under DIR/<task id>/ for reading")
    a = ap.parse_args(argv)
    out_dir = os.path.abspath(a.out_dir) if a.out_dir else HERE
    if a.seed is not None:
        if os.path.normcase(out_dir) == os.path.normcase(HERE):
            raise SystemExit("--seed writes tests.json and ref/, which next to gen.py are the LIVE set: give --out-dir "
                             "with another directory. (The live set is made with --live, the public one with --public.)")
        kind, seed, names = "custom", a.seed, (harness.LIVE_TESTS, harness.LIVE_REF)
    elif a.public:
        kind, seed, names = "public", PUBLIC_SEED, (harness.PUBLIC_TESTS, harness.PUBLIC_REF)
    else:
        try:
            kind, seed, names = LIVE, live_seed(create=True), (harness.LIVE_TESTS, harness.LIVE_REF)
        except SeedFileError as e:
            raise SystemExit("no live set was written: %s" % e)
        if seed == PUBLIC_SEED:
            # what a live seed guarantees is said of every seed OTHER than the public one; the public
            # seed is open, so the message may name it (a seed file written by hand is the one way here)
            raise SystemExit("no live set was written: %s holds the seed of the public set (%d), whose tasks and "
                             "answers are open - a live set needs another seed" % (SEED_LIVE_FILE, PUBLIC_SEED))
    doc, index, specs = build_suite(seed, verify=not a.no_verify, kind=kind)
    write_suite(out_dir, doc, index, specs, *names)
    if a.materialize:
        for t in doc["tests"]:
            for rel, text in t["files"].items():
                _write(os.path.join(a.materialize, t["id"], *rel.split("/")), text)
    print("set %s, seed %s -> %s (answers in %s)" % (
        kind, "not shown (it is in %s)" % SEED_LIVE_FILE if kind == LIVE else seed,
        os.path.join(out_dir, names[0]), os.path.join(out_dir, names[1])))
    for t in doc["tests"]:
        e = index["tasks"][t["id"]]
        # the names of the wrong answers tell which defect was planted: counted, not listed, for the live set
        print("  %-24s d%d  %2d files  %2d hidden checks  wrong answers: %s" % (
            t["id"], t["difficulty"], len(t["files"]), t["hidden"]["expect_total"] or 0,
            "%d" % len(e["wrong"]) if kind == LIVE else ", ".join(e["wrong"])))
    if kind != "public":
        print("  NOTE: %d of the %d tasks were drawn again, because the first draw had the opening message, the "
              "reference answer or one file of the reference answer of the public instance" % (len(REDRAWN), len(doc["tests"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
