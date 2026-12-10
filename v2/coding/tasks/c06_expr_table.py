"""c06 - parsing: integer expressions over a SEEDED operator table (non-standard precedence and
associativity, truncating division, unary minus). A memorised arithmetic evaluator fails."""
from fractions import Fraction
import math

from lib import harness as H

REF = '''\
LEVELS = <<LEVELS>>      # lowest precedence first: (operators, associativity)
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
    q = abs(a) // abs(b)
    if (a < 0) != (b < 0):
        q = -q
    return q if op == "/" else a - q * b        # '%': remainder with the sign of the left operand


def _tokens(expr):
    out, i = [], 0
    while i < len(expr):
        c = expr[i]
        if c in " \\t":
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
'''

MEANING = {
    "+": "`a + b` is the sum",
    "-": "`a - b` is the difference",
    "*": "`a * b` is the product",
    "/": "`a / b` is the quotient truncated toward zero (`7 / 2` is 3 and `-7 / 2` is -3, not -4)",
    "%": "`a % b` is the remainder that goes with that division: `a - (a / b) * b`, so it has the sign of "
         "`a` (`-7 % 3` is -1, `7 % -3` is 1)",
    "^": "`a ^ b` is the larger of the two values",
    "&": "`a & b` is the smaller of the two values",
    "#": "`a # b` is the absolute difference `|a - b|`",
}


def sem(op, a, b):
    """Independent semantics for the tree oracle (exact rational arithmetic for / and %)."""
    if op == "+": return a + b
    if op == "-": return a - b
    if op == "*": return a * b
    if op == "^": return max(a, b)
    if op == "&": return min(a, b)
    if op == "#": return abs(a - b)
    if b == 0:
        raise ZeroDivisionError
    q = math.trunc(Fraction(a, b))
    return q if op == "/" else a - q * b


def value(node):
    if node[0] == "num":
        return node[1]
    if node[0] == "neg":
        return -value(node[1])
    return sem(node[1], value(node[2]), value(node[3]))


def render(node, prec, rng, loose=True):
    """Text of a tree with only the parentheses the table requires (plus optional redundant ones)."""
    def sp():
        return rng.choice(["", " ", " ", "  "]) if loose else " "
    if node[0] == "num":
        s = str(node[1])
    elif node[0] == "neg":
        inner = render(node[1], prec, rng, loose)
        s = "-" + ("(" + inner + ")" if node[1][0] == "bin" else inner)
    else:
        _, op, l, r = node
        k, assoc = prec[op]
        ls, rs = render(l, prec, rng, loose), render(r, prec, rng, loose)
        if l[0] == "bin" and (prec[l[1]][0] < k or (prec[l[1]][0] == k and assoc == "right")):
            ls = "(" + ls + ")"
        if r[0] == "bin" and (prec[r[1]][0] < k or (prec[r[1]][0] == k and assoc == "left")):
            rs = "(" + rs + ")"
        s = ls + sp() + op + sp() + rs
        if loose and rng.random() < 0.08:
            s = "(" + sp() + s + sp() + ")"
    return s


def rand_tree(rng, ops, depth):
    if depth == 0 or rng.random() < 0.18:
        leaf = ("num", rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 20, 37]))
        return ("neg", leaf) if rng.random() < 0.15 else leaf
    if rng.random() < 0.08:
        return ("neg", rand_tree(rng, ops, depth - 1))
    return ("bin", rng.choice(ops), rand_tree(rng, ops, depth - 1), rand_tree(rng, ops, depth - 1))


def make_table(rng):
    while True:
        ops = ["+", "-", "*", "/"] + rng.sample(["%", "^", "&", "#"], rng.choice([2, 3]))
        rng.shuffle(ops)
        cut = sorted(rng.sample(range(1, len(ops)), 2))
        groups = [ops[:cut[0]], ops[cut[0]:cut[1]], ops[cut[1]:]]
        if any(len(g) > 3 for g in groups):
            continue
        levels = [(tuple(sorted(g)), rng.choice(["left", "right"])) for g in groups]
        prec = {op: (i, a) for i, (g, a) in enumerate(levels) for op in g}
        nonstandard = prec["+"][0] >= prec["*"][0] or prec["-"][0] >= prec["/"][0]
        right_matters = any(a == "right" and set(g) & set("-/%#") for g, a in levels)
        left_matters = any(a == "left" and set(g) & set("-/%#") for g, a in levels)
        if nonstandard and right_matters and left_matters:
            return levels, prec


def build(rng):
    levels, prec = make_table(rng)
    ops = [op for g, _ in levels for op in g]
    ref = H.fill(REF, LEVELS=repr(levels))
    fn = H.exec_source(ref)["evaluate"]

    # cross-check: the reference parser against values computed on the expression TREE
    for _ in range(1500):
        tree = rand_tree(rng, ops, rng.randint(1, 5))
        text = render(tree, prec, rng)
        try:
            want = value(tree)
        except ZeroDivisionError:
            continue
        assert fn(text) == want, (text, fn(text), want)

    cases, seen = [], set()

    def add_tree(label, tree, loose=True):
        text = render(tree, prec, rng, loose)
        if text in seen:
            return False
        seen.add(text)
        try:
            want = value(tree)
        except ZeroDivisionError:
            cases.append({"label": label + ", division by zero", "args": (text,), "raises": "ZeroDivisionError"})
            return True
        assert fn(text) == want
        cases.append({"label": label, "args": (text,), "want": want})
        return True

    num = lambda n: ("num", n)
    # every operator chained with itself and with a level-mate: associativity
    for g, assoc in levels:
        for a in g:
            for b in g:
                add_tree("%s then %s (%s-assoc level)" % (a, b, assoc),
                         ("bin", a, num(40), ("bin", b, num(7), num(3))) if assoc == "right"
                         else ("bin", b, ("bin", a, num(40), num(7)), num(3)), loose=False)
    # every pair of operators from different levels, both orders: precedence
    for a in ops:
        for b in ops:
            if prec[a][0] < prec[b][0]:
                add_tree("%s binds looser than %s" % (a, b), ("bin", a, num(9), ("bin", b, num(4), num(6))), loose=False)
                add_tree("%s binds looser than %s (reversed)" % (a, b), ("bin", a, ("bin", b, num(9), num(4)), num(6)), loose=False)
    add_tree("truncation toward zero", ("bin", "/", ("neg", num(7)), num(2)), loose=False)
    add_tree("truncation, negative divisor", ("bin", "/", num(7), ("neg", num(2))), loose=False)
    if "%" in ops:
        add_tree("remainder takes the sign of the left operand", ("bin", "%", ("neg", num(7)), num(3)), loose=False)
        add_tree("remainder, negative divisor", ("bin", "%", num(7), ("neg", num(3))), loose=False)
    hi = levels[-1][0][0]
    lo = levels[0][0][0]
    add_tree("unary minus binds tighter than %s" % hi, ("bin", hi, ("neg", num(3)), num(2)), loose=False)
    add_tree("unary minus after an operator", ("bin", lo, num(8), ("neg", ("neg", num(5)))), loose=False)
    add_tree("unary minus on a group", ("neg", ("bin", lo, num(8), num(5))), loose=False)
    add_tree("explicit division by zero", ("bin", "/", num(5), ("bin", "-", num(3), num(3))), loose=False)
    n_random = 0
    while n_random < 34:
        n_random += add_tree("random expression", rand_tree(rng, ops, rng.randint(2, 4)))

    # "All values are Python ints of unlimited size": a quotient taken through a float - int(a / b),
    # math.trunc(a / b), the usual idiom for truncating division - is exact only below 2**53. Every
    # case below is chosen so that the float route gives another number than exact arithmetic.
    # (Before 2026-12-05 no hidden case divided anything that large, and int(a / b) passed.)
    def add_big(label, a, b, op="/"):
        text = "%s%d %s %s%d" % ("-" if a < 0 else "", abs(a), op, "-" if b < 0 else "", abs(b))
        want = sem(op, a, b)
        q = int(a / b)
        assert (q if op == "/" else a - q * b) != want and fn(text) == want, text
        cases.append({"label": label, "args": (text,), "want": want})

    add_big("quotient of a 36-digit number", 10 ** 35 + 1, 3)
    add_big("quotient of a negative 36-digit number", -(10 ** 35 + 1), 3)
    add_big("quotient just above 2**53", 2 ** 53 + 1, 1)
    add_big("large quotient, negative divisor", 3 * 10 ** 24 + 7, -7)
    n_big = 0
    while n_big < 6:
        a = rng.randrange(10 ** 20, 10 ** 36) * rng.choice([1, 1, -1])
        b = rng.choice([3, 7, 11, 97, 1001, rng.randrange(10 ** 6, 10 ** 12)]) * rng.choice([1, 1, -1])
        if int(a / b) != sem("/", a, b):
            n_big += 1
            add_big("large random quotient %d" % n_big, a, b)
    if "%" in ops:
        add_big("remainder of a 36-digit number", 10 ** 35 + 1, 97, "%")
        add_big("remainder of a negative 30-digit number", -(7 * 10 ** 29 + 11), 1001, "%")
    big_product = "(123456789012345678 * 1000000007) / (97)"
    assert fn(big_product) == 123456789012345678 * 1000000007 // 97 != int(123456789012345678 * 1000000007 / 97)
    cases.append({"label": "quotient of a large product", "args": (big_product,), "want": fn(big_product)})
    cases.append({"label": "single number", "args": ("  42 ",), "want": 42})
    cases.append({"label": "leading zeros in a literal", "args": ("007 - 7",), "want": fn("007 - 7")})
    cases.append({"label": "tabs between tokens", "args": ("\t(\t2\t)\t",), "want": 2})
    other = [o for o in ops if o != "-"][0]
    for label, text in [("empty string", ""), ("blank string", "   "), ("missing right operand", "3 %s" % other),
                        ("missing left operand", "%s 3" % other), ("two operators in a row", "2 %s %s 3" % (other, other)),
                        ("two operands in a row", "2 3"), ("unclosed parenthesis", "(2 %s 3" % other),
                        ("stray closing parenthesis", "2 %s 3)" % other), ("empty parentheses", "()"),
                        ("unknown character", "2 $ 3"), ("number then parenthesis", "2 (3)"),
                        ("letters", "two"), ("minus without operand", "4 - "), ("decimal point", "1.5")]:
        try:
            fn(text)
            raise AssertionError("reference accepts %r" % text)
        except ValueError:
            cases.append({"label": label, "args": (text,), "raises": "ValueError"})

    names = ["lowest (binds loosest)", "middle", "highest (binds tightest)"]
    table = "\n".join("  level %d, %s: %s   - %s-associative" % (i + 1, names[i], "  ".join("`%s`" % o for o in g), a)
                      for i, (g, a) in enumerate(levels))
    meaning = "\n".join("- " + MEANING[o] for o in sorted(ops, key="+-*/%^&#".index))
    right_lvl = next((g, a) for g, a in levels if a == "right" and set(g) & set("-/%#"))
    rop = [o for o in right_lvl[0] if o in "-/%#"][0]
    left_lvl = next((g, a) for g, a in levels if a == "left" and set(g) & set("-/%#"))
    lop = [o for o in left_lvl[0] if o in "-/%#"][0]
    def no_zero_division(*candidates):
        # An example must have a value: with `%` on the lowest level and `/` on the highest, the usual
        # operands make the inner quotient 0 (4 / 6, 3 / -4) and the example itself divides by zero.
        for text in candidates:
            try:
                fn(text)
                return text
            except ZeroDivisionError:
                continue
        raise AssertionError("every candidate example divides by zero: %r" % (candidates,))

    exs = ["40 %s 7 %s 3" % (rop, rop), "40 %s 7 %s 3" % (lop, lop),
           no_zero_division("9 %s 4 %s 6" % (lo, hi), "9 %s 14 %s 6" % (lo, hi)), "9 %s 4 %s 6" % (hi, lo),
           "-7 / 2", "-3 %s 2" % hi,
           no_zero_division("2 %s (3 %s -4)" % (lo, hi), "2 %s (13 %s -4)" % (lo, hi))]
    ex_lines = "\n".join("  evaluate(%r) == %d" % (e, fn(e)) for e in exs)
    prompt = (
        "Write a Python function `evaluate(expr: str) -> int` for a small integer expression language. "
        "The language is NOT ordinary arithmetic: precedence and associativity are given by the table "
        "below and must be followed exactly.\n\n"
        "Operands are non-negative integer literals (one or more decimal digits) and parenthesised "
        "expressions. Binary operators, by precedence level:\n%s\n\n"
        "A higher level binds tighter. Operators of one level share that level's associativity, also when "
        "different operators of the level are mixed: left-associative means `a x b y c` is `(a x b) y c`, "
        "right-associative means `a x b y c` is `a x (b y c)`.\n\n"
        "Meaning of the operators (all values are Python ints of unlimited size):\n%s\n\n"
        "Unary minus: a `-` in a position where an operand is expected negates the operand that follows "
        "it - a literal, a parenthesised expression or another unary minus. It binds tighter than every "
        "binary operator. There is no unary plus and no other prefix operator.\n\n"
        "Spaces and tabs between tokens are ignored.\n\n"
        "Errors: dividing (`/`%s) by zero raises `ZeroDivisionError`. Any malformed expression raises "
        "`ValueError`: an empty or blank string, a missing operand, two operands in a row, unbalanced or "
        "empty parentheses, or any character that is not part of the language.\n\n"
        "Examples for this table:\n%s\n\n"
        % (table, meaning, " or `%`" if "%" in ops else "", ex_lines)
    ) + H.footer_python("`evaluate`")

    asserts = H.py_prelude() + H.cases_block("evaluate", cases)
    floor = ref.replace('''    q = abs(a) // abs(b)
    if (a < 0) != (b < 0):
        q = -q
    return q if op == "/" else a - q * b        # '%': remainder with the sign of the left operand''',
                        '''    return a // b if op == "/" else a % b''')
    assert floor != ref
    float_trunc = ref.replace('''    q = abs(a) // abs(b)
    if (a < 0) != (b < 0):
        q = -q
''', '''    q = int(a / b)                             # truncates, but through a float
''')
    assert float_trunc != ref
    all_left = H.fill(REF, LEVELS=repr([(g, "left") for g, _ in levels]))
    std = [tuple(o for o in grp if o in ops) for grp in ("^&#", "+-", "*/%")]
    std_prec = H.fill(REF, LEVELS=repr([(g, "left") for g in std if g]))
    lenient = ref.replace('''    if pos != len(toks):
        raise ValueError("unexpected token")
''', "")
    assert lenient != ref
    wrong = [
        {"label": "floor_division", "why": "Python // and % (floor) instead of truncation toward zero", "text": floor},
        {"label": "all_left_assoc", "why": "every level treated as left-associative", "text": all_left},
        {"label": "usual_precedence", "why": "conventional arithmetic precedence instead of the given table", "text": std_prec},
        {"label": "ignores_tail", "why": "stops at the first complete expression, no error for trailing tokens", "text": lenient},
        {"label": "float_truncation", "why": "int(a / b): truncation through a float, wrong from 2**53 on although values are ints of unlimited size",
         "text": float_trunc},
    ]
    for w in wrong:                           # on every seed: the hidden cases catch each of them
        caught = H.failed_cases(w["text"], "evaluate", cases)
        assert len(caught) >= (8 if w["label"] == "float_truncation" else 1), (w["label"], caught)
    return {"title": "Expression evaluator for a custom operator table", "group": "algorithmic",
            "category": "parsing", "difficulty": 3,
            "measures": "precedence/associativity driven by a given table rather than habit, truncating division, unary minus, error detection",
            "prompt": prompt, "verify_type": "python", "data": {"asserts": asserts},
            "ref": ref, "wrong": wrong, "_rules": {"levels": [[list(g), a] for g, a in levels]}}
