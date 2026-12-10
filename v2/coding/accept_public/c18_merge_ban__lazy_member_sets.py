def process(n, ops):
    parent = list(range(n + 1))
    size = [1] * (n + 1)
    foes = {}                  # representative -> set of people banned against that group

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def banned(ra, rb):        # does a recorded ban stand between these two groups?
        fa, fb = foes.get(ra, ()), foes.get(rb, ())
        if len(fa) <= len(fb):
            return any(find(x) == rb for x in fa)
        return any(find(x) == ra for x in fb)

    out = []
    for kind, a, b in ops:
        ra, rb = find(a), find(b)
        if kind == "same":
            out.append(ra == rb)
        elif kind == "ban":
            if ra == rb:
                out.append(False)
            else:
                foes.setdefault(ra, set()).add(b)
                foes.setdefault(rb, set()).add(a)
                out.append(True)
        elif ra == rb:
            out.append(False)
        elif banned(ra, rb):
            out.append(False)
        else:
            if size[ra] < size[rb]:
                ra, rb = rb, ra
            parent[rb] = ra
            size[ra] += size[rb]
            fa, fb = foes.pop(ra, None), foes.pop(rb, None)
            if fa is None or (fb is not None and len(fa) < len(fb)):
                fa, fb = fb, fa
            if fb:
                fa |= fb
            if fa:
                foes[ra] = fa
            out.append(True)
    return out + [len({find(x) for x in range(1, n + 1)})]
