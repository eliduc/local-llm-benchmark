import re
UNITS = [('S', 1), ('M', 60), ('B', 300), ('H', 3600), ('D', 86400), ('W', 604800)]
SECONDS = dict(UNITS)
ORDER = [u for u, _ in UNITS]


def parse_span(text):
    s = text.strip()
    if not s or not re.fullmatch(r"(?:[+-]?(?:0|[1-9][0-9]*)[SMBHDW])+", s, re.I):
        raise ValueError("bad span")
    negative = s.startswith("-")
    parts = re.findall(r"(0|[1-9][0-9]*)([SMBHDW])", s, re.I)
    ranks = [ORDER.index(u if u in ORDER else u.swapcase()) for _, u in parts]
    if ranks != sorted(set(ranks)):
        raise ValueError("order")
    total = sum(int(n) * SECONDS[ORDER[r]] for (n, _), r in zip(parts, ranks))
    return -total if negative else total
