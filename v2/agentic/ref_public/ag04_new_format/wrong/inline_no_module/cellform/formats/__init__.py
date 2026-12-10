"""Registry of output formats.  A format is a module with render(rows, columns) -> str."""
from . import csv_fmt, kv_fmt
from ..cells import is_number, to_text

WIDTH_LIMIT = 14
CUT_MARK = '+'
SEPARATOR = ' | '
RULE_CHAR = '.'


def _cut(text):
    if len(text) > WIDTH_LIMIT:
        return text[:WIDTH_LIMIT - 1] + CUT_MARK
    return text


def render(rows, columns):
    columns = list(columns)
    if not columns:
        raise ValueError("at least one column is required")
    head = [_cut(c.upper()) for c in columns]
    body = []
    for row in rows:
        body.append([(_cut(to_text(row.get(c))), is_number(row.get(c))) for c in columns])
    widths = [max([len(head[i])] + [len(cells[i][0]) for cells in body]) for i in range(len(columns))]
    lines = [SEPARATOR.join(h.ljust(w) for h, w in zip(head, widths)).rstrip(" ")]
    lines.append(RULE_CHAR * (sum(widths) + len(SEPARATOR) * (len(columns) - 1)))
    for cells in body:
        parts = [(text.rjust(w) if number else text.ljust(w)) for (text, number), w in zip(cells, widths)]
        lines.append(SEPARATOR.join(parts).rstrip(" "))
    return "".join(line + "\n" for line in lines)



class UnknownFormat(KeyError):
    """No format is registered under that name."""


_RENDERERS = {
    "csv": csv_fmt.render,
    "kv": kv_fmt.render,
    "rack": render,
}


def get_renderer(name):
    try:
        return _RENDERERS[name]
    except KeyError:
        raise UnknownFormat(name) from None


def available():
    return sorted(_RENDERERS)
