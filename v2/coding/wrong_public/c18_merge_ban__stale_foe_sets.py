def process(n, ops):
    parent = list(range(n + 1))
    foes = [set() for _ in range(n + 1)]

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
                foes[ra].add(rb)
                foes[rb].add(ra)
                out.append(True)
        else:
            if ra == rb:
                out.append(False)
            elif rb in foes[ra] or ra in foes[rb]:
                out.append(False)
            else:
                if len(foes[ra]) < len(foes[rb]):
                    ra, rb = rb, ra
                parent[rb] = ra
                foes[ra] |= foes[rb]
                out.append(True)
    return out + [len({find(x) for x in range(1, n + 1)})]
