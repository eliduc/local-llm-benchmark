"""Fixed-width table."""
from ..cells import to_text

SEPARATOR = ' | '


def render(rows, columns):
    if not columns:
        raise ValueError("at least one column is required")
    head = [c.upper() for c in columns]
    body = [[to_text(row.get(c)) for c in columns] for row in rows]
    widths = [max([len(head[i])] + [len(r[i]) for r in body]) for i in range(len(columns))]
    header = SEPARATOR.join(h.ljust(w) for h, w in zip(head, widths)).rstrip()
    lines = [header, '.' * len(header)]
    for row, texts in zip(rows, body):
        parts = []
        for c, text, w in zip(columns, texts, widths):
            if isinstance(row.get(c), (int, float)):
                parts.append(text.rjust(w))
            else:
                parts.append(text.ljust(w))
        lines.append(SEPARATOR.join(parts).rstrip())
    return "\n".join(lines) + "\n"
