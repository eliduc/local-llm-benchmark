import re
UNITS = [('S', 1), ('M', 60), ('B', 300), ('H', 3600), ('D', 86400), ('W', 604800)]
SECONDS = dict(UNITS)
ORDER = [u for u, _ in UNITS]
SIGNS = ('-', '+')


def parse_span(text):
    s = text.strip()
    negative = s.startswith("-")
    if s[:1] in SIGNS:
        s = s[1:]
    if not s or not re.fullmatch(r"(?:[0-9]+[SMBHDW])+", s):
        raise ValueError("bad span")
    parts = re.findall(r"([0-9]+)([SMBHDW])", s)
    ranks = [ORDER.index(u) for _, u in parts]
    if ranks != sorted(set(ranks)):
        raise ValueError("order")
    total = sum(int(n) * SECONDS[u] for n, u in parts)
    return -total if negative else total
