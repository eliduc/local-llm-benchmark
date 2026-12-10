"""c17 - stdio + complexity: completion-time queries over a timeline with frozen intervals.

Interval merging, prefix sums and a binary search, with three boundary conditions that each have
a natural off-by-one. The scale case (N = Q = 40,000) is the reason a tests file is about 1.5 MB larger
(1.4 to 1.6 MB, depending on the instance's formats): a stdio case has to carry its input and its
expected output literally.

What the seed decides - every item reaches the prompt, and all but the story change what a correct
program has to do (what it reads, in which order, what it computes and what it prints):
  story      who works on what and what the idle intervals are called (machine / server / ...)
  layout     the intervals before the queries or the queries before the intervals, and both counts
             on the first line or each count on a line of its own in front of its block (4 layouts)
  intervals  `s e` half-open [s, e)  /  `s e` with e the last frozen time unit  /  `s len`
  queries    `t d` or `d t`
  set-up     nothing, or a fixed number of time units of work that every job needs before its own
  output     the completion time T  /  the turnaround T - t  /  the lost time T - t - work
  example    its times are seeded; the sentence that explains it is computed from them

The intervals and queries of every case are designed as half-open spans and (t, d) pairs and are
written in the instance's own format; the expected output comes from the reference program and is
compared, on every small case, with a unit-by-unit simulation that knows nothing of merging or
searching. build() asserts for every seed that each wrong answer that is not merely slow prints a
wrong line on at least one small case, and that the accepted alternative and the slow answer print
the right ones.
"""
from lib import harness as H

REF = '''\
import sys
from bisect import bisect_left, bisect_right


def main():
    data = sys.stdin.buffer.read().split()
<<HEAD>>
    spans = sorted((int(data[first + 2 * i]), <<END>>) for i in range(n))
    starts, ends = [], []
    for s, e in spans:                       # merge overlapping and touching intervals
        if starts and s <= ends[-1]:
            if e > ends[-1]:
                ends[-1] = e
        else:
            starts.append(s)
            ends.append(e)
    m = len(starts)
    frozen = [0] * (m + 1)                   # frozen[i]: total length of the merged intervals 0 .. i-1
    for i in range(m):
        frozen[i + 1] = frozen[i] + ends[i] - starts[i]
    active_before = [starts[i] - frozen[i] for i in range(m)]     # working time before interval i begins
    out = []
    for k in range(q):
        <<QUERY>> = int(data[base + 2 * k]), int(data[base + 2 * k + 1])
        j = bisect_right(starts, t) - 1      # last interval that starts at or before t
        if j >= 0 and t < ends[j]:
            done = active_before[j]          # t lies inside interval j
        else:
            done = t - frozen[j + 1]
        target = done + <<WORK>>
        passed = bisect_left(active_before, target)   # intervals that begin before the work is complete
        finish = target + frozen[passed]
        out.append(<<ANSWER>>)
    sys.stdout.write("".join("%d\\n" % x for x in out))


main()
'''

# another CORRECT answer (accept/): reads line by line, keeps the merged intervals as a list of pairs,
# prints once at the end without a trailing newline - a different program with the same output
ALT_READLINE = r'''import sys
import bisect


def main():
    readline = sys.stdin.readline
<<READ>>    spans.sort()
    merged = []
    for s, e in spans:
        if merged and s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    starts = [m[0] for m in merged]
    ends = [m[1] for m in merged]
    work_before = []           # working time that passes before each merged interval begins
    frozen_before = [0]        # idle time in the first i merged intervals
    for s, e in merged:
        work_before.append(s - frozen_before[-1])
        frozen_before.append(frozen_before[-1] + e - s)
    answers = []
    for <<QUERY>> in jobs:
        i = bisect.bisect_right(starts, t) - 1
        if i >= 0 and t < ends[i]:
            done = work_before[i]
        else:
            done = t - frozen_before[i + 1]
        target = done + <<WORK>>
        finish = target + frozen_before[bisect.bisect_left(work_before, target)]
        answers.append(<<ANSWER>>)
    print("\n".join(map(str, answers)), end="")


if __name__ == "__main__":
    main()
'''

# correct, but walks the merged intervals one by one for every query
WALK = '''\
import sys


def main():
    data = sys.stdin.buffer.read().split()
<<HEAD>>
    spans = sorted((int(data[first + 2 * i]), <<END>>) for i in range(n))
    merged = []
    for s, e in spans:
        if merged and s <= merged[-1][1]:
            if e > merged[-1][1]:
                merged[-1][1] = e
        else:
            merged.append([s, e])
    out = []
    for k in range(q):
        <<QUERY>> = int(data[base + 2 * k]), int(data[base + 2 * k + 1])
        now, left = t, <<WORK>>
        for s, e in merged:
            if e <= now:
                continue
            if s <= now:
                now = e                      # inside an interval: wait for its end
                continue
            if s - now >= left:
                break
            left -= s - now
            now = e
        finish = now + left
        out.append(<<ANSWER>>)
    sys.stdout.write("".join("%d\\n" % x for x in out))


main()
'''

# The four input layouts. `first` is the index of the first token of the interval lines, `base` that
# of the query lines, in the input split into tokens.
HEAD = {
    "counts_first": "    n, q = int(data[0]), int(data[1])\n    first, base = 2, 2 + 2 * n",
    "counts_apart": "    n = int(data[0])\n    q = int(data[1 + 2 * n])\n    first, base = 1, 2 + 2 * n",
    "queries_first": "    q, n = int(data[0]), int(data[1])\n    base, first = 2, 2 + 2 * q",
    "queries_apart": "    q = int(data[0])\n    n = int(data[1 + 2 * q])\n    base, first = 1, 2 + 2 * q",
}
# the same four for the program that reads line by line (<<READ>>): it keeps the queries in a list
READ_SPANS = '''\
    spans = []
    for _ in range(n):
        s, e = map(int, readline().split())
<<FIX_E>>        spans.append((s, e))
'''
READ_JOBS = "    jobs = [tuple(map(int, readline().split())) for _ in range(q)]\n"
READ = {
    "counts_first": "    n, q = map(int, readline().split())\n" + READ_SPANS + READ_JOBS,
    "counts_apart": "    n = int(readline())\n" + READ_SPANS + "    q = int(readline())\n" + READ_JOBS,
    "queries_first": "    q, n = map(int, readline().split())\n" + READ_JOBS + READ_SPANS,
    "queries_apart": "    q = int(readline())\n" + READ_JOBS + "    n = int(readline())\n" + READ_SPANS,
}
END = {
    "half_open": "int(data[first + 2 * i + 1])",
    "last_unit": "int(data[first + 2 * i + 1]) + 1",
    "length": "int(data[first + 2 * i]) + int(data[first + 2 * i + 1])",
}
FIX_E = {"half_open": "", "last_unit": "        e += 1\n", "length": "        e += s\n"}
# what a program that misreads the second number of an interval line does with it
W_END = {
    "half_open": ("int(data[first + 2 * i + 1]) + 1", "treats `e` as the last frozen time unit: every interval one unit too long"),
    "last_unit": ("int(data[first + 2 * i + 1])", "treats `e` as the end of a half-open interval: every interval one unit too short"),
    "length": ("int(data[first + 2 * i + 1])", "treats the length of an interval as its end"),
}
OUTPUTS = ["completion", "turnaround", "lost"]

# (the worker, a/an + what it works on, plural, the state, the name of an idle interval)
STORIES = [
    ("machine", "a job", "jobs", "frozen", "freeze"),
    ("server", "a task", "tasks", "offline", "outage"),
    ("printer", "a print job", "print jobs", "paused", "pause"),
    ("assembly line", "an order", "orders", "halted", "halt"),
]


def oracle(spans, queries):
    """Completion times by unit-by-unit simulation; only for small coordinates. Independent of
    merging and searching. `spans` are half-open, `queries` are (t, units of work)."""
    hi = max([e for _, e in spans] + [0])
    frozen = [False] * (hi + 1)
    for s, e in spans:
        for x in range(s, e):
            frozen[x] = True
    out = []
    for t, d in queries:
        x = t
        while d:
            if x >= hi or not frozen[x]:
                d -= 1
            x += 1
        out.append(x)
    return out


def run_program(src, stdin):
    import io, sys

    class In(io.StringIO):
        pass
    fake = In(stdin)
    fake.buffer = io.BytesIO(stdin.encode())
    old_in, old_out = sys.stdin, sys.stdout
    sys.stdin, sys.stdout = fake, io.StringIO()
    try:
        exec(compile(src, "<freeze>", "exec"), {"__name__": "__main__"})
        return sys.stdout.getvalue()
    finally:
        sys.stdin, sys.stdout = old_in, old_out


def build(rng):
    worker, a_job, jobs, idle, pause = rng.choice(STORIES)
    job = a_job.split(" ", 1)[1]
    layout = rng.choice(sorted(HEAD))
    enc = rng.choice(sorted(END))
    q_order = rng.choice(["t d", "d t"])
    out_kind = rng.choice(OUTPUTS)
    setup = rng.choice([0, 0, 1, 2, 3, 4, 5, 6, 8])      # units of work every job needs before its own; 0: no such rule
    q_vars = "t, d" if q_order == "t d" else "d, t"

    def program(template, end=None, query=None, out=out_kind, setup_=setup):
        work = "d + %d" % setup_ if setup_ else "d"
        answer = {"completion": "finish", "turnaround": "finish - t", "lost": "finish - t - " + work.replace(" + ", " - ")}[out]
        return H.fill(template, HEAD=HEAD[layout], END=end or END[enc], QUERY=query or q_vars, WORK=work, ANSWER=answer,
                      READ=READ[layout], FIX_E=FIX_E[enc])            # READ holds <<FIX_E>>: it is filled first

    ref = program(REF)

    def written(spans, queries):
        """The input text of one case in this instance's format."""
        span_lines = "".join("%d %d\n" % {"half_open": (s, e), "last_unit": (s, e - 1), "length": (s, e - s)}[enc]
                             for s, e in spans)
        query_lines = "".join("%d %d\n" % ((t, d) if q_order == "t d" else (d, t)) for t, d in queries)
        n, q = len(spans), len(queries)
        return {"counts_first": "%d %d\n" % (n, q) + span_lines + query_lines,
                "counts_apart": "%d\n" % n + span_lines + "%d\n" % q + query_lines,
                "queries_first": "%d %d\n" % (q, n) + query_lines + span_lines,
                "queries_apart": "%d\n" % q + query_lines + "%d\n" % n + span_lines}[layout]

    def finishes(spans, queries):
        """Completion times from the simulation: every job needs its own `d` units and the set-up."""
        return oracle(spans, [(t, d + setup) for t, d in queries])

    def printed(queries, times):
        """What has to be printed for completion times `times`."""
        return [{"completion": T, "turnaround": T - t, "lost": T - t - d - setup}[out_kind] for (t, d), T in zip(queries, times)]

    cases = []

    def add(spans, queries, check=True):
        stdin = written(spans, queries)
        out = run_program(ref, stdin)
        if check:
            assert out == "".join("%d\n" % x for x in printed(queries, finishes(spans, queries))), (spans, queries)
        cases.append({"stdin": stdin, "out": out})

    add([], [(0, 1), (5, 10)])                                                    # no intervals
    add([(10, 20)], [(0, 5), (0, 10), (0, 11), (10, 1), (15, 3), (20, 4), (25, 1), (9, 1), (9, 2)]
        + [(0, x) for x in range(1, 10) if x + setup in (10, 11)] + [(10 - setup - 1, 1)] * (setup < 9))
    add([(10, 20), (15, 30), (30, 35), (50, 60), (52, 55)],                       # overlap, touch, nesting
        [(0, 10), (0, 11), (12, 1), (33, 14), (33, 15), (33, 16), (34, 100), (55, 1), (0, 24), (0, 25), (0, 26), (40, 10)]
        + [(0, x) for x in range(1, 27) if x + setup in (10, 11, 25, 26)])
    add([(5, 6), (6, 7), (7, 8), (0, 2)], [(0, 1), (0, 3), (0, 4), (1, 2), (2, 3), (4, 1), (4, 2), (7, 1), (8, 1)])
    add([(3, 9), (1, 4), (20, 25), (8, 12), (12, 13)], [(t, d) for t in (0, 1, 2, 12, 13, 19, 20, 24, 25) for d in (1, 7, 8)])
    for _ in range(5):
        spans = []
        for _ in range(rng.randint(1, 12)):
            s = rng.randrange(0, 60)
            spans.append((s, s + rng.randint(1, 12)))
        queries = [(rng.randrange(0, 80), rng.randint(1, 40)) for _ in range(rng.randint(8, 25))]
        add(spans, queries)
    small = list(cases)

    # scale case: mostly disjoint intervals; most queries start early and need most of the timeline
    N = Q = 40000
    spans, cur = [], 0
    for _ in range(N):
        r = rng.random()
        if r < 0.1 and spans:                 # overlaps or nests with the previous interval
            s = rng.randrange(spans[-1][0], spans[-1][1] + 1)
        else:
            cur += rng.randint(1, 110)
            s = cur
        e = s + rng.randint(1, 70)
        cur = max(cur, e)
        spans.append((s, e))
    rng.shuffle(spans)
    queries = []
    for _ in range(Q):
        if rng.random() < 0.8:
            queries.append((rng.randrange(0, cur // 20), rng.randrange(cur // 3, cur)))
        else:
            queries.append((rng.randrange(0, cur + 1000), rng.randint(1, 5000)))
    add(spans, queries, check=False)

    a = rng.randrange(10, 40)                           # the example: where its first interval begins ...
    m = a + rng.randrange(8, 13) + 5                    # ... and where the merged first two end
    ex_spans = [(a, m - 5), (m - 7, m), (m + 15, m + 20)]
    ex_q = [(0, a - setup), (0, a - setup + 1), (a + 2, 5), (m + 5, 20)]
    ex_in = written(ex_spans, ex_q)
    ex_out = run_program(ref, ex_in)
    ex_T = finishes(ex_spans, ex_q)
    ex_printed = printed(ex_q, ex_T)
    assert ex_out == "".join("%d\n" % x for x in ex_printed) and ex_T == [a, m + 1, m + 5 + setup, m + 30 + setup]
    span_item = {
        "half_open": "N lines `s e` (0 <= s < e <= 10^9): the %s is %s during the half-open interval `[s, e)`. " % (worker, idle),
        "last_unit": "N lines `s e` (0 <= s <= e < 10^9): the %s is %s during the half-open interval `[s, e + 1)`; `e` "
                     "is the LAST %s time unit, where the time unit numbered `x` lasts from time `x` to time `x + 1`. "
                     % (worker, idle, idle),
        "length": "N lines `s len` (0 <= s <= 10^9, 1 <= len <= 10^9): the %s is %s during the half-open interval "
                  "`[s, s + len)`, an interval that begins at `s` and lasts `len` time units. " % (worker, idle),
    }[enc] + ("%s intervals come in no particular order and may overlap, touch or contain each other; the %s is %s at a "
              "moment if that moment lies in at least one of them" % (pause.capitalize(), worker, idle))
    if q_order == "t d":
        query_item = ("Q lines `t d` (0 <= t <= 10^9, 1 <= d <= 10^9): %s that needs `d` time units of work is started "
                      "at time `t`" % a_job)
    else:
        query_item = ("Q lines `d t` (1 <= d <= 10^9, 0 <= t <= 10^9): %s that needs `d` time units of work is started "
                      "at time `t`. Mind the order: the amount of work comes first on the line" % a_job)
    n_range, q_range = "0 <= N <= 200000", "1 <= Q <= 200000"
    input_items = {
        "counts_first": ["line 1: two integers `N Q` (%s, %s)" % (n_range, q_range), span_item, query_item],
        "counts_apart": ["line 1: one integer `N` (%s)" % n_range, span_item,
                         "one line with one integer `Q` (%s)" % q_range, query_item],
        "queries_first": ["line 1: two integers `Q N` (%s, %s): the number of queries comes first, and the query lines "
                          "come before the interval lines" % (q_range, n_range), query_item, span_item],
        "queries_apart": ["line 1: one integer `Q` (%s): the queries come first" % q_range, query_item,
                          "one line with one integer `N` (%s)" % n_range, span_item],
    }[layout]
    input_text = "".join("- %s;\n" % item for item in input_items[:-1]) + "- %s.\n\n" % input_items[-1]
    if setup:
        work, lost = "d + %d" % setup, "T - t - d - %d" % setup
        setup_rule = ("Every %s begins with a set-up that takes %d time unit%s of work, the same for every %s; its own "
                      "`d` units follow, so the %s has to work on it for `%s` time units in all. "
                      % (job, setup, "" if setup == 1 else "s", job, worker, work))
        with_setup = " - %d with its set-up -" % a
    else:
        work, lost, setup_rule, with_setup = "d", "T - t - d", "", ""
    output_line = {
        "completion": "Output: Q lines, one integer per query, in input order: the completion time `T`.",
        "turnaround": "Output: Q lines, one integer per query, in input order: the turnaround `T - t`, the time from the start "
                      "of the %s to its completion." % job,
        "lost": "Output: Q lines, one integer per query, in input order: the lost time `%s`, the part of the time "
                "between the start of the %s and its completion during which the %s was %s." % (lost, job, worker, idle),
    }[out_kind]
    explained = ("(In the example the first two intervals merge into one that lasts from time %d up to, but not including, "
                 "time %d: %s of %d units%s started at 0 is complete at exactly T = %d; one of %d units has to wait and is "
                 "complete at T = %d.%s)"
                 % (a, m, a_job, a - setup, with_setup, a, a - setup + 1, m + 1,
                    "" if out_kind == "completion" else " The lines printed for these two are %d and %d." % tuple(ex_printed[:2])))
    prompt = (
        "%s works on %s, but during certain time intervals it is %s and makes no progress. "
        "Write a program that answers queries about when %s will be complete.\n\n"
        "Input (standard input):\n"
        "%s"
        "The %s works on the %s at every moment from `t` on at which it is not %s. %sLet `T` be the earliest time "
        "at which exactly `%s` units of working time have passed since `t`, i.e. the part of `[t, T)` during which "
        "the %s is not %s has total length `%s`. Queries are independent of each other. After the last %s "
        "interval the %s is never %s again.\n\n"
        "%s\n\n"
        "Example input:\n```\n%s```\nExample output:\n```\n%s```\n"
        "%s\n\n"
        "Performance: with N and Q up to 200,000, walking through the %s intervals for every query "
        "is too slow; the program must run in about O((N + Q) log N). This is tested with a large input "
        "and a time limit.\n\n"
        % ("An " + worker if worker[0] in "aeiou" else "A " + worker, jobs, idle, a_job,
           input_text,
           worker, job, idle, setup_rule, work, worker, idle, work, pause, worker, idle,
           output_line, ex_in, ex_out, explained, pause)
    ) + H.FOOTER_STDIO

    def variant(old, new):
        out = ref.replace(old, new)
        assert out != ref, old
        return out
    wrong = [
        {"label": "no_merge", "why": "overlapping intervals not merged: idle time counted twice",
         "text": variant('''        if starts and s <= ends[-1]:
            if e > ends[-1]:
                ends[-1] = e
        else:
            starts.append(s)
            ends.append(e)''', '''        starts.append(s)
        ends.append(e)''')},
        {"label": "completion_at_freeze_start", "why": "work that is complete exactly when an interval begins is pushed past that interval",
         "text": variant("passed = bisect_left(active_before, target)", "passed = bisect_right(active_before, target)")},
        {"label": "start_inside_freeze", "why": "a start time inside an interval is treated as outside it",
         "text": variant('''        if j >= 0 and t < ends[j]:
            done = active_before[j]          # t lies inside interval j
        else:
            done = t - frozen[j + 1]''', '''        done = t - frozen[j + 1]''')},
        {"label": "interval_encoding", "why": W_END[enc][1], "text": program(REF, end=W_END[enc][0])},
        {"label": "query_fields_swapped", "why": "reads a query line as `%s` instead of `%s`" % (q_order[::-1], q_order),
         "text": program(REF, query="d, t" if q_order == "t d" else "t, d")},
    ]
    if out_kind != "completion":
        wrong.append({"label": "prints_completion_time", "why": "prints the completion time T instead of %s"
                      % {"turnaround": "the turnaround T - t", "lost": "the lost time " + lost}[out_kind],
                      "text": program(REF, out="completion")})
    if setup:
        wrong.append({"label": "setup_ignored", "why": "the set-up of %d time units of work is left out" % setup,
                      "text": program(REF, setup_=0)})
    wrong.append({"label": "walks_every_freeze", "why": "correct but O(N) per query", "text": program(WALK), "expect": "timeout"})

    def same_output(src, case):
        try:
            return run_program(src, case["stdin"]).split() == case["out"].split()
        except Exception:                    # noqa: BLE001 - a program that crashes on a case fails it
            return False
    alt = program(ALT_READLINE)
    assert all(same_output(alt, c) for c in cases) and all(same_output(wrong[-1]["text"], c) for c in small)
    for w in wrong:
        assert w["text"] != ref and (w.get("expect") == "timeout" or not all(same_output(w["text"], c) for c in small)), w["label"]
    return {"title": "Completion times across idle intervals (stdin/stdout)", "group": "algorithmic",
            "category": "algorithm", "difficulty": 4,
            "measures": "interval union + prefix sums + binary search, three boundary conditions, the stated input and output format, fast input handling, O((N+Q) log N)",
            "prompt": prompt, "verify_type": "stdio", "data": {"cases": cases},
            "ref": ref, "wrong": wrong, "_rules": {"layout": layout, "interval_form": enc, "query_form": q_order, "output": out_kind, "set_up": setup},
            "accept": [
                {"label": "readline_program", "why": "line-by-line input, list-of-pairs bookkeeping, output without a trailing newline, main guard",
                 "text": alt},
            ]}
