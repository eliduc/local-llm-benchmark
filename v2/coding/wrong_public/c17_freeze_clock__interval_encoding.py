import sys
from bisect import bisect_left, bisect_right


def main():
    data = sys.stdin.buffer.read().split()
    q, n = int(data[0]), int(data[1])
    base, first = 2, 2 + 2 * q
    spans = sorted((int(data[first + 2 * i]), int(data[first + 2 * i + 1]) + 1) for i in range(n))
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
        d, t = int(data[base + 2 * k]), int(data[base + 2 * k + 1])
        j = bisect_right(starts, t) - 1      # last interval that starts at or before t
        if j >= 0 and t < ends[j]:
            done = active_before[j]          # t lies inside interval j
        else:
            done = t - frozen[j + 1]
        target = done + d + 2
        passed = bisect_left(active_before, target)   # intervals that begin before the work is complete
        finish = target + frozen[passed]
        out.append(finish)
    sys.stdout.write("".join("%d\n" % x for x in out))


main()
