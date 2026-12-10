import re

COMMENT = "%"
SEP = "="
PATH_SEP = "."
QUOTE = "'"
TRUE, FALSE = "true", "false"
_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_WORD = re.compile(r"[-+]?[0-9]+|[A-Za-z]+")
_ESCAPES = {QUOTE: QUOTE, "\\": "\\", "n": "\n", "t": "\t"}


def _strip_comment(line):
    in_string, i = False, 0
    while i < len(line):
        c = line[i]
        if in_string:
            if c == "\\":
                i += 2
                continue
            if c == QUOTE:
                in_string = False
        elif c == QUOTE:
            in_string = True
        elif c == COMMENT:
            return line[:i]
        i += 1
    return line


def _skip(s, i):
    while i < len(s) and s[i] in " \t":
        i += 1
    return i


def _value(s, i):
    """Parse one value at s[i]; return (value, index after it)."""
    if i >= len(s):
        raise ValueError("value expected")
    if s[i] == QUOTE:
        out, i = [], i + 1
        while True:
            if i >= len(s):
                raise ValueError("unterminated string")
            c = s[i]
            if c == QUOTE:
                return "".join(out), i + 1
            if c == "\\":
                if i + 1 >= len(s) or s[i + 1] not in _ESCAPES:
                    raise ValueError("bad escape")
                out.append(_ESCAPES[s[i + 1]])
                i += 2
            else:
                out.append(c)
                i += 1
    if s[i] == "[":
        items, i = [], _skip(s, i + 1)
        if i < len(s) and s[i] == "]":
            return items, i + 1
        while True:
            v, i = _value(s, i)
            items.append(v)
            i = _skip(s, i)
            if i < len(s) and s[i] == "]":
                return items, i + 1
            if i >= len(s) or s[i] != ",":
                raise ValueError("',' or ']' expected")
            i = _skip(s, i + 1)
    m = _WORD.match(s, i)
    if not m:
        raise ValueError("bad value")
    word = m.group()
    if word.lower() == TRUE:
        return True, m.end()
    if word.lower() == FALSE:
        return False, m.end()
    if word[0].isalpha():
        raise ValueError("bad value %r" % word)
    return int(word), m.end()


def parse_config(text):
    root = {}
    table = root
    for raw in text.split("\n"):
        line = _strip_comment(raw).strip()
        if not line:
            continue
        if line[0] == "[":
            if line[-1] != "]":
                raise ValueError("bad section header")
            names = line[1:-1].split(PATH_SEP)
            table = root
            for depth, name in enumerate(names, 1):
                if not _IDENT.fullmatch(name):
                    raise ValueError("bad section name")
                if name not in table:
                    if depth < len(names):
                        raise ValueError("parent section %r does not exist" % name)
                    table[name] = {}
                table = table[name]
                if not isinstance(table, dict):
                    raise ValueError("section name is already a value")
            continue
        m = _IDENT.match(line)
        if not m:
            raise ValueError("key expected")
        key = m.group()
        rest = line[m.end():].lstrip()
        if not rest.startswith(SEP):
            raise ValueError("separator expected")
        rest = rest[len(SEP):].lstrip()
        value, end = _value(rest, 0)
        if rest[end:].strip():
            raise ValueError("unexpected text after the value")
        if key in table:
            raise ValueError("duplicate key %r" % key)
        table[key] = value
    return root
