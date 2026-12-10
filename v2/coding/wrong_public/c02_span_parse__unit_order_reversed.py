UNITS = [('W', 604800), ('D', 86400), ('H', 3600), ('B', 300), ('M', 60), ('S', 1)]          # (letter, seconds), in the order the notation requires
RANK = {u: i for i, (u, _) in enumerate(UNITS)}
SECONDS = dict(UNITS)
SIGNS = ('-', '+')


def parse_span(text):
    if not isinstance(text, str):
        raise ValueError("not a string")
    s = text.strip()
    negative = s.startswith("-")
    if s[:1] in SIGNS:
        s = s[1:]
    if not s:
        raise ValueError("empty span")
    total, last, i = 0, -1, 0
    while i < len(s):
        j = i
        while j < len(s) and s[j] in "0123456789":
            j += 1
        number = s[i:j]
        if not number or (len(number) > 1 and number[0] == "0"):
            raise ValueError("bad number at %d" % i)
        if j >= len(s) or s[j] not in RANK:
            raise ValueError("bad unit at %d" % j)
        if RANK[s[j]] <= last:
            raise ValueError("units out of order")
        last = RANK[s[j]]
        total += int(number) * SECONDS[s[j]]
        i = j + 1
    return -total if negative else total
