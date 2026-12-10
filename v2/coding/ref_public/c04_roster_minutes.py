import sys

LONG_MIN = 8 * 60      # a shift longer than this includes an unpaid break
BREAK = 20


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
