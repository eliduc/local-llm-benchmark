import heapq


def _fields(raw):
    priority, duration, deps = raw
    return duration, priority, deps


def start_times(tasks, workers):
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
    rank = {name: i for i, name in enumerate(sorted(spec, reverse=True))}     # the name tie-break

    def key(name):
        duration, priority, _ = spec[name]
        return (-duration, -priority, rank[name], name)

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
    return begun
