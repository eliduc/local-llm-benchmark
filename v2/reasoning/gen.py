# -*- coding: utf-8 -*-
"""Seeded generator of the reasoning suite of Benchmark v2.0.

    python gen.py --public            rebuild tests_public.json and ref_public/ (the public demonstration seed)
    python gen.py --live              rebuild tests.json and ref/ from the live seed in ../seed_live.txt
    python gen.py --seed N --out DIR  write DIR/tests.json and DIR/ref/ for any other seed
    python gen.py ... --print         print the suite as JSON and write nothing (used by selftest); with
                                      --live this prints the live tasks WITH their answers (not the seed)
    python gen.py                     the same as --public

--out DIR always writes DIR/tests.json and DIR/ref/, whatever the seed; DIR must not be the suite
directory itself, where those two names are the live set.

TWO SEEDS. The generator, the checker and the public seed are open: anyone can rebuild
tests_public.json, read the tasks, the solvers and the reference answers, and run a model on
them. The table is measured on the LIVE instance set, tests.json, built from a seed that is kept
in one file outside the suite directory (bench/v2/seed_live.txt). When the season is rotated a new
seed is drawn and only the old tests.json and the rows are published: the old seed and the
reference answers are NOT published until the generators take a list of the seeds of former
seasons. The five narrow task families were widened to at least 12 sets of rules on 2026-12-09;
that list is not built yet. Once it is, everything is published, the seed included
(bench/v2/README.md, "Rotating the season", is the procedure).
The live seed is never printed and never written
into a file this generator produces: tests.json names its instance set by a hash of its content
("seed": "live-<12 hex digits>"), which is what a runner copies into its rows. --live draws the
seed if the file does not exist yet and never overwrites it.

Every task is (family, level): a generator that draws an instance from the seed and an exact
solver that computes the answer and rejects the instance unless the answer is unique. A new
seed gives a new instance set of the same shape and difficulty ladder, so a leaked set can be
replaced without touching the checker. Each task draws from its own random stream
(seed / task id / family), so adding or re-levelling one task does not change the others.

WHAT THE LIVE SEED PROTECTS. For every seed but the public one, no task's prompt is the prompt of
that task in the public set - by construction, not by chance: build() makes the public instance
of every task in memory and draws a task again (a further random stream: seed / task id / family
/ redraw-n) until its prompt differs. A family whose prompt has one wording could never differ;
build() then fails with PublicPromptError unless the task is named in
SAME_PROMPT_AS_PUBLIC_ALLOWED, which is empty. The live seed itself may not be the public seed.
"""
import argparse
import hashlib
import io
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from rlib import common, deduction, counting, probability, numtheory, graphgame, scheduling, proofcheck  # noqa: E402

PUBLIC_SEED = 20261205                 # the demonstration seed: tests_public.json, ref_public/
DEFAULT_SEED = PUBLIC_SEED
BENCHMARK = "v2.0"                     # the name of the task sets - not the version of the scoring rules
SEED_FILE = os.path.normpath(os.path.join(HERE, "..", "seed_live.txt"))
# where each kind of instance set lives inside the suite directory: (tests file, reference directory)
PLACES = {"live": ("tests.json", "ref"), "public": ("tests_public.json", "ref_public")}


# Tasks whose prompt may be word for word the public set's prompt of the task. EMPTY: every family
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
        with io.open(SEED_FILE, encoding="ascii") as f:
            text = f.read().strip()
    except (OSError, UnicodeError):
        raise SeedError("the live seed file %s cannot be read (python gen.py --live draws one)" % SEED_FILE)
    if not text.isdigit() or int(text) <= 0:
        raise SeedError("the live seed file %s does not hold one positive integer" % SEED_FILE)
    return int(text)


def instance_id(tests):
    """12 hex digits that name an instance set by its content (prompts, answers, parameters)."""
    blob = json.dumps(tests, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("ascii")).hexdigest()[:12]

# id, family, generator, level, difficulty, category, title, what it measures, why this difficulty
TASKS = [
    ("r01", "grid", deduction.grid, 1, 1, "deduction", "Row of four houses",
     "Chaining direct clues in a small constraint grid (4 houses x 3 attributes).",
     "12 cells, mostly direct clues; constraint propagation alone solves it (no case split)."),
    ("r02", "minimax", graphgame.minimax, 1, 1, "game", "Token game on a layered graph",
     "Backward induction with alternating maximiser and minimiser on a three-move game graph.",
     "13-16 nodes, three plies; one bottom-up pass."),
    ("r03", "scc", graphgame.scc, 1, 2, "graph", "Mutual reachability in a directed graph",
     "Reachability in both directions; keeping 'reachable from' and 'can reach' apart.",
     "11-13 nodes, about 20 arrows; two searches and an intersection (the answer is the sum of the node numbers)."),
    ("r04", "ranking", scheduling.ranking, 1, 2, "ordering", "Finishing order of six runners",
     "Reconstructing a total order from relative clues (ahead of, between, exactly k apart).",
     "6 runners, a minimal clue set without any absolute position."),
    ("r05", "urn", probability.urn, 1, 2, "probability", "Posterior after a transfer between urns",
     "Two-stage Bayes with hypergeometric likelihoods and an exact rational answer.",
     "Two hypotheses, one evidence event; four exact fractions."),
    ("r06", "chain", proofcheck.chain, 1, 2, "proof-check", "Find the slip in a modular computation",
     "Checking an 8-10 step repeated-squaring computation and locating the single wrong step.",
     "Every step is a 2-3 digit modular multiplication to verify."),
    ("r07", "knights", deduction.knights, 1, 2, "deduction", "Five islanders: knights and knaves",
     "Truth-teller / liar deduction with compound, relational and nested statements.",
     "5 islanders, 32 assignments, at most one direct statement."),
    ("r08", "grid", deduction.grid, 2, 3, "deduction", "Row of five houses",
     "Constraint-grid deduction with indirect clues (5 houses x 4 attributes) that needs case analysis.",
     "20 cells, a minimal clue set (no clue can be left out), at most one absolute position; propagation alone "
     "stalls (the solver needs 2-12 guesses)."),
    ("r09", "numstate", deduction.numstate, 1, 3, "deduction", "One true and one false statement each",
     "Case analysis over 'exactly one of two statements is true' for four speakers about a hidden number.",
     "N in 1..200; no three speakers suffice to fix N, so all sixteen truth patterns matter."),
    ("r10", "strings", counting.strings, 1, 3, "counting", "Strings with forbidden blocks",
     "Setting up and iterating a transfer recurrence, plus complement counting for 'occurs at least once'.",
     "4 letters, 5 ordered forbidden blocks, length 9-10: 4^n strings, far beyond enumeration."),
    ("r11", "tower", numtheory.tower, 1, 3, "number theory", "Power tower modulo a composite",
     "Modular exponentiation with a huge exponent when base and modulus are NOT coprime (CRT + Euler per prime power).",
     "Three or four prime-power factors; the naive Euler reduction gives a wrong remainder."),
    ("r12", "quadmap", numtheory.quadmap, 1, 3, "number theory", "Far term of a quadratic recurrence",
     "Recognising eventual periodicity (pre-period plus cycle) and doing the index arithmetic for N ~ 10^9..10^18.",
     "Pre-period 3-7, cycle 5-11; ignoring the pre-period gives a wrong term."),
    ("r13", "subgame", graphgame.subgame, 1, 3, "game", "Subtraction game over a long range",
     "Finding the periodic win/loss pattern of a take-away game and counting over a range that ends mid-period.",
     "Three allowed amounts, period 7-16 that is not the textbook min+max."),
    ("r14", "tollpath", graphgame.tollpath, 1, 3, "graph", "Fastest route with one toll road",
     "Shortest path with a resource limit (state = town + tolls used).",
     "8-9 towns, 14-18 roads; the unrestricted and the toll-free optimum are both wrong."),
    ("r15", "critpath", scheduling.critpath, 1, 3, "scheduling", "Project plan with one speed-up",
     "Critical-path analysis when shortening one task makes another chain critical.",
     "9-10 tasks; the longest critical task is never the right one to halve."),
    ("r16", "graphclaims", proofcheck.graphclaims, 1, 3, "proof-check", "One false statement about a graph",
     "Verifying seven independent claims (distances, triangles, cut nodes, odd cycles ...) and finding the false one.",
     "9 nodes, 11-13 connections; the false claim is always one of the laborious kinds."),
    ("r17", "flawed", proofcheck.flawed, 1, 3, "proof-check", "Find the wrong step in a worked solution",
     "Auditing a worked solution (inclusion-exclusion, linear congruence or divisor counting) for an invalid rule.",
     "6-9 steps; the error is conceptual and is carried forward consistently."),
    ("r18", "exhaust", probability.exhaust, 1, 4, "probability", "Which colour runs out first",
     "Order-statistics insight (look at the last marble) combined with inclusion-exclusion; exact fraction.",
     "Up to 8*10^9 draw orders and a 3-dimensional DP if done head-on; three terms with the insight."),
    ("r19", "knights", deduction.knights, 2, 4, "deduction", "Seven islanders with a spy",
     "Three-role deduction (knight, knave, one unconstrained spy) with counting statements.",
     "7 islanders, 448 role assignments, many near-solutions."),
    ("r20", "beads", counting.beads, 1, 4, "counting", "Reachable states of a bead jar",
     "Finding the invariant of a replacement process (differences modulo 3) and counting lattice points under it.",
     "171-378 states in all, a third of them reachable; the count needs the invariant class AND an extra condition."),
    ("r21", "tiles", counting.tiles, 1, 4, "counting", "Reachable orders of seven tiles",
     "Identifying the invariant of a rearrangement move (permutation parity or position classes) and applying it to six targets.",
     "5040 orders; the invariant depends on the move rule (parity for the cycling move, where the start is itself "
     "an odd permutation; position classes for the reversing move)."),
    ("r22", "circle", counting.circle, 1, 4, "counting", "Arrangements on a circle up to symmetry",
     "Orbit counting (Burnside) with colour counts that share a common factor, under rotations or rotations+reflections.",
     "8-15 positions; naive division by the group size is never an integer."),
    ("r23", "walk", probability.walk, 1, 4, "probability", "Random walk between two end nodes",
     "Setting up and solving first-step equations exactly (five unknowns) for an absorbing random walk.",
     "7 nodes, 9-11 connections, denominator 20-400."),
    ("r24", "congroots", numtheory.congroots, 1, 4, "number theory", "Roots of a congruence modulo a composite",
     "Counting solutions via CRT and the structure of units modulo prime powers (the power of 2 behaves differently).",
     "Modulus 3,000-150,000 with 3-5 prime-power factors; the naive degree^k count is wrong."),
    ("r25", "piles", graphgame.piles, 1, 5, "game", "Three piles with different move sets",
     "Sprague-Grundy analysis of three different subtraction games, their XOR, and a count over a periodic range.",
     "Three Grundy sequences (period 6+), 60-120 candidate sizes, range ends mid-period."),
    ("r26", "grid", deduction.grid, 3, 5, "deduction", "Row of six houses",
     "Deep constraint-grid deduction (6 houses x 4 attributes) from a minimal set of indirect clues.",
     "24 cells, a minimal clue set (no clue can be left out), no absolute position; the solver needs 15+ guesses "
     "beyond propagation."),
    ("r27", "twoworker", scheduling.twoworker, 1, 5, "scheduling", "Two workers, nine jobs",
     "Optimal non-preemptive two-machine scheduling under precedence: construct a schedule AND prove the bound.",
     "9 jobs; the easy lower bound is unattainable and three natural greedy rules are all suboptimal."),
    ("r28", "race", probability.race, 1, 5, "probability", "Race between two patterns",
     "Building the overlap automaton of two patterns on a biased spinner and solving 5-7 first-step equations exactly.",
     "Pattern lengths 3-4 with mutual overlaps; comparing the pattern probabilities is wrong."),
]


# Russian titles for the dashboard (the v1 suites carry Russian titles); the prompts stay English.
TITLE_RU = {
    "r01": "Ряд из четырёх домов", "r02": "Игра с фишкой на слоистом графе",
    "r03": "Взаимная достижимость в ориентированном графе", "r04": "Порядок финиша шести бегунов",
    "r05": "Апостериорная вероятность после переноса шара", "r06": "Найти ошибку в модульном вычислении",
    "r07": "Пять островитян: рыцари и лжецы", "r08": "Ряд из пяти домов",
    "r09": "У каждого одно истинное и одно ложное утверждение", "r10": "Строки с запрещёнными блоками",
    "r11": "Степенная башня по составному модулю", "r12": "Далёкий член квадратичной рекурренты",
    "r13": "Игра на вычитание на длинном отрезке", "r14": "Кратчайший маршрут с одной платной дорогой",
    "r15": "План проекта с одним ускорением", "r16": "Одно ложное утверждение о графе",
    "r17": "Найти неверный шаг в готовом решении", "r18": "Какой цвет закончится первым",
    "r19": "Семь островитян и шпион", "r20": "Достижимые состояния банки с бусинами",
    "r21": "Достижимые перестановки семи плиток", "r22": "Расстановки по кругу с точностью до симметрии",
    "r23": "Случайное блуждание между двумя конечными узлами", "r24": "Число корней сравнения по составному модулю",
    "r25": "Три кучки с разными наборами ходов", "r26": "Ряд из шести домов",
    "r27": "Двое рабочих, девять работ", "r28": "Гонка двух шаблонов",
}


def answer_text(test):
    if test["verify_type"] == "fraction":
        n, d = test["expected"]
        return str(n) if d == 1 else "%d/%d" % (n, d)
    return str(test["expected"])


def task_rng(seed, tid, family, attempt=0):
    """The random stream of one task. Attempt 0 is the task's own stream (seed / task id / family);
    attempt n > 0 is the stream of its n-th re-draw."""
    key = "%d/%s/%s" % (seed, tid, family)
    return random.Random(key if not attempt else "%s/redraw-%d" % (key, attempt))


def draw_distinct(tid, make, avoid, allowed=None):
    """(instance, attempt): the first of make(0), make(1), ... make(REDRAW_LIMIT) whose prompt is not
    `avoid`; avoid None: nothing to avoid, make(0) is the instance. make(n) is the task drawn from
    its n-th stream, so the result is the same in every process. When every draw has the prompt
    `avoid` - a family with one wording - the task cannot differ from the public set: that is a
    PublicPromptError, unless the task is named in `allowed` (default: SAME_PROMPT_AS_PUBLIC_ALLOWED),
    in which case make(0) is returned."""
    allowed = SAME_PROMPT_AS_PUBLIC_ALLOWED if allowed is None else allowed
    first = None
    for attempt in range(REDRAW_LIMIT + 1):
        inst = make(attempt)
        if first is None:
            first = inst
        if avoid is None or inst["prompt"] != avoid:
            return inst, attempt
    if tid in allowed:
        return first, 0
    raise PublicPromptError("task %s: %d draws from different random streams all gave the prompt of the public set - "
                            "the prompt of this family does not depend on the seed. Make it depend on the seed, or name "
                            "the task in SAME_PROMPT_AS_PUBLIC_ALLOWED with a written reason in README.md."
                            % (tid, REDRAW_LIMIT + 1))


_PUBLIC_PROMPTS = {}


def public_prompts():
    """{task id: the prompt of that task in the public set}, built in memory once per process."""
    if not _PUBLIC_PROMPTS:
        for tid, family, fn, level in [x[:4] for x in TASKS]:
            _PUBLIC_PROMPTS[tid] = fn(task_rng(PUBLIC_SEED, tid, family), level)["prompt"]
    return _PUBLIC_PROMPTS


def build(seed, kind="custom", avoid=None):
    """(suite, refs) for the integer `seed`. kind: "public", "live" or "custom" - what the header
    says about the seed. A live set does not carry its seed: its header and its reference files
    name the instance set by the hash of its content.

    For every seed but the public one, no task gets the prompt that task has in the public set
    (draw_distinct); REDRAWN says which tasks of this build were drawn again, and how often.
    avoid: {task id: prompt} to keep away from INSTEAD of the public prompts - for the selftest,
    which forces a re-draw of every task that way."""
    if kind == "live" and seed == PUBLIC_SEED:
        raise SeedError("the live seed in %s is the public seed: a live set needs a seed of its own (remove the "
                        "file and run python gen.py --live to draw one)" % SEED_FILE)
    if avoid is None:
        avoid = {} if seed == PUBLIC_SEED else public_prompts()
    tests, refs = [], {}
    REDRAWN.clear()
    for tid, family, fn, level, diff, cat, title, measures, basis in TASKS:
        inst, attempt = draw_distinct(tid, lambda n: fn(task_rng(seed, tid, family, n), level), avoid.get(tid))
        if attempt:
            REDRAWN[tid] = attempt
        t = {"id": tid, "title": title, "title_ru": TITLE_RU[tid], "category": cat, "difficulty": diff,
             "family": family, "level": level,
             "prompt": inst["prompt"], "verify_type": inst["verify_type"], "expected": inst["expected"]}
        if inst.get("labels"):
            t["labels"] = inst["labels"]
        if inst.get("code_digits"):
            t["code_digits"] = inst["code_digits"]
        if inst.get("restates"):
            # the predicate of the question ("lives in the tailor's house"): "<label> <these words>" is
            # the question answered as a sentence and reads as that label; see checker._reads_as_answer
            t["restates"] = inst["restates"]
        t["budget_tokens"] = common.BUDGET_TOKENS
        t["num_ctx"] = common.NUM_CTX
        t["measures"] = measures
        t["difficulty_estimate"] = {"level": diff, "basis": basis, "solver_metrics": inst["estimate"]}
        t["traps"] = inst["traps"]
        t["params"] = inst["params"]
        tests.append(t)
        refs[tid] = (tid, title, cat, diff, family, level, inst["prompt"], inst["solution"], answer_text(t))
    ident = instance_id(tests)
    shown = ("live-" + ident) if kind == "live" else seed
    suite = {"suite": "reasoning", "benchmark": BENCHMARK, "seed": shown, "set": kind, "instance_set": ident,
             "generator": "gen.py", "budget_tokens": common.BUDGET_TOKENS, "num_ctx": common.NUM_CTX,
             "samples_per_cell": 3, "tests": tests}
    refs = dict((tid, "# %s - %s\n\ncategory: %s | difficulty: %d | family: %s (level %d) | seed: %s\n\n"
                      "## Task\n\n%s\n\n## Reference solution\n\n%s\n\nFinal answer: %s\n"
                      % (r[0], r[1], r[2], r[3], r[4], r[5], shown, r[6], r[7], r[8])) for tid, r in refs.items())
    return suite, refs


def rebuild(header):
    """(suite, refs) built again for the header of an instance set, or None when that needs the
    live seed and the seed file is not there."""
    kind = header.get("set")
    if kind == "live":
        try:
            return build(live_seed(), "live")
        except SeedError:
            return None
    return build(header["seed"], kind or "custom")


def dumps(suite):
    # ensure_ascii: the file is pure ASCII (the Russian titles become \u escapes), so a reader that
    # forgets to say UTF-8 - Windows PowerShell 5.1 Get-Content does - still gets the same suite.
    # The prompts themselves are ASCII by construction (selftest checks it): the v1 runners post
    # the request body as a string, which that PowerShell encodes as ISO-8859-1.
    return json.dumps(suite, ensure_ascii=True, indent=1, sort_keys=False) + "\n"


def write(suite, refs, out, tests_name="tests.json", ref_name="ref"):
    os.makedirs(os.path.join(out, ref_name), exist_ok=True)
    with io.open(os.path.join(out, tests_name), "w", encoding="utf-8", newline="\n") as f:
        f.write(dumps(suite))
    for tid, text in refs.items():
        with io.open(os.path.join(out, ref_name, tid + ".md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    answers = dict((t["id"], t["expected"]) for t in suite["tests"])
    with io.open(os.path.join(out, ref_name, "answers.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"seed": suite["seed"], "answers": answers}, ensure_ascii=True, indent=1) + "\n")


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
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--public", action="store_true", help="the public demonstration set: tests_public.json, ref_public/")
    ap.add_argument("--live", action="store_true", help="the live set: tests.json, ref/ (seed from ../seed_live.txt)")
    ap.add_argument("--seed", type=int, default=None, help="any other seed; needs --out or --print")
    ap.add_argument("--out", default=None, help="directory to write into (default: next to this file)")
    ap.add_argument("--print", dest="print_only", action="store_true")
    a = ap.parse_args(argv)
    if sum([a.public, a.live, a.seed is not None]) > 1:
        ap.error("--public, --live and --seed exclude one another")
    kind = "live" if a.live else ("custom" if a.seed is not None else "public")
    if kind == "custom" and not (a.out or a.print_only):
        ap.error("--seed N writes nothing into the suite directory: add --out DIR or --print "
                 "(the suite directory holds the public set and the live set only)")
    if a.out and not a.print_only and _same_dir(a.out, HERE):
        # With --out the files are always named tests.json and ref/: in the suite directory that is the
        # live set. (Until 2026-12-07 "--seed 5 --out ." and "--public --out ." replaced it.)
        ap.error("--out must not be the suite directory itself (%s): tests.json and ref/ there are the live set. "
                 "Without --out, --public and --live write their own files into it; give any other directory to --out."
                 % HERE)
    try:
        seed = live_seed(create=True) if kind == "live" else (a.seed if kind == "custom" else PUBLIC_SEED)
        suite, refs = build(seed, kind)
    except (SeedError, PublicPromptError) as e:
        sys.stderr.write("gen.py: %s\n" % e)
        return 1
    if REDRAWN:
        # task ids and counts are no secret; nothing of the tasks themselves is shown
        sys.stderr.write("gen.py: NOTE - drawn again, because the first draw had the prompt of the public set: %s\n"
                         % ", ".join("%s (%d)" % (tid, n) for tid, n in sorted(REDRAWN.items())))
    if a.print_only:
        try:
            sys.stdout.reconfigure(encoding="utf-8", newline="\n")
        except Exception:
            pass
        sys.stdout.write(dumps(suite))
        return 0
    out = a.out or HERE
    tests_name, ref_name = PLACES.get(kind, PLACES["live"]) if not a.out else PLACES["live"]
    write(suite, refs, out, tests_name, ref_name)
    if kind == "live":
        # Writing the live set: neither the seed nor an answer goes to the console. (--live --print,
        # above, is the other path: it prints the whole live set, answers included - never the seed.)
        print("live set %s: %d tasks written to %s (seed and answers are not shown)"
              % (suite["instance_set"], len(suite["tests"]), os.path.join(out, tests_name)))
        return 0
    print("seed %d (%s), instance set %s: %d tasks written to %s"
          % (seed, kind, suite["instance_set"], len(suite["tests"]), os.path.join(out, tests_name)))
    for t in suite["tests"]:
        print("  %s  d%d  %-13s %-11s %s" % (t["id"], t["difficulty"], t["category"], t["verify_type"], answer_text(t)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
