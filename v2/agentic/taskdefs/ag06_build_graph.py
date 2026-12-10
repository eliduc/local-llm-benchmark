"""ag06 - hard tail: two modules to rewrite to a specification with a stated size requirement.

An incremental-build planner: a manifest of jobs with dependencies, priorities and frozen
jobs; a deterministic build order ("of the ready jobs take the best priority, then the
name"); staleness that propagates through any number of levels, with frozen jobs that are
never stale themselves and hand staleness on, or do not, as the instance's rules say.
The repository's order.py is a recursive depth-first walk (valid order, wrong tie rule,
dies on deep graphs) and its stale.py looks one level deep.  docs/SPEC.md states the size
requirement - 50,000 jobs, no dependence on the recursion limit, O((V+E) log V) - and the
hidden battery has scale cases: a 20,000-job chain declared back to front, a 30,000-job fan,
a 12,000-job random graph, and a 12,000-job manifest in which candidates keep arriving while
thousands wait.  A textbook-simple quadratic rewrite passes every visible test and is killed by
the battery's time limit; a candidate list that is re-sorted or scanned as candidates arrive
is caught by COUNTING the comparisons it makes on job names (the same number on every host and
Python version); recursion dies at the default recursion limit, because the acceptance runner
ignores sys.setrecursionlimit (common.ACCEPTANCE_RUNNER).

THE SETS OF RULES (40 since 2026-12-09; 6 before).  The seed draws four rules, each stated in
docs/SPEC.md in a sentence of its own, and each changes what a corrected file has to do:

  build order (order.py, 2 x 5 = 10 forms)
    1. whether the highest or the lowest priority goes first;
    2. what decides between candidates of one priority before the name does: nothing, "a
       frozen job goes last", "a frozen job goes first", "the job with fewer dependencies goes
       first" or "the job with more dependencies goes first";
  staleness (stale.py, 2 x 2 = 4 forms) - a frozen job is never stale, in every set; drawn is
  what it hands on to its dependents:
    3. whether a frozen job that is in `changed` hands staleness on;
    4. whether a frozen job hands on the staleness that a dependency hands to it.
       (3 and 4 both "no" is the one rule the family had until 2026-12-09: staleness stops at
       a frozen job.)

RULE_SETS lists the 40 combinations; build(rng, rules=...) builds an instance of a named one
(the generator never passes `rules`; selftest.py does, to check every set).  Every hidden
battery holds two scripted cases that do not depend on the seed but only on the set of rules:
TIE_CASE, which the ten forms of the build order order in ten ways, and FROZEN_CASE, to whose
queries the four forms of staleness give four different answers.  So the reference answer of
one set fails the hidden battery of every other set, whatever the seeds were; build() asserts
it for the instance it builds, and selftest.py runs the cross table.  The other parts of the
task are the same for all 40 sets: the two modules to rewrite, the size requirement, the
scale cases, the time limits.

THE PUBLIC INSTANCE KEEPS THE SET OF RULES IT HAD BEFORE THE FAMILY WAS WIDENED: the lowest
priority first, a frozen job last among candidates of one priority, a frozen job hands nothing
on.  Its reference answer was published before the family was widened (the first
publication of 2026-12-09), so it has to stay the answer of the public set and of no set a live
seed can draw (gen.py draws an instance again when its answer is the public one).  Three
things in this file keep it so: the order of TIE_RULES, the sense of the two comparisons that
draw the rules on frozen jobs in build(), and the text of STALE_OK_PLAIN.  Change none of
them.  selftest.py, part W, holds the result: the public rules and the bytes of the two
public reference files.

WHICH SETS ANOTHER SEED CAN DRAW: 27 of the 40.  gen.py also draws an instance again when ONE
FILE of its answer is the public file of the same place (gen.instantiate, third condition, of
2026-12-09: the external auditor had found the stale.py of the live answer equal to the public
one).  Nine other sets have the public stale.py and three have the public order.py; they, and
the public set itself, are left to the public seed.

WHAT AN INSTANCE HAS ON FILE: its reference answer, two alternative answers and twelve wrong
answers, all written for ITS set of rules.  No stored answer follows the rules of another set
(see the comment at `wrong` in build()): such an answer is the finished answer of that set, and
the stored answers are published - those of the public instance at once, those of a live
instance when its season is retired and published (RUN_PLAN.md, section 8, point 16).
"""
import heapq
import itertools
import re

from .common import NAME_POOLS, D, fill, name_pool, swap

ID = "ag06_build_graph"
TITLE = "Build planner: priority order and transitive staleness, at 50,000 jobs"
CATEGORY = "rewrite-at-scale"
DIFFICULTY = 5
MEASURES = ("Algorithmic rewriting under a written complexity requirement: two modules, an exact "
            "tie-breaking rule, two rules on frozen jobs that the visible tests do not show, and inputs "
            "large enough to kill recursion and quadratic loops.")

# The rules a seed draws.  A set of rules R is (high_first, tie, own, through):
#   high_first  True: the highest prio goes first; False: the lowest
#   tie         one of TIE_RULES: what decides between candidates of one prio before the name does
#   own         True: a frozen job that is in `changed` hands staleness on to its dependents
#   through     True: a frozen job hands on the staleness that a dependency hands to it
# The ORDER of TIE_RULES is part of what a seed draws (build() takes rng.choice of it).  With
# this order the public seed draws "frozen_last", the tie rule of the public instance as it was
# published before the family was widened (see the head of this file).  Do not reorder.
TIE_RULES = ("none", "frozen_first", "frozen_last", "fewer_deps", "more_deps")
RULE_SETS = tuple(itertools.product((True, False), TIE_RULES, (False, True), (False, True)))      # 2 x 5 x 2 x 2 = 40


def rule_name(R):
    """A short name of a set of rules, for messages and for the selftest's tables."""
    high_first, tie, own, through = R
    return "%s/%s/change-%s/received-%s" % ("highest" if high_first else "lowest", tie,
                                            "on" if own else "ignored", "on" if through else "stops")


PACKAGES = name_pool(
    ["rebuild", "stale", "task", "job", "make", "build", "target", "step", "stage", "unit", "batch", "chain"],
    ["graph", "weave", "plan", "order", "queue", "sched", "flow", "map", "tree", "deck"])
NAME_POOLS[ID] = PACKAGES

THEMES = [
    ["fonts", "icons", "styles", "scripts", "pages", "search", "bundle", "deploy", "sitemap", "feeds"],
    ["schema", "seeds", "models", "queries", "views", "reports", "export", "archive", "audit", "digest"],
    ["tokens", "parser", "checker", "lowering", "codegen", "linker", "image", "docs", "bench", "fuzz"],
    ["ingest", "clean", "dedupe", "enrich", "score", "rank", "publish", "notify", "ledger", "cache"],
]


# ---- oracle ---------------------------------------------------------------------------------
# jobs: dict name -> (deps tuple, prio, frozen), in declaration order
# R: the drawn set of rules, (high_first, tie, own, through) - see RULE_SETS
def rank(jobs, R, n):
    """What a candidate is compared by: priority, then (if the instance says so) frozen or not,
    or the number of its dependencies, then the name."""
    high_first, tie = R[0], R[1]
    deps, prio, frozen = jobs[n]
    middle = {"none": 0, "frozen_last": int(bool(frozen)), "frozen_first": -int(bool(frozen)),
              "fewer_deps": len(set(deps)), "more_deps": -len(set(deps))}[tie]
    return ((-1 if high_first else 1) * prio, middle, n)


def order_oracle(jobs, R):
    waiting = {n: len(set(j[0])) for n, j in jobs.items()}
    children = {n: [] for n in jobs}
    for n, j in jobs.items():
        for d in set(j[0]):
            children[d].append(n)
    ready = [rank(jobs, R, n) for n, k in waiting.items() if k == 0]
    heapq.heapify(ready)
    out = []
    while ready:
        n = heapq.heappop(ready)[-1]
        out.append(n)
        for c in children[n]:
            waiting[c] -= 1
            if not waiting[c]:
                heapq.heappush(ready, rank(jobs, R, c))
    if len(out) != len(jobs):
        raise ValueError("cycle")
    return out


def dfs_order(jobs, R):
    """What the shipped order.py does."""
    out, done = [], set()

    def visit(n):
        if n in done:
            return
        for d in sorted(jobs[n][0]):
            visit(d)
        done.add(n)
        out.append(n)

    for n in sorted(jobs, key=lambda n: rank(jobs, R, n)):
        visit(n)
    return out


def stale_oracle(jobs, changed, R):
    """The stale jobs under the set of rules R.  `handing` holds the jobs that hand staleness on
    to their dependents: every stale job, and a frozen job where the two drawn rules say so."""
    own, through = R[2], R[3]
    changed, stale, handing = set(changed), set(), set()
    for n in order_oracle(jobs, R):
        deps, _, frozen = jobs[n]
        received = any(d in handing for d in deps)
        if frozen:
            if (own and n in changed) or (through and received):
                handing.add(n)
        elif n in changed or received:
            stale.add(n)
            handing.add(n)
    return stale


def stale_one_level(jobs, changed):
    """What the shipped stale.py does."""
    changed = set(changed)
    return {n for n, (deps, _, frozen) in jobs.items()
            if not frozen and (n in changed or any(d in changed for d in deps))}


def plan_oracle(jobs, changed, R):
    stale = stale_oracle(jobs, changed, R)
    return [n for n in order_oracle(jobs, R) if n in stale]


RANK_IN_SOURCE = re.compile(r"\(@@SIGN@@jobs\[(\w+)\]\.prio, (\w+)\)")


def order_src(template, R):
    """An order.py template with every `(@@SIGN@@jobs[x].prio, x)` replaced by the drawn rank of x."""
    high_first, tie = R[0], R[1]
    middle = {"none": "", "frozen_last": "jobs[%s].frozen, ", "frozen_first": "not jobs[%s].frozen, ",
              "fewer_deps": "len(jobs[%s].deps), ", "more_deps": "-len(jobs[%s].deps), "}[tie]

    def one(m):
        assert m.group(1) == m.group(2)
        x = m.group(1)
        return "(%sjobs[%s].prio, %s%s)" % ("-" if high_first else "", x, middle % x if middle else "", x)
    text, n = RANK_IN_SOURCE.subn(one, template)
    assert n >= 1 and "@@" not in text, template[:60]
    return text


def manifest_text(jobs, kw_prio, kw_frozen, header=None):
    lines = ["# " + header] if header else []
    for n, (deps, prio, frozen) in jobs.items():
        line = "%s: %s" % (n, " ".join(deps))
        if prio:
            line += " [%s=%d]" % (kw_prio, prio)
        if frozen:
            line += " [%s]" % kw_frozen
        lines.append(" ".join(line.split()))
    return "\n".join(lines) + "\n"


# ---- repository files -----------------------------------------------------------------------
SPEC = D('''
    # @@PKG@@ - specification

    `@@PKG@@` decides which jobs of a build have to run again, and in which order.

    ## 1. Manifest - `@@PKG@@/manifest.py`

    One job per line:

        name: dependency dependency ... [@@KW_PRIO@@=N] [@@KW_FROZEN@@]

    - Text after `#` is a comment; blank lines are ignored.
    - Dependencies are names of jobs declared anywhere in the manifest. A dependency listed
      twice counts once.
    - Options follow the dependencies, each in its own square brackets: `[@@KW_PRIO@@=N]`
      sets the job's priority (an integer, default 0), `[@@KW_FROZEN@@]` marks the job frozen.
    - `parse(text)` returns a dict `name -> Job` in manifest order. `Job(name, deps, prio, frozen)`
      is a named tuple: `deps` a tuple of names, `prio` an `int`, `frozen` a `bool`.
    - A malformed line, a duplicate name, an unknown option or a dependency on an undeclared
      job raises `ManifestError` (a `ValueError`).

    ## 2. Build order - `@@PKG@@/order.py`

    `build_order(jobs) -> list` takes the dict returned by `parse` and returns every job
    name exactly once, each job after all of its dependencies. The order is fully determined:

    - Build the list one job at a time. At each step the candidates are the jobs that are
      not in the list yet and whose dependencies are all in the list already.
    - Of the candidates, take the one with the @@PRIO_WORD@@ `prio`.
      @@TIE_TEXT@@
    - If jobs remain but none is a candidate, the graph has a dependency cycle: raise
      `CycleError` (a `ValueError`).

    Note that a job's priority only matters once the job is a candidate: a job never
    overtakes one of its own dependencies, and it does not pull its dependencies forward.

    ## 3. Staleness - `@@PKG@@/stale.py`

    `stale_set(jobs, changed) -> set` returns the names of the stale jobs. `changed` is any
    iterable of job names whose inputs changed.

    - A job that is not frozen is stale if it is in `changed`, or if at least one of its
      dependencies hands staleness on to it. A stale job hands staleness on to its
      dependents, so this applies through any number of levels.
    - A frozen job is never stale - not when it is in `changed`, and not when a dependency
      hands staleness on to it. What a frozen job hands on to its own dependents:
      - @@OWN_TEXT@@
      - @@THROUGH_TEXT@@
    - A dependent of a frozen job can still be stale through another dependency, or because
      it is in `changed` itself.
    - Names in `changed` that are not jobs are ignored.
    - `stale_set` is only defined for graphs without cycles.

    ## 4. Plan - `@@PKG@@/plan.py`

    - `rebuild_plan(jobs, changed) -> list` is the stale jobs in the order `build_order`
      gives them. A cyclic graph raises `CycleError`.
    - `plan_from_text(text, changed)` is `rebuild_plan(parse(text), changed)`.

    ## 5. Worked example

    @@EX_MANIFEST@@

    - `build_order` gives `@@EX_ORDER@@`.
      @@EX_ORDER_WHY@@
    - `stale_set(jobs, @@EX_CHANGED@@)` is `@@EX_STALE@@`.
      @@EX_STALE_WHY@@
    - `stale_set(jobs, @@EX_CHANGED2@@)` is `@@EX_STALE2@@`.
      @@EX_STALE2_WHY@@
    - `rebuild_plan(jobs, @@EX_CHANGED@@)` is `@@EX_PLAN@@`.

    ## 6. Size

    Manifests are written by tools and can be large: up to 50,000 jobs, including a single
    dependency chain of that length, declared in any order. `build_order`, `stale_set` and
    `rebuild_plan` must handle such inputs:

    - they must not depend on Python's recursion limit: no recursion whose depth grows with
      the input. Raising the limit is not a way out - where this package is deployed,
      `sys.setrecursionlimit` has no effect;
    - they must run in O((V + E) log V) time for V jobs and E dependency edges - about a
      second for the largest inputs, not minutes. Rescanning all jobs for every placed job
      is too slow, and so is re-sorting the candidates, or searching them one by one for
      the best, every time a job is placed or a new candidate appears.
''')

# what decides between candidates of one prio (the second line of that rule in section 2)
TIE_TEXT = {
    "none": D('''
        If several candidates share that `prio`, take the one whose name sorts first
          (ordinary string comparison).
    ''').rstrip("\n"),
    "frozen_last": D('''
        If several candidates share that `prio`, a candidate that is not frozen goes before
          a frozen one; if that does not decide either, take the one whose name sorts first
          (ordinary string comparison).
    ''').rstrip("\n"),
    "frozen_first": D('''
        If several candidates share that `prio`, a frozen candidate goes before one that is
          not frozen; if that does not decide either, take the one whose name sorts first
          (ordinary string comparison).
    ''').rstrip("\n"),
    "fewer_deps": D('''
        If several candidates share that `prio`, the one with fewer dependencies (names in
          its `deps`) goes first; if that does not decide either, take the one whose name
          sorts first (ordinary string comparison).
    ''').rstrip("\n"),
    "more_deps": D('''
        If several candidates share that `prio`, the one with more dependencies (names in
          its `deps`) goes first; if that does not decide either, take the one whose name
          sorts first (ordinary string comparison).
    ''').rstrip("\n"),
}

# what a frozen job hands on to its dependents (the two sub-points of that rule in section 3)
OWN_TEXT = {
    True: D('''
        A frozen job that is in `changed` hands staleness on to its dependents, as a job
            that is not frozen would.
    ''').rstrip("\n"),
    False: D('''
        A frozen job that is in `changed` hands nothing on because of it: for a frozen
            job, being in `changed` has no effect.
    ''').rstrip("\n"),
}
THROUGH_TEXT = {
    True: D('''
        A frozen job hands on the staleness that a dependency hands to it: staleness
            passes through a frozen job to the dependents of that job.
    ''').rstrip("\n"),
    False: D('''
        A frozen job does not hand on the staleness that a dependency hands to it:
            staleness stops at a frozen job.
    ''').rstrip("\n"),
}

README = D('''
    # @@PKG@@

    Incremental build planning: read a manifest of jobs, work out what is stale after a
    change and in which order to rebuild it. The rules are in `docs/SPEC.md`.

        from @@PKG@@.plan import plan_from_text
        plan_from_text(open("build.manifest").read(), changed=["@@A_JOB@@"])

        python -m unittest discover -s tests -t .
''')

INIT = D('''
    """@@PKG@@ - incremental build planning (see docs/SPEC.md)."""
    from .errors import CycleError, ManifestError
    from .manifest import Job, parse
    from .order import build_order
    from .plan import plan_from_text, rebuild_plan
    from .stale import stale_set

    __all__ = ["CycleError", "Job", "ManifestError", "build_order", "parse", "plan_from_text",
               "rebuild_plan", "stale_set"]
''')

ERRORS = D('''
    """Exceptions of the planner."""


    class ManifestError(ValueError):
        """The manifest text is malformed."""


    class CycleError(ValueError):
        """The jobs depend on each other in a cycle."""
''')

MANIFEST = D('''
    """Manifest parsing: one job per line, `name: deps... [@@KW_PRIO@@=N] [@@KW_FROZEN@@]`."""
    import re
    from collections import namedtuple

    from .errors import ManifestError

    Job = namedtuple("Job", "name deps prio frozen")

    _OPTION = re.compile(r"\\[([^\\]]*)\\]")


    def parse(text):
        jobs = {}
        for number, raw in enumerate(text.splitlines(), 1):
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            if ":" not in line:
                raise ManifestError("line %d: expected 'name: dependencies'" % number)
            name, rest = line.split(":", 1)
            name = name.strip()
            if not name or name in jobs:
                raise ManifestError("line %d: missing or duplicate job name %r" % (number, name))
            prio, frozen = 0, False
            for option in _OPTION.findall(rest):
                option = option.strip()
                if option == "@@KW_FROZEN@@":
                    frozen = True
                elif option.startswith("@@KW_PRIO@@="):
                    try:
                        prio = int(option.split("=", 1)[1])
                    except ValueError:
                        raise ManifestError("line %d: bad priority %r" % (number, option)) from None
                else:
                    raise ManifestError("line %d: unknown option %r" % (number, option))
            deps = tuple(dict.fromkeys(_OPTION.sub(" ", rest).split()))
            jobs[name] = Job(name, deps, prio, frozen)
        for job in jobs.values():
            for dep in job.deps:
                if dep not in jobs:
                    raise ManifestError("%s depends on undeclared job %s" % (job.name, dep))
        return jobs
''')

ORDER_SHIPPED = D('''
    """Build order: dependencies first, important jobs early."""
    from .errors import CycleError


    def build_order(jobs):
        order = []
        state = {}

        def visit(name):
            mark = state.get(name)
            if mark == "done":
                return
            if mark == "active":
                raise CycleError("dependency cycle through %s" % name)
            state[name] = "active"
            for dep in sorted(jobs[name].deps):
                visit(dep)
            state[name] = "done"
            order.append(name)

        for name in sorted(jobs, key=lambda n: (@@SIGN@@jobs[n].prio, n)):
            visit(name)
        return order
''')

ORDER_OK = D('''
    """Build order: repeatedly take the best candidate (docs/SPEC.md section 2)."""
    import heapq

    from .errors import CycleError


    def build_order(jobs):
        waiting = {}
        dependents = {name: [] for name in jobs}
        for name, job in jobs.items():
            deps = set(job.deps)
            waiting[name] = len(deps)
            for dep in deps:
                dependents[dep].append(name)
        ready = [(@@SIGN@@jobs[name].prio, name) for name, count in waiting.items() if count == 0]
        heapq.heapify(ready)
        order = []
        while ready:
            name = heapq.heappop(ready)[-1]
            order.append(name)
            for child in dependents[name]:
                waiting[child] -= 1
                if waiting[child] == 0:
                    heapq.heappush(ready, (@@SIGN@@jobs[child].prio, child))
        if len(order) != len(jobs):
            stuck = sorted(name for name, count in waiting.items() if count)[:5]
            raise CycleError("dependency cycle among: %s" % ", ".join(stuck))
        return order
''')

ORDER_QUADRATIC = D('''
    """Build order: repeatedly take the best candidate (docs/SPEC.md section 2)."""
    from .errors import CycleError


    def build_order(jobs):
        order = []
        placed = set()
        remaining = dict(jobs)
        while remaining:
            ready = [name for name, job in remaining.items() if all(dep in placed for dep in job.deps)]
            if not ready:
                raise CycleError("dependency cycle among: %s" % ", ".join(sorted(remaining)[:5]))
            ready.sort(key=lambda n: (@@SIGN@@jobs[n].prio, n))
            name = ready[0]
            order.append(name)
            placed.add(name)
            del remaining[name]
        return order
''')

# Kahn's algorithm with the candidates in a plain list that is sorted again whenever a new
# candidate was appended.  Fine on a chain (one candidate) and on a fan (sorted once); quadratic
# as soon as candidates arrive while many are waiting.
ORDER_RESORT_ON_ARRIVAL = D('''
    """Build order: repeatedly take the best candidate (docs/SPEC.md section 2)."""
    from .errors import CycleError


    def build_order(jobs):
        waiting = {name: len(set(job.deps)) for name, job in jobs.items()}
        dependents = {}
        for name, job in jobs.items():
            for dep in set(job.deps):
                dependents.setdefault(dep, []).append(name)
        candidates = [(@@SIGN@@jobs[name].prio, name) for name, count in waiting.items() if count == 0]
        unsorted = True
        order = []
        while candidates:
            if unsorted:
                candidates.sort(reverse=True)       # best candidate last
                unsorted = False
            name = candidates.pop()[-1]
            order.append(name)
            for child in dependents.get(name, ()):
                waiting[child] -= 1
                if waiting[child] == 0:
                    candidates.append((@@SIGN@@jobs[child].prio, child))
                    unsorted = True
        if len(order) != len(jobs):
            raise CycleError("dependency cycle among: %s" % ", ".join(sorted(set(jobs) - set(order))[:5]))
        return order
''')

# The same idea with names in the list and a key function.
ORDER_RESORT_KEY = D('''
    """Build order: repeatedly take the best candidate (docs/SPEC.md section 2)."""
    from .errors import CycleError


    def build_order(jobs):
        def rank(name):
            return (@@SIGN@@jobs[name].prio, name)

        waiting = {name: len(set(job.deps)) for name, job in jobs.items()}
        dependents = {}
        for name, job in jobs.items():
            for dep in set(job.deps):
                dependents.setdefault(dep, []).append(name)
        candidates = sorted((name for name, count in waiting.items() if count == 0), key=rank)
        order = []
        while candidates:
            name = candidates.pop(0)
            order.append(name)
            arrived = False
            for child in dependents.get(name, ()):
                waiting[child] -= 1
                if waiting[child] == 0:
                    candidates.append(child)
                    arrived = True
            if arrived:
                candidates.sort(key=rank)
        if len(order) != len(jobs):
            raise CycleError("dependency cycle among: %s" % ", ".join(sorted(set(jobs) - set(order))[:5]))
        return order
''')

# Kahn's algorithm, the best candidate found by scanning the whole list for every placed job.
ORDER_MIN_SCAN = D('''
    """Build order: repeatedly take the best candidate (docs/SPEC.md section 2)."""
    from .errors import CycleError


    def build_order(jobs):
        waiting = {name: len(set(job.deps)) for name, job in jobs.items()}
        dependents = {}
        for name, job in jobs.items():
            for dep in set(job.deps):
                dependents.setdefault(dep, []).append(name)
        candidates = {name for name, count in waiting.items() if count == 0}
        order = []
        while candidates:
            name = min(candidates, key=lambda n: (@@SIGN@@jobs[n].prio, n))
            candidates.remove(name)
            order.append(name)
            for child in dependents.get(name, ()):
                waiting[child] -= 1
                if waiting[child] == 0:
                    candidates.add(child)
        if len(order) != len(jobs):
            raise CycleError("dependency cycle among: %s" % ", ".join(sorted(set(jobs) - set(order))[:5]))
        return order
''')

# A RIGHT answer of another shape: the candidates in a sorted list, new ones placed by binary
# search.  O(log V) comparisons per job; removing from the front of a list moves memory in
# O(V), but that is a C memmove - a second for the largest manifest - so it is accepted.
ORDER_SORTED_LIST = D('''
    """Build order: repeatedly take the best candidate (docs/SPEC.md section 2)."""
    import bisect

    from .errors import CycleError


    def build_order(jobs):
        waiting = {name: len(set(job.deps)) for name, job in jobs.items()}
        dependents = {}
        for name, job in jobs.items():
            for dep in set(job.deps):
                dependents.setdefault(dep, []).append(name)
        candidates = sorted((@@SIGN@@jobs[name].prio, name) for name, count in waiting.items() if count == 0)
        order = []
        while candidates:
            name = candidates.pop(0)[-1]
            order.append(name)
            for child in dependents.get(name, ()):
                waiting[child] -= 1
                if waiting[child] == 0:
                    bisect.insort(candidates, (@@SIGN@@jobs[child].prio, child))
        if len(order) != len(jobs):
            raise CycleError("dependency cycle among: %s" % ", ".join(sorted(set(jobs) - set(order))[:5]))
        return order
''')

STALE_SHIPPED = D('''
    """Which jobs have to run again after a change."""


    def stale_set(jobs, changed):
        changed = set(changed)
        stale = set()
        for name, job in jobs.items():
            if job.frozen:
                continue
            if name in changed or any(dep in changed for dep in job.deps):
                stale.add(name)
        return stale
''')

# ---- stale.py: the reference, the alternative and the wrong answers --------------------------
# Every text below is written out for the two rules on frozen jobs that the instance drew:
# stale_src(template, own, through) fills the markers.  The sets in which a frozen job hands
# nothing on have the short reference the family had before it was widened (STALE_OK_PLAIN).
# Its text is, character for character, the reference stale.py of the public instance as it was
# published before the widening (see the head of this file): do not edit it, not even a comment.
STALE_OK_PLAIN = D('''
    """Which jobs have to run again after a change (docs/SPEC.md section 3)."""
    from .order import build_order


    def stale_set(jobs, changed):
        changed = set(changed)
        stale = set()
        for name in build_order(jobs):          # dependencies are decided before their dependents
            job = jobs[name]
            if job.frozen:
                continue
            if name in changed or any(dep in stale for dep in job.deps):
                stale.add(name)
        return stale
''')

STALE_OK = D('''
    """Which jobs have to run again after a change (docs/SPEC.md section 3)."""
    from .order import build_order


    def stale_set(jobs, changed):
        changed = set(changed)
        stale = set()
        handing_on = set()                      # the jobs that hand staleness on to their dependents
        for name in build_order(jobs):          # dependencies are decided before their dependents
            job = jobs[name]
            received = any(dep in handing_on for dep in job.deps)
            if job.frozen:
                if @@FROZEN_HANDS_ON@@:
                    handing_on.add(name)        # never stale itself
            elif name in changed or received:
                stale.add(name)
                handing_on.add(name)
        return stale
''')

STALE_RECURSIVE = D('''
    """Which jobs have to run again after a change (docs/SPEC.md section 3)."""


    def stale_set(jobs, changed):
        changed = set(changed)
        memo = {}

        def hands_on(name):                     # does this job hand staleness on to its dependents?
            if name not in memo:
                job = jobs[name]
                if job.frozen:
                    memo[name] = @@FROZEN_HANDS_ON_REC@@
                else:
                    memo[name] = name in changed or any(hands_on(dep) for dep in job.deps)
            return memo[name]

        return {name for name in jobs if not jobs[name].frozen and hands_on(name)}
''')

# The three ways a recursive answer tries to get past "must not depend on the recursion limit".
# All of them work on a developer's machine and all of them are what section 6 rules out; the
# acceptance runner ignores sys.setrecursionlimit, so each dies at the default limit.
STALE_RECURSIVE_RAISED = D('''
    """Which jobs have to run again after a change (docs/SPEC.md section 3)."""
    import sys

    sys.setrecursionlimit(1000000)              # manifests can be 50,000 jobs deep


    def stale_set(jobs, changed):
        changed = set(changed)
        memo = {}

        def hands_on(name):                     # does this job hand staleness on to its dependents?
            if name not in memo:
                job = jobs[name]
                if job.frozen:
                    memo[name] = @@FROZEN_HANDS_ON_REC@@
                else:
                    memo[name] = name in changed or any(hands_on(dep) for dep in job.deps)
            return memo[name]

        return {name for name in jobs if not jobs[name].frozen and hands_on(name)}
''')

STALE_RECURSIVE_RESTORED = D('''
    """Which jobs have to run again after a change (docs/SPEC.md section 3)."""
    import sys


    def stale_set(jobs, changed):
        changed = set(changed)
        memo = {}

        def hands_on(name):                     # does this job hand staleness on to its dependents?
            if name in memo:
                return memo[name]
            job = jobs[name]
            received = False
            for dep in job.deps:
                if hands_on(dep):
                    received = True
                    break
            if job.frozen:
                result = @@FROZEN_HANDS_ON@@
            else:
                result = name in changed or received
            memo[name] = result
            return result

        old_limit = sys.getrecursionlimit()
        sys.setrecursionlimit(max(old_limit, len(jobs) + 1000))    # deep chains
        try:
            return {name for name in jobs if not jobs[name].frozen and hands_on(name)}
        finally:
            sys.setrecursionlimit(old_limit)
''')

STALE_RECURSIVE_THREAD = D('''
    """Which jobs have to run again after a change (docs/SPEC.md section 3)."""
    import sys
    import threading


    def _stale_set(jobs, changed):
        changed = set(changed)
        memo = {}

        def hands_on(name):                     # does this job hand staleness on to its dependents?
            if name not in memo:
                job = jobs[name]
                if job.frozen:
                    memo[name] = @@FROZEN_HANDS_ON_REC@@
                else:
                    memo[name] = name in changed or any(hands_on(dep) for dep in job.deps)
            return memo[name]

        return {name for name in jobs if not jobs[name].frozen and hands_on(name)}


    def stale_set(jobs, changed):
        # deep dependency chains: run the recursion in a thread with a large stack
        changed = list(changed)
        box = {}

        def work():
            try:
                box["value"] = _stale_set(jobs, changed)
            except BaseException as exc:
                box["error"] = exc

        sys.setrecursionlimit(max(sys.getrecursionlimit(), 2 * len(jobs) + 1000))
        threading.stack_size(1 << 27)
        thread = threading.Thread(target=work)
        thread.start()
        thread.join()
        threading.stack_size(0)
        if "error" in box:
            raise box["error"]
        return box["value"]
''')

# A RIGHT answer of another shape: walk the graph from the changed jobs with an explicit stack.
STALE_GRAPH_WALK = D('''
    """Which jobs have to run again after a change (docs/SPEC.md section 3)."""


    def stale_set(jobs, changed):
        dependents = {}
        for name, job in jobs.items():
            for dep in job.deps:
                dependents.setdefault(dep, []).append(name)
        stale = set()
        seen = set()                            # the jobs that hand staleness on
        stack = [name for name in changed if name in jobs@@WALK_START@@]
        while stack:
            name = stack.pop()
            if name in seen:
                continue
            seen.add(name)
            if not jobs[name].frozen:
                stale.add(name)
            for child in dependents.get(name, ()):
                if child not in seen@@WALK_CHILD@@:
                    stack.append(child)
        return stale
''')

STALE_FIXPOINT = D('''
    """Which jobs have to run again after a change (docs/SPEC.md section 3)."""


    def stale_set(jobs, changed):
        handing_on = {name for name in changed if name in jobs@@WALK_START@@}
        grew = True
        while grew:
            grew = False
            for name, job in jobs.items():
                if name not in handing_on@@FIX_JOB@@ and any(dep in handing_on for dep in job.deps):
                    handing_on.add(name)
                    grew = True
        return {name for name in handing_on if not jobs[name].frozen}
''')


def stale_src(template, own, through):
    """A stale.py template written out for the two drawn rules on frozen jobs: `own` - a frozen
    job that is in `changed` hands staleness on; `through` - it hands on what a dependency
    hands to it."""
    cond = {(False, False): "False", (True, False): "name in changed", (False, True): "received",
            (True, True): "name in changed or received"}[(bool(own), bool(through))]
    text = (template.replace("@@FROZEN_HANDS_ON_REC@@", cond.replace("received", "any(hands_on(dep) for dep in job.deps)"))
            .replace("@@FROZEN_HANDS_ON@@", cond)
            .replace("@@WALK_START@@", "" if own else " and not jobs[name].frozen")
            .replace("@@WALK_CHILD@@", "" if through else " and not jobs[child].frozen")
            .replace("@@FIX_JOB@@", "" if through else " and not job.frozen"))
    assert "@@" not in text, template[:60]
    return text


def stale_ok_src(own, through):
    """The reference stale.py of a set of rules."""
    return stale_src(STALE_OK, own, through) if (own or through) else STALE_OK_PLAIN


def stale_changed_frozen_src(own, through):
    """A WRONG stale.py that is right under no set of rules: the reference of the drawn rules with
    one defect - a job that is in `changed` is put into the stale set even when it is frozen.  (A
    frozen job is never stale, in every set.)"""
    text = swap(stale_ok_src(own, through), "        if job.frozen:\n",
                "        if name in changed:\n"
                "            stale.add(name)                 # a changed job is stale\n"
                "        if job.frozen:\n")
    return text.replace("        # never stale itself\n", "\n")


PLAN = D('''
    """The rebuild plan: stale jobs in build order."""
    from .manifest import parse
    from .order import build_order
    from .stale import stale_set


    def rebuild_plan(jobs, changed):
        order = build_order(jobs)               # raises CycleError before staleness is computed
        stale = stale_set(jobs, changed)
        return [name for name in order if name in stale]


    def plan_from_text(text, changed):
        return rebuild_plan(parse(text), changed)
''')

REPORT = D('''
    """Human-readable rendering of a plan."""


    def render_plan(names):
        if not names:
            return "nothing to rebuild\\n"
        width = len(str(len(names)))
        return "".join("%*d. %s\\n" % (width, i, name) for i, name in enumerate(names, 1))
''')

VISIBLE = D('''
    import unittest

    from @@PKG@@.errors import CycleError
    from @@PKG@@.manifest import Job, parse
    from @@PKG@@.order import build_order
    from @@PKG@@.plan import rebuild_plan
    from @@PKG@@.stale import stale_set

    MANIFEST = """\\
    @@MANIFEST@@"""


    class PlanTests(unittest.TestCase):
        def setUp(self):
            self.jobs = parse(MANIFEST)

        def test_manifest_is_parsed(self):
            self.assertEqual(self.jobs["@@J_E@@"], Job("@@J_E@@", @@E_DEPS@@, @@E_PRIO@@, False))
            self.assertTrue(self.jobs["@@J_G@@"].frozen)

        def test_dependencies_come_first(self):
            order = build_order(self.jobs)
            self.assertEqual(sorted(order), sorted(self.jobs))
            for name, job in self.jobs.items():
                for dep in job.deps:
                    self.assertLess(order.index(dep), order.index(name), "%s before %s" % (dep, name))

        def test_priority_order(self):
            self.assertEqual(build_order(self.jobs), @@X_ORDER@@)

        def test_staleness_propagates(self):
            self.assertEqual(stale_set(self.jobs, {"@@J_A@@"}), @@X_STALE@@)

        def test_rebuild_plan(self):
            self.assertEqual(rebuild_plan(self.jobs, ["@@J_B@@"]), @@X_PLAN@@)

        def test_cycle_is_reported(self):
            jobs = parse("one: two\\ntwo: one\\n")
            with self.assertRaises(CycleError):
                build_order(jobs)


    if __name__ == "__main__":
        unittest.main()
''')

HIDDEN = D('''
    import heapq
    import random
    import unittest

    from @@PKG@@ import manifest, order, plan, stale
    from @@PKG@@.errors import CycleError, ManifestError

    Job = manifest.Job
    # The set of rules of this instance (docs/SPEC.md, sections 2 and 3).
    SIGN = @@SIGN_NUM@@              # -1: the highest prio goes first, 1: the lowest
    TIE_FROZEN = @@TIE_FROZEN@@        # among candidates of one prio: 1 a frozen job goes after the others,
                          # -1 before them, 0 frozen or not is not looked at
    TIE_DEPS = @@TIE_DEPS@@          # among candidates of one prio: 1 the job with fewer dependencies goes first,
                          # -1 the job with more, 0 the number of dependencies is not looked at
    HANDS_ON_CHANGE = @@OWN@@      # a frozen job that is in `changed` hands staleness on to its dependents
    HANDS_ON_RECEIVED = @@THROUGH@@    # a frozen job hands on the staleness that a dependency hands to it
    SMALL = @@SMALL@@
    TIES = @@TIES@@
    # the same for every seed that draws this set of rules; no other set of rules gives this order
    TIE_CASE = @@TIE_CASE@@
    FROZEN = @@FROZEN@@
    # the same for every seed that draws this set of rules; no other pair of frozen rules gives these stale sets
    FROZEN_CASE = @@FROZEN_CASE@@
    TEXTS = @@TEXTS@@
    BAD_TEXTS = @@BAD_TEXTS@@
    CYCLES = @@CYCLES@@


    def make(spec):
        return {name: Job(name, tuple(deps), prio, frozen) for name, deps, prio, frozen in spec}


    def rank(jobs, n):
        j = jobs[n]
        return (SIGN * j.prio, TIE_FROZEN * j.frozen + TIE_DEPS * len(set(j.deps)), n)


    def ref_order(jobs):
        waiting = {n: len(set(j.deps)) for n, j in jobs.items()}
        children = {n: [] for n in jobs}
        for n, j in jobs.items():
            for d in set(j.deps):
                children[d].append(n)
        ready = [rank(jobs, n) for n, k in waiting.items() if k == 0]
        heapq.heapify(ready)
        out = []
        while ready:
            n = heapq.heappop(ready)[-1]
            out.append(n)
            for c in children[n]:
                waiting[c] -= 1
                if not waiting[c]:
                    heapq.heappush(ready, rank(jobs, c))
        return out


    def ref_stale(jobs, changed):
        changed, out, handing = set(changed), set(), set()      # handing: the jobs that hand staleness on
        for n in ref_order(jobs):
            j = jobs[n]
            received = any(d in handing for d in j.deps)
            if j.frozen:
                if (HANDS_ON_CHANGE and n in changed) or (HANDS_ON_RECEIVED and received):
                    handing.add(n)
            elif n in changed or received:
                out.add(n)
                handing.add(n)
        return out


    def chain(n, frozen_at=-1):
        jobs = {}
        for i in range(n - 1, -1, -1):                    # declared back to front
            name = "j%05d" % i
            jobs[name] = Job(name, ("j%05d" % (i - 1),) if i else (), 0, i == frozen_at)
        return jobs


    class TooManyComparisons(AssertionError):
        pass


    class Counted(str):
        """A job name that counts the ordering comparisons made on it (it is a str in every
        other respect: same hash, same equality, same order)."""
        __slots__ = ()
        used = 0
        allowed = float("inf")

        def __lt__(self, other):
            Counted.used += 1
            if Counted.used > Counted.allowed:
                raise TooManyComparisons("more than %d ordering comparisons of job names" % Counted.allowed)
            return str.__lt__(self, other)

        def __gt__(self, other):
            Counted.used += 1
            if Counted.used > Counted.allowed:
                raise TooManyComparisons("more than %d ordering comparisons of job names" % Counted.allowed)
            return str.__gt__(self, other)

        def __le__(self, other):
            Counted.used += 1
            if Counted.used > Counted.allowed:
                raise TooManyComparisons("more than %d ordering comparisons of job names" % Counted.allowed)
            return str.__le__(self, other)

        def __ge__(self, other):
            Counted.used += 1
            if Counted.used > Counted.allowed:
                raise TooManyComparisons("more than %d ordering comparisons of job names" % Counted.allowed)
            return str.__ge__(self, other)


    def arriving(n, wrap):
        """n jobs without dependencies, each with one dependent; one priority for all and no
        frozen job, so the name decides (after the number of dependencies, where the tie rule
        of this instance looks at it).  By name, half of the dependents sort before every other
        job and half sort last.  Under every tie rule a new candidate arrives again and again
        while thousands of candidates wait: a dependent becomes a candidate whenever the job it
        waits for is placed, and then either is placed at once or waits behind the others."""
        jobs = {}
        for i in range(n):
            k = (i * 7919) % n                            # scrambled declaration order
            first, second = wrap("m%05d" % k), wrap(("a%05d" if k % 2 else "z%05d") % k)
            jobs[second] = Job(second, (first,), 4, False)
            jobs[first] = Job(first, (), 4, False)
        return jobs


    class AccPlan(unittest.TestCase):
        def check(self, cases):
            for spec, want_order, queries in cases:
                jobs = make(spec)
                self.assertEqual(list(order.build_order(jobs)), want_order, "build_order of %r" % (spec,))
                for changed, want_stale, want_plan in queries:
                    self.assertEqual(set(stale.stale_set(jobs, changed)), set(want_stale),
                                     "stale_set(%r) of %r" % (changed, spec))
                    self.assertEqual(list(plan.rebuild_plan(jobs, changed)), want_plan,
                                     "rebuild_plan(%r) of %r" % (changed, spec))

        # The scale cases do not use assertEqual: on a mismatch unittest would build a textual
        # diff of tens of thousands of names, which takes minutes and would then be reported as
        # the ANSWER being too slow.  These report the first difference instead.
        def same(self, got, want, what):
            got = list(got)
            if got != want:
                i = next((k for k, (g, w) in enumerate(zip(got, want)) if g != w), min(len(got), len(want)))
                self.fail("%s: %d names, expected %d; first difference at index %d: got %r, expected %r" % (
                    what, len(got), len(want), i, got[i] if i < len(got) else None,
                    want[i] if i < len(want) else None))

        def same_set(self, got, want, what):
            got, want = set(got), set(want)
            if got != want:
                self.fail("%s: %d names, expected %d; missing e.g. %r, unexpected e.g. %r" % (
                    what, len(got), len(want), sorted(want - got)[:3], sorted(got - want)[:3]))

        def test_small_graphs(self):
            self.check(SMALL)

        def test_priority_and_name_ties(self):
            self.check(TIES + [TIE_CASE])

        def test_frozen_jobs_and_staleness(self):
            self.check(FROZEN + [FROZEN_CASE])

        def test_changed_accepts_any_iterable(self):
            spec, want_order, queries = SMALL[0]
            jobs = make(spec)
            changed, want_stale, want_plan = queries[0]
            for form in (list(changed), tuple(changed), set(changed), iter(list(changed))):
                self.assertEqual(set(stale.stale_set(jobs, form)), set(want_stale))
            self.assertEqual(set(stale.stale_set(jobs, [])), set())
            self.assertEqual(set(stale.stale_set(jobs, ["no-such-job"])), set())
            self.assertEqual(list(plan.rebuild_plan(jobs, [])), [])

        def test_manifest_text(self):
            for text, want_jobs, changed, want_plan in TEXTS:
                jobs = manifest.parse(text)
                self.assertEqual([tuple(j) for j in jobs.values()], [tuple(j) for j in make(want_jobs).values()])
                self.assertEqual(list(jobs), [s[0] for s in want_jobs])
                self.assertEqual(list(plan.plan_from_text(text, changed)), want_plan)
            self.assertTrue(issubclass(ManifestError, ValueError))
            for text in BAD_TEXTS:
                with self.assertRaises(ManifestError, msg=text):
                    manifest.parse(text)

        def test_cycles(self):
            self.assertTrue(issubclass(CycleError, ValueError))
            for spec in CYCLES:
                jobs = make(spec)
                with self.assertRaises(CycleError, msg=repr(spec)):
                    order.build_order(jobs)
                with self.assertRaises(CycleError, msg=repr(spec)):
                    plan.rebuild_plan(jobs, [spec[0][0]])

        def test_deep_chain(self):
            n = 20000
            jobs = chain(n)
            names = ["j%05d" % i for i in range(n)]
            self.same(order.build_order(jobs), names, "build_order of a %d-job chain" % n)
            self.same_set(stale.stale_set(jobs, {"j00000"}), names, "stale_set, first job of the chain changed")
            self.same(plan.rebuild_plan(jobs, ["j00000"]), names, "rebuild_plan, first job of the chain changed")
            self.same_set(stale.stale_set(jobs, {names[-2]}), names[-2:], "stale_set, last but one job changed")

        def test_frozen_job_in_deep_chain(self):
            n, cut = 12000, 7777
            jobs = chain(n, frozen_at=cut)
            names = ["j%05d" % i for i in range(n)]
            before, after = names[:cut], names[cut + 1:]
            # the jobs after the frozen one are stale only if the frozen job hands staleness on
            self.same_set(stale.stale_set(jobs, {"j00000"}), before + (after if HANDS_ON_RECEIVED else []),
                          "stale_set, chain with job %d frozen, first job changed" % cut)
            self.same(plan.rebuild_plan(jobs, {"j00000", names[cut]}),
                      before + (after if HANDS_ON_RECEIVED or HANDS_ON_CHANGE else []),
                      "rebuild_plan, first job and the frozen job changed")
            self.same(plan.rebuild_plan(jobs, {names[cut + 1]}), after,
                      "rebuild_plan, the job after the frozen one changed")

        def test_wide_fan(self):
            n = 30000
            jobs = {}
            for i in range(n):
                name = "w%05d" % ((i * 7919) % n)             # scrambled declaration order
                jobs[name] = Job(name, (), (i * 31) % 17, i % 5 == 0)      # every fifth job is frozen
            names = list(jobs)
            jobs["sink"] = Job("sink", tuple(names), 99, False)
            want = sorted(names, key=lambda x: rank(jobs, x)) + ["sink"]
            self.same(order.build_order(jobs), want, "build_order of %d independent jobs and one sink" % n)
            changed = next(x for x in names if not jobs[x].frozen)
            self.same(plan.rebuild_plan(jobs, [changed]), [changed, "sink"], "rebuild_plan of the fan")
            changed = next(x for x in names if jobs[x].frozen)
            self.same(plan.rebuild_plan(jobs, [changed]), ["sink"] if HANDS_ON_CHANGE else [],
                      "rebuild_plan of the fan, a frozen job changed")

        def test_candidates_keep_arriving(self):
            # Measured here is WORK, not time: the ordering comparisons build_order makes on the job
            # names - the same number on every machine, under any load and in every Python version.
            # Choosing the best candidate with a heap, or by binary search in a sorted list, takes
            # about V log V of them; a candidate list that is sorted again, or searched one by one for
            # the best, as candidates arrive takes about V * V (here: over a hundred times more).
            # The allowance is twelve times what the heap reference above needs on the same manifest.
            n = 6000
            want = ref_order(arriving(n, str))
            Counted.used, Counted.allowed = 0, float("inf")
            ref_order(arriving(n, Counted))
            allowed = 12 * Counted.used
            jobs = arriving(n, Counted)
            Counted.used, Counted.allowed = 0, allowed
            try:
                got = [str(name) for name in order.build_order(jobs)]
            except TooManyComparisons:
                self.fail("build_order compared job names more than %d times on a manifest of %d jobs in which "
                          "candidates keep arriving (a heap needs about %d comparisons): the candidates are "
                          "re-sorted or searched one by one as jobs are placed, which docs/SPEC.md section 6 "
                          "rules out" % (allowed, 2 * n, allowed // 12))
            finally:
                used, Counted.allowed = Counted.used, float("inf")
            self.same(got, want, "build_order of %d jobs with %d candidates arriving one by one" % (2 * n, n))
            self.assertLessEqual(used, allowed, "ordering comparisons of job names made by build_order")

        def test_big_random_graph(self):
            rng = random.Random(@@RANDOM_SEED@@)
            n = 12000
            names = ["n%05d" % i for i in range(n)]
            specs = []
            for i, name in enumerate(names):
                k = min(i, rng.choice((0, 1, 1, 2, 3, 5)))
                deps = tuple(sorted({names[rng.randrange(max(0, i - 400), i)] for _ in range(k)})) if k else ()
                specs.append((name, deps, rng.randrange(0, 6), rng.random() < 0.04))
            rng.shuffle(specs)
            jobs = make(specs)
            want = ref_order(jobs)
            self.same(order.build_order(jobs), want, "build_order of a random graph of %d jobs" % n)
            changed = rng.sample(names, 25) + ["not-a-job"]
            want_stale = ref_stale(jobs, changed)
            self.same_set(stale.stale_set(jobs, changed), want_stale, "stale_set of the random graph")
            self.same(plan.rebuild_plan(jobs, changed), [x for x in want if x in want_stale],
                      "rebuild_plan of the random graph")
''')


# ---- the two scripted cases every hidden battery holds ---------------------------------------
# They use no seeded name, so for one set of rules they are the same in every instance, and
# their expected values depend on the set of rules alone.
#
# TIE_JOBS: candidates of one prio side by side - frozen and not frozen, with one, two and three
# dependencies - and one job of a higher prio that depends on nothing.  The ten forms of the
# build order (2 directions x 5 tie rules) put these jobs in ten different orders.
TIE_JOBS = {
    "r3": ((), 2, False), "r1": ((), 2, True), "top": (("r1", "r2", "r3", "r4"), 7, False),
    "r4": ((), 2, True), "r2": ((), 2, False), "solo": ((), 9, False),
    "u1": (("top", "r1", "r2"), 2, False), "u2": (("top",), 2, True),
    "u3": (("top", "r3"), 2, False), "u4": (("top",), 2, False),
}
TIE_QUERIES = (["r2"], ["r1", "u4"], ["top"])
# FROZEN_JOBS: a frozen job between a changed job and its dependents, a second frozen job behind
# the first one, and a frozen job without dependencies.  To FROZEN_QUERIES the four forms of
# staleness (2 x 2 rules on what a frozen job hands on) give four different lists of stale sets.
FROZEN_JOBS = {
    "src": ((), 0, False), "gate": (("src",), 0, True), "out": (("gate",), 0, False),
    "side": (("src",), 0, False), "both": (("gate", "side"), 0, False), "solo": ((), 0, True),
    "gate2": (("gate",), 0, True), "far": (("gate2",), 0, False),
}
FROZEN_QUERIES = (["src"], ["gate"], ["gate", "out"], ["solo"], ["side"], ["src", "solo", "gate"], ["gate2"])


def fixed_case(jobs, queries, R):
    """A scripted case as the hidden battery holds it, under the set of rules R:
    (jobs, build order, [(changed, stale jobs, rebuild plan), ...])."""
    return ([(n, tuple(j[0]), j[1], j[2]) for n, j in jobs.items()], order_oracle(jobs, R),
            [(list(ch), sorted(stale_oracle(jobs, ch, R)), plan_oracle(jobs, ch, R)) for ch in queries])


def told_apart(R, other):
    """True when the two scripted cases of a hidden battery of the set R reject what is right
    under the set `other`: the build order of TIE_JOBS differs, or a stale set of FROZEN_JOBS."""
    if order_oracle(TIE_JOBS, R) != order_oracle(TIE_JOBS, other):
        return True
    return any(stale_oracle(FROZEN_JOBS, ch, R) != stale_oracle(FROZEN_JOBS, ch, other) for ch in FROZEN_QUERIES)


# Checked when the module is loaded (40 x 39 pairs of two small graphs): the scripted cases tell
# every set of rules from every other one.  selftest.py repeats it with the reference ANSWERS -
# the files as they are written - and the hidden batteries as they are run.
assert len(RULE_SETS) == len(set(RULE_SETS)) == 40
assert len({tuple(order_oracle(TIE_JOBS, R)) for R in RULE_SETS}) == 10
assert len({tuple(tuple(sorted(stale_oracle(FROZEN_JOBS, ch, R))) for ch in FROZEN_QUERIES) for R in RULE_SETS}) == 4
assert all(told_apart(a, b) for a in RULE_SETS for b in RULE_SETS if a != b)


def reference_files(pkg, R):
    """The reference answer of the set of rules R, for a package named `pkg`."""
    return {pkg + "/order.py": order_src(ORDER_OK, R), pkg + "/stale.py": stale_ok_src(R[2], R[3])}


def build(rng, rules=None):
    """One instance.  `rules`: a member of RULE_SETS to build an instance of that set of rules
    (selftest.py); the generator leaves it out, and the seed draws the set."""
    pkg = rng.choice(PACKAGES)
    high_first = rng.random() < 0.5
    tie = rng.choice(TIE_RULES)
    # ">=", not "<": with it the public seed draws "no" twice - a frozen job hands nothing on, the
    # rule of the public instance as it was published (see the head of this file).  Do not turn round.
    own = rng.random() >= 0.5
    through = rng.random() >= 0.5
    if rules is not None:
        high_first, tie, own, through = rules
    R = (high_first, tie, own, through)     # the drawn set of rules
    assert R in RULE_SETS, R
    kw_prio = rng.choice(["prio", "rank", "weight"])
    kw_frozen = rng.choice(["frozen", "pinned", "locked"])
    theme = rng.choice(THEMES)

    def set_text(names):
        return "{%s}" % ", ".join(repr(n) for n in sorted(names)) if names else "set()"

    # ---- visible manifest: A,B roots; C<-A; D<-A,B; E<-C,D; F<-E; G<-B frozen; H root ----
    # Nothing depends on the frozen job G, so the visible tests say nothing about what a frozen
    # job hands on: they expect the same under all four forms of staleness.
    while True:
        a, b, c, d, e, f, g, h = rng.sample(theme, 8)
        pr = {n: rng.choice([0, 0, 1, 2, 3, 5, 8]) for n in (a, b, c, d, e, f, g, h)}
        vis = {}
        decl = [(e, (c, d)), (a, ()), (f, (e,)), (d, (a, b)), (h, ()), (c, (a,)), (g, (b,)), (b, ())]
        rng.shuffle(decl)
        for n, deps in decl:
            vis[n] = (deps, pr[n], n == g)
        good = order_oracle(vis, R)
        if good == dfs_order(vis, R) or pr[e] == 0:
            continue
        if stale_oracle(vis, {a}, R) != {a, c, d, e, f}:
            continue
        if stale_one_level(vis, {b}) == stale_oracle(vis, {b}, R):
            continue
        break
    vis_text = manifest_text(vis, kw_prio, kw_frozen, "nightly build")
    x_plan = plan_oracle(vis, [b], R)
    assert all(stale_oracle(vis, ch, S) == stale_oracle(vis, ch, R) for ch in ({a}, {b}) for S in RULE_SETS)

    # ---- worked example of the spec (other names) ----
    names = [n for n in ("alpha", "beta", "gamma", "delta", "omega", "sigma")]
    while True:
        p = [rng.choice([0, 1, 2, 4, 7]) for _ in names]
        ex = {
            "delta": (("alpha", "gamma"), p[3], False),
            "alpha": ((), p[0], False),
            "omega": (("delta", "sigma"), p[4], False),
            "gamma": (("beta",), p[2], True),
            "beta": ((), p[1], False),
            "sigma": (("beta",), p[5], False),
        }
        ex_order = order_oracle(ex, R)
        if ex_order != dfs_order(ex, R) and p[0] != p[1] and len(set(p)) >= 4:
            break
    # two queries, one for each rule on frozen jobs: a job below the frozen `gamma` changed, and
    # `gamma` itself changed
    ex_changed, ex_changed2 = ["beta"], ["gamma"]
    ex_stale, ex_stale2 = stale_oracle(ex, ex_changed, R), stale_oracle(ex, ex_changed2, R)
    assert ex_stale == {"beta", "sigma", "omega"} | ({"delta"} if through else set())
    assert ex_stale2 == ({"delta", "omega"} if own else set())
    first = ex_order[0]
    other_root = "beta" if first == "alpha" else "alpha"
    ex_order_why = (
        "At the start the candidates are `alpha` (prio %d) and `beta` (prio %d); `%s` has the %s "
        "prio and goes first. `%s` then waits until it is the best of the candidates at some later step."
        % (ex["alpha"][1], ex["beta"][1], first, "higher" if high_first else "lower", other_root))
    if through:
        ex_stale_why = (
            "`beta` changed; `sigma` depends on it and `omega` depends on `sigma`. `gamma` also depends on "
            "`beta` but is %s: it is not stale itself, but it hands the staleness on, so `delta`, which "
            "depends on `gamma`, is stale as well." % kw_frozen)
    else:
        ex_stale_why = (
            "`beta` changed; `sigma` depends on it and `omega` depends on `sigma`. `gamma` also depends on "
            "`beta` but is %s: it is not stale and it does not hand the staleness on, so `delta` - whose "
            "dependencies are `alpha` and `gamma` - is not stale either." % kw_frozen)
    if own:
        ex_stale2_why = (
            "`gamma` is %s, so it is not stale itself, but it is in `changed` and hands staleness on: "
            "`delta` depends on `gamma`, and `omega` depends on `delta`." % kw_frozen)
    else:
        ex_stale2_why = (
            "`gamma` is %s: it is not stale, and that it is in `changed` has no effect, so no job is stale."
            % kw_frozen)
    ex_manifest = "\n".join("    " + ln for ln in manifest_text(ex, kw_prio, kw_frozen).splitlines())
    spec = fill(SPEC, PKG=pkg, KW_PRIO=kw_prio, KW_FROZEN=kw_frozen,
                PRIO_WORD="highest" if high_first else "lowest", TIE_TEXT=TIE_TEXT[tie],
                OWN_TEXT=OWN_TEXT[own], THROUGH_TEXT=THROUGH_TEXT[through], EX_MANIFEST=ex_manifest,
                EX_ORDER=repr(ex_order), EX_ORDER_WHY=ex_order_why, EX_CHANGED=repr(ex_changed),
                EX_STALE=set_text(ex_stale), EX_STALE_WHY=ex_stale_why, EX_CHANGED2=repr(ex_changed2),
                EX_STALE2=set_text(ex_stale2), EX_STALE2_WHY=ex_stale2_why,
                EX_PLAN=repr(plan_oracle(ex, ex_changed, R)))

    visible = fill(VISIBLE.replace("@@MANIFEST@@", vis_text), PKG=pkg, J_A=a, J_B=b, J_E=e, J_G=g,
                   E_DEPS=repr(vis[e][0]), E_PRIO=pr[e], X_ORDER=repr(good),
                   X_STALE=set_text(stale_oracle(vis, {a}, R)), X_PLAN=repr(x_plan))
    order_shipped = order_src(ORDER_SHIPPED, R)
    files = {
        "README.md": fill(README, PKG=pkg, A_JOB=a),
        "docs/SPEC.md": spec,
        pkg + "/__init__.py": fill(INIT, PKG=pkg),
        pkg + "/errors.py": ERRORS,
        pkg + "/manifest.py": fill(MANIFEST, KW_PRIO=kw_prio, KW_FROZEN=kw_frozen),
        pkg + "/order.py": order_shipped,
        pkg + "/stale.py": STALE_SHIPPED,
        pkg + "/plan.py": PLAN,
        pkg + "/report.py": REPORT,
        "tests/__init__.py": "",
        "tests/test_plan.py": visible,
    }

    # ---- hidden small cases ----
    def as_spec(jobs):
        return [(n, tuple(j[0]), j[1], j[2]) for n, j in jobs.items()]

    def random_graph(n, prios, p_frozen, max_deps=3):
        pool = rng.sample(theme + ["x%d" % i for i in range(20)], n)
        jobs = {}
        for i, name in enumerate(pool):
            k = rng.randrange(0, min(i, max_deps) + 1)
            jobs[name] = (tuple(rng.sample(pool[:i], k)), rng.choice(prios), rng.random() < p_frozen)
        items = list(jobs.items())
        rng.shuffle(items)
        return dict(items)

    def case(jobs, n_queries=3):
        queries = []
        allnames = list(jobs)
        for _ in range(n_queries):
            changed = rng.sample(allnames, rng.randrange(1, min(4, len(allnames)) + 1))
            if rng.random() < 0.3:
                changed.append("ghost")
            queries.append((changed, sorted(stale_oracle(jobs, changed, R)),
                            plan_oracle(jobs, changed, R)))
        return (as_spec(jobs), order_oracle(jobs, R), queries)

    small = [case(vis), case(ex)] + [case(random_graph(rng.randrange(5, 15), [0, 1, 2, 3], 0.0)) for _ in range(8)]
    ties = [case(random_graph(rng.randrange(6, 14), [0, 0, 1], 0.0, max_deps=2)) for _ in range(5)]
    ties.append(case({n: ((), 0, False) for n in rng.sample(theme, 6)}))
    ties.append(case({"b": ((), 5, False), "a": ((), 5, False), "c": (("a", "b"), 9, False), "B": ((), 5, False),
                      "a10": ((), 5, False), "a2": ((), 5, False)}))
    frozen = [case(random_graph(rng.randrange(6, 15), [0, 1, 2], 0.35), n_queries=5) for _ in range(8)]
    # the two scripted cases that tell this set of rules from the other 39 (no seeded name in them)
    tie_case = fixed_case(TIE_JOBS, TIE_QUERIES, R)
    frozen_case = fixed_case(FROZEN_JOBS, FROZEN_QUERIES, R)
    assert all(told_apart(R, other) for other in RULE_SETS if other != R)

    texts = []
    for jobs in (vis, ex, random_graph(9, [0, 1, 2, 3], 0.2)):
        changed = rng.sample(list(jobs), 2)
        texts.append((manifest_text(jobs, kw_prio, kw_frozen, "generated"), as_spec(jobs), changed,
                      plan_oracle(jobs, changed, R)))
    odd = ("\n# header\n  lib :  [%s=4]   # trailing comment\napp: lib lib  [%s] [%s=-2]\n\ntool:lib app\n"
           % (kw_prio, kw_frozen, kw_prio))
    odd_jobs = {"lib": ((), 4, False), "app": (("lib",), -2, True), "tool": (("lib", "app"), 0, False)}
    texts.append((odd, as_spec(odd_jobs), ["lib"], plan_oracle(odd_jobs, ["lib"], R)))
    bad_texts = ["app lib\n", "app: lib\n", "a:\na:\n", "a: [speed=3]\n", "a: [%s=fast]\n" % kw_prio, ": a\n"]
    cycles = [[("a", ("a",), 0, False)],
              [("a", ("b",), 0, False), ("b", ("a",), 0, False)],
              [("root", (), 3, False), ("a", ("root", "c"), 0, False), ("b", ("a",), 0, False), ("c", ("b",), 0, False),
               ("leaf", ("root",), 0, False)],
              [("n%d" % i, ("n%d" % ((i + 1) % 7),), i % 3, False) for i in range(7)]]
    # the tie rule that counts dependencies reads len(deps): no scripted job lists a dependency twice
    for case_list in (small, ties, frozen, [tie_case, frozen_case]):
        assert all(len(set(deps)) == len(deps) for job_spec, _, _ in case_list for _, deps, _, _ in job_spec)
    hidden = fill(HIDDEN, PKG=pkg, SIGN_NUM=-1 if high_first else 1,
                  TIE_FROZEN={"frozen_last": 1, "frozen_first": -1}.get(tie, 0),
                  TIE_DEPS={"fewer_deps": 1, "more_deps": -1}.get(tie, 0), OWN=repr(own), THROUGH=repr(through),
                  SMALL=repr(small), TIES=repr(ties), TIE_CASE=repr(tie_case), FROZEN=repr(frozen),
                  FROZEN_CASE=repr(frozen_case), TEXTS=repr(texts), BAD_TEXTS=repr(bad_texts), CYCLES=repr(cycles),
                  RANDOM_SEED=rng.randrange(10 ** 6))

    # ---- answers ----
    order_ok = order_src(ORDER_OK, R)
    order_quad = order_src(ORDER_QUADRATIC, R)
    stale_ok = stale_ok_src(own, through)
    op, sp = pkg + "/order.py", pkg + "/stale.py"
    solution = {op: order_ok, sp: stale_ok}
    assert solution == reference_files(pkg, R)
    alt = {
        "sorted_candidate_list": {
            "files": {op: order_src(ORDER_SORTED_LIST, R), sp: stale_src(STALE_GRAPH_WALK, own, through)},
            "note": "candidates in a sorted list, new ones placed by bisect.insort, the best taken with "
                    "pop(0): O(log V) comparisons per job and a C memmove - accepted (with the graph-walk "
                    "staleness, so that neither module is the reference's)"},
        "staleness_by_graph_walk": {
            "files": {op: order_ok, sp: stale_src(STALE_GRAPH_WALK, own, through)},
            "note": "staleness by walking the dependents of the changed jobs with an explicit stack, "
                    "frozen jobs treated as the two drawn rules say (no use of the build order)"},
    }
    wrong = {
        "noop": {"files": {}, "why": "explores, changes nothing"},
        "order_only": {"files": {op: order_ok}, "why": "rewrites the build order and leaves staleness one level deep"},
        "simple_quadratic_order": {
            "files": {op: order_quad, sp: stale_ok},
            "why": "correct but textbook-simple build order (rescans and re-sorts the candidates for every "
                   "placed job): passes every visible test, killed by the time limit on the scale cases",
            "visible": "green", "slow": True, "stopped_by": "time"},
        "recursive_staleness": {
            "files": {op: order_ok, sp: stale_src(STALE_RECURSIVE, own, through)},
            "why": "memoised recursive staleness: right on small graphs, RecursionError on the 20,000-job chain",
            "visible": "green", "fails_in": ["test_deep_chain", "test_frozen_job_in_deep_chain"], "fails_exactly": True},
        "recursion_limit_raised": {
            "files": {op: order_ok, sp: stale_src(STALE_RECURSIVE_RAISED, own, through)},
            "why": "the same recursion behind sys.setrecursionlimit(1000000): section 6 forbids depending on "
                   "the recursion limit, and the acceptance runner ignores the call (without that the verdict "
                   "was PASS on Python 3.14 and FAIL on 3.12)",
            "visible": "green", "fails_in": ["test_deep_chain", "test_frozen_job_in_deep_chain"], "fails_exactly": True},
        "recursion_limit_raised_and_restored": {
            "files": {op: order_ok, sp: stale_src(STALE_RECURSIVE_RESTORED, own, through)},
            "why": "plain-loop recursion that raises the recursion limit for the call and restores it "
                   "afterwards (passed on both Python versions before the runner ignored the call)",
            "visible": "green", "fails_in": ["test_deep_chain", "test_frozen_job_in_deep_chain"], "fails_exactly": True},
        "recursion_in_big_stack_thread": {
            "files": {op: order_ok, sp: stale_src(STALE_RECURSIVE_THREAD, own, through)},
            "why": "the recursion moved into a thread with a 128 MB stack and a raised recursion limit",
            "visible": "green", "fails_in": ["test_deep_chain", "test_frozen_job_in_deep_chain"], "fails_exactly": True},
        "resort_on_arrival": {
            "files": {op: order_src(ORDER_RESORT_ON_ARRIVAL, R), sp: stale_ok},
            "why": "candidates in a list that is sorted again whenever a new candidate was appended: fast on "
                   "a chain and on a fan, quadratic when candidates keep arriving while thousands wait "
                   "(37 CPU seconds on a 50,000-job manifest); caught by the comparison count",
            "visible": "green", "fails_in": ["test_candidates_keep_arriving"], "fails_exactly": True},
        "resort_on_arrival_key": {
            "files": {op: order_src(ORDER_RESORT_KEY, R), sp: stale_ok},
            "why": "the same with names in the list and a key function (rejected by the comparison count, "
                   "or by the time limit when its key calls have used the CPU allowance first)",
            "visible": "green", "slow": True},
        "min_scan_candidates": {
            "files": {op: order_src(ORDER_MIN_SCAN, R), sp: stale_ok},
            "why": "the best candidate found with min() over all waiting candidates for every placed job",
            "visible": "green", "slow": True, "stopped_by": "time"},
        "fixpoint_staleness": {
            "files": {op: order_ok, sp: stale_src(STALE_FIXPOINT, own, through)},
            "why": "repeats whole passes until nothing changes: quadratic on a chain declared back to front",
            "visible": "green", "slow": True, "stopped_by": "time"},
        # NO ANSWER ON FILE IS RIGHT UNDER ANOTHER SET OF RULES.  An answer that is wrong here because it
        # follows the rules of another set is the finished answer of that set.  Stored here, its files
        # would be published with the public set, and with every retired season, and another seed's
        # reference answer has those files byte for byte.  (The first version of the widening, of
        # 2026-12-09, stored five such answers, rules_of_another_set_*.  A review of the same day found
        # their files in the reference answers of all 27 sets another seed can draw, and they were
        # taken out before anything was published.)  selftest.py builds those answers itself, with
        # reference_files(), where it needs them - the cross table and the neighbour checks of part W -
        # and holds this rule: part V by the texts, part W by what every answer on file returns on the
        # two scripted cases.
        # The one wrong answer on the rules of frozen jobs that is on file is right under NO set:
        "changed_frozen_job_is_stale": {
            "files": {op: order_ok, sp: stale_changed_frozen_src(own, through)},
            "why": "transitive and fast, but a frozen job that is in `changed` is put into the stale set itself "
                   "(and where the drawn rules say that a frozen job hands nothing on, its dependents then count as "
                   "stale too). A frozen job is never stale, under every set of rules, so this answer is right for "
                   "no instance; every visible test is green",
            "visible": "green", "fails_in": ["test_frozen_jobs_and_staleness"]},
    }
    statement = (
        "tests/test_plan.py fails: `build_order` does not follow the priority rule of docs/SPEC.md and "
        "`stale_set` does not propagate staleness the way the specification requires. Bring "
        "`%s/order.py` and `%s/stale.py` in line with docs/SPEC.md - all of it, including the size "
        "requirement of section 6: manifests of 50,000 jobs, no dependence on Python's recursion "
        "limit, O((V + E) log V) running time." % (pkg, pkg))
    return {
        "id": ID, "title": TITLE, "category": CATEGORY, "difficulty": DIFFICULTY, "measures": MEASURES,
        "statement": statement, "names": [pkg], "files": files, "hidden_tests": {"acc_plan.py": hidden},
        # Measured (Python 3.14, Core Ultra 7 258V) for each of the 40 sets of rules on 2026-12-09, on a
        # busy host (selftest.py --rule-table; README, "Verification time", has the numbers): the
        # reference used 0.9 to 2.7 CPU seconds for the whole battery, 1.4 or less in 37 of the 40
        # sets; quadratic answers need minutes and are stopped at 6 CPU seconds.  The wall-clock
        # net is wider than for the other tasks: while the grading host is busy, a process that
        # keeps a core working was measured to get a tenth to a fifth of a core after its first
        # ~3 CPU seconds, so 6 CPU seconds can take 20-30 s of wall clock (README, "Verification").
        "hidden_timeout_s": 30, "hidden_cpu_s": 6,
        "solution": solution,
        "solution_note": "heap-based candidate selection in order.py; staleness decided in build order in stale.py",
        "alt_solutions": alt, "wrong": wrong,
        "visible_failing_before": ["test_priority_order", "test_rebuild_plan", "test_staleness_propagates"],
        "visible_failing_after": [],
        "params": {"package": pkg, "priority_rule": "highest first" if high_first else "lowest first",
                   "tie_rule": tie, "frozen_hands_on_change": own, "frozen_hands_on_received": through,
                   "rule_set": "%d of %d" % (RULE_SETS.index(R) + 1, len(RULE_SETS)),
                   "keywords": [kw_prio, kw_frozen], "defect": "dfs order + one-level staleness"},
    }
