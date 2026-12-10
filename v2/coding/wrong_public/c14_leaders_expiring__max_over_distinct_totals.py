from collections import deque


def leaders(events, W):
    totals, buckets, live, out = {}, {}, deque(), []

    def change(key, delta):
        old = totals.get(key, 0)
        if old:
            buckets[old].discard(key)
            if not buckets[old]:
                del buckets[old]
        new = old + delta
        if new:
            totals[key] = new
            buckets.setdefault(new, set()).add(key)
        else:
            del totals[key]

    for ev in events:
        now = ev[1]
        while live and live[0][0] < now:
            _, key, w = live.popleft()
            change(key, -w)
        if ev[0] == "score":
            _, t, key, w = ev
            live.append((t + W, key, w))
            change(key, w)
        elif buckets:
            best = max(buckets)
            lead = max(buckets[best])
            out.append((lead, best))
        else:
            out.append('nobody')
    return out
