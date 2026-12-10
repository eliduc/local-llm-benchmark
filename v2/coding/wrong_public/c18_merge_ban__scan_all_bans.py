def process(n, ops):
    group = list(range(n + 1))
    bans = []
    out = []
    for op, a, b in ops:
        ga, gb = group[a], group[b]
        if op == "same":
            out.append(ga == gb)
        elif op == "ban":
            if ga == gb:
                out.append(False)
            else:
                bans.append((a, b))
                out.append(True)
        else:
            if ga == gb:
                out.append(False)
            elif any({group[x], group[y]} == {ga, gb} for x, y in bans):
                out.append(False)
            else:
                for i in range(n + 1):
                    if group[i] == gb:
                        group[i] = ga
                out.append(True)
    return out + [len(set(group[1:]))]
