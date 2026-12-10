def process(n, ops):
    parent = list(range(n + 1))
    banned = set()

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    out = []
    for op, a, b in ops:
        ra, rb = find(a), find(b)
        if op == "same":
            out.append(ra == rb)
        elif op == "ban":
            if ra == rb:
                out.append(False)
            else:
                banned.add((a, b))
                banned.add((b, a))
                out.append(True)
        else:
            if ra == rb:
                out.append(False)
            elif (a, b) in banned:
                out.append(False)
            else:
                parent[rb] = ra
                out.append(True)
    return out + [len({find(x) for x in range(1, n + 1)})]
