"""c30 - spec module (hard): a formula sheet. Parsing, a dependency graph with structural cycle
marking, an error taxonomy with a fixed precedence, ranges, and recalculation after every edit."""
from lib import harness as H

REF = r'''
import re

LAST_COL = "<<LASTCOL>>"
MAX_ROW = <<MAXROW>>
FUNCS = <<FUNCS>>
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
                    if entry is None or entry[0] == "text":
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
'''

FUNC_DOC = {
    "SUM": "`SUM` is the sum of the values (0 if there are none)",
    "MAX": "`MAX` is the largest value (0 if there are none)",
    "MIN": "`MIN` is the smallest value (0 if there are none)",
    "COUNT": "`COUNT` is the number of values",
}


def build(rng):
    # The seed decides the grid (8 last columns x 8 last rows) and the function set (SUM, COUNT and
    # MAX or MIN): 128 specifications, each stated in the prompt, each changing which cell names are
    # valid or which functions the grammar has. (Until 2026-12-08 there were three columns and
    # three rows, 18 specifications: 12 different prompt texts in 24 seeds. Apart from the cells on
    # the edge of the grid, the scripts below use columns A to E and rows 1 to 9 only, which every
    # grid holds.)
    last_col = rng.choice(["H", "J", "K", "M", "P", "T", "W", "Z"])
    max_row = rng.choice([20, 25, 30, 40, 50, 60, 75, 99])
    funcs = ["SUM"] + sorted(rng.sample(["MAX", "MIN", "COUNT"], 2))
    if "COUNT" not in funcs:
        funcs[-1] = "COUNT"                      # COUNT is always part of the instance (it carries its own rule)
    funcs = ["SUM"] + sorted(set(funcs) - {"SUM"})
    agg = [f for f in funcs if f in ("MAX", "MIN")][0]
    ref = H.fill(REF.lstrip("\n"), LASTCOL=last_col, MAXROW=max_row, FUNCS=repr(tuple(funcs)))
    Sheet = H.exec_source(ref)["Sheet"]
    bad_col = chr(ord(last_col) + 1) if last_col != "Z" else "AA"
    bad_row = max_row + 1

    scripts = []

    def play(label, ops):
        """ops: ("set", cell, text) or ("get", cell[, hand-checked value]). Expected values come from
        the reference; a hand-checked value, where given, must agree with it."""
        sh = Sheet()
        steps = []
        for op in ops:
            if op[0] == "set":
                try:
                    sh.set(op[1], op[2])
                    steps.append(("set", (op[1], op[2]), "call", None))
                except ValueError:
                    steps.append(("set", (op[1], op[2]), "raises", "ValueError"))
            else:
                try:
                    got = sh.get(op[1])
                except ValueError:
                    got = ValueError
                if len(op) > 2:
                    assert got == op[2], (label, op, got)
                steps.append(("get", (op[1],), "raises", "ValueError") if got is ValueError else ("get", (op[1],), "ret", got))
        scripts.append((label, steps))

    S = lambda cell, text: ("set", cell, text)
    G = lambda cell, *want: ("get", cell) + want
    base = [S("A1", "5"), S("A2", "7"), S("A4", "hello")]
    play("numbers, text, empty cells", base + [G("A1", 5), G("A2", 7), G("A3", None), G("A4", "hello"), S("A1", ""), G("A1", None)])
    play("arithmetic and precedence", base + [
        S("B1", "=A1+A2*2"), G("B1", 19), S("B2", "=(A1+A2)*2"), G("B2", 24), S("B3", "=-A1+2"), G("B3", -3),
        S("B4", "=--A1"), G("B4", 5), S("B5", "=10-4-3"), G("B5", 3), S("B6", "=100/5/2"), G("B6", 10),
        S("B7", "=2*3+4"), G("B7", 10), S("B8", "= 2 + 3 * 4 "), G("B8", 14), S("B9", "=-(A1-A2)*-3"), G("B9", -6)])
    play("division truncates toward zero", [S("A1", "=7/2"), G("A1", 3), S("A2", "=-7/2"), G("A2", -3), S("A3", "=7/-2"), G("A3", -3),
                                            S("A4", "=-7/-2"), G("A4", 3), S("A5", "=1/3"), G("A5", 0), S("A6", "=-1/3"), G("A6", 0)])
    play("an empty cell counts as 0 in arithmetic", [S("A1", "=B9+1"), G("A1", 1), S("A2", "=B9*5-C3"), G("A2", 0)])
    # "Integer arithmetic of unlimited size", "/ is integer division truncated toward zero": a
    # quotient taken through a float (int(a / b)) is exact only below 2**53. The hand-checked values
    # are exact integer arithmetic done here. (No hidden division was that large before 2026-12-05.)
    big = 10 ** 35 + 1
    play("division is exact for integers of any size", [
        S("A1", str(big)), G("A1", big), S("A2", "=A1/3"), G("A2", big // 3), S("A3", "=-A1/3"), G("A3", -(big // 3)),
        S("A4", "=A1*A1/7"), G("A4", big * big // 7), S("A5", "=%d/1" % (2 ** 53 + 1)), G("A5", 2 ** 53 + 1),
        S("A6", "=A1-A1/97*97"), G("A6", big % 97), S("A7", "-" + str(big)), G("A7", -big), S("A8", "=A7/-1001"), G("A8", big // 1001),
        S("B1", "=SUM(A1:A1, A1)/7"), G("B1", 2 * big // 7), S("B2", "=%d/%d" % (3 * 10 ** 24 + 7, 7)), G("B2", (3 * 10 ** 24 + 7) // 7),
        S("B3", "=A1/A1"), G("B3", 1), S("B4", "=(A1+1)/(A1-1)"), G("B4", 1), S("B5", "=A1*3/A1"), G("B5", 3)])
    assert all(int(a / b) != a // b for a, b in ((big, 3), (big * big, 7), (2 ** 53 + 1, 1), (2 * big, 7)))
    play("text cells", base + [
        S("B1", "=A4+1"), G("B1", "#VALUE!"), S("B2", "=SUM(A1:A4)"), G("B2", 12), S("B3", "=COUNT(A1:A4)"), G("B3", 2),
        S("B4", "=SUM(A4)"), G("B4", "#VALUE!"), S("B5", "=SUM(A4, 1)"), G("B5", "#VALUE!"), S("B6", "=COUNT(A4:A4)"), G("B6", 0)])
    play("division by zero and propagation", base + [
        S("B1", "=1/0"), G("B1", "#DIV/0!"), S("B2", "=A1/(A2-7)"), G("B2", "#DIV/0!"), S("B3", "=B1+1"), G("B3", "#DIV/0!"),
        S("B4", "=SUM(A1:B1)"), G("B4", "#DIV/0!"), S("B5", "=COUNT(B1:B1)"), G("B5", "#DIV/0!"), S("B6", "=0/5"), G("B6", 0)])
    play("the first error met wins", base + [
        S("B1", "=A4+1/0"), G("B1", "#VALUE!"), S("B2", "=1/0+A4"), G("B2", "#DIV/0!"), S("B3", "=SUM(1/0, A4)"), G("B3", "#DIV/0!"),
        S("B4", "=SUM(A4, 1/0)"), G("B4", "#VALUE!"), S("B5", "=(A4+1)/0"), G("B5", "#VALUE!")])
    play("syntax errors", base + [
        S("B1", "=1+"), G("B1", "#SYNTAX!"), S("B2", "=SUM()"), G("B2", "#SYNTAX!"), S("B3", "=a1"), G("B3", "#SYNTAX!"),
        S("B4", "=1 2"), G("B4", "#SYNTAX!"), S("B5", "=AVG(A1:A2)"), G("B5", "#SYNTAX!"), S("B6", "=(1"), G("B6", "#SYNTAX!"),
        S("B7", "="), G("B7", "#SYNTAX!"), S("B8", "=1.5"), G("B8", "#SYNTAX!"), S("B9", "=+1"), G("B9", "#SYNTAX!"),
        S("C1", "=A1:A2"), G("C1", "#SYNTAX!"), S("C2", "=SUM(A1:A2"), G("C2", "#SYNTAX!"), S("C3", "=SUM(A1,)"), G("C3", "#SYNTAX!"),
        S("C4", "=sum(A1:A2)"), G("C4", "#SYNTAX!"), S("C5", "=A1 $ 2"), G("C5", "#SYNTAX!"), S("C6", "=B1+1"), G("C6", "#SYNTAX!"),
        S("C7", "=1)"), G("C7", "#SYNTAX!"), S("C8", "=SUM"), G("C8", "#SYNTAX!")])
    play("reference errors", base + [
        S("B1", "=%s1" % bad_col), G("B1", "#REF!"), S("B2", "=A0+1"), G("B2", "#REF!"), S("B3", "=A%d" % bad_row), G("B3", "#REF!"),
        S("B4", "=SUM(B2:A1)"), G("B4", "#REF!"), S("B5", "=SUM(A2:A1)"), G("B5", "#REF!"), S("B6", "=1/0+%s1" % bad_col), G("B6", "#REF!"),
        S("B7", "=A4+A%d" % bad_row), G("B7", "#REF!"), S("B8", "=%s1+" % bad_col), G("B8", "#SYNTAX!"),
        S("B9", "=SUM(A1:%s2)" % bad_col), G("B9", "#REF!"), S("C1", "=A01"), G("C1", "#REF!"), S("C2", "=B1+1"), G("C2", "#REF!"),
        S("C3", "=SUM(A1:A%d)" % max_row), G("C3", 12), S("C4", "=%s%d+1" % (last_col, max_row)), G("C4", 1)])
    play("cycles", [
        S("C1", "=C2+1"), S("C2", "=C1+1"), G("C1", "#CYCLE!"), G("C2", "#CYCLE!"),
        S("C3", "=C1*0"), G("C3", "#CYCLE!"), S("C4", "=SUM(C1:C3)"), G("C4", "#CYCLE!"),
        S("C5", "=1/0+C1"), G("C5", "#CYCLE!"), S("C6", "=C6"), G("C6", "#CYCLE!"),
        S("C7", "=%s1+C1" % bad_col), G("C7", "#REF!"), S("D1", "=C7"), G("D1", "#REF!"),
        S("D2", "=1+"), S("D3", "=D2+D3"), G("D3", "#CYCLE!"), S("D4", "=D5"), S("D5", "=D2"), G("D4", "#SYNTAX!"),
        S("E1", "hello"), S("E2", "=E1+C1"), G("E2", "#CYCLE!"), S("E3", "=COUNT(C1:C1, 1/0)"), G("E3", "#CYCLE!"),
        S("C2", "4"), G("C1", 5), G("C3", 0), G("C4", 9), G("C5", "#DIV/0!"), G("C6", "#CYCLE!"), G("E2", "#VALUE!"), G("E3", "#DIV/0!")])
    play("long cycle and its dependants", [
        S("A1", "=A2"), S("A2", "=A3"), S("A3", "=A4+1"), S("A4", "=A1*2"), S("B1", "=SUM(A1:A1)"), S("B2", "=B1"), S("B3", "=7"),
        G("A3", "#CYCLE!"), G("B2", "#CYCLE!"), G("B3", 7), S("A4", "10"), G("A1", 11), G("B2", 11)])
    play("values follow every edit", base + [
        S("B1", "=A1+A2*2"), S("B2", "=B1+1"), G("B2", 20), S("A1", "6"), G("B1", 20), G("B2", 21), S("A2", ""), G("B2", 7),
        S("A2", "x"), G("B1", "#VALUE!"), G("B2", "#VALUE!"), S("A2", "=A1"), G("B2", 19), S("B1", "3"), G("B2", 4), S("B1", ""), G("B2", 1)])
    play("what counts as a number", [
        S("A1", " 5"), G("A1", " 5"), S("A2", "+5"), G("A2", "+5"), S("A3", "5.0"), G("A3", "5.0"), S("A4", "-5"), G("A4", -5),
        S("A5", "007"), G("A5", 7), S("A6", "-"), G("A6", "-"), S("A7", "1e3"), G("A7", "1e3"), S("A8", "--5"), G("A8", "--5"),
        S("A9", "5 "), G("A9", "5 "), S("B1", "=A1+1"), G("B1", "#VALUE!"), S("B2", "=A4*A5"), G("B2", -35), S("B3", "-0"), G("B3", 0)])
    play("functions", base + [
        S("B1", "=COUNT(1, A1, A1:A2)"), G("B1", 4), S("B2", "=%s(B5:B9)" % agg), G("B2", 0), S("B3", "=SUM(B5:B9)"), G("B3", 0),
        S("B4", "=%s(-5, -3)" % agg), G("B4", -3 if agg == "MAX" else -5), S("C1", "=SUM(%s(A1:A2), COUNT(A1:A4))*2" % agg),
        G("C1", 18 if agg == "MAX" else 14), S("C2", "=SUM(A1:A2, A1:A2, 1)"), G("C2", 25), S("C3", "=COUNT(D1:D9)"), G("C3", 0),
        S("C4", "=COUNT(A1+A2)"), G("C4", 1), S("C5", "=SUM(A1:A1)-SUM(A2:A2)"), G("C5", -2), S("C6", "=%s(A1:A4)" % agg),
        G("C6", 7 if agg == "MAX" else 5), S("C7", "=SUM(A3)"), G("C7", 0), S("C8", "=COUNT(A3)"), G("C8", 1), S("C9", "=COUNT(A3:A3)"), G("C9", 0)])
    play("errors inside a range are met row by row", [
        S("A1", "1"), S("B1", "=1/0"), S("A2", "=1+"), S("B2", "2"), S("C1", "=SUM(A1:B2)"), G("C1", "#DIV/0!"),
        S("B1", "5"), G("C1", "#SYNTAX!"), S("A2", "word"), G("C1", 8)])
    play("invalid cell names raise ValueError", [
        S("a1", "1"), S("A0", "1"), S("%s1" % bad_col, "1"), S("A%d" % bad_row, "x"), S("", "1"), S("A01", "1"), S("1A", "1"),
        G("A0"), G("%s1" % bad_col), G("a1"), G(""), G("A1 "), S("A1", "2"), G("A1", 2), G("%s%d" % (last_col, max_row), None)])

    cells = ["A1", "A2", "A3", "B1", "B2", "B3", "C1", "C2", "C3"]

    def rformula(allowed, depth=0):
        """A random formula that mostly refers to `allowed` cells (earlier ones, so cycles stay rare)."""
        pool = allowed if allowed and rng.random() < 0.9 else cells
        r = rng.random()
        if depth >= 3 or r < 0.25:
            return rng.choice([str(rng.randint(0, 9)), rng.choice(pool), rng.choice(pool)])
        if r < 0.60:
            return "%s%s%s" % (rformula(allowed, depth + 1), rng.choice("+-*//"), rformula(allowed, depth + 1))
        if r < 0.68:
            return "(%s)" % rformula(allowed, depth + 1)
        if r < 0.74:
            return "-%s" % rformula(allowed, depth + 1)
        c1, c2 = rng.choice(pool), rng.choice(pool)
        first = min(c1[0], c2[0]) + min(c1[1], c2[1])
        last = max(c1[0], c2[0]) + max(c1[1], c2[1])
        args = ["%s:%s" % (first, last)] + ([rformula(allowed, depth + 1)] if rng.random() < 0.3 else [])
        return "%s(%s)" % (rng.choice(funcs), ", ".join(args))

    def rtext(k):
        r = rng.random()
        if r < 0.25:
            return str(rng.randint(-9, 20))
        if r < 0.45:
            return rng.choice(["note", "", "n/a", "0"])
        return "=" + rformula(cells[:k])

    # At least 40 random sheets, and more until every kind of result below has been read 8 times. Up
    # to 80 sheets every sheet is kept; beyond that (rare seeds on which cycles hardly ever come up)
    # only sheets that add a result kind still missing are kept, so the battery stays bounded.
    need = ("#CYCLE!", "#DIV/0!", "#VALUE!", "int")
    n_random, n_tries, kinds = 0, 0, {}
    while n_random < 40 or not all(kinds.get(k, 0) >= 8 for k in need):
        n_tries += 1
        assert n_tries < 5000, kinds
        ops = []
        for _ in range(rng.randint(5, 12)):
            k = rng.randrange(len(cells))
            ops.append(S(cells[k], rtext(k)))
        ops += [G(c) for c in cells]
        for _ in range(2):
            k = rng.randrange(len(cells))
            ops.append(S(cells[k], rng.choice(["3", "", "txt", "0", rtext(k)])))
        ops += [G(c) for c in cells]
        play("random sheet %d" % (n_random + 1), ops)
        found = {}
        for st in scripts[-1][1]:
            if st[0] == "get":
                key = st[3] if isinstance(st[3], str) and st[3].startswith("#") else type(st[3]).__name__
                found[key] = found.get(key, 0) + 1
        if n_random >= 80 and not any(found.get(k) for k in need if kinds.get(k, 0) < 8):
            scripts.pop()
            continue
        n_random += 1
        for key, count in found.items():
            kinds[key] = kinds.get(key, 0) + count

    rows = "\n".join("    (%r, %r)," % ("script %d (%s)" % (i + 1, lab), steps) for i, (lab, steps) in enumerate(scripts))
    asserts = H.py_prelude() + ("_T_scripts = [\n" + rows + "\n]\n"
                                "for _T_label, _T_steps in _T_scripts:\n"
                                "    _T_script(_T_label, Sheet(), _T_steps)\n")

    fdoc = "; ".join(FUNC_DOC[f] for f in funcs)
    prompt = (
        "Write a Python class `Sheet`: a small spreadsheet engine. `Sheet()` takes no arguments and starts "
        "with every cell empty.\n\n"
        "CELLS. A cell name is one capital letter `A`..`%s` followed by a row number `1`..`%d` written without "
        "leading zeros: `A1`, `%s%d`. `set` and `get` raise `ValueError` for any other name.\n\n"
        "`set(cell, text)` - `text` is always a `str`:\n"
        "- `\"\"` empties the cell;\n"
        "- text starting with `=` makes the cell a formula cell (the formula is the rest of the text);\n"
        "- an optional `-` followed by one or more digits and nothing else makes it a number cell (`\"-5\"`, "
        "`\"007\"`); so `\" 5\"`, `\"+5\"`, `\"5.0\"` and `\"1e3\"` are NOT numbers;\n"
        "- any other text makes it a text cell holding that string unchanged.\n\n"
        "`get(cell)` returns `None` for an empty cell, the `int` of a number cell, the `str` of a text cell, and "
        "for a formula cell its `int` result or one of the error strings `\"#SYNTAX!\"`, `\"#REF!\"`, "
        "`\"#CYCLE!\"`, `\"#DIV/0!\"`, `\"#VALUE!\"`. Results always reflect the current contents of all "
        "cells: after any `set`, every later `get` behaves as if everything had been recomputed.\n\n"
        "FORMULA GRAMMAR (spaces and tabs between tokens are ignored)\n"
        "```\n"
        "expr   := term (('+' | '-') term)*\n"
        "term   := factor (('*' | '/') factor)*\n"
        "factor := '-' factor | NUMBER | CELL | FUNC '(' arg (',' arg)* ')' | '(' expr ')'\n"
        "arg    := CELL ':' CELL | expr\n"
        "FUNC   := %s\n"
        "NUMBER := one or more digits\n"
        "CELL   := one or more capital letters followed by one or more digits\n"
        "```\n"
        "`+ - *` are integer arithmetic of unlimited size; `/` is integer division truncated toward zero "
        "(`-7/2` is -3). `CELL ':' CELL` is a range: all cells of the rectangle whose top-left corner is the "
        "first cell and whose bottom-right corner is the second.\n\n"
        "VALUE OF A FORMULA CELL - apply these steps in this order:\n"
        "1. If the formula does not match the grammar, the value is `\"#SYNTAX!\"`.\n"
        "2. Otherwise, if any CELL in it is not a valid cell name (for example `%s1`, `A0`, `A%d`, `A01`), or "
        "any range does not go from a top-left to a bottom-right corner (first column <= second column and "
        "first row <= second row), the value is `\"#REF!\"`. A formula whose value is `#SYNTAX!` or `#REF!` "
        "refers to no cells.\n"
        "3. Otherwise the formula *refers to* every cell named in it, including every cell of each range - "
        "whether or not that cell would influence the result. If the cell is part of a reference cycle, "
        "or refers directly or through other formula cells to a cell that is, the value is `\"#CYCLE!\"`. "
        "This takes precedence over everything in step 4.\n"
        "4. Otherwise evaluate the formula: the left operand of an operator before the right one, the "
        "arguments of a function from left to right, the cells of a range row by row (`A1, B1, ..., A2, "
        "B2, ...`). The FIRST error met ends the evaluation and is the value of the formula:\n"
        "   - a single cell reference (a CELL outside a range): an empty cell counts as 0; a number cell or a "
        "formula cell with an `int` result gives that number; a text cell is the error `\"#VALUE!\"`; a "
        "formula cell whose value is an error string gives that same error;\n"
        "   - a range contributes values: the numbers of its number cells and of its formula cells with an "
        "`int` result. Empty cells and text cells in a range are skipped. A formula cell in the range whose "
        "value is an error string gives that error;\n"
        "   - every non-range argument of a function contributes one value;\n"
        "   - %s;\n"
        "   - dividing by zero is the error `\"#DIV/0!\"`.\n\n"
        "Example:\n"
        "```\n"
        "s = Sheet()\n"
        "s.set('A1', '5'); s.set('A2', 'n/a'); s.set('A3', '=A1*2')\n"
        "s.set('B1', '=SUM(A1:A3)')      # 15: the text cell is skipped\n"
        "s.set('B2', '=A2+1')            # '#VALUE!'\n"
        "s.set('B3', '=1/0+B3')          # '#CYCLE!' (step 3 before step 4)\n"
        "s.set('A1', '=B1')              # now A1, A3 and B1 are '#CYCLE!'\n"
        "```\n\n"
        % (last_col, max_row, last_col, max_row, " | ".join("'%s'" % f for f in funcs), bad_col, bad_row, fdoc)
    ) + H.footer_python("the class `Sheet`")
    ex = Sheet()
    for c, t in (("A1", "5"), ("A2", "n/a"), ("A3", "=A1*2"), ("B1", "=SUM(A1:A3)"), ("B2", "=A2+1"), ("B3", "=1/0+B3")):
        ex.set(c, t)
    assert (ex.get("B1"), ex.get("B2"), ex.get("B3")) == (15, "#VALUE!", "#CYCLE!")
    ex.set("A1", "=B1")
    assert (ex.get("A1"), ex.get("A3"), ex.get("B1")) == ("#CYCLE!",) * 3

    def variant(old, new, count=1):
        assert ref.count(old) == count, (old, ref.count(old))
        return ref.replace(old, new)
    wrong = [
        {"label": "floor_division", "why": "Python // instead of truncation toward zero",
         "text": variant("            q = abs(a) // abs(b)\n            return q if (a < 0) == (b < 0) else -q\n", "            return a // b\n")},
        {"label": "text_in_range_is_error", "why": "a text cell inside a range gives #VALUE! instead of being skipped",
         "text": variant("                    if entry is None or entry[0] == \"text\":\n                        continue\n",
                         "                    if entry is None:\n                        continue\n"
                         "                    if entry[0] == \"text\":\n                        raise _Error(\"#VALUE!\")\n")},
        {"label": "cycle_found_while_evaluating", "why": "cycles detected lazily during evaluation: an earlier error hides #CYCLE!",
         "text": variant("        elif self._reaches_cycle(name):\n            value = \"#CYCLE!\"\n        else:\n            try:\n"
                         "                value = self._eval(entry[1], memo)\n            except _Error as e:\n                value = e.code\n",
                         "        else:\n            memo[name] = _Error\n            try:\n"
                         "                value = self._eval(entry[1], memo)\n            except _Error as e:\n                value = e.code\n")
                 .replace("        if name in memo:\n            return memo[name]\n",
                          "        if name in memo:\n            if memo[name] is _Error:\n                raise _Error(\"#CYCLE!\")\n            return memo[name]\n")},
        {"label": "ref_error_found_while_evaluating", "why": "#REF! raised only when the bad reference is reached during evaluation",
         "text": variant("            if _references(tree, refs):\n                self._cells[cell] = (\"formula\", tree, None, tuple(refs))\n"
                         "            else:\n                self._cells[cell] = (\"formula\", tree, \"#REF!\", ())\n",
                         "            _references(tree, refs)\n            self._cells[cell] = (\"formula\", tree, None, tuple(r for r in refs if _valid(r)))\n")
                 .replace("        entry = self._cells.get(name)\n        if entry is None:\n            return 0\n",
                          "        if not _valid(name):\n            raise _Error(\"#REF!\")\n        entry = self._cells.get(name)\n        if entry is None:\n            return 0\n")
                 .replace("            if a[0] == \"range\":\n",
                          "            if a[0] == \"range\" and not _references(a, []):\n                raise _Error(\"#REF!\")\n            if a[0] == \"range\":\n")},
        {"label": "stale_values", "why": "computed values are cached and not recomputed when another cell changes",
         "text": variant("        return self._value(cell, {})\n", "        return self._value(cell, self._memo)\n")
                 .replace("        self._cells = {}       #", "        self._memo = {}\n        self._cells = {}       #")
                 .replace("        if not _valid(cell):\n            raise ValueError(\"not a cell: %r\" % (cell,))\n        if text == \"\":\n",
                          "        if not _valid(cell):\n            raise ValueError(\"not a cell: %r\" % (cell,))\n        self._memo.pop(cell, None)\n        if text == \"\":\n")},
        {"label": "lenient_numbers", "why": "int(text) decides what a number is: ' 5' and '+5' become numbers",
         "text": variant("        elif re.fullmatch(r\"-?[0-9]+\", text):\n            self._cells[cell] = (\"num\", int(text))\n        else:\n"
                         "            self._cells[cell] = (\"text\", text)\n",
                         "        else:\n            try:\n                self._cells[cell] = (\"num\", int(text))\n"
                         "            except ValueError:\n                self._cells[cell] = (\"text\", text)\n")},
        {"label": "count_counts_text", "why": "COUNT also counts text cells of a range",
         "text": variant("                    if entry is None or entry[0] == \"text\":\n                        continue\n",
                         "                    if entry is None:\n                        continue\n"
                         "                    if entry[0] == \"text\":\n                        if node[1] == \"COUNT\":\n"
                         "                            values.append(0)\n                        continue\n")},
        {"label": "range_by_columns", "why": "ranges scanned column by column: a different error is met first",
         "text": variant("    return [chr(c) + str(r) for r in range(int(first[1:]), int(last[1:]) + 1)\n"
                         "            for c in range(ord(first[0]), ord(last[0]) + 1)]\n",
                         "    return [chr(c) + str(r) for c in range(ord(first[0]), ord(last[0]) + 1)\n"
                         "            for r in range(int(first[1:]), int(last[1:]) + 1)]\n")},
        {"label": "empty_reference_is_error", "why": "a reference to an empty cell gives #VALUE! instead of 0",
         "text": variant("        if entry is None:\n            return 0\n        if entry[0] == \"text\":\n",
                         "        if entry is None or entry[0] == \"text\":\n")},
        {"label": "float_truncation", "why": "int(a / b): truncation through a float, wrong from 2**53 on although the integers are of unlimited size",
         "text": variant("            q = abs(a) // abs(b)\n            return q if (a < 0) == (b < 0) else -q\n", "            return int(a / b)\n")},
    ]
    for w in wrong:                           # on every seed: the hidden scripts catch each of them
        assert H.failed_scripts(w["text"], "Sheet", scripts), w["label"]
    return {"title": "Spec module: formula sheet with error precedence and cycles", "group": "spec-module",
            "category": "spec-module", "difficulty": 5,
            "measures": "a full small interpreter to a written spec: grammar, static vs structural vs evaluation errors in a fixed order, ranges, recalculation",
            "prompt": prompt, "verify_type": "python", "data": {"asserts": asserts},
            "ref": ref, "wrong": wrong, "_rules": {"last_column": last_col, "last_row": max_row, "functions": list(funcs)}}
