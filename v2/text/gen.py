# -*- coding: utf-8 -*-
"""Seeded generator of the TEXT suite of Benchmark v2.0.

    python gen.py --public            rebuild tests_public.json and ref_public/ (the public demonstration seed)
    python gen.py --live              rebuild tests.json and ref/ from the live seed in ../seed_live.txt
    python gen.py --seed N --out DIR  write DIR/tests.json and DIR/ref/ for any other seed
    python gen.py ... --check         build in memory and report, write nothing
    python gen.py ... --tok60 56000   shrink the two large long-context prompts (see below)
    python gen.py                     the same as --public

--out DIR always writes DIR/tests.json and DIR/ref/, whatever the seed; DIR must not be the suite
directory itself, where those two names are the live set.

TWO SEEDS. The generator, the checker and the public seed are open: anyone can rebuild
tests_public.json, read the tasks, the solvers and the reference answers, and run a model on them.
The table is measured on the LIVE instance set, tests.json, built from a seed that is kept in one file
outside the suite directory (bench/v2/seed_live.txt). When the season is rotated a new seed is drawn
and only the old tests.json and the rows are published: the old seed and the reference answers are
NOT published until the generators take a list of the seeds of former seasons. The five narrow
task families were widened to at least 12 sets of rules on 2026-12-09; that list is not built yet.
Once it is, everything is published, the seed included (bench/v2/README.md, "Rotating the
season", is the procedure).
The live seed is never printed and never written into a file this
generator produces: tests.json names its instance set by a hash of its content ("seed":
"live-<12 hex digits>"), which is what a runner copies into its rows. --live draws the seed if the
file does not exist yet and never overwrites it.

Every task is instantiated from the seed: names, codes, figures, documents, questions, hidden
expected values, reference answers and the list of plausible wrong answers. A leaked instance set
is replaced by running this with another seed; nothing else in the suite has to change.

Each task gets its own random stream derived from (seed, task function name), so changing one
generator never shifts the instances of the others.

WHAT THE LIVE SEED PROTECTS. For every seed but the public one, no task's prompt is the prompt of
that task in the public set - by construction, not by chance: build() makes the public instance of
every task in memory (with the same --tok30 / --tok60) and draws a task again (a further random
stream: seed, task function name, redraw-n) until its prompt differs. A task whose prompt has one
wording could never differ; build() then fails with PublicPromptError unless the task is named in
SAME_PROMPT_AS_PUBLIC_ALLOWED, which is empty. The live seed itself may not be the public seed.

Context sizing. Tokens are estimated as characters / 3.6 (the suite's nominal estimate) and, as a
second opinion, with est_tokens_hi, which is pessimistic for digit- and code-heavy text where
characters / 3.6 undercounts. num_ctx is the smallest of 24576 / 53248 / 81920 that holds the
larger estimate + the 16,000-token budget + the chat template. No tokenizer was available where
this was written; if a model's tokenizer turns a ~60k prompt into more than 65,600 tokens, lower
--tok60 and regenerate (the long documents are prose with few digits to make that unlikely).
"""
import argparse
import hashlib
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from genlib import conflict, extract, faith, longctx, multihop, rewrite, tables      # noqa: E402
from genlib.common import BUDGET, est_tokens, est_tokens_hi                           # noqa: E402

SUITE = "text"
BENCHMARK = "v2.0"                     # the name of the task sets - not the version of the scoring rules
PUBLIC_SEED = 20261205                 # the demonstration seed: tests_public.json, ref_public/
DEFAULT_SEED = PUBLIC_SEED
SEED_FILE = os.path.normpath(os.path.join(HERE, "..", "seed_live.txt"))
# where each kind of instance set lives inside the suite directory: (tests file, reference directory)
PLACES = {"live": ("tests.json", "ref"), "public": ("tests_public.json", "ref_public")}
MAX_CTX = 81920
CTX_STEPS = (24576, 53248, 81920)     # one context size per prompt class: short, ~30k, ~60k
TEMPLATE_OVERHEAD = 256               # chat-template tokens around the single user message
TOK30, TOK60 = 30000, 60000           # nominal sizes of the long-context prompts (characters / 3.6)
MODULES = (extract, faith, conflict, rewrite, tables, multihop, longctx)
CONTRACT_KEYS = ("id", "title", "category", "difficulty", "prompt", "verify_type", "budget_tokens", "num_ctx")


# Tasks whose prompt may be word for word the public set's prompt of the task. EMPTY: every task
# draws its prompt from the seed. A task is listed here only when its prompt has one wording for
# every seed, and only with a written reason in README.md ("What the live seed protects").
SAME_PROMPT_AS_PUBLIC_ALLOWED = ()
REDRAW_LIMIT = 20                      # further draws of one task before build() gives up
REDRAWN = {}                           # {task id: number of re-draws} of the last build() in this process


class SeedError(Exception):
    """The live seed cannot be read or cannot be used. The message never prints the content of the
    seed file (it may say that the seed is the public one, which is no secret)."""


class PublicPromptError(Exception):
    """The prompt of a task cannot be made to differ from the public set's prompt of that task."""


def live_seed(create=False):
    """The live seed, an integer. It is read from SEED_FILE; with create=True a fresh one is drawn
    when the file does not exist (exclusive create: a file that is there is never overwritten).
    The value is returned to the caller and goes nowhere else - not to stdout, not into a message."""
    if create and not os.path.exists(SEED_FILE):
        import secrets
        try:
            fd = os.open(SEED_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL)
        except FileExistsError:
            pass                                         # someone else drew it in the meantime: use theirs
        else:
            with os.fdopen(fd, "w", encoding="ascii", newline="\n") as f:
                f.write("%d\n" % (10 ** 14 + secrets.randbelow(9 * 10 ** 14)))
            sys.stderr.write("gen.py: %s did not exist - a fresh live seed was drawn (its value is not shown)\n" % SEED_FILE)
    try:
        with open(SEED_FILE, encoding="ascii") as f:
            text = f.read().strip()
    except (OSError, UnicodeError):
        raise SeedError("the live seed file %s cannot be read (python gen.py --live draws one)" % SEED_FILE)
    if not text.isdigit() or int(text) <= 0:
        raise SeedError("the live seed file %s does not hold one positive integer" % SEED_FILE)
    return int(text)


def instance_id(tests):
    """12 hex digits that name an instance set by its content (prompts, answers, verification data)."""
    blob = json.dumps(tests, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("ascii")).hexdigest()[:12]


def task_rng(seed, name, attempt=0):
    """The random stream of one task. Attempt 0 is the task's own stream (seed, task function name);
    attempt n > 0 is the stream of its n-th re-draw."""
    key = "%s|%s|%s" % (SUITE, seed, name)
    if attempt:
        key += "|redraw-%d" % attempt
    return random.Random(int(hashlib.sha256(key.encode("ascii")).hexdigest()[:16], 16))


def draw_distinct(tid, make, avoid, allowed=None):
    """(task, attempt): the first of make(0), make(1), ... make(REDRAW_LIMIT) whose prompt is not
    `avoid`; avoid None: nothing to avoid, make(0) is the task. make(n) is the task drawn from its
    n-th stream, so the result is the same in every process. When every draw has the prompt `avoid`
    - a task with one wording - it cannot differ from the public set: that is a PublicPromptError,
    unless the task is named in `allowed` (default: SAME_PROMPT_AS_PUBLIC_ALLOWED), in which case
    make(0) is returned."""
    allowed = SAME_PROMPT_AS_PUBLIC_ALLOWED if allowed is None else allowed
    first = None
    for attempt in range(REDRAW_LIMIT + 1):
        t = make(attempt)
        if first is None:
            first = t
        if avoid is None or t["test"]["prompt"] != avoid:
            return t, attempt
    if tid in allowed:
        return first, 0
    raise PublicPromptError("task %s: %d draws from different random streams all gave the prompt of the public set - "
                            "the prompt of this task does not depend on the seed. Make it depend on the seed, or name "
                            "the task in SAME_PROMPT_AS_PUBLIC_ALLOWED with a written reason in README.md."
                            % (tid, REDRAW_LIMIT + 1))


def _draw(mod, fn, seed, tok30, tok60, attempt=0):
    """One task from its `attempt`-th stream: {"test", "ref", "wrong"} as the builder returns it."""
    rng = task_rng(seed, fn.__name__, attempt)
    if mod is longctx:
        nominal = tok30 if longctx.SIZE_CLASS[fn.__name__] == 30 else tok60
        return fn(rng, target_chars=int(nominal * 3.6))
    return fn(rng)


_PUBLIC_PROMPTS = {}


def public_prompts(tok30=TOK30, tok60=TOK60):
    """{task id: the prompt of that task in the public set built with these long-context sizes}, made
    in memory once per process and pair of sizes."""
    key = (tok30, tok60)
    if key not in _PUBLIC_PROMPTS:
        out = {}
        for mod in MODULES:
            for fn in mod.BUILDERS:
                test = _draw(mod, fn, PUBLIC_SEED, tok30, tok60)["test"]
                out[test["id"]] = test["prompt"]
        _PUBLIC_PROMPTS[key] = out
    return _PUBLIC_PROMPTS[key]


def tokens_needed(prompt):
    return max(est_tokens(prompt), est_tokens_hi(prompt)) + BUDGET + TEMPLATE_OVERHEAD


def pick_ctx(prompt):
    need = tokens_needed(prompt)
    for c in CTX_STEPS:
        if need <= c:
            return c
    raise ValueError("prompt of %d characters needs %d tokens with the %d budget; the limit is %d"
                     % (len(prompt), need, BUDGET, MAX_CTX))


def build(seed, tok30=TOK30, tok60=TOK60, kind="custom", avoid=None):
    """All tasks for the integer `seed`: ({suite json}, {id: reference answer}, {id: [wrong answers]}).
    kind: "public", "live" or "custom" - what the header says about the seed. A live set does not
    carry its seed: header and reference files name the instance set by the hash of its content.

    For every seed but the public one, no task gets the prompt that task has in the public set
    (draw_distinct); REDRAWN says which tasks of this build were drawn again, and how often.
    avoid: {task id: prompt} to keep away from INSTEAD of the public prompts - for the selftest,
    which forces a re-draw of every task that way."""
    if kind == "live" and seed == PUBLIC_SEED:
        raise SeedError("the live seed in %s is the public seed: a live set needs a seed of its own (remove the "
                        "file and run python gen.py --live to draw one)" % SEED_FILE)
    if avoid is None:
        avoid = {} if seed == PUBLIC_SEED else public_prompts(tok30, tok60)
    tests, refs, wrongs = [], {}, {}
    REDRAWN.clear()
    for mod in MODULES:
        for fn in mod.BUILDERS:
            first = _draw(mod, fn, seed, tok30, tok60)
            tid = first["test"]["id"]
            t, attempt = draw_distinct(tid, lambda n: first if n == 0 else _draw(mod, fn, seed, tok30, tok60, n), avoid.get(tid))
            if attempt:
                REDRAWN[tid] = attempt
            test = t["test"]
            prompt = test["prompt"]
            try:
                prompt.encode("ascii")
            except UnicodeEncodeError as e:
                raise ValueError("%s: prompt is not plain ASCII (%s)" % (test["id"], e))
            test["num_ctx"] = pick_ctx(prompt)
            test["prompt_chars"] = len(prompt)
            test["prompt_tokens_est"] = est_tokens(prompt)
            for k in CONTRACT_KEYS:
                assert k in test, (test["id"], k)
            assert test["id"] not in refs, "duplicate id %s" % test["id"]
            tests.append(test)
            refs[test["id"]] = t["ref"]
            wrongs[test["id"]] = t["wrong"]
    ident = instance_id(tests)
    shown = ("live-" + ident) if kind == "live" else seed
    how = {"live": "--live", "public": "--public"}.get(kind, "--seed %s" % seed)
    suite = {"suite": SUITE, "benchmark": BENCHMARK, "seed": shown, "set": kind, "instance_set": ident,
             "budget_tokens": BUDGET, "abstain_token": "NOT_IN_TEXT",
             "long_context_tokens": {"tok30": tok30, "tok60": tok60},
             "generator": "gen.py %s --tok30 %d --tok60 %d" % (how, tok30, tok60), "tests": tests}
    return suite, refs, wrongs


def rebuild(header):
    """Rebuild the instance set a tests file's header describes (used by selftest.py). None when that
    needs the live seed and the seed file is not there."""
    sizes = header.get("long_context_tokens") or {}
    kind = header.get("set") or "custom"
    if kind == "live":
        try:
            seed = live_seed()
        except SeedError:
            return None
    else:
        seed = header["seed"]
    return build(seed, sizes.get("tok30", TOK30), sizes.get("tok60", TOK60), kind)


def dumps(suite):
    return json.dumps(suite, indent=1, ensure_ascii=True) + "\n"


def write(suite, refs, wrongs, out_dir, tests_name="tests.json", ref_name="ref"):
    ref_dir = os.path.join(out_dir, ref_name)
    os.makedirs(ref_dir, exist_ok=True)
    keep = set()
    with open(os.path.join(out_dir, tests_name), "w", encoding="ascii", newline="\n") as f:
        f.write(dumps(suite))
    for tid, ref in refs.items():
        name = tid + ".ref.txt"
        keep.add(name)
        with open(os.path.join(ref_dir, name), "w", encoding="ascii", newline="\n") as f:
            f.write(ref + "\n")
        name = tid + ".wrong.json"
        keep.add(name)
        with open(os.path.join(ref_dir, name), "w", encoding="ascii", newline="\n") as f:
            f.write(json.dumps({"id": tid, "seed": suite["seed"], "wrong": wrongs[tid]},
                               indent=1, ensure_ascii=True) + "\n")
    # reference files of a previous instance set whose task ids no longer exist
    for name in os.listdir(ref_dir):
        if (name.endswith(".ref.txt") or name.endswith(".wrong.json")) and name not in keep:
            os.remove(os.path.join(ref_dir, name))


def report(suite):
    """Sizes of the prompts. Nothing of the tasks themselves: this is printed for the live set too."""
    print("suite=%s benchmark=%s seed=%s (%s) instance_set=%s tasks=%d" % (
        suite["suite"], suite["benchmark"], suite["seed"], suite["set"], suite["instance_set"], len(suite["tests"])))
    print("%-24s %-13s %4s %9s %8s %8s %7s" % ("id", "category", "diff", "chars", "tok/3.6", "tok-hi", "num_ctx"))
    for t in suite["tests"]:
        print("%-24s %-13s %4d %9d %8d %8d %7d" % (t["id"], t["category"], t["difficulty"], t["prompt_chars"],
                                                   t["prompt_tokens_est"], est_tokens_hi(t["prompt"]), t["num_ctx"]))


def _same_dir(a, b):
    """The two paths name one directory (however they are spelled)."""
    a, b = os.path.abspath(a), os.path.abspath(b)
    if os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b)):
        return True
    try:
        return os.path.exists(a) and os.path.samefile(a, b)
    except OSError:
        return False


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate the text suite of Benchmark v2.0 (a tests file + its reference directory).")
    ap.add_argument("--public", action="store_true", help="the public demonstration set: tests_public.json, ref_public/")
    ap.add_argument("--live", action="store_true", help="the live set: tests.json, ref/ (seed from ../seed_live.txt)")
    ap.add_argument("--seed", type=int, default=None, help="any other seed; needs --out or --check")
    ap.add_argument("--tok30", type=int, default=TOK30, help="nominal tokens of the two smaller long-context prompts")
    ap.add_argument("--tok60", type=int, default=TOK60, help="nominal tokens of the two larger long-context prompts")
    ap.add_argument("--out", default=None, help="directory to write into (default: next to this file)")
    ap.add_argument("--check", action="store_true", help="build and report only, write nothing")
    a = ap.parse_args(argv)
    if sum([a.public, a.live, a.seed is not None]) > 1:
        ap.error("--public, --live and --seed exclude one another")
    kind = "live" if a.live else ("custom" if a.seed is not None else "public")
    if kind == "custom" and not (a.out or a.check):
        ap.error("--seed N writes nothing into the suite directory: add --out DIR or --check "
                 "(the suite directory holds the public set and the live set only)")
    if a.out and not a.check and _same_dir(a.out, HERE):
        # With --out the files are always named tests.json and ref/: in the suite directory that is the
        # live set. (Until 2026-12-07 "--seed 5 --out ." and "--public --out ." replaced it.)
        ap.error("--out must not be the suite directory itself (%s): tests.json and ref/ there are the live set. "
                 "Without --out, --public and --live write their own files into it; give any other directory to --out."
                 % HERE)
    try:
        seed = live_seed(create=True) if kind == "live" else (a.seed if kind == "custom" else PUBLIC_SEED)
        suite, refs, wrongs = build(seed, a.tok30, a.tok60, kind)
    except (SeedError, PublicPromptError) as e:
        sys.stderr.write("gen.py: %s\n" % e)
        return 1
    if REDRAWN:
        # task ids and counts are no secret; nothing of the tasks themselves is shown
        sys.stderr.write("gen.py: NOTE - drawn again, because the first draw had the prompt of the public set: %s\n"
                         % ", ".join("%s (%d)" % (tid, n) for tid, n in sorted(REDRAWN.items())))
    report(suite)
    if not a.check:
        out = a.out or HERE
        tests_name, ref_name = PLACES["live"] if a.out else PLACES[kind]
        write(suite, refs, wrongs, out, tests_name, ref_name)
        print("wrote %s and %d reference / wrong-answer files in %s" % (
            os.path.join(out, tests_name), 2 * len(refs), os.path.join(out, ref_name)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
