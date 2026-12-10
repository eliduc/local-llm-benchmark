import re

LAST_COL = "W"
MAX_ROW = 40
FUNCS = ('SUM', 'COUNT', 'MAX')
_NAME = re.compile(r"[A-Z][1-9][0-9]*")
_TOKEN = re.compile(r"[ \t]*(?:([0-9]+)|([A-Z]+[0-9]*)|(.))", re.S)


def _valid(name):
    return (isinstance(name, str) and _NAME.fullmatch(name) is not None
            and name[0] <= LAST_COL and int(name[1:]) <= MAX_ROW)


class _Error(Exception):
    def __init__(self, code):
        Exception.__init__(self, code)
        self.code = code


class _Syntax(Exception):
    pass


def _tokens(src):
    out, pos = [], 0
    src = src.rstrip(" \t")
    while pos < len(src):
        m = _TOKEN.match(src, pos)
        pos = m.end()
        if m.group(1) is not None:
            out.append(("num", int(m.group(1))))
        elif m.group(2) is not None:
            out.append(("word", m.group(2)))
        elif m.group(3) in "+-*/(),:":
            out.append((m.group(3), None))
        else:
            raise _Syntax()
    return out


def _parse(src):
    """Formula text -> tree. Raises _Syntax. Nodes: ("num", n) ("ref", name) ("neg", x)
    ("bin", op, a, b) ("call", func, [args]) with args being nodes or ("range", first, last)."""
    toks = _tokens(src)
    pos = 0

    def peek():
        return toks[pos][0] if pos < len(toks) else None

    def take(kind):
        nonlocal pos
        if peek() != kind:
            raise _Syntax()
        pos += 1
        return toks[pos - 1][1]

    def is_cell(word):
        return re.fullmatch(r"[A-Z]+[0-9]+", word) is not None

    def factor():
        nonlocal pos
        kind = peek()
        if kind == "-":
            pos += 1
            return ("neg", factor())
        if kind == "num":
            return ("num", take("num"))
        if kind == "(":
            pos += 1
            node = expr()
            take(")")
            return node
        if kind == "word":
            word = take("word")
            if word in FUNCS and peek() == "(":
                pos += 1
                args = [arg()]
                while peek() == ",":
                    pos += 1
                    args.append(arg())
                take(")")
                return ("call", word, args)
            if is_cell(word):
                return ("ref", word)
        raise _Syntax()

    def arg():
        nonlocal pos
        if (peek() == "word" and pos + 2 < len(toks) and toks[pos + 1][0] == ":" and toks[pos + 2][0] == "word"
                and is_cell(toks[pos][1]) and is_cell(toks[pos + 2][1])):
            first, last = toks[pos][1], toks[pos + 2][1]
            pos += 3
            return ("range", first, last)
        return expr()

    def term():
        nonlocal pos
        node = factor()
        while peek() in ("*", "/"):
            op = toks[pos][0]
            pos += 1
            node = ("bin", op, node, factor())
        return node

    def expr():
        nonlocal pos
        node = term()
        while peek() in ("+", "-"):
            op = toks[pos][0]
            pos += 1
            node = ("bin", op, node, term())
        return node

    node = expr()
    if pos != len(toks):
        raise _Syntax()
    return node


def _range_cells(first, last):
    """Cells of a range row by row: A1, B1, ..., A2, B2, ..."""
    return [chr(c) + str(r) for r in range(int(first[1:]), int(last[1:]) + 1)
            for c in range(ord(first[0]), ord(last[0]) + 1)]


def _references(node, out):
    """Collect every cell named by the tree; returns False if a reference or range is not valid."""
    kind = node[0]
    if kind == "ref":
        out.append(node[1])
        return _valid(node[1])
    if kind == "range":
        first, last = node[1], node[2]
        if not (_valid(first) and _valid(last) and first[0] <= last[0] and int(first[1:]) <= int(last[1:])):
            return False
        out.extend(_range_cells(first, last))
        return True
    ok = True
    if kind == "neg":
        ok = _references(node[1], out)
    elif kind == "bin":
        ok = _references(node[2], out) and _references(node[3], out)
    elif kind == "call":
        for a in node[2]:
            ok = _references(a, out) and ok
    return ok


class Sheet:
    def __init__(self):
        self._cells = {}       # name -> ("num", int) | ("text", str) | ("formula", tree, static error or None, refs)

    def set(self, cell, text):
        if not _valid(cell):
            raise ValueError("not a cell: %r" % (cell,))
        if text == "":
            self._cells.pop(cell, None)
        elif text.startswith("="):
            try:
                tree = _parse(text[1:])
            except _Syntax:
                self._cells[cell] = ("formula", None, "#SYNTAX!", ())
                return
            refs = []
            if _references(tree, refs):
                self._cells[cell] = ("formula", tree, None, tuple(refs))
            else:
                self._cells[cell] = ("formula", tree, "#REF!", ())
        elif re.fullmatch(r"-?[0-9]+", text):
            self._cells[cell] = ("num", int(text))
        else:
            self._cells[cell] = ("text", text)

    def get(self, cell):
        if not _valid(cell):
            raise ValueError("not a cell: %r" % (cell,))
        return self._value(cell, {})

    # ---- evaluation ----
    def _refs(self, name):
        entry = self._cells.get(name)
        return entry[3] if entry is not None and entry[0] == "formula" else ()

    def _reaches_cycle(self, start):
        state = {start: 1}                           # 1: on the current path, 2: finished
        stack = [(start, iter(self._refs(start)))]
        while stack:
            node, it = stack[-1]
            for nxt in it:
                seen = state.get(nxt)
                if seen == 1:
                    return True
                if seen is None:
                    state[nxt] = 1
                    stack.append((nxt, iter(self._refs(nxt))))
                    break
            else:
                state[node] = 2
                stack.pop()
        return False

    def _value(self, name, memo):
        if name in memo:
            return memo[name]
        entry = self._cells.get(name)
        if entry is None:
            value = None
        elif entry[0] != "formula":
            value = entry[1]
        elif entry[2] is not None:
            value = entry[2]
        elif self._reaches_cycle(name):
            value = "#CYCLE!"
        else:
            try:
                value = self._eval(entry[1], memo)
            except _Error as e:
                value = e.code
        memo[name] = value
        return value

    def _single(self, name, memo):
        entry = self._cells.get(name)
        if entry is None:
            return 0
        if entry[0] == "text":
            raise _Error("#VALUE!")
        value = self._value(name, memo)
        if isinstance(value, str):
            raise _Error(value)
        return value

    def _eval(self, node, memo):
        kind = node[0]
        if kind == "num":
            return node[1]
        if kind == "ref":
            return self._single(node[1], memo)
        if kind == "neg":
            return -self._eval(node[1], memo)
        if kind == "bin":
            a = self._eval(node[2], memo)
            b = self._eval(node[3], memo)
            op = node[1]
            if op == "+":
                return a + b
            if op == "-":
                return a - b
            if op == "*":
                return a * b
            if b == 0:
                raise _Error("#DIV/0!")
            q = abs(a) // abs(b)
            return q if (a < 0) == (b < 0) else -q
        values = []
        for a in node[2]:
            if a[0] == "range":
                for name in _range_cells(a[1], a[2]):
                    entry = self._cells.get(name)
                    if entry is None:
                        continue
                    if entry[0] == "text":
                        if node[1] == "COUNT":
                            values.append(0)
                        continue
                    value = self._value(name, memo)
                    if isinstance(value, str):
                        raise _Error(value)
                    values.append(value)
            else:
                values.append(self._eval(a, memo))
        if node[1] == "SUM":
            return sum(values)
        if node[1] == "MAX":
            return max(values) if values else 0
        if node[1] == "MIN":
            return min(values) if values else 0
        return len(values)
