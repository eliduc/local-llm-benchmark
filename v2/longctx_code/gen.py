#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generator of the long-context code suite (Benchmark v2.0 task set).

    python gen.py --public               # the PUBLIC set: tests_public.json and ref_public/ next to this file
                                         # (also what gen.py does without any of these flags)
    python gen.py --live                 # the LIVE set:   tests.json and ref/ next to this file
    python gen.py --seed 7 --out DIR     # an instance set of any other seed, somewhere else
    python gen.py --seed 7 --dry-run     # generate and verify, write nothing

Everything a task contains - company, identifiers, every number of every rule, module order,
the planted defect, the question input, the hidden cases - is a function of the seed. Two runs
with the same seed give byte-identical output (selftest.py checks that).

Two named seeds.
  PUBLIC  SEED_PUBLIC below, a number anyone may know. Its instance set (tests_public.json,
          ref_public/) stays in the suite folder so that the method can be checked: the tasks, the
          hidden cases, the reference and wrong answers, the checker on them.
  LIVE    read from SEED_LIVE_FILE - one line holding an integer, in the folder ABOVE the suite
          folders, never inside one. Its instance set is what models are run on: tests.json (the
          name the runners read) and ref/. This generator never prints the value and never
          writes it into a file: a live set says "seed": "live-<12 hex digits>" where the public
          one gives the number, and messages of a failed live build have the value blotted out.
          The digits are a fingerprint of the CONTENT of the set (instance_id: a hash of its
          tests), not of the seed; the runners copy the seed entry into every row
          (meta.tests_seed), so rows of two live seasons can be told apart, and rows of the live
          set from rows of the public one. Both sets also carry the fingerprint by itself, as
          "instance_set". (Inside a test, meta.world_seed of a live task still reads
          "live:<task id>": the fingerprint is computed over the tests and cannot be part of them.)
A set of any other seed (--seed N) is not one of the suite's two sets and is refused without
--out DIR or --dry-run; so is --out DIR when DIR is the suite folder under another spelling
(other case, a relative path, a link - is_suite_folder), and so is a live set built from another
seed file than SEED_LIVE_FILE. A live seed file that holds the public seed is refused as well.

What the live seed protects. For every seed but the public one, no task repeats its PUBLIC
instance - by construction, not by chance. build() makes the public instance of every task in
memory (public_instances) and draws a task again, from a further random stream (draw_seed:
"<seed>/redraw-<n>"), until
  * its prompt is not word for word the public prompt of the task, and
  * no answer of the public instance passes it: the expected value of a trace question is not
    the public one, and neither reference answer of the public code task (<id>.py, <id>.alt.py)
    passes its hidden cases.
The second condition is not idle: a bug-fix task that gets the company of the public instance and
plants its defect in the same function has the public fix as its correct answer, word for word
(2 of the 24 seeds 910000 + 7919*k did, before this rule). A task that still repeats the public
instance after REDRAW_LIMIT re-draws stops the generator (PublicInstanceError), unless its id is
named in SAME_AS_PUBLIC_ALLOWED - which is empty. A re-drawn task says so in meta.world_seed
("<seed>:<id>/redraw-<n>"), and the generator prints which tasks were drawn again.

Sizes. A prompt is as long as its tier asks for, as far as the context allows:
  small tier  --small-tokens, in characters / 3.6 (default 30,000);
  large tier  --large-tokens, in characters / 3.6 (default 60,000) - but no prompt may exceed
              --max-prompt-tokens by the PESSIMISTIC estimate (lc_tasks.est_tokens_dense; default
              60,000), nor what the context leaves: num_ctx - budget - CHAT_OVERHEAD.
A prompt that is too long is shrunk (fewer filler modules, same task) until it fits. With the
defaults - budget 16,000, num_ctx 81,920 - the context leaves 65,664 tokens for a prompt, the cap
of 60,000 is what binds, and the large tier comes out just under 60,000 by the pessimistic estimate
(about 49,000 by characters / 3.6). The 5,664 tokens between the cap and the context are head-room
for an estimate that is not a measurement: neither figure was counted by a tokenizer.

Calibration. Every test records both estimates (prompt_tokens_estimated). After the first real
run `python checker.py --prompt-tokens tests.json results.jsonl` puts the engine's own count
(meta.prompt_tokens of a row) next to them. If the real count is, say, 0.88 of the pessimistic
estimate, `--token-scale 0.88` lets every bound grow by that much.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)

import lc_tasks  # noqa: E402

SUITE = "longctx_code"
BENCHMARK = "v2.0"             # the name of the task sets; the version of the scoring rules is bench/scoring.py's
SEED_PUBLIC = 20261205         # the PUBLIC demonstration seed
SEED_LIVE_FILE = os.path.normpath(os.path.join(HERE, "..", "seed_live.txt"))
BUDGET_TOKENS = 16000          # output budget of this suite (third external review, question 16: the answer is
                               # one function or one integer, and 32,000 left too little room for the listing)
NUM_CTX = 81920                # one value for the whole suite, so the engine does not reload the model between tasks
CHAT_OVERHEAD = 256            # tokens set aside for what the chat template wraps around the one user
                               # message (BOS, role markers, a generation prompt, a prefilled reasoning tag)
MAX_PROMPT_TOKENS = 60000      # no prompt above this by the pessimistic estimate (see "Sizes")
# instance set -> (tests file, directory of its reference answers)
SET_FILES = {"live": ("tests.json", "ref"), "public": ("tests_public.json", "ref_public"),
             "custom": ("tests.json", "ref")}
# Tasks whose instance may repeat the public one (the same prompt word for word, or a task that an
# answer of the public instance passes). EMPTY: every task of this suite draws its company, its
# rules, its defect and its question from the seed. A task is listed here only if no re-draw can
# make it differ, and only with a written reason in README.md ("What the live seed protects").
SAME_AS_PUBLIC_ALLOWED = ()
REDRAW_LIMIT = 12              # further draws of one task before the generator gives up (draw_task)
REDRAWN = {}                   # {task id: number of re-draws} of the last build() in this process

# id, kind, size, level (fix only), difficulty, category, title
SPECS = (
    ("lc1_trace_s", "trace", "small", None, 2, "long-context/trace",
     "Trace one quote through the code base"),
    ("lc2_fix_s", "fix", "small", "clean", 3, "long-context/bugfix",
     "Find and fix a defect from its symptom (boundary, omission or precedence kind)"),
    ("lc3_implement_s", "implement", "small", None, 3, "long-context/implement",
     "New quote function bound by existing conventions"),
    ("lc4_trace_l", "trace", "large", None, 5, "long-context/trace",
     "Trace the total of a stored three-line sheet"),
    ("lc5_implement_l", "implement", "large", None, 4, "long-context/implement",
     "New multi-leg quote function bound by existing conventions"),
    ("lc6_fix_l", "fix", "large", "subtle", 4, "long-context/bugfix",
     "Find and fix a defect from its symptom (rounding, order of operations or weekday kind)"),
)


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
    `--seed 7 --out` with the folder's name in capitals was let through and replaced the live set.)"""
    return same_path(path, HERE)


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


def instance_id(tests):
    """12 hex digits that name an instance set by its content - every test definition: prompts,
    hidden cases, expected values, budgets. The same formula as in the reasoning and text suites
    (sha256 over the tests as compact JSON with sorted keys); bench/v2/selftest_aggregate_v2.py
    recomputes it for all five suites."""
    blob = json.dumps(tests, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("ascii")).hexdigest()[:12]


def seed_of(suite, live_seed_file=SEED_LIVE_FILE):
    """The integer seed a stored suite was generated from (the live file is read for a live set:
    its seed entry is the word "live" with a fingerprint of the content, never the number)."""
    return read_live_seed(live_seed_file) if suite.get("set") == "live" else suite["seed"]


class PublicInstanceError(SystemExit):
    """A task of another seed than the public one repeats its public instance, and drawing it again
    did not help. The message names the task and never the seed."""


def draw_seed(seed, attempt):
    """What a task builder is given as its seed: the seed itself for the first draw, and
    "<seed>/redraw-<n>" for the n-th re-draw. Every random stream of a task is keyed by this text
    and the task's id (lc_tasks: tag), so a re-draw is another world, another layout and another
    question - and the same one in every process."""
    return seed if not attempt else "%s/redraw-%d" % (seed, attempt)


def repeats_public(test, public):
    """How `test` repeats `public`, the public instance of the same task ({"prompt", "expected",
    "answers"}; None: there is nothing to keep away from): "prompt" - the same text word for word;
    "answer" - an answer of the public instance passes it: the expected value of a trace question
    is the public one, or a reference answer of the public code task passes the hidden cases (run
    in this process, as the generator runs its own reference answers); "" - neither."""
    if public is None:
        return ""
    if test["prompt"] == public["prompt"]:
        return "prompt"
    if test["verify_type"] == "exact_int":
        return "answer" if test["expected"] == public["expected"] else ""
    listing = lc_tasks.listing_of(test)
    if any(lc_tasks.check_inproc(listing, code, test["asserts"])[0] for code in public["answers"]):
        return "answer"
    return ""


def draw_task(spec, skin, seed, public=None, allowed=None):
    """(what the task builder returns, number of re-draws): the first of draw 0, 1, ... REDRAW_LIMIT
    of the task that does not repeat its public instance (repeats_public). `public` None - the
    public seed itself - takes draw 0 as it is. When every draw repeats the public instance the
    task cannot be told from the published one: PublicInstanceError, unless its id is named in
    `allowed` (default SAME_AS_PUBLIC_ALLOWED), in which case draw 0 is returned."""
    allowed = SAME_AS_PUBLIC_ALLOWED if allowed is None else allowed
    first, why = None, ""
    for attempt in range(REDRAW_LIMIT + 1):
        out = lc_tasks.BUILDERS[spec["kind"]](spec, skin, draw_seed(seed, attempt))   # shrinks the listing until it fits
        first = out if first is None else first
        why = repeats_public(out["test"], public)
        if not why:
            return out, attempt
    if spec["id"] in allowed:
        return first, 0
    raise PublicInstanceError(
        "task %s: %d draws from different random streams all repeat the public instance of the task (%s). A task of "
        "another seed must differ from the published one. Make the task depend on the seed, or name it in "
        "SAME_AS_PUBLIC_ALLOWED with a written reason in README.md."
        % (spec["id"], REDRAW_LIMIT + 1,
           "the same prompt, word for word" if why == "prompt" else "an answer of the public instance passes it"))


def public_summary(test, extra):
    """What a task of another seed must differ from: the prompt of the public instance and its answers."""
    answers = [extra["ref"]] + ([extra["ref_alt"]] if extra.get("ref_alt") else [])
    return {"prompt": test["prompt"], "expected": test.get("expected"),
            "answers": answers if test["verify_type"] == "python" else []}


_PUBLIC = {}       # generator parameters -> {task id: public_summary} of the public set built with them


def public_instances(small_tokens, large_tokens, budget, num_ctx, token_scale=1.0, max_prompt_tokens=MAX_PROMPT_TOKENS):
    """{task id: public_summary} of the PUBLIC set under the given generator parameters - built in
    memory from SEED_PUBLIC, once per process (no file is read: the public set on disk may be
    older than this generator)."""
    key = (small_tokens, large_tokens, budget, num_ctx, token_scale, max_prompt_tokens)
    if key not in _PUBLIC:
        build(SEED_PUBLIC, small_tokens, large_tokens, budget, num_ctx, token_scale, log=lambda *a: None,
              seed_name="public", max_prompt_tokens=max_prompt_tokens)      # build() files what it built
    return _PUBLIC[key]


def build(seed, small_tokens, large_tokens, budget, num_ctx, token_scale=1.0, log=print, seed_name=None,
          max_prompt_tokens=MAX_PROMPT_TOKENS, avoid=None):
    """-> (suite dict, {task id: {"ref", "ref_alt" (code tasks), "ref_extra" (bug fixes), "ref_ext",
    "notes", "wrong"}}). `seed_name` is "live", "public" or "custom" (default: by the seed).

    For every seed but the public one no task repeats its public instance (draw_task); REDRAWN
    says which tasks of this build were drawn again, and how often. `avoid`: {task id:
    public_summary} to keep away from INSTEAD of the public instances - for the self-test, which
    forces re-draws that way."""
    if seed_name is None:
        seed_name = "public" if seed == SEED_PUBLIC else "custom"
    if seed == SEED_PUBLIC and seed_name != "public":
        raise SystemExit("seed %d is the public seed: its set is the public set, not a %s one" % (SEED_PUBLIC, seed_name))
    if avoid is None:
        avoid = {} if seed == SEED_PUBLIC else public_instances(small_tokens, large_tokens, budget, num_ctx,
                                                                 token_scale, max_prompt_tokens)
    shown = "live" if seed_name == "live" else seed          # what a TEST may say about the seed (meta.world_seed)
    skins = lc_tasks.assign_skins(seed, len(SPECS))
    tests, extras, defects = [], {}, []
    REDRAWN.clear()
    context_room = num_ctx - budget - CHAT_OVERHEAD
    room = int(min(context_room, max_prompt_tokens) / token_scale)   # in units of the pessimistic estimate
    for (tid, kind, size, level, difficulty, category, title), skin in zip(SPECS, skins):
        tokens = small_tokens if size == "small" else large_tokens
        # about 3.0 characters per token is what the pessimistic estimate comes to on these
        # listings; starting a little above that lets the layout shrink INTO the room (one or two
        # rebuilds) instead of stopping short of it
        spec = {"id": tid, "kind": kind, "size": size, "level": level, "difficulty": difficulty,
                "category": category, "title": title, "budget": budget, "num_ctx": num_ctx,
                "avoid": tuple(defects), "room": room,
                "chars": int(min(tokens * lc_tasks.CHARS_PER_TOKEN, room * 3.25)),
                # the room, not the tier, decides the size of this prompt: it must fill the room (lc_tasks.Layout)
                "room_bound": room * 3.25 < tokens * lc_tasks.CHARS_PER_TOKEN}
        t0 = time.time()
        out, redraws = draw_task(spec, skin, seed, avoid.get(tid))
        if redraws:
            REDRAWN[tid] = redraws
        m = out["test"]["meta"]
        assert m["prompt_tokens_dense_est"] <= room, tid
        test = out.pop("test")
        if kind == "fix":
            defects.append(m["defect"]["rule"])
        pessimistic = int(m["prompt_tokens_dense_est"] * token_scale)
        m.update({"world_seed": "%s:%s%s" % (shown, tid, "/redraw-%d" % redraws if redraws else ""),
                  "size_tier": size, "requested_tokens_est": tokens,
                  "shrunk_to_fit": m["prompt_tokens_est"] < 0.95 * tokens,
                  "context_room_tokens": context_room, "max_prompt_tokens": max_prompt_tokens,
                  "context_headroom_tokens": context_room - pessimistic,
                  "chat_overhead_tokens": CHAT_OVERHEAD, "token_scale": token_scale})
        # Both estimates, where a reader of the file finds them without knowing meta. Neither is a
        # tokenizer count; the engine's count of the same prompt is meta.prompt_tokens of a result row.
        test["prompt_tokens_estimated"] = {"chars_div_3_6": m["prompt_tokens_est"], "pessimistic": pessimistic,
                                           "measured": False}
        log("%-16s %-8s %7d chars  ~%6d tok (chars/3.6, requested %d)  ~%6d tok (pessimistic, limit %d, context "
            "leaves %d)  %3d modules  %.1fs%s"
            % (tid, skin, m["prompt_chars"], m["prompt_tokens_est"], tokens, pessimistic,
               int(room * token_scale), context_room, m["modules"], time.time() - t0,
               "  (drawn again %d time(s): the first draw repeated the public instance)" % redraws if redraws else ""))
        tests.append(test)
        extras[tid] = out
    if seed == SEED_PUBLIC:      # what every other seed is kept away from (public_instances)
        _PUBLIC[(small_tokens, large_tokens, budget, num_ctx, token_scale, max_prompt_tokens)] = {
            t["id"]: public_summary(t, extras[t["id"]]) for t in tests}
    ident = instance_id(tests)
    suite = {"suite": SUITE, "benchmark": BENCHMARK, "seed": ("live-" + ident) if seed_name == "live" else seed,
             "set": seed_name, "instance_set": ident,
             "generator": {"small_tokens": small_tokens, "large_tokens": large_tokens,
                           "chars_per_token": lc_tasks.CHARS_PER_TOKEN, "budget_tokens": budget, "num_ctx": num_ctx,
                           "max_prompt_tokens": max_prompt_tokens, "token_scale": token_scale},
             "tests": tests}
    return suite, extras


def rebuild(suite, log=None, live_seed_file=SEED_LIVE_FILE):
    """Generate again what a stored suite says it was generated from."""
    g = suite["generator"]
    return build(seed_of(suite, live_seed_file), g["small_tokens"], g["large_tokens"], g["budget_tokens"],
                 g["num_ctx"], g["token_scale"], log=log or (lambda *a: None), seed_name=suite["set"],
                 max_prompt_tokens=g["max_prompt_tokens"])


def dumps(suite):
    return json.dumps(suite, ensure_ascii=True, indent=1) + "\n"


def reference_files(extras):
    """{path relative to the reference directory: text} of everything write() puts there."""
    files = {}
    for tid, x in extras.items():
        files["%s.%s" % (tid, x["ref_ext"])] = x["ref"]
        if x.get("ref_alt"):                         # a second correct answer, written differently
            files["%s.alt.%s" % (tid, x["ref_ext"])] = x["ref_alt"]
        for label, text in x.get("ref_extra", {}).items():     # correct code the self-test builds replies from
            files["%s.%s.%s" % (tid, label, x["ref_ext"])] = text
        files["%s.notes.txt" % tid] = x["notes"]
        for label, text in x["wrong"].items():
            files["wrong/%s.%s.%s" % (tid, label, x["ref_ext"])] = text
    return files


def write(suite, extras, out_dir):
    if suite["set"] == "custom" and is_suite_folder(out_dir):   # main() refuses this first; never write it anyway
        raise SystemExit("not written: %s is the suite folder, and a set of another seed would replace its live "
                         "set (both are called tests.json)" % out_dir)
    tests_name, ref_name = SET_FILES[suite["set"]]
    ref = os.path.join(out_dir, ref_name)
    wrong_dir = os.path.join(ref, "wrong")
    os.makedirs(wrong_dir, exist_ok=True)
    for d in (ref, wrong_dir):                       # no stale answers from an earlier seed
        for name in os.listdir(d):
            path = os.path.join(d, name)
            if os.path.isfile(path):
                os.remove(path)
    with open(os.path.join(out_dir, tests_name), "w", encoding="utf-8", newline="\n") as f:
        f.write(dumps(suite))
    for rel, text in reference_files(extras).items():
        with open(os.path.join(ref, rel.replace("/", os.sep)), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return os.path.join(out_dir, tests_name), ref


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seed", type=int, default=None,
                    help="another seed than the public one (%d); needs --out DIR or --dry-run" % SEED_PUBLIC)
    ap.add_argument("--public", action="store_true",
                    help="the PUBLIC set (seed %d): tests_public.json and ref_public/ - the default" % SEED_PUBLIC)
    ap.add_argument("--live", action="store_true",
                    help="the LIVE set: seed read from the live seed file, written to tests.json and ref/")
    ap.add_argument("--live-seed-file", default=SEED_LIVE_FILE, help="default: %s" % SEED_LIVE_FILE)
    ap.add_argument("--small-tokens", type=int, default=30000,
                    help="requested prompt size of the small tier, in characters / 3.6")
    ap.add_argument("--large-tokens", type=int, default=60000,
                    help="requested prompt size of the large tier, in characters / 3.6 (shrunk to fit)")
    ap.add_argument("--max-prompt-tokens", type=int, default=MAX_PROMPT_TOKENS,
                    help="no prompt above this by the pessimistic estimate")
    ap.add_argument("--budget", type=int, default=BUDGET_TOKENS)
    ap.add_argument("--num-ctx", type=int, default=NUM_CTX)
    ap.add_argument("--token-scale", type=float, default=1.0,
                    help="measured prompt tokens / pessimistic estimate, once known (default 1.0 = unmeasured)")
    ap.add_argument("--out", default=HERE, help="directory that receives the tests file and the reference directory")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.live and a.seed is not None:
        raise SystemExit("--live reads its seed from the live seed file; do not give --seed with it")
    if a.public and (a.live or a.seed not in (None, SEED_PUBLIC)):
        raise SystemExit("--public is the set of seed %d; do not combine it with --live or another --seed" % SEED_PUBLIC)
    into_suite_folder = not a.dry_run and is_suite_folder(a.out)
    if a.live:
        seed, name = read_live_seed(a.live_seed_file), "live"
        if seed == SEED_PUBLIC:
            raise SystemExit("the live seed file %s holds the public seed %d: the live set would be the public "
                             "one. Put another integer into it." % (a.live_seed_file, SEED_PUBLIC))
        if into_suite_folder and not same_path(a.live_seed_file, SEED_LIVE_FILE):
            raise SystemExit("the live set in the suite folder is the set of %s. A set of another seed file goes "
                             "somewhere else: add --out DIR (or --dry-run)." % SEED_LIVE_FILE)
    elif a.seed is None or a.seed == SEED_PUBLIC:
        seed, name = SEED_PUBLIC, "public"
    else:
        seed, name = a.seed, "custom"
        if into_suite_folder:
            raise SystemExit("the suite folder holds two instance sets: the public one (no flag) and the live one "
                             "(--live). A set of another seed goes somewhere else: add --out DIR (or --dry-run).")
    try:
        suite, extras = build(seed, a.small_tokens, a.large_tokens, a.budget, a.num_ctx, a.token_scale,
                              seed_name=name, max_prompt_tokens=a.max_prompt_tokens)
    except (SystemExit, Exception) as e:
        if name != "live":
            raise
        # the generator's own messages name the seed of the task that failed: not for the live one
        raise SystemExit("live build failed (%s): %s" % (type(e).__name__, str(e).replace(str(seed), "<live seed>")))
    if name != "public":
        # task ids and counts are no secret; nothing of the tasks themselves is shown
        print("NOTE: no task of this set repeats its public instance (prompts compared, the public answers run "
              "against it); %s"
              % ("drawn again for that: " + ", ".join("%s (%d)" % (tid, n) for tid, n in sorted(REDRAWN.items()))
                 if REDRAWN else "no task had to be drawn again"))
    if a.dry_run:
        print("dry run: nothing written")
        return
    tests_path, ref = write(suite, extras, a.out)
    print("%s set: wrote %s (%d tests, %.2f MB) and %s%s" % (name, tests_path, len(suite["tests"]),
                                                            len(dumps(suite)) / 1e6, ref, os.sep))


if __name__ == "__main__":
    main()
