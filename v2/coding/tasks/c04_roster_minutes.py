"""c04 - stdio sanity: shift durations across midnight, a break rule, ordered summary."""
from lib import harness as H

REF = '''\
import sys

LONG_MIN = <<L>> * 60      # a shift longer than this includes an unpaid break
BREAK = <<B>>


def minutes(hhmm):
    return int(hhmm[:2]) * 60 + int(hhmm[3:5])


def main():
    data = sys.stdin.read().split()
    n = int(data[0]) if data else 0
    paid = {}
    for i in range(n):
        name, start, end = data[1 + 3 * i: 4 + 3 * i]
        dur = minutes(end) - minutes(start)
        if dur <= 0:
            dur += 24 * 60
        if dur > LONG_MIN:
            dur -= BREAK
        paid[name] = paid.get(name, 0) + dur
    for name, total in sorted(paid.items(), key=lambda kv: (-kv[1], kv[0])):
        print(name, total)
    print("TOTAL", sum(paid.values()))


main()
'''

NAMES = ["amira", "bjorn", "chidi", "dalia", "emre", "freya", "goran", "hana", "idris", "jonas", "kaya", "lior"]


def solve(shifts, L, B, wrap="le", brk="gt", per="shift", tie="name"):
    """Oracle with switches for the usual mistakes (independent of the reference program)."""
    paid, order = {}, []
    for name, s, e in shifts:
        a = int(s[:2]) * 60 + int(s[3:]); b = int(e[:2]) * 60 + int(e[3:])
        dur = b - a
        if dur < 0 or (dur == 0 and wrap == "le"):
            dur += 1440
        if per == "shift" and (dur > L * 60 if brk == "gt" else dur >= L * 60):
            dur -= B
        if name not in paid:
            order.append(name)
        paid[name] = paid.get(name, 0) + dur
    if per == "person":
        for k in paid:
            if paid[k] > L * 60:
                paid[k] -= B
    names = sorted(paid, key=lambda k: (-paid[k], k)) if tie == "name" else sorted(order, key=lambda k: -paid[k])
    return "".join("%s %d\n" % (k, paid[k]) for k in names) + "TOTAL %d\n" % sum(paid.values())


def wrong_prog(L, B, **kw):
    # the oracle above, as a program with the given mistake switched on
    import inspect
    src = inspect.getsource(solve)
    return ("import sys\n\n" + src + "\n\ndata = sys.stdin.read().split()\nn = int(data[0]) if data else 0\n"
            "shifts = [tuple(data[1 + 3 * i: 4 + 3 * i]) for i in range(n)]\n"
            "sys.stdout.write(solve(shifts, %d, %d, **%r))\n" % (L, B, kw))


def build(rng):
    L = rng.choice([5, 6, 8])
    B = rng.choice([20, 30, 45])
    ref = H.fill(REF, L=L, B=B)

    def hm(m):
        m %= 1440
        return "%02d:%02d" % (m // 60, m % 60)

    cases, raw = [], []

    def add(shifts):
        raw.append(shifts)
        stdin = "%d\n" % len(shifts) + "".join("%s %s %s\n" % s for s in shifts)
        cases.append({"stdin": stdin, "out": solve(shifts, L, B)})

    n = rng.sample(NAMES, 6)
    add([])
    add([(n[0], "09:00", "12:30")])
    add([(n[0], "22:15", "03:45"), (n[1], "23:59", "00:01")])                       # across midnight
    add([(n[2], "07:30", "07:30"), (n[1], "10:00", "11:00")])                       # start == end: 24 hours
    s0 = rng.randrange(6, 10) * 60
    add([(n[0], hm(s0), hm(s0 + L * 60)), (n[1], hm(s0), hm(s0 + L * 60 + 1)),      # exactly L hours / one minute more
         (n[2], hm(s0), hm(s0 + L * 60 - 1))])
    half = L * 60 // 2 + 40                                                          # two shifts, each short, long together
    add([(n[3], hm(300), hm(300 + half)), (n[3], hm(900), hm(900 + half)), (n[4], hm(600), hm(600 + L * 60 - B + 1))])
    add([(n[5], "08:00", "10:00"), (n[1], "13:00", "15:00"), (n[0], "20:00", "22:00"), (n[3], "01:00", "03:00"),
         (n[2], "06:00", "07:00")])                                                  # ties: name order decides
    add([(n[4], hm(1380), hm(1380 + L * 60 + 30)), (n[4], "00:00", "00:00"), (n[0], "12:00", "11:59")])
    for _ in range(4):
        k = rng.randint(8, 30)
        people = rng.sample(NAMES, rng.randint(2, 7))
        sh = []
        for _ in range(k):
            a = rng.randrange(0, 1440, 5)
            d = rng.choice([30, 60, 120, 240, L * 60, L * 60 + 5, L * 60 - 5, 480, 600, 0, 1435])
            sh.append((rng.choice(people), hm(a), hm(a + d)))
        add(sh)

    ex = [(n[0], "22:00", "06:00"), (n[1], "09:00", hm(9 * 60 + L * 60)), (n[0], "12:00", "13:30"),
          (n[2], "08:15", hm(8 * 60 + 15 + L * 60 + 45))]
    ex_in = "%d\n" % len(ex) + "".join("%s %s %s\n" % s for s in ex)
    prompt = (
        "Write a program that summarises a shift roster.\n\n"
        "Input (standard input): the first line holds an integer N (0 <= N <= 10000). Each of the next N "
        "lines holds `name start end`, separated by single spaces: `name` is a lowercase word, `start` and "
        "`end` are 24-hour clock times in the form HH:MM.\n\n"
        "Rules:\n"
        "1. A shift lasts from `start` to `end`. If `end` is not later than `start`, the shift ends on the "
        "following day; in particular a shift whose `end` equals its `start` lasts exactly 24 hours.\n"
        "2. A shift that lasts strictly more than %d hours contains an unpaid break of %d minutes, which is "
        "subtracted from that shift. The rule is applied to each shift on its own, never to a person's sum.\n"
        "3. A person's paid minutes are the sum over all of that person's shifts.\n\n"
        "Output: one line `name minutes` per person, sorted by paid minutes descending and, for equal "
        "minutes, by name ascending; then a final line `TOTAL x` where x is the sum of all paid minutes. "
        "For N = 0 print only `TOTAL 0`.\n\n"
        "Example input:\n```\n%s```\nExample output:\n```\n%s```\n\n"
        % (L, B, ex_in, solve(ex, L, B))
    ) + H.FOOTER_STDIO

    wrong = [
        {"label": "equal_is_zero", "why": "start == end treated as a zero-length shift",
         "text": wrong_prog(L, B, wrap="lt")},
        {"label": "break_at_threshold", "why": "break subtracted from shifts of exactly the threshold length (>=)",
         "text": wrong_prog(L, B, brk="ge")},
        {"label": "break_per_person", "why": "break rule applied to a person's total instead of each shift",
         "text": wrong_prog(L, B, per="person")},
        {"label": "tie_input_order", "why": "equal totals left in input order instead of name order",
         "text": wrong_prog(L, B, tie="input")},
    ]
    return {"title": "Shift roster summary (stdin/stdout)", "group": "algorithmic", "category": "simulation",
            "difficulty": 2,
            "measures": "program-style I/O, clock arithmetic across midnight, per-item rule vs per-total, tie order",
            "prompt": prompt, "verify_type": "stdio", "data": {"cases": cases},
            "ref": ref, "wrong": wrong, "_rules": {"long_shift_hours": L, "break_minutes": B}, "_raw": raw}
