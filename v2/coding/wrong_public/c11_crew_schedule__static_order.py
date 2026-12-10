def _fields(raw):
    priority, duration, deps = raw
    return duration, priority, deps


def start_times(tasks, workers):
    spec = {name: _fields(raw) for name, raw in tasks.items()}
    for name, (duration, priority, deps) in spec.items():
        for d in deps:
            if d not in spec:
                raise ValueError("unknown dependency")
    rank = {name: i for i, name in enumerate(sorted(spec))}

    def key(name):
        duration, priority, _ = spec[name]
        return (-duration, -priority, rank[name])

    order, placed = [], set()
    names = sorted(spec, key=key)
    while len(order) < len(spec):
        for n in names:
            if n not in placed and all(d in placed for d in spec[n][2]):
                order.append(n)
                placed.add(n)
                break
        else:
            raise ValueError("cycle")
    free = [0] * workers
    begun, done = {}, {}
    for n in order:
        w = min(range(workers), key=lambda i: free[i])
        begun[n] = max([free[w]] + [done[d] for d in spec[n][2]])
        done[n] = begun[n] + spec[n][0]
        free[w] = done[n]
    return begun
