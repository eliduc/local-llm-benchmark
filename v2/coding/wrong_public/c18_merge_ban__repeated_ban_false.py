def process(n, ops):
    parent = list(range(n + 1))
    foes = [None] * (n + 1)       # representative -> set of representatives it must never join

    def find(x):
        root = x
        while parent[root] != root:
            root = parent[root]
        while parent[x] != root:
            parent[x], x = root, parent[x]
        return root

    out = []
    for op, a, b in ops:
        ra, rb = find(a), find(b)
        if op == "same":
            out.append(ra == rb)
        elif op == "ban":
            if ra == rb:
                out.append(False)
            elif foes[ra] is not None and rb in foes[ra]:
                out.append(False)                 # the two groups are banned from each other already
            else:
                if foes[ra] is None:
                    foes[ra] = set()
                if foes[rb] is None:
                    foes[rb] = set()
                foes[ra].add(rb)
                foes[rb].add(ra)
                out.append(True)
        else:
            if ra == rb:
                out.append(False)
            elif foes[ra] is not None and rb in foes[ra]:
                out.append(False)
            else:
                fa = foes[ra] if foes[ra] is not None else set()
                fb = foes[rb] if foes[rb] is not None else set()
                if len(fa) < len(fb):             # move the smaller foe set
                    ra, rb, fa, fb = rb, ra, fb, fa
                parent[rb] = ra
                for f in fb:                      # everyone who banned rb now bans ra
                    foes[f].discard(rb)
                    foes[f].add(ra)
                    fa.add(f)
                foes[ra] = fa if fa else None
                foes[rb] = None
                out.append(True)
    return out + [len({find(x) for x in range(1, n + 1)})]
