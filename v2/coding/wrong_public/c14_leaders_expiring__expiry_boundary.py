import heapq
from collections import deque


def leaders(events, W):
    names = sorted({ev[2] for ev in events if ev[0] == "score"}, reverse=True)
    rank = {key: i for i, key in enumerate(names)}      # among equal totals the smallest rank leads
    totals = {}                 # key -> unexpired points (only keys with a positive total)
    heap = []                   # (-total, rank, key) snapshots; stale ones are skipped lazily
    live = deque()              # (time the points stop counting, key, points), in time order
    out = []

    def expire(now):
        while live and live[0][0] <= now:
            _, key, w = live.popleft()
            totals[key] -= w
            if totals[key] == 0:
                del totals[key]
            else:
                heapq.heappush(heap, (-totals[key], rank[key], key))

    for ev in events:
        if ev[0] == "score":
            _, t, key, w = ev
            expire(t)
            live.append((t + W, key, w))
            totals[key] = totals.get(key, 0) + w
            heapq.heappush(heap, (-totals[key], rank[key], key))
        else:
            expire(ev[1])
            while heap and totals.get(heap[0][2]) != -heap[0][0]:
                heapq.heappop(heap)
            if heap:
                lead, best = heap[0][2], -heap[0][0]
                out.append((lead, best))
            else:
                out.append('nobody')
    return out
