"""c11 - simulation: k identical workers, dependencies, a three-level pick rule, same-instant events.

What the seed decides - every item is stated in the prompt, and every item except the example
changes what a correct answer has to do (192 different specifications):
  * the order of the three fields of a task tuple (6 orders);
  * the pick rule: whether priority or duration is compared first, which end of the priority scale
    and which end of the duration scale is preferred, and whether the name tie-break takes the
    first or the last name (16 rules);
  * whether the function returns finish times or start times (it is named accordingly);
  * the example: task names, durations, priorities.

build() also returns the drawn specification as `_spec` (the generator does not write it into a
set): two instances with the same `_spec` have the same rules and differ in their data and
example only, so an answer that is correct for one is correct for the other.
"""
from lib import harness as H

REF = '''\
import heapq


def _fields(raw):
    <<UNPACK>> = raw
    return duration, priority, deps


def <<FN>>(tasks, workers):
    spec = {name: _fields(raw) for name, raw in tasks.items()}
    for name, (duration, priority, deps) in spec.items():
        for d in deps:
            if d not in spec:
                raise ValueError("unknown dependency %r" % (d,))
    waiting = {name: len(set(s[2])) for name, s in spec.items()}
    dependents = {name: [] for name in spec}
    for name, s in spec.items():
        for d in set(s[2]):
            dependents[d].append(name)
    rank = {name: i for i, name in enumerate(sorted(spec<<NAME_REV>>))}     # the name tie-break

    def key(name):
        duration, priority, _ = spec[name]
        return (<<KEY>>, rank[name], name)

    ready = [key(n) for n in spec if waiting[n] == 0]
    heapq.heapify(ready)
    running = []                       # (finish time, name)
    now, idle, begun, done = 0, workers, {}, {}
    while True:
        while idle and ready:
            name = heapq.heappop(ready)[-1]
            begun[name] = now
            heapq.heappush(running, (now + spec[name][0], name))
            idle -= 1
        if not running:
            break
        now = running[0][0]
        while running and running[0][0] == now:       # everything that finishes at this instant
            name = heapq.heappop(running)[1]
            idle += 1
            done[name] = now
            for dep in dependents[name]:
                waiting[dep] -= 1
                if waiting[dep] == 0:
                    heapq.heappush(ready, key(dep))
    if len(done) != len(spec):
        raise ValueError("some tasks can never start")
    return <<RESULT>>
'''

# the part of REF that handles ALL completions of one instant, and what the classic mistake does instead
BATCH = '''\
        now = running[0][0]
        while running and running[0][0] == now:       # everything that finishes at this instant
            name = heapq.heappop(running)[1]
            idle += 1
            done[name] = now
            for dep in dependents[name]:
                waiting[dep] -= 1
                if waiting[dep] == 0:
                    heapq.heappush(ready, key(dep))
'''
ONE_AT_A_TIME = '''\
        now, name = heapq.heappop(running)            # one completion, then straight back to picking
        idle += 1
        done[name] = now
        for dep in dependents[name]:
            waiting[dep] -= 1
            if waiting[dep] == 0:
                heapq.heappush(ready, key(dep))
'''
CANNOT_START = '''\
    if len(done) != len(spec):
        raise ValueError("some tasks can never start")
'''

# independent oracle: advance the clock one unit at a time; the pick rule as three stable sorts
BRUTE = '''\
def <<FN>>(tasks, workers):
    spec = {}
    for name, raw in tasks.items():
        <<UNPACK>> = raw
        spec[name] = (duration, priority, list(deps))
    for name in spec:
        if any(d not in spec for d in spec[name][2]):
            raise ValueError("unknown dependency")
    done, running, started = {}, {}, {}
    t = 0
    limit = sum(s[0] for s in spec.values()) + 1
    while len(done) < len(spec):
        for name in [n for n, end in running.items() if end == t]:
            done[name] = t
            del running[name]
        ready = [n for n in spec if n not in started and all(d in done for d in spec[n][2])]
        ready.sort(reverse=<<NAME_DESC>>)             # last criterion first: the sorts are stable
        ready.sort(key=lambda n: <<SECOND>>)
        ready.sort(key=lambda n: <<FIRST>>)
        for name in ready[:workers - len(running)]:
            started[name] = t
            running[name] = t + spec[name][0]
        if t > limit:
            raise ValueError("stuck")
        t += 1
    return <<BRESULT>>
'''

# fixed list order: sort once by the pick rule, give each task to the earliest free worker
W_STATIC = '''\
def _fields(raw):
    <<UNPACK>> = raw
    return duration, priority, deps


def <<FN>>(tasks, workers):
    spec = {name: _fields(raw) for name, raw in tasks.items()}
    for name, (duration, priority, deps) in spec.items():
        for d in deps:
            if d not in spec:
                raise ValueError("unknown dependency")
    rank = {name: i for i, name in enumerate(sorted(spec<<NAME_REV>>))}

    def key(name):
        duration, priority, _ = spec[name]
        return (<<KEY>>, rank[name])

    order, placed = [], set()
    names = sorted(spec, key=key)
    while len(order) < len(spec):
        for n in names:
            if n not in placed and all(d in placed for d in spec[n][2]):
                order.append(n)
                placed.add(n)
                break
        else:
            raise ValueError("cycle")
    free = [0] * workers
    begun, done = {}, {}
    for n in order:
        w = min(range(workers), key=lambda i: free[i])
        begun[n] = max([free[w]] + [done[d] for d in spec[n][2]])
        done[n] = begun[n] + spec[n][0]
        free[w] = done[n]
    return <<RESULT>>
'''

NAMES = ["amber", "birch", "cedar", "delta", "ember", "flint", "grove", "heron", "inlet", "jade", "kelp", "lotus",
         "mesa", "north", "onyx", "pearl"]
EXAMPLE_NAMES = ["mix", "bake", "wash", "ice", "pack", "chop", "boil", "dry", "glue", "sand", "weld", "cut", "dye",
                 "sew", "fold", "load", "rinse", "sort"]
FIELD_ORDERS = [("duration", "priority", "deps"), ("priority", "duration", "deps"), ("deps", "duration", "priority"),
                ("deps", "priority", "duration"), ("duration", "deps", "priority"), ("priority", "deps", "duration")]


def draw(rng):
    """The seeded specification of one instance."""
    return {"fields": rng.choice(FIELD_ORDERS),
            "prio_first": rng.random() < 0.5,       # priority is compared before duration
            "high_first": rng.random() < 0.5,       # the LARGEST priority number is preferred
            "short_first": rng.random() < 0.5,      # the SHORTEST duration is preferred
            "name_asc": rng.random() < 0.5,         # the name that sorts first is preferred
            "finish": rng.random() < 0.5}           # the result holds finish times (else start times)


def all_specs():
    """Every specification draw() can return (for tests that build each of them)."""
    for fields in FIELD_ORDERS:
        for n in range(32):
            yield {"fields": fields, "prio_first": bool(n & 1), "high_first": bool(n & 2), "short_first": bool(n & 4),
                   "name_asc": bool(n & 8), "finish": bool(n & 16)}


def source_kw(p):
    """Placeholders of the answer templates for the specification `p`."""
    prio = ("-" if p["high_first"] else "") + "priority"
    dur = ("" if p["short_first"] else "-") + "duration"
    prio_b = ("-" if p["high_first"] else "") + "spec[n][1]"
    dur_b = ("" if p["short_first"] else "-") + "spec[n][0]"
    first, second = (prio, dur) if p["prio_first"] else (dur, prio)
    first_b, second_b = (prio_b, dur_b) if p["prio_first"] else (dur_b, prio_b)
    return dict(FN="finish_times" if p["finish"] else "start_times", UNPACK=", ".join(p["fields"]),
                NAME_REV="" if p["name_asc"] else ", reverse=True", NAME_DESC=repr(not p["name_asc"]),
                KEY="%s, %s" % (first, second), FIRST=first_b, SECOND=second_b,
                RESULT="done" if p["finish"] else "begun", BRESULT="done" if p["finish"] else "started")


def answer(template, p, **change):
    """The template filled in for `p`, or for `p` with some items of the specification changed."""
    kw = source_kw(dict(p, **change))
    kw["FN"] = source_kw(p)["FN"]                    # the function the hidden tests call never changes
    return H.fill(template, **{k: v for k, v in kw.items() if "<<%s>>" % k in template})


def build(rng, _spec=None):
    p = _spec or draw(rng)
    fname = source_kw(p)["FN"]
    ref = answer(REF, p)
    fn = H.exec_source(ref)[fname]
    brute = H.exec_source(answer(BRUTE, p))[fname]

    def T(duration, priority, deps=()):
        """One task tuple in this instance's field order."""
        vals = {"duration": duration, "priority": priority, "deps": list(deps)}
        return tuple(vals[f] for f in p["fields"])

    cases = []

    def add(label, tasks, workers):
        try:
            want = fn(dict(tasks), workers)
        except ValueError:
            try:
                brute(dict(tasks), workers)
            except ValueError:
                pass
            else:
                raise AssertionError("oracle disagrees on error: " + label)
            cases.append({"label": label, "args": (tasks, workers), "raises": "ValueError"})
            return None
        assert want == brute(dict(tasks), workers), label
        cases.append({"label": label, "args": (tasks, workers), "want": want})
        return want

    # Abstract preferences, so that every hand-written case means the same thing under all 192
    # specifications: P(9) is the most preferred priority and P(1) the least; ranked(r1, r2) is a task
    # whose FIRST criterion has preference rank r1 and whose SECOND has rank r2 (0 = picked first).
    P = (lambda x: x) if p["high_first"] else (lambda x: 10 - x)
    pv = lambda r: P(9 - 3 * r)
    dv = (lambda r: 1 + 2 * r) if p["short_first"] else (lambda r: 5 - 2 * r)

    def ranked(r1, r2, deps=()):
        return T(dv(r2), pv(r1), deps) if p["prio_first"] else T(dv(r1), pv(r2), deps)

    n0, n1, n2 = sorted(["alpha", "mid", "zeta"], reverse=not p["name_asc"])       # n0 wins the name tie-break
    add("no tasks", {}, 2)
    add("single task", {"solo": T(4, 1)}, 3)
    add("one worker: the first criterion decides (the second and the name point the other way)",
        {n0: ranked(2, 0), n1: ranked(1, 1), n2: ranked(0, 2)}, 1)
    add("first criterion level: the second decides (the name points the other way)",
        {n0: ranked(1, 2), n2: ranked(1, 0), n1: ranked(1, 1), "last": ranked(2, 0)}, 1)
    add("first and second criterion level: the name decides", {n1: ranked(1, 1), n2: ranked(1, 1), n0: ranked(1, 1)}, 1)
    add("two workers: the second criterion picks two of three", {n0: ranked(0, 2), n1: ranked(0, 1), n2: ranked(0, 0)}, 2)
    add("two workers: the name picks two of three", {n2: ranked(0, 0), n1: ranked(0, 0), n0: ranked(0, 0)}, 2)
    add("chain", {"a": T(2, 1), "b": T(3, 9, ["a"]), "c": T(1, 5, ["b"])}, 4)
    add("dependents become ready at the finishing instant",
        {"a": ranked(0, 1), "b": ranked(2, 1), "c": ranked(0, 1, ["a"]), "d": ranked(1, 1)}, 1)
    # a and b finish at the same instant; the dependents of BOTH are ready before anyone is picked. An
    # answer that handles one completion and picks at once starts the wrong task in one of the two.
    add("all tasks finishing at one instant are released before anyone is picked",
        {"a": ranked(0, 0), "b": ranked(0, 0), "c": ranked(2, 0, ["a"]), "d": ranked(0, 1, ["b"]), "e": ranked(1, 2, ["b"])}, 2)
    add("the same with the dependencies the other way round",
        {"a": ranked(0, 0), "b": ranked(0, 0), "c": ranked(2, 0, ["b"]), "d": ranked(0, 1, ["a"]), "e": ranked(1, 2, ["a"])}, 2)
    add("three tasks finish at one instant, one slot stays busy",
        {"a": ranked(0, 0), "b": ranked(0, 0), "c": ranked(0, 0), "x": T(40, P(9)), "u": ranked(2, 0, ["a"]),
         "v": ranked(1, 0, ["b"]), "w": ranked(0, 1, ["c"]), "y": ranked(0, 2, ["c"])}, 4)
    add("more workers than tasks", {"a": T(2, 1), "b": T(7, 1), "c": T(1, 1, ["a", "b"])}, 10)
    add("diamond", {"s": T(1, 5), "l": T(4, 5, ["s"]), "r": T(2, 5, ["s"]), "t": T(1, 5, ["l", "r"])}, 2)
    add("idle worker waits for a dependency", {"a": T(5, 1), "b": T(1, 9, ["a"]), "c": T(2, 5)}, 2)
    # the most preferred task is not ready yet: the free worker takes what IS ready (an answer that fixes
    # one order of all tasks in advance keeps the worker waiting)
    add("a less preferred task starts while the preferred one waits for its dependency",
        {"a": ranked(1, 1), "b": ranked(0, 0, ["a"]), "c": ranked(2, 1)}, 2)
    add("two dependents wait, an independent task fills the gap",
        {"a": ranked(0, 0), "b": ranked(1, 0, ["a"]), "c": ranked(1, 1, ["a"]), "d": ranked(2, 0)}, 2)
    add("a dependency named twice", {"a": T(2, 5), "b": T(3, 5, ["a", "a"]), "c": T(1, 5, ["b", "a", "b"])}, 2)
    add("cycle of two", {"a": T(1, 1, ["b"]), "b": T(1, 1, ["a"])}, 2)
    add("cycle behind a runnable task", {"ok": T(2, 1), "p": T(1, 1, ["ok", "q"]), "q": T(1, 1, ["r"]), "r": T(1, 1, ["p"])}, 2)
    add("self dependency", {"a": T(1, 1, ["a"]), "b": T(1, 1)}, 1)
    add("unknown dependency", {"a": T(1, 1, ["ghost"]), "b": T(1, 1)}, 1)
    hand = list(cases)                        # what follows is random; the checks on the wrong answers use `hand`
    n_ok = 0
    for i in range(30):
        names = rng.sample(NAMES, rng.randint(4, 12))
        tasks = {}
        for j, nm in enumerate(names):
            deps = [d for d in names[:j] if rng.random() < 0.25]
            tasks[nm] = T(rng.choice([1, 1, 2, 2, 3, 4, 6]), rng.choice([1, 2, 2, 3]), deps)
        items = list(tasks.items())
        rng.shuffle(items)
        n_ok += add("random %d" % (i + 1), dict(items), rng.randint(1, 3)) is not None
    assert n_ok == 30

    # the example, two workers: at time 0 one task wins on the first criterion, two are level on it and
    # the second criterion gives the other worker to one of them; two tasks have dependencies
    ex_p = sorted(rng.sample(range(1, 10), 3), reverse=p["high_first"])            # preferred priority first
    ex_d = sorted(rng.sample(range(1, 7), 3), reverse=not p["short_first"])        # preferred duration first

    def ex_task(r1, r2, deps=()):
        return T(ex_d[r2], ex_p[r1], deps) if p["prio_first"] else T(ex_d[r1], ex_p[r2], deps)

    a, b, c, d, e = rng.sample(EXAMPLE_NAMES, 5)
    ex = [(a, ex_task(1, 0)), (b, ex_task(1, 1)), (c, ex_task(0, rng.randrange(3))),
          (d, ex_task(2, rng.randrange(3), [a])), (e, ex_task(0, rng.randrange(3), [c, b]))]
    rng.shuffle(ex)
    ex = dict(ex)
    ex_out = fn(dict(ex), 2)
    assert ex_out == brute(dict(ex), 2)
    ex_start = H.exec_source(answer(REF, p, finish=False))[fname](dict(ex), 2)
    assert ex_start[a] == ex_start[c] == 0 < ex_start[b]          # the second criterion is seen at work

    crit_p = "the %s `priority` number" % ("LARGEST" if p["high_first"] else "SMALLEST")
    crit_d = "the %s `duration`" % ("SHORTEST" if p["short_first"] else "LONGEST")
    if p["prio_first"]:
        pick = "%s; among equal priorities the one with %s" % (crit_p, crit_d)
    else:
        pick = "%s; among equal durations the one with %s" % (crit_d, crit_p)
    what = "finish" if p["finish"] else "start"
    prompt = (
        "Write a Python function `%s(tasks, workers)` that simulates a crew working through "
        "tasks with dependencies and returns when each task %s.\n\n"
        "`tasks` maps a task name (string) to a tuple `(%s)`: `duration` is a "
        "positive integer, `priority` an integer, `deps` a list of task names that must be finished before "
        "the task may start. `workers >= 1` is the number of identical workers. A worker does one task at "
        "a time, without interruption, for `duration` time units. The clock starts at 0.\n\n"
        "Rules:\n"
        "1. A task is READY once all tasks in its `deps` have finished (a task without deps is ready at "
        "time 0). A dependency that finishes at time t makes its dependents ready at time t, and they "
        "may start at that same instant.\n"
        "2. Whenever a worker is idle and at least one ready task has not started, the idle worker "
        "starts one. The task picked is the ready task with %s; among those the one whose name comes "
        "%s in alphabetical order (plain string comparison). "
        "This repeats until no worker is idle or no ready task is left.\n"
        "3. Several tasks can finish at the same instant. ALL of them are finished - their workers freed "
        "and their dependents made ready - before any task is picked at that instant.\n"
        "4. Workers never stay idle while an unstarted ready task exists, and never start a task that is "
        "not ready.\n\n"
        "Return a dict mapping every task name to its %s time. Return `{}` for no tasks. If some task "
        "can never start - it depends, directly or through other tasks, on itself, or on a name that is "
        "not a key of `tasks` - raise `ValueError`.\n\n"
        "Example: `%s(%r, 2)` returns `%r`.\n\n"
        % (fname, "finishes" if p["finish"] else "starts", ", ".join(p["fields"]), pick,
           "FIRST" if p["name_asc"] else "LAST", what, fname, ex, ex_out)
    ) + H.footer_python("`%s`" % fname)

    asserts = H.py_prelude() + H.cases_block(fname, cases)
    other_fields = FIELD_ORDERS[1] if p["fields"] == FIELD_ORDERS[0] else FIELD_ORDERS[0]
    wrong = [
        {"label": "one_completion_at_a_time", "why": "picks after each single completion; ignores tasks finishing at the same instant",
         "text": H.swap(ref, BATCH, ONE_AT_A_TIME)},
        {"label": "priority_inverted", "why": "prefers the wrong end of the priority scale",
         "text": answer(REF, p, high_first=not p["high_first"])},
        {"label": "duration_inverted", "why": "prefers the wrong end of the duration scale",
         "text": answer(REF, p, short_first=not p["short_first"])},
        {"label": "criteria_swapped", "why": "compares the second criterion of the pick rule before the first",
         "text": answer(REF, p, prio_first=not p["prio_first"])},
        {"label": "second_criterion_dropped", "why": "tasks level on the first criterion are told apart by name only",
         "text": H.swap(ref, "return (%s, rank[name], name)" % source_kw(p)["KEY"],
                        "return (%s, rank[name], name)" % source_kw(p)["KEY"].split(", ")[0])},
        {"label": "name_order_inverted", "why": "the name tie-break takes the other end of the alphabet",
         "text": answer(REF, p, name_asc=not p["name_asc"])},
        {"label": "static_order", "why": "fixed list order computed up front instead of an event simulation",
         "text": answer(W_STATIC, p)},
        {"label": "no_cycle_error", "why": "returns a partial result instead of raising on unrunnable tasks",
         "text": H.swap(ref, CANNOT_START, "")},
        {"label": "other_time_reported", "why": "returns %s times where the task asks for %s times"
                                                % (("start", "finish") if p["finish"] else ("finish", "start")),
         "text": answer(REF, p, finish=not p["finish"])},
        {"label": "other_field_order", "why": "reads the task tuple as (%s) although the task says (%s)"
                                              % (", ".join(other_fields), ", ".join(p["fields"])),
         "text": answer(REF, p, fields=other_fields)},
    ]
    assert all(w["text"] != ref for w in wrong) and len(set(w["text"] for w in wrong)) == len(wrong)
    for w in wrong:       # for every specification: at least two HAND-WRITTEN cases catch each of them (no luck involved)
        caught = H.failed_cases(w["text"], fname, hand)
        assert len(caught) >= 2, (w["label"], caught)
    return {"title": "Crew schedule: workers, dependencies and a three-level pick rule", "group": "algorithmic",
            "category": "simulation", "difficulty": 4,
            "measures": "event-driven simulation, batching of simultaneous completions, compound tie-break, cycle detection",
            "prompt": prompt, "verify_type": "python", "data": {"asserts": asserts},
            "ref": ref, "wrong": wrong, "_spec": dict(p), "_rules": dict(p)}
