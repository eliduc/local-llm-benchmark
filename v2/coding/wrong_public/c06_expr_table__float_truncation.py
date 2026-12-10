LEVELS = [(('#', '*', '+'), 'left'), (('-', '^'), 'right'), (('&', '/'), 'right')]      # lowest precedence first: (operators, associativity)
OPS = set(op for ops, _ in LEVELS for op in ops)
DIGITS = "0123456789"


def _apply(op, a, b):
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "^":
        return a if a >= b else b
    if op == "&":
        return a if a <= b else b
    if op == "#":
        return abs(a - b)
    if b == 0:
        raise ZeroDivisionError("division by zero")
    q = int(a / b)                             # truncates, but through a float
    return q if op == "/" else a - q * b        # '%': remainder with the sign of the left operand


def _tokens(expr):
    out, i = [], 0
    while i < len(expr):
        c = expr[i]
        if c in " \t":
            i += 1
        elif c in DIGITS:
            j = i
            while j < len(expr) and expr[j] in DIGITS:
                j += 1
            out.append(int(expr[i:j]))
            i = j
        elif c in "()" or c in OPS:
            out.append(c)
            i += 1
        else:
            raise ValueError("unexpected character %r" % c)
    return out


def evaluate(expr):
    toks = _tokens(expr)
    pos = 0

    def peek():
        return toks[pos] if pos < len(toks) else None

    def primary():
        nonlocal pos
        t = peek()
        if t is None:
            raise ValueError("operand expected")
        pos += 1
        if isinstance(t, int):
            return t
        if t == "-":
            return -primary()
        if t == "(":
            v = level(0)
            if peek() != ")":
                raise ValueError("')' expected")
            pos += 1
            return v
        raise ValueError("operand expected")

    def level(k):
        nonlocal pos
        if k == len(LEVELS):
            return primary()
        ops, assoc = LEVELS[k]
        left = level(k + 1)
        if assoc == "right":
            t = peek()
            if isinstance(t, str) and t in ops:
                pos += 1
                return _apply(t, left, level(k))
            return left
        while True:
            t = peek()
            if not (isinstance(t, str) and t in ops):
                return left
            pos += 1
            left = _apply(t, left, level(k + 1))

    value = level(0)
    if pos != len(toks):
        raise ValueError("unexpected token")
    return value
