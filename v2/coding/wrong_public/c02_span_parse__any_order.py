import re
UNITS = [('S', 1), ('M', 60), ('B', 300), ('H', 3600), ('D', 86400), ('W', 604800)]
SECONDS = dict(UNITS)
SIGNS = ('-', '+')
_COMP = re.compile(r"(0|[1-9][0-9]*)([SMBHDW])")


def parse_span(text):
    s = text.strip()
    negative = s.startswith("-")
    if s[:1] in SIGNS:
        s = s[1:]
    if not s or not re.fullmatch(r"(?:(?:0|[1-9][0-9]*)[SMBHDW])+", s):
        raise ValueError("bad span")
    total = sum(int(n) * SECONDS[u] for n, u in _COMP.findall(s))
    return -total if negative else total
