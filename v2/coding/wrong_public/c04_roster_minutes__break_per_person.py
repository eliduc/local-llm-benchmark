import sys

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


data = sys.stdin.read().split()
n = int(data[0]) if data else 0
shifts = [tuple(data[1 + 3 * i: 4 + 3 * i]) for i in range(n)]
sys.stdout.write(solve(shifts, 8, 20, **{'per': 'person'}))
