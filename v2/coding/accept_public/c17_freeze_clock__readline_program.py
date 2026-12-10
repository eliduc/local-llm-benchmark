import sys
import bisect


def main():
    readline = sys.stdin.readline
    q, n = map(int, readline().split())
    jobs = [tuple(map(int, readline().split())) for _ in range(q)]
    spans = []
    for _ in range(n):
        s, e = map(int, readline().split())
        spans.append((s, e))
    spans.sort()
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
    for d, t in jobs:
        i = bisect.bisect_right(starts, t) - 1
        if i >= 0 and t < ends[i]:
            done = work_before[i]
        else:
            done = t - frozen_before[i + 1]
        target = done + d + 2
        finish = target + frozen_before[bisect.bisect_left(work_before, target)]
        answers.append(finish)
    print("\n".join(map(str, answers)), end="")


if __name__ == "__main__":
    main()
