import ast
import re

COMMENT = "%"
SEP = "="
PATH_SEP = "."
QUOTE = "'"
TRUE, FALSE = "true", "false"
_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _strip_comment(line):
    in_string = False
    for i, c in enumerate(line):
        if c == QUOTE and (i == 0 or line[i - 1] != "\\"):
            in_string = not in_string
        elif c == COMMENT and not in_string:
            return line[:i]
    return line


def _value(text):
    text = re.sub(r"\b%s\b" % TRUE, "True", text)
    text = re.sub(r"\b%s\b" % FALSE, "False", text)
    try:
        return ast.literal_eval(text)
    except Exception:
        raise ValueError("bad value")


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
            table = root
            for name in line[1:-1].split(PATH_SEP):
                if not _IDENT.fullmatch(name):
                    raise ValueError("bad section name")
                if name not in table:
                    table[name] = {}
                table = table[name]
                if not isinstance(table, dict):
                    raise ValueError("section name is already a value")
            continue
        key, sep, rest = line.partition(SEP)
        key = key.strip()
        if not sep or not _IDENT.fullmatch(key):
            raise ValueError("bad line")
        value = _value(rest.strip())
        if key in table:
            raise ValueError("duplicate key %r" % key)
        table[key] = value
    return root
