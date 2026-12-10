import sys


def main():
    data = sys.stdin.buffer.read().split()
    q, n = int(data[0]), int(data[1])
    base, first = 2, 2 + 2 * q
    spans = sorted((int(data[first + 2 * i]), int(data[first + 2 * i + 1])) for i in range(n))
    merged = []
    for s, e in spans:
        if merged and s <= merged[-1][1]:
            if e > merged[-1][1]:
                merged[-1][1] = e
        else:
            merged.append([s, e])
    out = []
    for k in range(q):
        d, t = int(data[base + 2 * k]), int(data[base + 2 * k + 1])
        now, left = t, d + 2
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
        out.append(finish)
    sys.stdout.write("".join("%d\n" % x for x in out))


main()
